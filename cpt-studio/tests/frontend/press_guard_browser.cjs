'use strict';
// The lead's D794 in real Chromium (tests/test_press_guard_browser.py runs it): every path that draws a control under a
// press on the document page, met by a double click (a desktop), two quick taps (a phone) and a held key (both), at no
// minimum font and at 16 and 18 px (the full Chromium build: the headless shell ignores the preference). The real page -
// the dev preview server's shell, app.js, billing.js, bulk.js - with the document answered from the server's JSON the
// module made (argv[3]); the page's own guard (app.js) decides, nothing of it stubbed. Each run:
//   route         - a list row double-clicked (tapped, Enter held) where the card's Code it is drawn by the read it starts
//   own read      - Code it pressed twice: the second press on the coding page's Stop its own read drew
//   poll          - a press across the poll that ends the readings: the card's Code it drawn under it ('aimed': one press
//                   begun just after the poll drew Code it - R14-CARD-3's own shape, the press aimed at what was there)
//   hold released - Don't code it pressed twice on a held file's card, the hold released and the readings ended unsure
//                   meanwhile: refused as changed, the second press on the card its own read drew anew
//   online again  - a press across the read the page makes coming back online, which draws the card
//   another tab   - a press as the tab is shown again, across the read that finds the coding stopped there: Resume drawn
//                   where Stop was
//   export ending - an export's option pressed twice, and Enter held on it across the file made and the option offered
//                   again with the focus given back
//   failure       - a list row double-clicked where the read's failure draws its Try again
// The second press lands where the first did wherever the path's two controls overlap there; else where the path drew its
// control (a press of one gesture there: the click count given, or a tap within the double-tap time). Each run says what
// it sent ('acts': the person's first act alone may be there; 'pick': a chip pressed, the box changed), what was drawn
// under the second press ('landed') and how many repeats of a held key came after the draw; and a control a run: the
// control the path draws pressed once, deliberately, after the person could see it - it does what it says. The size is
// the device's own, else the next of the device's sizes where the path's controls are on the screen. Prints one
// 'RESULT <json>' line a run, then 'DONE'. Synthetic data only; nothing beyond 127.0.0.1.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { chromium } = require(process.env.CPT_VERIFY_PLAYWRIGHT || '/opt/meddoc-pro/node_modules/playwright');

const BASE = process.argv[2];
const DOCS = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const A = DOCS.waiting.id;
const READY = 'f5000000-0000-4000-8000-000000000001';  // the preview's ready fixture: its export offered
// each device's sizes, its own first: a desktop's window; phones (an 18 px minimum font puts the card's Code it below a
// 844 px screen: on a 932 px one it is in sight)
const DEVICES = { desktop: { touch: false, sizes: [[1280, 800], [1024, 768], [1440, 900]] },
  phone: { touch: true, sizes: [[390, 844], [412, 915], [430, 932]] } };
const GESTURES = { desktop: ['double', 'held'], phone: ['taps', 'held'] };
const FONTS = [0, 16, 18];
const SEEN_MS = 900;  // the person has seen the control (longer than the page's SETTLE_MS, 500 ms)
const PRESSED = 'a[href],button,input,select,textarea,summary,label,[role="button"],[data-action],[data-card],[data-decision],[data-quote],[data-jump],[data-zoom]';
const ROW = n => `9e000000-0000-4000-8000-${String(n).padStart(12, '0')}`;
const CODE = '[data-date-card] #needCode';
const SKIP = '[data-date-card] #needSkip';
const STOP = '[data-action="stop"]';
const RESUME = '[data-action="resume"]';
const AGAIN = '[data-action="reload-view"]';
const OPTION = '#exportOptions [data-export-kind="draft"][data-export-fmt="pdf"]';
const as = (doc, id) => ({ ...JSON.parse(JSON.stringify(doc)), id });
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

// a browser context of the device, with Chrome's minimum font size in a profile of its own when ``font`` is given
async function context(browser, device, font) {
  const { touch, sizes: [[width, height]] } = DEVICES[device];
  const options = { viewport: { width, height }, isMobile: touch, hasTouch: touch };
  if (!font) {
    const ctx = await browser.newContext(options);
    return { ctx, close: () => ctx.close() };
  }
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'd794-'));
  fs.mkdirSync(path.join(dir, 'Default'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'Default', 'Preferences'), JSON.stringify({ webkit: { webprefs: { minimum_font_size: font } } }));
  const ctx = await chromium.launchPersistentContext(dir, { channel: 'chromium', headless: true, ...options });
  return { ctx, close: async () => { await ctx.close(); fs.rmSync(dir, { recursive: true, force: true }); } };
}

// A page of the context at a size, every read of a document of ours answered by s.serve(id) - or held while the gate a
// run opened waits - and every act the page sends noted in s.acts
async function stage(ctx, [width, height]) {
  const page = await ctx.newPage();
  await page.setViewportSize({ width, height });
  await page.addInitScript(() => {
    window.__downs = [];
    window.addEventListener('pointerdown', event => { if (event.isTrusted) window.__downs.push(event.timeStamp); }, true);
  });
  const s = { page, acts: [], reads: 0, errors: [], gates: [], serve: () => ({ status: 404, body: { error: 'Not found.' } }),
    dates: null, delay: 0, size: [width, height] };
  page.on('pageerror', error => s.errors.push(String(error)));
  await page.route(u => /^\/api\/encounters\/[0-9a-f-]{36}$/.test(new URL(u).pathname) && !new URL(u).pathname.endsWith(READY), async route => {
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
  // the documents list: the preview's own (its practice the session's), its rows the server's row of our document - 24
  // of them, each its own id, every read of which is answered by s.serve
  await page.route(u => new URL(u).pathname === '/api/encounters' && new URL(u).searchParams.get('list') === 'documents', async route => {
    const own = await (await route.fetch()).json();
    const rows = Array.from({ length: 24 }, (_, n) => ({ ...DOCS.list.encounters.find(row => row.id === A), id: ROW(n + 1), title: `Synthetic note ${n + 1}` }));
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ...own, encounters: rows, next: null, total: rows.length }) });
  });
  await page.route(u => new URL(u).pathname === '/api/bulk/dates', async route => {
    const item = JSON.parse(route.request().postData()).items[0];
    s.acts.push(item.service_date ? 'code' : item.leave_out ? 'skip' : item.read_again ? 'again' : 'other');
    const answer = s.dates ? await s.dates(item) : { results: [{ id: item.id, outcome: 'refused', error: 'Synthetic.' }] };
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(answer) });
  });
  await page.route(u => /^\/api\/encounters\/[0-9a-f-]{36}\/(stop|resume|retry|reports)$/.test(new URL(u).pathname), route => {
    if (route.request().method() !== 'POST') return route.fallback();
    const act = new URL(route.request().url()).pathname.split('/').pop();
    s.acts.push(act === 'reports' ? 'report' : act);
    if (act === 'reports') return route.fallback();  // the preview's own answer
    if (act === 'stop') s.on = DOCS.stopped;
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(act === 'stop' ? DOCS.stop : { resumed: 1 }) });
  });
  return s;
}

// the next read of the document held until the run opens it
function hold(s) {
  let open;
  const gate = { arrived: false, promise: new Promise(resolve => { open = resolve; }) };
  gate.open = () => open();
  s.gates.push(gate);
  return gate;
}

async function until(test, ms = 6000) {
  for (const start = Date.now(); Date.now() - start < ms;) {
    if (await test()) return true;
    await sleep(15);
  }
  return false;
}

const boxOf = async (page, selector) => page.locator(selector).first().boundingBox({ timeout: 8000 });
const centre = box => [box.x + box.width / 2, box.y + box.height / 2];
const overlap = (a, b) => {
  const x1 = Math.max(a.x, b.x) + 2, y1 = Math.max(a.y, b.y) + 2, x2 = Math.min(a.x + a.width, b.x + b.width) - 2, y2 = Math.min(a.y + a.height, b.y + b.height) - 2;
  return x2 > x1 && y2 > y1 ? [(x1 + x2) / 2, (y1 + y2) / 2] : null;
};
// whether a point is on the screen of a size
const onScreen = ([width, height], point) => Boolean(point) && point[0] > 4 && point[0] < width - 4 && point[1] > 4 && point[1] < height - 4;
// what a press at (x, y) lands on: the control there (PRESSED), described
const at = (page, x, y) => page.evaluate(([px, py, sel]) => {
  const el = document.elementFromPoint(px, py)?.closest(sel);
  return el ? `${el.tagName}${el.id ? `#${el.id}` : ''}${el.dataset.action ? `[${el.dataset.action}]` : ''}${el.dataset.card ? `[${el.dataset.card}]` : ''}${el.matches('a.document-row') ? '[row]' : ''}` : null;
}, [x, y, PRESSED]);
const under = (page, x, y, selector) => page.evaluate(([px, py, sel]) => Boolean(document.elementFromPoint(px, py)?.closest(sel)), [x, y, selector]);
// the page-clock time a control matching ``selector`` is first drawn under ``point``, watched every frame from now on;
// and how long after it the last press began (its pointerdown): a press of the gesture is one within its 500 ms
const arm = (page, [x, y], selector) => page.evaluate(([px, py, sel]) => {
  window.__drawnAt = null;
  const watch = () => {
    if (document.elementFromPoint(px, py)?.closest(sel)) window.__drawnAt = performance.now();
    else requestAnimationFrame(watch);
  };
  requestAnimationFrame(watch);
}, [x, y, selector]);
const gapOf = page => page.evaluate(() => (window.__drawnAt === null || !window.__downs.length ? null : Math.round(window.__downs.at(-1) - window.__drawnAt)));

async function first(page, device, [x, y]) {
  if (device === 'phone') await page.touchscreen.tap(x, y);
  else {
    await page.mouse.move(x, y);
    await page.mouse.down({ clickCount: 1 });
    await page.mouse.up({ clickCount: 1 });
  }
}
// the second press of the gesture: a double click's second click (its count the browser's, two), a tap's second tap
async function second(page, device, [x, y]) {
  if (device === 'phone') await page.touchscreen.tap(x, y);
  else {
    await page.mouse.move(x, y);
    await page.mouse.down({ clickCount: 2 });
    await page.mouse.up({ clickCount: 2 });
  }
}
async function once(page, device, [x, y]) {
  if (device === 'phone') await page.touchscreen.tap(x, y);
  else await page.mouse.click(x, y);
}
// a control pressed once as a person presses it: scrolled into view, seen there, then pressed
async function seen(page, device, selector) {
  await page.locator(selector).first().scrollIntoViewIfNeeded();
  await sleep(SEEN_MS);
  await once(page, device, centre(await boxOf(page, selector)));
}
// a key held: its first press, then its repeats until ``done`` and a few after
async function held(page, start, done) {
  await page.keyboard.down('Enter');
  await start?.();
  let after = 0;
  for (let n = 0; n < 160 && after < 10; n += 1) {
    await page.keyboard.down('Enter');  // Playwright: a key already down is sent again as a repeat
    if (await done()) after += 1;
    await sleep(30);
  }
  await page.keyboard.up('Enter');
  return after;
}

// a list row under (x, y): the list scrolled by the person so that one is
async function rowAt(page, [x, y]) {
  await page.waitForSelector('a.document-row', { timeout: 15000 });
  if (await under(page, x, y, 'a.document-row')) return true;
  const box = await boxOf(page, 'a.document-row >> nth=3');
  await page.mouse.wheel(0, box.y + box.height / 2 - y);
  await sleep(400);
  return under(page, x, y, 'a.document-row');
}
const focusRow = (page, [x, y]) => page.evaluate(([px, py]) => document.elementFromPoint(px, py).closest('a.document-row').focus(), [x, y]);

// Each path: where its presses land at a size (``where``: {first, second}, null where that cannot be on the screen), its
// run for a gesture ({landed} or {repeats}), and its control
const PATHS = {
  route: {
    async where(ctx, size) {
      const s = await stage(ctx, size);
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      await s.page.goto(`${BASE}/#doc/${A}`);
      const point = centre(await boxOf(s.page, CODE));
      await s.page.close();
      return onScreen(size, point) ? { first: point, second: point } : null;
    },
    async run(s, device, gesture, where) {
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      s.delay = 60;
      await s.page.goto(`${BASE}/#documents`);
      if (!(await rowAt(s.page, where.first))) throw new Error('no list row under the press');
      const drawn = () => under(s.page, ...where.second, CODE);
      if (gesture === 'held') {
        await focusRow(s.page, where.first);
        return { repeats: await held(s.page, null, drawn) };
      }
      await arm(s.page, where.second, CODE);
      await first(s.page, device, where.first);
      const landed = await until(drawn);
      await second(s.page, device, where.second);
      return { landed, gap: await gapOf(s.page) };
    },
    async control(s, device, where) {
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(CODE);
      await sleep(SEEN_MS);
      await once(s.page, device, where.second);
    },
  },
  'own read': {
    async where(ctx, size) {
      const s = await stage(ctx, size);
      s.serve = () => ({ status: 200, body: DOCS.waiting });
      await s.page.goto(`${BASE}/#doc/${A}`);
      const code = await boxOf(s.page, CODE);
      s.serve = () => ({ status: 200, body: DOCS.coding });
      await s.page.goto(`${BASE}/#documents`);
      await s.page.goto(`${BASE}/#doc/${A}`);
      const stop = await boxOf(s.page, STOP);
      await s.page.close();
      const both = overlap(code, stop);
      const where = { first: both || centre(code), second: both || centre(stop) };
      return onScreen(size, where.first) && onScreen(size, where.second) ? where : null;
    },
    async run(s, device, gesture, where) {
      let doc = DOCS.waiting;
      s.serve = () => ({ status: 200, body: doc });
      s.dates = async () => { await sleep(50); doc = DOCS.coding; return DOCS.started; };
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(CODE);
      await sleep(SEEN_MS);
      const drawn = () => under(s.page, ...where.second, STOP);
      if (gesture === 'held') {
        await s.page.focus('#needCode');
        return { repeats: await held(s.page, null, drawn) };
      }
      await arm(s.page, where.second, STOP);
      await first(s.page, device, where.first);
      const landed = await until(drawn);
      await second(s.page, device, where.second);
      return { landed, gap: await gapOf(s.page) };
    },
    async control(s, device, where) {
      s.serve = () => ({ status: 200, body: DOCS.coding });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(STOP);
      await sleep(SEEN_MS);
      await once(s.page, device, where.second);
    },
  },
  poll: {
    async where(ctx, size) {
      const s = await stage(ctx, size);
      s.serve = () => ({ status: 200, body: DOCS.waiting });
      await s.page.goto(`${BASE}/#doc/${A}`);
      const code = await boxOf(s.page, CODE);
      s.serve = () => ({ status: 200, body: DOCS.reading });
      await s.page.goto(`${BASE}/#documents`);
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(STOP);
      // a point of Code it's where the reading's page has no control: the first press lands on nothing
      let point = null;
      for (const [fx, fy] of [[0.5, 0.5], [0.2, 0.5], [0.8, 0.5], [0.5, 0.2], [0.5, 0.8]]) {
        const [px, py] = [code.x + code.width * fx, code.y + code.height * fy];
        if (!(await at(s.page, px, py))) { point = [px, py]; break; }
      }
      await s.page.close();
      return onScreen(size, point) ? { first: point, second: point } : null;
    },
    async run(s, device, gesture, where) {
      let doc = DOCS.reading;
      s.serve = () => ({ status: 200, body: doc });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(STOP);
      const poll = hold(s);
      if (!(await until(() => poll.arrived, 9000))) throw new Error('the page asked no poll');
      const drawn = () => under(s.page, ...where.second, CODE);
      if (gesture === 'held') {
        await s.page.focus('#main');
        return { repeats: await held(s.page, () => { doc = DOCS.waiting; poll.open(); }, drawn) };
      }
      if (gesture === 'aimed') {  // R14-CARD-3: the poll draws Code it just before a press aimed at what was there
        await arm(s.page, where.second, CODE);
        doc = DOCS.waiting;
        poll.open();
        const landed = await until(drawn);
        await once(s.page, device, where.second);
        return { landed, gap: await gapOf(s.page) };
      }
      await arm(s.page, where.second, CODE);
      await first(s.page, device, where.first);
      doc = DOCS.waiting;
      poll.open();
      const landed = await until(drawn);
      await second(s.page, device, where.second);
      return { landed, gap: await gapOf(s.page) };
    },
    async control(s, device, where) {
      s.serve = () => ({ status: 200, body: DOCS.waiting });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(CODE);
      await sleep(SEEN_MS);
      await once(s.page, device, where.second);
    },
  },
  'hold released': {
    async where(ctx, size) {
      const s = await stage(ctx, size);
      let doc = DOCS.held;
      s.serve = () => ({ status: 200, body: doc });
      s.dates = async () => { doc = DOCS.waiting; return DOCS.changed; };
      await s.page.goto(`${BASE}/#doc/${A}`);
      const point = centre(await boxOf(s.page, SKIP));
      await sleep(SEEN_MS);
      await s.page.click('#needSkip');
      await until(() => s.page.evaluate(() => Boolean(document.querySelector('[data-date-card] .bulk-read'))));
      await sleep(300);
      // the card drawn anew: one of its controls where the press was, else its own Don't code it
      const there = await under(s.page, ...point, '[data-date-card] button, [data-date-card] input');
      const where = { first: point, second: there ? point : centre(await boxOf(s.page, SKIP)) };
      await s.page.close();
      return onScreen(size, where.first) && onScreen(size, where.second) ? where : null;
    },
    async run(s, device, gesture, where) {
      let doc = DOCS.held;
      s.serve = () => ({ status: 200, body: doc });
      s.dates = async () => { await sleep(50); doc = DOCS.waiting; return DOCS.changed; };
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(SKIP);
      await sleep(SEEN_MS);
      const drawn = async () => (await s.page.evaluate(() => Boolean(document.querySelector('[data-date-card] .bulk-read'))))
        && under(s.page, ...where.second, '[data-date-card] button:not([disabled]), [data-date-card] input:not([disabled])');
      if (gesture === 'held') {
        await s.page.focus('#needSkip');
        return { repeats: await held(s.page, null, drawn) };
      }
      await arm(s.page, where.second, '[data-date-card]:has(.bulk-read) :is(button, input):not([disabled])');
      await first(s.page, device, where.first);
      const landed = await until(drawn);
      await second(s.page, device, where.second);
      return { landed, gap: await gapOf(s.page) };
    },
    async control(s, device) {
      s.serve = () => ({ status: 200, body: DOCS.waiting });
      s.dates = item => ({ results: [{ id: item.id, outcome: 'left_out' }] });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await seen(s.page, device, SKIP);
    },
  },
  'online again': {
    where: (ctx, size) => PATHS.poll.where(ctx, size),
    async run(s, device, gesture, where) {
      let doc = DOCS.reading;
      s.serve = () => ({ status: 200, body: doc });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(STOP);
      const read = hold(s);
      await s.page.evaluate(() => window.dispatchEvent(new Event('online')));
      if (!(await until(() => read.arrived, 9000))) throw new Error('the page read nothing coming back online');
      const drawn = () => under(s.page, ...where.second, CODE);
      if (gesture === 'held') {
        await s.page.focus('#main');
        return { repeats: await held(s.page, () => { doc = DOCS.waiting; read.open(); }, drawn) };
      }
      await arm(s.page, where.second, CODE);
      await first(s.page, device, where.first);
      doc = DOCS.waiting;
      read.open();
      const landed = await until(drawn);
      await second(s.page, device, where.second);
      return { landed, gap: await gapOf(s.page) };
    },
    control: (s, device, where) => PATHS.poll.control(s, device, where),
  },
  'another tab': {
    async where(ctx, size) {
      const s = await stage(ctx, size);
      s.serve = () => ({ status: 200, body: DOCS.coding });
      await s.page.goto(`${BASE}/#doc/${A}`);
      const stop = await boxOf(s.page, STOP);
      s.serve = () => ({ status: 200, body: DOCS.stopped });
      await s.page.goto(`${BASE}/#documents`);
      await s.page.goto(`${BASE}/#doc/${A}`);
      const resume = await boxOf(s.page, RESUME);
      await s.page.close();
      const both = overlap(stop, resume);
      const where = { first: both || centre(stop), second: both || centre(resume) };
      return onScreen(size, where.first) && onScreen(size, where.second) ? where : null;
    },
    async run(s, device, gesture, where) {
      let doc = DOCS.coding;
      s.serve = () => ({ status: 200, body: s.on || doc });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(STOP);
      await sleep(SEEN_MS);
      const read = hold(s);
      // the tab shown again: its document stopped meanwhile in another tab
      await s.page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
      if (!(await until(() => read.arrived, 9000))) throw new Error('the page read nothing as the tab was shown');
      const drawn = () => under(s.page, ...where.second, RESUME);
      if (gesture === 'held') {
        await s.page.focus(STOP);
        return { repeats: await held(s.page, () => { doc = DOCS.stopped; read.open(); }, drawn) };
      }
      await arm(s.page, where.second, RESUME);
      await first(s.page, device, where.first);
      doc = DOCS.stopped;
      read.open();
      const landed = await until(drawn);
      await second(s.page, device, where.second);
      return { landed, gap: await gapOf(s.page) };
    },
    async control(s, device, where) {
      s.serve = () => ({ status: 200, body: DOCS.stopped });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(RESUME);
      await sleep(SEEN_MS);
      await once(s.page, device, where.second);
    },
  },
  'export ending': {
    async open(s, device) {
      await s.page.goto(`${BASE}/#doc/${READY}`);
      await s.page.waitForSelector('[data-action="export"]', { state: 'visible' });
      await seen(s.page, device, '[data-action="export"]:visible');
      await s.page.waitForSelector(OPTION, { state: 'visible' });
      await sleep(SEEN_MS);
    },
    async where(ctx, size, device) {
      const s = await stage(ctx, size);
      await PATHS['export ending'].open(s, device);
      const before = await boxOf(s.page, OPTION);
      await once(s.page, device, centre(before));
      await until(() => s.acts.length > 0);
      await sleep(500);
      const after = await boxOf(s.page, OPTION);
      await s.page.close();
      // a point of the option where it is drawn and where it is once its file is made, else where it is then
      const both = overlap(before, after);
      const where = { first: both || centre(before), second: both || centre(after) };
      return onScreen(size, where.first) && onScreen(size, where.second) ? where : null;
    },
    async run(s, device, gesture, where) {
      await PATHS['export ending'].open(s, device);
      // the option offered again once its file is made (MADE_HOLD_MS and the page's read), the focus given back
      const drawn = () => s.page.evaluate(sel => { const el = document.querySelector(sel); return Boolean(el && !el.disabled && document.activeElement === el); }, OPTION);
      if (gesture === 'held') {
        await s.page.focus(OPTION);
        return { repeats: await held(s.page, null, async () => s.acts.length > 0 && drawn()) };
      }
      await first(s.page, device, where.first);
      await sleep(150);
      const landed = await under(s.page, ...where.second, OPTION);
      await second(s.page, device, where.second);
      await until(drawn, 6000);
      return { landed };
    },
    async control(s, device) {
      await PATHS['export ending'].open(s, device);
      await once(s.page, device, centre(await boxOf(s.page, OPTION)));
    },
  },
  failure: {
    async where(ctx, size) {
      const s = await stage(ctx, size);
      s.serve = () => ({ status: 503, body: { error: 'Service unavailable.' } });
      await s.page.goto(`${BASE}/#doc/${A}`);
      const point = centre(await boxOf(s.page, AGAIN));
      await s.page.close();
      return onScreen(size, point) ? { first: point, second: point } : null;
    },
    async run(s, device, gesture, where) {
      s.serve = () => ({ status: 503, body: { error: 'Service unavailable.' } });
      await s.page.goto(`${BASE}/#documents`);
      if (!(await rowAt(s.page, where.first))) throw new Error('no list row under the press');
      const drawn = () => under(s.page, ...where.second, AGAIN);
      let shown = 0;
      if (gesture === 'held') {
        await focusRow(s.page, where.first);
        const repeats = await held(s.page, null, async () => { const now = await drawn(); if (now && !shown) shown = s.reads; return now; });
        await sleep(600);
        if (shown && s.reads > shown) s.acts.push('read');
        return { repeats };
      }
      await arm(s.page, where.second, AGAIN);
      await first(s.page, device, where.first);
      const landed = await until(drawn);
      shown = s.reads;
      await second(s.page, device, where.second);
      await sleep(600);
      if (s.reads > shown) s.acts.push('read');  // Try again pressed: the document read once more
      return { landed, gap: await gapOf(s.page) };
    },
    async control(s, device, where) {
      s.serve = () => ({ status: 503, body: { error: 'Service unavailable.' } });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(AGAIN);
      await sleep(SEEN_MS);
      const shown = s.reads;
      await once(s.page, device, where.second);
      await sleep(600);
      if (s.reads > shown) s.acts.push('read');
    },
  },
};

// one person debugging a run alone narrows them (D794_PATHS, D794_DEVICES, D794_FONTS: comma lists); the module never does
const only = (name, list) => (process.env[name] ? list.filter(item => process.env[name].split(',').includes(String(item))) : list);

async function main() {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const font of only('D794_FONTS', FONTS)) {
      for (const device of only('D794_DEVICES', Object.keys(DEVICES))) {
        const { ctx, close } = await context(browser, device, font);
        try {
          for (const [name, spec] of Object.entries(PATHS).filter(([path]) => only('D794_PATHS', Object.keys(PATHS)).includes(path))) {
            // the size: the device's own, else the next of its sizes where the path's presses are on the screen
            let size = null;
            let where = null;
            for (const candidate of DEVICES[device].sizes) {
              where = await spec.where(ctx, candidate, device).catch(() => null);
              if (where) { size = candidate; break; }
            }
            for (const gesture of [...GESTURES[device], 'control', ...(name === 'poll' && device === 'desktop' ? ['aimed'] : [])]) {
              const out = { path: name, device, gesture, font, viewport: size ? size.join('x') : null, acts: [], errors: [] };
              if (!where) {
                out.errors.push('no size of the device\'s puts the path\'s presses on the screen');
                console.log('RESULT', JSON.stringify(out));
                continue;
              }
              let s = null;
              for (let attempt = 1; attempt <= 3; attempt += 1) {
                for (const field of ['landed', 'gap', 'repeats']) delete out[field];  // judged on this attempt's alone
                s = await stage(ctx, size);
                out.attempts = attempt;
                try {
                  if (gesture === 'control') await spec.control(s, device, where);
                  else Object.assign(out, await spec.run(s, device, gesture, where));
                } catch (error) {
                  s.errors.push(String(error && error.stack || error));
                }
                // a press 450 ms or more after the draw is no press of the gesture: made again on a fresh page
                if (!(['taps', 'aimed'].includes(gesture) && out.gap !== null && out.gap >= 450) || attempt === 3) break;
                await s.page.close();
              }
              try {
                await sleep(900);
                // a chip pressed: nothing sent, but the box given another date than the card's suggestion
                const box = await s.page.evaluate(() => document.querySelector('[data-date-card] #needDate')?.value ?? null);
                if (box && box !== DOCS.waiting.date_read.suggested.date) s.acts.push('pick');
              } catch (error) {
                s.errors.push(String(error && error.stack || error));
              }
              out.acts = s.acts;
              out.errors = s.errors;
              out.points = [where.first, where.second].map(point => point.map(Math.round));
              console.log('RESULT', JSON.stringify(out));
              await s.page.close();
            }
          }
        } finally {
          await close();
        }
      }
    }
  } finally {
    await browser.close();
  }
  console.log('DONE');
}

main().catch(error => { console.error(error); process.exit(1); });
