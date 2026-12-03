'use strict';
// The bulk upload's page logic (studio/static/studio/bulk.js): its pure parts, and the view driven through a fake
// registry - a batch uploaded one file at a time, stopped by billing's refusal, by the upload limit and by the role,
// a file refused on its own, the documents waiting for their date confirmed or left out, the page's escaping, and the
// read-only view of a member who cannot upload. Synthetic data only. Run: node --test tests/frontend/bulk.test.cjs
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
    slot: () => null, toast: message => toasts.push(message),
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

const listOf = rows => ({ status: 200, body: { documents: rows, needs_date: rows.length, limit: 200, batch: null, workspace: WORKSPACE } });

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

test('the files a batch takes: PDFs by name, not empty, at most 15 MB, at most 200; every other refused with why', () => {
  const chosen = [file('a.pdf'), file('b.PDF'), file('c.docx'), file('d.pdf', 0), file('e.pdf', bulk.MAX_BYTES + 1), file('f.pdf', bulk.MAX_BYTES)];
  const { files, refused } = bulk.pickFiles(chosen, 'medicaid', BYTES);
  assert.deepEqual(files.map(entry => [entry.name, entry.insurance, entry.status]),
    [['a.pdf', 'medicaid', 'waiting'], ['b.PDF', 'medicaid', 'waiting'], ['f.pdf', 'medicaid', 'waiting']]);
  assert.deepEqual(refused, [{ name: 'c.docx', why: bulk.PDF_ONLY }, { name: 'd.pdf', why: bulk.EMPTY },
    { name: 'e.pdf', why: bulk.TOO_LARGE }]);
  assert.ok(files.every(entry => /^[0-9a-f-]{36}$/.test(entry.key)));
  const many = bulk.pickFiles(Array.from({ length: bulk.MAX_FILES + 2 }, (_, i) => file(`n${i}.pdf`)), 'unknown', BYTES);
  assert.equal(many.files.length, bulk.MAX_FILES);
  assert.deepEqual(many.refused.map(item => item.why), [bulk.TOO_MANY, bulk.TOO_MANY]);
});

test('one file\'s upload: the file, its insurance, the batch, its own key, the attestation, and never a date', () => {
  const entry = { name: 'visit.pdf', file: { synthetic: true }, insurance: 'commercial', key: 'k1' };
  const form = bulk.uploadForm(entry, 'b1', FakeForm);
  assert.deepEqual(form.parts, [['file', { synthetic: true }, 'visit.pdf'], ['insurance', 'commercial'], ['batch', 'b1'],
    ['client_key', 'k1'], ['synthetic_attestation', 'yes']]);
  assert.equal(bulk.uploadForm({ ...entry, insurance: 'other' }, 'b1', FakeForm).get('insurance'), 'unknown');
});

test('an answer stops the batch, refuses its file alone, or uploads it', () => {
  assert.deepEqual(bulk.outcome({ status: 201, body: { id: ID(1) } }), { kind: 'uploaded', id: ID(1) });
  assert.equal(bulk.outcome({ status: 201, body: { id: 'x' } }).kind, 'stop', 'an id this page cannot read stops it');
  const billing = bulk.outcome({ status: 409, body: { error: 'Uploads are paused: what is available is below the price of one document.', details: { billing: 'funds' } } });
  assert.deepEqual(billing, { kind: 'stop', reason: 'billing', text: 'Uploads are paused: what is available is below the price of one document.' });
  const limit = bulk.outcome({ status: 429, body: { error: 'rate_limited', retry_after: 420 } });
  assert.equal(limit.kind, 'stop');
  assert.equal(limit.text, 'Not uploaded yet: CPT Studio takes 30 uploads per person in 10 minutes. Try these again in about 7 minutes.');
  assert.equal(bulk.outcome({ status: 429, body: {} }).text.endsWith('in a few minutes.'), true);
  assert.deepEqual(bulk.outcome({ status: 0, body: null }), { kind: 'stop', reason: 'offline', text: bulk.OFFLINE_TEXT });
  assert.equal(bulk.outcome({ status: 401, body: {} }).reason, 'session');
  assert.equal(bulk.outcome({ status: 409, body: { error_code: 'client_outdated' } }).reason, 'outdated');
  assert.deepEqual(bulk.outcome({ status: 403, body: { error: 'Your role in this workspace cannot change documents or decisions.' } }),
    { kind: 'stop', reason: 'role', text: 'Your role in this workspace cannot change documents or decisions.' });
  assert.deepEqual(bulk.outcome({ status: 400, body: { error: 'The file is larger than 15 MB.' } }), { kind: 'refused', text: 'The file is larger than 15 MB.' });
  assert.deepEqual(bulk.outcome({ status: 409, body: { error: 'This upload was already received.', details: {} } }),
    { kind: 'refused', text: 'This upload was already received.' });
  assert.equal(bulk.outcome({ status: 503, body: { error: 'This action is not available right now.' } }).kind, 'stop');
});

test('a row of the list is read defensively; where a date came from is said with the note\'s own words', () => {
  assert.equal(bulk.readRow({ id: 'x', state: 'needs_date' }), null);
  const settled = bulk.readRow(row(1, { state: 'processing', state_label: 'Processing', service_date: '2026-09-14',
    date: { source: 'label', quote: 'DOS: 09/14/2026', page: null, reason: null, found: [], suggested: null } }));
  assert.equal(bulk.dateMarkup(settled), '<strong>Sep 14, 2026</strong> <span class="bulk-source">from the note:</span> <q>DOS: 09/14/2026</q>');
  const read = bulk.readRow(row(2, { service_date: '2026-09-15', date: { source: 'read', quote: '<i>on 09/15/2026</i>' } }));
  assert.ok(bulk.dateMarkup(read).includes('read by the system from the note:</span> <q>&lt;i&gt;on 09/15/2026&lt;/i&gt;</q>'));
  const person = bulk.readRow(row(3, { service_date: '2026-09-16', date: { source: 'person' } }));
  assert.equal(bulk.dateMarkup(person), '<strong>Sep 16, 2026</strong> <span class="bulk-source">entered by a person</span>');
  const odd = bulk.readRow(row(4, { date: { found: [{ date: '2026-13-01', quote: 'x' }, { date: '2026-09-14', quote: 'DOS: 09/14/2026' }],
    suggested: { date: 'soon', quote: 'y' } } }));
  assert.deepEqual([odd.found.length, odd.suggested], [1, null], 'a date that is no day is never offered');
});

test('why a document waits is said in plain words, never its reason\'s word', () => {
  assert.equal(bulk.reasonText('disagrees'), bulk.REASONS.disagrees);
  for (const reason of ['quote_not_found', 'birth_date', 'quote_with_other_dates']) assert.equal(bulk.reasonText(reason), bulk.UNCHECKED_TEXT);
  for (const reason of ['hold', 'busy', 'unknown', 'not_run', 'sent_before']) assert.equal(bulk.reasonText(reason), bulk.NOT_READ_TEXT);
});

test('the confirm takes a real date or Leave out, and only for a document still waiting', () => {
  const rows = [row(1), row(2), row(3), row(4, { state: 'processing' })].map(bulk.readRow);
  const typed = new Map([[ID(1), { date: '2026-09-14', leave: false }], [ID(2), { date: '2026-02-30', leave: false }],
    [ID(3), { date: '', leave: true }], [ID(4), { date: '2026-09-14', leave: false }]]);
  assert.deepEqual(bulk.confirmItems(rows, typed), [{ id: ID(1), service_date: '2026-09-14' }, { id: ID(3), leave_out: true }]);
});

test('the compact list: each document, why it waits, the dates the note gives to pick, a date box and Leave out - escaped', () => {
  const ui = Object.assign(bulk.freshUi(), { canReview: true, pendingLoaded: true, pending: [bulk.readRow(row(1, {
    title: '<script>x</script>.pdf', date: { reason: 'disagrees', found: [{ date: '2026-09-14', quote: 'DOS: 09/14/2026' }],
      suggested: { date: '2026-09-16', quote: 'Seen again "09/16/2026"', page: 1 } } }))] });
  const html = bulk.pendingMarkup(ui);
  const tree = dom(html);
  assert.equal(tree.all('li[data-pending]').length, 1);
  assert.ok(html.includes('&lt;script&gt;x&lt;/script&gt;.pdf'));
  assert.ok(!html.includes('<script>'));
  assert.deepEqual(tree.all('button[data-bulk="pick"]').map(el => el.attr('data-date')), ['2026-09-14', '2026-09-16']);
  assert.ok(tree.one(`input[data-bulk-date="${ID(1)}"]`));
  assert.ok(tree.one(`input[data-bulk-leave="${ID(1)}"]`));
  assert.ok(tree.one('button[data-bulk="confirm"]'));
  assert.ok(!/ on[a-z]+=| style=/.test(html), 'no handler or style attribute in what it draws');
  const readOnly = dom(bulk.pendingMarkup({ ...ui, canReview: false }));
  assert.deepEqual([readOnly.all('button').length, readOnly.all('input').length], [0, 0]);
});

// --- the view, through a fake registry -------------------------------------------------------------------------------

test('the view registers once, as Upload many, and a member who cannot upload reads it without its controls', async () => {
  const { reg, place } = view(path => listOf([row(1)]), { canReview: false });
  assert.deepEqual([...reg.views.keys()], ['bulk']);
  assert.equal(reg.views.get('bulk').title, 'Upload many');
  await reg.views.get('bulk').render(place);
  const tree = dom(place.innerHTML);
  assert.ok(place.innerHTML.includes(bulk.READ_ONLY));
  assert.equal(tree.all('input').length, 0);
  assert.equal(tree.all('li[data-pending]').length, 1);
});

test('a batch uploads one file at a time; a file refused on its own does not stop it; billing\'s refusal stops it and names every file not uploaded', async () => {
  let n = 0;
  const answers = (path, init) => {
    if (path === bulk.UPLOAD_URL) {
      n += 1;
      if (n === 2) return { status: 400, body: { error: 'The file is larger than 15 MB.' } };
      if (n === 4) return { status: 409, body: { error: 'Uploads are paused: what is available is below the price of one document.', details: { billing: 'funds' } } };
      return { status: 201, body: { id: ID(n) } };
    }
    return listOf([]);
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
  const statuses = page.state.ui.entries.map(entry => entry.status);
  assert.deepEqual(statuses, ['uploaded', 'refused', 'uploaded', 'not_uploaded', 'not_uploaded']);
  assert.ok(place.innerHTML.includes('5 files: 2 uploaded, 3 not uploaded.'));
  assert.ok(place.innerHTML.includes('Uploads are paused: what is available is below the price of one document.'));
  const missing = dom(place.innerHTML).all('.bulk-missing li').map(el => el.text);
  assert.deepEqual(missing, ['2.pdf: The file is larger than 15 MB.',
    '4.pdf: Uploads are paused: what is available is below the price of one document.',
    '5.pdf: Uploads are paused: what is available is below the price of one document.']);
  assert.ok(dom(place.innerHTML).one('button[data-bulk="retry"]'), 'the files not uploaded can be tried again');
  assert.ok(reg.calls.some(call => call.path === `${bulk.LIST_URL}?batch=${batch}`), 'the batch\'s documents are read');
});

test('the upload limit stops the batch with how long to wait, and trying again sends the same files with the same keys', async () => {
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
  assert.ok(place.innerHTML.includes('Try these again in 60 seconds.'));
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
  assert.deepEqual(page.state.ui.entries.map(entry => [entry.status, entry.why]), [['uploaded', ''], ['not_uploaded', bulk.STOPPED_TEXT]]);
});

test('the person confirms dates and leaves files out in one send; each result is shown; a refused one keeps its date', async () => {
  let pending = [row(1), row(2), row(3)];
  const answers = (path, init) => {
    if (path === bulk.DATES_URL) {
      assert.deepEqual(init.json, { items: [{ id: ID(1), service_date: '2026-09-14' }, { id: ID(2), leave_out: true },
        { id: ID(3), service_date: '2026-09-20' }] });
      pending = [row(3)];
      return { status: 200, body: { results: [{ id: ID(1), outcome: 'started' }, { id: ID(2), outcome: 'left_out' },
        { id: ID(3), outcome: 'refused', error: 'A date of service cannot be later than today.' }], workspace: WORKSPACE } };
    }
    return listOf(pending);
  };
  const { reg, place, page } = view(answers);
  await page.renderView(place);
  page.state.ui.typed.set(ID(1), { date: '2026-09-14', leave: false });
  page.state.ui.typed.set(ID(2), { date: '', leave: true });
  page.state.ui.typed.set(ID(3), { date: '2026-09-20', leave: false });
  await page.confirm();
  assert.deepEqual(reg.toasts, ['1 confirmed: coding has started; 1 left out.']);
  const tree = dom(place.innerHTML);
  assert.deepEqual(tree.all('li[data-pending]').map(el => el.attr('data-pending')), [ID(3)]);
  assert.ok(place.innerHTML.includes('A date of service cannot be later than today.'));
  assert.equal(tree.one(`input[data-bulk-date="${ID(3)}"]`).attr('value'), '2026-09-20');
});

test('a confirm with nothing chosen sends nothing', async () => {
  const { reg, place, page } = view(() => listOf([row(1)]));
  await page.renderView(place);
  await page.confirm();
  assert.ok(place.innerHTML.includes(bulk.CONFIRM_NONE));
  assert.equal(reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0);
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
