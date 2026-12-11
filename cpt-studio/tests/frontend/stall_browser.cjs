'use strict';
// The lead's D836 (A) and (B) (repair 19; REFUTE-19's R19-REC-1 and R19-REC-2) in real headed Chromium under Xvfb, its
// ATK bridge on a private AT-SPI bus (tests/test_stall_browser.py runs it and judges each run on what this server then
// holds), the real page on the LIVE server, signed in through the sign-in form. Each probe of the plan (argv[3]) is one
// document and presses made while the page's main thread is busy with one long task (``stall`` ms, begun ~20 ms after it
// is queued; 0: none), ``lead`` ms after it is queued:
//   press  mouse  CDP mouse presses (clickCount 1), sent without awaiting each - queued as a real mouse's are
//          touch  CDP touch taps (the browser's own gesture recognition makes each tap), sent without awaiting each
//          ax     a screen reader's activations: AT-SPI Action.DoAction(0) on the push button named as it is then
//                 (tests/frontend/ax_stall.py: resolved first, then ``n`` requests ``gap`` ms apart)
//          enter  Enter twice on a Code it focused before (CDP keys)
//          dbl    a double click: its second press clickCount 2
//   n, gap the presses and the ms from press to press
//   zone   gmt+8 / gmt-13: 23:59:40 there on Dec 8, 12/09/2026 typed (the person's tomorrow), the clock moved past local
//          midnight (00:00:06) with the box focused; fill: noon, the box given 11/14/2026 with no input event (a fill the
//          page did not hear); neither (``act`` and ``first``): noon, the act's own document - Code it with today's date
//          typed - and two taps, the first on ``first`` (what stood on the card), the second on the act's button
// Prints RESULT <json> a probe (the requests to /api/bulk/dates and their answers, the card before and after, the page's
// own event log, the AT-SPI answer), then DONE. Synthetic data only; nothing beyond 127.0.0.1.
const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');
const { chromium } = require(process.env.CPT_VERIFY_PLAYWRIGHT || '/opt/meddoc-pro/node_modules/playwright');

const BASE = process.argv[2];
const PLAN = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const BUS = process.env.AT_SPI_BUS_ADDRESS;
const AX = path.join(__dirname, 'ax_stall.py');
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const ZONES = {
  'gmt+8': { id: 'Etc/GMT+8', before: '2026-12-09T07:59:40Z', after: '2026-12-09T08:00:06Z', noon: '2026-12-08T20:00:00Z' },
  'gmt-13': { id: 'Etc/GMT-13', before: '2026-12-08T10:59:40Z', after: '2026-12-08T11:00:06Z', noon: '2026-12-07T23:00:00Z' },
};
const BUTTON = { code: '#needCode', skip: '#needSkip', again: '#needAgain', back: '#needBack' };
const LOGGER = `(() => {
  const raw = performance.now.bind(performance);
  window.__raw = raw;
  window.__st = { events: [], stall: null };
  const words = () => { const c = document.querySelector('[data-date-card] #needCode'); return c ? c.textContent : null; };
  for (const type of ['pointerdown', 'pointerup', 'pointercancel', 'mousedown', 'click', 'keydown', 'focusin']) {
    document.addEventListener(type, e => {
      const t = e.target;
      window.__st.events.push({ type, target: (t && t.id) || (t && t.tagName) || '', detail: e.detail ?? null, id: e.pointerId ?? null,
        kind: e.pointerType ?? null, at: Math.round(raw() * 10) / 10, words: words() });
    }, { capture: true, passive: true });
  }
})();`;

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
  const code = card && card.querySelector('#needCode');
  return { card: Boolean(card), box: card?.querySelector('#needDate')?.value ?? null, code: code ? code.textContent : null,
    status: card?.querySelector('#needStatus')?.textContent ?? null, active: document.activeElement?.id || document.activeElement?.tagName || null };
});
// an element's centre on the screen - the act's button scrolled into view first (``scroll``), the others measured where
// that leaves them
const centre = (page, selector, scroll = false) => page.evaluate(([sel, into]) => {
  const el = document.querySelector(sel);
  if (into) el.scrollIntoView({ block: 'center' });
  const b = el.getBoundingClientRect();
  return { x: b.x + b.width / 2, y: b.y + b.height / 2 };
}, [selector, scroll]);

function axStart(name, n, gap) {
  const child = spawn('/usr/bin/python3', ['-I', AX, BUS, name, String(n), String(gap)], { stdio: ['pipe', 'pipe', 'pipe'] });
  let buf = '';
  let err = '';
  const waiters = [];
  child.stdout.on('data', chunk => {
    buf += chunk;
    let i;
    while ((i = buf.indexOf('\n')) >= 0) {
      const line = buf.slice(0, i);
      buf = buf.slice(i + 1);
      for (const w of waiters.splice(0)) w(line);
    }
  });
  child.stderr.on('data', chunk => { err += chunk; });
  const next = ms => new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`ax_stall timed out: ${err.slice(-1500)}`)), ms);
    waiters.push(line => { clearTimeout(timer); resolve(line); });
  });
  return { child, next };
}

async function probe(browser, item) {
  const zone = ZONES[item.zone || 'gmt+8'];
  const out = { ...item, errors: [], sent: [], answers: [] };
  const touch = item.press === 'touch';
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, timezoneId: zone.id, hasTouch: touch, isMobile: false });
  let ax = null;
  try {
    await ctx.addInitScript(LOGGER);
    await signIn(ctx);
    const page = await ctx.newPage();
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
    const act = item.act || 'code';
    await page.clock.setFixedTime(new Date(item.zone ? zone.before : zone.noon));
    await page.goto(`${BASE}/#doc/${item.doc}`);
    await page.waitForSelector(`[data-date-card] ${BUTTON[act]}`, { timeout: 30000 });
    if (item.zone) {
      await page.click('[data-date-card] #needDate');
      await page.keyboard.type('12/09/2026');
      await sleep(400);
      await page.clock.setFixedTime(new Date(zone.after));  // local midnight passed, the box still focused
    } else if (item.fill) {
      await page.click('[data-date-card] #needDate');
      await page.evaluate(() => { document.querySelector('[data-date-card] #needDate').value = '11/14/2026'; });  // no input event
    } else if (act === 'code') {
      await page.click('[data-date-card] #needDate');
      await page.keyboard.type('12/08/2026');  // today there: Code it names it
    }
    await sleep(600);  // what the page wrote, painted
    const target = await centre(page, `[data-date-card] ${BUTTON[act]}`, true);
    const first = item.first ? await centre(page, `[data-date-card] ${item.first}`) : target;
    if (item.press === 'enter') await page.focus('[data-date-card] #needCode');
    if (item.press === 'ax') {
      await sleep(1200);  // the accessibility tree settled
      ax = axStart((await cardNow(page)).code, item.n, item.gap);
      out.axReady = await ax.next(150000);
      if (!out.axReady.startsWith('READY ') || out.axReady.includes('"error"')) throw new Error(`ax_stall: ${out.axReady}`);
    }
    out.before = await cardNow(page);
    await page.evaluate(() => { window.__st.events.length = 0; });
    const cdp = await ctx.newCDPSession(page);
    if (item.stall) {
      await page.evaluate(ms => {
        setTimeout(() => {
          const t0 = window.__raw();
          window.__st.stall = { start: Math.round(t0) };
          while (window.__raw() - t0 < ms) { /* one long task: a slow or loaded device */ }
          window.__st.stall.end = Math.round(window.__raw());
        }, 20);
      }, item.stall);
    }
    await sleep(item.lead || 250);
    const pending = [];
    const key = { key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 };
    if (item.press === 'ax') {
      ax.child.stdin.write('GO\n');
      out.ax = await ax.next(60000);
    } else {
      for (let i = 0; i < item.n; i += 1) {
        const t = Date.now();
        const at = i === 0 ? first : target;
        if (item.press === 'mouse' || item.press === 'dbl') {
          const count = item.press === 'dbl' ? i + 1 : 1;
          pending.push(cdp.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: at.x, y: at.y }));
          pending.push(cdp.send('Input.dispatchMouseEvent', { type: 'mousePressed', x: at.x, y: at.y, button: 'left', clickCount: count }));
          await sleep(60);
          pending.push(cdp.send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: at.x, y: at.y, button: 'left', clickCount: count }));
        } else if (item.press === 'touch') {
          pending.push(cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: at.x, y: at.y, radiusX: 4, radiusY: 4 }] }));
          await sleep(60);
          pending.push(cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }));
        } else if (item.press === 'enter') {
          pending.push(cdp.send('Input.dispatchKeyEvent', { type: 'keyDown', ...key, text: '\r' }));
          await sleep(40);
          pending.push(cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', ...key }));
        }
        if (i < item.n - 1) await sleep(Math.max(0, item.gap - (Date.now() - t)));
      }
    }
    await Promise.allSettled(pending);
    await sleep(Math.max(0, (item.stall || 0) - (item.lead || 250)) + 1500);  // the long task over, the queued presses heard
    for (let w = 0; w < 80 && out.answers.length < out.sent.length; w += 1) await sleep(100);
    await sleep(800);
    out.after = await cardNow(page);
    out.log = await page.evaluate(() => window.__st);
  } catch (error) {
    out.errors.push(String((error && error.stack) || error));
  } finally {
    if (ax) { try { ax.child.kill(); } catch (error) { /* gone */ } }
    await ctx.close();
  }
  return out;
}

(async () => {
  const browser = await chromium.launch({ headless: false, args: ['--force-renderer-accessibility'],
    env: { ...process.env, ACCESSIBILITY_ENABLED: '1' } });
  console.log('BROWSER', browser.version());
  for (const item of PLAN.probes) console.log('RESULT', JSON.stringify(await probe(browser, item)));
  await browser.close();
  console.log('DONE');
})().catch(error => { console.error('FATAL', error); process.exit(1); });
