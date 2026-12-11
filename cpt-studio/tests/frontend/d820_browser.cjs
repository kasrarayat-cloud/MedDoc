'use strict';
// The lead's D820 (repair 17b; brief 7's check) in real Chromium (tests/test_d820_browser.py runs it and judges each run).
// Each group prints one 'RESULT <json>' line a run, then 'DONE':
//   Q1 - Code it's words, a page translation and the press:
//   MIDPRESS1  (2) B3: America/New_York, the person's tomorrow typed, local midnight passing with the box focused, then a
//              press - the mouse, a touch tap - and the control: Tab, then Enter
//   MIDPRESS2  (2) B1: translators that ignore translate="no" (in place, a stale cache or fresh; 0, 300 and 1500 ms), the
//              date retyped or its day digits changed, a mouse press with the box focused - what Code it showed at the
//              pointerdown, whether the click arrived, what was sent
//   VISIBLE    (5) B2: an append-style translator that honours the marker and one that ignores it, chips or day digits,
//              Code it pressed inside the translator's delay - Code it's rendered words at the pointerdown, what was sent
//   BOXFIXED   (5) a translator that honours the marker over the whole card: Code it's box before and after, and what
//              stands at Don't code it's former centre and edges
//   CAUSES     (3) the page's causes: midnight with the box left, a fill the page did not hear, words that cannot be read
//              (a translator that ignores the marker), words naming another date - what is said, and the translation
//              sentence's room at 320 px with a 24 px minimum font, 390 px at 18 px and 1280 px
//   CLIP       (5) 320 px with a 24 px minimum font, 640x400 at 2x (1280x800 at 200%), 390, 1280: as written, uppercase by
//              CSS, translated by a translator that ignores the marker - Code it's words inside it, never clipped
//   LOCALES    (5) the browser's language en-US, en-GB, es, ja, ar, no translation: the date typed, named, sent
//   CARDACTS   Don't code it and Read again with no translator and with one that ignores the marker
//   MIDPRESS3  (2) C4: MIDPRESS1's midnight under a translator that ignores the marker (its element inside Code it) - a
//              mouse press, a touch tap: what the pointerdown met, whether the click arrived, what was said and sent;
//              then the next press, Code it's words the translator's
//   LOSTMOVE   (7) R18-PAGEMERGE-1 (repair 18): a German translator that ignores the marker, 300 ms late, over the status
//              place too; a date typed, Code it pressed by a touch at 320x740, 360x740, 390x844, minimum fonts 0 and 24
//              (and an English control): where Download original stood before the press, 80 ms after it and 1,500 ms on
//   Q2 - Bring it back:
//   PLACEMENT  every width 320-1440 px (20 px steps; phones up to 600 px at 844 high, with touch), minimum fonts 0, 16, 18,
//              every card shape (unsure with chips, no date, held, busy, stopped, closed): a slow double tap on Don't code
//              it, then on Bring it back - what was sent, where Bring it back stood, what the second taps met, the card
//              drawn after it
//   KEYS       Enter or Space held on Don't code it, Enter held on Bring it back, a screen reader's activation of it - and
//              the control's accessible name and its status place
//   TABS       two tabs of one left-out page: both press Bring it back - the second's words
// The real page - the dev preview server's shell, app.js, billing.js, bulk.js, bulk.css - its documents answered from the
// server's JSON the module made (argv[3]), nothing of the page stubbed; the translators are simulated in the page (no
// translation service runs on this host - REPAIR-17b's L18), after the brief 7 breakers' own (fable7-check). Synthetic
// data only; nothing beyond 127.0.0.1.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { chromium } = require(process.env.CPT_VERIFY_PLAYWRIGHT || '/opt/meddoc-pro/node_modules/playwright');

const BASE = process.argv[2];
const DOCS = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const only = (name, list) => (process.env[name] ? list.filter(item => process.env[name].split('|').includes(String(item))) : list);
const CARD = '[data-date-card]';
const REACH = 16;
const SENDS = new Set(['pick', 'own', 'code', 'skip', 'again', 'back', 'stop', 'resume', 'retry']);
let fresh = 0;
const nextFresh = () => DOCS.fresh[fresh++];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const ES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
const iso = (y, m, d) => `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
// every date a rendered text names - English in any case, or the simulated Spanish
function datesIn(words) {
  const s = String(words || '');
  const out = [];
  for (const m of s.matchAll(/(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})/gi)) out.push(iso(m[3], MONTHS.findIndex(x => x.toLowerCase() === m[1].toLowerCase()) + 1, m[2]));
  for (const m of s.matchAll(/(\d{1,2}) de ([a-z]+) de (\d{4})/gi)) if (ES.includes(m[2].toLowerCase())) out.push(iso(m[3], ES.indexOf(m[2].toLowerCase()) + 1, m[1]));
  return out;
}

// --- in the page: what Code it showed at each pointerdown and click (capture), and the simulated translators ---------
function recorder() {
  window.__d820 = { events: [] };
  const code = () => document.querySelector('[data-date-card] #needCode');
  for (const type of ['pointerdown', 'click']) {
    window.addEventListener(type, event => {
      const el = code();
      window.__d820.events.push({ type, onCode: Boolean(el && event.target && el.contains(event.target)), target: event.target?.id || event.target?.tagName || '',
        shown: el ? el.innerText : null, words: el ? el.textContent : null });
    }, true);
  }
}
// In place, Chrome's shape: each text node of the card replaced by <font><font>words</font></font>, the page's later
// writes translated again ``delay`` ms after (0: a microtask); honour: translate="no" and .notranslate left alone; stale:
// an element's first translation naming a date put back whatever its text becomes (the breakers' installInPlace)
function inPlace(opts) {
  const ABBR = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const ESM = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  const date = s => { const m = /^([A-Z][a-z]{2}) (\d{1,2}), (\d{4})$/.exec(s); return m ? `${m[2]} de ${ESM[ABBR.indexOf(m[1])]} de ${m[3]}` : null; };
  const tr = raw => {
    const s = raw.trim();
    if (s === 'Code it') return 'Codifíquelo';
    if (/^Code it for /.test(s) && date(s.slice(12))) return `Codifíquelo para el ${date(s.slice(12))}`;
    if (date(s)) return date(s);
    if (s === "Don't code it") return 'No lo codifique';
    if (s === 'Read again') return 'Leer de nuevo';
    return `[es] ${s}`;
  };
  const cache = new WeakMap();
  const skip = el => !el || !el.closest('[data-date-card]') || Boolean(el.closest('font[data-tr], script, style, textarea, input'))
    || (opts.honour && Boolean(el.closest('[translate="no"], .notranslate')));
  const wrap = node => {
    if (!node.isConnected || node.nodeType !== 3 || !node.nodeValue.trim()) return;
    const el = node.parentElement;
    if (skip(el)) return;
    let words = tr(node.nodeValue);
    if (opts.stale) { if (cache.has(el)) words = cache.get(el); else if (/\d{4}/.test(words)) cache.set(el, words); }
    const outer = document.createElement('font');
    outer.setAttribute('data-tr', '');
    outer.style.verticalAlign = 'inherit';
    const inner = document.createElement('font');
    inner.style.verticalAlign = 'inherit';
    inner.textContent = words;
    outer.appendChild(inner);
    node.parentNode.replaceChild(outer, node);
  };
  const texts = root => { const out = []; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); while (w.nextNode()) out.push(w.currentNode); return out; };
  const run = nodes => { for (const node of nodes) wrap(node); };
  const later = nodes => (opts.delay > 0 ? setTimeout(() => run(nodes), opts.delay) : queueMicrotask(() => run(nodes)));
  new MutationObserver(records => {
    const nodes = [];
    for (const r of records) {
      if (r.type === 'characterData') nodes.push(r.target);
      for (const node of r.addedNodes) {
        if (node.nodeType === 3) nodes.push(node);
        else if (node.nodeType === 1 && !node.matches('font[data-tr]')) nodes.push(...texts(node));
      }
    }
    if (nodes.length) later(nodes);
  }).observe(document.body, { childList: true, subtree: true, characterData: true });
  run(texts(document.body));
}
// Append-style (bilingual): Code it's words left in place and their translation appended inside it as a copy, made
// again ``delay`` ms after a change of its words - until then the earlier copy stays; honour: Code it itself, marked, left
// alone (the breakers' installBilingual)
function bilingual(opts) {
  const ABBR = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const ESM = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  const date = s => { const m = /^([A-Z][a-z]{2}) (\d{1,2}), (\d{4})$/.exec(s.trim()); return m ? `${m[2]} de ${ESM[ABBR.indexOf(m[1])]} de ${m[3]}` : null; };
  const translate = el => {
    let out = '';
    for (const node of el.childNodes) {
      if (node.nodeType !== 3) continue;
      const whole = /^Code it for (.+)$/.exec(node.nodeValue.trim());
      out += whole && date(whole[1]) ? `Codifíquelo para el ${date(whole[1])}` : node.nodeValue.trim() === 'Code it' ? 'Codifíquelo' : node.nodeValue;
    }
    return out.trim();
  };
  const draw = () => {
    const code = document.querySelector('[data-date-card] #needCode');
    if (!code || (opts.honour && code.closest('[translate="no"], .notranslate'))) return;
    const words = translate(code);
    let copy = code.querySelector(':scope > font[data-bi]');
    if (copy && copy.getAttribute('data-for') === words) return;
    if (!copy) {
      copy = document.createElement('font');
      copy.setAttribute('data-bi', '');
      copy.className = 'notranslate';
      copy.style.cssText = 'display:block;font-weight:400;font-size:.875em';
      code.appendChild(copy);
    }
    copy.setAttribute('data-for', words);
    copy.textContent = words;
  };
  let timer = null;
  new MutationObserver(records => {
    if (records.every(r => (r.target.nodeType === 1 ? r.target : r.target.parentElement)?.closest?.('font[data-bi]')
      || ([...r.addedNodes].every(n => n.nodeType === 1 && n.hasAttribute('data-bi')) && r.removedNodes.length === 0))) return;
    clearTimeout(timer);
    timer = setTimeout(draw, opts.delay);
  }).observe(document.body, { childList: true, subtree: true, characterData: true });
  draw();
}

// --- the stage --------------------------------------------------------------------------------------------------------
async function context(browser, { touch = false, font = 0, size = null, extra = {} } = {}) {
  const options = { viewport: { width: size ? size[0] : touch ? 390 : 1280, height: size ? size[1] : touch ? 844 : 900 }, isMobile: touch, hasTouch: touch, ...extra };
  if (!font) {
    const ctx = await browser.newContext(options);
    return { ctx, close: () => ctx.close() };
  }
  const dir = fs.mkdtempSync(path.join(process.env.TMPDIR || os.tmpdir(), 'd820-'));
  fs.mkdirSync(path.join(dir, 'Default'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'Default', 'Preferences'), JSON.stringify({ webkit: { webprefs: { minimum_font_size: font } } }));
  const ctx = await chromium.launchPersistentContext(dir, { channel: 'chromium', headless: true, ...options });
  return { ctx, close: async () => { await ctx.close(); fs.rmSync(dir, { recursive: true, force: true }); } };
}
// A page of the context: each read of a document answered by s.serve(id); each act the page sends noted (s.sent) and
// answered by s.dates(item); a recorder of the pointerdowns and clicks (s.events)
async function stage(ctx, size = null, shared = null) {
  const page = await ctx.newPage();
  if (size) await page.setViewportSize({ width: size[0], height: size[1] });
  const s = shared ? { page, errors: [], ...shared, sent: shared.sent } : { page, sent: [], errors: [] };
  s.serve = s.serve || (() => ({ status: 200, body: DOCS.waiting }));
  s.dates = s.dates || (item => ({ results: [{ id: item.id, outcome: 'refused', error: 'Synthetic.' }] }));
  page.on('pageerror', error => s.errors.push(String(error)));
  await page.addInitScript(recorder);
  await page.route(u => /^\/api\/encounters\/[0-9a-f-]{36}$/.test(new URL(u).pathname), async route => {
    if (route.request().method() !== 'GET') return route.fallback();
    const answer = (shared || s).serve(new URL(route.request().url()).pathname.split('/').pop());
    return route.fulfill({ status: answer.status, contentType: 'application/json', body: JSON.stringify(answer.body) });
  });
  await page.route(u => new URL(u).pathname === '/api/bulk/dates', async route => {
    const item = JSON.parse(route.request().postData()).items[0];
    (shared || s).sent.push(item);
    const answer = await (shared || s).dates(item);
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(answer) });
  });
  return s;
}
async function until(test, ms = 8000) {
  for (const start = Date.now(); Date.now() - start < ms;) {
    if (await test()) return true;
    await sleep(15);
  }
  return false;
}
const within = (promise, ms, what) => Promise.race([promise, sleep(ms).then(() => { throw new Error(`${what}: no end within ${ms} ms`); })]);
const has = (page, selector) => page.evaluate(sel => Boolean(document.querySelector(sel)), selector);
const acts = s => s.sent.map(item => (item.service_date ? 'code' : item.leave_out ? 'skip' : item.read_again ? 'again' : item.bring_back ? 'back' : 'other'));
const centre = box => [box.x + box.width / 2, box.y + box.height / 2];
const boxOf = (page, selector) => page.locator(selector).first().boundingBox({ timeout: 15000 });
async function tap(page, touch, [x, y]) {
  if (touch) await page.touchscreen.tap(x, y);
  else {
    await page.mouse.move(x, y);
    await page.mouse.down({ clickCount: 1 });
    await page.mouse.up({ clickCount: 1 });
  }
}
const controls = page => page.evaluate(() => [...document.querySelectorAll('#main button, #main input, #main select, #main textarea, #main a[href]')]
  .filter(el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden'; })
  .map(el => {
    const r = el.getBoundingClientRect();
    const act = el.getAttribute('data-card') || '';
    const kind = act === 'pick' && el.getAttribute('data-chosen') === 'own' ? 'own' : act || (el.id === 'needDate' ? 'box' : '')
      || el.getAttribute('data-action') || el.id || el.tagName;
    return { kind, id: el.id || '', x: r.x, y: r.y, w: r.width, h: r.height };
  }));
function stand(before, after, [width, height], kinds = SENDS) {
  const seen = before.map(b => ({ ...b, x1: Math.max(0, b.x), y1: Math.max(0, b.y), x2: Math.min(width, b.x + b.w), y2: Math.min(height, b.y + b.h) }))
    .filter(b => b.x2 > b.x1 && b.y2 > b.y1);
  return after.filter(a => kinds.has(a.kind) && a.y < height && a.y + a.h > 0).flatMap(a => seen.filter(b => b.kind !== a.kind
    && Math.min(a.x + a.w, b.x2 + REACH) > Math.max(a.x, b.x1 - REACH) && Math.min(a.y + a.h, b.y2 + REACH) > Math.max(a.y, b.y1 - REACH))
    .map(b => `${a.kind}@${Math.round(a.x)},${Math.round(a.y)} near ${b.kind}@${Math.round(b.x1)},${Math.round(b.y1)}`));
}
const card = page => page.evaluate(() => {
  const el = document.querySelector('[data-date-card]');
  return el ? { box: el.querySelector('#needDate')?.value ?? null, code: el.querySelector('#needCode')?.textContent ?? null,
    codeDay: el.querySelector('#needCode')?.getAttribute('data-day') ?? null, back: Boolean(el.querySelector('#needBack')),
    pressed: el.querySelectorAll('[data-card="pick"][aria-pressed="true"]').length, chips: el.querySelectorAll('[data-card="pick"]').length,
    status: el.querySelector('#needStatus')?.textContent ?? null, draw: Number(el.getAttribute('data-draw')) } : null;
});
const hitAt = (page, [x, y]) => page.evaluate(([px, py]) => {
  const el = document.elementFromPoint(px, py)?.closest('[data-card], #needDate, [data-action], button, input, a[href]');
  return el ? (el.getAttribute('data-card') || (el.id === 'needDate' ? 'box' : el.getAttribute('data-action') || el.tagName)) : null;
}, [x, y]);
const focusOf = page => page.evaluate(() => {
  const el = document.activeElement;
  return { id: el?.id || '', land: Boolean(el?.hasAttribute?.('data-land')), control: ['BUTTON', 'INPUT', 'SELECT', 'TEXTAREA'].includes(el?.tagName) };
});
const events = page => page.evaluate(() => window.__d820.events.splice(0));
async function openCard(s, doc) {
  s.serve = () => ({ status: 200, body: doc });
  await s.page.goto(`${BASE}/#doc/${doc.id}`);
  await s.page.waitForSelector(`${CARD} #needCode`, { timeout: 15000 });
}
async function typeIn(s, words, clear = false) {
  await s.page.focus(`${CARD} #needDate`);
  if (clear) { await s.page.keyboard.press('Control+A'); await s.page.keyboard.press('Backspace'); }
  await s.page.keyboard.type(words);
}

// --- Q1 ---------------------------------------------------------------------------------------------------------------
async function midpress1(browser, run) {
  const touch = run.press === 'touch';
  const { ctx, close } = await context(browser, { touch, extra: { timezoneId: 'America/New_York' } });
  const s = await stage(ctx, touch ? [390, 844] : [1280, 800]);
  const doc = nextFresh();
  const out = { group: 'midpress1', press: run.press, iso: run.iso, errors: s.errors };
  try {
    s.dates = item => ({ results: [{ id: item.id, outcome: 'started' }] });
    await s.page.clock.setFixedTime(new Date(run.before));
    await openCard(s, doc);
    await typeIn(s, run.typed);
    await sleep(150);
    out.label = (await card(s.page)).code;
    await s.page.clock.setFixedTime(new Date(run.after));  // local midnight passed, the box still focused
    await sleep(100);
    const code = centre(await boxOf(s.page, `${CARD} #needCode`));
    if (run.press.startsWith('keys')) { await s.page.keyboard.press('Tab'); await sleep(100); await s.page.keyboard.press('Enter'); }
    else await tap(s.page, touch, code);
    await sleep(400);
    out.first = s.sent.filter(item => item.service_date);
    const now = await card(s.page);
    out.named = now.code;
    out.said = now.status;
    out.focus = (await focusOf(s.page)).id;
    out.clicks = (await events(s.page)).filter(e => e.type === 'click' && e.onCode).length;
    if (!out.first.length) {
      await tap(s.page, touch, centre(await boxOf(s.page, `${CARD} #needCode`)));
      await sleep(400);
    }
    out.next = s.sent.filter(item => item.service_date).slice(out.first.length);
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}
// MIDPRESS1's midnight under a translator that ignores the marker (in place, Chrome's <font> shape inside Code it): the
// page writes Code it's words between the press's pointerdown and its click (the box's change) - the press is Code it's,
// never the translator's element's (pointer-events none, D820 (2): "with it, never without it"), so the click arrives and
// the void press is said - never swallowed unsaid (C4); the next press, Code it's words the translator's, says so
async function midpress3(browser, run) {
  const touch = run.press === 'touch';
  const { ctx, close } = await context(browser, { touch, extra: { timezoneId: 'America/New_York' } });
  const s = await stage(ctx, touch ? [390, 844] : [1280, 800]);
  const doc = nextFresh();
  const out = { group: 'midpress3', press: run.press, iso: run.iso, errors: s.errors };
  try {
    s.dates = item => ({ results: [{ id: item.id, outcome: 'started' }] });
    await s.page.clock.setFixedTime(new Date(run.before));
    await openCard(s, doc);
    await s.page.evaluate(inPlace, { honour: false, stale: false, delay: 0 });
    await typeIn(s, run.typed);
    await sleep(250);
    out.inside = await s.page.evaluate(sel => document.querySelectorAll(`${sel} #needCode font[data-tr]`).length, CARD);
    await s.page.clock.setFixedTime(new Date(run.after));  // local midnight passed, the box still focused
    await sleep(100);
    await events(s.page);
    await tap(s.page, touch, centre(await boxOf(s.page, `${CARD} #needCode`)));
    await sleep(400);
    const seen = await events(s.page);
    out.downOn = seen.filter(e => e.type === 'pointerdown').map(e => e.target);
    out.clicks = seen.filter(e => e.type === 'click' && e.onCode).length;
    out.first = s.sent.filter(item => item.service_date);
    out.said = (await card(s.page)).status;
    out.focus = (await focusOf(s.page)).id;
    await tap(s.page, touch, centre(await boxOf(s.page, `${CARD} #needCode`)));
    await sleep(400);
    out.next = s.sent.filter(item => item.service_date).slice(out.first.length);
    out.saidNext = (await card(s.page)).status;
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}
// R18-PAGEMERGE-1 (repair 18): in the page, the round 18 verifier's own translator shape - Chrome's <font><font> in place,
// IGNORING the marker, its words ``delay`` ms after each change; the status place's sentence in ``sentence.words`` (null:
// left English - the control, Code it alone rewritten)
function lostTranslator({ sentence, delay }) {
  const tr = raw => {
    const s = raw.trim();
    if (s === 'Code it' || /^Code it for /.test(s)) return 'Codieren';
    if (sentence && s === sentence.en) return sentence.words;
    return null;
  };
  const wrap = node => {
    if (!node.isConnected || node.nodeType !== 3 || !node.nodeValue.trim()) return;
    const el = node.parentElement;
    if (!el || !el.closest('[data-date-card]') || el.closest('font[data-lm], input, textarea, script, style')) return;
    const words = tr(node.nodeValue);
    if (words === null) return;
    const outer = document.createElement('font');
    outer.setAttribute('data-lm', '');
    const inner = document.createElement('font');
    inner.textContent = words;
    outer.appendChild(inner);
    node.parentNode.replaceChild(outer, node);
  };
  const texts = root => { const out = []; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); while (w.nextNode()) out.push(w.currentNode); return out; };
  new MutationObserver(records => {
    const nodes = [];
    for (const r of records) {
      if (r.type === 'characterData') nodes.push(r.target);
      for (const node of r.addedNodes) if (node.nodeType === 3) nodes.push(node); else if (node.nodeType === 1 && !node.matches('font[data-lm]')) nodes.push(...texts(node));
    }
    if (nodes.length) setTimeout(() => nodes.forEach(wrap), delay);
  }).observe(document.body, { childList: true, subtree: true, characterData: true });
  texts(document.body).forEach(wrap);
}
const GERMAN = "Es wurde nichts gesendet: Etwas hat die Wörter von „Code it“ geändert – normalerweise die Seitenübersetzung –, daher konnte das Datum nicht bestätigt werden. Deaktivieren Sie die Übersetzung für diese Website und klicken Sie dann erneut auf „Code it“.";
const LOST_EN = "Nothing was sent: something changed Code it's words - usually page translation - so the date could not be confirmed. Turn translation off for this site, then press Code it again.";
// a touch press of Code it on a phone under that translator: Download original's place in the page before the press, 80 ms
// after it (the room given at the press: its one move) and 1,500 ms on (the translator's words in)
async function lostMove(browser, [width, height, font], lang) {
  const { ctx, close } = await context(browser, { touch: true, font, size: [width, height] });
  const s = await stage(ctx, [width, height]);
  const out = { group: 'lostmove', size: `${width}x${height}`, font, lang, errors: s.errors };
  try {
    await openCard(s, DOCS.waiting);
    await s.page.evaluate(lostTranslator, { sentence: lang === 'en' ? null : { en: LOST_EN, words: GERMAN }, delay: 300 });
    await typeIn(s, '11/14/2026');
    await sleep(800);  // Code it's words written, then rewritten by the translator
    await s.page.locator(`${CARD} #needCode`).scrollIntoViewIfNeeded();
    await sleep(150);
    const link = () => s.page.evaluate(() => { const el = document.querySelector('#downloadOriginal'); return el ? el.getBoundingClientRect().top + window.scrollY : null; });
    const before = await link();
    await tap(s.page, true, centre(await boxOf(s.page, `${CARD} #needCode`)));
    await sleep(80);
    const pressed = await link();
    await sleep(1500);
    const after = await link();
    out.link = [before, pressed, after];
    out.moves = before === null ? null : [pressed - before, after - pressed];
    out.sent = s.sent.length;
    out.said = (await card(s.page)).status;
    out.status = await s.page.evaluate(() => { const el = document.querySelector('[data-date-card] #needStatus');
      return { lost: el.hasAttribute('data-lost'), translated: Boolean(el.querySelector('font[data-lm]')), client: el.clientHeight, scroll: el.scrollHeight }; });
    // repair 19 (the lead's D836 (C), R19-PAGEMERGE-4): what a screen reader hears of it - its accessibility tree's text,
    // whole whatever its room shows - and the keyboard: Tab from Code it reaches it, End scrolls it to its last line
    const cdp = await ctx.newCDPSession(s.page);
    const { root } = await cdp.send('DOM.getDocument', { depth: 0 });
    const { nodeId } = await cdp.send('DOM.querySelector', { nodeId: root.nodeId, selector: '[data-date-card] #needStatus' });
    const status = (await cdp.send('Accessibility.getPartialAXTree', { nodeId, fetchRelatives: false })).nodes[0];
    const texts = await cdp.send('Accessibility.queryAXTree', { nodeId, role: 'StaticText' });
    out.heard = { role: status?.role?.value ?? null, ignored: Boolean(status?.ignored), live: (status?.properties || []).find(p => p.name === 'live')?.value?.value ?? null,
      text: texts.nodes.map(node => node.name?.value || '').join('') };
    await s.page.focus(`${CARD} #needCode`);
    let reached = false;
    for (let n = 0; n < 10 && !reached; n += 1) {
      await s.page.keyboard.press('Tab');
      reached = await s.page.evaluate(() => document.activeElement?.id === 'needStatus');
    }
    if (reached) {
      await s.page.keyboard.press('End');
      // Chromium animates a keyboard scroll: wait until the room's scroll stops moving (two reads 50 ms apart equal, at
      // most 3 s) - never a fixed time, which under load reads the animation half way; a room that never scrolls still
      // stops at its first position and fails below
      let last = -1;
      for (let n = 0; n < 60; n += 1) {
        await sleep(50);
        const top = await s.page.evaluate(() => document.querySelector('[data-date-card] #needStatus').scrollTop);
        if (top === last) break;
        last = top;
      }
    }
    out.keys = { reached, ...(await s.page.evaluate(() => { const el = document.querySelector('[data-date-card] #needStatus');
      return { top: el.scrollTop, end: el.scrollTop + el.clientHeight >= el.scrollHeight - 1 }; })) };
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}
async function midpress2(browser, mode, delay, edit) {
  const { ctx, close } = await context(browser);
  const s = await stage(ctx, [1280, 800]);
  const doc = nextFresh();
  const out = { group: 'midpress2', mode, delay, edit, errors: s.errors };
  try {
    s.dates = item => ({ results: [{ id: item.id, outcome: 'started' }] });
    await openCard(s, doc);
    await s.page.evaluate(inPlace, { honour: false, stale: mode === 'stale', delay });
    await typeIn(s, '11/14/2026');
    await sleep(delay + 250);
    if (edit === 'retype') await typeIn(s, '11/16/2026', true);
    else { await s.page.keyboard.press('End'); for (let n = 0; n < 6; n += 1) await s.page.keyboard.press('Backspace'); await s.page.keyboard.type('6/2026'); }
    await sleep(delay === 1500 ? 500 : delay + 250);  // the 1500 ms translator: pressed inside its delay
    await events(s.page);
    await tap(s.page, false, centre(await boxOf(s.page, `${CARD} #needCode`)));
    await sleep(500);
    const seen = await events(s.page);
    const down = seen.find(e => e.type === 'pointerdown');
    out.shownAtDown = down?.shown ?? null;
    out.datesAtDown = datesIn(down?.shown);
    out.clickArrived = seen.some(e => e.type === 'click' && e.onCode);
    out.sent = s.sent.filter(item => item.service_date);
    out.said = (await card(s.page))?.status ?? null;
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}
async function visible(browser, honour, delay, path_) {
  const { ctx, close } = await context(browser);
  const s = await stage(ctx, [1280, 800]);
  const doc = nextFresh();
  const out = { group: 'visible', honour, delay, path: path_, errors: s.errors };
  try {
    s.dates = item => ({ results: [{ id: item.id, outcome: 'started' }] });
    await openCard(s, doc);
    await s.page.evaluate(bilingual, { honour, delay });
    if (path_ === 'chips') {
      await s.page.click(`${CARD} [data-chosen="suggested"]`);
      await sleep(delay + 300);
      await s.page.click(`${CARD} [data-chosen="reading"]`);
    } else {
      await typeIn(s, '11/14/2026');
      await sleep(delay + 300);
      await s.page.keyboard.press('End'); for (let n = 0; n < 6; n += 1) await s.page.keyboard.press('Backspace'); await s.page.keyboard.type('6/2026');
    }
    await sleep(250);  // inside the translator's delay
    await events(s.page);
    await tap(s.page, false, centre(await boxOf(s.page, `${CARD} #needCode`)));
    await sleep(500);
    const down = (await events(s.page)).find(e => e.type === 'pointerdown');
    out.shownAtDown = down?.shown ?? null;
    out.datesAtDown = datesIn(down?.shown);
    out.sent = s.sent.filter(item => item.service_date);
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}
async function boxFixed(browser, [width, height, touch, font]) {
  const { ctx, close } = await context(browser, { touch, font, size: [width, height] });
  const s = await stage(ctx, [width, height]);
  const out = { group: 'boxfixed', size: `${width}x${height}`, font, errors: s.errors };
  try {
    await openCard(s, nextFresh());
    await s.page.locator(`${CARD} #needSkip`).scrollIntoViewIfNeeded();
    await sleep(150);
    out.before = await boxOf(s.page, `${CARD} #needCode`);
    const skip = await boxOf(s.page, `${CARD} #needSkip`);
    await s.page.evaluate(inPlace, { honour: true, stale: false, delay: 0 });
    await sleep(400);
    out.translated = await s.page.evaluate(() => document.querySelectorAll('[data-date-card] font[data-tr]').length);
    out.after = await boxOf(s.page, `${CARD} #needCode`);
    out.hits = [];
    for (const point of [centre(skip), [skip.x + 2, skip.y + skip.height / 2], [skip.x + skip.width - 2, skip.y + skip.height / 2]]) out.hits.push(await hitAt(s.page, point));
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}
async function causes(browser, cause, run) {
  const [width, height, touch, font] = run.size || [1280, 800, false, 0];
  const { ctx, close } = await context(browser, { touch, font, size: [width, height], extra: cause === 'midnight' ? { timezoneId: 'America/New_York' } : {} });
  const s = await stage(ctx, [width, height]);
  const out = { group: 'causes', cause, size: `${width}x${height}`, font, errors: s.errors };
  try {
    s.dates = item => ({ results: [{ id: item.id, outcome: 'started' }] });
    if (cause === 'midnight') await s.page.clock.setFixedTime(new Date(run.before));
    await openCard(s, nextFresh());
    if (cause === 'midnight') {
      await typeIn(s, run.typed);
      await s.page.keyboard.press('Tab');  // the box left before midnight
      await sleep(100);
      await s.page.clock.setFixedTime(new Date(run.after));
    } else if (cause === 'unheard fill') {
      await s.page.evaluate(() => { document.querySelector('[data-date-card] #needDate').value = '11/14/2026'; });  // no event
    } else if (cause === 'unreadable') {
      await s.page.evaluate(inPlace, { honour: false, stale: false, delay: 0 });
      await typeIn(s, '11/14/2026');
      await sleep(300);
    } else {  // another date: something rewrote Code it's English words to name another date
      await typeIn(s, '11/14/2026');
      await sleep(150);
      await s.page.evaluate(() => { document.querySelector('[data-date-card] #needCode').firstChild.nodeValue = 'Code it for Sep 12, 2026'; });
    }
    await s.page.locator(`${CARD} #needCode`).scrollIntoViewIfNeeded();
    await tap(s.page, touch, centre(await boxOf(s.page, `${CARD} #needCode`)));
    await sleep(400);
    const now = await card(s.page);
    out.said = now.status;
    out.sent = s.sent.filter(item => item.service_date);
    // restated for D827 (E): the room fixed at the press - what scrolls in it measured, the page's own English words put back
    // into it a moment (a translator's words may scroll within it: REPAIR-18 L22)
    out.room = await s.page.evaluate(english => {
      const el = document.querySelector('[data-date-card] #needStatus');
      const room = { height: el.getBoundingClientRect().height, lost: el.hasAttribute('data-lost'), client: el.clientHeight };
      const was = el.innerHTML;
      el.textContent = english;
      room.english = el.scrollHeight;
      el.innerHTML = was;
      return room;
    }, LOST_EN);
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}
async function clip(browser, [width, height, touch, font, scale], variant) {
  const { ctx, close } = await context(browser, { touch, font, size: [width, height], extra: { deviceScaleFactor: scale } });
  const s = await stage(ctx, [width, height]);
  const out = { group: 'clip', size: `${width}x${height}@${scale}`, font, variant, errors: s.errors };
  try {
    await openCard(s, nextFresh());
    if (variant === 'uppercase by CSS') await s.page.addStyleTag({ content: '#needCode { text-transform: uppercase; }' });
    if (variant === 'translated (marker ignored)') await s.page.evaluate(inPlace, { honour: false, stale: false, delay: 0 });
    await typeIn(s, '09/30/2026');
    await sleep(300);
    await s.page.locator(`${CARD} #needCode`).scrollIntoViewIfNeeded();
    out.measure = await s.page.evaluate(() => {
      const el = document.querySelector('[data-date-card] #needCode');
      const r = el.getBoundingClientRect();
      const range = document.createRange();
      range.selectNodeContents(el);
      const inside = [...range.getClientRects()].every(t => t.left >= r.left - 1 && t.right <= r.right + 1 && t.top >= r.top - 1 && t.bottom <= r.bottom + 1);
      let clipped = false;
      for (let up = el.parentElement; up && up !== document.body; up = up.parentElement) {
        const style = getComputedStyle(up);
        if (style.overflowX !== 'visible' || style.overflowY !== 'visible') {
          const u = up.getBoundingClientRect();
          if (r.left < u.left - 1 || r.right > u.right + 1) clipped = true;
        }
      }
      return { scroll: [el.scrollWidth, el.clientWidth, el.scrollHeight, el.clientHeight], inside, clipped, words: el.innerText };
    });
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}
async function locales(browser, locale) {
  const { ctx, close } = await context(browser, { extra: { locale } });
  const s = await stage(ctx, [1280, 800]);
  const out = { group: 'locales', locale, errors: s.errors };
  try {
    s.dates = item => ({ results: [{ id: item.id, outcome: 'started' }] });
    await openCard(s, nextFresh());
    out.language = await s.page.evaluate(() => navigator.language);
    await typeIn(s, '11142026');
    await sleep(150);
    out.named = (await card(s.page)).code;
    await s.page.click(`${CARD} #needCode`);
    await sleep(400);
    out.sent = s.sent.filter(item => item.service_date);
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}
async function cardActs(browser, act, translator) {
  const { ctx, close } = await context(browser);
  const s = await stage(ctx, [1280, 800]);
  const doc = act === 'skip' ? nextFresh() : DOCS.fresh_busy[translator ? 1 : 0];
  const out = { group: 'cardacts', act, translator, errors: s.errors };
  try {
    s.dates = item => ({ results: [{ id: item.id, outcome: act === 'skip' ? 'left_out' : 'reading' }] });
    s.serve = () => ({ status: 200, body: doc });
    await s.page.goto(`${BASE}/#doc/${doc.id}`);
    await s.page.waitForSelector(`${CARD} #need${act === 'skip' ? 'Skip' : 'Again'}`, { timeout: 15000 });
    if (translator) { await s.page.evaluate(inPlace, { honour: false, stale: false, delay: 0 }); await sleep(300); }
    await s.page.click(`${CARD} #need${act === 'skip' ? 'Skip' : 'Again'}`);
    await sleep(500);
    out.sent = s.sent.filter(item => item.leave_out || item.read_again);
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}

// --- Q2 ---------------------------------------------------------------------------------------------------------------
const WIDTHS = Array.from({ length: 57 }, (_, n) => 320 + n * 20);
const SIZES = WIDTHS.map(width => (width <= 600 ? [width, 844, true] : [width, 900, false]));
const SHAPES = ['unsure', 'no_date', 'held', 'busy', 'stopped', 'closed'];
// the server's answers to the acts, switching what the document's reads serve - as the server would (the module posts a
// sample of the page's own sends on to this server)
function actsOf(s, shape) {
  const docs = DOCS.shapes[shape];
  s.serve = () => ({ status: 200, body: docs.waiting });
  s.dates = item => {
    if (item.leave_out) { s.serve = () => ({ status: 200, body: docs.left }); return { results: [{ id: item.id, outcome: 'left_out' }] }; }
    if (item.bring_back && docs.back) { s.serve = () => ({ status: 200, body: docs.back }); return { results: [{ id: item.id, outcome: 'brought_back' }] }; }
    return { results: [{ id: item.id, outcome: 'refused', error: 'Synthetic.' }] };
  };
  return docs;
}
async function placementRun(ctx, [width, height, touch], font, shape) {
  const s = await stage(ctx, [width, height]);
  const out = { group: 'placement', shape, size: `${width}x${height}`, touch, font, errors: s.errors, done: false };
  const gap = touch ? 450 : 600;
  try {
    const docs = actsOf(s, shape);
    await s.page.goto(`${BASE}/#doc/${docs.waiting.id}`);
    await s.page.waitForSelector(`${CARD} #needSkip`, { timeout: 15000 });
    await s.page.locator(`${CARD} #needSkip`).scrollIntoViewIfNeeded();
    await sleep(150);
    const before = await controls(s.page);
    const point = centre(await boxOf(s.page, `${CARD} #needSkip`));
    let t0 = Date.now();
    await tap(s.page, touch, point);
    const drawn = await until(() => has(s.page, shape === 'closed' ? '[data-date-card], .review-view' : `${CARD} #needBack`), 8000);
    if (shape !== 'closed' && !drawn) throw new Error('no Bring it back drawn');
    await sleep(Math.max(0, gap - (Date.now() - t0)));
    out.secondHit = await hitAt(s.page, point);
    await tap(s.page, touch, point);
    await sleep(300);
    out.acts1 = acts(s);
    const after = await controls(s.page);
    out.back = after.filter(item => item.kind === 'back').map(item => ({ x: Math.round(item.x), y: Math.round(item.y) }));
    out.stand1 = stand(before, after, [width, height]);
    out.order = await s.page.evaluate(() => {
      const room = document.querySelector('[data-date-card] [data-room]');
      const back = document.querySelector('[data-date-card] #needBack');
      if (!room || !back) return null;
      return { roomFirst: Boolean(room.compareDocumentPosition(back) & Node.DOCUMENT_POSITION_FOLLOWING),
        below: room.getBoundingClientRect().bottom <= back.getBoundingClientRect().top + 0.5, room: parseFloat(room.style.height || '0') };
    });
    if (shape === 'closed') { out.done = true; return out; }
    await s.page.locator(`${CARD} #needBack`).scrollIntoViewIfNeeded();
    await sleep(150);
    const before2 = await controls(s.page);
    const point2 = centre(await boxOf(s.page, `${CARD} #needBack`));
    t0 = Date.now();
    await tap(s.page, touch, point2);
    if (!(await until(() => has(s.page, `${CARD} #needSkip`), 8000))) throw new Error('no card drawn after Bring it back');
    await sleep(Math.max(0, gap - (Date.now() - t0)));
    out.secondHit2 = await hitAt(s.page, point2);
    await tap(s.page, touch, point2);
    await sleep(350);
    out.acts2 = acts(s);
    out.stand2 = stand(before2, await controls(s.page), [width, height]);
    out.card = await card(s.page);
    out.sends = s.sent.slice(0, 4);  // the page's own items, for the module to send on to its server
    out.done = true;
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await s.page.close().catch(() => {});
  }
  return out;
}
async function pool(items, size, run) {
  const queue = [...items];
  await Promise.all(Array.from({ length: size }, async () => {
    while (queue.length) {
      const item = queue.shift();
      console.log('RESULT', JSON.stringify(await run(item)));
    }
  }));
}
async function keysRun(browser, device, path_) {
  const touch = device === 'phone';
  const { ctx, close } = await context(browser, { touch });
  const s = await stage(ctx, touch ? [390, 844] : [1280, 800]);
  const out = { group: 'keys', device, path: path_, errors: s.errors };
  try {
    const docs = actsOf(s, 'unsure');
    const onBack = path_.includes('Bring it back');
    if (onBack) s.serve = () => ({ status: 200, body: docs.left });
    await s.page.goto(`${BASE}/#doc/${docs.waiting.id}`);
    await s.page.waitForSelector(onBack ? `${CARD} #needBack` : `${CARD} #needSkip`, { timeout: 15000 });
    if (onBack) out.named = await s.page.getByRole('button', { name: 'Bring it back' }).count();
    const target = onBack ? `${CARD} #needBack` : `${CARD} #needSkip`;
    if (path_.startsWith('a screen reader')) {
      await s.page.evaluate(sel => document.querySelector(sel).click(), target);
      await until(() => has(s.page, `${CARD} #needSkip`), 8000);
      await sleep(300);
    } else {
      const key = path_.startsWith('Space') ? ' ' : 'Enter';
      await s.page.focus(target);
      await s.page.keyboard.down(key);
      for (let n = 0; n < 30; n += 1) { await sleep(40); await s.page.keyboard.down(key); }  // held: its repeats
      await s.page.keyboard.up(key);
      await sleep(500);
    }
    out.acts = acts(s);
    out.events = s.sent.map(item => item.press?.event ?? null);
    out.focus = await focusOf(s.page);
    out.card = await card(s.page);
  } catch (error) {
    s.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}
async function tabsRun(browser, device) {
  const touch = device === 'phone';
  const { ctx, close } = await context(browser, { touch });
  const shared = { sent: [], backs: 0 };
  const docs = DOCS.shapes.unsure;
  shared.serve = () => ({ status: 200, body: shared.backs ? docs.back : docs.left });
  shared.dates = item => {
    if (!item.bring_back) return { results: [{ id: item.id, outcome: 'refused', error: 'Synthetic.' }] };
    shared.backs += 1;
    return shared.backs === 1 ? { results: [{ id: item.id, outcome: 'brought_back' }] } : { results: [{ id: item.id, ...DOCS.not_left_out }] };
  };
  const one = await stage(ctx, touch ? [390, 844] : [1280, 800], shared);
  const two = await stage(ctx, touch ? [390, 844] : [1280, 800], shared);
  const out = { group: 'tabs', device, errors: [...one.errors, ...two.errors] };
  try {
    for (const tab of [one, two]) {
      await tab.page.goto(`${BASE}/#doc/${docs.left.id}`);
      await tab.page.waitForSelector(`${CARD} #needBack`, { timeout: 15000 });
    }
    for (const tab of [one, two]) {
      await tab.page.bringToFront();
      await tab.page.locator(`${CARD} #needBack`).scrollIntoViewIfNeeded();
      await tap(tab.page, touch, centre(await boxOf(tab.page, `${CARD} #needBack`)));
      await until(() => has(tab.page, `${CARD} #needSkip`), 8000);
      await sleep(300);
    }
    out.acts = shared.sent.map(item => (item.bring_back ? 'back' : 'other'));
    out.first = await card(one.page);
    out.second = await card(two.page);
    out.items = shared.sent;
  } catch (error) {
    out.errors.push(String(error && error.stack || error));
  } finally {
    await close();
  }
  return out;
}

async function main() {
  const groups = only('D820_GROUPS', ['midpress1', 'midpress2', 'visible', 'boxfixed', 'causes', 'clip', 'locales', 'cardacts', 'midpress3', 'lostmove', 'keys', 'tabs', 'placement']);
  const browser = await chromium.launch({ headless: true });
  try {
    // the fresh documents' order: midpress1, midpress2, visible, boxfixed, causes, clip, locales, cardacts, midpress3 (each
    // run its own)
    const take = (group, count, run) => (groups.includes(group) ? run() : (fresh += count, null));
    await take('midpress1', DOCS.midpress1.length, async () => { for (const run of DOCS.midpress1) console.log('RESULT', JSON.stringify(await midpress1(browser, run))); });
    await take('midpress2', 12, async () => {
      for (const mode of ['stale', 'fresh']) for (const delay of [0, 300, 1500]) for (const edit of ['retype', 'day digits']) console.log('RESULT', JSON.stringify(await midpress2(browser, mode, delay, edit)));
    });
    await take('visible', 8, async () => {
      for (const honour of [true, false]) for (const delay of [600, 1500]) for (const path_ of ['chips', 'day digits']) console.log('RESULT', JSON.stringify(await visible(browser, honour, delay, path_)));
    });
    const BOX_SIZES = [[320, 640, true, 24], [390, 844, true, 0], [1280, 800, false, 0]];
    await take('boxfixed', BOX_SIZES.length, async () => { for (const size of BOX_SIZES) console.log('RESULT', JSON.stringify(await boxFixed(browser, size))); });
    const CAUSE_RUNS = [['midnight', { ...DOCS.midpress1[0] }], ['unheard fill', {}], ['unreadable', {}], ['another date', {}],
      ['unreadable', { size: [320, 640, true, 24] }], ['unreadable', { size: [390, 844, true, 18] }]];
    await take('causes', CAUSE_RUNS.length, async () => { for (const [cause, run] of CAUSE_RUNS) console.log('RESULT', JSON.stringify(await causes(browser, cause, run))); });
    const CLIP_SIZES = [[320, 640, true, 24, 2], [640, 400, false, 0, 2], [390, 844, true, 0, 3], [1280, 800, false, 0, 1]];
    const VARIANTS = ['as written', 'uppercase by CSS', 'translated (marker ignored)'];
    await take('clip', CLIP_SIZES.length * VARIANTS.length, async () => {
      for (const size of CLIP_SIZES) for (const variant of VARIANTS) console.log('RESULT', JSON.stringify(await clip(browser, size, variant)));
    });
    await take('locales', 5, async () => { for (const locale of ['en-US', 'en-GB', 'es', 'ja', 'ar']) console.log('RESULT', JSON.stringify(await locales(browser, locale))); });
    await take('cardacts', 2, async () => {
      for (const translator of [false, true]) for (const act of ['skip', 'again']) console.log('RESULT', JSON.stringify(await cardActs(browser, act, translator)));
    });
    await take('midpress3', 2, async () => { for (const run of DOCS.midpress1.filter(r => !r.press.startsWith('keys'))) console.log('RESULT', JSON.stringify(await midpress3(browser, run))); });
    if (groups.includes('lostmove')) {
      for (const [size, lang] of [[[320, 740, 0], 'de'], [[320, 740, 24], 'de'], [[360, 740, 0], 'de'], [[360, 740, 24], 'de'],
        [[390, 844, 0], 'de'], [[390, 844, 24], 'de'], [[320, 740, 24], 'en']]) console.log('RESULT', JSON.stringify(await lostMove(browser, size, lang)));
    }
    if (groups.includes('keys')) {
      for (const device of ['desktop', 'phone']) for (const path_ of ['Enter held on Don\'t code it', 'Space held on Don\'t code it', 'Enter held on Bring it back', 'a screen reader\'s activation of Bring it back']) {
        console.log('RESULT', JSON.stringify(await keysRun(browser, device, path_)));
      }
    }
    if (groups.includes('tabs')) for (const device of ['desktop', 'phone']) console.log('RESULT', JSON.stringify(await tabsRun(browser, device)));
    if (groups.includes('placement')) {
      for (const font of only('D820_FONTS', [0, 16, 18])) {
        for (const touch of [true, false]) {
          const { ctx, close } = await context(browser, { touch, font });
          try {
            const sizes = only('D820_WIDTHS', WIDTHS).length === WIDTHS.length ? SIZES.filter(size => size[2] === touch)
              : SIZES.filter(size => size[2] === touch && process.env.D820_WIDTHS.split('|').includes(String(size[0])));
            await pool(sizes.flatMap(size => only('D820_SHAPES', SHAPES).map(shape => [size, shape])), 4, ([size, shape]) => placementRun(ctx, size, font, shape));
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
