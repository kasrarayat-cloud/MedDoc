'use strict';
/*
 * A whole visit, doctor and patient together, in a browser against the real server (tests/test_dictation_visit_walk.py starts
 * both and names the scenario): recorded, written down, its note read, corrected and signed; and what may go wrong while a
 * patient sits there: no connection, the page loaded again, the microphone gone, another tab, nothing for a note.
 *
 *   node tests/frontend/dictation_visit_browser.cjs <live server url>
 *
 * It talks to the test as dictation_walk_browser.cjs does, whose helpers it uses. Every screen it stops at is measured at a
 * desktop's and a phone's width and its words are given to the test ('STEP screen:<name>').
 */
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { base, INPUT, WAIT_MS, ENGINE, DESK, PHONE, step, ask, watch, prepared, browse, textsOf, tooWide, hold, fillForm, posted,
  act, written } = require('./dictation_walk_browser.cjs');

// What the page calls things: each name stands here alone.
const AT = { list: '#listTitle', title: '#visitTitle', patient: '#typed-patient', agreed: '#agreed', refused: '#visitError', turn: '#visitTurn',
  sign: '#visitSign', clock: '#clock', level: '#visitLevel', why: '#visitWhy', lines: '#visitLines', steps: '#statusWords', note: '#noteTitle',
  failed: '#failedTitle', signed: '#signedTitle', quotes: '.said[data-said] li', talk: '#conversation', talkLines: '#conversationLines li',
  gap: '#conversationLines li.break' };
const SIGN = { opening: 'Not recording yet', recording: 'Recording', lost: 'NOT RECORDING', paused: 'Paused - not recording',
  elsewhere: 'This visit is open in another tab', over: 'Sign in again' };
const DO = { visit: 'visit', start: 'visit-start', pause: 'visit-pause', resume: 'visit-resume', finish: 'visit-finish', say: 'show-said',
  play: 'play-line', find: 'in-conversation', back: 'to-note', hearAgain: 'transcribe-again', writeAgain: 'try-again', open: 'conversation',
  discard: 'discard', keep: 'discard-cancel', sure: 'discard-go', anew: 'rewrite', enter: 'open', list: 'visit-list',
  leave: 'visit-leave' };
const button = (action, within = '#main') => `${within} [data-action="${action}"]`;
const SMALLEST = { width: 320, height: 454 };  // a telephone's window with the browser's bars in it

// --- the microphone -------------------------------------------------------------------------------------------------------
// The room's microphone: Chromium's own, which plays the test's recording; in the other engines, which take no file for one, a
// hum that swells and falls, a little higher each time it is asked for, and by a fraction of a hertz that is its page's own: two
// takes of one length are never the same sound, not of two visits either (the test's speech service knows a part by its sound).
// `window.mic` says what was asked of it and holds what it gave; the test takes it away (`away`) and gives another in its place
// (`other`), or leaves the browser's question about it open (`question`). What the page plays is noted with its length and
// whether there is any sound in it, and the tones by which it calls the doctor with how high they are.
function theMicrophone(own) {
  if (!window.isSecureContext) return;
  const mic = window.mic = { asked: [], tracks: [], away: false, other: false, question: null, heard: [], tones: [] };
  const { getUserMedia } = MediaDevices.prototype;
  const hum = () => {
    const context = new AudioContext();
    const [voice, swell, by, loud, out] = [context.createOscillator(), context.createOscillator(), context.createGain(), context.createGain(),
      context.createMediaStreamDestination()];
    voice.frequency.value = 140 + mic.tracks.length + (performance.timeOrigin % 1000) / 1001;
    swell.frequency.value = 0.4;
    by.gain.value = loud.gain.value = 0.15;
    swell.connect(by).connect(loud.gain);
    voice.connect(loud).connect(out);
    voice.start();
    swell.start();
    return out.stream;
  };
  MediaDevices.prototype.getUserMedia = async function given(wanted) {
    mic.asked.push(wanted.audio?.deviceId?.exact || '');
    if (mic.question) await mic.question;
    if (mic.away) throw new DOMException('Requested device not found', 'NotFoundError');
    const stream = own ? await getUserMedia.call(this, wanted) : hum();
    const [track] = stream.getAudioTracks();
    // Firefox tells who listens to a track of no event that a page made itself (`pulled`), unless they ask for those too
    const { addEventListener } = track;
    track.addEventListener = (type, heard) => addEventListener.call(track, type, heard, false, true);
    const settings = track.getSettings();
    if (mic.other || !settings.deviceId) {
      const deviceId = mic.other ? 'another-microphone' : 'the-microphone';
      track.getSettings = () => ({ ...settings, deviceId, groupId: `of ${deviceId}` });
    }
    mic.tracks.push(track);  // kept: Safari's engine may drop what was set on an object nobody holds
    return stream;
  };
  const { start } = AudioBufferSourceNode.prototype;
  AudioBufferSourceNode.prototype.start = function played(...when) {
    mic.heard.push([Math.round(this.buffer.duration * 1000), this.buffer.getChannelData(0).some(Boolean)]);
    return start.apply(this, when);
  };
  const { start: sounds } = OscillatorNode.prototype;
  OscillatorNode.prototype.start = function toned(...when) {
    if (this.frequency.value > 200) mic.tones.push(Math.round(this.frequency.value));  // the hum lies below
    return sounds.apply(this, when);
  };
}

const micNow = tab => tab.evaluate(() => ({ asked: window.mic.asked.length, live: window.mic.tracks.filter(track => track.readyState === 'live').length }));

// The microphone is pulled out: how long the page takes to say that it does not record (it gives up after ten seconds).
const pulled = (tab, other) => tab.evaluate(async ([at, sign, another]) => {
  const { mic } = window;
  const [track, from] = [mic.tracks.at(-1), performance.now()];
  Object.assign(mic, { away: true, other: another });
  track.dispatchEvent(new Event('ended'));  // a browser says so of a device that is gone, not of a track that was stopped
  track.stop();
  while (document.querySelector(at).textContent !== sign && performance.now() - from < 10000) await new Promise(resolve => { setTimeout(resolve, 20); });
  return performance.now() - from;
}, [AT.sign, SIGN.lost, other]);

const pluggedIn = tab => tab.evaluate(() => {
  window.mic.away = false;
  navigator.mediaDevices.dispatchEvent(new Event('devicechange'));
});

// A loose plug: the microphone is gone and back in the same moment, and the browser tells both.
const loose = tab => tab.evaluate(() => {
  const track = window.mic.tracks.at(-1);
  track.dispatchEvent(new Event('ended'));
  track.stop();
  navigator.mediaDevices.dispatchEvent(new Event('devicechange'));
});

// --- the screens ----------------------------------------------------------------------------------------------------------
// What the conversation, which stands below the screen, has past the window's edge or its own box's.
const talkTooWide = tab => tab.evaluate(where => [...document.querySelectorAll(`${where} *`)].map(each => {
  const edge = Math.min(document.documentElement.clientWidth, each.closest(where).getBoundingClientRect().right);
  const { width, right } = each.getBoundingClientRect();
  return width && right > edge + 1 ? `${each.tagName}#${each.id}.${each.className}: ${Math.round(right)} of ${Math.round(edge)}` : '';
}).filter(Boolean), AT.talk);

// The place `at` is brought to the window's middle until it stands still there: a line of the conversation is drawn, and takes
// its real height, only once it is in view. (Safari's engine puts the same place a pixel higher or lower each time.)
const centred = (tab, at) => tab.evaluate(async where => {
  const place = document.querySelector(where);
  for (let [still, was, round] = [0, NaN, 0]; still < 3; round++) {
    if (round > 200) throw new Error(`${where} never came into view`);
    place.scrollIntoView({ block: 'center' });
    await new Promise(resolve => { setTimeout(resolve, 40); });
    const { top } = place.getBoundingClientRect();
    still = place.innerText && Math.abs(top - was) < 2 ? still + 1 : 0;
    was = top;
  }
}, at);

// A screen as it stands, at a phone's width and then at the desktop's: what does not fit it, how high its first button stands,
// its words, its picture (the whole page from its top, or what the window shows with the place `at` in its middle); whether a
// visit still needs the page, and whether the link that leaves the page stands there.
let pictures = 0;
async function look(tab, name, at = '') {
  const [wide, first] = [{}, {}];
  pictures += 1;
  for (const size of [PHONE, DESK]) {
    await tab.setViewportSize(size);
    if (at) await centred(tab, at);
    await tab.waitForTimeout(100);
    wide[size.width] = [...await tooWide(tab), ...await talkTooWide(tab)];
    first[size.width] = await tab.$$eval('#main .actions button', ([one]) => one && one.getBoundingClientRect().top + window.scrollY);
    if (INPUT.shots) {
      const file = `${INPUT.scenario}_${String(pictures).padStart(2, '0')}_${name}_${size.width}.png`;
      const top = await tab.evaluate(up => { const was = window.scrollY; if (up) window.scrollTo(0, 0); return was; }, !at);
      await tab.screenshot({ path: path.join(INPUT.shots, file), fullPage: !at });
      await tab.evaluate(was => window.scrollTo(0, was), top);
    }
  }
  step(`screen:${name}`, { wide, first, title: await tab.title(), text: await tab.innerText('body'),
    ...await tab.evaluate(() => {
      const back = document.querySelector('.topbar .back');
      return { needed: visitBusy(), leaves: Boolean(back.offsetParent) && getComputedStyle(back).visibility === 'visible' };
    }) });
}

// A press on one of a visit's buttons. One within 0.7 s after the press before it does nothing (the page's own rule, so that a
// double press never meets the button that took the first one's place): a hand that reads the screen first comes later.
async function press(tab, action) {
  await tab.waitForTimeout(800);
  await tab.click(button(action));
}

const reads = (tab, where, words) => tab.waitForFunction(([at, said]) => document.querySelector(at)?.textContent.includes(said), [where, words]);

// The microphone is let go of a moment after the page no longer records: the last sound of the take comes first.
const letGo = tab => tab.waitForFunction(() => window.mic.tracks.every(track => track.readyState === 'ended'), null, { timeout: 2000 });

// The sign says what the page does now.
async function signs(tab, words) {
  await reads(tab, AT.sign, words);
  if (words !== SIGN.recording) await letGo(tab);
}

const clockAt = (tab, seconds) => tab.waitForFunction(([at, least]) => {
  const [minutes, rest] = (document.querySelector(at)?.textContent || '0:00').split(' ')[0].split(':');
  return minutes * 60 + Number(rest) >= least;
}, [AT.clock, seconds], { timeout: (seconds + 45) * 1000 });

// The start screen, reached from the list.
async function toStart(tab) {
  await tab.goto(`${base}/dictation/`);
  await tab.waitForSelector(AT.list);
  await tab.click(button(DO.visit));
  await tab.waitForSelector(AT.agreed);
}

// Start, pressed by a doctor who has done it before: on the screen that stands, and from their list.
async function begins(tab, patient = INPUT.typed.patient) {
  await tab.fill(AT.patient, patient);
  await tab.check(AT.agreed);
  await press(tab, DO.start);
}

async function pressesStart(tab, patient) {
  await toStart(tab);
  await begins(tab, patient);
}

// The visit so begun, to its first sound: when that came.
async function started(tab, patient) {
  await pressesStart(tab, patient);
  await signs(tab, SIGN.recording);
  return Date.now();
}

// A visit whose start the server answers late: the doctor is back at their list by then, which has it already, and it is
// discarded as they meant. How the list stands at last.
async function leftEarly(tab) {
  let [stored, come] = [null, null];
  const [there, late] = [new Promise(resolve => { stored = resolve; }), new Promise(resolve => { come = resolve; })];
  await tab.route('**/api/dictations', async route => {
    if (route.request().method() !== 'POST') return route.fallback();
    const answer = await route.fetch();
    stored();
    await late;
    return route.fulfill({ response: answer });
  });
  await pressesStart(tab);
  await there;
  await tab.goBack();
  await tab.waitForSelector(button(DO.enter));
  await letGo(tab);
  come();
  await tab.waitForSelector(button(DO.enter), { state: 'detached' });
  await tab.unrouteAll({ behavior: 'wait' });
  return tab.innerText('#main');
}

// Pause: when it was pressed.
async function paused(tab) {
  await press(tab, DO.pause);
  const at = Date.now();
  await signs(tab, SIGN.paused);
  return at;
}

async function resumed(tab) {
  await press(tab, DO.resume);
  await signs(tab, SIGN.recording);
  return Date.now();
}

async function finished(tab) {
  await press(tab, DO.finish);
  await tab.waitForSelector(AT.steps);
}

// Another tab of this browser: a new one, or the one that a press opens.
async function nextTab(browser, { errors }, press = null) {
  const [next] = press ? await Promise.all([browser.waitForEvent('page'), press()]) : [await browser.newPage()];
  next.setDefaultTimeout(WAIT_MS);
  watch(next, { requests: [], errors });
  return next;
}

// The page of a visit whose sign-in is over: when it said so.
async function signedOut(tab, name) {
  await signs(tab, SIGN.over);
  const at = Date.now();
  step(name, { ...await micNow(tab), main: (await tab.innerText('#main')).split('\n').filter(Boolean), colour: await colour(tab),
    link: await tab.$$eval('#main a', all => all.map(each => [each.getAttribute('href'), each.target])), tones: await tones(tab) });
  await look(tab, name);
  return at;
}

// The page after an end that nobody pressed for on it and that took sound with it.
async function emptied(tab, name) {
  await tab.locator('#main', { hasText: 'lost' }).waitFor();
  const shown = { main: (await tab.innerText('#main')).split('\n').filter(Boolean), tones: await tones(tab), ...await micNow(tab),
    visits: await tab.evaluate(() => page.visits.size), told: [await tab.innerText('body'), await tab.title(), tab.url()].join(' ') };
  await look(tab, name);
  return shown;
}

// The sign-in page, filled in; it leads to where it was opened from.
async function fillsIn(tab, who, to = AT.list) {
  await tab.fill('input[name="username"]', who);
  await tab.fill('input[name="password"]', process.env.DICTATION_WALK_PASSWORD);
  await tab.click('form.login-form button[type="submit"]');
  await tab.waitForSelector(to);
}

// "Sign in" pressed on that page: the tab which it opens, once `who` has signed in there. It stands before the first one,
// of which Firefox then draws nothing, not for a picture either, until it is brought to the front again.
async function signsIn(tab, seen, who) {
  const next = await nextTab(tab.context(), seen, () => tab.click('#main a'));
  await fillsIn(next, who);
  return next;
}

// Another device of the same doctor's: a browser that shares nothing with the first, signed in.
async function otherDevice(tab, seen) {
  const browser = await prepared(await tab.context().browser().newContext({ viewport: DESK }));
  await browser.addInitScript(theMicrophone, ENGINE === 'chromium');
  const next = await nextTab(browser, seen);
  await next.goto(`${base}/login/?next=/dictation/`);
  await fillsIn(next, INPUT.username);
  return next;
}

// How far a place moves in the window when `draw` puts something above it, and how much longer the screen becomes by that. (Some
// browsers put it back by themselves, a moment later.)
async function drawnAbove(tab, place, draw) {
  const now = async () => {
    await tab.waitForTimeout(300);
    return [await place.evaluate(one => one.getBoundingClientRect().top), await tab.$eval('#main', main => main.offsetHeight)];
  };
  const [was, short] = await now();
  await draw();
  const [is, long] = await now();
  return { moved: is - was, longer: long - short };
}

// What rests on the page's style alone, as the browser has it: how the bar with Sign stands, and how far below the note's last
// line; how far the conversation scrolls in its box, how far the window goes with it, and the box's share of the window; what is
// done with a line far below; how high the lowest is of all that is pressed in the quotes and in the conversation.
const styled = tab => tab.evaluate(([lines, pressed]) => {
  const [bar, box, page] = [document.querySelector('#main .bar'), document.querySelector(lines), window.scrollY];
  const heights = [...document.querySelectorAll(pressed)].map(one => one.getBoundingClientRect().height);
  box.scrollTop = 700;
  return { bar: getComputedStyle(bar).position,
    below: bar.getBoundingClientRect().top - [...document.querySelectorAll('.paper .line')].at(-1).getBoundingClientRect().bottom,
    scrolled: [box.scrollTop, window.scrollY - page].map(Math.round), share: box.clientHeight / window.innerHeight,
    far: getComputedStyle(box.querySelector('li:last-child')).contentVisibility, pressed: heights.length, lowest: Math.min(...heights) };
}, ['#conversationLines', '.said button, .said a, #conversation button, #conversation a']);

const sent = tab => tab.waitForFunction(() => !document.querySelector('#main').textContent.includes('Not sent yet'));

// Nothing of a visit is recorded here or on its way any more.
const rests = tab => tab.waitForFunction(() => !visitBusy());

// The server's answers to `what`, those of them that are `meant`, are on the way until the function that comes back is called.
async function heldBack(tab, what, meant = () => true) {
  let come;
  const late = new Promise(resolve => { come = resolve; });
  await tab.route(what, async route => {
    const answer = await route.fetch();
    if (await meant(answer)) await late;
    await route.fulfill({ response: answer });
  });
  return come;
}

// Of the sign, the clock and the button of the moment: those of which the window does not show the upper and the lower edge, or over
// which something lies.
const unseen = tab => tab.evaluate(all => all.filter(at => {
  const { left, top, bottom, width } = document.querySelector(at).getBoundingClientRect();
  return ![top + 2, bottom - 2].every(edge => document.elementFromPoint(left + width / 2, edge)?.closest(at));
}), [AT.sign, AT.clock, '#visitTurn']);

// On telephones and on the desktop: how high the first of a visit's buttons stands, and how far from it Finish does.
async function buttonsAt(tab) {
  const at = {};
  for (const [width, height] of [Object.values(SMALLEST), [390, 844], [430, 932], Object.values(DESK)]) {
    await tab.setViewportSize({ width, height });
    at[width] = await tab.evaluate(([first, next]) => {
      const [turn, finish] = [first, next].map(where => document.querySelector(where)?.getBoundingClientRect());
      return [turn.top + window.scrollY, finish && Math.max(finish.top - turn.bottom, finish.left - turn.right)];
    }, [AT.turn, button(DO.finish)]);
  }
  return at;
}

// The colour of the sign's box, by which it is known from two metres; the tones by which the page called so far.
const colour = tab => tab.$eval(AT.sign, sign => getComputedStyle(sign).backgroundColor);
const tones = tab => tab.evaluate(() => window.mic.tones);
// The words of a refused start stand first; its three tones follow as soon as the browser's loudspeaker is there, within ten seconds.
const toned = (tab, count) => tab.waitForFunction(least => window.mic.tones.length >= least, count, { timeout: 12000 });

// What the screen of a visit that is not finished says and offers, what it has of the microphone, and how much it has recorded.
const stands = async tab => ({ sign: await tab.innerText(AT.sign), title: await tab.title(), clock: await tab.innerText(AT.clock),
  level: await tab.$$eval(AT.level, all => all.map(each => each.value)), why: await textsOf(tab, AT.why),
  lines: (await textsOf(tab, `${AT.lines} p, #visitLast`)).filter(Boolean), buttons: await textsOf(tab, '#main .actions button'), colour: await colour(tab),
  samples: await tab.evaluate(() => page.visit.offset), ...await micNow(tab) });

// What a tab says and offers of a visit that is open in another one.
const heldOff = async tab => ({ sign: await tab.innerText(AT.sign), title: await tab.title(), why: await textsOf(tab, AT.why),
  pressed: await textsOf(tab, '#main :is(button, a):not([hidden])'), tones: await tones(tab), ...await micNow(tab) });

// The lines of the conversation; not by innerText, which Safari's engine leaves empty for a line it has not drawn yet.
const talkLines = tab => tab.$$eval(AT.talkLines, all => all.map(each => each.textContent.replace(/\s+/g, ' ').trim()));

// What stands under each line of the note: the labels of what it rests on, what is told of them, and those lines of the conversation.
const under = tab => tab.$$eval('.paper .said[data-said]', all => all.map(each => [each.dataset.said, each.querySelector('p')?.innerText || '',
  [...each.querySelectorAll('li')].map(line => line.innerText.replace(/\s+/g, ' ').trim())]));

// The whole conversation, opened from the note, and what stands above the note of what is missing in it.
async function talkOf(tab) {
  const notices = await textsOf(tab, '.notice');
  await tab.click(`.actions [data-action="${DO.find}"][data-label=""]`);
  await tab.waitForSelector(AT.talkLines);
  return { notices, lines: await talkLines(tab) };
}

// How loud the page says it is, over some seconds: the least and the most.
const levels = tab => tab.evaluate(async at => {
  const seen = [];
  for (let n = 0; n < 40; n++) {
    seen.push(document.querySelector(at).value);
    await new Promise(resolve => { setTimeout(resolve, 100); });
  }
  return [Math.min(...seen), Math.max(...seen)];
}, AT.level);

// How often the server has taken what the page sent it: 'segments', the pieces, or 'finish'.
const taken = (seen, what) => seen.requests.filter(({ path: at, status }) => at.endsWith(`/${what}`) && [200, 201].includes(status)).length;
const pieces = seen => taken(seen, 'segments');
// The server does what the next request to ``where`` asks for, and its answer is lost on the way. The route stays: one that Playwright
// takes away after its one use ({ times: 1 }) ends the interception while the page asks again, and that request may never be told to
// ``watch``, though the server has answered it.
async function loses(tab, where) {
  let lost = false;
  await tab.route(where, async route => {
    if (lost) { await route.continue(); return; }
    lost = true;
    await route.fetch();
    await route.abort();
  });
}

async function arrived(tab, seen, count, what = 'segments') {
  for (const until = Date.now() + WAIT_MS; taken(seen, what) < count; await tab.waitForTimeout(100)) {
    if (Date.now() > until) {
      throw new Error(`${taken(seen, what)} of ${count} ${what} arrived: ${seen.requests.slice(-12).map(({ method, path: at, status }) => `${method} ${at} ${status}`).join(', ')}`);
    }
  }
}

// The last of the next `waiting` that the page sends (`what`) waits until the page reads the visit anew. The server makes its
// second answer about the visit before it has that one, and the answer comes after the other's own: it is older than what the
// page has sent. What it returns waits until both have come.
async function toldLate(tab, seen, what, waiting = 1) {
  const all = taken(seen, what) + waiting;
  let [posts, reads] = [0, 0];
  await tab.route(`**/${what}`, async route => {
    posts += 1;
    while (posts === waiting && reads < 2) await tab.waitForTimeout(100);
    await route.continue();
  });
  await tab.route(/\/api\/dictations\/[0-9a-f-]{36}$/, async route => {
    const answer = await route.fetch();
    reads += 1;
    if (reads === 2) await arrived(tab, seen, all, what);
    await route.fulfill({ response: answer });
  });
  return async () => {
    await arrived(tab, seen, all, what);
    await tab.unrouteAll({ behavior: 'wait' });
  };
}

// The doctor goes to their list while the page still sends, which asks first (`leaves`), and opens the visit again from there.
async function leaves(tab) {
  await tab.goBack();
  await look(tab, 'leaves-while-it-sends');
  await press(tab, DO.leave);
}

async function byTheList(tab) {
  await tab.waitForSelector(AT.list);
  await look(tab, 'list-while-it-sends');
  await tab.click(button(DO.enter));
}

const SCENARIOS = {
  // From the list to the signed note: two takes, the first long enough for two pieces to go up by themselves.
  async whole(tab, seen) {
    await tab.goto(`${base}/dictation/`);
    await tab.waitForSelector(AT.list);
    await look(tab, 'list');
    await tab.click(button(DO.visit));
    await tab.waitForSelector(AT.agreed);
    const start = { title: await tab.innerText(AT.title), say: await textsOf(tab, '.say'), agreed: await tab.isChecked(AT.agreed),
      kind: await tab.innerText('#visitKind'), refused: [] };
    await look(tab, 'start');
    const refused = async () => {
      await press(tab, DO.start);
      await tab.waitForSelector(`${AT.refused}:not([hidden])`);
      start.refused.push(await tab.innerText(AT.refused));
      await toned(tab, 3 * start.refused.length);
    };
    await refused();
    await tab.fill('#printName', INPUT.name);
    await posted(tab, '/api/dictation-print-name', () => tab.click(button('save-name')));
    await tab.fill(AT.patient, INPUT.typed.patient);
    await refused();
    await look(tab, 'start-refused');
    const begun = seen.requests.filter(({ method, path: at }) => method === 'POST' && at === '/api/dictations');
    step('start', { ...start, ...await micNow(tab), started: begun.length, tones: await tones(tab) });
    await tab.check(AT.agreed);
    await press(tab, DO.start);

    await signs(tab, SIGN.recording);
    const took = { title: await tab.title(), at: new URL(tab.url()).hash, moves: await levels(tab) };
    await look(tab, 'recording');
    await clockAt(tab, 35);
    step('take', { ...took, ...await micNow(tab), pieces: pieces(seen) });
    await press(tab, DO.pause);
    await signs(tab, SIGN.paused);
    const stopped = Date.now();
    await look(tab, 'paused');
    step('pause', { title: await tab.title(), ...await micNow(tab) });
    await press(tab, DO.resume);
    await signs(tab, SIGN.recording);
    step('again', { paused: Math.round((Date.now() - stopped) / 1000), ...await micNow(tab) });
    await clockAt(tab, 42);
    await press(tab, DO.pause);
    await signs(tab, SIGN.paused);
    const clock = await tab.innerText(AT.clock);
    await press(tab, DO.finish);
    await tab.waitForSelector(AT.steps);
    step('finish', { clock });

    step('steps', await written(tab, () => look(tab, 'steps')));
    step('review', { kind: await tab.innerText(AT.note), title: await tab.innerText('#docTitle'), findings: await textsOf(tab, '.finding-note'),
      open: await textsOf(tab, '#stillOpen li'), asides: await textsOf(tab, '#main > section > p'), notices: await textsOf(tab, '.notice') });
    await look(tab, 'review');

    // what each line of the note rests on; one of those lines played, and found in the whole conversation
    await tab.click(button(DO.say));
    await tab.waitForSelector(`.paper ${AT.quotes}`);
    const rests = await under(tab);
    await look(tab, 'said');
    const quote = `.paper ${AT.quotes}`;
    await tab.click(`${quote} [data-action="${DO.play}"]`);
    await tab.waitForFunction(() => window.played.length === 1);
    const from = await tab.$eval(`${quote} [data-action="${DO.find}"]`, found => found.dataset.label);
    await tab.click(`${quote} [data-action="${DO.find}"]`);
    await tab.waitForSelector(AT.talkLines);
    await tab.waitForFunction(label => document.activeElement.id === `said-${label}`, from);
    const talk = { from, inView: await tab.evaluate(() => {
      const { top, bottom } = document.activeElement.getBoundingClientRect();
      return top >= 0 && bottom <= window.innerHeight;
    }), lines: await talkLines(tab) };
    await look(tab, 'conversation', ':focus');
    await tab.click(button(DO.back, AT.talk));
    step('said', { under: rests, ...talk, played: await tab.evaluate(() => window.mic.heard),
      back: await tab.evaluate(() => document.activeElement.dataset.label) });

    // the first two things to check: their corrections used, that which puts a line in before any other (one change, and it is
    // offered no more); the third kept as it stands; then a line changed by hand
    for (let n = 0; n < 2; n += 1) {
      await act(tab, () => tab.click('.finding [data-action="use-fix"]'));
      await tab.waitForTimeout(600);  // the second button stands where the first did: sooner it is a double click's second press
    }
    await act(tab, () => tab.click('.finding [data-action="keep-line"]'));
    await tab.click('.paper .line');
    await tab.fill('#edit0', INPUT.line);
    await look(tab, 'line');
    await act(tab, () => tab.click(button('save-edit')));

    // the header: the day of the visit is offered, the rest is typed
    await act(tab, () => tab.click('[data-action="use-heard"][data-field="date_of_service"]'));
    for (const [name, value] of Object.entries(INPUT.header)) {
      await tab.click(`#field-${name}`);
      if (await tab.$('select#edit0')) await tab.selectOption('#edit0', value);
      else await tab.fill('#edit0', value);
      await act(tab, () => tab.click(button('save-edit')));
    }
    step('checked', { open: await textsOf(tab, '#stillOpen li'), done: await tab.innerText('#checkDone'), fields: await textsOf(tab, '.note-fields dd'),
      under: await under(tab) });
    await look(tab, 'checked');

    await tab.click('#signButton');
    await tab.waitForSelector('#signDialog[open]');
    step('box', await tab.innerText('#signText'));
    await look(tab, 'box');
    await posted(tab, '/sign', () => tab.click('[data-action="sign-go"]'));
    await tab.waitForSelector(AT.signed);
    const files = {};
    for (const words of ['Download PDF', 'Download Word']) {
      const [download] = await Promise.all([tab.waitForEvent('download'), tab.click(`.downloads a:has-text("${words}")`)]);
      files[download.suggestedFilename()] = crypto.createHash('sha256').update(fs.readFileSync(await download.path())).digest('hex');
    }
    step('signed', { coded: await tab.getAttribute('.signed a.link', 'href'), files, talk: Boolean(await tab.$(AT.talk)) });
    await look(tab, 'signed');
    await toStart(tab);
    step('next', { agreed: await tab.isChecked(AT.agreed), patient: await tab.inputValue(AT.patient) });
  },

  // Start pressed three times. At the first there is no connection; the server's answer to the second is lost; at the third the
  // browser asks about the microphone, and nobody answers it for longer than ten seconds. Each is a start of its own, for another
  // patient; the last one records.
  async starting(tab, seen) {
    let refused = 0;
    const told = async name => {
      await tab.waitForSelector(`${AT.refused}:not([hidden])`);
      await toned(tab, 3 * (refused += 1));
      step(name, { says: await tab.innerText(AT.refused), title: await tab.title(), agreed: await tab.isChecked(AT.agreed),
        tones: await tones(tab), ...await micNow(tab) });
      await look(tab, name);
    };
    await toStart(tab);
    await tab.context().setOffline(true);
    await begins(tab, 'ZZPATIENTZZ First');
    await told('no-connection');
    const unreached = (await tab.innerText(AT.refused)).includes('The server could not be reached');
    await tab.context().setOffline(false);
    await loses(tab, '**/api/dictations');
    await begins(tab, 'ZZPATIENTZZ Second');
    await told('answer-lost');
    await tab.evaluate(() => { window.mic.question = new Promise(answer => { window.mic.answered = answer; }); });
    await begins(tab);
    await told('not-answered');
    await tab.evaluate(() => window.mic.answered());
    await signs(tab, SIGN.recording);
    step('begun', { ...await stands(tab), tones: await tones(tab) });
    // both starts that failed are made anew, only to be discarded: the lost one at once, that without a connection after 15 seconds,
    // where it was the server that could not be reached
    await arrived(tab, seen, unreached ? 2 : 1, 'discard');
  },

  // On telephones, upright and on their side, with the browser's bars in the window (INPUT.windows): Start stands far down there, and
  // the screen that comes after it is a short one. Pause is pressed where it stands: the click of these tests may move the page first,
  // as no finger does.
  async small(tab) {
    const pauses = async () => {
      const { x, y, width, height } = await tab.locator(button(DO.pause)).boundingBox();
      await tab.mouse.click(x + width / 2, y + height / 2);
      await signs(tab, SIGN.paused);
    };
    for (const [width, height] of INPUT.windows) {
      await tab.setViewportSize({ width, height });
      await started(tab);
      const hidden = {};
      for (const [name, turned] of [['recording', null], ['lost', () => pulled(tab, false)], ['paused', pauses]]) {
        await turned?.();
        await tab.waitForTimeout(800);
        hidden[name] = await unseen(tab);
        if (INPUT.shots) await tab.screenshot({ path: `${INPUT.shots}/small_${width}x${height}_${name}.png` });
      }
      step(`${width}x${height}`, hidden);
      await rests(tab);
    }
  },

  // A slow connection as the visit is started, which the doctor leaves and starts anew; none for half a minute in mid-visit, and
  // none again when it is finished. The doctor's list cannot be read then; once it can, they look at the visit again from there.
  async offline(tab, seen) {
    step('left', { main: await leftEarly(tab) });
    const from = await started(tab);
    await tab.context().setOffline(true);
    await clockAt(tab, 32);
    step('without', { ...await stands(tab), moves: await levels(tab), arrived: pieces(seen) });
    await look(tab, 'no-connection');
    await tab.context().setOffline(false);
    await sent(tab);
    step('with', { ...await stands(tab), arrived: pieces(seen) });
    await tab.context().setOffline(true);
    const seconds = (await paused(tab) - from) / 1000;
    await press(tab, DO.finish);
    await reads(tab, AT.lines, 'tried again by itself');
    step('sending', { ...await stands(tab), seconds });
    await look(tab, 'sending');
    await leaves(tab);
    await tab.waitForSelector('#messageTitle');
    step('unread', { main: (await tab.innerText('#main')).split('\n').filter(Boolean) });
    await look(tab, 'list-not-read');
    await tab.click('#main button');
    await reads(tab, AT.lines, 'tried again by itself');
    await press(tab, DO.list);
    await press(tab, DO.leave);
    await tab.waitForSelector('#messageTitle');
    const both = await toldLate(tab, seen, 'finish');
    await tab.context().setOffline(false);
    await byTheList(tab);
    await tab.waitForSelector(AT.steps);
    await both();
  },

  // The page is loaded again in mid-visit, INPUT.earlier seconds after its last piece came to the server.
  async reload(tab, seen) {
    const dialogs = [];
    tab.on('dialog', dialog => {
      dialogs.push(dialog.type());
      return dialog.accept();
    });
    await started(tab);
    await arrived(tab, seen, 1);
    await clockAt(tab, 18);
    await ask({ ask: 'earlier', seconds: INPUT.earlier });
    const asks = await tab.evaluate(() => !window.dispatchEvent(new Event('beforeunload', { cancelable: true })));
    await tab.reload();
    await signs(tab, SIGN.paused);
    await tab.waitForTimeout(2000);  // a page that asks for a microphone by itself has done so by then
    step('loaded', { asks, dialogs, ...await stands(tab) });
    await look(tab, 'loaded-again');
    await resumed(tab);
    step('again', await stands(tab));
    await look(tab, 'resumed');
    await clockAt(tab, 19);
    await paused(tab);
    await finished(tab);
    await written(tab);
    await look(tab, 'note');
    step('talk', await talkOf(tab));
    await look(tab, 'conversation', AT.gap);
  },

  // What is lost at the two ends of a visit: the page is loaded again before anything of it was stored; then its tab is gone in the
  // middle of a take, as a telephone does without asking, when one whole piece was stored. The doctor opens it anew and finishes it.
  async ends(tab, seen) {
    tab.on('dialog', dialog => dialog.accept());
    const from = await started(tab);
    await clockAt(tab, 3);
    await tab.reload();
    await signs(tab, SIGN.paused);
    const seconds = (await resumed(tab) - from) / 1000;
    step('again', { seconds, ...await stands(tab) });
    await arrived(tab, seen, 1);
    await clockAt(tab, 17);
    const next = await nextTab(tab.context(), seen);
    await tab.close();
    await next.goto(`${base}/dictation/`);
    await next.click(button(DO.enter));
    await signs(next, SIGN.paused);
    step('opened', await stands(next));
    await look(next, 'broke-off');
    await finished(next);
    await written(next);
    await look(next, 'note');
    step('talk', await talkOf(next));
    await look(next, 'conversation', `${AT.gap}:last-child`);
  },

  // The microphone is gone in mid-visit and comes back, later in the same moment; then another one is there in its place.
  async microphone(tab) {
    await started(tab);
    await look(tab, 'recording');
    await clockAt(tab, 3);
    const gone = Date.now();
    step('lost', { after: await pulled(tab, false), ...await stands(tab), tones: await tones(tab) });
    await look(tab, 'microphone-gone');
    await tab.waitForTimeout(3000);  // the length of the break is told afterwards
    await pluggedIn(tab);
    await signs(tab, SIGN.recording);
    step('back', { seconds: (Date.now() - gone) / 1000, moves: await levels(tab), ...await stands(tab) });
    await clockAt(tab, 7);
    await loose(tab);
    await tab.waitForTimeout(2000);  // whatever that opens is open by then
    step('loose', await stands(tab));
    await clockAt(tab, 11);
    const again = Date.now();
    await pulled(tab, true);
    const { asked } = await micNow(tab);
    await pluggedIn(tab);
    await tab.waitForFunction(before => window.mic.asked.length > before, asked);
    await tab.waitForTimeout(2000);  // a page that goes on by itself does so by then
    step('another', await stands(tab));
    await look(tab, 'another-microphone');
    await paused(tab);
    const seconds = (await resumed(tab) - again) / 1000;
    step('resumed', { seconds, ...await stands(tab), exact: await tab.evaluate(() => window.mic.asked) });
    await clockAt(tab, 15);
    await paused(tab);
    step('end', await stands(tab));
    await finished(tab);
    await written(tab);
    step('talk', await talkOf(tab));
    await look(tab, 'conversation', AT.gap);
  },

  // A visit is started in a second tab of the browser while one is recorded in the first.
  async tabs(tab, seen) {
    const from = await started(tab);
    await clockAt(tab, 3);
    const second = await nextTab(tab.context(), seen);
    await toStart(second);
    await begins(second, INPUT.second);
    const to = Date.now();  // the first is paused by the press on Start over there, not by its first sound
    await signs(second, SIGN.recording);
    await signs(tab, SIGN.paused);
    step('first', { seconds: (to - from) / 1000, ...await stands(tab) });
    step('second', await stands(second));
    await look(tab, 'paused-by-another-tab');
    await clockAt(second, 22);  // a loss would be called out once more by then
    step('called', await tones(tab));
    await finished(tab);
    await paused(second);
    await finished(second);
  },

  // The button of a dictation is held down in a second tab while a visit records in the first; then the visit goes on.
  async dictated(tab, seen) {
    const from = await started(tab);
    const second = await nextTab(tab.context(), seen);
    await second.goto(`${base}/dictation/#new`);
    await fillForm(second);
    await clockAt(tab, 3);
    step('open', await stands(tab));
    const to = Date.now();
    const spoken = hold(second, 4000);
    await signs(tab, SIGN.paused);
    step('first', { seconds: (to - from) / 1000, ...await stands(tab), dictates: await second.getAttribute('#talk', 'aria-pressed') });
    await spoken;
    await look(tab, 'paused-by-a-dictation');
    await posted(second, '/finish', () => second.click('#finishButton'));
    await tab.waitForTimeout(22000 - (Date.now() - to));  // a loss would be called out once more by then
    step('called', await tones(tab));
    step('again', { seconds: (await resumed(tab) - to) / 1000 });
    await clockAt(tab, 8);
    await paused(tab);
    step('end', await stands(tab));
    await finished(tab);
  },

  // The microphone is gone for longer than a minute, and the connection with it; the doctor goes on with the visit on another
  // device. Then the first one has both again, and is left.
  async device(tab, seen) {
    await started(tab);
    await tab.context().setOffline(true);
    await clockAt(tab, 4);
    const gone = Date.now();
    await pulled(tab, false);
    const second = await otherDevice(tab, seen);
    await second.click(button(DO.enter));
    await signs(second, SIGN.paused);
    await resumed(second);
    await clockAt(second, 3);
    await paused(second);
    await sent(second);
    step('second', await stands(second));
    await tab.waitForTimeout(62000 - (Date.now() - gone));
    await signs(tab, SIGN.paused);
    step('minute', await stands(tab));
    await look(tab, 'a-minute-lost');
    await pluggedIn(tab);
    await tab.waitForTimeout(6000);  // a page that asks on for the microphone has done so by then
    step('back', await stands(tab));
    await tab.context().setOffline(false);
    await signs(tab, SIGN.lost);
    step('refused', { ...await stands(tab), pressed: await textsOf(tab, '#main :is(button, a):not([hidden])') });
    await look(tab, 'went-on-from-another-device');
    await press(tab, DO.list);
    await tab.waitForSelector(button(DO.leave));
    step('asks', { says: await textsOf(tab, '#main .notice p') });
    await look(tab, 'leaves-what-was-not-sent');
    await press(tab, DO.leave);
    await tab.click(button(DO.enter));
    await signs(tab, SIGN.paused);
    step('opened', await stands(tab));
  },

  // The doctor's sign-in ends on the server while the visit records without a connection. They sign in again in another tab, and
  // the visit goes on; they look at their list while its last piece is on the way, and it goes on once more, to its note.
  async signin(tab, seen) {
    const asked = [];
    tab.on('request', request => asked.push([Date.now(), new URL(request.url()).pathname, request.headers()['x-cpt-poll']]));
    const from = await started(tab);
    await clockAt(tab, 3);
    await tab.context().setOffline(true);
    await clockAt(tab, 18);
    await ask({ ask: 'sign_in', by: 'idle', left: -60 });
    await tab.context().setOffline(false);
    const over = await signedOut(tab, 'over');
    const since = () => asked.filter(([at]) => at > over);
    while (!since().length) await tab.waitForTimeout(200);  // a page that went on sending its pieces would do so sooner
    step('meanwhile', since().map(([, ...what]) => what));
    let both = await toldLate(tab, seen, 'segments', await tab.evaluate(() => [...page.visits.values()][0].queue.length));
    await signsIn(tab, seen, INPUT.username);
    await signs(tab, SIGN.paused);
    const again = Date.now();
    await tab.bringToFront();
    await sent(tab);
    await both();
    step('back', { seconds: (over - from) / 1000, waited: (Date.now() - again) / 1000, ...await stands(tab) });
    await look(tab, 'signed-in-again');
    const seconds = (await resumed(tab) - over) / 1000;
    await clockAt(tab, 25);
    both = await toldLate(tab, seen, 'segments');
    await paused(tab);
    await leaves(tab);
    await byTheList(tab);
    await signs(tab, SIGN.paused);
    await both();
    step('returned', await stands(tab));
    await resumed(tab);
    await clockAt(tab, 28);
    await paused(tab);
    step('end', await stands(tab));
    await finished(tab);
    await written(tab);
    step('talk', { seconds, ...await talkOf(tab) });
  },

  // The sign-in would end before the visit could, so the doctor signs in anew first: in this tab while nothing of a visit waits
  // here, at Start and in a pause, and stands where they stood, from their first press on one Back from their list; else in another one,
  // and until they are back from there all of it has been sent, or not.
  async renewed(tab, seen) {
    const ends = () => ask({ ask: 'sign_in', by: 'longest', left: 1800 });
    const refused = async (name, pressed) => {  // and told aloud
      const before = (await tones(tab)).length;
      await pressed();
      await tab.waitForSelector('#main a');
      await tab.waitForFunction(least => window.mic.tones.length >= least, before + 3);
      step(name, { says: await tab.innerText(AT.refused), ...await micNow(tab) });
      await look(tab, name);
    };
    const here = async to => {
      await tab.click('#main a');
      await fillsIn(tab, INPUT.username, to);
    };
    const waits = async () => {  // the last piece of a take, for its answer
      const come = await heldBack(tab, '**/segments');
      await paused(tab);
      await ends();
      await tab.evaluate(() => checkSession());  // which the page does by itself, now and then
      return come;
    };
    await ends();
    await toStart(tab);
    await tab.evaluate(() => {  // a loudspeaker that needs three seconds to wake, as one without a wire may
      window.AudioContext = class extends AudioContext {
        constructor(...all) {
          super(...all);
          super.suspend();
        }

        async resume() {
          await new Promise(woken => { setTimeout(woken, 3000); });
          await super.resume();
        }
      };
    });
    await refused('before-start', () => begins(tab));
    await here(AT.agreed);
    await tab.click(AT.agreed);
    await tab.goBack();
    await tab.waitForSelector(AT.list);
    await tab.goForward();
    await tab.waitForSelector(AT.agreed);
    await begins(tab);
    await signs(tab, SIGN.recording);
    await clockAt(tab, 3);
    await paused(tab);
    await rests(tab);
    await tab.waitForFunction(() => !idle.checking);  // which the page then asks by itself
    await ends();
    await tab.evaluate(() => checkSession());
    await refused('before-resume', () => press(tab, DO.resume));
    await here(AT.sign);
    await resumed(tab);
    step('rested', { main: await tab.innerText('#main') });
    await clockAt(tab, 6);
    let come = await waits();
    await refused('while-it-sends', () => press(tab, DO.resume));
    let next = await nextTab(tab.context(), seen, () => tab.click('#main a'));
    come();
    await rests(tab);
    await fillsIn(next, INPUT.username);
    await tab.bringToFront();
    await resumed(tab);
    await clockAt(tab, 9);
    come = await waits();
    await press(tab, DO.resume);
    next = await nextTab(tab.context(), seen, () => tab.click('#main a'));
    const old = await tab.evaluate(() => idle.session);  // the answer that there is a new sign-in, long enough for the visit, is late
    const tell = await heldBack(tab, '**/session/activity', async answer => (await answer.json()).session !== old);
    await fillsIn(next, INPUT.username);
    await tab.bringToFront();
    await press(tab, DO.resume);
    await signs(tab, SIGN.opening);
    step('asks', await stands(tab));
    await paused(tab);
    tell();
    await tab.waitForFunction(() => !idle.checking);
    await tab.waitForTimeout(500);
    step('taken-back', await stands(tab));
    await resumed(tab);
    come();
    await clockAt(tab, 12);
    await paused(tab);
    await rests(tab);
    step('end', await stands(tab));
  },

  // Somebody in the room does not want it, while there is no connection. The server's answer to the Discard is lost as well.
  async unwanted(tab, seen) {
    await started(tab);
    await tab.context().setOffline(true);
    await clockAt(tab, 3);
    await paused(tab);
    await tab.setViewportSize(PHONE);
    await tab.dblclick(button(DO.discard));  // the second tap of a hurried finger is no answer
    await tab.waitForTimeout(1000);
    const from = seen.requests.length;
    await tab.click(button(DO.sure, 'dialog[open]'));
    await tab.locator('#main', { hasText: 'not deleted yet' }).waitFor();
    step('still-there', { main: (await tab.innerText('#main')).split('\n').filter(Boolean) });
    await look(tab, 'not-deleted-yet');
    await ask({ ask: 'sign_in', by: 'idle', left: -60 });
    await tab.context().setOffline(false);
    await signedOut(tab, 'over');
    await loses(tab, '**/discard');
    await signsIn(tab, seen, INPUT.username);
    await tab.bringToFront();
    await tab.waitForFunction(() => !/Sign in again|ZZPATIENTZZ/.test(document.querySelector('#main').innerText));
    step('gone', { asked: seen.requests.slice(from).map(({ path: at }) => at), main: await tab.innerText('#main') });
    await look(tab, 'deleted');
  },

  // The sign-in ends once more, over a visit that is finished and not sent yet, so its doctor may be gone; and somebody else
  // signs in. Later their own ends, as nobody did anything, over a visit that has lost its microphone and has nothing left to send:
  // until then its tones called them. And they sign out by hand in that other tab, while a visit of theirs records in the first.
  async stranger(tab, seen) {
    await started(tab);
    await clockAt(tab, 3);
    await tab.context().setOffline(true);
    await paused(tab);
    await press(tab, DO.finish);
    await ask({ ask: 'sign_in', by: 'longest', left: -60 });
    await tab.context().setOffline(false);
    await signedOut(tab, 'over');
    const waited = await tab.evaluate(() => {  // what waits in the page's memory, and how much of it is sound still
      const waiting = [...page.visits.values()].flatMap(visit => visit.queue.map(({ bytes }) => bytes));
      window.sounds = () => waiting.map(bytes => bytes.reduce((count, one) => count + Boolean(one), 0));
      return window.sounds();
    });
    const before = seen.requests.length;
    const second = await signsIn(tab, seen, INPUT.other);
    await tab.bringToFront();
    step('gone', { waited, ...await emptied(tab, 'lost'), left: await tab.evaluate(() => window.sounds()), sent: seen.requests.slice(before) });
    await tab.click('#main a');
    await tab.waitForURL('**/login/**');
    await tab.goBack();
    await tab.waitForSelector(AT.list);  // the next doctor's own
    step('back', { says: await tab.innerText('body'), asked: seen.requests.slice(before).map(({ path: at }) => at) });

    const signsOut = async () => {  // there, and back to this tab
      await second.bringToFront();
      await second.goto(`${base}/`);
      await second.click('button[form="signoutForm"]');
      await tab.bringToFront();
    };
    await started(tab, INPUT.second);  // all of this one is sent when they sign out: the page leaves by itself
    await paused(tab);
    await rests(tab);
    await signsOut();
    await tab.waitForURL('**/login/**');
    await fillsIn(tab, INPUT.other);
    await started(tab, INPUT.second);
    await pulled(tab, false);
    await arrived(tab, seen, 2);
    await ask({ ask: 'sign_in', by: 'idle', left: -60 });
    const called = tab.waitForFunction(count => window.mic.tones.length === count, (await tones(tab)).length + 3);
    await tab.evaluate(() => { checkSession(); });
    await called;
    await tab.waitForURL('**/login/**');
    await fillsIn(tab, INPUT.other);
    await started(tab, INPUT.second);
    await clockAt(tab, 2);
    await signsOut();
    step('ended', await emptied(tab, 'lost-while-recording'));
  },

  // The sign-in ends in mid-visit once more, by its longest time, which a page of CPT Studio in another tab hears first; and this
  // time the doctor goes on in the tab in which they sign in again, while the first one, whose answers are slow, still holds the
  // sound. Once all of it is sent the visit is finished in that second tab; or (INPUT.then) resumed there first.
  async elsewhere(tab, seen) {
    const beside = await nextTab(tab.context(), seen);
    await beside.goto(`${base}/`);
    await tab.bringToFront();
    const from = await started(tab);
    await clockAt(tab, 3);
    await tab.context().setOffline(true);
    await clockAt(tab, INPUT.until);
    await ask({ ask: 'sign_in', by: 'longest', left: -60 });
    await tab.route('**/segments', route => route.abort());
    await tab.context().setOffline(false);
    await beside.evaluate(() => { checkSession(); });
    const over = await signedOut(tab, 'over');
    await tab.unroute('**/segments');
    await beside.close();
    let send;
    const slow = new Promise(resolve => { send = resolve; });
    await tab.route('**/segments', async route => { await slow; await route.continue(); });
    const second = await signsIn(tab, seen, INPUT.username);
    await second.click(button(DO.enter));
    await signs(second, SIGN.elsewhere);
    await look(second, 'open-in-another-tab');
    await second.waitForTimeout(3000);  // it looks again every second
    step('elsewhere', await heldOff(second));
    step('first', { seconds: (over - from) / 1000, ...await stands(tab) });
    const at = Date.now();
    send();
    await signs(second, SIGN.paused);
    step('free', { waited: (Date.now() - at) / 1000, ...await stands(second) });
    await look(second, 'free');
    if (INPUT.then === 'resume') {
      const seconds = (await resumed(second) - over) / 1000;
      await signs(tab, SIGN.elsewhere);
      step('handed', { seconds, ...await heldOff(tab) });
      await tab.bringToFront();
      await look(tab, 'handed-over');
      await second.bringToFront();
      await clockAt(second, INPUT.until + 5);
      await paused(second);
      await signs(tab, SIGN.paused);
      step('returned', await stands(tab));
    }
    step('end', await stands(second));
    await finished(second);
    await tab.waitForSelector(AT.steps);  // the first tab says by itself what became of the visit
    await written(second);
    step('talk', await talkOf(second));
  },

  // Two visits that come to no note: on the first nobody spoke; of the second one part comes back unreadable, twice, and in
  // the rest there seems to be nothing for a note.
  async nothing(tab) {
    const stopped = async name => {  // the server's loop does its steps until the page says that the visit stands still
      while (!await tab.$(AT.failed)) {
        const words = await tab.innerText(AT.steps);
        await ask({ ask: 'step' });
        await tab.waitForFunction(([at, before]) => document.querySelector(at)?.textContent !== before, [AT.steps, words]);
      }
      step(name, { says: await tab.innerText('#main .refusal'), buttons: await textsOf(tab, '#main .actions button'),
        notices: await textsOf(tab, '.notice'), talk: Boolean(await tab.$(AT.talk)) });
      await look(tab, name);
    };
    await started(tab);
    await clockAt(tab, 2);
    await paused(tab);
    await finished(tab);
    await stopped('nobody-spoke');

    await started(tab, INPUT.second);
    await clockAt(tab, 2);
    await paused(tab);
    await resumed(tab);
    await clockAt(tab, 5);
    await paused(tab);
    await finished(tab);
    await stopped('unreadable');
    await tab.click(button(DO.hearAgain));
    await tab.waitForSelector(AT.steps);
    await stopped('no-note');
    await tab.click(button(DO.open, AT.talk));
    await tab.waitForSelector(AT.talkLines);
    step('talk', await talkLines(tab));
    await look(tab, 'no-note-conversation', AT.gap);
    await tab.click(button(DO.writeAgain));
    await tab.waitForSelector(AT.steps);
    await written(tab);
    step('note', { title: await tab.innerText('#docTitle'), notices: await textsOf(tab, '.notice') });
    await look(tab, 'note');
  },

  // What the doctor reads while something is drawn above it, on a desktop and on a phone: the conversation, as the note arrives over
  // it; a line of the note, the first below the page's bar, as what was said comes in under those before it.
  async reading(tab) {
    const places = {};
    for (const size of [DESK, PHONE]) {
      await tab.setViewportSize(size);
      const { id } = await ask({ ask: 'visit' });
      await tab.goto(`${base}/dictation/?${size.width}#d/${id}`);
      await tab.waitForSelector(AT.steps);
      await tab.click(button(DO.open, AT.talk));
      await tab.waitForSelector(AT.talkLines);
      await centred(tab, '#said-S12');
      places[`talk-${size.width}`] = await drawnAbove(tab, tab.locator('#conversationLines'), () => written(tab));

      let come;
      const read = new Promise(resolve => { come = resolve; });
      await tab.route('**/words', async route => { await read; await route.continue(); });
      await tab.reload();
      await tab.waitForSelector(AT.note);
      await tab.click(button(DO.say));
      const line = tab.locator('.paper .line').nth(5);
      await line.evaluate(one => window.scrollBy(0, one.getBoundingClientRect().top - 90));
      places[`note-${size.width}`] = await drawnAbove(tab, line, async () => {
        come();
        await tab.waitForSelector(`.paper ${AT.quotes}`);
      });
      await tab.unroute('**/words');
    }
    step('places', places);
  },

  // Visits with as much in them as there may be: INPUT.opened names each by the state it is in.
  async full(tab) {
    const { review, choosing, failed, recording } = INPUT.opened;
    const open = async (id, at) => {
      await tab.goto(`${base}/dictation/#d/${id}`);
      await tab.waitForSelector(at);
    };
    const timed = async (action, within, at) => {
      const from = Date.now();
      await tab.click(button(action, within));
      await tab.waitForSelector(at);
      return Date.now() - from;
    };
    await tab.goto(`${base}/dictation/`);
    await tab.waitForSelector(AT.list);
    await look(tab, 'list');
    await open(review, AT.note);
    await look(tab, 'note-top', AT.note);
    const said = await timed(DO.say, '#main', `.paper ${AT.quotes}`);
    for (const [name, at] of INPUT.under) await look(tab, name, at);
    const talk = await timed(DO.find, `#main ${AT.quotes}`, AT.talkLines);
    for (const size of [PHONE, DESK]) {
      await tab.setViewportSize(size);
      step(`style-${size.width}`, await styled(tab));
    }
    for (const [name, at] of INPUT.lines) await look(tab, name, at);
    step('full', { said, talk, lines: await tab.$$eval(AT.talkLines, all => all.length), quotes: await tab.$$eval(`.paper ${AT.quotes}`, all => all.length) });
    await tab.keyboard.press('Escape');
    step('escape', await tab.evaluate(() => [document.activeElement.dataset.action, document.activeElement.dataset.label]));
    for (const [id, name, at] of [[choosing, 'choose', '#chooseTitle'], [failed, 'failed', AT.failed]]) {
      await open(id, at);
      await timed(DO.open, AT.talk, AT.talkLines);
      await look(tab, name);
    }
    // a telephone with a low battery lets no page keep its screen on, which is one sentence more
    await tab.evaluate(() => { WakeLock.prototype.request = async () => { throw new DOMException('', 'NotAllowedError'); }; });
    await open(recording, AT.sign);
    for (const [name, turned] of [['paused', null], ['recording', () => resumed(tab)], ['lost', () => pulled(tab, false)],
      ['again', () => paused(tab)]]) {
      await turned?.();
      await look(tab, name);
      step(`buttons-${name}`, await buttonsAt(tab));
    }
  },

  // Each screen on which a visit may stand (INPUT.opened: its name and its address), loaded anew, with what a press opens there:
  // the ways to have the note written anew, and on those of INPUT.discard the question before all of it is deleted. From the
  // one named INPUT.held on, the practice must keep all its records.
  async states(tab) {
    for (const [name, at] of INPUT.opened) {
      if (name === INPUT.held) await ask({ ask: 'hold' });
      await tab.goto(`${base}/dictation/?${name}#${at}`);
      await tab.waitForSelector('#main h1');
      const anew = `${button(DO.anew)}[data-as="again"]`;
      if (await tab.$(anew)) await tab.click(anew);
      await look(tab, name);
      if (INPUT.discard.includes(name)) {
        await tab.click(button(DO.discard));
        await tab.waitForSelector('dialog[open]');
        await look(tab, `${name}-discard`);
        await tab.click(button(DO.keep, 'dialog[open]'));
      }
    }
  },
};

browse(async (tab, seen) => {
  await tab.context().addInitScript(theMicrophone, ENGINE === 'chromium');
  if (ENGINE === 'chromium') await tab.context().grantPermissions(['microphone', 'screen-wake-lock']);  // the others let the screen stay on
  // each answer about a visit that the page asks for again and again: whether it holds any line of the talk
  const [answers, talk] = [[], INPUT.talk || []];
  tab.context().on('response', response => {
    const { pathname } = new URL(response.url());
    if (response.request().method() !== 'GET' || !/^\/api\/dictations(\/[0-9a-f-]+)?$/.test(pathname)) return;
    answers.push(response.text().then(body => talk.filter(line => body.includes(line)), () => []));
  });
  await SCENARIOS[INPUT.scenario](tab, seen);
  step('told', { answers: answers.length, talk: [...new Set((await Promise.all(answers)).flat())] });
});
