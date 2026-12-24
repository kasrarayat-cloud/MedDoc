#!/usr/bin/env python3
"""Scan every customer surface of a running CPT Studio for what a customer must never be shown - and nothing else.

    python3 ops/scan_customer.py --base-url https://cpt.quillmd.com --credentials customer.json --out EVIDENCE_DIR
        [--encounter ID ...] [--all [--limit N]] [--operator-json DIR]

The owner directive of 2026-11-03 (section 2) keeps provider and model identities, usage, request ids, hashes, trace
links, retrieval logs and rule ids out of every customer screen, API response and download, enforced on the server
(cpt-studio/CORE-UX-DESIGN.md sections 5 and 7). This tool signs a CUSTOMER account in and makes only GET requests:

  GET /                         the customer page, and each same-origin script and stylesheet its HTML names (script src,
                                link rel stylesheet, modulepreload or preload): scanned whole; since release 4 its
                                scripts are exactly app.js then billing.js, both its own, and no inline script
                                (bundle.scripts; lane S0's contract, section 10). Not the PDF library the
                                page imports on demand to draw a PDF (studio/static/studio/lib/pdfjs-<version>/, named on
                                <body> as data-pdf-module and data-pdf-worker): third-party files byte-identical to their
                                npm package, sealed by sha256 - in its MANIFEST.json, and by the Django suite's own digest
                                of every file and the manifest (tests/test_frontend.py PDF_LIB_DIGEST), so a changed file
                                fails the suite until that line changes too - and never scanned as CPT Studio's own
                                wording (DECISIONS D368; the shared denylist's 'bundle' surface states the exception)
  GET /api/session              against the customer contract's session keys, scanned
  GET /api/billing              release 4 (the contract's J2): the contract's billing answer, scanned, while the session
                                serves a billing block; 404 {"error": "Not found."} while it is null (billing off)
  GET /api/billing/activity.csv release 4 (J3): a CSV download - text/csv, cpt-studio-billing-<day>.csv, the header row
                                When, What, Document, Amount, On the monthly bill, Balance after - scanned cell by cell,
                                while billing is on; 404 while it is off. A body that is not a 200 - that 404 among them -
                                is scanned as an API answer is, whatever billing's state (round 4 of lane RL, RL-r4-0-0)
  GET every console billing URL each must answer 404 to this session (/ops/billing, its export, the practice's account
                                page, the spending export: lane S0's contract, section R)
  GET /api/encounters           the list's first page, against the contract's list keys, scanned; with --all also its
                                later pages (?before=<the page's next>, release 2's paged list: R2-19, R2-24) until
                                --limit documents are listed or none follows, each held to the contract and scanned -
                                and the run fails when it listed fewer than GET /api/session counts (at most --limit).
                                A later page counts toward the member's list limit (120 a minute, R2-21): one refused
                                429 with Retry-After of 1-61 s is waited out and asked for again, at most twice a page
  for each encounter named (--encounter, repeatable) or listed (--all, at most --limit, newest first):
    GET /api/encounters/<id>             against the contract (every key listed, nothing else), scanned
    GET <document.original_url>          its status and headers only: the document is the customer's own
    GET <document.view_url>              likewise (the original, or the PDF a Word file was converted to)
    GET <reports[].download_url>         every customer export, scanned whole, with no X-Content-SHA256 header: a TXT
                                         or CSV as its text; a PDF (served as application/pdf, opening with %PDF- or
                                         listed as pdf) as the text pypdf extracts from each page, as a reader sees it
                                         (invisible format characters deleted, control characters read as spaces):
                                         its running header and footer line by line, its body as one stream over
                                         every page with only the text inside a printed quotation of the document set
                                         aside, neighbouring lines also read joined (over a line break, a page break
                                         or a quotation) - and its document information values; never its raw bytes
                                         (its trailer /ID is 32 hex characters; its streams are compressed). A PDF that
                                         cannot be read, or that holds what the scan does not read (bookmarks, a form,
                                         page labels, annotations, an image ...), fails the scan; it never passes. An
                                         Excel file (listed as xlsx, served as the spreadsheet type, or a zip holding
                                         xl/workbook.xml: owner direction D437) as its three sheet names and the text of
                                         every cell, each scanned whole, read from its eight known parts only - never
                                         its zip's bytes; one that cannot be read, or holds any other part, a DOCTYPE or
                                         ENTITY, a formula, a hyperlink or a cell neither an inline string nor a number,
                                         fails the scan
    GET every /ops/ URL of it            each must answer 404 to this session (the operator console's pages)
    GET every removed URL of it          each must answer 404 (the earlier trace and operator API, for everyone)
  POST /logout/ and GET /api/session     the session must then be refused (verify_login.py's sign-out proof)

Every body and header is scanned with ops/verification/customer-denylist.json (the browser walk ops/walk.cjs reads the
same list, and this module's tests run its vectors) - and an /api/ answer's ETag must be absent or a quoted UUID (W/
allowed; release 2's in-page view carries one, R2-15): anything else, a hash above all (API.md), is a hard header hit,
as the walk reads it; a static file's own validators are WhiteNoise's and are not read - and every payload is held to
ops/verification/customer-contract.json
- the Fable coding build's customer contract (client contract customer-2026-12-24); the Django suite holds the server to
the same file through this module's readers (tests/test_api_customer.py). A string that is one of the encounter's own
quotations - the passages of its document its codes cite and, from release 3 (R3-15, R3-17), its diagnoses cite, the
answers found in it rest on, a conflict offers and an earlier answer carries - is not scanned; a passage chosen between
passages that say different things, served in its fixed rendering ("The document says: «…»", and " (page N)"), is set
aside the same way inside that rendering, whose own words are scanned; and the coding review's reading of a found answer
- like a modifier, a pointer's line and code, a diagnosis's code and a question's codes - is never set aside as a
quotation (NEVER_QUOTED), whatever words a passage holds. --operator-json DIR adds an operator view's
own identifiers, read by the paths the denylist names (deny_value_paths; files <encounter id>.json and, optionally,
<encounter id>.trace.json): the Fable coding build's operator console is server-rendered and its denylist names none, so
the option only matters for a denylist that names some.

Sign-in and transport are ops/verify_login.py's: --credentials a private JSON file with top-level "username" and
"password" (or --username with --password-file), refused if a group or other user may read it; TLS verified; a plain
http base URL only on the loopback; no redirect followed; the password never printed or written. Stdlib only, but for
pypdf, imported only to read a PDF export (requirements-dev.txt): where it is missing, a PDF export fails the scan.

The evidence, OUT/scan-evidence.json (which must not exist yet), holds every request made (method, path, status), the
encounters scanned, every check and the hits (where and what matched, never a password). Exit 0 when every hard check
passed, 1 when any failed or the run stopped, 2 on a usage error before any request.
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import json
import platform
import re
import secrets
import sys
import time
import unicodedata
import xml.etree.ElementTree as ElementTree
import zipfile
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('cpt_scan_customer_login', HERE / 'verify_login.py')
login = importlib.util.module_from_spec(_spec)
sys.modules.setdefault('cpt_scan_customer_login', login)
_spec.loader.exec_module(login)

EVIDENCE_SCHEMA = 'cpt-studio-customer-scan@1'
EVIDENCE_NAME = 'scan-evidence.json'
DENYLIST = json.loads((HERE / 'verification' / 'customer-denylist.json').read_text(encoding='utf-8'))
CONTRACT = json.loads((HERE / 'verification' / 'customer-contract.json').read_text(encoding='utf-8'))
# ASCII-only and case-insensitive, as the walk's JavaScript reads the same patterns ('gi' without 'u'): Python's re.I
# alone would fold the long s and the Kelvin sign onto ASCII letters, which JavaScript does not. A pattern marked
# "case_sensitive": true (design v2, FINAL-V2 4.12 [R:MO-2]: a provider name joined to a word by its case alone) is
# matched with its case as written, ASCII-only, as the walk reads it ('g').
FLAGS = re.ASCII | re.IGNORECASE
PATTERNS = [(p['id'], p['severity'], frozenset(p['surfaces']),
             re.compile(p['source'], re.ASCII if p.get('case_sensitive') is True else FLAGS))
            for p in DENYLIST['patterns']]
# Release 4 (the lead's R4-3; lane S0's contract, S0-7): the phrases removed on the surfaces each names only, after the
# 'allowed' strings and before any pattern runs - 'Using credit:' and 'credit limit' on the page, the JSON and the files
# (the denylist's allowed_phrases_about) - matched as the patterns are, as the walk reads them
ALLOWED_PHRASES = [(p['id'], frozenset(p['surfaces']), re.compile(p['source'], FLAGS))
                   for p in DENYLIST.get('allowed_phrases', [])]
FORBIDDEN_KEYS = frozenset(DENYLIST['forbidden_keys'])
DENY_SHAPE = re.compile(DENYLIST['deny_value_shape'])
ISO_TIMESTAMP = re.compile(CONTRACT['iso_pattern'])
DATE_ONLY = re.compile(CONTRACT['date_pattern'])
UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
# An /api/ answer's ETag, when it has one (release 2, R2-15 and R2-24): a quoted UUID, W/ allowed - never a hash.
API_ETAG = re.compile(r'(?:W/)?"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"')
LIST_PATH = '/api/encounters'
LIST_RETRIES, LIST_WAIT_MAX = 2, 61  # R2-21: a later page counts toward list.member; over it, 429 with Retry-After
RETRY_AFTER = re.compile(r'[0-9]{1,3}')
# Response headers that carry no customer-facing wording (as the walk's own list, ops/walk.cjs).
UNSCANNED_HEADERS = frozenset({'set-cookie', 'date', 'etag', 'last-modified', 'content-length', 'content-security-policy',
                               'content-security-policy-report-only', 'strict-transport-security', 'permissions-policy',
                               'report-to', 'nel', 'expires', 'cache-control', 'vary', 'connection', 'keep-alive',
                               'transfer-encoding', 'content-encoding', 'accept-ranges', 'age'})
# The operator console's GET pages (studio/operator.py, cptstudio/urls.py), each 404 to a customer; and what was removed
# for everyone - the earlier trace, the earlier operator API and its script - each 404 whoever asks.
OPS_GET_PATHS = ('/ops/', '/ops/encounters/{id}', '/ops/encounters/{id}/original')
REMOVED_PATHS = ('/api/encounters/{id}/trace', '/ops/api/encounters/{id}', '/ops/assets/ops.js')
# Release 4 (lane S0's contract, section R): the console's billing pages, its export and the spending export, each 404 to
# a customer as every console page is ({ws}: the session's own practice, the account page an operator would open).
OPS_BILLING_PATHS = ('/ops/billing', '/ops/billing/export.csv', '/ops/billing/{ws}', '/ops/spending/export.csv')
# Release 4 (the contract's J1 to J3): the practice's billing - the summary and its ledger page, and the activity CSV, a
# download outside the client contract - read while the session serves a billing block and answered 404 while it is
# null (billing off: nothing read or recorded)
BILLING_PATH, BILLING_CSV_PATH = '/api/billing', '/api/billing/activity.csv'
BILLING_CSV_HEADER = ['When', 'What', 'Document', 'Amount', 'On the monthly bill', 'Balance after']
BILLING_CSV_NAME = re.compile(r'attachment; filename="?cpt-studio-billing-[0-9]{4}-[0-9]{2}-[0-9]{2}\.csv"?')
# J3's amount cell (round 2 of lane RL, RL-r2-0-3): a sign, whole dollars and two decimals ('-8.00', '0.00') - never
# cents, a dollar sign, a separator or a neutralising apostrophe (lane BS's plain_amount writes it so)
BILLING_CSV_AMOUNT = re.compile(r'-?[0-9]+\.[0-9]{2}')
BILLING_OFF = {'error': 'Not found.'}
# Release 4 (lane S0's contract, section 10; the repair of S0's review finding 5): the customer page's scripts - exactly
# app.js and then billing.js, each as {% static %} names it (WhiteNoise's manifest adds a 12-hex hash), from the page's
# own origin; no inline script and nothing from another origin
PAGE_SCRIPTS = ('app', 'billing')
PAGE_SCRIPT = re.compile(r'/static/studio/(app|billing)(?:\.[0-9a-f]{12})?\.js')
MAX_HITS = 60


# --- the shared denylist (ops/verification/customer-denylist.json); ops/walk.cjs is the same reader ----------------

@dataclass
class ScanContext:
    document_text: str = ''
    deny_values: list = field(default_factory=list)
    allowed: list = field(default_factory=list)


def scan_context(document_text: str = '', deny_values=(), allowed=()) -> ScanContext:
    text = document_text or ''
    values = sorted({value for value in deny_values if value and value not in text})
    allowed = sorted({item for item in [*DENYLIST['allowed'], *allowed] if item}, key=len, reverse=True)
    return ScanContext(text, values, allowed)


def _excerpt(text: str, at: int, length: int) -> str:
    start = max(0, at - 24)
    end = at + length + 24
    return ('…' if start else '') + re.sub(r'\s+', ' ', text[start:end]) + ('…' if end < len(text) else '')


# A JSON value that is never a passage of the document: a code line's modifier is part of the code line the coding
# review returned, so it is scanned whole even when a quotation holds the same words (SEC-S4: a modifier 'Claude' beside
# a cited 'Dr. Claude Example ...' was set aside as a part of the quotation); release 3 (R3-15): a found answer's
# reading is the coding review's sentence, never the document's words (D-F-33), so it is scanned whole too, and so are
# the model-written values release 3 serves as written: a pointer's line and code (codes[].diagnoses[] and
# second_check_diagnoses[]), a diagnosis's code and a question's codes (a D or E line's among them) - refutation round
# 1, contract-6: the SEC-S4 shape on the new fields. The walk's scanJson reads the same paths (lane M mirrors this one).
NEVER_QUOTED = re.compile(r'\.modifiers\[\d+\]$|\.reading$|\.(?:diagnoses|second_check_diagnoses)\[\d+\]\.(?:line|code)$'
                          r'|\.questions\[\d+\]\.codes\[\d+\]$')
# Release 3 (R3-14, D-X-66): a passage chosen between passages that say different things is served in its fixed
# rendering - an option's 'choice', the chosen answer's 'answer' - whose passage is the document's own words: set aside
# when it is a part of the document, as a whole quotation is, and the rendering's own words scanned (scan_text).
CHOSEN_RENDERING = re.compile(r'The document says: «(.+)»(?: \(page [1-9][0-9]*\))?', re.DOTALL)


def without_allowed(text: str, ctx: ScanContext, surface: str) -> str:
    """``text`` with every 'allowed' string removed (each read as a space), then every allowed phrase of ``surface``
    (ALLOWED_PHRASES: release 4's credit wording, on the page, the JSON and the files only)."""
    for allowed in ctx.allowed:
        text = text.replace(allowed, ' ')
    for _phrase, surfaces, regex in ALLOWED_PHRASES:
        if surface in surfaces:
            text = regex.sub(' ', text)
    return text


def scan_text(text, ctx: ScanContext, surface: str, where: str = '', hits: list | None = None,
              quotable: bool = True) -> list:
    """The hits of one string on one surface ({id, severity, surface, where, match}). A string that is a substring of
    the document text is a quotation of it and is not scanned (bundle text always is), unless it is not ``quotable``
    (NEVER_QUOTED)."""
    hits = [] if hits is None else hits
    raw = text if isinstance(text, str) else ('' if text is None else str(text))
    if not raw.strip():
        return hits
    if quotable and surface != 'bundle' and ctx.document_text and raw in ctx.document_text:
        return hits
    chosen = CHOSEN_RENDERING.fullmatch(raw) if quotable and surface != 'bundle' and ctx.document_text else None
    if chosen is not None and chosen.group(1) in ctx.document_text:
        raw = raw[:chosen.start(1)] + ' ' + raw[chosen.end(1):]  # the passage set aside; the rendering's words scanned
    cleaned = without_allowed(raw, ctx, surface)
    for pattern_id, severity, surfaces, regex in PATTERNS:
        if surface not in surfaces:
            continue
        for match in regex.finditer(cleaned):
            hits.append({'id': pattern_id, 'severity': severity, 'surface': surface, 'where': where,
                         'match': _excerpt(cleaned, match.start(), len(match.group()))})
    if surface != 'bundle':
        for value in ctx.deny_values:
            if value in cleaned:
                hits.append({'id': 'deny_value', 'severity': 'hard', 'surface': surface, 'where': where,
                             'match': f'{value[:14]}…'})
    return hits


def scan_json(value, ctx: ScanContext, where: str = '$', hits: list | None = None, surface: str = 'json') -> list:
    """Every string value and every key of a JSON value; a forbidden key is a hit by itself; a value at a NEVER_QUOTED
    path is scanned whole."""
    hits = [] if hits is None else hits
    if isinstance(value, str):
        return scan_text(value, ctx, surface, where, hits, quotable=not NEVER_QUOTED.search(where))
    if isinstance(value, list):
        for index, item in enumerate(value):
            scan_json(item, ctx, f'{where}[{index}]', hits, surface)
    elif isinstance(value, dict):
        for key, item in value.items():
            if key in FORBIDDEN_KEYS:
                hits.append({'id': 'forbidden_key', 'severity': 'hard', 'surface': surface, 'where': f'{where}.{key}',
                             'match': key})
            scan_text(key, ctx, surface, f'{where}.{key} (key)', hits)
            scan_json(item, ctx, f'{where}.{key}', hits, surface)
    return hits


def csv_row_problems(rows: list) -> list:
    """What is wrong with J3's data rows (round 2 of lane RL, RL-r2-0-3: the header alone was read): each holds the
    header's six cells, its Amount is J3's amount and its Balance after empty (a row on a monthly bill) or J3's amount;
    [] when nothing is. Rows are named by their number, never by what they hold."""
    problems = []
    for number, row in enumerate(rows, start=1):
        if len(row) != len(BILLING_CSV_HEADER):
            problems.append(f'row {number} holds {len(row)} cell(s), not {len(BILLING_CSV_HEADER)}')
        elif not BILLING_CSV_AMOUNT.fullmatch(row[3]):
            problems.append(f'row {number}: its Amount is not J3\'s -8.00 form')
        elif row[5] != '' and not BILLING_CSV_AMOUNT.fullmatch(row[5]):
            problems.append(f'row {number}: its Balance after is neither empty nor J3\'s -8.00 form')
    return problems


def csv_rows(text: str) -> list:
    """RFC 4180 rows (quoted cells, doubled quotes, CR LF or LF)."""
    rows, row, cell, quoted, i = [], [], '', False, 0
    while i < len(text):
        ch = text[i]
        if quoted:
            if ch == '"' and text[i + 1:i + 2] == '"':
                cell += '"'
                i += 1
            elif ch == '"':
                quoted = False
            else:
                cell += ch
        elif ch == '"':
            quoted = True
        elif ch == ',':
            row.append(cell)
            cell = ''
        elif ch in '\r\n':
            if ch == '\r' and text[i + 1:i + 2] == '\n':
                i += 1
            row.append(cell)
            rows.append(row)
            row, cell = [], ''
        else:
            cell += ch
        i += 1
    if cell or row:
        row.append(cell)
        rows.append(row)
    return rows


def scan_file(text: str, ctx: ScanContext, name: str, fmt: str, hits: list | None = None) -> list:
    """A downloaded file, whole: a CSV cell by cell, a TXT line by line, any quoted passage that is the document's own
    text set aside (an export quotes the document)."""
    hits = [] if hits is None else hits
    if fmt == 'csv':
        for r, row in enumerate(csv_rows(text), start=1):
            for c, cell in enumerate(row, start=1):
                scan_text(cell, ctx, 'file', f'{name} row {r} cell {c}', hits)
        return hits
    for index, line in enumerate(re.split(r'\r?\n', text), start=1):
        rest = line
        for quoted in re.findall(r'"[^"]*"', line):
            if quoted[1:-1] in ctx.document_text:
                rest = rest.replace(quoted, '""', 1)
        if rest.strip() and rest.strip() in ctx.document_text:
            continue
        scan_text(rest, ctx, 'file', f'{name} line {index}', hits)
    return hits


# --- a PDF export: the text it shows, never its bytes ------------------------------------------------------------------

PDF_TYPE = 'application/pdf'
# The curly quotation marks the PDF export prints every quotation between (studio/physician_pdf.py): a quotation may
# wrap over several lines and continue over a page break. Only what lies between them can be the document's own words.
OPEN_QUOTE, CLOSE_QUOTE = '“', '”'
# What a PDF can show beside its pages' text and its document information, which this scan does not read: a PDF that
# holds any of them is a scan problem, never a pass (a CPT Studio export holds none). Page labels are the names a viewer
# shows for the pages in its page box ("Claude Fable 1"), not text on any page.
UNREAD_IN_CATALOG = {'/Outlines': 'bookmarks', '/AcroForm': 'a form', '/Names': 'a names tree (attachments, scripts or '
                     'destinations)', '/OpenAction': 'an open action', '/AA': 'document actions',
                     '/Metadata': 'an XMP metadata stream', '/PageLabels': 'page labels'}
UNREAD_ON_PAGE = {'/Annots': 'annotations', '/AA': 'page actions'}
# The entries this scan knows a CPT Studio export holds - what ReportLab writes for it - and reads past: any other entry
# of the trailer, the catalog, a page or a page's resources (optional content, a page's own XMP stream, article threads,
# encryption ...) is something the scan does not read, so the PDF fails it (a list of what is unread can never be whole).
READ_IN_TRAILER = frozenset({'/Size', '/Root', '/Info', '/ID'})
READ_IN_CATALOG = frozenset({'/Type', '/Pages', '/PageMode'})
READ_ON_PAGE = frozenset({'/Type', '/Parent', '/Resources', '/MediaBox', '/Contents', '/Rotate', '/Trans'})
READ_IN_RESOURCES = frozenset({'/Font', '/ProcSet'})
# What a reader never sees as itself, so the PDF's text is read without it (a name with an invisible character inside
# it, "Cl<U+200E>aude", reads "Claude"): Unicode's default-ignorable code points - zero-width spaces and joiners, the
# bidirectional marks, embeddings and isolates, the invisible operators, variation selectors, the soft hyphen, the
# Hangul fillers, tags, the object replacement character (which the report's fonts draw as nothing, so the report
# deletes it) - and every other format character (category Cf) are deleted; a C0 or C1 control character is
# read as a space, as the report prints one (studio/physician_pdf.py clean_text). pypdf gives U+0000 for a character the
# PDF's font has no glyph for (a .notdef box), so that reads as a space too.
_INVISIBLE = re.compile('[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u202a-\u202e'
                        '\u2060-\u206f\u3164\ufe00-\ufe0f\ufeff\uffa0\ufff0-\ufffc\U0001bca0-\U0001bca3'
                        '\U0001d173-\U0001d17a\U000e0000-\U000e0fff]')
_CONTROL = re.compile('[\x00-\x1f\x7f-\x9f]')


class Unreadable(Exception):
    """A download that claims to be a PDF and cannot be read as one, or a Python without pypdf: a scan problem, never a
    pass. The message says why, never with the file's words."""


@dataclass
class PdfReading:
    pages: list     # the text pypdf extracts from each page, in order
    metadata: dict  # each entry of the document information dictionary: its name (without '/') -> its value as text


def visible(text: str) -> str:
    """One line of a PDF's text as a reader sees it: every default-ignorable or other format character deleted, every
    C0 or C1 control character a space (_INVISIBLE, _CONTROL). A line break is a control character too, so this reads
    a line, never a page."""
    text = _CONTROL.sub(' ', text)
    if text.isascii():
        return text
    return ''.join(ch for ch in _INVISIBLE.sub('', text) if unicodedata.category(ch) != 'Cf')


def is_pdf(body: bytes, content_type: str = '') -> bool:
    """A download is read as a PDF when it is served as one (Content-Type application/pdf) or opens as one (%PDF-)."""
    return (content_type or '').split(';', 1)[0].strip().lower() == PDF_TYPE or body.startswith(b'%PDF-')


def _resolved(value):
    return value.get_object() if hasattr(value, 'get_object') else value


# A known limit of drawn: with pypdf 7.x a printed line that opens with punctuation, right after a line that ends in a
# right-to-left word, is joined to that line and its punctuation moves to that word ('/ops/' reads '/ ops/'), so a
# machine term in that place is not found. The product's own wording never holds a right-to-left word.
def drawn(page) -> str:
    """A page's text, each text object the page draws on a line of its own. pypdf's plain text puts two of one printed
    line together, since 7.2.0 often with nothing between them ("CPT® coding summaryThe codes"): a word at such a seam
    is no whole word any more, and a pattern that asks for one passes over it. The suite reads our PDFs through this
    too (tests/support/rounds.py pdf_pages)."""
    parts = []
    page.extract_text(visitor_text=lambda text, *_: parts.append(text),
                      visitor_operand_after=lambda operator, *_: parts.append('\n') if operator == b'BT' else None)
    return '\n'.join(line for line in (part.strip(' ') for part in ''.join(parts).split('\n')) if line)


def read_pdf(body: bytes) -> PdfReading:
    """The text of each page of a PDF and its document information values, read by pypdf in its strict mode (a file it
    would have to repair is not read). Unreadable when pypdf is missing, when it cannot read the body, when the PDF has
    no page or a page gives no visible text (visible), or when it holds what this scan does not read
    (UNREAD_IN_CATALOG - page labels among them -, UNREAD_ON_PAGE, an image or form object). The pages are returned as
    pypdf extracted them, a line for each text object (drawn); scan_pdf reads them as a reader sees them."""
    try:
        from pypdf import PdfReader  # imported only here: the rest of this tool is stdlib only
    except ImportError:
        raise Unreadable('pypdf is not installed for this Python, so the PDF could not be read') from None
    try:
        reader = PdfReader(io.BytesIO(body), strict=True)
        catalog = _resolved(reader.trailer['/Root'])
        unread = [what for key, what in UNREAD_IN_CATALOG.items() if key in catalog]
        unread += [f'the entry {key} of the trailer' for key in sorted(set(reader.trailer) - READ_IN_TRAILER)]
        unread += [f'the entry {key} of the catalog'
                   for key in sorted(set(catalog) - READ_IN_CATALOG - set(UNREAD_IN_CATALOG))]
        pages = []
        for number, page in enumerate(reader.pages, start=1):
            unread += [f'{what} on page {number}' for key, what in UNREAD_ON_PAGE.items() if key in page]
            unread += [f'the entry {key} of page {number}'
                       for key in sorted(set(page) - READ_ON_PAGE - set(UNREAD_ON_PAGE))]
            resources = _resolved(page.get('/Resources')) or {}
            if _resolved(resources.get('/XObject')):
                unread.append(f'an image or form object on page {number}')
            unread += [f'the resource {key} of page {number}'
                       for key in sorted(set(resources) - READ_IN_RESOURCES - {'/XObject'})]
            pages.append(drawn(page))
        info = reader.metadata or {}
        metadata = {str(key).lstrip('/'): str(info[key]) for key in info}
    except Exception as exc:  # noqa: BLE001 - whatever pypdf raises, the file was not read
        raise Unreadable(f'pypdf could not read it as a PDF ({type(exc).__name__})') from None
    if unread:
        raise Unreadable(f'it holds {", ".join(unread)}, which this scan does not read')
    if not pages:
        raise Unreadable('it has no page')
    empty = [str(number) for number, text in enumerate(pages, start=1)
             if not any(visible(line).strip() for line in re.split(r'\r?\n', text))]
    if empty:
        raise Unreadable(f'no text could be read from page {", ".join(empty)}')
    return PdfReading(pages, metadata)


def _squeezed(text: str) -> str:
    return ' '.join(text.split())


def _bare(text: str) -> str:
    return ''.join(text.split())


REPLACEMENT = chr(0xFFFD)  # what the report prints for a character none of its fonts draws (studio/physician_pdf.py)


def _of_document(printed: str, document: str) -> bool:
    """``printed`` (a quotation's text as the PDF gives it, white space removed) is a part of ``document`` (likewise):
    compared with no white space at all, because the layout breaks a line inside a long token (a URL, a run of
    underscores) without a hyphen or a space, and with each U+FFFD standing for one character or none, because the report
    prints U+FFFD for a character its fonts cannot draw - which can be one this reading deletes from the document (a
    format character) or removes with the white space."""
    if not printed:
        return False
    if REPLACEMENT not in printed:
        return printed in document
    # The literal pieces between runs of U+FFFD, a run of k standing for 0 to k characters. A run at either end can stand
    # for nothing, so only the pieces from the first literal to the last are placed: by the set of document positions
    # each placement can end at, in time linear in the document for each piece (a pattern of k optional wildcards
    # backtracks exponentially on a run of undrawable characters, refutation round 4).
    parts = re.split('(' + re.escape(REPLACEMENT) + '+)', printed)
    literals, gaps = parts[0::2], [len(run) for run in parts[1::2]]
    if literals[0] == '':
        literals, gaps = literals[1:], gaps[1:]
    if literals and literals[-1] == '':
        literals, gaps = literals[:-1], gaps[:-1]
    if not literals:
        return True  # nothing but undrawn characters: no word of it can be read, so none can be scanned
    # The usual case first: each U+FFFD one character of the document, a fixed-width pattern that opens with a literal (the
    # runs at either end, which can stand for nothing, are left off) and has no optional part, so it stops at its first
    # placement; only a quotation that fails it (an undrawn white space or format character the reading removed) is
    # placed piece by piece below (refutation rounds 5 and 6). It answers nothing the placement below would not.
    fixed = re.escape(literals[0]) + ''.join(f'.{{{gap}}}' + re.escape(literal) for gap, literal in zip(gaps, literals[1:]))
    if re.search(fixed, document, re.DOTALL):
        return True
    ends, at = set(), document.find(literals[0])
    while at >= 0:
        ends.add(at + len(literals[0]))
        at = document.find(literals[0], at + 1)
    for gap, literal in zip(gaps, literals[1:]):
        ends = {end + skip + len(literal) for end in ends for skip in range(gap + 1)
                if document.startswith(literal, end + skip)}
        if not ends:
            return False
    return bool(ends)


def _running_count(pages: list) -> int:
    """How many lines lead every page alike: the report's running header and footer (the brand, the status line, the
    identity line, the footer note and the "CPT-<ref> · r<n> / <page> of <pages>" line), which studio/physician_pdf.py
    draws first on each page, so pypdf reads them first. A line is the same on every page once its white space is
    squeezed and its own "<page> of <pages>" is set aside. A one-page PDF has none: nothing repeats."""
    if len(pages) < 2:
        return 0
    total = len(pages)
    keyed = [[re.sub(rf'(?<!\d)0*{number} of 0*{total}$', '# of #', _squeezed(line)) for line in lines]
             for number, lines in enumerate(pages, start=1)]
    count = 0
    for column in zip(*keyed):
        if len(set(column)) != 1:
            break
        count += 1
    return count


def _quotations_aside(stream: str, document: str) -> list:
    """The spans of ``stream`` (a run of PDF lines joined by line breaks) that are printed quotations of the document,
    marks included: each opens with a curly opening mark and closes with a curly closing mark, and its text is a part of
    ``document``, which is given with no white space (_of_document). A quotation whose own text holds a closing mark is
    followed to the last closing mark up to which its text is still the document's. A mark that opens no quotation of
    the document is the product's own wording, as is everything outside the spans."""
    spans, at = [], 0
    while True:
        start = stream.find(OPEN_QUOTE, at)
        if start < 0:
            return spans
        end, close = None, stream.find(CLOSE_QUOTE, start + 1)
        while close >= 0:
            if not _of_document(_bare(stream[start + 1:close]), document):
                break
            end, close = close, stream.find(CLOSE_QUOTE, close + 1)
        if end is None:
            at = start + 1
        else:
            spans.append((start, end + 1))
            at = end + 1


def _where(name: str, place: tuple) -> str:
    return f'{name} page {place[0]} line {place[1]}'


def _where_joined(name: str, first: tuple, second: tuple) -> str:
    if first[0] == second[0]:
        return f'{name} page {first[0]} lines {first[1]}-{second[1]}'
    return f'{name} page {first[0]} line {first[1]} to page {second[0]} line {second[1]}'


def _scan_stream(lines: list, document: str, ctx: ScanContext, name: str, hits: list) -> None:
    """``lines`` ((page, line) place, text), in reading order, as one stream: every printed quotation of the document
    set aside (_quotations_aside, however many lines and pages it runs over), then each line's remaining text - the
    product's own wording, white space squeezed - scanned whole (never as a quotation, whatever words the document
    shares with it), and each joined to the line of product wording before it, wherever that is: over a page break and
    over a quotation set aside, so a phrase cut in two by either is read as one."""
    stream = '\n'.join(text for _, text in lines)
    blanked = list(stream)
    for start, end in _quotations_aside(stream, document):
        for index in range(start, end):
            if blanked[index] != '\n':
                blanked[index] = ' '
    previous = None
    for (place, _), text in zip(lines, ''.join(blanked).split('\n')):
        own = _squeezed(text)
        if not own:
            continue
        scan_text(own, ctx, 'file', _where(name, place), hits, quotable=False)
        if previous is not None:
            _scan_joint(previous[1], own, ctx, _where_joined(name, previous[0], place), hits)
        previous = (place, own)


def _scan_joint(first: str, second: str, ctx: ScanContext, where: str, hits: list) -> None:
    """What spans the break between two neighbouring lines of product wording in a PDF (each line was scanned alone):
    the two read joined by a space, each with the allowed strings removed first as scan_text removes them, and only a
    match that starts in the first line and ends in the second reported. Never joined with nothing between them: most
    line ends fall between words, and two words read as one fail clean reports (refutation round 3), so a token the
    layout cuts mid-word is read as two (a known limit; the page JSON holds it whole while its round is current)."""
    cleaned = [without_allowed(line, ctx, 'file') for line in (first, second)]
    joined, joint = f'{cleaned[0]} {cleaned[1]}', len(cleaned[0])
    for pattern_id, severity, surfaces, regex in PATTERNS:
        if 'file' not in surfaces:
            continue
        for match in regex.finditer(joined):
            if match.start() < joint and match.end() > joint + 1:
                hits.append({'id': pattern_id, 'severity': severity, 'surface': 'file', 'where': where,
                             'match': _excerpt(joined, match.start(), len(match.group()))})


def scan_pdf(reading: PdfReading, ctx: ScanContext, name: str, hits: list | None = None) -> list:
    """A PDF export as read_pdf read it, every line read as a reader sees it (visible). The running header and footer
    that lead every page alike (_running_count) are scanned on each page as lines of their own, joined only to each
    other. The rest - the body of every page - is one stream (_scan_stream): only the text inside a printed quotation
    (between the curly marks the report prints a quotation between, over however many lines and pages it runs) is set
    aside, and only while it is the document's own words (_of_document); every other line is the
    product's wording and is scanned whole, even a line whose words a quotation also holds (a code line's modifier
    "Claude" wrapped onto a line of its own beside a cited "Dr. Claude Example ..."). Neighbouring lines of product
    wording are also read joined, for a phrase the layout cut in two ("tool" / "calls"), over a line break, a page break
    or a quotation set aside. Then every document information value, read as a reader sees it and scanned whole: never
    a quotation."""
    hits = [] if hits is None else hits
    document = _bare(visible(ctx.document_text))
    pages = [[visible(line) for line in re.split(r'\r?\n', text)] for text in reading.pages]
    running = _running_count(pages)
    body = []
    for page_number, lines in enumerate(pages, start=1):
        places = [((page_number, index), line) for index, line in enumerate(lines, start=1)]
        _scan_stream(places[:running], document, ctx, name, hits)
        body += places[running:]
    _scan_stream(body, document, ctx, name, hits)
    for key, value in reading.metadata.items():
        scan_text(_squeezed(visible(value)), ctx, 'file', f'{name} metadata {key}', hits, quotable=False)
    return hits


# --- an Excel export (owner direction D437): the text of its cells, never its zip's bytes ------------------------------

XLSX_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
# The eight parts CPT Studio's Excel file is made of (studio/physician_xlsx.py PARTS: release 3 appended the third sheet,
# the approved diagnoses), and what each may hold: anything
# else - document properties, shared strings, comments, a drawing, an external link, a macro project, custom XML,
# printer settings, a calculation chain, defined names, a header or footer, a number format - is something this scan
# does not read, so the file fails it, as a PDF holding what the scan does not read does.
XLSX_MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
XLSX_SHEETS = ('xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml', 'xl/worksheets/sheet3.xml')
XLSX_PARTS = {
    '[Content_Types].xml': ('Types', ('Default', 'Override')),
    '_rels/.rels': ('Relationships', ('Relationship',)),
    'xl/workbook.xml': ('workbook', ('bookViews', 'sheets')),
    'xl/_rels/workbook.xml.rels': ('Relationships', ('Relationship',)),
    'xl/styles.xml': ('styleSheet', ('fonts', 'fills', 'borders', 'cellStyleXfs', 'cellXfs', 'cellStyles')),
    XLSX_SHEETS[0]: ('worksheet', ('dimension', 'sheetViews', 'sheetFormatPr', 'cols', 'sheetData', 'pageMargins',
                                   'ignoredErrors')),
    XLSX_SHEETS[1]: ('worksheet', ('dimension', 'sheetViews', 'sheetFormatPr', 'cols', 'sheetData', 'pageMargins',
                                   'ignoredErrors')),
    XLSX_SHEETS[2]: ('worksheet', ('dimension', 'sheetViews', 'sheetFormatPr', 'cols', 'sheetData', 'pageMargins',
                                   'ignoredErrors')),
}
_XLSX_ESCAPED = re.compile('_x([0-9A-Fa-f]{4})_')  # SpreadsheetML's escaped character, as a spreadsheet reads it
_XLSX_NUMBER = re.compile('-?[0-9]+(?:\\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?')


@dataclass
class XlsxReading:
    sheets: list  # the workbook's sheet names, in order
    cells: list   # (sheet name, reference, text) of every cell, in order: an inline string's text decoded, a number


def _local(tag) -> str:
    return tag.rsplit('}', 1)[-1] if isinstance(tag, str) else ''


def is_xlsx(body: bytes, content_type: str = '', fmt=None) -> bool:
    """A download is read as an Excel file when it is listed as one (fmt xlsx), served as one, or is a zip holding
    xl/workbook.xml - before the text path, so an Excel file is never read as its zip's bytes."""
    if fmt == 'xlsx' or (content_type or '').split(';', 1)[0].strip().lower() == XLSX_TYPE:
        return True
    if not body.startswith(b'PK\x03\x04'):
        return False
    try:
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            return 'xl/workbook.xml' in archive.namelist()
    except Exception:  # noqa: BLE001 - not a readable zip: not one by its contents (listed or served as one it still is)
        return False


def read_xlsx(body: bytes) -> XlsxReading:
    """The sheet names and every cell of an Excel export, read from its eight known parts only (XLSX_PARTS), each part
    checked to hold only the children this scan reads. Unreadable when it is not a zip that reads whole, holds a part
    the scan does not read or lacks one, holds a DOCTYPE or an ENTITY (refused before any parsing), a part that is not
    UTF-8 XML, a formula, a hyperlink, or a cell that is neither an inline string nor a number: a scan problem, never a
    pass. The message says why, never with the file's words."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(body))
    except Exception:  # noqa: BLE001 - whatever zipfile raises, the file was not read
        raise Unreadable('it is not a zip that can be read') from None
    with archive:
        names = archive.namelist()
        unknown = [name for name in names if name not in XLSX_PARTS]
        if unknown or len(names) != len(set(names)) or set(names) != set(XLSX_PARTS):
            raise Unreadable(f'it holds {len(unknown)} part(s) this scan does not read and '
                             f'{len(set(XLSX_PARTS) - set(names))} of its {len(XLSX_PARTS)} parts are missing')
        try:
            damaged = archive.testzip() is not None
        except Exception:  # noqa: BLE001 - an entry that cannot be read whole is a damaged zip
            damaged = True
        if damaged:
            raise Unreadable('an entry of its zip could not be read whole')
        roots = {}
        for name, (root_tag, children) in XLSX_PARTS.items():
            data = archive.read(name)
            if b'<!DOCTYPE' in data or b'<!ENTITY' in data:
                raise Unreadable(f'{name} holds a DOCTYPE or an ENTITY, which this scan does not read')
            try:
                data.decode('utf-8')
                root = ElementTree.fromstring(data)
            except (UnicodeDecodeError, ElementTree.ParseError):
                raise Unreadable(f'{name} is not UTF-8 XML') from None
            if _local(root.tag) != root_tag or any(_local(child.tag) not in children for child in root):
                raise Unreadable(f'{name} holds what this scan does not read')
            roots[name] = root
    sheets = [sheet.get('name') or '' for sheet in roots['xl/workbook.xml'].iter(f'{{{XLSX_MAIN}}}sheet')]
    if len(sheets) != len(XLSX_SHEETS):
        raise Unreadable(f'its workbook names {len(sheets)} sheet(s), not the {len(XLSX_SHEETS)} this scan reads')
    cells = []
    for sheet, name in zip(sheets, XLSX_SHEETS):
        for element in roots[name].iter():
            if _local(element.tag) == 'f':
                raise Unreadable(f'{name} holds a formula')
            if _local(element.tag) in ('hyperlinks', 'hyperlink'):
                raise Unreadable(f'{name} holds a hyperlink')
        for cell in roots[name].iter(f'{{{XLSX_MAIN}}}c'):
            if cell.get('t') == 'inlineStr':
                text = ''.join(item.text or '' for item in cell.iter(f'{{{XLSX_MAIN}}}t'))  # every <t>, runs included
            elif cell.get('t') is None and _XLSX_NUMBER.fullmatch((cell.findtext(f'{{{XLSX_MAIN}}}v') or '').strip()):
                text = cell.findtext(f'{{{XLSX_MAIN}}}v').strip()
            else:
                raise Unreadable(f'{name} holds a cell of a type this scan does not read')
            cells.append((sheet, cell.get('r') or '?', _XLSX_ESCAPED.sub(lambda m: chr(int(m.group(1), 16)), text)))
    return XlsxReading(sheets, cells)


def scan_xlsx(reading: XlsxReading, ctx: ScanContext, name: str, hits: list | None = None) -> list:
    """An Excel export as read_xlsx read it: each sheet name, then each cell whole, as a reader sees it (visible), on the
    file surface, named '<name> <sheet> <reference>'. Nothing is set aside as the document's own words: the file places
    no quotation, so every cell is the product's words, a member's name, a code, a date, a count or the coding review's
    modifiers as written - read whole, as the page's JSON reads a modifier (NEVER_QUOTED)."""
    hits = [] if hits is None else hits
    for index, sheet in enumerate(reading.sheets, start=1):
        scan_text(_squeezed(visible(sheet)), ctx, 'file', f'{name} sheet {index} name', hits, quotable=False)
    for sheet, ref, text in reading.cells:
        scan_text(_squeezed(visible(text)), ctx, 'file', f'{name} {sheet} {ref}', hits, quotable=False)
    return hits


def scan_headers(headers, ctx: ScanContext, where: str, hits: list | None = None) -> list:
    hits = [] if hits is None else hits
    items = headers.items() if isinstance(headers, dict) else headers
    for name, value in items:
        if name.lower() in UNSCANNED_HEADERS:
            continue
        scan_text(name, ctx, 'header', f'{where} header {name} (name)', hits)
        scan_text(str(value), ctx, 'header', f'{where} header {name}', hits)
    return hits


def etag_hits(headers, path: str, hits: list | None = None) -> list:
    """The hit of an /api/ answer whose ETag is anything but a quoted UUID (W/ allowed; R2-24): an ETag must never be a
    hash. A static answer's (any other path's) ETag is WhiteNoise's and is not read."""
    hits = [] if hits is None else hits
    if not path.startswith('/api/'):
        return hits
    items = headers.items() if isinstance(headers, dict) else headers
    for name, value in items:
        if name.lower() == 'etag' and not API_ETAG.fullmatch(str(value).strip()):
            hits.append({'id': 'etag_shape', 'severity': 'hard', 'surface': 'header', 'where': f'GET {path} header {name}',
                         'match': str(value)[:120]})
    return hits


def harvest(value, dotted: str) -> list:
    """The strings at a dotted path ('a.b[]' takes each element of a.b, a numeric part indexes a list)."""
    nodes = [value]
    for part in dotted.split('.'):
        each = part.endswith('[]')
        key = part[:-2] if each else part
        found = []
        for node in nodes:
            if isinstance(node, list) and key.isdigit():
                nxt = node[int(key)] if int(key) < len(node) else None
            elif isinstance(node, dict):
                nxt = node.get(key)
            else:
                nxt = None
            if each:
                found.extend(nxt if isinstance(nxt, list) else [])
            elif nxt is not None:
                found.append(nxt)
        nodes = found
    return [node for node in nodes if isinstance(node, str)]


def _quote_texts(rows, key='quotes') -> list:
    """The passages' texts under ``key`` of each row (a list of dicts, each passage {text, ...})."""
    return [quote.get('text') for row in (rows if isinstance(rows, list) else []) if isinstance(row, dict)
            for quote in (row.get(key) if isinstance(row.get(key), list) else []) if isinstance(quote, dict)]


def quotations(encounter) -> str:
    """The encounter's own quotations - every passage of its document a code cites (codes[].quotes[].text); from release
    3 (R3-15), every passage its diagnoses cite (diagnoses[].quotes), the answers found in it rest on and a conflict
    offers (questions[].found.quotes and .options) and an earlier answer carries (answers[].quotes) - one per line: what
    scan_text sets aside as the document's own text. Never a reading: the coding review's words are scanned."""
    encounter = encounter if isinstance(encounter, dict) else {}
    found = [question.get('found') for question in (encounter.get('questions') or []) if isinstance(question, dict)]
    quotes = (_quote_texts(encounter.get('codes')) + _quote_texts(encounter.get('diagnoses'))
              + _quote_texts(found) + _quote_texts(found, 'options') + _quote_texts(encounter.get('answers')))
    return '\n'.join(quote for quote in quotes if isinstance(quote, str) and quote.strip())


def deny_values_from(encounter: dict, trace: dict | None = None) -> list:
    """Every identifier the operator view (and its trace) holds that a customer surface must never carry:
    identifier-shaped (a digit or . : @ / - in it) and at least deny_value_min_length long."""
    paths = DENYLIST['deny_value_paths']
    values = [v for p in paths['encounter'] for v in harvest(encounter, p)]
    if trace:
        values += [v for p in paths['trace'] for v in harvest(trace, p)]
    return sorted({v for v in values if len(v) >= DENYLIST['deny_value_min_length'] and DENY_SHAPE.search(v)})


# --- the shared contract (ops/verification/customer-contract.json) --------------------------------------------------

def _kind(value) -> str:
    if value is None:
        return 'null'
    if isinstance(value, bool):
        return 'boolean'
    if isinstance(value, list):
        return 'a list'
    if isinstance(value, dict):
        return 'an object'
    return {int: 'number', float: 'number', str: 'string'}.get(type(value), type(value).__name__)


_SCALARS = {
    'string': lambda v: isinstance(v, str),
    'integer': lambda v: isinstance(v, int) and not isinstance(v, bool),
    'number': lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    'boolean': lambda v: isinstance(v, bool),
    'any': lambda v: True,
    'date': lambda v: isinstance(v, str) and bool(DATE_ONLY.match(v)),
    'iso': lambda v: isinstance(v, str) and bool(ISO_TIMESTAMP.match(v)),
}
_MISSING = object()


def shape_problems(value, node, where: str = '$', out: list | None = None, types: dict | None = None) -> list:
    """The differences between a value and a contract node, each '<where>: <what>'; at most 60. A node's "optional"
    (the model-words repair, the lead's D1212 (b): a diagnosis's decidable) names the keys a value may also carry, each
    held to its node when present; any other key is not in the contract."""
    out = [] if out is None else out
    types = CONTRACT['types'] if types is None else types
    if len(out) >= 60:
        return out
    if isinstance(node, str):
        nullable = node.endswith('?')
        base = node[:-1] if nullable else node
        test = _SCALARS.get(base)
        if test is None:
            out.append(f'{where}: the contract names an unknown type {base}')
        elif value is None and (nullable or base == 'any'):
            pass
        elif value is _MISSING or not test(value):
            out.append(f'{where}: {"nothing" if value is _MISSING else _kind(value)} where the contract has {node}')
        return out
    if not isinstance(node, dict):
        out.append(f'{where}: the contract node is not understood')
        return out
    if 'ref' in node:
        if value is None and node.get('nullable'):
            return out
        if node['ref'] not in types:
            out.append(f'{where}: the contract names an unknown type {node["ref"]}')
            return out
        return shape_problems(value, types[node['ref']], where, out, types)
    if value is None and node.get('nullable'):
        return out
    if 'enum' in node:
        if isinstance(value, bool) or value not in node['enum']:  # the contract's enums are words, never booleans
            out.append(f'{where}: {json.dumps(value)} is not one of {"|".join(str(item) for item in node["enum"])}')
        return out
    if 'items' in node:
        if not isinstance(value, list):
            out.append(f'{where}: {_kind(value)} where the contract has a list')
        else:
            for index, item in enumerate(value):
                shape_problems(item, node['items'], f'{where}[{index}]', out, types)
        return out
    if 'map' in node:
        if not isinstance(value, dict):
            out.append(f'{where}: {_kind(value)} where the contract has an object')
        else:
            for key, item in value.items():
                shape_problems(item, node['map'], f'{where}.{key}', out, types)
        return out
    if isinstance(node.get('keys'), dict):
        if not isinstance(value, dict):
            out.append(f'{where}: {_kind(value)} where the contract has an object')
            return out
        for key, child in node['keys'].items():
            if key not in value:
                out.append(f'{where}.{key}: missing (the contract lists it)')
            else:
                shape_problems(value[key], child, f'{where}.{key}', out, types)
        optional = node.get('optional') if isinstance(node.get('optional'), dict) else {}
        for key in value:
            if key in node['keys']:
                continue
            if key in optional:
                shape_problems(value[key], optional[key], f'{where}.{key}', out, types)
            else:
                out.append(f'{where}.{key}: not in the customer contract')
        return out
    out.append(f'{where}: the contract node is not understood')
    return out


# --- checks ------------------------------------------------------------------------------------------------------

def check_scan(check_id: str, hits: list, what: str) -> list:
    hard = [h for h in hits if h['severity'] == 'hard']
    soft = [h for h in hits if h['severity'] != 'hard']

    def words(items):
        shown = [f'{h["id"]} at {h["where"]}: {json.dumps(h["match"], ensure_ascii=False)}' for h in items[:6]]
        return '; '.join(shown) + (f'; and {len(items) - 6} more' if len(items) > 6 else '')

    out = [login.check(check_id, 'hard', not hard, f'{len(hard)} hit(s) in {what}: {words(hard)}' if hard
                       else f'{what}: no provider, model, usage, id, hash, trace, rule-id or orchestration text')]
    if soft:
        out.append(login.check(f'{check_id}.wording', 'soft', False, f'{len(soft)} soft hit(s) in {what}: {words(soft)}'))
    return out


def check_contract(value, schema: str, check_id: str) -> dict:
    problems = shape_problems(value, CONTRACT[schema])
    return login.check(check_id, 'hard', not problems,
                       f'{len(problems)} difference(s) from the customer contract: {"; ".join(problems[:10])}' if problems
                       else f'the {schema} payload carries every key the contract lists and nothing else')


class _Assets(HTMLParser):
    """The scripts and stylesheets a page loads, and how many inline scripts it holds."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.assets, self.scripts, self.inline, self._in_script, self._script_text = [], 0, 0, False, ''
        self.script_sources = []  # release 4: each script's src, in the page's order

    def handle_starttag(self, tag, attrs):
        attrs = {name: value or '' for name, value in attrs}
        if tag == 'script':
            if attrs.get('src'):
                self.scripts += 1
                self.assets.append(attrs['src'])
                self.script_sources.append(attrs['src'])
            else:
                self._in_script, self._script_text = True, ''
        elif tag == 'link' and attrs.get('href') and set(attrs.get('rel', '').lower().split()) & {'stylesheet', 'modulepreload', 'preload'}:
            self.assets.append(attrs['href'])

    def handle_data(self, data):
        if self._in_script:
            self._script_text += data

    def handle_endtag(self, tag):
        if tag == 'script' and self._in_script:
            self._in_script = False
            if self._script_text.strip():
                self.inline += 1


def page_assets(body: bytes) -> _Assets:
    parser = _Assets()
    parser.feed(body.decode('utf-8', 'replace'))
    parser.close()
    return parser


def script_problems(assets: _Assets, origin: str) -> list:
    """What makes the customer page's scripts other than release 4's two (PAGE_SCRIPTS: app.js, then billing.js, each a
    path of this origin, a manifest hash allowed, no query or fragment), each named once - [] when they are exactly
    those. An inline script, a script of another origin, a third script, either one missing and the two in the other
    order are each a problem; a stylesheet is no script."""
    problems = [f'{assets.inline} inline script(s)'] if assets.inline else []
    named = []
    for source in assets.script_sources:
        parts = urlsplit(source)
        if (parts.scheme or parts.netloc) and f'{parts.scheme}://{parts.netloc}' != origin:
            problems.append(f'a script from another origin: {source}')
            continue
        page = PAGE_SCRIPT.fullmatch(parts.path) if not (parts.query or parts.fragment) else None
        if page is None:
            problems.append(f'a script that is not one of the page\'s two: {source}')
            continue
        named.append(page.group(1))
    if not problems and named != list(PAGE_SCRIPTS):
        problems.append(f'the page names {", ".join(f"{name}.js" for name in named) or "no script"}, not '
                        + ' then '.join(f'{name}.js' for name in PAGE_SCRIPTS))
    return problems


class Scanner:
    """The signed-in customer session and what it reads; every request is listed by the transport before it is made."""

    def __init__(self, transport, origin: str, jar: dict):
        self.transport, self.origin, self.jar = transport, origin, jar
        self.checks, self.hits = [], {'json': [], 'header': [], 'file': [], 'bundle': []}

    def get(self, where: str, accept: str = 'application/json', read_body: bool = True):
        answer = self.transport.send('GET', where, headers=login._headers(self.origin, accept, login.cookie_header(self.jar)),
                                     read_body=read_body)
        etag_hits(answer.headers, where, self.hits['header'])  # every /api/ answer's ETag, whatever else reads it
        return answer

    def every_page(self, first: dict, ctx: ScanContext, limit: int) -> list:
        """The ids of the list's first page ``first`` and of its later pages, followed by their next cursors (GET only,
        each page held to the contract and scanned) until ``limit`` ids are listed or no page follows."""
        ids, page, seen = [], first, set()
        while isinstance(page, dict):
            ids += [row.get('id') for row in page.get('encounters') or [] if isinstance(row, dict)]
            cursor = page.get('next')
            if len(ids) >= limit or cursor is None:
                break
            if not isinstance(cursor, str) or cursor in seen:
                self.checks.append(login.check('customer.list_pages', 'hard', False, f'a list page named the next page '
                                               f'{json.dumps(cursor)}: not a cursor, or one already read'))
                break
            seen.add(cursor)
            where = f'{LIST_PATH}?before={quote(cursor, safe="")}'
            answer, page = self.json_get(where, ctx)
            for _retry in range(LIST_RETRIES):  # a 429 of the list limit: wait as it says, then the same page again
                headers = answer.headers.items() if isinstance(answer.headers, dict) else answer.headers
                wait = next((str(value).strip() for name, value in headers if name.lower() == 'retry-after'), '')
                if answer.status != 429 or not RETRY_AFTER.fullmatch(wait) or not 1 <= int(wait) <= LIST_WAIT_MAX:
                    break
                time.sleep(int(wait))
                answer, page = self.json_get(where, ctx)
            self.checks.append(check_contract(page, 'list', f'customer.list_contract.page{len(seen) + 1}')
                               if answer.status == 200 else
                               login.check(f'customer.list_contract.page{len(seen) + 1}', 'hard', False,
                                           f'GET {LIST_PATH}?before=... answered HTTP {answer.status}'))
            if answer.status != 200:
                break
        return list(dict.fromkeys(ids))

    def bundle(self, ctx: ScanContext) -> None:
        page = self.get('/', 'text/html')
        self.checks.append(login.check('bundle.read', 'hard', page.status == 200, f'GET / answered HTTP {page.status}'))
        if page.status != 200:
            return
        scan_text(page.body.decode('utf-8', 'replace'), ctx, 'bundle', 'GET /', self.hits['bundle'])
        assets = page_assets(page.body)
        foreign = []
        for address in dict.fromkeys(assets.assets):
            parts = urlsplit(address)
            if parts.scheme or parts.netloc:
                if f'{parts.scheme}://{parts.netloc}' != self.origin:
                    foreign.append(address)
                    continue
            where = parts.path + (f'?{parts.query}' if parts.query else '')
            asset = self.get(where, '*/*')
            if asset.status != 200:
                self.checks.append(login.check('bundle.read', 'hard', False, f'GET {where} answered HTTP {asset.status}'))
                continue
            scan_text(asset.body.decode('utf-8', 'replace'), ctx, 'bundle', f'GET {where}', self.hits['bundle'])
        wrong = script_problems(assets, self.origin)
        self.checks.append(login.check('bundle.scripts', 'hard', not wrong and not foreign,
                                       '; '.join(wrong + ([f'from another origin: {", ".join(foreign)}'] if foreign else []))
                                       or 'the customer page loads app.js then billing.js, both its own, and no inline '
                                          'script'))

    def billing(self, ctx: ScanContext, session) -> None:
        """Release 4 (the contract's J1 to J3, section R): the practice's billing as the session says it stands. While
        its billing is null (billing off) GET /api/billing answers 404 {"error": "Not found."} and its CSV 404; while
        it is a block, GET /api/billing is the contract's billing answer and GET /api/billing/activity.csv a CSV
        download - text/csv, cpt-studio-billing-<day>.csv, the contract's header row - scanned cell by cell. Every
        answer's body and headers are scanned: the CSV's, whatever its status and whatever billing's state, a 200 as a
        file and a refusal - billing off's 404 among them - as an API answer, on the json surface (round 4 of lane RL,
        RL-r4-0-0: that body was read and never scanned). Then every console billing page (OPS_BILLING_PATHS) answers
        404 to this session, as every console page does. A session that was not read leaves billing unknown: a failure,
        never read as off."""
        if not isinstance(session, dict) or 'billing' not in session:
            self.checks.append(login.check('billing.read', 'hard', False, f'GET {login.SESSION_PATH} served no billing key, '
                                           'so whether billing is on is not known; nothing of billing was judged'))
            return
        block = session.get('billing')
        answer, data = self.json_get(BILLING_PATH, ctx)
        if block is None:
            self.checks.append(login.check('billing.read', 'hard', answer.status == 404 and data == BILLING_OFF,
                                           f'billing is off and GET {BILLING_PATH} answered HTTP {answer.status} '
                                           f'{json.dumps(data)[:120]}' if (answer.status, data) != (404, BILLING_OFF)
                                           else f'billing is off: GET {BILLING_PATH} answered 404 {json.dumps(BILLING_OFF)}'))
        else:
            self.checks.append(check_contract(data, 'billing', 'billing.read') if answer.status == 200 else
                               login.check('billing.read', 'hard', False, f'the session serves a billing block and GET '
                                           f'{BILLING_PATH} answered HTTP {answer.status}'))
        csv = self.get(BILLING_CSV_PATH, 'text/csv')
        scan_headers(csv.headers, ctx, f'GET {BILLING_CSV_PATH}', self.hits['header'])
        # round 4 of lane RL (RL-r4-0-0): the CSV's body is scanned whatever its status and whatever billing's state - a
        # 200 as the file it is, cell by cell; a refusal (billing off's 404 among them) as every API answer is
        # (json_get), on the json surface. It was scanned only while billing was on and it answered 200, so a leak in
        # billing off's 404 passed where the same body on GET /api/billing failed.
        if csv.status == 200:
            scan_file(csv.body.decode('utf-8', 'replace'), ctx, 'billing.csv', 'csv', self.hits['file'])
        else:
            refused = csv.json()
            if refused is None:
                scan_text(csv.body.decode('utf-8', 'replace'), ctx, 'json', f'GET {BILLING_CSV_PATH} ({csv.status})',
                          self.hits['json'])
            else:
                scan_json(refused, ctx, f'GET {BILLING_CSV_PATH} ({csv.status})', self.hits['json'])
        if block is None:
            self.checks.append(login.check('billing.csv', 'hard', csv.status == 404,
                                           f'billing is off: GET {BILLING_CSV_PATH} answered HTTP {csv.status}'))
        else:
            headers = csv.headers.items() if isinstance(csv.headers, dict) else csv.headers
            named = {name.lower(): str(value) for name, value in headers}
            text = csv.body.decode('utf-8', 'replace')
            rows = csv_rows(text)
            problems = ([] if csv.status == 200 else [f'HTTP {csv.status}'])
            if csv.status == 200:
                if named.get('content-type', '').split(';', 1)[0].strip().lower() != 'text/csv':
                    problems.append(f'served as {named.get("content-type")!r}, not text/csv')
                if not BILLING_CSV_NAME.fullmatch(named.get('content-disposition', '')):
                    problems.append(f'named {named.get("content-disposition")!r}, not an attachment '
                                    'cpt-studio-billing-<day>.csv')
                if not rows or rows[0] != BILLING_CSV_HEADER:
                    problems.append(f'its header row is {rows[0] if rows else "missing"}, not {BILLING_CSV_HEADER}')
                else:
                    wrong = csv_row_problems(rows[1:])
                    if wrong:
                        problems.append(f'{len(wrong)} row(s) not as J3 writes them: ' + '; '.join(wrong[:3])
                                        + ('; ...' if len(wrong) > 3 else ''))
            self.checks.append(login.check('billing.csv', 'hard', not problems,
                                           f'GET {BILLING_CSV_PATH}: ' + '; '.join(problems) if problems else
                                           f'GET {BILLING_CSV_PATH}: a CSV of {max(len(rows) - 1, 0)} row(s) under the '
                                           'contract\'s header, each as J3 writes it, scanned cell by cell'))
        workspace = (session.get('workspace') or {}).get('id') if isinstance(session.get('workspace'), dict) else None
        probe, wrong = scan_context(), []
        for template in OPS_BILLING_PATHS:
            if '{ws}' in template and not (isinstance(workspace, str) and UUID.match(workspace)):
                wrong.append(f'{template}: the session names no practice to ask for')
                continue
            where = template.format(ws=workspace)
            got = self.get(where)
            scan_text(got.body.decode('utf-8', 'replace'), probe if got.status == 404 else ctx, 'json',
                      f'GET {where} ({got.status})', self.hits['json'])
            if got.status != 404:
                wrong.append(f'GET {where} -> {got.status}')
        self.checks.append(login.check('authorization.billing', 'hard', not wrong, '; '.join(wrong)
                                       or f'{len(OPS_BILLING_PATHS)} console billing URL(s), each 404 to the customer'))

    def json_get(self, where: str, ctx: ScanContext):
        answer = self.get(where)
        scan_headers(answer.headers, ctx, f'GET {where}', self.hits['header'])
        data = answer.json()
        if data is None:
            scan_text(answer.body.decode('utf-8', 'replace'), ctx, 'json', f'GET {where} (not JSON)', self.hits['json'])
        else:
            scan_json(data, ctx, f'GET {where}', self.hits['json'])
        return answer, data

    def pdf(self, body: bytes, ctx: ScanContext, name: str, check_id: str, url: str) -> dict:
        """A PDF export read and scanned (read_pdf, scan_pdf): the check that says it was read, or why it was not."""
        try:
            reading = read_pdf(body)
        except Unreadable as exc:
            return login.check(check_id, 'hard', False, f'GET {url}: {exc}; it was not scanned')
        scan_pdf(reading, ctx, name, self.hits['file'])
        return login.check(check_id, 'hard', True, f'GET {url}: read as a PDF, {len(reading.pages)} page(s) of text and '
                                                   f'{len(reading.metadata)} document information value(s) scanned')

    def xlsx(self, body: bytes, ctx: ScanContext, name: str, check_id: str, url: str) -> dict:
        """An Excel export read and scanned (read_xlsx, scan_xlsx): the check that says it was read, or why it was
        not."""
        try:
            reading = read_xlsx(body)
        except Unreadable as exc:
            return login.check(check_id, 'hard', False, f'GET {url}: {exc}; it was not scanned')
        scan_xlsx(reading, ctx, name, self.hits['file'])
        return login.check(check_id, 'hard', True, f'GET {url}: read as an Excel file, {len(reading.cells)} cell(s) of '
                                                   f'{len(reading.sheets)} sheet(s) scanned')

    def encounter(self, encounter_id: str, operator_dir: Path | None) -> dict:
        short = encounter_id[:8]
        operator, trace = None, None
        if operator_dir is not None:
            path = operator_dir / f'{encounter_id}.json'
            if path.is_file():
                operator = json.loads(path.read_text(encoding='utf-8'))
            traced = operator_dir / f'{encounter_id}.trace.json'
            if traced.is_file():
                trace = json.loads(traced.read_text(encoding='utf-8'))
        probe = scan_context()
        answer = self.get(f'/api/encounters/{encounter_id}')
        data = answer.json()
        text = ((operator or {}).get('revision') or {}).get('text') or quotations(data)
        ctx = scan_context(text, deny_values_from(operator, trace) if operator else (), [urlsplit(self.origin).hostname or ''])
        scan_headers(answer.headers, ctx, f'GET /api/encounters/{encounter_id}', self.hits['header'])
        record = {'id': encounter_id, 'status': answer.status, 'operator_view': operator is not None, 'reports': 0}
        if answer.status != 200 or not isinstance(data, dict):
            self.checks.append(login.check(f'encounter.{short}.read', 'hard', False, f'GET /api/encounters/{encounter_id} answered HTTP {answer.status}'))
            return record
        scan_json(data, ctx, f'GET /api/encounters/{encounter_id}', self.hits['json'])
        self.checks.append(check_contract(data, 'encounter', f'customer.contract.{short}'))
        for name, field in (('original', 'original_url'), ('view', 'view_url')):
            address = (data.get('document') or {}).get(field)
            if isinstance(address, str) and address.startswith('/'):
                got = self.get(address, '*/*', read_body=False)  # its headers: the document itself is the customer's own
                scan_headers(got.headers, ctx, f'GET {address}', self.hits['header'])
                self.checks.append(login.check(f'{name}.{short}', 'hard', got.status == 200, f'GET {address} answered HTTP {got.status}'))
        for report in data.get('reports') or []:
            url = report.get('download_url') if isinstance(report, dict) else None
            if not (isinstance(url, str) and url.startswith('/api/reports/')):
                self.checks.append(login.check(f'report.{short}.url', 'hard', False, f'a report with no customer download URL: {json.dumps(url)}'))
                continue
            got = self.get(url, '*/*')
            record['reports'] += 1
            scan_headers(got.headers, ctx, f'GET {url}', self.hits['header'])
            hashed = any(name.lower() == 'x-content-sha256' for name, _ in got.headers)
            self.checks.append(login.check(f'report.{short}.{report.get("kind")}.{report.get("fmt")}', 'hard', got.status == 200 and not hashed,
                                           f'GET {url} answered HTTP {got.status}' + ('; it carries X-Content-SHA256' if hashed else '')))
            if got.status == 200:
                name = f'{report.get("kind")}.{report.get("fmt")}'
                if report.get('fmt') == 'pdf' or is_pdf(got.body, got.content_type):
                    self.checks.append(self.pdf(got.body, ctx, name, f'report.{short}.{name}.text', url))
                elif is_xlsx(got.body, got.content_type, report.get('fmt')):  # before the text path (D-X-21)
                    self.checks.append(self.xlsx(got.body, ctx, name, f'report.{short}.{name}.cells', url))
                else:
                    scan_file(got.body.decode('utf-8', 'replace'), ctx, name, report.get('fmt', 'txt'), self.hits['file'])
        wrong = []
        for template in OPS_GET_PATHS + REMOVED_PATHS:
            where = template.format(id=encounter_id)
            got = self.get(where)
            scan_text(got.body.decode('utf-8', 'replace'), probe if got.status == 404 else ctx, 'json', f'GET {where} ({got.status})', self.hits['json'])
            if got.status != 404:
                wrong.append(f'GET {where} -> {got.status}')
        self.checks.append(login.check(f'authorization.{short}', 'hard', not wrong, '; '.join(wrong)
                                       or f'{len(OPS_GET_PATHS) + len(REMOVED_PATHS)} operator and removed URL(s), each 404 to the customer'))
        return record


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--base-url', required=True, help='the CPT Studio origin, e.g. https://cpt.quillmd.com')
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--credentials', type=Path, help='a private JSON file with top-level "username" and "password"')
    source.add_argument('--password-file', type=Path, help='a private file holding only the password (with --username)')
    parser.add_argument('--username', help='the account signed in with --password-file')
    parser.add_argument('--encounter', action='append', default=[], help='an encounter id to scan (repeatable)')
    parser.add_argument('--all', action='store_true', help='scan every encounter the list serves (at most --limit)')
    parser.add_argument('--limit', type=int, default=50, help='the most encounters --all scans (default 50)')
    parser.add_argument('--operator-json', type=Path, help='a directory of operator encounter JSON (<id>.json, <id>.trace.json)')
    parser.add_argument('--out', required=True, type=Path, help=f'the evidence directory (gets {EVIDENCE_NAME})')
    return parser.parse_args(argv)


def run(transport, origin: str, username: str, password: str, encounters: list, every: bool, limit: int,
        operator_dir: Path | None) -> dict:
    """The sign-in, the scans and the sign-out: {'checks', 'hits', 'encounters', 'signed_in', 'error'}."""
    jar, out = {}, {'checks': [], 'hits': {}, 'encounters': [], 'signed_in': False, 'error': None}
    try:
        page = transport.send('GET', login.LOGIN_PATH, headers=login._headers(origin, 'text/html'))
        login.apply_cookies(jar, page.set_cookies)
        hidden, problems = login.login_form(login.read_page(page.body), origin) if page.status == 200 else (None, [f'GET {login.LOGIN_PATH} answered HTTP {page.status}'])
        if problems:
            out['checks'].append(login.check('login.form', 'hard', False, '; '.join(problems)))
            return out
        fields = hidden + [('username', username), ('password', password)]
        answer = transport.send('POST', login.LOGIN_PATH, body=urlencode(fields).encode('utf-8'), headers=login._headers(
            origin, 'text/html', login.cookie_header(jar), form=True, referer=f'{origin}{login.LOGIN_PATH}'))
        login.apply_cookies(jar, answer.set_cookies)
        # the session cookie's name as the server serving now set it: release 1's __Host- one over https (B6), or an
        # earlier revision's plain one after a switch-back (refutation, rollback lens B-9)
        session = jar.get(login.served_cookie_names(jar, origin)[0])
        out['checks'].append(login.check('login.signed_in', 'hard', answer.status in (302, 303) and bool(session),
                                         f'POST {login.LOGIN_PATH} answered HTTP {answer.status}' + ('' if session else '; no session cookie was set')))
        if not session:
            return out
        out['signed_in'] = True
        scanner = Scanner(transport, origin, jar)
        try:
            base = scan_context(allowed=[urlsplit(origin).hostname or ''])
            scanner.bundle(base)
            reply, data = scanner.json_get(login.SESSION_PATH, base)
            scanner.checks.append(check_contract(data, 'session', 'session.contract') if reply.status == 200
                                  else login.check('session.contract', 'hard', False, f'GET {login.SESSION_PATH} answered HTTP {reply.status}'))
            scanner.billing(base, data if reply.status == 200 else None)  # release 4 (J1 to J3)
            listed, rows = scanner.json_get('/api/encounters', base)
            scanner.checks.append(check_contract(rows, 'list', 'customer.list_contract') if listed.status == 200
                                  else login.check('customer.list_contract', 'hard', False, f'GET /api/encounters answered HTTP {listed.status}'))
            named = list(dict.fromkeys(encounters))
            if every and isinstance(rows, dict) and listed.status == 200:
                listed_ids = scanner.every_page(rows, base, max(0, limit))
                counted = ((data or {}).get('counts') or {}).get('documents') if isinstance(data, dict) else None
                wanted = min(max(0, limit), counted) if isinstance(counted, int) and not isinstance(counted, bool) else None
                scanner.checks.append(login.check(
                    'customer.list_complete', 'hard', wanted is not None and len(listed_ids) >= wanted,
                    f'the list read {len(listed_ids)} document(s) over its pages; GET {login.SESSION_PATH} counts '
                    f'{counted!r} (at most --limit {limit} wanted)'))
                named += [item for item in listed_ids if item not in named][:max(0, limit)]
            for encounter_id in named:
                if not (isinstance(encounter_id, str) and UUID.match(encounter_id)):
                    scanner.checks.append(login.check('encounter.id', 'hard', False, f'not an encounter id: {json.dumps(encounter_id)}'))
                    continue
                out['encounters'].append(scanner.encounter(encounter_id, operator_dir))
            if not named:
                scanner.checks.append(login.check('encounters.scanned', 'soft', False, 'no encounter was named or listed, so none was scanned'))
        except Exception as exc:  # noqa: BLE001 - recorded; the sign-out below still runs
            out['error'] = str(exc) if isinstance(exc, login.RequestFailed) else f'{type(exc).__name__}: {exc}'
        out['checks'].extend(scanner.checks)
        for surface, what in (('json', 'the customer API bodies'), ('header', 'the customer response headers'),
                              ('file', 'the customer report downloads'), ('bundle', 'the served page and bundle')):
            out['checks'].extend(check_scan(f'scan.{surface}', scanner.hits[surface], what))
            out['hits'][surface] = scanner.hits[surface][:MAX_HITS]
        out['error'] = login.sign_out(transport, origin, jar, session, out['checks']) or out['error']
    except login.RequestFailed as exc:
        out['error'] = str(exc)
    return out


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        origin = login.origin_of(args.base_url)
        if args.password_file is not None:
            if not (args.username or '').strip():
                raise login.UsageError('--password-file needs --username, the account it signs in')
            username, password, mode = login.load_password_file(args.password_file, args.username)
        else:
            if args.username is not None:
                raise login.UsageError('--username goes with --password-file; a --credentials file names its own account')
            username, password, mode = login.load_credentials(args.credentials)
        bad = [item for item in args.encounter if not UUID.match(item)]
        if bad:
            raise login.UsageError(f'not an encounter id (a lowercase UUID): {", ".join(bad)}')
        if args.limit < 0:
            raise login.UsageError('--limit must not be negative')
        if args.operator_json is not None and not args.operator_json.is_dir():
            raise login.UsageError(f'--operator-json {args.operator_json} is not a directory')
        evidence_path = args.out / EVIDENCE_NAME
        if evidence_path.exists():
            raise login.UsageError(f'{args.out} already holds {EVIDENCE_NAME}; use a fresh --out directory')
    except login.UsageError as exc:
        print(f'scan_customer: {exc}', file=sys.stderr)
        return 2
    secret = login.Secret(password)
    args.out.mkdir(mode=0o700, parents=True, exist_ok=True)
    started = login.utc_now()
    transport = login.Transport(origin)
    try:
        outcome = run(transport, origin, username, password, args.encounter, args.all, args.limit, args.operator_json)
    except Exception as exc:  # noqa: BLE001 - a defect of this tool: recorded (scrubbed), and the run fails
        outcome = {'checks': [], 'hits': {}, 'encounters': [], 'signed_in': None, 'error': f'{type(exc).__name__}: {exc}'}
    failed = [item['id'] for item in outcome['checks'] if item['status'] == 'fail']
    result = 'pass' if not outcome['error'] and not failed and outcome['checks'] else 'fail'
    posts = [item for item in transport.requests if item['method'] != 'GET']
    unexpected = [item for item in posts if item['path'] not in (login.LOGIN_PATH, login.LOGOUT_PATH)]
    evidence = {
        'schema': EVIDENCE_SCHEMA,
        'run_id': f'scan-{started.replace("-", "").replace(":", "").replace(".", "")}-{secrets.token_hex(4)}',
        'started_at': started, 'finished_at': login.utc_now(), 'base_url': origin, 'synthetic_only': True,
        'tool': {'python': platform.python_version()}, 'credentials': {'username': username, 'file_mode': f'{mode:04o}'},
        'requests': transport.requests, 'only_get_beyond_sign_in_and_out': not unexpected,
        'encounters': outcome['encounters'], 'checks': outcome['checks'], 'hits': outcome['hits'],
        'run_error': outcome['error'], 'result': result if not unexpected else 'fail',
    }
    login.write_evidence(evidence_path, evidence, secret)
    print(secret.scrub(f'customer scan of {origin} as {username}: {evidence["result"]}'
                       + (f' [{", ".join(failed)}]' if failed else '')
                       + (f' (run stopped: {outcome["error"]})' if outcome['error'] else '')))
    print(f'evidence: {evidence_path}')
    return 0 if evidence['result'] == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())
