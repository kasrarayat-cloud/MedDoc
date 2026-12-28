"""Decision (l) of the core repair (2026-11-03): the customer page's client contract.

The customer page names its own build on every customer API call it makes (static/studio/app.js, ``api()``: the header
CLIENT_HEADER with CLIENT_VERSION). A call that names no build, or another one - a browser tab opened on the previous
release and left open across an install - is answered HTTP 409 with OUTDATED, and the page asks the member to reload,
instead of reading answers it was not built for (studio.api.api_view). A download is a browser navigation, which sends
no header of the page's, so the downloads and the in-page view of the original are outside the contract; the platform
operator's console (/ops/) is too. The tools that call the customer API directly (ops/verify_login.py,
ops/scan_customer.py, ops/walk.cjs) send the same header; tests/test_cux_client_contract.py pins every copy of the value to
this one.

No Django import: tests/__init__.py reads it before any app is loaded.
"""
from __future__ import annotations

HEADER = 'X-CPT-Studio-Client'
# The Fable coding build (BUILD-SPEC 6): the encounter payload is the coding round's codes, questions, answers, notes and
# decisions, and the page draws them - a new build. customer-2026-11-21 (the fix pass, FIX-SPEC section 1): every code
# row carries its line, a question the lines it affects, modifiers may be null (not given), and a decision names the
# round and the line it was made on. The build of 2026-11-22 (FIX-SPEC-2 section 5): a decision shown carries its id,
# an undo names the decision it undoes, and an export names the round the page shows. The build of 2026-11-24 (release
# 1, RELEASE-1-SPEC 3.6): the security release's build - sign-out after inactivity, the forced password change, the
# limits' answers, the practice's team - so a tab opened before its install is told to reload. The build of 2026-11-26
# (release 2, RELEASE-2-SPEC R2-24 and section 7, D-R2-3): the speed release's build, whose lists come a page at a time
# and whose search is the server's, so a page of release 1 - which would read a page as the whole list - is told to
# reload instead. The build of 2026-11-28 (release 3, FEATURES-SPEC section 7 and R3-1, D-X-43): the build of
# ICD-10-CM diagnoses and of answers found in the document (its payload, R3-15, is lane U's), so a page of release 2
# left open across release 3's install is told to reload, and after a switch-back a page of release 3 meets release
# 2's 409 and reloads into release 2's page. The build of 2026-11-30 (release 4, lane S0's scaffold; the lead's R4-1 to
# R4-6): the build of the owner's new dashboard and of billing (the session's billing block, the billing view), so a
# page of release 3 left open across release 4's install is told to reload, and after a switch-back a page of release
# 4 meets release 3's 409 and reloads into release 3's page. The build of 2026-12-03 (the release after release 4, D544;
# EXCEL-SPEC D-X-20): the build of the approved report's Excel file (xlsx among the report formats, the export dialog's
# Excel button), so a page of release 4 left open across its install is told to reload, and after a switch-back a page
# of it meets release 4's 409 and reloads into release 4's page, never meeting release 4's refusal of an Excel file;
# releases 4.1 and 4.2 (the specialty check, Dictation Studio) kept it. The build of 2026-12-04 (the bulk upload; REFUTE-9's
# R9S-2, the lead's D637): the build of the bulk upload - a batch's file names its batch and the practice it was started
# in, GET /api/bulk and POST /api/bulk/dates answer the page, a person's date is given on the document's own page - so a
# page of an earlier release left open across its install is told to reload, and after a switch-back a page of the bulk
# upload meets the earlier server's 409 and reloads: a batch's file is never taken there as a one-file upload, coded at
# once with no date read. The merge of main's release 4.2 into the bulk upload keeps this build over both, so a page of
# release 4.2 (the build of 2026-12-03) is told to reload.
# The build of 2026-12-10 (repair 17b of the bulk upload; the lead's D820 Q2 (8)): the bulk upload's page sends a new act -
# Bring it back, {id, bring_back: true, press, seen} - and reads a new key of date_read (turns), so its build moves with
# them: a page of the build of 2026-12-04 (never installed) is told to reload, never answered 400 for an act it lacks.
# The build of 2026-12-09 (Dictation's release of table sections and Auto mode, lane B; the lead's D795
# after B2's refutation, WT-1 and IDEN-B2-1): the build of Auto's note type named before Sign - the review's
# "Written as" and the Sign box - and of the tables' row acts, so a Dictation page of the build of 2026-12-03 left
# open across its install is told to reload and never signs an Auto pick it draws without its type, and after a
# switch-back a page of it meets the earlier release's 409 and reloads into that release's page.
# The merge of release 4.3 - the bulk upload with its repair 17b, the build of 2026-12-10, installed 2026-12-12 (the
# lead's D868) - into lane B (merge44, the lead's D913) keeps this build over both, as D795 rules: the release that
# lands second keeps its own build, and the installed one is the build before it. So a page of release 4.3 left open
# across this release's install is told to reload - its Dictation page never signs an Auto pick it draws without
# its type - and after a switch-back a page of this release meets release 4.3's 409 and reloads into its page.
# The build of 2026-12-16 (release 4.5's page warnings, the owner's D956 row 2 and D967; studio/pagecheck.py): the build
# that draws the document's "Pages to check" panel, each line's page note and the review dialog's (document.page_check,
# page_note), so a page of release 4.4 (the build of 2026-12-09) left open across that install was told to reload and
# never approved a code without being shown that its quotes come from a picture of a page. Releases 4.6 and the
# Ophthalmology (eyes) category kept it.
# The build of 2026-12-18 (release 4.7's quote check, the owner's D1071; studio/quotecheck.py): the build that reads
# each quote's second reading of the page image (page_note.reads) and draws it beside the quote, in the viewer and in
# the Quoted passages panel, so a page of release 4.5 (the build of 2026-12-16, then the installed one) left open across
# that install was told to reload and never approved a line without being shown what that reading found.
# The build of 2026-12-19 (the anesthesia build's S6, the owner's D960; rulings R1 to R3): the build that draws a code
# line's anesthesia details - its minutes in the place of units not given on a time line, the second check's details
# where they differ, CMS's base units on a Medicare claim - and every CPT Studio reason on a code line (S2's R3-CLIN-5).
# The merge of main's release 4.7 into the anesthesia build keeps it over both, as D795 rules: the release that lands
# second keeps its own build, and the installed one is the build before it - release 4.7's, installed before this one
# (the lead's D1180). So a page of release 4.7 left open across this install is told to reload and never approves an
# anesthesia time line without being shown its minutes; after a switch-back a page of this release meets release
# 4.7's 409 and reloads into release 4.7's page.
# The build of 2026-12-24 (release 6.0, Dictation by agents, the owner's D1304; ruling DA-1 to DA-6): Dictation's page draws the document
# the agents wrote, line by line, and signs that; a Dictation page of releases 4.8 to 5.2 (the build of 2026-12-19) left
# open across this install draws the older form, so it is told to reload before any act of it is taken.
# Its second part (the doctor writes a document themself, a signed note's files for every member) is installed with it
# and is of the same build.
# The build of 2026-12-25 (release 6.1, Dictation's safety features; ruling DA-10 to DA-15): Dictation's page says why a
# check or a correction was not made, from the failure the server now keeps with a note in review, and offers no Discard
# while the practice must keep all its records. A page of release 6.0 left open across that install would have read that
# failure as a note that could not be written again, so it was told to reload.
# The build of 2026-12-26 (the passkey at signing; V1-D-11): each Sign says which passkey approved it, or that none was
# asked for. A page of release 6.1 left open across this install says neither, so it is told to reload.
# The build of 2026-12-27 (release 6.3, an addendum to a signed document; ruling DA-18): Dictation's page draws the line
# of an addendum that names the document it adds to, which is part of what is signed, and offers no change of its title
# and header. An older page would show a doctor an addendum without that line, so it is told to reload.
# The same build (the practice's letterhead): Dictation's page draws the address, the phone and the fax that print
# over what a doctor signs. An older page would have them sign a letterhead it does not show, so it is told to reload.
# The build of 2026-12-28 (release 6.4, an addendum seen where the person who bills looks; ruling DA-18): the review
# dialog names the addenda a code was suggested without, and the word after an approval any signed since that dialog was
# opened. A page of release 6.3 left open across that install approved without a word of them, so it was told to reload.
# The build of 2026-12-29 (release 6.5, a note coded again with its addenda; ruling DA-18): the page says which addenda
# the codes it shows were made with, and offers to code the note again with those they were made without. A page of
# release 6.4 left open across that install said nothing of the first, so it was told to reload.
# The build of 2026-12-30 (release 6.6, a visit recorded whole; ruling DA-21): Dictation's page records a visit, lists it
# and shows what was said on it. A page of release 6.5 left open across that install would have drawn a visit begun in
# another window as a dictation, to be held and spoken into, so it was told to reload; the sound it still held of a
# dictation got through all the same (dictation/urls.py: a piece of a recording and Finish are outside this check).
# customer-2026-12-31 (a practice's own time zone; ruling DA-27): the pages tell every time in the zone the session names.
# A page of the build before left open across this install would go on telling each in UTC, beside papers that tell it in
# the practice's zone, so it is told to reload.
VERSION = 'customer-2026-12-31'
WSGI_KEY = 'HTTP_' + HEADER.upper().replace('-', '_')
OUTDATED = {'error': 'CPT Studio was updated. Reload this page to continue.', 'error_code': 'client_outdated'}


def current(request) -> bool:
    """Whether ``request`` names this release's customer page build."""
    return request.headers.get(HEADER) == VERSION
