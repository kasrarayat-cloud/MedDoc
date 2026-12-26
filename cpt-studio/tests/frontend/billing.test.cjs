'use strict';
// Lane CB's tests of the customer page's billing (studio/static/studio/billing.js; CONTRACT sections D and J, PLAN
// section 3.2). The page's registry, its places and the browser's parts are fakes made here (lane CU builds the real
// registry); the server's answers are hand-made, synthetic, and shaped exactly as ops/verification/customer-contract.json
// holds them - the first test checks every sample against that file. Run: node --test tests/frontend/billing.test.cjs
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..', '..');
const billing = require('../../studio/static/studio/billing.js');
const CONTRACT = JSON.parse(fs.readFileSync(path.join(ROOT, 'ops', 'verification', 'customer-contract.json'), 'utf8'));
const DENYLIST = JSON.parse(fs.readFileSync(path.join(ROOT, 'ops', 'verification', 'customer-denylist.json'), 'utf8'));

const WORKSPACE = 'fa000000-0000-4000-8000-000000000002';  // tests/fixtures/customer/session.json's practice
const OTHER_WORKSPACE = 'fa000000-0000-4000-8000-0000000000ff';
const DOC_ID = '9d2c1f0e-0000-4000-8000-000000000003';
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

// --- samples, each as the contract file gives its type ------------------------------------------------------------

function block(changes = {}) {
  return { method: 'prepaid', price_cents: 800, balance_cents: 4000, held_cents: 800, credit_limit_cents: 1600,
    credit_used_cents: 0, available_cents: 4800, documents_left: 6, state: 'ok', paused: null, can_upload: true,
    can_act: true, bill: null, unpaid_bill: null, funds_request: null, ...changes };
}

function monthly(changes = {}) {
  return block({ method: 'monthly', balance_cents: 0, held_cents: 0, credit_limit_cents: 1600, available_cents: null,
    documents_left: null, bill: bill(), ...changes });
}

function bill(changes = {}) {
  return { period: '2026-11-01', documents: 2, amount_cents: 1600, paid_cents: 0, state: 'open', due_on: '2026-12-15',
    pauses_on: '2026-12-30', ...changes };
}

function request(changes = {}) {
  return { id: '0b6f6a2e-3c1d-4f7a-9e2b-5d8c7a6b4e3f', amount_cents: 8000, at: '2026-11-30T10:00:00Z', by: 'Dr. Owner',
    answered: false, ...changes };
}

function row(changes = {}) {
  return { id: '1', at: '2026-11-30T10:05:00Z', kind: 'document_charge', text: 'Document', detail: null,
    document: { id: DOC_ID, title: 'Synthetic colonoscopy note' }, amount_cents: -800, on_bill: false, bill_period: null,
    balance_after_cents: 3200, ...changes };
}

// Every kind of ledger row, with the text and detail the server writes for it (CONTRACT J2)
function everyRow() {
  return [
    row(),
    row({ id: '2', kind: 'not_charged', text: 'Not charged', detail: 'The coding review could not finish.', amount_cents: 0, balance_after_cents: null }),
    row({ id: '3', kind: 'not_charged', text: 'Not charged', detail: 'The coding review was stopped.', amount_cents: 0, balance_after_cents: null }),
    row({ id: '4', kind: 'not_charged', text: 'Not charged', detail: 'The coding review was interrupted.', amount_cents: 0, balance_after_cents: null }),
    row({ id: '5', kind: 'payment', text: 'Payment received', detail: 'Bank transfer, 2026-1130-A', document: null, amount_cents: 8000, balance_after_cents: 4000 }),
    row({ id: '6', kind: 'payment', text: 'Payment received', detail: 'Check, 10442', document: null, amount_cents: 4000, balance_after_cents: 12000 }),
    row({ id: '7', kind: 'bonus', text: 'Bonus from CPT Studio', detail: 'A welcome bonus for a new practice. Thank you for joining.', document: null, amount_cents: 1600, balance_after_cents: 13600 }),
    row({ id: '8', kind: 'refund', text: 'Refund from CPT Studio', detail: 'The service was down or slow.', amount_cents: 800, balance_after_cents: 14400 }),
    row({ id: '9', kind: 'method_changed', text: 'Pay as you go started', document: null, amount_cents: 0, balance_after_cents: null }),
    row({ id: '10', kind: 'method_changed', text: 'Prepaid balance started', document: null, amount_cents: 0, balance_after_cents: null }),
    row({ id: '11', kind: 'funds_requested', text: 'Funds requested', detail: '$80.00, asked by Dr. Owner', document: null, amount_cents: 0, balance_after_cents: null }),
    row({ id: '12', kind: 'credit_limit_changed', text: 'Credit limit changed by CPT Studio', detail: '$40.00', document: null, amount_cents: 0, balance_after_cents: null }),
    row({ id: '13', kind: 'credit_limit_changed', text: 'Credit limit changed by CPT Studio', detail: 'Back to the limit your payments give', document: null, amount_cents: 0, balance_after_cents: null }),
    row({ id: '14', kind: 'document_charge', text: 'Document', document: { id: null, title: 'A destroyed document' }, on_bill: true, bill_period: '2026-11-01', balance_after_cents: null }),
  ];
}

function billingPage(changes = {}) {
  return { billing: block(), ledger: [row()], next: null, bills: [], funds_requests: [], workspace: WORKSPACE, ...changes };
}

function session(billingValue = block(), changes = {}) {
  return { user: { id: 'fa000000-0000-4000-8000-000000000001', label: 'Dr. Owner', initials: 'DO', actor_kind: 'human' },
    workspace: { id: WORKSPACE, name: 'Gastroenterology', specialty: 'Gastroenterology' }, role: 'owner', can_review: true,
    can_manage_team: true, acknowledgement: 'x', diagnosis_acknowledgement: 'x', counts: { documents: 1, queue: 0 },
    billing: billingValue, ...changes };
}

// --- the page's parts: a place the page draws (its markup as written, its first element read from it), the
// registry, the document, the location, a change watcher -------------------------------------------------------------

function fakeElement(extra = {}) {
  let html = '';
  const element = {
    writes: [], isConnected: true, open: false, attributes: {}, listeners: {}, dataset: {}, disabled: false, hidden: false,
    textContent: '', focused: false,
    get innerHTML() { return html; },
    set innerHTML(value) { html = String(value); element.writes.push(html); },
    get firstElementChild() {
      const match = /^<([a-z]+)((?:\s[^>]*)?)>/i.exec(html);
      if (!match) return null;
      return { getAttribute: name => { const found = new RegExp(`\\s${name}="([^"]*)"`).exec(match[2]); return found ? found[1] : null; } };
    },
    setAttribute(name, value) { element.attributes[name] = String(value); },
    toggleAttribute(name, on) { if (on) element.attributes[name] = ''; else delete element.attributes[name]; },
    addEventListener(type, fn) { (element.listeners[type] ||= []).push(fn); },
    showModal() { element.open = true; },
    close() { element.open = false; },
    focus() { element.focused = true; },
    querySelector: () => null,
    ...extra,
  };
  return element;
}

// drawsAtOnce: a registry that draws a view as it is registered while the page is on its address, and calls a
// session listener at once, as CU's app.js does
function harness({ start = session(), answers = [], agree = true, hash = '', drawsAtOnce = false } = {}) {
  const calls = [];
  const toasts = [];
  const confirms = [];
  const views = new Map();
  const listeners = [];
  const slots = new Map(billing.SLOTS.map(name => [name, fakeElement()]));
  let current = start;
  const registry = {
    api: async (url, options) => {
      calls.push({ url, options });
      const answer = answers.shift();
      if (!answer) throw new Error(`no answer was given for ${url}`);
      if (answer.wait) await answer.wait;
      if (answer.offline) throw new TypeError('Failed to fetch');
      return { status: answer.status, body: answer.body };
    },
    session: () => current,
    onSession: fn => { listeners.push(fn); if (drawsAtOnce && current) fn(current); },
    registerView: (name, view) => { views.set(name, view); if (drawsAtOnce && location.hash === `#${name}`) view.render(viewPlace); },
    slot: name => slots.get(name) ?? null,
    toast: text => toasts.push(text),
    confirm: async text => { confirms.push(text); return typeof agree === 'function' ? agree(text) : agree; },
  };
  const appended = [];
  const pageListeners = {};
  const doc = {
    body: { appendChild: element => appended.push(element) },
    createElement: tag => Object.assign(fakeElement(), { tag }),
    addEventListener: (type, fn) => { (pageListeners[type] ||= []).push(fn); },
  };
  const location = { hash };
  const viewPlace = fakeElement();
  const observers = [];
  class Observer {
    constructor(fn) { this.fn = fn; this.observing = false; observers.push(this); }
    observe(target, options) { this.target = target; this.options = options; this.observing = true; }
    disconnect() { this.observing = false; }
  }
  let byte = 0;
  const random = count => Uint8Array.from({ length: count }, () => { byte = (byte + 37) & 0xff; return byte; });
  const instance = billing.createBilling({ registry, document: doc, location, Observer, random });
  const push = value => { current = value; listeners.forEach(fn => fn(value)); };
  const changed = () => observers.filter(observer => observer.observing).forEach(observer => observer.fn([]));
  return { instance, registry, calls, toasts, confirms, views, viewPlace, listeners, slots, page: doc, location, observers, appended,
    pageListeners, push, changed, setSession: value => { current = value; } };
}

const settle = async (turns = 8) => { for (let turn = 0; turn < turns; turn += 1) await new Promise(resolve => setImmediate(resolve)); };

// A form of the Add funds dialog: the typed amount, the amount ticked, and the parts the script writes to
function fakeForm({ other = '', ticked = '8000' } = {}) {
  const parts = {
    'input[name="billingOther"]': { value: other },
    'input[name="billingAmount"]:checked': ticked === null ? null : { value: ticked },
    '.billing-error': fakeElement(),
    '.billing-status': fakeElement(),
    'button[type="submit"]': fakeElement(),
  };
  const form = { parts, querySelector: selector => (selector in parts ? parts[selector] : null) };
  form.closest = selector => (selector === '[data-billing-form="funds"]' ? form : null);
  return form;
}

function clickOn(dataset, { closest = '[data-billing-act]' } = {}) {
  const event = { defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
  const act = fakeElement({ dataset });
  event.target = { closest: wanted => (wanted === closest ? act : null) };
  return { event, act };
}

const funds = (body = {}) => ({ funds_request: request(), message: 'CPT Studio received your request for $80.00. It will send your practice the payment details.', ...body });

// The text of markup as the walk's DOM scan reads it: every text node and the attributes it reads, entities undone
const ATTRIBUTES = /\s(aria-[\w-]+|data-[\w-]+|title|alt|placeholder|value|label|href|src|action|download)="([^"]*)"/g;
function unescape(text) {
  return text.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&#x60;/g, '`').replace(/&amp;/g, '&');
}
function domTexts(markup) {
  const texts = markup.replace(/<[^>]*>/g, '\n').split('\n').map(unescape).map(part => part.trim()).filter(Boolean);
  for (const match of markup.matchAll(ATTRIBUTES)) texts.push(unescape(match[2]));
  return texts;
}

// The phrases CONTRACT S0-7 allows the word in - the page's own two, which also cover the ledger row text the server
// writes for a credit limit change - read as lane RL's denylist reads them (its allowed_phrases on the dom surface,
// ASCII, 'gi'; the same two until RL's file lands): 'using credit' right before its colon and 'credit limit' whole,
// so 'credit limits' is no phrase (CB-r4-2-1)
const CREDIT_PHRASES = (DENYLIST.allowed_phrases ?? [{ surfaces: ['dom'], source: '\\busing credit(?=:)' },
  { surfaces: ['dom'], source: '\\bcredit limit\\b' }]).filter(phrase => phrase.surfaces.includes('dom'))
  .map(phrase => new RegExp(phrase.source, 'gi'));

// Where a recorded payment goes, as lane BC's record_payment puts it (the lead's R4-3, "its next payment repays the
// credit first"; CB-r3-0-0, CB-r3-2-0): a balance below zero first, then the monthly bills still owed, then the balance.
// BILLS_FIRST reads every sentence that ever said otherwise
const REPAY = 'first repays what your balance is below zero, then any monthly bill still owed, and the rest goes to your balance.';
const BILLS_FIRST = /goes first to any monthly bill|after any monthly bill still owed|covers what was used below zero|adds each payment it records to your balance|balance changes once/;
function domHits(text) {
  let cleaned = text;
  for (const allowed of [...DENYLIST.allowed].sort((a, b) => b.length - a.length)) cleaned = cleaned.split(allowed).join(' ');
  for (const phrase of CREDIT_PHRASES) cleaned = cleaned.replace(phrase, ' ');
  const hits = [];
  for (const pattern of DENYLIST.patterns) {
    if (!pattern.surfaces.includes('dom')) continue;
    const regex = new RegExp(pattern.source, pattern.case_sensitive === true ? 'g' : 'gi');
    for (const match of cleaned.matchAll(regex)) hits.push(`${pattern.id}: ${match[0]} in "${text}"`);
  }
  return hits;
}

// Every block the matrix below draws: each method, state, pause, role, credit in use, bills and requests
function blocks() {
  const list = [];
  for (const canAct of [true, false]) {
    list.push(block({ can_act: canAct }));
    list.push(block({ can_act: canAct, state: 'low', documents_left: 1, available_cents: 1200, credit_used_cents: 400, balance_cents: 400 }));
    list.push(block({ can_act: canAct, state: 'paused', paused: 'funds', available_cents: 400, documents_left: 0, can_upload: false, balance_cents: -1200, credit_used_cents: 2000 }));
    list.push(block({ can_act: canAct, state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: bill({ state: 'overdue', paid_cents: 800 }) }));
    list.push(block({ can_act: canAct, credit_limit_cents: 0, credit_used_cents: 800, funds_request: request(), bill: bill({ state: 'open' }) }));
    list.push(block({ can_act: canAct, funds_request: request({ answered: true }), unpaid_bill: bill({ state: 'due' }) }));
    list.push(monthly({ can_act: canAct }));
    list.push(monthly({ can_act: canAct, balance_cents: 1600, bill: null }));
    list.push(monthly({ can_act: canAct, balance_cents: -800, credit_used_cents: 800 }));
    list.push(monthly({ can_act: canAct, state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: bill({ state: 'overdue' }) }));
    list.push(monthly({ can_act: canAct, unpaid_bill: bill({ period: '2026-10-01', state: 'overdue', due_on: '2026-11-15', pauses_on: '2026-11-30' }) }));
    list.push(block({ can_act: canAct, can_upload: false }), block({ can_act: canAct, state: 'low', can_upload: false }));
    list.push(monthly({ can_act: canAct, bill: bill({ paid_cents: 800 }) }), block({ can_act: canAct, bill: bill({ paid_cents: 800 }) }));
  }
  return list;
}

function everyMarkup() {
  const markups = [];
  for (const one of blocks()) {
    for (const name of billing.SLOTS) markups.push(billing.slotMarkup(name, one));
    const read = billing.readPage(billingPage({ billing: one, ledger: everyRow(), next: 'c1', bills: [bill(), bill({ period: '2026-10-01', state: 'paid', paid_cents: 1600 }), bill({ state: 'overdue' }), bill({ state: 'due' })], funds_requests: [request(), request({ answered: true })] }));
    markups.push(billing.viewMarkup(read), billing.viewMarkup(read, read.ledger, read.next, 'The server could not be reached. Check the connection and try again.'));
    if (one.method === 'prepaid') markups.push(billing.fundsMarkup(one, null));
    for (const method of ['prepaid', 'monthly']) markups.push(billing.methodConfirmText(one, method));
  }
  markups.push(billing.viewMarkup(billing.readPage(billingPage({ ledger: [] }))));
  for (const text of [billing.OFF_TEXT, billing.LOADING_TEXT, billing.UNREADABLE_TEXT, billing.OTHER_PRACTICE_TEXT]) markups.push(billing.messageMarkup(text, true));
  for (const status of [0, 400, 401, 403, 404, 409, 429, 500, 503]) markups.push(billing.answerText(status, null));
  // every sentence a toast or the dialog's status line shows (CB-r4-2-0)
  markups.push(billing.answerText(409, { error_code: 'client_outdated' }), billing.UNCONFIRMED_TEXT, billing.AMOUNT_HELP,
    billing.UNCONFIRMED_CHANGE_TEXT, billing.SENDING_TEXT,
    billing.SWITCH_STALE_TEXT, billing.ANSWERED_TEXT, `${billing.receivedText(request())} ${billing.NEW_REQUEST_TEXT}`);
  return markups;
}

// --- the contract ---------------------------------------------------------------------------------------------------

test('every sample carries exactly the keys the contract file gives its type', () => {
  const keys = type => Object.keys(type.keys).sort();
  assert.deepEqual(Object.keys(block()).sort(), keys(CONTRACT.types.billing_session));
  assert.deepEqual(Object.keys(monthly()).sort(), keys(CONTRACT.types.billing_session));
  assert.deepEqual(Object.keys(bill()).sort(), keys(CONTRACT.types.bill));
  assert.deepEqual(Object.keys(request()).sort(), keys(CONTRACT.types.funds_request));
  for (const one of everyRow()) assert.deepEqual(Object.keys(one).sort(), keys(CONTRACT.types.ledger_row));
  assert.deepEqual(Object.keys(row().document).sort(), keys(CONTRACT.types.ledger_document));
  assert.deepEqual(Object.keys(billingPage()).sort(), keys(CONTRACT.billing));
  assert.deepEqual(Object.keys(funds()).sort(), keys(CONTRACT.billing_funds_request));
  assert.deepEqual(Object.keys({ billing: block(), message: 'x' }).sort(), keys(CONTRACT.billing_method));
  assert.deepEqual(Object.keys(session()).sort(), keys(CONTRACT.session));
  assert.deepEqual(CONTRACT.session.keys.billing, { ref: 'billing_session', nullable: true });
  // the enumerations the script reads are the contract's own
  assert.deepEqual(CONTRACT.types.billing_session.keys.method.enum, ['prepaid', 'monthly']);
  assert.deepEqual(CONTRACT.types.billing_session.keys.state.enum, ['ok', 'low', 'paused']);
  assert.deepEqual(CONTRACT.types.billing_session.keys.paused.enum, ['funds', 'bill_overdue']);
  assert.deepEqual(CONTRACT.types.bill.keys.state.enum, ['open', 'due', 'overdue', 'paid']);
  assert.deepEqual(CONTRACT.billing_refused.keys.details.keys.billing.enum, ['funds', 'bill_overdue']);
});

// --- money as the page shows it -------------------------------------------------------------------------------------

test('money: zero, negative, $2,000.00, one cent and large figures format correctly', () => {
  const cases = [[0, '$0.00'], [-0, '$0.00'], [1, '$0.01'], [-1, '−$0.01'], [99, '$0.99'], [100, '$1.00'], [800, '$8.00'],
    [-800, '−$8.00'], [-2400, '−$24.00'], [100000, '$1,000.00'], [200000, '$2,000.00'], [123456789, '$1,234,567.89'],
    [-123456789, '−$1,234,567.89'], [Number.MAX_SAFE_INTEGER, '$90,071,992,547,409.91'], [Number.MIN_SAFE_INTEGER, '−$90,071,992,547,409.91']];
  for (const [cents, shown] of cases) assert.equal(billing.money(cents), shown, String(cents));
  assert.equal(billing.MINUS, '−');
});

test('money: a value that is not a whole number of cents is never shown as a figure', () => {
  for (const value of ['800', '8.00', 8.5, 0.1, NaN, Infinity, -Infinity, 2 ** 53, -(2 ** 53), null, undefined, true, [800], { cents: 800 }]) {
    assert.equal(billing.money(value), '', String(value));
    assert.equal(billing.signedMoney(value), '', String(value));
  }
});

test('a ledger amount reads with its sign, "none" for nothing, and "on the monthly bill" when it is on a bill', () => {
  assert.equal(billing.signedMoney(8000), '+$80.00');
  assert.equal(billing.signedMoney(-800), '−$8.00');
  assert.equal(billing.signedMoney(0), '');
  const charge = billing.ledgerRow(row());
  assert.match(charge, /<span class="billing-amount">−\$8\.00<\/span>/);
  assert.match(charge, /data-label="Balance after" class="billing-r">\$32\.00</);
  const payment = billing.ledgerRow(row({ amount_cents: 8000, document: null }));
  assert.match(payment, /<span class="billing-amount billing-plus">\+\$80\.00<\/span>/);
  const nothing = billing.ledgerRow(row({ kind: 'not_charged', amount_cents: 0, balance_after_cents: null }));
  assert.match(nothing, /<span class="billing-muted">none<\/span>/);
  assert.match(nothing, /data-label="Balance after" class="billing-r"><\/td>/);
  const onBill = billing.ledgerRow(row({ on_bill: true, bill_period: '2026-11-01', balance_after_cents: null }));
  assert.match(onBill, /−\$8\.00<\/span><span class="billing-sub">on the monthly bill<\/span>/);
  assert.doesNotMatch(billing.ledgerRow(row()), /on the monthly bill/);
  // an amount that is not a figure is left blank - never "none", never a number of the page's own
  const unreadable = billing.ledgerRow(row({ amount_cents: '-800', balance_after_cents: 1.5 }));
  assert.doesNotMatch(unreadable, /none|\$/);
});

test('the documents count, the days and the times read as the page writes them', () => {
  assert.deepEqual([0, 1, 2, 50].map(billing.documentsText), ['0 documents', '1 document', '2 documents', '50 documents']);
  for (const value of [-1, 1.5, '3', null]) assert.equal(billing.documentsText(value), '');
  assert.equal(billing.dayText('2026-12-15'), '15 December 2026');
  assert.equal(billing.monthText('2026-11-01'), 'November 2026');
  assert.equal(billing.whenText('2026-11-30T10:05:00Z'), '30 Nov 2026, 10:05 UTC');
  for (const value of ['2026-02-30', '2026-13-01', 'today', null]) assert.equal(billing.dayText(value), '');
  assert.equal(billing.whenText('not a time'), '');
});

// --- the server's figures and states, never the page's -------------------------------------------------------------

test('a block is read strictly: one that is not shaped as the contract gives draws no figure', () => {
  assert.equal(billing.readBlock(null), null);
  assert.equal(billing.readBlock(undefined), null);
  for (const good of [block(), monthly(), block({ bill: bill(), unpaid_bill: bill({ state: 'overdue' }), funds_request: request() })]) {
    assert.equal(billing.readBlock(good), good);
  }
  const broken = [
    'a block', [block()], block({ method: 'card' }), block({ state: 'warning' }), block({ paused: 'card' }),
    block({ price_cents: '800' }), block({ price_cents: 0 }), block({ balance_cents: 40.5 }), block({ held_cents: null }),
    block({ credit_limit_cents: undefined }), block({ credit_used_cents: '0' }), block({ available_cents: 4800.5 }),
    block({ documents_left: -1 }), block({ documents_left: '6' }), block({ can_upload: 'yes' }), block({ can_act: 1 }),
    block({ bill: { period: '2026-11-01' } }), block({ unpaid_bill: bill({ state: 'late' }) }),
    block({ funds_request: request({ answered: 'no' }) }), block({ bill: bill({ due_on: '15 December' }) }),
    // a prepaid practice is always shown what is available and how many documents it is: both are its figures
    block({ available_cents: null }), block({ documents_left: null }),
  ];
  for (const value of broken) {
    const read = billing.readBlock(value);
    assert.equal(read, billing.UNREADABLE, JSON.stringify(value));
    for (const name of billing.SLOTS) assert.doesNotMatch(billing.slotMarkup(name, read), /\$|document|paused/i, name);
  }
});

test('the page never computes a figure: available, documents left, balance, held and limit are the server\'s own', () => {
  // figures that do not add up (balance - held + limit is $17.00, not $9,999.99; $9,999.99 is 1,249 documents, not 7):
  // the page shows what the server says, and never a figure of its own
  const odd = block({ balance_cents: 100, held_cents: 0, credit_limit_cents: 1600, available_cents: 999999, documents_left: 7, credit_used_cents: 0 });
  const shown = [billing.slotMarkup('billingLine', odd), billing.slotMarkup('uploadPrice', odd), billing.prepaidSummary(odd)].join('\n');
  assert.match(shown, /\$9,999\.99/);
  assert.match(shown, /7 documents/);
  assert.match(billing.prepaidSummary(odd), /data-billing-figure="balance">\$1\.00</);
  assert.match(billing.prepaidSummary(odd), /data-billing-figure="held">\$0\.00</);
  assert.match(billing.prepaidSummary(odd), /data-billing-figure="limit">\$16\.00</);
  assert.doesNotMatch(shown, /\$17\.00|1,249|1249/);
  // a monthly bill's amount and documents are the bill's own, never price x documents - and never set beside today's
  // price, which need not be what its documents were charged at (CB-r1-0-2)
  const monthlyOdd = monthly({ bill: bill({ documents: 3, amount_cents: 1700 }) });
  assert.match(billing.monthlySummary(monthlyOdd), /data-billing-figure="bill">\$17\.00<\/b> <span class="billing-muted">3 documents<\/span>/);
  assert.doesNotMatch(billing.monthlySummary(monthlyOdd), /\$24\.00| at \$/);
  // the server's shapes: a price changed after three documents were charged at $8.00; a refund split on a bill part paid
  const repriced = billing.monthlySummary(monthly({ price_cents: 1000, bill: bill({ documents: 3, amount_cents: 2400 }) }));
  assert.match(repriced, /data-billing-figure="bill">\$24\.00<\/b> <span class="billing-muted">3 documents<\/span>/);
  assert.doesNotMatch(repriced, /\$10\.00|\$30\.00| at \$/);
  const split = billing.monthlySummary(monthly({ bill: bill({ documents: 1, amount_cents: 1200, paid_cents: 1200 }) }));
  assert.match(split, /data-billing-figure="bill">\$12\.00<\/b> <span class="billing-muted">1 document<\/span>/);
  assert.doesNotMatch(split, / at \$/);
});

test('the low and paused states follow the server\'s state key, never a page threshold', () => {
  // one document left, but the server says ok: no low notice, no warning colour
  const ok = block({ documents_left: 1, available_cents: 800, state: 'ok' });
  assert.equal(billing.noticesMarkup(ok), '');
  assert.doesNotMatch(billing.lineMarkup(ok), /billing-warn|billing-bad/);
  // forty documents left, and the server says low: the low notice, with its figure
  const low = block({ documents_left: 40, available_cents: 32000, state: 'low' });
  assert.match(billing.noticesMarkup(low), /data-billing-notice="low"><p><b>What is available is low: 40 documents left\.<\/b>/);
  assert.match(billing.lineMarkup(low), /class="billing-line billing-warn"/);
  // plenty available, and the server says paused for funds: paused
  const paused = block({ state: 'paused', paused: 'funds', available_cents: 5000, documents_left: 6, can_upload: false });
  assert.match(billing.noticesMarkup(paused), /data-billing-notice="paused"/);
  assert.match(billing.lineMarkup(paused), /class="billing-line billing-bad".*no upload possible/);
  assert.match(billing.priceMarkup(paused), /<b>Uploads are paused\.<\/b>/);
  // nothing available, and the server says ok: no pause is claimed
  const empty = block({ available_cents: 0, documents_left: 0, state: 'ok' });
  assert.doesNotMatch([billing.noticesMarkup(empty), billing.lineMarkup(empty), billing.priceMarkup(empty)].join(''), /paused|no upload possible|billing-bad/);
  // can_upload false while the server's state is ok: the price only, and no reason the page made up
  const notAdmitted = block({ can_upload: false });
  assert.equal(billing.priceMarkup(notAdmitted), '<p class="billing-price"><b>The price of this document is $8.00.</b></p>');
});

test('why uploads are paused follows the server\'s pause reason', () => {
  const funds = block({ state: 'paused', paused: 'funds', available_cents: 400, documents_left: 0, can_upload: false });
  const notice = billing.noticesMarkup(funds);
  // a funds pause: lane BC refuses the retry of an uncharged document uploaded on the prepaid balance only, and admits
  // a pay-as-you-go document's (its charge never touches the balance: BL S1) - so the head names only the first (CB-r3-2-1)
  assert.match(notice, /<b>Uploads are paused, and so are retries of documents uploaded on your prepaid balance and not yet charged\.<\/b> What is available is below the price of one document\./);
  assert.doesNotMatch(notice, /retries of documents not yet charged/);
  assert.equal(billing.PAUSED_HEAD_FUNDS, 'Uploads are paused, and so are retries of documents uploaded on your prepaid balance and not yet charged.');
  assert.match(billing.priceMarkup(funds), /What is available is <b class="billing-figure" data-billing-figure="available">\$4\.00<\/b>, and the price of one document is <b class="billing-figure" data-billing-figure="price">\$8\.00<\/b>\./);
  const bills = block({ state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: bill({ state: 'overdue' }) });
  assert.match(billing.noticesMarkup(bills), /A monthly bill is unpaid past its due date\. Uploads stay paused while any bill past its pause date is not paid in full\. The bill for November 2026, \$16\.00, was due on 15 December 2026\./);
  assert.doesNotMatch(billing.noticesMarkup(bills), /below the price/);
  // already paused: no pause still to come is named; overdue and not yet paused: the day it would pause
  assert.doesNotMatch(billing.noticesMarkup(bills), /If it is still not paid in full/);
  assert.match(billing.noticesMarkup(monthly({ unpaid_bill: bill({ state: 'overdue' }) })), /data-billing-notice="bill"><p>The bill for November 2026, \$16\.00, was due on 15 December 2026\. If it is still not paid in full on 30 December 2026 \(UTC\), uploads pause from that day while it is not\./);
  assert.match(billing.billsMarkup([bill({ state: 'overdue' })]), /Overdue: uploads pause from 30 December 2026 \(UTC\) while it is not paid in full/);
  assert.match(billing.priceMarkup(bills), /A monthly bill is unpaid past its due date/);
  assert.match(billing.lineMarkup(bills), /<b>Uploads paused<\/b>: a monthly bill is unpaid/);
  // the plan's R4-14 sentence heads a pause for an overdue bill (BC refuses an uncharged document's retry of either
  // method then) and one with no reason
  assert.equal(billing.PAUSED_HEAD, 'Uploads, and retries of documents not yet charged, are paused.');
  for (const one of [bills, monthly({ state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: bill({ state: 'overdue' }) })]) {
    assert.ok(billing.noticesMarkup(one).startsWith(`<div class="billing-notice billing-bad" data-billing-notice="paused"><p><b>${billing.PAUSED_HEAD}</b>`), JSON.stringify(one));
  }
  // paused with no reason given: the pause, and no reason the page made up
  const unexplained = block({ state: 'paused', paused: null, can_upload: false, available_cents: 0, documents_left: 0 });
  assert.equal(billing.noticesMarkup(unexplained), `<div class="billing-notice billing-bad" data-billing-notice="paused"><p><b>${billing.PAUSED_HEAD}</b></p></div>`);
  assert.equal(billing.priceMarkup(unexplained), '<div class="billing-notice billing-bad" data-billing-notice="paused"><p><b>Uploads are paused.</b></p></div>');
  // a bill the server calls paid is no unpaid bill
  assert.equal(billing.noticesMarkup(monthly({ unpaid_bill: bill({ state: 'paid', paid_cents: 1600 }) })), '');
});

test('a pause for an overdue bill promises no restart: another bill past its pause date, or too little available, keeps uploads paused', () => {
  // the server pauses for the oldest unpaid closed bill past its pause date before it reads what is available, and a
  // payment repays a balance below zero before any bill (R4-3; CB-r2-0-0, CB-r2-2-4, CB-r3-0-0): (a) a monthly practice
  // owing October and November, both past their pause dates, stays paused once October is paid; (b) a prepaid
  // practice, monthly until October, that owes October and has used all its credit stays paused once it pays
  // October's amount, which repays the balance below zero first
  const october = bill({ period: '2026-10-01', state: 'overdue', due_on: '2026-11-15', pauses_on: '2026-11-30' });
  const owing = [monthly({ bill: null, state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: october }),
    block({ balance_cents: -1600, held_cents: 0, credit_used_cents: 1600, available_cents: 0, documents_left: 0,
      state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: october })];
  for (const one of owing.flatMap(served => [served, { ...served, can_act: false }])) {
    const notices = billing.noticesMarkup(one);
    for (const markup of [notices, billing.priceMarkup(one)]) {
      assert.match(markup, /A monthly bill is unpaid past its due date\. Uploads stay paused while any bill past its pause date is not paid in full\./);
      assert.doesNotMatch(markup, /start again|until CPT Studio records|once CPT Studio records/);
    }
    assert.match(notices, /The bill for October 2026, \$16\.00, was due on 15 November 2026\./);
  }
  // the bills table, and every sentence the page draws: no bill's payment is said to end a pause
  assert.match(billing.billsMarkup([bill({ state: 'overdue' }), october]), /One still not paid in full on its pause date keeps uploads paused while it is not\./);
  assert.deepEqual(everyMarkup().filter(markup => /start again|until CPT Studio records/.test(markup)), []);
});

test('a payment repays a balance below zero first, then any monthly bill still owed, and an unpaid bill shows while uploads are paused for funds', () => {
  // lane BC's record_payment repays a balance below zero first, then the bills still owed, oldest first, then the
  // balance (R4-3; CB-r3-0-0, CB-r3-2-0): a prepaid practice that switched from monthly is paused for funds and still
  // owes November's bill
  const owing = block({ balance_cents: -1600, held_cents: 0, credit_used_cents: 1600, available_cents: 0, documents_left: 0,
    state: 'paused', paused: 'funds', can_upload: false, unpaid_bill: bill({ state: 'due' }) });
  const notices = billing.noticesMarkup(owing);
  assert.match(notices, /data-billing-notice="paused"/);
  assert.match(notices, /data-billing-notice="bill"><p>The bill for November 2026 is \$16\.00, due on 15 December 2026\.<\/p>/);
  // paused for the bill itself: the paused notice names it, once
  const overdue = monthly({ state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: bill({ state: 'overdue' }) });
  assert.equal((billing.noticesMarkup(overdue).match(/The bill for November 2026/g) || []).length, 1);
  // no sentence says a payment goes to a bill still owed before it repays a balance below zero
  const view = billing.viewMarkup(billing.readPage(billingPage({ billing: { ...owing, funds_request: request() } })));
  const all = [notices, view, billing.fundsMarkup(owing, null)].join('\n');
  assert.doesNotMatch(all, BILLS_FIRST);
  for (const sentence of [`Your next payment ${REPAY}`,
    'Your next payment first repays what your balance is below zero, then any monthly bill still owed.',
    `Each payment CPT Studio records ${REPAY} Each document takes its price from the balance.`,
    `Each payment it records ${REPAY}`,
    'It sends your practice the payment details. Each payment it records shows in Account activity.']) assert.ok(all.includes(sentence), sentence);
});

test('a balance below zero is repaid before any bill still owed, in every place that says where a payment goes', () => {
  // the blocks lane BC serves (its PaymentOrderTests; CB-r3-0-0, CB-r3-2-0): a monthly practice $16.00 below zero that
  // owes November's $8.00 bill (2 December); a prepaid one $8.00 below zero, paused for an overdue $16.00 bill (31
  // December); a prepaid one whose credit in use counts a hold ($8.00 below zero, $8.00 held), whose payment repays only
  // the $8.00 below zero first. A practice that paid only the bill's amount, as a bills-first sentence told it, stayed paused
  const shapes = [
    monthly({ balance_cents: -1600, credit_used_cents: 1600, bill: bill({ period: '2026-12-01', documents: 0, amount_cents: 0,
      due_on: '2027-01-15', pauses_on: '2027-01-30' }), unpaid_bill: bill({ documents: 1, amount_cents: 800, state: 'due' }) }),
    block({ balance_cents: -800, held_cents: 0, credit_used_cents: 800, available_cents: 800, documents_left: 1, state: 'paused',
      paused: 'bill_overdue', can_upload: false, unpaid_bill: bill({ state: 'overdue' }) }),
    block({ balance_cents: -800, held_cents: 800, credit_used_cents: 1600, available_cents: 0, documents_left: 0, state: 'paused',
      paused: 'funds', can_upload: false, unpaid_bill: bill({ state: 'due' }) }),
  ];
  for (const one of shapes) {
    const name = JSON.stringify(one);
    const notices = billing.noticesMarkup(one);
    const all = [notices, billing.viewMarkup(billing.readPage(billingPage({ billing: one }))), billing.fundsMarkup(one, null)].join('\n');
    assert.doesNotMatch(all, BILLS_FIRST, name);
    const inUse = notices.indexOf('data-billing-notice="in-use"');
    assert.ok(inUse >= 0 && notices.slice(inUse).includes(`Your next payment ${REPAY}</p>`), notices);
    assert.ok(billing.methodsMarkup(one).includes(`Each payment CPT Studio records ${REPAY}`), name);
    assert.ok(billing.fundsMarkup(one, null).includes(`Each payment it records ${REPAY}`), name);
  }
  // no sentence of the whole matrix sends a payment to a bill first
  assert.deepEqual(everyMarkup().filter(markup => BILLS_FIRST.test(markup)), []);
});

test('an unpaid closed bill names its pause day while uploads are not paused, in words true before and after its due day', () => {
  // the server's closed bill is "due" until its pause day and "overdue" from that day, when uploads pause (CB-r1-0-1,
  // CB-r1-2-1): on 20 December a monthly practice's November bill is due and uploads are not paused, so the page never
  // compares days - its words hold before the due day and after it
  const served = monthly({ bill: bill({ period: '2026-12-01', documents: 0, amount_cents: 0, due_on: '2027-01-15', pauses_on: '2027-01-30' }),
    unpaid_bill: bill({ state: 'due' }) });
  const notices = billing.noticesMarkup(served);
  assert.match(notices, /<div class="billing-notice billing-warn" data-billing-notice="bill"><p>The bill for November 2026 is \$16\.00, due on 15 December 2026\. If it is still not paid in full on 30 December 2026 \(UTC\), uploads pause from that day while it is not\.<\/p>/);
  assert.doesNotMatch(notices, /is due on 15 December 2026/, 'a day that may be past is never "is due on"');
  assert.match(billing.billsMarkup([bill({ state: 'due' })]), /<td data-label="State">Due: uploads pause from 30 December 2026 \(UTC\) if it is still not paid in full<\/td>/);
  // part paid: what is paid, then the pause day
  assert.match(billing.noticesMarkup(monthly({ unpaid_bill: bill({ state: 'due', paid_cents: 800 }) })),
    /due on 15 December 2026\. \$8\.00 of it is paid\. If it is still not paid in full on 30 December 2026 \(UTC\), uploads pause/);
  // a prepaid practice's leftover bill (it switched from monthly): closed, and while its month still runs
  assert.match(billing.noticesMarkup(block({ unpaid_bill: bill({ state: 'due' }) })), /The bill for November 2026 is \$16\.00, due on 15 December 2026\. If it is still not paid in full on 30 December 2026 \(UTC\), uploads pause/);
  assert.match(billing.prepaidSummary(block({ bill: bill() })), />On your monthly bill: \$16\.00, 2 documents, due on 15 December 2026\. If it is still not paid in full on 30 December 2026 \(UTC\), uploads pause from that day while it is not\.<\/p>/);
  // once uploads are paused for the bill, no pause still to come is named
  const overdue = monthly({ state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: bill({ state: 'overdue' }) });
  assert.doesNotMatch(billing.noticesMarkup(overdue), /If it is still not paid in full/);
  // the pause day names its zone wherever it is drawn: the server pauses from its first moment, 00:00 UTC, which in
  // the US is the evening before - a practice told "from 30 December" was refused on the 29th (CB-r4-0-2)
  const places = [notices, billing.billsMarkup([bill({ state: 'due' }), bill({ state: 'overdue' })]),
    billing.prepaidSummary(block({ bill: bill() })), billing.monthlySummary(monthly())];
  for (const drawn of places) {
    assert.match(drawn, /30 December 2026 \(UTC\)/);
    assert.doesNotMatch(drawn, /30 December 2026(?! \(UTC\))/, drawn);
  }
  // a due day carries no server moment: it names none
  assert.doesNotMatch(places.join(''), /15 December 2026 \(UTC\)/);
});

test('"Using credit: $X of $Y" shows while the server\'s credit in use is above zero, never capped at the limit', () => {
  const lowered = block({ credit_limit_cents: 0, credit_used_cents: 800, balance_cents: 0, held_cents: 800, available_cents: -800, documents_left: 0, state: 'paused', paused: 'funds', can_upload: false });
  for (const markup of [billing.noticesMarkup(lowered), billing.prepaidSummary(lowered), billing.priceMarkup(lowered)]) assert.match(markup, /Using credit: \$8\.00 of \$0\.00\./);
  // the upload line while uploads are paused for funds names it with the figures it gives (CB-r1-0-3)
  assert.match(billing.priceMarkup(lowered), /the price of one document is <b class="billing-figure" data-billing-figure="price">\$8\.00<\/b>\. <span data-billing-figure="in-use">Using credit: \$8\.00 of \$0\.00\.<\/span> Add funds in Billing first\./);
  assert.match(billing.priceMarkup({ ...lowered, can_act: false }), /<span data-billing-figure="in-use">Using credit: \$8\.00 of \$0\.00\.<\/span> /);
  const over = block({ credit_limit_cents: 1600, credit_used_cents: 2400 });
  assert.match(billing.prepaidSummary(over), /Using credit: \$24\.00 of \$16\.00\./);
  assert.match(billing.priceMarkup(block({ credit_used_cents: 400 })), /Using credit: \$4\.00 of \$16\.00\./);
  for (const used of [0, -100]) {
    const none = block({ credit_used_cents: used });
    assert.doesNotMatch([billing.noticesMarkup(none), billing.prepaidSummary(none), billing.priceMarkup(none)].join(''), /Using credit/);
  }
});

test('a monthly practice is never shown a credit limit: a balance below zero is named without one', () => {
  // lane BC serves the tier's limit and the credit in use for every method, and a practice that used $8.00 of credit
  // before it switched to pay as you go keeps a balance of -$8.00; CONTRACT P2 says of monthly "No credit limit
  // applies" (CB-r2-2-5): the Overview and the Billing view name the balance, never "Using credit: $8.00 of $16.00"
  const owing = monthly({ balance_cents: -800, credit_limit_cents: 1600, credit_used_cents: 800, bill: bill({ documents: 0, amount_cents: 0 }) });
  for (const one of [owing, { ...owing, credit_limit_cents: 0 }, { ...owing, bill: bill({ documents: 1, amount_cents: 800 }) }]) {
    for (const markup of [billing.slotMarkup('overviewBilling', one), billing.viewMarkup(billing.readPage(billingPage({ billing: one })))]) {
      assert.doesNotMatch(markup, /Using credit|credit limit/);
      assert.match(markup, /data-billing-notice="in-use"><p>Your balance is <b class="billing-figure" data-billing-figure="balance">−\$8\.00<\/b>\. Your next payment first repays what your balance is below zero, then any monthly bill still owed, and the rest goes to your balance\.<\/p>/);
    }
  }
  // only a prepaid-era upload still held (balance $0): nothing is owed, nothing is said
  assert.doesNotMatch(billing.noticesMarkup({ ...owing, balance_cents: 0, held_cents: 800 }), /Using credit|Your balance is/);
  // a prepaid practice keeps "Using credit: $X of $Y", in the Overview and the Billing view
  const prepaid = block({ balance_cents: -800, held_cents: 0, credit_used_cents: 800, available_cents: 800, documents_left: 1, state: 'low' });
  for (const markup of [billing.noticesMarkup(prepaid), billing.viewMarkup(billing.readPage(billingPage({ billing: prepaid })))]) {
    assert.match(markup, /Using credit: \$8\.00 of \$16\.00\./);
  }
});

test('the credit limit\'s rule holds whoever set the limit: the server does not say whether it is its own', () => {
  // CPT Studio may set a practice's own limit (R4-3), and then payments no longer move it; the block serves only the
  // limit in force (CB-r1-2-5): an own $0 after $400 paid, a raised $1,000, and the tier's own figure read alike
  const sentence = 'Your credit limit grows with what your practice has paid in total, unless CPT Studio sets a limit of its own for your practice.';
  for (const one of [block({ balance_cents: 40000, held_cents: 0, credit_limit_cents: 0, available_cents: 40000, documents_left: 50 }),
    block({ credit_limit_cents: 100000, available_cents: 104000, documents_left: 130 }), block()]) {
    const summary = billing.prepaidSummary(one);
    assert.ok(summary.includes(sentence), summary);
    assert.doesNotMatch(summary, /has paid in total\.<\/p>/);
  }
});

test('the balance is said to go below zero only while the served credit limit is above $0', () => {
  // an upload or a restart is admitted while balance - held + limit covers the price (CONTRACT P2): under an operator's
  // own $0 limit (R4-3 "to $0") no document admitted under it takes the balance below zero, so the page never says it
  // may - the limit set first, or lowered below the credit in use (CB-r2-2-0); a limit above $0, even below the price,
  // keeps the sentence, and the rest of the paragraph stays either way
  const sentence = 'Your balance may go below zero, down to your credit limit, so your work is not stopped mid-way.';
  const grows = 'Your credit limit grows with what your practice has paid in total, unless CPT Studio sets a limit of its own for your practice.';
  const zero = block({ held_cents: 0, credit_limit_cents: 0, available_cents: 4000, documents_left: 5 });
  const lowered = block({ balance_cents: -800, held_cents: 0, credit_limit_cents: 0, credit_used_cents: 800, available_cents: -800,
    documents_left: 0, state: 'paused', paused: 'funds', can_upload: false });
  for (const one of [zero, lowered]) {
    const view = billing.viewMarkup(billing.readPage(billingPage({ billing: one })));
    assert.ok(!view.includes(sentence), view);
    assert.ok(view.includes(grows), view);
    assert.ok(view.includes('<p class="billing-small">Your next payment first repays what your balance is below zero, then any monthly bill still owed.'), view);
  }
  assert.match(billing.prepaidSummary(lowered), /Using credit: \$8\.00 of \$0\.00\./);
  for (const one of [block(), block({ balance_cents: 400, held_cents: 0, credit_limit_cents: 400, available_cents: 800, documents_left: 1, state: 'low' })]) {
    assert.ok(billing.prepaidSummary(one).includes(`<p class="billing-small">${sentence} Your next payment`), billing.prepaidSummary(one));
  }
});

test('the sidebar line says what the server says: available and documents, pay as you go, or paused', () => {
  assert.equal(billing.lineMarkup(block()), '<a class="billing-line" href="#billing" data-billing-state="ok"><b class="billing-figure" data-billing-figure="available">$48.00</b> available, 6 documents</a>');
  assert.equal(billing.lineMarkup(monthly()), '<a class="billing-line" href="#billing" data-billing-state="ok">Pay as you go, <b class="billing-figure" data-billing-figure="price">$8.00</b> a document</a>');
  assert.match(billing.lineMarkup(block({ available_cents: -400, documents_left: 0, state: 'paused', paused: 'funds', can_upload: false })), />−\$4\.00<\/b> available, no upload possible</);
});

test('under the installer\'s "record" billing the figures read paused while uploads are admitted: no place says paused', () => {
  // "record" writes every row and refuses nothing: the server's state reads paused while can_upload says an upload is
  // admitted (CB-r1-0-4, CB-r1-2-2). A pause is drawn only while the server's can_upload is false
  const textOf = markup => markup.replace(/<[^>]*>/g, ' ');
  // a new practice that used its $16.00 limit on two documents, as the server serves it under record
  const funds = block({ state: 'paused', paused: 'funds', balance_cents: -1600, held_cents: 0, credit_used_cents: 1600, available_cents: 0, documents_left: 0, can_upload: true });
  const bills = monthly({ state: 'paused', paused: 'bill_overdue', can_upload: true,
    unpaid_bill: bill({ period: '2026-09-01', documents: 1, amount_cents: 800, state: 'overdue', due_on: '2026-10-15', pauses_on: '2026-10-30' }) });
  for (const canAct of [true, false]) {
    for (const one of [{ ...funds, can_act: canAct }, { ...bills, can_act: canAct }]) {
      const drawn = billing.SLOTS.map(name => billing.slotMarkup(name, one)).join('\n');
      assert.doesNotMatch(textOf(drawn), /paused|no upload possible|Add funds in Billing first|If it is still not paid in full/i, JSON.stringify(one));
      assert.doesNotMatch(drawn, /billing-bad/, JSON.stringify(one));
    }
  }
  assert.equal(billing.lineMarkup(funds), '<a class="billing-line billing-warn" href="#billing" data-billing-state="paused"><b class="billing-figure" data-billing-figure="available">$0.00</b> available, 0 documents</a>');
  assert.match(billing.priceMarkup(funds), /^<p class="billing-price"><b>The price of this document is \$8\.00\.<\/b> It is held when you upload, .* Available: <b class="billing-figure" data-billing-figure="available">\$0\.00<\/b>, not enough for one document\. <span data-billing-figure="in-use">Using credit: \$16\.00 of \$16\.00\.<\/span><\/p>$/);
  assert.equal(billing.noticesMarkup(bills), '<div class="billing-notice billing-warn" data-billing-notice="bill"><p>The bill for September 2026, $8.00, was due on 15 October 2026.</p></div>');
  // the same figures with can_upload false (as "enforce" serves them) draw every pause
  const refusedFunds = { ...funds, can_upload: false };
  assert.match(billing.lineMarkup(refusedFunds), /billing-line billing-bad.*no upload possible/);
  assert.match(billing.noticesMarkup(refusedFunds), /data-billing-notice="paused"/);
  assert.match(billing.priceMarkup(refusedFunds), /<b>Uploads are paused\.<\/b>/);
  const refusedBills = { ...bills, can_upload: false };
  assert.match(billing.lineMarkup(refusedBills), /<b>Uploads paused<\/b>: a monthly bill is unpaid/);
  assert.match(billing.noticesMarkup(refusedBills), /data-billing-notice="paused".*The bill for September 2026, \$8\.00, was due on 15 October 2026\./);
});

test('under "record" a block the server calls paused never draws less of a warning than a low one', () => {
  // the server's state goes from low to paused as the figures fall below one document, and under "record" uploads go on
  // (can_upload true): the warning stays, worded without "paused" (CB-r2-0-1). An own $0 limit, the same practice once
  // its last two documents are charged, and the $16.00 tier's credit used up
  const low = block({ balance_cents: 1600, held_cents: 0, credit_limit_cents: 0, available_cents: 1600, documents_left: 2, state: 'low' });
  const spent = block({ balance_cents: 0, held_cents: 0, credit_limit_cents: 0, available_cents: 0, documents_left: 0, state: 'paused', paused: 'funds', can_upload: true });
  const onCredit = block({ balance_cents: -1600, held_cents: 0, credit_used_cents: 1600, available_cents: 0, documents_left: 0, state: 'paused', paused: 'funds', can_upload: true });
  for (const canAct of [true, false]) {
    for (const one of [{ ...spent, can_act: canAct }, { ...onCredit, can_act: canAct }]) {
      const name = JSON.stringify(one);
      assert.ok(billing.lineMarkup(one).startsWith('<a class="billing-line billing-warn"'), name);
      const notices = billing.noticesMarkup(one);
      assert.ok(notices.startsWith('<div class="billing-notice billing-warn" data-billing-notice="low"><p><b>What is available is below the price of one document.</b> '), notices);
      assert.ok(notices.includes(canAct ? '<a href="#billing" data-billing-act="add-funds">Add funds</a>' : billing.escapeHtml(billing.ASK_FUNDS)), notices);
      for (const slot of billing.SLOTS) {
        const drawn = billing.slotMarkup(slot, one);
        if (billing.slotMarkup(slot, { ...low, can_act: canAct }).includes('billing-warn')) assert.ok(drawn.includes('billing-warn'), `${slot}: ${drawn}`);
        assert.doesNotMatch(drawn.replace(/<[^>]*>/g, ' '), /paused|no upload possible/i, `${slot}: ${drawn}`);
        assert.doesNotMatch(drawn, /billing-bad/, `${slot}: ${drawn}`);
      }
    }
  }
  // refused (as "enforce" serves it) it is the pause in the bad tone; the server's ok is no warning at all
  assert.match(billing.lineMarkup({ ...spent, can_upload: false }), /^<a class="billing-line billing-bad"/);
  assert.equal(billing.noticesMarkup({ ...spent, state: 'ok', paused: null }), '');
});

test('the upload price line names the price, how it is paid, and the server\'s figures', () => {
  assert.equal(billing.priceMarkup(block()), '<p class="billing-price"><b>The price of this document is $8.00.</b> It is held when you upload, taken the first time one of its coding reviews finishes, and released if a review cannot finish. Available: <b class="billing-figure" data-billing-figure="available">$48.00</b>, enough for 6 documents.</p>');
  assert.equal(billing.priceMarkup(monthly()), "<p class=\"billing-price\"><b>The price of this document is $8.00.</b> It is added to your monthly bill the first time one of its coding reviews finishes.</p>");
  // the charge goes on the bill of the UTC month its review finishes in - or of the month it is settled in, once that
  // bill has closed (CB-r2-2-1): an upload on 30 November whose review finishes on 1 December is on December's bill, so
  // the line names no month
  for (const one of [monthly(), monthly({ balance_cents: 1600 })]) assert.doesNotMatch(billing.priceMarkup(one), /this month/);
  // a balance above zero: one rule, never "It is added to your monthly bill" beside a balance that covers the price,
  // which BC's settle then takes from the balance (CB-r4-2-2)
  assert.equal(billing.priceMarkup(monthly({ balance_cents: 1600 })), '<p class="billing-price"><b>The price of this document is $8.00.</b> The first time one of its coding reviews finishes, it is taken from your balance of <b class="billing-figure" data-billing-figure="balance">$16.00</b> when that covers the price, and otherwise added to your monthly bill.</p>');
  for (const balance of [1, 800, 1600]) assert.doesNotMatch(billing.priceMarkup(monthly({ balance_cents: balance })), /It is added to your monthly bill/);
  assert.match(billing.priceMarkup(block({ documents_left: 0, available_cents: 0, state: 'ok' })), /not enough for one document/);
  // the owner is told to add funds, anyone else to ask an owner; neither line is a link inside the upload dialog
  const paused = { state: 'paused', paused: 'funds', available_cents: 0, documents_left: 0, can_upload: false };
  assert.match(billing.priceMarkup(block({ ...paused, can_act: true })), /Add funds in Billing first\./);
  assert.match(billing.priceMarkup(block({ ...paused, can_act: false })), /Only your practice&#x27;s owners can add funds, and not while the practice is closed\./);
  assert.doesNotMatch(billing.priceMarkup(block({ ...paused, can_act: true })), /<a /);
});

// --- who acts -------------------------------------------------------------------------------------------------------

test('owners act and everyone else reads: the server\'s can_act decides, never the page\'s role', () => {
  const read = can => billing.viewMarkup(billing.readPage(billingPage({ billing: block({ can_act: can }) })));
  const owner = read(true);
  assert.match(owner, /data-billing-act="add-funds">Add funds<\/button>/);
  assert.match(owner, /data-billing-act="method" data-method="monthly">Switch to this<\/button>/);
  assert.doesNotMatch(owner, /data-billing-notice="read-only"/);
  const reader = read(false);
  assert.doesNotMatch(reader, /data-billing-act="add-funds"|data-billing-act="method"/);
  assert.match(reader, /data-billing-notice="read-only"><p>Only your practice&#x27;s owners can add funds or change the method, and not while the practice is closed\. You can read everything here\.<\/p>/);
  // a monthly practice's owner switches but adds no funds (the server refuses a request for one: J4)
  // a monthly practice's reader: no owner can add funds there (J4 answers 409), so the notice names only the method
  // (CB-r3-1-5); the prepaid reader keeps the design's sentence
  for (const one of [monthly({ can_act: false }), monthly({ can_act: false, state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: bill({ state: 'overdue' }) })]) {
    const readOnly = /data-billing-notice="read-only"><p>([^<]*)<\/p>/.exec(billing.viewMarkup(billing.readPage(billingPage({ billing: one }))));
    assert.equal(readOnly?.[1], billing.escapeHtml(billing.READ_ONLY_MONTHLY), JSON.stringify(one));
    assert.doesNotMatch(readOnly[1], /add funds/i);
  }
  assert.equal(billing.READ_ONLY_MONTHLY, "Only your practice's owners can change how it pays, and not while the practice is closed. You can read everything here.");
  const monthlyOwner = billing.viewMarkup(billing.readPage(billingPage({ billing: monthly() })));
  assert.doesNotMatch(monthlyOwner, /data-billing-act="add-funds"/);
  assert.match(monthlyOwner, /data-method="prepaid">Switch to this/);
  // the low notice's fix: the owner's link, or the sentence to everyone else
  assert.match(billing.noticesMarkup(block({ state: 'low', documents_left: 2 })), /<a href="#billing" data-billing-act="add-funds">Add funds<\/a>/);
  assert.match(billing.noticesMarkup(block({ state: 'low', documents_left: 2, can_act: false })), /Only your practice&#x27;s owners can add funds, and not while the practice is closed\./);
  assert.match(billing.noticesMarkup(monthly({ state: 'low', documents_left: 2 })), /Only your practice&#x27;s owners can add funds, and not while the practice is closed\./);
});

test('a closed practice\'s owner is told nothing only an open practice\'s owner could do, and sees no upload count', () => {
  // the server's can_act is false for every member of a closed practice, its owners too, and its can_upload false
  // (CB-r1-0-6, CB-r1-2-3): the words for a member who cannot act hold whether the role or the closing is why
  const closed = { can_act: false, can_upload: false };
  const low = block({ ...closed, state: 'low', available_cents: 1600, documents_left: 2 });
  const funds = block({ ...closed, state: 'paused', paused: 'funds', available_cents: 0, documents_left: 0 });
  const bills = monthly({ ...closed, state: 'paused', paused: 'bill_overdue', unpaid_bill: bill({ state: 'overdue' }) });
  const drawn = [low, funds, bills].flatMap(one => [...billing.SLOTS.map(name => billing.slotMarkup(name, one)),
    billing.viewMarkup(billing.readPage(billingPage({ billing: one })))]).join('\n');
  assert.doesNotMatch(drawn, /Ask one of your practice&#x27;s owners to add funds|change the method\. You can read|owners about the bill\./);
  assert.match(drawn, /Only your practice&#x27;s owners can add funds or change the method, and not while the practice is closed\. You can read everything here\./);
  assert.match(drawn, /What is available is low\.<\/b> Only your practice&#x27;s owners can add funds, and not while the practice is closed\./);
  assert.match(drawn, /Ask one of your practice&#x27;s owners about the bill, unless the practice is closed\./);
  // the sidebar draws no count of documents while the server would admit no upload; an open practice's reader sees it
  assert.equal(billing.lineMarkup(block({ ...closed, available_cents: 1600, documents_left: 2 })), '<a class="billing-line" href="#billing" data-billing-state="ok"><b class="billing-figure" data-billing-figure="available">$16.00</b> available, no upload possible</a>');
  assert.match(billing.lineMarkup(block({ can_act: false })), /available, 6 documents<\/a>$/);
  // nor does any other place (CB-r2-0-3): the Billing view's summary and the low notice, for a closed practice and for a
  // pause for an overdue bill under "enforce"; under "record" (uploads admitted) the count stays, as in the sidebar
  const overdue = block({ state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: bill({ period: '2026-10-01', state: 'overdue', due_on: '2026-11-15', pauses_on: '2026-11-30' }) });
  for (const one of [block({ ...closed }), overdue, low]) {
    const shown = [billing.prepaidSummary(one), billing.noticesMarkup(one), billing.viewMarkup(billing.readPage(billingPage({ billing: one })))].join('\n');
    assert.doesNotMatch(shown, /enough for \d+ documents?|low: \d+ documents? left/, JSON.stringify(one));
  }
  assert.match(billing.prepaidSummary(block({ ...closed })), /\$48\.00<\/b> <span class="billing-muted">no upload possible<\/span>/);
  assert.match(billing.prepaidSummary(overdue), /\$48\.00<\/b> <span class="billing-muted">no upload possible<\/span>/);
  assert.match(billing.prepaidSummary(block({ ...closed, available_cents: 0, documents_left: 0 })), /not enough for one document/);
  assert.match(billing.prepaidSummary(block({ ...overdue, can_upload: true })), /enough for 6 documents/);
  assert.match(billing.noticesMarkup(block({ state: 'low', available_cents: 1600, documents_left: 2 })), /What is available is low: 2 documents left\./);
});

test('a session whose role is owner but whose block says can_act false acts on nothing', async () => {
  const ui = harness({ start: session(block({ can_act: false }), { role: 'owner', can_manage_team: true }) });
  ui.instance.start();
  assert.equal(ui.instance.openFunds(), false);
  assert.equal(ui.appended.length, 0);
  await ui.instance.switchMethod('monthly', fakeElement());
  await ui.instance.submitFunds(fakeForm());
  assert.deepEqual([ui.calls.length, ui.confirms.length], [0, 0]);
  // and a viewer's session whose block says can_act true: the server's word stands
  const viewer = harness({ start: session(block({ can_act: true }), { role: 'viewer', can_review: false }) });
  viewer.instance.start();
  assert.equal(viewer.instance.openFunds(), true);
});

// --- adding funds ---------------------------------------------------------------------------------------------------

test('the four amounts are whole documents at the server\'s price, ten chosen first', () => {
  assert.deepEqual(billing.fundsChoices(800), [{ documents: 5, cents: 4000 }, { documents: 10, cents: 8000 }, { documents: 25, cents: 20000 }, { documents: 50, cents: 40000 }]);
  assert.deepEqual(billing.fundsChoices(1000).map(choice => choice.cents), [5000, 10000, 25000, 50000]);
  assert.deepEqual(billing.fundsChoices('800'), []);
  const markup = billing.fundsMarkup(block(), null);
  assert.deepEqual([...markup.matchAll(/value="(\d+)"( checked)?/g)].map(match => [match[1], Boolean(match[2])]),
    [['4000', false], ['8000', true], ['20000', false], ['40000', false]]);
  assert.match(markup, /<b>\$40\.00<\/b><small>5 documents<\/small>/);
  assert.match(markup, /<p class="billing-kicker">Prepaid balance, \$8\.00 per document<\/p>/);
  assert.match(markup, /placeholder="A multiple of \$8\.00"/);
  assert.match(billing.fundsMarkup(block({ price_cents: 1000 }), null), /value="10000" checked/);
  assert.match(billing.fundsMarkup(block(), 20000), /value="20000" checked/);
  assert.doesNotMatch(billing.fundsMarkup(block(), 20000), /value="8000" checked/);
});

test('an amount typed in dollars is read as cents, and anything else is not an amount', () => {
  const cases = [['80', 8000], ['$80', 8000], [' 80 ', 8000], ['80.5', 8050], ['80.05', 8005], ['1,000', 100000], ['$2,000.00', 200000], ['0', 0], ['8', 800],
    ['1,800', 180000], ['1,234.5', 123450], ['1,000,000', 100000000]];
  for (const [typed, cents] of cases) assert.equal(billing.parseDollars(typed), cents, typed);
  // a comma with no digit before it is no separator (CB-r5-1-2): ',800' was read as $800.00, a dropped digit of '1,800'
  for (const typed of ['', 'eighty', '-8', '8.123', '1e3', '0x50', '80$', '1,00', '12345678', '8.', ',800', '$,800', ' ,800', ',800.00', ',008']) {
    assert.equal(billing.parseDollars(typed), null, typed);
  }
});

test('a double click starts one request, and the request carries a fresh version-4 client key', async () => {
  let release;
  const ui = harness({ answers: [{ status: 201, body: funds(), wait: new Promise(resolve => { release = resolve; }) }, { status: 200, body: billingPage() }] });
  ui.instance.start();
  ui.instance.openFunds();
  const form = fakeForm();
  const first = ui.instance.submitFunds(form);
  const second = ui.instance.submitFunds(form);
  await settle();
  assert.equal(ui.calls.length, 1, 'the second click started nothing');
  assert.equal(form.parts['button[type="submit"]'].disabled, true);
  release();
  await Promise.all([first, second]);
  await settle();
  const post = ui.calls[0];
  assert.deepEqual([post.url, post.options.method], [billing.FUNDS_URL, 'POST']);
  assert.deepEqual(Object.keys(post.options.json), ['amount_cents', 'client_key']);
  assert.equal(post.options.json.amount_cents, 8000);
  assert.match(post.options.json.client_key, UUID);
});

test('one double click on Send is one request, whatever the answer to its first click leaves open', async () => {
  // a click as a browser makes it: none on a disabled button; one the page does not cancel submits the funds form. The
  // second click of one gesture (event.detail 2) sends nothing, so an answer that ends a kept key and leaves the dialog
  // open - a request already answered, or BS's 409 for a key of another practice while the re-read that learns the move
  // is in flight - is never followed by a new request from the same double click (CB-r4-1-1)
  const press = (ui, form, detail) => {
    const button = form.parts['button[type="submit"]'];
    if (button.disabled) return 'disabled';
    const closest = selector => (selector === '[data-billing-form="funds"]' ? form : /\[type="submit"\]$/.test(selector) ? button : null);
    const click = { detail, target: { closest }, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
    ui.pageListeners.click.forEach(fn => fn(click));
    if (click.defaultPrevented) return 'cancelled';
    const submit = { target: form, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
    ui.pageListeners.submit.forEach(fn => fn(submit));
    return 'submitted';
  };
  const posts = ui => ui.calls.filter(call => call.url === billing.FUNDS_URL).map(call => call.options.json.client_key);
  // (b) the kept key reaches a request CPT Studio has since recorded a payment for
  const answered = harness({ answers: [{ offline: true }, { status: 200, body: funds({ funds_request: request({ answered: true }) }) },
    { status: 201, body: funds({ funds_request: request({ id: 'f1000000-0000-4000-8000-000000000002' }) }) }] });
  answered.instance.start();
  answered.instance.openFunds();
  const form = fakeForm();
  assert.equal(press(answered, form, 1), 'submitted');  // its answer lost: the key is kept
  await settle();
  assert.equal(press(answered, form, 1), 'submitted');  // the double click's first click: the kept key
  await settle();
  assert.equal(form.parts['.billing-error'].textContent, billing.ANSWERED_TEXT);
  assert.equal(press(answered, form, 2), 'cancelled');  // its second click
  await settle();
  assert.deepEqual([posts(answered).length, posts(answered)[1]], [2, posts(answered)[0]]);
  assert.equal(answered.appended[0].open, true);
  assert.deepEqual(answered.toasts, []);
  // a click of a gesture of its own is the next Send: a new request (C17)
  assert.equal(press(answered, form, 1), 'submitted');
  await settle();
  assert.equal(posts(answered).length, 3);
  assert.notEqual(posts(answered)[2], posts(answered)[0]);
  // (a) BS's 409 for the kept key (the member's access moved), the re-read still in flight at the second click
  let release;
  const moved = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { offline: true },
    { status: 409, body: { error: 'That request was made for another practice. Reload the page and try again.', details: {} } },
    { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }), wait: new Promise(resolve => { release = resolve; }) }] });
  moved.instance.start();
  await moved.views.get('billing').render(moved.viewPlace);
  moved.instance.openFunds();
  const form2 = fakeForm();
  assert.equal(press(moved, form2, 1), 'submitted');  // its answer lost
  await settle();
  assert.equal(press(moved, form2, 1), 'submitted');  // the first click: the kept key, 409, the re-read starts
  await settle();
  assert.equal(press(moved, form2, 2), 'cancelled');  // the second click, while the re-read is in flight
  release();
  await settle();
  assert.deepEqual([posts(moved).length, posts(moved)[1]], [2, posts(moved)[0]]);
  assert.equal(moved.appended[0].open, false, 'the re-read learned the move and closed the dialog');
  assert.match(moved.viewPlace.innerHTML, /This page shows another practice/);
  // the keyboard's Send (detail 0) and a click elsewhere in the dialog are the page's as before
  const keyboard = harness({ answers: [{ status: 201, body: funds() }] });
  keyboard.instance.start();
  keyboard.instance.openFunds();
  assert.equal(press(keyboard, fakeForm(), 0), 'submitted');
  await settle();
  assert.equal(posts(keyboard).length, 1);
  const elsewhere = { detail: 2, target: { closest: () => null }, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
  keyboard.pageListeners.click.forEach(fn => fn(elsewhere));
  assert.equal(elsewhere.defaultPrevented, false);
});

test('no Send starts a request while a refusal reads the view again: the keyboard\'s and a click of its own gesture neither', async () => {
  // BS's 409 for a kept key of another practice is learned only from that read: a Send made before it answers - Enter (a
  // click of detail 0) or a click of a gesture of its own (detail 1) - would be a new request in the practice the server
  // serves now (CB-r5-0-2; round 4's guard caught only the second click of one gesture). Once the read has answered, Send
  // is the page's again
  const press = (ui, form, detail) => {
    const button = form.parts['button[type="submit"]'];
    if (button.disabled) return 'disabled';
    const closest = selector => (selector === '[data-billing-form="funds"]' ? form : /\[type="submit"\]$/.test(selector) ? button : null);
    const click = { detail, target: { closest }, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
    ui.pageListeners.click.forEach(fn => fn(click));
    if (click.defaultPrevented) return 'cancelled';
    const submit = { target: form, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
    ui.pageListeners.submit.forEach(fn => fn(submit));
    return 'submitted';
  };
  const posts = ui => ui.calls.filter(call => call.url === billing.FUNDS_URL).length;
  const sentence = 'That request was made for another practice. Reload the page and try again.';
  for (const detail of [0, 1]) {
    let release;
    const ui = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { offline: true },
      { status: 409, body: { error: sentence, details: {} } },
      { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }), wait: new Promise(resolve => { release = resolve; }) },
      { status: 201, body: funds({ funds_request: request({ id: 'f2000000-0000-4000-8000-000000000009' }) }) }] });
    ui.instance.start();
    await ui.views.get('billing').render(ui.viewPlace);
    ui.instance.openFunds();
    const form = fakeForm();
    assert.equal(press(ui, form, 1), 'submitted');  // its answer lost: the key is kept
    await settle();
    assert.equal(press(ui, form, 1), 'submitted');  // the kept key: 409, and the view is read again
    await settle();
    press(ui, form, detail);  // a Send while that read is in flight
    await settle();
    release();
    await settle();
    assert.equal(posts(ui), 2, `detail ${detail}: no third request`);
    assert.equal(ui.appended[0].open, false, 'the read learned the move and closed the dialog');
    assert.match(ui.viewPlace.innerHTML, /This page shows another practice/);
    assert.deepEqual(ui.toasts, [sentence]);
  }
  // a read that keeps the right ends the hold: the next Send is sent
  const closed = 'This practice is closed, so its billing cannot change. Its documents can still be read.';
  const kept = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { status: 409, body: { error: closed, details: {} } },
    { status: 200, body: billingPage() }, { status: 201, body: funds() }] });
  kept.instance.start();
  await kept.views.get('billing').render(kept.viewPlace);
  kept.instance.openFunds();
  const form = fakeForm();
  assert.equal(press(kept, form, 1), 'submitted');
  await settle();
  assert.equal(kept.appended[0].open, true);
  assert.equal(press(kept, form, 0), 'submitted');
  await settle();
  assert.equal(posts(kept), 2, 'Send is the page\'s again once the read has answered');
  // a read that throws (the view's place refusing its markup) ends the hold too, so Send is never held for good
  let refuse = false;
  const place = fakeElement();
  let markup = '';
  Object.defineProperty(place, 'innerHTML', { get: () => markup, set: value => { if (refuse) throw new Error('refused'); markup = String(value); } });
  const thrown = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { status: 409, body: { error: closed, details: {} } },
    { status: 201, body: funds() }] });
  thrown.instance.start();
  await thrown.views.get('billing').render(place);
  thrown.instance.openFunds();
  refuse = true;
  await assert.rejects(thrown.instance.submitFunds(fakeForm()), /refused/);
  refuse = false;
  await thrown.instance.submitFunds(fakeForm());
  assert.equal(posts(thrown), 2, 'the hold ended with the read that threw');
});

test('a request sent again after its answer was lost carries the same client key; any answer the server gives ends it', async () => {
  const ui = harness({ answers: [{ offline: true }, { status: 502, body: null }, { status: 201, body: funds() }] });
  ui.instance.start();
  ui.instance.openFunds();
  const form = fakeForm();
  await ui.instance.submitFunds(form);
  assert.equal(form.parts['.billing-error'].textContent, billing.OFFLINE_TEXT);
  await ui.instance.submitFunds(form);
  await ui.instance.submitFunds(form);
  const keys = ui.calls.map(call => call.options.json.client_key);
  assert.equal(new Set(keys).size, 1, 'the same request each time');
  assert.equal(ui.toasts.at(-1), funds().message);
  // the next request is a new one
  const next = harness({ answers: [{ status: 400, body: { error: 'Give an amount between $8 and $2,000, a multiple of $8.' } }, { status: 201, body: funds() }] });
  next.instance.start();
  next.instance.openFunds();
  const form2 = fakeForm();
  await next.instance.submitFunds(form2);
  assert.equal(form2.parts['.billing-error'].textContent, 'Give an amount between $8 and $2,000, a multiple of $8.');
  await next.instance.submitFunds(form2);
  assert.notEqual(next.calls[0].options.json.client_key, next.calls[1].options.json.client_key, 'a refused request ends; the next is new');
});

test('a request after a confirmed one is a new request, even for the same amount', async () => {
  const ui = harness({ answers: [{ status: 201, body: funds() }, { status: 201, body: funds({ funds_request: request({ id: 'second' }) }) }] });
  ui.instance.start();
  ui.instance.openFunds();
  await ui.instance.submitFunds(fakeForm({ ticked: '8000' }));
  ui.instance.openFunds();
  await ui.instance.submitFunds(fakeForm({ ticked: '8000' }));
  const [first, second] = ui.calls.map(call => call.options.json);
  assert.deepEqual([first.amount_cents, second.amount_cents], [8000, 8000]);
  assert.notEqual(first.client_key, second.client_key, 'the same key would answer the first request again');
});

test('another amount is another request: a new client key', async () => {
  const ui = harness({ answers: [{ offline: true }, { offline: true }, { offline: true }] });
  ui.instance.start();
  ui.instance.openFunds();
  await ui.instance.submitFunds(fakeForm({ ticked: '8000' }));
  await ui.instance.submitFunds(fakeForm({ ticked: '20000' }));
  await ui.instance.submitFunds(fakeForm({ other: '1,000' }));
  const sent = ui.calls.map(call => call.options.json);
  assert.deepEqual(sent.map(item => item.amount_cents), [8000, 20000, 100000]);
  assert.equal(new Set(sent.map(item => item.client_key)).size, 3);
});

test('a key is kept for each amount until the server answers, and a typed amount is drawn again as it was sent', async () => {
  // C16 for every amount tried (CB-r1-1-4): $80 lost, $200 lost, then $80 again reaches the first $80 request
  const ui = harness({ answers: [{ offline: true }, { offline: true }, { offline: true }, { status: 201, body: funds() }, { offline: true }] });
  ui.instance.start();
  ui.instance.openFunds();
  await ui.instance.submitFunds(fakeForm({ ticked: '8000' }));
  await ui.instance.submitFunds(fakeForm({ ticked: '20000' }));
  await ui.instance.submitFunds(fakeForm({ ticked: '8000' }));
  const keys = ui.calls.map(call => call.options.json.client_key);
  assert.equal(keys[2], keys[0]);
  assert.notEqual(keys[1], keys[0]);
  // any answer the server gives ends every key kept: after a confirmed $200, $80 is a new request too
  await ui.instance.submitFunds(fakeForm({ ticked: '20000' }));
  assert.equal(ui.calls[3].options.json.client_key, keys[1]);
  ui.instance.openFunds();
  await ui.instance.submitFunds(fakeForm({ ticked: '8000' }));
  assert.ok(!keys.includes(ui.calls[4].options.json.client_key));
  // a typed amount sent (its answer lost), the dialog closed and opened again: drawn again as typed, nothing ticked
  // beside it, and sent again with its first key
  const typed = harness({ answers: [{ offline: true }, { offline: true }] });
  typed.instance.start();
  typed.instance.openFunds();
  await typed.instance.submitFunds(fakeForm({ other: '96' }));
  typed.instance.closeFunds();
  typed.instance.openFunds();
  const dialog = typed.appended[0];
  assert.match(dialog.innerHTML, /<input type="text" name="billingOther"[^>]* value="96\.00">/);
  assert.doesNotMatch(dialog.innerHTML, / checked/);
  await typed.instance.submitFunds(fakeForm({ other: '96.00' }));
  assert.deepEqual(typed.calls.map(call => call.options.json.amount_cents), [9600, 9600]);
  assert.equal(typed.calls[1].options.json.client_key, typed.calls[0].options.json.client_key);
});

test('a kept key never lets an old request answer for a new one', async () => {
  // R1's answer was lost but the server recorded it (CB-r1-1-3). (a) Sent again once R1 is answered, the key reaches R1:
  // no new request was made, so the member is told so, and the next Send is a new request
  const r1 = request({ id: 'f1000000-0000-4000-8000-000000000001' });
  const ui = harness({ answers: [{ offline: true }, { status: 200, body: funds({ funds_request: { ...r1, answered: true } }) },
    { status: 201, body: funds({ funds_request: request({ id: 'f1000000-0000-4000-8000-000000000002' }) }) }] });
  ui.instance.start();
  ui.instance.openFunds();
  const form = fakeForm();
  await ui.instance.submitFunds(form);
  await ui.instance.submitFunds(form);
  assert.equal(ui.calls[1].options.json.client_key, ui.calls[0].options.json.client_key);
  assert.equal(form.parts['.billing-error'].textContent, billing.ANSWERED_TEXT);
  assert.deepEqual(ui.toasts, []);
  assert.equal(ui.appended[0].open, true);
  await ui.instance.submitFunds(form);
  assert.notEqual(ui.calls[2].options.json.client_key, ui.calls[0].options.json.client_key);
  assert.deepEqual(ui.toasts, [funds().message]);
  // (b, c) the block shows R1 - the newest request, of the kept key's amount, made after the key: the dialog opened
  // again says it was received and drops the key, so a Send now is a new request. A payment recorded naming no request
  // leaves R1 unanswered, so (a) alone could not see it
  const shown = harness({ answers: [{ offline: true }, { offline: true }] });
  shown.instance.start();
  shown.instance.openFunds();
  await shown.instance.submitFunds(fakeForm());
  shown.instance.closeFunds();
  const status = fakeElement();
  shown.appended[0].querySelector = selector => (selector === '.billing-status' ? status : null);
  shown.push(session(block({ funds_request: { ...r1, at: '2026-11-30T10:01:00Z' } })));
  shown.instance.openFunds();
  assert.equal(status.textContent, "CPT Studio received your practice's request for $80.00 on 30 Nov 2026, 10:01 UTC. A request you send now is a new one.");
  assert.equal(status.hidden, false);
  await shown.instance.submitFunds(fakeForm());
  assert.notEqual(shown.calls[1].options.json.client_key, shown.calls[0].options.json.client_key);
  // controls: the newest request is the one there when the key was made, or one of another amount - the key stays (C16)
  const before = request({ id: 'f1000000-0000-4000-8000-000000000009' });
  for (const newest of [before, { ...r1, amount_cents: 4000 }]) {
    const kept = harness({ start: session(block({ funds_request: before })), answers: [{ offline: true }, { offline: true }] });
    kept.instance.start();
    kept.instance.openFunds();
    await kept.instance.submitFunds(fakeForm());
    kept.instance.closeFunds();
    const said = fakeElement();
    kept.appended[0].querySelector = selector => (selector === '.billing-status' ? said : null);
    kept.push(session(block({ funds_request: newest })));
    kept.instance.openFunds();
    assert.equal(said.textContent, '', 'nothing is said of a request that is not the kept key\'s');
    await kept.instance.submitFunds(fakeForm());
    assert.equal(kept.calls[1].options.json.client_key, kept.calls[0].options.json.client_key, JSON.stringify(newest));
  }
});

test('a limit answered between a lost answer and the request sent again keeps the client key: one request, not two', async () => {
  // the edge's 429 (nginx's limit_conn or limit_req, text/plain: the registry answers {status: 429, body: null}) never
  // reaches the server, so it says nothing of the request whose answer was lost (CB-r2-1-0): the key is kept
  for (const lost of [{ offline: true }, { status: 503, body: null }, { status: 504, body: null }]) {
    const ui = harness({ answers: [lost, { status: 429, body: null }, { status: 429, body: null }, { status: 200, body: funds() }] });
    ui.instance.start();
    ui.instance.openFunds();
    const form = fakeForm();
    await ui.instance.submitFunds(form);
    await ui.instance.submitFunds(form);
    assert.equal(form.parts['.billing-error'].textContent, 'Too many requests in a short time. Wait a moment and try again.');
    await ui.instance.submitFunds(form);
    await ui.instance.submitFunds(form);
    const keys = ui.calls.map(call => call.options.json.client_key);
    assert.equal(keys.length, 4);
    assert.equal(new Set(keys).size, 1, JSON.stringify(lost));
    assert.deepEqual(ui.toasts, [funds().message]);
  }
});

test('a refused amount ends its own key only: an amount sent again after another was refused reaches its first request', async () => {
  // $80's answer lost (the server may have made it), then $100 refused twice (400, the amount rule), then $80 again
  // (CB-r2-1-1): the $80 request is the same one, and the refused amount's own key ended each time
  const refused = { status: 400, body: { error: 'Give an amount between $8 and $2,000, a multiple of $8.' } };
  for (const lost of [{ offline: true }, { status: 503, body: null }]) {
    const ui = harness({ answers: [lost, refused, refused, { status: 200, body: funds() }] });
    ui.instance.start();
    ui.instance.openFunds();
    await ui.instance.submitFunds(fakeForm({ ticked: '8000' }));
    const form = fakeForm({ other: '100' });
    await ui.instance.submitFunds(form);
    assert.equal(form.parts['.billing-error'].textContent, refused.body.error);
    await ui.instance.submitFunds(fakeForm({ other: '100' }));
    await ui.instance.submitFunds(fakeForm({ ticked: '8000' }));
    const sent = ui.calls.map(call => call.options.json);
    assert.deepEqual(sent.map(item => item.amount_cents), [8000, 10000, 10000, 8000]);
    assert.notEqual(sent[2].client_key, sent[1].client_key, "the refused amount's own key ended");
    assert.equal(sent[3].client_key, sent[0].client_key, 'the $80 sent again reaches the first $80 request');
    assert.deepEqual(ui.toasts, [funds().message]);
  }
});

test('an unconfirmed request asks to be sent again now, and promises nothing after a confirmed other amount', async () => {
  // the kept key makes the resend the sentence asks for reach the same request; a confirmed new request of another
  // amount ends every key (C17), so the lost amount sent after it is a new request - which no sentence may deny (CB-r3-2-3)
  assert.doesNotMatch(billing.UNCONFIRMED_TEXT, /\bnever\b|twice/);
  const ui = harness({ answers: [{ status: 200, body: { message: 'CPT Studio received your request.' } },
    { status: 201, body: funds({ funds_request: request({ amount_cents: 4000 }) }) }, { status: 201, body: funds() }] });
  ui.instance.start();
  ui.instance.openFunds();
  const lost = fakeForm();
  await ui.instance.submitFunds(lost);
  assert.equal(lost.parts['.billing-error'].textContent, billing.UNCONFIRMED_TEXT);
  await ui.instance.submitFunds(fakeForm({ ticked: '4000' }));
  assert.equal(ui.appended[0].open, false, 'the confirmed $40.00 request closed the dialog');
  ui.instance.openFunds();
  await ui.instance.submitFunds(fakeForm());
  const keys = ui.calls.filter(call => call.url === billing.FUNDS_URL).map(call => call.options.json.client_key);
  assert.equal(keys.length, 3);
  assert.notEqual(keys[2], keys[0], 'after a confirmed other amount the lost amount is a new request (C17)');
});

test('an answer of 2xx that does not confirm the request keeps its key, so a resend reaches the same request', async () => {
  const ui = harness({ answers: [{ status: 201, body: { message: 'x' } }, { status: 200, body: funds() }] });
  ui.instance.start();
  ui.instance.openFunds();
  const form = fakeForm();
  await ui.instance.submitFunds(form);
  assert.equal(form.parts['.billing-error'].textContent, billing.UNCONFIRMED_TEXT);
  assert.equal(ui.toasts.length, 0);
  await ui.instance.submitFunds(form);
  assert.equal(ui.calls[0].options.json.client_key, ui.calls[1].options.json.client_key);
});

test('an amount that cannot be read is not sent', async () => {
  const ui = harness();
  ui.instance.start();
  ui.instance.openFunds();
  for (const form of [fakeForm({ other: 'eighty' }), fakeForm({ ticked: null }), fakeForm({ ticked: '8001' })]) {
    await ui.instance.submitFunds(form);
    assert.equal(form.parts['.billing-error'].textContent, billing.AMOUNT_HELP);
  }
  assert.equal(ui.calls.length, 0);
});

test('Add funds keeps one amount at a time: one typed unticks the four, one ticked empties what was typed', async () => {
  // the member typed 40, then ticked $400.00: the dialog showed $400.00 ticked and Send requested $40.00, because any
  // typed text wins (CB-r4-1-3). Now only one choice is live, so Send requests the amount the dialog shows
  const ui = harness({ answers: [{ status: 201, body: funds({ funds_request: request({ amount_cents: 40000 }) }) }] });
  ui.instance.start();
  assert.equal(ui.instance.openFunds(), true);
  const dialog = ui.appended[0];
  const radios = billing.fundsChoices(800).map(choice => ({ name: 'billingAmount', value: String(choice.cents), checked: choice.cents === 8000 }));
  const typed = { name: 'billingOther', value: '' };
  dialog.querySelectorAll = selector => (selector === 'input[name="billingAmount"]' ? radios : []);
  dialog.querySelector = selector => (selector === 'input[name="billingOther"]' ? typed : null);
  const input = target => (dialog.listeners.input || []).forEach(fn => fn({ target }));
  const ticked = () => radios.map(radio => radio.checked);
  typed.value = '  ';
  input(typed);
  assert.deepEqual(ticked(), [false, true, false, false], 'spaces typed choose nothing: the amount ticked stays');
  typed.value = '40';
  input(typed);
  assert.deepEqual(ticked(), [false, false, false, false], 'an amount typed unticks the four');
  radios[3].checked = true;
  input(radios[3]);
  assert.equal(typed.value, '', 'an amount ticked after one was typed empties the typed one');
  // a radio unticked (no 'input' for it in a browser) and any other field leave the rest alone
  radios[3].checked = false;
  typed.value = '96';
  input(radios[3]);
  input({ name: 'something', value: 'x' });
  assert.equal(typed.value, '96');
  radios[3].checked = true;
  input(radios[3]);
  await ui.instance.submitFunds(fakeForm({ other: typed.value, ticked: '40000' }));
  assert.deepEqual(ui.calls.map(call => call.options.json.amount_cents), [40000]);
});

test('the server\'s refusal sentence is shown as served', async () => {
  const sentences = [[403, "Only your practice's owners can add funds."], [400, 'Give an amount between $8 and $2,000, a multiple of $8.'],
    [409, 'A practice that pays by monthly bill does not add funds.'], [503, 'This could not be recorded, so nothing was shown.']];
  for (const [status, error] of sentences) {
    const ui = harness({ answers: [{ status, body: { error, details: {} } }] });
    ui.instance.start();
    ui.instance.openFunds();
    const form = fakeForm();
    await ui.instance.submitFunds(form);
    assert.equal(form.parts['.billing-error'].textContent, error, String(status));
    assert.equal(form.parts['.billing-error'].hidden, false);
    assert.equal(ui.toasts.length, 0);
  }
  // a code meant for the page, never a sentence, is not shown
  assert.equal(billing.answerText(429, { error: 'rate_limited', retry_after: 30 }), 'Too many requests in a short time. Wait a moment and try again.');
  assert.equal(billing.answerText(409, { error_code: 'client_outdated' }), billing.OUTDATED_TEXT);
});

test('a confirmed request closes the dialog, shows the server\'s message and reads the view again', async () => {
  const ui = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { status: 201, body: funds() }, { status: 200, body: billingPage({ billing: block({ funds_request: request() }) }) }] });
  ui.instance.start();
  const slot = fakeElement();
  await ui.views.get('billing').render(slot);
  ui.instance.openFunds();
  const dialog = ui.appended[0];
  assert.equal(dialog.open, true);
  await ui.instance.submitFunds(fakeForm());
  assert.equal(dialog.open, false);
  assert.deepEqual(ui.toasts, [funds().message]);
  assert.deepEqual(ui.calls.map(call => call.url), [billing.BILLING_URL, billing.FUNDS_URL, billing.BILLING_URL]);
  assert.match(slot.innerHTML, /data-billing-notice="request"><p>CPT Studio received your practice&#x27;s request for \$80\.00 on 30 Nov 2026, 10:00 UTC\./);
});

test('the dialog is made once, named, and cannot be closed while a request is being sent', async () => {
  let release;
  const ui = harness({ answers: [{ status: 201, body: funds(), wait: new Promise(resolve => { release = resolve; }) }] });
  ui.instance.start();
  assert.equal(ui.instance.openFunds(), true);
  assert.equal(ui.instance.openFunds(), true);
  assert.equal(ui.appended.length, 1);
  const dialog = ui.appended[0];
  assert.deepEqual([dialog.tag, dialog.id, dialog.attributes['aria-labelledby']], ['dialog', billing.DIALOG_ID, 'billingFundsTitle']);
  assert.match(dialog.innerHTML, /<h2 id="billingFundsTitle">Add funds<\/h2>/);
  const sending = ui.instance.submitFunds(fakeForm());
  const cancel = { defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } };
  dialog.listeners.cancel[0](cancel);
  assert.equal(cancel.defaultPrevented, true, 'Escape does not close it mid-request');
  ui.instance.closeFunds();
  assert.equal(dialog.open, true);
  release();
  await sending;
  assert.equal(dialog.open, false);
});

test('an answer whose dialog was closed while its request was sent is said as the page\'s toast', async () => {
  // a second Escape closes a dialog mid-request (a close watcher's cancel without a new user activation cannot be
  // refused, CB-r1-1-7): the answer the closed dialog cannot show is the page's toast; an open dialog shows it itself
  const sentences = [[{ status: 409, body: { error: 'A practice that pays by monthly bill does not add funds.' } }, 'A practice that pays by monthly bill does not add funds.'],
    [{ offline: true }, billing.OFFLINE_TEXT], [{ status: 201, body: { message: 'x' } }, billing.UNCONFIRMED_TEXT]];
  for (const [answer, sentence] of sentences) {
    for (const closed of [true, false]) {
      let release;
      const ui = harness({ answers: [{ ...answer, wait: new Promise(resolve => { release = resolve; }) }] });
      ui.instance.start();
      ui.instance.openFunds();
      const dialog = ui.appended[0];
      const form = fakeForm();
      const sending = ui.instance.submitFunds(form);
      await settle();
      if (closed) {
        dialog.listeners.cancel[0]({ cancelable: false, preventDefault() {} });  // the browser closes it all the same
        dialog.close();
      }
      release();
      await sending;
      assert.deepEqual(ui.toasts, closed ? [sentence] : [], `${sentence}, closed: ${closed}`);
      assert.equal(form.parts['.billing-error'].textContent, closed ? '' : sentence);
    }
  }
});

test('an open Add funds dialog closes once a new block no longer lets this member add funds', () => {
  for (const next of [block({ can_act: false }), monthly(), null, 'broken']) {
    const ui = harness();
    ui.instance.start();
    ui.instance.openFunds();
    assert.equal(ui.appended[0].open, true);
    ui.push(session(next));
    assert.equal(ui.appended[0].open, false, JSON.stringify(next));
  }
  // a new block that still lets the owner add funds leaves it open
  const ui = harness();
  ui.instance.start();
  ui.instance.openFunds();
  ui.push(session(block({ balance_cents: 100 })));
  assert.equal(ui.appended[0].open, true);
});

test('an Add funds dialog whose right ended while its request was sent closes when the answer comes, and says what became of it', async () => {
  // a new block arrives mid-send (the role lowered, the method switched in another tab, billing off, unreadable): the
  // dialog stays while its request is sent and closes once its answer comes, the answer then the page's toast (CB-r1-1-2)
  for (const next of [block({ can_act: false }), monthly(), null, 'broken']) {
    let release;
    const ui = harness({ answers: [{ offline: true, wait: new Promise(resolve => { release = resolve; }) }] });
    ui.instance.start();
    ui.instance.openFunds();
    const sending = ui.instance.submitFunds(fakeForm());
    await settle();
    ui.push(session(next));
    assert.equal(ui.appended[0].open, true, 'kept while its request is sent');
    release();
    await sending;
    assert.equal(ui.appended[0].open, false, JSON.stringify(next));
    assert.deepEqual(ui.toasts, [billing.OFFLINE_TEXT], JSON.stringify(next));
    assert.equal(ui.calls.length, 1);
  }
  // a block that still lets the owner add funds keeps the dialog, and the answer is shown in it
  let release;
  const kept = harness({ answers: [{ offline: true, wait: new Promise(resolve => { release = resolve; }) }] });
  kept.instance.start();
  kept.instance.openFunds();
  const form = fakeForm();
  const sending = kept.instance.submitFunds(form);
  await settle();
  kept.push(session(block({ balance_cents: 100 })));
  release();
  await sending;
  assert.equal(kept.appended[0].open, true);
  assert.equal(form.parts['.billing-error'].textContent, billing.OFFLINE_TEXT);
  assert.deepEqual(kept.toasts, []);
});

test('a session of another practice closes a request being written, and the next request is a new one', async () => {
  const other = session(block(), { workspace: { id: OTHER_WORKSPACE, name: 'Neurosurgery', specialty: 'Neurosurgery' } });
  const ui = harness({ answers: [{ offline: true }, { offline: true }] });
  ui.instance.start();
  ui.instance.openFunds();
  await ui.instance.submitFunds(fakeForm());  // the answer is lost: its key would be kept
  ui.push(other);  // the same block, another practice
  assert.equal(ui.appended[0].open, false, 'the dialog written for the first practice is gone');
  ui.instance.openFunds();
  await ui.instance.submitFunds(fakeForm());
  assert.notEqual(ui.calls[0].options.json.client_key, ui.calls[1].options.json.client_key);
  // the same practice again leaves a dialog open
  const same = harness();
  same.instance.start();
  same.instance.openFunds();
  same.push(session(block()));
  assert.equal(same.appended[0].open, true);
});

test('a session of another practice that arrives while a request is sent forgets that request once its answer comes', async () => {
  // the move is not applied while the request is being sent (CB-r1-1-1): once its answer comes, the dialog written for
  // the first practice closes and its key is forgotten, so nothing written for the first is ever sent for the second
  const other = session(block(), { workspace: { id: OTHER_WORKSPACE, name: 'Neurosurgery', specialty: 'Neurosurgery' } });
  for (const first of [{ offline: true }, { status: 503, body: { error: 'This could not be recorded, so nothing was shown.' } },
    { status: 400, body: { error: 'Give an amount between $8 and $2,000, a multiple of $8.' } }]) {
    let release;
    const ui = harness({ answers: [{ ...first, wait: new Promise(resolve => { release = resolve; }) }, { status: 201, body: funds() }] });
    ui.instance.start();
    ui.instance.openFunds();
    const sending = ui.instance.submitFunds(fakeForm());
    await settle();
    ui.setSession(other);
    ui.push(other);
    assert.equal(ui.appended[0].open, true, 'a request being sent is not closed under it');
    release();
    await sending;
    assert.equal(ui.appended[0].open, false, `the dialog written for the first practice is gone: ${JSON.stringify(first)}`);
    assert.equal(ui.instance.state.funds.key, null);
    ui.instance.openFunds();
    await ui.instance.submitFunds(fakeForm());
    assert.notEqual(ui.calls[1].options.json.client_key, ui.calls[0].options.json.client_key, JSON.stringify(first));
  }
  // to the other practice and back while it was sent: the same practice, so a resend reaches the same request
  let release;
  const back = harness({ answers: [{ offline: true, wait: new Promise(resolve => { release = resolve; }) }, { status: 200, body: funds() }] });
  back.instance.start();
  back.instance.openFunds();
  const form = fakeForm();
  const sending = back.instance.submitFunds(form);
  await settle();
  back.push(other);
  back.push(session(block()));
  release();
  await sending;
  assert.equal(back.appended[0].open, true);
  await back.instance.submitFunds(form);
  assert.equal(back.calls[1].options.json.client_key, back.calls[0].options.json.client_key);
});

test('a session of another practice reads the Billing view again, even when the two blocks are alike', async () => {
  const other = session(block(), { workspace: { id: OTHER_WORKSPACE, name: 'Neurosurgery', specialty: 'Neurosurgery' } });
  const shown = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE, ledger: [row({ text: 'The other practice' })] }) }] });
  shown.instance.start();
  const slot = fakeElement();
  await shown.views.get('billing').render(slot);
  shown.setSession(other);
  shown.push(other);
  await settle();
  assert.equal(shown.calls.length, 2, 'read once more, not twice');
  assert.match(slot.innerHTML, /The other practice/);
});

test('an answer naming another practice closes a request being written and forgets its keys: nothing more is opened or sent', async () => {
  // the member's access moved on the server (it serves another of their practices now) while the page still shows the
  // first: GET /api/billing names the other practice, and a request written for the first is never sent for it, with
  // a kept key or a new one (CB-r3-1-1)
  const other = session(block(), { workspace: { id: OTHER_WORKSPACE, name: 'Neurosurgery', specialty: 'Neurosurgery' } });
  const ui = harness({ hash: '#billing', answers: [{ offline: true }, { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }) },
    { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }) }] });
  ui.instance.start();
  ui.instance.openFunds();
  await ui.instance.submitFunds(fakeForm());  // its answer is lost: its key is kept
  assert.equal(ui.instance.state.funds.keys.size, 1);
  const slot = fakeElement();
  await ui.views.get('billing').render(slot);
  assert.match(slot.innerHTML, /This page shows another practice than the one you are signed in to\./);
  assert.equal(ui.appended[0].open, false, 'the dialog written for the practice shown is closed');
  assert.deepEqual([ui.instance.state.funds.keys.size, ui.instance.state.funds.key], [0, null]);
  assert.equal(ui.instance.openFunds(), false, 'not opened again');
  await ui.instance.submitFunds(fakeForm());
  assert.equal(ui.calls.filter(call => call.options?.method === 'POST').length, 1, 'nothing more is sent');
  // a session of the practice served ends it at once: the page shows that practice, whose owner may then ask
  ui.setSession(other);
  ui.push(other);
  assert.equal(ui.instance.openFunds(), true, 'opened before the view is read again');
  await settle();
});

test('the server\'s 409 for a key of another practice, its re-read naming that practice, closes the dialog with the sentence; Send sends nothing', async () => {
  const sentence = 'That request was made for another practice. Reload the page and try again.';
  const ui = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { offline: true },
    { status: 409, body: { error: sentence, details: {} } }, { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }) }] });
  ui.instance.start();
  const slot = fakeElement();
  await ui.views.get('billing').render(slot);
  ui.instance.openFunds();
  const form = fakeForm();
  await ui.instance.submitFunds(form);  // lost: the key is kept
  await ui.instance.submitFunds(form);  // the kept key, after the member's access moved: 409, and the view is read again
  const posts = () => ui.calls.filter(call => call.options?.method === 'POST');
  assert.equal(posts()[1].options.json.client_key, posts()[0].options.json.client_key);
  assert.match(slot.innerHTML, /This page shows another practice/);
  assert.equal(ui.appended[0].open, false);
  assert.deepEqual(ui.toasts, [sentence], 'the sentence is the toast once the dialog closed');
  await ui.instance.submitFunds(fakeForm());
  assert.equal(posts().length, 2, 'no third request, with a new key or any');
});

test('a later page naming another practice closes the dialog too, one learned mid-send closes it at the answer, and an answer naming the page\'s practice ends it', async () => {
  const later = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage({ next: 'c1' }) }, { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }) },
    { status: 200, body: billingPage() }] });
  later.instance.start();
  const slot = fakeElement();
  await later.views.get('billing').render(slot);
  later.instance.openFunds();
  await later.instance.moreActivity(fakeElement());
  assert.equal(later.appended[0].open, false);
  assert.equal(later.instance.openFunds(), false);
  // the server serves the page's practice again (the member's access to it was turned on again): the view says so
  await later.instance.renderView(slot);
  assert.equal(later.instance.openFunds(), true);
  // a re-read of the view while a request is sent: the request is not closed under it, its answer closes the dialog
  let release;
  const sent = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { offline: true, wait: new Promise(resolve => { release = resolve; }) },
    { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }) }] });
  sent.instance.start();
  const place = fakeElement();
  await sent.views.get('billing').render(place);
  sent.instance.openFunds();
  const sending = sent.instance.submitFunds(fakeForm());
  await settle();
  await sent.instance.renderView(place);
  assert.equal(sent.appended[0].open, true, 'a request being sent is not closed under it');
  release();
  await sending;
  assert.equal(sent.appended[0].open, false);
  assert.equal(sent.instance.state.funds.keys.size, 0);
  assert.equal(sent.toasts.length, 1, 'its answer is the toast');
});

test('only a prepaid practice\'s owner opens Add funds', () => {
  for (const [value, opens] of [[block(), true], [block({ can_act: false }), false], [monthly(), false], [null, false], ['broken', false]]) {
    const ui = harness({ start: session(value) });
    ui.instance.start();
    assert.equal(ui.instance.openFunds(), opens, JSON.stringify(value));
  }
});

// --- the method ---------------------------------------------------------------------------------------------------

test('the method switches only after the member agrees, and shows the server\'s message', async () => {
  const declined = harness({ agree: false });
  declined.instance.start();
  await declined.instance.switchMethod('monthly', fakeElement());
  assert.deepEqual([declined.confirms.length, declined.calls.length], [1, 0]);
  const switched = monthly();
  const agreed = harness({ answers: [{ status: 200, body: { billing: switched, message: 'Your method is now pay as you go.' } }] });
  agreed.instance.start();
  await agreed.instance.switchMethod('monthly', fakeElement());
  assert.deepEqual(agreed.calls.map(call => [call.url, call.options]), [[billing.METHOD_URL, { method: 'POST', json: { method: 'monthly' } }]]);
  assert.deepEqual(agreed.toasts, ['Your method is now pay as you go.']);
  // the places are drawn from the answer's block
  assert.match(agreed.slots.get('billingLine').innerHTML, /Pay as you go/);
});

test('a double click on Switch asks once and sends once; the same method or an unknown one is never sent', async () => {
  let agree;
  const ui = harness({ agree: () => new Promise(resolve => { agree = resolve; }), answers: [{ status: 200, body: { billing: monthly(), message: 'Your method is now pay as you go.' } }] });
  ui.instance.start();
  const button = fakeElement();
  const first = ui.instance.switchMethod('monthly', button);
  const second = ui.instance.switchMethod('monthly', button);
  await settle();
  assert.equal(ui.confirms.length, 1);
  assert.equal(button.disabled, true);
  agree(true);
  await Promise.all([first, second]);
  assert.equal(ui.calls.length, 1);
  assert.equal(button.disabled, false);
  for (const method of ['monthly', 'card', '']) {
    await ui.instance.switchMethod(method, fakeElement());
  }
  assert.deepEqual([ui.confirms.length, ui.calls.length], [1, 1]);
});

test('a switch agreed to after the page moved on (another practice, billing off, another role or figure) is never sent', async () => {
  // the confirm does not block the page: a session that arrives while it is open can name another practice - whose block
  // may be alike - or change the block (CB-r1-1-0). The sentence agreed to was written for what the page showed then
  const alike = session(block(), { workspace: { id: OTHER_WORKSPACE, name: 'Neurosurgery', specialty: 'Neurosurgery' } });
  // the view is read again after the refusal too (billing off reads nothing: the view then says billing is off)
  for (const [next, reads] of [[alike, 3], [session(null), 1], [session(block({ can_act: false })), 3], [session(block({ balance_cents: 100 })), 3]]) {
    let agree;
    const ui = harness({ hash: '#billing', agree: () => new Promise(resolve => { agree = resolve; }),
      answers: Array.from({ length: 4 }, () => ({ status: 200, body: billingPage() })) });
    ui.instance.start();
    await ui.views.get('billing').render(fakeElement());
    const button = fakeElement();
    const switching = ui.instance.switchMethod('monthly', button);
    await settle();
    ui.setSession(next);
    ui.push(next);
    agree(true);
    await switching;
    await settle();
    assert.equal(ui.calls.filter(call => call.url === billing.METHOD_URL).length, 0, JSON.stringify(next.billing));
    assert.deepEqual(ui.toasts, [billing.SWITCH_STALE_TEXT], JSON.stringify(next.billing));
    assert.equal(button.disabled, false);
    assert.equal(ui.calls.filter(call => call.url === billing.BILLING_URL).length, reads, JSON.stringify(next.billing));
  }
  // nothing moved: the switch agreed to is sent; declined, nothing is said
  const ui = harness({ answers: [{ status: 200, body: { billing: monthly(), message: 'Your method is now pay as you go.' } }] });
  ui.instance.start();
  await ui.instance.switchMethod('monthly', fakeElement());
  assert.deepEqual(ui.calls.map(call => call.url), [billing.METHOD_URL]);
  const declined = harness({ agree: false });
  declined.instance.start();
  await declined.instance.switchMethod('monthly', fakeElement());
  assert.deepEqual([declined.calls.length, declined.toasts.length], [0, 0]);
});

test('a switch agreed to after a billing answer named another practice is never sent, and a move known first asks nothing', async () => {
  // the member's access moved on the server while the confirm was open (CB-r4-1-0): a later page, or the view drawn
  // again (Back, then Forward: the route draws the view again and leaves the confirm open), names the other practice.
  // J5 names none, so the switch would land on it: nothing is sent, and the page's places keep its own block
  for (const name of ['a later page', 'the view read again']) {
    let agree;
    let release;
    const ui = harness({ hash: '#billing', agree: () => new Promise(resolve => { agree = resolve; }), answers: [
      { status: 200, body: billingPage({ next: 'c1' }) },
      { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }), wait: new Promise(resolve => { release = resolve; }) },
      { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }) }] });
    ui.instance.start();
    await ui.views.get('billing').render(fakeElement());
    const sidebar = ui.slots.get('billingLine').innerHTML;
    const later = name === 'a later page' ? ui.instance.moreActivity(fakeElement()) : null;  // asked before the confirm opens
    const switching = ui.instance.switchMethod('monthly', fakeElement());
    await settle();
    const reading = later ?? ui.views.get('billing').render(fakeElement());  // or drawn again while it is open
    release();
    await reading;
    assert.equal(ui.instance.state.elsewhere, OTHER_WORKSPACE, name);
    agree(true);
    await switching;
    await settle();
    assert.equal(ui.calls.filter(call => call.url === billing.METHOD_URL).length, 0, name);
    assert.deepEqual(ui.toasts, [billing.SWITCH_STALE_TEXT], name);
    assert.equal(ui.slots.get('billingLine').innerHTML, sidebar, name);
  }
  // a move known before the click: no confirm opens, nothing is sent
  const known = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }) }] });
  known.instance.start();
  await known.views.get('billing').render(fakeElement());
  await known.instance.switchMethod('monthly', fakeElement());
  assert.deepEqual([known.confirms.length, known.calls.length], [0, 1]);
  // a move learned while the switch is sent: its answer is said, and its block (whosever it is) never drawn as the page's
  let answered;
  const late = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() },
    { status: 200, body: { billing: monthly(), message: 'Your method is now pay as you go.' }, wait: new Promise(resolve => { answered = resolve; }) },
    { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }) }, { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }) }] });
  late.instance.start();
  await late.views.get('billing').render(fakeElement());
  const line = late.slots.get('billingLine').innerHTML;
  const sending = late.instance.switchMethod('monthly', fakeElement());
  await settle();
  await late.views.get('billing').render(fakeElement());
  answered();
  await sending;
  await settle();
  assert.deepEqual(late.toasts, ['Your method is now pay as you go.']);
  assert.equal(late.slots.get('billingLine').innerHTML, line);
  assert.deepEqual(late.instance.state.block, block());
  // the server serves the page's practice again: a switch agreed to is sent, and its answer drawn
  const back = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }) }, { status: 200, body: billingPage() },
    { status: 200, body: { billing: monthly(), message: 'Your method is now pay as you go.' } }, { status: 200, body: billingPage({ billing: monthly() }) }] });
  back.instance.start();
  await back.views.get('billing').render(fakeElement());
  await back.views.get('billing').render(fakeElement());
  await back.instance.switchMethod('monthly', fakeElement());
  assert.equal(back.calls.filter(call => call.url === billing.METHOD_URL).length, 1);
  assert.match(back.slots.get('billingLine').innerHTML, /Pay as you go/);
});

test('a session of another practice that arrives while a switch is sent keeps its own block: the answer is never drawn as the page\'s', async () => {
  // J5 names no practice, so the answer to a switch sent for one practice may carry that practice's block after a session
  // of another has arrived (CU hands a new session object with each session read: the Overview, the upload dialog). Its
  // message is said - the server did change something - and the places keep the session's block, with the member gone
  // from the view or the view's read after the answer failing (CB-r5-0-0: round 4's rule covered a move a billing answer
  // named, not one a session brought)
  const other = block({ balance_cents: 20000, held_cents: 0, available_cents: 21600, documents_left: 27 });
  const moved = session(other, { workspace: { id: OTHER_WORKSPACE, name: 'Neurosurgery', specialty: 'Neurosurgery' } });
  for (const [name, leave] of [['the member left the view', true], ['the view\'s read after the answer fails', false]]) {
    let answered;
    const ui = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() },
      { status: 200, body: { billing: monthly(), message: 'Your method is now pay as you go.' }, wait: new Promise(resolve => { answered = resolve; }) },
      { status: 200, body: billingPage({ billing: other, workspace: OTHER_WORKSPACE }) }, { offline: true }] });
    ui.instance.start();
    await ui.views.get('billing').render(fakeElement());
    const sending = ui.instance.switchMethod('monthly', fakeElement());
    await settle();
    assert.equal(ui.calls.filter(call => call.url === billing.METHOD_URL).length, 1, name);
    if (leave) ui.location.hash = '#workspace';
    ui.setSession(moved);
    ui.push(moved);
    await settle();
    const line = ui.slots.get('billingLine').innerHTML;
    assert.match(line, /\$216\.00<\/b> available, 27 documents/, name);
    answered();
    await sending;
    await settle();
    assert.deepEqual(ui.toasts, ['Your method is now pay as you go.'], name);
    assert.equal(ui.slots.get('billingLine').innerHTML, line, name);
    assert.deepEqual(ui.instance.state.block, other, name);
  }
  // nothing moved: the answer is the page's practice's, and it draws its block by itself (the read after it fails)
  const still = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() },
    { status: 200, body: { billing: monthly(), message: 'Your method is now pay as you go.' } }, { offline: true }] });
  still.instance.start();
  await still.views.get('billing').render(fakeElement());
  await still.instance.switchMethod('monthly', fakeElement());
  assert.match(still.slots.get('billingLine').innerHTML, /Pay as you go/);
  assert.deepEqual(still.instance.state.block, monthly());
});

test('a switch to pay as you go the server would hold is not offered while uploads are paused, and never sent', async () => {
  // lane BS holds an owner's switch to pay as you go while uploads are paused (409 METHOD_HELD), and under enforce the
  // block's own pause says so - its state, and can_upload false - for funds, or for a bill left from before (CB-r4-1-2):
  // the card says why instead of offering it, and a click on a button drawn before the pause is never asked
  const held = '<p class="billing-small">Your practice cannot switch to pay as you go while its uploads are paused. Ask CPT Studio to change how it pays.</p></div>';
  const funds = block({ state: 'paused', paused: 'funds', available_cents: 0, documents_left: 0, can_upload: false, balance_cents: -1600, held_cents: 0, credit_used_cents: 1600 });
  const bills = block({ state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: bill({ period: '2026-10-01', state: 'overdue', due_on: '2026-11-15', pauses_on: '2026-11-30' }) });
  for (const one of [funds, bills]) {
    const markup = billing.methodsMarkup(one);
    assert.doesNotMatch(markup, /data-method="monthly"/, one.paused);
    assert.ok(/data-billing-method="monthly">.*<\/div>/.exec(markup)[0].endsWith(held), markup);
    const ui = harness({ start: session(one) });
    ui.instance.start();
    await ui.instance.switchMethod('monthly', fakeElement());
    assert.deepEqual([ui.confirms.length, ui.calls.length], [0, 0], one.paused);
  }
  // the server never holds the switch to a prepaid balance: a monthly practice paused for its bill is offered it
  const monthlyPaused = monthly({ state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: bill({ state: 'overdue' }) });
  assert.match(billing.methodsMarkup(monthlyPaused), /data-billing-act="method" data-method="prepaid">Switch to this/);
  // under "record" (uploads admitted, BS holds nothing for a pause) and with nothing paused, the switch is offered as
  // before; a reader is offered none and told nothing of it
  for (const one of [{ ...funds, can_upload: true }, block(), monthlyPaused, { ...funds, can_act: false }]) {
    assert.doesNotMatch(billing.methodsMarkup(one), /cannot switch/, JSON.stringify(one));
  }
  for (const one of [{ ...funds, can_upload: true }, block()]) assert.match(billing.methodsMarkup(one), /data-method="monthly">Switch to this/);
  const recorded = harness({ start: session({ ...funds, can_upload: true }), answers: [{ status: 200, body: { billing: monthly(), message: 'Your method is now pay as you go.' } }] });
  recorded.instance.start();
  await recorded.instance.switchMethod('monthly', fakeElement());
  assert.deepEqual([recorded.confirms.length, recorded.calls.length], [1, 1], 'under record the switch is asked and sent');
});

test('a session of another practice that arrives while the confirm is open stops the switch before any answer names it', async () => {
  // the stale switch check reads the practice, not only the block and a billing answer's move (CB-r1-1-0, CB-r4-1-0): a
  // session of another practice whose block is alike leaves the page's block as it was, and the view's re-read it starts
  // has not answered when the member agrees - nothing is sent
  const alike = session(block(), { workspace: { id: OTHER_WORKSPACE, name: 'Neurosurgery', specialty: 'Neurosurgery' } });
  let agree;
  let release;
  const ui = harness({ hash: '#billing', agree: () => new Promise(resolve => { agree = resolve; }), answers: [
    { status: 200, body: billingPage() },
    { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }), wait: new Promise(resolve => { release = resolve; }) },
    { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }) }] });
  ui.instance.start();
  await ui.views.get('billing').render(fakeElement());
  const switching = ui.instance.switchMethod('monthly', fakeElement());
  await settle();
  ui.setSession(alike);
  ui.push(alike);
  assert.equal(ui.instance.state.elsewhere, null, 'no answer has named another practice yet');
  agree(true);
  await switching;
  assert.equal(ui.calls.filter(call => call.url === billing.METHOD_URL).length, 0);
  assert.deepEqual(ui.toasts, [billing.SWITCH_STALE_TEXT]);
  release();
  await settle();
});

test('a refusal answered to figures the page held from before reads the view again', async () => {
  // another tab switched the method, or the role was lowered (CB-r1-1-5): a refused act is followed by one read of the
  // view, whose block the page then follows - it stops offering the act, and a dialog that closes has its sentence toasted
  for (const [status, error, after] of [[409, 'Your practice already pays that way.', monthly()], [403, "Only your practice's owners can change the method.", block({ can_act: false })]]) {
    const ui = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { status, body: { error } }, { status: 200, body: billingPage({ billing: after }) }] });
    ui.instance.start();
    const slot = fakeElement();
    await ui.views.get('billing').render(slot);
    await ui.instance.switchMethod('monthly', fakeElement());
    assert.deepEqual(ui.calls.map(call => call.url), [billing.BILLING_URL, billing.METHOD_URL, billing.BILLING_URL], String(status));
    assert.deepEqual(ui.toasts, [error]);
    assert.doesNotMatch(slot.innerHTML, /data-method="monthly">Switch to this/);
  }
  const monthlyNow = 'Your practice pays on a monthly bill, so it has no prepaid balance to add funds to.';
  const ui = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { status: 409, body: { error: monthlyNow } },
    { status: 200, body: billingPage({ billing: monthly() }) }] });
  ui.instance.start();
  await ui.views.get('billing').render(fakeElement());
  ui.instance.openFunds();
  await ui.instance.submitFunds(fakeForm());
  assert.deepEqual(ui.calls.map(call => call.url), [billing.BILLING_URL, billing.FUNDS_URL, billing.BILLING_URL]);
  assert.equal(ui.appended[0].open, false);
  assert.deepEqual(ui.toasts, [monthlyNow]);
  // a refusal whose view read keeps the right: the dialog stays with its sentence, and nothing is toasted
  const closed = 'This practice is closed, so its billing cannot change. Its documents can still be read.';
  const kept = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { status: 409, body: { error: closed } }, { status: 200, body: billingPage() }] });
  kept.instance.start();
  await kept.views.get('billing').render(fakeElement());
  kept.instance.openFunds();
  const form = fakeForm();
  await kept.instance.submitFunds(form);
  assert.equal(kept.calls.length, 3);
  assert.equal(kept.appended[0].open, true);
  assert.equal(form.parts['.billing-error'].textContent, closed);
  assert.deepEqual(kept.toasts, []);
});

test('an act answered 404 (billing turned off) reads the view again, which then says so and offers no act', async () => {
  // a same-revision restart with billing off answers every billing address 404 {"error": "Not found."} (CB-r2-1-4): the
  // act shows the server's sentence as served (C18 - the same 404 answers a member whose membership ended, for whom
  // "billing is not on" would be untrue), and the view's own read then says what the server says now
  const off = { status: 404, body: { error: 'Not found.' } };
  for (const act of ['funds', 'method']) {
    const ui = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, off, off] });
    ui.instance.start();
    const slot = fakeElement();
    await ui.views.get('billing').render(slot);
    assert.match(slot.innerHTML, /data-billing-act="add-funds"/);
    if (act === 'funds') {
      ui.instance.openFunds();
      const form = fakeForm();
      await ui.instance.submitFunds(form);
      assert.equal(form.parts['.billing-error'].textContent, 'Not found.');
    } else {
      await ui.instance.switchMethod('monthly', fakeElement());
      assert.deepEqual(ui.toasts, ['Not found.']);
    }
    assert.deepEqual(ui.calls.map(call => call.url), [billing.BILLING_URL, act === 'funds' ? billing.FUNDS_URL : billing.METHOD_URL, billing.BILLING_URL], act);
    assert.match(slot.innerHTML, /Billing is not on for this practice\./, act);
    assert.doesNotMatch(slot.innerHTML, /data-billing-act="(?:add-funds|method)"|data-billing-figure=/, act);
  }
});

test('a refused switch shows the server\'s sentence and changes nothing on the page', async () => {
  const ui = harness({ answers: [{ status: 409, body: { error: 'This practice is closed, so its account cannot be changed.', details: {} } }] });
  ui.instance.start();
  const before = ui.slots.get('billingLine').innerHTML;
  await ui.instance.switchMethod('monthly', fakeElement());
  assert.deepEqual(ui.toasts, ['This practice is closed, so its account cannot be changed.']);
  assert.equal(ui.slots.get('billingLine').innerHTML, before);
});

test('a switch the server answers with success the page cannot read is never called a failure, and the view is read again', async () => {
  for (const answer of [{ status: 200, body: { message: 'Your method is now pay as you go.' } }, { status: 200, body: { billing: monthly(), message: '' } },
    { status: 204, body: null }]) {
    const ui = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, answer, { status: 200, body: billingPage({ billing: monthly() }) }] });
    ui.instance.start();
    const slot = fakeElement();
    await ui.views.get('billing').render(slot);
    await ui.instance.switchMethod('monthly', fakeElement());
    assert.deepEqual(ui.toasts, [billing.UNCONFIRMED_CHANGE_TEXT], JSON.stringify(answer));
    assert.deepEqual(ui.calls.map(call => call.url), [billing.BILLING_URL, billing.METHOD_URL, billing.BILLING_URL]);
    assert.match(slot.innerHTML, /data-billing-method="monthly"><div class="billing-method-head"><h3>Pay as you go<\/h3><span class="billing-chip">Your method<\/span>/);
  }
  // any success with the block and a message is the change made
  const ui = harness({ answers: [{ status: 201, body: { billing: monthly(), message: 'Your method is now pay as you go.' } }] });
  ui.instance.start();
  await ui.instance.switchMethod('monthly', fakeElement());
  assert.deepEqual(ui.toasts, ['Your method is now pay as you go.']);
});

test('a switch answered by the server\'s own failure, or not at all, may be a change made: never a failure, and the view is read again', async () => {
  // lane BC's change_method commits in its own transaction and lane BS builds the answer after it: a 500 (or a lost
  // connection: 503 CHANGE_UNKNOWN), a gateway's 502 or 504, or no answer at all may follow a switch made (CB-r3-1-2)
  const changeUnknown = 'This action is not available right now. Reload the page to see the latest state.';
  for (const answer of [{ status: 500, body: null }, { status: 502, body: null }, { status: 504, body: null },
    { status: 503, body: { error: changeUnknown } }, { offline: true }, { status: 0, body: { error: billing.OFFLINE_TEXT } }]) {
    const ui = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, answer, { status: 200, body: billingPage({ billing: monthly() }) }] });
    ui.instance.start();
    const slot = fakeElement();
    await ui.views.get('billing').render(slot);
    await ui.instance.switchMethod('monthly', fakeElement());
    assert.deepEqual(ui.toasts, [billing.UNCONFIRMED_CHANGE_TEXT], JSON.stringify(answer));
    assert.deepEqual(ui.calls.map(call => call.url), [billing.BILLING_URL, billing.METHOD_URL, billing.BILLING_URL], JSON.stringify(answer));
    assert.match(slot.innerHTML, /data-billing-method="monthly"><div class="billing-method-head"><h3>Pay as you go<\/h3><span class="billing-chip">Your method<\/span>/);
  }
  // the edge's limit never reached the server: its own sentence, and nothing read again
  const limited = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { status: 429, body: null }] });
  limited.instance.start();
  await limited.views.get('billing').render(fakeElement());
  await limited.instance.switchMethod('monthly', fakeElement());
  assert.deepEqual(limited.toasts, ['Too many requests in a short time. Wait a moment and try again.']);
  assert.deepEqual(limited.calls.map(call => call.url), [billing.BILLING_URL, billing.METHOD_URL]);
});

test('the switch\'s sentences say what changes, from the server\'s figures', () => {
  // block() holds $8.00 for a running review: the hold stays after the switch, and only the balance beyond it is used
  // first (CB-r3-0-1)
  assert.equal(billing.methodConfirmText(block(), 'monthly'), 'Switch to pay as you go? The price stays $8.00 per document. Each document is then added to a monthly bill, which closes at the end of each month (UTC). Your balance of $40.00, less the $8.00 held for running reviews, is used first when that covers the price.');
  assert.equal(billing.methodConfirmText(block({ held_cents: 0 }), 'monthly'), 'Switch to pay as you go? The price stays $8.00 per document. Each document is then added to a monthly bill, which closes at the end of each month (UTC). Your balance of $40.00 is used first when it covers the price.');
  for (const balance of [-400, 0]) {
    assert.equal(billing.methodConfirmText(block({ balance_cents: balance }), 'monthly'), 'Switch to pay as you go? The price stays $8.00 per document. Each document is then added to a monthly bill, which closes at the end of each month (UTC).');
  }
  assert.equal(billing.methodConfirmText(monthly(), 'prepaid'), "Switch to a prepaid balance? The price stays $8.00 per document. It is then taken from your balance, and uploads pause when what is available is below the price of one document. This month's bill is $16.00, due on 15 December 2026.");
  assert.equal(billing.methodConfirmText(monthly({ bill: null }), 'prepaid'), 'Switch to a prepaid balance? The price stays $8.00 per document. It is then taken from your balance, and uploads pause when what is available is below the price of one document.');
});

test('a pay-as-you-go block that still holds a prepaid document names the hold beside the balance', () => {
  // lane BC after a switch with a prepaid review still running (or a retry of one): the hold stays, and a monthly
  // document's price comes from the balance only when what it holds beyond the holds covers it - BC's
  // MonthlyTests.test_a_monthly_charge_never_takes_what_a_prepaid_document_holds (CB-r3-0-1). The page names the hold
  // and never subtracts it
  const holding = monthly({ balance_cents: 800, held_cents: 800, bill: bill({ documents: 0, amount_cents: 0 }) });
  const rule = /it is taken from your balance of <b class="billing-figure" data-billing-figure="balance">\$8\.00<\/b>, less the <b class="billing-figure" data-billing-figure="held">\$8\.00<\/b> held for running reviews, when that covers the price, and otherwise added to your monthly bill\./;
  assert.match(billing.priceMarkup(holding), rule);
  const summary = billing.monthlySummary(holding);
  assert.match(summary, /<dt>Held for running reviews<\/dt><dd><b class="billing-figure" data-billing-figure="held">\$8\.00<\/b><\/dd>/);
  assert.match(summary, /Your balance of \$8\.00, less the \$8\.00 held for running reviews, is used first when that covers the price, before anything is added to the bill\./);
  for (const markup of [billing.priceMarkup(holding), summary]) assert.doesNotMatch(markup, /\$8\.00<\/b> is used first|\$8\.00 is used first/);
  // two prepaid reviews on credit, then the switch: nothing to use first, the hold is still named
  const onCredit = monthly({ balance_cents: 0, held_cents: 1600, credit_used_cents: 1600, bill: bill({ documents: 0, amount_cents: 0 }) });
  assert.match(billing.monthlySummary(onCredit), /<dl class="billing-figures"><dt>Held for running reviews<\/dt><dd><b class="billing-figure" data-billing-figure="held">\$16\.00<\/b><\/dd><\/dl>/);
  assert.doesNotMatch(billing.monthlySummary(onCredit), /used first|<dt>Balance<\/dt>/);
  // nothing held: the sentence and the figures are as before
  const plain = monthly({ balance_cents: 800, held_cents: 0 });
  assert.match(billing.priceMarkup(plain), /it is taken from your balance of <b class="billing-figure" data-billing-figure="balance">\$8\.00<\/b> when that covers the price, and otherwise added to your monthly bill\./);
  assert.match(billing.monthlySummary(plain), /<dl class="billing-figures"><dt>Balance<\/dt><dd><b class="billing-figure" data-billing-figure="balance">\$8\.00<\/b><\/dd><\/dl><p class="billing-small">Your balance of \$8\.00 is used first when it covers the price, before anything is added to the bill\.<\/p>/);
  assert.doesNotMatch(billing.monthlySummary(plain), /Held for running reviews|less the/);
});

test('this month\'s bill as the server serves it: what is paid on it is named, and a bill paid, or of nothing, is owed nothing', () => {
  // the server keeps this month's bill "open" while its month runs, however much of it is paid, and serves every monthly
  // practice a bill of nothing (CB-r1-0-0): only its own two figures say whether anything is still owed on it
  const paid = bill({ paid_cents: 1600 });
  const part = bill({ paid_cents: 800 });
  const zero = bill({ documents: 0, amount_cents: 0, paid_cents: 0 });
  // the prepaid summary's leftover bill (a practice that switched from monthly)
  for (const one of [paid, zero]) assert.doesNotMatch(billing.prepaidSummary(block({ bill: one })), /On your monthly bill/);
  assert.match(billing.prepaidSummary(block({ bill: part })), />On your monthly bill: \$16\.00, 2 documents, due on 15 December 2026\. \$8\.00 of it is paid\./);
  // the monthly summary
  const fully = billing.monthlySummary(monthly({ bill: paid }));
  assert.match(fully, /and is due on 15 December 2026\. \$16\.00 of it is paid\.<\/p>/);
  assert.doesNotMatch(fully, /If it is still not paid in full/);
  assert.match(billing.monthlySummary(monthly({ bill: part })), /and is due on 15 December 2026\. \$8\.00 of it is paid\. If it is still not paid in full on 30 December 2026 \(UTC\), uploads pause from that day while it is not\./);
  const none = billing.monthlySummary(monthly({ bill: zero }));
  assert.match(none, /No document is on this month's bill yet\./);
  assert.doesNotMatch(none, /If it is still not paid in full|due on/);
  // a bill whose amount was refunded off it: nothing is owed on it, and it is no empty bill either
  const refunded = billing.monthlySummary(monthly({ bill: bill({ documents: 1, amount_cents: 0 }) }));
  assert.match(refunded, /and is due on 15 December 2026\.<\/p>/);
  assert.doesNotMatch(refunded, /If it is still not paid in full|No document is on/);
  // the switch's sentence
  const bare = 'Switch to a prepaid balance? The price stays $8.00 per document. It is then taken from your balance, and uploads pause when what is available is below the price of one document.';
  for (const one of [paid, zero]) assert.equal(billing.methodConfirmText(monthly({ bill: one }), 'prepaid'), bare);
  assert.equal(billing.methodConfirmText(monthly({ bill: part }), 'prepaid'), `${bare} This month's bill is $16.00, due on 15 December 2026. $8.00 of it is paid.`);
});

test('a bill partly paid is never called still due in full beside its paid part', () => {
  // the server pays a recorded payment into the bills still owed, this month's open bill included, up to what each owes
  // (CB-r2-0-2, CB-r2-2-2): a check of $8.00 on a $16.00 bill is served as an open bill with paid_cents 800, and the
  // words name the bill and what is paid on it, never its whole amount as still due
  const part = bill({ paid_cents: 800 });
  const confirm = billing.methodConfirmText(monthly({ bill: part }), 'prepaid');
  assert.ok(confirm.endsWith(" This month's bill is $16.00, due on 15 December 2026. $8.00 of it is paid."), confirm);
  const summary = billing.prepaidSummary(block({ bill: part }));
  assert.ok(summary.includes('>On your monthly bill: $16.00, 2 documents, due on 15 December 2026. $8.00 of it is paid.'), summary);
  for (const markup of [confirm, summary]) assert.doesNotMatch(markup, /still due|Still on/);
  // no sentence the page draws ties "still" to a bill's amount, paid in part or not
  assert.deepEqual(everyMarkup().filter(markup => /still due|Still on/.test(markup)), []);
  // nor is a bill's pause stated as "unpaid" beside a paid part: the server pauses while a bill is not paid in full
  // (CB-r3-2-2), the words PAUSED_BILL uses - and from the first moment of its pause day, so "on" that day, never "by"
  assert.deepEqual(everyMarkup().filter(markup => /still unpaid|while it is unpaid|paid in full by/.test(markup)), []);
  const partPaid = monthly({ unpaid_bill: bill({ state: 'due', paid_cents: 800 }) });
  assert.match(billing.noticesMarkup(partPaid), /\$8\.00 of it is paid\. If it is still not paid in full on 30 December 2026 \(UTC\), uploads pause from that day while it is not\./);
});

test('the switch to a prepaid balance while a bill pauses uploads says the pause stays and the switch back is held', () => {
  // lane BC pauses a practice for a bill past its pause date whatever its method, and lane BS holds an owner's switch to
  // pay as you go while uploads are paused (CB-r4-0-3): the sentence agreed to names both, only while the server
  // refuses uploads; the switch itself stays offered (the server makes it)
  const bare = 'Switch to a prepaid balance? The price stays $8.00 per document. It is then taken from your balance, and uploads pause when what is available is below the price of one document.';
  const keeps = 'Uploads stay paused while any bill past its pause date is not paid in full: switching does not change that, and you cannot switch back to pay as you go while uploads are paused.';
  const overdue = bill({ period: '2026-10-01', documents: 3, amount_cents: 2400, state: 'overdue', due_on: '2026-11-15', pauses_on: '2026-11-30' });
  const paused = monthly({ state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: overdue, bill: bill({ documents: 0, amount_cents: 0 }) });
  assert.match(billing.methodsMarkup(paused), /data-billing-act="method" data-method="prepaid"/);
  assert.equal(billing.methodConfirmText(paused, 'prepaid'), `${bare} ${keeps}`);
  assert.equal(billing.methodConfirmText({ ...paused, bill: bill() }, 'prepaid'), `${bare} This month's bill is $16.00, due on 15 December 2026. ${keeps}`);
  // a pause with no reason given, or another reason, is never called the bill's
  for (const reason of [null, 'funds']) assert.equal(billing.methodConfirmText({ ...paused, paused: reason }, 'prepaid'), bare);
  // under record nothing is refused (can_upload true) and BS holds nothing for a pause: the sentence is as before
  assert.equal(billing.methodConfirmText({ ...paused, can_upload: true }, 'prepaid'), bare);
  // a bill still due, before its pause date: nothing paused, nothing held
  assert.equal(billing.methodConfirmText(monthly({ bill: bill({ documents: 0, amount_cents: 0 }), unpaid_bill: bill({ period: '2026-10-01', state: 'due' }) }), 'prepaid'), bare);
  // the switch to pay as you go keeps its sentence
  assert.doesNotMatch(billing.methodConfirmText(block({ state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: overdue }), 'monthly'), /switch back/);
});

// --- billing off: release 3's page -----------------------------------------------------------------------------------

test('while billing is off nothing is drawn, asked, registered or watched', async () => {
  // the session's billing null, undefined, or absent (a session of release 3's server), or no session yet
  const absent = session(null);
  delete absent.billing;
  for (const start of [session(null), { ...session(null), billing: undefined }, absent, null]) {
    const ui = harness({ start });
    assert.equal(ui.instance.start(), true);
    ui.push(start);
    ui.changed();
    await settle();
    assert.equal(ui.views.size, 0, 'no view registered');
    assert.equal(ui.calls.length, 0, 'nothing asked');
    assert.equal(ui.observers.length, 0, 'nothing watched');
    assert.equal(ui.appended.length, 0, 'nothing added to the page');
    for (const [name, slot] of ui.slots) assert.deepEqual(slot.writes, [], `${name} untouched`);
    const { event } = clickOn({ billingAct: 'add-funds' });
    ui.pageListeners.click[0](event);
    assert.deepEqual([ui.appended.length, ui.location.hash, event.defaultPrevented], [0, '', false], 'a click is the page\'s own');
  }
});

test('billing turned on draws every place, and turned off again takes away what it drew', async () => {
  const ui = harness({ start: session(null) });
  ui.instance.start();
  ui.push(session(block()));
  assert.deepEqual([...ui.views.keys()], ['billing']);
  assert.equal(ui.views.get('billing').title, 'Billing');
  assert.equal(ui.observers.length, 1);
  assert.equal(ui.observers[0].observing, true);
  assert.deepEqual(ui.observers[0].options, { childList: true, subtree: true });
  for (const [name, slot] of ui.slots) assert.match(slot.innerHTML, new RegExp(`^<(span|div) class="billing-slot" data-billing-slot="${name}"`), name);
  ui.push(session(null));
  for (const [name, slot] of ui.slots) assert.equal(slot.innerHTML, '', name);
  assert.equal(ui.observers[0].observing, false);
  // the view, reached while off, asks nothing
  const slot = fakeElement();
  await ui.views.get('billing').render(slot);
  assert.match(slot.innerHTML, /Billing is not on for this practice\./);
  assert.equal(ui.calls.length, 0);
});

test('a place the page draws again, or empties, is drawn again; one already drawn is left alone', () => {
  const ui = harness();
  ui.instance.start();
  const overview = ui.slots.get('overviewBilling');
  const writes = overview.writes.length;
  ui.changed();
  ui.changed();
  assert.equal(overview.writes.length, writes, 'drawn once for this block');
  // the page drew the Overview again: a new, empty place
  const fresh = fakeElement();
  ui.slots.set('overviewBilling', fresh);
  ui.changed();
  assert.match(fresh.innerHTML, /data-billing-slot="overviewBilling"/);
  // the page emptied the place it had
  fresh.innerHTML = '';
  ui.changed();
  assert.match(fresh.innerHTML, /data-billing-slot="overviewBilling"/);
  // a new block draws every place again
  const before = ui.slots.get('billingLine').writes.length;
  ui.push(session(block({ state: 'low', documents_left: 2, available_cents: 1600 })));
  assert.equal(ui.slots.get('billingLine').writes.length, before + 1);
  assert.match(ui.slots.get('billingLine').innerHTML, /2 documents/);
  // the same block again draws nothing
  ui.push(session(block({ state: 'low', documents_left: 2, available_cents: 1600 })));
  assert.equal(ui.slots.get('billingLine').writes.length, before + 1);
});

test('a block that cannot be read draws no figure in any place', () => {
  const ui = harness({ start: session(block({ price_cents: '800' })) });
  ui.instance.start();
  for (const [name, slot] of ui.slots) {
    assert.match(slot.innerHTML, /hidden><\/(span|div)>$/, name);
    assert.doesNotMatch(slot.innerHTML, /\$/, name);
  }
});

test('the script declares no name in the page\'s one global scope, so it runs beside app.js', () => {
  // app.js and billing.js are classic scripts sharing one global scope (CONTRACT D): a name of the page declared again at
  // this file's top level is a SyntaxError that stops it before it runs, and a function declared again in sloppy code
  // replaces the page's own. CU's guard (tests.test_frontend) found eleven of app.js's names declared here, and the
  // verifier of CB-r2-1-3 saw Chromium refuse the file ("Identifier 'SLOTS' has already been declared")
  const vm = require('node:vm');
  const read = name => fs.readFileSync(path.join(ROOT, 'studio', 'static', 'studio', name), 'utf8');
  const topLevel = text => [...text.matchAll(/^(?:const|let|var|class|(?:async\s+)?function\*?)\s+([A-Za-z_$][\w$]*)/gm)].map(match => match[1]);
  // the page's own names: every one app.js declares at its top level, and SLOTS (lane CU's app.js declares it too)
  const names = [...new Set([...topLevel(read('app.js')), 'SLOTS'])];
  assert.ok(names.length > 300 && names.includes('escapeHtml') && names.includes('UUID'), names.length);
  const page = vm.createContext({});
  vm.runInContext(names.map(name => `var ${name} = 'page';`).join('\n'), page, { filename: 'the page' });
  vm.runInContext(read('billing.js'), page, { filename: 'billing.js' });
  assert.deepEqual(vm.runInContext(`[${names.join(', ')}].filter(value => value !== 'page').length`, page), 0, 'every name of the page is its own still');
  // and none of its own is left in that scope, so a later script may declare any of them
  for (const name of ['createBilling', 'BILLING_URL', 'money', 'readBlock', 'noticesMarkup', 'KNOW']) {
    assert.equal(vm.runInContext(`typeof ${name}`, page), 'undefined', name);
  }
});

test('the script does nothing without the page\'s registry', () => {
  for (const registry of [undefined, null, {}, { api() {}, session() {} }]) {
    const instance = billing.createBilling({ registry, document: { addEventListener() { throw new Error('touched'); } }, location: { hash: '' } });
    assert.equal(instance.start(), false);
  }
});

// --- the Billing view -----------------------------------------------------------------------------------------------

test('the view reads GET /api/billing and draws the server\'s summary, ledger, bills and requests', async () => {
  const answer = billingPage({ ledger: everyRow(), bills: [bill({ state: 'paid', paid_cents: 1600 })], funds_requests: [request({ answered: true })] });
  const shown = harness({ hash: '#billing', answers: [{ status: 200, body: answer }] });
  shown.instance.start();
  const slot = fakeElement();
  const drawing = shown.views.get('billing').render(slot);
  assert.match(slot.innerHTML, /Loading billing…/);
  await drawing;
  assert.deepEqual(shown.calls.map(call => [call.url, call.options]), [[billing.BILLING_URL, undefined]]);
  const html = slot.innerHTML;
  assert.match(html, /<h1>Billing<\/h1><p class="billing-lead">What your practice pays for CPT Studio: one flat price of <b>\$8\.00<\/b> per document\. It covers every coding review of that document: the first one, and any after your answers, a retry, a date correction or an addendum\.<\/p>/);
  assert.match(html, /data-billing-figure="available">\$48\.00</);
  assert.equal((html.match(/<tr>/g) || []).length, 1 + everyRow().length + 1 + 1 + 1 + 1, 'header rows and one row for each entry');
  assert.match(html, /<a class="billing-button billing-quiet" href="\/api\/billing\/activity\.csv" download aria-label="Download the account activity as a spreadsheet file">Download<\/a>/);
  assert.match(html, /<td data-label="Month">November 2026<\/td>/);
  assert.match(html, /<td data-label="Payment">Recorded<\/td>/);
  assert.match(html, /<a href="#doc\/9d2c1f0e-0000-4000-8000-000000000003">Synthetic colonoscopy note<\/a>/);
  assert.match(html, /<td data-label="Document">A destroyed document<\/td>/);
  for (const line of billing.KNOW) assert.ok(html.includes(billing.escapeHtml(line)), line);
  // a request the server says is answered draws no "received your practice's request" notice; one not answered does
  assert.doesNotMatch(html, /data-billing-notice="request"/);
  assert.match(billing.requestsMarkup([request()]), /<td data-label="Payment">No payment recorded for it yet<\/td>/);
  const waiting = billing.viewMarkup(billing.readPage(billingPage({ billing: block({ funds_request: request() }) })));
  assert.match(waiting, /data-billing-notice="request"><p>CPT Studio received your practice&#x27;s request for \$80\.00 on 30 Nov 2026, 10:00 UTC\. It sends your practice the payment details\. Each payment it records shows in Account activity\.<\/p>/);
  const answered = billing.viewMarkup(billing.readPage(billingPage({ billing: block({ funds_request: request({ answered: true }) }) })));
  assert.doesNotMatch(answered, /data-billing-notice="request"/);
});

test('a request that no recorded payment names is never said to be waiting for its payment', () => {
  // an operator may record a payment that names no request (the console's choice is optional), and the request stays
  // unanswered beside the payment it led to (CB-r1-2-6): the page states only what the server knows, to every role
  const page = billing.readPage(billingPage({ billing: block({ balance_cents: 8000, funds_request: request() }),
    ledger: [row({ id: '2', kind: 'payment', text: 'Payment received', detail: 'Bank transfer, 2026-1130-A', document: null, amount_cents: 8000, balance_after_cents: 8000 }),
      row({ id: '1', kind: 'funds_requested', text: 'Funds requested', detail: '$80.00, asked by Dr. Owner', document: null, amount_cents: 0, balance_after_cents: null })],
    funds_requests: [request()] }));
  for (const canAct of [true, false]) {
    const view = billing.viewMarkup({ ...page, billing: { ...page.billing, can_act: canAct } });
    assert.doesNotMatch(view, /Waiting for the payment|once it records the payment|balance changes once/);
    assert.match(view, /<td data-label="Payment">No payment recorded for it yet<\/td>/);
    assert.match(view, /data-billing-notice="request"><p>CPT Studio received your practice&#x27;s request for \$80\.00 on 30 Nov 2026, 10:00 UTC\. It sends your practice the payment details\. Each payment it records shows in Account activity\.<\/p>/);
  }
  assert.match(billing.requestsMarkup([request({ answered: true })]), /<td data-label="Payment">Recorded<\/td>/);
});

test('an empty ledger says so', async () => {
  const shown = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage({ ledger: [] }) }] });
  shown.instance.start();
  const slot = fakeElement();
  await shown.views.get('billing').render(slot);
  assert.match(slot.innerHTML, /<p class="billing-empty">Nothing yet\. Your first upload or payment shows here\.<\/p>/);
});

test('an answer that arrives after the member left the view is never drawn', async () => {
  let release;
  const shown = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage(), wait: new Promise(resolve => { release = resolve; }) }] });
  shown.instance.start();
  const slot = fakeElement();
  const drawing = shown.views.get('billing').render(slot);
  shown.location.hash = '#documents';
  release();
  await drawing;
  assert.deepEqual(slot.writes.map(markup => /Loading billing/.test(markup)), [true]);
  // and a second render supersedes the first
  let releaseFirst;
  const twice = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage({ billing: block({ available_cents: 100 }) }), wait: new Promise(resolve => { releaseFirst = resolve; }) }, { status: 200, body: billingPage() }] });
  twice.instance.start();
  const place = fakeElement();
  const first = twice.views.get('billing').render(place);
  await twice.views.get('billing').render(place);
  releaseFirst();
  await first;
  assert.match(place.innerHTML, /\$48\.00/);
  assert.doesNotMatch(place.innerHTML, /\$1\.00/);
});

test('an answer naming another practice than the page shows is never drawn', async () => {
  const shown = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage({ workspace: OTHER_WORKSPACE }) }] });
  shown.instance.start();
  const slot = fakeElement();
  await shown.views.get('billing').render(slot);
  assert.match(slot.innerHTML, /This page shows another practice than the one you are signed in to\./);
  assert.doesNotMatch(slot.innerHTML, /\$/);
});

test('the view says why it could not be drawn: billing off, the server\'s sentence, or an answer it cannot read', async () => {
  const cases = [[{ status: 404, body: { error: 'Not found.' } }, /Billing is not on for this practice\./, false],
    [{ status: 503, body: { error: 'This could not be recorded, so nothing was shown.' } }, /This could not be recorded, so nothing was shown\./, true],
    [{ offline: true }, /The server could not be reached\./, true],
    [{ status: 200, body: { billing: block(), ledger: 'rows' } }, /The billing figures could not be read\./, true],
    [{ status: 200, body: billingPage({ billing: block({ state: 'great' }) }) }, /The billing figures could not be read\./, true],
    // "Try again" only where a second try can be answered otherwise (CB-r1-1-6): a limit, yes; another page build, or a
    // session that has ended, no - the same request gets the same answer
    [{ status: 429, body: { error: 'rate_limited', retry_after: 20 } }, /Too many requests in a short time\./, true],
    [{ status: 409, body: { error: 'CPT Studio was updated. Reload this page to continue.', error_code: 'client_outdated' } }, /CPT Studio was updated — reload the page to continue\./, false],
    [{ status: 401, body: { error: 'Sign in to continue.' } }, /Sign in to continue\./, false],
    [{ status: 401, body: { error: 'signed_out', reason: 'idle' } }, /Your session has ended\. Sign in again\./, false]];
  for (const [answer, sentence, again] of cases) {
    const shown = harness({ hash: '#billing', answers: [answer] });
    shown.instance.start();
    const slot = fakeElement();
    await shown.views.get('billing').render(slot);
    assert.match(slot.innerHTML, sentence);
    assert.equal(/data-billing-act="reload"/.test(slot.innerHTML), again);
    assert.doesNotMatch(slot.innerHTML, /\$\d/);
  }
});

test('Show more reads the next page by its cursor and appends it; a row already shown is not drawn twice', async () => {
  const first = billingPage({ ledger: [row({ id: 'a' }), row({ id: 'b' })], next: 'c/1+2 =' });
  const second = billingPage({ ledger: [row({ id: 'b' }), row({ id: 'c', text: 'Payment received', amount_cents: 8000, document: null })], next: null });
  const shown = harness({ hash: '#billing', answers: [{ status: 200, body: first }, { status: 200, body: second }] });
  shown.instance.start();
  const slot = fakeElement();
  await shown.views.get('billing').render(slot);
  assert.match(slot.innerHTML, /data-billing-act="more">Show more activity/);
  const { event, act } = clickOn({ billingAct: 'more' });
  shown.pageListeners.click[0](event);
  assert.equal(event.defaultPrevented, true);
  assert.equal(act.disabled, true);
  await settle();
  assert.equal(shown.calls[1].url, '/api/billing?before=c%2F1%2B2%20%3D');
  assert.equal((slot.innerHTML.match(/<tr>/g) || []).length, 1 + 3);
  assert.match(slot.innerHTML, /Payment received/);
  assert.doesNotMatch(slot.innerHTML, /data-billing-act="more"/);
});

test('a later page of another practice than the first page\'s is never drawn', async () => {
  const shown = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage({ next: 'c1' }) }, { status: 200, body: billingPage({ workspace: OTHER_WORKSPACE, ledger: [row({ id: 'x', text: 'Other practice row' })] }) }] });
  shown.instance.start();
  const slot = fakeElement();
  await shown.views.get('billing').render(slot);
  await shown.instance.moreActivity(fakeElement());
  assert.doesNotMatch(slot.innerHTML, /Other practice row/);
  assert.match(slot.innerHTML, /another practice/);
});

test('Show more under a newer block reads the view again: its acts, notices and figures are the server\'s newest', async () => {
  // lane BS builds the block, the bills and the newest requests afresh for every page, whatever its cursor; only the
  // ledger follows it: meanwhile the member was made a reviewer and a review was charged (CB-r3-1-3). The later page's
  // rows hold no such change, so the view is read again from its first page, the newest block set at once (CB-r4-0-1)
  const a = block({ held_cents: 0, available_cents: 5600, documents_left: 7 });
  const b = block({ held_cents: 0, balance_cents: -800, credit_used_cents: 800, available_cents: 800, documents_left: 1, state: 'low',
    can_act: false, funds_request: request() });
  const titled = (id, title) => row({ id, document: { id: DOC_ID, title } });
  const newest = billingPage({ billing: b, ledger: [titled('3', 'Synthetic note 3'), titled('2', 'Synthetic note 2')], next: 'c2', funds_requests: [request()] });
  let reread;
  const ui = harness({ hash: '#billing', start: session(a), answers: [
    { status: 200, body: billingPage({ billing: a, ledger: [titled('2', 'Synthetic note 2')], next: 'c1' }) },
    { status: 200, body: billingPage({ billing: b, ledger: [titled('1', 'Synthetic note 1')], funds_requests: [request()] }) },
    { status: 200, body: newest, wait: new Promise(resolve => { reread = resolve; }) }, { status: 200, body: newest }] });
  ui.instance.start();
  const slot = fakeElement();
  await ui.views.get('billing').render(slot);
  assert.match(slot.innerHTML, /data-billing-act="add-funds"/);
  const more = ui.instance.moreActivity(fakeElement());
  await settle();
  // while the first page is read again the acts already follow the newest block
  assert.match(slot.innerHTML, /Loading billing…/);
  assert.equal(ui.instance.state.block.can_act, false);
  assert.equal(ui.instance.openFunds(), false);
  reread();
  await more;
  assert.deepEqual(ui.calls.map(call => call.url), [billing.BILLING_URL, `${billing.BILLING_URL}?before=c1`, billing.BILLING_URL]);
  assert.doesNotMatch(slot.innerHTML, /data-billing-act="(?:add-funds|method)"/);
  for (const shown of [/data-billing-notice="read-only"/, /data-billing-notice="low"/, /data-billing-notice="request"/,
    /data-billing-figure="available">\$8\.00</, /Requests to add funds/, /Synthetic note 3[^]*Synthetic note 2/, /data-billing-act="more"/]) assert.match(slot.innerHTML, shown);
  assert.doesNotMatch(slot.innerHTML, /Synthetic note 1/, 'the first page read again, never the later one appended under it');
  assert.match(ui.slots.get('billingLine').innerHTML, /\$8\.00<\/b> available, 1 document</);
  // a late session carrying the first page's block is not the view's: the view is read again, and ends on the newest
  ui.push(session(a));
  await settle();
  assert.equal(ui.calls.length, 4);
  assert.equal(ui.instance.state.block.can_act, false);
});

test('a later page with newer figures reads the view again from its first page: no figure above rows that do not explain it', async () => {
  // GET /api/billing answered a $32.00 balance above its newest row, "Payment received +$40.00, balance after $32.00"; a
  // document's $8.00 charge then landed, and the later page (lane BS builds every page's block from the newest figures)
  // answered $24.00 above older rows: the summary and the ledger were two snapshots, and the -$8.00 row that explains
  // them was in neither (CB-r4-0-1). Read again, the newest row's balance after is the balance drawn
  const before = block({ balance_cents: 3200, held_cents: 0, credit_limit_cents: 4000, available_cents: 7200, documents_left: 9 });
  const after = block({ balance_cents: 2400, held_cents: 0, credit_limit_cents: 4000, available_cents: 6400, documents_left: 8 });
  const paid = row({ id: 'r8', kind: 'payment', text: 'Payment received', detail: 'Bank transfer, 2026-1130-A', document: null, amount_cents: 4000, balance_after_cents: 3200 });
  const older = row({ id: 'r7', balance_after_cents: -800 });
  const ui = harness({ hash: '#billing', start: session(before), answers: [
    { status: 200, body: billingPage({ billing: before, ledger: [paid], next: 'c1' }) },
    { status: 200, body: billingPage({ billing: after, ledger: [older], next: null }) },
    { status: 200, body: billingPage({ billing: after, ledger: [row({ id: 'r9', balance_after_cents: 2400 }), paid], next: 'c1' }) },
    { status: 200, body: billingPage({ billing: after, ledger: [older], next: null }) }] });
  ui.instance.start();
  const slot = fakeElement();
  await ui.views.get('billing').render(slot);
  await ui.instance.moreActivity(fakeElement());
  assert.deepEqual(ui.calls.map(call => call.url), [billing.BILLING_URL, `${billing.BILLING_URL}?before=c1`, billing.BILLING_URL]);
  const balance = /data-billing-figure="balance">([^<]*)</.exec(slot.innerHTML)?.[1];
  const newestAfter = /data-label="Balance after" class="billing-r">([^<]*)</.exec(slot.innerHTML)?.[1];
  assert.deepEqual([balance, newestAfter], ['$24.00', '$24.00']);
  // a session carrying that block reads nothing more, and a later page under the block the view drew is appended
  ui.push(session(after));
  await settle();
  assert.equal(ui.calls.length, 3);
  await ui.instance.moreActivity(fakeElement());
  assert.deepEqual(ui.calls.map(call => call.url).slice(3), [`${billing.BILLING_URL}?before=c1`]);
  assert.equal((slot.innerHTML.match(/<tr>/g) || []).length, 1 + 3);
});

test('a first page read again after a later page\'s newer figures that fails draws nothing of the older snapshot: it says why, with Try again', async () => {
  // CB-r5-0-1: the page's block is the later page's from the moment that page came (CB-r4-0-1, mutant s4c), so the first
  // page's summary, acts and rows are never drawn again beside it once the view's read fails - the places say the newest
  // block, the view says why the read failed and offers Try again, and Try again reads the view on the newest block
  const a = block({ balance_cents: 3200, held_cents: 0, credit_limit_cents: 4000, available_cents: 7200, documents_left: 9 });
  const b = block({ balance_cents: 2400, held_cents: 0, credit_limit_cents: 4000, available_cents: 6400, documents_left: 8, can_act: false });
  for (const [failure, sentence] of [[{ offline: true }, /The server could not be reached/],
    [{ status: 503, body: { error: 'This could not be recorded, so nothing was shown.' } }, /This could not be recorded, so nothing was shown\./],
    [{ status: 200, body: { billing: b } }, /The billing figures could not be read/]]) {
    const ui = harness({ hash: '#billing', start: session(a), answers: [
      { status: 200, body: billingPage({ billing: a, next: 'c1' }) },
      { status: 200, body: billingPage({ billing: b, ledger: [row({ id: '0' })], next: null }) }, failure,
      { status: 200, body: billingPage({ billing: b, next: 'c1' }) }] });
    ui.instance.start();
    const slot = fakeElement();
    await ui.views.get('billing').render(slot);
    await ui.instance.moreActivity(fakeElement());
    assert.equal(ui.calls.length, 3);
    assert.match(slot.innerHTML, sentence);
    assert.match(slot.innerHTML, /data-billing-act="reload">Try again/);
    assert.doesNotMatch(slot.innerHTML, /\$\d|<tr>|data-billing-act="(?:add-funds|method|more)"/);
    assert.match(ui.slots.get('billingLine').innerHTML, /\$64\.00<\/b> available, 8 documents/);
    const { event } = clickOn({ billingAct: 'reload' });
    ui.pageListeners.click[0](event);
    await settle();
    assert.equal(ui.calls.length, 4);
    assert.equal(/data-billing-figure="balance">([^<]*)</.exec(slot.innerHTML)?.[1], '$24.00');
    assert.doesNotMatch(slot.innerHTML, /data-billing-act="(?:add-funds|method)"/);
  }
});

test('a later page under the view\'s own block is appended: its block set as the page\'s, its bills and requests drawn', async () => {
  // the append path (CB-r3-1-3, CB-r4-0-1): a later page carrying the block the view drew joins its rows to the view's;
  // its block is set as the page's too - a session read since may have said otherwise, and the later page is the newest
  // answer - and its bills and requests are the server's newest lists
  const a = block({ balance_cents: 3100, available_cents: 3900, documents_left: 4 });
  const b = block();
  const ui = harness({ hash: '#billing', answers: [
    { status: 200, body: billingPage({ billing: b, next: 'c1' }) },
    { status: 200, body: billingPage({ billing: b, next: 'c1' }) },
    { status: 200, body: billingPage({ billing: b, ledger: [row({ id: '0' })], next: null, bills: [bill({ state: 'due' })], funds_requests: [request()] }) }] });
  ui.instance.start();
  const slot = fakeElement();
  await ui.views.get('billing').render(slot);
  ui.push(session(a));  // the view is read once for A, and answers B again
  await settle();
  ui.push(session(a));  // a new session of A: nothing more is read, and the places say A
  await settle();
  assert.equal(ui.calls.length, 2);
  assert.match(ui.slots.get('billingLine').innerHTML, /\$39\.00<\/b> available/);
  await ui.instance.moreActivity(fakeElement());
  assert.deepEqual(ui.calls.map(call => call.url).slice(2), [`${billing.BILLING_URL}?before=c1`], 'appended, not read again');
  assert.match(ui.slots.get('billingLine').innerHTML, /\$48\.00<\/b> available/, "the later page's block is the page's");
  assert.equal((slot.innerHTML.match(/<tr>/g) || []).length, 1 + 2 + 2 + 2, 'the two rows, the bill and the request');
  for (const shown of [/Monthly bills/, /Requests to add funds/]) assert.match(slot.innerHTML, shown);
});

test('a later page that fails keeps the rows shown and says why', async () => {
  const shown = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage({ next: 'c1' }) }, { status: 429, body: { error: 'rate_limited', retry_after: 20 } }] });
  shown.instance.start();
  const slot = fakeElement();
  await shown.views.get('billing').render(slot);
  await shown.instance.moreActivity(fakeElement());
  assert.match(slot.innerHTML, /Synthetic colonoscopy note/);
  assert.match(slot.innerHTML, /<p class="billing-error" role="alert">Too many requests in a short time\. Wait a moment and try again\.<\/p>/);
  assert.match(slot.innerHTML, /data-billing-act="more"/);
});

test('a later page whose failure a second try cannot change offers no Show more', async () => {
  // the next page answered "another page build": the rows shown stay and the sentence says why, and no "Show more"
  // sends the same request for the same answer (CB-r1-1-6); a limit keeps it (the test above)
  const shown = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage({ next: 'c1' }) },
    { status: 409, body: { error: 'CPT Studio was updated. Reload this page to continue.', error_code: 'client_outdated' } }] });
  shown.instance.start();
  const slot = fakeElement();
  await shown.views.get('billing').render(slot);
  await shown.instance.moreActivity(fakeElement());
  assert.match(slot.innerHTML, /Synthetic colonoscopy note/);
  assert.match(slot.innerHTML, /<p class="billing-error" role="alert">CPT Studio was updated — reload the page to continue\.<\/p>/);
  assert.doesNotMatch(slot.innerHTML, /data-billing-act="more"/);
});

test('a later page answered 404 (billing turned off) reads the view again, which says so and offers no act or figure', async () => {
  // a same-revision restart with billing off keeps the page's build, so the next page is answered 404 {"error": "Not
  // found."}, not 409 (CB-r5-1-1): the view's own read decides what a 404 says - as it does after an act's 404 - and the
  // old summary and its acts are never drawn above a bare "Not found."; while it runs the view says "Loading billing…"
  const off = { status: 404, body: { error: 'Not found.' } };
  const ui = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage({ next: 'c1' }) }, off, off] });
  ui.instance.start();
  const slot = fakeElement();
  await ui.views.get('billing').render(slot);
  assert.match(slot.innerHTML, /data-billing-act="add-funds"/);
  const drawn = slot.writes.length;
  await ui.instance.moreActivity(fakeElement());
  await settle();
  assert.deepEqual(ui.calls.map(call => call.url), [billing.BILLING_URL, `${billing.BILLING_URL}?before=c1`, billing.BILLING_URL]);
  assert.match(slot.innerHTML, /Billing is not on for this practice\./);
  const since = slot.writes.slice(drawn);
  assert.deepEqual(since.map(markup => /data-billing-view="(\w+)"/.exec(markup)?.[1]), ['message', 'message'], since.join('\n'));
  assert.ok(since.every(markup => !/data-billing-act=|data-billing-figure=|Not found\./.test(markup)), since.join('\n'));
});

test('a session with a newer block reads the view again once for that block, never for its own answer', async () => {
  const shown = harness({ hash: '#billing', answers: [{ status: 200, body: billingPage() }, { status: 200, body: billingPage({ billing: block({ balance_cents: 3200, available_cents: 4000, documents_left: 5 }) }) }] });
  shown.instance.start();
  const slot = fakeElement();
  await shown.views.get('billing').render(slot);
  assert.equal(shown.calls.length, 1, 'the view\'s own answer reads nothing again');
  const newer = block({ balance_cents: 3200, available_cents: 4000, documents_left: 5 });
  shown.push(session(newer));
  await settle();
  assert.equal(shown.calls.length, 2);
  assert.match(slot.innerHTML, /\$40\.00/);
  shown.push(session(newer));
  await settle();
  assert.equal(shown.calls.length, 2, 'the same block reads nothing more');
  // a session whose block differs from the view's answer again and again reads the view once for each block
  shown.push(session(block({ balance_cents: 3100 })));
  shown.push(session(newer));
  await settle(12);
  assert.ok(shown.calls.length <= 3, `bounded: ${shown.calls.length}`);
});

test('a session block that the view\'s own answer keeps disagreeing with reads the view once, not again and again', async () => {
  // the session says A; GET /api/billing says B each time it is read: one read for A, then none more for A
  const a = block({ balance_cents: 1000, available_cents: 1800, documents_left: 2, state: 'low' });
  const b = block({ balance_cents: 900, available_cents: 1700, documents_left: 2, state: 'low' });
  const answers = Array.from({ length: 6 }, () => ({ status: 200, body: billingPage({ billing: b }) }));
  const shown = harness({ hash: '#billing', answers });
  shown.instance.start();
  const slot = fakeElement();
  await shown.views.get('billing').render(slot);
  for (let turn = 0; turn < 4; turn += 1) {
    shown.push(session(a));
    await settle();
  }
  assert.equal(shown.calls.length, 2, `one read for the view, one for A: ${shown.calls.length}`);
});

test('a page loaded at #billing reads the view once, when the registry draws a view at once on its own address', async () => {
  // CU's registry may draw a view as it is registered while the page is on its address, and call a session listener at
  // once (CONTRACT D; app.js's registerView and onSession): that render inside setBlock reads the block, and setBlock
  // reads nothing more for it (CB-r2-1-2) - else two member.billing read records for one load, the first answer dropped
  const k = block();
  const k2 = block({ held_cents: 0, available_cents: 5600, documents_left: 7 });
  const page = (text, billingValue = k) => ({ status: 200, body: billingPage({ billing: billingValue, ledger: [row({ text })] }) });
  const shown = harness({ hash: '#billing', drawsAtOnce: true, answers: [page('first answer'), page('second answer')] });
  shown.instance.start();
  await settle();
  assert.deepEqual(shown.calls.map(call => call.url), [billing.BILLING_URL]);
  assert.match(shown.viewPlace.innerHTML, /first answer/);
  // the shell says K and the view's answer K2: a later session of K reads the view once more, then not again (C29)
  const later = harness({ hash: '#billing', drawsAtOnce: true, start: session(k), answers: Array.from({ length: 4 }, () => page('K2', k2)) });
  later.instance.start();
  await settle();
  const atLoad = later.calls.length;
  for (let turn = 0; turn < 3; turn += 1) {
    later.push(session(k));
    await settle();
  }
  assert.deepEqual([atLoad, later.calls.length - atLoad], [1, 1]);
  // a page loaded at the Overview reads nothing
  const overview = harness({ hash: '#workspace', drawsAtOnce: true });
  overview.instance.start();
  await settle();
  assert.equal(overview.calls.length, 0);
});

test('a session the page hands again keeps the newer block an answer served since, in every place', async () => {
  // CU's registry hands its cached session again whenever it draws a billing place (notifySession: the Overview, the
  // upload dialog) until a read replaces it (CB-r3-1-0): GET /api/billing's block after a payment, or after the role
  // was lowered, and an act's own answer are newer, so every place keeps them; a NEW session (a read) applies as before
  const atLoad = session(block({ balance_cents: -1600, held_cents: 0, credit_used_cents: 1600, available_cents: 0,
    documents_left: 0, state: 'paused', paused: 'funds', can_upload: false }));
  const paid = block({ balance_cents: 6400, held_cents: 0, credit_limit_cents: 4000, credit_used_cents: 0,
    available_cents: 10400, documents_left: 13, state: 'ok', paused: null, can_upload: true });
  const owner = session(block({ balance_cents: 0, held_cents: 0, available_cents: 1600, documents_left: 2, state: 'low' }));
  const reviewer = block({ balance_cents: 0, held_cents: 0, available_cents: 1600, documents_left: 2, state: 'low', can_act: false });
  for (const [start, newer] of [[atLoad, paid], [owner, reviewer]]) {
    const ui = harness({ hash: '#billing', start, drawsAtOnce: true, answers: [{ status: 200, body: billingPage({ billing: newer }) }] });
    ui.instance.start();
    await settle();
    assert.deepEqual(ui.calls.map(call => call.url), [billing.BILLING_URL]);
    assert.deepEqual(ui.instance.state.block, newer);
    // the member opens the Overview: CU draws #overviewBilling afresh and hands the same session object again
    ui.location.hash = '#workspace';
    ui.slots.get('overviewBilling').innerHTML = '';
    ui.listeners.forEach(fn => fn(start));
    assert.equal(ui.slots.get('overviewBilling').innerHTML, billing.slotMarkup('overviewBilling', newer), 'drawn at once');
    ui.changed();
    await settle();
    assert.deepEqual(ui.instance.state.block, newer, 'the cached session did not take the newer block back');
    for (const name of billing.SLOTS) assert.equal(ui.slots.get(name).innerHTML, billing.slotMarkup(name, newer), name);
    assert.equal(ui.instance.openFunds(), newer.can_act === true, 'Add funds opens only as the newer block allows');
    assert.equal(ui.calls.length, 1, 'nothing read again');
    const later = session(block({ balance_cents: 5600, held_cents: 0, credit_limit_cents: 4000, available_cents: 9600, documents_left: 12 }));
    ui.push(later);
    assert.deepEqual(ui.instance.state.block, later.billing, 'a new session is applied');
  }
  // a switch confirmed, then the cached session handed again: the switch stays
  const switched = harness({ answers: [{ status: 200, body: { billing: monthly(), message: 'Your method is now pay as you go.' } }] });
  switched.instance.start();
  await switched.instance.switchMethod('monthly', fakeElement());
  const cached = switched.registry.session();
  switched.listeners.forEach(fn => fn(cached));
  assert.deepEqual(switched.instance.state.block, monthly());
  assert.match(switched.slots.get('billingLine').innerHTML, /Pay as you go/);
});

test('a session with a new block while another view is shown reads nothing', async () => {
  const shown = harness({ hash: '#workspace' });
  shown.instance.start();
  shown.push(session(block({ balance_cents: 100 })));
  await settle();
  assert.equal(shown.calls.length, 0);
});

// --- the page's clicks and forms ------------------------------------------------------------------------------------

test('Add funds from the Overview opens the Billing view and the dialog; other clicks are not the script\'s', () => {
  const ui = harness({ hash: '#workspace' });
  ui.instance.start();
  const { event } = clickOn({ billingAct: 'add-funds' });
  ui.pageListeners.click[0](event);
  assert.equal(event.defaultPrevented, true);
  assert.equal(ui.location.hash, 'billing');
  assert.equal(ui.appended[0].open, true);
  const close = clickOn({ billingAct: 'close' });
  ui.pageListeners.click[0](close.event);
  assert.equal(ui.appended[0].open, false);
  const other = { defaultPrevented: false, preventDefault() { this.defaultPrevented = true; }, target: { closest: () => null } };
  ui.pageListeners.click[0](other);
  assert.equal(other.defaultPrevented, false);
  // a form that is not the script's (the upload form) is left to the page
  const upload = { defaultPrevented: false, preventDefault() { this.defaultPrevented = true; }, target: { closest: () => null } };
  ui.pageListeners.submit[0](upload);
  assert.equal(upload.defaultPrevented, false);
});

test('"See the bill" brings the Monthly bills into view and focuses their heading, from the Billing view or another', async () => {
  // an overdue bill's notice links to #billing: on the view itself a link to its own address does nothing, and the bill
  // is drawn below the account activity (CB-r2-1-3). The script takes the click: on #billing it brings the Monthly bills
  // into view and focuses their heading; elsewhere it opens the view, and does so once that view is drawn
  const overdue = monthly({ state: 'paused', paused: 'bill_overdue', can_upload: false, unpaid_bill: bill({ period: '2026-10-01', state: 'overdue', due_on: '2026-11-15', pauses_on: '2026-11-30' }) });
  assert.match(billing.noticesMarkup(overdue), /<a href="#billing" data-billing-act="bills">See the bill<\/a>/);
  const answer = () => ({ status: 200, body: billingPage({ billing: overdue, ledger: everyRow(), bills: [bill({ period: '2026-10-01', state: 'overdue' })] }) });
  const viewSlot = log => {
    const slot = fakeElement();
    const heading = { setAttribute: (name, value) => log.push(['attribute', name, value]), focus: options => log.push(['focus', options]) };
    slot.querySelector = selector => (selector === '.billing-bills' && slot.innerHTML.includes('billing-bills')
      ? { scrollIntoView: options => log.push(['scroll', options]), querySelector: inner => (inner === 'h2' ? heading : null) } : null);
    return slot;
  };
  const shown = [['attribute', 'tabindex', '-1'], ['scroll', { block: 'start' }], ['focus', { preventScroll: true }]];
  for (const hash of ['#billing', '#workspace']) {
    const log = [];
    const ui = harness({ hash, start: session(overdue), answers: [answer(), answer()] });
    ui.instance.start();
    const slot = viewSlot(log);
    if (hash === '#billing') await ui.views.get('billing').render(slot);
    const { event } = clickOn({ billingAct: 'bills' });
    ui.pageListeners.click[0](event);
    assert.equal(event.defaultPrevented, true, hash);
    if (hash === '#workspace') {
      assert.deepEqual([ui.location.hash, log], ['billing', []], 'the view is opened, and nothing scrolled before it is drawn');
      ui.location.hash = '#billing';  // the page's route to the view
      await ui.views.get('billing').render(slot);
    }
    assert.deepEqual(log, shown, hash);
    // a later drawing of the view that no click led to brings nothing into view
    await ui.views.get('billing').render(slot);
    assert.deepEqual([log.length, ui.calls.length], [3, 2], hash);
  }
  // the act opens the view from elsewhere for Add funds as before: the hash is written once, by one line of the script
  const funds = harness({ hash: '#workspace' });
  funds.instance.start();
  const { event } = clickOn({ billingAct: 'add-funds' });
  funds.pageListeners.click[0](event);
  assert.deepEqual([funds.location.hash, funds.appended[0].open], ['billing', true]);
});

test('the Add funds form, submitted, sends its request and never posts the page anywhere', async () => {
  const ui = harness({ answers: [{ status: 201, body: funds() }] });
  ui.instance.start();
  ui.instance.openFunds();
  const form = fakeForm({ other: '200' });
  const event = { defaultPrevented: false, preventDefault() { this.defaultPrevented = true; }, target: form };
  ui.pageListeners.submit[0](event);
  assert.equal(event.defaultPrevented, true);
  await settle();
  assert.deepEqual(ui.calls.map(call => [call.url, call.options.json.amount_cents]), [[billing.FUNDS_URL, 20000]]);
  assert.match(billing.fundsMarkup(block(), null), /^<form class="billing-dialog-form" method="dialog" data-billing-form="funds" novalidate>/);
  assert.doesNotMatch(billing.fundsMarkup(block(), null), /action=|formaction|target=/);
});

// --- what reaches the page ------------------------------------------------------------------------------------------

test('text from the server is escaped wherever it is drawn, and only a document id that is a UUID is linked', () => {
  const evil = '<img src=x onerror=alert(1)>"\'`&';
  const html = billing.ledgerRow(row({ text: evil, detail: evil, document: { id: 'javascript:alert(1)', title: evil } }))
    + billing.requestsMarkup([request({ by: evil })])
    + billing.noticesMarkup(block({ funds_request: request({ by: evil }) }));
  assert.doesNotMatch(html, /<img|onerror=alert\(1\)>|javascript:/);
  assert.ok(html.includes('&lt;img src=x onerror=alert(1)&gt;&quot;&#x27;&#x60;&amp;'));
  assert.doesNotMatch(billing.ledgerRow(row({ document: { id: `${DOC_ID}"><b>`, title: 'x' } })), /<a /);
  assert.match(billing.ledgerRow(row({ document: { id: DOC_ID.toUpperCase(), title: 'x' } })), new RegExp(`<a href="#doc/${DOC_ID}">`));
});

test('every word the script draws passes the denylist, the word "credit" only in its two phrases', () => {
  const hits = [];
  const credit = [];
  for (const markup of everyMarkup()) {
    for (const text of domTexts(markup)) {
      hits.push(...domHits(text));
      const rest = CREDIT_PHRASES.reduce((value, phrase) => value.replace(phrase, ' '), text);
      if (/credit/i.test(rest)) credit.push(text);
    }
  }
  assert.deepEqual(hits, []);
  assert.deepEqual(credit, []);
  // a phrase is read whole, as lane RL's reader reads it (CB-r4-2-1): the server's ledger text is one of the two
  for (const text of ['Your credit limits', 'credit limited', 'credit limitation', 'Reusing credit: $8.00 of $16.00.']) {
    assert.notDeepEqual(domHits(text), [], text);
    assert.match(CREDIT_PHRASES.reduce((value, phrase) => value.replace(phrase, ' '), text), /credit/i, text);
  }
  for (const text of ['Credit limit changed by CPT Studio', 'Using credit: $8.00 of $16.00.', 'Your credit limit']) assert.deepEqual(domHits(text), [], text);
});

test('the words no practice reads: no card, no payment company, no cost, no preview', () => {
  // a company is named by none (R4-5: no payment company exists), "payment company" among them (CB-r2-2-6)
  const banned = /\bcards?\b|provider|payment service|\bcompan(?:y|ies)\b|checkout|\bcosts?\b|preview|test mode|sales tax is|1 Dec 2026|credits|tokens?\b|\bmodels?\b/i;
  const found = [];
  for (const markup of everyMarkup()) for (const text of domTexts(markup)) if (banned.test(text)) found.push(text);
  assert.deepEqual(found, []);
});

test('the two method cards state the rules the server applies: below zero on credit, and the balance first', () => {
  // the lead's R4-3: a prepaid balance may go below zero, down to its credit limit; lane BC: a pay-as-you-go document
  // is taken from the balance when what it holds beyond the holds covers the price, else added to the bill
  // (CB-r3-2-4, CB-r3-0-1). The cards say so beside the summary that does, never an absolute "You pay before."
  const words = (one, method) => new RegExp(`data-billing-method="${method}">.*?<p class="billing-small">([^<]*)</p>`)
    .exec(billing.methodsMarkup(one))[1];
  const credit = 'You pay before, though your balance may go below zero, down to your credit limit. ';
  const first = 'Each document is added to a monthly bill, which closes at the end of each month (UTC). Your balance, less anything held for running reviews, is used first when that covers the price, before anything is added to the bill.';
  // (a) a new prepaid practice, nothing paid: $16.00 available on the tier's limit, and after both documents -$16.00
  const fresh = block({ balance_cents: 0, held_cents: 0, credit_limit_cents: 1600, available_cents: 1600, documents_left: 2, state: 'low' });
  const spent = block({ balance_cents: -1600, held_cents: 0, credit_limit_cents: 1600, credit_used_cents: 1600, available_cents: 0,
    documents_left: 0, state: 'paused', paused: 'funds', can_upload: false });
  for (const one of [fresh, spent, block()]) assert.ok(words(one, 'prepaid').startsWith(credit), words(one, 'prepaid'));
  // an own $0 limit (no document admitted under it goes below zero, C52), and a monthly practice (shown no limit, C8)
  for (const one of [block({ held_cents: 0, credit_limit_cents: 0, available_cents: 4000, documents_left: 5 }), monthly(), monthly({ balance_cents: 1600 })]) {
    assert.ok(words(one, 'prepaid').startsWith('You pay before. Each payment'), words(one, 'prepaid'));
    assert.doesNotMatch(words(one, 'prepaid'), /may go below zero|credit/);
  }
  // (b) a monthly practice with a $16.00 bonus, one still holding a prepaid document, and every other block
  for (const one of [monthly({ balance_cents: 1600, bill: bill({ documents: 0, amount_cents: 0 }) }), monthly({ balance_cents: 800, held_cents: 800 }),
    monthly(), fresh, block()]) assert.equal(words(one, 'monthly'), `You pay after. ${first}`);
  // in the views the finding names, the card and the summary beside it now say one rule
  const view = one => domTexts(billing.viewMarkup(billing.readPage(billingPage({ billing: one })))).join(' ');
  assert.match(view(fresh), /Your balance may go below zero, down to your credit limit[^]*You pay before, though your balance may go below zero/);
  const bonus = view(monthly({ balance_cents: 1600, bill: bill({ documents: 0, amount_cents: 0 }) }));
  assert.match(bonus, /Your balance of \$16\.00 is used first when it covers the price, before anything is added to the bill\./);
  assert.ok(bonus.includes(first), bonus);
  assert.doesNotMatch(bonus, /each month \(UTC\)\.(?! Your balance, less anything held)/);
});

test('the design\'s billing sentences are covered or reworded (PLAN 3.2; billing-spec Appendix A, R4-5, R4-7)', () => {
  const all = everyMarkup().map(markup => domTexts(markup).join(' ')).join('\n');
  const covered = [
    // the sidebar (C:227)
    'Pay as you go, $8.00 a document', 'available, 6 documents', 'available, no upload possible',
    // the notices (C:280-282), as the plan's R4-14 words them
    'Uploads, and retries of documents not yet charged, are paused.', 'What is available is low: 1 document left.',
    "Only your practice's owners can add funds, and not while the practice is closed.",
    // the Billing view's lead and read-only notice (C:290-291)
    'What your practice pays for CPT Studio: one flat price of', 'It covers every coding review of that document: the first one, and any after your answers, a retry, a date correction or an addendum.',
    "Only your practice's owners can add funds or change the method, and not while the practice is closed. You can read everything here.",
    "Only your practice's owners can change how it pays, and not while the practice is closed. You can read everything here.",
    // the prepaid card (C:292)
    'Available', 'enough for 6 documents', 'not enough for one document', 'Balance', 'Held for running reviews',
    'The price of a document is held when you upload it. It is taken the first time one of its coding reviews finishes, and released if a review cannot finish.',
    // the pay-as-you-go card (C:293)
    "On this month's bill $16.00 2 documents", 'is used first when it covers the price, before anything is added to the bill.',
    // how you pay (C:295)
    'How you pay', 'The price is the same with both. You choose when you pay.', 'Your method', 'Switch to this',
    'You pay before.', 'You pay after. Each document is added to a monthly bill',
    // the account activity (C:296-299)
    'Account activity', 'Download', 'When', 'What', 'Amount', 'Balance after', 'on the monthly bill', 'none',
    'Nothing yet. Your first upload or payment shows here.',
    // what to know (C:300)
    'You are charged once per document, the first time one of its coding reviews finishes, whatever it found.',
    'Once a document is charged, its later coding reviews are free: after your answers, a retry, a date correction or an addendum.',
    'You are not charged when a coding review cannot finish',
    'A bonus or a refund from CPT Studio shows in the list above, with its reason.',
    // Add funds (C:303-307)
    'Add funds', 'Prepaid balance, $8.00 per document', 'Or another amount, in dollars', 'A multiple of $8.00',
    'Nothing is paid on this site. CPT Studio receives your request and sends your practice the payment details.',
    // the upload (C:432-433)
    'The price of this document is $8.00.', 'It is added to your monthly bill the first time one of its coding reviews finishes.',
    'Add funds in Billing first.',
    // the switch (C:471)
    'Switch to pay as you go? The price stays $8.00 per document.', 'Switch to a prepaid balance? The price stays $8.00 per document.',
    // the lead's R4-3 and R4-4
    'Using credit: $8.00 of $0.00.', 'Your credit limit', 'There is no sales tax: the price is the whole price.',
    // the rewordings BUILD.md section 4 names, each as the page writes it
    'Documents already charged go on as before.', 'On your monthly bill:',
    "This month's bill closes at the end of the month (UTC) and is due on 15 December 2026.",
    'If it is still not paid in full on 30 December 2026 (UTC), uploads pause from that day while it is not.',
    'Uploads stay paused while any bill past its pause date is not paid in full.',
    'See the bill', "Ask one of your practice's owners about the bill, unless the practice is closed.", 'Uploads are paused. What is available is',
    'and the price of one document is', 'Your balance of $16.00 is used first when it covers the price.',
    'It is held when you upload, taken the first time one of its coding reviews finishes, and released if a review cannot finish.',
    'whatever it found.', 'or when it is stopped before it finishes.', 'A document reviewed before billing started is never charged.',
    'Nothing is paid on this site: CPT Studio records each payment it receives, by bank transfer or check.',
    `Each payment it records ${REPAY}`, `Each payment CPT Studio records ${REPAY}`, `Your next payment ${REPAY}`,
    "This month's bill is $16.00, due on 15 December 2026.", 'Document',
    // a request sent again at once, with its kept key, reaches the same request; a confirmed new request, a move or a
    // reload ends the key (C17), so the sentence promises only the resend it asks for (CB-r3-2-3)
    'The server did not confirm the request. Send it again now: it reaches the same request.',
  ];
  const missing = covered.filter(sentence => !all.includes(sentence));
  assert.deepEqual(missing, []);
  // the charge rule as the server applies it (CB-r1-2-0): no review is called free unless its document is charged, and
  // no sentence ties the charge to a document's first review (a retry after a failed first review is charged)
  assert.doesNotMatch(all, /(?<!Once a document is charged, its )later coding reviews[^.]*free/i);
  assert.doesNotMatch(all, /its first coding review/);
});

test('the charge rule as the server applies it: the first of a document\'s reviews to finish is charged, a retry included', () => {
  // round 1 could not finish (not charged), the retry finished (charged): the view that lists both never calls the
  // retry free (CB-r1-2-0)
  const page = billing.readPage(billingPage({ ledger: [
    row({ id: '2', at: '2026-11-30T11:00:00Z' }),
    row({ id: '1', kind: 'not_charged', text: 'Not charged', detail: 'The coding review could not finish.', amount_cents: 0, balance_after_cents: null })] }));
  const text = domTexts(billing.viewMarkup(page)).join(' ');
  assert.match(text, /You are charged once per document, the first time one of its coding reviews finishes, whatever it found\./);
  assert.match(text, /Once a document is charged, its later coding reviews are free: after your answers, a retry, a date correction or an addendum\./);
  assert.doesNotMatch(text, /(?<!Once a document is charged, its )later coding reviews[^.]*free/i);
});
