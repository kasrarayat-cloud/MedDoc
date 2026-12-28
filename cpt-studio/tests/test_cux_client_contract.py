"""Core repair (2026-11-03), decision (l): the customer page's client contract (studio/client_contract.py). A customer API
call that does not name the current page build - a tab left open on the previous release - is answered 409
client_outdated before the view runs; a download (a browser navigation) and the operator console are outside it; every
copy of the value (the server's, the page's app.js, ops/verify_login.py's and the walk's, ops/walk.cjs, and the contract
file the tools read, ops/verification/customer-contract.json) is the same one.

The fix pass's line identity (FIX-SPEC section 1) made the build customer-2026-11-21; the second fix pass (FIX-SPEC-2
section 5) made the build of 2026-11-22: an Undo names the decision it undoes and a download names the round shown, so
a page of the build before it would post an Undo the server refuses and a download that names no round. Its copies
landed in two lanes - the server's and the contract file's (G1), the page's and the tools' (G2) - so in a tree holding
only some of them OneValueTests failed, naming the copy that differed, until both were merged. Release 1
(RELEASE-1-SPEC 3.6) made it the build of 2026-11-24, every copy in one commit, so a tab opened before its install was
told to reload instead of meeting the new API. Release 2 (RELEASE-2-SPEC R2-24 and section 7, D-R2-3) makes it
customer-2026-11-26, every copy in one commit: release 1's page would read a page of a list as the whole list, so it is
told to reload on every list call, and release 1's build is named nowhere in this tree but here, where it is refused
(the old value left in one copy fails that test). Release 3 (FEATURES-SPEC section 7 and R3-1, D-X-43) makes it
customer-2026-11-28, every copy in one commit by lane F (the copy list is git grep -l of release 2's value at the branch
point, 22 files: section 7's table missed ARCHITECTURE.md and tests/frontend/session_news_browser.cjs, which join
VERSION_COPIES): a page of release 2 left open across release 3's install is told to reload, and release 2's build, the
build before this one, is now the one named nowhere but here, where it is refused, beside release 1's. Release 4
(lane S0's scaffold, the lead's R4-1 to R4-6) makes it customer-2026-11-30, every copy in one commit, the copy list
git grep -l of release 3's value at S0's base (31e44a32): the 21 files of VERSION_COPIES and this module. A page of
release 3 left open across release 4's install is told to reload, and release 3's build joins the builds named
nowhere but here. The release after release 4 that ships the Excel download (D437, D544; EXCEL-SPEC D-X-20: its contract
lists xlsx among the report formats and its pages offer the approved Excel file) makes it customer-2026-12-03, every copy
in one commit, the copy list git grep -l of release 4's value at its merge with main (ead47e5f): the 21 files of
VERSION_COPIES and this module. A page of release 4 left open across its install is told to reload, a page of it left
open across a switch-back to release 4 is told to reload rather than shown release 4's refusal of an Excel file, and
release 4's build joins the builds named nowhere but here. The bulk upload (REFUTE-9's R9S-2, the lead's D637) makes it
the build of 2026-12-04, every copy in one commit (git grep -l of release 4's value: the 21 files of VERSION_COPIES and this
module): it changes the contract - a batch's file names its batch and practice, GET /api/bulk and POST /api/bulk/dates
answer the page - and its page had named release 4's own build, so after a switch-back a release-4 server took each file
of a batch as a one-file upload, coded at once with no date read (tests/test_bulk_contract.py). The merge of main's
release 4.2 (a9ccfd92, which kept customer-2026-12-03 through releases 4.1 and 4.2) into the bulk upload keeps
the build of 2026-12-04, every copy in the merge commit - the copy list git grep -l of release 4.2's value in the merged
tree: the 22 files of VERSION_COPIES (Dictation Studio's page script among them) and this module - so a page of release
4.2 left open across the bulk upload's install is told to reload, a page of the bulk upload left open across a
switch-back to release 4.2 meets its 409, and release 4.2's build joins the builds named nowhere but here. Repair 17b
of the bulk upload (the lead's D820 Q2 (8): a new act, Bring it back, and a new key of date_read, turns) makes it
customer-2026-12-10, every copy in one change - the copy list git grep -l of the build of 2026-12-04 in the tree: the
22 files of VERSION_COPIES and this module. That build was never installed (the bulk upload's draft PR), so the
build a switch-back returns to stays release 4.2's (RELEASE_1_BUILD, BUILDS_BEFORE's last), and the build of
2026-12-04 joins the builds named nowhere but here (BULK_FIRST_BUILD). Dictation's release of table sections and Auto mode (lane
B; the lead's D795, after B2's refutation: WT-1 and IDEN-B2-1) makes it customer-2026-12-09, every copy in one commit,
the copy list git grep -l of the Excel release's value at lane B's merge of the tables' repairs (f73154ba0): the 22
files of VERSION_COPIES and this module. A page of release 4.2 - the Excel release's build, customer-2026-12-03, the
installed one - left open across its install is told to reload, never drawing an Auto pick without the banner and
the Sign box that name its type, and after a switch-back a page of it meets release 4.2's 409 and reloads into
release 4.2's page; release 4.2's build joins the builds named nowhere but here. The bulk upload's release has a
build of its own (customer-2026-12-04, D790), so each release's pages reload: whichever of the two merges second
resolves to the later build, with the earlier one as RELEASE_1_BUILD (D795). The merge of release 4.3 into
lane B (merge44, the lead's D913) - release 4.3 is the bulk upload with its repair 17b, customer-2026-12-10,
installed 2026-12-12 (the lead's D868) - applies D795 in the one reading that keeps its purpose: the release
that lands second keeps its own build, so every copy still names lane B's customer-2026-12-09, and release 4.3's
build, the installed one, becomes RELEASE_1_BUILD, BUILDS_BEFORE's last - what a page left open across this
install sends, and the build a switch-back returns to. Read by date, the later build would be release 4.3's
own: a Dictation page of release 4.3 left open across this install would be served, drawing an Auto pick with
no banner and a Sign box naming no type (tests/test_dictation_client_build.py), and RELEASE_1_BUILD would name
a build never installed (D-X-43). Every copy in the merge commit - the copy list git grep -l of release 4.3's
value in the merged tree: the 22 files of VERSION_COPIES (each moved by both sides, so each a conflict
resolved to this build), this module and tests/test_bulk_refute17b.py (its NEW_BUILD) - and release 4.3's
build joins release 4.2's and the bulk upload's first among the builds named nowhere but here. Release 4.5's page
warnings (the owner's D956 row 2 and D967) make it customer-2026-12-16, every copy in one commit - the copy list git grep
-l of release 4.4's value in the tree: the 22 files of VERSION_COPIES, this module and tests/test_bulk_refute17b.py (its
NEW_BUILD) - since its page draws the document's page check and each line's page note: a page of release 4.4 (the build
of 2026-12-09, the installed one, now RELEASE_1_BUILD) left open across the install is told to reload, never approving a
code without being shown that its quotes come from a picture of a page; release 4.3's build joins the builds named
nowhere but here. Release 4.7's quote check (the owner's D1071) makes it customer-2026-12-18, every copy in one commit -
the copy list git grep -l of release 4.5's value in the tree: the 22 files of VERSION_COPIES, this module and
tests/test_bulk_refute17b.py (its NEW_BUILD) - since its page reads each quote's second reading of the page image
(page_note.reads) and draws it beside the quote: a page of release 4.5 (the build of 2026-12-16, the installed one, now
RELEASE_1_BUILD) left open across the install is told to reload, never approving a line without being shown what that
reading found; release 4.4's build joins the builds named nowhere but here.
The anesthesia build's S6 (the owner's D960) makes it the build of 2026-12-19, every copy in one commit -
the copy list git grep -l of release 4.6's value in the tree (the build of 2026-12-16, which release 4.6 and the
Ophthalmology (eyes) category kept): the 22 files of VERSION_COPIES, this module and tests/test_bulk_refute17b.py
(its NEW_BUILD) - since its page draws a code line's anesthesia details and every CPT Studio reason on a code line: a
page of release 4.6 (the installed one, now RELEASE_1_BUILD) left open across the install is told to reload, never
approving an anesthesia time line without being shown its minutes; release 4.4's build joins the builds named
nowhere but here. The merge of main's release 4.7 (09dee0ef) into the anesthesia build keeps the build of 2026-12-19
over both, as D795 rules - the release that lands second keeps its own build, and the installed one is the build before
it -, every copy in the merge commit (the 22 files of VERSION_COPIES, this module and tests/test_bulk_refute17b.py, each
moved by both sides, so each a conflict resolved to this build): a page of release 4.7 (the build of 2026-12-18,
installed before the anesthesia build - the lead's D1180 -, now RELEASE_1_BUILD) left open across the install is told to
reload, never approving an anesthesia time line without being shown its minutes, and after a switch-back a page of this
build meets release 4.7's 409 and reloads into its page; release 4.5's build (customer-2026-12-16, which release 4.6
and the Ophthalmology (eyes) category kept) joins the builds named nowhere but here.
Dictation by agents (the owner's D1304) made it the build of 2026-12-24, every copy in one commit - the 22 files of
VERSION_COPIES, this module and tests/test_bulk_refute17b.py (its NEW_BUILD) - since Dictation's page draws the document
the agents wrote and signs that: a page of releases 4.8 to 5.2 (the build of 2026-12-19, then the installed one)
left open across the install was told to reload before any act of it was taken.
Dictation's safety features (ruling DA-10 to DA-15) made it the build of 2026-12-25, every copy in one commit - the 22
files of VERSION_COPIES, this module and tests/test_bulk_refute17b.py (its NEW_BUILD) - since Dictation's page reads why
a check or a correction was not made from the failure the server now keeps with a note in review: a page of release 6.0
(the build of 2026-12-24, then the installed one) left open across the install would have read it as a note that could
not be written again, so it was told to reload; release 4.8's build joined the builds named nowhere but here.
The passkey at signing (V1-D-11) made it the build of 2026-12-26, every copy in one commit - the 22 files of
VERSION_COPIES, this module and tests/test_bulk_refute17b.py (its NEW_BUILD) - since each Sign now says which passkey
approved it, or that none was asked for: a page of release 6.1 (the build of 2026-12-25, then the installed one) left
open across the install says neither, so it is told to reload; release 6.0's build joined the builds named nowhere but
here. An addendum to a signed document (ruling DA-18) and the practice's letterhead made it the build of 2026-12-27, every
copy in one commit - the 22 files of VERSION_COPIES, this module and tests/test_bulk_refute17b.py (its NEW_BUILD) -
since an older page would draw an addendum without the line that names the document it adds to, which is signed with it,
and would have a doctor sign an address, a phone and a fax it does not show: a page of release 6.2 (the build of
2026-12-26, then the installed one) left open across the install is told to reload; release 6.1's build joined the builds
named nowhere but here. An addendum seen where the person who bills looks (ruling DA-18) made it the build of
2026-12-28, every copy in one commit - the 22 files of VERSION_COPIES, this module and tests/test_bulk_refute17b.py (its
NEW_BUILD) - since an older page would approve a code without naming the addenda it was suggested without: a page of
release 6.3 (the build of 2026-12-27, then the installed one) left open across the install is told to reload; release
6.2's build joined the builds named nowhere but here. A note coded again with its addenda (ruling DA-18) made it the
build of 2026-12-29, every copy in one commit - the same 24 files - since an older page would show codes made from a note
and its addendum without a word of the addendum: a page of release 6.4 (the build of 2026-12-28, then the installed one)
left open across the install is told to reload; release 6.3's build joined the builds named nowhere but here. A visit
recorded whole (ruling DA-21) made it the build of 2026-12-30, every copy in one commit - the same 24 files - since an
older page would draw a visit begun in another window as a dictation to be held and spoken into: a page of release 6.5
(the build of 2026-12-29, then the installed one) left open across the install is told to reload; release 6.4's build
joined the builds named nowhere but here. A practice's own time zone (ruling DA-27) makes it customer-2026-12-31, every
copy in one commit - the same 24 files - since an older page would go on telling every time in UTC: a page of the build
of 2026-12-30 (release 6.6's, kept by the releases after it, now RELEASE_1_BUILD) left open across the install is told to
reload; release 6.5's build joins the builds named nowhere but here."""
from __future__ import annotations

import importlib.util
import json
import os
import re
import uuid
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.test import Client, RequestFactory, SimpleTestCase, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import Resolver404, resolve

from studio import client_contract, jobs, models, request_meta
from tests.support import coding as f
from tests.support import rounds as r

ROOT = Path(__file__).resolve().parents[1]
# The build every copy names: a practice's own time zone (ruling DA-27), after a visit recorded whole (the build of
# 2026-12-30, release 6.6's), after a note coded again with its addenda (the build
# of 2026-12-29, release 6.5's), after an addendum seen where the person
# who bills looks (the build of 2026-12-28, release 6.4's), after an addendum's own
# and the letterhead's (the build of 2026-12-27, release 6.3's), after the passkey at signing's (V1-D-11: the build of
# 2026-12-26), after Dictation's safety features' (ruling DA-10 to
# DA-15: the build of 2026-12-25, release 6.1's), after Dictation by agents' (the
# owner's D1304: the build of 2026-12-24, release 6.0's), after the anesthesia build's S6 (the owner's
# D960: the build of 2026-12-19, kept by releases 4.8 to 5.2), kept over release 4.7's quote check (the
# owner's D1071, the build of 2026-12-18) by the merge of main's release 4.7 into the anesthesia build (the lead's D795:
# the release that lands second keeps its own build), after release 4.5's page warnings (the build of 2026-12-16) and
# Dictation's release of table sections and Auto mode (lane B; D795: the build of 2026-12-09, kept by the merge of
# release 4.3 into lane B)
CURRENT_BUILD = 'customer-2026-12-31'  # a practice's own time zone
# the bulk upload's first build (REFUTE-9's R9S-2, the lead's D637), named by every copy until repair 17b moved it (the
# lead's D820 Q2 (8)): never installed, named nowhere but here now
BULK_FIRST_BUILD = 'customer-2026-12-04'
# The build before this one: release 6.6's - a visit recorded whole, kept by the releases after it (before it release
# 6.5's, a note coded again with its addenda; before it release 6.4's, an addendum seen
# where the person who bills looks; before it release 6.3's, an
# addendum to a signed document, and the letterhead; before it release
# 6.2's, the passkey at signing; before it release 6.1's, Dictation's safety features; before it release 6.0's, Dictation
# by agents;
# before it release 4.8's, the anesthesia build's surfaces, kept by releases 4.9 to 5.2; before it
# release 4.7's, the quote check, installed before the anesthesia build: the lead's D1180; before it release 4.5's, installed 2026-12-17 and kept by release 4.6 and eyes, release 4.4's, installed 2026-12-15,
# and release 4.3's, the bulk upload with its repair 17b, installed 2026-12-12: the lead's D868) - the installed build,
# what a page left open across this release's install sends, and the build a switch-back returns to
# (tests/test_bulk_contract.py, tests/test_dictation_client_build.py). The name is release 2's, when the build before was release 1's, and is kept so that
# its importers (tests/test_lists.py, and any lane's test written against release 2's tree) keep working: it names the
# build before this one, whichever release made it, never one not yet installed (D-X-43). This module is the only file
# of the tree that names it (OneValueTests.test_the_build_before_this_one_is_named_nowhere_else): another lane's test or
# tool that must name it (a search refused to an earlier page, a bench of an earlier release) imports RELEASE_1_BUILD
# from here, or reads the measured tree's own client_contract.VERSION.
RELEASE_1_BUILD = 'customer-2026-12-30'  # release 6.6's (a visit recorded whole), kept by the releases after it
RELEASE_65_BUILD = 'customer-2026-12-29'  # release 6.5's (a note coded again with its addenda): named nowhere but here
RELEASE_64_BUILD = 'customer-2026-12-28'  # release 6.4's (an addendum seen where the person who bills looks): named nowhere but here
RELEASE_63_BUILD = 'customer-2026-12-27'  # release 6.3's (an addendum to a signed document, and the letterhead): named nowhere but here
RELEASE_62_BUILD = 'customer-2026-12-26'  # release 6.2's (the passkey at signing): named nowhere but here
RELEASE_61_BUILD = 'customer-2026-12-25'  # release 6.1's (Dictation's safety features): named nowhere but here
RELEASE_60_BUILD = 'customer-2026-12-24'  # release 6.0's (Dictation by agents): named nowhere but here
RELEASE_48_BUILD = 'customer-2026-12-19'  # release 4.8's (the anesthesia build), kept until 5.2: named nowhere but here and in one record
RELEASE_47_BUILD = 'customer-2026-12-18'  # release 4.7's (the quote check): named nowhere but here and in two records
RELEASE_45_BUILD = 'customer-2026-12-16'  # release 4.5's, kept by release 4.6 and eyes: named nowhere but here
RELEASE_44_BUILD = 'customer-2026-12-09'  # release 4.4's, installed 2026-12-15: named nowhere but here
RELEASE_43_BUILD = 'customer-2026-12-10'  # release 4.3's, the build before that: named nowhere but here
# Every build before this one that the tree once named and must name nowhere now: release 1's (RELEASE-1-SPEC 3.6),
# release 2's, release 3's, release 4's, release 4.2's (the Excel release's), release 4.3's, release 4.4's, release
# 4.5's (kept by release 4.6 and eyes), release 4.7's, release 4.8's, release 6.0's, release 6.1's, release 6.2's,
# release 6.3's, release 6.4's, release 6.5's and release 6.6's, the build before this one (the bulk upload's first
# build, never installed, between release 4.2's and release 4.3's: the build a switch-back returns to stays last)
BUILDS_BEFORE = ('customer-2026-11-24', 'customer-2026-11-26', 'customer-2026-11-28', 'customer-2026-11-30',
                 'customer-2026-12-03', BULK_FIRST_BUILD, RELEASE_43_BUILD, RELEASE_44_BUILD, RELEASE_45_BUILD,
                 RELEASE_47_BUILD, RELEASE_48_BUILD, RELEASE_60_BUILD, RELEASE_61_BUILD, RELEASE_62_BUILD,
                 RELEASE_63_BUILD, RELEASE_64_BUILD, RELEASE_65_BUILD, RELEASE_1_BUILD)
# A later page's cursor as a list's `next` gives it (RELEASE-2-SPEC R2-19: the console's format, a UTC time to the
# microsecond and an id, studio.console.CURSOR_RE)
LATER_PAGE_CURSOR = '20261126T101500.123456Z~0b7f3a52-9c1e-4d2a-8f61-2a9e5d0c4b17'
# Generated or installed trees inside cpt-studio/ that are not the tree's own files (cpt-studio/.gitignore and
# deploy/.dockerignore list .runtime too)
NOT_THE_TREES_OWN_FILES = {'.git', '__pycache__', 'node_modules', 'staticfiles', '.venv', 'venv', '.runtime'}
# The sealed acceptance material (docs/gemini-migration/acceptance-a1), which this release's tooling never reads
SEALED_FOLDERS = {'acceptance-a1'}
# Records that name release 1's build because they record it, never a copy of the value: the decisions log, synced from
# the working log, which names release 1's build where it was decided (refutation round 1, compat[1]); as release 1's
# install declaration, outside this tree, is left as written. And main 78d6f6b0's own customer.py and app.js, vendored
# as the lead's D1152 oracles (tests/support/main_78d6f6b0.py, each pinned by its git blob id; re-aimed from main
# 2a9ff087's by the merge of release 4.7, the lead's D1180, and from main 09dee0ef's by main's model words, #1590, the
# lead's D1222): they name release 4.7's build because they are release 4.7's code - the
# model words kept its build. So does main 0ed1c68c's own customer.py, vendored the same way: it names release 4.8's build.
RECORDS = {'docs/gemini-migration/DECISIONS.md', 'tests/fixtures/main-78d6f6b0/customer.py.txt',
           'tests/fixtures/main-78d6f6b0/app.js.txt', 'tests/fixtures/main-0ed1c68c/customer.py.txt'}
# Every file that holds a copy of the value: RELEASE-2-SPEC section 7's table, and the two copies release 2 added
# outside it (ARCHITECTURE.md's client-version paragraph; the session-news browser test's own header), which release 3
# lists (FEATURES-SPEC section 7, D-X-43): with this module, the 22 files git grep -l named at release 3's branch point
VERSION_COPIES = (
    'studio/client_contract.py', 'studio/static/studio/app.js', 'ops/verify_login.py', 'ops/walk.cjs',
    'ops/scan_customer.py', 'ops/verification/customer-contract.json', 'tests/test_frontend.py',
    'tests/test_api_customer.py', 'tests/test_stale_actions.py', 'tests/frontend/app.test.cjs',
    'ops/test_verify_login.py', 'ops/test_walk.cjs', 'ops/verification/test_contract_v2.py', 'API.md',
    'CORE-UX-DESIGN.md', 'ops/INSTALL.md', 'studio/api.py', 'studio/customer.py', 'ops/dev_preview_server.cjs',
    'ARCHITECTURE.md', 'tests/frontend/session_news_browser.cjs',
    # Dictation Studio's page script (DS-29, the build plan's D-DB-9): release 3's value until the integration's bump
    'dictation/static/dictation/dictation.js')
# The customer API's downloads, each a browser navigation that sends no header of the page's and so outside the contract
# (studio.client_contract): a report's download and the in-page view of the original (api_view(contract=False)), and the
# record bundle (studio.bundle_api, release 1's D2). ContractTests proves the server serves each without the header
# (the view's own 404 for an id that is not there, never the 409), so OneValueTests lets the walk fetch these, and only
# these, without CLIENT_HEADERS, as the browser does (the page's own download, which the walk's export clicks, is the
# browser's). One request the walk writes does, by design: fetchView, its in-page read of the original's view
# (/api/encounters/{id}/original?view=1, the view_url the server gives), which documentReading runs in the page with
# the member's session and which ops/test_walk.cjs holds self-contained, so it never names CLIENT_HEADERS.
# WALK_READS_WITHOUT_THE_HEADER lists it, and every other request the walk writes with an /api/ path names the build,
# its bundle request too since lane M's 5c045eb21: OneValueTests holds the walk to both, reading each request it writes
# with fetch() or XMLHttpRequest in the page, a request context's method or .goto (walk_requests). {id} is the path's
# id.
DOWNLOADS = ('/api/reports/{id}/download', '/api/encounters/{id}/original', '/api/encounters/{id}/bundle')
# The walk's reads that go without CLIENT_HEADERS to one of DOWNLOADS, each named in DOWNLOADS' paragraph above
# (lane F's refutation repair round 3: the paragraph had said no call of the walk's went without it, and fetchView
# does). OneValueTests.test_the_walk_goes_without_the_header_only_in_the_reads_downloads_names holds the walk to exactly
# these, both ways.
WALK_READS_WITHOUT_THE_HEADER = ('fetchView',)
# The keywords after which a '/' opens a regular expression, as after a punctuator (walk_code_marks)
JS_KEYWORDS_BEFORE_AN_EXPRESSION = frozenset({'return', 'typeof', 'instanceof', 'in', 'of', 'new', 'delete', 'void',
                                              'throw', 'case', 'do', 'else', 'yield', 'await'})


def without_contract(client):
    client.defaults.pop(client_contract.WSGI_KEY, None)
    return client


def walk_code_marks(source):
    """One mark per character of ``source``, JavaScript read as text and never run: 'c' for code (a template literal's
    ${...} parts included), 's' inside a string, a template literal's own text or a regular expression, ' ' inside a
    comment (a first line's #! included). A '/' opens a regular expression where an expression may begin (after a
    punctuator or one of JS_KEYWORDS_BEFORE_AN_EXPRESSION) and divides after a name, a number, a string or a closing
    bracket. Lane F measured these marks equal to acorn's own tokens, character by character, on ops/walk.cjs, app.js
    and the node tests (refutation repair round 3)."""
    marks = bytearray(b'c' * len(source))
    n = len(source)
    i = source.find('\n') % (n + 1) if source.startswith('#!') else 0
    marks[:i] = b' ' * i
    braces = []  # each ${...} open: the braces opened inside it and not yet closed
    last = '('  # the last token of code: a word, or a punctuator
    while i < n:
        ch = source[i]
        if source.startswith(('//', '/*'), i):
            end = source.find('\n', i) if source[i + 1] == '/' else source.find('*/', i + 2) + 2
            end = n if end < i + 2 else end
            marks[i:end] = b' ' * (end - i)
            i = end
        elif ch in '\'"':
            end = i + 1
            while end < n and source[end] not in (ch, '\n'):
                end += 2 if source[end] == '\\' else 1
            end = min(end + 1, n)
            marks[i:end] = b's' * (end - i)
            i, last = end, '"'
        elif ch == '`' or (ch == '}' and braces and braces[-1] == 0):
            # a template literal's text, from its ` or the } closing a ${...}, to its closing ` or its next ${
            if ch == '}':
                braces.pop()
            end = i + 1
            while end < n and source[end] != '`' and not source.startswith('${', end):
                end += 2 if source[end] == '\\' else 1
            opened = source.startswith('${', end)
            end = min(end + (2 if opened else 1), n)
            marks[i:end] = b's' * (end - i)
            if opened:
                braces.append(0)
            i, last = end, '(' if opened else '"'
        elif ch == '/' and (last in JS_KEYWORDS_BEFORE_AN_EXPRESSION
                            or not (last[-1].isalnum() or last[-1] in '_$)]"')):
            end, in_class = i + 1, False
            while end < n and source[end] != '\n' and (in_class or source[end] != '/'):
                if source[end] in '[]':
                    in_class = source[end] == '['
                end += 2 if source[end] == '\\' else 1
            if end < n and source[end] == '/':  # a regular expression, with its flags
                end += 1
                while end < n and source[end].isalpha():
                    end += 1
                marks[i:end] = b's' * (end - i)
                i, last = end, '"'
            else:  # no closing / on its line: a division after all
                i, last = i + 1, '/'
        elif ch.isalnum() or ch in '_$':
            end = i
            while end < n and (source[end].isalnum() or source[end] in '_$'):
                end += 1
            i, last = end, source[i:end]
        else:
            if braces and ch in '{}':
                braces[-1] += 1 if ch == '{' else -1
            if not ch.isspace():
                last = ch
            i += 1
    return marks.decode('ascii')


def walk_requests(source):
    """Every request ``source`` (ops/walk.cjs) writes: in the page ('page': fetch(), new XMLHttpRequest), through a
    request context ('context': .get, .post, .put, .patch, .delete, .head or .fetch on a receiver ending in `request`,
    on a context the walk makes with .newContext(), given more than one argument, or with an /api/ path written in its
    first, whatever its receiver - a Map's or a Headers' get takes one argument, and no such path), and its navigations
    ('navigation': .goto). Each a dict: 'kind'; 'function', the nearest named function holding it ('' for none);
    'line'; 'header', whether its arguments name CLIENT_HEADERS as code, never in a comment or a string; 'path', its
    first argument's /api/ path, each ${...} read as {id}, without a query ('' for none)."""
    marks = walk_code_marks(source)
    code = ''.join(ch if mark == 'c' or ch == '\n' else ' ' for ch, mark in zip(source, marks))
    text = ''.join(ch if mark != ' ' or ch == '\n' else ' ' for ch, mark in zip(source, marks))

    def closing(at):  # the bracket that closes the one at ``at``, in code
        depth = 0
        for end in range(at, len(code)):
            depth += (code[end] in '([{') - (code[end] in ')]}')
            if depth == 0:
                return end
        raise AssertionError(f'{code[at]} at offset {at} is never closed')

    functions = []
    for match in re.finditer(r'\bfunction\b\s*\*?\s*([A-Za-z_$][\w$]*)\s*\(', code):
        body = code.index('{', closing(match.end() - 1))
        functions.append((match.start(), closing(body), match.group(1)))
    contexts = {'request'} | set(re.findall(
        r'\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:await\s+)?[\w$.]+\.newContext\(', code))
    requests = []
    for match in re.finditer(
            r'(?<![\w$.])(?P<page>(?:(?:window|globalThis|self)\s*\.\s*)?fetch|new\s+XMLHttpRequest)\s*\('
            r'|(?P<receiver>[A-Za-z_$][\w$]*(?:\s*\(\s*\))?(?:\s*\.\s*[A-Za-z_$][\w$]*(?:\s*\(\s*\))?)*)'
            r'\s*\.\s*(?P<method>get|post|put|patch|delete|head|fetch|goto)\s*\(', code):
        opened = match.end() - 1
        shut = closing(opened)
        depth, cuts = 0, [opened]
        for at in range(opened + 1, shut):
            depth += (code[at] in '([{') - (code[at] in ')]}')
            if depth == 0 and code[at] == ',':
                cuts.append(at)
        arguments = [text[a + 1:b].strip() for a, b in zip(cuts, cuts[1:] + [shut]) if text[a + 1:b].strip()]
        path = re.search(r'/api/[^`\'"\s?#]*', re.sub(r'\$\{[^}]*\}', '{id}', arguments[0] if arguments else ''))
        if match.group('page'):
            kind = 'page'
        elif match.group('method') == 'goto':
            kind = 'navigation'
        else:
            names = re.findall(r'[A-Za-z_$][\w$]*', match.group('receiver'))
            if names[-1] != 'request' and names[0] not in contexts and len(arguments) < 2 and not path:
                continue  # a Map's or a Headers' get: one argument, and no /api/ path written in it
            kind = 'context'
        holding = [function for function in functions if function[0] <= match.start() <= function[1]]
        requests.append({'kind': kind, 'function': max(holding)[2] if holding else '',
                         'line': source.count('\n', 0, match.start()) + 1,
                         'header': re.search(r'\bCLIENT_HEADERS\b', code[opened:shut]) is not None,
                         'path': path.group(0) if path else ''})
    return requests


class ContractTests(TestCase):
    def setUp(self):
        self.ws = f.workspace()
        self.reviewer = f.member(self.ws)

    def signed_in(self, **defaults):
        client = Client(**defaults)
        client.force_login(self.reviewer)
        return client

    def test_the_current_page_build_is_served(self):
        self.assertEqual(self.signed_in().get('/api/session').status_code, 200)

    def test_a_call_naming_no_build_or_another_is_told_to_reload(self):
        for client in (without_contract(self.signed_in()),
                       self.signed_in(**{client_contract.WSGI_KEY: 'customer-2026-10-23'}),
                       self.signed_in(**{client_contract.WSGI_KEY: ''})):
            for method, path in (('get', '/api/session'), ('get', '/api/encounters'),
                                 ('post', '/api/encounters')):
                with self.subTest(path=path, header=client.defaults.get(client_contract.WSGI_KEY)):
                    response = getattr(client, method)(path)
                    self.assertEqual(response.status_code, 409)
                    self.assertEqual(response.json(), client_contract.OUTDATED)

    def test_release_1_s_page_is_told_to_reload_on_every_list_call(self):
        # R2-24: release 1's page would read a page of a list as the whole list, so whatever list it asks for - any
        # list, a later page - is answered 409 before the view runs, and reads nothing (the search is lane S's route)
        client = self.signed_in(**{client_contract.WSGI_KEY: RELEASE_1_BUILD})
        for path in ('/api/session', '/api/encounters', '/api/encounters?list=documents', '/api/encounters?list=queue',
                     '/api/encounters?list=recent', f'/api/encounters?list=documents&before={LATER_PAGE_CURSOR}'):
            with self.subTest(path=path):
                response = client.get(path)
                self.assertEqual((response.status_code, response.json()), (409, client_contract.OUTDATED))

    def test_sign_in_is_asked_first(self):
        self.assertEqual(without_contract(Client()).get('/api/session').status_code, 401)

    def test_a_download_is_a_navigation_and_outside_the_contract(self):
        client = without_contract(self.signed_in())
        # the views run (and answer their own 404 for a report or document that is not there), never 409: every download
        # the walk may fetch without the header (DOWNLOADS) is one the server serves without it. Each is first held to a
        # route the server has: a path that names none is answered the router's 404 too, so the status alone would let
        # a mistyped or removed download pass (lane F's refutation repair round 1: proof FX-3 survived once lane M's
        # walk named the build on its bundle request too, 5c045eb21, and no other check read the list's entries)
        self.assertEqual(len(DOWNLOADS), 3)
        for path in DOWNLOADS:
            with self.subTest(path=path):
                url = path.format(id=uuid.uuid4())
                try:
                    resolve(url)
                except Resolver404:
                    self.fail(f'{path} names no route the server has')
                self.assertEqual(client.get(url).status_code, 404)

    def test_the_operator_console_is_outside_the_contract(self):
        # a member who is no operator is answered the operator gate's 404, never the contract's 409
        self.assertEqual(without_contract(self.signed_in()).get('/ops/').status_code, 404)


class ARefusedPageWritesNothingTests(r.CustomerCase, TestCase):
    """Refutation round 1, item B: every customer API call a release-1 page makes (816045c72 app.js, api()) - the
    session, every list, a later page, a document, a paste, an answer, a decision, a stop, a resume, a retry, an export,
    the team and a member's access - is answered 409 client_outdated before its view runs, so it reads and writes
    nothing: no INSERT, UPDATE or DELETE, and the rows that record or change anything stay as they were. Each call that
    would record or change anything is one its view would act on (a document with questions, a coded document to
    decide, one being coded to stop, a stopped one to resume, a failed round to retry, a whole paste, another coded
    document to export, an owner turning a member's access off), so a guard moved after the view shows. The last five
    were added in refutation round 2 (gates[0]). The page's POST /session/activity (views.activity_ping) is not an API
    call: it is outside the contract by design and answers 200.

    Refutation round 2, gates[2]: before each call, the activity stamp of each signed-in page is made one write window
    (SESSION_ACTIVITY_WRITE_SECONDS) old. Signed in moments before, a call counted as the person's activity would have
    nothing to write (note_activity writes at most once a window), so a session write let through for a refused call
    could not show; with the stamp aged it would be an UPDATE the write check sees. A control at the end shows a call
    the contract lets through does write the aged stamp, so the aging cannot quietly stop working."""
    WATCHED = (models.AccessRecord, models.AccessRecordRepeat, models.Encounter, models.SourceRevision,
               models.CodingRound, models.Job, models.RateWindow, models.AuditEvent, models.SecurityEvent,
               models.CodeDecision)
    WRITES = ('INSERT', 'UPDATE', 'DELETE')

    @staticmethod
    def age_activity_stamps(*pages):
        """Each page's activity stamp one write window old: a call counted as activity would write it."""
        one_window_ago = request_meta.epoch_seconds() - settings.SESSION_ACTIVITY_WRITE_SECONDS
        for signed_in in pages:
            stamp = signed_in.session
            stamp[request_meta.SESSION_LAST_ACTIVE] = one_window_ago
            stamp.save()

    def test_every_call_of_a_release_1_page_is_refused_and_writes_nothing(self):
        coded = self.done()
        exported = self.done(title='Synthetic note to export')
        decided = self.done(title='Synthetic note to decide')
        running = self.started(title='Synthetic note being coded')  # after every done(): run_next claims the next job
        stopped = self.started(title='Synthetic note that was stopped')
        self.assertEqual(self.client_for(self.reviewer).post(f'/api/encounters/{stopped.pk}/stop', data='{}',
                                                             content_type='application/json').status_code, 200)
        owner = f.member(self.ws, role=models.Membership.OWNER)
        failed = self.encounter(title='Synthetic note that could not be coded')
        r.write_round(failed, state_=models.CodingRound.FAILED, failure_kind='busy', error=jobs.FAILURE_TEXT['busy'])
        question = self.client_for(self.reviewer).get(f'/api/encounters/{coded.pk}').json()['questions'][0]['id']
        page = self.client_for(self.reviewer, **{client_contract.WSGI_KEY: RELEASE_1_BUILD})
        owners_page = self.client_for(owner, **{client_contract.WSGI_KEY: RELEASE_1_BUILD})
        answer = {'answers': [{'question_id': question, 'text': 'Yes, from the rectum.'}]}
        decision = {'round': 1, 'line': 'L1', 'code': '45385', 'action': 'approve', 'note': '',
                    'acknowledgement': r.ACKNOWLEDGEMENTS['human']}
        calls = {
            'session': lambda: page.get('/api/session'),
            'list': lambda: page.get('/api/encounters'),
            'documents': lambda: page.get('/api/encounters?list=documents'),
            'queue': lambda: page.get('/api/encounters?list=queue'),
            'recent': lambda: page.get('/api/encounters?list=recent'),
            'a later page': lambda: page.get(f'/api/encounters?list=documents&before={LATER_PAGE_CURSOR}'),
            'a document': lambda: page.get(f'/api/encounters/{coded.pk}'),
            'a paste': lambda: page.post('/api/encounters', {'text': f.NOTE, 'synthetic_attestation': 'yes',
                                                             'insurance': 'medicare', 'client_key': str(uuid.uuid4())}),
            'an answer': lambda: page.post(f'/api/encounters/{coded.pk}/answers', data=json.dumps(answer),
                                           content_type='application/json'),
            'a retry': lambda: page.post(f'/api/encounters/{failed.pk}/retry', data='{}',
                                         content_type='application/json'),
            'an export': lambda: page.post(f'/api/encounters/{exported.pk}/reports', data=json.dumps(
                {'kind': 'draft', 'fmt': 'pdf', 'round': 1}), content_type='application/json'),
            'a decision': lambda: page.post(f'/api/encounters/{decided.pk}/decisions', data=json.dumps(decision),
                                            content_type='application/json'),
            'a stop': lambda: page.post(f'/api/encounters/{running.pk}/stop', data='{}',
                                        content_type='application/json'),
            'a resume': lambda: page.post(f'/api/encounters/{stopped.pk}/resume', data='{}',
                                          content_type='application/json'),
            'the team': lambda: owners_page.get('/api/members'),
            "a member's access": lambda: owners_page.post(f'/api/members/{self.viewer.pk}/access',
                                                          data=json.dumps({'active': False}),
                                                          content_type='application/json'),
        }
        for name, call in calls.items():
            with self.subTest(call=name):
                self.age_activity_stamps(page, owners_page)
                before = {model.__name__: model.objects.count() for model in self.WATCHED}
                with CaptureQueriesContext(connection) as ran:
                    response = call()
                self.assertEqual((response.status_code, response.json()), (409, client_contract.OUTDATED))
                self.assertEqual([query['sql'] for query in ran.captured_queries
                                  if query['sql'].lstrip().upper().startswith(self.WRITES)], [])
                self.assertEqual({model.__name__: model.objects.count() for model in self.WATCHED}, before)
        # the control: with the stamp aged the same way, a call the contract lets through writes it
        for label, signed_in in (('reviewer', page), ('owner', owners_page)):
            with self.subTest(control=label):
                self.age_activity_stamps(signed_in)
                with CaptureQueriesContext(connection) as ran:
                    response = signed_in.get('/api/session', **{client_contract.WSGI_KEY: client_contract.VERSION})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(any(query['sql'].lstrip().startswith('UPDATE "django_session"')
                                    for query in ran.captured_queries))


class OneValueTests(SimpleTestCase):
    def test_the_build_is_the_second_fix_pass_build(self):
        self.assertEqual(client_contract.VERSION, CURRENT_BUILD)

    def test_the_test_package_acts_as_the_current_page(self):
        self.assertEqual(Client().defaults[client_contract.WSGI_KEY], client_contract.VERSION)
        self.assertEqual(RequestFactory().defaults[client_contract.WSGI_KEY], client_contract.VERSION)
        self.assertEqual(client_contract.WSGI_KEY, 'HTTP_X_CPT_STUDIO_CLIENT')

    def test_every_copy_is_the_server_s(self):
        app = (ROOT / 'studio' / 'static' / 'studio' / 'app.js').read_text(encoding='utf-8')
        self.assertIn(f"const CLIENT_HEADER = '{client_contract.HEADER}';", app)
        self.assertIn(f"const CLIENT_VERSION = '{client_contract.VERSION}';", app)
        self.assertRegex(app, r"\[CLIENT_HEADER\]: CLIENT_VERSION")  # api() sends it on every call
        spec = importlib.util.spec_from_file_location('cux_contract_verify_login', ROOT / 'ops' / 'verify_login.py')
        login = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(login)
        self.assertEqual((login.CLIENT_HEADER, login.CLIENT_VERSION), (client_contract.HEADER, client_contract.VERSION))
        walk = (ROOT / 'ops' / 'walk.cjs').read_text(encoding='utf-8')
        self.assertIn(f"const CLIENT_HEADERS = {{ '{client_contract.HEADER}': '{client_contract.VERSION}' }};", walk)
        contract = (ROOT / 'ops' / 'verification' / 'customer-contract.json').read_text(encoding='utf-8')
        self.assertIn(client_contract.VERSION, contract)  # the contract the scanner and the walk read names its build
        # every direct customer API call the walk makes names it: its JSON reader (getJson, which every polled read goes
        # through) and each call written with an /api/ path (downloads and the page's own assets excepted: a call to one
        # of DOWNLOADS, its ${...} parts read as {id}, may go without the header, as the browser's navigation does)
        reader = re.search(r'async function getJson\(page, ctx, where\) \{\n[^\n]*request\.get\([^\n]*', walk)
        self.assertIsNotNone(reader)
        self.assertIn('...CLIENT_HEADERS', reader.group(0))
        direct = list(re.finditer(r'request\.(?:get|post)\(`[^`]*(/api/[^`]*)`[^\n]*', walk))
        checked = 0
        for match in direct:
            if re.sub(r'\$\{[^}]*\}', '{id}', match.group(1)) in DOWNLOADS:
                continue
            checked += 1
            with self.subTest(match.group(1)):
                self.assertIn('CLIENT_HEADERS', match.group(0))
        self.assertTrue(checked)  # at least one call of the walk's own was held to the rule

    def test_the_walk_goes_without_the_header_only_in_the_reads_downloads_names(self):
        # Lane F's refutation repair round 3 (F-r2-repairs-2's residue): DOWNLOADS' paragraph said no call of the walk's
        # went without CLIENT_HEADERS, while fetchView, its in-page read of the original's view, does by design, and the
        # check above reads request.get and request.post with a backtick /api/ path only, never fetch(. Here every
        # request the walk writes is read (walk_requests). Each that names no CLIENT_HEADERS and may read the customer
        # API - one in the page, which cannot name it whatever it reads, or one written with an /api/ path - reads one
        # of DOWNLOADS where its path is written; the functions holding them are WALK_READS_WITHOUT_THE_HEADER, no more
        # and no fewer; and DOWNLOADS' paragraph names each. A walk read of one of DOWNLOADS that drops the header, a
        # new read in the page, or a listed read that names the header again fails here until the list and the
        # paragraph say so; a walk read of any other /api/ path that drops the header fails here whatever they say.
        requests = walk_requests((ROOT / 'ops' / 'walk.cjs').read_text(encoding='utf-8'))
        # the scan reads the walk's direct API calls at all: its session and bundle requests name the header
        self.assertTrue([call for call in requests if call['kind'] == 'context' and call['header'] and call['path']])
        without = {}
        for call in requests:
            if call['header'] or not (call['kind'] == 'page' or call['path']):
                continue
            if call['path']:
                with self.subTest(function=call['function'], line=call['line']):
                    self.assertIn(call['path'], DOWNLOADS)
            without.setdefault(call['function'], []).append(call['line'])
        self.assertEqual(sorted(without), sorted(WALK_READS_WITHOUT_THE_HEADER), without)
        lines = Path(__file__).read_text(encoding='utf-8').splitlines()
        end = next(at for at, line in enumerate(lines) if line.startswith('DOWNLOADS = ('))
        start = end
        while lines[start - 1].startswith('#'):
            start -= 1
        paragraph = ' '.join(line.lstrip('#').strip() for line in lines[start:end])
        for name in WALK_READS_WITHOUT_THE_HEADER:
            self.assertRegex(paragraph, rf'(?<![\w$]){re.escape(name)}(?![\w$])')

    def test_the_walk_scan_reads_requests_in_code_never_in_a_comment_or_a_string(self):
        # walk_requests' own control, on a made-up source: a request written in a comment, a string or a regular
        # expression is none, and a header named only there is none; a request inside a template literal's ${...}, and
        # one whose header is on its next line, are read, each in the function holding it; and a one-argument call
        # through a context the scan cannot name (an alias) is read when an /api/ path is written in it, while a Map's
        # one-argument get is none (lane F's refutation repair round 3, its continuation: the alias went unread before)
        source = '\n'.join((
            '#!/usr/bin/env node',
            "const QUOTED = / fetch(x) '/;  // fetch(address) in a comment is no request",
            'function inPage(address) {',
            "  return fetch(address, { credentials: 'same-origin' /* CLIENT_HEADERS */ });",
            '}',
            'async function direct(page, ctx, id) {',
            "  const text = 'page.request.get(`${ctx.base}/api/session`)';",
            '  await page.request.get(`${ctx.base}/api/encounters/${encodeURIComponent(id)}/bundle`, {',
            '    headers: { ...CLIENT_HEADERS } });',
            '  const api = page.request, kept = byId.get(`${id}`);',
            '  await api.get(`${ctx.base}/api/session`);',
            "  return `${await page.request.post(`${ctx.base}/api/encounters?q=1`, { data: 'CLIENT_HEADERS' })}`;",
            '}'))
        self.assertEqual([(call['kind'], call['function'], call['header'], call['path'])
                          for call in walk_requests(source)],
                         [('page', 'inPage', False, ''), ('context', 'direct', True, '/api/encounters/{id}/bundle'),
                          ('context', 'direct', False, '/api/session'),
                          ('context', 'direct', False, '/api/encounters')])

    def test_every_copy_the_release_lists_names_this_build(self):
        # RELEASE-2-SPEC section 7's table, file by file: the server, the page, the tools, the tests and the documents
        # (the image ships no ops/: deploy/.dockerignore)
        shipped_ops = (ROOT / 'ops').is_dir()
        for name in VERSION_COPIES:
            if name.startswith('ops/') and not shipped_ops:
                continue
            with self.subTest(copy=name):
                self.assertIn(client_contract.VERSION, (ROOT / name).read_text(encoding='utf-8'))

    def test_the_build_before_this_one_is_named_nowhere_else(self):
        # one value everywhere (R2-24; release 3, D-X-43): a copy left at an earlier build's value - release 2's, the
        # build before this one, or release 1's - in code, a test or a document fails here; a sentence about an earlier
        # release names its build by date ("the build of 2026-11-26"), as releases 1 and 2 did for their own
        self.assertEqual(BUILDS_BEFORE[-1], RELEASE_1_BUILD)
        self.assertNotIn(CURRENT_BUILD, BUILDS_BEFORE)
        here = Path(__file__).resolve()
        needles = [build.encode('ascii') for build in BUILDS_BEFORE]
        found, seen = [], set()
        for folder, dirs, files in os.walk(ROOT):
            dirs[:] = sorted(name for name in dirs if name not in NOT_THE_TREES_OWN_FILES | SEALED_FOLDERS)
            for name in files:
                path = Path(folder) / name
                relative = path.relative_to(ROOT).as_posix()
                seen.add(relative)
                if relative in RECORDS or path.resolve() == here:
                    continue
                data = path.read_bytes()
                found += [f'{relative}: {needle.decode()}' for needle in needles if needle in data]
        # the walk read the tree (the page and the server among it), so an empty list is the tree's
        self.assertLessEqual({'studio/static/studio/app.js', 'studio/client_contract.py', 'API.md'}, seen)
        self.assertEqual(found, [])
