'use strict';
// The lead's D817 (repair 17) in real Chromium (tests/test_room_browser.py runs it and judges each run). Each group prints
// one 'RESULT <json>' line a run, then 'DONE':
//   ROOM      (A) the controls on the screen a moment before each draw of a bulk document's page, and after it: the reading
//             page a route drew, then its poll drawing the card (held, busy, unsure); the Stop's own read drawing the card
//             it leaves; the documents list, then a route to the card; the card refused as it waits no more, the reading,
//             then the poll drawing it back under a heading of another height - every width from 320 to 1440 px in steps
//             of 20 and the findings' own sizes (phones with touch), minimum fonts 0, 16 and 18
//   PRESSES   (A) at the findings' sizes a press aimed at what stood there: the Stop's centre ~120 ms after the poll's draw; a
//             slow double tap (a phone: 450 ms) or double click (a desktop: 600 ms, each click count 1) on the Stop or on
//             a list row - what it sent and what the card's box holds after it
//   ROUNDS    (A) six rounds of Don't code it refused as it waits no more (and of Read again) and the poll drawing the card
//             back: each round's room and where Code it stands
//   UNDO      (B) a pressed suggestion put back by Undo, Redo or its digits typed again, then Code it
//   RECORDS   (C) the record of a press: a chip's fill on an earlier drawing; a key refused on the page, then a click
//   TRANSLATE (D) Chrome's page translation simulated - each text node replaced by <font style="vertical-align: inherit;">
//             <font>...</font></font>, again after each write of the page (at once, or 300 ms later), translate="no" and
//             the notranslate class honoured as Chrome does - then the card's ordinary sends
//   MIDNIGHT  (E) a date typed before local midnight as the person's tomorrow, pressed after it (UTC-8, UTC+13)
//   ACTS      (G) Don't code it and Read again: the record of their press
// The real page - the dev preview server's shell, app.js, billing.js, bulk.js - its documents answered from the server's
// JSON the module made (argv[3]), nothing of the page stubbed. Synthetic data only; nothing beyond 127.0.0.1.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { chromium } = require(process.env.CPT_VERIFY_PLAYWRIGHT || '/opt/meddoc-pro/node_modules/playwright');
const bulk = require(path.join(__dirname, '..', '..', 'studio', 'static', 'studio', 'bulk.js'));  // the box's own reader

const BASE = process.argv[2];
const DOCS = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const A = DOCS.waiting.id;
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
// how long a page is waited for: only a full machine takes this long, and what is drawn is judged, never when
const WAIT = 30000;
const as = (doc, id) => ({ ...JSON.parse(JSON.stringify(doc)), id });
const only = (name, list) => (process.env[name] ? list.filter(item => process.env[name].split('|').includes(String(item))) : list);
const STOP = '[data-action="stop"]';
const CARD = '[data-date-card]';
const ROW = n => `9e000000-0000-4000-8000-${String(n).padStart(12, '0')}`;
const REACH = 16;  // a finger's reach: the rule's own (D817 (A)), written out
const KEPT = 12;  // the room after a route kept from the pressed point with this much around it (D827 (D)), written out
const SENDS = new Set(['pick', 'own', 'code', 'skip', 'again', 'stop', 'resume', 'retry']);
let fresh = 0;
const nextFresh = () => DOCS.fresh[fresh++];

// a context of the device, with Chrome's minimum font size in a profile of its own when ``font`` is given
async function context(browser, touch, font = 0, extra = {}) {
  const options = { viewport: { width: touch ? 390 : 1280, height: touch ? 844 : 900 }, isMobile: touch, hasTouch: touch, ...extra };
  if (!font) {
    const ctx = await browser.newContext(options);
    return { ctx, close: () => ctx.close() };
  }
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'd817-'));
  fs.mkdirSync(path.join(dir, 'Default'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'Default', 'Preferences'), JSON.stringify({ webkit: { webprefs: { minimum_font_size: font } } }));
  const ctx = await chromium.launchPersistentContext(dir, { channel: 'chromium', headless: true, ...options });
  return { ctx, close: async () => { await ctx.close(); fs.rmSync(dir, { recursive: true, force: true }); } };
}

// A page of the context: each read of a document answered by s.serve(id) - or held while a gate the run opened waits;
// each act the page sends noted (s.sent), answered by s.dates(item); the documents list 24 rows of the waiting document
async function stage(ctx, size = null) {
  const page = await ctx.newPage();
  if (size) await page.setViewportSize({ width: size[0], height: size[1] });
  const s = { page, sent: [], gates: [], errors: [], reads: 0, delay: 0, serve: id => ({ status: 200, body: as(DOCS.waiting, id) }),
    dates: item => ({ results: [{ id: item.id, outcome: 'refused', error: 'Synthetic.' }] }) };
  page.on('pageerror', error => s.errors.push(String(error)));
  await page.route(u => /^\/api\/encounters\/[0-9a-f-]{36}$/.test(new URL(u).pathname), async route => {
    if (route.request().method() !== 'GET') return route.fallback();
    s.reads += 1;
    const gate = s.gates.shift();
    if (gate) {
      gate.arrived = true;
      await gate.promise;
    }
    if (s.delay) await sleep(s.delay);
    const answer = s.serve(new URL(route.request().url()).pathname.split('/').pop());
    return route.fulfill({ status: answer.status, contentType: 'application/json', body: JSON.stringify(answer.body) });
  });
  await page.route(u => new URL(u).pathname === '/api/encounters' && new URL(u).searchParams.get('list') === 'documents', async route => {
    const own = await (await route.fetch({ maxRetries: 3 })).json();
    const row = (DOCS.list.encounters || []).find(item => item.id === A) || (DOCS.list.encounters || [])[0];
    const rows = Array.from({ length: 24 }, (_, n) => ({ ...row, id: ROW(n + 1), title: `Synthetic note ${n + 1}` }));
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ...own, encounters: rows, next: null, total: rows.length }) });
  });
  await page.route(u => new URL(u).pathname === '/api/bulk/dates', async route => {
    const item = JSON.parse(route.request().postData()).items[0];
    s.sent.push(item);
    const answer = await s.dates(item);
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(answer) });
  });
  await page.route(u => /^\/api\/encounters\/[0-9a-f-]{36}\/(stop|resume|retry)$/.test(new URL(u).pathname), route => {
    if (route.request().method() !== 'POST') return route.fallback();
    s.sent.push({ act: new URL(route.request().url()).pathname.split('/').pop() });
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(DOCS.stop) });
  });
  return s;
}
function gate(list) {
  let open;
  const item = { arrived: false, promise: new Promise(resolve => { open = resolve; }) };
  item.open = () => open();
  list.push(item);
  return item;
}
async function until(test, ms = WAIT) {
  for (const start = Date.now(); Date.now() - start < ms;) {
    if (await test()) return true;
    await sleep(15);
  }
  return false;
}
const within = (promise, ms, what) => Promise.race([promise, sleep(ms).then(() => { throw new Error(`${what}: no end within ${ms} ms`); })]);
const has = (page, selector) => page.evaluate(sel => Boolean(document.querySelector(sel)), selector);
const acts = s => s.sent.map(item => (item.service_date ? 'code' : item.leave_out ? 'skip' : item.read_again ? 'again' : item.act || 'other'));
const centre = box => [box.x + box.width / 2, box.y + box.height / 2];
const boxOf = (page, selector) => page.locator(selector).first().boundingBox({ timeout: WAIT });
// D827 (D): the point ``move`` px from ``point`` toward the nearest control that fills or sends (its nearest edge or corner),
// as round 18's card lens moved its second taps
async function toward(page, point, move) {
  const near = await page.evaluate(([x, y, kinds]) => [...document.querySelectorAll('#main button, #main input, #main a[href]')].map(el => {
    const r = el.getBoundingClientRect();
    const act = el.getAttribute('data-card') || '';
    const kind = act === 'pick' && el.getAttribute('data-chosen') === 'own' ? 'own' : act || el.getAttribute('data-action') || el.id;
    const dx = x < r.left ? r.left - x : x > r.right ? x - r.right : 0;
    const dy = y < r.top ? r.top - y : y > r.bottom ? y - r.bottom : 0;
    return { kind, dist: Math.hypot(dx, dy), ux: x < r.left ? 1 : x > r.right ? -1 : 0, uy: y < r.top ? 1 : y > r.bottom ? -1 : 0, w: r.width };
  }).filter(c => kinds.includes(c.kind) && c.w > 0).sort((a, b) => a.dist - b.dist)[0], [point[0], point[1], [...SENDS]]);
  if (!near) return point;
  const [ux, uy] = [near.ux, near.uy || (near.ux ? 0 : 1)];
  const len = Math.hypot(ux, uy) || 1;
  return [point[0] + (ux / len) * move, point[1] + (uy / len) * move];
}
// a touch at ``[x, y]`` with a contact radius (Chromium's touch adjustment reads it), by CDP
async function touchAt(page, [x, y], radius) {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y, radiusX: radius, radiusY: radius }] });
  await sleep(40);
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  await cdp.detach().catch(() => {});
}
async function tap(page, touch, [x, y], count = 1) {
  if (touch) await page.touchscreen.tap(x, y);
  else {
    await page.mouse.move(x, y);
    await page.mouse.down({ clickCount: count });
    await page.mouse.up({ clickCount: count });
  }
}
// every control on the page with its kind and place (as bulk.js reads them), visible only
const controls = page => page.evaluate(() => [...document.querySelectorAll('#main button, #main input, #main select, #main textarea, #main a[href]')]
  .filter(el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden'; })
  .map(el => {
    const r = el.getBoundingClientRect();
    const act = el.getAttribute('data-card') || '';
    const kind = act === 'pick' && el.getAttribute('data-chosen') === 'own' ? 'own' : act || (el.id === 'needDate' ? 'box' : '')
      || el.getAttribute('data-action') || el.id || el.tagName;
    return { kind, id: el.id || '', x: r.x, y: r.y, w: r.width, h: r.height };
  }));
// a control that fills or sends standing within REACH of where one of another kind stood on the screen a moment before
function stand(before, after, [width, height]) {
  const seen = before.map(b => ({ ...b, x1: Math.max(0, b.x), y1: Math.max(0, b.y), x2: Math.min(width, b.x + b.w), y2: Math.min(height, b.y + b.h) }))
    .filter(b => b.x2 > b.x1 && b.y2 > b.y1);
  return after.filter(a => SENDS.has(a.kind) && a.y < height && a.y + a.h > 0).flatMap(a => seen.filter(b => b.kind !== a.kind
    && Math.min(a.x + a.w, b.x2 + REACH) > Math.max(a.x, b.x1 - REACH) && Math.min(a.y + a.h, b.y2 + REACH) > Math.max(a.y, b.y1 - REACH))
    .map(b => `${a.kind}${a.id ? `#${a.id}` : ''}@${Math.round(a.x)},${Math.round(a.y)} near ${b.kind}${b.id ? `#${b.id}` : ''}@${Math.round(b.x1)},${Math.round(b.y1)}`));
}
const cardDrawn = page => has(page, `${CARD} [data-card="skip"]`);
const card = page => page.evaluate(() => {
  const el = document.querySelector('[data-date-card]');
  return el ? { draw: Number(el.getAttribute('data-draw')), box: el.querySelector('#needDate')?.value ?? null,
    code: el.querySelector('#needCode')?.textContent ?? null, own: el.querySelector('#needOwn')?.textContent ?? null,
    status: el.querySelector('#needStatus')?.textContent ?? null } : null;
});
// a read the page makes as its poll does (loadDocument, silent): the tab back online
const pageRead = page => page.evaluate(() => window.dispatchEvent(new Event('online')));

// --- ROOM: the transitions --------------------------------------------------------------------------------------------
async function readingThen(s, next, press = null) {
  s.serve = () => ({ status: 200, body: DOCS.reading });
  await s.page.goto(`${BASE}/#doc/${A}`);
  await s.page.waitForSelector(STOP, { timeout: WAIT });
  await sleep(100);
  const read = gate(s.gates);
  await pageRead(s.page);
  if (!(await until(() => read.arrived, WAIT))) throw new Error('the page read nothing');
  const before = await controls(s.page);
  const point = centre(await boxOf(s.page, STOP));
  s.serve = () => ({ status: 200, body: next });
  read.open();
  if (!(await until(() => cardDrawn(s.page), WAIT))) throw new Error('no card drawn');
  if (press) await press(point);
  await sleep(120);
  return { before, after: await controls(s.page), point };
}
const TRANSITIONS = {
  'poll: held': s => readingThen(s, DOCS.held),
  'poll: busy': s => readingThen(s, DOCS.busy),
  'poll: unsure': s => readingThen(s, as(DOCS.waiting, A)),
  async "the Stop's own read"(s, touch, press = false) {
    s.serve = () => ({ status: 200, body: DOCS.reading });
    await s.page.goto(`${BASE}/#doc/${A}`);
    await s.page.waitForSelector(STOP, { timeout: WAIT });
    await s.page.locator(STOP).scrollIntoViewIfNeeded();
    await sleep(150);
    const before = await controls(s.page);
    const point = centre(await boxOf(s.page, STOP));
    s.serve = () => ({ status: 200, body: DOCS.stopped });
    const first = Date.now();
    await tap(s.page, touch, point);
    if (!(await until(() => cardDrawn(s.page), WAIT))) throw new Error('no card drawn');
    // the second of a slow double tap: 450 ms on a phone, 600 ms on a desktop, after the first
    if (press) { await sleep(Math.max(0, (touch ? 450 : 600) - (Date.now() - first))); await tap(s.page, touch, point); }
    await sleep(120);
    return { before, after: await controls(s.page), point };
  },
  // ... and its read answered 400 ms on: the page's loading view drawn between (at 150 ms) - the card kept from what stood
  // when the route began
  'the list, then a slow route': (s, touch, press = false) => TRANSITIONS['the list, then a route'](s, touch, press, 400),
  async 'the list, then a route'(s, touch, press = false, delay = 0, move = 0, radius = 0) {
    s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
    await s.page.goto(`${BASE}/#documents`);
    await s.page.waitForSelector('a.document-row', { timeout: WAIT });
    const { height } = s.page.viewportSize();
    const top = () => s.page.evaluate(() => document.querySelector('a.document-row').getBoundingClientRect().top);
    const from = await top();
    let at = from;
    // on a full machine the wheel moves the list later than that, or is lost: it is turned again while the list has not
    // moved, and the rows are read where they have come to rest
    for (let turn = 0; at === from && turn < 4; turn += 1) {
      await s.page.mouse.wheel(0, Math.round(height / 3));
      await sleep(250);
      await until(async () => { at = await top(); return at !== from; }, 2000);
    }
    await until(async () => { const was = at; await sleep(60); at = await top(); return at === was; });
    if (at === from) throw new Error('the list did not move for four turns of the wheel');
    const before = await controls(s.page);
    const rows = await s.page.evaluate(([low, high]) => [...document.querySelectorAll('a.document-row')].map(el => el.getBoundingClientRect())
      .filter(r => r.y + r.height / 2 > low && r.y + r.height / 2 < high).map(r => [r.x + Math.min(60, r.width / 4), r.y + r.height / 2]), [height * 0.55, height * 0.9]);
    if (!rows.length) throw new Error('no list row in the screen\'s lower half');
    const point = rows[0];
    s.delay = delay;
    const first = Date.now();
    await tap(s.page, touch, point);
    if (!(await until(() => cardDrawn(s.page), WAIT))) throw new Error('no card drawn');
    if (press) {
      await sleep(Math.max(0, (touch ? 450 : 600) - (Date.now() - first)));
      // D827 (D), R18-CARD-1: the second tap a finger's width off the first (``move`` px toward the nearest control that
      // fills or sends), at a contact radius of ``radius`` px (CDP's touch; 0: Playwright's own tap)
      const second = move ? await toward(s.page, point, move) : point;
      if (radius) await touchAt(s.page, second, radius); else await tap(s.page, touch, second);
    }
    await sleep(120);
    // restated for the lead's D822 (repair 17b): after a route the card is kept from the one control the route was pressed
    // on - its point, within reach - never every control of the list that stood (which drew the card's controls below the
    // screen's foot: A17-1); the list's controls kept for the record (list); restated for D827 (D): the point with KEPT px
    // around it
    const code = await s.page.evaluate(() => { const r = document.querySelector('[data-date-card] #needCode')?.getBoundingClientRect(); return r ? [r.top, r.bottom] : null; });
    return { before: [{ kind: 'route', id: '', x: point[0] - KEPT, y: point[1] - KEPT, w: 1 + 2 * KEPT, h: 1 + 2 * KEPT }], list: before,
      after: await controls(s.page), point, code };
  },
  async 'the heading changed'(s) {
    s.serve = () => ({ status: 200, body: as(DOCS.waiting, A) });
    await s.page.goto(`${BASE}/#doc/${A}`);
    await s.page.waitForSelector(`${CARD} #needSkip`, { timeout: WAIT });
    s.dates = async item => { s.serve = () => ({ status: 200, body: DOCS.reading }); return DOCS.not_waiting; };
    await s.page.locator('#needSkip').scrollIntoViewIfNeeded();
    await s.page.click('#needSkip');
    if (!(await until(() => s.page.evaluate(sel => Boolean(document.querySelector('[data-date-note]') && document.querySelector(sel)), STOP), WAIT))) throw new Error('no reading drawn');
    await s.page.locator(STOP).scrollIntoViewIfNeeded();
    await sleep(150);
    const read = gate(s.gates);
    await pageRead(s.page);
    if (!(await until(() => read.arrived, WAIT))) throw new Error('the page read nothing');
    const before = await controls(s.page);
    s.serve = () => ({ status: 200, body: as(DOCS.waiting, A) });
    read.open();
    if (!(await until(() => cardDrawn(s.page), WAIT))) throw new Error('no card drawn');
    await sleep(120);
    return { before, after: await controls(s.page) };
  },
};
const WIDTHS = Array.from({ length: 57 }, (_, n) => 320 + n * 20);
const EXTRA = [[505, 900, true], [1005, 900, false], [495, 900, true], [515, 900, true], [715, 900, false], [740, 900, false],
  [995, 900, false], [1020, 900, false], [565, 900, true], [830, 900, false], [1095, 900, false], [1110, 900, false],
  [1160, 900, false], [1180, 900, false], [412, 915, true], [430, 932, true], [1024, 768, false], [1280, 800, false],
  [1366, 768, false], [1440, 900, false]];
const SIZES = [...WIDTHS.map(width => (width <= 600 ? [width, 844, true] : [width, 900, false])), ...EXTRA];

async function roomRun(ctx, [width, height, touch], font, name) {
  const s = await stage(ctx, [width, height]);
  const out = { group: 'room', transition: name, size: `${width}x${height}`, touch, font, errors: s.errors, drawn: false, grown: false };
  try {
    const { before, after, list, code } = await within(TRANSITIONS[name](s, touch), 4 * WAIT, name);
    out.drawn = true;
    out.stand = stand(before, after, [width, height]);
    if (list) { out.listStand = stand(list, after, [width, height]).length; out.codeOn = Boolean(code) && code[1] <= height && code[0] >= 0; }
    out.room = await s.page.evaluate(() => Math.max(0, ...[...document.querySelectorAll('[data-room]')].map(el => parseFloat(el.style.height || '0'))));
    out.grown = out.room > 0;
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await s.page.close().catch(() => {});
  }
  return out;
}
async function pool(items, size, run) {
  const queue = [...items];
  const workers = Array.from({ length: size }, async () => {
    while (queue.length) {
      const item = queue.shift();
      console.log('RESULT', JSON.stringify(await run(item)));
    }
  });
  await Promise.all(workers);
}

// --- PRESSES ------------------------------------------------------------------------------------------------------------
const PRESS_SIZES = [[320, 844, true], [340, 844, true], [360, 844, true], [380, 844, true], [390, 844, true], [412, 915, true],
  [440, 844, true], [460, 844, true], [1040, 900, false], [1080, 900, false], [1100, 900, false], [1180, 900, false],
  [1200, 900, false], [1280, 800, false]];
const PRESS_FONT_SIZES = [[400, 844, true], [480, 844, true], [1280, 900, false], [1360, 900, false]];
const PRESS_PATHS = {
  'poll: held, a press at the Stop 120 ms on': async (s, touch) => readingThen(s, DOCS.held, async point => { await sleep(120); await tap(s.page, touch, point); }),
  'poll: busy, a press at the Stop 120 ms on': async (s, touch) => readingThen(s, DOCS.busy, async point => { await sleep(120); await tap(s.page, touch, point); }),
  'poll: unsure, a press at the Stop 120 ms on': async (s, touch) => readingThen(s, as(DOCS.waiting, A), async point => { await sleep(120); await tap(s.page, touch, point); }),
  "the Stop's own read, a slow double tap": (s, touch) => TRANSITIONS["the Stop's own read"](s, touch, true),
  'the list, a slow double tap on a row': (s, touch) => TRANSITIONS['the list, then a route'](s, touch, true),
  'the list answered slowly, a slow double tap on a row': (s, touch) => TRANSITIONS['the list, then a route'](s, touch, true, 400),
  // D827 (D), R18-CARD-1: the second tap a finger's width off the first - phones alone
  ...Object.fromEntries([4, 8, 12].flatMap(move => [[16, 'radius 16'], [0, "Playwright's tap"]].map(([radius, how]) => [
    `the list, a slow double tap on a row, the second tap ${move} px toward the nearest control (${how})`,
    (s, touch) => TRANSITIONS['the list, then a route'](s, touch, true, 0, move, radius)]))),
};
const MOVED = name => / px toward the nearest control /.test(name);
const OWN = { "the Stop's own read, a slow double tap": ['stop'] };
async function pressRun(ctx, [width, height, touch], font, name) {
  const s = await stage(ctx, [width, height]);
  const out = { group: 'presses', path: name, size: `${width}x${height}`, touch, font, errors: s.errors, pressed: false };
  try {
    await within(PRESS_PATHS[name](s, touch), 4 * WAIT, name);
    out.pressed = true;
    await sleep(400);
    out.acts = acts(s);
    out.own = OWN[name] || [];
    out.box = (await card(s.page))?.box ?? '';
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await s.page.close().catch(() => {});
  }
  return out;
}

// --- ROUNDS -------------------------------------------------------------------------------------------------------------
const ROUND_SIZES = [[390, 844, true], [412, 915, true], [360, 740, true], [1280, 800, false], [1366, 768, false], [1440, 900, false], [1536, 864, false]];
async function roundsRun(ctx, [width, height, touch], font, kind) {
  const s = await stage(ctx, [width, height]);
  const doc = kind === 'skip' ? as(DOCS.waiting, A) : DOCS.busy;
  const out = { group: 'rounds', path: kind === 'skip' ? "Don't code it refused as it waits no more" : 'Read again', size: `${width}x${height}`,
    touch, font, height, errors: s.errors, rounds: [] };
  const where = async () => s.page.evaluate(h => {
    const code = document.querySelector('[data-date-card] #needCode')?.getBoundingClientRect();
    const room = document.querySelector('[data-date-card] [data-room]');
    return { room: room ? parseFloat(room.style.height || '0') : 0, codeOn: Boolean(code) && code.top >= 0 && code.bottom <= h,
      codeTop: code ? Math.round(code.top + window.scrollY) : null };
  }, height);
  try {
    s.serve = () => ({ status: 200, body: doc });
    await s.page.goto(`${BASE}/#doc/${A}`);
    await s.page.waitForSelector(`${CARD} #needCode`, { timeout: WAIT });
    await sleep(150);
    out.fresh = await where();
    for (let n = 0; n < 6; n += 1) {
      const act = kind === 'skip' ? '#needSkip' : '#needAgain';
      s.dates = async item => { s.serve = () => ({ status: 200, body: DOCS.reading }); return kind === 'skip' ? DOCS.not_waiting : { results: [{ id: item.id, outcome: 'reading' }] }; };
      await s.page.locator(`${CARD} ${act}`).scrollIntoViewIfNeeded();
      await sleep(100);
      await tap(s.page, touch, centre(await boxOf(s.page, `${CARD} ${act}`)));
      if (!(await until(() => has(s.page, STOP), WAIT))) throw new Error(`round ${n + 1}: no reading drawn`);
      await sleep(150);
      const read = gate(s.gates);
      await pageRead(s.page);
      if (!(await until(() => read.arrived, WAIT))) throw new Error('the page read nothing');
      s.serve = () => ({ status: 200, body: doc });
      read.open();
      if (!(await until(() => cardDrawn(s.page), WAIT))) throw new Error(`round ${n + 1}: no card drawn back`);
      await sleep(150);
      out.rounds.push(await where());
    }
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await s.page.close().catch(() => {});
  }
  return out;
}

// --- UNDO (B) -------------------------------------------------------------------------------------------------------------
const UNDO_WAYS = {
  'select-all and Delete, then Undo': async page => { await page.keyboard.press('Control+A'); await page.keyboard.press('Delete'); await page.keyboard.press('Control+Z'); },
  'Backspace, then Undo': async page => { await page.keyboard.press('End'); await page.keyboard.press('Backspace'); await page.keyboard.press('Control+Z'); },
  'Undo, then Redo': async page => {
    await page.keyboard.press('Control+A'); await page.keyboard.press('Delete'); await page.keyboard.press('Control+Z');
    await page.keyboard.press('Control+Shift+Z'); await page.keyboard.press('Control+Z');
  },
  'the same digits typed again': async page => { await page.keyboard.press('Control+A'); await page.keyboard.press('Delete'); await page.keyboard.type('09122026'); },
};
async function undoRun(browser, way) {
  const { ctx, close } = await context(browser, false);
  const s = await stage(ctx, [1280, 800]);
  const doc = nextFresh();
  const out = { group: 'undo', way, errors: s.errors };
  try {
    s.serve = () => ({ status: 200, body: doc });
    s.dates = item => ({ results: [{ ...DOCS.changed.results[0], id: item.id }] });
    await s.page.goto(`${BASE}/#doc/${doc.id}`);
    await s.page.waitForSelector(`${CARD} [data-chosen="suggested"]`, { timeout: WAIT });
    await s.page.click(`${CARD} [data-chosen="suggested"]`);
    await s.page.click(`${CARD} #needDate`);
    await UNDO_WAYS[way](s.page);
    await sleep(150);
    const now = await card(s.page);
    out.box = now.box;
    out.day = bulk.boxDay(now.box);
    out.pressed = await s.page.getAttribute(`${CARD} [data-chosen="suggested"]`, 'aria-pressed');
    const first = now.draw;
    await s.page.click(`${CARD} #needCode`);
    await until(async () => ((await card(s.page))?.draw || 0) > first, WAIT);
    await sleep(200);
    out.own = (await card(s.page))?.own ?? null;
    out.sent = s.sent.filter(item => item.service_date);
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}

// --- RECORDS (C) ----------------------------------------------------------------------------------------------------------
const RECORD_PATHS = {
  async 'a route away and back'(s, doc) {
    await s.page.click(`${CARD} [data-chosen="suggested"]`);
    await s.page.evaluate(() => { window.location.hash = '#documents'; });
    await sleep(400);
    await s.page.evaluate(id => { window.location.hash = `#doc/${id}`; }, doc.id);
    await s.page.waitForSelector(`${CARD} #needCode`, { timeout: WAIT });
    await s.page.focus(`${CARD} #needDate`);
    await s.page.keyboard.type('11142026');
    await s.page.click(`${CARD} #needCode`);
  },
  async 'refused as changed, then typed'(s) {
    s.dates = item => (item.chosen === 'suggested' ? { results: [{ ...DOCS.changed.results[0], id: item.id }] } : { results: [{ id: item.id, outcome: 'started' }] });
    await s.page.click(`${CARD} [data-chosen="suggested"]`);
    const first = (await card(s.page)).draw;
    await s.page.click(`${CARD} #needCode`);
    await until(async () => ((await card(s.page))?.draw || 0) > first && Boolean(await has(s.page, `${CARD} #needCode:not([disabled])`)), WAIT);
    await s.page.focus(`${CARD} #needDate`);
    await s.page.keyboard.type('11142026');
    await s.page.click(`${CARD} #needCode`);
  },
  async 'Enter refused on the page, then a click'(s) { return keyThenClick(s, 'Enter'); },
  async 'Space refused on the page, then a click'(s) { return keyThenClick(s, ' '); },
  async "control: a chip's fill on this drawing"(s) {
    await s.page.click(`${CARD} [data-chosen="suggested"]`);
    await s.page.click(`${CARD} #needDate`);
    await s.page.keyboard.press('Control+A');
    await s.page.keyboard.press('Backspace');
    await s.page.keyboard.type('11142026');
    await s.page.click(`${CARD} #needCode`);
  },
};
async function keyThenClick(s, key) {
  await s.page.focus(`${CARD} #needCode`);
  await s.page.keyboard.press(key === ' ' ? 'Space' : key);  // refused on the page: the box empty
  await sleep(150);
  await s.page.focus(`${CARD} #needDate`);
  await s.page.keyboard.type('11142026');
  await s.page.evaluate(() => document.querySelector('[data-date-card] #needCode').click());  // no key, no pointer
}
async function recordRun(browser, name) {
  const { ctx, close } = await context(browser, false);
  const s = await stage(ctx, [1280, 800]);
  const doc = nextFresh();
  const out = { group: 'records', path: name, errors: s.errors };
  try {
    s.serve = () => ({ status: 200, body: doc });
    s.dates = item => ({ results: [{ id: item.id, outcome: 'started' }] });
    await s.page.goto(`${BASE}/#doc/${doc.id}`);
    await s.page.waitForSelector(`${CARD} #needCode`, { timeout: WAIT });
    await RECORD_PATHS[name](s, doc);
    await sleep(500);
    const dated = s.sent.filter(item => item.service_date);
    out.sent = dated.slice(-1);  // the run's own last send (the first of 'refused as changed' was the chip's, refused)
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}

// --- TRANSLATE (D) --------------------------------------------------------------------------------------------------------
function translator(delay) {
  const MONTHS = { Jan: 'enero', Feb: 'febrero', Mar: 'marzo', Apr: 'abril', May: 'mayo', Jun: 'junio', Jul: 'julio', Aug: 'agosto',
    Sep: 'septiembre', Oct: 'octubre', Nov: 'noviembre', Dec: 'diciembre' };
  const into = words => {
    const code = /^Code it for (\w{3}) (\d+), (\d{4})$/.exec(words);
    if (code) return `Codifíquelo para el ${code[2]} de ${MONTHS[code[1]]} de ${code[3]}`;
    return words === 'Code it' ? 'Codifíquelo' : `«${words}»`;
  };
  // as Chrome's page translation: never inside translate="no" (inherited) or the notranslate class
  const kept = el => Boolean(el.closest('[translate="no"], .notranslate, script, style, noscript, textarea, title'));
  const wrap = node => {
    const parent = node.parentElement;
    if (!parent || parent.closest('font[data-tr]') || kept(parent) || !node.nodeValue.trim()) return;
    const outer = document.createElement('font');
    outer.setAttribute('style', 'vertical-align: inherit;');
    outer.setAttribute('data-tr', '');
    const inner = document.createElement('font');
    inner.setAttribute('style', 'vertical-align: inherit;');
    inner.textContent = into(node.nodeValue.trim());
    outer.appendChild(inner);
    node.parentNode.replaceChild(outer, node);
  };
  const run = () => {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(wrap);
  };
  window.__translation = { on: false };
  new MutationObserver(() => { if (window.__translation.on) { if (delay) setTimeout(run, delay); else run(); } })
    .observe(document, { subtree: true, childList: true, characterData: true });
  window.__translate = () => { window.__translation.on = true; run(); };
}
const TRANSLATE_PATHS = {
  async 'chip, then Code it'(s, touch) {
    await tap(s.page, touch, centre(await boxOf(s.page, `${CARD} [data-chosen="suggested"]`)));
    await sleep(500);
    await tap(s.page, touch, centre(await boxOf(s.page, `${CARD} #needCode`)));
  },
  async 'typed, then a click'(s, touch) {
    await s.page.focus(`${CARD} #needDate`);
    await s.page.keyboard.type('11142026');
    await sleep(500);
    await tap(s.page, touch, centre(await boxOf(s.page, `${CARD} #needCode`)));  // the box still focused: its change at the press
  },
  async 'typed, Tab and Enter'(s) {
    await s.page.focus(`${CARD} #needDate`);
    await s.page.keyboard.type('11142026');
    await sleep(500);
    await s.page.keyboard.press('Tab');
    await sleep(300);
    await s.page.keyboard.press('Enter');
  },
  async "chip, then a screen reader's activation"(s, touch) {
    await tap(s.page, touch, centre(await boxOf(s.page, `${CARD} [data-chosen="suggested"]`)));
    await sleep(500);
    await s.page.evaluate(() => document.querySelector('[data-date-card] #needCode').click());
  },
};
async function translateRun(browser, name, device, delay) {
  const touch = device === 'phone';
  const { ctx, close } = await context(browser, touch);
  const s = await stage(ctx, touch ? [390, 844] : [1280, 800]);
  const doc = nextFresh();
  const out = { group: 'translate', path: name, device, delay, errors: s.errors };
  try {
    await s.page.addInitScript(translator, delay);
    s.serve = () => ({ status: 200, body: doc });
    s.dates = item => ({ results: [{ id: item.id, outcome: 'started' }] });
    await s.page.goto(`${BASE}/#doc/${doc.id}`);
    await s.page.waitForSelector(`${CARD} #needCode`, { timeout: WAIT });
    await s.page.evaluate(() => window.__translate());
    await sleep(Math.max(400, delay + 200));
    out.translated = await s.page.evaluate(() => Boolean(document.querySelector('[data-date-card] h2 font[data-tr]')));
    await within(TRANSLATE_PATHS[name](s, touch), 20000, name);
    await sleep(Math.max(600, delay + 300));
    out.sent = s.sent.filter(item => item.service_date);
    out.code = (await card(s.page))?.code ?? null;
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}

// --- MIDNIGHT (E) ---------------------------------------------------------------------------------------------------------
async function midnightRun(browser, run) {
  const { ctx, close } = await context(browser, false, 0, { timezoneId: run.zone });
  const s = await stage(ctx, [1280, 800]);
  const doc = nextFresh();
  const out = { group: 'midnight', zone: run.zone, press: run.press, iso: run.iso, errors: s.errors };
  const press = async () => {
    if (run.press === 'keys') {
      await s.page.focus(`${CARD} #needCode`);
      await s.page.keyboard.press('Enter');
    } else await s.page.click(`${CARD} #needCode`);
  };
  try {
    s.serve = () => ({ status: 200, body: doc });
    s.dates = item => ({ results: [{ id: item.id, outcome: 'started' }] });
    await s.page.clock.setFixedTime(new Date(run.before));
    await s.page.goto(`${BASE}/#doc/${doc.id}`);
    await s.page.waitForSelector(`${CARD} #needCode`, { timeout: WAIT });
    await s.page.focus(`${CARD} #needDate`);
    await s.page.keyboard.type(run.typed);
    await s.page.keyboard.press('Tab');  // the box's change before midnight: Code it named then
    await sleep(150);
    out.label = (await card(s.page)).code;
    await s.page.clock.setFixedTime(new Date(run.after));  // local midnight passed
    await press();
    await sleep(400);
    out.first = s.sent.filter(item => item.service_date);
    const now = await card(s.page);
    out.named = now.code;
    out.said = now.status;
    out.focus = await s.page.evaluate(() => document.activeElement?.id || null);
    await press();
    await sleep(400);
    out.next = s.sent.filter(item => item.service_date).slice(out.first.length);
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}

// --- ACTS (G) -------------------------------------------------------------------------------------------------------------
async function actRun(browser, act) {
  const { ctx, close } = await context(browser, act === 'skip');
  const s = await stage(ctx, act === 'skip' ? [390, 844] : [1280, 800]);
  const doc = act === 'skip' ? nextFresh() : DOCS.fresh_busy[0];
  const out = { group: 'acts', act, errors: s.errors, words: act === 'skip' ? 'Don\'t code it' : 'Read again' };
  try {
    s.serve = () => ({ status: 200, body: doc });
    s.dates = item => ({ results: [{ id: item.id, outcome: act === 'skip' ? 'left_out' : 'reading' }] });
    await s.page.goto(`${BASE}/#doc/${doc.id}`);
    await s.page.waitForSelector(`${CARD} #need${act === 'skip' ? 'Skip' : 'Again'}`, { timeout: WAIT });
    out.draw = (await card(s.page)).draw;
    if (act === 'skip') await tap(s.page, true, centre(await boxOf(s.page, `${CARD} #needSkip`)));
    else { await s.page.focus(`${CARD} #needAgain`); await s.page.keyboard.press('Enter'); }
    await sleep(500);
    out.sent = s.sent.filter(item => item.leave_out || item.read_again);
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}

async function main() {
  const groups = only('D817_GROUPS', ['room', 'presses', 'rounds', 'undo', 'records', 'translate', 'midnight', 'acts']);
  const browser = await chromium.launch({ headless: true });
  try {
    // the fresh documents' order: undo, records, translate, midnight, acts (each run its own)
    if (groups.includes('undo')) for (const way of Object.keys(UNDO_WAYS)) console.log('RESULT', JSON.stringify(await undoRun(browser, way)));
    else fresh += Object.keys(UNDO_WAYS).length;
    if (groups.includes('records')) for (const name of Object.keys(RECORD_PATHS)) console.log('RESULT', JSON.stringify(await recordRun(browser, name)));
    else fresh += Object.keys(RECORD_PATHS).length;
    if (groups.includes('translate')) {
      for (const name of Object.keys(TRANSLATE_PATHS)) for (const device of ['desktop', 'phone']) for (const delay of [0, 300]) console.log('RESULT', JSON.stringify(await translateRun(browser, name, device, delay)));
    } else fresh += Object.keys(TRANSLATE_PATHS).length * 4;
    if (groups.includes('midnight')) for (const run of DOCS.midnight) console.log('RESULT', JSON.stringify(await midnightRun(browser, run)));
    else fresh += DOCS.midnight.length;
    if (groups.includes('acts')) for (const act of ['skip', 'again']) console.log('RESULT', JSON.stringify(await actRun(browser, act)));
    if (groups.includes('rounds')) {
      for (const font of only('D817_FONTS', [0, 16])) {
        for (const touch of [true, false]) {
          const { ctx, close } = await context(browser, touch, font);
          try {
            const sizes = ROUND_SIZES.filter(size => size[2] === touch && (font === 0 || [390, 1280].includes(size[0])));
            await pool(sizes.flatMap(size => ['skip', 'again'].map(kind => [size, kind])), 2, ([size, kind]) => roundsRun(ctx, size, font, kind));
          } finally { await close(); }
        }
      }
    }
    if (groups.includes('presses')) {
      for (const font of only('D817_FONTS', [0, 16, 18])) {
        for (const touch of [true, false]) {
          const { ctx, close } = await context(browser, touch, font);
          try {
            const sizes = (font === 0 ? PRESS_SIZES : PRESS_FONT_SIZES).filter(size => size[2] === touch);
            const paths = (font === 0 ? Object.keys(PRESS_PATHS) : ['poll: held, a press at the Stop 120 ms on', "the Stop's own read, a slow double tap", 'the list, a slow double tap on a row',
              ...Object.keys(PRESS_PATHS).filter(name => MOVED(name) && name.includes('radius 16'))]).filter(name => touch || !MOVED(name));
            await pool(sizes.flatMap(size => paths.map(name => [size, name])), 3, ([size, name]) => pressRun(ctx, size, font, name));
          } finally { await close(); }
        }
      }
    }
    if (groups.includes('room')) {
      const transitions = only('D817_TRANSITIONS', Object.keys(TRANSITIONS));
      for (const font of only('D817_FONTS', [0, 16, 18])) {
        for (const touch of [true, false]) {
          const { ctx, close } = await context(browser, touch, font);
          try {
            const sizes = only('D817_WIDTHS', SIZES.map(size => size[0])).length === SIZES.length ? SIZES.filter(size => size[2] === touch)
              : SIZES.filter(size => size[2] === touch && process.env.D817_WIDTHS.split('|').includes(String(size[0])));
            await pool(sizes.flatMap(size => transitions.map(name => [size, name])), 4, ([size, name]) => roomRun(ctx, size, font, name));
          } finally { await close(); }
        }
      }
    }
  } finally {
    await browser.close();
  }
  console.log('DONE');
}

main().catch(error => { console.error(error); process.exit(1); });
