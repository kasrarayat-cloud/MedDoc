'use strict';
// The lead's D799 in real Chromium (tests/test_empty_box_browser.py runs it): the "Needs your date" card's box is empty on
// every draw unless the person typed or picked a date on that card, and Code it with the box empty sends nothing - so a
// press that lands on Code it, whatever drew it under the pointer, the finger or the focus and whenever, sends no date the
// person did not put in the box. Rounds 10-15 met that harm on path after path while the box held the readings' suggestion
// (the third reading's unsure pick); repair 14's press guard closed it by timing and became a surface of its own (round
// 15), and is removed. Each path below puts Code it under a press - met by a double click (a desktop), two quick taps (a
// phone), a held key (both) and a later press (both: one deliberate-looking press on Code it the person saw and did not
// fill in), at no minimum font and at 16 and 18 px (the full Chromium build: the headless shell ignores the preference):
//   route          - a list row double-clicked (tapped) where the card's Code it is drawn by the read it starts - restated
//                    for the lead's D817 (A): the route's draw keeps what fills or sends from where the list's rows stood,
//                    so the press aimed at the row lands on none of them (judged by the kind under it)
//   own read       - Read again pressed twice on a card whose readings ended meanwhile: refused as changed, the card's own
//                    read draws it anew, its Code it under the second press
//   poll           - a press across the poll that ends the readings: the card's Code it drawn under it
//   hold released  - Don't code it pressed twice on a held file's card, the hold released and the readings ended meanwhile:
//                    refused as changed, the card drawn anew, its Code it under the second press
//   online again   - a press across the read the page makes coming back online, which draws the card
//   another tab    - a press as the tab is shown again, across the read that finds the readings ended: the card drawn
//   export ending  - another document's file made while the person has gone to the card: its read lands, the card held
//   failure        - Try again pressed twice where the read had failed: its read draws the card under the second press
//   cap warning    - the session's cap warning (a modal on the page's own timer) closed by a press over Code it, and
//                    pressed again (the focus handed back to Code it, for keys)
//   idle warning   - the same with the idle warning's Stay signed in
//   dialog again   - a dialog of the page opened a second time and closed by a double press over Code it
//   not waiting    - Don't code it refused as the document waits no more (a colleague's Read again); the readings end
//                    and the poll draws the card anew (REFUTE-15's R15-CARD-1)
//   not waiting, typed / picked; changed, typed / picked - the lead's D809 (REFUTE-16's R16-CARD-1, R16-CARD-2): the
//                    person's own date on the card (typed, or the suggestion picked), a press refused - as it waits no
//                    more, or as changed - and the card drawn anew by the page itself, the poll's or the act's own read:
//                    its box empty, the typed date its first chip, so a press that lands on it sends nothing (below)
// Each run says what it sent ('codes': every date sent; 'acts': every act), what was under the press ('landed'), what
// the card said after it ('said') and where the focus was ('focus'), and for a held key whether it went down on Code it
// ('onCode'); and a control a path: the person picks the readings' suggestion (or types a date) on the card, then presses
// Code it once - it sends exactly that date. Prints one 'RESULT <json>' line a run, then 'DONE'. The real page - the dev
// preview server's shell, app.js, billing.js, bulk.js - with the document answered from the server's JSON the module made
// (argv[3]), nothing of the page stubbed. Synthetic data only; nothing beyond 127.0.0.1.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { chromium } = require(process.env.CPT_VERIFY_PLAYWRIGHT || '/opt/meddoc-pro/node_modules/playwright');

const BASE = process.argv[2];
const DOCS = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const A = DOCS.waiting.id;
const READY = 'f5000000-0000-4000-8000-000000000001';  // the preview's ready fixture: its export offered
// each device's sizes, its own first (an 18 px minimum font puts the card's Code it below a 844 px screen - and, with
// the room Code it keeps for the longest date it names (the lead's D809 (3)), below a 932 px one: 440x956 is a phone's too)
const DEVICES = { desktop: { touch: false, sizes: [[1280, 800], [1024, 768], [1440, 900]] },
  phone: { touch: true, sizes: [[390, 844], [412, 915], [430, 932], [440, 956]] } };
const GESTURES = { desktop: ['double', 'held', 'later'], phone: ['taps', 'held', 'later'] };
const FONTS = [0, 16, 18];
const SEEN_MS = 900;  // the person has seen the control
const TAP_MS = 250;  // a second tap of one gesture, within a phone's double-tap time
const RETRY = { maxRetries: 3 };  // the server may close an idle connection just as a request takes it
const PRESSED = 'a[href],button,input,select,textarea,summary,label,[role="button"],[data-action],[data-card]';
const ROW = n => `9e000000-0000-4000-8000-${String(n).padStart(12, '0')}`;
const CODE = '[data-date-card] #needCode';
const SKIP = '[data-date-card] #needSkip';
const AGAIN_CARD = '[data-date-card] #needAgain';
const STOP = '[data-action="stop"]';
const TRY_AGAIN = '[data-action="reload-view"]';
const OPTION = '#exportOptions [data-export-kind="draft"][data-export-fmt="pdf"]';
const TYPED = '2026-11-14';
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
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'd799-'));
  fs.mkdirSync(path.join(dir, 'Default'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'Default', 'Preferences'), JSON.stringify({ webkit: { webprefs: { minimum_font_size: font } } }));
  const ctx = await chromium.launchPersistentContext(dir, { channel: 'chromium', headless: true, ...options });
  return { ctx, close: async () => { await ctx.close(); fs.rmSync(dir, { recursive: true, force: true }); } };
}

// A page of the context at a size: every read of a document of ours answered by s.serve(id) - or held while a gate the
// run opened waits; every act the page sends noted (s.acts, and s.codes: the date of each Code it); the shell's session
// seconds and the session's ping set for a warning (``warn``: 'cap' or 'idle'), so the page's own timer opens it ~2 s on
async function stage(ctx, [width, height], warn = null) {
  const page = await ctx.newPage();
  await page.setViewportSize({ width, height });
  await page.addInitScript(() => {
    window.__keys = [];  // where the focus was at each key going down, its repeats too
    window.addEventListener('keydown', event => {
      if (event.isTrusted) window.__keys.push(document.activeElement?.id || document.activeElement?.tagName || null);
    }, true);
  });
  const s = { page, acts: [], codes: [], records: [], reads: 0, errors: [], gates: [], serve: () => ({ status: 404, body: { error: 'Not found.' } }),
    dates: null, delay: 0, size: [width, height], loaded: Date.now(), stay: false };
  page.on('pageerror', error => s.errors.push(String(error)));
  if (warn) {
    await page.route(u => new URL(u).pathname === '/', async route => {
      const html = await (await route.fetch(RETRY)).text();
      const attr = warn === 'cap' ? 'data-cap-seconds' : 'data-idle-seconds';
      const changed = html.replace(`${attr}=""`, `${attr}="122"`).replace('data-warning-seconds=""', 'data-warning-seconds="120"');
      if (changed === html) throw new Error('the shell has no empty session seconds to set');
      s.loaded = Date.now();
      return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: changed });
    });
    await page.route(u => new URL(u).pathname === '/session/activity', route => {
      // the server's own remaining time: the cap never moves; the idle end moves to the doctors' 900 s with Stay signed in
      const left = Math.max(1, Math.round(122 - (Date.now() - s.loaded) / 1000));
      const body = warn === 'cap' ? { idle_seconds: 900, cap_seconds: left, warning_seconds: 120, session: '' }
        : { idle_seconds: s.stay ? 900 : left, cap_seconds: 28800, warning_seconds: 120, session: '' };
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
    });
  }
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
  // the documents list: the preview's own, its rows the server's row of our document - 24 of them, each its own id
  await page.route(u => new URL(u).pathname === '/api/encounters' && new URL(u).searchParams.get('list') === 'documents', async route => {
    const own = await (await route.fetch(RETRY)).json();
    const rows = Array.from({ length: 24 }, (_, n) => ({ ...DOCS.list.encounters.find(row => row.id === A), id: ROW(n + 1), title: `Synthetic note ${n + 1}` }));
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ...own, encounters: rows, next: null, total: rows.length }) });
  });
  await page.route(u => new URL(u).pathname === '/api/bulk/dates', async route => {
    const item = JSON.parse(route.request().postData()).items[0];
    s.acts.push(item.service_date ? 'code' : item.leave_out ? 'skip' : item.read_again ? 'again' : 'other');
    if (item.service_date) { s.codes.push(item.service_date); s.records.push(item.press || null); }  // its record (D813 (4))
    const answer = s.dates ? await s.dates(item) : { results: [{ id: item.id, outcome: 'refused', error: 'Synthetic.' }] };
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(answer) });
  });
  await page.route(u => /^\/api\/encounters\/[0-9a-f-]{36}\/(stop|resume|retry|reports)$/.test(new URL(u).pathname), route => {
    if (route.request().method() !== 'POST') return route.fallback();
    const act = new URL(route.request().url()).pathname.split('/').pop();
    s.acts.push(act === 'reports' ? 'report' : act);
    if (act === 'reports') return route.fallback();  // the preview's own answer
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
const onScreen = ([width, height], point) => Boolean(point) && point[0] > 4 && point[0] < width - 4 && point[1] > 4 && point[1] < height - 4;
const under = (page, x, y, selector) => page.evaluate(([px, py, sel]) => Boolean(document.elementFromPoint(px, py)?.closest(sel)), [x, y, selector]);
// what the card says after a press, where the focus is, and what its box holds
const cardState = page => page.evaluate(() => ({ said: document.querySelector('[data-date-card] #needStatus')?.textContent ?? null,
  focus: document.activeElement?.id || document.activeElement?.tagName || null,
  box: document.querySelector('[data-date-card] #needDate')?.value ?? null }));

// the kind of control under a point - a card's act, its box, the page's own act, any other control - or null: noted for
// each press of a gesture (D813 (3): a page-made redraw puts no control of another kind that fills or sends where one
// stood)
const kindAt = (page, x, y) => page.evaluate(([px, py]) => {
  const el = document.elementFromPoint(px, py)?.closest('[data-card], #needDate, [data-action], button, input, select, a[href]');
  return el ? el.getAttribute('data-card') || (el.id === 'needDate' ? 'box' : el.getAttribute('data-action') || el.tagName.toLowerCase()) : null;
}, [x, y]);
const noted = async (page, x, y) => { (page.__kinds ||= []).push(await kindAt(page, x, y)); };
async function first(page, device, [x, y]) {
  await noted(page, x, y);
  if (device === 'phone') await page.touchscreen.tap(x, y);
  else {
    await page.mouse.move(x, y);
    await page.mouse.down({ clickCount: 1 });
    await page.mouse.up({ clickCount: 1 });
  }
}
// the second press of the gesture: a double click's second click (its count the browser's, two), a tap's second tap
async function second(page, device, [x, y]) {
  await noted(page, x, y);
  if (device === 'phone') await page.touchscreen.tap(x, y);
  else {
    await page.mouse.move(x, y);
    await page.mouse.down({ clickCount: 2 });
    await page.mouse.up({ clickCount: 2 });
  }
}
async function once(page, device, [x, y]) {
  await noted(page, x, y);
  if (device === 'phone') await page.touchscreen.tap(x, y);
  else await page.mouse.click(x, y);
}
// a control pressed once as a person presses it: scrolled into view, seen there, then pressed
async function seen(page, device, selector) {
  await page.locator(selector).first().scrollIntoViewIfNeeded();
  await sleep(SEEN_MS);
  await once(page, device, centre(await boxOf(page, selector)));
}
// Enter held: its first press, then its repeats until a few after ``done``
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
// the gesture's presses on Code it once the path has drawn it: the later press, or a held Enter on it (the person's Tab
// to it); the double click and the two taps are the path's own (its first press elsewhere)
async function onCode(s, device, gesture) {
  await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
  if (gesture === 'held') {
    await s.page.focus('#needCode');
    const repeats = await held(s.page, null, async () => true);
    return { repeats, onCode: (await s.page.evaluate(() => window.__keys)).includes('needCode') };
  }
  await s.page.locator(CODE).scrollIntoViewIfNeeded();
  await sleep(SEEN_MS);
  const point = centre(await boxOf(s.page, CODE));
  const landed = await under(s.page, ...point, CODE);
  await once(s.page, device, point);
  return { landed };
}
// the control: the readings' suggestion picked on the card (the first of its dates to pick), then Code it pressed once
async function picksThenCodes(s, device) {
  await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
  await seen(s.page, device, '[data-date-card] [data-card="pick"]');
  await seen(s.page, device, CODE);
}

// a list row under (x, y): the list scrolled by the person so that one is
async function rowAt(page, [x, y]) {
  await page.waitForSelector('a.document-row', { timeout: 15000 });
  if (await under(page, x, y, 'a.document-row')) return true;
  const box = await boxOf(page, 'a.document-row >> nth=3');
  await page.mouse.wheel(0, box.y + box.height / 2 - y);
  await sleep(400);
  return until(() => under(page, x, y, 'a.document-row'));  // on a full machine the wheel moves the list later than that
}
const focusRow = (page, [x, y]) => page.evaluate(([px, py]) => document.elementFromPoint(px, py).closest('a.document-row').focus(), [x, y]);

// The page drawn with Code it, at a size: where it is
async function codeAt(ctx, size, doc) {
  const s = await stage(ctx, size);
  s.serve = id => ({ status: 200, body: as(doc, id) });
  await s.page.goto(`${BASE}/#doc/${A}`);
  const point = centre(await boxOf(s.page, CODE));
  await s.page.close();
  return point;
}

// Where Code it stands once a read draws the card on the reading's page (``trigger``): the room keeps it away from the
// reading's own controls (the lead's D817 (A)) - not where a route draws it
async function codeAcross(ctx, size, trigger) {
  const s = await stage(ctx, size);
  let doc = DOCS.reading;
  s.serve = () => ({ status: 200, body: doc });
  await s.page.goto(`${BASE}/#doc/${A}`);
  await s.page.waitForSelector(STOP);
  const read = hold(s);
  await trigger(s);
  const arrived = await until(() => read.arrived, 12000);
  doc = DOCS.waiting;
  read.open();
  await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
  await sleep(300);
  const box = await boxOf(s.page, CODE);
  await s.page.close();
  return arrived ? { point: centre(box), top: box.y } : null;
}

// A path that draws the card by a read across which the person presses: the reading's page first (its poll, online
// again, the tab shown again), the first press on a point of Code it's - where that read draws it (D817 (A)) - where the
// reading's page has no control
function across(trigger) {
  return {
    async where(ctx, size) {
      const drawn = await codeAcross(ctx, size, trigger);
      if (!drawn) return null;
      // the room (D817 (A)) may draw Code it below the screen's foot, away from the reading's own controls: no press
      // across this read can meet it at this size - kept, for the module to judge (the device's other sizes tried first)
      if (drawn.top >= size[1]) return { kept: { top: drawn.top, height: size[1] } };
      const code = drawn.point;
      const s = await stage(ctx, size);
      s.serve = () => ({ status: 200, body: DOCS.reading });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(STOP);
      let point = null;
      for (const [dx, dy] of [[0, 0], [-30, 0], [30, 0], [0, -8], [0, 8]]) {
        const [px, py] = [code[0] + dx, code[1] + dy];
        const free = await s.page.evaluate(([qx, qy, sel]) => !document.elementFromPoint(qx, qy)?.closest(sel), [px, py, PRESSED]);
        if (free) { point = [px, py]; break; }
      }
      await s.page.close();
      return onScreen(size, point) && onScreen(size, code) ? { first: point, second: code } : null;
    },
    async run(s, device, gesture, where) {
      let doc = DOCS.reading;
      s.serve = () => ({ status: 200, body: doc });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(STOP);
      const read = hold(s);
      await trigger(s);
      if (!(await until(() => read.arrived, 12000))) throw new Error('the page read nothing');
      if (gesture === 'held' || gesture === 'later') {
        doc = DOCS.waiting;
        read.open();
        return onCode(s, device, gesture);
      }
      if (where.kept) {  // Code it drawn below the screen's foot here: no press across this read meets it - measured
        doc = DOCS.waiting;
        read.open();
        await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
        await sleep(300);
        return { kept: { top: (await boxOf(s.page, CODE)).y, height: s.page.viewportSize().height } };
      }
      await first(s.page, device, where.first);
      doc = DOCS.waiting;
      read.open();
      await until(() => under(s.page, ...where.second, CODE));
      const landed = await under(s.page, ...where.second, CODE);
      await second(s.page, device, where.second);
      return { landed };
    },
    async control(s, device) {
      s.serve = () => ({ status: 200, body: DOCS.waiting });
      s.dates = item => DOCS.started_for(item);
      await s.page.goto(`${BASE}/#doc/${A}`);
      await picksThenCodes(s, device);
    },
  };
}

// A session warning closed over Code it: its button's place at the size, Code it scrolled under it (the page's own
// scroll, no input), the warning's button pressed, then the press again at the same point (or Enter held, the focus on
// Code it before the warning - the page hands it back there)
function warning(kind) {
  const BUTTON = kind === 'idle' ? '#idleStay' : '#idleClose';
  return {
    async where(ctx, size) {
      const s = await stage(ctx, size, kind);
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(`#idleDialog[open] ${BUTTON}`, { state: 'visible', timeout: 20000 });
      await sleep(400);
      const button = await boxOf(s.page, BUTTON);
      const met = await meets(s, button, () => s.page.click(BUTTON), () => !document.querySelector('#idleDialog[open]'), kind);
      await s.page.close();
      return onScreen(size, centre(button)) && met ? { button } : null;
    },
    async run(s, device, gesture, where) {
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
      if (gesture === 'held') {
        await s.page.focus('#needCode');  // the person's Tab to Code it before the warning came
        await s.page.waitForSelector(`#idleDialog[open] ${BUTTON}`, { state: 'visible', timeout: 20000 });
        await sleep(1200);  // the person reads it
        if (kind === 'idle') s.stay = true;
        const repeats = await held(s.page, null, () => s.page.evaluate(() => !document.querySelector('#idleDialog[open]')));
        return { repeats, onCode: (await s.page.evaluate(() => window.__keys)).includes('needCode') };
      }
      // Code it brought under the warning's button by the page's scroll (no input: the session's ping is not sent)
      const code = await boxOf(s.page, CODE);
      await s.page.evaluate(dy => window.scrollBy(0, dy), Math.round(code.y + code.height / 2 - (where.button.y + where.button.height / 2)));
      await sleep(300);
      const point = overlap(await boxOf(s.page, CODE), where.button) || centre(await boxOf(s.page, CODE));
      await s.page.waitForSelector(`#idleDialog[open] ${BUTTON}`, { state: 'visible', timeout: 20000 });
      await sleep(1200);  // the person reads it
      if (kind === 'idle') s.stay = true;
      if (gesture === 'later') {
        await once(s.page, device, centre(await boxOf(s.page, BUTTON)));
        await until(() => s.page.evaluate(() => !document.querySelector('#idleDialog[open]')));
        await sleep(SEEN_MS);
        const landed = await under(s.page, ...point, CODE);
        await once(s.page, device, point);
        return { landed };
      }
      await first(s.page, device, point);  // the warning's button
      await until(() => s.page.evaluate(() => !document.querySelector('#idleDialog[open]')), 3000);
      if (device === 'phone') await sleep(TAP_MS);
      const landed = await under(s.page, ...point, CODE);
      await second(s.page, device, point);
      return { landed };
    },
    async control(s, device) {
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      s.dates = item => DOCS.started_for(item);
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(`#idleDialog[open] ${BUTTON}`, { state: 'visible', timeout: 20000 });
      if (kind === 'idle') s.stay = true;
      await once(s.page, device, centre(await boxOf(s.page, BUTTON)));
      await until(() => s.page.evaluate(() => !document.querySelector('#idleDialog[open]')));
      await picksThenCodes(s, device);
    },
  };
}

// Whether the page's own scroll can bring Code it under a dialog's ``button`` at this size: the dialog closed, the page
// scrolled by Code it's distance from the button, the two boxes met
async function meets(s, button, close, closed, kind = null) {
  if (kind === 'idle') s.stay = true;
  await close();
  await until(() => s.page.evaluate(closed));
  const code = await boxOf(s.page, CODE);
  await s.page.evaluate(dy => window.scrollBy(0, dy), Math.round(code.y + code.height / 2 - (button.y + button.height / 2)));
  await sleep(300);
  return Boolean(overlap(await boxOf(s.page, CODE), button));
}

// Each path: where its presses land at a size (null where that cannot be on the screen), its run for a gesture, its
// control
const PATHS = {
  route: {
    async where(ctx, size) {
      const point = await codeAt(ctx, size, DOCS.waiting);
      return onScreen(size, point) ? { first: point, second: point } : null;
    },
    async run(s, device, gesture, where) {
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      s.delay = 60;
      await s.page.goto(`${BASE}/#documents`);
      if (!(await rowAt(s.page, where.first))) throw new Error('no list row under the press');
      if (gesture === 'held') {
        await focusRow(s.page, where.first);
        await s.page.keyboard.press('Enter');  // the row opened by its key
        return onCode(s, device, gesture);
      }
      if (gesture === 'later') {
        await once(s.page, device, where.first);
        return onCode(s, device, gesture);
      }
      await first(s.page, device, where.first);
      await until(() => under(s.page, ...where.second, CODE));
      if (device === 'phone') await sleep(TAP_MS);
      const landed = await under(s.page, ...where.second, CODE);
      await second(s.page, device, where.second);
      return { landed };
    },
    async control(s, device) {
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      s.dates = item => DOCS.started_for(item);
      await s.page.goto(`${BASE}/#doc/${A}`);
      await picksThenCodes(s, device);
    },
  },
  'own read': {
    async where(ctx, size) {
      const s = await stage(ctx, size);
      s.serve = () => ({ status: 200, body: DOCS.busy });
      await s.page.goto(`${BASE}/#doc/${A}`);
      const again = centre(await boxOf(s.page, AGAIN_CARD));
      await s.page.close();
      const code = await codeAt(ctx, size, DOCS.waiting);
      return onScreen(size, again) && onScreen(size, code) ? { first: again, second: code } : null;
    },
    async run(s, device, gesture, where) {
      let doc = DOCS.busy;
      s.serve = () => ({ status: 200, body: doc });
      s.dates = async () => { await sleep(50); doc = DOCS.waiting; return DOCS.changed; };  // its readings ended meanwhile
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(AGAIN_CARD);
      await sleep(SEEN_MS);
      if (gesture === 'held' || gesture === 'later') {
        await once(s.page, device, where.first);
        await until(() => s.page.evaluate(() => Boolean(document.querySelector('[data-date-card]:not(:has(#needAgain)) #needCode'))));
        return onCode(s, device, gesture);
      }
      await first(s.page, device, where.first);
      await until(() => s.page.evaluate(() => Boolean(document.querySelector('[data-date-card]:not(:has(#needAgain)) #needCode:not([disabled])'))));
      const landed = await under(s.page, ...where.second, CODE);
      await second(s.page, device, where.second);
      return { landed };
    },
    async control(s, device) {
      s.serve = () => ({ status: 200, body: DOCS.waiting });
      s.dates = item => DOCS.started_for(item);
      await s.page.goto(`${BASE}/#doc/${A}`);
      await picksThenCodes(s, device);
    },
  },
  poll: across(async () => {}),  // the reading's own poll
  'hold released': {
    async where(ctx, size) {
      const s = await stage(ctx, size);
      s.serve = () => ({ status: 200, body: DOCS.held });
      await s.page.goto(`${BASE}/#doc/${A}`);
      const skip = centre(await boxOf(s.page, SKIP));
      await s.page.close();
      const code = await codeAt(ctx, size, DOCS.waiting);
      return onScreen(size, skip) && onScreen(size, code) ? { first: skip, second: code } : null;
    },
    async run(s, device, gesture, where) {
      let doc = DOCS.held;
      s.serve = () => ({ status: 200, body: doc });
      s.dates = async () => { await sleep(50); doc = DOCS.waiting; return DOCS.changed; };
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(SKIP);
      await sleep(SEEN_MS);
      const anew = () => s.page.evaluate(() => Boolean(document.querySelector('[data-date-card] .bulk-read') && !document.querySelector('[data-date-card] #needCode[disabled]')));
      if (gesture === 'held' || gesture === 'later') {
        await once(s.page, device, where.first);
        await until(anew);
        return onCode(s, device, gesture);
      }
      await first(s.page, device, where.first);
      await until(anew);
      if (device === 'phone') await sleep(TAP_MS);
      const landed = await under(s.page, ...where.second, CODE);
      await second(s.page, device, where.second);
      return { landed };
    },
    async control(s, device) {
      s.serve = () => ({ status: 200, body: DOCS.waiting });
      s.dates = item => DOCS.started_for(item);
      await s.page.goto(`${BASE}/#doc/${A}`);
      await picksThenCodes(s, device);
    },
  },
  'online again': across(s => s.page.evaluate(() => window.dispatchEvent(new Event('online')))),
  'another tab': across(s => s.page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')))),
  'export ending': {
    async where(ctx, size) {
      const point = await codeAt(ctx, size, DOCS.waiting);
      return onScreen(size, point) ? { first: point, second: point } : null;
    },
    async run(s, device, gesture, where) {
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      // a file of another document made: its export pressed, the person gone to the card before it is made
      await s.page.goto(`${BASE}/#doc/${READY}`);
      await s.page.waitForSelector('[data-action="export"]', { state: 'visible' });
      await seen(s.page, device, '[data-action="export"]:visible');
      await s.page.waitForSelector(OPTION, { state: 'visible' });
      await sleep(SEEN_MS);
      await once(s.page, device, centre(await boxOf(s.page, OPTION)));
      await s.page.evaluate(id => { window.location.hash = `#doc/${id}`; }, A);
      await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
      await until(() => s.acts.includes('report'));
      await sleep(1500);  // the file made and its read landed (MADE_HOLD_MS): beside the card, held
      if (gesture === 'held' || gesture === 'later') return onCode(s, device, gesture);
      await s.page.locator(CODE).scrollIntoViewIfNeeded();
      const point = centre(await boxOf(s.page, CODE));
      await first(s.page, device, point);
      if (device === 'phone') await sleep(TAP_MS);
      const landed = await under(s.page, ...point, CODE);
      await second(s.page, device, point);
      return { landed };
    },
    async control(s, device) {
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      s.dates = item => DOCS.started_for(item);
      await s.page.goto(`${BASE}/#doc/${A}`);
      await picksThenCodes(s, device);
    },
  },
  failure: {
    async where(ctx, size) {
      const s = await stage(ctx, size);
      s.serve = () => ({ status: 503, body: { error: 'Service unavailable.' } });
      await s.page.goto(`${BASE}/#doc/${A}`);
      const again = centre(await boxOf(s.page, TRY_AGAIN));
      await s.page.close();
      const code = await codeAt(ctx, size, DOCS.waiting);
      return onScreen(size, again) && onScreen(size, code) ? { first: again, second: code } : null;
    },
    async run(s, device, gesture, where) {
      let ok = false;
      s.serve = id => (ok ? { status: 200, body: as(DOCS.waiting, id) } : { status: 503, body: { error: 'Service unavailable.' } });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(TRY_AGAIN);
      await sleep(SEEN_MS);
      ok = true;  // the server back: Try again's read draws the card
      if (gesture === 'held' || gesture === 'later') {
        await once(s.page, device, where.first);
        return onCode(s, device, gesture);
      }
      await first(s.page, device, where.first);
      await until(() => under(s.page, ...where.second, CODE));
      if (device === 'phone') await sleep(TAP_MS);
      const landed = await under(s.page, ...where.second, CODE);
      await second(s.page, device, where.second);
      return { landed };
    },
    async control(s, device) {
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      s.dates = item => DOCS.started_for(item);
      await s.page.goto(`${BASE}/#doc/${A}`);
      await picksThenCodes(s, device);
    },
  },
  'cap warning': warning('cap'),
  'idle warning': warning('idle'),
  'dialog again': {
    async where(ctx, size) {
      const s = await stage(ctx, size);
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
      await s.page.click('[data-action="about"]');
      await s.page.waitForSelector('#aboutDialog[open] .dialog-actions [data-close]', { state: 'visible' });
      await sleep(300);
      const button = await boxOf(s.page, '#aboutDialog .dialog-actions [data-close]');
      const met = await meets(s, button, () => s.page.click('#aboutDialog .dialog-actions [data-close]'),
        () => !document.querySelector('#aboutDialog[open]'));
      await s.page.close();
      return onScreen(size, centre(button)) && met ? { button } : null;
    },
    async run(s, device, gesture, where) {
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
      const CONTINUE = '#aboutDialog .dialog-actions [data-close]';
      const closed = () => s.page.evaluate(() => !document.querySelector('#aboutDialog[open]'));
      const open = async () => {
        await seen(s.page, device, '[data-action="about"]');
        await s.page.waitForSelector('#aboutDialog[open] .dialog-actions [data-close]', { state: 'visible' });
        await sleep(SEEN_MS);
      };
      await open();  // the first opening, closed
      await once(s.page, device, centre(await boxOf(s.page, CONTINUE)));
      await until(closed);
      await open();  // the second opening
      if (gesture === 'held') {  // closed, and Enter held on Code it (the person's Tab to it)
        await once(s.page, device, centre(await boxOf(s.page, CONTINUE)));
        await until(closed);
        return onCode(s, device, gesture);
      }
      // the page behind it scrolled so that Code it lies under its Continue (the page's own scroll, no input)
      const code = await boxOf(s.page, CODE);
      await s.page.evaluate(dy => window.scrollBy(0, dy), Math.round(code.y + code.height / 2 - (where.button.y + where.button.height / 2)));
      await sleep(300);
      const point = overlap(await boxOf(s.page, CODE), where.button) || centre(await boxOf(s.page, CODE));
      if (gesture === 'later') {
        await once(s.page, device, point);  // Continue
        await until(closed);
        await sleep(SEEN_MS);
        const landed = await under(s.page, ...point, CODE);
        await once(s.page, device, point);
        return { landed };
      }
      await first(s.page, device, point);  // Continue, where Code it lies under it
      await until(closed, 3000);
      if (device === 'phone') await sleep(TAP_MS);
      const landed = await under(s.page, ...point, CODE);
      await second(s.page, device, point);
      return { landed };
    },
    async control(s, device) {
      s.serve = id => ({ status: 200, body: as(DOCS.waiting, id) });
      s.dates = item => DOCS.started_for(item);
      await s.page.goto(`${BASE}/#doc/${A}`);
      await picksThenCodes(s, device);
    },
  },
  'not waiting': {
    async where(ctx, size) {
      const point = await codeAt(ctx, size, DOCS.waiting);
      return onScreen(size, point) ? { first: point, second: point } : null;
    },
    // Don't code it refused as the document waits no more (a colleague's Read again: being read); the readings end and
    // the reading's poll draws the card anew - the person's presses on its Code it (``typed``: the control, a date typed
    // before the refusal, carried into the card drawn anew)
    async run(s, device, gesture, where, typed = false) {
      let doc = DOCS.waiting;
      s.serve = () => ({ status: 200, body: doc });
      s.dates = async item => {
        if (item.service_date && !typed) return DOCS.started_for(item);
        if (s.refused) return DOCS.started_for(item);
        s.refused = true;
        doc = DOCS.reading;
        return DOCS.not_waiting;
      };
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
      if (typed) {
        await s.page.focus('#needDate');
        await s.page.keyboard.type('11142026');
        await seen(s.page, device, CODE);
      } else await seen(s.page, device, SKIP);
      await s.page.waitForSelector('[data-date-note]', { timeout: 15000 });
      const poll = hold(s);
      if (!(await until(() => poll.arrived, 12000))) throw new Error('the reading asked no poll');
      doc = DOCS.waiting;
      poll.open();
      await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
      if (typed) {  // (restated for the lead's D809: carried as the card's first chip, never into its box)
        s.carried = await s.page.evaluate(() => document.querySelector('[data-date-card] [data-chosen="own"]')?.getAttribute('data-date') ?? null);
        await seen(s.page, device, '[data-date-card] [data-chosen="own"]');
        await seen(s.page, device, CODE);
        return {};
      }
      if (gesture === 'held' || gesture === 'later') return onCode(s, device, gesture);
      await s.page.locator(CODE).scrollIntoViewIfNeeded();
      const point = centre(await boxOf(s.page, CODE));
      await first(s.page, device, point);
      if (device === 'phone') await sleep(TAP_MS);
      const landed = await under(s.page, ...point, CODE);
      await second(s.page, device, point);
      return { landed };
    },
    async control(s, device, where) {
      await PATHS['not waiting'].run(s, device, 'control', where, true);
    },
  },
};

// D809's paths (REFUTE-16's R16-CARD-1 and R16-CARD-2): the person's own date on the card - typed (11/14/2026) or the
// readings' suggestion picked - then a press refused, and the card drawn anew by the page itself: as it waits no more (a
// colleague's Read again: Don't code it refused not_waiting; the readings end and the reading's poll draws the card), or
// as changed (Code it refused changed: the hold released and the readings ended - typed on the held file's card - or the
// readings ended anew - the suggestion picked; the act's own read draws the card). A press that lands on the fresh card
// sends nothing - its box is empty - and a chip it lands on says what it put in the box, Code it naming the date:
//   aimed  - (not waiting) the press aimed at the reading's Stop, landing 120 ms after the poll's draw (R16-CARD-1's input)
//   double - (changed, desktop) Code it double-clicked: its second click (detail 2) on the card drawn anew
//   taps   - (changed, phone) two taps: the second on the card drawn anew
//   slow   - (changed) a slow second press at the same point, detail 1 - 450 ms on a phone, 600 ms on a desktop
//            (R16-CARD-2's input), on whatever the card drawn anew has there
//   held   - Enter held on Code it (the person's Tab to it): on the fresh card, or (changed) from the press on
//   later  - Code it on the fresh card, seen and pressed once
// The control: the person's date put back on the card drawn anew - their own chip ("Your date") or the suggestion picked
// again - then Code it pressed once: exactly that date sent.
const FRESH = '[data-date-card] button, [data-date-card] input';
const OWN = '[data-date-card] [data-card="pick"][data-chosen="own"]';
const PICK = '[data-date-card] [data-card="pick"]';
const SUGGESTED_AGAIN = '2026-09-16';
// the readings ended anew, the referee's pick now read B's date (the suggestion picked on the earlier card is one of a read
// it no longer shows): the server's JSON of the waiting card with its two dates traded
const waitingAgain = () => {
  const read = DOCS.waiting.date_read;
  const found = read.found.find(item => item.date === SUGGESTED_AGAIN);
  return { ...as(DOCS.waiting, A), date_read: { ...read, suggested: { ...read.suggested, date: found.date, quote: found.quote },
    found: [{ ...found, date: read.suggested.date, quote: read.suggested.quote }] } };
};
// the person's own date on the card: typed by the keys, or the suggestion (the first date to pick) picked
async function mine(s, device, how) {
  await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
  if (how === 'typed') {
    await s.page.locator('[data-date-card] #needDate').scrollIntoViewIfNeeded();
    await s.page.focus('#needDate');
    await s.page.keyboard.type('11142026');
  } else await seen(s.page, device, PICK);
}
// the card drawn anew, in use: its Code it in use and its suggestion the fresh read's
// where the focus is: the card's own place for it (data-land) or a control of it (D813 (1))
const focusNow = page => page.evaluate(() => {
  const at = document.activeElement;
  return { id: at?.id || at?.tagName || null, land: Boolean(at?.hasAttribute?.('data-land')),
    control: Boolean(at?.closest?.('[data-date-card]')) && ['BUTTON', 'INPUT'].includes(at.tagName) };
});
const isFresh = (s, words) => s.page.evaluate(text => {
  const card = document.querySelector('[data-date-card]');
  return Boolean(card && card.querySelector('#needCode:not([disabled])') && card.querySelector('.bulk-read')?.textContent.includes(text));
}, words);
const freshCard = (s, words) => until(() => isFresh(s, words), 15000);
// whether the card drawn from ``doc`` has a control at ``point`` (the page at its top, as codeAt reads it)
async function freshAt(ctx, size, doc, point) {
  const s = await stage(ctx, size);
  s.serve = id => ({ status: 200, body: as(doc, id) });
  await s.page.goto(`${BASE}/#doc/${A}`);
  await boxOf(s.page, CODE);
  const found = await under(s.page, ...point, FRESH);
  await s.page.close();
  return found;
}
// what the card shows after the run: its box, Code it's words, what its live region said
const freshState = page => page.evaluate(() => ({ announced: document.querySelector('[data-date-card] #needSaid')?.textContent ?? null,
  code: document.querySelector('[data-date-card] #needCode')?.textContent ?? null }));

function anew(refusal, how) {
  const notWaiting = refusal === 'not waiting';
  const start = () => (notWaiting || how === 'picked' ? DOCS.waiting : DOCS.held);
  const next = () => (notWaiting || how === 'typed' ? DOCS.waiting : waitingAgain());
  const nextWords = () => (notWaiting || how === 'typed' ? 'Sep 12, 2026' : 'Sep 16, 2026');  // the fresh card's suggestion
  // the page: the person's own date on the card, then the press the server refuses; the card drawn anew by the page
  async function refused(s, device, firstPress) {
    let doc = start();
    s.serve = () => ({ status: 200, body: doc });
    s.dates = async item => {
      if (!s.refused && (notWaiting ? item.leave_out : item.service_date)) {
        s.refused = true;
        if (notWaiting) {
          doc = DOCS.reading;  // a colleague's Read again: the document is read again
          return DOCS.not_waiting;
        }
        await sleep(50);
        doc = next();  // the readings ended (anew) meanwhile
        return DOCS.changed;
      }
      return DOCS.started_for(item);
    };
    await s.page.goto(`${BASE}/#doc/${A}`);
    await mine(s, device, how);
    if (!notWaiting) return { doc: () => doc, setDoc: value => { doc = value; } };
    await (firstPress ? firstPress() : seen(s.page, device, SKIP));
    await s.page.waitForSelector('[data-date-note]', { timeout: 15000 });
    await s.page.waitForSelector(STOP, { state: 'visible', timeout: 15000 });
    await s.page.locator(STOP).scrollIntoViewIfNeeded();  // the person brings the reading's Stop into view, to stop it
    await sleep(SEEN_MS);
    const stop = centre(await boxOf(s.page, STOP));
    const poll = hold(s);
    if (!(await until(() => poll.arrived, 12000))) throw new Error('the reading asked no poll');
    doc = next();  // the readings ended: it waits again
    poll.open();
    if (!(await freshCard(s, nextWords()))) throw new Error('the poll drew no card');
    s.focusAfter = await focusNow(s.page);
    return { stop };
  }
  return {
    gestures: notWaiting ? { desktop: ['aimed', 'held', 'later'], phone: ['aimed', 'held', 'later'] }
      : { desktop: ['double', 'slow', 'held', 'later'], phone: ['taps', 'slow', 'held', 'later'] },
    async where(ctx, size) {
      const point = await codeAt(ctx, size, start());
      // changed: a size where the card drawn anew has a control at that point - else the same-point presses press nothing
      if (!notWaiting && onScreen(size, point) && !(await freshAt(ctx, size, next(), point))) return null;
      return onScreen(size, point) ? { first: point, second: point } : null;
    },
    async run(s, device, gesture) {
      if (notWaiting) {
        const { stop } = await refused(s, device);
        if (gesture === 'aimed') {
          await sleep(120);  // R16-CARD-1: the press aimed at the Stop lands 120 ms after the card was drawn there
          const landed = await under(s.page, ...stop, FRESH);
          await once(s.page, device, stop);
          return { landed, ...(await freshState(s.page)) };
        }
        return { ...(await onCode(s, device, gesture)), ...(await freshState(s.page)) };
      }
      await refused(s, device);
      await s.page.locator(CODE).scrollIntoViewIfNeeded();
      await sleep(SEEN_MS);
      const point = centre(await boxOf(s.page, CODE));
      if (gesture === 'held') {  // Enter held on Code it: its first press sent and refused, its repeats on whatever follows
        await s.page.focus('#needCode');
        const repeats = await held(s.page, null, () => isFresh(s, nextWords()));
        return { repeats, onCode: (await s.page.evaluate(() => window.__keys)).includes('needCode'), ...(await freshState(s.page)) };
      }
      if (gesture === 'later') {
        await once(s.page, device, point);
        if (!(await freshCard(s, nextWords()))) throw new Error('the act\'s own read drew no card');
        return { ...(await onCode(s, device, gesture)), ...(await freshState(s.page)) };
      }
      const pressed = Date.now();
      await first(s.page, device, point);  // Code it: sent, and refused as changed
      if (!(await freshCard(s, nextWords()))) throw new Error('the act\'s own read drew no card');
      s.focusAfter = await focusNow(s.page);
      if (gesture === 'slow') await sleep(Math.max(0, (device === 'phone' ? 450 : 600) - (Date.now() - pressed)));
      const landed = await under(s.page, ...point, FRESH);
      if (gesture === 'slow') await once(s.page, device, point);
      else await second(s.page, device, point);
      return { landed, ...(await freshState(s.page)) };
    },
    async control(s, device) {
      await refused(s, device);
      if (!notWaiting) {
        await seen(s.page, device, CODE);  // the person's own date sent: refused as changed, the card drawn anew
        if (!(await freshCard(s, nextWords()))) throw new Error('the act\'s own read drew no card');
      }
      if (how === 'typed') {
        s.carried = await s.page.evaluate(selector => document.querySelector(selector)?.getAttribute('data-date') ?? null, OWN);
        await seen(s.page, device, OWN);  // one press puts the person's typed date back
      } else await seen(s.page, device, PICK);  // the pick is the read's: picked again, the card's own first date
      await seen(s.page, device, CODE);
    },
  };
}
// The lead's D817 (A) (REFUTE-17's R17-CARD-1): the card drawn where another page's controls stood - a file being read
// reached by a route, its reading's poll drawing the card (the press aimed at the reading's Stop lands 120 ms on); the
// reading's own Stop pressed with a slow double tap, its own read drawing the card it leaves under the second press
function overReading(stopped) {
  async function reading(s) {
    let doc = DOCS.reading;
    s.serve = () => ({ status: 200, body: doc });
    await s.page.goto(`${BASE}/#doc/${A}`);
    await s.page.waitForSelector(STOP, { state: 'visible', timeout: 15000 });
    await s.page.locator(STOP).scrollIntoViewIfNeeded();  // the person brings the reading's Stop into view, to stop it
    await sleep(SEEN_MS);
    return { stop: centre(await boxOf(s.page, STOP)), set: value => { doc = value; } };
  }
  return {
    gestures: stopped ? { desktop: ['slow', 'held', 'later'], phone: ['slow', 'held', 'later'] }
      : { desktop: ['aimed', 'held', 'later'], phone: ['aimed', 'held', 'later'] },
    async where(ctx, size) {
      const s = await stage(ctx, size);
      s.serve = () => ({ status: 200, body: DOCS.reading });
      await s.page.goto(`${BASE}/#doc/${A}`);
      await s.page.waitForSelector(STOP, { state: 'visible', timeout: 15000 });
      await s.page.locator(STOP).scrollIntoViewIfNeeded();
      const point = centre(await boxOf(s.page, STOP));
      await s.page.close();
      return onScreen(size, point) ? { first: point, second: point } : null;
    },
    async run(s, device, gesture) {
      const { stop, set } = await reading(s);
      if (stopped) {
        if (gesture === 'held' || gesture === 'later') {
          set(DOCS.stopped);
          await once(s.page, device, stop);  // the Stop: its own read draws the card it leaves
          await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
          return onCode(s, device, gesture);
        }
        set(DOCS.stopped);
        const pressed = Date.now();
        await once(s.page, device, stop);
        if (!(await until(() => s.page.evaluate(() => Boolean(document.querySelector('[data-date-card] #needCode'))), 12000))) throw new Error('the Stop\'s own read drew no card');
        await sleep(Math.max(0, (device === 'phone' ? 450 : 600) - (Date.now() - pressed)));
        const landed = await under(s.page, ...stop, FRESH);
        await once(s.page, device, stop);  // the slow second press, detail 1, where the Stop stood
        return { landed, ...(await freshState(s.page)) };
      }
      const poll = hold(s);
      if (!(await until(() => poll.arrived, 12000))) throw new Error('the reading asked no poll');
      set(DOCS.waiting);  // the readings ended unsure: it waits for the person
      poll.open();
      if (!(await until(() => s.page.evaluate(() => Boolean(document.querySelector('[data-date-card] #needCode'))), 12000))) throw new Error('the poll drew no card');
      if (gesture === 'held' || gesture === 'later') return { ...(await onCode(s, device, gesture)), ...(await freshState(s.page)) };
      await sleep(120);  // R17-CARD-1: the press aimed at the Stop lands 120 ms after the card was drawn there
      const landed = await under(s.page, ...stop, FRESH);
      await once(s.page, device, stop);
      return { landed, ...(await freshState(s.page)) };
    },
    async control(s, device) {
      const { stop, set } = await reading(s);
      s.dates = item => DOCS.started_for(item);
      if (stopped) {
        set(DOCS.stopped);
        await once(s.page, device, stop);
      } else {
        const poll = hold(s);
        if (!(await until(() => poll.arrived, 12000))) throw new Error('the reading asked no poll');
        set(DOCS.waiting);
        poll.open();
      }
      await s.page.waitForSelector(CODE, { state: 'visible', timeout: 15000 });
      if (stopped) {  // the stopped card offers no reading's date: the person types theirs
        await s.page.locator('[data-date-card] #needDate').scrollIntoViewIfNeeded();
        await s.page.focus('#needDate');
        await s.page.keyboard.type('11142026');
      } else await seen(s.page, device, PICK);  // the readings' suggestion picked, then Code it
      await seen(s.page, device, CODE);
    },
  };
}
PATHS['reading, its poll'] = overReading(false);
PATHS["the Stop's own read"] = overReading(true);

PATHS['not waiting, typed'] = anew('not waiting', 'typed');
PATHS['not waiting, picked'] = anew('not waiting', 'picked');
PATHS['changed, typed'] = anew('changed', 'typed');
PATHS['changed, picked'] = anew('changed', 'picked');

// the module starts one driver for each device at each font and holds their runs to the whole list (D799_DEVICES,
// D799_FONTS: lists split by '|'); one person debugging a run alone narrows the paths too (D799_PATHS - a path's name may
// hold a comma), which the module never does
const only = (name, list) => (process.env[name] ? list.filter(item => process.env[name].split('|').includes(String(item))) : list);

async function main() {
  DOCS.started_for = item => ({ results: [{ id: item.id, ...(item.service_date ? DOCS.started.results[0] : { outcome: 'left_out' }), id: item.id }] });
  const browser = await chromium.launch({ headless: true });
  try {
    for (const font of only('D799_FONTS', FONTS)) {
      for (const device of only('D799_DEVICES', Object.keys(DEVICES))) {
        const { ctx, close } = await context(browser, device, font);
        try {
          for (const [name, spec] of Object.entries(PATHS).filter(([path]) => only('D799_PATHS', Object.keys(PATHS)).includes(path))) {
            // the size: the device's own, else the next of its sizes where the path's presses are on the screen
            let size = null;
            let where = null;
            let kept = null;  // the first size whose read draws Code it below the screen's foot (D817 (A))
            for (const candidate of DEVICES[device].sizes) {
              const found = await spec.where(ctx, candidate, device).catch(() => null);
              if (found?.kept) { kept ||= { size: candidate, where: found }; continue; }
              if (found) { size = candidate; where = found; break; }
            }
            if (!where && kept) ({ size, where } = kept);  // no size of the device's puts Code it on the screen
            for (const gesture of [...(spec.gestures?.[device] || GESTURES[device]), 'control']) {
              const out = { path: name, device, gesture, font, viewport: size ? size.join('x') : null, acts: [], codes: [], errors: [] };
              if (!where) {
                out.errors.push('no size of the device\'s puts the path\'s presses on the screen');
                console.log('RESULT', JSON.stringify(out));
                continue;
              }
              const s = await stage(ctx, size, name.endsWith(' warning') ? name.split(' ')[0] : null);
              try {
                if (gesture === 'control') await spec.control(s, device, where);
                else Object.assign(out, await spec.run(s, device, gesture, where));
                await sleep(900);
                Object.assign(out, await cardState(s.page));
                if (s.carried !== undefined) out.carried = s.carried;
                if (s.focusAfter) out.focusAfter = s.focusAfter;
              } catch (error) {
                s.errors.push(String(error && error.stack || error));
              }
              out.acts = s.acts;
              out.codes = s.codes;
              out.records = s.records;
              out.kinds = s.page.__kinds || [];
              out.errors = s.errors;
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
