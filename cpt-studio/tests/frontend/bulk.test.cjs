'use strict';
// The bulk upload's page logic (studio/static/studio/bulk.js): its pure parts, and the view driven through a fake
// registry - a batch uploaded one file at a time, stopped by billing's refusal, by the batch's limit and by the role,
// a file refused on its own, each file's Stop and the batch's, the page's escaping, and the read-only view of a member
// who cannot upload - and through the REAL page registry (app.js's registry(), as refutation 1 drove it): the batch kept
// through a sign-in (X3) and the view's refreshes marked as polls (X4); and the "Needs your date" card bulk.js draws on a
// document's own page (the lead's D630: a date the readings could not settle is given there, one document at a time -
// the tests of the page's former list of dates were dropped or moved to the card, each named in REPAIR-8.md).
// Synthetic data only. Run: node --test tests/frontend/bulk.test.cjs
const test = require('node:test');
const assert = require('node:assert/strict');

const bulk = require('../../studio/static/studio/bulk.js');
const { dom } = require('./mini_dom.cjs');

const WORKSPACE = 'fa000000-0000-4000-8000-000000000002';
const ID = n => `9d2c1f0e-0000-4000-8000-${String(n).padStart(12, '0')}`;
const BYTES = n => Uint8Array.from({ length: n }, (_, i) => (i * 37 + 11) & 255);
// the browser's getRandomValues, as a test can repeat it: other bytes at every call
let drawn = 0;
const RANDOM = n => Uint8Array.from({ length: n }, (_, i) => ((drawn += 1) * 101 + i * 37) & 255);
const file = (name, size = 2048) => ({ name, size });

function row(n, changes = {}) {
  return { id: ID(n), title: `Synthetic note ${n}`, state: 'needs_date', state_label: 'Date of service needed',
    service_date: null, insurance: 'medicare', created_at: '2026-12-03T00:10:00Z',
    date: { source: null, quote: null, page: null, reason: 'no_date', found: [], suggested: null }, ...changes };
}

// A fake registry: api answers from ``answers`` (a function of (path, init) giving {status, body}); every call recorded
function registry(answers, { canReview = true } = {}) {
  const calls = [];
  const toasts = [];
  const views = new Map();
  return {
    calls, toasts, views,
    api: async (path, init = {}) => { calls.push({ path, ...init }); return answers(path, init); },
    session: () => ({ can_review: canReview, workspace: { id: WORKSPACE } }),
    onSession: () => {}, registerView: (name, spec) => { views.set(name, spec); return true; },
    slot: () => null, toast: message => toasts.push(message), stamp: app.formatTimestamp,
  };
}

function slot() {
  return { innerHTML: '', isConnected: true, contains: () => true };
}

class FakeForm {
  constructor() { this.parts = []; }
  append(name, value, filename) { this.parts.push(filename === undefined ? [name, value] : [name, value, filename]); }
  get(name) { return (this.parts.find(([key]) => key === name) || [])[1]; }
}

function view(answers, options = {}) {
  const reg = registry(answers, options);
  const place = slot();
  const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm,
    setTimer: () => 1, clearTimer: () => {} });
  page.start(null);
  return { reg, place, page };
}

const listOf = rows => ({ status: 200, body: { documents: rows, needs_date: rows.length, limit: 20, batch: null, workspace: WORKSPACE } });

// --- pure ---------------------------------------------------------------------------------------------------------

test('the words: a real day only, a size, and every server string escaped', () => {
  assert.equal(bulk.dayText('2026-09-14'), 'Sep 14, 2026');
  for (const bad of ['2026-02-30', '2026-9-14', '09/14/2026', '', null, 20260914]) assert.equal(bulk.dayText(bad), '', String(bad));
  assert.equal(bulk.sizeText(2048), '2 KB');
  assert.equal(bulk.sizeText(3 * 1024 * 1024), '3.0 MB');
  assert.equal(bulk.escapeHtml('<b>"x"</b> & \'`'), '&lt;b&gt;&quot;x&quot;&lt;/b&gt; &amp; &#x27;&#x60;');
});

test('a key is a version 4 UUID made from the random bytes given', () => {
  const key = bulk.newKey(BYTES);
  assert.match(key, /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
  assert.equal(bulk.newKey(BYTES), key, 'the same bytes, the same key');
});

test('the files a batch takes: PDFs by name, not empty, at most 15 MB; every other refused with why (how many: the server\'s limit, the chooser\'s rule - D636)', () => {
  const chosen = [file('a.pdf'), file('b.PDF'), file('c.docx'), file('d.pdf', 0), file('e.pdf', bulk.MAX_BYTES + 1), file('f.pdf', bulk.MAX_BYTES)];
  const { files, refused } = bulk.pickFiles(chosen, 'medicaid', BYTES);
  assert.deepEqual(files.map(entry => [entry.name, entry.insurance, entry.status]),
    [['a.pdf', 'medicaid', 'waiting'], ['b.PDF', 'medicaid', 'waiting'], ['f.pdf', 'medicaid', 'waiting']]);
  assert.deepEqual(refused, [{ name: 'c.docx', why: bulk.PDF_ONLY }, { name: 'd.pdf', why: bulk.EMPTY },
    { name: 'e.pdf', why: bulk.TOO_LARGE }]);
  assert.ok(files.every(entry => /^[0-9a-f-]{36}$/.test(entry.key)));
  const many = bulk.pickFiles(Array.from({ length: 202 }, (_, i) => file(`n${i}.pdf`)), 'unknown', BYTES);
  assert.deepEqual([many.files.length, many.refused.length], [202, 0], 'pickFiles counts: the count is the chooser\'s rule');
});

test('one file\'s upload: the file, its insurance, the batch and its practice, its own key, the attestation, and never a date', () => {
  const entry = { name: 'visit.pdf', file: { synthetic: true }, insurance: 'commercial', key: 'k1' };
  const form = bulk.uploadForm(entry, 'b1', WORKSPACE, FakeForm);
  assert.deepEqual(form.parts, [['file', { synthetic: true }, 'visit.pdf'], ['insurance', 'commercial'], ['batch', 'b1'],
    ['workspace', WORKSPACE], ['client_key', 'k1'], ['synthetic_attestation', 'yes']]);
  assert.equal(bulk.uploadForm({ ...entry, insurance: 'other' }, 'b1', WORKSPACE, FakeForm).get('insurance'), 'unknown');
});

test('an answer stops the batch, refuses its file alone, or uploads it', () => {
  assert.deepEqual(bulk.outcome({ status: 201, body: { id: ID(1) } }), { kind: 'uploaded', id: ID(1) });
  assert.equal(bulk.outcome({ status: 201, body: { id: 'x' } }).kind, 'stop', 'an id this page cannot read stops it');
  // repair 8 (D629 (10), (11)): a stop's words in each file's row are a few of the page's own, in a place that never grows
  const billing = bulk.outcome({ status: 409, body: { error: 'Uploads are paused: what is available is below the price of one document.', details: { billing: 'funds' } } });
  assert.deepEqual(billing, { kind: 'stop', reason: 'billing', why: bulk.STOP_WHY.funds });
  assert.equal(bulk.outcome({ status: 409, body: { error: 'Paused.', details: { billing: 'bill_overdue' } } }).why, bulk.STOP_WHY.bill_overdue);
  assert.equal(bulk.outcome({ status: 409, body: { error: 'Paused.', details: { billing: 'constructor' } } }).why, bulk.STOP_WHY.billing);
  // (the owner's D636: the 60 s spacing's 429 is gone - a 429 is nginx's upload zone, whatever its body)
  assert.deepEqual(bulk.outcome({ status: 429, body: { error: 'rate_limited', retry_after: 42 } }), { kind: 'stop', reason: 'limit', why: bulk.STOP_WHY.limit });
  assert.deepEqual(bulk.outcome({ status: 429, body: null }), { kind: 'stop', reason: 'limit', why: bulk.STOP_WHY.limit },
    'nginx\'s own 429 (no JSON): the server is taking many uploads');
  assert.deepEqual(bulk.outcome({ status: 200, body: { id: ID(2), already_uploaded: true } }), { kind: 'uploaded', id: ID(2), already: true });
  assert.equal(bulk.outcome({ status: 200, body: { id: ID(2) } }).kind, 'stop', 'a 200 that says nothing of the batch is not an upload');
  assert.deepEqual(bulk.outcome({ status: 409, body: { error: 'A batch takes at most 200 files. Upload the rest as another batch.', details: { bulk: 'batch_full' } } }),
    { kind: 'stop', reason: 'batch_full', why: bulk.STOP_WHY.batch_full });
  assert.deepEqual(bulk.outcome({ status: 0, body: null }), { kind: 'stop', reason: 'offline', why: bulk.STOP_WHY.offline });
  assert.deepEqual(bulk.outcome({ status: -1, body: null }), { kind: 'stop', reason: 'late', why: bulk.STOP_WHY.late });
  assert.equal(bulk.outcome({ status: 401, body: {} }).reason, 'session');
  assert.equal(bulk.outcome({ status: 409, body: { error_code: 'client_outdated' } }).reason, 'outdated');
  assert.deepEqual(bulk.outcome({ status: 403, body: { error: 'Your role in this workspace cannot change documents or decisions.' } }),
    { kind: 'stop', reason: 'role', why: bulk.STOP_WHY.role });
  // a file refused on its own: the server's own sentence; one the practice already holds: a few words, its document named
  assert.deepEqual(bulk.outcome({ status: 400, body: { error: 'The file is larger than 15 MB.' } }), { kind: 'refused', why: 'The file is larger than 15 MB.' });
  assert.deepEqual(bulk.outcome({ status: 409, body: { error: 'This upload was already received.', details: {} } }),
    { kind: 'refused', why: 'This upload was already received.' });
  assert.deepEqual(bulk.outcome({ status: 409, body: { error: 'This file is already among this practice\'s documents.', details: { bulk: 'uploaded_earlier', document: ID(9) } } }),
    { kind: 'refused', earlier: ID(9), why: bulk.EARLIER_WHY });
  assert.deepEqual(bulk.outcome({ status: 503, body: { error: 'This action is not available right now.' } }), { kind: 'stop', reason: 'server', why: bulk.STOP_WHY.server });
  // refutation 2: another person's batch (P-PERSON) and a closed practice (L1) stop the batch, as a full batch does
  assert.deepEqual(bulk.outcome({ status: 409, body: { error: 'Started by another person.', details: { bulk: 'batch_person' } } }),
    { kind: 'stop', reason: 'batch_person', why: bulk.STOP_WHY.batch_person });
  assert.deepEqual(bulk.outcome({ status: 400, body: { error: 'This practice is closed.', details: { bulk: 'closed' } } }),
    { kind: 'stop', reason: 'closed', why: bulk.STOP_WHY.closed });
  assert.equal(bulk.outcome({ status: 400, body: { error: 'This practice is closed.', details: {} } }).kind, 'refused');
});

test('a batch\'s row is read defensively; its state says where a date came from in a few words - the note\'s own words are on its document\'s page', () => {
  assert.equal(bulk.readRow({ id: 'x', state: 'needs_date' }), null);
  const words = changes => bulk.entryWords({ id: ID(1), status: 'uploaded' }, new Map([[ID(1), bulk.readRow(row(1, changes))]]));
  // settled with no person when two readings agreed, or a third chose one of their dates (D566)
  assert.equal(words({ state: 'processing', state_label: 'Processing', service_date: '2026-09-14', date: { source: 'agreed', quote: 'DOS: 09/14/2026', reads: ['a', 'b'] } }),
    'Processing: Sep 14, 2026, two readings agreed');
  assert.equal(words({ state: 'ready', state_label: 'Ready for approval', service_date: '2026-10-14', date: { source: 'referee', quote: 'Encounter Date: 10/14/2026' } }),
    'Ready for approval: Oct 14, 2026, a third reading chose it');
  assert.equal(words({ state: 'ready', state_label: 'Ready for approval', service_date: '2026-09-16', date: { source: 'person' } }),
    'Ready for approval: Sep 16, 2026, entered by a person');
  assert.equal(words({ state: 'ready', state_label: 'Ready for approval', service_date: '2026-09-16', service_date_corrected: '2026-09-18', date: { source: 'agreed' } }),
    'Ready for approval: Sep 18, 2026, corrected on the document');
  for (const gone of ['label', 'read']) {  // the sources of the rule D555 replaced: never shown as one
    assert.equal(bulk.readRow(row(5, { service_date: '2026-09-15', date: { source: gone, quote: 'DOS 09/15/2026' } })).source, null, gone);
  }
  // a date that waits for a person is given on the document's own page (D630); one being read says so
  assert.equal(words({}), 'Date of service needed: open it to give its date');
  assert.equal(words({ state: 'reading_date', state_label: 'Reading the date of service' }), 'Reading the date of service');
  const quoted = words({ state: 'processing', state_label: 'Processing', service_date: '2026-09-15', date: { source: 'agreed', quote: '<i>DOS 09/15/2026</i>' } });
  assert.ok(!quoted.includes('DOS'), 'never the note\'s words in a batch\'s row');
  const drawn = bulk.entryMarkup({ name: '<b>x.pdf</b>', size: 1, status: 'refused', why: '<i>x</i>' }, 0, bulk.freshUi(), new Map());
  assert.ok(drawn.includes('&lt;b&gt;x.pdf&lt;/b&gt;') && drawn.includes('Not uploaded: &lt;i&gt;x&lt;/i&gt;') && !drawn.includes('<i>'), drawn);
});

test('why a document waits is said in plain words, never its reason\'s word - and never calls a date it offers another event\'s', () => {
  // REFUTE-4's DATE4-2: a reading whose outcome is unknown is said so; REFUTE-8's R8-READS-4: a closed practice's held file
  for (const reason of ['unsure', 'no_date', 'old', 'stopped', 'billing', 'not_started', 'hold', 'closed', 'unknown']) {
    assert.equal(bulk.reasonText(reason), bulk.REASONS[reason], reason);
  }
  for (const reason of ['busy', 'not_run', 'sent_before', 'storage', 'unconfirmed', 'other_event']) {
    assert.equal(bulk.reasonText(reason), bulk.NOT_READ_TEXT, reason);
  }
  // OC7: no sentence says anything of a date it offers but what the readings said
  assert.deepEqual(Object.values(bulk.REASONS).filter(words => /another event|not confirmed|not offered/.test(words)), []);
});



// --- the view, through a fake registry -------------------------------------------------------------------------------

test('the view registers once, as Upload many, and a member who cannot upload reads it without its controls', async () => {
  const { reg, place } = view(() => listOf([row(1)]), { canReview: false });
  assert.deepEqual([...reg.views.keys()], ['bulk']);
  assert.equal(reg.views.get('bulk').title, 'Upload many');
  await reg.views.get('bulk').render(place);
  const tree = dom(place.innerHTML);
  assert.ok(place.innerHTML.includes(bulk.READ_ONLY));
  assert.equal(tree.all('input').length, 0);
  // repair 8 (D630): no list of dates; how many need a date, and Show the new list
  assert.deepEqual(tree.all('button').map(button => button.attr('data-bulk') || button.attr('id')), ['bulkNeed', 'show']);
  assert.ok(!place.innerHTML.includes('Synthetic note 1'), 'no document of the practice is listed');
});

test('a batch uploads one file at a time; a file refused on its own does not stop it; billing\'s refusal stops it, and each file\'s row says why it was not uploaded', async () => {
  let n = 0;
  const answers = path => {
    if (path === bulk.UPLOAD_URL) {
      n += 1;
      if (n === 2) return { status: 400, body: { error: 'The file is larger than 15 MB.' } };
      if (n === 4) return { status: 409, body: { error: 'Uploads are paused: what is available is below the price of one document.', details: { billing: 'funds' } } };
      return { status: 201, body: { id: ID(n) } };
    }
    return path.startsWith(`${bulk.LIST_URL}?batch=`) ? listOf([processing(1), processing(3)]) : listOf([]);
  };
  const { reg, place, page } = view(answers);
  await page.renderView(place);
  page.chooseFiles(['1.pdf', '2.pdf', '3.pdf', '4.pdf', '5.pdf'].map(name => file(name)));
  page.state.ui.attested = true;
  page.state.ui.insurance = 'medicare';
  await page.upload();
  const uploads = reg.calls.filter(call => call.path === bulk.UPLOAD_URL);
  assert.equal(uploads.length, 4, 'the fifth file is never tried');
  assert.ok(uploads.every(call => call.method === 'POST' && call.form instanceof FakeForm));
  const batch = uploads[0].form.get('batch');
  assert.ok(uploads.every(call => call.form.get('batch') === batch), 'one batch');
  assert.equal(new Set(uploads.map(call => call.form.get('client_key'))).size, 4, 'each file its own attempt key');
  assert.ok(uploads.every(call => call.form.get('insurance') === 'medicare'), 'the same insurance for all');
  assert.deepEqual(page.state.ui.entries.map(entry => entry.status), ['uploaded', 'refused', 'uploaded', 'not_uploaded', 'not_uploaded']);
  // repair 8 (D629 (10), (11)): the status place says how many, in words that fit it; each file's row says why
  assert.equal(page.state.ui.status, '2 of 5 files uploaded.');
  const rows = dom(place.innerHTML).all('li[data-entry]').map(li => li.one('.bulk-state').text);
  const settled = 'Processing: Sep 14, 2026, two readings agreed';
  assert.deepEqual(rows, [settled, 'Not uploaded: The file is larger than 15 MB.', settled, `Not uploaded: ${bulk.STOP_WHY.funds}`, `Not uploaded: ${bulk.STOP_WHY.funds}`]);
  assert.equal(dom(place.innerHTML).one('button[data-bulk="retry"]').attr('disabled'), null, 'the files not uploaded can be tried again');
  // read in the practice it was started in (REFUTE-3's R3-ACCESS-3)
  assert.ok(reg.calls.some(call => call.path === `${bulk.LIST_URL}?batch=${batch}&workspace=${WORKSPACE}`), 'the batch\'s documents are read');
});

test('nginx\'s limit stops the batch, and trying again sends the same files with the same keys (the 60 s spacing\'s wait gone: D636)', async () => {
  let limited = true;
  let n = 0;
  const answers = path => {
    if (path !== bulk.UPLOAD_URL) return listOf([]);
    n += 1;
    if (n === 2 && limited) return { status: 429, body: { error: 'rate_limited', retry_after: 60 } };
    return { status: 201, body: { id: ID(n) } };
  };
  const { reg, place, page } = view(answers);
  await page.renderView(place);
  page.chooseFiles([file('1.pdf'), file('2.pdf'), file('3.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  assert.deepEqual(page.state.ui.entries.map(entry => entry.status), ['uploaded', 'not_uploaded', 'not_uploaded']);
  assert.ok(place.innerHTML.includes(`Not uploaded: ${bulk.STOP_WHY.limit}`));
  const first = reg.calls.filter(call => call.path === bulk.UPLOAD_URL).map(call => call.form.get('client_key'));
  limited = false;
  await page.retry();
  const keys = reg.calls.filter(call => call.path === bulk.UPLOAD_URL).map(call => call.form.get('client_key'));
  assert.deepEqual(keys.slice(2), [first[1], keys[3]]);
  assert.equal(keys[2], first[1], 'the file refused by the limit is sent again under its own key');
  assert.deepEqual(page.state.ui.entries.map(entry => entry.status), ['uploaded', 'uploaded', 'uploaded']);
});

test('nothing is sent without the attestation or without files', async () => {
  const { reg, place, page } = view(() => listOf([]));
  await page.renderView(place);
  await page.upload();
  assert.ok(place.innerHTML.includes(bulk.NONE_CHOSEN));
  page.chooseFiles([file('1.pdf')]);
  await page.upload();
  assert.ok(place.innerHTML.includes(bulk.NOT_ATTESTED));
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 0);
});

test('a stop asked for during the batch stops it after the file being sent', async () => {
  let page;
  const answers = path => {
    if (path !== bulk.UPLOAD_URL) return listOf([]);
    page.state.ui.stopAsked = true;
    return { status: 201, body: { id: ID(1) } };
  };
  const made = view(answers);
  page = made.page;
  await page.renderView(made.place);
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  assert.deepEqual(page.state.ui.entries.map(entry => [entry.status, entry.why]), [['uploaded', ''], ['not_uploaded', bulk.STOP_WHY.stopped]]);
});



test('a list of another practice than the one the page shows is never drawn', async () => {
  const { place, page } = view(() => ({ status: 200, body: { documents: [row(1)], workspace: 'fa000000-0000-4000-8000-0000000000ff' } }));
  await page.renderView(place);
  assert.ok(!place.innerHTML.includes('Synthetic note 1'));
  assert.ok(place.innerHTML.includes('another practice'));
});

test('billing\'s word before a batch: paused, or fewer documents left than files chosen, from the server\'s own figures', () => {
  assert.equal(bulk.billingText(null, 100), '', 'billing off: nothing');
  assert.equal(bulk.billingText({ method: 'prepaid', documents_left: 37, paused: null }, 100),
    'What is available covers 37 more documents: the upload stops after the first 37, and says which files were not uploaded.');
  assert.equal(bulk.billingText({ method: 'prepaid', documents_left: 1, paused: null }, 3),
    'What is available covers 1 more document: the upload stops after the first, and says which files were not uploaded.');
  assert.equal(bulk.billingText({ method: 'prepaid', documents_left: 100, paused: null }, 100), '');
  assert.equal(bulk.billingText({ method: 'monthly', documents_left: null, paused: null }, 100), '');
  assert.equal(bulk.billingText({ method: 'prepaid', documents_left: 0, paused: 'funds' }, 5), 'Uploads are paused for this practice, so no file can be uploaded now.');
  const html = bulk.settingsMarkup(Object.assign(bulk.freshUi(), { entries: [{ status: 'waiting' }, { status: 'waiting' }],
    billing: { method: 'prepaid', documents_left: 1, paused: null } }));
  assert.ok(html.includes('id="bulkBilling"'));
});

// --- refutation 1 (REFUTE-1.md) and the lead's ruling D555: the one-click confirm, the practice, the pace -------------



test('a batch is bound to the practice it was started in: every file names it, whatever the session says later', async () => {
  let n = 0;
  let practice = WORKSPACE;
  const reg = registry(path => (path === bulk.UPLOAD_URL ? { status: 201, body: { id: ID((n += 1)) } } : listOf([])));
  reg.session = () => ({ can_review: true, workspace: { id: practice } });
  const place = slot();
  const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm, setTimer: () => 1, clearTimer: () => {} });
  page.start(null);
  await page.renderView(place);
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  page.state.ui.attested = true;
  const original = reg.api;
  reg.api = async (path, init) => { if (path === bulk.UPLOAD_URL) practice = 'fa000000-0000-4000-8000-0000000000bb'; return original(path, init); };
  await page.upload();
  const uploads = reg.calls.filter(call => call.path === bulk.UPLOAD_URL);
  assert.deepEqual(uploads.map(call => call.form.get('workspace')), [WORKSPACE, WORKSPACE]);
});

test('the files go at most one a second: nginx\'s upload zone takes 60 a minute per client', async () => {
  let clock = 1_000_000;
  const waits = [];
  const reg = registry(path => {
    if (path === bulk.UPLOAD_URL) { clock += 120; return { status: 201, body: { id: ID(Math.floor(clock)) } }; }
    return listOf([]);
  });
  const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm, setTimer: () => 1,
    clearTimer: () => {}, clock: () => clock, wait: async ms => { waits.push(ms); clock += ms; } });
  page.start(null);
  await page.renderView(slot());
  page.chooseFiles([file('1.pdf'), file('2.pdf'), file('3.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  assert.deepEqual(waits, [880, 880], 'each next file waits out the second since the last one started');
  assert.equal(bulk.PACE_MS, 1000);
});

test('a kept batch is this person\'s and this practice\'s alone, a day at most, and never holds a file\'s name', () => {
  const ui = Object.assign(bulk.freshUi(), { batch: ID(90), batchPractice: WORKSPACE });
  const h = bulk.fingerprint({ name: 'Synthetic Smith 2026.pdf', size: 2048, lastModified: 1700000000000 });
  ui.record.set(h, { key: ID(91), status: 'pending', id: '', insurance: 'medicare' });
  const raw = bulk.batchRecord(ui, 'u1', 5_000);
  assert.ok(!raw.includes('Smith') && !raw.includes('.pdf'), raw);
  assert.deepEqual(JSON.parse(raw), { v: 1, user: 'u1', practice: WORKSPACE, batch: ID(90), at: 5_000,
    files: [{ h, key: ID(91), status: 'pending', id: '', insurance: 'medicare' }] });
  assert.equal(bulk.readRecord(raw, 'u1', WORKSPACE, 6_000).files.get(h).key, ID(91));
  for (const [name, user, practice, now] of [['another person', 'u2', WORKSPACE, 6_000],
    ['older than a day', 'u1', WORKSPACE, 5_000 + bulk.STORE_MS + 1], ['from the future', 'u1', WORKSPACE, 4_000]]) {
    assert.equal(bulk.readRecord(raw, user, practice, now), null, name);
  }
  // another practice's (REFUTE-3's PAGE-9): read as that practice's, to be kept - never offered in this one
  assert.deepEqual([bulk.readRecord(raw, 'u1', ID(99), 6_000).other, bulk.readRecord(raw, 'u1', WORKSPACE, 6_000).other], [true, undefined]);
  for (const bad of ['', '{', 'null', JSON.stringify({ ...JSON.parse(raw), files: [{ h: 'x', key: ID(91), status: 'pending' }] }),
    JSON.stringify({ ...JSON.parse(raw), files: [{ h, key: ID(91), status: 'uploaded', id: '' }] })]) {
    assert.equal(bulk.readRecord(bad, 'u1', WORKSPACE, 6_000), null, bad);
  }
  assert.notEqual(bulk.fingerprint({ name: 'a.pdf', size: 1, lastModified: 1 }), bulk.fingerprint({ name: 'a.pdf', size: 1, lastModified: 2 }));
});

// The real page registry (app.js), as refutation 1 drove it: a recording fetch and location, a session with its person
const app = require('../../studio/static/studio/app.js');

function realResponse({ status = 200, body = {} } = {}) {
  return { status, ok: status >= 200 && status < 300, redirected: false, url: 'http://studio.test/',
    headers: { get: name => (name.toLowerCase() === 'content-type' ? 'application/json' : null) }, json: async () => body };
}

async function withRealRegistry(answer, fn) {
  const saved = { document: global.document, fetch: global.fetch, location: global.location, window: global.window };
  const calls = [];
  const fake = () => ({ textContent: '', hidden: false, classList: { add() {}, remove() {}, toggle() {}, contains: () => false },
    setAttribute() {}, removeAttribute() {}, addEventListener() {}, focus() {}, showModal() {}, close() {}, submit() {} });
  global.document = { cookie: 'cptstudio_csrf=token123', querySelector: () => fake(), querySelectorAll: () => [],
    activeElement: null, hidden: false, body: { appendChild() {} } };
  global.fetch = async (url, init = {}) => {
    calls.push({ url, method: init.method || 'GET', headers: init.headers || {}, body: init.body });
    return realResponse(answer(init.method || 'GET', url, calls, init));
  };
  global.location = { hash: '#bulk', assign(url) { calls.push({ assign: url }); } };
  global.window = { scrollY: 0, scrollTo() {}, matchMedia: () => ({ matches: false }) };
  const before = { session: app.state.session, leaving: app.state.leaving };
  const idleBefore = { ...app.idle };
  app.state.session = { can_review: true, workspace: { id: WORKSPACE }, user: { id: 'fa000000-0000-4000-8000-0000000000a1' } };
  try {
    await fn(calls);
  } finally {
    await new Promise(resolve => setImmediate(resolve));
    clearTimeout(app.idle.timer);
    Object.assign(app.idle, idleBefore);
    Object.assign(app.state, before);
    Object.assign(global, saved);
  }
}

// this tab's session storage, as the browser wiring gives it (a page that leaves and one that comes back share it):
// one key a person, STORE_KEY.<the person's id>
function tabStore() {
  const kept = new Map();
  return { kept, get: key => (kept.has(key) ? kept.get(key) : null), set: (key, value) => kept.set(key, value),
    remove: key => kept.delete(key) };
}
const PERSON_A1 = 'fa000000-0000-4000-8000-0000000000a1';
const keyOf = user => `${bulk.STORE_KEY}.${user}`;

const realFiles = () => [1, 2, 3].map(n => Object.assign(new File([new Uint8Array(2048 + n)], `note-${n}.pdf`, { lastModified: 1_700_000_000_000 + n })));

test('X3: a session that ends mid-batch keeps the batch before the page leaves, and after the sign-in the same files go on in the same batch with the same keys, the uploaded ones never sent again', async () => {
  const store = tabStore();
  let refused = true;
  await withRealRegistry((method, url, calls, init) => {
    if (method === 'POST' && url === '/api/encounters') {
      const posts = calls.filter(call => call.method === 'POST').length;
      if (posts === 1) return { status: 201, body: { id: ID(1) } };
      if (refused) return { status: 401, body: { error: 'signed_out', reason: 'idle' } };
      return { status: 201, body: { id: ID(posts) } };
    }
    return { status: 200, body: { documents: [], needs_date: 0, limit: 200, batch: null, workspace: WORKSPACE } };
  }, async calls => {
    const first = bulk.createBulk({ registry: app.registry(), location: global.location, random: RANDOM, setTimer: () => 1, clearTimer: () => {}, store });
    await first.renderView({ innerHTML: '', isConnected: true, contains: () => true });
    first.chooseFiles(realFiles());
    first.state.ui.attested = true;
    await first.upload();
    const left = calls.filter(call => call.assign).map(call => call.assign);
    assert.equal(left.length, 1, 'the registry sent the page to sign in, as it does for any session that ended');
    const sent = calls.filter(call => call.method === 'POST').map(call => call.body);
    const keys = sent.map(form => form.get('client_key'));
    const batch = sent[0].get('batch');
    // what the page that left kept: the batch, its practice, its person, each file's key and state - no file's name
    const raw = store.get(keyOf(PERSON_A1));
    assert.ok(raw && !raw.includes('note-'), raw);
    assert.deepEqual([...store.kept.keys()], [keyOf(PERSON_A1)], 'one key, this person\'s');
    const kept = JSON.parse(raw);
    assert.deepEqual([kept.batch, kept.practice, kept.files.map(item => item.status)], [batch, WORKSPACE, ['uploaded', 'pending', 'pending']]);
    // after the sign-in: a new page, the same tab - offered to go on, and the same files go on in the same batch
    refused = false;
    const place = { innerHTML: '', isConnected: true, contains: () => true };
    const second = bulk.createBulk({ registry: app.registry(), location: global.location, random: RANDOM, setTimer: () => 1, clearTimer: () => {}, store });
    await second.renderView(place);
    assert.ok(place.innerHTML.includes('An upload of 3 files stopped before every file was sent: 1 was uploaded.'), place.innerHTML);
    second.chooseFiles(realFiles());
    assert.deepEqual(second.state.ui.entries.map(entry => entry.status), ['uploaded', 'waiting', 'waiting']);
    second.state.ui.attested = true;
    await second.upload();
    const resent = calls.filter(call => call.method === 'POST').map(call => call.body).slice(sent.length);
    assert.deepEqual(resent.map(form => [form.get('batch'), form.get('client_key'), form.get('workspace')]),
      [[batch, keys[1], WORKSPACE], [batch, (() => { const k = JSON.parse(raw).files[2].key; return k; })(), WORKSPACE]],
      'file 1 never sent again; files 2 and 3 under the batch and the keys they had');
    assert.deepEqual(second.state.ui.entries.map(entry => entry.status), ['uploaded', 'uploaded', 'uploaded']);
    assert.equal(store.get(keyOf(PERSON_A1)), null, 'nothing left to send: nothing kept');
  });
});

test('X3: a kept batch is offered only to its own person in its own practice, and Start a new batch forgets it', async () => {
  const store = tabStore();
  const ui = Object.assign(bulk.freshUi(), { batch: ID(80), batchPractice: WORKSPACE });
  ui.record.set(bulk.fingerprint(realFiles()[0]), { key: ID(81), status: 'pending', id: '', insurance: 'unknown' });
  const other = 'fa000000-0000-4000-8000-0000000000a2';
  store.set(keyOf(other), bulk.batchRecord(ui, other, Date.now()));  // another person's, under their own key
  await withRealRegistry(() => ({ status: 200, body: { documents: [], workspace: WORKSPACE } }), async () => {
    const place = { innerHTML: '', isConnected: true, contains: () => true };
    const page = bulk.createBulk({ registry: app.registry(), location: global.location, random: RANDOM, setTimer: () => 1, clearTimer: () => {}, store });
    await page.renderView(place);
    assert.ok(!place.innerHTML.includes('stopped before every file'));
    assert.ok(store.get(keyOf(other)), 'another person\'s batch: never read here, never dropped (L2)');
    store.set(keyOf(PERSON_A1), bulk.batchRecord(ui, PERSON_A1, Date.now()));  // this person's
    const again = bulk.createBulk({ registry: app.registry(), location: global.location, random: RANDOM, setTimer: () => 1, clearTimer: () => {}, store });
    await again.renderView(place);
    assert.ok(place.innerHTML.includes('data-bulk="forget"'));
    again.onClick({ target: { closest: () => ({ getAttribute: () => 'forget' }) } });
    assert.equal(store.get(keyOf(PERSON_A1)), null);
    assert.ok(store.get(keyOf(other)), 'forgetting this person\'s batch leaves another person\'s');
    assert.equal(again.state.ui.restored, null);
  });
});

test('X4: the view\'s own refreshes, every 5 s while its rows move, are marked as polls - never the person\'s activity (B5)', async () => {
  let timer = null;
  await withRealRegistry((method, url) => {
    if (method === 'POST') return { status: 201, body: { id: ID(1) } };
    if (url.startsWith('/api/bulk?batch=')) {
      return { status: 200, body: { documents: [row(1, { state: 'reading_date', state_label: 'Reading the date of service' })], workspace: WORKSPACE } };
    }
    return { status: 200, body: { documents: [], needs_date: 0, limit: 200, batch: null, workspace: WORKSPACE } };
  }, async calls => {
    const page = bulk.createBulk({ registry: app.registry(), location: global.location, random: RANDOM,
      setTimer: fn => { timer = fn; return 1; }, clearTimer: () => {} });
    await page.renderView({ innerHTML: '', isConnected: true, contains: () => true });
    page.chooseFiles(realFiles().slice(0, 1));
    page.state.ui.attested = true;
    await page.upload();
    const before = calls.length;
    assert.ok(typeof timer === 'function', 'a row still moves: the next read is scheduled');
    await timer();
    const reads = calls.slice(before).filter(call => call.url.startsWith('/api/bulk'));
    assert.ok(reads.length >= 2, JSON.stringify(reads));
    for (const read of reads) assert.equal(read.headers['X-CPT-Poll'], '1', `${read.method} ${read.url}: counted as the person's activity`);
    // the reads the person's own acts made (opening the view, the upload) are theirs
    assert.ok(calls.slice(0, before).filter(call => call.url.startsWith('/api/bulk')).every(call => call.headers['X-CPT-Poll'] === undefined));
  });
});

// --- refutation 2 (the multi-lens workflow on c0f58795; the lead's D565) and the owner's D566 ----------------------------

const settle = () => new Promise(resolve => setImmediate(resolve));

test('P-INS: a batch kept through a sign-in sends the insurance its rows show, the same for all or each file\'s own', async () => {
  for (const [name, choose, expected] of [
    ['the same for all', page => page.onChange({ target: { name: 'bulkInsurance', value: 'medicare', hasAttribute: () => false } }), ['medicare', 'medicare']],
    ['each file', page => {
      page.onChange({ target: { name: 'bulkMode', value: 'each', hasAttribute: () => false } });
      page.onChange({ target: { name: 'insurance-0', value: 'medicare', hasAttribute: () => false } });
      page.onChange({ target: { name: 'insurance-1', value: 'medicaid', hasAttribute: () => false } });
      page.onChange({ target: { name: 'insurance-2', value: 'commercial', hasAttribute: () => false } });
    }, ['medicaid', 'commercial']]]) {
    const store = tabStore();
    let refused = true;
    const sent = [];
    await withRealRegistry((method, url, calls, init) => {
      if (method === 'POST' && url === '/api/encounters') {
        sent.push(init.body);
        const posts = calls.filter(call => call.method === 'POST').length;
        if (posts === 1) return { status: 201, body: { id: ID(1) } };
        if (refused) return { status: 401, body: { error: 'signed_out', reason: 'idle' } };
        return { status: 201, body: { id: ID(posts) } };
      }
      return { status: 200, body: { documents: [], needs_date: 0, limit: 200, batch: null, workspace: WORKSPACE } };
    }, async () => {
      const first = bulk.createBulk({ registry: app.registry(), location: global.location, random: RANDOM, setTimer: () => 1, clearTimer: () => {}, store });
      await first.renderView({ innerHTML: '', isConnected: true, contains: () => true });
      first.chooseFiles(realFiles());
      choose(first);
      first.state.ui.attested = true;
      await first.upload();
      refused = false;
      const place = { innerHTML: '', isConnected: true, contains: () => true };
      const second = bulk.createBulk({ registry: app.registry(), location: global.location, random: RANDOM, setTimer: () => 1, clearTimer: () => {}, store });
      await second.renderView(place);
      second.chooseFiles(realFiles());
      const shown = dom(place.innerHTML).all('li[data-entry]').slice(1).map(el => el.one('.bulk-file-insurance').text);
      second.state.ui.attested = true;
      const before = sent.length;
      await second.upload();
      const resent = sent.slice(before).map(form => form.get('insurance'));
      assert.deepEqual(resent, expected, `${name}: the rows showed ${JSON.stringify(shown)}`);
    });
  }
});

test('L1: a practice closed mid-batch stops the batch: every later file would be refused the same way', async () => {
  let uploads = 0;
  const closed = 'This practice is closed, so no new document can be added. Its documents can still be read.';
  const { reg, place, page } = view(path => {
    if (path !== bulk.UPLOAD_URL) return listOf([]);
    uploads += 1;
    return uploads === 1 ? { status: 201, body: { id: ID(1) } } : { status: 400, body: { error: closed, details: { bulk: 'closed' } } };
  });
  await page.renderView(place);
  page.chooseFiles(Array.from({ length: 20 }, (_, i) => file(`note-${i}.pdf`, 15 * 1024 * 1024)));  // a batch's 20 (D636)
  page.state.ui.attested = true;
  await page.upload();
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 2, 'the batch stops at the closed answer');
  assert.equal(page.state.ui.stopReason, 'closed');
  assert.ok(page.state.ui.entries.slice(1).every(entry => entry.why === bulk.STOP_WHY.closed), 'each row says the practice is closed');
  // every button of the batch drawn from the start, this one out of use (D626 (A))
  assert.equal(dom(place.innerHTML).one('button[data-bulk="retry"]').attr('disabled'), '', 'nothing offered that would be refused again');
});

test('P-PERSON (page): a file of another person\'s batch stops the batch, with nothing to try again', async () => {
  let uploads = 0;
  const { reg, place, page } = view(path => {
    if (path !== bulk.UPLOAD_URL) return listOf([]);
    uploads += 1;
    return uploads === 1 ? { status: 201, body: { id: ID(1) } }
      : { status: 409, body: { error: 'This batch was started by another person.', details: { bulk: 'batch_person' } } };
  });
  await page.renderView(place);
  page.chooseFiles([file('1.pdf'), file('2.pdf'), file('3.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 2);
  assert.equal(dom(place.innerHTML).one('button[data-bulk="retry"]').attr('disabled'), '');  // repair 7: drawn, out of use
});

test('L2: a batch kept for one person survives another person signing in on the same tab', async () => {
  const store = tabStore();
  const files = () => [0, 1, 2].map(i => ({ name: `visit-${i}.pdf`, size: 4096 + i, lastModified: 1764720000000 + i }));
  const make = (userId, answers) => {
    const reg = registry(answers);
    reg.session = () => ({ can_review: true, workspace: { id: WORKSPACE }, user: { id: userId } });
    const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm,
      setTimer: () => 1, clearTimer: () => {}, store });
    page.start(null);
    return { page, reg, place: slot() };
  };
  let n = 0;
  const x1 = make('user-x', path => (path.startsWith('/api/bulk') ? listOf([])
    : (n += 1) === 1 ? { status: 201, body: { id: ID(1) } } : { status: 401, body: null }));
  await x1.page.renderView(x1.place);
  x1.page.chooseFiles(files());
  x1.page.state.ui.attested = true;
  await x1.page.upload();
  const kept = JSON.parse(store.get(keyOf('user-x'))).batch;
  // Y signs in on the tab, opens Upload many and uploads a batch of their own
  const y = make('user-y', path => (path.startsWith('/api/bulk') ? listOf([]) : { status: 201, body: { id: ID(50) } }));
  await y.page.renderView(y.place);
  assert.equal(y.page.state.ui.restored, null, 'X\'s batch is never shown to Y');
  y.page.chooseFiles([{ name: 'y.pdf', size: 999, lastModified: 1 }]);
  y.page.state.ui.attested = true;
  await y.page.upload();
  // X signs in again on the tab and chooses the same files: offered the kept batch, and only the rest goes, in it
  const x2 = make('user-x', path => (path.startsWith('/api/bulk') ? listOf([]) : { status: 201, body: { id: ID(60) } }));
  await x2.page.renderView(x2.place);
  assert.ok(x2.page.state.ui.restored, 'X is offered their kept batch');
  x2.page.chooseFiles(files());
  x2.page.state.ui.attested = true;
  await x2.page.upload();
  const sent = x2.reg.calls.filter(call => call.path === bulk.UPLOAD_URL).map(call => call.form.get('batch'));
  assert.deepEqual(sent, [kept, kept], 'visit-0, uploaded before, is never sent again');
});

test('a batch is kept only for the person who started it, never under a second sign-in\'s name', async () => {
  // my own attack on repair 2 (AT-2): A's batch runs; a colleague signs in on the same browser; the next file is
  // refused as another person's batch (P-PERSON) - and the batch is never kept under the colleague's key
  const store = tabStore();
  let who = 'user-a';
  let n = 0;
  const reg = registry(path => {
    if (path !== bulk.UPLOAD_URL) return listOf([]);
    n += 1;
    if (n === 1) { who = 'user-c'; return { status: 201, body: { id: ID(1) } }; }
    return { status: 409, body: { error: 'This batch was started by another person.', details: { bulk: 'batch_person' } } };
  });
  reg.session = () => ({ can_review: true, workspace: { id: WORKSPACE }, user: { id: who } });
  const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm,
    setTimer: () => 1, clearTimer: () => {}, store });
  page.start(null);
  await page.renderView(slot());
  page.chooseFiles([file('1.pdf'), file('2.pdf'), file('3.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  assert.equal(store.get(keyOf('user-c')), null, 'nothing kept under the colleague\'s name');
  const kept = JSON.parse(store.get(keyOf('user-a')));
  assert.deepEqual([kept.user, kept.files.map(item => item.status)], ['user-a', ['uploaded', 'pending', 'pending']],
    'the batch stays its own person\'s, whole');
});

test('W1, restated for the owner\'s D636: the one-batch-at-a-time answer says the other batch is still read and coded, never that it is still being uploaded', () => {
  const said = bulk.outcome({ status: 409, body: { error: 'Your batch started 4 Dec 2026, 1:15 AM PST in Synthetic practice (3 files) is still being read or coded, so a new batch cannot start yet. Upload the next batch once it has finished.',
    details: { bulk: 'batch_running', batch: 'b0000000-0000-4000-8000-000000000001', since: '2026-12-04T09:15:00Z', total: 3 } } });
  assert.deepEqual(said, { kind: 'stop', reason: 'batch_running', why: bulk.STOP_WHY.batch_running });
  assert.ok(!/still being uploaded/.test(said.why), said.why);
});

test('D636: a full batch stops the upload - its rest is the next batch\'s, chosen once this one finishes: nothing goes as another batch, Try again out of use', async () => {
  let n = 0;
  const { reg, place, page } = view(path => {
    if (path !== bulk.UPLOAD_URL) return listOf([]);
    n += 1;
    if (n === 3) return { status: 409, body: { error: 'A batch takes at most 2 files. Upload the rest as the next batch, once this one has finished.', details: { bulk: 'batch_full' } } };
    return { status: 201, body: { id: ID(n) } };
  });
  await page.renderView(place);
  page.chooseFiles([file('1.pdf'), file('2.pdf'), file('3.pdf'), file('4.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  assert.ok(page.state.ui.entries.slice(2).every(entry => entry.status === 'not_uploaded' && entry.why === bulk.STOP_WHY.batch_full));
  assert.equal(dom(place.innerHTML).one('button[data-bulk="retry"]').attr('disabled'), '', 'Try again offered where every file is refused the same way');
  const sent = reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length;
  await page.retry();
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, sent, 'the rest was sent (as another batch)');
  assert.equal(new Set(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).map(call => call.form.get('batch'))).size, 1, 'a second batch');
  assert.ok(!('batches' in page.state.ui), 'the several batches\' record is back');
});

// --- refutation 3 (the multi-lens workflow on 5f43c91eb, wf_f321f7d2-988) --------------------------------------------
// The page in a small live DOM (tests/frontend/live_dom.cjs): drawn, queried and changed as a person changes it, so a
// Confirm can be held to what the rows on the page show, and a redraw can be seen to replace an element or not.

const live = require('./live_dom.cjs');

// A view in a live page: ``answers`` (path, init) -> {status, body} or a promise of one; its timers kept to fire by hand
function liveView(answers, { canReview = true, session = null, store = null, height = 720 } = {}) {
  const doc = live.page({ height });
  const timers = [];
  const reg = registry(answers, { canReview });
  if (session) reg.session = session;
  const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm, store,
    setTimer: fn => { timers.push(fn); return timers.length; }, clearTimer: () => {}, screen: doc.screen });
  page.start(null);
  return { doc, timers, reg, page };
}

const reading = n => row(n, { state: 'reading_date', state_label: 'Reading the date of service',
  date: { source: null, quote: null, page: null, reads: [], reason: null, found: [], suggested: null } });
const suggesting = (n, date, quote) => row(n, { date: { source: null, quote: null, page: null, reads: [], reason: 'unsure',
  found: [], suggested: { date, quote, page: 1, read: 'c', why: 'The pages show it.' } } });





const change = (target, value) => Object.assign(target, value === undefined ? {} : { value });
const onSelect = (page, doc, selector, value) => {
  const el = doc.slot.querySelector(selector);
  el.value = value;
  page.onChange({ target: el });
};
const insuranceSent = reg => reg.calls.filter(call => call.path === bulk.UPLOAD_URL).map(call => call.form.get('insurance'));
const rowInsurance = doc => doc.slot.querySelectorAll('li[data-entry]').map(li => {
  const select = li.querySelector('select');
  return select ? select.querySelectorAll('option').find(option => option.hasAttribute('selected'))?.attrs.value
    : li.querySelector('.bulk-file-insurance').text.replace('Insurance: ', '');
});

test('PAGE-2: the insurance sent is the insurance each row shows - the one select out of use while each file has its own', async () => {
  // shape 1: each file its own, then the same-for-all select changed - it is drawn out of use, and changes nothing
  const one = liveView(path => (path === bulk.UPLOAD_URL ? { status: 201, body: { id: ID(1) } } : listOf([])));
  await one.page.renderView(one.doc.slot);
  one.page.chooseFiles([file('a.pdf'), file('b.pdf')]);
  onSelect(one.page, one.doc, 'input[name="bulkMode"][value="each"]', 'each');
  onSelect(one.page, one.doc, 'select[name="insurance-0"]', 'medicare');
  onSelect(one.page, one.doc, 'select[name="insurance-1"]', 'medicaid');
  assert.ok(one.doc.slot.querySelector('select[name="bulkInsurance"]').hasAttribute('disabled'), 'not in use, so drawn out of use');
  onSelect(one.page, one.doc, 'select[name="bulkInsurance"]', 'commercial');
  one.page.state.ui.attested = true;
  await one.page.upload();
  assert.deepEqual(insuranceSent(one.reg), ['medicare', 'medicaid']);
  // shape 2: each file its own, then back to the same for all (Not sure): the rows show it, and it is what is sent
  const two = liveView(path => (path === bulk.UPLOAD_URL ? { status: 201, body: { id: ID(2) } } : listOf([])));
  await two.page.renderView(two.doc.slot);
  two.page.chooseFiles([file('a.pdf'), file('b.pdf')]);
  onSelect(two.page, two.doc, 'input[name="bulkMode"][value="each"]', 'each');
  onSelect(two.page, two.doc, 'select[name="insurance-0"]', 'medicare');
  onSelect(two.page, two.doc, 'select[name="insurance-1"]', 'medicaid');
  onSelect(two.page, two.doc, 'input[name="bulkMode"][value="same"]', 'same');
  const shown = rowInsurance(two.doc);
  two.page.state.ui.attested = true;
  await two.page.upload();
  assert.deepEqual(shown, ['Not sure', 'Not sure'], 'the rows show the one insurance in use');
  assert.deepEqual(insuranceSent(two.reg), ['unknown', 'unknown']);
  // the same for all, its select changed: the rows say so before anything is sent
  const three = liveView(() => listOf([]));
  await three.page.renderView(three.doc.slot);
  three.page.chooseFiles([file('a.pdf')]);
  onSelect(three.page, three.doc, 'select[name="bulkInsurance"]', 'medicare');
  assert.deepEqual(rowInsurance(three.doc), ['Medicare']);
});

test('PAGE-3, restated by D630: a read that fails is said in a line of its own and read again - nothing drawn, the page as it was', async () => {
  let offline = false;
  let n = 0;
  const { doc, timers, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (offline) return { status: 0, body: null };
    return path.startsWith(`${bulk.LIST_URL}?batch=`) ? listOf([processing(1)]) : listOf([]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 1);
  const [writes, words] = [doc.writes.length, doc.slot.querySelector('[data-words="0"]').text];
  offline = true;  // the connection drops
  timers[timers.length - 1]();
  await settle();
  assert.equal(doc.slot.querySelector('#bulkNews').text, bulk.LIST_OFFLINE);
  assert.deepEqual([doc.writes.slice(writes), doc.slot.querySelector('[data-words="0"]').text], [[], words], 'a failed read drew or wrote');
  assert.ok(timers.length, 'read again though nothing moves');
  offline = false;
  timers[timers.length - 1]();
  await settle();
  assert.equal(doc.slot.querySelector('#bulkNews').text, '', 'a good read clears it');
});

test('PAGE-4: Stop after this file is never replaced while the files go, so a press on it is never lost', async () => {
  let pressed = null;
  let n = 0;
  const holder = {};
  const { doc, page, reg } = liveView(path => {
    if (path !== bulk.UPLOAD_URL) return listOf([]);
    n += 1;
    if (n === 1) {  // the button under the pointer at file 1
      holder.stop = doc.slot.querySelector('[data-bulk="stop"]');
      holder.writes = doc.writes.length;
    }
    if (n === 3) {  // the press lands on the node the person pressed down on
      assert.deepEqual(doc.writes.slice(holder.writes).filter(id => id === 'bulkActions' || id === 'bulkTop'), [],
        'the buttons were drawn again while the files went');
      assert.equal(doc.slot.querySelector('[data-bulk="stop"]'), holder.stop, 'the button was replaced mid-batch');
      page.onClick({ target: holder.stop });
      pressed = n;
    }
    return { status: 201, body: { id: ID(n) } };
  });
  await page.renderView(doc.slot);
  page.chooseFiles([1, 2, 3, 4, 5, 6].map(i => file(`${i}.pdf`)));
  page.state.ui.attested = true;
  await page.upload();
  assert.equal(pressed, 3);
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 3, 'nothing posted after the press');
  assert.deepEqual(page.state.ui.entries.map(entry => entry.status).slice(3), ['not_uploaded', 'not_uploaded', 'not_uploaded']);
});





test('PAGE-9: another practice mid-batch leaves the batch on the screen, sending; a batch of another practice is kept', async () => {
  let practice = WORKSPACE;
  let n = 0;
  const store = tabStore();
  const reg = registry(path => {
    if (path === bulk.UPLOAD_URL) { n += 1; if (n === 2) practice = 'fa000000-0000-4000-8000-0000000000bb'; return { status: 201, body: { id: ID(n) } }; }
    return { status: 200, body: { documents: [], needs_date: 0, limit: 20, workspace: practice } };
  });
  reg.session = () => ({ can_review: true, workspace: { id: practice }, user: { id: PERSON_A1 } });
  const doc = live.page();
  const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm, store,
    setTimer: () => 1, clearTimer: () => {}, screen: doc.screen });
  page.start(null);
  await page.renderView(doc.slot);
  page.chooseFiles([file('1.pdf'), file('2.pdf'), file('3.pdf')]);
  page.state.ui.attested = true;
  const sending = page.upload();
  await page.refresh(true);  // a read answered in the other practice while the files go
  await sending;
  assert.equal(n, 3, 'every file was sent, in the practice the batch was started in');
  assert.ok(doc.slot.querySelector('#bulkBatch li[data-entry]') && doc.slot.querySelector('#bulkNews').text === bulk.OTHER_PRACTICE_BUSY);
  // a batch of another practice, kept: never dropped here, and the person told where it waits
  const ui = Object.assign(bulk.freshUi(), { batch: ID(80), batchPractice: WORKSPACE });
  ui.record.set(bulk.fingerprint({ name: 'x.pdf', size: 1, lastModified: 1 }), { key: ID(81), status: 'pending', id: '', insurance: 'unknown' });
  store.set(keyOf(PERSON_A1), bulk.batchRecord(ui, PERSON_A1, Date.now()));
  const elsewhere = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm, store,
    setTimer: () => 1, clearTimer: () => {} });
  const place = slot();
  await elsewhere.renderView(place);  // the session is in practice bb now
  assert.ok(store.get(keyOf(PERSON_A1)), 'the batch of the other practice is kept');
  assert.ok(place.innerHTML.includes(bulk.OTHER_KEPT));
});

test('PAGE-10: files chosen after a kept batch is offered go on in it, whether or not their fingerprints match', async () => {
  const store = tabStore();
  const ui = Object.assign(bulk.freshUi(), { batch: ID(90), batchPractice: WORKSPACE });
  ui.record.set(bulk.fingerprint({ name: 'a.pdf', size: 2048, lastModified: 1 }), { key: ID(91), status: 'uploaded', id: ID(92), insurance: 'unknown' });
  ui.record.set(bulk.fingerprint({ name: 'b.pdf', size: 2049, lastModified: 1 }), { key: ID(93), status: 'pending', id: '', insurance: 'unknown' });
  store.set(keyOf(PERSON_A1), bulk.batchRecord(ui, PERSON_A1, Date.now()));
  const reg = registry(path => (path === bulk.UPLOAD_URL ? { status: 200, body: { id: ID(92), already_uploaded: true } } : listOf([])));
  reg.session = () => ({ can_review: true, workspace: { id: WORKSPACE }, user: { id: PERSON_A1 } });
  const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm, store,
    setTimer: () => 1, clearTimer: () => {} });
  page.start(null);
  const place = slot();
  await page.renderView(place);
  page.chooseFiles([{ name: 'a.pdf', size: 2048, lastModified: 2 }, { name: 'b.pdf', size: 2049, lastModified: 2 }]);  // touched since
  assert.ok(place.innerHTML.includes(bulk.NOT_MATCHED_TEXT), 'the person is told none matched');
  page.state.ui.attested = true;
  await page.upload();
  const batches = reg.calls.filter(call => call.path === bulk.UPLOAD_URL).map(call => call.form.get('batch'));
  assert.deepEqual(batches, [ID(90), ID(90)], 'the files went on in the kept batch, never a new one');
});

test('PAGE-12, restated for the owner\'s D636: a full batch\'s first rows keep their state after it stops, and the reads end once nothing moves', async () => {
  let n = 0;
  const batches = [];
  const done = id => row(Number(id.slice(-12)), { state: 'ready', state_label: 'Ready to review', service_date: '2026-09-14',
    date: { source: 'agreed', quote: 'DOS: 09/14/2026', reads: ['a', 'b'] } });
  const answers = (path, init) => {
    if (path === bulk.UPLOAD_URL) {
      n += 1;
      if (!batches.includes(init.form.get('batch'))) batches.push(init.form.get('batch'));
      return n === 2 ? { status: 409, body: { error: 'A batch takes at most 1 files.', details: { bulk: 'batch_full' } } }
        : { status: 201, body: { id: ID(n) } };
    }
    if (path.startsWith(`${bulk.LIST_URL}?batch=${batches[0]}`)) return listOf([done(ID(1))]);
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([]);  // the rest's document: deleted meanwhile
    return listOf([]);
  };
  const { doc, timers, page } = liveView(answers);
  await page.renderView(doc.slot);
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  await page.retry();  // out of use: the rest is the next batch's (nothing sent)
  assert.equal(batches.length, 1, 'the rest went as another batch');
  const first = doc.slot.querySelector('li[data-entry="0"]');
  assert.ok(first.text.includes('Ready to review'), `the batch's row shows its state: ${first.text}`);
  const before = timers.length;
  await page.refresh(true);
  assert.equal(timers.length, before, 'nothing moves any more: no read is scheduled');
  assert.ok(doc.slot.querySelector('li[data-entry="1"]').text.includes(bulk.STOP_WHY.batch_full));
});

test('PAGE-13: a kept batch taken up again counts only the files it sends', async () => {
  const store = tabStore();
  const ui = Object.assign(bulk.freshUi(), { batch: ID(90), batchPractice: WORKSPACE });
  const files = [0, 1, 2].map(i => ({ name: `n${i}.pdf`, size: 3000 + i, lastModified: 5 }));
  files.forEach((item, i) => ui.record.set(bulk.fingerprint(item), { key: ID(70 + i), status: i < 2 ? 'uploaded' : 'pending', id: i < 2 ? ID(80 + i) : '', insurance: 'unknown' }));
  store.set(keyOf(PERSON_A1), bulk.batchRecord(ui, PERSON_A1, Date.now()));
  const reg = registry(() => listOf([]));
  reg.session = () => ({ can_review: true, workspace: { id: WORKSPACE }, user: { id: PERSON_A1 }, billing: { method: 'prepaid', documents_left: 1, paused: null, can_upload: true } });
  const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm, store, setTimer: () => 1, clearTimer: () => {} });
  page.start(null);
  const place = slot();
  await page.renderView(place);
  page.chooseFiles(files);
  assert.equal(dom(place.innerHTML).one('button[data-bulk="upload"]').text, 'Upload 1 file');
  assert.ok(!place.innerHTML.includes('What is available covers'), 'the one document left covers the one file to send');
});


test('MONEY-1 (page): a file the practice already holds is named, never sent again by itself, and goes again only when chosen', async () => {
  let n = 0;
  const earlier = ID(77);
  const { doc, page, reg } = liveView(path => {
    if (path !== bulk.UPLOAD_URL) return listOf([]);
    n += 1;
    if (n === 1) return { status: 409, body: { error: 'This file is already among this practice\'s documents.', details: { bulk: 'uploaded_earlier', document: earlier } } };
    return { status: 201, body: { id: ID(n) } };
  });
  await page.renderView(doc.slot);
  page.chooseFiles([file('a.pdf'), file('b.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  assert.deepEqual(page.state.ui.entries.map(entry => entry.status), ['refused', 'uploaded'], 'the batch goes on');
  assert.ok(doc.slot.querySelector(`a[href="#doc/${earlier}"]`), 'the document it is, linked');
  const again = doc.slot.querySelector('[data-bulk="again"]');
  assert.equal(again.text, bulk.AGAIN_TEXT);
  const first = reg.calls.filter(call => call.path === bulk.UPLOAD_URL);
  page.onClick({ target: again });
  await settle();
  await settle();
  const sent = reg.calls.filter(call => call.path === bulk.UPLOAD_URL).slice(first.length);
  assert.deepEqual(sent.map(call => [call.form.get('client_key'), call.form.get('again'), call.form.get('batch')]),
    [[first[0].form.get('client_key'), 'yes', first[0].form.get('batch')]]);
});

test('MONEY-3 and MONEY-4: no word of billing says uploads stop where billing refuses nothing', () => {
  assert.equal(bulk.billingText({ method: 'prepaid', documents_left: 0, paused: 'funds', can_upload: true }, 5), '');
  assert.equal(bulk.billingText({ method: 'prepaid', documents_left: 0, paused: 'funds', can_upload: false }, 5),
    'Uploads are paused for this practice, so no file can be uploaded now.');
  assert.ok(!/uploads are paused/i.test(bulk.REASONS.billing), bulk.REASONS.billing);
});


test('Q3-S1 (page): the reads of a batch\'s dates are stopped in one act from the batch', async () => {
  let n = 0;
  const { doc, page, reg } = liveView((path, init) => {
    if (path === bulk.UPLOAD_URL) { n += 1; return { status: 201, body: { id: ID(n) } }; }
    if (path === bulk.DATES_URL) return { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'stopped' })) } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1), reading(2)].map((item, i) => ({ ...item, id: ID(i + 1) })));
    return listOf([]);
  });
  await page.renderView(doc.slot);
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  const stop = doc.slot.querySelector('[data-bulk="stopreads"]');
  assert.equal(stop.text, bulk.STOP_READS_TEXT);
  page.onClick({ target: stop });
  await settle();
  // the server's one Stop of the batch (D612's third principle; it was one item a file before repair 5)
  assert.deepEqual(reg.calls.find(call => call.path === bulk.DATES_URL).json.items, [{ batch: page.state.ui.batch, stop: true }]);
});

// --- my own attack on repair 3 -----------------------------------------------------------------------------------------




// --- refutation 4 (wf on 56b3c1a36): the page's findings ---------------------------------------------------------
const pause = () => new Promise(resolve => setTimeout(resolve, 10));
// (each date with its press's record held to its rule, then compared without it: checked - the lead's D813 (4))
const lastSent = reg => reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => checked(call.json.items)).at(-1);
const processing = n => row(n, { state: 'processing', state_label: 'Processing', service_date: '2026-09-14',
  date: { source: 'agreed', quote: 'DOS 09/14/2026', reads: ['a', 'b'] } });
const held = n => row(n, { date: { source: null, reason: 'hold', found: [], suggested: null } });





test('R4-PAGE-6: an act whose own control goes puts the focus on what comes next - never the page\'s body', async () => {
  let rows = [suggesting(1, '2026-09-14', 'Seen 09/14/2026')];
  let n = 0;
  const holder = {};
  const { doc, page } = liveView((path, init) => {
    if (path === bulk.UPLOAD_URL) {
      n += 1;
      if (n === 1) holder.during = doc.active;  // where the focus is while the files go
      return { status: 201, body: { id: ID(100 + n) } };
    }
    if (path === bulk.DATES_URL) return { status: 200, body: { results: [{ id: ID(101), outcome: 'stopped' }] } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf(holder.stopped ? [row(101, { date: { reason: 'stopped' } })] : [reading(101)]);
    return listOf(rows);
  });
  await page.renderView(doc.slot);
  // Show the new list: the list's heading
  rows = [...rows, suggesting(2, '2026-09-15', 'Seen 09/15/2026')];
  await page.refresh(true);
  const show = doc.slot.querySelector('[data-bulk="show"]');
  show.focus();
  page.onClick({ target: show });
  await pause();
  // repair 6: the act puts its own control out of use, the focus led to the status place that says the act (it was the
  // list's heading)
  assert.equal(doc.active?.id, 'bulkStatus', 'after Show the new list');
  // Upload: the status place while the files go - never a button a second Enter would press (REFUTE-5's R5-PAGE-4; it
  // was Stop after this file in repair 4, the batch's heading in repair 5)
  page.chooseFiles([file('a.pdf')]);
  page.state.ui.attested = true;
  const upload = doc.slot.querySelector('[data-bulk="upload"]');
  upload.focus();
  await page.upload();
  assert.equal(holder.during?.id, 'bulkStatus', 'after Upload');
  assert.ok(doc.active?.isConnected, 'the focus is somewhere on the page when the batch ends');
  // Stop this batch: its heading, once the button is gone
  const stop = doc.slot.querySelector('[data-bulk="stopreads"]');
  stop.focus();
  holder.stopped = true;
  page.onClick({ target: stop });
  await pause();
  // repair 6: the batch's Stop is never taken away by a read (D621's eighth principle: the server answers what it reaches)
  assert.ok(doc.slot.querySelector('[data-bulk="stopreads"]'), 'the batch\'s Stop was taken away');
  assert.equal(doc.active?.id, 'bulkStatus', 'after Stop this batch');
  // Choose other files: the file chooser
  const clear = doc.slot.querySelector('[data-bulk="clear"]');
  clear.focus();
  page.onClick({ target: clear });
  assert.equal(doc.active?.id, 'bulkFiles', 'after Choose other files');
});

test('R4-PAGE-6: a 5 s read writes the batch\'s rows in place - the link that has the focus keeps it', async () => {
  let n = 0;
  let settled = false;
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(100 + (n += 1)) } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(101), settled ? processing(102) : reading(102)]);
    return listOf([]);
  });
  await page.renderView(doc.slot);
  page.chooseFiles([file('a.pdf'), file('b.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  const link = doc.slot.querySelector(`#bulkBatch a[href="#doc/${ID(101)}"]`);
  link.focus();
  settled = true;  // another row moves: its words are written in place - the list is never drawn again by a read
  await page.refresh(true);
  assert.ok(doc.slot.querySelector(`#bulkBatch a[href="#doc/${ID(101)}"]`) === link, 'a read drew the list again');
  assert.ok(doc.slot.querySelector('li[data-entry="1"]').text.includes('Processing'), 'the moved row\'s words were not written');
  assert.equal(doc.active?.getAttribute('href'), `#doc/${ID(101)}`, 'the focus left the row\'s link');
  assert.ok(doc.active.isConnected);
});

test('R4-PAGE-4: a document a read showed moving, gone since, is said gone - and the reads and the batch\'s Stop end', async () => {
  let n = 0;
  let phase = 1;
  const { doc, timers, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf(phase === 1 ? [reading(1), reading(2)] : [processing(2)].map(item => ({ ...item, state: 'ready', state_label: 'Ready to review' })));
    return listOf([]);
  });
  await page.renderView(doc.slot);
  page.chooseFiles([file('a.pdf'), file('b.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  assert.ok(doc.slot.querySelector('[data-bulk="stopreads"]'));
  phase = 2;  // document 1 destroyed (stopped and disposed of), document 2 ready
  timers.length = 0;
  await page.refresh(true);
  assert.deepEqual({ reads: timers.length, gone: doc.slot.querySelector('li[data-entry="0"]').text.includes('No longer among'),
    stop: doc.slot.querySelector('[data-bulk="stopreads"]') !== null }, { reads: 0, gone: true, stop: true });  // repair 6: the Stop stays
});

test('R4-PAGE-5: the insurance radio the person chose keeps the focus when its part is drawn again', async () => {
  const { doc, page } = liveView(() => listOf([]));
  await page.renderView(doc.slot);
  page.chooseFiles([file('a.pdf'), file('b.pdf')]);
  const each = doc.slot.querySelector('input[name="bulkMode"][value="each"]');
  each.focus();
  each.checked = true;
  page.onChange({ target: each });
  assert.equal(doc.active?.getAttribute('value'), 'each');
  assert.ok(doc.active.isConnected && doc.active.checked !== false);
});


test('R4-QUEUE-2 and R4-MONEY-1 (page): the batch\'s Stop reaches every file still read, coded or held, and says what it could not stop', async () => {
  let n = 0;
  const { doc, reg, page } = liveView((path, init) => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path === bulk.DATES_URL) {  // the batch's one Stop, answered file by file (studio.bulk.stop_batch)
      return { status: 200, body: { results: [{ id: ID(1), outcome: 'stopped' }, { id: ID(2), outcome: 'stopped' },
        { id: ID(3), outcome: 'refused', error: 'Its coding review has ended.' }] } };
    }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1), processing(2), held(3), suggesting(4, '2026-09-15', 'Seen 09/15/2026')]);
    return listOf([]);
  });
  await page.renderView(doc.slot);
  page.chooseFiles([1, 2, 3, 4].map(i => file(`${i}.pdf`)));
  page.state.ui.attested = true;
  await page.upload();
  const stop = doc.slot.querySelector('[data-bulk="stopreads"]');
  assert.equal(stop?.text.trim(), bulk.STOP_READS_TEXT);
  page.onClick({ target: stop });
  await pause();
  // one item: the batch (its files read, coded or held are the server's to find, each under its lock - D612's third
  // principle; it was one item a file before repair 5)
  assert.deepEqual(lastSent(reg), [{ batch: page.state.ui.batch, stop: true }], 'the batch\'s one Stop');
  const said = doc.slot.querySelector('#bulkStatus').text;  // repair 6: the status place, not a toast
  assert.ok(said.includes('2 stopped') && said.includes('1 could not be stopped: Its coding review has ended.'), said);
  // every file held for a paused reading: the batch's Stop is still offered - repair 6: whatever its rows show, while the
  // page holds the batch (the server answers what it reaches: D621's eighth principle)
  const ui = Object.assign(bulk.freshUi(), { canReview: true, batch: ID(90), entries: [{ status: 'uploaded', id: ID(3), name: '3.pdf', size: 1, insurance: 'unknown' }],
    rows: [bulk.readRow(held(3))] });
  assert.ok(bulk.actionsMarkup(ui).includes('data-bulk="stopreads"'));
});


// --- my own attack on repair 4 --------------------------------------------------------------------------------------


test('R4A-3: a 5 s read due when the person acts is never asked meanwhile - their own act\'s read alone draws the view', async () => {
  const pending = [];
  let items = [goingRow(1, 2)];
  let fail = true;  // the first poll fails, so the next one is due
  const doc = live.page({ height: 720 });
  const timers = [];
  const reg = registry((path, init) => {
    if (init.poll) return fail ? { status: 503, body: { error: 'Service unavailable.' } } : going([], items);
    if (pending.length === 0) return new Promise(resolve => pending.push(() => resolve(going([], items))));
    return going([], items);
  });
  const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm,
    setTimer: fn => { const timer = { fn, cancelled: false }; timers.push(timer); return timer; },
    clearTimer: timer => { if (timer) timer.cancelled = true; }, screen: doc.screen });
  page.start(null);
  pending.push(null);  // the view's first read answers at once
  await page.renderView(doc.slot);
  pending.length = 0;
  await page.refresh(true);  // a poll fails: the next one is due
  const due = timers.at(-1);
  fail = false;
  items = [goingRow(2, 3)];  // the first batch ended and another went (one batch at a time: D636)
  const li = doc.slot.querySelector(`li[data-going="${BATCH(1)}"]`);
  const show = page.refresh(false, 'view');  // the person's own act ("Show the new list"): its read is slow
  if (!due.cancelled) due.fn();  // the 5 s read due meanwhile
  await pause();
  assert.ok(doc.slot.querySelector(`li[data-going="${BATCH(1)}"]`) === li, 'a poll asked during the act drew the view');
  pending.shift()();  // the act's own read answers
  await show;
  await pause();
  assert.ok(doc.slot.querySelector(`li[data-going="${BATCH(2)}"]`), 'the person\'s act draws the new batch going');
});

// --- refutation 5 (the multi-lens workflow on f04c61a0c) and the lead's D612: four page-wide principles ----------------
// (1) the focus moves only as the direct result of the person's own act, and every focus() passes preventScroll; (2) a
// row the person touched is drawn again only by their own Confirm or Show the new list - no poll, read, Stop or Read
// again; (3) every Stop is the server's one Stop; (4) the batch's controls are rebuilt from the server, never from this
// tab's record alone. The findings first, each failing on f04c61a0c; then a sweep for each principle.
const later = () => {
  let resolve;
  const promise = new Promise(done => { resolve = done; });
  return { promise, resolve };
};
const WAITS = 'Nothing runs for this document: it waits for its date of service. Leave it out to end it.';
const NOTHING = 'Nothing is running to stop.';
const STOPPING_WORDS = 'Stopping. A step that is already running finishes; nothing after it starts.';
const BATCH = n => `b0000000-0000-4000-8000-${String(n).padStart(12, '0')}`;
const going = (rows, items) => ({ status: 200, body: { ...listOf(rows).body, going: items } });
// a going batch as the page reads it (readList: no total nor names sent), to build the page's words of it (repair 7)
const goingItem = (n, reading) => ({ batch: BATCH(n), since: '2026-12-04', reading, coding: 0, held: 0, total: 0, names: [],
  workspace: '', practice: '' });
const heldWith = (n, reason) => row(n, { date: { source: null, quote: null, page: null, reads: [], reason, again: reason !== 'hold',
  checking: false, found: [], suggested: { date: '2026-09-15', quote: 'DOS 09/15/2026', page: 1, read: 'ab', why: '' } } });

async function uploaded(doc, page, count) {
  page.chooseFiles(Array.from({ length: count }, (_, i) => file(`${i + 1}.pdf`)));
  page.state.ui.attested = true;
  doc.active = doc.slot.querySelector('[data-bulk="upload"]');  // the person's own focus: not one of the page's focus()
  await page.upload();
}

test('R5-PAGE-1: a 5 s read never focuses anything - the batch\'s heading is drawn once, and the page is never scrolled to it', async () => {
  let n = 0;
  let moved = 0;
  let listed = [suggesting(9, '2026-09-15', 'Seen 09/15/2026')];
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path === bulk.DATES_URL) { listed = []; return { status: 200, body: { results: [{ id: ID(9), outcome: 'started' }] } }; }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([1, 2, 3].map(i => (i <= moved ? processing(i) : reading(i))));
    return listOf(listed);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 3);
  const heading = doc.slot.querySelector('#bulkBatchTitle');
  assert.equal(doc.active?.id, 'bulkStatus', 'the upload led the focus to the status place');  // repair 6 (the heading in 5)
  const before = doc.focuses.length;
  for (moved = 1; moved <= 3; moved += 1) await page.refresh(true);  // each 5 s read moves a row
  assert.equal(doc.focuses.length, before, 'a 5 s read focused something (the browser scrolls to what it focuses)');
  assert.ok(doc.slot.querySelector('#bulkBatchTitle') === heading && heading.isConnected, 'a 5 s read drew the heading again');
  // the last Confirm empties the list: its button goes, the focus is led on (the person's act), the page not scrolled
  moved = 0;
  const confirm = doc.slot.querySelector('[data-bulk="confirm"]');
  doc.active = confirm;
  page.onClick({ target: confirm });
  await pause();
  const led = doc.focuses.length;
  for (moved = 1; moved <= 3; moved += 1) await page.refresh(true);
  assert.equal(doc.focuses.length, led, 'a 5 s read after the Confirm focused something');
  assert.ok(doc.focuses.every(call => call.options?.preventScroll === true),
    `a focus that scrolls the page: ${doc.focuses.filter(call => call.options?.preventScroll !== true).map(call => call.el.id || call.el.tag)}`);
});



test('R5-PAGE-4: Upload leads the focus to the status place, never to Stop after this file', async () => {
  // repair 6: the status place says the upload while it goes (it was the batch's heading in repair 5)
  let n = 0;
  const during = [];
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) { during.push(doc.active); return { status: 201, body: { id: ID(n += 1) } }; }
    return listOf([]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 4);
  assert.deepEqual(during.map(el => el?.id || el?.getAttribute?.('data-bulk') || null), Array(4).fill('bulkStatus'),
    'a second Enter lands on a button');
  assert.equal(page.state.ui.entries.filter(entry => entry.status === 'uploaded').length, 4);
});

test('R5-PAGE-5 and R5-READS-5: each refusal of the batch\'s Stop is said in its own words in the status place - each file\'s row says where it stands', async () => {
  let n = 0;
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path === bulk.DATES_URL) {
      return { status: 200, body: { results: [{ id: ID(1), outcome: 'stopped' }, { id: ID(2), outcome: 'refused', error: WAITS },
        { id: ID(3), outcome: 'refused', error: NOTHING }] } };
    }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([processing(1), reading(2), processing(3)]);
    return listOf([]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 3);
  page.onClick({ target: doc.slot.querySelector('[data-bulk="stopreads"]') });
  await pause();
  const told = said(doc);
  assert.ok(told.includes('1 stopped') && told.includes(`1 could not be stopped: ${WAITS}`) && told.includes(`1 could not be stopped: ${NOTHING}`), told);
  const row = i => doc.slot.querySelector(`[data-words="${i - 1}"]`).text;
  assert.deepEqual([row(1), row(2), row(3)], ['Processing: Sep 14, 2026, two readings agreed', 'Reading the date of service',
    'Processing: Sep 14, 2026, two readings agreed'], 'each row says where its file stands, as the Stop\'s own read has it');
});

test('R5-READS-1 (page): a coding step already sending is said to be stopping, in the document page\'s own words', async () => {
  let n = 0;
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path === bulk.DATES_URL) return { status: 200, body: { results: [{ id: ID(1), outcome: 'stopping', note: STOPPING_WORDS }] } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([processing(1)]);
    return listOf([]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 1);
  page.onClick({ target: doc.slot.querySelector('[data-bulk="stopreads"]') });
  await pause();
  const told = said(doc);
  assert.ok(told.startsWith('This batch: 1 stopping: a step already running finishes, nothing after it starts.') && !told.includes('could not'), told);
  assert.equal(bulk.RESULT_WORDS.stopping, STOPPING_WORDS, 'the document page\'s own words');
});

test('R5-MONEY-1 (page): the person\'s batches still going are offered their Stop from the server - after a reload, in a new tab, after Choose other files', async () => {
  // a reload, a new tab, a sign-in: a page that holds no batch and keeps none
  const items = [{ batch: BATCH(1), since: '2026-12-03T10:00:00Z', files: 3, reading: 1, coding: 1, held: 1 }];
  const fresh = liveView(() => going([held(3)], items), { store: { get: () => null, set: () => {}, remove: () => {} } });
  await fresh.page.renderView(fresh.doc.slot);
  const stop = fresh.doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(1)}"]`);
  assert.ok(stop, 'no Stop for the batch going');
  assert.ok(fresh.doc.slot.querySelector('#bulkGoing').text.includes('1 being read, 1 being coded, 1 held for a paused reading'));
  fresh.page.onClick({ target: stop });
  await pause();
  assert.deepEqual(lastSent(fresh.reg), [{ batch: BATCH(1), stop: true }]);
  // Choose other files: the batch this tab sent goes on, and is offered its Stop from the server
  let n = 0;
  let mine = '';
  const tab = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1)]);
    return going([], mine ? [{ batch: mine, since: '2026-12-03', files: 1, reading: 1, coding: 0, held: 0 }] : []);
  });
  await tab.page.renderView(tab.doc.slot);
  await uploaded(tab.doc, tab.page, 1);
  mine = tab.page.state.ui.batch;
  await tab.page.refresh(true);
  assert.ok(!tab.doc.slot.querySelector('[data-bulk="stopbatch"]'), 'the batch this page holds is offered twice');
  tab.page.onClick({ target: tab.doc.slot.querySelector('[data-bulk="clear"]') });
  assert.ok(tab.doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${mine}"]`), 'Choose other files took the batch\'s Stop away');
});

test('D612 first principle (sweep): every focus() of the page passes preventScroll, and no poll or read moves the focus', async () => {
  const source = require('node:fs').readFileSync(require.resolve('../../studio/static/studio/bulk.js'), 'utf8');
  const calls = (source.match(/\.focus(?:\?\.)?\([^)]*\)/g) || []).map(call => call.replace('?.', ''));
  assert.ok(calls.length >= 5, 'the sweep found no focus() to check');
  assert.deepEqual(calls.filter(call => call !== '.focus({ preventScroll: true })'), [], 'a focus() that scrolls the page');
  // every place the focus can be when a 5 s read comes: it stays on what had it, or nowhere new
  let n = 0;
  let moved = 0;
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([1, 2].map(i => (i <= moved ? processing(i) : reading(i))));
    return going([], [{ batch: BATCH(7), since: '2026-12-02', files: 2, reading: moved > 1 ? 0 : 1, coding: 1, held: 0 }]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 2);
  const places = ['#bulkBatchTitle', '[data-bulk="stopreads"]', `a[href="#doc/${ID(1)}"]`, '[data-bulk="stopfile"][data-index="1"]',
    '[data-bulk="stopbatch"]', '#bulkGoingTitle', '[data-bulk="clear"]', '#bulkNeed', '[data-bulk="show"]'];
  for (const selector of places) {
    for (const step of [1, 2, 3]) {
      const at = doc.slot.querySelector(selector);
      if (!at) continue;
      doc.active = at;  // the person's own focus
      const key = bulk.controlKey(at);
      const before = doc.focuses.length;
      moved = step;
      await page.refresh(true);
      const during = doc.focuses.slice(before);
      assert.ok(during.every(call => call.options?.preventScroll === true), `${selector}: a poll's focus scrolls`);
      assert.ok(during.every(call => bulk.controlKey(call.el) === key), `${selector}: a poll moved the focus to ${during.map(call => bulk.controlKey(call.el))}`);
      moved = 0;
    }
  }
});


test('D612 third principle (sweep): every Stop the page sends is the server\'s one Stop - of a batch, or of a file\'s document (D630)', async () => {
  const source = require('node:fs').readFileSync(require.resolve('../../studio/static/studio/bulk.js'), 'utf8');
  const stops = source.match(/\{[^{}]*\bstop: true[^{}]*\}/g) || [];
  assert.ok(stops.length >= 2, 'the sweep found no Stop to check');
  assert.deepEqual(stops.filter(item => !/^\{ (batch|id: entry\.id), stop: true \}$/.test(item)), [], 'a Stop of the page that is neither a batch\'s nor a document\'s');
  let n = 0;
  const { doc, reg, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path === bulk.DATES_URL) return { status: 200, body: { results: [] } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1), processing(2), held(3)]);
    return going([], [{ batch: BATCH(5), since: '2026-12-01', files: 1, reading: 0, coding: 0, held: 1 }]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 3);
  page.onClick({ target: doc.slot.querySelector('[data-bulk="stopreads"]') });
  await pause();
  page.onClick({ target: doc.slot.querySelector('[data-bulk="stopbatch"]') });
  await pause();
  page.onClick({ target: doc.slot.querySelector('[data-bulk="stopfile"][data-index="2"]') });  // a file held for a paused reading
  await pause();
  const sent = reg.calls.filter(call => call.path === bulk.DATES_URL).flatMap(call => call.json.items);
  assert.deepEqual(sent, [{ batch: page.state.ui.batch, stop: true }, { batch: BATCH(5), stop: true }, { id: ID(3), stop: true }]);
});

test('D612 fourth principle (sweep): a page that holds no batch rebuilds the going batch\'s Stop from the server, whatever its files do - one batch a person (D636)', async () => {
  const mixes = [{ reading: 2, coding: 0, held: 0 }, { reading: 0, coding: 3, held: 0 }, { reading: 0, coding: 0, held: 4 },
    { reading: 1, coding: 1, held: 1 }];
  for (const [k, mix] of mixes.entries()) {
    const items = [{ batch: BATCH(10 + k), since: '2026-12-01', files: 9, ...mix }];
    const { doc, reg, page } = liveView(() => going([], items), { store: { get: () => null, set: () => {}, remove: () => {} } });
    await page.renderView(doc.slot);
    for (const item of items) {
      const stop = doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${item.batch}"]`);
      assert.ok(stop, `${JSON.stringify(mix)}: no Stop for ${item.batch}`);
      page.onClick({ target: stop });
      await pause();
      assert.deepEqual(lastSent(reg), [{ batch: item.batch, stop: true }]);
    }
    // the batches going are read again while one of them is read or coded, and only then: one only held waits for an
    // operator's release, its Stop offered all along (the check here was always true: page.state.timer is never undefined)
    const alone = liveView(() => going([], [{ batch: BATCH(40 + k), since: '2026-12-01', files: 9, ...mix }]),
      { store: { get: () => null, set: () => {}, remove: () => {} } });
    await alone.page.renderView(alone.doc.slot);
    assert.equal(alone.page.state.timer !== null, mix.reading + mix.coding > 0, `${JSON.stringify(mix)}: read again or not`);
    assert.ok(alone.doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(40 + k)}"]`), `${JSON.stringify(mix)}: no Stop`);
  }
  // repair 6: the server names only the batches the person may stop - in any practice of theirs - so a viewer of this
  // practice is offered the Stop of their batch in another practice where they review (REFUTE-6's R6-MONEY-2; repair 5
  // offered a viewer none)
  const viewer = liveView(() => going([], [{ batch: BATCH(30), since: '2026-12-01', files: 1, reading: 1, coding: 0, held: 0,
    workspace: 'fa000000-0000-4000-8000-0000000000bb', practice: 'Synthetic practice B' }]), { canReview: false });
  await viewer.page.renderView(viewer.doc.slot);
  assert.ok(viewer.doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(30)}"]`), 'no Stop for a batch the server names');
  assert.ok(viewer.doc.slot.querySelector('#bulkGoing').text.includes('in Synthetic practice B'), 'its practice is not named');
});

// --- my own attack on repair 5 (REPAIR-5.md section 5): each shape found, its test failing on the commit before its fix --



const coded = n => row(n, { state: 'ready', state_label: 'Ready to review', service_date: '2026-09-14',
  date: { source: 'agreed', quote: 'DOS: 09/14/2026', reads: ['a', 'b'] } });
const NOTHING_FOR_BATCH = (path, init) => ({ status: 200, body: { results: init.json.items.map(item => ({ batch: item.batch,
  outcome: 'refused', error: NOTHING })) } });

test('R5A-2: a 5 s read never takes away a control, nor the one that holds the focus - and a Stop that reaches nothing is answered by the server, in its words', async () => {
  // repair 6 (D621's eighth principle) restates repair 5's R5A-2: a refresh draws no part that holds a control, so the
  // focused control is never taken away (repair 5 held such a part back while the focus stayed in it)
  const wrong = [];
  const check = (way, ok, words) => { if (!ok) wrong.push(`${way}: ${words}`); };
  const kept = async (way, doc, page, control, change) => {
    doc.active = control;  // the person's own focus
    const before = doc.focuses.length;
    change();
    await page.refresh(true);
    check(way, control.isConnected && doc.active === control, 'a 5 s read took the control away (the focus left on the page\'s body)');
    check(way, doc.focuses.length === before, 'a 5 s read moved the focus');
  };
  {  // the batch's Stop, its files coded through meanwhile - then pressed: the server's one Stop answers, in its words
    const way = 'Stop this batch';
    let n = 0;
    let done = false;
    const { doc, reg, page } = liveView((path, init) => {
      if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
      if (path === bulk.DATES_URL) return NOTHING_FOR_BATCH(path, init);
      if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([1, 2].map(i => (done ? coded(i) : reading(i))));
      return listOf([]);
    });
    await page.renderView(doc.slot);
    await uploaded(doc, page, 2);
    const stop = doc.slot.querySelector('[data-bulk="stopreads"]');
    await kept(way, doc, page, stop, () => { done = true; });
    page.onClick({ target: stop });
    await pause();
    check(way, reg.calls.some(call => call.path === bulk.DATES_URL), 'the Stop pressed was never sent');
    // (repair 7: the batch named before its words - REFUTE-7's R7-PAGE-9)
    check(way, doc.slot.querySelector('#bulkStatus').text === `This batch: ${NOTHING}`, `the Stop pressed was answered by ${JSON.stringify(doc.slot.querySelector('#bulkStatus').text)}`);
    check(way, doc.active?.id === 'bulkStatus' && doc.focuses.at(-1)?.options?.preventScroll === true, 'the focus was not led to the status place');
  }
  {  // a batch going's Stop, that batch ended meanwhile: its Stop stays, its words say so
    const way = 'a batch going';
    let on = true;
    const { doc, page } = liveView((path, init) => (path === bulk.DATES_URL ? NOTHING_FOR_BATCH(path, init)
      : going([], on ? [{ batch: BATCH(7), since: '2026-12-02', files: 1, reading: 1, coding: 0, held: 0 }] : [])),
    { store: { get: () => null, set: () => {}, remove: () => {} } });
    await page.renderView(doc.slot);
    const stop = doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(7)}"]`);
    await kept(way, doc, page, stop, () => { on = false; });
    check(way, doc.slot.querySelector('#bulkGoing').text.includes(bulk.GOING_ENDED), 'the ended batch is not said ended');
  }
  {  // Show the new list, the list back as drawn meanwhile
    const way = 'Show the new list';
    let extra = false;
    const { doc, page } = liveView(() => listOf([suggesting(1, '2026-09-14', 'Seen 09/14/2026'),
      ...(extra ? [suggesting(2, '2026-09-15', 'Seen 09/15/2026')] : [])]));
    await page.renderView(doc.slot);
    extra = true;
    await page.refresh(true);
    const show = doc.slot.querySelector('[data-bulk="show"]');
    await kept(way, doc, page, show, () => { extra = false; });
  }
  {  // a document's link in the batch's table, the document gone meanwhile
    const way = 'a document\'s link';
    let n = 0;
    let gone = false;
    const { doc, page } = liveView(path => {
      if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
      if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf((gone ? [2] : [1, 2]).map(reading));
      return listOf([]);
    });
    await page.renderView(doc.slot);
    await uploaded(doc, page, 2);
    const link = doc.slot.querySelector(`a[href="#doc/${ID(1)}"]`);
    await kept(way, doc, page, link, () => { gone = true; });
    check(way, doc.slot.querySelector('li[data-entry="0"]').text.includes('No longer among'), 'the gone document is not said gone');
  }
  assert.deepEqual(wrong, []);
});

test('R5A-3: the same files chosen again after a reload keep the batch\'s Stop - the server\'s, until the batch\'s own rows offer it', async () => {
  // D612's fourth principle: the kept batch taken back by the same files, the going card left it to the batch's card,
  // which had read no row of it - a batch only held is read again by no poll, so it had no Stop at all
  const store = tabStore();
  const ui = Object.assign(bulk.freshUi(), { batch: BATCH(40), batchPractice: WORKSPACE });
  const files = [file('1.pdf'), file('2.pdf'), file('3.pdf')];
  files.forEach((item, i) => ui.record.set(bulk.fingerprint(item), { key: ID(70 + i), status: i < 2 ? 'uploaded' : 'pending',
    id: i < 2 ? ID(80 + i) : '', insurance: 'unknown' }));
  store.set(keyOf(PERSON_A1), bulk.batchRecord(ui, PERSON_A1, Date.now()));
  const { doc, reg, page } = liveView((path, init) => {
    if (path === bulk.DATES_URL) return { status: 200, body: { results: init.json.items.map(() => ({ id: ID(80), outcome: 'stopped' })) } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([held(80), held(81)]);
    return going([held(80), held(81)], [{ batch: BATCH(40), since: '2026-12-03', files: 2, reading: 0, coding: 0, held: 2 }]);
  }, { store, session: () => ({ can_review: true, workspace: { id: WORKSPACE }, user: { id: PERSON_A1 } }) });
  await page.renderView(doc.slot);
  const stops = () => [...doc.slot.querySelectorAll('[data-bulk="stopbatch"]'), ...doc.slot.querySelectorAll('[data-bulk="stopreads"]')];
  assert.deepEqual(stops().map(el => el.getAttribute('data-batch')), [BATCH(40)], 'after the reload: the batch\'s Stop from the server');
  page.chooseFiles(files);  // the same files again: the kept batch goes on in this page
  assert.equal(page.state.ui.batch, BATCH(40));
  assert.equal(stops().length, 1, 'the batch\'s Stop was taken away when its files were chosen again');
  page.onClick({ target: stops()[0] });
  await pause();
  assert.deepEqual(lastSent(reg), [{ batch: BATCH(40), stop: true }]);
  assert.deepEqual(stops().map(el => el.getAttribute('data-bulk')), ['stopreads'], 'once the batch\'s rows are read, its card offers its one Stop');
});

test('R5A-6: a 5 s read never draws a part again for the person\'s own choice already shown - the Upload button and the select stay under the pointer', async () => {
  // PAGE-4's class, by a refresh: the attestation ticked and a file's insurance chosen change the page in place; the next
  // 5 s read (another batch of the person's still read) drew the settings card and the batch's table again for them,
  // replacing the Upload button being pressed and the select being chosen in
  const { doc, page } = liveView(() => going([], [{ batch: BATCH(8), since: '2026-12-02', files: 1, reading: 1, coding: 0, held: 0 }]),
    { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  const each = doc.slot.querySelector('input[name="bulkMode"][value="each"]');
  each.checked = true;
  page.onChange({ target: each });  // choose for each file: the person's own act draws
  const select = doc.slot.querySelector('select[name="insurance-0"]');
  select.value = 'medicaid';
  page.onChange({ target: select });
  const attest = doc.slot.querySelector('#bulkAttest');
  attest.checked = true;
  page.onChange({ target: attest });
  const upload = doc.slot.querySelector('[data-bulk="upload"]');
  doc.active = upload;  // the person presses Upload as the 5 s read lands
  await page.refresh(true);
  assert.ok(upload.isConnected && doc.slot.querySelector('[data-bulk="upload"]') === upload, 'the Upload button was drawn again under the pointer');
  assert.ok(select.isConnected && doc.slot.querySelector('select[name="insurance-0"]') === select, 'the select chosen in was drawn again');
  assert.deepEqual([page.state.ui.attested, page.state.ui.entries[0].insurance], [true, 'medicaid']);
});

const inUseOf = doc => ['button', 'input', 'select'].flatMap(selector => doc.slot.querySelectorAll(selector)).filter(el => !el.disabled);
const said = doc => doc.slot.querySelector('#bulkStatus')?.text ?? null;
const STOP_OFFLINE = 'The server could not be reached, so nothing was stopped. Check the connection, then press Stop again.';
const ROLE_NOW = 'Your role in this workspace cannot change documents or decisions.';
const UNREADABLE = 'The server did not answer in a way this page can read.';


test('R6-PAGE-2: while one act is sent every act control is out of use - the batch\'s Stop pressed again, Show the new list: none pressed and dropped unsaid (one batch going: D636)', async () => {
  const items = [{ batch: BATCH(61), since: '2026-12-04', files: 20, reading: 20, coding: 0, held: 0 }];
  let gate = null;
  const { doc, reg, page } = liveView(async path => {
    if (path === bulk.DATES_URL) { if (gate) await gate.promise; return { status: 200, body: { results: [{ id: ID(70), outcome: 'stopped' }] } }; }
    return going([], items);
  }, { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  const stop = n => doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(n)}"]`);
  const sends = () => reg.calls.filter(call => call.path === bulk.DATES_URL).length;
  for (let round = 0; round < 2; round += 1) {
    gate = later();
    const before = sends();
    page.onClick({ target: stop(61) });
    assert.ok(stop(61).disabled, 'the Stop is in use while its own act goes - a second press was dropped unsaid');
    assert.ok(doc.slot.querySelector('[data-bulk="show"]').disabled, 'Show the new list is in use while a Stop goes');
    assert.ok(said(doc), 'the page does not say which act is sent');
    page.onClick({ target: stop(61) });  // what a browser would not even deliver: nothing happens
    gate.resolve();
    gate = null;
    await pause();
    assert.equal(sends(), before + 1);
    assert.ok(!stop(61).disabled, 'the Stop is not back in use once the act was answered');
  }
});


test('R6-PAGE-4: a Stop that fails is said as a Stop, in its own words - from the batch\'s card, a file\'s row or the going card', async () => {
  const shapes = { offline: [{ status: 0, body: null }, STOP_OFFLINE], role: [{ status: 403, body: { error: ROLE_NOW } }, `Nothing was stopped: ${ROLE_NOW}`],
    unreadable: [{ status: 502, body: null }, `Nothing was stopped: ${UNREADABLE}`] };
  const wrong = [];
  for (const [shape, [answer, words]] of Object.entries(shapes)) {
    for (const door of ['card', 'file', 'going']) {
      let n = 0;
      const { doc, page } = liveView(path => {
        if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
        if (path === bulk.DATES_URL) return answer;
        if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1)]);
        return going([], door === 'going' ? [{ batch: BATCH(63), since: '2026-12-04', files: 3, reading: 3, coding: 0, held: 0 }] : []);
      }, { store: { get: () => null, set: () => {}, remove: () => {} } });
      await page.renderView(doc.slot);
      if (door !== 'going') await uploaded(doc, page, 1);
      page.onClick({ target: doc.slot.querySelector({ card: '[data-bulk="stopreads"]', file: '[data-bulk="stopfile"]', going: '[data-bulk="stopbatch"]' }[door]) });
      await pause();
      const about = { card: 'This batch: ', file: '1.pdf: ', going: `The batch${bulk.goingName(goingItem(63, 3), WORKSPACE, app.formatTimestamp)}: ` }[door];
      if (said(doc) !== `${about}${words}`) wrong.push(`${shape}, ${door}: ${JSON.stringify(said(doc))}`);
    }
  }
  assert.deepEqual(wrong, []);
});


test('R6-PAGE-6: no refresh draws again a part that holds a control - the going card\'s Stop and the batch card\'s buttons stay under a press', async () => {
  let coded = 0;
  const { doc, page } = liveView(() => going([], [{ batch: BATCH(65), since: '2026-12-04', files: 6, reading: 6 - coded, coding: coded, held: 0 }]),
    { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  const stop = doc.slot.querySelector('[data-bulk="stopbatch"]');
  for (coded = 1; coded <= 3; coded += 1) await page.refresh(true);  // one more file coded at each 5 s read
  assert.ok(doc.slot.querySelector('[data-bulk="stopbatch"]') === stop && stop.isConnected, 'a read drew the going card\'s Stop again under the press');
  assert.ok(doc.slot.querySelector('#bulkGoing').text.includes('3 being read, 3 being coded'), 'the counts were not written');
  // the batch's card: "Try the files not uploaded again" across the read at which its last file read ends
  let n = 0;
  let ended = false;
  const card = liveView(path => {
    if (path === bulk.UPLOAD_URL) { n += 1; return n === 3 ? { status: 503, body: { error: 'This action is not available right now.' } } : { status: 201, body: { id: ID(n) } }; }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([1, 2].map(i => (ended ? coded_(i) : reading(i))));
    return listOf([]);
  });
  function coded_(i) { return row(i, { state: 'ready', state_label: 'Ready to review', service_date: '2026-09-14', date: { source: 'agreed', quote: 'DOS', reads: ['a', 'b'] } }); }
  await card.page.renderView(card.doc.slot);
  await uploaded(card.doc, card.page, 3);
  const retry = card.doc.slot.querySelector('[data-bulk="retry"]');
  ended = true;
  await card.page.refresh(true);
  assert.ok(card.doc.slot.querySelector('[data-bulk="retry"]') === retry && retry.isConnected, 'a read drew the batch\'s buttons again under the press');
});

test('R6-PAGE-7: no act leaves a busy mark or another act\'s refusal behind - each act\'s words replace the last', async () => {
  const { doc, page } = liveView(path => (path === bulk.DATES_URL ? { status: 200, body: { results: [{ id: ID(71), outcome: 'stopped' }] } }
    : going([], [goingRow(64, 1)])), { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  page.state.ui.attested = true;
  await page.upload();  // nothing chosen: the upload's refusal
  assert.equal(said(doc), bulk.NONE_CHOSEN);
  page.onClick({ target: doc.slot.querySelector('[data-bulk="stopbatch"]') });
  await pause();
  assert.ok(!said(doc).includes(bulk.NONE_CHOSEN), 'the upload\'s refusal is still shown after the Stop was answered');
  assert.equal(doc.slot.querySelector('[data-bulk="stopbatch"]').getAttribute('aria-busy'), null, 'a busy mark left on the Stop');
  assert.equal(said(doc), `The batch${bulk.goingName(goingItem(64, 1), WORKSPACE, app.formatTimestamp)}: 1 stopped.`);
});

test('R6-MONEY-1 (page): a file refused because its batch was stopped stops the upload, said in its rows - nothing offered to try again, nothing kept', async () => {
  const words = 'This batch was stopped, so this file was not uploaded. Choose the files again to upload them as a new batch.';
  let n = 0;
  const store = tabStore();
  const { doc, reg, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) { n += 1; return n === 1 ? { status: 201, body: { id: ID(1) } } : { status: 409, body: { error: words, details: { bulk: 'batch_stopped' } } }; }
    return listOf([]);
  }, { store, session: () => ({ can_review: true, workspace: { id: WORKSPACE }, user: { id: PERSON_A1 } }) });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 3);
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 2, 'a file after the stopped batch\'s refusal was sent');
  assert.deepEqual(page.state.ui.entries.map(entry => [entry.status, entry.why]), [['uploaded', ''], ['not_uploaded', bulk.STOP_WHY.batch_stopped],
    ['not_uploaded', bulk.STOP_WHY.batch_stopped]]);
  assert.equal(said(doc), '1 of 3 files uploaded.');
  assert.equal(doc.slot.querySelector('[data-bulk="retry"]').disabled, true, 'trying the stopped batch\'s files again is offered');
  assert.equal(store.get(keyOf(PERSON_A1)), null, 'the stopped batch is kept to go on with');
});

test('R6-MONEY-2 (page): a batch going in another practice of the person\'s is offered its Stop, named by its practice - a viewer of this practice included', async () => {
  for (const canReview of [true, false]) {
    const { doc, reg, page } = liveView((path, init) => (path === bulk.DATES_URL ? { status: 200, body: { results: [{ id: ID(71), outcome: 'stopped' }] } }
      : going([], [{ batch: BATCH(66), since: '2026-12-04', files: 3, reading: 3, coding: 0, held: 0, workspace: 'fa000000-0000-4000-8000-0000000000bb', practice: 'Synthetic practice B' }])),
    { canReview, store: { get: () => null, set: () => {}, remove: () => {} } });
    await page.renderView(doc.slot);
    const stop = doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(66)}"]`);
    assert.ok(stop, `${canReview ? 'a reviewer' : 'a viewer'} of this practice is offered no Stop for the batch in B`);
    assert.ok(doc.slot.querySelector('#bulkGoing').text.includes('in Synthetic practice B'), 'the batch\'s practice is not said');
    page.onClick({ target: stop });
    await pause();
    assert.deepEqual(lastSent(reg), [{ batch: BATCH(66), stop: true }]);
  }
});

test('R6-READS-3 (page): a batch\'s nothing to stop is not said beside the files the same Stop stopped - a batch out of reach is (one batch: D636)', async () => {
  const access = 'This batch is in a practice where you are no longer a member, so it could not be stopped from here.';  // (repair 7)
  // repair 7: the batch named before its words (REFUTE-7's R7-PAGE-9)
  for (const [reason, error, words] of [['nothing_to_stop', NOTHING, 'This batch: 1 stopped.'], ['batch_access', access, `This batch: 1 stopped. ${access}`]]) {
    let n = 0;
    const { doc, reg, page } = liveView((path, init) => {
      if (path === bulk.UPLOAD_URL) { n += 1; return n === 2 ? { status: 409, body: { error: 'A batch takes at most 1 files.', details: { bulk: 'batch_full' } } } : { status: 201, body: { id: ID(n) } }; }
      if (path === bulk.DATES_URL) {
        return { status: 200, body: { results: [{ batch: init.json.items[0].batch, outcome: 'refused', reason, error }, { id: ID(3), outcome: 'stopped' }] } };
      }
      if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(3)]);
      return listOf([]);
    });
    await page.renderView(doc.slot);
    await uploaded(doc, page, 2);
    page.onClick({ target: doc.slot.querySelector('[data-bulk="stopreads"]') });
    await pause();
    assert.equal(said(doc) || reg.toasts.at(-1), words, reason);  // what the page told (fdc035415: its toast)
  }
});

// A page holding every act control at once: a batch whose 3rd file was not uploaded and whose 2nd is in the practice
// already, its 1st being read (its own Stop in use), a batch going in the person's other tab; ``gate`` holds the next
// request of the kind named (repair 8: no list of dates - D630)
async function everyAct({ late = false } = {}) {
  const held = { kind: null, gate: null };
  let n = 0;
  const hold = async kind => { if (held.kind === kind) { const gate = held.gate; held.kind = null; if (late) return new Promise(() => {}); await gate.promise; } return null; };
  const made = liveView(async (path, init) => {
    if (path === bulk.UPLOAD_URL) {
      await hold('upload');
      n += 1;
      if (n === 2) return { status: 409, body: { error: 'Already among this practice\'s documents.', details: { bulk: 'uploaded_earlier', document: ID(80) } } };
      return n === 3 ? { status: 503, body: { error: 'This action is not available right now.' } } : { status: 201, body: { id: ID(n) } };
    }
    if (path === bulk.DATES_URL) { await hold('dates'); return { status: 200, body: { results: [] } }; }
    await hold('list');
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1)]);
    return going([], [{ batch: BATCH(67), since: '2026-12-04', files: 2, reading: 2, coding: 0, held: 0 }]);
  }, { store: { get: () => null, set: () => {}, remove: () => {} } });
  await made.page.renderView(made.doc.slot);
  await uploaded(made.doc, made.page, 3);
  return { ...made, held };
}

test('D621 fifth principle (sweep): from every act\'s press until its answer every control of the view is out of use - an upload\'s own Stop apart - the status place says which act is sent, and an act not answered in time is said', async () => {
  const acts = [['the batch\'s Stop', '[data-bulk="stopreads"]', 'dates'], ['a batch going\'s Stop', '[data-bulk="stopbatch"]', 'dates'],
    ['a file\'s Stop', '[data-bulk="stopfile"][data-index="0"]', 'dates'], ['Show the new list', '[data-bulk="show"]', 'list'],
    ['Try the files not uploaded again', '[data-bulk="retry"]', 'upload'], ['Upload these again anyway', '[data-bulk="again"]', 'upload']];
  // (during an upload the controls that start no act stay in use: the way to the files that need a date, an insurance)
  const acting = (el, kind) => el.getAttribute('data-bulk') !== 'stop' && !(kind === 'upload' && !el.hasAttribute('data-bulk') && el.id !== 'bulkFiles');
  const wrong = [];
  for (const [name, selector, kind] of acts) {
    const { doc, page, held } = await everyAct();
    const control = doc.slot.querySelector(selector);
    if (!control || control.disabled) { wrong.push(`${name}: not offered`); continue; }
    const before = said(doc);
    held.kind = kind;
    held.gate = later();
    doc.active = control;
    page.onClick({ target: control });
    await pause();
    const open = inUseOf(doc).filter(el => acting(el, kind));
    if (open.length) wrong.push(`${name}: ${open.map(el => bulk.controlKey(el)).join(', ')} in use while it goes`);
    if (!said(doc) || said(doc) === before) wrong.push(`${name}: the status place does not say the act (${JSON.stringify(said(doc))})`);
    if (doc.active?.id !== 'bulkStatus' || !doc.active.isConnected) wrong.push(`${name}: the focus went to ${doc.active?.id || doc.active?.tag}`);
    // its answer; then its own read, held: until that is answered the act goes on, and no control drawn by then is in
    // use either (my own attack on repair 6, R6A-6)
    const answered = held.gate;
    if (kind !== 'list') { held.kind = 'list'; held.gate = later(); }
    answered.resolve();
    for (let i = 0; i < 4; i += 1) await pause();
    if (kind !== 'list') {
      const reading = inUseOf(doc).filter(el => acting(el, kind));
      if (reading.length) wrong.push(`${name}: ${reading.map(el => bulk.controlKey(el)).join(', ')} in use while its own read goes`);
      held.gate.resolve();
    }
    await pause();
    await pause();
    if (!inUseOf(doc).some(el => el.getAttribute('data-bulk') === 'clear')) wrong.push(`${name}: the controls never came back in use`);
  }
  // an act not answered in time: said as not known, its controls back in use
  for (const [name, selector] of [['a batch going\'s Stop', '[data-bulk="stopbatch"]'], ['a file\'s Stop', '[data-bulk="stopfile"][data-index="0"]']]) {
    const { doc, page, held, timers } = await everyAct({ late: true });
    held.kind = 'dates';
    held.gate = later();
    page.onClick({ target: doc.slot.querySelector(selector) });
    await pause();
    timers.at(-1)();  // ACT_MS has passed
    await pause();
    await pause();
    if (!/^(The batch .*\): |1\.pdf: )The server did not answer within 45 seconds, so whether it was stopped is not known\./.test(said(doc) || '')) wrong.push(`${name}, no answer: ${JSON.stringify(said(doc))}`);
    if (!inUseOf(doc).some(el => el.getAttribute('data-bulk') === 'clear')) wrong.push(`${name}, no answer: the controls never came back in use`);
  }
  assert.deepEqual(wrong, []);
});

test('D621 sixth principle (sweep): every act\'s outcome and failure is said in its own words, in a status place that is always there', async () => {
  const late = what => `The server did not answer within 45 seconds, so ${what} is not known. It is read again: check it before you act again.`;
  const words = {
    stop: [STOP_OFFLINE, `Nothing was stopped: ${ROLE_NOW}`, `Nothing was stopped: ${UNREADABLE}`, late('whether it was stopped'), '1 stopped.'],
    show: ['The server could not be reached, so the page is shown as it was. Try again in a moment.', `Your batches could not be read just now, so they are shown as they were: ${ROLE_NOW}`,
      `Your batches could not be read just now, so they are shown as they were: ${UNREADABLE}`, late('how your batches stand now'), 'Your batches are shown as they are now.'],
  };
  const shapes = [{ status: 0, body: null }, { status: 403, body: { error: ROLE_NOW } }, { status: 502, body: null }, 'late', 'ok'];
  const wrong = [];
  for (const [kind, expected] of Object.entries(words)) {
    for (const [k, shape] of shapes.entries()) {
      let armed = false;
      const answer = path => {
        if (!armed) return null;
        armed = false;
        if (shape === 'late') return new Promise(() => {});
        if (shape !== 'ok') return shape;
        return path === bulk.DATES_URL ? { status: 200, body: { results: [{ id: ID(72), outcome: 'stopped' }] } } : null;
      };
      const { doc, page, timers } = liveView((path, init) => {
        const due = (kind === 'show' ? path.startsWith(bulk.LIST_URL) && !init.poll : path === bulk.DATES_URL) ? answer(path) : null;
        if (due) return due;
        return going([], [{ batch: BATCH(68), since: '2026-12-04', files: 1, reading: 1, coding: 0, held: 0 }]);
      }, { store: { get: () => null, set: () => {}, remove: () => {} } });
      await page.renderView(doc.slot);
      armed = true;
      page.onClick({ target: doc.slot.querySelector(kind === 'stop' ? '[data-bulk="stopbatch"]' : '[data-bulk="show"]') });
      await pause();
      if (shape === 'late') { timers.at(-1)(); await pause(); await pause(); }
      const about = kind === 'stop' ? `The batch${bulk.goingName(goingItem(68, 1), WORKSPACE, app.formatTimestamp)}: ` : '';
      if (said(doc) !== `${about}${expected[k]}`) wrong.push(`${kind}, ${typeof shape === 'string' ? shape : shape.status}: ${JSON.stringify(said(doc))}`);
    }
  }
  // the status place in every state of the view: before any read, no batch, a viewer, another practice
  const states = [liveView(() => new Promise(() => {})), liveView(() => listOf([]), { canReview: false }),
    liveView(() => ({ status: 200, body: { documents: [], workspace: 'fa000000-0000-4000-8000-0000000000ee' } }))];
  for (const [k, { doc, page }] of states.entries()) {
    page.renderView(doc.slot);
    await pause();
    if (said(doc) === null) wrong.push(`view state ${k}: no status place`);
  }
  assert.deepEqual(wrong, []);
});

test('D621 seventh principle (sweep): each control follows its state alone - a file\'s Stop in use only while a Stop reaches the file, a going batch\'s only while it goes, back in use the moment it does again', async () => {
  const wrong = [];
  let n = 0;
  let phase = 0;
  const rowsAt = [[reading(1), processing(2), held(3)], [coded(1), processing(2), heldWith(3, 'unsure')], [coded(1), coded(2), coded(3)]];
  const goingAt = [[goingRow(9, 2)], [], [goingRow(9, 1)]];
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf(rowsAt[phase]);
    return going([], goingAt[phase]);
  }, { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);  // the going card drawn with the person's batch 9
  await uploaded(doc, page, 3);
  const files = () => [0, 1, 2].map(i => !doc.slot.querySelector(`[data-bulk="stopfile"][data-index="${i}"]`).disabled);
  const goingStop = () => !doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(9)}"]`).disabled;
  const expected = [[[true, true, true], true], [[false, true, false], false], [[false, false, false], true]];
  for (phase = 0; phase < 3; phase += 1) {
    await page.refresh(true);
    const now = [files(), goingStop()];
    if (JSON.stringify(now) !== JSON.stringify(expected[phase])) wrong.push(`phase ${phase}: ${JSON.stringify(now)}, not ${JSON.stringify(expected[phase])}`);
  }
  assert.deepEqual(wrong, []);
});

// D626 (A): an element's shape as far as the page's layout goes - its tag, its attributes but its use (disabled), the
// full words of a place of one line (title) and a row's colour (data-status), and its children - the words of the places
// a read writes in (each of one line: [data-words], [data-going-words]; and the status place) left out
function shape(el) {
  if (typeof el === 'string') return el;
  const attrs = Object.entries(el.attrs || {}).filter(([name]) => !['disabled', 'title', 'data-status'].includes(name))
    .sort(([a], [b]) => (a < b ? -1 : 1));
  const words = ['data-words', 'data-going-words'].some(name => Object.hasOwn(el.attrs || {}, name))
    || ['bulkStatus', 'bulkNews', 'bulkNeed'].includes(el.attrs?.id);
  return [el.tag, attrs, words ? '(words)' : (el.children || []).map(shape)];
}

test('D626 (A) (sweep): nothing but the person\'s own act changes the page - every 5 s read and every act\'s read leaves every element, its attributes and its words as they were, but the words of the places a read writes in, and nothing scrolls', async () => {
  let n = 0;
  let step = 0;
  const done = (i, label) => ({ ...processing(i), state: 'ready', state_label: label });
  const rowsAt = [() => [reading(1), reading(2), reading(3)], () => [processing(1), reading(2), reading(3)],
    () => [done(1, 'Ready to review'), suggesting(2, '2026-09-15', 'Seen'), reading(3)], () => [done(1, 'Ready to review')],
    () => [done(1, 'Ready to review')], () => [done(1, 'Ready to review')], () => [done(1, 'Ready to review')]];
  const goingAt = [[{ batch: BATCH(69), since: '2026-12-04', files: 4, reading: 4, coding: 0, held: 0 }],
    [{ batch: BATCH(69), since: '2026-12-04', files: 4, reading: 2, coding: 2, held: 0 }],
    [{ batch: BATCH(70), since: '2026-12-04', files: 1, reading: 1, coding: 0, held: 0 }],
    [], [], [{ batch: BATCH(69), since: '2026-12-04', files: 4, reading: 1, coding: 0, held: 0 }], []];
  // how many of the practice's files wait for a date: changing, a read that fails, another practice, back
  const needAt = [0, 1, 2, 2, 'fail', 'other', 3];
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) { n += 1; return n === 4 ? { status: 503, body: { error: 'This action is not available right now.' } } : { status: 201, body: { id: ID(n) } }; }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf(rowsAt[step]());
    if (needAt[step] === 'fail') return { status: 503, body: { error: 'Service unavailable.' } };
    if (needAt[step] === 'other') return { status: 200, body: { ...going([], goingAt[step]).body, workspace: 'fa000000-0000-4000-8000-0000000000ee' } };
    return { status: 200, body: { ...going([], goingAt[step]).body, needs_date: needAt[step] } };
  }, { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  await page.show();  // the view drawn by the person's own act
  await uploaded(doc, page, 4);  // 3 uploaded, the 4th not
  const wrong = [];
  const news = [];
  const need = [];
  for (step = 0; step < rowsAt.length; step += 1) {
    for (const round of [1, 2]) {
      const [before, writes, scrolls] = [JSON.stringify(shape(doc.slot)), doc.writes.length, doc.scrolls.length];
      await page.refresh(true);
      if (doc.writes.length !== writes) wrong.push(`step ${step}, read ${round}: drew ${doc.writes.slice(writes).join(', ')}`);
      if (doc.scrolls.length !== scrolls) wrong.push(`step ${step}, read ${round}: scrolled the page`);
      if (JSON.stringify(shape(doc.slot)) !== before) wrong.push(`step ${step}, read ${round}: an element, an attribute or the words of a row changed`);
    }
    news.push(doc.slot.querySelector('#bulkNews').text);
    need.push(doc.slot.querySelector('#bulkNeed').text);
  }
  // what the reads found said in the status place's line of its own, the places' words written in place
  if (news[2] !== bulk.GOING_NEW) wrong.push(`step 2: the new batch going is not said (${news[2]})`);
  if (news[4] !== bulk.LIST_FAILED) wrong.push('step 4: the read that failed is not said');
  if (news[5] !== bulk.OTHER_PRACTICE_BUSY) wrong.push('step 5: another practice is not said');
  if (need[1] !== '1 file needs your date' || need[6] !== '3 files need your date') wrong.push(`the files that need a date were not written in place: ${need}`);
  if (!doc.slot.querySelector('#bulkBatch').text.includes('Ready to review')) wrong.push('the batch\'s words were not written in place');
  if (!doc.slot.querySelector('#bulkBatch').text.includes(bulk.GONE_TEXT)) wrong.push('a document gone is not said in place');
  assert.deepEqual(wrong, []);
});

// --- my own attack on repair 6 (REPAIR-6.md section 5): each shape found, its test failing on the commit before its fix --

test('R6A-1: files dropped while an act goes are not taken - nothing drawn then can be pressed and lost', async () => {
  let gate = null;
  const { doc, page } = liveView(async (path, init) => {
    if (path === bulk.DATES_URL) { await gate.promise; return { status: 200, body: { results: [{ id: ID(73), outcome: 'stopped' }] } }; }
    return going([], [{ batch: BATCH(71), since: '2026-12-04', files: 2, reading: 2, coding: 0, held: 0 }]);
  }, { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  gate = later();
  page.onClick({ target: doc.slot.querySelector('[data-bulk="stopbatch"]') });
  const drop = doc.slot.querySelector('.bulk-drop');
  page.onDrop({ target: drop, preventDefault: () => {}, dataTransfer: { files: [file('1.pdf')] } });
  assert.deepEqual([page.state.ui.entries.length, inUseOf(doc).map(el => bulk.controlKey(el))], [0, []], 'files dropped during the Stop were taken');
  gate.resolve();
  await pause();
  page.onDrop({ target: doc.slot.querySelector('.bulk-drop'), preventDefault: () => {}, dataTransfer: { files: [file('1.pdf')] } });
  assert.equal(page.state.ui.entries.length, 1, 'files dropped once the act was answered were not taken');
});




test('R6A-6: the buttons an upload draws as it ends are out of use until its own read is answered - a Stop pressed then is not taken unsaid', async () => {
  let gate = null;
  let n = 0;
  const { doc, page, reg } = liveView(async path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path === bulk.DATES_URL) return { status: 200, body: { results: [{ id: ID(1), outcome: 'stopped' }] } };
    if (gate) await gate.promise;
    return path.startsWith(`${bulk.LIST_URL}?batch=`) ? listOf([reading(1)]) : listOf([]);
  });
  await page.renderView(doc.slot);
  page.chooseFiles([file('1.pdf')]);
  page.state.ui.attested = true;
  gate = later();  // the upload's own read, held
  const upload = page.upload();
  for (let i = 0; i < 5; i += 1) await pause();
  const stop = doc.slot.querySelector('[data-bulk="stopreads"]');
  assert.ok(stop, 'the batch\'s Stop is drawn with the batch');
  // (the way to the files that need a date starts no act: a press there goes to that list, never dropped unsaid)
  assert.deepEqual(inUseOf(doc).filter(el => el.id !== 'bulkNeed').map(el => bulk.controlKey(el)), [],
    'a control the upload drew as it ended is in use while its own read goes - a press there is not taken, unsaid');
  page.onClick({ target: stop });
  gate.resolve();
  await upload;
  await pause();
  assert.equal(reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0, 'a press on a control out of use was taken');
  const back = doc.slot.querySelector('[data-bulk="stopreads"]');
  assert.equal(back.disabled, false, 'the batch\'s Stop never came back in use');
  page.onClick({ target: back });
  await pause();
  await pause();
  assert.deepEqual(reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => call.json.items), [[{ batch: page.state.ui.batch, stop: true }]]);
});

test('R6A-7: a view drawn anew for another practice while an act went is read once the act ends - never left loading', async () => {
  let practice = WORKSPACE;
  let gate = null;
  const reg = registry(async path => {
    if (path === bulk.UPLOAD_URL) { if (gate) await gate.promise; return { status: 201, body: { id: ID(1) } }; }
    return { status: 200, body: { documents: [], needs_date: 0, limit: 20, workspace: practice } };
  });
  reg.session = () => ({ can_review: true, workspace: { id: practice }, user: { id: PERSON_A1 } });
  const doc = live.page();
  const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm, store: tabStore(),
    setTimer: () => 1, clearTimer: () => {}, screen: doc.screen });
  page.start(null);
  await page.renderView(doc.slot);
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  page.state.ui.attested = true;
  gate = later();
  const sending = page.upload();
  await pause();
  practice = 'fa000000-0000-4000-8000-0000000000bb';  // the person's first practice ended: the session is in another
  await page.renderView(doc.slot);  // and they come back to the view while the file goes
  const before = reg.calls.length;
  gate.resolve();
  await sending;
  await pause();
  await pause();
  assert.ok(reg.calls.slice(before).some(call => call.path === bulk.LIST_URL), 'the view drawn for the other practice was never read');
  assert.ok(!doc.slot.innerHTML.includes('Loading…'), 'the view is left loading, nothing read and no read to come');
});

// --- refutation 7 (the multi-lens workflow on e3b860265, repair 6's head) and the lead's D626: the page is static between
// the person's acts - (A) nothing but their own act changes its layout, (B) every refusal said in the status place ------


test('R7-PAGE-2, restated for one batch going (D636): a 5 s read that finds another batch going than the card shows draws nothing - the card\'s Stop where it was, out of use with its words, the new one said, Show draws it', async () => {
  let read = false;
  const batches = () => [read ? 84 : 81].map(i => ({ batch: BATCH(i), since: '2026-12-04', files: 2, reading: 2, coding: 0, held: 0 }));
  const { doc, page, reg } = liveView(path => (path === bulk.DATES_URL
    ? { status: 200, body: { results: [{ id: ID(90), outcome: 'stopped' }] } } : going([], batches())));
  await page.renderView(doc.slot);
  const [top, writes, scrolls] = [JSON.stringify(shape(doc.slot.querySelector('#bulkTop'))), doc.writes.length, doc.scrolls.length];
  const aimed = doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(81)}"]`);
  read = true;
  await page.refresh(true);
  assert.equal(JSON.stringify(shape(doc.slot.querySelector('#bulkTop'))), top, 'a read drew (a notice, Show, a going line)');
  assert.deepEqual([doc.writes.slice(writes), doc.scrolls.length - scrolls], [[], 0], 'a read drew a part, or scrolled the page');
  assert.equal(doc.slot.querySelector('#bulkNews').text, bulk.GOING_NEW, 'what changed is not said');
  assert.ok(doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(81)}"]`) === aimed, 'the Stop aimed at moved or was drawn again');
  assert.equal(aimed.disabled, true, 'the ended batch\'s Stop left in use');
  page.onClick({ target: aimed });
  await pause();
  assert.equal(reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0, 'a Stop out of use was sent');
  await page.show();
  const now = doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(84)}"]`);
  page.onClick({ target: now });
  await pause();
  assert.deepEqual(lastSent(reg), [{ batch: BATCH(84), stop: true }], 'another batch was stopped than the one shown');
});

test('R7-PAGE-3: the view\'s own read holds every control until it has drawn the view, and an upload\'s end draws nothing', async () => {
  let gate = null;
  let n = 0;
  const { doc, page, reg } = liveView(async path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (gate && !path.startsWith(`${bulk.LIST_URL}?batch=`)) await gate.promise;
    return path.startsWith(`${bulk.LIST_URL}?batch=`) ? listOf([reading(1), reading(2)]) : going([], [goingRow(9, 2)]);
  });
  await page.renderView(doc.slot);
  gate = later();  // the person comes back to the view; its read is slow
  const back = page.renderView(doc.slot);
  await pause();
  assert.deepEqual(inUseOf(doc).map(el => bulk.controlKey(el)), [], 'a control is in use while the view\'s own read goes');
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  page.state.ui.attested = true;
  const early = page.upload();  // pressed before that read answers
  gate.resolve();
  gate = null;
  await back;
  await early;
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 0, 'an upload was taken while the view\'s own read went');
  // the upload, once the view is drawn: drawn as it starts, then nothing drawn by its progress or its end
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  page.state.ui.attested = true;
  const sending = page.upload();
  const writes = doc.writes.length;
  await sending;
  assert.deepEqual(doc.writes.slice(writes), [], 'the upload\'s progress or end drew a part of the view');
});

test('R7-PAGE-6: an upload refused - no file chosen, the documents not attested - is said in the status place, as every act\'s refusal is', async () => {
  const { doc, page } = liveView(() => listOf([]));
  await page.renderView(doc.slot);
  page.chooseFiles([file('1.pdf')]);
  await page.upload();  // the attestation unticked
  assert.equal(said(doc), bulk.NOT_ATTESTED, 'the refusal is not said in the status place');
  page.state.ui.entries = [];
  page.state.ui.attested = true;
  await page.upload();
  assert.equal(said(doc), bulk.NONE_CHOSEN);
});

test('R7-READS-2: in another practice a 5 s read draws nothing - the batch\'s Stop stays the element it was, and a press on it is sent', async () => {
  let practice = WORKSPACE;
  let n = 0;
  const { doc, page, reg } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path === bulk.DATES_URL) return { status: 200, body: { results: [{ id: ID(1), outcome: 'stopped' }] } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1), reading(2)]);
    return { status: 200, body: { ...listOf([]).body, workspace: practice } };
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 2);
  practice = 'fa000000-0000-4000-8000-0000000000bb';  // the session moved to another practice
  const stop = doc.slot.querySelector('[data-bulk="stopreads"]');
  const writes = doc.writes.length;
  for (let read = 0; read < 3; read += 1) await page.refresh(true);
  assert.deepEqual(doc.writes.slice(writes), [], 'a read drew the view again');
  assert.ok(doc.slot.querySelector('[data-bulk="stopreads"]') === stop, 'the batch\'s Stop was drawn again under the press');
  assert.equal(doc.slot.querySelector('#bulkNews').text, bulk.OTHER_PRACTICE_BUSY);
  page.onClick({ target: stop });
  await pause();
  assert.equal(lastSent(reg)[0].stop, true, 'the Stop pressed was not sent');
});

test('R7-PAGE-5: files dropped while an act goes are said once, and still said once it is answered', async () => {
  let gate = null;
  const { doc, page } = liveView(async path => {
    if (path === bulk.DATES_URL) { await gate.promise; return { status: 200, body: { results: [{ id: ID(1), outcome: 'stopped' }] } }; }
    return going([], [goingRow(9, 1)]);
  }, { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  gate = later();
  page.onClick({ target: doc.slot.querySelector('[data-bulk="stopbatch"]') });
  for (const _ of [1, 2]) page.onDrop({ target: doc.slot.querySelector('.bulk-drop') || doc.slot, preventDefault: () => {}, dataTransfer: { files: [file('1.pdf')] } });
  const during = said(doc);
  gate.resolve();
  await pause();
  await pause();
  // (the sentences written out: a tree without them fails on what it says)
  const [wait, after] = ['Files dropped now are not taken.', 'Files dropped meanwhile were not taken.'];
  assert.equal(during.split(wait).length - 1, 1, `said ${during.split(wait).length - 1} times: ${during}`);
  assert.ok(said(doc).includes(after), `the files not taken are no longer said once it was answered: ${said(doc)}`);
});

test('R7-PAGE-7: Show the new list in another practice, with no batch on the page, says the page is of another practice - never a batch', async () => {
  let practice = WORKSPACE;
  const { doc, page } = liveView(() => ({ status: 200, body: { ...listOf([]).body, workspace: practice } }));
  await page.renderView(doc.slot);
  practice = 'fa000000-0000-4000-8000-0000000000bb';
  await page.show();
  assert.ok(said(doc).includes(bulk.OTHER_PRACTICE) && !said(doc).includes(bulk.OTHER_PRACTICE_BUSY), said(doc));
});

test('R7-PAGE-8, restated for the controls that remain: a focused Stop a read found out of reach stays in use under the focus - and once the focus leaves it, it is out of use, with no read after', async () => {
  let ended = false;
  const { doc, page } = liveView(() => going([], ended ? [] : [goingRow(9, 2)]), { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  const aimed = doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(9)}"]`);
  doc.active = aimed;
  ended = true;  // its batch ended: the read that finds it is the last
  await page.refresh(true);
  assert.equal(aimed.disabled, false, 'a control was put out of use under the focus');
  const next = doc.slot.querySelector('[data-bulk="show"]');
  doc.active = next;
  page.onFocusOut({ target: aimed, relatedTarget: next });
  assert.equal(aimed.disabled, true, 'the Stop stayed in use once the focus left it');
  assert.equal(next.disabled, false);
});

test('R7-PAGE-9 and R7-MONEY-2 (page), restated for the owner\'s D636: the going card holds one batch, named by its time and how many files - never a file\'s title (R8-MONEY-1) - its Stop named beginning with its words, then its batch, the answer naming it', async () => {
  const items = [{ batch: BATCH(86), since: '2026-12-04T14:40:00Z', files: 3, reading: 3, coding: 0, held: 0, total: 40, names: ['k', 'l', 'm'] },
    { batch: BATCH(85), since: '2026-12-04T09:05:00Z', files: 3, reading: 3, coding: 0, held: 0, total: 3, names: ['a', 'b', 'c'] }];
  const { doc, page } = liveView(path => (path === bulk.DATES_URL
    ? { status: 200, body: { results: [{ id: ID(87), outcome: 'stopped' }] } } : going([], items)));
  await page.renderView(doc.slot);
  const lines = doc.slot.querySelectorAll('li[data-going]').map(li => li.text);
  assert.equal(lines.length, 1, `the going card holds ${lines.length} batches: ${lines}`);
  assert.ok(lines[0].includes('(40 files)'), lines.join(' | '));
  assert.ok(!/\b[abcklm]\b, /.test(lines.join(' ')), 'a file\'s title is drawn');
  const stops = doc.slot.querySelectorAll('[data-bulk="stopbatch"]');
  assert.equal(stops.length, 1);
  assert.ok(stops[0].getAttribute('aria-label').startsWith(`${stops[0].text} of `), stops[0].getAttribute('aria-label'));
  page.onClick({ target: stops[0] });
  await pause();
  assert.ok(said(doc).startsWith(`The batch${bulk.goingName(bulk.readList({ documents: [], going: [items[0]] }).going[0], WORKSPACE, app.formatTimestamp)}: 1 stopped.`), said(doc));
});

test('DA-27: a running batch\'s start is told in the practice\'s own time zone, as the page tells every moment - never by the computer\'s clock', async () => {
  const kept = process.env.TZ;
  const session = app.state.session;
  process.env.TZ = 'Asia/Tokyo';
  try {
    for (const [zone, at] of [['America/New_York', '4 Dec 2026, 11:30 PM EST'], ['Pacific/Honolulu', '4 Dec 2026, 6:30 PM HST'], [undefined, '5 Dec 2026, 4:30 AM UTC']]) {
      app.state.session = { workspace: { id: WORKSPACE, time_zone: zone } };
      const { doc, page } = liveView(() => going([], [{ ...goingRow(5, 2), since: '2026-12-05T04:30:00Z' }]));
      await page.renderView(doc.slot);
      assert.equal(doc.slot.querySelector('li[data-going] span').text, `Your batch of ${at} (2 files)`);
      assert.equal(doc.slot.querySelector('[data-bulk="stopbatch"]').getAttribute('aria-label'), `Stop this batch of ${at} (2 files)`);
    }
    // the view begun anew, the session moved to another practice: told as before
    let practice = WORKSPACE;
    const { doc, page } = liveView(() => ({ status: 200, body: { ...going([], [{ ...goingRow(5, 2), since: '2026-12-05T04:30:00Z' }]).body, workspace: practice } }),
      { session: () => ({ can_review: true, workspace: { id: practice } }) });
    await page.renderView(doc.slot);
    practice = 'fa000000-0000-4000-8000-0000000000bb';
    await page.renderView(doc.slot);
    assert.equal(doc.slot.querySelector('li[data-going] span').text, 'Your batch of 5 Dec 2026, 4:30 AM UTC (2 files)');
  } finally {
    app.state.session = session;
    if (kept === undefined) delete process.env.TZ; else process.env.TZ = kept;
  }
  assert.equal(bulk.goingName({ ...goingRow(5, 2), since: 'soon' }, WORKSPACE, app.formatTimestamp), ' (2 files)', 'a start the page cannot read is left out');
  // without the page's words for a moment this script does nothing, as without any other of the registry's members
  const { stamp, ...older } = registry(() => going([], []));
  assert.equal(typeof stamp, 'function');
  assert.equal(bulk.createBulk({ registry: older, location: { hash: '#bulk' }, random: RANDOM, setTimer: () => 1, clearTimer: () => {} }).start(null), false);
  assert.equal(older.views.size, 0);
});

test('R7-READS-5: in another practice the page stops reading once nothing of the person\'s batches is read or coded', async () => {
  let practice = WORKSPACE;
  let goingOn = true;
  const { doc, page, timers } = liveView(() => ({ status: 200, body: { ...going([], goingOn ? [{ batch: BATCH(88), since: '2026-12-04', files: 1, reading: 1, coding: 0, held: 0 }] : []).body, workspace: practice } }));
  await page.renderView(doc.slot);
  practice = 'fa000000-0000-4000-8000-0000000000bb';
  await page.refresh(true);
  goingOn = false;  // the batch ended
  const before = timers.length;
  await page.refresh(true);
  assert.equal(timers.length, before, 'another 5 s read was scheduled though nothing is read or coded');
});

test('R7-READS-6 and R7-MONEY-3: once the batch is stopped - by the person\'s own Stop, or a file refused for it - nothing is offered that its stop would refuse', async () => {
  let n = 0;
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) {
      n += 1;
      if (n === 2) return { status: 409, body: { error: 'Already among this practice\'s documents.', details: { bulk: 'uploaded_earlier', document: ID(95) } } };
      return n === 3 ? { status: 0, body: null } : { status: 201, body: { id: ID(n) } };
    }
    if (path === bulk.DATES_URL) return { status: 200, body: { results: [{ batch: BATCH(1), outcome: 'refused', reason: 'nothing_to_stop', error: 'Nothing of this batch was being read or coded, and it takes no more files.' }] } };
    return listOf([]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 3);  // 1 uploaded, 1 refused as uploaded earlier, the 3rd lost: both offered
  const use = () => ['retry', 'again'].map(action => !doc.slot.querySelector(`[data-bulk="${action}"]`).disabled);
  assert.deepEqual(use(), [true, true]);
  page.onClick({ target: doc.slot.querySelector('[data-bulk="stopreads"]') });
  await pause();
  await pause();
  assert.deepEqual(use(), [false, false], 'after the person\'s own Stop, Try again and Upload again are still offered');
});


test('D626 (B) (sweep): every refusal of an act - the page\'s own as much as the server\'s - is said in the status place', async () => {
  const wrong = [];
  const cases = [
    ['Upload, nothing chosen', async page => { page.state.ui.attested = true; await page.upload(); }, bulk.NONE_CHOSEN],
    ['Upload, not attested', async page => { page.chooseFiles([file('1.pdf')]); await page.upload(); }, bulk.NOT_ATTESTED],
  ];
  for (const [name, run, words] of cases) {
    const { doc, page } = liveView(() => listOf([]));
    await page.renderView(doc.slot);
    await run(page, doc);
    if (said(doc) !== words) wrong.push(`${name}: ${JSON.stringify(said(doc))}`);
  }
  assert.deepEqual(wrong, []);
});

// --- my own attack on repair 7 (REPAIR-7.md section 5): each shape found, its test failing on the commit before its fix --


test('R7A-2: the view opened while its own read fails says so - it never says "Loading…" while nothing loads', async () => {
  let fail = true;
  const { doc, page } = liveView(() => (fail ? { status: 503, body: { error: 'Service unavailable.' } } : going([], [goingRow(9, 1)])),
    { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  assert.ok(!doc.slot.text.includes('Loading…'), 'the page says it is loading while its read failed');
  assert.equal(doc.slot.querySelector('#bulkNews').text, bulk.LIST_FAILED);
  fail = false;
  await page.refresh(true);  // a later read can read it: said, and Show draws it
  assert.equal(doc.slot.querySelector('#bulkNews').text, bulk.GOING_NEW);
  await page.show();
  assert.ok(doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(9)}"]`), 'Show did not draw the batch going');
});

// --- repair 8: refutation 8 (wf_41202043-9fd on 5ea62c208), the lead's D629 rules (10)-(13), and his D630 redesign ------
// The bulk page uploads, shows each file's progress in a list whose places never change size, and offers Stop - the
// batch's, a file's - and nothing else; a date the readings could not settle is given on its document's own page, in
// a "Needs your date" card bulk.js draws there. Each finding's test fails on 5ea62c208.
const fs = require('node:fs');
// (the lead's D813 (4), repair 16b: every date Code it sends carries the record of its press - the tests below compare
// what is sent without it, each record held to its own rule: Code it naming the date, the date entered the box in the
// drawing of the card it is sent from - and a card drawn again from its memory is another drawing of it, compared but for
// that drawing's number)
const checked = items => items.map(item => {
  if (item.leave_out === true || item.read_again === true) {  // (restated for the lead's D817 (G): their record too)
    const { press, ...rest } = item;
    assert.ok(isActRecord(press, item), `a card's act sent without the record of its press: ${JSON.stringify(press)}`);
    return rest;
  }
  if (!Object.hasOwn(item, 'service_date')) return item;
  const { press, ...rest } = item;
  assert.ok(isCheckable(press, item.service_date), `a date sent without a checkable record of its press: ${JSON.stringify(press)}`);
  return rest;
});
function isCheckable(press, date) {
  return Boolean(press) && press.text === bulk.codeText(bulk.dayText(date)) && Number.isInteger(press.drawn) && press.entered === press.drawn;
}
// D817 (G): Don't code it's and Read again's record - the drawing pressed on and the button's own words
function isActRecord(press, item) {
  return Boolean(press) && Number.isInteger(press.drawn) && press.drawn >= 1 && press.text === (item.leave_out ? 'Don\'t code it' : 'Read again');
}
const drawless = html => String(html).replace(/ data-draw="\d+"/g, '');
// D817 (A): a bulk document's page keeps the card's room on every draw - empty, it takes no place: a draw with no card
// is that room alone
const roomless = html => String(html).replace(/<div class="bulk-room" data-room="[0-9a-f-]{36}" aria-hidden="true"><\/div>/g, '');
const goingRow = (n, reading) => ({ batch: BATCH(n), since: '2026-12-04', files: reading, reading, coding: 0, held: 0 });
// a document waiting for a person's date, as GET /api/encounters/<id> serves it to a reviewer (customer.encounter_json's
// date_read: studio.bulk.date_read_json)
const cardDoc = (changes = {}, read = {}) => ({ id: ID(60), state: 'needs_date', state_label: 'Date of service needed',
  permissions: { can_review: true }, context: { service_date: null, insurance: 'medicare' },
  date_read: { source: null, quote: null, page: null, reads: [], reason: 'unsure', again: false, checking: false,
    suggested: { date: '2026-09-12', quote: 'Seen in clinic 09/12/2026', page: 1, read: 'c', why: 'The visit line names it.' },
    found: [{ date: '2026-07-11', quote: 'Visit 07/11/2026', read: 'a' },
      { date: '2026-08-01', quote: 'Follow-up 08/01/2026', read: 'b', event: 'a follow-up', this_encounter: false },
      { date: '2026-09-12', quote: 'Seen in clinic 09/12/2026', read: 'b' }], ...read }, ...changes });
// a card on a page of its own: the registry's refresh recorded, its api ``answers``
function cardView(answers, doc = cardDoc({}, { again: true })) {
  const reg = registry(answers);
  const refreshed = [];
  reg.part = (part, news) => { reg.news = news; };  // what a read that is not the person's act tells the card (D643)
  reg.refresh = async () => { refreshed.push(doc.id); };
  const timers = [];
  const page = live.page();
  const made = bulk.createBulk({ registry: reg, location: { hash: `#doc/${doc.id}` }, random: RANDOM, Form: FakeForm,
    setTimer: fn => { timers.push(fn); return timers.length; }, clearTimer: () => {}, screen: page.screen });
  made.start(null);
  page.slot.innerHTML = made.cardPart(doc);
  return { reg, refreshed, timers, doc: page, page: made, card: () => page.slot.querySelector('[data-date-card]') };
}

test('R8-PAGE-3: each file\'s state is shown whole - why a file was not uploaded stays in its row after any act, in no tooltip', async () => {
  let n = 0;
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) {
      n += 1;
      if (n === 2) return { status: 409, body: { error: 'This file is already among this practice\'s documents (uploaded earlier), so it was not uploaded again - open that document to see where it stands. Upload it again anyway to have it read and coded as a new document.', details: { bulk: 'uploaded_earlier', document: ID(90) } } };
      if (n === 3) return { status: 409, body: { error: 'Uploads are paused: what is available is below the price of one document. Add funds first.', details: { billing: 'funds' } } };
      return { status: 201, body: { id: ID(n) } };
    }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([processing(1)]);
    return listOf([]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 3);
  const words = () => [0, 1, 2].map(i => doc.slot.querySelector(`[data-words="${i}"]`).text);
  // (the words written out: a tree without them fails on what it says, not on a missing name)
  const expected = ['Processing: Sep 14, 2026, two readings agreed', 'Not uploaded: already among this practice\'s documents',
    'Not uploaded: uploads are paused until funds are added'];
  assert.deepEqual(words(), expected);
  await page.show();  // another act: the rows still say why
  assert.deepEqual(words(), expected);
  assert.ok(!doc.slot.innerHTML.includes(' title='), 'a word left to a tooltip');
  assert.equal(doc.slot.querySelector('[data-link="1"]').getAttribute('href'), `#doc/${ID(90)}`, 'the document the practice holds is its link');
});

test('R8-PAGE-2: an act\'s outcome has its own place, shown whole, which no read writes; a read\'s news is one short line of its own', async () => {
  let fail = false;
  const { doc, page } = liveView(path => {
    if (path === bulk.DATES_URL) return { status: 403, body: { error: ROLE_NOW } };
    if (fail) return { status: 503, body: { error: 'Service unavailable.' } };
    return going([], [goingRow(9, 2)]);
  }, { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  page.onClick({ target: doc.slot.querySelector('[data-bulk="stopbatch"]') });  // a Stop refused
  await pause();
  const outcome = said(doc);
  assert.ok(outcome.endsWith(`Nothing was stopped: ${ROLE_NOW}`), outcome);
  fail = true;
  await page.refresh(true);  // a read that fails: its news in its own line, the act's words where they were
  assert.equal(said(doc), outcome, 'a read wrote the act\'s place');
  assert.equal(doc.slot.querySelector('#bulkNews').text, bulk.LIST_FAILED);
  // restated by repair 9 (R9-PAGE-2): the act's outcome and the news share the dock, the part of the status place kept in
  // sight on a short screen; the files that need a date in a place of their own after it
  const ids = el => el.children.filter(child => typeof child !== 'string').map(child => child.attrs.id || child.attrs.class);
  assert.deepEqual(ids(doc.slot.querySelector('.bulk-foot > .bulk-dock')), ['bulkStatus', 'bulkNews'], 'the act\'s outcome and the news each in a place of their own, in the dock');
  assert.deepEqual(ids(doc.slot.querySelector('.bulk-foot')), ['bulkNeed', 'button secondary', 'bulk-dock'], 'the files that need a date in a place of their own');
  // every sentence a read can write there is short (each measured whole in its place in real Chromium: test_bulk_layout_browser)
  for (const words of [bulk.LIST_OFFLINE, bulk.LIST_FAILED, bulk.NEWS_OUTDATED, bulk.OTHER_PRACTICE, bulk.OTHER_PRACTICE_BUSY, bulk.GOING_NEW]) {
    assert.ok(words.length <= 64, `${words.length}: ${words}`);
  }
});

// The accessible name of each control of ``html`` as a browser computes it for the controls this file draws - its
// aria-label, else its own words (a button, a link), else its label's words but its own control's (a select's options)
// - and its visible label: the same words, a name for a screen reader alone (.bulk-sr) left out. D629 (13), WCAG 2.5.3
function labelInName(html) {
  const doc = live.page();
  doc.slot.innerHTML = html;
  const words = el => (typeof el === 'string' ? el : el.tag === 'select' ? '' : el.children.map(words).join(''));
  const seen = el => (typeof el === 'string' ? el : el.tag === 'select' || (el.attrs.class || '').split(' ').includes('bulk-sr') ? '' : el.children.map(seen).join(''));
  const norm = value => value.replace(/\s+/g, ' ').trim().toLowerCase();
  const wrong = [];
  let checked = 0;
  for (const el of ['button', 'input', 'select', 'a[href]'].flatMap(selector => doc.slot.querySelectorAll(selector))) {
    const own = el.tag === 'button' || el.tag === 'a';
    const label = own ? null : el.closest('label');
    const visible = own ? seen(el) : label ? label.children.filter(child => child !== el).map(seen).join('') : '';
    const name = el.attrs['aria-label'] ?? (own ? words(el) : label ? label.children.filter(child => child !== el).map(words).join('') : '');
    checked += 1;
    if (!norm(name)) wrong.push(`${el.tag}${el.attrs.id ? `#${el.attrs.id}` : ''}: no name`);
    else if (!norm(name).startsWith(norm(visible))) wrong.push(`${el.tag} named "${norm(name)}" does not begin with its label "${norm(visible)}"`);
  }
  return { wrong, checked };
}

test('R8-PAGE-4 (D629 (13), sweep): every control\'s accessible name begins with its visible label - the page in each of its states, and the document\'s card', () => {
  const views = [];
  const entries = [{ name: 'a.pdf', size: 2048, status: 'waiting', insurance: 'medicare', key: 'k1' },
    { name: 'b.pdf', size: 2048, status: 'uploaded', id: ID(2), insurance: 'medicaid', key: 'k2' },
    { name: 'c.pdf', size: 2048, status: 'refused', earlier: ID(9), why: bulk.EARLIER_WHY, insurance: 'unknown', key: 'k3' }];
  const going = [{ batch: BATCH(1), since: '2026-12-04T09:05:00Z', reading: 2, coding: 0, held: 0, total: 2, names: [], workspace: '', practice: '' }];
  const base = changes => Object.assign(bulk.freshUi(app.formatTimestamp), { canReview: true, practice: WORKSPACE, going, need: 3 }, changes);
  views.push(['the chooser', bulk.viewMarkup(base({ refused: [{ name: 'x.docx', why: bulk.PDF_ONLY }] }))]);
  views.push(['a batch kept', bulk.viewMarkup(base({ restored: { batch: ID(80), practice: WORKSPACE, files: new Map([['h', { status: 'pending' }]]) } }))]);
  views.push(['the settings, the same for all', bulk.viewMarkup(base({ entries }))]);
  views.push(['the settings, each file its own', bulk.viewMarkup(base({ entries, perFile: true }))]);
  views.push(['a batch going', bulk.viewMarkup(base({ entries, started: true, batch: ID(70), rows: [bulk.readRow(reading(2))] }))]);
  views.push(['a viewer', bulk.viewMarkup(base({ canReview: false }))]);
  views.push(['the card', bulk.cardMarkup?.(cardDoc({}, { again: true, checking: true })) ?? '']);
  views.push(['a stopped reading\'s card', bulk.cardMarkup?.(cardDoc({}, { reason: 'stopped', again: true })) ?? '']);
  const wrong = [];
  let checked = 0;
  for (const [name, html] of views) {
    const found = labelInName(html);
    checked += found.checked;
    wrong.push(...found.wrong.map(words => `${name}: ${words}`));
  }
  assert.ok(checked >= 40, `the sweep checked ${checked} controls`);
  assert.deepEqual(wrong, []);
  // the going card's Stop and a file's: their visible words first, then what they stop (R8-PAGE-4)
  const html = bulk.viewMarkup(base({ entries, started: true, batch: ID(70), rows: [bulk.readRow(reading(2))] }));
  const tree = dom(html);
  assert.ok(tree.one('[data-bulk="stopbatch"]').attr('aria-label').startsWith('Stop this batch of '));
  assert.deepEqual(tree.all('[data-bulk="stopfile"]').map(el => el.attr('aria-label')), ['Stop a.pdf', 'Stop b.pdf', 'Stop c.pdf']);
});

test('R8-READS-1 and R8-READS-2, impossible now (D630; D629 (12) structural): no act of the bulk page sends anything of a document but its one Stop - never a date, a leave out or a read again - and a card sends its own document alone', async () => {
  // the page: every control it draws pressed, in every state the page can hold - nothing but Stops reach the dates' door
  let n = 0;
  const sent = [];
  const { doc, page } = liveView((path, init) => {
    if (path === bulk.UPLOAD_URL) {
      n += 1;
      if (n === 2) return { status: 409, body: { error: 'Already among this practice\'s documents.', details: { bulk: 'uploaded_earlier', document: ID(80) } } };
      return n === 4 ? { status: 0, body: null } : { status: 201, body: { id: ID(n) } };
    }
    if (path === bulk.DATES_URL) { sent.push(...init.json.items); return { status: 200, body: { results: [] } }; }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1), { ...held(3), id: ID(3) }]);
    return { status: 200, body: { ...going([], [goingRow(9, 2)]).body, needs_date: 4 } };
  }, { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 5);
  for (let round = 0; round < 2; round += 1) {
    for (const control of doc.slot.querySelectorAll('button[data-bulk]')) {
      if (control.disabled || ['clear', 'retry', 'again'].includes(control.getAttribute('data-bulk'))) continue;
      page.onClick({ target: control });
      await pause();
      await pause();
    }
  }
  assert.ok(sent.length >= 4, `the sweep pressed ${sent.length} Stops`);
  assert.deepEqual(sent.filter(item => !(item.stop === true && Object.keys(item).length === 2 && (UUIDS.test(item.batch || '') || UUIDS.test(item.id || '')))), [],
    'the bulk page sent something of a document but its Stop');
  const source = fs.readFileSync(require.resolve('../../studio/static/studio/bulk.js'), 'utf8');
  const pageSource = source.slice(0, source.indexOf('// --- the document\'s own page'));
  const sends = /\{ id(?:: [\w.]+)?, (?:service_date|leave_out|read_again)/g;
  assert.deepEqual(pageSource.match(sends) || [], [], 'the page builds an item of a date, a leave out or a read again');
  assert.equal((source.slice(pageSource.length).match(sends) || []).length, 3, 'control: the card builds its three');
  // the card: each of its acts sends one item, of its own document
  for (const kind of ['code', 'skip', 'again']) {
    const card = cardView((path, init) => ({ status: 200, body: { results: [{ id: init.json.items[0].id, outcome: 'started' }] } }));
    if (kind === 'code') card.page.onClick({ target: card.card().querySelector('[data-card="pick"]') });  // D799: the person's own date first - the suggestion picked
    card.page.onClick({ target: card.card().querySelector(`[data-card="${kind}"]`) });
    await pause();
    const items = card.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => call.json.items);
    assert.equal(items.length, 1, kind);
    assert.deepEqual(items[0].map(item => item.id), [ID(60)], `${kind}: another document than the card's`);
  }
});
const UUIDS = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

test('R8-PAGE-6: the upload\'s end leads the focus from its Stop after this file to the status place - never the page\'s body', async () => {
  const gate = later();
  const { doc, page } = liveView(async path => {
    if (path === bulk.UPLOAD_URL) { await gate.promise; return { status: 201, body: { id: ID(1) } }; }
    return listOf([]);
  });
  await page.renderView(doc.slot);
  page.chooseFiles([file('1.pdf')]);
  page.state.ui.attested = true;
  const sending = page.upload();
  await pause();
  const stop = doc.slot.querySelector('[data-bulk="stop"]');
  assert.equal(stop.disabled, false, 'control: Stop after this file is in use while the files go');
  doc.active = stop;  // the person moved to it with the keyboard, and waits there
  gate.resolve();
  await sending;
  assert.equal(stop.disabled, true);
  assert.equal(doc.active?.id, 'bulkStatus', `the focus went to ${doc.active?.tag}`);
  assert.equal(doc.focuses.at(-1).options?.preventScroll, true);
});

test('R8-PAGE-7: a read that finds nothing new writes nothing - no live region, no place, is written again with the same words', async () => {
  const { doc, page } = liveView(() => ({ status: 200, body: { ...going([], [goingRow(9, 2)]).body, needs_date: 2 } }),
    { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  let writes = 0;
  for (const el of [doc.slot.querySelector('#bulkStatus'), doc.slot.querySelector('#bulkNews'), doc.slot.querySelector('#bulkNeed'),
    ...doc.slot.querySelectorAll('[data-going-words]')].filter(Boolean)) {
    Object.defineProperty(el, 'textContent', { get() { return el.text; }, set(value) { writes += 1; el.children = [String(value)]; } });
  }
  for (let i = 0; i < 3; i += 1) await page.refresh(true);
  assert.equal(writes, 0, 'a read with nothing new wrote a place again');
});

test('R8-PAGE-5: a read refused because CPT Studio was updated says to reload the page - never that it is read again soon', async () => {
  const { doc, page } = liveView(() => ({ status: 409, body: { error: 'CPT Studio was updated.', error_code: 'client_outdated' } }));
  await page.renderView(doc.slot);
  assert.equal(doc.slot.querySelector('#bulkNews').text, bulk.NEWS_OUTDATED);
});

test('R8-READS-3: the person\'s own Stop leaves nothing of the batch kept to go on with, and a Stop refused for access is not taken as one', async () => {
  for (const [answer, stopped] of [[{ results: [{ id: ID(1), outcome: 'stopped' }] }, true],
    [{ results: [{ batch: 'x', outcome: 'refused', reason: 'batch_access', error: 'This batch is in a practice where you are no longer a member, so it could not be stopped from here.' }] }, false]]) {
    const store = tabStore();
    let n = 0;
    const { doc, page } = liveView(path => {
      if (path === bulk.UPLOAD_URL) { n += 1; return n === 1 ? { status: 201, body: { id: ID(1) } } : { status: 0, body: null }; }
      if (path === bulk.DATES_URL) return { status: 200, body: answer };
      if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1)]);
      return listOf([]);
    }, { store, session: () => ({ can_review: true, workspace: { id: WORKSPACE }, user: { id: PERSON_A1 } }) });
    await page.renderView(doc.slot);
    await uploaded(doc, page, 3);  // the 2nd file not sent (offline): the batch kept, 2 files pending
    assert.ok(store.get(keyOf(PERSON_A1)), 'control: the batch is kept to go on with');
    page.onClick({ target: doc.slot.querySelector('[data-bulk="stopreads"]') });
    await pause();
    await pause();
    assert.equal(page.state.ui.batchStopped, stopped, stopped ? 'the Stop taken' : 'a Stop refused for access was taken as one');
    assert.equal(Boolean(store.get(keyOf(PERSON_A1))), !stopped, stopped ? 'a batch the person stopped is kept to go on with' : 'a batch not stopped was dropped');
    assert.equal(doc.slot.querySelector('[data-bulk="retry"]').disabled, stopped, 'trying again offered as the batch stands');
  }
});

test('R8-READS-5: a going batch whose files a Stop reaches no more has its Stop out of use with its words - and any Stop of it names the batch as drawn', async () => {
  let on = true;
  const { doc, page } = liveView((path, init) => (path === bulk.DATES_URL
    ? { status: 200, body: { results: [{ batch: init.json.items[0].batch, outcome: 'refused', reason: 'nothing_to_stop', error: 'Nothing of this batch was being read or coded, and it takes no more files.' }] } }
    : going([], on ? [goingRow(9, 2)] : [])), { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  on = false;  // its files ended
  await page.refresh(true);
  assert.equal(doc.slot.querySelector(`[data-going-words="${BATCH(9)}"]`).text, bulk.GOING_ENDED);
  assert.equal(doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(9)}"]`).disabled, true, 'its Stop stays in use beside words that say it reaches nothing');
  await page.stopBatch(BATCH(9));  // sent any way it can be: the batch named as it was drawn
  assert.ok(said(doc).startsWith(`The batch${bulk.goingName(goingItem(9, 2), WORKSPACE, app.formatTimestamp)}: `), said(doc));
});

test('D630: a file\'s own Stop is drawn with each file, in use only while a Stop reaches the file, named by the file - and sends the server\'s one Stop of its document', async () => {
  let n = 0;
  const { doc, reg, page } = liveView((path, init) => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path === bulk.DATES_URL) return { status: 200, body: { results: [{ id: init.json.items[0].id, outcome: 'stopped' }] } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1), heldWith(2, 'unsure')]);
    return listOf([]);
  });
  await page.renderView(doc.slot);
  const drawn = () => doc.slot.querySelectorAll('[data-bulk="stopfile"]');
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  assert.deepEqual(drawn().map(el => [el.getAttribute('aria-label'), el.text, el.disabled]), [['Stop 1.pdf', 'Stop', true], ['Stop 2.pdf', 'Stop', true]],
    'drawn with each file from the first draw, out of use');
  page.state.ui.attested = true;
  await page.upload();
  assert.deepEqual(drawn().map(el => el.disabled), [false, true], 'in use while its date is read; a date that waits for a person is no Stop\'s');
  page.onClick({ target: drawn()[0] });
  await pause();
  assert.deepEqual(lastSent(reg), [{ id: ID(1), stop: true }]);
  assert.equal(said(doc), '1.pdf: 1 stopped.');
});

test('D630: the status place says how many files need a date, written in place - and its way to them is the documents list\'s own filter', async () => {
  let count = 2;
  const { doc, page } = liveView(() => ({ status: 200, body: { documents: [], needs_date: count, going: [], workspace: WORKSPACE } }));
  await page.renderView(doc.slot);
  const need = doc.slot.querySelector('#bulkNeed');
  assert.equal(need.text, '2 files need your date');
  assert.deepEqual([need.tag, need.getAttribute('data-tile'), need.className.split(' ').includes('state-tile')], ['button', 'needs_date', true]);
  const writes = doc.writes.length;
  count = 1;
  await page.refresh(true);
  assert.ok(doc.slot.querySelector('#bulkNeed') === need && need.text === '1 file needs your date');
  count = 0;
  await page.refresh(true);
  assert.equal(need.text, 'No file needs your date');
  assert.deepEqual(doc.writes.slice(writes), [], 'a read drew it');
  assert.equal(bulk.needText(null), 'Files that need your date');
  // app.js opens the documents list at that status from it (its tiles' own way in), named as the filter names it
  assert.equal(app.FILTER_LABELS[bulk.NEED_TILE], 'Need your date');
});

test('D630, restated for the lead\'s D799: the document\'s card - why it waits, the suggested date with the note\'s words, the first of the readings\' dates to pick (never filled in), a date box, Code it and Don\'t code it, Read again only where a reading can be made; none for a viewer; a settled date says where it came from', () => {
  const card = dom(bulk.cardMarkup(cardDoc()));
  assert.equal(card.one('h2').text, bulk.CARD_TITLE);
  assert.equal(card.one('p').text, bulk.REASONS.unsure);
  assert.equal(card.one('input#needDate').attr('value'), '', 'the date a reading suggests filled in (D799: a date to pick)');
  assert.ok(card.one('.bulk-read').text.startsWith('Suggested by a third reading: Sep 12, 2026 from Seen in clinic 09/12/2026'));
  // (F6, moved: the suggested date never offered twice; PAGE-6, moved: a date's event said with it)
  assert.deepEqual(card.all('button[data-card="pick"]').map(el => [el.attr('data-date'), el.text]), [
    ['2026-09-12', 'A third reading: Sep 12, 2026, “Seen in clinic 09/12/2026”'],
    ['2026-07-11', 'The note\'s text: Jul 11, 2026, “Visit 07/11/2026”'],
    ['2026-08-01', 'The pages as printed: Aug 1, 2026, “Follow-up 08/01/2026” (the pages say: a follow-up, not the visit of this note)']]);
  assert.equal(card.one('.bulk-chips-label').text, 'The readings:');
  assert.deepEqual(card.all('button[data-card]').filter(el => el.attr('data-card') !== 'pick').map(el => el.text), ['Code it', 'Don\'t code it']);
  // a reading that can be made again: Read again; one whose outcome is not known says so (DATE4-2, moved)
  const again = dom(bulk.cardMarkup(cardDoc({}, { reason: 'busy', again: true, checking: true })));
  assert.deepEqual(again.all('button[data-card]').filter(el => el.attr('data-card') !== 'pick').map(el => el.text), ['Code it', 'Don\'t code it', 'Read again']);
  assert.equal(again.one('p').text, `${bulk.NOT_READ_TEXT} ${bulk.AGAIN_NOTE} ${bulk.CHECK_NOTE}`);
  // a viewer: no card (the page's own message says who gives it); a document of a single upload: nothing
  assert.equal(bulk.cardMarkup(cardDoc({ permissions: { can_review: false } })), '');
  assert.equal(bulk.cardMarkup({ ...cardDoc(), date_read: null }), '');
  // a settled date: where it came from, with the note's words - escaped
  const settled = dom(bulk.cardMarkup(cardDoc({ state: 'processing', context: { service_date: '2026-09-14' } },
    { source: 'agreed', quote: '<i>DOS: 09/14/2026</i>', reason: null })));
  assert.equal(settled.one('p.bulk-source').text, 'Date of service: Sep 14, 2026, read from the note (two readings agreed): “<i>DOS: 09/14/2026</i>”.');
  // (my attack's R8A-2: a date a person entered was said read from the note)
  const entered = dom(bulk.cardMarkup(cardDoc({ state: 'processing', context: { service_date: '2026-09-14' } },
    { source: 'person', quote: 'Seen 09/12/2026', reason: null })));
  assert.equal(entered.one('p.bulk-source').text, 'Date of service: Sep 14, 2026, entered by a person.');
  assert.ok(!bulk.cardMarkup(cardDoc({ state: 'processing', context: { service_date: '2026-09-14' } }, { source: 'agreed', quote: '<i>x</i>' })).includes('<i>'));
});

test('D630 (R7-MONEY-1, moved): a reading the person stopped is filled in with nothing on its card - its suggested date is one to pick', () => {
  const card = dom(bulk.cardMarkup(cardDoc({}, { reason: 'stopped', again: true })));
  assert.equal(card.one('input#needDate').attr('value'), '', 'a date filled in for a reading the person stopped');
  assert.deepEqual(card.all('button[data-card="pick"]').map(el => el.attr('data-date')), ['2026-09-12', '2026-07-11', '2026-08-01']);
  assert.equal(card.one('.bulk-chips-label').text, 'The readings:');
});

test('D630: the card\'s acts send its one document - its date, Don\'t code it, Read again - every control of it out of use until the answer, said whole in the card; a document that moved on is read again by the page', async () => {
  for (const [kind, item, outcome, words] of [['code', { service_date: '2026-09-12', chosen: 'suggested' }, 'started', 'Confirmed: coding has started.'],
    // (restated for the lead's D836 (C), R19-PAGEMERGE-1: the left-out words true since Bring it back)
    ['skip', { leave_out: true }, 'left_out', 'Left out: it is not coded.'], ['again', { read_again: true }, 'reading', 'Its date is being read again.']]) {
    const gate = later();
    const view = cardView(async () => { await gate.promise; return { status: 200, body: { results: [{ id: ID(60), outcome }] } }; });
    const card = view.card();
    const button = card.querySelector(`[data-card="${kind}"]`);
    if (kind === 'code') view.page.onClick({ target: card.querySelector('[data-card="pick"]') });  // D799: the person's own date first - the suggestion picked
    view.doc.active = button;
    view.page.onClick({ target: button });
    assert.ok(['button', 'input'].flatMap(selector => card.querySelectorAll(selector)).every(el => el.disabled), `${kind}: a control of the card is in use while its act goes`);
    assert.equal(view.doc.active.id, 'needStatus', `${kind}: the focus left on a control out of use`);
    assert.equal(card.querySelector('#needStatus').text, bulk.ACTS[kind].sending);
    gate.resolve();
    await pause();
    assert.deepEqual(view.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => checked(call.json.items)), [[{ id: ID(60), ...item, seen: cardDoc({}, { again: true }).date_read }]]);
    assert.equal(card.querySelector('#needStatus').text, words);
    assert.deepEqual(view.refreshed, [ID(60)], `${kind}: the page did not read the document again`);
  }
  // refused: said whole in the card, nothing read again, its controls back in use; the server not reached; no answer in time
  const closed = 'This practice is closed, so no coding can be started. Its documents can still be read.';
  const refused = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'refused', error: closed }] } }));
  refused.page.onClick({ target: refused.card().querySelector('[data-card="pick"]') });  // D799: the person's own date first - the suggestion picked
  refused.page.onClick({ target: refused.card().querySelector('[data-card="code"]') });
  await pause();
  assert.equal(refused.card().querySelector('#needStatus').text, closed);
  assert.deepEqual(refused.refreshed, []);
  assert.ok(['button', 'input'].flatMap(selector => refused.card().querySelectorAll(selector)).every(el => !el.disabled), 'the card stays out of use after a refusal');
  const offline = cardView(() => ({ status: 0, body: null }));
  offline.page.onClick({ target: offline.card().querySelector('[data-card="skip"]') });
  await pause();
  assert.equal(offline.card().querySelector('#needStatus').text, bulk.ACTS.skip.offline);
  const late = cardView(() => new Promise(() => {}));
  late.page.onClick({ target: late.card().querySelector('[data-card="again"]') });
  await pause();
  late.timers.at(-1)();
  await pause();
  assert.equal(late.card().querySelector('#needStatus').text, 'The server did not answer within 45 seconds, so whether it is read again is not known. It is read again: check it before you act again.');
});

test('D630, restated for the lead\'s D809: the card keeps what the person typed across the page\'s redraws - as its first chip, never in its box - picks a reading\'s date into its box, never carries a pick, and never sends a date that is not whole (A1, A4, R4-PAGE-7, moved)', async () => {
  const view = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), cardDoc());
  const box = () => view.card().querySelector('#needDate');
  view.page.onClick({ target: view.card().querySelector('[data-card="pick"][data-date="2026-08-01"]') });
  assert.equal(box().value, '08/01/2026', 'a reading\'s date picked into the box');
  view.doc.slot.innerHTML = view.page.cardPart(cardDoc());  // the page draws its column again (a poll of a held file, say)
  assert.equal(box().value, '', 'a pick carried into a redraw (D809 (1))');
  box().value = '2026-10-14';
  view.page.onChange({ target: box() });
  view.doc.slot.innerHTML = view.page.cardPart(cardDoc());
  assert.equal(box().value, '', 'a redraw drew a date into the box (D809 (1))');
  assert.equal(view.card().querySelector('[data-card="pick"][data-chosen="own"]')?.getAttribute('data-date'), '2026-10-14', 'the date typed was lost to a redraw');
  for (const [value, bad] of [['', false], ['2026-10-1', false], ['0202-10-14', false], ['', true]]) {
    box().value = value;
    box().validity = { badInput: bad };
    view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
    await pause();
    assert.equal(view.card().querySelector('#needStatus').text, bulk.CARD_DATE_TEXT, `${JSON.stringify(value)} ${bad}`);
  }
  assert.equal(view.reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0, 'a date not whole was sent');
  // a card of a document that waits no more, drawn anew (no card in sight): gone, and its memory with it
  view.doc.slot.innerHTML = '';
  assert.equal(roomless(view.page.cardPart(cardDoc({ state: 'processing' }, { source: 'person' }))), '');  // (restated: D817 (A))
  assert.equal(view.page.state.cards.has(ID(60)), false);
});

test('R8A-1 (my attack; D626 (A) on the card): no read of its document takes the card away or changes it - a held file whose reading resumed while a date is typed: drawn as it was, marked for the page to keep as it is, what was typed kept, every control named by an id; a press meets the server\'s own answer; the person\'s own act, or a page drawn anew, draws the document as it stands', async () => {
  const notWaiting = 'This document is not waiting for its date of service any more. Reload the page.';
  let answer = { status: 200, body: { results: [{ id: ID(60), outcome: 'refused', error: notWaiting }] } };
  const held = cardDoc({}, { reason: 'hold' });
  const view = cardView(() => answer, held);
  const box = () => view.card().querySelector('#needDate');
  box().value = '2026-10-14';
  view.page.onChange({ target: box() });
  const keep = view.card().getAttribute('data-keep');
  assert.match(keep || '', /^date-card-[0-9a-f-]{36}-\d+$/, 'the card is not marked for the page to keep');
  const ids = ['button', 'input'].flatMap(selector => view.card().querySelectorAll(selector)).map(el => el.getAttribute('id'));
  assert.ok(ids.length === 6 && ids.every(Boolean) && new Set(ids).size === ids.length, `a control the page cannot put the focus back on: ${ids}`);
  // its reading resumed (the hold released): a poll's read never reaches the card - the page holds itself while it is
  // shown (D643: app.js's own test, and the browser's CARDSTILL); a draw by the person's own act with the document as
  // drawn keeps it as it was, the date typed with it
  const resumed = cardDoc({ state: 'reading_date', state_label: 'Reading the date of service' }, { reason: null, suggested: null, found: [] });
  const drawn = view.page.cardPart(held);
  view.doc.slot.innerHTML = drawn;
  assert.equal(view.card()?.getAttribute('data-keep'), keep, 'the card was drawn as another the page would not keep');
  assert.equal(box().value, '', 'a draw put a date in the box (restated for the lead\'s D809 (1))');
  assert.equal(view.card().querySelector('[data-card="pick"][data-chosen="own"]')?.getAttribute('data-date'), '2026-10-14', 'the date typed was lost to the draw');
  assert.equal(drawless(view.page.cardPart(held)), drawless(drawn), 'a later draw drew the card otherwise');
  // a press - the person's date put back by its chip first (D809 (1)): the server's own answer, said whole in the card;
  // nothing read again
  view.page.onClick({ target: view.card().querySelector('[data-card="pick"][data-chosen="own"]') });
  view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
  await pause();
  assert.equal(view.card().querySelector('#needStatus').text, notWaiting);
  assert.deepEqual(view.refreshed, []);
  assert.deepEqual(view.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => checked(call.json.items)), [[{ id: ID(60), service_date: '2026-10-14', chosen: 'own', seen: held.date_read }]], 'what the card was drawn from not sent (R10A-2)');
  // a page drawn anew (no card in sight): the document as it stands, nothing of the earlier visit's
  view.doc.slot.innerHTML = '';
  assert.equal(roomless(view.page.cardPart(resumed)), '');  // (restated: D817 (A))
  assert.equal(view.page.state.cards.has(ID(60)), false);
  view.doc.slot.innerHTML = view.page.cardPart(held);
  assert.equal(box().value, '', 'an earlier visit\'s typing drawn on a page drawn anew (D799: nothing but the person\'s own)');
  assert.equal(view.card().querySelector('#needStatus').text, '', 'an earlier visit\'s words drawn on a page drawn anew');
  assert.notEqual(view.card().getAttribute('data-keep'), keep, 'drawn anew under the old mark: the page would keep the old card');
  // the person's own act, taken by the server: the page reads the document again and draws it as it now stands
  answer = { status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } };
  view.page.onClick({ target: view.card().querySelector('[data-card="pick"]') });  // D799: the person's own date first - the suggestion picked
  view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
  await pause();
  assert.deepEqual(view.refreshed, [ID(60)]);
  // (restated for the lead's D813 (3): no card, only the room the page keeps where it stood - so the coding page's Stop is
  // drawn away from where Code it stood)
  const after = view.page.cardPart(cardDoc({ state: 'processing' }, { source: 'person' }));
  assert.doesNotMatch(after, /data-date-card=/, 'the card kept after the person\'s own act');
  assert.match(after, /^<div class="bulk-room" data-room="[0-9a-f-]{36}" aria-hidden="true"><\/div>$/, 'no room kept where the card stood');
});

test('D629 (11) (static): no layout width comes from a text - every grid column can shrink to nothing, every text wraps, no word is cut short or left to a tooltip', () => {
  const css = fs.readFileSync(require.resolve('../../studio/static/studio/bulk.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
  const rules = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].map(([, selector, body]) => [selector.trim(), body]);
  assert.deepEqual(rules.filter(([, body]) => /white-space:\s*nowrap/.test(body)).map(([selector]) => selector), ['.bulk-sr'], 'a text that does not wrap');
  assert.deepEqual(rules.filter(([, body]) => /text-overflow|overflow:\s*hidden/.test(body)).map(([selector]) => selector), ['.bulk-sr'], 'a text cut short');
  const grids = rules.filter(([, body]) => /display:\s*grid/.test(body));
  assert.ok(grids.length >= 5);
  for (const [selector, body] of grids) {
    const columns = /grid-template-columns:\s*([^;]+)/.exec(body);
    assert.ok(columns, `${selector}: a grid with no columns of its own (its column takes the widest text as its minimum)`);
  }
  for (const [selector, body] of rules.filter(([, body]) => /grid-template-columns/.test(body))) {
    const tracks = /grid-template-columns:\s*([^;]+)/.exec(body)[1].trim().match(/minmax\([^)]*\)|[^\s]+/g);
    assert.ok(tracks.every(track => /^minmax\(0, /.test(track)), `${selector}: a column that cannot shrink (${tracks})`);
  }
  for (const selector of ['.bulk-view', '.bulk-card']) {
    assert.ok(rules.some(([name, body]) => name === selector && /overflow-wrap:\s*anywhere/.test(body)), `${selector}: its words do not wrap anywhere`);
  }
  assert.ok(rules.some(([name, body]) => name.includes('.bulk-view .button') && /white-space:\s*normal/.test(body)), 'a button\'s words do not wrap');
  const source = fs.readFileSync(require.resolve('../../studio/static/studio/bulk.js'), 'utf8');
  assert.deepEqual(source.match(/title="|'title'/g) || [], [], 'a word left to a tooltip');
});

// --- the owner's D636: 20 files a batch (the server's one setting), one batch at a time a person until it finishes ---

test('D636: choosing more files than a batch takes (the server\'s limit) takes none and says so before anything is sent - as many as it takes are taken, the view\'s words say the limit, and none is taken while it is not known', async () => {
  for (const limit of [20, 3]) {
    const { doc, reg, page } = liveView(path => (path === bulk.UPLOAD_URL ? { status: 201, body: { id: ID(1) } }
      : { status: 200, body: { ...listOf([]).body, limit } }));
    await page.renderView(doc.slot);
    page.chooseFiles(Array.from({ length: limit + 1 }, (_, i) => file(`n${i}.pdf`)));
    assert.deepEqual(page.state.ui.entries, [], `${limit}: files taken over the limit`);
    assert.equal(doc.slot.querySelector('#bulkStatus').text, `A batch takes at most ${limit} files: choose up to ${limit} now and upload the rest as the next batch.`);
    assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 0, 'a file was sent');
    assert.ok(doc.slot.text.includes(`Choose up to ${limit} PDF files.`) && doc.slot.text.includes(`up to ${limit} · up to 15 MB each`),
      `${limit}: the view does not say the files a batch takes`);
    page.chooseFiles(Array.from({ length: limit }, (_, i) => file(`m${i}.pdf`)));
    assert.equal(page.state.ui.entries.length, limit, 'as many as a batch takes were not taken');
  }
  // the limit not known (the view's read failed): nothing taken, said
  const unknown = liveView(() => ({ status: 503, body: { error: 'Service unavailable.' } }));
  await unknown.page.renderView(unknown.doc.slot);
  unknown.page.chooseFiles([file('a.pdf')]);
  assert.deepEqual(unknown.page.state.ui.entries, []);
  assert.equal(unknown.doc.slot.querySelector('#bulkStatus').text, bulk.LIMIT_UNKNOWN);
});

test('D636: while a batch of the person\'s is still read or coded, choosing and uploading are out of use, one fixed sentence in the status place says why - in use again once it has finished, a read changing nothing else (D626 (A))', async () => {
  const runningBatch = n => ({ batch: BATCH(n), since: '2026-12-04T21:00:00Z', files: 3, reading: 3, coding: 0, held: 0, total: 3,
    workspace: WORKSPACE, practice: 'Synthetic practice' });
  let running = runningBatch(95);
  const { doc, reg, page, timers } = liveView(path => (path === bulk.UPLOAD_URL ? { status: 201, body: { id: ID(1) } }
    : { status: 200, body: { ...listOf([]).body, running } }), { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  const input = doc.slot.querySelector('#bulkFiles');
  assert.equal(input.disabled, true, 'choosing files is in use while the batch runs');
  assert.equal(doc.slot.querySelector('#bulkNews').text, 'The next batch can be uploaded once yours is read and coded.');
  // R10-PAGE-4: no longer than the news sentences that fit their line at every font size (REFUTE-10's verifier)
  assert.ok(bulk.RUNNING_TEXT.length <= Math.max(...[bulk.LIST_OFFLINE, bulk.LIST_FAILED, bulk.OTHER_PRACTICE, bulk.OTHER_PRACTICE_BUSY].map(words => words.length)));
  page.chooseFiles([file('a.pdf')]);  // what a browser would not deliver: nothing taken
  page.onDrop({ target: { closest: () => true }, preventDefault() {}, dataTransfer: { files: [file('b.pdf')] } });
  assert.deepEqual(page.state.ui.entries, [], 'files taken while the batch runs');
  assert.ok(timers.length > 0, 'no read is due while the batch runs: the page would never learn it finished');
  // it finishes: the next read puts choosing back in use and takes the sentence away - nothing drawn, nothing moved
  const [before, writes] = [JSON.stringify(shape(doc.slot)), doc.writes.length];
  running = null;
  await page.refresh(true);
  assert.equal(input.disabled, false, 'choosing is out of use after the batch finished');
  assert.ok(doc.slot.querySelector('#bulkFiles') === input, 'the chooser was drawn again');
  assert.equal(doc.slot.querySelector('#bulkNews').text, '');
  assert.deepEqual([doc.writes.length - writes, JSON.stringify(shape(doc.slot)) === before], [0, true], 'a read drew or changed the page');
  // files chosen, then a batch of the person's runs (another tab): Upload out of use, said; nothing sent
  page.chooseFiles([file('c.pdf')]);
  page.state.ui.attested = true;
  running = runningBatch(97);
  const [shown, drawn] = [JSON.stringify(shape(doc.slot)), doc.writes.length];
  await page.refresh(true);
  assert.equal(doc.slot.querySelector('[data-bulk="upload"]').disabled, true, 'Upload in use while the batch runs');
  assert.equal(doc.slot.querySelector('#bulkNews').text, bulk.RUNNING_TEXT);
  assert.deepEqual([doc.writes.length - drawn, JSON.stringify(shape(doc.slot)) === shown], [0, true], 'a read drew or changed the page');
  await page.upload();
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 0, 'a file was sent while the batch runs');
});

test('D636: an upload refused because another batch of the person\'s runs stops in its words - each file says so - and the act\'s own read puts choosing and uploading out of use, the fixed sentence said', async () => {
  let running = null;
  const { doc, reg, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) {  // another tab started a batch meanwhile
      running = { batch: BATCH(96), since: '2026-12-04T21:05:00Z', files: 2, reading: 2, coding: 0, held: 0, total: 2, workspace: WORKSPACE, practice: 'Synthetic practice' };
      return { status: 409, body: { error: 'Your batch started 4 Dec 2026, 1:05 PM PST in Synthetic practice (2 files) is still being read or coded, so a new batch cannot start yet. Upload the next batch once it has finished.',
        details: { bulk: 'batch_running', batch: BATCH(96), since: '2026-12-04T21:05:00Z', workspace: WORKSPACE, practice: 'Synthetic practice', total: 2 } } };
    }
    return { status: 200, body: { ...listOf([]).body, running } };
  });
  await page.renderView(doc.slot);
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 1, 'the upload went on after the refusal');
  assert.ok(page.state.ui.entries.every(entry => entry.status === 'not_uploaded' && entry.why === bulk.STOP_WHY.batch_running));
  assert.equal(doc.slot.querySelector('[data-words="0"]').text, 'Not uploaded: another batch of yours is still being read and coded');
  assert.equal(doc.slot.querySelector('#bulkNews').text, bulk.RUNNING_TEXT);
  assert.equal(doc.slot.querySelector('[data-bulk="retry"]').disabled, true, 'Try again in use while the other batch runs');
});

// --- refutation 9 (the multi-lens workflow on 957d0915a) and the lead's D637: the page and the card ---------------------
// Each fails on 957d0915a. In real Chromium: the status place in sight at every viewport, short screens included
// (R9-PAGE-2), the card's date box typed into with the keyboard across a poll's redraw (R9-CARD-1), and the files not
// taken in sight (R9-PAGE-1) - tests/test_bulk_layout_browser.py.
test('R9-PAGE-1: the files not taken are named with why in a card of their own - kept through the upload until the person chooses again - and the status place never promises a list it does not draw', async () => {
  let n = 0;
  const { doc, page } = liveView(path => (path === bulk.UPLOAD_URL ? { status: 201, body: { id: ID(n += 1) } } : listOf([])));
  await page.renderView(doc.slot);
  page.chooseFiles([file('visit-1.pdf'), file('visit-2.pdf'), file('visit-3.pdf'), file('visit-4.docx'), file('visit-5.pdf', 0),
    file('visit-6-scan.pdf', bulk.MAX_BYTES + 10)]);
  const named = () => doc.slot.querySelectorAll('#bulkMissing li').map(li => li.text);
  // (the words written out: a tree without them fails on what it says, not on a missing name)
  const expected = ['visit-4.docx: Not a PDF: upload it on its own, with its date of service.',
    'visit-5.pdf: The file is empty.', 'visit-6-scan.pdf: Larger than 15 MB.'];
  assert.deepEqual(named(), expected, 'the files not taken are named nowhere');
  assert.equal(doc.slot.querySelector('#bulkMissingTitle')?.text, 'Not taken (3)');
  assert.equal(said(doc), '3 files were not taken: each is listed with why.');
  page.state.ui.attested = true;
  await page.upload();
  assert.deepEqual(named(), expected, 'the upload took them out of sight');
  assert.equal(said(doc), '3 files uploaded. 3 files were not taken: each is listed with why.');
  await page.refresh(true);
  assert.deepEqual(named(), expected, 'a read took them away');
  page.onClick({ target: doc.slot.querySelector('[data-bulk="clear"]') });  // the person chooses again
  assert.deepEqual(named(), []);
  // more files than a batch takes (the owner's D636): none taken, each named with why
  page.chooseFiles([...Array.from({ length: 21 }, (_, i) => file(`n${i}.pdf`)), file('x.docx')]);
  assert.deepEqual(page.state.ui.entries, []);
  assert.equal(named().length, 22);
  assert.ok(named().includes('n20.pdf: a batch takes at most 20 files'), named().slice(0, 3));
  assert.ok(named().includes('x.docx: Not a PDF: upload it on its own, with its date of service.'));
  assert.equal(said(doc), 'A batch takes at most 20 files: choose up to 20 now and upload the rest as the next batch.');
});

test('R9-PAGE-2 (static): no rule moves the act\'s outcome to the view\'s end - on a short screen the foot stays, on a narrow one too the dock (the act\'s outcome and the news), on one 300 px tall or less the act\'s outcome', () => {
  const css = fs.readFileSync(require.resolve('../../studio/static/studio/bulk.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
  assert.equal(/position:\s*static/.test(css), false, 'a rule takes the status place out of sight');
  const short = [...css.matchAll(/@media \(max-height: 480px\) and \(max-width: 640px\) \{([\s\S]*?)\n\}/g)].map(match => match[1]).join('');
  assert.match(short, /\.bulk-dock \{[^}]*position: sticky; bottom: 0;/, 'the dock is not kept at the screen\'s foot');
  const shortest = [...css.matchAll(/@media \(max-height: 300px\) \{([\s\S]*?)\n\}/g)].map(match => match[1]).join('');
  assert.match(shortest, /\.bulk-dock \.bulk-status \{[^}]*position: sticky; bottom: 0;/, 'the act\'s outcome is not kept at the screen\'s foot');
  assert.match(css, /\.bulk-foot \{ position: sticky; bottom: 0;/);
  // the dock the foot's last part: in the page's order nothing follows it, so it holds its place at every scroll
  const foot = dom(bulk.statusMarkup(bulk.freshUi()));
  assert.deepEqual(foot.all('.bulk-foot > .bulk-dock > p').map(p => p.attr('id')), ['bulkStatus', 'bulkNews']);
  assert.equal(foot.one('.bulk-foot').children.filter(child => typeof child !== 'string').at(-1).attr('class'), 'bulk-dock');
});

test('R9-PAGE-4: a file\'s Stop kept in use under the focus after a read found nothing left for it to stop asks the server, and says its answer - never lost unsaid', async () => {
  let rows = [reading(1)];
  const { doc, reg, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(1) } };
    if (path === bulk.DATES_URL) return { status: 200, body: { results: [{ id: ID(1), outcome: 'refused', error: NOTHING }] } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf(rows);
    return listOf([]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 1);
  const stop = doc.slot.querySelector('[data-bulk="stopfile"]');
  assert.equal(stop.disabled, false, 'control: the file is read, its Stop in use');
  doc.active = stop;  // the person's focus on it
  rows = [coded(1)];
  await page.refresh(true);  // a read finds it coded: the focused Stop stays in use (R7-PAGE-8)
  assert.equal(stop.disabled, false);
  page.onClick({ target: stop });
  await pause();
  assert.deepEqual(reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => call.json.items), [[{ id: ID(1), stop: true }]],
    'the press was lost: nothing sent');
  assert.equal(said(doc), `1.pdf: 1 could not be stopped: ${NOTHING}`);
});

test('R9-PAGE-5: the batch this tab kept, stopped from the going card, is offered no more - its files chosen again start a new batch', async () => {
  const store = tabStore();
  const session = () => ({ can_review: true, workspace: { id: WORKSPACE }, user: { id: PERSON_A1 } });
  let n = 0;
  const first = liveView(path => {
    if (path === bulk.UPLOAD_URL) { n += 1; return n === 1 ? { status: 201, body: { id: ID(1) } } : { status: 0, body: null }; }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1)]);
    return listOf([]);
  }, { store, session });
  await first.page.renderView(first.doc.slot);
  await uploaded(first.doc, first.page, 3);  // the 2nd file not sent (offline): the batch kept, 2 files pending
  const batch = first.page.state.ui.batch;
  assert.ok(store.get(keyOf(PERSON_A1)), 'control: the batch is kept to go on with');
  // the tab reloaded: the kept batch offered, and its Stop on the going card (the server's)
  const again = liveView(path => (path === bulk.DATES_URL ? { status: 200, body: { results: [{ id: ID(1), outcome: 'stopped' }] } }
    : going([], [{ batch, since: '2026-12-04T09:15:00Z', files: 1, reading: 1, coding: 0, held: 0, total: 1 }])), { store, session });
  await again.page.renderView(again.doc.slot);
  assert.ok(again.doc.slot.querySelector('.bulk-restored'), 'control: the kept batch is offered');
  const stop = again.doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${batch}"]`);
  assert.ok(stop, 'control: the going card offers its Stop');
  again.page.onClick({ target: stop });
  await pause();
  await pause();
  assert.equal(store.get(keyOf(PERSON_A1)), null, 'the batch the person stopped is still kept to go on with');
  assert.equal(again.doc.slot.querySelector('.bulk-restored'), null, 'the stopped batch is still offered');
});

test('R9-PAGE-6: a file the person stopped is said stopped in its row, never as if it waited for the date that codes it', () => {
  const words = date => bulk.entryWords({ id: ID(1), status: 'uploaded' }, new Map([[ID(1), bulk.readRow(row(1, { date }))]]));
  assert.equal(words({ reason: 'stopped' }), 'Stopped: open it to read it again or give its date');
  assert.equal(words({ reason: 'closed' }), 'Not coded: this practice is closed');
  assert.equal(words({ reason: 'unsure' }), 'Date of service needed: open it to give its date');
});

test('R9-PAGE-7: a file whose answer never came is found by its document\'s name once a read lists it - its words and its Stop its document\'s - and the files never sent after it say they were not sent', async () => {
  let n = 0;
  let rows = [];
  const { doc, timers, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) { n += 1; return n === 2 ? new Promise(() => {}) : { status: 201, body: { id: ID(n) } }; }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf(rows);
    return listOf([]);
  });
  await page.renderView(doc.slot);
  page.chooseFiles(['visit-1.pdf', 'visit-2.pdf', 'visit-3.pdf', 'visit-4.pdf'].map(name => file(name)));
  page.state.ui.attested = true;
  const sending = page.upload();
  for (let i = 0; i < 50 && n < 2; i += 1) await pause();
  timers.at(-1)();  // 3 minutes and no answer for visit-2.pdf
  await sending;
  const words = () => [0, 1, 2, 3].map(i => doc.slot.querySelector(`[data-words="${i}"]`).text);
  assert.deepEqual(words().slice(1), ['Not uploaded: no answer within 3 minutes, so it is not known',
    'Not uploaded: not sent: an earlier file had no answer in time', 'Not uploaded: not sent: an earlier file had no answer in time']);
  // two documents of the batch bear its name: neither is taken for it
  const named = (n2, title) => row(n2, { title, state: 'reading_date', state_label: 'Reading the date of service',
    date: { source: null, quote: null, page: null, reads: [], reason: null, found: [], suggested: null } });
  rows = [processing(1), named(2, 'visit-2'), named(3, 'visit-2')];
  await page.refresh(true);
  assert.equal(page.state.ui.entries[1].id, '', 'a document taken for the file by a name two bear');
  // one does: its document's state and Stop
  rows = [processing(1), named(2, 'visit-2')];
  await page.refresh(true);
  assert.equal(page.state.ui.entries[1].id, ID(2), 'the file\'s document, being read, is not found');
  assert.equal(doc.slot.querySelector('[data-words="1"]').text, 'Reading the date of service');
  assert.equal(doc.slot.querySelector('[data-bulk="stopfile"][data-index="1"]').disabled, false, 'its own Stop is not in use');
});

test('R9-CARD-2, restated for the lead\'s D652 (1): no Stop, Resume or Retry of the document page is beside the card, so none ends its keeping - drawn as the document stands once that changed (R10A-3), kept while it shows the document drawn', () => {
  const held = cardDoc({}, { reason: 'hold', again: false });
  const { page, doc, card } = cardView(() => ({ status: 200, body: { results: [] } }), held);
  assert.ok(card().text.includes(bulk.REASONS.hold), 'control: the held card');
  doc.slot.innerHTML = page.cardPart(held);  // a draw of the document as it stood: kept
  doc.slot.innerHTML = page.cardPart(cardDoc({}, { reason: 'stopped', again: true }));  // stopped elsewhere, then drawn
  assert.ok(card().text.includes(bulk.REASONS.stopped), 'the card still says the held file is read by itself');
  assert.ok(card().querySelector('#needAgain'), 'Read again is not offered');
  // the person in the card - not typing yet: a draw by their own act keeps it as drawn while it shows the document drawn
  // (R10A-3); no read that is not theirs reaches it (D643: app.js's test, the browser's CARDSTILL)
  doc.active = card().querySelector('#needDate');
  const under = page.cardPart(cardDoc({}, { reason: 'stopped', again: true }));
  doc.slot.innerHTML = under;
  doc.active = card().querySelector('#needDate');
  assert.equal(drawless(page.cardPart(cardDoc({}, { reason: 'stopped', again: true }))), drawless(under), 'the card was drawn anew under the person');
  // the person uses the card again: kept as drawn once more (R8A-1)
  const box = card().querySelector('#needDate');
  box.value = '2026-09-1';
  page.onChange({ target: box });
  const drawn = page.cardPart(cardDoc({}, { reason: 'stopped', again: true }));
  assert.equal(drawless(page.cardPart(cardDoc({}, { reason: 'stopped', again: true }))), drawless(drawn), 'a draw drew the card otherwise under the person\'s typing');
});

test('R9-CARD-3: a closed practice\'s waiting document offers Don\'t code it alone - no date to give, no Code it, no Read again', () => {
  for (const again of [false, true]) {  // (a server that still sent again: nothing is read there)
    const html = bulk.cardMarkup(cardDoc({}, { reason: 'closed', again }));
    const card = dom(html);
    assert.ok(card.text.includes('This practice is closed, so no coding can be started.'));
    assert.deepEqual(card.all('button').map(button => button.attr('id')), ['needSkip'], 'an act offered that is refused there');
    assert.equal(card.all('input').length, 0, 'a date box where no date is taken');
  }
});

test('R9-CARD-4, restated for the lead\'s D809: a card\'s act whose answer did not come in time reads the document again, as its words say - drawn anew, the card keeps what was typed (its first chip, its box empty) and said', async () => {
  const { page, doc, refreshed, timers, card } = cardView(() => new Promise(() => {}));
  const box = card().querySelector('#needDate');
  box.value = '2026-09-12';
  page.onChange({ target: box });
  const acting = page.cardAct(card(), 'code');
  await pause();
  timers.at(-1)();  // 45 s and no answer
  await acting;
  assert.equal(refreshed.length, 1, 'the document was not read again');
  doc.slot.innerHTML = page.cardPart(cardDoc({}, { again: true }));  // read again, still waiting: drawn anew
  assert.equal(card().querySelector('#needStatus').text, 'The server did not answer within 45 seconds, so whether it is coded is not known. It is read again: check it before you act again.');
  assert.equal(card().querySelector('#needDate').getAttribute('value'), '');
  assert.equal(card().querySelector('[data-card="pick"][data-chosen="own"]')?.getAttribute('data-date'), '2026-09-12');
});

test('R9-CARD-5: an automated account is drawn no card - a person confirms these dates', () => {
  const reg = registry(() => ({ status: 200, body: {} }));
  reg.part = () => {};
  const made = bulk.createBulk({ registry: reg, location: { hash: `#doc/${ID(60)}` }, screen: live.page().screen });
  made.start(null);
  // restated by repair 10 (R10-CARD-3): the session as the server gives it (customer.session_json: under user)
  reg.session = () => ({ can_review: true, user: { actor_kind: 'agent' }, workspace: { id: WORKSPACE } });
  assert.equal(roomless(made.cardPart(cardDoc())), '', 'the card drawn for an account whose every act is refused');  // (restated: D817 (A))
  reg.session = () => ({ can_review: true, user: { actor_kind: 'human' }, workspace: { id: WORKSPACE } });
  assert.match(made.cardPart(cardDoc()), /data-date-card=/, 'control: a person\'s card');
});

test('R9-CARD-6 (the card): a date corrected on the document since is never said its date of service beside the date panel\'s', () => {
  const doc = { id: ID(61), state: 'awaiting_answer', permissions: { can_review: true }, context: { service_date: '2026-09-14' },
    service_date_corrected: { date: '2026-09-15', by: 'Coder1', at: '2026-12-04T10:00:00Z' },
    date_read: { source: 'agreed', quote: 'DOS 09/14/2026', page: 1, reads: ['a', 'b'] } };
  assert.equal(dom(bulk.cardMarkup(doc)).text, 'Before its correction, the date of service was Sep 14, 2026, read from the note (two readings agreed): “DOS 09/14/2026”.');
  assert.equal(dom(bulk.cardMarkup({ ...doc, service_date_corrected: null })).text, 'Date of service: Sep 14, 2026, read from the note (two readings agreed): “DOS 09/14/2026”.');
});


// --- refutation 10 (the multi-lens workflow on 89699c9ab) and the lead's D643: D626's rule on the card -----------------
// While a "Needs your date" card is shown, nothing but the person's own act changes the document page or the card: app.js
// draws nothing on a read that is not the person's act (tests/frontend/app.test.cjs), and tells the card, which says
// what changed in its own fixed place. Each test fails on 89699c9ab; real Chromium sweeps every poll and answer path
// (tests/test_bulk_layout_browser.py, CARDSTILL).
const news = card => card.querySelector('#needNews')?.text;

test('R10-CARD-1: an answer that did not come in time ends nothing - its read is a poll\'s, the card kept as drawn under the typing, never drawn anew', async () => {
  const held = cardDoc({}, { reason: 'hold', again: false });
  const { page, doc, reg, timers, card } = cardView(() => new Promise(() => {}), held);
  const asked = [];
  reg.refresh = async options => { asked.push(options); };
  const box = card().querySelector('#needDate');
  box.value = '2026-11-14';
  page.onChange({ target: box });
  const acting = page.cardAct(card(), 'code');
  await pause();
  timers.at(-1)();  // 45 s and no answer
  await acting;
  assert.deepEqual(asked, [{ poll: true }], 'the late answer\'s read was not a poll\'s');
  // the person clicks into the box again and types; a later draw by their own act elsewhere keeps the card as drawn
  // while the document is (D643: no read that is not theirs reaches it), else draws it as it stands, the date typed kept
  doc.active = card().querySelector('#needDate');
  const drawn = page.cardPart(held);
  assert.match(drawn, /data-date-card=/);
  assert.equal(drawless(page.cardPart(held)), drawless(drawn), 'the card was drawn anew under the typing');
  const anew = page.cardPart(cardDoc({}, { reason: 'unsure' }));
  assert.notEqual(anew, drawn, 'a card kept that shows the document no more (R10A-3)');
  assert.match(anew, /id="needDate"[^>]* value=""/, 'a draw put a date in the box (restated for the lead\'s D809 (1))');
  assert.match(anew, /data-chosen="own" data-date="2026-11-14"/, 'the date typed was lost');
});

test('D643: a read that is not the person\'s act is said in the card\'s own place - what changed, the server not reached, a new build - and the card is never drawn anew by it', () => {
  const held = cardDoc({}, { reason: 'hold', again: false });
  const told = [];
  const reg = registry(() => ({ status: 200, body: {} }));
  reg.part = (part, newsOf) => told.push([part, newsOf]);
  reg.refresh = async () => {};
  const live_ = live.page();
  const made = bulk.createBulk({ registry: reg, location: { hash: `#doc/${ID(60)}` }, random: RANDOM, Form: FakeForm, setTimer: () => 1, clearTimer: () => {}, screen: live_.screen });
  made.start(null);
  assert.equal(told.length, 1);
  const [part, newsOf] = told[0];
  assert.equal(typeof newsOf, 'function', 'the card asked to be told no read');
  live_.slot.innerHTML = part(held);
  const card = () => live_.slot.querySelector('[data-date-card]');
  const before = card();
  assert.equal(news(card()), '');
  newsOf(held);
  assert.equal(news(card()), '', 'nothing changed: nothing said');
  newsOf(cardDoc({ state: 'reading_date' }, { reason: null }));
  assert.equal(news(card()), 'It has changed since this card was drawn: reload to see it.');
  newsOf(held);
  assert.equal(news(card()), '', 'back as drawn: the words go');
  newsOf(cardDoc({}, { reason: 'unsure', suggested: { date: '2026-09-16', quote: 'DOS 09/16/2026', page: 1, read: 'c' } }));
  assert.equal(news(card()), 'It has changed since this card was drawn: reload to see it.');
  newsOf(null, 'offline');
  assert.equal(news(card()), 'It has changed since this card was drawn: reload to see it.', 'a failed read erased what changed (R10A-1)');
  newsOf(held);
  newsOf(null, 'offline');
  assert.equal(news(card()), 'Whether it has changed could not be checked just now.');
  newsOf(held);
  assert.equal(news(card()), '', 'read again as drawn: the words go');
  newsOf(null, 'gone');
  assert.equal(news(card()), 'It has changed since this card was drawn: reload to see it.', 'a 404: the server answered (R10A-1)');
  newsOf(null, 'offline');
  assert.equal(news(card()), 'It has changed since this card was drawn: reload to see it.');
  newsOf(null, 'outdated');
  assert.equal(news(card()), 'CPT Studio was updated: reload the page.');
  newsOf(cardDoc({ id: ID(61) }), '');  // another document's read: not this card's
  assert.equal(news(card()), 'CPT Studio was updated: reload the page.');
  assert.ok(card() === before, 'a read drew the card anew');
});

test('R10A-2: a press sends what its card was drawn from, never what a read found since; refused as changed, the card is drawn as the document stands, with the date typed and the server\'s sentence', async () => {
  const drawn = cardDoc({}, { again: true });
  const changed = 'It changed since this card was drawn, so nothing was done. Check it again before you act.';
  const view = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'refused', reason: 'changed', error: changed }] } }), drawn);
  const box = view.card().querySelector('#needDate');
  box.value = '2026-10-14';
  view.page.onChange({ target: box });
  view.reg.news(cardDoc({}, { suggested: { date: '2026-09-16', quote: 'DOS 09/16/2026', page: 1, read: 'c' } }));  // a poll found another reading
  assert.equal(news(view.card()), 'It has changed since this card was drawn: reload to see it.');
  view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
  await pause();
  assert.deepEqual(view.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => checked(call.json.items)),
    [[{ id: ID(60), service_date: '2026-10-14', chosen: 'typed', seen: drawn.date_read }]]);
  assert.deepEqual(view.refreshed, [ID(60)], 'refused as changed: the document not read again (the person\'s own act)');
  // the page draws the document as it now stands: the card drawn anew from it, the date typed and the sentence with it
  const now = cardDoc({}, { suggested: { date: '2026-09-16', quote: 'DOS 09/16/2026', page: 1, read: 'c' } });
  view.doc.slot.innerHTML = view.page.cardPart(now);
  assert.match(view.card().text, /Sep 16, 2026/);
  assert.equal(view.card().querySelector('#needDate').getAttribute('value'), '', 'a draw put a date in the box (restated for the lead\'s D809 (1))');
  assert.equal(view.card().querySelector('[data-card="pick"][data-chosen="own"]')?.getAttribute('data-date'), '2026-10-14', 'the date typed was lost');
  assert.equal(view.card().querySelector('#needStatus').text, changed);
  // any other refusal keeps the card as it is, nothing read again
  const other = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'refused', error: 'Enter the date of service as a date (YYYY-MM-DD).' }] } }), drawn);
  other.page.onClick({ target: other.card().querySelector('[data-card="skip"]') });
  await pause();
  assert.deepEqual(other.refreshed, []);
});

test('R10A-3: a card is kept through a draw only while it shows the document drawn, so a press sends what it shows; a press refused as changed asks a read that draws whatever it reads', async () => {
  const drawn = cardDoc({}, { again: true });
  const changed = 'It changed since this card was drawn, so nothing was done. Check it again before you act.';
  const view = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'refused', reason: 'changed', error: changed }] } }), drawn);
  const asked = [];
  view.reg.refresh = async options => { asked.push(options); };
  const keep = view.card().getAttribute('data-keep');
  const box = view.card().querySelector('#needDate');
  box.value = '2026-10-14';
  view.page.onChange({ target: box });
  view.doc.active = box;  // typing in it when the page's own Stop is answered and the page drawn (the person's own act)
  const stopped = cardDoc({}, { reason: 'stopped', suggested: null });
  view.doc.slot.innerHTML = view.page.cardPart(stopped);
  assert.notEqual(view.card().getAttribute('data-keep'), keep, 'kept, it would show and send what the document is no more');
  assert.equal(view.card().querySelector('#needDate').getAttribute('value'), '', 'a draw put a date in the box (restated for the lead\'s D809 (1))');
  assert.equal(view.card().querySelector('[data-card="pick"][data-chosen="own"]')?.getAttribute('data-date'), '2026-10-14', 'the date typed was lost');
  view.page.onClick({ target: view.card().querySelector('[data-card="pick"][data-chosen="own"]') });  // one press puts it back
  view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
  await pause();
  assert.deepEqual(view.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => checked(call.json.items)),
    [[{ id: ID(60), service_date: '2026-10-14', chosen: 'own', seen: stopped.date_read }]]);
  assert.deepEqual(asked, [{ force: true }], 'refused as changed: a read that draws nothing if the page drew that document last');
});

test('R10-CARD-4: what a person typed is never carried into a later visit - a page drawn anew draws the document as it stands', () => {
  const { page, doc, card } = cardView(() => ({ status: 200, body: { results: [] } }), cardDoc({}, { reason: 'hold', again: false }));
  const box = card().querySelector('#needDate');
  box.value = '2026-11-14';
  page.onChange({ target: box });
  // the person leaves (the card not on the page) and opens the document again
  doc.slot.innerHTML = '';
  const again = cardDoc({}, { reason: 'unsure', suggested: { date: '2026-09-16', quote: 'DOS 09/16/2026', page: 1, read: 'c' } });
  doc.slot.innerHTML = page.cardPart(again);
  assert.equal(card().querySelector('#needDate').getAttribute('value'), '', 'an earlier visit\'s typing carried into a new one (D799: the box empty)');
  assert.equal(news(card()), '');
});

test('R10-PAGE-1 and R10-PAGE-2: files chosen or dropped while another batch of the person\'s runs are each named with why, and a press of Upload, Try again or Upload these again then is said - never lost', async () => {
  const runningBatch = { batch: BATCH(97), since: '2026-12-05T01:00:00Z', files: 3, reading: 3, coding: 0, held: 0, total: 3, workspace: WORKSPACE, practice: 'Synthetic practice' };
  let running = null;
  const { doc, reg, page } = liveView(path => (path === bulk.UPLOAD_URL ? { status: 201, body: { id: ID(1) } }
    : { status: 200, body: { ...listOf([]).body, running } }), { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  page.chooseFiles([file('a.pdf'), file('b.pdf')]);
  page.state.ui.attested = true;
  running = runningBatch;  // another tab started a batch: the next read says so
  await page.refresh(true);
  const upload = doc.slot.querySelector('[data-bulk="upload"]');
  await page.upload();  // kept in use under the focus, pressed
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 0);
  assert.equal(said(doc), bulk.RUNNING_TEXT, 'the press was lost unsaid');
  assert.ok(upload);
  // Choose other files, then files chosen (the input kept in use under the focus) or dropped while it runs
  page.onClick({ target: doc.slot.querySelector('[data-bulk="clear"]') });
  page.chooseFiles([file('c.pdf'), file('d.docx')]);
  assert.deepEqual(page.state.ui.entries, []);
  assert.deepEqual(doc.slot.querySelectorAll('#bulkMissing li').map(li => li.text),
    ['c.pdf: another batch of yours is still being read and coded', 'd.docx: another batch of yours is still being read and coded']);
  assert.equal(said(doc), '2 files were not taken: each is listed with why.');
  page.onDrop({ target: { closest: () => true }, preventDefault() {}, dataTransfer: { files: [file('e.pdf')] } });
  assert.deepEqual(doc.slot.querySelectorAll('#bulkMissing li').map(li => li.text), ['e.pdf: another batch of yours is still being read and coded']);
});

test('R10-PAGE-6: the page\'s own batch still read never stops its own files - Try again and a kept batch go on in it; another batch of the person\'s does', async () => {
  let n = 0;
  let running = null;
  const { doc, reg, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) { n += 1; return n === 2 ? { status: 429, body: null } : { status: 201, body: { id: ID(n) } }; }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1)]);
    return { status: 200, body: { ...listOf([]).body, running } };
  });
  await page.renderView(doc.slot);
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  page.state.ui.attested = true;
  running = null;
  const sending = page.upload();
  await sending;
  running = { batch: page.state.ui.batch, since: '2026-12-05T01:00:00Z', files: 1, reading: 1, coding: 0, held: 0, total: 1, workspace: WORKSPACE, practice: '' };
  await page.refresh(true);  // its own batch is the one that runs
  assert.equal(doc.slot.querySelector('[data-bulk="retry"]').disabled, false, 'the page\'s own batch put its own rest out of use');
  running = { ...running, batch: BATCH(98) };  // another batch of the person's runs
  await page.refresh(true);
  assert.equal(doc.slot.querySelector('[data-bulk="retry"]').disabled, true);
  running = { ...running, batch: page.state.ui.batch };
  await page.refresh(true);
  page.onClick({ target: doc.slot.querySelector('[data-bulk="retry"]') });
  await pause();
  await pause();
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 3, 'its rest was not sent in its own batch');
});

test('R10-PAGE-3: an act that takes away its own control leads the focus past a control out of use - Choose other files while another batch runs', async () => {
  const { doc, page } = liveView(path => (path === bulk.UPLOAD_URL ? { status: 201, body: { id: ID(1) } }
    : { status: 200, body: { ...listOf([]).body, running: { batch: BATCH(96), since: '2026-12-05T01:00:00Z', files: 1, reading: 1, coding: 0, held: 0, total: 1 } } }));
  await page.renderView(doc.slot);
  page.state.ui.running = null;  // chosen before the batch ran
  page.chooseFiles([file('1.pdf')]);
  await page.refresh(true);
  const clear = doc.slot.querySelector('[data-bulk="clear"]');
  doc.active = clear;
  // a browser gives no focus to a control out of use: its focus() leaves the focus where it was
  const proto = Object.getPrototypeOf(clear);
  const real = proto.focus;
  proto.focus = function focusInUse(options) { return this.disabled ? undefined : real.call(this, options); };
  try {
    page.onClick({ target: clear });
  } finally {
    proto.focus = real;
  }
  const input = doc.slot.querySelector('#bulkFiles');
  assert.equal(input.disabled, true, 'control: the chooser drawn out of use');
  assert.notEqual(doc.active?.attrs?.id, 'bulkFiles', 'the focus taken by a control out of use');
  assert.equal(doc.active?.attrs?.id, 'bulkChooseTitle', 'the focus left on the page\'s body');
});


// --- refutation 11 (the multi-lens workflow on 6a9d97326) and the lead's D652: three rules, each swept by a test -------
// (1) while a "Needs your date" card is shown the document page offers no other act (app.js draws no Stop, Resume or
// Retry beside it: tests/frontend/app.test.cjs), and a card's act in flight keeps the card out of use wherever the page
// draws it anew; (2) is the server's (tests/test_bulk_refute11.py); (3) a card drawn anew carries only what the person
// typed. Each test fails on 6a9d97326 (or on the files before its repair); real Chromium sweeps each rule
// (tests/test_bulk_layout_browser.py).

test('R11-CARD-1 (D652 (1)): a card\'s act in flight keeps the card out of use wherever the page draws it anew - a route away and back - its words with it; its answer is said there, and no second act is sent beside it', async () => {
  for (const [outcome, words, ends] of [['refused', 'Enter the date of service as a date (YYYY-MM-DD).', false],
    ['started', 'Confirmed: coding has started.', true]]) {
    const gate = later();
    const view = cardView(async () => { await gate.promise; return { status: 200, body: { results: [{ id: ID(60), outcome, ...(outcome === 'refused' ? { error: words } : {}) }] } }; });
    const box = view.card().querySelector('#needDate');
    box.value = '2026-11-14';
    view.page.onChange({ target: box });
    view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });  // its answer slow
    await pause();
    // the person leaves the document's page and comes back while it is in flight: the page draws the document anew
    view.doc.slot.innerHTML = '';
    view.doc.slot.innerHTML = view.page.cardPart(cardDoc({}, { again: true }));
    const controls = () => ['button', 'input'].flatMap(selector => view.card().querySelectorAll(selector));
    assert.ok(controls().every(el => el.disabled), `${outcome}: the card drawn anew had a control in use while its act went`);
    assert.equal(view.card().querySelector('#needStatus').text, bulk.ACTS.code.sending, `${outcome}: the act's words were lost`);
    view.page.onClick({ target: view.card().querySelector('[data-card="skip"]') });  // a press anyway: a control out of use
    assert.equal(await view.page.cardAct(view.card(), 'skip'), undefined, 'a second act was taken while the first went');
    gate.resolve();
    await pause();
    await pause();
    assert.equal(view.reg.calls.filter(call => call.path === bulk.DATES_URL).length, 1, `${outcome}: a second act was sent beside the first`);
    assert.equal(view.card().querySelector('#needStatus').text, words, `${outcome}: its answer was not said in the card drawn anew`);
    assert.ok(controls().every(el => !el.disabled), `${outcome}: the card drawn anew stayed out of use after its answer`);
    assert.deepEqual(view.refreshed, ends ? [ID(60)] : [], `${outcome}: the page did not draw the document as it now stands`);
    if (ends) {  // the page draws the document as it now stands: a card drawn anew from it starts afresh
      view.doc.slot.innerHTML = view.page.cardPart(cardDoc({}, { again: true }));
      assert.ok(controls().every(el => !el.disabled));
      assert.equal(view.card().querySelector('#needStatus').text, words);
    }
  }
});

test('R11S-2 (D652 (3)): a card drawn anew carries only what the person typed or picked - never the reading\'s date its box was filled with - so the next press sends what the card shows', async () => {
  const changed = 'It changed since this card was drawn, so nothing was done. Check it again before you act.';
  const now = cardDoc({}, { again: true, suggested: { date: '2026-09-16', quote: 'DOS 09/16/2026', page: 1, read: 'c' } });
  const refusedThenStarted = () => {
    let n = 0;
    return () => { n += 1; return { status: 200, body: { results: [n === 1 ? { id: ID(60), outcome: 'refused', reason: 'changed', error: changed } : { id: ID(60), outcome: 'started' }] } }; };
  };
  for (const kind of ['code', 'skip', 'again']) {
    const view = cardView(refusedThenStarted());
    assert.equal(view.card().querySelector('#needDate').getAttribute('value'), '', 'control: the box empty (D799)');
    view.page.onClick({ target: view.card().querySelector(`[data-card="${kind}"]`) });  // nothing typed
    await pause();
    view.doc.slot.innerHTML = view.page.cardPart(now);  // the page draws the document as it now stands
    assert.match(view.card().text, /Sep 16, 2026/);
    assert.equal(view.card().querySelector('#needDate').getAttribute('value'), '', `${kind}: a date the person never typed or picked in the card drawn anew`);
    view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
    await pause();
    assert.deepEqual(view.reg.calls.filter(call => call.path === bulk.DATES_URL).flatMap(call => checked(call.json.items))
      .filter(item => 'service_date' in item), [], `${kind}: a press sent a date the card does not show as the person's`);
  }
  // a date typed is the person's own: carried into the card drawn anew as its first chip, never into its box; a reading's
  // date picked is the read's it was drawn from, never carried (restated for the lead's D809 (1), (3))
  for (const [how, date] of [['typed', '2026-10-14'], ['picked', '2026-07-11']]) {
    const view = cardView(refusedThenStarted());
    if (how === 'typed') {
      const box = view.card().querySelector('#needDate');
      box.value = date;
      view.page.onChange({ target: box });
    } else view.page.onClick({ target: view.card().querySelector(`[data-card="pick"][data-date="${date}"]`) });
    view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
    await pause();
    view.doc.slot.innerHTML = view.page.cardPart(now);
    assert.equal(view.card().querySelector('#needDate').getAttribute('value'), '', `the date ${how} put in the box drawn anew`);
    assert.equal(view.card().querySelector('[data-card="pick"][data-chosen="own"]')?.getAttribute('data-date') ?? null, how === 'typed' ? date : null,
      how === 'typed' ? 'the date typed was lost' : 'a pick carried as the person\'s own date');
  }
  // a reading the person stopped is filled in with nothing (R7-MONEY-1): nothing carried there either
  const view = cardView(refusedThenStarted());
  view.page.onClick({ target: view.card().querySelector('[data-card="skip"]') });
  await pause();
  view.doc.slot.innerHTML = view.page.cardPart(cardDoc({}, { reason: 'stopped', again: true }));
  assert.equal(view.card().querySelector('#needDate').getAttribute('value'), '', 'a stopped reading\'s card filled with the old suggestion');
});

test('R10-CARD-5, restated for the held file\'s turn (R12-PAGE-1, R12-PAGE-4): a file held for a paused reading is said held in its row and its card - read again in its turn once reading resumes, coded if its date is settled', () => {
  const words = date => bulk.entryWords({ id: ID(1), status: 'uploaded' }, new Map([[ID(1), bulk.readRow(row(1, { date }))]]));
  assert.equal(words({ reason: 'hold' }), 'Held: read again in its turn once reading resumes, coded if settled');
  const { card } = cardView(() => ({ status: 200, body: { results: [] } }), cardDoc({}, { reason: 'hold', again: false }));
  assert.ok(card().text.includes('This date is read again by itself in its turn once reading dates resumes, and coding starts if the readings settle it; you can give it now, or choose not to code the file.'), card().text);
});

test('R11-PAGE-2: files chosen while another batch of the person\'s runs, the focus on the chooser - drawn again out of use - lead it on to the part\'s heading, never the page\'s body', async () => {
  let running = null;
  const { doc, page } = liveView(path => (path === bulk.UPLOAD_URL ? { status: 201, body: { id: ID(1) } }
    : { status: 200, body: { ...listOf([]).body, running } }));
  await page.renderView(doc.slot);
  const input = doc.slot.querySelector('#bulkFiles');
  doc.active = input;  // the keyboard on the chooser, or its dialog open
  running = { batch: BATCH(95), since: '2026-12-08T01:00:00Z', files: 1, reading: 1, coding: 0, held: 0, total: 1, workspace: WORKSPACE, practice: '' };
  await page.refresh(true);  // another batch of the person's runs: the chooser kept in use under the focus (R7-PAGE-8)
  assert.equal(input.disabled, false, 'control: kept in use under the focus');
  // a browser gives no focus to a control out of use: its focus() leaves the focus where it was
  const proto = Object.getPrototypeOf(input);
  const real = proto.focus;
  proto.focus = function focusInUse(options) { return this.disabled ? undefined : real.call(this, options); };
  try {
    page.chooseFiles([file('visit-1.pdf'), file('visit-2.pdf')]);
  } finally {
    proto.focus = real;
  }
  assert.equal(doc.slot.querySelector('#bulkFiles').disabled, true, 'control: the chooser drawn again out of use');
  assert.deepEqual(doc.slot.querySelectorAll('#bulkMissing li').map(li => li.text).length, 2, 'control: the files named with why');
  assert.equal(doc.active?.isConnected, true, 'the focus left on an element no longer on the page (the page\'s body)');
  assert.equal(doc.active?.attrs?.id, 'bulkChooseTitle');
});

test('R11-PAGE-3: a kept batch, or the page\'s own batch\'s rest, waiting while another batch of the person\'s runs is said so - never "the next batch", never told to choose files it cannot - and a new batch is still "the next batch"', async () => {
  const OWN_WAIT = 'This batch goes on once your other batch is read and coded.';  // written out: a tree without it fails on what it says
  assert.ok(OWN_WAIT.length <= bulk.RUNNING_TEXT.length, 'a sentence longer than the news line\'s others (R10-PAGE-4)');
  const record = { files: new Map([['h1', { status: 'uploaded' }], ['h2', { status: 'pending' }], ['h3', { status: 'pending' }]]) };
  assert.equal(bulk.restoredText(record), 'An upload of 3 files stopped before every file was sent: 1 was uploaded. Choose the same files again to go on with it once no other batch of yours is being read or coded: the files already uploaded are not sent again.');
  // the page's own batch: its rest not uploaded (nginx's 429), then another batch of the person's runs
  let n = 0;
  let running = null;
  const other = { batch: BATCH(94), since: '2026-12-08T01:00:00Z', files: 1, reading: 1, coding: 0, held: 0, total: 1, workspace: WORKSPACE, practice: '' };
  const { doc, reg, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) { n += 1; return n === 2 ? { status: 429, body: null } : { status: 201, body: { id: ID(n) } }; }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1)]);
    return { status: 200, body: { ...listOf([]).body, running } };
  });
  await page.renderView(doc.slot);
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  running = other;
  await page.refresh(true);
  assert.equal(doc.slot.querySelector('#bulkNews').text, OWN_WAIT);
  await page.retry();  // Try again kept in use under the focus, pressed
  assert.equal(said(doc), OWN_WAIT, 'the page\'s own files were named the next batch');
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 2);
  // a batch this tab kept: the same, from its first draw
  const store = tabStore();
  const session = () => ({ can_review: true, workspace: { id: WORKSPACE }, user: { id: PERSON_A1 } });
  store.set(keyOf(PERSON_A1), JSON.stringify({ v: 1, user: PERSON_A1, practice: WORKSPACE, batch: BATCH(93), at: Date.now(),
    files: [{ h: '00000000000001', key: ID(91), status: 'uploaded', id: ID(1), insurance: 'unknown' },
      { h: '00000000000002', key: ID(92), status: 'pending', id: '', insurance: 'unknown' }] }));
  const kept = liveView(() => ({ status: 200, body: { ...listOf([]).body, running: other } }), { store, session });
  await kept.page.renderView(kept.doc.slot);
  assert.ok(kept.doc.slot.querySelector('.bulk-restored'), 'control: the kept batch offered');
  assert.equal(kept.doc.slot.querySelector('#bulkFiles').disabled, true, 'control: the chooser out of use');
  assert.equal(kept.doc.slot.querySelector('#bulkNews').text, OWN_WAIT);
  // a new batch's files chosen while another runs: the next batch
  const fresh = liveView(() => ({ status: 200, body: { ...listOf([]).body, running: other } }));
  await fresh.page.renderView(fresh.doc.slot);
  assert.equal(fresh.doc.slot.querySelector('#bulkNews').text, bulk.RUNNING_TEXT);
});

test('R11-CARD-2 and R11-PAGE-4 (static): every room a read writes in is counted in lines, never in em, so it grows with the text; the drop zone out of use keeps its look at rest under the pointer and a drag', () => {
  const css = fs.readFileSync(require.resolve('../../studio/static/studio/bulk.css'), 'utf8');
  assert.deepEqual(css.match(/min-height:\s*[\d.]+em\b/g) || [], [], 'a room counted in em: Chrome\'s minimum font size outgrows it');
  assert.ok((css.match(/min-height:\s*\d+lh\b/g) || []).length >= 18, 'control: the rooms are there, in lines');
  const rule = /\.bulk-drop:has\(input:disabled\)\s*\{([^}]*)\}/.exec(css)?.[1] || '';
  assert.match(rule, /border-color:\s*var\(--edge, #b8c0b3\)/, 'out of use, it lights up under the pointer (styles.css .drop-zone:hover)');
  assert.match(rule, /background:\s*var\(--paper, #fff\)/, 'out of use, it takes the drop-here look (styles.css .drop-zone.dragover)');
});

test('R11A-1 (my own attack, R11-CARD-1\'s class): a card\'s answer that lands while the person is on another document\'s page reads nothing - that page is not its to draw - and the card is drawn as its document stands when they come back', async () => {
  for (const [outcome, late] of [['started', false], ['refused', true]]) {
    const gate = later();
    const view = cardView(async () => { await gate.promise; return { status: 200, body: { results: [{ id: ID(60), outcome }] } }; });
    const asked = [];
    view.reg.refresh = async options => { asked.push(options); };
    const box = view.card().querySelector('#needDate');
    box.value = '2026-11-14';
    view.page.onChange({ target: box });
    view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });  // A's Code it, its answer slow
    await pause();
    // the person opens another waiting document (B) and types in its card
    const other = cardDoc({ id: ID(61) }, { again: true });
    view.doc.slot.innerHTML = view.page.cardPart(other);
    const typing = view.doc.slot.querySelector(`[data-date-card="${ID(61)}"] #needDate`);
    view.doc.active = typing;
    if (late) view.timers.at(-1)(); else gate.resolve();  // A's answer: in time, or not within 45 s
    await pause();
    await pause();
    assert.deepEqual(asked, [], `${outcome}: A's answer read the page - B's - again, drawing it under the typing`);
    assert.equal(view.doc.active, typing, 'the focus left B\'s date box');
    // back on A: drawn as it now stands, nothing of B carried
    view.doc.slot.innerHTML = '';
    view.doc.slot.innerHTML = view.page.cardPart(cardDoc({}, { again: true }));
    if (!late) assert.equal(view.card().querySelector('#needStatus').text, '', 'A\'s card kept from before');
  }
});

// --- refutation 12 (the multi-lens workflow on 170cbfaf8, main's release 4.2 merged in): the card's act across a route,
// its late words' room, the held words, and the page's own batch told "the next batch" when nothing of it can go on.
// Each fails on 170cbfaf8 (bulk.js's blob 29aa14533c1d).

test('R12-CARD-2, restated for the lead\'s D809: a card drawn anew while its Code it goes - a route away and back - shows the date being sent, the person\'s own; a failed answer puts it in use with an empty box, the person\'s date its first chip - one press puts it back, and the next press sends it', async () => {
  for (const end of ['offline', 'refused', 'failed503', 'late']) {
    const gate = later();
    let n = 0;
    const view = cardView(async () => {
      n += 1;
      if (n === 1) {
        await gate.promise;
        if (end === 'offline') throw new TypeError('Failed to fetch');
        if (end === 'refused') return { status: 200, body: { results: [{ id: ID(60), outcome: 'refused', error: 'Uploads, and retries of documents not yet charged, are paused.', billing: 'bill_overdue' }] } };
        return { status: 503, body: { error: 'The service is not available just now.' } };
      }
      return { status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } };
    }, cardDoc());
    const box = () => view.card().querySelector('#needDate');
    assert.equal(box().getAttribute('value'), '', 'control: the box empty (D799)');
    box().value = '2026-11-14';  // the person's own date
    view.page.onChange({ target: box() });
    view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
    await pause();
    view.doc.slot.innerHTML = '';  // the person leaves the document's page and comes back while it is sent
    view.doc.slot.innerHTML = view.page.cardPart(cardDoc());
    assert.equal(box().getAttribute('value'), '11/14/2026', `${end}: the card drawn anew showed another date than the one being sent`);
    assert.ok(['button', 'input'].flatMap(selector => view.card().querySelectorAll(selector)).every(el => el.disabled), 'control: out of use while it goes');
    if (end === 'late') view.timers.at(-1)(); else gate.resolve();
    await pause();
    await pause();
    assert.equal(box().value, '', `${end}: the card drawn anew put in use with a date in its box (D809 (1))`);
    assert.equal(view.card().querySelector('[data-card="pick"][data-chosen="own"]')?.getAttribute('data-date'), '2026-11-14', `${end}: the person's date was dropped once the press failed`);
    assert.ok(['button', 'input'].flatMap(selector => view.card().querySelectorAll(selector)).every(el => !el.disabled), 'control: in use again');
    view.page.onClick({ target: view.card().querySelector('[data-card="pick"][data-chosen="own"]') });  // one press puts it back
    view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });  // the press the page invites
    await pause();
    assert.equal(lastSent(view.reg)[0].service_date, '2026-11-14', `${end}: the next press sent the suggestion as the person's choice`);
  }
});

test('R12-CARD-2, restated for the lead\'s D799: a card drawn anew while its act goes, from a document changed meanwhile, shows the date being sent while it goes - and once it failed, the person\'s own date, never the card\'s new suggestion; refused as changed, the date typed is carried into the card drawn anew', async () => {
  const now = cardDoc({}, { suggested: { date: '2026-09-16', quote: 'DOS 09/16/2026', page: 1, read: 'c' } });
  // the suggestion picked and sent; the document's suggestion changed meanwhile
  const gate = later();
  const view = cardView(async () => { await gate.promise; throw new TypeError('Failed to fetch'); }, cardDoc());
  const box = () => view.card().querySelector('#needDate');
  view.page.onClick({ target: view.card().querySelector('[data-card="pick"]') });  // (D799: the person's pick)
  view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
  await pause();
  assert.deepEqual(lastSent(view.reg), [{ id: ID(60), service_date: '2026-09-12', chosen: 'suggested', seen: cardDoc().date_read }]);
  view.doc.slot.innerHTML = '';
  view.doc.slot.innerHTML = view.page.cardPart(now);
  assert.equal(box().getAttribute('value'), '09/12/2026', 'the card drawn anew showed another date than the one being sent');
  gate.resolve();
  await pause();
  await pause();
  // (restated for the lead's D809 (1), (3): its box empty - never the card's new suggestion, nor a pick of a read it no
  // longer shows)
  assert.equal(box().value, '', 'the card drawn anew put in use with a date in its box');
  // typed, then refused as changed after a route: the date typed carried into the card the page draws as it now stands
  const changed = 'It changed since this card was drawn, so nothing was done. Check it again before you act.';
  const held = later();
  const typed = cardView(async () => { await held.promise; return { status: 200, body: { results: [{ id: ID(60), outcome: 'refused', reason: 'changed', error: changed }] } }; }, cardDoc());
  const typedBox = () => typed.card().querySelector('#needDate');
  typedBox().value = '2026-11-14';
  typed.page.onChange({ target: typedBox() });
  typed.page.onClick({ target: typed.card().querySelector('[data-card="code"]') });
  await pause();
  typed.doc.slot.innerHTML = '';
  typed.doc.slot.innerHTML = typed.page.cardPart(cardDoc());
  held.resolve();
  await pause();
  await pause();
  typed.doc.slot.innerHTML = typed.page.cardPart(now);  // the page draws the document as it now stands (the person's act)
  assert.equal(typedBox().getAttribute('value'), '', 'a draw put a date in the box (D809 (1))');
  assert.equal(typed.card().querySelector('[data-card="pick"][data-chosen="own"]')?.getAttribute('data-date'), '2026-11-14', 'the date typed was dropped from the card drawn anew');
  assert.equal(typed.card().querySelector('#needStatus').text, changed);
});

test('R12-CARD-3 (D643): a card drawn anew while its act goes keeps the room its late words take - given at the press - so the late answer writes words into a room that does not grow', async () => {
  const gate = later();
  const view = cardView(async () => { await gate.promise; return { status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }; }, cardDoc());
  view.page.onClick({ target: view.card().querySelector('[data-card="pick"]') });  // D799: the person's own date first - the suggestion picked
  view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
  await pause();
  assert.notEqual(view.card().querySelector('#needStatus').getAttribute('data-wait'), null, 'control: the pressed card has the room');
  view.doc.slot.innerHTML = '';
  view.doc.slot.innerHTML = view.page.cardPart(cardDoc());
  assert.notEqual(view.card().querySelector('#needStatus').getAttribute('data-wait'), null, 'the card drawn anew lost the room its late words take');
  view.timers.at(-1)();  // no answer within 45 s
  await pause();
  assert.match(view.card().querySelector('#needStatus').text, /within 45 seconds/);
  // a card at rest (no act going) is drawn with no such room
  const rest = cardView(() => ({ status: 200, body: { results: [] } }), cardDoc());
  assert.equal(rest.card().querySelector('#needStatus').getAttribute('data-wait'), null);
});

test('R12-PAGE-1 and R12-PAGE-4: a held file\'s words, in its row and on its card, are true of every held file - read again in its turn once reading resumes, coded if its date is settled - and its row\'s words are no longer than they were before repair 11 (3 lines at the Large font size)', () => {
  const words = date => bulk.entryWords({ id: ID(1), status: 'uploaded' }, new Map([[ID(1), bulk.readRow(row(1, { date }))]]));
  const ROW = 'Held: read again in its turn once reading resumes, coded if settled';  // written out
  assert.equal(words({ reason: 'hold' }), ROW);
  assert.ok(ROW.length <= 'Held: read again when reading resumes, coded if its date is settled'.length, 'longer than 6a9d97326\'s words, which fit everywhere');
  assert.ok(!/no other batch/.test(ROW), 'a wait that a file taken over from its card does not have');
  const { card } = cardView(() => ({ status: 200, body: { results: [] } }), cardDoc({}, { reason: 'hold', again: false }));
  assert.ok(card().text.includes('This date is read again by itself in its turn once reading dates resumes, and coding starts if the readings settle it; you can give it now, or choose not to code the file.'), card().text);
  assert.ok(!/no other batch/.test(card().text));
});

test('R12-PAGE-3: the page\'s own batch with nothing of it left to go on - every file uploaded, stopped by its person, full, its practice closed - is "the next batch" while another batch of the person\'s runs; only a batch that can go on is told it goes on', async () => {
  const other = { batch: BATCH(94), since: '2026-12-08T01:00:00Z', files: 1, reading: 1, coding: 0, held: 0, total: 1, workspace: WORKSPACE, practice: '' };
  const cases = { done: [201, 201, 201], stopped: [201, 201, 201], full: [201, 201, 'batch_full'], closed: [201, 201, 'closed'], rest: [201, 201, 429] };
  for (const [name, answers] of Object.entries(cases)) {
    let n = 0;
    let running = null;
    const { doc, page } = liveView(path => {
      if (path === bulk.UPLOAD_URL) {
        const answer = answers[n++];
        if (answer === 'batch_full') return { status: 409, body: { error: 'A batch takes at most 2 files. Upload the rest as the next batch, once this one has finished.', details: { bulk: 'batch_full' } } };
        if (answer === 'closed') return { status: 400, body: { error: 'This practice is closed, so no new document can be added. Its documents can still be read.', details: { bulk: 'closed' } } };
        return answer === 429 ? { status: 429, body: null } : { status: 201, body: { id: ID(n) } };
      }
      if (path === bulk.DATES_URL) return { status: 200, body: { results: [{ batch: page.state.ui.batch, outcome: 'refused', reason: 'nothing_to_stop', error: 'Nothing of this batch was being read or coded, and it takes no more files.' }] } };
      if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([processing(1), processing(2)]);
      return { status: 200, body: { ...listOf([]).body, running } };
    });
    await page.renderView(doc.slot);
    page.chooseFiles([file('1.pdf'), file('2.pdf'), file('3.pdf')]);
    page.state.ui.attested = true;
    await page.upload();
    if (name === 'stopped') await page.stopReads();
    running = other;  // another tab starts another batch of the person's
    await page.refresh(true);
    const expected = name === 'rest' ? bulk.OWN_WAIT_TEXT : bulk.RUNNING_TEXT;
    assert.equal(doc.slot.querySelector('#bulkNews').text, expected, `${name}: told the batch goes on`);
  }
});

test('R12S-3 and R12-PAGE-2: a batch\'s Stop that did not reach every file still read or coded says so beside what it stopped - the server\'s own sentence, never "nothing is running"', async () => {
  const more = 'One more of its files is still being read or coded, at a person\'s request on its own page: stop it there.';
  const fresh = new Map([[ID(1), { outcome: 'stopped', text: 'Stopped.' }]]);
  const body = { results: [{ id: ID(1), outcome: 'stopped' }, { batch: BATCH(1), outcome: 'refused', reason: 'own_work', error: more }] };
  assert.equal(bulk.outcomeText('stop', fresh, body), `1 stopped. ${more}`);
  // reaching none: the server's sentence alone
  const none = 'Nothing of this batch was stopped, and it takes no more files. 2 of its files are still being read or coded, at a person\'s request on their own pages: stop each there.';
  assert.equal(bulk.outcomeText('stop', new Map(), { results: [{ batch: BATCH(1), outcome: 'refused', reason: 'own_work', error: none }] }), none);
});

// --- refutation 13 (the multi-lens workflow on f07b41dc8, repair 12's head) and the lead's direction for repair 13 -----
// R13-CARD-1, the fourth round in a row to find the card changed under the person's typing (R10, R11-CARD-1, R12-CARD-1,
// and now the card's own act: its controls back in use when its POST was answered, then its own read drew the card anew
// under the keys - 11/14/2026 typed, a correction's '2' and '4' landing across that read, 2026-04-02 sent as the
// person's). D637 enforced at one place, where the page applies its reads (app.js loadDocument): while a card is shown
// and any of its controls is in use, no read draws the page - the card's own act's neither - and the card is told what
// changed (its news line); the card's act keeps its controls out of use until its own read has drawn it anew, or ACT_MS
// has passed (in use then, its news saying to reload). ONE test enumerates every path that can draw the card and types in
// its box as each lands: the real app.js and the real bulk.js on one live page (tests/frontend/live_dom.cjs).

const A = ID(70);
const C = ID(71);
const TYPED = '2026-11-14';  // the person's own date over the suggestion
const MID = '2026-11-02';  // then a correction of the day begun: its first key ('2'), as Chromium's date box holds it
const DONE = '2026-11-24';  // ... and its second ('4'): the date the person means
const CHANGED_WORDS = 'It changed since this card was drawn, so nothing was done. Check it again before you act.';
const NOT_WAITING_WORDS = 'This document is not waiting for its date of service any more. Reload the page.';
const SUGGESTED = { date: '2026-09-12', quote: 'Seen in clinic 09/12/2026', page: 1, read: 'c', why: 'The visit line names it.' };

// a document as GET /api/encounters/<id> serves it (customer.encounter_json): waiting for its date unless said
function served(id, { state = 'needs_date', read = {}, progress = {}, ...rest } = {}) {
  return { id, title: `Synthetic note ${id.slice(-2)}`, created_at: '2026-12-08T07:39:47Z', updated_at: '2026-12-08T07:39:47Z',
    state, state_label: state === 'needs_date' ? 'Date of service needed' : state === 'reading_date' ? 'Reading the date of service' : 'Processing',
    permissions: { can_review: true },
    document: { name: 'note.pdf', media_type: 'application/pdf', size: 1391, kind: 'upload', original_url: `/api/encounters/${id}/original`,
      view_url: `/api/encounters/${id}/original?view=1`, view_media_type: 'application/pdf', converted: false, view_conversion: null },
    context: { service_date: null, insurance: 'medicare' },
    progress: { phase: 'earlier', busy: false, started_at: null, finished_at: null, server_time: '2026-12-08T07:39:47Z',
      message: 'The date of service could not be read from this note for certain.', can_stop: false, can_resume: false,
      can_retry: false, error: null, ...progress },
    round: null, codes: [], diagnoses: [], questions: [], answers: [], notes: [],
    readiness: { draft: false, approved: false, blockers: ['The date of service must be confirmed first.'] }, reports: [],
    activity: [{ at: '2026-12-08T07:39:47Z', text: 'Uploaded by Coder1.' }], service_date_corrected: null,
    date_read: { source: null, quote: null, page: null, reads: [], reason: 'unsure', again: false, checking: false,
      found: [{ date: '2026-07-11', quote: 'Visit 07/11/2026', read: 'a' }], suggested: SUGGESTED, ...read },
    can_correct_date: false, ...rest };
}
const HELD = { reason: 'hold', suggested: null, found: [] };
const BUSY = { phase: 'queued', busy: true, can_stop: true, message: 'Held for a paused reading.' };
const heldDoc = () => served(A, { read: HELD, progress: BUSY });  // the page polls it (busy)
const readingDoc = () => served(A, { state: 'reading_date', read: { ...HELD, reason: null }, progress: BUSY });
const codingDoc = date => served(A, { state: 'processing', context: { service_date: date, insurance: 'medicare' },
  read: { source: 'person', reason: null, found: [], suggested: null }, progress: { ...BUSY, message: 'Coding.' } });

// The page: the real app.js (its reads, its draws, its registry) and the real bulk.js (the card) on one live page;
// every request answered by ``h.answer`` - or held while a gate the test opened matches it
async function withCardPage(t, doc, fn) {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  const saved = { document: global.document, fetch: global.fetch, location: global.location, window: global.window };
  const kept = ['doc', 'session', 'sessionReadAt', 'route', 'routeSerial', 'docKey', 'viewerKey', 'reads', 'poll', 'outdated',
    'leaving', 'ack', 'reconnecting', 'exporting', 'making', 'made', 'madeRead', 'saving', 'rereading', 'early'];
  const before = Object.fromEntries(kept.map(key => [key, app.state[key]]));
  const lists = { parts: [...app.state.parts], partNews: [...app.state.partNews], partBefore: [...(app.state.partBefore || [])], views: new Map(app.state.views) };
  const page = live.page();
  page.root.innerHTML = '<main id="main"></main>';
  const fakes = new Map();
  const fake = () => ({ textContent: '', hidden: false, value: '', open: false, dataset: {}, style: {},
    classList: { add() {}, remove() {}, toggle() {}, contains: () => false }, setAttribute() {}, removeAttribute() {},
    toggleAttribute() {}, addEventListener() {}, removeEventListener() {}, focus() {}, showModal() { this.open = true; },
    close() { this.open = false; }, click() {}, remove() {}, querySelector: () => null, querySelectorAll: () => [], contains: () => false });
  const q = selector => page.root.querySelector(selector);
  global.document = { cookie: 'cptstudio_csrf=token123', title: '', hidden: false, readyState: 'complete',
    body: { dataset: {}, appendChild() {} }, documentElement: { dataset: {} },
    querySelector: selector => q(selector) || (/^#[\w-]+$/.test(selector) ? (fakes.get(selector) || fakes.set(selector, fake()).get(selector)) : null),
    querySelectorAll: selector => { try { return page.root.querySelectorAll(selector); } catch { return []; } },
    getElementById: id => q(`#${id}`), get activeElement() { return page.active; }, createElement: () => fake(), addEventListener() {} };
  global.window = { scrollY: 0, scrollTo() {}, matchMedia: () => ({ matches: false, addEventListener() {} }), addEventListener() {} };
  global.location = { hash: `#doc/${doc.id}`, assign() {}, reload() {} };
  const h = { page, q, fakes, docs: new Map([[doc.id, doc]]), calls: [], gates: [], timers: [], dates: [], outdated: false };
  // a request the test holds: the next one ``match`` accepts waits until the gate is opened (offline: it then fails)
  h.hold = match => {
    let open;
    const gate = { match, promise: new Promise(resolve => { open = resolve; }) };
    gate.open = (offline = false) => { gate.offline = offline; open(); };
    h.gates.push(gate);
    return gate;
  };
  h.answer = call => {
    const read = /^\/api\/encounters\/([0-9a-f-]{36})$/.exec(call.url);
    if (call.method === 'GET' && read) {
      if (h.outdated) return { status: 409, body: { error: 'This page is out of date.', error_code: 'client_outdated' } };
      return h.docs.has(read[1]) ? { status: 200, body: h.docs.get(read[1]) } : { status: 404, body: { error: 'Not found.' } };
    }
    if (call.url === '/api/session') return { status: 200, body: app.state.session };
    if (call.method === 'GET' && call.url.startsWith('/api/encounters?')) return { status: 200, body: { encounters: [], next: null, total: 0 } };
    if (call.url === bulk.DATES_URL) {
      const next = h.dates.shift();
      return { status: 200, body: { results: [typeof next === 'function' ? next(call.items) : next] } };
    }
    if (call.method === 'POST' && call.url === `/api/encounters/${C}/reports`) {
      return { status: 201, body: { id: ID(72), kind: 'draft', fmt: 'pdf', filename: 'CPT-Studio-draft-r1.pdf', generated_at: '2026-12-08T09:00:00Z',
        download_url: `/api/reports/${ID(72)}/download`, current: true } };
    }
    if (call.method === 'POST' && call.url === `/api/encounters/${C}/stop`) return { status: 200, body: { stopped: 1 } };
    return { status: 404, body: { error: 'Not found.' } };
  };
  global.fetch = async (url, init = {}) => {
    const call = { url, method: init.method || 'GET', poll: Boolean(init.headers?.[app.POLL_HEADER]),
      items: typeof init.body === 'string' ? JSON.parse(init.body).items : undefined };
    h.calls.push(call);
    const gate = h.gates.find(item => item.match(call));
    if (gate) {
      h.gates.splice(h.gates.indexOf(gate), 1);
      await gate.promise;
      if (gate.offline) throw new TypeError('Failed to fetch');
    }
    const { status, body } = h.answer(call);
    return { status, ok: status >= 200 && status < 300, redirected: false, url: `http://studio.test${url}`,
      headers: { get: name => (name.toLowerCase() === 'content-type' ? 'application/json' : null) }, json: async () => body,
      blob: async () => new Blob([JSON.stringify(body)]) };
  };
  Object.assign(app.state, { session: { can_review: true, role: 'reviewer', workspace: { id: WORKSPACE }, user: { id: ID(1), actor_kind: 'human' } },
    sessionReadAt: Date.now(), route: null, routeSerial: 0, doc: null, docKey: '', viewerKey: '', reads: { asked: 0, applied: 0 },
    poll: { timer: 0, count: 0, errors: 0 }, outdated: false, leaving: false, ack: null, reconnecting: false, exporting: null,
    making: null, made: null, madeRead: null, saving: null, rereading: null, early: null });
  h.made = bulk.createBulk({ registry: app.registry(), location: global.location, random: RANDOM, Form: FakeForm,
    setTimer: run => { h.timers.push(run); return h.timers.length; }, clearTimer: () => {},
    screen: { active: () => page.active, body: () => null, main: () => q('#main'), find: q } });
  h.made.start(null);
  h.box = () => q('[data-date-card] #needDate');
  h.card = () => q('[data-date-card]');
  h.controls = () => (h.card() ? ['button', 'input'].flatMap(tag => h.card().querySelectorAll(tag)) : []);
  h.inUse = () => h.controls().some(el => !el.disabled);
  h.news = () => q('#needNews')?.text ?? null;
  h.status = () => q('#needStatus')?.text ?? null;
  h.sent = () => h.calls.filter(call => call.url === bulk.DATES_URL).map(call => call.items);
  h.route = async hash => { global.location.hash = hash; app.route(); await settle(); await settle(); };
  // the person: the caret put in the box (a click or Tab: a box out of use takes none), a key typed where the focus is -
  // what Chromium's date box then holds - dropped where it is no box in use; a press of one of the card's controls
  h.focusBox = () => { const box = h.box(); if (box && !box.disabled) box.focus(); };
  h.key = value => {
    const box = page.active;
    if (box?.id !== 'needDate' || box.disabled || !box.isConnected) return false;
    box.value = value;
    h.made.onChange({ target: box });
    return true;
  };
  h.press = async id => { const button = q(`#${id}`); if (button) h.made.onClick({ target: button }); await settle(); await settle(); };
  h.tick = async ms => { t.mock.timers.tick(ms); await settle(); await settle(); };
  try {
    await h.route(`#doc/${doc.id}`);
    await fn(h);
  } finally {
    await settle();
    t.mock.timers.reset();
    clearTimeout(app.state.poll.timer);
    app.state.parts.splice(0, Infinity, ...lists.parts);
    app.state.partNews.splice(0, Infinity, ...lists.partNews);
    app.state.partBefore?.splice(0, Infinity, ...lists.partBefore);
    app.state.views = lists.views;
    Object.assign(app.state, before);
    Object.assign(global, saved);
  }
}

// A draw landing under the person's typing (D637): while any of the card's controls is in use, the box, its value and
// the focus stay as the person left them; out of use, nothing could be typed (the keys reach no box) and the page draws
// what its read found. What it was: in use or not
// (the page's elements are compared by identity in an assert.ok: a failure's report never prints the whole page)
async function lands(h, what, land) {
  const box = h.box();
  const value = box?.value;
  const focused = h.page.active;
  const inUse = h.inUse();
  await land();
  await settle();
  await settle();
  if (inUse && box) {
    assert.ok(h.box() === box, `${what}: the box the person was typing in was drawn anew under the keys`);
    assert.equal(h.box().value, value, `${what}: the box's date changed under the typing`);
    assert.ok(h.page.active === focused, `${what}: the focus moved under the typing`);
  }
  return inUse;
}

// The person's correction finished where they can type - the day's second key in the box they were typing in, or, in a
// card drawn anew while nothing could be typed, the caret put back in its box and the date typed whole - then Code it:
// the date sent is the one typed (with what the card shown was drawn from)
async function finishes(h, what) {
  if (!h.key(DONE)) {
    h.focusBox();
    assert.ok(h.key(DONE), `${what}: the card's box takes no key once the draw has landed`);
  }
  assert.equal(h.box().value, DONE, `${what}: the box does not hold the date typed`);
  const before = h.sent().length;
  await h.press('needCode');
  assert.equal(h.sent().length, before + 1, `${what}: the press sent nothing`);
  assert.equal(h.sent().at(-1)[0].service_date, DONE, `${what}: the press sent another date than the one typed`);
}

const types = (h, what) => {
  h.focusBox();
  assert.ok(h.key(TYPED) && h.key(MID), `${what}: control - the card's box takes the person's keys`);
};

test('R13-CARD-1 (D637, every path that draws the card): typed in the box as each read or draw lands - polls, the own read, the route back, online again, the update notice, another tab, a hold released, a read\'s end, an export finishing, another document\'s act, a failure, refused as changed, the own read past its bound - the box, its date and the focus stay as the person left them, and the press sends what was typed', async t => {
  const started = { id: A, outcome: 'started' };
  const changed = { id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS };
  const billing = { id: A, outcome: 'refused', error: 'Uploads, and retries of documents not yet charged, are paused.', billing: 'bill_overdue' };
  const now = served(A, { read: { suggested: { ...SUGGESTED, date: '2026-09-16' } } });  // the document as it stands after another reading
  const paths = {
    // polls: a held file's card, polled every few seconds - its poll reads it as it was, and with its server clock moved
    'a poll': [heldDoc(), async h => {
      types(h, 'a poll');
      h.docs.set(A, { ...heldDoc(), progress: { ...BUSY, server_time: '2026-12-08T07:40:47Z' } });
      await lands(h, 'a poll', () => h.tick(60000));
      assert.equal(h.news(), '');
      await finishes(h, 'a poll');
    }],
    // a hold released: the poll finds its reading resumed (R8A-1)
    'a hold released': [heldDoc(), async h => {
      types(h, 'a hold released');
      h.docs.set(A, readingDoc());
      await lands(h, 'a hold released', () => h.tick(60000));
      assert.equal(h.news(), bulk.CARD_CHANGED);
      h.dates.push({ id: A, outcome: 'refused', reason: 'not_waiting', error: NOT_WAITING_WORDS });
      await finishes(h, 'a hold released');
    }],
    // a read's end: the held file's readings ended (unsure, a suggestion now) - read by its poll
    'a read\'s end': [heldDoc(), async h => {
      types(h, 'a read\'s end');
      h.docs.set(A, served(A, { progress: BUSY }));
      await lands(h, 'a read\'s end', () => h.tick(60000));
      assert.equal(h.news(), bulk.CARD_CHANGED);
      await finishes(h, 'a read\'s end');
    }],
    // online again, and the tab shown again: refreshIfWaiting's read (a poll) - the document changed by another reading
    'online again': [served(A), async h => {
      types(h, 'online again');
      h.docs.set(A, now);
      await lands(h, 'online again', () => app.refreshIfWaiting());
      assert.equal(h.news(), bulk.CARD_CHANGED);
      await finishes(h, 'online again');
    }],
    // another tab: its date given there (being coded now), this tab shown again
    'another tab': [served(A), async h => {
      types(h, 'another tab');
      h.docs.set(A, codingDoc('2026-09-12'));
      await lands(h, 'another tab', () => app.refreshIfWaiting());
      assert.equal(h.news(), bulk.CARD_CHANGED);
      h.dates.push({ id: A, outcome: 'refused', reason: 'not_waiting', error: NOT_WAITING_WORDS });
      await finishes(h, 'another tab');
    }],
    // the update notice: a read answered with a new build - said in the card's place, nothing drawn
    'the update notice': [served(A), async h => {
      types(h, 'the update notice');
      h.outdated = true;
      await lands(h, 'the update notice', () => app.refreshIfWaiting());
      assert.equal(h.news(), bulk.NEWS_OUTDATED);
      h.outdated = false;
      await finishes(h, 'the update notice');
    }],
    // an export finishing: a PDF made on document C, its answer landing once the person types in A's card (holdMade)
    'an export finishing': [served(C, { state: 'processing', progress: BUSY }), async h => {
      app.state.exporting = { encounter: C, round: 1, doc: h.docs.get(C), loading: false, ready: false };
      const report = h.hold(call => call.method === 'POST' && call.url === `/api/encounters/${C}/reports`);
      const made = app.generateReport('draft', 'pdf');
      await settle();
      h.docs.set(A, served(A));
      await h.route(`#doc/${A}`);
      types(h, 'an export finishing');
      h.docs.set(A, now);
      await lands(h, 'an export finishing', async () => { report.open(); await made; });
      assert.equal(h.news(), bulk.CARD_CHANGED);
      await finishes(h, 'an export finishing');
    }],
    // another document's act: Stop pressed on C, answered once the person types in A's card: A is not read for it (afterChange)
    'another document\'s act': [served(C, { state: 'processing', progress: BUSY }), async h => {
      const stop = h.hold(call => call.url === `/api/encounters/${C}/stop`);
      const pressed = app.progressAction('stop', { disabled: false, setAttribute() {}, removeAttribute() {}, toggleAttribute() {},
        classList: { add() {}, remove() {}, toggle() {} } });
      await settle();
      h.docs.set(A, served(A));
      await h.route(`#doc/${A}`);
      types(h, 'another document\'s act');
      h.docs.set(A, now);
      await lands(h, 'another document\'s act', async () => { stop.open(); await pressed; });
      assert.equal(h.news(), '', 'A was read');
      await finishes(h, 'another document\'s act');
    }],
    // a failure: a read that fails (the server not reached) - said, nothing drawn
    'a failure of a read': [heldDoc(), async h => {
      types(h, 'a failure of a read');
      const read = h.hold(call => call.method === 'GET' && call.url === `/api/encounters/${A}`);
      await h.tick(60000);
      await lands(h, 'a failure of a read', () => read.open(true));
      assert.equal(h.news(), bulk.CARD_OFFLINE);
      await finishes(h, 'a failure of a read');
    }],
    // a failure: the card's own Code it not taken (billing's refusal, then the server not reached) - in use again at once,
    // nothing read; the correction typed meanwhile is the one the next press sends
    'a failure of the act': [served(A), async h => {
      h.focusBox();
      h.key(TYPED);
      const post = h.hold(call => call.url === bulk.DATES_URL);
      h.dates.push(billing);
      await h.press('needCode');
      assert.equal(h.inUse(), false, 'a failure of the act: control - out of use while it is sent');
      await lands(h, 'a failure of the act', () => post.open());
      assert.equal(h.status(), billing.error);
      assert.equal(h.box().value, TYPED, 'a failure of the act: the date typed is not in the box');
      h.focusBox();
      h.key(MID);
      h.dates.push(started);
      await finishes(h, 'a failure of the act');
    }],
    // refused as changed: the card's own forced read draws it anew, carrying the date typed - out of use until it has
    // (the finding: in use meanwhile, the correction's '2' and '4' landing across that read)
    'refused as changed': [served(A), async h => {
      h.focusBox();
      h.key(TYPED);
      h.dates.push(changed);
      const own = h.hold(call => call.method === 'GET' && call.url === `/api/encounters/${A}` && !call.poll);
      h.docs.set(A, now);
      await h.press('needCode');
      assert.equal(h.status(), CHANGED_WORDS);
      h.focusBox();
      h.key(MID);  // told to check it again: the person corrects the day while its own read goes
      const inUse = await lands(h, 'refused as changed', () => own.open());
      assert.equal(inUse, false, 'refused as changed: the card was in use while its own read was due');
      assert.equal(h.box().value, '', 'refused as changed: the card drawn anew holds a date in its box (D809 (1))');
      assert.equal(h.q('[data-card="pick"][data-chosen="own"]')?.getAttribute('data-date'), TYPED, 'refused as changed: the card drawn anew lost the date typed');
      assert.equal(h.card().querySelector('.bulk-read strong').text, 'Sep 16, 2026', 'refused as changed: the card is not drawn as the document stands');
      h.dates.push(started);
      await finishes(h, 'refused as changed');
      assert.deepEqual(h.sent().at(-1)[0].seen, now.date_read, 'refused as changed: the press did not send what the card shown was drawn from');
    }],
    // the own read: Code it started - out of use until its read has drawn the document as it stands (no card then)
    'the own read': [served(A), async h => {
      h.focusBox();
      h.key(TYPED);
      h.dates.push(started);
      const own = h.hold(call => call.method === 'GET' && call.url === `/api/encounters/${A}` && !call.poll);
      h.docs.set(A, codingDoc(TYPED));
      await h.press('needCode');
      h.focusBox();
      h.key(MID);
      const inUse = await lands(h, 'the own read', () => own.open());
      assert.equal(inUse, false, 'the own read: the card was in use while its own read was due');
      assert.ok(h.card() === null, 'the own read: the document being coded is still drawn with its card');
      assert.deepEqual(h.sent().map(items => items[0].service_date), [TYPED]);
    }],
    // the own read overtaken (R13-PAGE-2): a poll asked while the act's own read goes answers first - told, not drawn -
    // and the own read, older, draws the newest the page read: never a card left in use over a document being coded
    'the own read overtaken': [served(A), async h => {
      h.focusBox();
      h.key(TYPED);
      h.dates.push(started);
      const own = h.hold(call => call.method === 'GET' && call.url === `/api/encounters/${A}` && !call.poll);
      h.docs.set(A, codingDoc(TYPED));
      await h.press('needCode');
      app.refreshIfWaiting();  // the tab shown again, online again: a poll
      await settle();
      const inUse = await lands(h, 'the own read overtaken', () => own.open());
      assert.equal(inUse, false, 'the own read overtaken: the card was in use while its own read was due');
      assert.ok(h.card() === null, 'the own read overtaken: the card stayed over a document being coded (R13-PAGE-2)');
    }],
    // the own read past its bound: in use again after ACT_MS, said to reload - and once it lands, it draws nothing under
    // the typing (the one guard's own case)
    'the own read past its bound': [served(A), async h => {
      h.focusBox();
      h.key(TYPED);
      h.dates.push(changed);
      const own = h.hold(call => call.method === 'GET' && call.url === `/api/encounters/${A}` && !call.poll);
      h.docs.set(A, now);
      await h.press('needCode');
      assert.equal(h.inUse(), false, 'the own read past its bound: control - out of use while its own read is due');
      h.timers.at(-1)();  // no read in ACT_MS
      await settle();
      await settle();
      assert.equal(h.inUse(), true, 'the own read past its bound: still out of use after its bound');
      assert.equal(h.news(), bulk.CARD_CHANGED, 'the own read past its bound: not told to reload');
      types(h, 'the own read past its bound');
      await lands(h, 'the own read past its bound', () => own.open());
      h.dates.push(started);
      await finishes(h, 'the own read past its bound');
    }],
    // the route back: Code it pressed, the person away to the documents list and back while it goes - the card drawn
    // anew out of use (R11-CARD-1, R12-CARD-2); refused, in use again with the date sent, and the correction typed is sent
    'the route back': [served(A), async h => {
      h.focusBox();
      h.key(TYPED);
      const post = h.hold(call => call.url === bulk.DATES_URL);
      h.dates.push(billing);
      await h.press('needCode');
      await h.route('#documents');
      await h.route(`#doc/${A}`);
      assert.equal(h.inUse(), false, 'the route back: control - the card drawn anew is out of use while its act goes');
      await lands(h, 'the route back', () => post.open());
      assert.equal(h.box().value, '', 'the route back: put in use with a date in its box (D809 (1))');
      assert.equal(h.q('[data-card="pick"][data-chosen="own"]')?.getAttribute('data-date'), TYPED, 'the route back: the date sent is not the person\'s chip');
      h.focusBox();
      h.key(MID);
      h.dates.push(started);
      await finishes(h, 'the route back');
    }],
  };
  for (const [name, [first, run]] of Object.entries(paths)) {
    await t.test(name, async st => { await withCardPage(st, first, run); });
  }
});

test('R13-PAGE-1: a card\'s act whose answer lands while its card is not shown - the person on another page - is said where they are, its document named: never written into a card no longer on the page alone', async t => {
  for (const [end, words] of [['offline', 'The server could not be reached, so it was not coded. Check the connection, then try again.'],
    ['billing', 'Uploads, and retries of documents not yet charged, are paused.'], ['started', 'Confirmed: coding has started.']]) {
    await t.test(end, async st => {
      await withCardPage(st, served(A), async h => {
        h.focusBox();
        h.key(TYPED);
        const post = h.hold(call => call.url === bulk.DATES_URL);
        h.dates.push(end === 'billing' ? { id: A, outcome: 'refused', error: 'Uploads, and retries of documents not yet charged, are paused.', billing: 'bill_overdue' }
          : { id: A, outcome: 'started' });
        await h.press('needCode');
        await h.route('#documents');  // the person moves on while it is sent
        post.open(end === 'offline');
        await settle();
        await settle();
        assert.equal(h.fakes.get('#toast')?.textContent, `Synthetic note 70: ${words}`, `${end}: the act's end was not said where the person is`);
        assert.equal(h.calls.filter(call => call.method === 'GET' && call.url === `/api/encounters/${A}`).length, 1, `${end}: a read of a page not shown (R11A-1)`);
      });
    });
  }
  // control: an end on the card's own page is said in the card, as before - nothing more
  await withCardPage(t, served(A), async h => {
    h.focusBox();
    h.key(TYPED);
    h.dates.push({ id: A, outcome: 'refused', error: 'Uploads, and retries of documents not yet charged, are paused.', billing: 'bill_overdue' });
    await h.press('needCode');
    assert.equal(h.status(), 'Uploads, and retries of documents not yet charged, are paused.');
    assert.equal(h.fakes.get('#toast')?.textContent ?? '', '');
  });
});

test('R13-CARD-3: a press on a card whose document waits no more - a held file\'s reading resumed - reads it again and draws it as it stands: its reading, and that reading\'s Stop; never the card left in use over a file being read', async t => {
  for (const [kind, id] of [['skip', 'needSkip'], ['code', 'needCode']]) {
    await t.test(kind, async st => {
      await withCardPage(st, heldDoc(), async h => {
        h.focusBox();
        h.key(TYPED);
        h.docs.set(A, readingDoc());  // the hold released: read again
        await h.tick(60000);  // its poll: told to the card, nothing drawn (D643)
        assert.equal(h.news(), bulk.CARD_CHANGED);
        h.dates.push({ id: A, outcome: 'refused', reason: 'not_waiting', error: NOT_WAITING_WORDS });
        await h.press(id);
        assert.ok(h.card() === null, `${kind}: the card stayed over a file being read again`);
        assert.ok(h.q('[data-action="stop"]'), `${kind}: the reading's Stop is not drawn`);
      });
    });
  }
  // control: a plain refusal (not 'not_waiting') keeps the card and reads nothing, as before
  await withCardPage(t, served(A), async h => {
    h.focusBox();
    h.key(TYPED);
    h.dates.push({ id: A, outcome: 'refused', error: 'Enter the date of service as a date (YYYY-MM-DD).' });
    const reads = h.calls.length;
    await h.press('needCode');
    assert.ok(h.card() !== null, 'control: the card is kept');
    assert.equal(h.calls.slice(reads).filter(call => call.method === 'GET').length, 0);
  });
});

test('R13-PAGE-3 and R13-PAGE-4 (static): a place a read writes keeps the room its longest words need at an 18 or 20 px minimum font - the going batch\'s counts two lines at every width; the card\'s news three lines in a card under 380 px wide, and the room the late words take at the press six lines there', () => {
  const css = fs.readFileSync(require.resolve('../../studio/static/studio/bulk.css'), 'utf8');
  const rule = selector => [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].filter(([, sel]) => sel.split(',').map(s => s.trim()).includes(selector)).map(([, , body]) => body.trim());
  assert.deepEqual(rule('.bulk-going-now').filter(body => /min-height/.test(body)).map(body => /min-height:\s*([^;]+)/.exec(body)[1]), ['2lh'],
    'the going counts\' room is one line somewhere (R13-PAGE-3: two at an 18 or 20 px minimum font, 862-952 px)');
  assert.match(css, /\.bulk-card-status\[data-wait\]\s*\{\s*min-height:\s*6lh;\s*\}/, 'the late words\' room under 380 px (R13-PAGE-4: six lines at 20 px, 1002-1064 px)');
  assert.match(css, /\.bulk-card-news\s*\{\s*min-height:\s*3lh;/, 'the card\'s news room under 380 px (R13-PAGE-4: three lines at 20 px)');
  assert.match(css, /@container \(min-width: 380px\) \{[^@]*\.bulk-card-news \{ min-height: 2lh; \}/, 'the card\'s news room from 380 px');
});

// --- refutation 14 (repair 14) ----------------------------------------------------------------------------------------
// R14-CARD-4: a card's act whose own read is due when the person leaves and comes back - the route drawing the card anew
// for the document as it stands, in use, and the person's second act sent from it - put "its" controls back in use on
// that card while the second act went, and its own read then lands held over a document being coded. R14-PAGE-1: a press
// refused because its document waits no more was said 11 ms, the card then gone - the page saying the colleague's date
// "entered by a person" below and nothing of the refusal. R14-PAGE-2: two acts' ends landing while the person is on
// neither card - the second's toast replaced the first's within a frame. R14-PAGE-3: a late answer, said where the person
// is, promised a read the page does not make there.

const B = ID(73);

test('R14-CARD-4: a card\'s act whose own read lands after the person left and came back never puts the card drawn for another act back in use, nor writes in it - that act\'s own read draws the document as it stands', async t => {
  await withCardPage(t, served(A), async h => {
    h.focusBox();
    h.key(TYPED);
    const now = served(A, { read: { suggested: { ...SUGGESTED, date: '2026-09-16' } } });  // another reading ended meanwhile
    h.docs.set(A, now);
    h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
    const first = h.hold(call => call.method === 'GET' && call.url === `/api/encounters/${A}` && !call.poll);
    await h.press('needCode');  // act 1: refused as changed, its forced read held
    assert.equal(h.inUse(), false, 'control: act 1 keeps its card out of use while its own read is due');
    await h.route('#documents');
    await h.route(`#doc/${A}`);  // the route draws the card as the document stands: in use
    assert.equal(h.inUse(), true, 'control: the card the route drew is in use');
    const post = h.hold(call => call.url === bulk.DATES_URL);
    h.dates.push({ id: A, outcome: 'started' });
    await h.press('needPick1');  // the new suggestion picked (D799: the card the route drew holds no date of its own)
    await h.press('needCode');  // act 2, from the card the route drew: its answer held
    assert.equal(h.inUse(), false, 'control: act 2 keeps its card out of use while it goes');
    first.open();  // act 1's read lands: another route's, drawing nothing
    await settle();
    await settle();
    assert.equal(h.inUse(), false, 'act 1\'s end put the card of act 2 back in use while act 2 went');
    assert.equal(h.status(), bulk.ACTS.code.sending, 'act 1 wrote in the card of act 2');
    h.docs.set(A, codingDoc('2026-09-16'));
    post.open();  // act 2 started: its own read draws the document being coded
    await settle();
    await settle();
    await settle();
    assert.ok(h.card() === null, 'act 2\'s own read was held: its card stayed in use over a document being coded');
    assert.deepEqual(h.sent().map(items => items[0].service_date), [TYPED, '2026-09-16']);
  });
});

test('R14-PAGE-1: a press refused because its document waits no more is said where its card was, until the person moves on - the document drawn as it stands below it, its date entered by a person never this press\'s', async t => {
  for (const [kind, id] of [['code', 'needCode'], ['skip', 'needSkip']]) {
    await t.test(kind, async st => {
      await withCardPage(st, served(A), async h => {
        h.focusBox();
        h.key(TYPED);
        h.docs.set(A, codingDoc('2026-09-12'));  // a colleague gave its date meanwhile, from the same card
        h.dates.push({ id: A, outcome: 'refused', reason: 'not_waiting', error: NOT_WAITING_WORDS });
        const button = h.q(`#${id}`);
        button.focus();
        await h.press(id);
        const words = `${bulk.ACTS[kind].failed} This document no longer waits for its date of service. It is shown below as it stands now.`;
        assert.ok(h.card() === null, `${kind}: control - the card is gone with the waiting it was for`);
        assert.equal(h.q('[data-date-note]')?.text ?? null, words, `${kind}: the refusal is said nowhere`);
        assert.ok(h.page.active === h.q('[data-date-note]'), `${kind}: the focus is not on the refusal`);
        assert.equal(h.q('.bulk-source')?.text, 'Date of service: Sep 12, 2026, entered by a person.', `${kind}: control - the colleague's date, as it stands`);
        assert.ok(!h.q('.bulk-source').text.includes('Nov 14'), `${kind}: the date this press sent shown as entered`);
        h.docs.set(A, { ...codingDoc('2026-09-12'), progress: { ...BUSY, message: 'Coding.', server_time: '2026-12-08T07:41:47Z', phase: 'reading' } });
        await h.tick(60000);  // a poll draws the page again: the refusal stays said
        assert.equal(h.q('[data-date-note]')?.text ?? null, words, `${kind}: a poll took the refusal away`);
        await h.route('#documents');  // the person moves on, and comes back: nothing of it
        await h.route(`#doc/${A}`);
        assert.equal(h.q('[data-date-note]'), null, `${kind}: the refusal was carried into a later visit`);
      });
    });
  }
});

test('R14-PAGE-2: card acts whose ends land while neither card is shown are said together where the person is - never the first replaced unsaid by the second', async t => {
  await withCardPage(t, served(A), async h => {
    h.docs.set(B, served(B));
    h.focusBox();
    h.key(TYPED);
    const first = h.hold(call => call.url === bulk.DATES_URL);
    await h.press('needCode');  // A's Code it, its answer held
    await h.route(`#doc/${B}`);
    const second = h.hold(call => call.url === bulk.DATES_URL);
    await h.press('needSkip');  // B's Don't code it, its answer held
    await h.route('#documents');
    first.open(true);
    second.open(true);  // both fail together: the server not reached
    await settle();
    await settle();
    await settle();
    const said = h.fakes.get('#toast')?.textContent ?? '';
    assert.ok(said.includes(`Synthetic note 70: ${bulk.ACTS.code.offline}`), `A's end was replaced unsaid: ${said}`);
    assert.ok(said.includes(`Synthetic note 73: ${bulk.ACTS.skip.offline}`), `B's end is not said: ${said}`);
  });
});

test('R14-PAGE-3: a card act\'s answer that did not come in time, said where the person is away from its card, promises no read the page does not make', async t => {
  await withCardPage(t, served(A), async h => {
    h.focusBox();
    h.key(TYPED);
    h.hold(call => call.url === bulk.DATES_URL);  // never answered
    await h.press('needCode');
    const late = h.timers.at(-1);
    await h.route('#documents');
    const reads = h.calls.length;
    late();  // ACT_MS passed
    await settle();
    await settle();
    const said = h.fakes.get('#toast')?.textContent ?? '';
    assert.ok(said.startsWith('Synthetic note 70: The server did not answer within 45 seconds, so whether it is coded is not known.'), said);
    assert.ok(!said.includes('It is read again'), `the words promise a read away from the card: ${said}`);
    assert.equal(h.calls.slice(reads).filter(call => call.method === 'GET' && call.url === `/api/encounters/${A}`).length, 0,
      'control: nothing reads it there (R11A-1)');
  });
});

// --- repair 15: the lead's D799 - the card's box empty on every draw, the press guard removed ------------------------
// Rounds 10-15 found one harm again and again: a single press sent a date the person never chose, because the card's box
// was filled with the readings' suggestion - the third reading's unsure pick (D630). D799 withdraws it: the box starts
// empty on every draw unless the person typed or picked a date on this card (D652 (3), on every path - the refusal as
// its document waits no more included: REFUTE-15's R15-CARD-1); the suggestion, with its words, is the first of the
// readings' dates to pick; Code it with the box empty sends nothing, says to choose or type the date first and puts
// the focus in the box. The page's press guard (repair 14) is removed; the house's rule that the second click of one
// gesture is not a choice stays on the card's four acts. Every path in real Chromium: tests/test_empty_box_browser.py.

const REASONS_DRAWN = ['unsure', 'no_date', 'old', 'stopped', 'billing', 'not_started', 'hold', 'unknown', 'busy'];

test('D799 (1): the card\'s box starts empty whatever the card is drawn for - the date a reading suggests is the first of the readings\' dates to pick, with its words; a pick fills the box; Code it with the box empty sends nothing, says to choose or type the date first and puts the focus in the box', async () => {
  for (const reason of REASONS_DRAWN) {
    const card = dom(bulk.cardMarkup(cardDoc({}, { reason, again: reason === 'busy' })));
    assert.equal(card.one('input#needDate').attr('value'), '', `${reason}: the box filled with a date the person never chose`);
    assert.deepEqual(card.all('button[data-card="pick"]').map(el => el.attr('data-date')), ['2026-09-12', '2026-07-11', '2026-08-01'],
      `${reason}: the suggestion is not the first date to pick`);
  }
  const card = dom(bulk.cardMarkup(cardDoc()));
  assert.equal(card.one('button[data-card="pick"]').text, 'A third reading: Sep 12, 2026, “Seen in clinic 09/12/2026”');
  assert.equal(card.one('.bulk-chips-label').text, 'The readings:');
  // a busy card (its act going) shows the date being sent - the person's own - and none other
  assert.equal(dom(bulk.cardMarkup(cardDoc(), { busy: true, sent: '2026-11-14' })).one('input#needDate').attr('value'), '11/14/2026');
  assert.equal(dom(bulk.cardMarkup(cardDoc(), { busy: true })).one('input#needDate').attr('value'), '');
  // the person presses Code it, the box empty
  const view = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), cardDoc());
  const box = () => view.card().querySelector('#needDate');
  const sent = () => view.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => call.json.items[0].service_date);
  view.doc.active = view.card().querySelector('#needCode');
  view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
  await pause();
  assert.deepEqual(sent(), [], 'Code it sent a date with the box empty');
  assert.equal(view.card().querySelector('#needStatus').text, bulk.CARD_DATE_TEXT, 'nothing said to choose or type the date first');
  assert.ok(view.doc.active === box(), 'the focus was not put in the box');
  assert.equal(view.doc.focuses.at(-1).options?.preventScroll, true, 'the focus moved the page');
  assert.ok(['button', 'input'].flatMap(selector => view.card().querySelectorAll(selector)).every(el => !el.disabled), 'the card left out of use');
  // the suggestion picked: in the box; Code it sends the date the person picked
  view.page.onClick({ target: view.card().querySelector('[data-card="pick"]') });
  assert.equal(box().value, '09/12/2026', 'the suggestion picked is not in the box');
  view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
  await pause();
  assert.deepEqual(sent(), ['2026-09-12']);
  // and a date typed is sent as typed
  const typed = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), cardDoc());
  typed.card().querySelector('#needDate').value = '2026-11-14';
  typed.page.onChange({ target: typed.card().querySelector('#needDate') });
  typed.page.onClick({ target: typed.card().querySelector('[data-card="code"]') });
  await pause();
  assert.deepEqual(typed.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => call.json.items[0].service_date), ['2026-11-14']);
});

test('D799 (1), R15-CARD-1, restated for the lead\'s D809: after a press refused as its document waits no more, the card drawn when it waits again carries the date the person typed on it - as its first chip, its box empty - with what was said; never the readings\' suggestion, never a pick; nothing typed, its box is empty', async t => {
  for (const [kind, id, mine] of [['code', 'needCode', TYPED], ['picked', 'needCode', '2026-07-11'], ['skip', 'needSkip', null]]) {
    await t.test(kind, async st => {
      await withCardPage(st, served(A), async h => {
        if (kind === 'picked') {  // a reading's date picked
          h.made.onClick({ target: h.q('[data-card="pick"][data-date="2026-07-11"]') });
          await settle();
        } else if (mine) { h.focusBox(); h.key(mine); }
        assert.equal(bulk.boxDay(h.box().value), mine || '', `${kind}: control - the box holds what the person put there`);
        h.docs.set(A, readingDoc());  // a colleague's Read again: the document is read again
        h.dates.push({ id: A, outcome: 'refused', reason: 'not_waiting', error: NOT_WAITING_WORDS });
        await h.press(id);
        assert.ok(h.card() === null && h.q('[data-date-note]'), `${kind}: control - the refusal said where the card was (R14-PAGE-1)`);
        const now = served(A, { read: { found: [{ date: '2026-09-16', quote: 'DOS 09/16/2026', read: 'b' }] } });  // the readings ended unsure
        h.docs.set(A, now);
        await h.tick(60000);  // the reading's poll: it waits again - the card drawn anew
        assert.ok(h.card() !== null, `${kind}: control - the card is drawn again once it waits`);
        assert.equal(h.box().value, '', `${kind}: the card drawn anew holds a date in its box (D809 (1))`);
        const own = h.q('[data-card="pick"][data-chosen="own"]');
        assert.equal(own?.getAttribute('data-date') ?? null, kind === 'code' ? mine : null, `${kind}: the typed date not its first chip, or a pick carried`);
        if (mine) assert.equal(h.status(), NOT_WAITING_WORDS, `${kind}: what was said of the press is lost`);
        const before = h.sent().length;
        if (own) h.made.onClick({ target: own });  // one press puts the person's typed date back
        await h.press('needCode');
        if (kind === 'code') {
          assert.deepEqual(h.sent().slice(before).map(items => [items[0].service_date, items[0].seen]), [[mine, now.date_read]],
            `${kind}: the press sent another date than the person's own`);
        } else {
          assert.equal(h.sent().length, before, `${kind}: Code it sent a date the person never chose`);
          assert.equal(h.status(), bulk.CARD_DATE_TEXT);
        }
      });
    });
  }
});

test('D799 (1), every path that draws the card: a route, a poll, online again or the tab shown again, a hold released, a press refused as changed, the route back - its box empty unless the person typed or picked a date on it, and Code it then sends nothing', async t => {
  const empty = async (h, what) => {
    assert.ok(h.card() !== null, `${what}: control - the path drew the card`);
    assert.equal(h.box().value, '', `${what}: the box drawn with a date the person never chose`);
    const before = h.sent().length;
    await h.press('needCode');
    assert.equal(h.sent().length, before, `${what}: Code it sent a date the person never chose`);
    assert.equal(h.status(), bulk.CARD_DATE_TEXT, `${what}: nothing said to choose or type the date first`);
    assert.ok(h.page.active === h.box(), `${what}: the focus was not put in the box`);
  };
  const reading = () => readingDoc();
  const paths = {
    'a route': [served(A), h => empty(h, 'a route')],
    'a poll': [reading(), async h => { h.docs.set(A, served(A)); await h.tick(60000); await empty(h, 'a poll'); }],
    // online again and the tab shown again: the page's one reader of both (refreshIfWaiting)
    'online again': [reading(), async h => { h.docs.set(A, served(A)); await app.refreshIfWaiting(); await settle(); await settle(); await empty(h, 'online again'); }],
    'a hold released': [heldDoc(), async h => {
      h.docs.set(A, served(A));  // read again by itself once the hold was released, its readings ended unsure
      h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
      await h.press('needSkip');  // the person's Don't code it, from the held card: refused as changed, drawn anew
      await empty(h, 'a hold released');
    }],
    'refused as changed': [served(A), async h => {
      h.docs.set(A, served(A, { read: { suggested: { ...SUGGESTED, date: '2026-09-16' } } }));
      h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
      await h.press('needAgain');
      await empty(h, 'refused as changed');
    }],
    'the route back': [served(A), async h => {
      await h.route('#documents');
      h.docs.set(A, served(A, { read: { suggested: { ...SUGGESTED, date: '2026-09-16' } } }));
      await h.route(`#doc/${A}`);
      await empty(h, 'the route back');
    }],
  };
  for (const [name, [first, run]] of Object.entries(paths)) {
    await t.test(name, async st => { await withCardPage(st, first.date_read.reason === 'unsure' ? { ...first, date_read: { ...first.date_read, again: true } } : first, run); });
  }
});

test('D799 (2): the second click of one gesture is not a choice on the card\'s four acts - Code it, Don\'t code it, Read again and a reading\'s date (event.detail > 1)', async () => {
  for (const kind of ['code', 'skip', 'again', 'pick']) {
    const view = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }));
    const box = view.card().querySelector('#needDate');
    box.value = '2026-11-14';
    view.page.onChange({ target: box });
    const button = view.card().querySelector(`[data-card="${kind}"]`);
    view.page.onClick({ target: button, detail: 2 });
    await pause();
    assert.equal(view.reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0, `${kind}: a double click's second click sent an act`);
    assert.equal(view.card().querySelector('#needDate').value, '2026-11-14', `${kind}: a double click's second click picked a date`);
    view.page.onClick({ target: button, detail: 1 });  // control: the click of a gesture of its own acts
    await pause();
    if (kind === 'pick') assert.equal(view.card().querySelector('#needDate').value, '09/12/2026', 'control: a pick');
    else assert.equal(view.reg.calls.filter(call => call.path === bulk.DATES_URL).length, 1, `control: ${kind}`);
  }
});

// --- repair 16: the lead's D809 - the card never draws a sendable box; the box takes only what the person types --------
// Round 16 found the one class D799 left open: a card drawn anew by the page itself - the poll after the not_waiting note
// (REFUTE-16's R16-CARD-1), the act's own read after a changed refusal (R16-CARD-2) - carried the person's typed date INTO
// its box (R15-CARD-1's carry, D652 (3)), so a press aimed at what stood there sent it, or a chip replaced it unsaid.
// D809 (1): every draw the person's own typing on that card did not make starts with an empty box; their typed date is
// kept as the card's first chip, "Your date", one press putting it back; a chip that fills or replaces the box is never
// silent - the date on Code it, the chip pressed, the change said in a live region. (2) The box is a text box of the
// person's typing alone: month/day/year, a whole date or nothing - no picker, no browser default. (3) The empty-box words
// right for the card, cleared once met; the server told how the date was chosen. (4) The focus ends in the box after a
// double press too. (5) is app.js's (app.test.cjs). Every path in real Chromium: tests/test_empty_box_browser.py.

const OWN_TYPED = '11/14/2026';  // the person's own date, as the box holds it typed (month/day/year)
const chipsOf = h => h.card().querySelectorAll('[data-card="pick"]').map(el => [el.getAttribute('data-chosen'), el.getAttribute('data-date'), el.text]);
const liveSaid = root => root.querySelector('#needSaid')?.text ?? null;
const codeLabel = root => root.querySelector('#needCode')?.text ?? null;

test('D809 (1), R16-CARD-1 and R16-CARD-2: no draw of the card makes a sendable box - drawn anew by the poll after its press was refused as it waited no more, or by its own read after a refusal as changed, its box is empty; the person\'s typed date is its first chip, "Your date", one press putting it back; a pick is never carried; Code it on the fresh card sends nothing', async t => {
  const refreshed = served(A, { read: { found: [{ date: '2026-09-16', quote: 'DOS 09/16/2026', read: 'b' }] } });
  for (const how of ['typed', 'picked']) {
    for (const path of ['not waiting, the poll', 'changed, its own read']) {
      await t.test(`${how}, ${path}`, async st => {
        await withCardPage(st, served(A), async h => {
          if (how === 'typed') { h.focusBox(); h.key(OWN_TYPED); } else h.made.onClick({ target: h.q('[data-card="pick"][data-date="2026-07-11"]') });
          const mine = how === 'typed' ? TYPED : '2026-07-11';
          // (as the box writes it, typed or picked - read with the page's own reader where there is one)
          const holds = h.box().value;
          assert.ok([mine, OWN_TYPED, `${mine.slice(5, 7)}/${mine.slice(8)}/${mine.slice(0, 4)}`].includes(holds)
            || (typeof bulk.boxDay === 'function' && bulk.boxDay(holds) === mine), 'control: the box holds the person\'s own date');
          if (path.startsWith('not waiting')) {  // R16-CARD-1: Don't code it refused - a colleague's Read again - then the readings end
            h.docs.set(A, readingDoc());
            h.dates.push({ id: A, outcome: 'refused', reason: 'not_waiting', error: NOT_WAITING_WORDS });
            await h.press('needSkip');
            assert.ok(h.card() === null && h.q('[data-date-note]'), 'control: the refusal said where the card was');
            h.docs.set(A, refreshed);
            await h.tick(60000);  // the reading's poll: it waits again - the card drawn anew by the page
          } else {  // R16-CARD-2: Code it refused as changed - the readings ended anew - its own read draws the card anew
            h.docs.set(A, refreshed);
            h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
            await h.press('needCode');
          }
          assert.ok(h.card() !== null && h.inUse(), 'control: the card is drawn anew, in use');
          assert.equal(h.box().value, '', 'the card drawn anew by the page holds a date in its box');
          assert.equal(codeLabel(h.q('#main')), 'Code it', 'Code it names a date the box does not hold');
          const chips = chipsOf(h);
          if (how === 'typed') {
            // (restated for the lead's D813 (2): on a line of its own below the card's acts, its words saying what it is)
            assert.deepEqual(chips.find(([chosen]) => chosen === 'own'), ['own', TYPED, 'You typed 11/14/2026 before this file changed.'], 'the person\'s typed date is not a chip of its own, marked as theirs');
            assert.ok(h.q('#needOwnLine')?.contains?.(h.q('[data-card="pick"][data-chosen="own"]')), 'the person\'s date is not on its own line');
          } else {
            assert.ok(!chips.some(([chosen]) => chosen === 'own'), 'a pick carried as the person\'s own date');
          }
          assert.ok(chips.every(([, , ], i) => h.card().querySelectorAll('[data-card="pick"]')[i].getAttribute('aria-pressed') === 'false'),
            'a chip drawn pressed');
          const before = h.sent().length;
          await h.press('needCode');  // a press that lands on the fresh card's Code it, whenever
          assert.equal(h.sent().length, before, 'a press on the freshly drawn card sent a date');
          assert.equal(h.status(), bulk.CARD_DATE_TEXT);
          assert.ok(h.page.active === h.box(), 'the focus was not put in the box');
          if (how === 'typed') {  // one press puts the person's date back, said; Code it then sends it, as their own
            h.made.onClick({ target: h.q('[data-card="pick"][data-chosen="own"]') });
            assert.equal(h.box().value, OWN_TYPED);
            assert.equal(liveSaid(h.q('#main')), 'Date set to Nov 14, 2026.');
            assert.equal(codeLabel(h.q('#main')), 'Code it for Nov 14, 2026');
            await h.press('needCode');
            assert.deepEqual(h.sent().slice(before).map(items => [items[0].service_date, items[0].chosen, items[0].seen]),
              [[TYPED, 'own', refreshed.date_read]]);
          }
        });
      });
    }
  }
});

test('D809 (1): a chip that fills or replaces the box is never silent - the date on Code it, the chip chosen pressed, the change said in a live region; a whole date typed is named on Code it too, and Code it sends how the date was chosen', async () => {
  const view = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), cardDoc());
  const card = view.card;
  const box = () => card().querySelector('#needDate');
  const pressed = () => card().querySelectorAll('[data-card="pick"]').map(el => el.getAttribute('aria-pressed'));
  assert.deepEqual(pressed(), ['false', 'false', 'false'], 'every chip is drawn not pressed');
  assert.equal(liveSaid(card()), '', 'control: the live region says nothing before a pick');
  view.page.onClick({ target: card().querySelector('[data-card="pick"][data-date="2026-09-12"]') });
  assert.equal(box().value, '09/12/2026', 'the suggestion picked is not in the box as the box writes a date');
  assert.deepEqual(pressed(), ['true', 'false', 'false'], 'the chip chosen is not pressed');
  assert.equal(liveSaid(card()), 'Date set to Sep 12, 2026.', 'the pick is not said');
  assert.equal(codeLabel(card()), 'Code it for Sep 12, 2026', 'Code it does not name the date it sends');
  view.page.onClick({ target: card().querySelector('[data-card="pick"][data-date="2026-07-11"]') });
  assert.deepEqual(pressed(), ['false', 'true', 'false']);
  assert.equal(liveSaid(card()), 'Date changed from Sep 12, 2026 to Jul 11, 2026.', 'a chip replacing the date is not said');
  assert.equal(codeLabel(card()), 'Code it for Jul 11, 2026');
  // typing: the chips no longer chosen, Code it names the whole date typed, and nothing while it is not whole
  box().value = '11/14';
  view.page.onChange({ target: box() });
  assert.deepEqual(pressed(), ['false', 'false', 'false'], 'a chip left pressed over the person\'s typing');
  assert.equal(codeLabel(card()), 'Code it', 'Code it names a date that is not whole');
  box().value = OWN_TYPED;
  view.page.onChange({ target: box() });
  assert.equal(codeLabel(card()), 'Code it for Nov 14, 2026');
  view.page.onClick({ target: card().querySelector('[data-card="code"]') });
  await pause();
  const sent = view.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => [call.json.items[0].service_date, call.json.items[0].chosen]);
  assert.deepEqual(sent, [[TYPED, 'typed']], 'Code it did not send how the date was chosen');
  // a chip's date sent: its kind - the readings' suggestion, a reading's date
  for (const [date, chosen] of [['2026-09-12', 'suggested'], ['2026-07-11', 'reading']]) {
    const other = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), cardDoc());
    other.page.onClick({ target: other.card().querySelector(`[data-card="pick"][data-date="${date}"]`) });
    other.page.onClick({ target: other.card().querySelector('[data-card="code"]') });
    await pause();
    assert.deepEqual(other.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => [call.json.items[0].service_date, call.json.items[0].chosen]),
      [[date, chosen]]);
  }
});

test('D809 (2), R16-CARD-3 and R16-PAGEMERGE-2: the box takes only what the person types - a text box with month/day/year, a whole date or nothing, a number pad on a phone, nothing remembered; never a date field, its picker or its default', async () => {
  const card = dom(bulk.cardMarkup(cardDoc()));
  const box = card.one('input#needDate');
  assert.equal(box.attr('type'), 'text', 'the box is a date field: its picker opens on today and one Enter takes it');
  assert.deepEqual([box.attr('inputmode'), box.attr('autocomplete'), box.attr('placeholder')], ['numeric', 'off', 'MM/DD/YYYY']);
  assert.match(card.one('label.bulk-card-date').text, /^Date of service \(month\/day\/year\)/, 'the box does not name its format');
  for (const [typed, day] of [['11/14/2026', '2026-11-14'], ['11142026', '2026-11-14'], ['1/2/2026', '2026-01-02'],
    ['11-14-2026', '2026-11-14'], ['11.14.2026', '2026-11-14'], [' 11 / 14 / 2026 ', '2026-11-14'], ['2026-11-14', '2026-11-14'],
    ['11/14', ''], ['11/14/26', ''], ['02/30/2026', ''], ['13/01/2026', ''], ['1114', ''], ['today', ''], ['', ''],
    ['11/14/2026/', ''], ['111420266', '']]) {
    assert.equal(bulk.boxDay(typed), day, `${JSON.stringify(typed)} read as ${JSON.stringify(bulk.boxDay(typed))}`);
  }
  // a date not whole sends nothing: said, the focus in the box
  const view = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), cardDoc());
  const input = view.card().querySelector('#needDate');
  input.value = '11/14';
  view.page.onChange({ target: input });
  view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
  await pause();
  assert.equal(view.reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0, 'a date not whole was sent');
  assert.equal(view.card().querySelector('#needStatus').text, bulk.CARD_DATE_TEXT);
  assert.ok(view.doc.active === view.card().querySelector('#needDate'));
});

test('D809 (3), R16-CARD-4 and R16-PAGEMERGE-1: the empty-box words are right for every card - a reading\'s date to choose only where one is offered, the person\'s own where it is, neither on a card with none - and cleared once met by a pick or a whole date typed; the room they took stays, so nothing moves on a pick', async () => {
  const press = async view => {
    view.page.onClick({ target: view.card().querySelector('[data-card="code"]') });
    await pause();
    return view.card().querySelector('#needStatus');
  };
  const none = { suggested: null, found: [] };
  for (const [what, read, words] of [['unsure', {}, bulk.CARD_DATE_TEXT], ['no date', { ...none, reason: 'no_date' }, bulk.CARD_DATE_ONLY],
    ['held', { ...none, reason: 'hold' }, bulk.CARD_DATE_ONLY], ['busy', { ...none, reason: 'busy', again: true }, bulk.CARD_DATE_ONLY]]) {
    const view = cardView(() => ({ status: 200, body: { results: [] } }), cardDoc({}, read));
    assert.equal((await press(view)).text, words, `${what}: the words ask for what the card does not offer`);
  }
  assert.equal(bulk.CARD_DATE_ONLY, 'Enter the whole date of service (month, day and full year) first.');
  assert.equal(bulk.CARD_DATE_OWN, 'Enter the whole date of service (month, day and full year), or choose your date, first.');
  // the reasons that told the person to press Code it with the box empty now ask for the date first
  assert.equal(bulk.REASONS.billing, 'The date was read, but coding could not start for billing. Choose its date, then Code it once billing allows it.');
  assert.equal(bulk.REASONS.not_started, 'The date was read, but coding could not start. Choose its date, then Code it to start coding.');
  // met by a pick: cleared, its room kept (data-said), the pick said in the live region
  const view = cardView(() => ({ status: 200, body: { results: [] } }), cardDoc());
  const status = await press(view);
  assert.ok(status.hasAttribute('data-said'), 'the words\' room is not kept');
  view.page.onClick({ target: view.card().querySelector('[data-card="pick"]') });
  assert.equal(view.card().querySelector('#needStatus').text, '', 'the words stay once met by a pick');
  assert.ok(view.card().querySelector('#needStatus').hasAttribute('data-said'), 'the room went with the words: the card moves on a pick');
  // ... and by a whole date typed
  const typed = cardView(() => ({ status: 200, body: { results: [] } }), cardDoc());
  await press(typed);
  const box = typed.card().querySelector('#needDate');
  box.value = '11/1';
  typed.page.onChange({ target: box });
  assert.equal(typed.card().querySelector('#needStatus').text, bulk.CARD_DATE_TEXT, 'control: not met by a date not whole');
  box.value = OWN_TYPED;
  typed.page.onChange({ target: box });
  assert.equal(typed.card().querySelector('#needStatus').text, '', 'the words stay once met by a date typed');
  // (static) what a pick changes takes no room of its own: a chip pressed keeps its size, Code it its room for any date
  const css = fs.readFileSync(require('node:path').join(__dirname, '..', '..', 'studio', 'static', 'studio', 'bulk.css'), 'utf8');
  const pressedRule = /\.chip\[aria-pressed="true"\]\s*\{([^}]*)\}/.exec(css);
  assert.ok(pressedRule && !/(?:^|;)\s*(?:padding|margin|border-width|font|width|height)/.test(pressedRule[1]), 'a chip pressed changes its size');
  assert.match(css, /\[data-card="code"\]\s*\{[^}]*min-width:[^}]*min-height:/, 'Code it keeps no room for the longest date it names');
  // ... counted in line heights, never em: Chrome's minimum font size outgrows em (my attack on repair 16: 16em held
  // 240 px whatever the font; "Code it for Sep 12, 2026" took 252.6 px at 16 px and 279.9 px at 18 px)
  const codeRule = /\[data-card="code"\]\s*\{([^}]*)\}/.exec(css)[1];
  assert.doesNotMatch(codeRule, /min-width:[^;]*\d(?:\.\d+)?em\b/, 'Code it\'s room counted in em: Chrome\'s minimum font size outgrows it');
  assert.match(codeRule, /min-width:\s*min\(100%,\s*\d+(?:\.\d+)?lh\)/, 'Code it\'s room not counted in line heights');
  assert.match(css, /\.bulk-card-status\[data-said\]\s*\{\s*min-height:/, 'the empty-box words keep no room');
});

test('D809 (4), R16-CARD-5: a double press on Code it with the box empty leaves the focus in the box, as a single press does - the second click\'s own press took it back to Code it', async () => {
  for (const [what, read] of [['unsure', {}], ['no date', { suggested: null, found: [], reason: 'no_date' }]]) {
    const view = cardView(() => ({ status: 200, body: { results: [] } }), cardDoc({}, read));
    const code = view.card().querySelector('[data-card="code"]');
    view.page.onClick({ target: code, detail: 1 });
    await pause();
    assert.ok(view.doc.active === view.card().querySelector('#needDate'), `${what}: control - one press puts the focus in the box`);
    view.doc.active = code;  // the second press of the gesture: its mousedown's own focus, before its click
    view.page.onClick({ target: code, detail: 2 });
    await pause();
    assert.ok(view.doc.active === view.card().querySelector('#needDate'), `${what}: the focus left on Code it after a double press`);
    view.doc.active = code;
    view.page.onClick({ target: code, detail: 3 });
    assert.ok(view.doc.active === view.card().querySelector('#needDate'), `${what}: ... and after a triple one`);
    assert.equal(view.reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0, `${what}: a date was sent`);
    assert.equal(view.doc.focuses.at(-1).options?.preventScroll, true, `${what}: the focus moved the page`);
  }
  // control: a whole date in the box - the second click of the gesture is no choice, and moves nothing
  const view = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), cardDoc());
  const box = view.card().querySelector('#needDate');
  box.value = OWN_TYPED;
  view.page.onChange({ target: box });
  const code = view.card().querySelector('[data-card="code"]');
  view.doc.active = code;
  view.page.onClick({ target: code, detail: 2 });
  await pause();
  assert.ok(view.doc.active === code, 'control: a second click moved the focus with a whole date in the box');
  assert.equal(view.reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0, 'control: the second click sent a date');
});

// --- the lead's D813 (repair 16b; a second opinion on repair 16's card, checked against its code at dcad71d61) ----------
// (1) after a page-made redraw nothing on the card has focus - the focus goes to the card's note or heading (the place
// it marks data-land), never a control or the box, so a held Enter, a key's repeat or typing in flight never acts on it;
// (2) the "Your date" chip: the same document only, only a whole date the person typed on it, restored exactly as typed,
// a pressed suggestion never coming back as theirs, on its own reserved line so the readings' dates keep their places,
// its words saying what it is, the focus left on it when pressed; (4) a checkable send: each date with the record of the
// press that sent it; (5) a future date refused on the page too
const D813_READ = { found: [{ date: '2026-09-16', quote: 'DOS 09/16/2026', read: 'b' }] };
const landedOn = h => {
  const at = h.page.active?.isConnected ? h.page.active : null;  // an element no longer on the page holds no focus (a browser's body)
  return { id: at?.id || null, land: Boolean(at?.hasAttribute?.('data-land')), inCard: Boolean(at && h.card()?.contains?.(at)),
    control: ['button', 'input', 'select', 'textarea'].includes(at?.tag) };
};
const readingChips = h => h.card().querySelectorAll('.bulk-chips [data-card="pick"]').map(el => [el.id, el.getAttribute('data-date')]);

test('D813 (1): after a page-made redraw nothing on the card has focus - the poll after a press refused as it waits no more (the focus on the reading\'s Stop, on the refusal said, or lost), the act\'s own read after one refused as changed, another document, the route back while its act goes - the focus is on the card\'s note or heading, never a control or the box; a key in flight then reaches nothing of the card', async t => {
  const notWaiting = async (h, focus) => {
    h.focusBox();
    h.key(OWN_TYPED);
    h.docs.set(A, readingDoc());
    h.dates.push({ id: A, outcome: 'refused', reason: 'not_waiting', error: NOT_WAITING_WORDS });
    await h.press('needSkip');
    const stop = h.q('[data-action="stop"]');
    assert.ok(h.card() === null && stop && h.q('[data-date-note]'), 'control: the refusal said where the card was, the reading\'s Stop drawn');
    if (focus === 'stop') stop.focus();  // the person takes the reading's Stop
    else if (focus === 'note') h.q('[data-date-note]').focus();
    else h.page.active = null;
    h.docs.set(A, served(A, { read: D813_READ }));
    await h.tick(60000);  // the reading's poll: it waits again - the card drawn anew by the page
    return 'needStatus';  // the card's note: it says what came of the press
  };
  const paths = {
    'not waiting, the poll, the focus on the reading\'s Stop': h => notWaiting(h, 'stop'),
    'not waiting, the poll, the focus on the refusal said': h => notWaiting(h, 'note'),
    'not waiting, the poll, the focus lost': h => notWaiting(h, 'lost'),
    'changed, its own read': async h => {
      h.focusBox();
      h.key(OWN_TYPED);
      h.docs.set(A, served(A, { read: D813_READ }));
      h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
      await h.press('needCode');
      return 'needStatus';
    },
    // ... and with the focus left on the control pressed, as the card was drawn (a focus the page would put back by its
    // id): never on the card drawn anew's own Code it
    'changed, its own read, the focus left on Code it': async h => {
      h.focusBox();
      h.key(OWN_TYPED);
      h.docs.set(A, served(A, { read: D813_READ }));
      const post = h.hold(call => call.url === bulk.DATES_URL);
      h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
      h.made.onClick({ target: h.q('#needCode') });
      await settle();
      h.page.active = h.q('#needCode');  // (out of use while its act goes: a focus the draw would put back by id)
      post.open();
      await settle(); await settle(); await settle(); await settle();
      return 'needStatus';
    },
    'another document': async h => {
      h.focusBox();
      h.key(OWN_TYPED);
      h.docs.set(B, served(B));
      h.page.active = h.q('#needCode');  // the person's last press, on this card
      await h.route(`#doc/${B}`);
      assert.equal(h.card()?.getAttribute('data-date-card'), B, 'control: the other document\'s card drawn');
      return 'needDateTitle';  // a card with nothing said: its heading
    },
    'the route back while its act goes': async h => {
      h.focusBox();
      h.key(OWN_TYPED);
      h.hold(call => call.url === bulk.DATES_URL);
      h.dates.push({ id: A, outcome: 'started' });
      h.made.onClick({ target: h.q('#needCode') });
      await settle();
      await h.route('#documents');
      await h.route(`#doc/${A}`);
      assert.ok(h.card() !== null && !h.inUse(), 'control: the card drawn anew while its act goes');
      return 'needStatus';
    },
  };
  for (const [name, run] of Object.entries(paths)) {
    await t.test(name, async st => {
      await withCardPage(st, served(A), async h => {
        const want = await run(h);
        assert.ok(h.card() !== null, 'control: a card drawn');
        const at = landedOn(h);
        assert.equal(at.control, false, `${name}: a control of the card drawn anew has the focus (${at.id})`);
        assert.deepEqual([at.id, at.land, at.inCard], [want, true, true], `${name}: the focus is not on the card's own place for it`);
        assert.equal(h.page.focuses.at(-1)?.options?.preventScroll, true, `${name}: the focus moved the page`);
        const before = h.sent().length;
        assert.equal(h.key('1'), false, `${name}: a key in flight reached the card's box`);
        assert.equal(h.sent().length, before, `${name}: a key in flight sent something`);
        if (h.inUse()) assert.equal(h.box().value, '', `${name}: the card drawn anew holds a date`);
      });
    });
  }
});

test('D813 (1) (static): the card marks the one place the page lands the focus on when it draws it anew - its note when it says something, else its heading, which takes the focus', () => {
  const fresh = dom(bulk.cardMarkup(cardDoc(), { keep: 1 }));
  assert.deepEqual(fresh.all('[data-land]').map(el => el.attr('id')), ['needDateTitle'], 'a card with nothing said lands on its heading');
  assert.equal(fresh.one('#needDateTitle').attr('tabindex'), '-1', 'the heading takes no focus');
  const said = dom(bulk.cardMarkup(cardDoc(), { keep: 1, status: CHANGED_WORDS }));
  assert.deepEqual(said.all('[data-land]').map(el => el.attr('id')), ['needStatus'], 'a card that says something lands on its note');
});

test('D813 (2): the person\'s own date - only a whole date they typed on this document, restored exactly as typed, on a line of its own kept on every card so the readings\' dates keep their places, its words saying what it is, the focus left on it when pressed', async t => {
  for (const typed of ['11/14/2026', '11142026', '11-14-2026', '2026-11-14', ' 11 / 14 / 2026']) {
    await t.test(`typed ${JSON.stringify(typed)}`, async st => {
      await withCardPage(st, served(A, { read: D813_READ }), async h => {
        const line = () => h.q('[data-date-card] #needOwnLine');
        assert.ok(line() && line().querySelectorAll('button').length === 0, 'no line kept for the person\'s date on the first draw');
        const chips = readingChips(h);
        assert.deepEqual(chips.map(([id]) => id), ['needPick1', 'needPick2'], 'control: the readings\' dates numbered among themselves');
        h.focusBox();
        h.key(typed);
        h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
        await h.press('needCode');  // refused as changed: the act's own read draws the card anew
        const own = h.q('[data-date-card] #needOwn');
        assert.ok(own && line()?.contains?.(own), 'the person\'s date is not on its own line');
        assert.equal(own.text, `You typed ${typed} before this file changed.`, 'the person\'s date does not say what it is');
        assert.deepEqual(readingChips(h), chips, 'the readings\' dates moved, or were renumbered, beside the person\'s');
        assert.equal(h.q('.bulk-chips-label')?.text, 'The readings:');
        assert.equal(h.box().value, '', 'control: the card drawn anew holds a date');
        h.made.onClick({ target: own });
        assert.equal(h.box().value, typed, 'the person\'s date was not put back exactly as typed');
        assert.ok(h.page.active === own, 'the focus did not stay on the person\'s date pressed');
        assert.equal(own.getAttribute('aria-pressed'), 'true');
        await h.press('needCode');
        assert.deepEqual(h.sent().at(-1).map(item => [item.service_date, item.chosen]), [[TYPED, 'own']]);
      });
    });
  }
  // a pressed suggestion never comes back as the person's own: picked; picked and edited back to itself; picked and
  // edited into another date (the person's keys over a chip's words: no date they typed whole); and typed, then a
  // suggestion picked over it - the typed one comes back
  for (const [how, own] of [['picked', null], ['picked, edited back to itself', null], ['picked, edited into another date', null],
    ['typed, then the suggestion picked over it', '11/14/2026'], ['picked, the box emptied, then typed whole', '11/14/2026']]) {
    await t.test(how, async st => {
      await withCardPage(st, served(A, { read: D813_READ }), async h => {
        const pick = () => h.made.onClick({ target: h.q('[data-card="pick"][data-chosen="suggested"]') });
        if (how.startsWith('typed')) { h.focusBox(); h.key(OWN_TYPED); }
        pick();
        assert.equal(h.box().value, '09/12/2026', 'control: the suggestion picked');
        h.focusBox();
        if (how === 'picked, edited back to itself') { h.key('09/12/202'); h.key('09/12/2026'); }
        if (how === 'picked, edited into another date') { h.key('09/12/202'); h.key('09/12/2027'); }
        if (how === 'picked, the box emptied, then typed whole') { h.key(''); h.key(OWN_TYPED); }
        h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
        await h.press('needCode');
        const chip = h.q('[data-date-card] #needOwn');
        assert.equal(chip ? chip.text : null, own === null ? null : `You typed ${own} before this file changed.`,
          `${how}: a date the person did not type whole came back as theirs, or theirs was lost`);
      });
    });
  }
  // drawn again while its act goes - after the route back, or by a route to it where it stands (its memory drawn again
  // in place) - with nothing of the file changed: its words say the card was drawn again (my own attack's A16b-4)
  for (const how of ['the route back', 'a route to it where it stands']) {
    await t.test(`drawn again while its act goes: ${how}`, async st => {
      await withCardPage(st, served(A, { read: D813_READ }), async h => {
        h.focusBox();
        h.key(OWN_TYPED);
        const post = h.hold(call => call.url === bulk.DATES_URL);
        h.dates.push({ id: A, outcome: 'refused', reason: 'unchecked', error: 'Nothing was done: the card did not show this date as chosen on it when Code it was pressed. Check the date, then press Code it again.' });
        h.made.onClick({ target: h.q('#needCode') });
        await settle();
        const first = h.card();
        if (how === 'the route back') await h.route('#documents');
        await h.route(`#doc/${A}`);
        assert.ok(h.card() !== null && h.card() !== first && !h.inUse(), 'control: the card drawn again while its act goes');
        post.open();
        await settle(); await settle(); await settle();
        assert.ok(h.inUse() && h.box().value === '', 'control: the card in use again, its box empty');
        const chip = h.q('[data-date-card] #needOwn');
        assert.equal(chip ? chip.text : null, `You typed ${OWN_TYPED} before this card was drawn again.`,
          `${how}: the person's date does not say what happened to the card`);
      });
    });
  }
  // the same document only: never on another document's card, nor on a later visit of this one
  await t.test('another document, and a later visit', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      h.focusBox();
      h.key(OWN_TYPED);
      h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
      await h.press('needCode');
      assert.ok(h.q('#needOwn'), 'control: the person\'s date on this document\'s card drawn anew');
      h.docs.set(B, served(B));
      await h.route(`#doc/${B}`);
      assert.equal(h.card()?.getAttribute('data-date-card'), B);
      // (the page's elements never handed to assert.equal: a failure's report would print the whole page - REPAIR-13)
      assert.equal(Boolean(h.q('#needOwn')), false, 'the person\'s date followed the card to another file');
      await h.route(`#doc/${A}`);
      assert.equal(Boolean(h.q('#needOwn')), false, 'the person\'s date came back on a later visit');
    });
  });
});

test('D813 (2) (static): the line for the person\'s own date is kept on every card that takes a date, empty until they typed one - so nothing moves when it is drawn; a closed practice\'s card has none', () => {
  const open = dom(bulk.cardMarkup(cardDoc(), { keep: 1 }));
  assert.ok(open.one('#needOwnLine') && open.all('#needOwnLine button').length === 0);
  const closed = dom(bulk.cardMarkup(cardDoc({}, { reason: 'closed', suggested: null, found: [] }), { keep: 1 }));
  assert.equal(closed.one('#needOwnLine'), null, 'a card that takes no date keeps a line for one');
  const css = fs.readFileSync(require('node:path').join(__dirname, '..', '..', 'studio', 'static', 'studio', 'bulk.css'), 'utf8');
  assert.match(css, /\.bulk-own\s*\{[^}]*min-height:/, 'the person\'s date has no room kept');
});

test('D813 (4): Code it sends the record of its press beside the date - the draw it is sent from and the draw the date entered the box in, the time since the page last drew the card anew (none for a card a route drew) and since a chip last filled the box, the input that pressed and its repeat flag, and its own text', async t => {
  await withCardPage(t, served(A, { read: D813_READ }), async h => {
    const draw = () => Number(h.card().getAttribute('data-draw'));
    const first = draw();
    assert.ok(Number.isInteger(first) && first >= 1, 'the card carries no draw number');
    h.focusBox();
    h.key(OWN_TYPED);
    let code = h.q('#needCode');
    h.made.onInput({ type: 'pointerup', target: code, pointerType: 'touch', repeat: false });
    h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
    h.made.onClick({ target: code, detail: 1 });
    await settle(); await settle(); await settle();
    const [one] = h.sent().at(-1);
    assert.deepEqual([one.service_date, one.chosen, Object.keys(one.press).sort()],
      [TYPED, 'typed', ['drawn', 'entered', 'event', 'pointer', 'repeat', 'since_fill_ms', 'since_redraw_ms', 'text']]);
    assert.deepEqual([one.press.drawn, one.press.entered, one.press.event, one.press.pointer, one.press.repeat, one.press.since_fill_ms, one.press.text],
      [first, first, 'pointerup', 'touch', false, null, 'Code it for Nov 14, 2026']);
    assert.equal(one.press.since_redraw_ms, null, 'a card a route drew is timed as one the page drew anew');
    // refused as changed: the card drawn anew is another draw; the person's own date put back by its chip, then Code it
    // by Enter held - its repeat
    const second = draw();
    assert.ok(second > first, 'the card drawn anew kept its draw number');
    h.made.onClick({ target: h.q('#needOwn'), detail: 1 });
    code = h.q('#needCode');
    h.made.onInput({ type: 'keydown', target: code, key: 'Enter', repeat: true });
    h.dates.push({ id: A, outcome: 'started' });
    h.made.onClick({ target: code, detail: 0 });
    await settle(); await settle(); await settle();
    const [two] = h.sent().at(-1);
    assert.deepEqual([two.chosen, two.press.drawn, two.press.entered, two.press.event, two.press.pointer, two.press.repeat, two.press.text],
      ['own', second, second, 'keydown', '', true, 'Code it for Nov 14, 2026']);
    assert.ok(Number.isInteger(two.press.since_fill_ms) && two.press.since_fill_ms >= 0, 'the chip\'s fill is not timed');
    assert.ok(Number.isInteger(two.press.since_redraw_ms) && two.press.since_redraw_ms >= 0, 'the page\'s redraw is not timed');
  });
  // an activation with no key or pointer before it (an assistive technology's, a script's): a click; a date in the box
  // that entered it in no draw of the person's: no draw named - the server refuses it
  const view = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), cardDoc());
  const box = view.card().querySelector('#needDate');
  box.value = OWN_TYPED;
  view.page.onChange({ target: box });
  view.page.onClick({ target: view.card().querySelector('[data-card="code"]'), detail: 0 });
  await pause();
  // (restated for the lead's D817 (E): a date in the box with no input of the person's is never sent unnamed - the press
  // sends nothing and names it; the next press sends it, entered on the drawing it was named on)
  const other = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), cardDoc());
  const unwritten = other.card().querySelector('#needDate');
  unwritten.value = OWN_TYPED;  // in the box with no input of the person's
  other.page.onClick({ target: other.card().querySelector('[data-card="code"]'), detail: 1 });
  await pause();
  const sent = call => call.json.items[0].press;
  assert.deepEqual(view.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => [sent(call).event, sent(call).entered === sent(call).drawn]),
    [['click', true]]);
  assert.deepEqual(other.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => [sent(call).entered, sent(call).text]),
    [], 'a date the person never entered is sent, or sent with Code it not naming it');
  assert.equal(codeLabel(other.card()), 'Code it for Nov 14, 2026', 'the date sent next is not named first');
  other.page.onClick({ target: other.card().querySelector('[data-card="code"]'), detail: 1 });
  await pause();
  assert.deepEqual(other.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => [sent(call).entered === sent(call).drawn, sent(call).text]),
    [[true, 'Code it for Nov 14, 2026']], 'a date named on Code it was not sent by the next press');
});

test('D813 (5): a future date is refused on the page too - Code it names no date later than today and sends nothing for one, saying so; today\'s is named and sent', async () => {
  const pad = n => String(n).padStart(2, '0');
  const local = days => {
    const at = new Date();
    at.setDate(at.getDate() + days);
    return { iso: `${at.getFullYear()}-${pad(at.getMonth() + 1)}-${pad(at.getDate())}`, typed: `${pad(at.getMonth() + 1)}/${pad(at.getDate())}/${at.getFullYear()}` };
  };
  const view = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), cardDoc());
  const box = view.card().querySelector('#needDate');
  box.value = local(1).typed;
  view.page.onChange({ target: box });
  assert.equal(codeLabel(view.card()), 'Code it', 'Code it names a date later than today');
  view.page.onClick({ target: view.card().querySelector('[data-card="code"]'), detail: 1 });
  await pause();
  assert.equal(view.reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0, 'a future date was sent');
  assert.equal(view.card().querySelector('#needStatus').text, 'A date of service cannot be later than today.');
  assert.ok(view.doc.active === view.card().querySelector('#needDate'), 'the focus was not put in the box');
  box.value = local(0).typed;
  view.page.onChange({ target: box });
  assert.match(codeLabel(view.card()), /^Code it for /, 'Code it does not name today');
  view.page.onClick({ target: view.card().querySelector('[data-card="code"]'), detail: 1 });
  await pause();
  assert.deepEqual(view.reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => call.json.items[0].service_date), [local(0).iso]);
});

// --- the lead's D817 (repair 17; REFUTE-17 on 0a1f80fc2): the page's share of (A)-(E) and (G) ------------------------------
// (the positions themselves - the room on every draw, grown from what stood at that draw alone - are measured in real
// Chromium: tests/test_room_browser.py)

// a card on a page of its own, its clock the test's (``now.ms``): the page's today and the times its record carries
function clockedView(answers, now, doc = cardDoc()) {
  const reg = registry(answers);
  reg.part = () => {};
  reg.refresh = async () => {};
  const page = live.page();
  const made = bulk.createBulk({ registry: reg, location: { hash: `#doc/${doc.id}` }, random: RANDOM, Form: FakeForm,
    setTimer: () => 1, clearTimer: () => {}, screen: page.screen, clock: () => now.ms });
  made.start(null);
  page.slot.innerHTML = made.cardPart(doc);
  return { reg, doc: page, page: made, card: () => page.slot.querySelector('[data-date-card]') };
}
const pad2 = n => String(n).padStart(2, '0');
const localOf = ms => { const at = new Date(ms); return { iso: `${at.getFullYear()}-${pad2(at.getMonth() + 1)}-${pad2(at.getDate())}`, typed: `${pad2(at.getMonth() + 1)}/${pad2(at.getDate())}/${at.getFullYear()}` }; };
// the card's words when Code it pressed does not name the box's date (D817 (E)), written out
const staleWords = day => `Code it now names ${day}. Check the date, then press Code it again.`;
const dateSends = reg => reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => call.json.items[0]);

test('D817 (A), R17-CARD-1: the room on every draw of a bulk document\'s page - the reading page a route draws keeps the card\'s room, so the card the poll draws there is a page-made redraw: grown from what stood, and its press timed since that redraw', async t => {
  await withCardPage(t, readingDoc(), async h => {
    assert.ok(h.q('[data-action="stop"]') && h.card() === null, 'control: the reading page a route drew, its Stop');
    assert.ok(h.q(`[data-room="${A}"]`), 'the reading page a route drew keeps no room for what the page draws there next');
    h.docs.set(A, served(A, { read: D813_READ }));
    await h.tick(60000);  // the reading's poll: the readings ended - the card drawn by the page where the reading stood
    assert.ok(h.card() !== null, 'control: the poll drew the card');
    h.focusBox();
    h.key(OWN_TYPED);
    h.dates.push({ id: A, outcome: 'started' });
    await h.press('needCode');
    const [item] = h.sent().at(-1);
    assert.ok(Number.isInteger(item.press.since_redraw_ms) && item.press.since_redraw_ms >= 0,
      `the card the poll drew where the reading stood is not timed as a page-made redraw: ${JSON.stringify(item.press)}`);
  });
});

test('D817 (A), R17-CARD-4: what stood is measured before the page writes anything of the document - a read\'s draw measures before it writes the heading, a route before it writes its loading view or the page', async t => {
  await withCardPage(t, readingDoc(), async h => {
    const seen = [];
    app.registry().part(() => { seen.push(h.q('#reviewHead')?.innerHTML ?? ''); return ''; }, null, () => { seen.push(`route:${h.q('#main')?.innerHTML ?? ''}`); });
    const heading = h.q('#reviewHead').innerHTML;
    assert.match(heading, /Reading the date of service/, 'control: the reading\'s heading');
    h.docs.set(A, served(A, { read: D813_READ }));
    await h.tick(60000);  // the poll: the heading becomes the waiting document's
    assert.match(h.q('#reviewHead').innerHTML, /Date of service needed/, 'control: the heading changed');
    assert.equal(seen.at(-1), heading, 'the parts measured the page after its heading was written anew');
    await h.route('#documents');
    assert.equal(seen.some(item => item.startsWith('route:')), false, 'control: a route to the list asks the parts nothing');
    const list = h.q('#main').innerHTML;
    await h.route(`#doc/${A}`);
    assert.equal(seen.filter(item => item.startsWith('route:')).at(-1), `route:${list}`,
      'a route to a document did not ask the parts what stood before its loading view');
  });
});

test('D817 (B), R17-CARD-3: a pressed suggestion never returns as the person\'s, however it comes back - select-all and Delete then Undo, Backspace then Undo, Undo then Redo, the same digits typed again, edited away and back: a whole date in the box equal to a date a chip filled on this drawing is that chip\'s, shown pressed, sent as its choice - never \'typed\', never offered as theirs', async t => {
  const ways = {
    'select-all and Delete, then Undo': (h, text) => { h.key(''); h.key(text); },
    'Backspace, then Undo': (h, text) => { h.key(text.slice(0, -1)); h.key(text); },
    'Undo, then Redo': (h, text) => { h.key(''); h.key(text); h.key(''); h.key(text); },
    'the same digits typed again': (h, text) => { h.key(''); h.key(text.replace(/\//g, '')); },
    'edited away and back': (h, text) => { h.key(text.slice(0, -1)); h.key(`${text.slice(0, 3)}14${text.slice(5)}`); h.key(text.slice(0, -1)); h.key(text); },
  };
  for (const [how, back] of Object.entries(ways)) {
    for (const kind of ['suggested', 'reading']) {
      await t.test(`${how}: the ${kind} chip`, async st => {
        await withCardPage(st, served(A, { read: D813_READ }), async h => {
          const chip = () => h.q(`[data-date-card] [data-card="pick"][data-chosen="${kind}"]`);
          const date = chip().getAttribute('data-date');
          h.made.onClick({ target: chip(), detail: 1 });
          h.focusBox();
          back(h, bulk.boxText(date));
          assert.equal(bulk.boxDay(h.box().value), date, 'control: the chip\'s date back in the box');
          assert.equal(chip().getAttribute('aria-pressed'), 'true', `${how}: the chip whose date is in the box is not shown pressed`);
          assert.equal(codeLabel(h.card()), `Code it for ${bulk.dayText(date)}`);
          h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
          await h.press('needCode');
          const [item] = h.sent().at(-1);
          assert.deepEqual([item.service_date, item.chosen, item.press.entered === item.press.drawn], [date, kind, true],
            `${how}: the chip's date was sent as another choice than the chip's`);
          assert.equal(Boolean(h.q('[data-date-card] #needOwn')), false, `${how}: the chip's date came back as the person's own`);
        });
      });
    }
  }
  // the control: a date the person typed whole - no chip's - is theirs: sent as typed, offered as theirs
  await t.test('control: a date typed whole', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      h.made.onClick({ target: h.q('[data-card="pick"][data-chosen="suggested"]'), detail: 1 });
      h.focusBox();
      h.key('');
      h.key(OWN_TYPED);
      h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
      await h.press('needCode');
      assert.equal(h.sent().at(-1)[0].chosen, 'typed');
      assert.equal(h.q('[data-date-card] #needOwn')?.text ?? null, `You typed ${OWN_TYPED} before this file changed.`);
    });
  });
});

test('D817 (C), R17-REC-1: since_fill_ms belongs to the drawing - a chip that filled the box on an earlier drawing is never timed on a later one, whatever drew it (a route away and back; the act\'s own read after a refusal as changed); a fill on this drawing is', async t => {
  const pick = h => h.made.onClick({ target: h.q('[data-date-card] [data-card="pick"][data-chosen="suggested"]'), detail: 1 });
  const typedPress = async h => {
    h.focusBox();
    h.key(OWN_TYPED);
    h.dates.push({ id: A, outcome: 'started' });
    await h.press('needCode');
    return h.sent().at(-1)[0].press;
  };
  await t.test('a route away and back', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      pick(h);
      await h.route('#documents');
      await h.route(`#doc/${A}`);
      assert.equal(h.box().value, '', 'control: the card drawn again, its box empty');
      assert.equal((await typedPress(h)).since_fill_ms, null, 'a chip\'s fill on an earlier drawing was timed on this one');
    });
  });
  await t.test('refused as changed, then typed', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      pick(h);
      h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
      await h.press('needCode');
      assert.equal(h.box().value, '', 'control: the card drawn anew, its box empty');
      assert.equal((await typedPress(h)).since_fill_ms, null, 'a chip\'s fill on an earlier drawing was timed on this one');
    });
  });
  await t.test('the card drawn again from its memory while its act went (its own read), then refused and typed', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      pick(h);
      const first = Number(h.card().getAttribute('data-draw'));
      const post = h.hold(call => call.url === bulk.DATES_URL);
      h.dates.push({ id: A, outcome: 'refused', error: 'Synthetic: billing paused.', billing: 'funds' });
      h.made.onClick({ target: h.q('#needCode'), detail: 1 });  // the chip's date sent; the card out of use while it goes
      await settle();
      await app.registry().refresh({ force: true });  // a read of the page's own while it goes: the card drawn again as it was
      await settle(); await settle();
      assert.ok(Number(h.card().getAttribute('data-draw')) > first && !h.inUse(), 'control: the card drawn again from its memory, out of use');
      post.open();
      await settle(); await settle(); await settle();
      assert.ok(h.inUse() && h.box().value === '', 'control: in use again, its box empty');
      assert.equal((await typedPress(h)).since_fill_ms, null, 'a chip\'s fill on an earlier drawing was timed on this one');
    });
  });
  await t.test('control: a chip\'s fill on this drawing, the box then emptied and a date typed', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      pick(h);
      h.focusBox();
      h.key('');
      const press = await typedPress(h);
      assert.ok(Number.isInteger(press.since_fill_ms) && press.since_fill_ms >= 0, 'a chip\'s fill on this drawing is not timed');
    });
  });
});

test('D817 (C), R17-REC-2: a heard key or pointer is used up at every press of Code it - sent or refused on the page - and counts only for the click it caused: a later click with no input of its own (a screen reader\'s, a script\'s) is recorded as a click', async t => {
  const enter = { type: 'keydown', key: 'Enter', repeat: false };
  const space = { type: 'keyup', key: ' ', repeat: false };
  const tomorrow = () => localOf(Date.now() + 86400000).typed;
  for (const [how, input] of [['Enter', enter], ['Space', space]]) {
    for (const refused of ['the box empty', 'a future date']) {
      await t.test(`${how} refused on the page (${refused}), then a click with no input`, async st => {
        await withCardPage(st, served(A, { read: D813_READ }), async h => {
          if (refused === 'a future date') { h.focusBox(); h.key(tomorrow()); }
          const code = h.q('#needCode');
          h.made.onInput({ ...input, target: code });
          h.made.onClick({ target: code, detail: 0 });  // the key's own click: refused on the page
          await settle();
          assert.equal(h.sent().length, 0, 'control: refused on the page');
          h.focusBox();
          h.key(OWN_TYPED);
          h.dates.push({ id: A, outcome: 'started' });
          h.made.onClick({ target: h.q('#needCode'), detail: 0 });  // an activation with no key or pointer of its own
          await settle(); await settle();
          const [item] = h.sent().at(-1);
          assert.deepEqual([item.press.event, item.press.pointer, item.press.repeat], ['click', '', false],
            `a ${how} used up by a press refused on the page counted for a later click`);
        });
      });
    }
  }
  await t.test('a key heard on Code it, then another key before the click: the click is a click', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      h.focusBox();
      h.key(OWN_TYPED);
      const code = h.q('#needCode');
      h.made.onInput({ ...enter, target: code });
      h.made.onInput({ type: 'keydown', key: 'Tab', target: code, repeat: false });
      h.dates.push({ id: A, outcome: 'started' });
      h.made.onClick({ target: code, detail: 0 });
      await settle(); await settle();
      assert.equal(h.sent().at(-1)[0].press.event, 'click', 'a key that caused no click counted for a later one');
    });
  });
  await t.test('control: Enter\'s own click is the key\'s, a pointer\'s its pointer\'s', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      h.focusBox();
      h.key(OWN_TYPED);
      let code = h.q('#needCode');
      h.made.onInput({ type: 'pointerup', target: code, pointerType: 'mouse', repeat: false });
      h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
      h.made.onClick({ target: code, detail: 1 });
      await settle(); await settle(); await settle();
      assert.deepEqual([h.sent().at(-1)[0].press.event, h.sent().at(-1)[0].press.pointer], ['pointerup', 'mouse']);
      h.made.onClick({ target: h.q('#needOwn'), detail: 1 });
      code = h.q('#needCode');
      h.made.onInput({ ...enter, target: code });
      h.dates.push({ id: A, outcome: 'started' });
      h.made.onClick({ target: code, detail: 0 });
      await settle(); await settle();
      assert.equal(h.sent().at(-1)[0].press.event, 'keydown');
    });
  });
});

test('D817 (D), R17-REC-3, R17S-1, R17-PAGEMERGE-1: Code it carries translate="no" and the notranslate class, so a browser\'s page translation leaves its words as the page wrote them; they are written only when they change - never replaced under a press with the same words', async () => {
  const code = dom(bulk.cardMarkup(cardDoc(), { keep: 1 })).one('#needCode');
  assert.equal(code.attr('translate'), 'no', 'Code it is left to a page translation');
  assert.ok(String(code.attr('class')).split(/\s+/).includes('notranslate'), 'Code it has no notranslate class');
  const view = cardView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), cardDoc());
  const box = view.card().querySelector('#needDate');
  const button = () => view.card().querySelector('#needCode');
  box.value = OWN_TYPED;
  view.page.onChange({ target: box });  // the input: its words written
  assert.equal(codeLabel(view.card()), 'Code it for Nov 14, 2026');
  const written = button().children;
  view.page.onChange({ target: box, type: 'change' });  // the box's change, as a press's mousedown takes the focus
  assert.ok(button().children === written, 'Code it\'s words were written again with the same words, under the press');
  view.page.onClick({ target: view.card().querySelector('[data-chosen="suggested"]'), detail: 1 });
  assert.equal(codeLabel(view.card()), 'Code it for Sep 12, 2026', 'control: a chip\'s date written');
  const picked = button().children;
  view.page.onClick({ target: view.card().querySelector('[data-chosen="suggested"]'), detail: 1 });
  assert.ok(button().children === picked, 'the same chip pressed again wrote Code it\'s same words again');
});

test('D817 (E), R17-REC-4, R17-PAGEMERGE-2: a stale label sends nothing - at a press, Code it\'s words that do not name the box\'s date (local midnight passed since they were written, or any other mismatch) send nothing: Code it names the date, the card says to check it and press again, the focus in the box; the next press sends it, its record holding', async t => {
  for (const zone of ['Etc/GMT+8', 'Etc/GMT-13']) {
    await t.test(`local midnight under ${zone}`, async () => {
      const saved = process.env.TZ;
      process.env.TZ = zone;
      try {
        const now = { ms: new Date(2026, 11, 9, 23, 59, 40).getTime() };  // 23:59:40 there
        const view = clockedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), now);
        const box = view.card().querySelector('#needDate');
        const day = localOf(now.ms + 86400000);  // the person's tomorrow: Code it names no date
        box.value = day.typed;
        view.page.onChange({ target: box });
        assert.equal(codeLabel(view.card()), 'Code it', 'control: a future date not named');
        now.ms += 30000;  // past midnight: that date is today now
        const code = view.card().querySelector('#needCode');
        view.page.onInput({ type: 'keydown', key: 'Enter', target: code, repeat: false });
        view.page.onClick({ target: code, detail: 0 });
        await pause();
        assert.deepEqual(dateSends(view.reg), [], 'a date was sent while Code it named none');
        assert.equal(codeLabel(view.card()), `Code it for ${bulk.dayText(day.iso)}`, 'Code it does not name the date it would send');
        assert.equal(view.card().querySelector('#needStatus').text, staleWords(bulk.dayText(day.iso)));
        assert.ok(view.doc.active === box, 'the focus was not put in the box');
        view.page.onInput({ type: 'pointerup', target: code, pointerType: 'mouse', repeat: false });
        view.page.onClick({ target: code, detail: 1 });
        await pause();
        const [sent] = dateSends(view.reg);
        assert.deepEqual([sent?.service_date, sent?.press.text, sent?.press.entered === sent?.press.drawn],
          [day.iso, `Code it for ${bulk.dayText(day.iso)}`, true], 'the next press did not send the date named, its record holding');
      } finally {
        if (saved === undefined) delete process.env.TZ; else process.env.TZ = saved;
      }
    });
  }
  await t.test('any other mismatch: a date put in the box with no input the page heard (a browser\'s own fill)', async () => {
    const now = { ms: Date.now() };
    const view = clockedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), now);
    view.card().querySelector('#needDate').value = OWN_TYPED;  // no input event
    const code = view.card().querySelector('#needCode');
    view.page.onClick({ target: code, detail: 1 });
    await pause();
    assert.deepEqual(dateSends(view.reg), [], 'a date Code it did not name was sent');
    assert.equal(codeLabel(view.card()), 'Code it for Nov 14, 2026');
    assert.equal(view.card().querySelector('#needStatus').text, staleWords('Nov 14, 2026'));
    view.page.onClick({ target: code, detail: 1 });
    await pause();
    const [sent] = dateSends(view.reg);
    assert.deepEqual([sent?.service_date, sent?.press.text, sent?.press.entered === sent?.press.drawn], [TYPED, 'Code it for Nov 14, 2026', true]);
  });
});

test('D817 (G), R17S-3: Don\'t code it and Read again send the record of their press, as Code it does - the drawing pressed on, the drawing a date entered the box in, the times since the page\'s redraw and a chip\'s fill, the input that pressed, its repeat flag and the button\'s own words', async t => {
  await t.test('Read again by Enter', async st => {
    await withCardPage(st, served(A, { read: { ...D813_READ, again: true } }), async h => {
      const draw = Number(h.card().getAttribute('data-draw'));
      const again = h.q('#needAgain');
      h.made.onInput({ type: 'keydown', key: 'Enter', target: again, repeat: true });
      h.dates.push({ id: A, outcome: 'refused', reason: 'changed', error: CHANGED_WORDS });
      h.made.onClick({ target: again, detail: 0 });
      await settle(); await settle(); await settle();
      const [item] = h.sent().at(-1);
      assert.equal(item.read_again, true);
      assert.deepEqual(Object.keys(item.press || {}).sort(), ['drawn', 'entered', 'event', 'pointer', 'repeat', 'since_fill_ms', 'since_redraw_ms', 'text'],
        'Read again sent no record of its press');
      assert.deepEqual([item.press.drawn, item.press.entered, item.press.event, item.press.pointer, item.press.repeat, item.press.text, item.press.since_redraw_ms],
        [draw, null, 'keydown', '', true, 'Read again', null]);
      // the card drawn anew by the act's own read: Don't code it by a touch, a chip's date in its box
      const second = Number(h.card().getAttribute('data-draw'));
      assert.ok(second > draw, 'control: the card drawn anew');
      h.made.onClick({ target: h.q('[data-chosen="suggested"]'), detail: 1 });
      const skip = h.q('#needSkip');
      h.made.onInput({ type: 'pointerup', target: skip, pointerType: 'touch', repeat: false });
      h.dates.push({ id: A, outcome: 'left_out' });
      h.made.onClick({ target: skip, detail: 1 });
      await settle(); await settle(); await settle();
      const [left] = h.sent().at(-1);
      assert.equal(left.leave_out, true);
      assert.deepEqual([left.press.drawn, left.press.entered, left.press.event, left.press.pointer, left.press.text],
        [second, second, 'pointerup', 'touch', 'Don\'t code it']);
      assert.ok(Number.isInteger(left.press.since_redraw_ms) && Number.isInteger(left.press.since_fill_ms), 'the times are not on Don\'t code it\'s record');
    });
  });
});

// --- repair 17b: the lead's D820 (brief 7's check) and D822 -------------------------------------------------------------

// the card's words for a press whose Code it words are not the page's own (D820 (3)), written out
const LOST_WORDS = 'Nothing was sent: something changed Code it\'s words - usually page translation - so the date could not be confirmed. Turn translation off for this site, then press Code it again.';
const BACK_WORDS = 'Bring it back';
// a left-out document, as GET /api/encounters/<id> serves it to a reviewer (its date_read as it waited, its turns)
const leftDoc = (read = {}, rest = {}) => served(A, { state: 'left_out', state_label: 'Left out: not coded', read: { turns: 1, ...read },
  progress: { message: 'This file was left out when its date of service was asked for, so it is not coded.' }, ...rest });
// a pointer's press of ``el`` as a browser makes it: its pointerdown, what lands between (``between``), its pointerup,
// its click
async function pointerPress(made, el, how = 'mouse', between = () => {}) {
  made.onDown({ type: 'pointerdown', target: el, pointerType: how, clientX: 40, clientY: 40 });
  between();
  made.onInput({ type: 'pointerup', target: el, pointerType: how, repeat: false });
  made.onClick({ target: el, detail: 1 });
  await pause();
}

test('D820 (2), B3 and B1: a press whose Code it words were written between its pointerdown or key and its click sends nothing - Code it names the date, D817 (E)\'s words, the focus in the box; the next press sends; a key press whose words were written before its keydown sends at once', async t => {
  for (const how of ['mouse', 'touch']) {
    await t.test(`${how}: local midnight passes with the box focused, then a press (B3)`, async () => {
      const saved = process.env.TZ;
      process.env.TZ = 'America/New_York';
      try {
        const now = { ms: new Date(2026, 10, 13, 23, 58, 30).getTime() };  // 23:58:30 there, Nov 13
        const view = clockedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), now);
        const box = view.card().querySelector('#needDate');
        box.value = '11/14/2026';  // the person's tomorrow, typed: Code it names no date
        view.page.onChange({ target: box });
        assert.equal(codeLabel(view.card()), 'Code it', 'control: a future date not named');
        view.doc.active = box;
        now.ms += 120000;  // local midnight passed, the box still focused
        const code = view.card().querySelector('#needCode');
        // the press takes the focus from the box: its change, between the pointerdown and the click, names the date now
        await pointerPress(view.page, code, how, () => view.page.onChange({ target: box, type: 'change' }));
        assert.deepEqual(dateSends(view.reg), [], 'the press sent a date Code it did not name when it began');
        assert.equal(codeLabel(view.card()), 'Code it for Nov 14, 2026');
        assert.equal(view.card().querySelector('#needStatus').text, staleWords('Nov 14, 2026'));
        assert.ok(view.doc.active === box, 'the focus was not put in the box');
        await pointerPress(view.page, code, how);
        const [sent] = dateSends(view.reg);
        assert.deepEqual([sent?.service_date, sent?.press.text, sent?.press.entered === sent?.press.drawn, sent?.press.pointer],
          ['2026-11-14', 'Code it for Nov 14, 2026', true, how], 'the next press did not send the date Code it names');
      } finally {
        if (saved === undefined) delete process.env.TZ; else process.env.TZ = saved;
      }
    });
  }
  await t.test('a date typed, the box focused, a press whose change writes nothing: sent at once', async () => {
    const view = clockedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), { ms: Date.now() });
    const box = view.card().querySelector('#needDate');
    box.value = OWN_TYPED;
    view.page.onChange({ target: box });
    const code = view.card().querySelector('#needCode');
    await pointerPress(view.page, code, 'mouse', () => view.page.onChange({ target: box, type: 'change' }));
    assert.deepEqual(dateSends(view.reg).map(item => item.service_date), [TYPED], 'a press whose words were not written under it sent nothing');
  });
  // restated for the lead's D827 (A): the box's change no longer names the date at the Tab, so at midnight Enter meets
  // D817 (E) - nothing sent, the date named - and the next Tab and Enter send it; a key press whose words were written
  // before its keydown (the date typed today) still sends at once (the control this subtest was)
  await t.test('control: Tab then Enter - a key press whose words were written before its keydown sends on its first press; at midnight Code it named no date at the Tab (D827 (A)): D817 (E), then the next Tab and Enter send', async () => {
    const saved = process.env.TZ;
    process.env.TZ = 'America/New_York';
    try {
      const today = clockedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), { ms: new Date(2026, 10, 14, 12, 0, 0).getTime() });
      const todayBox = today.card().querySelector('#needDate');
      todayBox.value = '11/14/2026';
      today.page.onChange({ target: todayBox });
      await tabEnter(today.page, today.card().querySelector('#needCode'), todayBox);
      assert.deepEqual(dateSends(today.reg).map(item => [item.service_date, item.press.event]), [['2026-11-14', 'keydown']],
        'control: a key press whose words were written before its keydown did not send at once');
      const now = { ms: new Date(2026, 10, 13, 23, 58, 30).getTime() };
      const view = clockedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), now);
      const box = view.card().querySelector('#needDate');
      box.value = '11/14/2026';
      view.page.onChange({ target: box });
      now.ms += 120000;
      const code = view.card().querySelector('#needCode');
      await tabEnter(view.page, code, box);
      assert.deepEqual(dateSends(view.reg), [], 'Enter sent a date Code it did not name when the key was pressed');
      assert.equal(codeLabel(view.card()), 'Code it for Nov 14, 2026');
      assert.equal(view.card().querySelector('#needStatus').text, staleWords('Nov 14, 2026'));
      await tabEnter(view.page, code, box);
      assert.deepEqual(dateSends(view.reg).map(item => [item.service_date, item.press.event]), [['2026-11-14', 'keydown']]);
    } finally {
      if (saved === undefined) delete process.env.TZ; else process.env.TZ = saved;
    }
  });
});

test('D820 (3), B5, PAGE-CAUSES: the page tells translation from staleness by its own record - Code it words that are not the page\'s own last-written words send nothing and say so (translation), never written over; the page\'s own words naming another or no date keep D817 (E) exactly - never "reload"', async t => {
  const sends = () => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } });
  const typed = () => {
    const view = clockedView(sends, { ms: Date.now() });
    const box = view.card().querySelector('#needDate');
    box.value = OWN_TYPED;
    view.page.onChange({ target: box });
    return { view, box, code: view.card().querySelector('#needCode') };
  };
  const rewrites = {
    'a translator\'s words in place (B1: another date)': 'Codifíquelo para el 12 de septiembre de 2026',
    'a translator\'s words in place (the same date)': 'Codifíquelo para el 14 de noviembre de 2026',
    'an append-style copy inside Code it (B2)': 'Code it for Nov 14, 2026 / Codifíquelo para el 12 de septiembre de 2026',
    'case folded': 'CODE IT FOR NOV 14, 2026',
  };
  for (const [what, words] of Object.entries(rewrites)) {
    await t.test(what, async () => {
      const { view, box, code } = typed();
      code.textContent = words;  // something rewrote Code it's words
      await pointerPress(view.page, code, 'mouse', () => view.page.onChange({ target: box, type: 'change' }));
      assert.deepEqual(dateSends(view.reg), [], `${what}: sent`);
      assert.equal(view.card().querySelector('#needStatus').text, LOST_WORDS, `${what}: not said as translation`);
      assert.ok(view.card().querySelector('#needStatus').hasAttribute('data-lost'), 'the sentence takes no room of its own');
      assert.equal(code.text, words, `${what}: the page wrote over the words it found, under the press`);
      code.textContent = 'Code it for Nov 14, 2026';  // the translation turned off: the page's own words again
      await pointerPress(view.page, code);
      assert.deepEqual(dateSends(view.reg).map(item => item.service_date), [TYPED], 'with its own words back, the next press did not send');
    });
  }
  await t.test('the page\'s own words naming no date: midnight passed with the box left (D817 (E), never "reload")', async () => {
    const saved = process.env.TZ;
    process.env.TZ = 'Etc/GMT+8';
    try {
      const now = { ms: new Date(2026, 11, 9, 23, 59, 40).getTime() };
      const view = clockedView(sends, now);
      const box = view.card().querySelector('#needDate');
      const day = localOf(now.ms + 86400000);
      box.value = day.typed;
      view.page.onChange({ target: box });
      now.ms += 30000;
      await pointerPress(view.page, view.card().querySelector('#needCode'));
      const said = view.card().querySelector('#needStatus').text;
      assert.equal(said, staleWords(bulk.dayText(day.iso)));
      assert.doesNotMatch(said, /reload|translation/i);
    } finally {
      if (saved === undefined) delete process.env.TZ; else process.env.TZ = saved;
    }
  });
  await t.test('the page\'s own words naming another date: a fill the page did not hear (D817 (E))', async () => {
    const view = clockedView(sends, { ms: Date.now() });
    view.card().querySelector('#needDate').value = OWN_TYPED;  // no input event
    await pointerPress(view.page, view.card().querySelector('#needCode'));
    assert.deepEqual(dateSends(view.reg), []);
    assert.equal(view.card().querySelector('#needStatus').text, staleWords('Nov 14, 2026'));
  });
  await t.test('static: the words, written out', () => {
    assert.equal(bulk.LOST_TEXT, LOST_WORDS);
    assert.match(LOST_WORDS, /^Nothing was sent/);
  });
});

test('D820 (2) and (3) (static): nothing inside Code it takes a press (pointer-events none) and the translation sentence has a room of its own in lines; Code it carries the page\'s own record of its words (data-day), translate="no" and notranslate on the whole button, no element of a date of its own', () => {
  const css = fs.readFileSync(require('node:path').join(__dirname, '..', '..', 'studio', 'static', 'studio', 'bulk.css'), 'utf8');
  assert.match(css, /\.bulk-card \[data-card="code"\] \* \{ pointer-events: none; \}/);
  // (each band of card widths its own lines - measured in Chromium at every width 320-1440 px and minimum fonts 0-24 px:
  // REPAIR-17b.md - the base the narrowest card's)
  // restated for the lead's D827 (E), R18-PAGEMERGE-1: the room FIXED at the press (its height), a translator's longer words
  // scrolling within it - what stands below moves once; and the room of the words a press refused on the page says, one
  // line more in each band (measured: REPAIR-18.md)
  const lost = [...css.matchAll(/(?:@container \(min-width: (\d+)px\) \{ )?\.bulk-card-status\[data-lost\] \{ height: (\d+)lh;( overflow-y: auto;)? \}/g)]
    .map(match => [Number(match[1] || 0), Number(match[2])]);
  assert.deepEqual(lost, [[0, 10], [380, 8], [480, 6], [560, 5], [760, 4]], 'the translation sentence\'s room in lines');
  assert.match(css, /\.bulk-card-status\[data-lost\] \{ height: 10lh; overflow-y: auto; \}/, 'the translation sentence\'s room grows with a translator\'s words');
  assert.doesNotMatch(css, /\[data-lost\][^{]*\{[^}]*min-height/, 'a band of the translation sentence\'s room grows');
  const said = [...css.matchAll(/(?:@container \(min-width: (\d+)px\) \{ )?\.bulk-card-status\[data-said\] \{ min-height: (\d+)lh; \}/g)]
    .map(match => [Number(match[1] || 0), Number(match[2])]);
  assert.deepEqual(said, [[0, 5], [380, 4], [560, 3]], 'the room of the words a press refused on the page says');
  const empty = dom(bulk.cardMarkup(cardDoc(), { keep: 1 })).one('#needCode');
  assert.deepEqual([empty.attr('data-day'), empty.attr('translate'), empty.text], ['', 'no', 'Code it']);
  assert.ok(String(empty.attr('class')).split(/\s+/).includes('notranslate'));
  assert.equal(empty.children.filter(child => typeof child !== 'string').length, 0, 'Code it holds an element of its own');
  const sending = dom(bulk.cardMarkup(cardDoc(), { keep: 1, busy: true, sent: '2026-11-14' })).one('#needCode');
  assert.deepEqual([sending.attr('data-day'), sending.text], ['2026-11-14', 'Code it for Nov 14, 2026']);
});

test('D820 Q2 (1) (static): a left-out document\'s own page draws Bring it back in the card\'s place, below the room, for a person who reviews in its open practice - never for a viewer, a closed practice, or a document of another state', () => {
  const html = bulk.backMarkup(leftDoc(), { keep: 1, draw: 3 });
  const card = dom(html).one('[data-date-card]');
  assert.ok(card, 'no Bring it back drawn');
  assert.equal(card.attr('data-date-card'), A);
  assert.equal(card.attr('data-draw'), '3');
  assert.ok(html.indexOf('data-room=') < html.indexOf('id="needBack"'), 'Bring it back is not drawn below the room');
  const button = card.one('#needBack');
  assert.deepEqual([button.attr('data-card'), button.text, button.attr('type')], ['back', BACK_WORDS, 'button']);
  assert.ok(card.one('#needStatus') && card.one('#needStatus').attr('role') === 'status', 'its outcome has no status place');
  assert.equal(card.one('[data-land]')?.attr('id'), 'needBackTitle', 'the focus would land on a control');
  // BRK-7: offered nowhere but the document's own page - drawn by backMarkup alone (the document page's part), never by a
  // list of Upload many's or the documents list's (app.js)
  const read = file => fs.readFileSync(require('node:path').join(__dirname, '..', '..', 'studio', 'static', 'studio', file), 'utf8');
  assert.equal(read('bulk.js').split('data-card="back"').length - 1, 1, 'Bring it back drawn elsewhere than its page');
  assert.equal(read('app.js').includes('bring_back') || read('app.js').includes('Bring it back'), false);
  for (const [what, doc] of [['a viewer', leftDoc({}, { permissions: { can_review: false } })], ['a closed practice', leftDoc({ reason: 'closed' })],
    ['a waiting document', served(A)], ['a document being read', readingDoc()]]) {
    assert.equal(bulk.backMarkup(doc, { keep: 1 }), '', `${what}: Bring it back drawn`);
  }
});

test('D820 Q2 (1): Bring it back reopens the card - its own act, its press recorded, its page\'s seen - drawn anew EMPTY (no chip pressed, Code it naming no date), the focus on its note; refused as no longer left out, the document drawn as it stands with that act\'s own words (never "not waiting"); refused for a live copy, said in place; never drawn for an automated account; Don\'t code it\'s own read draws it in the card\'s place', async t => {
  await t.test('brought back: the card reopened, empty', async st => {
    await withCardPage(st, leftDoc(), async h => {
      assert.ok(h.q('#needBack') && !h.q('#needCode'), 'control: the left-out page draws Bring it back, no Code it');
      const seen = h.docs.get(A).date_read;
      h.docs.set(A, served(A, { read: { turns: 2 } }));
      h.dates.push({ id: A, outcome: 'brought_back' });
      const back = h.q('#needBack');
      back.focus();  // a press focuses the button it is made on
      h.made.onInput({ type: 'pointerup', target: back, pointerType: 'touch', repeat: false });
      h.made.onClick({ target: back, detail: 1 });
      await settle(); await settle(); await settle();
      const [item] = h.sent().at(-1);
      assert.deepEqual(Object.keys(item).sort(), ['bring_back', 'id', 'press', 'seen'], 'not the act the server takes');
      assert.deepEqual([item.bring_back, item.seen, item.press.text, item.press.event, item.press.pointer, item.press.entered, item.press.since_redraw_ms],
        [true, seen, BACK_WORDS, 'pointerup', 'touch', null, null]);
      assert.ok(Number.isInteger(item.press.drawn) && item.press.drawn >= 1);
      assert.ok(h.card() && h.q('#needCode'), 'the card was not drawn anew');
      assert.equal(h.box().value, '', 'the card brought back has a box filled');
      assert.equal(h.card().querySelectorAll('[data-card="pick"][aria-pressed="true"]').length, 0, 'a chip pressed');
      assert.ok(h.card().querySelectorAll('[data-card="pick"]').length >= 1, 'the readings\' dates not offered again');
      assert.equal(codeLabel(h.card()), 'Code it');
      assert.equal(h.status(), 'Brought back: it waits for its date of service.');
      const at = landedOn(h);
      assert.deepEqual([at.land, at.control], [true, false], `the focus is on a control of the card drawn anew: ${JSON.stringify(at)}`);
    });
  });
  await t.test('refused: no longer left out (another tab brought it back)', async st => {
    await withCardPage(st, leftDoc(), async h => {
      h.docs.set(A, served(A, { read: { turns: 2 } }));
      h.dates.push({ id: A, outcome: 'refused', reason: 'not_left_out', error: 'This document is not left out any more, so it was not brought back. Reload the page.' });
      await h.press('needBack');
      await settle();
      assert.ok(h.card() && h.q('#needCode'), 'the document not drawn as it stands');
      assert.equal(h.status(), 'This document is not left out any more, so it was not brought back. Reload the page.');  // the server's own words
      assert.doesNotMatch(h.status(), /not waiting|no longer waits/, 'a waiting card says it does not wait');
      assert.equal(h.box().value, '');
    });
  });
  await t.test('refused: a live copy of its file', async st => {
    await withCardPage(st, leftDoc(), async h => {
      h.dates.push({ id: A, outcome: 'refused', reason: 'duplicate', document: ID(90),
        error: 'This file is among this practice\'s documents again, as "Synthetic copy", so this one was not brought back: open that document to code it.' });
      await h.press('needBack');
      await settle();
      assert.match(h.status(), /^This file is among this practice's documents again, as "Synthetic copy"/);
      assert.ok(h.q('#needBack') && !h.q('#needBack').disabled, 'Bring it back not in use again');
    });
  });
  await t.test('an automated account: none drawn', async st => {
    await withCardPage(st, leftDoc(), async h => {
      app.state.session = { ...app.state.session, user: { id: ID(1), actor_kind: 'agent' } };
      await h.route('#documents');
      await h.route(`#doc/${A}`);
      assert.equal(h.q('#needBack'), null, 'Bring it back drawn for an automated account');
    });
  });
  await t.test('Don\'t code it: its own read draws Bring it back where the card was - a page-made redraw', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      const first = Number(h.card().getAttribute('data-draw'));
      h.docs.set(A, leftDoc(D813_READ));
      h.dates.push({ id: A, outcome: 'left_out' });
      h.q('#needSkip').focus();
      await h.press('needSkip');
      await settle();
      assert.ok(h.q('#needBack') && Number(h.card().getAttribute('data-draw')) > first, 'Bring it back not drawn in the card\'s place');
      assert.equal(landedOn(h).control, false, 'the focus on a control of the page drawn anew');
      h.dates.push({ id: A, outcome: 'brought_back' });
      h.docs.set(A, served(A, { read: { ...D813_READ, turns: 2 } }));
      await h.press('needBack');
      const [item] = h.sent().at(-1);
      assert.ok(Number.isInteger(item.press.since_redraw_ms), 'Bring it back drawn by the page is not timed as a page-made redraw');
    });
  });
});

test('D822, restated for the lead\'s D827 (D): after a route the room is kept from the one control the route was pressed on - its point, with 12 px around it, so a slow double tap\'s second tap a finger\'s width off meets nothing that fills or sends - never every control of the list that stood; none when no pointer press made the route (a key, Back, a script)', () => {
  const page = live.page();
  page.root.innerHTML = '<main id="main"><a class="document-row" href="#doc/' + A + '">one</a><a class="document-row" href="#doc/' + C + '">two</a><button type="button" data-open="' + B + '">Open</button></main>';
  const address = { hash: '#documents' };
  const made = bulk.createBulk({ registry: registry(() => ({ status: 200, body: {} })), location: address, random: RANDOM, Form: FakeForm,
    setTimer: () => 1, clearTimer: () => {}, screen: page.screen });
  const [rowA, rowC] = page.root.querySelectorAll('a.document-row');
  made.onDown({ type: 'pointerdown', target: rowA, pointerType: 'touch', clientX: 120, clientY: 600 });
  address.hash = `#doc/${A}`;
  made.routeBefore();
  assert.deepEqual(made.state.routeStood, [{ kind: 'route', box: { left: 108, top: 588, right: 133, bottom: 613 } }],
    'the route is not kept from the point it was pressed on, with 12 px around it');
  made.routeBefore();
  assert.deepEqual(made.state.routeStood, [], 'a press used up by its route counted for the next');
  made.onDown({ type: 'pointerdown', target: rowC, pointerType: 'mouse', clientX: 50, clientY: 70 });
  made.routeBefore();  // the hash names A: the press named another route
  assert.deepEqual(made.state.routeStood, []);
  made.onDown({ type: 'pointerdown', target: page.root.querySelector('[data-open]'), pointerType: 'mouse', clientX: 5, clientY: 6 });
  address.hash = `#doc/${B}`;
  made.routeBefore();
  assert.deepEqual(made.state.routeStood.map(item => [item.box.left, item.box.top, item.box.right, item.box.bottom]), [[-7, -6, 18, 19]],
    'a route by a button that opens it');
  made.onDown({ type: 'pointerdown', target: rowA, pointerType: 'touch', clientX: 1, clientY: 2 });
  made.onDown({ type: 'keydown', key: 'Enter', target: rowA });  // then a key: the route is the key's
  address.hash = `#doc/${A}`;
  made.routeBefore();
  assert.deepEqual(made.state.routeStood, [], 'a key\'s route kept from a pointer\'s point');
});

test('D820 Q2 (7): the documents list\'s state filter offers Left out beside Need your date', () => {
  assert.equal(app.FILTER_LABELS.left_out, 'Left out');
  assert.equal(app.FILTER_LABELS.needs_date, 'Need your date');
  assert.match(app.stateFilter(), /<option value="left_out">Left out<\/option>/);
});

// --- repair 18: the lead's D827 (REFUTE-18 on e10b61a4f) ----------------------------------------------------------------
// (measured first on a real AT-SPI bus, REPAIR-18.md section 0: a screen reader's activation moves the focus to the
// control - the box left: its change - then fires pointerdown, a mousedown of detail 0, pointerup, mouseup and the click,
// in one millisecond; every real pointer's mousedown carries detail 1)

// a screen reader's activation of ``el`` as Chromium makes it: the focus moved to it first when it had none (the box
// left: its change), then its pointer and mouse events, the mousedown's detail 0, then the click (detail 1)
// (``after``: how the test waits - a page whose timers the test holds waits by setImmediate; the focus and mousedown
// handlers asked only where the page has them, so a page without them hears just the events it listens to)
async function assistivePress(made, el, { box = null, focused = false, mousedown = true, after = pause } = {}) {
  if (!focused) {
    if (box) made.onChange({ target: box, type: 'change' });
    made.onFocusIn?.({ type: 'focusin', target: el });
  }
  made.onDown({ type: 'pointerdown', target: el, pointerType: 'mouse', clientX: 40, clientY: 19 });
  if (mousedown) made.onMouseDown?.({ type: 'mousedown', target: el, detail: 0, clientX: 40, clientY: 19 });
  made.onInput({ type: 'pointerup', target: el, pointerType: 'mouse', repeat: false });
  made.onClick({ target: el, detail: 1 });
  await after();
}
// a real pointer's press as Chromium makes it (measured: REPAIR-18.md section 0): a mouse or a pen - pointerdown, its
// mousedown (detail 1), the box's change and the focus, pointerup, the click; a touch - pointerdown, pointerup, then its
// mousedown (detail 1), the box's change and the focus, the click
async function realPress(made, el, how = 'mouse', { box = null, after = pause } = {}) {
  made.onDown({ type: 'pointerdown', target: el, pointerType: how, clientX: 40, clientY: 40 });
  if (how === 'touch') made.onInput({ type: 'pointerup', target: el, pointerType: how, repeat: false });
  made.onMouseDown?.({ type: 'mousedown', target: el, detail: 1, clientX: 40, clientY: 40 });
  if (box) made.onChange({ target: box, type: 'change' });
  made.onFocusIn?.({ type: 'focusin', target: el });
  if (how !== 'touch') made.onInput({ type: 'pointerup', target: el, pointerType: how, repeat: false });
  made.onClick({ target: el, detail: 1 });
  await after();
}
// Tab from the box to ``el``, then Enter: its keydown, its click (detail 0)
async function tabEnter(made, el, box) {
  made.onDown({ type: 'keydown', key: 'Tab', target: box });
  made.onInput({ type: 'keydown', key: 'Tab', target: box, repeat: false });
  made.onChange({ target: box, type: 'change' });
  made.onFocusIn?.({ type: 'focusin', target: el });
  made.onDown({ type: 'keydown', key: 'Enter', target: el });
  made.onInput({ type: 'keydown', key: 'Enter', target: el, repeat: false });
  made.onClick({ target: el, detail: 0 });
  await pause();
}
const recordOf = item => [item?.press?.event, item?.press?.pointer];

test('D827 (A), R18-REC-1: Code it\'s words are never written by the box\'s change (its blur, an Enter in it) - only by the person\'s input, a chip, a page draw or D817 (E)\'s own relabel: local midnight passed with the box focused, the box then left, and Code it still names no date', async t => {
  for (const zone of ['Etc/GMT+8', 'Etc/GMT-13']) {
    await t.test(zone, () => {
      const saved = process.env.TZ;
      process.env.TZ = zone;
      try {
        const now = { ms: new Date(2026, 11, 8, 23, 59, 40).getTime() };  // 23:59:40 there, Dec 8
        const view = clockedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), now);
        const box = view.card().querySelector('#needDate');
        const code = view.card().querySelector('#needCode');
        box.value = '12/09/2026';  // the person's tomorrow: Code it names no date
        view.page.onChange({ target: box });
        assert.deepEqual([codeLabel(view.card()), code.getAttribute('data-day')], ['Code it', ''], 'control: a future date not named');
        const wrote = view.page.state.wrote;
        now.ms += 26000;  // 00:00:06: that date is today now, the box still focused
        view.page.onChange({ target: box, type: 'change' });  // the box left
        assert.deepEqual([codeLabel(view.card()), code.getAttribute('data-day'), view.page.state.wrote], ['Code it', '', wrote],
          'the box\'s change wrote Code it\'s words');
        // the controls: the person's input writes them, as a chip does
        view.page.onChange({ target: box, type: 'input' });
        assert.equal(codeLabel(view.card()), 'Code it for Dec 9, 2026', 'control: the person\'s input does not name the date');
      } finally {
        if (saved === undefined) delete process.env.TZ; else process.env.TZ = saved;
      }
    });
  }
  await t.test('a date put in the box with no input the page heard, then its change: Code it names nothing', () => {
    const view = clockedView(() => ({ status: 200, body: { results: [] } }), { ms: Date.now() });
    const box = view.card().querySelector('#needDate');
    box.value = OWN_TYPED;  // a fill the page did not hear
    view.page.onChange({ target: box, type: 'change' });
    assert.equal(codeLabel(view.card()), 'Code it');
    view.page.onClick({ target: view.card().querySelector('[data-chosen="suggested"]'), detail: 1 });
    assert.equal(codeLabel(view.card()), 'Code it for Sep 12, 2026', 'control: a chip names its date');
  });
});

test('D827 (A), R18-REC-1 (B3 by every path): at local midnight - Etc/GMT+8 and Etc/GMT-13 - a press whose Code it named no date when it was activated sends nothing: a screen reader\'s activation (the focus moved first, then its pointer events), one on a Code it already focused, a mouse, a touch, a pen, Tab then Enter - Code it names the date, D817 (E)\'s words, the focus in the box; the next press of the same kind sends it, recorded as it was pressed', async t => {
  const ways = {
    'a screen reader (the focus moved first)': [(view, code, box) => assistivePress(view.page, code, { box }), ['click', '']],
    'a screen reader on Code it already focused': [(view, code) => assistivePress(view.page, code, { focused: true }), ['click', '']],
    'a mouse': [(view, code, box) => realPress(view.page, code, 'mouse', { box }), ['pointerup', 'mouse']],
    'a touch': [(view, code, box) => realPress(view.page, code, 'touch', { box }), ['pointerup', 'touch']],
    'a pen': [(view, code, box) => realPress(view.page, code, 'pen', { box }), ['pointerup', 'pen']],
    'Tab then Enter': [(view, code, box) => tabEnter(view.page, code, box), ['keydown', '']],
  };
  for (const zone of ['Etc/GMT+8', 'Etc/GMT-13']) {
    for (const [way, [press, record]] of Object.entries(ways)) {
      await t.test(`${zone}: ${way}`, async () => {
        const saved = process.env.TZ;
        process.env.TZ = zone;
        try {
          const now = { ms: new Date(2026, 11, 8, 23, 59, 40).getTime() };
          const view = clockedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), now);
          const box = view.card().querySelector('#needDate');
          const code = view.card().querySelector('#needCode');
          box.value = '12/09/2026';
          view.page.onChange({ target: box });
          view.doc.active = way.includes('already focused') ? code : box;
          now.ms += 26000;  // local midnight passed
          await press(view, code, box);
          assert.deepEqual(dateSends(view.reg), [], `${way}: a date was sent that Code it did not name when it was activated`);
          assert.equal(codeLabel(view.card()), 'Code it for Dec 9, 2026');
          assert.equal(view.card().querySelector('#needStatus').text, staleWords('Dec 9, 2026'));
          assert.ok(view.doc.active === box, 'the focus was not put in the box');
          await press(view, code, box);
          const [sent] = dateSends(view.reg);
          assert.deepEqual([sent?.service_date, sent?.press.text, sent?.press.entered === sent?.press.drawn],
            ['2026-12-09', 'Code it for Dec 9, 2026', true], `${way}: the next press did not send the date Code it names`);
          assert.deepEqual(recordOf(sent), record, `${way}: recorded as another press`);
        } finally {
          if (saved === undefined) delete process.env.TZ; else process.env.TZ = saved;
        }
      });
    }
  }
});

test('D827 (B), R18-REC-2: an assistive activation is recorded as one - a click whose press began with no pointerdown before the focus moved to the control, or whose mousedown carries detail 0, is recorded event \'click\' with no pointer, on Code it, Don\'t code it, Read again and Bring it back; a real mouse, touch and pen keep their records - a screen reader\'s focus or a Tab before a real mouse press included', async t => {
  const started = () => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } });
  const typed = () => {
    const view = clockedView(started, { ms: Date.now() });
    const box = view.card().querySelector('#needDate');
    box.value = OWN_TYPED;
    view.page.onChange({ target: box });
    view.doc.active = box;
    return { view, box, code: view.card().querySelector('#needCode') };
  };
  const cases = {
    'a screen reader, the focus moved first': [async ({ view, box, code }) => assistivePress(view.page, code, { box }), ['click', '']],
    'a screen reader on Code it already focused': [async ({ view, code }) => assistivePress(view.page, code, { focused: true }), ['click', '']],
    'the focus moved first and no mousedown heard': [async ({ view, box, code }) => assistivePress(view.page, code, { box, mousedown: false }), ['click', '']],
    'a mouse': [async ({ view, box, code }) => realPress(view.page, code, 'mouse', { box }), ['pointerup', 'mouse']],
    'a touch': [async ({ view, box, code }) => realPress(view.page, code, 'touch', { box }), ['pointerup', 'touch']],
    'a pen': [async ({ view, box, code }) => realPress(view.page, code, 'pen', { box }), ['pointerup', 'pen']],
    'a screen reader\'s focus alone, then a real mouse press': [async ({ view, box, code }) => {
      view.page.onChange({ target: box, type: 'change' });
      view.page.onFocusIn?.({ type: 'focusin', target: code });  // the focus moved, nothing pressed
      await realPress(view.page, code, 'mouse');
    }, ['pointerup', 'mouse']],
    'Tab, then a real mouse press': [async ({ view, box, code }) => {
      view.page.onDown({ type: 'keydown', key: 'Tab', target: box });
      view.page.onFocusIn?.({ type: 'focusin', target: code });
      await realPress(view.page, code, 'mouse');
    }, ['pointerup', 'mouse']],
    'Tab then Enter': [async ({ view, box, code }) => tabEnter(view.page, code, box), ['keydown', '']],
  };
  for (const [what, [press, record]] of Object.entries(cases)) {
    await t.test(`Code it: ${what}`, async () => {
      const made = typed();
      await press(made);
      const [sent] = dateSends(made.view.reg);
      assert.equal(sent?.service_date, TYPED, `${what}: not sent`);
      assert.deepEqual(recordOf(sent), record, `${what}: recorded as another press`);
    });
  }
  const acts = [
    ['Don\'t code it', 'needSkip', served(A, { read: D813_READ }), 'left_out', item => item.leave_out],
    ['Read again', 'needAgain', served(A, { read: { ...D813_READ, again: true } }), 'reading', item => item.read_again],
    ['Bring it back', 'needBack', leftDoc(), 'brought_back', item => item.bring_back],
  ];
  for (const [name, id, doc, outcome, is] of acts) {
    for (const [what, press, record] of [['a screen reader', (made, el) => assistivePress(made, el, { after: settle }), ['click', '']],
      ['a screen reader on it already focused', (made, el) => assistivePress(made, el, { focused: true, after: settle }), ['click', '']],
      ['a mouse', (made, el) => realPress(made, el, 'mouse', { after: settle }), ['pointerup', 'mouse']],
      ['a touch', (made, el) => realPress(made, el, 'touch', { after: settle }), ['pointerup', 'touch']]]) {
      await t.test(`${name}: ${what}`, async st => {
        await withCardPage(st, doc, async h => {
          h.dates.push({ id: A, outcome });
          await press(h.made, h.q(`#${id}`));
          await settle(); await settle(); await settle();
          const [item] = h.sent().at(-1) || [];
          assert.ok(item && is(item), `${name}: not sent`);
          assert.deepEqual(recordOf(item), record, `${name}, ${what}: recorded as another press`);
          assert.equal(item.press.repeat, false);
        });
      });
    }
  }
});

test('D827 (E), R18-PAGEMERGE-3 (b): a bring-back refused for a live copy of its file says the server\'s words and links that document - never naming it by a title this page wears too', async st => {
  const words = 'This file is among this practice\'s documents again, as another document, so this one was not brought back.';
  await withCardPage(st, leftDoc(), async h => {
    h.dates.push({ id: A, outcome: 'refused', reason: 'duplicate', document: ID(90), error: words });
    await h.press('needBack');
    await settle();
    const status = h.q('#needStatus');
    assert.ok(status.text.startsWith(words), `the server's words not said: ${status.text}`);
    const link = status.querySelector('a[href]');
    assert.ok(link, 'no link to the live document');
    assert.deepEqual([link.getAttribute('href'), link.text], [`#doc/${ID(90)}`, 'Open the other document']);
    assert.ok(h.q('#needBack') && !h.q('#needBack').disabled, 'Bring it back not in use again');
  });
  await withCardPage(st, leftDoc(), async h => {
    h.dates.push({ id: A, outcome: 'refused', reason: 'duplicate', document: 'not-an-id', error: words });
    await h.press('needBack');
    await settle();
    assert.equal(h.q('#needStatus').querySelector('a[href]'), null, 'a link drawn to no document');
  });
});

// --- repair 19: the lead's D836 (REFUTE-19 on 6990bbca4) ----------------------------------------------------------------
// (measured first in real Chromium 147, REPAIR-19.md section 0: two presses queued behind one long task are dispatched
// after it with no frame painted between them - a mouse's or a screen reader's second press begins after the first
// press's click wrote Code it's words and before any frame has shown them; a touch's second tap begins before the first
// tap's click at all; and every click carries its own press's pointerId - a mouse's and a screen reader's 1, each touch
// contact its own, keys and scripts -1)

// a card on a page of its own, its clock the test's (``now.ms``), its frames run by the test (D836 (A)): ``paint()`` is a
// frame painted - its requestAnimationFrame callbacks, then the tasks they queued (a timer of 0 ms); a timer of any
// other length is never run
function paintedView(answers, now, doc = cardDoc()) {
  const reg = registry(answers);
  reg.part = () => {};
  reg.refresh = async () => {};
  const page = live.page();
  const frames = [];
  const tasks = [];
  const made = bulk.createBulk({ registry: reg, location: { hash: `#doc/${doc.id}` }, random: RANDOM, Form: FakeForm,
    setTimer: (fn, ms) => { if (ms === 0) tasks.push(fn); return 1; }, clearTimer: () => {}, screen: page.screen,
    clock: () => now.ms, frame: fn => { frames.push(fn); return frames.length; } });
  made.start(null);
  page.slot.innerHTML = made.cardPart(doc);
  const paint = () => { for (const fn of frames.splice(0)) fn(); for (const fn of tasks.splice(0)) fn(); };
  return { reg, doc: page, page: made, paint, frames, tasks, card: () => page.slot.querySelector('[data-date-card]') };
}
// a press's events as Chromium dispatches them, each with its pointerId (``id``; undefined: none given, as a browser
// whose click is no PointerEvent)
const downOf = (made, el, how, id) => made.onDown({ type: 'pointerdown', target: el, pointerType: how, pointerId: id, button: 0, clientX: 40, clientY: 40 });
const upOf = (made, el, how, id) => made.onInput({ type: 'pointerup', target: el, pointerType: how, pointerId: id, repeat: false });
const mouseDownOf = (made, el, detail = 1) => made.onMouseDown?.({ type: 'mousedown', target: el, detail, clientX: 40, clientY: 40 });
const clickOf = (made, el, how, id, detail = 1) => made.onClick({ target: el, detail, pointerType: how, pointerId: id });
// two presses of ``el`` queued behind one long task, dispatched after it as Chromium does (REPAIR-19.md section 0): a
// mouse's or a pen's press whole, then the next; a touch's pointerdown and pointerup, the next tap's, then each tap's
// mousedown and click; a screen reader's activation - the focus moved to the control, its pointer events, its mousedown
// of detail 0, its click - twice
const STALLED = {
  mouse: (made, el, ids = [1, 1]) => { for (const id of ids) { downOf(made, el, 'mouse', id); mouseDownOf(made, el); upOf(made, el, 'mouse', id); clickOf(made, el, 'mouse', id); } },
  pen: (made, el, ids = [2, 2]) => { for (const id of ids) { downOf(made, el, 'pen', id); mouseDownOf(made, el); upOf(made, el, 'pen', id); clickOf(made, el, 'pen', id); } },
  touch: (made, el, ids = [2, 3]) => {
    for (const id of ids) { downOf(made, el, 'touch', id); upOf(made, el, 'touch', id); }
    for (const id of ids) { mouseDownOf(made, el); clickOf(made, el, 'touch', id); }
  },
  'screen reader': (made, el, ids = [1, 1]) => {
    for (const id of ids) { made.onFocusIn?.({ type: 'focusin', target: el }); downOf(made, el, 'mouse', id); mouseDownOf(made, el, 0); upOf(made, el, 'mouse', id); clickOf(made, el, 'mouse', id); }
  },
};
// ... and one press of that kind, made after a frame was painted
const ONCE = {
  mouse: (made, el) => STALLED.mouse(made, el, [1]),
  pen: (made, el) => STALLED.pen(made, el, [2]),
  touch: (made, el) => STALLED.touch(made, el, [9]),
  'screen reader': (made, el) => STALLED['screen reader'](made, el, [1]),
};
const RECORDED = { mouse: ['pointerup', 'mouse'], pen: ['pointerup', 'pen'], touch: ['pointerup', 'touch'], 'screen reader': ['click', ''] };

test('D836 (A), R19-REC-1: a press that began before the page painted its last write of Code it\'s words is void - nothing sent, Code it names the date, D817 (E)\'s words, the focus in the box: two presses queued behind one long task - a mouse\'s, a pen\'s, a touch\'s, a screen reader\'s - at local midnight in Etc/GMT+8 and Etc/GMT-13 and after a fill the page did not hear send nothing; the press after a painted frame sends, recorded as it was pressed', async t => {
  for (const zone of ['Etc/GMT+8', 'Etc/GMT-13']) {
    for (const way of Object.keys(STALLED)) {
      await t.test(`${zone}: ${way} twice in one long task`, async () => {
        const saved = process.env.TZ;
        process.env.TZ = zone;
        try {
          const now = { ms: new Date(2026, 11, 8, 23, 59, 40).getTime() };  // 23:59:40 there, Dec 8
          const view = paintedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), now);
          const box = view.card().querySelector('#needDate');
          const code = view.card().querySelector('#needCode');
          box.value = '12/09/2026';  // the person's tomorrow: Code it names no date
          view.page.onChange({ target: box });
          view.paint();
          view.doc.active = box;
          now.ms += 26000;  // local midnight passed, the box focused
          STALLED[way](view.page, code);  // both presses made while Code it named no date; heard after the long task
          await pause();
          assert.deepEqual(dateSends(view.reg), [], `${way}: a date was sent that Code it did not name when it was pressed`);
          assert.equal(codeLabel(view.card()), 'Code it for Dec 9, 2026');
          assert.equal(view.card().querySelector('#needStatus').text, staleWords('Dec 9, 2026'));
          assert.ok(view.doc.active === box, 'the focus was not put in the box');
          view.paint();  // a frame painted: Code it's words shown
          ONCE[way](view.page, code);
          await pause();
          const [sent] = dateSends(view.reg);
          assert.deepEqual([sent?.service_date, sent?.press.text, sent?.press.entered === sent?.press.drawn],
            ['2026-12-09', 'Code it for Dec 9, 2026', true], `${way}: the press after a painted frame did not send the date named`);
          assert.deepEqual(recordOf(sent), RECORDED[way], `${way}: recorded as another press`);
        } finally {
          if (saved === undefined) delete process.env.TZ; else process.env.TZ = saved;
        }
      });
    }
  }
  for (const way of ['mouse', 'screen reader']) {
    await t.test(`a fill the page did not hear, at noon: ${way} twice in one long task`, async () => {
      const now = { ms: new Date(2026, 11, 8, 12, 0, 0).getTime() };
      const view = paintedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), now);
      const box = view.card().querySelector('#needDate');
      const code = view.card().querySelector('#needCode');
      box.value = OWN_TYPED;  // no input event: Code it names nothing
      view.doc.active = box;
      STALLED[way](view.page, code);
      await pause();
      assert.deepEqual(dateSends(view.reg), [], `${way}: the silent fill's date was sent though Code it never named it`);
      assert.equal(view.card().querySelector('#needStatus').text, staleWords('Nov 14, 2026'));
      view.paint();
      ONCE[way](view.page, code);
      await pause();
      assert.deepEqual(dateSends(view.reg).map(item => [item.service_date, item.chosen]), [[TYPED, 'typed']]);
    });
  }
  // the designed controls, kept
  const controls = {
    'one press in the long task: D817 (E) alone': async (view, code) => {
      STALLED.mouse(view.page, code, [1]);
      await pause();
      assert.deepEqual(dateSends(view.reg), []);
      assert.equal(view.card().querySelector('#needStatus').text, staleWords('Dec 9, 2026'));
    },
    'no long task, 700 ms apart (a frame painted between): sent': async (view, code) => {
      STALLED.mouse(view.page, code, [1]);
      await pause();
      view.paint();
      STALLED.mouse(view.page, code, [1]);
      await pause();
      assert.deepEqual(dateSends(view.reg).map(item => item.service_date), ['2026-12-09']);
    },
    'Enter twice in the long task: the second lands in the box - nothing sent': async (view, code, box) => {
      view.doc.active = code;
      view.page.onDown({ type: 'keydown', key: 'Enter', target: code });
      view.page.onInput({ type: 'keydown', key: 'Enter', target: code, repeat: false });
      view.page.onClick({ target: code, detail: 0, pointerType: '', pointerId: -1 });
      await pause();
      assert.ok(view.doc.active === box, 'control: D817 (E) puts the focus in the box');
      view.page.onDown({ type: 'keydown', key: 'Enter', target: box });  // Enter in the box: no click
      view.page.onInput({ type: 'keydown', key: 'Enter', target: box, repeat: false });
      await pause();
      assert.deepEqual(dateSends(view.reg), []);
    },
    'a double click (its second click detail 2): nothing sent': async (view, code) => {
      downOf(view.page, code, 'mouse', 1); mouseDownOf(view.page, code); upOf(view.page, code, 'mouse', 1); clickOf(view.page, code, 'mouse', 1);
      downOf(view.page, code, 'mouse', 1); mouseDownOf(view.page, code, 2); upOf(view.page, code, 'mouse', 1); clickOf(view.page, code, 'mouse', 1, 2);
      await pause();
      assert.deepEqual(dateSends(view.reg), []);
    },
  };
  for (const [what, run] of Object.entries(controls)) {
    await t.test(`control: ${what}`, async () => {
      const saved = process.env.TZ;
      process.env.TZ = 'Etc/GMT+8';
      try {
        const now = { ms: new Date(2026, 11, 8, 23, 59, 40).getTime() };
        const view = paintedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), now);
        const box = view.card().querySelector('#needDate');
        box.value = '12/09/2026';
        view.page.onChange({ target: box });
        view.paint();
        view.doc.active = box;
        now.ms += 26000;
        await run(view, view.card().querySelector('#needCode'), box);
      } finally {
        if (saved === undefined) delete process.env.TZ; else process.env.TZ = saved;
      }
    });
  }
  await t.test('each write marks the words unpainted until a frame and its task: a write while a frame is due waits for its own', async () => {
    const view = paintedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), { ms: Date.now() });
    const box = view.card().querySelector('#needDate');
    const code = view.card().querySelector('#needCode');
    box.value = OWN_TYPED;
    view.page.onChange({ target: box });  // a write: Code it names Nov 14
    view.paint();
    box.value = '11/13/2026';
    view.page.onChange({ target: box });  // a second write: Code it names Nov 13 - not yet painted
    for (const fn of view.frames.splice(0)) fn();  // the frame begun, its task not yet run: not painted
    STALLED.mouse(view.page, code, [1]);
    await pause();
    assert.deepEqual(dateSends(view.reg), [], 'a press that began before the frame\'s task ran was sent');
    view.paint();
    STALLED.mouse(view.page, code, [1]);
    await pause();
    assert.deepEqual(dateSends(view.reg).map(item => item.service_date), ['2026-11-13']);
  });
});

test('D836 (B), R19-REC-2: heard inputs and press beginnings kept in order and used up in order - two taps queued behind one long task keep true records (pointerup, touch each) on Code it, Don\'t code it, Read again and Bring it back, by their pointerIds and by their order alone', async t => {
  const acts = [
    ['Code it', served(A, { read: D813_READ }), 'needCode', '#needDate', { id: A, outcome: 'started' }, item => item.service_date === TYPED],
    ['Don\'t code it', served(A, { read: D813_READ }), 'needSkip', '#needDate', { id: A, outcome: 'left_out' }, item => item.leave_out],
    ['Read again', served(A, { read: { ...D813_READ, again: true } }), 'needAgain', '#needDate', { id: A, outcome: 'reading' }, item => item.read_again],
    ['Bring it back', leftDoc(), 'needBack', '#needBackTitle', { id: A, outcome: 'brought_back' }, item => item.bring_back],
  ];
  for (const [name, doc, id, first, answer, is] of acts) {
    for (const ids of [[2, 3], [undefined, undefined]]) {
      await t.test(`${name}: a tap on the card, then a tap on it, queued (${ids[0] ? 'pointerIds' : 'no pointerIds'})`, async st => {
        await withCardPage(st, doc, async h => {
          if (id === 'needCode') { h.focusBox(); h.key(OWN_TYPED); }
          const one = h.q(first);
          const two = h.q(`#${id}`);
          h.dates.push(answer);
          // tap 1 (on what stood first: the box, or the card's heading) and tap 2, behind one long task
          downOf(h.made, one, 'touch', ids[0]); upOf(h.made, one, 'touch', ids[0]);
          downOf(h.made, two, 'touch', ids[1]); upOf(h.made, two, 'touch', ids[1]);
          mouseDownOf(h.made, one); clickOf(h.made, one, ids[0] ? 'touch' : undefined, ids[0]);
          mouseDownOf(h.made, two); clickOf(h.made, two, ids[1] ? 'touch' : undefined, ids[1]);
          await settle(); await settle(); await settle();
          const [item] = h.sent().at(-1) || [];
          assert.ok(item && is(item), `${name}: not sent`);
          assert.deepEqual(recordOf(item), ['pointerup', 'touch'], `${name}: a finger's press recorded as another's`);
        });
      });
    }
  }
  await t.test('Code it: two taps on it queued - the first sends, its own record; the second meets it out of use', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      h.focusBox(); h.key(OWN_TYPED);
      h.dates.push({ id: A, outcome: 'started' });
      STALLED.touch(h.made, h.q('#needCode'), [4, 5]);
      await settle(); await settle(); await settle();
      assert.equal(h.sent().length, 1, 'a second send');
      assert.deepEqual(recordOf(h.sent()[0][0]), ['pointerup', 'touch']);
    });
  });
  await t.test('a mouse\'s two presses and a screen reader\'s two activations in one long task keep theirs', async st => {
    for (const way of ['mouse', 'screen reader']) {
      await withCardPage(st, served(A, { read: D813_READ }), async h => {
        h.dates.push({ id: A, outcome: 'left_out' });
        STALLED[way](h.made, h.q('#needSkip'));
        await settle(); await settle(); await settle();
        assert.deepEqual(recordOf(h.sent()[0][0]), RECORDED[way], `${way}: recorded as another press`);
      });
    }
  });
});

test('D836 (B), L20: an abandoned press\'s input never credits a later click - a touch turned into a scroll (pointercancel), a long press (contextmenu), a press with no click put away by a later click of another pointer, by the next press of its own pointer, by a key that makes no click and by a draw of the card - each later click recorded as it was made, judged by its own beginning', async t => {
  const typed = h => { h.focusBox(); h.key(OWN_TYPED); };
  const retyped = h => { h.focusBox(); h.key('11/13/2026'); };  // a write of Code it's words since the abandoned press began
  const SCRIPT = h => h.made.onClick({ target: h.q('#needCode'), detail: 0, pointerType: '', pointerId: -1 });
  const sent = h => { const [item] = h.sent().at(-1) || []; return [item?.service_date, ...recordOf(item)]; };
  await t.test('a touch turned into a scroll, then a script\'s click: sent as a click, never void for the abandoned press', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      typed(h);
      downOf(h.made, h.q('#needCode'), 'touch', 4);
      h.made.onCancel?.({ type: 'pointercancel', pointerId: 4, pointerType: 'touch', target: h.q('#needCode') });
      retyped(h);
      h.dates.push({ id: A, outcome: 'started' });
      SCRIPT(h);
      await settle(); await settle(); await settle();
      assert.deepEqual(sent(h), ['2026-11-13', 'click', ''], 'the abandoned press decided the later click');
    });
  });
  await t.test('a touch turned into a scroll, then a mouse press (no pointerIds): the mouse\'s own beginning and record', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      typed(h);
      const code = h.q('#needCode');
      downOf(h.made, code, 'touch', undefined);
      h.made.onCancel?.({ type: 'pointercancel', pointerType: 'touch', target: code });
      retyped(h);
      h.dates.push({ id: A, outcome: 'started' });
      downOf(h.made, code, 'mouse', undefined); mouseDownOf(h.made, code); upOf(h.made, code, 'mouse', undefined);
      clickOf(h.made, code, undefined, undefined);
      await settle(); await settle(); await settle();
      assert.deepEqual(sent(h), ['2026-11-13', 'pointerup', 'mouse'], 'the scrolled touch\'s beginning or input decided the mouse\'s press');
    });
  });
  await t.test('a touch with no click put away by a later tap\'s click: a screen reader\'s activation after it, the focus moved first and no mousedown heard, is recorded as one', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      const skip = h.q('#needSkip');
      downOf(h.made, skip, 'touch', 7); upOf(h.made, skip, 'touch', 7);  // no click came of it
      STALLED.touch(h.made, h.q('#needDate'), [8]);  // a tap on the box: its click ends the taps before it
      h.dates.push({ id: A, outcome: 'left_out' });
      await assistivePress(h.made, skip, { mousedown: false, after: settle });
      await settle(); await settle();
      const [item] = h.sent().at(-1) || [];
      assert.ok(item?.leave_out, 'not sent');
      assert.deepEqual(recordOf(item), ['click', ''], 'the abandoned tap stood as the press begun before the focus moved');
    });
  });
  for (const ids of [[6, 1], [undefined, undefined]]) {
    await t.test(`a long press (contextmenu: its pointerup, no click), then a mouse press: the mouse's own record (${ids[0] ? 'pointerIds' : 'no pointerIds'})`, async st => {
      await withCardPage(st, served(A, { read: D813_READ }), async h => {
        typed(h);
        const code = h.q('#needCode');
        downOf(h.made, code, 'touch', ids[0]);
        h.made.onCancel?.({ type: 'contextmenu', pointerId: ids[0], pointerType: 'touch', target: code });
        upOf(h.made, code, 'touch', ids[0]);
        h.dates.push({ id: A, outcome: 'started' });
        downOf(h.made, code, 'mouse', ids[1]); mouseDownOf(h.made, code); upOf(h.made, code, 'mouse', ids[1]);
        clickOf(h.made, code, ids[1] ? 'mouse' : undefined, ids[1]);
        await settle(); await settle(); await settle();
        assert.deepEqual(sent(h), [TYPED, 'pointerup', 'mouse'], 'the long press\'s input credited the mouse\'s click');
      });
    });
  }
  await t.test('a touch whose pointerup came and no click, then a tap of another pointer: that tap\'s own record and beginning', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      typed(h);
      const code = h.q('#needCode');
      downOf(h.made, code, 'touch', 7); upOf(h.made, code, 'touch', 7);  // no click came of it
      retyped(h);
      h.dates.push({ id: A, outcome: 'started' });
      STALLED.touch(h.made, code, [8]);
      await settle(); await settle(); await settle();
      assert.deepEqual(sent(h), ['2026-11-13', 'pointerup', 'touch'], 'the abandoned press\'s input or beginning decided the later tap');
    });
  });
  await t.test('a mouse press with no click, then the next press of the mouse: its own beginning', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      typed(h);
      const code = h.q('#needCode');
      downOf(h.made, code, 'mouse', 1); mouseDownOf(h.made, code); upOf(h.made, code, 'mouse', 1);  // no click came of it
      retyped(h);
      h.dates.push({ id: A, outcome: 'started' });
      STALLED.mouse(h.made, code, [1]);
      await settle(); await settle(); await settle();
      assert.deepEqual(sent(h), ['2026-11-13', 'pointerup', 'mouse'], 'the abandoned press\'s beginning decided the next one');
    });
  });
  const pen = (h, code) => { downOf(h.made, code, 'pen', undefined); upOf(h.made, code, 'pen', undefined); };  // no click came of it
  const tap = (h, code) => { downOf(h.made, code, 'touch', undefined); upOf(h.made, code, 'touch', undefined); mouseDownOf(h.made, code); clickOf(h.made, code, undefined, undefined); };
  await t.test('a key that makes no click puts it away (no pointerIds): a tap after it keeps its own record', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      typed(h);
      pen(h, h.q('#needCode'));
      h.made.onDown({ type: 'keydown', key: 'Tab', target: h.q('#needCode') });
      h.made.onInput({ type: 'keydown', key: 'Tab', target: h.q('#needCode'), repeat: false });
      h.dates.push({ id: A, outcome: 'started' });
      tap(h, h.q('#needCode'));
      await settle(); await settle(); await settle();
      assert.deepEqual(sent(h), [TYPED, 'pointerup', 'touch'], 'the abandoned press\'s input credited the later tap');
    });
  });
  await t.test('a draw of the card puts it away (no pointerIds): on the card drawn anew, a tap keeps its own record', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      pen(h, h.q('#needCode'));
      await h.route('#documents');
      await h.route(`#doc/${A}`);
      typed(h);
      h.dates.push({ id: A, outcome: 'started' });
      tap(h, h.q('#needCode'));
      await settle(); await settle(); await settle();
      assert.deepEqual(sent(h), [TYPED, 'pointerup', 'touch'], 'the abandoned press decided a click on the card drawn anew');
    });
  });
});

test('D836 (A), (B): the page hears what the rules need - its frames by requestAnimationFrame, a press that ends without a click (pointercancel, contextmenu), and a press\'s beginning before its input (pointerdown and keydown heard first)', () => {
  const source = fs.readFileSync(require('node:path').join(__dirname, '..', '..', 'studio', 'static', 'studio', 'bulk.js'), 'utf8');
  assert.match(source, /frame: fn => window\.requestAnimationFrame\(fn\)/, 'the page is given no frames');
  assert.match(source, /'pointercancel'/, 'a touch turned into a scroll is not heard');
  assert.match(source, /'contextmenu'/, 'a long press is not heard');
  const begins = source.indexOf("for (const type of ['pointerdown', 'keydown']) page.addEventListener(type, onDown, true);");
  const inputs = source.indexOf("for (const type of ['pointerup', 'keydown', 'keyup']) page.addEventListener(type, onInput, true);");
  assert.ok(begins > 0 && inputs > begins, 'a key\'s input is heard before its press began');
});

test('R19-PAGEMERGE-1: a left-out file\'s words after Don\'t code it are true since Bring it back - never "it will not be coded"', () => {
  assert.equal(bulk.RESULT_WORDS.left_out, 'Left out: it is not coded.');
  assert.doesNotMatch(bulk.RESULT_WORDS.left_out, /will not/);
});

test('R19-PAGEMERGE-2, restated for R20-PAGEMERGE-3: a left-out file whose bytes stand as a live document again (date_read.copy) draws that document\'s link, "Open the other document", in the card\'s place - its sentence said by the progress message alone - never a Bring it back the server refuses \'duplicate\' - for a reviewer and a viewer; none to an id that is not one', async t => {
  for (const [who, rest] of [['a reviewer', {}], ['a viewer', { permissions: { can_review: false } }]]) {
    await t.test(who, async st => {
      await withCardPage(st, leftDoc({ copy: ID(90) }, rest), async h => {
        assert.equal(h.q('#needBack'), null, 'Bring it back drawn while a live copy stands');
        const link = h.q('[data-date-card] a[href]');
        assert.ok(link, 'no link to the live document');
        assert.deepEqual([link.getAttribute('href'), link.text], [`#doc/${ID(90)}`, 'Open the other document']);
        assert.doesNotMatch(h.card().text, /among this practice's documents again/);
      });
    });
  }
  await t.test('a copy that is not an id: no link, Bring it back as before (a reviewer)', async st => {
    await withCardPage(st, leftDoc({ copy: 'not-an-id' }), async h => {
      assert.equal(h.q('[data-date-card] a[href]'), null);
      assert.ok(h.q('#needBack'));
    });
  });
  await t.test('control: no copy - Bring it back (a reviewer); none for a viewer', async st => {
    await withCardPage(st, leftDoc({ copy: null }), async h => assert.ok(h.q('#needBack')));
    await withCardPage(st, leftDoc({ copy: null }, { permissions: { can_review: false } }), async h => assert.equal(h.card(), null));
  });
});

test('R19-PAGEMERGE-4: the translation sentence\'s room, fixed at the press, is reachable by the keyboard (in the Tab order, so the keys scroll it) and stays a status place a screen reader hears whole', async () => {
  const view = clockedView(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }), { ms: Date.now() });
  const box = view.card().querySelector('#needDate');
  box.value = OWN_TYPED;
  view.page.onChange({ target: box });
  const code = view.card().querySelector('#needCode');
  code.textContent = 'Codifíquelo para el 14 de noviembre de 2026';  // a translator that ignores translate="no"
  await pointerPress(view.page, code);
  const status = view.card().querySelector('#needStatus');
  assert.equal(status.text, LOST_WORDS);
  assert.deepEqual([status.getAttribute('data-lost'), status.getAttribute('tabindex'), status.getAttribute('role')], ['', '0', 'status'],
    'the room\'s words are not reachable by the keyboard, or not a status place');
  const css = fs.readFileSync(require('node:path').join(__dirname, '..', '..', 'studio', 'static', 'studio', 'bulk.css'), 'utf8');
  assert.match(css, /\.bulk-card-status\[data-lost\]\s*\{[^}]*overflow-y:\s*auto/, 'control: the room is fixed, its words scroll within it');
});

// --- repair 20: the lead's D840 (REFUTE-20 on bdb0102e9) ----------------------------------------------------------------
// (round 20's measures in real headed Chromium 147 under Xvfb: a Space held past the X server's auto-repeat delay gives
// one keydown, its repeats - each a keydown with repeat true - one keyup and one click (pointerId -1, pointerType '',
// detail 0); Enter held gives a click for every keydown, its repeats included; a two-finger tap gives two touch
// pointerdowns and pointerups and no click; a screen reader's activation moves the focus first, then pointerdown 1
// 'mouse', mousedown detail 0, pointerup 1 and click 1)

// a key press of ``el`` as Chromium makes it: Space - its keydown, ``repeats`` auto-repeated keydowns (held past the
// delay), its keyup, its click; Enter - its keydown and click, then each auto-repeated keydown and its own click. ``ids``:
// the click as Chromium's (pointerId -1, pointerType ''), else a click with no pointer fields
function keyPress(made, el, key, { repeats = 0, ids = true } = {}) {
  const click = () => made.onClick(ids ? { target: el, detail: 0, pointerType: '', pointerId: -1 } : { target: el, detail: 0 });
  for (let n = 0; n <= repeats; n += 1) {
    made.onDown({ type: 'keydown', key, target: el, repeat: n > 0 });
    made.onInput({ type: 'keydown', key, target: el, repeat: n > 0 });
    if (key === 'Enter') click();
  }
  if (key === ' ') {
    made.onInput({ type: 'keyup', key, target: el, repeat: false });
    click();
  }
}
const REPAIR20_ACTS = [
  ['Code it', () => served(A, { read: D813_READ }), 'needCode', { id: A, outcome: 'started' }, item => item.service_date === TYPED],
  ['Don\'t code it', () => served(A, { read: D813_READ }), 'needSkip', { id: A, outcome: 'left_out' }, item => item.leave_out],
  ['Read again', () => served(A, { read: { ...D813_READ, again: true } }), 'needAgain', { id: A, outcome: 'reading' }, item => item.read_again],
  ['Bring it back', () => leftDoc(), 'needBack', { id: A, outcome: 'brought_back' }, item => item.bring_back],
];
const IN_PLACE = { id: A, outcome: 'refused', error: 'Nothing was done: a synthetic refusal that keeps the card.' };

test('D840 (A), R20-CARD-1 and R20-REC-1: a held Space is one press - its auto-repeated keydowns begin none, so its keyup is its own press\'s input and its click is recorded \'keyup\' on Code it, Don\'t code it, Read again and Bring it back; Enter held keeps every keydown a press of its own (each click recorded \'keydown\'); nothing is left over - a later quick Space or Enter on the same button keeps its own record', async t => {
  for (const [name, doc, id, answer, is] of REPAIR20_ACTS) {
    for (const [what, repeats, ids] of [['held past the delay (16 repeats, as the X server sends)', 16, true],
      ['held (6 repeats, as CDP sends them)', 6, true], ['held, a click with no pointer fields', 16, false], ['control: a quick Space', 0, true]]) {
      await t.test(`${name}: Space ${what}`, async st => {
        await withCardPage(st, doc(), async h => {
          if (id === 'needCode') { h.focusBox(); h.key(OWN_TYPED); }
          const button = h.q(`#${id}`);
          button.focus();
          h.dates.push(answer);
          keyPress(h.made, button, ' ', { repeats, ids });
          await settle(); await settle(); await settle();
          const [item] = h.sent().at(-1) || [];
          assert.ok(item && is(item), `${name}: not sent`);
          assert.deepEqual([...recordOf(item), item.press.repeat], ['keyup', '', false],
            `${name}: a keyboard's press recorded as an assistive technology's or a script's`);
          assert.equal(h.sent().length, 1, 'one press, one send');
        });
      });
    }
  }
  for (const [name, doc, id, , is] of REPAIR20_ACTS) {
    await t.test(`${name}: Enter held - its first keydown's click, then an auto-repeat's on the button again, each its own record`, async st => {
      await withCardPage(st, doc(), async h => {
        if (id === 'needCode') { h.focusBox(); h.key(OWN_TYPED); }
        h.dates.push(IN_PLACE, IN_PLACE);
        h.q(`#${id}`).focus();
        keyPress(h.made, h.q(`#${id}`), 'Enter');
        await settle(); await settle(); await settle();
        const button = h.q(`#${id}`);  // in use again, the card kept: the key still held, the focus put back on it
        button.focus();
        h.made.onDown({ type: 'keydown', key: 'Enter', target: button, repeat: true });
        h.made.onInput({ type: 'keydown', key: 'Enter', target: button, repeat: true });
        h.made.onClick({ target: button, detail: 0, pointerType: '', pointerId: -1 });
        await settle(); await settle(); await settle();
        const sends = h.sent().map(([item]) => item);
        assert.ok(sends.length === 2 && sends.every(is), `${name}: ${sends.length} sends`);
        assert.deepEqual(sends.map(item => [...recordOf(item), item.press.repeat]), [['keydown', '', false], ['keydown', '', true]],
          `${name}: Enter's presses recorded as another input`);
      });
    });
  }
  await t.test('Code it: Enter held - an auto-repeat begins a press of its own: Code it\'s words written between its keydown and its click void it', async st => {
    await withCardPage(st, served(A, { read: D813_READ }), async h => {
      h.focusBox(); h.key(OWN_TYPED);
      const code = h.q('#needCode');
      code.focus();
      h.made.onDown({ type: 'keydown', key: 'Enter', target: code, repeat: true });
      h.made.onInput({ type: 'keydown', key: 'Enter', target: code, repeat: true });
      const box = h.q('#needDate');  // a fill heard between them (queued behind a long task): Code it's words written
      box.value = '11/13/2026';
      h.made.onChange({ target: box });
      h.made.onClick({ target: code, detail: 0, pointerType: '', pointerId: -1 });
      await settle(); await settle(); await settle();
      assert.deepEqual(h.sent(), [], 'a repeat\'s click sent a date Code it did not name at its keydown');
      assert.equal(h.status(), staleWords('Nov 13, 2026'));
    });
  });
  for (const [name, doc, id, , is] of REPAIR20_ACTS.slice(0, 2)) {
    await t.test(`${name}: a held Space refused in place leaves no press behind - a quick Space, then Enter, on the same button keep their own records`, async st => {
      await withCardPage(st, doc(), async h => {
        if (id === 'needCode') { h.focusBox(); h.key(OWN_TYPED); }
        h.dates.push(IN_PLACE, IN_PLACE, IN_PLACE);
        h.q(`#${id}`).focus();
        keyPress(h.made, h.q(`#${id}`), ' ', { repeats: 16 });
        await settle(); await settle(); await settle();
        for (const key of [' ', 'Enter']) {
          const button = h.q(`#${id}`);
          button.focus();  // the focus put back on it with no key
          keyPress(h.made, button, key);
          await settle(); await settle(); await settle();
        }
        const sends = h.sent().map(([item]) => item);
        assert.ok(sends.length === 3 && sends.every(is), `${name}: ${sends.length} sends`);
        assert.deepEqual(sends.map(recordOf), [['keyup', ''], ['keyup', ''], ['keydown', '']],
          `${name}: a press left over from the held key took a later key's click`);
      });
    });
  }
});

// a screen reader's activation of ``el`` as Chromium makes it, with its pointerId (the focus moved first unless it was
// there); a two-finger tap on ``el`` (two touch contacts, their pointerups, no click); a finger resting on it
const axPress = (made, el, focused = false, mousedown = true) => {
  if (!focused) made.onFocusIn({ type: 'focusin', target: el });
  downOf(made, el, 'mouse', 1); if (mousedown) mouseDownOf(made, el, 0); upOf(made, el, 'mouse', 1); clickOf(made, el, 'mouse', 1);
};
const twoFingers = (made, el) => { downOf(made, el, 'touch', 2); downOf(made, el, 'touch', 3); upOf(made, el, 'touch', 2); upOf(made, el, 'touch', 3); };
const restingFinger = (made, el) => downOf(made, el, 'touch', 2);
// ... and the real presses after it: a mouse (its mousedown, then the focus), a tap (its pointerup, its mousedown, the
// focus, its click), a pen (as a mouse, its own pointer)
const REAL_AFTER = {
  'a mouse': [(made, el) => { downOf(made, el, 'mouse', 1); mouseDownOf(made, el); made.onFocusIn({ type: 'focusin', target: el }); upOf(made, el, 'mouse', 1); clickOf(made, el, 'mouse', 1); }, ['pointerup', 'mouse']],
  'a tap': [(made, el) => { downOf(made, el, 'touch', 4); upOf(made, el, 'touch', 4); mouseDownOf(made, el); made.onFocusIn({ type: 'focusin', target: el }); clickOf(made, el, 'touch', 4); }, ['pointerup', 'touch']],
  'a pen': [(made, el) => { downOf(made, el, 'pen', 5); mouseDownOf(made, el); made.onFocusIn({ type: 'focusin', target: el }); upOf(made, el, 'pen', 5); clickOf(made, el, 'pen', 5); }, ['pointerup', 'pen']],
};

test('D840 (B), R20-REC-3: a screen reader\'s activation after a stale touch press is recorded as one - two fingers that made no click on the button, or a finger resting on it, never take its mousedown\'s detail nor stop the focus\'s sign: {event \'click\', pointer \'\'} on Code it, Don\'t code it, Read again and Bring it back; a real mouse, tap and pen keep their records - after a stale touch press, and after Tab moved the focus with no press', async t => {
  for (const [name, doc, id, answer, is] of REPAIR20_ACTS) {
    for (const [what, before, focused, mousedown = true] of [['two fingers that made no click', twoFingers, false], ['a finger resting on it', restingFinger, false],
      ['two fingers, the button already focused', twoFingers, true], ['two fingers, no mousedown heard (its focus alone)', twoFingers, false, false],
      ['control: nothing before it', () => {}, false]]) {
      await t.test(`${name}: a screen reader's activation after ${what}`, async st => {
        await withCardPage(st, doc(), async h => {
          if (id === 'needCode') { h.focusBox(); h.key(OWN_TYPED); }
          const button = h.q(`#${id}`);
          if (focused) h.page.active = button;
          h.dates.push(answer);
          before(h.made, button);
          axPress(h.made, button, focused, mousedown);
          await settle(); await settle(); await settle();
          const [item] = h.sent().at(-1) || [];
          assert.ok(item && is(item), `${name}: not sent`);
          assert.deepEqual(recordOf(item), ['click', ''], `${name}, ${what}: a screen reader's activation recorded as a real pointer's`);
        });
      });
    }
  }
  for (const [name, doc, id, answer, is] of REPAIR20_ACTS) {
    for (const [what, [press, record]] of Object.entries(REAL_AFTER)) {
      for (const [lead, before] of [['two fingers that made no click', twoFingers], ['Tab (the focus moved, nothing pressed)', null]]) {
        await t.test(`${name}: ${what} after ${lead}`, async st => {
          await withCardPage(st, doc(), async h => {
            if (id === 'needCode') { h.focusBox(); h.key(OWN_TYPED); }
            const button = h.q(`#${id}`);
            h.dates.push(answer);
            if (before) before(h.made, button);
            else {
              const from = h.q('#needDate') || h.q('#needBackTitle');
              h.made.onDown({ type: 'keydown', key: 'Tab', target: from });
              h.made.onInput({ type: 'keydown', key: 'Tab', target: from, repeat: false });
              h.made.onFocusIn({ type: 'focusin', target: button });
            }
            press(h.made, button);
            await settle(); await settle(); await settle();
            const [item] = h.sent().at(-1) || [];
            assert.ok(item && is(item), `${name}: not sent`);
            assert.deepEqual(recordOf(item), record, `${name}: ${what} after ${lead} recorded as another press`);
          });
        });
      }
    }
  }
});

test('D840 (C), R20-CARD-2: the live copy\'s link drawn in Bring it back\'s place is among the controls the room keeps away from where a control of another kind stood - a stray second tap after the \'changed\' redraw never follows it', async st => {
  const source = fs.readFileSync(require('node:path').join(__dirname, '..', '..', 'studio', 'static', 'studio', 'bulk.js'), 'utf8');
  const kinds = /const SENDS = new Set\(\[([^\]]*)\]\)/.exec(source);
  assert.ok(kinds, 'the room\'s kinds not found');
  assert.match(kinds[1], /'needCopy'/, 'the copy\'s link is not among the controls the room keeps away');
  await withCardPage(st, leftDoc({ copy: ID(90) }), async h => {
    const link = h.q('[data-date-card] a[href]');
    assert.equal(link?.getAttribute('id'), 'needCopy', 'the link\'s kind as the room reads it (its id) changed');
    assert.equal(link.getAttribute('data-card'), null);
    assert.equal(link.getAttribute('data-action'), null);
    assert.ok(h.q('[data-date-card]').innerHTML.indexOf('data-room=') < h.q('[data-date-card]').innerHTML.indexOf('id="needCopy"'),
      'the link is not drawn below the room');
  });
});

test('D840 (C), R20-PAGEMERGE-3: the copy sentence is said once on the page - the progress message says it; the card draws only its link, whose words stand alone', async t => {
  const MESSAGE = 'This file was left out when its date of service was asked for, so it is not coded. It is among this practice\'s documents again, as another document: open that document to see where it stands.';
  for (const [who, rest] of [['a reviewer', {}], ['a viewer', { permissions: { can_review: false } }]]) {
    await t.test(who, async st => {
      await withCardPage(st, leftDoc({ copy: ID(90) }, { ...rest, progress: { message: MESSAGE } }), async h => {
        const said = h.page.root.text.split('It is among this practice\'s documents again, as another document').length - 1;
        assert.equal(said, 1, `the copy sentence said ${said} times on the page`);
        assert.doesNotMatch(h.card().text, /among this practice's documents again/, 'the card repeats the progress message');
        const link = h.q('[data-date-card] a[href]');
        assert.deepEqual([link.getAttribute('href'), link.text], [`#doc/${ID(90)}`, 'Open the other document']);
      });
    });
  }
});

test('D840 (C), R20-PAGEMERGE-4: the translation sentence\'s room gives up its Tab stop and its fixed height once the status place says something else - a send\'s words, a refusal that draws nothing anew, the empty box\'s words; said again, it takes them again', async t => {
  const prepaidShort = 'This document was uploaded on a prepaid balance, and what is available there is below the price it was uploaded at. It can be retried once CPT Studio records a payment.';
  const translated = 'Codifíquelo para el 14 de noviembre de 2026';
  const lost = view => {
    const status = view.card().querySelector('#needStatus');
    return [status.text === LOST_WORDS, status.getAttribute('data-lost'), status.getAttribute('tabindex')];
  };
  const setUp = answer => {
    const view = clockedView(answer, { ms: Date.now() });
    const box = view.card().querySelector('#needDate');
    box.value = OWN_TYPED;
    view.page.onChange({ target: box });
    return { view, box, code: view.card().querySelector('#needCode') };
  };
  await t.test('the translator turned off, then Code it: its send\'s words, then billing\'s refusal - neither in the translation room', async () => {
    let gate;
    const { view, code } = setUp(() => new Promise(resolve => { gate = () => resolve({ status: 200, body: { results: [{ id: ID(60),
      outcome: 'refused', error: prepaidShort, billing: 'funds' }] } }); }));
    const own = code.textContent;
    code.textContent = translated;  // a translator that ignores translate="no"
    await pointerPress(view.page, code);
    assert.deepEqual(lost(view), [true, '', '0'], 'control: the translation sentence in its room, in the Tab order');
    code.textContent = own;  // the translation turned off: Code it's own words back
    const pressed = pointerPress(view.page, code);
    await settle();
    assert.equal(view.reg.calls.filter(call => call.path === bulk.DATES_URL).length, 1, 'control: the date sent');
    assert.deepEqual(lost(view), [false, null, '-1'], 'the send\'s words said in the translation room, kept in the Tab order');
    gate();
    await pressed;
    await pause();
    assert.equal(view.card().querySelector('#needStatus').text, prepaidShort, 'control: billing\'s refusal said');
    assert.deepEqual(lost(view), [false, null, '-1'], 'a refusal that draws nothing anew said in the translation room');
  });
  await t.test('the box emptied, then Code it: the empty box\'s words', async () => {
    const { view, box, code } = setUp(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }));
    code.textContent = translated;
    await pointerPress(view.page, code);
    assert.deepEqual(lost(view), [true, '', '0']);
    box.value = '';
    view.page.onChange({ target: box });
    await pointerPress(view.page, code);
    assert.deepEqual(lost(view), [false, null, '-1'], 'the empty box\'s words said in the translation room');
  });
  await t.test('control: pressed again with the translation still on - the sentence said again, in its room', async () => {
    const { view, code } = setUp(() => ({ status: 200, body: { results: [{ id: ID(60), outcome: 'started' }] } }));
    code.textContent = translated;
    await pointerPress(view.page, code);
    await pointerPress(view.page, code);
    assert.deepEqual(lost(view), [true, '', '0']);
    assert.deepEqual(view.reg.calls.filter(call => call.path === bulk.DATES_URL), [], 'control: nothing sent');
  });
});
