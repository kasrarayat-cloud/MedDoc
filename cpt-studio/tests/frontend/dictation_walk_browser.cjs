'use strict';
/*
 * One doctor's whole way through Dictation in a browser, against the real server (tests/test_dictation_walk.py starts both):
 * sign in, dictate with Automatic, check the words, watch the document being written, answer what the check found, change a
 * line and a table cell, ask for a change, sign, take both files. Every screen is measured again at a phone's width.
 *
 *   node tests/frontend/dictation_walk_browser.cjs <live server url>
 *
 * Its input is JSON in DICTATION_WALK_INPUT, the synthetic password is in DICTATION_WALK_PASSWORD and never printed. It
 * prints 'STEP <name> <json>' for what a screen showed, 'ASK <json>' for what only the test can do (answered by one JSON
 * line on stdin), and 'DONE' or 'ERROR <text>'. The page's other browser scripts use the helpers exported below.
 * DICTATION_WALK_ENGINE names another of Playwright's browsers than Chromium: firefox or webkit (Safari's engine).
 */
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const readline = require('node:readline');
const { PLAYWRIGHT } = require('../../ops/walk.cjs');

const base = process.argv[2];
const INPUT = JSON.parse(process.env.DICTATION_WALK_INPUT || '{}');
const WAIT_MS = 45000;
const ENGINE = process.env.DICTATION_WALK_ENGINE || 'chromium';
const DESK = { width: 1280, height: 1000 };
const PHONE = { width: 360, height: 740 };

const print = line => process.stdout.write(`${line}\n`);
const step = (name, data) => print(`STEP ${name} ${JSON.stringify(data)}`);

let input = null;
function ask(question) {
  input ||= readline.createInterface({ input: process.stdin });
  const answer = new Promise(resolve => { input.once('line', line => resolve(JSON.parse(line))); });
  print(`ASK ${JSON.stringify(question)}`);
  return answer;
}

// --- the browser ------------------------------------------------------------------------------------------------------------
// What the page asked of Dictation's routes, each with its answer's status, and every error the page raised: not what the
// browser says of an address that failed, nor what Playwright's own part of Firefox ("juggler") writes there, nor what
// Safari's engine now and then raises for a read of the page's own server that the next page or a download ended.
const ENDED = `Fetch API cannot load http: /${new URL(base || 'http://none').host}/`;
function watch(tab, seen) {
  tab.on('pageerror', error => {
    const said = String(error);
    if (!(said.startsWith(ENDED) && said.endsWith(' due to access control checks.'))) seen.errors.push(said);
  });
  tab.on('console', message => {
    if (message.type() === 'error' && !/Failed to load resource|chrome:\/\/juggler/.test(message.text())) {
      seen.errors.push(message.text());
    }
  });
  tab.on('request', request => {
    const { pathname } = new URL(request.url());
    if (!pathname.startsWith('/api/dictation')) return;
    const json = /json/.test(request.headers()['content-type'] || '');
    const entry = { method: request.method(), path: pathname, status: null, body: json ? request.postDataJSON() : null };
    seen.requests.push(entry);
    request.response().then(response => { entry.status = response?.status() ?? null; }, () => {});
  });
}

async function signIn(tab) {
  await tab.goto(`${base}/login/`);
  await tab.fill('input[name="username"]', INPUT.username);
  await tab.fill('input[name="password"]', process.env.DICTATION_WALK_PASSWORD || '');
  await Promise.all([tab.waitForNavigation(), tab.click('form.login-form button[type="submit"]')]);
}

// How each engine is started so that nothing asks a person: Chromium's microphone is the test's synthetic recording.
const LAUNCH = {
  chromium: () => ({ args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
    `--use-file-for-fake-audio-capture=${INPUT.wav}%noloop`, '--autoplay-policy=no-user-gesture-required'] }),
  firefox: () => ({ firefoxUserPrefs: { 'media.navigator.permission.disabled': true, 'media.autoplay.default': 0 } }),
  webkit: () => ({}),
};

// The other engines take no file for a microphone: there the page is given one that hums, at the device's own rate, as a
// stream like any microphone's (on the prototype: WebKit may drop what was set on the object itself). A blank page between
// two of a run has none to give.
function hummingMicrophone() {
  if (!window.isSecureContext) return;
  MediaDevices.prototype.getUserMedia = async () => {
    const context = new AudioContext();
    const [voice, hum] = [context.createOscillator(), context.createMediaStreamDestination()];
    voice.frequency.value = 140;
    voice.connect(hum);
    voice.start();
    return hum.stream;
  };
}

// What every window of a run needs: what the page plays, read where the browser is asked to play it, and a microphone.
async function prepared(context) {
  await context.addInitScript(() => {
    window.played = [];
    const { start } = AudioBufferSourceNode.prototype;
    AudioBufferSourceNode.prototype.start = function played(when, offset, duration) {
      window.played.push([offset ?? 0, duration ?? null]);
      return start.call(this, when, offset, duration);
    };
  });
  if (ENGINE !== 'chromium') await context.addInitScript(hummingMicrophone);
  return context;
}

// Runs `run` on a signed-in tab whose microphone plays the test's synthetic recording.
async function browse(run) {
  const browser = await require(PLAYWRIGHT)[ENGINE].launch({ headless: true, ...LAUNCH[ENGINE]() });
  const seen = { requests: [], errors: [] };
  let tab = null;
  try {
    tab = await (await prepared(await browser.newContext({ acceptDownloads: true, viewport: DESK }))).newPage();
    tab.setDefaultTimeout(WAIT_MS);
    watch(tab, seen);
    await signIn(tab);
    await run(tab, seen);
    step('seen', seen);
    print('DONE');
  } catch (error) {
    if (INPUT.shots) await tab?.screenshot({ path: path.join(INPUT.shots, 'stopped.png'), fullPage: true }).catch(() => {});
    print(`ERROR ${String(error?.stack || error).split('\n').slice(0, 8).join(' | ')}`);
    process.exitCode = 1;
  } finally {
    await browser.close();
    input?.close();
  }
}

// --- the page ---------------------------------------------------------------------------------------------------------------
const textsOf = (tab, selector) => tab.$$eval(selector, found => found.map(each => each.innerText.replace(/\s+/g, ' ').trim()));
const saidIn = tab => tab.$$eval('#main .form-error', boxes => boxes.filter(box => !box.hidden && box.textContent)
  .map(box => `${box.id}: ${box.textContent}`));

// What does not fit, by name: the page itself, or anything past the right edge of the window or of the box it stands in,
// unless that box scrolls.
const tooWide = tab => tab.evaluate(() => {
  const width = document.documentElement.clientWidth;
  const wide = document.documentElement.scrollWidth > width ? [`the page: ${document.documentElement.scrollWidth}`] : [];
  for (const each of document.querySelectorAll('#main *, dialog[open], dialog[open] *')) {
    const { width: drawn, right } = each.getBoundingClientRect();
    const box = each.parentElement.closest('.finding, .notice, .panel, .editor, .paper, .screen, dialog');
    const edge = Math.min(width, box ? box.getBoundingClientRect().right : width);
    if (drawn && right > edge + 1 && !each.parentElement.closest('.table-scroll')) {
      wide.push(`${each.tagName}#${each.id}.${each.className}: ${Math.round(right)} of ${Math.round(edge)}`);
    }
  }
  return wide;
});

async function hold(tab, ms) {
  const place = await tab.locator('#talk').boundingBox();
  await tab.mouse.move(place.x + place.width / 2, place.y + place.height / 2);
  await tab.mouse.down();
  await tab.waitForTimeout(ms);
  await tab.mouse.up();
}

// The Dictate form filled in, Automatic left chosen, and the microphone waiting.
async function fillForm(tab) {
  for (const [key, value] of Object.entries(INPUT.typed)) {
    if (key === 'insurance') await tab.selectOption(`[data-typed="${key}"]`, value);
    else await tab.fill(`[data-typed="${key}"]`, value);
  }
  await tab.check('#attest');
  await tab.waitForSelector('#talk:not([disabled])');
}

module.exports = { base, INPUT, WAIT_MS, ENGINE, DESK, PHONE, step, ask, watch, prepared, browse, textsOf, saidIn, tooWide, hold, fillForm,
  posted, act, written };

// --- the walk ---------------------------------------------------------------------------------------------------------------
// A press and what the server answered it; a refusal ends the walk, in the server's own words.
async function posted(tab, suffix, press) {
  const [answer] = await Promise.all([tab.waitForResponse(response => response.request().method() === 'POST'
    && new URL(response.url()).pathname.endsWith(suffix)), press()]);
  if (answer.status() >= 400) throw new Error(`${suffix} answered ${answer.status()}: ${await answer.text()}`);
  return answer;
}

// One act on the document: sent, taken, and the document drawn again.
async function act(tab, press) {
  await posted(tab, '/note', press);
  await tab.waitForSelector('#main:not(.waiting)');
}

// Lets the server's loop do one step at a time until the document is there, and names each step as the page showed it.
async function written(tab, onFirst = async () => {}) {
  const names = [];
  for (;;) {
    const words = await tab.innerText('#statusWords');
    names.push(words);
    if (names.length === 1) await onFirst();
    await ask({ ask: 'step' });
    await tab.waitForFunction(before => document.querySelector('#statusWords')?.textContent !== before, words);
    if (await tab.$('#noteTitle')) return names;
    if (!await tab.$('#statusWords')) throw new Error(`the document was not written: ${await tab.innerText('#main')}`);
  }
}

async function walk(tab) {
  const wide = {};
  // the same screen at a phone's width: what does not fit it, then the desktop's size again
  const phone = async name => {
    const shot = async width => {
      if (INPUT.shots) await tab.screenshot({ path: path.join(INPUT.shots, `walk_${name}_${width}.png`), fullPage: true });
    };
    await shot(DESK.width);
    await tab.setViewportSize(PHONE);
    await tab.waitForTimeout(100);
    wide[name] = await tooWide(tab);
    await shot(PHONE.width);
    await tab.setViewportSize(DESK);
    await tab.waitForTimeout(100);
  };

  await tab.goto(`${base}/dictation/`);
  await tab.waitForSelector('#listTitle');
  step('list', await textsOf(tab, '.empty'));
  await phone('list');

  // the form: the name to print is asked for once; Automatic is chosen already
  await tab.click('[data-action="new"]');
  await tab.fill('#printName', INPUT.name);
  await posted(tab, '/api/dictation-print-name', () => tab.click('[data-action="save-name"]'));
  step('form', { signer: await tab.innerText('#signerName'), lines: await textsOf(tab, '.dictate-line'),
    chosen: await tab.$eval('#template', list => [list.value, list.selectedOptions[0].textContent]), kinds: await tab.$$eval('#template option', all => all.length) });
  await fillForm(tab);
  await phone('form');

  // two takes, the first long enough for a second piece of the recording
  await tab.waitForTimeout(1000);
  const start = tab.waitForResponse(response => response.request().method() === 'POST' && new URL(response.url()).pathname === '/api/dictations');
  await hold(tab, INPUT.holds[0]);
  const { id } = await (await start).json();
  await tab.waitForTimeout(800);
  await hold(tab, INPUT.holds[1]);
  await posted(tab, '/finish', () => tab.click('#finishButton'));
  await tab.waitForSelector('#listTitle');
  await ask({ ask: 'transcribe', id });
  await tab.waitForFunction(() => /Words ready to check/.test(document.querySelector('.rows')?.innerText || ''));

  // the words: played, corrected and confirmed
  await tab.click(`[data-action="open"][data-id="${id}"]`);
  await tab.waitForSelector('#wordsTitle');
  const words = { machine: await tab.inputValue('#fixText') };
  await tab.click('[data-action="play-all"]');
  await tab.waitForFunction(() => window.played.length === 1);
  await tab.click('#words [data-action="hear"][data-i="5"]');
  await tab.waitForFunction(() => window.played.length === 2);
  step('words', { ...words, played: await tab.evaluate(() => window.played) });
  await phone('words');
  await tab.fill('#fixText', INPUT.said);
  await posted(tab, '/transcript', () => tab.click('[data-action="confirm-words"]'));

  // the document, written while its steps are on the screen
  await tab.waitForSelector('#statusWords');
  step('steps', await written(tab, () => phone('writing')));
  const drawn = async () => ({ kind: await tab.innerText('#noteTitle'), title: await tab.innerText('#docTitle'),
    headings: await textsOf(tab, '.paper h3 .heading'), lines: await textsOf(tab, '.paper .line'),
    columns: await textsOf(tab, '.paper thead th'),
    rows: await tab.$$eval('.paper tbody tr[id^="line-"]', rows => rows.map(row => [...row.querySelectorAll('[data-cell]')]
      .map(cell => (cell.firstChild?.nodeType === 3 ? cell.firstChild.data.trim() : '')))),
    tags: await textsOf(tab, '.paper .tag'), findings: await textsOf(tab, '.finding-note'), open: await textsOf(tab, '#stillOpen li'),
    can_sign: await tab.$eval('#signButton', sign => !sign.disabled) });
  step('review', await drawn());
  await phone('review');

  // the first thing to check: its correction used; the second: shown at its row, whose cells open for typing, and the row
  // changed from what was found, which answers it
  await act(tab, () => tab.click('.finding [data-action="use-fix"]'));
  await tab.click('.finding [data-action="play-said"]');
  await tab.waitForFunction(() => window.played.length === 3);
  await tab.click('.finding [data-action="goto"]');
  const row = await tab.evaluate(() => document.activeElement.id);
  await tab.click(`#${row} [data-cell="2"]`);
  const box = await tab.evaluate(() => document.activeElement.id);
  await phone('row');
  await tab.click('[data-action="cancel-edit"]');
  await tab.click('.finding [data-action="edit"]');
  await tab.fill(`#${box}`, INPUT.shape);
  await act(tab, () => tab.click('[data-action="save-edit"]'));
  await tab.click('tr[id^="columns-"] [data-cell="3"]');  // a column's title, the same way
  await phone('columns');
  await tab.fill('#edit3', INPUT.column);
  await act(tab, () => tab.click('[data-action="save-edit"]'));
  step('checked', { box, done: await tab.innerText('#checkDone'), ...await drawn() });

  // a line changed by the keyboard alone, and what was changed read by another check, asked for the same way
  await tab.focus('.paper .line');
  await tab.keyboard.press('Enter');
  await tab.waitForSelector('#edit0');
  await phone('line');
  await tab.fill('#edit0', INPUT.line);
  await act(tab, () => tab.keyboard.press('Enter'));
  const again = { offer: await tab.innerText('#changedSince') };
  await phone('changed since');
  await tab.focus('#changedSince [data-action="check-again"]');
  await posted(tab, '/check-again', () => tab.keyboard.press('Enter'));
  await tab.waitForSelector('#statusWords');
  step('again', { ...again, steps: await written(tab), offered: Boolean(await tab.$('#changedSince')), done: await tab.innerText('#checkDone'), ...await drawn() });

  // then a change asked for in words
  await tab.fill('#askText', INPUT.change);
  await posted(tab, '/note', () => tab.click('[data-action="ask"]'));
  await tab.waitForSelector('#statusWords');
  step('change', { steps: await written(tab), said: await textsOf(tab, '.notice.info p'), ...await drawn() });
  await phone('changed');

  // signed as it stands on the screen
  await tab.click('#signButton');
  await tab.waitForSelector('#signDialog[open]');
  step('box', await tab.innerText('#signText'));
  await phone('box');
  await posted(tab, '/sign', () => tab.click('[data-action="sign-go"]'));
  await tab.waitForSelector('#signedTitle');
  step('signed', { title: await tab.innerText('#signedTitle'), at: await tab.innerText('.signed-at'), coded: await tab.getAttribute('.signed a.link', 'href') });
  await phone('signed');
  const files = {};
  for (const words of ['Download PDF', 'Download Word']) {
    const [download] = await Promise.all([tab.waitForEvent('download'), tab.click(`.downloads a:has-text("${words}")`)]);
    files[download.suggestedFilename()] = crypto.createHash('sha256').update(fs.readFileSync(await download.path())).digest('hex');
  }
  step('files', files);
  await tab.click('[data-action="list"]');
  await tab.waitForSelector('#listTitle');
  step('list-signed', await tab.$$eval('.row', rows => rows.map(each => [each.dataset.id, each.querySelector('.row-state').innerText])));
  step('wide', wide);
}

if (require.main === module) browse(walk);
