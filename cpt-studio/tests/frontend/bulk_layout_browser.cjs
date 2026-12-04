'use strict';
// The lead's D626 (A) in real Chromium (tests/test_bulk_layout_browser.py runs it): nothing but the person's own act
// changes the bulk upload's page. The real page - the dev preview server's shell, app.js, billing.js, bulk.js and
// bulk.css - with the bulk routes answered here; the page's timers on Playwright's clock, so each 5 s read is asked at
// once. After the person's own acts (the view opened, an upload pressed), every read the page can meet - the upload's own
// progress and end, its batch's rows moving, a row added to the dates to confirm, one superseded, one gone, a batch going
// moving, a new one, one ended, a read that fails, another practice, the page's own again - is checked: every control,
// row, card and the status place's foot keeps its box (to half a pixel), nothing is drawn by the read, nothing taken
// away, and the page does not scroll. At 1280x800 and 390x844. Prints one 'RESULT <viewport> <json>' line a viewport,
// then 'DONE'. Synthetic data only; nothing beyond 127.0.0.1.
const { chromium } = require(process.env.CPT_VERIFY_PLAYWRIGHT || '/opt/meddoc-pro/node_modules/playwright');

const BASE = process.argv[2];
const VIEWPORTS = [[1280, 800], [390, 844]];
const ID = n => `9d2c1f0e-0000-4000-8000-${String(n).padStart(12, '0')}`;
const BATCH = n => `b0000000-0000-4000-8000-${String(n).padStart(12, '0')}`;
// what is measured: every control, every row and card, the going batches, the status place's foot
// (a file's name is a link once its document is known: its href set in place, its box the same - so every link counts)
const SELECTOR = '#bulk button, #bulk input, #bulk select, #bulk a, #bulk li[data-pending], #bulk tr[data-entry], '
  + '#bulk li[data-going], #bulk .card, #bulk .bulk-foot';

function row(n, changes = {}) {
  return { id: ID(n), title: `Synthetic note ${n}`, state: 'needs_date', state_label: 'Date of service needed', service_date: null,
    insurance: 'medicare', created_at: '2026-12-04T09:00:00Z', mine: true,
    date: { source: null, quote: null, page: null, reads: [], reason: 'unsure', found: [{ date: `2026-07-1${n % 10}`, quote: `Visit 07/1${n % 10}/2026`, read: 'b' }],
      suggested: { date: `2026-09-1${n % 10}`, quote: `Seen 09/1${n % 10}/2026`, page: 1, read: 'c', why: '' } }, ...changes };
}
const batchRow = (n, state, label) => ({ ...row(n), state, state_label: label, date: { source: 'agreed', quote: 'DOS: 09/14/2026', reads: ['a', 'b'] },
  service_date: state === 'reading_date' ? null : '2026-09-14' });
const going = (n, reading, coding = 0) => ({ batch: BATCH(n), since: `2026-12-04T0${n}:15:00Z`, files: reading + coding, reading, coding, held: 0,
  total: reading + coding, names: [`note-${n}a.pdf`, `note-${n}b.pdf`] });
const pdf = n => ({ name: `synthetic-${n}.pdf`, mimeType: 'application/pdf', buffer: Buffer.from(`%PDF-1.4\n% synthetic note ${n}\n%%EOF\n`) });

async function measure(page) {
  return page.evaluate(selector => {
    const out = {};
    let n = 0;
    for (const el of document.querySelectorAll(selector)) {
      const key = `k${n += 1}`;
      el.setAttribute('data-sweep', key);
      const r = el.getBoundingClientRect();
      out[key] = { what: `${el.tagName}${el.getAttribute('data-bulk') ? `[${el.getAttribute('data-bulk')}]` : ''}${el.id ? `#${el.id}` : ''}`,
        box: [r.x, r.y, r.width, r.height].map(v => Math.round(v * 2) / 2) };
    }
    return { boxes: out, scrollY: window.scrollY };
  }, SELECTOR);
}

async function changes(page, before) {
  return page.evaluate(([selector, was]) => {
    const out = [];
    const seen = new Set();
    for (const el of document.querySelectorAll(selector)) {
      const key = el.getAttribute('data-sweep');
      const what = `${el.tagName}${el.getAttribute('data-bulk') ? `[${el.getAttribute('data-bulk')}]` : ''}${el.id ? `#${el.id}` : ''}`;
      if (!key || !was.boxes[key]) { out.push(`${what} drawn by the read`); continue; }
      seen.add(key);
      const r = el.getBoundingClientRect();
      const box = [r.x, r.y, r.width, r.height].map(v => Math.round(v * 2) / 2);
      if (box.some((v, i) => Math.abs(v - was.boxes[key].box[i]) > 0.5)) out.push(`${what} moved: [${was.boxes[key].box}] -> [${box}]`);
    }
    for (const key of Object.keys(was.boxes)) if (!seen.has(key)) out.push(`${was.boxes[key].what} taken away by the read`);
    if (window.scrollY !== was.scrollY) out.push(`the page scrolled: ${was.scrollY} -> ${window.scrollY}`);
    return out;
  }, [SELECTOR, before]);
}

async function sweep([width, height]) {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width, height } });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  const S = { rows: [1, 2, 3, 4, 5, 6].map(n => row(n)), going: [going(1, 2)], batch: [], practice: null, fail: false, uploads: 0, reads: 0 };
  await page.clock.install();
  await page.route(u => new URL(u).pathname === '/api/bulk', async route => {
    const url = new URL(route.request().url());
    if (url.searchParams.get('batch')) {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ documents: S.batch, needs_date: 0, limit: 200,
        batch: url.searchParams.get('batch'), workspace: url.searchParams.get('workspace') || S.home, going: [] }) });
    }
    S.reads += 1;
    if (S.fail) return route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ error: 'Service unavailable.' }) });
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ documents: S.rows, needs_date: S.rows.length,
      limit: 200, batch: null, batches: [], workspace: S.practice || S.home, going: S.going }) });
  });
  await page.route(u => new URL(u).pathname === '/api/encounters', async route => {
    if (route.request().method() !== 'POST') return route.continue();
    S.uploads += 1;
    if (S.uploads === 2) {
      return route.fulfill({ status: 409, contentType: 'application/json', body: JSON.stringify({ error: 'This file is already among this practice\'s documents (uploaded earlier), so it was not uploaded again.',
        details: { bulk: 'uploaded_earlier', document: ID(99) } }) });
    }
    return route.fulfill({ status: 201, contentType: 'application/json', body: JSON.stringify({ id: ID(100 + S.uploads) }) });
  });
  const result = { viewport: `${width}x${height}`, steps: [], errors };
  try {
    await page.goto(`${BASE}/#bulk`);
    S.home = await page.evaluate(async () => (await (await fetch('/api/session')).json()).workspace.id);
    await page.waitForSelector('#bulkFiles:not([disabled])', { timeout: 20000 });  // the view opened: its own read drawn
    const step = async (name, change, act) => {
      const before = await measure(page);
      const reads = S.reads;
      change();
      if (act) await act(); else await page.clock.runFor(5000);  // a 5 s read
      for (let i = 0; i < 100 && S.reads === reads; i += 1) await page.waitForTimeout(20);
      await page.waitForTimeout(150);
      result.steps.push({ step: name, changes: await changes(page, before) });
    };
    // the person's act: an upload of three files - measured from its own first draw to its end and its own read
    await page.setInputFiles('#bulkFiles', [pdf(1), pdf(2), pdf(3)]);
    await page.check('#bulkAttest');
    await page.click('[data-bulk="upload"]');
    await page.waitForTimeout(150);
    await step('the upload\'s progress and end', () => {}, async () => {
      for (let i = 0; i < 40 && S.uploads < 3; i += 1) await page.clock.runFor(1100);
      await page.waitForSelector('[data-bulk="clear"]:not([disabled])', { timeout: 20000 });
    });
    S.batch = [batchRow(101, 'reading_date', 'Reading the date of service'), batchRow(103, 'reading_date', 'Reading the date of service')];
    await step('its batch\'s rows read', () => {});
    await step('its batch\'s rows moving', () => { S.batch = [batchRow(101, 'processing', 'Processing'), batchRow(103, 'awaiting_answer', 'Ready to review')]; });
    await step('a row added to the dates to confirm', () => { S.rows = [...S.rows, row(7)]; });
    await step('a drawn row\'s suggestion superseded', () => { S.rows = S.rows.map(r => (r.id === ID(2) ? row(2, { date: { ...row(2).date, suggested: { date: '2026-08-03', quote: 'Seen 08/03/2026', page: 1, read: 'c', why: '' } } }) : r)); });
    await step('a drawn row gone', () => { S.rows = S.rows.filter(r => r.id !== ID(3)); });
    await step('a batch going moving', () => { S.going = [going(1, 1, 1)]; });
    await step('a new batch going', () => { S.going = [going(1, 1, 1), going(2, 3)]; });
    await step('a batch going ended', () => { S.going = [going(1, 1, 1)]; });
    await step('a read that fails', () => { S.fail = true; });
    await step('another practice', () => { S.fail = false; S.practice = 'fa000000-0000-4000-8000-0000000000ee'; });
    await step('the page\'s own practice again', () => { S.practice = null; });
  } catch (error) {
    errors.push(String(error && error.stack || error));
  } finally {
    await browser.close();
  }
  return result;
}

(async () => {
  for (const viewport of VIEWPORTS) {
    const result = await sweep(viewport);
    console.log(`RESULT ${result.viewport} ${JSON.stringify(result)}`);
  }
  console.log('DONE');
})().catch(error => { console.error(error); process.exitCode = 2; });
