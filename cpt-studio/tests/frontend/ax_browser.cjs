'use strict';
// The lead's D827 (A) and (B) (repair 18) on a REAL accessibility bus (tests/test_ax_browser.py runs it under Xvfb with a
// private AT-SPI bus and judges each run): headed Chromium with its ATK bridge, the real page on the LIVE server (its
// templates, static files, session, CSRF and client contract), signed in through the sign-in form. Each probe of the plan
// (argv[3]) is one document and one way of pressing:
//   press   ax         a screen reader's activation: AT-SPI Action.DoAction(0) on the push button named exactly as it is
//                      named at that moment (Chromium's AX default action: the focus moved to it, then its pointer and
//                      mouse events, the mousedown's detail 0, then the click)
//           axfocused  the same on a Code it the screen reader focused first (AT-SPI Component.GrabFocus, before midnight)
//           mouse, touch, pen, keys (Tab then Enter)
//   act     code (Code it), skip (Don't code it), again (Read again), back (Bring it back: the left-out page)
//   zone    gmt+8 or gmt-13: the page's clock 23:59:40 there on Dec 8, 12/09/2026 typed (the person's tomorrow), the clock
//           moved past local midnight (00:00:06) with the box still focused, then the press - and the next press of the
//           same kind (``before``: no midnight - the press at 23:59:40, one press); null: the page's clock noon there,
//           today's date typed (12/08/2026), one press
// Prints RESULT <json> a probe: what Code it named before each press (its words and its accessible name), the AT-SPI
// answer, every request to /api/bulk/dates and its answer, the card after, the page's own event log; then DONE.
// Synthetic data only; nothing beyond 127.0.0.1.
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { chromium } = require(process.env.CPT_VERIFY_PLAYWRIGHT || '/opt/meddoc-pro/node_modules/playwright');

const BASE = process.argv[2];
const PLAN = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const BUS = process.env.AT_SPI_BUS_ADDRESS;
const AX = path.join(__dirname, 'ax_act.py');
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const ZONES = {
  // Etc/GMT+8 is UTC-8: 2026-12-08 23:59:40 there is 2026-12-09T07:59:40Z; Etc/GMT-13 is UTC+13
  'gmt+8': { id: 'Etc/GMT+8', before: '2026-12-09T07:59:40Z', after: '2026-12-09T08:00:06Z', noon: '2026-12-08T20:00:00Z' },
  'gmt-13': { id: 'Etc/GMT-13', before: '2026-12-08T10:59:40Z', after: '2026-12-08T11:00:06Z', noon: '2026-12-07T23:00:00Z' },
};
const BUTTON = { code: '#needCode', skip: '#needSkip', again: '#needAgain', back: '#needBack' };
const LOGGER = `(() => {
  window.__ax = [];
  for (const type of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click', 'keydown', 'focusin', 'change']) {
    document.addEventListener(type, event => {
      const t = event.target;
      const code = document.querySelector('[data-date-card] #needCode');
      window.__ax.push({ t: type, target: (t && t.id) || (t && t.tagName) || '', detail: event.detail ?? null,
        ptype: event.pointerType ?? null, words: code ? code.textContent : null });
    }, true);
  }
})();`;

function ax(cmd, name) {
  try {
    return JSON.parse(execFileSync('/usr/bin/python3', ['-I', AX, BUS, cmd, name], { encoding: 'utf8', timeout: 150000 }));
  } catch (error) {
    return { failed: String(error.stdout || error.message || error).slice(0, 3000) };
  }
}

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
    day: code ? code.getAttribute('data-day') : null, status: card?.querySelector('#needStatus')?.textContent ?? null,
    back: Boolean(card?.querySelector('#needBack')), active: document.activeElement?.id || document.activeElement?.tagName || null };
});

async function press(page, ctx, probe) {
  const selector = `[data-date-card] ${BUTTON[probe.act]}`;
  const el = page.locator(selector).first();
  const words = (await el.textContent()).trim();
  if (probe.press === 'ax' || probe.press === 'axfocused') {
    await sleep(1200);  // the accessibility tree settled
    return ax('press', words);
  }
  const box = await el.boundingBox();
  const [x, y] = [box.x + box.width / 2, box.y + box.height / 2];
  if (probe.press === 'mouse') {
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.up();
  } else if (probe.press === 'touch') {
    await page.touchscreen.tap(x, y);
  } else if (probe.press === 'pen') {
    const cdp = await ctx.newCDPSession(page);
    await cdp.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y, pointerType: 'pen' });
    await cdp.send('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', clickCount: 1, pointerType: 'pen', force: 0.5 });
    await cdp.send('Input.dispatchMouseEvent', { type: 'mouseReleased', x, y, button: 'left', clickCount: 1, pointerType: 'pen' });
  } else if (probe.press === 'keys') {
    await page.focus('[data-date-card] #needDate');
    await page.keyboard.press('Tab');
    await sleep(150);
    await page.keyboard.press('Enter');
  }
  return null;
}

async function probe(browser, item) {
  const zone = ZONES[item.zone || 'gmt+8'];
  const out = { ...item, errors: [], sent: [], answers: [], presses: [] };
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, timezoneId: zone.id,
    hasTouch: item.press === 'touch', isMobile: false });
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
    await page.clock.setFixedTime(new Date(item.zone ? zone.before : zone.noon));
    await page.goto(`${BASE}/#doc/${item.doc}`);
    await page.waitForSelector(`[data-date-card] ${BUTTON[item.act]}`, { timeout: 30000 });
    if (item.act === 'code') {
      await page.click('[data-date-card] #needDate');
      await page.keyboard.type(item.zone ? '12/09/2026' : '12/08/2026');
      await sleep(400);
      if (item.press === 'axfocused') out.focused = ax('focus', (await cardNow(page)).code);
      if (item.zone && !item.before) {
        await page.clock.setFixedTime(new Date(zone.after));  // local midnight passed, the box (or Code it) still focused
        await sleep(400);
      }
    }
    for (let n = 0; n < (item.zone && !item.before ? 2 : 1); n += 1) {
      const before = await cardNow(page);
      await page.evaluate(() => { window.__ax.length = 0; });
      const answer = await press(page, ctx, item);
      for (let w = 0; w < 40 && out.answers.length < out.sent.length; w += 1) await sleep(100);
      await sleep(1500);
      out.presses.push({ before, ax: answer, after: await cardNow(page), sends: out.sent.length,
        events: await page.evaluate(() => window.__ax.slice()) });
    }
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
  for (const item of PLAN.probes) console.log('RESULT', JSON.stringify(await probe(browser, item)));
  await browser.close();
  console.log('DONE');
})().catch(error => { console.error('FATAL', error); process.exit(1); });
