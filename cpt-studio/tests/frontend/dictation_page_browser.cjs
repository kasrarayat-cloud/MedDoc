'use strict';
/*
 * What only a real browser shows of the Dictation page: a recording that could not be stored, a Finish or a Discard pressed
 * while something else is out, the sign-out warning over an open box, the document's layout and its keyboard. One scenario a
 * run, named by tests/test_dictation_page_browser.py; the way in, its input and what it prints are dictation_walk_browser.cjs's.
 *
 * The page, the session, the recording and its upload are the real server's. A document in review is answered here, from
 * dictation_review_driver.cjs, and the trouble a scenario needs (a store that answers 503, a slow Sign) is made here too.
 */
const path = require('node:path');
const { PLAYWRIGHT } = require('../../ops/walk.cjs');
const { base, INPUT, WAIT_MS, ENGINE, DESK, PHONE, step, watch, prepared, browse, textsOf, saidIn, tooWide, hold,
  fillForm } = require('./dictation_walk_browser.cjs');
const { ID, signable, letter, crowded } = require('./dictation_review_driver.cjs');

const BUSY = { status: 503, json: { error: 'The server could not do this just now. Try again in a moment.' } };
const NOT_AVAILABLE = { status: 400, json: { error: 'That kind of document is not available. Choose another.' } };

function gate() {
  let open;
  const opened = new Promise(resolve => { open = resolve; });
  return { opened, open };
}

// The one document this browser is answered here: what a read shows, what the page posted about it, what an act is answered.
async function standIn(tab, detail) {
  const site = { detail, posts: [], answer: async () => ({ json: {} }) };
  await tab.route(new RegExp(`/api/dictations/${detail.id}(/|$)`), async route => {
    const request = route.request();
    if (request.method() === 'GET') return route.fulfill({ json: site.detail });
    const act = new URL(request.url()).pathname.split('/').pop();
    site.posts.push([act, request.postDataJSON()]);
    return route.fulfill(await site.answer(act));
  });
  await tab.goto(`${base}/dictation/#d/${detail.id}`);
  await tab.waitForSelector('#main h1');
  return site;
}

const go = (tab, hash) => tab.evaluate(value => { location.hash = value; }, hash);
const boxOpen = (tab, id) => tab.$eval(id, box => box.open);
const saidThat = (tab, words, id = '#main') => tab.waitForFunction(([selector, part]) => document.querySelector(selector)?.innerText.includes(part), [id, words]);
const posted = (seen, suffix) => seen.requests.filter(request => request.method === 'POST' && request.path.endsWith(suffix));

// The tab hidden or shown, as the page reads it; the browser's own window is left as it is.
async function setHidden(tab, hidden) {
  await tab.evaluate(value => {
    Object.defineProperty(document, 'hidden', { configurable: true, get: () => value });
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => (value ? 'hidden' : 'visible') });
    document.dispatchEvent(new Event('visibilitychange'));
  }, hidden);
}

// A new dictation with one take of three seconds.
async function newTake(tab) {
  await tab.goto(`${base}/dictation/#new`);
  await tab.waitForSelector('#template');
  await fillForm(tab);
  await hold(tab, 3000);
}

// The same person on a phone: its screen, its touch, and the microphone's stream kept where the scenario can take it away.
async function onPhone(tab, seen) {
  const here = tab.context();
  const model = require(PLAYWRIGHT).devices[ENGINE === 'webkit' ? 'iPhone 15' : 'Pixel 7'];
  const context = await prepared(await here.browser().newContext({ ...model, storageState: await here.storageState() }));
  await context.addInitScript(() => {
    window.given = [];
    const { getUserMedia } = MediaDevices.prototype;
    MediaDevices.prototype.getUserMedia = async function given(...asked) {
      const stream = await getUserMedia.apply(this, asked);
      window.given.push(stream);
      return stream;
    };
  });
  const phone = await context.newPage();
  phone.setDefaultTimeout(WAIT_MS);
  watch(phone, seen);
  return phone;
}

// A finger held on the button's own words, which are what lies under it (only Chromium can be told to hold one).
async function fingerHold(phone, ms) {
  if (ENGINE !== 'chromium') return hold(phone, ms);
  await phone.locator('#talk').scrollIntoViewIfNeeded();
  const { x, y, width, height } = await phone.locator('#talk').boundingBox();
  const finger = await phone.context().newCDPSession(phone);
  await finger.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: x + width / 2, y: y + height / 2 }] });
  await phone.waitForTimeout(ms);
  return finger.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
}

// The boxes an iPhone would zoom into: any under 16 px.
const smallBoxes = phone => phone.$$eval('input:not([type="checkbox"]), select, textarea', boxes => boxes
  .filter(box => box.offsetParent && parseFloat(getComputedStyle(box).fontSize) < 16).map(box => box.id));

async function openRecording(tab) {
  await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
  await tab.waitForSelector('#talk:not([disabled])');
}

async function discard(tab) {
  await tab.click('#main [data-action="discard"]');
  await tab.waitForSelector('#discardDialog[open]');
  await tab.click('#discardDialog [data-action="discard-go"]');
}

// A box opened by the doctor's own press, then the idle warning opened over it by the page's own timer: the point where the
// warning's Stay signed in lies over that box's own button, which a click aimed at the warning can reach.
async function underWarning(tab, act) {
  const site = await standIn(tab, signable());
  await tab.click(act === 'sign' ? '#signButton' : '#main [data-action="discard"]');
  const box = act === 'sign' ? '#signDialog' : '#discardDialog';
  await tab.waitForSelector(`${box}[open]`);
  const own = await tab.locator(`${box} [data-action="${act}-go"]`).boundingBox();
  await tab.waitForSelector('#idleDialog[open]', { timeout: 100000 });
  const stay = await tab.locator('#idleDialog [data-action="stay-signed-in"]').boundingBox();
  const [left, right] = [Math.max(own.x, stay.x), Math.min(own.x + own.width, stay.x + stay.width)];
  const [top, bottom] = [Math.max(own.y, stay.y), Math.min(own.y + own.height, stay.y + stay.height)];
  if (right <= left || bottom <= top) throw new Error(`Stay signed in does not lie over ${act}: ${JSON.stringify([own, stay])}`);
  return { site, at: [(left + right) / 2, (top + bottom) / 2], box, still_open: await boxOpen(tab, box) };
}

// What the clicks on the warning did, and then the doctor's own fresh press.
async function afterwards(tab, { site, box, still_open }, act) {
  await tab.waitForTimeout(1500);
  const result = { still_open, said: await saidIn(tab), posts: site.posts.map(([name]) => name) };
  await tab.click(act === 'sign' ? '#signButton' : '#main [data-action="discard"]');
  await tab.waitForSelector(`${box}[open]`);
  await tab.click(`${box} [data-action="${act}-go"]`);
  await tab.waitForTimeout(500);
  return { ...result, then: site.posts.map(([name]) => name) };
}

const closedByItself = tab => tab.waitForSelector('#idleDialog:not([open])', { state: 'attached', timeout: 10000 }).then(() => true, () => false);

const SCENARIOS = {
  // --- a phone ----------------------------------------------------------------------------------------------------------------
  // A finger holds the button; the device takes the microphone back while it does; the next take goes on after it, and the
  // document is read and changed on the same screen
  async phone(tab, seen) {
    const phone = await onPhone(tab, seen);
    await phone.goto(`${base}/dictation/#new`);
    await phone.waitForSelector('#template');
    await fillForm(phone);
    const form = { button: (await phone.innerText('#talk')).trim(), small: await smallBoxes(phone), wide: await tooWide(phone) };
    // (one screen, never the whole page: Chromium forgets the finger after a picture of that)
    if (INPUT.shots) await phone.screenshot({ path: path.join(INPUT.shots, 'phone_form.png') });
    await fingerHold(phone, 3000);
    await phone.waitForTimeout(800);
    const clock = await phone.innerText('#clock');
    const held = fingerHold(phone, 4000);
    await phone.waitForTimeout(2000);
    await phone.evaluate(() => {
      const [track] = window.given[0].getTracks();
      track.stop();
      track.dispatchEvent(new Event('ended'));
    });
    const said = await saidIn(phone);
    await held;
    await phone.waitForFunction(() => window.given.length === 2);
    await phone.waitForSelector('#talk:not([disabled])');
    await fingerHold(phone, 2000);
    const then = await saidIn(phone);
    await phone.waitForTimeout(800);
    await Promise.all([phone.waitForResponse(response => response.url().endsWith('/finish') && response.status() === 200), phone.tap('#finishButton')]);
    await phone.waitForSelector('#listTitle');
    const review = await standIn(phone, crowded());
    await phone.tap('.paper .line');
    await phone.waitForSelector('#edit0');
    const document = { small: await smallBoxes(phone), wide: await tooWide(phone) };
    if (INPUT.shots) await phone.screenshot({ path: path.join(INPUT.shots, 'phone_document.png') });
    return { form, clock, said, then, document, posts: review.posts.length };
  },

  // --- the document -----------------------------------------------------------------------------------------------------------
  // Sign, then the list and the same document opened again while the Sign is still out
  async sign_still_out(tab) {
    const site = await standIn(tab, signable());
    const signed = gate();
    site.answer = async () => {
      await signed.opened;
      Object.assign(site.detail, { state: 'signed', review: { signed: true, type: site.detail.review.type } });
      return { json: { state: 'signed' } };
    };
    await tab.click('#signButton');
    await tab.waitForSelector('#signDialog[open]');
    await tab.click('[data-action="sign-go"]');
    await go(tab, '');
    await tab.waitForSelector('#listTitle');
    await go(tab, `#d/${ID}`);
    await tab.waitForSelector('#noteTitle');
    const said = await saidIn(tab);
    const typing = await tab.isEditable('#askText');
    await tab.click('#signButton');
    await tab.click('#main [data-action="discard"]');
    await tab.waitForTimeout(300);
    const boxes = [await boxOpen(tab, '#signDialog'), await boxOpen(tab, '#discardDialog')];
    const posts = site.posts.map(([name]) => name);
    signed.open();
    await tab.waitForSelector('#signedTitle');
    return { said, typing, boxes, posts, body: site.posts[0][1], title: await tab.innerText('#signedTitle') };
  },

  async refused_discard_gives_back(tab) {
    const site = await standIn(tab, signable());
    site.answer = async () => BUSY;
    await tab.click('#line-N1');
    await tab.fill('#edit0', INPUT.words);
    await discard(tab);
    await saidThat(tab, 'could not do this just now');
    return { words: await tab.inputValue('#edit0'), posts: site.posts.map(([name]) => name) };
  },

  // The document with everything on it at once and a letter without headings, at a desktop's width and a phone's
  async layout(tab) {
    const result = {};
    for (const [name, make] of [['plain', signable], ['crowded', crowded], ['letter', letter]]) {
      await tab.unrouteAll();
      await tab.goto('about:blank');
      const detail = make();
      if (name === 'crowded') {  // a table wider than a phone, and one long word outside it
        const [, table] = detail.review.note.sections;
        const more = ['Shape', 'Retrieved', 'Pathology sent', 'Remarks'];
        table.columns.push(...more);
        table.rows[0].cells.push(...more.map(() => 'Pedunculated'));
        detail.review.check.findings[0].fix = [...table.rows[0].cells];
        detail.review.note.sections[0].lines[0].text = `Seen by ${'Endoscopy'.repeat(12)}.`;
      }
      await standIn(tab, detail);
      for (const size of [DESK, PHONE]) {
        await tab.setViewportSize(size);
        await tab.waitForTimeout(100);
        if (INPUT.shots) await tab.screenshot({ path: path.join(INPUT.shots, `page_${name}_${size.width}.png`), fullPage: true });
        result[`${name}_${size.width}`] = { wide: await tooWide(tab), headings: await textsOf(tab, '.paper h3'),
          scrolls: await tab.$$eval('.paper .table-scroll', all => all.map(each => each.scrollWidth > each.clientWidth)) };
      }
      await tab.setViewportSize(DESK);
    }
    return result;
  },

  // A line opened, changed and saved by the keyboard alone: Tab reaches it, Enter opens it, Enter saves it
  async keyboard(tab) {
    const site = await standIn(tab, signable());
    site.answer = async () => {
      site.detail.review.note.sections[0].lines[1].text = INPUT.words;
      return { json: {} };
    };
    const focus = () => tab.evaluate(() => document.activeElement?.id || document.activeElement?.dataset?.action || '');
    await tab.focus('#docTitle');
    const path = [];
    while (path.length < 8 && path.at(-1) !== 'line-N2') {
      await tab.keyboard.press('Tab');
      path.push(await focus());
    }
    await tab.keyboard.press('Enter');
    await tab.waitForSelector('#edit0');
    const opened = await focus();
    await tab.keyboard.press('Control+A');
    await tab.keyboard.type(INPUT.words);
    await tab.keyboard.press('Enter');
    await tab.waitForSelector('#line-N2');
    await tab.waitForSelector('#main:not(.waiting)');
    return { path, opened, ops: site.posts.map(([, body]) => body.op), after: await focus(), line: await tab.innerText('#line-N2') };
  },

  // --- the sign-out warning over an open box: the test shortens the session's idle time, nothing else ---------------------------
  async warning_double_click(tab) {
    const under = await underWarning(tab, 'sign');
    await tab.mouse.click(...under.at);  // a double click aimed at Stay signed in: two presses 110 ms apart
    await tab.waitForTimeout(110);
    await tab.mouse.click(...under.at);
    return afterwards(tab, under, 'sign');
  },
  async warning_closed_by_a_key(tab) {
    const under = await underWarning(tab, 'sign');
    await tab.keyboard.press('Shift');  // an input a minute past the last one says so to the server, which moves the end
    const closed = await closedByItself(tab);
    await tab.mouse.click(...under.at);  // one click, aimed at Stay signed in
    return { closed, ...await afterwards(tab, under, 'sign') };
  },
  async warning_closed_by_another_tab(tab) {
    const under = await underWarning(tab, 'discard');
    under.site.answer = async () => BUSY;
    const other = await tab.context().newPage();
    await other.goto(`${base}/dictation/`);
    await other.waitForSelector('#listTitle');
    await other.keyboard.press('Shift');
    const closed = await closedByItself(tab);
    await tab.mouse.click(...under.at);
    return { closed, ...await afterwards(tab, under, 'discard') };
  },

  // --- the recording ----------------------------------------------------------------------------------------------------------
  // A paused take the store refuses, then a Discard the server refuses too
  async lost_take_after_a_refused_discard(tab, seen) {
    await openRecording(tab);
    await tab.route('**/segments', route => route.fulfill(BUSY));
    await hold(tab, 3000);
    await setHidden(tab, true);
    await tab.waitForTimeout(1500);
    await setHidden(tab, false);
    await saidThat(tab, 'not reaching the server');
    await tab.route('**/discard', route => route.fulfill(BUSY));
    await discard(tab);
    await saidThat(tab, 'could not do this just now');
    await tab.unroute('**/segments');
    await tab.waitForTimeout(36000);  // past the paused upload's longest wait before it tries again (30 s)
    return { said: await saidIn(tab), stored: posted(seen, '/segments').filter(request => request.status === 201).length };
  },

  // A start refused for good while the list could not be read
  async loss_said_when_the_list_is_unread(tab) {
    let answer = BUSY;
    await tab.route('**/api/dictations', route => (route.request().method() === 'POST' || answer === BUSY ? route.fulfill(answer) : route.continue()));
    await newTake(tab);
    await saidThat(tab, 'not reaching the server');
    await go(tab, '');
    await tab.waitForSelector('#messageTitle');
    answer = NOT_AVAILABLE;
    await saidThat(tab, 'not kept');
    return { said: await saidIn(tab) };
  },

  // The same loss said on another dictation's screen, which then moves on to its next step
  async loss_said_on_another_dictation(tab) {
    let answer = BUSY;
    await tab.route('**/api/dictations', route => (route.request().method() === 'POST' ? route.fulfill(answer) : route.continue()));
    await newTake(tab);
    await saidThat(tab, 'not reaching the server');
    const other = { ...signable(), state: 'transcribing', review: null };
    const site = { detail: other };
    await tab.route(`**/api/dictations/${ID}`, route => route.fulfill({ json: site.detail }));
    await go(tab, `#d/${ID}`);
    await tab.waitForSelector('#statusWords');
    answer = NOT_AVAILABLE;
    await saidThat(tab, 'not kept');
    const said = await saidIn(tab);
    site.detail = { ...other, state: 'writing', processing: { job: { kind: 'write_note' }, responding: true } };
    await saidThat(tab, 'Writing the document', '.steps .now');
    await tab.waitForTimeout(300);
    return { said, after: await saidIn(tab) };
  },

  // Finish pressed twice while it waits for a piece that is slow to store; the first Finish is refused
  async finish_pressed_twice(tab, seen) {
    const stored = gate();
    await openRecording(tab);
    await hold(tab, 3000);
    await tab.route('**/segments', async route => { await stored.opened; await route.continue(); });
    await tab.route('**/finish', route => route.fulfill(BUSY));
    await setHidden(tab, true);
    await tab.waitForTimeout(1000);
    await setHidden(tab, false);
    await tab.click('#finishButton');
    await tab.waitForTimeout(300);
    const off = await tab.$eval('#finishButton', button => button.disabled);
    await tab.click('#finishButton', { force: true, timeout: 2000 }).catch(() => {});
    stored.open();
    await saidThat(tab, 'could not do this just now');
    await tab.waitForTimeout(1500);
    return { off, finishes: posted(seen, '/finish').length, off_after: await tab.$eval('#finishButton', button => button.disabled) };
  },

  // The start's own answer comes while a Discard, pressed on the same dictation opened from the list, is out; it is refused
  async start_answers_during_a_discard(tab) {
    const started = gate();
    const refused = gate();
    let first = true;
    let discards = 0;
    await tab.route('**/api/dictations', async route => {
      if (route.request().method() !== 'POST' || !first) return route.continue();
      first = false;
      const response = await route.fetch();  // it reaches the server; its answer waits
      await started.opened;
      return route.fulfill({ response });
    });
    await tab.route('**/discard', async route => {
      if (++discards > 1) return route.continue();
      await refused.opened;
      return route.fulfill(BUSY);
    });
    await newTake(tab);
    await tab.waitForTimeout(1500);
    await go(tab, '');
    await tab.click('[data-action="open"]');
    await tab.waitForSelector('#talk');
    await discard(tab);
    await tab.waitForTimeout(500);
    started.open();
    await tab.waitForTimeout(2000);
    refused.open();
    await tab.waitForTimeout(4000);
    return { discards, said: await saidIn(tab) };
  },

  // The page of the document a note became: the note coded again with its addendum, and what the page then says and shows
  async code_again(tab) {
    const shown = async () => ({ meta: await tab.innerText('.review-meta > span:last-child'), notices: await textsOf(tab, '#reviewHead .notice'),
      text: await tab.frameLocator('#documentViewer').locator('body').innerText() });
    await tab.goto(`${base}/#doc/${INPUT.document}`);
    await tab.waitForSelector('#addendaNotice');
    const before = await shown();
    await tab.click('[data-action="code-addenda"]');
    await tab.waitForSelector('#confirmDialog[open]');
    const box = await tab.innerText('#confirmText');
    await tab.click('#confirmGo');
    await tab.waitForSelector('#addendaCoded');
    await tab.frameLocator('#documentViewer').getByText('CORRECTION').waitFor();
    return { before, box, after: await shown(), said: await tab.innerText('#toast') };
  },
};

browse(async (tab, seen) => step('result', await SCENARIOS[INPUT.scenario](tab, seen)));
