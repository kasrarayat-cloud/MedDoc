'use strict';
// The lead's D840 (repair 20; REFUTE-20's R20-CARD-1, R20-REC-1, R20-REC-3 and R20-CARD-2) in real headed Chromium under
// Xvfb, its ATK bridge on a private AT-SPI bus (tests/test_hold_browser.py runs it and judges each run on what this
// server then holds), the real page on the LIVE server, signed in through the sign-in form. Each probe of the plan
// (argv[3]) is one document, one act's button (``act``: code, skip, again, back) and its steps, in order:
//   warm       the X window's keyboard focus settled: the act's button focused, a Shift tap by real X11 input (a key
//              that makes no click, nothing pending), the button focused again
//   focus      the act's button focused by script - no key
//   xhold      a key held ``ms`` by REAL X11 input (XTEST: tests/frontend/x_hold.py - the X server's own auto-repeat)
//   cdphold    Space by CDP: a keyDown, ``repeats`` keyDowns with autoRepeat 40 ms apart, a keyUp
//   twofinger  CDP touchStart with two points 24 px apart on the button, held 80 ms, touchEnd: no click
//   touchdown  CDP touchStart with one point on the button, kept (touchup: its touchEnd)
//   tap        a CDP touch tap on the button;  mouse: a CDP mouse press;  pen: a CDP pen press
//   tab        the control before it focused (``from``), then Tab (CDP keys)
//   ax         a screen reader's activation: AT-SPI Action.DoAction(0) on the push button named exactly as the act's
//              button is named then (tests/frontend/ax_act.py, by the system's Python)
//   doubletap  two CDP touch taps at the button's centre, ``gap`` ms apart, the second never waiting for the first's answer
//   wait       ``ms``
// ``refuse``: every request to /api/bulk/dates answered here, refused in place (the card kept) - its body still recorded;
// ``stale``: the document's JSON served for its reads until the page's first request to /api/bulk/dates (a page drawn
// before the document changed), the server's own after; ``today``: today's date typed in the box first (Code it).
// Prints RESULT <json> a probe - every request to /api/bulk/dates and its answer, the page's event log (each key's repeat
// flag, each pointer's id and kind, each click's detail and target), the card after, the address after, the boxes of the
// act's button before and of what the page drew after - then DONE. Synthetic data only; nothing beyond 127.0.0.1.
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { chromium } = require(process.env.CPT_VERIFY_PLAYWRIGHT || '/opt/meddoc-pro/node_modules/playwright');

const BASE = process.argv[2];
const PLAN = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const BUS = process.env.AT_SPI_BUS_ADDRESS;
const AX = path.join(__dirname, 'ax_act.py');
const XHOLD = path.join(__dirname, 'x_hold.py');
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const NOON = '2026-12-08T20:00:00Z';  // noon of Dec 8 in Etc/GMT+8
const BUTTON = { code: '#needCode', skip: '#needSkip', again: '#needAgain', back: '#needBack' };
const SPACE = { key: ' ', code: 'Space', windowsVirtualKeyCode: 32, nativeVirtualKeyCode: 32 };
const LOGGER = `(() => {
  window.__hb = [];
  for (const type of ['keydown', 'keyup', 'pointerdown', 'pointerup', 'pointercancel', 'mousedown', 'click', 'focusin']) {
    document.addEventListener(type, e => {
      const t = e.target;
      window.__hb.push({ type, target: (t && t.id) || (t && t.tagName) || '', key: e.key ?? null, repeat: e.repeat ?? null,
        id: typeof e.pointerId === 'number' ? e.pointerId : null, kind: e.pointerType ?? null, detail: e.detail ?? null,
        at: Math.round(performance.now()) });
    }, { capture: true, passive: true });
  }
})();`;

const run = (file, args) => {
  try {
    return JSON.parse(execFileSync('/usr/bin/python3', ['-I', file, ...args], { encoding: 'utf8', timeout: 150000 }).trim());
  } catch (error) {
    return { failed: String(error.stdout || error.message || error).slice(0, 3000) };
  }
};

async function signIn(ctx) {
  const page = await ctx.newPage();
  await page.goto(`${BASE}/login/`);
  await page.fill('input[name="username"]', PLAN.user);
  await page.fill('input[name="password"]', PLAN.password);
  await Promise.all([page.waitForNavigation(), page.click('form.login-form button[type="submit"]')]);
  await page.close();
}

const cardNow = page => page.evaluate(() => {
  const card = document.querySelector('[data-date-card]');
  const box = el => { if (!el) return null; const b = el.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(n => Math.round(n * 10) / 10); };
  return { card: Boolean(card), code: card?.querySelector('#needCode')?.textContent ?? null,
    status: card?.querySelector('#needStatus')?.textContent ?? null, hash: location.hash,
    active: document.activeElement?.id || document.activeElement?.tagName || null,
    back: box(card?.querySelector('#needBack')), copy: box(card?.querySelector('#needCopy')),
    copyHref: card?.querySelector('#needCopy')?.getAttribute('href') ?? null };
});

async function centre(page, selector) {
  const box = await page.locator(selector).first().boundingBox();
  return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
}

async function step(page, cdp, item, s, out) {
  const selector = `[data-date-card] ${BUTTON[item.act]}`;
  const touchAt = async (points, type) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: points });
  if (s.do === 'wait') return sleep(s.ms);
  if (s.do === 'warm') {
    await page.bringToFront();
    await page.focus(selector);
    out.warm = run(XHOLD, ['hold', 'Shift_L', '40']);
    await sleep(300);
    return page.focus(selector);
  }
  if (s.do === 'focus') return page.evaluate(sel => document.querySelector(sel).focus(), selector);
  if (s.do === 'xhold') { out.x.push(run(XHOLD, ['hold', s.key, String(s.ms)])); return undefined; }
  if (s.do === 'cdphold') {
    await cdp.send('Input.dispatchKeyEvent', { type: 'keyDown', ...SPACE, text: ' ' });
    await sleep(500);
    for (let n = 0; n < s.repeats; n += 1) {
      await cdp.send('Input.dispatchKeyEvent', { type: 'keyDown', ...SPACE, text: ' ', autoRepeat: true });
      await sleep(40);
    }
    return cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', ...SPACE });
  }
  if (s.do === 'twofinger' || s.do === 'touchdown' || s.do === 'tap') {
    const c = await centre(page, selector);
    const points = s.do === 'twofinger' ? [{ x: c.x - 12, y: c.y, id: 0 }, { x: c.x + 12, y: c.y, id: 1 }] : [{ x: c.x, y: c.y, id: 0 }];
    await touchAt(points, 'touchStart');
    if (s.do === 'touchdown') return undefined;
    await sleep(80);
    return touchAt([], 'touchEnd');
  }
  if (s.do === 'touchup') return touchAt([], 'touchEnd');
  if (s.do === 'mouse' || s.do === 'pen') {
    const c = await centre(page, selector);
    const kind = s.do === 'pen' ? { pointerType: 'pen' } : {};
    await cdp.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: c.x, y: c.y, ...kind });
    await cdp.send('Input.dispatchMouseEvent', { type: 'mousePressed', x: c.x, y: c.y, button: 'left', clickCount: 1, ...kind, ...(s.do === 'pen' ? { force: 0.5 } : {}) });
    await sleep(60);
    return cdp.send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: c.x, y: c.y, button: 'left', clickCount: 1, ...kind });
  }
  if (s.do === 'tab') {
    await page.focus(`[data-date-card] ${s.from}`);
    await sleep(100);
    return page.keyboard.press('Tab');
  }
  if (s.do === 'ax') {
    await sleep(1200);  // the accessibility tree settled
    const words = (await page.locator(selector).first().textContent()).trim();
    out.ax.push(run(AX, [BUS, 'press', words]));
    return undefined;
  }
  if (s.do === 'doubletap') {
    const c = await centre(page, selector);
    out.backBefore = (await cardNow(page)).back;
    const sent = [];
    sent.push(touchAt([{ x: c.x, y: c.y, id: 0, radiusX: 8, radiusY: 8 }], 'touchStart'));
    await sleep(40);
    sent.push(touchAt([], 'touchEnd'));
    await sleep(Math.max(0, s.gap - 40));
    sent.push(touchAt([{ x: c.x, y: c.y, id: 0, radiusX: 8, radiusY: 8 }], 'touchStart'));
    await sleep(40);
    sent.push(touchAt([], 'touchEnd'));
    return Promise.allSettled(sent);
  }
  throw new Error(`unknown step ${JSON.stringify(s)}`);
}

async function probe(browser, item) {
  const out = { ...item, stale: undefined, errors: [], sent: [], answers: [], x: [], ax: [] };
  const size = item.size || { width: 1280, height: 900 };
  const ctx = await browser.newContext({ viewport: size, timezoneId: 'Etc/GMT+8', hasTouch: item.touch === true,
    isMobile: item.mobile === true });
  try {
    await ctx.addInitScript(LOGGER);
    await signIn(ctx);
    const page = await ctx.newPage();
    const cdp = await ctx.newCDPSession(page);
    page.on('pageerror', error => out.errors.push(String(error)));
    page.on('request', request => {
      if (new URL(request.url()).pathname === '/api/bulk/dates') out.sent.push(request.postDataJSON());
    });
    page.on('response', async response => {
      if (new URL(response.url()).pathname !== '/api/bulk/dates') return;
      let body = null;
      try { body = await response.json(); } catch (error) { body = String(error); }
      out.answers.push({ status: response.status(), body });
    });
    if (item.refuse) {
      await page.route('**/api/bulk/dates', route => route.fulfill({ status: 200, contentType: 'application/json',
        body: JSON.stringify({ results: [{ id: item.doc, outcome: 'refused', error: 'Nothing was done: a synthetic refusal that keeps the card.' }] }) }));
    }
    if (item.stale) {
      await page.route(`**/api/encounters/${item.doc}`, route => (out.sent.length === 0 && route.request().method() === 'GET'
        ? route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(item.stale) }) : route.continue()));
    }
    await page.clock.setFixedTime(new Date(NOON));
    await page.goto(`${BASE}/#doc/${item.doc}`);
    await page.waitForSelector(`[data-date-card] ${BUTTON[item.act]}`, { timeout: 30000 });
    if (item.today) {
      await page.click('[data-date-card] #needDate');
      await page.keyboard.type('12/08/2026');  // today there: Code it names it
    }
    await sleep(800);
    out.before = await cardNow(page);
    await page.evaluate(() => { window.__hb.length = 0; });
    for (const s of item.steps) {
      if (s.do !== 'warm' && s.do !== 'wait') out.marks = [...(out.marks || []), { step: s.do, at: await page.evaluate(() => Math.round(performance.now())) }];
      await step(page, cdp, item, s, out);
      await sleep(s.after ?? 0);
    }
    for (let w = 0; w < 100 && out.answers.length < out.sent.length; w += 1) await sleep(100);
    await sleep(1500);
    out.after = await cardNow(page);
    out.events = await page.evaluate(() => window.__hb.slice());
  } catch (error) {
    out.errors.push(String((error && error.stack) || error));
  } finally {
    await ctx.close();
  }
  return out;
}

(async () => {
  const browser = await chromium.launch({ headless: false, args: ['--force-renderer-accessibility'],
    env: { ...process.env, ACCESSIBILITY_ENABLED: '1' } });
  console.log('BROWSER', browser.version());
  console.log('XINFO', JSON.stringify(run(XHOLD, ['info'])));
  for (const item of PLAN.probes) console.log('RESULT', JSON.stringify(await probe(browser, item)));
  await browser.close();
  console.log('DONE');
})().catch(error => { console.error('FATAL', error); process.exit(1); });
