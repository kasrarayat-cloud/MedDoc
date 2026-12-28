"""The customer contract (BUILD-SPEC 6; client contract customer-2026-12-31): every payload the customer page reads,
built from stored rows on each request.

- session_json: GET /api/session.
- list_page: GET /api/encounters - one page of a list (release 2, R2-19: Documents and the Review queue 50 rows a page,
  the Overview's recent 5), newest first, with the cursor of the next page and, on a first page, the list's total.
- search_page: POST /api/encounters/search - one page of the practice's documents whose row holds the words (R2-20).
- encounter_json: GET /api/encounters/<id> - the document and its in-page view, the practice's context, the progress of
  the latest coding round, its code lines (each with its line, the second check's verdict, its quotes, its current
  decision - with the id an undo names - and the decisions the member may record), its questions (each naming the
  lines it affects), every answer given, its notes (the documentation problems, then the reason of every review the
  second check wrote that could not be tied to one line), the export readiness, the exports and the activity (a
  decision named by its line and its code).
- view_content: what GET /api/encounters/<id>/original?view=1 serves - the original PDF or text, a pasted text, or for
  a Word document the PDF the coding review read (CodingRound.view_pdf_*: the converted file, so the pages the quotes
  name are the pages shown); since release 2 (R2-15) built from view_source (what is shown, read from the rows alone,
  so a re-open the page holds can be answered 304 with no stored file read) and view_bytes (its bytes, checked).
  Release 4.6 (R46-F): every other kind made into a PDF before it is coded (storage.CONVERTED_TYPES: an old Word, RTF
  or OpenDocument file, a photo or scan) is shown as a Word document's is, by the PDF the coding review read.

Only the latest round is shown: while it is queued or running, failed or stopped, it has no codes. Every code row is a
line of its own (FIX-SPEC 1: L1.. the reader's, M1.. the second check's additions), and its decision, quotes and
allowed actions are that line's - two lines with one code are decided apart. Quotes are the round's citations - the
passages the API itself verified against the document (fable.result.citations), filed under each line by the line's
marker section - and only for a line with none, the quotes the answer's JSON gave as its evidence. Release 5.1 (R51-1):
a passage on a page with no machine-readable text - a fax line on a scan - is no line's (citations_index). A question
names the lines it affects, and the codes it shows are those lines' codes. An encounter with no coding round (a record of
the earlier system) reads as an earlier review, with nothing of the earlier tables shown: Review again (POST retry) codes
it with the current version.

The second check as the customer reads it (FIX-SPEC-2 section 3): its verdict and reason as written; "The second check
did not give a clear verdict." where its verdict is neither exactly agree nor exactly disagree (never "disagrees"); CPT
Studio's own sentence where it gave none, where a review could not be placed on the line, or - on a line it added - with
the status it gave that line.

Display hygiene (BUILD-SPEC 7.4): the text the coding review wrote - reasons, the second check's reasons, questions,
documentation notes, the reasons of reviews no line could hold, the evidence quotes its JSON gave, and (release 3) the
line of a diagnosis pointer that names no diagnosis - passes through
shown(), which replaces vendor and model names (the shared denylist's name rules, ops/verification/customer-denylist.json;
a test pins them) with "the system" and changes nothing else. Statuses and the passages the API cited from the document
are never touched (a blank modifier item carries nothing and is never shown). Release 4.7 (the owner's rule of
2026-12-19: no customer may learn which AI vendor or model CPT Studio uses): an evidence quote that is the document's
own text, verbatim - word for word inside a passage the API cited from the document in that round, on its page
(verbatim) - is the document's words too, and is shown as stored on every surface; every other quote, and everything
else the coding review or CPT Studio writes, passes shown() as before. The model-words item (the same rule; the
lead's D1160 point 4): EVERY field the coding review writes passes shown() before any surface shows it - a line's
modifiers too (_modifiers), and a code field (shown_code): a real CPT, HCPCS or ICD-10-CM code holds no name, so shown()
never changes one, while a diagnosis's "code" of no ICD-10-CM shape - kept as written (fable.result.diagnosis_code) -
is the coding review's own text, and so is that code wherever it is repeated: the diagnosis's official-list note
(reference_json), a pointer naming its line (coded_round), a decision on its line (the activity; studio.api's and
studio.record_bundle's decision rows). A page names a line by the code it shows, which studio.api reads back as the
line's stored code (stored_code).
No payload carries a provider, model, usage, cost, hash, run or request id, and a platform operator's act reads as CPT
Studio's: the activity names members of the workspace only.

Release 3 (R3-15; D-X-74): the encounter adds its diagnoses (ICD-10-CM: each with its letter, its official-list note
and its own decision), each code row the diagnoses its pointers name (and the second check's where they differ) and the
fact that its code is an ICD-10-CM code, each question the answer found for it in the document, each earlier answer
its kind (the practice's, one found in the document, or a passage chosen in a conflict), the corrected date of service
and whether the member may correct it; the progress adds the phase 'answering', the round whether it was automatic, the
session the diagnosis attestation. Every new key is on every encounter and row, [] or null where it does not apply:
with ICD-10 off, the answer step off, or outside the features' scope (lane F's features.for_workspace), the page reads
release 2's document with those keys empty (section "release 3" below).

Release 4 (lane SV; CONTRACT J7, frozen by lane S0): only keys and list parameters are added, and every existing key keeps
its value byte for byte. The session's counts add the practice's documents by state (state_counts, one statement); the
lists add "finished since your previous sign-in" (list=finished, read from the sign-in records: previous_sign_in) and,
for the documents list, a state filter and a sort with a cursor of its own (section "the paged lists"); the round block
adds whether the round was coded with ICD-10-CM on (icd10) and whether a send that corrected the date of service started
it (date_correction, derived from the rounds' own contexts: started_by_date_correction).

An addendum signed to a dictated note (ruling DA-18) changes no code until the note is coded again with it
(addenda_coded), so until then it is said wherever the note's document is met: on its page (addenda), on its row in every
list (list_rows_of), in the list of the documents added to of late (list=addenda), and in the reports made from then on
(studio.exports) - each time as on its own paper (signed_stamp).
"""
from __future__ import annotations

import bisect
import hashlib
import importlib
import importlib.util
import json
import re
import unicodedata
import uuid
from datetime import date as dt_date, timedelta, timezone as dt_timezone
from types import SimpleNamespace
from typing import NamedTuple, Optional

from django.conf import settings
from django.contrib.postgres.expressions import ArraySubquery
from django.db import DatabaseError, connection, transaction
from django.db.models import (BooleanField, Case, CharField, Count, Exists, ExpressionWrapper, F, Func, IntegerField,
                              JSONField, Max, OuterRef, Q, Subquery, Value, When)
from django.db.models.fields.json import KeyTextTransform, KeyTransform
from django.db.models.functions import Cast, Collate, Lower
from django.utils import timezone
from django.utils.crypto import salted_hmac

from dictation import audio_store as dictation_store  # a signed note's own files (D452)
from dictation import models as dictation_models
from dictation import printzone

from . import ama, bulk, decisions, jobs, models, pagecheck, paging, request_meta, specialty, state, zones
from .fable import CONVERT, DOCUMENT
from .fable import quotecheck as fable_quotecheck
from .fable import result as fable_result
from .reference import base_units as anesthesia_base_units
from .storage import (ALLOWED_SUFFIXES, CONVERTED_TYPES, WORD_TYPES, OriginalCorrupted, StoreKeyUnavailable,
                      read_own_original)

Round, Revision, Export = models.CodingRound, models.SourceRevision, models.ExportArtifact
PDF, DOCX, TEXT = ALLOWED_SUFFIXES['.pdf'], ALLOWED_SUFFIXES['.docx'], ALLOWED_SUFFIXES['.txt']
TEXT_SERVED = 'text/plain; charset=utf-8'

EARLIER = 'earlier'  # an encounter with no coding round: a record of the earlier system
STATE_LABELS = {**state.LABELS, EARLIER: 'Earlier review'}
# The bulk upload (studio.bulk): a document of a batch shows its own state while it has no coding round - its date of
# service read, waiting for a person, or left out - where a document of the earlier system shows 'earlier'. A row and
# a document read their label here; the counts, the state filter and the state sort read SQL, and count such a
# document among those with no round ('earlier'), as they did (COUNT_STATES stays the contract's own).
ROW_STATE_LABELS = {**STATE_LABELS, **bulk.LABELS}
QUEUE_STATES = (state.AWAITING_ANSWER, state.NEEDS_REVIEW, state.READY)  # what waits on a member (the queue count)
EARLIER_MESSAGE = ('This document was reviewed by an earlier version of CPT Studio. Review it again to code it with the '
                   'current version.')
CODE_STATUS_LABELS = {'ready': 'Ready for approval', 'needs_answer': 'Needs your answer',
                      'needs_review': 'Needs your review', 'not_supported': 'Not supported'}
QUEUED, READING, CHECKING, DONE, FAILED, STOPPED = 'queued', 'reading', 'checking', 'done', 'failed', 'stopped'
# release 3 (R3-11, R3-15): the round written with its codes and its second check while still queued or running - the
# answer step looks for the answers in the document (a release-2 worker writes those only with DONE, so never shows it)
ANSWERING = 'answering'
BUSY_PHASES = (QUEUED, READING, CHECKING, ANSWERING)
# The second check's reason where it gave no verdict on a line, gave no clear one, or where a review could not be placed
# on it: CPT Studio's own sentences (fable.result.combine counts the reviews behind each).
ADDED_BY_CHECK = 'The second check found this code; it needs your review.'
ADDED_WITH_STATUS = 'The second check found this code and listed it as {status}; it needs your review.'
CHECK_STATUS_WORDS = {'ready': 'ready for approval', 'needs_answer': 'needing an answer'}  # a missed code's statuses
NOT_CHECKED = 'The second check did not review this code.'
UNCLEAR_VERDICT = 'The second check did not give a clear verdict.'
UNMATCHED_CHECK = ('A review by the second check names this line or this code but not both, so this code needs your '
                   'review.')
ALSO_UNMATCHED = ('Another review by the second check names this line or this code but not both, so this code needs '
                  'your review.')
UNPLACED_CHECK = 'A review by the second check names none of these lines, so this code needs your review.'
ALSO_UNPLACED = 'Another review by the second check names none of these lines, so this code needs your review.'
# Ruling HE-5 (2026-12-27): beside a code line the second check disagrees with, its own answer where that differs
WOULD_REPORT = 'The second check would report: {answer}.'
# A note on the encounter for each review that belongs to no line (FIX-SPEC-2 section 3), with its reason as written
UNPLACED_NOTE = 'The second check made a comment that could not be tied to one line'
# Release 3 (D-X-52; refutation round 1, truth-0): a diagnosis review no D line holds sends every D and E line to review,
# so a D line can be reached by one that names ANOTHER of the diagnosis lines - by its line or by its code (refutation
# round 2, repairs-3) - and not this line: neither release 2 sentence above is true of it, so it reads release 2's own
# words, joined - no new words (2.8); laneU NEEDS.md asks the lead to confirm them
REACHED_CHECK = f'{UNPLACED_NOTE}, so this code needs your review.'
OPERATOR = 'CPT Studio'  # who an act of anyone but a member of the workspace reads as (a platform operator's)
STOPPING_MESSAGE = 'Stopping. A step that is already running finishes; nothing after it starts.'
STOPPED_MESSAGE = 'Stopped by a workspace member. Resume to continue the coding review.'
INTERRUPTED_MESSAGE = 'The coding review was interrupted before it finished. Resume to continue it.'
PAUSED_MESSAGE = 'Waiting for the coding service. The coding review continues when it is back; nothing is lost.'
BLOCKERS = {EARLIER: 'Review this document again to code it with the current version.',
            'busy': 'The coding review has not finished.',
            STOPPED: 'The coding review was stopped before it finished.',
            FAILED: 'The coding review could not finish.',
            'none_approved': 'No code has been approved.'}


def iso(value) -> Optional[str]:
    """A timestamp as the contract carries it: UTC, to the second, with Z."""
    if value is None:
        return None
    return value.astimezone(dt_timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


# --- display hygiene (BUILD-SPEC 7.4) --------------------------------------------------------------------------------------
# The shared denylist's name rules (ops/verification/customer-denylist.json: provider_name, provider_name_joined,
# model_id, interpreter_model), read here as replacements. The ops directory is not in the image, so the names are
# repeated; tests/test_api_customer.py pins them to the file's patterns and vectors. A model family's name (Opus, Sonnet,
# Haiku) is a name only where it continues a vendor's ("Claude 3 Opus" and "Claude Sonnet 4.5" read "the system"):
# alone it is an ordinary or a clinical word (the OPUS trial, a MED-EL SONNET 2 processor, a haiku), as another
# company's product named in a note is ("the patient asked ChatGPT"). A bare "GPT" or "GPT 45" is not a name either,
# because GPT is also the liver enzyme ALT ("GPT 45 U/L", "SGPT"): only "gpt-<x>" is a model id.

NAMES = 'corti|astra|fable|openai|anthropic|claude|gemini|google'
JOINED_NAMES = 'Corti|Astra|Fable|Openai|OpenAI|Anthropic|Claude|Gemini|Google'
ANTHROPIC = 'anthropic|claude'  # the names a model family continues
FAMILIES = 'opus|sonnet|haiku'
# a model's version: numbers of one or two digits joined by dots, dashes or underscores ("3.5", "3-5", "3_5", "2"),
# never a longer number, which in a note is a CPT code or a date ("45385-59", "2026-11-02"); a range of small numbers
# after a word taken for a name is read as a version (a recorded limit, as on main for one number)
VERSION = r'v?\d{1,2}(?:[._-]\d{1,2})*'
# What stands between the parts of one name run: anything a reader sees as a gap or as nothing - white space of any kind,
# control and invisible format characters (Unicode's default-ignorables, those above the BMP too), the blank Braille
# cell, every dash (Unicode category Pd) and the underscore - so "Claude" and "Opus" on either side of a line break, a
# non-breaking space or a zero-width space are one run (refutation rounds 3 and 4); never other punctuation.
GAP = r'[\s_\-\x00-\x1f\x7f-\x9f\u00a0\u00ad\u034f\u058a\u05be\u061c\u115f-\u1160\u1400\u1680\u17b4-\u17b5\u1806\u180b-\u180f\u2000-\u200f\u2010\u2011\u2012\u2013\u2014\u2015\u2028-\u202f\u205f-\u206f\u2212\u2800\u2e17\u2e1a\u2e3a\u2e3b\u2e40\u2e5d\u3000\u301c\u3030\u30a0\u3164\ufe00-\ufe0f\ufe31\ufe32\ufe58\ufe63\ufeff\uff0d\uffa0\ufff9-\ufffc\U00010ead\U0001bca0-\U0001bca3\U0001d173-\U0001d17a\U000e0000-\U000e0fff]+'
_MODEL_ID = re.compile(r'\b(?:gpt|claude|gemini)-[a-z0-9]+(?:[.-][a-z0-9]+)*', re.ASCII | re.IGNORECASE)
# a Claude model id with the model family that continues it ("claude-3.5 Sonnet 4"): families continue Anthropic's names
# only, so a device after another vendor's id stays ("gpt-4o - OPUS 2 processor")
# (the id is an atomic group: a whole id such as claude-3-5-sonnet-20241022 never gives back its own family to this
# pattern, so _MODEL_ID replaces it whole)
_CLAUDE_ID_FAMILY = re.compile(rf'\bclaude-(?>[a-z0-9]+(?:[.-][a-z0-9]+)*){GAP}(?:{FAMILIES})(?:{GAP}{VERSION})?(?![a-z0-9])',
                               re.ASCII | re.IGNORECASE)
# One part of a name run: one of Anthropic's names with its version and the model families that follow it, each with its
# own version ("Claude 3 Opus", "Claude Sonnet 4.5"), or another name with its version ("Gemini 2.5"). A run is parts
# joined by gaps ("Gemini Claude Opus 4.5", "Claude Fable 5.2"), bounded by letters and digits only, as the denylist
# bounds a name: "fable_unknown" is replaced, and "affable", "corticosteroid", "corti2", a family's name alone and one
# after another name ("organ of Corti - OPUS 2", "Dr. Claude Corti - OPUS 2") are not.
_RUN_VERSION = rf'(?:{GAP}{VERSION})?'
_ANTHROPIC_PART = rf'(?:{ANTHROPIC}){_RUN_VERSION}(?:{GAP}(?:{FAMILIES}){_RUN_VERSION})*'
_OTHER_PART = rf'(?:{NAMES}){_RUN_VERSION}'
_NAME_RUN = re.compile(rf'(?<![a-z0-9])(?:{_ANTHROPIC_PART}|{_OTHER_PART})(?:{GAP}(?:{_ANTHROPIC_PART}|{_OTHER_PART}))*'
                       rf'(?![a-z0-9])', re.ASCII | re.IGNORECASE)
# a capitalized name joined to a word by its case alone ("GeminiTimeout", "readingGemini"), as written
_JOINED = re.compile(rf'(?:{JOINED_NAMES})(?=[A-Z])|(?<=[a-z])(?:{JOINED_NAMES})', re.ASCII)
_NAME_PATTERNS = (_CLAUDE_ID_FAMILY, _MODEL_ID, _NAME_RUN, _JOINED)  # shown()'s, in its order
_SENTENCE_START = re.compile(r'(?:^|[.!?]\s+|\n\s*)$')
_ARTICLE = re.compile(r'(?:^|\s)the\s+$', re.IGNORECASE)
# What a reader sees as nothing (release 4.7's repair, the lead's D1154: DQLE-2 and DQLE-1): the invisible characters GAP
# lists - Unicode's default-ignorable code points (the soft hyphen, the combining grapheme joiner, zero-width spaces and
# joiners, direction marks, embeddings and isolates, the invisible operators, the fillers, the variation selectors, the
# tags), the interlinear annotation marks and the object replacement character (drawn as nothing by the report's fonts:
# physician_pdf.clean_text deletes them), and the control characters a browser draws as nothing (every one but the tab,
# the line feed, the form feed and the carriage return, the white space of a page; the PDF prints them as spaces) -, the
# default-ignorable code points Unicode has not assigned (U+2065, U+FFF0-U+FFF8, the free ones among U+E0000-U+E0FFF: a
# renderer draws them as nothing), and every other format character (Unicode's Cf, read from unicodedata: invisible).
# Never white space, a dash or the blank Braille cell, which a reader sees as a gap (GAP lists them too).
_INVISIBLE = re.compile(r'[\x00-\x08\x0b\x0e-\x1f\x7f-\x9f\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f'
                        r'\u200b-\u200f\u202a-\u202e\u2060-\u206f\u3164\ufe00-\ufe0f\ufeff\uffa0\ufff0-\ufffc'
                        r'\U0001bca0-\U0001bca3\U0001d173-\U0001d17a\U000e0000-\U000e0fff]')


def invisible(ch: str) -> bool:
    """Whether a reader sees ``ch``, one character, as nothing (_INVISIBLE): shown() reads a name past it, and
    verbatim() a word."""
    return bool(_INVISIBLE.match(ch)) or unicodedata.category(ch) == 'Cf'


def _system_after(before: str) -> str:
    """The words that replace a name after ``before``: "system" after "the", "The system" where a sentence starts."""
    if _ARTICLE.search(before):
        return 'system'
    return 'The system' if _SENTENCE_START.search(before) else 'the system'


def _the_system(match) -> str:
    return _system_after(match.string[:match.start()])


def _replace(pattern, text: str) -> str:
    """``pattern.sub(_the_system, text)`` with ``text`` read twice: as written, and as a reader sees it - every invisible
    character left out (invisible) - so a name an invisible character splits ("Cla", a zero-width space, "ude") is found
    as it is drawn. Every stretch of the text lying wholly within names found either way (one found as written and one
    found as seen that overlap make one stretch) is replaced once, with the invisible characters inside it; every other
    character is kept. Its words are the ones a name found as written there was always given (what is written before it),
    and for a stretch starting where only a reader sees a name, the ones what a reader sees before it calls for."""
    kept = [at for at, ch in enumerate(text) if not invisible(ch)]
    if len(kept) == len(text):
        return pattern.sub(_the_system, text)
    seen = ''.join(text[at] for at in kept)
    found = [(match.start(), match.end(), True) for match in pattern.finditer(text)]
    found += [(kept[match.start()], kept[match.end() - 1] + 1, False) for match in pattern.finditer(seen)]
    stretches: list = []
    for start, end, as_written in sorted(found, key=lambda item: (item[0], not item[2])):
        if stretches and start < stretches[-1][1]:
            stretches[-1][1] = max(stretches[-1][1], end)
        else:
            stretches.append([start, end, as_written])
    out, last = [], 0
    for start, end, as_written in stretches:
        before = text[:start] if as_written else seen[:bisect.bisect_left(kept, start)]
        out += [text[last:start], _system_after(before)]
        last = end
    out.append(text[last:])
    return ''.join(out)


def shown(text):
    """``text`` (written by the coding review) as a customer reads it: every vendor or model name replaced by "the
    system", nothing else changed. Anything that is not a string is returned as it is. Release 4.7's repair (DQLE-2, the
    lead's D1154): a text holding an invisible character is read for names both as written and as a reader sees it
    (_replace), so a name an invisible character splits is replaced on every surface - the page, the API, record.json -
    as the PDF's printing, which deletes such characters, always replaced it (physician_report.said); a text with none
    is read as before, byte for byte."""
    if not isinstance(text, str) or not text:
        return text
    hidden = _INVISIBLE.search(text) is not None or (not text.isascii() and any(invisible(ch) for ch in text))
    for pattern in _NAME_PATTERNS:
        text = _replace(pattern, text) if hidden else pattern.sub(_the_system, text)
    return text


def _shown_or(text, default=None):
    value = shown(text)
    return value if isinstance(value, str) and value.strip() else default


def _shown_question(text):
    """A code row's question as the customer reads it (shown), or None when it is no text or a blank one (the one test
    of a blank question, fable.result.blank_question, under which every text the page drops is blank)."""
    value = shown(text)
    return value if isinstance(value, str) and not fable_result.blank_question(value) else None


# --- the session and the list ----------------------------------------------------------------------------------------------

def initials(user) -> str:
    name = (user.display_name or user.get_username() or '?').replace('-', ' ').replace('_', ' ')
    parts = [part for part in name.split() if part]
    return (''.join(part[0] for part in parts[:2]) or name[:2]).upper()


def in_queue(queryset):
    """``queryset``'s documents that wait on a member - questions to answer, codes to review or to approve: a stored
    state of QUEUE_STATES and a coding round. The one rule the Review queue's pages, its total and the session's queue
    count all read, so the three agree by construction (release 2, R2-19). The round is tested per document, a one-row
    subquery by the rounds' encounter index, so no statement reads a whole rounds table: a page stops at its 51st row, a
    count probes once per waiting document. An EXISTS let PostgreSQL hash every practice's rounds for the count instead:
    faster wherever about half or more of a large practice waits (customer.session_json
    18.3 ms against 35.9 ms, customer.list_page('queue') 25.1 ms against 40.1 ms, at 18,250 such documents among
    30,000), slower on a practice shaped like live's, where each document has its round and about one in twenty waits
    (the queue's COUNT 7.4 ms against 2.1 ms on section 8's bench data; refutation round 1, avail[1]). These are times
    of the function or the statement alone; a request adds about 5-14 ms (the session, the membership, the record)."""
    first_round = Subquery(Round.objects.filter(encounter_id=OuterRef('pk')).order_by().values('pk')[:1])
    return queryset.filter(state__in=QUEUE_STATES).alias(queue_round=first_round).filter(queue_round__isnull=False)


def live(queryset):
    """``queryset`` of encounters without the tombstones a disposal leaves (release 1, D1: an Encounter row whose
    destroyed_at is set keeps no PHI and is shown nowhere - not listed, not counted, its routes answer 404)."""
    return queryset.filter(destroyed_at__isnull=True)


# Release 4 (lane SV; CONTRACT J7): the state each list row shows, read in SQL - stored_state's rule: 'earlier' for a
# document with no coding round, else its stored state - for the session's counts by state (state_counts), the
# documents list's state filter (with_state) and its sort by state (_state_place), each testing the round with one
# probe (_round_probe), so a count is the number of rows its filter pages through. A document with a round whose stored
# state is none of today's - 'earlier' among them, a word no document with a round shows - (R2-19's recorded risk: the
# list draws it computed, the queue and the search read its stored word, and the app phase recomputes every stored state
# at each install, so none exists afterwards) is counted under none of the states and found by no state filter, as the
# queue leaves it out; the state sort puts it last.
COUNT_STATES = tuple(STATE_LABELS)  # processing ... no_codes, then earlier: the contract vocabulary's states, in its order
# the documents list's filter: COUNT_STATES, and the bulk upload's documents waiting for a person's date - each given it
# on its own page, the list showing just those ("Need your date": the lead's D630) - and those a person left out, each
# brought back on its own page ("Left out": the lead's D820 Q2 (7)); counted with no round ('earlier') as before, never
# in the session's counts
FILTER_STATES = (*COUNT_STATES, bulk.NEEDS_DATE, bulk.LEFT_OUT)


def _round_probe():
    """A coding round of the outer encounter, if it has any: a one-row subquery of the rounds' encounter index, which
    alone answers it (the column read is the index's own; an EXISTS may be planned as a hash of every practice's
    rounds, as in_queue's docstring measured)."""
    return Subquery(Round.objects.filter(encounter_id=OuterRef('pk')).order_by().values('encounter_id')[:1])


def state_counts(encounters) -> dict:
    """{state: how many of ``encounters`` show it} for each of COUNT_STATES, 0 when none (CONTRACT J7: the session's
    counts.states): one statement, grouped by the stored state and whether a round exists - the probe read once per
    document, by the rounds' encounter index alone - then 'earlier' for every group with no round, and for a group with
    a round its stored state when that is one of today's (state.LABELS): a stored word none of today's, 'earlier' among
    them (no document with a round shows it), is counted under none, as with_state finds it under none. Measured at one
    practice of 18,000 documents among 20,000 (tests/test_lists.py PlanAtEighteenThousandTests, best of five): about 35
    ms, against about 55 to 64 ms grouped by the shown state itself, which the planner sorts."""
    found = dict.fromkeys(COUNT_STATES, 0)
    for row in (encounters.alias(state_round=_round_probe())
                .annotate(no_round=Case(When(state_round__isnull=True, then=Value(True)), default=Value(False),
                                        output_field=BooleanField()))
                .order_by().values('state', 'no_round').annotate(documents=Count('pk'))):
        if row['no_round']:
            found[EARLIER] += row['documents']
        elif row['state'] in state.LABELS:  # a stored word none of today's is counted under none (see above)
            found[row['state']] += row['documents']
    return found


def session_json(user, membership) -> dict:
    """GET /api/session: who is signed in, the workspace, the role, the approval attestation and the counts (every
    document, and those waiting on a member: questions to answer, codes to review or to approve). Release 4 (lane S0's
    hook): the practice's billing as the page shows it (lane BS's studio.billing_api.session_block), null while billing
    is off. Release 4 (lane SV; CONTRACT J7): the counts add the documents by the state each row shows (state_counts,
    one statement more); the two counts before it are read as release 3 reads them. DA-27: the name of the practice's
    time zone, in which the page tells every time."""
    from . import billing_api  # here, not at the top: studio.billing_api reads this module (lane BS's)
    workspace = membership.workspace
    encounters = live(workspace.encounters.all())
    queue = in_queue(encounters).count()
    return {'user': {'id': str(user.pk), 'label': user.label(), 'initials': initials(user),
                     'actor_kind': user.actor_kind},
            'workspace': {'id': str(workspace.pk), 'name': workspace.name, 'specialty': specialty.label(workspace),
                          'time_zone': zones.name_of(workspace)},
            'role': membership.role, 'can_review': bool(membership.can_review),
            # release 1, C4 (D15): an owner sees the team and turns a person's access to this practice off or on
            'can_manage_team': membership.role == models.Membership.OWNER and bool(membership.active),
            'acknowledgement': decisions.acknowledgement_for(user),
            # release 3 (R3-9, R3-15): the exact text a diagnosis's approval carries (lane C's)
            'diagnosis_acknowledgement': diagnosis_acknowledgement(user),
            'counts': {'documents': encounters.count(), 'queue': queue,
                       'states': state_counts(encounters)},  # release 4 (lane SV; CONTRACT J7)
            # release 4 (lane S0's hook; CONTRACT section J1): the billing block, or None - nothing read - while off
            'billing': billing_api.session_block(membership)}


# --- the team (release 1, C4) -----------------------------------------------------------------------------------------
# GET api/members, for a practice's owners (D15): everyone with a membership in the practice - automated and
# operator-added accounts included - by label and username, their role, whether their access here is on (the
# membership's: the switch an owner turns), their kind, their last sign-in and whether their password must still be
# changed: the shape Lane 2's Team panel reads (the lead's contract of 2026-11-24). Never a password, a hash or another
# practice's person. The owner's own row and the last active owner are refused by the act itself (api.member_access).

def member_json(row, last_sign_in) -> dict:
    """One membership as the Team panel shows it (the contract's member type)."""
    person = row.user
    return {'id': str(person.pk), 'label': person.label(), 'username': person.username, 'role': row.role,
            'active': bool(row.active), 'actor_kind': person.actor_kind, 'last_sign_in': iso(last_sign_in),
            'password_change_required': person.password_change_required_at is not None}


def last_sign_ins(usernames) -> dict:
    """{username: the time of its latest successful sign-in} (a LoginAttempt that signed in: B1's signed_in, and the
    rows an older release wrote with succeeded true)."""
    # each name's newest row (refutation round 1, avail-5), every name in one statement (refutation round 2, phi-0)
    return models.LoginAttempt.objects.latest_sign_ins(usernames)


def members_json(membership) -> list:
    """GET api/members: the practice's memberships, by the name each signs in with."""
    rows = list(models.Membership.objects.filter(workspace_id=membership.workspace_id).select_related('user')
                .order_by('user__username', 'pk'))
    last = last_sign_ins(row.user.username for row in rows)
    return [member_json(row, last.get(row.user.username)) for row in rows]


def _values(encounter) -> dict:
    return encounter.user_values if isinstance(encounter.user_values, dict) else {}


def service_date(encounter) -> Optional[str]:
    value = _values(encounter).get('service_date')
    return value if isinstance(value, str) and value else None


# the date a list shows of a document, sorts it by and finds it by: the one a member corrected, else its first - the
# first of these keys of user_values that holds text (listed_date, with_sort_key, search_from_sql)
LISTED_DATE_KEYS = (jobs.CORRECTED_DATE_KEY, 'service_date')


def listed_date(encounter) -> Optional[str]:
    values = _values(encounter)
    return next((values[key] for key in LISTED_DATE_KEYS if isinstance(values.get(key), str) and values[key]), None)


def insurance(encounter) -> str:
    value = _values(encounter).get('insurance')
    return value if value in jobs.INSURANCE else 'unknown'


def stored_state(encounter, has_round: bool) -> str:
    """The state a list row shows: the stored derived state of an encounter with a round (computed again when the
    stored value is not one of today's), 'earlier' for one with none - or, for a bulk upload with none, its own
    (studio.bulk.pending_state: read from the row, no statement)."""
    if not has_round:
        return bulk.pending_state(encounter) or EARLIER
    if encounter.state in state.LABELS:
        return encounter.state
    return state.compute(encounter) or EARLIER


DICTATED = 'Dictated note'  # what a document made from a signed dictation is called
DICTATED_KIND = 'dictated'  # and its kind in a list's row; its own page's block keeps paste, with this name


def document_kind(encounter, has_file=None) -> str:
    """What the document is: its current revision's kind (upload or paste), or for an earlier system's revision (an
    addendum, or none) an upload when it has a stored file and a paste otherwise. ``has_file``: whether it has one, when
    the caller has read it (the list reads every row's first file in one statement); otherwise asked here."""
    revision = encounter.current_revision
    if revision is not None and revision.kind in (Revision.UPLOAD, Revision.PASTE):
        return revision.kind
    if has_file is None:
        has_file = encounter.files.exists()
    return Revision.UPLOAD if has_file else Revision.PASTE


# --- the paged lists (release 2, R2-19 and R2-16) ---------------------------------------------------------------------
# GET /api/encounters?list=documents|queue|recent[&before=<cursor>] answers {"encounters": [row...], "next", "total"}:
# Documents and the Review queue 50 rows a page (51 read, to know whether more follow), the Overview's recent 5 with no
# next page; newest first - created_at descending, then id (the console's keyset, studio.paging). total is the list's
# exact number on a first page only: the rows' own number when the whole list is on it, else one COUNT; null for recent
# and for a later page. A page is three statements, whatever the practice holds - its rows (one indexed read of
# studio_enc_ws_time, or studio_enc_ws_queue for the queue), the ids among them with a coding round, and each one's first
# stored file - plus that COUNT on a first page that has more, and one read of the signed addenda where a document of the
# page was dictated (list_rows_of). The flags are read apart, over the page's ids: an EXISTS in the SELECT list made
# PostgreSQL hash every practice's rounds for a 51-row page. Each row goes through release 1's own rules
# (stored_state, service_date, insurance, document_kind), so it is release 1's row but for opens_pdf: true when
# the first stored file (original_file's order) is a PDF of at most OPENS_PDF_MAX_BYTES, so the page may ask for its view
# at the click (R2-16; a Word document's converted view is not hinted: release 2 stores no size for it, C6, D-R2-31).
#
# Release 4 (lane SV; CONTRACT J7) adds, and changes nothing of the three lists above (a page asked as release 3 asks it
# reads the same statements and answers the same bytes):
# - list=finished, "finished since your previous sign-in": the practice's live documents whose LATEST coding round was
#   written done after the member's previous sign-in (previous_sign_in, read from the sign-in records: no new model) -
#   one probe of each document's latest round, by the rounds' (encounter, number) index. A document whose latest round
#   is queued, running, failed or stopped is not listed, whatever an earlier round did, so no row of it reads
#   Processing or Could not finish. With no previous sign-in to read (a first sign-in, or a session whose own sign-in
#   row names no reference) the list is empty: it claims nothing. The documents list's shape, order and cursor, 50 rows a
#   page, its total on a first page.
# - list=addenda (ruling DA-18): the practice's live documents to whose dictated note an addendum was signed that their
#   codes are made without (addenda_left_out), in the last ADDENDA_DAYS days, or in as many whole days as reach back to the
#   member's newest sign-in that old (addenda_since): an approved document waits in no list, and an idle session soon ends,
#   so an addendum is told of for ADDENDA_DAYS from the member's first sign-in after it was signed. The one with the newest
#   addendum first, however old the document; one page as recent is, of at most 50 rows, with its total and since_days, the
#   days it looks back. Read from the addenda (added_to_since): order, total and the rows' ids in one statement, the rows
#   then by those ids.
# - for list=documents, a state filter and a sort. ``state`` is one of COUNT_STATES, read as each row shows it
#   (with_state): 'earlier' finds the documents with no coding round, any other state the documents with a round
#   and that stored state - the queue's own rule for the queue's states. ``sort`` is one of LIST_SORTS: '-uploaded'
#   (DEFAULT_SORT) is today's order, read exactly as release 3 reads it; 'uploaded' its exact reverse (created_at, then
#   id, ascending: studio_enc_ws_time read forwards); 'title' and 'state' and 'service_date', ascending, or descending
#   with '-', each by its key - the title lower-cased, the state's label (STATE_ORDER, the label the column shows), the
#   service date the row shows (a document without one last, in either direction) - and rows of an equal key in today's
#   order, newest first. The title and the date are compared in PostgreSQL's builtin pg_c_utf8 collation (SORT_COLLATION:
#   code point order, the same in every database), so the order and the cursor's comparison are one order. A sort by
#   title, state or date reads the whole (filtered) practice and sorts it: no index holds those keys, and release 4 adds
#   no index (no model change).
# - each sorted page's cursor is a position, opaque to the page: '<sort>~<the last row's cursor_of>' - and for the state
#   sort '<sort>~<the last row's place in the order>~<cursor_of>', a digit - never a title or a date, which are PHI and
#   would sit in an address and in the read record. A later page by title or date reads that row again for its key, by
#   its id in the member's own practice; a cursor naming no live document of it, or with another time than the row's,
#   answers 400 (sorted_position) - before anything is counted, read or recorded. The order is total, so a row whose key
#   does not change between two pages is never shown twice and never skipped (the state's place is carried in the
#   cursor, so a row that changes state moves alone).

LIST_DOCUMENTS, LIST_QUEUE, LIST_RECENT = 'documents', 'queue', 'recent'
LIST_FINISHED = 'finished'  # release 4 (lane SV; CONTRACT J7)
LIST_ADDENDA = 'addenda'  # ruling DA-18
LIST_NAMES = (LIST_DOCUMENTS, LIST_QUEUE, LIST_RECENT, LIST_FINISHED, LIST_ADDENDA)
LISTS_SINCE = (LIST_FINISHED, LIST_ADDENDA)  # their bound is read from the member's sign-ins
LISTS_OF_ONE_PAGE = (LIST_RECENT, LIST_ADDENDA)  # no cursor is written for one or read
ADDENDA_DAYS = 7  # list=addenda tells of a signed addendum at least this long
LIST_PAGE_ROWS, LIST_RECENT_ROWS = 50, 5
DEFAULT_SORT = '-uploaded'
LIST_SORTS = (DEFAULT_SORT, 'uploaded', 'title', '-title', 'state', '-state', 'service_date', '-service_date')
SORT_COLLATION = 'pg_c_utf8'  # PostgreSQL 17's builtin collation: code point order, as the search's matching reads it
STATE_ORDER = tuple(sorted(COUNT_STATES, key=lambda name: STATE_LABELS[name]))  # by the label the Status column shows
SORT_LOOKED_UP = ('title', '-title', 'service_date', '-service_date')  # a later page reads its cursor row's key again
# D572 (N1): a state's place is one or two digits - eleven states take places 0 to 10, and len(STATE_ORDER) is the
# place of a stored state none of today's - with no leading zero; a place beyond that is refused (read_sorted_cursor)
SORTED_CURSOR = re.compile(r'(?P<sort>-?(?:uploaded|title|state|service_date))~'
                           r'(?:(?P<place>0|[1-9][0-9]?)~)?(?P<rest>.+)', re.ASCII)
OPENS_PDF_MAX_BYTES = 1024 * 1024  # 1 MiB: every live GI PDF qualifies (the largest is 891 KB)
LIST_FIELDS = ('pk', 'title', 'state', 'user_values', 'created_at', 'current_revision__kind')


def list_rows_of(found) -> list:
    """The list rows of ``found`` - step 1's values (LIST_FIELDS) of a page, in order - by R2-19's steps 2 and 3: the
    page's ids that have a coding round, then each one's first stored file (one DISTINCT ON read), each row then built
    by release 1's rules, with opens_pdf. The rounds' read also tells which documents a signed dictation made: the
    hand-over writes the document, its round and its link in one transaction, so such a document is never without one.
    For those alone one read more finds the signed addenda (ruling DA-18): a document with any its codes are made without
    carries ``addendum_signed``, when the newest of those was signed (signed_stamp), and every other row is without the
    key. The page draws it outside the row's text, which stays the one the search rebuilds (search_row_text_sql)."""
    ids = [row['pk'] for row in found]
    from_dictation = Exists(dictation_models.DictationLink.objects.filter(revision=OuterRef('revision')))
    rounds, dictated = set(), set()
    for encounter_id, linked in (Round.objects.filter(encounter_id__in=ids).order_by()
                                 .values_list('encounter_id', from_dictation)):
        rounds.add(encounter_id)
        if linked:
            dictated.add(encounter_id)
    files = {item['encounter_id']: item for item in models.SourceFile.objects.filter(encounter_id__in=ids)
             .order_by('encounter_id', 'uploaded_at', 'pk').distinct('encounter_id')
             .values('encounter_id', 'media_type', 'size')}
    added = {document: signed for document, *signed in addenda_left_out(**{f'{ADDED_TO}__in': dictated})
             .order_by(ADDED_TO, '-signed_at', '-pk').distinct(ADDED_TO)  # the newest of each
             .values_list(ADDED_TO, 'signed_at', 'time_zone')} if dictated else {}
    out = []
    for row in found:
        kind = row['current_revision__kind']
        encounter = SimpleNamespace(pk=row['pk'], state=row['state'], user_values=row['user_values'],
                                    current_revision=SimpleNamespace(kind=kind) if kind is not None else None)
        first = files.get(row['pk'])
        value = stored_state(encounter, row['pk'] in rounds)
        out.append({'id': str(row['pk']), 'title': row['title'], 'state': value,
                    'state_label': ROW_STATE_LABELS.get(value, value), 'service_date': listed_date(encounter),
                    'insurance': insurance(encounter), 'created_at': iso(row['created_at']),
                    'kind': (DICTATED_KIND if row['pk'] in dictated
                             else document_kind(encounter, has_file=first is not None)),
                    'opens_pdf': (first is not None and first['media_type'] == PDF
                                  and first['size'] <= OPENS_PDF_MAX_BYTES)})
        if row['pk'] in added:
            out[-1]['addendum_signed'] = signed_stamp(*added[row['pk']])
    return out


def previous_sign_in(user, sign_in_ref, by=None):
    """When ``user`` signed in before the sign-in of the session carrying ``sign_in_ref`` (CONTRACT J7: list=finished's
    bound), or None: no such sign-in, no reference, or a reference no sign-in row of the account carries. Read from the
    sign-in records, B1's LoginAttempt rows (no new model): the account's successful sign-ins - signed_in, at the cpt
    door or, written by an older release, at a door it did not record (the console's admin door is not a visit to the
    practice's page) - the newest made before this session's own, which is found by its reference among the account's
    successful sign-ins. One statement, each part a LIMIT 1 read in the order of studio_login_name_signed_in (the
    name's successful sign-ins by time), the name written as a one-value array, as latest_sign_ins reads it (models'
    LoginAttemptQuerySet: a name holding most of the table cannot turn the plan into a scan). The rows a name keeps
    are an account's own (maintenance hashes only names that match no account). ``by`` (list=addenda's): the newest of
    them made by then, asked in that statement."""
    if sign_in_ref is None:
        return None
    meta = models.LoginAttempt._meta
    quote = connection.ops.quote_name
    table = quote(meta.db_table)
    username, created_at, succeeded, door, ref = (quote(meta.get_field(name).column)
                                                  for name in ('username', 'created_at', 'succeeded', 'door',
                                                               'sign_in_ref'))
    until = f'AND earlier.{created_at} <= %s ' if by is not None else ''
    with connection.cursor() as cursor:
        cursor.execute(f'SELECT earlier.{created_at} FROM {table} AS earlier WHERE earlier.{succeeded} '
                       f'AND earlier.{username} = ANY(ARRAY[%s]) AND (earlier.{door} = %s OR earlier.{door} IS NULL) '
                       f'AND earlier.{created_at} < (SELECT own.{created_at} FROM {table} AS own WHERE own.{succeeded} '
                       f'AND own.{username} = ANY(ARRAY[%s]) AND own.{ref} = %s '
                       f'ORDER BY own.{username} DESC, own.{created_at} DESC LIMIT 1) {until}'
                       f'ORDER BY earlier.{username} DESC, earlier.{created_at} DESC LIMIT 1',
                       [str(user.username), request_meta.CPT, str(user.username), str(sign_in_ref),
                        *([by] if until else ())])
        found = cursor.fetchone()
    return found[0] if found is not None else None


def finished_since(queryset, since):
    """``queryset`` of encounters limited to those whose latest coding round (the highest number) was written done after
    ``since`` - one probe of each document's latest round - or to none when ``since`` is None (list=finished)."""
    if since is None:
        return queryset.none()
    latest = (Round.objects.filter(encounter_id=OuterRef('pk')).order_by('-number')
              .annotate(finished_since=ExpressionWrapper(Q(state=Round.DONE, finished_at__gt=since),
                                                         output_field=BooleanField()))
              .values('finished_since')[:1])
    return queryset.alias(finished_since=Subquery(latest, output_field=BooleanField())).filter(finished_since=True)


def addenda_since(signed_in, now) -> tuple:
    """(what list=addenda looks back to, how many days that is): as many whole days before ``now`` as reach back to
    ``signed_in``, the member's newest sign-in at least ADDENDA_DAYS old, or ADDENDA_DAYS where there is none. So each
    addendum is told of for ADDENDA_DAYS from the member's first sign-in after it was signed, however often they signed in
    since, and the list holds what was signed in the days the page names."""
    days = -((signed_in - now) // timedelta(days=1)) if signed_in else ADDENDA_DAYS
    return now - timedelta(days=days), days


def added_to_since(workspace_id, since) -> list:
    """The ids of the live documents of the practice ``workspace_id`` to whose dictated note an addendum was signed after
    ``since``, the one with the newest addendum first (list=addenda). One read of the practice's addenda, each one's
    document found from it: an addendum to a letter, which became no document, finds none. Asked for the documents that
    have one instead, PostgreSQL looks for the addenda of every document of the practice in turn, and for minutes, where
    it has no statistics yet to tell it how few there are: in a database just restored."""
    document = ADDED_TO.removesuffix('_id')
    return list(addenda_left_out(workspace_id=workspace_id, signed_at__gt=since,
                                 **{f'{ADDED_TO}__isnull': False, f'{document}__destroyed_at__isnull': True})
                .order_by().values(ADDED_TO).annotate(newest=Max('signed_at'))
                .order_by('-newest', f'-{document}__created_at', f'-{ADDED_TO}').values_list(ADDED_TO, flat=True))


def addenda_page(workspace_id, since, days) -> dict:
    """list=addenda's one page: the rows of the first LIST_PAGE_ROWS documents of added_to_since, read by their ids, with
    the number of all of them and ``days`` (addenda_since)."""
    added = added_to_since(workspace_id, since)
    rows = {row['pk']: row for row in live(models.Encounter.objects.filter(
        workspace_id=workspace_id, pk__in=added[:LIST_PAGE_ROWS])).order_by().values(*LIST_FIELDS)}
    return {'encounters': list_rows_of([rows[pk] for pk in added if pk in rows]), 'next': None, 'total': len(added),
            'since_days': days}


def with_state(queryset, name):
    """``queryset`` of encounters limited to those whose list row shows the state ``name`` (one of FILTER_STATES): no
    coding round for 'earlier' - and for a bulk document waiting for a person's date, or left out, that stored state too
    - else the stored state ``name`` and a round - the queue's own rule (in_queue) for each of its states."""
    if name == EARLIER:
        return queryset.alias(state_round=_round_probe()).filter(state_round__isnull=True)
    if name in (bulk.NEEDS_DATE, bulk.LEFT_OUT):
        return queryset.filter(state=name).alias(state_round=_round_probe()).filter(state_round__isnull=True)
    return queryset.filter(state=name).alias(state_round=_round_probe()).filter(state_round__isnull=False)


def _state_place(descending: bool):
    """The place of each row's shown state in the state sort (STATE_ORDER, reversed when ``descending``), 0 to
    len(STATE_ORDER) - 1, and len(STATE_ORDER) for a stored state none of today's (last, either way): one CASE whose
    first branch alone probes the rounds."""
    order = STATE_ORDER[::-1] if descending else STATE_ORDER
    places = [When(state=name, then=Value(index)) for index, name in enumerate(order) if name != EARLIER]
    return Case(When(sort_round__isnull=True, then=Value(order.index(EARLIER))), *places,
                default=Value(len(order)), output_field=IntegerField())


def with_sort_key(queryset, sort, *, selected=False):
    """``queryset`` of encounters with ``sort_key``, ``sort``'s key (LIST_SORTS but '-uploaded' and 'uploaded', which
    sort by created_at itself) - an annotation when ``selected``, else an alias - and the order_by of ``sort``: its key,
    then today's order (created_at, then id, descending) for rows of an equal key."""
    descending, name = sort.startswith('-'), sort.lstrip('-')
    if name == 'uploaded':
        return queryset, (('-created_at', '-pk') if descending else ('created_at', 'pk'))

    def keyed(rows, key):
        return rows.annotate(sort_key=key) if selected else rows.alias(sort_key=key)
    if name == 'title':
        queryset = keyed(queryset, Lower(Collate(F('title'), SORT_COLLATION)))
        order = F('sort_key').desc() if descending else F('sort_key').asc()
    elif name == 'state':
        queryset = keyed(queryset.alias(sort_round=_round_probe()), _state_place(descending))
        order = F('sort_key').asc()
    elif name == 'service_date':
        # the date the row shows (listed_date): a JSON string, not empty; any other value is no date
        shown = []
        for key in LISTED_DATE_KEYS:
            queryset = queryset.alias(**{
                f'sort_{key}_kind': Func(KeyTransform(key, 'user_values'), function='jsonb_typeof',
                                         output_field=CharField()),
                f'sort_{key}': KeyTextTransform(key, 'user_values')})
            shown.append(When(Q(**{f'sort_{key}_kind': 'string'}) & ~Q(**{f'sort_{key}': ''}),
                              then=Collate(F(f'sort_{key}'), SORT_COLLATION)))
        queryset = keyed(queryset, Case(*shown, default=Value(None), output_field=CharField()))
        order = F('sort_key').desc(nulls_last=True) if descending else F('sort_key').asc(nulls_last=True)
    else:
        raise ValueError(f'Not a sort: {sort!r}.')
    return queryset, (order, '-created_at', '-pk')


def read_sorted_cursor(sort, raw):
    """(the state's place or None, the time, the id) a sorted page's cursor names - its form only, nothing read - or
    None when ``raw`` is no cursor this module writes for ``sort`` (any of LIST_SORTS but DEFAULT_SORT): its sort, then
    for the state sort a place, then a position exactly as studio.paging writes one."""
    match = SORTED_CURSOR.fullmatch(raw) if isinstance(raw, str) else None
    if not match or match['sort'] != sort or sort not in LIST_SORTS or sort == DEFAULT_SORT:
        return None
    if (match['place'] is not None) != (sort.lstrip('-') == 'state'):
        return None
    if match['place'] is not None and int(match['place']) > len(STATE_ORDER):
        return None  # D572 (N1): no state sorts there
    position = paging.parse(match['rest'])
    if position is None or paging.cursor_of(*position) != match['rest']:
        return None
    return (int(match['place']) if match['place'] is not None else None), position[0], position[1]


def sorted_position(membership, sort, raw):
    """(the key, the time, the id) a later sorted page starts after, or None when ``raw`` cannot be read for ``sort``:
    read_sorted_cursor's form, and - for a sort by title or date (SORT_LOOKED_UP) - the key of the row it names, read
    again by its id among the live documents of ``membership``'s practice (one statement), which must have been made at
    the cursor's time. A row of another practice, a tombstone and an unknown id are alike: None."""
    read = read_sorted_cursor(sort, raw)
    if read is None:
        return None
    place, moment, pk = read
    if sort not in SORT_LOOKED_UP:
        return place, moment, pk
    row, _order = with_sort_key(live(models.Encounter.objects.filter(workspace_id=membership.workspace_id, pk=pk)),
                                sort, selected=True)
    found = row.values_list('sort_key', 'created_at').first()
    if found is None or found[1] != moment:
        return None
    return found[0], moment, pk


def _after(queryset, sort, position):
    """``queryset`` (with ``sort``'s key: with_sort_key) limited to the rows after ``position`` - (key, time, id) - in
    ``sort``'s order: a later key, or the same key and later in today's order; a document without a date last."""
    key, moment, pk = position
    descending, name = sort.startswith('-'), sort.lstrip('-')
    if name == 'uploaded':  # created_at itself, then the id, in the sort's direction
        if descending:  # never reached: '-uploaded' is DEFAULT_SORT, which list_page reads through paging.older_than
            return queryset.filter(Q(created_at__lt=moment) | Q(created_at=moment, pk__lt=pk))
        # lane SV's refutation round 1 (SV-r1-0-1): the bound alone lets studio_enc_ws_time start at the cursor, and the
        # cursor's tie is left out rather than ORed in, so the planner does not count the bound twice and read the rest
        # of the practice to sort it - the same rows, as created_at and the id are never null
        return queryset.filter(created_at__gte=moment).exclude(created_at=moment, pk__lte=pk)
    later = Q(created_at__lt=moment) | Q(created_at=moment, pk__lt=pk)  # after the cursor's row in today's order
    if name == 'state':
        # a place, ascending in either direction, written once - each place probes the document's rounds - as one
        # number: 2 x the place, plus 1 when the row comes after the cursor's in today's order, beyond 2 x its place
        after = ExpressionWrapper(F('sort_key') * 2 + Case(When(later, then=Value(1)), default=Value(0)),
                                  output_field=IntegerField())
        return queryset.alias(sort_after=after).filter(sort_after__gt=2 * key)
    tie = Q(sort_key=key) & later
    beyond = Q(sort_key__lt=key) if descending else Q(sort_key__gt=key)
    if name == 'title':
        return queryset.filter(beyond | tie)
    if key is None:  # service_date: after a document without a date come only others without one
        return queryset.filter(Q(sort_key__isnull=True) & later)
    return queryset.filter(Q(sort_key__isnull=True) | beyond | tie)


def sorted_cursor_of(sort, row) -> str:
    """The cursor of the page after ``row`` (its LIST_FIELDS, and for the state sort its sort_key) in ``sort``'s order."""
    position = paging.cursor_of(row['created_at'], row['pk'])
    if sort.lstrip('-') == 'state':
        return f'{sort}~{row["sort_key"]}~{position}'
    return f'{sort}~{position}'


def list_page(membership, which, before=None, *, since=None, now=None, state=None, sort=DEFAULT_SORT,
              position=None) -> dict:
    """One page of GET /api/encounters (see above) of ``membership``'s practice: ``which`` one of LIST_NAMES, ``before``
    the cursor the page starts after (None: the first page; never for LISTS_OF_ONE_PAGE) - both read by the API before
    this, which refuses anything else. {'encounters': rows, 'next': the next page's cursor or None, 'total': int or
    None}; for list=addenda, addenda_page's.
    Release 4 (lane SV): ``since``, a sign-in of the member's, bounds LISTS_SINCE (None: an empty list=finished, and
    list=addenda's days alone, which end ``now``); for the documents list, ``state`` (None, or one of FILTER_STATES)
    filters it and ``sort`` (one of LIST_SORTS) orders it; a later sorted page starts after ``position``,
    sorted_position's reading of ``before`` (read here when not given). With neither, a page is read exactly as release
    3 reads it."""
    sort = sort or DEFAULT_SORT
    if (which not in LIST_NAMES or sort not in LIST_SORTS or (state is not None and state not in FILTER_STATES)
            or ((state is not None or sort != DEFAULT_SORT) and which != LIST_DOCUMENTS)):
        raise ValueError('list_page is given a list, a filter and a sort the API has read.')
    if before is not None and (which in LISTS_OF_ONE_PAGE or (paging.parse(before) is None if sort == DEFAULT_SORT
                                                              else read_sorted_cursor(sort, before) is None)):
        raise ValueError('list_page is given a cursor the API has read.')
    if which == LIST_ADDENDA:
        return addenda_page(membership.workspace_id, *addenda_since(since, now or timezone.now()))
    listed = live(models.Encounter.objects.filter(workspace_id=membership.workspace_id))
    if which == LIST_QUEUE:
        listed = in_queue(listed)
    if which == LIST_FINISHED:
        listed = finished_since(listed, since)
    if state is not None:
        listed = with_state(listed, state)
    size = LIST_RECENT_ROWS if which == LIST_RECENT else LIST_PAGE_ROWS
    if sort == DEFAULT_SORT:
        page, _cursor = paging.older_than(listed, before)
        found = list(page.order_by('-created_at', '-pk').values(*LIST_FIELDS)[:size if which == LIST_RECENT
                                                                               else size + 1])
    else:
        page, order = with_sort_key(listed, sort, selected=sort.lstrip('-') == 'state')
        if before is not None:
            position = position if position is not None else sorted_position(membership, sort, before)
            if position is None:
                raise ValueError('list_page is given a cursor that names no row it can read.')
            page = _after(page, sort, position)
        fields = (*LIST_FIELDS, 'sort_key') if sort.lstrip('-') == 'state' else LIST_FIELDS
        found = list(page.order_by(*order).values(*fields)[:size + 1])
    shown = found[:size]
    more = len(found) > size
    total = None
    if which != LIST_RECENT and before is None:
        total = listed.count() if more else len(shown)
    if not more:
        following = None
    elif sort == DEFAULT_SORT:
        following = paging.cursor_of(shown[-1]['created_at'], shown[-1]['pk'])
    else:
        following = sorted_cursor_of(sort, shown[-1])
    return {'encounters': list_rows_of(shown), 'next': following, 'total': total}


# --- the search (release 2, R2-20) -------------------------------------------------------------------------------------
# POST /api/encounters/search pages the practice's live documents whose row, as the page draws it, holds the words: the
# page's own rule (app.js applySearch: the row's text, lower-cased, includes the words, trimmed), read in SQL. The row's
# text is documentRow's, rebuilt from the stored row: the title trimmed of JavaScript's white space, or "Untitled
# document"; the kind's label; " · " and the insurance's label when the insurance is shown; the state's label, or "Earlier
# review" for a document with no coding round; the service date as "6 Nov 2026" when it is a calendar date the page reads
# (app.js parseIsoDate: four-digit years from 0100), else "Not entered". Matching is strpos over both sides lower-cased in
# PostgreSQL's builtin pg_c_utf8 collation (PostgreSQL 17 or newer), the words a bound parameter, so nothing in them is a
# wildcard. The browser lower-cases some letters otherwise - a final sigma by its neighbours, a dotted capital I into two
# letters, and capitals newer than PostgreSQL 17's tables (Unicode 15.1), which leave them as they are (SEARCH_NEWER: 27
# of Unicode 16.0, U+1C89, U+A7CB, U+A7CC, U+A7DA, U+A7DC and Garay's U+10D50-U+10D65, and 28 of Unicode 17.0, U+A7CE,
# U+A7D2, U+A7D4 and Beria Erfe's U+16EA0-U+16EB8) - so when the words hold any of these, in either case, or the
# combining dot, both sides are also folded (translate: final sigma to sigma, each newer capital whose letter the words
# hold to the browser's small letter, the combining dot dropped; search_fold), and the search never finds fewer
# documents than the page's rule, more only there. That holds in a browser whose newer letters SEARCH_NEWER holds: one
# on a later Unicode release can lower-case a letter the search does not fold, until the table is extended (D-R2-42;
# API.md's known limits). The words are at most SEARCH_MAX_CHARS characters, not counting the combining dot above
# (U+0307): the one letter whose lower case is longer (U+0130, to i and U+0307) adds only that dot, so the count is the
# same before and after the page lower-cases the words (search_length).
# One statement returns up to 51 rows, newest first, along studio_enc_ws_time; then the list's own steps 2 and 3
# (list_rows_of). The text needs each row's revision kind and whether it has a round (and, for an earlier system's row,
# a file): each is looked up per row, as a one-row subquery, so the walk stops at the 51st match - a join made
# PostgreSQL hash every practice's revisions and sort the practice instead, and an EXISTS inside an expression may be
# planned as a hash of every practice's rounds. A document whose stored state is none of today's would match by its
# stored word, where the page draws it computed; none exists once the app phase has recomputed the states (R2-19's
# recorded risk).

JS_WHITE_SPACE = ('\t\n\x0b\x0c\r \xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f'
                  '\u205f\u3000\ufeff')  # what JavaScript's String.prototype.trim removes (measured on node 22)
# The capitals a browser lower-cases and PostgreSQL 17's tables (Unicode 15.1) do not, each to the letter the browser
# lowers it to, against PostgreSQL 17.11's pg_c_utf8: Unicode 16.0's (node 22.22.0 with ICU 77.1, and Chromium 147) and
# Unicode 17.0's (Chromium 153 with ICU 78). tests/test_lists.py checks over every code point that each engine present
# on its host, and a committed table of Chromium 153's, lower-cases no letter PostgreSQL leaves as it is that this table
# does not map the same way; a browser on a later Unicode release needs its letters added here (API.md's known limits).
SEARCH_NEWER = {'\u1c89': '\u1c8a', '\ua7cb': '\u0264', '\ua7cc': '\ua7cd', '\ua7da': '\ua7db', '\ua7dc': '\u019b',
                **{chr(cp): chr(cp + 0x20) for cp in range(0x10d50, 0x10d66)},  # and Garay's 22 capitals
                '\ua7ce': '\ua7cf', '\ua7d2': '\ua7d3', '\ua7d4': '\ua7d5',  # Unicode 17.0 (Chromium 153, ICU 78)
                **{chr(cp): chr(cp + 0x1b) for cp in range(0x16ea0, 0x16eb9)}}  # and Beria Erfe's 25 capitals
SEARCH_FOLDED = ('\u03a3\u03c3\u03c2\u0130\u0307'  # sigma (capital, small, final), dotted capital I, combining dot above
                 + ''.join(SEARCH_NEWER) + ''.join(SEARCH_NEWER.values()))  # and the newer letters, in either case
SEARCH_MAX_CHARS = 240  # not counting the combining dot above: a row's text is at most about 224 characters
# app.js's own words for the row (KIND_LABELS, INSURANCE_SHOWN, MONTHS' first three letters); tests/test_lists.py holds the
# rebuilt text to the shipped documentRow's (tests/frontend/row_text.cjs)
SEARCH_KIND_TEXT = {Revision.UPLOAD: 'Uploaded file', Revision.PASTE: 'Pasted text', DICTATED_KIND: DICTATED}
SEARCH_INSURANCE_TEXT = {'medicare': 'Medicare', 'medicaid': 'Medicaid', 'commercial': 'Commercial or other'}
SEARCH_MONTHS = 'JanFebMarAprMayJunJulAugSepOctNovDec'


def search_words(text) -> str:
    """The words a search looks for: ``text`` trimmed as the page trims what was typed (JavaScript's trim)."""
    return text.strip(JS_WHITE_SPACE)


def search_fold(words) -> tuple:
    """translate's (FROM, TO) for folding ``words`` and the rows: final sigma to sigma, each newer capital whose letter
    the words hold (in either case) to the browser's small letter, and the combining dot last, past TO's end, so dropped.
    A newer letter the words do not hold cannot take part in a match, so leaving it out changes nothing found - and
    translate reads FROM for every character of every row: all 27, always, doubled a folding search's time at 18,000
    documents (refutation round 1)."""
    held = [capital for capital, small in SEARCH_NEWER.items() if capital in words or small in words]
    return '\u03c2' + ''.join(held) + '\u0307', '\u03c3' + ''.join(SEARCH_NEWER[capital] for capital in held)


def search_length(words) -> int:
    """How long ``words`` are against SEARCH_MAX_CHARS: their characters, not counting the combining dot above (U+0307),
    so the same as typed and as the page lower-cases them (see above)."""
    return len(words) - words.count('\u0307')


def _sql_text(value) -> str:
    """A constant of this module as an SQL string literal."""
    return "'" + value.replace("'", "''") + "'"


def search_row_text_sql() -> str:
    """The SQL expression of a row's text (documentRow's, as above) over studio_encounter e, its current revision's kind
    d.kind and its service date d.sd (search_from_sql) - the one expression the search matches and tests/test_lists.py
    compares with the page's."""
    rounds, files = models.CodingRound._meta.db_table, models.SourceFile._meta.db_table
    has_round = f'(SELECT 1 FROM {rounds} r WHERE r.encounter_id = e.id LIMIT 1) IS NOT NULL'
    has_file = f'(SELECT 1 FROM {files} s WHERE s.encounter_id = e.id LIMIT 1) IS NOT NULL'
    title = f"COALESCE(NULLIF(btrim(e.title, %(space)s), ''), {_sql_text('Untitled document')})"
    upload, paste, dictated = (_sql_text(SEARCH_KIND_TEXT[kind]) for kind in (Revision.UPLOAD, Revision.PASTE,
                                                                              DICTATED_KIND))
    linked = (f'EXISTS (SELECT 1 FROM {dictation_models.DictationLink._meta.db_table} l '
              'WHERE l.revision_id = e.current_revision_id)')
    kind = (f"(CASE d.kind WHEN {_sql_text(Revision.UPLOAD)} THEN {upload} WHEN {_sql_text(Revision.PASTE)} THEN "
            f"(CASE WHEN {linked} THEN {dictated} ELSE {paste} END) "
            f"ELSE (CASE WHEN {has_file} THEN {upload} ELSE {paste} END) END)")
    shown = ' '.join(f'WHEN {_sql_text(key)} THEN {_sql_text(" · " + label)}'
                     for key, label in SEARCH_INSURANCE_TEXT.items())
    insurance = f"(CASE e.user_values ->> 'insurance' {shown} ELSE '' END)"
    labels = ' '.join(f'WHEN {_sql_text(key)} THEN {_sql_text(label)}' for key, label in state.LABELS.items())
    label = f'(CASE WHEN {has_round} THEN (CASE e.state {labels} ELSE e.state END) ELSE {_sql_text(STATE_LABELS[EARLIER])} END)'
    day, month, year = 'substr(d.sd, 9, 2)', 'substr(d.sd, 6, 2)', 'substr(d.sd, 1, 4)'
    leap = f'mod({year}::int, 4) = 0 AND (mod({year}::int, 100) <> 0 OR mod({year}::int, 400) = 0)'
    calendar = (f"{day} <= '28' OR ({month} = '02' AND {day} = '29' AND {leap}) OR ({month} <> '02' AND ({day} <= '30' "
                f"OR {month} IN ('01', '03', '05', '07', '08', '10', '12')))")
    written = (f"ltrim({day}, '0') || ' ' || substr({_sql_text(SEARCH_MONTHS)}, {month}::int * 3 - 2, 3) || ' ' || "
               f"ltrim({year}, '0')")
    date = (f"(CASE WHEN d.sd ~ '^[0-9]{{4}}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$' AND d.sd >= '0100' THEN "
            f"(CASE WHEN {calendar} THEN {written} ELSE 'Not entered' END) ELSE 'Not entered' END)")
    return f'({title} || {kind} || {insurance} || {label} || {date})'


def search_from_sql() -> str:
    """What the row text is read over: studio_encounter e, with d.kind - its current revision's kind, looked up per
    document by its primary key (a join let PostgreSQL hash every practice's revisions instead of walking
    studio_enc_ws_time) - and d.sd, the service date by listed_date's rule, else NULL."""
    encounters, revisions = models.Encounter._meta.db_table, Revision._meta.db_table
    held = ' '.join(f"WHEN jsonb_typeof(e.user_values -> '{key}') = 'string' AND e.user_values ->> '{key}' <> '' "
                    f"THEN e.user_values ->> '{key}'" for key in LISTED_DATE_KEYS)
    kind = f'(SELECT v.kind FROM {revisions} v WHERE v.id = e.current_revision_id)'
    return f'{encounters} e CROSS JOIN LATERAL (SELECT {kind} AS kind, CASE {held} END AS sd) d'


def _search_sql(fold, later) -> str:
    """The search's one statement: the practice's live documents, newest first along studio_enc_ws_time, from the
    cursor's position when ``later``, whose row text holds the words; folded both sides when ``fold``."""
    hay = f'lower({search_row_text_sql()} COLLATE "pg_c_utf8")'
    needle = 'lower(CAST(%(words)s AS text) COLLATE "pg_c_utf8")'
    if fold:
        hay, needle = (f'translate({side}, %(fold_from)s, %(fold_to)s)' for side in (hay, needle))
    keyset = (' AND e.created_at <= %(moment)s AND (e.created_at < %(moment)s OR (e.created_at = %(moment)s AND '
              'e.id < %(key)s))') if later else ''
    return (f'SELECT e.id, e.title, e.state, e.user_values, e.created_at, d.kind FROM {search_from_sql()} '
            f'WHERE e.workspace_id = %(workspace)s AND e.destroyed_at IS NULL{keyset} AND strpos({hay}, {needle}) > 0 '
            f'ORDER BY e.created_at DESC, e.id DESC LIMIT %(limit)s')


def search_page(membership, words, before=None) -> dict:
    """One page of POST /api/encounters/search (see above) of ``membership``'s practice: the documents whose row holds
    ``words`` (search_words', at most SEARCH_MAX_CHARS by search_length, storable - the API reads them first), 50 a page
    from the cursor ``before`` (None: the first page). {'encounters': rows, 'next': the next page's cursor or None,
    'total': None}."""
    position = paging.parse(before) if before is not None else None
    if not isinstance(words, str) or not words or search_length(words) > SEARCH_MAX_CHARS or '\x00' in words or (
            before is not None and position is None):
        raise ValueError('search_page is given words and a cursor the API has read.')
    fold_from, fold_to = search_fold(words)
    params = {'workspace': membership.workspace_id, 'words': words, 'space': JS_WHITE_SPACE,
              'fold_from': fold_from, 'fold_to': fold_to, 'limit': LIST_PAGE_ROWS + 1}
    if position is not None:
        params['moment'], params['key'] = position
    with connection.cursor() as cursor:
        cursor.execute(_search_sql(any(ch in words for ch in SEARCH_FOLDED), position is not None), params)
        found = [dict(zip(LIST_FIELDS, row)) for row in cursor.fetchall()]
    values = models.Encounter._meta.get_field('user_values')
    for row in found:  # jsonb comes back as its text, as for any JSONField read: decoded by the field itself
        if isinstance(row['user_values'], str):
            row['user_values'] = values.from_db_value(row['user_values'], None, connection)
    shown = found[:LIST_PAGE_ROWS]
    more = len(found) > LIST_PAGE_ROWS
    return {'encounters': list_rows_of(shown),
            'next': paging.cursor_of(shown[-1]['created_at'], shown[-1]['pk']) if more else None, 'total': None}


# --- the document and its view ----------------------------------------------------------------------------------------------

def original_file(encounter):
    """The encounter's uploaded original (its first file), or None for pasted text."""
    return encounter.files.order_by('uploaded_at', 'pk').first()


def signed_note(encounter):
    """The signature, with its dictation, a pasted document was made from (dictation.handoff's DictationLink), or None for
    any other document: the one its first revision is linked to. An addendum it was coded with is linked too, to the later
    revision it came in with (dictation.handoff.code_with_addenda)."""
    return (dictation_models.NoteSignature.objects.select_related('dictation')
            .filter(link__revision__encounter_id=encounter.pk, link__revision__number=1).first())


ADDED_TO = 'adds_to__link__revision__encounter_id'  # an addendum's: the document its first document's text became


def signed_addenda(**to):
    """The signed addenda (Dictation.adds_to), oldest first, limited by ``to``: one begun and not signed is its doctor's
    alone, and nothing here ever tells of it."""
    return dictation_models.Dictation.objects.filter(signed_at__isnull=False, **to).order_by('signed_at', 'pk')


def addenda_left_out(**to):
    """Those of signed_addenda their document's codes were made without. One it was coded with is linked to that very
    document (addenda_coded), and of it nothing of this is said."""
    return signed_addenda(**to).exclude(link__revision__encounter_id=F(ADDED_TO))


def signed_stamp(moment, zone):
    """When an addendum was signed, or everyone on a visit had agreed, wherever it is said: ``moment`` as that document
    says it, in the ``zone`` it was started in (Dictation.time_zone, DA-27) and naming it, so that beside a time of
    another zone it reads as earlier or later as it was; None while no time can be told."""
    try:
        return printzone.stamp(moment, zone)
    except printzone.ZoneUnavailable:
        return None


def addenda(encounter) -> list:
    """The signed addenda to the dictated note this document was made from, oldest first, which its codes were made
    without: each one's id (/signed/<id>/pdf) and when it was signed (signed_stamp)."""
    return [{'id': str(one.pk), 'signed': signed_stamp(one.signed_at, one.time_zone)}
            for one in addenda_left_out(**{ADDED_TO: encounter.pk})]


def addenda_coded(encounter) -> list:
    """The signed addenda the document's codes were made with (dictation.handoff.code_with_addenda: each then has a link of
    its own to a later revision of the document), told as ``addenda`` tells the others."""
    return [{'id': str(one.pk), 'signed': signed_stamp(one.signed_at, one.time_zone)}
            for one in signed_addenda(adds_to__isnull=False, link__revision__encounter_id=encounter.pk)]


def addenda_word(count) -> str:
    return 'addendum' if count == 1 else 'addenda'


def agent_on_real_documents(user) -> bool:
    """Whether ``user`` is the automated agent on a site that holds real documents, where a person codes a note again with
    its addenda (dictation.handoff.code_with_addenda, which refuses it there, and the page, which then offers it none)."""
    return not settings.SYNTHETIC_ONLY and getattr(user, 'actor_kind', None) == models.User.AGENT


# why Dictation's store refuses a file that says nothing against it (dictation.audio_store.REASONS): an OSError, as for an
# original. Any other reason is a file that is not the one signed
_NOT_READ_NOW = {'no_key': StoreKeyUnavailable, 'missing': FileNotFoundError, 'unreadable': OSError}


def signed_file(signature, fmt) -> tuple:
    """(the NoteFile, its bytes) of what ``signature`` signed, as printed then, 'pdf' or 'docx': the practice's record, for
    each of its members and its exports (D452). storage.OriginalCorrupted when the stored file is not the one signed,
    OSError when it cannot be read: storage.StoreKeyUnavailable when its key cannot be had."""
    row = dictation_models.NoteFile.objects.get(signature_id=signature.pk, fmt=fmt)
    try:
        return row, dictation_store.read_note_file(signature.dictation, row.stored_name, row.sha256)
    except dictation_store.StoreRefused as refused:
        raise _NOT_READ_NOW.get(refused.reason, OriginalCorrupted)(f'A signed note: {refused}') from None


def _root_revision(encounter):
    """The revision the document is (an earlier system's addendum revision stands on its parent's document). One that is
    not loaded yet is read with ``dictated``, whether a signed dictation made it: no statement of its own (D-F-23)."""
    if encounter.current_revision_id and not models.Encounter.current_revision.is_cached(encounter):
        encounter.current_revision = Revision.objects.annotate(dictated=Exists(
            dictation_models.DictationLink.objects.filter(revision=OuterRef('pk')))).get(pk=encounter.current_revision_id)
    revision, steps = encounter.current_revision, 0
    while revision is not None and revision.kind == Revision.ADDENDUM and revision.parent_id and steps < 1000:
        revision, steps = revision.parent, steps + 1
    return revision


def made_by_dictation(encounter) -> bool:
    """Whether a signed dictation made this document: read with its revision (_root_revision), or asked, one statement,
    when the revision was loaded without it."""
    dictated = getattr(_root_revision(encounter), 'dictated', None)
    return signed_note(encounter) is not None if dictated is None else dictated


def converted_view(encounter):
    """The newest round of the encounter that stored the PDF its Word document - or, from release 4.6, any other
    converted upload - was converted to, or None: the record of what a round read, which the record bundle and the
    operator's console keep. The doctor's page reads shown_view."""
    return (Round.objects.filter(encounter_id=encounter.pk, view_pdf_storage_name__isnull=False)
            .exclude(view_pdf_storage_name='').order_by('-number').first())


def shown_view(encounter):
    """The converted PDF the doctor's page shows and downloads (document_json, view_source, download_content): the newest
    round that stored one, unless that round, or a round after it, ended failed on the Word file itself, when there is
    none: CONVERT (the file refused - R2-28 step 7, C8, at a later round - or not converted), or DOCUMENT with no view of
    its own (its own fresh conversion refused before it was stored: past the store's limit, jobs._keep_view, or past the
    send limit, fable.document._pdf_document - integrated refutation round 1, I1-18). A refused file then reads as one
    refused at its first round: no view (?view=1 404, a kept tag included; view_conversion null), the PDF download 409
    OriginalOnly, the Word file by name only (integrated refutation round 1, bypass-0 and failclosed-0). A failure of
    any other kind is not the Word file's and masks nothing (STORAGE included: a retry codes the file again), nor does a
    DOCUMENT beside a view the round stored (that view is the conversion the round itself read), and a later round that
    stores a view of its own shows it again. One statement, as converted_view."""
    newest = (Round.objects.filter(encounter_id=encounter.pk)
              .filter((Q(view_pdf_storage_name__isnull=False) & ~Q(view_pdf_storage_name=''))
                      | Q(state=Round.FAILED, failure_kind__in=(CONVERT, DOCUMENT)))
              .order_by('-number').first())
    if newest is None or (newest.state == Round.FAILED and (
            newest.failure_kind == CONVERT or (newest.failure_kind == DOCUMENT and not newest.view_pdf_storage_name))):
        # CONVERT hides even a view the round recorded (a resumed round refused at its check fails CONVERT beside it);
        # DOCUMENT only where the round stored none
        return None
    return newest


def safe_name(name, fallback='original') -> str:
    return re.sub(r'[^A-Za-z0-9._-]+', '_', name or '')[:120] or fallback


def converted_name(source) -> str:
    """The file name a Word document's converted PDF is served under: the Word file's name with .pdf (and so every
    converted upload's, release 4.6)."""
    stem = (source.original_name or 'document').rsplit('.', 1)[0]
    return safe_name(f'{stem}.pdf', 'document.pdf')


def _converted_file(view):
    """The stored converted PDF of ``view`` (a round with view_pdf_*), as storage.read_original reads a file."""
    return SimpleNamespace(storage_name=view.view_pdf_storage_name, sha256=view.view_pdf_sha256)


class Shown(NamedTuple):
    """What the in-page viewer shows (release 2, R2-15), read from the rows alone: the stored file it serves (a
    SourceFile, or a Word document's converted view: anything with storage_name and sha256) - or None for a paste, whose
    ``text`` it is - the content type it is served as and its file name; and for a Word document's converted view the
    name of the stored conversion (view_conversion_of), which the view's answers carry so the page draws only the
    conversion its detail names (integrated refutation round 2, I2-1)."""
    stored: object
    text: Optional[str]
    content_type: str
    filename: str
    conversion: Optional[str] = None


def view_source(encounter) -> Optional[Shown]:
    """What GET /api/encounters/<id>/original?view=1 shows, by view_content's own branches, or None when there is
    nothing to show - reading no stored file: the original PDF or text file, the pasted text, or for a Word document the
    PDF the coding review read (shown_view: none once a later round refused the file) - and from release 4.6 (R46-F) for
    every other converted kind alike (storage.CONVERTED_TYPES: an old Word, RTF or OpenDocument file, a photo or
    scan)."""
    source = original_file(encounter)
    if source is None:
        revision = _root_revision(encounter)
        if revision is None or revision.kind != Revision.PASTE:
            return None
        return Shown(None, revision.pasted_text or '', TEXT_SERVED, 'pasted-text.txt')
    if source.media_type == PDF:
        return Shown(source, None, PDF, safe_name(source.original_name))
    if source.media_type == TEXT:
        return Shown(source, None, TEXT_SERVED, safe_name(source.original_name))
    if source.media_type in CONVERTED_TYPES:
        view = shown_view(encounter)
        if view is None:
            return None
        return Shown(_converted_file(view), None, PDF, converted_name(source), view_conversion_of(encounter, view))
    return None


def view_bytes(encounter, shown) -> bytes:
    """The bytes of ``shown`` (view_source's): its stored file read and checked against its recorded sha256
    (read_own_original: storage.OriginalCorrupted when it no longer matches, OSError when it cannot be read), or the
    pasted text as UTF-8."""
    if shown.stored is None:
        return shown.text.encode('utf-8')
    return read_own_original(encounter.workspace_id, shown.stored)


def view_content(encounter):
    """(bytes, content type, file name) the in-page viewer shows, or None when there is nothing to show: the original
    PDF or text file, the pasted text, or for a Word document the PDF the coding review read. A stored file that no
    longer matches its sha256 raises storage.OriginalCorrupted. Built from view_source and view_bytes (release 2,
    R2-15); the record bundle reads it."""
    shown = view_source(encounter)
    if shown is None:
        return None
    return view_bytes(encounter, shown), shown.content_type, shown.filename


# --- the document's download (release 1, C6) --------------------------------------------------------------------------
# A Word document someone else uploaded can carry links, embedded objects and field codes that Word on the reader's
# computer acts on (UP-6), so its download is the PDF the coding review read - the file the in-page view shows. The Word
# file itself is served only when asked for by name (?format=original), after the page's warning (Lane 2, app.js); a
# Word document with no converted PDF yet is refused until then (OriginalOnly). Every download is recorded with the
# format it served (C1: member.download; ops.original). Release 4.6 (R46-F): an old Word, RTF or OpenDocument file can
# carry the same, and is downloaded the same way (storage.WORD_TYPES); a photo or scan downloads as itself, as a PDF
# does - its in-page view is the PDF made of it.

ORIGINAL, CONVERTED = 'original', 'converted_pdf'  # the formats a download is recorded with
# a media type's download extension: the last suffix that names it (release 4.6: image/jpeg as jpg, image/tiff as tiff -
# studio.fable.formats.SUFFIXES' order)
EXTENSIONS = {media_type: suffix.lstrip('.') for suffix, media_type in ALLOWED_SUFFIXES.items()}
ORIGINAL_ONLY = ('This document has no PDF copy yet. Download the original file instead: it can contain links and '
                 'embedded content.')


class OriginalOnly(Exception):
    """A Word document with no converted PDF yet: its download is the Word file, asked for by name (format=original)."""


class Download(NamedTuple):
    data: bytes
    content_type: str
    filename: str  # the member's file name (the operator's is encounter-<reference>.<extension>: studio.operator)
    fmt: str  # ORIGINAL or CONVERTED; a dictated note's: signed_pdf or signed_docx
    sha256: str
    extension: str


def download_content(encounter, *, original=False, recorded=False) -> Optional[Download]:
    """The document's download (see above), or None for a paste, which has none - but a dictated note's is its signed PDF,
    and with ``original`` its signed Word file (D452; the doctor's pages only, never ``recorded``). A stored file that no longer matches
    its sha256 raises storage.OriginalCorrupted; a Word document with no converted PDF yet raises OriginalOnly unless
    ``original`` asks for the Word file - the doctor's, by shown_view (none once a later round refused the file); with
    ``recorded`` (the operator's console), the record's, by converted_view."""
    source = original_file(encounter)
    if source is None:
        signature = None if recorded else signed_note(encounter)
        if signature is None:
            return None
        row, data = signed_file(signature, 'docx' if original else 'pdf')
        return Download(data, ALLOWED_SUFFIXES[f'.{row.fmt}'], safe_name(row.download_name, f'note.{row.fmt}'),
                        f'signed_{row.fmt}', row.sha256, row.fmt)
    if source.media_type in WORD_TYPES and not original:
        view = converted_view(encounter) if recorded else shown_view(encounter)
        if view is None:
            raise OriginalOnly(ORIGINAL_ONLY)
        return Download(read_own_original(encounter.workspace_id, _converted_file(view)), PDF, converted_name(source),
                        CONVERTED,
                        view.view_pdf_sha256, 'pdf')
    return Download(read_own_original(encounter.workspace_id, source), source.media_type, safe_name(source.original_name),
                    ORIGINAL, source.sha256,
                    EXTENSIONS.get(source.media_type, 'bin'))


def view_conversion_of(encounter, view) -> str:
    """The name the doctor's page knows the converted PDF ``view`` serves by (``view``: a round with view_pdf_*, as
    shown_view answers): a UUID derived with the site's key from the document and the stored file's name - never the
    file's bytes, a hash of them or any words - so it names the stored file served, and nothing about its content. A
    later round that reads back the same stored file (a reuse: jobs._keep_view records the file an earlier round stored)
    keeps it; one that converts the file again stores another file, and another name (integrated refutation round 2,
    viewer-1)."""
    return str(uuid.UUID(salted_hmac('studio.customer.view_conversion', f'{encounter.pk}:{view.view_pdf_storage_name}',
                                     algorithm='sha256').hexdigest()[:32]))


def document_json(encounter, page_facts=None) -> dict:
    """The document block: what was uploaded or pasted, its download (an upload's) and its in-page view.
    ``page_check`` (release 4.5): the page check of the round shown (studio.pagecheck.page_check of ``page_facts``, the
    round row's own column, already loaded: no statement), null when there is none (a paste, a text file, a round not
    yet at its check, a round coded by release 4.4).
    ``view_conversion`` names the stored conversion a Word document's view serves (view_conversion_of shown_view), null
    for any other document and for a Word document with no view: a later round that converts the file again (R2-28 step
    7, C8) serves another PDF at the same view_url, so the page redraws its viewer whole when this changes (integrated
    refutation round 1, viewer-0) - and only then: a later round that reads back the same file names the same
    conversion, so the page keeps its viewer, its zoom and its place (integrated refutation round 2, viewer-1).
    shown_view is read once, as before: no statement is added. ``addenda``: the signed addenda to a dictated note its codes
    were made without (one statement asks for them); a document with none is served without the key, as before. Once a note
    was coded with its addenda, ``addenda_coded`` names those (one statement, asked of no other document), the text shown
    is the note's and then theirs, and ``view_conversion`` names that text by its revision, so the page redraws its viewer
    when it changes."""
    base = f'/api/encounters/{encounter.pk}/original'
    source = original_file(encounter)
    if source is None:
        revision = _root_revision(encounter)
        text = revision.pasted_text if revision is not None and revision.kind == Revision.PASTE else None
        # a dictated note: its text is shown and coded, and its download is the note as signed
        dictated = made_by_dictation(encounter)
        joined = dictated and revision.number > 1  # its text is the note's and then its addenda's
        told = {'addenda': addenda(encounter) if dictated else [],
                'addenda_coded': addenda_coded(encounter) if joined else []}
        return {'name': DICTATED if dictated else None, 'media_type': TEXT,
                'size': len(text.encode('utf-8')) if text is not None else None, 'kind': Revision.PASTE,
                'original_url': base if dictated else None, 'view_url': f'{base}?view=1' if text is not None else None,
                'view_media_type': TEXT if text is not None else None, 'converted': False,
                'view_conversion': str(revision.pk) if joined else None,
                'page_check': pagecheck.page_check(page_facts), **{key: rows for key, rows in told.items() if rows}}
    view_type, converted, conversion = None, False, None
    if source.media_type in (PDF, TEXT):
        view_type = source.media_type
    elif source.media_type in CONVERTED_TYPES:  # release 4.6: every kind made into a PDF, a Word file's as before
        shown = shown_view(encounter)
        if shown is not None:
            view_type, converted, conversion = PDF, True, view_conversion_of(encounter, shown)
    return {'name': source.original_name, 'media_type': source.media_type, 'size': source.size,
            'kind': Revision.UPLOAD, 'original_url': base, 'view_url': f'{base}?view=1' if view_type else None,
            'view_media_type': view_type, 'converted': converted, 'view_conversion': conversion,
            'page_check': pagecheck.page_check(page_facts)}


# --- the round: progress, codes, questions -------------------------------------------------------------------------------------

def phase(round_) -> str:
    if round_ is None:
        return EARLIER
    if round_.state in (Round.QUEUED, Round.RUNNING):
        if round_.checker_result is not None:
            return ANSWERING  # release 3: the codes and the second check are in: the answer step runs (or waits)
        if round_.reader_result is not None:
            return CHECKING  # the reader's answer is in: the checker is next (or waiting for a slot)
        return READING if round_.state == Round.RUNNING else QUEUED
    return {Round.DONE: DONE, Round.FAILED: FAILED, Round.CANCELLED: STOPPED}.get(round_.state, FAILED)


def progress_json(encounter, round_, can_review: bool, now, running=None, withdrawn=False) -> dict:
    """The progress block. ``running``: whether a job of the encounter is queued or running (jobs.busy), when the caller
    has read it (encounter_json reads it once for the progress, the answers and the date's correction); else read here.
    ``withdrawn`` (release 3): whether the latest round is one stopped with a found answer CPT Studio withdrew
    (withdrawn_stop), which is never resumed: it is shown as a failed round - its own sentence, release 2's Retry
    exactly when decisions.retry_offered offers it (retry_now, from what the page has read), never Resume (the lead's
    decisions-4 A-Q3)."""
    current = FAILED if withdrawn else phase(round_)
    busy = current in BUSY_PHASES
    stopping = busy and encounter.stopped_at is not None
    message, error = '', None
    if round_ is None:
        message = EARLIER_MESSAGE
    elif stopping:
        message = STOPPING_MESSAGE
    elif busy and jobs.worker_responding(now=now) is False:
        message = PAUSED_MESSAGE
    elif current == STOPPED:
        message = STOPPED_MESSAGE if encounter.stopped_at is not None else INTERRUPTED_MESSAGE
    if current == FAILED:
        error = {'text': WITHDRAWN_STOP_TEXT if withdrawn else (_specialty_text(round_) or round_.error
                                                                 or jobs.FAILURE_TEXT[jobs.FAILED])}
    if running is None:
        running = jobs.busy(encounter) if round_ is not None else False
    return {'phase': current, 'busy': busy,
            'started_at': iso(round_.started_at) if round_ is not None else None,
            'finished_at': iso(round_.finished_at) if round_ is not None else None,
            'server_time': iso(now), 'message': message,
            'can_stop': can_review and busy and not stopping,
            # a send of the round that awaits an operator's reconcile is never offered again (jobs.resume refuses it)
            'can_resume': can_review and current == STOPPED and not running and not jobs.awaiting_reconcile(round_),
            'can_retry': can_review and retry_now(encounter, round_, running, withdrawn),
            'error': error}


def _specialty_text(round_) -> Optional[str]:
    """D572: a round the specialty check stopped shows its sentence and, when the check verified the words of another
    specialty's care in the document, those words and their page (CHOSEN_TEXT's form, through shown()): the record's
    column is loaded with the round, so no statement. None for any other round."""
    found = specialty.quote_of(round_)
    if found is None:
        return None
    quote, page = found
    words = (CHOSEN_TEXT.format(text=shown(quote), page=page) if page is not None
             else CHOSEN_TEXT_NO_PAGE.format(text=shown(quote)))
    return f'{round_.error} {words}.'


def retry_now(encounter, round_, running: bool, withdrawn: bool) -> bool:
    """decisions.retry_offered's answer, from what the page has already read (D-F-23: a detail at most 22 statements, a
    poll 19; refutation round 1, contract-1). For a failed or a cancelled latest round, retry_offered would read again
    what the page holds: ``running`` (jobs.busy, read once for the progress, the answers and the date) and, for a
    cancelled round, jobs.retryable's rule - lane A's automatic_carries_withdrawn, which the page has already asked with
    the withdrawn ids it read (``withdrawn``: withdrawn_stop); only the reconcile is read here, as retry_offered reads it.
    Any other round (none, queued, running, done) is retry_offered's own: it reads nothing more for them but an earlier
    review's jobs. tests.test_customer_r3 RetryNowTests holds the two equal in every state."""
    if round_ is not None and round_.state in (Round.FAILED, Round.CANCELLED):
        # jobs.retryable's rule: never a document its practice chose not to code (D572)
        retryable = ((round_.state == Round.FAILED and round_.failure_kind != state.SPECIALTY_NOT_CODED)
                     or bool(withdrawn))
        return (retryable and round_.failure_kind != jobs.CEILING and not running
                and not jobs.awaiting_reconcile(round_))
    return decisions.retry_offered(encounter, round_)


def citation_index(round_) -> dict:
    """{line: [(text, page)]} of the round's citations, each line's reader citations then its checker's - but for those
    on a page its page check says has no text, which are no line's (citations_index). The round's own loaded columns: no
    statement."""
    return citations_index(round_.citations, getattr(round_, 'page_facts', None))


def citations_index(citations, page_facts=None) -> dict:
    """citation_index's reading of a round's ``citations`` as stored - or, release 4.7, as the coding stage is about
    to store them (studio.quotecheck reads its lines' quotes before the done write, by this one rule).

    Release 5.1 (R51-1): a citation on a page the round's page check (``page_facts``) calls a picture or drawn text, with
    no typed words outside its edge bands (pagecheck.bare_pages), is left out of its line. The page's words are in its
    image, so the API can only have cited what the file holds beside them, such as a fax line at its edge: not the
    document's words for a line. A typed page over a letterhead picture keeps its citations, for its words are typed. A
    line with no other citation is therefore uncited (cited): it shows the coding review's own quotes and its pages are
    read again.
    The citation is filed under DOCUMENT_KEY, as one no line's section holds is: no surface shows it, but it is still
    words the file holds, so a quote of them stays as the document has it (verbatim; the owner's rule of 2026-12-19).
    The stored citations never change. Nothing is left out with no page check, or one that did not run, nor a citation
    with no page. Known limits: a line that also has a citation on another page keeps that one alone and stays cited, so
    its quotes from the scanned page are neither shown nor read again; and a citation is judged by its first page, the
    only one stored, so one that runs on from a typed page into a scan's fax line stays, and one that runs on from a
    fax line into a typed page is left out."""
    index: dict = {}
    citations = citations if isinstance(citations, dict) else {}
    bare = pagecheck.bare_pages(page_facts)
    for key, items in citations.items():
        if not isinstance(key, str) or not isinstance(items, list):
            continue
        for item in items:
            if isinstance(item, dict) and isinstance(item.get('text'), str) and item['text'].strip():
                holder = fable_result.DOCUMENT_KEY if _page(item.get('page')) in bare else key
                index.setdefault(holder, []).append((item['text'], item.get('page')))
    return index


def _page(value) -> Optional[int]:
    return value if type(value) is int and value > 0 else None


def cited(row, index) -> bool:
    """Whether a line's quotes are the API's citations - citation_index holds some for its line - rather than the
    coding review's own: the one rule quotes(), the line's page note (page_note) and the reports
    (studio.physician_report) read (release 4.5)."""
    line = row.get('line') if isinstance(row, dict) else None
    return isinstance(line, str) and bool(index.get(line))


# --- the document's own words (release 4.7; the owner's rule of 2026-12-19) --------------------------------------------
# The vendor-name filter (shown) keeps the AI vendors' and models' names out of what CPT Studio and its coding review
# write; it is not for the document's own words. A line's citations are those words as the API located them in the file
# (fable.result.citations: the cited_text it returned, which no model writes), and have always been shown exactly. A
# line with none shows the coding review's own quotes - a model's words - through the filter, unless one is VERBATIM:
# character for character, as whole words, inside a passage the API cited from the same document in the same round, on
# its page (verbatim). Such a quote is words the customer's own document holds, so showing it as stored names nothing the
# document does not; every other quote - reworded, re-spaced, re-cased, a piece of a word, on another page, or written
# from nothing ("Reviewed by Claude" with no passage holding it) - is filtered as before. The second reading of a page
# image (studio.quotecheck: a model's reading, never a match with the file) verifies nothing here, and nor do the page
# check's facts (studio.pagecheck), which hold no word: a quote from a page the API could cite nothing of stays filtered.


def _seen(text: str, at: int, step: int) -> str:
    """The character a reader sees at ``at`` in ``text``, or beyond it going ``step`` (-1 back, 1 on): the first one
    that is not drawn as nothing - read past every character shown() reads a name past (invisible: the default-ignorable
    code points, assigned or not, every format character, the interlinear annotation marks, the object replacement
    character and the control characters a browser draws as nothing; release 4.7's repair of DQLE-1, the lead's D1154);
    '' past either end. A control character between two words in a passage therefore joins them for the whole-word test
    (the safe side: a quote ending there stays filtered)."""
    while 0 <= at < len(text):
        if not invisible(text[at]):
            return text[at]
        at += step
    return ''


def _in_a_word(ch: str) -> bool:
    """Whether ``ch`` is part of a word: a letter, a digit or a combining mark (which belongs to the letter before it)."""
    return bool(ch) and (ch.isalnum() or unicodedata.category(ch).startswith('M'))


def verbatim(text, page, index) -> bool:
    """Whether ``text`` - one of the coding review's own quotes, naming ``page`` - is the document's own text: it lies,
    character for character and as whole words, inside a passage the API cited from the document in the same round
    (``index``: citation_index's - every key, a line's, the second check's and _document's) whose page is the quote's
    own (a passage with no page - a text document's - on any page). Nothing is folded: case, white space and invisible
    characters must all be the passage's. A quote whose first or last letter, digit or combining mark runs on into one
    of the passage's - read past every character drawn as nothing (_seen) - is a piece of a word, never the document's
    text ("Claude" in "Claudette"; "Astra" before an invisible joiner, or an unassigned default-ignorable code point
    such as U+2065, and "Zeneca"). Read from the round's stored citations alone: no statement, no file."""
    if not isinstance(text, str) or not text.strip() or not isinstance(index, dict):
        return False
    first, last, wanted = _seen(text, 0, 1), _seen(text, len(text) - 1, -1), _page(page)
    for passages in index.values():
        for passage, cited_page in passages:
            if _page(cited_page) is not None and _page(cited_page) != wanted:
                continue
            start = passage.find(text)
            while start >= 0:
                end = start + len(text)
                if not (_in_a_word(first) and _in_a_word(_seen(passage, start - 1, -1))) and not (
                        _in_a_word(last) and _in_a_word(_seen(passage, end, 1))):
                    return True
                start = passage.find(text, start + 1)
    return False


VERBATIM_MARK = 'verbatim@1'  # quote_mark's part for a round whose PDF prints a verbatim quote as stored (the rule above)
LEFT_OUT_MARK = 'left-out@1'  # its part for a round one of whose lines has a citation left out (release 5.1, R51-1)


def _shown_quote(text: str, page, index) -> tuple:
    """(words, as_written) - one of the coding review's own quotes as every surface shows it (the owner's rule of
    2026-12-19), and the one decision every surface reads (release 4.7's repair of R47DQ-CLIN-3, the lead's D1154): as
    stored, as_written True, when the filter would change it and it is verbatim - the document's own words -, else
    through shown(), as before, as_written False. The page, the API and record.json show the words (_quoted); the PDF
    prints them by the same decision (quote_verbatim, carried by studio.exports' snapshot), never deciding again."""
    filtered = shown(text)
    if filtered != text and verbatim(text, page, index):
        return text, True
    return filtered, False


def quotes(row, index) -> list:
    """A line's quotes: its citations (the document's own words, verified by the API, shown exactly), or only when it
    has none (cited), the evidence quotes its JSON gave (written by the coding review, so shown through shown() - but
    one that is the document's own text, verbatim, as stored: _shown_quote); each passage once. Release 4.7: built with
    quote_reads in one loop (_quoted), so the two cannot drift."""
    return _quoted(row, index)[0]


def quote_verbatim(row, index) -> list:
    """Release 4.7's repair (R47DQ-CLIN-3, the lead's D1154): for each of the line's quotes as quotes() shows them, in
    the same order, whether it is shown as stored because it is the document's own text, verbatim, where the filter
    would have changed it (_shown_quote's decision; False for a citation and for every quote shown through shown()).
    Built in quotes()'s own loop (_quoted), so the PDF prints each quote by the decision the page made for it: as stored
    when True, through physician_report.said when False."""
    return _quoted(row, index)[2]


def quote_reads(row, index) -> Optional[list]:
    """Release 4.7 (R47-3, R47-6): what the quote check's second reading of the page images found for each of the
    line's quotes as quotes() shows them - one answer word per shown quote, in the same order: the worst among the
    evidence quotes merged into it (studio.fable.quotecheck.worst: not_on_page, unreadable, not_read, other_words,
    as_written) - or None for a line the check never read (no page_reading) and for a cited line. A stored reading whose
    length is not its evidence's, or that was not made (its why), reads not_read for every quote, never on the page.
    None too for a line one of whose quotes shown() rewrote (R47B-CLIN-1, the lead's D1095): the words shown are not
    the words the reading read, so no surface presents them as read on the page (_quoted). A verbatim quote, shown as
    stored (the owner's rule of 2026-12-19), is the words the reading read, so it keeps its reading."""
    return _quoted(row, index)[1]


def _reading_answers(row) -> Optional[dict]:
    """{evidence position: answer word} of the line's stored reading (studio.quotecheck's page_reading), or None for a
    line with none. Every position not_read when the record does not match the evidence or the reading was not made."""
    reading = row.get(KEY_READING) if isinstance(row, dict) else None
    if not isinstance(reading, dict):
        return None
    evidence = row.get('evidence') if isinstance(row.get('evidence'), list) else []
    answers = reading.get('quotes')
    whole = isinstance(answers, list) and len(answers) == len(evidence) and reading.get('why') == ''
    return {position: answers[position] if whole and answers[position] in fable_quotecheck.READINGS
            else fable_quotecheck.NOT_READ for position in range(len(evidence))}


def _reading_places(row, answers) -> dict:
    """{evidence position: place} of the line's stored reading (release 5.1, R51-2): where on its page the reading found
    each quote it answered as_written or other_words - a box studio.fable.quotecheck.place reads, else left out. {} for
    a record with no 'places' (every one before release 5.1) or one that does not match the evidence. ``answers``:
    _reading_answers' words, which no place changes (R51-3)."""
    reading = row.get(KEY_READING) if isinstance(row, dict) else None
    places = reading.get('places') if isinstance(reading, dict) else None
    if not answers or not isinstance(places, list) or len(places) != len(answers):
        return {}
    found = {position: fable_quotecheck.place(box) for position, box in enumerate(places)}
    return {position: box for position, box in found.items()
            if box is not None and answers[position] in fable_quotecheck.ON_THE_PAGE}


def _quoted(row, index) -> tuple:
    """(quotes(), quote_reads(), quote_verbatim(), places) of one line, in one loop: each shown quote once, beside it
    the worst answer of the evidence quotes merged into it (none for a cited line or a line with no reading), whether it
    is shown as stored by the owner's rule (the decision of the first quote merged into it, whose words are the ones
    shown) and, release 5.1 (R51-2), the first place among those quotes (_reading_places) - None for none, and where the
    worst answer did not find the quote, so no place stands beside "not on the page" - and no list where there are no
    answers.
    R47B-CLIN-1 (the lead's D1095): no answers either for a line one of whose quotes the vendor-name filter (shown)
    rewrote - "organ of Corti" is shown "organ of the system" - for the reading read the stored words, never the shown
    ones: such a line's quotes carry no reading and its note is the one a line with no reading has
    (studio.pagecheck.note), so no rewritten words are ever presented as read on the page. The owner's rule of
    2026-12-19: a quote that is the document's own text, verbatim, is shown as stored (_shown_quote) - so it is never
    rewritten, and a line whose every rewritten quote is verbatim keeps its reading; a quote still rewritten still takes
    the line's reading away."""
    is_cited = cited(row, index)
    answers = None if is_cited else _reading_answers(row)
    where = _reading_places(row, answers)
    found = [(text, page, None, False) for text, page in index[row['line']]] if is_cited else []
    for position, item in enumerate(() if is_cited else row.get('evidence') or ()):
        if isinstance(item, dict) and isinstance(item.get('quote'), str) and item['quote'].strip():
            text, as_written = _shown_quote(item['quote'], item.get('page'), index)
            found.append((text, item.get('page'), position, as_written))
    if answers is not None and any(text != row['evidence'][position]['quote'] for text, _page, position, _w in found):
        answers = None  # R47B-CLIN-1: a quote shown() rewrote - the line shows no reading
    out, reads, written, places, seen = [], [], [], [], {}
    for text, page, position, as_written in found:
        key = (' '.join(text.split()), _page(page))
        answer = answers.get(position, fable_quotecheck.NOT_READ) if answers is not None else None
        if key not in seen:
            seen[key] = len(out)
            out.append({'text': text, 'page': _page(page)})
            reads.append(answer)
            written.append(as_written)
            places.append(where.get(position))
        elif answers is not None:
            reads[seen[key]] = fable_quotecheck.worst(reads[seen[key]], answer)
            places[seen[key]] = places[seen[key]] or where.get(position)
    places = [place if read in fable_quotecheck.ON_THE_PAGE else None for place, read in zip(places, reads)]
    return out, (reads if answers is not None else None), written, (places if answers is not None else None)


# Release 4.5 (the lead's D988): a row builder's page_facts when its caller gives none - release 2's exports module's
# rows (exports.snapshot), which show no note: every page_note None. page_facts None is another thing: the round has
# no page check (a paste, a text file, a round release 4.4 coded), and its uncited lines are noted all the same.
UNASKED = object()
KEY_READING = 'page_reading'  # release 4.7: a stored row's reading by the quote check (studio.quotecheck.KEY)


def page_note(row, index, page_facts, noun: str = 'code', shown_quotes=None, shown_reads=UNASKED,
              shown_places=None) -> Optional[dict]:
    """Release 4.5: a code's or diagnosis's note on its quotes (studio.pagecheck.line_note over its quotes as the page
    shows them and whether they are citations), or None. ``page_facts``: the round's page check - None when it has
    none (a paste, a text file, a round coded by release 4.4), whose uncited lines are noted all the same: the lead's
    D988, a line whose quotes include none the API located (cited) is noted whatever the check - or UNASKED (a caller
    that shows no note): None. ``shown_quotes``, ``shown_reads`` and ``shown_places``: quotes(row, index),
    quote_reads(row, index) and _quoted's places, when the caller has them (_quoted). Release 4.7 (R47-3, R47-6):
    studio.pagecheck.note - line_note's note with 'reads': None, or, for a line the quote check read whose quotes
    reads_again reads again (the one predicate the check's step read), the second reading's note with each quote's
    answer in 'reads'. Release 5.1 (R51-2, R51-3): beside those answers alone, 'places' - for each shown quote the box
    where the reading found it, or None - only when it found one, so every other note is as before. The viewer's alone:
    no report prints a place and no report's mark counts one."""
    if page_facts is UNASKED:
        return None
    if shown_quotes is None or shown_reads is UNASKED:
        shown_quotes, shown_reads, _written, shown_places = _quoted(row, index)
    reading = row.get(KEY_READING) if isinstance(row.get(KEY_READING), dict) else {}
    why = reading.get('why') if isinstance(reading.get('why'), str) else 'unread'
    note = pagecheck.note(page_facts, shown_quotes, cited(row, index), noun, shown_reads, why=why,
                          held=reading.get('held') is True)
    if note is None or note['reads'] is None or not any(shown_places or ()):
        return note
    return {**note, 'places': shown_places}


def stored_code(encounter, round_number, line, code) -> Optional[str]:
    """The stored code of ``line`` - one of the code lines or diagnoses of ``encounter``'s latest round, a done round
    numbered ``round_number`` - when ``code`` is that code as every surface shows it (shown_code) and not as stored: the
    code a page names its line by when the name filter rewrote it (the model-words item: a decision names the line it
    was made on by the code shown, studio.api.decide); else None. One statement."""
    if not isinstance(code, str) or not isinstance(line, str) or type(round_number) is not int:
        return None
    round_ = state.latest_round(encounter)
    if round_ is None or round_.state != Round.DONE or round_.number != round_number:
        return None
    rows = [item for item in (*(round_.codes or ()), *(round_.diagnoses if isinstance(round_.diagnoses, list) else ()))
            if isinstance(item, dict) and item.get('line') == line]
    stored = rows[0].get('code') if len(rows) == 1 else None
    return stored if isinstance(stored, str) and stored != code and shown_code(stored) == code else None


def decision_json(decision) -> Optional[dict]:
    """A line's current decision as the page shows it; ``id`` is what an undo names (FIX-SPEC-2 section 5)."""
    if decision is None:
        return None
    return {'id': str(decision.pk), 'action': decision.action, 'by': decision.reviewer.label(),
            'at': iso(decision.created_at), 'note': decision.note}


def _count(value) -> int:
    return value if type(value) is int and value > 0 else 0


def check_json(row) -> dict:
    """The second check as the customer reads it (module docstring): its verdict on a reader line and its reason as
    written; for a verdict neither exactly agree nor exactly disagree, no verdict and the sentence that says it gave no
    clear one; CPT Studio's sentence where it gave none, or for a line it added, with the status it gave it - and where a
    review could not be placed on a line (fable.result.combine), the sentence that says so, never that the line was not
    reviewed. Release 3: a diagnosis's second check may also count the reviews that reach it by naming another
    diagnosis line ('reached', diagnosis_reach); a code line's never does. Release 3.2 (D-R32-1 (e)): a line CPT
    Studio held while every review of it agreed (fable.result.HELD_WHILE_AGREEING, its studio_reason) shows that
    sentence and then the review's reason, with no verdict. Ruling HE-5 (2026-12-27): a code line's that disagrees ends
    with what the check itself would report, where that is another answer than the line's (would_report)."""
    if row.get('listed_by') == 'checker':
        words = CHECK_STATUS_WORDS.get(row.get('listed_status'))
        return {'agrees': None, 'reason': ADDED_WITH_STATUS.format(status=words) if words else ADDED_BY_CHECK}
    check = row.get('second_check') if isinstance(row.get('second_check'), dict) else {}
    agrees = check.get('agrees') if isinstance(check.get('agrees'), bool) else None
    unmatched, unplaced = _count(check.get('unmatched')), _count(check.get('unplaced'))
    reached = _count(check.get('reached'))
    if agrees is None:
        reason = (UNMATCHED_CHECK if unmatched else REACHED_CHECK if reached else UNPLACED_CHECK if unplaced
                  else NOT_CHECKED)
        return {'agrees': None, 'reason': reason}
    words = [_shown_or(check.get('reason'))]
    if agrees is False and check.get('verdict') != fable_result.DISAGREE:  # neither agree nor disagree, as written
        agrees, words = None, [UNCLEAR_VERDICT, *words]
    elif agrees is True and row.get('studio_reason') == fable_result.HELD_WHILE_AGREEING:
        # release 3.2 (D-R32-1 (e)): a line CPT Studio holds while its check agrees never shows "agrees" beside "Needs
        # your review" - CPT Studio's sentence, then the review's own reason
        agrees, words = None, [fable_result.HELD_WHILE_AGREEING, *words]
    words += [ALSO_UNMATCHED] * bool(unmatched) + [REACHED_CHECK] * bool(reached) + [ALSO_UNPLACED] * bool(unplaced)
    if agrees is False:
        words.append(would_report(row))
    return {'agrees': agrees, 'reason': ' '.join(word for word in words if word) or None}


def would_report(row) -> Optional[str]:
    """Ruling HE-5 (2026-12-27): the sentence a code line's second check ends with (check_json) - the code, units and
    modifiers the check itself would report -, or None: for a line it does not disagree with, for one it would leave out
    (its correct_status), where it states nothing other than the line's, and for a diagnosis, whose check states no
    units. Its own stored answer, which decides nothing here."""
    check = row.get('second_check')
    if (not isinstance(check, dict) or check.get('agrees') is not False
            or check.get('verdict') != fable_result.DISAGREE or 'correct_units' not in check
            or not (check.get('correct_code') or '').strip()
            or check.get('correct_status') == fable_result.NOT_SUPPORTED
            or not fable_result._contrary(fable_result._said(
                check, row, ('correct_code', 'correct_units', 'correct_modifiers'), ordered=anesthesia_row(row)))):
        return None
    units, modifiers = check['correct_units'], _modifiers(check.get('correct_modifiers'))
    answer = [shown_code(check['correct_code'])]
    if units is not None:
        answer.append('1 unit' if units == 1 else f'{units} units')
    if modifiers:
        answer.append(('modifier ' if len(modifiers) == 1 else 'modifiers ') + MODIFIER_GAP.join(modifiers))
    elif modifiers is not None and row.get('modifiers'):
        answer.append('no modifier')
    return WOULD_REPORT.format(answer=', '.join(answer))


# What every surface lists a line's modifiers with ("Modifiers: 59, XS" in the reports): the name filter reads each
# modifier as it reads in that list (_modifiers).
MODIFIER_GAP = ', '


def _modifiers(value) -> Optional[list]:
    """A line's modifiers as stored (a list of strings; a blank item carries nothing and is not shown), or None when
    they were not given - the page, the JSON and the exports show the same list (FIX-SPEC-2 section 2). The model-words
    item (the owner's rule of 2026-12-19; the lead's D1160 point 4, DQR-2): a modifier is the coding review's own text,
    so each passes shown() as it reads in the list - after MODIFIER_GAP, all but the first - and a vendor or model name
    there reads "the system" mid-list on every surface, as the reports' one-list filter has printed it since refutation
    round 3 (physician_report._modifier_words, R3-1-4). A real modifier ("59", "XS", "LT") holds no name: never changed.
    No pattern of shown() starts at a comma or a space, and shown() replaces only what its patterns find, so the gap
    comes back as it went in and is cut off again."""
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        return None
    items = [item for item in value if item.strip()]
    return [shown(item) if not at else shown(MODIFIER_GAP + item)[len(MODIFIER_GAP):] for at, item in enumerate(items)]


def shown_code(code):
    """A code field as a customer reads it (the model-words item; DQR-3): through shown(), as every text the coding
    review writes. A real CPT, HCPCS or ICD-10-CM code holds no run of five letters - so no vendor or model name - and
    is never changed; a code field holding anything else (a diagnosis's "code" of no ICD-10-CM shape, kept as written:
    fable.result.diagnosis_code) is the coding review's own words, and a name there reads "the system"."""
    return shown(code)


def anesthesia_round(round_) -> bool:
    """Whether ``round_`` is an anesthesia round - coded in an anesthesia mode, by its own mark
    (studio.jobs.round_anesthesia) - the one test of the lead's D1152: the anesthesia build's S6 surfaces (a code row's
    anesthesia details, the second check's, CMS's base units, CPT Studio's reason first on a code row (R3-CLIN-5), the
    reports' @5 and the Excel file's columns O to R) are an anesthesia round's alone, and a round of any other category -
    the six live ones above all - reads on the page, in the API, the reports and the record bundle exactly as main
    2a9ff087 reads it, whatever its stored rows carry (tests/test_live_category_parity.py)."""
    return round_ is not None and jobs.round_anesthesia(round_) is not None


_NO_BLOCK = object()


def anesthesia_row(row) -> bool:
    """Whether ``row`` is a code row combine stored in an anesthesia round: it writes the block's key on every code row
    of one (None for a block that did not read) and on no row of any other round. Read only where the round is not
    given (code_json, code_reason and studio_reason_shown called with a row alone); every caller that has the round
    asks anesthesia_round."""
    return isinstance(row, dict) and row.get(fable_result.ANESTHESIA_BLOCK, _NO_BLOCK) is not _NO_BLOCK


def code_json(row, index, decision, can_review: bool, *, user=None, round_=None, withdrawn=None,
              page_facts=UNASKED, base_units=None, anesthesia=None) -> dict:
    """One code line as the page shows it. ``user``, ``round_`` and ``withdrawn`` (release 3, the lead's decisions-5
    L-12 and decisions-6 U-FIX): who opens the page, the round the line is of and the withdrawn found answers' ids the
    page has already read, passed on to decisions.allowed_actions - which never offers an agent the approval
    decisions.record refuses on a round carrying a found answer CPT Studio withdrew; without them, release 2's list (the
    exports, which offer no action). ``page_facts`` (release 4.5): the round's page check (None: it has none), for the
    line's ``page_note`` (page_note: null when it is not given, UNASKED - release 2's exports module calls this without
    it, and the reports read the notes of coded_round's rows).

    The anesthesia build's S6 (the plan's section 7; S2's third clinical re-attack, R3-CLIN-5), in an anesthesia round
    alone (the lead's D1152; ``anesthesia``: whether the line is of one - anesthesia_round of ``round_``, or, with no
    round given, anesthesia_row): the reason opens with CPT Studio's own (code_reason) - a code row's as a diagnosis's
    does -, and three keys carry the line's anesthesia details (anesthesia_json, under prompts.ANESTHESIA_BLOCK's
    name), the second check's where they differ (second_check_anesthesia_json) and CMS's base units of its code
    (``base_units``: base_units_of's map for the round, {} or None for none). Every other round's row is main's, key for
    key and word for word, with the three keys null (the contract lists them on every code row) - nothing of the row is
    read for them, and its reason is the one the coding review wrote, whatever CPT Studio's reason the row carries."""
    if anesthesia is None:  # not told: the round's own mark, or - with no round - the row's (anesthesia_row)
        anesthesia = anesthesia_round(round_) if round_ is not None else anesthesia_row(row)
    status = row.get('status')
    shown_quotes, shown_reads, _written, shown_places = _quoted(row, index)
    code = row.get('code')
    return {'line': row.get('line'), 'code': code,
            'units': row.get('units') if type(row.get('units')) is int and row['units'] >= 0 else None,
            'modifiers': _modifiers(row.get('modifiers')),
            'status': status, 'status_label': CODE_STATUS_LABELS.get(status, 'Not reviewable'),
            'reason': code_reason(row, anesthesia), 'second_check': check_json(row),
            'question': _shown_question(row.get('question')), 'quotes': shown_quotes,
            'page_note': page_note(row, index, page_facts, 'code', shown_quotes, shown_reads, shown_places),
            'decision': decision_json(decision),
            'allowed_actions': decisions.allowed_actions(row, decision, can_review, user=user, round_=round_,
                                                         withdrawn=withdrawn),
            fable_result.ANESTHESIA_BLOCK: anesthesia_json(row) if anesthesia else None,
            'second_check_anesthesia': second_check_anesthesia_json(row) if anesthesia else None,
            'base_units': (base_units.get(code) if anesthesia and isinstance(base_units, dict) and isinstance(code, str)
                           else None)}


def code_reason(row, anesthesia=None) -> str:
    """A code row's reason as the page, the reports and the exports show it. In an anesthesia round (``anesthesia``;
    not given, anesthesia_row) - the anesthesia build's S6, S2's third clinical re-attack, R3-CLIN-5: every CPT Studio
    reason on a code row shown - CPT Studio's own first - the row's 'studio_reason' as fable.result.reason_shown_first
    gives it, never HELD_WHILE_AGREEING, which the line's second check shows (check_json), and never SECTIONS_UNREAD, a
    diagnosis's alone - then the reason the coding review (or, for a line it added, the second check) wrote, through
    shown(); '' for neither. In every other round (the lead's D1152) the reason the coding review wrote alone, through
    shown(), as main 2a9ff087 shows it - whatever CPT Studio's reason the row carries."""
    if anesthesia is None:
        anesthesia = anesthesia_row(row)
    if not anesthesia:
        return _shown_or(row.get('reason'), '')
    return ' '.join(part for part in (studio_reason_shown(row, True), _shown_or(row.get('reason'), '')) if part)


def studio_reason_shown(row, anesthesia=None) -> str:
    """CPT Studio's own reason a code row's reason opens with (code_reason), through shown(); '' for none, and '' for
    every row of a round that is no anesthesia round (``anesthesia``; not given, anesthesia_row; the lead's D1152) -
    what the reports read to tell that they print one (studio.exports.release_3_snapshot's 'studio_reasons')."""
    if anesthesia is None:
        anesthesia = anesthesia_row(row)
    return _shown_or(fable_result.reason_shown_first(row), '') if anesthesia else ''


# The anesthesia build's S6: the claim-relevant fields of a line's anesthesia details - every field of the block but
# the procedure's quote, which two reads give in their own excerpts - that second_check_anesthesia_json compares
ANESTHESIA_COMPARED = tuple(field for field in fable_result.ANESTHESIA_FIELDS if field != 'procedure')


def anesthesia_shown(block) -> Optional[dict]:
    """A block as fable.result.anesthesia_block reads it, as the customer reads it - {kind, role, add_on_to, date,
    segments [{start, stop}], minutes, physical_status, mode, procedure {quote, page} | null}: every field as read, the
    clinician's role the line is for under 'role' (the block's 'provider', Clarification 2: a role, never the direction
    relationship - and a key the customer's words never carry, ops/verification/customer-denylist.json), the text the
    coding review wrote - the physical status, the procedure's quote - through shown(); None for None."""
    if not isinstance(block, dict):
        return None
    procedure = block['procedure']
    return {'kind': block['kind'], 'role': block['provider'], 'add_on_to': block['add_on_to'], 'date': block['date'],
            'segments': [{'start': item['start'], 'stop': item['stop']} for item in block['segments']],
            'minutes': block['minutes'], 'physical_status': _shown_or(block['physical_status']), 'mode': block['mode'],
            'procedure': (None if procedure is None
                          else {'quote': _shown_or(procedure['quote'], ''), 'page': _page(procedure['page'])})}


def anesthesia_json(row) -> Optional[dict]:
    """A code row's anesthesia details (the anesthesia build's S6; ruling R1, the plan's section 5): the block combine
    stored on it, read again as fable.result.anesthesia_block reads it and shown as anesthesia_shown gives it - or None:
    a row of a round that is no anesthesia round (none is stored), a block that did not read (CPT Studio's reason says
    so), or one stored in any other shape. Minutes are minutes, never units (R3 (a)); no time unit is computed (R3 (b))."""
    stored = row.get(fable_result.ANESTHESIA_BLOCK) if isinstance(row, dict) else None
    return anesthesia_shown(fable_result.anesthesia_block(stored))


def second_check_anesthesia_json(row) -> Optional[dict]:
    """The second check's anesthesia details for a reader line where they differ from the line's (the anesthesia
    build's S6, as second_check_diagnoses are a line's pointers where they differ): the details the review its second
    check shows states, as combine stored them (a block read whole), when any field but the procedure's quote
    (ANESTHESIA_COMPARED) differs from the line's own details as read - the line's reading none counts as differing -,
    else None; None for a line the second check added, which has no second check of its own."""
    if not isinstance(row, dict) or row.get('listed_by') == 'checker':
        return None
    check = row.get('second_check') if isinstance(row.get('second_check'), dict) else {}
    theirs = fable_result.anesthesia_block(check.get(fable_result.ANESTHESIA_BLOCK))
    if theirs is None:
        return None
    mine = fable_result.anesthesia_block(row.get(fable_result.ANESTHESIA_BLOCK))
    if mine is not None and all(theirs[field] == mine[field] for field in ANESTHESIA_COMPARED):
        return None
    return anesthesia_shown(theirs)


def base_units_of(round_, codes=None, *, savepoint: bool = False) -> dict:
    """{code: CMS's anesthesia base units} for the code rows of ``round_`` (``codes``: their codes, line_rows' when
    not given) - studio.reference.base_units.for_round, the display's own reader (never the second check's): {} with no
    statement for a round that is no anesthesia round of a Medicare claim keeping them; one statement otherwise.
    ``savepoint``: recheck_codes'."""
    if round_ is None or round_.state != Round.DONE:
        return {}
    wanted = [row['code'] for row in line_rows(round_)] if codes is None else list(codes)
    return anesthesia_base_units.for_round(round_, round_service_date(round_), wanted, savepoint=savepoint)


def line_rows(round_) -> list:
    """The code lines of a round as stored, in order: each a dict with a line, a code and a status the page shows."""
    return [row for row in round_.codes or () if isinstance(row, dict) and isinstance(row.get('line'), str)
            and isinstance(row.get('code'), str) and row.get('status') in CODE_STATUS_LABELS]


def round_rows(round_, current, can_review: bool, *, user=None, withdrawn=None, page_facts=UNASKED,
               savepoint: bool = False) -> list:
    """The code lines of a done round (its stored order), each with its current decision; [] for any other round.
    ``user``, ``withdrawn`` and ``page_facts``: code_json's, for the lines of ``round_``. The anesthesia build's S6: the
    round's base units read once for its lines (base_units_of; ``savepoint`` its), and whether it is an anesthesia round
    once (anesthesia_round, the lead's D1152)."""
    if round_ is None or round_.state != Round.DONE:
        return []
    index = citation_index(round_)
    rows = line_rows(round_)
    units = base_units_of(round_, [row['code'] for row in rows], savepoint=savepoint)
    anesthesia = anesthesia_round(round_)
    return [code_json(row, index, current.get(row['line']), can_review, user=user, round_=round_, withdrawn=withdrawn,
                      page_facts=page_facts, base_units=units, anesthesia=anesthesia)
            for row in rows]


def questions_json(round_, diagnosis_codes=None) -> list:
    """The round's questions, each naming the lines it affects and showing those lines' codes (never a code it named
    that is no line's). ``diagnosis_codes``: {line: code} of the round's diagnoses the page shows (release 3: a question
    may name a D or E line), so their lines count too; None (the exports, the record bundle, ICD-10 off) names the code
    lines only, as release 2 does."""
    if round_ is None or round_.state != Round.DONE:
        return []
    codes = {row['line']: row['code'] for row in line_rows(round_)}
    for line, code in (diagnosis_codes or {}).items():
        codes.setdefault(line, code)
    out = []
    for identifier, item in decisions.round_questions(round_):
        named = item.get('lines') if isinstance(item.get('lines'), list) else []
        lines = list(dict.fromkeys(line for line in named if isinstance(line, str) and line in codes))
        out.append({'id': identifier, 'text': shown(item['text']),
                    'codes': list(dict.fromkeys(codes[line] for line in lines)), 'lines': lines})
    return out


def answers_json(encounter, found=None, *, members=None, running=False) -> list:
    """Every answer given to the document's questions, oldest first (release 3, R3-15): the practice's typed answers
    (CodingAnswer: kind 'practice', or 'chosen' for a passage picked in a conflict) and the answers found in the document
    that are in force or withdrawn (kind 'found'). ``found``: the encounter's found answers (found_records), read here
    when not given; ``members``: the user ids holding a membership of the workspace (an act of anyone else reads as CPT
    Studio's), read here when not given; ``running``: whether a job of the encounter runs (no Change then)."""
    rows = list(models.CodingAnswer.objects.filter(encounter_id=encounter.pk).select_related('answered_by').order_by(
        'answered_at', 'pk'))
    if found is None:
        found = found_records(encounter)
    if members is None and found.rows:
        members = workspace_members(encounter)
    return answer_rows_json(rows, found, members or set(), running)


def notes_json(round_) -> list:
    """The notes on a done round: its documentation problems, then a note for every review of the second check that
    belongs to no line - its code reviews (fable.result.unmatched_reviews) and, for a round shown by its ICD-10 mode
    (round_icd10_mode), its diagnosis reviews no D line holds (fable.result.unplaced_diagnosis_reviews, D-X-52; lane
    C's contract: the page reads their reason as a note on the encounter; refutation round 1, truth-0) -, each with its
    reason as written (FIX-SPEC-2 section 3). The page, the draft report and record.json read these notes."""
    if round_ is None or round_.state != Round.DONE:
        return []
    notes = [shown(item) for item in round_.problems or () if isinstance(item, str) and item.strip()]
    unplaced = list(fable_result.unmatched_reviews(round_.codes, round_.checker_result))
    if round_icd10_mode(round_) is not None:
        unplaced += fable_result.unplaced_diagnosis_reviews(getattr(round_, 'diagnoses', None), round_.checker_result)
    for item in unplaced:
        reason = _shown_or(item['reason'])
        notes.append(f'{UNPLACED_NOTE}: {reason}' if reason else f'{UNPLACED_NOTE}.')
    return notes


def readiness(round_, current) -> dict:
    """What can be exported now (BUILD-SPEC 6, 8): a draft once the latest round is done, the approved export once a
    code of it is approved; the blockers say why not, in the member's words."""
    if round_ is None:
        return {'draft': False, 'approved': False, 'blockers': [BLOCKERS[EARLIER]]}
    if round_.state != Round.DONE:
        key = {Round.FAILED: FAILED, Round.CANCELLED: STOPPED}.get(round_.state, 'busy')
        return {'draft': False, 'approved': False, 'blockers': [BLOCKERS[key]]}
    approved = bool(approved_lines(round_, current))
    return {'draft': True, 'approved': approved, 'blockers': [] if approved else [BLOCKERS['none_approved']]}


def approved_lines(round_, current) -> list:
    """The lines of a done round the approved export lists: those whose current decision is approve and whose status
    is ready or needs_review (FIX-SPEC 1)."""
    return [row['line'] for row in line_rows(round_) if row.get('status') in decisions.DECIDABLE
            and current.get(row['line']) is not None
            and current[row['line']].action == models.CodeDecision.APPROVE]


def export_current(export, latest_round_id, last_decision_at=None, step=None) -> bool:
    """Whether ``export`` is current: made from the latest round, and no decision on that round recorded after it - and
    (release 3) nothing else it prints changed since: the state it carries is the state now (changed_since, the lead's
    D-X-84; with_changed_after reads both in the same statement as the export, and an export read without them is judged
    as before; release 3.1: the AMA's line it was drawn with is part of that state). ``step``: whether the answer step
    is on now for the document's workspace (answer_step), which a report's
    state is checked against - read by the caller only when a report needs it (wants_step). A decision locks the
    document's row, as making a report does, so the two never overlap and their times order them. The page's rule, and
    the rule a request for the same report reuses a stored copy by (release 1, C5: studio.exports)."""
    return (export.round_id == latest_round_id
            and (last_decision_at is None or last_decision_at <= export.created_at)
            and not changed_since(export, step))


# The state a stored report carries (the lead's D-X-84; refutation round 2, repairs-0 to -2): what it was made from,
# recorded on its export.created audit row under MADE_FROM (studio.exports.create) - its round is the export's own column
# - and checked against the state now whenever the report is listed or would be answered again. States are compared by
# what was committed, never by when a row was inserted: a row's time is its INSERT's, while a report reads what is
# committed when it reads, so a withdrawal or an ICD-10-CM install in flight while a report was made - its rows inserted
# earlier, committed later - left the time order claiming the report saw them (round 2's HIGH). It is read BEFORE the
# report's snapshot, in the same transaction, so what a report prints is never older than the state it records: a
# change committed between the two only makes the next request make it again.
EXPORT_MADE = 'export.created'  # the audit row exports.create writes beside the export, in its transaction
MADE_FROM = 'made_from'  # the key of that row's data holding the state (report_state; a report adds 'offers')
# Ruling DA-18: and 'addenda', only when there are any: the ids of the signed addenda to the dictated note it was made of,
# as read when it was made - those it says its codes were made without.
# Release 3.1 (R4-7; its refutation, complete-0 and -1): the state names the AMA's line the report was drawn with
# (report_state's 'notice'), so a report made before the line - or before its words changed - is never answered again
# as current: release 1's reuse rule (C5) would otherwise hand out a PDF without the line from the main download button.


# Release 4.5: the formats whose report prints something of the page check - the PDF alone (the Excel file prints
# nothing of it: physician_xlsx.REPORT_LEFT_OUT), so only a PDF's state names the check (report_state's 'pages') and
# only a PDF is judged by it (changed_since): an Excel file never goes stale, nor is charged again, for a check it never
# printed (the page-warnings refutation, D976). Neither format prints the per-line rule's note (the lead's D988, D991)
PAGE_MARKED_FORMATS = ('pdf',)


def report_state(encounter_id, round_=None, fmt=None, kind=None) -> dict:
    """What a report of the document made now is made from (D-X-84), besides its round - read in the export's
    transaction before its snapshot (studio.exports.create):

        acts    [how many acts there are on the document's found answers, the newest one's id or None]: the acts are
                append-only (FoundAnswerAction refuses an update and a delete), so any act committed later changes the
                pair, whenever it was inserted - an operator's withdrawal included, which starts no round and records
                no decision (R3-13), yet both reports print it (R3-17)
        lists   the installed ICD-10-CM releases' versions, sorted: a release is never changed or removed
                (DiagnosisRelease), so one committed later changes the set, whenever its row was inserted
        notice  the AMA's line every page of the report is drawn with (release 3.1, R4-7: studio.ama.AMA_LINE, read
                now - the code's own constant, so it moves only with a release): a report made before release 3.1
                carries none, and one made before the line's words changed (the AMA's own wording, another year)
                carries the earlier words, so either is made again (changed_since)
        pages   release 4.5 - only for a PDF (``fmt`` in PAGE_MARKED_FORMATS: an Excel file prints nothing of it) and
                only when the report prints something of ``round_``'s page check (the round reported: page_mark of its
                own page_facts and stored rows, already loaded, so no statement): a mark of everything it prints of the
                check - the check's words and each noted line's quotes' short words - so a report release 4.4 made of
                that round after a switch-back - which carries none - or one made with other words is made again;
                every other report's state is as before - a round release 4.4 coded among them, with an uncited line
                or without: the per-line rule's note (the lead's D988) is never printed, so never marked (D991)
        quotes  release 4.6 (the clinical lens's R46-LENS-7) - only for a PDF, and only when the report prints a quote
                the API cited none of (quote_mark): a mark of the words it prints of such quotes (REVIEW_QUOTE on
                each one's locator, the review-scope rows: physician_report.quote_words), so a PDF an earlier release
                stored - which carries none - or one printed with other words is made again on its next request
        anesthesia_content  S8's repair of the anesthesia build (L3-A1; the lead's D1176, the rulings' Clarification
                11) - only for a PDF, and only for an anesthesia round (anesthesia_mark): the anesthesia content this
                release prints of it (export@5), so a PDF release 4.6 or 4.7 stored of that round after a
                switch-back - export@4, without its minutes, its anesthesia details and CPT Studio's reasons,
                carrying no mark - is made again on its next request, as releases 4.5, 4.6 and 4.7 each marked their
                own; every other report's state is as before, byte for byte (the key is no bare slug: R1's source
                test, tests/test_features.py)
        would_report  ruling HE-5 (2026-12-27) - only for a draft PDF (``kind``: the approved report prints no second
                check), and only when it prints what a second check would report (would_report_mark): a mark of those
                sentences, so a draft stored without them, or with other words, is made again on its next request;
                every other report's state is as before

    Two statements; [0, None] and [] on a tree without lane A's or lane R's model."""
    action_model, release_model = getattr(models, 'FoundAnswerAction', None), getattr(models, 'DiagnosisRelease', None)
    acts = {'n': 0, 'newest': None}
    if action_model is not None:
        acts = action_model.objects.filter(found_answer__round__encounter_id=encounter_id).aggregate(
            n=Count('pk'), newest=Max('pk'))
    lists = sorted(release_model.objects.values_list('version', flat=True)) if release_model is not None else []
    made = {'acts': [acts['n'], acts['newest']], 'lists': lists, 'notice': ama.AMA_LINE}
    pages = page_mark(round_) if fmt in PAGE_MARKED_FORMATS else None
    if pages is not None:
        made['pages'] = pages
    quoted = quote_mark(round_) if fmt in PAGE_MARKED_FORMATS else None
    if quoted is not None:
        made['quotes'] = quoted
    anesthesia = anesthesia_mark(round_) if fmt in PAGE_MARKED_FORMATS else None
    if anesthesia is not None:  # S8's repair (L3-A1): an anesthesia round's PDF content
        made['anesthesia_content'] = anesthesia
    would = would_report_mark(round_) if fmt in PAGE_MARKED_FORMATS and kind == models.ExportArtifact.DRAFT else None
    if would is not None:  # ruling HE-5: what the second checks would report, which a draft alone prints
        made['would_report'] = would
    return made


def answer_step(workspace) -> bool:
    """Whether the answer step is on now for ``workspace`` (feature_modes: 'show' or 'auto', inside the features'
    scope - studio.features.for_workspace, the reader the coding job's rule 1 asks too, studio.jobs._answer_plan): what
    a draft lists of the answers found in the document follows it, and what an approved report whose answers were all
    typed says of them (studio.exports.release_3_snapshot)."""
    return feature_modes(workspace)[1] != OFF


def wants_step(export) -> bool:
    """Whether checking ``export``'s state needs the answer step now (answer_step): a report whose state says which way
    what it prints followed the step ('offers' True or False, D-X-84) - a draft, whether it listed what its round offers
    of the answers found; an approved report whose answers were all typed, whether it named the kinds the step gives
    (INT-PREP's refutation of 2ba08eb7e, finding 2) -; None when the step's switch changes nothing it prints."""
    made = getattr(export, 'made_from', None)
    return isinstance(made, dict) and made.get('offers') is not None


def changed_since(export, step=None) -> bool:
    """Whether something ``export`` prints changed since it was made, besides a decision (export_current) - read from the
    marks with_changed_after put on it. D-X-84: the state it carries (report_state) differs from the state now - an act
    on a found answer of the document since; for a round whose notes are checked again on reading (rechecked_on_read),
    another set of installed ICD-10-CM releases (D-F-40: the report printed what that check said then); for a draft
    whose round offers answers found in the document, the answer step switched on or off (``step``: the draft lists
    them only with it on, as the page shows them - refutation round 2, repairs-1; a switch between 'show' and 'auto'
    changes nothing it prints), and likewise for an approved report whose answers were all typed (it names the kinds
    the step gives only with it on: INT-PREP's refutation of 2ba08eb7e, finding 2). Release 3.1 (R4-7; its refutation,
    complete-0 and -1): the AMA's line it was drawn with is not the line now (report_state's notice against
    studio.ama.AMA_LINE) - a report made before release 3.1 records none, so the next request makes it again with the
    line, and every report is made again once the line's words change; the stored copy stays listed, earlier, and is
    served as stored. A state that cannot be read makes the report again, and so does a report stored before D-X-84,
    which carries no state at all: it was made before release 3.1, so without the line (refutation round 1's time marks,
    which judged it before, can no longer make it current). Release 4.5: what it printed of the round's page check is
    not what a report prints now (report_state's 'pages' against with_changed_after's pages_now: both absent, None,
    for a round whose check a report prints nothing of - so no report of such a round goes stale, with an uncited line
    or without: the per-line rule's note is never printed, the lead's D991) - for a PDF alone (PAGE_MARKED_FORMATS: an
    Excel file prints nothing of the check, so it is never judged by it). S8's repair of the anesthesia build (L3-A1;
    the lead's D1176): a PDF of an anesthesia round whose state names no anesthesia content, or other content, than a
    PDF prints now (report_state's 'anesthesia_content' against with_changed_after's anesthesia_now; both absent,
    None, for every other round) - one release 4.6 or 4.7 made after a switch-back. Ruling HE-5: a draft PDF whose state
    names other sentences of what a second check would report than a draft prints now, or none (report_state's
    'would_report' against with_changed_after's would_report_now). Ruling DA-18: an addendum was signed
    since to the dictated note (the state's 'addenda' against addenda_now), so the report does not say it. False for an
    export read without the marks: judged as before."""
    if not hasattr(export, 'made_from'):
        return False
    made = export.made_from
    if not isinstance(made, dict):  # stored before D-X-84 (None) - so before release 3.1, without the line - or unreadable
        return True
    if made.get('notice') != ama.AMA_LINE:  # release 3.1 (R4-7): drawn without the AMA's line, or with other words
        return True
    if (getattr(export, 'fmt', None) in PAGE_MARKED_FORMATS and hasattr(export, 'pages_now')
            and made.get('pages') != export.pages_now):  # release 4.5: what a PDF printed of its page check
        return True
    if (getattr(export, 'fmt', None) in PAGE_MARKED_FORMATS and hasattr(export, 'quotes_now')
            and made.get('quotes') != export.quotes_now):  # release 4.6 (R46-LENS-7): the words of its uncited quotes
        return True
    if (getattr(export, 'fmt', None) in PAGE_MARKED_FORMATS and hasattr(export, 'anesthesia_now')
            and made.get('anesthesia_content') != export.anesthesia_now):  # S8's repair (L3-A1): its anesthesia content
        return True
    if (getattr(export, 'fmt', None) in PAGE_MARKED_FORMATS and hasattr(export, 'would_report_now')
            and export.kind == models.ExportArtifact.DRAFT  # ruling HE-5: what the second checks would report
            and made.get('would_report') != export.would_report_now):
        return True
    if hasattr(export, 'acts_now') and made.get('acts') != [export.acts_now or 0, export.act_now]:
        return True
    if hasattr(export, 'lists_now') and not _same_names(made.get('lists'), export.lists_now):
        return True
    if hasattr(export, 'addenda_now') and not _same_names(made.get('addenda', []), map(str, export.addenda_now)):
        return True
    offers = made.get('offers')
    return offers is not None and offers is not step


def _same_names(stored, now) -> bool:
    """Whether what a report's state names (``stored``, a list: the releases' versions, the addenda's ids) is what there
    is now."""
    return (isinstance(stored, list) and all(isinstance(name, str) for name in stored)
            and sorted(stored) == sorted(now or ()))


def last_decision_at(round_id):
    """When the latest decision on round ``round_id`` was recorded, or None."""
    return models.CodeDecision.objects.filter(round_id=round_id).order_by('-created_at').values_list(
        'created_at', flat=True).first()


def report_json(export, latest_round_id, last_decision_at=None, step=None) -> dict:
    """One export as the page lists it; ``current`` while it was made from the latest round, no decision on that round
    was recorded after it and nothing it prints changed since (export_current, with ``step``; an earlier one is still
    listed and served as stored, marked earlier). ``step`` not given: the step a stored copy was judged current with
    when studio.exports.current_export answered it (``step_now``), so a request answered with that copy says current as
    the page lists it - judged without the step, a draft whose state carries one read as switched (refutation round 3)."""
    if step is None:
        step = getattr(export, 'step_now', None)
    current = export_current(export, latest_round_id, last_decision_at, step)
    return {'id': str(export.pk), 'kind': export.kind, 'fmt': export.fmt, 'filename': export.filename,
            'generated_at': iso(export.created_at), 'download_url': f'/api/reports/{export.pk}/download',
            'current': current}


_NOT_READ = object()  # reports_json's ``decided`` when its caller has not read the round's decisions


def reports_json(encounter, round_, decided=_NOT_READ) -> list:
    """The document's exports, newest first, each marked current or earlier against ``round_`` (the latest round) and
    ``decided`` - when the newest decision on it was recorded, revokes included (None: none was), as encounter_json reads
    it from the round's decisions (release 2, R2-25); read here (last_decision_at) when not given. Release 3: each
    export carries with_changed_after's marks - the state it was made from and the state now (D-X-84) -, read in the
    same statement (D-F-23: none added); the answer step is read only for a report whose state needs it (wants_step),
    from the workspace the API loads with the encounter and its category - no statement there (the practice export,
    which reads documents without their workspace, pays for it then)."""
    exports = list(with_changed_after(Export.objects.filter(encounter_id=encounter.pk).order_by('-created_at', '-pk')
                                      .only('pk', 'kind', 'fmt', 'filename', 'created_at', 'round_id'), round_))
    if decided is _NOT_READ:
        decided = last_decision_at(round_.pk) if round_ is not None else None
    step = answer_step(encounter.workspace) if any(wants_step(export) for export in exports) else None
    return [report_json(export, round_.pk if round_ is not None else None, decided, step) for export in exports]


# --- release 3 (R3-15): diagnoses, answers found in the document, the corrected date of service ----------------------------
# The page's new keys are on every encounter and every row, [] or null where they do not apply (D-X-74 (a)): diagnoses []
# before a done round, or for a round coded with ICD-10 off - which a round outside the features' scope always is (lane
# F's features.for_workspace, D-F-55; lane C keeps the round's mode, D-X-54); a code row's pointers [], its second
# check's and its CPT-line fact null; a question's found answer null (also with the answer step off for the workspace);
# a practice answer's quotes [] and reading null; the corrected date null. So a workspace outside the scope, or with both
# flags off, shows neither feature (F1), in one shape the tools read.
# A round's diagnoses are shown, and decided, by the round's own ICD-10 mode, never by the live setting (the lead's U-Q1
# as decisions-3 revised it, D-X-54): a round coded with ICD-10 on keeps showing them - with its pointers and CPT-line
# facts, and the corrected date it was coded with - after the setting is turned off, and keeps the controls to decide
# them, so the document can always be finished. The live setting governs only new rounds: whether lane C lists
# diagnoses in them, and the date's correction, which a send carries into the next round.
# What other lanes make and this module reads, each in one place below (lane U's phase U1 writes them against the
# contracts, so a tree without a lane's code serves the empty values; phase U2 wires them to the merged code, laneU
# NEEDS.md names each assumption):
# - lane F: features.for_workspace(workspace) -> (icd10, auto_answer);
# - lane C: jobs.round_icd10(round_) (the round's own ICD-10 mode, 'on' or 'checker', None for a round coded with it
#   off), CodingRound.diagnoses (the D and E rows: line, code, status, reason, evidence, question, second_check,
#   listed_by, and reference - lane R's fact: R3-5's state, its sentence, the release in force and, for a code in the
#   lists, the official title), the pointers (an L row's diagnosis_pointers, its second_check's diagnosis_pointers -
#   the checker's correct_diagnosis_pointers as written - and an M row's diagnosis_pointers),
#   CodingRound.diagnosis_reference['cpt_lines'] ({line: {code, dotted, state}}: the state of lane R's fact, D-X-74
#   (b)) - lane C's stored shapes as the lead's decisions-4 SHAPES fixed them -, the D and E lines' citations in
#   CodingRound.citations, and decisions.diagnosis_acknowledgement_for;
# - lane A: FoundAnswer and FoundAnswerAction (R3-13), CodingAnswer.chosen_from, CodingRound.automatic_from, the
#   user_values.service_date_corrected its answers endpoint writes (a YYYY-MM-DD text) and the audit rows it writes;
# - lane R: studio.reference.icd10cm.check_codes(codes, service_date) for the check on reading (D-F-40).

def _optional_module(name):
    """This package's module ``name``, or None on a tree without it (a lane not merged into this branch yet). A module
    that exists is imported as usual, so an error inside it is raised, never taken for its absence."""
    qualified = f'{__package__}.{name}'
    try:
        spec = importlib.util.find_spec(qualified)
    except ModuleNotFoundError:  # a parent package that does not exist
        return None
    return importlib.import_module(qualified) if spec is not None else None


_features = _optional_module('features')  # lane F (R3-1); each reads nothing at import
_icd10cm = _optional_module('reference.icd10cm')  # lane R (R3-5)

OFF = 'off'
ICD10_ON = ('on', 'checker')  # wherever the spec says ICD10=on, checker is included (R3-1)
DIAGNOSIS_LETTERS = 'ABCDEFGHIJKL'  # a claim lists at most 12 diagnoses (CMS-1500 item 21): the 13th and later have none
REFERENCE_STATES = ('valid', 'header', 'not_in_release', 'not_icd10cm', 'not_a_shape', 'no_release_for_date',
                    'date_unknown', 'not_installed', 'not_checked')  # R3-5's states of the official-list check
RECHECK_STATES = ('not_checked', 'not_installed', 'no_release_for_date')  # checked again when read (D-F-40)
CPT_RECHECK_STATES = ('not_checked', 'not_installed')  # a CPT line's fact the first lookup could not tell (D-X-74 (b))
ICD10CM_CODE_STATES = ('valid', 'header', 'not_in_release', 'date_unknown')  # the code is in an installed release
NOT_INSTALLED_TEXT = 'The ICD-10-CM code lists are not installed yet; this code was not checked.'
NOT_CHECKED_TEXT = 'The ICD-10-CM code lists could not be read when this was coded; this code was not checked.'
CHECKED_ON_OPEN = 'Checked when this page was opened.'
# the lead's D-X-101 (amending D-X-74 (b)): HCPCS Level II codes share the dotless ICD-10-CM shape (a letter and four
# digits: J1100, C9290, G9612), so no code list can say such a line is not a CPT or HCPCS code (D358) - only that it
# also reads as one; the page, both PDFs and record.json take these words
CPT_LINE_FACT = ('{written} also reads as ICD-10-CM {dotted}; if it was meant as a diagnosis, it belongs with the '
                 'diagnoses.')
DATE_SHAPE = re.compile(r'\d{4}-\d{2}-\d{2}', re.ASCII)
# a question's found answer, by the finder's outcome (R3-10): not_in_document and an unconfirmed proposal are none
FOUND, CONFLICTING, NOT_FOUND = 'found', 'conflicting', 'not_found'
FOUND_STATES = {'answered': FOUND, 'conflicting': CONFLICTING, 'not_documented': NOT_FOUND}
USED, USED_AUTO, WITHDRAWN = 'used', 'used_auto', 'withdrawn'  # FoundAnswerAction's actions the page reads
USES = (USED, USED_AUTO)  # a member's use, the automatic round's
KEPT_ACTS = (USED, USED_AUTO, WITHDRAWN)  # a found answer whose latest act is one of these is among the earlier answers
PRACTICE, FOUND_KIND, CHOSEN = 'practice', 'found', 'chosen'  # an earlier answer's kind
# the fixed rendering of a passage picked in a conflict (R3-14, D-X-66): what the page sends as his answer, with
# chosen_from; a text or pasted document's passage has no page
CHOSEN_TEXT = 'The document says: «{text}» (page {page})'
CHOSEN_TEXT_NO_PAGE = 'The document says: «{text}»'
RELEASE_3_EVENTS = ('answers.searched', 'answers.found_used', 'answers.found_rejected', 'answers.found_changed',
                    'answers.found_withdrawn', 'encounter.service_date_corrected')
AUTOMATIC_ROUND_TEXT = 'The coding review started again with the answers it found in the document.'
SEARCHED_NONE_TEXT = 'The coding review looked for the answers in the document and found none.'
# the failed round's sentence of a round stopped with a found answer CPT Studio withdrew (withdrawn_stop; the lead's
# decisions-4 A-Q3)
WITHDRAWN_STOP_TEXT = 'Stopped: an answer it used was withdrawn.'


def feature_modes(workspace) -> tuple:
    """(icd10, auto_answer) in force for ``workspace``: lane F's features.for_workspace - the settings inside the
    features' scope, ('off', 'off') outside it (D-F-55) - which reads the category loaded with the workspace (the API
    loads it with the encounter: no statement of its own). ('off', 'off') on a tree without lane F's module."""
    if _features is None:
        return OFF, OFF
    icd10, auto_answer = _features.for_workspace(workspace)
    return icd10, auto_answer


def member_modes(membership) -> tuple:
    """(icd10, auto_answer) for ``membership``'s workspace (feature_modes), read from the workspace loaded with it -
    nothing read at all on a tree without lane F's module - and ('off', 'off') for a reader that holds no workspace: the
    practice export reads every document as a viewer (record_bundle), which may act on nothing."""
    if _features is None:
        return OFF, OFF
    workspace = getattr(membership, 'workspace', None)
    return feature_modes(workspace) if workspace is not None else (OFF, OFF)


def diagnosis_acknowledgement(user) -> str:
    """The exact attestation a diagnosis's approval by ``user`` carries (lane C's decisions.diagnosis_acknowledgement_for,
    R3-9), or '' on a tree without it."""
    reader = getattr(decisions, 'diagnosis_acknowledgement_for', None)
    return reader(user) if callable(reader) else ''


def round_icd10_mode(round_) -> Optional[str]:
    """The ICD-10 mode ``round_`` was coded with (D-X-54): lane C's jobs.round_icd10 - 'on' or 'checker', kept in the
    round's context when the round was made; None for a round coded with ICD-10 off, or before release 3 - or None on a
    tree without lane C's reader. The page, the reports and record.json show a round's diagnoses by this mode, and the
    page offers their decisions by it, never by the live setting (the lead's U-Q1, decisions-3)."""
    reader = getattr(jobs, 'round_icd10', None)
    if round_ is None or not callable(reader):
        return None
    mode = reader(round_)
    return mode if mode in ICD10_ON else None


def context_corrected_date(context) -> Optional[str]:
    """The corrected date of service a round's context holds (lane A's context_snapshot, only with ICD-10 on, D-X-65):
    its text, as a date or as {'date': ...} (lane C's reader takes both), or None when it holds none."""
    value = context.get('service_date_corrected') if isinstance(context, dict) else None
    if isinstance(value, dict):
        value = value.get('date')
    return value if isinstance(value, str) and value.strip() else None


def round_service_date(round_) -> Optional[dt_date]:
    """The date of service a round was coded for (R3-5): the date a member corrected, when the round's context holds one
    (ICD-10 on, D-X-65), else the document's first; None for neither, or for a value that is not a calendar date in
    YYYY-MM-DD form (a corrected date that cannot be read is never replaced by the first one)."""
    context = round_.context if isinstance(round_.context, dict) else {}
    value = context_corrected_date(context) or context.get('service_date')
    if not isinstance(value, str) or not DATE_SHAPE.fullmatch(value):
        return None
    try:
        return dt_date.fromisoformat(value)
    except ValueError:
        return None


def recheck_codes(codes, service_date, *, savepoint=False) -> Optional[dict]:
    """R3-5's check on reading (D-F-40): lane R's check_codes over ``codes`` (each as written, each once) for the round's
    date of service - one indexed statement whatever their number - as {code: its fact, with 'state' and 'text'}; None
    when it cannot run: nothing to check, a tree without the lists' module, or a database error - each stored state is
    then shown as it was stored, and the read is never refused for it. The detail read runs in autocommit, so a failed
    statement aborts nothing after it and needs no savepoint (one would add two statements to 2.2's budget). A caller
    inside a transaction - an export, which reads under the document's lock - passes ``savepoint``: the statement then
    runs in a savepoint of its own, so a failure is rolled back to it and the transaction goes on (R3-17)."""
    wanted = list(dict.fromkeys(code for code in codes if isinstance(code, str)))
    if not wanted or _icd10cm is None:
        return None
    try:
        if savepoint:
            with transaction.atomic():  # a savepoint inside a transaction, a transaction of its own outside one
                checked = _icd10cm.check_codes(wanted, service_date)
        else:
            checked = _icd10cm.check_codes(wanted, service_date)
    except DatabaseError:
        return None
    return checked if isinstance(checked, dict) else None


def diagnosis_rows(round_) -> list:
    """The D and E rows of a done round as stored (lane C's CodingRound.diagnoses: the reader's D1.., then the second
    check's additions E1..), in order: each with a line, a code - any text: a code kept as written is shown - and a
    status the page shows; [] for any other round, or one without them."""
    rows = getattr(round_, 'diagnoses', None) if round_ is not None and round_.state == Round.DONE else None
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict) and isinstance(row.get('line'), str)
            and isinstance(row.get('code'), str) and row.get('status') in CODE_STATUS_LABELS]


def cpt_line_facts(round_) -> dict:
    """{line: {code, dotted, state}}: the round's CPT lines whose code read dotted is an ICD-10-CM code - lane C's
    CodingRound.diagnosis_reference['cpt_lines'], never inside codes (D-F-41, D-X-74 (b)) - each with the state of the
    fact its lookup gave (lane R's: among them not_checked or not_installed when the lookup could not tell)."""
    reference = getattr(round_, 'diagnosis_reference', None)
    lines = reference.get('cpt_lines') if isinstance(reference, dict) else None
    if not isinstance(lines, dict):
        return {}
    return {line: item for line, item in lines.items()
            if isinstance(line, str) and isinstance(item, dict) and isinstance(item.get('dotted'), str)}


def fact_state(fact) -> Optional[str]:
    """The state a CPT line's stored fact holds (cpt_line_facts: lane C's {code, dotted, state}), or None when it holds
    none."""
    state_ = fact.get('state') if isinstance(fact, dict) else None
    return state_ if isinstance(state_, str) else None


def recheck_wanted(rows, stored, facts) -> list:
    """The codes a round's notes check again on reading (D-F-40): each diagnosis of ``stored`` (diagnosis_rows) whose
    stored state is among RECHECK_STATES, then each code line of ``rows`` (line_rows) whose stored fact (``facts``:
    cpt_line_facts) is among CPT_RECHECK_STATES. One rule: coded_round checks these, and rechecked_on_read asks whether
    there are any."""
    wanted = [row['code'] for row in stored if stored_reference(row)['state'] in RECHECK_STATES]
    wanted += [row['code'] for row in rows if fact_state(facts.get(row['line'])) in CPT_RECHECK_STATES]
    return wanted


def rechecked_on_read(round_) -> bool:
    """Whether a note of ``round_`` - a done round shown by its ICD-10 mode - is checked again on reading (recheck_wanted):
    what a report of it printed then may differ once another ICD-10-CM release is installed (with_changed_after). No
    statement: the round's stored rows only."""
    if round_ is None or round_.state != Round.DONE or round_icd10_mode(round_) is None:
        return False
    return bool(recheck_wanted(line_rows(round_), diagnosis_rows(round_), cpt_line_facts(round_)))


def page_report(round_, view) -> Optional[dict]:
    """Release 4.5: what a report of ``round_`` prints of its page check - exports.release_3_snapshot's 'pages',
    independent of release 3's content - or None when it prints nothing (pagecheck.prints: no check, or a check of every
    page that found nothing): {state, text, warnings, pages (how many the file has), notes: {line: note}, words: {line:
    {page: short words}}}, the notes the lines of ``view`` (coded_round's, made with the round's page_facts) carry - the
    page's own, so the report and the page never disagree - and, for each, the short words each of its quotes takes
    from its own page (pagecheck.quote_words; refutation D976). Only the notes a report prints something of
    (pagecheck.reported): never the per-line rule's note alone on an uncited line (the lead's D988: kinds [], no page),
    which the page and the API show and no report prints - the PDF labels each of that line's quotes as quoted by the
    coding review, not matched to the file word for word, already (physician_report.REVIEW_QUOTE; the lead's D991)."""
    facts = getattr(round_, 'page_facts', None)
    check = pagecheck.page_check(facts)
    if not pagecheck.prints(check):
        return None
    index = citation_index(round_)
    noted = [row for row in [*view.codes, *view.diagnoses] if pagecheck.reported(row.get('page_note'))]
    notes = {row['line']: row['page_note'] for row in noted}
    words = {row['line']: pagecheck.quote_words(facts, row['page_note'], cited(row, index)) for row in noted}
    return {'state': check['state'], 'text': check['text'], 'warnings': check['warnings'], 'pages': check['pages'],
            'notes': notes, 'words': words}


def page_lines(round_, page_facts) -> dict:
    """Release 4.5: what a report of ``round_`` prints of each noted line - its code lines' and its diagnoses', from
    the round's own stored rows (no statement) as the page computes their notes (page_note) - for the report's mark
    (page_mark): {line: {'possible': whether the note names where quotes naming no page may come from (which of its
    quotes take the words), 'words': [[page or None, the quote's short words], ...]}}. Only what the PDF prints: each
    noted quote's short words after its locator (physician_report._evidence), never the note's sentence, which only
    the page shows - so a later release rewording a note never makes, nor charges, a report again for words it never
    printed (the second refutation, D983) - and no line whose note is the per-line rule's alone (the lead's D988), of
    which a report prints nothing (pagecheck.reported; the lead's D991)."""
    index = citation_index(round_)
    out = {}
    for noun, rows in (('code', line_rows(round_)), ('diagnosis', diagnosis_rows(round_))):
        for row in rows:
            note = page_note(row, index, page_facts, noun)
            if pagecheck.reported(note):
                words = pagecheck.quote_words(page_facts, note, cited(row, index))
                ordered = sorted(words.items(), key=lambda item: (item[0] is not None, item[0] or 0))
                out[row['line']] = {'possible': pagecheck.possible(note),
                                    'words': [[page, short] for page, short in ordered]}
                if note.get('reads') is not None:  # release 4.7: each quote's second reading, which the PDF prints
                    out[row['line']]['reads'] = list(note['reads'])
    return out


def page_mark(round_) -> Optional[str]:
    """Release 4.5: what a report's state records of ``round_``'s page check (report_state's 'pages', with_changed_after's
    pages_now): pagecheck.report_mark of its page_facts and its noted lines (page_lines) - None when a report prints
    nothing of it, so every other report's state is as before: a round with no check (a round release 4.4 coded among
    them) or a check of every page that found nothing, with an uncited line or without - the per-line rule's note is
    never printed (the lead's D991). The round's own loaded columns: no statement."""
    facts = getattr(round_, 'page_facts', None) if round_ is not None else None
    if not pagecheck.prints(pagecheck.page_check(facts)):
        return None
    return pagecheck.report_mark(facts, page_lines(round_, facts))


def quote_mark(round_) -> Optional[str]:
    """Release 4.6 (the clinical lens's R46-LENS-7): what a report's state records of the words a PDF prints of the
    quotes the API cited none of (report_state's 'quotes', with_changed_after's quotes_now) - None when no code or
    diagnosis line of ``round_`` has a quote and no citation (none is printed: every other report's state is as
    before), else a digest of those words as the report module prints them now (physician_report.quote_words:
    REVIEW_QUOTE on each such quote's locator, the review-scope rows). So a PDF stored before release 4.6 - which
    printed them in earlier words and records no mark - or with words a later release rewrites is made again on its
    next request. It reads every line of the round, so an approved report printing only cited lines of a round with an
    uncited one is marked too, and made again once when those words change - the safe side. The round's own loaded
    columns: no statement. Release 4.7 (the owner's rule of 2026-12-19): VERBATIM_MARK follows those words when one of
    those quotes is shown as stored by that rule (quote_verbatim: verbatim - the document's own words - where shown()
    would change it), the only quote whose printed words differ from those a PDF stored before the rule printed, through
    the filter - so such a PDF is made again once on its next request. Release 4.7's repair (R47DQ-CLIN-1, the lead's
    D1154): never for a verbatim quote the filter leaves as it is, whose PDF printed the same words before ("cortical",
    "fabled"): every other round's mark is as before, byte for byte. Release 5.1 (R51-1): LEFT_OUT_MARK follows them
    when a citation of one of the round's lines is left out (citations_index: a fax line on a scan), and the round is
    then marked whatever else it holds - a PDF stored before printed that citation as the line's quote, and nothing
    else here tells it from one printed now when the line has no quote of its own, or keeps another citation."""
    if round_ is None:
        return None
    index = citation_index(round_)
    rows = [*line_rows(round_), *diagnosis_rows(round_)]
    stored = citations_index(round_.citations)  # every citation, those left out too
    left_out = any(len(stored.get(row['line'], ())) != len(index.get(row['line'], ())) for row in rows)
    uncited = [_quoted(row, index) for row in rows if not cited(row, index)]
    if not left_out and not any(shown for shown, *_rest in uncited):
        return None
    from . import physician_report  # here, not at the top: studio.physician_report reads this module
    printed = list(physician_report.quote_words())
    if any(True in written for _shown, _reads, written, _places in uncited):
        printed.append(VERBATIM_MARK)
    if left_out:
        printed.append(LEFT_OUT_MARK)
    words = json.dumps(printed, ensure_ascii=False, separators=(',', ':'))
    return 'quotes-' + hashlib.sha256(words.encode('utf-8')).hexdigest()[:32]


def anesthesia_mark(round_) -> Optional[str]:
    """S8's repair of the anesthesia build (L3-A1; the lead's D1176, the rulings' Clarification 11): what a report's
    state records of an anesthesia round's PDF content (report_state's 'anesthesia_content', with_changed_after's
    anesthesia_now) - the anesthesia format this release prints, physician_report.FORMAT_VERSION_ANESTHESIA (export@5),
    for every PDF of a round anesthesia_round reads as one (its own mark), whether or not a given report prints anything
    of it, the safe side, as quote_mark's -; None for every other round, so every other report's state is as before,
    byte for byte. Releases 4.6 and 4.7 record no such mark, so a PDF either of them stored of an anesthesia round
    after a switch-back - export@4, without its minutes, its anesthesia details and CPT Studio's reasons - is made
    again on its next request here, as releases 4.5, 4.6 and 4.7 each marked their own content. The round's own loaded
    context: no statement."""
    if not anesthesia_round(round_):
        return None
    from . import physician_report  # here, not at the top: studio.physician_report reads this module
    return physician_report.FORMAT_VERSION_ANESTHESIA


def would_report_mark(round_) -> Optional[str]:
    """Ruling HE-5 (2026-12-27): what a draft PDF's state records of the sentences it prints of what the second checks
    would report (report_state's 'would_report', with_changed_after's would_report_now) - None when no code line of
    ``round_`` has one, so every other report's state is as before; else a digest of them, line by line, as they read
    now (would_report). So a draft an earlier release stored, which printed none and records no mark, is made again on
    its next request. The round's own loaded columns: no statement."""
    if round_ is None:
        return None
    said = [[row['line'], sentence] for row in line_rows(round_) if (sentence := would_report(row)) is not None]
    if not said:
        return None
    words = json.dumps(said, ensure_ascii=False, separators=(',', ':'))
    return 'would-report-' + hashlib.sha256(words.encode('utf-8')).hexdigest()[:32]


def with_changed_after(exports_, round_):
    """``exports_`` - a query of the document's exports - with what changed_since compares for a report of ``round_``,
    the latest round, read in the same statement as the exports, so no statement is added (D-F-23): ``made_from``, the
    state each report carries (its export.created row's, D-X-84); the state now - ``acts_now`` and ``act_now``, how many
    acts there are on the document's found answers and the newest one's id, ``addenda_now``, the ids of the signed
    addenda to its dictated note (ruling DA-18; none for any other document), and, for a round whose notes are checked
    again on reading (rechecked_on_read), ``lists_now``, the installed ICD-10-CM releases' versions. A member's own acts
    start a new round anyway. The AMA's line a report's state names is compared with the code's own constant, which no
    statement reads (changed_since). A report stored before D-X-84 carries no state and is made again (release 3.1: it
    carries no line), so refutation round 1's time marks for it (bytes-0: answered_after, loaded_after) are no longer
    read. ``exports_`` as given for no done round; a tree without lane A's or lane R's model reads none of its marks."""
    if round_ is None or round_.state != Round.DONE:
        return exports_
    made = (models.AuditEvent.objects.filter(encounter_id=round_.encounter_id, event=EXPORT_MADE)
            .annotate(made_export=KeyTextTransform('export', 'data'))
            .filter(made_export=Cast(OuterRef('pk'), output_field=CharField()))
            .values(state=KeyTransform(MADE_FROM, 'data'))[:1])
    marks = {'made_from': Subquery(made, output_field=JSONField()),
             # release 4.5: what a report of this round prints of its page check now - a constant of the round's own
             # loaded column, carried in the same statement (report_state's 'pages'; None when it prints nothing)
             'pages_now': Value(page_mark(round_), output_field=CharField()),
             # release 4.6 (R46-LENS-7): what it prints of its uncited quotes now - a constant of the round's own loaded
             # columns (report_state's 'quotes'; None when it prints none)
             'quotes_now': Value(quote_mark(round_), output_field=CharField()),
             # S8's repair of the anesthesia build (L3-A1): an anesthesia round's PDF content now - a constant of the
             # round's own loaded context (report_state's 'anesthesia_content'; None for every other round)
             'anesthesia_now': Value(anesthesia_mark(round_), output_field=CharField()),
             # ruling HE-5: what a draft prints now of what the second checks would report - a constant of the round's
             # own loaded rows (report_state's 'would_report'; None when it prints none)
             'would_report_now': Value(would_report_mark(round_), output_field=CharField()),
             'addenda_now': ArraySubquery(addenda_left_out(**{ADDED_TO: round_.encounter_id}).values('pk'))}
    action_model, release_model = getattr(models, 'FoundAnswerAction', None), getattr(models, 'DiagnosisRelease', None)
    if action_model is not None:
        acts = action_model.objects.filter(found_answer__round__encounter_id=round_.encounter_id)
        marks['acts_now'] = Subquery(acts.order_by().values('found_answer__round__encounter_id')
                                     .annotate(n=Count('pk')).values('n')[:1])  # no act: no row, read as 0
        marks['act_now'] = Subquery(acts.order_by('-pk').values('pk')[:1])
    if release_model is not None and rechecked_on_read(round_):
        marks['lists_now'] = ArraySubquery(release_model.objects.order_by('version').values('version'))
    return exports_.annotate(**marks)


def _text_or_none(value) -> Optional[str]:
    return value if isinstance(value, str) and value.strip() else None


def stored_reference(row) -> dict:
    """A diagnosis row's stored official-list note (R3-5's state, its sentence, the official title and the release in
    force), or not_checked when the row carries none that can be read - so it is checked again on reading, never shown
    as checked."""
    reference = row.get('reference') if isinstance(row.get('reference'), dict) else {}
    state_ = reference.get('state')
    if state_ not in REFERENCE_STATES:
        return {'state': 'not_checked', 'text': NOT_CHECKED_TEXT, 'title': None, 'release': None}
    words = reference.get('text')
    if not isinstance(words, str) or not words.strip():
        words = {'not_installed': NOT_INSTALLED_TEXT, 'not_checked': NOT_CHECKED_TEXT}.get(state_, '')
    return {'state': state_, 'text': words, 'title': _text_or_none(reference.get('title')),
            'release': _text_or_none(reference.get('release'))}


class DiagnosisNote(NamedTuple):
    """What a diagnosis's official-list note gives (reference_json): the note the page shows (R3-15 reference: {state,
    text, checked_on_read}), the official title, and the release in force (R3-17's reports print it; the page does not)."""
    reference: dict
    title: Optional[str]
    release: Optional[str]


def reference_json(row, rechecked) -> DiagnosisNote:
    """A diagnosis's note: the stored state and sentence; or, for a stored state checked again on reading
    (RECHECK_STATES) when the check ran, the state found now, its sentence followed by CHECKED_ON_OPEN. The stored row is
    never rewritten. The model-words item: the sentence repeats a code that is no ICD-10-CM shape as the coding review
    wrote it ("Written as ...: not an ICD-10-CM code shape.", studio.reference.icd10cm), so it passes shown() as that
    code does (shown_code); the official title is CMS's, never filtered."""
    stored = stored_reference(row)
    found = rechecked.get(row['code']) if stored['state'] in RECHECK_STATES and isinstance(rechecked, dict) else None
    if isinstance(found, dict) and found.get('state') in REFERENCE_STATES and isinstance(found.get('text'), str):
        return DiagnosisNote({'state': found['state'], 'text': shown(f"{found['text']} {CHECKED_ON_OPEN}".strip()),
                              'checked_on_read': True},
                             _text_or_none(found.get('title')), _text_or_none(found.get('release')))
    return DiagnosisNote({'state': stored['state'], 'text': shown(stored['text']), 'checked_on_read': False},
                         stored['title'], stored['release'])


def diagnosis_letters(rows) -> dict:
    """{line: letter} of the diagnoses: A to L by list order, labels of this page and its reports, never the claim's
    (D-F-32); the 13th and later have none."""
    letters: dict = {}
    for row, letter in zip(rows, DIAGNOSIS_LETTERS):
        letters.setdefault(row['line'], letter)
    return letters


def pointers_json(pointers, letters, codes, diagnoses=()) -> list:
    """Pointers as the page shows them, in their written order (the primary first), each read by lane C's one reading
    of a pointer (fable.result.resolve_pointers over ``diagnoses``, the round's diagnosis rows the page shows: a pointer
    names the D or E line whose label it is, white space and letter case aside; a single value is a list of one - the
    console's reading too, so the page and the reports never call a pointer dangling that it resolves; refutation round
    1, contract-0 and truth-2): each named diagnosis's letter, its line and its code; one that names no diagnosis
    {letter: null, line, code: null}, its line kept as written (D-F-5) but for a vendor or model name in it, which reads
    "the system" (shown) as in every other text the coding review wrote - the page, the reports and the Excel file all
    read it here, so none of them prints one (the independent refutation of the Excel download, truth-1): nothing is
    chosen, capped or dropped."""
    out = []
    for value, named in fable_result.resolve_pointers(pointers, list(diagnoses)):
        if named is None:
            written = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            out.append({'letter': None, 'line': shown(written), 'code': None})
        else:
            out.append({'letter': letters.get(named), 'line': named, 'code': codes.get(named)})
    return out


def _pointer_key(item) -> str:
    """What a shown pointer (pointers_json) names, compared as lane C compares (white space and letter case aside): its
    line - the diagnosis's when it names one, as shown when it names none (as written, but that a vendor or model name
    reads "the system": two such pointers read, and so compare, the same)."""
    return item['line'].strip().upper()


def row_pointers(row, letters, codes, diagnoses=()) -> tuple:
    """(diagnoses, second_check_diagnoses) of a code row (R3-15): an L row's are the reader's, with the second check's
    beside them only where they name other diagnoses (lane C's second_check.diagnosis_pointers: the checker's review of
    the line, its correct_diagnosis_pointers as written; compared by what they name, not by how they are written); an M
    row's are the second check's own, on the line it added. Nothing chooses between them (D-F-32). ``diagnoses``:
    pointers_json's."""
    mine = row.get('diagnosis_pointers')
    check = row.get('second_check') if isinstance(row.get('second_check'), dict) else {}
    theirs = check.get('diagnosis_pointers') if row.get('listed_by') != 'checker' else None
    shown_, second = pointers_json(mine, letters, codes, diagnoses), pointers_json(theirs, letters, codes, diagnoses)
    differ = [_pointer_key(item) for item in second] != [_pointer_key(item) for item in shown_]
    return shown_, (second if second and differ else None)


def cpt_reference(row, fact, rechecked) -> Optional[dict]:
    """The fact a CPT line shows when its code read dotted is an ICD-10-CM code (D-F-41: its status unchanged), or None.
    A fact stored not_checked or not_installed is checked again on reading, in the diagnoses' one statement."""
    if fact is None:
        return None
    state_ = fact_state(fact)
    if state_ in CPT_RECHECK_STATES:
        found = rechecked.get(row['code']) if isinstance(rechecked, dict) else None
        state_ = found.get('state') if isinstance(found, dict) else state_
    if state_ not in ICD10CM_CODE_STATES:
        return None
    return {'text': CPT_LINE_FACT.format(written=row['code'], dotted=fact['dotted'])}


def diagnosis_reach(round_, rows) -> dict:
    """{D line: {'unmatched': n, 'reached': n, 'unplaced': n}} of a done round's reader diagnoses (``rows``: the
    diagnosis rows the page shows): how the diagnosis reviews no D line holds (fable.result.unplaced_diagnosis_reviews -
    each sends every D and E line to review, D-X-52) reach each D line, for its second check's sentence (check_json):
    one that names the line or the line's code but not both (release 2's 'unmatched': its line read as lane C reads a
    review's, white space and letter case aside, its code as a diagnosis code); one that names another of the
    diagnosis lines by its line or by its code (reached: release 2's placement counts a code as it counts a line,
    fable.result._placement - refutation round 2, repairs-3); one that names none of them, by line or by code (release
    2's 'unplaced': placed nowhere). Lane C stores only their number on each D line (second_check['unplaced'];
    refutation round 1, truth-0)."""
    reviews = fable_result.unplaced_diagnosis_reviews(getattr(round_, 'diagnoses', None), round_.checker_result)
    labels = {row['line'] for row in rows}
    codes = {row['code'].strip().upper() for row in rows}  # every listed D and E line's code, compared as lane C does
    out = {}
    for row in rows:
        if row.get('listed_by') == 'checker':
            continue
        counts = {'unmatched': 0, 'reached': 0, 'unplaced': 0}
        for entry in reviews:
            item = entry['review'] if isinstance(entry['review'], dict) else {}
            named = item['line'].strip().upper() if isinstance(item.get('line'), str) else None
            code = fable_result.diagnosis_code(item.get('code'))
            key = code.strip().upper() if code is not None else None
            if named == row['line'] or (key is not None and key == row['code'].strip().upper()):
                counts['unmatched'] += 1
            elif named in labels or (key is not None and key in codes):
                counts['reached'] += 1
            else:
                counts['unplaced'] += 1
        out[row['line']] = counts
    return out


def _reached_row(row, reach) -> dict:
    """A D row with its second check's unplaced reviews counted as diagnosis_reach counts them; the row as stored when
    it has no second check, or when its stored count is not the number of reviews read now (a row stored otherwise:
    lane C's count is then read as before)."""
    check = row.get('second_check') if isinstance(row.get('second_check'), dict) else None
    if check is None or reach is None or sum(reach.values()) != _count(check.get('unplaced')):
        return row
    return {**row, 'second_check': {**check, **reach}}


def diagnosis_json(row, index, decision, can_review: bool, letter, reference, title, *, user=None, round_=None,
                   withdrawn=None, reach=None, page_facts=UNASKED) -> dict:
    """One diagnosis as the page shows it (R3-15), decided as a code line is (its line names its decision; R3-9).
    ``can_review``: whether the member may act on it - a reviewer; never the live ICD-10 setting (U-Q1, decisions-3).
    ``user``, ``round_`` and ``withdrawn``: code_json's - no approval offered to an agent on a round carrying a found
    answer CPT Studio withdrew (decisions-5 L-12, decisions-6). ``reach``: diagnosis_reach's counts for its line.
    Release 3.2 (D-R32-5): its reason opens with CPT Studio's own (fable.result.reason_shown_first: the official list's
    sentence on a line the list held, or the sentence naming the code the coding review listed on a line that took the
    second check's code), then the coding review's reason as written - so the page, the reports and the exports, which
    read this, show both. ``page_facts`` (release 4.5): the round's page check, for its ``page_note`` (code_json's).
    The model-words repair after its own refutation (the lead's D1212 (b): MW-R-LOSS-1, MW-R-HOLD-4): a diagnosis whose
    code the vendor-name filter rewrote (shown_code: not the code stored, so its length no longer says whether a
    decision holds it) also carries 'decidable' - whether a decision can hold its STORED code (decisions.decidable_code,
    the fact the reports print by: studio.exports' 'decidable') - which the page holds it by; every other diagnosis is
    served without it, as before, so a round with no vendor name is served byte for byte as it was."""
    status = row.get('status')
    reason = ' '.join(part for part in (_shown_or(fable_result.reason_shown_first(row), ''),
                                        _shown_or(row.get('reason'), '')) if part)
    shown_quotes, shown_reads, _written, shown_places = _quoted(row, index)
    code = shown_code(row['code'])
    served = {'line': row['line'], 'letter': letter, 'code': code, 'title': title,
              'status': status, 'status_label': CODE_STATUS_LABELS.get(status, 'Not reviewable'),
              'reason': reason, 'second_check': check_json(_reached_row(row, reach)),
              'question': _shown_question(row.get('question')), 'quotes': shown_quotes, 'reference': reference,
              'page_note': page_note(row, index, page_facts, 'diagnosis', shown_quotes, shown_reads, shown_places),
              'decision': decision_json(decision),
              'allowed_actions': decisions.allowed_actions(row, decision, can_review, user=user, round_=round_,
                                                           withdrawn=withdrawn)}
    if code != row['code']:  # the filter rewrote it (D1212 (b)): what a decision holds is read from the stored row
        served['decidable'] = bool(decisions.decidable_code(row))
    return served


class CodedRound(NamedTuple):
    """A round's code rows and diagnoses as the page shows them (coded_round), and each diagnosis's release in force -
    {line: version or None} - which the reports print beside its note (R3-17) and the page does not (its contract)."""
    codes: list
    diagnoses: list
    releases: dict


def coded_round(round_, current, can_review: bool, *, savepoint: bool = False, user=None,
                withdrawn=None, page_facts=UNASKED) -> CodedRound:
    """The page's code rows and diagnoses of ``round_`` (R3-15): release 2's code rows (round_rows), each with its
    pointers, the second check's where they differ and its CPT-line fact; and the round's diagnoses, each with its
    letter, its official-list note and its own decision. Shown, and decided, by the round's own ICD-10 mode
    (round_icd10_mode; the lead's U-Q1 as decisions-3 revised it): for a round coded with ICD-10 off, or before a done
    round, the new keys are empty and the diagnoses []; a round coded with ICD-10 on keeps its diagnoses and the
    controls to decide them (``can_review``: a reviewer) whatever the setting says now, so a document coded with ICD-10
    on can always be finished - the live setting governs only the rounds made from now on, and nothing here reads it.
    Every stored state checked again on reading - the diagnoses' and the CPT lines' facts - is checked in one statement
    (recheck_codes, in a savepoint of its own with ``savepoint``), and only when there is one. The reports, the bundle
    and the practice export read the same, so every note is computed as the page computes it (R3-17, D-F-40).
    ``user`` and ``withdrawn`` (the page's: who opens it and the withdrawn found answers' ids it has read) go with
    ``round_`` to every line's and diagnosis's allowed actions (code_json; decisions-5 L-12, decisions-6).
    ``page_facts`` (release 4.5): the round's page check, for each line's and diagnosis's page_note - None when the
    round has none, whose uncited lines are noted all the same (the lead's D988); not given (UNASKED), every note null,
    as release 2's exports read their rows."""
    codes = round_rows(round_, current, can_review, user=user, withdrawn=withdrawn, page_facts=page_facts,
                       savepoint=savepoint)
    if round_ is None or round_.state != Round.DONE or round_icd10_mode(round_) is None:
        return CodedRound([{**code, 'diagnoses': [], 'second_check_diagnoses': None, 'reference': None}
                           for code in codes], [], {})
    rows = line_rows(round_)  # the rows round_rows read, in its order
    stored = diagnosis_rows(round_)
    facts = cpt_line_facts(round_)
    rechecked = recheck_codes(recheck_wanted(rows, stored, facts), round_service_date(round_), savepoint=savepoint)
    letters = diagnosis_letters(stored)
    by_line: dict = {}
    for row in stored:
        by_line.setdefault(row['line'], shown_code(row['code']))  # the code a pointer shows: its diagnosis's, as shown
    out = []
    for code, row in zip(codes, rows):
        mine, second = row_pointers(row, letters, by_line, stored)
        out.append({**code, 'diagnoses': mine, 'second_check_diagnoses': second,
                    'reference': cpt_reference(row, facts.get(row['line']), rechecked)})
    index = citation_index(round_)
    can_decide = bool(can_review)  # the round's own mode shows them, so it decides them too (U-Q1, decisions-3)
    reach = diagnosis_reach(round_, stored)
    diagnoses, releases = [], {}
    for row in stored:
        note = reference_json(row, rechecked)
        diagnoses.append(diagnosis_json(row, index, current.get(row['line']), can_decide, letters.get(row['line']),
                                        note.reference, note.title, user=user, round_=round_, withdrawn=withdrawn,
                                        reach=reach.get(row['line']), page_facts=page_facts))
        releases.setdefault(row['line'], note.release)
    return CodedRound(out, diagnoses, releases)


def coded_rows(round_, current, can_review: bool, *, savepoint: bool = False, user=None, withdrawn=None,
               page_facts=UNASKED) -> tuple:
    """(codes, diagnoses) the page shows: coded_round's."""
    view = coded_round(round_, current, can_review, savepoint=savepoint, user=user, withdrawn=withdrawn,
                       page_facts=page_facts)
    return view.codes, view.diagnoses


class FoundRecord(NamedTuple):
    """The encounter's answers found in the document (lane A, R3-13): FoundAnswer rows by id, oldest first, and each
    one's FoundAnswerAction rows, oldest first."""
    rows: dict
    actions: dict


NO_FOUND = FoundRecord({}, {})


def found_records(encounter) -> FoundRecord:
    """Two statements - the found answers of every round of the encounter, then their actions (none when there is no
    found answer) - or none on a tree without lane A's models."""
    found_model, action_model = getattr(models, 'FoundAnswer', None), getattr(models, 'FoundAnswerAction', None)
    if found_model is None or action_model is None:
        return NO_FOUND
    rows = {row.pk: row for row in found_model.objects.filter(round__encounter_id=encounter.pk)
            .order_by('created_at', 'pk')}
    actions: dict = {}
    if rows:
        for action in (action_model.objects.filter(found_answer__round__encounter_id=encounter.pk)
                       .select_related('actor').order_by('created_at', 'pk')):
            actions.setdefault(action.found_answer_id, []).append(action)
    return FoundRecord(rows, actions)


def withdrawn_ids(found: FoundRecord) -> set:
    """The ids, in canonical form, of the encounter's found answers CPT Studio withdrew - each with a WITHDRAWN act,
    whatever came after it (lane A's jobs.ever_withdrawn) - from the found answers the page has already read (``found``:
    found_records): no statement. What the page gives lane A's rule (jobs.automatic_carries_withdrawn) for the stopped
    round (withdrawn_stop) and for the actions it offers (decisions.allowed_actions)."""
    return {str(key) for key, acts in found.actions.items() if any(act.action == WITHDRAWN for act in acts)}


def acting(membership, found: FoundRecord, user=None) -> tuple:
    """(user, withdrawn): what the actions offered on a round's lines and diagnoses are asked with besides the round
    (code_json; decisions.allowed_actions - no approval for an agent on a round carrying a found answer CPT Studio
    withdrew, the lead's decisions-5 L-12 and decisions-6 U-FIX). ``withdrawn``: withdrawn_ids of the found answers
    already read. ``user``: who opens the page, as the caller holds it - the API gives the request's user, which the
    sign-in has already read, so the detail and its poll read no statement for it (D-F-23: at most 22 and 19, met
    exactly by a document with found answers and a note checked again); else the member's user, read - one statement -
    only where it can change what is offered: a reviewer (a viewer is offered nothing) on a document with a withdrawn
    found answer (with none, an agent's list is a person's); None for a reader holding no user (the practice export's).
    The page (encounter_json) and record.json's rounds (record_bundle) both read it, so the latest round's actions
    there stay the page's."""
    withdrawn = withdrawn_ids(found)
    if user is None and membership.can_review and withdrawn:
        user = getattr(membership, 'user', None)
    return user, withdrawn


def withdrawn_stop(round_, found: FoundRecord) -> bool:
    """Whether ``round_``, the latest, was stopped - cancelled - carrying a found answer CPT Studio withdrew: lane A's
    jobs.automatic_carries_withdrawn, the rule by which jobs.resume never resumes such a round (the lead's decisions-3
    A-Q4, which decisions-4 A-Q1 widens to a member's own Use), given the withdrawn found answers the page has already
    read (``found``: found_records), so no statement is added. The page shows such a round as a failed one (the lead's
    decisions-4 A-Q3: progress_json). False for any other round. Lane A's rule is asked only once a found answer of the
    encounter has a WITHDRAWN act - never on a tree without lane A's models -, and on a tree with them it is called by
    name, so a rule renamed fails loudly rather than offering a Resume that is refused."""
    if round_ is None or round_.state != Round.CANCELLED:
        return False
    withdrawn = withdrawn_ids(found)
    return bool(withdrawn) and bool(jobs.automatic_carries_withdrawn(round_, withdrawn))


def found_quotes(row) -> list:
    """A found answer's passages: the API's own citations filed in its question's section (FoundAnswer.quotes), the
    document's words shown exactly - with no page for a text or pasted document (D-X-66); each passage once."""
    out, seen = [], set()
    for item in (row.quotes if row is not None and isinstance(row.quotes, list) else ()):
        if isinstance(item, dict) and isinstance(item.get('text'), str) and item['text'].strip():
            key = (' '.join(item['text'].split()), _page(item.get('page')))
            if key not in seen:
                seen.add(key)
                out.append({'text': item['text'], 'page': _page(item.get('page'))})
    return out


def is_chosen_passage(quote, answer) -> bool:
    """Whether the stored answer ``answer`` is the passage ``quote`` chosen in a conflict: its fixed rendering
    (chosen_text) compared on one line both sides (decisions.chosen_answer) - a chosen answer is stored on one line
    (lane INT's refutation round 1, records-3), one stored before that as the page sent it. Unambiguous: options that
    differ only in white space are one option (D-X-66's key folds it). The page, the reports and record.json read it."""
    return isinstance(answer, str) and decisions.chosen_answer(chosen_text(quote)) == decisions.chosen_answer(answer)


def chosen_text(quote) -> str:
    """The fixed rendering of a passage picked in a conflict (R3-14): "The document says: «…» (page N)", without the page
    for a text or pasted document (D-X-66). The page sends it as his answer with chosen_from, verbatim; lane A's answers
    endpoint accepts exactly this text."""
    page = _page(quote.get('page'))
    if page is None:
        return CHOSEN_TEXT_NO_PAGE.format(text=quote['text'])
    return CHOSEN_TEXT.format(text=quote['text'], page=page)


def found_options(passages) -> list:
    """The passages a conflict offers as options (D-F-33, D-X-66): every located passage, each with its fixed rendering
    (choice), when there are at least two and every rendering fits an answer (CodingAnswer's limit); otherwise none - a
    conflict is never offered with some passages and not others (AHIMA template element B) - and they are help."""
    if len(passages) < 2:
        return []
    options = [{**passage, 'choice': chosen_text(passage)} for passage in passages]
    if any(len(option['choice']) > models.CodingAnswer.MAX_CHARS for option in options):
        return []
    return options


def question_found(row, actions) -> Optional[dict]:
    """A question's found answer as the page shows it (R3-15), or None: not searched, a question for the practice or the
    doctor (not_in_document), a proposal V0 or the answer checker did not confirm, one already acted on, or a conflict
    with no located passage. 'found' is an accepted answer with its passages and, apart, the coding review's reading of
    them - never used for him by default (D-F-35); 'conflicting' its located passages, offered as options only as
    found_options says (D-X-66); 'not_found' the finder's not_documented. Only an accepted answer carries a reading: a
    conflict's sentence is never shown beside the passages it could lead to one (D-F-33)."""
    if row is None or actions.get(row.pk):
        return None
    state_ = found_shown_state(row)
    if state_ is None:
        return None
    passages = found_quotes(row) if state_ != NOT_FOUND else []
    return {'id': str(row.pk), 'state': state_, 'reading': found_reading(row),
            'quotes': passages, 'options': found_options(passages) if state_ == CONFLICTING else []}


def found_shown_state(row) -> Optional[str]:
    """A found answer's state as the practice may ever be shown it - found (an accepted answer), conflicting (with a
    located passage) or not_found - or None for what is never shown: a question for the practice or the doctor
    (not_in_document), an outcome the finder may not give, a proposal V0 or the answer checker did not confirm, or a
    conflict with no located passage. The page (question_found), the reports and the records apply this one rule."""
    state_ = FOUND_STATES.get(row.outcome) if row is not None else None
    if state_ is None or (state_ == FOUND and row.accepted is not True):
        return None
    if state_ != NOT_FOUND and not found_quotes(row):
        return None
    return state_


def found_reading(row) -> Optional[str]:
    """The coding review's reading of a found answer - the finder's sentence, through the display filter - only for an
    accepted answer, never beside a conflict's passages or a not-found (D-F-33): None otherwise."""
    if found_shown_state(row) != FOUND:
        return None
    return _shown_or(row.answer)


def found_in_force(history, until=None) -> bool:
    """Whether a found answer's acts (oldest first) leave it in force: its latest act a use, by a member or by the
    automatic round - counting only the acts recorded at or before ``until`` when given (a round's creation: the found
    answers that round was coded with)."""
    acts = [act for act in history if until is None or act.created_at <= until]
    return bool(acts) and acts[-1].action in (USED, USED_AUTO)


def act_by(act, members) -> str:
    """Who an act on a found answer reads as: its member, or CPT Studio for the automatic round's use (no actor,
    D-F-44), an operator's withdrawal and anyone else's act."""
    return act.actor.label() if act.actor_id is not None and act.actor_id in members else OPERATOR


def page_questions(round_, found, auto_answer, diagnoses) -> list:
    """The page's questions (R3-15): release 2's (questions_json, naming the diagnoses' lines too when they are shown),
    each with its found answer of this round (question_found); null with the answer step off for the workspace, which
    then offers nothing to use."""
    out = questions_json(round_, {item['line']: item['code'] for item in diagnoses} or None)
    if not out:
        return out
    keys = {identifier: item.get('id') for identifier, item in decisions.round_questions(round_)}
    mine = {} if auto_answer == OFF else {row.question_key: row for row in found.rows.values()
                                          if row.round_id == round_.pk}
    return [{**question, 'found': question_found(mine.get(keys.get(question['id'])), found.actions)} for question in out]


def answer_rows_json(rows, found, members, running) -> list:
    """answers_json's answers (see there), from the CodingAnswer rows and the found answers already read. A found answer
    carries no answer text of its own: its passages are the document's words (quotes) and its reading the coding
    review's (reading); 'by' is the member who used it, or CPT Studio for the automatic round's use (D-F-44); a
    withdrawn one keeps its use and gains the withdrawal's time. A passage chosen in a conflict carries that passage.
    Change is offered on a found answer only - in force or withdrawn - while no job runs (D-F-35)."""
    out = []
    for row in rows:
        chosen_from = getattr(row, 'chosen_from_id', None)
        chosen = found.rows.get(chosen_from) if chosen_from is not None else None
        passage = [quote for quote in found_quotes(chosen) if is_chosen_passage(quote, row.answer)][:1] if chosen else []
        out.append((row.answered_at, 0, str(row.pk), {
            'question': shown(row.question), 'answer': row.answer, 'by': row.answered_by.label(),
            'at': iso(row.answered_at), 'kind': CHOSEN if chosen_from is not None else PRACTICE, 'id': str(row.pk),
            'quotes': passage, 'reading': None, 'withdrawn': None, 'can_change': False}))
    for key, item in found.rows.items():
        history = found.actions.get(key) or []
        last = history[-1] if history else None
        use = next((action for action in reversed(history) if action.action in (USED, USED_AUTO)), None)
        if last is None or use is None or last.action not in (USED, USED_AUTO, WITHDRAWN):
            continue  # untouched, rejected or changed (his own answer replaces it): not in force
        out.append((use.created_at, 1, str(key), {
            'question': shown(item.question), 'answer': '', 'by': act_by(use, members), 'at': iso(use.created_at),
            'kind': FOUND_KIND, 'id': str(key), 'quotes': found_quotes(item), 'reading': _shown_or(item.answer),
            'withdrawn': iso(last.created_at) if last.action == WITHDRAWN else None, 'can_change': not running}))
    return [entry[3] for entry in sorted(out, key=lambda entry: entry[:3])]


def service_date_corrected_json(encounter, read, shown_: bool) -> Optional[dict]:
    """The date of service a member corrected (R3-14, D-F-31) - {date, by, at} - or None; nothing reads it unless
    ``shown_``: ICD-10 on for the workspace now, or the round the page shows coded with ICD-10 on (encounter_json:
    a round coded with it on was coded with the corrected date, and keeps showing it, U-Q1). The date is
    user_values.service_date_corrected (lane A's answers endpoint writes it; the document's first date is never
    overwritten); who and when are those of its audit row, encounter.service_date_corrected (ids only, never the date),
    the newest among the activity's rows."""
    if not shown_:
        return None
    value = _values(encounter).get('service_date_corrected')
    if not isinstance(value, str) or not DATE_SHAPE.fullmatch(value):
        return None
    event = next((item for item in reversed(read.events) if item.event == 'encounter.service_date_corrected'), None)
    named = event is not None and event.actor_id is not None and event.actor_id in read.members
    return {'date': value, 'by': event.actor.label() if named else OPERATOR,
            'at': iso(event.created_at) if event is not None else None}


def _release_3_activity(name, data, who) -> str:
    """The activity's release-3 sentences (R3-17; D-X-74 (d): "Not right"), each fixed, from counts only."""
    if name == 'answers.searched':
        asked, accepted = data.get('questions'), data.get('accepted')
        if not _positive(asked) or type(accepted) is not int or not 0 <= accepted <= asked:
            return ''  # nothing was sent to look (a skipped step): no sentence claims a search
        if accepted == 0:
            return SEARCHED_NONE_TEXT
        return (f'The coding review found answers to {accepted} of {_plural(asked, "question", "questions")} in the '
                f'document.')
    count = data.get('count')
    if name == 'answers.found_used' and _positive(count):
        return f'{who} used {_plural(count, "answer", "answers")} found in the document.'
    if name == 'answers.found_rejected' and _positive(count):
        return f'{who} marked {_plural(count, "answer", "answers")} found in the document as not right.'
    if name == 'answers.found_changed':
        return f'{who} changed an answer found in the document.'
    if name == 'answers.found_withdrawn' and _positive(count):
        return f'{OPERATOR} withdrew {_plural(count, "answer", "answers")} found in the document.'
    if name == 'encounter.service_date_corrected':
        return f'{who} corrected the date of service.'
    return ''


# --- the activity ------------------------------------------------------------------------------------------------------------

def _plural(value, one, many) -> str:
    return f'{value} {one if value == 1 else many}'


def _positive(value) -> bool:
    return type(value) is int and value > 0


def _activity_text(event, numbers, members, dictated=False) -> str:
    data = event.data if isinstance(event.data, dict) else {}
    who = event.actor.label() if event.actor_id is not None and event.actor_id in members else OPERATOR
    name = event.event
    if name == 'encounter.created':
        if data.get('kind') != Revision.PASTE:
            return f'Uploaded by {who}.'
        return f'Sent from Dictation Studio by {who}.' if dictated else f'Pasted by {who}.'
    if name == 'coding.round_queued':
        if data.get('automatic') is True:  # release 3 (R3-12): written with no actor, never a member's act
            return AUTOMATIC_ROUND_TEXT
        return f'{who} asked for the coding review again.' if data.get('trigger') == Round.RETRY else ''
    if name == 'encounter.addenda_added':
        return f'{who} added the signed {addenda_word(data.get("count"))} to the text that is coded.'
    if name == 'answers.recorded' and type(data.get('count')) is int:
        return f'{who} answered {_plural(data["count"], "question", "questions")}.'
    if name in RELEASE_3_EVENTS:
        return _release_3_activity(name, data, who)
    if name in ('coding.round_done', 'coding.round_failed'):
        number = numbers.get(data.get('round'))
        review = f'Coding review {number}' if number else 'The coding review'
        if name == 'coding.round_failed':
            if data.get('failure_kind') == state.SPECIALTY_STOP:  # D572
                return f'{review} was stopped by the specialty check before coding.'
            return f'{review} could not finish.'
        if data.get('codes') == 0:
            return f'{review} finished with no codes.'
        if type(data.get('questions')) is int and data['questions'] > 0:
            return f'{review} finished with {_plural(data["questions"], "question", "questions")}.'
        return f'{review} finished.'
    if name == 'decision.recorded' and 'round' in data and isinstance(data.get('code'), str):
        words = {decisions.APPROVE: 'approved', decisions.REJECT: 'rejected',
                 decisions.REVOKE: 'undid the decision on'}.get(data.get('action'))
        line = data.get('line')  # two lines can hold one code: the line names which (FIX-SPEC-2 section 5)
        code = shown_code(data['code'])  # the model-words item: a diagnosis's code as the page shows it
        named = f'{line} {code}' if isinstance(line, str) and line else code
        return f'{who} {words} {named}.' if words else ''
    if name == 'export.created':
        if data.get('fmt') == 'xlsx':  # D437: the approved report's Excel file, named apart from its PDF (D-X-18)
            return f'Approved Excel file made by {who}.'
        return f'{"Approved" if data.get("kind") == Export.APPROVED else "Draft"} download made by {who}.'
    if name == 'pipeline.stopped':
        return f'Stopped by {who}.'
    if name == 'pipeline.resumed':
        return f'Resumed by {who}.'
    if name == 'specialty.code_it':  # D572: the person's choice, who and when
        return f'{who} chose Code it.'
    if name == 'specialty.not_coded':
        return f"{who} chose Don't code it."
    return ''


# The events the activity shows (_activity_text's): read in SQL by name (release 1, C1 item 8; FLOW-11 (4)), so no other
# row of the document's audit trail - an operator's act, a reuse of a report, whatever a later release records - is read
# into the page. Reads of the document are AccessRecords, in their own table, and never reach it.
ACTIVITY_EVENTS = ('encounter.created', 'coding.round_queued', 'answers.recorded', 'coding.round_done',
                   'coding.round_failed', 'decision.recorded', 'export.created', 'pipeline.stopped', 'pipeline.resumed',
                   *RELEASE_3_EVENTS, 'specialty.code_it', 'specialty.not_coded',  # D572: the practice's choices
                   'encounter.addenda_added')


class ActivityRead(NamedTuple):
    """What the activity reads, once per detail (three statements, as release 2's): {round id: its number}, the user
    ids holding a membership of the workspace, and the audit rows of ACTIVITY_EVENTS, oldest first. The corrected date's
    who and when (service_date_corrected_json) and the answers' who (answers_json) are read from the same rows.
    Release 4 (lane SV; CONTRACT J7): ``marks``, {round number: (coded with ICD-10 on, the corrected date its context
    holds or None)}, read by the same statement as the numbers, for the round's date_correction (no statement added)."""
    numbers: dict
    members: set
    events: list
    marks: Optional[dict] = None


def workspace_members(encounter) -> set:
    """The user ids holding a membership of the encounter's workspace, active or not: the only accounts an act is
    named by."""
    return set(models.Membership.objects.filter(workspace_id=encounter.workspace_id).values_list('user_id', flat=True))


def _mark_keys() -> tuple:
    """The two keys of a round's context a round mark reads (round_marks), never the whole context."""
    return KeyTransform(jobs.ICD10_KEY, 'context'), KeyTransform(jobs.CORRECTED_DATE_KEY, 'context')


def _mark(icd10, corrected) -> tuple:
    """A round's mark from its context's two keys as read: (coded with ICD-10 on, its corrected date or None) - the
    rules of round_icd10_mode and context_corrected_date."""
    return isinstance(icd10, str) and icd10 in ICD10_ON, context_corrected_date({jobs.CORRECTED_DATE_KEY: corrected})


def round_marks(rounds) -> dict:
    """{number: its mark (_mark)} of ``rounds``, a queryset of coding rounds, in one statement: what
    started_by_date_correction compares."""
    return {number: _mark(icd10, corrected) for number, icd10, corrected in rounds.values_list('number', *_mark_keys())}


def activity_read(encounter) -> ActivityRead:
    numbers, marks = {}, {}
    for pk, number, icd10, corrected in Round.objects.filter(encounter_id=encounter.pk).values_list(
            'pk', 'number', *_mark_keys()):
        numbers[str(pk)] = number
        marks[number] = _mark(icd10, corrected)
    members = workspace_members(encounter)
    events = list(encounter.audit_events.filter(event__in=ACTIVITY_EVENTS).select_related('actor')
                  .order_by('created_at', 'pk'))
    return ActivityRead(numbers, members, events, marks)


def activity_json(encounter, read=None, dictated=None) -> list:
    """What happened to the document, oldest first, each in a fixed sentence (never an event's stored data as text).
    An act names its member - anyone holding a membership of the workspace, active or not - and anyone else's act (a
    platform operator's retry) reads as CPT Studio's: who did it is the operator's record, never the practice's.
    ``read``: the activity's rows when the caller has read them (activity_read), else read here; ``dictated`` likewise
    (made_by_dictation)."""
    read = read if read is not None else activity_read(encounter)
    dictated = made_by_dictation(encounter) if dictated is None else dictated
    out = []
    for event in read.events:
        text = _activity_text(event, read.numbers, read.members, dictated)
        if text:
            out.append({'at': iso(event.created_at), 'text': text})
    return out


# --- the encounter ------------------------------------------------------------------------------------------------------------

def encounter_json(encounter, membership, *, now=None, user=None) -> dict:
    """GET /api/encounters/<id> (BUILD-SPEC 6). Release 2 (R2-25): the latest round is read once, and its decisions once
    (state.decisions_of), so the state, the codes' decisions and the exports' current marks are of one reading: the state
    is state.derive's (compute's rules) over those decisions, and an export is earlier than the round's newest decision,
    revokes included.
    Release 3 (R3-15): the features in force for the workspace (feature_modes) are read once, from the member's
    workspace - the encounter's, loaded with its category by the API (access.active_membership), so no statement is
    added, and none at all on a tree without lane F's module; whether a job runs is read once (the progress, the
    answers' Change, the date's correction); the found answers are two statements (none without a round); the
    official-list notes add one statement only when a stored state is checked again (coded_round); the corrected date's
    who and when come from the activity's own rows. The diagnoses, the code rows' pointers and facts, and the corrected
    date are shown by the latest round's own ICD-10 mode, and its diagnoses are decided by it too; the live setting
    governs only the rounds made from now on - the date's correction, which a send carries into the next round (U-Q1,
    decisions-3). A latest round stopped with a found answer CPT Studio withdrew is shown as a failed round, read from
    the found answers already read (withdrawn_stop: no statement; the lead's decisions-4 A-Q3). The actions offered on
    the round's lines and diagnoses are decisions.allowed_actions' given who opens the page, the round and the withdrawn
    ids already read, so an agent is never offered the approval decisions.record refuses on a round carrying a found
    answer CPT Studio withdrew (the lead's decisions-5 L-12, decisions-6 U-FIX). ``user``: who opens the page, when the
    caller holds it - the API's request user, already read, so no statement is added (acting); else the member's user
    is read, one statement, only for a reviewer on a document with a withdrawn found answer."""
    now = now or timezone.now()
    can_review = bool(membership.can_review)
    round_ = state.latest_round(encounter)
    decided_rows = state.decisions_of(round_) if round_ is not None else []
    current_now = state.current_of(decided_rows)
    current = current_now if round_ is not None and round_.state == Round.DONE else {}
    value = state.derive(round_, current_now) if round_ is not None else stored_state(encounter, False)
    waiting = value if value in bulk.STATES else None  # the bulk upload: no round yet (studio.bulk)
    decided = max((decision.created_at for decision in decided_rows), default=None)
    # the member's workspace is the encounter's (access.scoped_encounter) and is loaded with its category: no statement;
    # the practice export's reader holds none (member_modes: both off)
    icd10, auto_answer = member_modes(membership)
    icd10_on = icd10 in ICD10_ON  # the live setting: what the next round is coded with - never a coded round's (U-Q1)
    running = jobs.busy(encounter) if round_ is not None else False
    found = found_records(encounter) if round_ is not None else NO_FOUND
    read = activity_read(encounter)
    user, withdrawn = acting(membership, found, user)  # who opens the page, and the withdrawn ids already read
    # release 4.5: the round shown's page check - its own column, loaded with it (no statement) - for the document
    # block's page_check and each line's page_note
    page_facts = getattr(round_, 'page_facts', None) if round_ is not None else None
    codes, diagnoses = coded_rows(round_, current, can_review, user=user, withdrawn=withdrawn, page_facts=page_facts)
    dates_shown = icd10_on or round_icd10_mode(round_) is not None  # a round coded with ICD-10 on keeps its date
    document = document_json(encounter, page_facts)
    # what a send that starts the next round is offered for, but for the date's own ICD-10
    restarts = (can_review and round_ is not None and not running
                and value not in (state.OTHER_SPECIALTY, state.NOT_CODED))  # D572: Code it first
    # coding the note again with the addenda its codes were made without: a page's offer, which a record leaves out
    if restarts and 'addenda' in document and not agent_on_real_documents(user):
        document['can_code_addenda'] = True
    return {
        'id': str(encounter.pk), 'title': encounter.title, 'created_at': iso(encounter.created_at),
        'updated_at': iso(encounter.updated_at), 'state': value, 'state_label': ROW_STATE_LABELS.get(value, value),
        'permissions': {'can_review': can_review},
        'document': document,
        'context': {'service_date': service_date(encounter), 'insurance': insurance(encounter)},
        'progress': (bulk.progress_block(encounter, now, can_review) if waiting else
                     progress_json(encounter, round_, can_review, now, running=running,
                                   withdrawn=withdrawn_stop(round_, found))),
        'round': round_json(round_, marks=read.marks) if round_ is not None else None,
        'codes': codes,
        'diagnoses': diagnoses,
        'questions': page_questions(round_, found, auto_answer, diagnoses),
        'answers': answers_json(encounter, found, members=read.members, running=running),
        'notes': notes_json(round_),
        # (the left-out blocker said per reader: a person who reviews in the practice, told what to do - the lead's
        # D836 (C), R19S-2; a reader the caller does not name - the practice export's - is told who can)
        'readiness': (bulk.readiness_block(waiting, encounter, person=can_review and user is not None
                                           and getattr(user, 'actor_kind', None) != models.User.AGENT)
                      if waiting else readiness(round_, current)),
        'reports': reports_json(encounter, round_, decided),
        'activity': activity_json(encounter, read, document['kind'] == Revision.PASTE and document['name'] == DICTATED),
        'service_date_corrected': service_date_corrected_json(encounter, read, dates_shown),
        # the bulk upload's date (the lead's D630, the owner's D566): where a settled one came from - the reads that
        # agreed, with the note's words - or, while it waits for a person, why and what the readings offer: its own
        # page's "Needs your date" card (bulk.js) reads it; and a single upload's whose specialty check read the date
        # nobody typed; none for any other document
        'date_read': bulk.date_read_json(encounter) if bulk.first_words(encounter) else None,
        # the correction goes into the next round, which codes the latest round's revision (D-X-64): an earlier review
        # has none, and lane A's endpoint refuses it there (decisions.record_changes; refutation round 1, truth-1)
        'can_correct_date': restarts and icd10_on,
    }


def started_by_date_correction(round_, marks=None) -> bool:
    """Whether a send that corrected the date of service started ``round_`` (CONTRACT J7: round.date_correction),
    derived from the rounds' own contexts - no model change. A correction is an answers send (decisions.record_changes,
    the only writer of user_values.service_date_corrected) that writes the new date and starts the next round in the
    same transaction, and a round coded with ICD-10 on holds the corrected date in force when it was made
    (jobs.context_snapshot). So it started the round when the round is an answers round of number 2 or more, not the
    automatic round, coded with ICD-10 on and holding a corrected date, and the round before it was coded with ICD-10 on
    too and held another corrected date or none. Where the round before was coded with ICD-10 off or by an earlier
    release - which would hold no corrected date whatever the document's - it cannot tell and answers False: the page
    keeps today's words ("after your answers"), true of every send of the answers endpoint. ``marks``: round_marks of the
    document's rounds when the caller has read them (activity_read: no statement); else the round before is read here,
    one statement, and only for a round that could qualify."""
    if (round_ is None or round_.trigger != Round.ANSWERS or round_.number < 2
            or getattr(round_, 'automatic_from_id', None) is not None or round_icd10_mode(round_) is None):
        return False
    corrected = context_corrected_date(round_.context if isinstance(round_.context, dict) else {})
    if corrected is None:
        return False
    if marks is None:
        marks = round_marks(Round.objects.filter(encounter_id=round_.encounter_id, number=round_.number - 1))
    before = marks.get(round_.number - 1)
    return before is not None and before[0] and before[1] != corrected


def round_json(round_, *, marks=None) -> dict:
    """A round as an act's answer gives it (the encounter's ``round`` block). ``automatic`` (release 3, R3-12): the round
    the answer step started by itself, with every question of the round before it answered from the document.
    ``found_used`` (release 3, R3-16): how many answers found in the document the round was coded with - those its
    context names (lane A's jobs.found_named), a withdrawn one included, since a withdrawal changes no round's context:
    the automatic round's banner says this number (refutation round 1, truth-5); 0 for a round coded with none.
    Release 4 (lane SV; CONTRACT J7): ``icd10``, the round was coded with ICD-10-CM on (round_icd10_mode), so a round
    that lists no diagnosis found none; ``date_correction``, a send that corrected the date started it
    (started_by_date_correction; ``marks`` as it reads them). Both False for a round coded with ICD-10 off."""
    return {'number': round_.number, 'trigger': round_.trigger, 'finished_at': iso(round_.finished_at),
            'automatic': getattr(round_, 'automatic_from_id', None) is not None,
            'found_used': len(jobs.found_named(round_)),
            'icd10': round_icd10_mode(round_) is not None,
            'date_correction': started_by_date_correction(round_, marks)}
