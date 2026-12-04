'use strict';
// The bulk upload's page logic (studio/static/studio/bulk.js): its pure parts, and the view driven through a fake
// registry - a batch uploaded one file at a time, stopped by billing's refusal, by the batch's limit and by the role,
// a file refused on its own, the documents waiting for their date confirmed with one click or left out, the page's
// escaping, and the read-only view of a member who cannot upload - and through the REAL page registry (app.js's
// registry(), as refutation 1 drove it): the batch kept through a sign-in (X3) and the view's refreshes marked as polls
// (X4). Refutation 2's page findings (OC4, OC8, P-REDRAW, P-INS, P-PERSON, L1, L2, W1) each have their test below.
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
  assert.equal(limit.text, 'Not uploaded yet: CPT Studio takes one batch at a time, and another batch of yours had a file uploaded just now. Try these again in 42 seconds.');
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
  // refutation 2: another person's batch (P-PERSON) and a closed practice (L1) stop the batch, as a full batch does
  assert.deepEqual(bulk.outcome({ status: 409, body: { error: 'Started by another person.', details: { bulk: 'batch_person' } } }),
    { kind: 'stop', reason: 'batch_person', text: 'Started by another person.' });
  assert.deepEqual(bulk.outcome({ status: 400, body: { error: 'This practice is closed.', details: { bulk: 'closed' } } }),
    { kind: 'stop', reason: 'closed', text: 'This practice is closed.' });
  assert.equal(bulk.outcome({ status: 400, body: { error: 'This practice is closed.', details: {} } }).kind, 'refused');
});

test('a row of the list is read defensively; where a date came from is said with the note\'s own words', () => {
  assert.equal(bulk.readRow({ id: 'x', state: 'needs_date' }), null);
  // settled with no person when two readings agreed, or a third chose one of their dates (D566): said with the words
  const settled = bulk.readRow(row(1, { state: 'processing', state_label: 'Processing', service_date: '2026-09-14',
    date: { source: 'agreed', quote: 'DOS: 09/14/2026', page: 1, reads: ['a', 'b'], reason: null, found: [], suggested: null } }));
  // repair 7: plain words, for a place of one line - escaped where it is drawn (D626 (A))
  assert.equal(bulk.dateText(settled), 'Sep 14, 2026, two readings agreed: “DOS: 09/14/2026”');
  assert.deepEqual(settled.reads, ['a', 'b']);
  const refereed = bulk.readRow(row(6, { service_date: '2026-10-14', date: { source: 'referee', quote: 'Encounter Date: 10/14/2026', reads: ['c', 'b', 'x'] } }));
  assert.equal(bulk.dateText(refereed), 'Oct 14, 2026, a third reading chose it: “Encounter Date: 10/14/2026”');
  assert.deepEqual(refereed.reads, ['c', 'b'], 'a reading this page does not know is never named');
  const escaped = bulk.readRow(row(2, { service_date: '2026-09-15', date: { source: 'agreed', quote: '<i>DOS 09/15/2026</i>' } }));
  assert.equal(bulk.dateText(escaped), 'Sep 15, 2026, two readings agreed: “<i>DOS 09/15/2026</i>”');
  const drawn = bulk.entryMarkup({ name: 'x.pdf', size: 1, status: 'uploaded', id: ID(2) }, 0, bulk.freshUi(), new Map([[ID(2), escaped]]));
  assert.ok(drawn.includes('&lt;i&gt;DOS 09/15/2026&lt;/i&gt;') && !drawn.includes('<i>'), drawn);
  for (const gone of ['label', 'read']) {  // the sources of the rule D555 replaced: never shown as one
    assert.equal(bulk.readRow(row(5, { service_date: '2026-09-15', date: { source: gone, quote: 'DOS 09/15/2026' } })).source, null, gone);
  }
  const person = bulk.readRow(row(3, { service_date: '2026-09-16', date: { source: 'person' } }));
  assert.equal(bulk.dateText(person), 'Sep 16, 2026, entered by a person');
  const odd = bulk.readRow(row(4, { date: { found: [{ date: '2026-13-01', quote: 'x' }, { date: '2026-09-14', quote: 'DOS: 09/14/2026' }],
    suggested: { date: 'soon', quote: 'y' } } }));
  assert.deepEqual([odd.found.length, odd.suggested], [1, null], 'a date that is no day is never offered');
});

test('why a document waits is said in plain words, never its reason\'s word - and never calls a date it offers another event\'s', () => {
  // REFUTE-4's DATE4-2: a reading whose outcome is unknown is said so (its row says when it can be read again)
  for (const reason of ['unsure', 'no_date', 'old', 'stopped', 'billing', 'not_started', 'hold', 'unknown']) {
    assert.equal(bulk.reasonText(reason), bulk.REASONS[reason], reason);
  }
  for (const reason of ['busy', 'not_run', 'sent_before', 'storage', 'unconfirmed', 'other_event']) {
    assert.equal(bulk.reasonText(reason), bulk.NOT_READ_TEXT, reason);
  }
  // OC7: no sentence says anything of a date it offers but what the readings said
  assert.deepEqual(Object.values(bulk.REASONS).filter(words => /another event|not confirmed|not offered/.test(words)), []);
});

test('the confirm takes a real date or Leave out, and only for a document still waiting', () => {
  const rows = [row(1), row(2), row(3), row(4, { state: 'processing' })].map(bulk.readRow);
  const typed = new Map([[ID(1), { date: '2026-09-14', leave: false }], [ID(2), { date: '2026-02-30', leave: false }],
    [ID(3), { date: '', leave: true }], [ID(4), { date: '2026-09-14', leave: false }]]);
  assert.deepEqual(bulk.confirmItems(rows, typed), [{ id: ID(1), service_date: '2026-09-14' }, { id: ID(3), leave_out: true }]);
});

test('the compact list: each document, why it waits, the date the system read filled in, the dates the note labels to pick, a date box and Leave out - escaped', () => {
  const listed = [bulk.readRow(row(1, {
    title: '<script>x</script>.pdf', date: { reason: 'unsure', found: [{ date: '2026-09-14', quote: 'DOS: 09/14/2026', read: 'a' },
      { date: '2026-09-16', quote: 'Seen again 09/16/2026', read: 'b' }],
      suggested: { date: '2026-09-16', quote: 'Seen again "09/16/2026"', page: 1, read: 'c', why: 'The <b>visit</b> line.' } } }))];
  const ui = Object.assign(bulk.freshUi(), { canReview: true, pendingLoaded: true, pending: listed, listed });
  const html = bulk.pendingMarkup(ui);
  const tree = dom(html);
  assert.equal(tree.all('li[data-pending]').length, 1);
  assert.ok(html.includes('&lt;script&gt;x&lt;/script&gt;.pdf'));
  assert.ok(!html.includes('<script>') && !html.includes('<b>'));
  // the reading's suggestion: filled in (one click confirms it), shown with the note's words and why; never twice
  assert.equal(tree.one(`input[data-bulk-date="${ID(1)}"]`).attr('value'), '2026-09-16');
  assert.ok(html.includes('Suggested by a third reading: <strong>Sep 16, 2026</strong> from <q>Seen again &quot;09/16/2026&quot;</q><small>The &lt;b&gt;visit&lt;/b&gt; line.</small>'));
  assert.deepEqual(tree.all('button[data-bulk="pick"]').map(el => [el.attr('data-date'), el.text]),
    [['2026-09-14', 'The note\'s text: Sep 14, 2026, “DOS: 09/14/2026”']]);
  assert.ok(html.includes(bulk.REASONS.unsure));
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
  // repair 7: the files not uploaded, by why, said in the status place - no list of them drawn at the upload's end (D626 (A))
  assert.equal(page.state.ui.status, '5 files: 2 uploaded, 3 not uploaded. 2.pdf: The file is larger than 15 MB. '
    + '4.pdf, 5.pdf: Uploads are paused: what is available is below the price of one document.');
  assert.equal(dom(place.innerHTML).one('button[data-bulk="retry"]').attr('disabled'), null, 'the files not uploaded can be tried again');
  // read in the practice it was started in (REFUTE-3's R3-ACCESS-3)
  assert.ok(reg.calls.some(call => call.path === `${bulk.LIST_URL}?batch=${batch}&workspace=${WORKSPACE}`), 'the batch\'s documents are read');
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
  // repair 6: said in the status place, refusals counted (D621's sixth principle) - it was a toast
  assert.equal(page.state.ui.status, '1 confirmed: coding has started; 1 left out. 1 not confirmed: each row says why.');
  assert.ok(place.innerHTML.includes(page.state.ui.status) && reg.toasts.length === 0);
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
  // the list offers only what the readings said, each date named by its reading and shown with its words; a date a
  // row does not carry is offered nowhere, and no sentence of the list names another event
  const unsure = bulk.readRow(row(7, { date: { reason: 'unsure', suggested: null,
    found: [{ date: '2026-09-16', quote: 'Date of surgery: 09/16/2026', read: 'a' }, { date: '2026-10-14', quote: 'Seen 10/14/2026', read: 'b' }] } }));
  const html = bulk.pendingMarkup({ ...bulk.freshUi(), listed: [unsure], pendingLoaded: true, canReview: true });
  assert.deepEqual(dom(html).all('button[data-bulk="pick"]').map(el => el.text),
    ['The note\'s text: Sep 16, 2026, “Date of surgery: 09/16/2026”', 'The pages as printed: Oct 14, 2026, “Seen 10/14/2026”']);
  assert.equal(dom(html).one(`input[data-bulk-date="${ID(7)}"]`).attr('value'), '', 'nothing filled in that no reading suggested');
  assert.ok(html.includes('The readings:') && !/another event/.test(html));
  const none = bulk.readRow(row(8, { date: { reason: 'no_date', found: [], suggested: null } }));
  const noneHtml = bulk.pendingMarkup({ ...bulk.freshUi(), listed: [none], pendingLoaded: true, canReview: true });
  assert.equal(dom(noneHtml).all('button[data-bulk="pick"]').length, 0);
  assert.ok(noneHtml.includes(bulk.REASONS.no_date));
});

test('the one click: the date the system read is filled in, and one Confirm sends it with the person\'s own choices', async () => {
  let sent = null;
  const answers = (path, init) => {
    if (path === bulk.DATES_URL) {
      sent = init.json;
      return { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: item.leave_out ? 'left_out' : 'started' })) } };
    }
    return listOf(sent ? [] : [row(1, { date: { reason: 'unsure', found: [], suggested: { date: '2026-09-15', quote: 'performed on 09/15/2026', page: 1, read: 'c' } } }),
      row(2, { date: { reason: 'unsure', found: [{ date: '2026-09-14', quote: 'DOS: 09/14/2026', read: 'a' }], suggested: { date: '2026-09-16', quote: 'Seen 09/16/2026', read: 'c' } } }),
      row(3)]);
  };
  const { reg, place, page } = view(answers);
  await page.renderView(place);
  page.state.ui.typed.set(ID(2), { date: '2026-09-14', leave: false });  // the person picks the label's date instead
  await page.confirm();
  assert.deepEqual(sent, { items: [{ id: ID(1), service_date: '2026-09-15' }, { id: ID(2), service_date: '2026-09-14' }] },
    'the read date confirmed as it was filled in; a row with nothing filled in is not sent');
  assert.equal(page.state.ui.status, '2 confirmed: coding has started.');  // repair 6: the status place, not a toast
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
const pick = (page, id, date) => page.onClick({ target: { closest: () => ({ getAttribute: name => ({ 'data-bulk': 'pick', 'data-id': id, 'data-date': date })[name] }) } });
const BATCH_ID = '7b000000-0000-4000-8000-000000000001';

// A batch still being read: note 0 (uploaded first) is still reading; notes 1 and 2 wait; ``state.stage`` 2: note 0's
// read has landed, a reading's pick filled in (the overconfirm lens's batchAnswers)
function batchAnswers(state, gate = null) {
  return (path, init) => {
    if (path === bulk.DATES_URL) {
      state.sent = init.json;
      return { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'started' })) } };
    }
    const zero = state.stage === 1 ? row(0, { state: 'reading_date', state_label: 'Reading the date of service' })
      : row(0, { date: { reason: 'unsure', found: [], suggested: { date: '2026-09-16', quote: 'Date of surgery: 09/16/2026', page: 1, read: 'c' } } });
    const rows = [zero,
      row(1, { date: { reason: 'unsure', found: [], suggested: { date: '2026-10-14', quote: 'Date of Service: 10/14/2026', page: 1, read: 'c' } } }),
      row(2, { date: { reason: 'unsure', found: [{ date: '2026-10-20', quote: 'DOS: 10/20/2026', read: 'a' }], suggested: { date: '2026-10-21', quote: 'Seen 10/21/2026', page: 1, read: 'c' } } })];
    if (gate && state.stage === 2 && path.startsWith(`${bulk.LIST_URL}?batch=`)) return gate.then(() => listOf(rows));
    return listOf(rows);
  };
}

function timedView(answers, timers, options = {}) {
  const reg = registry(answers, options);
  const place = options.slot || slot();
  const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm,
    setTimer: fn => { timers.push(fn); return timers.length; }, clearTimer: () => {} });
  page.start(null);
  return { reg, place, page };
}

test('OC4: one Confirm sends only the rows the person had in front of them, never a row a refresh brought in since', async () => {
  const state = { stage: 1, sent: null };
  const timers = [];
  const { place, page } = timedView(batchAnswers(state), timers);
  page.state.ui.batch = BATCH_ID;  // the batch this page uploaded: its rows move, so the view reads them every 5 s
  await page.renderView(place);
  const before = dom(place.innerHTML).all('li[data-pending]').map(el => el.attr('data-pending'));
  assert.deepEqual(before, [ID(1), ID(2)], 'control: the person sees notes 1 and 2');
  pick(page, ID(2), '2026-10-20');
  state.stage = 2;  // five seconds later note 0's read has landed
  timers[timers.length - 1]();
  await settle();
  const after = dom(place.innerHTML).all('li[data-pending]').map(el => el.attr('data-pending'));
  assert.deepEqual(after, [ID(1), ID(2)], 'the list the person is reading is not redrawn under them');
  assert.ok(place.innerHTML.includes(bulk.CHANGED_TEXT) && dom(place.innerHTML).one('button[data-bulk="show"]'),
    'the page says the list has changed');
  await page.confirm();
  assert.deepEqual(state.sent.items, [{ id: ID(1), service_date: '2026-10-14' }, { id: ID(2), service_date: '2026-10-20' }]);
  // after the Confirm the list is drawn again: note 0 now, with nothing of it sent
  assert.deepEqual(dom(place.innerHTML).all('li[data-pending]').map(el => el.attr('data-pending')), [ID(0), ID(1), ID(2)]);
});

test('OC4: one Confirm never sends a row the page has not drawn, whichever read answers first', async () => {
  let open;
  const gate = new Promise(resolve => { open = resolve; });
  const state = { stage: 1, sent: null };
  const timers = [];
  const { place, page } = timedView(batchAnswers(state, gate), timers);
  page.state.ui.batch = BATCH_ID;
  await page.renderView(place);
  pick(page, ID(2), '2026-10-20');
  state.stage = 2;
  timers[timers.length - 1]();
  await settle();
  const onScreen = dom(place.innerHTML).all('li[data-pending]').map(el => el.attr('data-pending'));
  const clicked = page.confirm();  // the person clicks Confirm while the batch's read is still out
  open();
  await clicked;
  assert.deepEqual(state.sent.items.map(item => item.id).filter(id => !onScreen.includes(id)), []);
});

test('OC8: Leave out, ticked and then unticked, gives the row back the date a reading suggested', async () => {
  const prefilled = row(1, { date: { reason: 'unsure', found: [], suggested: { date: '2026-09-15', quote: 'Date of Service: 09/15/2026', page: 1, read: 'c' } } });
  const { place, page } = view(() => listOf([prefilled]));
  await page.renderView(place);
  const box = () => dom(place.innerHTML).one(`input[data-bulk-date="${ID(1)}"]`).attr('value');
  assert.equal(box(), '2026-09-15', 'control: the suggestion is filled in');
  const change = checked => ({ target: { id: '', name: '', checked, hasAttribute: name => name === 'data-bulk-leave', getAttribute: () => ID(1) } });
  page.onChange(change(true));
  assert.deepEqual(bulk.confirmItems(page.state.ui.listed, page.state.ui.typed), [{ id: ID(1), leave_out: true }]);
  page.onChange(change(false));  // the person changes their mind
  assert.equal(box(), '2026-09-15');
  assert.deepEqual(bulk.confirmItems(page.state.ui.listed, page.state.ui.typed), [{ id: ID(1), service_date: '2026-09-15' }]);
  // a date the person typed survives the tick and the untick
  page.onChange({ target: { id: '', name: '', value: '2026-09-17', hasAttribute: name => name === 'data-bulk-date', getAttribute: () => ID(1) } });
  page.onChange(change(true));
  page.onChange(change(false));
  assert.equal(box(), '2026-09-17');
});

// A slot that finds its two parts, as the browser's does, recording every write: the whole view, or its upper part
function partedSlot() {
  const writes = [];
  const top = { set innerHTML(value) { writes.push('top'); this.html = value; }, get innerHTML() { return this.html; } };
  return { writes, isConnected: true, contains: () => true, top,
    set innerHTML(value) { writes.push('all'); this.html = value; }, get innerHTML() { return this.html; },
    querySelector: selector => (selector === '#bulkTop' ? top : null) };
}

test('P-REDRAW: the view\'s refreshes and the upload never redraw the list of dates to confirm', async () => {
  const timers = [];
  let n = 0;
  const place = partedSlot();
  const answers = path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(100 + (n += 1)) } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([row(101, { state: 'reading_date', state_label: 'Reading the date of service' })]);
    return listOf([row(1, { date: { reason: 'unsure', found: [], suggested: { date: '2026-09-14', quote: 'Seen in clinic on 09/14/2026', page: 1, read: 'c' } } })]);
  };
  const { page } = timedView(answers, timers, { slot: place });
  await page.renderView(place);
  assert.ok(place.innerHTML.includes(`data-bulk-date="${ID(1)}"`), 'control: the list is drawn');
  // the person starts typing the month (a date box fires change at every segment that makes a date)
  page.onChange({ target: { id: '', name: '', value: '2026-01-14', hasAttribute: name => name === 'data-bulk-date', getAttribute: () => ID(1) } });
  place.writes.length = 0;
  // a batch uploads meanwhile (a draw before each file), and the 5 s refreshes land
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  place.writes.length = 0;  // choosing files is the person's own act
  page.state.ui.attested = true;
  await page.upload();
  timers[timers.length - 1]();
  await settle();
  assert.ok(place.writes.length > 0 && place.writes.every(part => part === 'top'),
    `only the upper part was redrawn: ${JSON.stringify(place.writes)}`);
  // the person finishes the month, and the date sent is the one they typed
  page.onChange({ target: { id: '', name: '', value: '2026-10-14', hasAttribute: name => name === 'data-bulk-date', getAttribute: () => ID(1) } });
  assert.deepEqual(bulk.confirmItems(page.state.ui.listed, page.state.ui.typed), [{ id: ID(1), service_date: '2026-10-14' }]);
});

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
      const shown = dom(place.innerHTML).all('tr[data-entry]').slice(1).map(el => el.all('td')[1].text);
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
  page.chooseFiles(Array.from({ length: 50 }, (_, i) => file(`note-${i}.pdf`, 15 * 1024 * 1024)));
  page.state.ui.attested = true;
  await page.upload();
  assert.equal(reg.calls.filter(call => call.path === bulk.UPLOAD_URL).length, 2, 'the batch stops at the closed answer');
  assert.equal(page.state.ui.stopped, closed);
  // repair 7: every button of the batch drawn from the start, this one out of use (D626 (A))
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

test('W1: the batch\'s one-at-a-time answer never says another batch is still being uploaded', () => {
  const said = bulk.outcome({ status: 429, body: { error: 'rate_limited', retry_after: 58 } });
  assert.ok(!/still being uploaded/.test(said.text), said.text);
  assert.ok(said.text.includes('Try these again in 58 seconds.'));
});

test('a full batch\'s rest goes as another batch, with the same keys', async () => {
  let n = 0;
  const { reg, place, page } = view(path => {
    if (path !== bulk.UPLOAD_URL) return listOf([]);
    n += 1;
    if (n === 3) return { status: 409, body: { error: 'A batch takes at most 2 files. Upload the rest as another batch.', details: { bulk: 'batch_full' } } };
    return { status: 201, body: { id: ID(n) } };
  });
  await page.renderView(place);
  page.chooseFiles([file('1.pdf'), file('2.pdf'), file('3.pdf'), file('4.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  // repair 7: one label for every try again - a button's words never change under the person (D626 (A)) - the batch's
  // own sentence saying the rest goes as another batch
  assert.equal(dom(place.innerHTML).one('button[data-bulk="retry"]').text, 'Try the files not uploaded again');
  assert.ok(page.state.ui.status.includes('A batch takes at most 2 files. Upload the rest as another batch.'), page.state.ui.status);
  const first = reg.calls.filter(call => call.path === bulk.UPLOAD_URL).map(call => [call.form.get('batch'), call.form.get('client_key')]);
  await page.retry();
  const rest = reg.calls.filter(call => call.path === bulk.UPLOAD_URL).slice(first.length).map(call => [call.form.get('batch'), call.form.get('client_key')]);
  assert.equal(new Set(rest.map(([batch]) => batch)).size, 1);
  assert.notEqual(rest[0][0], first[0][0], 'another batch');
  assert.deepEqual(rest.map(([, key]) => key), [first[2][1], page.state.ui.entries[3].key], 'the same keys');
  assert.deepEqual(page.state.ui.entries.map(entry => entry.status), ['uploaded', 'uploaded', 'uploaded', 'uploaded']);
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

const box = (doc, id) => doc.slot.querySelector(`input[data-bulk-date="${id}"]`);
const leaveBox = (doc, id) => doc.slot.querySelector(`input[data-bulk-leave="${id}"]`);
const reading = n => row(n, { state: 'reading_date', state_label: 'Reading the date of service',
  date: { source: null, quote: null, page: null, reads: [], reason: null, found: [], suggested: null } });
const suggesting = (n, date, quote) => row(n, { date: { source: null, quote: null, page: null, reads: [], reason: 'unsure',
  found: [], suggested: { date, quote, page: 1, read: 'c', why: 'The pages show it.' } } });

// The late answer (PAGE-1): W waits, its date suggested; X and Y of the batch read their dates. A 5 s read of the list is
// made while X still reads, and its answer comes back late; X's read ends just after it (X waits, the surgery's date
// suggested). The person confirms W, the list is drawn again with X in it, and the person types X's date (or ticks its
// Leave out) - then the late answer lands, then Confirm
async function lateAnswer(act) {
  let open;
  const gate = new Promise(resolve => { open = resolve; });
  const server = { phase: 1, wConfirmed: false, sent: [], gated: false };
  const W = ID(50);
  const X = ID(101);
  const answers = (path, init) => {
    if (path === bulk.DATES_URL) {
      server.sent.push(init.json.items);
      for (const item of init.json.items) if (item.id === W) server.wConfirmed = true;
      return { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: item.leave_out ? 'left_out' : 'started' })), workspace: WORKSPACE } };
    }
    const x = server.phase === 1 ? reading(101) : suggesting(101, '2026-09-16', 'Date of surgery: 09/16/2026');
    const rows = [...(server.wConfirmed ? [] : [suggesting(50, '2026-09-10', 'Seen in clinic 09/10/2026')]), x, reading(102)];
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([x, reading(102)]);
    if (init.poll && server.phase === 1 && !server.gated) {  // read while X still reads; its answer comes back late
      server.gated = true;
      server.phase = 2;  // X's read ends just after this read was made
      return gate.then(() => listOf(rows));
    }
    return listOf(rows);
  };
  const { doc, timers, page } = liveView(answers);
  page.state.ui.batch = BATCH_ID;  // the batch this page uploaded: its rows move, so the view reads them every 5 s
  await page.renderView(doc.slot);
  assert.ok(box(doc, W) && !box(doc, X), 'control: W is listed, X still reads');
  timers[timers.length - 1]();  // the 5 s read, whose list answer comes back late
  await settle();
  await page.confirm();  // the person confirms W with one click
  assert.deepEqual(server.sent[0], [{ id: W, service_date: '2026-09-10' }]);
  assert.ok(box(doc, X), 'the list is drawn again with X in it');
  act(doc, page, X);
  const shownBefore = [box(doc, X).value, leaveBox(doc, X).checked];
  open();  // the late answer lands
  await settle();
  await settle();
  const shownAtConfirm = [box(doc, X).value, leaveBox(doc, X).checked];
  const notice = doc.slot.innerHTML.includes(bulk.CHANGED_TEXT);
  await page.confirm();
  return { sent: server.sent[1], shownBefore, shownAtConfirm, notice, X };
}

test('PAGE-1: a late answer never replaces what the person typed - Confirm sends the date the box shows at the click', async () => {
  const typed = await lateAnswer((doc, page, X) => {
    const input = box(doc, X);
    input.value = '2026-10-14';  // the person types the visit's date
    page.onChange({ target: input });
  });
  assert.deepEqual(typed.shownAtConfirm, ['2026-10-14', false], 'the box still shows the date typed');
  assert.deepEqual(typed.sent, [{ id: typed.X, service_date: '2026-10-14' }],
    `Confirm sent ${JSON.stringify(typed.sent)}: not what the person sees and chose`);
  assert.equal(typed.notice, false, 'a late answer says nothing of a list it did not change');
});

test('PAGE-1: a late answer never undoes a Leave out the person ticked - Confirm leaves the file out', async () => {
  const left = await lateAnswer((doc, page, X) => {
    const tick = leaveBox(doc, X);
    tick.checked = true;  // the person leaves the file out
    page.onChange({ target: tick });
  });
  assert.deepEqual(left.sent, [{ id: left.X, leave_out: true }],
    `Confirm sent ${JSON.stringify(left.sent)}: a file the person left out on the screen would be coded and charged`);
  assert.equal(left.shownAtConfirm[1], true, 'Leave out still ticked');
});

test('PAGE-1: Confirm sends what the rows on the page show, read from the page itself at the click', async () => {
  // the page's memory and the page disagree (a value the memory never heard of): the page wins, as the person sees it
  const { doc, page, reg } = liveView((path, init) => (path === bulk.DATES_URL
    ? { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'started' })) } }
    : listOf([suggesting(1, '2026-09-15', 'Seen 09/15/2026'), suggesting(2, '2026-09-16', 'Seen 09/16/2026'), row(3)])));
  await page.renderView(doc.slot);
  box(doc, ID(1)).value = '';  // emptied on the screen, no event heard: nothing is sent for it
  box(doc, ID(3)).value = '2026-09-20';  // typed, no event heard
  page.state.ui.typed.set(ID(2), { date: '2026-01-01', leave: false });  // a value only the memory holds
  await page.confirm();
  const sent = reg.calls.find(call => call.path === bulk.DATES_URL).json.items;
  assert.deepEqual(sent, [{ id: ID(2), service_date: '2026-09-16' }, { id: ID(3), service_date: '2026-09-20' }]);
});

const change = (target, value) => Object.assign(target, value === undefined ? {} : { value });
const onSelect = (page, doc, selector, value) => {
  const el = doc.slot.querySelector(selector);
  el.value = value;
  page.onChange({ target: el });
};
const insuranceSent = reg => reg.calls.filter(call => call.path === bulk.UPLOAD_URL).map(call => call.form.get('insurance'));
const rowInsurance = doc => doc.slot.querySelectorAll('tr[data-entry]').map(tr => {
  const select = tr.querySelector('select');
  return select ? select.querySelectorAll('option').find(option => option.hasAttribute('selected'))?.attrs.value : tr.querySelectorAll('td')[1].text;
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

test('PAGE-3: a list that cannot be read keeps the rows drawn, says so above them, and is read again', async () => {
  let offline = false;
  const { doc, timers, page } = liveView((path, init) => {
    if (offline) return { status: 0, body: null };
    return listOf([suggesting(1, '2026-09-15', 'Seen 09/15/2026'), suggesting(2, '2026-09-16', 'Seen 09/16/2026')]);
  });
  await page.renderView(doc.slot);
  const typed = box(doc, ID(2));
  typed.value = '2026-10-14';
  page.onChange({ target: typed });
  offline = true;  // the connection drops; the person presses Confirm
  await page.confirm();
  assert.equal(doc.slot.querySelectorAll('li[data-pending]').length, 2, 'the rows stay drawn');
  assert.equal(box(doc, ID(2)).value, '2026-10-14', 'with what the person typed');
  assert.ok(doc.slot.innerHTML.includes(bulk.CONFIRM_OFFLINE), 'the person is told nothing was confirmed');
  assert.ok(doc.slot.innerHTML.includes(bulk.LIST_OFFLINE));
  assert.ok(!doc.slot.innerHTML.includes(bulk.OFFLINE_TEXT), 'nothing said of files not uploaded');
  assert.ok(timers.length, 'read again though nothing moves');
  offline = false;
  timers[timers.length - 1]();
  await settle();
  assert.ok(!doc.slot.innerHTML.includes(bulk.LIST_OFFLINE), 'a good read clears it');
  assert.equal(box(doc, ID(2)).value, '2026-10-14');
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

test('PAGE-5 (page): a list that shows fewer documents than wait says so, and reaches the others by their batch', async () => {
  const other = '7b000000-0000-4000-8000-0000000000b2';
  const { doc, page, reg } = liveView(path => {
    if (path === `${bulk.LIST_URL}?batch=${other}`) return listOf([row(4), row(5)]);
    return { status: 200, body: { documents: [row(1), row(2), row(3)], needs_date: 5, limit: 3, workspace: WORKSPACE, batch: null,
      batches: [{ batch: BATCH_ID, waiting: 3, mine: false, since: '2026-12-01T10:00:00Z' }, { batch: other, waiting: 2, mine: true, since: '2026-12-02T10:00:00Z' }] } };
  });
  await page.renderView(doc.slot);
  assert.ok(doc.slot.innerHTML.includes('5 documents wait for their date; the list shows 3.'), doc.slot.innerHTML);
  assert.equal(doc.slot.querySelector('.bulk-pending .small-badge').text, '5');
  onSelect(page, doc, 'select[name="bulkListBatch"]', other);
  await settle();
  assert.ok(reg.calls.some(call => call.path === `${bulk.LIST_URL}?batch=${other}`));
  assert.deepEqual(doc.slot.querySelectorAll('li[data-pending]').map(el => el.attr('data-pending')), [ID(4), ID(5)]);
});

test('PAGE-6 (page): a date offered beside the box carries what the pages said of its event', () => {
  const offered = bulk.readRow(row(7, { date: { reason: 'unsure', suggested: null, found: [{ date: '2026-09-16',
    quote: 'Date of surgery: 09/16/2026', read: 'ab', event: 'the right total knee arthroplasty', this_encounter: false }] } }));
  const html = bulk.pendingMarkup({ ...bulk.freshUi(), listed: [offered], pendingLoaded: true, canReview: true });
  assert.equal(dom(html).one('button[data-bulk="pick"]').text,
    'Both readings: Sep 16, 2026, “Date of surgery: 09/16/2026” (the pages say: the right total knee arthroplasty, not the visit of this note)');
  assert.equal(dom(html).one(`input[data-bulk-date="${ID(7)}"]`).attr('value'), '', 'nothing prefilled');
});

test('PAGE-7, restated by D626 (A): the list keeps its place - a read draws nothing above it, and the page never scrolls', async () => {
  let words = '';
  let n = 100;
  const { doc, timers, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID((n += 1)) } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) {
      return listOf([row(101, { state: 'processing', state_label: 'Processing', service_date: '2026-09-14',
        date: { source: 'agreed', quote: `Date of Service: 09/14/2026${words}`, reads: ['a', 'b'] } }), reading(102)]);
    }
    return listOf([suggesting(1, '2026-09-15', 'Seen 09/15/2026')]);
  }, { height: 100000 });
  await page.renderView(doc.slot);
  page.chooseFiles([file('101.pdf'), file('102.pdf')]);
  page.state.ui.attested = true;
  await page.upload();
  // repair 7 (D626 (A)): a read writes the row's words in its place of one line - nothing above the list is drawn, so
  // nothing grows there, and nothing scrolls the page (steady() is gone; the real-Chromium sweep measures the boxes)
  const [writes, scrolled] = [doc.writes.length, doc.scrolls.length];
  words = ' - the long words a reading gave beside the date, which take more room in the row'.repeat(4);
  timers[timers.length - 1]();  // a 5 s read: a row settles with long words
  await settle();
  assert.deepEqual(doc.writes.slice(writes), [], 'a read drew a part of the page');
  assert.equal(doc.scrolls.length, scrolled, 'the page was scrolled');
  assert.ok(doc.slot.querySelector('[data-words="0"]').text.includes('Date of Service: 09/14/2026'), 'the row\'s words were not written in place');
});

test('PAGE-8: each row\'s date box and Leave out are named by their document, and the person\'s acts keep the focus', async () => {
  const { doc, page } = liveView(() => listOf([suggesting(1, '2026-09-15', 'Seen 09/15/2026'),
    row(2, { title: 'Synthetic <note> 2', date: { reason: 'unsure', found: [{ date: '2026-09-20', quote: 'Seen 09/20/2026', read: 'a' }], suggested: null } })]));
  await page.renderView(doc.slot);
  assert.equal(box(doc, ID(1)).attr('aria-label'), 'Date of service of Synthetic note 1');
  assert.equal(leaveBox(doc, ID(2)).attr('aria-label'), 'Leave out Synthetic <note> 2');
  const tick = leaveBox(doc, ID(1));
  tick.focus();
  tick.checked = true;
  page.onChange({ target: tick });
  assert.equal(doc.active, tick, 'the focus stays on Leave out');
  assert.ok(tick.isConnected && box(doc, ID(1)).disabled, 'the row changed in place');
  const chip = doc.slot.querySelector('[data-bulk="pick"]');
  chip.focus();
  page.onClick({ target: chip });
  assert.ok(doc.active === chip && chip.isConnected, 'the focus stays on the reading\'s date picked');
  assert.equal(box(doc, ID(2)).value, '2026-09-20');
});

test('PAGE-9: another practice mid-batch leaves the batch on the screen, sending; a batch of another practice is kept', async () => {
  let practice = WORKSPACE;
  let n = 0;
  const store = tabStore();
  const reg = registry(path => {
    if (path === bulk.UPLOAD_URL) { n += 1; if (n === 2) practice = 'fa000000-0000-4000-8000-0000000000bb'; return { status: 201, body: { id: ID(n) } }; }
    return { status: 200, body: { documents: [], needs_date: 0, batches: [], workspace: practice } };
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
  assert.ok(doc.slot.querySelector('#bulkBatch tr[data-entry]') && doc.slot.innerHTML.includes(bulk.OTHER_PRACTICE_BUSY));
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

test('PAGE-12: a full batch\'s first rows keep their state after the rest goes as another batch, and the reads end once nothing moves', async () => {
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
  await page.retry();  // the rest as another batch
  const first = doc.slot.querySelector('tr[data-entry="0"]');
  assert.ok(first.text.includes('Ready to review'), `the first batch's row shows its state: ${first.text}`);
  const before = timers.length;
  await page.refresh(true);
  assert.equal(timers.length, before, 'nothing moves any more: no read is scheduled');
  assert.ok(doc.slot.querySelector('tr[data-entry="1"]').text.includes('No longer among the practice'));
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

test('PAGE-14: a box the person emptied stays empty through Leave out ticked and unticked', async () => {
  const { reg, place, page } = view((path, init) => (path === bulk.DATES_URL
    ? { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'started' })) } }
    : listOf([suggesting(1, '2026-09-14', 'Date of surgery: 09/14/2026')])));
  await page.renderView(place);
  const target = (attr, extra) => ({ target: { id: '', name: '', ...extra, hasAttribute: name => name === attr, getAttribute: () => ID(1) } });
  page.onChange(target('data-bulk-date', { value: '' }));  // the person empties the box
  page.onChange(target('data-bulk-leave', { checked: true }));
  page.onChange(target('data-bulk-leave', { checked: false }));
  assert.equal(dom(place.innerHTML).one(`input[data-bulk-date="${ID(1)}"]`).attr('value'), '');
  await page.confirm();
  assert.equal(reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0, 'nothing sent for a row left empty');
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

test('R3-DATE-2 and Q3-T1 (page): the dates not read are read again in one act, never a row the person answered', async () => {
  const notRead = n => row(n, { date: { reason: 'busy', found: [], suggested: null, again: true } });
  const { doc, page, reg } = liveView((path, init) => (path === bulk.DATES_URL
    ? { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'reading' })) } }
    : listOf([notRead(1), notRead(2), suggesting(3, '2026-09-15', 'Seen 09/15/2026')])));
  await page.renderView(doc.slot);
  assert.ok(doc.slot.innerHTML.includes(bulk.AGAIN_NOTE));
  const typed = box(doc, ID(2));
  typed.value = '2026-09-20';  // the person answered this one
  page.onChange({ target: typed });
  const button = doc.slot.querySelector('[data-bulk="readagain"]');
  assert.equal(button.text, 'Read those 2 dates again');
  page.onClick({ target: button });
  await settle();
  assert.deepEqual(reg.calls.find(call => call.path === bulk.DATES_URL).json.items, [{ id: ID(1), read_again: true }]);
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

test('A1: a box that shows no whole date stops the Confirm - nothing is sent as if it were empty', async () => {
  const { doc, page, reg } = liveView((path, init) => (path === bulk.DATES_URL
    ? { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'started' })) } }
    : listOf([suggesting(1, '2026-09-15', 'Seen 09/15/2026'), suggesting(2, '2026-09-16', 'Seen 09/16/2026')])));
  await page.renderView(doc.slot);
  const half = box(doc, ID(2));
  half.value = '';  // the person typed 10/1 of 10/14/2026: the browser shows it, its value is empty, its input bad
  half.validity = { badInput: true };
  page.onChange({ target: half });
  await page.confirm();
  assert.equal(reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0, 'nothing sent while a box shows half a date');
  assert.ok(doc.slot.innerHTML.includes(bulk.BAD_DATE_TEXT));
  assert.equal(doc.active, half, 'the box to finish is focused');
  half.validity = { badInput: false };
  half.value = '2026-10-14';
  page.onChange({ target: half });
  await page.confirm();
  assert.deepEqual(reg.calls.find(call => call.path === bulk.DATES_URL).json.items,
    [{ id: ID(1), service_date: '2026-09-15' }, { id: ID(2), service_date: '2026-10-14' }]);
});

test('A2: Leave out ticked and unticked on a row the person never changed keeps no date of theirs - a new suggestion shows', async () => {
  let suggestion = '2026-09-14';
  const { doc, page } = liveView(() => listOf([suggesting(1, suggestion, `Seen ${suggestion}`)]));
  await page.renderView(doc.slot);
  const tick = leaveBox(doc, ID(1));
  tick.checked = true;
  page.onChange({ target: tick });
  tick.checked = false;
  page.onChange({ target: tick });
  assert.equal(page.state.ui.typed.has(ID(1)), false, 'a reading\'s date is never kept as the person\'s choice');
  suggestion = '2026-09-20';  // the row read again meanwhile: another suggestion
  await page.refresh(false, 'list');
  assert.equal(box(doc, ID(1)).value, '2026-09-20');
});

test('A4: a box that shows a whole date the page cannot send stops the Confirm - never a row skipped unsaid', async () => {
  const { doc, page, reg } = liveView((path, init) => (path === bulk.DATES_URL
    ? { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'started' })) } }
    : listOf([suggesting(1, '2026-09-15', 'Seen 09/15/2026'), suggesting(2, '2026-09-16', 'Seen 09/16/2026')])));
  await page.renderView(doc.slot);
  const odd = box(doc, ID(2));
  // what Chromium makes of a year typed short (10/14/26: 10/14/0026) or typed on past four digits (142026): a whole
  // date to the browser, its input not bad, and no date to this page
  for (const shown of ['0026-10-14', '142026-09-10']) {
    odd.value = shown;
    odd.validity = { badInput: false };
    page.onChange({ target: odd });
    await page.confirm();
    assert.equal(reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0, `nothing sent while a box shows ${shown}`);
    assert.ok(doc.slot.innerHTML.includes(bulk.BAD_DATE_TEXT), shown);
    assert.equal(doc.active, odd, 'the box to finish is focused');
  }
  odd.value = '2026-10-14';
  page.onChange({ target: odd });
  await page.confirm();
  assert.deepEqual(reg.calls.find(call => call.path === bulk.DATES_URL).json.items,
    [{ id: ID(1), service_date: '2026-09-15' }, { id: ID(2), service_date: '2026-10-14' }]);
});

// --- refutation 4 (wf on 56b3c1a36): the page's findings ---------------------------------------------------------
const pause = () => new Promise(resolve => setTimeout(resolve, 10));
const lastSent = reg => reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => call.json.items).at(-1);
const processing = n => row(n, { state: 'processing', state_label: 'Processing', service_date: '2026-09-14',
  date: { source: 'agreed', quote: 'DOS 09/14/2026', reads: ['a', 'b'] } });
const held = n => row(n, { date: { source: null, reason: 'hold', found: [], suggested: null } });

test('R4-PAGE-1: a relist whose read failed is never carried out by a later poll - the row being typed in stays, and the page says the list changed', async () => {
  const net = { down: false };
  let rows = [suggesting(1, '2026-09-14', 'Seen 09/14/2026'), suggesting(2, '2026-09-15', 'Seen 09/15/2026'),
    suggesting(3, '2026-09-16', 'Seen 09/16/2026')];
  const { doc, timers, reg, page } = liveView((path, init) => {
    if (net.down) return { status: 0, body: { error: 'The server could not be reached. Check the connection and try again.' } };
    if (path === bulk.DATES_URL) return { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'started' })) } };
    return listOf(rows);
  });
  await page.renderView(doc.slot);
  net.down = true;
  await page.confirm();  // nothing confirmed: the POST and its relist's read fail
  assert.ok(timers.length > 0, 'the list is read again (PAGE-3)');
  const li = doc.slot.querySelector(`li[data-pending="${ID(2)}"]`);
  const input = box(doc, ID(2));
  input.focus();
  input.value = '2026-10-01';  // the person part-way through retyping row 2 (10/01: the month and one digit of the day)
  page.onChange({ target: input });
  rows = [suggesting(4, '2026-09-13', 'Seen 09/13/2026'), ...rows];  // meanwhile a document joins the list at its top
  net.down = false;
  const poll = timers.pop();
  timers.length = 0;
  poll();
  await pause();
  // (elements compared by identity, as booleans: an element's diff is no message, and takes minutes to build)
  assert.ok(doc.slot.querySelector(`li[data-pending="${ID(2)}"]`) === li, 'a poll drew the row being typed in again');
  assert.ok(doc.active === input, 'the focus stays in the box being typed in');
  assert.ok(doc.slot.querySelector(`li[data-pending="${ID(4)}"]`) === null, 'a row that arrived since is drawn above the rows checked');
  assert.ok(doc.slot.innerHTML.includes(bulk.CHANGED_TEXT), 'the page says the list has changed');
  assert.ok(doc.slot.innerHTML.includes(bulk.CONFIRM_OFFLINE), 'the page said nothing was confirmed, in its own words');
  input.value = '2026-10-14';
  page.onChange({ target: input });
  await page.confirm();
  assert.deepEqual(lastSent(reg), [{ id: ID(1), service_date: '2026-09-14' }, { id: ID(2), service_date: '2026-10-14' },
    { id: ID(3), service_date: '2026-09-16' }]);
});

test('R4-PAGE-1: "Show the new list" whose read failed leaves the rows as they are until the person asks again', async () => {
  let fail = false;
  let rows = [suggesting(1, '2026-09-14', 'Seen 09/14/2026'), suggesting(2, '2026-09-15', 'Seen 09/15/2026')];
  const { doc, timers, page } = liveView(() => (fail ? { status: 503, body: { error: 'Service unavailable.' } } : listOf(rows)));
  await page.renderView(doc.slot);
  rows = [...rows, suggesting(3, '2026-09-16', 'Seen 09/16/2026')];
  await page.refresh(true);
  fail = true;
  page.onClick({ target: doc.slot.querySelector('[data-bulk="show"]') });
  await pause();
  fail = false;
  const li = doc.slot.querySelector(`li[data-pending="${ID(2)}"]`);
  const poll = timers.pop();
  timers.length = 0;
  poll();
  await pause();
  assert.ok(doc.slot.querySelector(`li[data-pending="${ID(2)}"]`) === li, 'the poll carried out the person\'s relist');
  assert.ok(page.state.ui.news.includes(bulk.CHANGED_TEXT), 'the page still offers the new list');  // repair 7: said (D626 (A))
  page.onClick({ target: doc.slot.querySelector('[data-bulk="show"]') });  // the person asks again
  await pause();
  assert.ok(doc.slot.querySelector(`li[data-pending="${ID(3)}"]`), 'their own act draws it');
});

test('R4-PAGE-2: Leave out ticked, the list drawn again, Leave out unticked - the box shows the new suggestion, and Confirm sends it', async () => {
  let suggestion = '2026-09-15';
  const { doc, reg, page } = liveView((path, init) => (path === bulk.DATES_URL
    ? { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'started' })) } }
    : listOf([suggesting(1, suggestion, `Seen ${suggestion}`)])));
  await page.renderView(doc.slot);
  const tick = leaveBox(doc, ID(1));
  tick.checked = true;
  page.onChange({ target: tick });
  suggestion = '2026-10-20';  // read again elsewhere (a colleague's Read again, a hold's re-read): another suggestion
  await page.refresh(false, 'list');  // drawn again (the person's own act elsewhere)
  assert.deepEqual([box(doc, ID(1)).value, box(doc, ID(1)).disabled, leaveBox(doc, ID(1)).checked], ['2026-10-20', true, true],
    'the box under the new suggestion holds the superseded one');
  const again = leaveBox(doc, ID(1));
  again.checked = false;
  page.onChange({ target: again });
  assert.equal(box(doc, ID(1)).value, '2026-10-20');
  await page.confirm();
  assert.deepEqual(lastSent(reg), [{ id: ID(1), service_date: '2026-10-20' }]);
  assert.equal(page.state.ui.typed.has(ID(1)), false, 'the page\'s memory keeps no reading\'s date as the person\'s');
});

test('R4-PAGE-3, restated by D626 (A): a drawn row read again with another date keeps the list said changed - the row never drawn again nor marked', async () => {
  let phase = 1;
  const w = suggesting(50, '2026-09-10', 'Seen 09/10/2026');
  const { doc, page } = liveView(() => listOf(phase === 1 ? [w, suggesting(1, '2026-09-15', 'Seen 09/15/2026')]
    : phase === 2 ? [w] : phase === 3 ? [w, suggesting(1, '2026-10-20', 'Procedure date: 10/20/2026')]
      : [w, suggesting(1, '2026-09-15', 'Seen 09/15/2026')]));
  await page.renderView(doc.slot);
  const li = doc.slot.querySelector(`li[data-pending="${ID(1)}"]`);
  const shown = li.innerHTML;
  phase = 2;  // X read again elsewhere: not waiting while it is read
  await page.refresh(true);
  assert.ok(said(doc).includes(bulk.CHANGED_TEXT));
  phase = 3;  // X back, another date suggested
  await page.refresh(true);
  assert.ok(said(doc).includes(bulk.CHANGED_TEXT), 'the list is no longer said changed while X shows a superseded date');
  assert.ok(doc.slot.querySelector(`li[data-pending="${ID(1)}"]`) === li && li.innerHTML === shown, 'the row was drawn again or marked');
  assert.equal(box(doc, ID(1)).value, '2026-09-15', 'what the person sees stays as drawn until they ask');
  phase = 4;  // X as it was drawn: nothing changed after all
  await page.refresh(true);
  assert.ok(!said(doc).includes(bulk.CHANGED_TEXT));
});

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

test('R4-PAGE-6: a 5 s read that draws the batch\'s table again keeps the focus on the link that had it', async () => {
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
  settled = true;  // another row moves: its words are written in place - repair 6: the table is never drawn again by a read
  await page.refresh(true);
  assert.ok(doc.slot.querySelector(`#bulkBatch a[href="#doc/${ID(101)}"]`) === link, 'a read drew the table again');
  assert.ok(doc.slot.querySelector('tr[data-entry="1"]').text.includes('Processing'), 'the moved row\'s words were not written');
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
  assert.deepEqual({ reads: timers.length, gone: doc.slot.querySelector('tr[data-entry="0"]').text.includes('No longer among'),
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

test('R4-PAGE-7: a year typed short as three digits (10/14/202) stops the Confirm as any year not typed whole does', async () => {
  assert.deepEqual(['0202-10-14', '0999-01-01', '0100-01-01'].map(bulk.dayText), ['', '', '']);
  assert.equal(bulk.dayText('1999-01-01'), 'Jan 1, 1999', 'a whole year is read (the server judges its window)');
  const { doc, reg, page } = liveView((path, init) => (path === bulk.DATES_URL
    ? { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'started' })) } }
    : listOf([suggesting(1, '2026-09-15', 'Seen 09/15/2026'), suggesting(2, '2026-09-16', 'Seen 09/16/2026')])));
  await page.renderView(doc.slot);
  const odd = box(doc, ID(2));
  odd.value = '0202-10-14';
  odd.validity = { badInput: false };
  page.onChange({ target: odd });
  await page.confirm();
  assert.equal(reg.calls.filter(call => call.path === bulk.DATES_URL).length, 0);
  assert.ok(doc.slot.innerHTML.includes(bulk.BAD_DATE_TEXT));
  assert.ok(doc.active === odd, 'the box to finish is focused');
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

test('DATE4-2 (page): a reading whose outcome is unknown says so, and that it is not sent again before an operator\'s check', () => {
  const checking = bulk.readRow(row(1, { date: { reason: 'unknown', again: true, checking: true, found: [], suggested: null } }));
  const checked = bulk.readRow(row(2, { date: { reason: 'unknown', again: true, checking: false, found: [], suggested: null } }));
  const ui = Object.assign(bulk.freshUi(), { canReview: true, pendingLoaded: true, pending: [checking, checked], listed: [checking, checked] });
  const tree = dom(bulk.pendingMarkup(ui));
  const said = id => tree.one(`li[data-pending="${id}"]`).text;
  assert.ok(said(ID(1)).includes(bulk.REASONS.unknown) && said(ID(1)).includes(bulk.CHECK_NOTE), said(ID(1)));
  assert.ok(said(ID(2)).includes(bulk.AGAIN_NOTE) && !said(ID(2)).includes(bulk.CHECK_NOTE), said(ID(2)));
  assert.equal(tree.one('button[data-bulk="readagain"]').text, 'Read those 2 dates again', 'the others are read around it');
});

// --- my own attack on repair 4 --------------------------------------------------------------------------------------

test('R4A-2: a confirm answered whose list could not be read after it says each row\'s outcome in place - a refusal is never unsaid', async () => {
  let failList = false;
  const { doc, page } = liveView((path, init) => {
    if (path === bulk.DATES_URL) {
      failList = true;  // the list's read after the confirm fails (a restart, a dropped connection)
      return { status: 200, body: { results: [{ id: ID(1), outcome: 'started' },
        { id: ID(2), outcome: 'refused', error: 'A date of service before 2000 is not one this service codes. Check the date.' }] } };
    }
    return failList ? { status: 503, body: { error: 'Service unavailable.' } }
      : listOf([suggesting(1, '2026-09-14', 'Seen 09/14/2026'), suggesting(2, '2026-09-15', 'Seen 09/15/2026')]);
  });
  await page.renderView(doc.slot);
  const li = doc.slot.querySelector(`li[data-pending="${ID(2)}"]`);
  await page.confirm();
  const said = id => doc.slot.querySelector(`[data-result="${id}"]`);
  assert.ok(said(ID(2)) && said(ID(2)).hidden === false && said(ID(2)).text.includes('before 2000'),
    'the refusal of row 2 is said nowhere');
  assert.ok(said(ID(1)).text.includes('coding has started'));
  assert.ok(doc.slot.querySelector(`li[data-pending="${ID(2)}"]`) === li, 'the rows stay as the person left them');
});

test('R4A-3: a 5 s read due when the person acts is never asked meanwhile - their own act\'s read alone draws the list', async () => {
  const pending = [];
  let rows = [suggesting(1, '2026-09-14', 'Seen 09/14/2026')];
  let fail = true;  // the first poll fails, so the next one is due
  const doc = live.page({ height: 720 });
  const timers = [];
  const reg = registry((path, init) => {
    if (init.poll) return fail ? { status: 503, body: { error: 'Service unavailable.' } } : listOf(rows);
    if (pending.length === 0 && !init.first) return new Promise(resolve => pending.push(() => resolve(listOf(rows))));
    return listOf(rows);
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
  rows = [...rows, suggesting(2, '2026-09-15', 'Seen 09/15/2026')];
  const li = doc.slot.querySelector(`li[data-pending="${ID(1)}"]`);
  const show = page.refresh(false, 'list');  // the person's own act ("Show the new list"): its read is slow
  if (!due.cancelled) due.fn();  // the 5 s read due meanwhile
  await pause();
  assert.ok(doc.slot.querySelector(`li[data-pending="${ID(1)}"]`) === li, 'a poll asked during the act drew the list');
  pending.shift()();  // the act's own read answers
  await show;
  await pause();
  assert.ok(doc.slot.querySelector(`li[data-pending="${ID(2)}"]`), 'the person\'s act draws the new list');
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
const choosing = (n, date) => row(n, { date: { source: null, quote: null, page: null, reads: [], reason: 'unsure', found: [
  { date, quote: `Seen ${date}`, read: 'a' }, { date: '2026-08-01', quote: 'Seen 08/01/2026', read: 'b' }], suggested: null } });
const busyRow = n => row(n, { date: { source: null, quote: null, page: null, reads: [], reason: 'busy', again: true, found: [],
  suggested: null } });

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

test('R5-PAGE-2: the batch\'s Stop keeps what the person typed and ticked in the held rows that stay waiting', async () => {
  let n = 0;
  const stopped = new Set();
  const { doc, reg, page } = liveView((path, init) => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path === bulk.DATES_URL) {
      return { status: 200, body: { results: init.json.items.flatMap(item => (item.stop
        ? [1, 2].map(i => { stopped.add(ID(i)); return { id: ID(i), outcome: 'stopped' }; })
        : [{ id: item.id, outcome: item.leave_out ? 'left_out' : 'started' }])) } };
    }
    return listOf([1, 2].slice(0, n).map(i => heldWith(i, stopped.has(ID(i)) ? 'stopped' : 'hold')));
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 2);
  await page.show();  // repair 7: the rows that wait are drawn by the person's own act - a read draws no row (D626 (A))
  const one = doc.slot.querySelector(`li[data-pending="${ID(1)}"]`);
  const two = doc.slot.querySelector(`li[data-pending="${ID(2)}"]`);
  box(doc, ID(1)).value = '2026-10-14';  // the person corrects the readings' date
  page.onChange({ target: box(doc, ID(1)) });
  leaveBox(doc, ID(2)).checked = true;  // and leaves file 2 out
  page.onChange({ target: leaveBox(doc, ID(2)) });
  page.onClick({ target: doc.slot.querySelector('[data-bulk="stopreads"]') });
  await pause();
  assert.ok(doc.slot.querySelector(`li[data-pending="${ID(1)}"]`) === one && doc.slot.querySelector(`li[data-pending="${ID(2)}"]`) === two,
    'the Stop drew the rows the person had changed again');
  assert.deepEqual([box(doc, ID(1)).value, leaveBox(doc, ID(2)).checked, box(doc, ID(2)).disabled], ['2026-10-14', true, true]);
  await page.confirm();
  assert.deepEqual(lastSent(reg), [{ id: ID(1), service_date: '2026-10-14' }, { id: ID(2), leave_out: true }]);
});

test('R5-PAGE-3: while a read the person asked for goes, no row is in use - its read draws the list, nothing typed meanwhile can be lost - Show the new list and Confirm', async () => {
  // repair 6 (D621's fifth principle): one act at a time, every row out of use from the press until the act's own read
  // has drawn the list - so a slow read never lands on a row being typed in (in repair 5: the rows the person touched
  // meanwhile were left undrawn)
  let rows = [suggesting(1, '2026-09-14', 'Seen 09/14/2026'), suggesting(2, '2026-09-15', 'Seen 09/15/2026')];
  let gate = null;
  const { doc, reg, page } = liveView(async (path, init) => {
    if (gate && !init.poll) await gate.promise;
    if (path === bulk.DATES_URL) return { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'started' })) } };
    return listOf(rows);
  });
  await page.renderView(doc.slot);
  rows = [...rows, suggesting(3, '2026-09-16', 'Seen 09/16/2026')];
  await page.refresh(true);
  gate = later();
  page.onClick({ target: doc.slot.querySelector('[data-bulk="show"]') });
  assert.deepEqual([1, 2].map(i => box(doc, ID(i)).disabled), [true, true], 'a row is in use while Show\'s read goes');
  assert.equal(page.state.ui.status, 'Reading the list again…');
  gate.resolve();
  gate = null;
  await pause();
  assert.deepEqual([1, 2, 3].map(i => box(doc, ID(i))?.disabled), [false, false, false], 'the new list drawn, its rows in use');
  // Confirm, its answer slow: no row in use meanwhile; its read draws the list, the row not sent in use again
  const second = liveView(async (path, init) => {
    if (gate && path === bulk.DATES_URL) await gate.promise;
    if (path === bulk.DATES_URL) return { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'started' })) } };
    return listOf([1, 2, 3].map(i => suggesting(i, `2026-09-1${i}`, `Seen 09/1${i}/2026`)).concat([row(4)])
      .filter(item => !second.reg.calls.some(call => call.path === bulk.DATES_URL && call.json.items.some(sent => sent.id === item.id))));
  });
  await second.page.renderView(second.doc.slot);
  gate = later();
  const pressed = second.page.confirm();
  assert.deepEqual([1, 2, 3, 4].map(i => box(second.doc, ID(i)).disabled), [true, true, true, true], 'a row is in use while the Confirm goes');
  gate.resolve();
  gate = null;
  await pressed;
  await pause();
  assert.deepEqual([1, 2, 3].map(i => box(second.doc, ID(i))), [null, null, null], 'a row confirmed is still drawn');
  box(second.doc, ID(4)).value = '2026-10-14';
  second.page.onChange({ target: box(second.doc, ID(4)) });
  await second.page.confirm();
  assert.deepEqual(lastSent(second.reg), [{ id: ID(4), service_date: '2026-10-14' }]);
  assert.ok(reg.calls.length > 0);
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

test('R5-PAGE-5 and R5-READS-5: each refusal of the batch\'s Stop is said in its own words, in its file\'s row and in the notice', async () => {
  let n = 0;
  const { doc, reg, page } = liveView(path => {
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
  const told = doc.slot.querySelector('#bulkStatus').text;  // repair 6: the status place, not a toast
  assert.ok(told.includes('1 stopped') && told.includes(`1 could not be stopped: ${WAITS}`) && told.includes(`1 could not be stopped: ${NOTHING}`), told);
  const said = i => doc.slot.querySelector(`[data-words="${i - 1}"]`)?.text;  // repair 7: its place of one line (D626 (A))
  assert.deepEqual([said(1), said(2), said(3)], ['Stopped.', WAITS, NOTHING], 'each file\'s row says what became of it');
});

test('R5-READS-1 (page): a coding step already sending is said to be stopping, in the document page\'s own words', async () => {
  let n = 0;
  const { doc, reg, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path === bulk.DATES_URL) return { status: 200, body: { results: [{ id: ID(1), outcome: 'stopping', note: STOPPING_WORDS }] } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([processing(1)]);
    return listOf([]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 1);
  page.onClick({ target: doc.slot.querySelector('[data-bulk="stopreads"]') });
  await pause();
  const said = doc.slot.querySelector('#bulkStatus').text;  // repair 6: the status place, not a toast
  assert.ok(said.startsWith('This batch: 1 stopping') && !said.includes('could not'), said);  // repair 7: the batch named
  assert.equal(doc.slot.querySelector('[data-words="0"]')?.text, STOPPING_WORDS);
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
  const calls = source.match(/\.focus\([^)]*\)/g) || [];
  assert.ok(calls.length >= 3, 'the sweep found no focus() to check');
  assert.deepEqual(calls.filter(call => call !== '.focus({ preventScroll: true })'), [], 'a focus() that scrolls the page');
  // every place the focus can be when a 5 s read draws the view again: it stays on what had it, or nowhere new
  let n = 0;
  let moved = 0;
  let rows = [suggesting(9, '2026-09-15', 'Seen 09/15/2026')];
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([1, 2].map(i => (i <= moved ? processing(i) : reading(i))).concat(moved > 2 ? [] : []));
    return going(rows, [{ batch: BATCH(7), since: '2026-12-02', files: 2, reading: moved > 1 ? 0 : 1, coding: 1, held: 0 }]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 2);
  const places = ['#bulkBatchTitle', '[data-bulk="stopreads"]', `a[href="#doc/${ID(1)}"]`, `input[data-bulk-date="${ID(9)}"]`,
    '[data-bulk="stopbatch"]', '#bulkGoingTitle', '[data-bulk="clear"]'];
  for (const selector of places) {
    for (const step of [1, 2, 3]) {
      const at = doc.slot.querySelector(selector);
      if (!at) continue;
      doc.active = at;  // the person's own focus
      const key = bulk.controlKey(at);
      const before = doc.focuses.length;
      moved = step;
      rows = step === 2 ? [...rows, suggesting(10, '2026-09-16', 'Seen 09/16/2026')] : rows;
      await page.refresh(true);
      const during = doc.focuses.slice(before);
      assert.ok(during.every(call => call.options?.preventScroll === true), `${selector}: a poll's focus scrolls`);
      assert.ok(during.every(call => bulk.controlKey(call.el) === key), `${selector}: a poll moved the focus to ${during.map(call => bulk.controlKey(call.el))}`);
      moved = 0;
    }
  }
});

test('D612 second principle (sweep): no poll, read, Stop or Read again ever draws a touched row again - only the person\'s own Confirm or Show', async () => {
  let n = 0;
  let rows = [suggesting(1, '2026-09-14', 'Seen 09/14/2026'), suggesting(2, '2026-09-15', 'Seen 09/15/2026'), choosing(3, '2026-09-16'), busyRow(4)];
  let gate = null;
  let failing = false;
  const { doc, reg, page } = liveView(async (path, init) => {
    if (gate && !init.poll && path !== bulk.UPLOAD_URL) await gate.promise;
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(100 + (n += 1)) } };
    if (path === bulk.DATES_URL) {
      return { status: 200, body: { results: init.json.items.flatMap(item => (item.batch ? [{ id: ID(101), outcome: 'stopped' }]
        : [{ id: item.id, outcome: item.read_again ? 'reading' : item.leave_out ? 'left_out' : 'started' }])) } };
    }
    if (failing) return { status: 503, body: { error: 'Service unavailable.' } };
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(101)]);
    return going(rows, [{ batch: BATCH(3), since: '2026-12-02', files: 1, reading: 1, coding: 0, held: 0 }]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 1);
  // the person touches three rows three ways: types a date, ticks Leave out, picks a reading's date
  box(doc, ID(1)).value = '2026-10-14';
  page.onChange({ target: box(doc, ID(1)) });
  leaveBox(doc, ID(2)).checked = true;
  page.onChange({ target: leaveBox(doc, ID(2)) });
  page.onClick({ target: doc.slot.querySelector(`[data-bulk="pick"][data-id="${ID(3)}"][data-date="2026-08-01"]`) });
  const touched = [1, 2, 3].map(i => doc.slot.querySelector(`li[data-pending="${ID(i)}"]`));
  const shows = () => [box(doc, ID(1)).value, leaveBox(doc, ID(2)).checked, box(doc, ID(3)).value];
  const kept = (path) => {
    assert.ok([1, 2, 3].every((i, k) => doc.slot.querySelector(`li[data-pending="${ID(i)}"]`) === touched[k] && touched[k].isConnected),
      `${path}: a touched row was drawn again`);
    assert.deepEqual(shows(), ['2026-10-14', true, '2026-08-01'], `${path}: what the person chose changed`);
  };
  const paths = {
    'a 5 s read, the server\'s rows changed': async () => {
      rows = [suggesting(1, '2026-09-20', 'Seen 09/20/2026'), ...rows.slice(1), suggesting(5, '2026-09-21', 'Seen 09/21/2026')];
      await page.refresh(true);
    },
    'a read that failed': async () => { failing = true; await page.refresh(true); failing = false; },
    'Stop this batch': async () => { page.onClick({ target: doc.slot.querySelector('[data-bulk="stopreads"]') }); await pause(); },
    'a batch still going, stopped': async () => { page.onClick({ target: doc.slot.querySelector('[data-bulk="stopbatch"]') }); await pause(); },
    'Read that date again': async () => { page.onClick({ target: doc.slot.querySelector('[data-bulk="readagain"]') }); await pause(); },
  };
  for (const [path, act] of Object.entries(paths)) {
    await act();
    kept(path);
  }
  assert.ok(reg.calls.some(call => call.path === bulk.DATES_URL && call.json.items.some(item => item.read_again)), 'Read again was never pressed');
  // the person's own Show, nothing touched since: the list is drawn again, and still shows what they chose
  page.onClick({ target: doc.slot.querySelector('[data-bulk="show"]') });
  await pause();
  assert.ok(doc.slot.querySelector(`li[data-pending="${ID(1)}"]`) !== touched[0], 'Show the new list drew nothing');
  assert.deepEqual(shows(), ['2026-10-14', true, '2026-08-01']);
});

test('D612 third principle (sweep): every Stop the page sends is the server\'s one Stop of a batch', async () => {
  const source = require('node:fs').readFileSync(require.resolve('../../studio/static/studio/bulk.js'), 'utf8');
  const stops = source.match(/\{[^{}]*\bstop: true[^{}]*\}/g) || [];
  assert.ok(stops.length >= 1, 'the sweep found no Stop to check');
  assert.deepEqual(stops.filter(item => !/^\{ batch, stop: true \}$/.test(item)), [], 'a Stop of the page that is not a batch\'s');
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
  const sent = reg.calls.filter(call => call.path === bulk.DATES_URL).flatMap(call => call.json.items);
  assert.deepEqual(sent, [{ batch: page.state.ui.batch, stop: true }, { batch: BATCH(5), stop: true }]);
});

test('D612 fourth principle (sweep): a page that holds no batch rebuilds every going batch\'s Stop from the server, whatever its files do', async () => {
  const mixes = [{ reading: 2, coding: 0, held: 0 }, { reading: 0, coding: 3, held: 0 }, { reading: 0, coding: 0, held: 4 },
    { reading: 1, coding: 1, held: 1 }];
  for (const [k, mix] of mixes.entries()) {
    const items = [{ batch: BATCH(10 + k), since: '2026-12-01', files: 9, ...mix }, { batch: BATCH(20 + k), since: '2026-12-02', files: 1, reading: 1, coding: 0, held: 0 }];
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

// The page wired as the browser wires it (start(page)): every listener it adds, fired as the browser fires them
function wiredView(answers, { height = 720 } = {}) {
  const doc = live.page({ height });
  const listeners = {};
  const hub = { addEventListener: (type, fn) => { (listeners[type] ||= []).push(fn); } };
  const fire = (type, event) => { for (const fn of listeners[type] || []) fn(event); };
  const timers = [];
  const reg = registry(answers);
  const page = bulk.createBulk({ registry: reg, location: { hash: '#bulk' }, random: RANDOM, Form: FakeForm,
    setTimer: fn => { timers.push(fn); return timers.length; }, clearTimer: () => {}, screen: doc.screen });
  page.start(hub);
  return { doc, reg, page, fire, timers, listeners };
}

test('R5A-1: no date box is in use while a Confirm goes - one typed in part, or holding the focus, is never drawn over; the focus goes to the status place, never the body', async () => {
  // repair 6 (D621's fifth principle) restates repair 5's R5A-1: in repair 5 a key pressed in a box marked its row
  // touched and the relist left it; now no row is in use from the press until the act's own read has drawn the list
  let gate = null;
  const { doc, reg, page, fire } = wiredView(async (path, init) => {
    if (gate && path === bulk.DATES_URL) await gate.promise;
    if (path === bulk.DATES_URL) return { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'started' })) } };
    return listOf([1, 2, 3].map(i => suggesting(i, `2026-09-1${i}`, `Seen 09/1${i}/2026`)).concat([row(4)])
      .filter(item => !reg.calls.some(call => call.path === bulk.DATES_URL && call.json.items.some(sent => sent.id === item.id))));
  });
  await page.renderView(doc.slot);
  const typing = box(doc, ID(4));
  doc.active = typing;  // a browser that leaves the focus where it was when Confirm is clicked (Safari)
  gate = later();
  fire('click', { target: doc.slot.querySelector('[data-bulk="confirm"]') });
  assert.ok(typing.disabled, 'row 4 is in use while the Confirm goes');
  assert.equal(doc.active?.id, 'bulkStatus', 'the focus left on a box put out of use (the body would take it)');
  assert.ok(doc.focuses.at(-1)?.options?.preventScroll === true);
  gate.resolve();
  gate = null;
  await pause();
  await pause();
  const fresh = box(doc, ID(4));
  assert.ok(fresh && !fresh.disabled, 'row 4 is not back in use once the Confirm\'s read drew the list');
  fresh.value = '2026-10-14';
  fire('input', { target: fresh });
  await page.confirm();
  assert.deepEqual(lastSent(reg), [{ id: ID(4), service_date: '2026-10-14' }]);
});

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
    check(way, doc.slot.querySelector('tr[data-entry="0"]').text.includes('No longer among'), 'the gone document is not said gone');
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

// --- refutation 6 (the multi-lens workflow on fdc035415) and the lead's D621: five more page-wide principles -----------
// (5) one act at a time: from the press until its answer (bounded by a timeout that is then said) every control of the
// view is out of use - an upload's own Stop after this file apart - and the status place says which act is sent;
// (6) every act's outcome and failure is said in that act's own words in a status place that is always there; (7) a row's
// controls follow its state alone; (8) no refresh draws again a part that holds a control. The findings first, each
// failing on fdc035415; then a sweep for each principle.
const controlsOf = doc => ['button', 'input', 'select', 'a[href]'].flatMap(selector => doc.slot.querySelectorAll(selector));
const inUseOf = doc => ['button', 'input', 'select'].flatMap(selector => doc.slot.querySelectorAll(selector)).filter(el => !el.disabled);
const said = doc => doc.slot.querySelector('#bulkStatus')?.text ?? null;
const STOP_OFFLINE = 'The server could not be reached, so nothing was stopped. Check the connection, then press Stop again.';
const ROLE_NOW = 'Your role in this workspace cannot change documents or decisions.';
const UNREADABLE = 'The server did not answer in a way this page can read.';
const startedFor = init => ({ status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: item.leave_out ? 'left_out' : 'started' })) } });
const chipOf = (doc, id, date) => doc.slot.querySelector(`[data-bulk="pick"][data-id="${id}"][data-date="${date}"]`);

test('R6-PAGE-1: the rows a Confirm sends are out of use until it is answered - nothing typed or ticked meanwhile is shown as confirmed', async () => {
  const gate = later();
  let sent = [];
  const { doc, page } = liveView(async (path, init) => {
    if (path === bulk.DATES_URL) { sent = init.json.items.map(item => item.id); await gate.promise; return startedFor(init); }
    return listOf([choosing(1, '2026-09-14'), choosing(2, '2026-09-15'), choosing(3, '2026-09-16')]
      .map((item, i) => ({ ...item, date: { ...item.date, suggested: { date: `2026-09-1${4 + i}`, quote: 'Seen', page: 1, read: 'c', why: '' } } }))
      .filter(item => !sent.includes(item.id)));
  });
  await page.renderView(doc.slot);
  page.onClick({ target: doc.slot.querySelector('[data-bulk="confirm"]') });
  // its POST on its way (2.9 s measured for 40 under billing): the rows it carries cannot be changed
  const open = [box(doc, ID(2)), leaveBox(doc, ID(3)), chipOf(doc, ID(1), '2026-08-01')].filter(el => !el?.disabled);
  assert.deepEqual(open.map(el => el?.getAttribute('data-bulk-date') || el?.getAttribute('data-bulk-leave') || el?.getAttribute('data-id')), [],
    'a row the Confirm sent is still in use while it goes');
  assert.ok(said(doc)?.startsWith('Sending your answers for 3 documents'), `the page does not say the Confirm is sent: ${said(doc)}`);
  gate.resolve();
  await pause();
  assert.deepEqual([1, 2, 3].map(i => box(doc, ID(i))), [null, null, null], 'a row confirmed still drawn, showing what was not sent');
  assert.equal(said(doc), '3 confirmed: coding has started.');
});

test('R6-PAGE-2: while one act is sent every act control is out of use - a Stop during a Confirm, a second batch\'s Stop, a Confirm during a Stop: none pressed and dropped unsaid', async () => {
  const items = [{ batch: BATCH(61), since: '2026-12-04', files: 20, reading: 20, coding: 0, held: 0 },
    { batch: BATCH(62), since: '2026-12-04', files: 20, reading: 20, coding: 0, held: 0 }];
  let gate = null;
  const { doc, reg, page } = liveView(async (path, init) => {
    if (path === bulk.DATES_URL) { if (gate) await gate.promise; return init.json.items[0].batch ? { status: 200, body: { results: [{ id: ID(70), outcome: 'stopped' }] } } : startedFor(init); }
    return going([suggesting(1, '2026-09-14', 'Seen 09/14/2026')], items);
  }, { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  const press = sel => page.onClick({ target: doc.slot.querySelector(sel) });
  const stops = () => doc.slot.querySelectorAll('[data-bulk="stopbatch"]');
  // (a) a Stop while a Confirm goes; (c) a Confirm while a Stop goes; (b) a second batch's Stop while the first goes
  for (const [first, then] of [['[data-bulk="confirm"]', `[data-bulk="stopbatch"][data-batch="${BATCH(61)}"]`],
    [`[data-bulk="stopbatch"][data-batch="${BATCH(61)}"]`, '[data-bulk="confirm"]'],
    [`[data-bulk="stopbatch"][data-batch="${BATCH(61)}"]`, `[data-bulk="stopbatch"][data-batch="${BATCH(62)}"]`]]) {
    gate = later();
    const before = reg.calls.length;
    press(first);
    const second = doc.slot.querySelector(then);
    assert.ok(second?.disabled, `${then} is in use while ${first} goes - a press there was dropped unsaid`);
    assert.ok(stops().every(stop => stop.disabled), 'a Stop is in use while an act goes');
    assert.ok(said(doc), 'the page does not say which act is sent');
    page.onClick({ target: second });  // what a browser would not even deliver: nothing happens
    gate.resolve();
    gate = null;
    await pause();
    assert.equal(reg.calls.filter(call => call.path === bulk.DATES_URL).length - reg.calls.slice(0, before).filter(call => call.path === bulk.DATES_URL).length, 1);
    const again = doc.slot.querySelector(then);
    assert.ok(again && !again.disabled, `${then} is not back in use once the act was answered`);
    const sends = reg.calls.filter(call => call.path === bulk.DATES_URL).length;
    page.onClick({ target: again });
    await pause();
    assert.equal(reg.calls.filter(call => call.path === bulk.DATES_URL).length, sends + 1, `${then} pressed after the act sent nothing`);
  }
});

test('R6-PAGE-3: a done row\'s controls are out of use, its readings\' dates included - a date picked there never re-opens its box', async () => {
  let fail = false;
  const { doc, reg, page } = liveView((path, init) => {
    if (path === bulk.DATES_URL) { fail = true; return startedFor(init); }
    if (fail) return { status: 503, body: { error: 'Service unavailable.' } };  // the Confirm's own read fails (R4A-2's case)
    return listOf([1, 2].map(i => ({ ...choosing(i, `2026-09-1${3 + i}`), date: { ...choosing(i, `2026-09-1${3 + i}`).date,
      suggested: { date: `2026-09-1${3 + i}`, quote: 'Seen', page: 1, read: 'c', why: '' } } })).concat([row(3)]));
  });
  await page.renderView(doc.slot);
  await page.confirm();
  const chip = chipOf(doc, ID(1), '2026-08-01');
  assert.ok(chip?.disabled, 'a done row\'s reading\'s date is in use');
  page.onClick({ target: chip });
  assert.deepEqual([box(doc, ID(1)).value, box(doc, ID(1)).disabled], ['2026-09-14', true], 'the done row\'s box took the date and came back in use');
  box(doc, ID(3)).value = '2026-10-15';
  page.onChange({ target: box(doc, ID(3)) });
  fail = false;
  await page.confirm();
  assert.deepEqual(lastSent(reg), [{ id: ID(3), service_date: '2026-10-15' }]);
});

test('R6-PAGE-4: a Stop that fails is said as a Stop, in its own words - with or without a list drawn, from the batch\'s card or the going card', async () => {
  const shapes = { offline: [{ status: 0, body: null }, STOP_OFFLINE], role: [{ status: 403, body: { error: ROLE_NOW } }, `Nothing was stopped: ${ROLE_NOW}`],
    unreadable: [{ status: 502, body: null }, `Nothing was stopped: ${UNREADABLE}`] };
  const wrong = [];
  for (const [shape, [answer, words]] of Object.entries(shapes)) {
    for (const listed of [false, true]) {
      for (const door of ['card', 'going']) {
        let n = 0;
        const { doc, page } = liveView(path => {
          if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
          if (path === bulk.DATES_URL) return answer;
          if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1)]);
          return going(listed ? [suggesting(9, '2026-09-15', 'Seen 09/15/2026')] : [], door === 'going'
            ? [{ batch: BATCH(63), since: '2026-12-04', files: 3, reading: 3, coding: 0, held: 0 }] : []);
        }, { store: { get: () => null, set: () => {}, remove: () => {} } });
        await page.renderView(doc.slot);
        if (door === 'card') await uploaded(doc, page, 1);
        page.onClick({ target: doc.slot.querySelector(door === 'card' ? '[data-bulk="stopreads"]' : '[data-bulk="stopbatch"]') });
        await pause();
        const text = doc.slot.text;  // what the whole view says of the Stop (fdc035415: nothing, or the Confirm's words)
        // repair 7: the batch named before its words (REFUTE-7's R7-PAGE-9, R7-MONEY-2)
        const about = door === 'card' ? 'This batch: ' : `The ${bulk.goingName(goingItem(63, 3), WORKSPACE, true)}: `;
        if (!text.includes(words) || said(doc) !== `${about}${words}` || text.includes(bulk.CONFIRM_OFFLINE)) {
          wrong.push(`${shape}, ${listed ? 'a list drawn' : 'no list'}, ${door}: ${text.includes(bulk.CONFIRM_OFFLINE) ? 'the Confirm\'s words' : JSON.stringify(said(doc))}`);
        }
      }
    }
  }
  assert.deepEqual(wrong, []);
});

test('R6-PAGE-5: a row read again is back in use the moment its read ends - whether or not it comes back as it was drawn', async () => {
  let phase = 'waiting';
  const { doc, reg, page } = liveView((path, init) => {
    if (path === bulk.DATES_URL) { phase = 'reading'; return { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'reading' })) } }; }
    return going(phase === 'reading' ? [suggesting(2, '2026-09-15', 'Seen 09/15/2026')] : [busyRow(1), suggesting(2, '2026-09-15', 'Seen 09/15/2026')],
      phase === 'reading' ? [{ batch: BATCH(64), since: '2026-12-04', files: 1, reading: 1, coding: 0, held: 0 }] : []);
  });
  await page.renderView(doc.slot);
  page.onClick({ target: doc.slot.querySelector('[data-bulk="readagain"]') });
  await pause();
  assert.deepEqual([box(doc, ID(1)).disabled, leaveBox(doc, ID(1)).disabled], [true, true], 'a row being read is in use');
  phase = 'waiting';  // its read refused again (the provider still busy): it waits exactly as drawn
  await page.refresh(true);
  assert.deepEqual([box(doc, ID(1)).disabled, leaveBox(doc, ID(1)).disabled], [false, false], 'its read ended, the row is still out of use');
  // repair 7 (D626 (A)): a read writes no words in a row - the row keeps words true before and after its read
  assert.ok(doc.slot.querySelector(`li[data-pending="${ID(1)}"]`).text.includes(bulk.RESULT_WORDS.reading)
    && bulk.RESULT_WORDS.reading.endsWith('Show the new list once it has been read.'), 'the row says what is no longer true');
  page.onClick({ target: doc.slot.querySelector('[data-bulk="readagain"]') });
  await pause();
  assert.equal(reg.calls.filter(call => call.path === bulk.DATES_URL).length, 2, 'Read again pressed again sent nothing');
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
  const { doc, page } = liveView((path, init) => {
    if (path === bulk.DATES_URL) return { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'reading' })) } };
    return listOf([busyRow(1), suggesting(2, '2026-09-15', 'Seen 09/15/2026')]);
  });
  await page.renderView(doc.slot);
  leaveBox(doc, ID(2)).checked = false;
  box(doc, ID(2)).value = '';
  page.onChange({ target: box(doc, ID(2)) });
  await page.confirm();  // nothing chosen: the Confirm's refusal
  assert.ok(doc.slot.text.includes(bulk.CONFIRM_NONE), 'the Confirm\'s refusal is not said');
  page.onClick({ target: doc.slot.querySelector('[data-bulk="readagain"]') });
  await pause();
  assert.ok(!doc.slot.text.includes(bulk.CONFIRM_NONE), 'the Confirm\'s refusal is still shown after Read again was answered');
  assert.equal(doc.slot.querySelector('[data-bulk="confirm"]').getAttribute('aria-busy'), null, 'a busy mark left on Confirm');
  assert.equal(said(doc), '1 being read again.');
});

test('R6-MONEY-1 (page): a file refused because its batch was stopped stops the upload, said in the server\'s words - nothing offered to try again, nothing kept', async () => {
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
  assert.deepEqual(page.state.ui.entries.map(entry => [entry.status, entry.why]), [['uploaded', ''], ['not_uploaded', words], ['not_uploaded', words]]);
  // repair 7: what came of the upload, the files not uploaded by why (D626 (A)); its buttons drawn from the start, this
  // one out of use
  assert.equal(said(doc), `3 files: 1 uploaded, 2 not uploaded. 2.pdf, 3.pdf: ${words}`);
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

test('R6-READS-3 (page): of two batches, the one with nothing to stop is not said beside the files the same Stop stopped - a batch out of reach is', async () => {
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
    page.onClick({ target: doc.slot.querySelector('[data-bulk="retry"]') });  // the rest as another batch
    await pause();
    assert.equal(page.state.ui.batches.length, 2);
    page.onClick({ target: doc.slot.querySelector('[data-bulk="stopreads"]') });
    await pause();
    assert.equal(said(doc) || reg.toasts.at(-1), words, reason);  // what the page told (fdc035415: its toast)
  }
});

// A page holding every act control at once: a batch whose 3rd file was not uploaded and whose 2nd is in the practice
// already, a row waiting with a suggestion, one whose reads were busy, the list changed (Show offered), a batch going in
// the person's other tab; ``gate`` holds the next request of the kind named
async function everyAct({ late = false } = {}) {
  const held = { kind: null, gate: null };
  let n = 0;
  let extra = false;
  const hold = async kind => { if (held.kind === kind) { const gate = held.gate; held.kind = null; if (late) return new Promise(() => {}); await gate.promise; } return null; };
  const made = liveView(async (path, init) => {
    if (path === bulk.UPLOAD_URL) {
      await hold('upload');
      n += 1;
      if (n === 2) return { status: 409, body: { error: 'Already among this practice\'s documents.', details: { bulk: 'uploaded_earlier', document: ID(80) } } };
      return n === 3 ? { status: 503, body: { error: 'This action is not available right now.' } } : { status: 201, body: { id: ID(n) } };
    }
    if (path === bulk.DATES_URL) { await hold('dates'); return startedFor(init); }
    await hold('list');
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1)]);
    return going([suggesting(5, '2026-09-15', 'Seen 09/15/2026'), busyRow(6), ...(extra ? [suggesting(7, '2026-09-16', 'Seen 09/16/2026')] : [])],
      [{ batch: BATCH(67), since: '2026-12-04', files: 2, reading: 2, coding: 0, held: 0 }]);
  }, { store: { get: () => null, set: () => {}, remove: () => {} } });
  await made.page.renderView(made.doc.slot);
  await uploaded(made.doc, made.page, 3);
  extra = true;
  await made.page.refresh(true);  // the list changed: Show the new list offered
  return { ...made, held };
}

test('D621 fifth principle (sweep): from every act\'s press until its answer every control of the view is out of use - an upload\'s own Stop apart - the status place says which act is sent, and an act not answered in time is said', async () => {
  const acts = [['confirm', '[data-bulk="confirm"]', 'dates'], ['Read again', '[data-bulk="readagain"]', 'dates'],
    ['the batch\'s Stop', '[data-bulk="stopreads"]', 'dates'], ['a batch going\'s Stop', '[data-bulk="stopbatch"]', 'dates'],
    ['Show the new list', '[data-bulk="show"]', 'list'], ['Try the files not uploaded again', '[data-bulk="retry"]', 'upload'],
    ['Upload these again anyway', '[data-bulk="again"]', 'upload']];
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
    const open = inUseOf(doc).filter(el => el.getAttribute('data-bulk') !== 'stop' && !(kind === 'upload' && el.closest('li[data-pending]')));
    if (open.length) wrong.push(`${name}: ${open.map(el => bulk.controlKey(el)).join(', ')} in use while it goes`);
    if (!said(doc) || said(doc) === before) wrong.push(`${name}: the status place does not say the act (${JSON.stringify(said(doc))})`);
    if (doc.active?.id !== 'bulkStatus' || !doc.active.isConnected) wrong.push(`${name}: the focus went to ${doc.active?.id || doc.active?.tag}`);
    // its answer; then its own read, held: until that is answered the act goes on, and no control drawn by then is in
    // use either (my own attack on repair 6, R6A-6: the buttons an upload drew as it ended)
    const answered = held.gate;
    if (kind !== 'list') { held.kind = 'list'; held.gate = later(); }
    answered.resolve();
    for (let i = 0; i < 4; i += 1) await pause();
    if (kind !== 'list') {
      const reading = inUseOf(doc).filter(el => el.getAttribute('data-bulk') !== 'stop' && !(kind === 'upload' && el.closest('li[data-pending]')));
      if (reading.length) wrong.push(`${name}: ${reading.map(el => bulk.controlKey(el)).join(', ')} in use while its own read goes`);
      held.gate.resolve();
    }
    await pause();
    await pause();
    if (!inUseOf(doc).some(el => el.getAttribute('data-bulk') === 'clear' || el.getAttribute('data-bulk') === 'confirm')) wrong.push(`${name}: the controls never came back in use`);
  }
  // an act not answered in time: said as not known, its controls back in use
  for (const [name, selector] of [['confirm', '[data-bulk="confirm"]'], ['a batch going\'s Stop', '[data-bulk="stopbatch"]']]) {
    const { doc, page, held, timers } = await everyAct({ late: true });
    held.kind = 'dates';
    held.gate = later();
    page.onClick({ target: doc.slot.querySelector(selector) });
    await pause();
    timers.at(-1)();  // ACT_MS has passed
    await pause();
    await pause();
    // (repair 7: a batch going's Stop names its batch first - REFUTE-7's R7-PAGE-9 - and what a read found comes before
    // the act's words - my own attack, R7A-1)
    if (!/(^|\. )(The batch .*\): )?The server did not answer within 45 seconds, so whether .* is not known\./.test(said(doc) || '')) wrong.push(`${name}, no answer: ${JSON.stringify(said(doc))}`);
    if (!inUseOf(doc).some(el => el.getAttribute('data-bulk') === 'confirm')) wrong.push(`${name}, no answer: the controls never came back in use`);
  }
  assert.deepEqual(wrong, []);
});

test('D621 sixth principle (sweep): every act\'s outcome and failure is said in its own words, in a status place that is always there', async () => {
  const late = what => `The server did not answer within 45 seconds, so ${what} is not known. It is read again: check it before you act again.`;
  const words = {
    confirm: [bulk.CONFIRM_OFFLINE, `Nothing was confirmed: ${ROLE_NOW}`, `Nothing was confirmed: ${UNREADABLE}`, late('whether your dates were confirmed'), '1 confirmed: coding has started.'],
    again: ['The server could not be reached, so no date was read again. Check the connection, then try again.', `No date was read again: ${ROLE_NOW}`, `No date was read again: ${UNREADABLE}`, late('whether the dates are read again'), '1 being read again.'],
    stop: [STOP_OFFLINE, `Nothing was stopped: ${ROLE_NOW}`, `Nothing was stopped: ${UNREADABLE}`, late('whether it was stopped'), '1 stopped.'],
    show: ['The server could not be reached, so the list is shown as it was. Try again in a moment.', `The list could not be read just now, so it is shown as it was: ${ROLE_NOW}`,
      `The list could not be read just now, so it is shown as it was: ${UNREADABLE}`, late('what the list holds now'), 'The dates to confirm are shown as they are now.'],
  };
  const shapes = [{ status: 0, body: null }, { status: 403, body: { error: ROLE_NOW } }, { status: 502, body: null }, 'late', 'ok'];
  const wrong = [];
  for (const [kind, expected] of Object.entries(words)) {
    for (const [k, shape] of shapes.entries()) {
      let armed = false;
      const answer = (path, init) => {
        if (!armed) return null;
        armed = false;
        if (shape === 'late') return new Promise(() => {});
        if (shape !== 'ok') return shape;
        if (path === bulk.DATES_URL) return init.json.items[0].batch ? { status: 200, body: { results: [{ id: ID(72), outcome: 'stopped' }] } }
          : { status: 200, body: { results: [{ id: init.json.items[0].id, outcome: init.json.items[0].read_again ? 'reading' : 'started' }] } };
        return null;
      };
      let changed = false;
      const { doc, page, timers } = liveView((path, init) => {
        const due = (kind === 'show' ? path.startsWith(bulk.LIST_URL) && !init.poll : path === bulk.DATES_URL) ? answer(path, init) : null;
        if (due) return due;
        if (path === bulk.DATES_URL) return startedFor(init);
        return going([suggesting(5, '2026-09-15', 'Seen 09/15/2026'), busyRow(6), ...(changed ? [suggesting(7, '2026-09-16', 'Seen')] : [])],
          [{ batch: BATCH(68), since: '2026-12-04', files: 1, reading: 1, coding: 0, held: 0 }]);
      }, { store: { get: () => null, set: () => {}, remove: () => {} } });
      await page.renderView(doc.slot);
      if (kind === 'show') { changed = true; await page.refresh(true); }  // the list changed: Show the new list offered
      armed = true;
      const selector = { confirm: '[data-bulk="confirm"]', again: '[data-bulk="readagain"]', stop: '[data-bulk="stopbatch"]', show: '[data-bulk="show"]' }[kind];
      page.onClick({ target: doc.slot.querySelector(selector) });
      await pause();
      if (shape === 'late') { timers.at(-1)(); await pause(); await pause(); }
      // (repair 7: a batch going's Stop names its batch first - REFUTE-7's R7-PAGE-9)
      const about = kind === 'stop' ? `The ${bulk.goingName(goingItem(68, 1), WORKSPACE, true)}: ` : '';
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

test('D621 seventh principle (sweep): a row\'s controls follow its state alone - none in use on a row done, its readings\' dates included; in use again the moment its read ends', async () => {
  const wrong = [];
  for (const [outcome, stillWaiting] of [['started', false], ['left_out', false], ['reading', false], ['refused', true], ['stopped', true]]) {
    for (const readFails of [false, true]) {
      let after = false;
      const { doc, page } = liveView((path, init) => {
        if (path === bulk.DATES_URL) { after = true; return { status: 200, body: { results: [{ id: ID(1), outcome, ...(outcome === 'refused' ? { error: 'It no longer waits.' } : {}) }] } }; }
        if (after && readFails) return { status: 503, body: { error: 'Service unavailable.' } };
        const first = { ...choosing(1, '2026-09-14'), date: { ...choosing(1, '2026-09-14').date, again: outcome === 'reading',
          suggested: { date: '2026-09-14', quote: 'Seen', page: 1, read: 'c', why: '' } } };
        return listOf(after && !stillWaiting ? [row(2)] : [first, row(2)]);
      });
      await page.renderView(doc.slot);
      const controls1 = () => [box(doc, ID(1)), leaveBox(doc, ID(1)), chipOf(doc, ID(1), '2026-08-01')].filter(Boolean);
      if (outcome === 'reading') page.onClick({ target: doc.slot.querySelector('[data-bulk="readagain"]') });
      else if (outcome === 'left_out') { leaveBox(doc, ID(1)).checked = true; page.onChange({ target: leaveBox(doc, ID(1)) }); await page.confirm(); }
      else if (outcome === 'stopped' || outcome === 'refused') await page.confirm();
      else await page.confirm();
      await pause();
      const drawn = controls1();
      const expected = stillWaiting;  // a row that waits on is in use; a row done, or read again, is not
      const off = drawn.filter(el => el.disabled !== !expected && !(el.hasAttribute('data-bulk-date') && leaveBox(doc, ID(1))?.checked));
      if (off.length) wrong.push(`${outcome}, its read ${readFails ? 'failed' : 'read'}: ${off.map(el => bulk.controlKey(el)).join(', ')} ${expected ? 'out of' : 'in'} use`);
      if (!box(doc, ID(2)) || box(doc, ID(2)).disabled) wrong.push(`${outcome}: the row no act touched is out of use`);
    }
  }
  // a row read again, back waiting as drawn once its read ends: in use again, and a row confirmed elsewhere is not
  let phase = 1;
  const { doc, page } = liveView((path, init) => {
    if (path === bulk.DATES_URL) { phase = 2; return { status: 200, body: { results: [{ id: ID(1), outcome: 'reading' }] } }; }
    return listOf(phase === 2 ? [suggesting(3, '2026-09-16', 'Seen')] : phase === 3 ? [busyRow(1)] : [busyRow(1), suggesting(3, '2026-09-16', 'Seen')]);
  });
  await page.renderView(doc.slot);
  page.onClick({ target: doc.slot.querySelector('[data-bulk="readagain"]') });
  await pause();
  phase = 3;  // its read ended (refused again), and a colleague confirmed row 3
  await page.refresh(true);
  if (box(doc, ID(1)).disabled || leaveBox(doc, ID(1)).disabled) wrong.push('a row whose read ended is still out of use');
  if (!box(doc, ID(3)).disabled || !leaveBox(doc, ID(3)).disabled) wrong.push('a row confirmed elsewhere is still in use');
  assert.deepEqual(wrong, []);
});

// D626 (A): an element's shape as far as the page's layout goes - its tag, its attributes but its use (disabled), the
// full words of a place of one line (title) and a row's colour (data-status), and its children - the words of the places
// a read writes in (each of one line: [data-words], [data-going-words]; and the status place) left out
function shape(el) {
  if (typeof el === 'string') return el;
  const attrs = Object.entries(el.attrs || {}).filter(([name]) => !['disabled', 'title', 'data-status'].includes(name))
    .sort(([a], [b]) => (a < b ? -1 : 1));
  const words = ['data-words', 'data-going-words'].some(name => Object.hasOwn(el.attrs || {}, name)) || el.attrs?.id === 'bulkStatus';
  return [el.tag, attrs, words ? '(words)' : (el.children || []).map(shape)];
}

test('D626 (A) (sweep): nothing but the person\'s own act changes the page - every 5 s read and every act\'s read leaves every element, its attributes and its words as they were, but the words of the places of one line and the status place, and nothing scrolls', async () => {
  let n = 0;
  let step = 0;
  const done = (i, label) => ({ ...processing(i), state: 'ready', state_label: label });
  const rowsAt = [() => [reading(1), reading(2), reading(3)], () => [processing(1), reading(2), reading(3)],
    () => [done(1, 'Ready to review'), { ...suggesting(2, '2026-09-15', 'Seen'), mine: true }, reading(3)], () => [done(1, 'Ready to review')],
    () => [done(1, 'Ready to review')], () => [done(1, 'Ready to review')], () => [done(1, 'Ready to review')]];
  const goingAt = [[{ batch: BATCH(69), since: '2026-12-04', files: 4, reading: 4, coding: 0, held: 0 }],
    [{ batch: BATCH(69), since: '2026-12-04', files: 4, reading: 2, coding: 2, held: 0 }],
    [{ batch: BATCH(69), since: '2026-12-04', files: 4, reading: 0, coding: 4, held: 0 }, { batch: BATCH(70), since: '2026-12-04', files: 1, reading: 1, coding: 0, held: 0 }],
    [], [], [{ batch: BATCH(69), since: '2026-12-04', files: 4, reading: 1, coding: 0, held: 0 }], []];
  // the dates to confirm: a row added, its suggestion superseded, one gone, all gone, a read that fails, another practice
  const listAt = [[suggesting(7, '2026-09-17', 'Seen')], [suggesting(7, '2026-09-17', 'Seen'), suggesting(8, '2026-09-18', 'Seen')],
    [suggesting(7, '2026-09-19', 'Seen again'), suggesting(9, '2026-09-20', 'Seen')], [], 'fail', 'other', [suggesting(7, '2026-09-17', 'Seen')]];
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) { n += 1; return n === 4 ? { status: 503, body: { error: 'This action is not available right now.' } } : { status: 201, body: { id: ID(n) } }; }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf(rowsAt[step]());
    if (listAt[step] === 'fail') return { status: 503, body: { error: 'Service unavailable.' } };
    if (listAt[step] === 'other') return { status: 200, body: { ...going([], goingAt[step]).body, workspace: 'fa000000-0000-4000-8000-0000000000ee' } };
    return going(listAt[step], goingAt[step]);
  }, { store: { get: () => null, set: () => {}, remove: () => {} } });
  await page.renderView(doc.slot);
  await page.show();  // the list drawn by the person's own act
  await uploaded(doc, page, 4);  // 3 uploaded, the 4th not
  page.onClick({ target: doc.slot.querySelector('[data-bulk="readagain"]') });  // nothing to read again: said, nothing drawn
  const wrong = [];
  const said = [];
  for (step = 0; step < rowsAt.length; step += 1) {
    for (const round of [1, 2]) {
      const [before, writes, scrolls] = [JSON.stringify(shape(doc.slot)), doc.writes.length, doc.scrolls.length];
      await page.refresh(true);
      if (doc.writes.length !== writes) wrong.push(`step ${step}, read ${round}: drew ${doc.writes.slice(writes).join(', ')}`);
      if (doc.scrolls.length !== scrolls) wrong.push(`step ${step}, read ${round}: scrolled the page`);
      if (JSON.stringify(shape(doc.slot)) !== before) wrong.push(`step ${step}, read ${round}: an element, an attribute or the words of a row changed`);
    }
    said.push(doc.slot.querySelector('#bulkStatus').text);
  }
  // what the reads found said in the status place, the words of the places of one line written in place
  if (!said[1].includes(bulk.CHANGED_TEXT)) wrong.push('step 1: the list that changed is not said');
  if (!said[2].includes(bulk.GOING_NEW)) wrong.push('step 2: the new batch going is not said');
  if (!said[4].includes(bulk.LIST_FAILED)) wrong.push('step 4: the list that could not be read is not said');
  if (!said[5].includes(bulk.OTHER_PRACTICE_BUSY)) wrong.push('step 5: another practice is not said');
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

test('R6A-2: while an upload goes, the list\'s batch choice is out of use - a choice there would ask an act refused unsaid', async () => {
  let gate = null;
  let n = 0;
  const batches = [{ batch: BATCH(72), waiting: 3, mine: true, since: '2026-12-03' }];
  const { doc, page } = liveView(async path => {
    if (path === bulk.UPLOAD_URL) { if (gate) await gate.promise; return { status: 201, body: { id: ID(n += 1) } }; }
    return { status: 200, body: { documents: [suggesting(5, '2026-09-15', 'Seen')], needs_date: 3, batches, workspace: WORKSPACE } };
  });
  await page.renderView(doc.slot);
  assert.ok(doc.slot.querySelector('select[name="bulkListBatch"]'), 'the batch choice is not offered');
  gate = later();
  page.chooseFiles([file('1.pdf')]);
  page.state.ui.attested = true;
  const going = page.upload();
  await pause();
  assert.ok(doc.slot.querySelector('select[name="bulkListBatch"]').disabled, 'the batch choice is in use while the upload goes');
  assert.ok(!box(doc, ID(5)).disabled, 'a row the upload does not carry is out of use');
  gate.resolve();
  await going;
  assert.ok(!doc.slot.querySelector('select[name="bulkListBatch"]').disabled, 'the batch choice is not back in use');
});

test('R6A-3: a row done elsewhere while its date box holds the focus takes no more typing - and is out of use once the focus leaves', async () => {
  let done = false;
  const { doc, page } = liveView(() => listOf(done ? [suggesting(2, '2026-09-16', 'Seen')] : [suggesting(1, '2026-09-15', 'Seen'), suggesting(2, '2026-09-16', 'Seen')]));
  await page.renderView(doc.slot);
  const typing = box(doc, ID(1));
  doc.active = typing;  // the person is in row 1's box
  done = true;  // a colleague confirmed row 1
  await page.refresh(true);
  assert.ok(doc.active === typing && !typing.disabled, 'a read put the focused box out of use (the browser would put the focus on the body)');
  assert.equal(typing.readOnly, true, 'the box of a row that waits no more still takes typing');
  doc.active = null;
  await page.refresh(true);
  assert.deepEqual([typing.disabled, leaveBox(doc, ID(1)).disabled], [true, true], 'the row is still in use once the focus left it');
});

test('R6A-5: a row done elsewhere while its Leave out holds the focus takes no tick - its box stays out of use, so nothing is typed there to go unsent', async () => {
  let done = false;
  const { doc, page, reg } = liveView((path, init) => (path === bulk.DATES_URL
    ? { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: 'started' })) } }
    : listOf(done ? [suggesting(2, '2026-09-16', 'Seen')] : [suggesting(1, '2026-09-15', 'Seen'), suggesting(2, '2026-09-16', 'Seen')])));
  await page.renderView(doc.slot);
  const tick = leaveBox(doc, ID(1));
  doc.active = tick;  // the person is on row 1's Leave out
  done = true;  // a colleague confirmed row 1
  await page.refresh(true);
  assert.ok(doc.active === tick && !tick.disabled, 'a read put the focused Leave out out of use (the browser would put the focus on the body)');
  assert.equal(box(doc, ID(1)).disabled, true, 'the box of a row that waits no more is in use');
  for (let press = 0; press < 2; press += 1) {  // Space, twice: the browser turns the box over, then tells the page
    tick.checked = !tick.checked;
    page.onChange({ target: tick });
  }
  assert.equal(box(doc, ID(1)).disabled, true, 'a tick on the done row put its box back in use - a date typed there is sent by no Confirm');
  assert.equal(tick.checked, false, 'the done row\'s Leave out does not show what it held');
  await page.confirm();
  assert.deepEqual(reg.calls.filter(call => call.path === bulk.DATES_URL).map(call => call.json.items), [[{ id: ID(2), service_date: '2026-09-16' }]]);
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
  assert.ok(stop, 'the batch\'s Stop is drawn as the upload ends');
  assert.deepEqual(inUseOf(doc).map(el => bulk.controlKey(el)), [], 'a control the upload drew as it ended is in use while its own read goes - a press there is not taken, unsaid');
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
    return { status: 200, body: { documents: [], needs_date: 0, batches: [], workspace: practice } };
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

test('R7-PAGE-1: a 5 s read that finds a drawn row changed - its suggestion superseded, or gone - leaves every row as drawn: no mark grows a row, a press lands where it was aimed', async () => {
  for (const change of ['superseded', 'gone']) {
    let changed = false;
    const rows = n => [1, 2, 3, 4, 5, 6].filter(i => !(changed && change === 'gone' && i === 2))
      .map(i => suggesting(i, `2026-09-1${i}`, `Seen 09/1${i}/2026`)).map(r => (changed && change === 'superseded' && r.id === ID(2)
        ? suggesting(2, '2026-08-03', 'Seen 08/03/2026') : r));
    const { doc, page, reg } = liveView((path, init) => (path === bulk.DATES_URL
      ? { status: 200, body: { results: init.json.items.map(item => ({ id: item.id, outcome: item.leave_out ? 'left_out' : 'started' })) } }
      : going(rows(), [{ batch: BATCH(80), since: '2026-12-04', files: 1, reading: 1, coding: 0, held: 0 }])));
    await page.renderView(doc.slot);
    const [shown, writes] = [JSON.stringify(shape(doc.slot.querySelector('#bulkList'))), doc.writes.length];
    const aimed = leaveBox(doc, ID(4));
    changed = true;
    await page.refresh(true);  // the 5 s read lands between the aim and the press
    assert.equal(JSON.stringify(shape(doc.slot.querySelector('#bulkList'))), shown, `${change}: a read changed a row (a mark, a row grown or gone)`);
    assert.deepEqual(doc.writes.slice(writes), [], `${change}: a read drew the list`);
    assert.ok(said(doc).includes(bulk.CHANGED_TEXT), `${change}: the list that changed is not said`);
    assert.ok(leaveBox(doc, ID(4)) === aimed, `${change}: the control aimed at was drawn again`);
    aimed.checked = true;  // the press lands on the control aimed at
    page.onChange({ target: aimed });
    await page.confirm();
    assert.deepEqual(lastSent(reg).find(item => item.id === ID(4)), { id: ID(4), leave_out: true }, `${change}: the file left out was coded`);
  }
});

test('R7-PAGE-2: a 5 s read that finds the list changed, or a batch going the card does not show, draws nothing above the list - every Stop where it was, a press on one stops that batch', async () => {
  for (const trigger of ['list', 'going']) {
    let read = false;
    const batches = () => [1, 2, 3, ...(read && trigger === 'going' ? [4] : [])]
      .map(i => ({ batch: BATCH(80 + i), since: '2026-12-04', files: 2, reading: 2, coding: 0, held: 0 }));
    const rows = () => [1, 2, 3, ...(read && trigger === 'list' ? [7] : [])].map(i => suggesting(i, `2026-09-1${i}`, 'Seen'));
    const { doc, page, reg } = liveView((path, init) => (path === bulk.DATES_URL
      ? { status: 200, body: { results: [{ id: ID(90), outcome: 'stopped' }] } } : going(rows(), batches())));
    await page.renderView(doc.slot);
    const [top, writes, scrolls] = [JSON.stringify(shape(doc.slot.querySelector('#bulkTop'))), doc.writes.length, doc.scrolls.length];
    const aimed = doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(81)}"]`);
    read = true;
    await page.refresh(true);
    assert.equal(JSON.stringify(shape(doc.slot.querySelector('#bulkTop'))), top, `${trigger}: a read drew above the list (a notice, Show, a going card)`);
    assert.deepEqual([doc.writes.slice(writes), doc.scrolls.length - scrolls], [[], 0], `${trigger}: a read drew a part, or scrolled the page`);
    assert.ok(said(doc).includes(trigger === 'list' ? bulk.CHANGED_TEXT : bulk.GOING_NEW), `${trigger}: what changed is not said`);
    assert.ok(doc.slot.querySelector(`[data-bulk="stopbatch"][data-batch="${BATCH(81)}"]`) === aimed, `${trigger}: the Stop aimed at moved or was drawn again`);
    page.onClick({ target: aimed });
    await pause();
    assert.deepEqual(lastSent(reg), [{ batch: BATCH(81), stop: true }], `${trigger}: another batch was stopped than the one aimed at`);
  }
});

test('R7-PAGE-3: nothing typed in a row is drawn over - the view\'s own read holds every control until it has drawn the view, and an upload\'s end draws nothing in the list', async () => {
  let gate = null;
  let n = 0;
  const { doc, page, reg } = liveView(async path => {
    if (path === bulk.UPLOAD_URL) return { status: 201, body: { id: ID(n += 1) } };
    if (gate && !path.startsWith(`${bulk.LIST_URL}?batch=`)) await gate.promise;
    return listOf([suggesting(1, '2026-09-11', 'Seen'), row(2), suggesting(3, '2026-09-13', 'Seen')]);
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
  // the upload, once the view is drawn: the person types in row 2 while the files go; the upload's end draws nothing
  page.chooseFiles([file('1.pdf'), file('2.pdf')]);
  page.state.ui.attested = true;
  const typing = box(doc, ID(2));
  const sending = page.upload();
  typing.value = '2026-10-14';
  page.onChange({ target: typing });
  await sending;
  assert.ok(box(doc, ID(2)) === typing && typing.value === '2026-10-14', 'the upload\'s end drew the list over the date typed');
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
  const { doc, page, reg } = liveView((path, init) => {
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
  assert.ok(said(doc).includes(bulk.OTHER_PRACTICE_BUSY));
  page.onClick({ target: stop });
  await pause();
  assert.equal(lastSent(reg)[0].stop, true, 'the Stop pressed was not sent');
});

test('R7-PAGE-5: files dropped while an act goes are said once, and still said once it is answered', async () => {
  let gate = null;
  const { doc, page } = liveView(async (path, init) => {
    if (path === bulk.DATES_URL) { await gate.promise; return startedFor(init); }
    return listOf([suggesting(1, '2026-09-11', 'Seen')]);
  });
  await page.renderView(doc.slot);
  gate = later();
  const confirming = page.confirm();
  for (const _ of [1, 2]) page.onDrop({ target: doc.slot.querySelector('.bulk-drop') || doc.slot, preventDefault: () => {}, dataTransfer: { files: [file('1.pdf')] } });
  const during = said(doc);
  gate.resolve();
  await confirming;
  await pause();
  // (the sentences written out: a tree without them fails on what it says)
  const [wait, after] = ['The files dropped were not taken: drop them again once this is answered.', 'The files dropped while it was sent were not taken: drop them again.'];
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

test('R7-PAGE-8: a focused box a read found done takes no typing - and once the focus leaves it, it is out of use, with no read after', async () => {
  let done = false;
  const { doc, page } = liveView(() => listOf(done ? [suggesting(2, '2026-09-12', 'Seen')] : [suggesting(1, '2026-09-11', 'Seen'), suggesting(2, '2026-09-12', 'Seen')]));
  await page.renderView(doc.slot);
  const typing = box(doc, ID(1));
  doc.active = typing;
  done = true;  // a colleague confirmed row 1: the read that finds it is the last
  await page.refresh(true);
  assert.deepEqual([typing.disabled, typing.readOnly], [false, true]);
  const next = leaveBox(doc, ID(2));
  doc.active = next;
  page.onFocusOut?.({ target: typing, relatedTarget: next });  // (a tree without the handler fails on what the box does)
  assert.equal(typing.disabled, true, 'the box stayed in use once the focus left it');
});

test('R7-PAGE-9 and R7-MONEY-2 (page): two batches going from one day are told apart - their time, their files, each Stop named by its batch, the answer naming it', async () => {
  const items = [{ batch: BATCH(85), since: '2026-12-04T09:05:00Z', files: 3, reading: 3, coding: 0, held: 0, total: 3, names: ['a', 'b', 'c'] },
    { batch: BATCH(86), since: '2026-12-04T14:40:00Z', files: 3, reading: 3, coding: 0, held: 0, total: 40, names: ['k', 'l', 'm'] }];
  const { doc, page } = liveView((path, init) => (path === bulk.DATES_URL
    ? { status: 200, body: { results: [{ id: ID(87), outcome: 'stopped' }] } } : going([], items)));
  await page.renderView(doc.slot);
  const lines = doc.slot.querySelectorAll('li[data-going]').map(li => li.text);
  assert.equal(new Set(lines).size, 2, `the batches are drawn alike: ${lines}`);
  assert.ok(lines[0].includes('(3 files: a, b, c)') && lines[1].includes('(40 files: k, l, m, and 37 more)'), lines.join(' | '));
  const stops = doc.slot.querySelectorAll('[data-bulk="stopbatch"]');
  assert.equal(new Set(stops.map(el => el.getAttribute('aria-label'))).size, 2, 'the Stops have one name');
  page.onClick({ target: stops[1] });
  await pause();
  assert.ok(said(doc).startsWith(`The ${bulk.goingName(bulk.readList({ documents: [], going: [items[1]] }).going[0], WORKSPACE, true)}: 1 stopped.`), said(doc));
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

test('R7-MONEY-1: a row whose reading the person stopped is filled in with nothing - a Confirm for another row never sends it, and its suggested date is one to pick', async () => {
  const stopped = row(1, { date: { source: null, quote: null, page: null, reads: ['a', 'b'], reason: 'stopped', again: true, found: [],
    suggested: { date: '2026-09-15', quote: 'Seen 09/15/2026', page: 1, read: 'ab', why: '' } } });
  const { doc, page, reg } = liveView((path, init) => (path === bulk.DATES_URL ? startedFor(init)
    : listOf([stopped, suggesting(2, '2026-10-01', 'Seen 10/01/2026')])));
  await page.renderView(doc.slot);
  assert.equal(box(doc, ID(1)).value, '', 'the stopped row is filled in with the readings\' date');
  assert.ok(doc.slot.querySelector(`[data-bulk="pick"][data-id="${ID(1)}"][data-date="2026-09-15"]`), 'its suggested date is not one to pick');
  await page.confirm();
  assert.deepEqual(lastSent(reg), [{ id: ID(2), service_date: '2026-10-01' }], 'a Confirm meant for another row sent the stopped row');
});

test('D626 (B) (sweep): every refusal of an act - the page\'s own as much as the server\'s - is said in the status place', async () => {
  const wrong = [];
  const cases = [
    ['Upload, nothing chosen', async page => { page.state.ui.attested = true; await page.upload(); }, bulk.NONE_CHOSEN],
    ['Upload, not attested', async page => { page.chooseFiles([file('1.pdf')]); await page.upload(); }, bulk.NOT_ATTESTED],
    ['Confirm, nothing chosen', async (page, doc) => { box(doc, ID(1)).value = ''; page.onChange({ target: box(doc, ID(1)) }); await page.confirm(); }, bulk.CONFIRM_NONE],
    ['Confirm, a date typed in part', async (page, doc) => { const el = box(doc, ID(1)); el.value = ''; el.validity = { badInput: true }; await page.confirm(); }, bulk.BAD_DATE_TEXT],
    ['Read again, nothing to read', async page => { await page.readAgain(); }, bulk.READ_NONE],
  ];
  for (const [name, run, words] of cases) {
    const { doc, page } = liveView(() => listOf([suggesting(1, '2026-09-11', 'Seen')]));
    await page.renderView(doc.slot);
    await run(page, doc);
    if (said(doc) !== words) wrong.push(`${name}: ${JSON.stringify(said(doc))}`);
  }
  assert.deepEqual(wrong, []);
});

// --- my own attack on repair 7 (REPAIR-7.md section 5): each shape found, its test failing on the commit before its fix --

test('R7A-1: what a read says comes first in the status place - never below the fold of its fixed size, under a long outcome', async () => {
  let rows = [suggesting(1, '2026-09-11', 'Seen')];
  let n = 0;
  const words = 'Uploads are paused for this practice: what is available is below the price of one document. Add funds, then try the files not uploaded again.';
  const { doc, page } = liveView(path => {
    if (path === bulk.UPLOAD_URL) { n += 1; return n === 1 ? { status: 201, body: { id: ID(1) } } : { status: 409, body: { error: words, details: { billing: 'funds' } } }; }
    if (path.startsWith(`${bulk.LIST_URL}?batch=`)) return listOf([reading(1)]);
    return going(rows, [{ batch: BATCH(89), since: '2026-12-04', files: 1, reading: 1, coding: 0, held: 0 }]);
  });
  await page.renderView(doc.slot);
  await uploaded(doc, page, 8);  // a long outcome: seven files not uploaded, and why
  rows = [...rows, suggesting(2, '2026-09-12', 'Seen')];
  await page.refresh(true);
  assert.ok(said(doc).startsWith(bulk.CHANGED_TEXT), `the read's words are not first: ${said(doc)}`);
  assert.ok(said(doc).includes(words), 'the act\'s outcome is no longer said');
});

test('R7A-2: the view opened while its own read fails says so - it never says "Loading…" while nothing loads', async () => {
  let fail = true;
  const { doc, page } = liveView(() => (fail ? { status: 503, body: { error: 'Service unavailable.' } } : listOf([suggesting(1, '2026-09-11', 'Seen')])));
  await page.renderView(doc.slot);
  assert.ok(!doc.slot.querySelector('#bulkList').text.includes('Loading…'), 'the list says it is loading while its read failed');
  assert.ok(said(doc).includes(bulk.LIST_FAILED));
  fail = false;
  await page.refresh(true);  // a later read can read it: said, and Show draws it
  assert.ok(said(doc).includes(bulk.CHANGED_TEXT), said(doc));
  await page.show();
  assert.ok(box(doc, ID(1)), 'Show did not draw the list');
});
