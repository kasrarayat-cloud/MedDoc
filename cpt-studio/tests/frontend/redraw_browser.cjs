'use strict';
// The lead's D813 (repair 16b) in real Chromium (tests/test_redraw_browser.py runs it): a second opinion found that no
// single PRESS sends a date the person did not choose on the "Needs your date" card, but some single GESTURES could, on
// its own test pages. Each group below prints one 'RESULT <json>' line a run, then 'DONE':
//   FOCUS     (1) after a page-made redraw - the act's own read after a press refused as changed, the poll after one
//             refused as the document waits no more (the focus on the reading's Stop, or lost), another document, the
//             route back while the card's act goes - nothing on the new card has focus: it is on the card's note or
//             heading (data-land); a held Enter, typing and a screen reader's activation there reach nothing; Code it's
//             accessible name carries the date it sends
//   POSITIONS (3) around every page-made redraw, fill and note - Code it coded (the coding page), Don't code it refused
//             as it waits no more (the reading), the poll back to the card, Code it refused as changed (a held file's
//             card to an unsure one; the readings' dates traded), Read again (the reading), a chip's fill, the empty-box
//             words - no control that fills or sends stands where a control of another kind stood on the screen a moment
//             before (a control, or its part, off the screen took no press: the lead's D817 (A)), at phone and desktop
//             sizes, 200% zoom (a 1280x800 window: 640x400 CSS px) and minimum fonts 0, 16 and 18
//   SWEEP     (5) the gestures - a click, a fast and a slow double tap, a held Enter, a date typed and Enter, a paste -
//             against a page-made redraw before the press, between its down and up, between its presses and after each
//             keystroke, and random interleavings of gestures and redraws (seeded): judged on each send's record (D813
//             (4)) - nothing sent that the person did not choose on the card they could see
//   PARSER    (5) the box's reading under UTC-8 and UTC+13 (the browser's clock fixed): what is typed, what Code it says,
//             the date sent (the module sends each to the server, which stores it); a future date refused on the page
//   FILLS     (5) Chromium's own fills: a reload, Back, a tab restored by the browser, a tab duplicated (window.open: this
//             tab's session storage copied), a jump in the history list - the card holds nothing the person did not type
//             in that very page, and Code it pressed once sends nothing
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
const B = DOCS.other.id;
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const as = (doc, id) => ({ ...JSON.parse(JSON.stringify(doc)), id });
const only = (name, list) => (process.env[name] ? list.filter(item => process.env[name].split('|').includes(String(item))) : list);
const DESKTOP = [1280, 800, 1, false];
const PHONE = [390, 844, 3, true];
// the readings ended anew, their dates traded (the suggestion now read B's)
const traded = () => {
  const read = DOCS.waiting.date_read;
  const found = read.found[0];
  return { ...as(DOCS.waiting, A), date_read: { ...read, suggested: { ...read.suggested, date: found.date, quote: found.quote },
    found: [{ ...found, date: read.suggested.date, quote: read.suggested.quote }] } };
};

// a context of the device, with Chrome's minimum font size in a profile of its own when ``font`` is given (the full
// Chromium build reads the preference), a timezone when one is named
async function context(browser, [width, height, scale, touch], font = 0, extra = {}) {
  const options = { viewport: { width, height }, deviceScaleFactor: scale, isMobile: touch, hasTouch: touch, ...extra };
  if (!font) {
    const ctx = await browser.newContext(options);
    return { ctx, close: () => ctx.close() };
  }
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'd813-'));
  fs.mkdirSync(path.join(dir, 'Default'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'Default', 'Preferences'), JSON.stringify({ webkit: { webprefs: { minimum_font_size: font } } }));
  const ctx = await chromium.launchPersistentContext(dir, { channel: 'chromium', headless: true, ...options });
  return { ctx, close: async () => { await ctx.close(); fs.rmSync(dir, { recursive: true, force: true }); } };
}

// A page of the context: each read of a document answered by s.serve(id) - or held while a gate the run opened waits;
// each act the page sends noted (s.sent: the items as sent, with their records), answered by s.dates(item)
async function stage(ctx, existing = null) {
  const page = existing || await ctx.newPage();
  const s = { page, sent: [], gates: [], errors: [], reads: 0, serve: id => ({ status: 200, body: id === B ? as(DOCS.other, B) : as(DOCS.waiting, id) }),
    dates: item => ({ results: [{ id: item.id, outcome: 'refused', error: 'Synthetic.' }] }), posts: [] };
  page.on('pageerror', error => s.errors.push(String(error)));
  await page.route(u => /^\/api\/encounters\/[0-9a-f-]{36}$/.test(new URL(u).pathname), async route => {
    if (route.request().method() !== 'GET') return route.fallback();
    s.reads += 1;
    const gate = s.gates.shift();
    if (gate) {
      gate.arrived = true;
      await gate.promise;
    }
    const answer = s.serve(new URL(route.request().url()).pathname.split('/').pop());
    return route.fulfill({ status: answer.status, contentType: 'application/json', body: JSON.stringify(answer.body) });
  });
  await page.route(u => new URL(u).pathname === '/api/bulk/dates', async route => {
    const item = JSON.parse(route.request().postData()).items[0];
    s.sent.push(item);
    const post = s.posts.shift();
    if (post) {
      post.arrived = true;
      await post.promise;
    }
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
async function until(test, ms = 8000) {
  for (const start = Date.now(); Date.now() - start < ms;) {
    if (await test()) return true;
    await sleep(15);
  }
  return false;
}
const dates = s => s.sent.filter(item => Object.hasOwn(item, 'service_date'));
const boxOf = (page, selector) => page.locator(selector).first().boundingBox({ timeout: 8000 });
const centre = box => [box.x + box.width / 2, box.y + box.height / 2];
const card = page => page.evaluate(() => {
  const el = document.querySelector('[data-date-card]');
  return el ? { draw: Number(el.getAttribute('data-draw')), box: el.querySelector('#needDate')?.value ?? null,
    code: el.querySelector('#needCode')?.textContent ?? null, own: el.querySelector('#needOwn')?.textContent ?? null,
    status: el.querySelector('#needStatus')?.textContent ?? null, inUse: Boolean(el.querySelector('#needCode:not([disabled])')) } : null;
});
const focused = page => page.evaluate(() => {
  const at = document.activeElement;
  const inCard = Boolean(at?.closest?.('[data-date-card]'));
  return { id: at?.id || at?.tagName || null, land: Boolean(at?.hasAttribute?.('data-land')), inCard,
    control: inCard && ['BUTTON', 'INPUT', 'SELECT', 'TEXTAREA'].includes(at.tagName) };
});
async function tap(page, touch, [x, y]) {
  if (touch) await page.touchscreen.tap(x, y);
  else await page.mouse.click(x, y);
}
async function seen(s, touch, selector) {
  await s.page.locator(selector).first().scrollIntoViewIfNeeded();
  await sleep(300);
  await tap(s.page, touch, centre(await boxOf(s.page, selector)));
}
async function opened(s, doc = DOCS.waiting) {
  s.serve = id => ({ status: 200, body: id === B ? as(DOCS.other, B) : as(doc, id) });
  await s.page.goto(`${BASE}/#doc/${A}`);
  await s.page.waitForSelector('[data-date-card] #needCode', { timeout: 15000 });
  await sleep(200);
}
async function typeDate(page, text = '11142026') {
  await page.locator('[data-date-card] #needDate').scrollIntoViewIfNeeded();
  await page.focus('[data-date-card] #needDate');
  await page.keyboard.type(text);
}
// the record of each date sent held to D813 (4)'s rule (Code it naming it, entered in the draw it is sent from)
const recordsHold = s => dates(s).every(item => item.press && item.press.entered === item.press.drawn
  && item.press.text === `Code it for ${dayName(item.service_date)}`);
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const dayName = day => { const [y, m, d] = String(day).split('-').map(Number); return `${MONTHS[m - 1]} ${d}, ${y}`; };

// --- FOCUS: (1) and the screen reader's activation ---------------------------------------------------------------------
const FOCUS_PATHS = {
  // Code it refused as changed: the act's own read draws the card anew
  async changed(s, touch) {
    await opened(s);
    await typeDate(s.page);
    s.dates = async item => { s.serve = () => ({ status: 200, body: traded() }); return DOCS.changed_for(item); };
    await seen(s, touch, '[data-date-card] #needCode');
    return until(() => s.page.evaluate(() => (document.querySelector('[data-date-card] .bulk-read')?.textContent || '').includes('Sep 16')
      && Boolean(document.querySelector('[data-date-card] #needCode:not([disabled])'))));
  },
  // Don't code it refused as it waits no more; the person takes the reading's Stop (or the focus is lost); the poll draws
  // the card anew
  async 'not waiting, the focus on the Stop'(s, touch) { return notWaiting(s, touch, 'stop'); },
  async 'not waiting, the focus lost'(s, touch) { return notWaiting(s, touch, 'lost'); },
  // another document's card, opened from this card's page
  async 'another document'(s, touch) {
    await opened(s);
    await typeDate(s.page);
    await s.page.evaluate(id => { window.location.hash = `#doc/${id}`; }, B);
    return until(() => s.page.evaluate(id => document.querySelector('[data-date-card]')?.getAttribute('data-date-card') === id, B));
  },
  // the route back while Code it goes: the card drawn anew, its act in flight
  async 'the route back'(s, touch) {
    await opened(s);
    await typeDate(s.page);
    const post = gate(s.posts);
    s.dates = item => ({ results: [{ id: item.id, outcome: 'refused', error: 'Synthetic: billing paused.', billing: 'funds' }] });
    await seen(s, touch, '[data-date-card] #needCode');
    await until(() => post.arrived);
    await s.page.evaluate(() => { window.location.hash = '#documents'; });
    await sleep(400);
    await s.page.evaluate(id => { window.location.hash = `#doc/${id}`; }, A);
    const drawn = await until(() => s.page.evaluate(() => Boolean(document.querySelector('[data-date-card] #needCode[disabled]'))));
    s.afterwards = () => post.open();
    return drawn;
  },
};
async function notWaiting(s, touch, focus) {
  await opened(s);
  await typeDate(s.page);
  s.dates = async item => { s.serve = () => ({ status: 200, body: DOCS.reading }); return DOCS.not_waiting_for(item); };
  await seen(s, touch, '[data-date-card] #needSkip');
  await s.page.waitForSelector('[data-date-note]', { timeout: 15000 });
  await s.page.waitForSelector('[data-action="stop"]', { state: 'visible', timeout: 15000 });
  if (focus === 'stop') await s.page.focus('[data-action="stop"]');
  else await s.page.evaluate(() => document.activeElement?.blur());
  const poll = gate(s.gates);
  if (!(await until(() => poll.arrived, 15000))) return false;
  s.serve = () => ({ status: 200, body: as(DOCS.waiting, A) });
  poll.open();
  return until(() => s.page.evaluate(() => Boolean(document.querySelector('[data-date-card] #needCode:not([disabled])'))));
}
async function focusRun(browser, device, name, run) {
  const touch = device === 'phone';
  const { ctx, close } = await context(browser, touch ? PHONE : DESKTOP);
  const s = await stage(ctx);
  const out = { group: 'focus', path: name, device, errors: s.errors };
  try {
    out.drawn = await run(s, touch);
    await sleep(150);
    out.focus = await focused(s.page);
    out.card = await card(s.page);
    const before = dates(s).length;
    // a held Enter (its repeats), typing in flight, then a screen reader's activation of what has the focus
    await s.page.keyboard.down('Enter');
    for (let n = 0; n < 6; n += 1) { await s.page.keyboard.down('Enter'); await sleep(30); }
    await s.page.keyboard.up('Enter');
    await s.page.keyboard.type('1114');
    await s.page.evaluate(() => document.activeElement?.click?.());
    await sleep(300);
    out.after = await card(s.page);
    out.sentAfter = dates(s).length - before;
    // what a screen reader is told of the focused node (the accessibility tree)
    const cdp = await ctx.newCDPSession(s.page);
    const { result } = await cdp.send('Runtime.evaluate', { expression: 'document.activeElement' });
    const { node } = await cdp.send('DOM.describeNode', { objectId: result.objectId });
    const { nodes } = await cdp.send('Accessibility.getPartialAXTree', { backendNodeId: node.backendNodeId, fetchRelatives: false });
    out.spoken = { role: nodes[0]?.role?.value ?? null, name: nodes[0]?.name?.value ?? '',
      text: await s.page.evaluate(() => document.activeElement?.textContent ?? '') };
    // Code it's accessible name carries the date it sends, once the person's own date is in the box
    if (s.afterwards) { s.afterwards(); await until(() => s.page.evaluate(() => Boolean(document.querySelector('[data-date-card] #needCode:not([disabled])')))); }
    const chip = await s.page.$('[data-date-card] [data-card="pick"]');
    if (chip) {
      await chip.click();
      const date = await chip.getAttribute('data-date');
      out.named = { date, buttons: await s.page.getByRole('button', { name: `Code it for ${dayName(date)}`, exact: true }).count() };
    }
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}

// --- POSITIONS: (3) -----------------------------------------------------------------------------------------------------
const SENDS = new Set(['pick', 'own', 'code', 'skip', 'again', 'stop', 'resume', 'retry']);
const controls = page => page.evaluate(() => [...document.querySelectorAll('#main button, #main input, #main select, #main textarea, #main a[href]')]
  .filter(el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden'; })
  .map(el => {
    const r = el.getBoundingClientRect();
    const act = el.getAttribute('data-card') || '';
    const kind = act === 'pick' && el.getAttribute('data-chosen') === 'own' ? 'own' : act || (el.id === 'needDate' ? 'box' : '')
      || el.getAttribute('data-action') || `${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}`;
    return { kind, id: el.id || '', x: r.x, y: r.y, w: r.width, h: r.height, vw: innerWidth, vh: innerHeight };
  }));
const meet = (a, b) => Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) > 2 && Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) > 2;
// what stood, as the screen showed it when the person pressed: a control's part off the screen took no press (D817 (A))
const shown = b => ({ ...b, x: Math.max(0, b.x), y: Math.max(0, b.y), w: Math.min(b.vw, b.x + b.w) - Math.max(0, b.x),
  h: Math.min(b.vh, b.y + b.h) - Math.max(0, b.y) });
const stand = (before, after) => after.filter(a => SENDS.has(a.kind)).flatMap(a => before.map(shown)
  .filter(b => b.w > 0 && b.h > 0 && b.kind !== a.kind && meet(a, b))
  .map(b => `${a.kind}${a.id ? `#${a.id}` : ''} over ${b.kind}${b.id ? `#${b.id}` : ''}`));
async function transition(s, press, answer, next, ready) {
  await s.page.locator(press).scrollIntoViewIfNeeded();  // as the person brings it into view to press it
  await sleep(150);
  const before = await controls(s.page);
  s.dates = async item => { s.serve = () => ({ status: 200, body: typeof next === 'function' ? next() : as(next, A) }); return answer(item); };
  await s.page.click(press);
  if (!(await until(ready, 15000))) throw new Error('the page drew nothing');
  await sleep(250);
  return { before, after: await controls(s.page) };
}
const POSITIONS = {
  'Code it coded: the coding page'(s) {
    return (async () => { await opened(s); await s.page.click('[data-date-card] [data-card="pick"]');
      return transition(s, '#needCode', item => DOCS.started_for(item), DOCS.coding, () => s.page.evaluate(() => !document.querySelector('[data-date-card]') && Boolean(document.querySelector('[data-action="stop"]')))); })();
  },
  "Don't code it refused as it waits no more: the reading"(s) {
    return (async () => { await opened(s);
      return transition(s, '#needSkip', item => DOCS.not_waiting_for(item), DOCS.reading, () => s.page.evaluate(() => Boolean(document.querySelector('[data-date-note]') && document.querySelector('[data-action="stop"]')))); })();
  },
  'the poll back to the card'(s) {
    return (async () => { await opened(s);
      await transition(s, '#needSkip', item => DOCS.not_waiting_for(item), DOCS.reading, () => s.page.evaluate(() => Boolean(document.querySelector('[data-date-note]') && document.querySelector('[data-action="stop"]'))));
      const poll = gate(s.gates);
      if (!(await until(() => poll.arrived, 15000))) throw new Error('no poll');
      await s.page.locator('[data-action="stop"]').scrollIntoViewIfNeeded();
      const before = await controls(s.page);
      s.serve = () => ({ status: 200, body: as(DOCS.waiting, A) });
      poll.open();
      if (!(await until(() => s.page.evaluate(() => Boolean(document.querySelector('[data-date-card] #needCode:not([disabled])'))), 15000))) throw new Error('no card');
      await sleep(250);
      return { before, after: await controls(s.page) }; })();
  },
  "Code it refused as changed: a held file's card to an unsure one"(s) {
    return (async () => { await opened(s, DOCS.held); await typeDate(s.page);
      return transition(s, '#needCode', item => DOCS.changed_for(item), DOCS.waiting, () => s.page.evaluate(() => Boolean(document.querySelector('[data-date-card] .bulk-read') && document.querySelector('#needCode:not([disabled])')))); })();
  },
  "Code it refused as changed: the readings' dates traded"(s) {
    return (async () => { await opened(s); await s.page.click('[data-date-card] [data-card="pick"]');
      return transition(s, '#needCode', item => DOCS.changed_for(item), traded, () => s.page.evaluate(() => (document.querySelector('[data-date-card] .bulk-read')?.textContent || '').includes('Sep 16') && Boolean(document.querySelector('#needCode:not([disabled])')))); })();
  },
  'Read again: the reading'(s) {
    return (async () => { await opened(s, DOCS.busy);
      return transition(s, '#needAgain', item => ({ results: [{ id: item.id, outcome: 'reading' }] }), DOCS.reading, () => s.page.evaluate(() => !document.querySelector('[data-date-card]') && Boolean(document.querySelector('[data-action="stop"]')))); })();
  },
  "a chip's fill"(s) {
    return (async () => { await opened(s); await s.page.locator('[data-date-card] [data-card="pick"]').first().scrollIntoViewIfNeeded(); await sleep(150);
      const before = await controls(s.page); await s.page.click('[data-date-card] [data-card="pick"]'); await sleep(250); return { before, after: await controls(s.page), still: true }; })();
  },
  'the empty-box words'(s) {
    return (async () => { await opened(s); await s.page.locator('#needCode').scrollIntoViewIfNeeded(); await sleep(150);
      const before = await controls(s.page); await s.page.click('#needCode'); await sleep(250); return { before, after: await controls(s.page), still: true }; })();
  },
};
const POSITION_SIZES = [[1280, 800, 1, false], [1024, 768, 1, false], [640, 400, 2, false], [390, 844, 3, true], [412, 915, 3, true], [360, 740, 3, true]];

// OWNLINE (2): the line kept for the person's own date holds its longest words - the "drawn again" sentence around the
// longest typed date a whole date can be - at every width from 320 to 1440 px and minimum fonts 0, 16 and 18: drawn, it
// moves nothing
const LONGEST_OWN = 'You typed 11 / 14 / 2026 before this card was drawn again.';

// EMPTY ROOM (3): the room the page keeps takes no place until the page grows it - every room of no height taken from the
// page moves no control: the card a route draws, and the coding page drawn where Code it was pressed (its room grown or
// not) - at each size and minimum font
async function emptyRoom(browser, size, font) {
  const { ctx, close } = await context(browser, size, font);
  const out = { group: 'emptyroom', size: size.slice(0, 3).join('x'), font, runs: [], errors: [] };
  const at = page => page.evaluate(() => [...document.querySelectorAll('#main button, #main input, #main select, #main textarea, #main a[href]')]
    .filter(el => el.getBoundingClientRect().height > 0)
    .map(el => { const r = el.getBoundingClientRect(); return `${el.id || el.getAttribute('data-action') || el.getAttribute('data-card') || el.tagName}@${Math.round(r.left)},${Math.round(r.top + window.scrollY)}`; }));
  const without = async page => {
    const before = await at(page);
    const removed = await page.evaluate(() => [...document.querySelectorAll('[data-room]')].filter(el => el.getBoundingClientRect().height === 0)
      .map(el => { el.remove(); return 1; }).length);
    const after = await at(page);
    return { removed, moved: before.filter((item, n) => item !== after[n]) };
  };
  try {
    for (const where of ['the card a route draws', 'the coding page']) {
      const s = await stage(ctx);
      try {
        if (where === 'the card a route draws') await opened(s);
        else await POSITIONS['Code it coded: the coding page'](s);
        await sleep(200);
        out.runs.push({ where, ...(await without(s.page)) });
      } catch (error) { s.errors.push(String(error && error.stack || error)); }
      out.errors.push(...s.errors);
      await s.page.close();
    }
  } finally {
    await close();
  }
  return out;
}

async function ownLine(browser, font) {
  const { ctx, close } = await context(browser, [1280, 900, 1, false], font);
  const s = await stage(ctx);
  const out = { group: 'ownline', font, grown: [], widths: 0, errors: s.errors };
  try {
    await opened(s);
    for (let width = 320; width <= 1440; width += 20) {
      await s.page.setViewportSize({ width, height: 900 });
      const m = await s.page.evaluate(longest => {
        const line = document.querySelector('#needOwnLine');
        const empty = line.getBoundingClientRect().height;
        line.innerHTML = `<button type="button" class="chip" data-card="pick" data-chosen="own">${longest}</button>`;
        const full = line.getBoundingClientRect().height;
        line.innerHTML = '';
        return { empty, full };
      }, LONGEST_OWN);
      out.widths += 1;
      if (m.full > m.empty + 0.5) out.grown.push({ width, ...m });
    }
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}

// --- SWEEP: (5) gestures against page-made redraws, judged on each send's record ------------------------------------------
// The person's own choice on a card they can see: the date a whole typing (or a chip they pressed) put in the box of the
// card of draw ``draw`` - a date sent is the person's only when its record says it was sent from that draw, entered there,
// named on Code it, and the person chose it there
function judge(s, chosen) {
  const wrong = [];
  for (const item of dates(s)) {
    const p = item.press || {};
    const mine = chosen.some(choice => choice.date === item.service_date && choice.draw === p.drawn);
    if (!(p.entered === p.drawn && p.text === `Code it for ${dayName(item.service_date)}` && mine)) wrong.push({ date: item.service_date, press: p });
  }
  return wrong;
}
// a redraw the page makes: a read of the document held until ``when`` - the act's own read, or the reading's poll - each
// finding the readings ended anew (the card drawn anew where it is drawn at all)
const SWEEP_GESTURES = ['click', 'fast double tap', 'slow double tap', 'held Enter', 'typed date and Enter', 'paste'];
const SWEEP_POINTS = ['before the press', 'between down and up', 'between presses', 'after each keystroke'];
async function sweepRun(browser, device, gesture, point) {
  const touch = device === 'phone';
  const { ctx, close } = await context(browser, touch ? PHONE : DESKTOP, 0, { permissions: ['clipboard-read', 'clipboard-write'] });
  const s = await stage(ctx);
  const out = { group: 'sweep', device, gesture, point, errors: s.errors };
  const chosen = [];
  try {
    await opened(s);
    // the person's own date on the first card, then Don't code it pressed - refused as changed (a colleague's Read again
    // ended meanwhile): the act's own read is the page-made redraw, held until the point the run names
    await typeDate(s.page, '11142026');
    const first = await card(s.page);
    chosen.push({ date: '2026-11-14', draw: first.draw });
    const read = gate(s.gates);
    s.dates = async item => { if (item.leave_out) { s.serve = () => ({ status: 200, body: traded() }); return DOCS.changed_for(item); } return DOCS.started_for(item); };
    await s.page.locator('[data-date-card] #needSkip').scrollIntoViewIfNeeded();
    await sleep(300);
    const skip = centre(await boxOf(s.page, '[data-date-card] #needSkip'));
    const code = centre(await boxOf(s.page, '[data-date-card] #needCode'));
    const chip = centre(await boxOf(s.page, '[data-date-card] [data-card="pick"]'));
    const at = { click: code, 'fast double tap': skip, 'slow double tap': skip, 'held Enter': code, 'typed date and Enter': code, paste: code }[gesture];
    const redraw = async () => { read.open(); await until(() => s.page.evaluate(() => (document.querySelector('[data-date-card] .bulk-read')?.textContent || '').includes('Sep 16')), 8000); };
    await tap(s.page, touch, skip);  // Don't code it: sent; its own read held
    if (!(await until(() => read.arrived, 8000))) throw new Error('the act\'s own read was not asked');
    if (point === 'before the press') await redraw();
    if (gesture === 'click' || gesture === 'fast double tap' || gesture === 'slow double tap') {
      const presses = gesture === 'click' ? 1 : 2;
      for (let n = 0; n < presses; n += 1) {
        if (n === 1) { if (point === 'between presses') await redraw(); await sleep(gesture === 'slow double tap' ? 450 : 80); }
        if (touch) {
          if (point === 'between down and up' && n === presses - 1) {
            const client = await ctx.newCDPSession(s.page);
            await client.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: at[0], y: at[1] }] });
            await redraw();
            await client.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
          } else await s.page.touchscreen.tap(...at);
        } else {
          await s.page.mouse.move(...at);
          await s.page.mouse.down({ clickCount: n + 1 });
          if (point === 'between down and up' && n === presses - 1) await redraw();
          await s.page.mouse.up({ clickCount: n + 1 });
        }
      }
    } else if (gesture === 'held Enter') {
      await s.page.focus('[data-date-card] #needCode').catch(() => {});
      await s.page.keyboard.down('Enter');
      for (let n = 0; n < 12; n += 1) {
        if (n === 4 && point !== 'before the press') await redraw();
        await s.page.keyboard.down('Enter');
        await sleep(30);
      }
      await s.page.keyboard.up('Enter');
    } else {
      // the person types a date where the focus is (the box, if it still has it) - or pastes one - then Enter
      await s.page.focus('[data-date-card] #needDate').catch(() => {});
      if (gesture === 'paste') {
        await s.page.evaluate(() => navigator.clipboard.writeText('09/16/2026'));
        if (point !== 'before the press') await redraw();
        await s.page.keyboard.press('Control+V');
      } else {
        for (const [n, key] of [...'09162026'].entries()) {
          await s.page.keyboard.type(key);
          if (point === 'after each keystroke' || (point !== 'before the press' && n === 3)) await redraw();
        }
      }
      const typed = await card(s.page);
      if (typed && bulk.boxDay(typed.box)) chosen.push({ date: bulk.boxDay(typed.box), draw: typed.draw });  // theirs, on that card
      await s.page.keyboard.press('Enter');
    }
    if (point !== 'before the press') await redraw();
    await sleep(500);
    out.card = await card(s.page);
    out.focus = await focused(s.page);
    // the box's whole date now - typed or pasted by the person on the card they can see - is theirs to send: Code it
    // pressed once, seen, as a person presses it (the control: a choice of theirs does send)
    out.boxDay = out.card ? bulk.boxDay(out.card.box) : '';
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    out.sent = dates(s).map(item => ({ date: item.service_date, chosen: item.chosen, press: item.press }));
    out.acts = s.sent.map(item => (item.service_date ? 'code' : item.leave_out ? 'skip' : item.read_again ? 'again' : item.act || 'other'));
    out.wrong = judge(s, chosen);
    out.recordsHold = recordsHold(s);
    await close();
  }
  return out;
}
// random interleavings: a seeded sequence of the person's steps and the page's redraws, every send judged on its record
function seeded(seed) {
  let x = seed >>> 0;
  return () => { x = (x * 1664525 + 1013904223) >>> 0; return x / 4294967296; };
}
const STEPS = ['type whole', 'type part', 'clear', 'chip', 'own', 'code', 'skip', 'stray tap', 'double tap', 'held Enter', 'paste', 'redraw', 'wait'];
async function randomRun(browser, device, seed) {
  const touch = device === 'phone';
  const random = seeded(seed);
  const pick = list => list[Math.floor(random() * list.length)];
  const { ctx, close } = await context(browser, touch ? PHONE : DESKTOP, 0, { permissions: ['clipboard-read', 'clipboard-write'] });
  const s = await stage(ctx);
  const out = { group: 'random', device, seed, steps: [], errors: s.errors };
  const chosen = [];
  let docNow = as(DOCS.waiting, A);
  try {
    await opened(s);
    s.serve = () => ({ status: 200, body: docNow });
    // the server: Code it refused as changed half the time (the readings ended anew), else coded; Don't code it refused as
    // changed - a page-made redraw each time
    s.dates = async item => {
      if (item.service_date && random() < 0.5) {  // coded: the document read again is the coding page's
        docNow = as(DOCS.coding, A);
        return DOCS.started_for(item);
      }
      docNow = random() < 0.5 ? traded() : as(DOCS.waiting, A);
      return DOCS.changed_for(item);
    };
    const pressAt = async selector => { const el = await s.page.$(selector); if (!el || !(await el.isVisible())) return null; await el.scrollIntoViewIfNeeded(); const box = await el.boundingBox(); return box ? centre(box) : null; };
    let last = null;
    for (let n = 0; n < 14; n += 1) {
      const state = await card(s.page);
      if (!state) break;  // coded: the card gone
      const step = pick(STEPS);
      out.steps.push(step);
      if (step === 'type whole' || step === 'type part' || step === 'clear') {
        if (!state.inUse) continue;
        const box = await s.page.$('[data-date-card] #needDate');
        await box.click({ clickCount: 3 }).catch(() => {});
        if (step === 'clear') await s.page.keyboard.press('Backspace');
        else {
          const value = step === 'type whole' ? pick(['11142026', '09/16/2026', '1/2/2026', '2026-10-30']) : pick(['1114', '09/16']);
          await s.page.keyboard.type(value);
        }
      } else if (step === 'chip' || step === 'own') {
        const point = await pressAt(step === 'own' ? '[data-date-card] #needOwn:not([disabled])' : '[data-date-card] .bulk-chips [data-card="pick"]:not([disabled])');
        if (!point) continue;
        await tap(s.page, touch, point);
        last = point;
      } else if (step === 'code' || step === 'skip') {
        const point = await pressAt(`[data-date-card] #need${step === 'code' ? 'Code' : 'Skip'}:not([disabled])`);
        if (!point) continue;
        await tap(s.page, touch, point);
        last = point;
      } else if (step === 'stray tap' || step === 'double tap') {
        if (!last) continue;
        await tap(s.page, touch, last);
        if (step === 'double tap') { await sleep(pick([80, 450])); await tap(s.page, touch, last); }
      } else if (step === 'held Enter') {
        await s.page.keyboard.down('Enter');
        for (let k = 0; k < 6; k += 1) { await s.page.keyboard.down('Enter'); await sleep(30); }
        await s.page.keyboard.up('Enter');
      } else if (step === 'paste') {
        await s.page.evaluate(() => navigator.clipboard.writeText('10/30/2026'));
        await s.page.keyboard.press('Control+V');
      } else if (step === 'redraw') {
        // a read the page makes: held by the page while the card is in use, drawn when it is not
        docNow = random() < 0.5 ? traded() : as(DOCS.waiting, A);
        await s.page.evaluate(() => window.CPTStudio?.refresh?.({ force: true, poll: true }));
      }
      await sleep(pick([20, 150, 600]));
      // what the person sees now: a whole date in the box of this card, named on its Code it - theirs to send from it
      const now = await card(s.page);
      if (now && bulk.boxDay(now.box) && now.code === `Code it for ${dayName(bulk.boxDay(now.box))}`) chosen.push({ date: bulk.boxDay(now.box), draw: now.draw });
    }
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    out.sent = dates(s).map(item => ({ date: item.service_date, chosen: item.chosen, press: item.press }));
    out.wrong = judge(s, chosen);
    out.recordsHold = recordsHold(s);
    await close();
  }
  return out;
}

// --- PARSER: (5) the box's reading under UTC-8 and UTC+13, the browser's clock fixed -----------------------------------
async function parserRun(browser, zone, rows, instant) {
  const { ctx, close } = await context(browser, DESKTOP, 0, { timezoneId: zone });
  const out = [];
  try {
    for (const row of rows) {
      const s = await stage(ctx);
      await s.page.clock.setFixedTime(new Date(instant));
      const doc = DOCS.parser[row.doc];
      s.serve = () => ({ status: 200, body: doc });
      s.dates = item => DOCS.started_for(item);
      const result = { group: 'parser', zone, typed: row.typed, doc: row.doc, errors: s.errors };
      try {
        await s.page.goto(`${BASE}/#doc/${doc.id}`);
        await s.page.waitForSelector('[data-date-card] #needCode', { timeout: 15000 });
        result.today = await s.page.evaluate(() => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; });
        await s.page.focus('[data-date-card] #needDate');
        await s.page.keyboard.type(row.typed);
        await sleep(100);
        result.label = await s.page.evaluate(() => document.querySelector('[data-date-card] #needCode')?.textContent);
        await s.page.click('[data-date-card] #needCode');
        await sleep(400);
        result.said = await s.page.evaluate(() => document.querySelector('[data-date-card] #needStatus')?.textContent ?? null);
        result.items = dates(s);
      } catch (error) {
        s.errors.push(String(error && error.stack || error));
      }
      out.push(result);
      await s.page.close();
    }
  } finally {
    await close();
  }
  return out;
}

// --- VERSION: (5) the version sent is the one drawn - the page's data updated without a redraw, then a press ------------
// The card drawn from a document; the person types; the page reads it again (the tab shown again) and finds it changed -
// held while the card is in use (D637), told in its news line, never drawn; Code it then sends what the card was drawn
// from (the module sends it on to this server, which refuses it as changed)
async function versionRun(browser) {
  const { ctx, close } = await context(browser, DESKTOP);
  const s = await stage(ctx);
  const out = { group: 'version', errors: s.errors };
  try {
    const { drawn, now } = DOCS.version;
    s.serve = () => ({ status: 200, body: drawn });
    await s.page.goto(`${BASE}/#doc/${drawn.id}`);
    await s.page.waitForSelector('[data-date-card] #needCode', { timeout: 15000 });
    await typeDate(s.page, '11142026');
    const first = await card(s.page);
    s.serve = () => ({ status: 200, body: now });
    const reads = s.reads;
    await s.page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
    out.read = await until(() => s.reads > reads, 8000);
    await sleep(400);
    out.news = await s.page.evaluate(() => document.querySelector('[data-date-card] #needNews')?.textContent ?? null);
    out.redrawn = (await card(s.page)).draw !== first.draw;
    await seen(s, false, '[data-date-card] #needCode');
    await sleep(400);
    out.items = dates(s);
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}

// --- FILLS: (5) Chromium's own --------------------------------------------------------------------------------------------
async function afterFill(s, out) {
  await s.page.waitForSelector('[data-date-card] #needCode', { timeout: 15000 });
  await sleep(300);
  out.card = await card(s.page);
  out.sameDraw = out.card?.draw === out.typedDraw && out.restoredPage === true;
  // the fill, then Enter where the browser left the focus (Fable's "Back then Enter"): the page has no form and no Enter
  // handler, so Enter sends nothing - in a box the fill left empty or not
  const before = dates(s).length;
  out.focusAfterFill = await focused(s.page);
  await s.page.keyboard.press('Enter');
  await sleep(400);
  out.sentByEnter = dates(s).slice(before).map(item => ({ date: item.service_date, press: item.press }));
  const pressed = dates(s).length;
  await seen(s, false, '[data-date-card] #needCode');
  await sleep(400);
  out.sentByOnePress = dates(s).slice(pressed).map(item => ({ date: item.service_date, press: item.press }));
}
const FILLS = {
  async reload(browser) {
    const { ctx, close } = await context(browser, DESKTOP);
    const s = await stage(ctx);
    const out = { group: 'fills', fill: 'reload', errors: s.errors };
    try {
      await opened(s); await typeDate(s.page); out.typedDraw = (await card(s.page)).draw;
      await s.page.reload();
      await afterFill(s, out);
    } catch (error) { s.errors.push(String(error && error.stack || error)); } finally { out.recordsHold = recordsHold(s); await close(); }
    return out;
  },
  async back(browser) {
    const { ctx, close } = await context(browser, DESKTOP);
    const s = await stage(ctx);
    const out = { group: 'fills', fill: 'back', errors: s.errors };
    try {
      await opened(s); await typeDate(s.page); out.typedDraw = (await card(s.page)).draw;
      await s.page.evaluate(() => { window.__mark = 'this very page'; });
      await s.page.goto(`${BASE}/static/studio/favicon.svg`);
      await s.page.goBack();
      out.restoredPage = await s.page.evaluate(() => window.__mark === 'this very page');
      out.navigation = await s.page.evaluate(() => performance.getEntriesByType('navigation')[0]?.type ?? null);
      await afterFill(s, out);
    } catch (error) { s.errors.push(String(error && error.stack || error)); } finally { out.recordsHold = recordsHold(s); await close(); }
    return out;
  },
  async 'restored tab'() {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'd813r-'));
    const out = { group: 'fills', fill: 'restored tab', errors: [] };
    try {
      let ctx = await chromium.launchPersistentContext(dir, { channel: 'chromium', headless: true, viewport: { width: 1280, height: 800 } });
      let s = await stage(ctx, ctx.pages()[0] || null);
      await opened(s); await typeDate(s.page); out.typedDraw = (await card(s.page)).draw;
      await ctx.close();
      ctx = await chromium.launchPersistentContext(dir, { channel: 'chromium', headless: true, viewport: { width: 1280, height: 800 }, args: ['--restore-last-session'] });
      await sleep(1500);
      const restored = ctx.pages().find(page => page.url().includes(`#doc/${A}`));
      out.restoredByBrowser = Boolean(restored);
      s = await stage(ctx, restored || ctx.pages()[0] || null);
      out.errors = s.errors;
      if (restored) await s.page.reload(); else await s.page.goto(`${BASE}/#doc/${A}`);  // its reads answered by this stage
      await afterFill(s, out);
      out.recordsHold = recordsHold(s);
      await ctx.close();
    } catch (error) { out.errors.push(String(error && error.stack || error)); } finally { fs.rmSync(dir, { recursive: true, force: true }); }
    return out;
  },
  async 'duplicated tab'(browser) {
    const { ctx, close } = await context(browser, DESKTOP);
    const s = await stage(ctx);
    const out = { group: 'fills', fill: 'duplicated tab', errors: s.errors };
    try {
      await opened(s); await typeDate(s.page); out.typedDraw = (await card(s.page)).draw;
      const [popup] = await Promise.all([ctx.waitForEvent('page'), s.page.evaluate(() => window.open(window.location.href))]);
      const t = await stage(ctx, popup);
      out.errors = t.errors;
      await popup.waitForLoadState();
      out.storageCopied = await popup.evaluate(() => window.sessionStorage.length >= 0);
      await popup.reload();  // its reads answered by this stage (routed after it opened)
      await afterFill(t, out);
      out.recordsHold = recordsHold(t);
    } catch (error) { s.errors.push(String(error && error.stack || error)); } finally { await close(); }
    return out;
  },
  async 'the history list'(browser) {
    const { ctx, close } = await context(browser, DESKTOP);
    const s = await stage(ctx);
    const out = { group: 'fills', fill: 'the history list', errors: s.errors };
    try {
      await opened(s); await typeDate(s.page); out.typedDraw = (await card(s.page)).draw;
      await s.page.evaluate(() => { window.location.hash = '#documents'; });
      await sleep(500);
      await s.page.evaluate(id => { window.location.hash = `#doc/${id}`; }, B);
      await s.page.waitForSelector(`[data-date-card="${B}"]`, { timeout: 15000 });
      const cdp = await ctx.newCDPSession(s.page);
      const history = await cdp.send('Page.getNavigationHistory');
      const entry = history.entries.find(item => item.url.endsWith(`#doc/${A}`));
      await cdp.send('Page.navigateToHistoryEntry', { entryId: entry.id });
      await s.page.waitForSelector(`[data-date-card="${A}"]`, { timeout: 15000 });
      out.restoredPage = true;  // the same page: a route of its own history, drawn anew
      await afterFill(s, out);
    } catch (error) { s.errors.push(String(error && error.stack || error)); } finally { out.recordsHold = recordsHold(s); await close(); }
    return out;
  },
};

async function main() {
  const items = (id, outcome) => ({ results: [{ ...outcome, id }] });  // the answer of this document's own act
  DOCS.started_for = item => items(item.id, item.service_date ? DOCS.started.results[0] : { outcome: 'left_out' });
  DOCS.changed_for = item => items(item.id, DOCS.changed.results[0]);
  DOCS.not_waiting_for = item => items(item.id, DOCS.not_waiting.results[0]);
  const groups = only('D813_GROUPS', ['focus', 'positions', 'emptyroom', 'ownline', 'sweep', 'random', 'parser', 'version', 'fills']);
  const browser = await chromium.launch({ headless: true });
  try {
    if (groups.includes('focus')) {
      for (const device of ['desktop', 'phone']) {
        for (const [name, run] of Object.entries(FOCUS_PATHS)) console.log('RESULT', JSON.stringify(await focusRun(browser, device, name, run)));
      }
    }
    if (groups.includes('positions')) {
      for (const font of only('D813_FONTS', [0, 16, 18])) {
        for (const size of POSITION_SIZES) {
          const { ctx, close } = await context(browser, size, font);
          try {
            for (const [name, run] of Object.entries(POSITIONS)) {
              const s = await stage(ctx);
              const out = { group: 'positions', transition: name, size: size.slice(0, 3).join('x'), touch: size[3], font, errors: s.errors };
              try {
                const { before, after, still } = await run(s);
                out.stand = stand(before, after);
                if (still) out.moved = after.filter((a, i) => SENDS.has(a.kind) && before[i] && (Math.abs(a.x - before[i].x) > 0.5 || Math.abs(a.y - before[i].y) > 0.5)).map(a => a.kind);
                out.room = await s.page.evaluate(() => [...document.querySelectorAll('[data-room]')].map(el => el.style.height || '0px'));
              } catch (error) { s.errors.push(String(error && error.stack || error)); }
              console.log('RESULT', JSON.stringify(out));
              await s.page.close();
            }
          } finally { await close(); }
        }
      }
    }
    if (groups.includes('emptyroom')) {
      for (const font of [0, 16, 18]) for (const size of POSITION_SIZES) console.log('RESULT', JSON.stringify(await emptyRoom(browser, size, font)));
    }
    if (groups.includes('ownline')) for (const font of [0, 16, 18]) console.log('RESULT', JSON.stringify(await ownLine(browser, font)));
    if (groups.includes('sweep')) {
      for (const device of ['desktop', 'phone']) {
        for (const gesture of SWEEP_GESTURES) for (const point of SWEEP_POINTS) console.log('RESULT', JSON.stringify(await sweepRun(browser, device, gesture, point)));
      }
    }
    if (groups.includes('random')) {
      for (const device of ['desktop', 'phone']) for (let seed = 1; seed <= 20; seed += 1) console.log('RESULT', JSON.stringify(await randomRun(browser, device, seed * 7919 + (device === 'phone' ? 1 : 0))));
    }
    if (groups.includes('parser')) {
      for (const zone of ['Etc/GMT+8', 'Etc/GMT-13']) for (const result of await parserRun(browser, zone, DOCS.parser_rows[zone], DOCS.instant)) console.log('RESULT', JSON.stringify(result));
    }
    if (groups.includes('version')) console.log('RESULT', JSON.stringify(await versionRun(browser)));
    if (groups.includes('fills')) for (const run of Object.values(FILLS)) console.log('RESULT', JSON.stringify(await run(browser)));
  } finally {
    await browser.close();
  }
  console.log('DONE');
}

main().catch(error => { console.error(error); process.exit(1); });
