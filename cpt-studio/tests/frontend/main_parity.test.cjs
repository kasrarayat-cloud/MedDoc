'use strict';
// The lead's D1152 (on the anesthesia build's S6): the page a live category's round is drawn on is main 78d6f6b0's.
// Every customer fixture (tests/fixtures/customer: documents of rounds that are no anesthesia round, each code row's
// three anesthesia keys null, as this branch's server serves them) is drawn twice and the markup compared byte for byte:
// by main 78d6f6b0's app.js - vendored in tests/fixtures/main-78d6f6b0, checked against its git blob before it is loaded
// (tests/support/main_78d6f6b0.py's pattern) - given main's payload, the fixture without the three keys, which main's
// server never served; and by this branch's app.js given the fixture as served. Compared: the whole review page, each
// code row and each line's detail as the review dialog states it. The controls: main's page is main's code (its blob,
// and no anesthesia drawing in it), and a code row carrying an anesthesia round's details is drawn otherwise by this
// branch's page, so no comparison here is vacuous. tests/test_live_category_parity.py runs this file in the Django suite.
// Re-aimed by the merge of main's release 4.7 into the anesthesia build (the lead's D1180): main 09dee0ef's page
// (release 4.7's: the viewer's second-reading line, each quote's reading), where it was main 2a9ff087's.
// Re-aimed again by main's model words (#1590, main 78d6f6b0; the verifier's F3, the lead's D1222): main 78d6f6b0's
// page (a diagnosis row held by the server's 'decidable' where the vendor-name filter rewrote its code), where it was
// main 09dee0ef's.
// DA-27: a moment is told in the practice's own time zone, where main told every one in UTC. That is the one difference
// meant, so main's page is given this branch's words for a moment at the three places where it made its own (MOMENTS,
// each found once in its source), and everything else of it is main's and compared as before.
// Run: node --test tests/frontend/main_parity.test.cjs
const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const app = require('../../studio/static/studio/app.js');
const preview = require('../../ops/dev_preview_server.cjs');

const ROOT = path.join(__dirname, '..', '..');
const FIXTURES = path.join(ROOT, 'tests', 'fixtures', 'customer');
const MAIN_APP = path.join(ROOT, 'tests', 'fixtures', 'main-78d6f6b0', 'app.js.txt');
const MAIN_BLOB = '1da3a78d19ae642db6565f257f824b8e0b888c48'; // main 78d6f6b0's cpt-studio/studio/static/studio/app.js
const KEYS = ['anesthesia', 'second_check_anesthesia', 'base_units'];
const ENCOUNTERS = fs.readdirSync(FIXTURES).filter(name => /^encounter-.+\.json$/.test(name)).sort();
const fixture = name => preview.withContractKeys(name, JSON.parse(fs.readFileSync(path.join(FIXTURES, name), 'utf8')));
const clone = value => JSON.parse(JSON.stringify(value));

function blobId(data) {
  return crypto.createHash('sha1').update(Buffer.concat([Buffer.from(`blob ${data.length}\0`), data])).digest('hex');
}

// where main's page tells a moment, and what it says there instead: this branch's page (`branch`) is asked (DA-27)
const MOMENTS = [
  ['  const time = typeof value === \'string\' ? Date.parse(value) : NaN;\n'
    + '  if (Number.isNaN(time)) return \'\';\n'
    + '  const date = new Date(time);\n'
    + '  const clock = `${String(date.getUTCHours()).padStart(2, \'0\')}:${String(date.getUTCMinutes()).padStart(2, \'0\')}`;\n'
    + '  return `${date.getUTCDate()} ${MONTHS[date.getUTCMonth()].slice(0, 3)} ${date.getUTCFullYear()}, ${clock} UTC`;\n',
  '  return branch.formatTimestamp(value);\n'],
  ["formatDate(String(item.withdrawn ?? '').slice(0, 10))", 'branch.formatDay(item.withdrawn)'],
  ["formatDate(String(corrected.at ?? '').slice(0, 10))", 'branch.formatDay(corrected.at)'],
];

// main 78d6f6b0's page, loaded as node loads a CommonJS file (its own module object; this process's globals)
function loadMain(moments = MOMENTS) {
  const data = fs.readFileSync(MAIN_APP);
  assert.equal(blobId(data), MAIN_BLOB, "tests/fixtures/main-78d6f6b0/app.js.txt is not main 78d6f6b0's blob");
  let source = data.toString('utf8');
  for (const [theirs, ours] of moments) {
    assert.equal(source.split(theirs).length, 2, `main 78d6f6b0's page does not say this once: ${theirs}`);
    source = source.replace(theirs, () => ours);
  }
  const holder = { exports: {} };
  const run = vm.compileFunction(source, ['exports', 'require', 'module', '__filename', '__dirname', 'branch'],
    { filename: 'main-78d6f6b0 studio/static/studio/app.js' });
  run(holder.exports, require, holder, MAIN_APP, path.dirname(MAIN_APP), app);
  return holder.exports;
}
const main = loadMain();

// main's payload of a fixture: each code row without the three keys, each asserted null first
function mainPayload(doc, name) {
  const out = clone(doc);
  for (const code of out.codes || []) {
    for (const key of KEYS) {
      assert.ok(Object.hasOwn(code, key), `${name} ${code.line}: the fixture's row lacks ${key}`);
      assert.equal(code[key], null, `${name} ${code.line}: ${key} is not null`);
      delete code[key];
    }
  }
  return out;
}

function ui(doc) {
  return { open: new Set(), answers: new Map(), ack: null, reconnecting: false, nowMs: Date.parse(doc?.progress?.server_time || '2026-11-20T00:00:00Z'), clock: 0 };
}

// each page's state as a member's page holds it: the session, the document, no route (this branch's page has the session
// whichever is drawn: it tells main's moments too)
function drawn(page, doc) {
  app.state.session = fixture('session.json');
  Object.assign(page.state, { session: fixture('session.json'), doc, route: null });
  return page.reviewView(doc, ui(doc));
}

test("main 78d6f6b0's page is its own code: its blob, loaded apart from this branch's, with no anesthesia drawing", () => {
  assert.equal(blobId(fs.readFileSync(MAIN_APP)), MAIN_BLOB);
  assert.notEqual(main, app);
  assert.notEqual(main.state, app.state);
  assert.equal(typeof main.reviewView, 'function');
  assert.equal(main.anesthesiaLines, undefined);
  assert.equal(typeof app.anesthesiaLines, 'function');
  assert.ok(ENCOUNTERS.length >= 10, ENCOUNTERS.join());
});

test("every customer fixture's review page is main 78d6f6b0's, byte for byte (D1152)", () => {
  let rows = 0;
  for (const name of ENCOUNTERS) {
    const doc = fixture(name);
    const theirs = mainPayload(doc, name);
    assert.equal(drawn(app, clone(doc)), drawn(main, clone(theirs)), name);
    rows += (doc.codes || []).length;
  }
  assert.ok(rows >= 10, `only ${rows} code rows drawn`);
});

test("DA-27, the control: main's own page tells each moment in UTC, and this branch's tells the same ones in the practice's time zone", () => {
  const before = loadMain([]);
  const count = (markup, moment) => (markup.match(moment) || []).length;
  let moments = 0;
  for (const name of ENCOUNTERS) {
    const doc = fixture(name);
    const old = drawn(before, mainPayload(doc, name));
    const ours = drawn(app, clone(doc));
    assert.equal(count(ours, /\b\d{1,2}:\d{2} [AP]M P[SD]T\b/g), count(old, /\b\d{2}:\d{2} UTC\b/g), name);
    assert.doesNotMatch(ours, /\bUTC\b/, name);
    moments += count(old, /\b\d{2}:\d{2} UTC\b/g);
  }
  assert.ok(moments >= 10, `only ${moments} moments drawn`);
});

test("every code row and every line's review-dialog detail is main 78d6f6b0's, byte for byte (D1152)", () => {
  for (const name of ENCOUNTERS) {
    const doc = fixture(name);
    const theirs = mainPayload(doc, name);
    (doc.codes || []).forEach((code, position) => {
      const other = theirs.codes[position];
      assert.equal(app.codeRow(code, doc, position), main.codeRow(other, theirs, position), `${name} ${code.line}`);
      assert.equal(app.lineDetail(code), main.lineDetail(other), `${name} ${code.line}`);
    });
  }
});

test("the control: a row carrying an anesthesia round's details is drawn otherwise by this branch's page", () => {
  const doc = fixture('encounter-ready.json');
  const code = clone(doc.codes[0]);
  const block = { kind: 'time', role: 'crna', add_on_to: null, date: '2026-10-05', segments: [{ start: '08:02', stop: '08:29' }],
    minutes: 27, physical_status: 'P2', mode: 'mac', procedure: null };
  const anesthesia = { ...code, units: null, anesthesia: block, second_check_anesthesia: { ...block, minutes: 25 }, base_units: 3 };
  const theirs = mainPayload({ codes: [clone(code)] }, 'control').codes[0];
  assert.equal(app.codeRow(code, doc, 0), main.codeRow(theirs, doc, 0)); // the plain row: the same markup
  const ours = app.codeRow(anesthesia, doc, 0);
  assert.notEqual(ours, main.codeRow(anesthesia, doc, 0));
  assert.match(ours, /Anesthesia: Nurse anesthetist \(CRNA\) · Paid by anesthesia time · 08:02 to 08:29 · 27 minutes/);
  assert.match(ours, /CMS base units \(Medicare\): 3/);
  assert.match(ours, /Second check&#x27;s anesthesia details: Nurse anesthetist \(CRNA\) · Paid by anesthesia time · 08:02 to 08:29 · 25 minutes/);
  assert.equal(app.lineDetail(anesthesia).split(' · ')[0], '27 minutes');
});
