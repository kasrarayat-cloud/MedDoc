#!/usr/bin/env node
'use strict';
/*
 * The browser walk of the Fable coding build (DECISIONS D351-D353; the build specification, sections 6, 7 and 11): a
 * running CPT Studio (the deployed site or a local one) driven through the CUSTOMER page with synthetic documents. It
 * replaces the earlier browser verifier, which was bound to the earlier customer contract.
 *
 *   node ops/walk.cjs --base-url https://cpt.quillmd.com --credentials agent.json \
 *     --docs DIR_OR_FILE --out EVIDENCE_DIR [--deadline-seconds 1800] [--allow-live-provider] \
 *     [--service-date YYYY-MM-DD] [--insurance medicare|medicaid|commercial|unknown] [--workspace NAME] \
 *     [--admin-url https://admin.quillmd.com] [--release <40-hex revision>]
 *
 * Release 1 (RELEASE-1-SPEC A11; TEC-1 (c), TEC-4 (4), TEC-16 (5)): no automated account holds operator power, and an
 * operator signs in with a security key on admin.quillmd.com only, so the walk signs in NO operator. Its positive
 * control of the operator gate needs no operator power (a broken instrument and a closed door read the same, so the
 * control comes first, and the walk refuses to upload unless it passes): an anonymous GET of the admin host's /ops/
 * answers 302 to /login/?next=%2Fops%2F (the route exists and the gate tells signed-out from signed-in); an anonymous
 * GET of the customer host's /ops/ answers 404; and the walk's own member, signing in at the admin host's door with its
 * own username and password, is refused - the refusal sentence, and no session - since that door admits operators
 * alone. That refusal is recorded as one failed sign-in of the member's username, which release 1's sign-in slow-down
 * counts (B1: a delay after five failures of one username in 15 minutes), so walks repeated inside 15 minutes add up.
 * The customer session's 404 on every console path (GET, and POST with a valid CSRF token) is the per-document
 * probe below. The walk no longer proves an operator can read a document page (owner decision D10: the Django suite
 * covers it, and the owner checks it by hand after enrolment). --admin-url names the admin host's origin (default: the
 * base URL's host with its leading 'cpt.' read as 'admin.'; a base URL of another host - a loopback one - needs it). The
 * cookie names are the __Host- ones on https (B6). The public /health/ is held to the release digest it answers through
 * nginx in place of the release (B7: 16 hex characters and no release; a loopback base URL straight to the web's port
 * answers the release); --release names the revision the digest (or the release) must then be.
 *
 * --workspace names the workspace the account must be signed in to (its name as the session serves it, for example
 * Neurosurgery): with several specialty workspaces (owner direction 2026-11-22, D390) a credentials file for the wrong
 * one would otherwise walk the wrong specialty without a word, so a session in another workspace stops the walk.
 *
 * --credentials names a private JSON file (no group or other access, checked on the descriptor that is read) holding a
 * flat {"username", "password"}: the customer account (an agent reviewer of a synthetic workspace). It is read by
 * path; no password is ever printed or written, also
 * where a server would echo it back. --docs names one synthetic document or a directory of them (.txt, .pdf, .docx, in
 * name order). Each upload carries a service date (--service-date, else the "Date of service:" or "Date of procedure:"
 * line of a .txt document's own text; a document with neither is refused before anything is uploaded) and an insurance
 * (--insurance, commercial when not given). The customer session serves no provider mode, so every upload may make paid
 * requests: the walk refuses to upload without --allow-live-provider.
 *
 * Per document, through the page: New document -> the file, the service date, the insurance and the synthetic
 * attestation -> Start; then GET /api/encounters/<id> is polled until progress.phase is done, failed or stopped (each
 * wait bounded by --deadline-seconds; since release 1 polls are not activity (B5), so each poll answers the page's idle
 * dialog with #idleStay when it shows, as a member who is there would, and the evidence counts it as idle_stays). On
 * done: the JSON against ops/verification/customer-contract.json, the contract
 * of section 6 that ops/scan_customer.py and the Django suite read too (every key it lists and no other, each value of
 * its type, at every depth - every customer JSON the page or the walk read on the session, list and encounter routes,
 * at every phase), and beside it the code statuses, each code's allowed actions by its status and decision, and the
 * context as uploaded; the page against the DOM contract of section 7 (the progress panel and its steps, the questions
 * panel, the code rows - by line, two lines of one code being two rows - with their number, units (a number shown as
 * that number, 0 included, units not given shown as "not given"), modifiers (each served one, and no other), status
 * badge, reason, second check, quotes and exactly the allowed buttons, the quotes panel, the notes panel, the document
 * viewer - its view address - and its "Download original" link, the export button); every quote chosen through the quotes
 * panel and judged by the walk's own search, apart from the page script (DECISIONS D368): the PDF read by the walk itself
 * in Node with the pinned library the page uses (its own upload's bytes, else the view address fetched in the page), the
 * matching rule run on that reading (CORE-UX-DESIGN.md section 8), and the viewer held to it - its page count, each drawn
 * page's text layer span for span, its overprint flags both ways, its occurrences exactly (count, place and case), each
 * marked span where its words are drawn, a "not found" only where the walk finds none either, nothing marked on another
 * page or inside a character, every page it must show drawn as the member sees it (a screenshot against its canvas, ink
 * where the page has text, ink under the marks), and the last quote marked judged again after Zoom in and Fit width -
 * counted; the first
 * question, when there is one, answered through the panel and the new round waited for and checked again; one READY
 * line approved through #reviewDialog as the page draws it (the acknowledgement checkbox #reviewAckBox inside its label
 * #reviewAcknowledgement, which carries the session's acknowledgement; an agent-executed synthetic review), the page's
 * request naming the round shown, the line and its code, the line - that line only - decided, and the History naming the
 * line with its code ("L2 45380"); the draft and the approved PDF reports
 * downloaded through the export dialog as real browser downloads and read with the walk's PDF reading, the page's request naming the round shown ({kind, fmt,
 * round}), each fetched again from its download_url and compared byte for byte - and once a run, for a run of at most
 * four documents (the member's limit of ten reports in ten minutes), the approved report's Excel file the same way, read
 * by xlsxProblems (owner direction D437); that approval then undone through the
 * row's Undo, the page's request naming the round shown, the line, its code and the id of the decision it undoes (the
 * one the page showed), and the line - that line only - open again; a 390x844 viewport with no horizontal scroll; every
 * /ops/ path 404 to the customer (GET, and POST with
 * a valid CSRF token for an encounter id that does not exist, so a broken gate changes nothing) and never 200 to nobody
 * signed in (the positive control, release 1's, is the run check above: no operator session). Every
 * customer API JSON body and header the page or the walk received (the downloads' answers aside) and every DOM text
 * node and wording attribute are scanned with ops/verification/customer-denylist.json (vendor and model names, tokens,
 * credits, sha256, request ids, /ops/ links ...); a string that is the document's own text or one of its quotes is not
 * scanned. The downloads are the PDF reports and the Excel file, whose wording and answer headers ops/scan_customer.py
 * reads (scan_pdf: read joined over line breaks, only the printed quotations of the document set aside; scan_xlsx, cell by
 * cell; scan_headers); the walk records scan.files as skipped, never as passed, naming the files it saved, or saying none
 * was downloaded.
 *
 * Release 3 (FEATURES-SPEC R3-15 to R3-18; D-X-72 to D-X-76) reads each document's diagnoses, pointers, found answers,
 * date of service and answer step, approves and undoes one diagnosis, and reads record.json through the bundle route
 * (GET /api/encounters/<id>/bundle, a member.bundle_download read) on the paid test instance and the preview only -
 * never on live, the deployed site through nginx or live's web ports 9150 and 9151, where that step is a skip
 * (decisions-3 M-Q2; liveSite). The walk tells live by the address it is given: a tunnel that maps another loopback
 * port to live's is not seen. The export mode (--practice-export, no browser) scans with the customer denylist each
 * walked document's record.json and documents.csv, codes.csv, decisions.csv and answers.csv; manifest.json and
 * SHA256SUMS (every file's sha256, by design: release 1, D2) and audit.csv (ids and counts) stay outside I7's scan, as
 * the lead accepted (decisions-3 M-Q4; EXPORT_SCANNED_TABLES).
 *
 * Nothing is retried. A failure is recorded and the walk goes on with the next document. A file named STOP in the
 * evidence directory stops the walk before the next upload. Everything is written to EVIDENCE_DIR/evidence.json (schema
 * cpt-studio-walk-evidence@2 - release 1 dropped the operator's credentials and added the operator gate's control and
 * /health/): per document its result (pass or fail), the reasons of every failed check, and every check. Exit 0 when every document and run check passed, 1 when anything failed, 2 on a usage error before any upload.
 */
const childProcess = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const zlib = require('node:zlib');

const { readAmaLine } = require('./ama_line.cjs');

// Release 3.1 (R4-7; its refutation, regress-2): the AMA's line the deployed site must print - in the page's footer
// (ama.page), on every page of both PDF reports right after the running block (ama.export.<kind>), as record.json's
// "notice" and NOTICE.txt in a bundle (ama.bundle) and in the practice export (ama.practice, and each document's
// folder) - read from this checkout's studio/ama.py by the reader the dev preview shares (ops/ama_line.cjs), never
// copied here, when a check first needs it. A site still on release 3 fails each of them.
let amaLineRead = null;
function amaLine() {
  if (amaLineRead === null) amaLineRead = readAmaLine();
  return amaLineRead;
}

// The Playwright the walk drives: CPT_VERIFY_PLAYWRIGHT, else this host's (release 2, R2-1: the earlier default, a
// worktree's runtime folder, no longer existed, so every browser test was skipped where it should have run).
const PLAYWRIGHT = process.env.CPT_VERIFY_PLAYWRIGHT || '/opt/meddoc-pro/node_modules/playwright';
const EVIDENCE_SCHEMA = 'cpt-studio-walk-evidence@2';
// studio/client_contract.py VERSION, with app.js and ops/verify_login.py (tests/test_cux_client_contract.py pins them).
const CLIENT_HEADERS = { 'X-CPT-Studio-Client': 'customer-2026-12-30' };
const VIEWPORTS = { desktop: { width: 1440, height: 1000 }, mobile: { width: 390, height: 844 } };
const UI_TIMEOUT_MS = 30000;
// round 2 of lane RL (RL-r2-0-2): how long a step waits for the price line, or a Billing view with no document to name,
// to be seen before it reads what is there
const VIEW_SEEN_MS = 5000;
const POLL_MS = 3000;
// How long viewFor gives a page already on a document to draw the round served before it reloads it (two of the walk's
// polls: a page that polls on its own draws a new round within one of its own).
const ROUND_DRAWN_MS = 2 * POLL_MS;
const MAX_POLL_ERRORS = 3;
const DEFAULT_DEADLINE_SECONDS = 1800;
const MIN_DEADLINE_SECONDS = 60;
const SETTLED_PHASES = new Set(['done', 'failed', 'stopped']);
const STEPS = ['reading', 'checking', 'finished'];
const INSURANCE = ['medicare', 'medicaid', 'commercial', 'unknown'];
const DOCUMENT_TYPES = { '.txt': 'text/plain', '.pdf': 'application/pdf',
  '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' };
const DECISION_WORDS = { approve: 'Approved', reject: 'Rejected' };
const QUESTIONS_HEADING = 'Questions for you';
const WALK_ANSWER = 'Not documented in this synthetic note.';
const WALK_NOTE = 'agent-executed synthetic review (walk)';
const DATE_LINE = /\bdate of (?:service|procedure)\s*:\s*(\d{4}-\d{2}-\d{2})\b/i;
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;
// cptstudio/settings.py CSRF_COOKIE_NAME: the __Host- name under HTTPS (release 1, B6), the plain one on a loopback http
// server (cookieNames); the page sends it as X-CSRFToken. The session cookie likewise.
const CSRF_COOKIE = 'cptstudio_csrf';
const SESSION_COOKIE = 'cptstudio_session';
const HOST_PREFIX = '__Host-';
// cptstudio/settings.py HEALTH_DIGEST_PREFIX (release 1, B7): /health/ through nginx answers the first 16 hex characters
// of sha256(HEALTH_DIGEST_PREFIX + the release) in place of the release.
const HEALTH_DIGEST_PREFIX = 'cpt-studio-release:';
// The admin door's refusal (studio/views.py's wrong-password sentence, which both doors share): a member is refused
// there with it, and no session (release 1, A11's control).
const REFUSED_SENTENCE = /the username or password is not correct/i;
// The operator gate's positive control (A11): studio.hosts.signed_out_to_sign_in's answer to a GET of the admin host's
// /ops/ by nobody signed in; and the CSRF token of the admin door's form, which the member's refused sign-in posts.
const OPS_SIGN_IN = '/login/?next=%2Fops%2F';
const CSRF_FIELD = /name="csrfmiddlewaretoken" value="([^"]+)"/;
// /health/'s release digest (B7) and a revision --release may name
const HEALTH_DIGEST = /^[0-9a-f]{16}$/;
const REVISION = /^[0-9a-f]{40}$/;
// ops/verify_login.py MAX_CREDENTIALS_BYTES: a larger credentials file is refused.
const MAX_CREDENTIALS_BYTES = 64 * 1024;
// The Playwright debug logs that carry a call's parameters or the browser protocol, so a typed password.
const PASSWORD_LOGS = ['pw:api', 'pw:channel', 'pw:protocol', 'pw:server:channel'];
const WITHHELD = '[password withheld]';
// Response headers that carry no customer-facing wording (security policy, cookies, caching, dates).
const UNSCANNED_HEADERS = new Set(['set-cookie', 'date', 'etag', 'last-modified', 'content-length', 'content-security-policy',
  'content-security-policy-report-only', 'strict-transport-security', 'permissions-policy', 'report-to', 'nel', 'expires',
  'cache-control', 'vary', 'connection', 'keep-alive', 'transfer-encoding', 'content-encoding', 'accept-ranges', 'age',
  'content-disposition', 'x-frame-options', 'referrer-policy', 'cross-origin-opener-policy', 'x-content-type-options']);
// The console's controls (studio.console, owner direction 2026-11-22, D395) are probed too: 404 to the customer as well.
// Release 4 (lane S0's contract, section R): the console's billing pages, its export and the spending export, and the
// five billing acts on an account, among them - and the member's own practice's account page by its real id (probeOps).
const OPS_GET_PATHS = id => ['/ops/', '/ops/encounters/', `/ops/encounters/${id}`, '/ops/people', '/ops/workspaces',
  `/ops/workspaces/${id}`, '/ops/spending', '/ops/activity', '/ops/activity/sign-ins',
  '/ops/billing', '/ops/billing/export.csv', `/ops/billing/${id}`, '/ops/spending/export.csv'];
const OPS_POST_PATHS = id => [`/ops/encounters/${id}/retry`, `/ops/encounters/${id}/reconcile`, `/ops/holds/${id}/release`,
  '/ops/people/add', `/ops/people/${id}/role`, `/ops/people/${id}/password`, `/ops/people/${id}/access`, '/ops/workspaces/new',
  ...['bonus', 'refund', 'method', 'payment', 'credit-limit'].map(act => `/ops/billing/${id}/${act}`)];
const DENYLIST_FILE = path.join(__dirname, 'verification', 'customer-denylist.json');
// The customer contract (BUILD-SPEC section 6): read by ops/scan_customer.py, the Django suite and this walk, so a key
// the server adds, drops or retypes fails all three until the file is consciously changed.
const CONTRACT_FILE = path.join(__dirname, 'verification', 'customer-contract.json');
const MAX_SHAPE_PROBLEMS = 60;  // ops/scan_customer.py shape_problems' bound
// The review dialog as the page draws it (studio/templates/studio/index.html): the acknowledgement is a checkbox inside
// a label that carries the session's acknowledgement; saving is offered once it is ticked (static/studio/app.js).
const REVIEW_DIALOG = { dialog: '#reviewDialog', label: '#reviewAcknowledgement', box: '#reviewAckBox',
  note: '#reviewNote', save: '#saveReview' };
const USAGE = 'usage: walk.cjs --base-url URL --credentials FILE --docs DIR_OR_FILE --out DIR '
  + '[--deadline-seconds N] [--allow-live-provider] [--service-date YYYY-MM-DD] '
  + '[--insurance medicare|medicaid|commercial|unknown] [--workspace NAME] [--admin-url URL] '
  + '[--hold-answers | --encounter UUID --answers FILE] [--change-found] [--readings DIR]\n'
  + '       walk.cjs --practice-export DIR --evidence WALK_EVIDENCE.json --out DIR [--docs DIR_OR_FILE] '
  + '[--scan-evidence SCAN_EVIDENCE.json]';
// Release 3 (FEATURES-SPEC R3-15 to R3-18; rulings D-X-72 to D-X-76): the page's diagnoses, its answers found in the
// document, the date of service and the answer step, by the selectors and words the page draws (studio/static/studio/
// app.js) and the contract serves (customer-contract.json), and the walk's own files.
const ANSWERING_STEP = 'Looking for answers in the document';  // the contract's vocabulary.answering_step
const ANSWERING_STEPS = [['reading', 'done'], ['checking', 'done'], ['answering', 'active'], ['finished', 'waiting']];
const DIAGNOSES_SECTION = '#diagnosesSection';
const DIAGNOSIS_LINE = /^[DE][1-9][0-9]*$/;
const DIAGNOSIS_LETTERS = 'ABCDEFGHIJKL';  // A to L by list order; the 13th and later have none (R3-15)
const DECIDABLE_CODE_CHARS = 8;  // the longest code a decision holds: a longer one is shown, never decided (D-F-51)
const FOUND_STATES = ['found', 'conflicting', 'not_found'];
const ANSWER_KINDS = ['practice', 'found', 'chosen'];
const FOUND_LABEL = 'Found in the document';
const READ_AS = 'The coding review read this as:';
const NOT_FOUND_TEXT = 'Not found in the document.';
const NOT_DOCUMENTED = 'Not documented';
const CHOSEN_LABEL = 'Chosen between passages that say different things';
const CORRECT_DATE = 'Correct the date of service';
const CORRECTED_BY = 'Date of service corrected by';
const WITHDRAWN_SENTENCE = /^Withdrawn by CPT Studio on .+\. Answer this question yourself\.$/;
const UUID_TEXT = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
// The answers file (--answers): ops/eval/answers_file.py writes it from the key, the reader's mapping and the export.
const ANSWERS_SCHEMA = 'cpt-studio-walk-answers@1';
const MAX_ANSWER_CHARS = 2000;
// The words the walk's change of a found answer sends (A5): synthetic, the walk's own, never a key's answer.
const WALK_CHANGE = 'Changed by the walk: a synthetic answer in the reviewer\'s own words.';
// record.json and the practice export (studio/record_bundle.py FORMAT, PRACTICE_FORMAT), and the export mode's evidence.
const BUNDLE_FORMAT = 'cpt-studio-record-bundle@1';
const PRACTICE_FORMAT = 'cpt-studio-practice-export@1';
const EXPORT_EVIDENCE_SCHEMA = 'cpt-studio-walk-export-evidence@1';
const SCAN_EVIDENCE_SCHEMA = 'cpt-studio-customer-scan@1';  // ops/scan_customer.py's evidence
// The activity's fixed sentences the walk's acts must add (studio/customer.py, R3-17), each after the member's label.
const ACTIVITY_CHANGED = 'changed an answer found in the document.';
const ACTIVITY_DATE = 'corrected the date of service.';
// What I7 reads of a document's checks (8.2 I7: diagnoses in the page, the approved report, the PDF and record.json;
// the practice export is the export mode's): a check whose id starts with one of these.
const I7_PAGE = ['json.contract', 'json.diagnoses', 'json.pointers', 'json.found', 'json.answers', 'dom.diagnoses',
  'dom.pointers', 'dom.found', 'dom.answers', 'dom.codes.rows', 'scan.json', 'scan.dom', 'contract.reads'];
const I7_REPORTS = ['export.approved.diagnoses', 'export.draft.diagnoses'];
const I7_RECORD = ['bundle.', 'scan.bundle'];
// What of a practice export is scanned with the customer denylist (I7): each document's record.json and the practice's
// tables of documents, codes, decisions and answers - its wording. Not scanned: manifest.json and SHA256SUMS, which
// carry every file's sha256 by design (release 1, D2: the practice checks its copy with them), the audit trail
// (audit.csv: ids and counts, read whole by the lead), and the originals, converted documents and reports (the document
// is the customer's own; a report's wording is ops/scan_customer.py's). This is I7's scan as the lead accepted it
// (decisions-3 M-Q4, 2026-11-28).
const EXPORT_SCANNED_TABLES = ['documents.csv', 'codes.csv', 'decisions.csv', 'answers.csv'];
// Live's own web ports (ops/eval/export_round.py and judge.py LIVE_WEB_PORTS, the same two): the release's port and its
// switch-back pair. With the deployed site's hosts they are live, where the walk downloads no bundle (liveSite;
// decisions-3 M-Q2).
const LIVE_WEB_PORTS = [9150, 9151];
// Release 4 (the lead's R4-2 and R4-3; lane S0's contract, J1 to J3): GET /api/billing's answer while billing is off,
// the activity CSV's header row and its name; how long the walk waits for a document's billing row once its round has
// settled - the charge is written after the round's commit (state.refresh's on_commit) and the maintenance sweep, every
// 60 s, is its safety net; and the page's menu views, each measured at 390x844 (the phone drawer).
const BILLING_OFF = { error: 'Not found.' };
const BILLING_CSV_HEADER = ['When', 'What', 'Document', 'Amount', 'On the monthly bill', 'Balance after'];
const BILLING_CSV_NAME = /^attachment; filename="?cpt-studio-billing-\d{4}-\d{2}-\d{2}\.csv"?$/;
// J3's amount cell (round 2 of lane RL, RL-r2-0-3): a sign, whole dollars and two decimals ('-8.00', '0.00', '2000.00') -
// never cents, a dollar sign, a separator or a neutralising apostrophe (lane BS's plain_amount writes it so)
const BILLING_CSV_AMOUNT = /^-?[0-9]+\.[0-9]{2}$/;
// A cell J3 neutralises (a leading apostrophe) starts so: = + - @, a tab or a carriage return, or white space and one of
// the first four (lane BS's neutral)
const BILLING_CSV_FORMULA_LEAD = /^(?:[=+\-@\t\r]|[ \t\r\n]+[=+\-@])/;
const CHARGE_WAIT_MS = 90000;
const MENU_VIEWS = ['#workspace', '#documents', '#queue', '#billing'];

class UsageError extends Error {}

// --- small pure helpers ------------------------------------------------------------------------------------------------

function camel(name) {
  return name.replace(/-([a-z])/g, (_, c) => c.toUpperCase());
}

function sha256(data) {
  return crypto.createHash('sha256').update(data).digest('hex');
}

function collapse(text) {
  return String(text ?? '').replace(/\s+/g, ' ').trim();
}

function isoNow() {
  return new Date().toISOString();
}

function isObject(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function pathnameOf(url) {
  try {
    return new URL(url).pathname;
  } catch {
    return '';
  }
}

// A name made safe for one folder or file of the run's evidence. It never holds a '/', so only '.' and '..' - the two
// names a path joins to the folder itself or the one above it - could leave --out, and they become 'document': a
// --docs file named '...pdf' (title '..') put its downloads in --out's parent and made that parent private (the Excel
// lane's refutation round 2, page-3).
function safeName(name) {
  return String(name).replace(/[^A-Za-z0-9._-]+/g, '_').slice(0, 80).replace(/^\.\.?$/, '') || 'document';
}

function isLoopback(host) {
  return host === 'localhost' || host === '[::1]' || host === '::1' || /^127\.\d+\.\d+\.\d+$/.test(host);
}

// Whether ``base`` is live's (decisions-3 M-Q2: the walk downloads no bundle on live; the test instance and the preview
// do). Live is the deployed site: reached through nginx - any host off the loopback (https://cpt.quillmd.com), or the
// loopback at its default port, where the host's nginx listens - or straight at one of live's web ports. Not live: a
// server reached straight on the loopback at a port of its own - the paid test instance (127.0.0.1:9940-9949,
// acceptance-r3.json's port_range) and the preview (its test ports). A base URL that cannot be read is taken for live.
function liveSite(base) {
  let url;
  try {
    url = new URL(base);
  } catch {
    return true;
  }
  return !isLoopback(url.hostname) || url.port === '' || LIVE_WEB_PORTS.includes(Number(url.port));
}

// The origin --<name> gives: http(s), no user name or password, and plain http only on the loopback - a password is
// typed into the page and posted to the admin door, never over plain http off the loopback (ops/verify_login.py's rule).
function checkedOrigin(value, name) {
  let url;
  try {
    url = new URL(value);
  } catch {
    throw new UsageError(`--${name} is not a URL: ${value}`);
  }
  if (!['https:', 'http:'].includes(url.protocol)) throw new UsageError(`--${name} must be http(s)`);
  if (url.username || url.password) throw new UsageError(`--${name} must not carry a user name or password`);
  if (url.protocol === 'http:' && !isLoopback(url.hostname)) {
    throw new UsageError(`--${name} may be plain http only on the loopback: the password would cross a network in clear`);
  }
  return url.origin;
}

// The CSRF cookie's name as the server serving now set it (``jar``: the context's cookies for that origin): the __Host-
// one when it is there, else the plain one when that is (an earlier revision after a switch-back), else the name a
// release-1 server at ``origin`` sets.
function servedCsrfName(jar, origin) {
  const names = new Set((jar || []).map(cookie => cookie.name));
  return [`${HOST_PREFIX}${CSRF_COOKIE}`, CSRF_COOKIE].find(name => names.has(name)) || cookieNames(origin).csrf;
}

// The admin host's origin for a base URL whose host starts with 'cpt.' (https://cpt.quillmd.com ->
// https://admin.quillmd.com), else null.
function adminOriginOf(base) {
  const url = new URL(base);
  if (!url.hostname.startsWith('cpt.') || url.hostname.length <= 'cpt.'.length) return null;
  url.hostname = `admin.${url.hostname.slice('cpt.'.length)}`;
  return url.origin;
}

// The session and CSRF cookie names the server at ``origin`` sets (cptstudio/settings.py): the __Host- names under
// HTTPS (release 1, B6), the plain ones on a loopback http server.
function cookieNames(origin) {
  const prefix = new URL(origin).protocol === 'https:' ? HOST_PREFIX : '';
  return { session: `${prefix}${SESSION_COOKIE}`, csrf: `${prefix}${CSRF_COOKIE}` };
}

function validDate(value) {
  if (!ISO_DATE.test(value)) return false;
  const moment = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(moment.getTime()) && moment.toISOString().slice(0, 10) === value;
}

function check(id, ok, reason, data) {
  return { id, status: ok ? 'pass' : 'fail', reason, ...(data === undefined ? {} : { data }) };
}

function skip(id, reason) {
  return { id, status: 'skip', reason };
}

function warn(id, reason, data) {
  return { id, status: 'warn', reason, ...(data === undefined ? {} : { data }) };
}

function parseArgs(argv) {
  const flags = new Set(['allow-live-provider', 'hold-answers', 'change-found']);
  const values = new Set(['base-url', 'credentials', 'docs', 'out', 'deadline-seconds', 'service-date', 'insurance',
    'workspace', 'admin-url', 'release', 'answers', 'encounter', 'practice-export', 'evidence', 'scan-evidence', 'readings']);
  const opts = { deadlineSeconds: DEFAULT_DEADLINE_SECONDS, allowLiveProvider: false, serviceDate: null,
    insurance: 'commercial', workspace: null, adminUrl: null, release: null, holdAnswers: false, changeFound: false,
    answers: null, encounter: null, practiceExport: null, evidence: null, scanEvidence: null, readings: null, mode: 'upload' };
  for (let i = 0; i < argv.length; i += 1) {
    if (!argv[i].startsWith('--')) throw new UsageError(`unexpected argument ${argv[i]}`);
    const [name, inline] = argv[i].slice(2).split(/=(.*)/s);
    if (flags.has(name)) {
      if (inline !== undefined) throw new UsageError(`--${name} takes no value`);
      opts[camel(name)] = true;
    } else if (values.has(name)) {
      const value = inline ?? argv[++i];
      if (value === undefined || value === '') throw new UsageError(`--${name} needs a value`);
      opts[camel(name)] = value;
    } else {
      throw new UsageError(`unknown option --${name}`);
    }
  }
  if (opts.practiceExport !== null) return practiceExportArgs(opts);
  for (const name of ['baseUrl', 'credentials', 'docs', 'out']) {
    if (!opts[name]) throw new UsageError(`missing --${name.replace(/[A-Z]/g, c => `-${c.toLowerCase()}`)}`);
  }
  // release 3 (D-X-76): the answers-file mode sends an answers file on an encounter already coded; --hold-answers
  // uploads and sends no answer (the lead reads round 1 before the doctor's answers go); --change-found changes one
  // found answer (A5, a DEV document of the format pair: it starts a paid round)
  if ((opts.answers === null) !== (opts.encounter === null)) {
    throw new UsageError('--answers and --encounter go together: the answers file is sent on the encounter it names');
  }
  if (opts.encounter !== null && !UUID_TEXT.test(opts.encounter)) throw new UsageError('--encounter must be an encounter id (a UUID)');
  if (opts.answers !== null && opts.holdAnswers) {
    throw new UsageError('--hold-answers sends no answer and --answers sends the file\'s: give one or the other');
  }
  for (const [name, given] of [['evidence', opts.evidence], ['scan-evidence', opts.scanEvidence]]) {
    if (given !== null) throw new UsageError(`--${name} is read with --practice-export only`);
  }
  opts.mode = opts.encounter === null ? 'upload' : 'answers-file';
  opts.baseUrl = checkedOrigin(opts.baseUrl, 'base-url');
  // the operator gate's control signs the member in at the admin door (A11): its origin is given, or read from the base
  opts.adminUrl = opts.adminUrl === null ? adminOriginOf(opts.baseUrl) : checkedOrigin(opts.adminUrl, 'admin-url');
  if (opts.adminUrl === null) {
    throw new UsageError('--admin-url is needed: the operator gate\'s control reads the admin host, and --base-url\'s host '
      + 'does not start with "cpt."');
  }
  if (new URL(opts.adminUrl).host === new URL(opts.baseUrl).host) {
    throw new UsageError('--admin-url must name the admin host, not --base-url\'s');
  }
  if (opts.release !== null && !REVISION.test(opts.release)) {
    throw new UsageError('--release must be a revision written as 40 lowercase hex characters');
  }
  opts.deadlineSeconds = Number(opts.deadlineSeconds);
  if (!Number.isInteger(opts.deadlineSeconds) || opts.deadlineSeconds < MIN_DEADLINE_SECONDS) {
    throw new UsageError(`--deadline-seconds must be an integer of at least ${MIN_DEADLINE_SECONDS}`);
  }
  if (opts.serviceDate !== null && !validDate(opts.serviceDate)) {
    throw new UsageError('--service-date must be a calendar date written YYYY-MM-DD');
  }
  if (!INSURANCE.includes(opts.insurance)) throw new UsageError(`--insurance must be one of ${INSURANCE.join(', ')}`);
  return opts;
}

// The export mode (--practice-export DIR --evidence FILE --out DIR, I7): the practice export export_workspace wrote on the
// test instance, read where it was written - no browser, no sign-in, so nothing that signs in or uploads is taken.
// --docs (optional) names the walked documents again, so their own text is set aside from the scan as the walk set it
// aside; --scan-evidence names ops/scan_customer.py's evidence for the same encounters (the PDF reports' wording).
function practiceExportArgs(opts) {
  const signs = [['base-url', opts.baseUrl], ['credentials', opts.credentials], ['answers', opts.answers],
    ['encounter', opts.encounter], ['admin-url', opts.adminUrl], ['release', opts.release], ['workspace', opts.workspace],
    ['readings', opts.readings]];
  for (const [name, given] of signs) {
    if (given !== undefined && given !== null) {
      throw new UsageError(`--${name} is not read with --practice-export: the export is read where it was written`);
    }
  }
  if (!opts.evidence) throw new UsageError('missing --evidence (the walk evidence of the documents the export holds)');
  if (!opts.out) throw new UsageError('missing --out');
  return { ...opts, mode: 'practice-export' };
}

// The service date a synthetic document states on its own "Date of service:" or "Date of procedure:" line, or null.
function serviceDateOf(text) {
  const match = DATE_LINE.exec(String(text ?? ''));
  return match && validDate(match[1]) ? match[1] : null;
}

// The documents --docs names, read whole: one file, or every .txt/.pdf/.docx regular file of a directory in name order.
function documentsOf(docsPath, opts) {
  let info;
  try {
    info = fs.statSync(docsPath);
  } catch (error) {
    throw new UsageError(`cannot read --docs ${docsPath}: ${String(error.message).split(',')[0]}`);
  }
  const files = info.isDirectory()
    ? fs.readdirSync(docsPath).sort().map(name => path.join(docsPath, name))
      .filter(file => fs.statSync(file).isFile() && DOCUMENT_TYPES[path.extname(file).toLowerCase()])
    : [docsPath];
  if (!files.length) throw new UsageError(`--docs ${docsPath} holds no .txt, .pdf or .docx document`);
  return files.map(file => {
    const ext = path.extname(file).toLowerCase();
    if (!DOCUMENT_TYPES[ext]) throw new UsageError(`${file} is not a .txt, .pdf or .docx document`);
    const data = fs.readFileSync(file);
    const text = ext === '.txt' ? data.toString('utf8') : '';
    const serviceDate = opts.serviceDate || serviceDateOf(text);
    if (!serviceDate) {
      throw new UsageError(`${file} states no "Date of service:" line the walk can read: give --service-date`);
    }
    return { file, name: path.basename(file), title: path.basename(file, ext), ext, mediaType: DOCUMENT_TYPES[ext], data,
      sha256: sha256(data), size: data.length, text, serviceDate, insurance: opts.insurance };
  });
}

// --- credentials ------------------------------------------------------------------------------------------------------

// ops/verify_login.py _read_private: the content and mode of a private regular file, checked on the descriptor that is
// read; a file a group or other user may read or write is refused before a byte of it is read. Its content is never quoted.
function readPrivate(file, what) {
  let fd;
  try {
    fd = fs.openSync(file, 'r');
  } catch (error) {
    throw new UsageError(`cannot open the ${what} ${file}: ${String(error.message).split(',')[0]}`);
  }
  try {
    const info = fs.fstatSync(fd);
    if (!info.isFile()) throw new UsageError(`the ${what} ${file} is not a regular file`);
    const mode = info.mode & 0o7777;
    if (mode & 0o077) {
      throw new UsageError(`the ${what} ${file} has mode ${mode.toString(8).padStart(4, '0')}: a group or other user may read `
        + 'or write it; make it private (chmod 600) and keep it so');
    }
    const chunks = [];
    let total = 0;
    for (;;) {
      const chunk = Buffer.alloc(65536);
      const read = fs.readSync(fd, chunk, 0, chunk.length, null);
      if (!read) break;
      total += read;
      if (total > MAX_CREDENTIALS_BYTES) throw new UsageError(`the ${what} ${file} is over ${MAX_CREDENTIALS_BYTES} bytes`);
      chunks.push(chunk.subarray(0, read));
    }
    return { content: Buffer.concat(chunks), mode };
  } finally {
    fs.closeSync(fd);
  }
}

// A private JSON file with a flat, non-empty "username" and "password".
function loadCredentials(file, what) {
  const { content, mode } = readPrivate(file, what);
  let data;
  try {
    data = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(content));
  } catch {
    throw new UsageError(`the ${what} ${file} is not a JSON object`);
  }
  if (!isObject(data) || typeof data.username !== 'string' || !data.username.trim() || typeof data.password !== 'string'
      || !data.password) {
    throw new UsageError(`the ${what} ${file} must hold a non-empty top-level "username" and "password"`);
  }
  return { username: data.username, password: data.password, mode: mode.toString(8).padStart(4, '0') };
}

// Whether DEBUG could turn on a Playwright log that carries the password (PASSWORD_LOGS); a name is read both as a glob
// and as a regular expression, an unreadable one counts, and a '-' exclusion is never relied on.
function debugMayLog(value) {
  const escape = text => text.replace(/[.+?^${}()|[\]\\]/g, '\\$&');
  return String(value ?? '').split(/[\s,]+/).filter(name => name && !name.startsWith('-')).some(name => {
    const glob = new RegExp(`^${escape(name).replace(/\*/g, '.*')}$`);
    let regex;
    try {
      regex = new RegExp(`^${name.replace(/\*/g, '.*?')}$`);
    } catch {
      return true;
    }
    return PASSWORD_LOGS.some(log => glob.test(log) || regex.test(log));
  });
}

// Every form in which a password could reach an output - as typed, percent- and form-encoded, HTML-escaped, inside a
// JSON string - longest first (ops/verify_login.py Secret).
function secretForms(password) {
  const text = String(password);
  const html = quote => {
    const escaped = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    return quote ? escaped.replace(/"/g, '&quot;').replace(/'/g, '&#x27;') : escaped;
  };
  const json = JSON.stringify(text).slice(1, -1);
  const forms = new Set([text, html(true), html(false), json,
    json.replace(/[\u007f-￿]/g, c => `\\u${c.charCodeAt(0).toString(16).padStart(4, '0')}`)]);
  try {
    const percent = encodeURIComponent(text);
    const strict = percent.replace(/[!'()*]/g, c => `%${c.charCodeAt(0).toString(16).toUpperCase()}`);
    for (const form of [percent, strict, strict.replace(/%20/g, '+')]) forms.add(form);
  } catch {
    // a lone surrogate has no percent-encoded form, and a UTF-8 credentials file cannot hold one
  }
  return [...forms].filter(Boolean).sort((a, b) => b.length - a.length);
}

// ``value`` (text, or a JSON value: keys and strings) with every form of a password replaced.
function scrubSecret(value, forms) {
  if (typeof value === 'string') return forms.reduce((text, form) => text.split(form).join(WITHHELD), value);
  if (Array.isArray(value)) return value.map(item => scrubSecret(item, forms));
  if (isObject(value)) {
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [scrubSecret(key, forms), scrubSecret(item, forms)]));
  }
  return value;
}

// --- the negative scan (ops/verification/customer-denylist.json) ------------------------------------------------------

// The denylist compiled as its readers compile it: each pattern matched ASCII-only, case-insensitively unless it says
// "case_sensitive": true (JavaScript 'gi' or 'g', without 'u'), after every 'allowed' string is removed and then, on
// the surfaces each names only, every allowed phrase (release 4, the lead's R4-3 and S0-7: 'Using credit:' and 'credit
// limit' on the page, the JSON and the files; ops/scan_customer.py ALLOWED_PHRASES reads the same list).
function compileDenylist(list) {
  if (!isObject(list) || !Array.isArray(list.patterns)) throw new UsageError('the denylist has no patterns');
  return {
    schema: list.schema,
    patterns: list.patterns.map(p => ({ id: p.id, severity: p.severity, surfaces: new Set(p.surfaces),
      regex: new RegExp(p.source, p.case_sensitive === true ? 'g' : 'gi') })),
    allowed: [...new Set(list.allowed || [])].filter(Boolean).sort((a, b) => b.length - a.length),
    allowedPhrases: (Array.isArray(list.allowed_phrases) ? list.allowed_phrases : []).map(p => ({ id: p.id,
      surfaces: new Set(p.surfaces), regex: new RegExp(p.source, 'gi') })),
    forbiddenKeys: new Set(list.forbidden_keys || []),
  };
}

let DENYLIST_CACHE = null;
function denylist() {
  if (!DENYLIST_CACHE) DENYLIST_CACHE = compileDenylist(JSON.parse(fs.readFileSync(DENYLIST_FILE, 'utf8')));
  return DENYLIST_CACHE;
}

// --- the contract (ops/verification/customer-contract.json) -------------------------------------------------------------

let CONTRACT_CACHE = null;
function contract() {
  if (!CONTRACT_CACHE) CONTRACT_CACHE = JSON.parse(fs.readFileSync(CONTRACT_FILE, 'utf8'));
  return CONTRACT_CACHE;
}

// json.dumps's rendering of a value (ASCII only, ', ' and ': ' between items), so a sentence reads as
// ops/scan_customer.py writes it.
function pyJson(value) {
  if (value === null || value === undefined) return 'null';
  if (typeof value === 'boolean') return value ? 'true' : 'false';
  if (typeof value === 'number') return String(value).replace(/e([+-])(\d)$/, 'e$10$2');
  if (typeof value === 'string') {
    return JSON.stringify(value).replace(/[\u007f-\uffff]/g, c => `\\u${c.charCodeAt(0).toString(16).padStart(4, '0')}`);
  }
  if (Array.isArray(value)) return `[${value.map(pyJson).join(', ')}]`;
  return `{${Object.entries(value).map(([key, item]) => `${pyJson(key)}: ${pyJson(item)}`).join(', ')}}`;
}

function kindOf(value) {
  if (value === null) return 'null';
  if (typeof value === 'boolean') return 'boolean';
  if (Array.isArray(value)) return 'a list';
  if (typeof value === 'object') return 'an object';
  return typeof value === 'number' ? 'number' : typeof value;
}

function scalarOk(base, value, spec) {
  switch (base) {
    case 'string': return typeof value === 'string';
    case 'integer': return Number.isInteger(value);  // JavaScript's JSON reads 1.0 as 1: the one reading Python's differs on
    case 'number': return typeof value === 'number';
    case 'boolean': return typeof value === 'boolean';
    case 'any': return true;
    case 'date': return typeof value === 'string' && new RegExp(spec.date_pattern).test(value);
    case 'iso': return typeof value === 'string' && new RegExp(spec.iso_pattern).test(value);
    default: return undefined;
  }
}

// ops/scan_customer.py shape_problems, read the same way and worded the same (ops/test_walk_contract.py holds the two
// readers to each other): the differences between a value and a contract node, each '<where>: <what>', at most 60 -
// a key the node does not list, a key it lists that is missing, a value of another type or outside its words. A key
// the node's "optional" names (the model-words repair, the lead's D1212 (b): a diagnosis's decidable) may be left out,
// and is held to its node when present.
function shapeProblems(value, node, where = '$', out = [], spec = contract()) {
  if (out.length >= MAX_SHAPE_PROBLEMS) return out;
  const types = spec.types;
  if (typeof node === 'string') {
    const nullable = node.endsWith('?');
    const base = nullable ? node.slice(0, -1) : node;
    const ok = scalarOk(base, value, spec);
    if (ok === undefined) out.push(`${where}: the contract names an unknown type ${base}`);
    else if (!(value === null && (nullable || base === 'any')) && !ok) out.push(`${where}: ${kindOf(value)} where the contract has ${node}`);
    return out;
  }
  if (!isObject(node)) {
    out.push(`${where}: the contract node is not understood`);
    return out;
  }
  if ('ref' in node) {
    if (value === null && node.nullable) return out;
    if (!Object.prototype.hasOwnProperty.call(types, node.ref)) {
      out.push(`${where}: the contract names an unknown type ${node.ref}`);
      return out;
    }
    return shapeProblems(value, types[node.ref], where, out, spec);
  }
  if (value === null && node.nullable) return out;
  if ('enum' in node) {
    if (typeof value === 'boolean' || !node.enum.includes(value)) {
      out.push(`${where}: ${pyJson(value)} is not one of ${node.enum.map(String).join('|')}`);
    }
    return out;
  }
  if ('items' in node) {
    if (!Array.isArray(value)) out.push(`${where}: ${kindOf(value)} where the contract has a list`);
    else value.forEach((item, index) => shapeProblems(item, node.items, `${where}[${index}]`, out, spec));
    return out;
  }
  if ('map' in node) {
    if (!isObject(value)) out.push(`${where}: ${kindOf(value)} where the contract has an object`);
    else for (const [key, item] of Object.entries(value)) shapeProblems(item, node.map, `${where}.${key}`, out, spec);
    return out;
  }
  if (isObject(node.keys)) {
    if (!isObject(value)) {
      out.push(`${where}: ${kindOf(value)} where the contract has an object`);
      return out;
    }
    for (const [key, child] of Object.entries(node.keys)) {
      if (!Object.prototype.hasOwnProperty.call(value, key)) out.push(`${where}.${key}: missing (the contract lists it)`);
      else shapeProblems(value[key], child, `${where}.${key}`, out, spec);
    }
    const optional = isObject(node.optional) ? node.optional : {};
    for (const key of Object.keys(value)) {
      if (Object.prototype.hasOwnProperty.call(node.keys, key)) continue;
      if (Object.prototype.hasOwnProperty.call(optional, key)) shapeProblems(value[key], optional[key], `${where}.${key}`, out, spec);
      else out.push(`${where}.${key}: not in the customer contract`);
    }
    return out;
  }
  out.push(`${where}: the contract node is not understood`);
  return out;
}

// The contract a customer JSON read is held to, by its route: GET /api/session, GET /api/encounters (a page of a list,
// release 2), POST /api/encounters/search (a page of a search: the list's shape, R2-20 and R2-24) and
// GET /api/encounters/<id> (an answer of the page or of the walk), or null for any other.
function contractFor(where) {
  if (/^POST \/api\/encounters\/search(?=[ ?#]|$)/.test(String(where))) return 'list';
  const match = /^GET (\/api\/[^ ?#]*)/.exec(String(where));
  if (!match) return null;
  if (match[1] === '/api/session') return 'session';
  if (match[1] === '/api/encounters') return 'list';
  if (match[1] === '/api/billing') return 'billing';  // release 4 (J2)
  return /^\/api\/encounters\/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(match[1]) ? 'encounter' : null;
}

function describeProblems(problems, limit = 10) {
  return `${problems.slice(0, limit).join('; ')}${problems.length > limit ? `; and ${problems.length - limit} more` : ''}`;
}

// documentText: the document's own text (a .txt upload); quotes: the document passages the encounter quotes (its codes'
// quotes, which the coding service cites from the document, never writes); allowed: more strings removed before the
// scan (the site's own host). A string that is a part of either is the document's, not the product's wording.
function scanContext({ documentText = '', quotes = [], allowed = [] } = {}, list = denylist()) {
  return { documentText: collapse(documentText), quotes: new Set(quotes.map(collapse).filter(Boolean)),
    allowed: [...new Set([...list.allowed, ...allowed].filter(Boolean))].sort((a, b) => b.length - a.length), list };
}

function addQuotes(ctx, enc) {
  const add = quotes => {
    for (const quote of Array.isArray(quotes) ? quotes : []) {
      if (typeof quote?.text === 'string' && collapse(quote.text)) ctx.quotes.add(collapse(quote.text));
    }
  };
  for (const code of Array.isArray(enc?.codes) ? enc.codes : []) add(code?.quotes);
  // release 3 (R3-15): a diagnosis's quotes, a found answer's passages and options and an earlier answer's passages are
  // the document's own words too; a reading is the coding review's, and is scanned
  for (const item of Array.isArray(enc?.diagnoses) ? enc.diagnoses : []) add(item?.quotes);
  for (const question of Array.isArray(enc?.questions) ? enc.questions : []) {
    add(question?.found?.quotes);
    add(question?.found?.options);
  }
  for (const item of Array.isArray(enc?.answers) ? enc.answers : []) add(item?.quotes);
}

function excerpt(text, at, length) {
  const from = Math.max(0, at - 24);
  return `${from > 0 ? '…' : ''}${text.slice(from, at + length + 24).replace(/\s+/g, ' ')}${at + length + 24 < text.length ? '…' : ''}`;
}

// What of ``text`` is the product's own wording: '' when the whole of it is the document's (a part of its text or of a
// quote), else the text with every quote set aside.
function ownWording(text, ctx) {
  const folded = collapse(text);
  if (!folded) return '';
  if (ctx.documentText && ctx.documentText.includes(folded)) return '';
  const quotes = [...ctx.quotes].sort((a, b) => b.length - a.length);
  if (quotes.some(quote => quote.includes(folded))) return '';
  let rest = folded;
  for (const quote of quotes) rest = rest.split(quote).join(' ');
  return rest;
}

// A JSON value that is never a passage of the document: a code line's modifier is part of the code line the coding
// review returned, so it is scanned whole even when a quote holds the same words (SEC-S4: a modifier "Claude" beside a
// cited "Dr. Claude Example ..." was set aside as a part of the quote); release 3, as ops/scan_customer.py reads them
// since lane U's 0c0e52243 (contract-6): a found answer's reading (the coding review's sentence, D-F-33), a pointer's
// line and code, a diagnosis's code and a question's codes. The same paths as scan_customer.py's NEVER_QUOTED, pinned
// by test_walk.cjs.
const NEVER_QUOTED = /\.modifiers\[\d+\]$|\.reading$|\.(?:diagnoses|second_check_diagnoses)\[\d+\]\.(?:line|code)$|\.questions\[\d+\]\.codes\[\d+\]$/;

// The hits of one string on one surface: {id, severity, surface, where, match}; a string that is not ``quotable``
// (NEVER_QUOTED) is scanned whole, nothing of it set aside as the document's.
function scanText(text, ctx, surface, where = '', hits = [], quotable = true) {
  const raw = typeof text === 'string' ? text : String(text ?? '');
  let cleaned = quotable ? ownWording(raw, ctx) : collapse(raw);
  if (!cleaned.trim()) return hits;
  for (const allowed of ctx.allowed) cleaned = cleaned.split(allowed).join(' ');
  for (const phrase of ctx.list.allowedPhrases || []) {
    if (phrase.surfaces.has(surface)) cleaned = cleaned.replace(phrase.regex, ' ');
  }
  for (const pattern of ctx.list.patterns) {
    if (!pattern.surfaces.has(surface)) continue;
    for (const match of cleaned.matchAll(pattern.regex)) {
      hits.push({ id: pattern.id, severity: pattern.severity, surface, where, match: excerpt(cleaned, match.index, match[0].length) });
    }
  }
  return hits;
}

// A JSON value: every string value and every key (a forbidden key is a hit by itself); a value at a NEVER_QUOTED path is
// scanned whole.
function scanJson(value, ctx, where = '$', hits = []) {
  if (typeof value === 'string') return scanText(value, ctx, 'json', where, hits, !NEVER_QUOTED.test(where));
  if (Array.isArray(value)) {
    value.forEach((item, index) => scanJson(item, ctx, `${where}[${index}]`, hits));
  } else if (isObject(value)) {
    for (const [key, item] of Object.entries(value)) {
      if (ctx.list.forbiddenKeys.has(key)) hits.push({ id: 'forbidden_key', severity: 'hard', surface: 'json', where: `${where}.${key}`, match: key });
      scanText(key, ctx, 'json', `${where}.${key} (key)`, hits);
      scanJson(item, ctx, `${where}.${key}`, hits);
    }
  }
  return hits;
}

// A downloaded file, line by line: a line that is the document's own text, or a quote, after its bullet and quotation
// marks is set aside (an export quotes the document).
function scanFile(text, ctx, name, hits = []) {
  String(text).split(/\r?\n/).forEach((line, index) => {
    const bare = line.replace(/^[\s>*•·-]+/, '').replace(/^["“']+|["”']+$/g, '');
    if (!ownWording(bare, ctx)) return;
    scanText(line, ctx, 'file', `${name} line ${index + 1}`, hits);
  });
  return hits;
}

// An /api/ answer's ETag, when it has one (release 2, R2-15 and R2-24): a quoted UUID, W/ allowed - never a hash
// (API.md); anything else is a hard header hit, as ops/scan_customer.py etag_hits reads it. A static answer's own
// validators are WhiteNoise's and are not read (UNSCANNED_HEADERS keeps skipping them for wording).
const API_ETAG = /^(?:W\/)?"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"$/;

function etagHits(headers, where, hits = []) {
  if (!/^[A-Z]+ \/api\//.test(String(where))) return hits;
  for (const [name, value] of Object.entries(headers || {})) {
    if (name.toLowerCase() === 'etag' && !API_ETAG.test(String(value).trim())) {
      hits.push({ id: 'etag_shape', severity: 'hard', surface: 'header', where: `${where} header ${name}`, match: String(value).slice(0, 120) });
    }
  }
  return hits;
}

function scanHeaders(headers, ctx, where, hits = []) {
  for (const [name, value] of Object.entries(headers || {})) {
    if (UNSCANNED_HEADERS.has(name.toLowerCase())) continue;
    scanText(String(value), ctx, 'header', `${where} header ${name}`, hits);
  }
  return hits;
}

function describeHits(hits) {
  const shown = hits.slice(0, 6).map(hit => `${hit.id} at ${hit.where}: ${JSON.stringify(hit.match)}`);
  return `${shown.join('; ')}${hits.length > shown.length ? `; and ${hits.length - shown.length} more` : ''}`;
}

// One surface's hits as checks: a hard hit fails it; a soft hit (wording a clinician may use) is a warning. A hit the
// polls met again (the same pattern on the same words) is counted once, at the first place it was met.
function checkScan(id, hits, what) {
  const seen = new Set();
  const distinct = hits.filter(hit => {
    const key = `${hit.id}\u0000${hit.match}`;
    return !seen.has(key) && seen.add(key);
  });
  const hard = distinct.filter(hit => hit.severity === 'hard');
  const soft = distinct.filter(hit => hit.severity !== 'hard');
  const out = [check(id, hard.length === 0, hard.length ? `${hard.length} hit(s) in ${what}: ${describeHits(hard)}`
    : `${what}: no vendor or model name, usage, id, hash or operator wording`, hard.length ? { hits: hard.slice(0, 40) } : undefined)];
  if (soft.length) out.push(warn(`${id}.wording`, `${soft.length} soft hit(s) in ${what}: ${describeHits(soft)}`, { hits: soft.slice(0, 40) }));
  return out;
}

// --- the JSON contract (section 6) and the page against it (section 7) ------------------------------------------------

// The actions a code offers by the contract: a current decision -> revoke; ready and needs_review -> approve, reject;
// needs_answer and not_supported -> none.
function expectedActions(code) {
  if (isObject(code?.decision)) return ['revoke'];
  return ['ready', 'needs_review'].includes(code?.status) ? ['approve', 'reject'] : [];
}

function sorted(list) {
  return [...(Array.isArray(list) ? list : [])].map(String).sort();
}

function sameList(a, b) {
  return JSON.stringify(sorted(a)) === JSON.stringify(sorted(b));
}

function jsonChecks(enc, doc) {
  const out = [];
  const spec = contract();
  const problems = shapeProblems(enc, spec.encounter);
  out.push(check('json.contract', problems.length === 0, problems.length
    ? `${problems.length} difference(s) from customer-contract.json: ${describeProblems(problems)}`
    : 'every key customer-contract.json lists, of its type, and no other, at every depth'));
  const missing = Object.keys(spec.encounter.keys).filter(key => !Object.prototype.hasOwnProperty.call(enc || {}, key));
  out.push(check('json.keys', missing.length === 0, missing.length ? `the encounter lacks ${missing.join(', ')}`
    : 'every key of the encounter contract is served'));
  const codes = Array.isArray(enc?.codes) ? enc.codes : [];
  const shapes = codes.flatMap(code => Object.keys(spec.types.code.keys)
    .filter(key => !Object.prototype.hasOwnProperty.call(code || {}, key)).map(key => `${code?.code}: no ${key}`));
  out.push(check('json.codes.keys', shapes.length === 0, shapes.length ? shapes.slice(0, 8).join('; ') : `${codes.length} code(s), each in its shape`));
  const known = spec.types.code.keys.status.enum;
  const statuses = codes.filter(code => !known.includes(code?.status)).map(code => `${code?.code}: ${code?.status}`);
  out.push(check('json.codes.status', statuses.length === 0, statuses.length ? `unknown statuses: ${statuses.join(', ')}`
    : `every status is one of ${known.join(', ')}`));
  const actions = codes.filter(code => !sameList(code?.allowed_actions, expectedActions(code)))
    .map(code => `${code?.code} (${code?.status}${isObject(code?.decision) ? `, ${code.decision.action}` : ''}) offers [${sorted(code?.allowed_actions)}], not [${expectedActions(code)}]`);
  out.push(check('json.codes.actions', actions.length === 0, actions.length ? actions.join('; ')
    : 'every code offers exactly the actions its status and decision allow'));
  const context = enc?.context || {};
  out.push(check('json.context', context.service_date === doc.serviceDate && context.insurance === doc.insurance,
    `the encounter's context is ${JSON.stringify(context)}; uploaded ${doc.serviceDate}, ${doc.insurance}`));
  out.push(check('json.progress.phase', spec.encounter.keys.progress.keys.phase.enum.includes(enc?.progress?.phase),
    `progress.phase is ${JSON.stringify(enc?.progress?.phase)}`));
  out.push(...release3JsonChecks(enc));
  return out;
}

// --- release 3 in the JSON (R3-15; D-X-74): diagnoses, pointers, found answers, earlier answers ----------------------

function diagnosesOf(enc) {
  return (Array.isArray(enc?.diagnoses) ? enc.diagnoses : []).filter(isObject);
}

// A question's answer found in the document, as served, or null.
function foundOf(question) {
  return isObject(question?.found) ? question.found : null;
}

// Whether the page offers a conflict's passages as options: at least two, each with the text a choice of it sends.
function offersOptions(found) {
  const options = Array.isArray(found?.options) ? found.options : [];
  return found?.state === 'conflicting' && options.length >= 2;
}

// The fixed rendering of a passage chosen in a conflict (studio/customer.py chosen_text, R3-14): its text, then its
// page when it has one.
function choiceOf(quote) {
  const page = Number.isInteger(quote?.page) && quote.page > 0 ? ` (page ${quote.page})` : '';
  return `The document says: «${String(quote?.text ?? '')}»${page}`;
}

// The actions a diagnosis offers: a code line's, except that a code longer than a decision holds offers none (D-F-51) -
// its STORED code: the server's decidable where the vendor-name filter rewrote the code shown (the model-words repair,
// the lead's D1212 (b); D1171's decide-F2, fixed as the walk is touched), else the code shown, the one stored.
function expectedDiagnosisActions(item) {
  if (isObject(item?.decision)) return ['revoke'];
  if (!(item?.decidable ?? (String(item?.code ?? '').length <= DECIDABLE_CODE_CHARS)) || !DIAGNOSIS_LINE.test(String(item?.line ?? ''))) return [];
  return expectedActions(item);
}

// What is wrong with one list of a code row's pointers ({letter, line, code}): a pointer naming a listed diagnosis
// carries that diagnosis's letter and code; one naming none, letter and code null (R3-15).
function pointerProblems(pointers, byLine, name) {
  const problems = [];
  (Array.isArray(pointers) ? pointers : []).forEach((pointer, index) => {
    const listed = byLine.get(pointer?.line);
    const want = listed ? [listed.letter ?? null, listed.code] : [null, null];
    if ((pointer?.letter ?? null) !== want[0] || (pointer?.code ?? null) !== want[1]) {
      problems.push(`${name} pointer ${index + 1} (${pointer?.line}) reads ${JSON.stringify([pointer?.letter ?? null, pointer?.code ?? null])}, not ${JSON.stringify(want)}`);
    }
  });
  return problems;
}

function release3JsonChecks(enc) {
  const out = [];
  const diagnoses = diagnosesOf(enc);
  const dx = [];
  const lines = new Set();
  // decisions-3 (U-Q1 revised; decisions-4 U-Q2): a done round's diagnoses are shown AND decided by the round's own
  // ICD-10 mode, so each offers the walk's reviewer exactly what its status and decision allow, whatever the live
  // setting says now - can_correct_date false (the setting off) excuses no missing action (decisions-2's read-only rule
  // is withdrawn), so a document coded with ICD-10 on can always be finished
  diagnoses.forEach((item, index) => {
    const name = `${item.line} ${item.code}`;
    if (!DIAGNOSIS_LINE.test(String(item.line ?? ''))) dx.push(`${name}: not a D or E line`);
    if (lines.has(item.line)) dx.push(`${name}: its line is served twice`);
    lines.add(item.line);
    const letter = index < DIAGNOSIS_LETTERS.length ? DIAGNOSIS_LETTERS[index] : null;
    if ((item.letter ?? null) !== letter) dx.push(`${name}: letter ${JSON.stringify(item.letter ?? null)}, not ${JSON.stringify(letter)}`);
    if (!sameList(item.allowed_actions, expectedDiagnosisActions(item))) {
      dx.push(`${name} offers [${sorted(item.allowed_actions)}], not [${expectedDiagnosisActions(item)}]`);
    }
  });
  out.push(check('json.diagnoses', dx.length === 0, dx.length ? dx.slice(0, 8).join('; ')
    : `${diagnoses.length} diagnosis(es): D/E lines, letters A to L by order, each offering what its status and decision allow`));
  const byLine = new Map(diagnoses.map(item => [item.line, item]));
  const pointers = [];
  for (const code of Array.isArray(enc?.codes) ? enc.codes : []) {
    const name = rowName(code);
    pointers.push(...pointerProblems(code?.diagnoses, byLine, name));
    const second = code?.second_check_diagnoses;
    if (second !== null && second !== undefined) {
      pointers.push(...pointerProblems(second, byLine, `${name} (second check)`));
      if (JSON.stringify(second) === JSON.stringify(code?.diagnoses ?? [])) pointers.push(`${name}: the second check's pointers are served though they are the same`);
    }
  }
  out.push(check('json.pointers', pointers.length === 0, pointers.length ? pointers.slice(0, 8).join('; ')
    : 'every pointer names a listed diagnosis by its letter and code, or names none with both null'));
  const found = [];
  for (const question of Array.isArray(enc?.questions) ? enc.questions : []) {
    const own = foundOf(question);
    if (!own) continue;
    const quotes = Array.isArray(own.quotes) ? own.quotes : [];
    const options = Array.isArray(own.options) ? own.options : [];
    const where = `question ${question.id}`;
    if (!FOUND_STATES.includes(own.state)) found.push(`${where}: state ${JSON.stringify(own.state)}`);
    if (own.state === 'found' && (!quotes.length || options.length)) found.push(`${where}: found with ${quotes.length} passage(s) and ${options.length} option(s)`);
    if (own.state !== 'found' && own.reading !== null && own.reading !== undefined) found.push(`${where}: a reading served for ${own.state}`);
    if (own.state === 'not_found' && (quotes.length || options.length)) found.push(`${where}: not found, with passages or options`);
    if (own.state === 'conflicting' && options.length === 1) found.push(`${where}: one passage offered as an option`);
    options.forEach((option, index) => {
      if (option?.choice !== choiceOf(option)) found.push(`${where}: option ${index + 1}'s choice is not its passage's fixed rendering`);
    });
  }
  out.push(check('json.found', found.length === 0, found.length ? found.slice(0, 8).join('; ')
    : 'each found answer in its state: found with its passages, a conflict\'s options (two or more) each with its fixed choice, not found with none'));
  const answers = [];
  (Array.isArray(enc?.answers) ? enc.answers : []).forEach((item, index) => {
    const where = `answer ${index + 1}`;
    const quotes = Array.isArray(item?.quotes) ? item.quotes : [];
    if (item?.kind === undefined) return;  // a release-2 answer: the contract says whether it may be
    if (!ANSWER_KINDS.includes(item.kind)) answers.push(`${where}: kind ${JSON.stringify(item.kind)}`);
    if (item.kind === 'found' && (item.answer !== '' || !quotes.length)) answers.push(`${where}: a found answer with words of its own, or no passage`);
    if (item.kind === 'practice' && (quotes.length || (item.reading ?? null) !== null)) answers.push(`${where}: a practice answer with passages or a reading`);
    if (item.kind !== 'found' && (item.withdrawn ?? null) !== null) answers.push(`${where}: withdrawn, but not found in the document`);
    if (item.kind !== 'found' && item.can_change === true) answers.push(`${where}: changeable, but not found in the document`);
  });
  out.push(check('json.answers', answers.length === 0, answers.length ? answers.slice(0, 8).join('; ')
    : 'each earlier answer of its kind: a found one only its passages and reading, the only one changeable or withdrawn'));
  return out;
}

// Runs in the page: what the encounter view shows, by the DOM contract's selectors.
function readEncounterDom() {
  const text = el => (el ? el.textContent : '').replace(/\s+/g, ' ').trim();
  const panel = document.querySelector('section.progress-panel');
  const questions = document.querySelector('section#questionsPanel');
  // the viewer keeps the view address on its element (data-view-url): the PDF region the page draws in, or the text's frame;
  // a viewer without it is read by its frame's address
  const viewer = document.querySelector('#documentViewer');
  const frame = viewer ? (viewer.tagName === 'IFRAME' ? viewer : viewer.querySelector('iframe')) : null;
  const original = Array.from(document.querySelectorAll('a')).find(a => /download original/i.test(a.textContent || ''));
  const notes = document.querySelector('section#notesPanel');
  const row = li => {
    const badge = li.querySelector('.status');
    const dxNote = li.querySelector('.dx-note');
    return { line: li.getAttribute('data-line'), code: li.getAttribute('data-code'), status: li.getAttribute('data-status'),
      number: li.querySelector('.code-number') ? text(li.querySelector('.code-number')) : null,
      units: li.querySelector('.code-units') ? text(li.querySelector('.code-units')) : null,
      modifiers: li.querySelector('.code-modifiers') ? text(li.querySelector('.code-modifiers')) : null,
      badge: badge ? { status: badge.getAttribute('data-status'), text: text(badge) } : null,
      reason: li.querySelector('.code-reason') ? text(li.querySelector('.code-reason')) : null,
      check: li.querySelector('.code-check:not(.dx-note)') ? text(li.querySelector('.code-check:not(.dx-note)')) : null,
      note: dxNote ? text(dxNote) : null,
      quotes: Boolean(li.querySelector('.code-quotes')),
      pointers: Array.from(li.querySelectorAll('.code-pointers')).map(text),
      hints: Array.from(li.querySelectorAll('.code-hint')).map(text),
      buttons: Array.from(li.querySelectorAll('button[data-decision]')).map(b => ({ decision: b.getAttribute('data-decision'),
        code: b.getAttribute('data-code'), line: b.getAttribute('data-line') })) };
  };
  const diagnoses = document.querySelector('#diagnosesSection');
  const answers = document.querySelector('section#answersPanel');
  const datePanel = document.querySelector('section.date-panel');
  const banner = document.querySelector('.found-banner');
  return {
    progress: panel ? { phase: panel.getAttribute('data-phase'), title: text(panel.querySelector('#progressTitle')),
      steps: Array.from(panel.querySelectorAll('.progress-step'))
        .map(step => ({ step: step.getAttribute('data-step'), state: step.getAttribute('data-state'), label: text(step.querySelector('strong')) })) } : null,
    questions: questions ? { heading: text(questions.querySelector('h1, h2, h3, h4')), send: Boolean(document.querySelector('#sendAnswers')),
      useAll: Boolean(questions.querySelector('[data-action="use-all"]')),
      rows: Array.from(questions.querySelectorAll('.question-row')).map(item => {
        const box = item.querySelector('textarea[data-answer]') || item.querySelector('textarea');
        return { id: item.getAttribute('data-question'), text: text(item), textarea: Boolean(box), draft: box ? box.value : null,
          found: { box: Boolean(item.querySelector('.found-box')), label: text(item.querySelector('.found-label')),
            none: text(item.querySelector('.found-none')), reading: text(item.querySelector('.found-reading')),
            passages: item.querySelectorAll('.found-box .code-quote').length, chosen: text(item.querySelector('.found-chosen')),
            picks: Array.from(item.querySelectorAll('[data-found-pick]')).map(b => ({ pick: b.getAttribute('data-found-pick'), pressed: b.getAttribute('aria-pressed') })),
            choices: Array.from(item.querySelectorAll('input[data-found-choice]')).map(input => ({ value: input.value, checked: input.checked })) } };
      }) } : null,
    codes: Array.from(document.querySelectorAll('ol#codesList > li.code-row')).map(row),
    diagnoses: diagnoses ? { heading: text(diagnoses.querySelector('h2')), rows: Array.from(diagnoses.querySelectorAll('li.code-row')).map(row) } : null,
    answers: answers ? Array.from(answers.querySelectorAll('li.answer-item')).map(item => ({
      question: text(item.querySelector('.answer-question')), label: text(item.querySelector('.found-label')),
      reading: text(item.querySelector('.found-reading')), withdrawn: text(item.querySelector('.found-none')),
      passages: item.querySelectorAll('.code-quote').length,
      change: item.querySelector('[data-answer-change]') ? item.querySelector('[data-answer-change]').getAttribute('data-answer-change') : null,
      reject: item.querySelector('[data-answer-reject]') ? item.querySelector('[data-answer-reject]').getAttribute('data-answer-reject') : null })) : null,
    date: datePanel ? { text: text(datePanel), correct: Boolean(datePanel.querySelector('[data-action="correct-date"]')) } : null,
    banner: banner ? text(banner) : null,
    quotesPanel: Boolean(document.querySelector('#quotesPanel')),
    quotes: Array.from(document.querySelectorAll('#quotesPanel .quote')).map(q => ({ code: q.getAttribute('data-code'),
      page: q.getAttribute('data-page') })),
    notes: notes ? text(notes) : null,
    viewer: viewer ? { view: viewer.getAttribute('data-view-url') || (frame ? frame.getAttribute('src') : null),
      original: original ? original.getAttribute('href') : null } : null,
    exportButton: Boolean(document.querySelector('[data-action="export"]')),
    // release 3.1 (R4-7): the footer's AMA line, under every view ('' where the page prints none)
    amaLine: text(document.querySelector('footer.app-footer p.ama-line')),
  };
}

function sameTarget(href, url, base) {
  if (typeof href !== 'string' || typeof url !== 'string' || !href || !url) return false;
  try {
    const a = new URL(href, base);
    const b = new URL(url, base);
    return a.origin === b.origin && a.pathname === b.pathname && a.search === b.search;
  } catch {
    return false;
  }
}

function quoteKey(code, page) {
  return `${code}|${page === null || page === undefined ? '' : String(page)}`;
}

// --- the quoted words marked in the viewer (DECISIONS D368) -------------------------------------------------------------
// The walk is the viewer's independent judge (rounds 3 and 5). It reads every PDF it judges itself, in Node, with the
// pinned library the page draws with (readDocument): the page count, each page's box, rotation and user unit, and each
// page's text items exactly as the library gives them to the page. Its own search runs the matching rule of
// CORE-UX-DESIGN.md section 8 ("Marking a quoted passage": R1 overprint copies, R2 word edges with R2a numbers, R2b
// separate drawings and R2c Han and hiragana, R3 format characters, and the rule's white space, NFKC, whole characters,
// exact case first and pages) over that reading, never over the viewer's text layer. It then holds the viewer's page to
// its reading - the page count, each drawn page's text layer span for span, the overprint flags both ways, the marks
// (count, place and case), each marked span where its item is drawn - and the viewer's count, pages and note to its own
// result. Every page it requires drawn is checked as the member sees it (a screenshot of the page against its canvas),
// with ink on a page that has text and drawn ink under the marks; and the last quote marked is judged again after Zoom
// in and after Fit width. The document's text is read into the walk's memory to be searched and is never written to the
// evidence: the evidence keeps counts, page numbers and reasons that name a quote by its line and page, never its words.
// Release 5.1 (R51-4): a quote whose words the walk does not find, served with the place where the second reading of the page
// image found it, is held to that place instead: one box, there and nowhere else, and the note that says whose mark it is.

// Release 5.1 (R51-3): the place served beside a quote (page_note.places), as the walk reads the note itself: [left, top,
// right, bottom], whole thousandths of the page as shown, at most half the page tall or a tenth of it wide, beside a reading that found the quote
// (as_written, other_words). null for anything else.
const PLACE_READS = ['as_written', 'other_words'];
function servedPlace(note, index) {
  const of = name => (Array.isArray(note?.[name]) ? note[name][index] : null);
  const box = of('places');
  if (!PLACE_READS.includes(of('reads')) || !Array.isArray(box) || box.length !== 4 || !box.every(Number.isInteger)) return null;
  const [left, top, right, bottom] = box;
  return left >= 0 && left < right && right <= 1000 && top >= 0 && top < bottom && bottom <= 1000 && (bottom - top <= 500 || right - left <= 100) ? box : null;
}

// The quotes the page lists, in its order: {code, line, text, page} of every quote of every code that has words, with its
// place where one is served.
function servedQuotes(enc) {
  // release 3 (R3-16): the panel lists the diagnoses' quotes after the codes', each diagnosis as a row of its own
  const rows = [...(Array.isArray(enc?.codes) ? enc.codes : []), ...diagnosesOf(enc).filter(item => collapse(item.code))];
  return rows.flatMap(code => (Array.isArray(code?.quotes) ? code.quotes : [])
    .map((quote, index) => [quote, servedPlace(code.page_note, index)])
    .filter(([quote]) => typeof quote?.text === 'string' && quote.text.trim())
    .map(([quote, place]) => ({ code: code.code, line: code.line ?? null, text: quote.text.trim(), page: Number.isInteger(quote.page) && quote.page > 0 ? quote.page : null,
      ...(place ? { place } : {}) })));
}

// Text as the marks are compared with their quote: NFKC, white space ignored entirely.
function foldMarked(text) {
  return String(text ?? '').normalize('NFKC').replace(/\s+/gu, '');
}

// Why the page framed the browser's own viewer instead of drawing the PDF (the viewer element's data-fallback), as the
// walk's reason names it, and the note's reason sentence for each (ROUND3 N3 and round 5's 'download', character for
// character).
const FALLBACK_WHY = { browser: 'marking needs a newer browser', library: 'the marking tool did not work in the page',
  document: 'the document cannot be drawn in the page', slow: 'the document took too long to load',
  download: 'the document could not be downloaded in the page' };
const FRAME_REASONS = { browser: 'Marking needs a newer browser.',
  library: 'The marking tool did not work here, so nothing is marked.',
  document: 'This document cannot be drawn here, so nothing is marked.',
  slow: 'The document took too long to load here, so nothing is marked.',
  download: 'The document could not be downloaded for marking, so nothing is marked.' };
// The pinned library the page draws a PDF with; the walk reads each PDF it judges with the same files, in Node, where
// the library always runs its worker in the walk's own process (its stand-in for a worker thread).
const PDF_LIBRARY = path.join(__dirname, '..', 'studio', 'static', 'studio', 'lib', 'pdfjs-6.5.438');
// R1: an overprint copy's font height (the length of its transform's second column) agrees with the earlier item's
// within OVERPRINT_HEIGHT_SHARE of the larger, and its origin lies within max(OVERPRINT_REACH_MIN, OVERPRINT_REACH_SHARE
// x its own height) PDF units of that item's origin, in a straight line.
const OVERPRINT_HEIGHT_SHARE = 0.01;
const OVERPRINT_REACH_MIN = 1;
const OVERPRINT_REACH_SHARE = 0.2;
// R2b: an item continues the one before it when both have usable geometry, their heights agree within
// SEAM_HEIGHT_SHARE, and its origin lies within SEAM_ALONG_SHARE x the first's height of the first's end along the
// first's text direction and within SEAM_ACROSS_SHARE x that height across it.
const SEAM_HEIGHT_SHARE = 0.05;
const SEAM_ALONG_SHARE = 0.25;
const SEAM_ACROSS_SHARE = 0.1;
// R2a: the code points that keep two digits in one word (UAX #29 WB11 and WB12: MidNum, MidNumLet and Single_Quote in
// Unicode 16.0); Node 22's ICU 77.1 gives exactly these when asked which join two digits only between two digits.
const NUMBER_SEPARATORS = new Set([0x0027, 0x002C, 0x002E, 0x003B, 0x037E, 0x0589, 0x060C, 0x060D, 0x066C, 0x07F8, 0x2018,
  0x2019, 0x2024, 0x2044, 0xFE50, 0xFE52, 0xFE54, 0xFF07, 0xFF0C, 0xFF0E, 0xFF1B]);
// B4: a marked span lies where its item is drawn when its centre is within ALIGN_ALONG x the item's font height of the
// item's run (its origin to its origin plus its width, along its direction), and within ALIGN_ACROSS x that height of
// where the library's text layer puts the span's centre across the run (the origin less the font's ascent, plus half the
// span's height). Calibrated in Chromium on every fixture of round 5 (CORE-UX-DESIGN.md section 9).
const ALIGN_ALONG = 0.5;
const ALIGN_ACROSS = 0.25;
// B5: a page is seen as drawn when a screenshot of it, reduced to SEEN_BLOCK x SEEN_BLOCK CSS px blocks outside its
// marks, is its canvas reduced alike: over the blocks the canvas draws no ink in, the screen differs from the canvas by at
// most SEEN_PAPER_MAX luminance levels on average, and over the blocks it draws ink in (darker than its paper by at least
// INK_RULE.step), where there are SEEN_INK_BLOCKS of them or more, the screen shows at least SEEN_INK_SHARE of that ink
// (how much darker than the paper the blocks are, summed). Calibrated in Chromium on every fixture of round 5
// (CORE-UX-DESIGN.md section 9).
const SEEN_BLOCK = 4;
const SEEN_PAPER_MAX = 2;
const SEEN_INK_SHARE = 0.6;
const SEEN_INK_BLOCKS = 4;
// B6: a pixel of a canvas is drawn ink when its luminance is at most the paper's (the canvas's most common luminance)
// less max(INK_RULE.step, INK_RULE.share x (the paper less the page's INK_RULE.percentile luminance)): darker than the
// paper by a share of the page's own contrast, so faint scanned ink counts. A page whose own reading has text must show
// at least INK_SHARE_MIN of its pixels as ink (a blank white canvas shows none), and a marked page at least
// CANVAS_MARK_CONTENT_MIN of the pixels under its marks; its canvas must be painted (CANVAS_OPAQUE_MIN of it opaque).
const INK_RULE = { step: 8, share: 0.35, percentile: 0.02 };
const INK_SHARE_MIN = 0.0002;
const CANVAS_OPAQUE_MIN = 0.99;
const CANVAS_MARK_CONTENT_MIN = 0.05;
// A document of at most this many pages is read whole for every quote, so a mark on any page is seen; a longer one is
// read on the searched pages, the pages the viewer says it marked and the pages it has drawn.
const FULL_READ_PAGES = 12;

const FORMAT_CHARACTER = /\p{Cf}/u;
const WORD_START = /^[\p{L}\p{N}]/u;
const JOINS_A_WORD = /^[\p{L}\p{N}\p{M}]/u;
// R2c: a Han ideograph or a hiragana character is a word of its own, as Unicode's default word boundaries have it: never
// a word part on the page and never asking for an edge in the quote. Katakana stays a word part.
const OWN_WORD = /^[\p{Ideographic}\p{Script=Hiragana}]/u;
const DIGIT = /^\p{Nd}/u;

let graphemeCutter;
// Where each character of a text begins and ends, as [start, end] offsets covering the whole text: its extended grapheme
// clusters (Intl.Segmenter), else a character with the marks that follow it.
function graphemeSpans(value) {
  if (graphemeCutter === undefined) {
    graphemeCutter = typeof Intl === 'object' && typeof Intl.Segmenter === 'function' ? new Intl.Segmenter('en', { granularity: 'grapheme' }) : null;
  }
  if (graphemeCutter) return Array.from(graphemeCutter.segment(value), ({ index, segment }) => [index, index + segment.length]);
  return Array.from(value.matchAll(/\P{M}\p{M}*|\p{M}+/gu), match => [match.index, match.index + match[0].length]);
}

// The characters of a text, as the rule cuts them: its grapheme clusters, joined again wherever NFKC combines two of them
// (so NFKC of the text is exactly its characters' NFKC, in order). Each is {start, end, nfkc}; together they cover the text.
function cutCharacters(value) {
  const nfkc = text => (/[^\x00-\x7f]/.test(text) ? text.normalize('NFKC') : text);
  if (!/[^\x00-\x7f]/.test(value)) {
    // ASCII: every character is a cluster of its own but CR LF, and NFKC changes nothing
    const ascii = [];
    for (let at = 0; at < value.length; at += 1) {
      const end = value[at] === '\r' && value[at + 1] === '\n' ? at + 2 : at + 1;
      ascii.push({ start: at, end, nfkc: value.slice(at, end) });
      at = end - 1;
    }
    return ascii;
  }
  const cuts = [];
  for (const span of graphemeSpans(value)) {
    const last = cuts[cuts.length - 1];
    if (last && value.codePointAt(span[0]) >= 0x300) {
      const before = value.slice(last[0], last[1]);
      const after = value.slice(span[0], span[1]);
      if (nfkc(before + after) !== nfkc(before) + nfkc(after)) {
        last[1] = span[1];
        continue;
      }
    }
    cuts.push([span[0], span[1]]);
  }
  const whole = nfkc(value);
  const parts = cuts.map(([start, end]) => nfkc(value.slice(start, end)));
  while (cuts.length > 1 && parts.join('') !== whole) {
    let at = 0;
    let index = 0;
    while (index < parts.length - 1 && whole.startsWith(parts[index], at)) {
      at += parts[index].length;
      index += 1;
    }
    const from = Math.max(0, index - 1);
    const to = Math.min(cuts.length - 1, index + 1);
    cuts.splice(from, to - from + 1, [cuts[from][0], cuts[to][1]]);
    parts.splice(from, to - from + 1, nfkc(value.slice(cuts[from][0], cuts[from][1])));
  }
  return cuts.map(([start, end], index) => ({ start, end, nfkc: parts[index] }));
}

const firstCodePoint = text => (text ? String.fromCodePoint(text.codePointAt(0)) : null);
// The code point of `text` that ends at `at`, or begins at it; null at the text's start or end.
function codePointBefore(text, at) {
  if (at <= 0) return null;
  const low = text.charCodeAt(at - 1);
  if (low >= 0xdc00 && low <= 0xdfff && at >= 2) {
    const high = text.charCodeAt(at - 2);
    if (high >= 0xd800 && high <= 0xdbff) return text.slice(at - 2, at);
  }
  return text.slice(at - 1, at);
}
function codePointAt(text, at) {
  return at >= 0 && at < text.length ? String.fromCodePoint(text.codePointAt(at)) : null;
}
// R2 with R2c: whether a quote's end asks for a word edge (its character is a letter or a digit, not Han or hiragana),
// and whether a code point of the page is a word part (a letter, a digit or a mark, not Han or hiragana).
const asksForEdge = codePoint => typeof codePoint === 'string' && WORD_START.test(codePoint) && !OWN_WORD.test(codePoint);
const wordPart = codePoint => typeof codePoint === 'string' && JOINS_A_WORD.test(codePoint) && !OWN_WORD.test(codePoint);
// R2a: a digit (\p{Nd}) and a number separator, asked of a character's first code point.
const isDigit = codePoint => typeof codePoint === 'string' && DIGIT.test(codePoint);
const isSeparator = codePoint => typeof codePoint === 'string' && codePoint !== '' && NUMBER_SEPARATORS.has(codePoint.codePointAt(0));

// R1: the items of one page that are overprint copies, as a Set of their indexes - an item whose string (after NFKC)
// holds a character that is not white space and equals the string (after NFKC) of an earlier item on the page, whose font
// height agrees with that item's within OVERPRINT_HEIGHT_SHARE, and whose origin lies within max(OVERPRINT_REACH_MIN,
// OVERPRINT_REACH_SHARE x its own height) PDF units of that item's origin. An item without that geometry (a bare string)
// is never one. Linear in the items: the earlier items are kept in a grid keyed by their string, a band of their height
// (the bands a hair wider than OVERPRINT_HEIGHT_SHARE, so two heights that agree fall in bands at most one apart) and
// their origin quantised by the largest reach of the bands around it, so an earlier item within reach lies in one of the
// nine cells around the later one's origin, in one of three bands; an exact repeat of an item kept (the same origin and
// height) is not kept again. The grid only finds candidates: each is held to the rule itself.
const BAND_STEP = -Math.log(1 - OVERPRINT_HEIGHT_SHARE) * (1 + 1e-9);
const heightBand = height => (height > 0 ? Math.floor(Math.log(height) / BAND_STEP) : -Infinity);
const bandCell = band => (Number.isFinite(band)
  ? Math.max(OVERPRINT_REACH_MIN, OVERPRINT_REACH_SHARE * Math.exp((band + 2) * BAND_STEP)) : OVERPRINT_REACH_MIN);
const cellKey = (x, y) => x * 1048576 + y;
function overprintCopies(items) {
  const list = Array.isArray(items) ? items : [];
  const copies = new Set();
  const grid = new Map();
  list.forEach((item, index) => {
    const t = item !== null && typeof item === 'object' && Array.isArray(item.transform) ? item.transform : null;
    if (!t || typeof item.str !== 'string' || ![t[2], t[3], t[4], t[5]].every(Number.isFinite)) return;
    const text = item.str.normalize('NFKC');
    const height = Math.hypot(t[2], t[3]);
    if (!/\S/u.test(text) || !Number.isFinite(height)) return;
    const reach = Math.max(OVERPRINT_REACH_MIN, OVERPRINT_REACH_SHARE * height);
    const own = heightBand(height);
    if (!grid.has(text)) grid.set(text, new Map());
    const bands = grid.get(text);
    let match = null;
    look: for (const band of Number.isFinite(own) ? [own - 1, own, own + 1] : [own]) {
      const cells = bands.get(band);
      if (!cells) continue;
      const size = bandCell(band);
      const cx = Math.floor(t[4] / size);
      const cy = Math.floor(t[5] / size);
      for (let x = cx - 1; x <= cx + 1; x += 1) {
        for (let y = cy - 1; y <= cy + 1; y += 1) {
          for (const other of cells.get(cellKey(x, y)) || []) {
            if (Math.abs(height - other.height) <= OVERPRINT_HEIGHT_SHARE * Math.max(height, other.height)
                && Math.hypot(t[4] - other.x, t[5] - other.y) <= reach) {
              match = other;
              break look;
            }
          }
        }
      }
    }
    if (match) copies.add(index);
    if (match && match.x === t[4] && match.y === t[5] && match.height === height) return;
    if (!bands.has(own)) bands.set(own, new Map());
    const cells = bands.get(own);
    const size = bandCell(own);
    const key = cellKey(Math.floor(t[4] / size), Math.floor(t[5] / size));
    if (!cells.has(key)) cells.set(key, []);
    cells.get(key).push({ x: t[4], y: t[5], height });
  });
  return copies;
}

// R2b: an item's transform when it is usable geometry - six finite numbers, with a finite width above 0 - else null.
function seamGeometry(item) {
  const t = item !== null && typeof item === 'object' && Array.isArray(item.transform) ? item.transform : null;
  if (!t || t.length < 6 || !t.slice(0, 6).every(Number.isFinite)) return null;
  return Number.isFinite(item.width) && item.width > 0 ? t : null;
}

// R2b: whether `next` visibly continues `first`, so the place between them in the page's text is no word edge: both
// have usable geometry, their heights agree within SEAM_HEIGHT_SHARE, and next's origin, measured from first's, lies
// within SEAM_ALONG_SHARE x first's height of first's end along first's direction (t[0], t[1]) and within
// SEAM_ACROSS_SHARE x that height across it (t[2], t[3]). A direction of no length answers no.
function continues(first, next) {
  const a = seamGeometry(first);
  const b = seamGeometry(next);
  if (!a || !b) return false;
  const height = Math.hypot(a[2], a[3]);
  const other = Math.hypot(b[2], b[3]);
  if (!(Math.abs(height - other) <= SEAM_HEIGHT_SHARE * Math.max(height, other))) return false;
  const dx = b[4] - a[4];
  const dy = b[5] - a[5];
  const along = (dx * a[0] + dy * a[1]) / Math.hypot(a[0], a[1]);
  const across = (dx * a[2] + dy * a[3]) / height;
  return Math.abs(along - first.width) <= SEAM_ALONG_SHARE * height && Math.abs(across) <= SEAM_ACROSS_SHARE * height;
}

// One page's text as the rule reads it, from the walk's own reading of the page (readDocument's items: {str, transform,
// width, hasEOL}, or bare strings, which have no geometry): the item strings in order, an overprint copy's string left
// out (R1), a line break after every item the library marks hasEOL (a copy's included), format characters dropped (R3).
// {number, items, copies, spans, clean, placeOf, units, starts, seams}: spans are the items the library's text layer
// puts in the page, in order (those whose string is not ''); placeOf(item, offset in its string) is that character's
// place in `clean` (undefined where it is left out); seams are the places between the last character of one item and the first of the next kept item with nothing
// between them, each true where R2b makes it a word edge; units are the characters that are not white space, each with
// its NFKC (`folded`, white space dropped), the code points just before and after it in the page's text as the page writes
// it, not after NFKC (null at the page's start or end), the code points beyond those (null past an edge R2b makes), and
// whether a seam lies at its start or end (true: an edge, false: a continuation, null: none); starts are the places a
// character begins (and the text's end).
function pageModel(number, items) {
  const list = Array.isArray(items) ? items : [];
  const copies = overprintCopies(list);
  const places = new Map();
  const kept = [];
  const spans = [];
  let clean = '';
  list.forEach((entry, index) => {
    const value = typeof entry === 'string' ? entry : typeof entry?.str === 'string' ? entry.str : '';
    if (value) spans.push(index);
    if (value && !copies.has(index)) {
      const start = clean.length;
      const at = new Int32Array(value.length).fill(-1);
      if (!FORMAT_CHARACTER.test(value)) {
        for (let k = 0; k < value.length; k += 1) at[k] = start + k;
        clean += value;
      } else {
        let offset = 0;
        for (const ch of value) {
          if (!FORMAT_CHARACTER.test(ch)) {
            for (let k = 0; k < ch.length; k += 1) at[offset + k] = clean.length + k;
            clean += ch;
          }
          offset += ch.length;
        }
      }
      places.set(index, at);
      if (clean.length > start) kept.push({ index, start, end: clean.length });
    }
    if (entry !== null && typeof entry === 'object' && entry.hasEOL === true) clean += '\n';
  });
  const seams = new Map();
  for (let k = 1; k < kept.length; k += 1) {
    if (kept[k - 1].end === kept[k].start) seams.set(kept[k].start, !continues(list[kept[k - 1].index], list[kept[k].index]));
  }
  const characters = cutCharacters(clean);
  const units = [];
  for (const character of characters) {
    const folded = character.nfkc.replace(/\s+/gu, '');
    if (!folded) continue;
    const before = codePointBefore(clean, character.start);
    const after = codePointAt(clean, character.end);
    const back = before === null ? null : character.start - before.length;
    const ahead = after === null ? null : character.end + after.length;
    units.push({ page: number, start: character.start, end: character.end, folded, before, after,
      before2: back === null || seams.get(back) === true ? null : codePointBefore(clean, back),
      after2: ahead === null || seams.get(ahead) === true ? null : codePointAt(clean, ahead),
      startSeam: seams.has(character.start) ? seams.get(character.start) : null,
      endSeam: seams.has(character.end) ? seams.get(character.end) : null });
  }
  const starts = new Set(characters.map(character => character.start));
  starts.add(clean.length);
  const placeOf = (item, offset) => {
    const place = places.get(item)?.[offset];
    return place === undefined || place < 0 ? undefined : place;
  };
  return { number, items: list, copies, spans, clean, placeOf, units, starts, seams };
}

// A quote as the rule reads it: format characters dropped, cut into characters, NFKC, white space dropped; exact and
// lower-cased (each character on its own, as the page's are); whether its first and last characters ask for a word edge
// (R2 with R2c: a letter or a digit, not Han or hiragana); and what R2a asks of its ends (a first or last character that
// is a digit; a first character that is a separator with a digit after it, a last one with a digit before it).
function foldQuote(text) {
  const clean = String(text ?? '').replace(/\p{Cf}/gu, '');
  const units = cutCharacters(clean).map(character => character.nfkc.replace(/\s+/gu, '')).filter(Boolean);
  const point = index => (index >= 0 && index < units.length ? firstCodePoint(units[index]) : null);
  const [first, second, last, beforeLast] = [point(0), point(1), point(units.length - 1), point(units.length - 2)];
  return { exact: units.join(''), blind: units.map(unit => unit.toLowerCase()).join(''), start: asksForEdge(first),
    end: asksForEdge(last), startDigit: isDigit(first), startSeparator: isSeparator(first) && isDigit(second),
    endDigit: isDigit(last), endSeparator: isSeparator(last) && isDigit(beforeLast) };
}

// The word edges at an occurrence's start (its first unit) and end (its last unit), in this order: R2b decides first (a
// seam that is an edge accepts); otherwise R2, with R2c, turns the occurrence away where the quote's end asks for an
// edge and the page's code point beside it is a word part; otherwise R2a turns it away inside a number - a digit after
// a separator that follows a digit, or a separator quoted with its digit beside a digit (and the same at the end).
function startAccepted(unit, wanted) {
  if (unit.startSeam === true) return true;
  if (wanted.start && wordPart(unit.before)) return false;
  if (wanted.startDigit && isSeparator(unit.before) && isDigit(unit.before2)) return false;
  return !(wanted.startSeparator && isDigit(unit.before));
}
function endAccepted(unit, wanted) {
  if (unit.endSeam === true) return true;
  if (wanted.end && wordPart(unit.after)) return false;
  if (wanted.endDigit && isSeparator(unit.after) && isDigit(unit.after2)) return false;
  return !(wanted.endSeparator && isDigit(unit.after));
}

// Every occurrence of a folded quote in the joined text of `numbers` pages (left to right, without overlap, whole
// characters only, word edges as R2 asks; past a place turned away the search goes on from its next unit), exact case
// first and case-blind only where there is none; `keep` then filters them, as the viewer's rule does (the quote's page
// and the next: a passage that starts on the one and ends on the other). {units, found: [[first unit, last unit]],
// caseBlind}, or null.
function searchPages(models, numbers, wanted, keep) {
  const units = numbers.flatMap(number => models.get(number).units);
  for (const caseBlind of [false, true]) {
    let hay = '';
    const owner = [];
    units.forEach((unit, index) => {
      const value = caseBlind ? unit.folded.toLowerCase() : unit.folded;
      hay += value;
      for (let k = 0; k < value.length; k += 1) owner.push(index);
    });
    const needle = caseBlind ? wanted.blind : wanted.exact;
    const found = [];
    let from = 0;
    for (let at = hay.indexOf(needle); at >= 0; at = hay.indexOf(needle, from)) {
      const end = at + needle.length;
      const whole = (at === 0 || owner[at - 1] !== owner[at]) && (end === hay.length || owner[end - 1] !== owner[end]);
      if (whole && startAccepted(units[owner[at]], wanted) && endAccepted(units[owner[end - 1]], wanted)) {
        found.push([owner[at], owner[end - 1]]);
        from = end;
      } else {
        from = at + 1;
      }
    }
    const kept = found.filter(([first, last]) => keep(units[first], units[last]));
    if (kept.length) return { units, found: kept, caseBlind };
  }
  return null;
}

// The places (`<page>:<place in its clean text>`, white space aside) a run of units covers.
function unitPlaces(models, units, first, last) {
  const keys = [];
  for (let index = first; index <= last; index += 1) {
    const unit = units[index];
    const { clean } = models.get(unit.page);
    for (let at = unit.start; at < unit.end; at += 1) if (!/\s/u.test(clean[at])) keys.push(`${unit.page}:${at}`);
  }
  return keys;
}

// The walk's own search for one quote over its own page models (page number -> pageModel) of a document of pageCount
// pages: {page, pageCount, status, scope, caseBlind, count, pages, occurrences, empty, unread}. status: 'marked',
// 'not_found', 'missing_page', 'empty' (nothing to look for) or 'unread' (a page it must search is not in its reading);
// occurrences: each {keys (its places, joined), pages}; empty: the quote's page (or, with no page, every page) has no
// searchable character (N2).
function ownSearch(quote, models, pageCount) {
  const page = Number.isInteger(quote?.page) && quote.page > 0 ? quote.page : null;
  const result = { page, pageCount, status: 'not_found', scope: page ? 'page' : 'document', caseBlind: false, count: 0,
    pages: [], occurrences: [], empty: false, unread: [] };
  const wanted = foldQuote(quote?.text);
  if (!wanted.exact) return { ...result, status: 'empty' };
  if (page && page > pageCount) return { ...result, status: 'missing_page' };
  const every = Array.from({ length: pageCount }, (_, index) => index + 1);
  const numbers = page ? [page, page + 1].filter(number => number <= pageCount) : every;
  const unread = numbers.filter(number => !models.has(number));
  if (unread.length) return { ...result, status: 'unread', unread };
  let hit;
  if (!page) {
    hit = searchPages(models, every, wanted, () => true);
  } else {
    hit = searchPages(models, [page], wanted, () => true);
    if (!hit && page < pageCount) {
      hit = searchPages(models, [page, page + 1], wanted, (first, last) => first.page === page && last.page === page + 1);
      if (hit) result.scope = 'continued';
    }
  }
  if (!hit) {
    result.empty = (page ? [page] : every).every(number => models.get(number).units.length === 0);
    return result;
  }
  const occurrences = hit.found.map(([first, last]) => {
    const keys = unitPlaces(models, hit.units, first, last);
    return { keys: keys.join(' '), pages: [...new Set(keys.map(key => Number(key.split(':')[0])))] };
  });
  const pages = [...new Set(occurrences.flatMap(item => item.pages))].sort((a, b) => a - b);
  return { ...result, status: 'marked', caseBlind: hit.caseBlind, count: occurrences.length, pages, occurrences };
}

function joinWords(items) {
  return items.length <= 2 ? items.join(' and ') : `${items.slice(0, -1).join(', ')} and ${items[items.length - 1]}`;
}

// The note the viewer must show for one quote chosen in a drawn PDF, from the walk's own result, character for character
// (ROUND3's notes: the marked sentences unchanged, N1 and N2 when nothing is found) - and, release 4.6 (R46-6,
// settlement 1.l), why a page has no text, from the document's own page check (`check`: document.page_check, as
// pageCheckOf gives it), read as the page reads it: a page a drawn_text warning names, or a picture warning, else none.
function pdfQuoteNote(result, check) {
  const { page, status, scope, count, pages, pageCount, empty } = result;
  const named = list => (list.length === 1 ? `page ${list[0]}` : `pages ${joinWords(list.map(String))}`);
  if (status === 'placed') return `Marked on page ${page}, where the second reading of the page image found this quote. The mark is that reading's, not a match to the file.`;
  if (status === 'marked') {
    if (scope === 'continued') {
      return count === 1 ? `Marked on page ${page}, continuing onto page ${page + 1}.`
        : `These words appear ${count} times, starting on page ${page} and continuing onto page ${page + 1}. Each is marked.`;
    }
    if (scope === 'page') return count === 1 ? `Marked on page ${page}.` : `These words appear ${count} times on page ${page}. Each is marked.`;
    return count === 1 ? `Marked on ${named(pages)}.` : `These words appear ${count} times, on ${named(pages)}. Each is marked.`;
  }
  if (status === 'missing_page') return `This passage names page ${page}, but the document has ${pageCount} ${pageCount === 1 ? 'page' : 'pages'}. Nothing is marked.`;
  if (status === 'empty') return 'This passage has no words to mark.';
  if (page) {
    if (!empty) return `These exact words are not in the searchable words of page ${page}, so nothing is marked. Page ${page} is shown.`;
    const warnings = Array.isArray(check?.warnings) ? check.warnings : [];
    const on = kind => warnings.some(item => item && typeof item === 'object' && item.kind === kind && Array.isArray(item.pages) && item.pages.includes(page));
    const why = on('drawn_text') ? "'s words are an image that cannot" : on('picture') ? ' is a scan or photo of a page that cannot' : ' has no words that can';
    return `Page ${page}${why} be searched, so nothing is marked. Page ${page} is shown.`;
  }
  return empty ? 'This document has no words that can be searched, so nothing is marked.'
    : 'These exact words are not in the searchable words of this document, so nothing is marked.';
}

// Release 4.6 (settlement 1.l): the document's page check a chosen quote's note is read against - the encounter's own
// (document.page_check, which the viewer reads), or null for none.
function pageCheckOf(enc) {
  const check = enc?.document?.page_check;
  return check && typeof check === 'object' ? check : null;
}

// --- the walk's own reading of a PDF (B2) ---------------------------------------------------------------------------

let pdfLibraryLoad = null;
// The pinned library, loaded once into the walk's process (a failed load is not kept).
function pdfLibrary() {
  if (!pdfLibraryLoad) {
    const build = path.join(PDF_LIBRARY, 'legacy', 'build');
    pdfLibraryLoad = import(pathToFileURL(path.join(build, 'pdf.min.mjs')).href).then(library => {
      library.GlobalWorkerOptions.workerSrc = pathToFileURL(path.join(build, 'pdf.worker.min.mjs')).href;
      return library;
    });
    pdfLibraryLoad.catch(() => { pdfLibraryLoad = null; });
  }
  return pdfLibraryLoad;
}

// The walk's own reading of a PDF's bytes, with the pinned library in Node and the options the page gives it (no eval,
// no XFA, no WebAssembly, the system's fonts for the standard ones, past errors): {pageCount, pages: [{number, view,
// rotate, userUnit, items, styles}]}, each page's items exactly as getTextContent() gives them with its default options,
// as the viewer calls it ({str, transform, width, height, hasEOL, fontName, dir}), or {error} where the library refuses
// the document. The bytes are copied (the library takes ownership of what it is given).
async function readDocument(bytes) {
  let library;
  try {
    library = await pdfLibrary();
  } catch (error) {
    return { error: `the PDF library did not load in the walk (${String(error && error.message || error).split('\n')[0]})` };
  }
  const folder = name => pathToFileURL(path.join(PDF_LIBRARY, name) + path.sep).href;
  const task = library.getDocument({ data: new Uint8Array(bytes || []), isEvalSupported: false, enableXfa: false, useWasm: false,
    wasmUrl: folder('wasm'), standardFontDataUrl: folder('standard_fonts'), useSystemFonts: true, stopAtErrors: false,
    verbosity: library.VerbosityLevel.ERRORS });
  try {
    const pdf = await task.promise;
    const pages = [];
    for (let number = 1; number <= pdf.numPages; number += 1) {
      const proxy = await pdf.getPage(number);
      const content = await proxy.getTextContent();
      pages.push({ number, view: Array.from(proxy.view), rotate: proxy.rotate, userUnit: proxy.userUnit,
        items: content.items.filter(item => typeof item.str === 'string').map(item => ({ str: item.str, transform: Array.from(item.transform),
          width: item.width, height: item.height, hasEOL: item.hasEOL === true, fontName: item.fontName, dir: item.dir })),
        styles: Object.fromEntries(Object.entries(content.styles || {}).map(([name, style]) => [name, { ...style }])) });
      proxy.cleanup();
    }
    return { pageCount: pdf.numPages, pages };
  } catch (error) {
    return { error: `the PDF library refused it (${String(error && error.name || error)})` };
  } finally {
    await task.destroy().catch(() => {});
  }
}

// The page models of one reading of a document, made once per reading.
const MODELS = new WeakMap();
function documentModels(reading) {
  if (!MODELS.has(reading)) MODELS.set(reading, new Map((reading.pages || []).map(page => [page.number, pageModel(page.number, page.items)])));
  return MODELS.get(reading);
}

// --- the viewer's page against the walk's reading (B4-B6) -----------------------------------------------------------

// Whether a drawn page's text layer, read by readPdfPage, is the document's: its spans in order, each the string of the
// next item the library's text layer puts in the page (the items whose string is not '', marked content aside) -
// {same, flagsExtra, flagsMissing}: the spans the viewer flags as overprint copies that are not the walk's own copies,
// and the walk's copies the viewer does not flag (counted only where the layer is the document's).
function layerCheck(model, read) {
  const spans = (Array.isArray(read?.tokens) ? read.tokens : []).filter(token => token?.kind !== 'br');
  const text = item => (typeof item === 'string' ? item : item.str);
  const same = spans.length === model.spans.length && spans.every((token, k) => String(token?.text ?? '') === text(model.items[model.spans[k]]));
  if (!same) return { same, flagsExtra: 0, flagsMissing: 0 };
  let flagsExtra = 0;
  let flagsMissing = 0;
  spans.forEach((token, k) => {
    const copy = model.copies.has(model.spans[k]);
    if (token?.copy && !copy) flagsExtra += 1;
    if (!token?.copy && copy) flagsMissing += 1;
  });
  return { same, flagsExtra, flagsMissing };
}

// What the viewer marked on the pages the walk read whose text layer is the document's, each occurrence as its places in
// the walk's own text (white space and format characters aside): {occurrences: Map(occurrence -> {keys, pages}), spans
// (Map page -> Set of the marked spans), inCopies (marked characters of an overprint copy), cut (an occurrence's marked
// run on a page that begins or ends inside a character, S5: every run of adjacent marked text is read at both ends)}.
function viewerMarks(models, pagesRead, layers) {
  const occurrences = new Map();
  const spans = new Map();
  let inCopies = 0;
  let cut = 0;
  for (const [number, read] of pagesRead) {
    const model = models.get(number);
    if (!model || !layers.get(number)?.same) continue;
    const runs = new Map();
    for (const mark of Array.isArray(read?.marks) ? read.marks : []) {
      const occurrence = String(mark.occurrence);
      if (!occurrences.has(occurrence)) occurrences.set(occurrence, { keys: [], pages: new Set() });
      const entry = occurrences.get(occurrence);
      entry.pages.add(number);
      if (!spans.has(number)) spans.set(number, new Set());
      spans.get(number).add(mark.item);
      if (!runs.has(occurrence)) runs.set(occurrence, new Set());
      const item = model.spans[mark.item];
      for (let offset = mark.start; offset < mark.end; offset += 1) {
        const at = model.placeOf(item, offset);
        if (at === undefined) {
          if (model.copies.has(item)) inCopies += 1;
          continue;
        }
        runs.get(occurrence).add(at);
        if (!/\s/u.test(model.clean[at])) entry.keys.push(`${number}:${at}`);
      }
    }
    for (const places of runs.values()) {
      const sorted = [...places].sort((a, b) => a - b);
      let cutHere = false;
      sorted.forEach((at, index) => {
        if (index === 0 || sorted[index - 1] !== at - 1) cutHere ||= !model.starts.has(at);
        if (index === sorted.length - 1 || sorted[index + 1] !== at + 1) cutHere ||= !model.starts.has(at + 1);
      });
      if (cutHere) cut += 1;
    }
  }
  for (const entry of occurrences.values()) {
    entry.keys = [...new Set(entry.keys)].sort((a, b) => {
      const [pa, xa] = a.split(':').map(Number);
      const [pb, xb] = b.split(':').map(Number);
      return pa - pb || xa - xb;
    }).join(' ');
  }
  return { occurrences, spans, inCopies, cut };
}

// The library's viewport transform of a page at a scale (PageViewport): PDF user space to CSS px of the page's box, with
// its rotation, its box's origin and its user unit.
function viewportTransform(view, rotate, userUnit, scale) {
  const s = scale * (userUnit || 1);
  const [x0, y0, x1, y1] = view;
  const cx = (x0 + x1) / 2;
  const cy = (y0 + y1) / 2;
  const [a, b, c, d] = { 0: [1, 0, 0, -1], 90: [0, 1, 1, 0], 180: [-1, 0, 0, 1], 270: [0, -1, -1, 0] }[((rotate % 360) + 360) % 360] || [1, 0, 0, -1];
  const ox = (a === 0 ? Math.abs(cy - y0) : Math.abs(cx - x0)) * s;
  const oy = (a === 0 ? Math.abs(cx - x0) : Math.abs(cy - y0)) * s;
  return [a * s, b * s, c * s, d * s, ox - a * s * cx - c * s * cy, oy - b * s * cx - d * s * cy];
}

// Where a span of the text layer lies against its item (B4): its box's centre, from the item's origin, along the item's
// direction and across it (up, square to that direction, as the library's text layer turns a span: by the angle of the
// item's direction alone), in PDF units, with what the library's text layer gives across (the font's ascent less half the
// span's height: TextLayer#appendText puts a span at the origin less the ascent, turned by the item's angle; the height
// is the length of the transform's second column) - {along, across, expected, height, width}, or null for an item that
// cannot be placed (no geometry, no height, a vertical font). The page's scale is its box's CSS width over its width at scale 1; its rotation, box and user
// unit are the walk's own reading's; the ascent is the share of the height the page measured for the span's font family
// (as TextLayer measures it), else the font's own (style.ascent, 1 + style.descent), else 0.8, as TextLayer falls back.
function spanPlacement(item, box, page, size, measured) {
  const t = item !== null && typeof item === 'object' && Array.isArray(item.transform) ? item.transform : null;
  if (!t || !t.slice(0, 6).every(Number.isFinite) || !Array.isArray(box) || !box.slice(0, 4).every(Number.isFinite)) return null;
  const style = page?.styles?.[item.fontName] || {};
  const height = Math.hypot(t[2], t[3]);
  const across1 = Math.hypot(t[0], t[1]);
  if (style.vertical || !(height > 0) || !(across1 > 0)) return null;
  const view = page.view;
  const quarter = ((page.rotate % 180) + 180) % 180 === 90;
  const width1 = (quarter ? view[3] - view[1] : view[2] - view[0]) * (page.userUnit || 1);
  const scale = size[0] / width1;
  const m = viewportTransform(view, page.rotate, page.userUnit, scale);
  const unit = scale * (page.userUnit || 1);
  const origin = [m[0] * t[4] + m[2] * t[5] + m[4], m[1] * t[4] + m[3] * t[5] + m[5]];
  const direction = [m[0] * t[0] + m[2] * t[1], m[1] * t[0] + m[3] * t[1]];
  const up = [direction[1], -direction[0]];
  const centre = [box[0] + box[2] / 2 - origin[0], box[1] + box[3] / 2 - origin[1]];
  let ratio = Number.isFinite(measured) && measured > 0 ? measured : 0;
  if (!ratio) ratio = Number(style.ascent) || (Number.isFinite(style.descent) && style.descent ? 1 + Number(style.descent) : 0.8);
  return { along: (centre[0] * direction[0] + centre[1] * direction[1]) / Math.hypot(...direction) / unit,
    across: (centre[0] * up[0] + centre[1] * up[1]) / Math.hypot(...up) / unit, expected: height * (ratio - 0.5), height, width: item.width };
}

// Whether a placement lies where its item is drawn (ALIGN_ALONG, ALIGN_ACROSS).
function placedRight(place) {
  return place.along >= -ALIGN_ALONG * place.height && place.along <= place.width + ALIGN_ALONG * place.height
    && Math.abs(place.across - place.expected) <= ALIGN_ACROSS * place.height;
}

// The marked spans of one drawn page placed against their items: {checked, misaligned, places}.
function alignmentCheck(model, read, page, markedSpans) {
  const tokens = (Array.isArray(read?.tokens) ? read.tokens : []).filter(token => token?.kind !== 'br');
  const out = { checked: 0, misaligned: 0, places: [] };
  for (const k of markedSpans || []) {
    const token = tokens[k];
    const item = model.items[model.spans[k]];
    const place = token && Array.isArray(read?.size) ? spanPlacement(item, token.box, page, read.size, read.ascent?.[token.family]) : null;
    if (!place) continue;
    out.checked += 1;
    out.places.push(place);
    if (!placedRight(place)) out.misaligned += 1;
  }
  return out;
}

// Whether a page's canvas, as readPdfPage measured it in the page, is drawn: shown and painted; with ink where the walk's
// own reading of the page has text (B5); and - for a page the viewer marked - with drawn ink under its marks (S3, B6);
// '' when it is, else why not.
function canvasProblem(canvas, underMarks, hasText = false) {
  if (!canvas || !canvas.present) return 'it has no canvas';
  if (canvas.error) return `its canvas could not be read (${canvas.error})`;
  if (!canvas.visible) return 'its canvas is not shown';
  if (!(canvas.opaque >= CANVAS_OPAQUE_MIN)) return 'its canvas is not drawn';
  if (hasText && !(canvas.ink / Math.max(1, canvas.pixels) >= INK_SHARE_MIN)) return 'its canvas shows no ink, though the page has text';
  if (underMarks && !(canvas.markPixels > 0 && canvas.markContent / canvas.markPixels >= CANVAS_MARK_CONTENT_MIN)) {
    return 'nothing is drawn under its marks';
  }
  return '';
}

// What the member saw of a page against its canvas (measureSeen, block by block outside the marks): {paper, ink} - the
// mean luminance difference over the blocks without ink, and the share of the canvas's ink the screen shows over the
// blocks with ink (null where there are fewer than SEEN_INK_BLOCKS of them).
function seenMeasures(seen) {
  return { paper: seen?.paperBlocks > 0 ? seen.paperDifference / seen.paperBlocks : 0,
    ink: seen?.inkBlocks >= SEEN_INK_BLOCKS && seen.inkCanvas > 0 ? seen.inkScreen / seen.inkCanvas : null };
}

// Whether a page was seen as it is drawn (B5); '' when it was, else why not.
function seenProblem(seen) {
  if (!seen || seen.error) return `it could not be seen (${seen?.error || 'it was not looked at'})`;
  if (!(seen.blocks > 0)) return 'none of it was in view to be seen';
  const { paper, ink } = seenMeasures(seen);
  return paper <= SEEN_PAPER_MAX && (ink === null || ink >= SEEN_INK_SHARE) ? '' : 'what the member sees of it is not its drawing';
}

// The pages a quote requires drawn and seen: every page with an occurrence the walk found or a mark the viewer made, and
// for a quote not found, its page (the page the viewer shows).
function requiredPages(quote, reading, result, viewerPages) {
  const page = Number.isInteger(quote?.page) && quote.page > 0 ? quote.page : null;
  const pages = new Set([...(result?.status === 'marked' ? result.pages : []), ...(viewerPages || [])]);
  if (result && result.status !== 'marked' && page && page <= result.pageCount) pages.add(page);
  return [...pages].sort((a, b) => a - b);
}

// The pages holding the viewer's marks, as read, and those it says it marked.
function viewerPagesOf(reading) {
  const pages = new Set(Array.isArray(reading?.pages) ? reading.pages : []);
  for (const [number, read] of reading?.pagesRead instanceof Map ? reading.pagesRead : []) {
    if (Array.isArray(read?.marks) && read.marks.length) pages.add(number);
  }
  return [...pages];
}

// The text rule of a text document (the page's findPassages, kept: runs of white space count as one space, exact case
// before case-blind), the walk's own copy: every place the passage occurs, as [start, end] in the text's own offsets.
function collapseSpaceText(source) {
  const chars = [];
  const map = [];
  let space = false;
  for (let index = 0; index < source.length; index += 1) {
    const ch = source[index];
    if (/\s/.test(ch)) {
      if (!space && chars.length) {
        chars.push(' ');
        map.push(index);
      }
      space = true;
    } else {
      chars.push(ch);
      map.push(index);
      space = false;
    }
  }
  return { flat: chars.join(''), map };
}

function lowerUnitsText(value) {
  return value.replace(/[\s\S]/g, unit => {
    const lower = unit.toLowerCase();
    return lower.length === 1 ? lower : unit;
  });
}

function findPassagesText(source, passage) {
  const hay = collapseSpaceText(String(source ?? ''));
  const want = collapseSpaceText(String(passage ?? '')).flat.trim();
  if (!want) return [];
  const places = (flat, needle) => {
    const found = [];
    for (let at = flat.indexOf(needle); at >= 0; at = flat.indexOf(needle, at + needle.length)) found.push(at);
    return found;
  };
  let found = places(hay.flat, want);
  if (!found.length) found = places(lowerUnitsText(hay.flat), lowerUnitsText(want));
  return found.map(at => [hay.map[at], hay.map[at + want.length - 1] + 1]);
}

function textNote(count) {
  if (!count) return 'The exact words could not be found in the document, so nothing is marked.';
  return count === 1 ? 'Marked in the document.' : `These words appear ${count} times in the document. Each is marked.`;
}

// One chosen quote judged against what the viewer showed (chooseQuotes' reading), by the walk's own reading and search:
// {outcome, off_page, mismatched, missed, cut, blank, flags, no_text, pages, layers, misaligned, unseen, problems}.
// outcome: 'once' or 'multi' (the viewer marked exactly the walk's own occurrences - their count, places and case - and
// said so), 'placed' (release 5.1: the walk's own search finds nothing, a place is served with the quote, and the viewer
// drew one box there and said whose it is), 'not_found' (the walk's own search finds nothing either, no place is served,
// and the note says so exactly: N1, N2 when the page
// has no searchable text, the missing page or the empty passage), 'unavailable' (the browser's own viewer is shown, or
// a text's frame does not hold the document: no marking; the problem says why, as the viewer keeps it in
// data-fallback) or 'unresolved'. off_page counts marks on a page
// that is neither the quote's nor, for an occurrence that starts on it, the next; mismatched the viewer's occurrences
// that are not the walk's; missed the walk's occurrences the viewer did not mark; cut the occurrences' marked runs that
// begin or end inside a character (S5); blank the required pages whose canvas is not drawn, shows no ink though the page
// has text, or has nothing drawn under its marks (S3, B5, B6); flags the overprint flags that differ from the walk's own
// copies, both ways (R1); pages 1 where the viewer's page count is not the document's; layers the drawn pages whose text
// layer is not the document's text; misaligned the marked spans that do not lie where their items are drawn (B4), and a box
// that is not the one its place asks for (placeProblem); unseen the required pages the member does not see as drawn (B5).
function judgeQuote(quote, reading) {
  const out = { outcome: 'unresolved', off_page: 0, mismatched: 0, missed: 0, cut: 0, blank: 0, flags: 0, no_text: false, pages: 0,
    layers: 0, misaligned: 0, unseen: 0, problems: [] };
  const name = `quote ${quote?.line || quote?.code || '?'}${quote?.page ? ` (page ${quote.page})` : ''}`;
  const problem = text => out.problems.push(`${name}: ${text}`);
  if (!quote || !reading) {
    problem('the viewer did not answer');
    return out;
  }
  const note = String(reading.note ?? '').trim();
  const page = Number.isInteger(quote.page) && quote.page > 0 ? quote.page : null;
  if (reading.mode === 'frame') {
    out.outcome = 'unavailable';
    const own = map => (Object.prototype.hasOwnProperty.call(map, reading.fallback) ? map[reading.fallback] : null);
    problem(`the PDF is shown by the browser's own viewer (${own(FALLBACK_WHY) || 'no reason given'}), so nothing could be marked`);
    const reason = own(FRAME_REASONS);
    if (!reason || note !== (page ? `${reason} The quote is on page ${page}.` : reason)) problem('the note does not say why marking is unavailable, as written');
    const frame = reading.frame || {};
    if (page && frame.page !== page) problem(`the frame does not open page ${page}`);
    if (page && frame.previousPage !== null && frame.previousPage !== undefined && frame.replaced !== null && frame.replaced !== undefined) {
      if (frame.previousPage !== page && !frame.replaced) problem(`the frame keeps the element that showed page ${frame.previousPage}, so the browser's viewer does not move to page ${page}`);
      if (frame.previousPage === page && frame.replaced) problem(`the frame was opened again for page ${page}, which it already showed`);
    }
    return out;
  }
  if (reading.mode === 'text' && reading.status === 'unavailable') {
    // the viewer found that its frame does not hold the document (frameHolds), so it searched nothing: the walk's
    // documents are always there to be shown, so this fails, and the note must give the reason as written
    out.outcome = 'unavailable';
    const own = map => (Object.prototype.hasOwnProperty.call(map, reading.fallback) ? map[reading.fallback] : null);
    problem(`the text is not in the viewer's frame (${own(FALLBACK_WHY) || 'no reason given'}), so nothing could be marked`);
    if (!own(FRAME_REASONS) || note !== own(FRAME_REASONS)) problem('the note does not say why marking is unavailable, as written');
    return out;
  }
  if (reading.mode === 'text') {
    const text = reading.text || {};
    if (typeof text.source !== 'string') {
      problem('the text could not be read');
      return out;
    }
    const expected = findPassagesText(text.source, quote.text).map(([start, end]) => `${start}-${end}`);
    const shown = (Array.isArray(text.marks) ? text.marks : []).map(([start, end]) => `${start}-${end}`);
    const left = [...expected];
    for (const item of shown) {
      const at = left.indexOf(item);
      if (at >= 0) left.splice(at, 1);
      else out.mismatched += 1;
    }
    out.missed = left.length;
    if (out.mismatched) problem(`${out.mismatched} marked passage(s) are not the walk's own`);
    if (out.missed) problem(`${out.missed} passage(s) the walk found are not marked`);
    if ((reading.status === 'marked') !== (expected.length > 0)) problem(`the viewer says ${reading.status || 'nothing'}, the walk's own search finds ${expected.length}`);
    if (Number(reading.count || 0) !== expected.length) problem(`the viewer counts ${Number(reading.count || 0)}, the walk's own search ${expected.length}`);
    if (note !== textNote(expected.length)) problem('the note does not say what was marked, as written');
    if (!out.problems.length) out.outcome = expected.length === 0 ? 'not_found' : expected.length === 1 ? 'once' : 'multi';
    return out;
  }
  if (reading.mode !== 'pdf') {
    problem(`the viewer is ${reading.mode || 'not shown'}`);
    return out;
  }
  // the walk's own reading of the document (B2, B3): its page models, R1 copies and search are its own
  const doc = reading.document;
  if (!doc || doc.error || !Array.isArray(doc.pages) || !Number.isInteger(doc.pageCount)) {
    problem(`the walk could not read the PDF itself (${doc?.error || 'it was given no reading of it'})`);
    return out;
  }
  const models = documentModels(doc);
  const pageInfo = new Map(doc.pages.map(item => [item.number, item]));
  if (Number(reading.pageCount) !== doc.pageCount) {
    out.pages = 1;
    problem(`the viewer shows ${Number(reading.pageCount) || 0} page(s); the document has ${doc.pageCount}`);
  }
  const result = ownSearch(quote, models, doc.pageCount);
  if (result.status === 'unread') {
    problem(`page(s) ${result.unread.join(', ')} are not in the walk's own reading`);
    return out;
  }
  // each page read in the viewer: its text layer the document's text, its overprint flags the walk's own copies (B4)
  const pagesRead = reading.pagesRead instanceof Map ? reading.pagesRead : new Map();
  const layers = new Map();
  for (const [number, read] of pagesRead) {
    if (!read?.drawn || !models.has(number)) continue;
    const layer = layerCheck(models.get(number), read);
    layers.set(number, layer);
    if (!layer.same) {
      out.layers += 1;
      problem(`the text layer of page ${number} is not the document's text`);
    }
    out.flags += layer.flagsExtra + layer.flagsMissing;
    if (layer.flagsExtra) problem(`${layer.flagsExtra} span(s) of page ${number} are flagged as an overprint copy and are not one`);
    if (layer.flagsMissing) problem(`${layer.flagsMissing} overprint cop(ies) of page ${number} are not flagged`);
  }
  const shown = viewerMarks(models, pagesRead, layers);
  out.cut = shown.cut;
  if (out.cut) problem(`${out.cut} marked part(s) begin or end inside a character`);
  if (shown.inCopies) problem('an overprint copy is marked');
  // the pages: a mark (or a page the viewer says it marked) that is neither the quote's page nor the next beside it
  if (page) {
    for (const entry of shown.occurrences.values()) {
      const starts = entry.pages.has(page);
      for (const number of entry.pages) if (!(number === page || (starts && number === page + 1))) out.off_page += 1;
    }
    const claimed = Array.isArray(reading.pages) ? reading.pages : [];
    out.off_page += claimed.filter(number => number !== page && !(number === page + 1 && claimed.includes(page))).length;
    if (out.off_page) problem(`${out.off_page} mark(s) on another page`);
  }
  // the occurrences: the viewer's against the walk's own, by their places (so by count, place and case)
  const expected = new Map();
  for (const item of result.occurrences) expected.set(item.keys, (expected.get(item.keys) || 0) + 1);
  for (const entry of shown.occurrences.values()) {
    if (expected.get(entry.keys)) expected.set(entry.keys, expected.get(entry.keys) - 1);
    else out.mismatched += 1;
  }
  out.missed = [...expected.values()].reduce((sum, value) => sum + value, 0);
  if (out.mismatched) problem(`${out.mismatched} marked occurrence(s) are not the walk's own (other words, another case or another place)`);
  if (out.missed) problem(`${out.missed} occurrence(s) the walk found are not marked`);
  const marked = result.status === 'marked';
  // release 5.1 (R51-4): words the walk does not find on a page the document has, and a place served with them
  const place = quote.place && ['not_found', 'empty'].includes(result.status) && page ? quote.place : null;
  const wanted = place ? { ...result, status: 'placed', count: 1, pages: [page] } : result;
  if (marked !== (reading.status === 'marked')) problem(`the viewer says ${reading.status || 'nothing'}, the walk's own search ${marked ? `finds ${result.count}` : 'finds none'}`);
  if (Boolean(place) !== (reading.status === 'placed')) problem(`the viewer says ${reading.status || 'nothing'}, and ${place ? 'a place is served for this quote' : 'no place asks for a mark'}`);
  if (Number(reading.count || 0) !== wanted.count) problem(`the viewer counts ${Number(reading.count || 0)}, the walk's own search ${wanted.count}`);
  const claimed = (Array.isArray(reading.pages) ? reading.pages : []).join(' ');
  if (claimed !== wanted.pages.join(' ')) problem(`the viewer names page(s) [${claimed}], the walk's own search [${wanted.pages.join(' ')}]`);
  if (note !== pdfQuoteNote(wanted, reading.pageCheck)) problem('the note does not say what was done, as written');
  const boxed = placeProblem(place, page, reading);
  if (boxed) {
    out.misaligned += 1;
    problem(boxed);
  }
  // alignment (B4): every marked span lies where its item is drawn
  for (const [number, marks] of shown.spans) {
    const aligned = alignmentCheck(models.get(number), pagesRead.get(number), pageInfo.get(number), marks);
    out.misaligned += aligned.misaligned;
    if (aligned.misaligned) problem(`${aligned.misaligned} marked span(s) of page ${number} do not lie where their words are drawn`);
  }
  // drawn and seen (S3, B5, B6): every page holding an occurrence or a mark, and the page shown for a quote not found
  const viewerPages = [...new Set([...shown.spans.keys(), ...viewerPagesOf(reading)])];
  const seen = reading.seen instanceof Map ? reading.seen : new Map();
  for (const number of requiredPages(quote, reading, result, viewerPages)) {
    const said = result.pages.includes(number) || viewerPages.includes(number) ? 'marked' : 'shown';
    const read = pagesRead.get(number);
    const why = read?.drawn ? canvasProblem(read.canvas, shown.spans.has(number), (models.get(number)?.units.length || 0) > 0) : 'it is not drawn';
    if (why) {
      out.blank += 1;
      problem(`page ${number} is ${said}, but ${why}`);
    }
    const unseen = seenProblem(seen.get(number));
    if (unseen) {
      out.unseen += 1;
      problem(`page ${number} is ${said}, but ${unseen}`);
    }
  }
  out.no_text = !marked && result.empty;
  if (!out.problems.length) out.outcome = marked ? (result.count === 1 ? 'once' : 'multi') : place ? 'placed' : 'not_found';
  return out;
}

// Release 5.1 (R51-4): why the boxes drawn (readPdfPage's places, readViewer's boxes) are not what the quote's place asks for,
// '' when they are: with a place, one box in the whole viewer, seen, on the quote's page, over that place 4 thousandths
// wider on each side and a pixel inside the page at least, to within PLACE_SLACK CSS px; without one, none.
const PLACE_PAD = 4;
const PLACE_SLACK = 1.5;
function placeProblem(place, page, reading) {
  const drawn = [...(reading.pagesRead instanceof Map ? reading.pagesRead : [])]
    .flatMap(([number, read]) => (Array.isArray(read?.places) ? read.places : []).map(item => ({ ...item, number, size: read.size })));
  const count = Math.max(drawn.length, Number(reading.boxes) || 0);
  if (!place) return count ? `${count} box(es) drawn, and no place asks for one` : '';
  if (count !== 1 || drawn.length !== 1) return `${count} box(es) drawn for its place, not one`;
  const [{ number, size, box, seen }] = drawn;
  if (number !== page) return `its box is on page ${number}`;
  if (!seen) return 'its box cannot be seen';
  const edge = (at, side) => Math.min(Math.max(1, (at * size[side]) / 1000), size[side] - 1);
  const want = [edge(place[0] - PLACE_PAD, 0), edge(place[1] - PLACE_PAD, 1), edge(place[2] + PLACE_PAD, 0), edge(place[3] + PLACE_PAD, 1)];
  const got = [box[0], box[1], box[0] + box[2], box[1] + box[3]];
  const off = Math.max(...want.map((value, k) => Math.abs(value - got[k])));
  return off <= PLACE_SLACK ? '' : `its box lies ${Math.round(off * 10) / 10} px from its place`;
}

// The check over every quote chosen ({quote, reading}), counted: how many were marked once, more than once, marked by their
// place (release 5.1), not found
// (the walk's own search agreeing; and of them, on a page with no searchable text), unavailable, marked off their page,
// marked as other than the walk's occurrences, not marked where the walk found them, cut inside a character, marked on a
// page not drawn, with overprint flags other than the walk's copies, on a viewer whose page count or text layer is not the
// document's, misaligned, not seen as drawn - and the last quote marked judged again after each redraw (chosen.redraws:
// Zoom in, then Fit width; B7). It passes when every quote was judged as the walk's own reading says and nothing was
// marked on another page - and, where the PDF viewer drew the document or the text viewer showed it, when at least one
// of its quotes was marked: a quote not found is allowed, but a viewer that marks nothing at all does not pass on the
// walk's own documents, whose quotes are their own words.
function quoteMarkChecks(chosen) {
  const data = { quotes: chosen.length, marked_once: 0, marked_multi: 0, placed: 0, not_found: 0, no_text: 0, unavailable: 0, unresolved: 0,
    off_page: 0, mismatched: 0, missed: 0, cut: 0, blank: 0, flags: 0, pages: 0, layers: 0, misaligned: 0, unseen: 0, redraws: 0, redraw_failed: 0 };
  const counted = ['off_page', 'mismatched', 'missed', 'cut', 'blank', 'flags', 'pages', 'layers', 'misaligned', 'unseen'];
  const problems = [];
  const inPdf = { chosen: 0, marked: 0 };
  const inText = { chosen: 0, marked: 0 };
  for (const { quote, reading } of chosen) {
    const judged = judgeQuote(quote, reading);
    data[{ once: 'marked_once', multi: 'marked_multi', placed: 'placed', not_found: 'not_found', unavailable: 'unavailable' }[judged.outcome] || 'unresolved'] += 1;
    if (judged.outcome === 'not_found' && judged.no_text) data.no_text += 1;
    for (const key of counted) data[key] += judged[key];
    problems.push(...judged.problems);
    if (reading?.mode === 'pdf') {
      inPdf.chosen += 1;
      if (['once', 'multi', 'placed'].includes(judged.outcome)) inPdf.marked += 1;
    }
    if (reading?.mode === 'text') {
      inText.chosen += 1;
      if (judged.outcome === 'once' || judged.outcome === 'multi') inText.marked += 1;
    }
  }
  data.pages = Math.min(data.pages, 1);
  // the redraws (B7): the last quote marked, judged again on its page drawn again at the new scale
  for (const step of Array.isArray(chosen.redraws) ? chosen.redraws : []) {
    data.redraws += 1;
    const said = `after ${step.step}`;
    if (step.error || !step.redrawn) {
      data.redraw_failed += 1;
      problems.push(`${said}: ${step.error || `page ${step.page} was not drawn again at the new scale`}`);
      continue;
    }
    const judged = judgeQuote(step.quote, step.reading);
    if (judged.problems.length) {
      data.redraw_failed += 1;
      problems.push(...judged.problems.map(text => `${said}, ${text}`));
    }
  }
  // first among the problems, so the reason always shows it
  if (inPdf.chosen && !inPdf.marked) problems.unshift(`${inPdf.chosen} quote(s) chosen in the PDF viewer and not one marked`);
  // the same for a text document: the walk's documents quote their own words, so a text viewer that marks none of them
  // (its frame holding something else, say) fails, whatever its own frame says
  if (inText.chosen && !inText.marked) problems.unshift(`${inText.chosen} quote(s) chosen in the text viewer and not one marked`);
  const summary = `${data.quotes} quote(s) chosen: ${data.marked_once} marked once, ${data.marked_multi} marked more than once, `
    + `${data.placed} marked where the second reading found them, ${data.not_found} not found (the walk's own search agrees; ${data.no_text} on a page with no searchable text), `
    + `${data.off_page} mark(s) off the quote's page, ${data.mismatched} marked other than the walk's own, `
    + `${data.missed} found by the walk and not marked, ${data.cut} beginning or ending inside a character, `
    + `${data.blank} required page(s) not drawn, ${data.unseen} not seen as drawn, ${data.misaligned} marked span(s) out of place, `
    + `${data.flags} overprint flag(s) other than the walk's copies, ${data.layers} text layer(s) not the document's, `
    + `${data.pages ? 'the page count not the document\'s' : 'the page count the document\'s'}, `
    + `${data.redraws - data.redraw_failed} of ${data.redraws} redraw(s) judged as before`;
  return check('quotes.marks', chosen.length > 0 && problems.length === 0 && data.off_page === 0, problems.length ? `${summary}; ${problems.slice(0, 8).join('; ')}` : summary, data);
}

// Runs in the page: what the viewer shows of the quote chosen last - its mode, why it framed the browser's own viewer,
// what it says it marked (the data-mark-* state it keeps on #documentViewer), the note, how many pages it has, which
// are drawn and how many boxes over a quote's place (.pdf-place) it holds.
function readViewer() {
  const viewer = document.querySelector('#documentViewer');
  if (!viewer) return null;
  const note = document.querySelector('#viewerMark');
  return { mode: viewer.tagName === 'IFRAME' ? 'text' : viewer.getAttribute('data-mode') || 'loading',
    fallback: viewer.getAttribute('data-fallback') || '',
    marked: viewer.getAttribute('data-marked') || '', status: viewer.getAttribute('data-mark-status') || '',
    pages: (viewer.getAttribute('data-mark-pages') || '').split(' ').filter(Boolean).map(Number),
    count: Number(viewer.getAttribute('data-mark-count') || 0), note: note ? note.textContent : '',
    pageCount: viewer.querySelectorAll('.pdf-page').length, boxes: viewer.querySelectorAll('.pdf-place').length,
    drawn: Array.from(viewer.querySelectorAll('.pdf-page')).filter(item => item.querySelector('.pdf-text')).map(item => Number(item.getAttribute('data-page'))) };
}

// Runs in the page: one drawn page of the PDF viewer as the walk judges it ({number, ink: INK_RULE}) - its box's size,
// its text layer in order (each span: its text, whether the viewer flags it as an overprint copy, its box [left, top,
// width, height] in CSS px from the page's corner and its font family; and each <br>), every mark (.pdf-mark, or a mark
// element, with data-occurrence) as the span and the offsets in its text it covers, the share of the font's height above
// its baseline for each family (as the library's text layer measures it: the font's bounding box at 30 px), and the
// canvas measured where it is drawn: whether it is shown (displayed, visible, its box the page's), the share of its pixels
// painted, its paper (most common luminance), its INK_RULE.percentile luminance and the ink threshold they give (B6),
// how many of its pixels are ink, and how many of the pixels under the marks. Pixels never leave the page. And every box over a
// quote's place (.pdf-place, release 5.1): its box from the page's corner, and whether it can be seen (displayed, visible,
// with an outline).
function readPdfPage(request) {
  const { number, ink: rule } = typeof request === 'object' && request !== null ? request : { number: request };
  const step = rule && Number.isFinite(rule.step) ? rule.step : 8;
  const share = rule && Number.isFinite(rule.share) ? rule.share : 0.35;
  const percentile = rule && Number.isFinite(rule.percentile) ? rule.percentile : 0.02;
  const item = document.querySelector(`#documentViewer .pdf-page[data-page="${number}"]`);
  const layer = item ? item.querySelector('.pdf-text') : null;
  if (!item || !layer) return { number, drawn: false };
  const origin = item.getBoundingClientRect();
  const tokens = [];
  const marks = [];
  const families = new Set();
  let items = 0;
  const visit = parent => {
    for (const node of Array.from(parent.childNodes)) {
      if (node.nodeType === 1 && node.tagName === 'BR') {
        tokens.push({ kind: 'br' });
        continue;
      }
      if (node.nodeType === 1 && node.classList.contains('markedContent')) {
        visit(node);
        continue;
      }
      if (node.nodeType !== 1 && node.nodeType !== 3) continue;
      const index = items;
      items += 1;
      const token = { kind: 'item', text: node.textContent, copy: node.nodeType === 1 && node.getAttribute('data-overprint') === '1', box: null, family: '' };
      if (node.nodeType === 1) {
        const box = node.getBoundingClientRect();
        token.box = [box.left - origin.left, box.top - origin.top, box.width, box.height];
        token.family = node.style.fontFamily || '';
        if (token.family) families.add(token.family);
        let offset = 0;
        const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
        for (let text = walker.nextNode(); text; text = walker.nextNode()) {
          const mark = text.parentElement ? text.parentElement.closest('.pdf-mark, mark') : null;
          if (mark && mark !== node && node.contains(mark)) {
            marks.push({ item: index, occurrence: mark.getAttribute('data-occurrence'), start: offset, end: offset + text.data.length });
          }
          offset += text.data.length;
        }
      }
      tokens.push(token);
    }
  };
  visit(layer);
  for (const mark of marks) mark.occurrence = /^\d+$/.test(String(mark.occurrence)) ? Number(mark.occurrence) : `?${mark.occurrence}`;
  const ascent = {};
  const probe = document.createElement('canvas').getContext('2d');
  for (const family of families) {
    probe.font = `30px ${family}`;
    const metrics = probe.measureText('');
    const up = metrics.fontBoundingBoxAscent;
    const down = Math.abs(metrics.fontBoundingBoxDescent);
    ascent[family] = up ? up / (up + down) : null;
  }
  const canvas = item.querySelector('canvas');
  const measured = { present: Boolean(canvas) };
  if (canvas) {
    const style = getComputedStyle(canvas);
    const shown = getComputedStyle(item);
    const box = canvas.getBoundingClientRect();
    measured.visible = style.display !== 'none' && style.visibility === 'visible' && shown.visibility === 'visible'
      && box.width >= origin.width * 0.5 && box.height >= origin.height * 0.5;
    try {
      const { width, height } = canvas;
      const { data } = canvas.getContext('2d').getImageData(0, 0, width, height);
      const total = Math.max(1, width * height);
      const light = new Uint8Array(total);
      const histogram = new Uint32Array(256);
      let opaque = 0;
      for (let at = 0, pixel = 0; at < data.length; at += 4, pixel += 1) {
        const alpha = data[at + 3] / 255;
        if (data[at + 3] === 255) opaque += 1;
        const value = Math.round(alpha * (0.2126 * data[at] + 0.7152 * data[at + 1] + 0.0722 * data[at + 2]) + (1 - alpha) * 255);
        light[pixel] = value;
        histogram[value] += 1;
      }
      let paper = 0;
      for (let value = 1; value < 256; value += 1) if (histogram[value] > histogram[paper]) paper = value;
      let low = 255;
      for (let value = 0, seen = 0; value < 256; value += 1) {
        seen += histogram[value];
        if (seen >= percentile * total) {
          low = value;
          break;
        }
      }
      const threshold = paper - Math.max(step, share * (paper - low));
      let inked = 0;
      for (let pixel = 0; pixel < total; pixel += 1) if (light[pixel] <= threshold) inked += 1;
      const scaleX = width / Math.max(1, box.width);
      const scaleY = height / Math.max(1, box.height);
      let markPixels = 0;
      let markContent = 0;
      for (const mark of item.querySelectorAll('.pdf-text .pdf-mark, .pdf-text mark')) {
        const area = mark.getBoundingClientRect();
        const x0 = Math.max(0, Math.floor((area.left - box.left) * scaleX));
        const x1 = Math.min(width, Math.ceil((area.right - box.left) * scaleX));
        const y0 = Math.max(0, Math.floor((area.top - box.top) * scaleY));
        const y1 = Math.min(height, Math.ceil((area.bottom - box.top) * scaleY));
        for (let y = y0; y < y1; y += 1) {
          for (let x = x0; x < x1; x += 1) {
            markPixels += 1;
            if (light[y * width + x] <= threshold) markContent += 1;
          }
        }
      }
      Object.assign(measured, { pixels: total, opaque: opaque / total, paper, low, threshold, ink: inked, markPixels, markContent });
    } catch (error) {
      measured.error = String(error && error.name || error);
    }
  }
  const places = Array.from(item.querySelectorAll('.pdf-place')).map(mark => {
    const area = mark.getBoundingClientRect();
    const style = getComputedStyle(mark);
    return { box: [area.left - origin.left, area.top - origin.top, area.width, area.height],
      seen: style.display !== 'none' && style.visibility === 'visible' && Number(style.opacity) > 0
        && style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) >= 1 };
  });
  return { number, drawn: true, size: [origin.width, origin.height], tokens, marks, places, ascent, canvas: measured };
}

// Runs in the page: the mean luminance of a drawn page's canvas over each block x block CSS px block of a clip of the
// screen ({number, clip: {x, y, width, height} in viewport CSS px, block}), sampled at each canvas pixel's centre and
// composited over white as the page shows it, and which blocks a mark (with 2 px around it) touches; with the page's box
// as it is now, so a page that moved is noticed. Pixels never leave the page.
function canvasBlocks(request) {
  const { number, clip, block } = request;
  const item = document.querySelector(`#documentViewer .pdf-page[data-page="${number}"]`);
  const canvas = item ? item.querySelector('canvas') : null;
  if (!item || !canvas || !item.querySelector('.pdf-text')) return null;
  const page = item.getBoundingClientRect();
  const box = canvas.getBoundingClientRect();
  const cols = Math.ceil(clip.width / block);
  const rows = Math.ceil(clip.height / block);
  const sx = canvas.width / Math.max(1, box.width);
  const sy = canvas.height / Math.max(1, box.height);
  const left = Math.max(0, Math.floor((clip.x - box.left) * sx));
  const top = Math.max(0, Math.floor((clip.y - box.top) * sy));
  const right = Math.min(canvas.width, Math.ceil((clip.x + clip.width - box.left) * sx));
  const bottom = Math.min(canvas.height, Math.ceil((clip.y + clip.height - box.top) * sy));
  const sums = new Float64Array(cols * rows);
  const counts = new Uint32Array(cols * rows);
  if (right > left && bottom > top) {
    const { data } = canvas.getContext('2d').getImageData(left, top, right - left, bottom - top);
    for (let y = top; y < bottom; y += 1) {
      const row = Math.floor(((y + 0.5) / sy + box.top - clip.y) / block);
      if (row < 0 || row >= rows) continue;
      for (let x = left; x < right; x += 1) {
        const col = Math.floor(((x + 0.5) / sx + box.left - clip.x) / block);
        if (col < 0 || col >= cols) continue;
        const at = ((y - top) * (right - left) + (x - left)) * 4;
        const alpha = data[at + 3] / 255;
        sums[row * cols + col] += alpha * (0.2126 * data[at] + 0.7152 * data[at + 1] + 0.0722 * data[at + 2]) + (1 - alpha) * 255;
        counts[row * cols + col] += 1;
      }
    }
  }
  const means = Array.from(sums, (sum, index) => (counts[index] ? Math.round((sum / counts[index]) * 10) / 10 : -1));
  const masked = new Array(cols * rows).fill(0);
  for (const mark of item.querySelectorAll('.pdf-text .pdf-mark, .pdf-text mark, .pdf-place')) {
    const area = mark.getBoundingClientRect();
    const c0 = Math.max(0, Math.floor((area.left - 2 - clip.x) / block));
    const c1 = Math.min(cols - 1, Math.floor((area.right + 2 - clip.x) / block));
    const r0 = Math.max(0, Math.floor((area.top - 2 - clip.y) / block));
    const r1 = Math.min(rows - 1, Math.floor((area.bottom + 2 - clip.y) / block));
    for (let row = r0; row <= r1; row += 1) for (let col = c0; col <= c1; col += 1) masked[row * cols + col] = 1;
  }
  return { page: [page.left, page.top, page.width, page.height], cols, rows, means, masked };
}

// Runs in the page: where a drawn page is on the screen - its box, the viewer's visible content box (its scrollbars
// aside), the viewer's scroll position and the window's size, all in viewport CSS px.
function seenGeometry(number) {
  const viewer = document.querySelector('#documentViewer');
  const item = document.querySelector(`#documentViewer .pdf-page[data-page="${number}"]`);
  if (!viewer || !item) return null;
  const page = item.getBoundingClientRect();
  const outer = viewer.getBoundingClientRect();
  return { page: [page.left, page.top, page.width, page.height],
    view: [outer.left + viewer.clientLeft, outer.top + viewer.clientTop, viewer.clientWidth, viewer.clientHeight],
    scroll: [viewer.scrollLeft, viewer.scrollTop], window: [window.innerWidth, window.innerHeight],
    drawn: Boolean(item.querySelector('.pdf-text') && item.querySelector('canvas')) };
}

// Runs in the page: the viewer scrolled to [left, top] at once.
function scrollViewerTo(position) {
  const viewer = document.querySelector('#documentViewer');
  if (viewer) {
    viewer.scrollLeft = position[0];
    viewer.scrollTop = position[1];
  }
}

// Runs in the page: the view address's bytes, fetched in the page itself with the member's session (GET, the same origin,
// through whatever the page's own requests go through), as base64.
function fetchView(address) {
  return fetch(address, { credentials: 'same-origin' }).then(async response => {
    const bytes = new Uint8Array(await response.arrayBuffer());
    let binary = '';
    for (let at = 0; at < bytes.length; at += 0x8000) binary += String.fromCharCode.apply(null, bytes.subarray(at, at + 0x8000));
    return { status: response.status, type: response.headers.get('content-type') || '', data: btoa(binary) };
  }, error => ({ status: 0, type: '', data: '', error: String(error && error.name || error) }));
}

// Runs in the page: a drawn page's box width and its canvas's pixel width, and whether its canvas is drawn at its box's
// width now (one canvas pixel per CSS px and screen pixel, or capped by the canvas size limit).
function pageScale(number) {
  const item = document.querySelector(`#documentViewer .pdf-page[data-page="${number}"]`);
  const canvas = item ? item.querySelector('canvas') : null;
  if (!item) return null;
  const width = item.getBoundingClientRect().width;
  const ratio = window.devicePixelRatio || 1;
  return { width, canvas: canvas ? canvas.width : 0, text: Boolean(item.querySelector('.pdf-text')),
    atScale: Boolean(canvas) && (Math.abs(canvas.width - Math.floor(width * ratio)) <= 2 || canvas.width * canvas.height >= 16000000) };
}

// A PNG screenshot's pixels (8-bit gray, gray and alpha, RGB or RGBA, not interlaced: what Chromium writes), as
// {width, height, channels, data}; it throws on any other PNG.
function decodePng(buffer) {
  const png = Buffer.from(buffer);
  if (png.subarray(0, 8).toString('hex') !== '89504e470d0a1a0a') throw new Error('not a PNG');
  let at = 8;
  let header = null;
  const parts = [];
  while (at + 8 <= png.length) {
    const length = png.readUInt32BE(at);
    const type = png.toString('latin1', at + 4, at + 8);
    const body = png.subarray(at + 8, at + 8 + length);
    if (type === 'IHDR') header = { width: body.readUInt32BE(0), height: body.readUInt32BE(4), depth: body[8], color: body[9], interlace: body[12] };
    else if (type === 'IDAT') parts.push(body);
    else if (type === 'IEND') break;
    at += 12 + length;
  }
  const channels = { 0: 1, 4: 2, 2: 3, 6: 4 }[header?.color];
  if (!header || header.depth !== 8 || !channels || header.interlace !== 0) throw new Error('a PNG this reader does not read');
  const raw = zlib.inflateSync(Buffer.concat(parts));
  const stride = header.width * channels;
  const data = Buffer.alloc(stride * header.height);
  for (let y = 0; y < header.height; y += 1) {
    const filter = raw[y * (stride + 1)];
    const line = raw.subarray(y * (stride + 1) + 1, (y + 1) * (stride + 1));
    for (let x = 0; x < stride; x += 1) {
      const a = x >= channels ? data[y * stride + x - channels] : 0;
      const b = y > 0 ? data[(y - 1) * stride + x] : 0;
      const c = x >= channels && y > 0 ? data[(y - 1) * stride + x - channels] : 0;
      let predicted = 0;
      if (filter === 1) predicted = a;
      else if (filter === 2) predicted = b;
      else if (filter === 3) predicted = (a + b) >> 1;
      else if (filter === 4) {
        const p = a + b - c;
        const [pa, pb, pc] = [Math.abs(p - a), Math.abs(p - b), Math.abs(p - c)];
        predicted = pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
      } else if (filter !== 0) throw new Error(`a PNG filter ${filter} this reader does not know`);
      data[y * stride + x] = (line[x] + predicted) & 0xff;
    }
  }
  return { width: header.width, height: header.height, channels, data };
}

// The mean luminance of each block x block block of a decoded screenshot, row by row.
function pngBlocks(image, block) {
  const cols = Math.ceil(image.width / block);
  const rows = Math.ceil(image.height / block);
  const sums = new Float64Array(cols * rows);
  const counts = new Uint32Array(cols * rows);
  for (let y = 0; y < image.height; y += 1) {
    for (let x = 0; x < image.width; x += 1) {
      const at = (y * image.width + x) * image.channels;
      const value = image.channels >= 3 ? 0.2126 * image.data[at] + 0.7152 * image.data[at + 1] + 0.0722 * image.data[at + 2] : image.data[at];
      const index = Math.floor(y / block) * cols + Math.floor(x / block);
      sums[index] += value;
      counts[index] += 1;
    }
  }
  return { cols, rows, means: Array.from(sums, (sum, index) => (counts[index] ? sum / counts[index] : -1)) };
}

// What the member sees of a drawn page against its canvas (B5): the page's box covered by tiles as large as the viewer's
// visible content (the viewer scrolled to each at once, its scroll position put back afterwards); each tile a screenshot
// in CSS px and the canvas's block means over the same clip, compared block by block outside the marks: {blocks, tiles,
// paperBlocks and paperDifference (the blocks where the canvas is within INK_RULE.step of its paper, and the sum of
// |screen - canvas| over them), inkBlocks, inkCanvas and inkScreen (the other blocks, and the sums of how much darker than
// the paper the canvas and the screen are over them)}, or {error}.
async function measureSeen(page, number, read) {
  if (!read?.drawn || !Number.isFinite(read.canvas?.paper)) return { error: 'the page is not drawn' };
  const start = await page.evaluate(seenGeometry, number);
  if (!start?.drawn) return { error: 'the page is not drawn' };
  const [pageW, pageH] = [start.page[2], start.page[3]];
  const [viewW, viewH] = [start.view[2], start.view[3]];
  if (!(viewW >= SEEN_BLOCK && viewH >= SEEN_BLOCK && pageW > 0 && pageH > 0)) return { error: 'the viewer shows none of it' };
  const offsets = (size, view) => (size <= view ? [0] : [...new Set([...Array.from({ length: Math.ceil(size / view) }, (_, k) => Math.min(k * view, size - view)), size - view])]);
  const out = { blocks: 0, tiles: 0, paperBlocks: 0, paperDifference: 0, inkBlocks: 0, inkCanvas: 0, inkScreen: 0 };
  const paper = read.canvas.paper;
  try {
    for (const oy of offsets(pageH, viewH)) {
      for (const ox of offsets(pageW, viewW)) {
        const now = await page.evaluate(seenGeometry, number);
        if (!now?.drawn) return { error: 'the page was let go while it was looked at' };
        const left = pageW <= viewW ? now.scroll[0] : now.scroll[0] + (now.page[0] + ox - now.view[0]);
        const top = pageH <= viewH ? now.scroll[1] + (now.page[1] - now.view[1]) : now.scroll[1] + (now.page[1] + oy - now.view[1]);
        await page.evaluate(scrollViewerTo, [left, top]);
        await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(resolve, 30)))));
        const there = await page.evaluate(seenGeometry, number);
        if (!there?.drawn) return { error: 'the page was let go while it was looked at' };
        const x0 = Math.ceil(Math.max(there.page[0], there.view[0], 0));
        const y0 = Math.ceil(Math.max(there.page[1], there.view[1], 0));
        const x1 = Math.floor(Math.min(there.page[0] + there.page[2], there.view[0] + there.view[2], there.window[0]));
        const y1 = Math.floor(Math.min(there.page[1] + there.page[3], there.view[1] + there.view[3], there.window[1]));
        if (x1 - x0 < SEEN_BLOCK || y1 - y0 < SEEN_BLOCK) continue;
        const clip = { x: x0, y: y0, width: x1 - x0, height: y1 - y0 };
        const shot = pngBlocks(decodePng(await page.screenshot({ clip, scale: 'css' })), SEEN_BLOCK);
        const canvas = await page.evaluate(canvasBlocks, { number, clip, block: SEEN_BLOCK });
        if (!canvas || canvas.cols !== shot.cols || canvas.rows !== shot.rows
            || canvas.page.some((value, k) => Math.abs(value - there.page[k]) > 0.5)) {
          return { error: 'the page moved while it was looked at' };
        }
        out.tiles += 1;
        canvas.means.forEach((value, index) => {
          if (value < 0 || canvas.masked[index] || shot.means[index] < 0) return;
          out.blocks += 1;
          if (paper - value >= INK_RULE.step) {
            out.inkBlocks += 1;
            out.inkCanvas += paper - value;
            out.inkScreen += Math.max(0, paper - shot.means[index]);
          } else {
            out.paperBlocks += 1;
            out.paperDifference += Math.abs(shot.means[index] - value);
          }
        });
      }
    }
  } finally {
    await page.evaluate(scrollViewerTo, start.scroll).catch(() => null);
  }
  return out;
}

// Runs in the page: a text document's frame - its text (every text node of its body, joined in order, as the page reads
// it to mark it) and every mark (mark[data-quote-mark]) as [start, end] in that text.
function readTextFrame() {
  const viewer = document.querySelector('#documentViewer');
  try {
    const page = viewer.contentDocument;
    const walker = page.createTreeWalker(page.body, 4);
    let source = '';
    const marks = new Map();
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const mark = node.parentElement ? node.parentElement.closest('mark[data-quote-mark]') : null;
      if (mark) {
        const at = marks.get(mark) || [source.length, source.length];
        at[1] = source.length + node.nodeValue.length;
        marks.set(mark, at);
      }
      source += node.nodeValue;
    }
    return { source, marks: [...marks.values()] };
  } catch {
    return { source: null, marks: [] };
  }
}

// The pages to read for one quote in a drawn PDF: every page of a short document (by the walk's own page count), else the
// searched pages (the quote's and the next; every page for a quote with no page), the pages of the walk's own occurrences
// (`result`), the pages the viewer says it marked and the pages it has drawn.
function pagesToRead(quote, reading, result = null) {
  const count = Number(reading?.document?.pageCount) || Number(reading?.pageCount) || 0;
  const every = Array.from({ length: count }, (_, index) => index + 1);
  if (count <= FULL_READ_PAGES) return every;
  const page = Number.isInteger(quote?.page) && quote.page > 0 ? quote.page : null;
  const wanted = new Set(page ? [page, page + 1] : every);
  for (const number of [...(result?.pages || []), ...(reading?.pages || []), ...(reading?.drawn || [])]) wanted.add(number);
  return [...wanted].filter(number => number >= 1 && number <= count).sort((a, b) => a - b);
}

// Waits in the page until the viewer has stopped scrolling (a smooth scroll to the quote), at most 3 s.
async function settleViewer(page) {
  await page.evaluate(() => new Promise(resolve => {
    const viewer = document.querySelector('#documentViewer');
    const until = performance.now() + 3000;
    let last = -1;
    let still = 0;
    const step = () => {
      const top = viewer ? viewer.scrollTop : 0;
      still = top === last ? still + 1 : 0;
      last = top;
      if (still >= 3 || performance.now() > until) resolve();
      else requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  })).catch(() => null);
}

// One page of the PDF viewer read (readPdfPage) once it is drawn: scrolled to when it is not (the viewer draws the pages
// near the visible area only), its text layer waited for, then two frames so the library has filled it and the viewer
// painted its marks.
async function readDrawnPage(page, number) {
  const there = await page.evaluate(wanted => {
    const target = document.querySelector(`#documentViewer .pdf-page[data-page="${wanted}"]`);
    if (target && !target.querySelector('.pdf-text')) target.scrollIntoView({ block: 'center' });
    return Boolean(target);
  }, number);
  if (!there) return { number, drawn: false };  // a page the viewer does not have (its page count is judged)
  await page.waitForFunction(wanted => Boolean(document.querySelector(`#documentViewer .pdf-page[data-page="${wanted}"] .pdf-text`)),
    number, { timeout: UI_TIMEOUT_MS }).catch(() => null);
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(resolve, 50)))));
  return page.evaluate(readPdfPage, { number, ink: INK_RULE });
}

// What the walk reads of the viewer for one quote in a drawn PDF: every page to judge it by (pagesToRead), each scrolled
// to and read once drawn, and every page the quote requires drawn (requiredPages) seen as the member sees it. The viewer
// draws only the pages near what it shows and lets the others go, so a required page read earlier may have been let go
// while the pages after it were read: each is brought back into view and read again, drawn, right before it is looked
// at, and that reading is the one judged for it.
async function readPdfPages(page, quote, reading) {
  const doc = reading.document;
  const result = doc && !doc.error && Array.isArray(doc.pages) ? ownSearch(quote, documentModels(doc), doc.pageCount) : null;
  reading.pagesRead = new Map();
  for (const number of pagesToRead(quote, reading, result)) reading.pagesRead.set(number, await readDrawnPage(page, number));
  reading.seen = new Map();
  for (const number of requiredPages(quote, reading, result, viewerPagesOf(reading))) {
    const read = await readDrawnPage(page, number);
    reading.pagesRead.set(number, read);
    reading.seen.set(number, await measureSeen(page, number, read));
  }
  return reading;
}

// The PDF the viewer was given, as the walk reads it itself (readDocument): `bytes` when the caller has them (the walk's
// own upload), else the view address fetched in the page with the member's session (GET only).
async function documentReading(page, enc, bytes) {
  let data = bytes;
  if (!data) {
    const view = enc?.document?.view_url;
    if (typeof view !== 'string' || !view) return { error: 'the encounter names no view address' };
    const got = await page.evaluate(fetchView, new URL(view, page.url()).href).catch(error => ({ status: 0, error: String(error && error.message || error) }));
    if (got.status !== 200) return { error: `the view address answered ${got.status || got.error}` };
    data = Buffer.from(got.data, 'base64');
  }
  return readDocument(data);
}

// The browser's own viewer as framed now: its element (a handle, so the walk can tell a new frame from the old one
// without changing the page) and the page its address opens (#page=N).
async function frameState(page) {
  const handle = await page.$('#documentViewer[data-mode="frame"] iframe');
  if (!handle) return null;
  const match = /#page=(\d+)$/.exec((await handle.getAttribute('src')) || '');
  return { handle, page: match ? Number(match[1]) : null };
}

// Waits until page `number` is drawn again after a zoom: its box's width changed from before's, its canvas is a new one
// drawn at that width, and its text layer is there; scrolled to when it has none (released away from the view). Then two
// frames, so the viewer has painted its marks. true when it was.
async function redrawnPage(page, number, before) {
  const drawn = () => page.waitForFunction(([wanted, width, canvas]) => {
    const item = document.querySelector(`#documentViewer .pdf-page[data-page="${wanted}"]`);
    const drawing = item ? item.querySelector('canvas') : null;
    if (!item || !drawing || !item.querySelector('.pdf-text')) return false;
    const shown = item.getBoundingClientRect().width;
    const ratio = window.devicePixelRatio || 1;
    return Math.abs(shown - width) >= 2 && Math.abs(drawing.width - canvas) >= 2
      && (Math.abs(drawing.width - Math.floor(shown * ratio)) <= 2 || drawing.width * drawing.height >= 16000000);
  }, [number, before.width, before.canvas], { timeout: 8000 }).then(() => true, () => false);
  let ok = await drawn();
  if (!ok) {
    await page.evaluate(wanted => document.querySelector(`#documentViewer .pdf-page[data-page="${wanted}"]`)?.scrollIntoView({ block: 'center' }), number);
    ok = await drawn();
  }
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(resolve, 100)))));
  return ok;
}

// B7: the last quote the walk judged marked, by its words or by its place, judged again on its page drawn again - after Zoom in, then after Fit width
// (the viewer's toolbar, #viewerZoom [data-zoom]) - [{step, quote, key, page, redrawn, reading}], or [{step, error}] where
// it cannot be done. Nothing when no quote was marked.
async function redrawChecks(page, chosen) {
  const last = [...chosen].reverse().find(item => item.reading?.mode === 'pdf'
    && ['once', 'multi', 'placed'].includes(judgeQuote(item.quote, item.reading).outcome));
  if (!last) return [];
  const doc = last.reading.document;
  const target = ownSearch(last.quote, documentModels(doc), doc.pageCount).pages[0] ?? last.quote.page;
  const steps = [];
  const marked = await page.evaluate(() => document.querySelector('#documentViewer')?.getAttribute('data-marked') || '');
  if (marked !== last.key) {
    await page.locator(`#quotesPanel .quote[data-quote="${String(last.key).replace(/"/g, '\\"')}"]`).click();
    await page.waitForFunction(key => document.querySelector('#documentViewer')?.getAttribute('data-marked') === key, last.key,
      { timeout: UI_TIMEOUT_MS }).catch(() => null);
    await settleViewer(page);
  }
  for (const [action, step] of [['in', 'Zoom in'], ['fit', 'Fit width']]) {
    await readDrawnPage(page, target);
    const before = await page.evaluate(pageScale, target);
    const button = page.locator(`#viewerZoom [data-zoom="${action}"]`);
    try {
      await button.click({ timeout: UI_TIMEOUT_MS });
    } catch (error) {
      steps.push({ step, quote: last.quote, key: last.key, page: target, error: `the viewer's ${step} could not be pressed` });
      break;
    }
    const redrawn = before ? await redrawnPage(page, target, before) : false;
    const reading = await page.evaluate(readViewer);
    if (reading) {
      reading.document = doc;
      reading.pageCheck = last.reading.pageCheck;
      await readPdfPages(page, last.quote, reading);
    }
    steps.push({ step, quote: last.quote, key: last.key, page: target, redrawn, reading });
  }
  return steps;
}

// Chooses every quote in the quotes panel, in order, and reads what the viewer did for each ({quote, key, reading}): in
// a drawn PDF, the walk's own reading of the document (once: `options.bytes` where the caller has the PDF, else the view
// address fetched in the page), every page to judge the quote by and every page it requires drawn, seen as the member
// sees it; in the browser's own viewer, the page its frame opens and whether that frame is a new one; in a text document,
// its text and marks. In a drawn PDF the last quote marked is then judged again after Zoom in and after Fit width
// (chosen.redraws, which quoteMarkChecks judges). A caller that has the document's bytes passes them as options.bytes;
// judgeQuote and quoteMarkChecks need nothing more than what this returns.
async function chooseQuotes(page, enc, options = {}) {
  const served = servedQuotes(enc);
  const buttons = page.locator('#quotesPanel .quote');
  const total = await buttons.count();
  const chosen = [];
  let doc = null;
  for (let index = 0; index < total; index += 1) {
    const button = buttons.nth(index);
    const key = await button.getAttribute('data-quote');
    const quote = served[index] || null;
    const before = await frameState(page);
    await button.click();
    const ready = await page.waitForFunction(wanted => {
      const viewer = document.querySelector('#documentViewer');
      return Boolean(viewer) && (viewer.getAttribute('data-marked') === wanted || viewer.getAttribute('data-mode') === 'frame');
    }, key, { timeout: UI_TIMEOUT_MS }).then(() => true).catch(() => false);
    let reading = ready ? await page.evaluate(readViewer) : null;
    if (reading && reading.mode === 'pdf') {
      await settleViewer(page);
      reading = await page.evaluate(readViewer);
      if (!doc) doc = await documentReading(page, enc, options.bytes || null);
      reading.document = doc;
      reading.pageCheck = pageCheckOf(enc);
      await readPdfPages(page, quote, reading);
    } else if (reading && reading.mode === 'frame') {
      const after = await frameState(page);
      const replaced = before && after ? !(await page.evaluate(([a, b]) => a === b, [before.handle, after.handle])) : null;
      reading.frame = { page: after ? after.page : null, previousPage: before ? before.page : null, replaced };
      await after?.handle.dispose();
    } else if (reading && reading.mode === 'text') {
      reading.text = await page.evaluate(readTextFrame);
    }
    await before?.handle.dispose();
    chosen.push({ quote, key, reading });
  }
  chosen.redraws = doc ? await redrawChecks(page, chosen) : [];
  return chosen;
}

// Whether ``text`` shows ``token`` as a whole word - not inside a longer run of letters and digits: 45385 in
// "45385", never in "453851"; 2 in "2 units", never in "12 units".
function showsToken(text, token) {
  const escaped = String(token).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return new RegExp(`(?:^|[^A-Za-z0-9])${escaped}(?:$|[^A-Za-z0-9])`).test(String(text ?? ''));
}

// The units cell against the units served, which are a whole number as the coding review wrote it (0 included: it
// writes 0 on a code it does not support; FIX-SPEC-2 section 2, read losslessly) or null: a number is shown as that
// number, null as "not given"; '' when the cell shows them.
function unitsProblem(cell, units) {
  if (units === null) return /\bnot given\b/i.test(cell || '') ? '' : `.code-units ${JSON.stringify(cell)} for units not given`;
  if (Number.isInteger(units) && units >= 0) return showsToken(cell, units) ? '' : `.code-units ${JSON.stringify(cell)} for ${units}`;
  return `units ${JSON.stringify(units)} are neither a whole number nor null`;
}

// The modifiers cell against the modifiers served: each served one shown as a word, and no other modifier-shaped word
// (two capital letters or digits); '' when it shows exactly them.
function modifiersProblem(cell, modifiers) {
  const served = (Array.isArray(modifiers) ? modifiers : []).map(String);
  if (cell === null || cell === undefined) return `no .code-modifiers for ${JSON.stringify(served)}`;
  const extra = String(cell).match(/(?<![A-Za-z0-9])[A-Z0-9]{2}(?![A-Za-z0-9])/g) || [];
  for (const modifier of served) {
    const at = extra.indexOf(modifier);
    if (at >= 0) extra.splice(at, 1);
  }
  const missing = served.filter(modifier => !showsToken(cell, modifier));
  return missing.length || extra.length ? `.code-modifiers ${JSON.stringify(cell)} for ${JSON.stringify(served)}` : '';
}

// One code row as the evidence names it: its code, and its line when the round serves lines.
function rowName(code) {
  return typeof code?.line === 'string' ? `${code.code} (${code.line})` : String(code?.code);
}

// The page against the encounter it was served (the DOM contract of section 7), one check per part of the view.
function domChecks(enc, dom, base) {
  const out = [];
  const codes = Array.isArray(enc?.codes) ? enc.codes : [];
  const phase = enc?.progress?.phase;
  out.push(check('dom.progress.phase', dom?.progress?.phase === phase,
    `section.progress-panel[data-phase] is ${JSON.stringify(dom?.progress?.phase ?? null)}; the encounter's phase is ${phase}`));
  const steps = dom?.progress?.steps || [];
  const stepProblems = STEPS.filter(step => steps.filter(item => item.step === step && item.state).length !== 1);
  out.push(check('dom.progress.steps', !!dom?.progress && stepProblems.length === 0, stepProblems.length
    ? `no single .progress-step with a data-state for ${stepProblems.join(', ')}` : 'reading, checking and finished each shown with its state'));
  const rows = dom?.codes || [];
  // a round that serves lines (FIX-SPEC section 1) is drawn row by line: two lines of one code are two rows
  const lined = codes.some(code => typeof code?.line === 'string');
  const shape = (line, code, status) => (lined ? [line ?? null, code, status] : [code, status]);
  const drawn = rows.map(row => shape(row.line, row.code, row.status));
  const served = codes.map(code => shape(code.line, code.code, code.status));
  const order = JSON.stringify(drawn) === JSON.stringify(served);
  out.push(check('dom.codes.rows', order, order ? `${rows.length} code row(s), in order, each with its ${lined ? 'line and ' : ''}status`
    : `rows ${JSON.stringify(drawn)}; served ${JSON.stringify(served)}`));
  const cells = [];
  const badges = [];
  const buttons = [];
  codes.forEach((code, index) => {
    const row = rows[index];
    if (!row || row.code !== code.code || (lined && row.line !== code.line)) return;
    const name = rowName(code);
    if (!showsToken(row.number, code.code)) cells.push(`${name}: .code-number ${JSON.stringify(row.number)}`);
    const units = unitsProblem(row.units, code.units);
    if (units) cells.push(`${name}: ${units}`);
    const modifiers = modifiersProblem(row.modifiers, code.modifiers);
    if (modifiers) cells.push(`${name}: ${modifiers}`);
    if (row.reason === null || (collapse(code.reason) && !row.reason.includes(collapse(code.reason)))) cells.push(`${name}: .code-reason`);
    const second = collapse(code.second_check?.reason);
    if (row.check === null || (second && !row.check.includes(second))) cells.push(`${name}: .code-check`);
    if (!row.quotes) cells.push(`${name}: no .code-quotes`);
    const decided = isObject(code.decision) ? DECISION_WORDS[code.decision.action] : null;
    if (!row.badge) {
      badges.push(`${name}: no .status badge`);
    } else if (decided) {
      if (!row.badge.text.includes(decided)) badges.push(`${name}: the badge reads ${JSON.stringify(row.badge.text)}, not ${decided}`);
    } else if (row.badge.status !== code.status || !row.badge.text.includes(collapse(code.status_label))) {
      badges.push(`${name}: the badge is ${JSON.stringify(row.badge)}; served ${code.status} "${code.status_label}"`);
    }
    const shown = row.buttons.map(button => button.decision);
    if (!sameList(shown, code.allowed_actions) || row.buttons.some(button => button.code !== code.code)) {
      buttons.push(`${name}: buttons [${sorted(shown)}], allowed [${sorted(code.allowed_actions)}]`);
    }
  });
  out.push(check('dom.codes.cells', cells.length === 0, cells.length ? cells.slice(0, 10).join('; ')
    : 'each row shows its number, units, modifiers, reason, second check and quotes'));
  out.push(check('dom.codes.badges', badges.length === 0, badges.length ? badges.slice(0, 10).join('; ')
    : 'each badge states the status served, or the decision made'));
  out.push(check('dom.codes.actions', buttons.length === 0, buttons.length ? buttons.slice(0, 10).join('; ')
    : 'each row offers exactly the actions allowed, and no other'));
  // release 3 (R3-16): the panel lists each diagnosis's quotes too, after the codes'
  const quotedRows = [...codes, ...diagnosesOf(enc).filter(item => collapse(item.code))];
  const quoted = quotedRows.flatMap(code => (Array.isArray(code.quotes) ? code.quotes : []).map(quote => quoteKey(code.code, quote?.page))).sort();
  const listed = (dom?.quotes || []).map(quote => quoteKey(quote.code, quote.page === '' ? null : quote.page)).sort();
  out.push(check('dom.quotes', (quoted.length === 0 || dom?.quotesPanel) && JSON.stringify(quoted) === JSON.stringify(listed),
    `#quotesPanel lists ${listed.length} quote(s); the codes and diagnoses carry ${quoted.length}`));
  const questions = Array.isArray(enc?.questions) ? enc.questions : [];
  const qrows = dom?.questions?.rows || [];
  let questionsOk;
  let questionsWhy;
  if (!questions.length) {
    questionsOk = qrows.length === 0;
    questionsWhy = questionsOk ? 'no question, and no question row' : `${qrows.length} question row(s) for no question`;
  } else {
    const problems = [];
    if (!dom?.questions) problems.push('no section#questionsPanel');
    else if (!collapse(dom.questions.heading).includes(QUESTIONS_HEADING)) problems.push(`its heading is ${JSON.stringify(dom.questions.heading)}`);
    if (JSON.stringify(qrows.map(row => row.id)) !== JSON.stringify(questions.map(item => String(item.id)))) {
      problems.push(`rows ${JSON.stringify(qrows.map(row => row.id))} for questions ${JSON.stringify(questions.map(item => item.id))}`);
    }
    questions.forEach((item, index) => {
      // release 3 (R3-16): a conflict offered as options has no box until "Other" is picked; every other question has one
      const typing = !offersOptions(foundOf(item));
      if (qrows[index] && qrows[index].textarea !== typing) {
        problems.push(typing ? `question ${item.id} has no textarea` : `question ${item.id} offers a textarea before "Other" is picked`);
      }
      if (qrows[index] && collapse(item.text) && !qrows[index].text.includes(collapse(item.text))) problems.push(`question ${item.id}'s text is not shown`);
    });
    if (dom?.questions && !dom.questions.send) problems.push('no #sendAnswers');
    questionsOk = problems.length === 0;
    questionsWhy = questionsOk ? `${questions.length} question(s), each with its textarea (a conflict's options in its place), and #sendAnswers` : problems.join('; ');
  }
  out.push(check('dom.questions', questionsOk, questionsWhy));
  const notes = (Array.isArray(enc?.notes) ? enc.notes : []).map(note => collapse(typeof note === 'string' ? note : note?.text)).filter(Boolean);
  const unshown = notes.filter(note => !(dom?.notes || '').includes(note));
  out.push(check('dom.notes', unshown.length === 0, unshown.length ? `${unshown.length} documentation note(s) not shown in section#notesPanel`
    : `${notes.length} documentation note(s) shown`));
  const documentPart = enc?.document || {};
  out.push(check('dom.viewer', !!dom?.viewer && sameTarget(dom.viewer.view, documentPart.view_url, base)
    && sameTarget(dom.viewer.original, documentPart.original_url, base),
  `#documentViewer views ${JSON.stringify(dom?.viewer?.view ?? null)} and "Download original" ${JSON.stringify(dom?.viewer?.original ?? null)}; served ${documentPart.view_url} and ${documentPart.original_url}`));
  if (enc?.readiness?.draft === true) out.push(check('dom.export', !!dom?.exportButton, 'the export button is offered while a draft can be made'));
  out.push(...release3DomChecks(enc, dom));
  // release 3.1 (R4-7; regress-2): the footer under the document's view prints the AMA's line as studio/ama.py writes it
  const footed = dom?.amaLine === amaLine();
  out.push(check('ama.page', footed, footed ? 'the footer prints the AMA\'s line as studio/ama.py writes it'
    : (dom?.amaLine ? 'the footer\'s line is not the AMA\'s line as studio/ama.py writes it' : 'the footer prints no AMA line')));
  return out;
}

// A pointer as a code row shows it (R3-16): the diagnosis's letter (its line from the 13th on) and code, or the line it
// names when it names no diagnosis.
function pointerText(pointer) {
  return collapse(pointer?.code) ? `${collapse(pointer.letter) || collapse(pointer.line)} ${collapse(pointer.code)}`
    : `${collapse(pointer?.line)} names no diagnosis`;
}

// The release-3 parts of the page against the encounter it was served (R3-16; D-X-73, D-X-74, D-X-76): the diagnoses
// section outside ol#codesList, each diagnosis's cells, each code row's pointers and ICD-10-CM fact, each question's
// found answer with nothing picked and no box filled, the earlier answers, the date of service and the automatic
// round's banner. Each holds vacuously on an encounter with none of them (flags off: release 2's page).
function release3DomChecks(enc, dom) {
  const out = [];
  const diagnoses = diagnosesOf(enc).filter(item => collapse(item.code));
  const rows = dom?.diagnoses?.rows || [];
  const inCodes = (dom?.codes || []).filter(row => DIAGNOSIS_LINE.test(String(row.line ?? '')));
  const drawn = rows.map(row => [row.line ?? null, row.code, row.status]);
  const served = diagnoses.map(item => [item.line ?? null, item.code, item.status]);
  const listed = diagnoses.length ? Boolean(dom?.diagnoses) && JSON.stringify(drawn) === JSON.stringify(served) : !dom?.diagnoses;
  out.push(check('dom.diagnoses', inCodes.length === 0 && listed, inCodes.length
    ? `${inCodes.length} diagnosis row(s) drawn inside ol#codesList` : listed
      ? (diagnoses.length ? `${DIAGNOSES_SECTION} lists the ${diagnoses.length} diagnosis(es) in order, each with its line and status, outside ol#codesList`
        : `no diagnosis is served and no ${DIAGNOSES_SECTION} is drawn`)
      : `${DIAGNOSES_SECTION} rows ${JSON.stringify(drawn)}; served ${JSON.stringify(served)}`));
  const cells = [];
  diagnoses.forEach((item, index) => {
    const row = rows[index];
    if (!row || row.code !== item.code || row.line !== item.line) return;
    const name = `${item.line} ${item.code}`;
    const number = row.number || '';
    if (!showsToken(number, item.code) || (item.letter && !number.startsWith(`${item.letter} `))) cells.push(`${name}: .code-number ${JSON.stringify(row.number)}`);
    if (collapse(item.title) && !(row.units || '').includes(collapse(item.title))) cells.push(`${name}: its official title is not shown`);
    const note = collapse(item.reference?.text);
    if (note && !(row.note || '').includes(note)) cells.push(`${name}: the official list's note is not shown`);
    if (row.reason === null || (collapse(item.reason) && !row.reason.includes(collapse(item.reason)))) cells.push(`${name}: .code-reason`);
    const decided = isObject(item.decision) ? DECISION_WORDS[item.decision.action] : null;
    if (!row.badge) {
      cells.push(`${name}: no .status badge`);
    } else if (decided ? !row.badge.text.includes(decided)
      : row.badge.status !== item.status || !row.badge.text.includes(collapse(item.status_label))) {
      cells.push(`${name}: the badge reads ${JSON.stringify(row.badge.text)}`);
    }
    const shown = row.buttons.map(button => button.decision);
    if (!sameList(shown, item.allowed_actions) || row.buttons.some(button => button.code !== item.code || button.line !== item.line)) {
      cells.push(`${name}: buttons [${sorted(shown)}], allowed [${sorted(item.allowed_actions)}]`);
    }
  });
  out.push(check('dom.diagnoses.cells', cells.length === 0, cells.length ? cells.slice(0, 10).join('; ')
    : 'each diagnosis shows its letter and code, its title, the official list\'s note, its reason, its badge and exactly its actions'));
  const pointers = [];
  (Array.isArray(enc?.codes) ? enc.codes : []).forEach((code, index) => {
    const row = (dom?.codes || [])[index];
    if (!row || row.code !== code.code) return;
    const mine = (Array.isArray(code.diagnoses) ? code.diagnoses : []).filter(isObject);
    const theirs = (Array.isArray(code.second_check_diagnoses) ? code.second_check_diagnoses : []).filter(isObject);
    const want = [...(mine.length ? [`Diagnoses: ${mine.map(pointerText).join(' · ')}`] : []),
      ...(theirs.length ? [`Second check suggests: ${theirs.map(pointerText).join(' · ')}`] : [])];
    if (JSON.stringify((row.pointers || []).map(collapse)) !== JSON.stringify(want)) {
      pointers.push(`${rowName(code)}: shows ${JSON.stringify(row.pointers || [])}, served ${JSON.stringify(want)}`);
    }
    const fact = collapse(code.reference?.text);
    if (fact && !(row.hints || []).some(hint => hint.includes(fact))) pointers.push(`${rowName(code)}: the line's ICD-10-CM fact is not shown`);
  });
  out.push(check('dom.pointers', pointers.length === 0, pointers.length ? pointers.slice(0, 8).join('; ')
    : 'each code row shows its diagnoses as served (and the second check\'s where they differ), and its ICD-10-CM fact'));
  const found = [];
  const qrows = dom?.questions?.rows || [];
  (Array.isArray(enc?.questions) ? enc.questions : []).forEach((question, index) => {
    const row = qrows[index];
    if (!row || row.id !== String(question.id)) return;
    const own = foundOf(question);
    const shown = row.found || {};
    const where = `question ${question.id}`;
    if (!own) {
      if (shown.box || shown.none) found.push(`${where}: a found answer is shown where none is served`);
    } else if (own.state === 'not_found') {
      if (collapse(shown.none) !== NOT_FOUND_TEXT) found.push(`${where}: "${NOT_FOUND_TEXT}" is not shown`);
    } else if (own.state === 'found') {
      const quotes = Array.isArray(own.quotes) ? own.quotes : [];
      if (!shown.box || collapse(shown.label) !== FOUND_LABEL) found.push(`${where}: not labelled "${FOUND_LABEL}"`);
      if (shown.passages !== quotes.length) found.push(`${where}: ${shown.passages} passage(s) shown for ${quotes.length}`);
      if (collapse(own.reading) && collapse(shown.reading) !== collapse(`${READ_AS} ${own.reading}`)) {
        found.push(`${where}: the reading is not shown under its own label`);
      }
      const picks = (shown.picks || []).map(item => item.pick).sort();
      if (JSON.stringify(picks) !== JSON.stringify(['reject', 'use'])) found.push(`${where}: picks [${picks}], not Use and Not right`);
      if ((shown.picks || []).some(item => item.pressed !== 'false')) found.push(`${where}: a pick is pressed before he clicked it (D-F-35)`);
    } else if (offersOptions(own)) {
      const values = (shown.choices || []).map(item => item.value);
      const want = [...own.options.map((_, at) => `option:${at}`), NOT_DOCUMENTED, 'other'];
      if (JSON.stringify(values) !== JSON.stringify(want)) found.push(`${where}: options ${JSON.stringify(values)}, not ${JSON.stringify(want)}`);
      if ((shown.choices || []).some(item => item.checked)) found.push(`${where}: an option is checked before he chose (D-F-33)`);
    } else if (shown.passages !== (Array.isArray(own.quotes) ? own.quotes.length : 0) || (shown.choices || []).length) {
      found.push(`${where}: a conflict's passages are not shown as help, or are offered as options`);
    }
    if (row.textarea && row.draft) found.push(`${where}: his answer box is filled before he typed (AHIMA 2026 p.27)`);
  });
  out.push(check('dom.found', found.length === 0, found.length ? found.slice(0, 8).join('; ')
    : 'each found answer in its state, nothing picked or checked for him and no box filled'));
  const answers = [];
  const items = dom?.answers || [];
  const listedAnswers = (Array.isArray(enc?.answers) ? enc.answers : []).filter(item => collapse(item?.question) || collapse(item?.answer));
  const editable = enc?.permissions?.can_review === true && enc?.progress?.busy !== true;
  listedAnswers.forEach((item, index) => {
    const shown = items[index];
    const where = `earlier answer ${index + 1}`;
    if (!shown) return;
    if (collapse(item.question) && shown.question !== collapse(item.question)) answers.push(`${where}: its question is not shown`);
    if (item.kind === 'found' && UUID_TEXT.test(String(item.id ?? ''))) {
      const withdrawn = (item.withdrawn ?? null) !== null;
      const can = editable && item.can_change === true;
      if (shown.label !== FOUND_LABEL) answers.push(`${where}: not labelled "${FOUND_LABEL}"`);
      if (shown.passages !== (Array.isArray(item.quotes) ? item.quotes.length : 0)) answers.push(`${where}: its passages are not shown`);
      if (collapse(item.reading) && shown.reading !== collapse(`${READ_AS} ${item.reading}`)) answers.push(`${where}: the reading is not shown under its own label`);
      if (withdrawn !== Boolean(shown.withdrawn) || (withdrawn && !WITHDRAWN_SENTENCE.test(shown.withdrawn))) {
        answers.push(`${where}: the withdrawal is ${withdrawn ? 'not said' : 'said of an answer in force'}`);
      }
      if ((shown.change === item.id) !== can) answers.push(`${where}: Change ${can ? 'is not offered' : 'is offered'}`);
      if ((shown.reject === item.id) !== (can && !withdrawn)) answers.push(`${where}: Not right ${can && !withdrawn ? 'is not offered' : 'is offered'}`);
    } else if (item.kind === 'chosen' && shown.label !== CHOSEN_LABEL) {
      answers.push(`${where}: not labelled "${CHOSEN_LABEL}"`);
    }
  });
  if (items.length !== listedAnswers.length) answers.push(`${items.length} earlier answer(s) listed for ${listedAnswers.length} served`);
  out.push(check('dom.answers', answers.length === 0, answers.length ? answers.slice(0, 8).join('; ')
    : `${listedAnswers.length} earlier answer(s), a found one with its passages, its reading apart, Change and Not right while it may change`));
  const date = [];
  const corrected = isObject(enc?.service_date_corrected) ? enc.service_date_corrected : null;
  const correctable = enc?.can_correct_date === true && editable;
  if (correctable !== Boolean(dom?.date?.correct)) date.push(`"${CORRECT_DATE}" ${correctable ? 'is not offered' : 'is offered though the date cannot be corrected'}`);
  if (corrected && !(dom?.date?.text || '').includes(`${CORRECTED_BY} ${collapse(corrected.by) || 'CPT Studio'}`)) {
    date.push('the corrected date of service is not shown with who corrected it');
  }
  out.push(check('dom.date', date.length === 0, date.length ? date.join('; ')
    : `the date of service: ${corrected ? 'its correction shown with who made it' : 'no correction'}${correctable ? `, "${CORRECT_DATE}" offered` : ''}`));
  // the automatic round's banner names the round's own count, round.found_used (lane U's 0c0e52243, app.js
  // automaticBanner): the answers found in the document it was coded with, a withdrawn one included - never the answers
  // still in force, which a withdrawal after the round lowers
  const used = Number.isInteger(enc?.round?.found_used) ? enc.round.found_used : 0;
  const banner = enc?.round?.automatic === true && used > 0;
  const bannerOk = banner ? (dom?.banner || '').includes(`used ${used} ${used === 1 ? 'answer' : 'answers'} found in the document`) : !dom?.banner;
  out.push(check('dom.banner', bannerOk, bannerOk ? (banner ? `the automatic round's banner names its ${used} answer(s)` : 'no automatic round, no banner')
    : `the banner reads ${JSON.stringify(dom?.banner ?? null)} for ${banner ? `an automatic round that used ${used}` : 'no automatic round'}`));
  return out;
}

// What the evidence keeps of an encounter: no document text, only the shape the walk judged.
function summarize(enc) {
  return {
    state: enc?.state ?? null, phase: enc?.progress?.phase ?? null, round: enc?.round ?? null,
    codes: (enc?.codes || []).map(code => ({ line: code.line ?? null, code: code.code, units: code.units, modifiers: code.modifiers, status: code.status,
      quotes: (code.quotes || []).length, decision: code.decision ? code.decision.action : null, allowed_actions: code.allowed_actions,
      pointers: (Array.isArray(code.diagnoses) ? code.diagnoses : []).map(pointer => pointer?.line ?? null) })),
    questions: (enc?.questions || []).length, answers: (enc?.answers || []).length, notes: (enc?.notes || []).length,
    readiness: enc?.readiness ?? null, reports: (enc?.reports || []).map(r => ({ kind: r.kind, fmt: r.fmt, current: r.current })),
    // release 3 (R3-15): ids, codes, states and kinds - what the export mode compares the practice export with
    diagnoses: diagnosesOf(enc).map(item => ({ line: item.line ?? null, code: item.code, status: item.status,
      note: item.reference?.state ?? null, decision: isObject(item.decision) ? item.decision.action : null })),
    found: (enc?.questions || []).filter(question => foundOf(question))
      .map(question => ({ question: question.id ?? null, found: foundOf(question).id ?? null, state: foundOf(question).state ?? null })),
    answer_kinds: (enc?.answers || []).map(item => ({ kind: item?.kind ?? null, id: item?.id ?? null, withdrawn: (item?.withdrawn ?? null) !== null })),
    date_corrected: isObject(enc?.service_date_corrected),
  };
}

function documentResult(record) {
  const failed = record.checks.filter(item => item.status === 'fail');
  const reasons = failed.map(item => `${item.id}: ${item.reason}`);
  if (record.error) reasons.unshift(`error: ${record.error}`);
  return { result: reasons.length ? 'fail' : 'pass', reasons };
}

// What is wrong with an evidence object's shape (schema cpt-studio-walk-evidence@1): [] when it is whole.
function evidenceProblems(evidence) {
  const problems = [];
  if (!isObject(evidence)) return ['the evidence is not an object'];
  if (evidence.schema !== EVIDENCE_SCHEMA) problems.push(`schema is ${JSON.stringify(evidence.schema)}`);
  for (const key of ['run_id', 'started_at', 'base_url']) if (typeof evidence[key] !== 'string' || !evidence[key]) problems.push(`no ${key}`);
  if (!Array.isArray(evidence.run_checks)) problems.push('run_checks is not a list');
  if (!Array.isArray(evidence.documents)) return [...problems, 'documents is not a list'];
  const statuses = new Set(['pass', 'fail', 'warn', 'skip']);
  evidence.documents.forEach((doc, index) => {
    if (!isObject(doc)) {
      problems.push(`documents[${index}] is not an object`);
      return;
    }
    if (typeof doc.file !== 'string') problems.push(`documents[${index}] names no file`);
    if (!['pass', 'fail'].includes(doc.result)) problems.push(`documents[${index}].result is ${JSON.stringify(doc.result)}`);
    if (!Array.isArray(doc.reasons) || doc.reasons.some(reason => typeof reason !== 'string')) problems.push(`documents[${index}].reasons is not a list of strings`);
    if (!Array.isArray(doc.checks) || doc.checks.some(item => !isObject(item) || typeof item.id !== 'string'
        || !statuses.has(item.status) || typeof item.reason !== 'string')) {
      problems.push(`documents[${index}].checks is not a list of {id, status, reason}`);
    } else if ((doc.result === 'pass') !== (doc.reasons.length === 0)) {
      problems.push(`documents[${index}] says ${doc.result} with ${doc.reasons.length} reason(s)`);
    }
  });
  const summary = evidence.summary;
  if (summary !== null && summary !== undefined) {
    const passed = evidence.documents.filter(doc => doc.result === 'pass').length;
    if (summary.documents !== evidence.documents.length || summary.passed !== passed
        || summary.failed !== evidence.documents.length - passed) {
      problems.push('the summary does not count the documents');
    }
  }
  return problems;
}

// forms (secretForms of every password the run read): the evidence is scrubbed of them, and where a form survives the
// scrub (it spans the JSON's own syntax) nothing that holds it is written (ops/verify_login.py write_evidence).
function writeEvidence(file, evidence, forms = []) {
  let text = `${JSON.stringify(forms.length ? scrubSecret(evidence, forms) : evidence, null, 2)}\n`;
  if (forms.some(form => text.includes(form))) {
    text = `${JSON.stringify({ schema: evidence.schema, run_id: evidence.run_id,
      run_error: 'the evidence would have held a password; it was not written' }, null, 2)}\n`;
  }
  fs.writeFileSync(file, text, { mode: 0o600 });
}

function stopRequested(outDir) {
  return fs.existsSync(path.join(outDir, 'STOP'));
}

// --- release 4: billing (the lead's R4-2, R4-3 and R4-6; lane S0's contract, J1 to J3, D and R) ----------------------

// Whole cents as the page shows money (CB formats the server's figures): '$8.00', '-$8.00', '$2,000.00'.
function dollarsOf(cents) {
  if (!Number.isSafeInteger(cents)) return null;
  const whole = String(Math.floor(Math.abs(cents) / 100)).replace(/\B(?=(\d{3})+$)/g, ',');
  return `${cents < 0 ? '-' : ''}$${whole}.${String(Math.abs(cents) % 100).padStart(2, '0')}`;
}

// Cents as J3's CSV writes an amount (round 2 of lane RL, RL-r2-0-3; lane BS's plain_amount): '-8.00', '0.00' - no
// dollar sign, no separator; null for anything that is not a whole number of cents.
function csvAmountOf(cents) {
  if (!Number.isSafeInteger(cents)) return null;
  return `${cents < 0 ? '-' : ''}${Math.floor(Math.abs(cents) / 100)}.${String(Math.abs(cents) % 100).padStart(2, '0')}`;
}

// What is wrong with J3's data rows (round 2 of lane RL, RL-r2-0-3): each holds the header's six cells, its Amount is
// J3's amount and its Balance after empty (a row on a monthly bill) or J3's amount; [] when nothing is. Rows are named
// by their number, never by what they hold.
function csvRowProblems(rows) {
  const problems = [];
  rows.forEach((row, index) => {
    const at = `row ${index + 1}`;
    if (row.length !== BILLING_CSV_HEADER.length) problems.push(`${at} holds ${row.length} cell(s), not ${BILLING_CSV_HEADER.length}`);
    else if (!BILLING_CSV_AMOUNT.test(row[3])) problems.push(`${at}: its Amount is not J3's -8.00 form`);
    else if (row[5] !== '' && !BILLING_CSV_AMOUNT.test(row[5])) problems.push(`${at}: its Balance after is neither empty nor J3's -8.00 form`);
  });
  return problems;
}

// Whether a CSV cell carries `title` as J3 writes it: the title itself, or - a title J3 neutralises - the title after
// its leading apostrophe.
function csvCellNames(cell, title) {
  const wanted = collapse(title);
  return collapse(cell) === wanted || (BILLING_CSV_FORMULA_LEAD.test(String(title || '')) && collapse(cell) === collapse(`'${title}`));
}

// RFC 4180 rows of a CSV: quoted cells, doubled quotation marks, CR LF or LF (ops/scan_customer.py csv_rows).
function csvRows(text) {
  const rows = [];
  let row = [];
  let cell = '';
  let quoted = false;
  const value = String(text);
  for (let i = 0; i < value.length; i += 1) {
    const ch = value[i];
    if (quoted) {
      if (ch === '"' && value[i + 1] === '"') {
        cell += '"';
        i += 1;
      } else if (ch === '"') {
        quoted = false;
      } else {
        cell += ch;
      }
    } else if (ch === '"') {
      quoted = true;
    } else if (ch === ',') {
      row.push(cell);
      cell = '';
    } else if (ch === '\r' || ch === '\n') {
      if (ch === '\r' && value[i + 1] === '\n') i += 1;
      row.push(cell);
      rows.push(row);
      row = [];
      cell = '';
    } else {
      cell += ch;
    }
  }
  if (cell || row.length) {
    row.push(cell);
    rows.push(row);
  }
  return rows;
}

// The session's billing as the evidence keeps it: figures and fixed words only (J1); null while billing is off.
function billingRecord(session) {
  const block = isObject(session) ? session.billing : undefined;
  if (!isObject(block)) return block === null ? null : { unknown: true };
  const keep = ['method', 'price_cents', 'balance_cents', 'held_cents', 'credit_limit_cents', 'credit_used_cents',
    'available_cents', 'documents_left', 'state', 'paused', 'can_upload', 'can_act'];
  return Object.fromEntries(keep.map(key => [key, block[key] ?? null]));
}

// The walk's practice can upload before anything is uploaded (J1's can_upload, the server's word on whether an upload
// would be admitted now; the page never derives it): billing off is a skip (release 3's uploads, never billed); a
// practice the server would refuse fails, and the walk refuses to upload - fund it first, with the ruled manage
// billing-grant (ops/INSTALL.md, Release 4's billing). Its state is reported, never judged: under record nothing is
// refused for money, so a practice whose figures read paused still uploads. The answers-file mode (--encounter with
// --answers) uploads nothing: its document's round was written done, so contract P1 never refuses its later rounds for
// money, and a practice that cannot upload now is a warning there, never a refusal (round 2 of lane RL, RL-r2-0-1).
function billingFundedChecks(session, mode = 'upload') {
  const block = isObject(session) ? session.billing : undefined;
  if (block === undefined) {
    return [check('billing.funded', false, 'GET /api/session serves no billing key, so whether billing is on is not known')];
  }
  if (block === null) return [skip('billing.funded', 'billing is off (the session\'s billing is null): no upload is billed')];
  const left = Number.isInteger(block.documents_left) ? `, ${block.documents_left} document(s) left` : '';
  const priced = Number.isSafeInteger(block.price_cents) && block.price_cents > 0;
  const ok = block.can_upload === true && priced;
  if (!ok && priced && mode === 'answers-file') {
    return [warn('billing.funded', `the practice cannot upload now (state ${block.state}${block.paused ? `, paused for ${block.paused}` : ''}, can_upload ${block.can_upload}${left}); the answers-file mode uploads nothing, and a document one of whose rounds was written done is never refused for money (contract P1)`)];
  }
  return [check('billing.funded', ok, ok ? `the practice can upload: ${block.method}, ${block.state}${left}, ${dollarsOf(block.price_cents)} a document`
    : `the practice cannot upload (state ${block.state}${block.paused ? `, paused for ${block.paused}` : ''}, can_upload ${block.can_upload}${left}): fund it with manage billing-grant before the walk`)];
}

// GET /api/billing (J2): while billing is off, 404 {"error": "Not found."}; while on, the contract's billing answer for
// the session's own practice.
function billingApiChecks(session, answer) {
  const block = isObject(session) ? session.billing : undefined;
  if (block === undefined) return [check('billing.api', false, 'the session serves no billing key, so GET /api/billing was not judged')];
  if (block === null) {
    const off = answer?.status === 404 && JSON.stringify(answer?.json) === JSON.stringify(BILLING_OFF);
    return [check('billing.api', off, off ? 'billing is off: GET /api/billing answers 404 {"error": "Not found."}'
      : `billing is off and GET /api/billing answered ${answer?.status} ${JSON.stringify(answer?.json)?.slice(0, 120)}`)];
  }
  const problems = answer?.status === 200 ? shapeProblems(answer.json, contract().billing) : [`HTTP ${answer?.status}`];
  if (answer?.status === 200 && answer.json?.workspace !== session.workspace?.id) {
    problems.push(`it reads the practice ${JSON.stringify(answer.json?.workspace)}, not the session's`);
  }
  return [check('billing.api', problems.length === 0, problems.length ? `GET /api/billing: ${describeProblems(problems)}`
    : `GET /api/billing holds to customer-contract.json: ${answer.json.ledger.length} ledger row(s) on its first page`)];
}

// GET /api/billing/activity.csv (J3): while billing is off, 404; while on, a CSV download - text/csv,
// cpt-studio-billing-<day>.csv - under the contract's header row, never Credit or Debit, each row J3's six cells with
// its amounts as J3 writes them (round 2 of lane RL, RL-r2-0-3: the header alone was read).
function billingCsvChecks(session, answer) {
  const block = isObject(session) ? session.billing : undefined;
  if (block === undefined) return [check('billing.csv', false, 'the session serves no billing key, so the activity CSV was not judged')];
  if (block === null) {
    return [check('billing.csv', answer?.status === 404, `billing is off: GET /api/billing/activity.csv answered ${answer?.status}`)];
  }
  const problems = answer?.status === 200 ? [] : [`HTTP ${answer?.status}`];
  if (answer?.status === 200) {
    if (String(answer.type || '').split(';')[0].trim().toLowerCase() !== 'text/csv') problems.push(`served as ${JSON.stringify(answer.type)}`);
    if (!BILLING_CSV_NAME.test(String(answer.disposition || ''))) problems.push(`named ${JSON.stringify(answer.disposition)}`);
    const rows = csvRows(answer.text);
    const header = rows[0] || [];
    if (!sameList(header, BILLING_CSV_HEADER)) problems.push(`its header row is ${JSON.stringify(header)}`);
    else {
      const wrong = csvRowProblems(rows.slice(1));
      if (wrong.length) problems.push(`${wrong.length} row(s) not as J3 writes them: ${wrong.slice(0, 3).join('; ')}${wrong.length > 3 ? '; ...' : ''}`);
    }
  }
  return [check('billing.csv', problems.length === 0, problems.length ? `GET /api/billing/activity.csv: ${problems.join('; ')}`
    : `GET /api/billing/activity.csv: a CSV of ${Math.max(csvRows(answer.text).length - 1, 0)} row(s) under the contract's header, each as J3 writes it`)];
}

// Release 4 (round 2 of lane RL, RL-r2-0-3; J3): the activity CSV read again once the document's first round settled,
// against the read made right before its upload - J3's whole (billingCsvChecks), exactly one 'Document' row more under
// the document's title when that round was written done and none otherwise, and its Amount minus the price stored at
// the upload as J3 writes it ('-8.00'; the CSV is newest first, so the first such row is this one). The rows are told
// apart by that count, never by the title alone - an earlier walk's document of the same title keeps its rows - nor by
// When.
function billingCsvChargeChecks(session, before, after, enc, priceCents, done) {
  const problems = billingCsvChecks(session, after).filter(item => item.status === 'fail').map(item => item.reason);
  if (before?.status !== 200 || typeof before?.text !== 'string') {
    problems.push(`the CSV read before the upload answered ${before?.status ?? (before?.error ? `nothing (${before.error})` : 'nothing')}`);
  }
  const want = csvAmountOf(-priceCents);
  if (!problems.length) {
    const named = text => csvRows(text).slice(1).filter(row => row[1] === 'Document' && csvCellNames(row[2], enc.title));
    const added = named(after.text).length - named(before.text).length;
    if (added !== (done ? 1 : 0)) {
      problems.push(`${added} 'Document' row(s) under the document's title were added by its upload, not ${done ? 'one' : 'none'}`);
    } else if (done && named(after.text)[0][3] !== want) {
      problems.push(`its row's Amount is not ${want === null ? 'minus the price' : want}`);
    }
  }
  return [check('billing.csv.charge', problems.length === 0, problems.length ? `the activity CSV after the document: ${problems.join('; ')}`
    : done ? `the activity CSV lists the document's charge once, ${want}` : 'the activity CSV lists no charge of the document: no round of it was written done')];
}

// The upload dialog's price line (#uploadPrice, CB's slot in CU's dialog; CONTRACT D): while billing is on, it names
// the price of one document as the page shows money; while off, it is empty (or the slot is not drawn).
function priceLineChecks(session, line) {
  const block = isObject(session) ? session.billing : undefined;
  const shown = collapse(line ?? '');
  if (!isObject(block)) {
    return [check('billing.price_line', block === null && shown === '', block === null ? (shown === '' ? 'billing is off: the upload dialog shows no price'
      : `billing is off and the upload dialog shows a price line: ${JSON.stringify(shown.slice(0, 120))}`) : 'the session serves no billing key')];
  }
  const price = dollarsOf(block.price_cents);
  const ok = shown !== '' && price !== null && shown.includes(price);
  return [check('billing.price_line', ok, ok ? `the upload dialog names the price, ${price}` : `the upload dialog's #uploadPrice reads ${JSON.stringify(shown.slice(0, 160))}, which does not name ${price}`)];
}

// A document's rows of the practice's ledger (J2's first page), once its first round has settled (the lead's R4-2):
// a round written done charges the document once - one 'document_charge' row of minus the price stored at its upload,
// naming the document by its title - and writes no 'not_charged' row; a round that failed or was stopped charges
// nothing and writes one 'not_charged' row. `phase` is the round's settled phase.
function chargeProblems(ledger, enc, priceCents, phase) {
  if (!Array.isArray(ledger)) return ['GET /api/billing served no ledger'];
  const rows = ledger.filter(row => isObject(row) && isObject(row.document) && row.document.id === enc.id);
  const charges = rows.filter(row => row.kind === 'document_charge');
  const unpaid = rows.filter(row => row.kind === 'not_charged');
  const problems = [];
  if (phase === 'done') {
    if (charges.length !== 1) problems.push(`${charges.length} charge row(s) name the document, not one`);
    for (const row of charges) {
      if (row.amount_cents !== -priceCents) problems.push(`its charge is ${row.amount_cents} cents, not ${-priceCents}`);
      if (row.text !== 'Document') problems.push(`its charge reads ${JSON.stringify(row.text)}, not "Document"`);
      if (collapse(row.document.title) !== collapse(enc.title)) problems.push(`its charge names ${JSON.stringify(row.document.title)}, not the document's title`);
    }
    if (unpaid.length) problems.push(`${unpaid.length} not-charged row(s) name a document whose first round was written done`);
  } else {
    if (charges.length) problems.push(`${charges.length} charge row(s) name a document no round of which was written done`);
    if (unpaid.length !== 1) problems.push(`${unpaid.length} not-charged row(s) name the document whose round ${phase === 'failed' ? 'failed' : 'was stopped'}, not one`);
  }
  const other = rows.filter(row => !['document_charge', 'not_charged', 'refund'].includes(row.kind));
  if (other.length) problems.push(`rows of kinds ${[...new Set(other.map(row => row.kind))].join(', ')} name the document`);
  return problems;
}

// The Billing view as the page draws it (#billing; CONTRACT D: the menu entry "Billing" for every role, the sidebar's
// #billingLine, the view CB draws in the page's main region). While billing is on: the menu entry, a line in the
// sidebar, and the view listing the document by its own row (J2's ledger, the server's figures) - a link to the
// document's page, #doc/<id>, that is seen and reads its title (`view.row`, readBillingDom given the document's id;
// round 3 of lane RL, RL-r3-0-1: by its title alone, a row of an earlier document of the same title - every install's
// walk uploads the same synthetic files - listed it). While off (G1): the sidebar line is empty, or its slot not drawn,
// as the upload dialog's price line is (priceLineChecks; round 1, RL-r1-0-6: it was skipped, so money drawn in the
// sidebar of a page that bills nothing passed).
function billingViewChecks(session, view, enc) {
  const block = isObject(session) ? session.billing : undefined;
  if (block === null) {
    const shown = collapse(view?.line ?? '');
    return [check('billing.view', shown === '', shown === '' ? 'billing is off: the sidebar shows no billing line'
      : `billing is off and the sidebar's #billingLine reads ${JSON.stringify(shown.slice(0, 120))}`)];
  }
  if (!isObject(block)) return [check('billing.view', false, 'the session serves no billing key')];
  const problems = [];
  if (!view?.menu) problems.push('no menu entry "Billing" links to #billing');
  if (!collapse(view?.line ?? '')) problems.push('#billingLine is empty');
  const text = collapse(view?.text ?? '');
  // round 1, RL-r1-0-2: the view's own root (#billing in #main, CONTRACT D) not drawn means the route fell back to
  // another view - which may name the document too (the Overview's newest list), so it is never read as the Billing view
  if (view && view.text === null) problems.push('#billing drew no Billing view (#billing in #main): the route fell back');
  else if (!text) problems.push('the Billing view drew nothing');
  else if (enc && collapse(view?.row ?? '') !== collapse(enc.title)) {
    problems.push(`the Billing view does not list the document: ${view?.row === null || view?.row === undefined ? 'it draws no row linking to it'
      : view.row === '' ? 'its row linking to it is not seen, or reads nothing' : 'its row linking to it does not read its title'}`);
  }
  return [check('billing.view', problems.length === 0, problems.length ? problems.join('; ')
    : `the menu's Billing entry, the sidebar line and the Billing view${enc ? ` listing the document (${enc.title})` : ''}`)];
}

// --- browser steps -----------------------------------------------------------------------------------------------------

// Runs in the page: every text node and the wording attributes of every element (scripts, styles and templates aside;
// the CSRF field's token is no wording), for the negative scan. The PDF viewer's text layers (.pdf-text) are aside too:
// they hold the document's own text, which the PDF library put there, as the framed viewer's content was never read -
// the original is the customer's own document; the viewer's note and labels around them are read.
function collectDomStrings() {
  const out = [];
  const keep = /^(?:aria-[\w-]+|data-[\w-]+|title|alt|placeholder|value|label|href|src|action|download|content)$/i;
  const ignore = el => Boolean(el && el.closest && el.closest('script, style, template, noscript, #documentViewer .pdf-text'));
  const csrf = el => el.getAttribute && el.getAttribute('name') === 'csrfmiddlewaretoken';
  const describe = el => `${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}`;
  const walker = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
  for (let node = walker.currentNode; node; node = walker.nextNode()) {
    if (node.nodeType === Node.TEXT_NODE) {
      const parent = node.parentElement;
      if (node.nodeValue && node.nodeValue.trim() && parent && !ignore(parent)) out.push([`text ${describe(parent)}`, node.nodeValue]);
    } else if (node.nodeType === Node.ELEMENT_NODE && !ignore(node) && !csrf(node)) {
      const secret = node.tagName === 'INPUT' && String(node.type).toLowerCase() === 'password';  // never read a password
      for (const attribute of Array.from(node.attributes)) {
        if (keep.test(attribute.name) && !(secret && attribute.name.toLowerCase() === 'value')) {
          out.push([`attr ${describe(node)}@${attribute.name}`, attribute.value]);
        }
      }
      if (/^(?:INPUT|TEXTAREA|SELECT)$/.test(node.tagName) && node.type !== 'hidden' && node.type !== 'password' && node.value) {
        out.push([`value ${describe(node)}`, String(node.value)]);
      }
    }
    if (out.length >= 20000) break;
  }
  out.push(['title', document.title]);
  return out;
}

function measureViewport() {
  const doc = document.documentElement;
  window.scrollTo(0, 0);
  return { width: window.innerWidth, client_width: doc.clientWidth,
    scroll_width: Math.max(doc.scrollWidth, document.body ? document.body.scrollWidth : 0) };
}

// Every open dialog closed (Escape closes a modal dialog), at most three, so the next step meets the page itself.
async function closeDialogs(page) {
  for (let i = 0; i < 3; i += 1) {
    const open = await page.locator('dialog[open]').count().catch(() => 0);
    if (!open) return;
    await page.keyboard.press('Escape').catch(() => {});
  }
}

async function signIn(page, base, creds) {
  await page.goto(`${base}/login/`, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.fill('input[name="username"]', creds.username);
  await page.fill('input[name="password"]', creds.password);
  await page.click('form.login-form button[type="submit"]');
  const outcome = await Promise.race([
    page.waitForURL(url => !new URL(url).pathname.startsWith('/login'), { timeout: UI_TIMEOUT_MS }).then(() => 'in'),
    page.locator('.form-error').first().waitFor({ state: 'visible', timeout: UI_TIMEOUT_MS }).then(() => 'refused'),
  ]).catch(() => 'timeout');
  if (outcome !== 'in') throw new Error('sign-in failed: still on the sign-in page');
  return pathnameOf(page.url());
}

// The customer API, as the page calls it (the client header names the current page build); each body is scanned.
async function getJson(page, ctx, where) {
  const response = await page.request.get(`${ctx.base}${where}`, { headers: { Accept: 'application/json', ...CLIENT_HEADERS }, timeout: UI_TIMEOUT_MS, maxRedirects: 0 });
  const body = await response.text();
  let json = null;
  try {
    json = JSON.parse(body);
  } catch {
    json = null;
  }
  remember(ctx, `GET ${where}`, response.headers(), json, body, response.status());
  if (ctx.scan) etagHits(response.headers(), `GET ${where}`, ctx.hits.header);
  return { status: response.status(), json };
}

// One customer API answer, scanned: its quotes are the document's (set aside), then its body and headers; an answer
// of the session, list or encounter route (200) is held to customer-contract.json too, its differences gathered.
function remember(ctx, where, headers, json, body, status = 200) {
  if (!ctx.scan) return;
  if (json !== null) {
    addQuotes(ctx.scan, json);
    scanJson(json, ctx.scan, where, ctx.hits.json);
    const schema = status === 200 ? contractFor(where) : null;
    if (schema && ctx.contract) {
      for (const problem of shapeProblems(json, contract()[schema])) ctx.contract.add(`${where.replace(/[0-9a-f-]{36}/g, '<id>')} ${problem}`);
    }
  } else if (body) {
    scanText(body.slice(0, 200000), ctx.scan, 'json', where, ctx.hits.json);
  }
  scanHeaders(headers, ctx.scan, where, ctx.hits.header);
}

async function captureResponse(response, ctx) {
  const where = pathnameOf(response.url());
  if (!ctx.scan || !where.startsWith('/api/') || !response.url().startsWith(ctx.base)) return;
  etagHits(response.headers(), `${response.request().method()} ${where} (page)`, ctx.hits.header);  // the view's included
  if (/\/download$|\/original$/.test(where)) return;  // a download is scanned as the saved file; an original is the document
  const type = String(response.headers()['content-type'] || '');
  if (!type.includes('json')) return;
  const body = await response.text().catch(() => '');
  let json = null;
  try {
    json = JSON.parse(body);
  } catch {
    json = null;
  }
  remember(ctx, `${response.request().method()} ${where} (page)`, response.headers(), json, body, response.status());
}

// Release 4 (round 4 of lane RL, RL-r4-0-3): every uncaught error the customer page throws, as Playwright reports it
// (pageerror: an exception nothing caught, an unhandled promise rejection among them; never a console message or a
// failed request), from the run's first page, its sign-in, to its last. While billing is off lane CB's billing.js
// draws nothing by design, so a billing.js the browser refused at load (two classic scripts declaring one top-level
// name: "Identifier 'SLOTS' has already been declared", NEEDS.md item 12) draws what a working one draws, and no
// check of the page told them apart - only the error does. Such a script reaches pageerror with an EMPTY stack
// (Playwright 1.59.1, measured), so no error is told apart by its script's address: every one counts, whatever the
// billing mode. Each is kept as {name, message, at}: `at` the stack's first frame, or null.
function watchPageErrors(page) {
  const errors = [];
  page.on('pageerror', error => errors.push({ name: String(error?.name || 'Error'), message: String(error?.message ?? error),
    at: String(error?.stack || '').split('\n')[1]?.trim() || null }));
  return errors;
}

// The run check page.errors: it fails on any uncaught page error (watchPageErrors), naming the first three, each once
// (the data lists up to twenty), and counting them all.
function pageErrorChecks(errors) {
  const listed = [...new Set((errors || []).map(item => `${item.name}: ${item.message.slice(0, 160)}${item.at ? ` (${item.at})` : ''}`))];
  return [check('page.errors', listed.length === 0, listed.length
    ? `the page threw ${errors.length} uncaught error(s): ${listed.slice(0, 3).join('; ')}${listed.length > 3 ? '; ...' : ''}`
    : 'the page threw no uncaught error', listed.length ? { errors: listed.slice(0, 20) } : undefined)];
}

// Release 4: the run's billing reads through the member's session - GET /api/billing and its activity CSV, each naming
// the page build - scanned with the run's context: the JSON's values and keys, every answer header, the CSV whole, and
// the CSV's refusal (billing off's 404 among them) as an API answer is (readBillingCsv; round 4 of lane RL, RL-r4-0-0).
async function readBillingApi(page, ctx, scan) {
  const hits = { json: [], header: [], file: [] };
  const summary = await page.request.get(`${ctx.base}/api/billing`, { headers: { Accept: 'application/json', ...CLIENT_HEADERS },
    maxRedirects: 0, timeout: UI_TIMEOUT_MS });
  const body = await summary.text();
  let json = null;
  try {
    json = JSON.parse(body);
  } catch {
    json = null;
  }
  if (json !== null) scanJson(json, scan, 'GET /api/billing', hits.json);
  else scanText(body.slice(0, 200000), scan, 'json', 'GET /api/billing', hits.json);
  scanHeaders(summary.headers(), scan, 'GET /api/billing', hits.header);
  etagHits(summary.headers(), 'GET /api/billing', hits.header);
  const { hits: found, ...csv } = await readBillingCsv(page, ctx, scan);
  hits.header.push(...found.header);
  hits.file.push(...found.file);
  return { summary: { status: summary.status(), json }, csv, hits };
}

// Release 4: the practice's activity CSV through the member's session, naming the page build, its headers and the file
// scanned; {status, type, disposition, text, hits: {header, file}}. Read for the run (readBillingApi) and, round 2 of
// lane RL (RL-r2-0-3), right before each upload and again once its first round settled (billingCsvChargeChecks). Round 4
// of lane RL (RL-r4-0-0): its body is scanned whatever its status and whatever billing's state - a 200 as the file it
// is, line by line; a refusal (billing off's 404 among them) as an API answer is, on the json surface - its hits kept
// in `file` with the file's, so every check that reads the CSV's hits (scan.billing, scan.billing.later) reads them.
// It was scanned only on a 200, so a leak in billing off's 404 passed where the same body on GET /api/billing failed.
async function readBillingCsv(page, ctx, scan) {
  const hits = { header: [], file: [] };
  const csv = await page.request.get(`${ctx.base}/api/billing/activity.csv`, { headers: { Accept: 'text/csv', ...CLIENT_HEADERS },
    maxRedirects: 0, timeout: UI_TIMEOUT_MS });
  const text = await csv.text();
  scanHeaders(csv.headers(), scan, 'GET /api/billing/activity.csv', hits.header);
  if (csv.status() === 200) scanFile(text, scan, 'billing.csv', hits.file);
  else {
    let refused = null;
    try {
      refused = JSON.parse(text);
    } catch {
      refused = null;
    }
    const where = `GET /api/billing/activity.csv (${csv.status()})`;
    if (refused !== null) scanJson(refused, scan, where, hits.file);
    else scanText(text.slice(0, 200000), scan, 'json', where, hits.file);
  }
  return { status: csv.status(), type: csv.headers()['content-type'] ?? null, disposition: csv.headers()['content-disposition'] ?? null,
    text, hits };
}

// Release 4: the practice's ledger read until the document's rows are there (or CHARGE_WAIT_MS has passed), each read
// scanned and held to the contract as every customer answer is (getJson); {ledger, status, waited_ms}.
async function billingLedgerFor(page, ctx, enc, wanted = rows => rows.length > 0) {
  const started = Date.now();
  for (;;) {
    const answer = await getJson(page, ctx, '/api/billing');
    const ledger = Array.isArray(answer.json?.ledger) ? answer.json.ledger : null;
    const rows = (ledger || []).filter(row => isObject(row?.document) && row.document.id === enc.id);
    if (answer.status !== 200 || wanted(rows) || Date.now() - started > CHARGE_WAIT_MS) {
      return { ledger, status: answer.status, waited_ms: Date.now() - started };
    }
    await stayIfAsked(page, ctx);
    await new Promise(resolve => setTimeout(resolve, POLL_MS));
  }
}

// Release 4 (round 3 of lane RL, RL-r3-0-0; J2): every ledger row that names the document, on every page J2 serves back
// to its upload - the first page, then each later one by its `next` cursor (`?before=<cursor>`) until a page ends on a
// row older than the document's upload or no page follows. J2 is newest first by the row's time, and no row of a
// document is older than its upload (a charge, a not-charged row or a refund is written after a round of it ended), so
// no later page can name it; an upload time that cannot be read stops nothing early. Read again every POLL_MS until
// `wanted(rows)` or `waitMs` has passed; each page scanned and held to the contract as every customer answer is
// (getJson). {rows, status, waited_ms}: status 200, or what stopped the reading - an answer that was not 200 (its
// status), an answer with no ledger, or more than LEDGER_PAGES_MAX pages, which is never read as "no row".
const LEDGER_PAGES_MAX = 100;
async function documentRowsFor(page, ctx, enc, wanted = () => true, waitMs = 0) {
  const started = Date.now();
  const since = Date.parse(enc?.created_at);
  for (;;) {
    const rows = [];
    let status = null;
    let where = '/api/billing';
    for (let pages = 1; status === null; pages += 1) {
      const answer = await getJson(page, ctx, where);
      const ledger = Array.isArray(answer.json?.ledger) ? answer.json.ledger : null;
      if (answer.status !== 200 || ledger === null) {
        status = answer.status !== 200 ? answer.status : 'served no ledger';
        break;
      }
      rows.push(...ledger.filter(row => isObject(row?.document) && row.document.id === enc.id));
      const next = typeof answer.json.next === 'string' && answer.json.next !== '' ? answer.json.next : null;
      if (next === null || (ledger.length > 0 && Date.parse(ledger[ledger.length - 1]?.at) < since)) status = 200;
      else if (pages >= LEDGER_PAGES_MAX) status = `more than ${LEDGER_PAGES_MAX} pages back to the document's upload`;
      else where = `/api/billing?before=${encodeURIComponent(next)}`;
    }
    if (status !== 200 || wanted(rows) || Date.now() - started >= waitMs) return { rows, status, waited_ms: Date.now() - started };
    await stayIfAsked(page, ctx);
    await new Promise(resolve => setTimeout(resolve, POLL_MS));
  }
}

// What a ledger read that did not answer 200 says (billingLedgerFor, documentRowsFor).
function ledgerReadProblem(status) {
  return typeof status === 'number' ? `GET /api/billing answered ${status}` : `GET /api/billing ${status ?? 'answered nothing'}`;
}

// Runs in the page: what the Billing view shows, as a doctor sees it - whether a menu entry "Billing" that is shown links
// to #billing, the sidebar's #billingLine, and the text of the view's own root, #billing in #main (CONTRACT D: the place
// the page draws for registerView('billing'), which CB's view fills) - null when it is not drawn. Never #main's own
// text: a route that fell back fills #main with another view, which may name the document too (round 1, RL-r1-0-2).
// Each is read as rendered (round 1, RL-r1-0-5): '' when drawn but not seen, else its innerText, which leaves out what is
// hidden inside it - textContent reads hidden text, and innerText alone reads an element that is not rendered as its
// textContent. Given a document's `id` (round 3 of lane RL, RL-r3-0-1), also `row`: the document's own row in the view -
// the first link to its page, a[href="#doc/<id>"] inside #main #billing (lane CB's ledger row draws each row's document
// so, with its title as the text; lane RL's NEEDS.md asks the lead to freeze it in CONTRACT D), that is seen, as its
// text; '' when such a link is drawn and none is seen; null when none is drawn - and none ever for an id that is not a
// lower-case UUID, which no selector is built from. Without an id there is no `row`.
//
// SEEN (round 2 of lane RL, RL-r2-0-2; the same block in every reader that runs in the page - readBillingDom,
// readPriceLine, priceLineShown, billingViewDrawn - held identical by a test, because a page function carries nothing
// of this module with it): an element is seen when it is rendered and not hidden (checkVisibility, with the opacity and
// visibility options: its hidden attribute, display:none, visibility:hidden or opacity:0 on it or around it), its text
// is not transparent, and a box of at least 2x2 px is left once every ancestor that clips (overflow hidden or clip) has
// cut it down - an ancestor that scrolls keeps whatever its scrolling can reach, so a line merely scrolled out of a
// dialog's or the sidebar's view is still seen, and no ancestor of a modal dialog (the top layer) clips it - and once
// the page's own extent has: a box placed wholly beyond the page's left or top edge is not seen. checkVisibility()
// alone read every one of opacity:0, the 1x1 clipped pattern, height:0 with overflow hidden, left:-10000px and
// transparent text as shown (round 1's reading). NOT held, by measure: hiding inside a box that is seen (opacity, a
// colour or clip-path on its contents), clip-path or mask on a full-size box, the deprecated clip property on a
// full-size box, text the colour of its background, text moved out of its box (text-indent), a box drawn over it; and,
// failing closed, a box positioned out of a clipping ancestor it does not belong to reads as clipped.
function readBillingDom(id = null) {
  const words = value => String(value || '').replace(/\s+/g, ' ').trim();
  const seen = element => {
    if (!element.checkVisibility({ opacityProperty: true, visibilityProperty: true })) return false;
    if (/^transparent$|^rgba\((?:[^,]+,){3}\s*0(?:\.0+)?\)$|\/\s*0(?:\.0+)?\)$/.test(getComputedStyle(element).color)) return false;
    const own = element.getBoundingClientRect();
    let x = [own.left, own.right];
    let y = [own.top, own.bottom];
    const wide = () => x[1] - x[0] >= 2 && y[1] - y[0] >= 2;
    for (let box = element.parentElement; wide() && box && box !== document.body && box !== document.documentElement; box = box.parentElement) {
      const style = getComputedStyle(box);
      const edge = box.getBoundingClientRect();
      if (/hidden|clip/.test(style.overflowX)) x = [Math.max(x[0], edge.left), Math.min(x[1], edge.right)];
      else if (/auto|scroll/.test(style.overflowX)) {
        x = [Math.max(x[0], edge.left - box.scrollLeft), Math.min(x[1], edge.left - box.scrollLeft + box.scrollWidth)];
        if (wide()) x = [edge.left, edge.right];
      }
      if (/hidden|clip/.test(style.overflowY)) y = [Math.max(y[0], edge.top), Math.min(y[1], edge.bottom)];
      else if (/auto|scroll/.test(style.overflowY)) {
        y = [Math.max(y[0], edge.top - box.scrollTop), Math.min(y[1], edge.top - box.scrollTop + box.scrollHeight)];
        if (wide()) y = [edge.top, edge.bottom];
      }
      if (box.matches(':modal')) break;
    }
    const page = document.documentElement;
    x = [Math.max(x[0], -scrollX), Math.min(x[1], page.scrollWidth - scrollX)];
    y = [Math.max(y[0], -scrollY), Math.min(y[1], page.scrollHeight - scrollY)];
    return wide();
  };
  const shown = element => (element ? (seen(element) ? words(element.innerText) : '') : null);
  const menu = Array.from(document.querySelectorAll('a[href="#billing"]')).some(link => /\bBilling\b/.test(shown(link)));
  const read = { menu, line: shown(document.querySelector('#billingLine')), text: shown(document.querySelector('#main #billing')) };
  if (id === null || id === undefined) return read;
  const links = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(String(id))
    ? Array.from(document.querySelectorAll(`#main #billing a[href="#doc/${id}"]`)) : [];
  const row = links.find(link => seen(link));
  return { ...read, row: links.length ? (row ? words(row.innerText) : '') : null };
}

// Runs in the page: the upload dialog's price line (#uploadPrice, CB's slot in CU's dialog) as the doctor sees it before
// Start - null when it is not drawn, '' when it is drawn but not seen (SEEN, above readBillingDom), else its rendered
// text (innerText: what is hidden inside it - CB's own hidden slot root, a line under visibility:hidden - is left out).
// textContent read a hidden line as naming the price, and innerText alone reads a line that is not rendered as its
// textContent, so neither alone is the reading (round 1, RL-r1-0-5).
function readPriceLine() {
  const seen = element => {
    if (!element.checkVisibility({ opacityProperty: true, visibilityProperty: true })) return false;
    if (/^transparent$|^rgba\((?:[^,]+,){3}\s*0(?:\.0+)?\)$|\/\s*0(?:\.0+)?\)$/.test(getComputedStyle(element).color)) return false;
    const own = element.getBoundingClientRect();
    let x = [own.left, own.right];
    let y = [own.top, own.bottom];
    const wide = () => x[1] - x[0] >= 2 && y[1] - y[0] >= 2;
    for (let box = element.parentElement; wide() && box && box !== document.body && box !== document.documentElement; box = box.parentElement) {
      const style = getComputedStyle(box);
      const edge = box.getBoundingClientRect();
      if (/hidden|clip/.test(style.overflowX)) x = [Math.max(x[0], edge.left), Math.min(x[1], edge.right)];
      else if (/auto|scroll/.test(style.overflowX)) {
        x = [Math.max(x[0], edge.left - box.scrollLeft), Math.min(x[1], edge.left - box.scrollLeft + box.scrollWidth)];
        if (wide()) x = [edge.left, edge.right];
      }
      if (/hidden|clip/.test(style.overflowY)) y = [Math.max(y[0], edge.top), Math.min(y[1], edge.bottom)];
      else if (/auto|scroll/.test(style.overflowY)) {
        y = [Math.max(y[0], edge.top - box.scrollTop), Math.min(y[1], edge.top - box.scrollTop + box.scrollHeight)];
        if (wide()) y = [edge.top, edge.bottom];
      }
      if (box.matches(':modal')) break;
    }
    const page = document.documentElement;
    x = [Math.max(x[0], -scrollX), Math.min(x[1], page.scrollWidth - scrollX)];
    y = [Math.max(y[0], -scrollY), Math.min(y[1], page.scrollHeight - scrollY)];
    return wide();
  };
  const line = document.querySelector('#uploadPrice');
  return line ? (seen(line) ? line.innerText : '') : null;
}

// Runs in the page: whether the price line is drawn, seen (SEEN) and not blank - what the upload step waits for while
// billing is on before it reads the line (round 2 of lane RL, RL-r2-0-2: a dialog's open animation reads opacity 0 at
// its first frame).
function priceLineShown() {
  const seen = element => {
    if (!element.checkVisibility({ opacityProperty: true, visibilityProperty: true })) return false;
    if (/^transparent$|^rgba\((?:[^,]+,){3}\s*0(?:\.0+)?\)$|\/\s*0(?:\.0+)?\)$/.test(getComputedStyle(element).color)) return false;
    const own = element.getBoundingClientRect();
    let x = [own.left, own.right];
    let y = [own.top, own.bottom];
    const wide = () => x[1] - x[0] >= 2 && y[1] - y[0] >= 2;
    for (let box = element.parentElement; wide() && box && box !== document.body && box !== document.documentElement; box = box.parentElement) {
      const style = getComputedStyle(box);
      const edge = box.getBoundingClientRect();
      if (/hidden|clip/.test(style.overflowX)) x = [Math.max(x[0], edge.left), Math.min(x[1], edge.right)];
      else if (/auto|scroll/.test(style.overflowX)) {
        x = [Math.max(x[0], edge.left - box.scrollLeft), Math.min(x[1], edge.left - box.scrollLeft + box.scrollWidth)];
        if (wide()) x = [edge.left, edge.right];
      }
      if (/hidden|clip/.test(style.overflowY)) y = [Math.max(y[0], edge.top), Math.min(y[1], edge.bottom)];
      else if (/auto|scroll/.test(style.overflowY)) {
        y = [Math.max(y[0], edge.top - box.scrollTop), Math.min(y[1], edge.top - box.scrollTop + box.scrollHeight)];
        if (wide()) y = [edge.top, edge.bottom];
      }
      if (box.matches(':modal')) break;
    }
    const page = document.documentElement;
    x = [Math.max(x[0], -scrollX), Math.min(x[1], page.scrollWidth - scrollX)];
    y = [Math.max(y[0], -scrollY), Math.min(y[1], page.scrollHeight - scrollY)];
    return wide();
  };
  const line = document.querySelector('#uploadPrice');
  return Boolean(line && seen(line) && line.innerText.trim() !== '');
}

// Runs in the page: whether the Billing view's own root, #billing in #main, is drawn and seen (round 1, RL-r1-0-2;
// SEEN) - and, given a document's `id`, whether a link to its page inside the root (readBillingDom's `row`) is seen too
// (round 3 of lane RL, RL-r3-0-1; round 2, RL-r2-0-2, waited for the view's text to name the title, which an earlier
// document's row of the same title met at once): what readBillingView waits for; a first view's entrance fade reads
// opacity 0 at its first frame.
function billingViewDrawn(id = null) {
  const seen = element => {
    if (!element.checkVisibility({ opacityProperty: true, visibilityProperty: true })) return false;
    if (/^transparent$|^rgba\((?:[^,]+,){3}\s*0(?:\.0+)?\)$|\/\s*0(?:\.0+)?\)$/.test(getComputedStyle(element).color)) return false;
    const own = element.getBoundingClientRect();
    let x = [own.left, own.right];
    let y = [own.top, own.bottom];
    const wide = () => x[1] - x[0] >= 2 && y[1] - y[0] >= 2;
    for (let box = element.parentElement; wide() && box && box !== document.body && box !== document.documentElement; box = box.parentElement) {
      const style = getComputedStyle(box);
      const edge = box.getBoundingClientRect();
      if (/hidden|clip/.test(style.overflowX)) x = [Math.max(x[0], edge.left), Math.min(x[1], edge.right)];
      else if (/auto|scroll/.test(style.overflowX)) {
        x = [Math.max(x[0], edge.left - box.scrollLeft), Math.min(x[1], edge.left - box.scrollLeft + box.scrollWidth)];
        if (wide()) x = [edge.left, edge.right];
      }
      if (/hidden|clip/.test(style.overflowY)) y = [Math.max(y[0], edge.top), Math.min(y[1], edge.bottom)];
      else if (/auto|scroll/.test(style.overflowY)) {
        y = [Math.max(y[0], edge.top - box.scrollTop), Math.min(y[1], edge.top - box.scrollTop + box.scrollHeight)];
        if (wide()) y = [edge.top, edge.bottom];
      }
      if (box.matches(':modal')) break;
    }
    const page = document.documentElement;
    x = [Math.max(x[0], -scrollX), Math.min(x[1], page.scrollWidth - scrollX)];
    y = [Math.max(y[0], -scrollY), Math.min(y[1], page.scrollHeight - scrollY)];
    return wide();
  };
  const view = document.querySelector('#main #billing');
  if (!(view && seen(view))) return false;
  if (id === null || id === undefined) return true;
  const links = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(String(id))
    ? Array.from(document.querySelectorAll(`#main #billing a[href="#doc/${id}"]`)) : [];
  return links.some(link => seen(link));
}

// Release 4: the Billing view drawn (#billing), its words scanned as every page's are (readDom), waiting for the view's
// own root to be seen (round 2 of lane RL, RL-r2-0-2: an entrance fade starts at opacity 0) - at most VIEW_SEEN_MS, or
// UI_TIMEOUT_MS for the document's own row (its link) to be seen when there is a document to look for (round 3 of lane
// RL, RL-r3-0-1) - then read with the document's id in lower case, as the page links it.
async function readBillingView(page, ctx, enc) {
  const id = enc ? String(enc.id).toLowerCase() : null;
  await page.goto(`${ctx.base}/#billing`, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(billingViewDrawn, id, { timeout: enc ? UI_TIMEOUT_MS : VIEW_SEEN_MS }).catch(() => {});
  await readDom(page, ctx);
  return page.evaluate(readBillingDom, id);
}

// Release 4: each of the page's menu views at 390x844, measured as the walk measures the document's page, its words
// scanned; {view: {client_width, scroll_width}}, and for #billing whether its route drew the view's own root ('drawn':
// a route that fell back would measure another view; round 1, RL-r1-0-2). While billing is off there is no Billing view,
// so #billing is not visited (G1).
async function measureMenuViews(page, ctx) {
  const measured = {};
  await page.setViewportSize(VIEWPORTS.mobile);
  try {
    for (const view of MENU_VIEWS) {
      if (view === '#billing' && !isObject(ctx.session?.billing)) continue;
      await page.goto(`${ctx.base}/${view}`, { waitUntil: 'domcontentloaded' });
      await page.waitForTimeout(500);
      measured[view] = await page.evaluate(measureViewport);
      if (view === '#billing') measured[view].drawn = await page.evaluate(billingViewDrawn);
      await readDom(page, ctx);
    }
  } finally {
    await page.setViewportSize(VIEWPORTS.desktop);
  }
  return measured;
}

// The menu views as measured (measureMenuViews): each with no sideways scroll at 390x844, and #billing drawn by its own
// route - one that fell back fails, never measured as the Billing view (round 1, RL-r1-0-2).
function menuViewsChecks(views) {
  const wrong = Object.entries(isObject(views) ? views : {}).filter(([, size]) => size.drawn === false
    || !(size.scroll_width <= size.client_width + 1))
    .map(([view, size]) => (size.drawn === false ? `${view} drew no view of its own: the route fell back`
      : `${view} is ${size.scroll_width} px wide in a ${size.client_width} px viewport`));
  const named = Object.keys(isObject(views) ? views : {});
  return [check('viewport.390.views', named.length > 0 && wrong.length === 0, wrong.length ? wrong.join('; ')
    : named.length ? `${named.join(', ')}: no sideways scroll at 390x844` : 'no menu view was measured')];
}

async function readDom(page, ctx) {
  for (const [where, value] of await page.evaluate(collectDomStrings)) scanText(value, ctx.scan, 'dom', where, ctx.hits.dom);
  return page.evaluate(readEncounterDom);
}

async function uploadDocument(page, ctx, doc) {
  await page.goto(`${ctx.base}/`, { waitUntil: 'domcontentloaded' });
  await page.locator('[data-action="upload"]:visible').first().click();
  await page.locator('#uploadDialog[open]').waitFor({ state: 'visible', timeout: UI_TIMEOUT_MS });
  await page.setInputFiles('#uploadFile', doc.file);
  await page.fill('#serviceDate', doc.serviceDate);
  await page.selectOption('#insurance', doc.insurance);
  await page.check('#syntheticAttestation');
  // release 4 (CONTRACT D): the dialog's price line, CB's #uploadPrice, read before Start as the doctor sees it
  // (readPriceLine; round 1, RL-r1-0-5) - filled from the session's billing while it is on, given a moment to be drawn
  // and shown, never waited on while billing is off
  if (isObject(ctx.session?.billing)) {
    await page.waitForFunction(priceLineShown, null, { timeout: VIEW_SEEN_MS }).catch(() => {});
  }
  const priceLine = await page.evaluate(readPriceLine);
  const [response] = await Promise.all([
    page.waitForResponse(r => r.request().method() === 'POST' && pathnameOf(r.url()) === '/api/encounters', { timeout: 120000 }),
    page.click('#startReview'),
  ]);
  let json = null;
  try {
    json = await response.json();
  } catch {
    json = null;
  }
  return { status: response.status(), id: typeof json?.id === 'string' ? json.id : null, price_line: priceLine };
}

// Release 1 (B5): polls are not activity, so the page raises #idleDialog after about 13 minutes without input and signs
// the session out at 15 - and a coding wait can be longer. Each poll of a wait answers the dialog when it shows, with
// #idleStay, as a member who is there would; ctx.idleStays counts the answers (the evidence's idle_stays).
async function stayIfAsked(page, ctx) {
  if (!(await page.locator('#idleDialog').isVisible().catch(() => false))) return false;
  await page.locator('#idleStay').click({ timeout: UI_TIMEOUT_MS });
  ctx.idleStays = (ctx.idleStays || 0) + 1;
  return true;
}

// Poll the encounter until its phase settles (done, failed or stopped) - for a round after ``after`` when it is given.
// Release 3: options.onPhase(enc) is awaited at each phase the polls meet first (the answer step's page is read there);
// with options.busyFirst, a settled phase met after a busy one ends the wait too - a round numbered as the one before it
// (the new round's own number is still checked by the caller).
async function waitForRound(page, ctx, id, record, after = null, options = {}) {
  const deadlineAt = Date.now() + ctx.deadlineSeconds * 1000;
  let errors = 0;
  let busySeen = false;
  for (;;) {
    let answer;
    try {
      answer = await getJson(page, ctx, `/api/encounters/${encodeURIComponent(id)}`);
    } catch (error) {
      answer = { status: 0, json: null, error: String(error.message || error) };
    }
    if (answer.status === 200 && isObject(answer.json)) {
      errors = 0;
      const enc = answer.json;
      const phase = enc.progress?.phase;
      if (record.phases[record.phases.length - 1] !== phase) {
        record.phases.push(phase);
        if (options.onPhase) await options.onPhase(enc);
      }
      const number = Number.isInteger(enc.round?.number) ? enc.round.number : null;
      if (!SETTLED_PHASES.has(phase)) busySeen = true;
      const newer = after === null ? !options.busyFirst : number !== null && number > after;
      if (SETTLED_PHASES.has(phase) && (newer || (options.busyFirst && busySeen))) return enc;
    } else if (++errors >= MAX_POLL_ERRORS) {
      throw new Error(`GET /api/encounters/${id} answered ${answer.status || answer.error} ${MAX_POLL_ERRORS} times`);
    }
    if (Date.now() > deadlineAt) throw new Error(`the round did not finish within ${ctx.deadlineSeconds} s (phases ${record.phases.join(' > ')})`);
    await stayIfAsked(page, ctx);  // a wait longer than the page's idle limit (B5)
    await new Promise(resolve => setTimeout(resolve, POLL_MS));
  }
}

// Runs in the page (viewFor): whether it draws what it was served - the progress panel in the phase, the code rows, and,
// where the round has a number, that round in the heading's meta line ("Coding review N", app.js reviewMeta).
function pageDrawsRound([phase, count, round]) {
  const panel = document.querySelector('section.progress-panel');
  if (!panel || panel.getAttribute('data-phase') !== phase) return false;
  if (document.querySelectorAll('ol#codesList > li.code-row').length !== count) return false;
  if (round === null) return true;
  const named = `Coding review ${round}`;
  return [...document.querySelectorAll('.review-meta > span')].some(span => {
    const said = String(span.textContent || '').trim();
    return said === named || said.startsWith(`${named},`);
  });
}

// The encounter view, once it shows the phase, the codes and the round it was served. The page polls on its own while
// a round runs, but a page whose round is done does not see a round it did not start (an automatic round, D-X-72, or the
// preview's /__preview__/automatic): its phase and its codes may match while it still draws the earlier round, and that
// view read as the new round's is stale (test wave 1: B1's dom.answers and dom.banner). So a page already on the
// document that does not draw the served round within ROUND_DRAWN_MS is reloaded once, then waited for as before.
async function viewFor(page, ctx, enc) {
  const hash = `#doc/${enc.id}`;
  const already = page.url().endsWith(hash);
  if (!already) await page.goto(`${ctx.base}/${hash}`, { waitUntil: 'domcontentloaded' });
  const round = Number.isInteger(enc.round?.number) ? enc.round.number : null;
  const drawn = timeout => page.waitForFunction(pageDrawsRound, [enc.progress?.phase, (enc.codes || []).length, round],
    { timeout }).then(() => true, () => false);
  if (already && round !== null && !(await drawn(ROUND_DRAWN_MS))) await page.reload({ waitUntil: 'domcontentloaded' });
  await drawn(90000);
  return readDom(page, ctx);
}

async function answerFirstQuestion(page, ctx, enc) {
  const question = enc.questions[0];
  const id = String(question.id).replace(/"/g, '\\"');
  const row = page.locator(`section#questionsPanel .question-row[data-question="${id}"]`);
  // release 3 (R3-16): a conflict offered as options takes his own words only after "Other"; a found answer he leaves
  // alone is neither used nor rejected (D-F-35), so the walk's typed answer goes alone, as release 2's did
  if (offersOptions(foundOf(question))) await row.locator(`input[data-found-choice="${id}"][value="other"]`).check();
  await row.locator('textarea').fill(WALK_ANSWER);
  const [response] = await Promise.all([
    page.waitForResponse(r => r.request().method() === 'POST' && pathnameOf(r.url()) === `/api/encounters/${enc.id}/answers`, { timeout: 60000 }),
    page.click('#sendAnswers'),
  ]);
  return { status: response.status(), question };
}

// Approves one served code row through the page: its row's Approve button (the row of its line, when the round serves
// lines), then the review dialog as the page draws it - the acknowledgement checkbox (REVIEW_DIALOG.box) ticked inside
// its label (REVIEW_DIALOG.label, which shows the acknowledgement), the walk's note, Save. {status, shown, kind, body}:
// the decision POST's status, the label's text, the box's input type and the JSON the page posted.
async function approve(page, ctx, enc, code, list = 'ol#codesList >') {
  const selector = value => String(value).replace(/"/g, '\\"');
  // ``list`` is where the row is drawn: the codes' list, or (release 3) the diagnoses' section (approveDiagnosis)
  const row = typeof code.line === 'string'
    ? `${list} li.code-row[data-line="${selector(code.line)}"]`
    : `${list} li.code-row[data-code="${selector(code.code)}"]`;
  await page.locator(`${row} button[data-decision="approve"][data-code="${selector(code.code)}"]`).click();
  await page.locator(`${REVIEW_DIALOG.dialog}[open]`).waitFor({ state: 'visible', timeout: UI_TIMEOUT_MS });
  const box = page.locator(`${REVIEW_DIALOG.dialog} ${REVIEW_DIALOG.box}`);
  const kind = await box.evaluate(el => (el.tagName === 'INPUT' ? el.type : el.tagName.toLowerCase()));
  if (kind !== 'checkbox') throw new Error(`${REVIEW_DIALOG.box} is ${kind}, not the acknowledgement checkbox the page draws`);
  const shown = collapse(await page.locator(`${REVIEW_DIALOG.dialog} ${REVIEW_DIALOG.label}`).textContent());
  await box.check();
  await page.fill(REVIEW_DIALOG.note, WALK_NOTE);
  const [response] = await Promise.all([
    page.waitForResponse(r => r.request().method() === 'POST' && pathnameOf(r.url()) === `/api/encounters/${enc.id}/decisions`, { timeout: 60000 }),
    page.click(REVIEW_DIALOG.save),
  ]);
  let body = null;
  try {
    body = response.request().postDataJSON();
  } catch {
    body = null;
  }
  return { status: response.status(), shown, kind, body };
}

// The served code row ``wanted`` names in ``codes``: by its line when the round serves lines (FIX-SPEC section 1),
// else by its code.
function servedRow(codes, wanted) {
  const list = Array.isArray(codes) ? codes : [];
  return typeof wanted?.line === 'string' ? list.find(code => code?.line === wanted.line) : list.find(code => code?.code === wanted?.code);
}

// What is wrong with the JSON the page posted to approve ``code`` of ``enc`` (FIX-SPEC section 1: the round number
// shown, the line, its code, the action and the session's acknowledgement exactly); [] when nothing is.
function decisionRequestProblems(body, enc, code, acknowledgement) {
  if (!isObject(body)) return ['the page posted no JSON object'];
  const problems = [];
  if (body.action !== 'approve') problems.push(`action ${JSON.stringify(body.action)}, not "approve"`);
  if (body.code !== code?.code) problems.push(`code ${JSON.stringify(body.code)}, not ${JSON.stringify(code?.code)}`);
  if (typeof code?.line !== 'string') problems.push(`the served row of ${code?.code} names no line`);
  else if (body.line !== code.line) problems.push(`line ${JSON.stringify(body.line)}, not ${JSON.stringify(code.line)}`);
  if (!Number.isInteger(enc?.round?.number) || body.round !== enc.round.number) {
    problems.push(`round ${JSON.stringify(body.round)}, not the round shown (${JSON.stringify(enc?.round?.number ?? null)})`);
  }
  if (body.acknowledgement !== acknowledgement) problems.push('the acknowledgement is not the session\'s, exactly');
  return problems;
}

// What is wrong after one approval of ``code`` (``before`` and ``after``: the encounter read before and after it): that
// row decided approve and offering only the undo, on the same round, the approved export offered - and no other row's
// decision changed (two lines of one code are two decisions); [] when nothing is.
function approvalProblems(before, after, code) {
  const problems = [];
  const decided = servedRow(after?.codes, code);
  if (decided?.decision?.action !== 'approve') problems.push(`${rowName(code)}: decision ${JSON.stringify(decided?.decision?.action ?? null)}`);
  if (!sameList(decided?.allowed_actions, ['revoke'])) problems.push(`${rowName(code)}: actions [${sorted(decided?.allowed_actions)}]`);
  if (after?.round?.number !== before?.round?.number) problems.push(`round ${after?.round?.number} after round ${before?.round?.number}`);
  if (after?.readiness?.approved !== true) problems.push('the approved export is not offered');
  const lined = typeof code?.line === 'string';
  (Array.isArray(before?.codes) ? before.codes : []).forEach((other, index) => {
    if (lined ? other?.line === code.line : other?.code === code?.code) return;
    const now = lined ? servedRow(after?.codes, other) : (after?.codes || [])[index];
    if ((now?.decision?.action ?? null) !== (other?.decision?.action ?? null)) {
      problems.push(`${rowName(other)}: decision ${JSON.stringify(other?.decision?.action ?? null)} became ${JSON.stringify(now?.decision?.action ?? null)}`);
    }
  });
  return problems;
}

// Undoes one decided served row through the page: its row's Undo button (button[data-decision="revoke"] in the row of its
// line), which posts at once. {status, body}: the decision POST's status and the JSON the page posted.
async function undo(page, ctx, enc, code, list = 'ol#codesList >') {
  const selector = value => String(value).replace(/"/g, '\\"');
  const row = `${list} li.code-row[data-line="${selector(code.line)}"]`;
  const [response] = await Promise.all([
    page.waitForResponse(r => r.request().method() === 'POST' && pathnameOf(r.url()) === `/api/encounters/${enc.id}/decisions`, { timeout: 60000 }),
    page.locator(`${row} button[data-decision="revoke"][data-code="${selector(code.code)}"]`).click(),
  ]);
  let body = null;
  try {
    body = response.request().postDataJSON();
  } catch {
    body = null;
  }
  return { status: response.status(), body };
}

// What is wrong with the JSON the page posted to undo the decision on ``code`` of ``enc`` (FIX-SPEC-2 section 5: the round
// number shown, the line, its code, the action, and the id of the decision the page showed on that line - so the server
// can refuse to undo one the member never saw); [] when nothing is.
function undoRequestProblems(body, enc, code) {
  if (!isObject(body)) return ['the page posted no JSON object'];
  const problems = [];
  if (body.action !== 'revoke') problems.push(`action ${JSON.stringify(body.action)}, not "revoke"`);
  if (body.code !== code?.code) problems.push(`code ${JSON.stringify(body.code)}, not ${JSON.stringify(code?.code)}`);
  if (typeof code?.line !== 'string') problems.push(`the served row of ${code?.code} names no line`);
  else if (body.line !== code.line) problems.push(`line ${JSON.stringify(body.line)}, not ${JSON.stringify(code.line)}`);
  if (!Number.isInteger(enc?.round?.number) || body.round !== enc.round.number) {
    problems.push(`round ${JSON.stringify(body.round)}, not the round shown (${JSON.stringify(enc?.round?.number ?? null)})`);
  }
  const shown = isObject(code?.decision) ? code.decision.id : undefined;
  if (typeof shown !== 'string' || !shown) problems.push(`the served decision of ${rowName(code)} names no id`);
  else if (body.decision !== shown) problems.push(`decision ${JSON.stringify(body.decision)}, not the one shown (${JSON.stringify(shown)})`);
  return problems;
}

// What is wrong after one Undo of the decision on ``code`` (``before`` and ``after``: the encounter read before and after
// it): that row no longer decided and offering what its status allows, on the same round - and no other row's decision
// changed; [] when nothing is.
function undoProblems(before, after, code, list = 'codes') {
  const problems = [];
  // ``list``: the code rows, or (release 3) the diagnoses, whose actions follow expectedDiagnosisActions
  const expected = list === 'diagnoses' ? expectedDiagnosisActions : expectedActions;
  const undone = servedRow(after?.[list], code);
  if (!undone) {
    problems.push(`${rowName(code)}: not served after the undo`);
  } else {
    if (isObject(undone.decision)) problems.push(`${rowName(code)}: decision ${JSON.stringify(undone.decision.action ?? null)} still stands`);
    if (!sameList(undone.allowed_actions, expected(undone))) {
      problems.push(`${rowName(code)}: actions [${sorted(undone.allowed_actions)}], not [${expected(undone)}]`);
    }
  }
  if (after?.round?.number !== before?.round?.number) problems.push(`round ${after?.round?.number} after round ${before?.round?.number}`);
  (Array.isArray(before?.[list]) ? before[list] : []).forEach(other => {
    if (other?.line === code?.line) return;
    const now = servedRow(after?.[list], other);
    if ((now?.decision?.action ?? null) !== (other?.decision?.action ?? null)) {
      problems.push(`${rowName(other)}: decision ${JSON.stringify(other?.decision?.action ?? null)} became ${JSON.stringify(now?.decision?.action ?? null)}`);
    }
  });
  return problems;
}

// What is wrong with the export dialog's options as the page drew them for `enc` (EXCEL-SPEC 3.4; the Excel lane's
// refutation round 1, page-2); [] when nothing is: the draft group has no Excel button, the approved group holds the one
// Excel button there is, and on a document without an approved line that button is disabled. `groups` is each
// .export-group's buttons in order, {kind, fmt, xlsx (the .export-xlsx class), disabled}, and then, as a list of its own,
// every option anywhere else in the dialog (round 2, page-2: a second Excel button drawn outside the groups was never
// read): read by exportPdf, which every export step goes through, a draft's on a document with no approval included.
function exportOptionsProblems(groups, enc) {
  if (!Array.isArray(groups) || !groups.every(Array.isArray)) return ['the dialog\'s options were not read'];
  const excel = item => item.xlsx === true || item.fmt === 'xlsx';
  const problems = [];
  const draft = groups.filter(group => group.some(item => item.kind === 'draft' && item.fmt === 'pdf'));
  if (draft.some(group => group.some(excel))) problems.push('the draft group has an Excel button');
  const buttons = groups.flat().filter(excel);
  const approved = groups.find(group => group.some(item => item.kind === 'approved' && item.fmt === 'pdf')) || [];
  const own = approved.filter(item => item.xlsx === true && item.kind === 'approved' && item.fmt === 'xlsx');
  if (buttons.length !== 1 || own.length !== 1) {
    problems.push(`${buttons.length} Excel button(s), ${own.length} of them the approved group's own, not the one`);
  } else if (enc?.readiness?.approved !== true && own[0].disabled !== true) {
    problems.push('the Excel button is enabled on a document without an approved line');
  }
  return problems;
}

// What is wrong with the JSON the page posted for a download of ``kind`` (FIX-SPEC-2 section 5: {kind, fmt, round}, the
// round the page shows - so the server can refuse one made from a coding review the member never saw); [] when nothing is.
function exportRequestProblems(body, enc, kind, fmt = 'pdf') {
  if (!isObject(body)) return ['the page posted no JSON object'];
  const problems = [];
  if (body.kind !== kind) problems.push(`kind ${JSON.stringify(body.kind)}, not ${JSON.stringify(kind)}`);
  if (body.fmt !== fmt) problems.push(`fmt ${JSON.stringify(body.fmt)}, not ${JSON.stringify(fmt)}`);
  if (!Number.isInteger(enc?.round?.number) || body.round !== enc.round.number) {
    problems.push(`round ${JSON.stringify(body.round)}, not the round shown (${JSON.stringify(enc?.round?.number ?? null)})`);
  }
  return problems;
}

// The History entries of ``enc`` that name the decided line ``code`` as the activity names a decision (FIX-SPEC-2 section
// 5): its line with its code ("L2 45380"), as a whole phrase.
function activityNaming(enc, code) {
  const named = `${code?.line} ${code?.code}`;
  return (Array.isArray(enc?.activity) ? enc.activity : [])
    .filter(item => typeof item?.text === 'string' && showsToken(item.text, named)).map(item => item.text);
}

// Each page of a PDF the walk read (readDocument) as its lines: the items pdf.js gives, joined, a line ending where an
// item ends one.
function pdfPageLines(reading) {
  return (Array.isArray(reading?.pages) ? reading.pages : []).map(pdfPage => {
    const out = [];
    let line = '';
    for (const item of pdfPage.items || []) {
      line += item.str;
      if (item.hasEOL) {
        out.push(line);
        line = '';
      } else {
        line += ' ';
      }
    }
    if (line.trim()) out.push(line);
    return out;
  });
}

// Where the browser writes each download, inside --out (EXCEL-SPEC 2.9; the Excel lane's refutation round 1,
// phileak-2): a run killed before a download is moved leaves the browser's copy among the files the close-out shreds,
// never in Playwright's temporary folder outside every reap.
const BROWSER_DOWNLOADS = 'browser-downloads';

// A folder of the run's evidence, made and kept readable by its owner only: every file the walk saves is a filled
// export by posture.
function privateFolder(dir) {
  fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
  fs.chmodSync(dir, 0o700);
  return dir;
}

// How main launches the browser for a run into `out`: headless, its downloads written inside --out.
function browserOptions(out) {
  return { headless: true, downloadsPath: privateFolder(path.join(out, BROWSER_DOWNLOADS)) };
}

// A download kept as the one copy the run makes of it: the browser's own file moved to `file` - never copied, so no
// second copy is left to be unlinked unshredded - and readable by its owner only.
async function keepDownload(download, file) {
  fs.renameSync(await download.path(), file);
  fs.chmodSync(file, 0o600);
}

// The report of ``kind`` downloaded through the export dialog, as a member downloads it: its PDF button (the approved
// report's Excel file is exportXlsx's), the request the page posted, the file saved and read by the walk's own PDF
// reading, page by page, and the stored copy fetched again.
async function exportPdf(page, ctx, enc, kind, outDir) {
  await page.locator('[data-action="export"]').first().click();
  await page.locator('#exportDialog[open]').waitFor({ state: 'visible', timeout: UI_TIMEOUT_MS });
  const options = await page.locator('#exportDialog').evaluate(dialog => {
    const controls = '[data-export-kind], [data-export-fmt], .export-xlsx';
    const read = item => ({ kind: item.getAttribute('data-export-kind'), fmt: item.getAttribute('data-export-fmt'),
      xlsx: item.classList.contains('export-xlsx'), disabled: item.disabled === true });
    const groups = [...dialog.querySelectorAll('#exportOptions .export-group')].map(group => [...group.querySelectorAll(controls)].map(read));
    const outside = [...dialog.querySelectorAll(controls)].filter(item => !item.closest('#exportOptions .export-group')).map(read);
    return outside.length ? [...groups, outside] : groups;
  });
  const option = page.locator(`#exportOptions .export-pdf[data-export-kind="${kind}"][data-export-fmt="pdf"]`);
  if (await option.isDisabled()) {
    await page.keyboard.press('Escape');
    return { kind, error: 'the export option is disabled' };
  }
  const [download, response] = await Promise.all([
    page.waitForEvent('download', { timeout: 120000 }),
    page.waitForResponse(r => r.request().method() === 'POST' && pathnameOf(r.url()) === `/api/encounters/${enc.id}/reports`, { timeout: 120000 }),
    option.click(),
  ]);
  const report = await response.json().catch(() => null);
  let body = null;
  try {
    body = response.request().postDataJSON();
  } catch {
    body = null;
  }
  const file = path.join(outDir, `${safeName(enc.id)}-${kind}.pdf`);
  await keepDownload(download, file);
  const bytes = fs.readFileSync(file);
  await page.keyboard.press('Escape');
  const reading = await readDocument(bytes);
  const pages = reading.error ? [] : pdfPageLines(reading).map(lines => lines.join('\n'));
  const result = { kind, fmt: 'pdf', status: response.status(), filename: report?.filename ?? null, body,
    suggested: download.suggestedFilename(), path: path.relative(ctx.out, file), sha256: sha256(bytes), size: bytes.length,
    pages, text: pages.join('\n'), read_error: reading.error || null, options };
  if (typeof report?.download_url === 'string') {
    const again = await page.request.get(new URL(report.download_url, ctx.base).href, { headers: { ...CLIENT_HEADERS }, timeout: UI_TIMEOUT_MS });
    const second = await again.body();
    result.refetch = { status: again.status(), sha256: sha256(second), size: second.length };
  }
  return result;
}

// The approved report's Excel file (owner direction D437) as the walk reads it: a ZIP whose entries, stored or deflated,
// are read with node's own zlib (so a deflated file reads too), and its sheets' cells by reference. Only what the walk
// checks is read; every value beyond the codes is the Python suite's (tests/test_physician_xlsx.py). The second writer
// (release 3's content, release 3.1's line): columns L to N appended, the approved diagnoses on a third sheet, the AMA's
// line above every sheet's closing marker.
const XLSX_NAME = /^CPT-Studio-approved-r\d+-\d{8}T\d{6}\.xlsx$/;
const XLSX_HEADERS = ['No.', 'CPT® code', 'Modifiers', 'Units', 'Date of service', 'Approved by', 'Approved at (UTC)', 'Review type',
  'Line', 'Encounter', 'Evidence in the PDF', 'Diagnoses', 'Second check suggests', 'Notes'];
const XLSX_SHEETS = ['xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml', 'xl/worksheets/sheet3.xml'];
// One Excel file a run, and only while the run's PDFs leave room for it in the member's limit of ten reports in ten
// minutes: each document takes two, so four documents and the Excel file are nine (EXCEL-SPEC 3.4, C3-5). A 429 is
// avoided, never handled: on live its first refusal of a window writes a security event nobody declared.
const MEMBER_REPORTS = 10;
const XLSX_MAX_DOCUMENTS = Math.floor((MEMBER_REPORTS - 1) / 2);

function zipEntries(bytes) {
  const buffer = Buffer.from(bytes);
  let end = -1;
  for (let at = buffer.length - 22; at >= Math.max(0, buffer.length - 65557); at -= 1) {
    if (buffer.readUInt32LE(at) === 0x06054b50) {
      end = at;
      break;
    }
  }
  if (end < 0) throw new Error('it has no end of central directory');
  const entries = new Map();
  let at = buffer.readUInt32LE(end + 16);
  for (let index = 0; index < buffer.readUInt16LE(end + 10); index += 1) {
    if (buffer.readUInt32LE(at) !== 0x02014b50) throw new Error('its central directory is damaged');
    const [method, size, nameLength] = [buffer.readUInt16LE(at + 10), buffer.readUInt32LE(at + 20), buffer.readUInt16LE(at + 28)];
    const local = buffer.readUInt32LE(at + 42);
    if (buffer.readUInt32LE(local) !== 0x04034b50) throw new Error('an entry is damaged');
    const start = local + 30 + buffer.readUInt16LE(local + 26) + buffer.readUInt16LE(local + 28);
    const data = buffer.subarray(start, start + size);
    if (data.length !== size || (method !== 0 && method !== 8)) throw new Error('an entry is cut short or compressed in a way it does not read');
    entries.set(buffer.toString('utf8', at + 46, at + 46 + nameLength), method === 8 ? zlib.inflateRawSync(data) : data);
    at += 46 + nameLength + buffer.readUInt16LE(at + 30) + buffer.readUInt16LE(at + 32);
  }
  return entries;
}

// A worksheet's cells, {reference: text}: an inline string's text (all its runs), or a number cell's value; character
// references, the five entities and SpreadsheetML's _xHHHH_ escapes decoded, as a spreadsheet reads them.
function sheetCells(xml) {
  const decode = text => text.replace(/&(?:#x([0-9a-fA-F]+)|#([0-9]+)|(amp|lt|gt|quot|apos));/g, (_, hex, dec, name) =>
    (hex ? String.fromCodePoint(parseInt(hex, 16)) : dec ? String.fromCodePoint(Number(dec)) : { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" }[name]))
    .replace(/_x([0-9A-Fa-f]{4})_/g, (_, code) => String.fromCharCode(parseInt(code, 16)));
  const cells = {};
  for (const match of String(xml).matchAll(/<c\b([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g)) {
    const ref = /\br="([A-Z]+[0-9]+)"/.exec(match[1])?.[1];
    const inner = match[2] || '';
    const texts = [...inner.matchAll(/<t(?:\s[^>]*)?>([\s\S]*?)<\/t>/g)].map(item => item[1]);
    if (ref) cells[ref] = decode(texts.length ? texts.join('') : /<v>([\s\S]*?)<\/v>/.exec(inner)?.[1] ?? '');
  }
  return cells;
}

// A worksheet's cells as {row number: {column letters: text}}.
function sheetRows(xml) {
  const rows = {};
  for (const [ref, text] of Object.entries(sheetCells(xml))) {
    const [, letters, row] = /^([A-Z]+)([0-9]+)$/.exec(ref);
    (rows[row] ||= {})[letters] = text;
  }
  return rows;
}

// What is wrong with an Excel download for `enc`, as the walk reads it; [] when nothing is: a zip, no formula in any
// worksheet, a synthetic marker opening and closing the first sheet with the AMA's line (studio/ama.py) above the
// close, row 3 empty and the headers in row 4 (so the table stands alone), in column B from row 5 the codes `enc` shows
// approved, in order, and on the third sheet, in column C from row 5, the diagnoses it shows approved, in order. A pure
// function: the unit tests, the browser test and the Django suite's cross test (tests/test_exports.py, on the writer's
// own bytes) run this one.
function xlsxProblems(bytes, enc) {
  const buffer = Buffer.from(bytes || []);
  if (buffer.length < 4 || buffer.readUInt32LE(0) !== 0x04034b50) return ['it is not a zip (it does not open with PK\\x03\\x04)'];
  let entries;
  try {
    entries = zipEntries(buffer);
  } catch (error) {
    return [`its zip could not be read: ${error instanceof RangeError ? 'it is cut short' : error.message}`];
  }
  if (!entries.has('xl/workbook.xml') || !entries.has('xl/worksheets/sheet1.xml')) return ['it holds no workbook with a first sheet'];
  const problems = [];
  for (const name of XLSX_SHEETS.filter(item => entries.has(item))) {
    if (/<(?:[A-Za-z_][\w.-]*:)?f(?=[\s/>])/.test(entries.get(name).toString('utf8'))) problems.push(`${name} holds a formula`);
  }
  const rows = sheetRows(entries.get('xl/worksheets/sheet1.xml').toString('utf8'));
  const numbers = Object.keys(rows).map(Number).sort((a, b) => a - b);
  const marker = number => Object.keys(rows[number] || {}).join() === 'A' && /synthetic/i.test(rows[number].A) && /not for billing/i.test(rows[number].A);
  if (!numbers.length || numbers[0] !== 1 || !marker(1) || !marker(numbers[numbers.length - 1])) {
    problems.push('its first sheet does not open and close with the synthetic marker');
  }
  const above = rows[numbers[numbers.length - 2]] || {};
  if (Object.keys(above).join() !== 'A' || above.A !== amaLine()) problems.push('its first sheet has no AMA line above its closing marker');
  if (rows[3]) problems.push('row 3 holds a cell: the headers and the codes do not stand alone');
  const headers = [...'ABCDEFGHIJKLMN'].map(letter => (rows[4] || {})[letter]);
  if (JSON.stringify(headers) !== JSON.stringify(XLSX_HEADERS)) problems.push('row 4 is not the fourteen headers');
  const listed = numbers.filter(number => number >= 5 && rows[number].B !== undefined).map(number => rows[number].B);
  const approved = (Array.isArray(enc?.codes) ? enc.codes : []).filter(code => code?.decision?.action === 'approve').map(code => String(code.code));
  if (JSON.stringify(listed) !== JSON.stringify(approved)) {
    problems.push(`column B lists ${JSON.stringify(listed)} from row 5, not the approved codes ${JSON.stringify(approved)} in order`);
  }
  // release 3 (R3-17): the third sheet lists the approved diagnoses, codes in C from row 5 (none: its sentence alone)
  if (!entries.has(XLSX_SHEETS[2])) {
    problems.push('it holds no third sheet (the approved diagnoses)');
  } else {
    const third = sheetRows(entries.get(XLSX_SHEETS[2]).toString('utf8'));
    const diagnoses = Object.keys(third).map(Number).sort((a, b) => a - b).filter(number => number >= 5 && third[number].C !== undefined)
      .map(number => third[number].C);
    const wanted = diagnosesOf(enc).filter(dx => dx.decision?.action === 'approve').map(dx => String(dx.code));
    if (JSON.stringify(diagnoses) !== JSON.stringify(wanted)) {
      problems.push(`the third sheet lists ${JSON.stringify(diagnoses)} from row 5, not the approved diagnoses ${JSON.stringify(wanted)} in order`);
    }
  }
  return problems;
}

// Why this document's walk makes no Excel file (a skip's reason), or null when it makes it: once a run, on the first
// document whose approved PDF passed, and only for a run of at most XLSX_MAX_DOCUMENTS documents.
function xlsxSkip(documents, made, pdfPassed) {
  if (!(documents <= XLSX_MAX_DOCUMENTS)) {
    return `not made: ${documents} documents' PDFs take ${2 * documents} of the member's ${MEMBER_REPORTS} reports in ten minutes, and the Excel file would be one more than the limit leaves room for`;
  }
  if (made) return 'made once a run, on the first document whose approved PDF passed';
  if (!pdfPassed) return 'not made: this document\'s approved PDF did not pass';
  return null;
}

// The approved report's Excel file downloaded through the export dialog as a member downloads it: its button, the request
// the page posted, the file kept beside the PDFs (a filled export by posture, reaped with them: EXCEL-SPEC 2.9), read by
// xlsxProblems, and the stored copy fetched again.
async function exportXlsx(page, ctx, enc, outDir) {
  await page.locator('[data-action="export"]').first().click();
  await page.locator('#exportDialog[open]').waitFor({ state: 'visible', timeout: UI_TIMEOUT_MS });
  const option = page.locator('#exportOptions .export-xlsx[data-export-kind="approved"][data-export-fmt="xlsx"]');
  if (await option.isDisabled()) {
    await page.keyboard.press('Escape');
    return { kind: 'approved', fmt: 'xlsx', error: 'the Excel option is disabled' };
  }
  const [download, response] = await Promise.all([
    page.waitForEvent('download', { timeout: 120000 }),
    page.waitForResponse(r => r.request().method() === 'POST' && pathnameOf(r.url()) === `/api/encounters/${enc.id}/reports`, { timeout: 120000 }),
    option.click(),
  ]);
  const report = await response.json().catch(() => null);
  let body = null;
  try {
    body = response.request().postDataJSON();
  } catch {
    body = null;
  }
  const file = path.join(outDir, `${safeName(enc.id)}-approved.xlsx`);
  await keepDownload(download, file);
  const bytes = fs.readFileSync(file);
  await page.keyboard.press('Escape');
  const result = { kind: 'approved', fmt: 'xlsx', status: response.status(), filename: report?.filename ?? null, body,
    suggested: download.suggestedFilename(), path: path.relative(ctx.out, file), sha256: sha256(bytes), size: bytes.length,
    problems: xlsxProblems(bytes, enc) };
  if (typeof report?.download_url === 'string') {
    const again = await page.request.get(new URL(report.download_url, ctx.base).href, { headers: { ...CLIENT_HEADERS }, timeout: UI_TIMEOUT_MS });
    const second = await again.body();
    result.refetch = { status: again.status(), sha256: sha256(second), size: second.length };
  }
  return result;
}

// What a downloaded Excel file shows of itself: made (201, or 200 for the stored copy), named as the server names it,
// posted for the approved report of the round shown, the same bytes when fetched again, and read by xlsxProblems.
function xlsxChecks(item, enc) {
  if (item.error) return [check('export.approved.xlsx', false, item.error)];
  const asked = exportRequestProblems(item.body, enc, 'approved', 'xlsx');
  const problems = Array.isArray(item.problems) ? item.problems : ['it was not read'];
  const named = [item.filename, item.suggested].every(name => XLSX_NAME.test(name || ''));
  return [
    check('export.approved.xlsx', [200, 201].includes(item.status) && item.size > 0 && named,
      `POST answered ${item.status}; ${item.size} bytes saved as ${item.suggested}${named ? '' : ', not a name the server gives an Excel file'}`),
    check('export.approved.xlsx.request', asked.length === 0, asked.length ? `the page posted ${asked.join('; ')}`
      : `the page posted approved, xlsx, round ${enc?.round?.number}`),
    check('export.approved.xlsx.same_bytes', item.refetch?.status === 200 && item.refetch.sha256 === item.sha256,
      item.refetch ? `the second download answered ${item.refetch.status}, ${item.refetch.size} bytes, ${item.refetch.sha256 === item.sha256 ? 'the same bytes' : 'other bytes'}`
        : 'the file named no download_url to fetch again'),
    check('export.approved.xlsx.read', problems.length === 0, problems.length ? problems.join('; ')
      : 'no formula; the marker first and last; the headers in row 4; column B lists the approved codes in order'),
  ];
}

async function probeOps(page, ctx, anonymous, enc) {
  const probes = [];
  const fake = crypto.randomUUID();  // POSTs name an encounter that does not exist: a broken gate changes nothing
  // the CSRF cookie by the name the server set (refutation, rollback lens B-9): release 1's __Host- name over https
  // (B6), or an earlier revision's plain one after a switch-back
  const jar = await page.context().cookies(ctx.base);
  const csrf = servedCsrfName(jar, ctx.base);
  const token = (jar.find(cookie => cookie.name === csrf) || {}).value || '';
  for (const where of OPS_GET_PATHS(enc.id)) {
    const customer = await page.request.get(`${ctx.base}${where}`, { maxRedirects: 0, timeout: UI_TIMEOUT_MS });
    const nobody = await anonymous.get(`${ctx.base}${where}`, { maxRedirects: 0, timeout: UI_TIMEOUT_MS });
    probes.push({ method: 'GET', path: where.replace(enc.id, '<id>'), customer: customer.status(), anonymous: nobody.status() });
  }
  // The member's own workspace and account, by their real ids (GET only: a broken gate still changes nothing): a 404 here
  // is the gate's, never a missing record's - a workspace page or a person's act behind no gate would answer 200 or 405
  // (refutation r1, gate-2).
  const mine = await page.request.get(`${ctx.base}/api/session`, { headers: { Accept: 'application/json', ...CLIENT_HEADERS }, maxRedirects: 0, timeout: UI_TIMEOUT_MS });
  const session = await mine.json().catch(() => null);
  const own = { workspace: session && session.workspace && session.workspace.id, user: session && session.user && session.user.id };
  const realPaths = [];
  if (typeof own.workspace === 'string' && /^[0-9a-f-]{36}$/.test(own.workspace)) {
    realPaths.push([`/ops/workspaces/${own.workspace}`, '/ops/workspaces/<own workspace>']);
    // release 4 (section R): its billing account page, by the practice's own id
    realPaths.push([`/ops/billing/${own.workspace}`, '/ops/billing/<own workspace>']);
  }
  if (typeof own.user === 'string' && /^[0-9a-f-]{36}$/.test(own.user)) {
    for (const act of ['role', 'password', 'access']) realPaths.push([`/ops/people/${own.user}/${act}`, `/ops/people/<own account>/${act}`]);
  }
  for (const [where, shown] of realPaths) {
    const customer = await page.request.get(`${ctx.base}${where}`, { maxRedirects: 0, timeout: UI_TIMEOUT_MS });
    const nobody = await anonymous.get(`${ctx.base}${where}`, { maxRedirects: 0, timeout: UI_TIMEOUT_MS });
    probes.push({ method: 'GET', path: shown, customer: customer.status(), anonymous: nobody.status() });
  }
  // the own-id probes must have run: a session read that failed would drop them silently (refutation r3, r3-10)
  const ownIds = { session: mine.status(), probed: realPaths.length };
  for (const where of OPS_POST_PATHS(fake)) {
    const customer = await page.request.post(`${ctx.base}${where}`, { form: { note: 'walk probe of the operator gate' }, maxRedirects: 0,
      timeout: UI_TIMEOUT_MS, headers: { 'X-CSRFToken': token, Origin: ctx.base, Referer: `${ctx.base}/` } });
    probes.push({ method: 'POST', path: where.replace(fake, '<unknown id>'), customer: customer.status() });
  }
  // no operator reads the encounter any more (A11; owner decision D10: the Django suite covers the operator page)
  return { probes, ownIds, csrf: { cookie: csrf, found: token !== '' } };
}

// The operator gate's positive control (release 1, A11; TEC-1 (c), TEC-4 (4), TEC-16 (5)), which needs no operator
// power: nobody signed in is sent from the admin host's /ops/ to its sign-in (the route exists and the gate tells
// signed-out from signed-in), and gets 404 from the doctors' host's /ops/; and the walk's own member, signing in at the
// admin door - a context of its own, holding no cookie of the customer session - is refused with the sentence and no
// session, since that door admits operators alone. Statuses, booleans and redirect targets only: no body, no cookie and
// no password is kept. Each probe the member's sign-in makes counts as one failed sign-in of its username (B1).
async function probeControl(ctx, anonymous, door, creds) {
  const get = async (request, url) => {
    const response = await request.get(url, { maxRedirects: 0, timeout: UI_TIMEOUT_MS });
    return { status: response.status(), location: response.headers().location ?? null };
  };
  const found = { admin_anonymous: await get(anonymous, `${ctx.admin}/ops/`), cpt_anonymous: await get(anonymous, `${ctx.base}/ops/`) };
  const member = { form: null, token: false, status: null, sentence: false, session: null, after: null };
  found.member_at_admin = member;
  const form = await door.get(`${ctx.admin}/login/`, { maxRedirects: 0, timeout: UI_TIMEOUT_MS });
  member.form = form.status();
  const token = CSRF_FIELD.exec(await form.text());
  member.token = token !== null;
  if (member.form !== 200 || !token) return found;
  const answer = await door.post(`${ctx.admin}/login/`, { maxRedirects: 0, timeout: UI_TIMEOUT_MS,
    form: { csrfmiddlewaretoken: token[1], next: '/ops/', username: creds.username, password: creds.password },
    headers: { Origin: ctx.admin, Referer: `${ctx.admin}/login/` } });
  member.status = answer.status();
  member.sentence = REFUSED_SENTENCE.test(await answer.text());
  const names = new Set([cookieNames(ctx.admin).session, SESSION_COOKIE]);
  member.session = (await door.storageState()).cookies.some(cookie => names.has(cookie.name));
  member.after = await get(door, `${ctx.admin}/ops/`);
  return found;
}

// Whether ``answer`` is the admin gate's 302 to its sign-in, back to /ops/ (OPS_SIGN_IN), on ``origin``.
function redirectsToOpsSignIn(answer, origin) {
  if (!answer || answer.status !== 302 || typeof answer.location !== 'string') return false;
  let target;
  try {
    target = new URL(answer.location, `${origin}/ops/`);
  } catch {
    return false;
  }
  return target.origin === origin && `${target.pathname}${target.search}` === OPS_SIGN_IN;
}

function controlChecks(found, admin) {
  const shown = answer => (answer ? `${answer.status}${answer.location ? ` to ${answer.location}` : ''}` : 'nothing');
  const member = found.member_at_admin || {};
  const refused = member.form === 200 && member.token === true && Number.isInteger(member.status)
    && !(member.status >= 300 && member.status < 400) && member.sentence === true && member.session === false
    && redirectsToOpsSignIn(member.after, admin);
  return [
    check('control.admin_gate', redirectsToOpsSignIn(found.admin_anonymous, admin),
      `GET ${admin}/ops/ answered nobody signed in ${shown(found.admin_anonymous)} (302 to ${OPS_SIGN_IN} is expected)`),
    check('control.cpt_console_404', !!found.cpt_anonymous && found.cpt_anonymous.status === 404,
      `GET /ops/ answered nobody signed in ${shown(found.cpt_anonymous)} on the doctors' host (404 is expected)`),
    check('control.member_refused_at_admin', refused, member.form !== 200 || !member.token
      ? `GET ${admin}/login/ answered ${member.form ?? 'nothing'}${member.token ? '' : ', with no CSRF token in its form'}`
      : `the member's own username and password at ${admin}/login/: answered ${member.status}, `
        + `${member.sentence ? 'with' : 'without'} the refusal sentence, ${member.session ? 'and SET A SESSION' : 'no session'}; `
        + `GET /ops/ then answered ${shown(member.after)} (302 to ${OPS_SIGN_IN} is expected)`),
  ];
}

// /health/ (release 1, B7) as nobody signed in reads it.
async function probeHealth(ctx, anonymous) {
  const response = await anonymous.get(`${ctx.base}/health/`, { maxRedirects: 0, timeout: UI_TIMEOUT_MS });
  let json = null;
  try {
    json = JSON.parse(await response.text());
  } catch {
    json = null;
  }
  return { status: response.status(), json };
}

// The release digest /health/ answers through nginx for ``release`` (studio.views.health, HEALTH_DIGEST_PREFIX).
function healthDigest(release) {
  return crypto.createHash('sha256').update(`${HEALTH_DIGEST_PREFIX}${release}`).digest('hex').slice(0, 16);
}

// What /health/ told nobody signed in: {status, shape, value} - shape 'release_digest' (through nginx), 'release' (the
// web's own port) or 'neither'.
function healthRecord(found) {
  const json = found && isObject(found.json) ? found.json : {};
  const shape = 'release_digest' in json ? 'release_digest' : ('release' in json ? 'release' : 'neither');
  return { status: found ? found.status : null, shape, value: shape === 'neither' ? null : String(json[shape]).slice(0, 80),
    also_release: shape === 'release_digest' && 'release' in json };
}

// The repository this walk runs from (cpt-studio/ops/walk.cjs), whose git tree says whether --release answers /health/
// with the digest (B7): its health view names 'release_digest' - as ops/install.py's has_health_digest reads it.
const REPO = path.resolve(__dirname, '..', '..');
const HEALTH_DIGEST_FILE = 'cpt-studio/studio/views.py';

function releaseAnswersDigest(release) {
  let text;
  try {
    text = childProcess.execFileSync('git', ['-C', REPO, 'cat-file', '-p', `${release}:${HEALTH_DIGEST_FILE}`],
      { stdio: ['ignore', 'pipe', 'ignore'], timeout: 30000 });
  } catch {
    throw new UsageError(`cannot tell whether --release ${release.slice(0, 12)} answers the health digest: this checkout `
      + `cannot read its ${HEALTH_DIGEST_FILE}`);
  }
  return text.includes('release_digest');
}

// B7 (refutation, rollback lens B-9: decided by the revision served, not the scheme alone): through nginx (an https base
// URL) a revision that has B7 answers 200 with a 16-hex release digest and no release, and one before it - R0 after a
// switch-back - its release; a loopback base URL may be the web's own port, which answers the release. With --release,
// ``digestExpected`` is whether that revision has B7 (main reads it from the tree: releaseAnswersDigest) and the answer
// must name it; a caller that cannot tell (undefined) accepts either shape that names it. Without --release, through
// nginx the digest alone (release 1's own walk).
function healthChecks(found, base, release = null, digestExpected = undefined) {
  const seen = healthRecord(found);
  const proxied = new URL(base).protocol === 'https:';
  const digest = seen.shape === 'release_digest' && HEALTH_DIGEST.test(seen.value || '') && !seen.also_release;
  const plain = seen.shape === 'release' && !!seen.value;
  let wanted;  // the shapes this answer may take
  if (!proxied) wanted = { digest: true, plain: true };
  else if (release === null || digestExpected === true) wanted = { digest: true, plain: false };
  else if (digestExpected === false) wanted = { digest: false, plain: true };
  else wanted = { digest: true, plain: true };
  const shaped = seen.status === 200 && ((digest && wanted.digest) || (plain && wanted.plain));
  const expectation = !proxied ? '' : (wanted.digest && wanted.plain ? ' (the release or its digest are expected)'
    : wanted.digest ? ' (through nginx: a 16-hex release_digest and no release are expected)'
      : ' (through nginx, a revision before B7: its release and no digest are expected)');
  const checks = [check('health.release_hidden', shaped, seen.status !== 200 ? `GET /health/ answered ${seen.status}`
    : shaped ? (digest ? 'GET /health/ answers the release digest and no release'
      : `GET /health/ answers the release (${proxied ? 'a revision before B7' : 'the web\'s own port'})`)
      : `GET /health/ answered ${seen.also_release ? 'the release beside its digest' : `${seen.shape}${seen.value ? ` ${seen.value}` : ''}`}`
        + expectation)];
  if (release !== null) {
    const expected = seen.shape === 'release' ? release : healthDigest(release);
    checks.push(check('health.release_matches', shaped && seen.value === expected,
      `/health/ ${seen.value === expected ? 'names' : 'does not name'} --release ${release.slice(0, 12)}`
        + (seen.shape === 'release_digest' ? ` (its digest is ${expected})` : '')));
  }
  return checks;
}

// The probes by the member's own ids (probeOps): its workspace's page and, since release 4, its billing account page;
// its account's three acts.
const OWN_ID_PROBES = 5;

function opsChecks(found) {
  const open = found.probes.filter(probe => probe.customer !== 404).map(probe => `${probe.method} ${probe.path} -> ${probe.customer}`);
  const anonymous = found.probes.filter(probe => probe.anonymous === 200).map(probe => `${probe.method} ${probe.path}`);
  return [
    check('ops.customer_404', open.length === 0, open.length ? `answered the customer: ${open.join('; ')}` : `${found.probes.length} /ops/ probe(s), each 404`),
    check('ops.anonymous_not_200', anonymous.length === 0, anonymous.length ? `answered 200 to nobody signed in: ${anonymous.join('; ')}` : 'no /ops/ path answers 200 to nobody signed in'),
    // the POSTs carried the session's CSRF token: without it a 404 could be CSRF's refusal, not the gate's
    check('ops.csrf_token', !found.csrf || found.csrf.found === true, found.csrf && !found.csrf.found
      ? `the session holds no ${found.csrf.cookie} cookie, so the POST probes carried no CSRF token`
      : 'the POST probes carried the session\'s CSRF token'),
    check('ops.own_ids_probed', !!found.ownIds && found.ownIds.session === 200 && found.ownIds.probed === OWN_ID_PROBES,
      found.ownIds ? `the member's session answered ${found.ownIds.session}; ${found.ownIds.probed} of ${OWN_ID_PROBES} probes by the member's own workspace and account ids ran`
        : 'the probes by the member\'s own ids were not made'),
  ];
}

// What a downloaded report shows of itself: made (201), a .pdf, posted for the round shown, the same bytes when fetched
// again, read by the walk's PDF reading, every page's running header and footer (the first lines pdf.js reads of a page,
// since the report draws them before the body) marking it synthetic and not for billing with its status (DRAFT · REVIEW
// REQUIRED, or APPROVED CODES - a heading in the body that holds the same words does not count), and every code it must
// name (the draft: every code; the approved report: the approved).
// --- release 3: the walk's new duties (FEATURES-SPEC R3-14 to R3-18; rulings D-X-72 to D-X-76) -----------------------

// The answer step as the page draws it (R3-16; D-X-76's "new progress step"): at the first poll that meets the phase
// 'answering', the page - on its document - is given up to 10 s to draw that phase (or the round's end), and is read.
async function answeringOnPage(page, ctx, enc) {
  const hash = `#doc/${enc.id}`;
  if (!page.url().endsWith(hash)) await page.goto(`${ctx.base}/${hash}`, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => {
    const panel = document.querySelector('section.progress-panel');
    const phase = panel ? panel.getAttribute('data-phase') : null;
    return phase === 'answering' || phase === 'done' || phase === 'failed' || phase === 'stopped';
  }, null, { timeout: 10000 }).catch(() => null);
  const dom = await readDom(page, ctx);
  return { page_phase: dom?.progress?.phase ?? null, title: dom?.progress?.title ?? null, steps: dom?.progress?.steps || [] };
}

// The answer step's check: where a poll met the phase 'answering', the page drew it - that phase, its title and its step
// in the one phrase, the step active between checking done and finished waiting. A step that ended before the page
// drew it is said so (a skip, never a pass).
function answeringChecks(seen, phases) {
  if (!(phases || []).includes('answering')) {
    return [skip('progress.answering', 'no poll met the answer step: no search ran, or it ended between two polls')];
  }
  if (!seen) return [check('progress.answering', false, 'a poll met the answer step, and the page was not read')];
  if (seen.error) return [check('progress.answering', false, `a poll met the answer step, and the page could not be read: ${seen.error}`)];
  if (seen.page_phase !== 'answering') {
    return [skip('progress.answering', `the answer step ended before the page drew it (the page showed ${JSON.stringify(seen.page_phase)})`)];
  }
  const steps = (seen.steps || []).map(step => [step.step, step.state]);
  const label = ((seen.steps || []).find(step => step.step === 'answering') || {}).label;
  const ok = JSON.stringify(steps) === JSON.stringify(ANSWERING_STEPS) && collapse(label) === ANSWERING_STEP
    && collapse(seen.title) === ANSWERING_STEP;
  return [check('progress.answering', ok, ok ? `the page drew "${ANSWERING_STEP}" as its title and as the active step between checking and finished`
    : `the page drew the steps ${JSON.stringify(steps)}, the step ${JSON.stringify(label ?? null)} and the title ${JSON.stringify(seen.title ?? null)}`)];
}

// Whether the encounter's activity holds ``sentence`` (a fixed sentence of R3-17, after the member's label).
function activityHas(enc, sentence) {
  return (Array.isArray(enc?.activity) ? enc.activity : []).some(item => collapse(item?.text) === collapse(sentence));
}

// The first READY diagnosis the walk may approve (D-X-76), or null.
function readyDiagnosis(enc) {
  return diagnosesOf(enc).find(item => item.status === 'ready' && !isObject(item.decision)
    && (Array.isArray(item.allowed_actions) ? item.allowed_actions : []).includes('approve')) || null;
}

// Approves one served diagnosis through the page (R3-9; D-X-76): its row's Approve in the diagnoses section, then the
// review dialog as the page draws it, which carries the session's diagnosis_acknowledgement. As approve().
function approveDiagnosis(page, ctx, enc, item) {
  return approve(page, ctx, enc, item, DIAGNOSES_SECTION);
}

// What is wrong after one approval of the diagnosis ``item``: that diagnosis decided approve and offering only the undo,
// on the same round, and no other diagnosis's or code row's decision changed; [] when nothing is.
function diagnosisApprovalProblems(before, after, item) {
  const problems = [];
  const decided = servedRow(after?.diagnoses, item);
  if (decided?.decision?.action !== 'approve') problems.push(`${rowName(item)}: decision ${JSON.stringify(decided?.decision?.action ?? null)}`);
  if (!sameList(decided?.allowed_actions, ['revoke'])) problems.push(`${rowName(item)}: actions [${sorted(decided?.allowed_actions)}]`);
  if (after?.round?.number !== before?.round?.number) problems.push(`round ${after?.round?.number} after round ${before?.round?.number}`);
  for (const list of ['diagnoses', 'codes']) {
    for (const other of Array.isArray(before?.[list]) ? before[list] : []) {
      if (list === 'diagnoses' && other?.line === item.line) continue;
      const now = servedRow(after?.[list], other);
      if ((now?.decision?.action ?? null) !== (other?.decision?.action ?? null)) {
        problems.push(`${rowName(other)}: decision ${JSON.stringify(other?.decision?.action ?? null)} became ${JSON.stringify(now?.decision?.action ?? null)}`);
      }
    }
  }
  return problems;
}

// --- the answers file (D-X-76; decisions-2 Q9) ---------------------------------------------------------------------

// What is wrong with an answers file (schema cpt-studio-walk-answers@1: {schema, encounter, round, answers:
// [{question_id, text}], use_all_found, service_date}) for the encounter ``encounter``; [] when nothing is. Ids and places
// only: an answer's words are the key's and are never said.
function answersFileProblems(value, encounter) {
  if (!isObject(value)) return ['it is not a JSON object'];
  const problems = [];
  if (value.schema !== ANSWERS_SCHEMA) problems.push(`its schema is ${JSON.stringify(value.schema)}, not ${ANSWERS_SCHEMA}`);
  if (value.encounter !== encounter) problems.push('it names another encounter than --encounter');
  if (!Number.isInteger(value.round) || value.round < 1) problems.push('its round is not a round number');
  if (!Array.isArray(value.answers)) {
    problems.push('its answers are not a list');
  } else {
    const seen = new Set();
    value.answers.forEach((item, index) => {
      if (!isObject(item) || typeof item.question_id !== 'string' || !item.question_id) problems.push(`answers[${index}] names no question_id`);
      else if (seen.has(item.question_id)) problems.push(`answers[${index}] answers a question already answered`);
      else seen.add(item.question_id);
      const words = isObject(item) && typeof item.text === 'string' ? item.text.trim() : '';
      if (!words || [...words].length > MAX_ANSWER_CHARS) problems.push(`answers[${index}] has no text of at most ${MAX_ANSWER_CHARS} characters`);
    });
  }
  if (typeof value.use_all_found !== 'boolean') problems.push('its use_all_found is not true or false');
  if (!(value.service_date === null || value.service_date === undefined || (typeof value.service_date === 'string' && validDate(value.service_date)))) {
    problems.push('its service_date is neither null nor a calendar date written YYYY-MM-DD');
  }
  return problems;
}

// The answers file --answers names, read (its owner's to keep private: it holds the key's answers), or a UsageError.
function readAnswersFile(file, encounter) {
  let value;
  try {
    value = JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch (error) {
    throw new UsageError(`cannot read --answers ${file}: ${String(error.message).split('\n')[0]}`);
  }
  const problems = answersFileProblems(value, encounter);
  if (problems.length) throw new UsageError(`--answers ${file}: ${problems.join('; ')}`);
  return value;
}

// The answers file sent through the page in ONE send (D-X-76; R3-14): "Use all found answers" (or a lone found answer's
// "Use") when the file says so, each of its answers in its question's box (after "Other" where the question's conflict
// is offered as options; none for a question whose found answer is used), and the corrected date of service beside
// them (decisions-2 Q9); then "Send answers", or - with no open question - the date's "Send changes". {status, body,
// used, typed, skipped, date, button}, by question id: never an answer's words. status null: nothing to send.
async function sendAnswersFile(page, ctx, enc, file) {
  const selector = value => String(value).replace(/"/g, '\\"');
  const questions = Array.isArray(enc.questions) ? enc.questions : [];
  const byId = new Map(questions.map(question => [String(question.id), question]));
  const found = questions.filter(question => foundOf(question)?.state === 'found');
  const done = { used: [], use_all: false, typed: [], skipped: [], date: false, button: null };
  if (file.use_all_found && found.length) {
    const all = page.locator('section#questionsPanel [data-action="use-all"]');
    if (await all.count()) {
      await all.first().click();
      done.use_all = true;
    } else {
      for (const question of found) {
        await page.locator(`section#questionsPanel [data-found-pick="use"][data-question="${selector(question.id)}"]`).click();
      }
    }
    done.used = found.map(question => String(question.id));
  }
  for (const item of file.answers) {
    const question = byId.get(item.question_id);
    if (!question) {
      done.skipped.push({ question: item.question_id, why: 'not asked on the round shown' });
      continue;
    }
    if (done.used.includes(String(question.id))) {
      done.skipped.push({ question: item.question_id, why: 'its found answer is used' });
      continue;
    }
    const row = page.locator(`section#questionsPanel .question-row[data-question="${selector(question.id)}"]`);
    if (offersOptions(foundOf(question))) await row.locator(`input[data-found-choice="${selector(question.id)}"][value="other"]`).check();
    await row.locator('textarea[data-answer]').fill(item.text.trim());
    done.typed.push(String(question.id));
  }
  if (file.service_date) {
    await page.locator('[data-action="correct-date"]').click();
    await page.locator('#correctDate').fill(file.service_date);
    done.date = true;
  }
  if (!done.used.length && !done.typed.length && !done.date) return { status: null, body: null, ...done };
  const typed = questions.length > 0;
  done.button = typed ? 'send-answers' : 'send-changes';
  const button = typed ? page.locator('#sendAnswers') : page.locator('[data-action="send-changes"][data-place="date"]');
  const [response] = await Promise.all([
    page.waitForResponse(r => r.request().method() === 'POST' && pathnameOf(r.url()) === `/api/encounters/${enc.id}/answers`, { timeout: 60000 }),
    button.click(),
  ]);
  let body = null;
  try {
    body = response.request().postDataJSON();
  } catch {
    body = null;
  }
  return { status: response.status(), body, ...done };
}

// What is wrong with the JSON the page posted for the answers file (R3-14; D-F-35): exactly the found answers of the
// round named "use" when the file says so (none rejected, none it does not name), each typed answer the file's for its
// question and no other, the corrected date when the file has one, no change; [] when nothing is.
function answersFileRequestProblems(body, enc, file, done) {
  if (!isObject(body)) return ['the page posted no JSON object'];
  const problems = [];
  const questions = Array.isArray(enc?.questions) ? enc.questions : [];
  const wanted = file.use_all_found ? questions.map(foundOf).filter(own => own?.state === 'found').map(own => String(own.id)).sort() : [];
  const sentFound = Array.isArray(body.found) ? body.found : [];
  if (sentFound.some(item => item?.use !== true)) problems.push('a found answer was sent as not right');
  const named = sentFound.map(item => String(item?.found_answer)).sort();
  if (JSON.stringify(named) !== JSON.stringify(wanted)) problems.push(`${named.length} found answer(s) named for the ${wanted.length} of the round`);
  const sent = new Map((Array.isArray(body.answers) ? body.answers : []).map(item => [String(item?.question_id), item]));
  for (const id of done.typed) {
    const item = sent.get(id);
    const want = file.answers.find(answer => answer.question_id === id);
    if (!item || item.text !== want.text.trim() || item.chosen_from !== undefined) problems.push(`the answer sent for ${id} is not the file's`);
  }
  if (sent.size !== done.typed.length) problems.push(`${sent.size} typed answer(s) sent for the ${done.typed.length} typed`);
  if ((body.service_date ?? null) !== (done.date ? file.service_date : null)) {
    problems.push(done.date ? 'the corrected date was not sent as the file has it' : 'a date was sent that the file does not hold');
  }
  if (body.changes !== undefined) problems.push('a change was sent');
  return problems;
}

// What is wrong once the answers file's round has finished: a new round on his answers, each typed answer listed with
// its question as his, each used found answer listed as found in the document, and the corrected date shown beside the
// date entered at upload (which stays); [] when nothing is.
function answersFileRoundProblems(before, after, file, done) {
  const problems = [];
  if (!(after?.round?.number > before?.round?.number) || after?.round?.trigger !== 'answers') {
    problems.push(`round ${after?.round?.number} (${after?.round?.trigger}) after round ${before?.round?.number}`);
  }
  const answers = Array.isArray(after?.answers) ? after.answers : [];
  const asked = new Map((Array.isArray(before?.questions) ? before.questions : []).map(question => [String(question.id), question]));
  for (const id of done.typed) {
    const words = collapse(file.answers.find(answer => answer.question_id === id).text);
    const question = collapse(asked.get(id)?.text);
    if (!answers.some(item => (item?.kind ?? 'practice') === 'practice' && collapse(item.answer) === words && collapse(item.question) === question)) {
      problems.push(`the answer to ${id} is not listed as his`);
    }
  }
  for (const id of done.used) {
    const own = foundOf(asked.get(id));
    if (!answers.some(item => item?.kind === 'found' && item.id === own?.id)) problems.push(`the found answer of ${id} is not listed as used`);
  }
  if (done.date) {
    if (after?.service_date_corrected?.date !== file.service_date) problems.push('the corrected date of service is not served');
    if ((after?.context?.service_date ?? null) !== (before?.context?.service_date ?? null)) problems.push('the date entered at upload changed');
  }
  return problems;
}

// --- one found answer changed (A5; R3-14 changes; D-X-73 "Send changes") ------------------------------------------

// The earlier found answer the walk changes: the first in force that the member may change, else the first withdrawn one.
function foundToChange(enc) {
  const items = (Array.isArray(enc?.answers) ? enc.answers : []).filter(item => item?.kind === 'found' && item.can_change === true
    && UUID_TEXT.test(String(item.id ?? '')));
  return items.find(item => (item.withdrawn ?? null) === null) || items[0] || null;
}

// Changes one earlier found answer through the page: its Change, the walk's own words in its box, and the earlier answers'
// "Send changes". {status, body}.
async function changeFoundAnswer(page, ctx, enc, item) {
  const id = String(item.id).replace(/"/g, '\\"');
  await page.locator(`section#answersPanel [data-answer-change="${id}"]`).click();
  await page.locator(`section#answersPanel textarea[data-change="${id}"]`).fill(WALK_CHANGE);
  const [response] = await Promise.all([
    page.waitForResponse(r => r.request().method() === 'POST' && pathnameOf(r.url()) === `/api/encounters/${enc.id}/answers`, { timeout: 60000 }),
    page.locator('section#answersPanel [data-action="send-changes"][data-place="changes"]').click(),
  ]);
  let body = null;
  try {
    body = response.request().postDataJSON();
  } catch {
    body = null;
  }
  return { status: response.status(), body };
}

// What is wrong with the JSON the page posted for the change: one change, of that found answer, in the walk's words,
// and nothing beside it; [] when nothing is.
function changeRequestProblems(body, item) {
  if (!isObject(body)) return ['the page posted no JSON object'];
  const problems = [];
  const changes = Array.isArray(body.changes) ? body.changes : [];
  if (changes.length !== 1 || changes[0]?.found_answer !== item?.id || changes[0]?.text !== WALK_CHANGE) {
    problems.push(`${changes.length} change(s) sent, not the one found answer in the walk's words`);
  }
  if (!Array.isArray(body.answers) || body.answers.length) problems.push('typed answers were sent beside the change');
  if (body.found !== undefined) problems.push('a found answer was used or rejected beside the change');
  if (body.service_date !== undefined) problems.push('a date was sent beside the change');
  return problems;
}

// What is wrong once the change's round has finished, in what the encounter lists (R3-14, R3-15): the changed found
// answer no longer listed and the walk's words listed for its question as his own answer; [] when nothing is.
function changeRecordProblems(after, item) {
  const problems = [];
  const answers = Array.isArray(after?.answers) ? after.answers : [];
  if (answers.some(other => other?.kind === 'found' && other.id === item.id)) problems.push('the changed found answer is still listed');
  if (!answers.some(other => other?.kind === 'practice' && collapse(other.answer) === WALK_CHANGE && collapse(other.question) === collapse(item.question))) {
    problems.push('the walk\'s words are not listed as the answer to its question');
  }
  return problems;
}

// --- record.json through the bundle route (I7; D-X-76) -------------------------------------------------------------

// The entries of a zip the server made (studio/record_bundle.bundle: Python's zipfile, stored or deflated, no zip64, no
// encryption), read from its central directory: [{name, data}]; an Error for anything else.
function readZip(buffer) {
  const bytes = Buffer.from(buffer);
  let end = -1;
  for (let at = bytes.length - 22; at >= Math.max(0, bytes.length - 22 - 65535); at -= 1) {
    if (bytes.readUInt32LE(at) === 0x06054b50) {
      end = at;
      break;
    }
  }
  if (end < 0) throw new Error('it has no end of central directory');
  const count = bytes.readUInt16LE(end + 10);
  const size = bytes.readUInt32LE(end + 12);
  let at = bytes.readUInt32LE(end + 16);
  if (at + size > end) throw new Error('its central directory lies outside it');
  const entries = [];
  for (let index = 0; index < count; index += 1) {
    if (at + 46 > end || bytes.readUInt32LE(at) !== 0x02014b50) throw new Error('a central directory entry is malformed');
    const flags = bytes.readUInt16LE(at + 8);
    const method = bytes.readUInt16LE(at + 10);
    const crc = bytes.readUInt32LE(at + 16);
    const packed = bytes.readUInt32LE(at + 20);
    const plain = bytes.readUInt32LE(at + 24);
    const nameLength = bytes.readUInt16LE(at + 28);
    const extraLength = bytes.readUInt16LE(at + 30);
    const commentLength = bytes.readUInt16LE(at + 32);
    const local = bytes.readUInt32LE(at + 42);
    const name = bytes.toString('utf8', at + 46, at + 46 + nameLength);
    if (flags & 0x1) throw new Error(`${name} is encrypted`);
    if (local + 30 > bytes.length || bytes.readUInt32LE(local) !== 0x04034b50) throw new Error(`${name} has no local header`);
    const start = local + 30 + bytes.readUInt16LE(local + 26) + bytes.readUInt16LE(local + 28);
    const raw = bytes.subarray(start, start + packed);
    if (raw.length !== packed) throw new Error(`${name} is cut short`);
    let data;
    if (method === 0) data = Buffer.from(raw);
    else if (method === 8) data = zlib.inflateRawSync(raw);
    else throw new Error(`${name} uses compression method ${method}`);
    if (data.length !== plain) throw new Error(`${name} is not the size its directory names`);
    if (typeof zlib.crc32 === 'function' && (zlib.crc32(data) >>> 0) !== crc) throw new Error(`${name} fails its CRC`);
    entries.push({ name, data });
    at += 46 + nameLength + extraLength + commentLength;
  }
  return entries;
}

// GET /api/encounters/<id>/bundle with the member's session (a browser download, outside the client contract). The read
// is recorded by the server as member.bundle_download.
async function fetchBundle(page, ctx, enc) {
  // a download (studio/bundle_api.py is no api_view, so the server does not hold it to the client contract), named with
  // the build all the same, as every direct /api/ call of the walk is (tests/test_cux_client_contract.py)
  const response = await page.request.get(`${ctx.base}/api/encounters/${encodeURIComponent(enc.id)}/bundle`, { headers: { ...CLIENT_HEADERS },
    timeout: 120000, maxRedirects: 0 });
  return { status: response.status(), headers: response.headers(), bytes: await response.body() };
}

// Release 3 (I7; D-X-76): record.json through the bundle route on the paid test instance and the preview, never on live
// (decisions-3 M-Q2: liveSite), where each download would be a member.bundle_download read inside the member's bundle
// limit. {bundle, checks}: on live no request is made and the step is a skip, never a pass, so I7's record.json part
// reads "not checked" there.
async function readBundle(page, ctx, enc) {
  if (liveSite(ctx.base)) {
    return { bundle: { live: true, status: null, bytes: 0 },
      checks: [skip('bundle', `${ctx.base} is live: the walk downloads no bundle there; the test instance and the preview do (decisions-3 M-Q2)`)] };
  }
  const made = await fetchBundle(page, ctx, enc);
  return { bundle: { live: false, status: made.status, bytes: made.bytes ? made.bytes.length : 0 },
    checks: bundleChecks(made, enc, ctx, ctx.hits.bundle) };
}

// What of the encounter the page was served record.json's document block does not carry (R3-17: diagnoses with their
// notes and decisions, each line's pointers, the found answers, the earlier answers' kinds, the corrected date) - the
// block is the very payload of GET /api/encounters/<id>, so it equals the page's in every one; [] when it does.
function recordDocumentProblems(doc, enc) {
  const problems = [];
  const parts = {
    diagnoses: value => diagnosesOf(value).map(item => [item.line, item.code, item.status, item.reference?.state ?? null, item.decision?.action ?? null]),
    pointers: value => (Array.isArray(value?.codes) ? value.codes : []).map(code => [code?.line ?? null, code?.code,
      (Array.isArray(code?.diagnoses) ? code.diagnoses : []).map(pointer => [pointer?.line, pointer?.letter ?? null, pointer?.code ?? null])]),
    found: value => (Array.isArray(value?.questions) ? value.questions : []).map(question => [question?.id, foundOf(question)?.id ?? null, foundOf(question)?.state ?? null]),
    answers: value => (Array.isArray(value?.answers) ? value.answers : []).map(item => [item?.kind ?? null, item?.id ?? null, item?.withdrawn ?? null]),
    corrected: value => [value?.service_date_corrected?.date ?? null],
  };
  for (const [name, read] of Object.entries(parts)) {
    if (JSON.stringify(read(doc)) !== JSON.stringify(read(enc))) problems.push(`${name}: ${JSON.stringify(read(doc))}, the page's ${JSON.stringify(read(enc))}`);
  }
  return problems;
}

// What of the page's diagnoses record.json's round does not carry (R3-17: record_bundle.round_record holds each round's
// diagnoses with their notes and decisions): the round the page shows, by its number, lists them by line, code and
// status; [] when it does, or when the page shows none.
function recordRoundProblems(record, enc) {
  const shown = diagnosesOf(enc).map(item => [item.line, item.code, item.status]);
  if (!shown.length) return [];
  const round = (Array.isArray(record?.rounds) ? record.rounds : []).find(item => item?.number === enc?.round?.number);
  if (!round) return [`no round ${enc?.round?.number} in record.json`];
  if (!Array.isArray(round.diagnoses)) return [`round ${round.number} carries no diagnoses`];
  const listed = round.diagnoses.filter(isObject).map(item => [item.line, item.code, item.status]);
  return JSON.stringify(listed) === JSON.stringify(shown) ? [] : [`round ${round.number} lists ${JSON.stringify(listed)}, the page ${JSON.stringify(shown)}`];
}

// The bundle's checks (I7): fetched as an attachment named by the document's id (never its title), a zip holding
// record.json and manifest.json (which names record.json's sha256); record.json of its format, its document block held to
// the customer contract and to what the page was served, its round holding the diagnoses; record.json scanned with the
// denylist into ``hits`` (the document's own words set aside, as everywhere). manifest.json is not scanned: it carries
// each file's sha256 by design (release 1, D2), which the denylist forbids on a page.
function bundleChecks(made, enc, ctx, hits) {
  if (made.status === 413) return [skip('bundle.fetched', 'the document is too large for one bundle (413): its original and its report download apart')];
  const out = [];
  const type = String(made.headers?.['content-type'] || '');
  const disposition = String(made.headers?.['content-disposition'] || '');
  const named = disposition.includes(String(enc?.id)) && !(collapse(enc?.title) && disposition.includes(String(enc.title)));
  out.push(check('bundle.fetched', made.status === 200 && /zip/i.test(type) && named,
    `GET bundle answered ${made.status}, ${type || 'no type'}, ${named ? 'an attachment named by the document\'s id' : 'not named by the document\'s id alone'}`));
  if (made.status !== 200) return out;
  let entries;
  try {
    entries = readZip(made.bytes);
  } catch (error) {
    out.push(check('bundle.record', false, `the zip could not be read: ${error.message}`));
    return out;
  }
  const byName = new Map(entries.map(entry => [entry.name, entry.data]));
  const parse = name => {
    try {
      return byName.has(name) ? JSON.parse(byName.get(name).toString('utf8')) : null;
    } catch {
      return null;
    }
  };
  const record = parse('record.json');
  const manifest = parse('manifest.json');
  const recordSha = byName.has('record.json') ? sha256(byName.get('record.json')) : null;
  const listed = (Array.isArray(manifest?.files) ? manifest.files : []).find(file => file?.path === 'record.json');
  const recordOk = isObject(record) && record.format === BUNDLE_FORMAT && recordSha !== null && listed?.sha256 === recordSha;
  out.push(check('bundle.record', recordOk, recordOk ? `record.json (${BUNDLE_FORMAT}) beside manifest.json, which names its sha256`
    : `record.json ${isObject(record) ? `of format ${JSON.stringify(record.format)}` : 'missing or unreadable'}; manifest.json ${listed ? (listed.sha256 === recordSha ? 'names it' : 'names another sha256') : 'does not list it'}`));
  // release 3.1 (R4-7; regress-2): the AMA's line as record.json's "notice" and as NOTICE.txt - the line and a line
  // break - which manifest.json names with its sha256 (studio/record_bundle.py)
  const notice = byName.get('NOTICE.txt');
  const noticeListed = (Array.isArray(manifest?.files) ? manifest.files : []).find(file => file?.path === 'NOTICE.txt');
  const noticeWhy = [];
  if (!isObject(record) || record.notice !== amaLine()) noticeWhy.push('record.json\'s notice is not the AMA\'s line');
  if (!notice) noticeWhy.push('there is no NOTICE.txt');
  else if (notice.toString('utf8') !== `${amaLine()}\n`) noticeWhy.push('NOTICE.txt is not the AMA\'s line and a line break');
  if (notice && noticeListed?.sha256 !== sha256(notice)) noticeWhy.push('manifest.json does not name NOTICE.txt with its sha256');
  out.push(check('ama.bundle', noticeWhy.length === 0, noticeWhy.length ? noticeWhy.join('; ')
    : 'record.json\'s notice and NOTICE.txt are the AMA\'s line as studio/ama.py writes it, NOTICE.txt named in manifest.json'));
  if (!isObject(record)) return out;
  const shape = shapeProblems(record.document, contract().encounter);
  out.push(check('bundle.record.contract', shape.length === 0, shape.length
    ? `record.json's document: ${shape.length} difference(s) from customer-contract.json: ${describeProblems(shape)}`
    : 'record.json\'s document carries every key customer-contract.json lists and nothing else'));
  const document = recordDocumentProblems(record.document, enc);
  out.push(check('bundle.record.document', document.length === 0, document.length ? document.slice(0, 5).join('; ')
    : `record.json's document carries the page's ${diagnosesOf(enc).length} diagnosis(es), pointers, found answers, earlier answers and date`));
  const round = recordRoundProblems(record, enc);
  out.push(check('bundle.record.round', round.length === 0, round.length ? round.join('; ')
    : (diagnosesOf(enc).length ? `record.json's round ${enc?.round?.number} lists the page's diagnoses` : 'the page shows no diagnosis')));
  addQuotes(ctx.scan, record.document);
  for (const item of Array.isArray(record.rounds) ? record.rounds : []) addQuotes(ctx.scan, item);
  scanJson(record, withFormats(ctx.scan, [BUNDLE_FORMAT]), 'bundle record.json', hits);
  return out;
}

// A scan context that also sets aside the record formats a file names itself by (record.json's 'format' value is the
// record's own name, as a report's format line is, which customer-denylist.json's 'allowed' list carries for reports).
function withFormats(scan, formats) {
  return { ...scan, allowed: [...new Set([...scan.allowed, ...formats])].sort((a, b) => b.length - a.length) };
}

// --- the practice export (I7; D-X-76: export_workspace on the test instance, scanned where it was written) ------------

// Every entry under ``root``, as a path relative to it with '/' separators, sorted: {name, link}. A symbolic link is
// listed and never followed or read.
function filesUnder(root) {
  const out = [];
  const visit = relative => {
    for (const entry of fs.readdirSync(path.join(root, relative), { withFileTypes: true })) {
      const name = relative ? `${relative}/${entry.name}` : entry.name;
      if (entry.isSymbolicLink()) out.push({ name, link: true });
      else if (entry.isDirectory()) visit(name);
      else if (entry.isFile()) out.push({ name, link: false });
    }
  };
  visit('');
  return out.sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
}

// SHA256SUMS against the files (record_bundle._export_into: every file but itself, '<sha256>  <path>' a line): each
// listed once with its sha256, none missing, none extra, no link; [] when it holds.
function sumsProblems(root, files) {
  let text;
  try {
    text = fs.readFileSync(path.join(root, 'SHA256SUMS'), 'utf8');
  } catch {
    return ['there is no SHA256SUMS'];
  }
  const problems = [];
  const listed = new Map();
  for (const line of text.split('\n').filter(Boolean)) {
    const match = /^([0-9a-f]{64}) {2}(.+)$/.exec(line);
    if (!match || listed.has(match[2])) problems.push('a SHA256SUMS line is malformed or repeated');
    else listed.set(match[2], match[1]);
  }
  for (const file of files) {
    if (file.name === 'SHA256SUMS') continue;
    if (file.link) {
      problems.push(`${file.name} is a symbolic link`);
      continue;
    }
    const want = listed.get(file.name);
    if (!want) problems.push(`${file.name} is not listed`);
    else if (want !== sha256(fs.readFileSync(path.join(root, file.name)))) problems.push(`${file.name}: not the sha256 listed`);
    listed.delete(file.name);
  }
  for (const name of listed.keys()) problems.push(`${name} is listed and is not there`);
  return problems;
}

// One document's folder in the practice export against what the walk last read of it (its evidence's encounter
// summary): record.json of its format, held to the customer contract, carrying the walk's diagnoses (line, code, status,
// decision), found answers and earlier answers' kinds, its round listing its diagnoses; manifest.json naming each of the
// folder's files with its sha256; [] when it holds.
function exportDocumentProblems(root, doc) {
  const home = `documents/${doc.encounter_id}`;
  const read = name => {
    try {
      return JSON.parse(fs.readFileSync(path.join(root, home, name), 'utf8'));
    } catch {
      return null;
    }
  };
  const problems = [];
  const record = read('record.json');
  if (!isObject(record) || record.format !== BUNDLE_FORMAT) return ['its record.json is missing, unreadable or of another format'];
  const shape = shapeProblems(record.document, contract().encounter);
  if (shape.length) problems.push(`its record.json's document: ${shape.length} difference(s) from customer-contract.json: ${describeProblems(shape, 3)}`);
  const summary = isObject(doc.encounter) ? doc.encounter : {};
  const exported = diagnosesOf(record.document).map(item => [item.line ?? null, item.code, item.status, isObject(item.decision) ? item.decision.action : null]);
  const walked = (Array.isArray(summary.diagnoses) ? summary.diagnoses : []).map(item => [item.line ?? null, item.code, item.status, item.decision ?? null]);
  if (JSON.stringify(exported) !== JSON.stringify(walked)) problems.push(`its diagnoses ${JSON.stringify(exported)}, the walk's last read ${JSON.stringify(walked)}`);
  const found = (Array.isArray(record.document?.questions) ? record.document.questions : [])
    .filter(question => foundOf(question)).map(question => [question.id ?? null, foundOf(question).id ?? null, foundOf(question).state ?? null]);
  const walkedFound = (Array.isArray(summary.found) ? summary.found : []).map(item => [item.question, item.found, item.state]);
  if (JSON.stringify(found) !== JSON.stringify(walkedFound)) problems.push('its found answers are not the ones the walk last read');
  const kinds = (Array.isArray(record.document?.answers) ? record.document.answers : []).map(item => [item?.kind ?? null, item?.id ?? null]);
  const walkedKinds = (Array.isArray(summary.answer_kinds) ? summary.answer_kinds : []).map(item => [item.kind ?? null, item.id ?? null]);
  if (JSON.stringify(kinds) !== JSON.stringify(walkedKinds)) problems.push('its earlier answers are not the ones the walk last read');
  problems.push(...recordRoundProblems(record, record.document));
  // release 3.1 (R4-7; regress-2): what its bundle holds - the AMA's line as record.json's notice and as NOTICE.txt
  if (record.notice !== amaLine()) problems.push('its record.json\'s notice is not the AMA\'s line');
  let notice = null;
  try {
    notice = fs.readFileSync(path.join(root, home, 'NOTICE.txt'), 'utf8');
  } catch {
    notice = null;
  }
  if (notice !== `${amaLine()}\n`) problems.push(notice === null ? 'it holds no NOTICE.txt' : 'its NOTICE.txt is not the AMA\'s line and a line break');
  const manifest = read('manifest.json');
  const named = new Map((Array.isArray(manifest?.files) ? manifest.files : []).filter(isObject).map(item => [item.path, item.sha256]));
  if (!isObject(manifest) || manifest.format !== BUNDLE_FORMAT || manifest.document !== doc.encounter_id) problems.push('its manifest.json is missing, unreadable or names another document');
  const own = filesUnder(path.join(root, home)).filter(file => file.name !== 'manifest.json');
  for (const file of own) {
    if (file.link) problems.push(`${file.name} is a symbolic link`);
    else if (named.get(file.name) !== sha256(fs.readFileSync(path.join(root, home, file.name)))) problems.push(`${file.name} is not named in its manifest with its sha256`);
  }
  if (named.size !== own.length) problems.push(`its manifest names ${named.size} file(s) for the ${own.length} there`);
  return problems;
}

// The practice export's checks (I7) for the documents an earlier walk evidence names; ``texts`` are those documents'
// own text (set aside from the scan). {checks, hits, documents}.
function practiceExportChecks(folder, earlier, texts = []) {
  const root = path.resolve(folder);
  const checks = [];
  const hits = [];
  let files = [];
  try {
    files = filesUnder(root);
  } catch (error) {
    return { checks: [check('export.read', false, `the export cannot be read: ${String(error.message).split('\n')[0]}`)], hits, documents: [] };
  }
  let manifest = null;
  try {
    manifest = JSON.parse(fs.readFileSync(path.join(root, 'manifest.json'), 'utf8'));
  } catch {
    manifest = null;
  }
  checks.push(check('export.manifest', isObject(manifest) && manifest.format === PRACTICE_FORMAT,
    isObject(manifest) ? `manifest.json of format ${JSON.stringify(manifest.format)}` : 'there is no readable manifest.json'));
  // release 3.1 (R4-7; regress-2): the AMA's line as the manifest's "notice" and as NOTICE.txt beside the tables (each
  // document's folder carries its own: exportDocumentProblems)
  const rootNotice = (() => {
    try {
      return fs.readFileSync(path.join(root, 'NOTICE.txt'), 'utf8');
    } catch {
      return null;
    }
  })();
  const noticeWhy = [...(isObject(manifest) && manifest.notice === amaLine() ? [] : ['manifest.json\'s notice is not the AMA\'s line']),
    ...(rootNotice === `${amaLine()}\n` ? [] : [rootNotice === null ? 'there is no NOTICE.txt beside the tables' : 'NOTICE.txt is not the AMA\'s line and a line break'])];
  checks.push(check('ama.practice', noticeWhy.length === 0, noticeWhy.length ? noticeWhy.join('; ')
    : 'manifest.json\'s notice and NOTICE.txt beside the tables are the AMA\'s line as studio/ama.py writes it'));
  const sums = sumsProblems(root, files);
  checks.push(check('export.sums', sums.length === 0, sums.length ? sums.slice(0, 6).join('; ') : `SHA256SUMS names each of the ${files.length - 1} file(s) with its sha256`));
  const walked = (Array.isArray(earlier?.documents) ? earlier.documents : []).filter(doc => typeof doc?.encounter_id === 'string' && UUID_TEXT.test(doc.encounter_id));
  checks.push(check('export.documents', walked.length > 0, `${walked.length} walked document(s) to find in the export`));
  const documents = walked.map(doc => {
    const problems = exportDocumentProblems(root, doc);
    return { encounter_id: doc.encounter_id, file: doc.file ?? null, problems };
  });
  for (const doc of documents) {
    checks.push(check(`export.document.${doc.encounter_id}`, doc.problems.length === 0, doc.problems.length ? doc.problems.slice(0, 6).join('; ')
      : 'its record.json carries what the walk last read, its manifest names its files'));
  }
  const shown = walked.filter(doc => (Array.isArray(doc.encounter?.diagnoses) ? doc.encounter.diagnoses : []).length > 0).length;
  checks.push(check('export.diagnoses', shown > 0, shown ? `${shown} document(s) carry diagnoses in the export` : 'no walked document carries a diagnosis: I7 is not shown'));
  const ctx = withFormats(scanContext({ documentText: texts.join('\n') }), [BUNDLE_FORMAT, PRACTICE_FORMAT]);
  for (const doc of walked) {
    let record = null;
    try {
      record = JSON.parse(fs.readFileSync(path.join(root, 'documents', doc.encounter_id, 'record.json'), 'utf8'));
    } catch {
      record = null;
    }
    if (!isObject(record)) continue;
    addQuotes(ctx, record.document);
    for (const item of Array.isArray(record.rounds) ? record.rounds : []) addQuotes(ctx, item);
    scanJson(record, ctx, `documents/${doc.encounter_id}/record.json`, hits);
  }
  for (const name of EXPORT_SCANNED_TABLES) {
    if (!files.some(file => file.name === name && !file.link)) {
      checks.push(check(`export.${name}`, false, `${name} is not in the export`));
      continue;
    }
    scanFile(fs.readFileSync(path.join(root, name), 'utf8'), ctx, name, hits);
  }
  checks.push(...checkScan('scan.export', hits, `the practice export's records and tables (${EXPORT_SCANNED_TABLES.join(', ')})`));
  return { checks, hits, documents };
}

// I7's parts over an earlier walk's documents: every document's page and record.json passed, its PDF reports named its
// diagnoses where it had any, and some document had a diagnosis; {ok, why}.
function walkI7(earlier) {
  const docs = Array.isArray(earlier?.documents) ? earlier.documents : [];
  const why = [];
  if (!docs.length) why.push('the walk evidence holds no document');
  docs.forEach(doc => {
    const part = isObject(doc?.i7) ? doc.i7 : null;
    const name = doc?.file ?? doc?.encounter_id ?? '?';
    if (!part) {
      why.push(`${name}: no I7 parts in its evidence`);
      return;
    }
    for (const key of ['page', 'record_json']) {
      if (!part[key]?.ran || (part[key]?.failed || []).length) why.push(`${name}: ${key} ${part[key]?.ran ? `failed (${part[key].failed.slice(0, 3).join(', ')})` : 'not checked'}`);
    }
    if ((part.reports?.failed || []).length || (part.diagnoses_shown && !part.reports?.ran)) why.push(`${name}: the PDF reports ${part.reports?.ran ? 'did not name its diagnoses' : 'were not read for its diagnoses'}`);
  });
  if (!docs.some(doc => doc?.i7?.diagnoses_shown)) why.push('no walked document showed a diagnosis');
  return { ok: why.length === 0, why };
}

// The PDF reports' wording (I7's denylist over the PDFs): ops/scan_customer.py's evidence for the walked encounters -
// its own result pass, and every walked encounter scanned; {ok, why}.
function scanEvidenceI7(scan, earlier) {
  if (!isObject(scan)) return { ok: false, why: ['no ops/scan_customer.py evidence was given (--scan-evidence): the PDF reports\' wording is unscanned'] };
  const why = [];
  if (scan.schema !== SCAN_EVIDENCE_SCHEMA) why.push(`the scan evidence is of schema ${JSON.stringify(scan.schema)}`);
  if (scan.result !== 'pass') why.push(`the scan's result is ${JSON.stringify(scan.result)}`);
  const scanned = new Set((Array.isArray(scan.encounters) ? scan.encounters : []).map(item => item?.id));
  const missing = (Array.isArray(earlier?.documents) ? earlier.documents : []).map(doc => doc?.encounter_id).filter(id => !scanned.has(id));
  if (missing.length) why.push(`${missing.length} walked encounter(s) not scanned`);
  return { ok: why.length === 0, why };
}

// The export mode (--practice-export): no browser and no sign-in. Writes OUT/evidence.json (schema
// cpt-studio-walk-export-evidence@1) with i7_passed - the walk's I7 parts, the export's checks and the PDF scan's
// evidence all holding - and a5_found_answer_changed, a5_encounters (the uploads whose found answer was changed and seen
// whole) and base_url carried from the walk evidence, which the judge reads (judge.py: format_pair.walk; the base_url
// held to the port the format pair's scored exports name, and A5 to the A5 document's scored upload - lane M repair
// rounds 1 and 2, findings M-r1-paidsafety-1, M-r2-repairs-3, M-r2-paid-8). Exit 0 when I7 is shown, 1 otherwise, 2 on
// a usage error.
async function runPracticeExport(opts) {
  let earlier;
  let earlierBytes;
  let scan = null;
  let scanBytes = null;
  let texts = [];
  try {
    earlierBytes = fs.readFileSync(opts.evidence);
    earlier = JSON.parse(earlierBytes.toString('utf8'));
    if (!isObject(earlier) || earlier.schema !== EVIDENCE_SCHEMA) throw new UsageError(`--evidence ${opts.evidence} is not a walk evidence (${EVIDENCE_SCHEMA})`);
    if (opts.scanEvidence !== null) {
      scanBytes = fs.readFileSync(opts.scanEvidence);
      scan = JSON.parse(scanBytes.toString('utf8'));
    }
    // the documents' own text only: their dates are not read here
    if (opts.docs) texts = documentsOf(opts.docs, { serviceDate: '2000-01-01', insurance: 'unknown' }).map(doc => doc.text).filter(Boolean);
    if (fs.existsSync(path.join(opts.out, 'evidence.json'))) throw new UsageError(`${opts.out} already holds evidence.json; use a fresh --out directory`);
    denylist();
    contract();
  } catch (error) {
    const said = error instanceof UsageError ? error.message : `cannot read the inputs: ${String(error.message).split('\n')[0]}`;
    process.stderr.write(`walk: ${said}\n${USAGE}\n`);
    return 2;
  }
  fs.mkdirSync(opts.out, { recursive: true });
  const started = isoNow();
  const result = practiceExportChecks(opts.practiceExport, earlier, texts);
  const walked = walkI7(earlier);
  const scanned = scanEvidenceI7(scan, earlier);
  const exportOk = result.checks.every(item => item.status !== 'fail');
  const evidence = {
    schema: EXPORT_EVIDENCE_SCHEMA, run_id: `walk-export-${started.replace(/[-:.]/g, '')}-${crypto.randomBytes(4).toString('hex')}`,
    started_at: started, finished_at: isoNow(), export: path.resolve(opts.practiceExport),
    walk_evidence: { path: path.resolve(opts.evidence), sha256: sha256(earlierBytes), run_id: earlier.run_id ?? null },
    base_url: typeof earlier.base_url === 'string' ? earlier.base_url : null,  // the instance the walk ran on
    scan_evidence: scan === null ? null : { path: path.resolve(opts.scanEvidence), sha256: sha256(scanBytes), result: scan.result ?? null },
    checks: result.checks, documents: result.documents,
    i7: { walk: walked, export: { ok: exportOk, failed: result.checks.filter(item => item.status === 'fail').map(item => item.id) }, pdf_scan: scanned },
    i7_passed: walked.ok && exportOk && scanned.ok,
    a5_found_answer_changed: earlier.a5_found_answer_changed === true,
    a5_encounters: a5Encounters(earlier),
  };
  const file = path.join(opts.out, 'evidence.json');
  fs.writeFileSync(file, `${JSON.stringify(evidence, null, 2)}\n`, { mode: 0o600 });
  process.stdout.write(`evidence: ${file}\n${JSON.stringify({ i7_passed: evidence.i7_passed, a5_found_answer_changed: evidence.a5_found_answer_changed })}\n`);
  return evidence.i7_passed ? 0 : 1;
}

// --- the scorer's reading of a PDF (R3-18: score.py --document) ----------------------------------------------------

// The scorer's --document for a PDF view, from the walk's own reading of it with the viewer's pinned library:
// {kind: 'pdf', pages: [[{str, transform, width, hasEOL}, ...], ...]}, the items exactly as the viewer is given them
// (ops/eval/quote_match.py reads them as the walk does); an Error for a reading that failed.
function scorerDocument(reading) {
  if (!isObject(reading) || reading.error || !Array.isArray(reading.pages)) {
    throw new Error(reading?.error || 'the document was not read');
  }
  return { kind: 'pdf', pages: reading.pages.map(page => (Array.isArray(page?.items) ? page.items : [])
    .map(item => ({ str: item.str, transform: item.transform, width: item.width, hasEOL: item.hasEOL === true }))) };
}

// With --readings DIR, the walk writes the scorer's --document of each walked document whose view is a PDF (its own
// upload's bytes, else - a Word file - the PDF the view serves, fetched in the page with the member's session): DIR/
// <title>.reading.json, written once (0600). It holds the document's words: for a gate document DIR is inside the seal.
// A text or pasted document needs none (the scorer reads its text from the export).
async function writeReading(page, enc, doc, dir) {
  if (enc?.document?.view_media_type !== 'application/pdf') return { skipped: 'the view is not a PDF: the scorer reads the text from the export' };
  const document = scorerDocument(await documentReading(page, enc, doc.ext === '.pdf' ? doc.data : null));
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, `${safeName(doc.title)}.reading.json`);
  fs.writeFileSync(file, `${JSON.stringify(document)}\n`, { mode: 0o600, flag: 'wx' });
  return { file, pages: document.pages.length };
}

// --- what I7 and A5 read of a document's checks ----------------------------------------------------------------------

// Whether a check id names one of ``prefixes`` (a round-2 or approved check named so too): a prefix ending in '.' names
// a family, any other names a check and its sub-checks.
function namesCheck(id, prefixes) {
  const bare = String(id).replace(/^(?:round2|approved)\./, '');
  return prefixes.some(prefix => (prefix.endsWith('.') ? bare.startsWith(prefix) : bare === prefix || bare.startsWith(`${prefix}.`)));
}

// I7's parts for one document (8.2 I7): each {ran, failed} over its checks - the page (JSON, DOM, contract, denylist),
// the two PDF reports naming the diagnoses, record.json - and whether a diagnosis was served at all.
function i7Of(record) {
  const part = prefixes => {
    const mine = (record.checks || []).filter(item => namesCheck(item.id, prefixes));
    return { ran: mine.some(item => item.status !== 'skip'), failed: mine.filter(item => item.status === 'fail').map(item => item.id) };
  };
  return { page: part(I7_PAGE), reports: part(I7_REPORTS), record_json: part(I7_RECORD), diagnoses_shown: (record.diagnoses_seen || 0) > 0 };
}

// Whether a document's change of a found answer is shown whole (A5): sent as one change, saved, its new round, the
// record listing it, and the activity's sentence.
function a5Of(record) {
  const ids = ['change.request', 'change.saved', 'change.new_round', 'change.recorded', 'change.activity'];
  return ids.every(id => (record.checks || []).some(item => item.id === id && item.status === 'pass'));
}

// The uploads (encounter ids) of a walk evidence whose found answer was changed and seen whole (a5Of, found_change
// .changed): the export mode carries them, and the judge holds A5 to the A5 document's scored upload being one of them -
// never a change made on an INVALID attempt's path, or on another server's document (lane M repair round 2, findings
// M-r2-repairs-3, M-r2-paid-8).
function a5Encounters(evidence) {
  return (Array.isArray(evidence?.documents) ? evidence.documents : [])
    .filter(doc => doc?.found_change?.changed === true && typeof doc.encounter_id === 'string' && UUID_TEXT.test(doc.encounter_id))
    .map(doc => doc.encounter_id);
}

const REPORT_STATUS = { draft: 'DRAFT · REVIEW REQUIRED', approved: 'APPROVED CODES' };
// the running block: the brand, CPT STUDIO, the status, the identity line, and the footer note with the page number
const RUNNING_LINES = 5;

function exportChecks(item, enc, label) {
  if (item.error) return [check(`export.${label}`, false, item.error)];
  const pages = Array.isArray(item.pages) ? item.pages : [];
  const heads = pages.map(text => String(text).split('\n').slice(0, RUNNING_LINES).map(line => line.trim()));
  const asked = exportRequestProblems(item.body, enc, label);
  const out = [
    check(`export.${label}`, item.status === 201 && item.size > 0 && /\.pdf$/i.test(item.filename || item.suggested || ''),
      `POST answered ${item.status}; ${item.size} bytes saved as ${item.suggested}`),
    check(`export.${label}.request`, asked.length === 0, asked.length ? `the page posted ${asked.join('; ')}`
      : `the page posted ${label}, pdf, round ${enc?.round?.number}`),
    check(`export.${label}.same_bytes`, item.refetch?.status === 200 && item.refetch.sha256 === item.sha256,
      item.refetch ? `the second download answered ${item.refetch.status}, ${item.refetch.size} bytes, ${item.refetch.sha256 === item.sha256 ? 'the same bytes' : 'other bytes'}`
        : 'the report named no download_url to fetch again'),
    check(`export.${label}.read`, !item.read_error && pages.length > 0, item.read_error || `${pages.length} page(s) read`),
    check(`export.${label}.synthetic`, heads.length > 0
      && heads.every(lines => lines.some(line => line.startsWith('Synthetic data · Not for billing or claims')) && lines.includes(REPORT_STATUS[label])),
    `every page's running header and footer mark it synthetic, not for billing, and ${REPORT_STATUS[label]}`),
  ];
  // release 3.1 (R4-7; regress-2): every page carries the AMA's line whole, on the line right after its running block
  // (studio/physician_pdf.py draws it under the footer) - a report drawn before release 3.1 has body text there
  const unlined = pages.map((text, index) => [index + 1, (String(text).split('\n')[RUNNING_LINES] || '').trim()])
    .filter(([, line]) => line !== amaLine()).map(([number]) => number);
  out.push(check(`ama.export.${label}`, pages.length > 0 && unlined.length === 0, pages.length === 0 ? 'no page was read'
    : unlined.length ? `page(s) ${unlined.slice(0, 8).join(', ')} of ${pages.length} carry no AMA line after the running block`
      : `every page carries the AMA's line, as studio/ama.py writes it, after its running block`));
  const codes = label === 'approved' ? (enc.codes || []).filter(code => code.decision?.action === 'approve') : enc.codes || [];
  const absent = codes.filter(code => !(item.text || '').includes(String(code.code))).map(code => code.code);
  out.push(check(`export.${label}.codes`, absent.length === 0, absent.length ? `missing ${absent.join(', ')}` : `names its ${codes.length} code(s)`));
  // release 3 (R3-17; D-X-76): the draft lists every diagnosis, the approved report the approved ones (none when the
  // document has none: release 2's report, unchanged)
  const diagnoses = label === 'approved' ? diagnosesOf(enc).filter(dx => dx.decision?.action === 'approve') : diagnosesOf(enc);
  if (diagnoses.length) {
    const unnamed = diagnoses.filter(dx => !showsToken(item.text || '', dx.code)).map(dx => dx.code);
    out.push(check(`export.${label}.diagnoses`, unnamed.length === 0, unnamed.length ? `missing the diagnosis(es) ${unnamed.join(', ')}`
      : `names its ${diagnoses.length} ${label === 'approved' ? 'approved ' : ''}diagnosis(es)`));
  }
  const drawn = exportOptionsProblems(item.options, enc);
  out.push(check(`export.${label}.options`, drawn.length === 0, drawn.length ? drawn.join('; ')
    : `the draft group has no Excel button; the approved group's one is ${enc?.readiness?.approved === true ? 'offered' : 'disabled: no approved line'}`));
  return out;
}

// One document through the page. The upload and its first round must work for anything after them to mean something;
// every later step (the answer, the approval, each export, the viewport, the operator gate) is its own: one that throws
// is recorded as its own failed check and the walk goes on with the next step, so one run gathers all it can.
async function verifyDocument(page, ctx, sessions, doc, opts = {}) {
  const mode = opts.mode === 'answers-file' ? 'answers-file' : 'upload';
  const record = { file: doc.name, format: doc.ext.slice(1), sha256: doc.sha256, size: doc.size, service_date: doc.serviceDate,
    insurance: doc.insurance, encounter_id: null, mode, result: null, reasons: [], checks: [], phases: [], rounds: [],
    answered: null, answers_file: null, found_change: null, approved: null, diagnosis_approved: null, bundle: null,
    answering: null, diagnoses_seen: 0, document_reading: null, downloads: [], viewport: null, encounter: null, i7: null,
    billing: null, views: null, error: null, started_at: isoNow(), finished_at: null };
  const add = (...items) => record.checks.push(...items);
  const step = async (name, run) => {
    try {
      await run();
    } catch (error) {
      add(check(`${name}.completed`, false, `the step stopped: ${String(error && error.message || error).split('\n')[0]}`));
    } finally {
      await closeDialogs(page);  // a dialog a failed step left open would make the rest of the page inert
    }
  };
  ctx.scan = scanContext({ documentText: doc.text, allowed: [new URL(ctx.base).host] });
  ctx.hits = { json: [], header: [], dom: [], file: [], bundle: [] };
  ctx.contract = new Set();
  let enc = null;
  let approvedRow = null;  // the row the approve step decided: the undo step undoes it
  let approvedDiagnosis = null;  // release 3: the diagnosis the diagnosis step approved, which its undo undoes
  // release 3 (D-X-76): the answer step's page, read at the first poll of any wait that meets it
  const watch = { onPhase: async polled => {
    if (polled?.progress?.phase !== 'answering' || record.answering) return;
    record.answering = await answeringOnPage(page, ctx, polled).catch(error => ({ error: String(error && error.message || error).split('\n')[0] }));
  } };
  const saw = current => { record.diagnoses_seen = Math.max(record.diagnoses_seen, diagnosesOf(current).length); };
  // Release 4 (round 2 of lane RL, RL-r2-0-3): the practice's activity CSV as it stands right before this upload, so the
  // row its charge adds is told from every row an earlier document of the same title left (billing.csv.charge)
  let csvBefore = null;
  // Release 4 (round 3 of lane RL, RL-r3-0-0): in the answers-file mode, the document's ledger rows as they stand before
  // the walk's round (documentRowsFor, every page back to its upload; the 'billing.before' step), which billing.later
  // holds the charges after that round to
  let rowsBefore = null;
  try {
    if (mode === 'answers-file') {
      // the encounter the answers file is for, as it stands: no upload, its round as served
      record.encounter_id = opts.encounter;
      enc = await waitForRound(page, ctx, opts.encounter, record, null, watch);
      record.rounds.push(enc.round || null);
      add(check('progress.done', enc.progress?.phase === 'done', `the round shown ended ${enc.progress?.phase}`));
    } else {
      if (isObject(ctx.session?.billing)) {
        csvBefore = await readBillingCsv(page, ctx, ctx.scan).catch(error => ({ status: null, error: String(error && error.message || error).split('\n')[0] }));
      }
      const uploaded = await uploadDocument(page, ctx, doc);
      record.encounter_id = uploaded.id;
      add(check('upload.created', uploaded.status === 201 && !!uploaded.id, `POST /api/encounters answered ${uploaded.status}`));
      add(...priceLineChecks(ctx.session, uploaded.price_line));  // release 4 (CONTRACT D)
      if (!uploaded.id) throw new Error('no encounter was created');
      enc = await waitForRound(page, ctx, uploaded.id, record, null, watch);
      record.rounds.push(enc.round || null);
      add(check('progress.done', enc.progress?.phase === 'done', `the first round ended ${enc.progress?.phase}`
        + (enc.progress?.error?.text ? `: ${enc.progress.error.text}` : '')));
    }
    saw(enc);
    add(...jsonChecks(enc, doc));
    add(...domChecks(enc, await viewFor(page, ctx, enc), ctx.base));
  } catch (error) {
    record.error = String(error && error.message || error).split('\n')[0];
  }
  const who = () => collapse(ctx.session?.user?.label);
  // Release 3 (D-X-76; decisions-2 Q9): the answers file in ONE send - the found answers used, the key's answers typed,
  // the corrected date beside them - then its round and what it records.
  const sendTheAnswersFile = async () => {
    const file = opts.answersFile;
    if (enc.progress?.phase !== 'done') {
      add(skip('answers.file', 'the round did not finish'));
      return;
    }
    add(check('answers.file.round', enc.round?.number === file.round, `the page shows round ${enc.round?.number}; the file answers round ${file.round}`));
    if (enc.round?.number !== file.round) return;
    let send = file;
    if (file.service_date && enc.can_correct_date !== true) {
      add(check('answers.file.date', false, 'the file corrects the date of service and the page offers no correction (ICD-10 off, or the member may not)'));
      send = { ...file, service_date: null };
    }
    await viewFor(page, ctx, enc);
    const before = enc;
    const made = await sendAnswersFile(page, ctx, enc, send);
    record.answers_file = { round: file.round, answers: file.answers.length, used: made.used, use_all: made.use_all,
      typed: made.typed, skipped: made.skipped, date: made.date, button: made.button, status: made.status };
    if (made.status === null) {
      add(skip('answers.file', 'the file gives nothing to send for the questions shown'));
      return;
    }
    const asked = answersFileRequestProblems(made.body, before, send, made);
    add(check('answers.file.request', asked.length === 0, asked.length ? `the page posted ${asked.join('; ')}`
      : `one send: ${made.used.length} found answer(s) used${made.use_all ? ' (Use all found answers)' : ''}, ${made.typed.length} answer(s) of the file typed${made.date ? ', the corrected date of service' : ''}`));
    add(check('answers.file.sent', made.status === 201, `POST answers answered ${made.status}`));
    enc = await waitForRound(page, ctx, enc.id, record, before.round?.number ?? 0, watch);
    saw(enc);
    record.rounds.push(enc.round || null);
    const recorded = answersFileRoundProblems(before, enc, send, made);
    add(check('answers.file.recorded', recorded.length === 0, recorded.length ? recorded.join('; ')
      : `round ${enc.round?.number} (answers) lists every answer sent, the used found answers and the corrected date`));
    const sentences = [...(made.used.length ? [`${who()} used ${made.used.length} ${made.used.length === 1 ? 'answer' : 'answers'} found in the document.`] : []),
      ...(made.date ? [`${who()} ${ACTIVITY_DATE}`] : [])];
    if (sentences.length) {
      const missing = sentences.filter(sentence => !activityHas(enc, sentence));
      add(check('answers.file.activity', missing.length === 0, missing.length ? `the History lacks ${missing.length} of its sentence(s) (R3-17)`
        : 'the History says what he used and corrected'));
    }
    add(...jsonChecks(enc, doc).map(entry => ({ ...entry, id: `round2.${entry.id}` })));
    add(...domChecks(enc, await viewFor(page, ctx, enc), ctx.base).map(entry => ({ ...entry, id: `round2.${entry.id}` })));
  };
  // Release 4 (the lead's R4-2): the price stored at upload is the price charged; billing is on for this document when
  // the session served a block as it was uploaded (an upload under billing off is never billable)
  const billed = isObject(ctx.session?.billing) ? ctx.session.billing.price_cents : null;
  if (enc && billed !== null && mode === 'upload') {
    // release 4 (R4-2): the first round's row - one charge of the price when it was written done, else one not-charged row
    await step('billing.charge', async () => {
      const phase = enc.progress?.phase;
      const read = await billingLedgerFor(page, ctx, enc);
      const problems = read.status === 200 ? chargeProblems(read.ledger, enc, billed, phase) : [`GET /api/billing answered ${read.status}`];
      record.billing = { price_cents: billed, phase, rows: (read.ledger || []).filter(row => row?.document?.id === enc.id).length,
        waited_ms: read.waited_ms };
      add(check('billing.charge', problems.length === 0, problems.length ? problems.join('; ')
        : phase === 'done' ? `charged once, ${dollarsOf(-billed)}, when its first round finished` : `not charged: its round ${phase === 'failed' ? 'failed' : 'was stopped'}`));
    });
  }
  if (enc) {
    // release 3 (R3-18): the scorer's --document of a PDF, where --readings names a folder
    await step('reading', async () => {
      if (!opts.readings) return;
      const made = await writeReading(page, enc, doc, opts.readings);
      record.document_reading = made.file ? { file: made.file, pages: made.pages } : null;
      add(made.skipped ? skip('reading.written', made.skipped)
        : check('reading.written', made.pages > 0, `the scorer's reading of the PDF: ${made.pages} page(s), written to ${made.file}`));
    });
    await step('quotes', async () => {
      // every quote chosen through the page: its words marked on its page (or, from it, onto the next), or the note says
      // they could not be found; nothing marked on another page (quoteMarkChecks)
      const view = (enc.document || {}).view_media_type;
      if (view !== 'application/pdf' && view !== 'text/plain') {
        add(skip('quotes.marks', 'the document has no view'));
        return;
      }
      if (!servedQuotes(enc).length) {
        add(skip('quotes.marks', 'no passage is quoted'));
        return;
      }
      await viewFor(page, ctx, enc);
      // the walk reads the PDF itself (D368 round 5): its own upload's bytes where it uploaded the PDF, else (a Word file's
      // view is the PDF it was converted to) the view address, fetched in the page with its own session
      const chosen = await chooseQuotes(page, enc, { bytes: doc.ext === '.pdf' ? doc.data : null });
      const made = quoteMarkChecks(chosen);
      record.quote_marks = made.data;
      add(made);
    });
    if (mode === 'answers-file' && billed !== null) {
      // Release 4 (round 3 of lane RL, RL-r3-0-0): the document's charges before the walk's round, right before its
      // answers are sent - every page of J2 back to the upload, since a first charge pushed past the first page is still
      // its charge (one read of the first page after the round passed a second charge so, and a never-billable document
      // charged by its answers round as "at most one"). A first charge still on its way is waited for as the upload run
      // waits for it (CHARGE_WAIT_MS from its round's end): while the round shown was written done less than
      // CHARGE_WAIT_MS ago by the server's own clock, the rest of it; when its served times cannot tell, all of it; for
      // a round that did not finish, not at all (no answers are sent to it). A read that fails records no count, and
      // billing.later fails on it; the answers are still sent.
      await step('billing.before', async () => {
        const age = Date.parse(enc.progress?.server_time) - Date.parse(enc.progress?.finished_at);
        const waitMs = enc.progress?.phase !== 'done' ? 0
          : Number.isFinite(age) ? Math.min(CHARGE_WAIT_MS, Math.max(0, CHARGE_WAIT_MS - age)) : CHARGE_WAIT_MS;
        rowsBefore = await documentRowsFor(page, ctx, enc, rows => rows.some(row => row.kind === 'document_charge'), waitMs);
      });
    }
    await step('answers', async () => {
      if (mode === 'answers-file') {
        await sendTheAnswersFile();
        return;
      }
      if (opts.holdAnswers) {
        add(skip('answers', 'held (--hold-answers): the doctor\'s answers are sent from an answers file once round 1 is read'));
        return;
      }
      if (enc.progress?.phase !== 'done' || !(enc.questions || []).length) {
        add(skip('answers', enc.progress?.phase === 'done' ? 'no question was asked' : 'the round did not finish'));
        return;
      }
      const before = enc.round?.number ?? 0;
      const answered = await answerFirstQuestion(page, ctx, enc);
      record.answered = { question: answered.question.id, status: answered.status };
      add(check('answers.sent', answered.status === 201, `POST answers answered ${answered.status}`));
      enc = await waitForRound(page, ctx, enc.id, record, before, watch);
      saw(enc);
      record.rounds.push(enc.round || null);
      add(check('answers.new_round', enc.round?.number > before && enc.round?.trigger === 'answers',
        `round ${enc.round?.number} (${enc.round?.trigger}) after round ${before}; it ended ${enc.progress?.phase}`));
      add(check('answers.recorded', (enc.answers || []).some(item => collapse(item.answer) === WALK_ANSWER
        && collapse(item.question) === collapse(answered.question.text)), 'the answer is listed with its question'));
      add(...jsonChecks(enc, doc).map(item => ({ ...item, id: `round2.${item.id}` })));
      add(...domChecks(enc, await viewFor(page, ctx, enc), ctx.base).map(item => ({ ...item, id: `round2.${item.id}` })));
    });
    // Release 3 (A5; R3-14): with --change-found, one earlier found answer changed in the walk's words through "Send
    // changes", its new round waited for, and the record read: the found answer gone, his words in its place, the
    // History's sentence. Only where asked: a change starts a paid round and moves the final codes, so live checks and
    // gate documents never make one (8.2 A5: proven on a DEV document of the format pair).
    await step('change', async () => {
      if (!opts.changeFound) return;
      const item = enc.progress?.phase === 'done' ? foundToChange(enc) : null;
      if (!item) {
        add(check('change.found', false, 'no found answer the member may change is listed: A5 is shown on a document with one (the A5 document)'));
        return;
      }
      await viewFor(page, ctx, enc);
      const before = enc;
      const made = await changeFoundAnswer(page, ctx, enc, item);
      record.found_change = { found_answer: item.id, withdrawn: (item.withdrawn ?? null) !== null, status: made.status, changed: false };
      const asked = changeRequestProblems(made.body, item);
      add(check('change.request', asked.length === 0, asked.length ? `the page posted ${asked.join('; ')}`
        : `the page posted one change of found answer ${item.id} in the walk's words, nothing beside it`));
      add(check('change.saved', made.status === 201, `POST answers answered ${made.status}`));
      enc = await waitForRound(page, ctx, enc.id, record, before.round?.number ?? 0, { ...watch, busyFirst: true });
      saw(enc);
      record.rounds.push(enc.round || null);
      add(check('change.new_round', enc.round?.number > before.round?.number && enc.round?.trigger === 'answers',
        `round ${enc.round?.number} (${enc.round?.trigger}) after round ${before.round?.number}; it ended ${enc.progress?.phase}`));
      const wrong = changeRecordProblems(enc, item);
      add(check('change.recorded', wrong.length === 0, wrong.length ? wrong.join('; ')
        : 'the changed found answer is no longer listed, and the walk\'s words are listed for its question as his'));
      add(check('change.activity', activityHas(enc, `${who()} ${ACTIVITY_CHANGED}`), `the History ${activityHas(enc, `${who()} ${ACTIVITY_CHANGED}`)
        ? 'says' : 'does not say'} that he changed an answer found in the document (R3-17)`));
      record.found_change.changed = a5Of(record);
      add(...domChecks(enc, await viewFor(page, ctx, enc), ctx.base).map(entry => ({ ...entry, id: `change.${entry.id}` })));
    });
    await step('approve', async () => {
      const ready = enc.progress?.phase === 'done'
        ? (enc.codes || []).find(code => code.status === 'ready' && !code.decision && (code.allowed_actions || []).includes('approve'))
        : null;
      if (!ready) {
        add(skip('approve', 'no READY code to approve'));
        return;
      }
      const made = await approve(page, ctx, enc, ready);
      add(check('approve.acknowledgement', made.shown.includes(collapse(ctx.session.acknowledgement)),
        `${REVIEW_DIALOG.label} (the label of the ${made.kind} ${REVIEW_DIALOG.box}) shows the session's acknowledgement`));
      const asked = decisionRequestProblems(made.body, enc, ready, ctx.session.acknowledgement);
      add(check('approve.request', asked.length === 0, asked.length ? `the page posted ${asked.join('; ')}`
        : `the page posted round ${enc.round?.number}, line ${ready.line}, ${ready.code}, approve, with the acknowledgement`));
      add(check('approve.saved', made.status === 201, `POST decisions answered ${made.status}`));
      const before = enc;
      const after = await getJson(page, ctx, `/api/encounters/${encodeURIComponent(enc.id)}`);
      enc = isObject(after.json) ? after.json : enc;
      const decided = servedRow(enc.codes, ready);
      record.approved = decided?.decision?.action === 'approve' ? rowName(ready) : null;
      approvedRow = record.approved ? ready : null;
      const wrong = approvalProblems(before, enc, ready);
      add(check('approve.recorded', wrong.length === 0, wrong.length ? wrong.join('; ')
        : `${rowName(ready)} approved on round ${enc.round?.number}, only the undo offered, the approved export offered, no other row changed`));
      const named = activityNaming(enc, ready);
      add(check('approve.activity', named.length > 0, named.length ? `the History names ${ready.line} ${ready.code}: ${JSON.stringify(named[named.length - 1])}`
        : `no History entry names ${ready.line} ${ready.code} (the line with its code)`));
      add(...domChecks(enc, await viewFor(page, ctx, enc), ctx.base).filter(item => item.id.startsWith('dom.codes'))
        .map(item => ({ ...item, id: `approved.${item.id}` })));
    });
    // Release 3 (R3-9; D-X-76): one READY diagnosis approved through the dialog with the session's
    // diagnosis_acknowledgement, so the approved report carries a diagnosis; none when no diagnosis is served.
    await step('diagnosis', async () => {
      const item = enc.progress?.phase === 'done' ? readyDiagnosis(enc) : null;
      if (!item) {
        add(skip('diagnosis', diagnosesOf(enc).length ? 'no READY diagnosis to approve' : 'no diagnosis is served (ICD-10 off, or none listed)'));
        return;
      }
      await viewFor(page, ctx, enc);
      const said = ctx.session?.diagnosis_acknowledgement;
      const made = await approveDiagnosis(page, ctx, enc, item);
      add(check('diagnosis.acknowledgement', typeof said === 'string' && collapse(said) !== '' && made.shown.includes(collapse(said)),
        `${REVIEW_DIALOG.label} shows the session's diagnosis_acknowledgement`));
      const asked = decisionRequestProblems(made.body, enc, item, said);
      add(check('diagnosis.request', asked.length === 0, asked.length ? `the page posted ${asked.join('; ')}`
        : `the page posted round ${enc.round?.number}, line ${item.line}, ${item.code}, approve, with the diagnosis acknowledgement`));
      add(check('diagnosis.saved', made.status === 201, `POST decisions answered ${made.status}`));
      const before = enc;
      const after = await getJson(page, ctx, `/api/encounters/${encodeURIComponent(enc.id)}`);
      enc = isObject(after.json) ? after.json : enc;
      saw(enc);
      record.diagnosis_approved = servedRow(enc.diagnoses, item)?.decision?.action === 'approve' ? rowName(item) : null;
      approvedDiagnosis = record.diagnosis_approved ? item : null;
      const wrong = diagnosisApprovalProblems(before, enc, item);
      add(check('diagnosis.recorded', wrong.length === 0, wrong.length ? wrong.join('; ')
        : `${rowName(item)} approved on round ${enc.round?.number}, only the undo offered, no other row changed`));
      add(...domChecks(enc, await viewFor(page, ctx, enc), ctx.base).filter(entry => entry.id.startsWith('dom.diagnoses'))
        .map(entry => ({ ...entry, id: `approved.${entry.id}` })));
    });
    for (const kind of ['draft', 'approved']) {
      await step(`export.${kind}`, async () => {
        const possible = kind === 'draft' ? enc.readiness?.draft === true : !!record.approved && enc.readiness?.approved === true;
        if (!possible) {
          add(skip(`export.${kind}`, kind === 'draft' ? 'no draft can be made' : 'no code was approved'));
          return;
        }
        const made = await exportPdf(page, ctx, enc, kind, ctx.docDir);
        record.downloads.push({ ...made, text: undefined, pages: undefined });
        add(...exportChecks(made, enc, kind));
        // The report's wording is scanned by ops/scan_customer.py (scan_pdf), which reads it as the report prints it: a
        // phrase a line break cuts in two, read joined, and only the printed quotations of the document set aside. The
        // walk's line-by-line scan cannot (refutation round 4), so it scans the PDF it saved no further (record.downloads
        // names the file).
      });
    }
    await step('export.approved.xlsx', async () => {
      const approvedPdf = record.checks.filter(item => item.id === 'export.approved' || item.id.startsWith('export.approved.'));
      const why = xlsxSkip(ctx.documents, ctx.xlsxMade, approvedPdf.length > 0 && approvedPdf.every(item => item.status === 'pass'));
      if (why) {
        add(skip('export.approved.xlsx', why));
        return;
      }
      ctx.xlsxMade = true;
      const made = await exportXlsx(page, ctx, enc, ctx.docDir);
      record.downloads.push(made);
      add(...xlsxChecks(made, enc));
    });
    // Release 3 (I7; D-X-76): record.json through the bundle route, after the decisions, so it holds them; never on live
    // (decisions-3 M-Q2: readBundle).
    await step('bundle', async () => {
      const read = await readBundle(page, ctx, enc);
      record.bundle = read.bundle;
      add(...read.checks);
    });
    await step('undo', async () => {
      const decided = approvedRow ? servedRow(enc.codes, approvedRow) : null;
      if (!decided || !isObject(decided.decision)) {
        add(skip('undo', 'no approval was made to undo'));
        return;
      }
      await viewFor(page, ctx, enc);
      const made = await undo(page, ctx, enc, decided);
      const asked = undoRequestProblems(made.body, enc, decided);
      add(check('undo.request', asked.length === 0, asked.length ? `the page posted ${asked.join('; ')}`
        : `the page posted round ${enc.round?.number}, line ${decided.line}, ${decided.code}, revoke, naming the decision shown`));
      add(check('undo.saved', made.status === 201, `POST decisions answered ${made.status}`));
      const before = enc;
      const after = await getJson(page, ctx, `/api/encounters/${encodeURIComponent(enc.id)}`);
      enc = isObject(after.json) ? after.json : enc;
      const wrong = undoProblems(before, enc, decided);
      add(check('undo.recorded', wrong.length === 0, wrong.length ? wrong.join('; ')
        : `${rowName(decided)}'s approval undone on round ${enc.round?.number}, the line open again, no other row changed`));
    });
    await step('diagnosis.undo', async () => {
      const decided = approvedDiagnosis ? servedRow(enc.diagnoses, approvedDiagnosis) : null;
      if (!decided || !isObject(decided.decision)) {
        add(skip('diagnosis.undo', 'no diagnosis approval was made to undo'));
        return;
      }
      await viewFor(page, ctx, enc);
      const made = await undo(page, ctx, enc, decided, DIAGNOSES_SECTION);
      const asked = undoRequestProblems(made.body, enc, decided);
      add(check('diagnosis.undo.request', asked.length === 0, asked.length ? `the page posted ${asked.join('; ')}`
        : `the page posted round ${enc.round?.number}, line ${decided.line}, ${decided.code}, revoke, naming the decision shown`));
      add(check('diagnosis.undo.saved', made.status === 201, `POST decisions answered ${made.status}`));
      const before = enc;
      const after = await getJson(page, ctx, `/api/encounters/${encodeURIComponent(enc.id)}`);
      enc = isObject(after.json) ? after.json : enc;
      const wrong = undoProblems(before, enc, decided, 'diagnoses');
      add(check('diagnosis.undo.recorded', wrong.length === 0, wrong.length ? wrong.join('; ')
        : `${rowName(decided)}'s approval undone on round ${enc.round?.number}, the diagnosis open again, no other changed`));
    });
    await step('viewport', async () => {
      await page.setViewportSize(VIEWPORTS.mobile);
      try {
        await page.waitForTimeout(500);
        record.viewport = await page.evaluate(measureViewport);
        await readDom(page, ctx);
      } finally {
        await page.setViewportSize(VIEWPORTS.desktop);
      }
      add(check('viewport.390', record.viewport.scroll_width <= record.viewport.client_width + 1,
        `at 390x844 the page is ${record.viewport.scroll_width} px wide in a ${record.viewport.client_width} px viewport`));
    });
    // Release 4 (R4-2: later rounds are free): after every round the walk made - and after the document's page was
    // measured at 390 (the viewport step), as it always was - the document is still charged once (or, never written done,
    // not at all), and the Billing view lists it. The answers-file mode is the run that makes a document's later round
    // (--hold-answers, then --encounter with --answers), so it is judged too (round 2 of lane RL, RL-r2-0-1): the walk's
    // round charges the document an earlier run uploaded nothing - its charges on every page of J2 back to its upload
    // are as many after that round as the 'billing.before' step read before it, and were at most one (round 3 of lane
    // RL, RL-r3-0-0: round 2's rule, at most one charge on the first page read after the round, passed a document never
    // billable - R4-2: an upload while billing was off is never charged - that its answers round charged, and a second
    // charge once the first had left that page) - and the Billing view lists it whenever the ledger's first page, which
    // the view shows, names it.
    if (billed !== null) {
      await step('billing.later', async () => {
        const done = record.phases.includes('done');
        const read = await billingLedgerFor(page, ctx, enc, () => true);
        const rows = (read.ledger || []).filter(row => isObject(row?.document) && row.document.id === enc.id);
        const chargesOf = found => found.filter(row => row.kind === 'document_charge').length;
        if (mode === 'upload') {
          const charges = chargesOf(rows);
          add(check('billing.charge.once', read.status === 200 && charges === (done ? 1 : 0), read.status !== 200 ? `GET /api/billing answered ${read.status}`
            : `${charges} charge row(s) after ${record.rounds.length} round(s): ${done ? 'one' : 'none'} wanted - later rounds are free`));
          // round 2 of lane RL (RL-r2-0-3): the activity CSV holds the charge the ledger holds, once, as J3 writes it
          const csvAfter = await readBillingCsv(page, ctx, ctx.scan);
          add(...billingCsvChargeChecks(ctx.session, csvBefore, csvAfter, enc, billed, done),
            ...checkScan('scan.billing.later', [...(csvBefore?.hits?.header || []), ...(csvBefore?.hits?.file || []), ...csvAfter.hits.header,
              ...csvAfter.hits.file], 'the activity CSV read around the document\'s upload'));
        } else {
          const after = await documentRowsFor(page, ctx, enc);
          const charges = chargesOf(after.rows);
          const before = rowsBefore?.status === 200 ? chargesOf(rowsBefore.rows) : null;
          record.billing = { price_cents: billed, phase: enc.progress?.phase ?? null, rows: after.rows.length, charges, charges_before: before,
            waited_ms: read.waited_ms, waited_before_ms: rowsBefore?.waited_ms ?? null };
          const rounds = `${record.rounds.length} round(s)`;
          const problem = after.status !== 200 ? ledgerReadProblem(after.status)
            : rowsBefore === null ? 'the ledger was not read before the walk\'s round'
              : rowsBefore.status !== 200 ? `the read before the walk's round: ${ledgerReadProblem(rowsBefore.status)}`
                : before > 1 ? `${before} charge row(s) named the document before the walk's round: at most one wanted`
                  : charges !== before ? `${charges} charge row(s) after ${rounds}, ${before} before the walk's round: the same wanted - later rounds are free`
                    : null;
          add(check('billing.charge.once', problem === null, problem
            ?? `${charges} charge row(s) after ${rounds}, as before the walk's round - later rounds are free`));
        }
        // a document no row of the ledger's first page names is not in the view, which shows that page: it was never
        // billable, or its rows left that page
        const listed = mode === 'upload' || rows.length ? enc : null;
        add(...billingViewChecks(ctx.session, await readBillingView(page, ctx, listed), listed));
      });
    } else if (ctx.session?.billing === null) {
      // billing off (G1; round 1, RL-r1-0-6): the sidebar draws no billing line - read where the page stands, the
      // frame's sidebar on the document's page (there is no Billing view to visit)
      await step('billing.later', async () => add(...billingViewChecks(ctx.session, await page.evaluate(readBillingDom), enc)));
    }
    // release 4: every menu view at 390x844 - the Billing view among them - with no sideways scroll
    await step('views', async () => {
      record.views = await measureMenuViews(page, ctx);
      add(...menuViewsChecks(record.views));  // round 1, RL-r1-0-2: #billing drawn by its own route, or a failure
    });
    await step('ops', async () => add(...opsChecks(await probeOps(page, ctx, sessions.anonymous, enc))));
    record.encounter = summarize(enc);
  }
  add(...answeringChecks(record.answering, record.phases));
  add(...checkScan('scan.json', [...ctx.hits.json, ...ctx.hits.header], 'the customer API bodies and headers'),
    ...checkScan('scan.dom', ctx.hits.dom, 'the page'),
    ...(record.bundle?.status === 200 ? checkScan('scan.bundle', ctx.hits.bundle, 'record.json of the bundle')
      : [skip('scan.bundle', record.bundle?.live ? 'no bundle is read on live (decisions-3 M-Q2)' : 'no bundle was read')]),
    skip('scan.files', record.downloads.length
      ? `the walk does not scan the PDF reports it downloaded${record.downloads.some(item => item.fmt === 'xlsx') ? ' or the Excel file' : ''} (${record.downloads.map(item => item.path || item.suggested || item.kind).join(', ')}); ops/scan_customer.py scans their wording`
      : 'no report was downloaded'));
  const unlisted = [...ctx.contract];
  add(check('contract.reads', unlisted.length === 0, unlisted.length
    ? `${unlisted.length} difference(s) from customer-contract.json in what the page and the walk read: ${describeProblems(unlisted)}`
    : 'every session, list and encounter answer read was held to customer-contract.json'));
  ctx.scan = null;
  ctx.contract = null;
  record.i7 = i7Of(record);
  Object.assign(record, documentResult(record), { finished_at: isoNow() });
  return record;
}

function sessionProblems(session, opts) {
  const problems = [];
  if (!isObject(session)) return ['GET /api/session served no object'];
  if (session.can_review !== true) problems.push('the account cannot review in this workspace');
  if (opts.workspace != null && session.workspace?.name !== opts.workspace) {
    problems.push(`the account is signed in to the workspace ${JSON.stringify(session.workspace?.name ?? null)}, not ${JSON.stringify(opts.workspace)}`);
  }
  if (typeof session.acknowledgement !== 'string' || !session.acknowledgement.trim()) problems.push('the session serves no acknowledgement to approve with');
  if (!opts.allowLiveProvider) {
    problems.push('the customer session serves no provider mode, so each upload may make paid requests: re-run with --allow-live-provider to accept');
  }
  return problems;
}

async function main(argv) {
  let opts;
  let docs;
  let creds;
  try {
    opts = parseArgs(argv);
  } catch (error) {
    if (!(error instanceof UsageError)) throw error;
    process.stderr.write(`walk: ${error.message}\n${USAGE}\n`);
    return 2;
  }
  // release 3 (I7): the practice export, read where export_workspace wrote it - no browser, no sign-in
  if (opts.mode === 'practice-export') return runPracticeExport(opts);
  try {
    if (debugMayLog(process.env.DEBUG)) {
      throw new UsageError(`refusing to run with DEBUG=${process.env.DEBUG}: a Playwright log would carry the password`);
    }
    docs = documentsOf(opts.docs, opts);
    if (opts.mode === 'answers-file') {
      if (docs.length !== 1) throw new UsageError('with --answers, --docs names the one document the encounter holds (its text and dates)');
      opts.answersFile = readAnswersFile(opts.answers, opts.encounter);
    }
    creds = loadCredentials(opts.credentials, 'credentials file');
    // whether --release has B7, from this checkout's tree: an unreadable revision is a usage error (fail closed)
    opts.releaseDigest = opts.release === null ? undefined : releaseAnswersDigest(opts.release);
    if (fs.existsSync(path.join(opts.out, 'evidence.json'))) throw new UsageError(`${opts.out} already holds evidence.json; use a fresh --out directory`);
    denylist();
    contract();
  } catch (error) {
    if (!(error instanceof UsageError)) throw error;
    process.stderr.write(`walk: ${error.message}\n${USAGE}\n`);
    return 2;
  }
  privateFolder(opts.out);
  const evidenceFile = path.join(opts.out, 'evidence.json');
  const forms = [...new Set(secretForms(creds.password))].sort((a, b) => b.length - a.length);
  const print = text => process.stdout.write(scrubSecret(text, forms));
  const { chromium, request: playwrightRequest } = require(PLAYWRIGHT);
  const evidence = {
    schema: EVIDENCE_SCHEMA, run_id: `walk-${isoNow().replace(/[-:.]/g, '')}-${crypto.randomBytes(4).toString('hex')}`,
    started_at: isoNow(), finished_at: null, base_url: opts.baseUrl, admin_url: opts.adminUrl, synthetic_only: true,
    options: { deadline_seconds: opts.deadlineSeconds, allow_live_provider: opts.allowLiveProvider, service_date: opts.serviceDate,
      insurance: opts.insurance, workspace: opts.workspace, release: opts.release, docs: path.resolve(opts.docs),
      // release 3: the mode, and the answers file's path - never its answers
      mode: opts.mode, hold_answers: opts.holdAnswers, change_found: opts.changeFound, encounter: opts.encounter,
      answers: opts.answers === null ? null : path.resolve(opts.answers),
      readings: opts.readings === null ? null : path.resolve(opts.readings) },
    environment: { node: process.version, playwright: require(path.join(PLAYWRIGHT, 'package.json')).version, browser: null,
      denylist: denylist().schema, contract: contract().schema },
    credentials: { username: creds.username, file_mode: creds.mode },
    session: null, health: null, control: null, billing: null, idle_stays: 0, run_checks: [], documents: [], summary: null, run_error: null,
    // release 3, what the judge reads (judge.py format_pair.walk): A5 here; I7 only from the export mode's evidence, which
    // adds the practice export and the PDF scan (walk.cjs --practice-export)
    a5_found_answer_changed: false, i7: null, i7_passed: false,
  };
  const browser = await chromium.launch(browserOptions(opts.out));
  evidence.environment.browser = browser.version();
  const context = await browser.newContext({ acceptDownloads: true, viewport: VIEWPORTS.desktop });
  const page = await context.newPage();
  page.setDefaultTimeout(UI_TIMEOUT_MS);
  const ctx = { base: opts.baseUrl, admin: opts.adminUrl, out: opts.out, deadlineSeconds: opts.deadlineSeconds, scan: null,
    hits: null, session: null, idleStays: 0, documents: docs.length, xlsxMade: false };
  page.on('response', response => { captureResponse(response, ctx).catch(() => {}); });
  const pageErrors = watchPageErrors(page);  // round 4 of lane RL (RL-r4-0-3): every uncaught error, from the sign-in on
  const anonymous = await playwrightRequest.newContext();
  const door = await playwrightRequest.newContext();  // the member at the admin door: no cookie of the customer session
  try {
    await signIn(page, opts.baseUrl, creds);
    const session = await page.request.get(`${opts.baseUrl}/api/session`, { headers: { Accept: 'application/json', ...CLIENT_HEADERS } });
    ctx.session = session.ok() ? await session.json() : null;
    // the workspace the session served is always recorded, with or without --workspace (refutation N1-3-4)
    evidence.session = ctx.session ? { workspace: ctx.session.workspace?.name ?? null,
      specialty: ctx.session.workspace?.specialty ?? null,
      can_review: ctx.session.can_review ?? null, role: ctx.session.role ?? null,
      acknowledgement: ctx.session.acknowledgement ?? null } : { status: session.status() };
    const problems = sessionProblems(ctx.session, opts);
    if (problems.length) throw new Error(`refusing to upload: ${problems.join('; ')}`);
    const runScan = scanContext({ allowed: [new URL(opts.baseUrl).host] });
    evidence.run_checks.push(...checkScan('scan.session', scanJson(ctx.session, runScan, 'GET /api/session'), 'the customer session'));
    const sessionShape = shapeProblems(ctx.session, contract().session);
    evidence.run_checks.push(check('contract.session', sessionShape.length === 0, sessionShape.length
      ? `${sessionShape.length} difference(s) from customer-contract.json: ${describeProblems(sessionShape)}`
      : 'GET /api/session carries every key customer-contract.json lists and nothing else'));
    const health = await probeHealth(ctx, anonymous);
    evidence.health = healthRecord(health);
    evidence.run_checks.push(...healthChecks(health, opts.baseUrl, opts.release, opts.releaseDigest));
    // the operator gate's positive control (A11) before any upload: no operator signs in
    evidence.control = await probeControl(ctx, anonymous, door, creds);
    const control = controlChecks(evidence.control, ctx.admin);
    evidence.run_checks.push(...control);
    const open = control.filter(item => item.status === 'fail').map(item => item.id);
    if (open.length) {
      throw new Error(`refusing to upload: the operator gate's control did not pass (${open.join(', ')}), so no 404 the customer is answered could be believed`);
    }
    // release 4 (the lead's R4-2 and R4-3; J1 to J3): the practice's billing as the session serves it, its summary and
    // its CSV read and scanned, and no upload while the practice cannot pay for one - the answers-file mode uploads
    // nothing, so its run is never stopped here (round 2 of lane RL, RL-r2-0-1); what it found stays in run_checks
    evidence.billing = billingRecord(ctx.session);
    const funded = billingFundedChecks(ctx.session, opts.mode);
    const billing = await readBillingApi(page, ctx, runScan);
    evidence.run_checks.push(...funded, ...billingApiChecks(ctx.session, billing.summary), ...billingCsvChecks(ctx.session, billing.csv),
      ...checkScan('scan.billing', [...billing.hits.json, ...billing.hits.header, ...billing.hits.file], 'the practice\'s billing answers and its CSV'));
    if (opts.mode !== 'answers-file' && funded.some(item => item.status === 'fail')) {
      throw new Error(`refusing to upload: ${funded[0].reason}`);
    }
    for (const doc of docs) {
      if (stopRequested(opts.out)) {
        evidence.run_error = 'stopped: a STOP file is present in the evidence directory; no further upload was made';
        print(`${evidence.run_error}\n`);
        break;
      }
      ctx.docDir = privateFolder(path.join(opts.out, 'documents', safeName(doc.title)));  // X3-6: no name meets STOP, evidence.json or browser-downloads
      print(`${doc.name} ... `);
      const record = await verifyDocument(page, ctx, { anonymous }, doc, opts);
      evidence.documents.push(record);
      writeEvidence(evidenceFile, evidence, forms);
      print(`${record.result}${record.reasons.length ? ` [${record.reasons.slice(0, 4).join(' | ')}]` : ''}\n`);
    }
  } catch (error) {
    evidence.run_error = String(error && error.message || error).split('\n')[0];
    print(`run stopped: ${evidence.run_error}\n`);
  } finally {
    await anonymous.dispose().catch(() => {});
    await door.dispose().catch(() => {});
    await browser.close();
    evidence.idle_stays = ctx.idleStays;
    // round 4 of lane RL (RL-r4-0-3): an uncaught page error fails the run, whatever the billing mode
    evidence.run_checks.push(...pageErrorChecks(pageErrors));
    evidence.finished_at = isoNow();
    const passed = evidence.documents.filter(doc => doc.result === 'pass').length;
    evidence.summary = { documents: evidence.documents.length, selected: docs.length, passed,
      failed: evidence.documents.length - passed, run_checks_failed: evidence.run_checks.filter(item => item.status === 'fail').map(item => item.id) };
    evidence.a5_found_answer_changed = evidence.documents.some(doc => doc.found_change?.changed === true);
    evidence.i7 = { walk: walkI7(evidence), practice_export: 'not read here: walk.cjs --practice-export reads it, with the PDF scan\'s evidence' };
    writeEvidence(evidenceFile, evidence, forms);
  }
  print(`evidence: ${evidenceFile}\n${JSON.stringify(evidence.summary)}\n`);
  const complete = !evidence.run_error && evidence.summary.documents === evidence.summary.selected;
  return complete && evidence.summary.failed === 0 && evidence.summary.run_checks_failed.length === 0 ? 0 : 1;
}

module.exports = {
  EVIDENCE_SCHEMA, CLIENT_HEADERS, PLAYWRIGHT, REVIEW_DIALOG, UsageError, parseArgs, serviceDateOf, documentsOf,
  readPrivate, loadCredentials, debugMayLog, secretForms, scrubSecret, compileDenylist, denylist, contract, shapeProblems,
  contractFor, etagHits, API_ETAG, scanContext, addQuotes, ownWording, NEVER_QUOTED, scanText, scanJson, scanFile, scanHeaders, checkScan,
  expectedActions,
  jsonChecks, showsToken, unitsProblem, modifiersProblem, domChecks, readEncounterDom, collectDomStrings, approve,
  servedQuotes, servedPlace, placeProblem, foldMarked, FALLBACK_WHY, FRAME_REASONS, PDF_LIBRARY, OVERPRINT_HEIGHT_SHARE, OVERPRINT_REACH_MIN,
  OVERPRINT_REACH_SHARE, SEAM_HEIGHT_SHARE, SEAM_ALONG_SHARE, SEAM_ACROSS_SHARE, NUMBER_SEPARATORS, ALIGN_ALONG, ALIGN_ACROSS,
  SEEN_BLOCK, SEEN_PAPER_MAX, SEEN_INK_SHARE, SEEN_INK_BLOCKS, INK_RULE, INK_SHARE_MIN, CANVAS_OPAQUE_MIN, CANVAS_MARK_CONTENT_MIN,
  FULL_READ_PAGES, cutCharacters, overprintCopies, continues, pageModel, foldQuote, searchPages, ownSearch, pdfQuoteNote, pageCheckOf,
  readDocument, documentModels, layerCheck, viewerMarks, viewportTransform, spanPlacement, placedRight, alignmentCheck,
  canvasProblem, seenMeasures, seenProblem, requiredPages, findPassagesText, textNote, judgeQuote, quoteMarkChecks,
  readViewer, readPdfPage, canvasBlocks, seenGeometry, scrollViewerTo, fetchView, pageScale, readTextFrame, decodePng,
  pngBlocks, measureSeen, pagesToRead, readPdfPages, documentReading, redrawChecks, chooseQuotes,
  servedRow, decisionRequestProblems, approvalProblems, undo, undoRequestProblems, undoProblems, exportPdf, pdfPageLines, REPORT_STATUS, RUNNING_LINES,
  BROWSER_DOWNLOADS, privateFolder, browserOptions, keepDownload, safeName,
  exportRequestProblems, exportOptionsProblems, exportXlsx, xlsxProblems, xlsxChecks, xlsxSkip, XLSX_HEADERS, XLSX_MAX_DOCUMENTS, zipEntries, sheetCells,
  activityNaming, opsChecks, exportChecks, summarize, documentResult,
  checkedOrigin, adminOriginOf, cookieNames, controlChecks, redirectsToOpsSignIn, OPS_SIGN_IN, REFUSED_SENTENCE, CSRF_FIELD,
  healthDigest, healthRecord, healthChecks, HEALTH_DIGEST_PREFIX, stayIfAsked, servedCsrfName, releaseAnswersDigest,
  evidenceProblems, writeEvidence, sessionProblems, stopRequested, main,
  // release 3 (R3-15 to R3-18; D-X-72 to D-X-76)
  ANSWERING_STEP, ANSWERING_STEPS, DIAGNOSES_SECTION, ANSWERS_SCHEMA, WALK_CHANGE, BUNDLE_FORMAT, PRACTICE_FORMAT,
  EXPORT_EVIDENCE_SCHEMA, SCAN_EVIDENCE_SCHEMA, EXPORT_SCANNED_TABLES, NOT_DOCUMENTED, FOUND_LABEL, READ_AS, NOT_FOUND_TEXT,
  practiceExportArgs, uploadDocument, waitForRound, viewFor, answerFirstQuestion, diagnosesOf, foundOf, offersOptions,
  choiceOf, expectedDiagnosisActions, pointerProblems, release3JsonChecks, pointerText, release3DomChecks, answeringOnPage,
  answeringChecks, activityHas, readyDiagnosis, approveDiagnosis, diagnosisApprovalProblems, answersFileProblems,
  readAnswersFile, sendAnswersFile, answersFileRequestProblems, answersFileRoundProblems, foundToChange, changeFoundAnswer,
  changeRequestProblems, changeRecordProblems, readZip, fetchBundle, recordDocumentProblems, recordRoundProblems,
  bundleChecks, namesCheck, i7Of, a5Of, a5Encounters, filesUnder, sumsProblems, exportDocumentProblems, practiceExportChecks, walkI7,
  scanEvidenceI7, runPracticeExport, scorerDocument, writeReading,
  // test wave 1: the answers-file mode's driver (B2 calls it) and the view read as it draws the round served
  verifyDocument, pageDrawsRound, ROUND_DRAWN_MS,
  // decisions-3 M-Q2: no bundle read on live
  LIVE_WEB_PORTS, liveSite, readBundle,
  // release 4 (the lead's R4-2 and R4-3; lane S0's contract, J1 to J3, D and R)
  BILLING_OFF, BILLING_CSV_HEADER, BILLING_CSV_NAME, CHARGE_WAIT_MS, MENU_VIEWS, OPS_GET_PATHS, OPS_POST_PATHS, OWN_ID_PROBES,
  dollarsOf, csvRows, billingRecord, billingFundedChecks, billingApiChecks, billingCsvChecks, priceLineChecks, chargeProblems,
  billingViewChecks, readBillingApi, billingLedgerFor, readBillingDom, readBillingView, measureMenuViews, probeOps,
  // round 1 of lane RL (RL-r1-0-2): the menu views' judge, the Billing view's own root, and the measure it is read with
  menuViewsChecks, billingViewDrawn, measureViewport,
  // round 1 of lane RL (RL-r1-0-5): the price line as the doctor sees it
  readPriceLine,
  // round 2 of lane RL (RL-r2-0-2): the price line waited for as seen
  priceLineShown, VIEW_SEEN_MS,
  // round 2 of lane RL (RL-r2-0-3): J3's rows and amounts, and the CSV read around an upload
  BILLING_CSV_AMOUNT, csvAmountOf, csvRowProblems, csvCellNames, billingCsvChargeChecks, readBillingCsv,
  // round 3 of lane RL (RL-r3-0-0): the document's rows on every page of J2 back to its upload
  LEDGER_PAGES_MAX, documentRowsFor, ledgerReadProblem,
  // round 4 of lane RL (RL-r4-0-3): the page's uncaught errors
  watchPageErrors, pageErrorChecks,
};

if (require.main === module) {
  main(process.argv.slice(2)).then(code => { process.exitCode = code; }, error => {
    process.stderr.write(`walk: ${error && error.stack || error}\n`);
    process.exitCode = 1;
  });
}
