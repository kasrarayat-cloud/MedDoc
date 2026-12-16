'use strict';
// Unit tests for Dictation Studio's page (dictation/static/dictation/dictation.js) and its recorder on the audio thread
// (dictation-worklet.js): DS-29, DS-30 and DS-31 as revision 5 shrinks and widens them (V1-D-4, V1-D-12 (b) and (c)'s
// plants, V1-D-19 to -21, -24, -26). Synthetic tones, fake timers, fake media tracks, a fake worklet node that runs the
// real worklet classes; no browser, no microphone, no network. The process runs in UTC, so a time the page drew from the
// browser's zone would show here as a UTC time.
// Run: node --test tests/frontend/dictation.test.cjs (tests/test_dictation_assets.py runs it and counts it strictly)
process.env.TZ = 'UTC';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const zlib = require('node:zlib');

const ROOT = path.join(__dirname, '..', '..');
const STATIC = path.join(ROOT, 'dictation', 'static', 'dictation');
const W = require(path.join(STATIC, 'dictation-worklet.js'));
const D = require(path.join(STATIC, 'dictation.js'));
const APP = require(path.join(ROOT, 'studio', 'static', 'studio', 'app.js'));
const SESSION_NEWS = fs.readFileSync(path.join(ROOT, 'studio', 'static', 'studio', 'session_news.js'), 'utf8');
const SOURCE = fs.readFileSync(path.join(STATIC, 'dictation.js'), 'utf8');
// lane A's contract file: the page's requests are held to its routes, headers and limits
const CONTRACT = JSON.parse(fs.readFileSync(path.join(ROOT, 'ops', 'verification', 'dictation-contract.json'), 'utf8'));

const PREROLL = 400 * 16;  // DICTATION_PREROLL_MS's default, in 16 kHz samples
const POSTROLL = 300 * 16;  // DICTATION_POSTROLL_MS's default
const DICTATION_ID = '0b6f6a2e-3c1d-4f7a-9e2b-5d8c7a6b4e3f';
const TAG = '5b2d8f0e-1a2b-4c3d-8e9f-0a1b2c3d4e5f';
const OTHER_TAG = '9c8b7a6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d';
// lane B's B2, A7 (BUILD-PLAN 2.2): Auto's two fixed lines as the page shell carries them (dictation/page.py AUTO_LINES, in
// data-auto-lines-json): begin with the kind of note, one note per dictation; never the patient's name or date of birth
const AUTO_LINES = ['Begin by saying what kind of note this is. One note per dictation: a second procedure or visit is dictated as its own note.',
  'Never say the patient\'s name or date of birth: they are typed above.'];
const SHELL = {
  templates: [
    { id: 'gi.colonoscopy', version: 1, title: 'Colonoscopy', cues: [{ title: 'Procedure', cue: 'Say the procedure.' }],
      lines: ['One procedure per dictation. Both in one session? Dictate each as its own note.',
        'Two procedures in one session? Give the sedation times in one note only, and say so in the other.'] },
    { id: 'gi.egd', version: 1, title: 'Upper endoscopy', cues: [{ title: 'Findings', cue: 'Each finding: the organ and where, what, size, grade, what you did.' }],
      lines: ['One procedure per dictation. Both in one session? Dictate each as its own note.',
        'Two procedures in one session? Give the sedation times in one note only, and say so in the other.'] },
  ],
  printName: 'Dr Synthetic Signer', prerollMs: 400, postrollMs: 300, workletUrl: '/static/dictation/dictation-worklet.js',
  autoLines: AUTO_LINES,
};

// --- fakes ---------------------------------------------------------------------------------------------------------------
const clock = { now: 1000, wall: 1800000000000 };
const timers = {
  list: [], next: 1,
  set(fn, ms) {
    const id = this.next++;
    this.list.push({ id, at: clock.wall + Math.max(0, Number(ms) || 0), fn });
    return id;
  },
  clear(id) { this.list = this.list.filter(timer => timer.id !== id); },
  advance(ms) {
    const end = clock.wall + ms;
    for (;;) {
      this.list.sort((a, b) => a.at - b.at || a.id - b.id);
      const due = this.list[0];
      if (!due || due.at > end) break;
      this.list.shift();
      clock.now += due.at - clock.wall;
      clock.wall = due.at;
      due.fn();
    }
    clock.now += end - clock.wall;
    clock.wall = end;
  },
};

const requests = [];
let respond = () => ({ status: 200, body: {} });
// an answer `respond` holds back ({hold: true}): its request waits here until the test releases it with an answer
// (release({status, body}), or release('offline') for a connection that dropped) - a slow network placed exactly
const held = [];
function fakeFetch(url, init = {}) {
  const body = init.body instanceof Uint8Array ? Uint8Array.from(init.body) : init.body;
  requests.push({ url, method: init.method || 'GET', headers: { ...(init.headers || {}) }, body });
  const answer = respond(url, init, requests.length) || {};
  if (answer.hold) {
    return new Promise((resolve, reject) => {
      held.push({ url, method: init.method || 'GET', answer, release: later => {
        if (later === 'offline') reject(new TypeError('Failed to fetch'));
        else resolve(fakeResponse(url, later || {}));
      } });
    });
  }
  if (answer === 'offline' || answer.offline) return Promise.reject(new TypeError('Failed to fetch'));
  return Promise.resolve(fakeResponse(url, answer));
}

function fakeResponse(url, answer) {
  const status = answer.status ?? 200;
  const json = answer.html ? false : true;
  return {
    status, ok: status >= 200 && status < 300, redirected: false, url,
    headers: { get: name => (String(name).toLowerCase() === 'content-type' ? (json ? 'application/json' : 'text/html; charset=utf-8') : null) },
    json: async () => (answer.body === undefined ? {} : answer.body),
    arrayBuffer: async () => (answer.bytes ? answer.bytes.slice().buffer : new ArrayBuffer(0)),
  };
}

class FakeTrack {
  constructor() { this.readyState = 'live'; }
  stop() { this.readyState = 'ended'; }
  getSettings() {
    return { sampleRate: 48000, channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false,
      deviceId: 'device-synthetic', groupId: 'group-synthetic' };
  }
}
const media = {
  tracks: [], asked: null, holdNext: 0, waiting: [],
  async getUserMedia(constraints) {
    media.asked = constraints;
    if (media.holdNext > 0) {  // a slow permission or device: the microphone is given when the test says
      media.holdNext -= 1;
      await new Promise(resolve => media.waiting.push(resolve));
    }
    const track = new FakeTrack();
    media.tracks.push(track);
    return { getTracks: () => [track] };
  },
};

class FakeBuffer {
  constructor(samples) {
    this.data = Float32Array.from(samples);
    this.numberOfChannels = 1;
    this.duration = samples.length / 16000;
  }
  getChannelData() { return this.data; }
}

class FakeContext {
  constructor() {
    this.sampleRate = FakeContext.rate;
    this.state = 'running';
    this.destination = {};
    this.played = [];
    this.audioWorklet = { addModule: async url => { if (FakeContext.failModule) throw new Error('browser words'); this.module = url; } };
    FakeContext.made.push(this);
  }
  createMediaStreamSource() { return { connect() {}, disconnect() {} }; }
  createGain() { return { gain: { value: 1 }, connect() {}, disconnect() {} }; }
  createBufferSource() {
    const context = this;
    return { buffer: null, connect() {}, start(when, offset, duration) { context.played.push([offset, duration]); }, stop() {} };
  }
  async decodeAudioData(bytes) {
    const view = new DataView(bytes);
    const samples = [];
    for (let at = 44; at + 1 < bytes.byteLength; at += 2) samples.push(view.getInt16(at, true) / 32768);
    this.decoded = bytes.byteLength;
    return new FakeBuffer(samples);
  }
  async close() { this.state = 'closed'; }
  async resume() { this.state = 'running'; }
}
FakeContext.rate = 48000;
FakeContext.made = [];
FakeContext.failModule = false;

// The worklet node as the page meets it, running the real Resampler and TakeRecorder: each command answers at once, and
// each batch of audio is handed over with its events in one message, as the processor sends them.
class FakeNode {
  constructor(context, name, options) {
    assert.equal(name, 'dictation-recorder');
    this.context = context;
    this.options = options;
    this.resampler = new W.Resampler(context.sampleRate);
    this.recorder = new W.TakeRecorder(options.processorOptions);
    this.sent = [];
    this.stream = [];  // every 16 kHz sample the resampler made, kept by the test to compare with
    this.disconnected = false;
    const node = this;
    this.port = { onmessage: null, postMessage(message) { node.command(message); } };
    FakeNode.made.push(this);
  }
  connect() {}
  disconnect() { this.disconnected = true; }
  command(message) {
    const recorder = this.recorder;
    if (message.type === 'press') recorder.press(message.t);
    else if (message.type === 'release') recorder.release(message.t);
    else if (message.type === 'finish') recorder.finish(message.t);
    else if (message.type === 'cut') recorder.cut(message.reason, message.t);
    this.post();
  }
  post(minimum = 0) {
    const out = this.recorder.drain(minimum);
    if (!out) return;
    this.sent.push(out.audio);
    if (this.port.onmessage) this.port.onmessage({ data: out });
  }
  // `input` at the context's rate; the page's clock moves with it, one quantum of 128 at a time; every `dropEvery`-th
  // quantum is lost (the clock moves, no sample arrives), as a starved audio thread loses frames. With `cadence`, a
  // message goes after each quantum as the real processor sends one (its events, or W.BATCH_SAMPLES of audio, 20 ms);
  // else the whole feed arrives as one message.
  feed(input, { dropEvery = 0, cadence = false } = {}) {
    for (let at = 0, quantum = 0; at < input.length; at += 128, quantum += 1) {
      const chunk = input.subarray(at, Math.min(at + 128, input.length));
      clock.now += (chunk.length * 1000) / this.context.sampleRate;
      if (this.recorder.state === 'stopped') continue;
      if (dropEvery && quantum % dropEvery === 0) continue;
      const out = this.resampler.push(chunk);
      for (const sample of out) this.stream.push(sample);
      this.recorder.push(out);
      if (cadence) this.post(W.BATCH_SAMPLES);
    }
    this.post();
  }
  // 16 kHz samples straight into the take recorder (for long runs: the cap)
  feedOutput(samples) {
    clock.now += samples.length / 16;
    this.recorder.push(samples);
    this.post();
  }
}
FakeNode.made = [];

const storageLog = [];
const storage = {
  setItem(key, value) { storageLog.push(['localStorage.setItem', key, value]); },
  getItem(key) { storageLog.push(['localStorage.getItem', key]); return null; },
  removeItem(key) { storageLog.push(['localStorage.removeItem', key]); },
};
let channelImpl = null;
const listeners = [];
const assigned = [];
const hash = { value: '' };
let doc = null;

Object.assign(D.env, {
  fetch: fakeFetch, media: () => media, AudioContext: () => FakeContext, AudioWorkletNode: () => FakeNode,
  BroadcastChannel: () => channelImpl, storage: () => storage, now: () => clock.now, wall: () => clock.wall,
  setTimeout: (fn, ms) => timers.set(fn, ms), clearTimeout: id => timers.clear(id), uuid: () => crypto.randomUUID(),
  assign: url => { assigned.push(url); }, hash: () => hash.value, setHash: value => { hash.value = value; },
  document: () => doc, listen: (type, handler) => { listeners.push([type, handler]); },
});

function reset() {
  Object.assign(D.idle, { deadline: 0, idleEnd: 0, capEnd: 0, warningMs: 120000, lastPing: 0, pinging: null, checking: null,
    timer: 0, channel: null, gone: false, started: false, session: TAG, capClosed: 0, held: 0, warned: false, closedAt: null });
  Object.assign(D.page, { shell: SHELL, screen: '', dictation: null, dictationId: '', recorder: null, player: null,
    leaving: false, outdated: false, poll: 0, editing: null, ask: null, startKey: '', starting: null, editingName: false,
    printName: SHELL.printName, chosen: '', plays: 0, words: [], resume: null, form: null, nav: 0, pauses: new Set(),
    acting: 0, late: [], discarding: null, drawnNav: 0, signing: null, signingNow: false, notice: '', refused: new Map(),
    // repair 4's own fields, clean for every test (its attack's lens B: a press left over could open a box in the next one)
    lineCheck: null, editingDrawn: null, checkSaid: null, discardsOut: 0, reads: 0, drawnRead: 0, givenBack: new Set(),
    finishingKeys: new Set(), more: null,  // lane B's A7: what is open of a screen (a page before it ignores the key)
    noteActOut: null,  // D800 (2): no note act left in flight by a test before (a page before it ignores the key)
    tableCheckWas: null, tableCheckHtml: null });  // lane B's B6m (D896 Q2): no table check drawn by a test before
  timers.list = [];
  requests.length = 0;
  held.length = 0;
  storageLog.length = 0;
  assigned.length = 0;
  listeners.length = 0;
  media.tracks = [];
  media.holdNext = 0;
  media.waiting = [];
  FakeNode.made = [];
  FakeContext.made = [];
  FakeContext.rate = 48000;
  FakeContext.failModule = false;
  channelImpl = null;
  doc = null;
  hash.value = '';
  respond = () => ({ status: 200, body: {} });
}

// The Dictate screen's one dictation (the review repair's form, PAGE-1) for a test that draws no screen: what
// showDictate makes; a recorder armed by hand joins it (its start key the form's), as maybeArm's own would.
function dictateScreen({ recorder = null, detail = null } = {}) {
  D.page.screen = 'dictate';
  // (a page before the repair has no form: the same screen, so its failing-first run reaches the behaviour asserted)
  D.page.form = typeof D.newForm === 'function' ? D.newForm(detail) : null;
  if (detail) {
    D.page.dictation = detail;
    D.page.dictationId = detail.id;
  }
  if (recorder) {
    if (D.page.form) {
      Object.assign(recorder, { form: D.page.form, startKey: D.page.form.key });
      if (recorder.dictationId) D.page.form.dictationId = recorder.dictationId;
      D.page.form.recorders.add(recorder);
    }
    D.page.recorder = recorder;
  }
  return D.page.form;
}

async function settle(rounds = 8) {
  for (let i = 0; i < rounds; i++) await new Promise(resolve => setImmediate(resolve));
}

function tone(rate, seconds, { freq = 440, amp = 0.3 } = {}) {
  const out = new Float32Array(Math.round(rate * seconds));
  for (let i = 0; i < out.length; i++) out[i] = amp * Math.sin((2 * Math.PI * freq * i) / rate);
  return out;
}

async function armed({ rate = 48000, dictationId = DICTATION_ID, startOffset = 0, nextIndex = 1, send } = {}) {
  FakeContext.rate = rate;
  const recorder = new D.Recorder({ dictationId, startOffset, nextIndex, prerollMs: 400, postrollMs: 300,
    workletUrl: SHELL.workletUrl, ...(send ? { send } : {}) });
  assert.equal(await recorder.arm(), true);
  return { recorder, node: FakeNode.made[FakeNode.made.length - 1] };
}

function uploads() {
  return requests.filter(request => /\/segments$/.test(request.url));
}

function offsets(value) {
  return value === '' ? [] : value.split(',').map(Number);
}

const allZero = array => array.every(value => value === 0);
// the resampler holds back HALF_WIDTH input samples of look-ahead, so a stretch of audio fed reaches the ring this many
// output samples short until the next feed: at most 16 x 16000 / 44100, under 6
const LOOKAHEAD = Math.ceil((W.HALF_WIDTH * 16000) / 44100);
const near = (value, expected, why) => assert.ok(Math.abs(value - expected) <= LOOKAHEAD, `${why}: ${value} for ${expected}`);

// --- the resampler and the takes (DS-30, V1-D-24) -----------------------------------------------------------------------
test('the resampler gives the input duration at 16 kHz and keeps a 1 kHz tone at 1 kHz, from 44.1 and 48 kHz', () => {
  for (const rate of [44100, 48000]) {
    const resampler = new W.Resampler(rate);
    const input = tone(rate, 2, { freq: 1000, amp: 0.5 });
    const out = [];
    for (let at = 0; at < input.length; at += 128) out.push(...resampler.push(input.subarray(at, at + 128)));
    out.push(...resampler.flush());
    assert.equal(out.length, Math.ceil((input.length * 16000) / rate), `${rate}: the output's length is the input's duration`);
    let crossings = 0;
    for (let i = 8001; i < 24000; i++) if ((out[i - 1] < 0) !== (out[i] < 0)) crossings += 1;
    assert.ok(Math.abs(crossings / 2 - 1000) <= 2, `${rate}: ${crossings / 2} Hz`);
    const peak = Math.max(...out.slice(8000, 24000).map(Math.abs));
    assert.ok(Math.abs(peak - 0.5 * 32767) < 0.01 * 32767, `${rate}: amplitude ${peak}`);
  }
});

test('a take armed longer than the ring begins with exactly the pre-roll of pre-press audio and sends that pre-roll', async () => {
  for (const rate of [44100, 48000]) {
    reset();
    const { recorder, node } = await armed({ rate });
    node.feed(tone(rate, 1));  // armed for a second: longer than the ring
    const pressAt = node.stream.length;
    recorder.press();
    node.feed(tone(rate, 1, { freq: 300 }));
    recorder.release();
    node.feed(tone(rate, 0.5));
    const take = recorder.takes[0];
    assert.equal(take.preroll, PREROLL, `${rate}: the whole ring`);
    assert.equal(take.press - take.first, PREROLL);
    assert.equal(take.first, 0);
    // the take's first PREROLL samples are the stream's last PREROLL samples before the press, in order
    const segment = recorder.segmenter.open[0];
    assert.deepEqual([...segment.pcm.subarray(0, PREROLL)], node.stream.slice(pressAt - PREROLL, pressAt), `${rate}`);
    await recorder.finish();
    const [sent] = uploads();
    assert.equal(sent.headers['X-Dictation-Prerolls'], String(PREROLL));
    assert.equal(sent.headers['X-Dictation-Presses'], String(PREROLL));
  }
});

test('a take released at sample n ends at exactly n plus the post-roll', async () => {
  reset();
  const { recorder, node } = await armed();
  node.feed(tone(48000, 0.6));
  recorder.press();
  node.feed(tone(48000, 0.8));
  recorder.release();
  const releasedAt = recorder.offset;
  node.feed(tone(48000, 0.7));
  const [take] = recorder.takes;
  assert.equal(take.release, releasedAt);
  assert.equal(take.end, releasedAt + POSTROLL);
  assert.equal(recorder.offset, releasedAt + POSTROLL, 'nothing is kept after the post-roll');
});

test('a press inside the post-roll continues the take and sends no press, and the release before it sends nothing', async () => {
  reset();
  const { recorder, node } = await armed();
  node.feed(tone(48000, 0.6));
  recorder.press();
  node.feed(tone(48000, 0.5));
  recorder.release();
  node.feed(tone(48000, 0.2));  // 200 ms into the 300 ms post-roll
  recorder.press();
  node.feed(tone(48000, 0.5));
  recorder.release();
  const lastRelease = recorder.offset;
  node.feed(tone(48000, 0.5));
  assert.equal(recorder.takes.length, 1, 'one take');
  await recorder.finish();
  const [sent] = uploads();
  assert.deepEqual(offsets(sent.headers['X-Dictation-Presses']), [PREROLL]);
  assert.deepEqual(offsets(sent.headers['X-Dictation-Prerolls']), [PREROLL]);
  assert.deepEqual(offsets(sent.headers['X-Dictation-Releases']), [lastRelease]);
  assert.equal(recorder.capture.drift, 0, 'a continued take is healthy');
});

test('a press sooner than the pre-roll after a take ends begins at the next sample and sends its shortened pre-roll', async () => {
  reset();
  const { recorder, node } = await armed();
  node.feed(tone(48000, 0.6));
  recorder.press();
  node.feed(tone(48000, 0.5));
  recorder.release();
  node.feed(tone(48000, 0.3));  // the post-roll runs out: the take ends at its last sample
  const end = recorder.takes[0].end;
  const streamAtEnd = node.stream.length;
  node.feed(tone(48000, 0.2, { freq: 700 }));  // 200 ms later: less than the 400 ms ring
  const pressStream = node.stream.length;
  recorder.press();
  node.feed(tone(48000, 0.4));
  recorder.release();
  node.feed(tone(48000, 0.4));
  const [, second] = recorder.takes;
  assert.equal(second.first, end, 'the next take begins at the sample after the last one kept');
  assert.equal(second.preroll, pressStream - streamAtEnd);
  assert.ok(second.preroll < PREROLL && second.preroll > 0);
  assert.equal(second.seam, true);
  // no sample is in two takes: the first take's samples and the second's pre-roll meet exactly, without overlap
  assert.equal(recorder.takes[0].end, second.first);
  assert.deepEqual([...recorder.segmenter.open[0].pcm.subarray(second.first, second.press)],
    node.stream.slice(streamAtEnd, pressStream));
  await recorder.finish();
  const [sent] = uploads();
  assert.deepEqual(offsets(sent.headers['X-Dictation-Prerolls']), [PREROLL, second.preroll]);
});

test('no sample is in two takes, and every kept sample is the stream sample of its time', async () => {
  reset();
  const { recorder, node } = await armed();
  const marks = [];
  node.feed(tone(48000, 0.5));
  for (const [hold, gap] of [[0.4, 0.35], [0.3, 0.6], [0.5, 1.0], [0.2, 0.8]]) {
    marks.push(node.stream.length);
    recorder.press();
    node.feed(tone(48000, hold, { freq: 200 + 100 * marks.length }));
    recorder.release();
    node.feed(tone(48000, gap));
  }
  node.feed(tone(48000, 0.5));
  const takes = recorder.takes;
  assert.equal(takes.length, 4);
  assert.deepEqual(takes.map(t => t.seam), [false, true, true, false], 'gaps under 0.7 s are seams, longer ones are not');
  for (let k = 1; k < takes.length; k++) assert.equal(takes[k].first, takes[k - 1].end, `take ${k} begins where ${k - 1} ended`);
  const kept = recorder.segmenter.open[0].pcm.subarray(0, recorder.offset);
  const keptTotal = takes.reduce((sum, take) => sum + take.end - take.first, 0);
  assert.equal(keptTotal, recorder.offset);
  // each take's press sits at its stream position, so its pre-roll is the stream just before it
  takes.forEach((take, k) => {
    assert.deepEqual([...kept.subarray(take.first, take.press)], node.stream.slice(marks[k] - take.preroll, marks[k]));
  });
});

// --- the capture counts (V1-D-24) ----------------------------------------------------------------------------------------
test('the capture counts: dropped frames and clipping count, healthy takes and rolls cut by design never do', async () => {
  const run = async script => {
    reset();
    const { recorder, node } = await armed();
    await script(recorder, node);
    return recorder.capture;
  };
  // 3% of the frames lost while held: the sample count falls short of the take's own clock
  assert.deepEqual(await run(async (recorder, node) => {
    node.feed(tone(48000, 0.6));
    recorder.press();
    node.feed(tone(48000, 6), { dropEvery: 33 });
    recorder.release();
    node.feed(tone(48000, 0.4));
  }), { drift: 1, clipped: 0 });
  // a clipped tone
  assert.deepEqual(await run(async (recorder, node) => {
    node.feed(tone(48000, 0.6));
    recorder.press();
    node.feed(tone(48000, 2, { amp: 3 }).map(value => Math.max(-1, Math.min(1, value))));
    recorder.release();
    node.feed(tone(48000, 0.4));
  }), { drift: 0, clipped: 1 });
  // healthy: a plain take; a press 500 ms after a release (its pre-roll 200 ms); a first take 200 ms after arming; a take
  // continued 200 ms after its release; a take whose post-roll a hidden tab ended
  const healthy = [
    async (recorder, node) => {
      node.feed(tone(48000, 0.6));
      recorder.press();
      node.feed(tone(48000, 3));
      recorder.release();
      node.feed(tone(48000, 0.4));
    },
    async (recorder, node) => {
      node.feed(tone(48000, 0.6));
      recorder.press();
      node.feed(tone(48000, 1));
      recorder.release();
      node.feed(tone(48000, 0.5));
      recorder.press();
      node.feed(tone(48000, 1));
      recorder.release();
      node.feed(tone(48000, 0.4));
      near(recorder.takes[1].preroll, 200 * 16, 'a press 500 ms after a release');
    },
    async (recorder, node) => {
      node.feed(tone(48000, 0.2));
      recorder.press();
      node.feed(tone(48000, 1));
      recorder.release();
      node.feed(tone(48000, 0.4));
      near(recorder.takes[0].preroll, 200 * 16, 'a first take 200 ms after arming');
    },
    async (recorder, node) => {
      node.feed(tone(48000, 0.6));
      recorder.press();
      node.feed(tone(48000, 1));
      recorder.release();
      node.feed(tone(48000, 0.2));
      recorder.press();
      node.feed(tone(48000, 1));
      recorder.release();
      node.feed(tone(48000, 0.4));
    },
    async (recorder, node) => {
      node.feed(tone(48000, 0.6));
      recorder.press();
      node.feed(tone(48000, 1));
      recorder.release();
      node.feed(tone(48000, 0.1));
      await recorder.pause('hidden');
    },
  ];
  for (const script of healthy) assert.deepEqual(await run(script), { drift: 0, clipped: 0 });
});

test('a take flag reads the clock to the cut when a take was cut while held', () => {
  const take = { samples: 16000 + PREROLL, preroll: PREROLL, postroll: 0, fullScale: 0, pressT: 0, releaseT: null, cutT: 1000 };
  assert.deepEqual(D.captureFlags(take, 5000), { drift: false, clipped: false });
  assert.deepEqual(D.captureFlags({ ...take, cutT: null }, 5000), { drift: true, clipped: false }, 'no cut time: the receipt time');
  assert.deepEqual(D.captureFlags({ ...take, pressT: Number.NaN }, 5000), { drift: true, clipped: false }, 'no clock: counted');
});

// --- counts (1) and (1b) on planted answers and offsets (V1-D-12 (c)) ------------------------------------------------------
const take = (first, preroll, holdMs, { seam = false, postroll = POSTROLL } = {}) => {
  const press = first + preroll;
  const release = press + holdMs * 16;
  return { first, press, preroll, release, end: release + postroll, seam };
};
const word = (startMs, endMs) => ({ text: 'w', start: startMs / 1000, end: endMs / 1000 });

test('counts (1) and (1b) are measured from the take\'s first and last sample at a measured edge, never at a seam', () => {
  const t = take(0, PREROLL, 2000);  // samples 0 .. 43200: its first sample starts at 0 ms, its last ends at 2700 ms
  const lastMs = t.end / 16;
  const counts = (words, takes = [t]) => D.edgeCounts(takes, words, PREROLL);
  assert.equal(counts([word(49, 300), word(500, 900)]).first_at_risk, 1, '49 ms after the first sample');
  assert.equal(counts([word(0, 300)]).first_at_risk, 1, 'at the first sample');
  assert.equal(counts([word(50, 300)]).first_at_risk, 0, '50 ms after');
  assert.equal(counts([word(-20, 300)]).first_at_risk, 1, 'begun before the first sample');
  assert.equal(counts([word(100, 300), word(400, lastMs - 49)]).last_at_risk, 1, '49 ms before the last sample');
  assert.equal(counts([word(100, 300), word(400, lastMs - 50)]).last_at_risk, 0, '50 ms before');
  assert.equal(counts([word(100, 300), word(400, lastMs + 30)]).last_at_risk, 1, 'past the last sample');
  // never from the press or the release: a word 60 ms after the first sample is safe though it is 340 ms before the press
  assert.equal(counts([word(60, 300)]).first_at_risk, 0);
  assert.equal(counts([word(60, 300), word(400, (t.release / 16) - 10)]).last_at_risk, 0, 'ended before the release, far from the edge');
});

test('at a seam neither side counts, a word across it counts nothing, and neither take counts toward the five', () => {
  const a = take(0, PREROLL, 1000);
  const b = take(a.end, 150 * 16, 1000, { seam: true });  // a re-press with a 150 ms pre-roll: a seam
  const aEndMs = a.end / 16;
  const across = word(aEndMs - 20, aEndMs + 30);  // a word said across the seam
  // the first take's first word after its press (so it alone counts toward nothing), the seam's word across it
  const words = [word(450, 600), word(aEndMs - 400, aEndMs - 300), across, word(aEndMs + 300, aEndMs + 600)];
  assert.deepEqual(D.edgeCounts([a, b], words, PREROLL),
    { takes: 2, first_at_risk: 0, last_at_risk: 0, began_before_press: 0, ended_after_release: 0 });
  // the same offsets read as an edge, where audio was lost: that word puts both sides at risk, so the seam is what spares it
  const edge = D.edgeCounts([a, { ...b, seam: false }], words, PREROLL);
  assert.equal(edge.first_at_risk, 1, 'the take after: its first word began before its first sample');
  assert.equal(edge.last_at_risk, 1, 'the take before: its last word ended after its last sample');
  assert.equal(edge.ended_after_release, 1, 'and only at an edge does the take before count toward the five');
  // the re-press's first word began before its press, but a 150 ms pre-roll never counts toward the five
  const early = D.edgeCounts([a, b], [word(450, 600), word((b.press / 16) - 100, (b.press / 16) + 200)], PREROLL);
  assert.equal(early.began_before_press, 0);
});

test('a take with a whole pre-roll whose first word starts before its press counts toward the five, at its dictation offset', () => {
  const a = take(0, PREROLL, 1000);
  const gapStart = a.end + 2000 * 16;  // audio lost between the takes: an edge
  const b = take(gapStart, PREROLL, 1500);
  const words = [word(420, 600), word((a.release / 16) + 20, (a.release / 16) + 120),
    word((b.press / 16) - 120, (b.press / 16) + 200), word((b.release / 16) - 300, (b.release / 16) + 40)];
  const counts = D.edgeCounts([a, b], words, PREROLL);
  assert.equal(counts.began_before_press, 1);
  assert.equal(counts.ended_after_release, 2, 'both takes end at a measured edge and their last words ended after the release');
  assert.equal(counts.first_at_risk, 0);
  assert.equal(counts.last_at_risk, 0);
});

test('stored offsets are each segment\'s own (DICT-R-7): a press or release in segment 2 or later is placed by the sizes before it', () => {
  const segments = [
    { index: 2, size: 60000, presses: '10000', prerolls: '6400', releases: '20000' },
    { index: 1, size: 480000, presses: '6400,40000', prerolls: '6400,2000', releases: '20000,50000' },
  ];
  const takes = D.storedTakes(segments, PREROLL);
  assert.deepEqual(takes.map(t => [t.first, t.press, t.preroll, t.release, t.end, t.seam]), [
    [0, 6400, 6400, 20000, 38000, false], [38000, 40000, 2000, 50000, 243600, true], [243600, 250000, 6400, 260000, 270000, false]]);
  assert.equal(D.storedTakes([{ index: 1, size: 20, presses: '1,2', prerolls: '1', releases: '' }], PREROLL), null, 'unequal lists: no counts');
  assert.equal(D.storedTakes([{ index: 1, size: 20, presses: '1;2', prerolls: '1', releases: '' }], PREROLL), null, 'another shape: no counts');
  assert.equal(D.storedTakes([{ index: 1, presses: '1', prerolls: '1', releases: '' }], PREROLL), null, 'no size: no place, no counts');
});

// Lane A's own reading of a segment's three offset headers (dictation/views.py capture_offsets; the contract's
// capture_headers): each in its pattern, presses and pre-rolls of equal length, each press below the segment's sample
// count, each release at most it, each pre-roll at most DICTATION_PREROLL_MS x 16. The problems, [] when lane A takes it.
function laneARefuses(request) {
  const samples = request.body.length / 2;
  const problems = [];
  const lists = {};
  for (const name of ['X-Dictation-Presses', 'X-Dictation-Prerolls', 'X-Dictation-Releases']) {
    const value = request.headers[name] ?? '';
    if (!new RegExp(CONTRACT.capture_headers[name].pattern).test(value)) problems.push(`${name} ${value}`);
    lists[name] = offsets(value);
  }
  const [presses, prerolls, releases] = Object.values(lists);
  if (presses.length !== prerolls.length) problems.push('unequal presses and pre-rolls');
  for (const at of presses) if (at >= samples) problems.push(`press ${at} not below ${samples}`);
  for (const at of releases) if (at > samples) problems.push(`release ${at} past ${samples}`);
  for (const at of prerolls) if (at > PREROLL) problems.push(`pre-roll ${at}`);
  return problems;
}

test('the page sends each segment\'s own offsets, as lane A takes them (DICT-R-7), and the stored takes equal the recorded ones', async () => {
  reset();
  const { recorder, node: fake } = await armed();
  // the real processor's cadence: a message every 20 ms, so a take's end comes a post-roll after its release, when the
  // next segment may already have begun
  const node = { feed: input => fake.feed(input, { cadence: true }) };
  const seconds = samples => samples / 16000;
  node.feed(tone(48000, 0.6));
  // take 1 ends (its post-roll included) 3,000 samples before segment 1 does
  recorder.press();
  node.feed(tone(48000, seconds(240000 - 3000 - PREROLL - POSTROLL)));
  recorder.release();
  node.feed(tone(48000, 1));
  // take 2: its pre-roll begins in segment 1, its press is in segment 2
  recorder.press();
  node.feed(tone(48000, 3));
  recorder.release();
  node.feed(tone(48000, 1));
  // take 3: released 2,000 samples before segment 2 ends; its post-roll runs on into segment 3
  recorder.press();
  node.feed(tone(48000, seconds(480000 - 2000 - recorder.offset)));
  recorder.release();
  node.feed(tone(48000, 1));
  await recorder.finish();
  const [one, two, three] = recorder.takes;
  assert.ok(one.end < 240000 && two.first < 240000 && two.press >= 240000, 'take 2 straddles segments 1 and 2');
  assert.ok(three.release < 480000 && three.end > 480000, 'take 3 is released in segment 2 and ends in segment 3');
  const sent = uploads();
  assert.deepEqual(sent.map(request => request.headers['X-Dictation-Segment']), ['1', '2', '3']);
  for (const request of sent) assert.deepEqual(laneARefuses(request), [], `segment ${request.headers['X-Dictation-Segment']}`);
  const header = (k, name) => offsets(sent[k].headers[name]);
  assert.deepEqual([header(0, 'X-Dictation-Presses'), header(0, 'X-Dictation-Prerolls'), header(0, 'X-Dictation-Releases')],
    [[one.press], [one.preroll], [one.release]], 'segment 1: take 1 alone');
  assert.deepEqual([header(1, 'X-Dictation-Presses'), header(1, 'X-Dictation-Prerolls'), header(1, 'X-Dictation-Releases')],
    [[two.press - 240000, three.press - 240000], [two.preroll, three.preroll], [two.release - 240000, three.release - 240000]],
    'segment 2: takes 2 and 3, by their presses and releases, at its own offsets');
  assert.ok(header(1, 'X-Dictation-Presses')[0] < two.preroll, 'take 2\'s pre-roll reaches back into segment 1');
  assert.deepEqual([header(2, 'X-Dictation-Presses'), header(2, 'X-Dictation-Releases')], [[], []], 'segment 3: no press, no release');
  const stored = sent.map(request => ({ index: Number(request.headers['X-Dictation-Segment']), size: request.body.length,
    presses: request.headers['X-Dictation-Presses'], prerolls: request.headers['X-Dictation-Prerolls'],
    releases: request.headers['X-Dictation-Releases'] }));
  const derived = D.storedTakes(stored, PREROLL);
  assert.deepEqual(derived.map(t => [t.first, t.press, t.preroll, t.release, t.end, t.seam]),
    recorder.takes.map(t => [t.first, t.press, t.preroll, t.release, t.end, t.seam]));
  assert.equal(recorder.segmenter.lost, 0, 'no offset was lost');
});

// --- segments, uploads and the cap ---------------------------------------------------------------------------------------
test('segments hold 15 seconds; a failed upload is sent again with the same index, key and bytes', async () => {
  reset();
  let failures = 1;
  respond = (url) => (/\/segments$/.test(url) && failures-- > 0 ? { status: 503, body: { error: 'busy' } } : { status: 200, body: {} });
  const { recorder, node } = await armed();
  node.feed(tone(48000, 0.6));
  recorder.press();
  node.feed(tone(48000, 16));
  await settle();
  timers.advance(5000);
  await settle();
  const first = uploads();
  assert.equal(first.length, 2, 'the first segment, refused once, then sent again');
  assert.equal(first[0].headers['X-Dictation-Segment'], '1');
  assert.equal(first[1].headers['X-Dictation-Segment'], '1');
  assert.equal(first[0].headers['X-Dictation-Key'], first[1].headers['X-Dictation-Key']);
  assert.deepEqual(first[0].body, first[1].body);
  assert.equal(first[0].body.length, 480000);
  assert.equal(first[0].headers['Content-Type'], 'application/octet-stream');
  assert.equal(first[0].headers['X-CPT-Studio-Client'], D.CLIENT_VERSION);
  recorder.release();
  node.feed(tone(48000, 0.4));
  await recorder.finish();
  const all = uploads();
  assert.equal(all[all.length - 1].headers['X-Dictation-Segment'], '2');
  assert.notEqual(all[all.length - 1].headers['X-Dictation-Key'], first[0].headers['X-Dictation-Key']);
});

test('capture stops at exactly 28,800,000 bytes and says so', async () => {
  reset();
  const { recorder, node } = await armed();
  D.page.recorder = recorder;
  D.page.screen = 'dictate';
  recorder.press();
  const chunk = new Int16Array(240000).fill(1200);
  for (let i = 0; i < 62 && recorder.stopped === ''; i++) node.feedOutput(chunk);
  await settle(20);
  await recorder.sent();
  assert.equal(recorder.stopped, 'cap');
  const total = uploads().reduce((sum, request) => sum + request.body.length, 0);
  assert.equal(total, 28800000);
  assert.equal(uploads().length, 60);
  assert.equal(recorder.offset, 14400000);
  assert.ok(media.tracks.every(track => track.readyState === 'ended'), 'the microphone is released at the cap');
});

// --- the wipe list ------------------------------------------------------------------------------------------------------
function fakeDocument({ hidden = false } = {}) {
  const forms = { submitted: 0, action: '/logout/' };
  return {
    hidden, cookie: 'cptstudio_csrf=synthetic-csrf',
    body: { dataset: {} },
    forms,
    querySelector(selector) {
      if (selector === '#signoutForm') return { setAttribute: (name, value) => { forms.action = value; }, submit: () => { forms.submitted += 1; }, addEventListener() {} };
      return null;
    },
    querySelectorAll() { return []; },
    addEventListener() {},
  };
}

// Every audio buffer a recorder makes, from the moment it is made: what the worklet hands over, each open segment's
// samples and each sealed segment's bytes.
function track(recorder, node) {
  const made = [];
  const segmenter = recorder.segmenter;
  const open = segmenter.openSegment.bind(segmenter);
  segmenter.openSegment = () => {
    const segment = open();
    if (segment) made.push(segment.pcm);
    return segment;
  };
  const seal = segmenter.seal.bind(segmenter);
  segmenter.seal = segment => {
    const sealed = seal(segment);
    made.push(sealed.bytes);
    return sealed;
  };
  return () => [...node.sent, ...made];
}

// A recording in progress: a segment sent or waiting, a take held, audio in an open segment and in the worklet's hands.
async function recording({ stall = false } = {}) {
  respond = (url) => (stall && /\/segments$/.test(url) ? { status: 503, body: {} } : { status: 200, body: {} });
  const { recorder, node } = await armed();
  const buffers = track(recorder, node);
  dictateScreen({ recorder });
  D.page.dictationId = DICTATION_ID;
  node.feed(tone(48000, 0.5));
  recorder.press();
  node.feed(tone(48000, 17));
  await settle();
  assert.ok(buffers().length >= 3 && buffers().some(array => !allZero(array)), 'audio is held before the end');
  return { recorder, node, buffers };
}

test('every end of the wipe list ends every track and zeroes every buffer', async () => {
  const ends = {
    'Finish': async (r, node) => {
      const finishing = D.finishDictation();
      node.feed(tone(48000, 0.5));  // the post-roll Finish waits for runs out
      await finishing;
    },
    'Discard': async () => { await D.discardDictation(); },
    'leaving the Dictate screen': async () => { hash.value = ''; await D.route(); await D.page.recorder?.pausing; },
    'a hidden tab': async (r) => { doc = fakeDocument({ hidden: true }); D.onVisibility(); await r.pausing; },
    'the idle warning': async (r) => { D.showIdleWarning(60000); await r.pausing; },
    'the sign-out': async () => { D.onSignOut(); },
    'the idle end': async () => { doc = fakeDocument(); D.signOutIdle('idle'); },
    'a 401': async () => { respond = () => ({ status: 401, body: { error: 'signed_out', reason: 'idle' } }); await D.sendActivity(); },
    'a forced password change': async () => { respond = () => ({ status: 403, body: { error: 'password_change_required' } }); await D.api('/api/dictations').catch(() => {}); },
    'another tab\'s sign-out': async () => { D.receiveSession({ type: 'signed-out', reason: 'idle', session: TAG }); },
    'a 404 of the dictation': async () => { respond = () => ({ status: 404, body: { error: 'Not found.' } }); await D.api(`/api/dictations/${DICTATION_ID}`).catch(() => {}); },
    'pagehide': async () => {
      doc = fakeDocument();
      D.wire(doc);
      const handler = listeners.find(([type]) => type === 'pagehide');
      assert.ok(handler, 'the page listens for pagehide');
      handler[1]({ persisted: false });
    },
  };
  for (const [name, end] of Object.entries(ends)) {
    reset();
    const { recorder, node, buffers } = await recording();
    await end(recorder, node);
    await settle(12);
    timers.advance(3000);
    await settle(12);
    assert.ok(media.tracks.length > 0 && media.tracks.every(track => track.readyState === 'ended'), `${name}: a track is still live`);
    assert.ok(FakeContext.made.every(context => context.state === 'closed'), `${name}: the audio context is open`);
    const live = buffers().filter(array => !allZero(array));
    assert.equal(live.length, 0, `${name}: ${live.length} audio buffers still hold samples`);
  }
  // the cap, at the end of its own run above, released the microphone; its buffers are zero once its segments are sent
});

test('the cap ends the microphone and zeroes every buffer once its segments are sent', async () => {
  reset();
  const { recorder, node } = await armed();
  const buffers = track(recorder, node);
  D.page.recorder = recorder;
  D.page.screen = 'dictate';
  recorder.press();
  const chunk = new Int16Array(240000).fill(-900);
  for (let i = 0; i < 62 && recorder.stopped === ''; i++) node.feedOutput(chunk);
  await settle(20);
  await recorder.sent();
  assert.equal(recorder.stopped, 'cap');
  assert.ok(media.tracks.every(track => track.readyState === 'ended'));
  assert.ok(buffers().length > 60 && buffers().every(allZero), 'every buffer reads zero after the cap');
});

test('a segment that cannot be sent at a hidden tab is lost from memory, never kept', async () => {
  reset();
  const { buffers } = await recording({ stall: true });
  doc = fakeDocument({ hidden: true });
  respond = () => ({ status: 400, body: { error: 'This piece of the recording was refused.' } });
  D.onVisibility();
  await settle(20);
  timers.advance(60000);
  await settle(20);
  assert.ok(buffers().every(allZero));
});

// --- the page timer (DS-29, DS-D-7) ---------------------------------------------------------------------------------------
test('the page timer speaks the doctors\' protocol on its channel', async () => {
  reset();
  assert.equal(D.SESSION_CHANNEL, APP.SESSION_CHANNEL);
  assert.equal(D.SESSION_CHANNEL, /const CHANNEL = '([^']+)'/.exec(SESSION_NEWS)[1], 'session_news.js posts on the same channel');
  assert.equal(D.ACTIVITY_URL, APP.ACTIVITY_URL);
  assert.equal(D.POLL_HEADER, APP.POLL_HEADER);
  assert.equal(D.ACTIVITY_EVERY_MS, APP.ACTIVITY_EVERY_MS);
  assert.deepEqual(D.ACTIVITY_INPUTS, APP.ACTIVITY_INPUTS);
  for (const dataset of [{ idleSeconds: '840', capSeconds: '28000', warningSeconds: '120', session: TAG }, {}, { idleSeconds: 'x', session: 7 }]) {
    assert.deepEqual(D.pageSession(dataset), APP.pageSession(dataset), JSON.stringify(dataset));
  }
  // the same message through a BroadcastChannel, and through the one storage key where there is none
  const posted = [];
  class Channel { constructor(name) { this.name = name; posted.push(['open', name]); } postMessage(data) { posted.push(['post', this.name, data]); } }
  const strip = message => { const { at, ...rest } = message; assert.equal(typeof at, 'number'); return rest; };
  D.idle.channel = new Channel(D.SESSION_CHANNEL);
  APP.idle.channel = new Channel(APP.SESSION_CHANNEL);
  APP.idle.session = TAG;
  const message = { type: 'deadline', deadline: 1800000900000, cap: 1800028000000, warningMs: 120000 };
  D.shareSession(message);
  APP.shareSession(message);
  const [mine, theirs] = posted.filter(entry => entry[0] === 'post');
  assert.equal(mine[1], theirs[1]);
  assert.deepEqual(strip(mine[2]), strip(theirs[2]));
  D.idle.channel = null;
  APP.idle.channel = null;
  const appStorage = [];
  const saved = globalThis.localStorage;
  globalThis.localStorage = { setItem: (key, value) => appStorage.push([key, value]) };
  try {
    D.shareSession({ type: 'signed-out', reason: 'idle' });
    APP.shareSession({ type: 'signed-out', reason: 'idle' });
  } finally {
    globalThis.localStorage = saved;
  }
  const written = storageLog.filter(entry => entry[0] === 'localStorage.setItem');
  assert.equal(written.length, 1);
  assert.equal(written[0][1], appStorage[0][0]);
  assert.deepEqual(strip(JSON.parse(written[0][2])), strip(JSON.parse(appStorage[0][1])));
  // what session_news.js posts: {type: 'page'} of another session makes this tab ask which session it is in, marked a
  // poll; of its own session, nothing; {type: 'signed-out', reason: 'expired'} of its own session ends it
  requests.length = 0;
  respond = () => ({ status: 200, body: { idle_seconds: 600, cap_seconds: 20000, warning_seconds: 120, session: TAG } });
  D.receiveSession({ type: 'page', session: OTHER_TAG, at: 1 });
  await settle();
  assert.equal(requests.length, 1);
  assert.equal(requests[0].url, '/session/activity');
  assert.equal(requests[0].headers['X-CPT-Poll'], '1', 'a check is no one\'s activity');
  D.receiveSession({ type: 'page', session: TAG, at: 2 });
  await settle();
  assert.equal(requests.length, 1, 'a page of this session asks nothing');
  D.receiveSession({ type: 'signed-out', reason: 'expired', session: TAG, at: 3 });
  assert.equal(D.idle.gone, true);
  assert.ok(assigned[0].startsWith('/login/?'));
});

test('a released button sends no activity ping, and a held one at most one a minute', async () => {
  reset();
  respond = () => ({ status: 200, body: { idle_seconds: 900, cap_seconds: 30000, warning_seconds: 120, session: TAG } });
  const pings = () => requests.filter(request => request.url === '/session/activity' && !request.headers['X-CPT-Poll']).length;
  const pass = async ms => {
    for (let at = 0; at < ms; at += 5000) {
      timers.advance(5000);
      await settle();
    }
  };
  D.idle.lastPing = clock.wall;  // a ping a moment ago
  D.holdPings(true);
  await pass(3 * 60000 + 30000);
  const held = pings();
  assert.equal(held, 3, `held three and a half minutes: ${held} pings`);
  D.holdPings(false);
  const released = pings();
  await pass(10 * 60000);
  assert.equal(pings(), released, 'a released button counts as nothing');
  // the talk button's own release path stops the pings too
  reset();
  respond = () => ({ status: 200, body: { idle_seconds: 900, cap_seconds: 30000, warning_seconds: 120, session: TAG } });
  const { recorder } = await armed();
  dictateScreen({ recorder });
  D.page.dictationId = DICTATION_ID;
  D.idle.lastPing = clock.wall;
  D.talkDown();
  D.talkUp();
  timers.advance(5 * 60000);
  await settle();
  assert.equal(pings(), 0);
});

// --- page memory: no audio, typed text or name in storage (DS-30, P-4) -------------------------------------------------------
test('no audio, typed text or name to print is written to Web Storage, IndexedDB or the Cache API', async () => {
  reset();
  const touched = [];
  const savedGlobals = {};
  for (const name of ['sessionStorage', 'indexedDB', 'caches', 'localStorage']) {
    savedGlobals[name] = globalThis[name];
    globalThis[name] = new Proxy({}, { get: (_, key) => { touched.push(`${name}.${String(key)}`); return () => null; } });
  }
  try {
    respond = (url) => (url === '/api/dictations' ? { status: 200, body: { id: DICTATION_ID } } : { status: 200, body: {} });
    doc = documentWith({ '#attest': element({ id: 'attest', type: 'checkbox', checked: true }) });  // the box a press needs
    const { recorder, node } = await armed({ dictationId: '' });
    dictateScreen({ recorder });
    D.page.chosen = 'gi.colonoscopy';
    D.page.printName = 'Dr Canary Signer';
    D.talkDown();
    node.feed(tone(48000, 16));
    D.talkUp();
    node.feed(tone(48000, 0.5));
    await settle();
    await D.finishDictation();
    await settle();
    D.idle.channel = null;
    D.shareSession({ type: 'deadline', deadline: 1, cap: 2, warningMs: 3 });
  } finally {
    for (const [name, value] of Object.entries(savedGlobals)) globalThis[name] = value;
  }
  // the positive control: audio really flowed through the page (a press, a take, segments sent), so a write of it
  // anywhere would have been seen here
  assert.ok(uploads().length >= 2 && uploads().every(request => request.body.length > 0), 'audio was recorded and sent');
  assert.ok(requests.findIndex(request => request.url === '/api/dictations') < requests.findIndex(request => /\/segments$/.test(request.url)),
    'the dictation started at the first press, before any segment left the page');
  assert.deepEqual(touched, [], 'the page reached for a storage global itself');
  const writes = storageLog.filter(entry => entry[0] !== 'localStorage.getItem');
  assert.equal(writes.length, 1, 'one write: the session channel\'s fallback message');
  assert.equal(writes[0][1], D.SESSION_CHANNEL);
  assert.deepEqual(Object.keys(JSON.parse(writes[0][2])).sort(), ['at', 'cap', 'deadline', 'session', 'type', 'warningMs']);
  assert.ok(!writes[0][2].includes('Canary'));
  const start = requests.find(request => request.url === '/api/dictations' && request.method === 'POST');
  assert.ok(start, 'the dictation started at the first press');
  assert.deepEqual(Object.keys(JSON.parse(start.body.length ? start.body : '{}')).sort(),
    ['client_key', 'mic_settings', 'synthetic_attestation', 'template_id', 'template_version', 'typed']);
  assert.ok(!('deviceId' in JSON.parse(start.body).mic_settings), 'the microphone\'s id never leaves the page');
});

// --- playback (V1-D-4) ----------------------------------------------------------------------------------------------------
test('the recording is fetched in parts in order, joined, decoded by Web Audio and played by ranges', async () => {
  reset();
  const pcm = new Uint8Array(44 + 32000 * 2);
  const view = new DataView(pcm.buffer);
  for (let i = 0; i < 32000; i++) view.setInt16(44 + i * 2, 1000, true);
  const parts = [pcm.slice(0, 44), pcm.slice(44, 30044), pcm.slice(30044)];
  respond = (url) => {
    const part = Number(/part=(\d+)$/.exec(url)[1]);
    return { status: 200, bytes: parts[part], html: false };
  };
  const player = new D.Player(DICTATION_ID, 3);
  await player.play(1.2, 1.9);
  assert.deepEqual(requests.map(request => request.url), [0, 1, 2].map(part => `/api/dictations/${DICTATION_ID}/audio?part=${part}`));
  assert.ok(requests.every(request => request.headers['X-CPT-Studio-Client'] === D.CLIENT_VERSION));
  const context = FakeContext.made[0];
  assert.equal(context.decoded, pcm.length, 'the joined parts are decoded as one recording');
  assert.deepEqual(context.played[0].map(value => Math.round(value * 1000) / 1000), [1.2, 0.7]);
  const data = player.buffer.getChannelData(0);
  player.wipe();
  assert.ok(allZero(data), 'the decoded recording is zeroed when playback ends');
  assert.equal(context.state, 'closed');
  assert.ok(!/new Audio\b|createObjectURL|<audio|blob:/.test(SOURCE), 'no media element and no blob address');
});

test('a tapped word plays from half a second before it, and edited words keep their times by alignment', () => {
  assert.deepEqual(D.hearRange({ start: 2, end: 2.4 }), { from: 1.5, to: 2.9 });
  assert.deepEqual(D.hearRange({ start: 0.2, end: 0.5 }), { from: 0, to: 1 });
  assert.equal(D.hearRange({ start: null, end: 1 }), null);
  const machine = [{ text: 'The', start: 0.1, end: 0.3 }, { text: 'cecum', start: 0.35, end: 0.8 }, { text: 'was', start: 0.9, end: 1.0 },
    { text: 'fifteen', start: 1.1, end: 1.6 }, { text: 'millimeters.', start: 1.7, end: 2.3 }];
  const timed = D.timedWords(machine, 'The cecum was clearly fifteen millimeters.');
  assert.deepEqual(timed.map(w => [w.text, w.start, w.end, w.kept]), [
    ['The', 0.1, 0.3, true], ['cecum', 0.35, 0.8, true], ['was', 0.9, 1.0, true], ['clearly', 1.0, 1.1, false],
    ['fifteen', 1.1, 1.6, true], ['millimeters.', 1.7, 2.3, true]]);
  assert.equal(D.wordsChanged(machine, 'The cecum was clearly fifteen millimeters.'), 1);
  assert.equal(D.wordsChanged(machine, 'The cecum was sixteen millimeters'), 2, 'a changed word: one out, one in; punctuation is not a change');
});

// --- the screens (DS-31) ------------------------------------------------------------------------------------------------
function unescapeHtml(value) {
  return value.replace(/&(amp|lt|gt|quot|#x27|#x60);/g, (_, name) => ({ amp: '&', lt: '<', gt: '>', quot: '"', '#x27': "'", '#x60': '`' }[name]));
}

// Lane N's review payload, in its real shape (dictation/note/checks.py review(), dictation/note/compose.py; lane A's
// contract types.review): the sign repair's DICT-R-4. `lines` is the shown text line by line, every line every key.
const reviewLine = (kind, text, more = {}) => ({ kind, text, field: '', value: '', section: '', item: '', sentences: [], ...more });
const reviewWord = (position, text, entry = '') => ({ position, text, printed: !entry, entry });
const reviewChoice = (name, label, op, typed = '') => ({ choice: name, label, text: typed, op });
const REVIEW = () => {
  const lines = [
    reviewLine('identity', 'Patient: ZZPATIENTZZ Synthetic', { field: 'patient', value: 'ZZPATIENTZZ Synthetic' }),
    reviewLine('identity', 'Date of birth: 1 Jan 1970', { field: 'date_of_birth', value: '1970-01-01' }),
    reviewLine('title', 'Colonoscopy Report'),
    reviewLine('header', 'Date of service: 14 Jan 2027', { field: 'date_of_service', value: '2027-01-14' }),
    reviewLine('header', 'Endoscopist: Dr Synthetic Signer'),
    reviewLine('blank', ''),
    reviewLine('heading', 'FINDINGS', { section: 'findings' }),
    reviewLine('sentence', '1. There was perforation. The polyp was removed.', { section: 'findings', item: 'i1', sentences: [
      { id: 's1', text: 'There was perforation.', held_by: ['12:13'] },
      { id: 's2', text: 'The polyp was removed.', held_by: ['12:13'] }] }),
    reviewLine('fixed', '   Retrieval: not done.', { section: 'findings', item: 'i1' }),
    reviewLine('blank', ''),
  ];
  const shown = lines.map(each => each.text).join('\n');
  return {
    schema: 'dictation-review@1', dictation: DICTATION_ID, draft: 7, revision: 4, signed: false, readable: true, reason: '',
    template: { id: 'gi.colonoscopy', version: 1, title: 'Colonoscopy', print_title: 'Colonoscopy Report' },
    identity_lines: ['Patient: ZZPATIENTZZ Synthetic', 'Date of birth: 1 Jan 1970'],
    header_lines: ['Colonoscopy Report', 'Date of service: 14 Jan 2027', 'Endoscopist: Dr Synthetic Signer'],
    lines,
    transcript: [
      { label: 'S1', words: [reviewWord(10, 'There'), reviewWord(11, 'was'), reviewWord(12, 'no', '12:13'), reviewWord(13, 'perforation.')] },
      { label: 'S2', words: [reviewWord(18, 'a'), reviewWord(19, 'fourteen'), reviewWord(20, 'fourteen', '20:21'), reviewWord(21, 'millimeter'), reviewWord(22, 'polyp')] },
      { label: 'S3', words: [reviewWord(30, 'await', '30:33'), reviewWord(31, 'the', '30:33'), reviewWord(32, 'pathology', '30:33')] },
    ],
    not_in_note: [
      { id: '12:13', start: 12, end: 13, positions: [12], words: 'no', kind: 'set_aside', reason: 'filler', reason_label: 'Filler',
        decided: false, decision: '', choices: [{ choice: 'put_back', label: 'Put it back' }, { choice: 'leave_out', label: 'Leave it out' }],
        offers: [{ sentence: 's1', section: 'findings', section_title: 'Findings', item: 'i1', item_number: 1, text: 'There was perforation.' },
          { sentence: 's2', section: 'findings', section_title: 'Findings', item: 'i1', item_number: 1, text: 'The polyp was removed.' }],
        kept_as: [], kept_as_words: '', used_positions: [] },
      { id: '20:21', start: 20, end: 21, positions: [20], words: 'fourteen', kind: 'set_aside', reason: 'repetition', reason_label: 'Repetition',
        // D800 (1): Keep both and Keep the printed one - the server offers no Keep this one since the lead's D800
        decided: false, decision: '', choices: [{ choice: 'put_back', label: 'Keep both' }, { choice: 'leave_out', label: 'Keep the printed one' }],
        offers: [{ sentence: 's2', section: 'findings', section_title: 'Findings', item: 'i1', item_number: 1, text: 'The polyp was removed.' }],
        kept_as: [19], kept_as_words: 'fourteen', used_positions: [] },
      { id: '30:33', start: 30, end: 33, positions: [30, 31, 32], words: 'await the pathology', kind: 'edit', reason: 'edit',
        reason_label: 'Removed by your edit', decided: true, decision: 'edit', choices: [], offers: [], kept_as: [],
        kept_as_words: '', used_positions: [] },
    ],
    not_in_note_count: 3,
    used_and_set_aside: [],
    items: [
      { id: 'fact:sedation_time:', kind: 'flag', label: 'Start and stop time of sedation?', detail: 'Not in your dictation',
        decided: '', sentence: '', sentences: [], choices: [
          reviewChoice('typed', 'Type it', { op: 'fact', fact: 'sedation_time', item: '', answer: 'typed' }, 'text'),
          reviewChoice('not_done', 'Not done', { op: 'fact', fact: 'sedation_time', item: '', answer: 'not_done' }),
          reviewChoice('not_applicable', 'Not applicable', { op: 'fact', fact: 'sedation_time', item: '', answer: 'not_applicable' }),
          reviewChoice('sedation_elsewhere', 'My moderate sedation is documented in the upper endoscopy note of this session',
            { op: 'fact', fact: 'sedation_time', item: '', answer: 'sedation_elsewhere' })] },
    ],
    sections: [{ key: 'findings', title: 'Findings', shape: 'numbered' }], facts: [],
    fit: { fits: true, better_template: '', misfit: false, kind: '', sentence: '' },
    open: [{ id: 'entry:12:13' }, { id: 'entry:20:21' }, { id: 'fact:sedation_time:' }], open_count: 3, can_sign: false,
    shown_text: shown, shown_sha256: crypto.createHash('sha256').update(shown, 'utf8').digest('hex'),
    sign_box: { patient: 'ZZPATIENTZZ Synthetic', date_of_birth: '1 Jan 1970', name_to_print: 'Dr Synthetic Signer' },
  };
};

// Every entry decided and every item answered, as the server then answers the review
function resolved(review, open = 0) {
  review.not_in_note.forEach(entry => { if (entry.decision === '') Object.assign(entry, { decided: true, decision: 'leave_out', choices: [], offers: [] }); });
  review.items = [];
  review.open_count = open;
  return review;
}

test('"Not in the note" shows every entry struck through at its place in its line, never folded behind a count', () => {
  const html = D.notInNoteView(REVIEW());
  assert.match(html, /<h2 id="notInNoteTitle">Not in the note \(3\)<\/h2>/);
  assert.doesNotMatch(html, /<details|hidden|display:\s*none/);
  assert.match(html, /<p class="entry-line">There was <s class="set-aside">no<\/s> perforation\.<\/p>/);
  assert.match(html, /<p class="entry-line">a fourteen <s class="set-aside">fourteen<\/s> millimeter polyp<\/p>/);
  assert.match(html, /<p class="entry-line"><s class="set-aside">await the pathology<\/s><\/p>/, 'removed by an edit: struck too');
  // each undecided entry carries its own choices; Put it back offers both sentences, by section, item and words, neither chosen
  const e1 = html.slice(html.indexOf('id="entry-12:13"'), html.indexOf('id="entry-20:21"'));
  assert.equal((e1.match(/data-choice="put_back"/g) || []).length, 2);
  assert.match(e1, /Put it back into Findings, item 1: “There was perforation\.”/);
  assert.match(e1, /Put it back into Findings, item 1: “The polyp was removed\.”/);
  assert.match(e1, />Leave it out</);
  assert.doesNotMatch(e1, /aria-pressed="true"|checked|selected/);
  const e2 = html.slice(html.indexOf('id="entry-20:21"'), html.indexOf('id="entry-30:33"'));
  // Keep both puts the copy back into a sentence he picks, as every put-back of listed words does (lane N refuses one
  // that names none)
  assert.match(e2, /data-choice="put_back" data-sentence="s2">Keep both into Findings, item 1: “The polyp was removed\.”</);
  assert.match(e2, />Keep the printed one</);
  assert.doesNotMatch(e2, /Keep this one/, 'D800 (1): no such choice');
  const e3 = html.slice(html.indexOf('id="entry-30:33"'));
  assert.match(e3, /Removed by your edit/);
  assert.doesNotMatch(e3, /data-action="decide"/, 'an edit decided it');
  const identifier = D.entryView({ id: 'e9', reason: 'identifier', before: 'patient', words: 'ZZNAMEZZ', after: 'was', decided: null,
    choices: [{ choice: 'put_back' }, { choice: 'leave_out' }] });
  assert.match(identifier, />This is not the patient&#x27;s identity: keep it</);
  assert.match(identifier, />Leave out</);
});

test('Sign stays off while any must-act item remains, and its box names the patient, the birth date and the signer', () => {
  reset();
  const detail = { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review: REVIEW() };
  assert.match(D.noteView(SHELL, detail, D.page), /id="signButton" disabled>Sign</);
  assert.deepEqual(D.openCount(REVIEW()), { page: 3, server: 3, shown: 3, signable: false });
  const done = resolved(REVIEW(), 1);
  assert.match(D.noteView(SHELL, { ...detail, review: done }, D.page), /id="signButton" disabled>Sign</, 'the server still counts one');
  done.open_count = 0;
  const html = D.noteView(SHELL, { ...detail, review: done }, D.page);
  assert.match(html, /id="signButton">Sign</);
  assert.equal(D.signBoxText(done), 'Sign this note for ZZPATIENTZZ Synthetic, born 1 Jan 1970, as Dr Synthetic Signer? It will be printed as PDF and Word and sent for coding.');
  // the identity lines open the note, exactly as they print, before the header lines
  const drawn = [...html.matchAll(/<span class="line-text">([^<]*)<\/span>/g)].map(match => unescapeHtml(match[1]));
  assert.deepEqual(drawn.slice(0, 3), ['Patient: ZZPATIENTZZ Synthetic', 'Date of birth: 1 Jan 1970', 'Colonoscopy Report']);
  assert.deepEqual(drawn, done.lines.map(line => line.text));
  assert.match(html, /role="status">0</);
});

test('the sign request carries the digest of exactly the lines the page drew', async () => {
  reset();
  const review = resolved(REVIEW());
  D.page.dictation = { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review };
  D.page.dictationId = DICTATION_ID;
  D.page.screen = 'note';
  respond = (url) => (url.endsWith('/sign') ? { status: 200, body: { id: DICTATION_ID, state: 'signed' } }
    : { status: 200, body: { id: DICTATION_ID, state: 'signed', signed: { time: '14 Jan 2027, 9:30 PM PST' } } });
  const screen = liveDocument();
  doc = screen.doc;
  respond = (url, init) => (url.endsWith('/sign') ? { status: 200, body: { id: DICTATION_ID, state: 'signed' } }
    : init.method !== 'POST' && url.endsWith(DICTATION_ID) && !requests.some(request => request.url.endsWith('/sign'))
      ? { status: 200, body: D.page.dictation }
      : { status: 200, body: { id: DICTATION_ID, state: 'signed', signed: { time: '14 Jan 2027, 9:30 PM PST' } } });
  await D.openDictation(DICTATION_ID);  // the screen as the page draws it: Sign reads back what is drawn (ID-1, PAGE-2)
  await D.signNote();  // Sign opens the box, which names this drawing; its Sign signs exactly that (SG-1, PA-8)
  await D.signGo();
  const sign = requests.find(request => request.url.endsWith('/sign'));
  const drawn = [...D.noteView(SHELL, { id: DICTATION_ID, review }, D.page).matchAll(/<span class="line-text">([^<]*)<\/span>/g)]
    .map(match => unescapeHtml(match[1])).join('\n');
  const expected = crypto.createHash('sha256').update(drawn, 'utf8').digest('hex');
  assert.deepEqual(JSON.parse(sign.body), { shown_sha256: expected });  // DICT-R-5: that key and no other
  assert.equal(expected, review.shown_sha256, 'the drawn text is the server\'s shown text');
});

test('the page\'s digest is the standard one for any text', () => {
  const samples = ['', 'a', 'abc', 'é', '💉 polyp', 'x'.repeat(55), 'y'.repeat(56), 'z'.repeat(64), 'line one\nline two'];
  for (let n = 0; n < 200; n += 7) samples.push('Ä'.repeat(n));
  for (const sample of samples) assert.equal(D.textDigest(sample), crypto.createHash('sha256').update(sample, 'utf8').digest('hex'), JSON.stringify(sample.slice(0, 20)));
});

test("every act the page sends is lane N's: {draft, revision, op}, a choice's op exactly as the server gave it", async () => {
  reset();
  const review = REVIEW();
  D.page.dictation = { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review };
  D.page.dictationId = DICTATION_ID;
  D.page.screen = 'note';
  respond = url => (url.endsWith('/note') ? { status: 200, body: { dictation: DICTATION_ID, draft: 7, edits: 1, decisions: 0, open: 2 } }
    : { status: 200, body: D.page.dictation });
  const box = { value: '', focus() {} };
  doc = { cookie: '', querySelector: selector => (selector === '#lineEdit' ? box : null), querySelectorAll: () => [] };
  const click = dataset => D.onClick({ target: { closest: () => ({ dataset }) } });
  const sent = async (dataset, typed) => {
    requests.length = 0;
    click(dataset);
    await settle();
    if (typed !== undefined) {
      box.value = typed;
      click({ action: 'save-line' });
      await settle();
    }
    const posts = requests.filter(request => request.method === 'POST');
    assert.equal(posts.length, 1, JSON.stringify(dataset));
    assert.equal(posts[0].url, `/api/dictations/${DICTATION_ID}/note`);
    return JSON.parse(posts[0].body);
  };
  assert.deepEqual(await sent({ action: 'decide', entry: '12:13', choice: 'put_back', sentence: 's1' }),
    { draft: 7, revision: 4, op: { op: 'decide', start: 12, end: 13, choice: 'put_back', sentence: 's1' } });
  assert.deepEqual(await sent({ action: 'decide', entry: '20:21', choice: 'leave_out' }),
    { draft: 7, revision: 4, op: { op: 'decide', start: 20, end: 21, choice: 'leave_out' } });
  // D879 (I2): a Leave it out of one place is sent by its own id, the place in it
  assert.deepEqual(await sent({ action: 'decide', entry: '20:21', choice: 'leave_out_of:s2' }),
    { draft: 7, revision: 4, op: { op: 'decide', start: 20, end: 21, choice: 'leave_out_of:s2' } });
  assert.deepEqual(await sent({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' }),
    { draft: 7, revision: 4, op: { op: 'fact', fact: 'sedation_time', item: '', answer: 'not_done' } });
  assert.deepEqual(await sent({ action: 'answer', item: 'fact:sedation_time:', choice: 'sedation_elsewhere' }),
    { draft: 7, revision: 4, op: { op: 'fact', fact: 'sedation_time', item: '', answer: 'sedation_elsewhere' } });
  assert.deepEqual(await sent({ action: 'answer', item: 'fact:sedation_time:', choice: 'typed', text: '1' }, 'From 9:02 to 9:20.'),
    { draft: 7, revision: 4, op: { op: 'fact', fact: 'sedation_time', item: '', answer: 'typed', text: 'From 9:02 to 9:20.' } });
  assert.deepEqual(await sent({ action: 'edit-typed', field: 'date_of_service' }, '2027-01-15'),
    { draft: 7, revision: 4, op: { op: 'field', field: 'date_of_service', value: '2027-01-15' } });
  Object.assign(review.not_in_note[0], { decided: true, decision: 'leave_out', choices: [], offers: [] });  // s1, s2 free
  assert.deepEqual(await sent({ action: 'delete-sentence', sentence: 's1' }), { draft: 7, revision: 4, op: { op: 'delete', sentence: 's1' } });
  assert.deepEqual(await sent({ action: 'edit-sentence', sentence: 's2' }, 'The polyp was taken out.'),
    { draft: 7, revision: 4, op: { op: 'edit', sentence: 's2', text: 'The polyp was taken out.' } });
  requests.length = 0;
  review.draft = null;  // a review with no draft id: nothing is sent
  click({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' });
  await settle();
  assert.equal(requests.filter(request => request.method === 'POST').length, 0);
  Object.assign(review, { draft: 7, revision: null });  // D800 (2): nor one with no revision - the server would refuse it
  click({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' });
  await settle();
  assert.equal(requests.filter(request => request.method === 'POST').length, 0);
});

test("Write it again and Try again send lane N's {template}", async () => {
  reset();
  const review = { ...REVIEW(), fit: { fits: false, better_template: 'gi.egd', misfit: true, kind: 'other', sentence: 'It fits Upper endoscopy better.' } };
  D.page.dictation = { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review };
  D.page.dictationId = DICTATION_ID;
  respond = () => ({ status: 200, body: { dictation: DICTATION_ID, job: 3, state: 'writing' } });
  D.onClick({ target: { closest: () => ({ dataset: { action: 'write-again', template: 'gi.egd' } }) } });
  await settle();
  const posted = requests.find(request => request.method === 'POST');
  assert.equal(posted.url, `/api/dictations/${DICTATION_ID}/write-again`);
  assert.deepEqual(JSON.parse(posted.body), { template: 'gi.egd' });
  reset();
  D.page.dictation = { id: DICTATION_ID, state: 'failed', template: { id: 'gi.colonoscopy', version: 1 }, review: null,
    transcript: { doctor: { text: 'w' } } };
  D.page.dictationId = DICTATION_ID;
  respond = () => ({ status: 200, body: { dictation: DICTATION_ID, job: 4, state: 'writing' } });
  D.onClick({ target: { closest: () => ({ dataset: { action: 'try-again' } }) } });
  await settle();
  assert.deepEqual(JSON.parse(requests.find(request => request.method === 'POST').body), { template: 'gi.colonoscopy' });
});

test('a line of two sentences is drawn as one string and offers each sentence its own Edit and Delete', () => {
  const html = D.noteView(SHELL, { id: DICTATION_ID, review: resolved(REVIEW()) }, D.page);
  assert.match(html, /<span class="line-text">1\. There was perforation\. The polyp was removed\.<\/span>/);
  assert.match(html, /data-action="edit-sentence" data-sentence="s1">Edit sentence 1</);
  assert.match(html, /data-action="delete-sentence" data-sentence="s2">Delete sentence 2</);
  assert.match(html, /<p class="note-line blank" data-line="5"><span class="line-text"><\/span><\/p>/);
  assert.match(html, /<p class="note-line fixed" data-line="8"><span class="line-text">   Retrieval: not done\.<\/span><\/p>/);
  assert.doesNotMatch(html, /data-field=""/, 'a line with no typed field offers no [Edit]');
  // what the doctor sees keeps every space the signed text holds: an item's indent, a doubled space (DICT-R-4)
  assert.match(fs.readFileSync(path.join(STATIC, 'dictation.css'), 'utf8'), /\.line-text\{white-space:pre-wrap\}/);
});

test("words set aside and also printed are their own entry, kept where they print or left out, and counted", () => {
  const review = REVIEW();
  review.used_and_set_aside.push({ id: '13:14', start: 13, end: 14, positions: [13], words: 'perforation.', kind: 'set_aside',
    reason: 'filler', reason_label: 'Filler', decided: false, decision: '',
    choices: [{ choice: 'put_back', label: 'Keep it in the note' }, { choice: 'leave_out', label: 'Leave it out' }],
    offers: [], kept_as: [], kept_as_words: '', used_positions: [13] });
  review.open_count = 4;
  assert.equal(D.openCount(review).page, 4);
  assert.match(D.notInNoteView(review), /data-entry="13:14" data-choice="put_back">Keep it in the note</);
});

test("a used entry's card says its words print in the note now and that an answer takes them out only of the places it names (D859 (N3), D885 (3))", () => {
  const review = REVIEW();
  review.used_and_set_aside.push({ id: '13:14', start: 13, end: 14, positions: [13], words: 'perforation.', kind: 'set_aside',
    reason: 'repetition', reason_label: 'Repetition', decided: false, decision: '',
    choices: [{ choice: 'put_back', label: 'Keep it in the note' }, { choice: 'leave_out', label: 'Leave it out of Findings, item 1' }],
    offers: [], kept_as: [], kept_as_words: '', used_positions: [13] });
  const html = D.notInNoteView(review);
  const card = html.slice(html.indexOf('id="entry-13:14"'));
  const line = '<p class="entry-used">These words print in the note now: an answer takes them out only of the places it names.</p>';
  assert.equal(D.USED_ENTRY_TEXT, 'These words print in the note now: an answer takes them out only of the places it names.');
  assert.ok(card.includes(line), 'the used entry says it');
  assert.match(card, /data-entry="13:14" data-choice="leave_out">Leave it out of Findings, item 1</);
  assert.ok(!card.includes('Kept:'), 'and names no copy as kept');
  assert.ok(!html.slice(0, html.indexOf('id="entry-13:14"')).includes(line), 'a listed entry does not');
  review.used_and_set_aside[0] = { ...review.used_and_set_aside[0], decided: true, decision: 'leave_out', choices: [] };
  assert.ok(!D.notInNoteView(review).includes(line), 'once decided it is not said');
});

test("D885 (3): a used entry printing in two places offers ONE Leave it out naming both, and its line names no button", async () => {
  // lane B's B6j - moved from B6i's D879 (I2) shape (a Leave it out of each place, each its own id 'leave_out_of:<s>')
  const review = REVIEW();
  review.used_and_set_aside.push({ id: '13:14', start: 13, end: 14, positions: [13], words: 'perforation.', kind: 'set_aside',
    reason: 'repetition', reason_label: 'Repetition', decided: false, decision: '',
    choices: [{ choice: 'put_back', label: 'Keep it in the note' },
      { choice: 'leave_out', label: 'Leave it out of Findings, item 1 and Impression, item 1' }],
    offers: [], kept_as: [], kept_as_words: '', used_positions: [13] });
  const card = D.notInNoteView(review).slice(D.notInNoteView(review).indexOf('id="entry-13:14"'));
  assert.match(card, /data-entry="13:14" data-choice="leave_out">Leave it out of Findings, item 1 and Impression, item 1</);
  assert.doesNotMatch(card, /leave_out_of/);
  assert.ok(card.includes(D.USED_ENTRY_TEXT), 'the line: true for one place named or several');
  assert.doesNotMatch(D.USED_ENTRY_TEXT, /Leave|Keep|button|alone/, 'it names no button and no "alone"');
});

test("R11-VIEW-3 (D879): a used identifier's card names no button it lacks - its Leave out names its place", () => {
  const review = REVIEW();
  review.used_and_set_aside.push({ id: '13:14', start: 13, end: 14, positions: [13], words: 'perforation.', kind: 'set_aside',
    reason: 'identifier', reason_label: 'Identifier', decided: false, decision: '',
    choices: [{ choice: 'put_back', label: "This is not the patient's identity: keep it" },
      { choice: 'leave_out', label: 'Leave out of Indication' }],
    offers: [], kept_as: [], kept_as_words: '', used_positions: [13] });
  const card = D.notInNoteView(review).slice(D.notInNoteView(review).indexOf('id="entry-13:14"'));
  const said = card.slice(card.indexOf('<p class="entry-used">'), card.indexOf('</p>', card.indexOf('<p class="entry-used">')));
  assert.ok(said.length > 20, card);
  for (const name of ['Leave it out', 'Leave out', 'Keep it in the note', 'Put it back']) assert.ok(!said.includes(name), said);
  assert.match(card, />Leave out of Indication</);
});

test("R10-VIEW-4 (D862 (L)): a used repetition's card never says to edit a value to keep the first version - its words print, and Keep it in the note keeps them", () => {
  const review = REVIEW();
  review.used_and_set_aside.push({ id: '13:14', start: 13, end: 14, positions: [13], words: 'perforation.', kind: 'set_aside',
    reason: 'repetition', reason_label: 'Repetition', decided: false, decision: '',
    choices: [{ choice: 'put_back', label: 'Keep it in the note' }, { choice: 'leave_out', label: 'Leave it out' }],
    offers: [], kept_as: [], kept_as_words: '', used_positions: [13] });
  const html = D.notInNoteView(review);
  const first = `<p class="entry-first">${D.FIRST_VERSION_TEXT}</p>`;
  assert.ok(!html.slice(html.indexOf('id="entry-13:14"')).includes(first), 'the used card does not');
  assert.ok(html.slice(html.indexOf('id="entry-20:21"'), html.indexOf('id="entry-30:33"')).includes(first),
    'a listed repetition still does');
});

test("R10-VIEW-3 (D862 (L)): before Sign, a used entry's words are listed as in the note and set aside - never as not in the note", () => {
  const review = REVIEW();
  review.used_and_set_aside.push({ id: '13:14', start: 13, end: 14, positions: [13], words: 'perforation.', kind: 'set_aside',
    reason: 'repetition', reason_label: 'Repetition', decided: false, decision: '',
    choices: [{ choice: 'put_back', label: 'Keep it in the note' }, { choice: 'leave_out', label: 'Leave it out' }],
    offers: [], kept_as: [], kept_as_words: '', used_positions: [13] });
  const html = D.beforeSignView(review, D.openCount(review));
  assert.ok(html.includes('<li>In the note and set aside: “perforation.”</li>'), html);
  assert.ok(!html.includes('Not in the note: “perforation.”'), html);
  assert.ok(html.includes('<li>Not in the note: “'), 'a listed entry is still listed as not in the note');
});

test("R10-VIEW-1 (D862 (B)): an item's choice buttons wrap their label inside the screen, so no label is cut at its end", () => {
  const css = fs.readFileSync(path.join(STATIC, 'dictation.css'), 'utf8');
  assert.match(css, /\.choices \.button\{white-space:normal;max-width:100%;text-align:left;padding:8px 16px\}/);
});

test("an entry plays from the confirmed words' times, which lane A's detail gives in lane N's positions", () => {
  const words = [];
  for (let i = 0; i < 40; i++) words.push({ text: `w${i}`, segment: 'S1', start_ms: i * 100, end_ms: i * 100 + 80 });
  const detail = { review: REVIEW(), transcript: { doctor: { words } } };
  const [first] = D.reviewEntries(detail.review);
  assert.deepEqual(D.entryPlay(detail, first), { start: 1.2, end: 1.28 });
  const untimed = { transcript: { doctor: { words: words.map(each => ({ ...each, start_ms: null, end_ms: null })) } } };
  assert.equal(D.entryPlay(untimed, first), null);
});

test('a held sentence\'s Edit, Delete and keep-as-own offer its entries\' choices first and send nothing', async () => {
  reset();
  const review = REVIEW();
  review.items.push({ id: 'n2:s2', kind: 'not_found', label: 'Not found in your dictation', detail: '', decided: '',
    sentence: 's2', sentences: [], choices: [reviewChoice('keep_own', 'Keep as your own', { op: 'keep_own', sentence: 's2' })] });
  D.page.dictation = { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review };
  D.page.dictationId = DICTATION_ID;
  D.page.screen = 'note';
  const click = dataset => D.onClick({ target: { closest: () => ({ dataset }) } });
  for (const dataset of [{ action: 'edit-sentence', sentence: 's2' }, { action: 'delete-sentence', sentence: 's1' },
    { action: 'answer', item: 'n2:s2', choice: 'keep_own' }]) {
    D.page.ask = null;
    click(dataset);
    await settle();
    assert.ok(D.page.ask, JSON.stringify(dataset));
    assert.deepEqual(D.page.ask.entries.map(entry => entry.id), ['12:13']);
    assert.equal(D.page.editing, null);
  }
  assert.equal(requests.length, 0, 'nothing is sent for a held sentence');
  // once the entry is decided the sentence is free, and its box starts from its own words, never its line's
  Object.assign(review.not_in_note[0], { decided: true, decision: 'put_back', choices: [], offers: [] });
  D.page.ask = null;
  click({ action: 'edit-sentence', sentence: 's2' });
  assert.equal(D.page.ask, null);
  assert.equal(D.page.editing.target.sentence, 's2');
  assert.equal(D.page.editing.value, 'The polyp was removed.');
});

test('the fit mark shows the writer\'s sentence verbatim with Write it again in either template and Discard', () => {
  const sentence = 'The note writer found that this dictation does not fit Colonoscopy Report and named no other note type, so it cannot be signed as Colonoscopy Report. Both procedures of one session are dictated as two notes. Write it again, or discard it.';
  const review = { ...REVIEW(), fit: { fits: false, better_template: '', misfit: true, kind: 'none', sentence } };
  const html = D.noteView(SHELL, { id: DICTATION_ID, template: { id: 'gi.colonoscopy', version: 1 }, review }, D.page);
  assert.equal(D.fitView(SHELL, { review: REVIEW() }, D.reviewFit(REVIEW())), '', 'a note that fits has no mark');
  assert.ok(html.includes(D.escapeHtml(sentence)));
  assert.match(html, /data-action="write-again" data-template="gi\.egd">Write it again as Upper endoscopy</);
  assert.match(html, /data-action="write-again" data-template="gi\.colonoscopy">Write it again as Colonoscopy</);
  assert.match(html, /<div class="fit" role="status">[\s\S]*data-action="discard">Discard</);
  assert.match(html, /id="signButton" disabled/);
});

test('with more than two templates offered, the fit mark offers the one the writer named, or each other one', () => {
  // D562: a practice is offered its specialty's templates and the general set, so no one of them is "the other"
  const offered = ['ortho.arthroscopy', 'ortho.arthroplasty', 'general.consultation', 'general.procedure', 'general.letter'];
  const shell = { ...SHELL, templates: offered.map(id => ({ id, version: 1, title: `Title of ${id}`, cues: [], lines: [] })) };
  const detail = { id: DICTATION_ID, template: { id: 'ortho.arthroscopy', version: 1 },
    review: { ...REVIEW(), template: { ...REVIEW().template, id: 'ortho.arthroscopy' } } };
  const named = D.fitView(shell, detail, { fits: false, better_template: 'general.procedure', misfit: true, kind: 'other',
    sentence: 'It fits the procedure note better.' });
  const again = html => [...html.matchAll(/data-action="write-again" data-template="([^"]+)">Write it again as ([^<]+)</g)]
    .map(match => [match[1], match[2]]);
  assert.deepEqual(again(named), [['general.procedure', 'Title of general.procedure'],
    ['ortho.arthroscopy', 'Title of ortho.arthroscopy']], 'the named one (not the first other one), then the same one');
  const none = D.fitView(shell, detail, { fits: false, better_template: '', misfit: true, kind: 'none', sentence: 'No fit.' });
  assert.deepEqual(again(none).map(pair => pair[0]), ['ortho.arthroplasty', 'general.consultation', 'general.procedure',
    'general.letter', 'ortho.arthroscopy'], 'each other one, for the doctor to pick, then the same one');
  const unknown = D.fitView(shell, detail, { fits: false, better_template: 'gi.egd', misfit: true, kind: 'other', sentence: 'x' });
  assert.equal(again(unknown).length, offered.length, 'a named template the practice is not offered is never a button');
  assert.ok(!again(unknown).some(pair => pair[0] === 'gi.egd'));
});

test('the Dictate screen shows the chosen template\'s own two lines, Auto\'s two from the shell while Auto is chosen (lane B\'s A7), and with no choice only the lines all share', () => {
  // D562: a practice is offered more than one kind of note, and an operation's lines would contradict a procedure's
  const operation = ['Everything done in this operation goes in one note.', 'Never say the patient\'s name.'];
  const procedure = ['One procedure per dictation.', 'Never say the patient\'s name.'];
  const shell = { ...SHELL, templates: [
    { id: 'neuro.acdf', version: 1, title: 'ACDF', cues: [], lines: operation },
    { id: 'general.procedure', version: 1, title: 'Procedure note', cues: [], lines: procedure }] };
  const lines = html => [...html.matchAll(/<p class="dictate-line">([^<]*)<\/p>/g)].map(match => match[1]);
  assert.deepEqual(lines(D.dictateView(shell, { name: '' })), AUTO_LINES.map(D.escapeHtml),
    'the screen opens in Auto (D777 Q1): its two lines, from the shell');
  assert.deepEqual(lines(D.dictateView(shell, { name: '', chosen: '' })), [D.escapeHtml('Never say the patient\'s name.')],
    'no choice: only what every offered template says');
  assert.deepEqual(lines(D.dictateView(shell, { name: '', chosen: 'neuro.acdf' })), operation.map(D.escapeHtml));
  assert.deepEqual(lines(D.dictateView(shell, { name: '', chosen: 'general.procedure' })), procedure.map(D.escapeHtml));
  assert.match(D.dictateView(shell, { name: '' }), /<div id="dictateLines">/, 'the lines sit where a choice redraws them');
  assert.deepEqual(D.dictateLines(SHELL), SHELL.templates[0].lines, 'gastroenterology\'s two share their two lines');
});

test('a letter is signed and printed and its Sign box and signed screen say it is not sent for coding', () => {
  const shell = { ...SHELL, templates: [...SHELL.templates,
    { id: 'general.letter', version: 1, title: 'Referral or results letter', cues: [], lines: [], coded: false }] };
  const letter = { id: DICTATION_ID, state: 'review', template: { id: 'general.letter', version: 1 },
    review: { ...REVIEW(), template: { ...REVIEW().template, id: 'general.letter' } } };
  const note = { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review: REVIEW() };
  assert.equal(D.noteCoded(shell, letter), false);
  assert.equal(D.noteCoded(shell, note), true, 'a template the shell does not mark is coded, as before');
  assert.equal(D.noteCoded(null, letter), true, 'with no shell the page says what it always said');
  assert.match(D.signBoxText(REVIEW(), D.noteCoded(shell, letter)), /It will be printed as PDF and Word\. A letter is not sent for coding\.$/);
  assert.match(D.signBoxText(REVIEW(), D.noteCoded(shell, note)), /and sent for coding\.$/);
  const before = D.page.shell;
  D.page.shell = shell;
  try {
    const times = { signed: 'Signed 14 Jan 2027, 9:30 PM PST', deletion: 'The recording is deleted on 13 Feb 2027' };
    const signedLetter = D.signedView({ ...letter, state: 'signed', review: { signed: true }, coded_document: null, times });
    assert.match(signedLetter, /<span class="note">A letter is not sent for coding\.<\/span>/);
    assert.doesNotMatch(signedLetter, /Sent for coding|#documents|#doc\//);
    assert.match(signedLetter, new RegExp(`href="/api/dictations/${DICTATION_ID}/files/docx">Download Word<`));
    const encounter = '7d1c2b3a-4e5f-4a6b-8c7d-9e0f1a2b3c4d';
    const signedNote = D.signedView({ ...note, state: 'signed', review: { signed: true }, coded_document: encounter, times });
    assert.match(signedNote, new RegExp(`href="/#doc/${encounter}">Sent for coding: open in CPT Studio<`));
  } finally {
    D.page.shell = before;
  }
});

test('the sedation question offers the other note as a third answer, and the refusal offers Try again or Discard', () => {
  const html = D.itemView(REVIEW().items[0]);
  assert.match(html, /Start and stop time of sedation\?/);
  assert.match(html, />My moderate sedation is documented in the upper endoscopy note of this session</);
  assert.match(html, />Type it<.*>Not done<.*>Not applicable</s);
  const refusal = D.refusalView({ id: DICTATION_ID, template: { id: 'gi.colonoscopy', version: 1 }, state: 'failed', transcript: { doctor: { text: 'w' } } });
  assert.match(refusal, /The note could not be written from this dictation\. Try again, or discard it\./);
  assert.match(refusal, /data-action="try-again">Try again</);
  assert.match(refusal, /data-action="discard">Discard</);
  assert.match(refusal, /<h1 id="failedTitle">Colonoscopy<\/h1>/);
  // a recording that could not be transcribed has no note to write again: Discard alone, the page's sentence (lane A's
  // detail carries `failure_kind`, a word for the record, and no sentence)
  const speech = D.refusalView({ id: DICTATION_ID, template: { id: 'gi.egd', version: 1 }, state: 'failed', failure_kind: 'document',
    transcript: { machine: null, doctor: null } });
  assert.doesNotMatch(speech, /try-again|transcribe-again/);
  // lane W's own sentence for the kind (TRANSCRIPTION_TEXT; PAGE-7 of the review repair)
  assert.match(speech, /This recording could not be transcribed\. Record it again\./);
  assert.match(speech, /<h1 id="failedTitle">Upper endoscopy<\/h1>/);
  assert.match(speech, /data-action="discard">Discard</);
});

test('the Dictate screen: the name to print, Auto chosen (lane B\'s A7), its two lines, the typed fields, the box and the browser line', () => {
  const unset = D.dictateView(SHELL, { name: '' });
  assert.match(unset, /<label for="printName">Your name as it prints on your notes<\/label>/);
  assert.match(unset, /<select id="template"><option value="auto" selected>Auto: chosen from what you say<\/option><option value="gi\.colonoscopy">Colonoscopy<\/option><option value="gi\.egd">Upper endoscopy<\/option><\/select>/);
  assert.equal((unset.match(/ selected/g) || []).length, 2, 'only Auto (D777 Q1) and "Not sure" are preselected');
  for (const line of AUTO_LINES) assert.ok(unset.includes(`<p class="dictate-line">${D.escapeHtml(line)}</p>`), line);
  assert.doesNotMatch(unset, /One procedure per dictation/, 'no template\'s own lines before one is chosen by hand');
  for (const [key, , kind] of D.TYPED_FIELDS.filter(([, , kind]) => kind !== 'select')) {
    const limit = kind === 'text' ? ` maxlength="${D.TYPED_CHARS}"` : '';  // lane A's limits.typed_field_chars
    assert.match(unset, new RegExp(`<input id="typed-${key}" data-typed="${key}" type="${kind}"${limit} autocomplete="off" spellcheck="false">`));
  }
  assert.equal(D.TYPED_CHARS, CONTRACT.limits.typed_field_chars);
  assert.match(unset, /<input id="printName" type="text" maxlength="120" autocomplete="off" spellcheck="false"/);
  assert.match(unset, /<input type="checkbox" id="attest"> This dictation is synthetic\. It contains no real patient information\./);
  assert.ok(unset.includes(D.BROWSER_TEXT));
  assert.ok(unset.includes(D.escapeHtml(D.PRESS_TEXT)));
  assert.match(unset, /id="talk" class="talk" aria-pressed="false" disabled/);
  const set = D.dictateView(SHELL, { name: 'Dr Synthetic <Signer>' });
  assert.match(set, /Signed as <strong id="signerName">Dr Synthetic &lt;Signer&gt;<\/strong> <button type="button" class="link" data-action="change-name">Change<\/button>/);
  assert.doesNotMatch(set, /id="printName"/);
  // every text box on every screen opts out of form history and spell check
  const boxes = [unset, D.wordsView({ template: { id: 'gi.colonoscopy', version: 1 } }, 'The cecum.', [{ text: 'The', start: 0, end: 0.2 }])].join('')
    .match(/<(input|textarea)\b[^>]*>/g).filter(tag => !/type="checkbox"/.test(tag));
  assert.ok(boxes.length >= 7);
  for (const tag of boxes) assert.match(tag, /autocomplete="off" spellcheck="false"/, tag);
});

test('the Signed line and every list time are the server\'s text, in a browser whose zone is UTC', () => {
  assert.equal(new Date('2027-01-15T05:30:00Z').getHours(), 5, 'this process runs in UTC');
  const encounter = '7d1c2b3a-4e5f-4a6b-8c7d-9e0f1a2b3c4d';
  const detail = { id: DICTATION_ID, state: 'signed', coded_document: encounter, times: { started: '14 Jan 2027, 9:02 PM PST',
    signed: 'Signed 14 Jan 2027, 9:30 PM PST', deletion: 'The recording is deleted on 13 Feb 2027' } };  // lane A's detail
  const html = D.signedView(detail);
  assert.match(html, /<h1 id="signedTitle">Signed 14 Jan 2027, 9:30 PM PST<\/h1>/);
  assert.match(html, /The recording is deleted on 13 Feb 2027\./);
  assert.match(html, new RegExp(`href="/#doc/${encounter}">Sent for coding: open in CPT Studio<`));
  assert.doesNotMatch(html, /15 Jan|5:30|UTC|\+00:00|2027-01-15/);
  assert.match(html, new RegExp(`href="/api/dictations/${DICTATION_ID}/files/pdf">Download PDF<`));
  const list = D.listView({ dictations: [
    { id: DICTATION_ID, state: 'review', failure_kind: '', template: { id: 'gi.colonoscopy', version: 1 },
      times: { started: '14 Jan 2027, 9:30 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' } },
  ] });  // lane A's row (types.list_row)
  assert.match(list, /<span class="row-time">14 Jan 2027, 9:30 PM PST<\/span>/);
  assert.match(list, /<span class="row-note">Deleted on 13 Feb if not signed<\/span>/);
  assert.doesNotMatch(list, /15 Jan|5:30 AM|UTC/);
  assert.doesNotMatch(SOURCE, /toLocale|Intl\.|getHours|getTimezoneOffset|toISOString|new Date\(|formatTimestamp/, 'the page formats no time of its own');
});

test('server text is escaped wherever it is drawn', () => {
  const evil = '<img src=x onerror=alert(1)>"\'`&';
  const review = REVIEW();
  review.lines[7].text = evil;
  review.lines[7].sentences[0].id = evil;
  review.transcript[0].words[0].text = evil;
  review.not_in_note[0].words = evil;
  review.items[0].label = evil;
  const html = [D.noteView(SHELL, { id: DICTATION_ID, review }, D.page),
    D.listView({ dictations: [{ id: DICTATION_ID, template: { id: evil, version: 1 }, times: { started: evil, deletion: evil }, state: 'review' }] },
      { templates: [{ id: evil, version: 1, title: evil }] }),
    D.signedView({ id: DICTATION_ID, times: { signed: evil, deletion: evil }, coded_document: evil }),
    D.refusalView({ template: { id: evil, version: 1 } }, { templates: [{ id: evil, version: 1, title: evil }] }),
    D.wordsView({ template: { id: evil }, times: { started: evil } }, evil, [{ text: evil, start: 0, end: 1 }], { templates: [{ id: evil, version: 1, title: evil }] }),
    D.statusView({ template: { id: evil } }, evil, { templates: [{ id: evil, version: 1, title: evil }] })].join('');
  assert.doesNotMatch(html, /<img|onerror=alert\(1\)>"/);
  assert.ok(html.includes('&lt;img src=x onerror=alert(1)&gt;&quot;&#x27;&#x60;&amp;'));
});

test('a stale build is told to reload, the gate\'s own 404 ends the page, and an act\'s empty answer reads as done', async () => {
  reset();
  respond = () => ({ status: 409, body: { error: 'CPT Studio was updated. Reload this page to continue.', error_code: 'client_outdated' } });
  await assert.rejects(D.api('/api/dictations'), error => error.status === 409);
  assert.equal(D.page.outdated, true);
  reset();
  const { recorder } = await armed();
  D.page.recorder = recorder;
  respond = () => ({ status: 404, html: true });
  await assert.rejects(D.api('/api/dictations'), error => error.status === 404);
  assert.ok(media.tracks.every(track => track.readyState === 'ended'), 'Dictation switched off for this account: an end');
  reset();
  respond = () => ({ status: 200, html: true });
  assert.deepEqual(await D.api(`/api/dictations/${DICTATION_ID}/discard`, { method: 'POST', json: {} }), {});
  await assert.rejects(D.api('/api/dictations'), /cannot read/);
});

test('the microphone is asked for one channel with every browser processing off, and its id stays in the page', async () => {
  reset();
  const { recorder } = await armed();
  assert.deepEqual(media.asked, { audio: { channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false }, video: false });
  assert.deepEqual(recorder.settings, { sampleRate: 48000, channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false });
  assert.equal(FakeContext.made[0].module, SHELL.workletUrl);
  assert.equal(FakeNode.made[0].options.processorOptions.prerollSamples, PREROLL);
  assert.equal(FakeNode.made[0].options.processorOptions.postrollSamples, POSTROLL);
  assert.equal(FakeNode.made[0].options.processorOptions.capSamples, 14400000);
});

test('a dictation that already holds audio waits for a whole ring before its first press', async () => {
  reset();
  const { recorder, node } = await armed({ startOffset: 240000, nextIndex: 2 });
  assert.equal(recorder.ready, false);
  assert.equal(recorder.press(), false, 'no press before the ring is whole');
  node.feed(tone(48000, 0.39));
  assert.equal(recorder.ready, false);
  node.feed(tone(48000, 0.05));
  assert.equal(recorder.ready, true);
  assert.equal(recorder.press(), true);
  node.feed(tone(48000, 0.5));
  recorder.release();
  node.feed(tone(48000, 0.4));
  assert.equal(recorder.takes[0].preroll, PREROLL, 'a resumed dictation\'s first take has a whole pre-roll: an edge, never a seam');
  assert.equal(recorder.takes[0].first, 240000);
});

test('the worklet\'s recorder refuses a bad setting and stops at the cap inside a pre-roll', () => {
  assert.throws(() => new W.TakeRecorder({ prerollSamples: -1, postrollSamples: 0, capSamples: 10 }), RangeError);
  assert.throws(() => new W.Resampler(1000), RangeError);
  const recorder = new W.TakeRecorder({ prerollSamples: 100, postrollSamples: 50, capSamples: 1030, startOffset: 1000 });
  recorder.push(Int16Array.from({ length: 200 }, (_, i) => i + 1));
  recorder.press(0);
  const out = recorder.drain(0);
  assert.equal(out.audio.length, 30, 'the pre-roll stops at the cap');
  assert.deepEqual([...out.audio], Array.from({ length: 30 }, (_, i) => 171 + i), 'the most recent samples of the ring');
  assert.equal(recorder.state, 'stopped');
  assert.ok(out.events.some(event => event.type === 'stopped' && event.reason === 'cap'));
  assert.ok(allZero(recorder.ring), 'the ring is zeroed when the recorder stops');
});

test('each file is within its gate by node\'s gzip at level 9, read from the record the Django gate reads', () => {
  const record = JSON.parse(fs.readFileSync(path.join(ROOT, 'tests', 'frontend', 'dictation-weight.json'), 'utf8'));
  assert.deepEqual(Object.keys(record.files).sort(), ['dictation-worklet.js', 'dictation.css', 'dictation.js']);
  for (const [name, item] of Object.entries(record.files)) {
    const data = fs.readFileSync(path.join(STATIC, name));
    assert.ok(zlib.gzipSync(data, { level: 9 }).length <= item.gate.node_gzip9, `${name}: over its gate`);
    assert.ok(data.length <= item.gate.raw, `${name}: over its raw gate`);
  }
});

// --- release 4's look (the join of 2026-12-02) ---------------------------------------------------------------------------
test("release 4's look: the theme chosen in CPT Studio (app.js's cookie) is the page's at load, and is only read", () => {
  const named = /const THEME_COOKIE = '([^']+)';/.exec(fs.readFileSync(path.join(ROOT, 'studio', 'static', 'studio', 'app.js'), 'utf8'));
  assert.ok(named, "app.js names its theme cookie");
  assert.equal(D.THEME_COOKIE, named[1], 'the cookie app.js writes');
  for (const [cookie, wanted] of [['cpt_theme=dark', 'dark'], ['cptstudio_csrf=synthetic; cpt_theme=light', 'light'],
    ['cpt_theme=blue', undefined], ['', undefined], ['another_theme=dark', undefined]]) {
    const root = { dataset: {} };
    const page = { cookie, documentElement: root };
    D.startTheme(page);
    assert.equal(root.dataset.theme, wanted, cookie);
    assert.equal(page.cookie, cookie, 'no cookie is written');
  }
  assert.doesNotThrow(() => D.startTheme(null));
  assert.doesNotThrow(() => D.startTheme({ cookie: 'cpt_theme=dark' }));
  assert.match(SOURCE, /function boot\(\) \{\n  const doc = env\.document\(\);\n  if \(!doc\) return;\n  startTheme\(doc\);\n/,
    'boot reads it before anything is drawn');
});

// --- a small document: elements by selector, the boxes for the wipe -------------------------------------------------------
function element(props = {}) {
  return { value: '', checked: false, type: 'text', tagName: 'INPUT', innerHTML: '', hidden: false, disabled: false, submitted: 0,
    ...props, setAttribute(name, value) { this[name] = value; }, submit() { this.submitted += 1; }, addEventListener() {} };
}
// A document whose #main is the page's own drawing (tests/frontend/mini_dom.cjs over what the page last drew there), so
// the page reads back exactly what it drew: its Sign hashes the drawn lines, never the payload's (ID-1, PAGE-2).
function liveDocument(extra = {}) {
  const { dom } = require(path.join(__dirname, 'mini_dom.cjs'));
  let root = dom('');
  const state = { error: {} };
  const main = { html: '', set innerHTML(html) { this.html = String(html); root = dom(this.html); }, get innerHTML() { return this.html; } };
  const wrap = el => (el ? {
    get textContent() { return el.text; }, set textContent(value) { state.error[el.attrs.id || ''] = String(value); },
    get disabled() { return el.attr('disabled') !== null; }, set disabled(value) { if (value) el.attrs.disabled = ''; else delete el.attrs.disabled; },
    get hidden() { return el.attr('hidden') !== null; }, set hidden(value) { if (value) el.attrs.hidden = ''; else delete el.attrs.hidden; },
    // a textarea's value is its drawn content, as in a browser (repair 4: R4B-PG-7 reads what a box holds before a redraw)
    value: el.attrs.value || (el.tag === 'textarea' ? el.text : ''), focus() {}, setAttribute(name, value) { el.attrs[name] = String(value); },
    // an element's own scoped query, as a browser's (release 4.5, D958: the page reads a cell's drawn bold run back)
    querySelector(selector) { try { return wrap(el.one(selector)); } catch { return null; } },
  } : null);
  // the page's own selectors scoped to #main ('#main button, #main textarea') read the drawing, which is #main's content
  // (repair 3: they matched nothing here before, so the page's read-only drawing was never seen by a test)
  // (mini_dom reads one selector at a time: a list is read part by part, in its order)
  const one = part => { try { return root.all(part.trim().replace(/^#main\s+/, '')); } catch { return []; } };
  const find = selector => selector.split(',').flatMap(one);
  const doc_ = { hidden: false, cookie: '', body: { dataset: {} }, addEventListener() {},
    querySelector: selector => (selector === '#main' ? main : extra[selector] || wrap(find(selector)[0])),
    querySelectorAll: selector => [...find(selector).map(wrap), ...Object.entries(extra).filter(([key]) => key === selector).map(([, el]) => el)] };
  return { doc: doc_, main, find, state };
}

function documentWith(elements) {
  return { hidden: false, cookie: '', body: { dataset: {} }, addEventListener() {},
    querySelector: selector => elements[selector] || null,
    querySelectorAll: selector => (selector === 'input, textarea'
      ? Object.values(elements).filter(el => el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') : []) };
}

test('the wipe clears what was typed and keeps the sign-out form\'s own CSRF value, so the idle end signs out', () => {
  reset();
  const form = element({ tagName: 'FORM' });
  const csrf = element({ type: 'hidden', value: 'synthetic-csrf-value' });
  const patient = element({ value: 'ZZPATIENTZZ Synthetic' });
  const box = element({ type: 'checkbox', checked: true });
  const note = element({ tagName: 'TEXTAREA', value: 'a fix typed and not sent' });
  doc = documentWith({ '#signoutForm': form, csrf, '#typed-patient': patient, '#attest': box, '#fixText': note });
  D.signOutIdle('idle');
  assert.equal(patient.value, '');
  assert.equal(note.value, '');
  assert.equal(box.checked, false);
  assert.equal(csrf.value, 'synthetic-csrf-value', 'the form the idle end submits keeps its CSRF value');
  assert.equal(form.submitted, 1);
  assert.equal(form.action, '/logout/?reason=idle');
});

test('after the session cap\'s warning the microphone is not armed again', async () => {
  reset();
  dictateScreen({ detail: { id: DICTATION_ID, state: 'recording', segments: [], template: { id: 'gi.colonoscopy', version: 1 } } });
  D.idle.idleEnd = clock.wall + 900000;
  D.idle.capEnd = clock.wall + 60000;  // the cap comes first, inside its warning
  D.idle.warningMs = 120000;
  assert.equal(D.canArm(), false);
  await D.maybeArm();
  assert.equal(FakeNode.made.length, 0, 'no microphone inside the cap\'s warning');
  D.idle.capEnd = clock.wall + 3600000;  // the control: an hour from the cap, it arms
  assert.equal(D.canArm(), true);
  await D.maybeArm();
  assert.equal(FakeNode.made.length, 1);
  D.endAll('test');
});

test('a press needs the template, the box and a name; unticking the box releases the microphone', async () => {
  reset();
  const box = element({ id: 'attest', type: 'checkbox', checked: true });
  doc = documentWith({ '#attest': box });
  dictateScreen();
  D.page.chosen = 'gi.colonoscopy';
  await D.maybeArm();
  const recorder = D.page.recorder;
  assert.ok(recorder && recorder.armed, 'armed once all three hold');
  D.page.chosen = '';
  D.talkDown();
  assert.equal(recorder.held, false, 'no template: no press, so no take without one');
  D.page.chosen = 'gi.colonoscopy';
  box.checked = false;
  D.onChange({ target: box });
  assert.equal(D.page.recorder, null);
  assert.ok(media.tracks.every(track => track.readyState === 'ended'), 'the microphone is released when the box is unticked');
});

test('saving the name to print redraws its own holder and leaves the typed boxes alone', async () => {
  reset();
  const name = element({ value: '  Dr   New\u00a0Name ' });
  const holder = element({ tagName: 'DIV', innerHTML: 'the field' });
  const main = element({ tagName: 'MAIN', innerHTML: 'the Dictate screen, typed boxes and all' });
  doc = documentWith({ '#printName': name, '#signerHolder': holder, '#main': main });
  D.page.screen = 'dictate';
  await D.saveName();
  const sent = requests.find(request => request.url === '/api/dictation-print-name');
  assert.deepEqual(JSON.parse(sent.body), { name: 'Dr New Name' });
  assert.match(holder.innerHTML, /Signed as <strong id="signerName">Dr New Name<\/strong>/);
  assert.equal(main.innerHTML, 'the Dictate screen, typed boxes and all');
  assert.equal(name.value, '', 'the name box is emptied once saved');
});

test('after an end the worklet\'s last message is zeroed when it arrives', async () => {
  reset();
  const { recorder, node } = await armed();
  recorder.press();
  node.feed(tone(48000, 0.5));
  recorder.end('discard');
  const late = Int16Array.from([501, -502, 503]);
  node.port.onmessage({ data: { audio: late, events: [] } });
  assert.ok(allZero(late));
});

test('a worklet that cannot load is said in the page\'s words, and the microphone is released', async () => {
  reset();
  FakeContext.failModule = true;
  const recorder = new D.Recorder({ dictationId: DICTATION_ID, prerollMs: 400, postrollMs: 300, workletUrl: SHELL.workletUrl });
  await assert.rejects(recorder.arm(), error => error.message === D.CANNOT_RECORD_TEXT);
  assert.ok(media.tracks.length === 1 && media.tracks[0].readyState === 'ended');
});

test('a segment the server refuses stops the recording and releases the microphone, saying why', async () => {
  reset();
  respond = (url) => (/\/segments$/.test(url) ? { status: 409, body: { error: 'This dictation is being recorded in another tab.' } }
    : { status: 200, body: {} });
  const { recorder, node } = await armed();
  recorder.press();
  node.feed(tone(48000, 16));
  await settle(12);
  assert.equal(uploads().length, 1, 'a refusal is not sent again');
  assert.equal(recorder.failed.message, 'This dictation is being recorded in another tab.');
  assert.equal(recorder.stopped, 'refused');
  assert.ok(media.tracks.every(track => track.readyState === 'ended'), 'the microphone is released');
  assert.equal(recorder.press(), false, 'nothing more is recorded');
});

// --- the page meets lane A on every screen (laneINT2's walk repair, WALK-REPAIR.md) -------------------------------------
const OTHER_ID = '6a5b4c3d-2e1f-4a0b-9c8d-7e6f5a4b3c2d';
const THIRD_ID = '1f2e3d4c-5b6a-4978-8a9b-0c1d2e3f4a5b';
const route = name => CONTRACT.routes.find(item => item.name === name);
// the body a route takes, by lane A's contract: no key it does not list, every key it lists that is not optional
function bodyProblems(name, body) {
  // lane B's B2 (A7): an Auto start's body is lane A's request_auto (it names no template); every other body its request
  const listed = (body.auto === true && route(name).request_auto || route(name).request).keys;
  const sent = Object.keys(body);
  return [...sent.filter(key => !(key in listed)).map(key => `${name}: ${key} is not lane A's`),
    ...Object.entries(listed).filter(([key, about]) => !/^optional/.test(about) && !sent.includes(key))
      .map(([key]) => `${name}: ${key} is missing`)];
}
const machineWord = (i, text, startMs, endMs) => ({ i, text, kind: 'word', char_start: null, char_end: null, start_ms: startMs,
  end_ms: endMs, logprob: -0.1 });  // lane W's stored word (dictation/speech/contract.py Word.stored())

test("the list draws lane A's rows: the note type's title from the page's templates, the server's started and deletion texts", () => {
  const html = D.listView({ dictations: [
    { id: DICTATION_ID, state: 'review', failure_kind: '', template: { id: 'gi.colonoscopy', version: 1 },
      times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' } },
    { id: OTHER_ID, state: 'signed', failure_kind: '', template: { id: 'gi.egd', version: 1 },
      times: { started: '13 Jan 2027, 8:00 AM PST', signed: 'Signed 13 Jan 2027, 8:40 AM PST',
        deletion: 'The recording is deleted on 12 Feb 2027' } },
    { id: THIRD_ID, state: 'failed', failure_kind: 'document', template: { id: 'gi.retired', version: 3 },
      times: { started: '12 Jan 2027, 7:00 AM PST', signed: null, deletion: 'Deleted on 11 Feb if not signed' } },
  ], more: false, print_name: { set: true, name: 'Dr Synthetic Signer', printable: true } }, SHELL);
  const rows = [...html.matchAll(/<button type="button" class="row" data-action="open" data-id="([^"]+)">(.*?)<\/button>/g)]
    .map(([, id, inner]) => [id, ...[...inner.matchAll(/<span class="row-[a-z]+">([^<]*)<\/span>/g)].map(match => match[1])]);
  assert.deepEqual(rows, [
    [DICTATION_ID, 'Colonoscopy', '14 Jan 2027, 9:02 PM PST', 'Note ready to review', 'Deleted on 13 Feb if not signed'],
    [THIRD_ID, 'Dictation', '12 Jan 2027, 7:00 AM PST', 'Needs your action', 'Deleted on 11 Feb if not signed'],
    [OTHER_ID, 'Upper endoscopy', '13 Jan 2027, 8:00 AM PST', 'Signed', 'The recording is deleted on 12 Feb 2027'],
  ]);
  assert.ok(html.indexOf(THIRD_ID) < html.indexOf('<h2>Signed</h2>') && html.indexOf(OTHER_ID) > html.indexOf('<h2>Signed</h2>'));
});

test("the words screen plays lane A's audio parts, taps a word at lane W's own times, and confirms with lane A's body", async () => {
  reset();
  const main = element({ tagName: 'MAIN' });
  const box = element({ tagName: 'TEXTAREA' });
  doc = documentWith({ '#main': main, '#fixText': box, '#words': element({ tagName: 'P' }) });
  const wav = new Uint8Array(44 + 3 * 32000);
  const parts = [wav.slice(0, 40044), wav.slice(40044)];
  const detail = { id: DICTATION_ID, state: 'transcribed', failure_kind: '', template: { id: 'gi.colonoscopy', version: 1 },
    times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' },
    segments: [{ index: 1, size: 96000 }], audio: { parts: 2, bytes: wav.length, ms: 3000 },
    transcript: { machine: { text: 'The secum was reached.', sha256: 'c'.repeat(64), segments: [], words: [
      machineWord(0, 'The', 100, 300), machineWord(1, 'secum', 1200, 1500), machineWord(2, 'was', null, null),
      machineWord(3, 'reached.', 1700, 2100)] }, doctor: null, machine_sha256: 'c'.repeat(64) }, review: null };
  respond = url => {
    const part = /audio\?part=(\d+)$/.exec(url);
    if (part) return { status: 200, bytes: parts[Number(part[1])], html: false };
    if (url.endsWith('/transcript')) return { status: 201, body: { id: DICTATION_ID, state: 'writing' } };
    return { status: 200, body: { ...detail, state: 'writing' } };
  };
  D.page.dictationId = DICTATION_ID;
  D.page.dictation = detail;
  D.page.plays = 7;  // another dictation's plays are never this one's
  D.showWords(detail);
  assert.match(main.innerHTML, /<p class="subtitle">Colonoscopy - 14 Jan 2027, 9:02 PM PST<\/p>/);
  assert.deepEqual(D.page.words.map(word => [word.text, word.start, word.end]),
    [['The', 0.1, 0.3], ['secum', 1.2, 1.5], ['was', null, null], ['reached.', 1.7, 2.1]], 'lane W\'s milliseconds, as seconds');
  assert.equal(D.page.player.parts, 2, 'the detail\'s audio.parts');
  box.value = 'The cecum was reached.';
  D.onClick({ target: { closest: () => ({ dataset: { action: 'hear', i: '3' } }) } });  // "reached." at 1.7 to 2.1 s
  await settle(12);
  assert.deepEqual(requests.map(request => request.url), [0, 1].map(part => `/api/dictations/${DICTATION_ID}/audio?part=${part}`));
  assert.deepEqual(FakeContext.made[0].played[0].map(value => Math.round(value * 1000) / 1000), [1.2, 1.4],
    'from half a second before the word to half a second after it');
  await D.confirmWords();
  const sent = requests.find(request => request.url.endsWith('/transcript'));
  const body = JSON.parse(sent.body);
  assert.deepEqual(bodyProblems('transcript', body), []);
  assert.deepEqual(body, { text: 'The cecum was reached.', machine_sha256: 'c'.repeat(64), plays: 1 });
  D.endAll('test');
});

test('a Discard refused on the Transcribing screen is shown there, a poll of the same step keeps it, and a paused loop is said', async () => {
  reset();
  const main = element({ tagName: 'MAIN' });
  const shown = element({ tagName: 'P', hidden: true });
  doc = documentWith({ '#main': main, '#statusError': shown, '#statusWords': element({ tagName: 'P', textContent: 'Transcribing' }) });
  const detail = { id: DICTATION_ID, state: 'transcribing', failure_kind: '', template: { id: 'gi.egd', version: 1 },
    times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' } };
  const refusal = 'Transcribing. You can discard it when this ends.';  // lane A's discard_while_sending
  assert.equal(CONTRACT.sentences.discard_while_sending, refusal);
  respond = url => (url.endsWith('/discard') ? { status: 409, body: { error: refusal } } : { status: 200, body: detail });
  await D.openDictation(DICTATION_ID);
  assert.equal(D.page.screen, 'status');
  assert.match(main.innerHTML, /<h1 id="statusTitle">Upper endoscopy<\/h1>/);
  assert.match(main.innerHTML, /<p class="form-error" id="statusError" role="alert" hidden><\/p>/);
  await D.discardDictation();
  assert.deepEqual([shown.hidden, shown.textContent], [false, refusal]);
  main.innerHTML = 'the screen as drawn, its refusal shown';
  await D.openDictation(DICTATION_ID, { poll: true });
  assert.equal(main.innerHTML, 'the screen as drawn, its refusal shown', 'the same step is not drawn again');
  // SPEC 3.4 (DICT-R-9): the dictation loop's beat is old (lane A's processing.responding false): the screen says so
  detail.processing = { job: { kind: 'transcribe', state: 'queued' }, speech_run: null, note_run: null, responding: false };
  await D.openDictation(DICTATION_ID, { poll: true });
  assert.match(main.innerHTML, /<p class="note" id="statusPaused">Waiting for the dictation service\. It continues when it is back; nothing is lost\.<\/p>/);
  for (const responding of [true, null]) {
    assert.doesNotMatch(D.statusView({ ...detail, processing: { ...detail.processing, responding } }, 'Transcribing'), /statusPaused/);
  }
  D.endAll('test');
});

test("a dictation reopened while recording resumes after lane A's stored segments, and Finish counts them", async () => {
  reset();
  const main = element({ tagName: 'MAIN' });
  doc = documentWith({ '#main': main });
  const detail = { id: DICTATION_ID, state: 'recording', failure_kind: '', template: { id: 'gi.egd', version: 1 },
    times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' },
    segments: [{ index: 1, size: 480000 }, { index: 2, size: 96000 }], audio: null,
    transcript: { machine: null, doctor: null }, review: null };
  respond = (url, init) => ((init.method || 'GET') === 'GET' ? { status: 200, body: detail } : { status: 200, body: {} });
  await D.openDictation(DICTATION_ID);
  await settle();
  assert.match(main.innerHTML, /<h1 id="dictateTitle">Upper endoscopy<\/h1>/);
  assert.match(main.innerHTML, /Each finding: the organ and where/, 'its own template\'s cues');
  const recorder = D.page.recorder;
  assert.deepEqual([recorder.segmenter.offset, recorder.segmenter.nextIndex, recorder.stored.segments, recorder.stored.bytes],
    [288000, 3, 2, 576000]);
  const node = FakeNode.made[0];
  node.feed(tone(48000, 0.45));  // a whole ring first
  recorder.press();
  node.feed(tone(48000, 1));
  recorder.release();
  node.feed(tone(48000, 0.5));
  await D.finishDictation();
  const [upload] = uploads();
  assert.equal(upload.headers['X-Dictation-Segment'], '3');
  assert.deepEqual(laneARefuses(upload), []);
  assert.equal(upload.headers['X-Dictation-Presses'], String(PREROLL), 'the press at segment 3\'s own offset');
  const finish = requests.find(request => request.url.endsWith('/finish'));
  assert.deepEqual(JSON.parse(finish.body), { segment_count: 3, byte_total: 576000 + upload.body.length });
  D.endAll('test');
});

test('the capture counts of the takes before a pause reach Finish with the rest (V1-D-24)', async () => {
  reset();
  doc = documentWith({ '#main': element({ tagName: 'MAIN' }) });
  dictateScreen({ detail: { id: DICTATION_ID, state: 'recording', template: { id: 'gi.colonoscopy', version: 1 }, segments: [] } });
  await D.maybeArm();
  const first = D.page.recorder;
  const before = FakeNode.made[0];
  before.feed(tone(48000, 0.6));
  first.press();
  before.feed(tone(48000, 2, { amp: 3 }).map(value => Math.max(-1, Math.min(1, value))));  // clipped
  first.release();
  before.feed(tone(48000, 0.4));
  assert.deepEqual(first.capture, { drift: 0, clipped: 1 });
  await D.pauseRecording('hidden');
  await settle();
  const second = D.page.recorder;
  assert.ok(second && second !== first, 'armed again for the same dictation');
  assert.deepEqual(second.capture, { drift: 0, clipped: 1 }, 'the counts so far go with it');
  const node = FakeNode.made[1];
  node.feed(tone(48000, 0.45));
  second.press();
  node.feed(tone(48000, 1));
  second.release();
  node.feed(tone(48000, 0.5));
  await D.finishDictation();
  const finish = requests.find(request => request.url.endsWith('/finish'));
  assert.equal(finish.headers['X-Dictation-Capture'], '0,1');
  assert.deepEqual(uploads().map(request => request.headers['X-Dictation-Segment']), ['1', '2']);
  D.endAll('test');
});

test("every request the page sends before Review has lane A's body and headers (its contract file)", async () => {
  reset();
  const name = element({ value: 'Dr Synthetic Signer' });
  doc = documentWith({ '#attest': element({ id: 'attest', type: 'checkbox', checked: true }), '#printName': name,
    '#signerHolder': element({ tagName: 'DIV' }), '#main': element({ tagName: 'MAIN' }) });
  respond = (url, init) => (url === '/api/dictations' && init.method === 'POST' ? { status: 201, body: { id: DICTATION_ID, state: 'recording' } }
    : { status: 200, body: {} });
  D.page.screen = 'dictate';
  await D.saveName();
  const { recorder, node } = await armed({ dictationId: '' });
  dictateScreen({ recorder });
  Object.assign(D.page, { chosen: 'gi.colonoscopy', printName: 'Dr Synthetic Signer' });
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, 2));
  D.talkUp();
  node.feed(tone(48000, 0.5));
  await settle();
  await D.finishDictation();
  await settle();
  const body = url => JSON.parse(requests.find(request => request.url === url && request.method === 'POST').body);
  assert.deepEqual(bodyProblems('print_name', body('/api/dictation-print-name')), []);
  const start = body('/api/dictations');
  assert.deepEqual(bodyProblems('start', start), []);
  assert.equal(start.synthetic_attestation, true, 'the ticked box, as lane A takes it');
  assert.deepEqual(Object.keys(start.typed).sort(), Object.keys(CONTRACT.types.typed.keys).sort());
  for (const upload of uploads()) {
    for (const header of route('segments').request.headers) {
      assert.match(upload.headers[header], new RegExp(CONTRACT.capture_headers[header].pattern), header);
    }
    assert.deepEqual(laneARefuses(upload), []);
  }
  const finish = requests.find(request => request.url.endsWith('/finish'));
  assert.deepEqual(bodyProblems('finish', JSON.parse(finish.body)), []);
  assert.match(finish.headers['X-Dictation-Capture'], new RegExp(CONTRACT.capture_headers['X-Dictation-Capture'].pattern));
  D.page.dictationId = DICTATION_ID;
  await D.discardDictation();
  assert.deepEqual(bodyProblems('discard', body(`/api/dictations/${DICTATION_ID}/discard`)), []);
  D.endAll('test');
});

// --- the review repair (laneINT2/REVIEW-REPAIR-1.md): each finding's failing-first test, ported from its lens ------------
const SECOND_ID = '1f2e3d4c-5b6a-4978-8a9b-0c1d2e3f4a5b';
const START_KEY = '7c9e6679-7425-40de-944b-e07fc1f90ae7';
const click = dataset => D.onClick({ target: { closest: () => ({ dataset }) } });
const SPACE = { code: 'Space', key: ' ', target: { tagName: 'BODY' }, preventDefault() {} };

function dialogElement() {
  return element({ tagName: 'DIALOG', open: false, showModal() { this.open = true; }, close() { this.open = false; } });
}

// A Dictate screen's document: its boxes by selector, as the page reads them (the probes' harness, PAGE-1/-3/-5).
function formDocument(patient = '', extra = {}) {
  const els = {
    '#main': element({ tagName: 'MAIN' }), '#attest': element({ id: 'attest', type: 'checkbox', checked: false }),
    '#template': element({ id: 'template', tagName: 'SELECT', value: '' }), '#talk': element({ tagName: 'BUTTON' }),
    '#clock': element({ tagName: 'SPAN' }), '#finishButton': element({ tagName: 'BUTTON' }),
    '#dictateError': element({ tagName: 'P', hidden: true }), '#status': element({ tagName: 'DIV' }),
    '#discardDialog': dialogElement(), '#discardText': element({ tagName: 'P' }),
    ...Object.fromEntries(D.TYPED_FIELDS.map(([key]) => [`[data-typed="${key}"]`, element({ value: key === 'patient' ? patient : '' })])),
    ...extra,
  };
  const all = part => {
    if (part === '[data-typed]') return Object.entries(els).filter(([key]) => key.startsWith('[data-typed')).map(([, el]) => el);
    if (part === 'input') return Object.values(els).filter(el => el.tagName === 'INPUT');
    if (part === 'textarea') return Object.values(els).filter(el => el.tagName === 'TEXTAREA');
    if (part === 'dialog') return Object.values(els).filter(el => el.tagName === 'DIALOG');
    return els[part] ? [els[part]] : [];
  };
  return { els, doc: { hidden: false, cookie: '', body: { dataset: {} }, addEventListener() {},
    querySelector: selector => els[selector] || null,
    querySelectorAll: selector => selector.split(',').map(part => part.trim()).flatMap(all) } };
}

async function chooseAndTick(els) {
  els['#template'].value = 'gi.colonoscopy';
  D.onChange({ target: els['#template'] });
  els['#attest'].checked = true;
  D.onChange({ target: els['#attest'] });
  await settle(12);
}

async function heldTake(node, seconds, freq = 440) {
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, seconds, { freq }));
  D.talkUp();
  node.feed(tone(48000, 0.5));
  await settle(12);
}

test('PAGE-1: a start that answers after its screen was left binds nothing, and the next screen records only for its own dictation', async () => {
  reset();
  let starts = 0;
  respond = (url, init) => {
    if (url === '/api/dictations' && init.method === 'POST') {
      starts += 1;
      return starts === 1 ? { hold: true } : { status: 201, body: { id: SECOND_ID, state: 'recording' } };
    }
    if (url === '/api/dictations') return { status: 200, body: { dictations: [] } };
    return { status: 200, body: {} };
  };
  const screen = formDocument('ZZPATIENTZZ Alpha');
  doc = screen.doc;
  hash.value = '#new';
  await D.route();
  await chooseAndTick(screen.els);
  await heldTake(FakeNode.made[FakeNode.made.length - 1], 2, 250);
  assert.equal(held.length, 1, "A's start is out and its answer slow");
  click({ action: 'discard' });  // Discard before A's answer (the dialog's own Discard, where the page asks first)
  await settle(12);
  if (screen.els['#discardDialog'].open) {
    click({ action: 'discard-go' });
    await settle(12);
  }
  hash.value = '#new';
  await D.route();
  for (const [key] of D.TYPED_FIELDS) screen.els[`[data-typed="${key}"]`].value = key === 'patient' ? 'ZZPATIENTZZ Bravo' : '';
  screen.els['#attest'].checked = false;
  await chooseAndTick(screen.els);
  const recorderB = D.page.recorder;
  assert.ok(recorderB && recorderB.armed, "B's microphone is armed");
  held.shift().release({ status: 201, body: { id: DICTATION_ID, state: 'recording' } });  // A's answer lands now
  await settle(20);
  assert.notEqual(D.page.dictationId, DICTATION_ID, "A's id never becomes the page's");
  assert.equal(recorderB.dictationId, '', "B's recorder is not bound to A");
  assert.ok(['#attest', '#template', '[data-typed="patient"]'].every(key => !screen.els[key].disabled), "B's form stays open");
  doc.hidden = true;  // the doctor looks at another window, and comes back
  D.onVisibility();
  await settle(20);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  const node = FakeNode.made[FakeNode.made.length - 1];
  await heldTake(node, 4, 650);
  const finishing = D.finishDictation();
  node.feed(tone(48000, 0.5));
  await finishing;
  await settle(20);
  const sent = requests.filter(request => request.url === '/api/dictations' && request.method === 'POST').map(request => JSON.parse(request.body));
  assert.deepEqual(sent.map(body => body.typed.patient), ['ZZPATIENTZZ Alpha', 'ZZPATIENTZZ Bravo'], "B's own start is sent");
  assert.ok(uploads().length > 0);
  for (const upload of uploads()) {
    assert.equal(upload.url, `/api/dictations/${SECOND_ID}/segments`, "B's take is uploaded to B alone");
    assert.equal(upload.headers['X-Dictation-Start'], sent[1].client_key, "each upload names B's own start key");
  }
  assert.ok(requests.some(request => request.url === `/api/dictations/${SECOND_ID}/finish`), 'Finish finishes B');
  assert.ok(requests.some(request => request.url === `/api/dictations/${DICTATION_ID}/discard`),
    'the dictation A\'s late start made is discarded (PAGE-5)');
  D.endAll('test');
});

test('PAGE-3: an act that answers after the doctor went on draws nothing, and letting go always ends a take', async () => {
  reset();
  const noteA = { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 },
    review: { draft: 3, revision: 1, lines: [reviewLine('title', 'Colonoscopy Report')], not_in_note: [{ id: '5:6', start: 5, end: 6,
      positions: [5], words: 'um', reason: 'filler', decision: '', choices: [{ choice: 'leave_out', label: 'Leave it out' }], offers: [] }],
    used_and_set_aside: [], items: [], fit: { misfit: false }, open_count: 1, sign_box: {} } };
  const recordingB = { id: SECOND_ID, client_key: START_KEY, state: 'recording', template: { id: 'gi.egd', version: 1 },
    segments: [{ index: 1, size: 96000 }], audio: null, transcript: { machine: null, doctor: null }, review: null };
  respond = (url, init) => {
    if (url.endsWith('/note')) return { hold: true };  // A's act: slow
    if (init.method !== 'POST' && url.endsWith(DICTATION_ID)) return { status: 200, body: noteA };
    if (init.method !== 'POST' && url.endsWith(SECOND_ID)) return { status: 200, body: recordingB };
    if (init.method !== 'POST') return { status: 200, body: { dictations: [] } };
    return { status: 200, body: {} };
  };
  doc = formDocument('').doc;
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  click({ action: 'decide', entry: '5:6', choice: 'leave_out' });
  await settle(12);
  assert.equal(held.length, 1, "A's act is out and its answer slow");
  hash.value = '';
  await D.route();
  hash.value = `#d/${SECOND_ID}`;
  await D.route();
  await settle(12);
  const recorderB = D.page.recorder;
  assert.ok(recorderB && recorderB.armed, "B's Dictate screen arms its own microphone");
  const node = FakeNode.made[FakeNode.made.length - 1];
  node.feed(tone(48000, 0.5));
  D.onKeyDown(SPACE);
  node.feed(tone(48000, 1, { freq: 500 }));
  assert.equal(recorderB.held, true);
  held.shift().release({ status: 200, body: {} });  // A's act answers now
  await settle(20);
  assert.equal(D.page.screen, 'dictate', "B's screen stays: A's late answer draws nothing");
  assert.equal(D.page.dictationId, SECOND_ID);
  D.onKeyUp(SPACE);
  assert.equal(recorderB.held, false, 'letting go of Space ends the take');
  for (let second = 0; second < 31; second++) node.feed(tone(48000, 1, { freq: 500 }));
  await settle(20);
  assert.equal(uploads().length, 0, 'nothing more was recorded after the release');
  // and the release counts on any screen: a take held while the doctor leaves for the list ends there too
  D.onKeyDown(SPACE);
  hash.value = '';
  await D.route();
  await settle(20);
  assert.equal([D.page.recorder, ...D.page.pauses].filter(recorder => recorder && recorder.held).length, 0);
  D.endAll('test');
});

test('ID-1, PAGE-2: Sign is off while a change is open or in flight, and it signs only the lines drawn on the screen', async () => {
  reset();
  const review = resolved(REVIEW());
  const detail = { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review };
  Object.assign(D.page, { dictation: detail, dictationId: DICTATION_ID, screen: 'note' });
  respond = (url, init) => (url.endsWith('/note') ? { hold: true } : init.method === 'POST' ? { status: 200, body: {} }
    : { status: 200, body: detail });
  const dialog = dialogElement();
  const screen = liveDocument({ '#signDialog': dialog, '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  await D.openDictation(DICTATION_ID);
  const signOff = () => screen.find('#signButton')[0].attr('disabled') !== null;
  assert.equal(signOff(), false, 'signable, nothing open: Sign is on');
  click({ action: 'edit-sentence', sentence: 's2' });  // the doctor opens a change and types, and does not save
  await settle();
  const drawn = screen.find('#noteLines .line-text').map(el => el.text);
  assert.ok(!drawn.includes(review.lines[7].text), 'the line under the open box is not drawn');
  assert.equal(signOff(), true, 'Sign is off while the box is open');
  click({ action: 'sign' });
  click({ action: 'sign-go' });
  await settle();
  assert.equal(dialog.open, false, 'the Sign box does not open');
  assert.equal(requests.filter(request => request.url.endsWith('/sign')).length, 0, 'nothing is signed');
  D.page.editing = null;  // the page's own flag forced: a note whose drawn lines are not every line is still never signed
  await D.signGo();
  assert.equal(requests.filter(request => request.url.endsWith('/sign')).length, 0, 'a line not drawn is never signed');
  // a saved change still in flight: Sign waits for its answer and the redraw
  await D.openDictation(DICTATION_ID);
  assert.equal(signOff(), false);
  D.noteAct({ op: 'delete', sentence: 's1' });  // Save pressed: its answer is slow
  await settle();
  assert.equal(D.page.acting, 1);
  assert.equal(signOff(), true, 'Sign is off while an act is in flight');
  await D.signGo();
  assert.equal(requests.filter(request => request.url.endsWith('/sign')).length, 0);
  for (const pending of held.splice(0)) pending.release({ status: 200, body: {} });
  await settle(20);
  assert.equal(D.page.acting, 0);
  D.endAll('test');
});

test('PAGE-4: a pause still sending is never joined by a second recorder for its dictation; the next one follows it', async () => {
  reset();
  respond = url => (/\/segments$/.test(url) && uploads().length === 1 ? { hold: true } : { status: 200, body: {} });
  doc = fakeDocument();
  dictateScreen({ detail: { id: DICTATION_ID, client_key: START_KEY, state: 'recording', template: { id: 'gi.colonoscopy', version: 1 }, segments: [] } });
  await D.maybeArm();
  const first = D.page.recorder;
  await heldTake(FakeNode.made[0], 8, 300);
  doc.hidden = true;  // the pause seals segment 1 and sends it; the upload is slow
  D.onVisibility();
  await settle(12);
  doc.hidden = false;
  D.onVisibility();
  await settle(12);
  assert.equal(FakeNode.made.length, 1, 'no second recorder while the first one\'s pause still sends');
  held.shift().release({ status: 201, body: {} });
  await settle(30);
  const second = D.page.recorder;
  assert.ok(second && second !== first && second.armed, 'armed once the pause has sent');
  assert.equal(second.segmenter.nextIndex, 2, 'the next segment follows the one stored');
  assert.equal(second.segmenter.offset, first.stored.bytes / 2);
  await heldTake(FakeNode.made[1], 3, 700);
  const finishing = D.finishDictation();
  FakeNode.made[1].feed(tone(48000, 0.5));
  await finishing;
  await settle(20);
  assert.deepEqual(uploads().map(request => request.headers['X-Dictation-Segment']), ['1', '2']);
  assert.ok(uploads().every(request => request.headers['X-Dictation-Start'] === START_KEY));
  const finish = requests.find(request => request.url.endsWith('/finish'));
  assert.equal(JSON.parse(finish.body).segment_count, 2);
  assert.equal(finish.headers['X-Dictation-Start'], START_KEY);
  D.endAll('test');
});

test('PAGE-5: a Discard made before the start answered discards the dictation that start made, answered or lost', async () => {
  for (const lost of [false, true]) {
    reset();
    let starts = 0;
    respond = (url, init) => {
      if (url === '/api/dictations' && init.method === 'POST') {
        starts += 1;
        return starts === 1 ? { hold: true } : { status: 200, body: { id: DICTATION_ID, state: 'recording' } };
      }
      return { status: 200, body: url === '/api/dictations' ? { dictations: [] } : {} };
    };
    const screen = formDocument('ZZPATIENTZZ Discarded');
    doc = screen.doc;
    hash.value = '#new';
    await D.route();
    await chooseAndTick(screen.els);
    await heldTake(FakeNode.made[0], 1.5);
    click({ action: 'discard' });
    await settle(12);
    if (screen.els['#discardDialog'].open) {
      click({ action: 'discard-go' });
      await settle(12);
    }
    assert.equal(requests.filter(request => /\/discard$/.test(request.url)).length, 0, 'no id yet: nothing to name');
    held.shift().release(lost ? 'offline' : { status: 201, body: { id: DICTATION_ID, state: 'recording' } });
    await settle(30);
    timers.advance(20000);
    await settle(30);
    assert.ok(requests.some(request => request.url === `/api/dictations/${DICTATION_ID}/discard`),
      `${lost ? 'its answer lost' : 'its answer late'}: the started dictation is discarded`);
    assert.notEqual(D.page.dictationId, DICTATION_ID);
    assert.equal(uploads().length, 0, 'none of the discarded take is sent');
    D.endAll('test');
  }
});

test('PAGE-8: Discard asks first; only the dialog\'s own Discard deletes, and Keep it sends nothing', async () => {
  reset();
  const review = resolved(REVIEW());
  const detail = { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review };
  Object.assign(D.page, { dictation: detail, dictationId: DICTATION_ID, screen: 'note' });
  respond = (url, init) => (init.method === 'POST' ? { status: 200, body: {} }
    : url.endsWith(DICTATION_ID) ? { status: 200, body: detail } : { status: 200, body: { dictations: [] } });
  const dialog = dialogElement();
  doc = liveDocument({ '#discardDialog': dialog, '#discardText': element({ tagName: 'P' }) }).doc;
  await D.openDictation(DICTATION_ID);
  click({ action: 'discard' });
  await settle();
  assert.equal(dialog.open, true, 'one click asks first');
  assert.equal(requests.filter(request => /\/discard$/.test(request.url)).length, 0, 'one click sends nothing');
  click({ action: 'discard-cancel' });
  await settle();
  assert.equal(dialog.open, false);
  assert.equal(requests.filter(request => /\/discard$/.test(request.url)).length, 0, 'Keep it sends nothing');
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle();
  assert.deepEqual(requests.filter(request => /\/discard$/.test(request.url)).map(request => request.url),
    [`/api/dictations/${DICTATION_ID}/discard`]);
  D.endAll('test');
});

test('FAIL-2: a segment that cannot be sent stops the recording, says so, asks before the page is left, and goes on once sent', async () => {
  reset();
  let offline = true;
  respond = url => (/\/segments$/.test(url) && offline ? 'offline' : { status: 200, body: {} });
  const screen = formDocument('');
  doc = screen.doc;
  dictateScreen({ detail: { id: DICTATION_ID, client_key: START_KEY, state: 'recording', template: { id: 'gi.colonoscopy', version: 1 }, segments: [] } });
  await D.maybeArm();
  const recorder = D.page.recorder;
  const node = FakeNode.made[0];
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, 20));  // 20 s held: segment 1 is sealed at 15 s and its upload fails
  await settle(20);
  assert.ok(recorder.stopped, 'the recording stopped when its segment could not be sent');
  assert.equal(recorder.held, false);
  assert.equal(screen.els['#dictateError'].textContent, D.UNSENT_TEXT, 'the doctor is told');
  const unload = { preventDefault() { this.prevented = true; } };
  assert.equal(D.onBeforeUnload(unload), '', 'leaving asks first while audio waits here');
  assert.equal(unload.prevented, true);
  const waiting = recorder.queue.length;
  assert.ok(waiting >= 1 && waiting <= 2, `what waits here is bounded: ${waiting}`);
  node.feed(tone(48000, 30));  // nothing more is recorded while it waits
  await settle(20);
  assert.equal(recorder.queue.length, waiting);
  offline = false;  // the connection is back: the retries send it, and the microphone is armed again
  const before = uploads().length;
  timers.advance(70000);
  await settle(40);
  assert.equal(uploads().length - before, waiting, 'what waited is sent once the connection is back');
  assert.equal(recorder.stored.segments, waiting);
  assert.equal(screen.els['#dictateError'].textContent, D.SENT_AGAIN_TEXT);
  assert.ok(D.page.recorder && D.page.recorder !== recorder, 'armed again from what was stored');
  assert.equal(D.onBeforeUnload({ preventDefault() {} }), undefined, 'nothing waits: leaving asks nothing');
  D.endAll('test');
});

test('PAGE-6: a recording that ran out of pieces before 15:00 says so, never "stopped at 15:00"', async () => {
  reset();
  const screen = formDocument('');
  doc = screen.doc;
  const { recorder, node } = await armed({ startOffset: 59 * 16000, nextIndex: 60 });
  dictateScreen({ recorder });
  node.feed(tone(48000, 0.5));  // a dictation that already holds audio waits for a whole ring before its first press
  assert.equal(recorder.press(), true);
  node.feedOutput(new Int16Array(SEGMENT_SAMPLES_FOR_TEST() + 1600).fill(900));
  await settle(20);
  assert.equal(recorder.stopped, 'full');
  assert.equal(screen.els['#dictateError'].textContent, D.FULL_TEXT);
  assert.doesNotMatch(D.FULL_TEXT, /15:00/);
  D.endAll('test');
});
function SEGMENT_SAMPLES_FOR_TEST() { return D.SEGMENT_SAMPLES; }

test('PAGE-7, FAIL-5: a failed dictation says why in its kind\'s own words and offers Try again only where it can work', () => {
  const failed = (kind, doctor = null) => D.refusalView({ id: DICTATION_ID, template: { id: 'gi.colonoscopy', version: 1 },
    state: 'failed', failure_kind: kind, transcript: { machine: null, doctor } });
  assert.match(failed('busy'), /Transcription is busy\. Try again in a few minutes\./);
  assert.match(failed('busy'), /data-action="transcribe-again">Try again</);
  assert.match(failed('failed'), /data-action="transcribe-again"/);
  assert.match(failed('hold'), /Transcription is paused on this installation\. Try again later\./);
  assert.doesNotMatch(failed('ceiling'), /transcribe-again/);
  assert.match(failed('ceiling'), /This dictation reached its spending limit\./);
  const note = kind => failed(kind, { text: 'w' });
  assert.match(note('ceiling'), /This dictation has reached its limit\./);
  assert.match(note('hold'), /Writing the note is paused on this installation\./);
  assert.match(note('too_long'), /The note could not be finished\. Try again\./);
  assert.match(note('declined'), /The note could not be written from this dictation\. Try again, or discard it\./);
  assert.match(note('busy'), /data-action="try-again">Try again</);
});

test('FAIL-5: Try again of a failed transcription sends lane A\'s transcribe-again act', async () => {
  reset();
  const detail = { id: DICTATION_ID, state: 'failed', failure_kind: 'busy', template: { id: 'gi.colonoscopy', version: 1 },
    transcript: { machine: null, doctor: null } };
  Object.assign(D.page, { dictation: detail, dictationId: DICTATION_ID, screen: 'failed' });
  respond = (url, init) => (init.method === 'POST' ? { status: 200, body: { id: DICTATION_ID, state: 'transcribing', job: 2 } }
    : { status: 200, body: { ...detail, state: 'transcribing' } });
  click({ action: 'transcribe-again' });
  await settle();
  const sent = requests.find(request => request.method === 'POST');
  assert.ok(sent, 'Try again sends an act');
  assert.equal(sent.url, `/api/dictations/${DICTATION_ID}/transcribe-again`);
  assert.deepEqual(JSON.parse(sent.body), {});
});

test('FID-1: an item whose sentence says Write it again offers it, and an unlocated sentence\'s Type it opens its box', async () => {
  const empty = { id: 'empty_note', kind: 'empty_note', label: 'Nothing in this note would print, so it cannot be signed. Write it again, or discard it.',
    detail: '', decided: '', sentence: '', sentences: [], choices: [] };
  const html = D.noteView(SHELL, { id: DICTATION_ID, template: { id: 'gi.colonoscopy', version: 1 },
    review: { ...resolved(REVIEW(), 1), items: [empty] } }, D.page);
  assert.match(html, /data-action="write-again" data-template="gi\.colonoscopy">Write it again as Colonoscopy</);
  assert.match(html, /data-action="write-again" data-template="gi\.egd">Write it again as Upper endoscopy</);
});

test('FID-2: the facts the writer judged from the doctor\'s words are listed with those words and his own answers', async () => {
  reset();
  const review = resolved(REVIEW());
  review.facts = [{ id: 'fact:lesion_action:i1', fact: 'lesion_action', item: 'i1', label: 'Action and tool',
    question: 'Left alone, sampled or removed, and with which tool?', state: 'resolved', reason: 'dictated', words: 'sessile polyp',
    missing: '', choices: ['typed', 'not_done', 'not_applicable'], elsewhere_choice: '', elsewhere_line: '' },
  { id: 'fact:bowel_prep:', fact: 'bowel_prep', item: '', label: 'Preparation', question: 'Bowel preparation?', state: 'open',
    reason: 'not_dictated', words: '', missing: '', choices: ['typed'], elsewhere_choice: '', elsewhere_line: '' }];
  const html = D.noteView(SHELL, { id: DICTATION_ID, template: { id: 'gi.colonoscopy', version: 1 }, review }, D.page);
  assert.match(html, /Left alone, sampled or removed, and with which tool\?/);
  assert.match(html, /In your dictation: “sessile polyp”/);
  assert.doesNotMatch(html, /Bowel preparation\?/, 'an open fact is a must-act item, not listed here');
  Object.assign(D.page, { dictation: { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review },
    dictationId: DICTATION_ID, screen: 'note' });
  respond = () => ({ status: 200, body: {} });
  click({ action: 'answer-fact', fact: 'fact:lesion_action:i1', choice: 'not_done' });
  await settle();
  const sent = requests.find(request => request.url.endsWith('/note'));
  assert.deepEqual(JSON.parse(sent.body), { draft: 7, revision: 4, op: { op: 'fact', fact: 'lesion_action', item: 'i1', answer: 'not_done' } });
});

test('FID-3: a self-correction shows the kept words beside the words set aside, each with its own play', () => {
  const html = D.notInNoteView(REVIEW());
  const entry = html.slice(html.indexOf('id="entry-20:21"'), html.indexOf('id="entry-30:33"'));
  assert.match(entry, /Kept: “fourteen”/);
  assert.match(entry, /Set aside: “fourteen”/);
  assert.match(entry, /data-action="play-kept" data-entry="20:21">Play</);
  const kept = D.reviewEntries(REVIEW()).find(item => item.id === '20:21');
  assert.deepEqual(kept.kept, [19]);
});

test('FAIL-1: a note signed while its practice\'s uploads were paused says its coding waits, with no coding link', () => {
  const waiting = D.signedView({ id: DICTATION_ID, state: 'signed', times: { signed: 'Signed 14 Jan 2027, 9:30 PM PST' },
    coded_document: null, coding_waits: true });
  assert.match(waiting, /Its coding waits: your practice&#x27;s uploads are paused\. It starts by itself when they start again\./);
  assert.doesNotMatch(waiting, /Sent for coding/);
  const sent = D.signedView({ id: DICTATION_ID, state: 'signed', times: {}, coded_document: SECOND_ID, coding_waits: false });
  assert.match(sent, /Sent for coding: open in CPT Studio/);
  assert.doesNotMatch(sent, /coding waits/);
});

// === the repair's own attack (laneINT2/REVIEW-REPAIR-1.md section 4): each counterexample the page and sign lenses
// reproduced on 5aabe7da, ported from their probes ======================================================================
// Lane A as a small stateful model (the page lens's harness): the start (a repeat of its client_key answers its
// dictation), the list, the detail, segments (start key, piece number and key), Finish's counts, discard and
// write-again, each by lane A's own refusals (dictation/views.py), so a sequence meets the server's answers. A request
// the model holds is 'after' (the server acts at once; its answer is late) or 'before' (it reaches the server late).
const KEY_B = '3b8a1f2e-9c4d-4e5f-8a6b-7c8d9e0f1a2b';
const MODEL_SAYS = {
  start_key_other: 'This recording was made for another dictation, so it was not stored. Reload the page.',
  segment_conflict: 'Another piece of the recording was already stored under this number or key. Reload the page.',
  dictation_finished: 'This dictation is finished. Nothing more can be added to it.',
  nothing_recorded: 'Nothing was recorded. Hold to talk, then press Finish.',
  recording_incomplete: 'Not every piece of the recording has been stored yet. Reload the page and press Finish again.',
  already_finished: 'This dictation is already finished.',
  segment_not_stored: 'This piece of the recording could not be stored. Try again.',
};
const model = { ids: [], rows: new Map(), hold: () => false, segmentsDown: false, offline: false };
const modelRow = (id, key, more = {}) => ({ id, key, state: 'recording', template: { id: 'gi.colonoscopy', version: 1 },
  typed: {}, segments: new Map(), ...more });

function modelDetail(row) {
  return { id: row.id, client_key: row.key, state: row.state, failure_kind: row.failure_kind || '', template: row.template,
    typed_as_started: row.typed || {}, times: {}, audio: null,
    segments: [...row.segments.entries()].sort((a, b) => a[0] - b[0]).map(([index, s]) => ({ index, size: s.size })),
    transcript: row.transcript || { machine: null, doctor: null, machine_sha256: null }, review: row.review || null,
    processing: { job: null, responding: true } };
}

function modelServe(url, init) {
  const method = init.method || 'GET';
  const headers = init.headers || {};
  if (url === '/api/dictations' && method === 'POST') {
    const body = JSON.parse(init.body);
    for (const row of model.rows.values()) {
      if (row.key !== body.client_key) continue;
      if (JSON.stringify(row.typed) === JSON.stringify(body.typed) && row.template.id === body.template_id) {
        return { status: 200, body: { id: row.id, state: row.state } };
      }
      return { status: 409, body: { error: 'This start key was used for another dictation.' } };
    }
    const id = model.ids.shift();
    model.rows.set(id, modelRow(id, body.client_key, { typed: body.typed,
      template: { id: body.template_id, version: body.template_version } }));
    return { status: 201, body: { id, state: 'recording' } };
  }
  if (url === '/api/dictations') {
    return { status: 200, body: { dictations: [...model.rows.values()].filter(row => !row.discarded)
      .map(row => ({ id: row.id, state: row.state, template: row.template, times: {} })) } };
  }
  const match = /^\/api\/dictations\/([0-9a-f-]{36})(?:\/([a-z-]+))?$/.exec(url);
  if (!match) return { status: 200, body: {} };
  const row = model.rows.get(match[1]);
  if (!row || row.discarded) return { status: 404, body: { error: 'Not found.' } };
  const act = match[2] || '';
  if (!act) return { status: 200, body: modelDetail(row) };
  if (act === 'segments') {
    if (model.segmentsDown) return { status: 503, body: { error: MODEL_SAYS.segment_not_stored } };
    if (headers['X-Dictation-Start'] !== row.key) return { status: 409, body: { error: MODEL_SAYS.start_key_other } };
    const index = Number(headers['X-Dictation-Segment']);
    const key = headers['X-Dictation-Key'];
    const size = init.body.length;
    const same = row.segments.get(index);
    if (same) {
      return same.key === key && same.size === size ? { status: 200, body: { index, size } }
        : { status: 409, body: { error: MODEL_SAYS.segment_conflict } };
    }
    if ([...row.segments.values()].some(s => s.key === key)) return { status: 409, body: { error: MODEL_SAYS.segment_conflict } };
    if (row.state !== 'recording') return { status: 409, body: { error: MODEL_SAYS.dictation_finished } };
    row.segments.set(index, { key, size });
    return { status: 201, body: { index, size } };
  }
  if (act === 'finish') {
    if (headers['X-Dictation-Start'] !== row.key) return { status: 409, body: { error: MODEL_SAYS.start_key_other } };
    const { segment_count: count, byte_total: total } = JSON.parse(init.body);
    const indices = [...row.segments.keys()].sort((a, b) => a - b);
    const bytes = [...row.segments.values()].reduce((sum, s) => sum + s.size, 0);
    if (row.state !== 'recording') return { status: 409, body: { error: MODEL_SAYS.already_finished } };
    if (!indices.length) return { status: 409, body: { error: MODEL_SAYS.nothing_recorded } };
    if (count !== indices.length || indices.some((v, i) => v !== i + 1) || total !== bytes) {
      return { status: 409, body: { error: MODEL_SAYS.recording_incomplete } };
    }
    row.state = 'transcribing';
    row.finished = { count, total };
    return { status: 200, body: { id: row.id, state: row.state } };
  }
  if (act === 'discard') {
    row.discarded = true;
    return { status: 200, body: { id: row.id, discarded: true } };
  }
  if (act === 'write-again') {
    row.writeAgain = JSON.parse(init.body);
    row.state = 'writing';
    return { status: 200, body: { state: 'writing' } };
  }
  return { status: 200, body: {} };
}

function useModel() {
  Object.assign(model, { ids: [], rows: new Map(), hold: () => false, segmentsDown: false, offline: false });
  respond = (url, init) => {
    if (model.offline) return 'offline';
    const mode = model.hold(url, init);
    if (mode === 'after') return { hold: true, served: modelServe(url, init) };
    if (mode === 'before') return { hold: true, serve: () => modelServe(url, init) };
    return modelServe(url, init);
  };
}

// Every held request let go: answered ('answer'), its answer lost after the server acted ('lost'), or never sent.
function letGo(how = 'answer') {
  for (const entry of held.splice(0)) {
    const { answer } = entry;
    if (how === 'offline' && !answer.served) {
      entry.release('offline');
      continue;
    }
    const served = answer.served || (answer.serve ? answer.serve() : {});
    entry.release(how === 'answer' ? served : 'offline');
  }
}

const segmentPosts = id => requests.filter(request => request.url === `/api/dictations/${id}/segments`);

test('PA-1: Discard and Try again on a screen being left act on nothing, never on the dictation loading next', async () => {
  reset();
  useModel();
  model.rows.set(DICTATION_ID, modelRow(DICTATION_ID, START_KEY, { state: 'failed', failure_kind: 'declined',
    transcript: { machine: null, doctor: { text: 'w' }, machine_sha256: null } }));
  model.rows.set(SECOND_ID, modelRow(SECOND_ID, KEY_B, { state: 'review', template: { id: 'gi.egd', version: 1 },
    transcript: { machine: null, doctor: { text: 'w' }, machine_sha256: null },
    review: { draft: 9, lines: [{ kind: 'title', text: 'Upper Endoscopy Report', sentences: [] }], not_in_note: [],
      used_and_set_aside: [], items: [], facts: [], fit: { misfit: false }, open_count: 0, sign_box: {} } }));
  const screen = formDocument('');
  doc = screen.doc;
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle();
  const drawnA = screen.els['#main'].innerHTML;
  assert.match(drawnA, /<h1 id="failedTitle">Colonoscopy<\/h1>/);
  // the doctor goes straight to B (two quick Backs, a bookmark); B's detail is slow
  model.hold = (url, init) => ((init.method || 'GET') === 'GET' && url === `/api/dictations/${SECOND_ID}` ? 'after' : false);
  hash.value = `#d/${SECOND_ID}`;
  D.route();
  await settle();
  assert.equal(screen.els['#main'].innerHTML, drawnA, 'A\'s screen is still the one drawn while B loads');
  click({ action: 'try-again' });  // A's own buttons, pressed meanwhile
  await settle();
  click({ action: 'discard' });
  await settle();
  click({ action: 'discard-go' });
  await settle(20);
  letGo();
  await settle(20);
  const acts = requests.filter(request => request.method === 'POST').map(request => request.url);
  assert.deepEqual(acts.filter(url => url.includes(SECOND_ID)), [], `an act pressed on A's screen reached B: ${acts}`);
  assert.equal(Boolean(model.rows.get(SECOND_ID).discarded || model.rows.get(SECOND_ID).writeAgain), false);
  assert.equal(D.page.screen, 'note', 'B\'s note is drawn once it answers');
  D.endAll('test');
});

test('PA-2: a dictation reopened while its first take waits for the start gets no second recorder, and every take is stored', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID];
  // the start reaches the server and is stored at once; only its answer is slow
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' ? 'after' : false);
  const screen = formDocument('ZZPATIENTZZ Alpha');
  doc = screen.doc;
  hash.value = '#new';
  await D.route();
  await chooseAndTick(screen.els);
  await heldTake(FakeNode.made.at(-1), 3, 250);  // take 1: the start goes out
  assert.equal(held.length, 1, 'the start is out, its answer slow');
  const first = D.page.recorder;
  hash.value = '';  // his list: take 1 is paused, waiting for the start
  await D.route();
  await settle();
  assert.ok(D.page.pauses.has(first));
  hash.value = `#d/${DICTATION_ID}`;  // the list shows the started dictation; he opens it
  await D.route();
  await settle(20);
  assert.equal(FakeNode.made.length, 1, 'no second recorder while take 1\'s pause waits for its start');
  letGo();  // the slow start answers: take 1 is sent, then the reopened screen arms after it
  await settle(40);
  assert.equal(FakeNode.made.length, 2);
  assert.deepEqual({ next: D.page.recorder.segmenter.nextIndex, stored: [...model.rows.get(DICTATION_ID).segments.keys()] },
    { next: 2, stored: [1] });
  await heldTake(FakeNode.made.at(-1), 4, 650);  // take 2 there, then Finish
  const finishing = D.finishDictation();
  FakeNode.made.at(-1).feed(tone(48000, 0.5));
  await finishing;
  await settle(20);
  const row = model.rows.get(DICTATION_ID);
  assert.deepEqual([...row.segments.keys()], [1, 2]);
  assert.equal(row.finished.count, 2, 'Finish counts both takes');
  assert.equal(screen.els['#dictateError'].textContent || '', '');
  D.endAll('test');
});

test('PA-3: after a tab hide and show, a new dictation\'s next recorder starts after what its own pause stored', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID, SECOND_ID];
  // A's last piece is slow to send; everything else answers at once
  model.hold = url => (url === `/api/dictations/${DICTATION_ID}/segments` ? 'before' : false);
  const screen = formDocument('ZZPATIENTZZ Alpha');
  doc = screen.doc;
  hash.value = '#new';
  await D.route();
  await chooseAndTick(screen.els);
  await heldTake(FakeNode.made.at(-1), 2, 250);  // A: one take
  hash.value = '';
  await D.route();  // to the list: A's pause sends its piece, slowly
  await settle();
  hash.value = '#new';
  await D.route();  // New dictation: B
  screen.els['[data-typed="patient"]'].value = 'ZZPATIENTZZ Bravo';
  await chooseAndTick(screen.els);
  const b1 = D.page.recorder;
  await heldTake(FakeNode.made.at(-1), 2, 650);  // B: one take
  doc.hidden = true;  // another window: B's pause sends B's piece 1 at once
  D.onVisibility();
  await settle(20);
  letGo();  // A's slow piece arrives now, and A's pause ends after B's
  await settle(20);
  doc.hidden = false;  // back on B's screen
  D.onVisibility();
  await settle(20);
  const b2 = D.page.recorder;
  assert.ok(b2 && b2 !== b1);
  assert.deepEqual({ next: b2.segmenter.nextIndex, offset: b2.segmenter.offset },
    { next: b1.stored.segments + 1, offset: b1.stored.bytes / 2 });
  await heldTake(FakeNode.made.at(-1), 2, 900);
  const finishing = D.finishDictation();
  FakeNode.made.at(-1).feed(tone(48000, 0.5));
  await finishing;
  await settle(20);
  assert.deepEqual([...model.rows.get(SECOND_ID).segments.keys()], [1, 2]);
  assert.equal(model.rows.get(SECOND_ID).finished.count, 2);
  D.endAll('test');
});

for (const gone of [true, false]) {
  test(`PA-4: a 404 of one dictation never wipes another dictation's unsent audio${gone ? '' : ' (the control: no 404)'}`, async () => {
    reset();
    useModel();
    model.ids = [DICTATION_ID, OTHER_ID];
    model.rows.set(SECOND_ID, modelRow(SECOND_ID, KEY_B, { discarded: true }));  // discarded earlier: its address 404s
    model.segmentsDown = true;  // the recording store fails a while: pieces are sent again
    const screen = formDocument('ZZPATIENTZZ Alpha');
    doc = screen.doc;
    for (const [patient, freq] of [['ZZPATIENTZZ Alpha', 250], ['ZZPATIENTZZ Charlie', 650]]) {
      hash.value = '#new';
      await D.route();
      screen.els['[data-typed="patient"]'].value = patient;
      await chooseAndTick(screen.els);
      await heldTake(FakeNode.made.at(-1), 4, freq);
      hash.value = '';
      await D.route();  // its pause keeps sending its piece again
      await settle();
    }
    assert.equal(D.page.pauses.size, 2);
    if (gone) {
      hash.value = `#d/${SECOND_ID}`;  // Back, onto the address of the dictation discarded earlier
      await D.route();
      await settle(20);
      assert.match(screen.els['#main'].innerHTML, /Dictation removed/);
      assert.equal(D.page.pauses.size, 2, 'the other dictations\' pauses go on');
      assert.equal(D.onBeforeUnload({ preventDefault() {} }), '', 'the page still asks before it is left');
    }
    model.segmentsDown = false;  // the store is back
    timers.advance(120000);
    await settle(40);
    assert.equal(model.rows.get(DICTATION_ID).segments.size, 1);
    assert.equal(model.rows.get(OTHER_ID).segments.size, 1);
    D.endAll('test');
  });
}

test('PA-5: a recorder paused while the browser was still giving the microphone never holds it on the list', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID];
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' ? 'before' : false);  // a slow start
  const screen = formDocument('ZZPATIENTZZ Alpha');
  doc = screen.doc;
  hash.value = '#new';
  await D.route();
  await chooseAndTick(screen.els);
  await heldTake(FakeNode.made.at(-1), 1, 250);  // the start goes out
  screen.els['#attest'].checked = false;  // he unticks the box ...
  D.onChange({ target: screen.els['#attest'] });
  media.holdNext = 1;  // ... and ticks it again; the browser takes a moment to give the microphone
  screen.els['#attest'].checked = true;
  D.onChange({ target: screen.els['#attest'] });
  await settle();
  hash.value = '';  // he goes to the list meanwhile
  await D.route();
  await settle();
  media.waiting.splice(0).forEach(give => give());  // the microphone is given now
  await settle(20);
  timers.advance(60000);
  await settle(20);
  const armed = [D.page.recorder, ...D.page.pauses].filter(recorder => recorder && recorder.armed);
  const live = media.tracks.filter(track => track.readyState === 'live').length;
  const open = FakeContext.made.filter(context => context.state !== 'closed').length;
  assert.deepEqual({ screen: D.page.screen, armed: armed.length, live, open }, { screen: 'list', armed: 0, live: 0, open: 0 });
  letGo();
  await settle(20);
  D.endAll('test');
});

test('PA-6: a Discard made before the start answered reaches the server after half a minute offline', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID];
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' ? 'after' : false);  // stored, answer late
  const screen = formDocument('ZZPATIENTZZ Discarded');
  doc = screen.doc;
  hash.value = '#new';
  await D.route();
  await chooseAndTick(screen.els);
  await heldTake(FakeNode.made.at(-1), 1.5);
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle();
  model.hold = () => false;
  model.offline = true;  // the connection drops: the start's answer is lost, and stays down 31 s
  letGo('lost');
  await settle(20);
  for (let s = 0; s < 31; s++) {
    timers.advance(1000);
    await settle(4);
  }
  model.offline = false;
  for (let s = 0; s < 240; s++) {
    timers.advance(1000);
    await settle(4);
  }
  assert.equal(model.rows.get(DICTATION_ID).discarded, true, 'the started dictation is discarded');
  assert.equal(segmentPosts(DICTATION_ID).length, 0, 'nothing of the discarded take was sent');
  D.endAll('test');
});

test('PA-7b: a Discard after a start whose answer was lost asks first', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID];
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' ? 'after' : false);
  const screen = formDocument('ZZPATIENTZZ Alpha');
  doc = screen.doc;
  hash.value = '#new';
  await D.route();
  await chooseAndTick(screen.els);
  await heldTake(FakeNode.made.at(-1), 2);
  doc.hidden = true;  // the tab is hidden: the take is paused, waiting for the start
  D.onVisibility();
  await settle();
  model.hold = () => false;
  letGo('lost');  // the start was stored; its answer is lost
  await settle(20);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  click({ action: 'discard' });  // one click
  await settle(20);
  assert.equal(screen.els['#discardDialog'].open, true, 'the dialog asks first');
  assert.equal(requests.filter(request => /\/discard$/.test(request.url)).length, 0, 'nothing is discarded before its Discard');
  click({ action: 'discard-go' });
  await settle(20);
  assert.equal(model.rows.get(DICTATION_ID).discarded, true, 'the dialog\'s Discard discards the dictation the start made');
  D.endAll('test');
});

test('PA-8: the Sign box asked on one note signs that note or nothing, never one drawn after a navigation', async () => {
  reset();
  useModel();
  const signable = (patient, title) => {
    const lines = [{ kind: 'identity', text: `Patient: ${patient}`, field: 'patient', value: patient, sentences: [] },
      { kind: 'title', text: title, sentences: [] }];
    return { draft: patient.length, lines, not_in_note: [], used_and_set_aside: [], items: [], facts: [],
      fit: { fits: true, misfit: false }, open_count: 0, sign_box: { patient, date_of_birth: '1 Jan 1970', name_to_print: 'Dr Synthetic Signer' } };
  };
  for (const [id, key, patient, title] of [[DICTATION_ID, START_KEY, 'ZZPATIENTZZ Alpha', 'Colonoscopy Report'],
    [SECOND_ID, KEY_B, 'ZZPATIENTZZ Bravo', 'Upper Endoscopy Report']]) {
    model.rows.set(id, modelRow(id, key, { state: 'review', transcript: { machine: null, doctor: { text: 'w' }, machine_sha256: null },
      review: signable(patient, title) }));
  }
  const signDialog = dialogElement();
  const signText = element({ tagName: 'P' });
  const screen = liveDocument({ '#signDialog': signDialog, '#signText': signText });
  doc = screen.doc;
  for (const value of [`#d/${SECOND_ID}`, '', `#d/${DICTATION_ID}`]) {  // B's note, the list, A's note
    hash.value = value;
    await D.route();
    await settle();
  }
  assert.match(screen.main.innerHTML, /ZZPATIENTZZ Alpha/);
  click({ action: 'sign' });  // Sign on A's note: the box names A's patient
  assert.equal(signDialog.open, true);
  assert.match(signText.textContent, /ZZPATIENTZZ Alpha/);
  for (const value of ['', `#d/${SECOND_ID}`]) {  // the browser's Back, twice
    hash.value = value;
    await D.route();
    await settle();
  }
  assert.match(screen.main.innerHTML, /ZZPATIENTZZ Bravo/);
  click({ action: 'sign-go' });  // the box's own Sign, if it is still there to press
  await settle(20);
  assert.deepEqual(requests.filter(request => /\/sign$/.test(request.url)).map(request => request.url), [],
    'the box that named A signs nothing once the page shows B');
  assert.equal(signDialog.open, false, 'a navigation closes the box');
  D.endAll('test');
});

test('the skip link moves the focus to the screen and never the address (an address the page does not know is the list)', async () => {
  reset();
  const html = fs.readFileSync(path.join(ROOT, 'dictation', 'templates', 'dictation', 'page.html'), 'utf8');
  assert.match(html, /<a class="skip-link" href="#main" data-action="skip">/, 'the skip link is one of the page\'s own acts');
  useModel();
  model.rows.set(DICTATION_ID, modelRow(DICTATION_ID, START_KEY));
  const focused = [];
  const screen = formDocument('', { '#main': element({ tagName: 'MAIN', focus() { focused.push('main'); } }) });
  doc = screen.doc;
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle();
  let prevented = false;
  D.onClick({ target: { closest: () => ({ dataset: { action: 'skip' } }) }, preventDefault() { prevented = true; } });
  assert.equal(prevented, true, 'the browser does not follow the link to #main');
  assert.deepEqual(focused, ['main']);
  assert.equal(D.page.screen, 'dictate');
  D.endAll('test');
});

test('SG-1: the Sign box signs the drawing it named - a redraw behind it signs nothing - and Sign waits for an act\'s redraw', async () => {
  reset();
  const r0 = resolved(REVIEW());
  const r1 = resolved(REVIEW());
  r1.draft = 8;
  r1.lines[0] = reviewLine('identity', 'Patient: ZZOTHERZZ Synthetic', { field: 'patient', value: 'ZZOTHERZZ Synthetic' });
  r1.identity_lines = ['Patient: ZZOTHERZZ Synthetic', 'Date of birth: 1 Jan 1970'];
  r1.sign_box = { ...r1.sign_box, patient: 'ZZOTHERZZ Synthetic' };
  r1.shown_text = r1.lines.map(line => line.text).join('\n');
  r1.shown_sha256 = crypto.createHash('sha256').update(r1.shown_text, 'utf8').digest('hex');
  const detail = review => ({ id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review,
    transcript: { machine: null, doctor: { text: 'w' } } });
  const dialog = dialogElement();
  const words = element({ tagName: 'P' });
  const box = { value: '', focus() {} };
  const screen = liveDocument({ '#signDialog': dialog, '#signText': words, '#lineEdit': box });
  doc = screen.doc;
  respond = () => ({ status: 200, body: detail(r0) });
  await D.openDictation(DICTATION_ID);
  click({ action: 'edit-typed', field: 'patient' });  // the Patient line's Edit
  box.value = 'ZZOTHERZZ Synthetic';
  respond = () => ({ hold: true });
  click({ action: 'save-line' });  // the Save, and then the page's read of the detail: each slow
  await settle();
  held.shift().release({ status: 200, body: { open: 0 } });
  await settle();
  assert.equal(held.length, 1, 'the page reads the detail after its Save');
  click({ action: 'cancel-line' });  // the box is still drawn meanwhile: its Cancel redraws the note as it was
  await settle();
  click({ action: 'sign' });
  await settle();
  const named = dialog.open ? words.textContent : '';
  held.shift().release({ status: 200, body: detail(r1) });  // the read answers: the saved note drawn behind the box
  await settle();
  assert.match(screen.main.innerHTML, /Patient: ZZOTHERZZ Synthetic/);
  respond = url => (url.endsWith('/sign') ? { status: 200, body: { id: DICTATION_ID, state: 'signed' } } : { status: 200, body: detail(r1) });
  click({ action: 'sign-go' });
  await settle();
  const signs = () => requests.filter(request => request.url.endsWith('/sign'));
  assert.ok(!(signs().length && /ZZPATIENTZZ/.test(named)), 'the box named ZZPATIENTZZ and its Sign signed the ZZOTHERZZ note');
  assert.equal(signs().length, 0);
  // the way on: Sign now names the note drawn, and its Sign signs exactly that drawing
  click({ action: 'sign' });
  assert.match(words.textContent, /ZZOTHERZZ Synthetic/);
  click({ action: 'sign-go' });
  await settle();
  assert.deepEqual(signs().map(request => JSON.parse(request.body)), [{ shown_sha256: r1.shown_sha256 }]);
  D.endAll('test');
});

test('SG-3: his own one-click answer is listed with the question\'s other answers, so a wrong click is answered again', async () => {
  reset();
  const review = resolved(REVIEW());
  const fact = { id: 'fact:sedation_time:', fact: 'sedation_time', item: '', label: 'Sedation times',
    question: 'Start and stop time of sedation?', state: 'answered', reason: 'not_applicable', words: 'from ten oh two to ten twenty',
    missing: '', choices: ['typed', 'not_done', 'not_applicable'], elsewhere_choice: '', elsewhere_line: '' };
  const typedAnswer = { ...fact, id: 'fact:withdrawal_time:', fact: 'withdrawal_time', question: 'Withdrawal time?', reason: 'typed' };
  review.facts = [fact, typedAnswer];
  const html = D.noteView(SHELL, { id: DICTATION_ID, template: { id: 'gi.colonoscopy', version: 1 }, review }, D.page);
  assert.match(html, /Start and stop time of sedation\?<\/strong> <span class="detail">Your answer: not applicable<\/span>/);
  assert.match(html, /data-action="answer-fact" data-fact="fact:sedation_time:" data-choice="typed" data-text="1">Type it</);
  assert.match(html, /data-fact="fact:sedation_time:" data-choice="not_done">Not done</);
  assert.doesNotMatch(html, /data-fact="fact:sedation_time:" data-choice="not_applicable"/, 'his own answer is not offered again');
  assert.doesNotMatch(html, /Withdrawal time\?/, 'a typed answer is its own sentence, with its own Edit and Delete');
  Object.assign(D.page, { dictation: { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review },
    dictationId: DICTATION_ID, screen: 'note' });
  respond = () => ({ status: 200, body: {} });
  click({ action: 'answer-fact', fact: 'fact:sedation_time:', choice: 'not_done' });
  await settle();
  const sent = requests.find(request => request.url.endsWith('/note'));
  assert.deepEqual(JSON.parse(sent.body), { draft: 7, revision: 4, op: { op: 'fact', fact: 'sedation_time', item: '', answer: 'not_done' } });
});

// === the templates merge (laneINT2/MERGE-TEMPLATES.md): the page hunks both branches changed, held to both ===========

test('MERGE: a signed letter never reads as waiting for coding, and a coded note keeps both FAIL-1\'s lines', () => {
  // the templates branch: a letter is never coded (D562); the review repair: a coded note signed while the practice's
  // uploads were paused says its coding waits (FAIL-1); the merged screen gives each its own line, the letter first
  const shell = { ...SHELL, templates: [...SHELL.templates,
    { id: 'general.letter', version: 1, title: 'Referral or results letter', cues: [], lines: [], coded: false }] };
  const before = D.page.shell;
  D.page.shell = shell;
  try {
    const times = { signed: 'Signed 14 Jan 2027, 9:30 PM PST' };
    const signed = (template, more) => D.signedView({ id: DICTATION_ID, state: 'signed', template: { id: template, version: 1 },
      review: { signed: true }, times, ...more });
    const letter = signed('general.letter', { coded_document: null, coding_waits: true });
    assert.match(letter, /Download Word<\/a> <span class="note">A letter is not sent for coding\.<\/span><\/p>/);
    assert.doesNotMatch(letter, /coding waits|codingWaits|Sent for coding|#documents/);
    const waiting = signed('gi.colonoscopy', { coded_document: null, coding_waits: true });
    assert.match(waiting, /Download Word<\/a><\/p><p class="note" id="codingWaits">Its coding waits: your practice&#x27;s uploads are paused\./);
    assert.doesNotMatch(waiting, /A letter|Sent for coding/);
    const sent = signed('gi.colonoscopy', { coded_document: SECOND_ID, coding_waits: false });
    assert.match(sent, new RegExp(`Download Word</a> <a class="link" href="/#doc/${SECOND_ID}">Sent for coding: open in CPT Studio</a></p>`));
    assert.doesNotMatch(sent, /A letter|coding waits/);
  } finally {
    D.page.shell = before;
  }
});

test('MERGE: an item whose sentence says Write it again offers the note\'s template and each other one the practice is offered', () => {
  // the review repair's FID-1 drew Write it again in "the other" template; the templates branch (T-D-11) left no one
  // other template once a practice is offered more than two: the item offers the same one, then each other one
  const offered = ['ortho.arthroscopy', 'ortho.arthroplasty', 'general.consultation', 'general.procedure', 'general.letter'];
  const shell = { ...SHELL, templates: offered.map(id => ({ id, version: 1, title: `Title of ${id}`, cues: [], lines: [] })) };
  const empty = { id: 'empty_note', kind: 'empty_note', label: 'Nothing in this note would print, so it cannot be signed. Write it again, or discard it.',
    detail: '', decided: '', sentence: '', sentences: [], choices: [] };
  const review = { ...resolved(REVIEW(), 1), items: [empty] };
  review.template = { ...review.template, id: 'ortho.arthroplasty' };
  const html = D.noteView(shell, { id: DICTATION_ID, template: { id: 'ortho.arthroplasty', version: 1 }, review }, D.page);
  const again = [...html.matchAll(/data-action="write-again" data-template="([^"]+)">Write it again as ([^<]+)</g)].map(match => match[1]);
  assert.deepEqual(again, ['ortho.arthroplasty', 'ortho.arthroscopy', 'general.consultation', 'general.procedure', 'general.letter']);
  assert.deepEqual(D.writeAgainButtons(SHELL, { template: { id: 'gi.egd', version: 1 } }).match(/data-template="[^"]+"/g),
    ['data-template="gi.egd"', 'data-template="gi.colonoscopy"'], 'gastroenterology\'s two: the same one, then the other');
});

// --- repair 2 (laneINT2/REVIEW-REPAIR-2.md): round 2's page findings, each ported from its lens's probe ---------------
const NOT_KEPT = 'What you recorded was not kept.';  // D.NOT_KEPT_TEXT (a page before the repair has none)
const starts = () => requests.filter(request => request.url === '/api/dictations' && request.method === 'POST');

// '#new' with the template and the box, its first take held while the start is out (model.hold places it)
async function newDictationTake(seconds, patient = 'ZZPATIENTZZ Alpha') {
  const screen = formDocument(patient);
  doc = screen.doc;
  hash.value = '#new';
  await D.route();
  await chooseAndTick(screen.els);
  const node = FakeNode.made.at(-1);
  const recorder = D.page.recorder;  // the take's own recorder, as it was pressed
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, seconds));
  D.talkUp();
  node.feed(tone(48000, 0.5));
  await settle(20);
  return { screen, node, recorder };
}

test('FAIL2-R2-1: a start that fails for a passing reason is sent again, and what was recorded meanwhile is stored', async () => {
  for (const failure of ['offline', { status: 502, html: true }, { status: 503, body: { error: 'Try again later.' } },
    { status: 429, body: { error: 'Too many requests.' } }]) {
    reset();
    useModel();
    model.ids = [DICTATION_ID];
    let sent = 0;
    model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' && ++sent === 1 ? 'before' : false);
    const { screen } = await newDictationTake(20);  // 20 s held: segment 1 sealed at 15 s waits for the start
    assert.equal(held.length, 1, 'the start is out');
    held.shift().release(failure);
    await settle(20);
    const name = typeof failure === 'string' ? failure : failure.status;
    assert.equal(screen.els['#dictateError'].textContent, D.UNSENT_TEXT, `${name}: the doctor is told what waits`);
    assert.equal(D.onBeforeUnload({ preventDefault() {} }), '', `${name}: leaving asks first`);
    timers.advance(70000);
    await settle(60);
    assert.equal(starts().length, 2, `${name}: the same start is sent again`);
    assert.deepEqual(JSON.parse(starts()[1].body), JSON.parse(starts()[0].body));
    const stored = model.rows.get(DICTATION_ID);
    assert.ok(stored && stored.segments.size >= 2, `${name}: every piece recorded is stored (${stored?.segments.size})`);
    assert.equal(screen.els['#dictateError'].textContent, D.SENT_AGAIN_TEXT, `${name}: and the doctor is told`);
    D.endAll('test');
  }
});

test('PG2-5: a start refused for good says the take was not kept and the screen arms again; Talk is never left drawn pressed', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID];
  let refuse = true;
  respond = (url, init) => (init.method === 'POST' && url === '/api/dictations' && refuse
    ? { status: 400, body: { error: 'This note type cannot be used right now, so nothing was changed.' } } : modelServe(url, init));
  const { screen, recorder } = await newDictationTake(2);
  assert.match(screen.els['#dictateError'].textContent, /This note type cannot be used right now/);
  assert.match(screen.els['#dictateError'].textContent, new RegExp(NOT_KEPT.replace('.', '\\.')), 'the loss is said');
  assert.equal(screen.els['#talk']['aria-pressed'], 'false', 'Talk is not drawn pressed');
  assert.ok(D.page.recorder && D.page.recorder !== recorder && D.page.recorder.armed, 'the microphone is armed again');
  assert.equal(screen.els['#template'].disabled || screen.els['#attest'].disabled, false, 'the boxes open again');
  refuse = false;  // the doctor holds Talk again: the start goes, and Finish finishes it
  const node = FakeNode.made.at(-1);
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, 2));
  D.talkUp();
  const finishing = D.finishDictation();
  node.feed(tone(48000, 0.5));
  await finishing;
  await settle(20);
  assert.equal(model.rows.get(DICTATION_ID)?.state, 'transcribing');
  D.endAll('test');
});

test('PG2-3: a take paused while its start is out is stored when the start is sent again, never wiped', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID];
  let sent = 0;
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' && ++sent === 1 ? 'after' : false);
  await newDictationTake(6);
  hash.value = '';  // he goes to his list before the start answers
  await D.route();
  await settle(20);
  letGo('lost');  // the server made the dictation; its answer is lost
  await settle(20);
  assert.equal(D.onBeforeUnload({ preventDefault() {} }), '', 'the take waits here, and leaving asks first');
  timers.advance(70000);
  await settle(60);
  assert.equal(starts().length, 2, 'the start is sent again (the server answers the repeat with its dictation)');
  assert.equal(segmentPosts(DICTATION_ID).length, 1, 'the take is sent');
  assert.equal(model.rows.get(DICTATION_ID).segments.size, 1, 'and stored');
  D.endAll('test');
});

test('PG2-1: a hidden tab\'s pause that cannot send says so on its screen; a piece refused while paused is said and never armed over', async () => {
  reset();
  useModel();
  model.rows.set(DICTATION_ID, modelRow(DICTATION_ID, START_KEY));
  const screen = formDocument('');
  doc = screen.doc;
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle(20);
  const node = FakeNode.made.at(-1);
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, 2));
  D.talkUp();
  node.feed(tone(48000, 0.5));
  model.segmentsDown = true;  // the store answers 503
  doc.hidden = true;  // he looks at another window: the take is paused and sent
  D.onVisibility();
  await settle(20);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  assert.equal(screen.els['#dictateError'].textContent, D.UNSENT_TEXT, 'back on the tab, he reads why nothing records');
  model.segmentsDown = false;
  timers.advance(70000);
  await settle(40);
  assert.equal(model.rows.get(DICTATION_ID).segments.size, 1);
  assert.equal(screen.els['#dictateError'].textContent, D.SENT_AGAIN_TEXT);
  D.endAll('test');

  // another tab stored piece 1 meanwhile: this tab's piece 1 is refused while it pauses
  reset();
  useModel();
  const row = modelRow(DICTATION_ID, START_KEY);
  model.rows.set(DICTATION_ID, row);
  const second = formDocument('');
  doc = second.doc;
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle(20);
  const node2 = FakeNode.made.at(-1);
  node2.feed(tone(48000, 0.6));
  D.talkDown();
  node2.feed(tone(48000, 2));
  D.talkUp();
  node2.feed(tone(48000, 0.5));
  row.segments.set(1, { key: 'another-tabs-key', size: 1000 });
  doc.hidden = true;
  D.onVisibility();
  await settle(20);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  assert.equal(second.els['#dictateError'].textContent, MODEL_SAYS.segment_conflict, 'the refusal is said');
  assert.equal(D.page.recorder, null, 'no recorder is armed over a refused piece');
  D.endAll('test');
});

test('PG2-2: Finish never names a dictation address without its id; a start failing inside its post-roll is sent again', async () => {
  reset();
  let sent = 0;
  await assert.rejects(D.call('/api/dictations//finish', { method: 'POST' }), 'an address without its id is never sent');
  assert.equal(requests.length, 0);
  useModel();
  model.ids = [DICTATION_ID];
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' && ++sent === 1 ? 'before' : false);
  const { node } = await newDictationTake(2);
  const finishing = D.finishDictation();
  node.feed(tone(48000, 0.5));
  held.shift().release({ status: 503, body: { error: 'Try again later.' } });  // inside Finish's post-roll wait
  await settle(20);
  timers.advance(70000);
  await settle(40);
  await finishing;
  await settle(20);
  const urls = requests.map(request => request.url);
  assert.deepEqual(urls.filter(url => url.includes('//')), [], 'no address without its id');
  assert.deepEqual(urls.filter(url => url.endsWith('/finish')), [`/api/dictations/${DICTATION_ID}/finish`]);
  assert.equal(model.rows.get(DICTATION_ID).state, 'transcribing');
  D.endAll('test');
});

test('PG2-4: Space answers the Discard dialog, and no take is recorded behind it', async () => {
  reset();
  useModel();
  model.rows.set(DICTATION_ID, modelRow(DICTATION_ID, START_KEY));
  const screen = formDocument('');
  doc = screen.doc;
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle(20);
  const recorder = D.page.recorder;
  assert.ok(recorder && recorder.armed);
  FakeNode.made.at(-1).feed(tone(48000, 0.6));
  click({ action: 'discard' });
  assert.equal(screen.els['#discardDialog'].open, true);
  const keep = { tagName: 'BUTTON' };
  const down = { ...SPACE, target: keep, preventDefault() { this.prevented = true; } };
  const up = { ...SPACE, target: keep, preventDefault() { this.prevented = true; } };
  D.onKeyDown(down);
  assert.equal(recorder.held, false, 'no take behind the dialog');
  D.onKeyUp(up);
  assert.equal(Boolean(down.prevented || up.prevented), false, 'Space is the dialog\'s: its button answers it');
  D.endAll('test');
});

test('PG2-8: Space ticks the synthetic box from the keyboard, armed or not', async () => {
  reset();
  const screen = formDocument('ZZPATIENTZZ Alpha');
  doc = screen.doc;
  hash.value = '#new';
  await D.route();
  screen.els['#template'].value = 'gi.colonoscopy';
  D.onChange({ target: screen.els['#template'] });
  const box = { tagName: 'INPUT', type: 'checkbox' };
  const press = () => {
    const events = [{ ...SPACE, target: box, preventDefault() { this.prevented = true; } },
      { ...SPACE, target: box, preventDefault() { this.prevented = true; } }];
    D.onKeyDown(events[0]);
    D.onKeyUp(events[1]);
    return events.some(event => event.prevented);
  };
  assert.equal(press(), false, 'nothing armed: Space ticks the box');
  screen.els['#attest'].checked = true;
  D.onChange({ target: screen.els['#attest'] });
  await settle(12);
  assert.ok(D.page.recorder?.armed);
  assert.equal(press(), false, 'armed: Space on the box is still the box\'s (it unticks it)');
  assert.equal(D.page.recorder.held, false);
  D.endAll('test');
});

test('PG2-6: a list read that fails after the doctor went back to his recording draws nothing over it', async () => {
  reset();
  useModel();
  model.rows.set(DICTATION_ID, modelRow(DICTATION_ID, START_KEY));
  const screen = formDocument('');
  doc = screen.doc;
  model.hold = (url, init) => ((init.method || 'GET') === 'GET' && url === '/api/dictations' ? 'before' : false);
  hash.value = '';
  D.route();  // his list: its read is slow
  await settle(20);
  model.hold = () => false;
  hash.value = `#d/${DICTATION_ID}`;  // Back to the dictation he was recording
  await D.route();
  await settle(20);
  assert.equal(D.page.screen, 'dictate');
  held.shift().release({ status: 503, html: true });
  await settle(20);
  assert.doesNotMatch(screen.els['#main'].innerHTML, /Your dictations/, 'the list\'s failure is not drawn over the recording');
  assert.equal(D.page.screen, 'dictate');
  D.endAll('test');
});

test('PG2-7: a start sent locks the template and the box until it answers', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID];
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' ? 'after' : false);
  const screen = formDocument('ZZPATIENTZZ Alpha');
  doc = screen.doc;
  hash.value = '#new';
  await D.route();
  await chooseAndTick(screen.els);
  const node = FakeNode.made.at(-1);
  node.feed(tone(48000, 0.6));
  D.talkDown();
  await settle(12);
  assert.equal(held.length, 1, 'the start is out');
  assert.equal(screen.els['#template'].disabled && screen.els['#attest'].disabled, true, 'locked from the first press');
  screen.els['#template'].value = 'gi.egd';  // a change made all the same changes nothing
  D.onChange({ target: screen.els['#template'] });
  assert.equal(D.page.chosen, 'gi.colonoscopy');
  D.talkUp();
  letGo();
  await settle(20);
  D.endAll('test');
});

test('SIGN2-2, SIGN2-3: nothing is sent while a Sign answers, and a Sign another tab overtook is said on the signed screen', async () => {
  reset();
  const review = resolved(REVIEW());
  const detail = state => ({ id: DICTATION_ID, state, template: { id: 'gi.colonoscopy', version: 1 }, review,
    transcript: { machine: null, doctor: { text: 'w' } }, times: { signed: 'Signed 14 Jan 2027, 9:30 PM PST' } });
  const dialog = dialogElement();
  const screen = liveDocument({ '#signDialog': dialog, '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  respond = () => ({ status: 200, body: detail('review') });
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  respond = url => (url.endsWith('/sign') ? { hold: true } : { status: 200, body: detail('signed') });
  click({ action: 'sign-go' });
  await settle();
  click({ action: 'delete-sentence', sentence: 's1' });  // a Delete while the Sign answers
  await settle();
  assert.deepEqual(requests.filter(request => request.url.endsWith('/note')).map(request => request.url), [],
    'no act is sent while the Sign answers');
  held.shift().release({ status: 409, body: { error: 'The note changed since this page loaded. Reload the page and check it again.',
    details: { refusal: 'changed' } } });  // another tab signed first
  await settle(20);
  assert.equal(D.page.screen, 'signed');
  assert.equal(screen.state.error.signedError, 'The note changed since this page loaded. Reload the page and check it again.',
    'the refusal is said on the signed screen');
  D.endAll('test');
});

test('PG2-9: every end of the wipe list clears the Sign box\'s words', () => {
  reset();
  const signText = element({ tagName: 'P', textContent: 'Sign this note for ZZPATIENTZZ Synthetic, born 1 Jan 1970?' });
  doc = documentWith({ '#signText': signText });
  D.endAll('test');
  assert.equal(signText.textContent, '');
});

test('PG2-10: one failed poll keeps the Transcribing screen, and the next read shows the words', async () => {
  reset();
  const screen = formDocument('');
  doc = screen.doc;
  const transcribing = { id: DICTATION_ID, state: 'transcribing', template: { id: 'gi.colonoscopy', version: 1 }, times: {},
    processing: { job: null, responding: true }, transcript: { machine: null, doctor: null } };
  respond = () => ({ status: 200, body: transcribing });
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle();
  assert.equal(D.page.screen, 'status');
  respond = () => 'offline';
  timers.advance(3500);
  await settle(20);
  assert.equal(D.page.screen, 'status', 'one dropped poll keeps the screen');
  const reads = requests.length;
  respond = () => ({ status: 200, body: { ...transcribing, state: 'failed', failure_kind: 'busy' } });
  timers.advance(60000);
  await settle(20);
  assert.ok(requests.length > reads, 'it polls again');
  assert.equal(D.page.screen, 'failed', 'and draws what the server says now');
  D.endAll('test');
});

test('PG2-11: a play the doctor left behind announces nothing', async () => {
  reset();
  const status = element({ tagName: 'DIV', textContent: '' });
  doc = documentWith({ '#status': status });
  let fail;
  const player = { wiped: false, play: () => new Promise((_resolve, reject) => { fail = reject; }), wipe() { this.wiped = true; } };
  Object.assign(D.page, { player, screen: 'words', drawnNav: D.page.nav });
  click({ action: 'play-all' });
  player.wipe();  // he went to his list: the player was wiped while its parts loaded
  D.page.player = null;
  fail(new D.ApiError('This dictation was discarded or deleted, so it is no longer here.'));
  await settle();
  assert.equal(status.textContent, '', 'no false "discarded" announcement');
});

test('PG2-12: a sentence\'s Edit puts the focus in its box', async () => {
  reset();
  const focused = [];
  const box = { value: '', focus() { focused.push('lineEdit'); } };
  const screen = liveDocument({ '#lineEdit': box, '#signDialog': dialogElement(), '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  respond = () => ({ status: 200, body: { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 },
    review: resolved(REVIEW()), transcript: { machine: null, doctor: { text: 'w' } } } });
  await D.openDictation(DICTATION_ID);
  click({ action: 'edit-sentence', sentence: 's2' });
  assert.deepEqual(focused, ['lineEdit']);
  D.endAll('test');
});

test('FID2R-3: two findings\' rows of one judged question each name their finding', () => {
  const judged = (item, number) => ({ id: `fact:finding_treatment:${item}`, fact: 'finding_treatment', item, label: 'Treatment',
    question: 'What was done to it?', where: `Findings, item ${number}`, state: 'resolved', reason: 'dictated',
    words: 'was debrided.', missing: '', choices: ['typed', 'not_done', 'not_applicable'], elsewhere_choice: '', elsewhere_line: '' });
  const html = D.factsView({ facts: [judged('i7', 1), judged('i8', 2)] });
  const rows = [...html.matchAll(/<li class="fact"[^>]*>(.*?)<div class="choices">/g)].map(match => match[1]);
  assert.equal(rows.length, 2);
  assert.notEqual(rows[0], rows[1], 'the two rows read alike');
  assert.match(rows[0], /Findings, item 1/);
  assert.match(rows[1], /Findings, item 2/);
});

// --- repair 2's own attack (laneINT2/REVIEW-REPAIR-2.md section 5): the page lens's counterexamples, each ported -------
// The real DOM draws new elements each time #main is drawn: a box drawn hidden and empty, Talk and Finish drawn off.
// An element of a screen no longer drawn is gone, so text put in it is read by nobody (`gone`).
function redrawResets(els) {
  const main = els['#main'];
  let html = '';
  Object.defineProperty(main, 'innerHTML', {
    configurable: true,
    get() { return html; },
    set(value) {
      html = String(value);
      const has = id => html.includes(`id="${id}"`);
      els['#dictateError'].gone = !has('dictateError');
      if (has('dictateError')) Object.assign(els['#dictateError'], { textContent: '', hidden: true });
      if (has('talk')) { els['#talk'].disabled = true; els['#talk']['aria-pressed'] = 'false'; }
      if (has('finishButton')) els['#finishButton'].disabled = true;
    },
  });
}
const seen = el => Boolean(el) && !el.gone && !el.hidden && String(el.textContent ?? '') !== '';
const pieceNumbers = id => requests.filter(r => r.url === `/api/dictations/${id}/segments`).map(r => `#${r.headers['X-Dictation-Segment']}`);

async function reopenedDictation(row, extra = {}) {
  model.rows.set(row.id, row);
  const screen = formDocument('', extra);
  redrawResets(screen.els);
  doc = screen.doc;
  hash.value = `#d/${row.id}`;
  await D.route();
  await settle(20);
  return screen;
}

async function takeOn(node, seconds = 2, freq = 440) {
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, seconds, { freq }));
  D.talkUp();
  node.feed(tone(48000, 0.5));
  await settle(20);
}

test('DR2AP-1: no recorder is armed while Finish is out, and "You can go on" is not said over it', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID];
  let sent = 0;
  model.hold = (url, init) => {
    if (init.method === 'POST' && url === '/api/dictations' && ++sent === 1) return 'before';
    return url.endsWith('/finish') ? 'before' : false;  // a slow /finish
  };
  const { screen, node } = await newDictationTake(2);
  redrawResets(screen.els);
  const finishing = D.finishDictation();
  node.feed(tone(48000, 0.5));
  await settle(20);
  held.shift().release({ status: 503, body: { error: 'Try again later.' } });  // the start fails inside Finish
  await settle(20);
  timers.advance(70000);  // sent again, answered; the take stored; /finish out and slow
  await settle(60);
  assert.deepEqual(held.map(entry => entry.url), [`/api/dictations/${DICTATION_ID}/finish`], '/finish is out');
  assert.ok(!(D.page.recorder && D.page.recorder.armed), 'no microphone is armed while Finish is out');
  assert.notEqual(screen.els['#dictateError'].textContent, D.SENT_AGAIN_TEXT, '"You can go on" is not said over Finish');
  letGo();
  await settle(20);
  await finishing;
  assert.equal(model.rows.get(DICTATION_ID).state, 'transcribing');
  D.endAll('test');

  // the same while Finish waits for a hidden tab's pause
  reset();
  useModel();
  await reopenedDictation(modelRow(DICTATION_ID, START_KEY));
  await takeOn(FakeNode.made.at(-1), 2);
  model.hold = url => (url.endsWith('/segments') || url.endsWith('/finish') ? 'before' : false);
  doc.hidden = true;
  D.onVisibility();
  await settle(20);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  const waiting = D.finishDictation();
  await settle(20);
  letGo();  // the piece is stored; /finish goes out and waits
  await settle(40);
  assert.ok(!(D.page.recorder && D.page.recorder.armed), 'no microphone armed during /finish');
  letGo();
  await settle(20);
  await waiting;
  assert.equal(model.rows.get(DICTATION_ID).state, 'transcribing');
  D.endAll('test');
});

test('DR2AP-2: a dictation discarded on its reopened screen is not made again by its first screen\'s start', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID, SECOND_ID];
  let mode = 'lose';
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' && mode === 'lose' ? 'after' : false);
  const serve = respond;
  respond = (url, init) => {
    if (init.method === 'POST' && url === '/api/dictations' && mode === 'drop') return 'offline';
    const answer = serve(url, init);
    const discarded = /^\/api\/dictations\/([0-9a-f-]{36})\/discard$/.exec(url);
    if (discarded && answer.status === 200) model.rows.delete(discarded[1]);  // lane A deletes it at once
    return answer;
  };
  await newDictationTake(2);
  letGo('lost');  // the server made the dictation; its answer was lost
  await settle(20);
  mode = 'drop';
  for (const ms of [2000, 4000, 8000, 16000]) {
    timers.advance(ms);
    await settle(20);
  }
  hash.value = '';
  await D.route();
  await settle(20);
  hash.value = `#d/${DICTATION_ID}`;  // he opens it: the waiting take is stored there
  await D.route();
  await settle(20);
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  assert.equal(model.rows.has(DICTATION_ID), false, 'discarded');
  const sentBefore = starts().length;
  mode = 'pass';
  timers.advance(70000);
  await settle(60);
  assert.equal(starts().length, sentBefore, 'no start is sent again after the Discard');
  assert.equal(model.rows.has(SECOND_ID), false, 'nothing is made anew');
  D.endAll('test');
});

test('DR2AP-3: a take refused for good after the doctor left its screen is said on the screen he is on', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID];
  let sent = 0;
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' && ++sent === 1 ? 'before' : false);
  const listError = element({ tagName: 'P', hidden: true });
  const { screen } = await newDictationTake(20);
  screen.els['#listError'] = listError;
  held.shift().release({ status: 503, body: { error: 'Try again later.' } });
  await settle(20);
  hash.value = '';  // Back to his list
  await D.route();
  await settle(20);
  respond = (url, init) => (init.method === 'POST' && url === '/api/dictations'
    ? { status: 400, body: { error: 'That note type is not available. Choose another.' } } : modelServe(url, init));
  timers.advance(70000);
  await settle(60);
  const said = `${listError.textContent} ${screen.els['#status'].textContent}`;
  assert.match(said, /not kept/, 'the loss is said on the list he is on');
  assert.equal(listError.hidden, false);
  D.endAll('test');
});

test('DR2AP-4: a reopened screen says why its dictation\'s pause cannot send', async () => {
  reset();
  useModel();
  const screen = await reopenedDictation(modelRow(DICTATION_ID, START_KEY));
  await takeOn(FakeNode.made.at(-1), 2);
  model.segmentsDown = true;
  hash.value = '';  // his list: the take is paused, and cannot send
  await D.route();
  await settle(20);
  hash.value = `#d/${DICTATION_ID}`;  // back to the same dictation
  await D.route();
  await settle(20);
  timers.advance(20000);
  await settle(40);
  assert.equal(D.page.pauses.size, 1, 'its pause still cannot send');
  assert.equal(seen(screen.els['#dictateError']) && screen.els['#dictateError'].textContent, D.UNSENT_TEXT, 'and the screen says why');
  D.endAll('test');
});

test('DR2AP-5: no recorder is armed over a refused piece, on a reopened screen or after a tab switch, and the refusal is said', async () => {
  reset();
  useModel();
  const row = modelRow(DICTATION_ID, START_KEY);
  const screen = await reopenedDictation(row);
  await takeOn(FakeNode.made.at(-1), 2);
  row.segments.set(1, { key: 'another-tabs-key', size: 1000 });  // another tab stored piece 1 meanwhile
  hash.value = '';
  await D.route();
  await settle(20);
  assert.deepEqual(pieceNumbers(DICTATION_ID), ['#1'], 'his piece 1 was sent and refused');
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle(20);
  assert.equal(screen.els['#dictateError'].textContent, MODEL_SAYS.segment_conflict, 'the refusal is said on the reopened screen');
  assert.ok(!D.page.recorder?.armed, 'no recorder armed over it');
  doc.hidden = true;
  D.onVisibility();
  await settle(20);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  assert.ok(!D.page.recorder?.armed, 'nor after a tab switch');
  D.endAll('test');
});

test('DR2AP-6: one poll answered in a way the page cannot read keeps the Transcribing screen, which polls again', async () => {
  reset();
  const screen = formDocument('');
  doc = screen.doc;
  const transcribing = { id: DICTATION_ID, state: 'transcribing', template: { id: 'gi.colonoscopy', version: 1 }, times: {},
    processing: { job: null, responding: true }, transcript: { machine: null, doctor: null } };
  respond = () => ({ status: 200, body: transcribing });
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle();
  respond = () => ({ status: 200, html: true });  // a proxy's HTML 200
  timers.advance(3500);
  await settle(20);
  assert.equal(D.page.screen, 'status');
  const reads = requests.length;
  respond = () => ({ status: 200, body: { ...transcribing, state: 'failed', failure_kind: 'busy' } });
  timers.advance(60000);
  await settle(20);
  assert.ok(requests.length > reads, 'it polls again');
  assert.equal(D.page.screen, 'failed');
  D.endAll('test');
});

test('DR2AP-7: an act refused, then a detail read that fails: the refusal is said on the screen drawn', async () => {
  const CHANGED = 'The note changed since this page loaded. Reload the page and check it again.';
  reset();
  const detail = { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review: resolved(REVIEW()),
    transcript: { machine: null, doctor: { text: 'w' } }, times: {} };
  const screen = liveDocument({ '#signDialog': dialogElement(), '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  respond = () => ({ status: 200, body: detail });
  await D.openDictation(DICTATION_ID);
  respond = (url, init) => ((init.method || 'GET') === 'POST' ? { status: 409, body: { error: CHANGED } }
    : { status: 503, body: { error: 'The server could not do this just now. Try again in a moment.' } });
  click({ action: 'delete-sentence', sentence: 's1' });
  await settle(20);
  assert.equal(Object.values(screen.state.error).includes(CHANGED), true, 'the refusal is said in the drawn screen\'s box');
  D.endAll('test');
});

test('DR2AP-8: a take held on Space ends before the Discard dialog opens', async () => {
  reset();
  useModel();
  const screen = await reopenedDictation(modelRow(DICTATION_ID, START_KEY));
  const recorder = D.page.recorder;
  const node = FakeNode.made.at(-1);
  node.feed(tone(48000, 0.6));
  D.onKeyDown({ ...SPACE, preventDefault() {} });  // Space held (a foot switch)
  assert.equal(recorder.held, true);
  click({ action: 'discard' });  // his hand clicks Discard
  assert.equal(screen.els['#discardDialog'].open, true);
  assert.equal(recorder.held, false, 'the take is released before the dialog');
  D.endAll('test');
});

// --- the self-review of the attack's repair (laneINT2/REVIEW-REPAIR-2.md section 5): three more counterexamples -------
test('DR2AP-1b: a start refused for good during Finish leaves the microphone armed again once Finish has failed', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID];
  let sent = 0;
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' && ++sent === 1 ? 'before' : false);
  const { screen, node, recorder: first } = await newDictationTake(2);
  const finishing = D.finishDictation();
  node.feed(tone(48000, 0.5));  // Finish's post-roll
  await settle(20);
  assert.equal(held.length, 1, 'the start is out');
  held.shift().release({ status: 400, body: { error: 'That note type is not available. Choose another.' } });
  await settle(20);
  await finishing;
  await settle(20);
  assert.match(String(screen.els['#dictateError'].textContent), /not kept/, 'the loss is said');
  const again = D.page.recorder;
  assert.ok(again && again !== first && (again.armed || again.arming), 'the microphone is armed again, as PG2-5 arms it');
  D.endAll('test');
});

test('DR2AP-1c: "You can go on" is not said while Finish is out, whichever screen of the dictation made the pause', async () => {
  reset();
  useModel();
  const screen = await reopenedDictation(modelRow(DICTATION_ID, START_KEY));
  await takeOn(FakeNode.made.at(-1), 2);
  model.segmentsDown = true;  // the store answers 503: the take cannot be sent
  doc.hidden = true;  // paused, and told it is kept on this page
  D.onVisibility();
  await settle(20);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  assert.equal(screen.els['#dictateError'].textContent, D.UNSENT_TEXT);
  hash.value = '';  // his list, then the same dictation again: a screen of its own, the first screen's pause waiting
  await D.route();
  await settle(20);
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle(20);
  assert.equal(D.page.pauses.size, 1);
  model.segmentsDown = false;
  model.hold = url => (url.endsWith('/finish') ? 'before' : false);  // a slow /finish
  const waiting = D.finishDictation();  // Finish waits for the pause, which now sends
  for (let i = 0; i < 40 && !held.length; i++) {
    timers.advance(1000);
    await settle(10);
  }
  assert.deepEqual(held.map(entry => entry.url), [`/api/dictations/${DICTATION_ID}/finish`], '/finish is out');
  assert.notEqual(screen.els['#dictateError'].textContent, D.SENT_AGAIN_TEXT, '"You can go on" is not said over Finish');
  letGo();
  await settle(20);
  await waiting;
  assert.equal(model.rows.get(DICTATION_ID).state, 'transcribing');
  D.endAll('test');
});

test('DR2AP-3b: the loss said on the list is still said after the list draws itself again', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID];
  model.rows.set(SECOND_ID, modelRow(SECOND_ID, KEY_B, { state: 'transcribing' }));  // the list draws itself every 3 s
  let sent = 0;
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' && ++sent === 1 ? 'before' : false);
  const { screen } = await newDictationTake(20);
  const listError = element({ tagName: 'P', hidden: true });
  screen.els['#listError'] = listError;
  // the real list's box is drawn anew, hidden and empty, each time the list is drawn
  let html = '';
  Object.defineProperty(screen.els['#main'], 'innerHTML', { configurable: true, get() { return html; }, set(value) {
    html = String(value);
    if (html.includes('id="listError"')) Object.assign(listError, { textContent: '', hidden: true });
  } });
  held.shift().release({ status: 503, body: { error: 'Try again later.' } });
  await settle(20);
  hash.value = '';  // Back to his list
  await D.route();
  await settle(20);
  respond = (url, init) => (init.method === 'POST' && url === '/api/dictations'
    ? { status: 400, body: { error: 'That note type is not available. Choose another.' } } : modelServe(url, init));
  for (let waited = 0; waited < 70000; waited += 1000) {  // the start's next try, refused for good; the list redrawn
    timers.advance(1000);
    await settle(10);
  }
  assert.ok(requests.filter(r => r.url === '/api/dictations' && (r.method || 'GET') === 'GET').length >= 10, 'the list drew itself again');
  assert.match(String(listError.textContent), /not kept/, 'the loss is still said');
  assert.equal(listError.hidden, false);
  D.endAll('test');
});

// --- repair 3 (laneINT2/REVIEW-REPAIR-3.md; D609): the button is its line, his line is marked, Sign checks first -------
function checkReview(state, extra = {}) {
  const review = resolved(REVIEW());
  review.lines = review.lines.map(line => ({ ...line, fixed: line.kind === 'fixed' ? 'fact:retrieval:i1' : '' }));
  review.line_check = { state, lines: 1, checked: state === 'done' ? 1 : 0 };
  return Object.assign(review, extra);
}
const checkDetail = review => ({ id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review,
  transcript: { machine: null, doctor: { text: 'w' } }, times: {} });
const RETRIEVAL_FACT = { id: 'fact:retrieval:i1', fact: 'retrieval', item: 'i1', label: 'Retrieval', question: 'Was the polyp retrieved?',
  where: 'Findings, item 1', state: 'resolved', reason: 'dictated', words: 'the polyp was retrieved', missing: '',
  choices: ['typed', 'not_done'], lines: { not_done: 'Retrieval: not done.' }, elsewhere_choice: '', elsewhere_line: '' };

test('D609-1: a one-click button is the exact line it adds, his answer is named by its line, and his line is marked beside its text', async () => {
  reset();
  const judged = D.factsView({ facts: [RETRIEVAL_FACT] });
  assert.match(judged, />Add: Retrieval: not done\.<\/button>/, 'the button is the line');
  assert.match(judged, />Type it<\/button>/);
  const mine = D.factsView({ facts: [{ ...RETRIEVAL_FACT, state: 'answered', reason: 'not_done', choices: ['typed', 'not_done'] }] });
  assert.match(mine, /Your answer: “Retrieval: not done\.”/);
  const review = checkReview('none');
  const screen = liveDocument({ '#signDialog': dialogElement(), '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  respond = () => ({ status: 200, body: checkDetail(review) });
  await D.openDictation(DICTATION_ID);
  assert.match(screen.main.innerHTML, /<span class="line-text">   Retrieval: not done\.<\/span> <span class="chosen">Your one-click line<\/span>/);
  assert.equal(D.drawnNote(review), review.lines.map(line => line.text).join('\n'), 'the mark is never part of the signed text');
  D.endAll('test');
});

test('D609-2: Sign first asks for the check of the chosen lines, the review is read only while it is out, and its end opens the Sign box', async () => {
  reset();
  let state = 'needed';
  const dialog = dialogElement();
  const screen = liveDocument({ '#signDialog': dialog, '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  respond = (url, init) => {
    if ((init.method || 'GET') === 'POST' && url.endsWith('/check-lines')) {
      state = 'checking';
      return { status: 200, body: { dictation: DICTATION_ID, draft: 7, state: 'checking', job: 3 } };
    }
    return { status: 200, body: checkDetail(checkReview(state)) };
  };
  await D.openDictation(DICTATION_ID);
  assert.match(screen.main.innerHTML, /Sign first checks the lines you chose against your dictation\./);
  click({ action: 'sign' });
  await settle(20);
  const asked = requests.filter(request => request.method === 'POST');
  assert.deepEqual(asked.map(request => [request.url, request.body]), [[`/api/dictations/${DICTATION_ID}/check-lines`, '{"draft":7}']]);
  assert.equal(dialog.open, false, 'no Sign box before the check');
  assert.match(screen.main.innerHTML, /<p class="checking" id="lineCheck" role="status">Checking the lines you chose against your dictation…<\/p>/);
  assert.equal(screen.find('#signButton')[0].attr('disabled'), '', 'Sign is off while the check is out');
  const drawnButtons = screen.find('button');
  // D619 (5) (repair 4): read only while the check is out - but playing his dictation and leaving stay open (Discard too,
  // while no thread has taken the check up: R4B-PG-4's test)
  assert.ok(drawnButtons.length > 3, 'the review is drawn');
  const on = new Set(drawnButtons.filter(button => button.attr('disabled') === null).map(button => button.attr('data-action')));
  assert.deepEqual([...on].sort(), ['list', 'play-all', 'play-entry', 'play-kept'], 'read only while the check is out, but Play and leaving');
  click({ action: 'delete-sentence', sentence: 's1' });
  await settle();
  assert.equal(requests.filter(request => request.url.endsWith('/note')).length, 0, 'no act is sent while the check is out');
  assert.equal(screen.state.error.noteError, 'Checking the lines you chose against your dictation…', 'and that is said, never swallowed');
  state = 'done';
  timers.advance(3000);  // the poll reads the check's end
  await settle(20);
  // D619 (3) (repair 4): his Delete after the press - refused while the check was out - was an act of his after it, so
  // the check's end opens no box over it (with no act after the press it does: P3's sweep); his own next press opens it
  assert.equal(dialog.open, false, 'an act of his after the press cancels that press');
  click({ action: 'sign' });
  await settle(20);
  assert.equal(dialog.open, true, 'his own fresh press opens the box, the lines checked');
  D.endAll('test');
});

test('D609-3: a check that finds a line contradicted draws its item quoting both, and opens no Sign box', async () => {
  reset();
  let state = 'needed';
  const dialog = dialogElement();
  const screen = liveDocument({ '#signDialog': dialog, '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  const item = { id: 'line:fact:retrieval:i1', kind: 'line', label: "You dictated: 'the polyp was retrieved'. This line says: 'Retrieval: not done.'.",
    detail: 'Findings', decided: '', sentence: '', sentences: [], choices: [
      reviewChoice('line_keep', 'Keep the line', { op: 'line_keep', line: 'fact:retrieval:i1', text: 'Retrieval: not done.', check: 9 }),
      reviewChoice('line_remove', 'Remove it', { op: 'line_remove', line: 'fact:retrieval:i1' })] };
  respond = (url, init) => {
    if ((init.method || 'GET') === 'POST') {
      state = 'checking';
      return { status: 200, body: { dictation: DICTATION_ID, draft: 7, state: 'checking', job: 3 } };
    }
    return { status: 200, body: checkDetail(state === 'found'
      ? checkReview('done', { items: [item], open_count: 1, open: [{ id: item.id }] }) : checkReview(state)) };
  };
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  state = 'found';
  timers.advance(3000);
  await settle(20);
  assert.equal(dialog.open, false, 'nothing found open is required for the box');
  assert.match(screen.main.innerHTML, /You dictated: &#x27;the polyp was retrieved&#x27;\. This line says: &#x27;Retrieval: not done\.&#x27;\./);
  assert.match(screen.main.innerHTML, /data-choice="line_keep">Keep the line<\/button>/);
  assert.match(screen.main.innerHTML, /data-choice="line_remove">Remove it<\/button>/);
  click({ action: 'answer', item: item.id, choice: 'line_remove' });
  await settle(20);
  const sent = requests.filter(request => request.url.endsWith('/note')).map(request => JSON.parse(request.body));
  assert.deepEqual(sent, [{ draft: 7, revision: 4, op: { op: 'line_remove', line: 'fact:retrieval:i1' } }], 'Remove sends its own act');
  D.endAll('test');
});

test('D609-4: a poll that fails while the check is out keeps the review and reads again', async () => {
  reset();
  let state = 'checking';
  const dialog = dialogElement();
  const screen = liveDocument({ '#signDialog': dialog, '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  respond = () => ({ status: 200, body: checkDetail(checkReview(state)) });
  await D.openDictation(DICTATION_ID);
  respond = () => ({ status: 503, body: { error: 'The server could not do this just now. Try again in a moment.' } });
  timers.advance(3000);
  await settle(20);
  assert.equal(D.page.screen, 'note', 'the review stays');
  assert.match(screen.main.innerHTML, /Checking the lines you chose/);
  state = 'done';
  respond = () => ({ status: 200, body: checkDetail(checkReview(state)) });
  timers.advance(12000);
  await settle(20);
  assert.doesNotMatch(screen.main.innerHTML, /Checking the lines you chose/, 'read again: the check has ended');
  assert.equal(screen.find('#signButton')[0].attr('disabled'), null);
  D.endAll('test');
});

// --- repair 3: round 3's page findings (SIGN3-1, R3PG-1 to R3PG-5), each ported from its verified reproduction ---------
// A document whose screens' boxes exist only while their screen is drawn, each drawn anew hidden and empty (the real
// DOM), and whose status line follows the drawn markup (the status screen's own "same step" reading).
const R3_BOXES = ['dictateError', 'statusError', 'listError', 'messageError', 'noteError', 'wordsError', 'signedError', 'failedError'];
function r3Screen(patient = '') {
  const screen = formDocument(patient);
  const els = screen.els;
  for (const id of R3_BOXES) els[`#${id}`] = element({ tagName: 'P', hidden: true, textContent: '' });
  els['#statusWords'] = element({ tagName: 'P', textContent: '' });
  const drawn = new Set();
  let html = '';
  let words = null;
  Object.defineProperty(els['#main'], 'innerHTML', { configurable: true, get() { return html; }, set(value) {
    html = String(value);
    drawn.clear();
    for (const id of R3_BOXES) if (html.includes(`id="${id}"`)) { drawn.add(id); Object.assign(els[`#${id}`], { textContent: '', hidden: true }); }
    const match = /id="statusWords"[^>]*>([^<]*)</.exec(html);
    words = match ? match[1] : null;
    els['#statusWords'].textContent = words || '';
    if (html.includes('id="talk"')) els['#talk'].disabled = true;
    if (html.includes('id="finishButton"')) els['#finishButton'].disabled = true;
  } });
  const inner = screen.doc.querySelector;
  screen.doc.querySelector = selector => {
    const id = selector.startsWith('#') ? selector.slice(1) : '';
    if (R3_BOXES.includes(id)) return drawn.has(id) ? els[selector] : null;
    if (selector === '#statusWords') return words === null ? null : els[selector];
    if (selector === '#statusPaused') return null;
    return inner(selector);
  };
  screen.shown = () => R3_BOXES.filter(id => drawn.has(id) && !els[`#${id}`].hidden && String(els[`#${id}`].textContent || ''))
    .map(id => `${id}: ${els[`#${id}`].textContent}`);
  return screen;
}
const NOT_AVAILABLE = { status: 400, body: { error: 'That note type is not available. Choose another.' } };
const BUSY_503 = { status: 503, body: { error: 'The server could not do this just now. Try again in a moment.' } };

async function startFailedOnce(screen) {
  // a new dictation's first take, its start failing for a passing reason: "kept on this page"
  model.ids = [DICTATION_ID];
  let sent = 0;
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' && ++sent === 1 ? 'before' : false);
  hash.value = '#new';
  await D.route();
  await chooseAndTick(screen.els);
  const node = FakeNode.made.at(-1);
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, 20));
  D.talkUp();
  node.feed(tone(48000, 0.5));
  await settle(20);
  held.shift().release({ status: 503, body: { error: 'Try again later.' } });
  await settle(20);
}

test('R3PG-1: a Discard the server refuses never leaves "The recording reached the server" said of a take it let go, and says the loss', async () => {
  reset();
  useModel();
  const row = modelRow(DICTATION_ID, START_KEY);
  model.rows.set(DICTATION_ID, row);
  const screen = r3Screen('');
  doc = screen.doc;
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle(20);
  await takeOn(FakeNode.made.at(-1), 3);
  model.segmentsDown = true;
  doc.hidden = true;
  D.onVisibility();
  await settle(20);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  const serve = respond;
  respond = (url, init) => (url.endsWith('/discard') ? BUSY_503 : serve(url, init));
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  model.segmentsDown = false;
  for (let i = 0; i < 40; i++) { timers.advance(1000); await settle(10); }
  assert.equal(row.segments.size, 0, 'the take was let go by the Discard');
  assert.ok(!screen.shown().some(line => line.includes(D.SENT_AGAIN_TEXT)), '"reached the server" is not said of it');
  assert.ok(screen.shown().some(line => line.includes('What you recorded since it last reached the server was not kept.')),
    'the refused Discard says what it let go');
  D.endAll('test');
});

test('R3PG-2: a loss landing while his list could not be read is shown in the screen drawn, not only the hidden live region', async () => {
  reset();
  useModel();
  const screen = r3Screen('ZZPATIENTZZ Alpha');
  doc = screen.doc;
  await startFailedOnce(screen);
  const serve = respond;
  respond = (url, init) => ((init.method || 'GET') === 'GET' && url === '/api/dictations' ? BUSY_503 : serve(url, init));
  hash.value = '';
  await D.route();
  await settle(20);
  respond = (url, init) => (init.method === 'POST' && url === '/api/dictations' ? NOT_AVAILABLE : serve(url, init));
  for (let i = 0; i < 70; i++) { timers.advance(1000); await settle(10); }
  assert.ok(screen.shown().some(line => /not kept/.test(line)), screen.shown().join(' | '));
  D.endAll('test');
});

test('R3PG-3: a loss said on another dictation\'s Transcribing screen is still said after that screen moves to its next step', async () => {
  reset();
  useModel();
  model.rows.set(SECOND_ID, modelRow(SECOND_ID, KEY_B, { state: 'transcribing' }));
  const screen = r3Screen('ZZPATIENTZZ Alpha');
  doc = screen.doc;
  await startFailedOnce(screen);
  hash.value = '';
  await D.route();
  await settle(20);
  hash.value = `#d/${SECOND_ID}`;
  await D.route();
  await settle(20);
  const serve = respond;
  respond = (url, init) => (init.method === 'POST' && url === '/api/dictations' ? NOT_AVAILABLE : serve(url, init));
  for (let i = 0; i < 70 && !screen.shown().length; i++) { timers.advance(1000); await settle(10); }
  assert.ok(screen.shown().some(line => /not kept/.test(line)), 'said on the Transcribing screen');
  model.rows.get(SECOND_ID).state = 'writing';
  timers.advance(3500);
  await settle(20);
  assert.equal(screen.els['#statusWords'].textContent, 'Writing the note', 'the screen moved on');
  assert.ok(screen.shown().some(line => /not kept/.test(line)), 'and the loss is still said there');
  D.endAll('test');
});

test('R3PG-4: Finish pressed twice while it waits for a pause sends one Finish, drawn off, and arms nothing while it is out', async () => {
  reset();
  useModel();
  const row = modelRow(DICTATION_ID, START_KEY);
  model.rows.set(DICTATION_ID, row);
  const screen = r3Screen('');
  doc = screen.doc;
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle(20);
  await takeOn(FakeNode.made.at(-1), 3);
  model.hold = url => (url.endsWith('/segments') || url.endsWith('/finish') ? 'before' : false);
  doc.hidden = true;
  D.onVisibility();
  await settle(20);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  const first = D.finishDictation();
  await settle(10);
  assert.equal(screen.els['#finishButton'].disabled, true, 'Finish is drawn off while it waits for the pause');
  const second = D.finishDictation();
  await settle(10);
  letGo();  // the piece is stored; one /finish goes out
  await settle(30);
  assert.deepEqual(held.map(entry => entry.url), [`/api/dictations/${DICTATION_ID}/finish`], 'one Finish, not two');
  held.shift().release(BUSY_503);
  await settle(30);
  await first;
  await second;
  assert.equal(screen.els['#finishButton'].disabled, false, 'its failure gives Finish back');
  D.endAll('test');
});

test('R3PG-5: a start in flight when its dictation is discarded on another screen leaves nothing on the server, its answer lost', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID, SECOND_ID, '9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d'];
  let mode = 'lose';
  model.hold = (url, init) => {
    if (!(init.method === 'POST' && url === '/api/dictations')) return false;
    return mode === 'lose' ? 'after' : mode === 'slow' ? 'before' : false;
  };
  const serve = respond;
  respond = (url, init) => {
    const answer = serve(url, init);
    const discarded = /^\/api\/dictations\/([0-9a-f-]{36})\/discard$/.exec(url);
    if (discarded && answer.status === 200) model.rows.delete(discarded[1]);
    return answer;
  };
  const screen = r3Screen('ZZPATIENTZZ Alpha');
  doc = screen.doc;
  hash.value = '#new';
  await D.route();
  await chooseAndTick(screen.els);
  const node = FakeNode.made.at(-1);
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, 2));
  D.talkUp();
  node.feed(tone(48000, 0.5));
  await settle(20);
  mode = 'slow';
  letGo('lost');  // made; its answer lost
  await settle(20);
  timers.advance(2500);  // sent again, slowly
  await settle(20);
  mode = 'pass';
  hash.value = '';
  await D.route();
  await settle(20);
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle(20);
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  letGo('lost');  // the slow start reaches the server after the Discard; its answer is lost
  await settle(20);
  for (let i = 0; i < 300; i++) { timers.advance(1000); await settle(5); }
  assert.deepEqual([...model.rows.values()].filter(row => !row.discarded).map(row => row.id), [],
    'nothing he discarded is on the server');
  D.endAll('test');
});

test('SIGN3-1: a note whose Sign is answering, opened again meanwhile, is read only and says so; its answer redraws it; another note acts freely', async () => {
  for (const other of [false, true]) {
    reset();
    const review = resolved(REVIEW());
    const second = resolved(REVIEW());
    const detailOf = (id, state) => ({ id, state, template: { id: 'gi.colonoscopy', version: 1 }, review: id === DICTATION_ID ? review : second,
      transcript: { machine: null, doctor: { text: 'w' } }, times: { signed: 'Signed 14 Jan 2027, 9:30 PM PST' } });
    let signed = false;
    const dialog = dialogElement();
    const screen = liveDocument({ '#signDialog': dialog, '#signText': element({ tagName: 'P' }) });
    doc = screen.doc;
    respond = (url, init) => {
      if ((init.method || 'GET') === 'POST' && url.endsWith('/sign')) return { hold: true };
      if ((init.method || 'GET') === 'POST') return { status: 200, body: { dictation: SECOND_ID, draft: 7, edits: 1, decisions: 0, open: 0 } };
      if (url === '/api/dictations') return { status: 200, body: { dictations: [] } };
      const id = url.endsWith(SECOND_ID) ? SECOND_ID : DICTATION_ID;
      return { status: 200, body: detailOf(id, id === DICTATION_ID && signed ? 'signed' : 'review') };
    };
    hash.value = `#d/${DICTATION_ID}`;
    await D.route();
    await settle(20);
    click({ action: 'sign' });
    click({ action: 'sign-go' });
    await settle(20);
    hash.value = '';  // Back to his list while the Sign answers
    await D.route();
    await settle(20);
    hash.value = `#d/${other ? SECOND_ID : DICTATION_ID}`;
    await D.route();
    await settle(20);
    const before = requests.filter(request => request.url.endsWith('/note')).length;
    click({ action: 'delete-sentence', sentence: 's1' });
    await settle(20);
    const deletes = requests.filter(request => request.url.endsWith('/note')).length - before;
    if (other) {
      assert.equal(deletes, 1, 'another note\'s act is not held by this Sign');
    } else {
      const reopened = screen.find('button');
      assert.ok(reopened.length > 3 && reopened.every(button => button.attr('disabled') !== null), 'the reopened note is read only');
      assert.equal(deletes, 0, 'its Delete is not sent');
      assert.equal(screen.state.error.noteError, 'This note is being signed. Wait for the signature to finish.', 'and that is said');
      signed = true;
      held.shift().release({ status: 200, body: { dictation: DICTATION_ID, signature: 'x', state: 'signed', text_sha256: 'y', files: [] } });
      await settle(30);
      assert.equal(D.page.screen, 'signed', 'the Sign\'s answer redraws the note opened again');
    }
    D.endAll('test');
  }
});

test('the attack\'s F3: on a question he answered, a one-click button says it puts its line instead of his', () => {
  reset();
  const answered = D.factsView({ facts: [{ ...RETRIEVAL_FACT, state: 'answered', reason: 'not_done',
    choices: ['typed', 'not_done', 'not_applicable'],
    lines: { not_done: 'Retrieval: not done.', not_applicable: 'Retrieval: not applicable.' } }] });
  assert.match(answered, /Your answer: “Retrieval: not done\.”/);
  assert.match(answered, />Instead: Retrieval: not applicable\.<\/button>/, 'it replaces his line, and says so');
  assert.doesNotMatch(answered, />Add: /);
});

// --- repair 3's own attack on the page (laneINT2/REVIEW-REPAIR-3.md section 4), each lens probe turned around ----------
async function at(value) {
  hash.value = value;
  await D.route();
  await settle(20);
}

// Two notes in review, every Sign held until the test answers it; a read may be held too
function twoNotes({ holdRead = () => false } = {}) {
  const reviews = { [DICTATION_ID]: resolved(REVIEW()), [SECOND_ID]: resolved(REVIEW()) };
  const signed = new Set();
  const detailOf = id => ({ id, state: signed.has(id) ? 'signed' : 'review', template: { id: 'gi.colonoscopy', version: 1 },
    review: reviews[id], transcript: { machine: null, doctor: { text: 'w' } }, times: { signed: 'Signed 14 Jan 2027, 9:30 PM PST' } });
  const screen = liveDocument({ '#signDialog': dialogElement(), '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  respond = (url, init) => {
    const method = init.method || 'GET';
    if (method === 'POST' && url.endsWith('/sign')) return { hold: true };
    if (method === 'POST') return { status: 200, body: { draft: 7, edits: 1, decisions: 0, open: 0 } };
    if (url === '/api/dictations') return { status: 200, body: { dictations: [] } };
    if (holdRead(url)) return { hold: true };
    return { status: 200, body: detailOf(url.includes(SECOND_ID) ? SECOND_ID : DICTATION_ID) };
  };
  return { screen, signed, detailOf };
}
const enabledOf = screen => screen.find('button').filter(button => button.attr('disabled') === null);
const notesSent = id => requests.filter(request => request.url === `/api/dictations/${id}/note`).length;

test('R3AP-1: every note whose Sign is answering is held, not only the last one signed', async () => {
  reset();
  const { screen } = twoNotes();
  await at(`#d/${DICTATION_ID}`);
  click({ action: 'sign' });
  click({ action: 'sign-go' });
  await settle(20);
  await at('');
  await at(`#d/${SECOND_ID}`);
  click({ action: 'sign' });
  click({ action: 'sign-go' });
  await settle(20);
  await at('');
  await at(`#d/${DICTATION_ID}`);  // the first note, its own Sign still out
  assert.equal(enabledOf(screen).length, 0, 'drawn read only');
  const before = notesSent(DICTATION_ID);
  click({ action: 'delete-sentence', sentence: 's1' });
  await settle(20);
  assert.equal(notesSent(DICTATION_ID), before, 'its act is not sent');
  D.endAll('test');
});

test('R3AP-2: a note opened again whose read is still out when its Sign answers shows the signature, never a review', async () => {
  for (const outcome of ['signed', 'refused']) {
    reset();
    let holdNext = false;
    const { screen, signed, detailOf } = twoNotes({ holdRead: url => {
      if (!(holdNext && url === `/api/dictations/${DICTATION_ID}`)) return false;
      holdNext = false;
      return true;
    } });
    await at(`#d/${DICTATION_ID}`);
    click({ action: 'sign' });
    click({ action: 'sign-go' });
    await settle(20);
    await at('');
    holdNext = true;
    hash.value = `#d/${DICTATION_ID}`;
    const routing = D.route();
    await settle(20);
    const read = held.find(entry => entry.method === 'GET');
    const sign = held.find(entry => entry.url.endsWith('/sign'));
    held.length = 0;
    const before = detailOf(DICTATION_ID);  // the read the server answered before the Sign committed: a review
    if (outcome === 'signed') signed.add(DICTATION_ID);
    sign.release(outcome === 'signed' ? { status: 200, body: { dictation: DICTATION_ID, signature: 'x', state: 'signed', text_sha256: 'y', files: [] } }
      : { status: 409, body: { error: 'The note changed since this page loaded. Reload the page and check it again.', details: { refusal: 'changed' } } });
    await settle(20);
    read.release({ status: 200, body: before });  // that older read answers after the Sign's
    await routing;
    await settle(20);
    if (outcome === 'signed') {
      assert.equal(D.page.screen, 'signed', 'the signature is shown, never the older read\'s review');
    } else {
      assert.ok(Object.values(screen.state.error).includes('The note changed since this page loaded. Reload the page and check it again.'),
        'the Sign\'s refusal is said');
    }
    D.endAll('test');
  }
});

test('R3AP-3: a Discard the server refused is never carried out later by another screen\'s start', async () => {
  for (const startAnswer of ['answer', 'lost']) {
    reset();
    useModel();
    model.ids = [DICTATION_ID, SECOND_ID, '9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d'];
    let mode = 'lose';
    let refuse = false;
    model.hold = (url, init) => {
      if (!(init.method === 'POST' && url === '/api/dictations')) return false;
      return mode === 'lose' ? 'after' : mode === 'slow' ? 'before' : false;
    };
    const serve = respond;
    respond = (url, init) => {
      const discarded = /^\/api\/dictations\/([0-9a-f-]{36})\/discard$/.exec(url);
      if (refuse && discarded) return BUSY_503;
      const answer = serve(url, init);
      if (discarded && answer.status === 200) model.rows.delete(discarded[1]);
      return answer;
    };
    const screen = r3Screen('ZZPATIENTZZ Alpha');
    doc = screen.doc;
    hash.value = '#new';
    await D.route();
    await chooseAndTick(screen.els);
    const node = FakeNode.made.at(-1);
    node.feed(tone(48000, 0.6));
    D.talkDown();
    node.feed(tone(48000, 2));
    D.talkUp();
    node.feed(tone(48000, 0.5));
    await settle(20);
    mode = 'slow';
    letGo('lost');
    await settle(20);
    timers.advance(2500);
    await settle(20);
    mode = 'pass';
    await at('');
    await at(`#d/${DICTATION_ID}`);
    refuse = true;
    click({ action: 'discard' });
    click({ action: 'discard-go' });
    await settle(20);
    refuse = false;
    assert.ok(model.rows.has(DICTATION_ID), 'refused: the dictation stays');
    letGo(startAnswer);
    await settle(20);
    for (let i = 0; i < 300; i++) { timers.advance(1000); await settle(5); }
    assert.ok(model.rows.has(DICTATION_ID), 'nothing discards it later, unasked');
    D.endAll('test');
  }
});

test('R3AP-4: a loss of a screen he left is shown on the "Dictation removed" screen drawn over a removed dictation', async () => {
  reset();
  useModel();
  model.rows.set(SECOND_ID, modelRow(SECOND_ID, KEY_B, { state: 'transcribing' }));
  const screen = r3Screen('ZZPATIENTZZ Alpha');
  doc = screen.doc;
  await startFailedOnce(screen);
  model.hold = (url, init) => (init.method === 'POST' && url === '/api/dictations' ? 'before' : false);
  timers.advance(2500);
  await settle(20);
  await at('');
  await at(`#d/${SECOND_ID}`);
  model.rows.get(SECOND_ID).discarded = true;  // discarded in another tab: the poll answers 404
  timers.advance(3500);
  await settle(30);
  assert.match(screen.els['#main'].innerHTML, /Dictation removed/);
  const start = held.find(entry => entry.url === '/api/dictations');
  held.splice(held.indexOf(start), 1);
  start.release(NOT_AVAILABLE);
  await settle(30);
  assert.ok(screen.shown().some(line => /not kept/.test(line)), screen.shown().join(' | '));
  D.endAll('test');
});

test('R3AP-5, R3AP-7: while a Finish is out, no screen of its dictation arms or offers Finish', async () => {
  reset();
  useModel();
  const row = modelRow(DICTATION_ID, START_KEY);
  model.rows.set(DICTATION_ID, row);
  const screen = r3Screen('');
  doc = screen.doc;
  await at(`#d/${DICTATION_ID}`);
  await takeOn(FakeNode.made.at(-1), 2);
  model.hold = url => (url.endsWith('/finish') ? 'before' : false);
  const finishing = D.finishDictation();
  await settle(40);
  assert.deepEqual(held.map(entry => entry.url), [`/api/dictations/${DICTATION_ID}/finish`]);
  await at('');
  await at(`#d/${DICTATION_ID}`);  // the same dictation again: lane A still says recording
  FakeNode.made.at(-1)?.feed(tone(48000, 0.6));
  await settle(10);
  assert.ok(!(D.page.recorder && D.page.recorder.armed), 'no microphone armed while its Finish is out');
  const second = D.finishDictation();
  await settle(20);
  assert.equal(requests.filter(request => request.url.endsWith('/finish')).length, 1, 'one Finish, from any screen');
  letGo();
  await settle(30);
  await finishing;
  await second;
  D.endAll('test');

  // R3AP-7: the pause it waited for ended, its /finish out: Finish stays off
  reset();
  useModel();
  model.rows.set(DICTATION_ID, modelRow(DICTATION_ID, START_KEY));
  const again = r3Screen('');
  doc = again.doc;
  await at(`#d/${DICTATION_ID}`);
  await takeOn(FakeNode.made.at(-1), 3);
  model.hold = url => (url.endsWith('/segments') || url.endsWith('/finish') ? 'before' : false);
  doc.hidden = true;
  D.onVisibility();
  await settle(20);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  const first = D.finishDictation();
  await settle(10);
  letGo();  // the piece is stored; /finish goes out and waits
  await settle(30);
  assert.equal(again.els['#finishButton'].disabled, true, 'Finish stays off while its /finish is out');
  letGo();
  await settle(20);
  await first;
  D.endAll('test');
});

test('R3AP-6: a piece answered 2xx in a way the page cannot read is not counted stored, and is sent again', async () => {
  reset();
  useModel();
  const row = modelRow(DICTATION_ID, START_KEY);
  model.rows.set(DICTATION_ID, row);
  const screen = r3Screen('');
  doc = screen.doc;
  await at(`#d/${DICTATION_ID}`);
  await takeOn(FakeNode.made.at(-1), 3);
  model.segmentsDown = true;
  doc.hidden = true;
  D.onVisibility();
  await settle(20);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  const serve = respond;
  respond = (url, init) => (url.endsWith('/segments') ? { status: 200, html: true } : serve(url, init));
  for (let i = 0; i < 40; i++) { timers.advance(1000); await settle(10); }
  assert.ok(!screen.shown().some(line => line.includes('The recording reached the server. You can go on.')), screen.shown().join(' | '));
  respond = serve;
  model.segmentsDown = false;
  for (let i = 0; i < 40 && !row.segments.size; i++) { timers.advance(1000); await settle(10); }
  assert.equal(row.segments.size, 1, 'sent again, and stored when lane A answers it');
  D.endAll('test');
});

test('LC6-A: the check\'s end opens no Sign box over a drawing that changed while it was out', async () => {
  reset();
  let state = 'needed';
  let patient = 'Patient: ZZPATIENTZZ Synthetic';
  const dialog = dialogElement();
  const screen = liveDocument({ '#signDialog': dialog, '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  respond = (url, init) => {
    if ((init.method || 'GET') === 'POST') {
      state = 'checking';
      return { status: 200, body: { dictation: DICTATION_ID, draft: 7, state: 'checking', job: 3 } };
    }
    const review = checkReview(state);
    review.lines = review.lines.map(line => (line.field === 'patient' ? { ...line, text: patient } : line));
    return { status: 200, body: checkDetail(review) };
  };
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  state = 'done';
  patient = 'Patient: ZZOTHERZZ Synthetic';  // another tab's [Edit] of a typed field while the check was out
  timers.advance(3000);
  await settle(20);
  assert.equal(dialog.open, false, 'the drawing his Sign was pressed on changed: no box opens over the new one');
  D.endAll('test');
});

// --- repair 4 (laneINT2/REVIEW-REPAIR-4.md; D619): round 4's page findings, each failing first on e68e17f1d, and the ------
// sweeps of the lead's principles - (3) the Sign box opens only from his own press, over its drawing, with nothing else
// open or pending; (4) a refused act is never carried out later; (5) a check never blocks without end
function heldOut(predicate) {
  const at = held.findIndex(entry => predicate(entry.url, entry.method));
  assert.ok(at >= 0, 'the request is held');
  return held.splice(at, 1)[0];
}
const CHECKING_ANSWER = { status: 200, body: { dictation: DICTATION_ID, draft: 7, state: 'checking', job: 3 } };
const WHILE_CHECKING = 'The lines you chose are being checked. You can discard it when this ends.';
const REFUSED_WHILE_CHECKING = { status: 409, body: { error: WHILE_CHECKING, details: { refusal: 'discard_while_checking' } } };
const enabledActions = screen => screen.find('button').filter(button => button.attr('disabled') === null).map(button => button.attr('data-action'));
const LISTENING_AND_LEAVING = ['list', 'play-all', 'play-entry', 'play-kept'];

// checkReview()'s note as lane A serves it, the check of its lines in `flow.state` ('needed', 'checking', 'done'), lane A's
// processing job of it `flow.job`, the loop's beat `flow.responding`; Sign's check-lines held until flow.released(), a note
// act held while `holdAct`, a Discard answered by `discard`
function signFlow({ discard = () => ({ status: 200, body: { id: DICTATION_ID, discarded: true } }), facts = [], job = 'running',
  responding = true, extra = {}, holdAct = false } = {}) {
  const flow = { state: 'needed', job, responding, dialog: dialogElement(), discardDialog: dialogElement() };
  flow.screen = liveDocument({ '#signDialog': flow.dialog, '#signText': element({ tagName: 'P' }), '#discardDialog': flow.discardDialog,
    '#discardText': element({ tagName: 'P' }), ...extra });
  doc = flow.screen.doc;
  flow.detail = () => ({ ...checkDetail(checkReview(flow.state, { facts })), processing: {
    job: flow.state === 'checking' ? { kind: 'check_lines', state: flow.job } : null, responding: flow.responding } });
  respond = (url, init) => {
    const method = init.method || 'GET';
    if (method === 'POST' && url.endsWith('/check-lines')) {
      flow.state = 'checking';
      return { hold: true, served: CHECKING_ANSWER };
    }
    if (method === 'POST' && url.endsWith('/discard')) return discard(url, init);
    if (method === 'POST' && url.endsWith('/note')) {
      const done = { status: 200, body: { dictation: DICTATION_ID, draft: 7, edits: 1, decisions: 0, open: 0 } };
      return holdAct ? { hold: true, served: done } : done;
    }
    if (url === `/api/dictations/${DICTATION_ID}`) return { status: 200, body: flow.detail() };
    return { status: 200, body: { dictations: [] } };
  };
  flow.released = async () => {
    const entry = heldOut(url => url.endsWith('/check-lines'));
    entry.release(entry.answer.served);
    await settle(20);
  };
  flow.ended = async () => {
    flow.state = 'done';
    timers.advance(3000);
    await settle(20);
  };
  return flow;
}

test('R4B-PG-1: Discard pressed after Sign - the check\'s end never opens the Sign box over his Discard box, and his click discards', async () => {
  reset();
  const flow = signFlow();
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  click({ action: 'discard' });  // the button beside Sign, on while Sign's check is asked
  assert.equal(flow.discardDialog.open, true, 'his Discard box is open');
  await flow.released();  // the review is drawn read only; his box stays open
  await flow.ended();
  assert.equal(flow.dialog.open, false, 'no Sign box over his Discard box: he acted after his press');
  click({ action: 'discard-go' });
  await settle(20);
  assert.deepEqual(requests.filter(r => r.method === 'POST').map(r => r.url.split('/').pop()), ['check-lines', 'discard'],
    'his click aimed at Discard discards; nothing is signed');
  D.endAll('test');
});

test('R4B-PG-2: a Discard refused after Sign cancels that press - no Sign box at the check\'s end, and his fresh press opens it', async () => {
  reset();
  const flow = signFlow({ discard: () => REFUSED_WHILE_CHECKING });
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  click({ action: 'discard' });
  await flow.released();
  click({ action: 'discard-go' });
  await settle(20);
  assert.equal(flow.screen.state.error.noteError, WHILE_CHECKING, 'the refusal is said');
  await flow.ended();
  assert.equal(flow.dialog.open, false, 'his Discard came after his press: the check\'s end asks him to sign nothing');
  click({ action: 'sign' });
  await settle(20);
  assert.equal(flow.dialog.open, true, 'his own fresh press opens the box');
  D.endAll('test');
});

test('R4B-PG-5: a refusal said while the check is out stays said through its polls, and goes with the check', async () => {
  reset();
  const flow = signFlow({ discard: () => REFUSED_WHILE_CHECKING });
  const noteError = () => flow.screen.find('#noteError')[0];
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  click({ action: 'discard' });
  await flow.released();
  click({ action: 'discard-go' });
  await settle(20);
  assert.equal(noteError().attr('hidden'), null, 'said');
  for (let poll = 0; poll < 3; poll++) {
    timers.advance(3000);
    await settle(20);
  }
  assert.match(flow.screen.main.innerHTML, /id="lineCheck" role="status">Checking/, 'the check is still out');
  assert.equal(noteError().attr('hidden'), null, 'still said after three polls');
  assert.equal(flow.screen.state.error.noteError, WHILE_CHECKING);
  await flow.ended();
  assert.notEqual(noteError().attr('hidden'), null, 'gone with the check it was about');
  D.endAll('test');
});

test('R4B-PG-4, D4BFAIL-1, D619 (5): a check no thread has taken up says it waits, and how long; Discard, Play and leaving stay open', async () => {
  const PAUSED = 'Waiting for the dictation service. It continues when it is back; nothing is lost.';
  const QUEUED = 'Waiting for the dictation service to check the lines you chose.';
  const LIMIT = 'If they are not checked within 22 minutes, you confirm each line yourself.';  // D622: 1,320 s
  const LOST_LIMIT = 'If the check has not ended within 15 minutes, you confirm each line yourself.';  // the attack's C-1
  const SILENT_LIMIT = 'If they are not checked within 2 minutes, you confirm each line yourself.';  // D624: 120 s
  // D5FAIL-3 of round 5 (D627): a check already taken up promises nothing a restart would break
  const SERVICE_WAIT = 'Waiting for the dictation service.';
  for (const [job, responding, words, discardOpen] of [
    ['queued', false, `${PAUSED} ${SILENT_LIMIT}`, true], ['queued', null, `${PAUSED} ${SILENT_LIMIT}`, true],
    ['queued', true, `${QUEUED} ${LIMIT}`, true],
    ['running', false, `${SERVICE_WAIT} ${LOST_LIMIT}`, true], ['running', null, `${SERVICE_WAIT} ${LOST_LIMIT}`, true],
    ['running', true, null, false]]) {
    const where = `a check ${job}, the service ${responding ? 'beating' : responding === null ? 'never beat' : 'silent'}`;
    reset();
    const flow = signFlow({ job, responding });
    flow.state = 'checking';
    await D.openDictation(DICTATION_ID);
    for (let poll = 0; poll < 4; poll++) {
      timers.advance(3000);
      await settle(10);
    }
    const said = /<p class="note" id="checkWaits">([^<]*)<\/p>/.exec(flow.screen.main.innerHTML);
    assert.equal(said ? unescapeHtml(said[1]) : null, words, where);
    const on = new Set(enabledActions(flow.screen));
    assert.ok(on.has('play-all') && on.has('list'), `${where}: Play and leaving stay open`);
    assert.equal(on.has('discard'), discardOpen, `${where}: Discard open exactly while the server takes it`);
    assert.deepEqual([...on].filter(action => !LISTENING_AND_LEAVING.includes(action) && action !== 'discard'), [],
      `${where}: everything else waits for the check`);
    if (discardOpen) {
      click({ action: 'discard' });
      click({ action: 'discard-go' });
      await settle(20);
      assert.ok(requests.some(r => r.method === 'POST' && r.url.endsWith('/discard')), `${where}: his Discard is sent`);
    }
    D.endAll('test');
  }
});

test('R4B-PG-7: what he typed in a box opened while Sign\'s check was asked is kept through the check\'s redraws', async () => {
  reset();
  const box = { value: '', focus() {} };
  const flow = signFlow({ extra: { '#lineEdit': box } });
  const drawnBox = () => /<textarea id="lineEdit"[^>]*>([^<]*)<\/textarea>/.exec(flow.screen.main.innerHTML)?.[1];
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  click({ action: 'edit-sentence', sentence: 's1' });
  await settle(5);
  assert.equal(drawnBox(), 'There was perforation.');
  box.value = 'ZZTYPEDZZ There was no perforation.';  // he types
  await flow.released();
  assert.equal(drawnBox(), 'ZZTYPEDZZ There was no perforation.', 'kept through the check\'s first read');
  await flow.ended();
  assert.equal(drawnBox(), 'ZZTYPEDZZ There was no perforation.', 'and through its end');
  assert.equal(flow.dialog.open, false, 'his Edit came after his press: no Sign box');
  click({ action: 'save-line' });
  await settle(20);
  const sent = requests.filter(r => r.url.endsWith('/note')).map(r => JSON.parse(r.body).op);
  assert.deepEqual(sent, [{ op: 'edit', sentence: 's1', text: 'ZZTYPEDZZ There was no perforation.' }], 'his words are what he saves');
  D.endAll('test');
});

test('R4B-PG-8: an act answered after the check is out never turns Sign on', async () => {
  reset();
  const flow = signFlow({ holdAct: true });
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  click({ action: 'delete-sentence', sentence: 's2' });  // sent while Sign's check is asked
  await settle(5);
  await flow.released();  // the check-lines answer first: the check is out
  const act = heldOut(url => url.endsWith('/note'));
  act.release(act.answer.served);  // then his act's
  await settle(20);
  assert.equal(flow.screen.find('#signButton')[0].attr('disabled'), '', 'Sign stays off while the check is out');
  assert.deepEqual(enabledActions(flow.screen).filter(action => !LISTENING_AND_LEAVING.includes(action)), [],
    'nothing but Play and leaving while the check is out');
  D.endAll('test');
});

test('D619 (3) sweep: after his Sign press every act of his cancels it, in either window - the check\'s end opens a box only for a press that stands', async () => {
  const ACTS = [
    ['no act (his press stands)', null],
    ['Discard pressed, its box kept', [{ action: 'discard' }, { action: 'discard-cancel' }]],
    ['Discard pressed, its box left open', [{ action: 'discard' }]],
    ['Discard refused', [{ action: 'discard' }, { action: 'discard-go' }]],
    ['an Edit opened and cancelled', [{ action: 'edit-sentence', sentence: 's1' }, { action: 'cancel-line' }]],
    ['a Delete', [{ action: 'delete-sentence', sentence: 's2' }]],
    ['a typed field\'s Edit opened and cancelled', [{ action: 'edit-typed', field: 'patient' }, { action: 'cancel-line' }]],
    ['a one-click answer', [{ action: 'answer-fact', fact: 'fact:retrieval:i1', choice: 'not_done' }]],
    ['his dictations, then this note again', 'leave'],
    ['playing his dictation (not an act on the note)', [{ action: 'play-all' }]],
  ];
  for (const when of ['while Sign\'s check is asked', 'while the check is out']) {
    for (const [name, acts] of ACTS) {
      reset();
      const flow = signFlow({ facts: [RETRIEVAL_FACT], discard: () => REFUSED_WHILE_CHECKING });
      await D.openDictation(DICTATION_ID);
      click({ action: 'sign' });
      await settle(20);
      if (when === 'while the check is out') await flow.released();
      if (acts === 'leave') {
        await at('');
        await at(`#d/${DICTATION_ID}`);
      } else {
        for (const dataset of acts || []) {
          click(dataset);
          await settle(5);
        }
      }
      if (when !== 'while the check is out') await flow.released();
      await flow.ended();
      timers.advance(3000);
      await settle(10);
      const stands = acts === null || name.startsWith('playing');
      assert.equal(flow.dialog.open, stands, `${name}, ${when}`);
      D.endAll('test');
    }
  }
});

// R3AP-3's start (a new dictation's first take, its start answered lost - the dictation made - and its repeat held before
// the server), and the doctor at that dictation reopened from his list; a served Discard removes its row (lane A's)
async function reopenedWhileItsStartIsOut() {
  useModel();
  model.ids = [DICTATION_ID, SECOND_ID, '9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d'];
  const race = { mode: 'lose', hold: () => false, served: [] };
  model.hold = (url, init) => {
    if (init.method === 'POST' && url === '/api/dictations') return race.mode === 'lose' ? 'after' : race.mode === 'slow' ? 'before' : false;
    return race.hold(url, init);
  };
  const serve = respond;
  respond = (url, init) => {
    const discarded = /^\/api\/dictations\/([0-9a-f-]{36})\/discard$/.exec(url);
    const answer = serve(url, init);
    if (discarded && answer.serve) {  // held before the server: it acts only when served
      const later = answer.serve;
      answer.serve = () => {
        const done = later();
        if (done.status === 200) race.served.push(model.rows.delete(discarded[1]) && discarded[1]);
        return done;
      };
    }
    const status = answer && (answer.served ? answer.served.status : answer.status);
    if (discarded && status === 200) race.served.push(model.rows.delete(discarded[1]) && discarded[1]);
    return answer;
  };
  race.screen = r3Screen('ZZPATIENTZZ Alpha');
  doc = race.screen.doc;
  hash.value = '#new';
  await D.route();
  await chooseAndTick(race.screen.els);
  const node = FakeNode.made.at(-1);
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, 2));
  D.talkUp();
  node.feed(tone(48000, 0.5));
  await settle(20);
  race.mode = 'slow';
  letGo('lost');
  await settle(20);
  timers.advance(2500);
  await settle(20);
  race.mode = 'pass';
  await at('');
  await at(`#d/${DICTATION_ID}`);
  return race;
}

const startOut = (url, method) => method === 'POST' && url === '/api/dictations';
const discardOut = url => url.endsWith('/discard');
async function minutes(count) {
  for (let i = 0; i < count * 60; i++) {
    timers.advance(1000);
    await settle(5);
  }
}

test('R4B-PG-3: a start answering while his Discard is out waits for its answer - refused, nothing discards the dictation later', async () => {
  reset();
  const race = await reopenedWhileItsStartIsOut();
  let discards = 0;
  race.hold = (url, init) => (init.method === 'POST' && discardOut(url) && ++discards === 1 ? 'before' : false);
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  const start = heldOut(startOut);
  start.release(start.answer.serve());  // the first screen's start answers while his Discard is out
  await settle(20);
  assert.equal(requests.filter(r => discardOut(r.url)).length, 1, 'nothing discards it while his Discard is out');
  heldOut(discardOut).release(BUSY_503);  // his Discard refused
  await settle(20);
  await minutes(5);
  assert.ok(model.rows.has(DICTATION_ID), 'refused: the dictation stays');
  assert.equal(requests.filter(r => discardOut(r.url)).length, 1, 'and no late, queued or retried Discard carries it out');
  assert.ok(race.screen.shown().some(line => line.includes('The server could not do this just now')), 'he is told it was refused');
  D.endAll('test');
});

test('R4B-PG-6: a Discard carried out whose answer was lost is not taken for refused - the start made anew is discarded late', async () => {
  reset();
  const race = await reopenedWhileItsStartIsOut();
  let discards = 0;
  race.hold = (url, init) => (init.method === 'POST' && discardOut(url) && ++discards === 1 ? 'after' : false);
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  heldOut(discardOut).release('offline');  // the server carried it out; its answer never came
  await settle(20);
  assert.ok(!model.rows.has(DICTATION_ID), 'carried out on the server');
  const start = heldOut(startOut);
  start.release(start.answer.serve());  // the slow repeat reaches the server: a dictation made anew under his key
  await settle(20);
  await minutes(5);
  assert.deepEqual([...model.rows.keys()], [], 'the dictation made anew after his Discard is discarded too');
  D.endAll('test');
});

test('D619 (4) sweep: a Discard the server refused is never carried out later, in any order of the answers; one carried out is never taken back', async () => {
  const CASES = [
    // [name, his Discard held as, how its answer comes, the start's answer before it, how the start answers, stays]
    ['refused at once, then the start answers', false, null, false, 'answer', true],
    ['the start answers while his Discard is out, then it is refused', 'before', BUSY_503, true, 'answer', true],
    ['the start\'s answer lost while his Discard is out, then it is refused', 'before', BUSY_503, true, 'offline', true],
    ['his Discard\'s answer never came, the server did nothing', 'before', 'offline', false, 'answer', true],
    ['a proxy\'s page in place of his Discard\'s answer, the server did nothing', 'before', { status: 504, html: true, body: {} }, false, 'answer', true],
    ['his Discard carried out, its answer lost, then the start answers', 'after', 'offline', false, 'answer', false],
  ];
  for (const [name, holdAs, hisAnswer, startFirst, startAnswer, stays] of CASES) {
    reset();
    const race = await reopenedWhileItsStartIsOut();
    let discards = 0;
    if (holdAs) race.hold = (url, init) => (init.method === 'POST' && discardOut(url) && ++discards === 1 ? holdAs : false);
    else {  // refused at once, by lane A itself: its JSON 503, nothing done
      const inner = respond;
      let refusedOnce = false;
      respond = (url, init) => {
        if (!refusedOnce && init.method === 'POST' && discardOut(url)) {
          refusedOnce = true;
          return BUSY_503;
        }
        return inner(url, init);
      };
    }
    click({ action: 'discard' });
    click({ action: 'discard-go' });
    await settle(20);
    const letStart = async () => {
      const start = heldOut(startOut);
      if (startAnswer === 'offline') start.release('offline');
      else start.release(start.answer.serve());
      await settle(20);
    };
    if (startFirst) await letStart();
    if (holdAs) {
      const his = heldOut(discardOut);
      his.release(hisAnswer === 'offline' ? 'offline' : holdAs === 'after' ? his.answer.served : hisAnswer);
      await settle(20);
    }
    if (!startFirst) await letStart();
    await minutes(5);
    if (stays) {
      assert.ok(model.rows.has(DICTATION_ID), `${name}: refused, the dictation stays`);
      assert.equal(race.served.length, 0, `${name}: no Discard reached the server`);
    } else {
      assert.deepEqual([...model.rows.keys()], [], `${name}: carried out, and the dictation made anew discarded late`);
    }
    D.endAll('test');
  }
});

// --- repair 4's own attack on the page (laneINT2/REVIEW-REPAIR-4.md section 4): lens B's and lens C's probes, ported as
// they ran (each asserts the claim it broke on 351caec83; renamed ATTACK, their console output silenced) -----------
// ===================== lens sign (repair 4's attack, lens B): probes ======================================================
// reset() predates repair 4 and leaves its own fields: each probe starts them clean
function lensReset() {
  reset();
  Object.assign(D.page, { lineCheck: null, editingDrawn: null, checkSaid: null, discardsOut: 0, signingNow: new Set(), reads: 0,
    finishingKeys: new Set() });
}
// a browser's document.querySelectorAll('dialog'): every dialog of page.html (signDialog, discardDialog, idleDialog) - the
// harness's liveDocument answers none, so dialogOpen() is always false there
function browserDialogs(flow, idle = dialogElement()) {
  const doc_ = flow.screen.doc;
  const inner = doc_.querySelectorAll;
  doc_.querySelectorAll = selector => (selector === 'dialog' ? [flow.dialog, flow.discardDialog, idle] : inner(selector));
  return idle;
}
// what he types into the box drawn open: the drawn element's own value, as a browser keeps it (gone with a redraw)
function typeInto(screen, words) {
  const el = screen.find('#lineEdit')[0];
  assert.ok(el, 'a box is drawn');
  el.attrs.value = words;
}
const boxDrawn = screen => {
  const m = /<textarea id="lineEdit"[^>]*>([^<]*)<\/textarea>/.exec(screen.main.innerHTML);
  return m ? unescapeHtml(m[1]) : null;
};
const signOn = screen => screen.find('#signButton')[0]?.attr('disabled') === null;
const noteRead = (url, method) => method === 'GET' && url === `/api/dictations/${DICTATION_ID}`;
const posts = () => requests.filter(r => r.method === 'POST').map(r => r.url.split('/').pop());

test('ATTACK S1 (claim 4): an act answered while Sign\'s check is asked, its read overtaken by the check-lines read - Sign on while the check is out', async () => {
  lensReset();
  const flow = signFlow({ holdAct: true });
  await D.openDictation(DICTATION_ID);
  assert.equal(signOn(flow.screen), true, 'Sign on before the press');
  const inner = respond;
  respond = (url, init) => {  // from here every read of the note waits until released
    const answer = inner(url, init);
    return noteRead(url, init.method || 'GET') ? { hold: true, served: answer } : answer;
  };
  click({ action: 'sign' });  // his press: check-lines held (acting 1)
  await settle(10);
  click({ action: 'delete-sentence', sentence: 's2' });  // an act while Sign's check is asked (acting 2)
  await settle(10);
  const act = heldOut(url => url.endsWith('/note'));
  act.release(act.answer.served);  // his act answered first: its read (#1) goes out
  await settle(10);
  const check = heldOut(url => url.endsWith('/check-lines'));
  check.release(check.answer.served);  // then Sign's check-lines: acting 1, its read (#2) goes out
  await settle(10);
  const read1 = heldOut(noteRead);
  read1.release(read1.answer.served);  // read #1 lands, overtaken by read #2: draws nothing; noteAct's finally - offerSign
  await settle(10);
  const on = signOn(flow.screen);
  void (`S1 observed: server check state=${flow.state}; Sign button enabled=${on}; acting=${D.page.acting}; `
    + `page.dictation check=${D.lineCheckOf(D.page.dictation?.review)}; drawn says "${/id="lineCheck">([^<]*)</.exec(flow.screen.main.innerHTML)?.[1]}"`);
  click({ action: 'sign' });  // a click on that Sign
  await settle(10);
  void (`S1 observed: POSTs after a click on it: ${JSON.stringify(posts())}; lineCheck set=${Boolean(D.page.lineCheck)}`);
  assert.equal(on, false, 'claim 4: Sign is never on while the check of the lines is out');
  D.endAll('test');
});

test('ATTACK S2 (claim 5): a box opened while an act is out, typed in - that act\'s answer redraws the note without his box or words', async () => {
  lensReset();
  const flow = signFlow({ holdAct: true });
  flow.state = 'none';
  await D.openDictation(DICTATION_ID);
  click({ action: 'delete-sentence', sentence: 's2' });  // an act out (only Sign waits for it)
  await settle(5);
  click({ action: 'edit-sentence', sentence: 's1' });  // he opens s1's box meanwhile
  await settle(5);
  assert.equal(boxDrawn(flow.screen), 'There was perforation.');
  typeInto(flow.screen, 'ZZTYPEDZZ There was no perforation.');
  const act = heldOut(url => url.endsWith('/note'));
  act.release(act.answer.served);
  await settle(20);
  void (`S2 observed: box drawn after the act's answer=${JSON.stringify(boxDrawn(flow.screen))}; page.editing=${JSON.stringify(D.page.editing)}`);
  assert.equal(boxDrawn(flow.screen), 'ZZTYPEDZZ There was no perforation.', 'claim 5: what he typed is kept through an act\'s answer');
  D.endAll('test');
});

test('ATTACK S2b (claim 5): his Save refused for a passing reason - the redraw drops his box and every word he typed', async () => {
  lensReset();
  const flow = signFlow();
  flow.state = 'none';
  const inner = respond;
  respond = (url, init) => ((init.method === 'POST' && url.endsWith('/note')) ? BUSY_503 : inner(url, init));
  await D.openDictation(DICTATION_ID);
  click({ action: 'edit-sentence', sentence: 's1' });
  await settle(5);
  typeInto(flow.screen, 'ZZTYPEDZZ There was no perforation, the caecum was reached.');
  click({ action: 'save-line' });
  await settle(20);
  void (`S2b observed: said="${flow.screen.state.error.noteError}"; box drawn=${JSON.stringify(boxDrawn(flow.screen))}; page.editing=${JSON.stringify(D.page.editing)}`);
  assert.equal(boxDrawn(flow.screen), 'ZZTYPEDZZ There was no perforation, the caecum was reached.', 'claim 5: his words survive the refusal\'s redraw');
  D.endAll('test');
});

test('ATTACK S3a: Discard\'s box closed by Escape before his press - his press stands, yet the check\'s end opens no box', async () => {
  lensReset();
  const flow = signFlow();
  browserDialogs(flow);
  await D.openDictation(DICTATION_ID);
  click({ action: 'discard' });
  assert.equal(flow.discardDialog.open, true);
  flow.discardDialog.close();  // Escape: the browser closes a modal <dialog>; the page listens for no cancel/close
  click({ action: 'sign' });  // then his press, nothing after it
  await settle(20);
  await flow.released();
  await flow.ended();
  timers.advance(3000);
  await settle(10);
  void (`S3a observed: page.discarding=${JSON.stringify(D.page.discarding)}; Sign box open=${flow.dialog.open}; `
    + `Sign on=${signOn(flow.screen)}; said=${JSON.stringify(flow.screen.state.error.noteError ?? null)}`);
  const lost = !flow.dialog.open;
  click({ action: 'sign' });
  await settle(20);
  void (`S3a observed: a second press opens it=${flow.dialog.open}`);
  assert.equal(lost, false, 'a press that stands opens the box at the check\'s end (D609-2, the D619 (3) sweep\'s first case)');
  D.endAll('test');
});

test('ATTACK S3b: the Sign box closed by Escape - a later press that stands opens no box at its check\'s end', async () => {
  lensReset();
  const flow = signFlow({ facts: [RETRIEVAL_FACT] });
  browserDialogs(flow);
  flow.state = 'done';
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  assert.equal(flow.dialog.open, true, 'the lines checked: the box opens at once');
  flow.dialog.close();  // Escape
  const inner = respond;
  respond = (url, init) => {  // his one-click answer adds a chosen line: the check is needed again
    if (init.method === 'POST' && url.endsWith('/note')) flow.state = 'needed';
    return inner(url, init);
  };
  click({ action: 'answer-fact', fact: 'fact:retrieval:i1', choice: 'not_done' });
  await settle(20);
  assert.match(flow.screen.main.innerHTML, /Sign first checks the lines you chose/);
  click({ action: 'sign' });  // his fresh press, nothing after it
  await settle(20);
  await flow.released();
  await flow.ended();
  timers.advance(3000);
  await settle(10);
  void (`S3b observed: page.signing=${JSON.stringify(D.page.signing)}; Sign box open=${flow.dialog.open}; Sign on=${signOn(flow.screen)}`);
  assert.equal(flow.dialog.open, true, 'a press that stands opens the box at the check\'s end');
  D.endAll('test');
});

test('ATTACK S4 (claim 1 as briefed): Sign pressed while his Discard is out - the Sign box opens over a Discard in flight', async () => {
  lensReset();
  const flow = signFlow({ discard: () => ({ hold: true, served: { status: 409, body: { error: 'ZZ the server refused the discard.' } } }) });
  browserDialogs(flow);
  flow.state = 'done';
  await D.openDictation(DICTATION_ID);
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(10);
  void (`S4 observed: discardsOut=${D.page.discardsOut}; Sign on while his Discard is out=${signOn(flow.screen)}`);
  click({ action: 'sign' });
  await settle(10);
  const opened = flow.dialog.open;
  void (`S4 observed: Sign box open while his Discard is out=${opened}; names: "${flow.screen.doc.querySelector('#signText').textContent}"`);
  click({ action: 'sign-go' });
  await settle(10);
  void (`S4 observed: POSTs=${JSON.stringify(posts())} (the sign sent while the discard is unanswered)`);
  assert.equal(opened, false, 'claim 1: the Sign box opens only with no Discard in flight');
  D.endAll('test');
});

test('ATTACK C1 (claim 3, a real dialog list): the idle warning open at the check\'s end - no Sign box over it; his next press opens it', async () => {
  lensReset();
  // (repair 5, D627: the warning is the page's own #idleDialog, so Stay signed in closes it as a browser does - with it
  // left open, no box opens over it at all)
  const idle = dialogElement();
  const flow = signFlow({ extra: { '#idleDialog': idle } });
  browserDialogs(flow, idle);
  await D.openDictation(DICTATION_ID);
  assert.equal(D.dialogOpen(), false);
  click({ action: 'sign' });
  await settle(20);
  await flow.released();
  idle.showModal();  // the idle warning, opened by the page's timer (no click of his)
  assert.equal(D.dialogOpen(), true, 'dialogOpen sees a page dialog here (it never does in liveDocument)');
  await flow.ended();
  timers.advance(3000);
  await settle(10);
  const over = flow.dialog.open;
  click({ action: 'stay-signed-in' });
  await settle(10);
  const after = flow.dialog.open;
  timers.advance(1000);  // (repair 5: his press a moment later - a click this soon after the warning closed acts on nothing, A5-1)
  click({ action: 'sign' });
  await settle(20);
  void (`C1 observed: box over the idle warning=${over}; after Stay signed in=${after}; his next press=${flow.dialog.open}`);
  assert.equal(over, false);
  assert.equal(after, false);
  assert.equal(flow.dialog.open, true);
  D.endAll('test');
});

test('ATTACK C2 (claim 3, another note): pressed on one note, the doctor opens another whose check ends - no box there, the first\'s answer draws nothing', async () => {
  lensReset();
  const flow = signFlow();
  browserDialogs(flow);
  const other = { state: 'checking' };
  const inner = respond;
  respond = (url, init) => {
    if (url === `/api/dictations/${SECOND_ID}`) {
      const detail = { ...checkDetail(checkReview(other.state)), id: SECOND_ID, processing: { job: null, responding: true } };
      detail.review.sign_box = { ...detail.review.sign_box, patient: 'ZZOTHERPATIENTZZ' };
      return { status: 200, body: detail };
    }
    return inner(url, init);
  };
  await at(`#d/${DICTATION_ID}`);
  click({ action: 'sign' });
  await settle(20);
  await at('');
  await at(`#d/${SECOND_ID}`);
  await flow.released();  // the first note's check-lines answers on the second's screen
  other.state = 'done';
  flow.state = 'done';
  timers.advance(3000);
  await settle(20);
  timers.advance(3000);
  await settle(20);
  void (`C2 observed: on ${D.page.dictationId === SECOND_ID ? 'the second note' : D.page.dictationId}, Sign box open=${flow.dialog.open}`);
  assert.equal(flow.dialog.open, false);
  D.endAll('test');
});

test('ATTACK C3 (claim 2): his press, then the skip link and Escape on nothing - only acts cancel; Play keeps it (the D619 (3) design)', async () => {
  lensReset();
  const flow = signFlow();
  browserDialogs(flow);
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  await flow.released();
  click({ action: 'play-entry', entry: '12:13' });
  click({ action: 'skip' });
  await flow.ended();
  timers.advance(3000);
  await settle(10);
  void (`C3 observed: box after Play and the skip link=${flow.dialog.open}`);
  assert.equal(flow.dialog.open, true);
  D.endAll('test');
});

// ===================================================================================================================
// LENS-C (refused) probes - repair 4's attack. Each states the claim it attacks and asserts what the claim promises.
// ===================================================================================================================

// Claim 1 (R4B-PG-6): "a Discard the server carried out is never taken for refused (a dictation made anew under his key
// afterwards is discarded late)". The network drops: his Discard reaches the server and is carried out, its answer is
// lost - and the read discardHappened sends at once is lost too (the same outage). The page answers that as refused,
// gives the marks back, and the slow start that then reaches the server makes the dictation anew under his key.
test('ATTACK N1: carried out, its answer lost and the read after it lost too - taken for refused, the start made anew stays', async () => {
  reset();
  const race = await reopenedWhileItsStartIsOut();
  let discards = 0;
  race.hold = (url, init) => (init.method === 'POST' && discardOut(url) && ++discards === 1 ? 'after' : false);
  void ('LENS-C N1: on the screen before his Discard:', JSON.stringify(race.screen.shown()));
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  const reads0 = requests.filter(r => r.method === 'GET' && r.url === `/api/dictations/${DICTATION_ID}`).length;
  model.offline = true;  // the outage: his Discard's answer never comes, and the read sent right after it fails too
  heldOut(discardOut).release('offline');
  await settle(20);
  model.offline = false;  // the connection is back a moment later
  const reads = requests.filter(r => r.method === 'GET' && r.url === `/api/dictations/${DICTATION_ID}`).length - reads0;
  void ('LENS-C N1: reads of the dictation after his Discard:', reads);
  void ('LENS-C N1: carried out on the server:', !model.rows.has(DICTATION_ID));
  void ('LENS-C N1: said on the screen after his Discard:', JSON.stringify(race.screen.shown()));
  const start = heldOut(startOut);
  start.release(start.answer.serve());  // the slow repeat reaches the server: a dictation made anew under his key
  await settle(20);
  await minutes(5);
  void ('LENS-C N1: rows left after 5 minutes:', JSON.stringify([...model.rows.keys()]),
    'discards sent:', requests.filter(r => discardOut(r.url)).length);
  assert.deepEqual([...model.rows.keys()], [], 'carried out: the dictation made anew after his Discard is discarded too');
  D.endAll('test');
});

// Claim 1 again: "an answer of unknown outcome ... the dictation is read - gone, it was carried out ...; there, it was
// refused". A proxy's 504 page stands in for his Discard's answer while lane A's discard still waits (its connection to
// the server is held, the request not yet done); the read reaches the server first and finds the dictation; the server
// then completes his Discard. Taken for refused: marks given back, and the start that reaches the server after it makes
// the dictation anew - kept.
test('ATTACK N2: a proxy page, the server completing his Discard after the read - taken for refused, the start made anew stays', async () => {
  reset();
  const race = await reopenedWhileItsStartIsOut();
  let discards = 0;
  race.hold = (url, init) => (init.method === 'POST' && discardOut(url) && ++discards === 1 ? 'before' : false);
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  const his = heldOut(discardOut);
  his.release({ status: 504, html: true, body: {} });  // the proxy gave up waiting; lane A has not finished yet
  await settle(20);
  void ('LENS-C N2: after the read, the dictation is there:', model.rows.has(DICTATION_ID));
  his.answer.serve();  // lane A finishes his Discard now: carried out
  void ('LENS-C N2: carried out on the server:', !model.rows.has(DICTATION_ID));
  const start = heldOut(startOut);
  start.release(start.answer.serve());
  await settle(20);
  await minutes(5);
  void ('LENS-C N2: rows left after 5 minutes:', JSON.stringify([...model.rows.keys()]),
    'discards sent:', requests.filter(r => discardOut(r.url)).length);
  assert.deepEqual([...model.rows.keys()], [], 'carried out: the dictation made anew after his Discard is discarded too');
  D.endAll('test');
});


// The control for N1: the same sequence with the read reaching the server (R4B-PG-6's own test) - discarded late.
test('ATTACK N1-control: the same, the read reaching the server - the start made anew is discarded late', async () => {
  reset();
  const race = await reopenedWhileItsStartIsOut();
  let discards = 0;
  race.hold = (url, init) => (init.method === 'POST' && discardOut(url) && ++discards === 1 ? 'after' : false);
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  heldOut(discardOut).release('offline');
  await settle(20);
  const start = heldOut(startOut);
  start.release(start.answer.serve());
  await settle(20);
  await minutes(5);
  void ('LENS-C N1-control: rows left after 5 minutes:', JSON.stringify([...model.rows.keys()]));
  assert.deepEqual([...model.rows.keys()], []);
  D.endAll('test');
});

// Claim 3 and the brief's question (a running check with a dead loop): the check taken up, the dictation loop then
// silent for good (D-DB-19: a dead thread stops the loop until a restart by hand). Twenty minutes of the page's polls:
// is Discard ever offered (lane A takes it while no run of the check is in flight - tests/test_zz_lens_refused.py D1c),
// is a bound ever said?
test('ATTACK N3: a check taken up, the loop silent for 20 minutes - Discard never offered, no bound said, Sign off', async () => {
  reset();
  const flow = signFlow({ job: 'running', responding: false });
  flow.state = 'checking';
  await D.openDictation(DICTATION_ID);
  for (let poll = 0; poll < 400; poll++) {
    timers.advance(3000);
    await settle(5);
  }
  const said = /<p class="note" id="checkWaits">([^<]*)<\/p>/.exec(flow.screen.main.innerHTML);
  const on = enabledActions(flow.screen);
  void ('LENS-C N3: polls sent:', requests.filter(r => r.method === 'GET' && r.url === `/api/dictations/${DICTATION_ID}`).length,
    '| said:', said ? unescapeHtml(said[1]) : null, '| enabled:', JSON.stringify(on));
  assert.ok(on.includes('discard'), 'Discard stays open while lane A takes it (no run of the check in flight)');
  D.endAll('test');
});

// R3PG-1's claim (round 3), met by repair 4's give-back: "what this Discard lets go ... is said if the server then
// refuses it". His Discard is out; he goes to his dictations; it is refused. The take it let go is lost - is that said?
test('ATTACK N4: a Discard refused after he left its screen - the take it let go is lost, and is it said anywhere?', async () => {
  reset();
  useModel();
  const row = modelRow(DICTATION_ID, START_KEY);
  model.rows.set(DICTATION_ID, row);
  const screen = r3Screen('');
  doc = screen.doc;
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle(20);
  await takeOn(FakeNode.made.at(-1), 3);
  model.segmentsDown = true;
  doc.hidden = true;
  D.onVisibility();
  await settle(20);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  const serve = respond;
  respond = (url, init) => (url.endsWith('/discard') ? { hold: true, served: BUSY_503 } : serve(url, init));
  const announced = [];
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  await at('');  // his dictations, while his Discard's answer is out
  const his = heldOut(discardOut);
  his.release(his.answer.served);  // refused: the dictation stays
  await settle(20);
  model.segmentsDown = false;
  for (let i = 0; i < 40; i++) { timers.advance(1000); await settle(10); }
  const shown = screen.shown();
  const live = String(screen.els['#status']?.textContent || '');
  void ('LENS-C N4: dictation stays:', model.rows.has(DICTATION_ID), '| pieces stored:', row.segments.size,
    '| screen:', page_screen(), '| shown:', JSON.stringify(shown), '| live region:', JSON.stringify(live));
  assert.ok(shown.some(line => line.includes('What you recorded since it last reached the server was not kept.')),
    'the refused Discard says what it let go');
  D.endAll('test');
});
function page_screen() {
  try { return hash.value; } catch { return '?'; }
}

// Claim 1's parenthetical: "a dictation made anew under his key afterwards is discarded late". His first Discard is
// refused (lane A's JSON 503: it did nothing) - the marks are given back; he presses Discard again, as the refusal says
// ("Try again in a moment"), and this one is carried out. The first screen's slow start then reaches the server.
test('ATTACK N5: refused, then Discard again and carried out - the start that then reaches the server makes it anew; is it discarded late?', async () => {
  reset();
  const race = await reopenedWhileItsStartIsOut();
  let discards = 0;
  const inner = respond;
  respond = (url, init) => {
    if (init.method === 'POST' && discardOut(url) && ++discards === 1) return BUSY_503;  // the first: refused, nothing done
    return inner(url, init);
  };
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  void ('LENS-C N5: after the refusal, shown:', JSON.stringify(race.screen.shown()), 'rows:', JSON.stringify([...model.rows.keys()]));
  click({ action: 'discard' });  // again
  click({ action: 'discard-go' });
  await settle(20);
  void ('LENS-C N5: second Discard carried out:', !model.rows.has(DICTATION_ID), 'discards sent:',
    requests.filter(r => discardOut(r.url)).length);
  const start = heldOut(startOut);
  start.release(start.answer.serve());  // the first screen's slow repeat reaches the server: made anew under his key
  await settle(20);
  await minutes(5);
  void ('LENS-C N5: rows left after 5 minutes:', JSON.stringify([...model.rows.keys()]),
    'discards sent:', requests.filter(r => discardOut(r.url)).length);
  assert.deepEqual([...model.rows.keys()], [], 'the dictation made anew after his carried-out Discard is discarded too');
  D.endAll('test');
});


// --- repair 5 (laneINT2/REVIEW-REPAIR-5.md; D627): round 5's R5-SIGN-1 - NOTHING EVER COVERS AN OPEN ACT BOX ---------------
// The idle warning opens by itself (the page's own timer) over the Sign box or the Discard box his own press opened, then
// closes every way it can - his click on Stay signed in, his Close at the session's cap, Escape, by itself when his
// input's activity ping answers, by itself on another tab's deadline, or with another tab's sign-out - and his next click
// lands where the box under it drew its own button (a double click's second, or a click aimed at the warning). Each test
// collects every way's failure, and fails first on 1f463b05 (laneINT2/repair5/ff): the box stayed live under the warning.
function boxFlow() {
  const idleBox = dialogElement();
  const flow = signFlow({ extra: { '#idleDialog': idleBox, '#idleTitle': element({ tagName: 'H2' }), '#idleText': element({ tagName: 'P' }),
    '#idleStay': element({ tagName: 'BUTTON' }), '#idleClose': element({ tagName: 'BUTTON' }) } });
  flow.idle = browserDialogs(flow, idleBox);
  const inner = respond;
  respond = (url, init) => (url === D.ACTIVITY_URL
    ? { status: 200, body: { idle_seconds: 900, cap_seconds: 36000, warning_seconds: 120, session: TAG } } : inner(url, init));
  flow.state = 'done';  // every line he chose checked: his press opens the Sign box at once
  return flow;
}
async function warnByTimer(cap = false) {  // the page's own timer: the end 2 min 5 s away, its warning 5 s from now
  if (cap) D.adoptDeadline(clock.wall + 900000, 120000, false, clock.wall + 125000);
  else D.adoptDeadline(clock.wall + 125000, 120000, false);
  timers.advance(5000);
  await settle(10);
}
const WARNING_CLOSES = [
  ['his click on Stay signed in', false, async () => { click({ action: 'stay-signed-in' }); await settle(10); }],
  ['his Close at the session cap', true, async () => { click({ action: 'idle-close' }); }],
  ['Escape (the dialog\'s own close)', false, async flow => { flow.idle.close(); }],
  ['by itself: his input\'s activity ping answers', false, async () => {
    D.idle.lastPing = clock.wall - D.ACTIVITY_EVERY_MS;
    D.noteInput();
    await settle(10);
  }],
  ['by itself: another tab\'s deadline', false, async () => {
    D.receiveSession({ type: 'deadline', session: TAG, deadline: clock.wall + 900000, warningMs: 120000 });
  }],
  ['with another tab\'s sign-out', false, async () => { D.receiveSession({ type: 'signed-out', reason: 'idle', session: TAG }); }],
];
const ACT_BOXES = [
  ['the Sign box his press opened', 'sign', 'sign-go', 'sign', flow => flow.dialog, async () => { click({ action: 'sign' }); await settle(10); }],
  ['the Sign box the check\'s end opened', 'sign', 'sign-go', 'sign', flow => flow.dialog, async flow => {
    flow.state = 'needed';
    await D.openDictation(DICTATION_ID);
    click({ action: 'sign' });
    await settle(20);
    await flow.released();
    await flow.ended();
  }],
  ['the Discard box', 'discard', 'discard-go', 'discard', flow => flow.discardDialog, async () => { click({ action: 'discard' }); await settle(10); }],
];
for (const [boxName, press, go, act, boxOf, open] of ACT_BOXES) {
  test(`R5-SIGN-1 (D627): the idle warning closes ${boxName} as it opens, so no way it closes leaves a click acting through it`, async () => {
    const failures = [];
    for (const [way, cap, closeIt] of WARNING_CLOSES) {
      lensReset();
      const flow = boxFlow();
      await D.openDictation(DICTATION_ID);
      await open(flow);
      if (!boxOf(flow).open) failures.push(`${way}: the box never opened`);
      await warnByTimer(cap);
      if (!flow.idle.open) failures.push(`${way}: the warning never opened`);
      if (boxOf(flow).open) failures.push(`${way}: ${boxName} stayed open under the warning`);
      const said = act === 'sign' ? D.SIGN_COVERED_TEXT : D.DISCARD_COVERED_TEXT;
      if (!said || flow.screen.state.error.noteError !== said) failures.push(`${way}: what it cancelled was not said`);
      await closeIt(flow);
      if (flow.idle.open) failures.push(`${way}: the warning did not close`);
      click({ action: go });  // his next click, where the box drew its own button
      await settle(20);
      if (posts().includes(act)) failures.push(`${way}: his click ${act === 'sign' ? 'signed' : 'discarded'} through the warning`);
      if (way.includes('sign-out')) {
        D.endAll('test');
        continue;
      }
      timers.advance(1000);  // a moment later (A5-1: a click this soon after the warning closed acts on nothing)
      if (flow.idle.open) {  // Escape's warning opens again within a second: he closes it as it asks
        click({ action: 'stay-signed-in' });
        await settle(10);
        timers.advance(1000);
      }
      const before = posts().length;
      click({ action: press });  // he presses again: the box opens, and its own button acts
      await settle(20);
      if (!boxOf(flow).open) failures.push(`${way}: his fresh press opened no box`);
      click({ action: go });
      await settle(20);
      if (!posts().slice(before).includes(act)) failures.push(`${way}: the fresh box did not act`);
      D.endAll('test');
    }
    void (`R5-SIGN-1 ${boxName}: ${JSON.stringify(failures)}`);
    assert.deepEqual(failures, []);
  });
}

test('R5-SIGN-1 (D627): a Sign press still waiting for its check is cancelled by the warning - no box at the check\'s end, it is said, his fresh press opens it', async () => {
  lensReset();
  const flow = boxFlow();
  flow.state = 'needed';
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  await flow.released();  // the check is out, drawn read only
  await warnByTimer();
  assert.equal(flow.idle.open, true);
  assert.equal(D.page.lineCheck, null, 'his pending press is cancelled as the warning opens');
  click({ action: 'stay-signed-in' });
  await settle(10);
  await flow.ended();
  assert.equal(flow.dialog.open, false, 'no box opens by itself where his pointer dismissed the warning');
  assert.equal(flow.screen.state.error.noteError, D.SIGN_COVERED_TEXT);
  click({ action: 'sign' });
  await settle(20);
  assert.equal(flow.dialog.open, true, 'his fresh press opens it');
  D.endAll('test');
});

test('R5-SIGN-1 (D627): the generation guard alone - a Sign or Discard box asked before another box opened acts on nothing', async () => {
  for (const [, press, go, act, boxOf] of [ACT_BOXES[0], ACT_BOXES[2]]) {
    lensReset();
    const flow = boxFlow();
    await D.openDictation(DICTATION_ID);
    click({ action: press });
    await settle(10);
    const asked = press === 'sign' ? D.page.signing : D.page.discarding;
    assert.ok(asked, 'the box asked');
    await warnByTimer();
    click({ action: 'stay-signed-in' });
    await settle(10);
    // a box the cover missed: its ask kept and its element still open (each half of the rule must hold alone)
    if (press === 'sign') D.page.signing = asked;
    else D.page.discarding = asked;
    boxOf(flow).showModal();
    timers.advance(1000);  // past A5-1's window: the generation guard alone decides
    click({ action: go });
    await settle(20);
    assert.equal(posts().includes(act), false, `${act}: a box another box opened over since never acts`);
    D.endAll('test');
  }
});

test('R5-SIGN-1 (D627): no box opens over another - not the Sign or Discard box over the warning, nor either over the other', async () => {
  const failures = [];
  const pairs = [
    ['the warning', 'the Sign box', async () => warnByTimer(), 'sign', flow => flow.dialog],
    ['the warning', 'the Discard box', async () => warnByTimer(), 'discard', flow => flow.discardDialog],
    ['the Sign box', 'the Discard box', async () => { click({ action: 'sign' }); await settle(10); }, 'discard', flow => flow.discardDialog],
    ['the Discard box', 'the Sign box', async () => { click({ action: 'discard' }); await settle(10); }, 'sign', flow => flow.dialog],
  ];
  for (const [under, over, openUnder, press, boxOf] of pairs) {
    lensReset();
    const flow = boxFlow();
    await D.openDictation(DICTATION_ID);
    await openUnder(flow);
    click({ action: press });  // only a page's own code can press here: a browser takes no click under a modal box
    await settle(10);
    if (boxOf(flow).open) failures.push(`${over} opened over ${under}`);
    D.endAll('test');
  }
  assert.deepEqual(failures, []);
});

// --- repair 5: the box rule's own attack (A5-1) and round 5's page LOWs (P5-PG-1, P5-PG-2, P5-PG-3, P5-PG-5, D5FAIL-3's
// page half), each failing first on 1f463b05 (laneINT2/repair5/ff) ----------------------------------------------------
const acts = () => posts().filter(post => post !== 'activity');
// a click on the screen beneath the boxes, its target answering closest() as a browser's does (the shared click's stub
// answers every selector, an open dialog's included)
const screenClick = dataset => D.onClick({ target: { closest: selector => (selector === '[data-action]' ? { dataset } : null) } });

test('A5-1 (the box rule\'s own attack): a click within a double click\'s reach after the warning closed acts on nothing beneath it; one a moment later acts', async () => {
  for (const [way, , closeIt] of [WARNING_CLOSES[0], WARNING_CLOSES[3]]) {
    lensReset();
    const flow = boxFlow();
    await D.openDictation(DICTATION_ID);
    await warnByTimer();  // over the note screen, no box of his open
    await closeIt(flow);
    screenClick({ action: 'delete-sentence', sentence: 's2' });  // where the warning was, a line's Delete
    await settle(20);
    assert.deepEqual(acts(), [], `${way}: the click aimed at the warning acted on the note beneath it`);
    timers.advance(1000);
    screenClick({ action: 'delete-sentence', sentence: 's2' });
    await settle(20);
    assert.deepEqual(acts(), ['note'], `${way}: his click a moment later acts`);
    D.endAll('test');
  }
});

test('P5-PG-1: a Discard refused before the check of his lines is drawn stays said over that drawing and through its polls', async () => {
  for (const refusal of [REFUSED_WHILE_CHECKING, 'offline']) {
    lensReset();
    const flow = signFlow({ discard: () => refusal });
    const shown = () => flow.screen.find('#noteError')[0]?.attr('hidden') === null;
    await D.openDictation(DICTATION_ID);
    click({ action: 'sign' });  // check-lines held: the page still draws 'needed'
    await settle(20);
    click({ action: 'discard' });
    click({ action: 'discard-go' });
    await settle(20);
    assert.equal(shown(), true, 'said as it lands');
    await flow.released();  // the check's first drawing
    assert.equal(shown(), true, `${refusal === 'offline' ? 'lost' : '409'}: still said over the check's drawing`);
    for (let poll = 0; poll < 3; poll++) {
      timers.advance(3000);
      await settle(20);
    }
    assert.match(flow.screen.main.innerHTML, /id="lineCheck" role="status">Checking/);
    assert.equal(shown(), true, 'still said after three polls of the check');
    D.endAll('test');
  }
});

test('P5-PG-2 (a): an act\'s answer lost while the check of his lines is out stays said through that check\'s polls', async () => {
  lensReset();
  const flow = signFlow({ holdAct: true });
  const shown = () => flow.screen.find('#noteError')[0]?.attr('hidden') === null;
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  click({ action: 'delete-sentence', sentence: 's2' });  // sent while the page still draws 'needed'
  await settle(20);
  await flow.released();  // the check drawn, read only
  heldOut(url => url.endsWith('/note')).release('offline');  // the Delete's answer lost
  await settle(20);
  assert.equal(shown(), true, 'said');
  for (let poll = 0; poll < 3; poll++) {
    timers.advance(3000);
    await settle(20);
  }
  assert.match(flow.screen.main.innerHTML, /id="lineCheck" role="status">Checking/);
  assert.equal(shown(), true, 'still said after three polls of the check');
  D.endAll('test');
});

test('P5-PG-2 (b), BOX5R-2: the check-lines answer lost while the server queued the check keeps his press - no failure said while it stands, the box at its end', async () => {
  lensReset();
  const flow = signFlow();
  const shown = () => flow.screen.find('#noteError')[0]?.attr('hidden') === null;
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  heldOut(url => url.endsWith('/check-lines')).release('offline');  // queued on the server, its answer lost
  await settle(20);
  assert.match(flow.screen.main.innerHTML, /id="lineCheck" role="status">Checking/, 'the read after it shows the check out');
  timers.advance(3000);
  await settle(20);
  // BOX5R-2 (D635): a failure to try again would contradict the press that still stands - the check's drawing is true
  assert.equal(shown(), false, 'no failure said while his press stands');
  await flow.ended();
  assert.equal(flow.dialog.open, true, 'his press, never refused, opens the Sign box at the check\'s end');
  D.endAll('test');
});

test('P5-PG-2 (c): a Discard refused on the Transcribing screen stays said when the service falls silent and the same step is drawn anew', async () => {
  reset();
  const screen = liveDocument({ '#discardDialog': dialogElement(), '#discardText': element({ tagName: 'P' }) });
  doc = screen.doc;
  let responding = true;
  const refusal = 'Transcribing. You can discard it when this ends.';
  respond = (url, init) => ((init.method || 'GET') === 'POST' && url.endsWith('/discard') ? { status: 409, body: { error: refusal } }
    : url === `/api/dictations/${DICTATION_ID}` ? { status: 200, body: { id: DICTATION_ID, state: 'transcribing', failure_kind: '',
      template: { id: 'gi.egd', version: 1 }, times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' },
      processing: { job: { kind: 'transcribe', state: 'running' }, speech_run: null, note_run: null, responding } } }
    : { status: 200, body: { dictations: [] } });
  await D.openDictation(DICTATION_ID);
  const shown = () => screen.find('#statusError')[0]?.attr('hidden') === null;
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  assert.equal(shown(), true, 'said');
  timers.advance(3000);
  await settle(20);
  assert.equal(shown(), true, 'a poll of the same step keeps it');
  responding = false;  // the dictation loop falls silent: the same step is drawn anew with the paused words
  timers.advance(3000);
  await settle(20);
  assert.match(screen.main.innerHTML, /id="statusPaused"/);
  assert.equal(shown(), true, 'still said with the paused words');
  assert.equal(screen.state.error.statusError, refusal);
  D.endAll('test');
});

test('P5-PG-3: a Discard out holds back only its own dictation\'s Sign - another note\'s is on, and its own is offered again once it is answered', async () => {
  lensReset();
  const flow = signFlow({ discard: () => ({ hold: true, served: BUSY_503 }) });
  flow.state = 'done';
  const inner = respond;
  respond = (url, init) => (url === `/api/dictations/${SECOND_ID}`
    ? { status: 200, body: { ...checkDetail(checkReview('done')), id: SECOND_ID } } : inner(url, init));
  await D.openDictation(DICTATION_ID);
  click({ action: 'discard' });
  click({ action: 'discard-go' });  // this note's Discard: its answer out
  await settle(20);
  hash.value = `#d/${SECOND_ID}`;
  await D.route();  // he opens another note meanwhile
  await settle(20);
  assert.equal(signOn(flow.screen), true, 'another note\'s Sign is not held back by this Discard');
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();  // and back to the first, its Discard still out
  await settle(20);
  assert.equal(signOn(flow.screen), false, 'its own Sign waits for its Discard');
  heldOut(url => url.endsWith('/discard')).release(BUSY_503);
  await settle(20);
  assert.equal(signOn(flow.screen), true, 'refused, its Sign is offered again by its own rule, with no redraw');
  D.endAll('test');
});

test('P5-PG-5: a refused Discard gives back what he had typed into the boxes it emptied', async () => {
  lensReset();
  const flow = signFlow({ discard: () => BUSY_503 });
  flow.state = 'done';
  await D.openDictation(DICTATION_ID);
  // a box the page drew holding what he typed, as a browser keeps it (the harness's own wrappers are made per query)
  const box = { tagName: 'TEXTAREA', type: 'textarea', value: 'His corrections, not yet saved.', checked: false };
  const inner = flow.screen.doc.querySelectorAll;
  flow.screen.doc.querySelectorAll = selector => (selector === 'input, textarea' ? [box] : inner(selector));
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  assert.equal(flow.screen.state.error.noteError, BUSY_503.body.error, 'refused, and said');
  assert.equal(box.value, 'His corrections, not yet saved.', 'what he typed is back in its box');
  D.endAll('test');
});

test('D5FAIL-3: a check taken up when the service fell silent promises nothing more; his press whose check then ends without a verdict is told so', async () => {
  lensReset();
  const flow = signFlow({ job: 'running', responding: false });
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });
  await settle(20);
  await flow.released();
  assert.match(flow.screen.main.innerHTML, /<p class="note" id="checkWaits">Waiting for the dictation service\. If the check has not ended within 15 minutes, you confirm each line yourself\.<\/p>/,
    'no "it continues when it is back; nothing is lost" for a check a restart ends');
  flow.state = 'needed';  // the service restarts: its stale sweep ends the check with no verdict
  flow.responding = true;
  timers.advance(3000);
  await settle(20);
  assert.equal(flow.dialog.open, false, 'no Sign box');
  assert.equal(flow.screen.state.error.noteError, 'The lines you chose were not checked against the note as it stands, so nothing was signed. Press Sign to check them again.');
  D.endAll('test');
});

// --- the merge step's LOWs (laneINT2/MERGE-MAIN-2.md; D635): the re-check's BOX5R-1 to BOX5R-5, each failing first on
// 0a53f361 (laneINT2/merge-main/ff) --------------------------------------------------------------------------------
test('BOX5R-1: a press of Hold to talk within a double click\'s reach of the warning closing starts no take; one a moment later does', async () => {
  reset();
  respond = () => ({ status: 200, body: { idle_seconds: 900, cap_seconds: 30000, warning_seconds: 120, session: TAG } });
  const { recorder } = await armed();
  const warning = dialogElement();
  doc = formDocument('ZZPATIENTZZ Synthetic', { '#idleDialog': warning }).doc;
  dictateScreen({ recorder });
  D.page.dictationId = DICTATION_ID;
  warning.showModal();
  D.hideIdleWarning();  // the warning closes: his first press on Stay signed in, or his input's ping
  D.talkDown();  // the second press, where Stay signed in was drawn over Hold to talk
  assert.equal(Boolean(recorder.held), false, 'a press aimed at the closing warning records nothing');
  D.talkUp();
  timers.advance(1000);
  D.talkDown();
  assert.equal(Boolean(recorder.held), true, 'his press a moment later is a take');
  D.talkUp();
  D.endAll('test');
});

test('BOX5R-2: a check-lines answer lost after the warning cancelled his press leaves the warning\'s sentence said, at the check\'s end too', async () => {
  lensReset();
  const flow = boxFlow();
  flow.state = 'needed';
  await D.openDictation(DICTATION_ID);
  click({ action: 'sign' });  // check-lines held
  await settle(20);
  await warnByTimer();  // the warning cancels his press
  click({ action: 'stay-signed-in' });
  await settle(10);
  heldOut(url => url.endsWith('/check-lines')).release('offline');  // the server queued the check; its answer lost
  await settle(20);
  assert.equal(flow.screen.state.error.noteError, D.SIGN_COVERED_TEXT, 'the warning\'s sentence, not a failure to try again');
  await flow.ended();
  assert.equal(flow.dialog.open, false);
  assert.equal(flow.screen.state.error.noteError, D.SIGN_COVERED_TEXT, 'said again at the check\'s end');
  D.endAll('test');
});

// a box the page drew, holding what he typed as a browser keeps it (the harness's own wrappers are made per query)
function heldBox(flow, value) {
  const box = { tagName: 'TEXTAREA', type: 'textarea', value, checked: false };
  const inner = flow.screen.doc.querySelectorAll;
  flow.screen.doc.querySelectorAll = selector => (selector === 'input, textarea' ? [box] : inner(selector));
  return box;
}

test('BOX5R-3: a Discard of unknown outcome, then refused, gives back his words only into a box still empty - never over what he typed since', async () => {
  for (const after of ['He typed this after the failure was said.', null]) {
    lensReset();
    const flow = signFlow({ discard: () => 'offline' });
    flow.state = 'done';
    await D.openDictation(DICTATION_ID);
    const box = heldBox(flow, 'His first corrections.');
    click({ action: 'discard' });
    click({ action: 'discard-go' });
    await settle(20);
    assert.equal(box.value, '', 'emptied at once');
    if (after) box.value = after;  // the box stays open and editable while the outcome is read
    timers.advance(15000);  // the second read finds the dictation: the Discard was refused
    await settle(30);
    assert.equal(box.value, after || 'His first corrections.', after ? 'what he typed since stands' : 'nothing typed: given back');
    D.endAll('test');
  }
});

test('BOX5R-4: two refused Discards leave his words in the box, the first\'s give-back landing before the second is refused', async () => {
  lensReset();
  let sent = 0;
  const flow = signFlow({ discard: () => (++sent === 1 ? 'offline' : { hold: true, served: BUSY_503 }) });
  flow.state = 'done';
  await D.openDictation(DICTATION_ID);
  const box = heldBox(flow, 'His corrections, typed and not confirmed.');
  click({ action: 'discard' });
  click({ action: 'discard-go' });  // the first: no answer, the server did nothing
  await settle(20);
  click({ action: 'discard' });
  click({ action: 'discard-go' });  // the second, told the server could not be reached: slow
  await settle(20);
  timers.advance(15000);  // the first is taken as refused: his words given back
  await settle(30);
  assert.equal(box.value, 'His corrections, typed and not confirmed.');
  heldOut(url => url.endsWith('/discard')).release(BUSY_503);  // the second refused
  await settle(20);
  assert.equal(box.value, 'His corrections, typed and not confirmed.', 'the second gives back nothing over the first\'s');
  D.endAll('test');
});

test('BOX5R-5: a refused Discard gives back into the box drawn now when an act\'s answer redrew the note meanwhile', async () => {
  lensReset();
  const flow = signFlow({ discard: () => ({ hold: true, served: BUSY_503 }) });
  flow.state = 'done';
  await D.openDictation(DICTATION_ID);
  click({ action: 'edit-sentence', sentence: 's1' });  // his Edit box open
  await settle(10);
  const editing = D.page.editing;
  assert.ok(editing, 'the box is open');
  const words = 'His own words for this line, typed and not saved.';
  const old = { id: 'lineEdit', tagName: 'TEXTAREA', type: 'textarea', value: words, checked: false, isConnected: true };
  let drawn = old;
  const innerAll = flow.screen.doc.querySelectorAll;
  const inner = flow.screen.doc.querySelector;
  flow.screen.doc.querySelectorAll = selector => (selector === 'input, textarea' ? [drawn] : innerAll(selector));
  flow.screen.doc.querySelector = selector => (selector === '#lineEdit' ? drawn : inner(selector));
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  assert.equal(old.value, '', 'emptied as the Discard was sent');
  // an act of his answers meanwhile and the note is drawn anew: a new box, drawn from what the old one held then
  old.isConnected = false;
  drawn = { id: 'lineEdit', tagName: 'TEXTAREA', type: 'textarea', value: '', checked: false, isConnected: true };
  editing.value = '';
  heldOut(url => url.endsWith('/discard')).release(BUSY_503);
  await settle(20);
  assert.equal(drawn.value, words, 'given back into the box drawn now');
  assert.equal(D.page.editing.value, words, 'and into the open edit it belongs to');
  D.endAll('test');
});

// --- D640 (the lead's rules after the merge check; laneINT2/MERGE-MAIN-2.md), each failing first on c8ded0c2b
// (laneINT2/d640/ff) ---------------------------------------------------------------------------------------------------
test('D640 (1): Try again writes a failed note again in its own note type, even one his practice no longer offers - never a silent nothing, never "not available"', async () => {
  reset();
  const screen = liveDocument();
  doc = screen.doc;
  const own = 'ortho.arthroscopy';  // a type of a specialty removed since the dictation started: not in the page's list
  assert.equal((SHELL.templates || []).some(t => t.id === own), false, 'the page does not list it');
  respond = (url, init) => ((init.method || 'GET') === 'POST' && url.endsWith('/write-again')
    ? { status: 200, body: { id: DICTATION_ID, state: 'writing' } }
    : url === `/api/dictations/${DICTATION_ID}`
      ? { status: 200, body: { id: DICTATION_ID, state: 'failed', failure_kind: 'busy', template: { id: own, version: 2 },
        transcript: { machine: null, doctor: { text: 'w' } }, times: {} } }
      : { status: 200, body: { dictations: [] } });
  await D.openDictation(DICTATION_ID);
  assert.match(screen.main.innerHTML, /data-action="try-again"/);
  assert.doesNotMatch(screen.main.innerHTML, /not available/, 'nothing says "not available" of the type it holds');
  click({ action: 'try-again' });
  await settle(20);
  const sent = requests.filter(r => r.method === 'POST' && r.url.endsWith('/write-again'));
  assert.equal(sent.length, 1, 'Try again asks the server');
  assert.deepEqual(JSON.parse(sent[0].body), { template: own }, 'in the type the dictation holds');
  D.endAll('test');
});

test('MERGE-LENS-3: a press of Hold to talk still held once the warning\'s window has passed is a take; one released inside it is none', async () => {
  for (const held of [true, false]) {
    reset();
    respond = () => ({ status: 200, body: { idle_seconds: 900, cap_seconds: 30000, warning_seconds: 120, session: TAG } });
    const { recorder } = await armed();
    const warning = dialogElement();
    doc = formDocument('ZZPATIENTZZ Synthetic', { '#idleDialog': warning }).doc;
    dictateScreen({ recorder });
    D.page.dictationId = DICTATION_ID;
    warning.showModal();
    D.hideIdleWarning();
    timers.advance(400);
    D.talkDown();  // pressed 400 ms after the close: inside A5-1's window
    assert.equal(Boolean(recorder.held), false, 'no take at the press');
    if (!held) D.talkUp();  // a stray click: released at once
    timers.advance(400);  // the window has passed
    assert.equal(Boolean(recorder.held), held, held ? 'his hold, past the window, is a take' : 'a released press starts none');
    D.talkUp();
    D.endAll('test');
  }
});

// --- D644 (the D640 re-check): D640R-1 to D640R-3, each failing first on 25a489eb (laneINT2/d640/ff2) ------------------
const OWN_TYPE = { id: 'ortho.arthroscopy', version: 2, title: 'Knee or shoulder arthroscopy', print_title: 'Arthroscopy Operative Report' };
const LISTED = { ...SHELL, templates: [...SHELL.templates, { id: OWN_TYPE.id, version: 2, title: OWN_TYPE.title, cues: [], lines: [] }] };
const againOf = html => [...html.matchAll(/data-action="write-again" data-template="([^"]+)">Write it again as ([^<]+)</g)]
  .map(match => [match[1], match[2]]);
const EMPTY_ITEM = { id: 'empty_note', kind: 'empty_note', label: 'Nothing in this note would print, so it cannot be signed. Write it again, or discard it.',
  detail: '', decided: '', sentence: '', sentences: [], choices: [] };
const ownDetail = review => ({ id: DICTATION_ID, state: 'review', template: { id: OWN_TYPE.id, version: 2 }, review: { ...review, template: OWN_TYPE } });

test('D640R-1 (D644): the misfit and the empty note offer Write it again in the dictation\'s own type, before and after its specialty is removed', () => {
  const misfit = { fits: false, better_template: 'gi.colonoscopy', misfit: true, kind: 'other',
    sentence: 'Write it again as Colonoscopy Report or as Arthroscopy Operative Report, or discard it.' };
  for (const [when, shell] of [['before the removal', LISTED], ['after the removal', SHELL]]) {
    const fitted = againOf(D.noteView(shell, ownDetail({ ...REVIEW(), fit: misfit }), D.page));
    assert.deepEqual(fitted, [['gi.colonoscopy', 'Colonoscopy'], [OWN_TYPE.id, OWN_TYPE.title]],
      `${when}: the misfit offers the type the writer named and its own`);
    const emptied = againOf(D.noteView(shell, ownDetail({ ...resolved(REVIEW(), 1), items: [EMPTY_ITEM] }), D.page));
    assert.deepEqual(emptied[0], [OWN_TYPE.id, OWN_TYPE.title], `${when}: the empty note offers its own type first`);
    assert.equal(emptied.filter(pair => pair[0] === OWN_TYPE.id).length, 1, `${when}: once`);
  }
  // the practice's list alone decides the OTHER types: a removed type is never another dictation's choice
  const gi = againOf(D.noteView(SHELL, { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 },
    review: { ...resolved(REVIEW(), 1), items: [EMPTY_ITEM] } }, D.page));
  assert.ok(gi.length && !gi.some(pair => pair[0].startsWith('ortho.')), JSON.stringify(gi));
});

test('D640R-2 (D644): a Space released on a box inside the window ends the deferred press - no take later with nothing held', async () => {
  reset();
  respond = () => ({ status: 200, body: { idle_seconds: 900, cap_seconds: 30000, warning_seconds: 120, session: TAG } });
  const { recorder } = await armed();
  const warning = dialogElement();
  doc = formDocument('ZZPATIENTZZ Synthetic', { '#idleDialog': warning }).doc;
  dictateScreen({ recorder });
  D.page.dictationId = DICTATION_ID;
  warning.showModal();
  D.hideIdleWarning();
  timers.advance(400);
  D.talkDown();  // inside the window: deferred
  D.onKeyUp({ ...SPACE, target: { tagName: 'INPUT', type: 'text' } });  // released with the focus moved into a box
  timers.advance(1000);
  assert.equal(Boolean(recorder.held), false, 'no take with nothing held');
  D.endAll('test');
});

// --- lane B's B1, step T8: a table section's rows drawn as one table (BUILD-PLAN 2.1 and 3.7; BP-11; N12) ----------------
// Lane N's review payload of a table draft in its real shape (dictation/note/checks.py `_review_lines`, as the made-up
// vein duplex draft of tests/dictation_table_support.py composes): a row line {kind: 'row', section, item, cells} carries
// one cell per column in column order, each {column, title, text ('' when he said nothing there), sentences: [{id, text,
// held_by}]}; its text is lane R's row line (note_document.printed_row), written out here by hand. Made-up words only.
const tableLine = (kind, text, more = {}) => ({ kind, text, field: '', value: '', section: '', item: '', sentences: [],
  fixed: '', cells: [], ...more });
const tableCell = (column, title, words, id, heldBy = []) => ({ column, title, text: words, strong: [],
  sentences: id ? [{ id, text: words, held_by: heldBy }] : [] });
const SUPERFICIAL_TITLES = ['Vein and segment', 'Diameter', 'Reflux'];
const PERFORATOR_TITLES = ['Perforator and site', 'Diameter', 'Reflux'];
const ROW_LINES = [
  'Vein and segment: Great saphenous vein at the junction; Diameter: six millimeters; Reflux: with reflux of two seconds.',
  'Vein and segment: Mid thigh; Diameter: five millimeters; Reflux: no reflux.',
  'Perforator and site: Perforator at the mid calf; Diameter: three millimeters',  // its Reflux said nothing: left out
];
const TABLE_REVIEW = () => {
  const held = ['40:41'];  // the undecided entry below holds s7 (a cell) and s9 (a sentence)
  const lines = [
    tableLine('identity', 'Patient: ZZPATIENTZZ Synthetic', { field: 'patient', value: 'ZZPATIENTZZ Synthetic' }),
    tableLine('identity', 'Date of birth: 1 Jan 1970', { field: 'date_of_birth', value: '1970-01-01' }),
    tableLine('title', 'Venous Duplex Tables Report'),
    tableLine('header', 'Date of service: 14 Jan 2027', { field: 'date_of_service', value: '2027-01-14' }),
    tableLine('blank', ''),
    tableLine('heading', 'SUPERFICIAL VEINS', { section: 'superficial' }),
    tableLine('row', ROW_LINES[0], { section: 'superficial', item: 'i3', cells: [
      tableCell('vein', 'Vein and segment', 'Great saphenous vein at the junction', 's3'),
      tableCell('diameter', 'Diameter', 'six millimeters', 's4'), tableCell('reflux', 'Reflux', 'with reflux of two seconds.', 's5')] }),
    tableLine('row', ROW_LINES[1], { section: 'superficial', item: 'i4', cells: [
      tableCell('vein', 'Vein and segment', 'Mid thigh', 's6'), tableCell('diameter', 'Diameter', 'five millimeters', 's7', held),
      tableCell('reflux', 'Reflux', 'no reflux.', 's8')] }),
    tableLine('sentence', 'The small saphenous vein is not dilated.', { section: 'superficial', item: 'i5',
      sentences: [{ id: 's9', text: 'The small saphenous vein is not dilated.', held_by: held }] }),
    tableLine('blank', ''),
    tableLine('heading', 'PERFORATOR VEINS', { section: 'perforators' }),
    tableLine('row', ROW_LINES[2], { section: 'perforators', item: 'i7', cells: [
      tableCell('perforator', 'Perforator and site', 'Perforator at the mid calf', 's11'),
      tableCell('diameter', 'Diameter', 'three millimeters', 's12'), tableCell('reflux', 'Reflux', '', '')] }),
    tableLine('blank', ''),
  ];
  const shown = lines.map(each => each.text).join('\n');
  const rowItem = { id: 'row:i4', kind: 'row', label: `You dictated: 'Mid thigh five millimeters no reflux.'. This row says: '${ROW_LINES[1]}'.`,
    detail: 'Superficial veins, row 2', decided: '', sentence: '', sentences: [], choices: [
      reviewChoice('keep_row', 'Keep the row', { op: 'keep_row', row: 'i4', text: ROW_LINES[1], check: 'c1' }),
      reviewChoice('delete_item', 'Delete the row', { op: 'delete_item', item: 'i4' })] };
  return {
    schema: 'dictation-review@1', dictation: DICTATION_ID, draft: 9, revision: 6, signed: false, readable: true, reason: '',
    template: { id: 'vein.duplex_tables', version: 1, title: 'Venous duplex tables', print_title: 'Venous Duplex Tables Report' },
    identity_lines: lines.slice(0, 2).map(each => each.text), header_lines: lines.slice(2, 4).map(each => each.text), lines,
    transcript: [{ label: 'S4', words: [reviewWord(38, 'Mid'), reviewWord(39, 'thigh'), reviewWord(40, 'about', '40:41'),
      reviewWord(41, 'five'), reviewWord(42, 'millimeters')] }],
    not_in_note: [{ id: '40:41', start: 40, end: 41, positions: [40], words: 'about', kind: 'set_aside', reason: 'filler',
      reason_label: 'Filler', decided: false, decision: '', choices: [{ choice: 'put_back', label: 'Put it back' },
        { choice: 'leave_out', label: 'Leave it out' }],
      offers: [{ sentence: 's7', section: 'superficial', section_title: 'Superficial veins', item: 'i4', item_number: null, text: 'five millimeters' },
        { sentence: 's9', section: 'superficial', section_title: 'Superficial veins', item: 'i5', item_number: null,
          text: 'The small saphenous vein is not dilated.' }],
      kept_as: [], kept_as_words: '', used_positions: [] }],
    not_in_note_count: 1, used_and_set_aside: [], items: [rowItem],
    sections: [{ key: 'superficial', title: 'Superficial veins', shape: 'table' }, { key: 'perforators', title: 'Perforator veins', shape: 'table' }],
    facts: [], fit: { fits: true, better_template: '', misfit: false, kind: '', sentence: '' },
    open: [{ id: 'entry:40:41' }, { id: 'row:i4' }], open_count: 2, can_sign: false,
    line_check: { state: 'done', lines: 3, checked: 3 },
    shown_text: shown, shown_sha256: crypto.createHash('sha256').update(shown, 'utf8').digest('hex'),
    sign_box: { patient: 'ZZPATIENTZZ Synthetic', date_of_birth: '1 Jan 1970', name_to_print: 'Dr Synthetic Signer' },
  };
};
// every part answered (the entry left out, the row kept), as the server then answers: nothing holds a cell
function resolvedTable(review) {
  resolved(review);
  for (const line of review.lines) {
    for (const sentence of [...line.sentences, ...line.cells.flatMap(cell => cell.sentences)]) sentence.held_by = [];
  }
  review.can_sign = true;
  return review;
}
const tableDetail = review => ({ id: DICTATION_ID, state: 'review', template: { id: 'vein.duplex_tables', version: 1 }, review });
// the page's drawing of a table's pieces: every cell's words and every column title (the class names the page draws)
const CELL_SPAN = /<span class="line-text cell-text">([^<]*)<\/span>/g;
const TITLE_SPAN = /<span class="line-text col-title">([^<]*)<\/span>/g;
// the review drawn into a document the page reads back (liveDocument), the Sign box beside it; with a slow or given answer
async function drawnTable(review, { onPost = () => ({ status: 200, body: {} }) } = {}) {
  reset();
  const detail = tableDetail(review);
  Object.assign(D.page, { dictation: detail, dictationId: DICTATION_ID, screen: 'note' });
  respond = (url, init) => (init.method === 'POST' ? onPost(url, init) : { status: 200, body: detail });
  const dialog = dialogElement();
  const screen = liveDocument({ '#signDialog': dialog, '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  await D.openDictation(DICTATION_ID);
  return { detail, dialog, screen };
}
const posted = () => requests.filter(request => request.method === 'POST').map(request => JSON.parse(request.body));

test('T8 (BP-11): a table section\'s row lines are drawn as one table - its column titles once, as column headers, then a table row a row line, each cell\'s words in its own span with its Edit and Delete beside it, each row its Delete', () => {
  reset();
  const { dom } = require(path.join(__dirname, 'mini_dom.cjs'));
  const review = TABLE_REVIEW();
  const root = dom(D.noteView(SHELL, tableDetail(review), D.page));
  const tables = root.all('#noteLines table');
  assert.equal(tables.length, 2, 'one table a table section');
  const [superficial, perforators] = tables;
  assert.deepEqual(superficial.all('thead th').map(th => [th.text, th.attr('scope')]), SUPERFICIAL_TITLES.map(title => [title, 'col']));
  assert.deepEqual(perforators.all('thead th').map(th => [th.text, th.attr('scope')]), PERFORATOR_TITLES.map(title => [title, 'col']));
  const cells = table => table.all('tbody tr').map(row => row.all('td .cell-text').map(span => span.text));
  assert.deepEqual(cells(superficial), [['Great saphenous vein at the junction', 'six millimeters', 'with reflux of two seconds.'],
    ['Mid thigh', 'five millimeters', 'no reflux.']]);
  assert.deepEqual(cells(perforators), [['Perforator at the mid calf', 'three millimeters', '']], 'a cell he said nothing in is drawn empty');
  assert.deepEqual(superficial.all('tbody tr').map(row => row.attr('data-line')), ['6', '7'], 'each table row is its row line');
  // a cell's acts beside its words, never inside them; the row's Delete at its end
  assert.equal(root.all('#noteLines .cell-text button').length, 0);
  assert.deepEqual(superficial.all('tbody tr')[1].all('button').map(button => [button.attr('data-action'),
    button.attr('data-sentence') ?? button.attr('data-item'), button.text]), [
    ['edit-sentence', 's6', 'Edit'], ['delete-sentence', 's6', 'Delete'], ['edit-sentence', 's7', 'Edit'], ['delete-sentence', 's7', 'Delete'],
    ['edit-sentence', 's8', 'Edit'], ['delete-sentence', 's8', 'Delete'], ['delete-row', 'i4', 'Delete the row']]);
  assert.deepEqual(perforators.all('tbody tr')[0].all('td')[2].all('button').map(button => [button.attr('data-action'), button.text]),
    [['type-cell', 'Type it']], 'an empty cell offers Type it alone (D792, B1\'s second repair)');
  // every piece of the note's text the page draws, in its order: a line's whole text; a table's titles, then its cells
  assert.deepEqual(root.all('#noteLines .line-text').map(span => span.text), [
    ...review.lines.slice(0, 6).map(line => line.text), ...SUPERFICIAL_TITLES,
    'Great saphenous vein at the junction', 'six millimeters', 'with reflux of two seconds.', 'Mid thigh', 'five millimeters', 'no reflux.',
    'The small saphenous vein is not dilated.', '', 'PERFORATOR VEINS', ...PERFORATOR_TITLES, 'Perforator at the mid calf',
    'three millimeters', '', '']);
  for (const line of ROW_LINES) {
    assert.ok(!root.all('#noteLines .line-text').some(span => span.text === line), 'a row line is never drawn as one string');
  }
  // a line that is no row is drawn as before, its sentence's acts beside it
  assert.equal(root.all('#noteLines p.note-line.sentence .line-text')[0]?.text, 'The small saphenous vein is not dilated.');
  // shown as signed: a cell's spaces kept, its rules thin, no fill (the stylesheet)
  const css = fs.readFileSync(path.join(STATIC, 'dictation.css'), 'utf8');
  assert.match(css, /\.line-text\{white-space:pre-wrap\}/);
  const rules = css.match(/[^}]*\.note-table[^{]*\{[^}]*\}/g) || [];
  assert.ok(rules.some(rule => /border-collapse:collapse/.test(rule)), 'one table, its rules joined');
  assert.ok(rules.length && rules.every(rule => !/background/.test(rule)), 'no fill');
});

test('N12 (T8): Sign reads each row line back from the grid it drew - its drawn cells under its drawn titles - and signs the digest of exactly that text', async () => {
  // the rule the page reads a row back by: each cell he said something in, after its title and ': ', joined by '; '
  assert.equal(D.rowText(SUPERFICIAL_TITLES, ['Mid thigh', 'five millimeters', 'no reflux.']), ROW_LINES[1]);
  assert.equal(D.rowText(PERFORATOR_TITLES, ['Perforator at the mid calf', 'three millimeters', '']), ROW_LINES[2]);
  assert.equal(D.rowText(SUPERFICIAL_TITLES, ['', 'five millimeters', '']), 'Diameter: five millimeters');
  const review = resolvedTable(TABLE_REVIEW());
  const { dialog, screen } = await drawnTable(review, { onPost: url => (url.endsWith('/sign')
    ? { status: 200, body: { dictation: DICTATION_ID, signature: 'sig', state: 'signed', text_sha256: 'x', files: [] } }
    : { status: 200, body: {} }) });
  assert.equal(screen.find('#noteLines .cell-text').length, 9);
  assert.deepEqual(D.drawnLines(review), review.lines.map(line => line.text), 'each row line rebuilt from what was drawn');
  assert.equal(D.drawnNote(review), review.shown_text);
  await D.signNote();
  assert.equal(dialog.open, true, 'the Sign box names this drawing');
  await D.signGo();
  const sign = requests.find(request => request.url.endsWith('/sign'));
  assert.deepEqual(JSON.parse(sign.body), { shown_sha256: review.shown_sha256 }, 'the digest of the text read back from the grid');
  D.endAll('test');
});

test('N12 (T8): a cell drawn under another title, a column title moved, a cell missing or one too many - what is drawn is not the note, so Sign says so and signs nothing', async () => {
  const review = resolvedTable(TABLE_REVIEW());
  const { dialog, screen } = await drawnTable(review);
  const html = screen.main.innerHTML;
  const swapFirstTwo = pattern => source => {
    const found = [...source.matchAll(pattern)];
    if (found.length < 2) return source;
    const [a, b] = found;
    return source.slice(0, a.index) + b[0] + source.slice(a.index + a[0].length, b.index) + a[0] + source.slice(b.index + b[0].length);
  };
  const firstCell = source => source.match(CELL_SPAN)?.[0] || '';
  const changes = {
    'a value drawn under another column (two cells of a row swapped)': swapFirstTwo(CELL_SPAN),
    'two column titles swapped': swapFirstTwo(TITLE_SPAN),
    'a cell missing': source => (firstCell(source) ? source.replace(firstCell(source), '') : source),
    'one cell too many': source => (firstCell(source) ? source.replace(firstCell(source), firstCell(source).repeat(2)) : source),
    // a piece of the note's text drawn after its last line (every line read back equal, one piece more): never signed
    'one piece more after the last line': source => (firstCell(source)
      ? source.replace('</div><section class="not-in-note"',
        '<p class="note-line blank"><span class="line-text"></span></p></div><section class="not-in-note"') : source),
  };
  for (const [name, change] of Object.entries(changes)) {
    const changed = change(html);
    assert.notEqual(changed, html, `${name}: the drawing changed`);
    screen.main.innerHTML = changed;
    assert.equal(D.drawnNote(review), null, `${name}: what is drawn is not the note`);
    requests.length = 0;
    screen.state.error = {};
    await D.signNote();
    await D.signGo();
    assert.equal(dialog.open, false, `${name}: no Sign box`);
    assert.equal(screen.state.error.noteError, D.NOT_DRAWN_TEXT, `${name}: said`);
    assert.equal(requests.filter(request => request.url.endsWith('/sign')).length, 0, `${name}: nothing signed`);
  }
  screen.main.innerHTML = html;
  assert.equal(D.drawnNote(review), review.shown_text, 'the grid as the page drew it is the note');
  D.endAll('test');
});

test('T8: a cell\'s Edit and Delete act on its own sentence, and its open box hides the cell, so nothing is signed while it is open', async () => {
  const review = resolvedTable(TABLE_REVIEW());
  const { dialog, screen } = await drawnTable(review);
  requests.length = 0;
  click({ action: 'delete-sentence', sentence: 's7' });
  await settle();
  assert.deepEqual(posted(), [{ draft: 9, revision: 6, op: { op: 'delete', sentence: 's7' } }]);
  requests.length = 0;
  click({ action: 'edit-sentence', sentence: 's7' });
  await settle();
  assert.deepEqual(D.page.editing?.target, { kind: 'sentence', sentence: 's7' }, 'the box is the cell\'s');
  const row = screen.find('#noteLines tr[data-line="7"]')[0];
  const cellBoxes = row.all('td')[1].all('textarea');
  assert.equal(cellBoxes.length, 1, 'the box stands in the cell it changes');
  assert.equal(cellBoxes[0].text, 'five millimeters', 'starting from the cell\'s own words');
  assert.equal(screen.find('#noteLines .cell-text').length, 8, 'the cell under the box is not drawn');
  assert.equal(D.drawnNote(review), null, 'a drawing with a cell under a box is not the note');
  assert.equal(screen.find('#signButton')[0].attr('disabled') !== null, true, 'Sign is off while the box is open');
  await D.signNote();
  await D.signGo();
  assert.equal(dialog.open, false);
  assert.equal(requests.filter(request => request.url.endsWith('/sign')).length, 0, 'nothing is signed');
  click({ action: 'save-line' });
  await settle();
  assert.deepEqual(posted(), [{ draft: 9, revision: 6, op: { op: 'edit', sentence: 's7', text: 'five millimeters' } }], 'Save sends the cell\'s edit');
  D.endAll('test');
});

test('T8: Put it back names the cell it would put the words into - its section, its row among its table\'s rows and its column', () => {
  const review = TABLE_REVIEW();
  review.not_in_note[0].offers.push({ sentence: 's12', section: 'perforators', section_title: 'Perforator veins', item: 'i7',
    item_number: null, text: 'three millimeters' });
  const [entry] = D.reviewEntries(review);
  const html = D.entryChoices(entry);
  assert.match(html, /data-sentence="s7">Put it back into Superficial veins, row 2, Diameter: “five millimeters”</);
  assert.match(html, /data-sentence="s12">Put it back into Perforator veins, row 1, Diameter: “three millimeters”</,
    'each table counts its own rows');
  assert.match(html, /data-sentence="s9">Put it back into Superficial veins: “The small saphenous vein is not dilated\.”</,
    'a sentence that is no cell is named as before');
});

test('T8 (BP-10): a row\'s Delete - the grid\'s, or the Delete the row of the check\'s item - first offers the entries holding its cells, and Keep the row never waits on them', async () => {
  const review = TABLE_REVIEW();  // the entry 40:41 holds s7, a cell of row i4
  await drawnTable(review);
  for (const dataset of [{ action: 'delete-row', item: 'i4' }, { action: 'answer', item: 'row:i4', choice: 'delete_item' }]) {
    requests.length = 0;
    D.page.ask = null;
    click(dataset);
    await settle();
    assert.deepEqual(posted(), [], `${dataset.action}: nothing sent while a cell is held`);
    assert.deepEqual(D.page.ask?.entries.map(each => each.id), ['40:41'], `${dataset.action}: the entry holding the cell, offered first`);
  }
  D.page.ask = null;
  requests.length = 0;
  click({ action: 'delete-sentence', sentence: 's7' });  // a held cell's own Delete: its entry first too
  await settle();
  assert.deepEqual(posted(), []);
  assert.deepEqual(D.page.ask?.entries.map(each => each.id), ['40:41']);
  D.page.ask = null;
  requests.length = 0;
  click({ action: 'answer', item: 'row:i4', choice: 'keep_row' });
  await settle();
  assert.deepEqual(posted(), [{ draft: 9, revision: 6, op: { op: 'keep_row', row: 'i4', text: ROW_LINES[1], check: 'c1' } }],
    'Keep the row changes no word: sent as the server gave it');
  // nothing held: the row's Delete is lane N's delete_item of its item, from the grid and from the item alike
  const free = resolvedTable(TABLE_REVIEW());
  free.items = [TABLE_REVIEW().items[0]];
  await drawnTable(free);
  for (const dataset of [{ action: 'delete-row', item: 'i4' }, { action: 'answer', item: 'row:i4', choice: 'delete_item' }]) {
    requests.length = 0;
    click(dataset);
    await settle();
    assert.deepEqual(posted(), [{ draft: 9, revision: 6, op: { op: 'delete_item', item: 'i4' } }], dataset.action);
  }
  D.endAll('test');
});

// --- lane B's B2, step A7 (BUILD-PLAN 2.2, 4.1, 4.4; the lead's D777): Auto mode on the page ------------------------------
// An Auto dictation as lane A's detail answers it (types: choose_mode auto, no type stored - id '', version 0 - until its
// reads agree or he chooses; offered_types, the ids its reads named for him while it waits at "Choose the note type")
const autoDetail = (state, more = {}) => ({ id: DICTATION_ID, state, failure_kind: '', client_key: START_KEY,
  template: { id: '', version: 0 }, choose_mode: 'auto', offered_types: [],
  times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' },
  transcript: { machine: null, doctor: { text: 'Colonoscopy for screening.', words: [], segments: [], sha256: 'd'.repeat(64) },
    machine_sha256: null }, review: null, ...more });
const AUTO_TITLE = 'Auto: chosen from what you say';
const CHOOSE_TEXT = 'The note type could not be chosen for certain from what you said. Choose the type to write the note in.';
const AGAIN_TEXT = 'Writing it again is a new note: your changes to this one are lost.';
const actsOf = (root, scope = '') => root.all(`${scope} button`.trim()).map(button => [button.attr('data-action'),
  button.attr('data-template'), button.text]);

test('A7 (D777 Q1): the Dictate screen opens with Auto chosen - first in the picker and selected, the note types one tap after it - with no section cue and Auto\'s two lines from the shell; a type chosen by hand draws its own cues and lines as before', async () => {
  reset();
  const els = { '#main': element({ tagName: 'MAIN' }), '#cues': element({ tagName: 'DIV' }), '#dictateLines': element({ tagName: 'DIV' }),
    '#template': element({ id: 'template', tagName: 'SELECT', value: 'auto' }) };
  doc = documentWith(els);
  hash.value = '#new';
  await D.route();
  assert.equal(D.page.chosen, D.AUTO, 'Auto is the choice when the screen opens');
  const html = els['#main'].innerHTML;
  assert.match(html, /<select id="template"><option value="auto" selected>Auto: chosen from what you say<\/option><option value="gi\.colonoscopy">Colonoscopy<\/option><option value="gi\.egd">Upper endoscopy<\/option><\/select>/);
  const lines = source => [...source.matchAll(/<p class="dictate-line">([^<]*)<\/p>/g)].map(match => unescapeHtml(match[1]));
  assert.deepEqual(lines(html), AUTO_LINES, 'Auto\'s two fixed lines, from the shell');
  assert.match(html, /<div id="cues"><\/div>/, 'no section cue: there is no type yet');
  // one tap: a type chosen by hand draws its own cues and lines, as before
  els['#template'].value = 'gi.egd';
  D.onChange({ target: els['#template'] });
  assert.equal(D.page.chosen, 'gi.egd');
  assert.equal(els['#cues'].innerHTML, D.cuesView(SHELL.templates[1]));
  assert.match(els['#cues'].innerHTML, /Each finding: the organ and where/);
  assert.deepEqual(lines(els['#dictateLines'].innerHTML), SHELL.templates[1].lines);
  els['#template'].value = 'auto';
  D.onChange({ target: els['#template'] });
  assert.equal(D.page.chosen, D.AUTO);
  assert.equal(els['#cues'].innerHTML, '', 'back in Auto: no cue');
  assert.deepEqual(lines(els['#dictateLines'].innerHTML), AUTO_LINES);
  // the shell's lines (data-auto-lines-json, dictation/page.py's AUTO_LINES word for word), read as strings only
  // (its Python literals joined where a long line is written as two)
  const PAGE_PY = fs.readFileSync(path.join(ROOT, 'dictation', 'page.py'), 'utf8').replace(/'\n\s*'/g, '');
  for (const line of AUTO_LINES) assert.ok(PAGE_PY.includes(line), `dictation/page.py holds: ${line}`);
  assert.deepEqual(D.readShell({ templatesJson: '[]', autoLinesJson: JSON.stringify(AUTO_LINES) }).autoLines, AUTO_LINES);
  assert.deepEqual(D.readShell({ templatesJson: '[]', autoLinesJson: '{not json' }).autoLines, []);
  assert.deepEqual(D.readShell({ templatesJson: '[]', autoLinesJson: '["one", 2, null]' }).autoLines, ['one']);
  assert.deepEqual(D.readShell({ templatesJson: '[]' }).autoLines, []);
  D.endAll('test');
});

test('A7: the Auto choice arms the microphone (canArm) with no type chosen by hand, and its start sends lane A\'s Auto body - auto true, no template - locked once sent; a type chosen by hand sends the start it always sent', async () => {
  for (const choice of ['auto', 'gi.colonoscopy']) {
    reset();
    respond = (url, init) => (url === '/api/dictations' && init.method === 'POST'
      ? { status: 201, body: { id: DICTATION_ID, state: 'recording' } } : { status: 200, body: {} });
    const screen = formDocument('ZZPATIENTZZ Alpha');
    doc = screen.doc;
    hash.value = '#new';
    await D.route();
    if (choice !== 'auto') {
      screen.els['#template'].value = choice;
      D.onChange({ target: screen.els['#template'] });
    }
    screen.els['#attest'].checked = true;
    D.onChange({ target: screen.els['#attest'] });
    await settle(12);
    assert.equal(D.canArm(), true, `${choice}: the box, a name and a choice`);
    assert.ok(D.page.recorder?.armed, `${choice}: the microphone is armed`);
    await heldTake(FakeNode.made.at(-1), 1);
    const starts = requests.filter(request => request.url === '/api/dictations' && request.method === 'POST');
    assert.equal(starts.length, 1, `${choice}: one start`);
    const body = JSON.parse(starts[0].body);
    assert.deepEqual(bodyProblems('start', body), [], `${choice}: lane A's body`);
    if (choice === 'auto') {
      assert.deepEqual(Object.keys(body), ['client_key', 'auto', 'typed', 'synthetic_attestation', 'mic_settings']);
      assert.equal(body.auto, true);
    } else {
      assert.deepEqual(Object.keys(body), ['client_key', 'template_id', 'template_version', 'typed', 'synthetic_attestation',
        'mic_settings'], 'by hand: the start it always sent, nothing added');
      assert.deepEqual([body.template_id, body.template_version], ['gi.colonoscopy', 1]);
    }
    assert.equal(body.typed.patient, 'ZZPATIENTZZ Alpha');
    assert.equal(screen.els['#template'].disabled, true, `${choice}: what it names is locked once its start is sent`);
    D.endAll('test');
  }
  // lane A's contract still asks a start by hand for its type, and refuses a body that names both (auto_and_template)
  const byHand = { client_key: START_KEY, typed: {}, synthetic_attestation: true };
  assert.deepEqual(bodyProblems('start', byHand), ['start: template_id is missing', 'start: template_version is missing']);
  assert.deepEqual(bodyProblems('start', { ...byHand, auto: true, template_id: 'gi.egd' }), ['start: template_id is not lane A\'s']);
  assert.ok(route('start').refusals.some(([status, name]) => status === 400 && name === 'auto_and_template'));
});

test('A7: with nothing chosen - neither Auto nor a type - no press is taken and no start leaves, so no dictation is ever made in a mode he did not choose', async () => {
  reset();
  respond = (url, init) => (url === '/api/dictations' && init.method === 'POST'
    ? { status: 201, body: { id: DICTATION_ID, state: 'recording' } } : { status: 200, body: {} });
  doc = documentWith({ '#attest': element({ id: 'attest', type: 'checkbox', checked: true }) });
  const { recorder, node } = await armed({ dictationId: '' });
  dictateScreen({ recorder });
  D.page.chosen = '';
  assert.equal(D.canArm(), false);
  node.feed(tone(48000, 0.6));
  D.talkDown();
  assert.equal(recorder.held, false, 'no press');
  let refused = null;
  try {
    await D.ensureStarted(recorder);
  } catch (error) {
    refused = error;
  }
  assert.ok(refused, 'asked to start all the same, it refuses');
  assert.equal(requests.filter(request => request.url === '/api/dictations' && request.method === 'POST').length, 0, 'no start sent');
  // the control: Auto chosen, the same press starts an Auto dictation
  D.page.chosen = D.AUTO;
  await heldTake(node, 1);
  const starts = requests.filter(request => request.url === '/api/dictations' && request.method === 'POST');
  assert.deepEqual(starts.map(request => JSON.parse(request.body).auto), [true]);
  D.endAll('test');
});

test('A7: a dictation waiting at "Choose the note type" is listed under that label, and its screen draws one fixed sentence, a button a type the reads named (its picker title, in their order), Another type for the rest of his list, Your dictations and Discard', async () => {
  reset();
  // every state lane A answers has its list label (the contract's types.state); choosing's is "Choose the note type"
  assert.deepEqual(Object.keys(D.STATE_LABELS).sort(), [...CONTRACT.types.state.enum].sort());
  const listed = D.listView({ dictations: [{ id: DICTATION_ID, state: 'choosing', failure_kind: '', template: { id: '', version: 0 },
    times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' } }] }, SHELL);
  assert.match(listed, /<span class="row-title">Dictation<\/span><span class="row-time">14 Jan 2027, 9:02 PM PST<\/span><span class="row-state">Choose the note type<\/span>/);
  const { dom } = require(path.join(__dirname, 'mini_dom.cjs'));
  const main = element({ tagName: 'MAIN' });
  doc = documentWith({ '#main': main });
  // the reads named an upper endoscopy and a type his list does not hold (his practice's types changed since): one button
  const detail = autoDetail('choosing', { offered_types: ['gi.egd', 'ortho.not_offered_here'] });
  respond = () => ({ status: 200, body: detail });
  await D.openDictation(DICTATION_ID);
  assert.equal(D.page.screen, 'choose');
  let root = dom(main.innerHTML);
  assert.equal(root.one('h1').text, 'Choose the note type');
  assert.equal(root.one('.subtitle').text, 'Dictation - 14 Jan 2027, 9:02 PM PST');
  assert.equal(root.one('#chooseText').text, CHOOSE_TEXT);
  assert.deepEqual(actsOf(root), [['choose-type', 'gi.egd', 'Upper endoscopy'], ['other-types', null, 'Another type'],
    ['list', null, 'Your dictations'], ['discard', null, 'Discard']]);
  assert.equal(root.all('#chooseError').length, 1, 'the screen\'s own box for a refusal');
  assert.equal(D.ERROR_BOXES.choose, 'chooseError');
  // Another type: the rest of his list, in its order
  click({ action: 'other-types' });
  root = dom(main.innerHTML);
  assert.deepEqual(actsOf(root), [['choose-type', 'gi.egd', 'Upper endoscopy'], ['choose-type', 'gi.colonoscopy', 'Colonoscopy'],
    ['list', null, 'Your dictations'], ['discard', null, 'Discard']]);
  // none named (two reads that disagreed on nothing his list holds, none fitting, a read that could not be made): his
  // whole list at once
  detail.offered_types = [];
  await D.openDictation(DICTATION_ID);
  root = dom(main.innerHTML);
  assert.deepEqual(actsOf(root), [['choose-type', 'gi.colonoscopy', 'Colonoscopy'], ['choose-type', 'gi.egd', 'Upper endoscopy'],
    ['list', null, 'Your dictations'], ['discard', null, 'Discard']]);
  assert.equal(root.one('#chooseText').text, CHOOSE_TEXT, 'one fixed sentence, whatever the reads did');
  D.endAll('test');
});

test('A7: his choice sends lane A\'s choose-type body - one at a time, every button off while it is out - and the dictation is read again; a refusal is said on the screen and its buttons given back; a type his list does not hold is never sent', async () => {
  reset();
  const detail = autoDetail('choosing', { offered_types: ['gi.egd'] });
  let answer = { status: 409, body: { error: CONTRACT.sentences.type_not_now } };
  respond = (url, init) => (init.method === 'POST' ? answer : { status: 200, body: detail });
  const screen = liveDocument();
  doc = screen.doc;
  await D.openDictation(DICTATION_ID);
  click({ action: 'choose-type', template: 'gi.egd' });
  await settle();
  const posts = requests.filter(request => request.method === 'POST');
  assert.deepEqual(posts.map(request => request.url), [`/api/dictations/${DICTATION_ID}/choose-type`]);
  const body = JSON.parse(posts[0].body);
  assert.deepEqual(body, { template: 'gi.egd' });
  assert.deepEqual(bodyProblems('choose_type', body), [], 'lane A\'s body');
  assert.equal(screen.state.error.chooseError, CONTRACT.sentences.type_not_now, 'the refusal said in the screen\'s own box');
  assert.ok(screen.find('#main button').every(button => button.attr('disabled') === null), 'its buttons given back');
  requests.length = 0;
  click({ action: 'choose-type', template: 'ortho.not_offered_here' });
  await settle();
  assert.equal(requests.length, 0, 'a type his list does not hold is never sent');
  // taken: one choice at a time while it is out, then the dictation read again (Writing the note)
  answer = { hold: true };
  click({ action: 'choose-type', template: 'gi.egd' });
  await settle();
  assert.equal(held.length, 1);
  assert.ok(screen.find('#main button').every(button => button.attr('disabled') !== null), 'every button off while it is out');
  click({ action: 'choose-type', template: 'gi.colonoscopy' });
  await settle();
  assert.equal(held.length, 1, 'no second choice while one is out');
  Object.assign(detail, { state: 'writing', template: { id: 'gi.egd', version: 1 }, offered_types: [] });
  held.shift().release({ status: 200, body: { id: DICTATION_ID, state: 'writing', job: 41 } });
  await settle();
  assert.equal(D.page.screen, 'status');
  assert.equal(screen.find('#statusWords')[0].text, 'Writing the note');
  D.endAll('test');
});

test('A7 (BUILD-PLAN 2.2, 4.4; B2 repair WT-2, D795): an Auto note\'s review says "Written as <picker title> (printed as <printed title>) - Change"; Change opens his other types, each today\'s Write it again, saying his changes are lost; a note chosen by hand draws exactly what it drew', async () => {
  reset();
  const { dom } = require(path.join(__dirname, 'mini_dom.cjs'));
  const review = REVIEW();
  review.note_type = { title: 'Colonoscopy', print_title: 'Colonoscopy Report', choose_mode: 'auto', chosen_by: 'auto' };
  review.sign_box.note_type = 'Colonoscopy';
  review.sign_box.printed_as = 'Colonoscopy Report';
  const detail = { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, choose_mode: 'auto', review };
  respond = (url, init) => (init.method === 'POST' ? { status: 200, body: { dictation: DICTATION_ID, job: 9, state: 'writing' } }
    : { status: 200, body: detail });
  const screen = liveDocument();
  doc = screen.doc;
  await D.openDictation(DICTATION_ID);
  const banner = () => dom(screen.main.innerHTML).one('#noteType');
  assert.equal(banner().text.replace(/\s+/g, ' ').trim(), 'Written as Colonoscopy (printed as Colonoscopy Report) - Change');
  assert.deepEqual(actsOf(banner()), [['change-type', null, 'Change']], 'his list opens only on Change');
  // a type he chose himself (at "Choose the note type", or by a Change) is written in it too: the banner says so
  const his = D.noteView(SHELL, { ...detail, review: { ...review, note_type: { ...review.note_type, chosen_by: 'doctor' } } }, D.page);
  assert.equal(dom(his).one('#noteType').text.replace(/\s+/g, ' ').trim(),
    'Written as Colonoscopy (printed as Colonoscopy Report) - Change');
  // one title said once when the printed title is the picker title; a payload with no picker title names the printed one
  const same = D.noteView(SHELL, { ...detail, review: { ...review, note_type: { ...review.note_type, title: 'Colonoscopy Report' } } }, D.page);
  assert.equal(dom(same).one('#noteType').text.replace(/\s+/g, ' ').trim(), 'Written as Colonoscopy Report - Change');
  const older = D.noteView(SHELL, { ...detail, review: { ...review, note_type: { ...review.note_type, title: undefined } } }, D.page);
  assert.equal(dom(older).one('#noteType').text.replace(/\s+/g, ' ').trim(), 'Written as Colonoscopy Report - Change');
  click({ action: 'change-type' });
  assert.equal(banner().all('p.note')[0]?.text, AGAIN_TEXT, 'Change says his changes are lost');
  assert.deepEqual(actsOf(banner()), [['change-type', null, 'Change'], ['write-again', 'gi.egd', 'Write it again as Upper endoscopy'],
    ['cancel-change', null, 'Cancel']], 'his other types, each today\'s Write it again');
  click({ action: 'cancel-change' });
  assert.deepEqual(actsOf(banner()), [['change-type', null, 'Change']]);
  click({ action: 'change-type' });
  requests.length = 0;
  click({ action: 'write-again', template: 'gi.egd' });
  await settle();
  const sent = requests.filter(request => request.method === 'POST');
  assert.deepEqual(sent.map(request => [request.url, JSON.parse(request.body)]),
    [[`/api/dictations/${DICTATION_ID}/write-again`, { template: 'gi.egd' }]], 'Change is lane N\'s write-again');
  D.endAll('test');
  // a note chosen by hand: no banner, and the review drawn exactly as without B2's two keys
  reset();
  const plain = REVIEW();
  const before = D.noteView(SHELL, { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review: plain }, D.page);
  const byHand = REVIEW();
  byHand.note_type = { title: 'Colonoscopy', print_title: 'Colonoscopy Report', choose_mode: 'doctor', chosen_by: 'doctor' };
  byHand.sign_box.note_type = '';
  byHand.sign_box.printed_as = '';
  assert.equal(D.noteView(SHELL, { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 },
    choose_mode: 'doctor', review: byHand }, D.page), before);
  assert.doesNotMatch(before, /Written as|change-type|noteType/);
});

test('A7: the Sign box names the note type of an Auto pick beside the patient, the birth date and the name to print; one he chose himself (note_type \'\') says what it always said', async () => {
  const review = REVIEW();
  const plain = 'Sign this note for ZZPATIENTZZ Synthetic, born 1 Jan 1970, as Dr Synthetic Signer? It will be printed as PDF and '
    + 'Word and sent for coding.';
  assert.equal(D.signBoxText(review), plain, 'the payload before B2');
  review.sign_box.note_type = '';
  assert.equal(D.signBoxText(review), plain, 'a type he chose: as it always said');
  // the box names what the server's Sign box names - never the type the note is written in, which every review carries
  review.sign_box.printed_as = '';
  for (const [mode, by] of [['doctor', 'doctor'], ['auto', 'doctor']]) {
    review.note_type = { title: 'Colonoscopy', print_title: 'Colonoscopy Report', choose_mode: mode, chosen_by: by };
    assert.equal(D.signBoxText(review), plain, `${mode}, chosen by ${by}: as it always said`);
  }
  review.sign_box.note_type = 'Colonoscopy';
  review.sign_box.printed_as = 'Colonoscopy Report';
  assert.equal(D.signBoxText(review), 'Sign this note, written as Colonoscopy (printed as Colonoscopy Report), for ZZPATIENTZZ '
    + 'Synthetic, born 1 Jan 1970, as Dr Synthetic Signer? It will be printed as PDF and Word and sent for coding.');
  review.sign_box.printed_as = '';
  assert.equal(D.signBoxText(review), 'Sign this note, written as Colonoscopy, for ZZPATIENTZZ Synthetic, born 1 Jan 1970, as '
    + 'Dr Synthetic Signer? It will be printed as PDF and Word and sent for coding.', 'one title when they do not differ');
  review.sign_box.note_type = 'Referral or results letter';
  review.sign_box.printed_as = 'Letter';
  assert.equal(D.signBoxText(review, false), 'Sign this note, written as Referral or results letter (printed as Letter), for '
    + 'ZZPATIENTZZ Synthetic, born 1 Jan 1970, as Dr Synthetic Signer? It will be printed as PDF and Word. A letter is not '
    + 'sent for coding.');
  // the page's own Sign opens its box with it
  reset();
  const signable = resolved(REVIEW());
  signable.can_sign = true;
  signable.note_type = { title: 'Colonoscopy', print_title: 'Colonoscopy Report', choose_mode: 'auto', chosen_by: 'auto' };
  signable.sign_box.note_type = 'Colonoscopy';
  signable.sign_box.printed_as = 'Colonoscopy Report';
  const detail = { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, choose_mode: 'auto', review: signable };
  respond = () => ({ status: 200, body: detail });
  const dialog = dialogElement();
  const words = element({ tagName: 'P' });
  const screen = liveDocument({ '#signDialog': dialog, '#signText': words });
  doc = screen.doc;
  await D.openDictation(DICTATION_ID);
  await D.signNote();
  assert.equal(dialog.open, true);
  assert.match(words.textContent,
    /^Sign this note, written as Colonoscopy \(printed as Colonoscopy Report\), for ZZPATIENTZZ Synthetic, born 1 Jan 1970,/);
  D.endAll('test');
});

test('A7: a failed Auto dictation with no type yet (its read interrupted, or its job ended) offers Try again in each of his types - write-again in the one he picks - never a Try again that sends nothing; a failed dictation with its type offers Try again as before', async () => {
  reset();
  const { dom } = require(path.join(__dirname, 'mini_dom.cjs'));
  const failed = autoDetail('failed', { failure_kind: 'failed' });
  const root = dom(D.refusalView(failed, SHELL));
  assert.equal(root.one('.refusal').text, D.REFUSAL_TEXT);
  assert.deepEqual(actsOf(root), [['write-again', 'gi.colonoscopy', 'Try again as Colonoscopy'],
    ['write-again', 'gi.egd', 'Try again as Upper endoscopy'], ['discard', null, 'Discard']]);
  const unknown = dom(D.refusalView({ ...failed, failure_kind: 'unknown' }, SHELL));
  assert.equal(unknown.one('.refusal').text, D.NOTE_FAILURES.unknown, 'an unknown read waits for its check, as a note does');
  assert.deepEqual(actsOf(unknown).map(([action]) => action), ['write-again', 'write-again', 'discard']);
  // his pick: lane N's write-again in it
  respond = (url, init) => (init.method === 'POST' ? { status: 200, body: { dictation: DICTATION_ID, job: 9, state: 'writing' } }
    : { status: 200, body: failed });
  const screen = liveDocument();
  doc = screen.doc;
  await D.openDictation(DICTATION_ID);
  assert.equal(D.page.screen, 'failed');
  requests.length = 0;
  click({ action: 'write-again', template: 'gi.egd' });
  await settle();
  assert.deepEqual(requests.filter(request => request.method === 'POST').map(request => [request.url, JSON.parse(request.body)]),
    [[`/api/dictations/${DICTATION_ID}/write-again`, { template: 'gi.egd' }]]);
  D.endAll('test');
  // a failed dictation that holds its type - chosen by hand, or by Auto before the write failed - as before
  const byHand = { id: DICTATION_ID, state: 'failed', failure_kind: '', template: { id: 'gi.colonoscopy', version: 1 },
    transcript: { doctor: { text: 'w' } } };
  const before = D.refusalView(byHand, SHELL);
  assert.match(before, /data-action="try-again">Try again</);
  assert.doesNotMatch(before, /write-again/);
  assert.equal(D.refusalView({ ...byHand, choose_mode: 'doctor' }, SHELL), before);
  assert.equal(D.refusalView({ ...byHand, choose_mode: 'auto' }, SHELL), before);
});

// --- B1's second repair (the lead's D792, after refute-b1r2): the first repair's Move box and table places are gone; a
// cell that prints nothing offers Type it - his own words typed into that cell, sent as lane N's type_cell - and Put it
// back names only the sentences beside the words, a cell by its row and column. Made-up words only.

test('D792 (B1 second repair): no Move and no new row or empty cell to put words back into - Put it back names the sentences beside the words, a cell by its row and column', async () => {
  const review = TABLE_REVIEW();
  const [entry] = D.reviewEntries(review);
  const html = D.entryChoices(entry);
  assert.deepEqual([...html.matchAll(/data-sentence="([^"]*)">([^<]*)</g)].map(match => [match[1], match[2]]), [
    ['s7', 'Put it back into Superficial veins, row 2, Diameter: “five millimeters”'],
    ['s9', 'Put it back into Superficial veins: “The small saphenous vein is not dilated.”']]);
  // lane N's review sections as the payload carries them, each cell's kind, positions and words (what the first repair's
  // Move read to offer its words): no cell offers a Move now
  const drawn = resolvedTable(TABLE_REVIEW());
  drawn.sections[0].items = [
    { id: 'i3', sentences: [{ id: 's5', kind: 'dictated', text: 'with reflux of two seconds.', positions: [28, 29, 30, 31, 32] }] },
    { id: 'i4', sentences: [{ id: 's6', kind: 'dictated', text: 'Mid thigh', positions: [38, 39] },
      { id: 's7', kind: 'dictated', text: 'five millimeters', positions: [41, 42] }] }];
  const { screen } = await drawnTable(drawn);
  assert.equal(screen.find('#noteLines button[data-action="move-words"]').length, 0, 'no Move');
  assert.doesNotMatch(screen.main.innerHTML, /new row|move-first|move-last|move-to|Move/);
  D.endAll('test');
});

test('D792 (B1 second repair): a cell that prints nothing offers Type it - a box in that cell takes the focus, nothing is signed while it is open, and Save sends lane N\'s type_cell; a cell that prints words offers none', async () => {
  const review = resolvedTable(TABLE_REVIEW());  // the perforator row's Reflux cell is empty
  const { dialog, screen } = await drawnTable(review);
  const typeIts = screen.find('#noteLines button[data-action="type-cell"]');
  assert.deepEqual(typeIts.map(button => [button.attr('data-item'), button.attr('data-column'), button.text]), [['i7', 'reflux', 'Type it']],
    'the one empty cell, by its row and column; a cell that prints words is changed by its Edit');
  const focused = [];
  const lineEdit = { value: '', focus() { focused.push('lineEdit'); } };
  const find = screen.doc.querySelector;
  screen.doc.querySelector = selector => (selector === '#lineEdit' ? lineEdit : find(selector));
  requests.length = 0;
  click({ action: 'type-cell', item: 'i7', column: 'reflux' });
  await settle();
  screen.doc.querySelector = find;
  assert.deepEqual(D.page.editing?.target, { kind: 'cell', item: 'i7', column: 'reflux' });
  assert.deepEqual(focused, ['lineEdit'], 'the box drawn takes the focus its Type it had (PG2-12)');
  const row = screen.find('#noteLines tr[data-line="11"]')[0];
  assert.equal(row.all('td')[2].all('textarea').length, 1, 'the box stands in the cell it fills');
  assert.match(row.all('td')[2].text, /Type this cell/);
  assert.equal(D.drawnNote(review), null, 'a drawing with a cell under a box is not the note');
  assert.equal(screen.find('#signButton')[0].attr('disabled') !== null, true, 'Sign is off while the box is open');
  await D.signNote();
  await D.signGo();
  assert.equal(dialog.open, false);
  assert.equal(requests.filter(request => request.url.endsWith('/sign')).length, 0, 'nothing is signed');
  screen.find('#lineEdit')[0].attrs.value = 'with reflux.';  // what he typed (the box reads it as a browser does)
  click({ action: 'save-line' });
  await settle();
  assert.deepEqual(posted(), [{ draft: 9, revision: 6, op: { op: 'type_cell', item: 'i7', column: 'reflux', text: 'with reflux.' } }]);
  requests.length = 0;
  click({ action: 'type-cell', item: 'i7', column: 'reflux' });
  await settle();
  click({ action: 'cancel-line' });
  await settle();
  assert.equal(D.page.editing, null, 'Cancel closes it');
  assert.equal(D.drawnNote(review), review.shown_text, 'and the drawing is the note again');
  click({ action: 'type-cell', item: 'i4', column: 'diameter' });  // a cell that prints words: no box
  await settle();
  assert.equal(D.page.editing, null);
  assert.deepEqual(posted(), []);
  D.endAll('test');
});

// D800 (1), the lead's, after lane B's combined refutation (SELFCORR-1 to -3), in place of D792 (3)'s place naming: "Keep
// this one" removed from every entry of the list - the page draws, and sends, Keep both and Keep the printed one only,
// and the kept words as words, naming no place the link may have chosen wrongly
test('D800 (1): a self-correction\'s or a repetition\'s entry draws Keep both and Keep the printed one only - never Keep this one, even from a payload that offers it - and its kept words as words, naming no place; the page sends no Keep this one', async () => {
  const prose = REVIEW();  // the repetition of "fourteen", Keep this one offered as the server before D800 offered it
  prose.not_in_note[1].choices = [{ choice: 'put_back', label: 'Keep both' }, { choice: 'leave_out', label: 'Keep the printed one' },
    { choice: 'keep_this_one', label: 'Keep this one' }];
  prose.sections = [{ key: 'findings', title: 'Findings', shape: 'numbered', items: [{ id: 'i1', number: 1, sentences: [
    { id: 's1', kind: 'dictated', text: 'There was perforation.', positions: [10, 11, 13] },
    { id: 's2', kind: 'dictated', text: 'The polyp was removed.', positions: [18, 19, 21, 22] }] }] }];
  const html = D.notInNoteView(prose);
  const entry = html.slice(html.indexOf('id="entry-20:21"'), html.indexOf('id="entry-30:33"'));
  assert.doesNotMatch(entry, /Keep this one|keep_this_one/);
  assert.match(entry, /data-choice="put_back" data-sentence="s2">Keep both into Findings, item 1: “The polyp was removed\.”</);
  assert.match(entry, /data-choice="leave_out">Keep the printed one</);
  assert.match(entry, /<span class="entry-copy">Kept: “fourteen”<\/span>/, 'the kept words, naming no place');
  assert.match(entry, /data-action="play-kept" data-entry="20:21">Play</, 'and played, as before');
  const table = TABLE_REVIEW();  // a self-correction whose kept copy prints in a cell of a table
  Object.assign(table.not_in_note[0], { reason: 'self_correction', reason_label: 'Self-correction', kept_as: [41, 42],
    kept_as_words: 'five millimeters', choices: [{ choice: 'put_back', label: 'Keep both' },
      { choice: 'leave_out', label: 'Keep the printed one' }, { choice: 'keep_this_one', label: 'Keep this one' }] });
  table.sections[0].items = [{ id: 'i4', number: null, sentences: [{ id: 's6', kind: 'dictated', text: 'Mid thigh', positions: [38, 39] },
    { id: 's7', kind: 'dictated', text: 'five millimeters', positions: [41, 42] }] }];
  const cells = D.notInNoteView(table);
  assert.match(cells, /<span class="entry-copy">Kept: “five millimeters”<\/span>/);
  assert.doesNotMatch(cells, /row 2, Diameter<|Keep this one/);
  assert.equal(D.reviewEntries(table)[0].kept_in, undefined, 'no place is worked out for the kept words');
  // the page sends none: a decide naming that choice sends nothing, and Keep the printed one is sent
  reset();
  Object.assign(D.page, { dictation: { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review: prose },
    dictationId: DICTATION_ID, screen: 'note' });
  respond = url => (url.endsWith('/note') ? { status: 200, body: { dictation: DICTATION_ID, draft: 7, edits: 0, decisions: 1, open: 2 } }
    : { status: 200, body: D.page.dictation });
  doc = { cookie: '', querySelector: () => null, querySelectorAll: () => [] };
  click({ action: 'decide', entry: '20:21', choice: 'keep_this_one' });
  await settle(20);
  assert.deepEqual(posted(), []);
  click({ action: 'decide', entry: '20:21', choice: 'leave_out' });
  await settle(20);
  assert.deepEqual(posted().map(body => body.op), [{ op: 'decide', start: 20, end: 21, choice: 'leave_out' }]);
});

test('D833 (B): no check reads a table\'s rows, so the check\'s sentences are every note\'s - a table note\'s too, never naming its rows (D784\'s words went with the row check)', async () => {
  assert.equal(D.checkWords, undefined, 'no table wording to choose');
  assert.equal(D.CHECK_ROWS, undefined);
  const checking = withColumns(resolvedTable(TABLE_REVIEW()));  // its table sections as lane N gives them
  checking.line_check = { state: 'checking', lines: 1, checked: 0 };
  const { screen } = await drawnTable(checking);
  assert.ok(screen.main.innerHTML.includes(`<p class="checking" id="lineCheck" role="status">${D.CHECKING_TEXT}</p>`), screen.main.innerHTML);
  assert.ok(!/table rows|each row and line/.test(screen.main.innerHTML));
  D.endAll('test');
  const needed = withColumns(resolvedTable(TABLE_REVIEW()));
  needed.line_check = { state: 'needed', lines: 1, checked: 0 };
  const drawn = await drawnTable(needed);
  assert.ok(drawn.screen.main.innerHTML.includes(`<p class="note" id="lineCheck">${D.CHECK_NOTE_TEXT}</p>`), drawn.screen.main.innerHTML);
  D.endAll('test');
});

test('IDEN-4 (B1 repair): a write in a retired version of its note type says Try again writes it in the new version at once, never "try again later"', () => {
  const detail = { id: DICTATION_ID, state: 'failed', failure_kind: 'retired', transcript: { doctor: { sha256: 'x' } },
    template: { id: 'vein.duplex', version: 2 } };
  const html = D.refusalView(detail);
  assert.match(html, /<p class="refusal" role="status">This note type was updated after this dictation started\. Press Try again to write the note in the new version now, or discard it\.<\/p>/);
  assert.match(html, /data-action="try-again">Try again</);
  assert.doesNotMatch(html, /later/);
  assert.equal(D.NOTE_FAILURES.unavailable, 'Writing the note is not available right now. Try again later, or discard it.', 'the other way it is unavailable: as before');
});

// --- B2's repair (the lead's D795, after refute-b2): WT-2 - the type named as his picker names it ------------------------
test('B2 repair WT-2 (D795): the banner and the Sign box name the type by the picker title he knows, then the printed title when it differs - a general type Auto picked in an orthopedic practice reads as its own picker title, never as one of his own office visits', async () => {
  reset();
  const { dom } = require(path.join(__dirname, 'mini_dom.cjs'));
  const shell = { ...SHELL, templates: [
    { id: 'ortho.office_visit', version: 2, title: 'Office visit with musculoskeletal exam', cues: [], lines: [], coded: true },
    { id: 'general.consultation', version: 2, title: 'Office consultation or new patient', cues: [], lines: [], coded: true }] };
  const review = REVIEW();
  review.note_type = { title: 'Office consultation or new patient', print_title: 'Office Visit', choose_mode: 'auto', chosen_by: 'auto' };
  review.sign_box.note_type = 'Office consultation or new patient';
  review.sign_box.printed_as = 'Office Visit';
  const detail = { id: DICTATION_ID, state: 'review', template: { id: 'general.consultation', version: 2 }, choose_mode: 'auto', review };
  const banner = dom(D.noteView(shell, detail, D.page)).one('#noteType');
  assert.equal(banner.text.replace(/\s+/g, ' ').trim(), 'Written as Office consultation or new patient (printed as Office Visit) - Change');
  const named = banner.text.replace(/\s+/g, ' ');
  assert.ok(named.includes(shell.templates.find(t => t.id === detail.template.id).title), 'the picker title of the type written');
  assert.ok(!named.includes('musculoskeletal'), 'never one of his own types');
  assert.equal(D.signBoxText(review), 'Sign this note, written as Office consultation or new patient (printed as Office Visit), for '
    + 'ZZPATIENTZZ Synthetic, born 1 Jan 1970, as Dr Synthetic Signer? It will be printed as PDF and Word and sent for coding.');
});

// --- D796 (1), the lead's, on the tables' second repair's open items: "Add a row" - a table offers adding a row at its
// end, its cells his own typed words (lane N's add_row), the row check then reading it; nothing dictated moves
const TABLE_COLUMNS = {
  superficial: [{ key: 'vein', title: 'Vein and segment' }, { key: 'diameter', title: 'Diameter' }, { key: 'reflux', title: 'Reflux' }],
  perforators: [{ key: 'perforator', title: 'Perforator and site' }, { key: 'diameter', title: 'Diameter' }, { key: 'reflux', title: 'Reflux' }],
};
// lane N's review of a table note: each table section names its columns (the payload's sections)
function withColumns(review) {
  review.sections = review.sections.map(section => (section.shape === 'table' ? { ...section, columns: TABLE_COLUMNS[section.key] } : section));
  return review;
}

test('D796 (1): each table offers Add a row after its rows; its box - one labelled box a column, his words kept through a redraw - takes the focus, nothing is signed while it is open, Save sends lane N\'s add_row in column order with blank cells left out, a row with no words is not sent, and Cancel closes it', async () => {
  const review = withColumns(resolvedTable(TABLE_REVIEW()));
  const { dom } = require(path.join(__dirname, 'mini_dom.cjs'));
  const { dialog, screen } = await drawnTable(review);
  const adds = screen.find('#noteLines button[data-action="add-row"]');
  assert.deepEqual(adds.map(button => [button.attr('data-section'), button.text]),
    [['superficial', 'Add a row to Superficial veins'], ['perforators', 'Add a row to Perforator veins']]);
  // each right after its own table's last row: the superficial table's before its section's sentence
  const html = screen.main.innerHTML;
  const at = words => html.indexOf(words);
  assert.ok(at('cell-text">no reflux.<') > 0 && at('data-section="superficial"') > at('cell-text">no reflux.<'), 'after row 2');
  assert.ok(at('data-section="superficial"') < at('The small saphenous vein is not dilated.'), 'before the section\'s sentence');
  assert.ok(at('data-section="perforators"') > at('cell-text">Perforator at the mid calf<'), 'after the perforator row');
  assert.equal(D.drawnNote(review), review.shown_text, 'the buttons are no part of the note drawn');
  const focused = [];
  const first = { value: '', focus() { focused.push('rowCell0'); } };
  const find = screen.doc.querySelector;
  screen.doc.querySelector = selector => (selector === '#rowCell0' ? first : find(selector));
  requests.length = 0;
  click({ action: 'add-row', section: 'perforators' });
  await settle();
  screen.doc.querySelector = find;
  assert.deepEqual(D.page.editing?.target, { kind: 'row', section: 'perforators' });
  assert.deepEqual(focused, ['rowCell0'], 'the box drawn takes the focus its button had (PG2-12)');
  const box = dom(screen.main.innerHTML).one('#addRow');
  assert.deepEqual(box.all('label').map(label => [label.attr('for'), label.text]),
    [['rowCell0', 'Perforator and site'], ['rowCell1', 'Diameter'], ['rowCell2', 'Reflux']]);
  assert.deepEqual(box.all('input').map(input => input.attr('data-column')), ['perforator', 'diameter', 'reflux']);
  assert.equal(screen.find('#signButton')[0].attr('disabled') !== null, true, 'Sign is off while the box is open');
  await D.signNote();
  await D.signGo();
  assert.equal(dialog.open, false);
  assert.equal(requests.filter(request => request.url.endsWith('/sign')).length, 0, 'nothing is signed');
  // what he typed (each box read as a browser does) is kept through a redraw of the note
  screen.find('#rowCell0')[0].attrs.value = 'Perforator at the lower calf';
  screen.find('#rowCell2')[0].attrs.value = 'no reflux.';
  D.showNote(D.page.dictation);
  assert.deepEqual(screen.find('#addRow input').map(input => input.attr('value')), ['Perforator at the lower calf', '', 'no reflux.']);
  click({ action: 'save-row' });
  await settle();
  assert.deepEqual(posted(), [{ draft: 9, revision: 6, op: { op: 'add_row', section: 'perforators', cells: [
    { column: 'perforator', text: 'Perforator at the lower calf' }, { column: 'reflux', text: 'no reflux.' }] } }]);
  // a row with no words is not sent: the box says so and stays open
  requests.length = 0;
  click({ action: 'add-row', section: 'superficial' });
  await settle();
  click({ action: 'save-row' });
  await settle();
  assert.deepEqual(posted(), []);
  assert.equal(D.page.editing?.target?.section, 'superficial');
  assert.equal(screen.state.error.noteError, D.ROW_EMPTY_TEXT);
  click({ action: 'cancel-line' });
  await settle();
  assert.equal(D.page.editing, null, 'Cancel closes it');
  assert.deepEqual(posted(), []);
  D.endAll('test');
});

test('D796 (1): a table that prints no row offers Add a row too, after the note\'s lines; a note without a table offers none', async () => {
  const review = withColumns(resolvedTable(TABLE_REVIEW()));
  const cut = review.lines.findIndex(line => line.text === 'PERFORATOR VEINS');
  review.lines = review.lines.slice(0, cut);  // the perforators' heading and row gone: the writer gave that table no row
  review.shown_text = review.lines.map(line => line.text).join('\n');
  review.shown_sha256 = crypto.createHash('sha256').update(review.shown_text, 'utf8').digest('hex');
  const { screen } = await drawnTable(review);
  const adds = screen.find('#noteLines button[data-action="add-row"]');
  assert.deepEqual(adds.map(button => [button.attr('data-section'), button.text]),
    [['superficial', 'Add a row to Superficial veins'], ['perforators', 'Add a row to Perforator veins']]);
  const html = screen.main.innerHTML;
  assert.ok(html.indexOf('data-section="perforators"') > html.indexOf('The small saphenous vein is not dilated.'));
  assert.equal(D.drawnNote(review), review.shown_text);
  D.endAll('test');
  reset();
  const plain = REVIEW();
  const drawn = D.noteView(SHELL, { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, review: plain }, D.page);
  assert.doesNotMatch(drawn, /add-row|Add a row/);
});

// --- D800 (2), the lead's, after lane B's combined refutation (ACTS-R3-1; release 4.2's question Type it sent twice):
// every note act made once - each act carries the revision of the review the page drew (above); the page sends none while
// one is in flight and none on the second click of a gesture; a refusal that the note changed since is drawn and said
const CHANGED_SINCE_TEXT = 'The note changed after this page drew it, so this change was not made. Check the note as it is drawn now, then make the change again.';
const NOTE_ANSWER = { status: 200, body: { dictation: DICTATION_ID, draft: 7, edits: 1, decisions: 0, open: 2 } };
const SECOND_CLICK = dataset => D.onClick({ detail: 2, target: { closest: () => ({ dataset }) } });
// the review on the note screen, in a document whose boxes the test types into (a box, and Add a row's three)
function onTheNote(review) {
  reset();
  Object.assign(D.page, { dictation: { id: DICTATION_ID, state: 'review', template: { id: review.template.id, version: 1 }, review },
    dictationId: DICTATION_ID, screen: 'note' });
  const box = { value: '', focus() {} };
  const cells = [{ value: '' }, { value: '' }, { value: '' }];
  const said = [];
  doc = { cookie: '', querySelectorAll: () => [], querySelector: selector => (selector === '#lineEdit' ? box
    : /^#rowCell[0-2]$/.test(selector) ? cells[Number(selector.slice(-1))]
      : selector === '#noteError' ? { set textContent(value) { said.push(value); }, set hidden(value) {} } : null) };
  return { box, cells, said };
}

test('D800 (2): while an act is in flight the page sends no other - the same press again, Enter again, another act, any path - and once its answer is drawn his next press acts', async () => {
  onTheNote(REVIEW());
  respond = (url, init) => (init.method === 'POST' ? { hold: true } : { status: 200, body: D.page.dictation });
  click({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' });
  await settle();
  assert.equal(posted().length, 1);
  assert.equal(D.page.acting, 1, 'one act in flight');
  click({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' });  // the same press again (a key's click: detail 0)
  D.onClick({ detail: 0, target: { closest: () => ({ dataset: { action: 'decide', entry: '12:13', choice: 'leave_out' } }) } });
  D.noteAct({ op: 'delete', sentence: 's1' });  // an act by any path
  await settle();
  assert.equal(posted().length, 1, 'nothing more is sent while the first is out');
  respond = (url, init) => (init.method === 'POST' ? NOTE_ANSWER : { hold: true });  // its own read of the note: slow
  held.shift().release(NOTE_ANSWER);
  await settle(30);
  click({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' });  // answered, not yet drawn
  await settle();
  assert.equal(posted().length, 1, 'nor between its answer and its drawing');
  held.shift().release({ status: 200, body: D.page.dictation });
  await settle(30);
  assert.equal(D.page.acting, 0, 'its answer drawn');
  requests.length = 0;
  respond = (url, init) => (init.method === 'POST' ? NOTE_ANSWER : { status: 200, body: D.page.dictation });
  click({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' });
  await settle(30);
  assert.equal(posted().length, 1, 'his next press, on the note drawn again, acts');
  D.endAll('test');
});

test('D800 (2): the second click of one gesture is no act - for every act the note screen offers, its click with detail 2 sends nothing and opens no box, and its first click acts', async () => {
  const prose = () => {
    const review = REVIEW();
    Object.assign(review.not_in_note[0], { decided: true, decision: 'leave_out', choices: [], offers: [] });  // s1, s2 free
    review.facts = [{ id: 'fact:sedation_time:', fact: 'sedation_time', item: '', label: 'Sedation time',
      question: 'Start and stop time of sedation?', state: 'open', reason: 'not_dictated', words: '', missing: '',
      choices: ['typed', 'not_done'], elsewhere_choice: '', elsewhere_line: '' }];
    return review;
  };
  const immediate = [
    [prose, { action: 'decide', entry: '20:21', choice: 'leave_out' }],
    [prose, { action: 'decide', entry: '20:21', choice: 'put_back', sentence: 's2' }],
    [prose, { action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' }],
    [prose, { action: 'answer-fact', fact: 'fact:sedation_time:', choice: 'not_done' }],
    [prose, { action: 'delete-sentence', sentence: 's1' }],
    [() => resolvedTable(TABLE_REVIEW()), { action: 'delete-row', item: 'i4' }],
    [TABLE_REVIEW, { action: 'answer', item: 'row:i4', choice: 'keep_row' }],
  ];
  for (const [made, dataset] of immediate) {
    onTheNote(made());
    respond = (url, init) => (init.method === 'POST' ? NOTE_ANSWER : { status: 200, body: D.page.dictation });
    SECOND_CLICK(dataset);
    await settle(20);
    assert.deepEqual(posted(), [], `${JSON.stringify(dataset)}: its second click sends nothing`);
    click(dataset);
    await settle(30);
    assert.equal(posted().length, 1, `${JSON.stringify(dataset)}: its first click acts`);
  }
  const boxes = [  // each opens a box whose Save sends the act
    [prose, { action: 'answer', item: 'fact:sedation_time:', choice: 'typed', text: '1' }, 'save-line'],
    [prose, { action: 'answer-fact', fact: 'fact:sedation_time:', choice: 'typed', text: '1' }, 'save-line'],
    [prose, { action: 'edit-sentence', sentence: 's2' }, 'save-line'],
    [prose, { action: 'edit-typed', field: 'date_of_service' }, 'save-line'],
    [() => resolvedTable(TABLE_REVIEW()), { action: 'type-cell', item: 'i7', column: 'reflux' }, 'save-line'],
    [() => withColumns(resolvedTable(TABLE_REVIEW())), { action: 'add-row', section: 'perforators' }, 'save-row'],
  ];
  for (const [made, dataset, save] of boxes) {
    const { box, cells } = onTheNote(made());
    respond = (url, init) => (init.method === 'POST' ? NOTE_ANSWER : { status: 200, body: D.page.dictation });
    SECOND_CLICK(dataset);
    await settle(20);
    assert.equal(D.page.editing, null, `${dataset.action}: its second click opens no box`);
    click(dataset);
    await settle(20);
    assert.notEqual(D.page.editing, null, `${dataset.action}: its first click opens the box`);
    box.value = dataset.action === 'edit-typed' ? '2027-01-15' : 'Synthetic words typed once.';
    cells[0].value = 'Perforator at the ankle';
    SECOND_CLICK({ action: save });
    await settle(20);
    assert.deepEqual(posted(), [], `${dataset.action}: the second click on ${save} sends nothing`);
    click({ action: save });
    await settle(30);
    assert.equal(posted().length, 1, `${dataset.action}: the first click on ${save} acts`);
  }
  D.endAll('test');
});

test('D800 (2): an act refused because the note changed since the page drew it - another tab\'s act, or the check\'s result - draws the note as the server now holds it and says so, his box kept open with his words', async () => {
  const note = CONTRACT.routes.find(item => item.name === 'note');
  assert.ok(note.refused.includes(CHANGED_SINCE_TEXT), 'the sentence is the contract\'s');
  const later = REVIEW();
  later.revision = 5;  // the note as the server holds it now
  const { box, said } = onTheNote(REVIEW());
  let reads = 0;
  respond = (url, init) => {
    if (init.method === 'POST') return { status: 409, body: { error: CHANGED_SINCE_TEXT, details: { refusal: 'changed' } } };
    reads += 1;
    return { status: 200, body: { ...D.page.dictation, review: later } };
  };
  Object.assign(D.page.dictation.review.not_in_note[0], { decided: true, decision: 'leave_out', choices: [], offers: [] });
  click({ action: 'edit-sentence', sentence: 's2' });
  await settle();
  box.value = 'The polyp was taken out, typed in this tab.';
  click({ action: 'save-line' });
  await settle(30);
  assert.equal(posted().length, 1);
  assert.ok(reads >= 1, 'the note is read again');
  assert.equal(D.page.dictation.review.revision, 5, 'and drawn as the server holds it now');
  assert.ok(said.includes(CHANGED_SINCE_TEXT), 'and it says so');
  assert.notEqual(D.page.editing, null, 'his box stays open');
  assert.equal(box.value, 'The polyp was taken out, typed in this tab.', 'with his words in it');
  D.endAll('test');
});

// --- D800 (3), the lead's, on lane B's combined refutation's LOWs: WT2-CASE-1 - "printed as" compared without case
test('D800 (3) (WT2-CASE-1): an Auto note\'s banner names a type once when its printed title differs from its picker title in capitals only, and with its printed title when they differ in words', () => {
  const { dom } = require(path.join(__dirname, 'mini_dom.cjs'));
  const banner = (title, print) => {
    const review = REVIEW();
    review.note_type = { title, print_title: print, choose_mode: 'auto', chosen_by: 'auto' };
    const detail = { id: DICTATION_ID, state: 'review', template: { id: 'general.follow_up', version: 2 }, choose_mode: 'auto', review };
    return dom(D.noteView(SHELL, detail, D.page)).one('#noteType').text.replace(/\s+/g, ' ').trim();
  };
  for (const [title, print] of [['Office follow-up visit', 'Office Follow-up Visit'], ['Procedure note', 'Procedure Note'],
    ['Post-operative visit', 'Post-operative Visit'], ['Medical weight management visit', 'Medical Weight Management Visit'],
    ['Post-bariatric follow-up visit', 'Post-bariatric Follow-up Visit']]) {
    assert.equal(banner(title, print), `Written as ${title} - Change`, `${title}: named once`);
  }
  assert.equal(banner('Colonoscopy', 'Colonoscopy Report'), 'Written as Colonoscopy (printed as Colonoscopy Report) - Change');
  assert.equal(banner('', 'Procedure Note'), 'Written as Procedure Note - Change', 'no picker title: the printed one');
});
// --- the lead's B4 brief (lane B): repair 3's two small left items, and D805 (d)'s naming of the row an entry sits in --
test('B4: an undecided self-correction\'s or repetition\'s entry says how to keep the first version - fixed words, nowhere else', () => {
  const prose = REVIEW();
  prose.not_in_note.push({ id: '24:26', start: 24, end: 26, positions: [24, 25], words: 'five, I', kind: 'set_aside',
    reason: 'self_correction', reason_label: 'Self-correction', decided: false, decision: '',
    choices: [{ choice: 'put_back', label: 'Keep both' }, { choice: 'leave_out', label: 'Keep the printed one' }],
    offers: [], kept_as: [], kept_as_words: '', used_positions: [], within: '' });
  const html = D.notInNoteView(prose);
  const part = (from, to) => html.slice(html.indexOf(`id="entry-${from}"`), to ? html.indexOf(`id="entry-${to}"`) : undefined);
  const first = '<p class="entry-first">To keep the first version instead, edit that value.</p>';
  assert.equal(D.FIRST_VERSION_TEXT, 'To keep the first version instead, edit that value.');
  assert.ok(part('20:21', '30:33').includes(first), 'the repetition says it');
  assert.ok(part('24:26').includes(first), 'the self-correction says it');
  assert.ok(!part('12:13', '20:21').includes(first), 'a filler does not');
  assert.ok(!part('30:33', '24:26').includes(first), 'words his edit took out do not');
  prose.not_in_note[1] = { ...prose.not_in_note[1], decided: true, decision: 'leave_out', choices: [] };
  assert.ok(!D.notInNoteView(prose).slice(0, D.notInNoteView(prose).indexOf('id="entry-30:33"')).includes(first),
    'once decided it is not said');
});

test('B4: while one note act is out, the note\'s other acts are drawn busy - out of use, the screen aria-busy - and given back when its answer is drawn; a note read only stays so', async () => {
  const main = { attributes: {}, setAttribute(name, value) { this.attributes[name] = value; },
    removeAttribute(name) { delete this.attributes[name]; } };
  const control = action => ({ disabled: false, dataset: { action } });
  let controls = [control('answer'), control('decide'), control('edit-sentence'), control('play-all'), control('add-row')];
  controls[2].disabled = true;  // out of use already (another rule's): never given back by this one
  const screen = onTheNote(REVIEW());
  doc.querySelectorAll = selector => (selector === '#main [data-action]' ? controls : []);
  const before = doc.querySelector;
  doc.querySelector = selector => (selector === '#main' ? main : before(selector));
  respond = (url, init) => (init.method === 'POST' ? { hold: true } : { status: 200, body: D.page.dictation });
  click({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' });
  await settle();
  assert.equal(posted().length, 1);
  assert.equal(main.attributes['aria-busy'], 'true', 'the screen marked busy');
  assert.deepEqual(controls.map(each => each.disabled), [true, true, true, false, true], 'every note act out of use, play not');
  assert.deepEqual(controls.map(each => each.dataset.busy), ['1', '1', undefined, undefined, '1']);
  // drawn again while it is out (a fresh drawing's controls): they are drawn busy too - but for one another rule
  // drew out of use, which this one never takes nor gives back
  controls = [control('answer'), control('decide'), control('play-all'), { disabled: true, dataset: { action: 'delete-sentence' } }];
  D.showNote(D.page.dictation);
  assert.deepEqual(controls.map(each => each.disabled), [true, true, false, true], 'a drawing while it is out: busy');
  respond = (url, init) => (init.method === 'POST' ? NOTE_ANSWER : { status: 200, body: D.page.dictation });
  held.shift().release(NOTE_ANSWER);
  await settle(30);
  assert.equal(D.page.noteActOut, null);
  assert.equal(main.attributes['aria-busy'], undefined, 'no longer busy');
  assert.deepEqual(controls.map(each => each.disabled), [false, false, false, true], 'given back - only what it took');
  assert.equal(screen.said.length >= 0, true);
  // a note read only meanwhile (a check out): its controls are not given back by the act's end
  controls = [control('answer'), control('decide')];
  respond = (url, init) => (init.method === 'POST' ? { hold: true } : { status: 200, body: D.page.dictation });
  click({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' });
  await settle();
  D.page.dictation.review.line_check = { state: 'checking', lines: 1, checked: 0 };
  held.shift().release(NOTE_ANSWER);
  await settle(30);
  assert.deepEqual(controls.map(each => each.disabled), [true, true], 'read only while the check is out');
  D.endAll('test');
});

// --- the lead's D811 (lane B's B5): a row's left-out words are ONE row item; MARKED a state of its own -----------------
const PART_ROW = ROW_LINES[1];
// TABLE_REVIEW with the filler 'about' inside row 2's part: no entry of its own (no choice, no hold) - row 2's row item
// answers it, which the server lists among the items and, with its part's positions, in `open`
function partReview() {
  const review = withColumns(TABLE_REVIEW());
  review.not_in_note[0] = { ...review.not_in_note[0], choices: [], offers: [], within: 'left_out:i4' };
  for (const line of review.lines) {
    for (const sentence of [...line.sentences, ...line.cells.flatMap(cell => cell.sentences)]) sentence.held_by = [];
  }
  review.items = [{ id: 'left_out:i4', kind: 'left_out', label: 'Words said in this row\'s part of your dictation are not in the note.',
    detail: `Superficial veins, row 2: you dictated 'Mid thigh about five millimeters'. Not in the note: 'about' (Filler). It prints: '${PART_ROW}'.`,
    decided: '', sentence: '', sentences: ['s6', 's7', 's8'], choices: [
      reviewChoice('keep_printed:left_out:i4', 'Keep the row as printed', { op: 'keep_printed', part: 'left_out:i4', text: PART_ROW }),
      reviewChoice('edit:s6', 'Edit Vein and segment', { op: 'edit', sentence: 's6' }, 'text'),
      reviewChoice('edit:s7', 'Edit Diameter', { op: 'edit', sentence: 's7' }, 'text'),
      reviewChoice('edit:s8', 'Edit Reflux', { op: 'edit', sentence: 's8' }, 'text'),
      reviewChoice('delete_item:i4', 'Delete the row', { op: 'delete_item', item: 'i4' }),
      reviewChoice('add_row:superficial', 'Add a row', { op: 'add_row', section: 'superficial' })] }];
  review.open = [{ id: 'left_out:i4', kind: 'left_out', part: 'left_out:i4', row: 'i4', section: 'superficial', start: 38, end: 43,
    positions: [40], left_out: [40], marks: [], text: PART_ROW, sentences: ['s6', 's7', 's8'] }];
  review.open_count = 1;
  return review;
}

test('D811 (2): a row item shows its part of the dictation with the left-out words marked, beside the row it prints; its answers are buttons, none pre-selected; MARKED is drawn only when the server marks it; its Add a row opens the table\'s own row box', () => {
  const review = partReview();
  const html = D.itemView(review.items[0], null, '', review);
  assert.ok(html.includes('<p class="part-words">Mid thigh <mark class="left-out">about</mark> five millimeters</p>'), html);
  assert.ok(html.includes(`<p class="part-row">It prints: <span class="part-row-text">${PART_ROW}</span></p>`), html);
  assert.equal(D.PART_ROW_TEXT, 'It prints:');
  for (const label of ['Keep the row as printed', 'Edit Vein and segment', 'Edit Diameter', 'Edit Reflux', 'Delete the row']) {
    assert.ok(html.includes(`>${label}</button>`), label);
  }
  assert.ok(html.includes('<button type="button" class="button" data-action="add-row" data-section="superficial">Add a row</button>'));
  assert.ok(!/autofocus|aria-pressed="true"|checked|selected/.test(html), 'no answer pre-selected');
  assert.ok(!html.includes('class="marked"'), 'not marked: no mark drawn');
  review.open[0].marks = ['start:12'];
  assert.ok(D.itemView(review.items[0], null, '', review).includes('<strong class="marked">Marked</strong> '), 'marked');
  // two runs of left-out words, each marked, the words between them plain; a part before a table's first row has no row
  review.open[0] = { ...review.open[0], left_out: [38, 40, 41], text: '' };
  const runs = D.itemView(review.items[0], null, '', review);
  assert.ok(runs.includes('<p class="part-words"><mark class="left-out">Mid</mark> thigh <mark class="left-out">about five</mark> millimeters</p>'), runs);
  assert.ok(!runs.includes('class="part-row"'));
  // its Keep sends the server's op as given; its Add a row is the table's own Add a row
  assert.deepEqual(D.itemAct(review.items[0], 'keep_printed:left_out:i4', ''), { op: 'keep_printed', part: 'left_out:i4', text: PART_ROW });
  onTheNote(partReview());
  click({ action: 'add-row', section: 'superficial' });
  assert.deepEqual(D.page.editing.target, { kind: 'row', section: 'superficial' });
});

test('D811 (2): an entry its row\'s item answers is drawn with no choice of its own and says so; only the item is counted; B4\'s "Said inside" is gone', () => {
  const review = partReview();
  const html = D.notInNoteView(review);
  const entry = html.slice(html.indexOf('id="entry-40:41"'));
  assert.equal(D.IN_ITEM_TEXT, 'These words are answered with their row\'s item, under Questions and gaps.');
  assert.ok(entry.includes(`<p class="entry-in-item">${D.IN_ITEM_TEXT.replace("'", '&#x27;')}</p>`), entry);  // drawn escaped
  assert.ok(!entry.includes('<div class="choices">'), 'no choice of its own');
  assert.ok(!entry.includes('Needs your choice'));
  assert.ok(!html.includes('Said inside') && !html.includes('entry-within'));
  assert.equal(D.WITHIN_TEXT, undefined, 'superseded');
  assert.deepEqual(D.openCount(review), { page: 1, server: 1, shown: 1, signable: false });
  review.items = [];
  review.open = [];
  review.open_count = 0;
  review.not_in_note[0] = { ...review.not_in_note[0], decided: true, decision: 'leave_out' };
  assert.deepEqual(D.openCount(review), { page: 0, server: 0, shown: 0, signable: true });
  const decided = D.notInNoteView(review);
  assert.ok(decided.includes('<span class="entry-done">Decided</span>') && !decided.includes('entry-in-item'));
});

// --- the lead's D818 (lane B's B6, after round 4 of the refutation) -------------------------------------------------
// lane N's sentence for a row-start read not made (checks.STARTS_UNREAD_NOTE), which a table section of the review carries
const STARTS_NOT_MADE = 'Where each new segment starts in the table dictation could not be checked: read the words the tables leave out yourself.';
// partReview as the server sends it since D818 (E): the row item's own Delete the row names its part, and the item and its
// open entry say every word that Delete leaves out
const DELETE_SAYS = `Delete the row takes '${PART_ROW}' out of the note and leaves out every word of its part: 'about'.`;
function heldReview() {
  const review = partReview();
  review.items[0].detail += ` ${DELETE_SAYS}`;
  review.items[0].choices = review.items[0].choices.map(choice => (choice.choice === 'delete_item:i4'
    ? reviewChoice('delete_item:i4', 'Delete the row', { op: 'delete_item', item: 'i4', part: 'left_out:i4' }) : choice));
  review.open[0].delete_says = DELETE_SAYS;
  return review;
}

test('D833 (B-3): no read is expected of a table note, so none can fail - the Sign box and before Sign draw no word of a read not made, whatever a payload of the parked check carries (D818 (D)\'s drawing removed)', () => {
  const review = resolvedTable(TABLE_REVIEW());
  const plain = D.signBoxText(review);
  const quiet = D.beforeSignView(review, D.openCount(review));
  assert.equal(D.startsUnread, undefined, 'nothing reads the parked words');
  review.sections = review.sections.map(section => ({ ...section, starts_unread: STARTS_NOT_MADE }));
  assert.equal(D.signBoxText(review), plain);
  assert.ok(D.signBoxText(review, false).endsWith(`A letter is not sent for coding. ${D.TABLES_CHECKED_TEXT}`));
  assert.equal(D.beforeSignView(review, D.openCount(review)), quiet);
  assert.ok(!quiet.includes('starts-unread'));
  assert.deepEqual(D.openCount(review), { page: 0, server: 0, shown: 0, signable: true });
});

test('D818 (E): while a row item asks words, the row\'s other Deletes are held - the grid\'s and the row check item\'s, drawn held, pointing to the item and sending nothing - and the item\'s own Delete the row, which says every word it leaves out, is sent as given', async () => {
  const review = heldReview();
  review.items.push(TABLE_REVIEW().items[0]);  // the row check's finding of row i4, with its Delete the row
  review.open.push({ id: 'row:i4' });
  review.open_count = 2;
  const { screen } = await drawnTable(review);
  const html = screen.main.innerHTML;
  // R5-ACTS-3 (lane B's B6b): drawn held for a screen reader too - aria-disabled, described by its held words
  const row = html.slice(html.indexOf('data-item="i4" aria-disabled="true"'));
  assert.ok(row.startsWith(`data-item="i4" aria-disabled="true" aria-describedby="row-held-i4">Delete the row</button><span class="held" id="row-held-i4">${D.ROW_ITEM_HELD_TEXT}</span>`), row.slice(0, 300));
  assert.equal(D.ROW_ITEM_HELD_TEXT, 'Held until you answer the words this row leaves out, under Questions and gaps');
  assert.equal((html.match(/class="held"/g) || []).length, 1, 'row i3 and the perforator row are not held');
  assert.equal(D.rowHeld(review, 'i4'), true);
  assert.equal(D.rowHeld(review, 'i3'), false);
  for (const dataset of [{ action: 'delete-row', item: 'i4' }, { action: 'answer', item: 'row:i4', choice: 'delete_item' }]) {
    requests.length = 0;
    click(dataset);
    await settle();
    assert.deepEqual(posted(), [], `${dataset.action}: nothing sent while the row item asks`);
    assert.equal(screen.state.error.noteError, D.ROW_ITEM_HELD_TEXT, `${dataset.action}: said, pointing to the item`);
  }
  // the item's own Delete the row: its words said beside it (its description), and sent as the server gave it
  const item = D.itemView(review.items[0], null, '', review);
  assert.ok(item.includes('aria-describedby="delete-says-left_out:i4">Delete the row</button>'), item);
  assert.ok(item.includes(`<p class="delete-says" id="delete-says-left_out:i4">${DELETE_SAYS.replaceAll("'", '&#x27;')}</p>`), item);
  requests.length = 0;
  click({ action: 'answer', item: 'left_out:i4', choice: 'delete_item:i4' });
  await settle();
  assert.deepEqual(posted(), [{ draft: 9, revision: 6, op: { op: 'delete_item', item: 'i4', part: 'left_out:i4' } }]);
  D.endAll('test');
});

test('ACTS-R4-4 (D818 (F)): before Sign, words a row item answers are not listed a second time beside that item', () => {
  const review = partReview();
  const html = D.beforeSignView(review, D.openCount(review));
  assert.ok(!html.includes('Not in the note: “about”'), html);
  assert.ok(html.includes(`<li>${D.escapeHtml(review.items[0].label)}</li>`), html);
  assert.equal((html.match(/<li>/g) || []).length, 1, 'one line, as the one item counted');
  assert.ok(html.includes('<span id="openCount" role="status">1</span>'));
});

test('ROWS-R4-7 (D818 (F)): an entry inside the words before a table\'s first row says it is answered with that item - never with a row\'s', () => {
  const review = partReview();
  review.not_in_note[0].within = 'left_out:before:superficial';
  const html = D.notInNoteView(review);
  assert.equal(D.BEFORE_ITEM_TEXT, 'These words are answered with the item of the words said before the table\'s first row, under Questions and gaps.');
  assert.ok(html.includes(`<p class="entry-in-item">${D.escapeHtml(D.BEFORE_ITEM_TEXT)}</p>`), html);
  assert.ok(!html.includes(D.escapeHtml(D.IN_ITEM_TEXT)));
  assert.deepEqual(D.openCount(review), { page: 1, server: 1, shown: 1, signable: false }, 'counted once, as the item');
});

// --- the lead's D828 (lane B's B6b): the left-out words grouped by the labels of one read -------------------------------
const QUESTION_ID = 'question:conflict:i3+i4|s1+s2';
const QUESTION_KEY = 'a'.repeat(32);
// partReview's draft as its labels group it: row 2's left-out 'about' asked by ONE flagged question of rows 1 and 2 (a
// merge), drawn with its segments' words, MARKED, its answers lane N's ops (Keep the rows as printed: {op: answer, ...})
function questionReview() {
  const review = partReview();
  review.not_in_note[0] = { ...review.not_in_note[0], within: QUESTION_ID };
  review.items = [{ id: QUESTION_ID, kind: 'question', label: 'These rows and the segments of your dictation do not match one to one.',
    detail: "You dictated: 'Mid thigh about five millimeters'. Not in the note: 'about' (Filler). Marked: a row prints words of more than one segment of your dictation.",
    decided: '', sentence: '', sentences: ['s3', 's4', 's5', 's6', 's7', 's8'], choices: [
      reviewChoice(`keep_printed:${QUESTION_ID}`, 'Keep the rows as printed',
        { op: 'answer', question: QUESTION_ID, choice: 'keep_printed', key: QUESTION_KEY }),
      reviewChoice('edit:s7', 'Edit Superficial veins, row 2, Diameter', { op: 'edit', sentence: 's7' }, 'text'),
      reviewChoice('delete_item:i4', 'Delete Superficial veins, row 2', { op: 'delete_item', item: 'i4' }),
      reviewChoice('add_row:superficial', 'Add a row', { op: 'add_row', section: 'superficial' })] }];
  review.open = [{ id: QUESTION_ID, kind: 'question', question: 'conflict', rows: ['i3', 'i4'], segments: [1, 2], start: 38,
    end: 43, positions: [40], left_out: [40], reasons: ['row_two_segments'], marks: ['flag:row_two_segments'], text: PART_ROW,
    not_checked: false, key: QUESTION_KEY, sentences: ['s3', 's4', 's5', 's6', 's7', 's8'] }];
  return review;
}

test('D828 (2): a segment question is drawn with its segments\' words, the left-out ones marked, MARKED when flagged; its answers are buttons, none pre-selected, each sending lane N\'s op as given', async () => {
  const review = questionReview();
  const html = D.itemView(review.items[0], null, '', review);
  assert.ok(html.includes('<strong class="marked">Marked</strong> '), html);
  assert.ok(html.includes('<p class="part-words">Mid thigh <mark class="left-out">about</mark> five millimeters</p>'), html);
  for (const label of ['Keep the rows as printed', 'Edit Superficial veins, row 2, Diameter', 'Delete Superficial veins, row 2']) {
    assert.ok(html.includes(`>${label}</button>`), label);
  }
  assert.ok(!/autofocus|aria-pressed="true"|checked|selected/.test(html), 'no answer pre-selected');
  review.open[0].marks = [];
  assert.ok(!D.itemView(review.items[0], null, '', review).includes('class="marked"'), 'unflagged: not marked');
  await drawnTable(questionReview());
  requests.length = 0;
  click({ action: 'answer', item: QUESTION_ID, choice: `keep_printed:${QUESTION_ID}` });
  await settle();
  assert.deepEqual(posted(), [{ draft: 9, revision: 6, op: { op: 'answer', question: QUESTION_ID, choice: 'keep_printed', key: QUESTION_KEY } }]);
  D.endAll('test');
});

test('D828 (3): words his Delete took out and did not decide - an opener - are asked again by themselves: Put it back at the head of the rows it opens, or Leave it out, sent as given', async () => {
  const RUN = 'run:36:38';
  const review = withColumns(resolvedTable(TABLE_REVIEW()));
  review.items = [{ id: RUN, kind: 'run', label: 'Words that name the rows after them (such as a leg) are not in the note.',
    detail: "You dictated: 'left leg.'. Words that belong to another section of the note are typed there.", decided: '',
    sentence: '', sentences: [], choices: [
      reviewChoice('put_back:s6', 'Put it back at the head of Superficial veins, row 2, Vein and segment',
        { op: 'answer', question: RUN, choice: 'put_back', sentence: 's6', key: QUESTION_KEY }),
      reviewChoice('leave_out', 'Leave it out', { op: 'answer', question: RUN, choice: 'leave_out', key: QUESTION_KEY })] }];
  review.open = [{ id: RUN, kind: 'run', klass: 'opener', positions: [36, 37], offers: ['s6'], key: QUESTION_KEY, not_checked: false,
    sentences: [] }];
  review.open_count = 1;
  review.can_sign = false;
  const html = D.itemView(review.items[0], null, '', review);
  assert.ok(html.includes('>Put it back at the head of Superficial veins, row 2, Vein and segment</button>'), html);
  assert.ok(html.includes('>Leave it out</button>'));
  assert.ok(!html.includes('class="marked"') && !html.includes('part-words'), 'a run quotes its words in its detail');
  await drawnTable(review);
  requests.length = 0;
  click({ action: 'answer', item: RUN, choice: 'put_back:s6' });
  await settle();
  assert.deepEqual(posted(), [{ draft: 9, revision: 6, op: { op: 'answer', question: RUN, choice: 'put_back', sentence: 's6', key: QUESTION_KEY } }]);
  D.endAll('test');
});

test('D833 (B-3): no failure-mode banner - the labelling read\'s failure words (D828 (5)), were a payload to carry them, are drawn nowhere on the review screen', async () => {
  const LABELS_UNREAD = 'Which row each word of the table dictation is about could not be read: the rows were not checked for merged or missing segments. Read the words the tables leave out yourself.';
  const review = resolvedTable(TABLE_REVIEW());
  const plain = D.signBoxText(review);
  review.sections = review.sections.map(section => ({ ...section, starts_unread: LABELS_UNREAD }));
  assert.equal(D.signBoxText(review), plain);
  const { screen } = await drawnTable(review);
  assert.ok(!screen.main.innerHTML.includes('could not be read'), screen.main.innerHTML);
  D.endAll('test');
});

// --- the lead's D833 (lane B's B6c): a table's rows checked by eye against the dictation drawn beside it ---------------
// TABLE_REVIEW as lane N's review carries it: each table section's items, each cell a sentence whose `positions` are the
// dictated words it prints, and the transcript lines the rows print from (S3, S4 the superficial rows, S5 the section's
// sentence, S6 the perforator row, whose 'with reflux.' the writer left out). Made-up words only.
function byEyeReview() {
  const review = withColumns(resolvedTable(TABLE_REVIEW()));
  const words = (label, start, text) => ({ label, words: text.split(' ').map((word, at) => reviewWord(start + at, word)) });
  review.transcript = [
    words('S3', 26, 'Great saphenous vein at the junction six millimeters with reflux of two seconds.'),
    words('S4', 39, 'Mid thigh five millimeters no reflux.'),
    words('S5', 45, 'The small saphenous vein is not dilated.'),
    words('S6', 52, 'Perforator at the mid calf three millimeters with reflux.'),
  ];
  const cell = (id, from, to) => ({ id, positions: Array.from({ length: to - from }, (_, at) => from + at) });
  const items = {
    superficial: [{ id: 'i3', sentences: [cell('s3', 26, 32), cell('s4', 32, 34), cell('s5', 34, 39)] },
      { id: 'i4', sentences: [cell('s6', 39, 41), cell('s7', 41, 43), cell('s8', 43, 45)] },
      { id: 'i5', sentences: [cell('s9', 45, 52)] }],
    perforators: [{ id: 'i7', sentences: [cell('s11', 52, 57), cell('s12', 57, 59)] }],
  };
  review.sections = review.sections.map(section => ({ ...section, starts_unread: '', items: items[section.key] }));
  return review;
}
const ROW_MARK = (row, words) => `<mark class="row-words"><span class="row-tag">Row ${row}</span> ${words}</mark>`;
const ROWS_MARK = (rows, words) => `<mark class="row-words"><span class="row-tag">Rows ${rows}</span> ${words}</mark>`;

test('D833 (B-4): beside each table, the lines of his dictation its rows print, each row\'s words marked with its row number - from the cells\' own located words; plain words between', () => {
  const review = byEyeReview();
  const lines = D.noteLines(review);
  const superficial = lines.findIndex(line => line.kind === 'row');
  assert.equal(D.tableDictationView(review, lines, superficial, superficial + 2),
    `<div class="table-dictation"><p class="table-dictation-title">${D.escapeHtml(D.TABLE_DICTATION_TEXT)}</p>`
    + `<p class="dictation-line">${ROW_MARK(1, 'Great saphenous vein at the junction six millimeters with reflux of two seconds.')}</p>`
    + `<p class="dictation-line">${ROW_MARK(2, 'Mid thigh five millimeters no reflux.')}</p></div>`);
  const perforator = lines.findIndex(line => line.kind === 'row' && line.section === 'perforators');
  assert.equal(D.tableDictationView(review, lines, perforator, perforator + 1),
    `<div class="table-dictation"><p class="table-dictation-title">${D.escapeHtml(D.TABLE_DICTATION_TEXT)}</p>`
    + `<p class="dictation-line">${ROW_MARK(1, 'Perforator at the mid calf three millimeters')} with reflux.</p></div>`,
    'the words its row leaves out drawn plain, in their place');
  assert.equal(D.TABLE_DICTATION_TEXT, 'Your dictation for this table, each row\'s words marked with its row number:');
});

test('D833 (B-4): a return the writer put in its row is marked with that row where it was said - every line from the table\'s first to its last drawn, the ones between plain; a row of his typed words marks nothing; every word escaped', () => {
  const review = byEyeReview();
  const superficial = review.sections.find(section => section.key === 'superficial');
  superficial.items[0].sentences[2].positions = [55, 56, 57, 58];  // row 1's reflux cell: words said in S6
  review.transcript[3].words[0].text = '<b>Perforator';
  const lines = D.noteLines(review);
  const start = lines.findIndex(line => line.kind === 'row');
  const html = D.tableDictationView(review, lines, start, start + 2);
  assert.ok(html.includes(`<p class="dictation-line">${ROW_MARK(1, 'Great saphenous vein at the junction six millimeters')} with reflux of two seconds.</p>`), html);
  assert.ok(html.includes('<p class="dictation-line">The small saphenous vein is not dilated.</p>'), 'a line between: plain');
  assert.ok(html.includes(`<p class="dictation-line">&lt;b&gt;Perforator at the ${ROW_MARK(1, 'mid calf three millimeters')} with reflux.</p>`), html);
  for (const item of superficial.items) for (const sentence of item.sentences) sentence.positions = [];
  assert.equal(D.tableDictationView(review, lines, start, start + 2), '', 'nothing he dictated prints: nothing drawn');
});

test('D833 (B-4): the page draws it right after its table and before its Add a row, outside every piece the page reads back - the drawn note is the note, and Sign signs it', async () => {
  const review = byEyeReview();
  const { screen } = await drawnTable(review);
  const html = screen.main.innerHTML;
  const table = html.indexOf('<table class="note-table">');
  const view = html.indexOf('<div class="table-dictation">', table);
  const add = html.indexOf('<p class="table-add">', table);
  assert.ok(table >= 0 && view > html.indexOf('</table>', table) && view < add, html);
  assert.equal(screen.find('#noteLines .table-dictation').length, 2, 'one beside each table');
  assert.equal(screen.find('#noteLines .table-dictation .line-text').length, 0, 'none of it is a piece of the note');
  assert.equal(D.drawnNote(review), review.shown_text);
  D.endAll('test');
});

test('D833 (B-4): reachable by a keyboard and a screen reader as drawn - text and marks only, each mark opening with its row\'s number as words; nothing to hover, no link, no focus trap', () => {
  const review = byEyeReview();
  const lines = D.noteLines(review);
  const start = lines.findIndex(line => line.kind === 'row');
  const html = D.tableDictationView(review, lines, start, start + 2);
  assert.ok(!/<(a|button|input|select|textarea)\b|tabindex|title=|onmouse|aria-hidden|role=/.test(html), html);
  for (const mark of html.match(/<mark[^>]*>.*?<\/mark>/g)) assert.match(mark, /^<mark class="row-words"><span class="row-tag">Rows? \d+(?:(?:, \d+)* and \d+)?<\/span> /);
});

test('D838 (B), R6-VIEW-1: a word two rows print carries BOTH rows\' marks - "Rows 1 and 2" on the words they share, each row\'s own words its own mark; nothing else of the view changes', () => {
  const review = byEyeReview();
  const superficial = review.sections.find(section => section.key === 'superficial');
  superficial.items[1].sentences[1].positions = [32, 33];  // row 2's diameter prints row 1's 'six millimeters' (N6: used twice)
  const lines = D.noteLines(review);
  const start = lines.findIndex(line => line.kind === 'row');
  const html = D.tableDictationView(review, lines, start, start + 2);
  assert.ok(html.includes(`<p class="dictation-line">${ROW_MARK(1, 'Great saphenous vein at the junction')} `
    + `${ROWS_MARK('1 and 2', 'six millimeters')} ${ROW_MARK(1, 'with reflux of two seconds.')}</p>`), html);
  assert.ok(html.includes(`<p class="dictation-line">${ROW_MARK(2, 'Mid thigh')} five millimeters ${ROW_MARK(2, 'no reflux.')}</p>`),
    'row 2\'s own words its own mark; the words it no longer prints plain');
  assert.ok(!/<(a|button|input|select|textarea)\b|tabindex|title=|onmouse|aria-hidden|role=/.test(html), 'text and marks only');
});

test('D838 (B), R6-VIEW-1: three rows printing one word - "Rows 1, 2 and 3", in row order; a row that prints none of it keeps its own mark', () => {
  const words = (label, start, text) => ({ label, words: text.split(' ').map((word, at) => reviewWord(start + at, word)) });
  const cell = (id, positions) => ({ id, positions });
  const review = {
    transcript: [words('S1', 0, 'Both great saphenous veins measure six millimeters, small saphenous four millimeters.')],
    sections: [{ key: 'superficial', items: [
      { id: 'r1', sentences: [cell('a', [1, 2, 3]), cell('b', [5, 6])] },
      { id: 'r2', sentences: [cell('c', [0]), cell('d', [5, 6])] },
      { id: 'r3', sentences: [cell('e', [7, 8]), cell('f', [5, 6])] },
      { id: 'r4', sentences: [cell('g', [9, 10])] }] }],
  };
  const lines = ['r1', 'r2', 'r3', 'r4'].map(item => ({ kind: 'row', section: 'superficial', item }));
  const html = D.tableDictationView(review, lines, 0, 4);
  assert.ok(html.includes(`<p class="dictation-line">${ROW_MARK(2, 'Both')} ${ROW_MARK(1, 'great saphenous veins')} measure `
    + `${ROWS_MARK('1, 2 and 3', 'six millimeters,')} ${ROW_MARK(3, 'small saphenous')} ${ROW_MARK(4, 'four millimeters.')}</p>`), html);
});

test('D843 (C), R7-VIEW-L1: the grid numbers its rows as the dictation view beside it does - each row opens with a row header "Row N" (row 1 its table\'s first) a screen reader names the row by; the header row\'s first cell empty; the note the page reads back, and its digest, unchanged', async () => {
  reset();
  const { dom } = require(path.join(__dirname, 'mini_dom.cjs'));
  const review = byEyeReview();
  const root = dom(D.noteView(SHELL, tableDetail(review), D.page));
  const [superficial, perforators] = root.all('#noteLines table');
  const headers = table => table.all('tbody tr').map(row => [row.children.find(child => typeof child !== 'string')?.tag,
    row.one('th')?.attr('scope'), row.one('th')?.text]);
  assert.deepEqual(headers(superficial), [['th', 'row', 'Row 1'], ['th', 'row', 'Row 2']]);
  assert.deepEqual(headers(perforators), [['th', 'row', 'Row 1']], 'each table numbers its own rows');
  for (const table of [superficial, perforators]) {
    const first = table.one('thead tr').children.find(child => typeof child !== 'string');
    assert.deepEqual([first.tag, first.text], ['td', ''], 'the column of row numbers has no title');
    assert.equal(table.all('th[scope="row"] .line-text').length, 0, 'a row number is no piece of the note');
  }
  // the view beside each table says the same numbers the grid shows
  const lines = D.noteLines(review);
  const start = lines.findIndex(line => line.kind === 'row');
  const tags = [...D.tableDictationView(review, lines, start, start + 2).matchAll(/<span class="row-tag">(Rows? [^<]*)<\/span>/g)].map(m => m[1]);
  assert.deepEqual([...new Set(tags)], ['Row 1', 'Row 2']);
  const { screen } = await drawnTable(review);
  assert.ok(!screen.find('#noteLines .line-text').some(span => /^Row \d/.test(span.text ?? span.textContent ?? '')), 'nothing read back says Row');
  assert.equal(D.drawnNote(review), review.shown_text, 'the drawn note is the note: its digest unchanged');
  D.endAll('test');
});

test('D843 (A) (3): the same words said more than once - each cell\'s same_words, every copy of them - carry every row printing one of them: "Rows 1 and 2" on each copy, a row\'s other words its own mark; no same_words, no change', () => {
  const words = (label, start, text) => ({ label, words: text.split(' ').map((word, at) => reviewWord(start + at, word)) });
  const cell = (id, positions, same = []) => ({ id, positions, same_words: same });
  // 0 Proximal 1 thigh 2 6.5, 3 reflux 4 2.4, 5 mid 6 6.5, 7 reflux 8 2.4.
  const review = {
    transcript: [words('S1', 0, 'Proximal thigh 6.5, reflux 2.4, mid 6.5, reflux 2.4.')],
    sections: [{ key: 'superficial', items: [
      { id: 'r1', sentences: [cell('a', [0, 1]), cell('b', [2], [2, 6]), cell('c', [3, 4], [3, 4, 7, 8])] },
      { id: 'r2', sentences: [cell('d', [5]), cell('e', [6], [2, 6]), cell('f', [7, 8], [3, 4, 7, 8])] }] }],
  };
  const lines = ['r1', 'r2'].map(item => ({ kind: 'row', section: 'superficial', item }));
  assert.ok(D.tableDictationView(review, lines, 0, 2).includes(`<p class="dictation-line">${ROW_MARK(1, 'Proximal thigh')} `
    + `${ROWS_MARK('1 and 2', '6.5, reflux 2.4,')} ${ROW_MARK(2, 'mid')} ${ROWS_MARK('1 and 2', '6.5, reflux 2.4.')}</p>`),
  D.tableDictationView(review, lines, 0, 2));
  for (const item of review.sections[0].items) for (const each of item.sentences) each.same_words = [];
  assert.ok(D.tableDictationView(review, lines, 0, 2).includes(`<p class="dictation-line">${ROW_MARK(1, 'Proximal thigh 6.5, reflux 2.4,')} `
    + `${ROW_MARK(2, 'mid 6.5, reflux 2.4.')}</p>`), 'each row\'s own copy alone without them');
  for (const item of review.sections[0].items) for (const each of item.sentences) delete each.same_words;
  assert.ok(D.tableDictationView(review, lines, 0, 2).includes(`${ROW_MARK(2, 'mid 6.5, reflux 2.4.')}`), 'a review without the key: as before');
});

// D838 (C), GATE-R6-2: the review lane N sends for a draft it cannot read (checks.Evaluation.review(): readable false, the
// reason, the refusal sentence, open_count 1, can_sign false; compose adds the draft, revision and signed)
const UNREADABLE_REVIEW = () => ({ readable: false, reason: 'replay', refusal: 'The note could not be written from this dictation. Try again, or discard it.',
  open_count: 1, can_sign: false, schema: 'dictation-review@1', dictation: DICTATION_ID, draft: 9, revision: 3, signed: false });

test('D838 (C), GATE-R6-2: a draft the server cannot read draws the server\'s own refusal sentence and V1-D-9\'s way out - Try again in its own note type, or Discard - never an empty note\'s "Every word you confirmed is in the note.", a count, a mismatch to reload, or Sign', () => {
  for (const choose of ['doctor', 'auto']) {
    const html = D.noteView(SHELL, { id: DICTATION_ID, state: 'review', choose_mode: choose, template: { id: 'gi.colonoscopy', version: 1 },
      review: UNREADABLE_REVIEW() }, D.page);
    assert.ok(html.includes('<p class="refusal" role="status">The note could not be written from this dictation. Try again, or discard it.</p>'), html);
    assert.match(html, /data-action="try-again">Try again</);
    assert.match(html, /data-action="discard">Discard</);
    assert.ok(html.includes('id="noteError"'), 'a refused Try again is said on this screen');
    for (const never of ['Every word you confirmed is in the note.', 'Before you sign', 'count differently', 'data-action="sign"',
      'Not in the note', 'Questions and gaps', 'note-lines']) assert.ok(!html.includes(never), `${choose}: ${never}`);
  }
  const own = D.noteView(SHELL, { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 },
    review: { ...UNREADABLE_REVIEW(), refusal: '' } }, D.page);
  assert.ok(own.includes(D.REFUSAL_TEXT), 'no sentence from the server: V1-D-9\'s own words');
  const other = D.noteView(SHELL, { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 },
    review: { ...UNREADABLE_REVIEW(), refusal: 'Made-up <refusal> words.' } }, D.page);
  assert.ok(other.includes('<p class="refusal" role="status">Made-up &lt;refusal&gt; words.</p>'), 'the server\'s own sentence, escaped');
});

test('D838 (C), GATE-R6-2: Try again on an unreadable draft asks the server to write it again in its own note type - the server\'s write-again, once', async () => {
  reset();
  const screen = liveDocument();
  doc = screen.doc;
  respond = (url, init) => ((init.method || 'GET') === 'POST' && url.endsWith('/write-again')
    ? { status: 200, body: { dictation: DICTATION_ID, job: 5, state: 'writing' } }
    : url === `/api/dictations/${DICTATION_ID}`
      ? { status: 200, body: { id: DICTATION_ID, state: 'review', template: { id: 'gi.colonoscopy', version: 1 }, times: {},
        transcript: { machine: null, doctor: { text: 'w' } }, review: UNREADABLE_REVIEW() } }
      : { status: 200, body: { dictations: [] } });
  await D.openDictation(DICTATION_ID);
  assert.match(screen.main.innerHTML, /data-action="try-again"/);
  assert.ok(!screen.main.innerHTML.includes('Every word you confirmed is in the note.'));
  click({ action: 'try-again' });
  await settle(20);
  const sent = requests.filter(r => r.method === 'POST' && r.url.endsWith('/write-again'));
  assert.equal(sent.length, 1);
  assert.deepEqual(JSON.parse(sent[0].body), { template: 'gi.colonoscopy' });
  D.endAll('test');
});

test('D833 (B-5): the Sign box of a note that prints a table says he has checked each table\'s rows against his dictation - one sentence, no new click; a note without a table, or a table that prints no row, as before', () => {
  const review = byEyeReview();
  assert.equal(D.TABLES_CHECKED_TEXT, 'By signing, you confirm you have checked each table\'s rows against your dictation.');
  assert.equal(D.signBoxText(review), 'Sign this note for ZZPATIENTZZ Synthetic, born 1 Jan 1970, as Dr Synthetic Signer? It will be printed as PDF '
    + `and Word and sent for coding. ${D.TABLES_CHECKED_TEXT}`);
  assert.ok(D.signBoxText(review, false).endsWith(`A letter is not sent for coding. ${D.TABLES_CHECKED_TEXT}`));
  const plain = REVIEW();
  assert.ok(!D.signBoxText(plain).includes(D.TABLES_CHECKED_TEXT), 'a note without a table');
  review.lines = review.lines.filter(line => line.kind !== 'row');
  assert.ok(!D.signBoxText(review).includes(D.TABLES_CHECKED_TEXT), 'a table that prints no row');
});

test('R5-ACTS-3: the grid\'s Delete held while its row item asks is said held to a screen reader too - aria-disabled, described by its held words; an unheld Delete is plain', async () => {
  const { screen } = await drawnTable(heldReview());
  const html = screen.main.innerHTML;
  assert.ok(html.includes(`data-item="i4" aria-disabled="true" aria-describedby="row-held-i4">Delete the row</button><span class="held" id="row-held-i4">${D.ROW_ITEM_HELD_TEXT}</span>`), html);
  assert.ok(html.includes('data-item="i3">Delete the row</button>'), 'row 1 is not held');
  D.endAll('test');
});

// lane B's B6f (the lead's D854 (3), R8-VIEW-2 - live since release 4.2): a used-twice item's choices as lane N names them
// now - each its own id, bound to the sentence its act keeps the words in ('place:<sentence id>') - so each "Keep it in ..."
// button carries its own choice and sends its own act; an id two choices share (release 4.2's 'place' for every choice)
// names neither, and the page sends nothing for it rather than the first one's act
const usedTwiceItem = (first, second, firstLabel, secondLabel) => ({ id: 'n6:20:23', kind: 'used_twice', label: 'Used twice: reflux 2 seconds.',
  detail: '', decided: '', sentence: '', sentences: [first, second], choices: [
    { choice: `place:${first}`, label: `Keep it in ${firstLabel}`, text: '', op: { op: 'place', start: 20, end: 23, sentence: first } },
    { choice: `place:${second}`, label: `Keep it in ${secondLabel}`, text: '', op: { op: 'place', start: 20, end: 23, sentence: second } }] });

test('D854 (3), R8-VIEW-2: each choice of a used-twice item is its own - its button carries its own id and sends its own act, in a note with a table and in one without; an id two choices share sends nothing', async () => {
  for (const [review, first, second, firstLabel, secondLabel] of [
    [resolvedTable(TABLE_REVIEW()), 's5', 's8', 'Superficial veins, row 1, Reflux', 'Superficial veins, row 2, Reflux'],
    [resolved(REVIEW()), 's1', 's2', 'Findings, item 1', 'Findings, item 2']]) {
    const item = usedTwiceItem(first, second, firstLabel, secondLabel);
    const html = D.itemView(item, null, '', { open: [] });
    const buttons = [...html.matchAll(/data-item="n6:20:23" data-choice="([^"]*)"[^>]*>([^<]*)<\/button>/g)].map(match => [match[1], match[2]]);
    assert.deepEqual(buttons, [[`place:${first}`, `Keep it in ${firstLabel}`], [`place:${second}`, `Keep it in ${secondLabel}`]], html);
    for (const [choice, sentence] of [[`place:${first}`, first], [`place:${second}`, second]]) {
      onTheNote(Object.assign(review, { items: [item], open_count: 1, can_sign: false }));
      respond = (url, init) => (init.method === 'POST' ? NOTE_ANSWER : { status: 200, body: D.page.dictation });
      click({ action: 'answer', item: 'n6:20:23', choice });
      await settle(30);
      assert.deepEqual(posted().map(body => body.op), [{ op: 'place', start: 20, end: 23, sentence }], `${choice} sends its own act`);
      D.endAll('test');
    }
    const shared = { ...item, choices: item.choices.map(choice => ({ ...choice, choice: 'place' })) };
    assert.equal(D.itemAct(shared, 'place', ''), null, 'two choices named alike: neither is the one pressed');
    onTheNote(Object.assign(review, { items: [shared], open_count: 1, can_sign: false }));
    click({ action: 'answer', item: 'n6:20:23', choice: 'place' });
    await settle(30);
    assert.deepEqual(posted(), [], 'nothing sent for an id two choices share');
    D.endAll('test');
  }
});

// --- lane B's B6m (the lead's D896 Q2, round 14's R14-VIEW-1 and R14-VIEW-2): the page waits visibly for the table check ----
const TABLE_CHECK_SAYS = 'A second reading of your dictation checks the table rows: every answer waits for it, and so does Sign.';
const TABLE_CHECK_ACT = 'A second reading of your dictation checks the table rows, and every answer waits for it, so this answer was not made. Answer again when it ends.';
function tableCheckDetail(out, job = 'queued') {
  const review = REVIEW();
  if (out) {
    review.items = [...review.items, { id: 'table_check', kind: 'table_check', label: TABLE_CHECK_SAYS, detail: '', decided: '',
      sentence: '', sentences: [], choices: [] }];
    review.open = [...review.open, { id: 'table_check', kind: 'table_check' }];
    review.open_count += 1;
  }
  return { ...checkDetail(review), processing: { job: out ? { kind: 'check_table', state: job } : null, responding: true } };
}
// a document that keeps the focus as a browser does: focus() moves it to that element; a drawing of #main drops a focus
// inside it to <body> (each named element stands for one drawn in #main); the draws counted
function focusingDocument(names) {
  const focused = [];
  const extra = {};
  for (const name of names) extra[`#${name}`] = element({ focus() { focused.push(name); screen.doc.activeElement = this; } });
  const screen = liveDocument(extra);
  screen.doc.body = { dataset: {} };
  screen.doc.activeElement = screen.doc.body;
  screen.main.focus = () => { focused.push('main'); screen.doc.activeElement = screen.main; };
  const counted = { draws: 0 };
  const own = Object.getOwnPropertyDescriptor(screen.main, 'innerHTML');
  Object.defineProperty(screen.main, 'innerHTML', { get: own.get, set(value) {
    counted.draws += 1;
    own.set.call(this, value);
    if (screen.doc.activeElement !== screen.doc.body) screen.doc.activeElement = screen.doc.body;
  } });
  return { screen, focused, counted, extra };
}

test('B6m Q2 (R14-VIEW-1): a table note whose check is out is drawn read only, says so at its top with the focus there, is polled, keeps its drawing and his focus through polls that find it the same, and its end draws the note again with the focus on the screen - never <body>', async () => {
  reset();
  const { screen, focused, counted } = focusingDocument(['tableCheck']);
  doc = screen.doc;
  let out = true;
  respond = () => ({ status: 200, body: tableCheckDetail(out) });
  await D.openDictation(DICTATION_ID);
  const html = screen.main.innerHTML;
  const said = `<p class="checking" id="tableCheck" role="status" tabindex="-1">${TABLE_CHECK_SAYS}</p>`;
  assert.ok(html.includes(said), html);
  assert.ok(html.indexOf(said) < html.indexOf('id="noteLines"'), 'at the top, where he looks - before the note');
  const on = screen.find('button').filter(button => button.attr('disabled') === null).map(button => button.attr('data-action'));
  assert.deepEqual([...new Set(on)].sort(), ['discard', 'list', 'play-all', 'play-entry', 'play-kept'],
    'read only while the check is out: playing, leaving, and Discard while nothing has taken the check up');
  assert.equal(screen.find('#signButton')[0].attr('disabled'), '', 'Sign is off');
  assert.deepEqual(focused, ['tableCheck'], 'the focus on the sentence that says why, never <body>');
  click({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' });
  await settle();
  assert.equal(requests.filter(request => request.method === 'POST').length, 0, 'no answer is sent while the check is out');
  const draws = counted.draws;
  timers.advance(3000);  // the poll: the same drawing
  await settle(20);
  assert.ok(requests.filter(request => request.method !== 'POST').length >= 2, 'polled');
  assert.equal(counted.draws, draws, 'a poll finding the same drawing leaves it as drawn');
  assert.deepEqual(focused, ['tableCheck', 'tableCheck'], 'and his focus where it is (his press said it once more)');
  out = false;  // the record lands
  timers.advance(3000);
  await settle(20);
  assert.ok(!screen.main.innerHTML.includes('id="tableCheck"'), 'drawn again once it ends');
  assert.equal(screen.find('[data-action="answer"]').filter(button => button.attr('disabled') !== null).length, 0,
    'every answer offered again');
  assert.equal(focused[focused.length - 1], 'main', 'the screen takes the focus its redraw took');
  D.endAll('test');
});

test('B6m Q2 (R14-VIEW-1, R14-VIEW-2): an answer pressed on a drawing made before a check was queued is refused in its own words; the note is drawn read only and the focus goes where they are said - the top sentence, or the error box when the check has already ended', async () => {
  for (const after of [true, false]) {
    reset();
    const { screen, focused, extra } = focusingDocument([after ? 'tableCheck' : 'noteError']);
    const box = extra['#noteError'];
    doc = screen.doc;
    let out = false;
    respond = (url, init) => {
      if ((init.method || 'GET') === 'POST') {
        out = after;
        return { status: 409, body: { error: TABLE_CHECK_ACT, details: { refusal: 'checking' } } };
      }
      return { status: 200, body: tableCheckDetail(out) };
    };
    await D.openDictation(DICTATION_ID);
    click({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' });
    await settle(20);
    assert.equal(requests.filter(request => request.method === 'POST').length, 1);
    if (after) {
      assert.ok(screen.main.innerHTML.includes('id="tableCheck" role="status"'), 'drawn read only, said at the top');
      assert.equal(screen.state.error.noteError, TABLE_CHECK_ACT, 'the act\'s own words, never Sign\'s');
      assert.deepEqual(focused, ['tableCheck'], 'the focus on the sentence, never <body>');
    } else {
      assert.equal(box.textContent, TABLE_CHECK_ACT);
      assert.deepEqual(focused, ['noteError'], 'the check already ended: the focus on where his answer was refused');
    }
    D.endAll('test');
  }
});

test('B6m Q2 (R14-VIEW-2): his typed answer refused because a check was queued keeps his words through the wait - drawn read only in its box under the check\'s sentence - and once the check ends his box holds them again and his Save sends exactly them, with no reload', async () => {
  reset();
  const typed = 'From 9:02 to 9:20, typed before the check was queued.';
  const box = { value: '', focus() {} };
  const screen = liveDocument({ '#lineEdit': box });
  doc = screen.doc;
  let state = 'none';  // no check out; then queued by the time his Save arrives; then ended
  respond = (url, init) => {
    if ((init.method || 'GET') === 'POST') {
      if (state === 'none') {
        state = 'out';
        return { status: 409, body: { error: TABLE_CHECK_ACT, details: { refusal: 'checking' } } };
      }
      return NOTE_ANSWER;
    }
    return { status: 200, body: tableCheckDetail(state === 'out') };
  };
  await D.openDictation(DICTATION_ID);
  click({ action: 'answer', item: 'fact:sedation_time:', choice: 'typed', text: '1' });
  await settle(20);
  box.value = typed;
  click({ action: 'save-line' });
  await settle(30);
  const posts = () => requests.filter(request => request.method === 'POST');
  assert.equal(posts().length, 1);
  assert.equal(screen.state.error.noteError, TABLE_CHECK_ACT, 'the act\'s own words: it was not made, answer again when it ends');
  assert.ok(screen.main.innerHTML.includes('id="tableCheck" role="status"'), 'drawn read only, said at the top');
  const waiting = screen.find('textarea#lineEdit')[0];
  assert.ok(waiting, 'his box is still drawn');
  assert.equal(waiting.text, typed, 'with his words in it');
  assert.equal(waiting.attr('disabled'), '', 'read only while the check is out');
  state = 'ended';  // the record lands: the poll draws the note again
  timers.advance(3000);
  await settle(30);
  assert.ok(!screen.main.innerHTML.includes('id="tableCheck"'), 'drawn again once it ends, no reload');
  const again = screen.find('textarea#lineEdit')[0];
  assert.ok(again, 'his box is open again');
  assert.equal(again.text, typed, 'still holding his words');
  assert.equal(again.attr('disabled'), null, 'and his to save');
  click({ action: 'save-line' });
  await settle(30);
  assert.equal(posts().length, 2, 'his Save acts');
  assert.deepEqual(JSON.parse(posts()[1].body).op, { op: 'fact', fact: 'sedation_time', item: '', answer: 'typed', text: typed });
  D.endAll('test');
});

// --- lane B's B6n (the lead's D899; round 15's R15-VIEW-1 and R15-VIEW-2): the table check's wait through a failed poll ----
const B6N_FAILURES = [
  ['503', { status: 503, body: { error: 'The server could not do this just now. Try again in a moment.' } }],
  ['dropped', 'offline'],
  ['502 page', { status: 502, html: true }],
  ['429', { status: 429, body: { error: 'Too many requests. Try again in a moment.' } }],
  ['unreadable 200', { status: 200, html: true }],
];
const b6nReads = () => requests.filter(request => request.method === 'GET' && request.url === `/api/dictations/${DICTATION_ID}`).length;

test('B6n N1 (R15-VIEW-1): a poll that cannot reach the server while the table check is out keeps the note drawn read only - never a dead end - reads again after the longer wait, and the check landing draws the note again', async () => {
  for (const [name, failure] of B6N_FAILURES) {
    reset();
    const { screen, focused } = focusingDocument(['tableCheck']);
    doc = screen.doc;
    let out = true;
    let fail = false;
    respond = () => (fail ? failure : { status: 200, body: tableCheckDetail(out) });
    await D.openDictation(DICTATION_ID);
    assert.deepEqual(focused, ['tableCheck'], name);
    fail = true;
    timers.advance(3000);  // the poll that fails
    await settle(20);
    assert.equal(D.page.screen, 'note', `${name}: the note stays`);
    assert.ok(screen.main.innerHTML.includes('id="tableCheck" role="status"'), `${name}: still read only, said at the top`);
    assert.ok(!/id="messageTitle"/.test(screen.main.innerHTML), `${name}: never the message screen`);
    assert.ok(D.page.poll, `${name}: it reads again`);
    assert.deepEqual(focused, ['tableCheck'], `${name}: the failed poll moves no focus`);
    const failedAt = b6nReads();
    fail = false;
    out = false;  // the record lands meanwhile
    timers.advance(3000);
    await settle(20);
    assert.equal(b6nReads(), failedAt, `${name}: no read at the usual wait - the longer wait (PG2-10)`);
    timers.advance(9000);
    await settle(20);
    assert.equal(b6nReads(), failedAt + 1, `${name}: read again after the longer wait`);
    assert.ok(!screen.main.innerHTML.includes('id="tableCheck"'), `${name}: drawn again once the check ended, no reload`);
    assert.equal(screen.find('[data-action="answer"]').filter(button => button.attr('disabled') !== null).length, 0,
      `${name}: every answer offered again`);
    D.endAll('test');
  }
});

test('B6n N1 (R15-VIEW-1, the variant R14-VIEW-2 names): his typed answer refused because a check was queued stays in its box under the sentence through a failed poll, and once the check ends his Save sends exactly his words', async () => {
  for (const [name, failure] of B6N_FAILURES) {
    reset();
    const typed = 'Left calf swelling for three weeks, rule out reflux.';
    const box = { value: '', focus() {} };
    const screen = liveDocument({ '#lineEdit': box });
    doc = screen.doc;
    let state = 'none';
    let fail = false;
    respond = (url, init) => {
      if ((init.method || 'GET') === 'POST') {
        if (state === 'none') {
          state = 'out';
          return { status: 409, body: { error: TABLE_CHECK_ACT, details: { refusal: 'checking' } } };
        }
        return NOTE_ANSWER;
      }
      return fail ? failure : { status: 200, body: tableCheckDetail(state === 'out') };
    };
    await D.openDictation(DICTATION_ID);
    click({ action: 'answer', item: 'fact:sedation_time:', choice: 'typed', text: '1' });
    await settle(20);
    box.value = typed;
    click({ action: 'save-line' });
    await settle(30);
    assert.equal(screen.find('textarea#lineEdit')[0]?.text, typed, `${name}: kept read only under the sentence`);
    fail = true;
    timers.advance(3000);  // one poll fails
    await settle(30);
    const kept = screen.find('textarea#lineEdit')[0];
    assert.equal(D.page.screen, 'note', `${name}: the note stays`);
    assert.ok(kept, `${name}: his box is still drawn`);
    assert.equal(kept.text, typed, `${name}: with his words in it`);
    assert.equal(kept.attr('disabled'), '', `${name}: read only while the check is out`);
    fail = false;
    state = 'ended';  // the record lands
    timers.advance(12000);
    await settle(30);
    const again = screen.find('textarea#lineEdit')[0];
    assert.ok(!screen.main.innerHTML.includes('id="tableCheck"'), `${name}: drawn again, no reload`);
    assert.equal(again?.text, typed, `${name}: still holding his words`);
    assert.equal(again?.attr('disabled'), null, `${name}: and his to save`);
    click({ action: 'save-line' });
    await settle(30);
    const posts = requests.filter(request => request.method === 'POST');
    assert.equal(posts.length, 2, `${name}: his Save acts`);
    assert.deepEqual(JSON.parse(posts[1].body).op, { op: 'fact', fact: 'sedation_time', item: '', answer: 'typed', text: typed });
    D.endAll('test');
  }
});

test('B6n N1 (R15-VIEW-1): the controls - the line check keeps its note through a failed poll as before; a dictation gone (404) is not waited on', async () => {
  reset();
  let state = 'checking';
  let fail = false;
  const screen = liveDocument({ '#signDialog': dialogElement(), '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  respond = () => (fail ? 'offline' : { status: 200, body: checkDetail(checkReview(state)) });
  await D.openDictation(DICTATION_ID);
  fail = true;
  timers.advance(3000);
  await settle(20);
  assert.equal(D.page.screen, 'note', 'the line check: the note stays');
  fail = false;
  state = 'done';
  timers.advance(12000);
  await settle(20);
  assert.doesNotMatch(screen.main.innerHTML, /Checking the lines you chose/);
  D.endAll('test');
  reset();
  const { screen: second } = focusingDocument(['tableCheck']);
  doc = second.doc;
  let gone = false;
  respond = () => (gone ? { status: 404, body: { error: 'Not found.' } } : { status: 200, body: tableCheckDetail(true) });
  await D.openDictation(DICTATION_ID);
  gone = true;
  timers.advance(3000);
  await settle(20);
  const reads = b6nReads();
  timers.advance(60000);
  await settle(20);
  assert.equal(b6nReads(), reads, 'a 404 is not polled on: nothing is waited for');
  D.endAll('test');
});

test('B6n N2 (R15-VIEW-2): a poll that finds the same drawing never moves the focus - not even from <body>, where his own click outside the note put it; only a drawing that changed puts it on the sentence', async () => {
  reset();
  const { screen, focused, counted } = focusingDocument(['tableCheck']);
  doc = screen.doc;
  let says = TABLE_CHECK_SAYS;
  respond = () => {
    const detail = tableCheckDetail(true);
    detail.review.items = detail.review.items.map(item => (item.kind === 'table_check' ? { ...item, label: says } : item));
    return { status: 200, body: detail };
  };
  await D.openDictation(DICTATION_ID);
  assert.deepEqual(focused, ['tableCheck'], 'the first drawing: the focus on the sentence');
  screen.doc.activeElement = screen.doc.body;  // his own click on the blank page beside the note
  const draws = counted.draws;
  for (let poll = 0; poll < 3; poll++) {
    timers.advance(3000);  // polls finding the same drawing
    await settle(20);
  }
  assert.equal(counted.draws, draws, 'nothing drawn');
  assert.deepEqual(focused, ['tableCheck'], 'and the focus left where he put it - never pulled to the sentence');
  assert.equal(screen.doc.activeElement, screen.doc.body);
  says = 'A second reading of your dictation checks the table rows once more: every answer waits for it, and so does Sign.';
  timers.advance(3000);
  await settle(20);
  assert.equal(counted.draws, draws + 1, 'the drawing changed');
  assert.deepEqual(focused, ['tableCheck', 'tableCheck'], 'a redraw took the focus: the sentence takes it');
  D.endAll('test');
});

// --- lane B's B6o (the lead's D908; round 16's R16-VIEW-1, -2, -3): the table check's wait touches only what it drew ------
// every `disabled` write the page makes on the controls it reads (Chromium sends the focus of a control it turns off to
// <body>, and turning it on again does not bring it back): the writes counted, in order
function b6oWrites(screen) {
  const writes = [];
  const real = screen.doc.querySelectorAll;
  screen.doc.querySelectorAll = selector => real(selector).map(control => (control ? new Proxy(control, {
    set(target, key, value) {
      if (key === 'disabled') writes.push(Boolean(value));
      target[key] = value;
      return true;
    },
  }) : control));
  return writes;
}

test('B6o R16-VIEW-1: a poll that finds the same drawing turns no control off or on - so the one he is on keeps his focus - and a control whose state changed is the only one set, once', async () => {
  reset();
  const { screen, counted } = focusingDocument(['tableCheck']);
  doc = screen.doc;
  let job = 'queued';
  respond = () => ({ status: 200, body: tableCheckDetail(true, job) });
  await D.openDictation(DICTATION_ID);
  const writes = b6oWrites(screen);
  const draws = counted.draws;
  for (let poll = 0; poll < 2; poll++) {
    timers.advance(3000);  // polls finding the same drawing and the same open controls
    await settle(20);
  }
  assert.equal(counted.draws, draws, 'nothing drawn');
  assert.deepEqual(writes, [], 'no control written by a poll that drew nothing');
  job = 'running';  // the dictation loop took the check up: Discard waits now (lane A refuses it while its send is out)
  timers.advance(3000);
  await settle(20);
  assert.equal(counted.draws, draws, 'still nothing drawn');
  assert.deepEqual(writes, [true], 'Discard alone turned off, once - no control turned off and on again');
  assert.equal(screen.find('[data-action="discard"]').filter(button => button.attr('disabled') === null).length, 0);
  const on = screen.find('button').filter(button => button.attr('disabled') === null).map(button => button.attr('data-action'));
  assert.deepEqual([...new Set(on)].sort(), ['list', 'play-all', 'play-entry', 'play-kept'], 'playing and leaving stay on');
  timers.advance(3000);
  await settle(20);
  assert.deepEqual(writes, [true], 'and nothing after');
  D.endAll('test');
});

test('B6o R16-VIEW-2: the read right after his answer is refused because the table check is out keeps the note on failure, as a poll does - his typed words in their box - and his Save sends exactly them once the check ends', async () => {
  for (const [name, failure] of B6N_FAILURES) {
    reset();
    const typed = 'Left calf swelling for three weeks, rule out reflux.';
    const box = { value: '', focus() {} };
    const screen = liveDocument({ '#lineEdit': box });
    doc = screen.doc;
    let state = 'lost';  // drawn with its check lost: every answer on
    let fail = false;
    respond = (url, init) => {
      if ((init.method || 'GET') === 'POST') {
        if (state === 'lost') {
          state = 'out';  // his act's own route queued the lost check once more
          fail = true;  // and the read right after the refusal is dropped
          // lane B's B6p (the lead's D912 P3): the table check's refusal as the server sends it - its table_check key
          return { status: 409, body: { error: TABLE_CHECK_ACT, details: { refusal: 'checking', table_check: TABLE_CHECK_SAYS } } };
        }
        return NOTE_ANSWER;
      }
      return fail ? failure : { status: 200, body: tableCheckDetail(state === 'out') };
    };
    await D.openDictation(DICTATION_ID);
    assert.ok(!screen.main.innerHTML.includes('id="tableCheck"'), `${name}: drawn with no check out`);
    click({ action: 'answer', item: 'fact:sedation_time:', choice: 'typed', text: '1' });
    await settle(20);
    box.value = typed;
    click({ action: 'save-line' });
    await settle(30);
    assert.equal(D.page.screen, 'note', `${name}: the note stays`);
    assert.ok(!/id="messageTitle"/.test(screen.main.innerHTML), `${name}: never the message screen's dead end`);
    assert.ok(screen.find('textarea#lineEdit')[0], `${name}: his box is still drawn`);
    assert.equal(box.value, typed, `${name}: with his words in it`);
    assert.ok(D.page.poll, `${name}: it reads again`);
    fail = false;
    timers.advance(12000);  // the longer wait (PG2-10): the check is out - drawn read only, his words carried in
    await settle(30);
    assert.ok(screen.main.innerHTML.includes('id="tableCheck"'), `${name}: drawn read only, said at the top`);
    assert.equal(screen.find('textarea#lineEdit')[0]?.text, typed, `${name}: his words in the drawing`);
    state = 'ended';  // the record lands
    timers.advance(3000);
    await settle(30);
    assert.ok(!screen.main.innerHTML.includes('id="tableCheck"'), `${name}: drawn again once it ended, no reload`);
    click({ action: 'save-line' });
    await settle(30);
    const posts = requests.filter(request => request.method === 'POST');
    assert.equal(posts.length, 2, `${name}: his Save acts`);
    assert.deepEqual(JSON.parse(posts[1].body).op, { op: 'fact', fact: 'sedation_time', item: '', answer: 'typed', text: typed });
    D.endAll('test');
  }
});

test('B6o R16-VIEW-2: the control - a read after a refusal that is not the table check\'s still ends on the message screen when it fails, as before', async () => {
  reset();
  const screen = liveDocument();
  doc = screen.doc;
  let fail = false;
  respond = (url, init) => {
    if ((init.method || 'GET') === 'POST') {
      fail = true;
      return { status: 409, body: { error: 'This note changed since you opened it. Reload the page.', details: { refusal: 'changed' } } };
    }
    return fail ? 'offline' : { status: 200, body: tableCheckDetail(false) };
  };
  await D.openDictation(DICTATION_ID);
  click({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' });
  await settle(30);
  assert.equal(D.page.screen, 'message', 'no table check out: the read\'s own message screen (DR2AP-7)');
  D.endAll('test');
});

test('B6o R16-VIEW-3: anything drawn over the note clears the table check drawing a poll compares with - a note read again from the status screen is drawn, even when it reads byte for byte as the one before', async () => {
  reset();
  const { screen } = focusingDocument(['tableCheck']);
  doc = screen.doc;
  let state = 'review';
  respond = () => ({ status: 200, body: { ...tableCheckDetail(true), state } });
  await D.openDictation(DICTATION_ID);
  const note = screen.main.innerHTML;
  assert.ok(note.includes('id="tableCheck"'), 'drawn read only, its check out');
  state = 'writing';  // Write it again from another tab: the status screen drawn over the note
  timers.advance(3000);
  await settle(20);
  assert.equal(D.page.screen, 'status');
  assert.ok(!screen.main.innerHTML.includes('id="tableCheck"'));
  state = 'review';  // the new draft, its check out, drawn byte for byte as the first
  timers.advance(3000);
  await settle(20);
  assert.equal(D.page.screen, 'note');
  assert.equal(screen.main.innerHTML, note, 'the note drawn - never "Writing the note" kept over a note in review');
  D.endAll('test');
});

test('B6o R16-VIEW-1 (b): a poll that turns off the control he is on (Discard, once the dictation loop has taken the check up) puts his focus on the sentence - never <body>; a poll that turns off nothing he is on moves none, not even from <body>', async () => {
  for (const on of ['discard', 'body']) {
    reset();
    const { screen, focused } = focusingDocument(['tableCheck']);
    doc = screen.doc;
    let job = 'queued';
    respond = () => ({ status: 200, body: tableCheckDetail(true, job) });
    await D.openDictation(DICTATION_ID);
    assert.deepEqual(focused, ['tableCheck'], `${on}: the first drawing - the focus on the sentence`);
    // his focus on Discard (pressed by keyboard), or on <body> where his own click beside the note put it
    screen.doc.activeElement = on === 'discard' ? { dataset: { action: 'discard' } } : screen.doc.body;
    job = 'running';  // the loop took the check up: the next poll turns Discard off
    timers.advance(3000);
    await settle(20);
    if (on === 'discard') {
      assert.deepEqual(focused, ['tableCheck', 'tableCheck'], 'the control he was on turned off: the sentence takes his focus');
    } else {
      assert.deepEqual(focused, ['tableCheck'], 'nothing he was on turned off: his focus left where he put it');
      assert.equal(screen.doc.activeElement, screen.doc.body);
    }
    D.endAll('test');
  }
});

// --- lane B's B6p (the lead's D912 P3; round 17's R17-IDEN-1 and R17-VIEW-1): the table check's wait is the page's own --
const B6P_LINE_REFUSAL = { status: 409, body: { error: 'The lines you chose are being checked against your dictation. Wait a moment, then sign.',
  details: { refusal: 'checking' } } };
const B6P_TABLE_ACT = { status: 409, body: { error: TABLE_CHECK_ACT, details: { refusal: 'checking', table_check: TABLE_CHECK_SAYS } } };
const B6P_TABLE_SIGN = { status: 409, body: { error: 'A second reading of your dictation checks the table rows before you sign. Wait a moment, then reload the page and sign.',
  details: { refusal: 'checking', table_check: TABLE_CHECK_SAYS } } };
// a detail drawn with the table check out, as lane N's review says it (tableCheckDetail's own item)
function b6pCheckOut(detail) {
  const review = detail.review;
  review.items = [...review.items, { id: 'table_check', kind: 'table_check', label: TABLE_CHECK_SAYS, detail: '', decided: '',
    sentence: '', sentences: [], choices: [] }];
  review.open = [...review.open, { id: 'table_check', kind: 'table_check' }];
  review.open_count += 1;
  return { ...detail, processing: { job: { kind: 'check_table', state: 'queued' }, responding: true } };
}
// the line check's Sign refused (release 4.2's own refusal: no table_check key) and the read after it failing: what the
// page shows - read for the note drawn (``tableEnded``: a table note whose table check was out, then ended)
async function b6pLineSignRefused(failure, tableEnded) {
  reset();
  const flow = signFlow();
  flow.state = 'done';
  let out = tableEnded;
  let fail = false;
  const plain = respond;
  respond = (url, init) => {
    const method = init.method || 'GET';
    if (method === 'POST' && url.endsWith('/sign')) {
      fail = true;
      return B6P_LINE_REFUSAL;
    }
    if (method === 'GET' && url === `/api/dictations/${DICTATION_ID}`) {
      if (fail) return failure;
      if (out) return { status: 200, body: b6pCheckOut(flow.detail()) };
    }
    return plain(url, init);
  };
  await D.openDictation(DICTATION_ID);
  if (tableEnded) {
    assert.ok(flow.screen.main.innerHTML.includes('id="tableCheck"'), 'drawn with its table check out');
    out = false;  // the table check's record lands: the note is drawn again by the poll, no check out
    timers.advance(3000);
    await settle(20);
    assert.ok(!flow.screen.main.innerHTML.includes('id="tableCheck"'), 'its table check has ended');
  }
  click({ action: 'sign' });
  await settle(20);
  assert.equal(flow.dialog.open, true, 'his Sign box');
  click({ action: 'sign-go' });
  await settle(30);
  return flow;
}

test('B6p R17-IDEN-1: a note WITHOUT a table, its Sign refused by its LINE check and the read after it failing - the message screen at once with the refusal in its box, and no read after it, exactly as release 4.2', async () => {
  for (const [name, failure] of B6N_FAILURES) {
    const flow = await b6pLineSignRefused(failure, false);
    assert.equal(D.page.screen, 'message', `${name}: the message screen at once`);
    assert.ok(/id="messageTitle"/.test(flow.screen.main.innerHTML), `${name}: drawn`);
    assert.equal(flow.screen.state.error.messageError, B6P_LINE_REFUSAL.body.error, `${name}: the refusal said in its own box`);
    const reads = b6nReads();
    timers.advance(75000);
    await settle(30);
    assert.equal(b6nReads(), reads, `${name}: no read after it`);
    assert.equal(D.page.tableWait ?? null, null, `${name}: the page never waits for a table check here`);
    D.endAll('test');
  }
});

test('B6p R17-IDEN-1: a table note whose table check has ENDED, its Sign refused by the LINE check and the read after it failing - the message screen at once, as release 4.2', async () => {
  for (const [name, failure] of B6N_FAILURES) {
    const flow = await b6pLineSignRefused(failure, true);
    assert.equal(D.page.screen, 'message', `${name}: the message screen at once`);
    assert.equal(flow.screen.state.error.messageError, B6P_LINE_REFUSAL.body.error, `${name}: the refusal said in its own box`);
    D.endAll('test');
  }
});

test('B6p R17-VIEW-1: once his act is refused by the TABLE check the page waits - every later read that fails keeps the note drawn read only, the sentence at its top, no act on, his typed words in their box - until a read succeeds; then his Save sends exactly them', async () => {
  for (const [name, failure] of B6N_FAILURES) {
    reset();
    const typed = 'Left calf swelling for three weeks, rule out reflux.';
    const box = { value: '', focus() {} };
    const screen = liveDocument({ '#lineEdit': box });
    doc = screen.doc;
    let state = 'lost';  // drawn with its check lost: every answer on
    let fails = 0;
    respond = (url, init) => {
      if ((init.method || 'GET') === 'POST') {
        if (state === 'lost') {
          state = 'out';  // his act's own route queued the lost check once more
          fails = 2;  // the read right after the refusal, and the one after the longer wait, both fail
          return B6P_TABLE_ACT;
        }
        return NOTE_ANSWER;
      }
      if (fails > 0) {
        fails -= 1;
        return failure;
      }
      return { status: 200, body: tableCheckDetail(state === 'out') };
    };
    await D.openDictation(DICTATION_ID);
    click({ action: 'answer', item: 'fact:sedation_time:', choice: 'typed', text: '1' });
    await settle(20);
    box.value = typed;
    click({ action: 'save-line' });
    await settle(30);
    const kept = where => {
      assert.equal(D.page.screen, 'note', `${name} ${where}: the note stays`);
      assert.ok(!/id="messageTitle"/.test(screen.main.innerHTML), `${name} ${where}: never the message screen`);
      assert.ok(screen.main.innerHTML.includes(`id="tableCheck" role="status" tabindex="-1">${TABLE_CHECK_SAYS}`),
        `${name} ${where}: drawn read only, the check's sentence at its top`);
      assert.equal(screen.find('textarea#lineEdit')[0]?.text, typed, `${name} ${where}: his words in their box`);
      const on = screen.find('button').filter(button => button.attr('disabled') === null).map(button => button.attr('data-action'));
      assert.deepEqual([...new Set(on)].filter(action => !['play-all', 'play-entry', 'play-kept', 'list'].includes(action)), [],
        `${name} ${where}: no act is on`);
      assert.ok(D.page.poll, `${name} ${where}: it reads again`);
    };
    kept('after the first failed read');
    timers.advance(12000);  // the longer wait (PG2-10): the second read fails too
    await settle(30);
    kept('after the second failed read');
    assert.ok(D.page.tableWait, `${name}: still the page's own wait`);
    timers.advance(12000);  // the third read succeeds: the check is out - drawn by the server's own item
    await settle(30);
    assert.equal(D.page.tableWait ?? null, null, `${name}: a read that succeeds ends the page's own wait`);
    assert.ok(screen.main.innerHTML.includes('id="tableCheck"'), `${name}: drawn read only by its own item`);
    assert.equal(screen.find('textarea#lineEdit')[0]?.text, typed, `${name}: his words carried in`);
    state = 'ended';  // the record lands
    timers.advance(3000);
    await settle(30);
    assert.ok(!screen.main.innerHTML.includes('id="tableCheck"'), `${name}: drawn again once it ended, no reload`);
    click({ action: 'save-line' });
    await settle(30);
    const posts = requests.filter(request => request.method === 'POST');
    assert.equal(posts.length, 2, `${name}: his Save acts`);
    assert.deepEqual(JSON.parse(posts[1].body).op, { op: 'fact', fact: 'sedation_time', item: '', answer: 'typed', text: typed });
    D.endAll('test');
  }
});

test('B6p R17-VIEW-1: his Sign refused by the TABLE check - the page waits the same way through two failed reads, no act on, until a read succeeds', async () => {
  for (const [name, failure] of B6N_FAILURES) {
    reset();
    const flow = signFlow();
    flow.state = 'done';
    let fails = 0;
    let out = false;
    const plain = respond;
    respond = (url, init) => {
      const method = init.method || 'GET';
      if (method === 'POST' && url.endsWith('/sign')) {
        out = true;  // a lost check queued once more meanwhile (another tab): his Sign waits for it
        fails = 2;
        return B6P_TABLE_SIGN;
      }
      if (method === 'GET' && url === `/api/dictations/${DICTATION_ID}`) {
        if (fails > 0) {
          fails -= 1;
          return failure;
        }
        if (out) return { status: 200, body: b6pCheckOut(flow.detail()) };
      }
      return plain(url, init);
    };
    await D.openDictation(DICTATION_ID);
    click({ action: 'sign' });
    await settle(20);
    click({ action: 'sign-go' });
    await settle(30);
    for (const where of ['after the first failed read', 'after the second failed read']) {
      assert.equal(D.page.screen, 'note', `${name} ${where}: the note stays`);
      assert.ok(flow.screen.main.innerHTML.includes(`id="tableCheck" role="status" tabindex="-1">${TABLE_CHECK_SAYS}`),
        `${name} ${where}: drawn read only, the sentence at its top`);
      const on = flow.screen.find('button').filter(button => button.attr('disabled') === null).map(button => button.attr('data-action'));
      assert.deepEqual([...new Set(on)].filter(action => !['play-all', 'play-entry', 'play-kept', 'list'].includes(action)), [],
        `${name} ${where}: no act is on - Sign included`);
      assert.equal(flow.screen.state.error.noteError, B6P_TABLE_SIGN.body.error, `${name} ${where}: the refusal said`);
      timers.advance(12000);
      await settle(30);
    }
    assert.equal(D.page.tableWait ?? null, null, `${name}: the third read succeeded and ended the page's own wait`);
    assert.ok(flow.screen.main.innerHTML.includes('id="tableCheck"'), `${name}: drawn read only by the server's own item`);
    D.endAll('test');
  }
});

test('B6p P1 (B6o\'s Left (a)): an entry whose kept copy\'s labels fail names that copy\'s two readings on its card; every other entry draws as before', async () => {
  reset();
  const said = "The words it kept instead: the writer's labels point at '.5 seconds,' in your dictation, but its words say '5 seconds,'.";
  const review = REVIEW();
  const entry = review.not_in_note[0];
  review.open = review.open.map(open => (open.id === `entry:${entry.id}` ? { ...open, kept_readings: said } : open));
  const shown = D.reviewEntries(review);
  assert.equal(shown.find(each => each.id === entry.id).kept_readings, said);
  assert.ok(shown.filter(each => each.id !== entry.id).every(each => each.kept_readings === ''), 'no other entry names it');
  assert.ok(D.entryView(shown.find(each => each.id === entry.id)).includes(`<p class="entry-kept">${said.replace(/'/g, '&#x27;')}</p>`));
  const plain = D.reviewEntries(REVIEW());
  assert.ok(plain.every(each => !D.entryView(each).includes('The words it kept instead')), 'drawn as before without it');
});

test('B6p R17-VIEW-1: in the page\'s own wait no act is on - Discard included, even over a drawing that said the service was silent', async () => {
  reset();
  const screen = liveDocument();
  doc = screen.doc;
  let fail = false;
  respond = (url, init) => {
    if ((init.method || 'GET') === 'POST') {
      fail = true;
      return B6P_TABLE_ACT;
    }
    if (fail) return 'offline';
    return { status: 200, body: { ...tableCheckDetail(false), processing: { job: null, responding: null } } };
  };
  await D.openDictation(DICTATION_ID);
  click({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' });
  await settle(30);
  assert.ok(screen.main.innerHTML.includes('id="tableCheck"'), 'the page waits, drawn read only');
  const on = screen.find('button').filter(button => button.attr('disabled') === null).map(button => button.attr('data-action'));
  assert.ok(!on.includes('discard'), 'Discard is not on in the page\'s own wait');
  D.endAll('test');
});

// --- release 4.5 (the lead's D958): a cell's bold run drawn, read back and signed ---------------------------------------
// ONE fixture for the page and the server (tests/frontend/strong-tail.json, held to the server by
// tests/test_dictation_bold_marks.py): the review lane N serves for the marked test draft (made-up words), the runs lane R
// names, and the digest of what is signed - the shown text and its runs
const STRONG = JSON.parse(fs.readFileSync(path.join(__dirname, 'strong-tail.json'), 'utf8'));
// the fixture's review as the page signs it: its lines, cells, runs and digest exactly the server's, every item answered
function strongReview() {
  const review = JSON.parse(JSON.stringify(STRONG.review));
  return Object.assign(review, { schema: 'dictation-review@1', dictation: DICTATION_ID, draft: 9, revision: 6, signed: false,
    items: [], open: [], open_count: 0, not_in_note: [], not_in_note_count: 0, used_and_set_aside: [], facts: [],
    can_sign: true, line_check: { state: 'done', lines: 0, checked: 0 } });
}

test('D958: a cell\'s bold run is drawn in <strong> inside its own words - the words before it in a plain lead, the words after it plain - its words drawn whole, and a row a leg opens carries the heavier rule', () => {
  reset();
  const { dom } = require(path.join(__dirname, 'mini_dom.cjs'));
  const review = strongReview();
  const root = dom(D.noteView(SHELL, tableDetail(review), D.page));
  const rows = review.lines.filter(line => line.kind === 'row');
  const drawn = root.all('#noteLines tbody tr');
  assert.equal(drawn.length, rows.length);
  let bold = 0;
  rows.forEach((line, at) => {
    const spans = drawn[at].all('.cell-text');
    line.cells.forEach((cell, column) => {
      const span = spans[column];
      assert.equal(span.text, cell.text, 'the cell\'s words drawn whole');
      const strong = span.all('strong');
      const lead = span.all('.cell-lead');
      if (!cell.strong.length) {
        assert.deepEqual([strong.length, lead.length], [0, 0], 'a cell with no run drawn as before');
        return;
      }
      bold += 1;
      const words = cell.text.split(' ');
      assert.equal(strong.length, 1);
      assert.equal(strong[0].text, words.slice(cell.strong[0], cell.strong[1] + 1).join(' '));
      assert.equal(lead.length ? lead[0].text : '', cell.strong[0] ? `${words.slice(0, cell.strong[0]).join(' ')} ` : '');
    });
    assert.equal(drawn[at].attr('class'), line.cells[0].strong.length ? 'side' : null, 'a side row: its heavier rule');
  });
  assert.equal(bold, STRONG.runs.length);
  assert.deepEqual(rows.map(line => line.cells[0].strong.length > 0), [true, false, true]);
  // what a run is: two whole numbers inside the cell's words - anything else is drawn plain, never guessed
  for (const strong of [[0], [2, 1], [0, 9], ['0', '1'], [-1, 0], null, [0.5, 1]]) {
    assert.equal(D.cellRun({ text: 'it is 6.4 mm', strong }), null, JSON.stringify(strong));
    assert.equal(D.cellWords({ text: 'it is 6.4 mm', strong }), 'it is 6.4 mm');
  }
  assert.equal(D.cellWords({ text: 'a <b> & c', strong: [1, 2] }), '<span class="cell-lead">a </span><strong>&lt;b&gt; &amp;</strong> c');
  // the stylesheet: the heavier rule above a side row and nothing else - no fill, the joining words never greyed or shrunk
  const css = fs.readFileSync(path.join(STATIC, 'dictation.css'), 'utf8');
  assert.match(css, /\.note-table \.side>\*\{border-top:2px solid var\(--line\)\}/);
  assert.doesNotMatch(css, /cell-lead|strong/);
  const rules = css.match(/[^}]*\.note-table[^{]*\{[^}]*\}/g) || [];
  assert.ok(rules.every(rule => !/background/.test(rule)), 'no fill');
});

test('D958 (N12): Sign reads the bold runs back from what it drew and signs the digest of the drawn note and its runs - the very digest the server signs, from one fixture', async () => {
  const review = strongReview();
  const { dialog } = await drawnTable(review, { onPost: url => (url.endsWith('/sign')
    ? { status: 200, body: { dictation: DICTATION_ID, signature: 'sig', state: 'signed', text_sha256: 'x', files: [] } }
    : { status: 200, body: {} }) });
  assert.equal(D.drawnNote(review), review.shown_text, 'the text drawn is the plain shown text');
  assert.deepEqual(D.drawnRuns(review), STRONG.runs, 'the runs read back from the drawing are lane R\'s');
  const signed = D.signedText(review);
  assert.equal(signed, `${review.shown_text}\n\u0002${JSON.stringify(STRONG.runs)}`);
  assert.equal(D.STRONG_TAIL, '\n\u0002');
  assert.equal(D.textDigest(signed), STRONG.signed_sha256);
  assert.equal(crypto.createHash('sha256').update(signed, 'utf8').digest('hex'), STRONG.signed_sha256);
  assert.equal(review.shown_sha256, STRONG.signed_sha256, 'the server\'s own shown_sha256');
  assert.notEqual(STRONG.signed_sha256, crypto.createHash('sha256').update(review.shown_text, 'utf8').digest('hex'));
  await D.signNote();
  assert.equal(dialog.open, true, 'the Sign box names this drawing');
  await D.signGo();
  const sign = requests.find(request => request.url.endsWith('/sign'));
  assert.deepEqual(JSON.parse(sign.body), { shown_sha256: STRONG.signed_sha256 }, 'what is signed holds the runs');
  D.endAll('test');
});

test('D958 (N12): a drawing whose bold run is missing, moved onto other words or not where its lead says signs nothing the server signs', async () => {
  const review = strongReview();
  const { dialog, screen } = await drawnTable(review);
  const html = screen.main.innerHTML;
  const cell = '<span class="cell-lead">it is </span><strong>6.4 mm</strong>';
  assert.ok(html.includes(cell), 'the first row\'s Diameter drawn with its run');
  const changes = {
    'every run drawn plain': [source => source.replace(/<\/?strong>/g, ''), 'another digest'],
    'a run moved onto the word after it': [source => source.replace(cell, '<span class="cell-lead">it is 6.4 </span><strong>mm</strong>'),
      'another digest'],
    'a run grown over its lead': [source => source.replace(cell, '<span class="cell-lead">it </span><strong>is 6.4 mm</strong>'),
      'another digest'],
    'a lead that is not the words before its run': [source => source.replace(cell, '<span class="cell-lead">it </span>is <strong>6.4 mm</strong>'),
      'not the note'],
  };
  for (const [name, [change, kind]] of Object.entries(changes)) {
    const changed = change(html);
    assert.notEqual(changed, html, `${name}: the drawing changed`);
    screen.main.innerHTML = changed;
    assert.equal(D.drawnNote(review), review.shown_text, `${name}: the words drawn are the note's`);
    const signed = D.signedText(review);
    if (kind === 'not the note') {
      assert.equal(signed, null, name);
      requests.length = 0;
      screen.state.error = {};
      await D.signNote();
      await D.signGo();
      assert.equal(dialog.open, false, `${name}: no Sign box`);
      assert.equal(screen.state.error.noteError, D.NOT_DRAWN_TEXT, `${name}: said`);
      assert.equal(requests.filter(request => request.url.endsWith('/sign')).length, 0, `${name}: nothing signed`);
    } else {
      assert.notEqual(D.textDigest(signed), STRONG.signed_sha256, `${name}: the server refuses its digest (changed)`);
    }
  }
  screen.main.innerHTML = html;
  assert.equal(D.textDigest(D.signedText(review)), STRONG.signed_sha256, 'the drawing as made signs the server\'s digest');
  D.endAll('test');
});

test('D958: a review whose cells carry no run (release 4.4\'s) is drawn and signed exactly as before', async () => {
  const review = resolvedTable(TABLE_REVIEW());
  for (const line of review.lines) for (const cell of line.cells) delete cell.strong;
  const { screen } = await drawnTable(review);
  assert.equal(screen.find('#noteLines strong').length, 0);
  assert.equal(screen.find('#noteLines tr.side').length, 0);
  assert.deepEqual(D.drawnRuns(review), []);
  assert.equal(D.signedText(review), review.shown_text);
  assert.equal(D.textDigest(D.signedText(review)), review.shown_sha256);
  D.endAll('test');
});
