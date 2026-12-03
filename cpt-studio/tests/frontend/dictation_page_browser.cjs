'use strict';
/*
 * Round 3's page findings in Chromium (laneINT2/REVIEW-REPAIR-3.md: SIGN3-1, R3PG-1 to R3PG-4), driven by
 * tests/test_dictation_page_browser.py against the live application - its own page, static files, lane A's routes and
 * the real Sign - with Chromium's fake microphone playing the test's synthetic WAV. A failure the scenario needs (a store
 * that answers 503, a slow Sign, a refused start) is made only at Playwright's route layer; nothing else is changed.
 *   DICTATION_PAGE_INPUT={"scenario": ..., ...} node tests/frontend/dictation_page_browser.cjs <live server url>
 * Prints 'ASK <json>' for what only the test can do (move another dictation on) and reads one JSON line back; then
 * 'RESULT <json>', or 'ERROR <text>'. Synthetic data only; the synthetic password is never printed.
 */
const readline = require('node:readline');
const { PLAYWRIGHT } = require('../../ops/walk.cjs');

const [base] = process.argv.slice(2);
const INPUT = JSON.parse(process.env.DICTATION_PAGE_INPUT || '{}');
const WAIT_MS = 45000;
const BUSY = { status: 503, contentType: 'application/json',
  body: JSON.stringify({ error: 'The server could not do this just now. Try again in a moment.' }) };
const NOT_AVAILABLE = { status: 400, contentType: 'application/json',
  body: JSON.stringify({ error: 'That note type is not available. Choose another.' }) };

const answers = [];
const waiting = [];
readline.createInterface({ input: process.stdin }).on('line', line => {
  const answer = JSON.parse(line);
  if (waiting.length) waiting.shift()(answer);
  else answers.push(answer);
});
function ask(question) {
  process.stdout.write(`ASK ${JSON.stringify(question)}\n`);
  return new Promise(resolve => (answers.length ? resolve(answers.shift()) : waiting.push(resolve)));
}

function gate() {
  let open;
  const promise = new Promise(resolve => { open = resolve; });
  return { promise, open };
}

async function signIn(tab) {
  await tab.goto(`${base}/login/`);
  await tab.fill('input[name="username"]', INPUT.username);
  await tab.fill('input[name="password"]', process.env.DICTATION_PAGE_PASSWORD || '');
  await Promise.all([tab.waitForNavigation(), tab.click('form.login-form button[type="submit"]')]);
}

async function hold(tab, ms) {
  const box = await tab.locator('#talk').boundingBox();
  await tab.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await tab.mouse.down();
  await tab.waitForTimeout(ms);
  await tab.mouse.up();
}

// The tab hidden or shown as the page reads it (document.hidden and its event), the browser's own window left as it is
async function setHidden(tab, hidden) {
  await tab.evaluate(value => {
    Object.defineProperty(document, 'hidden', { configurable: true, get: () => value });
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => (value ? 'hidden' : 'visible') });
    document.dispatchEvent(new Event('visibilitychange'));
  }, hidden);
}

const boxes = tab => tab.$$eval('#main .form-error', elements => elements.filter(element => !element.hidden && element.textContent)
  .map(element => `${element.id}: ${element.textContent}`));
const posts = (log, suffix) => log.filter(entry => entry.method === 'POST' && entry.path.endsWith(suffix));

async function armed(tab) {
  await tab.waitForFunction(() => !document.querySelector('#talk')?.disabled, null, { timeout: WAIT_MS });
}

async function newTake(tab) {
  await tab.goto(`${base}/dictation/#new`);
  await tab.waitForSelector('#template', { timeout: WAIT_MS });
  await tab.selectOption('#template', INPUT.template);
  for (const [key, value] of Object.entries(INPUT.typed)) {
    if (key === 'insurance') await tab.selectOption(`[data-typed="${key}"]`, value);
    else await tab.fill(`[data-typed="${key}"]`, value);
  }
  await tab.check('#attest');
  await armed(tab);
  await hold(tab, 3000);
}

const scenarios = {
  // SIGN3-1: Sign, then Back and the same note opened again while the Sign answers
  async sign3(tab, log) {
    const signing = gate();
    await tab.route('**/api/dictations/*/sign', async route => { await signing.promise; await route.continue(); });
    await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
    await tab.waitForSelector('#noteTitle', { timeout: WAIT_MS });
    await tab.click('#signButton');
    await tab.waitForSelector('#signDialog[open]', { timeout: WAIT_MS });
    const sent = tab.waitForRequest(request => request.method() === 'POST' && request.url().endsWith('/sign'));
    await tab.click('[data-action="sign-go"]');
    await sent;
    await tab.evaluate(() => { location.hash = ''; });
    await tab.waitForSelector('#listTitle', { timeout: WAIT_MS });
    await tab.evaluate(id => { location.hash = `#d/${id}`; }, INPUT.id);
    await tab.waitForSelector('#noteTitle', { timeout: WAIT_MS });
    const buttons = await tab.$$eval('#main button', elements => elements.map(element => [element.dataset.action || '', element.disabled]));
    const notes = posts(log, '/note').length;
    await tab.click('[data-action="delete-sentence"]', { force: true }).catch(() => {});
    await tab.waitForTimeout(500);
    const reopened = { buttons, boxes: await boxes(tab), deletes_sent: posts(log, '/note').length - notes };
    signing.open();
    await tab.waitForSelector('#signedTitle', { timeout: 15000 }).catch(() => {});
    return { reopened, signed: await tab.$eval('#signedTitle', title => title.innerText).catch(() => ''),
      title: await tab.innerText('h1') };
  },

  // R3PG-1: a paused take the store refuses, then a Discard the server refuses too
  async r3pg1(tab, log) {
    await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
    await tab.waitForSelector('#talk', { timeout: WAIT_MS });
    await armed(tab);
    await tab.route('**/segments', route => route.fulfill(BUSY));
    await hold(tab, 3000);
    await setHidden(tab, true);
    await tab.waitForTimeout(1500);
    await setHidden(tab, false);
    await tab.waitForFunction(() => /not reaching the server/.test(document.querySelector('#dictateError')?.textContent || ''), null,
      { timeout: WAIT_MS });
    await tab.route('**/discard', route => route.fulfill(BUSY));
    await tab.click('[data-action="discard"]');
    await tab.waitForSelector('#discardDialog[open]', { timeout: WAIT_MS });
    const refused = tab.waitForResponse(response => response.url().endsWith('/discard'));
    await tab.click('[data-action="discard-go"]');
    await refused;
    await tab.unroute('**/segments');
    await tab.waitForTimeout(36000);  // past the paused upload's longest back-off (30 s)
    return { boxes: await boxes(tab), segments_201: log.filter(entry => entry.path.endsWith('/segments') && entry.status === 201).length };
  },

  // R3PG-2: a start refused for good while his list could not be read
  async r3pg2(tab, log) {
    let mode = 'busy';
    await tab.route('**/api/dictations', route => {
      const request = route.request();
      if (request.method() === 'POST') return route.fulfill(mode === 'busy' ? BUSY : NOT_AVAILABLE);
      return mode === 'busy' ? route.fulfill(BUSY) : route.continue();
    });
    await newTake(tab);
    await tab.waitForFunction(() => /not reaching the server/.test(document.querySelector('#dictateError')?.textContent || ''), null,
      { timeout: WAIT_MS });
    await tab.evaluate(() => { location.hash = ''; });
    await tab.waitForSelector('#messageTitle', { timeout: WAIT_MS });
    mode = 'refuse';
    await tab.waitForFunction(() => /not kept/.test(document.querySelector('#main')?.innerText || ''), null, { timeout: WAIT_MS })
      .catch(() => {});
    return { boxes: await boxes(tab), main: await tab.innerText('#main'), starts: posts(log, '/api/dictations').length };
  },

  // R3PG-3: the loss said on another dictation's Transcribing screen, which then moves on
  async r3pg3(tab, log) {
    let mode = 'busy';
    await tab.route('**/api/dictations', route => {
      if (route.request().method() === 'POST') return route.fulfill(mode === 'busy' ? BUSY : NOT_AVAILABLE);
      return route.continue();
    });
    await newTake(tab);
    await tab.waitForFunction(() => /not reaching the server/.test(document.querySelector('#dictateError')?.textContent || ''), null,
      { timeout: WAIT_MS });
    await tab.evaluate(() => { location.hash = ''; });
    await tab.waitForSelector('#listTitle', { timeout: WAIT_MS });
    await tab.evaluate(id => { location.hash = `#d/${id}`; }, INPUT.other);
    await tab.waitForSelector('#statusWords', { timeout: WAIT_MS });
    mode = 'refuse';
    await tab.waitForFunction(() => /not kept/.test(document.querySelector('#statusError')?.textContent || ''), null, { timeout: WAIT_MS });
    const said = await boxes(tab);
    await ask({ ask: 'writing', id: INPUT.other });
    await tab.waitForFunction(() => document.querySelector('#statusWords')?.textContent === 'Writing the note', null, { timeout: WAIT_MS });
    await tab.waitForTimeout(500);
    return { said, after: await boxes(tab), words: await tab.innerText('#statusWords'), starts: posts(log, '/api/dictations').length };
  },

  // R3PG-4: Finish pressed twice while it waits for a slow pause; the first /finish refused
  async r3pg4(tab, log) {
    const stored = gate();
    let finishes = 0;
    await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
    await tab.waitForSelector('#talk', { timeout: WAIT_MS });
    await armed(tab);
    await hold(tab, 3000);
    await tab.route('**/segments', async route => { await stored.promise; await route.continue(); });
    await tab.route('**/finish', route => (++finishes === 1 ? route.fulfill(BUSY) : route.continue()));
    await setHidden(tab, true);
    await tab.waitForTimeout(1000);
    await setHidden(tab, false);
    await tab.click('#finishButton');
    await tab.waitForTimeout(300);
    const offAfterOne = await tab.$eval('#finishButton', button => button.disabled);
    await tab.click('#finishButton', { force: true, timeout: 2000 }).catch(() => {});
    stored.open();
    await tab.waitForFunction(() => /could not do this just now/.test(document.querySelector('#dictateError')?.textContent || '')
      || document.querySelector('#listTitle'), null, { timeout: WAIT_MS });
    await tab.waitForTimeout(1500);
    return { off_after_one: offAfterOne, finishes: posts(log, '/finish').length,
      finish_after: await tab.$eval('#finishButton', button => button.disabled).catch(() => null), boxes: await boxes(tab) };
  },
};

async function main() {
  const { chromium } = require(PLAYWRIGHT);
  const browser = await chromium.launch({ headless: true, args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
    `--use-file-for-fake-audio-capture=${INPUT.wav}%noloop`, '--autoplay-policy=no-user-gesture-required'] });
  const errors = [];
  const log = [];
  try {
    const context = await browser.newContext({ viewport: { width: 1280, height: 1000 } });
    const tab = await context.newPage();
    tab.on('pageerror', error => errors.push(String(error)));
    tab.on('request', request => {
      const url = new URL(request.url());
      if (url.pathname.startsWith('/api/dictation')) log.push({ request, method: request.method(), path: url.pathname, status: null });
    });
    tab.on('response', response => {
      const entry = log.find(item => item.request === response.request());
      if (entry) entry.status = response.status();
    });
    await signIn(tab);
    const result = await scenarios[INPUT.scenario](tab, log);
    process.stdout.write(`RESULT ${JSON.stringify({ ...result, errors })}\n`);
  } catch (error) {
    process.stdout.write(`ERROR ${String(error && error.stack ? error.stack : error).split('\n').slice(0, 6).join(' | ')}\n`);
  } finally {
    await browser.close();
  }
}

main();
