'use strict';
// The bulk upload's page in real Chromium (tests/test_bulk_layout_browser.py runs it): the lead's D626 (A) - nothing but
// the person's own act changes the page - and his D629 rules (10) and (11), on the page D630 left: it uploads, shows each
// file's progress, offers Stop; a date the readings could not settle is given on the document's own page, in the card
// bulk.js draws there. The real page - the dev preview server's shell, app.js, billing.js, bulk.js and bulk.css - with
// the bulk routes answered here; the page's timers on Playwright's clock, so each 5 s read is asked at once.
//   LAYOUT (D626 (A), D629 (11)): after the person's own acts (the view opened, an upload of the longest names, refused
// the longest ways), every read the page can meet - its rows moving through their longest words, a batch going counted
// in its longest words, ended, a new one, the files that need a date counted, a read that fails, the server not reached,
// another practice, the page's own again - is checked: every control, row, card, place and the foot keeps its box (to
// half a pixel), nothing is drawn or taken away, the page does not scroll, and nothing is wider than the screen. At
// phone widths 320 to 430 (touch), 1280x800, and 1280x800 at 300% and 400% zoom (a desktop window of 427 and 320 CSS
// px).
//   IN SIGHT (D629 (10)): at 320x568, 390x844 and 1280x800, and on short screens - a phone sideways (844x390), 1280x800 at
// 200% (640x400) and 300% (427x267): REFUTE-9's R9-PAGE-2 - every sentence the page can write in each place - each act's
// outcome and failure, each read's news, each file's state, each going batch's counts, how many files need a date -
// written there is seen whole: no place scrolls within, clips or cuts its words; a place a read writes keeps its size;
// the act's outcome stays on the screen at every size, the news but on a screen 300 px tall or less, the count but on
// a screen short and narrow (each follows at the view's end there). An act's outcome is in sight where it is said: Upload pressed before the attestation,
// the batch's Stop refused by a busy server. The files not taken are named with why, first after the view's heading -
// in sight once chosen at 390x844 and 1280x800 (on a smaller or shorter screen the shell's bar, the heading and the foot
// fill the first screen) - and kept through the upload (R9-PAGE-1).
//   CARD (``card``: a document page's JSON, as the server serves a document waiting for a person's date): its "Needs your
// date" card at the same widths and zooms - nothing wider than the screen, each of its sentences seen whole in its
// place - and its acts' answers move nothing but the card's own words. HELD (``held``: the server's JSON of a file held
// for a paused reading - the page polls it - and of the same file once its reading resumed, with the server's sentence
// for a date given to a file that waits no more): a date typed in part in its card with the keyboard, the reading
// resumes, the page's poll reads it, the rest typed - the card, its element, the date typed and the focus stay, nothing
// moves, the date in the box and the date sent are the date typed, and a press meets the server's own answer (my attack's
// R8A-1: the card was taken away under the typing; REFUTE-9's R9-CARD-1: taken out and put back, the date field began
// again at its month, and the keys typed after the poll wrote another date - 12/01/2026 became 02/01/2026).
//   CARDSTILL (the lead's D643, D626's rule on the card): the held file's page holding its card, a date typed in part,
// then every read that is not the person's act - polls finding the reading resumed, the file coded elsewhere, held
// again, the server not answering, the reading resumed again, the file stopped in another tab; the tab's return finding
// the readings ended unsure; the rest of the date typed and Code it pressed, its answer not coming in time and its read;
// the tab's return answered by a new build - moves no box of the review heading or column (to half a pixel), never draws
// the card anew, keeps the typed date and the focus, and says what changed in the card's own place. At the layout
// sweep's sizes and at the widths where the heading's badge wrapped (REFUTE-10's R10-CARD-2: the card moved 27 px).
//   Repair 11 (the lead's D652; REFUTE-11): rule (1) - the held file's page draws no Stop, Resume or Retry beside its card,
// at its first draw, after its poll and at every CARDSTILL step (``acts``); CARDROUTE: Code it pressed, its answer slow,
// the person away to the documents list and back - the card drawn anew is out of use and says the act, a press on it
// sends nothing, the answer is said there, one act sent (R11-CARD-1). Rule (3) - CARRY, restated for the lead's D799: the
// box empty, Code it sends nothing and says to choose or type the date first; the suggestion picked, Code it refused as
// changed, the card drawn anew - its box holds the person's own pick, never the document's new suggestion, and the next
// press sends it (R11S-2). MINFONT: CARDSTILL, and the page's layout run, under a profile whose minimum font size is 16 or 18 px (the
// full Chromium build: the headless shell ignores the preference) - nothing moves (R11-CARD-2: rooms counted in em).
// GATEFOCUS: files chosen with the focus on the chooser while another batch runs - the focus on the chooser's heading,
// never the page's body (R11-PAGE-2). DROPZONE: the drop zone out of use looks as at rest under the pointer and a file
// drag; in use it lights up (R11-PAGE-4).
// Prints one 'RESULT <json>' line a run, then 'DONE'. Synthetic data only; nothing beyond 127.0.0.1.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { chromium } = require(process.env.CPT_VERIFY_PLAYWRIGHT || '/opt/meddoc-pro/node_modules/playwright');
const bulk = require(path.join(__dirname, '..', '..', 'studio', 'static', 'studio', 'bulk.js'));

const BASE = process.argv[2];
const CARD = process.argv[3] ? JSON.parse(fs.readFileSync(process.argv[3], 'utf8')) : null;
// every sentence the server can send of a file it refuses on its own (the module reads them from the server's code)
const REFUSALS = process.argv[4] ? JSON.parse(fs.readFileSync(process.argv[4], 'utf8')) : [];
// {held, reading, not_waiting}: a held file as the server serves it, the same file once its reading resumed, the sentence
const HELD = process.argv[5] ? JSON.parse(fs.readFileSync(process.argv[5], 'utf8')) : null;
// [width, height, touch, zoom]: phones, the desktop, the desktop at 300% and 400%
const LAYOUT = [[320, 568, true, 1], [360, 740, true, 1], [390, 844, true, 1], [430, 932, true, 1], [1280, 800, false, 1],
  [427, 267, false, 3], [320, 200, false, 4]];
const SIGHT = [[320, 568, true, 1], [390, 844, true, 1], [1280, 800, false, 1], [844, 390, true, 1], [640, 400, false, 2],
  [427, 267, false, 3]];
// the layout sweep's sizes, and the widths where the review heading's badge wrapped as the reading changed (R10-CARD-2)
const CARDSTILL = [...LAYOUT, [505, 800, false, 1], [720, 800, false, 1], [810, 800, false, 1], [1000, 800, false, 1],
  [1090, 800, false, 1]];
// repair 11: the card drawn anew across a route, the carried date, the focus past a chooser out of use, the drop zone
const CARDROUTE = [[1280, 800, false, 1], [390, 844, true, 1], [320, 568, true, 1]];
const CARRY = [[1280, 800, false, 1], [390, 844, true, 1]];
const GATEFOCUS = [[1280, 800, false, 1], [390, 844, true, 1], [427, 267, false, 3]];
const DROPZONE = [[1280, 800, false, 1], [427, 267, false, 3]];
// my attack on repair 11 (R11A-1): a card's answer landing while the person types in another document's card
const CARDAWAY = [[1280, 800, false, 1], [390, 844, true, 1]];
// PICKGEO (the lead's D809 (3); my attack on repair 16): the waiting card's geometry frozen on a pick - at each size,
// with no minimum font and under profiles of 16 and 18 px (Code it's room counted in em was outgrown there)
const PICKGEO = [[360, 740, true, 1], [390, 844, true, 1], [430, 932, true, 1], [1024, 768, false, 1], [1280, 800, false, 1]];
const PICKGEO_FONTS = [0, 16, 18];
// R11-CARD-2: Chrome's minimum font size (Settings > Appearance > Customize fonts), at the sizes REFUTE-11 found moving -
// at 16 px everywhere; at 18 px where its lines hold (a sentence needs one more line than its room at the phone widths:
// the card's news at 320 px, a file's longest refusal at 390 px - REFUTE-9's R9-PAGE-3 class, named in REPAIR-11.md)
const MINFONT = { 16: [[320, 568, true, 1], [390, 844, true, 1], [1090, 800, false, 1], [1280, 800, false, 1]],
  18: [[390, 844, true, 1], [1090, 800, false, 1], [1280, 800, false, 1]] };
const MINLAYOUT = { 16: [[390, 844, true, 1], [1280, 800, false, 1]], 18: [[1280, 800, false, 1]] };
const PROGRESS_ACTS = '[data-action="stop"], [data-action="resume"], [data-action="retry"]';
// a busy server's answer to a Stop (the finding's own)
const BUSY = 'The server is busy just now. Try again in a moment.';
const ID = n => `9d2c1f0e-0000-4000-8000-${String(n).padStart(12, '0')}`;
const BATCH = n => `b0000000-0000-4000-8000-${String(n).padStart(12, '0')}`;
const OTHER = 'fa000000-0000-4000-8000-0000000000ee';
// what is measured: every control, row, card, the places a read writes in, the foot
const SELECTOR = '#bulk button, #bulk input, #bulk select, #bulk a, #bulk li[data-entry], #bulk li[data-going], #bulk .card, '
  + '#bulk .bulk-foot, #bulk .bulk-state, #bulk .bulk-going-now, #bulk .bulk-news, #bulk .bulk-need, #bulk .bulk-status';
// the longest names a person's files can have: a scanner's, with no place to break; a title with spaces
const NAMES = ['SCAN_20261204_093015_GASTRO_CONSULT_NOTE_0002_FINAL_SIGNED_COPY.pdf',
  'Colonoscopy with biopsy and polypectomy follow up visit note for the third quarter review.pdf',
  'note-3.pdf', 'note-4.pdf', 'note-5.pdf'];
// the longest sentences the server can send: a file refused on its own (intake's longest), a Stop refused (the batch's
// own, a practice named at length), a practice's own long name
const KEY_OTHER = 'This upload key was already used for a different document. Reload the page and upload again.';
const PRACTICE = 'Synthetic Gastroenterology and Hepatology Associates of the Northern Valley';
const ROLE_ELSEWHERE = `Your role in ${PRACTICE} no longer lets you stop this file, so nothing more was done.`;
const WAITS = 'Nothing runs for this document: it waits for its date of service. Choose Don\'t code it on its page to end it.';
const ACCESS = 'This batch is in a practice where you are no longer a member, so it could not be stopped from here.';
const PAUSED = 'Reading dates is paused on this installation, so this date was not read again. Press Read again once reading resumes, or enter the date.';

function row(n, state, label, date = {}, more = {}) {
  return { id: ID(n), title: `Synthetic note ${n}`, state, state_label: label, service_date: null, service_date_corrected: null,
    insurance: 'medicare', created_at: '2026-12-04T09:00:00Z', mine: true,
    date: { source: null, quote: null, page: null, reads: [], reason: null, again: false, checking: false, found: [], suggested: null, ...date }, ...more };
}
const going = (n, reading, coding = 0, held = 0, extra = {}) => ({ batch: BATCH(n), since: `2026-12-04T0${n}:15:00Z`, files: reading + coding + held,
  reading, coding, held, total: reading + coding + held, ...extra });
const pdf = (name, n) => ({ name, mimeType: 'application/pdf', buffer: Buffer.from(`%PDF-1.4\n% synthetic note ${n}\n%%EOF\n`) });

// the sentences each place can hold - every one the page can write there, the longest of each shape
function sentences() {
  const late = what => bulk.ACTS.stop.late && `The server did not answer within ${bulk.ACT_MS / 1000} seconds, so ${what} is not known. It is read again: check it before you act again.`;
  const far = { batch: BATCH(9), since: '2026-12-04T09:15:00Z', reading: 150, coding: 49, held: 1, total: 200, workspace: OTHER, practice: PRACTICE };
  const longest = () => '28 Dec 2026, 12:59 AM AKST';  // a moment at its longest in a time zone on offer (DA-27)
  const named = `The batch${bulk.goingName(far, '', longest)}: `;
  const outcome = [
    ...['stop', 'show'].flatMap(kind => [bulk.ACTS[kind].none, bulk.ACTS[kind].offline, `${bulk.ACTS[kind].failed} ${ROLE_ELSEWHERE}`, late(bulk.ACTS[kind].late)]),
    bulk.summaryText(Array.from({ length: 200 }, () => ({ status: 'uploaded' })), false),
    bulk.summaryText([...Array.from({ length: 199 }, () => ({ status: 'uploaded' })), { status: 'not_uploaded' }], false),
    `${bulk.summaryText([...Array.from({ length: 199 }, () => ({ status: 'uploaded' })), { status: 'waiting' }], true)} ${bulk.DROP_WAIT}`,
    `${bulk.summaryText([...Array.from({ length: 199 }, () => ({ status: 'uploaded' })), { status: 'not_uploaded' }], false)} ${bulk.DROP_AFTER}`,
    `${bulk.STOPPING_TEXT} ${bulk.DROP_WAIT}`, bulk.NONE_CHOSEN, bulk.NOT_ATTESTED, bulk.OPEN_TEXT, bulk.OTHER_PRACTICE, bulk.OTHER_PRACTICE_BUSY,
    `Stopping the batch${bulk.goingName(far, '', longest)}…`, `Stopping ${NAMES[0]}…`,
    `${named}150 stopped; 49 stopping: a step already running finishes, nothing after it starts. 1 could not be stopped: ${ROLE_ELSEWHERE} ${ACCESS}`,
    `${named}${late(bulk.ACTS.stop.late)}`, `${NAMES[0]}: 1 could not be stopped: ${WAITS}`,
    `This batch: 1 stopped. 199 could not be stopped: ${PAUSED}`,
    // the owner's D636: more files chosen than a batch takes (now and the planned 50), the limit not known yet
    bulk.tooManyText(20), bulk.tooManyText(50), bulk.LIMIT_UNKNOWN,
    // repair 9 (R9-PAGE-1): the files not taken said when chosen, and again with the upload's end
    bulk.notTakenText(1000), `${bulk.summaryText(Array.from({ length: 20 }, () => ({ status: 'uploaded' })), false)} ${bulk.notTakenText(1000)}`,
    `${bulk.summaryText([...Array.from({ length: 19 }, () => ({ status: 'uploaded' })), { status: 'not_uploaded' }], false)} ${bulk.notTakenText(1000)}`,
  ];
  const news = [bulk.LIST_OFFLINE, bulk.LIST_FAILED, bulk.NEWS_OUTDATED, bulk.OTHER_PRACTICE, bulk.OTHER_PRACTICE_BUSY, bulk.GOING_NEW,
    bulk.RUNNING_TEXT, bulk.OWN_WAIT_TEXT];
  const labels = ['Reading the date of service', 'Questions for you', 'Ready for approval', 'Needs your review', 'Could not finish',
    'Date of service needed', 'Left out: not coded', 'Earlier review'];
  const rows = [...new Set(labels.flatMap(label => [
    bulk.entryWords({ id: ID(1) }, new Map([[ID(1), bulk.readRow(row(1, 'ready', label, { source: 'referee' }, { service_date: '2026-09-28' }))]])),
    bulk.entryWords({ id: ID(1) }, new Map([[ID(1), bulk.readRow(row(1, 'ready', label, { source: 'agreed' }, { service_date: '2026-09-28', service_date_corrected: '2026-12-28' }))]])),
    bulk.entryWords({ id: ID(1) }, new Map([[ID(1), bulk.readRow(row(1, 'needs_date', label))]])),
  ])), ...Object.values(bulk.WAITING_WORDS), bulk.GONE_TEXT, 'Uploaded: Already uploaded in this batch.', 'Uploading…',
  ...Object.values(bulk.STOP_WHY).map(why => `Not uploaded: ${why}`), `Not uploaded: ${bulk.EARLIER_WHY}`, `Not uploaded: ${KEY_OTHER}`,
  ...REFUSALS.map(words => `Not uploaded: ${words}`),
  'Not uploaded: one batch at a time: try again in about 59 minutes'];
  const counts = [bulk.goingCounts(going(1, 200, 200, 200)), bulk.goingCounts(going(1, 0, 0, 0)), bulk.goingCounts(going(1, 9, 0, 199))];
  const need = [bulk.needText(null), bulk.needText(0), bulk.needText(1), bulk.needText(1999)];
  return { outcome, news, rows, counts, need };
}

async function boxes(page, selector, absolute = false) {
  return page.evaluate(([sel, whole]) => {
    const out = {};
    let n = 0;
    for (const el of document.querySelectorAll(sel)) {
      const key = `k${n += 1}`;
      el.setAttribute('data-sweep', key);
      const r = el.getBoundingClientRect();
      out[key] = { what: `${el.tagName}${el.getAttribute('data-bulk') ? `[${el.getAttribute('data-bulk')}]` : ''}${el.id ? `#${el.id}` : ''}${el.className && typeof el.className === 'string' ? `.${el.className.split(' ')[0]}` : ''}`,
        box: [r.x, r.y + (whole ? window.scrollY : 0), r.width, r.height].map(v => Math.round(v * 2) / 2) };
    }
    return { boxes: out, scrollY: window.scrollY, whole };
  }, [selector, absolute]);
}

// what changed since ``before``, and what is wider than the screen or holds more words than it shows
async function changes(page, before, selector) {
  return page.evaluate(([sel, was]) => {
    const out = [];
    const seen = new Set();
    for (const el of document.querySelectorAll(sel)) {
      const key = el.getAttribute('data-sweep');
      const what = `${el.tagName}${el.getAttribute('data-bulk') ? `[${el.getAttribute('data-bulk')}]` : ''}${el.id ? `#${el.id}` : ''}${typeof el.className === 'string' && el.className ? `.${el.className.split(' ')[0]}` : ''}`;
      if (!key || !was.boxes[key]) { out.push(`${what} drawn by the read`); continue; }
      seen.add(key);
      const r = el.getBoundingClientRect();
      const box = [r.x, r.y + (was.whole ? window.scrollY : 0), r.width, r.height].map(v => Math.round(v * 2) / 2);
      if (box.some((v, i) => Math.abs(v - was.boxes[key].box[i]) > 0.5)) out.push(`${what} moved: [${was.boxes[key].box}] -> [${box}]`);
    }
    for (const key of Object.keys(was.boxes)) if (!seen.has(key)) out.push(`${was.boxes[key].what} taken away by the read`);
    if (!was.whole && window.scrollY !== was.scrollY) out.push(`the page scrolled: ${was.scrollY} -> ${window.scrollY}`);
    return out;
  }, [selector, before]);
}

async function wide(page, scope) {
  return page.evaluate(sel => {
    const out = [];
    const width = document.documentElement.clientWidth;
    if (document.documentElement.scrollWidth > width + 1) out.push(`the page is ${document.documentElement.scrollWidth} px wide on a screen of ${width}`);
    for (const el of document.querySelectorAll(`${sel}, ${sel} *`)) {
      const r = el.getBoundingClientRect();
      if (r.width && r.right > width + 1) out.push(`${el.tagName}${el.id ? `#${el.id}` : ''}${typeof el.className === 'string' && el.className ? `.${el.className.split(' ')[0]}` : ''} ends at ${Math.round(r.right)} of ${width}`);
      const style = getComputedStyle(el);
      if (style.textOverflow === 'ellipsis' && el.scrollWidth > el.clientWidth) out.push(`${el.tagName}.${el.className}: words cut short`);
    }
    return [...new Set(out)].slice(0, 12);
  }, scope);
}

// a place that holds ``words``: seen whole (nothing scrolled within, clipped or cut); ``keep``: its size unchanged
async function holds(page, selector, list, keep) {
  return page.evaluate(([sel, all, same]) => {
    const out = [];
    const el = document.querySelector(sel);
    if (!el) return [`${sel}: not drawn`];
    const was = el.textContent;
    const size = el.getBoundingClientRect();
    for (const words of all) {
      el.textContent = words;
      const r = el.getBoundingClientRect();
      // a place of the status place that stays on the screen: itself sticky, or inside a sticky part of it (R9-PAGE-2)
      const foot = el.closest('.bulk-foot');
      let stays = false;
      for (let node = el; foot && node && !stays; node = node === foot ? null : node.parentElement) {
        const style = getComputedStyle(node);
        stays = style.position === 'sticky' && style.display !== 'contents';
      }
      const cut = el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1;
      if (cut) out.push(`${sel} cuts ${JSON.stringify(words.slice(0, 60))}: ${el.scrollHeight}/${el.clientHeight}`);
      if (same && Math.abs(r.height - size.height) > 0.5) out.push(`${sel} changes size (${size.height} -> ${r.height}) for ${JSON.stringify(words.slice(0, 60))}`);
      if (r.right > document.documentElement.clientWidth + 1) out.push(`${sel} ends off the screen for ${JSON.stringify(words.slice(0, 60))}`);
      if (stays && (r.top < -0.5 || r.bottom > window.innerHeight + 0.5)) out.push(`${sel} leaves the screen (${Math.round(r.top)}..${Math.round(r.bottom)} of ${window.innerHeight}) for ${JSON.stringify(words.slice(0, 60))}`);
    }
    el.textContent = was;
    return out;
  }, [selector, list, keep]);
}

// The status place says ``words`` (an act's outcome), and where: on the screen, seen there - nothing over it
async function statusSeen(page, words) {
  try {
    await page.waitForFunction(said => document.querySelector('#bulkStatus')?.textContent === said, words, { timeout: 20000 });
  } catch {
    return { said: await page.evaluate(() => document.querySelector('#bulkStatus')?.textContent ?? null), inView: false };
  }
  return page.evaluate(said => {
    const el = document.querySelector('#bulkStatus');
    const r = el.getBoundingClientRect();
    const top = document.elementFromPoint(r.left + r.width / 2, r.top + Math.min(r.height, 20) / 2);
    return { said, inView: r.top >= -0.5 && r.bottom <= window.innerHeight + 0.5 && Boolean(top && el.contains(top)), at: [Math.round(r.top), Math.round(r.bottom), window.innerHeight] };
  }, words);
}

// The files not taken as the page names them, and whether each is on the screen
async function missingSeen(page) {
  return page.evaluate(() => {
    const items = [...document.querySelectorAll('#bulkMissing li')];
    return { names: items.map(li => li.textContent), inView: items.length > 0 && items.every(li => {
      const r = li.getBoundingClientRect();
      const top = document.elementFromPoint(r.left + 4, r.top + Math.min(r.height, 10) / 2);
      return r.top >= -0.5 && r.bottom <= window.innerHeight + 0.5 && Boolean(top && li.contains(top));
    }) };
  });
}

async function context(browser, [width, height, touch, zoom]) {
  return browser.newContext({ viewport: { width, height }, isMobile: touch, hasTouch: touch, deviceScaleFactor: touch ? 3 : zoom });
}

// R11-CARD-2: a context of the full Chromium build whose profile holds a minimum font size (the preference Settings >
// Customize fonts writes; the headless shell ignores it) - its own profile folder, removed with it. A profile under the
// system's temporary folder: Chrome's singleton socket path must stay under 108 bytes
async function profiled([width, height, touch, zoom], minimum) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'r11-'));
  fs.mkdirSync(path.join(dir, 'Default'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'Default', 'Preferences'), JSON.stringify({ webkit: { webprefs: { minimum_font_size: minimum } } }));
  const ctx = await chromium.launchPersistentContext(dir, { channel: 'chromium', headless: true, viewport: { width, height },
    isMobile: touch, hasTouch: touch, deviceScaleFactor: touch ? 3 : zoom });
  const close = ctx.close.bind(ctx);
  ctx.close = async () => { await close(); fs.rmSync(dir, { recursive: true, force: true }); };
  return ctx;
}

// the page's own acts beside the card (the lead's D652 (1): none)
const acts = page => page.evaluate(sel => [...document.querySelectorAll(sel)].map(el => el.getAttribute('data-action')), PROGRESS_ACTS);

// the page, its routes answered as the server answers them, the state ``S`` changed by each step (``minimum``: a minimum
// font size's profile, R11-CARD-2)
async function bulkPage(browser, viewport, minimum = 0) {
  const ctx = minimum ? await profiled(viewport, minimum) : await context(browser, viewport);
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  const S = { batch: [], going: [going(1, 2)], running: null, need: 0, practice: null, fail: '', uploads: 0, reads: 0, home: null };
  await page.clock.install();
  await page.route(u => new URL(u).pathname === '/api/bulk', async route => {
    const url = new URL(route.request().url());
    if (url.searchParams.get('batch')) {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ documents: S.batch, needs_date: 0, limit: 20,
        batch: url.searchParams.get('batch'), workspace: url.searchParams.get('workspace') || S.home, going: [] }) });
    }
    S.reads += 1;
    if (S.fail === 'offline') return route.abort('internetdisconnected');
    if (S.fail === 'failed') return route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ error: 'Service unavailable.' }) });
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ documents: [], needs_date: S.need,
      limit: 20, batch: null, workspace: S.practice || S.home, going: S.going, running: S.running }) });
  });
  await page.route(u => new URL(u).pathname === '/api/encounters', async route => {
    if (route.request().method() !== 'POST') return route.continue();
    S.uploads += 1;
    const answer = {
      2: [409, { error: 'This file is already among this practice\'s documents (uploaded earlier), so it was not uploaded again.', details: { bulk: 'uploaded_earlier', document: ID(99) } }],
      3: [409, { error: KEY_OTHER }],
      4: [409, { error: 'Uploads are paused: what is available is below the price of one document. Ask one of your practice\'s owners to add funds.', details: { billing: 'funds' } }],
    }[S.uploads] || [201, { id: ID(100 + S.uploads) }];
    return route.fulfill({ status: answer[0], contentType: 'application/json', body: JSON.stringify(answer[1]) });
  });
  await page.goto(`${BASE}/#bulk`);
  S.home = await page.evaluate(async () => (await (await fetch('/api/session')).json()).workspace.id);
  await page.waitForSelector('#bulkFiles:not([disabled])', { timeout: 20000 });  // the view opened: its own read drawn
  return { ctx, page, errors, S };
}

async function layout(browser, viewport, minimum = 0) {
  const { ctx, page, errors, S } = await bulkPage(browser, viewport, minimum);
  const result = { run: minimum ? 'minlayout' : 'layout', viewport: `${viewport[0]}x${viewport[1]}x${viewport[3]}`, minimum, steps: [], errors };
  try {
    const step = async (name, change, act) => {
      const before = await boxes(page, SELECTOR);
      const reads = S.reads;
      change();
      if (act) await act(); else await page.clock.runFor(5000);  // a 5 s read
      for (let i = 0; i < 100 && S.reads === reads; i += 1) await page.waitForTimeout(20);
      await page.waitForTimeout(150);
      result.steps.push({ step: name, changes: await changes(page, before, SELECTOR), wide: await wide(page, '#bulk') });
    };
    // the person's act: an upload of the longest names, refused the longest ways - measured from its own first draw
    await page.setInputFiles('#bulkFiles', NAMES.map(pdf));
    await page.check('#bulkAttest');
    await page.click('[data-bulk="upload"]');
    await page.waitForTimeout(150);
    await step('the upload\'s progress and end', () => {}, async () => {
      for (let i = 0; i < 40 && S.uploads < 4; i += 1) await page.clock.runFor(1100);
      await page.waitForSelector('[data-bulk="clear"]:not([disabled])', { timeout: 20000 });
    });
    S.batch = [row(101, 'reading_date', 'Reading the date of service')];
    await step('its batch\'s row read', () => {});
    await step('its row given a date by a third reading', () => { S.batch = [row(101, 'awaiting_answer', 'Questions for you', { source: 'referee' }, { service_date: '2026-09-28' })]; });
    await step('its row corrected on the document', () => { S.batch = [row(101, 'ready', 'Ready for approval', { source: 'agreed' }, { service_date: '2026-09-28', service_date_corrected: '2026-12-28' })]; });
    await step('its row waiting for a person\'s date', () => { S.batch = [row(101, 'needs_date', 'Date of service needed', { reason: 'unsure' })]; });
    await step('its document gone', () => { S.batch = []; });
    await step('a batch going counted in its longest words', () => { S.going = [going(1, 200, 200, 200)]; });
    await step('a drawn batch going ended (its words, its Stop out of use)', () => { S.going = []; });
    await step('a new batch going', () => { S.going = [going(2, 3, 0, 0, { workspace: OTHER, practice: PRACTICE })]; });
    // the owner's D636: a batch of the person's still read or coded - uploading out of use, the one fixed sentence said -
    // and finished: in use again, the sentence gone
    await step('a batch of the person\'s still read or coded', () => { S.running = going(2, 3, 0, 0, { workspace: OTHER, practice: PRACTICE }); });
    await step('the person\'s batch finished', () => { S.running = null; S.going = []; });
    await step('the files that need a date counted', () => { S.need = 1; });
    await step('many files that need a date', () => { S.need = 1999; });
    await step('a read that fails', () => { S.fail = 'failed'; });
    await step('the server not reached', () => { S.fail = 'offline'; });
    await step('another practice', () => { S.fail = ''; S.practice = OTHER; });
    await step('the page\'s own practice again', () => { S.practice = null; });
  } catch (error) {
    errors.push(String(error && error.stack || error));
  } finally {
    await ctx.close();
  }
  return result;
}

async function sight(browser, viewport) {
  const { ctx, page, errors, S } = await bulkPage(browser, viewport);
  const result = { run: 'sight', viewport: `${viewport[0]}x${viewport[1]}x${viewport[3]}`, wrong: [], errors };
  try {
    // the drop zone inside its card, inset on both sides (R10-PAGE-7: it ran 13-19 px past the card's right edge)
    result.zone = await page.evaluate(() => {
      const zone = document.querySelector('.bulk-drop');
      const card = zone?.closest('.card');
      if (!zone || !card) return null;
      const [z, c] = [zone.getBoundingClientRect(), card.getBoundingClientRect()];
      return { left: Math.round((z.left - c.left) * 2) / 2, right: Math.round((c.right - z.right) * 2) / 2 };
    });
    // the batch's Stop answered by a busy server (R9-PAGE-2)
    await page.route(u => new URL(u).pathname === '/api/bulk/dates', route => route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ error: BUSY }) }));
    // a batch on the page and a batch going drawn: each place there to hold its words - the files chosen with two the
    // batch does not take, named with why (R9-PAGE-1)
    await page.setInputFiles('#bulkFiles', [pdf(NAMES[0], 0), { name: 'visit-4.docx', mimeType: 'application/octet-stream', buffer: Buffer.from('PK synthetic') },
      { name: 'visit-5.pdf', mimeType: 'application/pdf', buffer: Buffer.alloc(0) }]);
    result.missing = await missingSeen(page);
    await page.click('[data-bulk="upload"]');  // before the attestation: said, in sight (R9-PAGE-2)
    result.unattested = await statusSeen(page, bulk.NOT_ATTESTED);
    await page.check('#bulkAttest');
    await page.click('[data-bulk="upload"]');
    for (let i = 0; i < 20 && S.uploads < 1; i += 1) await page.clock.runFor(1100);
    await page.waitForSelector('[data-bulk="clear"]:not([disabled])', { timeout: 20000 });
    result.kept = (await missingSeen(page)).names;
    result.uploaded = await page.evaluate(() => document.querySelector('#bulkStatus')?.textContent);
    await page.click('[data-bulk="stopreads"]');  // the batch's Stop, the server busy: its refusal said in sight
    result.stopRefused = await statusSeen(page, `This batch: ${bulk.ACTS.stop.failed} ${BUSY}`);
    await page.waitForSelector('[data-bulk="show"]:not([disabled])', { timeout: 20000 });
    S.going = [going(1, 2), going(2, 1)];
    await page.click('[data-bulk="show"]');  // the person's act draws the batches going
    await page.waitForSelector('[data-going-words]', { timeout: 20000 });
    await page.waitForSelector('[data-bulk="show"]:not([disabled])', { timeout: 20000 });
    const said = sentences();
    result.wrong.push(...await holds(page, '#bulkStatus', said.outcome, false));
    result.wrong.push(...await holds(page, '#bulkNews', said.news, true));
    result.wrong.push(...await holds(page, '[data-words="0"]', said.rows, true));
    result.wrong.push(...await holds(page, '[data-going-words]', said.counts, true));
    result.wrong.push(...await holds(page, '#bulkNeed', said.need, true));
    result.checked = Object.values(said).reduce((n, list) => n + list.length, 0);
  } catch (error) {
    errors.push(String(error && error.stack || error));
  } finally {
    await ctx.close();
  }
  return result;
}

// the document's own page with ``doc`` (the server's JSON of a document waiting for a person's date), its card; its
// acts answered refused with the server's longest sentence, so the card stays and says it
async function card(browser, viewport, doc) {
  const ctx = await context(browser, viewport);
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  const result = { run: 'card', viewport: `${viewport[0]}x${viewport[1]}x${viewport[3]}`, wrong: [], errors };
  const reads = { doc: 0, dates: 0 };
  await page.route(u => new URL(u).pathname === `/api/encounters/${doc.id}`, route => {
    reads.doc += 1;
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(doc) });
  });
  await page.route(u => new URL(u).pathname === '/api/bulk/dates', route => {
    reads.dates += 1;
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ results: [{ id: doc.id, outcome: 'refused', error: PAUSED }] }) });
  });
  try {
    await page.goto(`${BASE}/#doc/${doc.id}`);
    await page.waitForSelector('[data-date-card] #needDate', { timeout: 20000 });
    result.wrong.push(...await wide(page, '[data-date-card]'));
    const sel = '[data-date-card], [data-date-card] button, [data-date-card] input, .review-column > *';
    const before = await boxes(page, sel, true);
    // a reading's date picked, then Code it pressed: refused, the card's own words alone change (its status place grows;
    // what is below it on the page - the activity - moves with it, by the person's own act)
    await page.click('[data-date-card] [data-card="pick"]');
    await page.click('[data-date-card] [data-card="code"]');
    await page.waitForFunction(() => document.querySelector('#needStatus')?.textContent.length > 20, null, { timeout: 20000 });
    await page.waitForTimeout(150);
    const moved = (await changes(page, before, sel)).filter(words => !/#needStatus|bulk-card|SECTION|activity-log|DETAILS/.test(words));
    if (moved.length) result.wrong.push(...moved.map(words => `the card's act moved: ${words}`));
    const said = [...Object.values(bulk.REASONS), bulk.CARD_DATE_TEXT, bulk.CARD_DATE_ONLY, bulk.CARD_DATE_OWN, PAUSED, ...['code', 'skip', 'again'].flatMap(kind => [bulk.ACTS[kind].sending,
      bulk.ACTS[kind].offline, `${bulk.ACTS[kind].failed} ${ROLE_ELSEWHERE}`])];
    result.wrong.push(...await holds(page, '#needStatus', said, false));
    result.wrong.push(...await wide(page, '[data-date-card]'));
    result.reads = reads;
    result.checked = said.length;
    if (HELD) result.held = await held(ctx, errors);
  } catch (error) {
    errors.push(String(error && error.stack || error));
  } finally {
    await ctx.close();
  }
  return result;
}

// HELD: the held file's page, its clock Playwright's; a date typed in part (month and day) in its card, the focus in the box;
// its reading resumes and the page's poll reads it as being read - what changed of the card, whether its element and the
// focus stayed; then the date completed and Code it pressed: the server's own answer, said in the card. The page's own
// acts beside the card, at its first draw and after the poll (``acts``: the lead's D652 (1) - none; my attack's R9A-1
// pressed the page's own Stop there, which drew the card anew at every read)
async function held(ctx, errors) {
  const page = await ctx.newPage();
  page.on('pageerror', error => errors.push(String(error)));
  let resumed = false;
  const read = { after: 0 };
  const sent = [];
  await page.clock.install();
  await page.route(u => new URL(u).pathname === `/api/encounters/${HELD.held.id}`, route => {
    if (resumed) read.after += 1;
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(resumed ? HELD.reading : HELD.held) });
  });
  await page.route(u => new URL(u).pathname === '/api/bulk/dates', route => {
    sent.push(JSON.parse(route.request().postData()).items);
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ results: [{ id: HELD.held.id, outcome: 'refused', error: HELD.not_waiting }] }) });
  });
  const out = { kept: false, focus: null, moved: [], said: false, sent };
  try {
    await page.goto(`${BASE}/#doc/${HELD.held.id}`);
    await page.waitForSelector('[data-date-card] #needDate', { timeout: 20000 });
    out.acts = await acts(page);
    await page.focus('#needDate');
    await page.keyboard.type('1');  // the month's first digit: the person goes on typing across the poll (R9-CARD-1)
    await page.evaluate(() => { document.querySelector('#needDate').dataset.typed = 'mine'; });
    const sel = '[data-date-card], [data-date-card] button, [data-date-card] input';
    const before = await boxes(page, sel);
    resumed = true;
    for (let i = 0; i < 40 && read.after < 1; i += 1) await page.clock.runFor(1000);
    await page.waitForTimeout(300);
    out.reads = read.after;
    out.moved = await changes(page, before, sel);
    out.acts = [...out.acts, ...await acts(page)];
    Object.assign(out, await page.evaluate(() => ({ kept: document.querySelector('#needDate')?.dataset.typed === 'mine',
      focus: document.activeElement?.id || document.activeElement?.tagName || null,
      state: document.querySelector('.bulk-card')?.isConnected === true })));
    await page.keyboard.type('2012026');  // 12/01/2026, the rest of it: typed after the poll, never page.fill
    out.value = bulk.boxDay(await page.evaluate(() => document.querySelector('#needDate').value));  // the date the box holds (D809 (2))
    await page.click('#needCode');
    await page.waitForFunction(words => document.querySelector('#needStatus')?.textContent === words, HELD.not_waiting, { timeout: 20000 });
    out.said = true;
  } catch (error) {
    errors.push(String(error && error.stack || error));
  } finally {
    await page.close();
  }
  return out;
}

// CARDSTILL: see the header. Each step's read is the page's own (a poll) or the tab's return (visibilitychange).
// ``minimum``: a minimum font size's profile (R11-CARD-2: MINFONT)
async function cardStill(browser, viewport, minimum = 0) {
  const ctx = minimum ? await profiled(viewport, minimum) : await context(browser, viewport);
  const page = ctx.pages()[0] || await ctx.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  const result = { run: minimum ? 'minfont' : 'cardstill', viewport: `${viewport[0]}x${viewport[1]}x${viewport[3]}`, minimum, steps: [], errors };
  const id = HELD.held.id;
  let answer = { status: 200, body: HELD.held };
  let gets = 0;
  const sent = [];
  await page.clock.install();
  await page.route(u => new URL(u).pathname === `/api/encounters/${id}`, route => {
    gets += 1;
    return route.fulfill({ status: answer.status, contentType: 'application/json', body: JSON.stringify(answer.body) });
  });
  await page.route(u => new URL(u).pathname === '/api/bulk/dates', route => { sent.push(JSON.parse(route.request().postData()).items); });
  const sel = '#reviewHead, #reviewHead *, #reviewColumn > *, [data-date-card] *';
  const seen = () => page.evaluate(() => ({ same: document.querySelector('[data-date-card]')?.dataset.still === 'drawn',
    focus: document.activeElement?.id || document.activeElement?.tagName || null, scrollY: window.scrollY,
    news: document.querySelector('#needNews')?.textContent ?? null, status: document.querySelector('#needStatus')?.textContent ?? null,
    notice: document.querySelector('#updateNotice')?.hidden ?? null, toast: document.querySelector('#toast')?.classList.contains('visible') ?? null }));
  try {
    await page.goto(`${BASE}/#doc/${id}`);
    await page.waitForSelector('[data-date-card] #needDate', { timeout: 20000 });
    await page.focus('#needDate');
    await page.keyboard.type('1');  // the month's first digit: the person goes on typing across every read
    await page.evaluate(() => { document.querySelector('[data-date-card]').dataset.still = 'drawn'; });
    let before = await boxes(page, sel, true);
    let scrolled = (await seen()).scrollY;
    const step = async (name, next, how = 'poll') => {
      answer = next;
      const count = gets;
      if (how === 'return') await page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
      else for (let i = 0; i < 90 && gets === count; i += 1) await page.clock.runFor(1000);
      for (let i = 0; i < 50 && gets === count; i += 1) await page.waitForTimeout(20);
      await page.waitForTimeout(200);
      const now = await seen();
      result.steps.push({ step: name, read: gets > count, changes: await changes(page, before, sel), ...now,
        scrolled: now.scrollY !== scrolled, acts: await acts(page) });
    };
    await step('the reading resumed', { status: 200, body: HELD.reading });
    await step('coded elsewhere', { status: 200, body: HELD.coded });
    await step('held again', { status: 200, body: HELD.held });
    await step('the server not answering', { status: 503, body: { error: 'Service unavailable.' } });
    await step('held still', { status: 200, body: HELD.held });
    await step('not available', { status: 404, body: { error: 'Not found.' } });  // gone, or access ended (R10A-1)
    await step('the reading resumed again', { status: 200, body: HELD.reading });
    await step('stopped in another tab', { status: 200, body: HELD.stopped });  // not busy: the page polls no more
    await step('the tab back, the server not answering', { status: 503, body: { error: 'Service unavailable.' } }, 'return');
    await step('the tab back, the readings ended unsure', { status: 200, body: HELD.unsure }, 'return');
    // the rest of the date typed after every read, then Code it - the person's act; its answer never comes
    await page.keyboard.type('2012026');
    result.typed = bulk.boxDay(await page.evaluate(() => document.querySelector('#needDate')?.value ?? null));
    await page.click('#needCode');
    await page.waitForTimeout(200);
    const pressed = await boxes(page, sel, true);
    const count = gets;
    await page.clock.runFor(46000);  // 45 s and no answer: the late words, then the document read as a poll reads it
    for (let i = 0; i < 50 && gets === count; i += 1) await page.waitForTimeout(20);
    await page.waitForTimeout(200);
    result.late = { read: gets > count, changes: await changes(page, pressed, sel), sent, ...(await seen()) };
    [before, scrolled] = [await boxes(page, sel, true), (await seen()).scrollY];  // as the person's own press left it
    await step('the tab back, a new build', { status: 409, body: { error: 'CPT Studio was updated. Reload this page to continue.',
      error_code: 'client_outdated' } }, 'return');
  } catch (error) {
    errors.push(String(error && error.stack || error));
  } finally {
    await ctx.close();
  }
  return result;
}

// CARDROUTE (rule (1), R11-CARD-1): the held file's page, the whole date typed, Code it pressed and its answer held; the
// person away to the documents list and back: the card drawn anew - every control out of use, the act's words; a press on
// it sends nothing; the answer released (refused: the file waits no more) is said in that card, its controls in use again
async function cardRoute(browser, viewport) {
  const ctx = await context(browser, viewport);
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  const result = { run: 'cardroute', viewport: `${viewport[0]}x${viewport[1]}x${viewport[3]}`, errors };
  const id = HELD.held.id;
  const sent = [];
  let release = null;
  const gate = new Promise(resolve => { release = resolve; });
  await page.route(u => new URL(u).pathname === `/api/encounters/${id}`, route => route.fulfill({ status: 200,
    contentType: 'application/json', body: JSON.stringify(HELD.held) }));
  await page.route(u => new URL(u).pathname === '/api/bulk/dates', async route => {
    sent.push(JSON.parse(route.request().postData()).items);
    await gate;
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ results: [{ id, outcome: 'refused', error: HELD.not_waiting }] }) });
  });
  const card = () => page.evaluate(() => {
    const el = document.querySelector('[data-date-card]');
    const controls = el ? [...el.querySelectorAll('button, input')] : [];
    return { drawn: Boolean(el), off: controls.length > 0 && controls.every(c => c.disabled), on: controls.length > 0 && controls.every(c => !c.disabled),
      status: el?.querySelector('#needStatus')?.textContent ?? null, mark: el?.dataset.route ?? null };
  });
  try {
    await page.goto(`${BASE}/#doc/${id}`);
    await page.waitForSelector('[data-date-card] #needDate', { timeout: 20000 });
    await page.focus('#needDate');
    await page.keyboard.type('12012026');
    await page.evaluate(() => { document.querySelector('[data-date-card]').dataset.route = 'before'; });
    await page.click('#needCode');
    await page.waitForFunction(words => document.querySelector('#needStatus')?.textContent === words, bulk.ACTS.code.sending, { timeout: 20000 });
    result.pressed = await card();
    await page.evaluate(() => { window.location.hash = '#documents'; });
    await page.waitForFunction(() => !document.querySelector('[data-date-card]'), null, { timeout: 20000 });
    await page.evaluate(innerId => { window.location.hash = `#doc/${innerId}`; }, id);
    await page.waitForSelector('[data-date-card] #needDate', { timeout: 20000 });
    await page.waitForTimeout(300);
    result.back = { ...(await card()), acts: await acts(page) };
    await page.evaluate(() => document.querySelector('#needSkip')?.click());  // a press on a control out of use
    await page.waitForTimeout(300);
    result.sentBefore = sent.length;
    release();
    await page.waitForFunction(words => document.querySelector('#needStatus')?.textContent === words, HELD.not_waiting, { timeout: 20000 });
    await page.waitForTimeout(200);
    result.answered = await card();
    result.sent = sent;
  } catch (error) {
    errors.push(String(error && error.stack || error));
  } finally {
    await ctx.close();
  }
  return result;
}

// CARDAWAY (my attack on repair 11, R11A-1): Code it pressed on the held file's card (the whole date typed), its answer
// held; the person opens another waiting document (HELD.other, as served) and types the month's first digit in its card;
// the first card's answer lands - refused as changed, so its read would be forced (R10A-3: drawn whatever the page drew
// last) - the page shows the other document: nothing is read or drawn under the typing - its card's element, the digit
// typed and the focus stay, and the keys after it complete the date typed there
async function cardAway(browser, viewport) {
  const ctx = await context(browser, viewport);
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  const result = { run: 'cardaway', viewport: `${viewport[0]}x${viewport[1]}x${viewport[3]}`, errors };
  const [id, other] = [HELD.held.id, HELD.other.id];
  const sent = [];
  let release = null;
  const gate = new Promise(resolve => { release = resolve; });
  const reads = { [id]: 0, [other]: 0 };
  for (const [doc, body] of [[id, HELD.held], [other, HELD.other]]) {
    await page.route(u => new URL(u).pathname === `/api/encounters/${doc}`, route => {
      reads[doc] += 1;
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
    });
  }
  await page.route(u => new URL(u).pathname === '/api/bulk/dates', async route => {
    sent.push(JSON.parse(route.request().postData()).items);
    await gate;
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ results: [{ id, outcome: 'refused', reason: 'changed', error: HELD.changed }] }) });
  });
  try {
    await page.goto(`${BASE}/#doc/${id}`);
    await page.waitForSelector('[data-date-card] #needDate', { timeout: 20000 });
    await page.focus('#needDate');
    await page.keyboard.type('12012026');
    await page.click('#needCode');
    await page.waitForFunction(words => document.querySelector('#needStatus')?.textContent === words, bulk.ACTS.code.sending, { timeout: 20000 });
    await page.evaluate(innerId => { window.location.hash = `#doc/${innerId}`; }, other);
    await page.waitForSelector(`[data-date-card="${other}"] #needDate`, { timeout: 20000 });
    await page.focus('#needDate');
    await page.keyboard.type('1');  // the month's first digit
    await page.evaluate(() => { document.querySelector('[data-date-card]').dataset.away = 'drawn'; });
    const before = reads[other];
    release();
    await page.waitForTimeout(1500);  // the answer, and any read it asks
    result.after = await page.evaluate(() => ({ same: document.querySelector('[data-date-card]')?.dataset.away === 'drawn',
      focus: document.activeElement?.id || document.activeElement?.tagName || null }));
    result.reread = reads[other] - before;
    await page.keyboard.type('1152026');  // 11/15/2026, the rest of it
    result.value = bulk.boxDay(await page.evaluate(() => document.querySelector('#needDate').value));
    result.sent = sent;
  } catch (error) {
    errors.push(String(error && error.stack || error));
  } finally {
    await ctx.close();
  }
  return result;
}

// CARRY (rule (3), R11S-2; restated for the lead's D799 and D809): the waiting file (HELD.unsure_old), nothing typed - its
// box empty, Code it sends nothing, says to choose or type the date first and puts the focus in the box; the readings'
// suggestion picked, Code it refused as changed (another tab's Read again ended with another suggestion: HELD.unsure); the
// card drawn anew as the document stands - its box empty: never the new suggestion, nor a pick of the read it no longer
// shows - and Code it then sends nothing. And typed: the date typed, Code it refused as changed, the card drawn anew holds
// it as its first chip, "Your date", its box empty; one press puts it back - said, and named on Code it - and the next
// press sends it (D809 (1))
async function carry(browser, viewport) {
  const ctx = await context(browser, viewport);
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  const result = { run: 'carry', viewport: `${viewport[0]}x${viewport[1]}x${viewport[3]}`, errors };
  const id = HELD.unsure_old.id;
  let sent = [];
  await page.route(u => new URL(u).pathname === `/api/encounters/${id}`, route => route.fulfill({ status: 200,
    contentType: 'application/json', body: JSON.stringify(sent.length ? HELD.unsure : HELD.unsure_old) }));
  await page.route(u => new URL(u).pathname === '/api/bulk/dates', route => {
    sent.push(JSON.parse(route.request().postData()).items);
    const answer = sent.length === 1 ? { id, outcome: 'refused', reason: 'changed', error: HELD.changed } : { id, outcome: 'refused', error: HELD.not_waiting };
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ results: [answer] }) });
  });
  const box = () => page.evaluate(() => document.querySelector('#needDate').value);
  const shown = () => page.evaluate(() => ({ box: document.querySelector('#needDate').value,
    own: document.querySelector('[data-date-card] [data-chosen="own"]')?.getAttribute('data-date') ?? null,
    said: document.querySelector('#needSaid')?.textContent ?? null, code: document.querySelector('#needCode')?.textContent ?? null }));
  try {
    await page.goto(`${BASE}/#doc/${id}`);
    await page.waitForSelector('[data-date-card] #needDate', { timeout: 20000 });
    result.first = await box();
    await page.click('#needCode');  // the box empty: nothing is sent (D799)
    await page.waitForFunction(words => document.querySelector('#needStatus')?.textContent === words, bulk.CARD_DATE_TEXT, { timeout: 20000 });
    result.empty = { sent: sent.length, focus: await page.evaluate(() => document.activeElement?.id || null) };
    await page.click('[data-date-card] [data-card="pick"]');  // the suggestion: the first of the readings' dates to pick
    result.picked = bulk.boxDay(await box());
    await page.click('#needCode');
    await page.waitForFunction(words => document.querySelector('#needStatus')?.textContent === words, HELD.changed, { timeout: 20000 });
    await page.waitForFunction(() => document.querySelector('[data-date-card]')?.textContent.includes('Sep 16, 2026'), null, { timeout: 20000 });
    result.anew = await shown();
    await page.click('#needCode');  // the box empty: nothing is sent
    await page.waitForFunction(words => document.querySelector('#needStatus')?.textContent === words, bulk.CARD_DATE_TEXT, { timeout: 20000 });
    result.sent = sent;
    // typed: the date typed, refused as changed, the card drawn anew - its first chip the person's date
    sent = [];
    await page.goto(`${BASE}/#documents`);
    await page.goto(`${BASE}/#doc/${id}`);
    await page.waitForSelector('[data-date-card] #needDate', { timeout: 20000 });
    await page.focus('#needDate');
    await page.keyboard.type('10142026');
    await page.click('#needCode');
    await page.waitForFunction(words => document.querySelector('#needStatus')?.textContent === words, HELD.changed, { timeout: 20000 });
    await page.waitForFunction(() => document.querySelector('[data-date-card]')?.textContent.includes('Sep 16, 2026'), null, { timeout: 20000 });
    const typed = { anew: await shown() };
    await page.click('[data-date-card] [data-chosen="own"]');  // one press puts it back
    typed.put = await shown();
    await page.click('#needCode');
    await page.waitForFunction(words => document.querySelector('#needStatus')?.textContent === words, HELD.not_waiting, { timeout: 20000 });
    typed.sent = sent;
    result.typed = typed;
  } catch (error) {
    errors.push(String(error && error.stack || error));
  } finally {
    await ctx.close();
  }
  return result;
}

// PICKGEO: the waiting card (the server's JSON of an unsure read: the suggestion and a reading's date to pick), every
// part of it measured where it lies on the page; then the suggestion picked, the reading's date picked, and a whole
// date typed over them - after each, every part where it was (a part moved or resized named), and what Code it names
const CARD_PARTS = '[data-date-card], [data-date-card] h2, [data-date-card] p, [data-date-card] .bulk-chips, '
  + '[data-date-card] button, [data-date-card] input, [data-date-card] label';
async function pickGeo(browser, viewport, minimum = 0) {
  const ctx = minimum ? await profiled(viewport, minimum) : await context(browser, viewport);
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  const result = { run: 'pickgeo', viewport: `${viewport[0]}x${viewport[1]}x${viewport[3]}`, minimum, errors, steps: [] };
  const id = HELD.unsure_old.id;
  await page.route(u => new URL(u).pathname === `/api/encounters/${id}`, route => route.fulfill({ status: 200,
    contentType: 'application/json', body: JSON.stringify(HELD.unsure_old) }));
  try {
    await page.goto(`${BASE}/#doc/${id}`);
    await page.waitForSelector('[data-date-card] #needDate', { timeout: 20000 });
    await page.waitForTimeout(300);
    const before = await boxes(page, CARD_PARTS, true);
    const step = async (name, act) => {
      await act();
      await page.waitForTimeout(200);
      result.steps.push({ step: name, changes: await changes(page, before, CARD_PARTS),
        code: await page.evaluate(() => document.querySelector('#needCode')?.textContent ?? null) });
    };
    await step('the suggestion picked', () => page.click('[data-date-card] [data-card="pick"]'));
    await step('a reading\'s date picked', () => page.click('[data-date-card] #needPick2'));
    await step('a whole date typed', async () => {
      await page.fill('#needDate', '');
      await page.focus('#needDate');
      await page.keyboard.type('05/28/2026');  // the widest month's date Code it names (May)
    });
  } catch (error) {
    errors.push(String(error && error.stack || error));
  } finally {
    await ctx.close();
  }
  return result;
}

// GATEFOCUS (R11-PAGE-2): the view reading every 5 s (a failed read), the focus on the chooser; the next read finds
// another batch of the person's running - the chooser kept in use under the focus (R7-PAGE-8) - and files are chosen: the
// chooser is drawn again out of use, and the focus goes to its heading, never the page's body
async function gateFocus(browser, viewport) {
  const { ctx, page, errors, S } = await bulkPage(browser, viewport);
  const result = { run: 'gatefocus', viewport: `${viewport[0]}x${viewport[1]}x${viewport[3]}`, errors };
  try {
    S.going = [];
    S.fail = 'failed';
    await page.clock.runFor(5000);  // a read that fails: the page reads every 5 s
    await page.waitForTimeout(150);
    await page.focus('#bulkFiles');
    S.fail = '';
    S.running = going(3, 1, 0, 0, { workspace: OTHER, practice: PRACTICE });
    const reads = S.reads;
    await page.clock.runFor(5000);
    for (let i = 0; i < 100 && S.reads === reads; i += 1) await page.waitForTimeout(20);
    await page.waitForTimeout(150);
    result.kept = await page.evaluate(() => ({ focus: document.activeElement?.id || document.activeElement?.tagName, off: document.querySelector('#bulkFiles')?.disabled }));
    await page.setInputFiles('#bulkFiles', [pdf('visit-1.pdf', 1), pdf('visit-2.pdf', 2)]);
    await page.waitForTimeout(200);
    result.after = await page.evaluate(() => ({ focus: `${document.activeElement?.tagName}${document.activeElement?.id ? `#${document.activeElement.id}` : ''}`,
      off: document.querySelector('#bulkFiles')?.disabled, named: [...document.querySelectorAll('#bulkMissing li')].map(li => li.textContent),
      said: document.querySelector('#bulkStatus')?.textContent }));
  } catch (error) {
    errors.push(String(error && error.stack || error));
  } finally {
    await ctx.close();
  }
  return result;
}

// DROPZONE (R11-PAGE-4): the drop zone's look - its border and inside - at rest, under the pointer and under a file drag,
// out of use (another batch of the person's runs) and, as a control, in use
async function dropZone(browser, viewport) {
  const { ctx, page, errors, S } = await bulkPage(browser, viewport);
  const result = { run: 'dropzone', viewport: `${viewport[0]}x${viewport[1]}x${viewport[3]}`, errors };
  const look = () => page.evaluate(() => {
    const zone = document.querySelector('.bulk-drop');
    const style = getComputedStyle(zone);
    return [style.borderTopColor, style.backgroundColor, style.cursor, zone.classList.contains('dragover')];
  });
  const states = async () => {
    await page.mouse.move(1, 1);
    await page.evaluate(() => document.querySelectorAll('.drop-zone.dragover').forEach(el => el.classList.remove('dragover')));
    await page.waitForTimeout(300);  // past the zone's transition
    const rest = await look();
    await page.hover('.bulk-drop', { force: true });
    await page.waitForTimeout(300);
    const hover = await look();
    await page.mouse.move(1, 1);
    const files = await page.evaluateHandle(() => { const data = new DataTransfer(); data.items.add(new File(['%PDF-1.4'], 'a.pdf', { type: 'application/pdf' })); return data; });
    await page.dispatchEvent('.bulk-drop', 'dragover', { dataTransfer: files });
    await page.waitForTimeout(300);
    const drag = await look();
    return { rest, hover, drag };
  };
  try {
    await page.evaluate(() => document.querySelector('.bulk-drop').scrollIntoView({ block: 'center' }));
    result.inUse = await states();
    S.running = going(4, 1, 0, 0, { workspace: OTHER, practice: PRACTICE });
    const reads = S.reads;
    await page.clock.runFor(5000);
    for (let i = 0; i < 100 && S.reads === reads; i += 1) await page.waitForTimeout(20);
    await page.waitForFunction(() => document.querySelector('#bulkFiles')?.disabled === true, null, { timeout: 20000 });
    result.outOfUse = await states();
  } catch (error) {
    errors.push(String(error && error.stack || error));
  } finally {
    await ctx.close();
  }
  return result;
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const viewport of LAYOUT) console.log(`RESULT ${JSON.stringify(await layout(browser, viewport))}`);
    for (const viewport of SIGHT) console.log(`RESULT ${JSON.stringify(await sight(browser, viewport))}`);
    if (CARD) for (const viewport of LAYOUT) console.log(`RESULT ${JSON.stringify(await card(browser, viewport, CARD))}`);
    if (HELD && HELD.coded) for (const viewport of CARDSTILL) console.log(`RESULT ${JSON.stringify(await cardStill(browser, viewport))}`);
    // repair 11 (the lead's D652; REFUTE-11)
    if (HELD && HELD.coded) for (const viewport of CARDROUTE) console.log(`RESULT ${JSON.stringify(await cardRoute(browser, viewport))}`);
    if (HELD && HELD.unsure_old) for (const viewport of CARRY) console.log(`RESULT ${JSON.stringify(await carry(browser, viewport))}`);
    for (const minimum of [16, 18]) {
      if (HELD && HELD.coded) for (const viewport of MINFONT[minimum]) console.log(`RESULT ${JSON.stringify(await cardStill(browser, viewport, minimum))}`);
      for (const viewport of MINLAYOUT[minimum]) console.log(`RESULT ${JSON.stringify(await layout(browser, viewport, minimum))}`);
    }
    for (const viewport of GATEFOCUS) console.log(`RESULT ${JSON.stringify(await gateFocus(browser, viewport))}`);
    for (const viewport of DROPZONE) console.log(`RESULT ${JSON.stringify(await dropZone(browser, viewport))}`);
    if (HELD && HELD.other) for (const viewport of CARDAWAY) console.log(`RESULT ${JSON.stringify(await cardAway(browser, viewport))}`);
    for (const minimum of PICKGEO_FONTS) {
      if (HELD && HELD.unsure_old) for (const viewport of PICKGEO) console.log(`RESULT ${JSON.stringify(await pickGeo(browser, viewport, minimum))}`);
    }
  } finally {
    await browser.close();
  }
  console.log('DONE');
})().catch(error => { console.error(error); process.exitCode = 2; });
