'use strict';
// Release 5.1 (R51-4) in real Chromium: the box over the place the second reading of the page image gave a quote, on the
// real page (the dev preview server's shell, app.js and styles.css) with a made-up scan as its document.
// tests/test_place_browser.py makes the scan and the served notes, runs this and judges what it prints and photographs.
//   argv[2]  the preview's address
//   argv[3]  a JSON file: {pdf, shots, quotes, reads, places, check} - the PDF's path, a folder for the pictures, and
//            what the document's one code line is served with, in the shape of the contract (page_note.places)
// A run is one state of the viewer, printed as RESULT <json>: what the page says of the mark, every box and word mark in
// it, the box and its page in CSS pixels, what a press at the box's middle meets - and, where a box is on the screen, two
// pictures of the same part of it, with the box and without it, so the test measures what is painted and not what is
// styled. Then DONE. Synthetic data only; nothing beyond 127.0.0.1.
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.CPT_VERIFY_PLAYWRIGHT || '/opt/meddoc-pro/node_modules/playwright');

const BASE = process.argv[2];
const GIVEN = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const DOC = 'f5000000-0000-4000-8000-000000000001';  // the preview's ready fixture: a PDF uploaded, its review done
const MARGIN = 12;  // CSS pixels of the page photographed around the box

async function open(browser, options) {
  const context = await browser.newContext({ deviceScaleFactor: 2, ...options });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  await page.route(url => url.pathname === `/api/encounters/${DOC}`, async route => {
    const doc = await (await route.fetch({ maxRetries: 3 })).json();
    const code = { ...doc.codes[0], quotes: GIVEN.quotes,
      page_note: { kinds: ['picture'], pages: [2, 3], text: 'Made-up words of the server.', reads: GIVEN.reads, places: GIVEN.places } };
    await route.fulfill({ json: { ...doc, codes: [code], document: { ...doc.document, page_check: GIVEN.check } } });
  });
  await page.route(url => url.pathname === `/api/encounters/${DOC}/original`, route => route.fulfill({ status: 200, contentType: 'application/pdf', body: fs.readFileSync(GIVEN.pdf) }));
  await page.goto(`${BASE}/#doc/${DOC}`);
  await page.waitForFunction(() => state.viewer?.mode === 'pdf' && Boolean(state.viewer.pages[0].drawn));
  await still(page);
  return { page, context, errors };
}

// Until nothing moves and nothing waits to be drawn: every page near the view drawn at its size, no scroll to a quote or
// reveal under way, and the places of the viewer and of its box the same at three looks 100 ms apart.
async function still(page) {
  await page.waitForFunction(() => {
    const viewer = state.viewer;
    const box = document.querySelector('.pdf-place')?.getBoundingClientRect();
    const now = JSON.stringify([viewer.element.scrollTop, viewer.element.scrollLeft, window.scrollY, box?.left, box?.top, box?.width]);
    const waits = viewer.quoteScroll || viewer.reveal || viewer.busy || viewer.queue?.length
      || viewer.pages.some(item => item.near && item.drawn !== `${item.viewport.scale} ${viewer.ratio}`);
    window.__same = !waits && window.__last === now ? (window.__same || 0) + 1 : 0;
    window.__last = now;
    return window.__same >= 3;
  }, null, { polling: 100, timeout: 30000 });
}

async function choose(page, index) {
  const drawn = await page.evaluate(number => state.viewer.pages[number - 1].drawn, GIVEN.quotes[index].page);
  await page.click(`#quotesPanel [data-quote="L1#${index}"]`);
  await page.waitForFunction(key => document.querySelector('#documentViewer').dataset.marked === key, `L1#${index}`);
  await still(page);
  return { drawnBefore: Boolean(drawn) };  // whether the quote's page was drawn before the quote was chosen
}

async function zoom(page, action, times = 1) {
  for (let step = 0; step < times; step += 1) await page.click(`#viewerZoom [data-zoom="${action}"]`);
  await still(page);
}

// the box brought to the middle of the view by the test itself, where the page is not asked to (a zoom, a new width)
async function bring(page) {
  await page.evaluate(() => document.querySelector('.pdf-place')?.scrollIntoView({ block: 'center', inline: 'center' }));
  await still(page);
}

async function report(session, name, more = {}) {
  const { page, errors } = session;
  const seen = await page.evaluate(() => {
    const edges = element => { const { left, top, right, bottom } = element.getBoundingClientRect(); return [left, top, right, bottom]; };
    const element = document.querySelector('#documentViewer');
    const { left, top } = element.getBoundingClientRect();
    const boxes = [...document.querySelectorAll('.pdf-place')];
    const out = { boxes: boxes.length, words: document.querySelectorAll('.pdf-mark').length, zoom: document.querySelector('#zoomLevel').textContent,
      marked: element.dataset.marked, status: element.dataset.markStatus, pages: element.dataset.markPages, count: element.dataset.markCount,
      note: document.querySelector('#viewerMark').textContent, read: document.querySelector('#viewerRead').textContent,
      view: [left + element.clientLeft, top + element.clientTop, left + element.clientLeft + element.clientWidth, top + element.clientTop + element.clientHeight],
      screen: [window.innerWidth, window.innerHeight] };
    if (!boxes.length) return out;
    const sheet = boxes[0].closest('.pdf-page');
    const box = edges(boxes[0]);
    const hit = document.elementFromPoint((box[0] + box[2]) / 2, (box[1] + box[3]) / 2);
    return { ...out, box, sheet: edges(sheet), number: Number(sheet.dataset.page), rotate: state.viewer.pages[Number(sheet.dataset.page) - 1].proxy.rotate,
      hidden: boxes[0].getAttribute('aria-hidden'), hit: hit === boxes[0] ? 'the box' : hit?.closest('.pdf-page') === sheet ? 'the page' : 'neither' };
  });
  if (seen.box) {
    // the part of the page around the box that is on the screen
    const low = side => Math.max(seen.box[side] - MARGIN, seen.sheet[side], seen.view[side], 0);
    const high = side => Math.min(seen.box[side + 2] + MARGIN, seen.sheet[side + 2], seen.view[side + 2], seen.screen[side]);
    const clip = { x: Math.ceil(low(0)), y: Math.ceil(low(1)) };
    Object.assign(clip, { width: Math.floor(high(0)) - clip.x, height: Math.floor(high(1)) - clip.y });
    const shot = kind => path.join(GIVEN.shots, `${name.replace(/\W+/g, '-')}-${kind}.png`);
    if (clip.width > 0 && clip.height > 0) {  // a box off the screen has no picture, and the test says so
      await page.screenshot({ path: shot('with'), clip });
      await page.evaluate(() => { document.querySelector('.pdf-place').style.visibility = 'hidden'; });
      await page.screenshot({ path: shot('without'), clip });
      await page.evaluate(() => { document.querySelector('.pdf-place').style.visibility = ''; });
      Object.assign(seen, { clip: [clip.x, clip.y, clip.x + clip.width, clip.y + clip.height], with: shot('with'), without: shot('without') });
    }
  }
  console.log(`RESULT ${JSON.stringify({ name, ...more, ...seen, errors })}`);
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const desk = await open(browser, { viewport: { width: 1440, height: 1000 } });
    const { page } = desk;
    // the turned page is two pages away from page 1: drawn only once its quote is chosen
    await report(desk, 'turned', await choose(page, 2));
    await zoom(page, 'in', 3);
    await bring(page);
    await report(desk, 'turned, 200%');
    await report(desk, 'upright, 200%', await choose(page, 1));
    await zoom(page, 'fit');
    await bring(page);
    await report(desk, 'upright');
    await page.setViewportSize({ width: 1180, height: 1000 });
    await still(page);
    await bring(page);
    await report(desk, 'upright, a narrower window');
    await page.setViewportSize({ width: 1440, height: 1000 });
    await still(page);
    await report(desk, 'corner', await choose(page, 3));
    await report(desk, 'words found', await choose(page, 0));
    await report(desk, 'no place', await choose(page, 4));
    await page.emulateMedia({ forcedColors: 'active' });
    await report(desk, 'forced colours', await choose(page, 1));
    await page.emulateMedia({ forcedColors: 'active', colorScheme: 'dark' });
    await still(page);
    await report(desk, 'forced colours, dark');
    await page.emulateMedia({ forcedColors: 'none', colorScheme: 'light' });
    await page.evaluate(() => clearViewerMark());  // a new coding review (renderDocument)
    await still(page);
    await report(desk, 'cleared');
    await desk.context.close();
    const phone = await open(browser, { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 3 });
    await report(phone, 'phone', await choose(phone.page, 1));
    await phone.context.close();
  } finally {
    await browser.close();
  }
  console.log('DONE');
})().catch(error => { console.error(error); process.exitCode = 1; });
