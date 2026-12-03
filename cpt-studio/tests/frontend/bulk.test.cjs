'use strict';
// The bulk upload's page logic (studio/static/studio/bulk.js): its pure parts, and the view driven through a fake
// registry - a batch uploaded one file at a time, stopped by billing's refusal, by the batch's limit and by the role,
// a file refused on its own, the documents waiting for their date confirmed with one click or left out, the page's
// escaping, and the read-only view of a member who cannot upload - and through the REAL page registry (app.js's
// registry(), as refutation 1 drove it): the batch kept through a sign-in (X3) and the view's refreshes marked as polls
// (X4). Synthetic data only. Run: node --test tests/frontend/bulk.test.cjs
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
  const billing = bulk.outcome({ status: 409, body: { error: 'Uploads are paused: what is available is below the price of one document.', details: { billing: 'funds' } } });
  assert.deepEqual(billing, { kind: 'stop', reason: 'billing', text: 'Uploads are paused: what is available is below the price of one document.' });
  const limit = bulk.outcome({ status: 429, body: { error: 'rate_limited', retry_after: 42 } });
  assert.equal(limit.kind, 'stop');
  assert.equal(limit.text, 'Not uploaded yet: another batch of yours is still being uploaded, and CPT Studio takes one batch at a time. Try these again in 42 seconds.');
  assert.deepEqual(bulk.outcome({ status: 429, body: null }), { kind: 'stop', reason: 'limit', retryAfter: null, text: bulk.BUSY_TEXT },
    'nginx\'s own 429 (no JSON): the server is taking many uploads');
  assert.deepEqual(bulk.outcome({ status: 200, body: { id: ID(2), already_uploaded: true } }), { kind: 'uploaded', id: ID(2), already: true });
  assert.equal(bulk.outcome({ status: 200, body: { id: ID(2) } }).kind, 'stop', 'a 200 that says nothing of the batch is not an upload');
  assert.deepEqual(bulk.outcome({ status: 409, body: { error: 'A batch takes at most 200 files. Upload the rest as another batch.', details: { bulk: 'batch_full' } } }),
    { kind: 'stop', reason: 'batch_full', text: 'A batch takes at most 200 files. Upload the rest as another batch.' });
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
  // settled with no person only when the two reads agreed (D555): said with the words of the label they agreed on
  const settled = bulk.readRow(row(1, { state: 'processing', state_label: 'Processing', service_date: '2026-09-14',
    date: { source: 'agreed', quote: 'DOS: 09/14/2026', page: 1, reason: null, found: [], suggested: null } }));
  assert.equal(bulk.dateMarkup(settled), '<strong>Sep 14, 2026</strong> <span class="bulk-source">read from the note:</span> <q>DOS: 09/14/2026</q>');
  const escaped = bulk.readRow(row(2, { service_date: '2026-09-15', date: { source: 'agreed', quote: '<i>DOS 09/15/2026</i>' } }));
  assert.ok(bulk.dateMarkup(escaped).includes('read from the note:</span> <q>&lt;i&gt;DOS 09/15/2026&lt;/i&gt;</q>'));
  for (const gone of ['label', 'read']) {  // the sources of the rule D555 replaced: never shown as one
    assert.equal(bulk.readRow(row(5, { service_date: '2026-09-15', date: { source: gone, quote: 'DOS 09/15/2026' } })).source, null, gone);
  }
  const person = bulk.readRow(row(3, { service_date: '2026-09-16', date: { source: 'person' } }));
  assert.equal(bulk.dateMarkup(person), '<strong>Sep 16, 2026</strong> <span class="bulk-source">entered by a person</span>');
  const odd = bulk.readRow(row(4, { date: { found: [{ date: '2026-13-01', quote: 'x' }, { date: '2026-09-14', quote: 'DOS: 09/14/2026' }],
    suggested: { date: 'soon', quote: 'y' } } }));
  assert.deepEqual([odd.found.length, odd.suggested], [1, null], 'a date that is no day is never offered');
});

test('why a document waits is said in plain words, never its reason\'s word - and never calls a date it offers another event\'s', () => {
  for (const reason of ['disagrees', 'unconfirmed', 'day_first', 'other_event', 'unchecked', 'no_date', 'stopped', 'billing', 'not_started']) {
    assert.equal(bulk.reasonText(reason), bulk.REASONS[reason], reason);
  }
  for (const reason of ['hold', 'busy', 'unknown', 'not_run', 'sent_before', 'storage']) assert.equal(bulk.reasonText(reason), bulk.NOT_READ_TEXT);
  // only the reason under which nothing of the system's read is offered names another event
  assert.deepEqual(Object.keys(bulk.REASONS).filter(reason => /another event/.test(bulk.REASONS[reason])), ['other_event']);
  assert.ok(bulk.REASONS.other_event.includes('not offered'));
});

test('the confirm takes a real date or Leave out, and only for a document still waiting', () => {
  const rows = [row(1), row(2), row(3), row(4, { state: 'processing' })].map(bulk.readRow);
  const typed = new Map([[ID(1), { date: '2026-09-14', leave: false }], [ID(2), { date: '2026-02-30', leave: false }],
    [ID(3), { date: '', leave: true }], [ID(4), { date: '2026-09-14', leave: false }]]);
  assert.deepEqual(bulk.confirmItems(rows, typed), [{ id: ID(1), service_date: '2026-09-14' }, { id: ID(3), leave_out: true }]);
});

test('the compact list: each document, why it waits, the date the system read filled in, the dates the note labels to pick, a date box and Leave out - escaped', () => {
  const ui = Object.assign(bulk.freshUi(), { canReview: true, pendingLoaded: true, pending: [bulk.readRow(row(1, {
    title: '<script>x</script>.pdf', date: { reason: 'disagrees', found: [{ date: '2026-09-14', quote: 'DOS: 09/14/2026' },
      { date: '2026-09-16', quote: 'Seen again 09/16/2026' }], suggested: { date: '2026-09-16', quote: 'Seen again "09/16/2026"', page: 1 } } }))] });
  const html = bulk.pendingMarkup(ui);
  const tree = dom(html);
  assert.equal(tree.all('li[data-pending]').length, 1);
  assert.ok(html.includes('&lt;script&gt;x&lt;/script&gt;.pdf'));
  assert.ok(!html.includes('<script>'));
  // the system's read: filled in (one click confirms it), shown with the note's words; never offered twice
  assert.equal(tree.one(`input[data-bulk-date="${ID(1)}"]`).attr('value'), '2026-09-16');
  assert.ok(html.includes('Read by the system: <strong>Sep 16, 2026</strong> from <q>Seen again &quot;09/16/2026&quot;</q>'));
  assert.deepEqual(tree.all('button[data-bulk="pick"]').map(el => el.attr('data-date')), ['2026-09-14']);
  assert.ok(html.includes(bulk.REASONS.disagrees));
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

// --- refutation 1 (REFUTE-1.md) and the lead's ruling D555: the one-click confirm, the practice, the pace -------------

test('F6 (page): what the list offers is never the reading it refused, and no sentence calls a date it offers another event\'s', () => {
  // a note written day first: its date is offered read day first, the page says so, and the US reading is nowhere
  const dayFirst = bulk.readRow(row(7, { date: { source: null, quote: null, page: null, reason: 'day_first',
    found: [{ date: '2026-04-03', quote: 'DOS: 03/04/2026' }], suggested: null, day_first: true } }));
  const html = bulk.pendingMarkup({ ...bulk.freshUi(), pending: [dayFirst], pendingLoaded: true, canReview: true });
  assert.ok(!html.includes('data-date="2026-03-04"'), 'the reading R1 refuses is never a pick');
  assert.ok(html.includes('data-date="2026-04-03"') && html.includes('Apr 3, 2026: “DOS: 03/04/2026”'));
  assert.ok(html.includes(bulk.REASONS.day_first));
  // the system read another event's date: nothing of it offered, and the sentence says so
  const other = bulk.readRow(row(8, { date: { source: null, quote: null, page: null, reason: 'other_event', found: [], suggested: null } }));
  const otherHtml = bulk.pendingMarkup({ ...bulk.freshUi(), pending: [other], pendingLoaded: true, canReview: true });
  assert.equal(dom(otherHtml).all('button[data-bulk="pick"]').length, 0);
  assert.equal(dom(otherHtml).one(`input[data-bulk-date="${ID(8)}"]`).attr('value'), '');
  assert.ok(otherHtml.includes(bulk.REASONS.other_event));
  // a note read day first whose date the system read: the sentence adds that its dates are shown read day first
  const read = bulk.readRow(row(9, { date: { reason: 'unconfirmed', found: [], suggested: { date: '2026-04-03', quote: 'Date: 03/04/2026' }, day_first: true } }));
  assert.ok(bulk.pendingMarkup({ ...bulk.freshUi(), pending: [read], pendingLoaded: true, canReview: true }).includes(bulk.DAY_FIRST_TEXT));
});

test('the one click: the date the system read is filled in, and one Confirm sends it with the person\'s own choices', async () => {
  let sent = null;
  const answers = (path, init) => {
    if (path === bulk.DATES_URL) {
      sent = init.json;
      return { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: item.leave_out ? 'left_out' : 'started' })) } };
    }
    return listOf(sent ? [] : [row(1, { date: { reason: 'unconfirmed', found: [], suggested: { date: '2026-09-15', quote: 'performed on 09/15/2026', page: 1 } } }),
      row(2, { date: { reason: 'disagrees', found: [{ date: '2026-09-14', quote: 'DOS: 09/14/2026' }], suggested: { date: '2026-09-16', quote: 'Seen 09/16/2026' } } }),
      row(3)]);
  };
  const { reg, place, page } = view(answers);
  await page.renderView(place);
  page.state.ui.typed.set(ID(2), { date: '2026-09-14', leave: false });  // the person picks the label's date instead
  await page.confirm();
  assert.deepEqual(sent, { items: [{ id: ID(1), service_date: '2026-09-15' }, { id: ID(2), service_date: '2026-09-14' }] },
    'the read date confirmed as it was filled in; a row with nothing filled in is not sent');
  assert.deepEqual(reg.toasts, ['2 confirmed: coding has started.']);
});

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
  for (const [name, user, practice, now] of [['another person', 'u2', WORKSPACE, 6_000], ['another practice', 'u1', ID(99), 6_000],
    ['older than a day', 'u1', WORKSPACE, 5_000 + bulk.STORE_MS + 1], ['from the future', 'u1', WORKSPACE, 4_000]]) {
    assert.equal(bulk.readRecord(raw, user, practice, now), null, name);
  }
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

// this tab's session storage, as the browser wiring gives it (a page that leaves and one that comes back share it)
function tabStore() {
  const kept = new Map();
  return { kept, get: () => (kept.has('k') ? kept.get('k') : null), set: value => kept.set('k', value), remove: () => kept.delete('k') };
}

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
    const raw = store.get();
    assert.ok(raw && !raw.includes('note-'), raw);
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
    assert.equal(store.get(), null, 'nothing left to send: nothing kept');
  });
});

test('X3: a kept batch is offered only to its own person in its own practice, and Start a new batch forgets it', async () => {
  const store = tabStore();
  const ui = Object.assign(bulk.freshUi(), { batch: ID(80), batchPractice: WORKSPACE });
  ui.record.set(bulk.fingerprint(realFiles()[0]), { key: ID(81), status: 'pending', id: '', insurance: 'unknown' });
  store.set(bulk.batchRecord(ui, 'fa000000-0000-4000-8000-0000000000a2', Date.now()));  // another person's
  await withRealRegistry(() => ({ status: 200, body: { documents: [], workspace: WORKSPACE } }), async () => {
    const place = { innerHTML: '', isConnected: true, contains: () => true };
    const page = bulk.createBulk({ registry: app.registry(), location: global.location, random: RANDOM, setTimer: () => 1, clearTimer: () => {}, store });
    await page.renderView(place);
    assert.ok(!place.innerHTML.includes('stopped before every file'));
    assert.equal(store.get(), null, 'another person\'s batch: dropped unread');
    store.set(bulk.batchRecord(ui, 'fa000000-0000-4000-8000-0000000000a1', Date.now()));  // this person's
    const again = bulk.createBulk({ registry: app.registry(), location: global.location, random: RANDOM, setTimer: () => 1, clearTimer: () => {}, store });
    await again.renderView(place);
    assert.ok(place.innerHTML.includes('data-bulk="forget"'));
    again.onClick({ target: { closest: () => ({ getAttribute: () => 'forget' }) } });
    assert.equal(store.get(), null);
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
