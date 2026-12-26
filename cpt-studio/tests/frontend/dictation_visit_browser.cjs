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
const { base, INPUT, ENGINE, DESK, PHONE, step, ask, browse, textsOf, tooWide, posted, act, written } = require('./dictation_walk_browser.cjs');

// What the page calls things: each name stands here alone.
const AT = { list: '#listTitle', title: '#visitTitle', patient: '#typed-patient', agreed: '#agreed', refused: '#visitError', turn: '#visitTurn',
  sign: '#visitSign', clock: '#clock', level: '#visitLevel', why: '#visitWhy', lines: '#visitLines', steps: '#statusWords', note: '#noteTitle',
  failed: '#failedTitle', signed: '#signedTitle', talk: '#conversation', talkLines: '#conversationLines li', quotes: '.said[data-said] li' };
const SIGN = { recording: 'Recording', lost: 'NOT RECORDING', paused: 'Paused - not recording' };
const DO = { visit: 'visit', start: 'visit-start', pause: 'visit-pause', resume: 'visit-resume', finish: 'visit-finish', say: 'show-said',
  play: 'play-line', find: 'in-conversation', back: 'to-note' };
const button = (action, within = '#main') => `${within} [data-action="${action}"]`;

// --- the microphone -------------------------------------------------------------------------------------------------------
// The room's microphone: Chromium's own, which plays the test's recording; in the other engines, which take no file for one, a
// hum that swells and falls. `window.mic` says what was asked of it and holds what it gave; the test takes it away (`away`) and
// gives another in its place (`other`). What the page plays is noted with its length and whether there is any sound in it.
function theMicrophone(own) {
  if (!window.isSecureContext) return;
  const mic = window.mic = { asked: [], tracks: [], away: false, other: false, heard: [] };
  const { getUserMedia } = MediaDevices.prototype;
  const hum = () => {
    const context = new AudioContext();
    const [voice, swell, by, loud, out] = [context.createOscillator(), context.createOscillator(), context.createGain(), context.createGain(),
      context.createMediaStreamDestination()];
    voice.frequency.value = 140;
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
    if (mic.away) throw new DOMException('Requested device not found', 'NotFoundError');
    const stream = own ? await getUserMedia.call(this, wanted) : hum();
    const [track] = stream.getAudioTracks();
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
}

const micNow = tab => tab.evaluate(() => ({ asked: window.mic.asked.length, live: window.mic.tracks.filter(track => track.readyState === 'live').length }));

// --- the screens ----------------------------------------------------------------------------------------------------------
// What the conversation, which stands below the screen, has past the window's edge or its own box's.
const talkTooWide = tab => tab.evaluate(where => [...document.querySelectorAll(`${where} *`)].map(each => {
  const edge = Math.min(document.documentElement.clientWidth, each.closest(where).getBoundingClientRect().right);
  const { width, right } = each.getBoundingClientRect();
  return width && right > edge + 1 ? `${each.tagName}#${each.id}.${each.className}: ${Math.round(right)} of ${Math.round(edge)}` : '';
}).filter(Boolean), AT.talk);

// A screen as it stands, at a phone's width and then at the desktop's: what does not fit it, its words, its picture (the whole
// page from its top; with `whole` false what the window shows).
let pictures = 0;
async function look(tab, name, { whole = true } = {}) {
  const wide = {};
  pictures += 1;
  for (const size of [PHONE, DESK]) {
    await tab.setViewportSize(size);
    await tab.waitForTimeout(100);
    wide[size.width] = [...await tooWide(tab), ...await talkTooWide(tab)];
    if (INPUT.shots) {
      const file = `${INPUT.scenario}_${String(pictures).padStart(2, '0')}_${name}_${size.width}.png`;
      const top = await tab.evaluate(up => { const was = window.scrollY; if (up) window.scrollTo(0, 0); return was; }, whole);
      await tab.screenshot({ path: path.join(INPUT.shots, file), fullPage: whole });
      await tab.evaluate(was => window.scrollTo(0, was), top);
    }
  }
  step(`screen:${name}`, { wide, title: await tab.title(), text: await tab.innerText('body') });
}

// A press on one of a visit's buttons. One within 0.7 s after the press before it does nothing (the page's own rule, so that a
// double press never meets the button that took the first one's place): a hand that reads the screen first comes later.
async function press(tab, action) {
  await tab.waitForTimeout(800);
  await tab.click(button(action));
}

const reads = (tab, where, words, ms = undefined) => tab.waitForFunction(([at, said]) => document.querySelector(at)?.textContent.includes(said),
  [where, words], { timeout: ms });
const signs = (tab, words, ms) => reads(tab, AT.sign, words, ms);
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

// How loud the page says it is, over some seconds: the least and the most.
const levels = tab => tab.evaluate(async at => {
  const seen = [];
  for (let n = 0; n < 40; n++) {
    seen.push(document.querySelector(at).value);
    await new Promise(resolve => { setTimeout(resolve, 100); });
  }
  return [Math.min(...seen), Math.max(...seen)];
}, AT.level);

const pieces = seen => seen.requests.filter(({ path: at, status }) => at.endsWith('/segments') && status === 201).length;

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
    };
    await refused();
    await tab.fill('#printName', INPUT.name);
    await posted(tab, '/api/dictation-print-name', () => tab.click(button('save-name')));
    await tab.fill(AT.patient, INPUT.typed.patient);
    await refused();
    await look(tab, 'start-refused');
    step('start', { ...start, ...await micNow(tab), started: seen.requests.filter(({ method, path: at }) => method === 'POST' && at === '/api/dictations').length });
    await tab.check(AT.agreed);
    await press(tab, DO.start);

    await signs(tab, SIGN.recording);
    const took = { title: await tab.title(), at: new URL(tab.url()).hash, level: await levels(tab) };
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
    const under = await tab.$$eval('.paper .said[data-said]', all => all.map(each => [each.dataset.said, [...each.querySelectorAll('li')]
      .map(line => line.innerText.replace(/\s+/g, ' ').trim())]));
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
    }), lines: await textsOf(tab, AT.talkLines) };
    await look(tab, 'conversation', { whole: false });
    await tab.click(button(DO.back, AT.talk));
    step('said', { under, ...talk, played: await tab.evaluate(() => window.mic.heard), back: await tab.evaluate(() => document.activeElement.dataset.label) });

    // the first thing to check: its correction used; the second kept as it stands; then a line changed by hand
    await act(tab, () => tab.click('.finding [data-action="use-fix"]'));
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
    step('checked', { open: await textsOf(tab, '#stillOpen li'), done: await tab.innerText('#checkDone'), fields: await textsOf(tab, '.note-fields dd') });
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
    step('signed', { at: await tab.innerText('.signed-at'), coded: await tab.getAttribute('.signed a.link', 'href'), files, talk: Boolean(await tab.$(AT.talk)) });
    await look(tab, 'signed');
    await toStart(tab);
    step('next', { agreed: await tab.isChecked(AT.agreed), patient: await tab.inputValue(AT.patient) });
  },
};

browse(async (tab, seen) => {
  await tab.context().addInitScript(theMicrophone, ENGINE === 'chromium');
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
