'use strict';
/*
 * Dictation Studio's browser walk (the build plan's G7; laneINT2's walk repair, WALK-REPAIR.md) in Chromium, driven by
 * tests/test_dictation_walk.py against the live application with every lane real: its own templates, sessions, policy
 * and static files (collected, served by WhiteNoise), lane A's routes, lane W's transcription and lane T's note writer
 * (both in replay mode: no vendor call), lane N's review and sign, lane R's printed files and hand-off.
 *
 * One doctor, one browser context (one cookie jar), Chromium's fake microphone playing the test's synthetic WAV file:
 *   sign in; the list (empty); New dictation: a name to print refused (his sign-in name), then saved; the Dictate screen
 *   as it opened (lane B's A7: in Auto); the template (none chosen by hand for an Auto walk: INPUT.template 'auto'), the
 *   six typed fields, the synthetic box; two takes held with the mouse (the first released in segment 2, the second
 *   pressed there); Finish; the list (Transcribing) - ASK transcribe - (Words ready to check); the words screen: Play all,
 *   a word tapped, the words confirmed empty (refused), the corrected words confirmed; Writing the note - ASK write - the
 *   note: Play all and an entry's Play, every open part acted on by the page's own buttons (the first Type it saved empty
 *   first: refused), the drawn lines read back as the browser renders them; a second tab of the same session changes the
 *   place of service; this tab's Sign (refused: changed), then Sign again; the signed screen and both downloads; the
 *   list (Signed); a second dictation started and discarded.
 * Every request the page makes to Dictation's routes, the sign-in and the session ping is logged with its answer's
 * status; JSON bodies are kept, a segment's body by its length and offset headers. What the browser plays is read from
 * AudioBufferSourceNode.start, wrapped before the page loads (the browser's own call: offset and duration).
 * Protocol: 'STEP <name> <json>' one per step; 'ASK <json>' a question the Python test answers with one JSON line on
 * stdin (the worker's two stages, run there on lane W's own jobs, and database snapshots around each refusal); 'DONE';
 * 'ERROR <text>' if the script itself failed. Its input is JSON in DICTATION_WALK_INPUT; the synthetic password is never
 * printed.
 *   node tests/frontend/dictation_walk_browser.cjs <live server url>
 */
const crypto = require('node:crypto');
const fs = require('node:fs');
const readline = require('node:readline');
const { PLAYWRIGHT } = require('../../ops/walk.cjs');

const [base] = process.argv.slice(2);
const INPUT = JSON.parse(process.env.DICTATION_WALK_INPUT || '{}');
const WAIT_MS = 60000;
const DETAIL = /^\/api\/dictations\/[0-9a-f-]{36}$/;

function out(line) {
  process.stdout.write(`${line}\n`);
}

function step(name, data = {}) {
  out(`STEP ${name} ${JSON.stringify(data)}`);
}

// --- questions to the Python test, one JSON line each way ------------------------------------------------------------
const answers = [];
const waiting = [];
const input = readline.createInterface({ input: process.stdin });
input.on('line', line => {
  const answer = JSON.parse(line);
  if (waiting.length) waiting.shift()(answer);
  else answers.push(answer);
});

function ask(question) {
  out(`ASK ${JSON.stringify(question)}`);
  return new Promise(resolve => (answers.length ? resolve(answers.shift()) : waiting.push(resolve)));
}

const sha256 = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const attr = value => String(value).replace(/["\\]/g, '\\$&');

// --- what the page asks of the server ----------------------------------------------------------------------------------
function watch(tab, log, answersByState) {
  const entries = new Map();
  tab.on('request', request => {
    const url = new URL(request.url());
    if (!/^\/(api\/dictation|login|session\/activity)/.test(url.pathname)) return;
    const headers = request.headers();
    const entry = { tab: tab.label, method: request.method(), path: url.pathname + url.search, status: null, headers: {} };
    for (const [name, value] of Object.entries(headers)) if (/^x-dictation-|^content-type$/.test(name)) entry.headers[name] = value;
    const body = request.postDataBuffer();
    if (body) {
      entry.bytes = body.length;
      if (/json/.test(headers['content-type'] || '')) entry.json = JSON.parse(body.toString('utf8') || 'null');
    }
    entries.set(request, entry);
    log.push(entry);
  });
  tab.on('response', async response => {
    const entry = entries.get(response.request());
    if (!entry) return;
    entry.status = response.status();
    const path = new URL(response.url()).pathname;
    if (entry.method === 'GET' && (path === '/api/dictations' || DETAIL.test(path)) && response.status() === 200) {
      const answer = await response.json().catch(() => null);
      if (answer && path === '/api/dictations') answersByState.list.push(answer);
      else if (answer) answersByState.detail[answer.state] = answer;
    }
    if (entry.status >= 400) entry.answer = await response.json().catch(() => null);
  });
  tab.on('requestfailed', request => {
    const entry = entries.get(request);
    if (entry) entry.failed = request.failure()?.errorText || 'failed';
  });
}

async function shown(tab, selector) {
  await tab.waitForSelector(`${selector}:not([hidden])`, { timeout: WAIT_MS });
  return tab.innerText(selector);
}

async function plays(tab) {
  return tab.evaluate(() => window.walkPlays.slice());
}

async function newPlay(tab, before) {
  try {
    await tab.waitForFunction(count => window.walkPlays.length > count, before, { timeout: WAIT_MS });
  } catch (error) {  // the page says why in its status line (Player.load's refusal), never silently
    throw new Error(`nothing played: ${await tab.innerText('#status').catch(() => '')} (${error.message.split('\n')[0]})`);
  }
  return (await plays(tab))[before];
}

async function hold(tab, ms) {
  const box = await tab.locator('#talk').boundingBox();
  await tab.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await tab.mouse.down();
  await tab.waitForTimeout(ms);
  await tab.mouse.up();
}

// A refusal the walk did not make on purpose ends it at once, named: its request and the server's sentence. The walk's
// own refusals are marked expected as each is met.
function expect(log, method, suffix) {
  const entry = [...log].reverse().find(item => item.method === method && item.path.endsWith(suffix) && item.status >= 400);
  if (entry) entry.expected = true;
}

function checkpoint(log, where) {
  const refused = log.filter(item => (item.status >= 400 || item.failed && !item.path.includes('/files/')) && !item.expected);
  if (refused.length) {
    const first = refused[0];
    throw new Error(`${where}: ${first.method} ${first.path} answered ${first.status || first.failed}: ${JSON.stringify(first.answer)}`);
  }
}

// A wait that times out names the refusal behind it, when there is one (a Finish never sent after a refused segment).
async function named(log, where, promise) {
  try {
    return await promise;
  } catch (error) {
    checkpoint(log, where);
    throw error;
  }
}

const isPost = suffix => response => response.request().method() === 'POST' && new URL(response.url()).pathname.endsWith(suffix);
const isDetailRead = response => response.request().method() === 'GET' && DETAIL.test(new URL(response.url()).pathname);

// One act on the note: the click (and, for a box, the words typed and Save), its POST answered, the note read again
// and drawn. Answers the act's status.
async function act(tab, click, typed = null) {
  await tab.evaluate(() => { window.walkDrawn = page.dictation; });  // the detail the page drew before this act
  const posted = tab.waitForResponse(isPost('/note'), { timeout: WAIT_MS });
  const reread = tab.waitForResponse(isDetailRead, { timeout: WAIT_MS });
  await click();
  if (typed !== null) {
    await tab.waitForSelector('#lineEdit', { timeout: WAIT_MS });
    await tab.fill('#lineEdit', typed);
    await tab.click('[data-action="save-line"]');
  }
  const response = await posted;
  await reread;
  // the page has read the note again and drawn it (openDictation sets a new detail, then draws at once): never the
  // next choice from the drawing before this act's answer
  await tab.waitForFunction(() => page.dictation !== window.walkDrawn, null, { timeout: WAIT_MS });
  return response.status();
}

const review = tab => tab.evaluate(() => page.dictation && page.dictation.review);  // the page's own copy, as drawn
const signable = tab => tab.$eval('#signButton', button => !button.disabled);
const drawnLines = tab => tab.$$eval('#noteLines .line-text', spans => spans.map(span => span.innerText));

// The next of the page's own buttons a doctor clicks, in the sign path test's order (tests/test_dictation_sign_path.py):
// each undecided entry of "Not in the note" (the identifier put back into the first sentence offered, the rest left
// out), then each open item (V1-D-26's third answer where offered; the first flag and every gap typed; else Not done,
// else Not applicable - a question offers only the fixed answers that can read true, FID2R-2 of round 2 - else typed).
function nextClick(note, buttons, chosen) {
  const decide = buttons.filter(button => button.action === 'decide');
  for (const entry of [...note.not_in_note, ...note.used_and_set_aside]) {
    if (entry.decision || !entry.choices.length) continue;
    const mine = decide.filter(button => button.entry === entry.id);
    if (!mine.length) throw new Error(`the page draws no choice for the open entry ${entry.id}`);
    if (entry.reason === 'identifier') return { dataset: mine.find(button => button.choice === 'put_back' && button.sentence) };
    return { dataset: mine.find(button => button.choice === 'leave_out') };
  }
  const answer = buttons.filter(button => button.action === 'answer');
  for (const item of note.items) {
    const mine = Object.fromEntries(answer.filter(button => button.item === item.id).map(button => [button.choice, button]));
    if (!Object.keys(mine).length) throw new Error(`the page draws no choice for the open item ${item.id}`);
    if (mine.sedation_elsewhere) return { dataset: mine.sedation_elsewhere };
    if (mine.typed && (item.kind === 'gap' || !chosen.typed)) {
      chosen.typed = true;
      return { dataset: mine.typed, typed: true };
    }
    const fixed = mine.not_done || mine.not_applicable || mine.leave_out;
    if (fixed) return { dataset: fixed };
    if (!mine.typed) throw new Error(`the open item ${item.id} offers nothing to answer it`);
    return { dataset: mine.typed, typed: true };  // a question answered by typing alone
  }
  throw new Error(`nothing left to click while the page counts ${note.open_count} open`);
}

function selectorOf(dataset) {
  return Object.entries(dataset).filter(([name]) => name !== 'text').map(([name, value]) => `[data-${name}="${attr(value)}"]`).join('');
}

async function signIn(tab) {
  await tab.goto(`${base}/login/`);
  await tab.fill('input[name="username"]', INPUT.username);
  await tab.fill('input[name="password"]', process.env.DICTATION_WALK_PASSWORD || '');
  await Promise.all([tab.waitForNavigation(), tab.click('form.login-form button[type="submit"]')]);
}

async function fillTyped(tab, typed) {
  // lane B's A7: the screen opens in Auto, so an Auto walk chooses nothing; a walk by hand chooses its type
  if (INPUT.template !== 'auto') await tab.selectOption('#template', INPUT.template);
  for (const [key, value] of Object.entries(typed)) {
    if (key === 'insurance') await tab.selectOption(`[data-typed="${key}"]`, value);
    else await tab.fill(`[data-typed="${key}"]`, value);
  }
}

async function main() {
  const { chromium } = require(PLAYWRIGHT);
  const browser = await chromium.launch({ headless: true, args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
    `--use-file-for-fake-audio-capture=${INPUT.wav}%noloop`, '--autoplay-policy=no-user-gesture-required'] });
  const log = [];
  const answersByState = { list: [], detail: {} };
  const errors = [];
  try {
    const context = await browser.newContext({ acceptDownloads: true, viewport: { width: 1280, height: 1000 } });
    await context.addInitScript(() => {
      window.walkPlays = [];
      const start = AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start = function walkStart(when, offset, duration) {
        window.walkPlays.push([offset ?? 0, duration ?? null, this.buffer ? this.buffer.duration : null]);
        return start.call(this, when, offset, duration);
      };
    });
    const tab = await context.newPage();
    tab.label = 'one';
    tab.on('pageerror', error => errors.push(String(error)));
    tab.on('console', message => {
      if (message.type() === 'error' && !/Failed to load resource/.test(message.text())) errors.push(message.text());
    });
    watch(tab, log, answersByState);

    // sign in; the list, empty
    await signIn(tab);
    await tab.goto(`${base}/dictation/`);
    await tab.waitForSelector('#listTitle', { timeout: WAIT_MS });
    step('list-empty', { rows: await tab.$$eval('.row', rows => rows.length), empty: await tab.$$eval('.empty', ps => ps.map(p => p.innerText)) });

    // New dictation: the name to print, refused as his sign-in name, then saved
    await tab.click('[data-action="new"]');
    await tab.waitForSelector('#printName', { timeout: WAIT_MS });
    const nameBefore = await ask({ ask: 'snapshot', label: 'name-refused-before' });
    await tab.fill('#printName', INPUT.username);
    await tab.click('[data-action="save-name"]');
    step('name-refused', { text: await shown(tab, '#nameError'), before: nameBefore });
    expect(log, 'POST', '/api/dictation-print-name');
    await ask({ ask: 'snapshot', label: 'name-refused-after' });
    await tab.fill('#printName', INPUT.name);
    await Promise.all([tab.waitForResponse(isPost('/api/dictation-print-name')), tab.click('[data-action="save-name"]')]);
    step('name-saved', { signer: await tab.innerText('#signerName', { timeout: WAIT_MS }) });
    step('dictate', { chosen: await tab.$eval('#template', select => select.value),
      options: await tab.$$eval('#template option', options => options.map(option => [option.value, option.textContent])),
      lines: await tab.$$eval('#dictateLines .dictate-line', ps => ps.map(p => p.textContent)),
      cues: await tab.$$eval('#cues li', items => items.map(item => item.textContent)) });

    // the template, the typed fields, the box: the microphone arms; two takes, then Finish
    await fillTyped(tab, INPUT.typed);
    await tab.check('#attest');
    await tab.waitForSelector('#talk:not([disabled])', { timeout: WAIT_MS });
    await tab.waitForTimeout(1000);  // a whole pre-roll in the ring
    const started = tab.waitForResponse(response => response.request().method() === 'POST'
      && new URL(response.url()).pathname === '/api/dictations', { timeout: WAIT_MS });
    await hold(tab, INPUT.holds[0]);
    const id = (await (await started).json()).id;
    checkpoint(log, 'the start');
    await tab.waitForTimeout(1500);
    await hold(tab, INPUT.holds[1]);
    await tab.waitForTimeout(800);
    step('recorded', { id, clock: await tab.innerText('#clock') });
    checkpoint(log, 'the recording');
    await named(log, 'Finish', Promise.all([tab.waitForResponse(isPost('/finish'), { timeout: WAIT_MS }),
      tab.click('[data-action="finish"]')]));
    checkpoint(log, 'Finish');
    await tab.waitForSelector('#listTitle', { timeout: WAIT_MS });
    step('finished', { rows: await tab.$$eval('.row', rows => rows.map(row => row.innerText)) });

    // lane W's transcription (replay), then the list shows the words are ready
    step('transcribed', await ask({ ask: 'transcribe', id }));
    await tab.waitForFunction(() => /Words ready to check/.test(document.querySelector('.rows')?.innerText || ''), null, { timeout: WAIT_MS });
    step('list-transcribed', { rows: await tab.$$eval('.row', rows => rows.map(row => [...row.querySelectorAll('span')].map(span => span.innerText))) });

    // the words: Play all, a word tapped, the words confirmed empty (refused), then corrected and confirmed
    await tab.click(`[data-action="open"][data-id="${id}"]`);
    await tab.waitForSelector('#wordsTitle', { timeout: WAIT_MS });
    const words = { subtitle: await tab.innerText('.subtitle'), buttons: await tab.$$eval('#words .word', spans => spans.map(span => span.innerText)) };
    await tab.click('[data-action="play-all"]');
    words.play_all = await newPlay(tab, 0);
    await tab.click(`#words [data-action="hear"][data-i="${INPUT.tap}"]`);
    words.tap = await newPlay(tab, 1);
    step('words', words);
    const wordsBefore = await ask({ ask: 'snapshot', id, label: 'words-refused-before' });
    await tab.fill('#fixText', ' ');
    await Promise.all([tab.waitForResponse(isPost('/transcript')), tab.click('[data-action="confirm-words"]')]);
    step('words-refused', { text: await shown(tab, '#wordsError'), before: wordsBefore });
    expect(log, 'POST', '/transcript');
    await ask({ ask: 'snapshot', id, label: 'words-refused-after' });
    await tab.fill('#fixText', INPUT.confirmed);
    await Promise.all([tab.waitForResponse(isPost('/transcript')), tab.click('[data-action="confirm-words"]')]);
    await named(log, 'the confirmation', tab.waitForSelector('#statusTitle', { timeout: WAIT_MS }));
    checkpoint(log, 'the confirmation');
    await tab.waitForSelector('#statusTitle', { timeout: WAIT_MS });
    step('writing', { progress: await tab.innerText('.progress'), title: await tab.innerText('#statusTitle') });

    // lane T's note writer (replay), then the note
    step('written', await ask({ ask: 'write', id }));
    await tab.waitForSelector('#noteTitle', { timeout: WAIT_MS });
    const first = await review(tab);
    const note = { lines: await drawnLines(tab), open: await tab.innerText('#openCount'), open_count: first.open_count,
      type: await tab.$eval('#noteType > p', p => p.textContent).catch(() => null) };
    await tab.click('#main [data-action="play-all"]');
    note.play_all = await newPlay(tab, 2);
    const entry = first.not_in_note.find(item => item.positions.length);
    await tab.click(`[data-action="play-entry"][data-entry="${attr(entry.id)}"]`);
    note.entry = { id: entry.id, positions: entry.positions, play: await newPlay(tab, 3) };
    step('note', note);

    // every open part, by the page's own buttons; the first Type it saved with nothing typed first (refused)
    const chosen = { typed: false };
    const acts = [];
    for (let round = 0; !(await signable(tab)); round++) {
      if (round > 60) throw new Error('the acts do not converge');
      const current = await review(tab);
      const buttons = await tab.$$eval('[data-action="decide"], [data-action="answer"]', elements => elements.map(element => ({ ...element.dataset })));
      const next = nextClick(current, buttons, chosen);
      const click = () => tab.click(selectorOf(next.dataset));
      if (next.typed && !acts.some(item => item.refused)) {
        const before = await ask({ ask: 'snapshot', id, label: 'act-refused-before' });
        const status = await act(tab, click, '');
        acts.push({ dataset: next.dataset, status, refused: true, text: await shown(tab, '#noteError'), before });
        expect(log, 'POST', '/note');
        await ask({ ask: 'snapshot', id, label: 'act-refused-after' });
      }
      const status = await act(tab, click, next.typed ? INPUT.answer : null);
      acts.push({ dataset: next.dataset, status, open_before: current.open_count, open_after: (await review(tab)).open_count });
    }
    checkpoint(log, 'the acts');
    step('acts', { acts, ask: await tab.evaluate(() => page.ask) });

    // D609: Sign's first step - the lines chosen by one click are checked against the dictation (the loop's job, asked of
    // the test); the review is read only meanwhile, and the check's end opens the Sign box, cancelled here
    const checkAsked = tab.waitForResponse(isPost('/check-lines'), { timeout: WAIT_MS });
    const chosenLines = await tab.$$eval('#noteLines .chosen', spans => spans.length);
    const chosenButtons = await tab.$$eval('[data-action="answer-fact"]', buttons => buttons.map(button => button.innerText));
    await tab.click('#signButton');
    const checkAnswer = await checkAsked;
    await tab.waitForSelector('#lineCheck.checking', { timeout: WAIT_MS });
    const checking = { status: checkAnswer.status(), chosen: chosenLines, fact_buttons: chosenButtons,
      sign_disabled: await tab.$eval('#signButton', button => button.disabled), text: await tab.innerText('#lineCheck') };
    checking.ran = await ask({ ask: 'check', id });
    await tab.waitForSelector('#signDialog[open]', { timeout: WAIT_MS });
    checking.box = await tab.innerText('#signText');
    await tab.click('[data-action="sign-cancel"]');
    checkpoint(log, 'the line check');
    step('checked', checking);

    // a second tab of the same session changes the place of service; this tab's Sign is then refused (N12)
    const stale = { lines: await drawnLines(tab), review: await review(tab) };
    const two = await context.newPage();
    two.label = 'two';
    two.on('pageerror', error => errors.push(`two: ${String(error)}`));
    watch(two, log, { list: [], detail: {} });
    await two.goto(`${base}/dictation/#d/${id}`);
    await two.waitForSelector('#noteTitle', { timeout: WAIT_MS });
    const edited = await act(two, () => two.click('[data-action="edit-typed"][data-field="place_of_service"]'), INPUT.place);
    await two.close();
    const signBefore = await ask({ ask: 'snapshot', id, label: 'sign-refused-before' });
    await tab.click('#signButton');
    await tab.waitForSelector('#signDialog[open]', { timeout: WAIT_MS });
    const signText = await tab.innerText('#signText');
    const refusedSign = tab.waitForResponse(isPost('/sign'), { timeout: WAIT_MS });
    const reread = tab.waitForResponse(isDetailRead, { timeout: WAIT_MS });
    await tab.click('[data-action="sign-go"]');
    const refused = await refusedSign;
    await reread;
    expect(log, 'POST', '/sign');
    checkpoint(log, 'the refused Sign');
    step('sign-refused', { edited, status: refused.status(), text: await shown(tab, '#noteError'), stale_lines: stale.lines,
      stale_sha256: stale.review.shown_sha256, sign_box: signText, before: signBefore });
    await ask({ ask: 'snapshot', id, label: 'sign-refused-after' });

    // Sign again, on the note as it now stands
    await tab.waitForFunction(() => !document.querySelector('#signButton')?.disabled, null, { timeout: WAIT_MS });
    const final = { lines: await drawnLines(tab), review: await review(tab) };
    step('drawn', final);
    await tab.click('#signButton');
    await tab.waitForSelector('#signDialog[open]', { timeout: WAIT_MS });
    const signed = tab.waitForResponse(isPost('/sign'), { timeout: WAIT_MS });
    await tab.click('[data-action="sign-go"]');
    const signAnswer = await signed;
    checkpoint(log, 'the Sign');
    await tab.waitForSelector('#signedTitle', { timeout: WAIT_MS });
    const screen = { status: signAnswer.status(), title: await tab.innerText('#signedTitle'),
      note: await tab.$$eval('.signed .note', ps => ps.map(p => p.innerText)),
      coded: await tab.getAttribute('a.link[href^="/#"]', 'href'),
      downloads: await tab.$$eval('.downloads a.button', links => links.map(link => [link.innerText, link.getAttribute('href')])) };
    step('signed', screen);

    // both downloads, as the browser saves them
    for (const [format, label] of [['pdf', 'Download PDF'], ['docx', 'Download Word']]) {
      const [download] = await Promise.all([tab.waitForEvent('download', { timeout: WAIT_MS }), tab.click(`text=${label}`)]);
      const bytes = fs.readFileSync(await download.path());
      step(`download-${format}`, { name: download.suggestedFilename(), sha256: sha256(bytes), size: bytes.length,
        base64: bytes.toString('base64') });
      bytes.fill(0);
      await download.delete();
    }

    // the list: the signed note
    await tab.click('[data-action="list"]');
    await tab.waitForSelector('#listTitle', { timeout: WAIT_MS });
    step('list-signed', { rows: await tab.$$eval('.row', rows => rows.map(row => [row.dataset.id, ...[...row.querySelectorAll('span')].map(span => span.innerText)])) });

    // a second dictation, started by a press and discarded
    await tab.click('[data-action="new"]');
    await tab.waitForSelector('#dictateTitle', { timeout: WAIT_MS });
    await fillTyped(tab, INPUT.typed);
    await tab.check('#attest');
    await tab.waitForSelector('#talk:not([disabled])', { timeout: WAIT_MS });
    await tab.waitForTimeout(600);
    const secondStart = tab.waitForResponse(response => response.request().method() === 'POST'
      && new URL(response.url()).pathname === '/api/dictations', { timeout: WAIT_MS });
    await hold(tab, 1500);
    const second = (await (await secondStart).json()).id;
    await tab.waitForTimeout(600);
    const discarded = tab.waitForResponse(isPost('/discard'), { timeout: WAIT_MS });
    const sentBefore = log.length;
    await tab.click('[data-action="discard"]');
    // Discard asks first (PAGE-8 of the review repair): the dialog opens and nothing is sent until its own Discard
    await tab.waitForSelector('#discardDialog[open]', { timeout: WAIT_MS });
    const askedFirst = log.slice(sentBefore).filter(entry => /\/discard$/.test(String(entry.path || entry.url || ''))).length === 0;
    await tab.click('#discardDialog [data-action="discard-go"]');
    const discardAnswer = await discarded;
    await tab.waitForSelector('#listTitle', { timeout: WAIT_MS });
    await tab.waitForFunction(() => document.querySelectorAll('.row').length === 1, null, { timeout: WAIT_MS });
    step('discarded', { id: second, status: discardAnswer.status(), asked_first: askedFirst, rows: await tab.$$eval('.row', rows => rows.map(row => row.dataset.id)) });

    checkpoint(log, 'the end');
    step('log', { requests: log, answers: answersByState, errors, plays: await plays(tab) });
    await context.close();
    out('DONE');
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  out(`ERROR ${String(error && error.stack || error).replace(/\s+/g, ' ').slice(0, 3000)}`);
  process.exitCode = 1;
}).finally(() => input.close());
