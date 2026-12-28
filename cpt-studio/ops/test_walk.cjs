'use strict';
/*
 * Unit tests for ops/walk.cjs's pure helpers: argument parsing, the documents and credentials it reads, the denylist
 * scan (every vector of ops/verification/customer-denylist.json, which ops/scan_customer.py
 * runs too, so the readers cannot drift apart), the JSON contract (ops/verification/customer-contract.json, held to
 * scan_customer.py's reader by ops/test_walk_contract.py) and DOM contract checks, the approval of one line on the round
 * shown, the walk's own reading of a PDF in Node with the pinned library and its judge of a chosen quote (DECISIONS D368
 * rounds 3 and 5: its own search with the rule's R1 overprint copies, R2 word edges with R2a numbers, R2b separate
 * drawings and R2c Han and hiragana, R3 format characters, the 22 shared examples of round 5, the notes N1-N4 character
 * for character; the viewer held to its reading - its page count, text layer, overprint flags both ways, marks in place,
 * pages drawn and seen, the last quote judged again after each redraw), the downloaded reports (the physician PDF, read
 * page by page, every page held to its synthetic line and status; the approved report's Excel file, D437) and the
 * evidence's shape - synthetic values only; and the review dialog and every quote of the dev preview's documents and of
 * synthetic PDFs of every page shape driven through the page itself (ops/dev_preview_server.cjs's mock, in Chromium)
 * where Playwright is installed (CPT_VERIFY_PLAYWRIGHT), skipped where it is not. CPT_WALK_TEST_PORTS ('first-last')
 * keeps the preview's ports to a range. The browser test named "round 5 against the new viewer" needs the round-5 viewer
 * (Builder A's) and fails on the round-3 one by design.
 *
 * LINE IDENTITY (FIX-SPEC section 1): the tests marked so build rows that carry `line`; the base fixture carries it
 * when customer-contract.json lists it (lane F1a), and the browser test checks the posted line once the page's fixtures
 * serve one (lane F1b).
 *
 * DECISION IDS (FIX-SPEC-2 section 5): a served decision carries its id when customer-contract.json lists one (lane G1),
 * and the tests marked so check that the walk's Undo - and the page's, in the browser - names it; the browser test also
 * checks that the page's download names the round shown.
 *
 *   node ops/test_walk.cjs            (or: node --test --test-reporter=tap ops/test_walk.cjs)
 */
const assert = require('node:assert/strict');
const childProcess = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const net = require('node:net');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const zlib = require('node:zlib');

const walk = require('./walk.cjs');
// release 3.1 (R4-7): the AMA's line as studio/ama.py writes it, through the reader the walk and the preview share
const AMA_LINE = require('./ama_line.cjs').readAmaLine();

const BASE = 'https://cpt.example.test';
const PASSWORD = 'Synthetic-walk pass&+%<>"\'é/=?-2026';
const REQUIRED = ['--base-url', BASE, '--credentials', 'c.json', '--docs', 'docs', '--out', 'out'];
const ADMIN = 'https://admin.example.test';
const DENYLIST = JSON.parse(fs.readFileSync(path.join(__dirname, 'verification', 'customer-denylist.json'), 'utf8'));
const CONTRACT = JSON.parse(fs.readFileSync(path.join(__dirname, 'verification', 'customer-contract.json'), 'utf8'));
// LINE IDENTITY: whether the contract on disk lists each code row's `line` (lane F1a adds it, FIX-SPEC section 1)
const LINES = Object.prototype.hasOwnProperty.call(CONTRACT.types.code.keys, 'line');
// and whether it lists each question's `lines`, the lines the question affects (lane F1a, FIX-SPEC section 3)
const QUESTION_LINES = Object.prototype.hasOwnProperty.call(CONTRACT.types.question.keys, 'lines');
// DECISION IDS (FIX-SPEC-2 section 5): whether the contract on disk gives a current decision its id (lane G1 adds it); a
// served decision carries it then, and an Undo names it
const DECISION_IDS = Object.prototype.hasOwnProperty.call(CONTRACT.types.decision.keys, 'id');
// A current decision as the server serves it: with its id when the contract lists one.
function decision(fields, id = 'f6200000-0000-4000-8000-000000000001') {
  return { ...(DECISION_IDS ? { id } : {}), ...fields };
}
// RELEASE 3 (R3-15; D-X-74): whether the contract on disk lists release 3's keys (lane U adds them). Every payload
// builder then carries them with their empty values, as the server serves an encounter with both features off.
const RELEASE3 = Object.prototype.hasOwnProperty.call(CONTRACT.encounter.keys, 'diagnoses');
// RELEASE 4.5 (the page warnings): whether the contract lists document.page_check - then each code and diagnosis also
// carries page_note, null for a round with no page check, as the server serves it
const R45 = Object.prototype.hasOwnProperty.call(CONTRACT.encounter.keys.document.keys, 'page_check');
const R45_NOTE = () => (R45 ? { page_note: null } : {});
// THE ANESTHESIA BUILD'S S6: whether the contract lists a code row's anesthesia keys - then each code carries them, null
// for a line of any other round, as the server serves it
const ANES = Object.prototype.hasOwnProperty.call(CONTRACT.types.code.keys, 'base_units');
const ANES_KEYS = () => (ANES ? { anesthesia: null, second_check_anesthesia: null, base_units: null } : {});
const R3_CODE = () => (RELEASE3 ? { diagnoses: [], second_check_diagnoses: null, reference: null, ...R45_NOTE(), ...ANES_KEYS() } : {});
// and whether its round lists found_used (lane U's 0c0e52243: how many answers found in the document the round was
// coded with, a withdrawn one included - the automatic round's banner says it); 0 for none
const FOUND_USED = RELEASE3 && Object.prototype.hasOwnProperty.call(CONTRACT.encounter.keys.round.keys, 'found_used');
// RELEASE 4 (CONTRACT J7; lane S0's repair of its review's finding 3): and lane SV's icd10 and date_correction once the
// contract lists them, false - a round coded with ICD-10 off, not started by a date correction
const J7_ROUND = ['icd10', 'date_correction'].filter(key => Object.prototype.hasOwnProperty.call(CONTRACT.encounter.keys.round.keys, key));
const R3_ROUND = () => ({ ...(RELEASE3 ? { automatic: false } : {}), ...(FOUND_USED ? { found_used: 0 } : {}),
  ...Object.fromEntries(J7_ROUND.map(key => [key, false])) });
// THE BULK UPLOAD (the lead's D630): and its date_read once the contract lists it - null, as the server serves a document
// of a single upload
const BULK_DATE = Object.prototype.hasOwnProperty.call(CONTRACT.encounter.keys, 'date_read');
const ACK = 'I reviewed this code against the document.';

function scratch() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'cpt-walk-test-'));
  test.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return dir;
}

function privateFile(dir, name, data, mode = 0o600) {
  const file = path.join(dir, name);
  fs.writeFileSync(file, typeof data === 'string' ? data : JSON.stringify(data), { mode });
  fs.chmodSync(file, mode);
  return file;
}

// One code row as the server serves it; with ``line``, the row carries its line (LINE IDENTITY, FIX-SPEC section 1).
function row(code, status, extra = {}) {
  const labels = { ready: 'Ready for approval', needs_answer: 'Needs your answer', needs_review: 'Needs your review',
    not_supported: 'Not supported' };
  return { code, units: 1, modifiers: [], status, status_label: labels[status], reason: `${code} is documented.`,
    second_check: { agrees: true, reason: 'Agreed.' }, question: null, quotes: [], decision: null,
    allowed_actions: ['ready', 'needs_review'].includes(status) ? ['approve', 'reject'] : [], ...R3_CODE(), ...extra };
}

function encounter(overrides = {}) {
  const line = index => (LINES ? { line: `L${index}` } : {});
  const codes = overrides.codes || [
    { ...line(1), code: '43239', units: 1, modifiers: [], status: 'ready', status_label: 'Ready for approval',
      reason: 'EGD with biopsy is documented.', second_check: { agrees: true, reason: 'The report states the biopsy.' },
      question: null, quotes: [{ text: 'Cold forceps biopsies were taken from the antrum.', page: 1 }], decision: null,
      allowed_actions: ['approve', 'reject'], ...R3_CODE() },
    { ...line(2), code: '00731', units: 1, modifiers: ['P2'], status: 'needs_answer', status_label: 'Needs your answer',
      reason: 'Anesthesia time is not stated.', second_check: { agrees: null, reason: '' },
      question: 'How long was the anesthesia?', quotes: [], decision: null, allowed_actions: [], ...R3_CODE() },
  ];
  return {
    id: 'e5c1d3a2-1111-4222-8333-944455556666', title: 'gi-02', created_at: '2026-11-20T10:00:00Z',
    updated_at: '2026-11-20T10:05:00Z', state: 'awaiting_answer', state_label: 'Questions for you',
    permissions: { can_review: true },
    document: { name: 'gi-02.txt', media_type: 'text/plain', size: 10, kind: 'upload',
      original_url: '/api/encounters/e5c1d3a2-1111-4222-8333-944455556666/original',
      view_url: '/api/encounters/e5c1d3a2-1111-4222-8333-944455556666/original?view=1', view_media_type: 'text/plain',
      converted: false, view_conversion: null, ...(R45 ? { page_check: null } : {}) },
    context: { service_date: '2026-10-14', insurance: 'medicare' },
    progress: { phase: 'done', busy: false, started_at: null, finished_at: null, server_time: '2026-11-20T10:05:30Z',
      message: '', can_stop: false, can_resume: false, can_retry: true, error: null },
    round: { number: 1, trigger: 'upload', finished_at: '2026-11-20T10:05:00Z', ...R3_ROUND() },
    codes,
    questions: [{ id: 'q1', text: 'How long was the anesthesia?', codes: ['00731'],
      ...(QUESTION_LINES ? { lines: ['L2'] } : {}), ...(RELEASE3 ? { found: null } : {}) }],
    answers: [],
    notes: ['The indication is not stated.'], readiness: { draft: true, approved: false, blockers: ['No code is approved.'] },
    reports: [], activity: [],
    ...(RELEASE3 ? { diagnoses: [], service_date_corrected: null, can_correct_date: false } : {}),
    ...(BULK_DATE ? { date_read: null } : {}),
    ...overrides,
  };
}

// The page as it draws ``enc`` (studio/static/studio/app.js): units "0 units" / "1 unit" / "2 units", or "Units not given";
// modifiers "No modifier" / "Modifier XS" / "Modifiers 25, 59"; each row with its line when served.
function domOf(enc) {
  const units = value => (value === null ? 'Units not given' : `${value} unit${value === 1 ? '' : 's'}`);
  const modifiers = list => (list.length ? `${list.length === 1 ? 'Modifier' : 'Modifiers'} ${list.join(', ')}` : 'No modifier');
  return {
    progress: { phase: enc.progress.phase, steps: ['reading', 'checking', 'finished'].map(step => ({ step, state: 'done' })) },
    questions: enc.questions.length ? { heading: 'Questions for you', send: true,
      rows: enc.questions.map(q => ({ id: q.id, text: `${q.text} Your answer`, textarea: true })) } : null,
    codes: enc.codes.map(code => ({ line: code.line ?? null, code: code.code, status: code.status, number: code.code,
      units: units(code.units), modifiers: modifiers(code.modifiers),
      badge: { status: code.status, text: code.decision ? 'Approved' : code.status_label },
      reason: code.reason, check: `Second check: ${code.second_check.reason}`, quotes: true,
      buttons: code.allowed_actions.map(decision => ({ decision, code: code.code })) })),
    quotesPanel: true,
    quotes: enc.codes.flatMap(code => code.quotes.map(quote => ({ code: code.code, page: quote.page === null ? '' : String(quote.page) }))),
    notes: `Documentation notes ${enc.notes.join(' ')}`,
    viewer: { view: enc.document.view_url, original: enc.document.original_url },
    exportButton: true,
    amaLine: AMA_LINE,  // release 3.1 (R4-7): the footer's AMA line
  };
}

function failed(checks) {
  return checks.filter(item => item.status === 'fail').map(item => item.id);
}

// --- arguments ----------------------------------------------------------------------------------------------------------

test('parseArgs reads the options, with their defaults', () => {
  const opts = walk.parseArgs(REQUIRED);
  assert.equal(opts.baseUrl, BASE);
  assert.equal(opts.deadlineSeconds, 1800);
  assert.equal(opts.allowLiveProvider, false);
  assert.equal(opts.insurance, 'commercial');
  assert.equal(opts.serviceDate, null);
  assert.equal(opts.adminUrl, ADMIN);  // the base URL's host with its 'cpt.' read as 'admin.' (A11)
  assert.equal(opts.release, null);
  const given = walk.parseArgs([...REQUIRED, '--deadline-seconds=600', '--allow-live-provider', '--service-date', '2026-10-14',
    '--insurance', 'medicare', '--base-url', 'https://cpt.example.test/some/path?x=1']);
  assert.equal(given.deadlineSeconds, 600);
  assert.equal(given.allowLiveProvider, true);
  assert.equal(given.serviceDate, '2026-10-14');
  assert.equal(given.insurance, 'medicare');
  assert.equal(given.baseUrl, BASE);  // the origin alone
  // a loopback base URL names its admin origin (another loopback server, or a host that resolves to one)
  const local = walk.parseArgs([...REQUIRED, '--base-url', 'http://127.0.0.1:8000', '--admin-url', 'http://127.0.0.1:8001/ops/']);
  assert.deepEqual([local.baseUrl, local.adminUrl], ['http://127.0.0.1:8000', 'http://127.0.0.1:8001']);
  assert.equal(walk.parseArgs([...REQUIRED, '--base-url', 'http://localhost:8000', '--admin-url', 'http://[::1]:8000']).baseUrl,
    'http://localhost:8000');
  assert.equal(walk.parseArgs([...REQUIRED, '--admin-url', 'https://admin.other.test']).adminUrl, 'https://admin.other.test');
  assert.equal(walk.parseArgs([...REQUIRED, '--release', 'a'.repeat(40)]).release, 'a'.repeat(40));
});

test('the walk takes no operator credentials, and reads the admin origin it needs (release 1, A11)', () => {
  const cases = [
    [[...REQUIRED, '--operator-credentials', 'o.json'], /unknown option --operator-credentials/],
    [['--base-url', 'http://127.0.0.1:8000', '--credentials', 'c.json', '--docs', 'd', '--out', 'o'], /--admin-url is needed/],
    [[...REQUIRED, '--admin-url', BASE], /--admin-url must name the admin host, not --base-url's/],
    [[...REQUIRED, '--admin-url', 'http://admin.example.test'], /--admin-url may be plain http only on the loopback/],
    [[...REQUIRED, '--admin-url', 'https://u:p@admin.example.test'], /--admin-url must not carry a user name or password/],
    [[...REQUIRED, '--admin-url', 'ftp://admin.example.test'], /--admin-url must be http\(s\)/],
    [[...REQUIRED, '--release', 'A'.repeat(40)], /--release must be a revision/],
    [[...REQUIRED, '--release', 'a'.repeat(12)], /--release must be a revision/],
  ];
  for (const [argv, said] of cases) {
    assert.throws(() => walk.parseArgs(argv), error => error instanceof walk.UsageError && said.test(error.message), argv.join(' '));
  }
  assert.equal(walk.adminOriginOf('https://cpt.quillmd.com'), 'https://admin.quillmd.com');
  assert.equal(walk.adminOriginOf('https://cpt.example.test:8443'), 'https://admin.example.test:8443');
  for (const base of ['http://127.0.0.1:8000', 'https://cptx.example.test', 'https://www.cpt.example.test']) {
    assert.equal(walk.adminOriginOf(base), null, base);
  }
  const source = fs.readFileSync(path.join(__dirname, 'walk.cjs'), 'utf8');
  for (const gone of ['operatorCredentials', 'operator_credentials', 'ops.operator_view', 'ops.operator_control']) {
    assert.ok(!source.includes(gone), gone);
  }
});

test('the cookie names are the __Host- ones over https and the plain ones on a loopback http server (B6)', () => {
  assert.deepEqual(walk.cookieNames('https://cpt.quillmd.com'),
    { session: '__Host-cptstudio_session', csrf: '__Host-cptstudio_csrf' });
  assert.deepEqual(walk.cookieNames('http://127.0.0.1:8000'), { session: 'cptstudio_session', csrf: 'cptstudio_csrf' });
});

test('parseArgs refuses what it cannot carry out, before anything is read', () => {
  const cases = [
    [[], /missing --base-url/],
    [REQUIRED.slice(0, -2), /missing --out/],
    [[...REQUIRED, '--only', 'x'], /unknown option --only/],
    [[...REQUIRED, 'stray'], /unexpected argument stray/],
    [[...REQUIRED, '--allow-live-provider=no'], /takes no value/],
    [[...REQUIRED, '--deadline-seconds'], /needs a value/],
    [[...REQUIRED, '--deadline-seconds', '59'], /at least 60/],
    [[...REQUIRED, '--deadline-seconds', '90.5'], /at least 60/],
    [[...REQUIRED, '--base-url', 'ftp://x.test'], /must be http\(s\)/],
    [[...REQUIRED, '--base-url', 'not a url'], /not a URL/],
    [[...REQUIRED, '--base-url', 'http://cpt.example.test'], /plain http only on the loopback/],
    [[...REQUIRED, '--base-url', 'https://user:pw@cpt.example.test'], /user name or password/],
    [[...REQUIRED, '--service-date', '2026-02-30'], /calendar date/],
    [[...REQUIRED, '--service-date', '10/14/2026'], /calendar date/],
    [[...REQUIRED, '--insurance', 'private'], /--insurance must be one of medicare, medicaid, commercial, unknown/],
  ];
  for (const [argv, said] of cases) {
    assert.throws(() => walk.parseArgs(argv), error => error instanceof walk.UsageError && said.test(error.message), argv.join(' '));
  }
});

test('main refuses a usage error with exit 2 before any browser is started', async () => {
  const written = [];
  const original = process.stderr.write;
  process.stderr.write = chunk => { written.push(String(chunk)); return true; };
  try {
    assert.equal(await walk.main([]), 2);
  } finally {
    process.stderr.write = original;
  }
  assert.match(written.join(''), /walk: missing --base-url/);
});

// --- documents and credentials ---------------------------------------------------------------------------------------

test('the service date is the document\'s own line, or none', () => {
  assert.equal(walk.serviceDateOf('Patient: x\nDate of service: 2026-10-21\n'), '2026-10-21');
  assert.equal(walk.serviceDateOf('DATE OF PROCEDURE:   2026-10-14'), '2026-10-14');
  assert.equal(walk.serviceDateOf('Scheduled for 2026-11-04.'), null);
  assert.equal(walk.serviceDateOf('Date of service: 2026-13-01'), null);
  assert.equal(walk.serviceDateOf(undefined), null);
});

test('documentsOf reads every document of a directory in name order, each with its date and insurance', () => {
  const dir = scratch();
  fs.writeFileSync(path.join(dir, 'b-note.txt'), 'SYNTHETIC\nDate of service: 2026-10-21\n');
  fs.writeFileSync(path.join(dir, 'a-report.pdf'), '%PDF-1.4 synthetic');
  fs.writeFileSync(path.join(dir, 'notes.md'), 'not a document');
  fs.mkdirSync(path.join(dir, 'nested.txt'));
  assert.throws(() => walk.documentsOf(dir, { serviceDate: null, insurance: 'commercial' }),
    error => error instanceof walk.UsageError && /a-report\.pdf states no "Date of service:" line/.test(error.message));
  const docs = walk.documentsOf(dir, { serviceDate: '2026-10-14', insurance: 'medicaid' });
  assert.deepEqual(docs.map(doc => [doc.name, doc.serviceDate, doc.insurance, doc.mediaType]), [
    ['a-report.pdf', '2026-10-14', 'medicaid', 'application/pdf'], ['b-note.txt', '2026-10-14', 'medicaid', 'text/plain']]);
  const one = walk.documentsOf(path.join(dir, 'b-note.txt'), { serviceDate: null, insurance: 'commercial' });
  assert.deepEqual(one.map(doc => [doc.title, doc.serviceDate, doc.text.includes('SYNTHETIC')]), [['b-note', '2026-10-21', true]]);
  assert.equal(one[0].sha256.length, 64);
  const empty = scratch();
  assert.throws(() => walk.documentsOf(empty, { serviceDate: null, insurance: 'commercial' }), /holds no \.txt, \.pdf or \.docx/);
  assert.throws(() => walk.documentsOf(path.join(dir, 'notes.md'), { serviceDate: '2026-10-14', insurance: 'commercial' }),
    /is not a \.txt, \.pdf or \.docx document/);
});

test('a credentials file is read only when private, and its content is never quoted', () => {
  const dir = scratch();
  const good = privateFile(dir, 'agent.json', { username: 'review-agent', password: PASSWORD });
  assert.deepEqual(walk.loadCredentials(good, 'credentials file'), { username: 'review-agent', password: PASSWORD, mode: '0600' });
  const cases = [
    [privateFile(dir, 'open.json', { username: 'a', password: PASSWORD }, 0o644), /mode 0644: a group or other user may read/],
    [privateFile(dir, 'text.json', `not json ${PASSWORD}`), /is not a JSON object/],
    [privateFile(dir, 'nopw.json', { username: 'a', secret: PASSWORD }), /non-empty top-level "username" and "password"/],
    [privateFile(dir, 'nested.json', { account: { username: 'a', password: PASSWORD } }), /non-empty top-level/],
    [path.join(dir, 'missing.json'), /cannot open the credentials file/],
  ];
  for (const [file, said] of cases) {
    assert.throws(() => walk.loadCredentials(file, 'credentials file'), error => {
      assert.ok(error instanceof walk.UsageError);
      assert.match(error.message, said);
      assert.ok(!error.message.includes(PASSWORD));
      return true;
    });
  }
});

test('the password is withheld in every form it could reach the evidence in, or nothing is written', () => {
  const dir = scratch();
  const forms = walk.secretForms(PASSWORD);
  assert.ok(forms.includes(PASSWORD) && forms.includes(encodeURIComponent(PASSWORD)) && forms.includes(JSON.stringify(PASSWORD).slice(1, -1)));
  const file = path.join(dir, 'evidence.json');
  walk.writeEvidence(file, { schema: walk.EVIDENCE_SCHEMA, run_id: 'r', echoed: `you typed ${PASSWORD}`,
    [`key ${encodeURIComponent(PASSWORD)}`]: 1 }, forms);
  const text = fs.readFileSync(file, 'utf8');
  for (const form of forms) assert.ok(!text.includes(form), form);
  assert.match(text, /\[password withheld\]/);
  assert.equal(fs.statSync(file).mode & 0o777, 0o600);
  assert.equal(walk.debugMayLog('pw:api'), true);
  assert.equal(walk.debugMayLog('pw:*'), true);
  assert.equal(walk.debugMayLog('*'), true);
  assert.equal(walk.debugMayLog('express:*,-pw:api'), false);
  assert.equal(walk.debugMayLog(''), false);
});

// --- the denylist scan --------------------------------------------------------------------------------------------------

test('the denylist scan finds exactly what every vector of customer-denylist.json says, as its other readers do', () => {
  const list = walk.compileDenylist(DENYLIST);
  assert.ok(DENYLIST.vectors.length > 20);
  for (const vector of DENYLIST.vectors) {
    const ctx = walk.scanContext({}, list);
    const ids = [...new Set(walk.scanText(vector.text, ctx, vector.surface).map(hit => hit.id))].sort();
    assert.deepEqual(ids, [...vector.hits].sort(), `${vector.surface}: ${vector.text}`);
  }
});

test('the walk reads the one denylist file, and names a vendor or a model anywhere in a JSON body', () => {
  assert.equal(walk.denylist().schema, DENYLIST.schema);
  const ctx = walk.scanContext({ allowed: ['cpt.example.test'] });
  const hits = walk.scanJson({ codes: [{ reason: 'The model claude-fable-5-2 read it.', provider: 'x' }],
    link: 'https://cpt.example.test/ops/', note: 'GeminiTimeout' }, ctx, '$');
  const ids = [...new Set(hits.map(hit => hit.id))].sort();
  for (const id of ['forbidden_key', 'interpreter_model', 'model_id', 'operator_url', 'provider_name', 'provider_name_joined']) {
    assert.ok(ids.includes(id), `${id} in ${ids}`);
  }
  assert.ok(hits.some(hit => hit.where === '$.codes[0].provider' && hit.id === 'forbidden_key'));
  // the site's own host is allowed; a clinical word that begins with a name is not a name
  assert.deepEqual(walk.scanText('https://cpt.example.test/ corticosteroid cortical', ctx, 'dom'), []);
});

test('the document\'s own text and its quotes are never scanned, and a quote is set aside inside a longer string', () => {
  const quote = 'Patient Claude Astra (fictional) tolerated the procedure; trace blood was seen.';
  const ctx = walk.scanContext({ documentText: `Header\n${quote.replace('; ', ';\n')}\nEnd` });
  assert.deepEqual(walk.scanText(quote, ctx, 'json'), []);
  assert.deepEqual(walk.scanText('trace blood was seen', ctx, 'dom'), []);
  const pdf = walk.scanContext({});  // a PDF: no text, but the encounter's quotes are the document's
  walk.addQuotes(pdf, { codes: [{ quotes: [{ text: quote, page: 2 }] }] });
  assert.deepEqual(walk.scanText(quote, pdf, 'json'), []);
  assert.deepEqual(walk.scanText(`"${quote}" (page 2)`, pdf, 'dom'), []);
  assert.deepEqual(walk.scanText(`${quote} Read by claude.`, pdf, 'dom').map(hit => hit.id), ['provider_name']);
  assert.deepEqual(walk.scanText('The trace of the reading', pdf, 'dom').map(hit => hit.id), ['trace']);
});

test('a modifier is scanned whole in the JSON, even where a quote holds the same word (SEC-S4)', () => {
  // the re-check's case: modifiers ["Claude"] on a line whose cited passage is "Dr. Claude Example removed the polyp"
  const enc = encounter();
  enc.codes[0].quotes = [{ text: 'Dr. Claude Example removed the polyp.', page: 1 }];
  enc.codes[0].modifiers = ['Claude'];
  const ctx = walk.scanContext({});
  walk.addQuotes(ctx, enc);
  assert.deepEqual(walk.scanJson(enc, ctx).map(hit => [hit.id, hit.where]), [['provider_name', '$.codes[0].modifiers[0]']]);
  // the quote itself stays the document's, and a clean modifier is no hit
  enc.codes[0].modifiers = ['PT'];
  assert.deepEqual(walk.scanJson(enc, ctx), []);
  assert.ok(walk.NEVER_QUOTED.test('$.codes[3].modifiers[12]'));
  assert.ok(!walk.NEVER_QUOTED.test('$.codes[0].quotes[0].text'));
});

test('the walk\'s NEVER_QUOTED is ops/scan_customer.py\'s, path for path: release 3\'s model-written values scanned whole (lane U 0c0e52243, contract-6)', () => {
  for (const where of ['$.questions[0].found.reading', '$.answers[2].reading', '$.codes[1].diagnoses[0].line',
    '$.codes[1].diagnoses[0].code', '$.codes[0].second_check_diagnoses[1].code', '$.diagnoses[3].code', '$.questions[2].codes[0]',
    '$.rounds[0].diagnoses[1].code']) {
    assert.ok(walk.NEVER_QUOTED.test(where), where);
  }
  for (const where of ['$.codes[0].quotes[0].text', '$.diagnoses[0].quotes[0].text', '$.questions[0].found.quotes[0].text',
    '$.diagnoses[0].reason', '$.questions[0].text', '$.codes[0].diagnoses[0].letter', '$.answers[0].answer', '$.reading.text']) {
    assert.ok(!walk.NEVER_QUOTED.test(where), where);
  }
  // SEC-S4's shape on a found answer's reading: a provider's name the reading holds is a hit though a quote holds it
  const enc = release3Encounter();
  enc.questions[0].found.quotes = [{ text: 'Dr. Claude Example gave the sedation.', page: null }];
  enc.questions[0].found.reading = 'Claude';
  const ctx = walk.scanContext({});
  walk.addQuotes(ctx, enc);
  assert.deepEqual(walk.scanJson(enc, ctx).map(hit => [hit.id, hit.where]), [['provider_name', '$.questions[0].found.reading']]);
  // the scanner's own pattern, read from its source: the two copies cannot drift apart unseen
  const source = fs.readFileSync(path.join(__dirname, 'scan_customer.py'), 'utf8');
  const match = /^NEVER_QUOTED = re\.compile\(((?:\s*r'[^']*')+)\)/m.exec(source);
  assert.ok(match, 'ops/scan_customer.py names NEVER_QUOTED as one re.compile of raw strings');
  assert.equal(walk.NEVER_QUOTED.source, [...match[1].matchAll(/r'([^']*)'/g)].map(part => part[1]).join(''));
});

test('scanFile reads a text line by line, its quoted lines set aside (a PDF report is scanned by ops/scan_customer.py)', () => {
  const ctx = walk.scanContext({});
  walk.addQuotes(ctx, { codes: [{ quotes: [{ text: 'Trace fluid in the pouch.', page: 1 },
    { text: 'Cold forceps biopsies were taken from the antrum, where trace fluid was seen.', page: 1 }] }] });
  // scanFile on a text laid out as a report's lines (it is the walk's reader for a text; the walk does not scan the PDF
  // reports it downloads - ops/scan_customer.py does): a quotation on a line of its own, or wrapped over two
  const text = ['QuillMD', 'C P T   S T U D I O', 'DRAFT · REVIEW REQUIRED', 'gi-02 · E5C1D3A2 · Coding review 1',
    'Synthetic data · Not for billing or claims   CPT-E5C1D3A2 · r1   /   01 of 01', '01   43239 / Ready for approval',
    '“Trace fluid in the pouch.”', 'Page 1', 'Reason: read by the model gpt-6', '02   00731 / Needs your answer',
    '“Cold forceps biopsies were taken from the antrum, where', 'trace fluid was seen.”', 'Page 1'].join('\n');
  const hits = walk.scanFile(text, ctx, 'draft.pdf');
  assert.deepEqual(hits.map(hit => [hit.id, hit.where]), [['model_id', 'draft.pdf line 9']]);
  // the control: the same lines, the quotations not the document's, are hits - so it is the setting aside that clears them
  assert.deepEqual(walk.scanFile(text, walk.scanContext({}), 'draft.pdf').map(hit => [hit.id, hit.where]),
    [['trace', 'draft.pdf line 7'], ['model_id', 'draft.pdf line 9'], ['trace', 'draft.pdf line 12']]);
  // checkScan turns hits into a failed check and soft hits into a warning, whatever surface it is given
  const checks = walk.checkScan('scan.text', [...hits, { id: 'provider_word', severity: 'soft', where: 'x', match: 'provider' }], 'a text');
  assert.deepEqual(checks.map(item => [item.id, item.status]), [['scan.text', 'fail'], ['scan.text.wording', 'warn']]);
  assert.deepEqual(walk.checkScan('scan.dom', [], 'the page').map(item => item.status), ['pass']);
  assert.deepEqual(walk.scanHeaders({ 'content-security-policy': 'claude', 'x-served-by': 'anthropic' }, ctx, 'GET /x')
    .map(hit => hit.where), ['GET /x header x-served-by']);
});

// --- the JSON and DOM contracts -----------------------------------------------------------------------------------------

test('the encounter JSON is held to the contract: its keys, statuses, actions and context', () => {
  const doc = { serviceDate: '2026-10-14', insurance: 'medicare' };
  assert.deepEqual(failed(walk.jsonChecks(encounter(), doc)), []);
  assert.deepEqual(walk.expectedActions({ status: 'ready', decision: null }), ['approve', 'reject']);
  assert.deepEqual(walk.expectedActions({ status: 'needs_review' }), ['approve', 'reject']);
  assert.deepEqual(walk.expectedActions({ status: 'needs_answer' }), []);
  assert.deepEqual(walk.expectedActions({ status: 'not_supported' }), []);
  assert.deepEqual(walk.expectedActions({ status: 'ready', decision: { action: 'approve' } }), ['revoke']);
  const offered = encounter();
  offered.codes[1].allowed_actions = ['approve'];  // a code that needs an answer offers no approval
  assert.deepEqual(failed(walk.jsonChecks(offered, doc)), ['json.codes.actions']);
  const { activity, ...missing } = encounter();
  assert.ok(Array.isArray(activity));
  assert.deepEqual(failed(walk.jsonChecks(missing, doc)), ['json.contract', 'json.keys']);
  assert.deepEqual(failed(walk.jsonChecks(encounter(), { serviceDate: '2026-10-15', insurance: 'medicare' })), ['json.context']);
  const unknown = encounter();
  unknown.codes[0].status = 'held';
  unknown.codes[0].allowed_actions = [];
  assert.deepEqual(failed(walk.jsonChecks(unknown, doc)), ['json.contract', 'json.codes.status']);
});

test('the page is held to the JSON it was served, part by part', () => {
  const enc = encounter();
  assert.deepEqual(failed(walk.domChecks(enc, domOf(enc), BASE)), []);
  const mutations = {
    'dom.progress.phase': dom => { dom.progress.phase = 'checking'; },
    'dom.progress.steps': dom => { dom.progress.steps.pop(); },
    'dom.codes.rows': dom => { dom.codes.reverse(); },
    'dom.codes.cells': dom => { dom.codes[1].modifiers = ''; },
    'dom.codes.badges': dom => { dom.codes[0].badge = { status: 'ready', text: 'Needs your review' }; },
    'dom.codes.actions': dom => { dom.codes[1].buttons.push({ decision: 'approve', code: '00731' }); },
    'dom.quotes': dom => { dom.quotes[0].page = '2'; },
    'dom.questions': dom => { dom.questions.rows[0].textarea = false; },
    'dom.notes': dom => { dom.notes = 'Documentation notes'; },
    'dom.viewer': dom => { dom.viewer.view = '/api/encounters/another/original?view=1'; },
    'dom.export': dom => { dom.exportButton = false; },
    'ama.page': dom => { dom.amaLine = ''; },  // release 3.1 (regress-2): a page still on release 3 prints none
  };
  for (const [id, mutate] of Object.entries(mutations)) {
    const dom = domOf(enc);
    mutate(dom);
    assert.deepEqual(failed(walk.domChecks(enc, dom, BASE)), [id], id);
  }
  // a decided code's badge states the decision, and the row offers only the undo
  const decided = encounter();
  decided.codes[0] = { ...decided.codes[0], decision: { action: 'approve', by: 'Review agent', at: 'x', note: '' }, allowed_actions: ['revoke'] };
  const dom = domOf(decided);
  assert.deepEqual(failed(walk.domChecks(decided, dom, BASE)), []);
  dom.codes[0].badge.text = 'Ready for approval';
  assert.deepEqual(failed(walk.domChecks(decided, dom, BASE)), ['dom.codes.badges']);
  // no question: no question row may be shown
  const quiet = encounter({ questions: [] });
  const quietDom = domOf(quiet);
  assert.deepEqual(failed(walk.domChecks(quiet, quietDom, BASE)), []);
  quietDom.questions = { heading: 'Questions for you', send: true, rows: [{ id: 'q9', text: 'x', textarea: true }] };
  assert.deepEqual(failed(walk.domChecks(quiet, quietDom, BASE)), ['dom.questions']);
});

test('the viewer is read by the view address it keeps, whether the page draws the PDF or frames it', () => {
  const enc = encounter();
  const dom = domOf(enc);
  dom.viewer.view = `${enc.document.view_url}#page=2`;  // the browser's own viewer, framed where the page cannot draw
  assert.deepEqual(failed(walk.domChecks(enc, dom, BASE)), []);
  dom.viewer.view = null;
  assert.deepEqual(failed(walk.domChecks(enc, dom, BASE)), ['dom.viewer']);
});

// A synthetic PDF of raw content streams: each page a stream, or {stream, media, crop, rotate, userUnit}; the standard
// fonts Helvetica (/F1), Times-Roman (/F2) and Courier (/F3); and an image /Im1 where a page gives one ({width, height,
// gray: Buffer}, drawn by the stream with /Im1 Do).
function pdfOf(pages) {
  const objects = [];
  objects[1] = '<< /Type /Catalog /Pages 2 0 R >>';
  objects[3] = '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>';
  objects[4] = '<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman /Encoding /WinAnsiEncoding >>';
  objects[5] = '<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>';
  const kids = [];
  const binary = [];
  pages.forEach((spec, i) => {
    const page = typeof spec === 'string' ? { stream: spec } : spec;
    const id = 6 + i * 3;
    const box = [`/MediaBox [${(page.media || [0, 0, 612, 792]).join(' ')}]`, page.crop ? `/CropBox [${page.crop.join(' ')}]` : '',
      page.rotate ? `/Rotate ${page.rotate}` : '', page.userUnit ? `/UserUnit ${page.userUnit}` : ''].filter(Boolean).join(' ');
    const image = page.image ? ` /XObject << /Im1 ${id + 2} 0 R >>` : '';
    objects[id] = `<< /Type /Page /Parent 2 0 R ${box} /Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >>${image} >> /Contents ${id + 1} 0 R >>`;
    objects[id + 1] = `<< /Length ${Buffer.byteLength(page.stream, 'latin1')} >>\nstream\n${page.stream}\nendstream`;
    if (page.image) {
      const data = require('node:zlib').deflateSync(page.image.gray);
      binary[id + 2] = data;
      objects[id + 2] = `<< /Type /XObject /Subtype /Image /Width ${page.image.width} /Height ${page.image.height} /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode /Length ${data.length} >>`;
    }
    kids.push(`${id} 0 R`);
  });
  objects[2] = `<< /Type /Pages /Kids [${kids.join(' ')}] /Count ${pages.length} >>`;
  const parts = [Buffer.from('%PDF-1.4\n', 'latin1')];
  let size = parts[0].length;
  const offsets = [];
  for (let id = 1; id < objects.length; id += 1) {
    if (objects[id] === undefined) objects[id] = 'null';
    offsets[id] = size;
    const piece = binary[id]
      ? Buffer.concat([Buffer.from(`${id} 0 obj\n${objects[id]}\nstream\n`, 'latin1'), binary[id], Buffer.from('\nendstream\nendobj\n', 'latin1')])
      : Buffer.from(`${id} 0 obj\n${objects[id]}\nendobj\n`, 'latin1');
    parts.push(piece);
    size += piece.length;
  }
  parts.push(Buffer.from(`xref\n0 ${objects.length}\n0000000000 65535 f \n${offsets.slice(1).map(offset => `${String(offset).padStart(10, '0')} 00000 n \n`).join('')}`
    + `trailer\n<< /Size ${objects.length} /Root 1 0 R >>\nstartxref\n${size}\n%%EOF\n`, 'latin1'));
  return Buffer.concat(parts);
}
const pdfText = value => value.replace(/[\\()]/g, ch => `\\${ch}`);
// One line of text at (x, y): its font and size, and a text matrix [a b c d] that turns it, when given.
const line = (x, y, words, { size = 11, font = 'F1', matrix = null, mode = 0 } = {}) => `BT ${mode ? `${mode} Tr ` : ''}/${font} ${size} Tf ${matrix
  ? `${matrix.join(' ')} ${x} ${y} Tm` : `${x} ${y} Td`} (${pdfText(words)}) Tj ET`;
const lines = (texts, { x = 56, top = 740, step = 14, size = 11, font = 'F1', mode = 0 } = {}) => texts.map((words, k) => line(x, top - k * step, words, { size, font, mode })).join('\n');


// --- the walk's own judge of a chosen quote (DECISIONS D368, rounds 3 and 5) ------------------------------------------
// The walk's own reading of a document, as readDocument gives it: one list of items per page. An item is a bare string
// (no geometry), or {str, transform, width, hasEOL} as the library gives it; EOL after an item marks it hasEOL.
const EOL = Symbol('hasEOL');
function items(...parts) {
  const list = [];
  for (const part of parts) {
    if (part !== EOL) {
      list.push(typeof part === 'string' ? part : { hasEOL: false, ...part });
    } else if (typeof list[list.length - 1] === 'string') {
      list[list.length - 1] = { str: list[list.length - 1], hasEOL: true };
    } else if (list.length) {
      list[list.length - 1].hasEOL = true;
    } else {
      list.push({ str: '', hasEOL: true });
    }
  }
  return list;
}

// An item drawn upright at (x, y) in size s, its advance `width` (all in PDF units), as the library gives it.
const at = (str, s, x, y, width, more = {}) => ({ str, transform: [s, 0, 0, s, x, y], width, hasEOL: false, ...more });

// A document as the walk reads it: pages of 612 x 792 PDF units, upright, each its list of items.
function documentOf(...pages) {
  return { pageCount: pages.length, pages: pages.map((list, index) => ({ number: index + 1, view: [0, 0, 612, 792], rotate: 0,
    userUnit: 1, items: list, styles: {} })) };
}

// Where the library's text layer puts an item's span on a page box `size` CSS px wide (its centre a half of the item's
// width along the item and (ascent - 0.5) x its height square to that, up the glyphs; the ascent 0.8), as readPdfPage
// reads its box.
function boxOf(item, page, size = [612, 792], ascent = 0.8) {
  const t = item.transform;
  const quarter = page.rotate % 180 === 90;
  const scale = size[0] / ((quarter ? page.view[3] - page.view[1] : page.view[2] - page.view[0]) * (page.userUnit || 1));
  const m = walk.viewportTransform(page.view, page.rotate, page.userUnit, scale);
  const unit = scale * (page.userUnit || 1);
  const point = (x, y) => [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]];
  const vector = (x, y) => [m[0] * x + m[2] * y, m[1] * x + m[3] * y];
  const height = Math.hypot(t[2], t[3]);
  const [ox, oy] = point(t[4], t[5]);
  const d = vector(t[0], t[1]);
  const u = [d[1], -d[0]];
  const [dl, ul] = [Math.hypot(...d), Math.hypot(...u)];
  const along = (item.width / 2) * unit;
  const across = height * (ascent - 0.5) * unit;
  const cx = ox + (d[0] / dl) * along + (u[0] / ul) * across;
  const cy = oy + (d[1] / dl) * along + (u[1] / ul) * across;
  return [cx - (item.width * unit) / 2, cy - (height * unit) / 2, item.width * unit, height * unit];
}

// The text layer a correct viewer draws for page `number` of a document, as readPdfPage reads it: a span for each item
// whose string is not '' (flagged where the walk's own copies are, placed where the library's text layer puts it; a bare
// string has no box), and a <br> after each item marked hasEOL.
function layerOf(document, number = 1, size = [612, 792]) {
  const page = document.pages[number - 1];
  const copies = walk.overprintCopies(page.items);
  const tokens = [];
  page.items.forEach((item, index) => {
    const str = typeof item === 'string' ? item : item.str;
    if (str) tokens.push({ kind: 'item', text: str, copy: copies.has(index), box: item.transform ? boxOf(item, page, size) : null, family: 'sans-serif' });
    if (typeof item === 'object' && item.hasEOL) tokens.push({ kind: 'br' });
  });
  return tokens;
}

// A page's canvas as readPdfPage measures a drawn one, and a page drawn with that canvas, its layer and these marks.
const DRAWN = { present: true, visible: true, pixels: 100000, opaque: 1, paper: 255, low: 40, threshold: 180, ink: 3000, markPixels: 100, markContent: 40 };
function drawn(number, tokens, marks = [], canvas = DRAWN) {
  return { number, drawn: true, size: [612, 792], tokens, marks, ascent: { 'sans-serif': 0.8 }, canvas };
}

// The marks of `words` (each [span, its text, occurrence], the n-th time that text is in that span counting from 0 as a
// fourth element) in a page's tokens, as readPdfPage gives them: the span and the offsets in its text.
function marked(tokens, ...words) {
  const spans = tokens.filter(token => token.kind === 'item');
  return words.map(([span, text, occurrence, nth = 0]) => {
    let start = -1;
    for (let k = 0; k <= nth; k += 1) start = spans[span].text.indexOf(text, start + 1);
    assert.ok(start >= 0, `${text} in span ${span}`);
    return { item: span, occurrence, start, end: start + text.length };
  });
}

// What the viewer showed for one chosen quote in a drawn PDF (chooseQuotes' reading): its state, the walk's own reading of
// the document, the pages read and how each page it requires drawn was seen (by default exactly as its canvas).
const SEEN = { blocks: 400, tiles: 1, paperBlocks: 300, paperDifference: 0, inkBlocks: 100, inkCanvas: 8000, inkScreen: 8000 };
function pdfReading(document, pages, fields = {}) {
  return { mode: 'pdf', fallback: '', marked: 'L1#0', status: 'marked', pages: [1], count: 1, note: 'Marked on page 1.',
    pageCount: document.pageCount, drawn: pages.map(item => item.number), document,
    pagesRead: new Map(pages.map(item => [item.number, item])), seen: new Map(pages.map(item => [item.number, SEEN])), ...fields };
}

// The walk's own search over a document: its result and the note it requires.
function search(quote, document) {
  const result = walk.ownSearch(quote, walk.documentModels(document), document.pageCount);
  return { ...result, note: walk.pdfQuoteNote(result) };
}
const find = (text, ...pages) => search({ text, page: 1 }, documentOf(...pages));

test('the walk reads a PDF itself, in Node, with the pinned library: the page count, each page\'s box and its items', async () => {
  // D368 round 5 (B2): the library the page draws with, in the walk's own process; no browser
  const { syntheticPdf, SYNTHETIC_DOCUMENTS } = require('./dev_preview_server.cjs');
  const source = SYNTHETIC_DOCUMENTS['synthetic-egd-colonoscopy.pdf'].pages;
  const read = await walk.readDocument(syntheticPdf(source));
  assert.equal(read.error, undefined);
  assert.equal(read.pageCount, 2);
  assert.deepEqual([read.pages[0].view, read.pages[0].rotate, read.pages[0].userUnit], [[0, 0, 612, 792], 0, 1]);
  // one item per drawn line, in order, each ending its line, at the line's origin (Helvetica 11 pt, 16 pt apart)
  assert.deepEqual(read.pages.map(page => page.items.map(item => item.str)), source);
  assert.deepEqual(read.pages[0].items.slice(0, 2).map(item => [item.transform, item.hasEOL]), [[[11, 0, 0, 11, 56, 740], true], [[11, 0, 0, 11, 56, 724], true]]);
  assert.ok(read.pages[0].items.every(item => item.width > 0 && typeof item.fontName === 'string'));
  // a page's box, rotation and user unit as the PDF gives them (a CropBox with its own origin, /Rotate 90, /UserUnit 2)
  const turned = await walk.readDocument(pdfOf([{ stream: line(90, 700, 'A line of a cropped page.'), crop: [50, 60, 562, 752] },
    { stream: line(56, 700, 'A line of a turned page.'), rotate: 90 }, { stream: line(28, 370, 'A line in user units.', { size: 5.5 }), media: [0, 0, 306, 396], userUnit: 2 }]));
  assert.deepEqual(turned.pages.map(page => [page.view, page.rotate, page.userUnit]),
    [[[50, 60, 562, 752], 0, 1], [[0, 0, 612, 792], 90, 1], [[0, 0, 306, 396], 0, 2]]);
  // what the library refuses is an error, not a reading
  assert.match((await walk.readDocument(Buffer.from('not a PDF at all'))).error, /refused it/);
  // the library's width for text whose matrix is turned 90 degrees is the advance along the text, as for upright text (R2b)
  const pain = await walk.readDocument(pdfOf([[line(56, 700, 'pain'), line(300, 100, 'pain', { matrix: [0, 1, -1, 0] })].join('\n')]));
  const [upright, rotated] = pain.pages[0].items.filter(item => item.str === 'pain');
  assert.deepEqual(rotated.transform, [0, 11, -11, 0, 300, 100]);
  assert.equal(rotated.width, upright.width);
});

test('the library\'s viewport, as the walk computes it, is the page\'s own: rotations, a box with its own origin, a user unit', async () => {
  const pdfjs = await import(require('node:url').pathToFileURL(path.join(walk.PDF_LIBRARY, 'legacy', 'build', 'pdf.min.mjs')).href);
  const pages = [{ stream: 'BT ET', rotate: 0 }, { stream: 'BT ET', rotate: 90 }, { stream: 'BT ET', rotate: 180 }, { stream: 'BT ET', rotate: 270 },
    { stream: 'BT ET', crop: [50, 60, 562, 752] }, { stream: 'BT ET', media: [0, 0, 306, 396], userUnit: 2, rotate: 90 }];
  const task = pdfjs.getDocument({ data: new Uint8Array(pdfOf(pages)), isEvalSupported: false, useWasm: false, verbosity: 0 });
  try {
    const document = await task.promise;
    for (let number = 1; number <= pages.length; number += 1) {
      const page = await document.getPage(number);
      for (const scale of [0.8, 1.5]) {
        assert.deepEqual(walk.viewportTransform(page.view, page.rotate, page.userUnit, scale).map(value => Math.round(value * 1e6) / 1e6),
          page.getViewport({ scale }).transform.map(value => Math.round(value * 1e6) / 1e6), `page ${number} at ${scale}`);
      }
    }
  } finally {
    await task.destroy();
  }
});

test('R1: an overprint copy is the same string at the same height, near an earlier item\'s origin; any earlier item, at linear cost', t => {
  const copies = list => [...walk.overprintCopies(list)];
  // fake bold: the same line drawn again 0.3 pt to the right
  assert.deepEqual(copies([at('DIAGNOSIS: TUBULAR ADENOMA.', 11, 56, 700, 160), at('DIAGNOSIS: TUBULAR ADENOMA.', 11, 56.3, 700, 160)]), [1]);
  // any earlier item: a line printer's overstrike of nine items is found item by item, beyond any window
  const nine = dx => ['IMPRESSION:', ' ', 'TWO', ' ', 'POLYPS', ' ', 'WERE', ' ', 'REMOVED.'].map((str, k) => at(str, 9, 56 + dx + k * 30, 700, str.length * 5.4));
  assert.deepEqual(copies([...nine(0), ...nine(0.2)]), [9, 11, 13, 15, 17], 'every copy with a character that is not white space');
  assert.deepEqual(copies([at('Polyp', 10, 50, 700, 26), ...Array(40).fill(at('x', 10, 300, 100, 5)), at('Polyp', 10, 50.5, 700, 26)]).filter(index => index > 40), [41]);
  // the heights agree within 1% of the larger: the same string at another size at the same place is no copy (verify-4 gap 1)
  assert.deepEqual(copies([at('Polyp', 10, 50, 700, 26), at('Polyp', 24, 50, 700, 62)]), []);
  assert.deepEqual(copies([at('Polyp', 10, 50, 700, 26), at('Polyp', 10.1, 50, 700, 26)]), [1], 'within 1%');
  assert.deepEqual(copies([at('Polyp', 10, 50, 700, 26), at('Polyp', 10.11, 50, 700, 26)]), [], 'beyond 1%');
  // within max(1, 0.2 x the later item's height), in a straight line
  assert.deepEqual(copies([at('Polyp', 4, 50, 700, 10), at('Polyp', 4, 50, 701, 10)]), [1], '1.0 at 4 pt: max(1, 0.8)');
  assert.deepEqual(copies([at('Polyp', 4, 50, 700, 10), at('Polyp', 4, 50.75, 700.75, 10)]), [], 'a straight line of 1.06, though each axis is within 1.0');
  assert.deepEqual(copies([at('Polyp', 10, 50, 700, 26), at('Polyp', 10, 50, 702, 26)]), [1], '2.0 at 10 pt: 0.2 x 10');
  assert.deepEqual(copies([at('Polyp', 10, 50, 700, 26), at('Polyp', 10, 50, 702.125, 26)]), [], 'beyond 2.0');
  assert.deepEqual(copies([at('Polyp', 10, 50, 700, 26), at('Polyp', 10, 51.5, 701.5, 26)]), [], 'a straight line of 2.12, though each axis is within 2.0');
  assert.deepEqual(copies([at('Polyp', 20, 50, 700, 52), at('Polyp', 20, 53.9, 700, 52)]), [1], '0.2 x 20 pt = 4');
  assert.deepEqual(copies([at('Polyp', 20, 50, 700, 52), at('Polyp', 20, 54.1, 700, 52)]), []);
  assert.deepEqual(copies([at('Polyp', 20, 50, 700, 52), at('Polyp', 19.9, 53.99, 700, 52)]), [], 'the later item\'s own height: 3.99 is past 0.2 x 19.9');
  // NFKC on both sides; white space alone is never a copy; a bare string has no geometry and is never one
  assert.deepEqual(copies([at('ﬁnding', 10, 50, 700, 26), at('finding', 10, 50.2, 700, 26)]), [1]);
  assert.deepEqual(copies([at('   ', 10, 50, 700, 9), at('   ', 10, 50, 700, 9)]), []);
  assert.deepEqual(copies(['Polyp', 'Polyp', at('Polyp', 10, 50, 700, 26)]), []);
  // a copy of a copy, and three drawings: every later one
  assert.deepEqual(copies([at('FINDINGS', 11, 56, 670, 50), at('FINDINGS', 11, 56.25, 670, 50), at('FINDINGS', 11, 56.5, 670, 50)]), [1, 2]);
  // cost (ROUND5 R1): a page of 20,000 items, 2,000 strings drawn 10 times each at distinct places, and a page of 20,000
  // identical strings at distinct places, each made ready in well under a second (bound: 1000 ms)
  const many = Array.from({ length: 20000 }, (_, k) => at(`term ${k % 2000}`, 10, 20 + (k % 100) * 5.5, 20 + Math.floor(k / 100) * 3.7, 30));
  const same = Array.from({ length: 20000 }, (_, k) => at('same words', 10, 20 + (k % 200) * 2.9, 20 + Math.floor(k / 200) * 7.3, 30));
  for (const [what, list] of [['2,000 strings x 10', many], ['20,000 identical strings', same]]) {
    const started = process.hrtime.bigint();
    const model = walk.pageModel(1, list);
    const ms = Number(process.hrtime.bigint() - started) / 1e6;
    assert.equal(model.copies.size, 0, what);
    assert.ok(ms < 1000, `${what}: ${ms.toFixed(0)} ms`);
    t.diagnostic(`R1 cost, ${what}: ${ms.toFixed(0)} ms`);
  }
});

test('R2a: the number separators are pinned, and are exactly what Unicode\'s word boundaries join between two digits', () => {
  const pinned = [0x0027, 0x002C, 0x002E, 0x003B, 0x037E, 0x0589, 0x060C, 0x060D, 0x066C, 0x07F8, 0x2018, 0x2019, 0x2024, 0x2044,
    0xFE50, 0xFE52, 0xFE54, 0xFF07, 0xFF0C, 0xFF0E, 0xFF1B];
  assert.deepEqual([...walk.NUMBER_SEPARATORS].sort((a, b) => a - b), pinned);
  const words = new Intl.Segmenter('en', { granularity: 'word' });
  const segments = text => [...words.segment(text)].length;
  const joins = cp => segments(`1${String.fromCodePoint(cp)}2`) === 1 && segments(`1${String.fromCodePoint(cp)}`) === 2 && segments(`${String.fromCodePoint(cp)}2`) === 2;
  for (const cp of pinned) assert.ok(joins(cp), `U+${cp.toString(16)}`);
  // and no other: letters, digits, marks, format characters, connectors and unassigned, private and surrogate code points
  // join for other reasons or never (word-break classes ALetter, Numeric, Extend, Format, ExtendNumLet, Other), so every
  // other code point is asked
  const skip = /[\p{L}\p{N}\p{M}\p{Cf}\p{Pc}\p{Cn}\p{Co}]/u;
  const found = [];
  for (let cp = 0; cp <= 0x10ffff; cp += 1) {
    if (cp >= 0xd800 && cp <= 0xdfff) continue;
    if (!skip.test(String.fromCodePoint(cp)) && joins(cp)) found.push(cp);
  }
  assert.deepEqual(found, pinned, `ICU ${process.versions.icu}, Unicode ${process.versions.unicode}`);
});

test('R2a: a number\'s separator between two digits keeps them one word, at either end of an occurrence', () => {
  assert.equal(find('1 cm lesion', items('A 2.1 cm lesion was excised.')).count, 0, '(start, a)');
  assert.equal(find('.5 mg', items('Take 2.5 mg daily.')).count, 0, '(start, b)');
  assert.equal(find('Hemoglobin 12', items('Hemoglobin 12.5 g/dL')).count, 0, '(end, a)');
  assert.equal(find('2.', items('Take 2.5 mg.')).count, 0, '(end, b)');
  assert.equal(find('2,500 units', items('Heparin 2,500 units IV')).count, 1);
  assert.equal(find('1990', items('the 1990’s')).count, 1, 'a letter after the separator');
  assert.equal(find('5 mg', items('Dose 2. 5 mg later')).count, 1, 'a space after the point');
  assert.equal(find('５ mg', items('１２．５ mg')).count, 0, 'the page\'s code points as written: a fullwidth point between fullwidth digits');
  assert.equal(find('٥٠٠ mL', items('Loss ١٬٥٠٠ mL')).count, 0, 'an Arabic thousands separator between Arabic-Indic digits');
  assert.equal(find('5 mg', items('Dose 2‧5 mg')).count, 1, 'a hyphenation point is no number separator');
  // reading stops at an edge R2b makes: a digit on the far side of a separate drawing is no code point
  assert.equal(find('5 mg', items(at('Total 12', 10, 56, 700, 40), at('.5 mg', 10, 96, 700, 25))).count, 0, 'the drawings continue each other');
  assert.equal(find('5 mg', items(at('Total 12', 10, 56, 700, 40), at('.5 mg', 10, 50, 700, 25))).count, 1, 'the second jumps back');
});

test('R2b: two drawings with nothing between them meet at a word edge unless the second visibly continues the first', () => {
  // a raised, smaller footnote marker glued to a word is an edge on both sides
  const marker = items(at('Assessment: type 2 diabetes mellitus', 11, 56, 700, 190), at('1', 7, 246, 704, 3.9), at(', well controlled.', 11, 249.9, 700, 85));
  assert.equal(find('type 2 diabetes mellitus', marker).count, 1);
  assert.equal(find('mellitus1', marker).count, 1);
  // a word drawn in two fonts, continuously, stays one word; the library's join after fake bold jumps back: an edge
  assert.equal(find('pain', items(at('pain', 11, 56, 700, 20.2), at('less', 11, 76.2, 700, 18.3))).count, 0);
  assert.equal(find('Chest pain', items(at('Diagnosis: Chest pain', 11, 56, 700, 107), at('Chest pain since this morning.', 11, 111.3, 700, 150))).count, 2);
  // the limits: heights within 5%, the next origin within 0.25 x height of the end along, 0.1 x height across
  const pair = (second, width = 20) => find('pain', items(at('pain', 10, 56, 700, width), second));
  assert.equal(pair(at('less', 10.5, 76, 700, 18)).count, 0, 'heights 5% apart continue');
  assert.equal(pair(at('less', 10.6, 76, 700, 18)).count, 1, 'beyond 5%');
  assert.equal(pair(at('less', 10, 78.5, 700, 18)).count, 0, '2.5 along past the end continues');
  assert.equal(pair(at('less', 10, 78.6, 700, 18)).count, 1);
  assert.equal(pair(at('less', 10, 76, 701, 18)).count, 0, '1.0 across continues');
  assert.equal(pair(at('less', 10, 76, 701.1, 18)).count, 1);
  assert.equal(pair(at('less', 10, 76, 700, 18), 0).count, 1, 'no width: no usable geometry');
  assert.equal(find('pain', items(at('pain', 10, 56, 700, 20), 'less')).count, 1, 'a bare string meets an edge on each side');
  assert.equal(find('polyp', items('the', 'polyp', 's')).count, 1);
  // the text direction of a turned line (the library's width is the advance along it)
  assert.equal(find('pain', items({ str: 'pain', transform: [0, 11, -11, 0, 300, 100], width: 20.2 }, { str: 'less', transform: [0, 11, -11, 0, 300, 120.2], width: 18.3 })).count, 0);
  assert.equal(find('pain', items({ str: 'pain', transform: [0, 11, -11, 0, 300, 100], width: 20.2 }, { str: 'less', transform: [0, 11, -11, 0, 320.2, 100], width: 18.3 })).count, 1);
  // a line break or white space between the drawings is no seam: R2 reads them as it always did
  assert.equal(find('removed', items('one polyp', EOL, 'removed today')).count, 1);
  assert.equal(find('polyp', items(at('polyp ', 10, 56, 700, 30), at('removed', 10, 86, 700, 40))).count, 1);
});

test('R2c: a Han ideograph or a hiragana character is a word of its own; katakana stays a word part', () => {
  const chinese = items('患者有糖尿病史和高血压');
  assert.deepEqual([find('糖尿病', chinese).count, find('高血压', chinese).count], [1, 1]);
  assert.equal(find('高血圧', items('高血圧の治療')).count, 1);
  assert.equal(find('血圧', items('高血圧の治療')).count, 1, 'Han beside Han');
  assert.equal(find('Ａ型', items('Ａ型インフルエンザ')).count, 1, 'a quote that ends in Han asks for no edge');
  assert.equal(find('インフル', items('インフルエンザ')).count, 0, 'katakana beside katakana is one word');
  assert.equal(find('pain', items('pain漢')).count, 1, 'a Han ideograph after a Latin word is an edge');
  assert.equal(find('pain', items('painの')).count, 1, 'and a hiragana character');
  assert.equal(find('pain', items('painカ')).count, 0, 'a katakana character is a word part');
});

test('the shared examples of round 5 (ROUND5.md), each as the table counts it', () => {
  const nine = dx => ['IMPRESSION:', ' ', 'TWO', ' ', 'POLYPS', ' ', 'WERE', ' ', 'REMOVED.'].reduce((list, str) => {
    const x = list.length ? list[list.length - 1].transform[4] + list[list.length - 1].width : 56 + dx;
    return [...list, at(str, 9, x, 700, str.length * 5.4)];
  }, []);
  const rows = [
    [1, items('A 2.1 cm lesion was excised.'), [['1 cm lesion', 0]]],
    [2, items('Lisinopril 2.5 mg daily.'), [['5 mg daily', 0], ['2.5 mg daily', 1]]],
    [3, items('Hemoglobin 12.5 g/dL'), [['Hemoglobin 12', 0]]],
    [4, items('Estimated blood loss 1,500 mL.'), [['500 mL', 0], ['1,500 mL', 1]]],
    [5, items('1. Hypokalemia, potassium 3.1.'), [['1.', 1]]],
    [6, items('Take 2.5 mg.'), [['2.', 0]]],
    [7, items('A 15 mm polyp; a 5 mm polyp.'), [['5 mm', 1]]],
    [8, items('Sections 3.1.2 and 4.'), [['3.1', 0], ['3.1.2', 1]]],
    [9, items('Dose 2. 5 mg later'), [['5 mg', 1]]],
    [10, items('１２．５ mg'), [['５ mg', 0]]],
    [11, items('the 1990’s'), [['1990', 1]]],
    [12, items(at('Assessment: type 2 diabetes mellitus', 11, 56, 700, 190), at('1', 7, 246, 704, 3.9), at(', well controlled.', 11, 249.9, 700, 85)),
      [['type 2 diabetes mellitus', 1], ['mellitus1', 1]]],
    [13, items(at('pain', 11, 56, 700, 20.2), at('less', 11, 76.2, 700, 18.3)), [['pain', 0], ['painless', 1]]],
    [14, items(at('Diagnosis: Chest pain', 11, 56, 700, 107), at('Chest pain since this morning.', 11, 111.3, 700, 150)),
      [['Diagnosis: Chest pain', 1], ['Chest pain since this morning.', 1], ['Chest pain', 2]]],
    [15, items('the', 'polyp', 's'), [['polyp', 1]]],
    [16, items(at('Total 12', 10, 56, 700, 40), at('.5 mg', 10, 96, 700, 25)), [['5 mg', 0]]],
    [17, items(at('Total 12', 10, 56, 700, 40), at('.5 mg', 10, 50, 700, 25)), [['5 mg', 1]]],
    [18, items('患者有糖尿病史和高血压'), [['糖尿病', 1], ['高血压', 1]]],
    [19, items('高血圧の治療'), [['高血圧', 1]]],
    [20, items({ str: 'pain', transform: [0, 11, -11, 0, 300, 100], width: 20.2 }, { str: 'less', transform: [0, 11, -11, 0, 300, 120.2], width: 18.3 }), [['pain', 0]]],
    [21, items(...nine(0), ...nine(0.2)), [['TWO POLYPS', 1], ['IMPRESSION: TWO POLYPS WERE REMOVED.', 1]]],
    [22, items(at('Polyp', 10, 50, 700, 26), at('Polyp', 24, 50, 700, 62)), [['Polyp', 2]]],
  ];
  assert.equal(rows.length, 22);
  for (const [row, page, quotes] of rows) {
    for (const [text, count] of quotes) assert.equal(find(text, page).count, count, `row ${row}: ${text}`);
  }
});

test('the walk\'s own search: white space and NFKC ignored, exact case first, every occurrence, the quote\'s page and the next, never another', () => {
  const page1 = items('Patchy erythema was seen in the gastric antrum.', EOL, 'Cold forceps biopsies were taken from the gastric antrum.', EOL);
  const page2 = items('Colonoscopy: The colonoscope was advanced to the cecum.', EOL, 'Impression: antral erythema.');
  const document = documentOf(page1, page2);
  const one = search({ text: 'Cold  forceps\nbiopsies were taken', page: 1 }, document);
  assert.deepEqual([one.status, one.scope, one.caseBlind, one.count, one.pages, one.note], ['marked', 'page', false, 1, [1], 'Marked on page 1.']);
  assert.equal(search({ text: 'Coldforcepsbiopsies', page: 1 }, document).count, 1, 'white space ignored entirely');
  assert.equal(find('ﬁ', items('the fi glyph')).count, 1, 'NFKC on both sides');
  const twice = search({ text: 'the gastric antrum.', page: 1 }, document);
  assert.deepEqual([twice.count, twice.note], [2, 'These words appear 2 times on page 1. Each is marked.']);
  const blind = search({ text: 'PATCHY ERYTHEMA WAS SEEN', page: 1 }, document);
  assert.deepEqual([blind.status, blind.caseBlind, blind.count], ['marked', true, 1]);
  assert.deepEqual([find('cold snare', items('cold snare and COLD SNARE')).count, find('cold snare', items('cold snare and COLD SNARE')).caseBlind], [1, false]);
  const run = search({ text: 'taken from the gastric antrum. Colonoscopy: The colonoscope was advanced', page: 1 }, document);
  assert.deepEqual([run.scope, run.count, run.pages, run.note], ['continued', 1, [1, 2], 'Marked on page 1, continuing onto page 2.']);
  const elsewhere = search({ text: 'Impression: antral erythema.', page: 1 }, document);
  assert.deepEqual([elsewhere.status, elsewhere.pages, elsewhere.note], ['not_found', [],
    'These exact words are not in the searchable words of page 1, so nothing is marked. Page 1 is shown.'], 'never another page');
  const anywhere = search({ text: 'antral erythema', page: null }, document);
  assert.deepEqual([anywhere.scope, anywhere.pages, anywhere.note], ['document', [2], 'Marked on page 2.']);
  assert.equal(search({ text: 'erythema', page: null }, document).note, 'These words appear 2 times, on pages 1 and 2. Each is marked.');
  assert.deepEqual([search({ text: 'x', page: 3 }, document).status, search({ text: 'x', page: 3 }, document).note],
    ['missing_page', 'This passage names page 3, but the document has 2 pages. Nothing is marked.']);
  assert.equal(search({ text: '  ​ ', page: 1 }, document).note, 'This passage has no words to mark.');
  // R2 kept: a letter, a digit or a mark beside an occurrence turns it away, read in the page's text as written
  const words = items('The patient was told to bathe ending the preparation at noon.', EOL, 'Findings: the end of the procedure was uneventful.', EOL,
    'Mild pain was reported; the abdomen was painless on palpation.', EOL, 'A 5 mm polyp was found; polypectomy was performed; no other polyps.');
  assert.deepEqual(['the end', 'pain', 'polyp'].map(text => find(text, words).count), [1, 1, 1]);
  assert.equal(find('not able', items('It was notable.')).count, 1, 'white space inside the quote stays ignored');
  assert.equal(find('.', items('a. b.')).count, 2, 'punctuation at both ends asks for no edge');
  assert.equal(find('clair', items('éclair')).status, 'not_found', 'a combining mark before');
  assert.equal(find('Botox', items('Botox™ was given.')).count, 1, 'a trade mark sign after it is an edge, though NFKC writes it "TM"');
  assert.equal(find('polyp', items('⑴polyp')).status, 'not_found', 'a parenthesised digit before is a digit');
  assert.equal(search({ text: 'antrum. Colon', page: 1 }, documentOf(items('the gastric antrum.'), items('Colonoscopy: advanced.'))).status, 'not_found');
  // R3: format characters are dropped from both sides
  for (const mark of ['­', '​', '‌', '‍', '⁠', '‎', '﻿']) {
    assert.equal(find(`alpha${mark}beta`, items('alphabeta was seen')).count, 1, `U+${mark.codePointAt(0).toString(16)}`);
  }
  assert.equal(find('alphabeta', items('alpha­beta')).count, 1);
  // R1 in the search: a copy is left out, its line break kept; a passage runs across it
  const bold = items(at('polyp', 10, 10, 700, 26), { ...at('polyp', 10, 10.3, 700, 26), hasEOL: true }, at('removed today', 10, 10, 686, 60));
  assert.deepEqual([find('polyp', bold).count, find('removed', bold).count, find('polyp removed', bold).count], [1, 1, 1]);
});

test('the notes when nothing is found: N1 where the page has searchable text, N2 where it has none, character for character', () => {
  const text = items('Bowel preparation was rated adequate.');
  assert.equal(search({ text: 'absent words', page: 1 }, documentOf(text)).note,
    'These exact words are not in the searchable words of page 1, so nothing is marked. Page 1 is shown.');
  assert.equal(search({ text: 'absent words', page: null }, documentOf(text)).note,
    'These exact words are not in the searchable words of this document, so nothing is marked.');
  for (const page of [items(), items(' ', EOL, ' ')]) {
    assert.equal(search({ text: 'absent words', page: 1 }, documentOf(page, text)).note,
      'Page 1 has no words that can be searched, so nothing is marked. Page 1 is shown.');
  }
  assert.equal(search({ text: 'absent words', page: null }, documentOf(items(), items(' '))).note,
    'This document has no words that can be searched, so nothing is marked.');
  assert.equal(search({ text: 'absent words', page: null }, documentOf(items(), text)).note,
    'These exact words are not in the searchable words of this document, so nothing is marked.');
});

test('release 4.6 (R46-6, settlement 1.l): the walk words a page with no text to search from the document\'s own page check, as the viewer does, and holds the viewer to it', () => {
  // the server's page check (document.page_check, its warnings' kinds and pages) names why a page has no text: words that
  // are an image, a scan or photo of a page - else the walk says no more than the reading shows, as the viewer must
  const text = items('Bowel preparation was rated adequate.');
  const blank = documentOf(items(), text);
  const result = walk.ownSearch({ text: 'absent words', page: 1 }, walk.documentModels(blank), blank.pageCount);
  const warned = (kind, pages) => ({ state: 'checked', pages: 2, text: null, warnings: [{ kind, pages, text: 'The server\'s words.' }] });
  assert.equal(walk.pdfQuoteNote(result, warned('drawn_text', [1])), "Page 1's words are an image that cannot be searched, so nothing is marked. Page 1 is shown.");
  assert.equal(walk.pdfQuoteNote(result, warned('picture', [1])), 'Page 1 is a scan or photo of a page that cannot be searched, so nothing is marked. Page 1 is shown.');
  for (const check of [null, undefined, {}, warned('picture', [2]), warned('low_resolution', [1]), { warnings: 'x' }, { warnings: [{ kind: 'drawn_text', pages: ['1'] }] }]) {
    assert.equal(walk.pdfQuoteNote(result, check), 'Page 1 has no words that can be searched, so nothing is marked. Page 1 is shown.', JSON.stringify(check));
  }
  const found = walk.ownSearch({ text: 'absent words', page: 2 }, walk.documentModels(blank), blank.pageCount);
  assert.equal(walk.pdfQuoteNote(found, warned('drawn_text', [2])), 'These exact words are not in the searchable words of page 2, so nothing is marked. Page 2 is shown.');
  // the reading carries the document's page check (chooseQuotes: the encounter's own), and the viewer's note is held to
  // the sentence it requires - the generic one on a drawn page is refused, and so is the drawn one with no warning
  const blankPaper = { ...DRAWN, ink: 0, low: 255, markPixels: 0, markContent: 0 };
  const reading = (note, pageCheck) => ({ ...pdfReading(blank, [drawn(1, [], [], blankPaper), drawn(2, layerOf(blank, 2))],
    { status: 'not_found', pages: [], count: 0, note, seen: new Map([[1, SEEN], [2, SEEN]]) }), pageCheck });
  const quote = { code: '43239', line: 'L1', text: 'absent words', page: 1 };
  const drawnNote = "Page 1's words are an image that cannot be searched, so nothing is marked. Page 1 is shown.";
  const plain = 'Page 1 has no words that can be searched, so nothing is marked. Page 1 is shown.';
  assert.doesNotMatch(walk.judgeQuote(quote, reading(drawnNote, warned('drawn_text', [1]))).problems.join(), /the note does not say what was done/);
  assert.match(walk.judgeQuote(quote, reading(plain, warned('drawn_text', [1]))).problems.join(), /the note does not say what was done, as written/);
  assert.match(walk.judgeQuote(quote, reading(drawnNote, null)).problems.join(), /the note does not say what was done, as written/);
  const control = walk.judgeQuote(quote, reading(plain, null));
  assert.deepEqual([control.outcome, control.problems], ['not_found', []], 'control: the reading is otherwise clean');
  assert.deepEqual([walk.judgeQuote(quote, reading(drawnNote, warned('drawn_text', [1]))).outcome], ['not_found']);
  // chooseQuotes reads the check from the encounter the walk was served (pageCheckOf), as the page does
  assert.deepEqual(walk.pageCheckOf({ document: { page_check: warned('picture', [1]) } }), warned('picture', [1]));
  for (const enc of [null, {}, { document: null }, { document: { page_check: null } }, { document: { page_check: 'checked' } }]) {
    assert.equal(walk.pageCheckOf(enc), null, JSON.stringify(enc));
  }
});

test('a chosen quote is judged against the walk\'s own reading: the viewer\'s marks, count, pages and note held to it, never taken at its word', () => {
  const document = documentOf(items(at('Patchy erythema was seen in the gastric antrum.', 11, 56, 740, 240, { hasEOL: true }),
    at('Cold forceps biopsies were taken from the gastric antrum.', 11, 56, 724, 290, { hasEOL: true }), at('COLD FORCEPS BIOPSIES WERE TAKEN.', 11, 56, 708, 220)));
  const tokens = layerOf(document);
  const quote = { code: '43239', line: 'L1', text: 'Cold forceps biopsies were taken', page: 1 };
  const right = marked(tokens, [1, 'Cold forceps biopsies were taken', 0]);
  const judge = (marks, fields = {}, pages = [drawn(1, tokens, marks)]) => walk.judgeQuote(quote, pdfReading(document, pages, fields));
  assert.deepEqual(judge(right), { outcome: 'once', off_page: 0, mismatched: 0, missed: 0, cut: 0, blank: 0, flags: 0, no_text: false, pages: 0,
    layers: 0, misaligned: 0, unseen: 0, problems: [] });
  // "not found" passes only where the walk finds nothing either (FM-4 M1, RCW-2 a)
  const silent = judge([], { status: 'not_found', pages: [], count: 0, note: 'These exact words are not in the searchable words of page 1, so nothing is marked. Page 1 is shown.' });
  assert.deepEqual([silent.outcome, silent.missed], ['unresolved', 1]);
  assert.match(silent.problems.join(), /the viewer says not_found, the walk's own search finds 1/);
  // the case, the count, other words, more than the words
  const capitals = judge([...right, ...marked(tokens, [2, 'COLD FORCEPS BIOPSIES WERE TAKEN', 1])], { count: 2, note: 'These words appear 2 times on page 1. Each is marked.' });
  assert.deepEqual([capitals.outcome, capitals.mismatched, capitals.missed], ['unresolved', 1, 0]);
  assert.equal(judge(marked(tokens, [2, 'COLD FORCEPS BIOPSIES WERE TAKEN', 0])).mismatched, 1);
  const twiceQuote = { ...quote, text: 'the gastric antrum.' };
  const both = marked(tokens, [0, 'the gastric antrum.', 0], [1, 'the gastric antrum.', 1]);
  assert.equal(walk.judgeQuote(twiceQuote, pdfReading(document, [drawn(1, tokens, both)], { count: 2, note: 'These words appear 2 times on page 1. Each is marked.' })).outcome, 'multi');
  const first = walk.judgeQuote(twiceQuote, pdfReading(document, [drawn(1, tokens, both.slice(0, 1))]));
  assert.deepEqual([first.outcome, first.missed], ['unresolved', 1]);
  assert.equal(judge(marked(tokens, [1, 'Cold forceps biopsies were', 0])).mismatched, 1);
  assert.equal(judge(marked(tokens, [1, 'Cold forceps biopsies were taken from', 0])).mismatched, 1);
  // the note, exactly
  assert.match(judge(right, { note: 'Marked.' }).problems.join(), /the note does not say what was done, as written/);
  // the reason names quotes by their line and page, never by their words
  assert.ok(!silent.problems.join().includes(quote.text));
  // the walk could not read the document: nothing it can hold the viewer to
  assert.match(walk.judgeQuote(quote, { ...pdfReading(document, [drawn(1, tokens, right)]), document: { error: 'the PDF library refused it (x)' } }).problems.join(),
    /could not read the PDF itself \(the PDF library refused it/);
});

test('B4: the viewer\'s page count, each drawn page\'s text layer and its overprint flags are held to the walk\'s own reading, both ways', () => {
  const document = documentOf(items(at('Cold forceps biopsies were taken.', 11, 56, 740, 170, { hasEOL: true }), at('Bowel preparation was adequate.', 11, 56, 724, 160)),
    items(at('A second page of the fictional report.', 11, 56, 740, 190)));
  const quote = { code: '43239', line: 'L1', text: 'Cold forceps biopsies were taken.', page: 1 };
  const tokens = layerOf(document);
  const right = marked(tokens, [0, 'Cold forceps biopsies were taken.', 0]);
  const pages = [drawn(1, tokens, right), drawn(2, layerOf(document, 2))];
  assert.equal(walk.judgeQuote(quote, pdfReading(document, pages)).outcome, 'once');
  // the page count: a viewer that drops the last page (R3CS-4) or adds one
  for (const count of [1, 3]) {
    const judged = walk.judgeQuote(quote, pdfReading(document, pages, { pageCount: count }));
    assert.deepEqual([judged.outcome, judged.pages], ['unresolved', 1]);
    assert.match(judged.problems.join(), new RegExp(`the viewer shows ${count} page\\(s\\); the document has 2`));
  }
  // and the walk's search, its pages and its notes go by its own count (B3): a viewer one page short that says the
  // quote's page is missing is told the words are on that page
  const second = { ...quote, text: 'A second page of the fictional report.', page: 2 };
  const short = walk.judgeQuote(second, pdfReading(document, [drawn(1, tokens)], { pageCount: 1, status: 'missing_page', pages: [], count: 0,
    note: 'This passage names page 2, but the document has 1 page. Nothing is marked.' }));
  assert.match(short.problems.join(), /the viewer says missing_page, the walk's own search finds 1/);
  assert.match(short.problems.join(), /the note does not say what was done, as written/);
  // the text layer: each span the next item with text, in order - read from the next page, a span dropped, one changed
  const layer = edit => walk.judgeQuote(quote, pdfReading(document, [drawn(1, edit(structuredClone(tokens)), right), pages[1]]));
  for (const [what, edit] of [['the next page\'s text', () => layerOf(document, 2)], ['a span dropped', list => list.slice(1)],
    ['a span changed', list => { list[2].text = 'Bowel preparation was poor.'; return list; }], ['a span added', list => [...list, { kind: 'item', text: 'x', copy: false, box: [1, 1, 1, 1] }]]]) {
    const judged = layer(edit);
    assert.equal(judged.layers, 1, what);
    assert.match(judged.problems.join(), /the text layer of page 1 is not the document's text/, what);
  }
  // the overprint flags equal the walk's own copies, both ways: a flag on real text, and a copy without its flag (R3CS-5)
  const bold = documentOf(items(at('DIAGNOSIS: TUBULAR ADENOMA.', 11, 56, 700, 160), at('DIAGNOSIS: TUBULAR ADENOMA.', 11, 56.3, 700, 160, { hasEOL: true }),
    at('The procedure was uneventful.', 11, 56, 680, 140)));
  const boldTokens = layerOf(bold);
  assert.deepEqual(boldTokens.filter(token => token.kind === 'item').map(token => token.copy), [false, true, false]);
  const boldQuote = { ...quote, text: 'DIAGNOSIS: TUBULAR ADENOMA.' };
  const boldMarks = marked(boldTokens, [0, 'DIAGNOSIS: TUBULAR ADENOMA.', 0]);
  assert.equal(walk.judgeQuote(boldQuote, pdfReading(bold, [drawn(1, boldTokens, boldMarks)])).outcome, 'once');
  const unflagged = structuredClone(boldTokens);
  unflagged[1].copy = false;
  const missing = walk.judgeQuote(boldQuote, pdfReading(bold, [drawn(1, unflagged, boldMarks)]));
  assert.deepEqual([missing.outcome, missing.flags], ['unresolved', 1]);
  assert.match(missing.problems.join(), /1 overprint cop\(ies\) of page 1 are not flagged/);
  const extra = structuredClone(boldTokens);
  extra[3].copy = true;
  const flagged = walk.judgeQuote(boldQuote, pdfReading(bold, [drawn(1, extra, boldMarks)]));
  assert.match(flagged.problems.join(), /1 span\(s\) of page 1 are flagged as an overprint copy and are not one/);
  // the same string at another size at the same place is no copy (verify-4 gap 1): a viewer that does not flag it passes
  const sizes = documentOf(items(at('Polyp', 10, 50, 700, 26), at('Polyp', 24, 50, 700, 62)));
  const sizeTokens = layerOf(sizes);
  assert.equal(walk.judgeQuote({ ...quote, text: 'Polyp' }, pdfReading(sizes, [drawn(1, sizeTokens, marked(sizeTokens, [0, 'Polyp', 0], [1, 'Polyp', 1]))],
    { count: 2, note: 'These words appear 2 times on page 1. Each is marked.' })).outcome, 'multi');
  // a mark in a copy is refused
  const inCopy = walk.judgeQuote(boldQuote, pdfReading(bold, [drawn(1, boldTokens, [...boldMarks, ...marked(boldTokens, [1, 'DIAGNOSIS: TUBULAR ADENOMA.', 0])])]));
  assert.match(inCopy.problems.join(), /an overprint copy is marked/);
});

const PLACED = page => `Marked on page ${page}, where the second reading of the page image found this quote. The mark is that reading's, not a match to the file.`;

test('release 5.1 (R51-4): a quote the walk does not find is held to the place served with it - one box there, seen, and its note - and a box no place asks for is refused', () => {
  const scan = documentOf(items(at('Fax 12/01/2026 14:32 from a made-up clinic', 8, 56, 770, 160)), items());
  const place = [100, 200, 600, 230];
  const quote = { code: '43239', line: 'L1', text: 'Cold forceps biopsies were taken', page: 1, place };
  // the box as readPdfPage reads it on a page of 612 x 792 CSS px: 4 thousandths wider on each side
  const over = ([left, top, right, bottom], { pad = 4, down = 0, seen = true } = {}) => ({ seen,
    box: [(left - pad) * 0.612, (top - pad + down) * 0.792, (right - left + 2 * pad) * 0.612, (bottom - top + 2 * pad) * 0.792] });
  const blankPaper = { ...DRAWN, ink: 0, low: 255, markPixels: 0, markContent: 0 };
  const judge = (boxes, fields = {}, { asked = quote, second = [], marks = [] } = {}) => walk.judgeQuote(asked, pdfReading(scan,
    [{ ...drawn(1, layerOf(scan), marks), places: boxes }, { ...drawn(2, [], [], blankPaper), places: second }],
    { status: 'placed', pages: [1], count: 1, note: PLACED(1), boxes: boxes.length + second.length, ...fields }));
  const right = judge([over(place)]);
  assert.deepEqual([right.outcome, right.problems, right.misaligned], ['placed', [], 0]);
  // each way the mark can be wrong fails, and says why
  const n1 = 'These exact words are not in the searchable words of page 1, so nothing is marked. Page 1 is shown.';
  for (const [name, judged, why] of [
    ['no box', judge([]), /0 box\(es\) drawn for its place, not one/],
    ['two boxes', judge([over(place), over(place)]), /2 box\(es\) drawn for its place, not one/],
    ['a box the pages read do not hold', judge([over(place)], { boxes: 2 }), /2 box\(es\) drawn for its place, not one/],
    ['a line lower', judge([over(place, { down: 30 })]), /its box lies 23\.8 px from its place/],
    ['no wider than the place', judge([over(place, { pad: 0 })]), /its box lies 3\.2 px from its place/],
    ['not seen', judge([over(place, { seen: false })]), /its box cannot be seen/],
    ['on another page', judge([], {}, { second: [over(place)] }), /its box is on page 2/],
    ['nothing marked, though a place is served', judge([], { status: 'not_found', pages: [], count: 0, note: n1 }), /the viewer says not_found, and a place is served for this quote/],
    ['said to be found', judge([over(place)], { status: 'marked' }), /the viewer says marked, the walk's own search finds none/],
    ['the note of a match', judge([over(place)], { note: 'Marked on page 1.' }), /the note does not say what was done, as written/],
    ['no count', judge([over(place)], { count: 0 }), /the viewer counts 0, the walk's own search 1/],
    ['no page named', judge([over(place)], { pages: [] }), /the viewer names page\(s\) \[\], the walk's own search \[1\]/],
    ['a quote with no place', judge([over(place)], {}, { asked: { ...quote, place: undefined } }), /the viewer says placed, and no place asks for a mark/],
    ['a stray box', judge([over(place)], { status: 'not_found', pages: [], count: 0, note: n1 }, { asked: { ...quote, place: undefined } }), /1 box\(es\) drawn, and no place asks for one/],
  ]) {
    assert.equal(judged.outcome, 'unresolved', name);
    assert.match(judged.problems.join(), why, name);
  }
  // words the walk finds keep their marks, whatever place came with them, and a box beside them is refused
  const found = { ...quote, text: 'from a made-up clinic' };
  const marks = marked(layerOf(scan), [0, found.text, 0]);
  const words = { status: 'marked', note: 'Marked on page 1.' };
  assert.deepEqual([judge([], words, { asked: found, marks }).outcome, judge([over(place)], words, { asked: found, marks }).outcome], ['once', 'unresolved']);
  // a page the document does not have: no place there
  const beyond = judge([], { status: 'missing_page', pages: [], count: 0, note: 'This passage names page 3, but the document has 2 pages. Nothing is marked.' }, { asked: { ...quote, page: 3 } });
  assert.deepEqual([beyond.outcome, beyond.problems], ['not_found', []]);
  // the check: a scan whose every quote has its place passes, counted apart
  const made = walk.quoteMarkChecks([{ quote, reading: pdfReading(scan, [{ ...drawn(1, layerOf(scan)), places: [over(place)] }, drawn(2, [], [], blankPaper)],
    { status: 'placed', note: PLACED(1), boxes: 1 }) }]);
  assert.deepEqual([made.status, made.data.placed, made.data.not_found, made.data.unresolved], ['pass', 1, 0, 0], made.reason);
  assert.match(made.reason, /, 1 marked where the second reading found them, 0 not found /);
});

test('release 5.1 (R51-3): the walk reads a place from the served note itself: four whole thousandths beside a reading that found the quote', () => {
  const note = (places, reads = ['as_written']) => ({ kinds: ['picture'], pages: [1], text: 'Made-up words.', reads, places });
  const good = [0, 0, 1000, 500];
  for (const box of [good, [300, 91, 316, 675], [900, 0, 1000, 1000]]) assert.deepEqual(walk.servedPlace(note([box]), 0), box, 'half the page tall, or a line down a page scanned sideways');
  assert.deepEqual(walk.servedPlace(note([null, good], ['not_on_page', 'other_words']), 1), good);
  for (const box of [null, undefined, 'x', {}, [], [1, 2, 3], [1, 2, 3, 4, 5], [1.5, 2, 3, 4], ['1', 2, 3, 4], [true, 2, 3, 4], [-1, 0, 10, 10], [0, -1, 10, 10], [10, 0, 10, 10],
    [0, 10, 10, 10], [0, 0, 1001, 10], [0, 990, 10, 1001], [0, 0, 101, 501], [NaN, 0, 10, 10]]) {
    assert.equal(walk.servedPlace(note([box]), 0), null, JSON.stringify(box));
  }
  for (const read of ['not_on_page', 'unreadable', 'not_read', 'maybe', null, undefined, 7]) assert.equal(walk.servedPlace(note([good], [read]), 0), null, String(read));
  for (const other of [null, undefined, {}, { places: good }, { reads: ['as_written'] }, { reads: 'as_written', places: [good] }]) assert.equal(walk.servedPlace(other, 0), null, JSON.stringify(other));
  // each quote takes its own, counted before a quote with no words is dropped; a quote with none has no such key
  const quotes = [{ text: ' ', page: 1 }, { text: 'one', page: 1 }, { text: 'two', page: 2 }];
  const enc = { codes: [{ code: '43239', line: 'L1', quotes, page_note: note([[1, 1, 2, 2], good, null], ['as_written', 'as_written', 'as_written']) }] };
  assert.deepEqual(walk.servedQuotes(enc), [{ code: '43239', line: 'L1', text: 'one', page: 1, place: good }, { code: '43239', line: 'L1', text: 'two', page: 2 }]);
});

test('B4: every marked span lies where its item is drawn: shifted 8 pt or 22 px down, a line up or scaled 6% larger, it fails', () => {
  const lines = ['Indication: surveillance of a fictional polyp.', 'Cold forceps biopsies were taken from the antrum.', 'Impression: two small polyps were removed.'];
  const document = documentOf(items(...lines.map((text, k) => at(text, 11, 56, 500 - k * 14, text.length * 5.6, { hasEOL: true }))));
  const quote = { code: '43239', line: 'L1', text: lines[1], page: 1 };
  const tokens = layerOf(document);
  const marks = marked(tokens, [1, lines[1], 0]);
  const judge = move => {
    const moved = structuredClone(tokens);
    for (const token of moved) if (token.box) token.box = move(token.box);
    return walk.judgeQuote(quote, pdfReading(document, [drawn(1, moved, marks)]));
  };
  assert.equal(judge(box => box).outcome, 'once');
  assert.equal(judge(([x, y, w, h]) => [x + 2, y + 2, w, h]).outcome, 'once', '2 CSS px either way is within the tolerance');
  for (const [what, move] of [['8 pt down', ([x, y, w, h]) => [x, y + 8, w, h]], ['22 px down', ([x, y, w, h]) => [x, y + 22, w, h]],
    ['a line up', ([x, y, w, h]) => [x, y - 14, w, h]], ['scaled 6% larger', ([x, y, w, h]) => [x * 1.06, y * 1.06, w * 1.06, h * 1.06]],
    ['moved past the run', ([x, y, w, h]) => [x + w * 0.75, y, w, h]]]) {
    const judged = judge(move);
    assert.deepEqual([judged.outcome, judged.misaligned], ['unresolved', 1], what);
    assert.match(judged.problems.join(), /1 marked span\(s\) of page 1 do not lie where their words are drawn/, what);
  }
  // the place, computed on a turned page, a box with its own origin and a user unit, from the library's own geometry
  for (const page of [{ view: [0, 0, 612, 792], rotate: 90, userUnit: 1 }, { view: [50, 60, 562, 752], rotate: 180, userUnit: 1 },
    { view: [0, 0, 306, 396], rotate: 270, userUnit: 2 }]) {
    const item = at('Cold forceps biopsies were taken.', 11, 90, 300, 170);
    const size = page.rotate % 180 ? [792 * 0.7, 612 * 0.7] : [612 * 0.7, 792 * 0.7];
    const place = walk.spanPlacement(item, boxOf(item, page, size), page, size, 0.8);
    assert.ok(walk.placedRight(place), JSON.stringify(place));
    assert.ok(!walk.placedRight(walk.spanPlacement(item, boxOf({ ...item, transform: [11, 0, 0, 11, 90, 292] }, page, size), page, size, 0.8)), `8 pt off on ${page.rotate}`);
  }
  // a slanted font (the transform sheared, as a made-up italic): the text layer turns the span by the direction alone
  const italic = { str: 'Cold forceps biopsies were taken.', transform: [11, 0, 2.3, 11, 90, 300], width: 170, hasEOL: false };
  assert.ok(walk.placedRight(walk.spanPlacement(italic, boxOf(italic, document.pages[0]), document.pages[0], [612, 792], 0.8)));
  // a vertical font, or an item with no height, is not placed (and not counted)
  assert.equal(walk.spanPlacement(at('x', 0, 1, 1, 1), [0, 0, 1, 1], document.pages[0], [612, 792], 0.8), null);
  assert.equal(walk.spanPlacement({ ...at('x', 10, 1, 1, 5), fontName: 'v' }, [0, 0, 1, 1], { ...document.pages[0], styles: { v: { vertical: true } } }, [612, 792], 0.8), null);
});

test('S5: every run of an occurrence\'s marked text is read at both ends, so a cut inside a character is seen', () => {
  const quote = { code: '43239', line: 'L1', text: 'Jose Garcia', page: 1 };
  // RCW-3: the accent is an item of its own and left unmarked between two marked parts of one occurrence
  const document = documentOf(items('The patient ', 'Jose', '́', ' ', 'Garcia', ' was seen.'));
  const tokens = layerOf(document);
  const cut = walk.judgeQuote(quote, pdfReading(document, [drawn(1, tokens, marked(tokens, [1, 'Jose', 0], [4, 'Garcia', 0]))]));
  assert.equal(cut.cut, 1);
  assert.match(cut.problems.join(), /1 marked part\(s\) begin or end inside a character/);
  const whole = walk.judgeQuote({ ...quote, text: 'José Garcia' }, pdfReading(document, [drawn(1, tokens, marked(tokens, [1, 'Jose', 0], [2, '́', 0], [4, 'Garcia', 0]))]));
  assert.deepEqual([whole.outcome, whole.cut], ['once', 0]);
  const jamo = documentOf(items('가', 'ᆫ', ' and more'));
  const jamoTokens = layerOf(jamo);
  assert.equal(walk.judgeQuote({ ...quote, text: '간' }, pdfReading(jamo, [drawn(1, jamoTokens, marked(jamoTokens, [0, '가', 0]))])).cut, 1);
  assert.equal(walk.judgeQuote({ ...quote, text: '간' }, pdfReading(jamo, [drawn(1, jamoTokens, marked(jamoTokens, [0, '가', 0], [1, 'ᆫ', 0]))])).cut, 0);
});

test('S3, B5 and B6: a page the quote requires is drawn, shows ink where it has text and under its marks, and is seen as drawn', () => {
  const document = documentOf(items(at('Cold forceps biopsies were taken.', 11, 56, 740, 170)), items());
  const quote = { code: '43239', line: 'L1', text: 'Cold forceps biopsies were taken.', page: 1 };
  const tokens = layerOf(document);
  const marks = marked(tokens, [0, 'Cold forceps biopsies were taken.', 0]);
  const withCanvas = (canvas, seen = SEEN) => walk.judgeQuote(quote, pdfReading(document, [drawn(1, tokens, marks, canvas), drawn(2, [])], { seen: new Map([[1, seen]]) }));
  assert.equal(withCanvas(DRAWN).outcome, 'once');
  for (const [canvas, said] of [[{ ...DRAWN, opaque: 0, ink: 0, markContent: 0 }, /its canvas is not drawn/], [{ ...DRAWN, visible: false }, /its canvas is not shown/],
    [{ present: false }, /it has no canvas/], [{ ...DRAWN, markContent: 4 }, /nothing is drawn under its marks/], [{ ...DRAWN, error: 'SecurityError' }, /could not be read/],
    [{ ...DRAWN, ink: 0, markContent: 0 }, /its canvas shows no ink, though the page has text/]]) {
    const judged = withCanvas(canvas);
    assert.deepEqual([judged.outcome, judged.blank], ['unresolved', 1], said.source);
    assert.match(judged.problems.join(), said);
  }
  assert.equal(walk.canvasProblem({ ...DRAWN, markContent: 5 }, true, true), '', `${walk.CANVAS_MARK_CONTENT_MIN} of the pixels under the marks`);
  assert.equal(walk.canvasProblem({ ...DRAWN, ink: 20 }, false, true), '', `${walk.INK_SHARE_MIN} of the canvas`);
  assert.match(walk.canvasProblem({ ...DRAWN, ink: 19 }, false, true), /no ink/);
  // seen (B5): what the member sees against the canvas, block by block outside the marks - its paper where the canvas
  // has no ink, and the canvas's ink where it has some
  for (const [seen, said] of [[{ ...SEEN, paperDifference: 2.1 * 300 }, /what the member sees of it is not its drawing/],
    [{ ...SEEN, inkScreen: 0.59 * 8000 }, /what the member sees of it is not its drawing/], [{ ...SEEN, blocks: 0 }, /none of it was in view/],
    [{ error: 'the page moved while it was looked at' }, /it could not be seen \(the page moved/], [null, /it was not looked at/]]) {
    const judged = withCanvas(DRAWN, seen);
    assert.deepEqual([judged.outcome, judged.unseen], ['unresolved', 1], said.source);
    assert.match(judged.problems.join(), said);
  }
  assert.equal(walk.seenProblem({ ...SEEN, paperDifference: walk.SEEN_PAPER_MAX * 300 }), '', `${walk.SEEN_PAPER_MAX} levels on the paper`);
  assert.equal(walk.seenProblem({ ...SEEN, inkScreen: walk.SEEN_INK_SHARE * 8000 }), '', `${walk.SEEN_INK_SHARE} of the ink`);
  // fewer than SEEN_INK_BLOCKS blocks of ink: the share is not asked
  assert.deepEqual(walk.seenMeasures({ ...SEEN, inkBlocks: walk.SEEN_INK_BLOCKS - 1, inkScreen: 0 }), { paper: 0, ink: null });
  assert.equal(walk.seenProblem({ ...SEEN, inkBlocks: walk.SEEN_INK_BLOCKS - 1, inkScreen: 0 }), '');
  // a quote not found: its page shown, drawn and seen; a page with no text needs no ink (a blank page), and no marks
  const n2 = 'Page 2 has no words that can be searched, so nothing is marked. Page 2 is shown.';
  const blankPaper = { ...DRAWN, ink: 0, low: 255, markPixels: 0, markContent: 0 };
  const shown = (canvas, seen = SEEN) => walk.judgeQuote({ ...quote, page: 2 }, pdfReading(document, [drawn(1, tokens), drawn(2, [], [], canvas)],
    { status: 'not_found', pages: [], count: 0, note: n2, seen: new Map([[2, seen]]) }));
  assert.equal(shown(blankPaper).outcome, 'not_found');
  assert.match(shown({ ...blankPaper, opaque: 0 }).problems.join(), /page 2 is shown, but its canvas is not drawn/);
  const gray = { blocks: 400, tiles: 1, paperBlocks: 400, paperDifference: 400 * 16.5, inkBlocks: 0, inkCanvas: 0, inkScreen: 0 };
  assert.match(shown(blankPaper, gray).problems.join(), /page 2 is shown, but what the member sees of it is not its drawing/);
  // the page of a quote not found that has text must show ink: the white canvas (R3CS-2)
  const n1 = 'These exact words are not in the searchable words of page 1, so nothing is marked. Page 1 is shown.';
  const white = walk.judgeQuote({ ...quote, text: 'absent words' }, pdfReading(document, [drawn(1, tokens, [], { ...DRAWN, ink: 0, markPixels: 0, markContent: 0 }), drawn(2, [])],
    { status: 'not_found', pages: [], count: 0, note: n1 }));
  assert.match(white.problems.join(), /page 1 is shown, but its canvas shows no ink, though the page has text/);
  // the required pages: every page with an occurrence or a mark, and the page shown for a quote not found
  assert.deepEqual(walk.requiredPages({ page: 2 }, {}, { status: 'not_found', pageCount: 3, pages: [] }, []), [2]);
  assert.deepEqual(walk.requiredPages({ page: 1 }, {}, { status: 'marked', pageCount: 3, pages: [1, 2] }, [3]), [1, 2, 3]);
  assert.deepEqual(walk.requiredPages({ page: 4 }, {}, { status: 'missing_page', pageCount: 3, pages: [] }, []), []);
});

test('the browser\'s own viewer: unavailable, the note as N3 and N4 write it with its five reasons, and a frame that opens the quote\'s page', () => {
  const quote = { code: '43239', line: 'L1', text: 'Cold forceps biopsies were taken.', page: 2 };
  const frame = (fields, frameFields = {}) => walk.judgeQuote(quote, { mode: 'frame', fallback: 'library', status: '', pages: [], count: 0,
    note: 'The marking tool did not work here, so nothing is marked. The quote is on page 2.', frame: { page: 2, previousPage: 1, replaced: true, ...frameFields }, ...fields });
  const plain = frame({});
  assert.deepEqual([plain.outcome, plain.problems.length], ['unavailable', 1]);
  assert.match(plain.problems[0], /browser's own viewer \(the marking tool did not work in the page\)/);
  for (const [reason, sentence] of Object.entries(walk.FRAME_REASONS)) {
    assert.equal(frame({ fallback: reason, note: `${sentence} The quote is on page 2.` }).problems.length, 1, reason);
  }
  assert.deepEqual(Object.keys(walk.FRAME_REASONS).sort(), ['browser', 'document', 'download', 'library', 'slow']);
  assert.deepEqual(Object.keys(walk.FALLBACK_WHY).sort(), Object.keys(walk.FRAME_REASONS).sort());
  // round 5 (A5): the viewer downloads the document itself; a download that fails has its own reason, character for character
  assert.equal(walk.FRAME_REASONS.download, 'The document could not be downloaded for marking, so nothing is marked.');
  assert.match(frame({ fallback: 'download', note: 'The document could not be downloaded for marking, so nothing is marked. The quote is on page 2.' }).problems[0],
    /\(the document could not be downloaded in the page\)/);
  assert.match(frame({ fallback: 'download', note: 'This document cannot be drawn here, so nothing is marked. The quote is on page 2.' }).problems.join(),
    /does not say why marking is unavailable, as written/);
  assert.match(frame({ note: 'The marking tool did not work here, so nothing is marked. Page 2 is shown.' }).problems.join(), /does not say why marking is unavailable, as written/);
  assert.equal(walk.judgeQuote({ ...quote, page: null }, { mode: 'frame', fallback: 'slow', note: 'The document took too long to load here, so nothing is marked.', frame: {} }).problems.length, 1);
  assert.match(frame({}, { replaced: false }).problems.join(), /keeps the element that showed page 1/);
  assert.match(frame({}, { previousPage: 2, replaced: true }).problems.join(), /opened again for page 2/);
  assert.equal(frame({}, { previousPage: 2, replaced: false }).problems.length, 1);
  assert.match(frame({}, { page: 1 }).problems.join(), /does not open page 2/);
  assert.match(frame({ fallback: 'toString' }).problems.join(), /\(no reason given\)/);
});

test('a text document keeps its own rule (findPassages), judged by the walk\'s own copy of it', () => {
  const source = 'Colonoscopy note (fictional)\nA 12 mm pedunculated polyp in the descending colon was removed.\nA 3 mm polyp in the rectum.';
  const quote = { code: '45385', line: 'L1', text: 'A 12 mm pedunculated polyp in the\ndescending colon', page: null };
  const start = source.indexOf('A 12 mm');
  const end = source.indexOf(' was removed');
  const text = (marks, fields = {}) => walk.judgeQuote(quote, { mode: 'text', status: 'marked', count: 1, note: 'Marked in the document.', pages: [],
    text: { source, marks }, ...fields });
  assert.equal(text([[start, end]]).outcome, 'once');
  assert.equal(text([[start, end - 1]]).mismatched, 1);
  assert.equal(text([], { status: 'not_found', count: 0, note: 'The exact words could not be found in the document, so nothing is marked.' }).missed, 1);
  assert.equal(walk.judgeQuote({ ...quote, text: 'not in it' }, { mode: 'text', status: 'not_found', count: 0, pages: [],
    note: 'The exact words could not be found in the document, so nothing is marked.', text: { source, marks: [] } }).outcome, 'not_found');
  assert.deepEqual(walk.findPassagesText('COLD FORCEPS', 'cold  forceps'), [[0, 12]]);
  // a frame the viewer found not to hold the document (the edge's own page while the app restarts): nothing searched,
  // a failure for the walk's documents, and the note must give the reason as written
  const absent = fields => walk.judgeQuote(quote, { mode: 'text', status: 'unavailable', fallback: 'download', count: 0, pages: [],
    note: walk.FRAME_REASONS.download, text: { source: 'CPT Studio is temporarily unavailable.\n', marks: [] }, ...fields });
  assert.equal(absent().outcome, 'unavailable');
  assert.deepEqual(absent().problems, ['quote L1: the text is not in the viewer\'s frame (the document could not be downloaded in the page), so nothing could be marked']);
  assert.match(absent({ note: 'The exact words could not be found in the document, so nothing is marked.' }).problems.join(), /does not say why marking is unavailable/);
  assert.match(absent({ fallback: 'toString' }).problems.join(), /\(no reason given\).*does not say why/);
  const checked = walk.quoteMarkChecks([{ quote, reading: { mode: 'text', status: 'unavailable', fallback: 'download', count: 0, pages: [], note: walk.FRAME_REASONS.download, text: { source: '', marks: [] } } }]);
  assert.deepEqual([checked.status, checked.data.unavailable], ['fail', 1]);
  // the walk's documents quote their own words: a text viewer that marks none of them fails, even when its frame (the
  // edge's page, say) agrees that nothing is there - the walk does not take the frame's word for the document
  const notThere = 'The exact words could not be found in the document, so nothing is marked.';
  const edge = { mode: 'text', status: 'not_found', count: 0, pages: [], note: notThere, text: { source: 'CPT Studio is temporarily unavailable.\n', marks: [] } };
  assert.equal(walk.judgeQuote(quote, edge).outcome, 'not_found');
  const none = walk.quoteMarkChecks([{ quote, reading: edge }, { quote, reading: edge }]);
  assert.deepEqual([none.status, none.data.not_found], ['fail', 2]);
  assert.match(none.reason, /2 quote\(s\) chosen in the text viewer and not one marked/);
  const some = walk.quoteMarkChecks([{ quote, reading: { mode: 'text', status: 'marked', count: 1, note: 'Marked in the document.', pages: [], text: { source, marks: [[start, end]] } } },
    { quote: { ...quote, text: 'not in it' }, reading: { mode: 'text', status: 'not_found', count: 0, pages: [], note: notThere, text: { source, marks: [] } } }]);
  assert.equal(some.status, 'pass', some.reason);
});

test('every quote chosen is counted, the last one marked judged again after each redraw, and the check fails on anything refused', () => {
  const document = documentOf(items(at('Cold forceps biopsies were taken.', 11, 56, 740, 170, { hasEOL: true }), at('Bowel preparation was rated adequate.', 11, 56, 724, 180)));
  const tokens = layerOf(document);
  const quote = { code: '43239', line: 'L1', text: 'Cold forceps biopsies were taken.', page: 1 };
  const good = { quote, reading: pdfReading(document, [drawn(1, tokens, marked(tokens, [0, quote.text, 0]))]) };
  const n1 = 'These exact words are not in the searchable words of page 1, so nothing is marked. Page 1 is shown.';
  const absent = { quote: { ...quote, text: 'absent words' }, reading: pdfReading(document, [drawn(1, tokens)], { status: 'not_found', pages: [], count: 0, note: n1 }) };
  const made = walk.quoteMarkChecks([good, good, absent]);
  assert.equal(made.status, 'pass', made.reason);
  assert.deepEqual(made.data, { quotes: 3, marked_once: 2, marked_multi: 0, placed: 0, not_found: 1, no_text: 0, unavailable: 0, unresolved: 0, off_page: 0,
    mismatched: 0, missed: 0, cut: 0, blank: 0, flags: 0, pages: 0, layers: 0, misaligned: 0, unseen: 0, redraws: 0, redraw_failed: 0 });
  assert.equal(made.reason, '3 quote(s) chosen: 2 marked once, 0 marked more than once, 0 marked where the second reading found them, 1 not found (the walk\'s own search agrees; 0 on a page with no '
    + 'searchable text), 0 mark(s) off the quote\'s page, 0 marked other than the walk\'s own, 0 found by the walk and not marked, 0 beginning or '
    + 'ending inside a character, 0 required page(s) not drawn, 0 not seen as drawn, 0 marked span(s) out of place, 0 overprint flag(s) other than '
    + 'the walk\'s copies, 0 text layer(s) not the document\'s, the page count the document\'s, 0 of 0 redraw(s) judged as before');
  const lying = walk.quoteMarkChecks([good, { quote, reading: pdfReading(document, [drawn(1, tokens)], { status: 'not_found', pages: [], count: 0, note: n1 }) }]);
  assert.deepEqual([lying.status, lying.data.missed, lying.data.unresolved], ['fail', 1, 1]);
  assert.equal(walk.quoteMarkChecks([{ quote, reading: { mode: 'frame', fallback: 'browser', note: '', frame: {} } }]).status, 'fail', 'no marking at all is a failure');
  assert.equal(walk.quoteMarkChecks([]).status, 'fail');
  assert.ok(!lying.reason.includes(quote.text), 'the reason names quotes by their line and page, never by their words');
  // a viewer that marks not one quote fails, though a quote not found alone is allowed
  const none = walk.quoteMarkChecks([absent, absent]);
  assert.equal(none.status, 'fail');
  assert.match(none.reason, /; 2 quote\(s\) chosen in the PDF viewer and not one marked$/);
  // the redraws (B7): judged again as before after Zoom in and Fit width; a page not drawn again, or its marks lost, fails
  const redrawn = (step, reading, more = {}) => ({ step, quote, key: 'L1#0', page: 1, redrawn: true, reading, ...more });
  const withRedraws = steps => walk.quoteMarkChecks(Object.assign([good], { redraws: steps }));
  const kept = withRedraws([redrawn('Zoom in', good.reading), redrawn('Fit width', good.reading)]);
  assert.equal(kept.status, 'pass', kept.reason);
  assert.deepEqual([kept.data.redraws, kept.data.redraw_failed], [2, 0]);
  const lost = withRedraws([redrawn('Zoom in', pdfReading(document, [drawn(1, tokens)])), redrawn('Fit width', good.reading)]);
  assert.deepEqual([lost.status, lost.data.redraw_failed], ['fail', 1]);
  assert.match(lost.reason, /after Zoom in, quote L1 \(page 1\): 1 occurrence\(s\) the walk found are not marked/);
  assert.match(withRedraws([redrawn('Zoom in', good.reading, { redrawn: false })]).reason, /after Zoom in: page 1 was not drawn again at the new scale/);
  assert.match(withRedraws([{ step: 'Zoom in', page: 1, error: 'the viewer\'s Zoom in could not be pressed' }]).reason, /after Zoom in: the viewer's Zoom in could not be pressed/);
  // the served quotes, and what a mark's text is compared with
  assert.deepEqual(walk.servedQuotes(encounter()).map(item => [item.code, item.page]), [['43239', 1]]);
  assert.equal(walk.foldMarked(' The ﬁnding\nwas  made. '), 'Thefindingwasmade.');
  // pages read: every page of a short document (by the walk's own count); a long one on its searched, found, claimed and drawn pages
  assert.deepEqual(walk.pagesToRead({ page: 2 }, { pageCount: 3, pages: [], drawn: [] }), [1, 2, 3]);
  assert.deepEqual(walk.pagesToRead({ page: 2 }, { pageCount: 2, document: { pageCount: 3 }, pages: [], drawn: [] }), [1, 2, 3]);
  assert.deepEqual(walk.pagesToRead({ page: 20 }, { pageCount: 40, pages: [20, 21], drawn: [19, 20, 21] }, { pages: [30] }), [19, 20, 21, 30]);
  assert.deepEqual(walk.pagesToRead({ page: null }, { pageCount: 40, pages: [], drawn: [] }).length, 40);
});

test('a screenshot is read by the walk\'s own PNG reader, every filter, and reduced to blocks', () => {
  // an 6 x 3 RGB image, one row per filter kind and an RGBA one, built here: the reader gives back the pixels
  const zlib = require('node:zlib');
  const chunk = (type, data) => {
    const length = Buffer.alloc(4);
    length.writeUInt32BE(data.length);
    return Buffer.concat([length, Buffer.from(type, 'latin1'), data, Buffer.alloc(4)]);
  };
  const make = (width, rows, channels, filters) => {
    const header = Buffer.alloc(13);
    header.writeUInt32BE(width, 0);
    header.writeUInt32BE(rows.length, 4);
    header[8] = 8;
    header[9] = { 3: 2, 4: 6 }[channels];
    const stride = width * channels;
    const raw = [];
    rows.forEach((row, y) => {
      const filter = filters[y];
      raw.push(filter);
      for (let x = 0; x < stride; x += 1) {
        const a = x >= channels ? row[x - channels] : 0;
        const b = y > 0 ? rows[y - 1][x] : 0;
        const c = x >= channels && y > 0 ? rows[y - 1][x - channels] : 0;
        const p = a + b - c;
        const paeth = Math.abs(p - a) <= Math.abs(p - b) && Math.abs(p - a) <= Math.abs(p - c) ? a : Math.abs(p - b) <= Math.abs(p - c) ? b : c;
        const predicted = [0, a, b, (a + b) >> 1, paeth][filter];
        raw.push((row[x] - predicted) & 0xff);
      }
    });
    return Buffer.concat([Buffer.from('89504e470d0a1a0a', 'hex'), chunk('IHDR', header), chunk('IDAT', zlib.deflateSync(Buffer.from(raw))), chunk('IEND', Buffer.alloc(0))]);
  };
  const rows = Array.from({ length: 5 }, (_, y) => Array.from({ length: 18 }, (_, x) => (x * 37 + y * 91) % 256));
  const image = walk.decodePng(make(6, rows, 3, [0, 1, 2, 3, 4]));
  assert.deepEqual([image.width, image.height, image.channels], [6, 5, 3]);
  assert.deepEqual([...image.data], rows.flat());
  const rgba = walk.decodePng(make(2, [[10, 20, 30, 255, 40, 50, 60, 255]], 4, [4]));
  assert.deepEqual([rgba.channels, ...rgba.data], [4, 10, 20, 30, 255, 40, 50, 60, 255]);
  assert.throws(() => walk.decodePng(Buffer.from('not a png')), /not a PNG/);
  const blocks = walk.pngBlocks({ width: 4, height: 2, channels: 3, data: Buffer.from([0, 0, 0, 0, 0, 0, 255, 255, 255, 255, 255, 255,
    0, 0, 0, 0, 0, 0, 255, 255, 255, 255, 255, 255]) }, 2);
  assert.deepEqual([blocks.cols, blocks.rows, blocks.means.map(Math.round)], [2, 1, [0, 255]]);
});

test('the encounter JSON is held to customer-contract.json: every key it lists, of its type, and no other, at every depth', () => {
  // FG-E: the walk reads the contract file itself (as ops/scan_customer.py and the Django suite do), not a key list of its own
  assert.equal(walk.contract().schema, CONTRACT.schema);
  const doc = { serviceDate: '2026-10-14', insurance: 'medicare' };
  assert.deepEqual(walk.shapeProblems(encounter(), CONTRACT.encounter), []);
  assert.deepEqual(failed(walk.jsonChecks(encounter(), doc)), []);
  const decided = encounter();
  decided.codes[0] = { ...decided.codes[0], decision: decision({ action: 'approve', by: 'Review agent', at: '2026-11-20T10:06:00Z', note: '' }),
    allowed_actions: ['revoke'] };
  assert.deepEqual(walk.shapeProblems(decided, CONTRACT.encounter), []);
  const mutations = [
    [enc => { enc.internal_round_id = 'x'; }, '$.internal_round_id: not in the customer contract'],
    [enc => { enc.document.storage_hint = 'x'; }, '$.document.storage_hint: not in the customer contract'],
    [enc => { enc.progress.phase_detail = 'x'; }, '$.progress.phase_detail: not in the customer contract'],
    [enc => { enc.codes[0].decision = decision({ action: 'approve', by: 'R', at: '2026-11-20T10:06:00Z', note: '', acknowledgement: 'x' });
      enc.codes[0].allowed_actions = ['revoke']; }, '$.codes[0].decision.acknowledgement: not in the customer contract'],
    [enc => { delete enc.document.view_media_type; }, '$.document.view_media_type: missing (the contract lists it)'],
    [enc => { enc.document.kind = 'txt'; }, '$.document.kind: "txt" is not one of upload|paste'],
    [enc => { enc.progress.server_time = null; }, '$.progress.server_time: null where the contract has iso'],
    [enc => { enc.codes[0].quotes[0].page = 'one'; }, '$.codes[0].quotes[0].page: string where the contract has integer?'],
    [enc => { enc.codes[0].second_check = 'agrees'; }, '$.codes[0].second_check: string where the contract has an object'],
    [enc => { enc.readiness.draft = 'yes'; }, '$.readiness.draft: string where the contract has boolean'],
    [enc => { enc.codes[1].units = 1.5; }, '$.codes[1].units: number where the contract has integer?'],
  ];
  for (const [mutate, said] of mutations) {
    const enc = encounter();
    mutate(enc);
    assert.deepEqual(walk.shapeProblems(enc, CONTRACT.encounter), [said], said);
    assert.ok(failed(walk.jsonChecks(enc, doc)).includes('json.contract'), said);
  }
  // the session and the list are held to theirs; a read is matched to its contract by its route
  // release 2 (R2-19, R2-24): a page of a list carries its next cursor and the list's total, each row its opens_pdf
  // and the practice it was read in (I1-2)
  const workspace = 'fa000000-0000-4000-8000-000000000002';
  assert.deepEqual(walk.shapeProblems({ encounters: [], next: null, total: 0, workspace }, CONTRACT.list), []);
  assert.deepEqual(walk.shapeProblems({ encounters: [], next: '20261126T101500.123456Z~0b7f3a52-9c1e-4d2a-8f61-2a9e5d0c4b17', total: null, workspace }, CONTRACT.list), []);
  assert.deepEqual(walk.shapeProblems({ encounters: [] }, CONTRACT.list), ['$.next: missing (the contract lists it)', '$.total: missing (the contract lists it)',
    '$.workspace: missing (the contract lists it)']);
  assert.deepEqual(walk.shapeProblems({ encounters: [{ id: 'x' }], next: null, total: 1, workspace }, CONTRACT.list).length, 8);
  assert.deepEqual(['GET /api/session', 'GET /api/encounters (page)', 'GET /api/encounters/e5c1d3a2-1111-4222-8333-944455556666',
    'GET /api/encounters/e5c1d3a2-1111-4222-8333-944455556666/original', 'POST /api/encounters (page)'].map(walk.contractFor),
  ['session', 'list', 'encounter', null, null]);
  // release 2 (R2-20, R2-24): a page of a search is held to the list's contract; nothing else that resembles it is
  assert.deepEqual(['POST /api/encounters/search (page)', 'POST /api/encounters/search', 'GET /api/encounters/search',
    'POST /api/encounters/searches (page)', 'POST /api/encounters/search/x (page)'].map(walk.contractFor),
  ['list', 'list', null, null, null]);
});

test('an /api/ answer\'s ETag is absent or a quoted UUID, W/ allowed - never a hash; a static one is not read', () => {
  // release 2 (R2-15, R2-24): the in-page view's validator; ops/scan_customer.py etag_hits reads it the same way
  const tag = '"0b7f3a52-9c1e-4d2a-8f61-2a9e5d0c4b17"';
  const where = 'GET /api/encounters/e5c1d3a2-1111-4222-8333-944455556666/original (page)';
  for (const value of [tag, `W/${tag}`, ` ${tag} `]) assert.deepEqual(walk.etagHits({ ETag: value }, where), [], value);
  assert.deepEqual(walk.etagHits({}, where), []);
  assert.deepEqual(walk.etagHits({ 'content-type': 'application/pdf' }, where), []);
  const hash = `"${'ab'.repeat(32)}"`;
  for (const value of [hash, `"${'ab'.repeat(8)}"`, tag.slice(1, -1), `"${'0b7f3a52-9c1e-4d2a-8f61-2a9e5d0c4b17'.toUpperCase()}"`,
    `${tag}, ${tag}`, 'W/"x"', '*']) {
    const hits = walk.etagHits({ etag: value }, where);
    assert.deepEqual(hits.map(hit => [hit.id, hit.severity, hit.surface]), [['etag_shape', 'hard', 'header']], value);
  }
  assert.deepEqual(walk.etagHits({ etag: hash }, 'GET /static/studio/app.0123456789ab.js'), []);  // WhiteNoise's own
  assert.deepEqual(walk.etagHits({ etag: hash }, 'POST /api/encounters/search (page)').length, 1);
  assert.equal(walk.checkScan('scan.json', walk.etagHits({ ETag: hash }, where), 'the customer API bodies and headers')[0].status, 'fail');
});

test('units: a number is shown as that number and units not given as "not given"', () => {
  // FG-D: the contract serves units as a whole number (0 included, as written) or null; the page draws null as "not given"
  const doc = encounter();
  doc.codes[0].units = null;
  doc.codes[1].units = 2;
  const dom = domOf(doc);
  assert.equal(dom.codes[0].units, 'Units not given');
  assert.deepEqual(failed(walk.domChecks(doc, dom, BASE)), []);
  for (const [index, shown] of [[0, ''], [0, 'null'], [1, '12 units'], [1, '22 units'], [1, '1 unit']]) {
    const wrong = domOf(doc);
    wrong.codes[index].units = shown;
    assert.deepEqual(failed(walk.domChecks(doc, wrong, BASE)), ['dom.codes.cells'], `${index}: ${shown}`);
  }
  assert.equal(walk.unitsProblem('2 units', 2), '');
  assert.equal(walk.unitsProblem('Units not given', null), '');
  // 0 is a number the coding review wrote (on a code it does not support): shown as "0 units", never as not given
  assert.equal(walk.unitsProblem('0 units', 0), '');
  for (const shown of ['Units not given', '', '10 units']) assert.match(walk.unitsProblem(shown, 0), /\.code-units .* for 0$/, shown);
  const zero = encounter();
  zero.codes[1].units = 0;
  assert.equal(domOf(zero).codes[1].units, '0 units');
  assert.deepEqual(failed(walk.domChecks(zero, domOf(zero), BASE)), []);
  for (const units of [-1, 1.5, '2']) assert.match(walk.unitsProblem('', units), /neither a whole number nor null/, String(units));
  // the code number is a whole word too: 45385 is not shown by 453851
  const number = encounter();
  const numberDom = domOf(number);
  numberDom.codes[0].number = `${number.codes[0].code}1`;
  assert.deepEqual(failed(walk.domChecks(number, numberDom, BASE)), ['dom.codes.cells']);
});

test('modifiers: each served modifier is shown, and no other', () => {
  assert.equal(walk.modifiersProblem('No modifier', []), '');
  assert.equal(walk.modifiersProblem('Modifiers 25, 59', ['25', '59']), '');
  assert.notEqual(walk.modifiersProblem('Modifier XS', []), '');  // a row showing another row's modifier
  assert.notEqual(walk.modifiersProblem('Modifier 59', ['25']), '');
  assert.notEqual(walk.modifiersProblem('Modifiers 25, 59', ['25']), '');
  assert.notEqual(walk.modifiersProblem(null, []), '');
});

test('LINE IDENTITY: rows are drawn by line, two lines of one code being two rows', () => {
  const twice = encounter({ codes: [row('20610', 'ready', { line: 'L1', modifiers: ['RT'] }),
    row('20610', 'needs_review', { line: 'L2', modifiers: ['LT'] })], questions: [] });
  assert.deepEqual(failed(walk.domChecks(twice, domOf(twice), BASE)), []);
  const swapped = domOf(twice);
  [swapped.codes[0].line, swapped.codes[1].line] = ['L2', 'L1'];
  assert.deepEqual(failed(walk.domChecks(twice, swapped, BASE)), ['dom.codes.rows']);
  const crossed = domOf(twice);  // the L2 row drawn with the L1 row's modifier
  crossed.codes[1].modifiers = 'Modifier RT';
  assert.deepEqual(failed(walk.domChecks(twice, crossed, BASE)), ['dom.codes.cells']);
  const unlined = domOf(twice);
  unlined.codes.forEach(item => { item.line = null; });
  assert.deepEqual(failed(walk.domChecks(twice, unlined, BASE)), ['dom.codes.rows']);
  assert.equal(walk.servedRow(twice.codes, { line: 'L2', code: '20610' }), twice.codes[1]);
  assert.equal(walk.servedRow(encounter({ codes: [row('45385', 'ready')] }).codes, { code: '45385' }).code, '45385');
});

test('LINE IDENTITY: an approval posts the round shown, the line, its code and the acknowledgement exactly', () => {
  const enc = encounter({ codes: [row('20610', 'ready', { line: 'L1' }), row('20610', 'ready', { line: 'L2', modifiers: ['LT'] })] });
  const code = enc.codes[1];
  const body = { round: 1, line: 'L2', code: '20610', action: 'approve', acknowledgement: ACK, note: 'x' };
  assert.deepEqual(walk.decisionRequestProblems(body, enc, code, ACK), []);
  const wrong = [
    [{ ...body, line: 'L1' }, /line "L1", not "L2"/],
    [{ ...body, line: undefined }, /line undefined, not "L2"/],
    [{ ...body, round: 2 }, /round 2, not the round shown \(1\)/],
    [{ ...body, round: undefined }, /round undefined/],
    [{ ...body, code: '20611' }, /code "20611"/],
    [{ ...body, acknowledgement: `${ACK} ` }, /acknowledgement/],
    [{ ...body, action: 'reject' }, /action "reject"/],
  ];
  for (const [posted, said] of wrong) assert.match(walk.decisionRequestProblems(posted, enc, code, ACK).join('; '), said);
  assert.deepEqual(walk.decisionRequestProblems(null, enc, code, ACK), ['the page posted no JSON object']);
  // a round whose rows carry no line cannot be approved by line
  const unlined = encounter({ codes: [row('45385', 'ready')] });
  assert.match(walk.decisionRequestProblems({ ...body, code: '45385' }, unlined, unlined.codes[0], ACK).join(), /names no line/);
});

test('LINE IDENTITY: one approval decides one line, on the round it was made on', () => {
  const before = encounter({ codes: [row('20610', 'ready', { line: 'L1' }), row('20610', 'ready', { line: 'L2', modifiers: ['LT'] })] });
  const approved = { action: 'approve', by: 'Review agent', at: '2026-11-20T10:06:00Z', note: '' };
  const after = structuredClone(before);
  after.codes[1] = { ...after.codes[1], decision: approved, allowed_actions: ['revoke'] };
  after.readiness = { ...after.readiness, approved: true };
  assert.deepEqual(walk.approvalProblems(before, after, before.codes[1]), []);
  const both = structuredClone(after);  // one approval written on every row of the code
  both.codes[0] = { ...both.codes[0], decision: approved, allowed_actions: ['revoke'] };
  assert.match(walk.approvalProblems(before, both, before.codes[1]).join(), /20610 \(L1\): decision null became "approve"/);
  const moved = structuredClone(after);
  moved.round = { ...moved.round, number: 2 };
  assert.match(walk.approvalProblems(before, moved, before.codes[1]).join(), /round 2 after round 1/);
  assert.match(walk.approvalProblems(before, before, before.codes[1]).join(), /20610 \(L2\): decision null/);
});

test('DECISION IDS: an Undo posts the round shown, the line, its code and the id of the decision it undoes', () => {
  const approved = decision({ action: 'approve', by: 'Review agent', at: '2026-11-20T10:06:00Z', note: '' },
    'f6200000-0000-4000-8000-0000000000a2');
  const enc = encounter({ codes: [row('20610', 'ready', { line: 'L1' }),
    row('20610', 'ready', { line: 'L2', modifiers: ['LT'], decision: { ...approved, id: 'f6200000-0000-4000-8000-0000000000a2' }, allowed_actions: ['revoke'] })] });
  const code = enc.codes[1];
  const body = { round: 1, line: 'L2', code: '20610', action: 'revoke', acknowledgement: '', note: '', decision: 'f6200000-0000-4000-8000-0000000000a2' };
  assert.deepEqual(walk.undoRequestProblems(body, enc, code), []);
  const wrong = [
    [{ ...body, decision: undefined }, /decision undefined, not the one shown \("f6200000-0000-4000-8000-0000000000a2"\)/],
    [{ ...body, decision: 'f6200000-0000-4000-8000-0000000000a9' }, /decision "f6200000-0000-4000-8000-0000000000a9", not the one shown/],
    [{ ...body, line: 'L1' }, /line "L1", not "L2"/],
    [{ ...body, round: 2 }, /round 2, not the round shown \(1\)/],
    [{ ...body, code: '20611' }, /code "20611"/],
    [{ ...body, action: 'reject' }, /action "reject", not "revoke"/],
  ];
  for (const [posted, said] of wrong) assert.match(walk.undoRequestProblems(posted, enc, code).join('; '), said);
  assert.deepEqual(walk.undoRequestProblems(null, enc, code), ['the page posted no JSON object']);
  // a served decision with no id cannot be named, so no Undo of it can be right
  const unnamed = structuredClone(enc);
  delete unnamed.codes[1].decision.id;
  assert.match(walk.undoRequestProblems(body, unnamed, unnamed.codes[1]).join(), /names no id/);
});

test('the History names a decided line with its code ("L2 45380"), as a whole phrase', () => {
  const enc = encounter({ activity: [{ at: '2026-11-20T10:06:00Z', text: 'Review agent approved L2 20610.' },
    { at: '2026-11-20T10:07:00Z', text: 'Review agent approved L12 20610.' }] });
  assert.deepEqual(walk.activityNaming(enc, { line: 'L2', code: '20610' }), ['Review agent approved L2 20610.']);
  assert.deepEqual(walk.activityNaming(enc, { line: 'L1', code: '20610' }), [], 'L12 is not L1');
  assert.deepEqual(walk.activityNaming(encounter({ activity: [{ at: '2026-11-20T10:06:00Z', text: 'Review agent approved 20610.' }] }),
    { line: 'L2', code: '20610' }), [], 'the code alone does not name the line');
  assert.deepEqual(walk.activityNaming({}, { line: 'L2', code: '20610' }), []);
});

test('DECISION IDS: one Undo clears one line\'s decision, on the round it was made on', () => {
  const approved = decision({ action: 'approve', by: 'Review agent', at: '2026-11-20T10:06:00Z', note: '' });
  const before = encounter({ codes: [row('20610', 'ready', { line: 'L1', decision: approved, allowed_actions: ['revoke'] }),
    row('20610', 'ready', { line: 'L2', modifiers: ['LT'], decision: approved, allowed_actions: ['revoke'] })] });
  const after = structuredClone(before);
  after.codes[1] = { ...after.codes[1], decision: null, allowed_actions: ['approve', 'reject'] };
  assert.deepEqual(walk.undoProblems(before, after, before.codes[1]), []);
  const both = structuredClone(after);  // one Undo clearing every row of the code
  both.codes[0] = { ...both.codes[0], decision: null, allowed_actions: ['approve', 'reject'] };
  assert.match(walk.undoProblems(before, both, before.codes[1]).join(), /20610 \(L1\): decision "approve" became null/);
  assert.match(walk.undoProblems(before, before, before.codes[1]).join(), /20610 \(L2\): decision "approve" still stands/);
  const closed = structuredClone(after);
  closed.codes[1].allowed_actions = [];
  assert.match(walk.undoProblems(before, closed, before.codes[1]).join(), /20610 \(L2\): actions \[\], not \[approve,reject\]/);
  const moved = structuredClone(after);
  moved.round = { ...moved.round, number: 2 };
  assert.match(walk.undoProblems(before, moved, before.codes[1]).join(), /round 2 after round 1/);
});

test('the review dialog is driven as the page draws it', () => {
  // FG-A: studio/templates/studio/index.html draws the acknowledgement as a checkbox inside the label that carries it
  const html = fs.readFileSync(path.join(__dirname, '..', 'studio', 'templates', 'studio', 'index.html'), 'utf8');
  const dialog = /<dialog id="reviewDialog"[\s\S]*?<\/dialog>/.exec(html)[0];
  const id = selector => selector.replace(/^#/, '');
  const label = new RegExp(`<label[^>]*\\bid="${id(walk.REVIEW_DIALOG.label)}"[^>]*>([\\s\\S]*?)</label>`).exec(dialog);
  assert.ok(label, `${walk.REVIEW_DIALOG.label} is a label of the review dialog`);
  assert.match(label[1], new RegExp(`<input[^>]*\\bid="${id(walk.REVIEW_DIALOG.box)}"[^>]*\\btype="checkbox"`));
  assert.match(dialog, new RegExp(`<textarea[^>]*\\bid="${id(walk.REVIEW_DIALOG.note)}"`));
  assert.match(html, new RegExp(`<button[^>]*\\bid="${id(walk.REVIEW_DIALOG.save)}"`));
  const app = fs.readFileSync(path.join(__dirname, '..', 'studio', 'static', 'studio', 'app.js'), 'utf8');
  assert.ok(app.includes(`$('${walk.REVIEW_DIALOG.box}').addEventListener('change'`), 'saving is offered once the box is ticked');
});

test('the review dialog is driven through the page itself, in a browser', async t => {
  // FG-A in a real browser: ops/dev_preview_server.cjs's mock serves the shipped page and fixtures; walk.approve() ticks
  // the box the page draws and saves. Skipped where Playwright is not installed (CPT_VERIFY_PLAYWRIGHT).
  if (!fs.existsSync(path.join(walk.PLAYWRIGHT, 'package.json'))) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { chromium } = require(walk.PLAYWRIGHT);
  const port = await freePort();
  const server = childProcess.spawn(process.execPath, [path.join(__dirname, 'dev_preview_server.cjs'), `--port=${port}`],
    { stdio: ['ignore', 'pipe', 'pipe'] });
  t.after(() => server.kill('SIGTERM'));
  await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('the preview server did not start')), 15000);
    server.stdout.on('data', chunk => { if (String(chunk).includes('CPT Studio dev preview')) { clearTimeout(timer); resolve(); } });
    server.once('exit', code => reject(new Error(`the preview server exited ${code}`)));
  });
  const base = `http://127.0.0.1:${port}`;
  const browser = await chromium.launch({ headless: true });
  t.after(() => browser.close());
  const page = await (await browser.newContext()).newPage();
  const session = await (await page.request.get(`${base}/api/session`, { headers: walk.CLIENT_HEADERS })).json();
  const id = 'f5000000-0000-4000-8000-000000000001';  // tests/fixtures/customer/encounter-ready.json
  const enc = await (await page.request.get(`${base}/api/encounters/${id}`, { headers: walk.CLIENT_HEADERS })).json();
  const code = enc.codes.find(item => item.status === 'ready' && !item.decision && item.allowed_actions.includes('approve'));
  assert.ok(code, 'the ready fixture offers a code to approve');
  await page.goto(`${base}/#doc/${id}`, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(count => document.querySelectorAll('ol#codesList > li.code-row').length === count,
    enc.codes.length, { timeout: 15000 });
  const made = await walk.approve(page, { base, session }, enc, code);
  assert.equal(made.kind, 'checkbox');
  assert.equal(made.status, 201);
  assert.ok(made.shown.includes(session.acknowledgement.replace(/\s+/g, ' ').trim()), made.shown);
  assert.equal(made.body.acknowledgement, session.acknowledgement);
  await t.test('LINE IDENTITY: the page posts the round shown and the line', {
    skip: typeof code.line !== 'string' && 'the page\'s fixtures serve no line yet (FIX-SPEC section 1, lane F1b)',
  }, () => {
    assert.deepEqual(walk.decisionRequestProblems(made.body, enc, code, session.acknowledgement), []);
  });
  // the draft PDF report through the export dialog, as the walk downloads it: the page's request names the round shown
  await t.test('the page\'s download names the round shown', async () => {
    await page.goto(`${base}/#doc/${id}`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(count => document.querySelectorAll('ol#codesList > li.code-row').length === count, enc.codes.length, { timeout: 15000 });
    const out = scratch();
    const download = await walk.exportPdf(page, { base, out }, enc, 'draft', out);
    assert.equal(download.status, 201);
    assert.deepEqual(walk.exportRequestProblems(download.body, enc, 'draft'), []);
    // the preview's file is a one-page mock PDF (not the server's report: no synthetic line, no status, no codes): only
    // what the page and the download did is held here
    const checks = Object.fromEntries(walk.exportChecks(download, enc, 'draft').map(item => [item.id, item.status]));
    assert.deepEqual([checks['export.draft'], checks['export.draft.request'], checks['export.draft.same_bytes']], ['pass', 'pass', 'pass']);
    // the shipped page on a document with no approved line (X1-9, page-2): the draft group has no Excel button, and the
    // approved group's is there and disabled
    assert.equal(enc.readiness.approved, false);
    assert.equal(checks['export.draft.options'], 'pass');
    assert.deepEqual(download.options.map(group => group.map(item => `${item.kind} ${item.fmt}${item.disabled ? ' disabled' : ''}`)),
      [['draft pdf'], ['approved pdf disabled', 'approved xlsx disabled']]);
  });
  // the whole dialog is read (the Excel lane's refutation round 2, page-2): an enabled Excel button drawn outside every
  // group - here outside #exportOptions, which the page's drawing never rewrites - is read as a list of its own, and fails
  await t.test('an Excel button anywhere else in the dialog is read, and a stray one fails the options check', async () => {
    await page.goto(`${base}/#doc/${id}`, { waitUntil: 'domcontentloaded' });
    await page.reload({ waitUntil: 'domcontentloaded' });  // a page of its own: the draft just made waits no more
    await page.waitForFunction(count => document.querySelectorAll('ol#codesList > li.code-row').length === count, enc.codes.length, { timeout: 15000 });
    await page.evaluate(() => {
      const stray = Object.assign(document.createElement('button'), { type: 'button', className: 'button secondary export-xlsx', textContent: 'Download Excel' });
      Object.assign(stray.dataset, { exportKind: 'approved', exportFmt: 'xlsx' });
      document.querySelector('#exportDialog').append(stray);
    });
    const out = scratch();
    const download = await walk.exportPdf(page, { base, out }, enc, 'draft', out);
    assert.equal(download.status, 201);
    assert.deepEqual(download.options.map(group => group.map(item => `${item.kind} ${item.fmt}${item.disabled ? ' disabled' : ''}`)),
      [['draft pdf'], ['approved pdf disabled', 'approved xlsx disabled'], ['approved xlsx']]);
    const checks = Object.fromEntries(walk.exportChecks(download, enc, 'draft').map(item => [item.id, item.status]));
    assert.equal(checks['export.draft.options'], 'fail');
    assert.deepEqual(walk.exportOptionsProblems(download.options, enc), ['2 Excel button(s), 1 of them the approved group\'s own, not the one']);
  });
  // the Undo of a decided line through the page (tests/fixtures/customer/encounter-reviewed.json): its request names the
  // decision the page shows, and the preview, as the server, accepts only that one
  await t.test('DECISION IDS: the page\'s Undo names the decision it undoes', async () => {
    const reviewedId = 'f6000000-0000-4000-8000-000000000001';
    const reviewed = await (await page.request.get(`${base}/api/encounters/${reviewedId}`, { headers: walk.CLIENT_HEADERS })).json();
    const decided = reviewed.codes.find(item => item.decision && item.allowed_actions.includes('revoke'));
    assert.ok(decided && typeof decided.decision.id === 'string', 'the reviewed fixture serves a decided line with its id');
    await page.goto(`${base}/#doc/${reviewedId}`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(count => document.querySelectorAll('ol#codesList > li.code-row').length === count, reviewed.codes.length, { timeout: 15000 });
    const undone = await walk.undo(page, { base, session }, reviewed, decided);
    assert.equal(undone.status, 201);
    assert.deepEqual(walk.undoRequestProblems(undone.body, reviewed, decided), []);
  });
  // the approved report's Excel file through the export dialog (D437): the page's request, the server's name, the zip,
  // the stored copy fetched again and the walk's own reader (encounter-reviewed.json: two lines approved, one rejected)
  await t.test('the page\'s Excel download is read by the walk as it reads the server\'s', async () => {
    const reviewedId = 'f6000000-0000-4000-8000-000000000001';
    const reviewed = await (await page.request.get(`${base}/api/encounters/${reviewedId}`, { headers: walk.CLIENT_HEADERS })).json();
    await page.goto(`${base}/#doc/${reviewedId}`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(count => document.querySelectorAll('ol#codesList > li.code-row').length === count, reviewed.codes.length, { timeout: 15000 });
    const out = scratch();
    const made = await walk.exportXlsx(page, { base, out }, reviewed, out);
    assert.equal(made.status, 201);
    assert.deepEqual(walk.exportRequestProblems(made.body, reviewed, 'approved', 'xlsx'), []);
    assert.match(made.filename, /^CPT-Studio-approved-r2-\d{8}T\d{6}\.xlsx$/);
    assert.equal(fs.readFileSync(path.join(out, made.path)).subarray(0, 4).toString('latin1'), 'PK\x03\x04');
    assert.deepEqual(made.problems, []);
    assert.deepEqual(Object.fromEntries(walk.xlsxChecks(made, reviewed).map(item => [item.id, item.status])), {
      'export.approved.xlsx': 'pass', 'export.approved.xlsx.request': 'pass', 'export.approved.xlsx.same_bytes': 'pass',
      'export.approved.xlsx.read': 'pass' });
  });
});

// A faint scanned page, made here: a 150 dpi gray image of paper 240 with each line's words as bars of ink 190 (light
// noise over it), and the same lines as invisible text (3 Tr, Helvetica 11 pt) on the bars' baselines, as an OCR layer.
function faintScan(texts) {
  const dpi = 150;
  const [width, height] = [Math.round(8.5 * dpi), Math.round(11 * dpi)];
  const gray = Buffer.alloc(width * height, 240);
  const px = value => Math.round((value * dpi) / 72);
  texts.forEach((text, k) => {
    const baseline = 700 - k * 18;
    const [x0, x1] = [px(56), px(56 + text.length * 6.2)];
    const [y0, y1] = [px(792 - baseline - 7.9), px(792 - baseline)];
    for (let y = y0; y < y1; y += 1) for (let x = x0; x < x1; x += 1) gray[y * width + x] = 190;
  });
  let seed = 11;
  for (let at = 0; at < gray.length; at += 1) {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    gray[at] = Math.max(0, Math.min(255, gray[at] + (seed % 7) - 3));
  }
  return pdfOf([{ stream: `q 612 0 0 792 0 0 cm /Im1 Do Q\n${lines(texts, { top: 700, step: 18, mode: 3 })}`, image: { width, height, gray } }]);
}

// The browser tests' common ground: the dev preview on a free port (freePort), Chromium, the served encounters, a page
// opened on one (with routes set up first), and the ready fixture with its quotes and, when given, its view replaced.
async function browserKit(t) {
  const { chromium } = require(walk.PLAYWRIGHT);
  const port = await freePort();
  const server = childProcess.spawn(process.execPath, [path.join(__dirname, 'dev_preview_server.cjs'), `--port=${port}`], { stdio: ['ignore', 'pipe', 'pipe'] });
  t.after(() => server.kill('SIGTERM'));
  await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('the preview server did not start')), 15000);
    server.stdout.on('data', chunk => { if (String(chunk).includes('CPT Studio dev preview')) { clearTimeout(timer); resolve(); } });
    server.once('exit', code => reject(new Error(`the preview server exited ${code}`)));
  });
  const base = `http://127.0.0.1:${port}`;
  const browser = await chromium.launch({ headless: true });
  t.after(() => browser.close());
  const served = async id => {
    const context = await browser.newContext();
    try {
      return await (await context.request.get(`${base}/api/encounters/${id}`, { headers: walk.CLIENT_HEADERS })).json();
    } finally {
      await context.close();
    }
  };
  const open = async (id, enc, setup) => {
    const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
    const page = await context.newPage();
    const violations = [];
    page.on('console', message => { if (message.type() === 'error') violations.push(message.text()); });
    await page.addInitScript(() => document.addEventListener('securitypolicyviolation', event => console.error(`policy: ${event.violatedDirective}`)));
    if (setup) await setup(page);
    await page.goto(`${base}/#doc/${id}`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(count => document.querySelectorAll('ol#codesList > li.code-row').length === count, enc.codes.length, { timeout: 15000 });
    return { page, context, violations };
  };
  const crafted = async (quotes, pdf = null, setup = null, note = null) => {
    const enc = await served(READY_ID);
    enc.codes[0].quotes = quotes;
    if (note) enc.codes[0].page_note = note;
    for (const code of enc.codes.slice(1)) code.quotes = [];
    const opened = await open(READY_ID, enc, async item => {
      await item.route(`**/api/encounters/${READY_ID}`, route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(enc) }));
      if (pdf) await item.route(url => url.pathname === `/api/encounters/${READY_ID}/original`, route => route.fulfill({ status: 200, contentType: 'application/pdf', body: pdf }));
      if (setup) await setup(item);
    });
    return { enc, ...opened };
  };
  return { base, browser, served, open, crafted };
}
const READY_ID = 'f5000000-0000-4000-8000-000000000001';  // tests/fixtures/customer/encounter-ready.json: the two-page PDF
const WORD_ID = 'f9000000-0000-4000-8000-000000000001';  // encounter-word.json: a Word file viewed as its PDF
const TEXT_ID = 'f3000000-0000-4000-8000-000000000001';  // encounter-awaiting-answer.json: a text document
const playwrightMissing = () => !fs.existsSync(path.join(walk.PLAYWRIGHT, 'package.json'));

// Synthetic report lines (invented), and the PDFs of every page shape the round-5 checks must pass.
const REPORT = ['SYNTHETIC REPORT - FICTIONAL PATIENT', 'Indication: surveillance of a fictional polyp.', 'Cold forceps biopsies were taken from the antrum.',
  'Impression: two small polyps were removed.', 'Plan: repeat the fictional colonoscopy in five years.'];
const DENSE = Array.from({ length: 26 }, (_, k) => `Line ${k + 1} of a dense fictional report: the synthetic findings were recorded here.`);
const LONG = [1, 2, 3, 4].map(n => Array.from({ length: 30 }, (_, k) => `Page ${n}, line ${k + 1}: the fictional record goes on with synthetic words.`));
const SHAPES = {
  'rotated 90': { pdf: () => pdfOf([{ stream: lines(REPORT), rotate: 90 }, { stream: lines(REPORT.slice(1)), rotate: 90 }]),
    quotes: [{ text: REPORT[2], page: 1 }, { text: REPORT[3], page: 1 }, { text: REPORT[4], page: 2 }] },
  'rotated 180': { pdf: () => pdfOf([{ stream: lines(REPORT), rotate: 180 }]), quotes: [{ text: REPORT[2], page: 1 }, { text: REPORT[4], page: 1 }] },
  'rotated 270': { pdf: () => pdfOf([{ stream: lines(REPORT), rotate: 270 }]), quotes: [{ text: REPORT[2], page: 1 }, { text: REPORT[4], page: 1 }] },
  'turned text': { pdf: () => pdfOf([[line(56, 740, REPORT[0]), line(300, 200, 'Turned line: the fictional margin note reads upward.', { matrix: [0, 1, -1, 0] }),
    line(150, 400, 'Slanted line: a fictional stamp at forty five degrees.', { matrix: [0.7071, 0.7071, -0.7071, 0.7071] }), line(56, 700, REPORT[2])].join('\n')]),
  quotes: [{ text: 'Turned line: the fictional margin note reads upward.', page: 1 }, { text: 'Slanted line: a fictional stamp at forty five degrees.', page: 1 }, { text: REPORT[2], page: 1 }] },
  'a CropBox with its own origin': { pdf: () => pdfOf([{ stream: lines(REPORT, { x: 90, top: 700 }), crop: [50, 60, 562, 752] }]),
    quotes: [{ text: REPORT[2], page: 1 }, { text: REPORT[4], page: 1 }] },
  '/UserUnit 2': { pdf: () => pdfOf([{ stream: lines(REPORT, { x: 28, top: 370, step: 7, size: 5.5 }), media: [0, 0, 306, 396], userUnit: 2 }]),
    quotes: [{ text: REPORT[2], page: 1 }, { text: REPORT[4], page: 1 }] },
  'Times and Courier': { pdf: () => pdfOf([`${lines(REPORT, { font: 'F2', size: 10 })}\n${line(56, 600, 'COURIER LINE: TWO POLYPS WERE REMOVED.', { font: 'F3', size: 9 })}`]),
    quotes: [{ text: REPORT[2], page: 1 }, { text: 'COURIER LINE: TWO POLYPS WERE REMOVED.', page: 1 }] },
  'a blank page': { pdf: () => pdfOf([lines(REPORT), '']), quotes: [{ text: REPORT[2], page: 1 }, { text: 'Words of a page that has none.', page: 2 }] },
  'a faint scan': { pdf: () => faintScan(REPORT), quotes: [{ text: REPORT[2], page: 1 }, { text: REPORT[3], page: 1 }] },
  // the viewer draws only the pages near what it shows and lets the others go: reading the fourth page lets the first go
  'four pages, the first let go while the last is read': { pdf: () => pdfOf(LONG.map(texts => lines(texts))),
    quotes: [{ text: LONG[0][6], page: 1 }, { text: LONG[3][9], page: 4 }, { text: LONG[1][3], page: 2 }, { text: LONG[0][20], page: 1 }] },
};

test('every quote is chosen and judged by the walk\'s own reading through the page itself, in a browser', async t => {
  // D368 in a real browser: the dev preview's synthetic PDF and text documents, the shipped page and its PDF viewer, the
  // walk's own reading and judge. Skipped where Playwright is not installed (CPT_VERIFY_PLAYWRIGHT).
  if (playwrightMissing()) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { browser, served, open, crafted } = await browserKit(t);
  const { syntheticPdf } = require('./dev_preview_server.cjs');
  for (const id of [READY_ID, WORD_ID, TEXT_ID]) {
    await t.test(`the fixture ${id}: every quote marked once, as the walk's own reading finds it, and again after each redraw`, async () => {
      const enc = await served(id);
      const { page, context, violations } = await open(id, enc);
      const chosen = await walk.chooseQuotes(page, enc);
      const made = walk.quoteMarkChecks(chosen);
      assert.equal(made.status, 'pass', made.reason);
      const count = walk.servedQuotes(enc).length;
      assert.deepEqual([made.data.quotes, made.data.marked_once, made.data.off_page, made.data.mismatched, made.data.missed, made.data.blank, made.data.unseen,
        made.data.misaligned, made.data.layers, made.data.flags, made.data.pages], [count, count, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
      assert.deepEqual([made.data.redraws, made.data.redraw_failed], [id === TEXT_ID ? 0 : 2, 0]);
      assert.deepEqual(violations, [], 'no policy violation and no error in the page');
      await context.close();
    });
  }
  await t.test('crafted quotes: a duplicate, a passage running onto the next page, no page, another case', async () => {
    const { enc, page, context, violations } = await crafted([{ text: 'the gastric antrum.', page: 1 },
      { text: 'taken from the gastric antrum. Colonoscopy: The colonoscope was advanced', page: 1 },
      { text: 'Impression: antral erythema', page: null }, { text: 'PATCHY ERYTHEMA WAS SEEN', page: 1 }]);
    const chosen = await walk.chooseQuotes(page, enc);
    const made = walk.quoteMarkChecks(chosen);
    assert.equal(made.status, 'pass', made.reason);
    assert.deepEqual([made.data.quotes, made.data.marked_once, made.data.marked_multi, made.data.not_found], [4, 3, 1, 0]);
    assert.deepEqual(chosen.map(item => item.reading.note), ['These words appear 2 times on page 1. Each is marked.',
      'Marked on page 1, continuing onto page 2.', 'Marked on page 2.', 'Marked on page 1.']);
    assert.deepEqual(chosen[1].reading.pages, [1, 2]);
    // the walk read the PDF itself (the view address, fetched in the page), every page of it for each quote, every marked
    // page drawn and seen
    assert.equal(chosen[0].reading.document.pageCount, 2);
    assert.ok(chosen.every(item => [...item.reading.pagesRead.values()].every(read => read.drawn && read.canvas.opaque === 1)));
    assert.ok(chosen.every(item => [...item.reading.seen.values()].every(seen => seen.blocks > 0 && walk.seenProblem(seen) === '')));
    // the selected quote stays selected; the page's own text layer is the document's, never scanned as its wording
    assert.equal(await page.getAttribute('#quotesPanel .quote.selected', 'data-quote'), chosen[3].key);
    const strings = (await page.evaluate(walk.collectDomStrings)).map(([, value]) => value);
    assert.ok(strings.includes('Marked on page 1.'), 'the note is read');
    assert.ok(!strings.some(value => value.includes('Endoscopy report (fictional)')), 'the text layer is not read');
    assert.ok(await page.evaluate(() => [...document.querySelectorAll('#documentViewer .pdf-text span')].some(span => span.textContent.includes('Endoscopy report (fictional)'))),
      'though the text layer holds it');
    assert.deepEqual(violations, []);
    assert.equal(await page.evaluate(() => typeof window.innerWidth), 'number');
    await context.close();
  });
  await t.test('readPdfPage reads a drawn page apart from the page script: its items, line breaks, flags, boxes, families, marks and canvas', async () => {
    const context = await browser.newContext();
    const page = await context.newPage();
    const span = (inner, extra = '') => `<span${extra}>${inner}</span>`;
    const mark = (occurrence, inner) => `<span class="pdf-mark" data-occurrence="${occurrence}">${inner}</span>`;
    const placed = (left, top) => ` style="position:absolute;left:${left}px;top:${top}px;font-size:10px;line-height:1;font-family:sans-serif"`;
    await page.setContent(`<div id="documentViewer" data-mode="pdf" data-mark-status="marked" data-mark-pages="1" data-mark-count="2">
      <div class="pdf-page" data-page="1" style="position:relative;width:300px;height:200px"><canvas width="300" height="200" style="position:absolute;inset:0"></canvas>
      <div class="pdf-text" style="position:absolute;inset:0">${span(`The patient ${mark(0, 'Jose')}`, placed(10, 10))}${span('́', placed(80, 10))}${span(' ', placed(90, 10))}${span(`${mark(0, 'Garcia')} was seen.`, placed(100, 10))}<br>`
      + `${span('Impression:', placed(10, 40))}${span('Impression:', `${placed(10.3, 40)} data-overprint="1"`)}${span(`${mark(1, 'two')} polyps`, placed(70, 40))}</div></div>
      <div class="pdf-page" data-page="2" style="width:300px;height:200px"></div>
    </div><p id="viewerMark">These words appear 2 times on page 1. Each is marked.</p>`);
    // the canvas drawn: white paper with a dark bar under the first line
    await page.evaluate(() => {
      const ctx = document.querySelector('canvas').getContext('2d');
      ctx.fillStyle = 'white';
      ctx.fillRect(0, 0, 300, 200);
      ctx.fillStyle = 'black';
      ctx.fillRect(10, 10, 200, 10);
    });
    const read = await page.evaluate(walk.readPdfPage, { number: 1, ink: walk.INK_RULE });
    assert.deepEqual(read.tokens.map(token => (token.kind === 'br' ? 'BR' : `${token.text}${token.copy ? ' (copy)' : ''}`)),
      ['The patient Jose', '́', ' ', 'Garcia was seen.', 'BR', 'Impression:', 'Impression: (copy)', 'two polyps']);
    assert.deepEqual(read.marks, [{ item: 0, occurrence: 0, start: 12, end: 16 }, { item: 3, occurrence: 0, start: 0, end: 6 }, { item: 6, occurrence: 1, start: 0, end: 3 }]);
    assert.deepEqual([read.tokens[6].box[0], read.tokens[6].box[1]].map(value => Math.round(value * 10) / 10), [10.3, 40]);
    assert.equal(read.tokens[6].family, 'sans-serif');
    assert.deepEqual(read.size, [300, 200]);
    assert.ok(read.ascent['sans-serif'] > 0.5 && read.ascent['sans-serif'] < 1, `the ascent ${read.ascent['sans-serif']}`);
    // the canvas: shown, painted, its paper white, the bar its ink (B6: darker than the paper by a share of its contrast)
    assert.deepEqual([read.canvas.present, read.canvas.visible, read.canvas.opaque, read.canvas.paper, read.canvas.ink], [true, true, 1, 255, 2000]);
    assert.ok(read.canvas.markPixels > 0 && read.canvas.markContent > 0);
    assert.equal((await page.evaluate(walk.readPdfPage, { number: 2, ink: walk.INK_RULE })).drawn, false);
    // the canvas's blocks over a clip of the screen, with the blocks the marks touch
    const blocks = await page.evaluate(walk.canvasBlocks, { number: 1, clip: { x: 8, y: 8, width: 300, height: 200 }, block: 4 });
    assert.deepEqual([blocks.cols, blocks.rows, blocks.means[0], blocks.masked.some(Boolean)], [75, 50, 255, true]);
    // S5 apart from the page script: the first occurrence's run 'Jose' ends inside the character the accent completes
    const document = { pageCount: 2, pages: [{ number: 1, view: [0, 0, 300, 200], rotate: 0, userUnit: 1, styles: {}, items: items('The patient Jose', '́', ' ',
      'Garcia was seen.', EOL, at('Impression:', 10, 10, 150, 50), at('Impression:', 10, 10.3, 150, 50), 'two polyps') }, { number: 2, view: [0, 0, 300, 200], rotate: 0, userUnit: 1, styles: {}, items: [] }] };
    const reading = { ...(await page.evaluate(walk.readViewer)), document, seen: new Map(),
      pagesRead: new Map([[1, read], [2, { number: 2, drawn: true, size: [300, 200], tokens: [], marks: [], canvas: read.canvas }]]) };
    const judged = walk.judgeQuote({ code: '43239', line: 'L1', text: 'x', page: null }, reading);
    assert.deepEqual([judged.cut, judged.flags, judged.layers], [1, 0, 0]);
    // a canvas that was never drawn reads as not painted
    await page.evaluate(() => { document.querySelector('canvas').replaceWith(Object.assign(document.createElement('canvas'), { width: 300, height: 200 })); });
    assert.equal((await page.evaluate(walk.readPdfPage, { number: 1, ink: walk.INK_RULE })).canvas.opaque, 0);
    await context.close();
  });
  await t.test('where the PDF library cannot load, the browser\'s own viewer is framed: nothing is marked and the check fails', async inner => {
    const enc = await served(WORD_ID);
    const { page, context } = await open(WORD_ID, enc, item => item.route(url => /\/pdf\.min\.mjs$/.test(url.pathname), route => route.abort()));
    await page.waitForSelector('#documentViewer[data-mode="frame"] iframe.viewer-fallback', { timeout: 30000 });
    const chosen = await walk.chooseQuotes(page, enc);
    const made = walk.quoteMarkChecks(chosen);
    assert.equal(made.status, 'fail');
    assert.equal(made.data.unavailable, chosen.length);
    const last = walk.servedQuotes(enc).at(-1);
    assert.match(await page.getAttribute('#documentViewer iframe', 'src'), new RegExp(`#page=${last.page}$`));
    await inner.test('round 3: the library note (N3), a new frame for each new page', () => {
      assert.equal(chosen.at(-1).reading.fallback, 'library');
      assert.equal(chosen.at(-1).reading.note, `The marking tool did not work here, so nothing is marked. The quote is on page ${last.page}.`);
      for (const item of chosen) assert.deepEqual(walk.judgeQuote(item.quote, item.reading).problems.length, 1, item.reading.note);
      assert.match(made.reason, /browser's own viewer \(the marking tool did not work in the page\)/);
    });
    await context.close();
  });
  await t.test('where the library runs but cannot draw the document, the browser\'s own viewer is framed and the check fails', async inner => {
    const enc = await served(READY_ID);
    // the view address answers with bytes that are no PDF: the library refuses the document, the browser is not at fault
    const { page, context, violations } = await open(READY_ID, enc, item => item.route(url => url.pathname === `/api/encounters/${READY_ID}/original`,
      route => route.fulfill({ status: 200, contentType: 'application/pdf', body: 'not a PDF at all' })));
    await page.waitForSelector('#documentViewer[data-mode="frame"] iframe.viewer-fallback', { timeout: 30000 });
    const chosen = await walk.chooseQuotes(page, enc);
    const made = walk.quoteMarkChecks(chosen);
    assert.equal(made.status, 'fail');
    assert.equal(chosen.at(-1).reading.fallback, 'document');
    assert.match(made.reason, /\(the document cannot be drawn in the page\)/);
    assert.deepEqual(violations, []);
    await inner.test('round 3: the document note (N3) names the quote\'s page', () => {
      const last = walk.servedQuotes(enc).at(-1);
      assert.equal(chosen.at(-1).reading.note, `This document cannot be drawn here, so nothing is marked. The quote is on page ${last.page}.`);
      for (const item of chosen) assert.deepEqual(walk.judgeQuote(item.quote, item.reading).problems.length, 1, item.reading.note);
    });
    await context.close();
  });
  await t.test('round 3: words not found (N1), words of another page, inside a word (R2), a format character (R3)', async () => {
    const pdf = syntheticPdf([['SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT', 'The patient was told to bathe ending the preparation.',
      'Findings: the end of the procedure was uneventful.', 'Mild pain was reported; the abdomen was painless.'],
    ['Bowel preparation quality was not recorded.']]);
    const { enc, page, context, violations } = await crafted([{ text: 'A passage that is in no page of this document.', page: 2 },
      { text: 'Bowel preparation quality was not recorded.', page: 1 }, { text: 'the end', page: 1 }, { text: 'pain', page: 1 },
      { text: 'Mild pain was re­ported', page: 1 }], pdf);
    const chosen = await walk.chooseQuotes(page, enc, { bytes: pdf });
    const made = walk.quoteMarkChecks(chosen);
    assert.equal(made.status, 'pass', made.reason);
    assert.deepEqual([made.data.marked_once, made.data.not_found, made.data.no_text], [3, 2, 0]);
    assert.deepEqual(chosen.map(item => item.reading.note), [
      'These exact words are not in the searchable words of page 2, so nothing is marked. Page 2 is shown.',
      'These exact words are not in the searchable words of page 1, so nothing is marked. Page 1 is shown.',
      'Marked on page 1.', 'Marked on page 1.', 'Marked on page 1.']);
    assert.deepEqual(violations, []);
    await context.close();
  });
  await t.test('round 3: an overprinted line (R1) counts once and is flagged as the walk\'s own copy; a page with no text (N2)', async () => {
    const pdf = pdfOf([[line(56, 700, 'DIAGNOSIS: TUBULAR ADENOMA.'), line(56.3, 700, 'DIAGNOSIS: TUBULAR ADENOMA.'), line(56, 680, 'The procedure was uneventful.')].join('\n'),
      '0 0 0 rg 56 600 200 50 re f']);
    const { enc, page, context, violations } = await crafted([{ text: 'DIAGNOSIS: TUBULAR ADENOMA.', page: 1 }, { text: 'Any words at all', page: 2 }], pdf);
    const chosen = await walk.chooseQuotes(page, enc, { bytes: pdf });
    const made = walk.quoteMarkChecks(chosen);
    assert.equal(made.status, 'pass', made.reason);
    assert.deepEqual([made.data.marked_once, made.data.not_found, made.data.no_text, made.data.flags], [1, 1, 1, 0]);
    assert.equal(chosen[0].reading.note, 'Marked on page 1.');
    assert.equal(chosen[1].reading.note, 'Page 2 has no words that can be searched, so nothing is marked. Page 2 is shown.');
    assert.ok([...chosen[0].reading.pagesRead.get(1).tokens].some(token => token.copy), 'the viewer flags the copy');
    assert.deepEqual(violations, []);
    await context.close();
  });
  await t.test('release 5.1 (R51-4): quotes of a scan served with their places: one box there, as the page is shown, judged again after each redraw', async () => {
    const drawing = '0 0 0 rg 56 600 200 12 re f 56 560 300 12 re f';
    const pdf = pdfOf([[line(56, 700, 'Fax 12/01/2026 14:32 from a made-up clinic'), drawing].join('\n'), { stream: drawing, rotate: 90 },
      { stream: drawing, crop: [50, 60, 562, 752] }]);
    const quotes = [{ text: 'Cold forceps biopsies were taken.', page: 1 }, { text: 'made-up clinic', page: 1 }, { text: 'Two polyps were removed.', page: 2 },
      { text: 'Words read otherwise.', page: 3 }, { text: 'Words not on the page.', page: 3 }];
    const note = { kinds: ['picture'], pages: [1, 2, 3], text: 'Made-up words of the server.', reads: ['as_written', 'as_written', 'other_words', 'as_written', 'not_on_page'],
      places: [[91, 227, 420, 243], [91, 100, 420, 120], [600, 50, 900, 80], [0, 240, 1000, 500], null] }; // the last a quarter of its page tall, over what is drawn
    const { enc, page, context, violations } = await crafted(quotes, pdf, null, note);
    const chosen = await walk.chooseQuotes(page, enc, { bytes: pdf });
    const made = walk.quoteMarkChecks(chosen);
    assert.equal(made.status, 'pass', made.reason);
    assert.deepEqual([made.data.placed, made.data.marked_once, made.data.not_found, made.data.unresolved], [3, 1, 1, 0]);
    assert.deepEqual(chosen.map(item => item.reading.note), [PLACED(1), 'Marked on page 1.', PLACED(2), PLACED(3), 'Page 3 has no words that can be searched, so nothing is marked. Page 3 is shown.']);
    assert.deepEqual([made.data.redraws, made.data.redraw_failed, chosen.redraws[0].page], [2, 0, 3], 'the last quote marked, by its place, is judged again');
    // the walk's own eye: the same page with its box moved, hidden or drawn twice is refused
    await page.locator('#quotesPanel .quote').nth(0).click();
    await page.waitForFunction(() => document.querySelector('#documentViewer').dataset.markStatus === 'placed' && document.querySelector('.pdf-place')?.closest('.pdf-page').dataset.page === '1');
    const again = async (change, given) => {
      await page.evaluate(change, given);
      const reading = await page.evaluate(walk.readViewer);
      reading.document = chosen[0].reading.document;
      reading.pageCheck = chosen[0].reading.pageCheck;
      reading.pagesRead = new Map([[1, await page.evaluate(walk.readPdfPage, { number: 1, ink: walk.INK_RULE })], ...[...chosen[0].reading.pagesRead].filter(([number]) => number !== 1)
        .map(([number, read]) => [number, { ...read, places: [] }])]);
      reading.seen = chosen[0].reading.seen;
      return walk.judgeQuote(chosen[0].quote, reading);
    };
    assert.equal((await again(() => null)).outcome, 'placed', 'control');
    assert.match((await again(() => { document.querySelector('.pdf-place').style.transform = 'translateY(12px)'; })).problems.join(), /its box lies 12 px from its place/);
    const shown = { transform: '', outline: '', display: '', visibility: '', opacity: '' };
    for (const hidden of [{ outline: 'none' }, { display: 'none' }, { visibility: 'hidden' }, { opacity: '0' }]) {
      const judged = await again(style => { Object.assign(document.querySelector('.pdf-place').style, style); }, { ...shown, ...hidden });
      assert.match(judged.problems.join(), /its box cannot be seen/, JSON.stringify(hidden));
    }
    assert.match((await again(style => { const box = document.querySelector('.pdf-place'); Object.assign(box.style, style); box.after(box.cloneNode()); }, shown)).problems.join(), /2 box\(es\) drawn for its place, not one/);
    assert.deepEqual(violations, []);
    await context.close();
  });
});

// Runs in the page: the pinned library's reading of a PDF (base64), in the page, with the options the viewer gives it.
function libraryReading(request) {
  const root = '/static/studio/lib/pdfjs-6.5.438/';
  return import(`${root}legacy/build/pdf.min.mjs`).then(async library => {
    const worker = new URL(`${root}legacy/build/pdf.worker.min.mjs`, location.href);
    library.GlobalWorkerOptions.workerSrc = worker.href;
    const binary = atob(request.data);
    const data = new Uint8Array(binary.length);
    for (let at = 0; at < binary.length; at += 1) data[at] = binary.charCodeAt(at);
    const task = library.getDocument({ data, withCredentials: false, isEvalSupported: false, enableXfa: false, useWasm: false,
      wasmUrl: new URL('../../wasm/', worker).href, standardFontDataUrl: new URL('../../standard_fonts/', worker).href, useSystemFonts: true,
      disableWorkerRendering: true, stopAtErrors: false, verbosity: library.VerbosityLevel.ERRORS });
    try {
      const pdf = await task.promise;
      const pages = [];
      for (let number = 1; number <= pdf.numPages; number += 1) {
        const page = await pdf.getPage(number);
        const content = await page.getTextContent();
        pages.push({ number, view: Array.from(page.view), rotate: page.rotate, userUnit: page.userUnit, items: content.items.filter(item => typeof item.str === 'string')
          .map(item => ({ str: item.str, transform: Array.from(item.transform), width: item.width, hasEOL: item.hasEOL === true, fontName: item.fontName })) });
      }
      return { pageCount: pdf.numPages, pages };
    } finally {
      await task.destroy();
    }
  });
}

test('the walk\'s own reading of every fixture, in Node, is what the library reads of it in the page', async t => {
  // B2: the items (str, transform, width, hasEOL, fontName - its document number aside, which counts the documents each
  // copy of the library has opened), the page count and each page's box, rotation and user unit, equal
  if (playwrightMissing()) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { base, browser } = await browserKit(t);
  const { viewBytes } = require('./dev_preview_server.cjs');
  const fixtures = {
    'the ready fixture\'s PDF': viewBytes('synthetic-egd-colonoscopy.pdf').bytes,
    'the Word fixture\'s PDF': viewBytes('synthetic-colonoscopy-report.docx').bytes,
    ...Object.fromEntries(Object.entries(SHAPES).map(([name, shape]) => [name, shape.pdf()])),
    'an overprinted line and a page with no text': pdfOf([[line(56, 700, 'DIAGNOSIS: TUBULAR ADENOMA.'), line(56.3, 700, 'DIAGNOSIS: TUBULAR ADENOMA.')].join('\n'), '0 0 0 rg 56 600 200 50 re f']),
    'round 5 shapes': ROUND5_SHAPES(),
  };
  const context = await browser.newContext();
  const page = await context.newPage();
  await page.goto(`${base}/login/`, { waitUntil: 'domcontentloaded' });
  const shape = reading => ({ pageCount: reading.pageCount, pages: reading.pages.map(item => ({ number: item.number, view: item.view, rotate: item.rotate,
    userUnit: item.userUnit, items: item.items.map(entry => ({ str: entry.str, transform: entry.transform, width: entry.width, hasEOL: entry.hasEOL,
      fontName: String(entry.fontName).replace(/^g_d\d+_/, 'g_d_') })) })) });
  for (const [name, bytes] of Object.entries(fixtures)) {
    const node = await walk.readDocument(bytes);
    const inPage = await page.evaluate(libraryReading, { data: Buffer.from(bytes).toString('base64') });
    assert.ok(node.pages.some(item => item.items.length), name);
    assert.deepEqual(shape(node), shape(inPage), name);
  }
  await context.close();
});

// Round 5's new shapes, a page for each rule: (1) R1 - a Courier line overstruck as nine items, the same words at two
// sizes in one place; (2) R2b - a raised marker glued to a word, a fake-bold run the library joins to the text after it;
// (3) R2a - numbers with points and commas.
function ROUND5_SHAPES() {
  return pdfOf([[line(56, 740, 'IMPRESSION: TWO POLYPS WERE REMOVED.', { font: 'F3', size: 9 }), line(56.2, 740, 'IMPRESSION: TWO POLYPS WERE REMOVED.', { font: 'F3', size: 9 }),
    line(56, 690, 'IMPRESSION: NORMAL MUCOSA'), line(56, 690, 'IMPRESSION: NORMAL MUCOSA', { size: 22 })].join('\n'),
  [line(56, 740, 'Assessment: type 2 diabetes mellitus', { font: 'F3' }), line(293.6, 744, '1', { font: 'F3', size: 7 }), line(297.8, 740, ', well controlled.', { font: 'F3' }),
    line(56, 700, 'Diagnosis: Chest pain'), line(110.706, 700, 'Chest pain'), line(163.286, 700, ' since this morning.')].join('\n'),
  line(56, 740, '1. Hypokalemia, potassium 3.1. Lisinopril 2.5 mg daily. Estimated blood loss 1,500 mL.')]);
}

test('the walk holds the viewer to its own reading on every page shape and after each redraw; marks out of place or a page not seen as drawn fail', async t => {
  // B4-B7 against the viewer: turned pages, turned text, a box with its own origin, a user unit, other fonts, a blank page
  // and a faint scan all pass; the round-4 mutants of the page's look (R3CS-1, R3CS-2), appended to its styles, each fail
  if (playwrightMissing()) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { crafted } = await browserKit(t);
  for (const [name, shape] of Object.entries(SHAPES)) {
    await t.test(`${name}: every quote judged as the walk's reading says, its marks where its words are drawn, seen as drawn, and again after each redraw`, async () => {
      const pdf = shape.pdf();
      const { enc, page, context, violations } = await crafted(shape.quotes, pdf);
      const chosen = await walk.chooseQuotes(page, enc, { bytes: pdf });
      const made = walk.quoteMarkChecks(chosen);
      assert.equal(made.status, 'pass', made.reason);
      assert.deepEqual([made.data.misaligned, made.data.unseen, made.data.blank, made.data.layers, made.data.flags, made.data.pages, made.data.redraws, made.data.redraw_failed],
        [0, 0, 0, 0, 0, 0, 2, 0]);
      assert.deepEqual(violations, []);
      await context.close();
    });
  }
  const dense = pdfOf([lines(DENSE)]);
  const quotes = [{ text: DENSE[12], page: 1 }];
  for (const [name, rule, counter] of [
    ['the text layer 8 pt down', '.pdf-text{translate:0 calc(var(--total-scale-factor) * 8px)}', 'misaligned'],
    ['the text layer 22 px down', '.pdf-text{translate:0 22px}', 'misaligned'],
    ['the text layer a line up', '.pdf-text{translate:0 calc(var(--total-scale-factor) * -14px)}', 'misaligned'],
    ['the text layer 6% larger', '.pdf-text{scale:1.06}', 'misaligned'],
    ['the canvas at opacity .04', '.pdf-page>canvas{opacity:.04}', 'unseen'],
    ['the canvas at opacity .02', '.pdf-page>canvas{opacity:.02}', 'unseen'],
    ['the canvas screened', '.pdf-page>canvas{mix-blend-mode:screen}', 'unseen'],
    ['the canvas lightened', '.pdf-page>canvas{mix-blend-mode:lighten}', 'unseen'],
    ['the canvas filtered to opacity 0', '.pdf-page>canvas{filter:opacity(0)}', 'unseen'],
    ['the pages at opacity .03', '.pdf-pages{opacity:.03}', 'unseen'],
    ['an opaque text layer over the canvas', '.pdf-text{z-index:2;background:#fff}', 'unseen']]) {
    await t.test(`it fails ${name}`, async () => {
      const { enc, page, context } = await crafted(quotes, dense);
      await page.addStyleTag({ content: rule });
      const chosen = await walk.chooseQuotes(page, enc, { bytes: dense });
      const made = walk.quoteMarkChecks(chosen);
      assert.equal(made.status, 'fail', name);
      assert.ok(made.data[counter] > 0, `${name}: ${made.reason}`);
      await context.close();
    });
  }
});

test('round 5 against the new viewer: R1 past eight items and at another size, R2a numbers, R2b separate drawings, R2c Han and hiragana, the download reason', async t => {
  // These hold the viewer to round 5's rules (ROUND5.md R1, R2a, R2b, R2c) and its 'download' reason (A5): they need the
  // round-5 viewer, and fail on the round-3 one by design, its rules being round 3's.
  if (playwrightMissing()) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { browser, served, open, crafted } = await browserKit(t);
  const judged = async (quotes, pdf) => {
    const { enc, page, context, violations } = await crafted(quotes, pdf);
    const chosen = await walk.chooseQuotes(page, enc, { bytes: pdf });
    const made = walk.quoteMarkChecks(chosen);
    await context.close();
    return { made, chosen, violations };
  };
  const shapes = ROUND5_SHAPES();
  await t.test('R1: a Courier line overstruck as nine items counts once; the same words at another size in one place are no copy', async () => {
    const { made, chosen } = await judged([{ text: 'TWO POLYPS', page: 1 }, { text: 'IMPRESSION: TWO POLYPS WERE REMOVED.', page: 1 }, { text: 'NORMAL MUCOSA', page: 1 }], shapes);
    assert.equal(made.status, 'pass', made.reason);
    assert.deepEqual(chosen.map(item => item.reading.note), ['Marked on page 1.', 'Marked on page 1.', 'These words appear 2 times on page 1. Each is marked.']);
  });
  await t.test('R2a: a number\'s point or comma keeps it one word', async () => {
    const { made } = await judged(['5 mg daily', '2.5 mg daily', '500 mL', '1,500 mL', '1.', '2.'].map(text => ({ text, page: 3 })), shapes);
    assert.equal(made.status, 'pass', made.reason);
    assert.deepEqual([made.data.marked_once, made.data.marked_multi, made.data.not_found], [3, 0, 3]);
  });
  await t.test('R2b: a raised marker glued to a word, and a fake-bold run the library joins to the text after it, meet at word edges', async () => {
    const { made, chosen } = await judged(['type 2 diabetes mellitus', 'Diagnosis: Chest pain', 'Chest pain since this morning.', 'Chest pain'].map(text => ({ text, page: 2 })), shapes);
    assert.equal(made.status, 'pass', made.reason);
    assert.deepEqual(chosen.map(item => item.reading.count), [1, 1, 1, 2]);
  });
  await t.test('R2c: Han and hiragana characters are words of their own (a page printed by Chromium)', async () => {
    const printer = await browser.newPage();
    await printer.setContent('<p style="font-size:14px">患者有糖尿病史和高血压</p><p style="font-size:14px">高血圧の治療</p>');
    const pdf = await printer.pdf({ format: 'Letter' });
    await printer.close();
    const { made } = await judged(['糖尿病', '高血压', '高血圧'].map(text => ({ text, page: 1 })), pdf);
    assert.equal(made.status, 'pass', made.reason);
    assert.equal(made.data.marked_once, 3);
  });
  await t.test('the download reason (A5): a view request that fails is not blamed on the document', async () => {
    const enc = await served(READY_ID);
    let failed = false;
    const { page, context } = await open(READY_ID, enc, item => item.route(url => url.pathname === `/api/encounters/${READY_ID}/original` && url.searchParams.get('view') === '1',
      route => {
        if (failed) return route.continue();
        failed = true;
        return route.fulfill({ status: 503, contentType: 'application/json', body: '{"error": "The service is not available right now.", "details": {}}' });
      }));
    await page.waitForSelector('#documentViewer[data-mode="frame"]', { timeout: 30000 });
    const chosen = await walk.chooseQuotes(page, enc);
    const last = walk.servedQuotes(enc).at(-1);
    assert.equal(chosen.at(-1).reading.fallback, 'download');
    assert.equal(chosen.at(-1).reading.note, `The document could not be downloaded for marking, so nothing is marked. The quote is on page ${last.page}.`);
    for (const item of chosen) assert.equal(walk.judgeQuote(item.quote, item.reading).problems.length, 1, item.reading.note);
    await context.close();
  });
});

// A free port on the loopback: the first free one of CPT_WALK_TEST_PORTS ('first-last') where it is set, so a run can be
// kept to the ports it was given, else one the system gives.
function freePort() {
  const listen = port => new Promise(resolve => {
    const probe = net.createServer();
    probe.once('error', () => resolve(null));
    probe.listen(port, '127.0.0.1', () => {
      const { port: got } = probe.address();
      probe.close(() => resolve(got));
    });
  });
  const range = /^(\d+)-(\d+)$/.exec(process.env.CPT_WALK_TEST_PORTS || '');
  return (async () => {
    if (!range) return (await listen(0)) ?? Promise.reject(new Error('no free port'));
    for (let port = Number(range[1]); port <= Number(range[2]); port += 1) {
      const got = await listen(port);
      if (got) return got;
    }
    throw new Error(`no free port in ${process.env.CPT_WALK_TEST_PORTS}`);
  })();
}

// --- the approved report's Excel file (owner direction D437; EXCEL-SPEC X-11) ---------------------------------------

// The in-test workbook is the preview's mock (ops/dev_preview_server.cjs previewWorkbook), built here from the fixed
// synthetic words of an encounter: never a recorded file - a workbook kept in a .cjs would be a filled export committed
// (C2-5). The Django suite runs the same reader on the writer's own bytes (tests/test_exports.py).
function approvedEncounter() {
  const approve = decision({ action: 'approve', by: 'Review agent', at: '2026-11-20T10:06:00Z', note: '' });
  return encounter({ codes: [row('43239', 'ready', { line: 'L1', decision: approve, allowed_actions: ['revoke'] }),
    row('45385', 'ready', { line: 'L2', decision: { ...approve, action: 'reject' }, allowed_actions: ['revoke'] }),
    row('00811', 'needs_review', { line: 'L3', decision: approve, allowed_actions: ['revoke'] })],
  readiness: { draft: true, approved: true, blockers: [] } });
}

// the workbook with its first sheet's XML changed by `change`, packed again (stored, or deflated with `deflate`); a change
// that changes nothing throws, so a fault that was never planted can never pass as one the walk missed
function repacked(bytes, change = null, deflate = false) {
  const { storedZip } = require('./dev_preview_server.cjs');
  const planted = text => {
    if (change === null) return text;
    const changed = change(text);
    assert.notEqual(changed, text, 'the fault was not planted');
    return changed;
  };
  const entries = [...walk.zipEntries(bytes)].map(([name, data]) => [name, name === 'xl/worksheets/sheet1.xml' ? Buffer.from(planted(data.toString('utf8')), 'utf8') : data]);
  if (!deflate) return storedZip(entries);
  const zlib = require('node:zlib');
  const parts = [];
  const directory = [];
  let offset = 0;
  for (const [name, data] of entries) {
    const file = Buffer.from(name, 'utf8');
    const packed = zlib.deflateRawSync(data);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0);
    local.writeUInt16LE(20, 4);
    local.writeUInt16LE(8, 8);
    local.writeUInt32LE(packed.length, 18);
    local.writeUInt32LE(data.length, 22);
    local.writeUInt16LE(file.length, 26);
    const central = Buffer.alloc(46);
    central.writeUInt32LE(0x02014b50, 0);
    central.writeUInt16LE(8, 10);
    central.writeUInt32LE(packed.length, 20);
    central.writeUInt32LE(data.length, 24);
    central.writeUInt16LE(file.length, 28);
    central.writeUInt32LE(offset, 42);
    parts.push(local, file, packed);
    directory.push(central, file);
    offset += 30 + file.length + packed.length;
  }
  const listing = Buffer.concat(directory);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0);
  end.writeUInt16LE(entries.length, 8);
  end.writeUInt16LE(entries.length, 10);
  end.writeUInt32LE(listing.length, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...parts, listing, end]);
}

test('the walk reads an Excel download as the server lays it out, stored or deflated, and each fault fails its own check', () => {
  const { previewWorkbook } = require('./dev_preview_server.cjs');
  const enc = approvedEncounter();
  const bytes = previewWorkbook(enc);
  assert.equal(bytes.subarray(0, 4).toString('latin1'), 'PK\x03\x04');
  assert.deepEqual(walk.xlsxProblems(bytes, enc), []);
  assert.deepEqual(walk.xlsxProblems(repacked(bytes, null, true), enc), [], 'a deflated file reads too (node\'s zlib)');
  const cells = walk.sheetCells(walk.zipEntries(bytes).get('xl/worksheets/sheet1.xml').toString('utf8'));
  assert.deepEqual([cells.B5, cells.B6, cells.B7], ['43239', '00811', undefined], 'the approved codes from row 5, in order');
  assert.deepEqual([...'ABCDEFGHIJKLMN'].map(letter => cells[`${letter}4`]), walk.XLSX_HEADERS);
  assert.equal(cells.A8, AMA_LINE, 'the AMA line above the closing marker (release 3.1), as studio/ama.py writes it');
  const sha = crypto.createHash('sha256').update(bytes).digest('hex');
  const good = { kind: 'approved', fmt: 'xlsx', status: 201, filename: 'CPT-Studio-approved-r1-20261126T184000.xlsx',
    suggested: 'CPT-Studio-approved-r1-20261126T184000.xlsx', body: { kind: 'approved', fmt: 'xlsx', round: 1 }, size: bytes.length,
    sha256: sha, refetch: { status: 200, sha256: sha, size: bytes.length }, problems: walk.xlsxProblems(bytes, enc) };
  const statuses = item => Object.fromEntries(walk.xlsxChecks(item, enc).map(each => [each.id, each.status]));
  assert.deepEqual(statuses(good), { 'export.approved.xlsx': 'pass', 'export.approved.xlsx.request': 'pass',
    'export.approved.xlsx.same_bytes': 'pass', 'export.approved.xlsx.read': 'pass' });
  const read = changed => walk.xlsxProblems(changed, enc);
  const faults = [
    ['a draft body', { ...good, body: { kind: 'draft', fmt: 'xlsx', round: 1 } }, 'export.approved.xlsx.request'],
    ['a PDF name', { ...good, filename: 'CPT-Studio-approved-r1-20261126T184000.pdf', suggested: 'CPT-Studio-approved-r1-20261126T184000.pdf' }, 'export.approved.xlsx'],
    ['the preview\'s old name', { ...good, filename: 'cpt-studio-preview-approved.xlsx', suggested: 'cpt-studio-preview-approved.xlsx' }, 'export.approved.xlsx'],
    ['a 409', { ...good, status: 409 }, 'export.approved.xlsx'],
    ['bytes that are not a zip', { ...good, problems: read(Buffer.from('%PDF-1.7 not a workbook')) }, 'export.approved.xlsx.read'],
    ['a zip cut short', { ...good, problems: read(bytes.subarray(0, bytes.length - 30)) }, 'export.approved.xlsx.read'],
    ['a refetch that differs', { ...good, refetch: { status: 200, sha256: '0'.repeat(64), size: bytes.length } }, 'export.approved.xlsx.same_bytes'],
    ['an f element', { ...good, problems: read(repacked(bytes, text => text.replace('<c r="B5" s="2"', '<c r="B5" s="2"><f>1+1</f></c><c r="C5" s="2"'))) }, 'export.approved.xlsx.read'],
    ['the headers in row 3', { ...good, problems: read(repacked(bytes, text => text.replace('<row r="4">', '<row r="3">').replace(/r="([A-N])4"/g, 'r="$13"'))) }, 'export.approved.xlsx.read'],
    ['a code missing from B', { ...good, problems: read(repacked(bytes, text => text.replace(/<c r="B6"[^]*?<\/c>/, ''))) }, 'export.approved.xlsx.read'],
    ['a code out of order', { ...good, problems: read(repacked(bytes, text => text.replace('>43239<', '>00000<'))) }, 'export.approved.xlsx.read'],
    ['no marker last', { ...good, problems: read(repacked(bytes, text => text.replace(/<row r="9">[^]*?<\/row>/, ''))) }, 'export.approved.xlsx.read'],
    ['no AMA line above the marker', { ...good, problems: read(repacked(bytes, text => text.replace(/<row r="8">[^]*?<\/row>/, ''))) }, 'export.approved.xlsx.read'],
    ['another year in the AMA line', { ...good, problems: read(repacked(bytes, text => text.replace(AMA_LINE, AMA_LINE.replace('2026', '2025')))) }, 'export.approved.xlsx.read'],
    ['the option disabled', { kind: 'approved', fmt: 'xlsx', error: 'the Excel option is disabled' }, 'export.approved.xlsx'],
  ];
  for (const [what, item, failed] of faults) {
    const got = statuses(item);
    assert.equal(got[failed], 'fail', what);
    assert.deepEqual(Object.entries(got).filter(([id, status]) => status === 'fail' && id !== failed), [], `${what}: only its own check fails`);
  }
  assert.match(read(repacked(bytes, text => text.replace('<row r="4">', '<row r="3">').replace(/r="([A-N])4"/g, 'r="$13"'))).join(), /row 3 holds a cell/);
  assert.match(read(repacked(bytes, text => text.replace(/<row r="8">[^]*?<\/row>/, ''))).join(), /no AMA line above its closing marker/);
  // release 3 (R3-17): the third sheet's approved diagnoses, codes in C from row 5, in the order the page lists them
  const approve = { action: 'approve', by: 'Review agent', at: '2026-11-20T10:06:00Z', note: '' };
  const withDx = { ...enc, diagnoses: [{ line: 'D1', code: 'K63.5', decision: approve }, { line: 'D2', code: 'Z12.11', decision: null },
    { line: 'D3', code: 'K57.30', decision: approve }] };
  const dxBytes = previewWorkbook(withDx);
  assert.deepEqual(walk.xlsxProblems(dxBytes, withDx), []);
  assert.deepEqual(walk.xlsxProblems(bytes, enc), [], 'none approved: the third sheet\'s sentence alone');
  assert.match(walk.xlsxProblems(bytes, withDx).join(), /the third sheet lists \[\] from row 5, not the approved diagnoses \["K63\.5","K57\.30"\]/);
  assert.match(walk.xlsxProblems(dxBytes, { ...withDx, diagnoses: withDx.diagnoses.slice().reverse() }).join(), /not the approved diagnoses \["K57\.30","K63\.5"\] in order/);
  const { storedZip } = require('./dev_preview_server.cjs');
  const noThird = storedZip([...walk.zipEntries(bytes)].filter(([name]) => name !== 'xl/worksheets/sheet3.xml'));
  assert.match(walk.xlsxProblems(noThird, enc).join(), /no third sheet/);
});

test('the walk makes one Excel file a run: on the first document whose approved PDF passed, and none for five documents', () => {
  const run = (documents, passed) => {
    let made = false;
    return passed.map(pdf => {
      const why = walk.xlsxSkip(documents, made, pdf);
      made = made || why === null;
      return why;
    });
  };
  assert.equal(walk.XLSX_MAX_DOCUMENTS, 4);  // two reports a document, and one more: 2 x 4 + 1 = 9 of the member's 10
  const four = run(4, [false, true, true, true]);
  assert.deepEqual(four.map(why => why === null), [false, true, false, false], 'one file, on the first document whose PDF passed');
  assert.match(four[0], /approved PDF did not pass/);
  assert.match(four[2], /once a run/);
  for (const documents of [5, 12]) {
    const many = run(documents, Array(documents).fill(true));
    assert.ok(many.every(why => typeof why === 'string' && why.includes(`member's 10 reports in ten minutes`)), `${documents}: ${many[0]}`);
  }
  assert.equal(run(1, [true])[0], null);
});

test('X1-8 (phileak-2): a download is kept as one copy, moved inside --out, readable by its owner only, in folders of its owner only', async () => {
  const out = scratch();
  const before = process.umask(0o002);  // the host's: a file Chromium makes is 0664 under it
  try {
    const run = walk.privateFolder(path.join(out, 'run'));
    const folder = walk.privateFolder(path.join(run, 'Synthetic EGD and colonoscopy reviewed'));
    assert.deepEqual([run, folder].map(dir => fs.statSync(dir).mode & 0o777), [0o700, 0o700]);
    fs.chmodSync(run, 0o775);  // an --out made earlier by someone else's umask is made private again
    walk.privateFolder(run);
    assert.equal(fs.statSync(run).mode & 0o777, 0o700);
    const options = walk.browserOptions(run);
    assert.deepEqual(options, { headless: true, downloadsPath: path.join(run, walk.BROWSER_DOWNLOADS) });
    assert.equal(fs.statSync(options.downloadsPath).mode & 0o777, 0o700);
    // the browser's own file, as Chromium leaves it: moved to its name, never copied, and made 0600
    const browserCopy = path.join(options.downloadsPath, '375e0986-0baa-433b-ae5a-037c4639d3fc');
    fs.writeFileSync(browserCopy, 'synthetic placeholder bytes, not a workbook', { mode: 0o664 });
    fs.chmodSync(browserCopy, 0o664);
    const kept = path.join(folder, 'f6000000-0000-4000-8000-000000000001-approved.xlsx');
    await walk.keepDownload({ path: async () => browserCopy }, kept);
    assert.equal(fs.existsSync(browserCopy), false, 'moved, never copied');
    assert.deepEqual(fs.readdirSync(options.downloadsPath), []);
    assert.equal(fs.readFileSync(kept, 'utf8'), 'synthetic placeholder bytes, not a workbook');
    assert.equal(fs.statSync(kept).mode & 0o777, 0o600);
  } finally {
    process.umask(before);
  }
  // main launches the browser so, makes --out and each document's folder so, and keeps both downloads so
  const source = fs.readFileSync(path.join(__dirname, 'walk.cjs'), 'utf8');
  assert.match(source, /\n  privateFolder\(opts\.out\);\n/);
  assert.match(source, /chromium\.launch\(browserOptions\(opts\.out\)\)/);
  assert.equal((source.match(/ctx\.docDir = privateFolder\(path\.join\(opts\.out, 'documents', safeName\(doc\.title\)\)\);/g) || []).length, 1);
  assert.equal((source.match(/ctx\.docDir = /g) || []).length, 1, 'one place makes a document\'s folder (X3-6)');
  assert.equal((source.match(/await keepDownload\(download, file\);/g) || []).length, 2);
  assert.equal((source.match(/saveAs\(/g) || []).length, 0, 'no download is copied out of the browser');
});

test('X1-8 (phileak-2): in a browser launched as main launches it, each download is one file, inside --out, at 0600, with no copy left in Playwright\'s own folder', async t => {
  if (!fs.existsSync(path.join(walk.PLAYWRIGHT, 'package.json'))) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { chromium } = require(walk.PLAYWRIGHT);
  const port = await freePort();
  const server = childProcess.spawn(process.execPath, [path.join(__dirname, 'dev_preview_server.cjs'), `--port=${port}`], { stdio: ['ignore', 'pipe', 'pipe'] });
  t.after(() => server.kill('SIGTERM'));
  await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('the preview server did not start')), 15000);
    server.stdout.on('data', chunk => { if (String(chunk).includes('CPT Studio dev preview')) { clearTimeout(timer); resolve(); } });
    server.once('exit', code => reject(new Error(`the preview server exited ${code}`)));
  });
  const base = `http://127.0.0.1:${port}`;
  const out = walk.privateFolder(path.join(scratch(), 'out'));
  const artifacts = () => new Set(fs.readdirSync(os.tmpdir()).filter(name => name.startsWith('playwright-artifacts-')));
  const earlier = artifacts();
  const browser = await chromium.launch(walk.browserOptions(out));
  t.after(() => browser.close());
  const context = await browser.newContext({ acceptDownloads: true, viewport: { width: 1440, height: 1000 } });
  const page = await context.newPage();
  const reviewedId = 'f6000000-0000-4000-8000-000000000001';  // tests/fixtures/customer/encounter-reviewed.json
  const reviewed = await (await page.request.get(`${base}/api/encounters/${reviewedId}`, { headers: walk.CLIENT_HEADERS })).json();
  await page.goto(`${base}/#doc/${reviewedId}`, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(count => document.querySelectorAll('ol#codesList > li.code-row').length === count, reviewed.codes.length, { timeout: 15000 });
  const docDir = walk.privateFolder(path.join(out, 'Synthetic EGD and colonoscopy reviewed'));
  const pdf = await walk.exportPdf(page, { base, out }, reviewed, 'approved', docDir);
  const xlsx = await walk.exportXlsx(page, { base, out }, reviewed, docDir);
  assert.deepEqual([pdf.status, xlsx.status], [201, 201]);
  const everyFile = dir => fs.readdirSync(dir, { withFileTypes: true }).flatMap(entry => (entry.isDirectory()
    ? everyFile(path.join(dir, entry.name)) : [path.join(dir, entry.name)]));
  const digest = file => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
  for (const made of [pdf, xlsx]) {
    const file = path.join(out, made.path);
    assert.equal(fs.statSync(file).mode & 0o777, 0o600, `${made.path}: readable by its owner only`);
    assert.deepEqual(everyFile(out).filter(item => digest(item) === made.sha256), [file], `${made.path}: one copy in --out`);
  }
  assert.deepEqual(fs.readdirSync(path.join(out, walk.BROWSER_DOWNLOADS)), [], 'the browser\'s copies were moved, not copied');
  // while the browser is still open, the folder Playwright made for this launch holds neither file
  const mine = [...artifacts()].filter(name => !earlier.has(name)).map(name => path.join(os.tmpdir(), name));
  const held = mine.flatMap(dir => (fs.existsSync(dir) ? everyFile(dir) : [])).filter(item => [pdf.sha256, xlsx.sha256].includes(digest(item)));
  assert.deepEqual(held, [], 'a copy outside --out');
  await context.close();
});

test('the readers that run in the page are self-contained functions', () => {
  for (const reader of [walk.readEncounterDom, walk.collectDomStrings, walk.readViewer, walk.readPdfPage, walk.readTextFrame, walk.canvasBlocks,
    walk.seenGeometry, walk.scrollViewerTo, walk.fetchView, walk.pageScale, libraryReading,
    // release 4 (round 1 of lane RL): the Billing view's readers and the price line's; round 2: the price line's wait
    walk.readBillingDom, walk.billingViewDrawn, walk.measureViewport, walk.readPriceLine, walk.priceLineShown]) {
    const source = reader.toString();
    assert.match(source, /^function /);
    for (const outer of [/\bwalk\./, /\bcollapse\(/, /\bCLIENT_HEADERS\b/, /\brequire\(/, /\bisObject\(/, /\bSTEPS\b/]) {
      assert.doesNotMatch(source, outer, `${reader.name} uses ${outer}`);
    }
  }
});

// --- the operator gate and the exports -----------------------------------------------------------------------------------

test('every /ops/ path is 404 to the customer and never 200 to nobody, its POSTs with the session\'s CSRF token', () => {
  const probes = [{ method: 'GET', path: '/ops/', customer: 404, anonymous: 302 }, { method: 'POST', path: '/ops/x', customer: 404 }];
  // release 4 (lane S0's contract, section R): five probes by the member's own ids - its workspace's page and its
  // billing account page, its account's three acts
  assert.equal(walk.OWN_ID_PROBES, 5);
  const ownIds = { session: 200, probed: walk.OWN_ID_PROBES };
  const csrf = { cookie: '__Host-cptstudio_csrf', found: true };
  assert.deepEqual(failed(walk.opsChecks({ probes, ownIds, csrf })), []);
  assert.deepEqual(failed(walk.opsChecks({ probes: [{ ...probes[0], customer: 200 }], ownIds, csrf })), ['ops.customer_404']);
  assert.deepEqual(failed(walk.opsChecks({ probes: [{ ...probes[0], anonymous: 200 }], ownIds, csrf })), ['ops.anonymous_not_200']);
  // no operator reads the encounter any more (A11; owner decision D10)
  assert.ok(!walk.opsChecks({ probes, ownIds, csrf }).some(item => item.id === 'ops.operator_view'));
  // a POST that carried no CSRF token proves nothing about the gate: its 404 could have been anything's
  assert.deepEqual(failed(walk.opsChecks({ probes, ownIds, csrf: { ...csrf, found: false } })), ['ops.csrf_token']);
  // the probes by the member's own ids must have run: a failed session read fails the check (refutation r3, r3-10)
  for (const broken of [{ session: 409, probed: 0 }, { session: 200, probed: 1 }, { session: 200, probed: 4 },
    { session: 500, probed: 5 }, undefined]) {
    assert.deepEqual(failed(walk.opsChecks({ probes, ownIds: broken, csrf })), ['ops.own_ids_probed']);
  }
});

// The operator gate's positive control as probeControl records it (A11): nobody signed in sent from the admin host's
// /ops/ to its sign-in, 404 from the doctors' host's /ops/, and the member refused at the admin door with no session.
function controlFound(overrides = {}) {
  const member = { form: 200, token: true, status: 400, sentence: true, session: false,
    after: { status: 302, location: '/login/?next=%2Fops%2F' }, ...(overrides.member || {}) };
  return { admin_anonymous: { status: 302, location: '/login/?next=%2Fops%2F' }, cpt_anonymous: { status: 404, location: null },
    ...overrides, member_at_admin: member };
}

test('the operator gate\'s control needs no operator: the admin gate, the doctors\' 404, the member refused (A11)', () => {
  assert.deepEqual(failed(walk.controlChecks(controlFound(), ADMIN)), []);
  assert.deepEqual(walk.controlChecks(controlFound(), ADMIN).map(item => item.id),
    ['control.admin_gate', 'control.cpt_console_404', 'control.member_refused_at_admin']);
  // an absolute redirect to the admin host's own sign-in is the same answer
  assert.deepEqual(failed(walk.controlChecks(controlFound({ admin_anonymous: { status: 302,
    location: `${ADMIN}/login/?next=%2Fops%2F` } }), ADMIN)), []);
  // the doctors' host's /ops/ must answer 404 to nobody signed in: a 200 (or any other answer) fails the control
  for (const status of [200, 302, 403, 500]) {
    assert.deepEqual(failed(walk.controlChecks(controlFound({ cpt_anonymous: { status, location: null } }), ADMIN)),
      ['control.cpt_console_404'], String(status));
  }
  // the admin gate: a 200, a 404, a sign-in with no next, another origin's sign-in, a 301
  for (const answer of [{ status: 200, location: null }, { status: 404, location: null }, { status: 302, location: '/login/' },
    { status: 302, location: 'https://evil.example/login/?next=%2Fops%2F' }, { status: 301, location: '/login/?next=%2Fops%2F' },
    { status: 302, location: '/login/?next=%2Fops%2Fx' }, undefined]) {
    assert.deepEqual(failed(walk.controlChecks(controlFound({ admin_anonymous: answer }), ADMIN)), ['control.admin_gate'],
      JSON.stringify(answer));
  }
  // the member at the admin door: let in (a redirect or a session), refused without the sentence (a delay, a throttle),
  // or the console reachable afterwards - each fails; so does a door that could not be read
  for (const member of [{ status: 302 }, { session: true }, { sentence: false }, { after: { status: 200, location: null } },
    { after: { status: 302, location: '/login/' } }, { form: 404 }, { token: false }, { status: null }]) {
    assert.deepEqual(failed(walk.controlChecks(controlFound({ member }), ADMIN)), ['control.member_refused_at_admin'],
      JSON.stringify(member));
  }
  // the refusal sentence both doors share (studio/views.py), and the form's token as Django renders it
  assert.ok(walk.REFUSED_SENTENCE.test('The username or password is not correct, or the account is not a platform operator.'));
  assert.ok(!walk.REFUSED_SENTENCE.test('Too many failed attempts. Wait 15 minutes and try again.'));
  assert.equal(walk.CSRF_FIELD.exec('<input type="hidden" name="csrfmiddlewaretoken" value="t0k3n">')[1], 't0k3n');
});

test('a wait answers the page\'s idle dialog with #idleStay, and nothing else (B5)', async () => {
  const clicked = [];
  const pageWith = visible => ({ locator: selector => ({
    isVisible: async () => selector === '#idleDialog' && visible,
    click: async () => { clicked.push(selector); },
  }) });
  const ctx = { idleStays: 0 };
  assert.equal(await walk.stayIfAsked(pageWith(false), ctx), false);
  assert.deepEqual([clicked, ctx.idleStays], [[], 0]);
  assert.equal(await walk.stayIfAsked(pageWith(true), ctx), true);
  assert.equal(await walk.stayIfAsked(pageWith(true), ctx), true);
  assert.deepEqual([clicked, ctx.idleStays], [['#idleStay', '#idleStay'], 2]);
  // a page whose dialog cannot be read is simply not answered: the wait goes on
  const broken = { locator: () => ({ isVisible: async () => { throw new Error('page closed'); }, click: async () => {} }) };
  assert.equal(await walk.stayIfAsked(broken, ctx), false);
  // every poll of a round's wait looks for it, and the evidence counts the answers
  const source = fs.readFileSync(path.join(__dirname, 'walk.cjs'), 'utf8');
  const wait = source.slice(source.indexOf('async function waitForRound'), source.indexOf('// The encounter view, once'));
  assert.ok(wait.includes('await stayIfAsked(page, ctx);'));
  assert.ok(source.includes('evidence.idle_stays = ctx.idleStays;'));
});

test('the public /health/ answers the release digest through nginx and never the release (B7)', () => {
  const release = 'c'.repeat(40);
  const digest = walk.healthDigest(release);
  assert.equal(digest, crypto.createHash('sha256').update(`cpt-studio-release:${release}`).digest('hex').slice(0, 16));
  const health = json => ({ status: 200, json: { status: 'ok', service: 'cpt-studio', database: 'ok', ...json } });
  assert.deepEqual(failed(walk.healthChecks(health({ release_digest: digest }), BASE)), []);
  assert.deepEqual(failed(walk.healthChecks(health({ release_digest: digest }), BASE, release)), []);
  assert.deepEqual(failed(walk.healthChecks(health({ release_digest: 'd'.repeat(16) }), BASE, release)), ['health.release_matches']);
  for (const json of [{ release }, { release_digest: digest, release }, { release_digest: digest.slice(0, 15) }, {}]) {
    assert.deepEqual(failed(walk.healthChecks(health(json), BASE)), ['health.release_hidden'], JSON.stringify(json));
  }
  assert.deepEqual(failed(walk.healthChecks({ status: 503, json: { release_digest: digest } }, BASE)), ['health.release_hidden']);
  // a loopback base URL may be the web's own port, which answers the release
  assert.deepEqual(failed(walk.healthChecks(health({ release }), 'http://127.0.0.1:8000', release)), []);
  assert.deepEqual(failed(walk.healthChecks(health({ release_digest: digest }), 'http://127.0.0.1:8000', release)), []);
  assert.deepEqual(failed(walk.healthChecks(health({ release: 'e'.repeat(40) }), 'http://127.0.0.1:8000', release)),
    ['health.release_matches']);
  assert.deepEqual(walk.healthRecord(health({ release_digest: digest })),
    { status: 200, shape: 'release_digest', value: digest, also_release: false });
});

test('after a switch-back the walk reads the revision served: R0 answers its release through nginx (B7, B-9)', () => {
  const r0 = 'b'.repeat(40);
  const r1 = 'a'.repeat(40);
  const health = json => ({ status: 200, json: { status: 'ok', service: 'cpt-studio', database: 'ok', ...json } });
  // --release R0, a revision before B7 (main reads that from its tree): its release, through nginx
  assert.deepEqual(failed(walk.healthChecks(health({ release: r0 }), BASE, r0, false)), []);
  // (an answer out of its shape fails both checks: it cannot name the revision either)
  assert.deepEqual(failed(walk.healthChecks(health({ release_digest: walk.healthDigest(r0) }), BASE, r0, false)),
    ['health.release_hidden', 'health.release_matches']);
  // --release R1, which has B7: the digest alone - its release through nginx means B7 is not in force
  assert.deepEqual(failed(walk.healthChecks(health({ release_digest: walk.healthDigest(r1) }), BASE, r1, true)), []);
  assert.deepEqual(failed(walk.healthChecks(health({ release: r1 }), BASE, r1, true)),
    ['health.release_hidden', 'health.release_matches']);
  // and the answer must name --release whichever shape it takes
  assert.deepEqual(failed(walk.healthChecks(health({ release: r1 }), BASE, r0, false)), ['health.release_matches']);
  // the tree decides: this checkout's HEAD reads, a revision it cannot read is a usage error
  const head = childProcess.execFileSync('git', ['-C', __dirname, 'rev-parse', 'HEAD']).toString().trim();
  assert.equal(typeof walk.releaseAnswersDigest(head), 'boolean');
  assert.throws(() => walk.releaseAnswersDigest('e'.repeat(40)), error => error instanceof walk.UsageError
    && /cannot tell whether --release eeeeeeeeeeee answers the health digest/.test(error.message));
});

test('the CSRF cookie is read by the name the server set: __Host- over https, or R0\'s plain one (B6, B-9)', () => {
  const jar = (...names) => names.map(name => ({ name, value: 'x' }));
  assert.equal(walk.servedCsrfName(jar('__Host-cptstudio_csrf'), BASE), '__Host-cptstudio_csrf');
  assert.equal(walk.servedCsrfName(jar('cptstudio_csrf', 'other'), BASE), 'cptstudio_csrf');
  assert.equal(walk.servedCsrfName(jar(), BASE), '__Host-cptstudio_csrf');
  assert.equal(walk.servedCsrfName(jar(), 'http://127.0.0.1:8000'), 'cptstudio_csrf');
});

// The physician PDF report (owner direction 2026-11-21; the Excel file is exportXlsx's) as exportPdf reads it
// (readDocument, then pdfPageLines, each page's lines joined): every page opens with the running header the server's
// report draws, its status and the synthetic line, then the page's own lines. The pages and their wording are the
// server's: this file's encounter (its first line approved) made through the API as a draft and an approved report and
// read by the walk's own reading - abridged, trailing spaces aside.
const REPORT_HEADS = { draft: 'DRAFT · REVIEW REQUIRED', approved: 'APPROVED CODES' };
function reportPages(kind, bodies) {
  return bodies.map((body, index) => ['QuillMD', 'C P T   S T U D I O', REPORT_HEADS[kind], 'gi-02 · E5C1D3A2 · Coding review 1',
    `Synthetic data · Not for billing or claims   CPT-E5C1D3A2 · r1   /   0${index + 1} of 0${bodies.length}`, AMA_LINE, ...body].join('\n'));
}
const DRAFT_PAGES = reportPages('draft', [
  ['CPT® coding summary', 'CPT® SUGGESTIONS   Status and saved decision of each line', '01   43239', 'CPT® suggestion',
    'Ready for approval', 'Line L1 · Modifiers: none', 'Approved by Coder1 · 20 Nov 2026, 2:06 AM PST', 'UNITS', '1   Approved',
    'Evidence 01', '02   00731', 'CPT® suggestion', 'Needs your answer', 'Line L2 · Modifiers: P2', 'UNITS', '1   Answer needed',
    'No excerpt', 'What still needs your decision', 'Question: How long was the anesthesia?', 'REVIEWER   APPROVAL RECORD',
    'Coder1   1 approved · 0 rejected'],
  ['THE REASONS, IN THE RECORD', 'The evidence for each code.', '01   43239 / Ready for approval',
    '“Cold forceps biopsies were taken from the antrum.”', 'Page 1',
    'Reason: EGD with biopsy is documented. Second check: agrees. The report states the biopsy.', '02   00731 / Needs your answer',
    'No excerpt from the document was saved for this code.',
    'Reason: Anesthesia time is not stated. Second check: no verdict. The second check did not review this code.',
    'Question: How long was the anesthesia?', 'DOCUMENTATION NOTES', '–   The indication is not stated.'],
  ['REVIEW SCOPE', 'Report format   PDF · cpt-studio-customer-export@3', 'Prepared for a professional decision.']]);
const APPROVED_PAGES = reportPages('approved', [
  ['Approved CPT® codes', 'APPROVED CODES   Only codes with a current saved approval', '01   43239', 'Approved code',
    'Approved by Coder1', '20 Nov 2026, 2:06 AM PST', 'Line L1 · Modifiers: none', 'UNITS', '1   Approved', 'Evidence 01',
    'APPROVED BY   APPROVAL RECORD', 'Coder1   1 code approved · latest 20 Nov 2026, 2:06 AM PST'],
  ['THE REASONS, IN THE RECORD', 'Every approved code has a source.', '01   43239 / Approved by Coder1',
    '“Cold forceps biopsies were taken from the antrum.”', 'Page 1', 'Reason: EGD with biopsy is documented.', 'REVIEW SCOPE',
    'Report format   PDF · cpt-studio-customer-export@3', 'A record of saved approvals.']]);

// The export dialog's options as exportPdf reads them, each .export-group's buttons, as the page draws them for a document
// with (`approved`) or without an approved line: the draft group its PDF, the approved group its PDF and its Excel file.
function drawnOptions(approved) {
  return [[{ kind: 'draft', fmt: 'pdf', xlsx: false, disabled: false }],
    [{ kind: 'approved', fmt: 'pdf', xlsx: false, disabled: !approved }, { kind: 'approved', fmt: 'xlsx', xlsx: true, disabled: !approved }]];
}

// A report of ``kind`` as exportPdf gives it: made (201), saved as a .pdf, posted for round 1, the same bytes fetched
// again, read as ``pages``, and the dialog's options as drawn for encounter()'s readiness (no approved line).
function downloaded(kind, pages) {
  const filename = `CPT-Studio-${kind}-r1-20261120T100600.pdf`;
  return { kind, fmt: 'pdf', status: 201, filename, suggested: filename, size: 57686, sha256: 'a'.repeat(64),
    refetch: { status: 200, sha256: 'a'.repeat(64), size: 57686 }, body: { kind, fmt: 'pdf', round: 1 },
    pages, text: pages.join('\n'), read_error: null, options: drawnOptions(false) };
}

test('an export is a .pdf read page by page, every page marked synthetic with its status, the same bytes twice, naming its codes', () => {
  const enc = encounter();
  enc.codes[0].decision = { action: 'approve' };
  const item = downloaded('approved', APPROVED_PAGES);
  assert.deepEqual(failed(walk.exportChecks(item, enc, 'approved')), []);
  assert.deepEqual(failed(walk.exportChecks(downloaded('draft', DRAFT_PAGES), enc, 'draft')), []);
  // the page's request names the kind, the format - the PDF here - and the round shown (FIX-SPEC-2 section 5)
  for (const body of [{ kind: 'approved', fmt: 'pdf' }, { kind: 'approved', fmt: 'pdf', round: 2 }, { kind: 'approved', fmt: 'pdf', round: '1' },
    { kind: 'draft', fmt: 'pdf', round: 1 }, { kind: 'approved', fmt: 'txt', round: 1 }, { kind: 'approved', fmt: 'csv', round: 1 }, null]) {
    assert.deepEqual(failed(walk.exportChecks({ ...item, body }, enc, 'approved')), ['export.approved.request'], JSON.stringify(body));
  }
  assert.match(walk.exportRequestProblems({ kind: 'approved', fmt: 'pdf', round: 2 }, enc, 'approved').join(), /round 2, not the round shown \(1\)/);
  assert.deepEqual(walk.exportRequestProblems({ kind: 'approved', fmt: 'txt', round: 1 }, enc, 'approved'), ['fmt "txt", not "pdf"']);
  assert.deepEqual(walk.exportRequestProblems(null, enc, 'draft'), ['the page posted no JSON object']);
  // made, and a .pdf: a refusal, an empty file or a download that is not a PDF fails the export itself
  for (const change of [{ status: 400 }, { size: 0 }, { filename: 'gi-02-approved.txt', suggested: 'gi-02-approved.txt' }]) {
    assert.deepEqual(failed(walk.exportChecks({ ...item, ...change }, enc, 'approved')), ['export.approved'], JSON.stringify(change));
  }
  assert.deepEqual(failed(walk.exportChecks({ ...item, refetch: { ...item.refetch, sha256: 'b'.repeat(64) } }, enc, 'approved')),
    ['export.approved.same_bytes']);
  // a file the walk's PDF reading refused: no page read, so nothing the report must show is shown
  assert.deepEqual(failed(walk.exportChecks({ ...item, pages: [], text: '', read_error: 'the PDF library refused it' }, enc, 'approved')),
    ['export.approved.read', 'export.approved.synthetic', 'ama.export.approved', 'export.approved.codes']);
  // every page - the last as well as the first - is marked synthetic and not for billing, with the report's own status
  const unmarked = [APPROVED_PAGES[0], APPROVED_PAGES[1].replace('Synthetic data · Not for billing or claims', '')];
  assert.deepEqual(failed(walk.exportChecks({ ...item, pages: unmarked, text: unmarked.join('\n') }, enc, 'approved')),
    ['export.approved.synthetic']);
  const mixed = [APPROVED_PAGES[0], APPROVED_PAGES[1].replace('APPROVED CODES', 'DRAFT · REVIEW REQUIRED')];
  assert.deepEqual(failed(walk.exportChecks({ ...item, pages: mixed, text: mixed.join('\n') }, enc, 'approved')),
    ['export.approved.synthetic']);
  // the status is read in each page's running block, never in its body: page 1's codes heading 'APPROVED CODES' does not
  // stand in for a running header that says otherwise (refutation round 4, R4-1-3)
  const firstWrong = [APPROVED_PAGES[0].replace('APPROVED CODES', 'DRAFT · REVIEW REQUIRED'), APPROVED_PAGES[1]];
  assert.ok(firstWrong[0].includes('APPROVED CODES   Only codes with a current saved approval'));
  assert.deepEqual(failed(walk.exportChecks({ ...item, pages: firstWrong, text: firstWrong.join('\n') }, enc, 'approved')),
    ['export.approved.synthetic']);
  // the draft names every code
  const short = DRAFT_PAGES.map(text => text.split('\n').filter(line => !line.includes('00731')).join('\n'));
  assert.deepEqual(failed(walk.exportChecks(downloaded('draft', short), enc, 'draft')), ['export.draft.codes']);
  assert.deepEqual(failed(walk.exportChecks({ kind: 'draft', error: 'the export option is disabled' }, enc, 'draft')), ['export.draft']);
});

test('release 3.1 (R4-7; its refutation, regress-2): every page of a report carries the AMA line right after its running block', () => {
  const enc = encounter();
  enc.codes[0].decision = { action: 'approve' };
  const lineless = pages => pages.map(text => text.split('\n').filter(line => line !== AMA_LINE).join('\n'));
  // release 3's report - the same pages without the line - passes every other check and fails this one alone, both kinds
  assert.deepEqual(failed(walk.exportChecks(downloaded('draft', lineless(DRAFT_PAGES)), enc, 'draft')), ['ama.export.draft']);
  assert.deepEqual(failed(walk.exportChecks(downloaded('approved', lineless(APPROVED_PAGES)), enc, 'approved')), ['ama.export.approved']);
  // the line is read where the server draws it, on its own line after the running block: one page without it is named;
  // the line moved into a page's body, cut short or in another year's words is not the line
  const second = [DRAFT_PAGES[0], lineless(DRAFT_PAGES)[1], DRAFT_PAGES[2]];
  const named = walk.exportChecks(downloaded('draft', second), enc, 'draft').find(item => item.id === 'ama.export.draft');
  assert.deepEqual([named.status, named.reason], ['fail', 'page(s) 2 of 3 carry no AMA line after the running block']);
  const moved = lineless(DRAFT_PAGES).map(text => `${text}\n${AMA_LINE}`);
  const cut = DRAFT_PAGES.map(text => text.replace(AMA_LINE, AMA_LINE.slice(0, -1)));
  const year = DRAFT_PAGES.map(text => text.replace(AMA_LINE, AMA_LINE.replace('2026', '2025')));
  assert.notDeepEqual(year, DRAFT_PAGES);
  for (const pages of [moved, cut, year]) {
    assert.deepEqual(failed(walk.exportChecks(downloaded('draft', pages), enc, 'draft')), ['ama.export.draft']);
  }
  // the line is the one studio/ama.py writes, as the reader the walk and the preview share reads it
  assert.equal(AMA_LINE, require('./ama_line.cjs').readAmaLine(path.join(__dirname, '..', 'studio', 'ama.py')));
  assert.match(AMA_LINE, /^CPT® is a registered trademark of the American Medical Association\. CPT © \d{4} /);
  assert.throws(() => require('./ama_line.cjs').readAmaLine(__filename), /AMA_LINE is not one plain string literal on one line/);
});

test('X2-7 (round 2, page-3): every document\'s folder is a child of --out\'s own documents folder (X3-6) - a --docs file named \'...pdf\' (its title \'..\') or \'..pdf\' (\'.\') among them - so no download lands outside --out and --out\'s parent keeps its mode', () => {
  const dir = scratch();
  const docs = path.join(dir, 'docs');
  fs.mkdirSync(docs);
  const names = ['...pdf', '...txt', '...docx', '..pdf', '....pdf', '..x.pdf', 'Synthetic control.txt'];
  for (const name of names) fs.writeFileSync(path.join(docs, name), 'synthetic placeholder, not a document\n');
  const out = path.join(dir, 'walk-out');
  fs.mkdirSync(out);
  fs.chmodSync(dir, 0o755);
  walk.privateFolder(out);
  const documents = walk.documentsOf(docs, { serviceDate: '2026-11-20', insurance: 'commercial' });
  assert.deepEqual(documents.map(doc => doc.title).sort(), ['.', '..', '..', '..', '...', '..x', 'Synthetic control']);
  for (const doc of documents) {
    const folder = walk.privateFolder(path.join(out, 'documents', walk.safeName(doc.title)));  // as main makes it (pinned above)
    assert.equal(path.dirname(folder), path.join(out, 'documents'), doc.name);
    assert.ok(![out, dir, path.join(out, 'documents')].includes(path.resolve(folder)), doc.name);
  }
  assert.equal(fs.statSync(path.join(out, 'documents')).mode & 0o777, 0o700, 'the documents folder is its owner\'s only');
  assert.equal(fs.statSync(dir).mode & 0o777, 0o755, '--out\'s parent keeps its mode');
  // the rule, whatever a name: '.' and '..' are the only names that leave the folder, and neither is ever given
  for (const name of ['', '.', '..', '...', '..x', 'x..', '. .', '/', '../x', 'a/../..', '.'.repeat(81), 'Müller ..']) {
    const safe = walk.safeName(name);
    assert.ok(!['.', '..'].includes(safe) && !safe.includes('/') && safe.length > 0, JSON.stringify(name));
  }
  assert.deepEqual(['.', '..', '...', '..x'].map(walk.safeName), ['document', 'document', '...', '..x']);
});

test('X3-6 (round 3, file-2): a --docs document named as one of the run\'s own names - STOP, evidence.json, browser-downloads, documents - keeps its folder under --out\'s documents folder, so it stops no run, leaves the evidence writable and shares no folder with the browser', () => {
  const dir = scratch();
  const docs = path.join(dir, 'docs');
  fs.mkdirSync(docs);
  const names = ['STOP.txt', 'STOP.pdf', 'evidence.json.txt', 'evidence.json.pdf', 'browser-downloads.pdf', 'documents.txt', 'Synthetic control.txt'];
  for (const name of names) fs.writeFileSync(path.join(docs, name), 'synthetic placeholder, not a document\n');
  const out = walk.privateFolder(path.join(dir, 'walk-out'));
  const downloads = walk.browserOptions(out).downloadsPath;
  const documents = walk.documentsOf(docs, { serviceDate: '2026-11-20', insurance: 'commercial' });
  assert.deepEqual(documents.map(doc => doc.title).sort(),
    ['STOP', 'STOP', 'Synthetic control', 'browser-downloads', 'documents', 'evidence.json', 'evidence.json']);
  const folders = documents.map(doc => walk.privateFolder(path.join(out, 'documents', walk.safeName(doc.title))));  // as main makes it (pinned above)
  // the control: the same names made where the walk made them before X3-6 are the run's own names, and collide
  const control = walk.privateFolder(path.join(dir, 'before-x3-6'));
  for (const doc of documents) walk.privateFolder(path.join(control, walk.safeName(doc.title)));
  assert.equal(walk.stopRequested(control), true, 'the control: a folder named STOP in --out reads as the STOP file');
  assert.throws(() => walk.writeEvidence(path.join(control, 'evidence.json'), { schema: walk.EVIDENCE_SCHEMA }), { code: 'EISDIR' }, 'the control');
  // under --out's documents folder: no STOP, the evidence written, the browser's folder its own
  assert.equal(walk.stopRequested(out), false, 'no document\'s folder reads as the STOP file');
  walk.writeEvidence(path.join(out, 'evidence.json'), { schema: walk.EVIDENCE_SCHEMA });
  assert.ok(fs.statSync(path.join(out, 'evidence.json')).isFile(), 'the evidence is a file');
  assert.deepEqual(fs.readdirSync(downloads), [], 'no document\'s folder is the browser\'s');
  assert.deepEqual(fs.readdirSync(out).sort(), ['browser-downloads', 'documents', 'evidence.json']);
  for (const folder of folders) assert.equal(path.dirname(folder), path.join(out, 'documents'), folder);
  assert.deepEqual(fs.readdirSync(path.join(out, 'documents')).sort(), ['STOP', 'Synthetic_control', 'browser-downloads', 'documents', 'evidence.json']);
});

test('X1-9 (page-2): the walk reads the export dialog on every export - the draft group has no Excel button, and without an approved line the Excel button is there and disabled', () => {
  const none = encounter();
  const some = encounter({ readiness: { draft: true, approved: true, blockers: [] } });
  assert.deepEqual(walk.exportOptionsProblems(drawnOptions(false), none), []);
  assert.deepEqual(walk.exportOptionsProblems(drawnOptions(true), some), []);
  assert.deepEqual(walk.exportOptionsProblems([...drawnOptions(false), []], none), [], 'the earlier downloads\' group holds no button');
  const excel = (kind, disabled) => ({ kind, fmt: 'xlsx', xlsx: true, disabled });
  const [draft, approved] = drawnOptions(false);
  const planted = {
    'an Excel button in the draft group': [[...draft, excel('approved', true)], approved],
    'a draft Excel button': [[...draft, excel('draft', true)], approved],
    'the Excel button enabled without an approved line': [draft, [approved[0], excel('approved', false)]],
    'no Excel button': [draft, [approved[0]]],
    'two Excel buttons': [draft, [...approved, excel('approved', true)]],
    'an Excel button without its class': [draft, [approved[0], { ...excel('approved', true), xlsx: false }]],
    'the Excel button outside the approved group': [draft, [approved[0]], [excel('approved', true)]],
  };
  for (const [label, groups] of Object.entries(planted)) {
    assert.notEqual(walk.exportOptionsProblems(groups, none).length, 0, label);
  }
  assert.match(walk.exportOptionsProblems(planted['an Excel button in the draft group'], none).join(), /draft group has an Excel button/);
  assert.match(walk.exportOptionsProblems(planted['the Excel button enabled without an approved line'], none).join(), /enabled on a document without an approved line/);
  assert.deepEqual(walk.exportOptionsProblems(drawnOptions(true), none), ['the Excel button is enabled on a document without an approved line']);
  assert.deepEqual(walk.exportOptionsProblems(undefined, none), ['the dialog\'s options were not read']);
  // its check runs on every PDF export: a draft's on a document with no approval too
  const enc = encounter();
  const checks = items => Object.fromEntries(walk.exportChecks(items, enc, 'draft').map(item => [item.id, item.status]));
  assert.equal(checks(downloaded('draft', DRAFT_PAGES))['export.draft.options'], 'pass');
  assert.equal(checks({ ...downloaded('draft', DRAFT_PAGES), options: planted['the Excel button enabled without an approved line'] })['export.draft.options'], 'fail');
  assert.equal(checks({ ...downloaded('draft', DRAFT_PAGES), options: undefined })['export.draft.options'], 'fail');
});

test('a downloaded PDF is read as each page\'s lines, held to the status and synthetic words the server\'s report draws', async () => {
  // pdfPageLines: an item the library marks as ending its line ends it, any other is joined to the next by a space; a
  // last line is kept unless it is blank; a reading with no pages (one the library refused) has no lines
  const reading = { pages: [
    { items: [{ str: 'QuillMD', hasEOL: false }, { str: '', hasEOL: true }, { str: '01', hasEOL: false }, { str: '43239', hasEOL: true },
      { str: 'Page 1', hasEOL: false }] },
    { items: [{ str: 'Reason: EGD with biopsy is documented.', hasEOL: true }, { str: ' ', hasEOL: false }] },
    { items: [] }] };
  assert.deepEqual(walk.pdfPageLines(reading), [['QuillMD ', '01 43239', 'Page 1 '], ['Reason: EGD with biopsy is documented.'], []]);
  assert.deepEqual(walk.pdfPageLines({ error: 'the PDF library refused it' }), []);
  assert.deepEqual(walk.pdfPageLines(null), []);
  // with the pinned library, in Node: the dev preview's one-page mock download, line by line; what it refuses, no lines
  const { syntheticPdf } = require('./dev_preview_server.cjs');
  const mock = ['SYNTHETIC - NOT FOR BILLING', 'CPT Studio preview mock download (draft).', 'The real download is built by the server from the saved decisions.'];
  assert.deepEqual(walk.pdfPageLines(await walk.readDocument(syntheticPdf([mock]))).map(page => page.map(text => text.trim())), [mock]);
  assert.deepEqual(walk.pdfPageLines(await walk.readDocument(Buffer.from('not a PDF at all'))), []);
  // the words every page of a downloaded report is held to are the ones the server's report draws (studio/physician_report.py)
  assert.deepEqual(walk.REPORT_STATUS, REPORT_HEADS);
  const report = fs.readFileSync(path.join(__dirname, '..', 'studio', 'physician_report.py'), 'utf8');
  for (const words of [...Object.values(walk.REPORT_STATUS), 'Synthetic data · Not for billing or claims']) {
    assert.ok(report.includes(`'${words}'`), `studio/physician_report.py draws ${words}`);
  }
});

// --- the evidence --------------------------------------------------------------------------------------------------------

test('the evidence says per document pass or fail with the reasons of every failed check, in its schema', () => {
  const record = { file: 'gi-02.txt', checks: [walk.parseArgs(REQUIRED) && { id: 'upload.created', status: 'pass', reason: 'ok' }],
    error: null };
  Object.assign(record, walk.documentResult(record));
  assert.deepEqual([record.result, record.reasons], ['pass', []]);
  const bad = { file: 'gi-03.pdf', checks: [{ id: 'dom.quotes', status: 'fail', reason: 'two quotes missing' },
    { id: 'answers', status: 'skip', reason: 'no question' }, { id: 'scan.dom.wording', status: 'warn', reason: 'soft' }], error: 'boom' };
  Object.assign(bad, walk.documentResult(bad));
  assert.deepEqual([bad.result, bad.reasons], ['fail', ['error: boom', 'dom.quotes: two quotes missing']]);
  const evidence = { schema: walk.EVIDENCE_SCHEMA, run_id: 'walk-1', started_at: '2026-11-20T10:00:00Z', base_url: BASE,
    run_checks: [], documents: [record, bad], summary: { documents: 2, passed: 1, failed: 1 } };
  assert.deepEqual(walk.evidenceProblems(evidence), []);
  assert.deepEqual(walk.evidenceProblems({ ...evidence, schema: 'cpt-studio-browser-evidence@2' }), ['schema is "cpt-studio-browser-evidence@2"']);
  assert.deepEqual(walk.evidenceProblems({ ...evidence, summary: { documents: 2, passed: 2, failed: 0 } }),
    ['the summary does not count the documents']);
  assert.deepEqual(walk.evidenceProblems({ ...evidence, documents: [{ ...record, reasons: ['x'] }], summary: null }),
    ['documents[0] says pass with 1 reason(s)']);
  assert.deepEqual(walk.evidenceProblems({ ...evidence, documents: [{ ...bad, checks: [{ id: 'x', status: 'maybe', reason: '' }] }], summary: null }),
    ['documents[0].checks is not a list of {id, status, reason}']);
});

test('the walk names the current customer build and refuses to upload unless paid requests are accepted', () => {
  assert.deepEqual(walk.CLIENT_HEADERS, { 'X-CPT-Studio-Client': 'customer-2026-12-31' });
  const source = fs.readFileSync(path.join(__dirname, 'walk.cjs'), 'utf8');
  assert.ok(source.includes("const CLIENT_HEADERS = { 'X-CPT-Studio-Client': 'customer-2026-12-31' };"));
  assert.ok(source.includes('chromium.launch(browserOptions(opts.out))'));  // headless, its downloads inside --out (X1-8)
  assert.equal(walk.browserOptions(scratch()).headless, true);
  const session = { can_review: true, acknowledgement: 'I reviewed this code against the document.' };
  assert.deepEqual(walk.sessionProblems(session, { allowLiveProvider: true }), []);
  assert.match(walk.sessionProblems(session, { allowLiveProvider: false }).join(), /--allow-live-provider/);
  assert.match(walk.sessionProblems({ ...session, can_review: false }, { allowLiveProvider: true }).join(), /cannot review/);
  assert.match(walk.sessionProblems({ ...session, acknowledgement: ' ' }, { allowLiveProvider: true }).join(), /no acknowledgement/);
  assert.equal(walk.summarize(encounter()).codes[0].quotes, 1);  // the evidence keeps counts, never the document's text
  assert.ok(!JSON.stringify(walk.summarize(encounter())).includes('antrum'));
});

test('with --workspace the walk stops on a session in another workspace (owner direction 2026-11-22, D390)', () => {
  const session = { can_review: true, acknowledgement: 'I reviewed this code against the document.',
    workspace: { id: 'w1', name: 'Neurosurgery' } };
  assert.deepEqual(walk.sessionProblems(session, { allowLiveProvider: true, workspace: 'Neurosurgery' }), []);
  assert.deepEqual(walk.sessionProblems(session, { allowLiveProvider: true, workspace: null }), []);
  assert.match(walk.sessionProblems(session, { allowLiveProvider: true, workspace: 'Orthopedic Surgery' }).join(),
    /signed in to the workspace "Neurosurgery", not "Orthopedic Surgery"/);
  assert.match(walk.sessionProblems({ ...session, workspace: undefined }, { allowLiveProvider: true, workspace: 'Neurosurgery' }).join(),
    /signed in to the workspace null/);
  const REQUIRED_ARGS = ['--base-url', 'https://cpt.quillmd.com', '--credentials', 'a.json', '--docs', 'd', '--out', 'o'];
  assert.equal(walk.parseArgs([...REQUIRED_ARGS, '--workspace', 'Orthopedic Surgery']).workspace, 'Orthopedic Surgery');
  assert.equal(walk.parseArgs(REQUIRED_ARGS).workspace, null);
});

test('the walk evidence names the workspace and specialty the session served, with or without --workspace (N1-3-4)', () => {
  const source = fs.readFileSync(path.join(__dirname, 'walk.cjs'), 'utf8');
  assert.ok(source.includes('evidence.session = ctx.session ? { workspace: ctx.session.workspace?.name ?? null,'));
  assert.ok(source.includes('specialty: ctx.session.workspace?.specialty ?? null,'));
});

// The shared quote-match vectors (FEATURES-SPEC R3-18; lane M): the scorer's "located" (ops/eval/quote_match.py) and
// the walk's own copy of the viewer's rule are held to one file, so the scorer cannot drift from the viewer's "found",
// which every browser walk holds the walk's copy to. A case changes only with the rule, and both readers with it.
test('the shared quote-match vectors: the walk\'s own copy of the viewer\'s rule gives every case\'s answer', () => {
  const vectors = JSON.parse(fs.readFileSync(path.join(__dirname, 'eval', 'testvectors', 'quote-match.json'), 'utf8'));
  assert.equal(vectors.schema, 'cpt-studio-quote-match-vectors@1');
  assert.ok(vectors.text.length >= 15 && vectors.pages.length >= 30);
  for (const item of vectors.text) {
    assert.deepEqual(walk.findPassagesText(item.source, item.passage), item.found, item.id);
  }
  for (const item of vectors.pages) {
    const models = new Map(item.pages.map((items, index) => [index + 1, walk.pageModel(index + 1, items)]));
    const result = walk.ownSearch(item.quote, models, item.pages.length);
    assert.deepEqual({ status: result.status, count: result.count, scope: result.scope, case_blind: result.caseBlind, pages: result.pages },
      { status: item.status, count: item.count, scope: item.scope, case_blind: item.case_blind, pages: item.pages_marked }, item.id);
  }
});

// --- release 3 (FEATURES-SPEC R3-14 to R3-18; rulings D-X-72 to D-X-76): the walk's new duties -------------------------
// Each holds the walk's reading to the page and the contract lane U states (customer-contract.json, app.js, the preview's
// opt-in switch), and to lane A's endpoint as R3-14 and the preview take it. Synthetic values only.

const FOUND_ID = 'f9800000-0000-4000-8000-000000000001';
const CONFLICT_ID = 'f9800000-0000-4000-8000-000000000002';
const NOT_FOUND_ID = 'f9800000-0000-4000-8000-000000000003';
const EARLIER_ID = 'f9800000-0000-4000-8000-000000000004';
const WITHDRAWN_ID = 'f9800000-0000-4000-8000-000000000005';
const WALKED_ID = 'e5c1d3a2-1111-4222-8333-944455556666';  // encounter()'s
const DX_ACK = 'I read the whole source document, and the treating provider\'s documentation supports this diagnosis for this encounter.';
const sha = data => crypto.createHash('sha256').update(data).digest('hex');

// One diagnosis as the server serves it (R3-15): ready and undecided unless ``extra`` says otherwise.
function dx(line, letter, code, title, extra = {}) {
  return { line, letter, code, title, status: 'ready', status_label: 'Ready for approval', reason: `${code} is documented.`,
    second_check: { agrees: true, reason: 'Agreed.' }, question: null, quotes: [{ text: 'Mild antral gastritis was seen.', page: 1 }],
    reference: { state: 'valid', text: 'Valid for submission in ICD-10-CM FY2027 (date of service 2026-10-14).', checked_on_read: false },
    decision: null, allowed_actions: ['approve', 'reject'], ...R45_NOTE(), ...extra };
}

// A release-3 encounter as the server serves it with both features on: two diagnoses; the first line's pointers; the
// second line's pointer to no diagnosis, the second check's where they differ and its ICD-10-CM fact; a found answer, a
// conflict offered as options and a question not found; an earlier found answer; the date correctable.
function release3Encounter() {
  const enc = encounter();
  const lines = list => (QUESTION_LINES ? { lines: list } : {});
  const passage = text => ({ text, page: null });
  const choice = text => ({ text, page: null, choice: `The document says: «${text}»` });
  enc.codes = [
    { ...enc.codes[0], diagnoses: [{ letter: 'A', line: 'D1', code: 'K29.70' }, { letter: 'B', line: 'D2', code: 'R13.10' }],
      second_check_diagnoses: null, reference: null },
    { ...enc.codes[1], diagnoses: [{ letter: null, line: 'D9', code: null }], second_check_diagnoses: [{ letter: 'B', line: 'D2', code: 'R13.10' }],
      reference: { text: 'The code on this line is an ICD-10-CM code, not a CPT code.' } },
  ];
  enc.diagnoses = [dx('D1', 'A', 'K29.70', 'Gastritis, unspecified, without bleeding'), dx('D2', 'B', 'R13.10', 'Dysphagia, unspecified')];
  enc.questions = [
    { id: 'q1', text: 'How long was the anesthesia?', codes: ['00731'], ...lines(['L2']),
      found: { id: FOUND_ID, state: 'found', reading: 'The anesthesia lasted 18 minutes.', quotes: [passage('Anesthesia time: 18 minutes.')], options: [] } },
    { id: 'q2', text: 'Were the biopsies from the antrum or the body?', codes: [], ...lines([]),
      found: { id: CONFLICT_ID, state: 'conflicting', reading: null, quotes: [passage('Biopsies: antrum.'), passage('Biopsies: gastric body.')],
        options: [choice('Biopsies: antrum.'), choice('Biopsies: gastric body.')] } },
    { id: 'q3', text: 'Was the preparation adequate?', codes: [], ...lines([]),
      found: { id: NOT_FOUND_ID, state: 'not_found', reading: null, quotes: [], options: [] } },
  ];
  enc.answers = [{ question: 'Who gave the sedation?', answer: '', by: 'CPT Studio', at: '2026-11-20T10:04:00Z', kind: 'found', id: EARLIER_ID,
    quotes: [passage('Sedation by the anesthesia service.')], reading: 'The anesthesia service gave it.', withdrawn: null, can_change: true }];
  enc.round = { ...enc.round, automatic: false };
  enc.service_date_corrected = null;
  enc.can_correct_date = true;
  return enc;
}

// The page as it draws a release-3 encounter (app.js, R3-16): domOf's parts, then the diagnoses' section and quotes,
// each code row's pointer lines and ICD-10-CM fact, each question's found answer, the earlier answers, the date panel
// and the banner.
function domOf3(enc) {
  const dom = domOf(enc);
  const pointer = item => (item.code ? `${item.letter || item.line} ${item.code}` : `${item.line} names no diagnosis`);
  dom.codes.forEach((row, index) => {
    const code = enc.codes[index];
    row.pointers = [...(code.diagnoses?.length ? [`Diagnoses: ${code.diagnoses.map(pointer).join(' · ')}`] : []),
      ...(code.second_check_diagnoses?.length ? [`Second check suggests: ${code.second_check_diagnoses.map(pointer).join(' · ')}`] : [])];
    row.hints = code.reference ? [code.reference.text] : [];
  });
  const diagnoses = enc.diagnoses || [];
  dom.diagnoses = diagnoses.length ? { heading: 'Diagnoses (ICD-10-CM)', rows: diagnoses.map(item => ({
    line: item.line, code: item.code, status: item.status, number: `${item.letter ? `${item.letter} ` : ''}${item.code}`,
    units: item.title, modifiers: null, badge: { status: item.status, text: item.decision ? 'Approved' : item.status_label },
    reason: item.reason, check: `Second check: ${item.second_check.reason}`, note: item.reference.text, quotes: true, pointers: [],
    hints: [], buttons: item.allowed_actions.map(action => ({ decision: action, code: item.code, line: item.line })) })) } : null;
  dom.quotes = [...dom.quotes, ...diagnoses.flatMap(item => item.quotes.map(quote => ({ code: item.code, page: quote.page === null ? '' : String(quote.page) })))];
  if (dom.questions) {
    dom.questions.rows = enc.questions.map(question => {
      const found = question.found;
      const options = found?.state === 'conflicting' && found.options.length >= 2;
      return { id: question.id, text: `${question.text} Your answer`, textarea: !options, draft: options ? null : '',
        found: { box: Boolean(found) && found.state !== 'not_found',
          label: found?.state === 'found' ? 'Found in the document' : found?.state === 'conflicting' ? 'The document says different things:' : '',
          none: found?.state === 'not_found' ? 'Not found in the document.' : '',
          reading: found?.reading ? `The coding review read this as: ${found.reading}` : '',
          passages: found ? (options ? found.options.length : found.quotes.length) : 0, chosen: '',
          picks: found?.state === 'found' ? [{ pick: 'use', pressed: 'false' }, { pick: 'reject', pressed: 'false' }] : [],
          choices: options ? [...found.options.map((_, at) => ({ value: `option:${at}`, checked: false })),
            { value: 'Not documented', checked: false }, { value: 'other', checked: false }] : [] } };
    });
  }
  dom.answers = (enc.answers || []).map(item => ({ question: item.question,
    label: item.kind === 'found' ? 'Found in the document' : item.kind === 'chosen' ? 'Chosen between passages that say different things' : '',
    reading: item.reading ? `The coding review read this as: ${item.reading}` : '',
    withdrawn: item.withdrawn ? 'Withdrawn by CPT Studio on Nov 21, 2026. Answer this question yourself.' : '',
    passages: (item.quotes || []).length, change: item.can_change ? item.id : null, reject: item.can_change && !item.withdrawn ? item.id : null }));
  dom.date = { text: enc.service_date_corrected
    ? `Date of service corrected by ${enc.service_date_corrected.by} on Nov 21, 2026: Oct 13, 2026 (entered at upload: Oct 14, 2026).` : '',
  correct: enc.can_correct_date === true };
  dom.banner = null;
  return dom;
}

test('release 3 (D-X-76): parseArgs reads the answers-file mode, held answers, the change of a found answer and the export mode', () => {
  const id = '0b7c8f8e-1d2a-4e5b-9c3d-2f1e0a9b8c7d';
  assert.equal(walk.parseArgs(REQUIRED).mode, 'upload');
  const file = walk.parseArgs([...REQUIRED, '--encounter', id, '--answers', 'a.json', '--change-found']);
  assert.deepEqual([file.mode, file.encounter, file.answers, file.changeFound, file.holdAnswers], ['answers-file', id, 'a.json', true, false]);
  assert.equal(walk.parseArgs([...REQUIRED, '--hold-answers']).holdAnswers, true);
  const exported = walk.parseArgs(['--practice-export', 'export', '--evidence', 'e.json', '--out', 'o', '--scan-evidence', 's.json', '--docs', 'd']);
  assert.deepEqual([exported.mode, exported.practiceExport, exported.evidence, exported.scanEvidence, exported.docs],
    ['practice-export', 'export', 'e.json', 's.json', 'd']);
  const refused = [
    [[...REQUIRED, '--answers', 'a.json'], /--answers and --encounter go together/],
    [[...REQUIRED, '--encounter', id], /--answers and --encounter go together/],
    [[...REQUIRED, '--encounter', 'gi-02', '--answers', 'a.json'], /--encounter must be an encounter id/],
    [[...REQUIRED, '--encounter', id, '--answers', 'a.json', '--hold-answers'], /give one or the other/],
    [[...REQUIRED, '--evidence', 'e.json'], /--evidence is read with --practice-export only/],
    [[...REQUIRED, '--scan-evidence', 's.json'], /--scan-evidence is read with --practice-export only/],
    [['--practice-export', 'x', '--out', 'o'], /missing --evidence/],
    [['--practice-export', 'x', '--evidence', 'e.json'], /missing --out/],
    [['--practice-export', 'x', '--evidence', 'e.json', '--out', 'o', '--base-url', BASE], /--base-url is not read with --practice-export/],
    [['--practice-export', 'x', '--evidence', 'e.json', '--out', 'o', '--credentials', 'c.json'], /--credentials is not read with --practice-export/],
  ];
  for (const [argv, said] of refused) {
    assert.throws(() => walk.parseArgs(argv), error => error instanceof walk.UsageError && said.test(error.message), argv.join(' '));
  }
});

test('release 3 (D-X-76; decisions-2 Q9): an answers file is held to its schema, and refused by ids and places only', () => {
  const id = '0b7c8f8e-1d2a-4e5b-9c3d-2f1e0a9b8c7d';
  const good = { schema: walk.ANSWERS_SCHEMA, encounter: id, round: 1, answers: [{ question_id: 'qa', text: 'Pathology is pending.' }],
    use_all_found: true, service_date: '2026-10-01' };
  assert.deepEqual(walk.answersFileProblems(good, id), []);
  assert.deepEqual(walk.answersFileProblems({ ...good, service_date: null }, id), []);
  const cases = [
    [{ ...good, schema: 'other' }, /schema/], [{ ...good, encounter: 'another' }, /another encounter/], [{ ...good, round: 0 }, /round/],
    [{ ...good, answers: {} }, /not a list/], [{ ...good, answers: [{ text: 'x' }] }, /names no question_id/],
    [{ ...good, answers: [good.answers[0], good.answers[0]] }, /already answered/],
    [{ ...good, answers: [{ question_id: 'qa', text: '  ' }] }, /no text/],
    [{ ...good, answers: [{ question_id: 'qa', text: 'x'.repeat(2001) }] }, /no text of at most 2000/],
    [{ ...good, use_all_found: 'yes' }, /use_all_found/], [{ ...good, service_date: '2026-02-30' }, /service_date/], [[], /not a JSON object/],
  ];
  for (const [value, said] of cases) {
    const problems = walk.answersFileProblems(value, id);
    assert.ok(problems.some(problem => said.test(problem)), `${said}: ${problems}`);
    assert.ok(!problems.join(' ').includes('Pathology'), 'an answer\'s words are never said');
  }
  const dir = scratch();
  const file = privateFile(dir, 'answers.json', good);
  assert.deepEqual(walk.readAnswersFile(file, id), good);
  assert.throws(() => walk.readAnswersFile(privateFile(dir, 'bad.json', '{not json'), id), walk.UsageError);
  assert.throws(() => walk.readAnswersFile(file, '00000000-0000-4000-8000-000000000000'), /another encounter/);
});

test('release 3 in the JSON (R3-15; D-X-74): diagnoses lettered A to L, pointers by letter and code, found answers in their states, earlier answers of their kinds', () => {
  assert.deepEqual(failed(walk.release3JsonChecks(release3Encounter())), []);
  assert.deepEqual(failed(walk.release3JsonChecks(encounter())), []);  // flags off: nothing to hold
  const cases = [
    [['json.diagnoses'], e => { e.diagnoses[1].letter = 'C'; e.codes[0].diagnoses[1].letter = 'C'; e.codes[1].second_check_diagnoses[0].letter = 'C'; }],
    [['json.diagnoses'], e => { e.diagnoses[0].line = 'L3'; e.codes[0].diagnoses[0].line = 'L3'; }],
    [['json.diagnoses'], e => { e.diagnoses[0].allowed_actions = []; }],
    [['json.diagnoses'], e => { e.diagnoses[0].code = 'K29.70XXXA1'; e.codes[0].diagnoses[0].code = 'K29.70XXXA1'; }],
    [['json.diagnoses', 'json.pointers'], e => { e.diagnoses[1].line = 'D1'; }],
    [['json.pointers'], e => { e.codes[0].diagnoses[1].letter = 'A'; }],
    [['json.pointers'], e => { e.codes[1].diagnoses[0].letter = 'Z'; }],
    [['json.pointers'], e => { e.codes[1].second_check_diagnoses = structuredClone(e.codes[1].diagnoses); }],
    [['json.found'], e => { e.questions[0].found.quotes = []; }],
    [['json.found'], e => { e.questions[2].found.reading = 'Adequate.'; }],
    [['json.found'], e => { e.questions[1].found.options[0].choice = 'Biopsies: antrum.'; }],
    [['json.found'], e => { e.questions[1].found.options.pop(); }],
    [['json.found'], e => { e.questions[0].found.state = 'guessed'; }],
    [['json.answers'], e => { e.answers[0].answer = 'The anesthesia service.'; }],
    [['json.answers'], e => { e.answers[0].kind = 'chosen'; }],
    [['json.answers'], e => { e.answers[0].kind = 'other'; }],
  ];
  cases.forEach(([ids, mutate], index) => {
    const enc = release3Encounter();
    mutate(enc);
    assert.deepEqual(failed(walk.release3JsonChecks(enc)), ids, `case ${index + 1}`);
  });
  // a diagnosis from the 13th has no letter
  const many = release3Encounter();
  many.diagnoses = Array.from({ length: 13 }, (_, k) => dx(`D${k + 1}`, k < 12 ? 'ABCDEFGHIJKL'[k] : null, `K29.7${k % 10}`, 'Gastritis'));
  many.codes.forEach(code => { code.diagnoses = []; code.second_check_diagnoses = null; });
  assert.deepEqual(failed(walk.release3JsonChecks(many)), []);
  many.diagnoses[12].letter = 'M';
  assert.deepEqual(failed(walk.release3JsonChecks(many)), ['json.diagnoses']);
  // decisions-3 (U-Q1 revised; decisions-4 U-Q2): a done round's diagnoses are decided by its own ICD-10 mode, so with
  // the live setting off (no date to correct) each still offers the reviewer exactly what its status and decision allow -
  // its undo once decided; decisions-2's read-only round (every diagnosis offering nothing) is withdrawn and fails
  const settingOff = () => Object.assign(release3Encounter(), { can_correct_date: false });
  assert.deepEqual(failed(walk.release3JsonChecks(settingOff())), []);
  const decided = settingOff();
  Object.assign(decided.diagnoses[0], { decision: { action: 'approve' }, allowed_actions: ['revoke'] });
  assert.deepEqual(failed(walk.release3JsonChecks(decided)), []);
  const offCases = [
    ['every diagnosis offering nothing (decisions-2\'s read-only round)', e => e.diagnoses.forEach(item => { item.allowed_actions = []; })],
    ['one diagnosis offering nothing', e => { e.diagnoses[1].allowed_actions = []; }],
    ['one diagnosis offering a part of its actions', e => { e.diagnoses[0].allowed_actions = ['approve']; }],
    ['a decided diagnosis offering no undo', e => { Object.assign(e.diagnoses[0], { decision: { action: 'approve' }, allowed_actions: [] }); }],
  ];
  for (const [said, mutate] of offCases) {
    const enc = settingOff();
    mutate(enc);
    assert.deepEqual(failed(walk.release3JsonChecks(enc)), ['json.diagnoses'], `the setting off: ${said}`);
  }
  // the fixed rendering of a chosen passage: its page only where it has one
  assert.equal(walk.choiceOf({ text: 'Biopsies: antrum.', page: 2 }), 'The document says: «Biopsies: antrum.» (page 2)');
  assert.equal(walk.choiceOf({ text: 'Biopsies: antrum.', page: null }), 'The document says: «Biopsies: antrum.»');
});

test('release 3 on the page (R3-16; D-X-74, D-X-76): the diagnoses outside the codes list, the pointers, found answers with nothing picked, the earlier answers, the date and the banner', () => {
  const enc = release3Encounter();
  assert.deepEqual(failed(walk.domChecks(enc, domOf3(enc), BASE)), []);
  const mutations = [
    ['dom.diagnoses', dom => { dom.diagnoses.rows.reverse(); }],
    ['dom.diagnoses', dom => { dom.diagnoses = null; }],
    ['dom.diagnoses.cells', dom => { dom.diagnoses.rows[0].note = ''; }],
    ['dom.diagnoses.cells', dom => { dom.diagnoses.rows[1].number = 'R13.10'; }],
    ['dom.diagnoses.cells', dom => { dom.diagnoses.rows[1].buttons.pop(); }],
    ['dom.diagnoses.cells', dom => { dom.diagnoses.rows[0].units = ''; }],
    ['dom.pointers', dom => { dom.codes[0].pointers = ['Diagnoses: A K29.70']; }],
    ['dom.pointers', dom => { dom.codes[1].pointers.pop(); }],
    ['dom.pointers', dom => { dom.codes[1].hints = []; }],
    ['dom.found', dom => { dom.questions.rows[0].found.picks[0].pressed = 'true'; }],
    ['dom.found', dom => { dom.questions.rows[0].found.reading = 'Anesthesia time: 18 minutes.'; }],
    ['dom.found', dom => { dom.questions.rows[0].draft = 'The anesthesia lasted 18 minutes.'; }],
    ['dom.found', dom => { dom.questions.rows[1].found.choices[2].checked = true; }],
    ['dom.found', dom => { dom.questions.rows[1].found.choices.pop(); }],
    ['dom.found', dom => { dom.questions.rows[2].found.none = ''; }],
    ['dom.answers', dom => { dom.answers[0].change = null; }],
    ['dom.answers', dom => { dom.answers[0].label = ''; }],
    ['dom.answers', dom => { dom.answers.pop(); }],
    ['dom.date', dom => { dom.date.correct = false; }],
    ['dom.banner', dom => { dom.banner = 'This coding review used 1 answer found in the document. You can change any of them below.'; }],
    ['dom.quotes', dom => { dom.quotes.pop(); }],
  ];
  mutations.forEach(([id, mutate], index) => {
    const dom = domOf3(enc);
    mutate(dom);
    assert.deepEqual(failed(walk.domChecks(enc, dom, BASE)), [id], `${id} (case ${index + 1})`);
  });
  // a diagnosis row drawn inside ol#codesList stalls the walk's wait and is a failure of its own
  const inside = domOf3(enc);
  inside.codes.push({ ...inside.diagnoses.rows[0] });
  assert.ok(failed(walk.domChecks(enc, inside, BASE)).includes('dom.diagnoses'));
  // a conflict offered as options has no box before "Other"
  const boxed = domOf3(enc);
  boxed.questions.rows[1].textarea = true;
  assert.deepEqual(failed(walk.domChecks(enc, boxed, BASE)), ['dom.questions']);
  // the automatic round: its banner names the round's own count of the answers it was coded with (round.found_used, a
  // withdrawn one included - lane U's 0c0e52243); a withdrawn one says so and keeps Change alone
  const automatic = release3Encounter();
  automatic.round.automatic = true;
  if (FOUND_USED) automatic.round.found_used = 2;
  automatic.answers.push({ ...automatic.answers[0], id: WITHDRAWN_ID, question: 'Was the upper endoscopy performed?', withdrawn: '2026-11-21T09:00:00Z' });
  const drawn = domOf3(automatic);
  drawn.banner = 'This coding review used 2 answers found in the document. You can change any of them below.';
  assert.deepEqual(failed(walk.domChecks(automatic, drawn, BASE)), FOUND_USED ? [] : ['dom.banner']);
  // the answers still in force (1) are not the round's count: a banner saying them is a failure of its own
  const inForce = structuredClone(drawn);
  inForce.banner = 'This coding review used 1 answer found in the document. You can change any of them below.';
  assert.deepEqual(failed(walk.domChecks(automatic, inForce, BASE)), ['dom.banner']);
  // a round that used none shows no banner, automatic or not
  const none = structuredClone(automatic);
  if (FOUND_USED) none.round.found_used = 0;
  assert.deepEqual(failed(walk.domChecks(none, drawn, BASE)), ['dom.banner']);
  assert.deepEqual(failed(walk.domChecks(none, domOf3(none), BASE)), []);
  drawn.answers[1].reject = drawn.answers[1].change;
  assert.deepEqual(failed(walk.domChecks(automatic, drawn, BASE)), FOUND_USED ? ['dom.answers'] : ['dom.answers', 'dom.banner']);
  // a corrected date is shown with who corrected it
  const corrected = release3Encounter();
  corrected.service_date_corrected = { date: '2026-10-13', by: 'Reviewer', at: '2026-11-21T09:00:00Z' };
  const said = domOf3(corrected);
  assert.deepEqual(failed(walk.domChecks(corrected, said, BASE)), []);
  said.date.text = 'Date of service: Oct 13, 2026.';
  assert.deepEqual(failed(walk.domChecks(corrected, said, BASE)), ['dom.date']);
  // the walk's reading of the page sets the diagnoses' passages aside as the document's, after the codes'
  assert.deepEqual(walk.servedQuotes(enc).map(item => item.code), ['43239', 'K29.70', 'R13.10']);
});

test('release 3 (D-X-76): the answer step is checked where the page drew it, its title and its step in the one phrase', () => {
  const drawn = { page_phase: 'answering', title: walk.ANSWERING_STEP,
    steps: walk.ANSWERING_STEPS.map(([step, state]) => ({ step, state, label: step === 'answering' ? walk.ANSWERING_STEP : step })) };
  const status = (seen, phases) => walk.answeringChecks(seen, phases).map(item => item.status);
  assert.deepEqual(status(drawn, ['reading', 'checking', 'answering', 'done']), ['pass']);
  assert.deepEqual(status(null, ['reading', 'checking', 'done']), ['skip']);  // no poll met it: said, never a pass
  assert.deepEqual(status(null, ['answering', 'done']), ['fail']);
  assert.deepEqual(status({ error: 'page.goto: Timeout 30000ms exceeded' }, ['answering', 'done']), ['fail']);
  assert.deepEqual(status({ ...drawn, page_phase: 'done' }, ['answering']), ['skip']);
  for (const broken of [
    { ...drawn, title: 'Checking the codes a second time' },
    { ...drawn, steps: drawn.steps.slice(0, 3) },
    { ...drawn, steps: drawn.steps.map(step => (step.step === 'answering' ? { ...step, label: 'Answering' } : step)) },
    { ...drawn, steps: drawn.steps.map(step => (step.step === 'answering' ? { ...step, state: 'done' } : step)) },
  ]) {
    assert.deepEqual(status(broken, ['answering']), ['fail'], JSON.stringify(broken));
  }
});

test('release 3 (R3-9; D-X-76): a diagnosis is approved with the diagnosis acknowledgement, and decides that diagnosis only', () => {
  const enc = release3Encounter();
  const item = walk.readyDiagnosis(enc);
  assert.equal(item.line, 'D1');
  assert.equal(walk.readyDiagnosis(encounter()), null);
  const body = { round: 1, line: 'D1', code: 'K29.70', action: 'approve', acknowledgement: DX_ACK, note: 'agent-executed synthetic review (walk)' };
  assert.deepEqual(walk.decisionRequestProblems(body, enc, item, DX_ACK), []);
  assert.match(walk.decisionRequestProblems({ ...body, acknowledgement: ACK }, enc, item, DX_ACK).join(), /acknowledgement/);
  assert.match(walk.decisionRequestProblems({ ...body, line: 'L1' }, enc, item, DX_ACK).join(), /line/);
  const after = release3Encounter();
  after.diagnoses[0] = { ...after.diagnoses[0], decision: decision({ action: 'approve', by: 'R', at: '2026-11-20T10:06:00Z', note: '' }), allowed_actions: ['revoke'] };
  assert.deepEqual(walk.diagnosisApprovalProblems(enc, after, item), []);
  const spread = structuredClone(after);
  spread.diagnoses[1].decision = decision({ action: 'reject', by: 'R', at: '2026-11-20T10:06:00Z', note: '' });
  assert.match(walk.diagnosisApprovalProblems(enc, spread, item).join(), /D2/);
  const coded = structuredClone(after);
  coded.codes[0].decision = decision({ action: 'approve', by: 'R', at: '2026-11-20T10:06:00Z', note: '' });
  assert.match(walk.diagnosisApprovalProblems(enc, coded, item).join(), /43239/);
  const later = structuredClone(after);
  later.round.number = 2;
  assert.match(walk.diagnosisApprovalProblems(enc, later, item).join(), /round 2 after round 1/);
  assert.match(walk.diagnosisApprovalProblems(enc, enc, item).join(), /decision null/);
  // its undo: the diagnosis open again with what its status allows (a code too long to decide offers nothing, D-F-51)
  assert.deepEqual(walk.undoProblems(after, enc, after.diagnoses[0], 'diagnoses'), []);
  assert.match(walk.undoProblems(after, after, after.diagnoses[0], 'diagnoses').join(), /still stands/);
  assert.deepEqual(walk.expectedDiagnosisActions({ line: 'D1', code: 'K29.70', status: 'ready' }), ['approve', 'reject']);
  assert.deepEqual(walk.expectedDiagnosisActions({ line: 'D1', code: 'K29.70XXXXA', status: 'ready' }), []);
  assert.deepEqual(walk.expectedDiagnosisActions({ line: 'D1', code: 'K29.70', status: 'needs_answer' }), []);
  assert.deepEqual(walk.expectedDiagnosisActions({ line: 'E1', code: 'K29.70', decision: { action: 'approve' } }), ['revoke']);
  // the walk approves a diagnosis in its own section, never among the code rows
  const source = fs.readFileSync(path.join(__dirname, 'walk.cjs'), 'utf8');
  assert.ok(source.includes('return approve(page, ctx, enc, item, DIAGNOSES_SECTION);'));
});

// The model-words repair after its own refutation (the lead's D1212 (b)): a diagnosis whose code the vendor-name filter
// rewrote carries decidable, the contract's one optional key - held to its node when served, never required - and its
// actions follow its STORED code, which that key says (D1171's decide-F2: the walk read the length of the code shown)
test("the model-words repair (D1212 (b)): decidable is a diagnosis's optional key, and its actions follow the stored code it names", () => {
  const dx = (code, extra = {}) => ({ line: 'D1', letter: 'A', code, title: null, status: 'ready', status_label: 'Ready for approval',
    reason: 'Stated.', second_check: { agrees: true, reason: 'Agreed.' }, question: null, quotes: [],
    reference: { state: 'not_a_shape', text: 'Written as the system: not an ICD-10-CM code shape.', checked_on_read: false },
    decision: null, allowed_actions: ['approve', 'reject'], page_note: null, ...extra });
  assert.deepEqual(walk.shapeProblems(dx('K63.5'), { ref: 'diagnosis' }), []);
  assert.deepEqual(walk.shapeProblems(dx('The system', { decidable: true }), { ref: 'diagnosis' }), []);
  assert.deepEqual(walk.shapeProblems(dx('The system', { decidable: false, allowed_actions: [] }), { ref: 'diagnosis' }), []);
  assert.deepEqual(walk.shapeProblems(dx('The system', { decidable: 'yes' }), { ref: 'diagnosis' }), ['$.decidable: string where the contract has boolean']);
  assert.deepEqual(walk.shapeProblems(dx('The system', { decidable: null }), { ref: 'diagnosis' }), ['$.decidable: null where the contract has boolean']);
  assert.deepEqual(walk.shapeProblems(dx('The system', { stored_code: 'x' }), { ref: 'diagnosis' }), ['$.stored_code: not in the customer contract']);
  // decide-F2: a row the filter rewrote is offered what its stored code allows; every other row, what the code shown allows
  assert.deepEqual(walk.expectedDiagnosisActions(dx('The system', { decidable: true })), ['approve', 'reject']);
  assert.deepEqual(walk.expectedDiagnosisActions(dx('K63.5', { decidable: false })), []);
  assert.deepEqual(walk.expectedDiagnosisActions(dx('The system')), []);
  assert.deepEqual(walk.expectedDiagnosisActions(dx('K63.5')), ['approve', 'reject']);
  assert.deepEqual(walk.expectedDiagnosisActions(dx('The system', { decidable: true, line: 'L1' })), []);
  assert.deepEqual(walk.expectedDiagnosisActions(dx('The system', { decidable: true, status: 'needs_answer' })), []);
});

test('release 3 (D-X-76; decisions-2 Q9): the answers file goes in one send - every found answer used, the file\'s answers typed, the corrected date - and its round lists them', () => {
  const enc = release3Encounter();
  const file = { schema: walk.ANSWERS_SCHEMA, encounter: enc.id, round: 1, use_all_found: true, service_date: '2026-10-13',
    answers: [{ question_id: 'q1', text: 'Twenty minutes.' }, { question_id: 'q2', text: 'The antrum only.' }, { question_id: 'q3', text: 'Adequate.' }] };
  const done = { used: ['q1'], use_all: false, typed: ['q2', 'q3'], skipped: [{ question: 'q1', why: 'its found answer is used' }], date: true };
  const body = { answers: [{ question_id: 'q2', text: 'The antrum only.' }, { question_id: 'q3', text: 'Adequate.' }],
    found: [{ found_answer: FOUND_ID, use: true }], service_date: '2026-10-13' };
  assert.deepEqual(walk.answersFileRequestProblems(body, enc, file, done), []);
  const broken = [
    [{ ...body, found: [{ found_answer: FOUND_ID, use: false }] }, /not right/],
    [{ ...body, found: [] }, /0 found answer\(s\) named for the 1/],
    [{ ...body, answers: [body.answers[0]] }, /the answer sent for q3/],
    [{ ...body, answers: [...body.answers, { question_id: 'q1', text: 'x' }] }, /3 typed answer\(s\) sent/],
    [{ ...body, answers: [{ ...body.answers[0], chosen_from: CONFLICT_ID }, body.answers[1]] }, /the answer sent for q2/],
    [{ ...body, service_date: undefined }, /corrected date was not sent/],
    [{ ...body, changes: [] }, /a change was sent/],
  ];
  for (const [value, said] of broken) assert.match(walk.answersFileRequestProblems(value, enc, file, done).join('; '), said);
  assert.match(walk.answersFileRequestProblems(body, enc, { ...file, service_date: null }, { ...done, date: false }).join(), /a date was sent/);
  assert.deepEqual(walk.answersFileRequestProblems(null, enc, file, done), ['the page posted no JSON object']);
  const practice = (question, answer) => ({ question, answer, by: 'Reviewer', at: '2026-11-21T09:00:00Z', kind: 'practice',
    id: crypto.randomUUID(), quotes: [], reading: null, withdrawn: null, can_change: false });
  const after = structuredClone(enc);
  after.round = { number: 2, trigger: 'answers', finished_at: '2026-11-21T09:05:00Z', ...R3_ROUND() };
  after.questions = [];
  after.answers = [...enc.answers, practice('Were the biopsies from the antrum or the body?', 'The antrum only.'),
    practice('Was the preparation adequate?', 'Adequate.'),
    { ...enc.answers[0], question: 'How long was the anesthesia?', id: FOUND_ID, quotes: enc.questions[0].found.quotes, reading: enc.questions[0].found.reading }];
  after.service_date_corrected = { date: '2026-10-13', by: 'Reviewer', at: '2026-11-21T09:00:00Z' };
  assert.deepEqual(walk.answersFileRoundProblems(enc, after, file, done), []);
  const round = structuredClone(after);
  round.round.number = 1;
  assert.match(walk.answersFileRoundProblems(enc, round, file, done).join(), /round 1/);
  const typed = structuredClone(after);
  typed.answers.splice(2, 1);
  assert.match(walk.answersFileRoundProblems(enc, typed, file, done).join(), /the answer to q3 is not listed/);
  const used = structuredClone(after);
  used.answers.pop();
  assert.match(walk.answersFileRoundProblems(enc, used, file, done).join(), /the found answer of q1 is not listed as used/);
  const dated = structuredClone(after);
  dated.service_date_corrected = null;
  assert.match(walk.answersFileRoundProblems(enc, dated, file, done).join(), /corrected date of service is not served/);
  const moved = structuredClone(after);
  moved.context.service_date = '2026-10-13';
  assert.match(walk.answersFileRoundProblems(enc, moved, file, done).join(), /the date entered at upload changed/);
});

test('release 3 (A5; R3-14): the change of one found answer - one change in the walk\'s words, the found answer gone and his words in its place', () => {
  const enc = release3Encounter();
  const item = walk.foundToChange(enc);
  assert.equal(item.id, EARLIER_ID);
  const both = release3Encounter();
  both.answers.unshift({ ...both.answers[0], id: WITHDRAWN_ID, withdrawn: '2026-11-21T09:00:00Z' });
  assert.equal(walk.foundToChange(both).id, EARLIER_ID);  // the one in force before the withdrawn one
  both.answers.pop();
  assert.equal(walk.foundToChange(both).id, WITHDRAWN_ID);  // a withdrawn one keeps Change (R3-14)
  both.answers[0].can_change = false;
  assert.equal(walk.foundToChange(both), null);
  const body = { answers: [], changes: [{ found_answer: EARLIER_ID, text: walk.WALK_CHANGE }] };
  assert.deepEqual(walk.changeRequestProblems(body, item), []);
  for (const [value, said] of [
    [{ ...body, changes: [{ found_answer: EARLIER_ID, text: 'Other words.' }] }, /not the one found answer in the walk's words/],
    [{ ...body, changes: [...body.changes, { found_answer: FOUND_ID, text: walk.WALK_CHANGE }] }, /2 change\(s\) sent/],
    [{ ...body, answers: [{ question_id: 'q1', text: 'x' }] }, /typed answers were sent/],
    [{ ...body, found: [{ found_answer: FOUND_ID, use: true }] }, /used or rejected beside the change/],
    [{ ...body, service_date: '2026-10-13' }, /a date was sent/],
  ]) assert.match(walk.changeRequestProblems(value, item).join(), said);
  const after = structuredClone(enc);
  after.answers = [{ question: item.question, answer: walk.WALK_CHANGE, by: 'Reviewer', at: '2026-11-21T09:00:00Z', kind: 'practice',
    id: crypto.randomUUID(), quotes: [], reading: null, withdrawn: null, can_change: false }];
  assert.deepEqual(walk.changeRecordProblems(after, item), []);
  assert.match(walk.changeRecordProblems(enc, item).join(), /still listed/);
  const missing = structuredClone(after);
  missing.answers[0].answer = 'Another answer.';
  assert.match(walk.changeRecordProblems(missing, item).join(), /not listed as the answer/);
  // A5 whole: sent, saved, its new round, the record and the History's sentence
  const record = { checks: ['change.request', 'change.saved', 'change.new_round', 'change.recorded', 'change.activity'].map(id => ({ id, status: 'pass', reason: '' })) };
  assert.equal(walk.a5Of(record), true);
  record.checks[2].status = 'fail';
  assert.equal(walk.a5Of(record), false);
  record.checks.splice(2, 1);
  assert.equal(walk.a5Of(record), false);
  // the uploads A5 is shown on (lane M repair round 2): only a document whose change was seen whole, by its encounter id
  const changed = crypto.randomUUID();
  const documents = [{ encounter_id: changed, found_change: { changed: true } }, { encounter_id: crypto.randomUUID(), found_change: { changed: false } },
    { encounter_id: crypto.randomUUID(), found_change: null }, { encounter_id: 'not-an-encounter', found_change: { changed: true } },
    { encounter_id: null, found_change: { changed: true } }, { encounter_id: crypto.randomUUID(), found_change: { changed: 'yes' } }];
  assert.deepEqual(walk.a5Encounters({ documents }), [changed]);
  assert.deepEqual([walk.a5Encounters({}), walk.a5Encounters(null)], [[], []]);
  // the change is made only where it is asked: a live check or a gate document never changes a found answer
  const source = fs.readFileSync(path.join(__dirname, 'walk.cjs'), 'utf8');
  const step = source.slice(source.indexOf("await step('change', async () => {"), source.indexOf("await step('approve', async () => {"));
  assert.ok(step.startsWith("await step('change', async () => {\n      if (!opts.changeFound) return;\n"), step.slice(0, 120));
});

// A zip as Python's zipfile writes one (studio/record_bundle.bundle): stored or deflated entries, each with its CRC.
function crc32(data) {
  let crc = 0xffffffff;
  for (const byte of data) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit += 1) crc = (crc >>> 1) ^ (0xedb88320 & -(crc & 1));
  }
  return (crc ^ 0xffffffff) >>> 0;
}
function zipOf(files) {
  const parts = [];
  const directory = [];
  let offset = 0;
  for (const { name, data, deflate = false, flags = 0, method = null } of files) {
    const raw = Buffer.from(data);
    const packed = deflate ? zlib.deflateRawSync(raw) : raw;
    const named = Buffer.from(name, 'utf8');
    const kind = method ?? (deflate ? 8 : 0);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0);
    local.writeUInt16LE(20, 4);
    local.writeUInt16LE(flags, 6);
    local.writeUInt16LE(kind, 8);
    local.writeUInt32LE(crc32(raw), 14);
    local.writeUInt32LE(packed.length, 18);
    local.writeUInt32LE(raw.length, 22);
    local.writeUInt16LE(named.length, 26);
    const central = Buffer.alloc(46);
    central.writeUInt32LE(0x02014b50, 0);
    central.writeUInt16LE(20, 4);
    central.writeUInt16LE(20, 6);
    central.writeUInt16LE(flags, 8);
    central.writeUInt16LE(kind, 10);
    central.writeUInt32LE(crc32(raw), 16);
    central.writeUInt32LE(packed.length, 20);
    central.writeUInt32LE(raw.length, 24);
    central.writeUInt16LE(named.length, 28);
    central.writeUInt32LE(offset, 42);
    parts.push(local, named, packed);
    directory.push(central, named);
    offset += 30 + named.length + packed.length;
  }
  const listed = Buffer.concat(directory);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0);
  end.writeUInt16LE(files.length, 8);
  end.writeUInt16LE(files.length, 10);
  end.writeUInt32LE(listed.length, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...parts, listed, end]);
}

// record.json as studio/record_bundle.record_json writes it: the document block, then each round with its diagnoses.
function recordOf(enc, rounds = null) {
  return { format: walk.BUNDLE_FORMAT, notice: AMA_LINE, generated_at: '2026-11-21T09:00:00Z', document: enc,
    rounds: rounds ?? [{ number: enc.round.number, diagnoses: (enc.diagnoses || []).map(item => ({ line: item.line, code: item.code, status: item.status })) }] };
}

test('record.json is read from the bundle the server zips (I7; D-X-76): held to the contract and to the page, its round holding the diagnoses, scanned', () => {
  // release 3.1 (R4-7): NOTICE.txt beside record.json - the AMA's line and a line break - named in manifest.json
  const bundleOf = (record, { recordSha = null, notice = `${AMA_LINE}\n`, noticeSha = null } = {}) => {
    const data = Buffer.from(`${JSON.stringify(record, null, 1)}\n`);
    const noticed = notice === null ? [] : [{ path: 'NOTICE.txt', bytes: Buffer.byteLength(notice), sha256: noticeSha || sha(notice) }];
    const manifest = { format: walk.BUNDLE_FORMAT, document: record.document.id, generated_at: record.generated_at,
      files: [{ path: 'original/gi-02.txt', bytes: 9, sha256: sha('SYNTHETIC') }, { path: 'record.json', bytes: data.length, sha256: recordSha || sha(data) },
        ...noticed] };
    return zipOf([{ name: 'original/gi-02.txt', data: 'SYNTHETIC' }, { name: 'record.json', data, deflate: true },
      ...(notice === null ? [] : [{ name: 'NOTICE.txt', data: notice, deflate: true }]),
      { name: 'manifest.json', data: JSON.stringify(manifest), deflate: true }]);
  };
  const made = (bytes, overrides = {}) => ({ status: 200, bytes, headers: { 'content-type': 'application/zip',
    'content-disposition': `attachment; filename="cpt-studio-${WALKED_ID}.zip"` }, ...overrides });
  const run = (answer, enc, hits = []) => failed(walk.bundleChecks(answer, enc, { scan: walk.scanContext({}) }, hits));
  // release 2's encounter (flags off): every check holds, and nothing is hit
  const plain = encounter();
  const hits = [];
  assert.deepEqual(run(made(bundleOf(recordOf(plain))), plain, hits), []);
  assert.deepEqual(hits, []);
  // release 3: the document block carries the page's diagnoses and answers, the round its diagnoses (the contract on
  // disk decides whether the release-3 document is one: lane U's carries its keys)
  const enc = release3Encounter();
  const contractOnly = RELEASE3 ? [] : ['bundle.record.contract'];
  assert.deepEqual(run(made(bundleOf(recordOf(enc))), enc), contractOnly);
  assert.deepEqual(run(made(bundleOf(recordOf(enc, [{ number: 1 }]))), enc), [...contractOnly, 'bundle.record.round']);
  const other = structuredClone(enc);
  other.diagnoses[0].status = 'needs_review';
  assert.deepEqual(run(made(bundleOf(recordOf(other, recordOf(enc).rounds))), enc), [...contractOnly, 'bundle.record.document']);
  assert.deepEqual(run(made(bundleOf(recordOf(enc), { recordSha: 'f'.repeat(64) })), enc), ['bundle.record', ...contractOnly]);
  // named by the document's id, never its title; a refusal, a document too large for one bundle, a zip cut short
  assert.deepEqual(run(made(bundleOf(recordOf(plain)), { headers: { 'content-type': 'application/zip', 'content-disposition': 'attachment; filename="gi-02.zip"' } }), plain), ['bundle.fetched']);
  assert.deepEqual(run(made(Buffer.alloc(0), { status: 404, headers: { 'content-type': 'application/json' } }), plain), ['bundle.fetched']);
  assert.deepEqual(walk.bundleChecks(made(Buffer.alloc(0), { status: 413 }), plain, { scan: walk.scanContext({}) }, []).map(item => item.status), ['skip']);
  const whole = bundleOf(recordOf(plain));
  assert.deepEqual(run(made(whole.subarray(0, whole.length - 30)), plain), ['bundle.record']);
  // the wording of record.json is scanned, the document's own words set aside
  const loud = recordOf(plain, [{ number: 1, notes: ['Coded by Anthropic.'] }]);
  const loudHits = [];
  run(made(bundleOf(loud)), plain, loudHits);
  assert.ok(loudHits.some(hit => hit.id === 'provider_name'), JSON.stringify(loudHits));
  assert.equal(walk.checkScan('scan.bundle', loudHits, 'record.json')[0].status, 'fail');
  // release 3.1 (R4-7; regress-2): the AMA's line as record.json's notice and NOTICE.txt, named in manifest.json - a
  // bundle as release 3 made it (neither) fails ama.bundle alone, and so does each half missing or in other words
  const { notice: _notice, ...unnoticed } = recordOf(plain);
  for (const [why, bytes] of [['release 3\'s bundle', bundleOf(unnoticed, { notice: null })],
    ['no NOTICE.txt', bundleOf(recordOf(plain), { notice: null })], ['no notice in record.json', bundleOf(unnoticed)],
    ['other words', bundleOf({ ...recordOf(plain), notice: 'CPT is a code set.' }, { notice: 'CPT is a code set.\n' })],
    ['no line break', bundleOf(recordOf(plain), { notice: AMA_LINE })], ['not named', bundleOf(recordOf(plain), { noticeSha: 'e'.repeat(64) })]]) {
    assert.deepEqual(run(made(bytes), plain), ['ama.bundle'], why);
  }
  // the zip's own directory: stored and deflated entries read; an encrypted entry, an unknown method or a bad CRC refused
  assert.deepEqual(walk.readZip(zipOf([{ name: 'a.txt', data: 'stored' }, { name: 'b.txt', data: 'deflated words', deflate: true }]))
    .map(entry => [entry.name, entry.data.toString('utf8')]), [['a.txt', 'stored'], ['b.txt', 'deflated words']]);
  assert.throws(() => walk.readZip(zipOf([{ name: 'a.txt', data: 'x', flags: 1 }])), /encrypted/);
  assert.throws(() => walk.readZip(zipOf([{ name: 'a.txt', data: 'x', method: 12 }])), /compression method 12/);
  assert.throws(() => walk.readZip(Buffer.from('not a zip at all, not even close to one')), /end of central directory/);
  if (typeof zlib.crc32 === 'function') {
    const bad = zipOf([{ name: 'a.txt', data: 'stored words' }]);
    bad[30 + 'a.txt'.length] ^= 0x01;  // one byte of the stored data
    assert.throws(() => walk.readZip(bad), /fails its CRC/);
  }
});

test('release 3 (decisions-3 M-Q2): the walk downloads no bundle on live - the paid test instance and the preview do', async () => {
  // live: the deployed site through nginx (a host off the loopback, or the loopback at its default port) or live's web
  // ports; a base URL that cannot be read is taken for live
  for (const base of ['https://cpt.quillmd.com', BASE, 'https://cpt.quillmd.com:8443', 'http://127.0.0.1', 'https://localhost',
    'http://127.0.0.1:9150', 'http://localhost:9151', 'http://[::1]:9150', 'not a url']) {
    assert.equal(walk.liveSite(base), true, base);
  }
  // not live: a server straight on the loopback at a port of its own - the paid test instance (9940-9949), the preview
  for (const base of ['http://127.0.0.1:9940', 'http://127.0.0.1:9949', 'http://localhost:9170', 'http://[::1]:9750']) {
    assert.equal(walk.liveSite(base), false, base);
  }
  // live's web ports are the evaluation tools' (ops/eval/export_round.py and judge.py): one list, three readers
  assert.deepEqual(walk.LIVE_WEB_PORTS, [9150, 9151]);
  const evalSource = name => fs.readFileSync(path.join(__dirname, 'eval', name), 'utf8');
  assert.match(evalSource('export_round.py'), /^LIVE_WEB_PORTS = frozenset\(\{9150, 9151\}\)$/m);
  assert.match(evalSource('judge.py'), /^LIVE_WEB_PORTS = \(9150, 9151\)$/m);
  // the step itself: on live no request is made and it is a skip, never a pass; on the test instance the route is asked
  const asked = [];
  const page = { request: { get: async (url, options) => {
    asked.push([url, options.maxRedirects, options.headers]);
    return { status: () => 404, headers: () => ({ 'content-type': 'application/json' }), body: async () => Buffer.alloc(0) };
  } } };
  const enc = encounter();
  const ctxAt = base => ({ base, scan: walk.scanContext({}), hits: { json: [], header: [], dom: [], file: [], bundle: [] } });
  const live = await walk.readBundle(page, ctxAt('https://cpt.quillmd.com'), enc);
  assert.deepEqual(asked, []);
  assert.deepEqual(live.checks.map(item => [item.id, item.status]), [['bundle', 'skip']]);
  assert.match(live.checks[0].reason, /no bundle .*decisions-3 M-Q2/);
  assert.deepEqual(live.bundle, { live: true, status: null, bytes: 0 });
  // what I7 reads of a live walk: record.json not checked, so a live walk never shows I7
  assert.deepEqual(walk.i7Of({ checks: [...live.checks, { id: 'scan.bundle', status: 'skip', reason: '' }] }).record_json,
    { ran: false, failed: [] });
  const instance = await walk.readBundle(page, ctxAt('http://127.0.0.1:9941'), enc);
  // named with the client build, as every direct /api/ call of the walk is (tests/test_cux_client_contract.py)
  assert.deepEqual(asked, [[`http://127.0.0.1:9941/api/encounters/${WALKED_ID}/bundle`, 0, walk.CLIENT_HEADERS]]);
  assert.deepEqual(failed(instance.checks), ['bundle.fetched']);
  assert.deepEqual(instance.bundle, { live: false, status: 404, bytes: 0 });
  // and the walk's bundle step is that function's, with nothing fetched beside it
  const source = fs.readFileSync(path.join(__dirname, 'walk.cjs'), 'utf8');
  const step = source.slice(source.indexOf("await step('bundle', async () => {"), source.indexOf("await step('undo', async () => {"));
  assert.ok(step.includes('await readBundle(page, ctx, enc);') && !step.includes('fetchBundle('), step);
});

// A practice export as studio/record_bundle.export_practice writes one: each document's folder (its original, record.json
// and manifest.json naming each file's sha256), the practice's tables and manifest, and SHA256SUMS over every file.
function writeSums(root) {
  const lines = walk.filesUnder(root).filter(file => file.name !== 'SHA256SUMS')
    .map(file => `${sha(fs.readFileSync(path.join(root, file.name)))}  ${file.name}\n`);
  fs.writeFileSync(path.join(root, 'SHA256SUMS'), lines.join(''));
}
function writeDocumentManifest(root, id, skip = []) {
  const home = path.join(root, 'documents', id);
  const files = walk.filesUnder(home).filter(file => file.name !== 'manifest.json' && !skip.includes(file.name))
    .map(file => ({ path: file.name, bytes: fs.statSync(path.join(home, file.name)).size, sha256: sha(fs.readFileSync(path.join(home, file.name))) }));
  fs.writeFileSync(path.join(home, 'manifest.json'), JSON.stringify({ format: walk.BUNDLE_FORMAT, document: id, generated_at: '2026-11-21T09:00:00Z', files }));
}
function writeExport(root, enc, record = recordOf(enc)) {
  const home = path.join(root, 'documents', enc.id);
  fs.mkdirSync(path.join(home, 'original'), { recursive: true });
  fs.writeFileSync(path.join(home, 'original', 'gi-02.txt'), 'SYNTHETIC NOTE - FICTIONAL PATIENT\n');
  fs.writeFileSync(path.join(home, 'record.json'), `${JSON.stringify(record, null, 1)}\n`);
  fs.writeFileSync(path.join(home, 'NOTICE.txt'), `${AMA_LINE}\n`);  // release 3.1 (R4-7): what its bundle holds
  writeDocumentManifest(root, enc.id);
  const tables = {
    'documents.csv': `id,folder,title,created_at,state,service_date,insurance\n${enc.id},documents/${enc.id},gi-02,2026-11-20T10:00:00Z,awaiting_answer,2026-10-14,medicare\n`,
    'codes.csv': `document,round,line,code,units,modifiers,status,decision,decided_by,decided_at\n${enc.id},1,L1,43239,1,[],ready,,,\n`,
    'decisions.csv': 'document,round,line,code,id,action,by,at,note\n',
    'answers.csv': `document,round,question,answer,by,at\n${enc.id},1,Were the biopsies from the antrum or the body?,The antrum only.,Reviewer,2026-11-21T09:00:00Z\n`,
    'audit.csv': 'at,event,document,by,data\n',
  };
  for (const [name, data] of Object.entries(tables)) fs.writeFileSync(path.join(root, name), data);
  // release 3.1 (R4-7): the AMA's line beside the tables and as the manifest's notice
  fs.writeFileSync(path.join(root, 'NOTICE.txt'), `${AMA_LINE}\n`);
  fs.writeFileSync(path.join(root, 'manifest.json'), JSON.stringify({ format: walk.PRACTICE_FORMAT, notice: AMA_LINE, generated_at: '2026-11-21T09:00:00Z' }));
  writeSums(root);
  return root;
}
// The walk evidence of the walked documents, as the export mode reads it.
function earlierOf(enc, extra = {}) {
  const part = { ran: true, failed: [] };
  return { schema: walk.EVIDENCE_SCHEMA, run_id: 'walk-20261121T090000Z-0000aaaa', a5_found_answer_changed: true,
    documents: [{ file: 'gi-02.txt', encounter_id: enc.id, encounter: walk.summarize(enc), checks: [],
      i7: { page: part, reports: part, record_json: part, diagnoses_shown: (enc.diagnoses || []).length > 0 }, ...extra }] };
}

test('the practice export is read where export_workspace wrote it (I7; D-X-76): SHA256SUMS, each document\'s record and manifest, the tables scanned', () => {
  const enc = release3Encounter();
  const contractOnly = RELEASE3 ? [] : [`export.document.${enc.id}`];
  const fresh = () => writeExport(path.join(scratch(), 'export'), enc);
  const run = root => failed(walk.practiceExportChecks(root, earlierOf(enc), []).checks);
  assert.deepEqual(run(fresh()), contractOnly);
  // a file changed after SHA256SUMS was written; a link in the export
  let root = fresh();
  fs.appendFileSync(path.join(root, 'codes.csv'), `${enc.id},1,L2,00731,1,[],needs_answer,,,\n`);
  assert.deepEqual(run(root), ['export.sums', ...contractOnly]);
  root = fresh();
  fs.symlinkSync(path.join(root, 'codes.csv'), path.join(root, 'codes-link.csv'));
  assert.deepEqual(run(root), ['export.sums', ...contractOnly]);
  // a record that is not what the walk last read, or a manifest that does not name a file (each written with its sums)
  root = fresh();
  const other = structuredClone(enc);
  other.diagnoses[1].status = 'needs_review';
  fs.writeFileSync(path.join(root, 'documents', enc.id, 'record.json'), `${JSON.stringify(recordOf(other), null, 1)}\n`);
  writeDocumentManifest(root, enc.id);
  writeSums(root);
  assert.deepEqual(run(root), [`export.document.${enc.id}`]);
  root = fresh();
  writeDocumentManifest(root, enc.id, ['original/gi-02.txt']);
  writeSums(root);
  assert.deepEqual(run(root), [`export.document.${enc.id}`]);
  // a table missing; a vendor's name in a table
  root = fresh();
  fs.unlinkSync(path.join(root, 'decisions.csv'));
  writeSums(root);
  assert.deepEqual(run(root), [...contractOnly, 'export.decisions.csv']);
  root = fresh();
  fs.writeFileSync(path.join(root, 'answers.csv'), `document,round,question,answer,by,at\n${enc.id},1,Who coded it?,Anthropic did,Reviewer,2026-11-21T09:00:00Z\n`);
  writeSums(root);
  assert.deepEqual(run(root), [...contractOnly, 'scan.export']);
  // release 3.1 (R4-7; regress-2): the AMA's line beside the tables and as the manifest's notice (ama.practice), and in
  // each document's folder as its bundle holds it (its record.json's notice, its NOTICE.txt) - an export release 3 wrote
  // carries none of them; each file below is rewritten with its sums, so nothing else fails
  root = fresh();
  fs.unlinkSync(path.join(root, 'NOTICE.txt'));
  writeSums(root);
  assert.deepEqual(run(root), ['ama.practice', ...contractOnly]);
  root = fresh();
  fs.writeFileSync(path.join(root, 'manifest.json'), JSON.stringify({ format: walk.PRACTICE_FORMAT, generated_at: '2026-11-21T09:00:00Z' }));
  writeSums(root);
  assert.deepEqual(run(root), ['ama.practice', ...contractOnly]);
  root = fresh();
  fs.unlinkSync(path.join(root, 'documents', enc.id, 'NOTICE.txt'));
  writeDocumentManifest(root, enc.id);
  writeSums(root);
  assert.deepEqual(run(root), [`export.document.${enc.id}`]);
  assert.match(walk.practiceExportChecks(root, earlierOf(enc), []).documents[0].problems.join(), /it holds no NOTICE\.txt/);
  root = fresh();
  const { notice: _notice, ...unnoticed } = recordOf(enc);
  fs.writeFileSync(path.join(root, 'documents', enc.id, 'record.json'), `${JSON.stringify(unnoticed, null, 1)}\n`);
  writeDocumentManifest(root, enc.id);
  writeSums(root);
  assert.deepEqual(run(root), [`export.document.${enc.id}`]);
  assert.match(walk.practiceExportChecks(root, earlierOf(enc), []).documents[0].problems.join(), /record\.json's notice is not the AMA's line/);
  // no walked document carried a diagnosis: I7 is not shown by the export
  const plain = encounter();
  const flat = writeExport(path.join(scratch(), 'export'), plain);
  assert.deepEqual(failed(walk.practiceExportChecks(flat, earlierOf(plain), []).checks), ['export.diagnoses']);
  // an export that cannot be read at all
  assert.deepEqual(failed(walk.practiceExportChecks(path.join(scratch(), 'absent'), earlierOf(enc), []).checks), ['export.read']);
});

test('I7 reads the page, both PDF reports and record.json of every walked document, then the export and the PDF scan; A5 the change whole', () => {
  assert.equal(walk.namesCheck('round2.dom.diagnoses.cells', ['dom.diagnoses']), true);
  assert.equal(walk.namesCheck('dom.diagnosesX', ['dom.diagnoses']), false);
  assert.equal(walk.namesCheck('bundle.record.round', ['bundle.']), true);
  assert.equal(walk.namesCheck('scan.bundle', ['bundle.', 'scan.bundle']), true);
  assert.equal(walk.namesCheck('change.dom.diagnoses', ['dom.diagnoses']), false);
  const pass = id => ({ id, status: 'pass', reason: '' });
  const ids = ['json.contract', 'json.diagnoses', 'dom.diagnoses', 'scan.json', 'export.draft.diagnoses', 'export.approved.diagnoses',
    'bundle.fetched', 'bundle.record', 'scan.bundle'];
  const record = { diagnoses_seen: 2, checks: ids.map(pass) };
  assert.deepEqual(walk.i7Of(record), { page: { ran: true, failed: [] }, reports: { ran: true, failed: [] },
    record_json: { ran: true, failed: [] }, diagnoses_shown: true });
  record.checks[2].status = 'fail';
  assert.deepEqual(walk.i7Of(record).page.failed, ['dom.diagnoses']);
  const enc = release3Encounter();
  assert.deepEqual(walk.walkI7(earlierOf(enc)), { ok: true, why: [] });
  const broken = [
    earlierOf(enc, { i7: null }),
    earlierOf(enc, { i7: { page: { ran: true, failed: ['dom.found'] }, reports: { ran: true, failed: [] }, record_json: { ran: true, failed: [] }, diagnoses_shown: true } }),
    earlierOf(enc, { i7: { page: { ran: true, failed: [] }, reports: { ran: false, failed: [] }, record_json: { ran: true, failed: [] }, diagnoses_shown: true } }),
    earlierOf(enc, { i7: { page: { ran: true, failed: [] }, reports: { ran: true, failed: [] }, record_json: { ran: false, failed: [] }, diagnoses_shown: true } }),
    earlierOf(enc, { i7: { page: { ran: true, failed: [] }, reports: { ran: true, failed: [] }, record_json: { ran: true, failed: [] }, diagnoses_shown: false } }),
    { schema: walk.EVIDENCE_SCHEMA, documents: [] },
  ];
  broken.forEach((value, index) => assert.equal(walk.walkI7(value).ok, false, `case ${index + 1}`));
  const scan = { schema: walk.SCAN_EVIDENCE_SCHEMA, result: 'pass', encounters: [{ id: enc.id, status: 200, reports: 2 }] };
  assert.deepEqual(walk.scanEvidenceI7(scan, earlierOf(enc)), { ok: true, why: [] });
  for (const value of [null, { ...scan, result: 'fail' }, { ...scan, schema: 'other' }, { ...scan, encounters: [] }]) {
    assert.equal(walk.scanEvidenceI7(value, earlierOf(enc)).ok, false, JSON.stringify(value));
  }
});

test('the export mode writes its evidence for the judge - i7_passed and a5_found_answer_changed - and refuses a usage error with exit 2', async () => {
  const enc = release3Encounter();
  const dir = scratch();
  const root = writeExport(path.join(dir, 'export'), enc);
  const evidenceFile = path.join(dir, 'walk-evidence.json');
  // the walked document changed its found answer and saw it whole (a5Of): its upload is the one A5 is shown on
  const walked = earlierOf(enc, { found_change: { found_answer: FOUND_ID, withdrawn: false, status: 201, changed: true } });
  fs.writeFileSync(evidenceFile, JSON.stringify({ ...walked, base_url: 'http://127.0.0.1:9941' }));
  const scanFile = path.join(dir, 'scan-evidence.json');
  fs.writeFileSync(scanFile, JSON.stringify({ schema: walk.SCAN_EVIDENCE_SCHEMA, result: 'pass', encounters: [{ id: enc.id, status: 200, reports: 2 }] }));
  const quiet = async argv => {
    const original = [process.stdout.write, process.stderr.write];
    process.stdout.write = () => true;
    process.stderr.write = () => true;
    try {
      return await walk.main(argv);
    } finally {
      [process.stdout.write, process.stderr.write] = original;
    }
  };
  const argv = out => ['--practice-export', root, '--evidence', evidenceFile, '--scan-evidence', scanFile, '--out', out];
  const out = path.join(dir, 'out');
  const code = await quiet(argv(out));
  const evidence = JSON.parse(fs.readFileSync(path.join(out, 'evidence.json'), 'utf8'));
  assert.equal(evidence.schema, walk.EXPORT_EVIDENCE_SCHEMA);
  assert.equal(evidence.a5_found_answer_changed, true);
  // before lane U's contract the export's release-3 record is not one; with it, I7 is shown
  assert.equal(evidence.i7_passed, RELEASE3, JSON.stringify(evidence.i7));
  assert.equal(code, RELEASE3 ? 0 : 1);
  assert.equal(evidence.walk_evidence.sha256, sha(fs.readFileSync(evidenceFile)));
  // the instance the walk ran on, carried for the judge, which holds it to the test instance's (lane M repair round 1)
  assert.equal(evidence.base_url, 'http://127.0.0.1:9941');
  // and the upload whose found answer was changed, which the judge holds to the A5 document's scored upload (round 2)
  assert.deepEqual(evidence.a5_encounters, [enc.id]);
  assert.equal(fs.statSync(path.join(out, 'evidence.json')).mode & 0o777, 0o600);
  assert.equal(await quiet(argv(out)), 2);  // never over an earlier evidence
  const unscanned = path.join(dir, 'unscanned');
  await quiet(['--practice-export', root, '--evidence', evidenceFile, '--out', unscanned]);
  const without = JSON.parse(fs.readFileSync(path.join(unscanned, 'evidence.json'), 'utf8'));
  assert.equal(without.i7_passed, false);
  assert.equal(without.i7.pdf_scan.ok, false);
  fs.writeFileSync(evidenceFile, JSON.stringify({ schema: 'something else' }));
  assert.equal(await quiet(argv(path.join(dir, 'other'))), 2);
});

test('release 3 (R3-17; D-X-76): the draft report names every diagnosis, the approved report the approved ones', () => {
  const enc = release3Encounter();
  const draft = downloaded('draft', DRAFT_PAGES.map((page, index) => (index === 0 ? `${page}\nDIAGNOSES\nA   K29.70\nB   R13.10` : page)));
  assert.deepEqual(failed(walk.exportChecks(draft, enc, 'draft')), []);
  assert.ok(walk.exportChecks(draft, enc, 'draft').some(item => item.id === 'export.draft.diagnoses'));
  const short = downloaded('draft', DRAFT_PAGES.map((page, index) => (index === 0 ? `${page}\nDIAGNOSES\nA   K29.70` : page)));
  assert.deepEqual(failed(walk.exportChecks(short, enc, 'draft')), ['export.draft.diagnoses']);
  const approved = structuredClone(enc);
  approved.codes[0].decision = decision({ action: 'approve', by: 'Coder1', at: '2026-11-20T10:06:00Z', note: '' });
  approved.diagnoses[0].decision = decision({ action: 'approve', by: 'Coder1', at: '2026-11-20T10:07:00Z', note: '' });
  const report = downloaded('approved', APPROVED_PAGES.map((page, index) => (index === 0 ? `${page}\nDIAGNOSES\nA   K29.70` : page)));
  assert.deepEqual(failed(walk.exportChecks(report, approved, 'approved')), []);  // the unapproved R13.10 need not be named
  assert.deepEqual(failed(walk.exportChecks(downloaded('approved', APPROVED_PAGES), approved, 'approved')), ['export.approved.diagnoses']);
  // flags off: release 2's report, and no diagnosis check at all
  assert.ok(!walk.exportChecks(downloaded('draft', DRAFT_PAGES), encounter(), 'draft').some(item => item.id.endsWith('.diagnoses')));
});

test('release 3 (R3-15): a diagnosis\'s quotes, a found answer\'s passages and options and an earlier answer\'s passages are set aside as the document\'s words', () => {
  const ctx = walk.scanContext({});
  walk.addQuotes(ctx, release3Encounter());
  for (const words of ['Mild antral gastritis was seen.', 'Anesthesia time: 18 minutes.', 'Biopsies: gastric body.', 'Sedation by the anesthesia service.']) {
    assert.ok(ctx.quotes.has(words), words);
  }
  assert.ok(!ctx.quotes.has('The anesthesia lasted 18 minutes.'), 'a reading is the coding review\'s words: scanned');
  assert.equal(walk.ownWording('The document says: «Biopsies: antrum.»', ctx).includes('antrum'), false);
});

test('release 3: a wait ends on a new round, or (busyFirst) on a settled phase after a busy one, and onPhase meets each phase first', async () => {
  const answers = [];
  const pageOf = phases => ({
    request: { get: async () => {
      const [phase, number] = phases.length > 1 ? phases.shift() : phases[0];
      const json = { progress: { phase }, round: { number } };
      answers.push(phase);
      return { status: () => 200, headers: () => ({}), text: async () => JSON.stringify(json) };
    } },
    locator: () => ({ isVisible: async () => false, click: async () => {} }),
  });
  const ctx = { base: BASE, deadlineSeconds: 8, scan: null };
  // a new round: settled with a greater number - at once, with no poll's wait
  let record = { phases: [] };
  assert.equal((await walk.waitForRound(pageOf([['done', 2]]), ctx, WALKED_ID, record, 1)).round.number, 2);
  // busyFirst: the same round number (a page that numbers it so), settled after a busy phase
  record = { phases: [] };
  const met = [];
  const enc = await walk.waitForRound(pageOf([['done', 2], ['reading', 2], ['done', 2]]), ctx, WALKED_ID, record, 2,
    { busyFirst: true, onPhase: async seen => { met.push(seen.progress.phase); } });
  assert.equal(enc.progress.phase, 'done');
  assert.deepEqual(record.phases, ['done', 'reading', 'done']);
  assert.deepEqual(met, ['done', 'reading', 'done']);
  // without busyFirst the same round number never ends the wait: it stops at the deadline
  await assert.rejects(walk.waitForRound(pageOf([['done', 2]]), { ...ctx, deadlineSeconds: 1 }, WALKED_ID, { phases: [] }, 2), /did not finish/);
});

test('release 3 (R3-16): the walk answers a conflict offered as options through "Other", and a found answer it leaves alone', async () => {
  const calls = [];
  const row = { locator: selector => ({ check: async () => { calls.push(['check', selector]); }, fill: async () => { calls.push(['fill', selector]); } }) };
  const page = { locator: selector => { calls.push(['row', selector]); return row; },
    waitForResponse: async () => ({ status: () => 201 }), click: async selector => { calls.push(['click', selector]); } };
  const conflict = release3Encounter();
  conflict.questions = [conflict.questions[1]];
  assert.equal((await walk.answerFirstQuestion(page, { base: BASE }, conflict)).status, 201);
  assert.deepEqual(calls.map(item => item[0]), ['row', 'check', 'fill', 'click']);
  assert.equal(calls[1][1], 'input[data-found-choice="q2"][value="other"]');
  calls.length = 0;
  await walk.answerFirstQuestion(page, { base: BASE }, release3Encounter());  // a found answer: typed beside it, untouched
  assert.deepEqual(calls.map(item => item[0]), ['row', 'fill', 'click']);
});

// --- release 3 in a browser, on the preview's opt-in switch (lane U's D-X-72 mock) -----------------------------------------

// The release-3 walk's context on the preview: the member's session, a fresh scan, the page's own deadline.
async function release3Kit(t) {
  const kit = await browserKit(t);
  const context = await kit.browser.newContext({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
  const page = await context.newPage();
  const switched = await page.request.post(`${kit.base}/__preview__/release3`);
  assert.equal(switched.status(), 204, 'the preview has no release-3 switch: lane U\'s D-X-72 mock is not on this tree');
  const session = await (await page.request.get(`${kit.base}/api/session`, { headers: walk.CLIENT_HEADERS })).json();
  const out = scratch();
  const ctx = { base: kit.base, deadlineSeconds: 120, session, idleStays: 0, out, docDir: out,
    scan: walk.scanContext({ allowed: [new URL(kit.base).host] }), hits: { json: [], header: [], dom: [], file: [], bundle: [] }, contract: new Set() };
  // the preview plays its own synthetic colonoscopy note for an upload of that name: the release-3 passages are its lines
  const file = path.join(out, 'synthetic-colonoscopy-note.txt');
  fs.writeFileSync(file, 'SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT\nDate of service: 2026-11-05\nColonoscopy with polypectomy.\n');
  const doc = walk.documentsOf(file, { serviceDate: null, insurance: 'medicare' })[0];
  return { ...kit, context, page, session, ctx, doc };
}

// The answers file the walk sends on the preview's release-3 document: its found answer used, the conflict answered in
// his own words through "Other", the question not found answered, and the date corrected.
function previewAnswers(enc) {
  const conflict = enc.questions.find(question => question.found?.state === 'conflicting');
  const missing = enc.questions.find(question => question.found?.state === 'not_found');
  return { schema: walk.ANSWERS_SCHEMA, encounter: enc.id, round: enc.round.number, use_all_found: true, service_date: '2026-11-04',
    answers: [{ question_id: conflict.id, text: 'The descending colon polyp only.' }, { question_id: missing.id, text: 'The preparation was adequate.' }] };
}

test('release 3 on the preview\'s switch: the walk reads the answer step, the diagnoses, the found answers and the date as served, approves a diagnosis, sends the answers file, changes a found answer (D-X-72, D-X-76)', async t => {
  if (playwrightMissing()) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { page, session, ctx, doc, base } = await release3Kit(t);
  const uploaded = await walk.uploadDocument(page, ctx, doc);
  assert.equal(uploaded.status, 201);
  const record = { phases: [] };
  let seen = null;
  const enc = await walk.waitForRound(page, ctx, uploaded.id, record, null, { onPhase: async polled => {
    if (polled.progress?.phase === 'answering' && !seen) seen = await walk.answeringOnPage(page, ctx, polled);
  } });
  assert.equal(enc.progress.phase, 'done');
  assert.notEqual(walk.answeringChecks(seen, record.phases)[0].status, 'fail', JSON.stringify(seen));
  // round 1 as served and as drawn: two diagnoses, the first line's pointers, a found answer, a conflict, one not found
  assert.equal(walk.diagnosesOf(enc).length, 2);
  assert.deepEqual(failed(walk.jsonChecks(enc, doc)), []);
  assert.deepEqual(failed(walk.domChecks(enc, await walk.viewFor(page, ctx, enc), base)), []);
  // a diagnosis approved through the dialog with the session's diagnosis acknowledgement
  const item = walk.readyDiagnosis(enc);
  const approved = await walk.approveDiagnosis(page, ctx, enc, item);
  assert.equal(approved.kind, 'checkbox');
  assert.ok(approved.shown.includes(session.diagnosis_acknowledgement.replace(/\s+/g, ' ').trim()), approved.shown);
  assert.deepEqual(walk.decisionRequestProblems(approved.body, enc, item, session.diagnosis_acknowledgement), []);
  // the preview's answer is held at the end, so the rest of the walk is read whatever it says
  const pending = approved.status === 201 ? [] : [`the preview answered the diagnosis decision ${approved.status}, not 201 (lane U's mock takes it with the diagnosis acknowledgement: NEEDS U-3)`];
  for (let i = 0; i < 3; i += 1) await page.keyboard.press('Escape');
  // the answers file in one send: Use (or Use all), his words for the conflict and the question not found, the date
  await walk.viewFor(page, ctx, enc);
  const file = previewAnswers(enc);
  const sent = await walk.sendAnswersFile(page, ctx, enc, file);
  assert.equal(sent.status, 201);
  assert.deepEqual(walk.answersFileRequestProblems(sent.body, enc, file, sent), []);
  assert.equal(sent.used.length, enc.questions.filter(question => question.found?.state === 'found').length);
  const after = await walk.waitForRound(page, ctx, enc.id, record, enc.round.number);
  assert.deepEqual(walk.answersFileRoundProblems(enc, after, file, sent), []);
  // one found answer changed in the walk's words through the earlier answers' "Send changes"
  const target = walk.foundToChange(after);
  assert.ok(target, 'the used found answer is listed, and may change');
  await walk.viewFor(page, ctx, after);
  const changed = await walk.changeFoundAnswer(page, ctx, after, target);
  assert.equal(changed.status, 201);
  assert.deepEqual(walk.changeRequestProblems(changed.body, target), []);
  const again = await walk.waitForRound(page, ctx, enc.id, record, after.round.number, { busyFirst: true });
  // decisions-4 L-11: lane U's mock plays one more round on every send (decisions-3 M-Q5), so the change's round is a
  // new one on the answers - what the walk's change.new_round reads
  assert.ok(again.round.number > after.round.number && again.round.trigger === 'answers',
    `the change's round is ${again.round.number} (${again.round.trigger}) after round ${after.round.number}`);
  assert.deepEqual(walk.changeRecordProblems(again, target), []);
  // the automatic round: its banner and a withdrawn answer that keeps Change alone, drawn as served
  assert.equal((await page.request.post(`${base}/__preview__/automatic`)).status(), 204);
  const automatic = await walk.waitForRound(page, ctx, enc.id, record, again.round.number, { busyFirst: true });
  assert.equal(automatic.round.automatic, true);
  const drawn = await walk.viewFor(page, ctx, automatic);
  assert.deepEqual(failed(walk.domChecks(automatic, drawn, base).filter(entry => ['dom.banner', 'dom.answers', 'dom.found'].includes(entry.id))), []);
  assert.deepEqual(pending, []);
});

test('release 3 on the preview\'s switch: verifyDocument in the answers-file mode sends the file and, asked, changes a found answer (A5; M-9)', async t => {
  if (playwrightMissing()) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { page, ctx, doc, base } = await release3Kit(t);
  const uploaded = await walk.uploadDocument(page, ctx, doc);
  const first = await walk.waitForRound(page, ctx, uploaded.id, { phases: [] });
  const { request: playwrightRequest } = require(walk.PLAYWRIGHT);
  const anonymous = await playwrightRequest.newContext();
  t.after(() => anonymous.dispose());
  const record = await walk.verifyDocument(page, ctx, { anonymous }, doc,
    { mode: 'answers-file', encounter: uploaded.id, answersFile: previewAnswers(first), changeFound: true });
  const status = id => (record.checks.find(item => item.id === id) || {}).status;
  assert.equal(record.mode, 'answers-file');
  assert.equal(record.answers_file?.status, 201, JSON.stringify(record.answers_file));
  for (const id of ['answers.file.round', 'answers.file.request', 'answers.file.sent', 'answers.file.recorded']) assert.equal(status(id), 'pass', id);
  assert.equal(record.found_change?.found_answer, walk.foundOf(first.questions.find(question => question.found?.state === 'found')).id,
    'the walk changed the found answer it used');
  // decisions-4 L-11: change.new_round too, now that lane U's mock plays one more round on every send (decisions-3 M-Q5).
  // Never asserted here (decisions-4 U-Q3: lane U's U-5 and U-6 are not in release 3): the History's sentences
  // (answers.file.activity, change.activity) and record.json from a bundle are not shown on the preview - only that the
  // walk asks for the bundle
  for (const id of ['change.request', 'change.saved', 'change.new_round', 'change.recorded']) assert.equal(status(id), 'pass', id);
  assert.ok(record.checks.some(item => item.id === 'bundle.fetched'), 'record.json is asked for through the bundle route');
  // release 4 (round 1 of lane RL, RL-r1-0-3): the menu views measured in a page, and no step of the run stopped
  assert.equal(status('viewport.390.views'), 'pass', JSON.stringify(record.checks.find(item => item.id === 'viewport.390.views')));
  assert.deepEqual(record.checks.filter(item => /\.completed$/.test(item.id) && item.status === 'fail'), []);
  assert.ok(base);
});

test('release 3 in a browser: the page\'s answer step is read as drawn - its title and its active step in the one phrase (D-X-76)', async t => {
  if (playwrightMissing()) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { base, served, open } = await browserKit(t);
  const enc = await served(READY_ID);
  enc.progress = { ...enc.progress, phase: 'answering', busy: true, finished_at: null };
  const { page } = await open(READY_ID, enc, async item => {
    await item.route(`**/api/encounters/${READY_ID}`, route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(enc) }));
  });
  const ctx = { base, scan: walk.scanContext({}), hits: { json: [], header: [], dom: [], file: [], bundle: [] } };
  const seen = await walk.answeringOnPage(page, ctx, enc);
  assert.deepEqual(walk.answeringChecks(seen, ['answering']).map(item => item.status), ['pass'], JSON.stringify(seen));
});

test('release 3 (R3-18): the scorer\'s reading of a PDF is the walk\'s own - the items as the viewer is given them - written once, never for a text', async () => {
  const bytes = pdfOf([lines(REPORT), lines(REPORT.slice(1))]);
  const document = walk.scorerDocument(await walk.readDocument(bytes));
  assert.equal(document.kind, 'pdf');
  assert.equal(document.pages.length, 2);
  assert.ok(document.pages[0].map(item => item.str).join(' ').replace(/\s+/g, ' ').includes(REPORT[2]));
  for (const item of document.pages.flat()) assert.deepEqual(Object.keys(item).sort(), ['hasEOL', 'str', 'transform', 'width']);
  assert.throws(() => walk.scorerDocument({ error: 'the PDF library refused it (InvalidPDFException)' }), /refused/);
  const dir = scratch();
  const doc = { title: 'gi-03', ext: '.pdf', data: bytes };
  const enc = { document: { view_media_type: 'application/pdf', view_url: '/api/encounters/x/original?view=1' } };
  const made = await walk.writeReading(null, enc, doc, dir);
  assert.equal(made.pages, 2);
  assert.deepEqual(JSON.parse(fs.readFileSync(made.file, 'utf8')), document);
  assert.equal(fs.statSync(made.file).mode & 0o777, 0o600);
  await assert.rejects(walk.writeReading(null, enc, doc, dir), /EEXIST/);  // written once, never over an earlier reading
  assert.match((await walk.writeReading(null, { document: { view_media_type: 'text/plain' } }, { ...doc, ext: '.txt' }, dir)).skipped, /not a PDF/);
  assert.equal(walk.parseArgs([...REQUIRED, '--readings', dir]).readings, dir);
});

// Runs ``fn`` with ``document`` as the page's global, as page.waitForFunction runs its function in the page.
// Runs a reader that runs in the page against a document stood in for. Round 2 of lane RL (RL-r2-0-2): with the page's
// globals the SEEN reading asks for - getComputedStyle (an element's `computed`, else plain black text that clips
// nothing), scrollX and scrollY (`scroll`), and the document's own element (a 1440x1000 page) and body when the stand-in
// names none.
function inPage(document, fn, { scroll = [0, 0] } = {}) {
  const names = ['document', 'getComputedStyle', 'scrollX', 'scrollY'];
  const saved = Object.fromEntries(names.map(name => [name, Object.getOwnPropertyDescriptor(globalThis, name)]));
  const page = Object.create(document);
  if (!('documentElement' in document)) page.documentElement = { scrollWidth: 1440, scrollHeight: 1000 };
  if (!('body' in document)) page.body = {};
  Object.assign(globalThis, { document: page, scrollX: scroll[0], scrollY: scroll[1],
    getComputedStyle: element => element.computed || { color: 'rgb(0, 0, 0)', overflowX: 'visible', overflowY: 'visible' } });
  try {
    return fn();
  } finally {
    for (const name of names) {
      if (saved[name] === undefined) delete globalThis[name];
      else Object.defineProperty(globalThis, name, saved[name]);
    }
  }
}

test('release 3 (D-X-72): the walk reads the page as it draws the round served - a page still drawing an earlier round is reloaded once, never read stale', async () => {
  const id = 'f6300000-0000-4000-8000-000000000001';
  const enc = { id, progress: { phase: 'done' }, codes: [{ code: '45385' }, { code: '45380' }], round: { number: 4, trigger: 'answers', automatic: true } };
  // a fake page: its address, the round its heading draws (a reload draws ``latest``), and each call it is asked
  const fakePage = (drawsRound, url = `${BASE}/#doc/${id}`, latest = 4, phase = 'done', rows = 2) => {
    const state = { drawsRound, calls: [] };
    const document = {
      querySelector: selector => (selector === 'section.progress-panel' ? { getAttribute: name => (name === 'data-phase' ? phase : null) } : null),
      querySelectorAll: selector => {
        if (selector === 'ol#codesList > li.code-row') return Array.from({ length: rows }, () => ({}));
        if (selector === '.review-meta > span') return [{ textContent: 'Ready for approval' }, { textContent: `Coding review ${state.drawsRound}, after your answers` }];
        return [];
      },
    };
    state.document = document;
    state.page = {
      url: () => url,
      goto: async () => { state.calls.push('goto'); },
      reload: async () => { state.calls.push('reload'); state.drawsRound = latest; },
      waitForFunction: async (fn, arg, options) => {
        state.calls.push(`wait ${options.timeout}`);
        if (!inPage(document, () => fn(arg))) throw new Error(`timed out after ${options.timeout} ms`);
      },
      evaluate: async fn => (fn === walk.collectDomStrings ? [] : { round: state.drawsRound }),
    };
    return state;
  };
  const ctx = () => ({ base: BASE, scan: walk.scanContext({}), hits: { json: [], header: [], dom: [], file: [], bundle: [] } });
  assert.equal(walk.ROUND_DRAWN_MS, 6000);
  // on the document, still drawing round 3 (the automatic round 4 was played without the page): reloaded once, then read
  const stale = fakePage(3);
  assert.deepEqual(await walk.viewFor(stale.page, ctx(), enc), { round: 4 });
  assert.deepEqual(stale.calls, ['wait 6000', 'reload', 'wait 90000']);
  // drawing the round served: read as it is, never reloaded
  const fresh = fakePage(4);
  assert.deepEqual(await walk.viewFor(fresh.page, ctx(), enc), { round: 4 });
  assert.deepEqual(fresh.calls, ['wait 6000', 'wait 90000']);
  // on another address: taken to the document, which reads what it draws - no reload
  const elsewhere = fakePage(4, `${BASE}/#documents`);
  assert.deepEqual(await walk.viewFor(elsewhere.page, ctx(), enc), { round: 4 });
  assert.deepEqual(elsewhere.calls, ['goto', 'wait 90000']);
  // the number is read whole ("Coding review 40" is not round 4); a page that never draws it is read after the wait,
  // and its checks then fail, as before
  const forty = fakePage(40, `${BASE}/#doc/${id}`, 40);
  assert.deepEqual(await walk.viewFor(forty.page, ctx(), enc), { round: 40 });
  assert.deepEqual(forty.calls, ['wait 6000', 'reload', 'wait 90000']);
  // an encounter with no round number is held to its phase and its code rows only, as before
  const unnumbered = fakePage(3);
  await walk.viewFor(unnumbered.page, ctx(), { ...enc, round: null });
  assert.deepEqual(unnumbered.calls, ['wait 90000']);
  // the phase and the code rows still decide first
  assert.equal(inPage(fakePage(4).document, () => walk.pageDrawsRound(['done', 2, 4])), true);
  assert.equal(inPage(fakePage(4).document, () => walk.pageDrawsRound(['done', 2, 3])), false);
  assert.equal(inPage(fakePage(4, undefined, 4, 'answering').document, () => walk.pageDrawsRound(['done', 2, 4])), false);
  assert.equal(inPage(fakePage(4, undefined, 4, 'done', 1).document, () => walk.pageDrawsRound(['done', 2, 4])), false);
  assert.equal(inPage(fakePage(4).document, () => walk.pageDrawsRound(['done', 2, null])), true);
});


// --- release 4: the dev preview's billing (lane S0's contract, J1 to J5 and section 10; lane RL) ----------------------

const preview = require('./dev_preview_server.cjs');

// One request through the preview's own handler, with no port: a POST carries the run's CSRF token unless the test
// gives its own headers; the answer as {status, headers, text, json}.
async function previewCall(method, url, { headers = {}, body = null, csrf = true } = {}) {
  const { Readable } = require('node:stream');
  if (!previewCall.ready) {
    preview.setFixtures(preview.loadFixtures());
    previewCall.ready = true;
  }
  const req = Readable.from(body === null ? [] : [Buffer.from(typeof body === 'string' ? body : JSON.stringify(body))]);
  const given = { ...(method === 'POST' && csrf ? { 'x-csrftoken': preview.csrfToken() } : {}), ...headers };
  Object.assign(req, { method, url, headers: Object.fromEntries(Object.entries(given).map(([name, value]) => [name.toLowerCase(), value])) });
  return new Promise((resolve, reject) => {
    const res = {
      headersSent: false,
      writeHead(status, head) { Object.assign(this, { status, head, headersSent: true }); },
      end(data) {
        const text = Buffer.from(data ?? '').toString('utf8');
        let json = null;
        try {
          json = JSON.parse(text);
        } catch {
          json = null;
        }
        resolve({ status: this.status, headers: this.head || {}, text, json });
      },
    };
    preview.handle(req, res).catch(reject);
  });
}

// One CSV line's cells (RFC 4180: a quoted cell may hold a comma, and a doubled quotation mark is one).
function csvCells(line) {
  const cells = [];
  let cell = '';
  let quoted = false;
  for (let i = 0; i < line.length; i += 1) {
    const ch = line[i];
    if (quoted && ch === '"' && line[i + 1] === '"') {
      cell += '"';
      i += 1;
    } else if (ch === '"') {
      quoted = !quoted;
    } else if (ch === ',' && !quoted) {
      cells.push(cell);
      cell = '';
    } else {
      cell += ch;
    }
  }
  cells.push(cell);
  return cells;
}

// What the contract's figures say a billing block is (J1): the mock's frozen states are held to them.
function billingFiguresProblems(block) {
  const problems = [];
  if (block.method === 'prepaid') {
    const available = block.balance_cents - block.held_cents + block.credit_limit_cents;
    if (block.available_cents !== available) problems.push(`available ${block.available_cents}, not ${available}`);
    const left = Math.floor(Math.max(available, 0) / block.price_cents);
    if (block.documents_left !== left) problems.push(`documents left ${block.documents_left}, not ${left}`);
  } else if (block.available_cents !== null || block.documents_left !== null) {
    problems.push('a monthly practice serves no available amount and no documents left');
  }
  const used = Math.max(0, block.held_cents - block.balance_cents);
  if (block.credit_used_cents !== used) problems.push(`credit used ${block.credit_used_cents}, not ${used}`);
  const state = block.paused ? 'paused' : (block.method === 'prepaid' && block.documents_left < 3 ? 'low' : 'ok');
  if (block.state !== state) problems.push(`state ${block.state}, not ${state}`);
  if (block.can_upload !== !block.paused) problems.push(`can_upload ${block.can_upload} while paused is ${block.paused}`);
  return problems;
}

test('release 4 (S0\'s contract, section 10): the preview serves the page\'s second script and its stylesheet as the site serves its others', async () => {
  for (const [name, type] of [['billing.js', 'text/javascript; charset=utf-8'], ['billing.css', 'text/css; charset=utf-8'],
    ['app.js', 'text/javascript; charset=utf-8'], ['styles.css', 'text/css; charset=utf-8']]) {
    assert.equal(preview.STATIC_TYPES[name], type, name);
    const answer = await previewCall('GET', `/static/studio/${name}`);
    assert.equal(answer.status, 200, name);
    assert.equal(answer.headers['Content-Type'], type, name);
    assert.equal(answer.text, fs.readFileSync(path.join(__dirname, '..', 'studio', 'static', 'studio', name), 'utf8'), name);
  }
  // a name the page does not serve is still 404, as before
  assert.equal((await previewCall('GET', '/static/studio/extra.js')).status, 404);
});

test('the bulk upload: the preview serves every file the page shells name - bulk.js and bulk.css among them - as the site serves the others', async () => {
  // read from the shells, so a file the page loads and the preview does not serve fails here, not as a browser's
  // refusal in every walk test that loads the page (the full suite on de200fc48: 19 of them)
  const named = new Set();
  for (const shell of ['index.html', 'login.html']) {
    const text = fs.readFileSync(path.join(__dirname, '..', 'studio', 'templates', 'studio', shell), 'utf8');
    for (const [, name] of text.matchAll(/static 'studio\/([^']+)'/g)) if (!name.startsWith('lib/')) named.add(name);
  }
  assert.ok(['app.js', 'billing.js', 'bulk.js', 'bulk.css', 'session_news.js'].every(name => named.has(name)), [...named].join(', '));
  for (const name of named) {
    assert.ok(preview.STATIC_TYPES[name], `${name}: the preview serves it`);
    const answer = await previewCall('GET', `/static/studio/${name}`);
    assert.equal(answer.status, 200, name);
    assert.equal(answer.headers['Content-Type'], preview.STATIC_TYPES[name], name);
    assert.equal(answer.text, fs.readFileSync(path.join(__dirname, '..', 'studio', 'static', 'studio', name), 'utf8'), name);
  }
  assert.equal(preview.STATIC_TYPES['bulk.js'], 'text/javascript; charset=utf-8');
  assert.equal(preview.STATIC_TYPES['bulk.css'], 'text/css; charset=utf-8');
});

test('release 4 (J1 to J5; G1): the preview\'s billing is off unless a state is asked for - the session\'s billing null, every billing route 404', async () => {
  for (const asked of [{}, { 'X-Preview-Session': 'agent' }, { 'X-Preview-Session': 'owner' }, { 'X-Preview-Billing': 'no-such-state' }]) {
    const session = await previewCall('GET', '/api/session', { headers: asked });
    assert.equal(session.status, 200);
    assert.equal(session.json.billing, null, JSON.stringify(asked));
    assert.deepEqual(walk.shapeProblems(session.json, CONTRACT.session), []);
    for (const [method, where] of [['GET', '/api/billing'], ['GET', '/api/billing/activity.csv'],
      ['POST', '/api/billing/funds-request'], ['POST', '/api/billing/method']]) {
      const answer = await previewCall(method, where, { headers: asked, body: method === 'POST' ? {} : null });
      assert.deepEqual([answer.status, answer.json], [404, preview.BILLING_OFF], `${method} ${where} ${JSON.stringify(asked)}`);
    }
  }
  // the shell carries the same session as data-session-json: null billing off, the state's block on
  const shell = async headers => {
    const page = await previewCall('GET', '/', { headers });
    const carried = /data-session-json="([^"]*)"/.exec(page.text);
    assert.ok(carried, 'the shell carries the session');
    return JSON.parse(carried[1].replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&'));
  };
  assert.equal((await shell({})).billing, null);
  assert.deepEqual((await shell({ 'X-Preview-Billing': 'low' })).billing, (await previewCall('GET', '/api/session', { headers: { 'X-Preview-Billing': 'low' } })).json.billing);
});

test('release 4 (J1, J2): every billing state of the preview holds to the contract and adds up as the server\'s figures do', async () => {
  const names = Object.keys(preview.billingStates());
  assert.deepEqual(names, ['prepaid', 'low', 'paused', 'monthly', 'overdue']);
  const seen = new Set();
  for (const name of names) {
    for (const who of ['reviewer', 'owner']) {
      const headers = { 'X-Preview-Billing': name, ...(who === 'owner' ? { 'X-Preview-Session': 'owner' } : {}) };
      const session = (await previewCall('GET', '/api/session', { headers })).json;
      assert.deepEqual(walk.shapeProblems(session, CONTRACT.session), [], `${name} ${who}`);
      assert.deepEqual(billingFiguresProblems(session.billing), [], `${name} ${who}`);
      assert.equal(session.billing.can_act, who === 'owner', `${name} ${who}`);  // an active owner acts (J1)
      assert.equal(session.role, who === 'owner' ? 'owner' : 'reviewer');
      seen.add(session.billing.state);
      const summary = await previewCall('GET', '/api/billing', { headers });
      assert.equal(summary.status, 200, name);
      assert.deepEqual(walk.shapeProblems(summary.json, CONTRACT.billing), [], name);
      assert.deepEqual(summary.json.billing, session.billing, name);
      // the ledger, newest first, adds up to the balance: a row off a bill moves it, a row on a bill never does
      let running = 0;
      for (const row of [...summary.json.ledger].reverse()) {
        if (!row.on_bill) running += row.amount_cents;
        assert.equal(row.balance_after_cents, row.on_bill ? null : running, `${name} ${row.id}`);
        assert.equal(row.bill_period, row.on_bill ? session.billing.bill?.period ?? row.bill_period : null, `${name} ${row.id}`);
        if (row.kind === 'document_charge') assert.equal(row.amount_cents, -session.billing.price_cents, `${name} ${row.id}`);
      }
      assert.equal(running, session.billing.balance_cents, name);
      // no hard word of the denylist in what the page reads (the fixture's own diagnosis statement says "the treating
      // provider's documentation": a soft hit, a warning, as on the site)
      const hard = value => walk.scanJson(value, walk.scanContext({})).filter(hit => hit.severity === 'hard');
      assert.deepEqual(hard(summary.json), [], name);
      assert.deepEqual(hard(session), [], name);
      assert.deepEqual(walk.scanJson(session.billing, walk.scanContext({})), [], name);
    }
  }
  assert.deepEqual([...seen].sort(), ['low', 'ok', 'paused']);
  // a bill's dates are its month's last day plus 15 and 30 days (the contract's section 9)
  const overdue = preview.billingStates().overdue.session;
  assert.deepEqual([overdue.unpaid_bill.period, overdue.unpaid_bill.due_on, overdue.unpaid_bill.pauses_on], ['2026-10-01', '2026-11-15', '2026-11-30']);
  assert.deepEqual([overdue.bill.period, overdue.bill.due_on, overdue.bill.pauses_on], ['2026-11-01', '2026-12-15', '2026-12-30']);
  assert.equal(overdue.paused, 'bill_overdue');
  // the low state uses credit, which the page shows as "Using credit: $8.00 of $16.00" (R4-3)
  const low = preview.billingStates().low.session;
  assert.deepEqual([low.credit_used_cents, low.credit_limit_cents], [800, 1600]);
});

test('release 4 (J3): the preview\'s activity CSV is the contract\'s header and each ledger row in dollars, never Credit or Debit, clean of the denylist', async () => {
  const answer = await previewCall('GET', '/api/billing/activity.csv', { headers: { 'X-Preview-Billing': 'paused' } });
  assert.equal(answer.status, 200);
  assert.equal(answer.headers['Content-Type'], 'text/csv; charset=utf-8');
  assert.match(answer.headers['Content-Disposition'], /^attachment; filename="cpt-studio-billing-\d{4}-\d{2}-\d{2}\.csv"$/);
  const lines = answer.text.split('\r\n');
  assert.equal(lines.pop(), '');  // each line ends with CR LF
  assert.equal(lines[0], 'When,What,Document,Amount,On the monthly bill,Balance after');
  assert.equal(preview.BILLING_CSV_HEADER, lines[0]);
  const rows = preview.billingStates().paused.ledger;
  assert.deepEqual(lines.slice(1).map(line => csvCells(line).slice(1)), rows.map(row => [row.text, row.document?.title || '',
    ...{ '-800': ['-8.00'], 800: ['8.00'], 0: ['0.00'] }[row.amount_cents], 'No',
    ...{ '-1600': ['-16.00'], '-800': ['-8.00'], 0: ['0.00'], 800: ['8.00'] }[row.balance_after_cents]]));
  assert.deepEqual(lines.slice(1).map(line => csvCells(line)[3]), ['-8.00', '-8.00', '-8.00', '8.00', '0.00']);
  assert.doesNotMatch(answer.text, /\b(?:credit|debit)\b/i);
  assert.deepEqual(walk.scanFile(answer.text, walk.scanContext({}), 'billing.csv'), []);
  // on a monthly bill: "Yes" and no balance after
  const monthly = (await previewCall('GET', '/api/billing/activity.csv', { headers: { 'X-Preview-Billing': 'monthly' } })).text.split('\r\n');
  assert.deepEqual(csvCells(monthly[1]).slice(3), ['-8.00', 'Yes', '']);
  assert.deepEqual(csvCells(monthly[3]).slice(1), ['Pay as you go started', '', '0.00', 'No', '0.00']);
  // a title holding a comma or a quotation mark is one cell (RFC 4180)
  const quoted = preview.billingCsv([{ at: '2026-11-21T09:01:00Z', text: 'Document', document: { title: 'Synthetic "EGD", with biopsy' },
    amount_cents: -800, on_bill: false, balance_after_cents: -800 }]).split('\r\n')[1];
  assert.equal(quoted, '2026-11-21 09:01 UTC,Document,"Synthetic ""EGD"", with biopsy",-8.00,No,-8.00');
  assert.deepEqual(csvCells(quoted), ['2026-11-21 09:01 UTC', 'Document', 'Synthetic "EGD", with biopsy', '-8.00', 'No', '-8.00']);
});

test('release 4: the preview reads whole cents as dollars - zero, one cent, negative amounts, $2,000.00 grouped - and refuses anything else', () => {
  for (const [cents, plain, grouped] of [[0, '0.00', '0.00'], [1, '0.01', '0.01'], [-1, '-0.01', '-0.01'], [99, '0.99', '0.99'],
    [800, '8.00', '8.00'], [-800, '-8.00', '-8.00'], [200000, '2000.00', '2,000.00'], [-123456789, '-1234567.89', '-1,234,567.89']]) {
    assert.equal(preview.dollars(cents), plain, String(cents));
    assert.equal(preview.dollars(cents, true), grouped, String(cents));
  }
  for (const bad of [7.99, '800', null, undefined, Number.MAX_SAFE_INTEGER + 2, NaN]) {
    assert.throws(() => preview.dollars(bad), /not a whole number of cents/, String(bad));
  }
});

test('release 4 (J4, J5): the preview answers an owner\'s request to add funds once per client key, a method switch once, and refuses the rest as the contract says', async () => {
  preview.billingRequests.clear();
  const owner = { 'X-Preview-Billing': 'prepaid', 'X-Preview-Session': 'owner' };
  const key = '0b7f3a52-9c1e-4d2a-8f61-2a9e5d0c4b17';
  const first = await previewCall('POST', '/api/billing/funds-request', { headers: owner, body: { amount_cents: 4000, client_key: key } });
  assert.equal(first.status, 201);
  assert.deepEqual(walk.shapeProblems(first.json, CONTRACT.billing_funds_request), []);
  assert.equal(first.json.message, 'CPT Studio received your request for $40.00. It will send your practice the payment details.');
  assert.deepEqual([first.json.funds_request.amount_cents, first.json.funds_request.answered], [4000, false]);
  // the same client key again: the same request, 200, nothing new
  const again = await previewCall('POST', '/api/billing/funds-request', { headers: owner, body: { amount_cents: 4000, client_key: key } });
  assert.deepEqual([again.status, again.json], [200, first.json]);
  assert.equal(preview.billingRequests.size, 1);
  const most = await previewCall('POST', '/api/billing/funds-request', { headers: owner, body: { amount_cents: 200000, client_key: crypto.randomUUID() } });
  assert.equal(most.status, 201);
  assert.match(most.json.message, /\$2,000\.00\./);
  assert.notEqual(most.json.funds_request.id, first.json.funds_request.id);
  for (const amount of [0, 799, 801, 1600.5, 200800, '800', null, -800]) {
    const refused = await previewCall('POST', '/api/billing/funds-request', { headers: owner, body: { amount_cents: amount, client_key: crypto.randomUUID() } });
    assert.deepEqual([refused.status, refused.json.error], [400, 'Give an amount between $8 and $2,000, a multiple of $8.'], String(amount));
  }
  const unnamed = await previewCall('POST', '/api/billing/funds-request', { headers: owner, body: { amount_cents: 800 } });
  assert.equal(unnamed.status, 400);
  // a reviewer reads and never acts; a monthly practice has no balance to add to; no CSRF token, no act
  const reviewer = await previewCall('POST', '/api/billing/funds-request', { headers: { 'X-Preview-Billing': 'prepaid' }, body: { amount_cents: 800, client_key: key } });
  assert.deepEqual([reviewer.status, reviewer.json.error], [403, "Only your practice's owners can add funds."]);
  const monthly = await previewCall('POST', '/api/billing/funds-request', { headers: { 'X-Preview-Billing': 'monthly', 'X-Preview-Session': 'owner' }, body: { amount_cents: 800, client_key: crypto.randomUUID() } });
  assert.equal(monthly.status, 409);
  assert.equal((await previewCall('POST', '/api/billing/funds-request', { headers: owner, body: { amount_cents: 800, client_key: crypto.randomUUID() }, csrf: false })).status, 403);
  // the method: an owner's switch answers the other method's block; the same method, an unknown one and a reviewer's refused
  const switched = await previewCall('POST', '/api/billing/method', { headers: owner, body: { method: 'monthly' } });
  assert.equal(switched.status, 200);
  assert.deepEqual(walk.shapeProblems(switched.json, CONTRACT.billing_method), []);
  assert.deepEqual([switched.json.billing.method, switched.json.message], ['monthly', 'Your method is now pay as you go.']);
  const back = await previewCall('POST', '/api/billing/method', { headers: { 'X-Preview-Billing': 'monthly', 'X-Preview-Session': 'owner' }, body: { method: 'prepaid' } });
  assert.deepEqual([back.status, back.json.billing.method, back.json.message], [200, 'prepaid', 'Your method is now a prepaid balance.']);
  assert.equal((await previewCall('POST', '/api/billing/method', { headers: owner, body: { method: 'prepaid' } })).status, 409);
  assert.equal((await previewCall('POST', '/api/billing/method', { headers: owner, body: { method: 'card' } })).status, 400);
  assert.equal((await previewCall('POST', '/api/billing/method', { headers: { 'X-Preview-Billing': 'prepaid' }, body: { method: 'monthly' } })).status, 403);
  // nothing the acts answered changed the state: the next read is the state's own
  assert.equal((await previewCall('GET', '/api/session', { headers: owner })).json.billing.method, 'prepaid');
  // a reset forgets the requests
  assert.equal((await previewCall('POST', '/__preview__/reset')).status, 204);
  assert.equal(preview.billingRequests.size, 0);
});

// --- release 4: billing in the walk (the lead's R4-2, R4-3 and R4-6; lane S0's contract, J1 to J3, D and R) ----------

// An upload as the page posts it (multipart; the preview reads the fields it checks), through the in-process preview.
function previewUpload(headers, { name = 'synthetic-walk-note.txt', key = crypto.randomUUID() } = {}) {
  const boundary = 'cptstudiowalkboundary';
  const part = (field, value, file) => `--${boundary}\r\nContent-Disposition: form-data; name="${field}"${file ? `; filename="${file}"` : ''}\r\n`
    + `${file ? 'Content-Type: text/plain\r\n' : ''}\r\n${value}\r\n`;
  const body = [part('file', 'SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT', name), part('service_date', '2026-11-02'),
    part('insurance', 'unknown'), part('synthetic_attestation', 'yes'), part('client_key', key)].join('') + `--${boundary}--\r\n`;
  return previewCall('POST', '/api/encounters', { headers: { ...headers, 'Content-Type': `multipart/form-data; boundary=${boundary}` }, body });
}

test('release 4 (round 1, RL-r1-0-3): the preview charges a document uploaded while billing is on once its first round settles - and no frozen row names an upload', async () => {
  assert.equal((await previewCall('POST', '/__preview__/reset')).status, 204);
  const id = preview.loadFixtures().reading.id;  // the id every upload here is given
  for (const [state, frozen] of Object.entries(preview.billingStates())) {
    for (const row of frozen.ledger) assert.notEqual(row.document?.id, id, `${state} ${row.id}: a frozen row names the upload's id`);
  }
  for (const [state, onBill] of [['prepaid', false], ['monthly', true]]) {
    const headers = { 'X-Preview-Billing': state };
    const rowsOf = async () => (await previewCall('GET', '/api/billing', { headers })).json.ledger.filter(row => row.document?.id === id);
    // round 2 (RL-r2-0-3): the activity CSV as the walk reads it, right before the upload and once its round settled
    const csvOf = async () => {
      const answer = await previewCall('GET', '/api/billing/activity.csv', { headers });
      const named = name => Object.entries(answer.headers).find(([key]) => key.toLowerCase() === name)?.[1] ?? null;
      return { status: answer.status, type: named('content-type'), disposition: named('content-disposition'), text: answer.text };
    };
    const csvBefore = await csvOf();
    const uploaded = await previewUpload(headers);
    assert.equal(uploaded.status, 201, uploaded.text);
    assert.equal(uploaded.json.id, id);
    assert.deepEqual(await rowsOf(), [], `${state}: a running round has no row yet`);
    let doc = null;
    for (let read = 0; read < 12 && doc?.progress?.busy !== false; read += 1) doc = (await previewCall('GET', `/api/encounters/${id}`)).json;
    assert.equal(doc.progress.phase, 'done', state);
    const rows = await rowsOf();
    assert.equal(rows.length, 1, `${state}: ${JSON.stringify(rows)}`);
    assert.deepEqual([rows[0].kind, rows[0].text, rows[0].amount_cents, rows[0].document, rows[0].on_bill],
      ['document_charge', 'Document', -800, { id, title: doc.title }, onBill], state);
    const summary = (await previewCall('GET', '/api/billing', { headers })).json;
    assert.deepEqual(walk.shapeProblems(summary, CONTRACT.billing), [], state);
    assert.equal(summary.ledger[0].document?.id, id, `${state}: the upload's row is the newest`);
    assert.deepEqual(walk.chargeProblems(summary.ledger, doc, 800, 'done'), [], state);  // the walk's own judge of it
    const csv = await previewCall('GET', '/api/billing/activity.csv', { headers });
    assert.equal(walk.csvRows(csv.text).filter(row => row[2] === doc.title && row[1] === 'Document' && row[3] === '-8.00').length, 1, state);
    const judged = walk.billingCsvChargeChecks({ billing: summary.billing }, csvBefore, await csvOf(), doc, 800, true);
    assert.deepEqual(failed(judged), [], `${state}: ${judged[0].reason}`);
    // read again: the read moved nothing on, and wrote no second row
    assert.equal((await rowsOf()).length, 1, state);
  }
  // a later round (release 3's automatic one, on its switch) leaves the first round's row as it was: later rounds are free
  assert.equal((await previewCall('POST', '/__preview__/release3')).status, 204);
  const prepaid = { 'X-Preview-Billing': 'prepaid' };
  assert.equal((await previewUpload(prepaid)).status, 201);
  let played = null;
  for (let read = 0; read < 20 && played?.progress?.phase !== 'done'; read += 1) played = (await previewCall('GET', `/api/encounters/${id}`)).json;
  assert.equal(played.progress.phase, 'done');
  const charges = async () => (await previewCall('GET', '/api/billing', { headers: prepaid })).json.ledger
    .filter(row => row.document?.id === id).map(row => [row.kind, row.amount_cents]);
  assert.deepEqual(await charges(), [['document_charge', -800]]);
  assert.equal((await previewCall('POST', '/__preview__/automatic')).status, 204);
  const running = (await previewCall('GET', `/api/encounters/${id}`)).json;
  assert.equal(running.progress.busy, true, 'the automatic round runs');
  assert.notEqual(running.progress.phase, 'done');
  assert.deepEqual(await charges(), [['document_charge', -800]]);  // still the one charge, while the later round runs
  assert.equal((await previewCall('POST', '/__preview__/reset')).status, 204);
  // an upload with billing off is never billable - not even in place of one that was (every upload here has one id) -
  // and a reset forgets them all
  const low = { 'X-Preview-Billing': 'low' };
  assert.equal((await previewUpload(low)).status, 201);
  assert.equal(preview.billingUploads.size, 1);
  assert.equal((await previewUpload({})).status, 201);
  assert.equal(preview.billingUploads.size, 0);
  for (let read = 0; read < 12; read += 1) await previewCall('GET', `/api/encounters/${id}`);  // its round settles
  assert.deepEqual((await previewCall('GET', '/api/billing', { headers: low })).json.ledger.filter(row => row.document?.id === id), []);
  assert.equal((await previewUpload(low)).status, 201);
  assert.equal(preview.billingUploads.size, 1);
  assert.equal((await previewCall('POST', '/__preview__/reset')).status, 204);
  assert.equal(preview.billingUploads.size, 0);
});

// Whether this tree's customer page bills: lane CB's billing.js in place of lane S0's stub, and lane CU's index.html
// loading it. Until both are on the branch the walk's billing steps have no page to run in (they join RL last).
function pageBills() {
  const read = name => fs.readFileSync(path.join(__dirname, '..', 'studio', name), 'utf8');
  return !read('static/studio/billing.js').includes("Lane S0's stub draws nothing")
    && read('templates/studio/index.html').includes("studio/billing.js");
}

test('release 4 (round 1, RL-r1-0-3): with billing on, verifyDocument uploads on the preview and passes the price line, the one charge, the Billing view and the menu views - and without billing.js fails the two the page draws', async t => {
  if (playwrightMissing()) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  if (!pageBills()) {
    t.skip("lane CU's page and lane CB's billing.js are not on this branch: judged at the integration head's browser gate");
    return;
  }
  const kit = await browserKit(t);
  const { request: playwrightRequest } = require(walk.PLAYWRIGHT);
  const anonymous = await playwrightRequest.newContext();
  t.after(() => anonymous.dispose());
  const run = async setup => {
    const context = await kit.browser.newContext({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true,
      extraHTTPHeaders: { 'X-Preview-Billing': 'prepaid' } });
    t.after(() => context.close());
    const page = await context.newPage();
    if (setup) await setup(page);
    assert.equal((await page.request.post(`${kit.base}/__preview__/reset`)).status(), 204);
    const session = await (await page.request.get(`${kit.base}/api/session`, { headers: walk.CLIENT_HEADERS })).json();
    assert.ok(session.billing && typeof session.billing === 'object', 'the session read through the context carries a billing block');
    const out = scratch();
    const scan = () => walk.scanContext({ allowed: [new URL(kit.base).host] });
    const ctx = { base: kit.base, deadlineSeconds: 120, session, idleStays: 0, out, docDir: out, scan: scan(),
      hits: { json: [], header: [], dom: [], file: [], bundle: [] }, contract: new Set() };
    const file = path.join(out, 'synthetic-walk-note.txt');
    fs.writeFileSync(file, 'SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT\nDate of service: 2026-11-05\nColonoscopy with polypectomy.\n');
    const doc = walk.documentsOf(file, { serviceDate: null, insurance: 'medicare' })[0];
    const api = await walk.readBillingApi(page, ctx, scan());
    const record = await walk.verifyDocument(page, ctx, { anonymous }, doc, { mode: 'upload' });
    const status = id => (record.checks.find(item => item.id === id) || {}).status;
    return { record, api, session, status };
  };
  const on = await run(null);
  assert.deepEqual(failed(walk.billingApiChecks(on.session, on.api.summary)), []);
  assert.deepEqual(failed(walk.billingCsvChecks(on.session, on.api.csv)), []);
  // round 2 (RL-r2-0-3): and the activity CSV read again after the upload lists its charge once, as J3 writes it
  for (const id of ['billing.price_line', 'billing.charge', 'billing.charge.once', 'billing.csv.charge', 'scan.billing.later',
    'billing.view', 'viewport.390.views']) {
    assert.equal(on.status(id), 'pass', `${id}: ${JSON.stringify(on.record.checks.find(item => item.id === id))}`);
  }
  assert.deepEqual(on.record.checks.filter(item => /\.completed$/.test(item.id) && item.status === 'fail'), []);
  // the negative: CB's billing.js answered as an empty script - the price line and the Billing view are gone, and the walk
  // says so (the charge is the server's, so it still passes)
  const without = await run(page => page.route('**/static/studio/billing.js', route => route.fulfill({ status: 200,
    contentType: 'text/javascript; charset=utf-8', body: "'use strict';\n" })));
  for (const id of ['billing.price_line', 'billing.view']) {
    assert.equal(without.status(id), 'fail', `${id}: ${JSON.stringify(without.record.checks.find(item => item.id === id))}`);
  }
  assert.equal(without.status('billing.charge'), 'pass');
  // RL-r1-0-2's false green, which only a page drawing both shows: a menu entry and a sidebar line the page drew itself,
  // the view never registered, so #billing falls back to the Overview - whose newest list names a document. The walk
  // must not read that as the Billing view listing it.
  const context = await kit.browser.newContext({ viewport: { width: 1440, height: 1000 }, extraHTTPHeaders: { 'X-Preview-Billing': 'prepaid' } });
  t.after(() => context.close());
  const page = await context.newPage();
  await page.route('**/static/studio/billing.js', route => route.fulfill({ status: 200, contentType: 'text/javascript; charset=utf-8',
    body: "'use strict';\nconst entry = document.createElement('a');\nentry.href = '#billing';\nentry.textContent = 'Billing';\n"
      + "document.getElementById('mainNav')?.appendChild(entry);\nconst line = document.getElementById('billingLine');\n"
      + "if (line) line.textContent = '$32.00 available';\n" }));
  assert.equal((await page.request.post(`${kit.base}/__preview__/reset`)).status(), 204);
  const session = await (await page.request.get(`${kit.base}/api/session`, { headers: walk.CLIENT_HEADERS })).json();
  const [newest] = (await (await page.request.get(`${kit.base}/api/encounters?list=recent`, { headers: walk.CLIENT_HEADERS })).json()).encounters;
  const ctx = { base: kit.base, session, scan: walk.scanContext({ allowed: [new URL(kit.base).host] }),
    hits: { json: [], header: [], dom: [], file: [], bundle: [] } };
  const read = await walk.readBillingView(page, ctx, null);
  assert.equal(read.menu, true, JSON.stringify(read));
  assert.equal(read.line, '$32.00 available', JSON.stringify(read));
  assert.ok((await page.evaluate(() => document.querySelector('#main')?.innerText || '')).includes(newest.title),
    'the route fell back to a view naming the newest document');
  const [result] = walk.billingViewChecks(session, read, { title: newest.title });
  assert.equal(result.status, 'fail', result.reason);
  assert.match(result.reason, /the route fell back/);
});

// The billing block of a prepaid practice that can upload, as GET /api/session serves it (J1)
function billingBlock(fields = {}) {
  return { method: 'prepaid', price_cents: 800, balance_cents: 0, held_cents: 0, credit_limit_cents: 1600,
    credit_used_cents: 0, available_cents: 1600, documents_left: 2, state: 'low', paused: null, can_upload: true,
    can_act: false, bill: null, unpaid_bill: null, funds_request: null, ...fields };
}

function billingSession(block = billingBlock()) {
  return { workspace: { id: 'fa000000-0000-4000-8000-000000000002', name: 'Gastroenterology', specialty: 'Gastroenterology', time_zone: 'America/Los_Angeles' },
    billing: block };
}

function ledgerEntry(kind, documentId, fields = {}) {
  return { id: crypto.randomUUID(), at: '2026-11-30T09:00:00Z', kind, text: { document_charge: 'Document', not_charged: 'Not charged',
    refund: 'Refund from CPT Studio', payment: 'Payment received' }[kind] || kind, detail: null,
  document: documentId === null ? null : { id: documentId, title: 'Synthetic walk note' }, amount_cents: kind === 'document_charge' ? -800 : 0,
  on_bill: false, bill_period: null, balance_after_cents: -800, ...fields };
}

test('release 4 (section R): the console\'s billing pages, its export, the spending export and the five billing acts are probed 404 to the customer', async () => {
  const id = 'e5c1d3a2-1111-4222-8333-944455556666';
  for (const where of ['/ops/billing', '/ops/billing/export.csv', `/ops/billing/${id}`, '/ops/spending/export.csv']) {
    assert.ok(walk.OPS_GET_PATHS(id).includes(where), where);
  }
  for (const act of ['bonus', 'refund', 'method', 'payment', 'credit-limit']) {
    assert.ok(walk.OPS_POST_PATHS(id).includes(`/ops/billing/${id}/${act}`), act);
  }
  // probeOps asks for the member's own practice's account page by its real id, beside its workspace's page and the
  // three acts on its own account: five probes by own ids, each 404
  const session = { workspace: { id: 'fa000000-0000-4000-8000-000000000002' }, user: { id: 'fa000000-0000-4000-8000-000000000001' } };
  const asked = [];
  const answer = (status, body = '') => ({ status: () => status, json: async () => JSON.parse(body || 'null'), text: async () => body });
  const request = {
    get: async url => {
      asked.push(['GET', new URL(url).pathname]);
      return new URL(url).pathname === '/api/session' ? answer(200, JSON.stringify(session)) : answer(404);
    },
    post: async url => {
      asked.push(['POST', new URL(url).pathname]);
      return answer(404);
    },
  };
  const page = { request, context: () => ({ cookies: async () => [{ name: '__Host-cptstudio_csrf', value: 'synthetic-token' }] }) };
  const found = await walk.probeOps(page, { base: BASE }, { get: async () => answer(404) }, { id });
  assert.equal(found.ownIds.probed, walk.OWN_ID_PROBES);
  assert.ok(found.probes.some(probe => probe.path === '/ops/billing/<own workspace>' && probe.customer === 404));
  assert.ok(asked.some(([method, where]) => method === 'GET' && where === `/ops/billing/${session.workspace.id}`));
  for (const act of ['bonus', 'refund', 'method', 'payment', 'credit-limit']) {
    assert.ok(found.probes.some(probe => probe.method === 'POST' && probe.path === `/ops/billing/<unknown id>/${act}`), act);
  }
  assert.deepEqual(failed(walk.opsChecks(found)), []);
  // a console billing page that answers the customer fails the check
  const open = { ...found, probes: found.probes.map(probe => (probe.path === '/ops/billing' ? { ...probe, customer: 200 } : probe)) };
  assert.deepEqual(failed(walk.opsChecks(open)), ['ops.customer_404']);
});

test('release 4 (J1): the walk uploads only for a practice that can pay - billing off goes on as release 3, a paused practice is refused', () => {
  assert.deepEqual(walk.billingFundedChecks(billingSession(null)).map(item => [item.id, item.status]), [['billing.funded', 'skip']]);
  const ok = walk.billingFundedChecks(billingSession());
  assert.deepEqual(ok.map(item => [item.id, item.status]), [['billing.funded', 'pass']]);
  assert.match(ok[0].reason, /prepaid, low, 2 document\(s\) left, \$8\.00 a document/);
  for (const block of [billingBlock({ state: 'paused', paused: 'funds', can_upload: false, documents_left: 0 }),
    billingBlock({ method: 'monthly', state: 'paused', paused: 'bill_overdue', can_upload: false, available_cents: null, documents_left: null }),
    billingBlock({ can_upload: false }), billingBlock({ price_cents: 0 }), billingBlock({ can_upload: 'yes' })]) {
    const refused = walk.billingFundedChecks(billingSession(block));
    assert.equal(refused[0].status, 'fail', JSON.stringify(block));
    assert.match(refused[0].reason, /fund it with manage billing-grant before the walk/);
  }
  // under record nothing is refused for money: figures that read paused, with the server admitting the upload, go on
  assert.equal(walk.billingFundedChecks(billingSession(billingBlock({ state: 'paused', paused: 'funds', documents_left: 0 })))[0].status, 'pass');
  assert.equal(walk.billingFundedChecks({ workspace: {} })[0].status, 'fail');  // no billing key: not known, never off
  assert.equal(walk.billingFundedChecks(null)[0].status, 'fail');
  // the evidence keeps figures and fixed words only
  assert.deepEqual(walk.billingRecord(billingSession(null)), null);
  assert.deepEqual(Object.keys(walk.billingRecord(billingSession())), ['method', 'price_cents', 'balance_cents', 'held_cents',
    'credit_limit_cents', 'credit_used_cents', 'available_cents', 'documents_left', 'state', 'paused', 'can_upload', 'can_act']);
  assert.deepEqual(walk.billingRecord({}), { unknown: true });
});

test('release 4 (J2, J3): GET /api/billing and its CSV are judged by the session - 404 while off, the contract\'s answer and the CSV\'s header while on', () => {
  const off = billingSession(null);
  assert.deepEqual(failed(walk.billingApiChecks(off, { status: 404, json: { error: 'Not found.' } })), []);
  assert.deepEqual(failed(walk.billingCsvChecks(off, { status: 404 })), []);
  for (const answer of [{ status: 200, json: {} }, { status: 404, json: { error: 'Not found.', details: {} } }, { status: 501, json: null }]) {
    assert.deepEqual(failed(walk.billingApiChecks(off, answer)), ['billing.api'], JSON.stringify(answer));
  }
  assert.deepEqual(failed(walk.billingCsvChecks(off, { status: 200 })), ['billing.csv']);
  const on = billingSession();
  const summary = { billing: billingBlock(), ledger: [ledgerEntry('document_charge', 'e1')], next: null, bills: [], funds_requests: [],
    workspace: on.workspace.id };
  assert.deepEqual(failed(walk.billingApiChecks(on, { status: 200, json: summary })), []);
  for (const json of [{ ...summary, workspace: 'fa000000-0000-4000-8000-000000000003' }, { ...summary, credits: 2 },
    { ...summary, ledger: [{ ...summary.ledger[0], kind: 'credit' }] }]) {
    assert.deepEqual(failed(walk.billingApiChecks(on, { status: 200, json })), ['billing.api'], JSON.stringify(json).slice(0, 80));
  }
  assert.deepEqual(failed(walk.billingApiChecks(on, { status: 404, json: { error: 'Not found.' } })), ['billing.api']);
  const csv = { status: 200, type: 'text/csv; charset=utf-8', disposition: 'attachment; filename="cpt-studio-billing-2026-11-30.csv"',
    text: 'When,What,Document,Amount,On the monthly bill,Balance after\r\n2026-11-30 09:00 UTC,Document,"Synthetic, walk",-8.00,No,-8.00\r\n' };
  const read = walk.billingCsvChecks(on, csv);
  assert.deepEqual(failed(read), []);
  assert.match(read[0].reason, /a CSV of 1 row\(s\)/);
  for (const broken of [{ ...csv, status: 404 }, { ...csv, type: 'text/plain' }, { ...csv, disposition: 'inline' },
    { ...csv, disposition: 'attachment; filename="billing.csv"' },
    { ...csv, text: 'When,What,Document,Credit,Debit,Balance after\r\n' }, { ...csv, text: '' }]) {
    assert.deepEqual(failed(walk.billingCsvChecks(on, broken)), ['billing.csv'], JSON.stringify(broken).slice(0, 90));
  }
  // a session with no billing key judges nothing: a failure, never read as off
  assert.deepEqual(failed(walk.billingApiChecks({}, { status: 404, json: { error: 'Not found.' } })), ['billing.api']);
  assert.deepEqual(failed(walk.billingCsvChecks({}, { status: 404 })), ['billing.csv']);
  // the walk holds GET /api/billing's answer to the contract wherever it reads it (the page's own reads included)
  assert.equal(walk.contractFor('GET /api/billing'), 'billing');
  assert.equal(walk.contractFor('GET /api/billing (page)'), 'billing');
  assert.equal(walk.contractFor('GET /api/billing/activity.csv'), null);
});

test('release 4 (R4-2): a document is charged once, minus its price, when its first round is written done, and never when it failed or was stopped', () => {
  const enc = { id: 'e5c1d3a2-1111-4222-8333-944455556666', title: 'Synthetic walk note' };
  const other = ledgerEntry('document_charge', 'e5c1d3a2-1111-4222-8333-000000000000');
  assert.deepEqual(walk.chargeProblems([ledgerEntry('document_charge', enc.id), other], enc, 800, 'done'), []);
  assert.deepEqual(walk.chargeProblems([ledgerEntry('document_charge', enc.id, { on_bill: true, bill_period: '2026-11-01',
    balance_after_cents: null })], enc, 800, 'done'), []);  // on a monthly bill: the same one charge
  const wrong = [
    [[other], /0 charge row\(s\) name the document, not one/],
    [[ledgerEntry('document_charge', enc.id), ledgerEntry('document_charge', enc.id)], /2 charge row\(s\)/],
    [[ledgerEntry('document_charge', enc.id, { amount_cents: -700 })], /its charge is -700 cents, not -800/],
    [[ledgerEntry('document_charge', enc.id, { amount_cents: 800 })], /its charge is 800 cents/],
    [[ledgerEntry('document_charge', enc.id, { text: 'Charged' })], /its charge reads "Charged"/],
    [[ledgerEntry('document_charge', enc.id, { document: { id: enc.id, title: 'Another note' } })], /not the document's title/],
    [[ledgerEntry('document_charge', enc.id), ledgerEntry('not_charged', enc.id)], /1 not-charged row\(s\) name a document whose first round was written done/],
    [[ledgerEntry('document_charge', enc.id), ledgerEntry('payment', enc.id)], /rows of kinds payment name the document/],
  ];
  for (const [ledger, said] of wrong) {
    assert.match(walk.chargeProblems(ledger, enc, 800, 'done').join('; '), said);
  }
  // a refund of the document is an operator's act after its charge, never a second charge
  assert.deepEqual(walk.chargeProblems([ledgerEntry('refund', enc.id, { amount_cents: 800 }), ledgerEntry('document_charge', enc.id)], enc, 800, 'done'), []);
  for (const phase of ['failed', 'stopped']) {
    assert.deepEqual(walk.chargeProblems([ledgerEntry('not_charged', enc.id)], enc, 800, phase), [], phase);
    assert.match(walk.chargeProblems([ledgerEntry('not_charged', enc.id), ledgerEntry('document_charge', enc.id)], enc, 800, phase).join('; '),
      /1 charge row\(s\) name a document no round of which was written done/);
    assert.match(walk.chargeProblems([], enc, 800, phase).join('; '), /0 not-charged row\(s\)/);
  }
  assert.deepEqual(walk.chargeProblems(null, enc, 800, 'done'), ['GET /api/billing served no ledger']);
  // the price is the one stored at upload (the session's), whatever it is
  assert.deepEqual(walk.chargeProblems([ledgerEntry('document_charge', enc.id, { amount_cents: -1250 })], enc, 1250, 'done'), []);
});

test('release 4 (CONTRACT D): the upload dialog\'s price line names the price while billing is on, and is empty while off', () => {
  const on = billingSession();
  assert.deepEqual(failed(walk.priceLineChecks(on, 'The price of this document is $8.00. You are charged when the coding review finishes.')), []);
  for (const line of [null, '', '   ', 'The price of this document is $8.', 'Free']) {
    assert.deepEqual(failed(walk.priceLineChecks(on, line)), ['billing.price_line'], String(line));
  }
  assert.deepEqual(failed(walk.priceLineChecks(billingSession(billingBlock({ price_cents: 1250 })), 'The price of this document is $12.50.')), []);
  const off = billingSession(null);
  assert.deepEqual(failed(walk.priceLineChecks(off, null)), []);  // the slot not drawn
  assert.deepEqual(failed(walk.priceLineChecks(off, '  ')), []);
  assert.deepEqual(failed(walk.priceLineChecks(off, 'The price of this document is $8.00.')), ['billing.price_line']);
  assert.deepEqual(failed(walk.priceLineChecks({}, '')), ['billing.price_line']);
});

test('release 4 (CONTRACT D): the Billing view - the menu entry, the sidebar line and the document listed - is read while billing is on', () => {
  const enc = { id: 'f1000000-0000-4000-8000-0000000000cc', title: 'Synthetic walk note' };
  // round 3 of lane RL (RL-r3-0-1): the document is listed by its own row - its link, seen, reading its title (`row`)
  const view = { menu: true, line: 'Using credit: $8.00 of $16.00', text: 'Billing · Account activity · Document Synthetic walk note -$8.00',
    row: 'Synthetic walk note' };
  assert.deepEqual(failed(walk.billingViewChecks(billingSession(), view, enc)), []);
  for (const [broken, said] of [[{ ...view, menu: false }, /no menu entry "Billing"/], [{ ...view, line: '' }, /#billingLine is empty/],
    [{ ...view, line: null }, /#billingLine is empty/], [{ ...view, text: '' }, /drew nothing/],
    [{ ...view, text: null }, /the route fell back/],
    [{ ...view, row: null }, /does not list the document: it draws no row linking to it/],
    [(({ row, ...rest }) => rest)(view), /does not list the document: it draws no row linking to it/],
    [{ ...view, row: '' }, /does not list the document: its row linking to it is not seen/],
    [{ ...view, row: 'Another synthetic note' }, /does not list the document: its row linking to it does not read its title/]]) {
    const read = walk.billingViewChecks(billingSession(), broken, enc);
    assert.deepEqual(failed(read), ['billing.view']);
    assert.match(read[0].reason, said);
  }
  // billing off (G1; round 1, RL-r1-0-6): the sidebar line empty or not drawn passes; any line there fails, money or not,
  // as the upload dialog's price line does (priceLineChecks)
  for (const line of [null, '', '   ']) {
    assert.deepEqual(failed(walk.billingViewChecks(billingSession(null), { ...view, line }, enc)), [], String(line));
    assert.equal(walk.billingViewChecks(billingSession(null), { ...view, line }, enc)[0].status, 'pass', String(line));
  }
  for (const line of ['$0.00 available', view.line]) {
    const read = walk.billingViewChecks(billingSession(null), { ...view, line }, enc);
    assert.deepEqual(failed(read), ['billing.view'], line);
    assert.match(read[0].reason, /billing is off and the sidebar's #billingLine reads/);
  }
  assert.equal(walk.billingViewChecks({}, view, enc)[0].status, 'fail');
  // the page-side reader: a menu entry linking to #billing, the sidebar line, and the text of the view's own root #billing
  // in #main (CONTRACT D) - never #main's own, which a route that fell back fills with another view (round 1, RL-r1-0-2)
  const page = ({ links = [], line = null, view: drawn = null, main = null } = {}) => {
    const element = text => (text === null ? null : seenElement(text));
    return { querySelectorAll: selector => (selector === 'a[href="#billing"]' ? links.map(element) : []),
      querySelector: selector => ({ '#billingLine': element(line), '#main #billing': element(drawn), '#main': element(main) }[selector] ?? null) };
  };
  assert.deepEqual(inPage(page({ links: ['  Billing\n'], line: ' $8.00  available ', view: 'Account activity:\n Synthetic walk note' }),
    walk.readBillingDom), { menu: true, line: '$8.00 available', text: 'Account activity: Synthetic walk note' });
  assert.deepEqual(inPage(page({ view: '' }), walk.readBillingDom), { menu: false, line: null, text: '' });
  // the route fell back (the Overview drawn, naming the document in its newest list; no #billing): never read as the view
  const fellBack = inPage(page({ links: ['Billing'], line: '$8.00 available', main: 'Overview Newest documents Synthetic walk note' }),
    walk.readBillingDom);
  assert.equal(fellBack.text, null);
  assert.deepEqual(failed(walk.billingViewChecks(billingSession(), fellBack, enc)), ['billing.view']);
  assert.match(walk.billingViewChecks(billingSession(), fellBack, enc)[0].reason, /the route fell back/);
  assert.equal(inPage(page({ links: ['Billing history'] }), walk.readBillingDom).menu, true);
  assert.equal(inPage(page({ links: ['Bills'] }), walk.readBillingDom).menu, false);  // the word Billing, whole
  assert.deepEqual(walk.MENU_VIEWS, ['#workspace', '#documents', '#queue', '#billing']);
  // round 3 of lane RL (RL-r3-0-1): given the document's id, the reader reads its own row - the first seen link to its
  // page inside the view's root, a[href="#doc/<id>"] - and never one of another document, whatever its title
  const rowLink = (id, text, fields) => ({ id, element: seenElement(text, fields) });
  const rowsPage = (rows, drawn = 'Billing · Account activity · Document Synthetic walk note -$8.00') => {
    const base = page({ links: ['Billing'], line: '$8.00 available', view: drawn });
    return { ...base, querySelectorAll: selector => {
      const linked = /^#main #billing a\[href="#doc\/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"\]$/.exec(selector);
      if (linked) return rows.filter(item => item.id === linked[1]).map(item => item.element);
      // a selector built from anything but a document's id is refused, as a browser refuses a broken one
      if (selector.startsWith('#main #billing')) throw new Error(`a selector this page cannot answer: ${selector}`);
      return base.querySelectorAll(selector);
    } };
  };
  const OTHER = 'f2000000-0000-4000-8000-0000000000dd';
  const rowOf = (rows, id = enc.id) => inPage(rowsPage(rows), () => walk.readBillingDom(id)).row;
  assert.equal(rowOf([rowLink(enc.id, ' Synthetic walk  note\n')]), 'Synthetic walk note');
  assert.equal(rowOf([rowLink(OTHER, 'Synthetic walk note')]), null);  // an earlier document's row of the same title
  assert.equal(rowOf([rowLink(enc.id, 'Synthetic walk note', { opacity: 0 }), rowLink(OTHER, 'Synthetic walk note')]), '');
  assert.equal(rowOf([rowLink(enc.id, 'Synthetic walk note', { shown: false }), rowLink(enc.id, 'Synthetic walk note')]), 'Synthetic walk note');
  assert.equal(rowOf([rowLink('#doc/x" i], a[href', 'Synthetic walk note')], '#doc/x" i], a[href'), null);  // no selector from a non-id
  assert.equal(rowOf([rowLink(enc.id.toUpperCase(), 'Synthetic walk note')], enc.id.toUpperCase()), null);
  assert.ok(!('row' in inPage(rowsPage([rowLink(enc.id, 'Synthetic walk note')]), walk.readBillingDom)));  // no id: no row
  for (const [rows, status] of [[[rowLink(enc.id, 'Synthetic walk note')], 'pass'], [[rowLink(OTHER, 'Synthetic walk note')], 'fail'],
    [[rowLink(enc.id, 'Synthetic walk note', { box: [10, 10, 1, 1] }), rowLink(OTHER, 'Synthetic walk note')], 'fail']]) {
    const read = inPage(rowsPage(rows), () => walk.readBillingDom(enc.id));
    assert.equal(walk.billingViewChecks(billingSession(), read, enc)[0].status, status, JSON.stringify(read));
  }
});

test('release 4 (round 1, RL-r1-0-2): every menu view is measured only once its route drew it - #billing its own root, and only while billing is on', async () => {
  const size = { width: 390, client_width: 390, scroll_width: 390 };
  const views = { '#workspace': size, '#documents': size, '#queue': size, '#billing': { ...size, drawn: true } };
  assert.deepEqual(failed(walk.menuViewsChecks(views)), []);
  assert.match(walk.menuViewsChecks(views)[0].reason, /^#workspace, #documents, #queue, #billing: no sideways scroll/);
  const fell = walk.menuViewsChecks({ ...views, '#billing': { ...size, drawn: false } });
  assert.deepEqual(failed(fell), ['viewport.390.views']);
  assert.match(fell[0].reason, /#billing drew no view of its own: the route fell back/);
  assert.match(walk.menuViewsChecks({ ...views, '#queue': { ...size, scroll_width: 420 } })[0].reason, /#queue is 420 px wide/);
  const off = { '#workspace': size, '#documents': size, '#queue': size };  // billing off: no Billing view was measured
  assert.deepEqual(failed(walk.menuViewsChecks(off)), []);
  assert.match(walk.menuViewsChecks(off)[0].reason, /^#workspace, #documents, #queue: no sideways scroll/);
  // the REAL measureMenuViews on a page stood in for: what it visits, and what it reads of the Billing view's own root
  const visit = async (session, drawn) => {
    const visited = [];
    const page = { setViewportSize: async () => {}, waitForTimeout: async () => {}, goto: async url => { visited.push(new URL(url).hash); },
      evaluate: async fn => (fn === walk.measureViewport ? { ...size } : fn === walk.billingViewDrawn ? drawn
        : fn === walk.collectDomStrings ? [] : {}) };
    const ctx = { base: 'http://127.0.0.1:9', session, scan: walk.scanContext({}), hits: { dom: [] } };
    return { measured: await walk.measureMenuViews(page, ctx), visited };
  };
  const on = await visit(billingSession(), false);
  assert.deepEqual(on.visited, ['#workspace', '#documents', '#queue', '#billing']);
  assert.equal(on.measured['#billing'].drawn, false);
  assert.deepEqual(failed(walk.menuViewsChecks(on.measured)), ['viewport.390.views']);
  assert.equal((await visit(billingSession(), true)).measured['#billing'].drawn, true);
  const offRun = await visit(billingSession(null), false);
  assert.deepEqual(offRun.visited, ['#workspace', '#documents', '#queue']);  // no Billing view to measure while off (G1)
  assert.deepEqual(Object.keys(offRun.measured), ['#workspace', '#documents', '#queue']);
  // the page-side reader of the view's own root: shown, inside #main
  const root = shown => ({ querySelector: selector => (selector === '#main #billing' ? seenElement('Billing', { shown }) : null) });
  assert.equal(inPage(root(true), walk.billingViewDrawn), true);
  assert.equal(inPage(root(false), walk.billingViewDrawn), false);
  assert.equal(inPage({ querySelector: () => null }, walk.billingViewDrawn), false);
});

// verifyDocument's whole run on a page stood in for (no browser): each reader the walk evaluates answers what the test
// says the page draws - the sidebar's #billingLine (`sidebarLine`) and the dialog's price line among them - and each
// request what the server would (one document, its round done with nothing to review; the billing routes 404 while off).
async function standInRun({ billing = null, sidebarLine = '', priceLine = '' } = {}) {
  const base = 'http://127.0.0.1:9';
  const id = '11111111-2222-4333-8444-555555555555';
  const title = 'Synthetic walk note';
  const reply = (status, json, url) => {
    const body = json === undefined ? '' : JSON.stringify(json);
    return { status: () => status, ok: () => status < 400, text: async () => body, json: async () => JSON.parse(body),
      headers: () => ({ 'content-type': 'application/json' }), url: () => url, request: () => ({ method: () => 'POST' }) };
  };
  const locator = () => {
    const self = { first: () => self, nth: () => self, last: () => self, locator: () => self, filter: () => self, click: async () => {},
      waitFor: async () => {}, isVisible: async () => false, count: async () => 0, check: async () => {}, fill: async () => {},
      textContent: async () => '', getAttribute: async () => null, all: async () => [] };
    return self;
  };
  const enc = { id, title, progress: { phase: 'done' }, round: { number: 1 }, codes: [], questions: [], answers: [], diagnoses: [] };
  const ledger = [{ id: 'fb000000-0000-4000-8000-000000000001', at: '2026-11-30T00:00:00Z', kind: 'document_charge', text: 'Document',
    detail: null, document: { id, title }, amount_cents: -800, on_bill: false, bill_period: null, balance_after_cents: 800 }];
  const evaluated = [];
  let url = `${base}/`;
  const page = {
    url: () => url, goto: async to => { url = to; }, reload: async () => {}, locator, keyboard: { press: async () => {} },
    setInputFiles: async () => {}, fill: async () => {}, selectOption: async () => {}, check: async () => {}, click: async () => {},
    waitForFunction: async () => {}, waitForTimeout: async () => {}, setViewportSize: async () => {},
    waitForResponse: async () => reply(201, { id }, `${base}/api/encounters`),
    evaluate: async fn => {
      evaluated.push(fn.name);
      return { readPriceLine: priceLine, collectDomStrings: [], measureViewport: { width: 390, client_width: 390, scroll_width: 390 },
        readBillingDom: { menu: billing !== null, line: sidebarLine, text: billing === null ? null : `Billing Document ${title} -$8.00`,
          ...(billing === null ? {} : { row: title }) },
        billingViewDrawn: billing !== null, readEncounterDom: {} }[fn.name] ?? null;
    },
    request: {
      get: async to => {
        const where = new URL(to).pathname;
        if (where === `/api/encounters/${id}`) return reply(200, enc, to);
        if (where === '/api/billing' && billing !== null) {
          return reply(200, { billing, ledger, next: null, bills: [], funds_requests: [], workspace: 'fa000000-0000-4000-8000-000000000002' }, to);
        }
        return reply(404, { error: 'Not found.' }, to);
      },
      post: async () => { throw new Error('the stand-in page posts nothing'); },
    },
  };
  const out = scratch();
  const ctx = { base, admin: 'http://127.0.0.1:10', out, docDir: out, deadlineSeconds: 1, scan: null, hits: null, idleStays: 0,
    session: { billing, user: { label: 'Walk Member' }, workspace: { id: 'fa000000-0000-4000-8000-000000000002', name: 'Walk practice' } } };
  const doc = { name: 'walk.pdf', ext: '.pdf', sha256: '0'.repeat(64), size: 1, serviceDate: '2026-11-01', insurance: 'medicare',
    file: path.join(out, 'walk.pdf'), text: 'Synthetic walk note text', title };
  const anonymous = { get: async to => reply(404, { error: 'Not found.' }, to), post: async to => reply(404, { error: 'Not found.' }, to) };
  const record = await walk.verifyDocument(page, ctx, { anonymous }, doc, {});
  return { record, evaluated };
}

test('release 4 (round 1, RL-r1-0-6): while billing is off a run reads the sidebar line where the page stands, and money there fails billing.view', async () => {
  for (const [line, status] of [['', 'pass'], [null, 'pass'], ['$0.00 available', 'fail'], ['$8.00 available, 1 document', 'fail']]) {
    const { record, evaluated } = await standInRun({ billing: null, sidebarLine: line });
    const view = record.checks.filter(item => item.id === 'billing.view');
    assert.equal(view.length, 1, `${line}: ${record.checks.map(item => item.id).join(' ')}`);
    assert.equal(view[0].status, status, `${line}: ${view[0].reason}`);
    assert.equal(evaluated.filter(name => name === 'readBillingDom').length, 1, String(line));
    // the billing steps ran whole (the stand-in page fails the bundle's and the ops probes' own steps: not billing's)
    assert.deepEqual(record.checks.filter(item => /^billing\./.test(item.id) && item.status === 'fail' && item.id !== 'billing.view'), []);
  }
  // billing on: the Billing view is read on its own route as before, once - never twice in one run
  const { record, evaluated } = await standInRun({ billing: billingBlock(), sidebarLine: '$24.00 available, 3 documents',
    priceLine: 'The price of this document is $8.00.' });
  assert.equal(record.checks.filter(item => item.id === 'billing.view').length, 1);
  assert.equal(record.checks.find(item => item.id === 'billing.view').status, 'pass', JSON.stringify(record.checks.find(item => item.id === 'billing.view')));
  assert.equal(evaluated.filter(name => name === 'readBillingDom').length, 1);
});

// J3's activity CSV of a ledger page, as lane BS's activity_csv writes it: When (the row's time), What (its text, then
// ': ' and its detail), Document (the title), Amount ('-8.00'), On the monthly bill ('' or the bill's month) and
// Balance after ('' when none), newest first, CR LF.
function j3Csv(ledger) {
  const amount = cents => `${cents < 0 ? '-' : ''}${Math.floor(Math.abs(cents) / 100)}.${String(Math.abs(cents) % 100).padStart(2, '0')}`;
  const cell = value => (/[",\r\n]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value);
  const rows = ledger.map(entry => [entry.at, entry.detail ? `${entry.text}: ${entry.detail}` : entry.text,
    entry.document ? entry.document.title : '', amount(entry.amount_cents), entry.on_bill ? String(entry.bill_period).slice(0, 7) : '',
    Number.isInteger(entry.balance_after_cents) ? amount(entry.balance_after_cents) : '']);
  return `${[walk.BILLING_CSV_HEADER, ...rows].map(row => row.map(cell).join(',')).join('\r\n')}\r\n`;
}

// A customer server stood in for (no browser, no network; synthetic values only), in the shape of standInRun's page and
// extended so a run makes its rounds (round 2 of lane RL, RL-r2-0-1): one document, its round 1 the upload's (done, one
// question asked), each answers send making the next round (done); GET /api/billing serves `billing` and the ledger
// `ledger(state)` gives at that moment, the CSV that ledger as J3 writes it (or `csv(state)`); the page's readers
// answer `view` (readBillingDom) and `drawn` (billingViewDrawn). `anonymous` and `door` are main()'s two request
// contexts, answering as the operator gate's positive control expects. `noBillingKey`: the session serves no billing key.
// Round 3 of lane RL (RL-r3-0-0): J2 paged as the server pages it - newest first, STAND_IN_PAGE rows a page, `next` the
// cursor of the page after (null on the last), `?before=<cursor>` that page - every cursor read kept in `s.reads` (null
// for a first page) and every billing read and send, in order, in `s.log`; the encounter carries its upload time
// (`created`) and its round's served times (`times(s)`: by default a round finished an hour ago; null serves none) and
// its round 1 the `phase` given. Round 3 (RL-r3-0-1): what each page function was waited for and evaluated with, by
// name and argument, in `s.waits` and `s.evaluated`.
const STAND_IN_ID = '11111111-2222-4333-8444-555555555555';
const STAND_IN_PAGE = 50;  // J2's LEDGER_PAGE (lane BC's billing.py)
const STAND_IN_CREATED = '2026-11-30T00:30:00Z';  // the stand-in document's upload: before every row charged(n) writes
const anHourAgo = () => ({ finished_at: new Date(Date.now() - 3600000).toISOString(), server_time: new Date().toISOString() });
function standInServer({ billing = billingBlock({ balance_cents: 800, available_cents: 2400, documents_left: 3, state: 'ok' }),
  ledger = () => [], csv = null, view = { menu: true, line: '$16.00 available, 2 documents', text: 'Billing · Account activity · Document Synthetic walk note -$8.00',
    row: 'Synthetic walk note' },
  drawn = true, noBillingKey = false, created = STAND_IN_CREATED, times = anHourAgo, phase = 'done' } = {}) {
  const base = 'http://127.0.0.1:9';
  const admin = 'http://127.0.0.2:9';
  const title = 'Synthetic walk note';
  const question = { id: 'q1', text: 'Was a polyp removed?' };
  const s = { round: 1, typed: null, url: `${base}/`, gets: [], posts: [], contexts: 0, reads: [], log: [], waits: [], evaluated: [] };
  const encounter = () => {
    const common = { id: STAND_IN_ID, title, created_at: created,
      progress: { phase: s.round === 1 ? phase : 'done', busy: false, ...(times ? times(s) : {}) }, codes: [], diagnoses: [] };
    if (s.round === 1) return { ...common, round: { number: 1, trigger: 'upload' }, questions: [{ ...question }], answers: [] };
    return { ...common, round: { number: s.round, trigger: 'answers' }, questions: [],
      answers: [{ kind: 'practice', question: question.text, answer: s.typed }] };
  };
  const reply = (status, json, url, { method = 'GET', body = null, type = 'application/json', text = null, headers = {} } = {}) => {
    const payload = text !== null ? text : (json === undefined ? '' : JSON.stringify(json));
    return { status: () => status, ok: () => status < 400, text: async () => payload, json: async () => JSON.parse(payload),
      headers: () => ({ 'content-type': type, ...headers }), url: () => url,
      request: () => ({ method: () => method, postDataJSON: () => body }) };
  };
  const session = () => ({ user: { id: 'fb000000-0000-4000-8000-000000000003', label: 'Walk Member' }, can_review: true, role: 'reviewer',
    acknowledgement: ACK, workspace: { id: 'fa000000-0000-4000-8000-000000000002', name: 'Walk practice', specialty: 'Gastroenterology', time_zone: 'America/Los_Angeles' },
    ...(noBillingKey ? {} : { billing }) });
  const billed = billing && !noBillingKey;
  const get = async to => {
    const where = new URL(to).pathname;
    s.gets.push(where);
    if (where === '/api/session') return reply(200, session(), to);
    if (where === `/api/encounters/${STAND_IN_ID}`) return reply(200, encounter(), to);
    if (where === '/api/billing' && billed) {
      const cursor = new URL(to).searchParams.get('before');
      s.reads.push(cursor);
      s.log.push(`GET /api/billing${cursor === null ? '' : `?before=${cursor}`}`);
      const start = cursor === null ? 0 : Number((/^c([0-9]+)$/.exec(cursor) || [])[1]);
      if (!Number.isInteger(start)) return reply(400, { error: 'That is not a page of this ledger.' }, to);
      const rows = ledger(s);
      const next = start + STAND_IN_PAGE < rows.length ? `c${start + STAND_IN_PAGE}` : null;
      return reply(200, { billing, ledger: rows.slice(start, start + STAND_IN_PAGE), next, bills: [], funds_requests: [],
        workspace: session().workspace.id }, to);
    }
    if (where === '/api/billing/activity.csv' && billed) {
      return reply(200, undefined, to, { type: 'text/csv; charset=utf-8', text: csv ? csv(s) : j3Csv(ledger(s)),
        headers: { 'content-disposition': 'attachment; filename="cpt-studio-billing-2026-11-30.csv"' } });
    }
    return reply(404, { error: 'Not found.' }, to);
  };
  const locator = selector => {
    const self = { first: () => self, nth: () => self, last: () => self, locator: inner => locator(`${selector} ${inner}`),
      filter: () => self, click: async () => {}, check: async () => {}, isVisible: async () => false, count: async () => 0,
      textContent: async () => '', getAttribute: async () => null, all: async () => [], evaluate: async () => null,
      fill: async value => { if (/textarea/.test(selector)) s.typed = value; },
      // the sign-in page's .form-error never shows; every other wait is met at once
      waitFor: async () => (selector === '.form-error' ? new Promise(() => {}) : undefined) };
    return self;
  };
  const responses = () => [
    reply(201, { id: STAND_IN_ID }, `${base}/api/encounters`, { method: 'POST' }),
    reply(201, {}, `${base}/api/encounters/${STAND_IN_ID}/answers`, { method: 'POST', body: { answers: [{ question_id: question.id, text: s.typed }] } }),
  ];
  const page = {
    url: () => s.url, goto: async to => { s.url = to; }, reload: async () => {}, locator, keyboard: { press: async () => {} },
    setInputFiles: async () => {}, fill: async () => {}, selectOption: async () => {}, check: async () => {}, click: async () => {},
    waitForFunction: async (fn, arg) => { s.waits.push([fn.name, arg]); return true; }, waitForTimeout: async () => {},
    setViewportSize: async () => {}, setDefaultTimeout: () => {}, on: () => {}, waitForURL: async () => { s.url = `${base}/`; },
    waitForResponse: async predicate => {
      const found = responses().find(response => predicate(response));
      if (!found) throw new Error('the stand-in page: no response matches the wait');
      const where = new URL(found.url()).pathname;
      s.posts.push(where);
      s.log.push(where.endsWith('/answers') ? 'POST answers' : `POST ${where}`);
      if (where === '/api/encounters') s.round = 1;  // a fresh upload: its first round, done
      else if (where.endsWith('/answers')) s.round += 1;  // the answers round: a new round, done
      return found;
    },
    evaluate: async (fn, arg) => (s.evaluated.push([fn.name, arg]), { readPriceLine: 'The price of this document is $8.00.', collectDomStrings: [],
      measureViewport: { width: 390, client_width: 390, scroll_width: 390 }, readBillingDom: view, billingViewDrawn: drawn,
      readEncounterDom: {} }[fn.name] ?? null),
    request: { get, post: async to => { s.posts.push(new URL(to).pathname); return reply(404, { error: 'Not found.' }, to, { method: 'POST' }); } },
  };
  const anonymous = {
    get: async to => {
      const url = new URL(to);
      if (url.origin === admin && url.pathname === '/ops/') return reply(302, undefined, to, { headers: { location: '/login/?next=%2Fops%2F' } });
      if (url.pathname === '/health/') return reply(200, { release: 'f'.repeat(40) }, to);
      return reply(404, { error: 'Not found.' }, to);
    },
    post: async to => reply(404, { error: 'Not found.' }, to, { method: 'POST' }),
    dispose: async () => {},
  };
  const door = {
    get: async to => {
      const url = new URL(to);
      if (url.pathname === '/login/') {
        return reply(200, undefined, to, { type: 'text/html', text: '<form><input type="hidden" name="csrfmiddlewaretoken" value="synthetic-token-1"></form>' });
      }
      if (url.pathname === '/ops/') return reply(302, undefined, to, { headers: { location: '/login/?next=%2Fops%2F' } });
      return reply(404, { error: 'Not found.' }, to);
    },
    post: async to => reply(200, undefined, to, { method: 'POST', type: 'text/html', text: '<p>The username or password is not correct.</p>' }),
    storageState: async () => ({ cookies: [] }),
    dispose: async () => {},
  };
  // main()'s request contexts in the order it makes them: nobody signed in, then the member at the admin door
  const nextContext = () => (s.contexts++ % 2 === 0 ? anonymous : door);
  return { s, page, anonymous, door, base, admin, title, session, nextContext };
}

// verifyDocument on the stand-in server: an upload (`mode` upload, `holdAnswers` as given) or the answers-file run
// (--encounter with --answers) that answers round 1's question - the run that makes the document's later round.
async function standInVerify(server, { mode = 'answers-file', holdAnswers = false } = {}) {
  const out = scratch();
  const text = 'SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT\nDate of service: 2026-11-05\n';
  const file = path.join(out, 'synthetic-walk-note.txt');
  fs.writeFileSync(file, text);
  const doc = { file, name: 'synthetic-walk-note.txt', title: server.title, ext: '.txt', mediaType: 'text/plain', data: Buffer.from(text),
    sha256: '0'.repeat(64), size: text.length, text, serviceDate: '2026-11-05', insurance: 'medicare' };
  const ctx = { base: server.base, admin: server.admin, out, docDir: out, deadlineSeconds: 5, idleStays: 0, session: server.session() };
  const opts = mode === 'answers-file' ? { mode, encounter: STAND_IN_ID, answersFile: { schema: walk.ANSWERS_SCHEMA, encounter: STAND_IN_ID,
    round: 1, use_all_found: false, service_date: null, answers: [{ question_id: 'q1', text: 'Yes, one polyp was removed.' }] } }
    : { mode, holdAnswers };
  return walk.verifyDocument(server.page, ctx, { anonymous: server.anonymous }, doc, opts);
}

const billingStatuses = record => Object.fromEntries(record.checks.filter(item => /^billing\./.test(item.id)).map(item => [item.id, item.status]));
const charged = n => ledgerEntry('document_charge', STAND_IN_ID, { id: `fc000000-0000-4000-8000-00000000000${n}`, at: `2026-11-30T0${n}:00:00Z`,
  balance_after_cents: 1600 - 800 * n });

test('release 4 (round 2, RL-r2-0-1): the answers-file run judges the later round it makes - never a second charge, the Billing view listing the document the ledger names', async () => {
  const VIEW = { menu: true, line: '$16.00 available, 2 documents', text: 'Billing · Account activity · Document Synthetic walk note -$8.00',
    row: 'Synthetic walk note' };  // round 3 of lane RL (RL-r3-0-1): the document's own row, read by its link
  const cases = [
    ['charged once by round 1', () => [charged(1)], VIEW, { 'billing.charge.once': 'pass', 'billing.view': 'pass' }],
    ['charged again when the answers round settles', s => (s.round >= 2 ? [charged(2), charged(1)] : [charged(1)]), VIEW,
      { 'billing.charge.once': 'fail', 'billing.view': 'pass' }],
    // R4-2: a document uploaded while billing was off is never billable - no row names it, the view lists it nowhere
    ['never billable (uploaded while billing was off)', () => [], { ...VIEW, text: 'Billing · Account activity', row: null },
      { 'billing.charge.once': 'pass', 'billing.view': 'pass' }],
    ['a view drawn without its menu entry, sidebar line or document', () => [charged(1)], { menu: false, line: '', text: 'Billing · Account activity' },
      { 'billing.charge.once': 'pass', 'billing.view': 'fail' }],
    ['a view that does not list the charged document', () => [charged(1)], { ...VIEW, text: 'Billing · Account activity', row: null },
      { 'billing.charge.once': 'pass', 'billing.view': 'fail' }],
  ];
  for (const [label, ledger, view, want] of cases) {
    const server = standInServer({ ledger, view });
    const record = await standInVerify(server);
    // the run made its round: the file's answer sent, round 2 (answers) recorded
    assert.ok(server.s.posts.includes(`/api/encounters/${STAND_IN_ID}/answers`), label);
    assert.deepEqual(record.rounds.map(round => round && round.number), [1, 2], label);
    assert.deepEqual(billingStatuses(record), want, `${label}: ${JSON.stringify(record.checks.filter(item => /^billing\./.test(item.id)))}`);
    assert.equal(record.billing.price_cents, 800, label);
    assert.equal(record.billing.charges, ledger(server.s).filter(row => row.kind === 'document_charge').length, label);
  }
  // the view's reasons, each named
  const bad = await standInVerify(standInServer({ ledger: () => [charged(1)], view: { menu: false, line: '', text: 'Billing · Account activity' } }));
  const reason = bad.checks.find(item => item.id === 'billing.view').reason;
  for (const said of [/no menu entry "Billing"/, /#billingLine is empty/, /does not list the document/]) assert.match(reason, said);
  // the upload run is judged as before: one charge after a held round 1, and its own answers round charging again fails
  // (its ledger names the document once it is uploaded; round 2 of lane RL, RL-r2-0-3, reads the CSV around the upload)
  const uploaded = s => s.posts.includes('/api/encounters');
  const held = await standInVerify(standInServer({ ledger: s => (uploaded(s) ? [charged(1)] : []) }), { mode: 'upload', holdAnswers: true });
  assert.deepEqual(billingStatuses(held), { 'billing.price_line': 'pass', 'billing.charge': 'pass', 'billing.charge.once': 'pass',
    'billing.csv.charge': 'pass', 'billing.view': 'pass' });
  const again = await standInVerify(standInServer({ ledger: s => (!uploaded(s) ? [] : s.round >= 2 ? [charged(2), charged(1)] : [charged(1)]) }),
    { mode: 'upload' });
  assert.equal(billingStatuses(again)['billing.charge.once'], 'fail');
  assert.equal(billingStatuses(again)['billing.csv.charge'], 'fail');
});

// Round 3 of lane RL (RL-r3-0-0): ledger rows of other documents, at a moment `ms` after 2026-11-30T00:00:00Z - the
// stand-in document was uploaded at 00:30 (STAND_IN_CREATED), charged(1) is at 01:00 and charged(2) at 02:00. `newer(n)`:
// n other documents' charges between charged(1) and charged(2), newest first; `older(n)`: n rows from before the upload.
const ledgerAt = ms => new Date(Date.parse('2026-11-30T00:00:00Z') + ms).toISOString();
const otherDocument = i => `ab000000-0000-4000-8000-${String(i).padStart(12, '0')}`;
const otherCharge = (i, at) => ledgerEntry('document_charge', otherDocument(i), { id: `fd000000-0000-4000-8000-${String(i).padStart(12, '0')}`,
  at, document: { id: otherDocument(i), title: `Other synthetic note ${i}` } });
const newer = n => Array.from({ length: n }, (_, i) => otherCharge(i + 1, ledgerAt(3600000 + (i + 1) * 60000))).reverse();
const older = n => Array.from({ length: n }, (_, i) => otherCharge(1000 + i, ledgerAt(-(i + 1) * 60000)));
const chargeOnce = record => record.checks.find(item => item.id === 'billing.charge.once') || {};

test('release 4 (round 3, RL-r3-0-0): the answers-file run counts the document\'s charges on every page of J2 back to its upload, before its round and after it - the same count wanted, so the walk\'s round charges a never-billable document nothing and a second charge is seen wherever the first sits', async () => {
  const run = async (label, options) => {
    const server = standInServer(options);
    const record = await standInVerify(server);
    assert.deepEqual(record.rounds.map(round => round && round.number), [1, 2], `${label}: the run made its round`);
    return { server, record, once: chargeOnce(record) };
  };
  // (a) uploaded while billing was off, so no row names it before the round (R4-2: never billable), and its answers
  // round charged: round 2's "at most one" passed it
  const a = await run('never billable, charged by its answers round', { ledger: s => (s.round >= 2 ? [charged(2)] : []) });
  assert.equal(a.once.status, 'fail', a.once.reason);
  assert.equal(a.once.reason, '1 charge row(s) after 2 round(s), 0 before the walk\'s round: the same wanted - later rounds are free');
  assert.deepEqual([a.record.billing.charges, a.record.billing.charges_before], [1, 0]);
  // the count before was read before the answers were sent
  const firstRead = a.server.s.log.findIndex(entry => entry.startsWith('GET /api/billing'));
  assert.ok(firstRead >= 0 && firstRead < a.server.s.log.indexOf('POST answers'), JSON.stringify(a.server.s.log));
  // (b) charged at round 1, then charged again by the answers round while 49 newer rows of other documents put the
  // first charge on J2's second page: round 2's one read of the first page saw only the second
  const b = await run('a second charge, the first on page 2', { ledger: s => (s.round >= 2
    ? [charged(2), ...newer(49), charged(1), ...older(60)] : [...newer(49), charged(1), ...older(60)]) });
  assert.equal(b.once.status, 'fail', b.once.reason);
  assert.match(b.once.reason, /^2 charge row\(s\) after 2 round\(s\), 1 before the walk's round: the same wanted/);
  assert.ok(b.server.s.reads.includes('c50'), `J2's second page was read: ${JSON.stringify(b.server.s.reads)}`);
  // no false red, and the controls that must fail
  for (const [label, ledger, want] of [
    ['charged once by round 1', () => [charged(1)], 'pass'],
    ['never billable and never charged', () => [], 'pass'],
    ['the first charge beyond page 1 before the round and after it', () => [...newer(50), charged(1), ...older(60)], 'pass'],
    ['the first charge moved from page 1 to page 2 during the round, no new charge', s => (s.round >= 2
      ? [...newer(50), charged(1), ...older(60)] : [...newer(49), charged(1), ...older(60)]), 'pass'],
    ['both charges on page 1', s => (s.round >= 2 ? [charged(2), charged(1)] : [charged(1)]), 'fail'],
    ['two charges before the walk\'s round', () => [charged(2), charged(1)], 'fail']]) {
    const { once } = await run(label, { ledger });
    assert.equal(once.status, want, `${label}: ${once.reason}`);
  }
  assert.match((await run('two before', { ledger: () => [charged(2), charged(1)] })).once.reason,
    /^2 charge row\(s\) named the document before the walk's round: at most one wanted$/);
  // J2 is read back only to the document's upload: a page that ends on a row older than it is the last one read
  const stop = await run('rows older than the upload follow', { ledger: () => [charged(1), ...older(200)] });
  assert.equal(stop.once.status, 'pass', stop.once.reason);
  assert.deepEqual(stop.server.s.reads.filter(cursor => cursor !== null), []);
  const second = await run('the upload\'s time on page 2', { ledger: () => [...newer(50), charged(1), ...older(200)] });
  assert.deepEqual(second.server.s.reads.filter(cursor => cursor !== null), ['c50', 'c50']);  // once before the round, once after
  // more than LEDGER_PAGES_MAX pages back to the upload: never read as "no row"
  const manyRows = (walk.LEDGER_PAGES_MAX + 1) * STAND_IN_PAGE + 1;  // every one newer than the upload, newest first
  const many = Array.from({ length: manyRows }, (_, i) => otherCharge(i + 1, ledgerAt(1800000 + (manyRows - i) * 1000)));
  const capped = await run('more than 100 pages', { ledger: () => many });
  assert.equal(capped.once.status, 'fail');
  assert.equal(capped.once.reason, `GET /api/billing more than ${walk.LEDGER_PAGES_MAX} pages back to the document's upload`);
  assert.equal(capped.server.s.reads.filter(cursor => cursor !== null).length, 2 * (walk.LEDGER_PAGES_MAX - 1));
  // the reader alone, on the stand-in: a ledger that is no answer stops it with its status
  const broken = standInServer({ billing: null });
  const ctx = { base: broken.base, scan: null, hits: null, idleStays: 0 };
  const refusedRead = await walk.documentRowsFor(broken.page, ctx, { id: STAND_IN_ID, created_at: STAND_IN_CREATED },
    rows => rows.length > 0, 60000);  // never waited on: a status that is not 200 ends the reading at once
  assert.deepEqual([refusedRead.rows, refusedRead.status, broken.s.reads], [[], 404, []]);
  assert.ok(refusedRead.waited_ms < 1000, String(refusedRead.waited_ms));
  assert.equal(walk.ledgerReadProblem(404), 'GET /api/billing answered 404');
  assert.equal(walk.ledgerReadProblem('served no ledger'), 'GET /api/billing served no ledger');
});

test('release 4 (round 3, RL-r3-0-0): before it counts, the answers-file run waits for a first charge still on its way - while its round finished under CHARGE_WAIT_MS ago, or when the round\'s times are not served - and not for a round that ended long ago or did not finish', async () => {
  const late = async (label, options) => {
    const started = Date.now();
    const server = standInServer(options);
    const record = await standInVerify(server);
    return { record, once: chargeOnce(record), took: Date.now() - started, label };
  };
  // the round finished 2 s ago by the server's clock; its charge is written 4 s after the run began
  let t0 = Date.now();
  const recent = await late('finished 2 s ago', { times: () => ({ finished_at: new Date(t0 - 2000).toISOString(), server_time: new Date().toISOString() }),
    ledger: () => (Date.now() - t0 > 4000 ? [charged(1)] : []) });
  assert.equal(recent.once.status, 'pass', recent.once.reason);
  assert.equal(recent.record.billing.charges_before, 1);
  assert.ok(recent.record.billing.waited_before_ms >= 4000, JSON.stringify(recent.record.billing));
  // a not-charged row of an earlier round names it already: the wait is for its charge, not for any row
  t0 = Date.now();
  const notCharged = ledgerEntry('not_charged', STAND_IN_ID, { id: 'fc000000-0000-4000-8000-0000000000ee', at: '2026-11-30T00:45:00Z',
    amount_cents: 0, balance_after_cents: 1600 });
  const afterFailed = await late('a not-charged row first', { times: () => ({ finished_at: new Date(t0 - 2000).toISOString(),
    server_time: new Date().toISOString() }), ledger: () => (Date.now() - t0 > 4000 ? [charged(1), notCharged] : [notCharged]) });
  assert.equal(afterFailed.once.status, 'pass', afterFailed.once.reason);
  assert.equal(afterFailed.record.billing.charges_before, 1);
  // no round times served: the walk cannot tell how long ago the round ended, so it waits as the upload run does
  t0 = Date.now();
  const untimed = await late('no times served', { times: null, ledger: () => (Date.now() - t0 > 4000 ? [charged(1)] : []) });
  assert.equal(untimed.once.status, 'pass', untimed.once.reason);
  assert.equal(untimed.record.billing.charges_before, 1);
  // a never-billable document whose round finished an hour ago: read once, no wait - and held to the none it had before
  const quiet = await late('finished an hour ago', { ledger: () => [] });
  assert.equal(quiet.once.status, 'pass', quiet.once.reason);
  assert.ok(quiet.record.billing.waited_before_ms < 1000, JSON.stringify(quiet.record.billing));
  const quietCharged = await late('finished an hour ago, charged by the answers round', { ledger: s => (s.round >= 2 ? [charged(2)] : []) });
  assert.equal(quietCharged.once.status, 'fail', quietCharged.once.reason);
  // a round that did not finish, 2 s ago: no answers go to it, and nothing is waited for
  t0 = Date.now();
  const failedRound = await late('round 1 failed 2 s ago', { phase: 'failed', ledger: () => [],
    times: () => ({ finished_at: new Date(t0 - 2000).toISOString(), server_time: new Date().toISOString() }) });
  assert.deepEqual(failedRound.record.rounds.map(round => round && round.number), [1]);
  assert.equal(failedRound.once.status, 'pass', failedRound.once.reason);
  assert.ok(failedRound.record.billing.waited_before_ms < 1000, JSON.stringify(failedRound.record.billing));
});

test('release 4 (round 3, RL-r3-0-1): the Billing view lists the walk\'s document only by its own row - a row of an earlier document of the same title, drawn where this one\'s is not, fails billing.view', async () => {
  // every install's walk uploads the same synthetic files, so an earlier walk document's charge row reads the same
  // title: the view names the title (that row) and draws no row linking to this upload - round 2's reading passed it
  const earlierOnly = { menu: true, line: '$16.00 available, 2 documents', row: null,
    text: 'Billing · Account activity · Document Synthetic walk note -$8.00 · Document Synthetic walk note -$8.00' };
  const uploaded = s => s.posts.includes('/api/encounters');
  const upload = async view => {
    const server = standInServer({ ledger: s => (uploaded(s) ? [charged(1)] : []), view });
    const record = await standInVerify(server, { mode: 'upload', holdAnswers: true });
    return { server, record, view: record.checks.find(item => item.id === 'billing.view') };
  };
  const c = await upload(earlierOnly);
  assert.equal(c.view.status, 'fail', c.view.reason);
  assert.match(c.view.reason, /the Billing view does not list the document: it draws no row linking to it/);
  // the server's rows are right, so the checks that find its row by id or by count still pass
  assert.deepEqual(['billing.charge', 'billing.charge.once', 'billing.csv.charge'].map(id => billingStatuses(c.record)[id]), ['pass', 'pass', 'pass']);
  // the view was waited for and read with the document's own id
  assert.deepEqual(c.server.s.waits.filter(([name]) => name === 'billingViewDrawn'), [['billingViewDrawn', STAND_IN_ID]]);
  assert.deepEqual(c.server.s.evaluated.filter(([name]) => name === 'readBillingDom'), [['readBillingDom', STAND_IN_ID]]);
  for (const [label, row, status] of [['its row not seen', '', 'fail'], ['its row reading another title', 'Other synthetic note 7', 'fail'],
    ['its own row drawn', 'Synthetic walk note', 'pass']]) {
    const read = await upload({ ...earlierOnly, row });
    assert.equal(read.view.status, status, `${label}: ${read.view.reason}`);
  }
  // the answers-file run alike, while J2's first page names the document
  const later = await standInVerify(standInServer({ ledger: () => [charged(1)], view: earlierOnly }));
  assert.equal(later.checks.find(item => item.id === 'billing.view').status, 'fail');
  // readBillingView asks the page with the id in lower case, as the page links it, and with no id when there is no
  // document to look for
  const asked = [];
  const fake = { goto: async () => {}, waitForFunction: async (fn, arg, options) => { asked.push(['wait', fn.name, arg, options.timeout]); },
    evaluate: async (fn, arg) => {
      asked.push(['evaluate', fn.name, arg]);
      return { collectDomStrings: [], readEncounterDom: {}, readBillingDom: { menu: true, line: '$8.00 available', text: 'Billing', row: null } }[fn.name];
    } };
  const ctx = { base: 'http://127.0.0.1:9', scan: walk.scanContext(), hits: { json: [], header: [], dom: [], file: [], bundle: [] } };
  const lettered = 'fa1b2c3d-0000-4000-8000-00000000abcd';  // hex letters, so its capitals differ (STAND_IN_ID is all digits)
  await walk.readBillingView(fake, ctx, { id: lettered.toUpperCase(), title: 'Synthetic walk note' });
  await walk.readBillingView(fake, ctx, null);
  assert.deepEqual(asked.filter(([kind, name]) => kind === 'wait' || name === 'readBillingDom'), [
    ['wait', 'billingViewDrawn', lettered, 30000], ['evaluate', 'readBillingDom', lettered],
    ['wait', 'billingViewDrawn', null, walk.VIEW_SEEN_MS], ['evaluate', 'readBillingDom', null]]);
});

// A second copy of walk.cjs whose Playwright (CPT_VERIFY_PLAYWRIGHT) is a module of this test's own: no browser; its
// browser and request contexts are the stand-in server's (globalThis.__WALK_STAND_IN__). main() then runs whole.
function walkWithStandInPlaywright() {
  const dir = scratch();
  fs.writeFileSync(path.join(dir, 'package.json'), JSON.stringify({ name: 'playwright', version: '0.0.0-stand-in', main: 'index.js' }));
  fs.writeFileSync(path.join(dir, 'index.js'), `'use strict';
// ops/test_walk.cjs's stand-in Playwright: no browser is started.
const server = () => globalThis.__WALK_STAND_IN__;
module.exports = {
  chromium: { launch: async () => ({ version: () => 'stand-in', close: async () => {},
    newContext: async () => ({ newPage: async () => server().page, close: async () => {} }) }) },
  request: { newContext: async () => server().nextContext() },
};
`);
  const file = require.resolve('./walk.cjs');
  const saved = require.cache[file];
  const before = process.env.CPT_VERIFY_PLAYWRIGHT;
  delete require.cache[file];
  process.env.CPT_VERIFY_PLAYWRIGHT = dir;
  try {
    return require('./walk.cjs');
  } finally {
    if (before === undefined) delete process.env.CPT_VERIFY_PLAYWRIGHT;
    else process.env.CPT_VERIFY_PLAYWRIGHT = before;
    require.cache[file] = saved;
  }
}

test('release 4 (round 2, RL-r2-0-1): main() never stops an answers-file run for money - a paused practice is a warning there and its answers go - while an upload is still refused', async () => {
  const standInWalk = walkWithStandInPlaywright();
  assert.notEqual(standInWalk, walk);
  const PAUSED = billingBlock({ state: 'paused', paused: 'funds', can_upload: false, balance_cents: -1600, credit_used_cents: 1600,
    available_cents: 0, documents_left: 0 });
  const run = async (mode, billing, extra = {}) => {
    const server = standInServer({ billing, ledger: () => [charged(1)], ...extra });
    const dir = scratch();
    const creds = privateFile(dir, 'synthetic-login.json', { username: 'walk-member-synthetic', password: 'synthetic-not-a-secret-7' });
    const docs = path.join(dir, 'synthetic-walk-note.txt');
    fs.writeFileSync(docs, 'SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT\nDate of service: 2026-11-05\nColonoscopy with polypectomy.\n');
    const answers = path.join(dir, 'answers.json');
    fs.writeFileSync(answers, JSON.stringify({ schema: walk.ANSWERS_SCHEMA, encounter: STAND_IN_ID, round: 1, use_all_found: false,
      service_date: null, answers: [{ question_id: 'q1', text: 'Yes, one polyp was removed.' }] }));
    const out = path.join(dir, 'out');
    const argv = ['--base-url', server.base, '--admin-url', server.admin, '--credentials', creds, '--docs', docs, '--out', out,
      '--allow-live-provider', '--deadline-seconds', '60', ...(mode === 'answers-file' ? ['--encounter', STAND_IN_ID, '--answers', answers] : ['--hold-answers'])];
    const original = [process.stdout.write, process.stderr.write];
    const debug = process.env.DEBUG;
    delete process.env.DEBUG;
    globalThis.__WALK_STAND_IN__ = server;
    process.stdout.write = () => true;
    process.stderr.write = () => true;
    let code;
    try {
      code = await standInWalk.main(argv);
    } finally {
      [process.stdout.write, process.stderr.write] = original;
      if (debug !== undefined) process.env.DEBUG = debug;
      delete globalThis.__WALK_STAND_IN__;
    }
    const evidence = JSON.parse(fs.readFileSync(path.join(out, 'evidence.json'), 'utf8'));
    return { code, evidence, server, funded: evidence.run_checks.find(item => item.id === 'billing.funded') };
  };
  // the answers-file run on a paused practice: no refusal, the encounter read, its answers posted, nothing uploaded
  const paused = await run('answers-file', PAUSED);
  assert.equal(paused.evidence.options.mode, 'answers-file');
  assert.equal(paused.evidence.run_error, null);
  assert.equal(paused.funded.status, 'warn', paused.funded.reason);
  assert.match(paused.funded.reason, /uploads nothing/);
  assert.equal(paused.evidence.documents.length, 1);
  assert.ok(paused.server.s.gets.includes(`/api/encounters/${STAND_IN_ID}`));
  assert.ok(paused.server.s.posts.includes(`/api/encounters/${STAND_IN_ID}/answers`));
  assert.ok(!paused.server.s.posts.includes('/api/encounters'));
  assert.equal(billingStatuses(paused.evidence.documents[0])['billing.charge.once'], 'pass');
  // the same run on a practice that can upload: billing.funded passes, as before
  const funded = await run('answers-file', billingBlock({ state: 'ok', documents_left: 3, available_cents: 2400, balance_cents: 800 }));
  assert.equal(funded.funded.status, 'pass', funded.funded.reason);
  assert.equal(funded.evidence.run_error, null);
  // an upload on the paused practice is still refused before anything is uploaded
  const upload = await run('upload', PAUSED);
  assert.match(upload.evidence.run_error, /^refusing to upload: the practice cannot upload \(state paused, paused for funds, can_upload false/);
  assert.equal(upload.funded.status, 'fail');
  assert.equal(upload.evidence.documents.length, 0);
  assert.ok(!upload.server.s.posts.includes('/api/encounters'));
  assert.equal(upload.code, 1);
  // a session serving no billing key: billing.funded fails in either mode and the run's result with it - and only an
  // upload is refused; the answers-file run, which uploads nothing, still sends its answers
  const unknown = await run('answers-file', undefined, { noBillingKey: true });
  assert.equal(unknown.funded.status, 'fail', unknown.funded.reason);
  assert.match(unknown.funded.reason, /serves no billing key/);
  assert.equal(unknown.evidence.run_error, null);
  assert.ok(unknown.evidence.summary.run_checks_failed.includes('billing.funded'));
  assert.ok(unknown.server.s.posts.includes(`/api/encounters/${STAND_IN_ID}/answers`));
  assert.equal(unknown.code, 1);
  const unknownUpload = await run('upload', undefined, { noBillingKey: true });
  assert.match(unknownUpload.evidence.run_error, /^refusing to upload: GET \/api\/session serves no billing key/);
  assert.ok(!unknownUpload.server.s.posts.includes('/api/encounters'));
});

test('release 4 (round 2, RL-r2-0-3): the activity CSV is J3\'s row by row, and is read again once the upload settled - one new charge row, minus the price as J3 writes it', async () => {
  const on = billingSession();
  const csv = text => ({ status: 200, type: 'text/csv; charset=utf-8', disposition: 'attachment; filename="cpt-studio-billing-2026-11-30.csv"', text });
  const HEADER = 'When,What,Document,Amount,On the monthly bill,Balance after\r\n';
  const row = (amount, balance = '') => `2026-11-30T09:00:00Z,Document,Synthetic walk note,${amount},,${balance}\r\n`;
  // J3's amounts: whole cents as its CSV writes them
  assert.deepEqual([walk.csvAmountOf(-800), walk.csvAmountOf(0), walk.csvAmountOf(200000), walk.csvAmountOf(-1), walk.csvAmountOf(8.5)],
    ['-8.00', '0.00', '2000.00', '-0.01', null]);
  // each row each way (ops/scan_customer.py's csv_row_problems holds the same rows)
  for (const [label, text, status] of [
    ['-8.00 with an empty balance (a row on a monthly bill)', HEADER + row('-8.00'), 'pass'],
    ['-8.00 and a balance of 72.00', HEADER + row('-8.00', '72.00'), 'pass'],
    ['cents', HEADER + row('-800', '7200'), 'fail'],
    ['a dollar sign', HEADER + row('-$8.00'), 'fail'],
    ['a neutralised amount', HEADER + row("'-8.00"), 'fail'],
    ['a balance in cents', HEADER + row('-8.00', '7200'), 'fail'],
    ['an Arabic-Indic digit', HEADER + row('-٨.00'), 'fail'],
    ['five cells', `${HEADER}2026-11-30T09:00:00Z,Document,Synthetic walk note,-8.00,\r\n`, 'fail']]) {
    const [result] = walk.billingCsvChecks(on, csv(text));
    assert.equal(result.status, status, `${label}: ${result.reason}`);
    if (status === 'fail') assert.doesNotMatch(result.reason, /Synthetic walk note/, `${label}: a row is named by its number`);
  }
  // the read around an upload (billingCsvChargeChecks): an earlier walk's document of the same title keeps its row
  const enc = { id: STAND_IN_ID, title: 'Synthetic walk note' };
  const EARLIER = '2026-11-29T09:00:00Z,Document,Synthetic walk note,-8.00,,8.00\r\n';
  const BONUS = '2026-11-28T09:00:00Z,Bonus from CPT Studio: A welcome bonus for a new practice,,16.00,,16.00\r\n';
  const before = csv(HEADER + EARLIER + BONUS);
  const charge = (amount = '-8.00') => `2026-11-30T09:05:00Z,Document,Synthetic walk note,${amount},,0.00\r\n`;
  const judged = (after, done = true, from = before) => walk.billingCsvChargeChecks(on, from, csv(after), enc, 800, done)[0];
  assert.equal(judged(HEADER + charge() + EARLIER + BONUS).status, 'pass', judged(HEADER + charge() + EARLIER + BONUS).reason);
  assert.match(judged(HEADER + EARLIER + BONUS).reason, /0 'Document' row\(s\) under the document's title were added by its upload, not one/);
  assert.equal(judged(HEADER + charge() + charge() + EARLIER + BONUS).status, 'fail');
  assert.match(judged(HEADER + charge('-800') + EARLIER + BONUS).reason, /not as J3 writes them/);
  assert.match(judged(HEADER + charge('-16.00') + EARLIER + BONUS).reason, /its row's Amount is not -8.00/);
  assert.equal(judged(HEADER + EARLIER + BONUS, false).status, 'pass');  // no round written done: no row added
  assert.equal(judged(HEADER + charge() + EARLIER + BONUS, false).status, 'fail');
  assert.match(judged(HEADER + charge() + EARLIER + BONUS, true, { status: 404, text: '' }).reason, /before the upload answered 404/);
  assert.match(judged(HEADER + charge() + EARLIER + BONUS, true, null).reason, /before the upload answered nothing/);
  // a title J3 neutralises is named after its leading apostrophe, and only such a title
  const dashed = walk.billingCsvChargeChecks(on, csv(HEADER), csv(`${HEADER}2026-11-30T09:05:00Z,Document,'-walk note,-8.00,,0.00\r\n`),
    { ...enc, title: '-walk note' }, 800, true)[0];
  assert.equal(dashed.status, 'pass', dashed.reason);
  assert.ok(walk.csvCellNames("'-walk note", '-walk note'));
  assert.ok(!walk.csvCellNames("'walk note", 'walk note'));
  // verifyDocument's upload run on the stand-in server: the CSV read right before the upload and once its round settled
  const earlier = ledgerEntry('document_charge', 'e0000000-0000-4000-8000-000000000009', { at: '2026-11-29T09:00:00Z', balance_after_cents: 800 });
  const ledger = s => (s.posts.includes('/api/encounters') ? [charged(1), earlier] : [earlier]);
  const run = async extra => {
    const server = standInServer({ ledger, ...extra });
    const record = await standInVerify(server, { mode: 'upload', holdAnswers: true });
    return { record, charge: record.checks.find(item => item.id === 'billing.csv.charge'), scanned: record.checks.find(item => item.id === 'scan.billing.later'),
      reads: server.s.gets.filter(where => where === '/api/billing/activity.csv').length };
  };
  const honest = await run({});
  assert.equal(honest.charge.status, 'pass', honest.charge.reason);
  assert.match(honest.charge.reason, /once, -8\.00/);
  assert.equal(honest.scanned.status, 'pass', honest.scanned.reason);
  assert.equal(honest.reads, 2);  // right before the upload, and once its first round settled
  const uploaded = s => s.posts.includes('/api/encounters');
  for (const [label, served, said] of [
    ['the charge written in cents', s => (uploaded(s) ? j3Csv(ledger(s)).replace(',-8.00,,8.00', ',-800,,800') : j3Csv(ledger(s))), /not as J3 writes them/],
    ['the charge never listed', () => j3Csv([earlier]), /0 'Document' row\(s\)/],
    ['the charge listed twice', s => (uploaded(s) ? j3Csv([charged(1), charged(1), earlier]) : j3Csv([earlier])), /2 'Document' row\(s\)/]]) {
    const bad = await run({ csv: served });
    assert.equal(bad.charge.status, 'fail', label);
    assert.match(bad.charge.reason, said, label);
  }
  // a hard word in the CSV fails the scan of the reads around the upload, while the charge row stands
  const bonus = ledgerEntry('bonus', null, { text: 'Bonus from CPT Studio', detail: 'Bought 12 credits', amount_cents: 800, at: '2026-11-28T09:00:00Z',
    balance_after_cents: 800 });
  const leaked = await run({ csv: s => j3Csv([...ledger(s), bonus]) });
  assert.equal(leaked.scanned.status, 'fail');
  assert.equal(leaked.charge.status, 'pass', leaked.charge.reason);
  // the answers-file run adds no row - later rounds are free - and reads no CSV of its own
  const later = await standInVerify(standInServer({ ledger: () => [charged(1)] }));
  assert.ok(!later.checks.some(item => item.id === 'billing.csv.charge' || item.id === 'scan.billing.later'));
});

// An element as a page-side reader meets it (round 2 of lane RL, RL-r2-0-2: the SEEN reading asks all of this):
// textContent all its words, innerText what is rendered (`rendered`); checkVisibility as the browser answers it - false
// when it is not rendered or hidden (`shown`: its hidden attribute, display:none or visibility:hidden on it or around
// it), and, asked about opacity, false when an opacity of 0 is on it or around it (`opacity`); its computed `color` and
// `overflow`; its box (`box`: [left, top, width, height] in the viewport), its `scroll` extent and position; its
// `parent`; and whether it is a modal dialog (`modal`).
function seenElement(text, { shown = true, rendered = text, opacity = 1, color = 'rgb(0, 0, 0)', box = [10, 10, 200, 20], overflow = 'visible',
  scroll = null, parent = null, modal = false } = {}) {
  const [left, top, width, height] = box;
  return { textContent: text, innerText: rendered, parentElement: parent,
    checkVisibility: options => shown && !(options && options.opacityProperty && opacity === 0),
    getBoundingClientRect: () => ({ left, top, right: left + width, bottom: top + height, width, height }),
    computed: { color, overflowX: overflow, overflowY: overflow },
    scrollLeft: scroll ? scroll.left : 0, scrollTop: scroll ? scroll.top : 0, scrollWidth: scroll ? scroll.width : width,
    scrollHeight: scroll ? scroll.height : height, matches: selector => modal && selector === ':modal' };
}

test('release 4 (round 1, RL-r1-0-5; round 2, RL-r2-0-2): the price line and the Billing view are read as seen - a line, an entry or a view with its hidden attribute, display:none or visibility:hidden on it or around it, or hidden inside, reads empty', () => {
  const PRICE = 'The price of this document is $8.00.';
  const priced = line => ({ querySelector: selector => (selector === '#uploadPrice' ? line : null) });
  assert.equal(inPage(priced(seenElement(PRICE)), walk.readPriceLine), PRICE);
  assert.equal(inPage(priced(null), walk.readPriceLine), null);  // not drawn
  assert.equal(inPage(priced(seenElement(PRICE, { shown: false })), walk.readPriceLine), '');  // hidden, or display:none around it
  assert.equal(inPage(priced(seenElement(PRICE, { rendered: '' })), walk.readPriceLine), '');  // hidden inside it, visibility:hidden
  assert.deepEqual(failed(walk.priceLineChecks(billingSession(), '')), ['billing.price_line']);  // drawn, not shown: no price named
  assert.deepEqual(failed(walk.priceLineChecks(billingSession(null), '')), []);
  // the Billing view's readers alike
  const enc = { title: 'Synthetic walk note' };
  const VIEW = 'Billing · Account activity · Document Synthetic walk note -$8.00';
  const billingPage = ({ link, line, view }) => ({ querySelectorAll: selector => (selector === 'a[href="#billing"]' ? [link] : []),
    querySelector: selector => ({ '#billingLine': line, '#main #billing': view }[selector] ?? null) });
  assert.deepEqual(inPage(billingPage({ link: seenElement('Billing'), line: seenElement('$32.00 available'), view: seenElement(VIEW) }),
    walk.readBillingDom), { menu: true, line: '$32.00 available', text: VIEW });
  const hidden = inPage(billingPage({ link: seenElement('Billing', { shown: false }), line: seenElement('$32.00 available', { shown: false }),
    view: seenElement(VIEW, { shown: false }) }), walk.readBillingDom);
  assert.deepEqual(hidden, { menu: false, line: '', text: '' });
  const read = walk.billingViewChecks(billingSession(), hidden, enc);
  assert.deepEqual(failed(read), ['billing.view']);
  for (const said of [/no menu entry "Billing"/, /#billingLine is empty/, /drew nothing/]) assert.match(read[0].reason, said);
  // what is hidden inside a view that is shown is left out: a title only textContent holds is not listed
  const inner = inPage(billingPage({ link: seenElement('Billing'), line: seenElement('$32.00 available'),
    view: seenElement(VIEW, { rendered: 'Billing · Account activity' }) }), walk.readBillingDom);
  assert.match(walk.billingViewChecks(billingSession(), inner, enc)[0].reason, /does not list the document/);
  // the upload step reads the line with that reader, after waiting for it as rendered - never by textContent
  const source = walk.uploadDocument.toString();
  assert.ok(source.includes('page.evaluate(readPriceLine)'), 'uploadDocument reads #uploadPrice with readPriceLine');
  assert.doesNotMatch(source, /textContent/);
});

test('release 4 (round 2, RL-r2-0-2): a line, an entry or a view is read only as seen - never at opacity 0, in transparent text, zero-sized, clipped away or placed off the page - and still when merely scrolled out of view', () => {
  const PRICE = 'The price of this document is $8.00.';
  const priced = line => ({ querySelector: selector => (selector === '#uploadPrice' ? line : null) });
  const read = (line, scroll) => inPage(priced(line), walk.readPriceLine, { scroll });
  const clipping = fields => seenElement('', { overflow: 'hidden', ...fields });  // an ancestor that clips
  assert.equal(read(seenElement(PRICE)), PRICE);
  for (const [label, line] of [
    ['opacity 0 on it or around it', seenElement(PRICE, { opacity: 0 })],
    ['transparent text', seenElement(PRICE, { color: 'rgba(0, 0, 0, 0)' })],
    ['transparent, as the keyword', seenElement(PRICE, { color: 'transparent' })],
    ['transparent, in the newer colour syntax', seenElement(PRICE, { color: 'color(srgb 0 0 0 / 0)' })],
    ['a 1x1 box (the visually-hidden pattern)', seenElement(PRICE, { box: [10, 10, 1, 1] })],
    ['no height', seenElement(PRICE, { box: [10, 10, 200, 0] })],
    ['placed wholly left of the page', seenElement(PRICE, { box: [-10000, 10, 200, 20] })],
    ['placed wholly above the page', seenElement(PRICE, { box: [10, -500, 200, 20] })],
    ['inside an ancestor of no height that clips', seenElement(PRICE, { parent: clipping({ box: [10, 10, 200, 0] }) })],
    ['inside a 1x1 ancestor that clips', seenElement(PRICE, { parent: clipping({ box: [10, 10, 1, 1] }) })],
    ['outside an ancestor that clips', seenElement(PRICE, { box: [10, 400, 200, 20], parent: clipping({ box: [10, 10, 200, 100] }) })],
    ['outside a scrolling box that cannot scroll to it', seenElement(PRICE, { box: [10, 900, 200, 20], parent: seenElement('', { overflow: 'auto',
      box: [10, 10, 400, 300], scroll: { left: 0, top: 0, width: 400, height: 500 } }) })]]) {
    assert.equal(read(line), '', label);
  }
  for (const [label, line, scroll] of [
    ['half transparent', seenElement(PRICE, { color: 'rgba(0, 0, 0, 0.5)' })],
    ['partly clipped', seenElement(PRICE, { box: [10, 90, 200, 20], parent: clipping({ box: [10, 10, 200, 100] }) })],
    ['scrolled out of its dialog\'s view', seenElement(PRICE, { box: [10, -600, 200, 20], parent: seenElement('', { overflow: 'auto',
      box: [10, 10, 400, 300], scroll: { left: 0, top: 700, width: 400, height: 1100 } }) })],
    ['above the viewport on a page scrolled down', seenElement(PRICE, { box: [10, -200, 200, 20] }), [0, 300]],
    ['in a modal dialog whose ancestor would clip it', seenElement(PRICE, { box: [600, 600, 200, 20], parent: seenElement('', { modal: true,
      box: [500, 500, 400, 300], parent: clipping({ box: [0, 0, 100, 100] }) }) })]]) {
    assert.equal(read(line, scroll), PRICE, label);
  }
  // the same reading in every reader that runs in the page
  const VIEW = 'Billing · Account activity · Document Synthetic walk note -$8.00';
  const billingPage = ({ link, line, view }) => ({ querySelectorAll: selector => (selector === 'a[href="#billing"]' ? [link] : []),
    querySelector: selector => ({ '#billingLine': line, '#main #billing': view }[selector] ?? null) });
  assert.deepEqual(inPage(billingPage({ link: seenElement('Billing', { opacity: 0 }), line: seenElement('$32.00 available', { color: 'transparent' }),
    view: seenElement(VIEW, { box: [10, 10, 1, 1] }) }), walk.readBillingDom), { menu: false, line: '', text: '' });
  assert.deepEqual(inPage(billingPage({ link: seenElement('Billing'), line: seenElement('$32.00 available'), view: seenElement(VIEW) }),
    walk.readBillingDom), { menu: true, line: '$32.00 available', text: VIEW });
  const root = element => ({ querySelector: selector => (selector === '#main #billing' ? element : null) });
  assert.equal(inPage(root(seenElement(VIEW)), () => walk.billingViewDrawn()), true);
  assert.equal(inPage(root(seenElement(VIEW, { opacity: 0 })), () => walk.billingViewDrawn()), false);  // an entrance fade's first frame
  // round 3 of lane RL (RL-r3-0-1): given a document's id, the wait is for its own row - a link to its page, seen
  const ROW_ID = 'f1000000-0000-4000-8000-0000000000ee';
  const linkTo = id => `#main #billing a[href="#doc/${id}"]`;
  const rooted = (element, links = {}) => ({ querySelector: selector => (selector === '#main #billing' ? element : null),
    querySelectorAll: selector => links[selector] || [] });
  const drawnWith = (view, links, id = ROW_ID) => inPage(rooted(view, links), () => walk.billingViewDrawn(id));
  assert.equal(drawnWith(seenElement(VIEW), { [linkTo(ROW_ID)]: [seenElement('Synthetic walk note')] }), true);
  assert.equal(drawnWith(seenElement(VIEW), { [linkTo('f2000000-0000-4000-8000-0000000000dd')]: [seenElement('Synthetic walk note')] }), false);
  assert.equal(drawnWith(seenElement(VIEW), { [linkTo(ROW_ID)]: [seenElement('Synthetic walk note', { opacity: 0 })] }), false);
  assert.equal(drawnWith(seenElement(VIEW, { opacity: 0 }), { [linkTo(ROW_ID)]: [seenElement('Synthetic walk note')] }), false);
  assert.equal(drawnWith(seenElement(VIEW), { [linkTo(ROW_ID)]: [seenElement('Synthetic walk note')] }, 'Synthetic walk note'), false);
  assert.equal(inPage(priced(seenElement(PRICE)), walk.priceLineShown), true);
  assert.equal(inPage(priced(seenElement('  ')), walk.priceLineShown), false);
  assert.equal(inPage(priced(seenElement(PRICE, { opacity: 0 })), walk.priceLineShown), false);  // a dialog's open animation
  assert.equal(inPage(priced(null), walk.priceLineShown), false);
  // one predicate: the same block in each of the four readers, and in no other place of the walk
  const block = fn => (/\n {2}const seen = element => \{\n[\s\S]*?\n {2}\};\n/.exec(fn.toString()) || [null])[0];
  const blocks = [walk.readBillingDom, walk.readPriceLine, walk.priceLineShown, walk.billingViewDrawn].map(block);
  assert.ok(blocks.every(Boolean), 'each reader carries the block');
  assert.equal(new Set(blocks).size, 1, 'the four copies are one predicate');
  assert.equal(fs.readFileSync(path.join(__dirname, 'walk.cjs'), 'utf8').split('const seen = element => {').length - 1, 4);
  // and the steps wait with them: the upload step for the line seen, the Billing view for its root seen
  assert.ok(walk.uploadDocument.toString().includes('page.waitForFunction(priceLineShown, null,'));
  assert.ok(walk.readBillingView.toString().includes('page.waitForFunction(billingViewDrawn, id,'));
  assert.ok(walk.readBillingView.toString().includes('return page.evaluate(readBillingDom, id);'));
});

// A page of the test's own, served by page.route (no server): the upload dialog with the price line drawn as `line`
// (styled by `css`), the menu, the sidebar line, and #main drawing per address - #billing the view's own root holding
// `view` when one is given, any other address (and #billing when none is) an Overview naming the document.
function billingReadersPage({ line = '', css = '', view = null, menu = '<a href="#billing">Billing</a>', sidebar = '' } = {}) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>The walk's billing readers</title><style>
.billing-slot[hidden] { display: none !important; }
${css}
</style></head><body>
<nav id="mainNav"><a href="#workspace">Overview</a> ${menu}</nav>
<div id="billingLine">${sidebar}</div>
<main id="main"></main>
<button type="button" data-action="upload">Upload</button>
<dialog id="uploadDialog"><form id="uploadForm">
${line}
<input type="file" id="uploadFile">
<input id="serviceDate" type="date">
<select id="insurance"><option value="medicare">Medicare</option><option value="unknown" selected>Not sure</option></select>
<input id="syntheticAttestation" type="checkbox">
<button type="submit" id="startReview">Start coding review</button>
</form></dialog>
<script>
const VIEW = ${JSON.stringify(view)};
function draw() {
  const main = document.getElementById('main');
  main.innerHTML = location.hash === '#billing' && VIEW !== null ? '<section id="billing">' + VIEW + '</section>'
    : '<section id="overview">Overview · Newest documents · Synthetic walk note</section>';
}
window.addEventListener('hashchange', draw);
draw();
document.querySelector('[data-action="upload"]').addEventListener('click', () => document.getElementById('uploadDialog').showModal());
document.getElementById('uploadForm').addEventListener('submit', event => {
  event.preventDefault();
  fetch('/api/encounters', { method: 'POST', body: '{}' });
});
</script></body></html>`;
}

test('release 4 (round 1, RL-r1-0-2, -0-5 and -0-6): in a browser, the walk reads the price line, the sidebar line and the Billing view as a doctor sees them', async t => {
  if (playwrightMissing()) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { chromium } = require(walk.PLAYWRIGHT);
  const browser = await chromium.launch({ headless: true });
  t.after(() => browser.close());
  const base = 'http://walk-billing-readers.invalid';
  const id = 'f1000000-0000-4000-8000-0000000000aa';
  const enc = { id, title: 'Synthetic walk note' };
  const dir = scratch();
  const file = path.join(dir, 'synthetic-walk-note.txt');
  fs.writeFileSync(file, 'SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT\nColonoscopy.\n');
  const doc = { file, serviceDate: '2026-11-02', insurance: 'unknown' };
  const open = async html => {
    const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
    t.after(() => context.close());
    const page = await context.newPage();
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== base) return route.abort();
      if (url.pathname === '/' && route.request().method() === 'GET') {
        return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: html });
      }
      if (url.pathname === '/api/encounters' && route.request().method() === 'POST') {
        return route.fulfill({ status: 201, contentType: 'application/json', body: JSON.stringify({ id }) });
      }
      return route.fulfill({ status: 404, contentType: 'text/plain', body: '' });
    });
    return page;
  };
  const ctxOf = session => ({ base, session, scan: walk.scanContext({ allowed: [new URL(base).host] }),
    hits: { json: [], header: [], dom: [], file: [], bundle: [] } });
  const on = billingSession(billingBlock({ balance_cents: 1600, available_cents: 3200, documents_left: 4, state: 'ok' }));
  const off = billingSession(null);
  // RL-r1-0-5: the price line, drawn as CB draws it in CU's slot, and hidden four ways
  const PRICE = '<p>The price of this document is $8.00.</p>';
  const slot = (inner, hidden = false) => `<div class="upload-price" id="uploadPrice"><div class="billing-slot"${hidden ? ' hidden' : ''}>${inner}</div></div>`;
  for (const [label, session, page, verdict] of [
    ['shown', on, { line: slot(PRICE) }, 'pass'],
    ['its hidden attribute', on, { line: '<p id="uploadPrice" hidden>The price of this document is $8.00.</p>' }, 'fail'],
    ['display:none in the dialog', on, { line: slot(PRICE), css: '#uploadDialog .upload-price { display: none; }' }, 'fail'],
    ['CB\'s slot root hidden', on, { line: slot(PRICE, true) }, 'fail'],
    ['visibility:hidden', on, { line: slot(PRICE), css: '#uploadPrice { visibility: hidden; }' }, 'fail'],
    ['billing off, the slot empty', off, { line: '<div class="upload-price" id="uploadPrice"></div>' }, 'pass'],
    ['billing off, CB\'s empty root hidden', off, { line: slot('', true) }, 'pass']]) {
    const uploaded = await walk.uploadDocument(await open(billingReadersPage(page)), ctxOf(session), doc);
    assert.equal(uploaded.status, 201, label);
    assert.equal(walk.priceLineChecks(session, uploaded.price_line)[0].status, verdict, `${label}: ${JSON.stringify(uploaded.price_line)}`);
  }
  // RL-r1-0-2 and -0-5: the Billing view read where its own root is drawn, shown; a fallback, or one hidden, fails
  const VIEW = `Billing · Account activity · Document <a href="#doc/${id}">${enc.title}</a> −$8.00`;  // its own row (RL-r3-0-1)
  const SIDEBAR = '<span class="billing-slot"><a href="#billing">$32.00 available</a></span>';
  for (const [label, page, said] of [
    ['drawn and shown', { view: VIEW, sidebar: SIDEBAR }, null],
    ['the route fell back', { sidebar: SIDEBAR }, /the route fell back/],
    ['the view hidden', { view: VIEW, sidebar: SIDEBAR, css: '#billing { display: none; }' }, /drew nothing/],
    ['the document hidden in the view', { view: `Billing · Account activity <span hidden><a href="#doc/${id}">${enc.title}</a></span>`,
      sidebar: SIDEBAR }, /does not list the document/],
    ['the menu entry hidden', { view: VIEW, sidebar: SIDEBAR, menu: '<a href="#billing" hidden>Billing</a>' }, /no menu entry "Billing"/],
    ['the sidebar line hidden', { view: VIEW, sidebar: '<span class="billing-slot" hidden>$32.00 available</span>' }, /#billingLine is empty/]]) {
    const pageOn = await open(billingReadersPage(page));
    const read = await walk.readBillingView(pageOn, ctxOf(on), said === null ? enc : null);  // a wait only where the view will draw
    const [result] = walk.billingViewChecks(on, read, enc);
    assert.equal(result.status, said === null ? 'pass' : 'fail', `${label}: ${result.reason}`);
    if (said) assert.match(result.reason, said, label);
  }
  // RL-r1-0-2: every menu view measured once its route drew it - #billing's own root, and #billing only while on
  const drawn = await walk.measureMenuViews(await open(billingReadersPage({ view: VIEW, sidebar: SIDEBAR })), ctxOf(on));
  assert.deepEqual(Object.keys(drawn), ['#workspace', '#documents', '#queue', '#billing']);
  assert.equal(drawn['#billing'].drawn, true);
  assert.equal(walk.menuViewsChecks(drawn)[0].status, 'pass', walk.menuViewsChecks(drawn)[0].reason);
  const fell = await walk.measureMenuViews(await open(billingReadersPage({ sidebar: SIDEBAR })), ctxOf(on));
  assert.equal(fell['#billing'].drawn, false);
  assert.match(walk.menuViewsChecks(fell)[0].reason, /#billing drew no view of its own: the route fell back/);
  const offViews = await walk.measureMenuViews(await open(billingReadersPage({})), ctxOf(off));
  assert.deepEqual(Object.keys(offViews), ['#workspace', '#documents', '#queue']);
  // RL-r1-0-6: billing off - the sidebar read where the page stands; money drawn there fails billing.view
  for (const [label, sidebar, status] of [['no line', '', 'pass'], ['CB\'s empty root hidden', '<span class="billing-slot" hidden></span>', 'pass'],
    ['money hidden', '<span class="billing-slot" hidden>$0.00 available</span>', 'pass'], ['money drawn', '<span>$0.00 available</span>', 'fail']]) {
    const pageOff = await open(billingReadersPage({ sidebar }));
    await pageOff.goto(`${base}/`, { waitUntil: 'domcontentloaded' });
    const [result] = walk.billingViewChecks(off, await pageOff.evaluate(walk.readBillingDom), enc);
    assert.equal(result.status, status, `${label}: ${result.reason}`);
  }
});

// A page of the test's own for the SEEN reading (round 2 of lane RL, RL-r2-0-2), served by page.route: a fixed sidebar
// (#sidebar, scrolling) holding the menu and the billing line, #main drawing per address (#billing the view's own
// root), and the upload dialog with the price line - each part's markup given whole, so a hiding can sit on the element
// the walk reads or on a wrapper around it.
function seenPage({ css = '', menu = '<a href="#billing">Billing</a>', sidebar = '<div id="billingLine">$32.00 available, 4 documents</div>',
  view = '<section id="billing">Billing · Account activity · Document <a href="#doc/f1000000-0000-4000-8000-0000000000bb">Synthetic walk note</a> −$8.00</section>',
  price = '<div id="uploadPrice"><p>The price of this document is $8.00.</p></div>', around = ['', ''], extraNav = '' } = {}) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>The walk's SEEN reading</title><style>
body { margin: 0; font: 16px/1.4 sans-serif; color: #111; }
#sidebar { position: fixed; left: 0; top: 0; width: 220px; height: 100vh; overflow: auto; }
#mainNav a { display: block; }
#main, #actions { margin-left: 240px; }
${css}
</style></head><body>
<aside id="sidebar"><nav id="mainNav"><a href="#workspace">Overview</a>${menu}${extraNav}</nav>${sidebar}</aside>
<main id="main"></main>
<div id="actions"><button type="button" data-action="upload">Upload</button></div>
${around[0]}<dialog id="uploadDialog"><form id="uploadForm">
${price}
<input type="file" id="uploadFile">
<input id="serviceDate" type="date">
<select id="insurance"><option value="medicare">Medicare</option><option value="unknown" selected>Not sure</option></select>
<input id="syntheticAttestation" type="checkbox">
<button type="submit" id="startReview">Start coding review</button>
</form></dialog>${around[1]}
<script>
const VIEW = ${JSON.stringify(view)};
function draw() {
  document.getElementById('main').innerHTML = location.hash === '#billing' ? VIEW
    : '<section id="overview">Overview · Newest documents · Synthetic walk note</section>';
}
window.addEventListener('hashchange', draw);
draw();
document.querySelector('[data-action="upload"]').addEventListener('click', () => document.getElementById('uploadDialog').showModal());
document.getElementById('uploadForm').addEventListener('submit', event => {
  event.preventDefault();
  fetch('/api/encounters', { method: 'POST', body: '{}' });
});
</script></body></html>`;
}

test('release 4 (round 2, RL-r2-0-2): in a browser, a price line, sidebar line, menu entry or Billing view hidden by opacity, the 1x1 clipped pattern, no height, an off-page place or transparent text - on it or on a wrapper - reads empty, and one a doctor can see or scroll to still reads', async t => {
  if (playwrightMissing()) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { chromium } = require(walk.PLAYWRIGHT);
  const browser = await chromium.launch({ headless: true });
  t.after(() => browser.close());
  const base = 'http://walk-seen-reading.invalid';
  const id = 'f1000000-0000-4000-8000-0000000000bb';
  const enc = { id, title: 'Synthetic walk note' };
  const dir = scratch();
  const file = path.join(dir, 'synthetic-walk-note.txt');
  fs.writeFileSync(file, 'SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT\nColonoscopy.\n');
  const doc = { file, serviceDate: '2026-11-02', insurance: 'unknown' };
  const open = async html => {
    const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
    t.after(() => context.close());
    const page = await context.newPage();
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== base) return route.abort();
      if (url.pathname === '/' && route.request().method() === 'GET') {
        return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: html });
      }
      if (url.pathname === '/api/encounters' && route.request().method() === 'POST') {
        return route.fulfill({ status: 201, contentType: 'application/json', body: JSON.stringify({ id }) });
      }
      return route.fulfill({ status: 404, contentType: 'text/plain', body: '' });
    });
    return page;
  };
  const ctxOf = session => ({ base, session, scan: walk.scanContext({ allowed: [new URL(base).host] }),
    hits: { json: [], header: [], dom: [], file: [], bundle: [] } });
  const on = billingSession(billingBlock({ balance_cents: 1600, available_cents: 3200, documents_left: 4, state: 'ok' }));
  const off = billingSession(null);
  // each part read where the walk reads it: the sidebar line, the menu entry and the view on the #billing route, the
  // price line in the open dialog
  const readAll = async html => {
    const page = await open(html);
    await page.goto(`${base}/#billing`, { waitUntil: 'domcontentloaded' });
    const dom = await page.evaluate(walk.readBillingDom);
    await page.click('[data-action="upload"]');
    return { ...dom, price: await page.evaluate(walk.readPriceLine) };
  };
  const shownAll = await readAll(seenPage());
  assert.deepEqual([shownAll.menu, shownAll.line, shownAll.text.includes(enc.title), shownAll.price],
    [true, '$32.00 available, 4 documents', true, 'The price of this document is $8.00.'], JSON.stringify(shownAll));
  const HIDINGS = [
    ['opacity:0', 'opacity: 0;'],
    ['the 1x1 clipped pattern', 'position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap;'],
    ['no height, overflow hidden', 'height: 0; overflow: hidden;'],
    ['left:-10000px', 'position: relative; left: -10000px;'],
    ['transparent text', 'color: transparent;']];
  for (const [label, rule] of HIDINGS) {
    // on the element the walk reads
    const own = await readAll(seenPage({ css: `#billingLine, #mainNav a[href="#billing"], #main #billing, #uploadPrice { ${rule} }` }));
    assert.deepEqual([own.menu, own.line, own.text, own.price], [false, '', '', ''], `${label} on the element: ${JSON.stringify(own)}`);
    // on a wrapper around it
    const wrapped = await readAll(seenPage({ css: `.wrap { display: block; ${rule} }`,
      menu: '<span class="wrap"><a href="#billing">Billing</a></span>',
      sidebar: '<div class="wrap"><div id="billingLine">$32.00 available, 4 documents</div></div>',
      view: '<div class="wrap"><section id="billing">Billing · Account activity · Document Synthetic walk note −$8.00</section></div>',
      price: '<div class="wrap"><div id="uploadPrice"><p>The price of this document is $8.00.</p></div></div>' }));
    // (a link keeps the colour the browser gives links, so transparent text around the menu entry leaves it seen - as a
    // doctor sees it)
    assert.deepEqual([wrapped.menu, wrapped.line, wrapped.text, wrapped.price], [label === 'transparent text', '', '', ''],
      `${label} on a wrapper: ${JSON.stringify(wrapped)}`);
  }
  // the walk's own steps on hidden parts: the upload step's price line, the Billing view's root
  const hiddenPrice = await walk.uploadDocument(await open(seenPage({ css: '#uploadPrice { opacity: 0; }' })), ctxOf(on), doc);
  assert.equal(walk.priceLineChecks(on, hiddenPrice.price_line)[0].status, 'fail', JSON.stringify(hiddenPrice.price_line));
  const hiddenView = await walk.readBillingView(await open(seenPage({ css: '#billing { opacity: 0; }' })), ctxOf(on), null);
  assert.match(walk.billingViewChecks(on, hiddenView, enc)[0].reason, /drew nothing/);
  // no false red: a price line the walk's own filling scrolled out of a tall dialog's view; a dialog's open animation
  // (opacity 0 for its first two seconds); a modal dialog inside a small box that clips; a first view's entrance fade; a
  // sidebar scrolled so its line is out of view; money hidden in the sidebar while billing is off
  const tall = await walk.uploadDocument(await open(seenPage({ css: '#uploadDialog { max-height: 300px; overflow: auto; } #uploadForm input, #uploadForm select { display: block; margin-top: 500px; }' })),
    ctxOf(on), doc);
  assert.equal(walk.priceLineChecks(on, tall.price_line)[0].status, 'pass', `the tall dialog: ${JSON.stringify(tall.price_line)}`);
  const animated = await walk.uploadDocument(await open(seenPage({ css: 'dialog[open] { animation: pop 2s steps(1, end) both; } @keyframes pop { from { opacity: 0; } }' })),
    ctxOf(on), doc);
  assert.equal(walk.priceLineChecks(on, animated.price_line)[0].status, 'pass', `the open animation: ${JSON.stringify(animated.price_line)}`);
  const boxed = await walk.uploadDocument(await open(seenPage({ around: ['<div style="width: 40px; height: 40px; overflow: hidden;">', '</div>'] })),
    ctxOf(on), doc);
  assert.equal(walk.priceLineChecks(on, boxed.price_line)[0].status, 'pass', `the boxed modal dialog: ${JSON.stringify(boxed.price_line)}`);
  const fade = 'section#billing { animation: enter 2s steps(1, end) both; } @keyframes enter { from { opacity: 0; } }';
  for (const asked of [enc, null]) {
    const read = await walk.readBillingView(await open(seenPage({ css: fade })), ctxOf(on), asked);
    assert.equal(walk.billingViewChecks(on, read, asked)[0].status, 'pass', `the entrance fade (${asked ? 'a document' : 'none'} to name): ${JSON.stringify(read)}`);
  }
  const scrolled = await open(seenPage({ extraNav: Array.from({ length: 60 }, (_, i) => `<a href="#workspace">Extra ${i + 1}</a>`).join(''),
    sidebar: '' , menu: '<div id="billingLine">$32.00 available, 4 documents</div><a href="#billing">Billing</a>' }));
  await scrolled.goto(`${base}/#billing`, { waitUntil: 'domcontentloaded' });
  await scrolled.evaluate(() => { const side = document.getElementById('sidebar'); side.scrollTop = side.scrollHeight; });
  assert.ok(await scrolled.evaluate(() => document.getElementById('billingLine').getBoundingClientRect().bottom < 0), 'the line is scrolled out of view');
  const fromScrolled = await scrolled.evaluate(walk.readBillingDom);
  assert.deepEqual([fromScrolled.menu, fromScrolled.line], [true, '$32.00 available, 4 documents'], JSON.stringify(fromScrolled));
  const offPage = await open(seenPage({ sidebar: '<div id="billingLine" style="opacity: 0">$0.00 available</div>' }));
  await offPage.goto(`${base}/`, { waitUntil: 'domcontentloaded' });
  assert.equal(walk.billingViewChecks(off, await offPage.evaluate(walk.readBillingDom), enc)[0].status, 'pass');
});

test('release 4 (round 3, RL-r3-0-1): in a browser, the Billing view lists the walk\'s document only by its own row - a seen link to #doc/<id> reading its title - never by an earlier document\'s row of the same title', async t => {
  if (playwrightMissing()) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { chromium } = require(walk.PLAYWRIGHT);
  const browser = await chromium.launch({ headless: true });
  t.after(() => browser.close());
  const base = 'http://walk-billing-rows.invalid';
  const id = 'f1000000-0000-4000-8000-0000000000ff';
  const earlier = 'f2000000-0000-4000-8000-0000000000ff';  // an earlier walk's document, uploaded from the same file
  const enc = { id, title: 'Synthetic walk note' };
  const open = async html => {
    const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
    t.after(() => context.close());
    const page = await context.newPage();
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== base) return route.abort();
      if (url.pathname === '/' && route.request().method() === 'GET') {
        return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: html });
      }
      return route.fulfill({ status: 404, contentType: 'text/plain', body: '' });
    });
    return page;
  };
  const on = billingSession(billingBlock({ balance_cents: 1600, available_cents: 3200, documents_left: 4, state: 'ok' }));
  const ctx = () => ({ base, session: on, scan: walk.scanContext({ allowed: [new URL(base).host] }),
    hits: { json: [], header: [], dom: [], file: [], bundle: [] } });
  const SIDEBAR = '<span class="billing-slot"><a href="#billing">$32.00 available</a></span>';
  // the activity table as lane CB's ledgerRow draws it: each row's document a link to its page, its title the text
  const row = (doc, attributes = '') => `<tr${attributes}><td>30 Nov</td><td><b>Document</b></td><td><a href="#doc/${doc}">Synthetic walk note</a></td>`
    + '<td>-$8.00</td><td>$8.00</td></tr>';
  const table = rows => `<h2>Account activity</h2><table><tbody>${rows.join('')}</tbody></table>`;
  for (const [label, rows, said] of [
    ['its own row drawn, an earlier one beside it', [row(id), row(earlier)], null],
    ['its own row twice, the first not shown', [row(id, ' hidden'), row(id), row(earlier)], null],
    ['only an earlier document\'s row of the same title', [row(earlier)], /it draws no row linking to it/],
    ['its own row hidden, the earlier one shown', [row(id, ' hidden'), row(earlier)], /its row linking to it is not seen/],
    ['its own row at opacity 0, the earlier one shown', [row(id, ' style="opacity: 0"'), row(earlier)], /its row linking to it is not seen/]]) {
    const read = await walk.readBillingView(await open(billingReadersPage({ view: table(rows), sidebar: SIDEBAR })), ctx(), enc);
    const [result] = walk.billingViewChecks(on, read, enc);
    assert.equal(result.status, said === null ? 'pass' : 'fail', `${label}: ${result.reason} ${JSON.stringify(read)}`);
    if (said) assert.match(result.reason, said, label);
  }
  // an id served in capitals is read as the page links it, in lower case
  const upper = await walk.readBillingView(await open(billingReadersPage({ view: table([row(id)]), sidebar: SIDEBAR })), ctx(),
    { ...enc, id: id.toUpperCase() });
  assert.equal(walk.billingViewChecks(on, upper, enc)[0].status, 'pass', JSON.stringify(upper));
});

test('release 4: money as the page shows it, and a CSV read as RFC 4180', () => {
  for (const [cents, shown] of [[0, '$0.00'], [1, '$0.01'], [-1, '-$0.01'], [800, '$8.00'], [-800, '-$8.00'], [200000, '$2,000.00'],
    [-123456789, '-$1,234,567.89']]) {
    assert.equal(walk.dollarsOf(cents), shown, String(cents));
  }
  for (const bad of [8.5, '800', null, undefined, NaN]) assert.equal(walk.dollarsOf(bad), null, String(bad));
  assert.deepEqual(walk.csvRows('a,b\r\n"c, d","e ""f"""\nlast'), [['a', 'b'], ['c, d', 'e "f"'], ['last']]);
  assert.deepEqual(walk.csvRows(''), []);
  assert.deepEqual(walk.csvRows('When,What\r\n'), [['When', 'What']]);
  assert.deepEqual(walk.BILLING_CSV_HEADER, ['When', 'What', 'Document', 'Amount', 'On the monthly bill', 'Balance after']);
});

test('release 4: the run reads GET /api/billing and its CSV through the member\'s session, naming the build, and scans every word', async () => {
  const asked = [];
  const respond = (status, body, headers) => ({ status: () => status, text: async () => body, headers: () => headers });
  const summary = { billing: billingBlock(), next: null, bills: [], funds_requests: [], workspace: 'fa000000-0000-4000-8000-000000000002',
    ledger: [ledgerEntry('credit_limit_changed', null, { text: 'Credit limit changed by CPT Studio', detail: '$16.00' })] };
  const make = ({ json = summary, csv = 'When,What,Document,Amount,On the monthly bill,Balance after\r\n', header = {} } = {}) => ({ request: {
    get: async (url, options) => {
      asked.push([new URL(url).pathname, options.headers]);
      return new URL(url).pathname === '/api/billing'
        ? respond(200, JSON.stringify(json), { 'content-type': 'application/json', ...header })
        : respond(200, csv, { 'content-type': 'text/csv; charset=utf-8', 'content-disposition': 'attachment; filename="cpt-studio-billing-2026-11-30.csv"' });
    },
  } });
  const scan = walk.scanContext({});
  const clean = await walk.readBillingApi(make(), { base: BASE }, scan);
  assert.deepEqual(clean.hits, { json: [], header: [], file: [] });  // R4-3's own wording passes (S0-7)
  assert.deepEqual([clean.summary.status, clean.csv.status, clean.csv.type], [200, 200, 'text/csv; charset=utf-8']);
  assert.deepEqual(asked.map(([where]) => where), ['/api/billing', '/api/billing/activity.csv']);
  for (const [, headers] of asked) assert.equal(headers['X-CPT-Studio-Client'], walk.CLIENT_HEADERS['X-CPT-Studio-Client']);
  // a leak in the JSON, the phrase in a header, a word in the CSV: each a hit on its surface
  const leaks = await walk.readBillingApi(make({ json: { ...summary, ledger: [{ ...summary.ledger[0], detail: '12 credits' }] },
    csv: 'When,What\r\n2026-11-30,Using credits: 3\r\n', header: { 'x-note': 'Using credit: $8.00 of $16.00' } }), { base: BASE }, scan);
  assert.deepEqual([leaks.hits.json.map(hit => hit.id), leaks.hits.header.map(hit => hit.id), leaks.hits.file.map(hit => hit.id)],
    [['credit'], ['credit'], ['credit']]);
});

test('release 4 (R4-2): the walk reads the ledger until the document\'s rows are there, scanned and held to the contract', async () => {
  const enc = { id: 'e5c1d3a2-1111-4222-8333-944455556666', title: 'Synthetic walk note' };
  const answers = [{ ledger: [] }, { ledger: [ledgerEntry('document_charge', enc.id)] }];
  const page = { request: { get: async () => {
    const ledger = (answers.shift() || answers[answers.length - 1] || { ledger: [] }).ledger;
    const body = JSON.stringify({ billing: billingBlock(), ledger, next: null, bills: [], funds_requests: [],
      workspace: 'fa000000-0000-4000-8000-000000000002' });
    return { status: () => 200, text: async () => body, headers: () => ({ 'content-type': 'application/json' }) };
  } }, locator: () => ({ isVisible: async () => false }) };
  const ctx = { base: BASE, scan: walk.scanContext({}), hits: { json: [], header: [], dom: [], file: [], bundle: [] }, contract: new Set() };
  const read = await walk.billingLedgerFor(page, ctx, enc);
  assert.equal(read.status, 200);
  assert.equal(read.ledger.length, 1);  // the second read, once the charge row was written
  assert.ok(read.waited_ms >= 2900, String(read.waited_ms));
  assert.deepEqual([...ctx.contract], []);  // each read held to the contract, with no difference
  assert.deepEqual(walk.chargeProblems(read.ledger, enc, 800, 'done'), []);
  // an answer that is no 200 ends the wait at once
  const refused = { request: { get: async () => ({ status: () => 404, text: async () => '{"error": "Not found."}', headers: () => ({}) }) },
    locator: () => ({ isVisible: async () => false }) };
  assert.deepEqual((await walk.billingLedgerFor(refused, ctx, enc)).status, 404);
  assert.equal(walk.CHARGE_WAIT_MS, 90000);  // the sweep's 60 s net and a margin
});

// --- release 4, round 4 of lane RL -------------------------------------------------------------------------------------

// A stand-in answer, as far as the walk reads Playwright's APIResponse.
function standInAnswer(to, status, body, type) {
  return { status: () => status, ok: () => status < 400, text: async () => body, json: async () => JSON.parse(body),
    headers: () => ({ 'content-type': type }), url: () => to, request: () => ({ method: () => 'GET', postDataJSON: () => null }) };
}

// main() run whole on a stand-in server, through `standInWalk` (walkWithStandInPlaywright's copy of walk.cjs: no browser
// is started), in the answers-file mode (it uploads nothing): {code, evidence, server}.
async function standInMain(server, standInWalk) {
  const dir = scratch();
  const creds = privateFile(dir, 'synthetic-login.json', { username: 'walk-member-synthetic', password: 'synthetic-not-a-secret-7' });
  const docs = path.join(dir, 'synthetic-walk-note.txt');
  fs.writeFileSync(docs, 'SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT\nDate of service: 2026-11-05\nColonoscopy with polypectomy.\n');
  const answers = path.join(dir, 'answers.json');
  fs.writeFileSync(answers, JSON.stringify({ schema: walk.ANSWERS_SCHEMA, encounter: STAND_IN_ID, round: 1, use_all_found: false,
    service_date: null, answers: [{ question_id: 'q1', text: 'Yes, one polyp was removed.' }] }));
  const out = path.join(dir, 'out');
  const argv = ['--base-url', server.base, '--admin-url', server.admin, '--credentials', creds, '--docs', docs, '--out', out,
    '--allow-live-provider', '--deadline-seconds', '60', '--encounter', STAND_IN_ID, '--answers', answers];
  const original = [process.stdout.write, process.stderr.write];
  const debug = process.env.DEBUG;
  delete process.env.DEBUG;
  globalThis.__WALK_STAND_IN__ = server;
  process.stdout.write = () => true;
  process.stderr.write = () => true;
  let code;
  try {
    code = await standInWalk.main(argv);
  } finally {
    [process.stdout.write, process.stderr.write] = original;
    if (debug !== undefined) process.env.DEBUG = debug;
    delete globalThis.__WALK_STAND_IN__;
  }
  return { code, evidence: JSON.parse(fs.readFileSync(path.join(out, 'evidence.json'), 'utf8')), server };
}

const RL_R4_LEAK = JSON.stringify({ error: 'Not found.', detail: 'claude-fable-5-2 answered req_abcdef123456 with 12000 tokens' });

test('release 4 (round 4, RL-r4-0-0): the activity CSV\'s answer is scanned whatever its status - a refusal\'s body as an API answer is, so a leak in billing off\'s 404 fails scan.billing as one in GET /api/billing\'s does', async () => {
  const OFF = JSON.stringify({ error: 'Not found.' });
  const make = answers => ({ request: { get: async url => standInAnswer(url, ...answers[new URL(url).pathname]) } });
  const read = (summary, csv) => walk.readBillingApi(make({ '/api/billing': summary, '/api/billing/activity.csv': csv }), { base: BASE },
    walk.scanContext({}));
  // the run's three checks of these reads, composed as main() composes them
  const judged = (session, api) => Object.fromEntries([...walk.billingApiChecks(session, api.summary),
    ...walk.billingCsvChecks(session, api.csv),
    ...walk.checkScan('scan.billing', [...api.hits.json, ...api.hits.header, ...api.hits.file], 'the practice\'s billing answers and its CSV')]
    .map(item => [item.id, item.status]));
  const off = billingSession(null);
  // billing off, both answers as the server writes them: all three pass
  const clean = await read([404, OFF, 'application/json'], [404, OFF, 'application/json']);
  assert.deepEqual(clean.hits, { json: [], header: [], file: [] });
  assert.deepEqual(judged(off, clean), { 'billing.api': 'pass', 'billing.csv': 'pass', 'scan.billing': 'pass' });
  // billing off and the CSV's 404 leaking, in JSON and in plain text: scan.billing fails - the body read as an API answer
  // is, its hits on the json surface, named by the CSV's address and status - while billing.csv passes on its 404
  for (const [label, body, type] of [['JSON', RL_R4_LEAK, 'application/json'],
    ['text', 'Not found. Anthropic answered with 12000 tokens.', 'text/plain']]) {
    const leak = await read([404, OFF, 'application/json'], [404, body, type]);
    assert.deepEqual(judged(off, leak), { 'billing.api': 'pass', 'billing.csv': 'pass', 'scan.billing': 'fail' }, label);
    assert.ok(leak.hits.file.length > 0, label);
    for (const hit of leak.hits.file) {
      assert.equal(hit.surface, 'json', label);
      assert.match(hit.where, /^GET \/api\/billing\/activity\.csv \(404\)/, label);
    }
  }
  // the control: the same body on GET /api/billing fails billing.api and scan.billing, as it always did
  const control = await read([404, RL_R4_LEAK, 'application/json'], [404, OFF, 'application/json']);
  assert.deepEqual(judged(off, control), { 'billing.api': 'fail', 'billing.csv': 'pass', 'scan.billing': 'fail' });
  // billing on and the CSV refused with a leak: billing.csv fails on its status, scan.billing on its body
  const on = billingSession();
  const summary = JSON.stringify({ billing: billingBlock(), ledger: [], next: null, bills: [], funds_requests: [], workspace: on.workspace.id });
  const refused = await read([200, summary, 'application/json'], [404, RL_R4_LEAK, 'application/json']);
  assert.deepEqual(judged(on, refused), { 'billing.api': 'pass', 'billing.csv': 'fail', 'scan.billing': 'fail' });
  // a CSV that answers 200 is still read as a file, line by line: its leak a file hit
  const file = await read([200, summary, 'application/json'],
    [200, 'When,What,Document,Amount,On the monthly bill,Balance after\r\n2026-11-30,Using credits: 3,,0.00,No,0.00\r\n', 'text/csv; charset=utf-8']);
  assert.deepEqual(file.hits.file.map(hit => [hit.id, hit.surface]), [['credit', 'file']]);
});

test('release 4 (round 4, RL-r4-0-0): main() fails scan.billing when billing is off and the activity CSV\'s 404 leaks, and passes it when the 404 is the server\'s', async () => {
  const standInWalk = walkWithStandInPlaywright();
  const leaking = (server, body, type) => {
    const get = server.page.request.get;
    server.page.request.get = async (to, options) => (new URL(to).pathname === '/api/billing/activity.csv'
      ? standInAnswer(to, 404, body, type) : get(to, options));
    return server;
  };
  const statuses = evidence => Object.fromEntries(evidence.run_checks.filter(item => /^(billing\.(api|csv)|scan\.billing)$/.test(item.id))
    .map(item => [item.id, item.status]));
  const clean = await standInMain(standInServer({ billing: null }), standInWalk);
  assert.deepEqual(statuses(clean.evidence), { 'billing.api': 'pass', 'billing.csv': 'pass', 'scan.billing': 'pass' });
  assert.equal(clean.evidence.run_error, null);
  // (the stand-in's session is not the contract's whole - contract.session fails in every stand-in run - so the leak is
  // judged against the clean run: the same run checks fail, and scan.billing besides)
  const before = clean.evidence.summary.run_checks_failed;
  assert.ok(!before.includes('scan.billing'), JSON.stringify(before));
  for (const [label, body, type] of [['JSON', RL_R4_LEAK, 'application/json'],
    ['text', 'Not found. Anthropic answered with 12000 tokens.', 'text/plain']]) {
    const leak = await standInMain(leaking(standInServer({ billing: null }), body, type), standInWalk);
    assert.deepEqual(statuses(leak.evidence), { 'billing.api': 'pass', 'billing.csv': 'pass', 'scan.billing': 'fail' }, label);
    assert.match(leak.evidence.run_checks.find(item => item.id === 'scan.billing').reason, /GET \/api\/billing\/activity\.csv \(404\)/, label);
    assert.deepEqual(leak.evidence.summary.run_checks_failed, [...before, 'scan.billing'], label);
    assert.equal(leak.evidence.run_error, null, label);
    assert.equal(leak.code, 1, label);
  }
});

test('release 4 (round 4, RL-r4-0-4): the credit phrases take node\'s own white space between their words and nothing else - the set ops/scan_customer.py is held to', () => {
  // ECMAScript's WhiteSpace and LineTerminator, as test_verify_scan_customer.py's JS_WHITE_SPACE lists them
  const WHITE_SPACE = [0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x20, 0xa0, 0x1680, ...Array.from({ length: 11 }, (_, i) => 0x2000 + i), 0x2028, 0x2029,
    0x202f, 0x205f, 0x3000, 0xfeff];
  const phrases = Object.fromEntries(walk.compileDenylist(DENYLIST).allowedPhrases.map(p => [p.id, new RegExp(p.regex.source, 'i')]));
  const took = { node: [], using_credit: [], credit_limit: [] };
  for (let point = 0; point <= 0xffff; point += 1) {
    const between = String.fromCharCode(point);
    if (/\s/.test(between)) took.node.push(point);
    if (phrases.using_credit.test(`Using${between}credit: $8.00 of $16.00`)) took.using_credit.push(point);
    if (phrases.credit_limit.test(`Credit${between}limit changed by CPT Studio`)) took.credit_limit.push(point);
  }
  assert.deepEqual(took, { node: WHITE_SPACE, using_credit: WHITE_SPACE, credit_limit: WHITE_SPACE });
  // beyond the BMP nothing is white space to node, and nothing there joins a phrase's words
  for (const point of [0x10000, 0x1f600, 0x10ffff]) {
    const between = String.fromCodePoint(point);
    assert.equal(/\s/.test(between) || phrases.using_credit.test(`Using${between}credit:`), false, point.toString(16));
  }
  // the walk reads a run of white space as one space before any phrase (collapse), so a mixed run passes as the scanner
  // now reads it - and a header, the plural, a word between, still hit
  const ctx = walk.scanContext({});
  for (const surface of ['dom', 'json', 'file']) {
    assert.deepEqual(walk.scanText('Using \u00a0\t\u2028credit: $8.00 of $16.00', ctx, surface), [], surface);
    assert.deepEqual(walk.scanText('Credit\u3000\ufeff limit changed by CPT Studio', ctx, surface), [], surface);
  }
  const ids = (text, surface) => [...new Set(walk.scanText(text, ctx, surface).map(hit => hit.id))];
  assert.deepEqual(ids('Credit\u00a0limit changed by CPT Studio', 'header'), ['credit']);
  assert.deepEqual(ids('Using\u00a0credits: 12', 'json'), ['credit']);
  assert.deepEqual(ids('Using no credit: 3', 'json'), ['credit']);
});

test('release 4 (round 4, RL-r4-0-3): page.errors fails on any uncaught error the page throws - a script refused at load, with no stack, as much as one that names its place - and passes a page that throws none', () => {
  assert.deepEqual(walk.pageErrorChecks([]), [{ id: 'page.errors', status: 'pass', reason: 'the page threw no uncaught error' }]);
  // watchPageErrors: the one listener the run registers, and what it keeps of each error
  const handlers = {};
  const errors = walk.watchPageErrors({ on: (event, handler) => { (handlers[event] = handlers[event] || []).push(handler); } });
  assert.deepEqual(Object.keys(handlers), ['pageerror']);
  assert.equal(handlers.pageerror.length, 1);
  const refused = new SyntaxError('Identifier \'SLOTS\' has already been declared');
  refused.stack = '';  // a script refused at load reaches pageerror with an empty stack (Playwright 1.59.1, measured)
  const located = new Error('synthetic RL-r4-0-3: billing.js failed at load');
  located.stack = 'Error: synthetic RL-r4-0-3: billing.js failed at load\n    at https://cpt.example.test/static/studio/billing.js:2:7';
  for (const error of [refused, located, refused, 'a thrown string']) handlers.pageerror[0](error);
  assert.deepEqual(errors, [
    { name: 'SyntaxError', message: 'Identifier \'SLOTS\' has already been declared', at: null },
    { name: 'Error', message: 'synthetic RL-r4-0-3: billing.js failed at load', at: 'at https://cpt.example.test/static/studio/billing.js:2:7' },
    { name: 'SyntaxError', message: 'Identifier \'SLOTS\' has already been declared', at: null },
    { name: 'Error', message: 'a thrown string', at: null }]);
  // one error: named; several: counted all, listed once each, three in the reason and all of them in the data
  const [one] = walk.pageErrorChecks(errors.slice(0, 1));
  assert.deepEqual([one.status, one.reason], ['fail', 'the page threw 1 uncaught error(s): SyntaxError: Identifier \'SLOTS\' has already been declared']);
  const [all] = walk.pageErrorChecks(errors);
  assert.equal(all.status, 'fail');
  assert.equal(all.reason, 'the page threw 4 uncaught error(s): SyntaxError: Identifier \'SLOTS\' has already been declared; Error: synthetic '
    + 'RL-r4-0-3: billing.js failed at load (at https://cpt.example.test/static/studio/billing.js:2:7); Error: a thrown string');
  assert.equal(all.data.errors.length, 3);
  const many = Array.from({ length: 5 }, (_, i) => ({ name: 'Error', message: `synthetic ${i}`, at: null }));
  assert.match(walk.pageErrorChecks(many)[0].reason, /^the page threw 5 uncaught error\(s\): Error: synthetic 0; Error: synthetic 1; Error: synthetic 2; \.\.\.$/);
});

test('release 4 (round 4, RL-r4-0-3): main() records every uncaught page error as the run check page.errors, which fails the run whatever the billing mode', async () => {
  const standInWalk = walkWithStandInPlaywright();
  // the stand-in page keeps the run's pageerror listeners, and its first page (the sign-in) throws `error` once loaded
  const throwing = (server, error) => {
    const handlers = [];
    const goto = server.page.goto;
    let pending = error;
    server.page.on = (event, handler) => { if (event === 'pageerror') handlers.push(handler); };
    server.page.goto = async (...args) => {
      await goto(...args);
      if (pending) for (const handler of handlers) handler(pending);
      pending = null;
    };
    return { server, handlers };
  };
  const pageErrors = evidence => evidence.run_checks.filter(item => item.id === 'page.errors');
  const funded = billingBlock({ state: 'ok', documents_left: 3, available_cents: 2400, balance_cents: 800 });
  for (const [label, billing] of [['billing off', null], ['billing on', funded]]) {
    const quiet = throwing(standInServer({ billing, ledger: () => [charged(1)] }), null);
    const clean = await standInMain(quiet.server, standInWalk);
    assert.equal(quiet.handlers.length, 1, label);  // the run's one listener
    assert.deepEqual(pageErrors(clean.evidence).map(item => [item.status, item.reason]), [['pass', 'the page threw no uncaught error']], label);
    assert.ok(!clean.evidence.summary.run_checks_failed.includes('page.errors'), label);
    const refused = new SyntaxError('Identifier \'SLOTS\' has already been declared');
    refused.stack = '';
    const loud = throwing(standInServer({ billing, ledger: () => [charged(1)] }), refused);
    const thrown = await standInMain(loud.server, standInWalk);
    assert.deepEqual(pageErrors(thrown.evidence).map(item => [item.status, item.reason]),
      [['fail', 'the page threw 1 uncaught error(s): SyntaxError: Identifier \'SLOTS\' has already been declared']], label);
    // the error fails the run, beside what the clean run failed, and nothing else
    assert.deepEqual(thrown.evidence.summary.run_checks_failed, [...clean.evidence.summary.run_checks_failed, 'page.errors'], label);
    assert.equal(thrown.code, 1, label);
  }
});

test('release 4 (round 4, RL-r4-0-3): in a browser, page.errors fails a page whose second script is refused at load or throws there, and passes one whose scripts both run', async t => {
  if (playwrightMissing()) {
    t.skip(`no Playwright at ${walk.PLAYWRIGHT}`);
    return;
  }
  const { chromium } = require(walk.PLAYWRIGHT);
  const browser = await chromium.launch({ headless: true });
  t.after(() => browser.close());
  const base = 'http://walk-page-errors.invalid';
  const PAGE = '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>The walk\'s page errors</title>'
    + '<script defer src="/static/studio/app.js"></script><script defer src="/static/studio/billing.js"></script></head>'
    + '<body><main id="main"></main></body></html>';
  const APP = '\'use strict\';\nconst SLOTS = [\'billingLine\'];\nwindow.appRan = SLOTS.length === 1;\n';
  const open = async billing => {
    const context = await browser.newContext();
    t.after(() => context.close());
    const page = await context.newPage();
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== base) return route.abort();
      const files = { '/': ['text/html; charset=utf-8', PAGE], '/static/studio/app.js': ['text/javascript', APP],
        '/static/studio/billing.js': ['text/javascript', billing] };
      const [type, body] = files[url.pathname] || ['text/plain', ''];
      return route.fulfill({ status: files[url.pathname] ? 200 : 404, contentType: type, body });
    });
    const errors = walk.watchPageErrors(page);
    await page.goto(`${base}/`, { waitUntil: 'load' });
    await page.evaluate(() => new Promise(resolve => { setTimeout(resolve, 100); }));  // every error of the load reported
    return { page, errors };
  };
  // two classic scripts declaring one top-level name, as lane CB's 5826fae54 met lane CU's app.js (NEEDS.md item 12):
  // the browser refuses the second at load, with no stack - no script's address to tell it by - and it never runs
  const clash = await open('\'use strict\';\nconst SLOTS = [\'uploadPrice\'];\nwindow.billingRan = true;\n');
  assert.deepEqual(walk.pageErrorChecks(clash.errors).map(item => [item.status, item.reason]),
    [['fail', 'the page threw 1 uncaught error(s): SyntaxError: Identifier \'SLOTS\' has already been declared']]);
  assert.deepEqual(clash.errors.map(item => item.at), [null]);
  assert.deepEqual(await clash.page.evaluate(() => [window.appRan === true, window.billingRan === true]), [true, false]);
  // a script that throws at load names its place
  const thrown = await open('\'use strict\';\nthrow new Error(\'synthetic RL-r4-0-3: billing.js failed at load\');\n');
  assert.deepEqual(walk.pageErrorChecks(thrown.errors).map(item => [item.status, item.reason]), [['fail', 'the page threw 1 uncaught error(s): '
    + `Error: synthetic RL-r4-0-3: billing.js failed at load (at ${base}/static/studio/billing.js:2:7)`]]);
  // an unhandled rejection is an uncaught error too
  const rejected = await open('\'use strict\';\nPromise.reject(new Error(\'synthetic RL-r4-0-3: a rejection nobody handles\'));\n');
  assert.equal(walk.pageErrorChecks(rejected.errors)[0].status, 'fail');
  // the second script in a block of its own (lane CB's file since ea272be3f): nothing thrown, both scripts ran
  const scoped = await open('\'use strict\';\n{\n  const SLOTS = [\'uploadPrice\'];\n  window.billingRan = SLOTS.length === 1;\n}\n');
  assert.deepEqual(walk.pageErrorChecks(scoped.errors).map(item => item.status), ['pass']);
  assert.deepEqual(await scoped.page.evaluate(() => [window.appRan === true, window.billingRan === true]), [true, true]);
});

test('D558: --workspace names a vein or a weight-loss workspace exactly, its parentheses and spaces as they are', () => {
  for (const name of ['Vascular surgery (vein)', 'Bariatrics (weight loss)']) {
    const session = { can_review: true, acknowledgement: 'I reviewed this code against the document.',
      workspace: { id: 'w1', name, specialty: name } };
    assert.equal(walk.parseArgs([...REQUIRED, '--workspace', name]).workspace, name);
    assert.equal(walk.parseArgs([...REQUIRED, `--workspace=${name}`]).workspace, name);
    assert.deepEqual(walk.sessionProblems(session, { allowLiveProvider: true, workspace: name }), []);
    assert.match(walk.sessionProblems(session, { allowLiveProvider: true, workspace: 'Gastroenterology' }).join(),
      new RegExp(`signed in to the workspace "${name.replace(/[()]/g, '\\$&')}", not "Gastroenterology"`));
    assert.match(walk.sessionProblems(session, { allowLiveProvider: true, workspace: name.toLowerCase() }).join(),
      /signed in to the workspace/, 'compared exactly, as provisioning stores a name');
  }
});

test('D1120: --workspace names an eye workspace exactly, its parentheses and spaces as they are', () => {
  const name = 'Ophthalmology (eyes)';
  const session = { can_review: true, acknowledgement: 'I reviewed this code against the document.',
    workspace: { id: 'w1', name, specialty: name } };
  assert.equal(walk.parseArgs([...REQUIRED, '--workspace', name]).workspace, name);
  assert.equal(walk.parseArgs([...REQUIRED, `--workspace=${name}`]).workspace, name);
  assert.deepEqual(walk.sessionProblems(session, { allowLiveProvider: true, workspace: name }), []);
  assert.match(walk.sessionProblems(session, { allowLiveProvider: true, workspace: 'Gastroenterology' }).join(),
    /signed in to the workspace "Ophthalmology \(eyes\)", not "Gastroenterology"/);
  assert.match(walk.sessionProblems(session, { allowLiveProvider: true, workspace: name.toLowerCase() }).join(),
    /signed in to the workspace/, 'compared exactly, as provisioning stores a name');
});
