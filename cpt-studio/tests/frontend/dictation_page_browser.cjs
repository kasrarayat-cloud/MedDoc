'use strict';
/*
 * Round 3's page findings in Chromium (laneINT2/REVIEW-REPAIR-3.md: SIGN3-1, R3PG-1 to R3PG-4; later rounds', lane
 * B's T8 table note, its second repair's Type it and D796's Add a row, and lane B's A7 Auto screens beside them),
 * driven by tests/test_dictation_page_browser.py against the live application - its own page, static files, lane A's
 * routes and the real Sign - with Chromium's fake microphone playing the test's synthetic WAV. A failure the scenario needs (a store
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
  // lane B's B6m (the lead's D896 Q2, round 14's R14-VIEW-1): a table note opened while its check is queued - on a desktop
  // and on a phone - read only, said at its top with the focus there, by keyboard and to a screen reader; a press sends
  // nothing; the check landing draws the note again with no reload, the focus never on <body>
  async tablewait(tab, log) { return tableWaitScenario(tab, log, false); },
  async tablewait_phone(tab, log) { return tableWaitScenario(tab, log, true); },
  // R14-VIEW-1, R14-VIEW-2: a note drawn with no check out (its check lost: every row his to check); a check queued then
  // (the lost check's one re-check); his answer by keyboard - refused 409 `checking` in the act's own words, the note
  // drawn read only, the sentence at its top in view with the focus on it
  async tablequeued(tab, log) {
    await tab.setViewportSize({ width: 1280, height: 900 });
    await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
    await tab.waitForSelector('#main [data-action="answer"][data-choice="keep_row"]', { timeout: WAIT_MS });
    const before = await tableView(tab);
    await tab.focus('#main [data-action="answer"][data-choice="keep_row"]');
    await ask({ ask: 'queue_table_check', id: INPUT.id });
    const refused = tab.waitForResponse(response => response.url().endsWith('/note'), { timeout: WAIT_MS });
    await tab.keyboard.press('Enter');
    const status = (await refused).status();
    await tab.waitForSelector('#tableCheck', { timeout: WAIT_MS });
    await tab.waitForTimeout(500);
    const waiting = await tableView(tab);
    await ask({ ask: 'run_table_check', id: INPUT.id });
    await tab.waitForSelector('#tableCheck', { state: 'detached', timeout: WAIT_MS });
    await tab.waitForTimeout(500);
    return { before, status, waiting, after: await tableView(tab), posts: postsSeen(log) };
  },
  // lane B's B6n (the lead's D899, round 15's R15-VIEW-1): one poll of the table check's wait fails - answered 503 as a
  // restart answers it, or dropped (INPUT.how 'abort') - on a desktop and on a phone: the note stays read only, said at
  // its top, and is read again after the longer wait; the check landing draws it again with no reload
  async tablefail(tab, log) { return tableFailScenario(tab, log, false); },
  async tablefail_phone(tab, log) { return tableFailScenario(tab, log, true); },
  // R15-VIEW-1's variant R14-VIEW-2 names: a note drawn with its check lost; his Type it opened and typed; the check
  // queued then; his Save refused 409 `checking` - his words kept read only under the sentence; ONE poll dropped; the
  // check lands: his box open again with his words, and his Save sends exactly them
  async tabletyped(tab, log) {
    await tab.setViewportSize({ width: 1280, height: 900 });
    await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
    await tab.waitForSelector('#main [data-action="answer"]', { timeout: WAIT_MS });
    await tab.evaluate(() => { window.__b6mDrawnOnce = true; });
    await tab.locator('#main [data-action="answer"][data-text="1"]').first().click();
    await tab.waitForSelector('#lineEdit', { timeout: WAIT_MS });
    await tab.fill('#lineEdit', INPUT.words);
    await ask({ ask: 'queue_table_check', id: INPUT.id });
    const refused = tab.waitForResponse(response => response.url().endsWith('/note'), { timeout: WAIT_MS });
    await tab.click('#main [data-action="save-line"]');
    const status = (await refused).status();
    await tab.waitForSelector('#tableCheck', { timeout: WAIT_MS });
    await tab.waitForTimeout(800);
    const kept = await typedBox(tab);
    const failed = await failOnePoll(tab, log, 'abort');
    const afterFail = { ...(await tableView(tab)), box: await typedBox(tab) };
    await ask({ ask: 'run_table_check', id: INPUT.id });
    await tab.waitForSelector('#tableCheck', { state: 'detached', timeout: WAIT_MS });
    await tab.waitForTimeout(500);
    const after = { ...(await tableView(tab)), box: await typedBox(tab) };
    const saved = tab.waitForResponse(response => response.url().endsWith('/note'), { timeout: WAIT_MS });
    await tab.click('#main [data-action="save-line"]');
    const savedStatus = (await saved).status();
    const notes = log.filter(entry => entry.method === 'POST' && entry.path.endsWith('/note'));
    const sent = JSON.parse(notes[notes.length - 1].request.postData() || '{}');
    return { status, kept, failed, after_fail: afterFail, after, saved_status: savedStatus, sent_op: sent.op || null,
      reads: detailReads(log), posts: postsSeen(log) };
  },
  // R15-VIEW-2: his own click outside the note column (beside it, on the top bar, right of it) puts the focus on <body>;
  // the polls that follow find the same drawing - the focus stays where he put it, the page stays where he scrolled it
  async tablebody(tab, log) {
    await tab.setViewportSize({ width: 1280, height: 900 });
    await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
    await tab.waitForSelector('#tableCheck', { timeout: WAIT_MS });
    await tab.evaluate(() => {
      window.__b6n = { draws: 0 };
      new MutationObserver(records => { window.__b6n.draws += records.filter(record => record.target.id === 'main').length; })
        .observe(document.querySelector('#main'), { childList: true });
    });
    const itemsY = await tab.evaluate(() => Math.max(0, Math.round(
      (document.querySelector('#itemsTitle')?.getBoundingClientRect().top || 0) + window.scrollY) - 200));
    const steps = [];
    for (const [label, scrollY, x, y] of [['beside the note column', 230, 60, 450], ['the top bar', itemsY, 640, 30],
      ['right of the note column', itemsY, 1220, 600]]) {
      await tab.evaluate(at => window.scrollTo(0, at), scrollY);
      await tab.waitForTimeout(200);
      const under = await tab.evaluate(({ x, y }) => {
        const at = document.elementFromPoint(x, y);
        return at ? { tag: at.tagName, in_main: Boolean(at.closest('#main')), link: Boolean(at.closest('a')),
          button: Boolean(at.closest('button')) } : null;
      }, { x, y });
      await tab.mouse.click(x, y);
      await tab.waitForTimeout(150);
      const clicked = await bodyView(tab);
      await nextPoll(tab, log);
      await nextPoll(tab, log);
      steps.push({ label, under, clicked, after: await bodyView(tab) });
    }
    return { steps, said: (await tableView(tab)).said, posts: postsSeen(log) };
  },

  // lane B's B6o (the lead's D906 (2)): a cell whose labels and words disagree, as the doctor reads its card - the card's
  // label and detail, its choices, 'Before you sign', and the note's lines (the cell printing nothing)
  async tablecard(tab, log) {
    await tab.setViewportSize({ width: 1280, height: 900 });
    await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
    await tab.waitForSelector('#noteTitle', { timeout: WAIT_MS });
    await tab.waitForTimeout(500);
    return { ...(await tab.evaluate(() => {
      const cards = [...document.querySelectorAll('#main li.item')].filter(item => item.id.startsWith('item-n2:'));
      return { cards: cards.map(card => ({ label: card.querySelector('strong')?.textContent || '',
        detail: card.querySelector('.detail')?.textContent || '',
        choices: [...card.querySelectorAll('button')].map(button => button.textContent),
        pressed: [...card.querySelectorAll('button')].filter(button => button.getAttribute('aria-pressed') === 'true'
          || button.classList.contains('primary')).length })),
      before: [...document.querySelectorAll('.before-sign li')].map(item => item.textContent),
      lines: [...document.querySelectorAll('#noteLines .line-text')].map(span => span.textContent) };
    })), posts: postsSeen(log) };
  },
  // lane B's B6o (the lead's D908, R16-VIEW-1): his focus on a control that stays on while the table check is out -
  // 'Your dictations' or 'Play all' - through the polls that draw nothing; then his Enter on it
  async tablefocus(tab, log) {
    await tab.setViewportSize({ width: 1280, height: 900 });
    await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
    await tab.waitForSelector('#tableCheck', { timeout: WAIT_MS });
    await tab.evaluate(() => {
      window.__b6n = { draws: 0 };
      new MutationObserver(records => { window.__b6n.draws += records.filter(record => record.target.id === 'main').length; })
        .observe(document.querySelector('#main'), { childList: true });
    });
    const steps = [];
    for (const action of ['play-all', 'list']) {
      await tab.focus(`#main [data-action="${action}"]`);
      const focused = await bodyView(tab);
      await nextPoll(tab, log);
      await nextPoll(tab, log);
      steps.push({ action, focused, after: await bodyView(tab) });
    }
    await tab.keyboard.press('Enter');  // on 'Your dictations', two polls after it took the focus
    await tab.waitForTimeout(1500);
    const left = await tab.evaluate(() => ({ hash: window.location.hash,
      title: document.querySelector('#main h1')?.textContent || '' }));
    return { steps, left, posts: postsSeen(log) };
  },
  // lane B's B6o (the lead's D908, R16-VIEW-2): a note drawn with its check lost; his Type it opened and typed; the check
  // queued then; the read his refused Save makes is DROPPED (not a poll) - the note kept, his words in their box; the
  // read after the longer wait draws it read only; the check lands; his Save sends exactly his words
  async tabletyped_dropped(tab, log) {
    await tab.setViewportSize({ width: 1280, height: 900 });
    await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
    await tab.waitForSelector('#main [data-action="answer"]', { timeout: WAIT_MS });
    await tab.evaluate(() => { window.__b6mDrawnOnce = true; });
    await tab.locator('#main [data-action="answer"][data-text="1"]').first().click();
    await tab.waitForSelector('#lineEdit', { timeout: WAIT_MS });
    await tab.fill('#lineEdit', INPUT.words);
    await ask({ ask: 'queue_table_check', id: INPUT.id });
    const state = { dropped: 0 };
    await tab.route(`**/api/dictations/${INPUT.id}`, async route => {
      if (!state.dropped && route.request().method() === 'GET') {
        state.dropped += 1;
        return route.abort('connectionreset');
      }
      return route.continue();
    });
    const refused = tab.waitForResponse(response => response.url().endsWith('/note'), { timeout: WAIT_MS });
    await tab.click('#main [data-action="save-line"]');
    const status = (await refused).status();
    const t0 = Date.now();
    while (!state.dropped && Date.now() - t0 < WAIT_MS) await tab.waitForTimeout(100);
    await tab.waitForTimeout(1500);
    const kept = { ...(await tableView(tab)), box: await typedBox(tab),
      message: await tab.evaluate(() => document.querySelector('#messageTitle')?.textContent || '') };
    await tab.waitForSelector('#tableCheck', { timeout: WAIT_MS });  // the read after the longer wait
    await tab.waitForTimeout(800);
    const waiting = { ...(await tableView(tab)), box: await typedBox(tab) };
    await ask({ ask: 'run_table_check', id: INPUT.id });
    await tab.waitForSelector('#tableCheck', { state: 'detached', timeout: WAIT_MS });
    await tab.waitForTimeout(500);
    const after = { ...(await tableView(tab)), box: await typedBox(tab) };
    const saved = tab.waitForResponse(response => response.url().endsWith('/note'), { timeout: WAIT_MS });
    await tab.click('#main [data-action="save-line"]');
    const savedStatus = (await saved).status();
    const notes = log.filter(entry => entry.method === 'POST' && entry.path.endsWith('/note'));
    const sent = JSON.parse(notes[notes.length - 1].request.postData() || '{}');
    return { status, dropped: state.dropped, kept, waiting, after, saved_status: savedStatus, sent_op: sent.op || null,
      reads: detailReads(log), posts: postsSeen(log) };
  },

  // lane B's B6p (the lead's D912 P3, R17-VIEW-1): as tabletyped_dropped, but the read after his refused Save AND the
  // read after the longer wait are both DROPPED - the page waits (its own state): the note drawn read only at once, the
  // check's sentence at its top, his words in their box, no act on - through both; the third read draws it by the server's
  // own item; the check lands; his Save sends exactly his words
  async tabletyped_dropped_twice(tab, log) {
    await tab.setViewportSize({ width: 1280, height: 900 });
    await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
    await tab.waitForSelector('#main [data-action="answer"]', { timeout: WAIT_MS });
    await tab.evaluate(() => { window.__b6mDrawnOnce = true; });
    await tab.locator('#main [data-action="answer"][data-text="1"]').first().click();
    await tab.waitForSelector('#lineEdit', { timeout: WAIT_MS });
    await tab.fill('#lineEdit', INPUT.words);
    await ask({ ask: 'queue_table_check', id: INPUT.id });
    const state = { dropped: 0 };
    await tab.route(`**/api/dictations/${INPUT.id}`, async route => {
      if (state.dropped < 2 && route.request().method() === 'GET') {
        state.dropped += 1;
        return route.abort('connectionreset');
      }
      return route.continue();
    });
    const refused = tab.waitForResponse(response => response.url().endsWith('/note'), { timeout: WAIT_MS });
    await tab.click('#main [data-action="save-line"]');
    const status = (await refused).status();
    const sample = async () => ({ ...(await tableView(tab)), box: await typedBox(tab),
      message: await tab.evaluate(() => document.querySelector('#messageTitle')?.textContent || '') });
    let t0 = Date.now();
    while (state.dropped < 1 && Date.now() - t0 < WAIT_MS) await tab.waitForTimeout(100);
    await tab.waitForTimeout(1500);
    const first = await sample();
    t0 = Date.now();
    while (state.dropped < 2 && Date.now() - t0 < WAIT_MS) await tab.waitForTimeout(100);
    const gap = Date.now() - t0;
    await tab.waitForTimeout(1500);
    const second = await sample();
    t0 = Date.now();  // the third read: it succeeds (the check still out)
    while (detailReads(log).filter(status_ => status_ === 200).length < 2 && Date.now() - t0 < WAIT_MS) {
      await tab.waitForTimeout(100);
    }
    await tab.waitForTimeout(800);
    const third = await sample();
    await ask({ ask: 'run_table_check', id: INPUT.id });
    await tab.waitForSelector('#tableCheck', { state: 'detached', timeout: WAIT_MS });
    await tab.waitForTimeout(500);
    const after = await sample();
    const saved = tab.waitForResponse(response => response.url().endsWith('/note'), { timeout: WAIT_MS });
    await tab.click('#main [data-action="save-line"]');
    const savedStatus = (await saved).status();
    const notes = log.filter(entry => entry.method === 'POST' && entry.path.endsWith('/note'));
    const sent = JSON.parse(notes[notes.length - 1].request.postData() || '{}');
    return { status, dropped: state.dropped, gap_ms: gap, first, second, third, after, saved_status: savedStatus,
      sent_op: sent.op || null, reads: detailReads(log), posts: postsSeen(log) };
  },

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

  // --- round 4 (laneINT2/REVIEW-REPAIR-4.md; D619 (3), (4), (5)) ---------------------------------------------------------
  // R4B-PG-1: Sign, its check asked slowly; Discard pressed meanwhile; the check run by the loop and ended
  async r4pg1(tab, log) {
    const asked = gate();
    await tab.route('**/check-lines', async route => { await asked.promise; await route.continue(); });
    await openNote(tab);
    await tab.click('#signButton');
    await tab.waitForTimeout(300);
    await tab.click('[data-action="discard"]');  // the button beside Sign, on while Sign's check is asked
    await tab.waitForSelector('#discardDialog[open]', { timeout: WAIT_MS });
    asked.open();
    await checking(tab);
    await ask({ ask: 'run_check', id: INPUT.id });  // every line agrees
    await tab.waitForTimeout(4500);  // past the next poll of the review
    const open = await dialogs(tab);
    // his click, aimed at the Discard box's own Discard (where e68e17f1d drew the Sign box's Sign over it)
    const target = await tab.locator('#discardDialog [data-action="discard-go"]').boundingBox();
    await tab.mouse.click(target.x + target.width / 2, target.y + target.height / 2);
    await tab.waitForTimeout(1500);
    return { sign_box_open_at_the_end: open.sign, discard_box_open_at_the_end: open.discard, posts: postsSeen(log) };
  },

  // R4B-PG-2: Sign, its check asked slowly; Discard pressed meanwhile and refused (lane A's own 409 while a check is out)
  async r4pg2(tab, log) {
    const asked = gate();
    await tab.route('**/check-lines', async route => { await asked.promise; await route.continue(); });
    await tab.route('**/discard', route => route.fulfill({ status: 409, contentType: 'application/json',
      body: JSON.stringify({ error: 'The lines you chose are being checked. You can discard it when this ends.',
        details: { refusal: 'discard_while_checking' } }) }));
    await openNote(tab);
    await tab.click('#signButton');
    await tab.waitForTimeout(300);
    await tab.click('[data-action="discard"]');
    await tab.waitForSelector('#discardDialog[open]', { timeout: WAIT_MS });
    asked.open();
    await checking(tab);
    const refused = tab.waitForResponse(response => response.url().endsWith('/discard'));
    await tab.click('#discardDialog [data-action="discard-go"]');
    await refused;
    await tab.waitForTimeout(300);
    const said = await boxes(tab);
    await ask({ ask: 'run_check', id: INPUT.id });
    await tab.waitForTimeout(4500);
    const atTheEnd = (await dialogs(tab)).sign;
    await tab.click('#signButton', { timeout: 3000 }).catch(() => {});  // his own fresh press
    await tab.waitForTimeout(1000);
    const afterHisPress = (await dialogs(tab)).sign;
    await tab.click('[data-action="sign-cancel"]', { timeout: 3000 }).catch(() => {});
    return { said, sign_box_open_at_the_end: atTheEnd, sign_box_after_his_press: afterHisPress, posts: postsSeen(log) };
  },

  // R4B-PG-3: a new dictation's start reaches the server, its answer slow; the dictation opened from his list and
  // discarded there, his Discard out while the start answers, then refused (503)
  async r4pg3(tab, log) {
    const startAnswer = gate();
    const hisAnswer = gate();
    let starts = 0;
    let discards = 0;
    let reached = 0;
    await tab.route('**/api/dictations', async route => {
      if (route.request().method() !== 'POST' || ++starts > 1) return route.continue();
      const response = await route.fetch();  // it reaches the server; its answer waits
      await startAnswer.promise;
      return route.fulfill({ response });
    });
    await tab.route('**/discard', async route => {
      if (++discards === 1) {
        await hisAnswer.promise;
        return route.fulfill(BUSY);  // his Discard: refused, nothing done
      }
      reached += 1;
      return route.continue();
    });
    await newTake(tab);
    await tab.waitForTimeout(1500);
    await tab.evaluate(() => { location.hash = ''; });
    await tab.waitForSelector('[data-action="open"]', { timeout: WAIT_MS });
    await tab.click('[data-action="open"]');
    await tab.waitForSelector('#talk', { timeout: WAIT_MS });
    const id = await tab.evaluate(() => location.hash.slice(3));
    await tab.click('[data-action="discard"]');
    await tab.waitForSelector('#discardDialog[open]', { timeout: WAIT_MS });
    await tab.click('[data-action="discard-go"]');
    await tab.waitForTimeout(500);
    startAnswer.open();  // the first screen's start answers while his Discard is out
    await tab.waitForTimeout(2000);
    hisAnswer.open();
    await tab.waitForTimeout(4000);
    return { server_after: await ask({ ask: 'server', id }), discards_reaching_the_server: reached, said: await boxes(tab),
      posts: postsSeen(log) };
  },

  // R4B-PG-4: Sign with the dictation loop down - the check queued, nothing takes it up; then past its bound
  async r4pg4(tab, log) {
    await openNote(tab);
    await tab.click('#signButton');
    await checking(tab);
    await tab.waitForTimeout(7000);  // two polls of the review
    const waiting = await tab.$eval('#checkWaits', element => element.innerText).catch(() => null);
    const enabled = await tab.$$eval('#main button', elements => elements.filter(element => !element.disabled)
      .map(element => element.dataset.action || ''));
    await ask({ ask: 'age_check', id: INPUT.id });  // the bound passes; nothing took the check up
    await tab.waitForFunction(() => !/Checking/.test(document.querySelector('#lineCheck')?.textContent || ''), null,
      { timeout: 15000 }).catch(() => {});
    const server = await ask({ ask: 'server', id: INPUT.id });
    const items = await tab.$$eval('#main .items li strong', elements => elements.map(element => element.textContent));
    let discard = '';
    if (await tab.click('[data-action="discard"]', { timeout: 3000 }).then(() => true, () => false)) {
      const answered = tab.waitForResponse(response => response.url().endsWith('/discard'), { timeout: 10000 });
      await tab.click('#discardDialog [data-action="discard-go"]', { timeout: 3000 }).catch(() => {});
      discard = await answered.then(response => `discard ${response.status()}`, () => '');
    }
    return { waiting, enabled, after_the_bound: { lines: server.lines, items }, discard, posts: postsSeen(log) };
  },

  // --- round 5 (laneINT2/REVIEW-REPAIR-5.md; D627): R5-SIGN-1 - the page's own idle timer opens the warning over the box
  // his own press opened; the warning then closes (his double click, his key's activity ping, another tab's deadline) and
  // his click lands where that box drew its own button. The test shortens the session's idle settings, nothing else.
  // D644's D640R-1: notes in review on a note type whose specialty was removed since, each opened by a fresh page load;
  // then the first note's Write it again in its own type
  async d640r1(tab, log) {
    const notes = [];
    for (const id of INPUT.ids) {
      await tab.goto('about:blank');
      await tab.goto(`${base}/dictation/#d/${id}`);
      await tab.waitForSelector('#noteTitle', { timeout: WAIT_MS });
      notes.push({ id, buttons: await tab.$$eval('[data-action="write-again"]',
        elements => elements.map(element => [element.dataset.template, element.textContent])) });
    }
    await tab.goto('about:blank');
    await tab.goto(`${base}/dictation/#d/${INPUT.ids[0]}`);
    await tab.waitForSelector('#noteTitle', { timeout: WAIT_MS });
    const answered = tab.waitForResponse(response => response.url().endsWith('/write-again'), { timeout: 10000 });
    const pressed = await tab.click(`[data-action="write-again"][data-template="${INPUT.own}"]`, { timeout: 5000 })
      .then(() => true, () => false);
    const clicked = pressed ? await answered.then(response => `write-again ${response.status()}`, () => 'no answer') : 'no button';
    return { notes, clicked, posts: postsSeen(log) };
  },
  // P5-PG-5 (round 5): his words typed into a line's open Edit box, then a Discard the server refuses (503)
  async r5pg5(tab, log) {
    await tab.route('**/discard', route => route.fulfill(BUSY));
    await openNote(tab);
    await tab.click('[data-action="edit-sentence"]');
    await tab.waitForSelector('#lineEdit', { timeout: WAIT_MS });
    const typed = 'His corrections, typed and not yet saved.';
    await tab.fill('#lineEdit', typed);
    await tab.click('[data-action="discard"]');
    await tab.waitForSelector('#discardDialog[open]', { timeout: WAIT_MS });
    const refused = tab.waitForResponse(response => response.url().endsWith('/discard'));
    await tab.click('#discardDialog [data-action="discard-go"]');
    await refused;
    await tab.waitForTimeout(500);
    return { typed, box: await tab.$eval('#lineEdit', box => box.value).catch(() => null), said: await boxes(tab),
      posts: postsSeen(log) };
  },
  async r5sign_dbl(tab, log) {
    const target = await underWarning(tab, 'sign');
    await tab.mouse.click(target.at.x, target.at.y);  // a double click aimed at Stay signed in: two presses 110 ms apart
    await tab.waitForTimeout(110);
    await tab.mouse.click(target.at.x, target.at.y);
    return afterTheClicks(tab, log, target, 'sign');
  },
  async r5sign_key(tab, log) {
    const target = await underWarning(tab, 'sign');
    await tab.keyboard.press('Shift');  // a minute past his last ping: this input pings, and its answer moves the deadline
    target.closed_by_itself = await tab.waitForFunction(() => !document.querySelector('#idleDialog').open, null,
      { timeout: 10000 }).then(() => true, () => false);
    await tab.mouse.click(target.at.x, target.at.y);  // one click, aimed at Stay signed in
    return afterTheClicks(tab, log, target, 'sign');
  },
  async r5sign_tab(tab, log) {
    const target = await underWarning(tab, 'discard');
    const other = await tab.context().newPage();  // another tab of his session: its first input pings, and it says so
    await other.goto(`${base}/dictation/`);
    await other.waitForSelector('#listTitle', { timeout: WAIT_MS });
    await other.keyboard.press('Shift');
    target.closed_by_itself = await tab.waitForFunction(() => !document.querySelector('#idleDialog').open, null,
      { timeout: 10000 }).then(() => true, () => false);
    await tab.mouse.click(target.at.x, target.at.y);
    return afterTheClicks(tab, log, target, 'discard');
  },
  // lane B's B1, step T8 (BUILD-PLAN 3.7; BP-11; N12): a table note, every part answered and its rows checked, drawn
  // as the page draws it - each table's column headers and its rows' cells read from the DOM, and every piece of the
  // note's text it drew - then signed by the page's own Sign and its box's Sign
  async table(tab, log) {
    await openNote(tab);
    const tables = await tab.$$eval('#noteLines table', elements => elements.map(table => ({
      titles: [...table.querySelectorAll('th[scope="col"]')].map(th => th.textContent),
      numbers: [...table.querySelectorAll('th[scope="row"]')].map(th => th.textContent),  // lane B's B6e: D843 (C)
      rows: [...table.querySelectorAll('tbody tr')].map(row => [...row.querySelectorAll('.cell-text')].map(span => span.textContent)),
    })));
    const pieces = await tab.$$eval('#noteLines .line-text', spans => spans.map(span => span.textContent));
    // lane B's B6c (D833 (B-4)): each table's dictation beside it, as drawn - its lines' words, each row's marked
    const dictation = await tab.$$eval('#noteLines .table-dictation', views => views.map(view => [...view.querySelectorAll('.dictation-line')]
      .map(line => line.textContent)));
    await tab.click('#signButton');
    await tab.waitForSelector('#signDialog[open]', { timeout: WAIT_MS });
    const sent = tab.waitForRequest(request => request.method() === 'POST' && request.url().endsWith('/sign'));
    await tab.click('[data-action="sign-go"]');
    const body = (await sent).postData();
    await tab.waitForSelector('#signedTitle', { timeout: WAIT_MS });
    return { tables, pieces, dictation, body, signed: await tab.$eval('#signedTitle', title => title.innerText), posts: postsSeen(log) };
  },

  // lane B's B6c (the lead's D833 (B-4), (B-5)): the page by keyboard alone - each table's dictation beside it read as
  // drawn (its marks; anything in it a keyboard could land on), then Tab and only Tab from the top of the page to Sign,
  // Enter, the Sign box's words, Tab to its Sign, Enter
  async byeye(tab, log) {
    await openNote(tab);
    const dictation = await tab.$$eval('#noteLines .table-dictation', views => views.map(view => ({
      marks: [...view.querySelectorAll('mark.row-words')].map(mark => mark.textContent),
      focusable: view.querySelectorAll('a, button, input, select, textarea, [tabindex], [title]').length })));
    await tab.evaluate(() => document.activeElement?.blur());
    const path = [];
    for (let presses = 0; presses < 400 && path[path.length - 1] !== 'signButton'; presses += 1) {
      await tab.keyboard.press('Tab');
      path.push(await tab.evaluate(() => document.activeElement?.id || document.activeElement?.dataset?.action
        || document.activeElement?.tagName || ''));
    }
    await tab.keyboard.press('Enter');
    await tab.waitForSelector('#signDialog[open]', { timeout: WAIT_MS });
    const signBox = await tab.$eval('#signText', words => words.textContent);
    for (let presses = 0; presses < 10; presses += 1) {
      if (await tab.evaluate(() => document.activeElement?.dataset?.action) === 'sign-go') break;
      await tab.keyboard.press('Tab');
    }
    const focused = await tab.evaluate(() => document.activeElement?.dataset?.action || '');
    const sent = tab.waitForRequest(request => request.method() === 'POST' && request.url().endsWith('/sign'));
    await tab.keyboard.press('Enter');
    const body = (await sent).postData();
    await tab.waitForSelector('#signedTitle', { timeout: WAIT_MS });
    return { dictation, path, sign_box: signBox, focused, body, signed: await tab.$eval('#signedTitle', title => title.innerText),
      posts: postsSeen(log) };
  },

  // lane B's B2, step A7 (BUILD-PLAN 2.2, 4.4; the lead's D777): the list's label of a dictation waiting at "Choose the
  // note type", its screen (the named types, then Another type) and his choice; an Auto note's banner, its Sign box
  // (opened and cancelled), and its Change: his other types, one of them written again
  async auto(tab, log) {
    const acts = selector => tab.$$eval(selector, buttons => buttons.map(button => [button.dataset.action || '',
      button.dataset.template || null, button.textContent]));
    await tab.goto(`${base}/dictation/`);
    await tab.waitForSelector('#listTitle', { timeout: WAIT_MS });
    const rows = await tab.$$eval('.row', elements => elements.map(row => [row.dataset.id,
      ...[...row.querySelectorAll('span')].map(span => span.textContent)]));
    await tab.click(`[data-action="open"][data-id="${INPUT.waiting}"]`);
    await tab.waitForSelector('#chooseTitle', { timeout: WAIT_MS });
    const choose = { title: await tab.innerText('#chooseTitle'), sentence: await tab.innerText('#chooseText'),
      buttons: await acts('#main button') };
    await tab.click('[data-action="other-types"]');
    choose.all = await acts('#main button');
    const chose = tab.waitForResponse(response => response.url().endsWith('/choose-type'), { timeout: WAIT_MS });
    await tab.click(`[data-action="choose-type"][data-template="${INPUT.chosen}"]`);
    choose.answer = `choose-type ${(await chose).status()}`;
    await tab.waitForFunction(() => document.querySelector('#statusWords')?.textContent === 'Writing the note', null,
      { timeout: WAIT_MS });
    choose.after = await tab.innerText('#statusWords');
    await tab.goto(`${base}/dictation/#d/${INPUT.note}`);
    await tab.waitForSelector('#noteTitle', { timeout: WAIT_MS });
    const note = { banner: await tab.$eval('#noteType > p', p => p.textContent) };
    await tab.click('#signButton');
    await tab.waitForSelector('#signDialog[open]', { timeout: WAIT_MS });
    note.sign_box = await tab.innerText('#signText');
    await tab.click('[data-action="sign-cancel"]');
    await tab.click('#noteType [data-action="change-type"]');
    await tab.waitForSelector('#noteType [data-action="cancel-change"]', { timeout: WAIT_MS });
    note.change = await acts('#noteType button');
    note.again = await tab.$eval('#noteType p.note', p => p.textContent);
    const again = tab.waitForResponse(response => response.url().endsWith('/write-again'), { timeout: WAIT_MS });
    await tab.click(`#noteType [data-action="write-again"][data-template="${INPUT.chosen}"]`);
    note.changed = `write-again ${(await again).status()}`;
    await tab.waitForFunction(() => document.querySelector('#statusWords')?.textContent === 'Writing the note', null,
      { timeout: WAIT_MS });
    return { rows, choose, note, posts: postsSeen(log) };
  },

  // D792 (B1's second repair, in place of the first repair's Move box and places): Type it in a table's empty cell, by
  // keyboard - the box drawn in that cell takes the focus, his words typed there are saved as lane N's type_cell, and the
  // row then reads them; Sign asks the check of the row as it now reads, and the box it opens signs exactly what is drawn
  async typeit(tab, log) {
    await openNote(tab);
    await tab.focus(`#noteLines [data-action="type-cell"][data-item="${INPUT.item}"][data-column="${INPUT.column}"]`);
    await tab.keyboard.press('Enter');
    await tab.waitForSelector('#lineEdit', { timeout: WAIT_MS });
    const focus = await tab.evaluate(() => document.activeElement?.id || document.activeElement?.tagName || '');
    const label = await tab.$eval('label[for="lineEdit"]', element => element.textContent);
    const inCell = await tab.$eval('#lineEdit', element => Boolean(element.closest('td')));
    await tab.keyboard.type(INPUT.value);
    const saved = tab.waitForResponse(response => response.request().method() === 'POST' && response.url().endsWith('/note'));
    await tab.click('[data-action="save-line"]');
    const status = (await saved).status();
    await tab.waitForFunction(() => !document.querySelector('#lineEdit'), null, { timeout: WAIT_MS });
    await tab.waitForTimeout(500);
    const tables = await tab.$$eval('#noteLines table', elements => elements.map(table => ({
      titles: [...table.querySelectorAll('th[scope="col"]')].map(th => th.textContent),
      numbers: [...table.querySelectorAll('th[scope="row"]')].map(th => th.textContent),  // lane B's B6e: D843 (C)
      rows: [...table.querySelectorAll('tbody tr')].map(row => [...row.querySelectorAll('.cell-text')].map(span => span.textContent)),
    })));
    // the lead's D811 (2): a row item asked again once the row reads otherwise (his typed words are never matched) -
    // its Keep the row as printed pressed
    let kept = null;
    if (INPUT.keep) {
      const answered = tab.waitForResponse(response => response.request().method() === 'POST' && response.url().endsWith('/note'));
      await tab.click(`[data-action="answer"][data-item="${INPUT.keep}"][data-choice="keep_printed:${INPUT.keep}"]`);
      kept = (await answered).status();
      await tab.waitForTimeout(500);
    }
    await tab.click('#signButton');
    await tab.waitForFunction(() => /Checking the lines/.test(document.querySelector('#lineCheck')?.textContent || ''), null,
      { timeout: WAIT_MS });
    await ask({ ask: 'run_check', id: INPUT.id });  // every row agrees
    await tab.waitForSelector('#signDialog[open]', { timeout: WAIT_MS });
    const sent = tab.waitForRequest(request => request.method() === 'POST' && request.url().endsWith('/sign'));
    await tab.click('[data-action="sign-go"]');
    const body = (await sent).postData();
    await tab.waitForSelector('#signedTitle', { timeout: WAIT_MS });
    return { focus, label, in_cell: inCell, status, kept, tables, body, signed: await tab.$eval('#signedTitle', title => title.innerText),
      posts: postsSeen(log) };
  },

  // D796 (1), the lead's: Add a row by keyboard - the table's button focused and pressed (Enter), its box drawn in the
  // button's place takes the focus, his words typed column by column (Tab), saved as lane N's add_row; the row then
  // prints at its table's end, Sign asks the check of the rows as they now read, and its box signs exactly what is drawn
  async addrow(tab, log) {
    await openNote(tab);
    await tab.focus(`#noteLines [data-action="add-row"][data-section="${INPUT.section}"]`);
    await tab.keyboard.press('Enter');
    await tab.waitForSelector('#addRow', { timeout: WAIT_MS });
    const focus = await tab.evaluate(() => document.activeElement?.id || document.activeElement?.tagName || '');
    const labels = await tab.$$eval('#addRow label', elements => elements.map(element => element.textContent));
    for (const [at, value] of INPUT.values.entries()) {
      if (at) await tab.keyboard.press('Tab');
      if (value) await tab.keyboard.type(value);
    }
    const saved = tab.waitForResponse(response => response.request().method() === 'POST' && response.url().endsWith('/note'));
    await tab.click('[data-action="save-row"]');
    const status = (await saved).status();
    await tab.waitForFunction(() => !document.querySelector('#addRow'), null, { timeout: WAIT_MS });
    await tab.waitForTimeout(500);
    const tables = await tab.$$eval('#noteLines table', elements => elements.map(table => ({
      titles: [...table.querySelectorAll('th[scope="col"]')].map(th => th.textContent),
      numbers: [...table.querySelectorAll('th[scope="row"]')].map(th => th.textContent),  // lane B's B6e: D843 (C)
      rows: [...table.querySelectorAll('tbody tr')].map(row => [...row.querySelectorAll('.cell-text')].map(span => span.textContent)),
    })));
    await tab.click('#signButton');
    await tab.waitForFunction(() => /Checking the lines/.test(document.querySelector('#lineCheck')?.textContent || ''), null,
      { timeout: WAIT_MS });
    await ask({ ask: 'run_check', id: INPUT.id });  // every row agrees
    await tab.waitForSelector('#signDialog[open]', { timeout: WAIT_MS });
    const sent = tab.waitForRequest(request => request.method() === 'POST' && request.url().endsWith('/sign'));
    await tab.click('[data-action="sign-go"]');
    const body = (await sent).postData();
    await tab.waitForSelector('#signedTitle', { timeout: WAIT_MS });
    return { focus, labels, status, tables, body, signed: await tab.$eval('#signedTitle', title => title.innerText),
      posts: postsSeen(log) };
  },

  // D800 (2), the lead's, after lane B's combined refutation (ACTS-R3-1): each act pressed twice, every way a press can
  // come twice - a double click, Enter twice on the focused button, two taps, and a second press during a slow round trip
  // (every POST /note held 600 ms at Playwright's route layer, the second press 250 ms after the first) - each run's POSTs
  // as the server answered them, the acts the server holds before and after (asked), what the page said, and every click
  // the page received (its action, detail and time)
  async twice(tab, log) {
    await openNote(tab);
    await clicksSeen(tab);
    const runs = [];
    for (const run of INPUT.runs) {
      const before = posts(log, '/note').length;
      const { acts } = await ask({ ask: 'acts', id: INPUT.id });
      if (run.opener) {
        await tab.click(run.opener);
        for (const [selector, value] of Object.entries(run.fill || {})) await tab.fill(selector, value);
      }
      await pressTwice(tab, run.gesture, run.press);
      await quiet(tab, log);
      const after = await ask({ ask: 'acts', id: INPUT.id });
      runs.push({ name: run.name, gesture: run.gesture, posts: posts(log, '/note').slice(before).map(entry => entry.status),
        acts: after.acts - acts, said: await boxes(tab), clicks: await tab.evaluate(() => window.__d800clicks.splice(0)) });
    }
    return { runs, tables: await tab.$$eval('#noteLines table', elements => elements.map(table => [...table.querySelectorAll('tbody tr')]
      .map(row => [...row.querySelectorAll('.cell-text')].map(span => span.textContent)))),
    lines: await tab.$$eval('#noteLines .line-text', spans => spans.map(span => span.textContent)) };
  },

  // D800 (2): two tabs drew the same note; the first acts; the second, still showing the note as it was, saves an edit -
  // refused `changed`, the note drawn again as the server holds it and said, his box kept with his words - then saves again
  async stale(tab, log) {
    await openNote(tab);
    const other = await tab.context().newPage();
    const seen = [];
    other.on('response', response => { if (response.request().method() === 'POST' && response.url().endsWith('/note')) seen.push(response.status()); });
    await other.goto(`${base}/dictation/#d/${INPUT.id}`);
    await other.waitForSelector('#noteTitle', { timeout: WAIT_MS });
    await other.click(`[data-action="edit-sentence"][data-sentence="${INPUT.edit}"]`);
    await other.fill('#lineEdit', INPUT.typed);
    const first = tab.waitForResponse(response => response.request().method() === 'POST' && response.url().endsWith('/note'));
    await tab.click(`[data-action="delete-sentence"][data-sentence="${INPUT.deleted}"]`);
    const firstStatus = (await first).status();
    await quiet(tab, log);
    const { acts } = await ask({ ask: 'acts', id: INPUT.id });
    const refused = other.waitForResponse(response => response.request().method() === 'POST' && response.url().endsWith('/note'));
    await other.click('[data-action="save-line"]');
    const refusedStatus = (await refused).status();
    await other.waitForFunction(text => document.querySelector('#noteError')?.textContent === text, INPUT.changed, { timeout: WAIT_MS });
    await other.waitForTimeout(500);
    const redrawn = { said: await other.$eval('#noteError', element => element.textContent),
      box: await other.$eval('#lineEdit', element => element.value).catch(() => null),
      deleted_still_drawn: await other.$$eval(`[data-sentence="${INPUT.deleted}"]`, elements => elements.length) };
    const afterRefusal = await ask({ ask: 'acts', id: INPUT.id });
    const saved = other.waitForResponse(response => response.request().method() === 'POST' && response.url().endsWith('/note'));
    await other.click('[data-action="save-line"]');
    const savedStatus = (await saved).status();
    await other.waitForFunction(() => !document.querySelector('#lineEdit'), null, { timeout: WAIT_MS });
    const end = await ask({ ask: 'acts', id: INPUT.id });
    return { first: firstStatus, refused: refusedStatus, saved: savedStatus, statuses: seen, redrawn,
      acts_after_refusal: afterRefusal.acts - acts, acts_after_save: end.acts - acts,
      lines: await other.$$eval('#noteLines .line-text', spans => spans.map(span => span.textContent)) };
  },
};

// lane B's B6m (the lead's D896 Q2, round 14's R14-VIEW-1, R14-VIEW-2): a table note whose check is out, as the doctor
// sees it - the sentence that says so (its words, role, whether it is in view), where the focus is, his answers and the
// controls that are on, Sign, the refusal box, the main landmark's accessibility tree as a screen reader reads it, and
// whether the page was ever reloaded (a marker set once survives every poll)
async function tableView(tab) {
  return tab.evaluate(() => {
    const status = document.querySelector('#tableCheck');
    const box = status?.getBoundingClientRect();
    const error = document.querySelector('#noteError');
    const errorBox = error?.getBoundingClientRect();
    const answers = [...document.querySelectorAll('#main [data-action="answer"]')];
    return { said: status?.textContent || '', role: status?.getAttribute('role') || '',
      in_view: Boolean(box) && box.top >= 0 && box.bottom <= window.innerHeight,
      focus: document.activeElement?.id || document.activeElement?.dataset?.action || document.activeElement?.tagName || '',
      answers: answers.length, answers_on: answers.filter(button => !button.disabled).length,
      on: [...new Set([...document.querySelectorAll('#main button')].filter(button => !button.disabled)
        .map(button => button.dataset.action || button.id))].sort(),
      sign_on: !document.querySelector('#signButton')?.disabled,
      error: error && !error.hidden ? error.textContent : '',
      error_in_view: Boolean(errorBox) && !error.hidden && errorBox.top >= 0 && errorBox.bottom <= window.innerHeight,
      marker: window.__b6mDrawnOnce === true };
  });
}
async function tabPath(tab, presses = 12) {
  const path = [];
  for (let at = 0; at < presses; at += 1) {
    await tab.keyboard.press('Tab');
    path.push(await tab.evaluate(() => {  // a stop outside the note screen (the page's own links, its end) said so
      const at = document.activeElement;
      const name = at?.dataset?.action || at?.id || at?.tagName || '';
      return at?.closest?.('#main') ? name : `out:${name}`;
    }));
  }
  return path;
}
async function tableWaitScenario(tab, log, phone) {
  if (phone) await tab.setViewportSize({ width: 390, height: 844 });
  else await tab.setViewportSize({ width: 1280, height: 900 });
  await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
  await tab.waitForSelector('#tableCheck', { timeout: WAIT_MS });
  await tab.evaluate(() => { window.__b6mDrawnOnce = true; });
  const first = await tableView(tab);
  const aria = await tab.locator('#main').ariaSnapshot();
  const keyboard = phone ? [] : await tabPath(tab);
  const answer = tab.locator('#main [data-action="answer"]').first();
  if (phone) await answer.tap({ force: true });
  else await answer.click({ force: true });
  await tab.waitForTimeout(1500);
  const pressed = { posts: postsSeen(log), view: await tableView(tab) };
  await ask({ ask: 'run_table_check', id: INPUT.id });
  await tab.waitForSelector('#tableCheck', { state: 'detached', timeout: WAIT_MS });
  await tab.waitForTimeout(500);
  return { first, aria, keyboard, pressed, after: await tableView(tab), posts: postsSeen(log) };
}

// lane B's B6n (the lead's D899, round 15's R15-VIEW-1): the next GET of the dictation's detail - its poll - fails ONCE at
// Playwright's route layer (a 503 as a restart answers it, or a dropped connection); answers 1 once it has failed
async function failOnePoll(tab, log, how) {
  const state = { failed: 0 };
  await tab.route(`**/api/dictations/${INPUT.id}`, async route => {
    if (!state.failed && route.request().method() === 'GET') {
      state.failed += 1;
      return how === 'abort' ? route.abort('connectionreset') : route.fulfill(BUSY);
    }
    return route.continue();
  });
  const t0 = Date.now();
  while (!state.failed && Date.now() - t0 < WAIT_MS) await tab.waitForTimeout(100);
  await tab.waitForTimeout(1500);
  return state.failed;
}
const detailReads = log => log.filter(entry => entry.method === 'GET' && entry.path === `/api/dictations/${INPUT.id}`)
  .map(entry => entry.status);
const typedBox = tab => tab.evaluate(() => {
  const box = document.querySelector('#lineEdit');
  return box ? { value: box.value, disabled: box.disabled } : null;
});
async function tableFailScenario(tab, log, phone) {
  if (phone) await tab.setViewportSize({ width: 390, height: 844 });
  else await tab.setViewportSize({ width: 1280, height: 900 });
  await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
  await tab.waitForSelector('#tableCheck', { timeout: WAIT_MS });
  await tab.evaluate(() => { window.__b6mDrawnOnce = true; });
  const first = await tableView(tab);
  const failed = await failOnePoll(tab, log, INPUT.how);
  const kept = { ...(await tableView(tab)),
    message: await tab.evaluate(() => document.querySelector('#messageTitle')?.textContent || '') };
  await ask({ ask: 'run_table_check', id: INPUT.id });
  await tab.waitForSelector('#tableCheck', { state: 'detached', timeout: WAIT_MS });
  await tab.waitForTimeout(500);
  return { first, failed, kept, after: await tableView(tab), reads: detailReads(log), posts: postsSeen(log) };
}
// R15-VIEW-2: where the focus is (BODY when on <body>), how far the page is scrolled, and how often #main was drawn
const bodyView = tab => tab.evaluate(() => {
  const at = document.activeElement;
  return { focus: !at || at === document.body ? 'BODY' : (at.id || at.dataset?.action || at.tagName),
    scrollY: Math.round(window.scrollY), draws: window.__b6n.draws };
});
// the next poll's read answered (a GET of the dictation's detail sent after this call), then 400 ms for it to be drawn
async function nextPoll(tab, log) {
  const before = detailReads(log).length;
  const t0 = Date.now();
  while (Date.now() - t0 < 15000) {
    const reads = detailReads(log);
    if (reads.length > before && reads.slice(before).every(status => status !== null)) break;
    await tab.waitForTimeout(50);
  }
  await tab.waitForTimeout(400);
}

// D800 (2): every click the page receives, in the capture phase - its action, its detail, and when
async function clicksSeen(tab) {
  await tab.evaluate(() => {
    window.__d800clicks = [];
    document.addEventListener('click', event => {
      const button = event.target?.closest?.('[data-action]');
      window.__d800clicks.push(`${button?.dataset?.action || event.target?.tagName}:${event.detail}:${Math.round(performance.now())}`);
    }, true);
  });
}
// one press made twice, each way it can come twice (see the twice scenario)
async function pressTwice(tab, gesture, selector) {
  if (gesture === 'double') {
    await tab.dblclick(selector);
  } else if (gesture === 'enter') {
    await tab.focus(selector);
    await tab.keyboard.press('Enter');
    await tab.keyboard.press('Enter');
  } else if (gesture === 'taps') {
    await tab.tap(selector);
    await tab.tap(selector, { timeout: 1500 }).catch(() => {});
  } else if (gesture === 'slow') {
    await tab.route('**/api/dictations/*/note', async route => {
      await new Promise(resolve => setTimeout(resolve, 600));
      await route.continue();
    });
    await tab.click(selector);
    await tab.waitForTimeout(250);
    await tab.click(selector, { timeout: 1500 }).catch(() => {});
    await tab.waitForTimeout(800);
    await tab.unroute('**/api/dictations/*/note');
  } else {
    throw new Error(`no such gesture: ${gesture}`);
  }
}
// every request of the page answered, and nothing more asked for 700 ms
async function quiet(tab, log) {
  const t0 = Date.now();
  let since = Date.now();
  let count = log.length;
  while (Date.now() - t0 < WAIT_MS) {
    if (log.length !== count || log.some(entry => entry.status === null)) {
      count = log.length;
      since = Date.now();
    } else if (Date.now() - since > 700) {
      return;
    }
    await tab.waitForTimeout(50);
  }
}

async function openNote(tab) {
  await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
  await tab.waitForSelector('#noteTitle', { timeout: WAIT_MS });
}
async function checking(tab) {
  await tab.waitForFunction(() => /Checking the lines/.test(document.querySelector('#lineCheck')?.textContent || ''), null,
    { timeout: WAIT_MS });
}
const dialogs = tab => tab.evaluate(() => ({ sign: document.querySelector('#signDialog').open,
  discard: document.querySelector('#discardDialog').open }));
// R5-SIGN-1: his box open (its own button measured), then the idle warning the page's timer opens: where Stay signed in
// lies over that button (the point a click aimed at the warning can reach it), and whether the box was still open under it
async function underWarning(tab, act) {
  await openNote(tab);
  await tab.click(act === 'sign' ? '#signButton' : '[data-action="discard"]');
  const box = act === 'sign' ? '#signDialog' : '#discardDialog';
  await tab.waitForSelector(`${box}[open]`, { timeout: WAIT_MS });
  const button = await tab.locator(`${box} [data-action="${act}-go"]`).boundingBox();
  const opened = Date.now();
  await tab.waitForSelector('#idleDialog[open]', { timeout: 100000 });
  const stay = await tab.locator('#idleDialog [data-action="stay-signed-in"]').boundingBox();
  const x1 = Math.max(button.x, stay.x);
  const x2 = Math.min(button.x + button.width, stay.x + stay.width);
  const y1 = Math.max(button.y, stay.y);
  const y2 = Math.min(button.y + button.height, stay.y + stay.height);
  if (x2 <= x1 || y2 <= y1) throw new Error(`Stay signed in does not lie over ${act}: ${JSON.stringify([button, stay])}`);
  return { at: { x: (x1 + x2) / 2, y: (y1 + y2) / 2 }, overlap: [x2 - x1, y2 - y1], warned_after_s: (Date.now() - opened) / 1000,
    box_under_the_warning: (await dialogs(tab))[act] };
}
async function afterTheClicks(tab, log, target, act) {
  await tab.waitForTimeout(1500);
  const after = { ...target, said: await boxes(tab), dialogs: await dialogs(tab), posts: postsSeen(log),
    under_the_point: await tab.evaluate(({ x, y }) => {
      const element = document.elementFromPoint(x, y);
      return element ? `${element.closest('dialog')?.id || 'main'}:${element.dataset?.action || element.tagName}` : '';
    }, target.at),
    server: await ask({ ask: 'server', id: INPUT.id }) };
  if (act === 'sign' && after.server.exists && !after.server.signatures) {  // he presses again: the box opens, and signs
    await tab.click('#signButton', { timeout: 3000 }).catch(() => {});
    after.box_after_his_press = await tab.waitForSelector('#signDialog[open]', { timeout: 3000 }).then(() => true, () => false);
    if (after.box_after_his_press) {
      await tab.click('#signDialog [data-action="sign-go"]');
      await tab.waitForSelector('#signedTitle', { timeout: 15000 }).catch(() => {});
    }
    after.at_the_end = await ask({ ask: 'server', id: INPUT.id });
  }
  return after;
}
const postsSeen = log => log.filter(entry => entry.method === 'POST').map(entry => `${entry.path.split('/').pop()} ${entry.status}`);

async function main() {
  const { chromium } = require(PLAYWRIGHT);
  const browser = await chromium.launch({ headless: true, args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
    `--use-file-for-fake-audio-capture=${INPUT.wav}%noloop`, '--autoplay-policy=no-user-gesture-required'] });
  const errors = [];
  const log = [];
  try {
    const context = await browser.newContext({ viewport: { width: 1280, height: 1000 }, hasTouch: Boolean(INPUT.touch) });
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
