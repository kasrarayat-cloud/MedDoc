'use strict';
// Unit tests for Dictation Studio's page (dictation/static/dictation/dictation.js) and its recorder on the audio thread
// (dictation-worklet.js): the recorder, the uploads, the idle timer, the list, the words and playback first, then the
// document the agents wrote and everything the doctor does with it. Synthetic tones, fake timers, fake media tracks, a fake
// worklet node that runs the real worklet classes; no browser, no microphone, no network. The process runs in UTC, so a
// time the page drew from the browser's zone would show here as a UTC time.
// Run: node --test tests/frontend/dictation.test.cjs (tests/test_dictation_assets.py runs it and counts it strictly)
process.env.TZ = 'UTC';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const vm = require('node:vm');
const zlib = require('node:zlib');
const { dom } = require('./mini_dom.cjs');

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
// the page's own data as dictation/page.py sends it: the two lines, and the library of kinds in groups (only the groups that
// are the practice's own carry what such a document usually holds and what is often forgotten)
const LINES = ['Begin by saying what this is: a visit note, a procedure report, a letter, a schedule. One document per dictation.',
  'The patient\'s name and date of birth are typed above; you do not need to say them.'];
const SHELL = {
  library: [
    { slug: 'gastroenterology', name: 'Gastroenterology', own: true, types: [
      { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy', kind: 'procedure', coded: true,
        sections: ['Indication', 'Polyps and treatment'], ask: ['Withdrawal time'] },
      { id: 'gi.egd', version: 1, name: 'Upper endoscopy', kind: 'procedure', coded: true,
        sections: ['Indication', 'Esophagus, stomach and duodenum'], ask: ['Where the biopsies were taken'] }] },
    { slug: 'general', name: 'General (any specialty)', own: true, types: [
      { id: 'general.letter', version: 1, name: 'Referral or results letter', kind: 'letter', coded: false, sections: [], ask: [] }] },
    { slug: 'cardiology', name: 'Cardiology', own: false, types: [
      { id: 'cardiology.echo', version: 3, name: 'Echocardiogram report', kind: 'report', coded: true }] },
  ],
  lines: LINES,
  printName: 'Dr Synthetic Signer', prerollMs: 400, postrollMs: 300, workletUrl: '/static/dictation/dictation-worklet.js',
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
  const type = answer.html ? 'text/html; charset=utf-8'
    : answer.text === undefined ? 'application/json' : 'text/plain; charset=utf-8';
  return {
    status, ok: status >= 200 && status < 300, redirected: false, url,
    headers: { get: name => (String(name).toLowerCase() === 'content-type' ? type : null) },
    json: async () => (answer.body === undefined ? {} : answer.body),
    text: async () => answer.text ?? '<!doctype html>',
    arrayBuffer: async () => (answer.bytes ? answer.bytes.slice().buffer : new ArrayBuffer(0)),
  };
}

class FakeTrack extends EventTarget {
  constructor() { super(); this.readyState = 'live'; this.muted = false; }
  stop() { this.readyState = 'ended'; }
  // what the device does to it: unplugged ('ended') or muted ('mute')
  lose(how) {
    if (how === 'ended') this.readyState = 'ended';
    else this.muted = true;
    this.dispatchEvent(new Event(how));
  }
  getSettings() {
    return { sampleRate: 48000, channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false,
      deviceId: 'device-synthetic', groupId: 'group-synthetic' };
  }
}
const media = {
  tracks: [], asked: null, holdNext: 0, waiting: [], refused: false,
  async getUserMedia(constraints) {
    media.asked = constraints;
    if (media.refused) throw new Error('browser words');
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

class FakeContext extends EventTarget {
  constructor() {
    super();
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
  become(state) { this.state = state; this.dispatchEvent(new Event('statechange')); }
  async close() { this.become('closed'); }
  async resume() { this.become('running'); }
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
    if (this.port.onmessage) this.port.onmessage({ data: { ...out, at: clock.wall } });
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

let giveBack = () => {};  // what a visit's test put in the place of these fakes (visiting)
function reset() {
  giveBack();
  Object.assign(D.idle, { deadline: 0, idleEnd: 0, capEnd: 0, warningMs: 120000, lastPing: 0, pinging: null, checking: null,
    timer: 0, channel: null, gone: false, started: false, session: TAG, capClosed: 0, held: 0, warned: false, closedAt: null,
    kept: false });
  Object.assign(D.page, { shell: { ...SHELL }, screen: '', conversation: null, tab: '', dictation: null, dictationId: '', recorder: null, player: null,
    leaving: false, outdated: false, poll: 0, startKey: '', starting: null,
    printName: SHELL.printName, chosen: '', plays: 0, words: [], resume: null, form: null, nav: 0, pauses: new Set(),
    late: [], discarding: null, drawnNav: 0, signing: null, notice: '', refused: new Map(), discardsOut: 0, reads: 0, fingers: new Set(),
    givenBack: new Set(), finishingKeys: new Set(), statusSaid: null, heldPress: 0, boxes: 0,
    editing: null, rewriting: '', typed: {}, typedName: undefined, said: '', out: new Map(), aside: new Map(), asking: null, toSign: '', passkeys: '',
    typedOn: 0, rested: '' });
  Object.assign(D.env, { credentials: () => undefined, clipboard: () => undefined });
  timers.list = [];
  requests.length = 0;
  held.length = 0;
  storageLog.length = 0;
  assigned.length = 0;
  listeners.length = 0;
  media.tracks = [];
  media.holdNext = 0;
  media.waiting = [];
  media.refused = false;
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

// The microphone's first sound, a whole pre-roll of it: the button opens with it.
const soundComes = node => node.feedOutput(new Int16Array(PREROLL).fill(20));

// Two pieces of sound that differ are told by their digests: node writing out how they differ takes all of the memory.
const sha = body => crypto.createHash('sha256').update(body).digest('hex');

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
test('the resampler gives the input duration at 16 kHz and keeps a 1 kHz tone at 1 kHz, from every rate a microphone gives', () => {
  for (const rate of [16000, 24000, 44100, 48000]) {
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
  // healthy: a plain take; a press 500 ms after a release (its pre-roll 200 ms); a take continued 200 ms after its
  // release; a take whose post-roll a hidden tab ended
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
  assert.equal(sha(first[0].body), sha(first[1].body));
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
  soundComes(node);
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
  soundComes(node);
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

test('a held take sends at most one activity ping a minute; one that is over sends none, though the key is held on', async () => {
  const IDLE = { status: 200, body: { idle_seconds: 900, cap_seconds: 30000, warning_seconds: 120, session: TAG } };
  const pings = () => requests.filter(request => request.url === '/session/activity' && !request.headers['X-CPT-Poll']).length;
  const pass = async ms => {
    for (let at = 0; at < ms; at += 5000) {
      timers.advance(5000);
      await settle(3);
    }
  };
  const ends = {
    'let go of': () => D.onKeyUp({ ...SPACE }),
    'at fifteen minutes': node => node.feedOutput(new Int16Array(4 * 16000).fill(900)),
    'a piece of it refused': async node => {
      respond = url => (url.endsWith('/segments') ? { status: 413, body: { error: 'Too large.' } } : IDLE);
      node.feedOutput(new Int16Array(D.SEGMENT_SAMPLES + 1600).fill(900));
      await settle(20);
    },
  };
  for (const [how, end] of Object.entries(ends)) {
    reset();
    respond = () => IDLE;
    doc = formDocument('').doc;
    const { recorder, node } = await armed({ startOffset: how === 'at fifteen minutes' ? D.CAP_SAMPLES - 3 * 16000 : 0, nextIndex: 2 });
    dictateScreen({ recorder });
    D.page.dictationId = DICTATION_ID;
    node.feed(tone(48000, 0.6));
    D.idle.lastPing = clock.wall;  // a ping a moment ago
    D.onKeyDown({ ...SPACE });
    await pass(3 * 60000 + 30000);
    assert.deepEqual([recorder.held, pings()], [true, 3], `${how}: held three and a half minutes`);
    await end(node);
    assert.equal(recorder.held, false, how);
    await pass(10 * 60000);
    D.onKeyUp({ ...SPACE });
    await pass(10 * 60000);
    assert.equal(pings(), 3, `${how}: nobody need be there any more`);
    D.endAll('test');
  }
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
    soundComes(node);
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

test('the sound is made in the press itself, and a recording that could not be fetched is asked for again at the next press', async () => {
  reset();
  const pcm = new Uint8Array(44 + 3200);
  let offline = true;
  respond = () => (offline ? 'offline' : { status: 200, bytes: pcm, html: false });
  const player = new D.Player(DICTATION_ID, 1);
  const first = player.play();
  assert.equal(FakeContext.made.length, 1, 'made before anything is waited for: Safari starts no sound after the press');
  await assert.rejects(first);
  offline = false;
  await player.play();
  assert.equal(requests.length, 2);
  assert.equal(FakeContext.made.length, 1, 'one sound for one recording');
  assert.equal(FakeContext.made[0].played.length, 1);
  FakeContext.made[0].become('interrupted');  // a call on a phone
  await player.play();
  assert.equal(FakeContext.made[0].state, 'running');
  player.wipe();
  assert.equal(FakeContext.made[0].state, 'closed');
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

test('a microphone given waits for a whole ring of its sound before the first press: what is said before it is in no take', async () => {
  for (const [startOffset, nextIndex] of [[0, 1], [240000, 2]]) {
    reset();
    const { recorder, node } = await armed({ startOffset, nextIndex });
    assert.deepEqual([recorder.armed, recorder.ready], [true, false]);
    assert.equal(recorder.press(), false, 'no press before the ring is whole');
    node.feed(tone(48000, 0.39));
    assert.equal(recorder.ready, false);
    node.feed(tone(48000, 0.05));
    assert.equal(recorder.ready, true);
    assert.equal(recorder.press(), true);
    node.feed(tone(48000, 0.5));
    recorder.release();
    node.feed(tone(48000, 0.4));
    assert.equal(recorder.takes[0].preroll, PREROLL, 'the first take has a whole pre-roll: an edge, never a seam');
    assert.equal(recorder.takes[0].first, startOffset);
  }
});

test('the button opens with the first sound, and a microphone that gives none is said, beside a button that asks again', async () => {
  class Asleep extends FakeContext {  // Firefox with nothing to play sound on: resume() never answers
    constructor() { super(); this.state = 'suspended'; }
    resume() { return new Promise(() => {}); }
  }
  for (const Context of [FakeContext, Asleep]) {
    reset();
    const screen = formDocument('');
    doc = screen.doc;
    const [talk, box, again] = ['#talk', '#micError', '#micButton'].map(id => screen.els[id]);
    dictateScreen({ detail: { ...RECORDING } });
    D.env.AudioContext = () => Context;
    try {
      await D.maybeArm();
      assert.equal(talk.disabled, true, 'the microphone alone does not open it');
      D.talkDown();
      assert.equal(D.page.recorder.held, false);
      timers.advance(9900);
      assert.equal(media.tracks[0].readyState, 'live', 'a slow start is waited for');
      timers.advance(200);
      assert.equal(box.textContent, D.MIC_SILENT_TEXT);
      await settle();
      timers.advance(3000);
      await settle(20);
      assert.deepEqual([box.hidden, again.hidden, media.tracks[0].readyState], [false, false, 'ended']);
      await D.maybeArm();
      assert.equal(media.tracks.length, 1, 'not asked for again by itself');
    } finally {
      D.env.AudioContext = () => FakeContext;
    }
    D.onClick({ target: { closest: () => ({ dataset: { action: 'mic' } }) } });
    await settle();
    soundComes(FakeNode.made.at(-1));
    timers.advance(20000);
    assert.deepEqual([box.hidden, again.hidden, talk.disabled, media.tracks[1].readyState], [true, true, false, 'live']);
    D.endAll('test');
  }
});

test('a held take that hears nothing is told after three seconds and goes on; the first sound takes the words away', async () => {
  const { node, said, other } = await heardScreen();
  const { recorder } = D.page;
  const gives = { zeros: () => { node.recorder.push(new Int16Array(1600)); node.post(); }, 'nothing at all': () => {} };
  for (const [what, give] of Object.entries(gives)) {
    const pass = ms => { for (let i = 0; i < ms; i += 100) { give(); timers.advance(100); } };
    D.talkDown();
    pass(2900);
    assert.equal(said(), '', what);
    pass(200);
    assert.deepEqual([said(), recorder.held], [D.MIC_SILENT_TEXT, true], what);
    D.tellLoss('Another sentence.');
    node.feedOutput(new Int16Array(320).fill(1));
    assert.deepEqual([said(), other(), recorder.held], ['', 'Another sentence.', true], what);
    // let go of in silence, that stays said until the next press
    pass(3500);
    D.talkUp();
    assert.equal(said(), D.UNHEARD_TEXT, what);
    D.talkDown();
    assert.equal(said(), '', what);
    node.feedOutput(new Int16Array(320).fill(1));
    D.talkUp();
    soundComes(node);
  }
  D.endAll('test');
});

test('the worklet waits for the first sound: zeros before it open no button, for two seconds at most', () => {
  const made = () => new W.TakeRecorder({ prerollSamples: 100, postrollSamples: 50, capSamples: 100000 });
  const opens = (recorder, samples) => {
    recorder.push(samples);
    return Boolean(recorder.drain(0)?.events.some(event => event.type === 'ring-full'));
  };
  const late = made();
  assert.equal(opens(late, new Int16Array(31000)), false);
  assert.equal(opens(late, Int16Array.of(5, ...new Array(98).fill(0))), false, 'from its first sound on, a whole ring');
  assert.equal(opens(late, Int16Array.of(0)), true);
  const silent = made();
  assert.equal(opens(silent, new Int16Array(32099)), false);
  assert.equal(opens(silent, new Int16Array(1)), true);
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
  assert.deepEqual(Object.keys(record.files).sort(),
    ['dictation-worklet.js', 'dictation.css', 'dictation.js', 'signed.js']);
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
// A document whose #main is the page's own drawing (tests/frontend/mini_dom.cjs over what the page last drew there), so a
// test meets exactly what was drawn: what is said in a box, what is off, where the focus was sent (`state.focused`).
function liveDocument(extra = {}) {
  let root = dom('');
  const state = { error: {}, focused: [] };
  const main = { html: '', set innerHTML(html) { this.html = String(html); root = dom(this.html); }, get innerHTML() { return this.html; } };
  const wrap = el => (el ? {
    get textContent() { return el.text; },
    set textContent(value) { state.error[el.attrs.id || ''] = String(value); el.children = [String(value)]; },
    set readOnly(value) { if (value) el.attrs.readonly = ''; else delete el.attrs.readonly; },
    get disabled() { return el.attr('disabled') !== null; }, set disabled(value) { if (value) el.attrs.disabled = ''; else delete el.attrs.disabled; },
    get hidden() { return el.attr('hidden') !== null; }, set hidden(value) { if (value) el.attrs.hidden = ''; else delete el.attrs.hidden; },
    get dataset() { return dataOf(el); },
    // a textarea's value is its drawn content, as in a browser
    get value() { return el.attrs.value ?? (el.tag === 'textarea' ? el.text : ''); }, set value(words) { el.attrs.value = String(words); },
    focus() { state.focused.push(el.attrs.id || el.tag); },
    setAttribute(name, value) { el.attrs[name] = String(value); },
    set innerHTML(html) {
      el.children = dom(String(html)).children;
      for (const child of el.children) if (child.attrs) child.parent = el;
    },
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
  dictateScreen({ detail: { id: DICTATION_ID, state: 'recording', segments: [], template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' } } });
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

test('a press needs a kind of document, the box and a name; unticking the box releases the microphone', async () => {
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
  assert.equal(recorder.held, false, 'nothing chosen: no press, so no take without one');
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
  soundComes(node);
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
  await assert.rejects(recorder.arm(), { message: 'A part of this page could not be loaded. Check the connection and try again.' });
  assert.ok(media.tracks.length === 1 && media.tracks[0].readyState === 'ended');
});

test('a segment the server refuses stops the recording and releases the microphone, saying why', async () => {
  reset();
  respond = (url) => (/\/segments$/.test(url) ? { status: 409, body: { error: 'This dictation is being recorded in another tab.' } }
    : { status: 200, body: {} });
  const { recorder, node } = await armed();
  soundComes(node);
  recorder.press();
  node.feed(tone(48000, 16));
  await settle(12);
  assert.equal(uploads().length, 1, 'a refusal is not sent again');
  assert.equal(recorder.failed.message, `This dictation is being recorded in another tab. ${D.DISCARD_LOST_TEXT}`);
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
  // lane B's B2 (A7): an Auto start's body is lane A's request_auto (it names no template), an addendum's its
  // request_addendum; every other body its request
  const listed = (body.auto === true && route(name).request_auto || body.adds_to && route(name).request_addendum
    || route(name).request).keys;
  const sent = Object.keys(body);
  return [...sent.filter(key => !(key in listed)).map(key => `${name}: ${key} is not lane A's`),
    ...Object.entries(listed).filter(([key, about]) => !/^optional/.test(about) && !sent.includes(key))
      .map(([key]) => `${name}: ${key} is missing`)];
}
const machineWord = (i, text, startMs, endMs) => ({ i, text, kind: 'word', char_start: null, char_end: null, start_ms: startMs,
  end_ms: endMs, logprob: -0.1 });  // lane W's stored word (dictation/speech/contract.py Word.stored())

test("the list draws each row as the server names it: the kind of document, or Dictation until it is known, and the server's own times", () => {
  const html = D.listView({ dictations: [
    { id: DICTATION_ID, state: 'review', failure_kind: '', template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' },
      times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' } },
    { id: OTHER_ID, state: 'signed', failure_kind: '', template: { id: 'gi.egd', version: 1, name: 'Upper endoscopy' },
      times: { started: '13 Jan 2027, 8:00 AM PST', signed: 'Signed 13 Jan 2027, 8:40 AM PST',
        deletion: 'The recording is deleted on 12 Feb 2027' } },
    { id: THIRD_ID, state: 'failed', failure_kind: 'document', template: { id: 'gi.retired', version: 3 },
      times: { started: '12 Jan 2027, 7:00 AM PST', signed: null, deletion: 'Deleted on 11 Feb if not signed' } },
  ], more: false, print_name: { set: true, name: 'Dr Synthetic Signer', printable: true } });
  const rows = [...html.matchAll(/<button type="button" class="row" data-action="open" data-id="([^"]+)" data-row="">(.*?)<\/button>/g)]
    .map(([, id, inner]) => [id, ...[...inner.matchAll(/<span class="row-[a-z]+">([^<]*)<\/span>/g)].map(match => match[1])]);
  assert.deepEqual(rows, [
    [DICTATION_ID, 'Colonoscopy', '14 Jan 2027, 9:02 PM PST', 'Ready to review', 'Deleted on 13 Feb if not signed'],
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
  const detail = { id: DICTATION_ID, state: 'transcribed', failure_kind: '', template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' },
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
  const detail = { id: DICTATION_ID, state: 'transcribing', failure_kind: '', template: { id: 'gi.egd', version: 1, name: 'Upper endoscopy' },
    times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' } };
  const refusal = CONTRACT.sentences.discard_on_hold;
  respond = url => (url.endsWith('/discard') ? { status: 409, body: { error: refusal } } : { status: 200, body: detail });
  await D.openDictation(DICTATION_ID);
  assert.equal(D.page.screen, 'status');
  assert.match(main.innerHTML, /<h1 id="statusTitle" tabindex="-1">Upper endoscopy<\/h1>/);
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
  const detail = { id: DICTATION_ID, state: 'recording', failure_kind: '', template: { id: 'gi.egd', version: 1, name: 'Upper endoscopy' },
    times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' },
    segments: [{ index: 1, size: 480000 }, { index: 2, size: 96000 }], audio: null,
    transcript: { machine: null, doctor: null }, review: null };
  respond = (url, init) => ((init.method || 'GET') === 'GET' ? { status: 200, body: detail } : { status: 200, body: {} });
  await D.openDictation(DICTATION_ID);
  await settle();
  assert.match(main.innerHTML, /<h1 id="dictateTitle" tabindex="-1">Upper endoscopy<\/h1>/);
  assert.match(main.innerHTML, /Esophagus, stomach and duodenum/, 'what such a document usually holds');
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
  dictateScreen({ detail: { id: DICTATION_ID, state: 'recording', template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' }, segments: [] } });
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
    '#dictateError': element({ tagName: 'P', hidden: true }), '#micError': element({ tagName: 'P', hidden: true }),
    '#micButton': element({ tagName: 'BUTTON', hidden: true }),
    '#status': element({ tagName: 'DIV' }),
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
  const noteA = needsYou();
  const recordingB = { id: SECOND_ID, client_key: START_KEY, state: 'recording', template: { id: 'gi.egd', version: 1, name: 'Upper endoscopy' },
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
  click({ action: 'keep-line', id: 'F1' });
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

test('PAGE-4: a pause still sending is never joined by a second recorder for its dictation; the next one follows it', async () => {
  reset();
  respond = url => (/\/segments$/.test(url) && uploads().length === 1 ? { hold: true } : { status: 200, body: {} });
  doc = fakeDocument();
  dictateScreen({ detail: { id: DICTATION_ID, client_key: START_KEY, state: 'recording', template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' }, segments: [] } });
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

test('a Discard made before the start answered and refused then says that the recording was not kept', async () => {
  const refusal = 'Your practice must keep all its records for now, so nothing can be discarded.';
  for (const [status, said] of [[409, `${refusal} ${D.LEFT_NOT_KEPT_TEXT}`], [404, '']]) {  // gone already: nothing is lost
    reset();
    respond = (url, init) => {
      if (url === '/api/dictations' && init.method === 'POST') return { hold: true };
      if (url.endsWith('/discard')) return { status, body: { error: refusal } };
      return { status: 200, body: url === '/api/dictations' ? { dictations: [] } : {} };
    };
    const screen = formDocument('ZZPATIENTZZ Held');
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
    held.shift().release({ status: 201, body: { id: DICTATION_ID, state: 'recording' } });
    await settle(30);
    assert.equal(requests.filter(request => request.url === `/api/dictations/${DICTATION_ID}/discard`).length, 1, `${status}`);
    assert.equal(D.page.notice || '', said, `${status}`);
    D.endAll('test');
  }
});

test('PAGE-8: Discard asks first; only the dialog\'s own Discard deletes, and Keep it sends nothing', async () => {
  reset();
  const detail = signable();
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
  dictateScreen({ detail: { id: DICTATION_ID, client_key: START_KEY, state: 'recording', template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' }, segments: [] } });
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

const RECORDING = { id: DICTATION_ID, client_key: START_KEY, state: 'recording', template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' }, segments: [] };

// The Dictate screen of a recording under way, its microphone given and heard, and what its two boxes say: the
// microphone's own, and the other.
async function heardScreen() {
  reset();
  const screen = formDocument('');
  doc = screen.doc;
  dictateScreen({ detail: { ...RECORDING } });
  await D.maybeArm();
  const node = FakeNode.made[0];
  node.feed(tone(48000, 0.6));
  const says = id => (screen.els[id].hidden ? '' : screen.els[id].textContent);
  return { screen, node, again: screen.els['#micButton'], talk: screen.els['#talk'],
    said: () => says('#micError'), other: () => says('#dictateError') };
}
const inMidSentence = words => `${words} ${D.CUT_TEXT}`;
const finishes = () => requests.filter(request => request.url.endsWith('/finish')).map(request => JSON.parse(request.body));
const REFUSED = { status: 409, body: { error: 'Refused.' } };

test('a microphone that goes while the doctor speaks ends the take there, keeps it, says so and is asked for again', async () => {
  const gone = {
    unplugged: () => media.tracks[0].lose('ended'),
    muted: () => media.tracks[0].lose('mute'),
    'a call on a phone, which stops the audio thread too': () => {
      FakeNode.made[0].port.postMessage = () => {};
      FakeContext.made[0].become('interrupted');
    },
  };
  for (const [how, lose] of Object.entries(gone)) {
    const { screen, node, said, other, talk } = await heardScreen();
    const { recorder } = D.page;
    timers.advance(4000);
    D.talkDown();
    node.feed(tone(48000, 3));
    lose();
    assert.equal(said(), inMidSentence(D.MIC_LOST_TEXT), `${how}: told at once`);
    assert.equal(screen.els['#status'].textContent, said(), `${how}: and announced`);
    assert.equal(talk.disabled, true, `${how}: nothing to hold meanwhile`);
    await settle();
    timers.advance(3000);  // an audio thread that stopped answers nothing: the page waits no longer than this
    await settle(20);
    assert.equal(uploads().length, 1, `${how}: what was said before is sent`);
    near(uploads()[0].body.length / 2, PREROLL + 3 * 16000, `${how}: whole`);
    assert.ok(D.page.recorder && D.page.recorder !== recorder && D.page.recorder.armed, `${how}: the microphone is asked for again`);
    assert.equal(D.page.recorder.offset, uploads()[0].body.length / 2, `${how}: the next take goes on after it`);
    assert.deepEqual([said(), other()], [inMidSentence(D.MIC_LOST_TEXT), ''], `${how}: still said`);
    assert.deepEqual([media.tracks[0].readyState, FakeContext.made[0].state], ['ended', 'closed'], `${how}: the old one is let go`);
    soundComes(FakeNode.made.at(-1));
    D.talkDown();
    assert.deepEqual([D.page.recorder.held, said()], [true, ''], `${how}: until the next take`);
    D.endAll('test');
  }
});

test('a microphone that goes while nothing is said cut nothing: that it went is said until the next one is given', async () => {
  const { said, again } = await heardScreen();
  timers.advance(4000);
  media.tracks[0].lose('mute');
  assert.equal(said(), D.MIC_LOST_TEXT);
  await settle(20);
  assert.deepEqual([D.page.recorder.armed, said(), again.hidden], [true, '', true]);
  D.endAll('test');
});

test('a microphone lost as soon as it was given is not asked for in a circle: the doctor presses for it', async () => {
  const { said, again } = await heardScreen();
  for (const given of [1, 2]) {
    timers.advance(1000);
    media.tracks[given - 1].lose('ended');
    await settle();
    timers.advance(3000);  // the audio thread of a lost device may answer nothing
    await settle(20);
    await D.maybeArm();  // whatever else asks meanwhile
    assert.equal(media.tracks.length, given, 'not asked for again by itself');
    assert.deepEqual([said(), again.hidden], [D.MIC_LOST_TEXT, false]);
    click({ action: 'mic' });
    await settle();
    assert.equal(media.tracks.length, given + 1);
    assert.deepEqual([said(), again.hidden, D.page.recorder.armed], ['', true, true]);
  }
  D.endAll('test');
});

test('a Finish ends the take itself: a call that stops the sound meanwhile loses nothing, and no press goes on with it', async () => {
  const { node, said, other, talk } = await heardScreen();
  D.talkDown();
  node.feed(tone(48000, 3));
  let done = false;
  D.finishDictation().then(() => { done = true; });
  D.onKeyDown({ ...SPACE });
  assert.deepEqual([talk.disabled, D.page.recorder.held], [true, false]);
  timers.advance(100);
  node.port.postMessage = () => {};
  FakeContext.made[0].become('interrupted');
  for (let i = 0; i < 100 && !done; i++) {
    timers.advance(50);
    await settle(3);
  }
  assert.deepEqual([done, said(), other()], [true, '', '']);
  assert.deepEqual(finishes(), [{ segment_count: 1, byte_total: uploads()[0].body.length }]);
  D.endAll('test');
});

test('what is said of the microphone stands beside any other sentence, and calls nothing kept that was not', async () => {
  const { node, said, other, again } = await heardScreen();
  respond = url => (url.endsWith('/finish') ? REFUSED : { status: 200, body: {} });
  D.talkDown();
  node.feed(tone(48000, 1));
  media.tracks[0].lose('ended');
  await settle(20);
  await D.finishDictation();
  assert.deepEqual([said(), again.hidden, other()], [inMidSentence(D.MIC_LOST_TEXT), false, 'Refused.']);
  D.endAll('test');
  // the piece refused, or the start of a dictation made just now
  for (const start of [false, true]) {
    const flow = await heardScreen();
    if (start) {
      D.page.recorder.end('test');
      Object.assign(D.page, { recorder: null, chosen: 'auto' });
      dictateScreen();
      Object.assign(D.page, { dictation: null, dictationId: '' });
      flow.screen.els['#attest'].checked = true;
      await D.maybeArm();
      FakeNode.made.at(-1).feed(tone(48000, 0.6));
    }
    respond = () => ({ hold: true });
    D.talkDown();
    FakeNode.made.at(-1).feed(tone(48000, 1));
    media.tracks.at(-1).lose('mute');
    await settle();
    assert.equal(flow.said(), inMidSentence(D.MIC_LOST_TEXT));
    for (const waiting of held.splice(0)) waiting.release(REFUSED);
    await settle(20);
    assert.deepEqual([flow.said(), flow.other()],
      start ? [D.MIC_LOST_TEXT, `Refused. ${D.NOT_KEPT_TEXT}`] : ['', `Refused. ${D.DISCARD_LOST_TEXT}`]);
    D.endAll('test');
  }
});

test('the only microphone unplugged in mid-sentence stays said; the button asks again, and a refusal then says why', async () => {
  const { node, said, again } = await heardScreen();
  timers.advance(4000);
  D.talkDown();
  node.feed(tone(48000, 5));
  media.refused = true;
  media.tracks[0].lose('ended');
  await settle(20);
  assert.deepEqual([said(), again.hidden], [inMidSentence(D.MIC_LOST_TEXT), false]);
  click({ action: 'mic' });
  await settle();
  assert.deepEqual([said(), again.hidden], [`${inMidSentence(D.MIC_LOST_TEXT)} ${D.MIC_REFUSED_TEXT}`, false]);
  media.refused = false;
  click({ action: 'mic' });
  await settle();
  assert.deepEqual([said(), again.hidden], [inMidSentence(D.MIC_LOST_TEXT), true]);
  D.endAll('test');
});

test('a page put away in mid-sentence says so when the doctor is back', async () => {
  const { screen, node, said } = await heardScreen();
  D.wire({ ...screen.doc, addEventListener() {} });
  const blur = listeners.find(([type]) => type === 'blur')[1];
  blur();
  assert.equal(said(), '', 'nothing was being said');
  D.talkDown();
  node.feed(tone(48000, 2));
  blur();  // another window in front of it
  assert.deepEqual([D.page.recorder.held, said()], [false, inMidSentence(D.AWAY_TEXT)]);
  node.feed(tone(48000, 1));
  D.talkDown();
  assert.equal(said(), '');
  node.feed(tone(48000, 2));
  screen.doc.hidden = true;  // a call: the page hidden first, then its microphone taken
  D.onVisibility();
  media.tracks[0].lose('mute');
  await settle(20);
  screen.doc.hidden = false;
  D.onVisibility();
  await settle(20);
  assert.deepEqual([D.page.recorder.armed, said()], [true, inMidSentence(D.AWAY_TEXT)]);
  D.endAll('test');
});

test('a recording opened again shows what is stored of it and can be finished with no microphone; a full one asks for none', async () => {
  const opened = [[[{ index: 1, size: 64000 }], '0:02 of 15:00', D.MIC_REFUSED_TEXT, ''],
    [[{ index: 1, size: 28800000 }], '15:00 of 15:00', '', D.CAP_TEXT],
    [Array.from({ length: 60 }, (_, at) => ({ index: at + 1, size: 3200 })), '0:06 of 15:00', '', D.FULL_TEXT]];
  for (const [segments, clockWords, mic, other] of opened) {
    reset();
    const { els, doc: drawn } = formDocument('');
    doc = drawn;
    Object.assign(media, { refused: true, asked: null });
    respond = url => ({ status: 200, body: url.endsWith('/finish') ? {} : { ...RECORDING, segments } });
    await D.openDictation(DICTATION_ID);
    await settle();
    assert.deepEqual([els['#clock'].textContent, els['#finishButton'].disabled, els['#micError'].textContent || '',
      els['#dictateError'].textContent || '', Boolean(media.asked)], [clockWords, false, mic, other, Boolean(mic)]);
    await D.finishDictation();
    assert.deepEqual(finishes(), [{ segment_count: segments.length, byte_total: segments.reduce((sum, row) => sum + row.size, 0) }]);
    D.endAll('test');
  }
});

test('the button is pressed wherever it is touched, its words too, and a finger held on it opens no menu', async () => {
  reset();
  const screen = formDocument('');
  const heard = {};
  doc = { ...screen.doc, addEventListener: (type, handler, options) => { heard[type] = [handler, options]; } };
  dictateScreen({ detail: { ...RECORDING } });
  await D.maybeArm();
  FakeNode.made[0].feed(tone(48000, 0.6));
  D.wire(doc);
  const captured = [];
  const talk = { setPointerCapture: id => { captured.push(id); } };
  const words = { closest: selector => (selector === '#talk' ? talk : null) };
  const touched = target => {
    let kept = true;
    heard.touchstart[0]({ target, preventDefault: () => { kept = false; } });
    return kept;
  };
  assert.deepEqual([touched(words), touched({ closest: () => null })], [false, true]);
  assert.equal(heard.touchstart[1].passive, false, 'or the browser would not listen');
  heard.pointerdown[0]({ target: { closest: () => null }, pointerId: 6 });
  assert.equal(D.page.recorder.held, false);
  heard.pointerdown[0]({ target: words, pointerId: 7 });
  assert.deepEqual([D.page.recorder.held, captured], [true, [7]]);
  D.endAll('test');
});

test('the take goes on until the last finger on the button lets go; any other finger or click ends nothing', async () => {
  const { screen } = await heardScreen();
  const heard = {};
  D.wire({ ...screen.doc, addEventListener: (type, handler) => { heard[type] = handler; } });
  const target = { closest: selector => (selector === '#talk' ? { setPointerCapture() {} } : null) };
  const press = (pointerId, isPrimary) => heard.pointerdown({ target, pointerId, isPrimary });
  const ends = ['pointerup', 'pointercancel', 'lostpointercapture'];
  const { recorder } = D.page;
  press(7, true);
  press(8, false);
  for (const type of ends) heard[type]({ pointerId: 9 });
  heard.pointerup({ pointerId: 7 });
  assert.equal(recorder.held, true);
  heard.pointerup({ pointerId: 8 });
  assert.equal(recorder.held, false);
  for (const type of ends) {
    press(7, true);  // a finger whose release never came is forgotten at the next first finger
    press(9, true);
    assert.equal(recorder.held, true);
    heard[type]({ pointerId: 9 });
    assert.equal(recorder.held, false, type);
  }
  press(7, true);
  listeners.find(([type]) => type === 'blur')[1]();
  D.onKeyDown({ ...SPACE });
  for (const pointerId of [7, 1]) heard.pointerup({ pointerId });  // of a take that is over, and a click elsewhere, while Space is held
  assert.equal(recorder.held, true);
  D.endAll('test');
});

test('the page\'s own end of a recording is no lost microphone', async () => {
  for (const end of [recorder => recorder.finish(), recorder => recorder.pause('hidden'), recorder => recorder.end('discarded')]) {
    reset();
    const { recorder, node } = await armed();
    node.feed(tone(48000, 0.6));
    recorder.press();
    node.feed(tone(48000, 1));
    const ended = end(recorder);
    node.feed(tone(48000, 0.5));
    await ended;
    assert.equal(FakeContext.made[0].state, 'closed');
    assert.equal(recorder.lost, '');
  }
});

test('a microphone that is not given says so beside a button that asks again; given, both go', async () => {
  for (const heardOf of [false, true]) {  // refused, or given and of no use: then it is let go
    reset();
    const screen = formDocument('');
    doc = screen.doc;
    dictateScreen({ detail: { ...RECORDING } });
    const { createGain } = FakeContext.prototype;
    media.refused = !heardOf;
    FakeContext.prototype.createGain = () => { throw new Error('browser words'); };
    try {
      await D.maybeArm();
    } finally {
      FakeContext.prototype.createGain = createGain;
    }
    const [box, again] = [screen.els['#micError'], screen.els['#micButton']];
    assert.deepEqual([box.textContent, box.hidden, again.hidden, D.page.recorder], [D.MIC_REFUSED_TEXT, false, false, null]);
    assert.ok(media.tracks.every(track => track.readyState === 'ended') && FakeContext.made.every(context => context.state === 'closed'));
    media.refused = false;
    click({ action: 'mic' });
    await settle();
    assert.deepEqual([box.hidden, again.hidden, D.page.recorder.armed], [true, true, true]);
    D.endAll('test');
  }
});

test('a press on a muted microphone records nothing and says why; unmuted, the next press records and nothing is said', async () => {
  const { said } = await heardScreen();
  media.tracks[0].muted = true;  // muted already when it was given: the browser tells of no change
  D.talkDown();
  assert.deepEqual([D.page.recorder.held, said()], [false, D.MIC_MUTED_TEXT]);
  media.tracks[0].muted = false;
  D.talkDown();
  assert.deepEqual([D.page.recorder.held, said()], [true, '']);
  D.endAll('test');
});

// The Dictate screen of a recording of which the server holds a piece, as the page opens it; `open` goes elsewhere.
async function storedScreen({ size = 64000, refused = false } = {}) {
  reset();
  useModel();
  media.refused = refused;
  const row = modelRow(DICTATION_ID, START_KEY);
  row.segments.set(1, { key: 'stored before', size });
  model.rows.set(DICTATION_ID, row);
  const screen = r3Screen('');
  doc = screen.doc;
  const open = async to => {
    hash.value = to;
    await D.route();
    await settle(20);
  };
  await open(`#d/${DICTATION_ID}`);
  return { screen, row, open };
}

// Another tab in front of the page (true), and the page again (false).
async function tab(screen, ...hidden) {
  for (const now of hidden) {
    screen.doc.hidden = now;
    D.onVisibility();
    await settle(20);
  }
}

// A call on a phone: the audio thread stops and answers nothing.
function callComes() {
  FakeNode.made[0].port.postMessage = () => {};
  FakeContext.made[0].become('interrupted');
}

// Whether `act` is over, five seconds later at most.
async function over(act) {
  let done = false;
  act.then(() => { done = true; });
  for (let i = 0; i < 100 && !done; i++) {
    timers.advance(50);
    await settle(3);
  }
  return done;
}
const TOO_LARGE = { status: 413, body: { error: 'This piece of the recording is too large to send.' } };
const TOO_LARGE_LOST = `${TOO_LARGE.body.error} ${D.DISCARD_LOST_TEXT}`;

test('a take that ends while nothing is heard is not called kept: that is said until the next one, however it ended', async () => {
  const ends = {
    'let go of': [() => D.talkUp(), ''],
    'another window in front': [() => listeners.find(([type]) => type === 'blur')[1](), ''],
    'the microphone gone': [() => media.tracks.at(-1).lose('ended'), D.MIC_LOST_TEXT],
  };
  for (const [how, [end, words]] of Object.entries(ends)) {
    const { screen, node, said } = await heardScreen();
    D.wire({ ...screen.doc, addEventListener() {} });
    timers.advance(4000);
    D.talkDown();
    node.feed(tone(48000, 2));
    for (let i = 0; i < 32; i++) {
      node.recorder.push(new Int16Array(1600));
      node.post();
      timers.advance(100);
    }
    assert.equal(said(), D.MIC_SILENT_TEXT, how);
    end();
    assert.equal(said(), `${D.UNHEARD_TEXT} ${words}`.trim(), how);
    media.tracks.at(-1).lose('mute');  // another microphone comes, and it is still said
    await settle(20);
    assert.deepEqual([D.page.recorder.armed, said()], [true, D.UNHEARD_TEXT], how);
    soundComes(FakeNode.made.at(-1));
    D.talkDown();
    assert.deepEqual([D.page.recorder.held, said()], [true, ''], how);
    D.endAll('test');
  }
});

test('a recording another device went on with goes on here after all of it, and Finish names all of it', async () => {
  for (const refused of [false, true]) {
    const { screen, row, open } = await storedScreen();
    await takeOn(FakeNode.made.at(-1), 2, 440, 3);  // too loud: counted, on this page alone
    await open('');
    assert.deepEqual([...row.segments.keys()], [1, 2]);
    row.segments.set(3, { key: 'of the phone', size: 64000 });
    media.refused = refused;
    await open(`#d/${DICTATION_ID}`);
    const seconds = Math.floor([...row.segments.values()].reduce((sum, piece) => sum + piece.size, 0) / 32000);
    assert.equal(screen.els['#clock'].textContent, `0:0${seconds} of 15:00`);
    if (!refused) await takeOn(FakeNode.made.at(-1));
    await D.finishDictation();
    await settle(20);
    assert.deepEqual([[...row.segments.keys()], row.state], [refused ? [1, 2, 3] : [1, 2, 3, 4], 'transcribing']);
    assert.equal(requests.find(({ url }) => url.endsWith('/finish')).headers['X-Dictation-Capture'], '0,1');
    D.endAll('test');
  }
});

test('a microphone refused once another was given in its place is not said', async () => {
  const { screen, said, again } = await heardScreen();
  D.page.recorder.end('test');
  D.page.recorder = null;
  media.holdNext = 2;
  D.maybeArm();
  await tab(screen, true, false);  // while the browser asks
  assert.equal(media.waiting.length, 2);
  media.waiting[1]();
  await settle(20);
  media.waiting[0](Promise.reject(new Error('browser words')));
  await settle(20);
  assert.deepEqual([said(), again.hidden, D.page.recorder.armed], ['', true, true]);
  D.endAll('test');
});

test('a refused microphone is called refused, whatever was said before; near the session\'s end the button stays', async () => {
  const { screen, said, again } = await heardScreen();
  media.tracks[0].muted = true;
  D.talkDown();
  assert.equal(said(), D.MIC_MUTED_TEXT);
  media.refused = true;
  await tab(screen, true, false);
  assert.deepEqual([said(), again.hidden], [D.MIC_REFUSED_TEXT, false]);
  Object.assign(D.idle, { idleEnd: clock.wall + 900000, capEnd: clock.wall + 60000, warningMs: 120000 });
  click({ action: 'mic' });  // none is given so late
  await settle(20);
  assert.deepEqual([said(), again.hidden], [D.MIC_REFUSED_TEXT, false]);
  D.endAll('test');
});

test('after a Finish that failed the next microphone is no lost one, whatever ended the last', async () => {
  const { screen, node, said, other } = await heardScreen();
  D.talkDown();
  node.feed(tone(48000, 3));
  respond = url => (url.endsWith('/finish') ? BUSY_503 : { status: 200, body: {} });
  const press = D.finishDictation();
  callComes();
  assert.deepEqual([await over(press), said(), other()], [true, '', BUSY_503.body.error]);
  assert.doesNotMatch(screen.els['#status'].textContent, /microphone/);  // that it went meanwhile is no news
  D.onVisibility();
  await settle(20);
  assert.deepEqual([said(), D.page.recorder?.armed, media.tracks.length], ['', true, 2]);
  respond = () => ({ status: 200, body: {} });  // and what it records goes on after what is stored
  await takeOn(FakeNode.made.at(-1));
  await D.finishDictation();
  assert.deepEqual([pieceNumbers(DICTATION_ID), finishes().at(-1).segment_count], [['#1', '#2'], 2]);
  D.endAll('test');
});

const live = () => media.tracks.filter(track => track.readyState === 'live').length;
const ONE_STORED = { segment_count: 1, byte_total: 64000 };

test('Finish waits for a piece on its way; one refused is said, and the same press finishes nothing without it', async () => {
  for (const paused of [true, false]) {  // by another tab in front, or its microphone still on
    const { screen, row } = await storedScreen();
    model.hold = url => (url.endsWith('/segments') ? 'before' : false);
    await takeOn(FakeNode.made.at(-1), 3);
    if (paused) await tab(screen, true, false);
    const press = D.finishDictation();
    await settle(20);
    held.shift().release(TOO_LARGE);
    assert.equal(await over(press), true);
    await settle(20);
    assert.deepEqual([finishes(), row.state, screen.shown(), screen.els['#finishButton'].disabled],
      [[], 'recording', [`dictateError: ${TOO_LARGE_LOST}`], false], `paused: ${paused}`);
    assert.equal(D.page.notice, '', 'said here, it is kept for no other screen');
    await D.finishDictation();  // the doctor has read it
    assert.deepEqual([finishes(), row.state], [[ONE_STORED], 'transcribing']);
    D.endAll('test');
  }
});

test('a piece refused in the midst of a take is said, its microphone let go, and Finish then finishes what is stored', async () => {
  const { screen, row } = await storedScreen();
  const serve = respond;
  respond = (url, init) => (url.endsWith('/segments') ? TOO_LARGE : serve(url, init));
  const node = FakeNode.made.at(-1);
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, 16));
  await settle(20);
  D.talkUp();
  await settle(20);
  assert.deepEqual([screen.shown(), screen.els['#finishButton'].disabled, screen.els['#clock'].textContent, Boolean(D.page.recorder), live()],
    [[`dictateError: ${TOO_LARGE_LOST}`], false, '0:02 of 15:00', false, 0]);
  await over(D.finishDictation());
  assert.deepEqual([finishes(), row.state], [[ONE_STORED], 'transcribing']);
  D.endAll('test');
});

test('where the first piece of all is refused there is nothing to finish: its button is off, and the loss stays said', async () => {
  const ends = {
    'in the midst of a take': async node => {
      node.feed(tone(48000, 0.6));
      D.talkDown();
      node.feed(tone(48000, 16));
      await settle(20);
      D.talkUp();
    },
    'while Finish is out': async node => {
      await takeOn(node, 3);
      await over(D.finishDictation());
    },
    'in a pause': async (node, screen) => {
      await takeOn(node, 3);
      await tab(screen, true, false);
    },
  };
  for (const [how, end] of Object.entries(ends)) {
    reset();
    useModel();
    model.ids = [DICTATION_ID];
    const serve = respond;
    respond = (url, init) => (url.endsWith('/segments') ? TOO_LARGE : serve(url, init));
    const screen = r3Screen('ZZPATIENTZZ Alpha');
    doc = screen.doc;
    await at('#new');
    await chooseAndTick(screen.els);
    await end(FakeNode.made.at(-1), screen);
    await settle(20);
    assert.deepEqual([screen.shown(), screen.els['#finishButton'].disabled, screen.els['#clock'].textContent, finishes()],
      [[`dictateError: ${TOO_LARGE_LOST}`], true, '0:00 of 15:00', []], how);
    D.endAll('test');
  }
});

test('a refused Discard of a dictation that lost a piece is said, and the loss behind it', async () => {
  const { screen } = await storedScreen();
  const serve = respond;
  const answers = { segments: TOO_LARGE, discard: BUSY_503 };
  respond = (url, init) => answers[url.split('/').at(-1)] || serve(url, init);
  await takeOn(FakeNode.made.at(-1), 3);
  await tab(screen, true, false);
  assert.deepEqual(screen.shown(), [`dictateError: ${TOO_LARGE_LOST}`]);
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(40);
  assert.deepEqual(screen.shown(), [`dictateError: ${BUSY_503.body.error} ${TOO_LARGE_LOST}`]);
  D.endAll('test');
});

test('what the page said it keeps is said to be lost once the server refuses it, as after an update', async () => {
  const { screen } = await storedScreen();
  const serve = respond;
  let answer = BUSY_503;
  respond = (url, init) => (url.endsWith('/segments') ? answer : serve(url, init));
  await takeOn(FakeNode.made.at(-1), 3);
  await tab(screen, true, false);
  assert.deepEqual(screen.shown(), [`dictateError: ${D.UNSENT_TEXT}`]);
  answer = { status: 409, body: { error: 'Reload this page to continue.', error_code: 'client_outdated' } };
  await minutes(1);
  assert.deepEqual([screen.shown().length, screen.shown()[0].endsWith(`Reload this page to continue. ${D.DISCARD_LOST_TEXT}`)], [1, true]);
  D.endAll('test');
});

test('Finish pressed while a piece is on its way is sent wherever the doctor is by then, never once that piece was let go', async () => {
  const meanwhile = {
    'the list': [({ open }) => open(''), 1],
    'another dictation': [({ open }) => open(`#d/${SECOND_ID}`), 1],
    'Discard, not answered yet': [async () => {
      click({ action: 'discard' });
      click({ action: 'discard-go' });
      await settle(10);
    }, 0],
    'signed out': [() => D.endAll('signed-out'), 0],
    'signed out on the list': [async ({ open }) => {
      await open('');
      D.endAll('signed-out');
    }, 0],
  };
  for (const [what, [goes, sent]] of Object.entries(meanwhile)) {
    const flow = await storedScreen();
    const other = modelRow(SECOND_ID, KEY_B);
    for (let at = 1; at < 6; at++) other.segments.set(at, { key: `its own ${at}`, size: 3200 });
    model.rows.set(SECOND_ID, other);
    model.hold = url => (url.endsWith('/segments') || discardOut(url) ? 'before' : false);
    await takeOn(FakeNode.made.at(-1), 3);
    await tab(flow.screen, true, false);  // the piece is on its way, its microphone let go
    const press = D.finishDictation();
    await settle(10);
    await goes(flow);
    const piece = heldOut(url => url.endsWith('/segments'));
    piece.release(piece.answer.serve());
    await over(press);
    await settle(20);
    const { size } = flow.row.segments.get(2);
    assert.deepEqual(finishes(), sent ? [{ segment_count: 2, byte_total: 64000 + size }] : [], what);
    D.endAll('test');
  }
});

test('a Discard carried out ends its dictation on a screen opened of it meanwhile, its microphone and its take too', async () => {
  for (const [speaking, late] of [[false, false], [true, false], [true, true]]) {
    const { screen, open } = await storedScreen();
    model.ids = [SECOND_ID];
    let id = DICTATION_ID;
    model.hold = (url, init) => (late ? url === '/api/dictations' && init.method === 'POST' && 'after' : discardOut(url) && 'before');
    if (late) {  // discarded before its start answered: it goes once that is known
      id = SECOND_ID;
      await open('#new');
      await chooseAndTick(screen.els);
      await takeOn(FakeNode.made.at(-1));
    }
    click({ action: 'discard' });
    click({ action: 'discard-go' });
    await settle(10);
    await open('');
    await open(`#d/${id}`);
    const node = FakeNode.made.at(-1);
    soundComes(node);
    if (speaking) {
      D.talkDown();
      node.feed(tone(48000, 5));
    }
    assert.deepEqual([D.page.screen, D.page.recorder.armed, D.page.recorder.held], ['dictate', true, speaking]);
    letGo();
    await settle(30);
    assert.deepEqual([model.rows.get(id).discarded, D.page.screen, Boolean(D.page.recorder), live()], [true, 'message', false, 0],
      `speaking: ${speaking}, late: ${late}`);
    D.endAll('test');
  }
});

test('Finish stays off while a Discard of its dictation is out, though the last piece is answered', async () => {
  const { screen, open } = await storedScreen();
  model.hold = url => (url.endsWith('/segments') || discardOut(url) ? 'before' : false);
  await takeOn(FakeNode.made.at(-1), 3);
  await tab(screen, true, false);
  D.finishDictation();  // waits for that piece
  await settle(10);
  await open('');
  await open(`#d/${DICTATION_ID}`);
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(10);
  const piece = heldOut(url => url.endsWith('/segments'));
  piece.release(piece.answer.serve());
  await settle(20);
  assert.equal(screen.els['#finishButton'].disabled, true);
  D.endAll('test');
});

test('a loss that comes while the next screen loads is said on the one after it, when that one was never drawn', async () => {
  const { screen, open } = await storedScreen();
  model.hold = (url, init) => (url.endsWith('/segments') || (url === '/api/dictations' && init.method !== 'POST') ? 'before' : false);
  await takeOn(FakeNode.made.at(-1), 3);
  hash.value = '';
  D.route();  // the list, slow to come
  await settle(10);
  heldOut(url => url.endsWith('/segments')).release(TOO_LARGE);
  await settle(20);
  await open('#new');
  assert.deepEqual(screen.shown(), [`dictateError: ${TOO_LARGE.body.error} ${D.LEFT_LOST_TEXT}`]);
  model.hold = () => false;
  await open('');
  assert.deepEqual(screen.shown(), [], 'said once');
  D.endAll('test');
});

test("a loss kept for the next screen is said there before that dictation's own trouble, never covered by it", async () => {
  for (const [answer, trouble] of [[TOO_LARGE, TOO_LARGE_LOST], [BUSY_503, D.UNSENT_TEXT]]) {
    const { screen, open } = await storedScreen();
    const other = modelRow(SECOND_ID, KEY_B);
    other.segments.set(1, { key: 'its own', size: 64000 });
    model.rows.set(SECOND_ID, other);
    const serve = respond;
    respond = (url, init) => (url.endsWith('/segments') && url.includes(SECOND_ID) ? answer : serve(url, init));
    await open(`#d/${SECOND_ID}`);
    await takeOn(FakeNode.made.at(-1), 3);  // sent as its screen is left
    await open('');
    await open(`#d/${DICTATION_ID}`);
    model.hold = (url, init) => (url.endsWith('/segments') || (url === '/api/dictations' && init.method !== 'POST') ? 'before' : false);
    await takeOn(FakeNode.made.at(-1), 3);
    hash.value = '';
    D.route();  // the list, slow to come
    await settle(10);
    heldOut(url => url.endsWith('/segments')).release({ status: 409, body: { error: 'It holds no more.' } });
    await settle(20);
    await open(`#d/${SECOND_ID}`);
    assert.deepEqual(screen.shown(), [`dictateError: It holds no more. ${D.LEFT_LOST_TEXT} ${trouble}`]);
    D.endAll('test');
  }
});

test('a recording that holds no more is not told to go on once what waited has reached the server', async () => {
  const { screen, row } = await storedScreen({ size: 28800000 - 64000 });  // two seconds under fifteen minutes
  model.offline = true;
  await takeOn(FakeNode.made.at(-1), 3);
  model.offline = false;
  await minutes(1);
  assert.deepEqual([row.segments.size, screen.shown(), screen.els['#finishButton'].disabled], [2, [`dictateError: ${D.CAP_TEXT}`], false]);
  D.endAll('test');
});

test('a refused Discard of a recording that holds no more stays said, and what is left to do behind it', async () => {
  const { screen } = await storedScreen({ size: 28800000 });
  const serve = respond;
  respond = (url, init) => (url.endsWith('/discard') ? BUSY_503 : serve(url, init));
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  assert.deepEqual([screen.shown(), screen.els['#finishButton'].disabled, media.tracks.length],
    [[`dictateError: ${BUSY_503.body.error} ${D.CAP_TEXT}`], false, 0]);
  D.endAll('test');
});

test('a microphone given while a Finish is out can be used once that Finish has failed', async () => {
  const { screen, open } = await storedScreen();
  await open('');
  media.holdNext = 1;
  await open(`#d/${DICTATION_ID}`);
  model.hold = url => (url.endsWith('/finish') ? 'before' : false);
  const press = D.finishDictation();
  await settle(10);
  media.waiting[0]();
  await settle(10);
  soundComes(FakeNode.made.at(-1));
  assert.equal(screen.els['#talk'].disabled, true, 'never while it is out');
  held.shift().release(BUSY_503);
  await over(press);
  await settle(20);
  assert.deepEqual([screen.els['#talk'].disabled, screen.shown()], [false, [`dictateError: ${BUSY_503.body.error}`]]);
  D.endAll('test');
});

test('a piece refused once its screen was left is said on the screen the doctor is on, and once', async () => {
  const lost = `${TOO_LARGE.body.error} ${D.LEFT_LOST_TEXT}`;
  const screens = {
    'the list': ['', `listError: ${lost}`],
    'another dictation': [`#d/${SECOND_ID}`, `dictateError: ${lost}`],
    'its own again': [`#d/${DICTATION_ID}`, `dictateError: ${TOO_LARGE_LOST}`],
  };
  for (const finish of [false, true]) {
    for (const [where, [to, words]] of Object.entries(screens)) {
      const { screen, row, open } = await storedScreen();
      model.ids = [DICTATION_ID, SECOND_ID];
      model.rows.set(SECOND_ID, modelRow(SECOND_ID, KEY_B));
      model.hold = url => (url === `/api/dictations/${DICTATION_ID}/segments` ? 'before' : false);
      await takeOn(FakeNode.made.at(-1), 3);
      if (finish) D.finishDictation();
      await settle(20);
      await open(to);
      for (const entry of held.splice(0)) entry.release(TOO_LARGE);
      await settle(30);
      assert.deepEqual([row.segments.size, row.state, screen.shown()], [1, 'recording', [words]], `${where}, ${finish}`);
      D.endAll('test');
    }
  }
});

test('a recording that holds no more asks for no last sentence again', async () => {
  reset();
  const screen = formDocument('');
  doc = screen.doc;
  dictateScreen({ detail: { ...RECORDING, segments: Array.from({ length: 59 }, (_, at) => ({ index: at + 1, size: 3200 })) } });
  await D.maybeArm();
  const node = FakeNode.made[0];
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, 3));
  media.tracks[0].lose('ended');
  const says = id => screen.els[id].textContent;
  assert.equal(says('#micError'), inMidSentence(D.MIC_LOST_TEXT));
  await settle(20);
  assert.deepEqual([says('#micError'), says('#dictateError'), media.tracks.length], [D.MIC_LOST_TEXT, D.FULL_TEXT, 1]);
  D.endAll('test');
});

test('a call that hides the page just after Finish was pressed loses nothing, and nothing is called lost', async () => {
  const { screen, node, said, other } = await heardScreen();
  D.talkDown();
  node.feed(tone(48000, 3));
  const press = D.finishDictation();
  timers.advance(100);
  callComes();
  await tab(screen, true);
  assert.deepEqual([await over(press), said(), other()], [true, '', '']);
  assert.deepEqual(finishes(), [{ segment_count: 1, byte_total: uploads()[0].body.length }]);
  D.endAll('test');
});

test('a Finish that fails once its dictation was opened again can be pressed there, with no microphone too', async () => {
  for (const [what, how] of Object.entries({ 'no microphone': { refused: true }, full: { size: 28800000 }, given: {} })) {
    const { screen, open } = await storedScreen(how);
    model.hold = url => (url.endsWith('/finish') ? 'before' : false);
    D.finishDictation();
    await settle(20);
    await open('');
    await open(`#d/${DICTATION_ID}`);
    assert.equal(screen.els['#finishButton'].disabled, true, what);
    held.shift().release(BUSY_503);
    await settle(20);
    assert.equal(screen.els['#finishButton'].disabled, false, what);
    D.endAll('test');
  }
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
  const failed = (kind, doctor = null) => D.failedView({ id: DICTATION_ID, template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' },
    state: 'failed', failure_kind: kind, transcript: { machine: null, doctor } }, SHELL);
  assert.match(failed('busy'), /Transcription is busy\. Try again in a few minutes\./);
  assert.match(failed('busy'), /data-action="transcribe-again">Try again</);
  assert.match(failed('failed'), /data-action="transcribe-again"/);
  // the recording is still there: it may be read the next time
  assert.match(failed('storage'), /could not be read back\. Try again\. If it fails again, record it again\.[^]*data-action="transcribe-again"/);
  assert.match(failed('hold'), /Transcription is paused on this installation\. Try again later\./);
  assert.doesNotMatch(failed('ceiling'), /transcribe-again/);
  assert.match(failed('ceiling'), /This dictation reached its spending limit\./);
  const note = kind => failed(kind, { text: 'w' });
  assert.match(note('ceiling'), /This dictation has reached its limit, so nothing more can be written from it\./);
  assert.match(note('hold'), /Writing documents is paused on this installation\./);
  assert.match(note('too_long'), /The document could not be finished because it became too long\. Try again\./);
  assert.match(note('declined'), /The document was not written from these words\. Try again\./);
  for (const kind of ['unavailable', 'hold', 'busy', 'unreadable', 'declined', 'too_long', 'failed', 'a kind of a later version']) {
    assert.match(note(kind), /data-action="try-again">Try again</, kind);
  }
  // someone must look at what was sent first, or nothing more may be spent on it: no Try again, Discard only
  for (const kind of ['ceiling', 'unknown', 'reconcile']) {
    assert.doesNotMatch(note(kind), /try-again|write-as|<select/, kind);
    assert.match(note(kind), /data-action="discard">Discard</, kind);
  }
});

test('FAIL-5: Try again of a failed transcription sends lane A\'s transcribe-again act', async () => {
  reset();
  const detail = { id: DICTATION_ID, state: 'failed', failure_kind: 'busy', template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' },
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

// === the repair's own attack (laneINT2/REVIEW-REPAIR-1.md section 4): each counterexample the page and sign lenses
// reproduced on 5aabe7da, ported from their probes ======================================================================
// Lane A as a small stateful model (the page lens's harness): the start (a repeat of its client_key answers its
// dictation), the list, the detail, segments (start key, piece number and key), Finish's counts, discard and
// write-again, each by lane A's own refusals (dictation/views.py), so a sequence meets the server's answers. A request
// the model holds is 'after' (the server acts at once; its answer is late) or 'before' (it reaches the server late).
const KEY_B = '3b8a1f2e-9c4d-4e5f-8a6b-7c8d9e0f1a2b';
const MODEL_SAYS = CONTRACT.sentences;
const model = { ids: [], rows: new Map(), hold: () => false, segmentsDown: false, offline: false };
const modelRow = (id, key, more = {}) => ({ id, key, state: 'recording', template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' },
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
  model.rows.set(SECOND_ID, modelRow(SECOND_ID, KEY_B, { state: 'review', template: { id: 'gi.egd', version: 1, name: 'Upper endoscopy' },
    transcript: { machine: null, doctor: { text: 'w' }, machine_sha256: null },
    review: signable().review }));
  const screen = formDocument('');
  doc = screen.doc;
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle();
  const drawnA = screen.els['#main'].innerHTML;
  assert.match(drawnA, /<h1 id="failedTitle" tabindex="-1">Colonoscopy<\/h1>/);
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
    ? { status: 400, body: { error: 'That kind of document is not available. Choose another.' } } : modelServe(url, init));
  const { screen, recorder } = await newDictationTake(2);
  assert.match(screen.els['#dictateError'].textContent, /That kind of document is not available/);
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
  assert.equal(second.els['#dictateError'].textContent, `${MODEL_SAYS.segment_conflict} ${D.DISCARD_LOST_TEXT}`, 'the refusal is said');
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
  const transcribing = { id: DICTATION_ID, state: 'transcribing', template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' }, times: {},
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

async function takeOn(node, seconds = 2, freq = 440, amp = 0.3) {
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, seconds, { freq, amp }).map(value => Math.max(-1, Math.min(1, value))));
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
    ? { status: 400, body: { error: 'That kind of document is not available. Choose another.' } } : modelServe(url, init));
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
  assert.equal(screen.els['#dictateError'].textContent, `${MODEL_SAYS.segment_conflict} ${D.DISCARD_LOST_TEXT}`,
    'the refusal is said on the reopened screen');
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
  const transcribing = { id: DICTATION_ID, state: 'transcribing', template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' }, times: {},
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
  const CHANGED = 'The document has changed since this page was drawn. Look at it again.';
  reset();
  const detail = needsYou();
  const screen = liveDocument({ '#signDialog': dialogElement(), '#signText': element({ tagName: 'P' }) });
  doc = screen.doc;
  respond = () => ({ status: 200, body: detail });
  await D.openDictation(DICTATION_ID);
  respond = (url, init) => ((init.method || 'GET') === 'POST' ? { status: 409, body: { error: CHANGED } }
    : { status: 503, body: { error: 'The server could not do this just now. Try again in a moment.' } });
  click({ action: 'keep-line', id: 'F1' });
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
  held.shift().release({ status: 400, body: { error: 'That kind of document is not available. Choose another.' } });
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
    ? { status: 400, body: { error: 'That kind of document is not available. Choose another.' } } : modelServe(url, init));
  for (let waited = 0; waited < 70000; waited += 1000) {  // the start's next try, refused for good; the list redrawn
    timers.advance(1000);
    await settle(10);
  }
  assert.ok(requests.filter(r => r.url === '/api/dictations' && (r.method || 'GET') === 'GET').length >= 10, 'the list drew itself again');
  assert.match(String(listError.textContent), /not kept/, 'the loss is still said');
  assert.equal(listError.hidden, false);
  D.endAll('test');
});

// --- repair 3: round 3's page findings (SIGN3-1, R3PG-1 to R3PG-5), each ported from its verified reproduction ---------
// A document whose screens' boxes exist only while their screen is drawn, each drawn anew hidden and empty (the real
// DOM), and whose status line follows the drawn markup (the status screen's own "same step" reading).
const R3_BOXES = ['dictateError', 'micError', 'statusError', 'listError', 'messageError', 'noteError', 'wordsError', 'signedError', 'failedError'];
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
const NOT_AVAILABLE = { status: 400, body: { error: 'That kind of document is not available. Choose another.' } };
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
  for (let i = 0; i < 40; i++) { timers.advance(1000); await settle(10); soundComes(FakeNode.made.at(-1)); }
  assert.equal(row.segments.size, 0, 'the take was let go by the Discard');
  assert.deepEqual(screen.shown(), [`dictateError: ${BUSY_503.body.error} ${D.DISCARD_LOST_TEXT}`],
    'the refused Discard and what it let go: not that it reached the server, nor that it is kept');
  D.endAll('test');
});

// A recording whose Discard the server refused while a second piece of it was on its way, the first stored.
async function refusedDiscard() {
  reset();
  useModel();
  const row = modelRow(DICTATION_ID, START_KEY);
  model.rows.set(DICTATION_ID, row);
  const screen = r3Screen('');
  doc = screen.doc;
  hash.value = `#d/${DICTATION_ID}`;
  await D.route();
  await settle(20);
  const awayAndBack = async () => {
    for (const hidden of [true, false]) {
      doc.hidden = hidden;
      D.onVisibility();
      await settle(20);
    }
  };
  await takeOn(FakeNode.made.at(-1), 2);
  await awayAndBack();  // the page's own count of what is stored: one piece
  model.hold = url => (url.endsWith('/segments') ? 'before' : false);
  await takeOn(FakeNode.made.at(-1), 3);
  await awayAndBack();  // the second is on its way
  assert.deepEqual([row.segments.size, held.length], [1, 1]);
  const serve = respond;
  respond = (url, init) => (url.endsWith('/discard') ? BUSY_503 : serve(url, init));
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  model.hold = (url, init) => ((init.method || 'GET') === 'GET' ? 'before' : false);  // the next read of it is slow
  return { row, screen, awayAndBack };
}

test('a Discard the server refused leaves a recording that goes on after what the server has, nothing of the old said later', async () => {
  for (const answer of ['answer', 'lost']) {  // the piece on its way is stored, its answer come or lost
    const { row, screen, awayAndBack } = await refusedDiscard();
    const gone = [D.page.recorder, screen.els['#talk'].disabled, screen.els['#finishButton'].disabled];
    assert.deepEqual(gone, [null, true, true], 'no microphone while a piece may still be stored');
    letGo(answer);
    await settle(20);
    model.hold = () => false;
    letGo();
    await settle(20);
    const [node, { recorder }] = [FakeNode.made.at(-1), D.page];
    const stored = [...row.segments.values()].reduce((sum, piece) => sum + piece.size, 0);
    assert.deepEqual([row.segments.size, recorder.segmenter.nextIndex, recorder.offset], [2, 3, stored / 2], answer);
    assert.equal(screen.els['#clock'].textContent, '0:06 of 15:00');
    await takeOn(node, 1);
    await awayAndBack();
    assert.deepEqual([row.segments.size, screen.shown()], [3, [`dictateError: ${BUSY_503.body.error} ${D.DISCARD_LOST_TEXT}`]]);
    D.endAll('test');
  }
});

test('Discard pressed again while the first is out sends nothing more, and says why', async () => {
  const { screen } = await storedScreen();
  const discards = () => requests.filter(({ url }) => url.endsWith('/discard')).length;
  model.hold = url => (url.endsWith('/discard') ? 'before' : false);
  for (const again of [false, true]) {
    click({ action: 'discard' });
    assert.equal(screen.els['#discardDialog'].open, !again);
    click({ action: 'discard-go' });
    await settle(5);
  }
  assert.deepEqual([discards(), screen.shown()], [1, [`dictateError: ${D.DISCARDING_TEXT}`]]);
  model.hold = () => false;
  held.shift().release(BUSY_503);
  await settle(20);
  assert.deepEqual([screen.shown(), D.page.recorder?.armed], [[`dictateError: ${BUSY_503.body.error}`], true]);
  click({ action: 'discard' });  // answered, it can be pressed again
  click({ action: 'discard-go' });
  await settle(20);
  assert.deepEqual([discards(), hash.value], [2, '']);
  D.endAll('test');
});

test('Discard pressed again while the first, its answer lost, is being read: the screen opens anew once, its microphone its own', async () => {
  const { screen } = await storedScreen();
  const serve = respond;
  let presses = 0;
  respond = (url, init) => {
    if (!url.endsWith('/discard')) return serve(url, init);
    presses += 1;
    return presses === 1 ? 'offline' : BUSY_503;
  };
  for (let press = 0; press < 2; press++) {
    click({ action: 'discard' });
    click({ action: 'discard-go' });
    await settle(20);
  }
  assert.deepEqual([presses, D.page.recorder?.armed, media.tracks.length], [2, true, 2]);
  soundComes(FakeNode.made.at(-1));
  await minutes(3);  // the first is known now: it was not carried out
  assert.deepEqual([D.page.recorder?.armed, media.tracks.length], [true, 2]);
  media.tracks.at(-1).lose('ended');
  assert.deepEqual(screen.shown(), [`dictateError: ${BUSY_503.body.error}`, `micError: ${D.MIC_LOST_TEXT}`]);
  D.endAll('test');
});

test('a screen left while a refused Discard waits for the last piece is not drawn over', async () => {
  await refusedDiscard();
  model.hold = () => false;
  hash.value = '';
  await D.route();
  letGo();
  await settle(20);
  assert.deepEqual([D.page.screen, D.page.recorder], ['list', null]);
  D.endAll('test');
});

test('a microphone refused after its screen was left is not said on another dictation\'s; its own, opened again just then, says it', async () => {
  reset();
  useModel();
  const screen = r3Screen('');
  doc = screen.doc;
  const open = async (id, key) => {
    model.rows.set(id, modelRow(id, key));
    hash.value = `#d/${id}`;
    D.route();
    await settle(20);
  };
  media.holdNext = 1;
  await open(DICTATION_ID, START_KEY);
  await open(SECOND_ID, KEY_B);
  for (const refuse of media.waiting.splice(0)) refuse(Promise.reject(new Error('browser words')));
  await settle(20);
  const now = () => [screen.shown(), screen.els['#micButton'].hidden, Boolean(D.page.recorder?.armed)];
  assert.deepEqual(now(), [[], true, true]);
  media.refused = true;
  await open(DICTATION_ID, START_KEY);
  click({ action: 'mic' });
  await open(DICTATION_ID, START_KEY);
  assert.deepEqual(now(), [[`micError: ${D.MIC_REFUSED_TEXT}`], false, false]);
  D.endAll('test');
});

test('a page put away at whatever moment its start answers sends what was said, whole, and Finish counts it', async () => {
  for (let turns = 0; turns < 40; turns += 1) {
    reset();
    useModel();
    model.ids = [DICTATION_ID];
    const screen = formDocument('ZZPATIENTZZ Alpha');
    doc = screen.doc;
    hash.value = '#new';
    await D.route();
    await chooseAndTick(screen.els);
    FakeNode.made.at(-1).feed(tone(48000, 0.6));
    D.talkDown();
    FakeNode.made.at(-1).feed(tone(48000, 1));
    for (let turn = 0; turn < turns; turn += 1) await null;
    doc.hidden = true;
    D.onVisibility();
    await settle(20);
    assert.equal(model.rows.get(DICTATION_ID).segments.size, 1, `after ${turns} turns`);
    near(uploads()[0].body.length / 2, PREROLL + 16000, `after ${turns} turns`);
    assert.ok(uploads()[0].body.some(byte => byte !== 0));
    await D.finishDictation();
    assert.equal(model.rows.get(DICTATION_ID).finished?.count, 1, `after ${turns} turns`);
    D.endAll('test');
  }
});

test('a recorder that stopped is never started over: after a Finish that failed the next goes on after what it stored', async () => {
  reset();
  useModel();
  model.ids = [DICTATION_ID];
  const { screen, node } = await newDictationTake(2);
  const serve = respond;
  respond = (url, init) => (url.endsWith('/finish') ? BUSY_503 : serve(url, init));
  await D.finishDictation();
  assert.equal(D.page.recorder.stopped, 'finished');
  screen.els['#printName'] = element({ value: 'Dr Other Name' });
  await D.saveName();  // whatever asks for the microphone next
  await settle(20);
  const [{ recorder }, row] = [D.page, model.rows.get(DICTATION_ID)];
  assert.deepEqual([recorder.segmenter.nextIndex, recorder.offset * 2], [2, row.segments.get(1).size]);
  respond = serve;
  await takeOn(FakeNode.made.at(-1), 1);
  await D.finishDictation();
  assert.deepEqual([FakeNode.made.at(-1) === node, row.state, row.finished?.count], [false, 'transcribing', 2]);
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
  assert.equal(screen.els['#statusWords'].textContent, 'Writing the document', 'the screen moved on');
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
  soundComes(FakeNode.made.at(-1));
  await minutes(5);
  assert.ok(model.rows.has(DICTATION_ID), 'refused: the dictation stays');
  assert.equal(requests.filter(r => discardOut(r.url)).length, 1, 'and no late, queued or retried Discard carries it out');
  assert.ok(race.screen.shown().some(line => line.includes('The server could not do this just now')), 'he is told it was refused');
  D.endAll('test');
});

test('a recorder that a refused Discard let go counts nothing of what is stored, however late it ends', async () => {
  reset();
  const { screen } = await reopenedWhileItsStartIsOut();
  const serve = respond;
  respond = (url, init) => (discardOut(url) ? BUSY_503 : serve(url, init));
  click({ action: 'discard' });
  click({ action: 'discard-go' });
  await settle(20);
  await takeOn(FakeNode.made.at(-1));
  await tab(screen, true);
  const start = heldOut(startOut);
  start.release(start.answer.serve());  // the first screen's start answers only now, and its recorder ends
  await settle(20);
  await tab(screen, false);
  await takeOn(FakeNode.made.at(-1));
  await tab(screen, true);
  assert.deepEqual([[...model.rows.get(DICTATION_ID).segments.keys()], screen.shown()], [[1, 2, 3], [`dictateError: ${BUSY_503.body.error}`]]);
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
  assert.ok(shown.some(line => line.includes('What you recorded for the dictation you left since it last reached the server was not kept.')),
    'the refused Discard says what it let go, and of which dictation');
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

test('P5-PG-2 (c): a Discard refused on the Transcribing screen stays said when the service falls silent and the same step is drawn anew', async () => {
  reset();
  const screen = liveDocument({ '#discardDialog': dialogElement(), '#discardText': element({ tagName: 'P' }) });
  doc = screen.doc;
  let responding = true;
  const refusal = CONTRACT.sentences.discard_on_hold;
  respond = (url, init) => ((init.method || 'GET') === 'POST' && url.endsWith('/discard') ? { status: 409, body: { error: refusal } }
    : url === `/api/dictations/${DICTATION_ID}` ? { status: 200, body: { id: DICTATION_ID, state: 'transcribing', failure_kind: '',
      template: { id: 'gi.egd', version: 1, name: 'Upper endoscopy' }, times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' },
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

test('BOX5R-1: a press of Hold to talk within a double click\'s reach of the warning closing starts no take; one a moment later does', async () => {
  reset();
  respond = () => ({ status: 200, body: { idle_seconds: 900, cap_seconds: 30000, warning_seconds: 120, session: TAG } });
  const { recorder, node } = await armed();
  soundComes(node);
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

test('MERGE-LENS-3: a press of Hold to talk still held once the warning\'s window has passed is a take; one released inside it is none', async () => {
  for (const held of [true, false]) {
    reset();
    respond = () => ({ status: 200, body: { idle_seconds: 900, cap_seconds: 30000, warning_seconds: 120, session: TAG } });
    const { recorder, node } = await armed();
    soundComes(node);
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

test('D640R-2 (D644): a Space released on a box inside the window ends the deferred press - no take later with nothing held', async () => {
  reset();
  respond = () => ({ status: 200, body: { idle_seconds: 900, cap_seconds: 30000, warning_seconds: 120, session: TAG } });
  const { recorder, node } = await armed();
  soundComes(node);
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

test('Automatic arms the microphone with no kind chosen by hand, and its start says so and names no kind; a kind chosen by hand is named with its version; either is locked once sent', async () => {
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

test('with nothing chosen, neither Automatic nor a kind, no press is taken and no start leaves', async () => {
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

// --- the kinds of document, and the Dictate form --------------------------------------------------------------------------
const optionsOf = root => root.all('option').map(option => [option.attr('value'), option.text, option.attr('selected') !== null]);

test('the list of kinds holds a library of 510 in its groups, Automatic first and chosen; where one must be chosen the first line chooses nothing', async () => {
  const library = Array.from({ length: 51 }, (_, g) => ({ slug: `group-${g}`, name: `Specialty ${g}`, own: g < 3,
    types: Array.from({ length: 10 }, (__, t) => ({ id: `group-${g}.kind_${t}`, version: 1, name: `Kind ${g} of ${t}`, kind: 'visit', coded: true })) }));
  const shell = D.readShell({ libraryJson: JSON.stringify(library), linesJson: JSON.stringify(LINES) });
  const ids = library.flatMap(group => group.types.map(type => type.id));
  assert.equal(ids.length, 510);
  const form = dom(D.dictateView(shell, { name: 'Dr Synthetic Signer' }));
  assert.deepEqual(form.all('#template optgroup').map(group => [group.attr('label'), group.all('option').length]),
    library.map(group => [group.name, 10]), 'one group a specialty, in the server\'s order');
  const offered = optionsOf(form.one('#template'));
  assert.deepEqual(offered[0], ['auto', 'Automatic (heard from what you say)', true]);
  assert.deepEqual(offered.slice(1).map(([id]) => id), ids);
  assert.equal(offered.filter(([, , chosen]) => chosen).length, 1);
  // the choice, the failure and "write it as another kind" draw the same list, without Automatic
  for (const drawn of [D.chooseView({ id: DICTATION_ID, template: {} }, shell),
    D.failedView({ template: { id: '' }, failure_kind: 'failed', transcript: { doctor: { text: 'w' } } }, shell)]) {
    const list = optionsOf(dom(drawn).one('#newType'));
    assert.deepEqual(list[0].slice(0, 2), ['', 'Choose the kind of document']);
    assert.deepEqual(list.slice(1).map(([id]) => id), ids);
  }
  // the last of the 510 starts a dictation under its own id and version
  reset();
  D.page.shell = { ...SHELL, library: shell.library };
  respond = (url, init) => (init.method === 'POST' ? { status: 201, body: { id: DICTATION_ID, state: 'recording' } } : { status: 200, body: {} });
  const screen = formDocument('ZZPATIENTZZ Alpha');
  doc = screen.doc;
  hash.value = '#new';
  await D.route();
  screen.els['#template'].value = 'group-50.kind_9';
  D.onChange({ target: screen.els['#template'] });
  screen.els['#attest'].checked = true;
  D.onChange({ target: screen.els['#attest'] });
  await settle(12);
  await heldTake(FakeNode.made.at(-1), 1);
  const [start] = starts().map(request => JSON.parse(request.body));
  assert.deepEqual([start.template_id, start.template_version], ['group-50.kind_9', 1]);
  D.endAll('test');
});

test('the Dictate form: the name to print, the typed fields, Automatic chosen, the two lines and the synthetic box', () => {
  const root = dom(D.dictateView(SHELL, { name: '' }));
  assert.equal(root.one('label[for="printName"]').text, 'Your name as it prints on your notes');
  assert.deepEqual(optionsOf(root.one('#template')), [['auto', 'Automatic (heard from what you say)', true], ['gi.colonoscopy', 'Colonoscopy', false],
    ['gi.egd', 'Upper endoscopy', false], ['general.letter', 'Referral or results letter', false], ['cardiology.echo', 'Echocardiogram report', false]]);
  assert.deepEqual(root.all('.dictate-line').map(each => each.text), LINES);
  for (const [key, words, kind] of D.TYPED_FIELDS) {
    const box = root.one(`#typed-${key}`);
    assert.equal(root.one(`label[for="typed-${key}"]`).text, words);
    assert.equal(box.attr('data-typed'), key);
    if (kind === 'select') assert.deepEqual(optionsOf(box).filter(([, , chosen]) => chosen), [['unknown', 'Not sure', true]]);
    else assert.deepEqual([box.attr('type'), box.attr('maxlength')], [kind, kind === 'text' ? String(CONTRACT.limits.typed_field_chars) : null]);
  }
  assert.equal(root.one('label.check').text.trim(), 'This dictation is synthetic. It contains no real patient information.');
  assert.equal(root.one('.press-line').text, D.PRESS_TEXT);
  assert.notEqual(root.one('#micButton').attr('hidden'), null, 'nothing to ask again for yet');
  assert.notEqual(root.one('#talk').attr('disabled'), null, 'the talk button is off until the microphone is armed');
  const named = dom(D.dictateView(SHELL, { name: 'Dr Synthetic <Signer>' }));
  assert.equal(named.one('#signerName').text, 'Dr Synthetic <Signer>');
  assert.equal(named.one('#printName'), null);
  // no box keeps a history in the browser or sends its words to a spelling service
  for (const box of [...root.all('input'), ...dom(D.wordsView({ template: {} }, 'The cecum.', [])).all('textarea')]) {
    if (box.attr('type') === 'checkbox') continue;
    assert.deepEqual([box.attr('autocomplete'), box.attr('spellcheck')], ['off', 'false'], box.attr('id'));
  }
});

test('a chosen kind shows what such a document usually holds and what is often forgotten; Automatic and a kind of another practice show neither', async () => {
  reset();
  const els = { '#main': element({ tagName: 'MAIN' }), '#cues': element({ tagName: 'DIV' }), '#template': element({ id: 'template', tagName: 'SELECT', value: 'auto' }) };
  doc = documentWith(els);
  hash.value = '#new';
  await D.route();
  assert.equal(D.page.chosen, D.AUTO);
  assert.equal(dom(els['#main'].innerHTML).one('#cues').text, '');
  const choose = value => {
    els['#template'].value = value;
    D.onChange({ target: els['#template'] });
    return dom(els['#cues'].innerHTML).all('p').map(each => each.text);
  };
  assert.deepEqual(choose('gi.colonoscopy'), ['Such a document usually holds: Indication; Polyps and treatment.', 'Often forgotten: Withdrawal time.']);
  assert.deepEqual(choose('cardiology.echo'), []);
  assert.deepEqual(choose('auto'), []);
  // still to be read while recording: a dictation reopened draws its own kind's
  assert.match(D.dictateView(SHELL, { resume: { template: { id: 'gi.egd', name: 'Upper endoscopy' } } }), /Often forgotten:<\/strong> Where the biopsies were taken\./);
  // the server's data, read as what it should be or as nothing
  assert.deepEqual(D.readShell({ libraryJson: '{not json', linesJson: '["one", 2, null]' }).library, []);
  assert.deepEqual(D.readShell({ libraryJson: '[]', linesJson: '["one", 2, null]' }).lines, ['one']);
  assert.deepEqual(D.readShell({}).lines, []);
  assert.deepEqual(D.readShell({ visitJson: '{"open":true,"seconds":3600}' }).visit, { open: true, seconds: 3600 });
  for (const none of [undefined, '', '{not json', '[]', 'null', '"open"', '7']) assert.equal(D.readShell({ visitJson: none }).visit, null);
  assert.deepEqual([{ recorded_as: 'visit' }, { recorded_as: 'dictation' }, {}, null].map(D.isVisit), [true, false, false, false]);
  D.endAll('test');
});

test('every state the server names has its words in the list, and the page formats no time of its own', () => {
  assert.deepEqual(Object.keys(D.STATE_LABELS).sort(), [...CONTRACT.types.state.enum].sort());
  assert.equal(new Date('2027-01-15T05:30:00Z').getHours(), 5, 'this process runs in UTC');
  assert.doesNotMatch(SOURCE, /toLocale|Intl\.|getHours|getTimezoneOffset|toISOString|new Date\(|formatTimestamp/);
});

// --- the document: what the agents wrote, what the doctor does with it, the signature -----------------------------------
const { DIGEST, COLONOSCOPY, LETTER, lineOf, rowOf, sectionOf, findingOf, needsYou, signable, letter, crowded,
  FIRST_ID, firstDocument, addendum } = require('./dictation_review_driver.cjs');
const OTHER_DIGEST = 'b'.repeat(64);

async function at(value) {
  hash.value = value;
  await D.route();
  await settle(20);
}

function heldOut(predicate) {
  const index = held.findIndex(entry => predicate(entry.url, entry.method));
  assert.ok(index >= 0, 'the request is held');
  return held.splice(index, 1)[0];
}

// A document on the screen and a server behind it: a read answers `flow.detail` as it now is, an act `flow.answer(url, body)`.
async function opened(detail = needsYou()) {
  reset();
  const flow = { detail, answer: () => ({ status: 200, body: {} }), signDialog: dialogElement(), discardDialog: dialogElement(),
    idleDialog: dialogElement(), signText: element({ tagName: 'P' }), status: element({ tagName: 'DIV', textContent: '' }) };
  flow.screen = liveDocument({ '#signDialog': flow.signDialog, '#signText': flow.signText, '#discardDialog': flow.discardDialog,
    '#discardText': element({ tagName: 'P' }), '#idleDialog': flow.idleDialog, '#idleTitle': element({ tagName: 'H2' }),
    '#idleText': element({ tagName: 'P' }), '#idleStay': element({ tagName: 'BUTTON' }), '#idleClose': element({ tagName: 'BUTTON' }),
    '#status': flow.status });
  const every = flow.screen.doc.querySelectorAll;
  flow.screen.doc.querySelectorAll = selector => (selector === 'dialog' ? [flow.signDialog, flow.discardDialog, flow.idleDialog] : every(selector));
  doc = flow.screen.doc;
  respond = (url, init) => {
    if (url === D.ACTIVITY_URL) return { status: 200, body: { idle_seconds: 900, cap_seconds: 36000, warning_seconds: 120, session: TAG } };
    if (init.method === 'POST') return flow.answer(url, init.body ? JSON.parse(init.body) : null);
    if (url === '/api/dictations') return { status: 200, body: { dictations: [], held: flow.held === true } };
    if (/\/audio\?part=/.test(url)) return { status: 200, bytes: new Uint8Array(96044), html: false };
    return { status: 200, body: structuredClone(flow.detail) };
  };
  flow.one = selector => flow.screen.find(selector)[0] || null;
  flow.all = selector => flow.screen.find(selector);
  flow.focus = () => flow.screen.state.focused.at(-1);
  // what is said in a box of the screen: '' while it is not drawn, or drawn hidden
  flow.said = (id = 'noteError') => (flow.one(`#${id}`)?.attr('hidden') === null ? flow.one(`#${id}`).text : '');
  await at(`#d/${DICTATION_ID}`);
  return flow;
}

const sent = () => requests.filter(request => request.method === 'POST' && request.url !== D.ACTIVITY_URL)
  .map(request => [request.url.split('/').pop(), JSON.parse(request.body)]);
const reads = () => requests.filter(request => request.method === 'GET' && request.url === `/api/dictations/${DICTATION_ID}`).length;
const doing = (action, data = {}) => `[data-action="${action}"]${Object.entries(data).map(([key, value]) => `[data-${key}="${value}"]`).join('')}`;
const dataOf = el => Object.fromEntries(Object.entries(el.attrs).filter(([key]) => key.startsWith('data-')).map(([key, value]) => [key.slice(5), value]));
function targetOf(el) {
  const up = name => { for (let each = el; each?.attrs; each = each.parent) if (Object.hasOwn(each.attrs, name)) return each; return null; };
  return { id: el.attr('id') || '', tagName: el.tag.toUpperCase(), type: el.attr('type') || '', value: el.attrs.value ?? '', dataset: dataOf(el),
    closest: selector => { const found = up(/^\[([\w-]+)\]$/.exec(selector)?.[1]); return found ? { dataset: dataOf(found) } : null; } };
}
// a click on something the page drew: it must be there, and not off; it carries only what was drawn on it
function press(flow, selector, detail = 1) {
  const el = flow.one(selector);
  assert.ok(el, `drawn: ${selector}`);
  assert.equal(el.attr('disabled'), null, `on: ${selector}`);
  D.onClick({ detail, target: targetOf(el) });
}
// typing in a box the page drew: the box holds it, and the page is told of it as the browser tells it
function type(flow, id, words) {
  const box = flow.one(`#${id}`);
  assert.ok(box, `drawn: ${id}`);
  assert.equal(box.attr('readonly'), null, `${id} takes typing`);
  box.attrs.value = words;
  D.onInput({ target: targetOf(box) });
}
const textsOf = els => els.map(el => el.text.replace(/\s+/g, ' ').trim());

test('while the document is written its steps are listed in words, the present one marked, and a change asked for has steps of its own', async () => {
  const drawn = (kind, more = {}) => {
    const detail = { id: DICTATION_ID, state: 'writing', choose_mode: 'auto', template: {}, processing: { job: { kind }, responding: true }, ...more };
    const root = dom(D.statusView(detail, 'unused'));
    return [root.one('#statusWords').text, textsOf(root.all('.steps li'))];
  };
  assert.deepEqual(drawn('pick_type'), ['Working out what kind of document this is', ['Working out what kind of document this is Now',
    'Writing the document', 'Checking it against your words', 'Correcting it, if needed']]);
  assert.deepEqual(drawn('check_note'), ['Checking it against your words', ['Working out what kind of document this is Done',
    'Writing the document Done', 'Checking it against your words Now', 'Correcting it, if needed']]);
  assert.equal(drawn('fix_note')[0], 'Correcting it');
  assert.deepEqual(drawn('write_note', { choose_mode: '' })[1], ['Writing the document Now', 'Checking it against your words', 'Correcting it, if needed'],
    'a kind chosen by hand is not worked out');
  const review = { asked: 'Move the plan to the top', changed: null };
  assert.deepEqual(drawn('fix_note', { review }), ['Making your change', ['Making your change Now', 'Checking it against your words']]);
  assert.deepEqual(drawn('write_note', { review: { asked: '', changed: { asked: 'Move the plan to the top' } } }), drawn('write_note'),
    'written anew after a change was made, it is written, not changed');
  // the steps follow the server's own reads, and the document is drawn when it is ready
  const flow = await opened({ ...needsYou(), state: 'writing', review: null, processing: { job: { kind: 'write_note' }, responding: true } });
  assert.equal(flow.status.textContent, 'Writing the document');
  flow.detail.processing.job.kind = 'check_note';
  timers.advance(3000);
  await settle(20);
  assert.equal(flow.one('#statusWords').text, 'Checking it against your words');
  assert.equal(flow.status.textContent, 'Checking it against your words');
  flow.detail = needsYou();
  timers.advance(3000);
  await settle(20);
  assert.equal(flow.one('#docTitle').text, 'Colonoscopy Report');
  assert.equal(flow.status.textContent, 'The document is ready. Read it, then sign.');
  D.endAll('test');
});

test('a dictation whose kind was not certain asks for it once, sends the kind chosen, and says a refusal where he chose', async () => {
  const flow = await opened({ ...needsYou(), state: 'choosing', review: null, template: { id: '', version: 0, name: '' } });
  assert.equal(flow.one('h1').text, 'Which kind of document is this?');
  assert.equal(flow.status.textContent, 'Choose the kind of document');
  press(flow, doing('choose-type'));
  await settle();
  assert.deepEqual([flow.said('chooseError'), sent()], [D.PICK_FIRST_TEXT, []], 'nothing chosen: nothing sent');
  flow.answer = () => ({ status: 409, body: { error: CONTRACT.sentences.type_not_now } });
  type(flow, 'newType', 'gi.egd');
  press(flow, doing('choose-type'));
  await settle(20);
  assert.equal(flow.said('chooseError'), CONTRACT.sentences.type_not_now);
  assert.deepEqual(optionsOf(flow.one('#newType')).filter(([, , chosen]) => chosen), [['gi.egd', 'Upper endoscopy', true]], 'his choice stands');
  flow.answer = () => {
    Object.assign(flow.detail, { state: 'writing', template: { id: 'gi.egd', version: 1, name: 'Upper endoscopy' }, processing: { job: { kind: 'write_note' }, responding: true } });
    return { status: 200, body: { state: 'writing' } };
  };
  press(flow, doing('choose-type'));
  await settle(20);
  assert.deepEqual(sent(), [['choose-type', { template: 'gi.egd' }], ['choose-type', { template: 'gi.egd' }]]);
  assert.deepEqual(bodyProblems('choose_type', sent()[1][1]), []);
  assert.equal(flow.one('#statusWords').text, 'Writing the document');
  D.endAll('test');
});

test('the document is drawn as it prints: its header, its title, sections, paragraphs, a real table and a numbered list, each line marked in words', async () => {
  const flow = await opened();
  assert.equal(flow.one('h1').text, 'Colonoscopy');
  assert.deepEqual(textsOf(flow.all('.note-fields dt')), ['Patient', 'Date of birth', 'Date of service', 'Place of service', 'Endoscopist',
    'Referring clinician', 'Insurance (not printed)']);
  const values = textsOf(flow.all('.note-fields dd'));
  assert.equal(values[0], 'ZZPATIENTZZ Synthetic Edit');
  assert.equal(values[1], 'Not given Needed before you can sign Heard: 31 Jan 1970 Use it Edit');
  assert.equal(values[2], '14 Jan 2027 Edit', 'as it prints, never a date the page made');
  assert.equal(values[4], 'Dr Synthetic Signer');
  assert.equal(values[5], 'Not given Heard: Dr Rivera Use it Edit');
  assert.equal(values[6], 'Commercial or other Edit');
  assert.equal(flow.one('h2 #docTitle').text, 'Colonoscopy Report');
  assert.deepEqual(textsOf(flow.all('.paper h3')), ['INDICATION', 'POLYPS', 'PLAN'], 'each heading as the server prints it');
  assert.doesNotMatch(fs.readFileSync(path.join(STATIC, 'dictation.css'), 'utf8'), /text-transform:\s*(?!none)/, 'and no style changes a letter of it');
  press(flow, '#heading-T3');
  assert.equal(flow.one('#edit0').attr('value'), 'Plan', 'changed as it is kept');
  press(flow, doing('cancel-edit'));
  assert.deepEqual(textsOf(flow.all('#section-T1 .paragraph')), ['Average-risk screening. No symptoms.',
    'She tolerated it well. Not heard in the dictation'], 'sentences flow together; a new paragraph where the document has one');
  assert.deepEqual(flow.all('#section-T2 thead th').map(cell => [cell.attr('scope'), cell.text]),
    [['col', 'Location'], ['col', 'Size'], ['col', 'Removal']]);
  assert.equal(flow.one('#columns-T2 button').attr('aria-label'), 'Edit the column titles');
  assert.deepEqual(textsOf(flow.all('#line-N4 td')), ['Ascending colon Please check', '16 mm', 'Cold snare', 'Edit']);
  assert.ok(flow.one('.table-scroll[role="region"][tabindex="0"]'), 'a wide table scrolls in a box of its own, by the keyboard too');
  assert.deepEqual(textsOf(flow.all('#section-T2 .paragraph')), ['It was retrieved.'], 'its lines print under the table');
  assert.deepEqual(textsOf(flow.all('#section-T3 ol li')), ['Repeat colonoscopy in three years. Please check',
    'Start omeprazole 20 mg daily. Please check Not heard in the dictation']);
  assert.deepEqual(textsOf(flow.all('.not-said li')), ['Withdrawal time']);
  // a line the doctor typed is his, and so is one written from a change he asked for: neither was made up
  const typed = await opened();
  const [line] = typed.detail.review.note.sections[2].lines.slice(1);
  for (const [more, words] of [[{ by: 'doctor' }, /^Start omeprazole 20 mg daily\. Please check Typed by you, not dictated$/],
    [{ by: 'agent', from: ['DOCTOR'] }, /^Start omeprazole 20 mg daily\. Please check From the change you asked for$/],
    [{ by: 'agent', from: ['S2', 'DOCTOR'] }, /^Start omeprazole 20 mg daily\. Please check From the change you asked for$/]]) {
    Object.assign(line, more);
    await D.openDictation(DICTATION_ID);
    assert.match(textsOf([typed.one('#line-N7')])[0], words);
  }
  // and so is one as a correction they used left it, whatever that correction names
  Object.assign(line, { by: 'doctor', from: [] });
  Object.assign(typed.detail.review.check.findings[1], { answered: 'used', said: ['S2'], fix: line.text });
  await D.openDictation(DICTATION_ID);
  assert.deepEqual(textsOf([typed.one('#line-N7')]), ['Start omeprazole 20 mg daily. Typed by you, not dictated']);
  Object.assign(line, { by: 'agent', from: ['S2', 'DOCTOR'] });
  await D.openDictation(DICTATION_ID);
  press(typed, '#line-N7');
  assert.deepEqual(typed.all('.editor q').map(said => said.text), ['Six millimeter polyp in the ascending colon, cold snare.'], 'only what he dictated is quoted');
  D.endAll('test');
});

test('what the check found is listed with his own words, a Play, the correction drawn and what he can do; answered ones leave the list', async () => {
  const flow = await opened();
  const cards = flow.all('.finding');
  assert.deepEqual(cards.map(card => card.one('.finding-note').text), needsYou().review.check.findings.map(finding => finding.note));
  const [changed, added, missing, unclear] = cards;
  assert.equal(changed.one('q').text, 'Six millimeter polyp in the ascending colon, cold snare.');
  assert.deepEqual([textsOf(changed.all('.fix th')), textsOf(changed.all('.fix td'))], [['Location', 'Size', 'Removal'], ['Ascending colon', '6 mm', 'Cold snare']]);
  const choices = card => textsOf(card.all('.choices button'));
  assert.deepEqual(choices(changed), ['Use the correction', 'Keep it as it is', 'Show it']);
  assert.equal(added.one('.fix s').text, 'Start omeprazole 20 mg daily.');
  assert.deepEqual(choices(added), ['Delete this line', 'Keep it as it is', 'Show it']);
  assert.deepEqual(textsOf(missing.all('.fix p')), ['To add under “Plan”, at the end:', 'Referred by Dr. Rivera.']);
  assert.deepEqual(choices(unclear), ['Change it', 'Keep it as it is', 'Show it']);
  assert.equal(unclear.one('.fix'), null);
  assert.equal(unclear.one('[data-action="play-said"]'), null, 'no known time: nothing to play');
  press(flow, doing('play-said', { label: 'S2' }));
  await settle(20);
  assert.deepEqual(FakeContext.made[0].played[0].map(value => Math.round(value * 1000) / 1000), [0.5, 2], 'from half a second before to half a second after');
  press(flow, doing('goto', { to: 'line-N7' }));
  assert.equal(flow.focus(), 'line-N7');
  // each answer sends its own act, the next thing to check takes the focus, and the last one leaves one quiet line
  flow.answer = (url, { op }) => {
    flow.detail.review.check.findings.find(finding => finding.id === op.id).answered = op.as;
    flow.detail.review.open.findings = flow.detail.review.open.findings.filter(id => id !== op.id);
    return { status: 200, body: {} };
  };
  for (const [selector, next] of [[doing('use-fix', { id: 'F1' }), 'finding-F2'], [doing('use-fix', { id: 'F2' }), 'finding-F3'],
    [doing('keep-line', { id: 'F3' }), 'finding-F4'], [doing('keep-line', { id: 'F4' }), 'checkDone']]) {
    press(flow, selector);
    await settle(20);
    assert.equal(flow.focus(), next);
  }
  assert.deepEqual(sent().map(([, body]) => body.op), [{ op: 'finding', id: 'F1', as: 'used' }, { op: 'finding', id: 'F2', as: 'used' },
    { op: 'finding', id: 'F3', as: 'kept' }, { op: 'finding', id: 'F4', as: 'kept' }]);
  assert.equal(flow.all('.finding').length, 0);
  assert.equal(flow.one('#checkDone').text, 'Checked against your words.');
  assert.doesNotMatch(flow.screen.main.innerHTML, /Please check/);
  D.endAll('test');
});

test('a correction says what it does and where: the title, a heading, a line moved or added; without one the place can be changed by hand', async () => {
  const card = async (finding, more = {}) => {
    const flow = await opened(signable({ can_sign: false, open: { findings: ['F1'] }, check: { state: 'done', compared: false, typed: false, findings: [finding] }, ...more }));
    const drawn = flow.one('#finding-F1');
    return { flow, fix: textsOf([...drawn.all('.fix p'), ...drawn.all('.fix td')]), choices: textsOf(drawn.all('.choices button')), to: drawn.one(doing('goto'))?.attr('data-to') };
  };
  const cases = [
    [findingOf('F1', 'changed', '', 'title', 'n', [], 'replace', 'Endoscopy Report'), ['The title would read:', 'Endoscopy Report'], 'Use the correction', 'docTitle'],
    [findingOf('F1', 'changed', 'T3', 'T3', 'n', [], 'replace', 'Follow-up'), ['The heading would read:', 'Follow-up'], 'Use the correction', 'heading-T3'],
    [findingOf('F1', 'unclear', '', 'title', 'n', [], '', ''), [], 'Change it', 'docTitle'],
    [findingOf('F1', 'unclear', 'T3', 'T3', 'n', [], '', ''), [], 'Change it', 'heading-T3'],
    // of a table's section, a correction is its heading's and a doubt is about its column titles
    [findingOf('F1', 'changed', 'T2', 'T2', 'n', [], 'replace', 'Polyps removed'), ['The heading would read:', 'Polyps removed'], 'Use the correction', 'heading-T2'],
    [findingOf('F1', 'unclear', 'T2', 'T2', 'n', [], '', ''), [], 'Change it', 'columns-T2'],
    [findingOf('F1', 'missing', 'T3', '', 'n', [], 'add', 'Hold aspirin.', { after: 'N6' }),
      ['To add under “Plan”, after “Repeat colonoscopy in three years.”:', 'Hold aspirin.'], 'Use the correction', 'line-N6'],
    [findingOf('F1', 'missing', 'T2', '', 'n', [], 'add', ['Rectum', '4 mm', 'Forceps'], { after: 'N4' }),
      ['To add under “Polyps”, after “Ascending colon, 16 mm, Cold snare”:', 'Rectum', '4 mm', 'Forceps'], 'Use the correction', 'line-N4'],
    [findingOf('F1', 'missing', 'T3', '', 'n', [], 'add', 'Hold aspirin.', { after: 'T3' }),
      ['To add under “Plan”, before “Repeat colonoscopy in three years.”:', 'Hold aspirin.'], 'Use the correction', 'section-T3'],
    [findingOf('F1', 'misplaced', 'T3', 'N2', 'n', [], 'move', ''), ['To move under “Plan”, at the end:', 'No symptoms.'], 'Use the correction', 'line-N2'],
    [findingOf('F1', 'misplaced', 'T1', 'N6', 'n', [], 'move', 'Repeat in three years.', { after: 'N1' }),
      ['To move under “Indication”, after “Average-risk screening.”:', 'Repeat in three years.'], 'Use the correction', 'line-N6'],
    [findingOf('F1', 'misplaced', 'T3', 'N4', 'n', [], 'move', ''), ['To move under “Plan”, at the end of the table:', 'Ascending colon', '16 mm', 'Cold snare'], 'Use the correction', 'line-N4'],
    // nothing it names can be changed by hand: it is kept, and shown where it stands
    [findingOf('F1', 'unclear', 'T1', '', 'n', [], '', ''), [], null, 'section-T1'], [findingOf('F1', 'unclear', '', '', 'n', [], '', ''), [], null, undefined],
  ];
  for (const [finding, fix, first, to] of cases) {
    const name = JSON.stringify(finding);
    const drawn = await card(finding);
    assert.deepEqual([drawn.fix, drawn.choices, drawn.to], [fix, [first, 'Keep it as it is', to && 'Show it'].filter(Boolean), to], name);
    if (to) assert.ok(drawn.flow.one(`#${to}`), `${name}: its place is drawn`);
    if (finding.line) assert.match(drawn.flow.one(`#${to}`).parent.text, /Please check/, `${name}: marked at its place`);
    assert.equal(textsOf(drawn.flow.all('.paper .tag')).filter(words => words === 'Please check').length, finding.line ? 1 : 0, `${name}: and nowhere else`);
    if (first === 'Change it') {
      press(drawn.flow, '#finding-F1 [data-action="edit"]');
      assert.equal(drawn.flow.focus(), 'edit0', `${name}: its editor opens`);
    }
    D.endAll('test');
  }
  // a heading that does not print cannot be changed; its section is shown
  const plain = await card(findingOf('F1', 'unclear', 'T1', 'T1', 'n', [], '', ''), { note: { title: 'Letter', sections: [
    sectionOf('T1', '', 'text', { lines: [lineOf('N1', 'Dear Dr. Rivera,', ['S1'])] })] } });
  assert.deepEqual([plain.choices, plain.to], [['Keep it as it is', 'Show it'], 'section-T1']);
  // a line it goes after is named by its beginning when it is long, and a section without a title is not named
  const detail = letter();
  detail.review.note.sections[0].lines[0].text = 'Thank you for sending this patient, whom I saw today for a screening colonoscopy.';
  detail.review.check.findings = [findingOf('F1', 'missing', 'T1', '', 'n', [], 'add', 'She did well.', { after: 'N1' })];
  const [where] = dom(D.reviewView(detail, SHELL)).all('.fix p').map(each => each.text);
  assert.equal(where, 'To add after “Thank you for sending this patient, whom I saw today for a…”:');
  // the end of such a part, where another follows it, is named by the line that stands last in it
  detail.review.note.sections.push(sectionOf('T2', 'Plan', 'text', { lines: [lineOf('N9', 'See her in a year.', ['S3'])] }));
  detail.review.check.findings[0].after = '';
  assert.equal(dom(D.reviewView(detail, SHELL)).one('.fix p').text, 'To add after “Thank you for sending her.”:');
  // a table's last row too, for a line of text under it
  detail.review.note.sections[0] = sectionOf('T1', '', 'table', { columns: ['Site', 'Size'], rows: [rowOf('N1', ['Cecum', '4 mm'], ['S1']), rowOf('N2', ['Rectum', '6 mm'], ['S1'])] });
  assert.equal(dom(D.reviewView(detail, SHELL)).one('.fix p').text, 'To add after “Rectum, 6 mm”:');
  // the line that moves names no place, not even the end or the beginning it stands at itself
  detail.review.note.sections[0] = sectionOf('T1', '', 'text', { lines: [lineOf('N1', 'The gait is normal.', ['S1']), lineOf('N2', 'It has full range.', ['S1'])] });
  detail.review.check.findings = [findingOf('F1', 'misplaced', 'T1', 'N2', 'n', [], 'move', 'The left knee has full range.')];
  assert.equal(dom(D.reviewView(detail, SHELL)).one('.fix p').text, 'To move after “The gait is normal.”:');
  detail.review.check.findings = [findingOf('F1', 'misplaced', 'T1', 'N1', 'n', [], 'move', 'Her gait is normal.', { after: 'T1' })];
  assert.equal(dom(D.reviewView(detail, SHELL)).one('.fix p').text, 'To move before “It has full range.”:');
  // nor does the only line of a part, whose place under a table would be another
  detail.review.note.sections[0].lines.pop();
  assert.equal(dom(D.reviewView(detail, SHELL)).one('.fix p').text, 'To move at the beginning:');
  // the last part, with a table and what may stand under it: a row's place is one of the table's, a line's is under it, and the
  // beginning of either is named by the line that stands there, for the document's own first line is another
  detail.review.note.sections[0] = sectionOf('T1', '', 'table', { columns: ['Site', 'Size'], rows: [rowOf('N1', ['Cecum', '4 mm'], ['S1']), rowOf('N2', ['Rectum', '6 mm'], ['S1'])] });
  const under = lines => ({ title: 'Letter', sections: [{ ...detail.review.note.sections[0], lines }] });
  for (const [lines, fix, after, words] of [
    [[lineOf('N3', 'Both removed.', ['S1'])], ['Sigmoid', '3 mm'], '', 'at the end of the table'], [[], ['Sigmoid', '3 mm'], 'T1', 'before “Cecum, 4 mm”'],
    [[lineOf('N3', 'Both removed.', ['S1'])], 'No bleeding.', 'T1', 'before “Both removed.”'], [[], 'No bleeding.', 'T1', 'under the table'],
    [[lineOf('N3', 'Both removed.', ['S1'])], 'No bleeding.', '', 'at the end']]) {
    detail.review.note = under(lines);
    detail.review.check.findings = [findingOf('F1', 'missing', 'T1', '', 'n', [], 'add', fix, { after })];
    assert.equal(dom(D.reviewView(detail, SHELL)).one('.fix p').text, `To add ${words}:`);
  }
  D.endAll('test');
});

test('findings made before a correction that could not be checked again say so, beside the notice that the check is missing', async () => {
  const flow = await opened(signable({ can_sign: false, shown_sha256: '', open: { findings: ['F1', 'F2'], check: ['failed'] }, check: { state: 'failed', compared: false, typed: false, findings: [
    findingOf('F1', 'changed', 'T1', 'N1', 'Another word was said.', ['S1'], 'replace', 'Screening.', { earlier: true }),
    findingOf('F2', 'unclear', 'T1', 'N2', 'Was that said?', [], '', '')] } }));
  assert.ok(flow.one('#checkBox'));
  assert.deepEqual(textsOf(flow.all('.finding-note')), ['Another word was said. Found before the last change', 'Was that said?']);
  assert.deepEqual(textsOf(flow.all('#stillOpen li')), ['2 things to check', 'The check against your words']);
  assert.equal(flow.one('#checkDone'), null);
  D.endAll('test');
});

test('a line changed by hand after the check: the page says that the check came before it, and offers another one beside Sign, or why there is none now', async () => {
  const done = (check = {}, more = {}) => ({ ...signable({ check: { state: 'done', compared: false, typed: true, findings: [], ...check }, open: {},
    can_sign: true, shown_sha256: DIGEST }), ...more });
  const said = detail => { const root = dom(D.reviewView(detail, SHELL)); return ['#checkDone', '#changedSince'].map(part => root.one(part) && root.one(part).text); };
  const [before, offer] = ['Checked against your words before you changed it.', 'You changed it after the check.Check again'];
  assert.deepEqual(said(done()), [before, offer]);
  assert.deepEqual(said(done({ typed: false })), ['Checked against your words.', null]);
  assert.deepEqual(said(done({ typed: undefined })), ['Checked against your words.', null], 'a server of the release before says nothing of it');
  // one more was asked for and not made: the check that stands stands on, and the page says why there is no newer one
  const not = (kind, more = {}) => done({}, { failure_kind: kind, processing: { job: { kind: 'check_note', state: 'failed' }, waits: false, responding: true, ...more } });
  const [since, ready] = ['You changed it after the check.', 'The document is ready. Read it, then sign.'];
  assert.deepEqual(said(not('busy')), [before, `${since} It was not checked again. The service was busy.Check again`]);
  assert.deepEqual(said(not('declined')), [before, `${since} It was not checked again.Check again`]);
  assert.deepEqual(said(not('ceiling')), [before, `${since} This dictation has reached its limit, so it cannot be checked for you.`], 'nor can it be');
  assert.deepEqual(said(not('unknown', { waits: true })), [before, `${since} It was not checked again. ${D.WAITS_TEXT}`], 'nothing can be sent while a send waits');
  const quiet = 'It cannot be checked again now: the dictation service does not respond. Open this document again in a few minutes.';
  assert.deepEqual(said(not('busy', { responding: false })), [before, `${since} It was not checked again. The service was busy. ${quiet}`]);
  assert.equal(dom(D.reviewView(not('busy'), SHELL)).one('#signButton').attrs.disabled, undefined, 'and Sign waits for none of it');
  // before it is asked for: offered only where it can be had, and why not where it cannot
  assert.deepEqual(said(done({}, { processing: { max_seconds: 900, tries: 1, waits: true } })), [before, `${since} ${D.WAITS_TEXT}`]);
  assert.deepEqual(said(done({}, { processing: { max_seconds: 900, tries: 1, waits: false, responding: false } })), [before, `${since} ${quiet}`], 'nothing would take it up');
  assert.deepEqual(said(done({ state: 'failed', compared: true })), ['You compared it with your words yourself.', null], 'what the doctor compared is the doctor\'s');
  const asked = done({ findings: [findingOf('F1', 'unclear', 'T1', 'N2', 'Was that said?', [], '', '')] });
  Object.assign(asked.review, { open: { findings: ['F1'] }, can_sign: false });
  assert.deepEqual(said(asked), [null, null], 'first what there is to answer');
  const missing = done();
  Object.assign(missing.review, { open: { fields: ['patient'] }, can_sign: false });
  assert.deepEqual(said(missing), [before, null], 'and what there is to fill in');
  const flow = await opened(done());
  press(flow, '#line-N1');
  type(flow, 'edit0', 'Being typed.');
  press(flow, doing('check-again'));
  assert.deepEqual([flow.said(), sent()], [D.EDIT_OPEN_TEXT, []], 'what is being typed is saved first');
  press(flow, doing('cancel-edit'));
  flow.answer = () => {
    flow.detail = { ...done(), state: 'writing', review: null, processing: { job: { kind: 'check_note', state: 'running' }, waits: false, responding: true } };
    return { status: 200, body: { state: 'writing' } };
  };
  press(flow, doing('check-again'));
  await settle(20);
  assert.deepEqual([sent(), flow.one('#statusWords').text], [[['check-again', { draft: 2 }]], 'Checking it against your words']);
  // not made: the doctor is brought back to where they asked, and is not told that the document is ready
  flow.detail = not('busy');
  timers.advance(5000);
  await settle(20);
  const busy = `${since} It was not checked again. The service was busy.`;
  assert.deepEqual([flow.one('#changedSince p').text, flow.focus()], [busy, 'changedSince']);
  assert.notEqual(flow.status.textContent, ready);
  D.endAll('test');
  // the same where the answer to the press or the first read after it is lost and the check has ended before the next one, a line
  // opened and closed again meanwhile; a check that failed before is no answer to the press
  for (const [lost, first] of [['the answer', done()], ['the read', done()], ['the read', not('busy')]]) {
    const missed = await opened(first);
    const serves = respond;
    respond = (url, init) => (init.method === 'POST' && lost === 'the read' ? serves(url, init) : 'offline');
    press(missed, doing('check-again'));
    await settle(20);
    assert.match(missed.said(), /could not be reached/);
    press(missed, '#line-N1');
    press(missed, doing('cancel-edit'));
    assert.notEqual(missed.focus(), 'changedSince');
    respond = serves;
    missed.detail = not('busy');
    timers.advance(15000);
    await settle(20);
    assert.deepEqual([missed.one('#changedSince p').text, missed.focus()], [busy, 'changedSince'], lost);
    D.endAll('test');
  }
  // opened later it begins at its top, as any document
  const later = await opened(not('busy'));
  assert.deepEqual([later.one('#changedSince p').text, later.screen.state.focused.includes('changedSince'), later.status.textContent],
    [`${since} It was not checked again. The service was busy.`, false, ready]);
  D.endAll('test');
});

test('what was found before the last change goes to the agent that corrects, with one press under the list: not while a send waits, nor for a doubt', async () => {
  const correct = doing('correct');
  const missing = (more = {}) => findingOf('F1', 'missing', 'T3', '', 'It was said and is missing.', ['S3'], '', '', { earlier: true, ...more });
  const doubt = (more = {}) => findingOf('F2', 'unclear', 'T1', 'N2', 'Was that said?', [], '', '', more);
  const drawn = (findings, check = {}, waits = false) => dom(D.reviewView({ ...signable({ can_sign: false, open: { findings: ['F1', 'F2'] },
    check: { state: 'done', compared: false, typed: false, findings, ...check } }), processing: { max_seconds: 900, tries: 1, waits } }, SHELL));
  const all = [missing(), doubt()];
  assert.match(drawn(all).one('.check-list').text, /Something here was found before the last change\. Have it corrected$/);
  for (const [name, root] of [['as the check found it', drawn([missing({ earlier: false }), doubt()])], ['a send waits', drawn(all, {}, true)],
    ['no check was made', drawn(all, { state: 'failed' })], ['compared by hand', drawn(all, { state: 'failed', compared: true })],
    ['answered', drawn([missing({ answered: 'kept' }), doubt()])], ['only the doctor can settle it', drawn([doubt({ earlier: true })])]]) {
    assert.equal(root.one(correct), null, name);
    assert.doesNotMatch(root.text, /Something here was found/, name);
  }
  const flow = await opened(signable({ can_sign: false, open: { findings: ['F1'] }, check: { state: 'done', compared: false, typed: false, findings: [missing()] } }));
  assert.equal(flow.one('.fix'), null, 'it is told in its own words, without a correction');
  assert.deepEqual(textsOf(flow.all('.choices button')), ['Keep it as it is', 'Show it']);
  press(flow, '#line-N1');
  type(flow, 'edit0', 'Being typed.');
  press(flow, correct);
  assert.deepEqual([flow.said(), sent()], [D.EDIT_OPEN_TEXT, []], 'what is being typed is saved first');
  press(flow, doing('cancel-edit'));
  type(flow, 'askText', 'Move the plan up');
  flow.answer = () => {
    flow.detail.review.changed = { asked: D.CORRECT_TEXT, title: false, lines: ['N6'], gone: [], moved: false };
    return { status: 200, body: { state: 'writing' } };
  };
  press(flow, correct);
  await settle(20);
  assert.deepEqual(sent(), [['note', { draft: 2, revision: 5, op: { op: 'ask', text: 'Correct what the check found.' } }]]);
  assert.match(flow.one('#line-N6').text, /Changed/);
  assert.equal(flow.one('#askText').text, 'Move the plan up', 'another change, typed and not sent, stays in its box');
  D.endAll('test');
});

test('a check or a change that was not made says why, where that helps, and the one that reached the limit is not offered again', async () => {
  const drawn = (kind, step, review, waits = false) => dom(D.reviewView({ ...signable(review), failure_kind: kind,
    processing: { job: { kind: step, state: 'failed' }, waits, responding: true } }, SHELL));
  const unchecked = { can_sign: false, open: { check: ['failed'] }, check: { state: 'failed', compared: false, typed: false, findings: [] } };
  const earlier = { can_sign: false, open: { findings: ['F1'] }, asked: D.CORRECT_TEXT, check: { state: 'done', compared: false,
    findings: [findingOf('F1', 'missing', 'T3', '', 'It was said and is missing.', ['S3'], '', '', { earlier: true })] } };
  const names = ['Check again', 'Ask for it again', 'Have it corrected', 'Make the change', 'Write it as another kind', 'Write it again'];
  const offered = root => names.filter(name => textsOf(root.all('button')).includes(name));
  for (const [kind, why, again, noChange = why] of [['busy', 'The service was busy.', true], ['hold', 'This is paused on this installation.', true],
    ['unavailable', 'This is not available right now.', true], ['declined', '', true],
    ['ceiling', 'This dictation has reached its limit, so it cannot be checked for you.', false,
      'This dictation has reached its limit, so changes can no longer be made for you. You can change the document yourself.']]) {
    const check = drawn(kind, 'check_note', unchecked);
    assert.equal(check.one('#checkBox p').text, ['The check of this document against your words was not made.', why,
      again ? 'Have it checked again, or compare it with your words yourself.' : 'Compare it with your words yourself.'].filter(Boolean).join(' '));
    assert.deepEqual(textsOf(check.all('#checkBox button')), [...(again ? ['Check again'] : []), 'I compared it myself']);
    const change = drawn(kind, 'fix_note', earlier);
    assert.deepEqual(textsOf(change.all('.notice p')), [`The change you asked for could not be made: ${D.CORRECT_TEXT}`, ...(noChange ? [noChange] : [])]);
    // the limit is judged for each step: the other ones are offered, and each judges it for itself
    assert.deepEqual(offered(check), names.filter(name => (again || name !== 'Check again') && !['Ask for it again', 'Have it corrected'].includes(name)), kind);
    assert.deepEqual(offered(change), names.filter(name => name !== 'Check again' && (again || name.startsWith('Write'))), kind);
    assert.deepEqual(offered(drawn(kind, 'fix_note', unchecked)).includes('Check again'), true, 'a change that did not fit says nothing of a check');
    for (const root of [check, change]) assert.doesNotMatch(root.text, /could not be written again/, 'the document was not to be written anew');
    // the reason belongs to the step it stopped: a change that failed says nothing of the check, nor the other way round
    assert.deepEqual([...textsOf(drawn(kind, 'fix_note', unchecked).all('#checkBox p')), ...textsOf(drawn(kind, 'check_note', earlier).all('.notice p'))]
      .filter(each => why && (each.includes(why) || each.includes(noChange) || each.includes('its limit'))), []);
  }
  // nobody asked for the agents' own correction, so no notice speaks of it: the box for a change says why it has no button
  const own = drawn('ceiling', 'fix_note', { ...earlier, asked: '' });
  assert.deepEqual([textsOf(own.all('.ask p')), textsOf(own.all('.ask button')), own.all('.notice').length],
    [['This dictation has reached its limit, so changes can no longer be made for you. You can change the document yourself.'], [], 0]);
  assert.deepEqual([textsOf(drawn('ceiling', 'fix_note', earlier).all('.ask p')), textsOf(drawn('busy', 'fix_note', { ...earlier, asked: '' }).all('.ask p'))], [[], []]);
  assert.deepEqual(textsOf(drawn('', 'fix_note', earlier).all('.notice p')).length, 1, 'no reason once the doctor went on');
  assert.equal(drawn('busy', 'fix_note', earlier, true).one(doing('goto', { to: 'askText' })), null, 'nor while a send waits');
  D.endAll('test');
});

test('a document that reached the limit when it was asked for anew is not offered to be written again, only by hand', async () => {
  const done = { check: { state: 'done', compared: false, typed: false, findings: [] }, open: {}, can_sign: true, shown_sha256: DIGEST };
  for (const [failure_kind, offered, said] of [['busy', ['Write it as another kind', 'Write it again'],
      'You can also write it yourself: the words you confirmed become the document, and you go on from there.'],
    ['ceiling', ['Write it again'], 'This dictation has reached its limit, so it cannot be written again for you. You can write it yourself.']]) {
    const flow = await opened({ ...signable(done), failure_kind, processing: { job: { kind: 'write_note', state: 'failed' }, waits: false, responding: true } });
    assert.match(flow.one('.notice').text, /It could not be written again\..*This is the document you had\./);
    assert.deepEqual(textsOf(flow.all('button')).filter(words => words.startsWith('Write it')), offered);
    press(flow, '#rewrite-again');
    assert.equal(flow.all('.panel p').at(-1).text, said);
    assert.deepEqual(textsOf(flow.all('.panel button')), [...(failure_kind === 'busy' ? ['Write it'] : []), 'Write it yourself', 'Keep this one']);
    assert.ok(textsOf(flow.all('button')).includes('Make the change'), 'a change is another step, and judged by itself');
    D.endAll('test');
  }
});

test('a change sent whose answer was lost leaves its box once a document was made with it, and only then', async () => {
  const words = 'Take the omeprazole line out';
  const made = { asked: words, title: false, lines: ['N6'], gone: [], moved: false };
  const checked = { check: { state: 'done', compared: false, typed: false, findings: [] }, open: {}, can_sign: true, shown_sha256: DIGEST };
  // one that came back is sent again, and one that was made is asked for once more
  for (const before of [{ asked: words, changed: null }, { asked: '', changed: made }]) {
    for (const reads of ['while it is made', 'once it was made', 'though it never arrived']) {
      const flow = await opened(signable({ ...checked, ...before }));
      type(flow, 'askText', words);
      const review = flow.detail.review;
      const finish = () => { flow.detail.state = 'review'; Object.assign(review, { asked: '', changed: made, draft: review.draft + 1 }); };
      flow.answer = () => {
        if (reads === 'while it is made') { flow.detail.state = 'writing'; review.asked = words; }
        if (reads === 'once it was made') finish();
        return 'offline';
      };
      press(flow, doing('ask'));
      await settle(30);
      if (reads === 'while it is made') {
        finish();
        timers.advance(12000);
        await settle(30);
      }
      const name = `${before.asked ? 'sent again' : 'asked for once more'}, read ${reads}`;
      const left = reads === 'though it never arrived';
      // one that came back is kept by the server, so leaving the page loses nothing of it
      assert.deepEqual([flow.one('#askText').text, asksToStay()], [left ? words : '', left && !before.asked], name);
      press(flow, '#signButton');
      assert.deepEqual([flow.signDialog.open, flow.said()], left ? [false, D.ASK_OPEN_TEXT] : [true, ''], name);
      assert.equal(sent().length, 1, name);
      D.endAll('test');
    }
  }
});

test('a change that came back leaves its box once it is made after all, from another window or by a request that came late', async () => {
  const words = 'Take the omeprazole line out';
  for (const late of [false, true]) {
    const flow = await opened(signable({ asked: words, changed: null, check: { state: 'done', compared: false, typed: false, findings: [] }, open: {}, can_sign: true, shown_sha256: DIGEST }));
    const { review } = flow.detail;
    if (late) {  // sent again: the connection drops, and the dictation is read before that request arrives
      flow.answer = () => 'offline';
      press(flow, doing('ask'));
      await settle(30);
    }
    flow.answer = () => {
      if (!late) {
        Object.assign(review, { asked: '', revision: review.revision + 1 });  // the line is changed, and the change let go of
        return { status: 200, body: {} };
      }
      flow.detail.state = 'writing';  // it arrives just before this Save
      review.asked = words;
      return { status: 409, body: { error: 'The document is being written.' } };
    };
    press(flow, doing('edit', { what: 'line', id: 'N4' }));
    type(flow, 'edit0', 'Other words');
    press(flow, doing('save-edit'));
    await settle(30);
    if (!late) assert.equal(flow.one('#askText').text, words, 'not made yet: it stays');
    flow.detail.state = 'review';
    Object.assign(review, { asked: '', changed: { asked: words, title: false, lines: [], gone: ['Omeprazole 20 mg daily'], moved: false }, draft: review.draft + 1, revision: 0 });
    await at(`#d/${DICTATION_ID}`);
    if (D.page.editing) press(flow, doing('cancel-edit'));
    press(flow, '#signButton');
    assert.deepEqual([flow.one('#askText').text, flow.signDialog.open], ['', true], late ? 'a request that came late' : 'another window');
    D.endAll('test');
  }
});

test('a change that came back stays in its box when the edit that lets go of it arrives after the dictation was read', async () => {
  const words = 'Take the omeprazole line out';
  const flow = await opened(signable({ asked: words, changed: null, check: { state: 'done', compared: false, typed: false, findings: [] }, open: {}, can_sign: true, shown_sha256: DIGEST }));
  flow.answer = () => 'offline';
  press(flow, doing('edit', { what: 'line', id: 'N4' }));
  type(flow, 'edit0', 'Other words');
  press(flow, doing('save-edit'));
  await settle(30);
  Object.assign(flow.detail.review, { asked: '', revision: flow.detail.review.revision + 1 });  // it arrives now
  await at(`#d/${DICTATION_ID}`);
  if (D.page.editing) press(flow, doing('cancel-edit'));
  press(flow, '#signButton');
  assert.deepEqual([flow.one('#askText').text, flow.signDialog.open, flow.said('noteError')], [words, false, D.ASK_OPEN_TEXT]);
  D.endAll('test');
});

test('a change asked for that could not be made stays in its box whatever the doctor does next, and Sign waits for it', async () => {
  const asked = 'Take the omeprazole line out';
  const failed = signable({ asked, check: { state: 'done', compared: false, typed: false, findings: [findingOf('F1', 'unclear', 'N4', '', 'Which dose?', ['S3'], '', '')] } });
  const acts = [['finding', flow => press(flow, doing('keep-line'))], ['line', flow => {
    press(flow, doing('edit', { what: 'line', id: 'N4' }));
    type(flow, 'edit0', 'Other words');
    press(flow, doing('save-edit'));
  }], ['write-again', flow => { press(flow, '#rewrite-again'); press(flow, doing('write-as')); }],
  ['ask', flow => press(flow, doing('ask')), true]];
  for (const [act, make, resent = false] of acts) {
    for (const outdated of [false, true]) {
      const flow = await opened(structuredClone(failed));
      press(flow, '#signButton');
      assert.deepEqual([flow.signDialog.open, flow.said('noteError')], [false, D.ASK_OPEN_TEXT], 'one that came back is not signed over');
      flow.answer = () => {
        // taken: the server lets go of it (an edit) or makes it anew (sent again); refused: the document was changed in another window
        Object.assign(flow.detail.review, { asked: '', changed: resent && !outdated ? { asked, title: false, lines: ['N4'], gone: [], moved: false } : null,
          check: { state: 'done', compared: false, typed: false, findings: [] }, open: {}, can_sign: true, shown_sha256: DIGEST });
        return outdated ? { status: 409, body: { error: 'The document changed.', error_code: 'changed' } } : { status: 200, body: {} };
      };
      make(flow);
      await settle(20);
      assert.equal(sent().length, 1, act);
      if (D.page.editing) press(flow, doing('cancel-edit'));  // an edit that was refused stays open
      const left = resent && !outdated ? '' : asked;
      assert.equal(flow.one('#askText').text, left, `${act}, ${outdated}`);
      press(flow, '#signButton');
      assert.deepEqual([flow.signDialog.open, flow.said('noteError')], left ? [false, D.ASK_OPEN_TEXT] : [true, ''], act);
      if (left) {
        type(flow, 'askText', '');
        press(flow, '#signButton');
        assert.equal(flow.signDialog.open, true, 'emptied, it is let go of');
      }
      D.endAll('test');
    }
  }
});

test('a change asked for that could not be made stays in its box when what was found goes to be corrected', async () => {
  const found = { can_sign: false, open: { findings: ['F1'] }, check: { state: 'done', compared: false,
    findings: [findingOf('F1', 'missing', 'T3', '', 'It was said and is missing.', ['S3'], '', '', { earlier: true })] } };
  for (const [asked, typed, left] of [['Make the medicines a table', undefined, 'Make the medicines a table'], [D.CORRECT_TEXT, undefined, ''],
    ['Make the medicines a table', 'Make the medicines a list', 'Make the medicines a list'], ['', undefined, '']]) {
    const flow = await opened(signable({ ...found, asked }));
    if (typed !== undefined) type(flow, 'askText', typed);
    flow.answer = () => {
      Object.assign(flow.detail.review, { asked: '', changed: { asked: D.CORRECT_TEXT, title: false, lines: ['N6'], gone: [], moved: false },
        check: { state: 'done', compared: false, typed: false, findings: [] }, open: {}, can_sign: true, shown_sha256: DIGEST });
      return { status: 200, body: { state: 'writing' } };
    };
    press(flow, doing('correct'));
    await settle(20);
    assert.deepEqual(sent().map(([, body]) => body.op), [{ op: 'ask', text: D.CORRECT_TEXT }]);
    assert.equal(flow.one('#askText').text, left);
    press(flow, '#signButton');
    assert.equal(flow.said(), left ? D.ASK_OPEN_TEXT : '', 'and Sign waits for it as for any words not sent');
    D.endAll('test');
  }
});

test('a document that could not be written again stands as it was, and why no new one came is said over it', async () => {
  const flow = await opened({ ...signable(), failure_kind: 'busy', processing: { job: { kind: 'write_note', state: 'failed' }, responding: true } });
  const words = 'It could not be written again. Writing the document is busy. Try again in a few minutes. This is the document you had.';
  assert.equal(flow.one('.notice').text, words);
  assert.equal(flow.status.textContent, words, 'and it is said to a screen reader');
  assert.equal(flow.one('#docTitle').text, 'Colonoscopy Report');
  assert.equal(flow.one('#signButton').attr('disabled'), null, 'it can still be signed');
  flow.answer = () => {
    flow.detail.failure_kind = '';
    return { status: 200, body: {} };
  };
  press(flow, '#line-N1');
  type(flow, 'edit0', 'Screening.');
  press(flow, doing('save-edit'));
  await settle(20);
  assert.equal(flow.one('.notice'), null, 'gone with his next act');
  D.endAll('test');
});

test('every act on the document sends exactly the keys the server takes, with the drawing it was made on, and the document is read again', async () => {
  const cases = [
    ['the title', ['#docTitle'], ['Colonoscopy'], { op: 'title', text: 'Colonoscopy' }],
    ['a heading', ['#heading-T3'], ['Follow-up'], { op: 'heading', section: 'T3', text: 'Follow-up' }],
    ['a line', ['#line-N1'], ['Screening, average risk.'], { op: 'line', id: 'N1', text: 'Screening, average risk.' }],
    ['a line, from what was found there', [doing('edit', { finding: 'F4' })], ['Repeat in five years.'],
      { op: 'line', id: 'N6', text: 'Repeat in five years.', finding: 'F4' }],
    ["a table's column titles", ['#columns-T2'], ['Place', 'Size', 'Taken with'], { op: 'columns', section: 'T2', cells: ['Place', 'Size', 'Taken with'] }],
    ['a table row', ['#line-N4'], ['Ascending colon', '6 mm', ''], { op: 'line', id: 'N4', cells: ['Ascending colon', '6 mm', ''] }],
    ['a line after another', ['#line-N6', doing('edit', { what: 'add', id: 'N6' })], ['Hold aspirin.'], { op: 'add', section: 'T3', text: 'Hold aspirin.', after: 'N6' }],
    ['a first or last row', ['#add-T2'], ['Sigmoid colon', '4 mm', 'Forceps'], { op: 'add', section: 'T2', cells: ['Sigmoid colon', '4 mm', 'Forceps'] }],
    ['a heading above a line', ['#line-N2', doing('edit', { what: 'part', id: 'N2' })], ['History'], { op: 'part', id: 'N2', text: 'History' }],
    ['a row after another', ['#line-N4', doing('edit', { what: 'add', id: 'N4' })], ['Rectum', '', ''],
      { op: 'add', section: 'T2', cells: ['Rectum', '', ''], after: 'N4' }],
    ['a date', ['#field-date_of_birth'], ['1970-01-31'], { op: 'field', field: 'date_of_birth', value: '1970-01-31' }],
    ['the insurance', ['#field-insurance'], ['medicare'], { op: 'field', field: 'insurance', value: 'medicare' }],
    ['a line taken out', ['#line-N2', doing('remove-line')], null, { op: 'remove', id: 'N2' }],
    ['a value heard', [doing('use-heard', { field: 'referring_clinician' })], null, { op: 'field', field: 'referring_clinician', value: 'Dr Rivera' }],
    ['a date heard, as it is kept', [doing('use-heard', { field: 'date_of_birth' })], null, { op: 'field', field: 'date_of_birth', value: '1970-01-31' }],
    ['a correction used', [doing('use-fix', { id: 'F1' })], null, { op: 'finding', id: 'F1', as: 'used' }],
    ['a line kept', [doing('keep-line', { id: 'F2' })], null, { op: 'finding', id: 'F2', as: 'kept' }],
  ];
  for (const [name, selectors, words, op] of cases) {
    const flow = await opened();
    for (const selector of selectors) press(flow, selector);
    if (words) {
      assert.equal(flow.all('[data-edit]').length, words.length, `${name}: one box each`);
      assert.ok(flow.all('[data-edit]').every(box => flow.one(`label[for="${box.attr('id')}"]`)?.text), `${name}: each box has its label`);
      const most = op.op === 'columns' ? 80 : op.cells ? 400 : { title: 120, heading: 160, part: 160, line: 2000, add: 2000 }[op.op];
      if (most) assert.ok(flow.all('[data-edit]').every(box => box.attr('maxlength') === String(most)), `${name}: no longer than the server takes`);
      words.forEach((each, index) => type(flow, `edit${index}`, each));
      press(flow, doing('save-edit'));
    }
    await settle(20);
    assert.deepEqual(sent(), [['note', { draft: 2, revision: 5, op }]], name);
    assert.deepEqual(bodyProblems('note', sent()[0][1]), []);
    assert.equal(reads(), 2, `${name}: the document is read again, never changed on the page`);
    assert.equal(flow.all('[data-edit]').length, 0, `${name}: its editor is closed`);
    D.endAll('test');
  }
  // the box of a row's cell he clicked takes the focus; what was said for the line stands beside its editor
  const flow = await opened();
  press(flow, '#line-N4 [data-cell="1"]');
  assert.equal(flow.focus(), 'edit1');
  assert.deepEqual(flow.all('.editor label').map(label => label.text), ['Location', 'Size', 'Removal']);
  assert.equal(flow.one('.editor q').text, 'Six millimeter polyp in the ascending colon, cold snare.');
  // nothing changed: Save sends nothing and closes; so does Cancel, whatever was typed
  press(flow, doing('save-edit'));
  assert.equal(flow.one('.editor'), null);
  press(flow, '#line-N1');
  type(flow, 'edit0', 'Never mind.');
  press(flow, doing('cancel-edit'));
  assert.deepEqual([flow.one('.editor'), sent().length, flow.focus()], [null, 0, 'line-N1']);
  assert.match(flow.one('#line-N1').text, /^Average-risk screening\./);
  // a table's titles are changed as its rows are: in their place, one box each, the one he clicked first
  press(flow, '#columns-T2 [data-cell="2"]');
  assert.deepEqual([flow.one('#columns-T2'), flow.focus(), flow.one('#edit2').attr('value')], [null, 'edit2', 'Removal']);
  assert.deepEqual(textsOf(flow.all('.editor button')), ['Save', 'Cancel'], 'the titles are never deleted');
  press(flow, doing('cancel-edit'));
  assert.equal(flow.focus(), 'columns-T2');
  D.endAll('test');
});

test('a change asked for goes in his own words; what came of it is marked and what went is listed; one not made comes back to be sent again', async () => {
  const flow = await opened(signable());
  press(flow, doing('ask'));
  assert.deepEqual([flow.said(), sent()], [D.ASK_EMPTY_TEXT, []]);
  type(flow, 'askText', '  Move the plan to the top  ');
  flow.answer = () => {
    flow.detail.review.asked = '';
    flow.detail.review.changed = { asked: 'Move the plan to the top', title: true, lines: ['N1', 'N4'], gone: ['A line that went.'], moved: false };
    return { status: 200, body: { state: 'writing' } };
  };
  press(flow, doing('ask'));
  await settle(20);
  assert.deepEqual(sent(), [['note', { draft: 2, revision: 5, op: { op: 'ask', text: 'Move the plan to the top' } }]]);
  assert.deepEqual(flow.all('.notice.info q').map(each => each.text), ['Move the plan to the top']);
  assert.deepEqual(flow.all('.notice.info li').map(each => each.text), ['A line that went.']);
  assert.match(flow.one('#line-N1').text, /Changed/);
  assert.match(flow.one('#line-N4').text, /Changed/);
  assert.doesNotMatch(flow.one('#line-N2').text, /Changed/);
  assert.equal(textsOf(flow.all('.paper h2'))[0], 'Colonoscopy Report Changed');
  assert.match(flow.one('.notice.info').text, /What changed is marked “Changed” below\./);
  // the title alone, the order alone, and nothing at all
  for (const [changed, words] of [[{ title: true, lines: [], gone: [], moved: false }, 'What changed is marked “Changed” below.'],
    [{ title: false, lines: [], gone: [], moved: true }, 'The lines are the same. They are laid out differently.'],
    [{ title: false, lines: [], gone: [], moved: false }, 'Nothing in the document changed.']]) {
    const root = dom(D.reviewView(signable({ changed: { asked: 'Another title', ...changed } }), SHELL));
    assert.equal(root.all('.notice.info p').at(-1).text, words);
    assert.equal(/Changed/.test(root.one('.paper h2').text), changed.title);
  }
  assert.equal(flow.one('#askText').text, '', 'the box is empty again');
  Object.assign(flow.detail.review, { asked: 'Make the medicines a table', changed: null });
  await D.openDictation(DICTATION_ID);
  assert.match(flow.one('.notice').text, /The change you asked for could not be made: Make the medicines a table/);
  assert.equal(flow.one('#askText').text, 'Make the medicines a table', 'ready to be sent again');
  D.endAll('test');
});

test('a document not checked against his words says so and offers both ways on', async () => {
  const flow = await opened(signable({ can_sign: false, shown_sha256: '', open: { check: ['failed'] }, check: { state: 'failed', compared: false, typed: false, findings: [] } }));
  assert.match(flow.one('#checkBox').text, /Not checked against your words/);
  assert.deepEqual(textsOf(flow.all('#checkBox button')), ['Check again', 'I compared it myself']);
  press(flow, doing('check-again'));
  await settle(20);
  flow.answer = () => {
    Object.assign(flow.detail.review, { check: { state: 'failed', compared: true, typed: false, findings: [] }, open: {}, can_sign: true, shown_sha256: DIGEST });
    return { status: 200, body: {} };
  };
  press(flow, doing('compared'));
  await settle(20);
  assert.deepEqual(sent(), [['check-again', { draft: 2 }], ['note', { draft: 2, revision: 5, op: { op: 'compared' } }]]);
  assert.deepEqual(bodyProblems('check_again', sent()[0][1]), []);
  assert.equal(flow.one('#checkBox'), null);
  assert.equal(flow.one('#checkDone').text, 'You compared it with your words yourself.');
  assert.equal(flow.focus(), 'checkDone');
  D.endAll('test');
});

test('a document is written anew as another kind or the one it is, after a warning that his changes are lost, and a kind the library lacks stays its own', async () => {
  const own = { ...COLONOSCOPY, id: 'other.document', name: 'Document', sure: false };
  const flow = await opened(signable({ type: own }));
  assert.match(flow.one('.notice').text, /We were not sure what kind of document this is\. It was written as: Document\./);
  press(flow, '#rewrite-other');
  assert.equal(flow.focus(), 'newType');
  assert.match(flow.one('.panel').text, /The changes you made to this one are lost\./);
  press(flow, doing('write-as'));
  await settle();
  assert.deepEqual([flow.said(), sent()], [D.PICK_FIRST_TEXT, []]);
  press(flow, doing('rewrite', { as: '' }));
  assert.deepEqual([flow.one('.panel'), flow.focus()], [null, 'rewrite-other']);
  press(flow, '#rewrite-again');
  assert.deepEqual(optionsOf(flow.one('#newType')).filter(([, , chosen]) => chosen), [['other.document', 'Document', true]], 'the kind it is, chosen');
  press(flow, doing('write-as'));
  await settle(20);
  assert.equal(flow.one('.panel'), null);
  press(flow, '#rewrite-other');
  type(flow, 'newType', 'gi.egd');
  press(flow, doing('write-as'));
  await settle(20);
  assert.deepEqual(sent(), [['write-again', { template: 'other.document', draft: 2, revision: 5 }], ['write-again', { template: 'gi.egd', draft: 2, revision: 5 }]]);
  assert.deepEqual(bodyProblems('write_again', sent()[0][1]), []);
  // heard for certain: said quietly, with the same way to another kind; chosen by hand: nothing to say
  assert.match(dom(D.reviewView(signable(), SHELL)).one('.kind').text, /Heard from your dictation\. ?Write it as another kind/);
  assert.equal(dom(D.reviewView(signable({ type: { ...COLONOSCOPY, auto: false } }), SHELL)).one('.kind').text, 'Write it as another kind');
  D.endAll('test');
});

test('a section without a title prints without one: no heading, nothing to change it with, a name for a screen reader, its lines like any other', async () => {
  const flow = await opened(letter());
  assert.equal(flow.all('.paper h3').length, 0);
  assert.equal(flow.all('[data-what="heading"]').length, 0);
  assert.equal(flow.one('#section-T1').attr('aria-label'), 'Letter text');
  assert.deepEqual(textsOf(flow.all('#section-T1 .paragraph')), ['Dear Dr. Rivera,', 'Thank you for sending her.']);
  press(flow, '#line-N1');
  press(flow, doing('edit', { what: 'add', id: 'N1' }));
  type(flow, 'edit0', 'Re: her visit.');
  press(flow, doing('save-edit'));
  await settle(20);
  assert.deepEqual(sent()[0][1].op, { op: 'add', section: 'T1', text: 'Re: her visit.', after: 'N1' });
  // another kind's text without a title is named for what it is, and a missing line is added without naming a heading
  flow.detail.review.type = COLONOSCOPY;
  flow.detail.review.check.findings = [findingOf('F9', 'missing', 'T1', '', 'Not in the document.', [], 'add', 'She did well.')];
  await D.openDictation(DICTATION_ID);
  assert.equal(flow.one('#section-T1').attr('aria-label'), 'Text');
  assert.equal(flow.one('.finding .fix p').text, 'To add at the end:');
  D.endAll('test');
});

test('what still keeps the document from being signed is listed, and each item leads to its place on the screen', async () => {
  const flow = await opened(signable({ can_sign: false, shown_sha256: '', open: { fields: ['date_of_birth'], findings: ['F1', 'F2'], check: ['failed'], name: ['unset'],
    problems: [{ code: 'character', part: 'line', section: 'T1', line: 'N1', what: 'GRINNING FACE' },
      { code: 'too_wide', part: 'line', section: 'T2', line: 'N4', what: 'Pneumonoultramicroscopic' }] },
  check: { state: '', compared: false, typed: false, findings: needsYou().review.check.findings } }));
  assert.notEqual(flow.one('#signButton').attr('disabled'), null);
  assert.deepEqual(textsOf(flow.all('#stillOpen li')), ['Date of birth', '2 things to check', 'The check against your words',
    '2 places cannot be printed', 'Your name as it prints']);
  for (const link of flow.all(doing('goto'))) assert.ok(flow.one(`#${link.attr('data-to')}`), `drawn: ${link.attr('data-to')}`);
  assert.match(flow.one('#line-N1').text, /This character cannot be printed: grinning face/);
  assert.match(flow.one('#line-N4').text, /This word is too long for its column: Pneumonoultramicroscopic/);
  // the name to print is set right here, and what then stands in the way is read again
  type(flow, 'printName', ' Dr  New Name ');
  flow.answer = () => {
    Object.assign(flow.detail.review, { open: {}, can_sign: true, shown_sha256: DIGEST, print_name: 'Dr New Name' });
    return { status: 200, body: {} };
  };
  press(flow, doing('save-name'));
  await settle(20);
  assert.deepEqual(sent(), [['dictation-print-name', { name: 'Dr New Name' }]]);
  assert.equal(flow.one('#stillOpen'), null);
  assert.equal(flow.one('#signButton').attr('disabled'), null);
  // a document nothing is written in: the way on is to write it again
  assert.deepEqual(D.openItems({ open: { empty: ['empty'] } }), [['The document is empty', 'rewrite-again']]);
  D.endAll('test');
  // what cannot be printed is named by the part it is in, says why at its place, and its link opens that part's editor
  for (const [part, section, line, to, words, boxes] of [
    ['title', '', '', 'docTitle', 'The title cannot be printed', ['Colonoscopy Report']],
    ['heading', 'T2', '', 'heading-T2', 'A heading cannot be printed', ['Polyps']],
    ['columns', 'T2', '', 'columns-T2', 'A column title cannot be printed', ['Location', 'Size', 'Removal']],
    ['line', 'T2', 'N4', 'line-N4', 'A line cannot be printed', ['Ascending colon', '16 mm', 'Cold snare']],
  ]) {
    const one = await opened(signable({ can_sign: false, shown_sha256: '', open: { problems: [{ code: 'character', part, section, line, what: 'GRINNING FACE' }] } }));
    const said = one.all('.paper .tag').filter(tag => tag.text === 'This character cannot be printed: grinning face');
    assert.equal(said.length, 1, part);
    assert.ok(one.one(`#${to}`).parent.all('.tag').includes(said[0]), `${part}: said at its place`);
    assert.deepEqual(textsOf(one.all('#stillOpen li')), [words]);
    press(one, '#stillOpen button');
    assert.deepEqual([one.focus(), one.all('[data-edit]').map(box => box.attr('value') ?? box.text)], ['edit0', boxes]);
    D.endAll('test');
  }
});

test('a refused act is said in the server\'s own words, and the document is drawn as it now stands', async () => {
  for (const refusal of ['draft', 'changed', 'gone', 'state']) {
    const flow = await opened();
    flow.answer = () => {
      flow.detail.review.note.title = 'Changed in another window';
      flow.detail.review.revision += 1;
      return { status: 409, body: { error: `Refused: ${refusal}.`, error_code: 'conflict', details: { refusal } } };
    };
    press(flow, doing('keep-line', { id: 'F1' }));
    await settle(20);
    assert.deepEqual([flow.said(), flow.one('#docTitle').text, reads()], [`Refused: ${refusal}.`, 'Changed in another window', 2]);
    // his next act takes the sentence away
    press(flow, '#line-N1');
    assert.equal(flow.said(), '');
    D.endAll('test');
  }
});

test('an open editor keeps what is typed in it through every drawing, and when its place is gone what was typed is said', async () => {
  const flow = await opened();
  press(flow, '#line-N1');
  type(flow, 'edit0', 'Half a sentence');
  const drawn = flow.screen.main.innerHTML;
  flow.detail.review.note.sections[0].lines[0].text = 'Changed in another window.';
  await D.openDictation(DICTATION_ID, { poll: true });
  await settle();
  assert.equal(flow.screen.main.innerHTML, drawn, 'a read nobody asked for does not touch it');
  press(flow, doing('keep-line', { id: 'F1' }));  // an act of his draws the document again
  await settle(20);
  assert.equal(flow.one('#edit0').text, 'Half a sentence');
  assert.match(flow.one('.editor').text, /It now reads: Changed in another window\./);
  // it is not left behind by the acts that would lose it, and the page asks before it is closed
  for (const selector of [doing('ask'), doing('list'), '#line-N2', doing('use-fix', { id: 'F2' })]) {
    press(flow, selector);
    assert.deepEqual([flow.said(), flow.focus()], [D.EDIT_OPEN_TEXT, 'edit0'], selector);
  }
  assert.equal(D.onBeforeUnload({ preventDefault() {} }), '');
  assert.equal(sent().length, 1);
  flow.detail.review.note.sections[0].lines.shift();
  press(flow, doing('keep-line', { id: 'F2' }));
  await settle(20);
  assert.equal(flow.one('.editor'), null);
  assert.ok(flow.said().includes(`${D.EDIT_LOST_TEXT} “Half a sentence”`), flow.said());
  assert.equal(D.onBeforeUnload({ preventDefault() {} }), undefined);
  D.endAll('test');
});

test('a Save that is refused keeps the editor and the words in it; a date typed only in part is not sent', async () => {
  const flow = await opened();
  flow.answer = () => ({ status: 503, body: { error: 'Try again in a moment.' } });
  press(flow, '#line-N1');
  type(flow, 'edit0', 'Screening colonoscopy.');
  press(flow, doing('save-edit'));
  await settle();
  assert.deepEqual([flow.said(), flow.one('#edit0').text], ['Try again in a moment.', 'Screening colonoscopy.']);
  // taken this time, but the read after it fails: the page reads again by itself, and the editor closes over the change
  flow.answer = () => {
    flow.detail.review.note.sections[0].lines[0].text = 'Screening colonoscopy.';
    return { status: 200, body: {} };
  };
  const serve = respond;
  let reading = false;
  respond = (url, init) => (!reading && init.method !== 'POST' && url.endsWith(DICTATION_ID) ? 'offline' : serve(url, init));
  press(flow, doing('save-edit'));
  await settle(20);
  assert.ok(flow.one('.editor') && flow.said(), 'the read that failed is said');
  assert.notEqual(flow.one('#edit0').attr('readonly'), null, 'nothing more is typed into a change that was taken');
  const tried = reads();
  press(flow, doing('save-edit'));  // whatever he presses next, the document is read first
  await settle(20);
  assert.deepEqual([reads(), sent().length], [tried + 1, 2], 'and nothing is sent twice');
  assert.ok(flow.one('.editor') && flow.said());
  reading = true;
  timers.advance(12000);
  await settle(20);
  assert.deepEqual([flow.one('.editor'), textsOf([flow.one('#line-N1')])[0]], [null, 'Screening colonoscopy.']);
  press(flow, '#field-date_of_birth');
  const inner = flow.screen.doc.querySelector;
  flow.screen.doc.querySelector = selector => (selector === '#edit0' ? { validity: { badInput: true }, focus() {} } : inner(selector));
  press(flow, doing('save-edit'));
  assert.deepEqual([flow.said(), sent().length], [D.DATE_PART_TEXT, 2]);
  assert.ok(flow.one('.editor'), 'still open');
  D.endAll('test');
  // column titles refused: said in the server's words, and what he typed is still in their boxes
  const table = await opened();
  const refused = 'Give every column a title of its own, at most 80 characters long.';
  table.answer = () => ({ status: 409, body: { error: refused, error_code: 'conflict', details: { refusal: 'columns' } } });
  press(table, '#columns-T2');
  type(table, 'edit1', 'Location');
  press(table, doing('save-edit'));
  await settle(20);
  assert.deepEqual([table.said(), table.all('[data-edit]').map(box => box.attr('value'))], [refused, ['Location', 'Location', 'Removal']]);
  D.endAll('test');
});

test('a line is a button for the keyboard: Enter or Space opens it, Enter in its box saves it, and a double click acts once', async () => {
  const flow = await opened();
  const key = (selector, event) => {
    let prevented = false;
    D.onKeyDown({ ...event, target: targetOf(flow.one(selector)), preventDefault() { prevented = true; } });
    return prevented;
  };
  assert.deepEqual([flow.one('#line-N1').attr('role'), flow.one('#line-N1').attr('tabindex')], ['button', '0']);
  assert.equal(key('#line-N1', { key: 'Enter' }), true);
  assert.equal(flow.one('#edit0').text, 'Average-risk screening.');
  press(flow, doing('cancel-edit'));
  assert.equal(key('#line-N1', { key: ' ', code: 'Space' }), true);
  type(flow, 'edit0', 'Screening.');
  assert.equal(key('#edit0', { key: 'Enter', isComposing: true }), false, 'a word still being composed is not saved');
  assert.equal(key('#edit0', { key: 'Enter' }), true);
  await settle(20);
  assert.deepEqual(sent()[0][1].op, { op: 'line', id: 'N1', text: 'Screening.' });
  press(flow, doing('keep-line', { id: 'F1' }));
  await settle(20);
  press(flow, doing('keep-line', { id: 'F2' }), 2);  // a double click's second click, on what the first one drew under it
  await settle(20);
  assert.equal(sent().length, 2);
  D.endAll('test');
});

// --- the signature ----------------------------------------------------------------------------------------------------------
test('Sign names the signer, the document and where it goes, and sends the value the server gave with the drawing; it is off while something is open', async () => {
  const open = await opened();
  assert.notEqual(open.one('#signButton').attr('disabled'), null);
  D.askSign();
  assert.deepEqual([open.signDialog.open, D.page.signing], [false, null], 'and nothing else opens its box');
  const flow = await opened(signable());
  press(flow, '#signButton');
  assert.equal(flow.signDialog.open, true);
  assert.equal(flow.signText.textContent, 'You sign as Dr Synthetic Signer. The document: Colonoscopy, for ZZPATIENTZZ Synthetic, born 1 Jan 1970. '
    + 'It is printed as PDF and Word. It then goes to CPT coding.');
  assert.deepEqual(sent(), [], 'nothing is signed by the first press');
  click({ action: 'sign-cancel' });
  assert.equal(flow.signDialog.open, false);
  click({ action: 'sign-go' });
  await settle();
  assert.deepEqual(sent(), [], 'a box he closed signs nothing');
  press(flow, '#signButton');
  flow.answer = () => {
    Object.assign(flow.detail, { state: 'signed', times: { signed: 'Signed 14 Jan 2027, 9:30 PM PST', deletion: 'The recording is deleted on 13 Feb 2027' },
      coded_document: SECOND_ID, review: { signed: true, signature: 'x', type: COLONOSCOPY } });
    return { status: 200, body: { state: 'signed' } };
  };
  click({ action: 'sign-go' });
  await settle(20);
  assert.deepEqual(sent(), [['sign', { draft: 2, revision: 5, shown_sha256: DIGEST, passkey: null }]]);
  assert.deepEqual(bodyProblems('sign', sent()[0][1]), []);
  assert.equal(D.page.screen, 'signed');
  assert.equal(flow.status.textContent, 'Signed');
  D.endAll('test');
});

// --- passkeys -----------------------------------------------------------------------------------------------------------------
// The browser's own passkeys as the page meets them: each question it is asked waits here until the test answers it, and
// ends when the page takes it back.
const letters = (...bytes) => Buffer.from(bytes).toString('base64url');
const KEY_ID = [251, 255, 190, 1];  // base64url writes it with - and _, unpadded
function passkeyBrowser() {
  const asked = [];
  const ask = act => ({ publicKey, signal }) => new Promise((resolve, reject) => {
    const end = name => reject(Object.assign(new Error(name), { name }));
    signal.addEventListener('abort', () => end('AbortError'));
    const response = act === 'get' ? { authenticatorData: [7, 8], signature: [9], userHandle: null }
      : { attestationObject: [7, 8, 9], getTransports: () => ['internal'] };
    const bytes = Object.fromEntries(Object.entries({ ...response, clientDataJSON: [5, 6] })
      .map(([name, value]) => [name, Array.isArray(value) ? Uint8Array.from(value).buffer : value]));
    asked.push({ act, publicKey, signal, end, use: () => resolve({ id: letters(...KEY_ID), rawId: Uint8Array.from(KEY_ID).buffer,
      type: 'public-key', authenticatorAttachment: 'platform', response: bytes }) });
  });
  D.env.credentials = () => ({ get: ask('get'), create: ask('create') });
  return asked;
}
const ANSWERED = { id: letters(...KEY_ID), rawId: letters(...KEY_ID), type: 'public-key', authenticatorAttachment: 'platform' };
const USED = { ...ANSWERED, response: { clientDataJSON: letters(5, 6), authenticatorData: letters(7, 8), signature: letters(9) } };
const MADE = { ...ANSWERED, response: { clientDataJSON: letters(5, 6), attestationObject: letters(7, 8, 9), transports: ['internal'] } };
const TO_USE = { challenge: letters(1, 2, 3), rpId: 'cpt.quillmd.com', userVerification: 'required', allowCredentials: [{ id: letters(...KEY_ID), type: 'public-key' }] };
const TO_MAKE = { challenge: letters(4), rp: { id: 'cpt.quillmd.com', name: 'CPT Studio' }, user: { id: letters(250, 0), name: 'doctor', displayName: 'doctor' },
  excludeCredentials: [{ id: letters(...KEY_ID), type: 'public-key' }], attestation: 'none' };
const PHONE = { id: SECOND_ID, label: 'Office <computer>', added: 'Set up on 14 Jan 2027', used: 'Not used yet' };

// the server behind the passkeys' screen: what the account has, and an answer to each of its requests
async function atPasskeys(have = [], asked = '') {
  const flow = await opened(signable());
  flow.mine = { passkeys: have, asked };
  const serve = respond;
  flow.read = () => ({ status: 200, body: structuredClone(flow.mine) });
  respond = (url, init) => (url === '/api/dictation-passkeys' && init.method === 'GET' ? flow.read() : serve(url, init));
  flow.answer = (url, body) => {
    if (url.endsWith('/options')) return { status: 200, body: flow.mine.passkeys.length && !body.passkey ? { ask: 'get', options: TO_USE } : { ask: 'create', options: TO_MAKE } };
    flow.mine = { passkeys: [...flow.mine.passkeys, PHONE], asked: 'use' };
    return { status: 200, body: structuredClone(flow.mine) };
  };
  flow.browser = passkeyBrowser();
  await at('#passkeys');
  return flow;
}

test('the name being typed is in its box on every screen that has one, until it is saved', async () => {
  const leaving = () => D.onBeforeUnload({ preventDefault() {} });
  const box = flow => flow.one('#printName')?.attr('value');
  const flow = await opened(signable({ can_sign: false, shown_sha256: '', open: { name: ['unset'] } }));
  D.page.printName = '';
  await at('#new');
  type(flow, 'printName', 'Dr Synthetic Signer');
  await at('');
  assert.equal(leaving(), '', 'not saved: the browser asks before the page is closed');
  await at('#new');
  assert.equal(box(flow), 'Dr Synthetic Signer');
  // a dictation opened that another window has discarded takes nothing of it away
  const serve = respond;
  respond = (url, init) => (url === `/api/dictations/${OTHER_ID}` ? { status: 404, body: { error: 'not_found' } } : serve(url, init));
  await at(`#d/${OTHER_ID}`);
  assert.deepEqual([flow.one('h1').text, leaving()], ['Dictation removed', '']);
  await at(`#d/${DICTATION_ID}`);
  assert.equal(box(flow), 'Dr Synthetic Signer');
  // saved, and the screen left before the answer came
  flow.answer = () => ({ hold: true });
  press(flow, doing('save-name'));
  await at('');
  heldOut(url => url.endsWith('print-name')).release({ status: 200, body: {} });
  await settle(20);
  assert.deepEqual([D.page.printName, leaving()], ['Dr Synthetic Signer', undefined]);
  // another name instead of it: a document opened meanwhile, which asks for none, takes nothing away
  await at('#new');
  assert.deepEqual([flow.one('#printName'), flow.one('#signerName').text], [null, 'Dr Synthetic Signer']);
  press(flow, doing('change-name'));
  await at('');
  await at('#new');
  assert.deepEqual([box(flow), leaving()], ['Dr Synthetic Signer', undefined]);
  type(flow, 'printName', 'Dr S. Signer');
  flow.detail = signable();
  await at(`#d/${DICTATION_ID}`);
  await at('#new');
  assert.deepEqual([box(flow), leaving()], ['Dr S. Signer', '']);
  D.endAll('test');
  assert.equal(leaving(), undefined, 'wiped with the session');
});

test('the bytes of a passkey go to the browser and back unchanged, whatever they are', () => {
  for (const bytes of [[], [0], [255, 254], [251, 239, 190, 63], [...Array(256).keys()]]) {
    const id = Buffer.from(bytes).toString('base64url');
    const [{ id: carried, type }] = D.forBrowser({ challenge: id, allowCredentials: [{ id, type: 'public-key' }] }).allowCredentials;
    assert.deepEqual([[...carried], type], [bytes, 'public-key']);
    assert.equal(D.forServer({ id, rawId: Uint8Array.from(bytes).buffer, type: 'public-key', response: { clientDataJSON: new ArrayBuffer(1) } }).rawId, id);
  }
});

test('the first passkey is set up with the password: the browser makes it from the server\'s options, and its answer is kept under the name given', async () => {
  const flow = await atPasskeys();
  assert.deepEqual([flow.one('h1').text, flow.one('#passkeyPassword').attr('type'), flow.one('#passkeyPassword').attr('autocomplete'), flow.one('#passkeyName').attr('value')],
    ['Your passkeys', 'password', 'current-password', 'This computer']);
  assert.deepEqual([flow.all('.rows li').length, flow.one(doing('list')).text], [0, 'Your dictations']);
  type(flow, 'passkeyPassword', 'synthetic-pass');
  type(flow, 'passkeyName', 'Office computer');
  press(flow, doing('add-passkey'));
  press(flow, doing('add-passkey'));  // pressed again while it is being set up
  assert.equal(flow.said('passkeysError'), D.SETTING_UP_TEXT);
  await settle(20);
  assert.deepEqual(flow.browser.map(({ act }) => act), ['create']);
  const { publicKey } = flow.browser[0];
  assert.deepEqual([[...publicKey.challenge], [...publicKey.user.id], publicKey.user.name, publicKey.rp, [...publicKey.excludeCredentials[0].id]],
    [[4], [250, 0], 'doctor', TO_MAKE.rp, KEY_ID]);
  assert.equal(JSON.stringify(D.page.typed), '{}', 'the password is kept nowhere');
  flow.browser[0].use();
  await settle(20);
  assert.deepEqual(sent(), [['options', { password: 'synthetic-pass', passkey: null }], ['dictation-passkeys', { credential: MADE, label: 'Office computer' }]]);
  assert.deepEqual([...bodyProblems('passkey_options', sent()[0][1]), ...bodyProblems('passkey_add', sent()[1][1])], []);
  assert.deepEqual([textsOf(flow.all('.rows li')), textsOf(flow.all('.notice')), flow.said('passkeysError'), flow.status.textContent],
    [['Office <computer>Set up on 14 Jan 2027Not used yet'], [D.PASSKEY_DONE_TEXT], '', D.PASSKEY_DONE_TEXT]);
  assert.equal(flow.one('#passkeyPassword'), null, 'the password sets up no second one');
  assert.match(textsOf(flow.all('.note')).join(' '), /add your phone there first\..* If you lose a device, ask CPT Studio to remove your passkeys\./);
  D.endAll('test');
});

test('the next passkey is made only once one the doctor has was used, and Enter sets one up as the button does', async () => {
  const flow = await atPasskeys([PHONE], 'use');
  assert.equal(flow.one('#passkeyPassword'), null);
  D.onKeyDown({ key: 'Enter', target: { id: 'passkeyName', tagName: 'INPUT' } });
  await settle(20);
  assert.deepEqual([flow.browser.map(({ act }) => act), [...flow.browser[0].publicKey.challenge], [...flow.browser[0].publicKey.allowCredentials[0].id]], [['get'], [1, 2, 3], KEY_ID]);
  flow.browser[0].use();
  await settle(20);
  flow.browser[1].use();
  await settle(20);
  assert.deepEqual(sent(), [['options', { password: null, passkey: null }], ['options', { password: null, passkey: USED }],
    ['dictation-passkeys', { credential: MADE, label: 'This computer' }]]);
  assert.equal(flow.all('.rows li').length, 2);
  D.endAll('test');
});

test('a passkey that was not made is said in words, what was typed stays, and the next try works', async () => {
  const ways = [['closed by the doctor', flow => flow.browser[0].end('NotAllowedError'), D.NOT_SET_UP_TEXT],
    ['one of this device is there', flow => flow.browser[0].end('InvalidStateError'), D.HAS_ONE_TEXT],
    ['refused by the server', flow => { flow.answer = () => ({ status: 409, body: { error: 'That is not your password.' } }); flow.browser[0].use(); }, 'That is not your password.'],
    ['the line went', flow => { flow.answer = () => 'offline'; flow.browser[0].use(); }, D.UNANSWERED_TEXT],
    ['the line stays away', flow => { flow.answer = flow.read = () => 'offline'; flow.browser[0].use(); }, /connection/]];
  for (const [name, end, words] of ways) {
    const flow = await atPasskeys();
    type(flow, 'passkeyPassword', 'synthetic-pass');
    press(flow, doing('add-passkey'));
    await settle(20);
    const { answer, read } = flow;
    end(flow);
    await settle(20);
    (words instanceof RegExp ? assert.match : assert.equal)(flow.said('passkeysError'), words, name);
    assert.deepEqual([flow.one('#passkeyPassword').attrs.value, flow.all('.rows li').length], ['synthetic-pass', 0], name);
    Object.assign(flow, { answer, read });
    press(flow, doing('add-passkey'));
    await settle(20);
    flow.browser[1].use();
    await settle(20);
    assert.equal(flow.all('.rows li').length, 1, name);
    D.endAll('test');
  }
  const flow = await atPasskeys();
  D.env.credentials = () => undefined;
  press(flow, doing('add-passkey'));
  await settle(20);
  assert.equal(flow.said('passkeysError'), D.NO_PASSKEYS_TEXT);
  D.endAll('test');
});

test('after a refusal the screen shows the account\'s passkeys as they are now, with the name typed kept', async () => {
  // CPT Studio removed them while the screen was open: the password is asked for, and its box is there
  const refusal = 'Type your password to set up your first passkey.';
  const removed = await atPasskeys([PHONE], 'use');
  const { answer } = removed;
  removed.mine = { passkeys: [], asked: 'set_up' };
  removed.answer = () => ({ status: 409, body: { error: refusal, details: { refusal: 'password' } } });
  type(removed, 'passkeyName', 'Home "2" <computer>');
  press(removed, doing('add-passkey'));
  await settle(20);
  assert.deepEqual([removed.said('passkeysError'), removed.all('.rows li').length, removed.one('#passkeyPassword').attr('type'), removed.one('#passkeyName').attr('value')],
    [refusal, 0, 'password', 'Home "2" <computer>']);
  type(removed, 'passkeyPassword', 'synthetic-pass');
  removed.answer = answer;
  press(removed, doing('add-passkey'));
  await settle(20);
  removed.browser[0].use();
  await settle(20);
  assert.deepEqual([sent().at(-1)[1].label, removed.all('.rows li').length, removed.said('passkeysError')], ['Home "2" <computer>', 1, '']);
  D.endAll('test');
  // kept, its answer lost: it stands on the screen, and the words send the doctor to the list
  const lost = await atPasskeys();
  const serve = lost.answer;
  lost.answer = (url, body) => (serve(url, body) && url.endsWith('/options') ? serve(url, body) : 'offline');
  press(lost, doing('add-passkey'));
  await settle(20);
  lost.browser[0].use();
  await settle(20);
  assert.deepEqual([textsOf(lost.all('.rows li')).length, lost.one('#passkeyPassword'), lost.said('passkeysError')], [1, null, D.UNANSWERED_TEXT]);
  // a refusal that is one is said over the new drawing too, which another window made one longer
  lost.mine = { passkeys: [PHONE, { ...PHONE, label: 'Another window' }], asked: 'use' };
  lost.answer = () => ({ status: 429, body: { error: 'rate_limited' } });
  press(lost, doing('add-passkey'));
  await settle(20);
  assert.deepEqual([lost.all('.rows li').length, /Too many requests/.test(lost.said('passkeysError'))], [2, true]);
  D.endAll('test');
  // not kept, though the list is longer than it was, for another window set one up meanwhile: the same words
  const unkept = await atPasskeys([PHONE], 'use');
  const ask = unkept.answer;
  unkept.answer = (url, body) => {
    if (body.passkey) unkept.mine = { passkeys: [{ ...PHONE, used: 'Last used 14 Jan 2027, 11:42 AM PST' }, { ...PHONE, label: 'Another window' }], asked: 'use' };
    return url.endsWith('/options') ? ask(url, body) : 'offline';
  };
  press(unkept, doing('add-passkey'));
  await settle(20);
  unkept.browser[0].use();
  await settle(20);
  unkept.browser[1].use();
  await settle(20);
  assert.deepEqual([unkept.browser.map(({ act }) => act), unkept.all('.rows li').length, unkept.said('passkeysError')], [['get', 'create'], 2, D.UNANSWERED_TEXT]);
  assert.match(unkept.one('.rows li').text, /Last used 14 Jan 2027/);
  D.endAll('test');
});

test('the screen left while a passkey is being set up and opened again shows what came of it', async () => {
  const refusal = { status: 409, body: { error: 'That took too long. Try again.', details: { refusal: 'passkey_expired' } } };
  for (const [last, made, how, words] of [['/options', 0, null, ''], ['/dictation-passkeys', 1, null, ''],  // left before the browser asks; left while it is kept
    // refused or never answered once the browser has made one, that is said; before, nothing came of it
    ['/options', 0, refusal, ''], ['/options', 0, 'offline', ''], ['/dictation-passkeys', 1, refusal, refusal.body.error],
    ['/dictation-passkeys', 1, 'offline', D.UNANSWERED_TEXT]]) {
    const flow = await atPasskeys();
    const { answer } = flow;
    flow.answer = (url, body) => (url.endsWith(last) ? { hold: true } : answer(url, body));
    press(flow, doing('add-passkey'));
    await settle(20);
    if (made) flow.browser[0].use();
    await settle(20);
    await at('');
    await at('#passkeys');
    press(flow, doing('add-passkey'));
    assert.deepEqual([flow.said('passkeysError'), flow.all('.rows li').length], [D.SETTING_UP_TEXT, 0]);
    heldOut(url => url.endsWith(last)).release(how ?? answer(last, sent().at(-1)[1]));
    await settle(20);
    assert.deepEqual([flow.said('passkeysError'), flow.all('.rows li').length, flow.browser.length, D.page.out.size], [words, how ? 0 : made, made, 0], `${last} ${words}`);
    D.endAll('test');
  }
  // it fails before the screen opened again is drawn: said once it is
  const flow = await atPasskeys();
  const { answer, read } = flow;
  flow.answer = (url, body) => (url.endsWith('/options') ? answer(url, body) : { hold: true });
  press(flow, doing('add-passkey'));
  await settle(20);
  flow.browser[0].use();
  await settle(20);
  await at('');
  flow.read = () => ({ hold: true });
  hash.value = '#passkeys';
  D.route();
  await settle(20);
  heldOut((url, method) => method === 'POST').release(refusal);
  await settle(20);
  assert.equal(flow.one('#passkeysError'), null);
  heldOut(url => url.endsWith('/dictation-passkeys')).release(read());
  heldOut(url => url.endsWith('/dictation-passkeys')).release(read());
  await settle(20);
  assert.deepEqual([flow.said('passkeysError'), D.page.out.size], [refusal.body.error, 0]);
  // left for the list before it fails, or while the passkeys are read again: the list says and shows nothing of it
  for (const late of ['POST', 'GET']) {
    Object.assign(flow, { answer, read, mine: { passkeys: [], asked: '' } });
    await at('#passkeys');
    press(flow, doing('add-passkey'));
    await settle(20);
    flow.answer = () => (late === 'POST' ? { hold: true } : refusal);
    flow.read = () => ({ hold: true });
    flow.browser.at(-1).use();
    await settle(20);
    await at('');
    flow.mine = { passkeys: [PHONE], asked: 'use' };
    heldOut((url, method) => method === late && url.endsWith('/dictation-passkeys')).release(late === 'POST' ? refusal : read());
    await settle(20);
    assert.deepEqual([D.page.screen, flow.said('listError'), flow.one('#passkeysTitle'), D.page.out.size], ['list', '', null, 0], late);
  }
  D.endAll('test');
});

test('the browser\'s question ends with its screen, and with the sign-out warning; it is never asked over another box', async () => {
  for (const have of [[], [PHONE]]) {
    const left = await atPasskeys(have);
    press(left, doing('add-passkey'));
    await settle(20);
    await at('');
    assert.equal(left.browser[0].signal.aborted, true);
    left.browser[0].use();
    await settle(20);
    assert.deepEqual([sent().length, D.page.screen, left.said('listError')], [1, 'list', ''], 'nothing more is sent, and nothing said elsewhere');
    D.endAll('test');
    const warned = await atPasskeys(have);
    press(warned, doing('add-passkey'));
    await settle(20);
    await warnByTimer();
    assert.deepEqual([warned.browser[0].signal.aborted, warned.idleDialog.open, warned.said('passkeysError')], [true, true, D.NOT_SET_UP_TEXT]);
    D.endAll('test');
    const answered = await atPasskeys(have);
    press(answered, doing('add-passkey'));
    await settle(20);
    answered.browser[0].use();
    await at('');  // in the same moment
    assert.deepEqual([sent().length, D.page.screen], [1, 'list']);
    D.endAll('test');
    const late = await atPasskeys(have);
    const { answer } = late;
    late.answer = () => ({ hold: true });
    press(late, doing('add-passkey'));
    await settle(20);
    await warnByTimer();
    late.answer = answer;
    heldOut(url => url.endsWith('/options')).release(answer('/options', { passkey: null }));
    await settle(20);
    assert.deepEqual([late.browser.length, late.said('passkeysError')], [0, D.NOT_SET_UP_TEXT]);
    D.endAll('test');
    const gone = await atPasskeys(have);
    gone.answer = () => ({ hold: true });
    press(gone, doing('add-passkey'));
    await settle(20);
    await at('');  // before the server's answer
    heldOut(url => url.endsWith('/options')).release(answer('/options', { passkey: null }));
    await settle(20);
    assert.deepEqual([gone.browser.length, D.page.screen, gone.said('listError')], [0, 'list', '']);
    D.endAll('test');
  }
});

test('the password leaves with the passkeys\' screen, which takes no Enter while the next one loads', async () => {
  const flow = await atPasskeys([PHONE]);
  const password = element({ type: 'password', value: 'synthetic-pass' });
  doc = { ...flow.screen.doc, querySelectorAll: selector => (selector === 'input, textarea' ? [password] : flow.screen.doc.querySelectorAll(selector)) };
  hash.value = '';
  const leaving = D.route();
  assert.equal(password.value, '');
  D.onKeyDown({ key: 'Enter', target: { id: 'passkeyName', tagName: 'INPUT' } });
  await leaving;
  await settle(20);
  assert.deepEqual([sent(), flow.browser.length, D.page.screen], [[], 0, 'list']);
  D.endAll('test');
});

test('passkeys that cannot be read are said in the server\'s words, and an ended session draws nothing', async () => {
  for (const [status, screen] of [[503, 'message'], [401, 'passkeys']]) {
    const flow = await opened(signable());
    const serve = respond;
    respond = (url, init) => (url === '/api/dictation-passkeys' ? { status, body: { error: 'Not just now.' } } : serve(url, init));
    await at('#passkeys');
    const drawn = flow.screen.main.innerHTML;
    assert.deepEqual([D.page.screen, /Not just now\./.test(drawn), drawn === ''], [screen, status === 503, status === 401]);
    D.endAll('test');
  }
});

test('an answer about passkeys that comes once the doctor is elsewhere draws nothing there', async () => {
  const flow = await atPasskeys([PHONE]);
  await at('');
  const serve = respond;
  respond = (url, init) => (url === '/api/dictation-passkeys' && init.method === 'GET' ? { hold: true } : serve(url, init));
  hash.value = '#passkeys';
  const opening = D.route();
  await settle(20);
  await at('');
  heldOut(url => url === '/api/dictation-passkeys').release({ status: 200, body: flow.mine });
  await opening;
  await settle(20);
  assert.deepEqual([D.page.screen, flow.all('#passkeysTitle').length], ['list', 0], 'the list of them');
  D.endAll('test');
  const made = await atPasskeys();
  const { answer } = made;
  made.answer = url => (url.endsWith('/options') ? answer(url, {}) : { hold: true });
  press(made, doing('add-passkey'));
  await settle(20);
  made.browser[0].use();
  await settle(20);
  await at('');
  heldOut(url => url === '/api/dictation-passkeys').release(answer('/api/dictation-passkeys', {}));
  await settle(20);
  assert.deepEqual([D.page.screen, made.all('#passkeysTitle').length], ['list', 0], 'the one just made');
  D.endAll('test');
});

test('a signature that asks for a passkey is signed with the one used for that very drawing', async () => {
  const flow = await opened(signable({ passkey: 'use' }));
  flow.browser = passkeyBrowser();
  press(flow, '#signButton');
  assert.match(flow.signText.textContent, /It then goes to CPT coding\. Your browser asks for your passkey when you press Sign\.$/);
  flow.answer = url => {
    if (url.endsWith('/sign-options')) return { status: 200, body: { options: TO_USE } };
    Object.assign(flow.detail, { state: 'signed', review: { signed: true, signature: 'x', type: COLONOSCOPY } });
    return { status: 200, body: { state: 'signed' } };
  };
  click({ action: 'sign-go' });
  await settle(20);
  assert.deepEqual([flow.browser.map(({ act }) => act), flow.one('#signButton').text], [['get'], 'Signing…']);
  press(flow, '#line-N1');
  assert.deepEqual([flow.said(), flow.one('.editor')], [D.SIGNING_TEXT, null], 'nothing else is done meanwhile');
  flow.browser[0].use();
  await settle(20);
  const drawn = { draft: 2, revision: 5, shown_sha256: DIGEST };
  assert.deepEqual(sent(), [['sign-options', drawn], ['sign', { ...drawn, passkey: USED }]]);
  assert.deepEqual([...bodyProblems('sign_options', sent()[0][1]), ...bodyProblems('sign', sent()[1][1])], []);
  assert.equal(D.page.screen, 'signed');
  D.endAll('test');
});

test('a Sign whose answer was lost is answered by the next one, which asks for no passkey, and says nothing against it', async () => {
  const flow = await opened(signable({ passkey: 'use' }));
  flow.browser = passkeyBrowser();
  const signed = { ...flow.detail, state: 'signed', review: { signed: true, signature: 'x', type: COLONOSCOPY } };
  const serve = respond;
  let offline = false;
  respond = (url, init) => (offline ? 'offline' : serve(url, init));
  flow.answer = url => {
    if (url.endsWith('/sign-options')) return { status: 200, body: { options: flow.detail === signed ? null : TO_USE } };
    if (flow.detail !== signed) Object.assign(flow, { detail: signed }), offline = true;
    return offline ? 'offline' : { status: 200, body: { state: 'signed' } };
  };
  press(flow, '#signButton');
  click({ action: 'sign-go' });
  await settle(20);
  flow.browser[0].use();
  await settle(20);
  assert.match(flow.said(), /could not be reached/);
  offline = false;
  press(flow, '#signButton');
  click({ action: 'sign-go' });
  await settle(20);
  const drawn = { draft: 2, revision: 5, shown_sha256: DIGEST };
  assert.deepEqual(sent().slice(2), [['sign-options', drawn], ['sign', { ...drawn, passkey: null }]]);
  assert.deepEqual([flow.browser.length, D.page.screen, flow.said('signedError')], [1, 'signed', '']);
  D.endAll('test');
  // the read after it lost too: the box opened to press Sign again closes once a later read shows that it is signed
  for (const box of ['signDialog', 'discardDialog']) {
    const later = await opened(signable());
    const behind = respond;
    let away = false;
    respond = (url, init) => (away ? 'offline' : behind(url, init));
    later.answer = () => { Object.assign(later, { detail: signed }), away = true; return 'offline'; };
    press(later, '#signButton');
    click({ action: 'sign-go' });
    await settle(20);
    away = false;
    press(later, box === 'signDialog' ? '#signButton' : doing('discard'));
    assert.equal(later[box].open, true);
    timers.advance(60000);
    await settle(20);
    assert.deepEqual([D.page.screen, later[box].open, D.page.signing, D.page.discarding], ['signed', false, null, null], box);
    click({ action: 'sign-go' });
    await warnByTimer();
    assert.deepEqual([later.idleDialog.open, later.said('signedError'), sent().length], [true, '', 1], box);
    D.endAll('test');
  }
  // the question closed over a document that another window signed meanwhile: "nothing was signed" would be untrue
  const elsewhere = await opened(signable({ passkey: 'use' }));
  elsewhere.browser = passkeyBrowser();
  elsewhere.answer = () => ({ status: 200, body: { options: TO_USE } });
  press(elsewhere, '#signButton');
  click({ action: 'sign-go' });
  await settle(20);
  elsewhere.detail = signed;
  elsewhere.browser[0].end('NotAllowedError');
  await settle(20);
  assert.deepEqual([D.page.screen, elsewhere.said('signedError')], ['signed', '']);
  D.endAll('test');
});

test('while the browser asks for the passkey no earlier read draws the document anew under its question', async () => {
  for (const out of [false, true]) {  // the read again after a failed one still to come, and already out
    const flow = await opened(signable({ passkey: 'use' }));
    flow.browser = passkeyBrowser();
    const serve = respond;
    respond = () => 'offline';
    press(flow, '#line-N1');
    type(flow, 'edit0', 'Another line');
    click({ action: 'save-edit' });
    await settle(20);
    click({ action: 'cancel-edit' });
    respond = (url, init) => (out && (init.method || 'GET') === 'GET' ? { hold: true } : serve(url, init));
    if (out) timers.advance(60000);
    await settle(20);
    assert.equal(held.length, out ? 1 : 0);
    flow.answer = () => ({ status: 200, body: { options: TO_USE } });
    const title = flow.one('h1').text;
    press(flow, '#signButton');
    click({ action: 'sign-go' });
    await settle(20);
    flow.detail = { ...flow.detail, review: { ...flow.detail.review, type: { ...COLONOSCOPY, name: 'Another title' }, revision: 6 } };
    respond = serve;
    if (out) held[0].release({ status: 200, body: flow.detail });
    timers.advance(60000);
    await settle(20);
    assert.deepEqual([flow.browser.at(-1).signal.aborted, flow.one('h1').text], [false, title], `the read ${out ? 'out' : 'to come'}`);
    flow.browser.at(-1).end('NotAllowedError');
    await settle(20);
    assert.equal(flow.one('h1').text, 'Another title', 'its own read draws it');
    D.endAll('test');
  }
});

test('a page signed out in another window asks for nothing more and draws nothing that was still out', async () => {
  const drawn = [];
  for (const act of ['asking', 'the question\'s options out', 'a read out']) {
    const flow = await opened(signable({ passkey: 'use' }));
    flow.browser = passkeyBrowser();
    flow.answer = () => (act === 'asking' ? { status: 200, body: { options: TO_USE } } : { hold: true });
    const serve = respond;
    if (act === 'a read out') {
      respond = (url, init) => (url.endsWith(DICTATION_ID) ? { hold: true } : serve(url, init));
      D.openDictation(DICTATION_ID);
    } else {
      press(flow, '#signButton');
      click({ action: 'sign-go' });
    }
    await settle(20);
    const before = requests.length;
    D.receiveSession({ type: 'signed-out', reason: 'expired', session: TAG });
    for (const one of held.splice(0)) one.release({ status: 200, body: act === 'a read out' ? flow.detail : { options: TO_USE } });
    await settle(20);
    drawn.push([requests.length - before, flow.screen.main.innerHTML, D.page.dictation, flow.browser.filter(({ signal }) => !signal.aborted).length]);
    assert.equal(assigned.length, 1, act);
    D.endAll('test');
  }
  assert.deepEqual(drawn, Array(3).fill([0, '', null, 0]));
});

test('without the passkey nothing is signed and the page says why, and the next Sign asks again', async () => {
  const ways = [['closed by the doctor', async flow => flow.browser[0].end('NotAllowedError'), D.NOT_USED_TEXT],
    ['the sign-out warning', async flow => {
      await warnByTimer();
      assert.deepEqual([flow.browser[0].signal.aborted, flow.idleDialog.open, flow.said()], [true, true, D.NOT_USED_TEXT]);
      click({ action: 'stay-signed-in' });
      await settle(10);
      timers.advance(1000);
    }, D.NOT_USED_TEXT],
    ['the server\'s refusal', async flow => { flow.answer = () => ({ status: 409, body: { error: 'Your passkey was removed.' } }); flow.browser[0].use(); }, 'Your passkey was removed.']];
  for (const [name, end, words] of ways) {
    const flow = await opened(signable({ passkey: 'use' }));
    flow.browser = passkeyBrowser();
    const answer = () => ({ status: 200, body: { options: TO_USE } });
    flow.answer = answer;
    press(flow, '#signButton');
    click({ action: 'sign-go' });
    await settle(20);
    await end(flow);
    await settle(20);
    assert.deepEqual([flow.said(), flow.one('#signButton').text], [words, 'Sign'], name);
    flow.answer = answer;
    press(flow, '#signButton');
    click({ action: 'sign-go' });
    await settle(20);
    assert.equal(flow.browser.length, 2, name);
    D.endAll('test');
  }
  // the screen left while it is asked, and the document opened again: neither signs, whatever the browser answers late
  const left = await opened(signable({ passkey: 'use' }));
  left.browser = passkeyBrowser();
  left.answer = () => ({ status: 200, body: { options: TO_USE } });
  press(left, '#signButton');
  click({ action: 'sign-go' });
  await settle(20);
  await at('');
  left.browser[0].use();
  await at(`#d/${DICTATION_ID}`);
  await settle(20);
  assert.deepEqual([left.browser[0].signal.aborted, sent().map(([route]) => route), left.one('#signButton').text], [true, ['sign-options'], 'Sign']);
  D.endAll('test');
});

test('a document that waits for the first passkey leads to setting it up and back, with everything typed there kept', async () => {
  const flow = await atPasskeys();
  flow.detail = signable({ can_sign: false, shown_sha256: '', passkey: 'set_up', open: { passkey: ['set_up'] } });
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual([textsOf(flow.all('#stillOpen li')), flow.one('#signButton').attr('disabled')], [['Your passkey, set up once'], '']);
  type(flow, 'askText', 'Move the plan up');
  press(flow, doing('passkeys'));
  assert.equal(hash.value, '#passkeys');
  await at('#passkeys');
  click({ action: 'passkeys' });  // a double click's second click may come once the screen is on its way
  assert.equal(flow.one(doing('open', { id: DICTATION_ID })).text, 'Back to the document');
  type(flow, 'passkeyPassword', 'synthetic-pass');
  press(flow, doing('add-passkey'));
  await settle(20);
  flow.browser[0].use();
  await settle(20);
  assert.deepEqual(flow.all('.button.primary').map(each => each.text), ['Back to the document'], 'the way on');
  flow.detail = signable({ passkey: 'use' });
  press(flow, doing('open'));
  assert.equal(hash.value, `#d/${DICTATION_ID}`);
  await at(hash.value);
  assert.deepEqual([flow.one('#askText').text, flow.one('#signButton').attr('disabled'), flow.one('#stillOpen')], ['Move the plan up', null, null]);
  D.endAll('test');
  // also where they could not be read at first
  const later = await atPasskeys();
  later.detail = signable({ can_sign: false, shown_sha256: '', passkey: 'set_up', open: { passkey: ['set_up'] } });
  await at(`#d/${DICTATION_ID}`);
  const { read } = later;
  later.read = () => NO_ANSWER;
  press(later, doing('passkeys'));
  await at(hash.value);
  assert.equal(later.all(doing('open')).length, 0);
  later.read = read;
  press(later, doing('passkeys'));
  await settle(20);
  assert.equal(later.one(doing('open', { id: DICTATION_ID })).text, 'Back to the document');
  D.endAll('test');
  // a line still open in its box is saved or closed first
  const typing = await opened(signable({ can_sign: false, shown_sha256: '', passkey: 'set_up', open: { passkey: ['set_up'] } }));
  press(typing, '#line-N1');
  type(typing, 'edit0', 'Not yet saved');
  press(typing, doing('passkeys'));
  assert.deepEqual([typing.said(), hash.value, typing.one('#edit0').attrs.value ?? typing.one('#edit0').text], [D.EDIT_OPEN_TEXT, `#d/${DICTATION_ID}`, 'Not yet saved']);
  D.endAll('test');
  // the name to print, typed and not saved, waits there too, until one is set
  const naming = await atPasskeys();
  naming.detail = signable({ can_sign: false, shown_sha256: '', passkey: 'set_up', open: { name: ['unset'], passkey: ['set_up'] } });
  D.page.printName = '';
  await at(`#d/${DICTATION_ID}`);
  type(naming, 'printName', 'Dr Synthetic Signer');
  press(naming, doing('passkeys'));
  await at(hash.value);
  await at(`#d/${DICTATION_ID}`);
  const leaving = () => D.onBeforeUnload({ preventDefault() {} });
  assert.deepEqual([naming.one('#printName').attr('value'), leaving()], ['Dr Synthetic Signer', '']);
  naming.detail = signable({ passkey: 'use' });  // set in another window
  await D.openDictation(DICTATION_ID);
  assert.deepEqual([naming.one('#printName'), leaving()], [null, undefined]);
  D.endAll('test');
  // from the list it leads back to the list, whatever document was open before
  const again = await atPasskeys();
  again.detail = signable({ can_sign: false, shown_sha256: '', passkey: 'set_up', open: { passkey: ['set_up'] } });
  await at(`#d/${DICTATION_ID}`);
  press(again, doing('passkeys'));
  await at(hash.value);
  await at('');
  press(again, doing('passkeys'));
  await at(hash.value);
  assert.deepEqual([D.page.screen, again.all(doing('open')).length, again.all(doing('list')).length], ['passkeys', 0, 1]);
  D.endAll('test');
  // a document whose signature asks for one leads there as well: another computer may hold none
  for (const [passkey, ways] of [['use', ['Your passkeys']], ['', []]]) {
    assert.deepEqual(textsOf(dom(D.reviewView(signable({ passkey }), SHELL)).all('.bar [data-action="passkeys"]')), ways, passkey);
  }
});

// --- the letterhead, and the signed text to the clipboard ------------------------------------------------------------
const DETAILS = { address: '100 Synthetic Way\nSuite 2', phone: '(555) 010-0100', fax: '' };
const LETTERHEAD = { practice: 'Synthetic <Practice>',
  lines: ['100 Synthetic Way', 'Suite 2', 'Phone: (555) 010-0100'] };
// what a drawn letterhead reads: the practice's name, then each line under it
const headOf = el => [el.one('strong').text, ...el.children.filter(child => typeof child === 'string')];

// "Practice details" opened from the list, and the server behind it
async function atPractice(kept = { letterhead: LETTERHEAD, may_change: true, ...DETAILS }) {
  const flow = await opened(signable());
  const serve = respond;
  flow.kept = kept;
  respond = (url, init) => (url === '/api/dictation-practice-details' && init.method === 'GET'
    ? { status: 200, body: structuredClone(flow.kept) } : serve(url, init));
  await at('');
  assert.deepEqual(textsOf(flow.all('.screen-head button')), ['Your passkeys', 'Practice details', 'New dictation']);
  press(flow, doing('practice'));
  await at(hash.value);
  assert.deepEqual([hash.value, D.page.screen, flow.one('h1').text], ['#practice', 'practice', 'Practice details']);
  return flow;
}

test('practice details: an owner reads what prints and has a box for each, others read it and who can', async () => {
  const flow = await atPractice();
  assert.deepEqual(headOf(flow.one('#prints .letterhead')), [LETTERHEAD.practice, ...LETTERHEAD.lines]);
  assert.ok(flow.screen.main.innerHTML.includes(D.PRACTICE_TEXT));
  assert.deepEqual(flow.all('.field').map(field => {
    const [label, box, refusal] = field.children;
    assert.deepEqual([label.attr('for'), box.attr('aria-describedby'), refusal.attr('hidden')],
      [box.attr('id'), refusal.attr('id'), '']);
    return [label.text, box.tag, box.attr('value') ?? box.text];
  }), [['Address (at most three lines)', 'textarea', DETAILS.address], ['Phone', 'input', DETAILS.phone],
    ['Fax', 'input', '']]);
  assert.ok(!flow.screen.main.innerHTML.includes(D.PRACTICE_OWNER_TEXT));
  D.endAll('test');
  const member = await atPractice({ letterhead: { ...LETTERHEAD, lines: [] }, may_change: false,
    address: '', phone: '', fax: '' });
  assert.deepEqual(headOf(member.one('#prints .letterhead')), [LETTERHEAD.practice], 'nothing set: the name alone');
  assert.ok(member.screen.main.innerHTML.includes(D.PRACTICE_OWNER_TEXT));
  assert.deepEqual([member.all('.field').length, member.one(doing('save-practice'))], [0, null]);
  press(member, doing('list'));
  await at(hash.value);
  assert.equal(D.page.screen, 'list');
  D.endAll('test');
});

// what the server answers once it kept `change`: what is in force now, as it answers a read
function keeps(flow, change) {
  const now = Object.fromEntries(Object.entries(change).filter(([, words]) => typeof words === 'string').map(([name, words]) => [name, words.trim()]));
  flow.kept = { ...flow.kept, ...now };
  const { address, phone, fax } = flow.kept;
  flow.kept.letterhead = { practice: LETTERHEAD.practice, lines: [...address.split('\n'), phone && `Phone: ${phone}`, fax && `Fax: ${fax}`].filter(Boolean) };
  return { status: 200, body: { ...structuredClone(flow.kept), changed: true } };
}
const saved = () => sent().filter(([path]) => path === 'dictation-practice-details').map(([, body]) => body);
const boxesOf = flow => ['address', 'phone', 'fax'].map(id => flow.one(`#${id}`).attr('value') ?? flow.one(`#${id}`).text);
const shut = flow => flow.all('.field').map(field => field.children[1].attr('readonly') !== null);
const enterIn = (flow, id, more = {}) => D.onKeyDown({ key: 'Enter', preventDefault() {}, target: targetOf(flow.one(`#${id}`)), ...more });
const theSave = (url, method) => url === '/api/dictation-practice-details' && method === 'POST';
const NOT_PRINTABLE = { status: 400, body: { error: 'Nothing was saved.', details: { refusal: 'not_printable',
  fields: { address: 'There is an empty line in the address. Take it out.', fax: 'This character cannot be printed: line separator' } } } };

test('an owner\'s Save sends the details as typed, and says at its box what cannot print, or Saved', async () => {
  const flow = await atPractice();
  type(flow, 'address', 'One\n\nTwo');
  type(flow, 'fax', '010\u2028');
  const { fields } = NOT_PRINTABLE.body.details;
  flow.answer = () => NOT_PRINTABLE;
  press(flow, doing('save-practice'));
  await settle(20);
  const typed = { address: 'One\n\nTwo', phone: null, fax: '010\u2028' };  // null: what they did not type in stays as it is
  assert.deepEqual(sent(), [['dictation-practice-details', typed]]);
  assert.deepEqual(bodyProblems('practice_details_set', typed), []);
  const said = () => ['practiceError', 'addressError', 'phoneError', 'faxError'].map(id => flow.said(id));
  assert.deepEqual([said(), flow.one('#done').text], [['Nothing was saved.', fields.address, '', fields.fax], '']);
  assert.deepEqual([headOf(flow.one('#prints .letterhead')).length, boxesOf(flow)], [4, ['One\n\nTwo', DETAILS.phone, '010\u2028']],
    'what prints is as it was, and what was typed stands');
  // put right, and kept: what prints and each box hold what the server answers, with nothing read after it
  type(flow, 'address', ' One ');
  type(flow, 'fax', '');
  flow.answer = (url, body) => keeps(flow, body);
  const before = requests.length;
  press(flow, doing('save-practice'));
  await settle(20);
  assert.deepEqual([saved().at(-1), requests.length - before], [{ address: ' One ', phone: null, fax: null }, 1], 'the fax is as it was: typed no more');
  assert.deepEqual([said(), flow.one('#done').text], [['', '', '', ''], 'Saved.']);
  assert.deepEqual(headOf(flow.one('#prints .letterhead')), ['Synthetic <Practice>', 'One', 'Phone: (555) 010-0100']);
  assert.deepEqual([flow.one('#done').attr('role'), boxesOf(flow)], ['status', ['One', DETAILS.phone, '']], 'the box holds what is kept');
  // an answer that is not the server's own says nothing of what was kept
  type(flow, 'fax', '1');
  flow.answer = () => ({ status: 200, html: true });
  enterIn(flow, 'fax');
  await settle(20);
  assert.deepEqual([flow.said('practiceError') !== '', flow.one('#done').text, boxesOf(flow)[2], asksToStay()], [true, '', '1', true]);
  D.endAll('test');
});

test('one Save at a time: no box takes typing while it is out, and what came of it is said where the doctor is by then', async () => {
  const flow = await atPractice();
  const out = async (phone = '(555) 010-0177') => {
    type(flow, 'phone', phone);
    flow.answer = () => ({ hold: true });
    enterIn(flow, 'phone');
    await settle(20);
  };
  const answered = async answer => {
    heldOut(theSave).release(answer);
    await settle(20);
  };
  enterIn(flow, 'phone', { repeat: true });
  enterIn(flow, 'phone', { isComposing: true });
  assert.deepEqual([shut(flow), saved()], [[false, false, false], []], 'a key held down is no second press, nor one that ends a letter');
  await out();
  assert.deepEqual([shut(flow), asksToStay()], [[true, true, true], true]);
  press(flow, doing('save-practice'));
  await settle(20);
  assert.deepEqual([saved().length, flow.said('practiceError')], [1, D.SAVING_TEXT], 'the first is still out');
  await answered(keeps(flow, saved()[0]));
  assert.deepEqual([flow.said('practiceError'), flow.one('#done').text, shut(flow), boxesOf(flow)[1]], ['', 'Saved.', [false, false, false], '(555) 010-0177']);
  // opened again while it is out: said and shut there too, and its answer is drawn there, a refusal at its box
  await out('(555) 010-0166');
  await at('');
  await at('#practice');
  assert.deepEqual([flow.said('practiceError'), shut(flow)], [D.SAVING_TEXT, [true, true, true]]);
  await answered(NOT_PRINTABLE);
  assert.deepEqual([flow.said('practiceError'), flow.said('addressError'), flow.one('#done').text, shut(flow), boxesOf(flow)[1]],
    ['Nothing was saved.', NOT_PRINTABLE.body.details.fields.address, '', [false, false, false], '(555) 010-0166']);
  await out('(555) 010-0155');
  await at('');
  await at('#practice');
  await answered(keeps(flow, { phone: '(555) 010-0155', fax: '(555) 010-0199' }));
  assert.deepEqual([flow.said('practiceError'), flow.one('#done').text, boxesOf(flow), headOf(flow.one('#prints .letterhead')).at(-1)],
    ['', 'Saved.', [DETAILS.address, '(555) 010-0155', '(555) 010-0199'], 'Fax: (555) 010-0199']);
  // a read asked for before the Save was answered, and answered after it: what came of the Save is the later word, also
  // where its answer was lost; so the older number is one to save, not the one in force. The document they come from,
  // which has a button of its own, says nothing of it
  Object.assign(flow.detail, { state: 'signed', review: { signed: true, type: LETTER }, times: { signed: 'Signed 14 Jan 2027' } });
  const serve = respond;
  for (const [phone, comes, unsaved] of [['(555) 010-0188', answer => answer, false], ['(555) 010-0144', () => 'offline', true]]) {
    const older = structuredClone(flow.kept);
    await out(phone);
    await at(`#d/${DICTATION_ID}`);
    respond = (url, init) => (url === '/api/dictation-practice-details' && init.method === 'GET' ? { hold: true } : serve(url, init));
    hash.value = '#practice';
    const going = D.route();
    await settle(20);
    await answered(comes(keeps(flow, { phone })));
    assert.equal(flow.one('#done').text, '');
    heldOut(url => url === '/api/dictation-practice-details').release({ status: 200, body: older });
    await going;
    respond = serve;
    assert.deepEqual([boxesOf(flow), asksToStay()], [[older.address, phone, older.fax], unsaved]);
    type(flow, 'phone', older.phone);
    assert.equal(asksToStay(), true, phone);
  }
  // elsewhere: a Save that was kept says nothing, one that was not says so; a session that ended says nothing of it
  for (const [answer, words] of [[keeps(flow, {}), ''], [NOT_PRINTABLE, D.NOT_SAVED_TEXT], ['offline', D.NOT_SAVED_TEXT]]) {
    await at('#practice');
    await out();
    await at('#passkeys');
    await answered(answer);
    assert.equal(flow.said('passkeysError'), words);
  }
  const ends = [{ status: 401, body: { error: 'signed_out', reason: 'idle' } }, { status: 404, html: true }];
  for (const [screen, end] of ['#practice', '#passkeys'].flatMap(one => ends.map(answer => [one, answer]))) {
    const ended = await atPractice();
    type(ended, 'fax', '7');
    ended.answer = () => ({ hold: true });
    enterIn(ended, 'fax');
    await settle(20);
    await at(screen);
    ended.status.textContent = '';
    await answered(end);
    assert.deepEqual([ended.all('.field').length, D.page.notice, ended.status.textContent.includes(D.NOT_SAVED_TEXT), asksToStay()],
      [0, '', false, false], `${screen} ${end.status}`);
  }
});

test('what is typed in Practice details and not saved is kept, asked about, and never takes back what another window set', async () => {
  const flow = await atPractice();
  const enter = async id => { enterIn(flow, id); await settle(20); };
  assert.equal(asksToStay(), false);
  type(flow, 'phone', '(555) 010-0177');
  assert.equal(asksToStay(), true, 'closing the page asks first');
  await at('');
  await at('#practice');
  assert.deepEqual([boxesOf(flow), flow.one('#done').text, asksToStay()], [[DETAILS.address, '(555) 010-0177', ''], 'Not saved yet.', true],
    'still there when they come back, and it says so');
  // another window moved the practice meanwhile: this Save does not name the address, and its box shows the new one after.
  // A slip in the address, taken back at once, is nothing typed; nor is a digit put into the empty fax and taken out again
  type(flow, 'address', `${DETAILS.address}x`);
  type(flow, 'address', DETAILS.address);
  type(flow, 'fax', '6');
  type(flow, 'fax', '');
  keeps(flow, { address: '900 New Street', fax: '(555) 010-0199' });
  flow.answer = (url, body) => keeps(flow, body);
  await enter('phone');
  assert.deepEqual([saved(), boxesOf(flow), flow.one('#done').text, asksToStay()],
    [[{ address: null, phone: '(555) 010-0177', fax: null }], ['900 New Street', '(555) 010-0177', '(555) 010-0199'], 'Saved.', false]);
  type(flow, 'fax', '1');
  assert.equal(flow.one('#done').text, '', 'typed on: what stands there is no longer what was saved');
  type(flow, 'fax', '(555) 010-0199');
  assert.equal(asksToStay(), false, 'typed back: nothing is left to save');
  // Enter in the address is a new line
  await enter('address');
  assert.equal(saved().length, 1);
  // kept, and its answer lost: what is in force is not known until it is read, so the old number typed back is sent
  const lost = (url, body) => { keeps(flow, body); return 'offline'; };
  flow.answer = lost;
  type(flow, 'phone', '(555) 010-0155');
  await enter('phone');
  assert.deepEqual([flow.said('practiceError') !== '', flow.one('#done').text, asksToStay()], [true, '', true]);
  type(flow, 'phone', '(555) 010-0177');
  assert.equal(asksToStay(), true);
  await enter('phone');
  assert.equal(saved().at(-1).phone, '(555) 010-0177');
  // read again it is in force: nothing is typed any more, and the next Save leaves what another window set since
  await at('');
  await at('#practice');
  assert.deepEqual([boxesOf(flow)[1], flow.one('#done').text, asksToStay()], ['(555) 010-0177', '', false]);
  keeps(flow, { phone: '(555) 010-0188' });
  flow.answer = (url, body) => keeps(flow, body);
  type(flow, 'fax', '2');
  await enter('fax');
  assert.deepEqual([saved().at(-1), boxesOf(flow).slice(1)], [{ address: null, phone: null, fax: '2' }, ['(555) 010-0188', '2']]);
  // no longer an owner, met at the read and at the Save: what is typed can never be saved, and nobody is asked about it
  type(flow, 'fax', '3');
  await at('');
  flow.kept.may_change = false;
  await at('#practice');
  assert.deepEqual([flow.all('.field').length, asksToStay()], [0, false]);
  flow.kept.may_change = true;
  await at('');
  await at('#practice');
  type(flow, 'fax', '4');
  flow.answer = () => ({ status: 403, body: { error: 'Owners only.', details: { refusal: 'owners_only' } } });
  await enter('fax');
  assert.deepEqual([flow.said('practiceError'), boxesOf(flow)[2], asksToStay()], ['Owners only.', '2', false]);
  type(flow, 'fax', '5');
  D.endAll('test');
  assert.equal(asksToStay(), false, 'an ended session holds nothing of it');
});

test('a loss is said behind what the box says already: neither another loss nor a recording that is not arriving goes unsaid', async () => {
  const flow = await atPractice();
  await at('');
  D.tellLoss('The first.');
  D.tellLoss('The second.');
  D.tellLoss('The first.');
  assert.deepEqual([flow.said('listError'), D.page.notice, flow.status.textContent], ['The first. The second.', 'The first. The second.', 'The first.']);
  await at(`#d/${DICTATION_ID}`);
  assert.equal(D.page.notice, '', 'until they leave the screen');
  // but never behind words that were taken away again
  await at('#practice');
  type(flow, 'fax', '1');
  for (const answer of [() => NOT_PRINTABLE, (url, body) => keeps(flow, body)]) {
    flow.answer = answer;
    press(flow, doing('save-practice'));
    await settle(20);
  }
  D.tellLoss('The third.');
  assert.equal(flow.said('practiceError'), 'The third.');
  // a Save is out, a dictation goes on, and the connection drops for both
  type(flow, 'phone', '(555) 010-0177');
  flow.answer = () => ({ hold: true });
  enterIn(flow, 'phone');
  await settle(20);
  const serve = respond;
  respond = (url, init) => (/\/segments$/.test(url) ? 'offline' : serve(url, init));
  flow.detail = { id: DICTATION_ID, client_key: START_KEY, state: 'recording', template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' },
    segments: [], times: {}, held: false };
  await at(`#d/${DICTATION_ID}`);
  const node = FakeNode.made.at(-1);
  node.feed(tone(48000, 0.6));
  D.talkDown();
  node.feed(tone(48000, 20));  // the first piece is sealed at 15 s and cannot be sent
  await settle(20);
  assert.equal(flow.said('dictateError'), D.UNSENT_TEXT);
  heldOut(theSave).release('offline');
  await settle(20);
  assert.equal(flow.said('dictateError'), `${D.UNSENT_TEXT} ${D.NOT_SAVED_TEXT}`);
  D.endAll('test');
});

test('the letterhead stands over the document as it prints; one that changed is read before a signature', async () => {
  const flow = await opened(signable({ letterhead: LETTERHEAD }));
  assert.equal(flow.one('.paper').children[0], flow.one('.paper .letterhead'), 'first on the page');
  assert.deepEqual(headOf(flow.one('.paper .letterhead')), [LETTERHEAD.practice, ...LETTERHEAD.lines]);
  press(flow, '#signButton');
  const changed = 'The document has changed since this page was drawn. Look at it again.';
  flow.answer = () => {
    Object.assign(flow.detail.review, { shown_sha256: OTHER_DIGEST,
      letterhead: { ...LETTERHEAD, lines: ['200 Synthetic Way'] } });
    return { status: 409, body: { error: changed, details: { refusal: 'changed' } } };
  };
  click({ action: 'sign-go' });
  await settle(20);
  assert.deepEqual([flow.said(), D.page.screen, headOf(flow.one('.paper .letterhead'))],
    [changed, 'note', [LETTERHEAD.practice, '200 Synthetic Way']]);
  press(flow, '#signButton');
  click({ action: 'sign-go' });
  await settle(20);
  assert.equal(sent().at(-1)[1].shown_sha256, OTHER_DIGEST, 'the one now drawn is the one signed');
  D.endAll('test');
});

const SIGNED_TEXT = 'Letter\nDate of service: 14 Jan 2027\n\nDear Dr. Rivera, 5 \u00b0C <b>& more</b>.';
// each way Copy text can end: the server's answer, the browser's clipboard, what is copied and what is said
const COPIES = [['copied', { text: SIGNED_TEXT }, 'takes it', [SIGNED_TEXT], D.COPIED_TEXT],
  ['refused by the browser', { text: SIGNED_TEXT }, 'refuses', [], D.NOT_COPIED_TEXT],
  ['a browser without a clipboard', { text: SIGNED_TEXT }, '', [], D.NOT_COPIED_TEXT],
  ['a text that is not the one signed', { status: 409, html: true }, 'takes it', [], D.NOT_READ_TEXT],
  ['a document that is gone', { status: 404, html: true }, 'takes it', [], D.NOT_READ_TEXT],
  ['a page instead of the text', { status: 200, html: true }, 'takes it', [], D.NOT_READ_TEXT],
  ['no connection', 'offline', 'takes it', [], D.NOT_READ_TEXT]];
// a browser's own: what it is given may still be on its way, and comes as the type it is named by; `asked`, each time
class ClipboardItem { constructor(parts) { this.parts = parts; } }
globalThis.ClipboardItem = ClipboardItem;
function clipboardOf(kind, copied, asked) {
  return kind ? { write: async ([item]) => {
    asked.push(Object.keys(item.parts));
    if (kind === 'refuses') throw new Error('NotAllowedError');
    const part = await item.parts['text/plain'];
    assert.equal(part.type, 'text/plain');
    copied.push(await part.text());
  } } : undefined;
}
async function signedLetter() {
  const flow = await opened({ ...signable(), state: 'signed', review: { signed: true, type: LETTER },
    times: { signed: 'Signed 14 Jan 2027, 9:30 PM PST', deletion: 'The recording is deleted on 13 Feb 2027' } });
  assert.deepEqual(textsOf(flow.one('.downloads').children.filter(child => child.tag)),
    ['Download PDF', 'Download Word', 'Copy text', '']);
  return flow;
}
const textReads = () => requests.filter(({ url }) => url === `/signed/${DICTATION_ID}/text`).length;

test('Copy text puts the signed text on the clipboard exactly as it was signed, or says plainly why not', async () => {
  for (const [name, answer, clipboard, wanted, words] of COPIES) {
    const flow = await signedLetter();
    const copied = [];
    const asked = [];
    const serve = respond;
    D.env.clipboard = () => clipboardOf(clipboard, copied, asked);
    respond = (url, init) => (url === `/signed/${DICTATION_ID}/text` ? answer : serve(url, init));
    press(flow, doing('copy-text'));
    assert.deepEqual(asked, clipboard ? [['text/plain']] : [], 'the clipboard is asked at the press itself');
    press(flow, doing('copy-text'), 2);  // the second click of a double click
    await settle(20);
    assert.deepEqual([copied, flow.one('#done').text, D.page.screen, textReads()], [wanted, words, 'signed', 1], name);
    D.endAll('test');
  }
  // an answer that comes once they are elsewhere says nothing there, and an ended session draws nothing
  const left = await signedLetter();
  const serve = respond;
  const kept = { letterhead: LETTERHEAD, may_change: true, ...DETAILS };
  respond = (url, init) => (url.endsWith('/text') ? { hold: true }
    : url.endsWith('-details') ? { status: 200, body: kept } : serve(url, init));
  press(left, doing('copy-text'));
  await settle(20);
  await at('#practice');
  heldOut(url => url.endsWith('/text')).release({ status: 404, html: true });
  await settle(20);
  assert.equal(left.one('#done').text, '');
  D.endAll('test');
  // two documents, the first one's text the later to come: what was asked for last is what is on the clipboard
  const two = await signedLetter();
  const copied = [];
  const answers = respond;
  D.env.clipboard = () => clipboardOf('takes it', copied, []);
  respond = (url, init) => (url === `/signed/${DICTATION_ID}/text` ? { hold: true }
    : url === `/signed/${OTHER_ID}/text` ? { text: 'The second' } : answers(url, init));
  press(two, doing('copy-text'));
  await settle(20);
  Object.assign(two.detail, { id: OTHER_ID });
  await at(`#d/${OTHER_ID}`);
  press(two, doing('copy-text'));
  await settle(20);
  heldOut(url => url.endsWith('/text')).release({ text: 'The first' });
  await settle(20);
  assert.deepEqual([copied, two.one('#done').text], [['The second'], D.COPIED_TEXT]);
  // twice on one screen: the first press, answered last, says nothing over what the second one did
  let texts = 0;
  respond = (url, init) => (url === `/signed/${OTHER_ID}/text` ? ((texts += 1) === 1 ? { hold: true } : { text: 'The third' }) : answers(url, init));
  press(two, doing('copy-text'));
  await settle(20);
  press(two, doing('copy-text'));
  await settle(20);
  heldOut(url => url.endsWith('/text')).release({ status: 404, html: true });
  await settle(20);
  assert.deepEqual([copied, two.one('#done').text], [['The second', 'The third'], D.COPIED_TEXT]);
  D.endAll('test');
  const ended = await signedLetter();
  respond = url => (url.endsWith('/text') ? { status: 401, body: { error: 'signed_out', reason: 'idle' } } : {});
  press(ended, doing('copy-text'));
  await settle(20);
  assert.equal(ended.screen.main.innerHTML, '');
  D.endAll('test');
});

test('the signed documents\' page: its script shows Copy text, and asks for a text at the press alone', async () => {
  const script = fs.readFileSync(path.join(STATIC, 'signed.js'), 'utf8');
  for (const [name, answer, clipboard, wanted, words] of COPIES) {
    const copied = [];
    const asked = [];
    const written = [];
    const rows = [DICTATION_ID, OTHER_ID].map(id => ({
      hidden: true, dataset: { copy: `/signed/${id}/text` }, nextElementSibling: { textContent: '' },
      addEventListener(event, act) { this[event] = detail => act({ detail }); } }));
    const fetchText = async (url, init) => {
      asked.push([url, init.cache]);
      if (answer === 'offline') throw new TypeError('Failed to fetch');
      return fakeResponse(url, answer);
    };
    vm.runInNewContext(script, { document: { querySelectorAll: selector => (selector === '[data-copy]' ? rows : []) },
      navigator: { clipboard: clipboardOf(clipboard, copied, written) }, ClipboardItem, Blob, fetch: fetchText });
    assert.deepEqual([rows.map(row => row.hidden), asked], [[false, false], []], 'nothing is read until asked for');
    rows[1].click(1);
    assert.deepEqual(written, clipboard ? [['text/plain']] : [], 'the clipboard is asked at the press itself');
    rows[1].click(2);
    await settle();
    assert.deepEqual([asked, copied, rows.map(row => row.nextElementSibling.textContent)],
      [[[`/signed/${OTHER_ID}/text`, 'no-store']], wanted, ['', words]], name);
  }
  // two rows pressed, the first one's text the later to come: the clipboard holds the last, and only its row says so
  const copied = [];
  const later = [];
  const rows = ['first', 'last'].map(id => ({ hidden: true, dataset: { copy: id }, nextElementSibling: { textContent: '' },
    addEventListener(event, act) { this[event] = detail => act({ detail }); } }));
  vm.runInNewContext(script, { document: { querySelectorAll: () => rows }, navigator: { clipboard: clipboardOf('takes it', copied, []) },
    ClipboardItem, Blob, fetch: url => (url === 'last' ? Promise.resolve(fakeResponse(url, { text: url }))
      : new Promise(answer => later.push(() => answer(fakeResponse(url, { text: url }))))) });
  const said = () => rows.map(row => row.nextElementSibling.textContent);
  rows[0].click(1);
  rows[1].click(1);
  await settle();
  assert.deepEqual([copied, said()], [['last'], ['', D.COPIED_TEXT]]);
  later.pop()();
  await settle();
  assert.deepEqual([copied, said()], [['last'], ['', D.COPIED_TEXT]]);
  rows[0].click(1);
  assert.deepEqual(said(), ['', ''], 'what was said of the last copy goes at the next press');
});

test('the list drawn again keeps the keyboard on its row, though a link in another row leads to the same document', () => {
  const [first, added] = [DICTATION_ID, OTHER_ID];
  const root = dom(D.listView({ dictations: [
    { id: added, state: 'review', template: { name: 'Addendum' }, times: {}, adds_to: { id: first, name: 'Letter', signed: 'then' }, addenda: [] },
    { id: first, state: 'signed', template: { name: 'Letter' }, times: {}, adds_to: null, addenda: [{ id: added, signed: 'now' }] }] }));
  const buttons = root.all('[data-action="open"]');
  assert.equal(buttons.length, 4);
  for (const button of buttons) {  // the page finds it again by all its data (focusBack)
    const own = Object.entries(dataOf(button)).map(([key, value]) => `[data-${key}="${value}"]`).join('');
    assert.deepEqual(root.all(own).length, 1, own);
  }
});

test('while the practice must keep all its records no screen offers Discard', () => {
  const words = { transcript: { machine: null, doctor: { text: 'The cecum.' } }, failure_kind: 'failed' };
  for (const held of [false, true]) {
    const detail = { ...signable(), ...words, held };
    D.page.shell = { ...SHELL, visit: VISIT };
    const visits = [['paused', 32000], ['paused', 0], ['full', 32000], ['refused', 32000]].map(([state, size]) => {
      const visit = Object.assign(new D.Visit({ id: DICTATION_ID, segments: size ? [{ index: 1, size }] : [] }), { state });
      const drawn = D.visitView(visit, detail);
      const says = held ? size > 0 && D.NOT_WANTED_HELD_TEXT : D.NOT_WANTED_TEXT;
      assert.deepEqual(textsOf(dom(drawn).all('.note')).filter(line => line.startsWith('Somebody')), says ? [says] : [], `${state}, ${size}`);
      return drawn;
    });
    for (const drawn of [D.dictateView({ ...SHELL, held }, { name: '' }), D.dictateView({ ...SHELL, held: !held }, { resume: detail }),
      D.statusView(detail, 'Transcribing'), D.wordsView(detail, 'The cecum.', []), D.chooseView(detail, SHELL), D.failedView(detail, SHELL),
      D.reviewView(detail, SHELL), ...visits]) {
      assert.equal(dom(drawn).all('[data-action="discard"]').length, held ? 0 : 1, drawn.slice(0, 80));
      assert.ok(!held || dom(drawn).all('[data-action="list"]').length === 1, `a way back: ${drawn.slice(0, 80)}`);
    }
  }
  // nor does a sentence advise it: why something failed, with the words confirmed or not, and why a recording stopped
  const failures = [...Object.keys(D.NOTE_FAILURES), ...Object.keys(D.TRANSCRIPTION_FAILURES), 'one-nobody-knows'];
  for (const failure_kind of failures) {
    for (const transcript of [words.transcript, { machine: null, doctor: null }]) {
      const said = dom(D.failedView({ ...signable(), transcript, failure_kind, held: true }, SHELL)).text;
      assert.doesNotMatch(said, /discard/i, failure_kind);
    }
  }
  for (const sentence of [D.CAP_TEXT, D.FULL_TEXT]) assert.doesNotMatch(sentence, /discard/i);
});

test('a hold set or released since the page was loaded is known by the next read, of the list or of a dictation', async () => {
  const flow = await opened();
  const offered = async () => {
    await at('#new');
    return ['discard', 'list'].map(action => flow.all(doing(action)).length);
  };
  assert.deepEqual(await offered(), [1, 0]);
  for (const [place, tell] of [[`#d/${DICTATION_ID}`, held => { flow.detail.held = held; }], ['', held => { flow.held = held; }]]) {
    for (const held of [true, false]) {
      tell(held);
      await at(place);
      assert.deepEqual(await offered(), held ? [0, 1] : [1, 0], `${place || 'the list'}, ${held}`);
    }
  }
  D.endAll('test');
});

test('a hold set while a step runs takes Discard off its screen, and a refusal said there stays', async () => {
  const words = CONTRACT.sentences.discard_on_hold;
  for (const [state, job] of [['transcribing', null], ['writing', { kind: 'write_note', state: 'running' }]]) {
    const flow = await opened({ ...signable(), state, held: false, processing: { job, waits: false, responding: true } });
    flow.answer = () => ({ status: 409, body: { error: words } });
    press(flow, doing('discard'));
    click({ action: 'discard-go' });
    await settle(20);
    assert.deepEqual([flow.all(doing('discard')).length, flow.said('statusError')], [1, words]);
    flow.detail.held = true;
    timers.advance(12000);
    await settle(20);
    assert.deepEqual([D.page.screen, flow.all(doing('discard')).length, flow.all(doing('list')).length, flow.said('statusError')], ['status', 0, 1, words], state);
    D.endAll('test');
  }
});

test('a letter and a schedule are said not to go to coding, before they are signed and after', () => {
  const words = type => D.signText(signable({ type }).review).split('PDF and Word. ')[1];
  const opened = ' Your practice opens it in CPT Studio, under Signed documents.';
  assert.equal(words(LETTER), `A letter is not sent to coding.${opened}`);
  assert.equal(words({ ...LETTER, kind: 'schedule' }), `A schedule is not sent to coding.${opened}`);
  assert.equal(words({ ...LETTER, kind: 'visit' }), `This document is not sent to coding.${opened}`);
  assert.equal(words(COLONOSCOPY), 'It then goes to CPT coding.');
  const signed = (type, more = {}) => dom(D.signedView({ id: DICTATION_ID, state: 'signed', review: { signed: true, type },
    times: { signed: 'Signed 14 Jan 2027, 9:30 PM PST', deletion: 'The recording is deleted on 13 Feb 2027' }, coded_document: null, coding_waits: false, ...more }));
  const letter = signed(LETTER, { coding_waits: true });
  assert.equal(letter.one('h1').text, 'Referral or results letter');
  assert.equal(letter.one('.signed-at').text, 'Signed 14 Jan 2027, 9:30 PM PST');
  assert.match(letter.text, /A letter is not sent to coding\. Your practice opens it in CPT Studio, under Signed documents\.The recording is deleted on 13 Feb 2027\./);
  assert.doesNotMatch(letter.text, /CPT coding|uploads/);
  assert.deepEqual(letter.all('.downloads a').map(link => [link.text, link.attr('href')]),
    [['Download PDF', `/api/dictations/${DICTATION_ID}/files/pdf`], ['Download Word', `/api/dictations/${DICTATION_ID}/files/docx`]]);
  // a coded one leads to its document in CPT Studio, or says that its coding waits for the practice's uploads
  for (const type of [COLONOSCOPY, { id: 'an-earlier-release' }]) {  // the document made from it says so, whatever its kind does
    assert.equal(signed(type, { coded_document: SECOND_ID }).one(`a[href="/#doc/${SECOND_ID}"]`).text, 'Sent to CPT coding: open it in CPT Studio');
  }
  const coded = signed(COLONOSCOPY, { coded_document: SECOND_ID });
  assert.equal(coded.one(`a[href="/#doc/${SECOND_ID}"]`).text, 'Sent to CPT coding: open it in CPT Studio');
  const waiting = signed(COLONOSCOPY, { coding_waits: true });
  assert.equal(waiting.one('#codingWaits').text, D.CODING_WAITS_TEXT);
  assert.doesNotMatch(waiting.text, /Sent to CPT coding/);
});

test('the Sign box signs the drawing it was opened on or nothing: not one drawn behind it, nor one of another dictation', async () => {
  const flow = await opened(signable());
  // a change was taken and the read after it failed: the old drawing stands until the next read
  let reading = 'offline';
  const serve = respond;
  respond = (url, init) => (reading && init.method !== 'POST' && url.endsWith(DICTATION_ID) ? reading : serve(url, init));
  type(flow, 'askText', 'Move the plan up');
  press(flow, doing('ask'));
  await settle(20);
  Object.assign(flow.detail.review, { revision: 6, shown_sha256: OTHER_DIGEST });
  press(flow, '#signButton');
  assert.equal(flow.signDialog.open, true);
  reading = null;
  timers.advance(12000);  // that read comes while the box is open
  await settle(20);
  click({ action: 'sign-go' });
  await settle(20);
  assert.deepEqual([flow.said(), sent().filter(([route]) => route === 'sign')], [D.REDRAWN_TEXT, []]);
  press(flow, '#signButton');
  click({ action: 'sign-go' });
  await settle(20);
  assert.deepEqual(sent().at(-1), ['sign', { draft: 2, revision: 6, shown_sha256: OTHER_DIGEST, passkey: null }], 'the way on: read it again, and press Sign');
  D.endAll('test');
  // each of the three values names the drawing: another draft or revision that would print alike is another drawing too
  for (const more of [{ draft: 3 }, { revision: 6 }, { shown_sha256: OTHER_DIGEST }]) {
    const other = await opened(signable());
    press(other, '#signButton');
    Object.assign(D.page.dictation.review, more);
    click({ action: 'sign-go' });
    await settle(20);
    assert.deepEqual([other.said(), sent()], [D.REDRAWN_TEXT, []], JSON.stringify(more));
    D.endAll('test');
  }
  // Back, and another document opened, while the box of the first one stood
  const left = await opened(signable());
  press(left, '#signButton');
  const asked = D.page.signing;
  await at('');
  assert.equal(left.signDialog.open, false, 'a navigation closes the box');
  left.detail = { ...signable({ shown_sha256: OTHER_DIGEST }), id: SECOND_ID };
  await at(`#d/${SECOND_ID}`);
  D.page.signing = asked;  // as if the box had stayed
  click({ action: 'sign-go' });
  await settle(20);
  assert.deepEqual(sent(), []);
  D.endAll('test');
});

test('one request about a document at a time: Sign waits for an act and an act for the Sign, each saying why', async () => {
  const flow = await opened(signable());
  flow.answer = () => ({ hold: true });
  press(flow, '#line-N1');
  type(flow, 'edit0', 'Screening.');
  press(flow, doing('save-edit'));
  await settle();
  assert.ok(flow.all('.paper textarea, .paper input, #askText').every(box => box.attr('readonly') !== null), 'no box takes typing the next drawing would lose');
  for (const selector of ['#signButton', '#rewrite-again', '#line-N2', doing('save-edit'), doing('cancel-edit')]) {
    press(flow, selector);
    assert.deepEqual([flow.said(), flow.signDialog.open, flow.one('.panel'), D.page.editing.value], [D.SAVING_TEXT, false, null, ['Screening.']], selector);
  }
  await settle();
  assert.equal(sent().length, 1, 'nothing else is sent meanwhile');
  held.shift().release({ status: 200, body: {} });
  await settle(20);
  press(flow, '#signButton');
  click({ action: 'sign-go' });
  await settle();
  assert.equal(flow.one('#signButton').text, 'Signing…');
  for (const selector of ['#line-N1', doing('ask'), doing('discard')]) {
    press(flow, selector);
    assert.deepEqual([flow.said(), flow.one('.editor'), flow.discardDialog.open], [D.SIGNING_TEXT, null, false], selector);
  }
  await settle();
  assert.deepEqual(sent().map(([route]) => route), ['note', 'sign']);
  held.shift().release({ status: 409, body: { error: 'The document changed.', details: { refusal: 'changed' } } });
  await settle(20);
  assert.deepEqual([flow.said(), flow.one('#signButton').text], ['The document changed.', 'Sign']);
  D.endAll('test');
});

test('an answer that comes after the doctor went elsewhere draws nothing there; the same document opened again is held until it is answered', async () => {
  for (const [route, words] of [['note', D.SAVING_TEXT], ['sign', D.SIGNING_TEXT]]) {
    const flow = await opened(signable());
    flow.answer = () => ({ hold: true });
    if (route === 'sign') {
      press(flow, '#signButton');
      click({ action: 'sign-go' });
    } else {
      press(flow, '#line-N1');
      type(flow, 'edit0', 'Screening.');
      press(flow, doing('save-edit'));
    }
    await settle();
    await at('');  // his list, while the answer is out
    const list = flow.screen.main.innerHTML;
    assert.match(list, /Your dictations/);
    await at(`#d/${DICTATION_ID}`);
    assert.deepEqual([D.page.screen, flow.said()], ['note', words], 'opened again: said why it waits');
    assert.notEqual(flow.one('#askText').attr('readonly'), null);
    for (const selector of ['#line-N2', doing('ask')]) press(flow, selector);
    await settle();
    assert.deepEqual([sent().length, flow.said()], [1, words]);
    flow.detail.review.note.title = 'As the answer left it';
    held.shift().release({ status: 200, body: {} });
    await settle(20);
    assert.equal(flow.one('#docTitle').text, 'As the answer left it', 'and drawn again once it is answered');
    // another act, answered while the list is on the screen: the list stays
    press(flow, '#line-N2');
    type(flow, 'edit0', 'None.');
    press(flow, doing('save-edit'));
    await settle();
    await at('');
    const now = flow.screen.main.innerHTML;
    const before = requests.length;
    held.shift().release({ status: 200, body: {} });
    await settle(20);
    assert.deepEqual([flow.screen.main.innerHTML === now, requests.length, D.page.screen], [true, before, 'list']);
    assert.equal(D.onBeforeUnload({ preventDefault() {} }), undefined, 'what he typed for it was kept by the server');
    await at(`#d/${DICTATION_ID}`);
    assert.equal(flow.one('.editor'), null);
    D.endAll('test');
  }
});

// The words' screen: heard and not yet confirmed.
const heardWords = () => ({ ...needsYou(), state: 'transcribed', review: null,
  transcript: { machine: { text: 'The secum.', words: [] }, doctor: null, machine_sha256: 'c'.repeat(64) } });
const asksToStay = () => D.onBeforeUnload({ preventDefault() {} }) === '';

test('what he typed and did not send is kept while he is elsewhere, for its own dictation alone, and he is asked before he leaves the site', async () => {
  for (const [name, detail, box, begin] of [['an open editor', needsYou(), 'edit0', flow => press(flow, '#line-N1')],
    ['a change to ask for', needsYou(), 'askText', () => {}], ['the words corrected', heardWords(), 'fixText', () => {}]]) {
    const flow = await opened(detail);
    const first = flow.detail;
    begin(flow);
    assert.equal(asksToStay(), false, `${name}: nothing typed yet`);
    type(flow, box, 'Typed, not sent.');
    await at('');
    assert.equal(asksToStay(), true, `${name}: on his list too`);
    flow.detail = { ...signable(), id: SECOND_ID };
    await at(`#d/${SECOND_ID}`);
    assert.deepEqual([flow.one('.editor'), flow.one('#askText').text, asksToStay()], [null, '', true], `${name}: never in another document`);
    press(flow, '#signButton');
    assert.equal(flow.signDialog.open, true, `${name}: which it does not hold back`);
    click({ action: 'sign-cancel' });
    flow.detail = first;
    await at(`#d/${DICTATION_ID}`);
    assert.deepEqual([flow.one(`#${box}`).text, flow.said(D.ERROR_BOXES[D.page.screen])], ['Typed, not sent.', ''], `${name}: back in its box`);
    // a Discard takes it along
    press(flow, doing('discard'));
    click({ action: 'discard-go' });
    await settle(20);
    assert.deepEqual([hash.value, asksToStay()], ['', false], `${name}: discarded`);
    await at('');
    assert.equal(asksToStay(), false, name);
    // and so does the end of the session
    flow.detail = detail;
    await at(`#d/${DICTATION_ID}`);
    begin(flow);
    type(flow, box, 'Typed, not sent.');
    await at('');
    D.endAll('test');
    assert.deepEqual([D.page.aside.size, asksToStay()], [0, false], `${name}: wiped with the session`);
  }
  // back where the document has moved on: what has no place any more is said
  const flow = await opened();
  press(flow, '#line-N1');
  type(flow, 'edit0', 'Typed, not sent.');
  type(flow, 'askText', 'Move the plan up');
  await at('');
  Object.assign(flow.detail, { state: 'signed', review: { signed: true, type: COLONOSCOPY } });
  await at(`#d/${DICTATION_ID}`);
  assert.equal(flow.said('signedError'), `${D.EDIT_LOST_TEXT} “Typed, not sent.”, “Move the plan up”`);
  assert.equal(asksToStay(), false, 'said once, and not asked about for ever');
  D.endAll('test');
});

test('a screen being left takes no typing: what comes while the next document loads is put into neither', async () => {
  const flow = await opened(signable());
  const serve = respond;
  respond = (url, init) => (url.endsWith(SECOND_ID) ? { hold: true } : serve(url, init));
  hash.value = `#d/${SECOND_ID}`;
  const routing = D.route();
  await settle();
  const box = flow.one('#askText');
  assert.notEqual(box.attr('readonly'), null);
  box.attrs.value = 'Too late';
  D.onInput({ target: targetOf(box) });
  heldOut(url => url.endsWith(SECOND_ID)).release({ status: 200, body: { ...signable(), id: SECOND_ID } });
  await routing;
  await settle(20);
  assert.deepEqual([flow.one('#askText').text, flow.one('#askText').attr('readonly')], ['', null]);
  D.endAll('test');
});

// Each act whose answer can be lost: what he does, what the server then holds, and that the page shows it done.
const ROW = ['Rectum', '4 mm', 'Forceps'];
const LOST_ACTS = [
  ['a row added', needsYou, flow => { press(flow, '#add-T2'); ROW.forEach((cell, index) => type(flow, `edit${index}`, cell)); }, 'save-edit',
    ({ review }) => { review.note.sections[1].rows.push(rowOf('D6', ROW, [])); review.revision += 1; },
    flow => assert.deepEqual([flow.one('.editor'), flow.all('#section-T2 tbody tr').length, flow.focus()], [null, 2, 'line-D6'])],
  ['a line changed', needsYou, flow => { press(flow, '#line-N1'); type(flow, 'edit0', 'Screening  colonoscopy.'); }, 'save-edit',
    ({ review }) => { review.note.sections[0].lines[0].text = 'Screening colonoscopy.'; review.revision += 1; },
    flow => assert.deepEqual([flow.one('.editor'), textsOf([flow.one('#line-N1')])[0]], [null, 'Screening colonoscopy.'])],
  ['a heading put in', needsYou, flow => { press(flow, '#line-N2'); press(flow, doing('edit', { what: 'part', id: 'N2' })); type(flow, 'edit0', 'Past  history'); }, 'save-edit',
    ({ review }) => { const [first] = review.note.sections; review.note.sections.splice(1, 0, sectionOf('T46', 'Past history', 'text', { lines: first.lines.splice(1) })); review.revision += 1; },
    flow => assert.deepEqual([flow.one('.editor'), textsOf(flow.all('.paper h3')).slice(0, 2)], [null, ['INDICATION', 'PAST HISTORY']])],
  ['a line taken out', needsYou, flow => { press(flow, '#line-N1'); type(flow, 'edit0', 'Half a word'); }, 'remove-line',
    ({ review }) => { review.note.sections[0].lines.shift(); review.revision += 1; },
    flow => assert.deepEqual([flow.one('.editor'), flow.one('#line-N1')], [null, null])],
  ['a change asked for', needsYou, flow => type(flow, 'askText', 'Move  the plan up'), 'ask',
    detail => Object.assign(detail, { state: 'writing', review: { ...detail.review, asked: 'Move the plan up' }, processing: { job: { kind: 'fix_note' }, responding: true } }),
    flow => assert.equal(flow.one('#statusWords').text, 'Making your change')],
  ['the words confirmed', heardWords, flow => type(flow, 'fixText', 'The cecum.'), 'confirm-words',
    detail => Object.assign(detail, { state: 'writing', transcript: { ...detail.transcript, doctor: { text: 'The cecum.', segments: [] } }, processing: { job: { kind: 'write_note' }, responding: true } }),
    flow => assert.equal(flow.one('#statusWords').text, 'Writing the document')],
  ['a signature', signable, flow => press(flow, '#signButton'), null,
    detail => Object.assign(detail, { state: 'signed', review: { signed: true, type: COLONOSCOPY } }), () => assert.equal(D.page.screen, 'signed')],
];

test('an act whose answer was lost is found by the next read: never said to have failed when it was done, and never done twice', async () => {
  for (const [name, start, begin, action, carry, shown] of LOST_ACTS) {
    const go = flow => (action ? press(flow, doing(action)) : click({ action: 'sign-go' }));
    const said = flow => flow.said(D.ERROR_BOXES[D.page.screen]);
    for (const failing of [0, 1]) {  // the read after it answers, or fails too and is made again by itself
      const flow = await opened(start());
      begin(flow);
      flow.answer = () => { carry(flow.detail); return 'offline'; };
      const serve = respond;
      let left = failing;
      respond = (url, init) => (init.method !== 'POST' && url.endsWith(DICTATION_ID) && left-- > 0 ? 'offline' : serve(url, init));
      go(flow);
      await settle(30);
      if (failing) {
        assert.ok(said(flow), `${name}: not known yet, so it is said`);
        timers.advance(12000);
        await settle(30);
      }
      assert.deepEqual([said(flow), sent().length, asksToStay()], ['', 1, false], `${name}, ${failing} reads failed`);
      if (!failing || name !== 'a row added') shown(flow);
      else assert.deepEqual([flow.one('.editor'), flow.all('#section-T2 tbody tr').length], [null, 2]);
      D.endAll('test');
    }
    // lost on the way there: it is said, what he typed stands, and he can send it again
    const flow = await opened(start());
    begin(flow);
    flow.answer = () => 'offline';
    go(flow);
    await settle(30);
    assert.ok(said(flow), `${name}: said`);
    assert.equal(asksToStay(), Boolean(action), `${name}: kept`);
    if (!action) press(flow, '#signButton');
    go(flow);
    await settle(30);
    assert.equal(sent().length, 2, `${name}: sent again`);
    assert.deepEqual(sent()[0], sent()[1], name);
    D.endAll('test');
  }
});

test('the words are confirmed one request at a time: they take no typing meanwhile, and a refusal leaves them as he typed them', async () => {
  const flow = await opened(heardWords());
  type(flow, 'fixText', 'The cecum.');
  flow.answer = () => ({ hold: true });
  press(flow, doing('confirm-words'));
  await settle();
  assert.notEqual(flow.one('#fixText').attr('readonly'), null);
  press(flow, doing('confirm-words'));
  press(flow, doing('discard'));
  await settle();
  assert.deepEqual([sent(), flow.said('wordsError'), flow.discardDialog.open],
    [[['transcript', { text: 'The cecum.', machine_sha256: 'c'.repeat(64), plays: 0 }]], D.CONFIRMING_TEXT, false]);
  assert.deepEqual(bodyProblems('transcript', sent()[0][1]), []);
  held.shift().release(BUSY_503);
  await settle(20);
  assert.deepEqual([flow.said('wordsError'), flow.one('#fixText').text, flow.one('#fixText').attr('readonly')], [BUSY_503.body.error, 'The cecum.', null]);
  // a read he did not ask for never redraws the box he types in
  const box = flow.one('#fixText');
  await D.openDictation(DICTATION_ID, { poll: true });
  assert.ok(flow.one('#fixText') === box, 'the same box, not one drawn again');
  // confirmed in another window with other words: his are not in the document, and that is said
  Object.assign(flow.detail, { state: 'writing', transcript: { ...flow.detail.transcript, doctor: { text: 'The secum.', segments: [] } } });
  await D.openDictation(DICTATION_ID);
  assert.deepEqual([D.page.screen, flow.said('statusError'), asksToStay()], ['status', D.WORDS_LOST_TEXT, false]);
  D.endAll('test');
});

test('a choice changed while its Save is out is not taken for the one saved, and what is out for one document closes nothing in another', async () => {
  const flow = await opened(signable());
  flow.answer = () => {
    Object.assign(flow.detail.review.fields.at(-1), { value: 'medicare', shown: 'medicare' });
    return { hold: true };
  };
  press(flow, '#field-insurance');
  type(flow, 'edit0', 'medicare');
  press(flow, doing('save-edit'));
  await settle();
  type(flow, 'edit0', 'medicaid');  // a list can be changed at any time: no browser can hold one back
  held.shift().release({ status: 200, body: {} });
  await settle(20);
  assert.deepEqual([D.page.editing?.value, asksToStay()], [['medicaid'], true], 'still to be saved');
  press(flow, doing('cancel-edit'));
  // a document asked for anew, and another one opened meanwhile with its own list of kinds open
  press(flow, '#rewrite-again');
  press(flow, doing('write-as'));
  await settle();
  flow.detail = { ...signable(), id: SECOND_ID };
  await at(`#d/${SECOND_ID}`);
  press(flow, '#rewrite-other');
  heldOut(url => url.endsWith('/write-again')).release({ status: 200, body: {} });
  await settle(20);
  await D.openDictation(SECOND_ID);
  assert.ok(flow.one('.panel'), 'it stays open');
  D.endAll('test');
});

test('the second click of a double click on Discard never carries it out', async () => {
  const flow = await opened(signable());
  press(flow, doing('discard'));
  D.onClick({ detail: 2, target: { closest: () => ({ dataset: { action: 'discard-go' } }) } });
  await settle(20);
  assert.deepEqual([flow.discardDialog.open, sent()], [true, []]);
  D.onClick({ detail: 1, target: { closest: () => ({ dataset: { action: 'discard-go' } }) } });
  await settle(20);
  assert.deepEqual(sent().map(([route]) => route), ['discard']);
  D.endAll('test');
});

test('a table without rows is not drawn, as it does not print; the first row he adds is typed under its column titles', async () => {
  const detail = signable();
  detail.review.note.sections[1].rows = [];
  const flow = await opened(detail);
  assert.deepEqual([flow.one('#section-T2 table'), textsOf(flow.all('#section-T2 .paragraph'))], [null, ['It was retrieved.']]);
  press(flow, '#add-T2');
  assert.deepEqual([flow.all('#section-T2 thead th').map(cell => cell.text), flow.all('.editor label').map(label => label.text), flow.focus()],
    [['Location', 'Size', 'Removal'], ['Location', 'Size', 'Removal'], 'edit0']);
  press(flow, doing('cancel-edit'));
  assert.equal(flow.one('#section-T2 table'), null);
  D.endAll('test');
});

test('a table wider than the screen says so before it, and only then', async () => {
  const flow = await opened();
  assert.deepEqual(flow.all('.wide').map(hint => hint.attr('hidden')), flow.all('.table-scroll').map(() => ''), 'before each table, unseen until measured');
  const hints = [[900, 360], [360, 360], [361, 360]].map(([scrollWidth, clientWidth]) => ({ nextElementSibling: { scrollWidth, clientWidth } }));
  const every = flow.screen.doc.querySelectorAll;
  flow.screen.doc.querySelectorAll = selector => (selector === '#main .wide' ? hints : every(selector));
  await D.openDictation(DICTATION_ID);
  assert.deepEqual(hints.map(hint => hint.hidden), [false, true, true]);
  D.endAll('test');
});

test('a document opened again whose read is still out when its Sign answers shows the signature, never the older read', async () => {
  const flow = await opened(signable());
  flow.answer = () => ({ hold: true });
  press(flow, '#signButton');
  click({ action: 'sign-go' });
  await settle();
  await at('');
  const serve = respond;
  let slow = true;
  respond = (url, init) => {
    if (slow && init.method !== 'POST' && url.endsWith(DICTATION_ID)) {
      slow = false;
      return { hold: true };
    }
    return serve(url, init);
  };
  hash.value = `#d/${DICTATION_ID}`;
  const routing = D.route();
  await settle();
  const older = structuredClone(flow.detail);
  Object.assign(flow.detail, { state: 'signed', review: { signed: true, type: COLONOSCOPY } });
  heldOut(url => url.endsWith('/sign')).release({ status: 200, body: { state: 'signed' } });
  await settle(20);
  heldOut((url, method) => method === 'GET').release({ status: 200, body: older });
  await routing;
  await settle(20);
  assert.equal(D.page.screen, 'signed');
  D.endAll('test');
});

test('a Discard still out holds back its own document and no other; refused, the document is back with what he typed and its recording', async () => {
  const flow = await opened(signable());
  type(flow, 'askText', 'Move the plan up');
  press(flow, '#line-N1');
  type(flow, 'edit0', 'His own words.');
  flow.answer = () => ({ hold: true });
  press(flow, doing('discard'));
  click({ action: 'discard-go' });
  await settle();
  press(flow, doing('save-edit'));
  assert.deepEqual([flow.said(), sent().length], [D.DISCARDING_TEXT, 1]);
  held.shift().release({ status: 409, body: { error: 'This cannot be discarded now.' } });
  await settle(20);
  assert.equal(flow.said(), 'This cannot be discarded now.');
  assert.deepEqual([flow.one('#edit0').text, flow.one('#askText').text], ['His own words.', 'Move the plan up']);
  press(flow, doing('play-all'));
  await settle(20);
  assert.equal(FakeContext.made.at(-1).played.length, 1, 'Play still plays');
  press(flow, doing('cancel-edit'));
  type(flow, 'askText', '');
  // sent again, and he opens another document meanwhile: that one can be signed
  press(flow, doing('discard'));
  click({ action: 'discard-go' });
  await settle();
  const first = flow.detail;
  flow.detail = { ...signable(), id: SECOND_ID };
  await at(`#d/${SECOND_ID}`);
  press(flow, '#signButton');
  assert.equal(flow.signDialog.open, true);
  click({ action: 'sign-cancel' });
  flow.detail = first;
  await at(`#d/${DICTATION_ID}`);
  press(flow, '#signButton');
  assert.deepEqual([flow.signDialog.open, flow.said()], [false, D.DISCARDING_TEXT]);
  D.endAll('test');
});

test('a change he wrote and did not send is not left behind by a signature', async () => {
  const flow = await opened(signable());
  type(flow, 'askText', 'Move the plan up');
  press(flow, '#signButton');
  assert.deepEqual([flow.signDialog.open, flow.said(), flow.focus()], [false, D.ASK_OPEN_TEXT, 'askText']);
  type(flow, 'askText', ' ');
  press(flow, '#line-N1');
  press(flow, '#signButton');
  assert.deepEqual([flow.signDialog.open, flow.said()], [false, D.EDIT_OPEN_TEXT], 'nor one still in an open editor');
  press(flow, doing('cancel-edit'));
  press(flow, '#signButton');
  assert.equal(flow.signDialog.open, true);
  D.endAll('test');
});

test('Try again writes a failed document as the kind it has, even one the library no longer holds; one with no kind asks for it', async () => {
  const failed = template => ({ ...needsYou(), state: 'failed', failure_kind: 'busy', review: null, template });
  const flow = await opened(failed({ id: 'ortho.arthroscopy', version: 2, name: 'Arthroscopy report' }));
  assert.equal(flow.one('h1').text, 'Arthroscopy report');
  assert.equal(flow.one('select'), null);
  press(flow, doing('try-again'));
  await settle(20);
  assert.deepEqual(sent(), [['write-again', { template: 'ortho.arthroscopy', draft: null, revision: null }]], 'there is no document yet to name');
  const none = await opened(failed({ id: '', version: 0, name: '' }));
  assert.equal(none.one('h1').text, 'Dictation');
  press(none, doing('write-as'));
  assert.deepEqual([none.said('failedError'), sent()], [D.PICK_FIRST_TEXT, []]);
  type(none, 'newType', 'general.letter');
  press(none, doing('write-as'));
  await settle(20);
  assert.deepEqual(sent(), [['write-again', { template: 'general.letter', draft: null, revision: null }]]);
  D.endAll('test');
});

test('whatever stopped the writer, the doctor can write the document from the words they confirmed', async () => {
  const failed = (failure_kind, template = { id: 'ortho.arthroscopy', version: 2, name: 'Arthroscopy report' }) => (
    { ...needsYou(), state: 'failed', failure_kind, review: null, template });
  for (const [kind, [, again]] of Object.entries(D.NOTE_FAILURES)) {
    const flow = await opened(failed(kind));
    assert.match(flow.one('.screen').text, /You can also write it yourself: the words you confirmed become the document, and you go on from there\./, kind);
    assert.deepEqual(textsOf(flow.all('.actions button')), [...(again ? ['Try again'] : []), 'Write it yourself', 'Your dictations', 'Discard'], kind);
    assert.deepEqual(textsOf(flow.all('button.primary')), [again ? 'Try again' : 'Write it yourself'], `${kind}: the first thing to do stands out`);
    D.endAll('test');
  }
  const flow = await opened(failed('ceiling'));
  flow.answer = () => {
    Object.assign(flow.detail, { state: 'review', failure_kind: '', review: signable({ by_hand: true, can_sign: false, shown_sha256: '',
      open: { check: ['none'] }, check: { state: '', compared: false, typed: false, findings: [] } }).review });
    return { status: 200, body: { state: 'review' } };
  };
  press(flow, doing('by-hand'));
  await settle(20);
  assert.deepEqual(sent(), [['by-hand', { template: 'ortho.arthroscopy', draft: null, revision: null }]]);
  assert.deepEqual(bodyProblems('by_hand', sent()[0][1]), []);
  assert.equal(flow.one('#docTitle').text, 'Colonoscopy Report', 'the document is there at once: nothing is written for them');
  assert.match(flow.one('.notice.info').text, /^You are writing this document yourself\. It starts as the words you confirmed\./);
  assert.match(flow.one('#checkBox').text, /When the document is ready, have it checked against your words, or compare it with them yourself\./);
  assert.deepEqual(textsOf(flow.all('#checkBox button')), ['Check it', 'I compared it myself']);
  press(flow, doing('check-again'));
  await settle(20);
  assert.deepEqual(sent()[1], ['check-again', { draft: 2 }]);
  // a check that was asked for and not made is made again, in this document as in any other; a transcription that failed left no words
  const after = signable({ by_hand: true, can_sign: false, open: { check: ['failed'] }, check: { state: 'failed', compared: false, typed: false, findings: [] } });
  assert.deepEqual(textsOf(dom(D.reviewView(after, SHELL)).all('#checkBox button')), ['Check again', 'I compared it myself']);
  assert.equal(dom(D.failedView({ ...failed('failed'), transcript: { machine: null, doctor: null } }, SHELL)).one(doing('by-hand')), null);
  // a kind that was never known is chosen first, on either screen
  for (const [state, box] of [['failed', 'failedError'], ['choosing', 'chooseError']]) {
    const none = await opened({ ...failed('unknown', { id: '', version: 0, name: '' }), state });
    press(none, doing('by-hand'));
    assert.deepEqual([none.said(box), sent()], [D.PICK_FIRST_TEXT, []], state);
    type(none, 'newType', 'general.letter');
    press(none, doing('by-hand'));
    await settle(20);
    assert.deepEqual(sent(), [['by-hand', { template: 'general.letter', draft: null, revision: null }]], state);
  }
  D.endAll('test');
});

test('while someone must look at a send first, nothing that would send is offered; once they have, all of it is', async () => {
  const processing = waits => ({ job: { kind: 'write_note', state: 'unknown' }, speech_run: null, note_run: { state: 'unknown', outcome: 'unknown' }, waits, responding: true });
  for (const kind of ['unknown', 'reconcile']) {
    const failed = waits => ({ ...needsYou(), state: 'failed', failure_kind: kind, review: null, processing: processing(waits) });
    const flow = await opened(failed(true));
    assert.deepEqual([flow.one('.refusal').text, ...textsOf(flow.all('.actions button'))], [D.NOTE_FAILURES[kind][0], 'Write it yourself', 'Your dictations', 'Discard']);
    const after = await opened(failed(false));
    assert.deepEqual([after.one('.refusal').text, ...textsOf(after.all('.actions button'))], [D.NOTE_FAILURES.settled[0], 'Try again', 'Write it yourself', 'Your dictations', 'Discard']);
    press(after, doing('try-again'));
    await settle(20);
    assert.deepEqual(sent(), [['write-again', { template: after.detail.template.id, draft: null, revision: null }]]);
    // over the document there was
    assert.match(dom(D.reviewView({ ...signable(), failure_kind: kind, processing: processing(false) }, SHELL)).text,
      /It could not be written again\. Writing the document was interrupted\. That has been looked at since\. Try again\. This is the document you had\./);
  }
  for (const [kind, [sentence, again]] of Object.entries(D.NOTE_FAILURES).filter(([each]) => !['unknown', 'reconcile'].includes(each))) {
    const root = dom(D.failedView({ ...needsYou(), state: 'failed', failure_kind: kind, review: null, processing: processing(false) }, SHELL));
    assert.deepEqual([root.one('.refusal').text, textsOf(root.all('.actions button')).includes('Try again')], [sentence, again], 'any other failure says its own');
  }
  for (const [by_hand, state, words] of [[true, '', 'Check it'], [false, 'failed', 'Check again']]) {
    const box = waits => dom(D.reviewView({ ...signable({ by_hand, can_sign: false, open: { check: ['none'] }, check: { state, compared: false, typed: false, findings: [] } }),
      processing: processing(waits) }, SHELL)).one('#checkBox');
    assert.deepEqual(textsOf(box(true).all('button')), ['I compared it myself']);
    assert.match(box(true).text, /CPT Studio is still looking at an earlier step of this dictation, so the document cannot be checked for you yet\. Compare it with your words yourself, or come back later\./);
    assert.deepEqual(textsOf(box(false).all('button')), [words, 'I compared it myself']);
    assert.doesNotMatch(box(false).text, /still looking/);
  }
  // whatever the failure is called, of the words or of the recording: the interrupted send comes first
  for (const [rows, doctor] of [[D.NOTE_FAILURES, { text: 'w' }], [D.TRANSCRIPTION_FAILURES, null]]) {
    const failure = (kind, waits) => {
      const root = dom(D.failedView({ ...needsYou(), state: 'failed', failure_kind: kind, review: null, transcript: { machine: null, doctor }, processing: processing(waits) }, SHELL));
      return [root.one('.refusal').text, ...textsOf(root.all('.actions button')).filter(name => name === 'Try again')];
    };
    for (const kind of Object.keys(rows)) assert.deepEqual(failure(kind, true), [rows.unknown[0]], kind);
    for (const kind of ['unknown', 'reconcile']) assert.deepEqual(failure(kind, false), [rows.settled[0], 'Try again'], kind);
    assert.deepEqual(failure('busy', false), [rows.busy[0], 'Try again']);
  }
  assert.match(D.TRANSCRIPTION_FAILURES.settled[0], /That has been looked at since\. Try again\.$/);
  // over a document, and where the kind is chosen: what the doctor can do themself stays
  const review = waits => ({ ...signable({ asked: 'Move the plan to the top' }), processing: processing(waits) });
  const names = flow => textsOf(flow.all('button'));
  const open = await opened(review(false));
  for (const name of ['Write it as another kind', 'Ask for it again', 'Make the change', 'Write it again']) assert.ok(names(open).includes(name), name);
  const kept = await opened(review(true));
  assert.deepEqual(['Write it as another kind', 'Ask for it again', 'Make the change'].filter(name => names(kept).includes(name)), []);
  assert.ok(kept.one('.ask').text.endsWith(D.WAITS_TEXT));
  // what was typed there and not sent is still there to be emptied: Sign waits for that
  type(kept, 'askText', 'Move the plan to the top');
  press(kept, '#signButton');
  assert.equal(kept.said('noteError'), D.ASK_WAITS_TEXT);
  type(kept, 'askText', '');
  press(kept, '#signButton');
  assert.equal(kept.signDialog.open, true);
  assert.match(kept.one('.notice').text, /The change you asked for could not be made: Move the plan to the top$/);
  assert.ok(!Object.hasOwn(kept.one('#signButton').attrs, 'disabled'), 'it can be signed all the same');
  press(kept, '#rewrite-again');
  assert.deepEqual(textsOf(kept.all('.panel button')), ['Write it yourself', 'Keep this one']);
  assert.ok(kept.one('.panel').text.includes(D.WAITS_TEXT));
  const choose = waits => dom(D.chooseView({ ...needsYou(), state: 'choosing', processing: processing(waits) }, SHELL));
  assert.deepEqual(textsOf(choose(true).all('button')), ['Your dictations', 'Discard', 'Write it yourself']);
  assert.ok(choose(true).text.includes(D.WAITS_TEXT));
  assert.deepEqual(textsOf(choose(false).all('button')), ['Your dictations', 'Discard', 'Write it yourself', 'Write it']);
  D.endAll('test');
});

test('a dictation to review whose document cannot be read here offers to write it again, never an empty page', async () => {
  const flow = await opened({ ...needsYou(), failure_kind: '', review: null });
  assert.equal(flow.detail.state, 'review');
  assert.deepEqual([flow.one('h1').text, flow.one('.refusal').text], ['Colonoscopy', D.NOTE_FAILURES.failed[0]]);
  assert.deepEqual(textsOf(flow.all('.actions button')), ['Try again', 'Write it yourself', 'Your dictations', 'Discard']);
  assert.equal(flow.status.textContent, 'Needs your action', 'never "Ready to review"');
  press(flow, doing('try-again'));
  await settle(20);
  assert.deepEqual(sent(), [['write-again', { template: flow.detail.template.id, draft: null, revision: null }]]);
  D.endAll('test');
});

test('over a document there is, writing it yourself is offered where it is written again, after the same warning', async () => {
  const flow = await opened(signable());
  press(flow, '#rewrite-other');
  assert.equal(flow.one(doing('by-hand')), null, 'as another kind it is the writer that is asked');
  press(flow, doing('rewrite', { as: '' }));
  press(flow, '#rewrite-again');
  assert.match(flow.one('.panel').text, /The changes you made to this one are lost\..*You can also write it yourself/);
  assert.deepEqual(textsOf(flow.all('.panel button')), ['Write it', 'Write it yourself', 'Keep this one']);
  press(flow, doing('by-hand'));
  await settle(20);
  assert.equal(flow.one('.panel'), null);
  assert.deepEqual(sent(), [['by-hand', { template: COLONOSCOPY.id, draft: 2, revision: 5 }]]);
  assert.equal(flow.one('.notice.info'), null, 'a document an agent wrote says nothing of it');
  D.endAll('test');
});

test('a heading is put in above any line that has none over it: in its own box, kept while it is typed, and said when its line is gone', async () => {
  const flow = await opened();
  const offered = id => { press(flow, `#line-${id}`); const there = Boolean(flow.one(doing('edit', { what: 'part' }))); press(flow, doing('cancel-edit')); return there; };
  assert.deepEqual(['N1', 'N2', 'N4', 'N5', 'N6'].filter(id => flow.one(`#line-${id}`)).map(id => [id, offered(id)]),
    [['N1', false], ['N2', true], ['N4', false], ['N5', true], ['N6', false]], 'not over the first line of a part with a heading, nor in a table; under one, yes');
  press(flow, '#line-N2');
  press(flow, doing('edit', { what: 'part', id: 'N2' }));
  assert.deepEqual([flow.one('.editor label').text, flow.focus(), flow.one('#edit0').attr('value') || ''], ['New heading', 'edit0', '']);
  assert.ok(flow.one('#line-N2'), 'the line it goes above is still there to read');
  assert.deepEqual(textsOf(flow.all('.editor button')), ['Save', 'Cancel']);
  press(flow, doing('save-edit'));
  assert.deepEqual([flow.one('.editor'), sent()], [null, []], 'nothing typed: nothing sent');
  press(flow, '#line-N2');
  press(flow, doing('edit', { what: 'part', id: 'N2' }));
  type(flow, 'edit0', 'Past history');
  press(flow, doing('keep-line', { id: 'F1' }));
  await settle(20);
  assert.equal(flow.one('#edit0').attr('value'), 'Past history', 'kept through a drawing');
  flow.detail.review.note.sections[0].lines.splice(1, 1);
  press(flow, doing('keep-line', { id: 'F2' }));
  await settle(20);
  assert.equal(flow.one('.editor'), null);
  assert.ok(flow.said().includes(`${D.EDIT_LOST_TEXT} “Past history”`), flow.said());
  // once it is taken the doctor goes on at the line it stands above; no row of a table ever takes one
  const rows = needsYou();
  const grid = rows.review.note.sections[1].rows;
  grid.push({ ...structuredClone(grid[0]), id: 'N9' });
  const saved = await opened(rows);
  press(saved, '#line-N9');
  assert.deepEqual([Boolean(saved.one('#edit2')), saved.one(doing('edit', { what: 'part' }))], [true, null]);
  press(saved, doing('cancel-edit'));
  press(saved, '#line-N2');
  press(saved, doing('edit', { what: 'part', id: 'N2' }));
  type(saved, 'edit0', 'Past history');
  press(saved, doing('save-edit'));
  await settle(20);
  assert.deepEqual([sent().at(-1)[1].op, saved.one('.editor'), saved.focus()], [{ op: 'part', id: 'N2', text: 'Past history' }, null, 'line-N2']);
  // the box goes, and its words are said, once its line is the first under its part's own heading: nothing would be taken there
  const first = await opened();
  press(first, '#line-N2');
  press(first, doing('edit', { what: 'part', id: 'N2' }));
  type(first, 'edit0', 'Past history');
  first.detail.review.note.sections[0].lines.shift();
  press(first, doing('keep-line', { id: 'F1' }));
  await settle(20);
  assert.deepEqual([first.one('.editor'), first.said().includes(`${D.EDIT_LOST_TEXT} “Past history”`)], [null, true]);
  press(first, '#line-N2');
  assert.equal(first.one(doing('edit', { what: 'part' })), null);
  // a document holds forty parts: with the last there is room for, no other is offered
  const parts = many => signable({ note: { title: 'Report', sections: Array.from({ length: many }, (_, at) => sectionOf(`T${at + 1}`, `Part ${at + 1}`, 'text',
    { lines: [lineOf(`N${2 * at + 1}`, 'One.', ['S1']), lineOf(`N${2 * at + 2}`, 'Two.', ['S1'])] })) } });
  for (const [many, there] of [[39, true], [40, false]]) {
    const flow = await opened(parts(many));
    press(flow, '#line-N2');
    assert.equal(Boolean(flow.one(doing('edit', { what: 'part' }))), there, `${many} parts`);
  }
  // a letter's text prints without a heading: one can stand above its first line too
  const plain = await opened(letter());
  press(plain, `#line-${plain.detail.review.note.sections[0].lines[0].id}`);
  assert.ok(plain.one(doing('edit', { what: 'part' })));
  D.endAll('test');
});

// --- an addendum to a signed document --------------------------------------------------------------------------------
const FIRST_SIGNED = '14 Jan 2027, 9:30 PM PST';
const [ONE_SIGNED, TWO_SIGNED] = ['15 Jan 2027, 8:00 AM PST', '16 Jan 2027, 8:00 AM PST'];
const ABOUT_FIRST = `This is an addendum to Colonoscopy Report (DS-7Q2K9), signed ${FIRST_SIGNED}. `
  + 'That document itself does not change.';
const BY_ITSELF = 'An addendum is not sent to coding by itself. Your practice opens it in CPT Studio, under Signed documents, and can have a '
  + 'coded note coded again with it.';
const HEADER = [['Patient', 'ZZPATIENTZZ Synthetic'], ['Date of birth', '1 Jan 1970'],
  ['Date of service', '14 Jan 2027'], ['Place of service', 'Synthetic Endoscopy Center'],
  ['Referring clinician', 'Not given'], ['Insurance (not printed)', 'Commercial or other']];
const headerOf = root => root.all('.note-fields>div').map(row => [row.one('dt').text, row.one('dd').text.trim()]);
const signedPage = (id, type, addenda = []) => ({ ...signable(), id, state: 'signed', document: firstDocument(addenda),
  times: { started: '14 Jan 2027, 9:02 PM PST', signed: `Signed ${FIRST_SIGNED}`, deletion: '' },
  template: { id: type.id, version: 1, name: type.name }, review: { signed: true, signature: 'x', type } });

test('on the list a signed document and its addenda lead to each other, beside their rows', () => {
  const row = (id, name, more) => ({ id, state: 'signed', template: { id: 'x', version: 1, name },
    times: { started: '14 Jan 2027, 9:02 PM PST', deletion: '' }, adds_to: null, addenda: [], ...more });
  const root = dom(D.listView({ dictations: [
    row(SECOND_ID, 'Addendum', { state: 'review',
      adds_to: { id: FIRST_ID, name: 'Colonoscopy', signed: FIRST_SIGNED } }),
    row(FIRST_ID, 'Colonoscopy', {
      addenda: [{ id: OTHER_ID, signed: ONE_SIGNED }, { id: DICTATION_ID, signed: TWO_SIGNED }] }),
    row(THIRD_ID, 'Referral or results letter')] }));
  assert.deepEqual(root.all('.rows .link').map(link => [link.text, link.attr('data-action'), link.attr('data-id')]), [
    ['Adds to Colonoscopy, signed 14 Jan 2027, 9:30 PM PST', 'open', FIRST_ID],
    ['An addendum was signed on 15 Jan 2027, 8:00 AM PST', 'open', OTHER_ID],
    ['An addendum was signed on 16 Jan 2027, 8:00 AM PST', 'open', DICTATION_ID]]);
  assert.equal(root.all('.row .link').length, 0, 'no button stands in another');
});

test('a signed document and its addendum lead to each other, and both begin one more to that document', async () => {
  const flow = await opened(signedPage(FIRST_ID, COLONOSCOPY,
    [{ id: SECOND_ID, signed: ONE_SIGNED }, { id: OTHER_ID, signed: TWO_SIGNED }]));
  const lines = () => textsOf(flow.all('.signed>p')).filter(words => /addendum/i.test(words));
  assert.deepEqual(lines(), ['An addendum was signed on 15 Jan 2027, 8:00 AM PST. Open the addendum',
    'An addendum was signed on 16 Jan 2027, 8:00 AM PST. Open the addendum']);
  assert.deepEqual(flow.all(doing('open')).map(link => link.attr('data-id')), [SECOND_ID, OTHER_ID]);
  assert.equal(flow.one(doing('add')).text, 'Add an addendum');
  press(flow, doing('add'));
  assert.equal(hash.value, `#add/${FIRST_ID}`);
  flow.detail = signedPage(DICTATION_ID, addendum().review.type);
  await at(`#d/${DICTATION_ID}`);
  assert.equal(flow.one('h1').text, 'Addendum');
  assert.deepEqual(lines(), [`${ABOUT_FIRST} Open that document`, BY_ITSELF]);
  press(flow, doing('open'));
  assert.equal(hash.value, `#d/${FIRST_ID}`);
  await at(`#d/${DICTATION_ID}`);
  press(flow, doing('add'));
  assert.equal(hash.value, `#add/${FIRST_ID}`, 'an addendum has none of its own');
  D.endAll('test');
});

// ... with the addenda to it its doctor has begun and not signed
const pageWith = (id, type, begun) => {
  const page = signedPage(id, type, [{ id: DICTATION_ID, signed: ONE_SIGNED }]);
  return { ...page, document: { ...page.document, ...(begun ? { begun } : {}) } };
};
const BEGUN = [{ id: OTHER_ID, begun: '16 Jan 2027, 11:50 PM PST' }, { id: SECOND_ID, begun: '17 Jan 2027, 7:00 AM PST' }];
const BEGUN_LINES = ['You began an addendum on 16 Jan 2027, 11:50 PM PST. Open it', 'You began an addendum on 17 Jan 2027, 7:00 AM PST. Open it'];

test('the page of a signed document names the addenda its doctor has begun and not signed, above the button that begins one', async () => {
  const flow = await opened(pageWith(FIRST_ID, COLONOSCOPY, BEGUN));
  const above = () => textsOf(flow.all('.signed>p')).slice(-2);
  assert.deepEqual(above(), BEGUN_LINES);
  assert.equal(flow.one(doing('add')).text, 'Add an addendum', 'which stays');
  press(flow, doing('open', { id: SECOND_ID }));
  assert.equal(hash.value, `#d/${SECOND_ID}`);
  // the page of an addendum already signed offers one more too, and says the same
  flow.detail = pageWith(DICTATION_ID, addendum().review.type, BEGUN.slice(0, 1));
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual(above(), ['', BEGUN_LINES[0]], 'under the place of an error');
  assert.ok(flow.one(doing('add')));
  // with none begun nothing is said
  const [bare, none] = [undefined, []].map(begun => D.signedView(pageWith(FIRST_ID, COLONOSCOPY, begun)));
  assert.equal(none, bare);
  assert.doesNotMatch(bare, /You began/);
  const hostile = D.signedView(pageWith(FIRST_ID, COLONOSCOPY, [{ id: SECOND_ID, begun: '<img src=x>' }]));
  assert.ok(hostile.includes('You began an addendum on &lt;img src=x&gt;. '), 'the time is printed as text');
  D.endAll('test');
});

test('"New addendum" names them too: one begun on another page since this one was drawn, or before this address was loaded again', async () => {
  const flow = await opened(pageWith(FIRST_ID, COLONOSCOPY));
  const named = () => [flow.one('h1').text, textsOf(flow.all('p')).filter(words => words.startsWith('You began'))];
  assert.deepEqual(named(), ['Colonoscopy', []]);
  flow.detail = pageWith(FIRST_ID, COLONOSCOPY, BEGUN);
  press(flow, doing('add'));
  await at(hash.value);
  assert.deepEqual(named(), ['New addendum', BEGUN_LINES]);
  assert.deepEqual(textsOf(flow.all('.dictate>p')).slice(0, 3), [ABOUT_FIRST, ...BEGUN_LINES], 'under the document it adds to');
  press(flow, doing('open', { id: SECOND_ID }));
  assert.equal(hash.value, `#d/${SECOND_ID}`);
  flow.detail = pageWith(FIRST_ID, COLONOSCOPY);
  await at(`#add/${FIRST_ID}`);
  assert.deepEqual(named(), ['New addendum', []]);
  D.endAll('test');
});

test('an addendum is dictated under the signed header, with no kind to choose, and names its document', async () => {
  reset();
  respond = (url, init) => (init.method === 'POST' && url === '/api/dictations'
    ? { status: 201, body: { id: DICTATION_ID, state: 'recording' } }
    : { status: 200, body: url === `/api/dictations/${FIRST_ID}` ? signedPage(FIRST_ID, COLONOSCOPY) : {} });
  const screen = formDocument();
  doc = screen.doc;
  await at(`#add/${FIRST_ID}`);
  const root = dom(screen.els['#main'].innerHTML);
  assert.equal(root.one('h1').text, 'New addendum');
  assert.equal(root.all('.dictate>p')[0].text, ABOUT_FIRST);
  assert.deepEqual(headerOf(root), HEADER);
  assert.deepEqual([root.all('input').map(box => box.attr('id')), root.all('select').length,
    root.all('.note-fields button').length, root.one('#cues').text], [['attest'], 0, 0, ''], 'nothing to type or choose');
  assert.deepEqual([root.one('#signerName').text, ...textsOf(root.all('.dictate-line'))], ['Dr Synthetic Signer',
    'Say what is added or corrected. For a correction, say which part of the document it is in, what stands there '
    + 'and what is right.']);
  assert.equal(D.canArm(), false, 'not before the box is ticked');
  screen.els['#attest'].checked = true;
  D.onChange({ target: screen.els['#attest'] });
  await settle(12);
  await heldTake(FakeNode.made.at(-1), 1);
  const [body, ...more] = starts().map(request => JSON.parse(request.body));
  assert.deepEqual([bodyProblems('start', body), more], [[], []]);
  assert.deepEqual(Object.keys(body), ['client_key', 'adds_to', 'synthetic_attestation', 'mic_settings']);
  assert.equal(body.adds_to, FIRST_ID);
  // an ordinary dictation begun after it is one again, and what was said goes to the addendum
  await at('#new');
  assert.deepEqual(textsOf(dom(screen.els['#main'].innerHTML).all('.dictate-line')), LINES);
  assert.deepEqual(uploads().map(request => request.url), [`/api/dictations/${DICTATION_ID}/segments`]);
  assert.ok(dom(screen.els['#main'].innerHTML).one('#template'));
  assert.equal(D.page.form.first, null);
  D.endAll('test');
});

test('an addendum still being recorded says what it adds to, and a document not signed yet takes none', async () => {
  const flow = await opened({ ...addendum(), state: 'recording', review: null, segments: [] });
  assert.equal(flow.one('h1').text, 'Addendum');
  assert.deepEqual(textsOf(flow.all('.dictate>p')).slice(0, 2),
    ['The recording continues where it stopped.', ABOUT_FIRST]);
  assert.deepEqual([headerOf(flow), flow.one('#attest')], [HEADER, null]);
  flow.detail = { ...signable(), document: null };
  await at(`#add/${DICTATION_ID}`);
  assert.equal(D.page.screen, 'note', 'its own page is shown');
  D.endAll('test');
});

test('a signed document that is gone when its addendum is started is said, and nothing recorded is kept', async () => {
  reset();
  respond = (url, init) => (init.method === 'POST' && url === '/api/dictations'
    ? { status: 404, body: { error: 'Not found.' } } : { status: 200, body: signedPage(FIRST_ID, COLONOSCOPY) });
  const screen = formDocument();
  doc = screen.doc;
  await at(`#add/${FIRST_ID}`);
  screen.els['#attest'].checked = true;
  D.onChange({ target: screen.els['#attest'] });
  await settle(12);
  await heldTake(FakeNode.made.at(-1), 1);
  assert.equal(screen.els['#dictateError'].textContent, `${D.FIRST_GONE_TEXT} ${D.NOT_KEPT_TEXT}`);
  assert.deepEqual([screen.els['#dictateError'].hidden, D.page.screen, screen.els['#attest'].disabled],
    [false, 'dictate', false], 'and the page goes on');
  // gone before the page was opened: the page says so, as of any dictation
  respond = () => ({ status: 404, body: { error: 'Not found.' } });
  await at(`#add/${FIRST_ID}`);
  assert.match(screen.els['#main'].innerHTML, /Dictation removed/);
  D.endAll('test');
});

test('an addendum\'s title and header are drawn with nothing to change them by, and its document last', async () => {
  const named = findingOf('F9', 'unclear', '', 'title', 'Is the title right?', [], '', '');
  const detail = addendum({ open: { findings: ['F9'] }, can_sign: false,
    check: { state: 'done', compared: false, typed: false, findings: [named] } });
  Object.assign(detail.review.fields[2], { heard: '2027-01-15', heard_shown: '15 Jan 2027' });
  const flow = await opened(detail);
  const rows = headerOf(flow);
  assert.deepEqual(rows.map(([label]) => label), ['Patient', 'Date of birth', 'Date of service', 'Place of service',
    'Endoscopist', 'Referring clinician', 'Insurance (not printed)', 'Addendum to']);
  assert.equal(rows[2][1], '14 Jan 2027 Heard: 15 Jan 2027', 'said of it, never used for it');
  assert.equal(rows.at(-1)[1], 'Colonoscopy Report, DS-7Q2K9, signed 14 Jan 2027, 9:30 PM PST Open it');
  assert.deepEqual(flow.all('.note-fields button').map(each => [each.attr('data-action'), each.attr('data-id')]),
    [['open', FIRST_ID]]);
  assert.equal(flow.one('h2#docTitle').text, 'Addendum: Colonoscopy Report Please check');
  assert.deepEqual([flow.all('#docTitle button').length, flow.one('.kind')], [0, null], 'no other title, no other kind');
  // what the check says of the title leads there, and offers no change of it
  assert.deepEqual(textsOf(flow.all('.finding button')), ['Keep it as it is', 'Show it']);
  press(flow, doing('goto', { to: 'docTitle' }));
  assert.equal(flow.focus(), 'docTitle');
  // its own lines are changed as any document's
  press(flow, '#line-N1');
  assert.ok(flow.one('.editor'));
  type(flow, 'edit0', 'The correct size is 6 mm.');
  press(flow, doing('open'));
  assert.deepEqual([hash.value, flow.said()], [`#d/${DICTATION_ID}`, D.EDIT_OPEN_TEXT], 'nothing typed is left behind');
  D.endAll('test');
});

test('an addendum written again stays one: no list of kinds, the same warning, and both ways on', async () => {
  const flow = await opened(addendum());
  press(flow, '#rewrite-again');
  assert.equal(flow.focus(), 'rewritePanel');
  assert.equal(flow.one('#newType'), null);
  assert.match(flow.one('.panel').text, /The changes you made to this one are lost\./);
  press(flow, doing('write-as'));
  await settle(20);
  press(flow, '#rewrite-again');
  press(flow, doing('by-hand'));
  await settle(20);
  const as = { template: 'addendum', draft: 2, revision: 5 };
  assert.deepEqual(sent(), [['write-again', as], ['by-hand', as]]);
  // and so does one that could not be written
  flow.detail = { ...addendum(), state: 'failed', failure_kind: 'failed', review: null };
  await at(`#d/${DICTATION_ID}`);
  assert.equal(flow.one('#newType'), null);
  press(flow, doing('try-again'));
  await settle(20);
  assert.deepEqual(sent().at(-1), ['write-again', { template: 'addendum', draft: null, revision: null }]);
  D.endAll('test');
});

test('the Sign box of an addendum names the document it adds to, and what coding makes of it', () => {
  assert.equal(D.signText(addendum().review), 'You sign as Dr Synthetic Signer. The document: Addendum, for '
    + 'ZZPATIENTZZ Synthetic, born 1 Jan 1970. It adds to Colonoscopy Report, DS-7Q2K9, signed 14 Jan 2027, 9:30 PM PST. '
    + `It is printed as PDF and Word. ${BY_ITSELF}`);
});

test('a signed addendum says that it is not coded by itself, and that a coded note can be coded again with it', () => {
  const signed = more => dom(D.signedView({ ...addendum(), state: 'signed', coded_document: null, coding_waits: false, ...more })).text;
  assert.ok(signed().includes(BY_ITSELF));
  assert.doesNotMatch(signed(), /This document is not sent to coding/);
  assert.doesNotMatch(signed({ coded_document: SECOND_ID }), /not sent to coding/, 'once its note was coded again with it');
});

// --- everything drawn -------------------------------------------------------------------------------------------------------
// Every screen that draws a dictation's words, from one answer: the document with each of its editors open too.
function everyScreen(detail, shell) {
  const { review } = detail;
  const views = [];
  const draw = (state, view) => {
    reset();
    D.page.shell = shell;
    Object.assign(D.page, state);
    views.push(view());
  };
  const editor = (what, id, section, value, cells = false) => ({ editing: { what, id, section, cells, was: value, value, draft: review.draft } });
  const states = [{}, { rewriting: 'other' }, { rewriting: 'again' }, { typed: { askText: review.title } }, editor('title', '', '', [review.note.title]),
    editor('heading', 'T1', '', [review.note.title]), editor('part', 'N2', '', [review.note.title]), editor('line', 'N1', '', [review.note.sections[0].lines[0].text]), editor('add', 'N1', 'T1', ['typed']),
    editor('line', 'N4', '', review.note.sections[1].rows[0].cells, true), editor('add', '', 'T2', review.note.sections[1].rows[0].cells, true),
    editor('field', 'patient', '', [review.fields[0].value]), editor('field', 'insurance', '', [''])];
  for (const state of states) draw(state, () => D.reviewView(detail, shell));
  const asked = structuredClone(detail);
  Object.assign(asked.review, { asked: '', check: { ...review.check, state: 'failed' } });
  draw({}, () => D.reviewView(asked, shell));
  draw({}, () => D.reviewView({ ...asked, review: { ...asked.review, by_hand: true, check: { ...review.check, state: '' } } }, shell));
  draw({}, () => D.chooseView(detail, shell));
  for (const template of [detail.template, {}]) draw({}, () => D.failedView({ ...detail, template, failure_kind: 'failed' }, shell));
  draw({}, () => D.signedView({ ...detail, review: { type: review.type } }));
  draw({}, () => D.signedView({ ...detail, review: { type: { ...review.type, coded: false } } }));
  draw({}, () => D.listView({ dictations: [detail] }));
  for (const mayChange of [true, false]) {
    draw({}, () => D.practiceView({ letterhead: review.letterhead, may_change: mayChange, address: review.print_name,
      phone: review.print_name, fax: review.print_name }));
  }
  draw({}, () => D.statusView({ ...detail, state: 'writing' }, 'unused'));
  draw({}, () => D.statusView({ ...detail, state: 'transcribing' }, detail.template.name));
  draw({}, () => D.wordsView(detail, detail.transcript.doctor.text, [{ text: detail.transcript.doctor.text, start: 0, end: 1 }]));
  draw({}, () => D.dictateView(shell, { name: review.print_name, chosen: 'gi.colonoscopy' }));
  draw({}, () => D.messageView(review.note.title, review.note.title));
  // an addendum, the document it adds to, and what leads from one to the other
  const { title } = review.note;
  const signed = detail.times.started;
  const addenda = [{ id: OTHER_ID, signed }];
  const begun = [{ id: OTHER_ID, begun: signed }];
  const document = { id: SECOND_ID, title, reference: title, signed, fields: review.fields, addenda, begun };
  const added = { ...detail, document, review: { ...review, adds_to: { label: title, text: title } } };
  for (const rewriting of ['', 'again']) draw({ rewriting }, () => D.reviewView(added, shell));
  for (const id of [DICTATION_ID, SECOND_ID]) draw({}, () => D.signedView({ ...added, id, review: { type: review.type } }));
  draw({}, () => D.listView({ dictations: [{ ...detail, adds_to: { id: SECOND_ID, name: title, signed }, addenda }] }));
  draw({}, () => D.dictateView(shell, { name: review.print_name, first: document }));
  return views;
}

test('every text of the server\'s is escaped wherever it is drawn, in a text and in an attribute', () => {
  const evil = '<img src=x onerror=alert(1)>"\'`&';
  // what the page looks up or decides by stays; every word it draws becomes the evil one
  const keep = new Set(['id', 'state', 'as', 'kind', 'by', 'code', 'line', 'section', 'lines', 'fields', 'findings', 'check', 'name', 'said', 'from', 'label', 'answered', 'problem']);
  const names = new Set(['type', 'template']);
  const poison = (value, key = '', parent = '') => {
    if (Array.isArray(value)) return value.map(each => poison(each, key, parent));
    if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([name, each]) => [name, poison(each, name, key)]));
    if (typeof value !== 'string' || !value) return value;
    return keep.has(key) && !(key === 'name' && names.has(parent)) ? value : evil;
  };
  const detail = poison(crowded());
  detail.id = DICTATION_ID;
  for (const field of detail.review.fields) field.label = evil;
  detail.review.letterhead.lines = [evil, evil];
  const shell = { ...SHELL, lines: [evil], library: SHELL.library.map(group => ({ ...group, name: evil,
    types: group.types.map(type => ({ ...type, name: evil, sections: [evil], ask: [evil] })) })) };
  // the lines of the two objects whose keys are ids must still name the lines they name
  detail.review.changed.lines = ['N1'];
  const attributes = new Set(['class', 'id', 'type', 'value', 'for', 'hidden', 'role', 'href', 'rows', 'tabindex', 'scope', 'colspan', 'selected', 'disabled',
    'maxlength', 'autocomplete', 'spellcheck', 'label', 'start']);
  let poisoned = 0;
  for (const html of everyScreen(detail, shell)) {
    assert.ok(!html.includes('<img'), html.slice(Math.max(0, html.indexOf('<img') - 80), html.indexOf('<img') + 40));
    for (const el of dom(html).walk()) {
      for (const name of Object.keys(el.attrs)) assert.ok(attributes.has(name) || /^(aria|data)-[a-z]+$/.test(name), `<${el.tag} ${name}>`);
      poisoned += Object.values(el.attrs).filter(value => value.includes(evil)).length;
    }
    poisoned += html.split('&lt;img src=x onerror=alert(1)&gt;&quot;&#x27;&#x60;&amp;').length - 1;
  }
  assert.ok(poisoned > 200, `the evil text really was drawn: ${poisoned}`);
});

test('what a doctor reads holds no word of the machinery and no long dash', () => {
  const words = [...everyScreen(crowded(), SHELL).flatMap(html => {
    const root = dom(html);
    return [root.text, ...[...root.walk()].flatMap(el => ['aria-label', 'label'].map(name => el.attr(name) || ''))];
  }), ...Object.values(D).filter(value => typeof value === 'string' && / /.test(value)), ...Object.values(D.STATE_LABELS),
  ...[...Object.values(D.TRANSCRIPTION_FAILURES), ...Object.values(D.NOTE_FAILURES)].map(([sentence]) => sentence), D.signText(signable().review), D.signText(addendum().review)];
  for (const each of words) assert.doesNotMatch(each, /\b(job|draft|revision|finding|findings|payload|template|agent|server's|model|refusal)\b|\u2014/i, each.slice(0, 300));
  assert.ok(words.length > 60);
});

// --- nothing ever covers an open box -----------------------------------------------------------------------------------------
// The idle warning opens by itself, by the page's own timer, over a Sign or Discard box the doctor opened, and closes in one
// of several ways; his next click lands where the box under it drew its own button.
async function warnByTimer(cap = false) {  // the end 2 min 5 s away, its warning 5 s from now
  if (cap) D.adoptDeadline(clock.wall + 900000, 120000, false, clock.wall + 125000);
  else D.adoptDeadline(clock.wall + 125000, 120000, false);
  timers.advance(5000);
  await settle(10);
}
const WARNING_CLOSES = [
  ['his click on Stay signed in', false, async () => { click({ action: 'stay-signed-in' }); await settle(10); }],
  ['his Close at the session cap', true, async () => { click({ action: 'idle-close' }); }],
  ['Escape (the dialog\'s own close)', false, async flow => { flow.idleDialog.close(); }],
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
const ACT_BOXES = [['Sign', '#signButton', 'sign-go', 'sign', 'signDialog', D.SIGN_COVERED_TEXT],
  ['Discard', doing('discard'), 'discard-go', 'discard', 'discardDialog', D.DISCARD_COVERED_TEXT]];
const routesSent = () => sent().map(([route]) => route);

test('the idle warning closes an open Sign or Discard box as it opens and says so, so no click acts through it, however it closes', async () => {
  for (const [name, opener, go, route, box, words] of ACT_BOXES) {
    for (const [way, cap, close] of WARNING_CLOSES) {
      const flow = await opened(signable());
      flow.answer = () => ({ status: 409, body: { error: 'Refused.' } });
      press(flow, opener);
      assert.equal(flow[box].open, true);
      await warnByTimer(cap);
      assert.deepEqual([flow.idleDialog.open, flow[box].open, flow.said()], [true, false, words], `${name}: ${way}`);
      await close(flow);
      assert.equal(flow.idleDialog.open, false, `${name}: ${way}`);
      click({ action: go });  // where the box drew its own button
      await settle(20);
      assert.ok(!routesSent().includes(route), `${name}: ${way}: the click acted through the warning`);
      if (way.includes('sign-out')) {
        D.endAll('test');
        continue;
      }
      timers.advance(1000);
      if (flow.idleDialog.open) {  // after Escape the warning opens again within a second: he closes it as it asks
        click({ action: 'stay-signed-in' });
        await settle(10);
        timers.advance(1000);
      }
      press(flow, opener);  // his fresh press opens the box, and its own button acts
      click({ action: go });
      await settle(20);
      assert.ok(routesSent().includes(route), `${name}: ${way}: the fresh box did not act`);
      D.endAll('test');
    }
  }
});

test('while the warning is open a scroll keeps no session open: the page makes one itself; every other input does', async () => {
  for (const type of D.ACTIVITY_INPUTS) {
    const flow = await opened(signable());
    await warnByTimer();
    D.idle.lastPing = clock.wall - D.ACTIVITY_EVERY_MS;
    D.noteInput({ type });
    await settle(10);
    assert.equal(flow.idleDialog.open, type === 'scroll', type);
    D.endAll('test');
  }
});

test('a key that repeats itself, as a Space held on after its take, keeps no session open; its first press does', async () => {
  for (const repeat of [true, false]) {
    const flow = await opened(signable());
    await warnByTimer();
    D.idle.lastPing = clock.wall - D.ACTIVITY_EVERY_MS;
    D.noteInput({ type: 'keydown', repeat });
    await settle(10);
    assert.equal(flow.idleDialog.open, repeat);
    D.endAll('test');
  }
});

test('a box asked before another box opened acts on nothing, and no box opens over another', async () => {
  for (const [name, opener, go, route, box] of ACT_BOXES) {
    const flow = await opened(signable());
    press(flow, opener);
    const asked = route === 'sign' ? D.page.signing : D.page.discarding;
    await warnByTimer();
    click({ action: 'stay-signed-in' });
    await settle(10);
    Object.assign(D.page, route === 'sign' ? { signing: asked } : { discarding: asked });  // as if the warning had not closed it
    flow[box].showModal();
    timers.advance(1000);
    click({ action: go });
    await settle(20);
    assert.ok(!routesSent().includes(route), name);
    D.endAll('test');
  }
  const pairs = [['the warning', warnByTimer, ACT_BOXES[0]], ['the warning', warnByTimer, ACT_BOXES[1]],
    ['the Sign box', flow => press(flow, '#signButton'), ACT_BOXES[1]], ['the Discard box', flow => press(flow, doing('discard')), ACT_BOXES[0]]];
  for (const [under, openUnder, [name, opener, , , box]] of pairs) {
    const flow = await opened(signable());
    await openUnder(under === 'the warning' ? false : flow);
    press(flow, opener);
    assert.equal(flow[box].open, false, `${name} opened over ${under}`);
    D.endAll('test');
  }
});

test('a click within a double click\'s reach after the warning closed acts on nothing beneath it; one a moment later acts', async () => {
  for (const [way, , close] of [WARNING_CLOSES[0], WARNING_CLOSES[3]]) {
    const flow = await opened();
    await warnByTimer();
    await close(flow);
    press(flow, doing('keep-line', { id: 'F1' }));  // where the warning was
    await settle(20);
    assert.deepEqual(routesSent(), [], way);
    timers.advance(1000);
    press(flow, doing('keep-line', { id: 'F1' }));
    await settle(20);
    assert.deepEqual(routesSent(), ['note'], way);
    D.endAll('test');
  }
});

// --- a refused Discard on the words gives back what he had typed --------------------------------------------------------------
// The words' screen with a box that keeps what is typed in it, as a browser's does; `discard` answers his Discard.
async function wordsTyped(discard, words = 'His corrections, not yet confirmed.') {
  const flow = await opened({ ...needsYou(), state: 'transcribed', review: null,
    transcript: { machine: { text: 'The secum.', words: [] }, doctor: null, machine_sha256: 'c'.repeat(64) } });
  flow.answer = discard;
  flow.box = { id: 'fixText', tagName: 'TEXTAREA', type: 'textarea', value: words, checked: false };
  const every = flow.screen.doc.querySelectorAll;
  flow.screen.doc.querySelectorAll = selector => (selector === 'input, textarea' ? [flow.box] : every(selector));
  press(flow, doing('discard'));
  click({ action: 'discard-go' });
  await settle(20);
  return flow;
}

test('a refused Discard gives back what he had typed into the box it emptied, never over what he typed since', async () => {
  const refused = await wordsTyped(() => BUSY_503);
  assert.deepEqual([refused.said('wordsError'), refused.box.value], [BUSY_503.body.error, 'His corrections, not yet confirmed.']);
  press(refused, doing('play-all'));
  await settle(20);
  assert.equal(FakeContext.made.at(-1).played.length, 1, 'Play still plays');
  for (const since of ['He typed this after the failure was said.', '']) {  // no answer came: read again until it is known
    const flow = await wordsTyped(() => 'offline');
    assert.equal(flow.box.value, '', 'emptied at once');
    if (since) flow.box.value = since;
    timers.advance(15000);
    await settle(30);
    assert.equal(flow.box.value, since || 'His corrections, not yet confirmed.');
    D.endAll('test');
  }
  let asked = 0;  // two refused Discards: the second gives back nothing over what the first gave back
  const twice = await wordsTyped(() => (++asked === 1 ? 'offline' : { hold: true }));
  press(twice, doing('discard'));
  click({ action: 'discard-go' });
  await settle(20);
  timers.advance(15000);
  await settle(30);
  assert.equal(twice.box.value, 'His corrections, not yet confirmed.');
  heldOut(url => url.endsWith('/discard')).release(BUSY_503);
  await settle(20);
  assert.equal(twice.box.value, 'His corrections, not yet confirmed.');
  D.endAll('test');
});

// --- a visit recorded whole: recording it -------------------------------------------------------------------------------------
// What dictation/visit.py gives the page (page_data).
const VISIT = { open: true, seconds: 3600, pieces: 480, agreed: 'visit-agreed-1',
  agreed_text: 'This is a role play with a made-up patient. Everyone who can be heard here said yes.',
  say_first: 'I\'d like to record our visit so AI can draft my note. Is that okay with everyone?',
  if_asked: 'If they ask: the sound is deleted 30 days after you sign.', say_on: 'We\'re recording now, and everyone here has agreed.',
  if_asked_held: 'If they ask: this practice must keep all its records for now, the sound too.',
  tips: ['For one patient, in English.', 'Lay the phone or microphone between you, no headset.'] };
const STARTED = '14 Jan 2027, 9:30 PM PST';
const LAST_SOUND = '14 Jan 2027, 9:42 PM PST';

// Why the server would refuse a visit's piece (dictation/views.py): [] when it takes it.
function pieceProblems({ headers, body }, first) {
  const gap = headers['X-Dictation-Gap'];
  const problems = laneARefuses({ headers, body });
  for (const name of ['X-Dictation-Segment', 'X-Dictation-Key', 'X-Dictation-Start']) {
    if (!new RegExp(CONTRACT.capture_headers[name].pattern).test(headers[name])) problems.push(`${name} ${headers[name]}`);
  }
  const rolls = [headers['X-Dictation-Presses'], headers['X-Dictation-Prerolls']].join('/');
  if (!['/', '0/0'].includes(rolls)) problems.push(`a take that begins at ${rolls}`);
  if (first ? gap?.startsWith('paused') : (rolls === '0/0') !== (gap !== undefined)) problems.push(`the gap ${gap} at ${rolls}`);
  if (gap !== undefined && !(gap && new RegExp(CONTRACT.capture_headers['X-Dictation-Gap'].pattern).test(gap))) problems.push(`the gap ${gap}`);
  const known = ['Accept', 'Content-Type', 'X-CPT-Studio-Client', 'X-CSRFToken', ...Object.keys(CONTRACT.capture_headers)];
  return [...problems, ...Object.keys(headers).filter(name => !known.includes(name))];
}

// What a room gives in so many samples: two people talking, or nobody, or zeros. No two lots are the same.
const ROOM = Object.fromEntries([3000, 2800, 500, 180, 90, 0].map(loud => [loud, Int16Array.from({ length: 16000 }, (_, i) => (loud ? ((i * 7919) % loud) + 1 : 0))]));
let lots = 0;
function heardInRoom(loud, count) {
  const samples = ROOM[loud].slice(0, count);
  if (loud) samples.set([++lots % 89 + 1, Math.floor(lots / 89) % 89 + 1]);
  return samples;
}

// The tones and the screen of a browser, and a microphone that comes and goes. A tone counts where it is heard: from an engine
// that runs, which a new one does only once it was asked to, led to its loudspeaker, louder than nothing, and with an end.
class VisitContext extends FakeContext {
  constructor() { super(); Object.assign(this, { currentTime: 0, state: 'suspended' }); }
  createGain() {
    const gain = { gain: { value: 1 }, connect: to => { gain.to = to; }, disconnect() {} };
    return gain;
  }
  createOscillator() {
    let [through, from] = [null, NaN];
    const tone_ = { frequency: { value: 0 }, connect: to => { through = to; }, start: at => { from = at; }, stop: at => {
      const heard = this.state === 'running' && through?.to === this.destination && through.gain.value > 0 && at > from;
      if (heard) this.constructor.tones.push([clock.wall, tone_.frequency.value, from]);
    } };
    return tone_;
  }
  async resume() {  // as a browser does it, a moment later
    await null;
    if (!VisitContext.silent && this.state !== 'closed') this.become('running');
  }
}
// the seconds since then at which it sounded, and how: three clear tones, or one soft one
function heardAs(tones, since = 0) {
  const at = Map.groupBy(tones.filter(([when]) => when >= since), ([when]) => Math.round((when - since) / 1000));
  return [...at].map(([second, all]) => `${second} ${{ '880,880,880': 'loud', 440: 'soft' }[all.map(([, pitch]) => pitch).join()]}`);
}

// The locks of a browser, which its tabs share: each is given in its turn, a moment after it was asked for, and gone once
// what it was given to has ended.
function browserLocks() {
  const ends = new Map();  // by name, when the last one that was asked for is gone
  return { ends, async request(name, ...rest) {
    const run = rest.pop();
    if (rest[0]?.ifAvailable && ends.has(name)) return run(null);
    const mine = Promise.resolve(ends.get(name)).then(() => run({ name }));
    const end = mine.catch(() => {}).then(() => { if (ends.get(name) === end) ends.delete(name); });
    ends.set(name, end);
    return mine;
  } };
}

// A tab's screen: its document, and what stands on it.
function tabScreen() {
  const own = { discardDialog: dialogElement(), idleDialog: dialogElement(), discardText: element({ tagName: 'P' }), head: new Set(), shown: [],
    notice: element({ hidden: true }), status: element({ tagName: 'DIV', textContent: '' }) };
  const screen = liveDocument({ '.topbar': { classList: { toggle: (name, on) => own.head[on ? 'add' : 'delete'](name) } },
    '#discardDialog': own.discardDialog, '#discardText': own.discardText, '#idleDialog': own.idleDialog,
    '#idleTitle': element({ tagName: 'H2' }), '#idleText': element({ tagName: 'P' }), '#idleStay': element({ tagName: 'BUTTON' }),
    '#idleClose': element({ tagName: 'BUTTON' }), '#status': own.status, '#updateNotice': own.notice });
  const [first, every] = [screen.doc.querySelector, screen.doc.querySelectorAll];
  const one = selector => {
    const found = first(selector);
    return found && Object.assign(found, { scrollIntoView: how => own.shown.push([selector, how]) });
  };
  const tab = Object.assign(own, { screen, one: selector => screen.find(selector)[0] || null, all: selector => screen.find(selector),
    said: (id = 'visitError') => (tab.one(`#${id}`)?.attr('hidden') === null ? tab.one(`#${id}`).text : ''),
    sign: () => tab.one('#visitSign')?.text ?? null,
    lines: () => tab.one('#visitLines')?.text ?? '',
    last: () => tab.one('#visitLast')?.text ?? '',
    buttons: () => textsOf(tab.all('.visit .actions button')),
    // a box ticked in the drawing is a ticked box
    tick: (on = true) => { if (on) tab.one('#agreed').attrs.checked = ''; else delete tab.one('#agreed').attrs.checked; } });
  Object.assign(screen.doc, { title: 'QuillMD Dictation Studio',
    querySelectorAll: selector => (selector === 'dialog' ? [own.discardDialog, own.idleDialog] : every(selector)),
    querySelector: selector => (selector === '#agreed' && tab.one('#agreed') ? { get checked() { return tab.one('#agreed').attr('checked') !== null; },
      set checked(on) { tab.tick(on); }, get disabled() { return tab.one('#agreed').attr('disabled') !== null; } } : one(selector)) });
  return tab;
}

// A visit's page with a server behind it that holds every request to the contract, in a room whose sound the test makes.
async function visiting({ address = '', stored = null, cap = 36000, shell = {}, name = SHELL.printName, silent = false } = {}) {
  await settle(20);  // a ping of the page before may still be out
  reset();
  const { AudioContext, replaceHash, fetch, wakeLock, locks, BroadcastChannel } = D.env;
  const { getUserMedia } = media;
  giveBack = () => {
    Object.assign(D.env, { AudioContext, replaceHash, fetch, wakeLock, locks, BroadcastChannel });
    Object.assign(D.page, { visit: null, visits: new Map(), tonesEnd: 0, lost: 0 });
    media.getUserMedia = getUserMedia;
    D.idle.kept = false;
  };
  Object.assign(D.page, { visit: null, visits: new Map(), visitPressed: -Infinity, visitTabs: null, tonesEnd: 0, lost: 0, printName: name,
    shell: { ...SHELL, visit: { ...VISIT, ...shell } } });
  Object.assign(VisitContext, { tones: [], silent });  // silent: a browser gives no tone before the page's first press
  const devices = new EventTarget();
  Object.assign(media, { asks: [], device: 'device-synthetic', live: null, addEventListener: devices.addEventListener.bind(devices),
    dispatchEvent: devices.dispatchEvent.bind(devices) });
  const flow = { id: DICTATION_ID, key: '', typed: null, state: '', pieces: [], stored: crypto.createHash('sha256'), size: 0, pings: [], problems: [],
    given: crypto.createHash('sha256'), kept: 0, ago: 40, offline: false, answer: () => undefined, replaced: [], locks: [], news: [],
    seen: clock.wall, capAt: clock.wall + cap * 1000, session: TAG, over: false, stranger: false, legal: false, browser: browserLocks(), channels: [],
    ...tabScreen() };
  if (stored) Object.assign(flow, { key: START_KEY, state: 'recording', typed: { patient: 'Synthetic <Patient>' } }, stored);
  ({ doc } = flow.screen);
  Object.assign(D.env, { AudioContext: () => VisitContext,
    replaceHash: value => {  // an empty address changes nothing, and one without a hash has none
      flow.replaced.push(value);
      if (value) hash.value = value.slice(`${value}#`.indexOf('#'));
    },
    locks: () => flow.browser,
    fetch: (url, init) => new Promise((answered, failed) => {  // a request given up fails as a browser's does
      init.signal?.addEventListener('abort', () => failed(new DOMException('given up', 'AbortError')));
      fakeFetch(url, init).then(answered, failed);
    }),
    wakeLock: () => ({ request: async type => {
      const lock = { type, on: true, release: async () => { lock.on = false; } };
      flow.locks.push(lock);
      return lock;
    } }) });
  // what one tab says over a channel the others hear
  channelImpl = class {
    constructor(channel) { this.channel = channel; flow[channel] = this; flow.channels.push(this); }
    postMessage(data) {
      flow.news.push([this.channel, data]);
      for (const other of flow.channels) {
        if (other !== this && other.channel === this.channel) setImmediate(() => other.onmessage?.({ data: structuredClone(data) }));
      }
    }
  };
  media.getUserMedia = async constraints => {
    media.asks.push(constraints.audio);
    const { deviceId } = constraints.audio;
    if (media.holdNext > 0) {
      media.holdNext -= 1;
      await new Promise(resolve => media.waiting.push(resolve));
    }
    if (media.refused || !media.device || (deviceId && deviceId.exact !== media.device)) throw new Error('browser words');
    const track = new FakeTrack();
    const settings = track.getSettings();
    track.getSettings = () => ({ ...settings, deviceId: media.device, groupId: `group of ${media.device}` });
    media.tracks.push(media.live = track);
    return { getTracks: () => [track] };
  };
  respond = (url, init) => flow.serve(url, init);
  flow.serve = (url, init) => {
    const method = init.method || 'GET';
    if (flow.offline) return 'offline';
    // the sign-in ends fifteen minutes after its last request that was no poll, or at its cap: the first request then says
    // so, and after it only the ping still does; any other finds no page any more
    const ping = url === D.ACTIVITY_URL;
    if (flow.over && !ping) return { status: 404, html: true };
    if (flow.over || clock.wall - flow.seen >= 900000 || clock.wall >= flow.capAt) {
      const reason = flow.over || clock.wall >= flow.capAt ? 'expired' : 'idle';
      flow.over = true;
      return { status: 401, body: { error: 'signed_out', reason } };
    }
    const own = flow.answer(url, method, init);
    if (own) return own;
    const poll = init.headers?.['X-CPT-Poll'] === '1';
    if (!poll) flow.seen = clock.wall;
    const body = typeof init.body === 'string' ? JSON.parse(init.body) : init.body;
    if (ping) {
      flow.pings.push([clock.wall, poll]);
      return { status: 200, body: { idle_seconds: 900 - Math.floor((clock.wall - flow.seen) / 1000), cap_seconds: Math.floor((flow.capAt - clock.wall) / 1000),
        warning_seconds: 120, session: flow.session } };
    }
    if (url === '/api/dictations' && method === 'POST') {
      flow.problems.push(...bodyProblems('start', body), ...(Object.keys(body.typed).join() === Object.keys(CONTRACT.types.typed.keys).join() ? [] : ['typed']));
      const same = flow.key === body.client_key;
      if (flow.key && !same) return { status: 409, body: { error: 'Another visit.' } };
      Object.assign(flow, { key: body.client_key, typed: body.typed, begun: body, state: 'recording' });
      return { status: same ? 200 : 201, body: { id: flow.id, state: 'recording' } };
    }
    const theirs = flow.state !== 'discarded' && !flow.stranger;
    if (url === '/api/dictations') return { status: 200, body: { held: flow.legal, dictations: flow.key && theirs ? [{ id: flow.id, state: flow.state,
      recorded_as: 'visit', visit: { patient: flow.typed.patient, ms: flow.size / 32 }, template: {}, times: { started: STARTED } }] : [] } };
    if (!theirs) return { status: 404, body: { error: 'Not found.' } };
    if (url.endsWith('/segments')) {
      const index = Number(init.headers['X-Dictation-Segment']);
      const key = init.headers['X-Dictation-Key'];
      flow.problems.push(...pieceProblems({ headers: init.headers, body }, index === 1));
      const digest = sha(body);
      const same = flow.pieces.find(piece => piece.index === index || piece.key === key);
      if (same) return same.index === index && same.key === key && same.digest === digest ? { status: 200, body: { index } } : { status: 409, body: { error: CONTRACT.sentences.segment_conflict } };
      if (flow.state !== 'recording') return { status: 409, body: { error: CONTRACT.sentences.dictation_finished } };
      if (index > VISIT.pieces || flow.size + body.length > VISIT.seconds * 32000) return { status: 409, body: { error: CONTRACT.sentences.recording_full } };
      flow.stored.update(body);
      flow.size += body.length;
      flow.pieces.push({ index, key, digest, size: body.length, gap: init.headers['X-Dictation-Gap'] ?? '',
        take: init.headers['X-Dictation-Presses'] === '0', release: init.headers['X-Dictation-Releases'] });
      return { status: 201, body: { index } };
    }
    if (url.endsWith('/finish')) {
      const right = body.segment_count === flow.pieces.length && body.byte_total === flow.size && flow.pieces.every(({ index }, i) => index === i + 1);
      if (init.headers['X-Dictation-Start'] !== flow.key || !right) return { status: 409, body: { error: CONTRACT.sentences.recording_incomplete } };
      flow.state = 'transcribing';
      return { status: 200, body: { id: flow.id, state: 'transcribing' } };
    }
    if (url.endsWith('/discard')) {
      flow.state = 'discarded';
      return { status: 200, body: { id: flow.id, discarded: true } };
    }
    return { status: 200, body: { ...needsYou(), id: flow.id, client_key: flow.key, state: flow.state, recorded_as: 'visit', review: null, held: flow.legal,
      template: {}, typed_as_started: flow.typed, segments: flow.pieces.map(({ index, size }) => ({ index, size })),
      transcript: { machine: null, doctor: null, machine_sha256: null }, processing: { job: null, responding: true },
      times: { started: STARTED, signed: null, deletion: 'Deleted on 13 Feb if not signed', last_sound_ago: flow.ago, ...(flow.pieces.length ? { last_sound: LAST_SOUND } : {}) } } };
  };
  Object.assign(flow, {
    visit: () => D.page.visit,
    // signed in again in another tab, as the same doctor or a stranger to this visit
    signIn: (more = {}) => Object.assign(flow, { over: false, seen: clock.wall, capAt: clock.wall + 36000000, session: 'the next sign-in', ...more }),
    tones: since => heardAs(VisitContext.tones, since),
    calls: act => requests.filter(({ url, method }) => method === 'POST' && url.endsWith(act)),
    // the doctor presses what the page drew, a second after the press before it
    press: async action => {
      await flow.room(1000);
      press(flow, doing(action));
      await settle(20);
    },
    // the room for so long: its sound comes every `step` ms as the audio thread gives it, two people talking (three loud
    // seconds, two quiet ones), or nobody, or zeros; and the page's own tones, a second of each. A clock of its own that is
    // quick makes more than 16 samples in a millisecond
    room: async (ms, { step = 100, talk = true, zeros = false, thread = true, rate = 16, noise = 0 } = {}) => {
      for (let gone = 0; gone < ms; gone += step) {
        timers.advance(step);
        const node = FakeNode.made.at(-1);
        if (thread && node && media.live?.readyState === 'live' && !node.disconnected) {
          const rings = clock.wall - (VisitContext.tones.at(-1)?.[0] ?? 0) < 1000;
          const loud = zeros || media.live.muted ? 0 : noise || (rings || (talk && Math.floor(clock.wall / 1000) % 5 < 3) ? 3000 : 90);
          const samples = heardInRoom(loud, step * rate);
          const before = node.recorder.offset;
          node.recorder.push(samples);
          const taken = node.recorder.offset - before;
          node.sounded ||= loud > 0;  // zeros before a take's first sound are none of the visit's
          if (taken && node.sounded) {
            flow.given.update(Buffer.from(samples.buffer, 0, taken * 2));
            flow.kept += taken * 2;
          }
          node.post();
        }
        await settle(1);
      }
      await settle();
    },
    // what the server holds is what the microphone gave, to the byte
    whole: () => {
      assert.equal(flow.size, flow.kept, 'every byte');
      assert.equal(flow.stored.copy().digest('hex'), flow.given.copy().digest('hex'), 'the same bytes in the same order');
      assert.deepEqual(flow.problems, [], 'each request as the contract takes it');
    },
    start: async ({ patient = 'Synthetic <Patient>' } = {}) => {
      await at('#visit');
      flow.one('#typed-patient').attrs.value = patient;
      flow.tick();
      await flow.press('visit-start');
      await flow.room(1000);
      assert.equal(flow.sign(), 'Recording');
    },
  });
  D.wire(doc);
  D.adoptDeadline(clock.wall + 900000, 120000, false, clock.wall + cap * 1000);
  await at(address);
  return flow;
}

test('a visit from the list to its Finish: asked first, recorded in takes, each request as the contract takes it', async () => {
  const flow = await visiting();
  press(flow, doing('visit'));
  assert.equal(hash.value, '#visit');
  await at('#visit');
  assert.equal(flow.one('h1').text, 'Record a visit');
  assert.equal(media.asks.length, 0, 'the microphone is not asked for before Start');
  await flow.press('visit-start');
  assert.equal(flow.said(), `Nothing is recorded. ${D.AGREE_FIRST_TEXT}`);
  assert.deepEqual([requests.filter(({ method }) => method === 'POST').length, media.asks.length], [0, 0], 'nothing starts');
  const told = clock.wall + 1;
  flow.one('#typed-patient').attrs.value = 'Synthetic <Patient>';
  flow.tick();
  flow.answer = (url, method) => (url === '/api/dictations' && method === 'POST' && !flow.key && !flow.waited ? { hold: flow.waited = true } : undefined);
  await flow.press('visit-start');
  assert.deepEqual([flow.sign(), media.asks.length], ['Not recording yet', 1], 'the microphone is open, the server not asked in full');
  assert.deepEqual([flow.one('#visitLevel'), flow.lines(), flow.shown], [null, '', []]);
  assert.deepEqual(media.asks[0], D.MICROPHONE);
  await flow.room(3000);
  assert.equal(flow.kept, 0, 'nothing is kept before the server has the visit');
  const start = heldOut(url => url === '/api/dictations');
  const [asked] = flow.calls('/api/dictations');
  start.release(flow.serve('/api/dictations', { method: 'POST', body: asked.body, headers: asked.headers }));
  await settle(20);
  assert.deepEqual(flow.begun, { client_key: flow.key, auto: true, typed: { patient: 'Synthetic <Patient>', date_of_birth: '', date_of_service: '',
    place_of_service: '', insurance: '', referring_clinician: '' }, synthetic_attestation: true,
  mic_settings: { sampleRate: 48000, channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false },
  recorded_as: 'visit', everyone_agreed: 'visit-agreed-1' });
  assert.deepEqual([flow.replaced, hash.value], [[`#d/${DICTATION_ID}`], `#d/${DICTATION_ID}`]);
  assert.deepEqual([flow.buttons(), flow.shown], [['Pause'], [['#visitSign', { block: 'nearest' }]]], 'the sign, not the top: Pause would go');
  await flow.room(20000);
  assert.deepEqual([flow.sign(), doc.title, flow.buttons()], ['Recording', 'Recording - QuillMD Dictation Studio', ['Pause']]);
  assert.match(flow.one('.subtitle').text, /^Synthetic <Patient>/);
  assert.match(flow.lines(), /Say once: “We're recording now/);
  assert.deepEqual(textsOf(flow.all('.note')), [D.PAUSE_WHEN_TEXT, D.PHONE_TEXT], 'what counts while it records');
  assert.equal(flow.pieces.length, 1, 'the first fifteen seconds are stored while it goes on');
  await flow.room(50000);
  assert.doesNotMatch(flow.lines(), /Say once/, 'the first minute is over');
  await flow.press('visit-pause');
  assert.deepEqual([flow.sign(), doc.title, flow.buttons()], ['Paused - not recording', 'Not recording - QuillMD Dictation Studio', ['Resume', 'Finish', 'Discard']]);
  assert.equal(media.live.readyState, 'ended', 'the microphone is let go');
  assert.deepEqual(textsOf(flow.all('.note')), [D.SAY_REST_TEXT, D.RESUME_WHEN_TEXT, D.NOT_WANTED_TEXT]);
  const kept = flow.kept;
  await flow.room(60000);
  assert.deepEqual([flow.kept, media.asks.length, FakeNode.made.length], [kept, 1, 1], 'a pause asks for no microphone');
  assert.deepEqual(flow.tones(told), [], 'nothing sounds in a pause the doctor chose');
  flow.whole();
  await flow.press('visit-resume');
  await flow.room(5000);
  assert.equal(flow.sign(), 'Recording');
  await flow.press('visit-pause');
  assert.deepEqual(flow.pieces.map(({ index, take, gap, release }) => [index, take, gap, release !== '']), [[1, true, '', false], [2, false, '', false],
    [3, false, '', false], [4, false, '', false], [5, false, '', true], [6, true, 'paused:61', true]]);
  await flow.press('visit-finish');
  assert.deepEqual(flow.calls('/finish').map(({ body }) => JSON.parse(body)), [{ segment_count: 6, byte_total: flow.kept }]);
  assert.deepEqual([flow.state, D.page.screen, doc.title, D.page.visits.size],
    ['transcribing', 'status', 'Writing down what was said - QuillMD Dictation Studio', 0]);
  assert.equal(flow.notice.hidden, true, 'nothing was updated');
  assert.equal(flow.shown.length, 1, 'nothing else moves the page');
  flow.whole();
  D.endAll('test');
});

test('sixty minutes through the page\'s own code: the pieces, the clock, ten minutes left, the limit, and every byte at the server', async () => {
  const flow = await visiting();
  await flow.start();
  for (let take = 1; take <= 6; take++) {  // six takes of nine minutes and more, a pause of twenty seconds after each
    await flow.room(take === 1 ? 539000 : 540000, { step: 500 });
    assert.equal(flow.sign(), 'Recording');
    if (take < 6) assert.doesNotMatch(flow.lines(), /minutes are left/);
    await flow.press('visit-pause');
    await flow.room(20000, { step: 500 });
    await flow.press('visit-resume');
    await flow.room(1000);
  }
  const clockText = () => flow.one('#clock').text;
  assert.equal(clockText(), '54:11 of 60:00');
  assert.match(flow.lines(), /^6 minutes are left\. Keep some for what you found and what you plan\.$/);
  const before = clock.wall;
  await flow.room(348000, { step: 500 });
  assert.deepEqual([flow.sign(), clockText()], ['Recording', '59:59 of 60:00']);
  assert.match(flow.lines(), /^1 minute is left\./);
  await flow.room(5000);
  assert.deepEqual([flow.sign(), clockText(), doc.title, flow.buttons()], ['The recording is full', '60:00 of 60:00',
    'Not recording - QuillMD Dictation Studio', ['Finish', 'Discard']]);
  assert.equal(flow.tones(before).length, 1, 'told at once');
  assert.equal(media.live.readyState, 'ended');
  await settle(20);
  assert.equal(flow.size, 3600 * 32000, 'an hour to the sample');
  assert.equal(flow.pieces.length, 246, '240 pieces and what the pauses cut');
  assert.deepEqual(flow.pieces.filter(({ take }) => take).map(({ gap }) => gap), ['', ...Array(6).fill('paused:21')]);
  flow.whole();
  // the sign-in was kept by the visit alone: a ping a minute while it recorded
  assert.ok(flow.pings.filter(([, poll]) => !poll).length >= 55);
  assert.deepEqual([flow.over, flow.idleDialog.open], [false, false]);
  await flow.press('visit-finish');
  assert.deepEqual([flow.state, D.page.screen], ['transcribing', 'status']);
  assert.deepEqual(finishes(), [{ segment_count: 246, byte_total: 115200000 }]);
  D.endAll('test');
});

test('ten minutes before a visit\'s end the page says so, once, as they begin', async () => {
  const flow = await visiting({ shell: { seconds: 1200 } });
  await flow.start();
  await flow.room(598000, { step: 500 });
  assert.equal(flow.lines(), '');
  await flow.room(1500, { step: 500 });
  assert.equal(flow.lines(), 'Ten minutes are left. Keep some for what you found and what you plan.');
  D.endAll('test');
});

test('without a connection it records on, says how much waits, and sends it in order once the server is back', async () => {
  for (const minutes_ of [3, 10]) {
    const flow = await visiting();
    await flow.start();
    await flow.room(59000, { step: 500 });
    const stored = flow.pieces.length;
    flow.offline = true;
    await flow.room(minutes_ * 60000, { step: 500 });
    assert.deepEqual([flow.sign(), flow.pieces.length], ['Recording', stored]);
    assert.deepEqual([flow.lines(), flow.last()], ['', `Not sent yet: ${minutes_} minutes. Keep this page open.`]);
    assert.deepEqual(['Lines', 'Last'].map(name => flow.one(`#visit${name}`).attr('aria-live')), ['polite', null], 'no screen reader says it every minute');
    assert.equal(flow.one('#visitLines #visitLast'), null);
    assert.equal(flow.idleDialog.open, false);
    assert.deepEqual(flow.tones(), [], 'nothing is lost, so nothing sounds');
    flow.offline = false;
    await flow.room(40000, { step: 500 });
    assert.deepEqual([flow.lines(), flow.last()], ['', ''], `${minutes_}: all of it is sent`);
    await flow.press('visit-pause');
    await settle(20);
    assert.deepEqual(flow.pieces.map(({ index }) => index), flow.pieces.map((_, i) => i + 1));
    flow.whole();
    D.endAll('test');
  }
});

test('an answer that never comes is given up after a minute: the same piece goes again, and nothing behind it is lost or doubled', async () => {
  const flow = await visiting();
  await flow.start();
  let kept = 0;
  const pings = [];
  flow.answer = (url, method, init) => {  // the third piece is stored; its answer never comes. Nor does any of the ping's
    if (url === D.ACTIVITY_URL && kept) {
      pings.push(init.signal);
      return { hold: true };
    }
    if (!url.endsWith('/segments') || init.headers['X-Dictation-Segment'] !== '3' || kept++) return undefined;
    const own = flow.answer;
    flow.answer = () => undefined;
    flow.serve(url, init);
    flow.answer = own;
    return { hold: true };
  };
  await flow.room(50000, { step: 500 });
  assert.deepEqual([flow.pieces.length, flow.last()], [3, ''], 'one piece on its way is no word to the doctor');
  await flow.room(50000, { step: 500 });
  assert.equal(flow.sign(), 'Recording');
  assert.equal(flow.pieces.length, 3, 'one at a time: the fourth waits for the third\'s answer');
  assert.equal(flow.last(), 'Not sent yet: 1 minute. Keep this page open.');
  await flow.room(20000, { step: 500 });
  const third = flow.calls('/segments').filter(({ headers }) => headers['X-Dictation-Segment'] === '3');
  assert.equal(third.length, 2);
  assert.deepEqual([third[0].headers, sha(third[0].body)], [third[1].headers, sha(third[1].body)], 'the same number, key and bytes');
  assert.equal(flow.pieces.length, 8);
  await flow.room(20000, { step: 500 });
  assert.ok(pings.length >= 2 && pings[0].aborted, 'a ping without an answer is given up too, and holds back no later one');
  await flow.press('visit-pause');
  flow.whole();
  D.endAll('test');
});

// --- a visit: what stops its sound ---
// Its takes as the server has them: what each says of the gap before it.
const gaps = flow => flow.pieces.filter(({ take }) => take).map(({ gap }) => gap);
const unplug = how => { media.live.lose(how); if (how === 'ended') media.device = null; };
const plug = async (device = 'device-synthetic') => {
  media.device = device;
  media.dispatchEvent(new Event('devicechange'));
  await settle(20);
};
// a device that slept for so long: the clock of the wall went on, its timers and its sound did not; `first` is what wakes first
const slept = async (flow, ms, first = 'sound') => {
  clock.wall += ms;
  for (const timer of timers.list) if (timer.at <= clock.wall) timer.at = clock.wall + (first === 'sound' ? 150 : 1);
  await flow.room(3000);
};

test('the microphone lost for twenty seconds: told at once, with three tones, and it goes on by itself, the gap told and kept', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(30000);
  const since = clock.wall;
  unplug('ended');
  await settle(20);
  assert.deepEqual([flow.sign(), doc.title, flow.buttons()], ['NOT RECORDING', 'Not recording - QuillMD Dictation Studio', ['Pause']]);
  assert.equal(flow.one('#visitWhy').text, `${D.MIC_LOST_TEXT} ${D.COMES_BACK_TEXT}`);
  assert.deepEqual(flow.tones(since), ['0 loud']);
  assert.deepEqual([flow.one('#visitLevel'), flow.lines()], [null, ''], 'no level stands there, and nobody is told to say that it records');
  assert.ok(flow.status.textContent.startsWith('NOT RECORDING'), 'a screen reader is told');
  await flow.room(20100);
  assert.deepEqual(flow.tones(since), ['0 loud', '20 loud']);
  await plug();
  assert.deepEqual(media.asks.at(-1), { ...D.MICROPHONE, deviceId: { exact: 'device-synthetic' } }, 'the same microphone alone');
  assert.equal(flow.sign(), 'NOT RECORDING', 'until its sound is there');
  await flow.room(5000);
  assert.deepEqual([flow.sign(), doc.title], ['Recording', 'Recording - QuillMD Dictation Studio']);
  assert.ok(flow.one('#visitLevel'));
  assert.equal(flow.lines(), 'Say once: “We\'re recording now, and everyone here has agreed.”20 seconds of this visit were not recorded.');
  await flow.press('visit-pause');
  assert.deepEqual(gaps(flow), ['', 'lost:20']);
  assert.ok(flow.pieces.filter(({ release }) => release).length === 2, 'each take says where it ended');
  flow.whole();
  D.endAll('test');
});

test('the sign is as high whatever it says, so Pause stays under the hand as a loss is told', () => {
  const [, ...states] = fs.readFileSync(path.join(STATIC, 'dictation.css'), 'utf8').match(/^\.visit-sign.*$/gm);
  assert.ok(states.length);
  for (const rule of states) assert.doesNotMatch(rule, /[{;](?:padding|margin|border|font|line-height)(?:-(?:block|top|bottom|width|size))?:/);
});

test('on a narrow screen every sign is as high as the longest, and Resume has its line to itself; on any other Finish stands well apart', () => {
  const css = fs.readFileSync(path.join(STATIC, 'dictation.css'), 'utf8');
  const [wide, rest] = css.split('\n@media (max-width:480px){\n');
  const [narrow] = rest.split('\n}');
  const has = (rules, rule) => assert.ok(rules.split('\n').some(line => line.trim() === rule), rule);
  assert.match(wide, /\n\.visit-sign\{[^}]*;padding:12px 0;font:[^}]*\/1\.2 /);
  // two lines, and the room over and under them; a sign of one line stands in the middle of that
  has(narrow, '.visit-sign{align-content:center;min-height:calc(2.4em + 24px)}');
  has(wide, '.visit [data-action="visit-resume"]{margin-right:16px}');
  has(narrow, '.visit [data-action="visit-resume"]{margin:0 calc(100% - 168px) 16px 0}');  // its margin fills the line
});

test('the sign of a visit that does not record yet stands in a box of its own shape; the one that records in none', async () => {
  const css = fs.readFileSync(path.join(STATIC, 'dictation.css'), 'utf8').split('\n');
  const boxed = css.find(rule => /^\.visit-sign:is\([^}]*background:var\(--warn-bg\)/.test(rule));
  assert.match(boxed, /^\.visit-sign:is\(\.opening,\.paused,\.full,\.lost,\.refused\)\{/);
  assert.ok(css.includes('.visit-sign.opening{outline:3px dashed;outline-offset:-3px}'), 'an edge takes no room, and is seen without its colour');
  assert.ok(css.includes('.visit-sign.opening{margin-inline:-16px}'), 'nor does its box: the words stand where the next sign\'s will');
  assert.deepEqual(css.filter(rule => /^\s*\.visit-sign\b[^{]*recording/.test(rule)).map(rule => rule.split('{')[0]), ['.visit-sign.recording::before']);
  const flow = await visiting();
  await flow.start();
  const looks = () => [flow.sign(), flow.one('#visitSign').attr('class')];
  assert.deepEqual(looks(), ['Recording', 'visit-sign recording']);
  await flow.press('visit-pause');
  await flow.press('visit-resume');
  assert.deepEqual(looks(), ['Not recording yet', 'visit-sign opening']);
  await flow.room(1000);
  assert.deepEqual(looks(), ['Recording', 'visit-sign recording']);
  D.endAll('test');
});

test('on a telephone a patient\'s name takes two lines at most, with the day under it, and no word of a table stands under its Edit', async () => {
  const [wide, narrow] = fs.readFileSync(path.join(STATIC, 'dictation.css'), 'utf8').split('\n@media (max-width:480px){\n');
  assert.ok(narrow.split('\n}')[0].includes('\n  #visitTitle+.subtitle span{display:-webkit-inline-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;max-width:100%;'
    + 'overflow:hidden;vertical-align:bottom}'));
  // how far a shadow to the left still darkens: its offset and its blur, less what it is drawn in; the last column ends 8 px before
  const [left, blur, spread] = wide.match(/\.row-edit\{[^}]*box-shadow:(-?\d+)px 0 (\d+)px (-?\d+)px/).slice(1).map(Number);
  assert.ok(blur + spread - left <= 8, `${blur + spread - left} px`);
  const flow = await visiting({ stored: { typed: { patient: 'Synthetic <Patient>' } }, address: `#d/${DICTATION_ID}` });
  const line = flow.one('#visitTitle').parent.one('.subtitle');
  assert.deepEqual([line.one('span').text, line.text], ['Synthetic <Patient> -', `Synthetic <Patient> - ${STARTED}`], 'the name alone is cut');
  D.endAll('test');
});

test('the microphone lost for two minutes: after one the visit is paused, and only Resume goes on', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(30000);
  const since = clock.wall;
  unplug('ended');
  await flow.room(59000);
  assert.equal(flow.sign(), 'NOT RECORDING');
  await flow.room(2000);
  assert.deepEqual([flow.sign(), flow.one('#visitWhy').text, flow.buttons()],
    ['Paused - not recording', D.MIC_LOST_TEXT, ['Resume', 'Finish', 'Discard']]);
  const asked = media.asks.length;
  await plug();
  await flow.room(59000);
  assert.deepEqual([flow.sign(), media.asks.length], ['Paused - not recording', asked], 'a microphone back later opens nothing');
  await flow.room(660000, { step: 500 });
  assert.deepEqual(flow.tones(since), [...Array.from({ length: 18 }, (_, i) => `${i * 20} loud`), '520 soft', '700 soft'],
    'every twenty seconds, for five minutes in the pause too, then softly every three minutes');
  await flow.press('visit-resume');
  assert.deepEqual([flow.sign(), flow.one('#visitLevel'), flow.lines()], ['Not recording yet', null, ''], 'before its first sound');
  await flow.room(5000);
  assert.equal(flow.sign(), 'Recording');
  await flow.press('visit-pause');
  assert.deepEqual(gaps(flow), ['', 'lost:781']);
  flow.whole();
  D.endAll('test');
});

test('another microphone in the lost one\'s place is not taken by itself, whatever the browser calls it', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  unplug('ended');
  await plug('another');
  await flow.room(2000);
  assert.deepEqual([flow.sign(), media.live.readyState], ['NOT RECORDING', 'ended'], 'the exact one is asked for, and is not there');
  // "default" stays "default" while another device stands behind it: what it is made of tells them apart
  await flow.press('visit-pause');
  await flow.press('visit-resume');
  await flow.room(2000);
  assert.equal(flow.sign(), 'Recording', 'the doctor\'s own Resume takes what is there');
  const { getUserMedia } = media;
  media.getUserMedia = async constraints => {
    const stream = await getUserMedia(constraints);
    const [track] = stream.getTracks();
    const settings = track.getSettings();
    track.getSettings = () => ({ ...settings, groupId: 'a headset' });
    return stream;
  };
  media.live.lose('ended');
  await settle(20);
  await flow.room(3000);
  assert.deepEqual([flow.sign(), media.live.readyState], ['NOT RECORDING', 'ended'], 'let go of again');
  D.endAll('test');
});

test('a muted microphone, an audio engine that stands still, and no sound at all are losses; a second of it is none', async () => {
  for (const [name, stop, back] of [
    ['muted', () => { unplug('mute'); }, () => { media.live.muted = false; }],
    ['a telephone call', () => { FakeContext.made.findLast(context => context.module).become('interrupted'); }, () => {}],
  ]) {
    const flow = await visiting();
    await flow.start();
    await flow.room(5000);
    stop();
    await flow.room(900, { thread: false });
    assert.equal(flow.sign(), 'Recording', name);
    await flow.room(200, { thread: false });
    assert.deepEqual([flow.sign(), flow.one('#visitWhy').text], ['NOT RECORDING', `${D.MIC_LOST_TEXT} ${D.COMES_BACK_TEXT}`], name);
    back();
    await flow.room(3000);
    assert.equal(flow.sign(), 'Recording', `${name}: the same microphone goes on`);
    await flow.press('visit-pause');
    assert.deepEqual(gaps(flow), ['', 'lost:1'], name);
    flow.whole();
    D.endAll('test');
  }
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  media.live.lose('mute');
  await flow.room(500);
  media.live.muted = false;
  await flow.room(2000);
  assert.deepEqual([flow.sign(), flow.tones()], ['Recording', []], 'muted for half a second');
  await flow.room(6900, { thread: false });
  assert.deepEqual([flow.sign(), flow.one('#visitWhy').text], ['NOT RECORDING', `${D.MIC_SILENT_TEXT} ${D.COMES_BACK_TEXT}`], 'nothing came for five seconds');
  await flow.room(52000, { thread: false });
  assert.equal(flow.sign(), 'NOT RECORDING');
  await flow.room(2500, { thread: false });
  assert.equal(flow.sign(), 'Paused - not recording', 'a minute after the last sound, not after it was told');
  D.endAll('test');
});

test('zeros alone for a minute are no recording: paused, and the gap begins with them', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(20000);
  const since = clock.wall;
  await flow.room(58000, { zeros: true });
  assert.equal(flow.sign(), 'Recording');
  await flow.room(3000, { zeros: true });
  assert.deepEqual([flow.sign(), flow.one('#visitWhy').text], ['Paused - not recording', D.MIC_SILENT_TEXT]);
  assert.deepEqual(flow.tones(since), ['60 loud']);
  await flow.press('visit-resume');
  await flow.room(5000, { zeros: true });
  assert.equal(flow.sign(), 'Not recording yet', 'zeros are not said to be a recording');
  await flow.room(10000, { zeros: true });
  assert.equal(flow.sign(), 'NOT RECORDING');
  await flow.press('visit-pause');
  await flow.press('visit-resume');
  await flow.room(2000);
  assert.equal(flow.sign(), 'Recording');
  await flow.press('visit-pause');
  assert.equal(gaps(flow)[1], 'lost:77', 'from the last sound to the next one, whatever was pressed between them');
  assert.equal(flow.lines(), '1 minute of this visit was not recorded.');
  flow.whole();
  D.endAll('test');
});

test('a computer asleep: three seconds are a gap that is told, ten minutes a pause; whichever wakes first', async () => {
  for (const first of ['sound', 'timer']) {
    const flow = await visiting();
    await flow.start();
    await flow.room(70000);
    const since = clock.wall;
    await slept(flow, 3000, first);
    assert.equal(flow.sign(), 'Recording', first);
    assert.equal(flow.lines(), '3 seconds of this visit were not recorded.');
    assert.deepEqual(flow.tones(since), [], 'too short to sound for');
    await slept(flow, 8000, first);
    assert.equal(flow.sign(), 'Recording', first);
    assert.equal(flow.tones(since).length, 1);
    assert.equal(flow.lines(), '11 seconds of this visit were not recorded.');
    const kept = flow.kept;
    await slept(flow, 600000, first);
    assert.deepEqual([flow.sign(), flow.one('#visitWhy').text], ['Paused - not recording',
      'Nothing was recorded for 10 minutes: this device was asleep, or something else had its microphone.'], first);
    assert.equal(media.live.readyState, 'ended');
    assert.equal(flow.size, kept, 'nothing heard after so long a sleep is kept');
    assert.ok(FakeNode.made.at(-1).sent.every(allZero), 'neither here');
    flow.kept = kept;
    await flow.press('visit-resume');
    await flow.room(2000);
    await flow.press('visit-pause');
    assert.deepEqual(gaps(flow).slice(0, 3), ['', 'lost:3', 'lost:8']);
    assert.match(gaps(flow)[3], /^lost:60[0-9]$/);
    assert.equal(gaps(flow).length, 4);
    D.endAll('test');
  }
});

test('a hidden tab ends nothing while its sound goes on; where the browser takes the sound, that is told as a loss', async () => {
  const flow = await visiting();
  await flow.start();
  const lock = flow.locks.at(-1);
  assert.deepEqual([flow.locks.length, lock.type, lock.on], [1, 'screen', true], 'the screen is kept on');
  doc.hidden = true;
  D.onVisibility();
  await flow.room(120000);
  assert.deepEqual([flow.sign(), flow.tones()], ['Recording', []]);
  doc.hidden = false;
  D.onVisibility();
  await settle(20);
  assert.equal(flow.locks.length, 2, 'the screen is kept on again');
  doc.hidden = true;
  D.onVisibility();
  unplug('mute');
  media.refused = true;  // a page behind another gets no microphone
  const since = clock.wall;
  await flow.room(10000);
  assert.equal(flow.sign(), 'NOT RECORDING');
  assert.deepEqual(flow.tones(since), ['1 loud']);
  media.refused = false;
  doc.hidden = false;
  D.onVisibility();
  await flow.room(3000);
  assert.equal(flow.sign(), 'Recording', 'asked for again when the page is shown');
  await flow.press('visit-pause');
  flow.whole();
  D.endAll('test');
});

// --- a visit: hands, tabs and the page around it ---
test('a page loaded again shows the visit paused, asks for no microphone, and goes on behind the last piece the server has', async () => {
  const pieces = [1, 2, 3].map(index => ({ index, key: `key ${index}`, digest: '', size: index < 3 ? 480000 : 32000, gap: '', take: index === 1, release: '' }));
  const flow = await visiting({ address: `#d/${DICTATION_ID}`, stored: { pieces, size: 992000 }, silent: true });
  assert.deepEqual([flow.sign(), doc.title, flow.buttons()], ['Paused - not recording', 'Not recording - QuillMD Dictation Studio', ['Resume', 'Finish', 'Discard']]);
  assert.deepEqual([media.asks.length, FakeContext.made.filter(context => context.module).length], [0, 0]);
  assert.equal(flow.one('#clock').text, '0:31 of 60:00');
  assert.deepEqual([flow.lines(), flow.last()], [D.NO_TONES_TEXT, `What was sent of this visit ends at 0:31 (${LAST_SOUND}). What was said after that is not in it.`]);
  await flow.room(20000);
  VisitContext.silent = false;
  await flow.press('visit-resume');
  await flow.room(30000);
  assert.equal(flow.sign(), 'Recording');
  assert.equal(flow.one('#clock').text.slice(0, 4), '1:00');
  await flow.press('visit-pause');
  assert.deepEqual(flow.pieces.slice(3).map(({ index, gap }) => [index, gap]), [[4, 'lost:61'], [5, ''], [6, '']], 'forty seconds before the page, twenty and more on it');
  await flow.press('visit-finish');
  assert.deepEqual(finishes(), [{ segment_count: 6, byte_total: 992000 + flow.kept }]);
  assert.deepEqual(flow.problems, []);
  D.endAll('test');
});

test('a second press within a moment, a held key, a click elsewhere, Escape and Space change nothing', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  timers.advance(1000);
  press(flow, doing('visit-pause'));
  timers.advance(100);
  press(flow, doing('visit-resume'));  // the second half of a double press, on the button that took its place
  await settle(20);
  await flow.room(500);
  assert.equal(flow.sign(), 'Paused - not recording');
  assert.equal(media.asks.length, 1);
  await flow.press('visit-resume');
  await flow.room(3000);
  for (let i = 0; i < 40; i++) {  // Enter held on Pause: a click with every repeat
    press(flow, flow.one(doing('visit-pause')) ? doing('visit-pause') : doing('visit-resume'), 0);
    timers.advance(33);
    await settle(1);
  }
  await flow.room(300);
  assert.equal(flow.sign(), 'Paused - not recording', 'one act');
  await flow.press('visit-resume');
  await flow.room(3000);
  assert.equal(flow.sign(), 'Recording');
  const stopped = [];
  const key = (code, target = { tagName: 'BODY' }) => ({ code, key: code === 'Space' ? ' ' : code, target, preventDefault: () => stopped.push(code) });
  for (const event of [key('Space'), key('Escape'), key('Enter'), key('Space', { tagName: 'BUTTON', closest: () => null }), key('ArrowDown')]) {
    D.onKeyDown(event);
    D.onKeyUp(event);
  }
  D.onClick({ detail: 1, target: { closest: () => null } });
  await flow.room(2000);
  assert.deepEqual([flow.sign(), stopped], ['Recording', []], 'the browser\'s own Space on a button stays its press');
  await flow.press('visit-pause');
  flow.whole();
  D.endAll('test');
});

test('leaving a visit that records asks first; Stay goes on, Leave pauses it, sends the rest and shows the list', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  await at('');  // the browser's Back
  assert.deepEqual([hash.value, D.page.screen, flow.sign()], [`#d/${DICTATION_ID}`, 'visit', 'Recording']);
  assert.equal(flow.one('[role="alert"].notice').text, 'Leaving this screen pauses this visit.Stay here Leave');
  assert.equal(flow.screen.state.focused.at(-1), 'visitStay');
  await at(hash.value);  // the event of the address put back
  assert.ok(flow.one('#visitStay'), 'still asked');
  const visit = flow.visit();
  await flow.press('visit-stay');
  await flow.room(5000);
  assert.deepEqual([flow.one('#visitStay'), flow.sign()], [null, 'Recording']);
  assert.ok(asksToStay(), 'the browser asks before the page is closed');
  await at('#practice');
  flow.answer = url => (url.endsWith('/segments') ? 'offline' : undefined);
  await flow.press('visit-leave');
  await at(hash.value);
  assert.deepEqual([hash.value, D.page.screen, media.live.readyState], ['#practice', 'practice', 'ended']);
  assert.equal(doc.title, 'QuillMD Dictation Studio');
  assert.ok(asksToStay(), 'it still holds what is not sent');
  await flow.room(200000, { step: 500 });
  assert.deepEqual([flow.tones(), FakeContext.made.filter(({ state }) => state !== 'closed').length], [[], 0], 'nothing sounds behind another screen');
  flow.answer = () => undefined;
  await flow.room(31000, { step: 500 });
  flow.whole();
  assert.equal(asksToStay(), false);
  assert.ok(!timers.list.some(({ id }) => id === visit.timer), 'on no screen, with nothing left to send, it is looked after no more');
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual([flow.visit(), flow.sign(), flow.buttons()], [visit, 'Paused - not recording', ['Resume', 'Finish', 'Discard']]);
  assert.deepEqual([flow.lines(), flow.last()], ['', ''], 'when its last sound came is not said by the server\'s clock where this page heard it');
  await flow.press('visit-resume');
  await flow.room(2000);
  const since = clock.wall;
  unplug('ended');
  await settle(20);
  assert.deepEqual(flow.tones(since), ['0 loud'], 'its tones were let go of with the screen, and are there again');
  await flow.press('visit-pause');
  assert.match(gaps(flow)[1], /^paused:/, 'the doctor left it by their own press');
  D.endAll('test');
});

test('the idle warning never comes over a visit that records, and the usual sign-out comes in a pause once all of it is sent', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(1800000, { step: 500 });
  assert.deepEqual([flow.sign(), flow.idleDialog.open, flow.over], ['Recording', false, false]);
  flow.answer = url => (url.endsWith('/segments') ? { status: 503, body: { error: CONTRACT.sentences.segment_not_stored } } : undefined);
  await flow.press('visit-pause');
  await flow.room(780000, { step: 500 });
  assert.equal(flow.idleDialog.open, false, 'not while something waits');
  flow.answer = () => undefined;
  await flow.room(31000);
  flow.whole();
  const pings = flow.pings.length;
  await flow.room(700000, { step: 500 });
  assert.deepEqual([flow.idleDialog.open, flow.pings.slice(pings).filter(([, poll]) => !poll)], [false, []], 'a pause keeps no sign-in');
  await flow.room(90000, { step: 500 });
  assert.equal(flow.idleDialog.open, true, 'thirteen minutes after the last piece');
  const form = element({ tagName: 'FORM' });
  const ask = doc.querySelector;
  doc.querySelector = selector => (selector === '#signoutForm' ? form : ask(selector));
  await flow.room(121000);
  assert.deepEqual([form.submitted, D.page.visits.size, flow.visit()], [1, 0, null]);
  D.endAll('test');
});

test('five minutes without a voice are asked about once; a voice or a press goes on, nobody\'s answer pauses it', async () => {
  const flow = await visiting();
  await flow.start();
  const quiet = async () => {
    const since = clock.wall;
    await flow.room(310000, { step: 500, talk: false });
    assert.match(flow.one('[role="alert"].notice')?.text ?? '', /^Still in the visit\?/);
    assert.equal(flow.sign(), 'Recording');
    return flow.tones(since);
  };
  assert.deepEqual((await quiet()).map(each => each.split(' ')[1]), ['soft']);
  await flow.room(6000);
  assert.equal(flow.one('.notice'), null, 'a voice is the answer');
  const pause = flow.one('#visitTurn');
  await flow.room(20000);
  assert.equal(flow.one('#visitTurn'), pause, 'and while people talk nothing is drawn anew under the hand');
  await quiet();
  await flow.press('visit-here');
  assert.deepEqual([flow.one('.notice'), flow.sign()], [null, 'Recording']);
  await quiet();
  const since = clock.wall;
  await flow.room(110000, { step: 500, talk: false });
  assert.equal(flow.sign(), 'Recording', 'who examines in silence has two minutes to answer');
  await flow.room(11000, { step: 500, talk: false });
  assert.deepEqual([flow.sign(), flow.one('#visitWhy').text], ['Paused - not recording', D.NOBODY_TEXT]);
  assert.match(flow.tones(since)[0], /loud$/);
  flow.whole();
  D.endAll('test');
});

test('an empty room whose noise goes up and down by six decibels is asked about; a talk fifteen decibels over the noise of its room never is', async () => {
  for (const [rooms, asked] of [[[90, 180], true], [[500, 2800], false]]) {
    const flow = await visiting();
    await flow.start();
    for (let gone = 0; gone < 460000 && !flow.one('[role="alert"].notice'); gone += 4000) await flow.room(4000, { step: 500, noise: rooms[gone / 4000 % 2] });
    assert.deepEqual([Boolean(flow.one('[role="alert"].notice')), flow.sign()], [asked, 'Recording'], rooms.join());
    D.endAll('test');
  }
});

test('Discard in mid-visit with forty pieces waiting: asked first, nothing sent meanwhile, everything zero; refused, all of it goes on', async () => {
  for (const refused of [true, false]) {
    const flow = await visiting();
    await flow.start();
    const buffers = track(flow.visit(), FakeNode.made.at(-1));
    flow.offline = true;
    await flow.room(600000, { step: 500 });
    await flow.press('visit-pause');
    flow.offline = false;
    assert.equal(flow.visit().queue.length, 41);
    press(flow, doing('discard'));
    assert.equal(flow.discardText.textContent, D.VISIT_DISCARD_TEXT);
    flow.answer = url => (url.endsWith('/discard') ? { hold: true } : undefined);
    const before = flow.calls('/segments').length;
    click({ action: 'discard-go' });
    await flow.room(50000, { step: 500 });
    assert.equal(flow.calls('/segments').length, before, 'nothing is sent while the question is out');
    assert.deepEqual([flow.sign(), flow.buttons(), flow.lines()], ['This visit is being discarded.', ['Your dictations'], ''], 'nothing else is done meanwhile');
    flow.answer = () => undefined;
    if (refused) {
      heldOut(url => url.endsWith('/discard')).release({ status: 409, body: { error: CONTRACT.sentences.discard_on_hold } });
      await flow.room(5000);
      assert.deepEqual([flow.said(), flow.sign(), flow.buttons()], [CONTRACT.sentences.discard_on_hold, 'Paused - not recording', ['Resume', 'Finish', 'Discard']]);
      flow.whole();
    } else {
      flow.state = 'discarded';
      heldOut(url => url.endsWith('/discard')).release({ status: 200, body: { id: flow.id, discarded: true } });
      await flow.room(5000);
      assert.equal(flow.calls('/segments').length, before, 'nothing of it is sent any more');
      assert.deepEqual([D.page.visits.size, hash.value], [0, '']);
    }
    assert.ok(buffers().length > 40 && buffers().every(allZero), 'every buffer is zero');
    D.endAll('test');
  }
});

test('a Discard with no answer goes out again until there is one, wherever the doctor is; nothing of the visit is sent meanwhile', async () => {
  const [again_, off] = ['This visit is not deleted yet: the server could not be reached. It is tried again by itself. Keep this page open.', NO_ANSWER];
  const refusal = { status: 409, body: { error: CONTRACT.sentences.discard_on_hold } };
  const ends = { 'carried out': { status: 200, body: { id: DICTATION_ID, discarded: true } }, 'carried out before': { status: 404, body: { error: 'Not found.' } }, refused: refusal };
  for (const [name, end] of Object.entries(ends)) {
    const flow = await visiting();
    const none = name === 'refused' ? { status: 200, html: true } : off;  // a page in place of an answer is none
    await flow.start();
    await flow.room(20000);
    const buffers = everyBuffer(flow);
    flow.answer = url => (url.endsWith('/segments') ? off : undefined);
    await flow.press('visit-pause');
    const [first, { kept }] = [flow.visit(), flow];
    flow.answer = url => (url.endsWith('/discard') ? { hold: true } : undefined);
    press(flow, doing('discard'));
    click({ action: 'discard-go' });
    await settle(20);
    const [sent_, from] = [flow.calls('/segments').length, clock.wall];
    assert.deepEqual([flow.sign(), flow.one('#visitWhy'), flow.buttons(), flow.tones()], ['This visit is being discarded.', null, ['Your dictations'], []], name);
    flow.answer = url => (url.endsWith('/discard') ? none : undefined);
    await flow.room(61000, { step: 500 });
    assert.deepEqual([flow.sign(), flow.one('#visitWhy').text, asksToStay()], ['This visit is being discarded.', again_, true], name);
    await flow.press('visit-list');  // no question: it is not the doctor's to wait for
    await at(hash.value);
    assert.deepEqual([D.page.screen, flow.one('.row-state').text], ['list', 'This visit is being discarded.'], name);
    await flow.room(60000, { step: 500 });
    const tried = requests.filter(({ url }) => url.endsWith('/discard')).length;
    assert.equal(tried, 6, `${name}: after two, four, eight, sixteen and thirty seconds`);
    assert.equal(flow.calls('/segments').length, sent_, `${name}: nothing of it is sent for ${(clock.wall - from) / 1000} seconds`);
    // and on to the next patient
    let more = 0;
    const next = (url, method) => (url === '/api/dictations' && method === 'POST' ? { status: 201, body: { id: SECOND_ID, state: 'recording' } }
      : url === `/api/dictations/${SECOND_ID}/segments` ? { status: 201, body: { index: ++more } } : undefined);
    flow.answer = (url, method) => next(url, method) || (url.endsWith('/discard') ? none : undefined);
    await at('#visit');
    flow.tick();
    await flow.press('visit-start');
    await flow.room(2000);
    assert.deepEqual([flow.sign(), D.page.visits.size], ['Recording', 2], name);
    await flow.press('visit-pause');
    assert.deepEqual([flow.visit().busy, ...flow.head], [false, 'busy'], `${name}: the first still needs the page`);
    await flow.press('visit-resume');
    await flow.room(1000);
    flow.answer = (url, method) => next(url, method) || (url.endsWith('/discard') ? end : undefined);
    const drawn = flow.screen.main.innerHTML;
    await flow.room(31000);
    assert.deepEqual([flow.sign(), flow.tones(), flow.visit() === first], ['Recording', [], false], `${name}: the next one records on`);
    if (name === 'refused') {
      assert.deepEqual([flow.said(), D.page.visits.size, first.sign], [refusal.body.error, 2, 'Paused - not recording'], 'told where the doctor is');
      assert.equal(flow.size, kept, 'and it goes on as before: its sound is sent');
    } else {
      assert.deepEqual([flow.said(), D.page.visits.size, first.wiped], ['', 1, true], name);
      assert.ok(drawn.includes('Recording') && buffers().length > 1 && buffers().every(allZero), name);
      assert.equal(requests.filter(({ url }) => url === `/api/dictations/${DICTATION_ID}/segments`).length, sent_, `${name}: none of its sound went`);
    }
    D.endAll('test');
  }
});

test('a Discard needs the page until it is answered, with nothing else to send; refused, the pause stands again as it was, with its reason', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  unplug('ended');
  await flow.room(62000, { step: 500 });
  const [stood, why] = [standsAt(flow), flow.one('#visitWhy').text];
  assert.ok(why && !flow.visit().holds);
  flow.answer = url => (url.endsWith('/discard') ? { hold: true } : undefined);
  press(flow, doing('discard'));
  click({ action: 'discard-go' });
  await settle(20);
  assert.ok(asksToStay());
  heldOut(url => url.endsWith('/discard')).release({ status: 409, body: { error: CONTRACT.sentences.discard_on_hold } });
  await settle(20);
  assert.deepEqual([standsAt(flow), flow.one('#visitWhy').text, flow.said()], [stood, why, CONTRACT.sentences.discard_on_hold]);
  assert.equal(asksToStay(), false);
  D.endAll('test');
});

test('a Discard refused while the doctor is on the list: the row says again how the visit stands, and why is told; carried out, the row goes', async () => {
  for (const refused of [true, false]) {
    const flow = await visiting();
    await flow.start();
    await flow.press('visit-pause');
    flow.answer = url => (url.endsWith('/discard') ? { hold: true } : undefined);
    press(flow, doing('discard'));
    click({ action: 'discard-go' });
    await settle(20);
    await at('');
    assert.deepEqual(flow.all('.row-state').map(({ text }) => text), ['This visit is being discarded.']);
    const from = requests.length;
    if (!refused) flow.state = 'discarded';
    heldOut(url => url.endsWith('/discard')).release(refused ? { status: 409, body: { error: CONTRACT.sentences.discard_on_hold } }
      : { status: 200, body: { id: DICTATION_ID, discarded: true } });
    await settle(20);
    const asked = requests.slice(from).map(({ url }) => url).filter(url => url !== D.ACTIVITY_URL);
    assert.deepEqual([flow.all('.row-state').map(({ text }) => text), flow.said('listError'), asked],
      [refused ? ['Not finished: open it and press Finish to have the note written.'] : [], refused ? CONTRACT.sentences.discard_on_hold : '',
        ['/api/dictations']]);
    D.endAll('test');
  }
});

test('a visit whose piece was refused for good is kept while its Discard is out, also when its screen is left', async () => {
  for (const refused of [false, true]) {
    const flow = await visiting();
    await flow.start();
    await flow.room(9000);
    const full = url => (url.endsWith('/segments') ? { status: 409, body: { error: CONTRACT.sentences.recording_full } } : undefined);
    flow.answer = full;
    await flow.press('visit-pause');
    assert.deepEqual([flow.sign(), flow.buttons()], ['NOT RECORDING', ['Finish', 'Discard']]);
    flow.answer = url => full(url) || (url.endsWith('/discard') ? NO_ANSWER : undefined);
    press(flow, doing('discard'));
    click({ action: 'discard-go' });
    await flow.room(3000);
    await flow.press('visit-list');
    await at(hash.value);
    assert.deepEqual([flow.one('.row-state').text, asksToStay(), ...flow.head], ['This visit is being discarded.', true, 'busy']);
    flow.answer = url => full(url) || (refused && url.endsWith('/discard') ? { status: 409, body: { error: CONTRACT.sentences.discard_on_hold } } : undefined);
    await flow.room(31000);
    if (refused) {
      assert.equal(flow.said('listError'), CONTRACT.sentences.discard_on_hold);
      await at(`#d/${DICTATION_ID}`);
      assert.deepEqual([flow.sign(), flow.buttons()], ['NOT RECORDING', ['Finish', 'Discard']], 'what it held is still here');
    } else assert.deepEqual([flow.state, flow.all('.row').length, D.page.visits.size], ['discarded', 0, 0]);
    D.endAll('test');
  }
});

test('the newest list that was drawn stands: an older read answered late, or failed, draws nothing over it; but it is drawn while the newer one is out', async () => {
  const row = (id, state) => ({ id, state, recorded_as: 'visit', visit: { patient: 'Synthetic', ms: 9000 }, template: {}, times: { started: STARTED } });
  const list = (...rows) => ({ status: 200, body: { held: false, dictations: rows } });
  const [before, now, waits] = [list(row(DICTATION_ID, 'recording'), row(SECOND_ID, 'transcribing')), list(row(SECOND_ID, 'transcribing')), { hold: true }];
  const way = () => {  // to the list, whose own read is held
    hash.value = '';
    D.route();
    return settle(20);
  };
  const there = async flow => {  // on the list, whose next read by itself is held
    await at('');
    await flow.room(3000);
  };
  const discarded = async () => {  // the Discard is answered: the list is read again
    heldOut(url => url.endsWith('/discard')).release({ status: 200, body: { id: DICTATION_ID, discarded: true } });
    await settle(20);
  };
  const back = async () => {
    await at('#new');
    await at('');
  };
  const cases = [['the way there, then a Discard', [waits, now], way, discarded, before], ['its failure', [waits, now], way, discarded, 'offline'],
    ['a read by itself, then a Discard', [before, waits, now], there, discarded, before],
    ['the way there, left and come back', [waits, now], way, back, before],
    ['a read by itself, left and come back', [before, waits, now], there, back, before]];
  const begun = async lists => {
    const flow = await visiting();
    await flow.start();
    await flow.press('visit-pause');
    flow.answer = (url, method) => (url.endsWith('/discard') ? waits : url === '/api/dictations' && method === 'GET' ? lists.shift() : undefined);
    press(flow, doing('discard'));
    click({ action: 'discard-go' });
    await settle(20);
    return flow;
  };
  const answered = async answer => {
    heldOut(url => url === '/api/dictations').release(answer);
    await settle(20);
  };
  const shown = flow => [D.page.screen, flow.all('.row').length];
  for (const [name, lists, first, then, late] of cases) {
    const flow = await begun(lists);
    await first(flow);
    await then();
    assert.deepEqual(shown(flow), ['list', 1], name);
    await answered(late);
    assert.deepEqual(shown(flow), ['list', 1], `${name}: answered late`);
    D.endAll('test');
  }
  const flow = await begun([waits, waits]);
  await way();
  await discarded();
  await answered(before);
  assert.deepEqual(shown(flow), ['list', 2], 'the doctor has a list, however long the newer one takes');
  await answered(now);
  assert.deepEqual(shown(flow), ['list', 1]);
  D.endAll('test');
});

test('Pause is never refused, whatever else is out about the visit', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(3000);
  D.page.discardsOut = new Map([[flow.id, 1]]);
  await flow.press('visit-pause');
  assert.equal(flow.sign(), 'Paused - not recording');
  D.endAll('test');
});

// --- a visit: what the server says to it ---
const CONFLICT = { status: 409, body: { error: CONTRACT.sentences.segment_conflict } };
const OUTDATED_409 = { status: 409, body: { error: 'x', error_code: 'client_outdated' } };
const everyBuffer = flow => track(flow.visit(), FakeNode.made.at(-1));

test('a piece refused for good, as when another computer records the visit: NOT RECORDING and why, and what waits is kept until it is left', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(20000);
  const buffers = everyBuffer(flow);
  const since = clock.wall;
  flow.answer = url => (url.endsWith('/segments') ? { status: 400, body: { error: CONTRACT.sentences.segment_timing_unreadable } } : undefined);
  await flow.room(15000);
  assert.deepEqual([flow.sign(), flow.one('#visitWhy').text, flow.buttons(), doc.title], ['NOT RECORDING', 'The recording\'s timing could not be read.',
    ['Finish', 'Discard'], 'Not recording - QuillMD Dictation Studio'], 'no call to reload a page that alone holds the sound');
  assert.equal(media.live.readyState, 'ended');
  assert.match(flow.lines(), /1 minute of this visit is not sent\. Press Finish to try again\./);
  assert.match(flow.tones(since)[0], / loud$/);
  assert.equal(D.visitBusy(), false, 'the usual sign-out comes: nothing more can be done for it by itself');
  const sent_ = flow.calls('/segments').length;
  await flow.room(60000);
  assert.equal(flow.calls('/segments').length, sent_);
  await flow.press('visit-finish');  // tried once more, and refused once more
  assert.deepEqual([flow.calls('/segments').length, flow.sign(), flow.calls('/finish').length], [sent_ + 1, 'NOT RECORDING', 0]);
  await at('');
  assert.ok(flow.one('.notice').text.startsWith(D.LEAVE_LOST_TEXT));
  assert.ok(buffers().some(each => !allZero(each)), 'kept until then');
  await flow.press('visit-stay');
  flow.answer = () => undefined;
  await flow.press('visit-finish');
  assert.deepEqual([flow.state, D.page.screen], ['transcribing', 'status'], 'taken after all');
  flow.whole();
  assert.ok(buffers().every(allZero));
  D.endAll('test');

  const left = await visiting();
  await left.start();
  await left.room(20000);
  const lost = everyBuffer(left);
  left.answer = url => (url.endsWith('/segments') ? CONFLICT : undefined);
  await left.room(15000);
  await at('');
  await left.press('visit-leave');
  await at(hash.value);
  assert.ok(lost().length > 1 && lost().every(allZero), 'gone with its screen');
  assert.equal(D.page.visits.size, 0);
  D.endAll('test');
});

test('a piece refused after the visit was left is told on whatever screen the doctor is', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  flow.answer = url => (url.endsWith('/segments') ? { status: 503, body: { error: 'x' } } : undefined);
  await at('');
  await flow.press('visit-leave');
  await at(hash.value);
  flow.answer = url => (url.endsWith('/segments') ? CONFLICT : undefined);
  timers.advance(3000);
  await settle(20);
  assert.equal(flow.said('listError'), `${D.WENT_ON.get(CONTRACT.sentences.segment_conflict)} ${D.VISIT_LOST_TEXT}`);
  assert.equal(D.page.visits.size, 0);
  D.endAll('test');
});

test('CPT Studio updated in mid-visit: its pieces and its Finish are taken, and the notice waits until they are', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  flow.answer = (url, method) => (/\/(?:segments|finish|activity)$/.test(url) ? undefined : OUTDATED_409);
  await D.api('/api/dictations').catch(() => {});  // whatever tells the page of it
  assert.equal(flow.notice.hidden, true, 'nothing asks the doctor to reload a page that records');
  await flow.room(60000);
  assert.equal(flow.sign(), 'Recording');
  flow.offline = true;
  await flow.press('visit-pause');
  assert.equal(flow.notice.hidden, true);
  flow.offline = false;
  await flow.room(3000);
  assert.equal(flow.notice.hidden, false, 'said once all of it is sent');
  await flow.press('visit-finish');
  assert.deepEqual([flow.state, D.page.screen, flow.notice.hidden], ['transcribing', 'message', false]);
  flow.whole();
  D.endAll('test');
});

test('two hundred and forty pieces unsent: the visit pauses, loudly, and all of them still go', async () => {
  const flow = await visiting();
  await flow.start();
  flow.offline = true;
  for (let take = 0; take < 239 && flow.sign() === 'Recording'; take++) {
    await flow.press('visit-pause');
    await flow.press('visit-resume');
    await flow.room(300);
  }
  const since = clock.wall;
  await flow.room(16000);
  assert.deepEqual([flow.sign(), flow.one('#visitWhy').text], ['Paused - not recording', 'This page can hold no more of the recording unsent. '
    + 'Keep it open: all of it is sent once the server can be reached. Then press Resume.']);
  assert.match(flow.tones(since)[0], / loud$/);
  const waiting = flow.visit().queue.length;
  assert.ok(waiting >= D.MOST_WAITING && waiting <= D.MOST_WAITING + 1, String(waiting));
  await flow.press('visit-resume');
  assert.deepEqual([flow.said(), flow.sign(), flow.tones(clock.wall)], [D.HOUR_WAITS_TEXT, 'Paused - not recording', ['0 loud']]);
  flow.offline = false;
  await flow.room(31000);
  assert.equal(flow.pieces.length, waiting);
  flow.whole();
  await flow.press('visit-resume');
  await flow.room(2000);
  assert.equal(flow.sign(), 'Recording');
  D.endAll('test');
});

test('a visit in another tab of this browser pauses this one, loudly; this one tells the others when its sound begins', async () => {
  const flow = await visiting();
  await flow.start();
  const news = () => flow.news.filter(([channel]) => channel === D.VISIT_CHANNEL);
  assert.deepEqual(news(), [[D.VISIT_CHANNEL, { id: DICTATION_ID, records: true }]], 'nothing but which one, and that it records');
  await flow.room(5000);
  const since = clock.wall;
  flow[D.VISIT_CHANNEL].onmessage({ data: { id: SECOND_ID, records: false } });  // one that was finished there
  await settle(20);
  assert.deepEqual([flow.sign(), flow.tones(since)], ['Recording', []]);
  flow[D.VISIT_CHANNEL].onmessage({ data: { id: SECOND_ID, records: true } });
  await settle(20);
  assert.deepEqual([flow.sign(), flow.one('#visitWhy').text, flow.tones(since)],
    ['Paused - not recording', 'Another tab began to record, so this visit was paused.', ['0 loud']]);
  await flow.room(200000);
  assert.deepEqual(flow.tones(since), ['0 loud', '180 soft'], 'once, for the doctor pressed the button there');
  await flow.press('visit-resume');
  await flow.room(2000);
  assert.equal(news().length, 2);
  await flow.press('visit-pause');
  assert.match(gaps(flow)[1], /^lost:/, 'nobody pressed Pause here');
  flow.whole();
  D.endAll('test');
});

test('Finish with sound still to send: how much, and that the page must stay; tried until it is answered', async () => {
  const flow = await visiting();
  await flow.start();
  flow.offline = true;
  await flow.room(130000, { step: 500 });
  await flow.press('visit-pause');
  await flow.press('visit-finish');
  assert.deepEqual([flow.sign(), flow.buttons(), doc.title, flow.lines(), flow.last()], ['Sending the last 3 minutes. Keep this page open.', ['Your dictations'],
    'QuillMD Dictation Studio', D.TRIED_AGAIN_TEXT, '']);
  await flow.room(120000);
  assert.equal(flow.state, 'recording');
  await flow.press('visit-list');
  await at(hash.value);
  assert.ok(flow.one('.notice').text.startsWith(D.LEAVE_SENDING_TEXT));
  flow.offline = false;
  let lost = 0;
  flow.answer = (url, method, init) => {  // the first Finish is carried out and its answer lost
    if (!url.endsWith('/finish') || lost++) return undefined;
    flow.answer = () => undefined;
    flow.serve(url, init);
    return 'offline';
  };
  await flow.press('visit-leave');
  await at(hash.value);
  assert.equal(D.page.screen, 'list');
  await flow.room(40000);
  assert.deepEqual([flow.state, flow.calls('/finish').length, D.page.visits.size, D.page.screen], ['transcribing', 2, 0, 'list'], 'sent and finished from the list');
  flow.whole();
  D.endAll('test');
});

test('a Finish the server refuses is said over the visit as the server has it', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  await flow.press('visit-pause');
  flow.answer = url => (url.endsWith('/finish') ? { status: 409, body: { error: CONTRACT.sentences.recording_incomplete } } : undefined);
  await flow.press('visit-finish');
  assert.deepEqual([flow.said(), flow.sign(), flow.buttons()], [CONTRACT.sentences.recording_incomplete, 'Paused - not recording', ['Resume', 'Finish', 'Discard']]);
  D.endAll('test');
});

// --- a visit: its start screen and its start ---
const posted = () => requests.filter(({ url, method }) => method === 'POST' && url === '/api/dictations').map(({ body }) => JSON.parse(body));
const atStart = async options => {
  const flow = await visiting({ address: '#visit', ...options });
  flow.one('#typed-patient').attrs.value = 'Synthetic <Patient>';
  flow.tick();
  return flow;
};
const NOT_REACHED = 'The server could not be reached. Check the connection and try again.';
const locked = flow => ['typed-patient', 'template', 'agreed'].map(id => flow.one(`#${id}`).attr('disabled') !== null);

test('the start screen: the server\'s words, a box never ticked, one kind picker folded away, and no way there while visits are not open', async () => {
  const flow = await visiting({ address: '#visit' });
  assert.deepEqual([flow.one('h1').text, flow.one('.say').text, flow.all('.note').map(({ text }) => text)],
    [D.VISIT_TITLE, VISIT.say_first, [VISIT.if_asked, ...VISIT.tips]]);
  assert.deepEqual([flow.one('#agreed').attr('checked'), flow.one('#agreed').parent.text.trim()], [null, VISIT.agreed_text]);
  assert.equal(flow.one('details').attr('open'), null);
  assert.equal(flow.one('#visitKind').text, `Kind of document: ${D.VISIT_AUTO_TITLE}`);
  assert.equal(optionsOf(flow.one('#template'))[0][1], D.VISIT_AUTO_TITLE);
  assert.deepEqual(textsOf(flow.all('.actions button')), ['Start recording', 'Your dictations']);
  D.onChange({ target: { id: 'template', value: 'gi.colonoscopy', tagName: 'SELECT', closest: () => null } });
  assert.equal(flow.one('#visitKind').text, 'Kind of document: Colonoscopy');
  flow.tick();
  await flow.press('visit-start');
  assert.deepEqual([posted()[0].template_id, 'auto' in posted()[0]], ['gi.colonoscopy', false]);
  D.endAll('test');

  const closed = await visiting({ shell: { open: false }, address: '#visit' });
  const [others, last] = [['Your passkeys', 'Practice details'], 'New dictation'];
  assert.deepEqual([D.page.screen, textsOf(closed.all('.screen-head button'))], ['list', [...others, last]]);
  D.endAll('test');
  const list = await visiting();
  assert.deepEqual(textsOf(list.all('.screen-head button')), [...others, D.VISIT_TITLE, last], 'a dictation\'s stands where the hand knows it');
  D.endAll('test');
});

test('Start does nothing, and says why, without a name to print or with a sign-in that ends before a visit can', async () => {
  for (const [options, said] of [[{ name: '' }, D.NAME_FIRST_TEXT],
    [{ cap: 2460 }, 'Your sign-in ends in 40 minutes, and a visit can take 60. Sign in again first.']]) {
    const flow = await atStart(options);
    await flow.press('visit-start');
    assert.deepEqual([flow.said(), media.asks.length, posted()], [`Nothing is recorded. ${said}`, 0, []]);
    assert.deepEqual([locked(flow), flow.tones(clock.wall)], [[false, false, false], ['0 loud']]);
    D.endAll('test');
  }
  const flow = await atStart({ cap: 2460 });
  await flow.room(1000);
  D.idle.capEnd = 0;  // the server named no end of it
  press(flow, doing('visit-start'));
  await settle(20);
  await flow.room(1000);
  assert.equal(flow.sign(), 'Recording');
  D.endAll('test');
});

test('a Start that does not get through is told aloud, in the title and in words, whatever stopped it; one that works makes no sound', async t => {
  const refuses = answer => flow => { flow.answer = (url, method) => (method === 'POST' && url === '/api/dictations' ? answer : undefined); };
  const cases = {
    'the box not ticked': [flow => flow.tick(false), D.AGREE_FIRST_TEXT],
    'the microphone refused': [() => { media.refused = true; }, D.MIC_REFUSED_TEXT],
    'no connection for the page\'s own sound file': [() => { FakeContext.failModule = true; }, 'A part of this page could not be loaded. Check the connection and try again.'],
    'refused by the server': [refuses({ status: 403, body: { error: CONTRACT.sentences.visit_not_open } }), CONTRACT.sentences.visit_not_open],
    'no connection': [refuses('offline'), NOT_REACHED],
  };
  for (const [name, [stop, why]] of Object.entries(cases)) {
    const flow = await atStart();
    stop(flow);
    await flow.press('visit-start');
    const at_ = clock.wall;
    assert.deepEqual([flow.said(), flow.tones(at_), doc.title, flow.one('#visitSign').text],
      [`Nothing is recorded. ${why}`, ['0 loud'], 'Not recording - QuillMD Dictation Studio', ''], name);
    await flow.room(20000);
    assert.equal(flow.tones().length, 1, `${name}: once`);
    media.refused = FakeContext.failModule = false;
    flow.answer = (url, method) => (method === 'POST' && url === '/api/dictations' ? { hold: true } : undefined);
    flow.tick();
    await flow.press('visit-start');
    assert.deepEqual([flow.said(), doc.title], ['', 'QuillMD Dictation Studio'], `${name}: pressed again`);
    heldOut(url => url === '/api/dictations').release({ status: 403, body: { error: 'Not now.' } });
    await settle(20);
    assert.equal(doc.title, 'Not recording - QuillMD Dictation Studio', name);
    await at('');
    assert.equal(doc.title, 'QuillMD Dictation Studio', `${name}: the screen is left`);
    D.endAll('test');
  }
  let flow = await visiting();
  await flow.start();
  assert.deepEqual(flow.tones(), []);
  D.endAll('test');

  const later = [];  // an engine that wakes only later sounds then, but only for what is still said, and on its own screen
  t.mock.method(VisitContext.prototype, 'resume', function resume() {
    return new Promise((runs, refused) => { later.push({ runs: () => { this.become('running'); runs(); }, refused }); });
  });
  for (const how of ['in time', 'too late', 'left', 'left, and not got through again', 'refused', 'a visit has begun']) {
    flow = await atStart();
    flow.tick(false);
    await flow.press('visit-start');
    assert.equal(flow.said(), `Nothing is recorded. ${D.AGREE_FIRST_TEXT}`);
    const asleep = later.length;
    if (how.startsWith('left')) await at('');
    if (how.endsWith('again')) {
      await at('#visit');
      flow.tick(false);
      await flow.press('visit-start');
      assert.equal(flow.said(), `Nothing is recorded. ${D.AGREE_FIRST_TEXT}`);
    } else if (how === 'a visit has begun') {
      flow.tick();
      await flow.press('visit-start');
      await flow.room(1000);
    } else await flow.room({ 'in time': 9000, 'too late': 11000 }[how] ?? 0);
    const [{ length }, since] = [FakeContext.made, clock.wall];
    later.splice(0, how.endsWith('again') ? asleep : later.length).forEach(engine => engine[how === 'refused' ? how : 'runs'](new Error('browser words')));
    await flow.room(3000);
    assert.deepEqual([flow.tones(since), FakeContext.made.length], [how === 'in time' ? ['0 loud'] : [], length], how);
    later.length = 0;
    assert.equal(flow.sign(), how === 'left' ? null : how === 'a visit has begun' ? 'Recording' : '');
    D.endAll('test');
  }
});

test('a Start with no answer after ten seconds is told so aloud, once, and goes on waiting: what comes later records', async () => {
  const slow = 'Nothing is recorded yet. The browser may be asking for the microphone, or the connection is slow.';
  for (const asks of [true, false]) {  // the browser asks for the microphone; the server is slow
    const flow = await atStart();
    if (asks) media.holdNext = 1;
    else flow.answer = (url, method) => (method === 'POST' && url === '/api/dictations' ? { hold: true } : undefined);
    await flow.press('visit-start');
    const since = clock.wall;
    await flow.room(9000);
    assert.deepEqual([flow.said(), flow.tones(since), doc.title], ['', [], 'QuillMD Dictation Studio']);
    await flow.room(40000);
    assert.deepEqual([flow.said(), flow.tones(since), doc.title], [slow, ['10 loud'], 'Not recording - QuillMD Dictation Studio']);
    assert.deepEqual([flow.one('#visitSign').text, locked(flow)], ['Not recording yet', [true, true, true]]);
    if (asks) media.waiting.shift()();
    else {
      flow.answer = () => undefined;
      const [{ body }] = flow.calls('/api/dictations');
      heldOut(url => url === '/api/dictations').release(flow.serve('/api/dictations', { method: 'POST', body, headers: {} }));
    }
    await flow.room(2000);
    assert.deepEqual([flow.sign(), doc.title, flow.said()], ['Recording', 'Recording - QuillMD Dictation Studio', '']);
    await flow.press('visit-pause');
    flow.whole();
    D.endAll('test');
  }
  const flow = await atStart({ silent: true });  // a browser that gives no tone says it all the same
  media.holdNext = 1;
  await flow.press('visit-start');
  await flow.room(12000);
  assert.deepEqual([flow.said(), flow.tones()], [slow, []]);
  await at('');
  media.waiting.shift()();
  await flow.room(12000);
  assert.deepEqual([D.page.screen, doc.title, posted()], ['list', 'QuillMD Dictation Studio', []], 'left: told nothing more');
  D.endAll('test');
});

test('every start is one of its own: after one that failed the microphone is let go, nothing is locked and nobody has agreed', async () => {
  const flow = await atStart();
  const failed = why => assert.deepEqual([flow.said(), locked(flow), doc.querySelector('#agreed').checked], [`Nothing is recorded. ${why}`, [false, false, false], false]);
  media.refused = true;
  await flow.press('visit-start');
  failed(D.MIC_REFUSED_TEXT);
  assert.deepEqual(posted(), []);
  media.refused = false;
  flow.answer = (url, method) => (method === 'POST' && url === '/api/dictations' ? { status: 400, body: { error: CONTRACT.sentences.agreement_required } } : undefined);
  flow.tick();
  await flow.press('visit-start');
  failed(CONTRACT.sentences.agreement_required);
  assert.equal(media.live.readyState, 'ended');
  flow.answer = (url, method) => (method === 'POST' && url === '/api/dictations' ? { hold: true } : undefined);
  flow.tick();
  await flow.press('visit-start');
  assert.deepEqual([flow.said(), flow.one('#visitSign').text, locked(flow)], ['', 'Not recording yet', [true, true, true]]);
  await flow.press('visit-start');
  assert.equal(posted().length, 2, 'one start at a time');
  await flow.room(58000);
  flow.answer = () => undefined;
  await flow.room(2000);  // no answer comes: given up
  failed(NOT_REACHED);
  assert.equal(media.live.readyState, 'ended');
  assert.deepEqual([flow.state, flow.typed.patient], ['discarded', 'Synthetic <Patient>'], 'what the server may have of it is let go of');
  // the next patient
  flow.one('#typed-patient').attrs.value = 'Another <Patient>';
  await flow.press('visit-start');
  failed(D.AGREE_FIRST_TEXT);
  flow.tick();
  Object.assign(flow, { key: '', state: '' });
  await flow.press('visit-start');
  await flow.room(1000);
  assert.deepEqual([flow.sign(), flow.typed.patient, flow.said()], ['Recording', 'Another <Patient>', '']);
  const keys = posted().map(({ client_key }) => client_key);
  assert.deepEqual([keys.length, new Set(keys).size, keys[1]], [4, 3, keys[2]], 'only the one whose answer was lost was asked for again, to let go of it');
  D.endAll('test');
});

test('a Start whose microphone was refused takes the yes with it: the next patient\'s Start is refused until they were asked, and nothing is sent', async () => {
  const flow = await atStart();
  media.refused = true;
  await flow.press('visit-start');
  assert.deepEqual([flow.said(), doc.querySelector('#agreed').checked], [`Nothing is recorded. ${D.MIC_REFUSED_TEXT}`, false]);
  media.refused = false;
  flow.one('#typed-patient').attrs.value = 'Another <Patient>';
  await flow.press('visit-start');
  assert.deepEqual([flow.said(), media.asks.length, posted()], [`Nothing is recorded. ${D.AGREE_FIRST_TEXT}`, 1, []]);
  D.endAll('test');
});

test('a start screen left leaves nothing behind it: no microphone, and no visit at the server', async () => {
  const nothing = flow => {
    assert.ok(media.tracks.every(({ readyState }) => readyState === 'ended'), 'the microphone is let go');
    assert.ok(FakeContext.made.every(({ state }) => state === 'closed'));
    assert.deepEqual([D.page.visits.size, flow.visit(), doc.title, D.page.screen], [0, null, 'QuillMD Dictation Studio', 'list']);
  };
  let flow = await atStart();  // before the microphone is given
  media.holdNext = 1;
  await flow.press('visit-start');
  await at('');
  media.waiting.shift()();
  await settle(20);
  nothing(flow);
  assert.deepEqual(posted(), []);
  for (const lost of [false, true]) {  // before the start is answered, and before it is known whether it reached the server
    flow = await atStart();
    flow.answer = (url, method) => (method === 'POST' && url === '/api/dictations' ? { hold: true } : undefined);
    await flow.press('visit-start');
    await at('');
    await flow.room(12000);
    assert.deepEqual([flow.said('listError'), flow.tones()], ['', []], 'that it takes long is told on its own screen alone');
    flow.answer = () => undefined;
    const [{ body }] = flow.calls('/api/dictations');
    const answer = flow.serve('/api/dictations', { method: 'POST', body, headers: {} });
    heldOut(url => url === '/api/dictations').release(lost ? 'offline' : answer);
    await settle(20);
    await flow.room(20000);
    assert.equal(flow.state, 'discarded');
    assert.equal(posted().length, lost ? 2 : 1);
    nothing(flow);
    D.endAll('test');
  }
  flow = await atStart();  // a start whose answer was lost, and the screen left after that was said
  flow.answer = (url, method, init) => {
    if (method !== 'POST' || url !== '/api/dictations') return undefined;
    flow.answer = () => undefined;
    flow.serve(url, init);
    return 'offline';
  };
  await flow.press('visit-start');
  assert.equal(flow.said(), `Nothing is recorded. ${NOT_REACHED}`);
  await at('');
  await flow.room(20000);
  assert.equal(flow.state, 'discarded');
  nothing(flow);
  D.endAll('test');
});

test('the row of a start whose screen was left goes from the list with the visit; no other screen asks for the list', async () => {
  for (const screen of ['', '#new']) {
    const flow = await atStart();
    flow.answer = (url, method) => (method === 'POST' && url === '/api/dictations' ? { hold: true } : undefined);
    await flow.press('visit-start');
    flow.answer = () => undefined;
    const [{ body }] = flow.calls('/api/dictations');
    const answer = flow.serve('/api/dictations', { method: 'POST', body, headers: {} });  // the server has it, and its answer is on its way
    await at(screen);
    assert.equal(flow.all('.row').length, screen ? 0 : 1);
    const from = requests.length;
    heldOut(url => url === '/api/dictations').release(answer);
    await settle(20);
    assert.deepEqual([flow.state, flow.all('.row').length], ['discarded', 0]);
    assert.equal(requests.slice(from).filter(({ url, method }) => url === '/api/dictations' && method === 'GET').length, screen ? 0 : 1);
    D.endAll('test');
  }
});

test('while nothing may be discarded no start is made anew to be discarded, nor one whose screen was left', async () => {
  let flow = await visiting();
  flow.legal = true;
  await at('');  // the list tells of it
  await at('#visit');
  flow.one('#typed-patient').attrs.value = 'Synthetic <Patient>';
  flow.offline = true;
  for (let tries = 0; tries < 3; tries++) {
    flow.tick();
    await flow.press('visit-start');
    assert.equal(flow.said(), `Nothing is recorded. ${NOT_REACHED}`);
  }
  flow.offline = false;
  flow.tick();
  const before = posted().length;
  await flow.press('visit-start');
  await flow.room(60000);
  assert.deepEqual([flow.sign(), flow.said(), posted().length - before, flow.calls('/discard')], ['Recording', '', 1, []]);
  D.endAll('test');

  flow = await visiting();
  flow.legal = true;
  await at('');
  await at('#visit');
  flow.answer = (url, method) => (method === 'POST' && url === '/api/dictations' ? { hold: true } : undefined);
  flow.tick();
  await flow.press('visit-start');
  await at('');
  heldOut(url => url === '/api/dictations').release({ status: 201, body: { id: DICTATION_ID, state: 'recording' } });
  await flow.room(20000);
  assert.deepEqual([flow.calls('/discard'), flow.said('listError'), D.page.visits.size], [[], '', 0]);
  D.endAll('test');
});

test('a microphone lost while the start is out is told as soon as the visit is there', async () => {
  const flow = await atStart();
  flow.answer = (url, method) => (method === 'POST' && url === '/api/dictations' ? { hold: true } : undefined);
  await flow.press('visit-start');
  await flow.room(500);
  unplug('ended');
  flow.answer = () => undefined;
  const [{ body }] = flow.calls('/api/dictations');
  heldOut(url => url === '/api/dictations').release(flow.serve('/api/dictations', { method: 'POST', body, headers: {} }));
  await settle(20);
  assert.equal(flow.sign(), 'NOT RECORDING');
  await plug();
  await flow.room(2000);
  assert.equal(flow.sign(), 'Recording');
  await flow.press('visit-pause');
  assert.deepEqual(gaps(flow), ['lost:1']);
  flow.whole();
  D.endAll('test');
});

test('what a page lost before the first piece of its visit was stored is told by the page that goes on with it', async () => {
  const flow = await visiting({ address: `#d/${DICTATION_ID}`, stored: {} });  // begun forty seconds ago
  assert.deepEqual([flow.sign(), flow.last(), flow.one('#clock').text], ['Paused - not recording', '', '0:00 of 60:00']);
  await flow.room(20000);
  await flow.press('visit-resume');
  await flow.room(20000);
  await flow.press('visit-pause');
  assert.deepEqual(gaps(flow), ['lost:61']);
  flow.whole();
  D.endAll('test');
});

test('ten minutes before the sign-in ends a visit that records says so; Resume refuses what it could not finish', async () => {
  const flow = await visiting({ cap: 3700 });
  await flow.start();
  await flow.room(3060000, { step: 500 });
  assert.equal(flow.lines(), '9 minutes are left. Keep some for what you found and what you plan.');
  await flow.room(60000, { step: 500 });
  assert.match(flow.lines(), /Your sign-in ends in 10 minutes\. Press Pause before that, sign in again, then open this visit and press Resume\./);
  await flow.press('visit-pause');
  await flow.room(300000, { step: 500 });
  await flow.press('visit-resume');
  assert.deepEqual([flow.said(), flow.sign()], ['Your sign-in ends in 4 minutes, and a visit can take 8. Sign in again first.', 'Paused - not recording']);
  assert.deepEqual(flow.tones(clock.wall), ['0 loud'], 'the doctor may have turned to the patient');
  D.endAll('test');
});

// A visit in a pause on a sign-in too short for the rest of it; the doctor has signed in again beside this page, which has
// not heard of it, and what it asks the server is held back.
async function signedInBeside() {
  const flow = await visiting({ cap: 3700 });
  await flow.start();
  await flow.press('visit-pause');
  await flow.room(200000, { step: 500 });
  flow.signIn();
  flow.answer = url => (url === D.ACTIVITY_URL ? { hold: true } : undefined);
  flow.word = async (word = { status: 200, body: { idle_seconds: 900, cap_seconds: 36000, warning_seconds: 120, session: flow.session } }) => {
    flow.answer = () => undefined;
    heldOut(url => url === D.ACTIVITY_URL).release(word);
    await settle(20);
  };
  return flow;
}

test('from its press on a Resume is one that opens: Pause alone stands there and takes it back, and no late word of the server opens a microphone', async () => {
  for (const meanwhile of ['paused', 'pressed again', 'left and opened again', 'the sign-in ends']) {
    const flow = await signedInBeside();
    await flow.press('visit-resume');
    assert.deepEqual([flow.sign(), flow.buttons(), doc.title, media.asks.length], ['Not recording yet', ['Pause'], 'Not recording - QuillMD Dictation Studio', 1]);
    await flow.room(1000);
    if (meanwhile.startsWith('p')) await flow.press('visit-pause');
    if (meanwhile === 'pressed again') await flow.press('visit-resume');
    if (meanwhile.startsWith('left')) {
      await at('');
      await flow.press('visit-leave');  // asked first, as of one that records
      await at(hash.value);
      await at(`#d/${DICTATION_ID}`);
    }
    const since = clock.wall;
    if (meanwhile === 'the sign-in ends') {
      await flow.word({ status: 401, body: { error: 'signed_out', reason: 'expired' } });
      await flow.room(3000);
      assert.deepEqual([flow.tones(since), assigned.length, flow.screen.main.innerHTML, flow.status.textContent], [['0 loud'], 1, '', 'Not recording'],
        'told as of one that records, once');
    } else {
      await flow.word();
      await flow.room(2000);
      const goes = meanwhile === 'pressed again';
      assert.deepEqual([flow.sign(), media.asks.length, flow.tones(since)], [goes ? 'Recording' : 'Paused - not recording', goes ? 2 : 1, []], meanwhile);
      if (!goes) await flow.press('visit-resume');
      await flow.room(1000);
      assert.deepEqual([flow.sign(), media.asks.length], ['Recording', 2], `${meanwhile}: the word is taken all the same`);
    }
    D.endAll('test');
  }
});

test('the server has five seconds for its word on a sign-in that ends too soon, from each press on: then Start and Resume are refused aloud, and stay so', async () => {
  let flow = await atStart({ cap: 2460 });
  flow.answer = url => (url === D.ACTIVITY_URL ? { hold: true } : undefined);
  await flow.press('visit-start');
  let since = clock.wall;
  await flow.room(4000);
  assert.deepEqual([flow.sign(), flow.said(), flow.tones()], ['Not recording yet', '', []]);
  await flow.room(16000);
  assert.deepEqual([flow.sign(), flow.said(), flow.tones(since), media.asks.length],
    ['', 'Nothing is recorded. Your sign-in ends in 40 minutes, and a visit can take 60. Sign in again first.', ['5 loud'], 0]);
  D.endAll('test');

  for (const how of ['stands', 'taken back by Pause', 'taken back, and pressed again']) {
    flow = await signedInBeside();
    await flow.press('visit-resume');
    since = clock.wall;
    await flow.room(2000);
    assert.deepEqual([flow.sign(), flow.said(), flow.tones(since)], ['Not recording yet', '', []]);
    if (how !== 'stands') await flow.press('visit-pause');
    if (how.endsWith('again')) {
      await flow.press('visit-resume');
      since = clock.wall;
    }
    await flow.room(30000);
    assert.deepEqual([...standsAt(flow), flow.said(), flow.tones(since), media.asks.length], [...PAUSED_AT('0:01'),
      ...(how.endsWith('Pause') ? ['', []] : ['Your sign-in ends in 58 minutes, and a visit can take 60. Sign in again first.', ['5 loud', '25 loud']]), 1],
    `${how}: as after a microphone that was refused`);
    D.endAll('test');
  }
});

test('a Resume that comes through behind the open Discard box stops with the confirmed Discard, whatever becomes of that', async () => {
  for (const refused of [false, true]) {
    const flow = await visiting();
    await flow.start();
    await flow.room(5000);
    await flow.press('visit-pause');
    await flow.room(20000);
    const { request } = flow.browser;
    let given;
    const slow = new Promise(resolve => { given = resolve; });  // a browser that takes its time over who holds the visit
    flow.browser.request = async (...asked) => {
      await slow;
      return request(...asked);
    };
    press(flow, doing('visit-resume'));
    press(flow, doing('discard'));
    given();
    await settle(20);
    await flow.room(3000);
    assert.deepEqual([flow.discardDialog.open, flow.sign(), media.live.readyState], [true, 'Recording', 'live']);
    flow.answer = url => (url.endsWith('/discard') ? NO_ANSWER : undefined);
    const since = clock.wall;
    click({ action: 'discard-go' });
    await settle(20);
    const visit = flow.visit();
    const { offset } = visit;
    await flow.room(20000);
    assert.deepEqual([flow.sign(), flow.buttons(), media.live.readyState, visit.offset, flow.tones(since)],
      ['This visit is being discarded.', ['Your dictations'], 'ended', offset, []], 'the doctor\'s own stop rings nothing');
    flow.answer = url => (refused && url.endsWith('/discard') ? { status: 409, body: { error: CONTRACT.sentences.discard_on_hold } } : undefined);
    await flow.room(31000);
    if (refused) {
      assert.deepEqual([flow.sign(), flow.buttons(), flow.one('#visitWhy'), flow.said()],
        ['Paused - not recording', ['Resume', 'Finish', 'Discard'], null, CONTRACT.sentences.discard_on_hold]);
      flow.whole();  // to the moment of the no
    } else assert.deepEqual([flow.state, D.page.visits.size], ['discarded', 0]);
    D.endAll('test');
  }
});

test('a microphone refused at Resume is said, and the visit stays paused', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.press('visit-pause');
  media.refused = true;
  await flow.press('visit-resume');
  assert.deepEqual([flow.sign(), flow.one('#visitWhy').text], ['Paused - not recording', D.MIC_REFUSED_TEXT]);
  media.refused = false;
  await flow.press('visit-resume');
  await flow.room(1000);
  assert.equal(flow.sign(), 'Recording');
  D.endAll('test');
});

// --- a visit: its ends, its words, and the browsers that lack something ---
test('every end of the wipe list ends a visit\'s microphone and zeroes every buffer of it', async () => {
  const ends = {
    'the sign-out': async () => { D.onSignOut(); },
    'the idle end': async () => { D.signOutIdle('idle'); },
    'another tab\'s sign-out': async () => { D.receiveSession({ type: 'signed-out', reason: 'expired', session: TAG }); },
    'Dictation switched off': async flow => { flow.answer = url => (url === D.ACTIVITY_URL ? undefined : { status: 404, html: true }); await flow.room(15000); },
    'a 404 of the visit': async flow => { flow.answer = url => (url.endsWith('/segments') ? { status: 404, body: { error: 'Not found.' } } : undefined); await flow.room(15000); },
    'pagehide': async () => { listeners.findLast(([type]) => type === 'pagehide')[1]({ persisted: false }); },
    'Discard': async flow => { await flow.press('visit-pause'); press(flow, doing('discard')); click({ action: 'discard-go' }); await settle(20); await at(hash.value); },
  };
  for (const [name, end] of Object.entries(ends)) {
    const flow = await visiting();
    await flow.start();
    const buffers = everyBuffer(flow);
    flow.answer = url => (url.endsWith('/segments') ? { status: 503, body: { error: 'x' } } : undefined);
    await flow.room(20000);
    assert.ok(buffers().length > 2 && buffers().some(each => !allZero(each)), `${name}: sound is held before the end`);
    flow.answer = () => undefined;
    const visit = flow.visit();
    await end(flow);
    await settle(20);
    const sent_ = flow.calls('/segments').length;
    visit.tick = () => assert.fail(`${name}: its clock goes on`);
    timers.advance(60000);
    await settle(20);
    assert.ok(media.tracks.length && media.tracks.every(({ readyState }) => readyState === 'ended'), `${name}: a microphone is still on`);
    assert.ok(FakeContext.made.every(({ state }) => state === 'closed'), `${name}: an audio engine is open`);
    assert.equal(buffers().filter(each => !allZero(each)).length, 0, `${name}: buffers still hold samples`);
    assert.equal(flow.calls('/segments').length, sent_, `${name}: something is sent after it`);
    assert.equal(visit.detail, null, `${name}: whose visit it was is kept`);
    const unasked = ['another tab\'s sign-out', 'Dictation switched off', 'a 404 of the visit'].includes(name);
    assert.deepEqual([D.page.visits.size, flow.visit(), doc.title], [0, null, `${unasked ? 'Not recording - ' : ''}QuillMD Dictation Studio`], name);
    assert.ok(flow.locks.every(({ on }) => !on), `${name}: the screen is kept on`);
    assert.deepEqual([...flow.browser.ends.keys()], [], `${name}: the visit is still held from the other tabs`);
    D.endAll('test');
  }
});

test('the screen is kept on while the visit needs the page: it records, is lost, is sent, or stands in its pause; not once it is left', async () => {
  const flow = await atStart();
  const on = () => [flow.locks.filter(lock => lock.on).length, flow.locks.length];
  await flow.room(2000);
  assert.deepEqual(on(), [0, 0], 'nothing needs it before Start');
  await flow.press('visit-start');
  await flow.room(5000);
  unplug('ended');
  await flow.room(3000);
  assert.deepEqual([flow.sign(), on()], ['NOT RECORDING', [1, 1]]);
  await flow.room(62000);
  assert.deepEqual([flow.sign(), on()], ['Paused - not recording', [1, 1]], 'its tones need a page that is awake');
  D.onVisibility();  // shown again: the browser let go of the lock with the page
  await settle(20);
  assert.deepEqual(on(), [1, 2]);
  await at('');
  await flow.room(2000);
  assert.deepEqual([D.page.screen, on()], ['list', [0, 2]], 'left, with nothing to send');
  D.onVisibility();
  await settle(20);
  assert.deepEqual(on(), [0, 2]);
  await at(`#d/${DICTATION_ID}`);
  await flow.room(1000);
  assert.deepEqual(on(), [1, 3], 'its pause is on the screen again');
  await plug();
  await flow.press('visit-resume');
  await flow.room(5000);
  flow.answer = url => (url.endsWith('/segments') ? NO_ANSWER : undefined);
  await flow.press('visit-pause');
  await flow.press('visit-finish');
  await flow.press('visit-list');
  await at(hash.value);
  await flow.press('visit-leave');
  await at(hash.value);
  await flow.room(5000);
  assert.deepEqual([D.page.screen, on()], ['list', [1, 3]], 'the rest is sent from here');
  flow.answer = () => undefined;
  await flow.room(31000);
  assert.deepEqual([flow.state, on()], ['transcribing', [0, 3]]);
  flow.whole();
  D.endAll('test');
  const gone = await visiting();
  await gone.start();
  await gone.press('visit-pause');
  gone.state = 'discarded';  // on another computer
  D.onVisibility();
  await settle(20);
  assert.deepEqual([gone.one('h1').text, gone.locks.filter(lock => lock.on).length], ['Visit removed', 0]);
  D.endAll('test');
});

test('a browser that keeps no screen on, tells no other tab and makes no tone records a visit all the same', async () => {
  const flow = await visiting();
  Object.assign(D.env, { wakeLock: () => undefined, BroadcastChannel: () => undefined });
  VisitContext.silent = true;
  await flow.start();
  assert.ok(flow.lines().endsWith(D.GOES_DARK_TEXT), 'its screen goes dark as any other');
  D.env.wakeLock = () => ({ request: async () => { throw new Error('browser words'); } });
  await flow.press('visit-pause');
  await flow.press('visit-resume');
  await flow.room(2000);
  unplug('ended');
  await settle(20);
  assert.deepEqual([flow.sign(), flow.tones()], ['NOT RECORDING', []]);
  assert.ok(flow.lines().endsWith(D.NO_TONES_TEXT + D.GOES_DARK_TEXT));
  await flow.press('visit-pause');
  flow.whole();
  D.endAll('test');
});

test('a device that does not keep its screen on now, as with a low battery, is told of while the visit records', async () => {
  const flow = await visiting();
  const { wakeLock } = D.env;
  D.env.wakeLock = () => ({ request: async () => { throw new Error('browser words'); } });
  await flow.start();
  const dark = 'This device does not let the page keep its screen on. Touch it now and then: when it goes dark, the recording may stop.';
  assert.ok(flow.lines().endsWith(dark), flow.lines());
  await flow.press('visit-pause');
  assert.ok(!flow.lines().includes(dark), 'nothing would stop');
  await flow.press('visit-resume');
  await flow.room(2000);
  assert.ok(flow.lines().endsWith(dark));
  D.env.wakeLock = wakeLock;  // it is charged by now, and the page is shown again
  D.onVisibility();
  await flow.room(2000);
  assert.ok(!flow.lines().includes(dark));
  D.endAll('test');
});

test('the second click of a double click on Discard does not answer the question it opened, of a visit or a dictation', async () => {
  const paused = async () => {
    const flow = await visiting();
    await flow.start();
    await flow.press('visit-pause');
    return flow;
  };
  for (const open of [() => opened(signable()), paused]) {
    const flow = await open();
    press(flow, doing('discard'));
    D.onClick({ detail: 2, target: { closest: () => ({ dataset: { action: 'discard-cancel' } }) } });
    assert.ok(flow.discardDialog.open && D.page.discarding);
    click({ action: 'discard-cancel' });
    assert.deepEqual([flow.discardDialog.open, D.page.discarding], [false, null]);
    D.endAll('test');
  }
});

test('what a visit\'s screens draw of the server\'s and the doctor\'s is escaped, holds no word of the machinery, and names its parts', async () => {
  const evil = '<img src=x onerror=alert(1)>"\'`&';
  const flow = await visiting({ stored: { typed: { patient: evil } } });
  D.page.shell = { ...D.page.shell, visit: Object.fromEntries(Object.entries({ ...VISIT, tips: [evil] }).map(([key, value]) => [key, typeof value === 'string' ? evil : value])) };
  const views = [D.visitStartView(D.page.shell, { name: evil })];
  const detail = { id: DICTATION_ID, typed_as_started: { patient: evil }, times: { started: evil, last_sound: evil } };
  const visit = new D.Visit();
  for (const state of ['opening', 'recording', 'lost', 'paused', 'full', 'refused', 'sending']) {
    Object.assign(visit, { state, why: evil, leaving: '', askedAt: 1, missed: 61000, behind: true, soundless: true });
    views.push(D.visitView(visit, detail));
  }
  visit.end('test');
  for (const html of views) {
    assert.ok(!html.includes('<img') && html.includes('&lt;img src=x onerror=alert(1)&gt;&quot;&#x27;&#x60;&amp;'), html.slice(0, 200));
  }
  await at(`#d/${DICTATION_ID}`);
  const plain = [D.visitStartView({ ...SHELL, visit: { ...VISIT, say_first: 'I would like to record our visit.' } }), ...['opening', 'recording', 'lost', 'paused', 'full', 'refused', 'sending'].map(state => {
    Object.assign(visit, { state, why: '' });
    return D.visitView(visit, { ...detail, typed_as_started: {}, times: {} });
  })];
  for (const html of plain) {
    const root = dom(html);
    assert.doesNotMatch(root.text, /\b(job|draft|revision|finding|findings|payload|template|agent|server's|model|refusal)\b|—/i);
    assert.equal(root.one('section').attr('aria-labelledby'), root.one('h1').attr('id'));
    for (const el of root.all('button')) assert.ok(el.text.trim() && el.attr('type') === 'button', el.text);
    for (const el of [...root.all('input'), ...root.all('select'), ...root.all('meter')]) {
      assert.ok(el.attr('aria-label') || root.one(`[for="${el.attr('id')}"]`) || el.parent.tag === 'label', el.attr('id'));
    }
  }
  D.endAll('test');
});

test('each message of the audio thread says when its sound came, by the clock a sleeping device keeps', () => {
  const source = fs.readFileSync(path.join(STATIC, 'dictation-worklet.js'), 'utf8');
  const made = {};
  const posted_ = [];
  let wall = 5000;
  const context = vm.createContext({ sampleRate: 16000, Date: { now: () => wall }, registerProcessor: (name, Processor) => { made[name] = Processor; },
    AudioWorkletProcessor: class { constructor() { this.port = { postMessage: message => posted_.push(message) }; } } });
  vm.runInContext(source, context);
  const processor = new made['dictation-recorder']({ processorOptions: { prerollSamples: 0, postrollSamples: 0, capSamples: 64000, startOffset: 0 } });
  const give = () => processor.process([[new Float32Array(128).fill(0.5)]], [[new Float32Array(128)]]);
  give();
  processor.port.onmessage({ data: { type: 'press', t: 1 } });
  for (let i = 0; i < 3; i++) give();
  wall = 9000;
  for (let i = 0; i < 3; i++) give();
  assert.deepEqual([...new Set(posted_.map(({ at }) => at))], [5000, 9000]);
  assert.equal(posted_.reduce((sum, { audio }) => sum + (audio?.length || 0), 0) >= 320, true);
});

test('a dictation\'s own requests carry nothing of a visit\'s', async () => {
  reset();
  const calls = [];
  const { fetch } = D.env;
  D.env.fetch = (url, init) => {
    calls.push([url, init]);
    return fakeFetch(url, init);
  };
  const { recorder, node } = await armed();
  soundComes(node);
  recorder.press();
  node.feed(tone(48000, 16));
  recorder.release();
  node.feed(tone(48000, 0.5));
  await recorder.finish();
  D.env.fetch = fetch;
  const pieces = calls.filter(([url]) => url.endsWith('/segments'));
  assert.equal(pieces.length, 2);
  for (const [, init] of pieces) assert.deepEqual(['X-Dictation-Gap' in init.headers, 'signal' in init], [false, false]);
});
// --- a visit: the corners of its microphone, and of the page around it ---
const listening = () => media.tracks.filter(({ readyState }) => readyState === 'live').length;
const deaf = () => { FakeNode.made.at(-1).port.postMessage = () => {}; };  // an audio thread that stands still answers nothing

test('a microphone the browser holds back is asked for once, taken for what the visit is by then, and let go of after Pause', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.press('visit-pause');
  media.holdNext = 1;
  await flow.press('visit-resume');
  await flow.press('visit-pause');
  media.waiting.shift()();
  await settle(20);
  assert.deepEqual([flow.sign(), listening(), media.asks.length], ['Paused - not recording', 0, 2], 'given after the pause');
  await flow.press('visit-resume');
  await flow.room(2000);
  media.holdNext = 1;
  unplug('ended');
  await plug();
  await plug();
  assert.equal(media.asks.length, 4, 'one ask for the loss, whatever comes or goes meanwhile');
  await flow.press('visit-pause');
  await flow.press('visit-resume');
  assert.equal(media.asks.length, 4, 'nor another by Resume');
  media.waiting.shift()();
  await flow.room(2000);
  assert.deepEqual([flow.sign(), listening(), media.asks.length], ['Recording', 1, 4]);
  unplug('ended');
  await plug();
  await plug();
  D.onVisibility();
  await settle(20);
  assert.deepEqual([listening(), media.asks.length], [1, 5], 'given, and still without a sound: no second one beside it');
  await flow.room(2000);
  media.holdNext = 1;
  unplug('ended');
  await flow.press('visit-pause');
  await flow.press('visit-resume');
  await flow.press('visit-pause');
  media.device = 'device-synthetic';
  media.waiting.shift()();
  await flow.room(2000);
  assert.deepEqual([flow.sign(), listening(), media.asks.length], ['Paused - not recording', 0, 6], 'a Resume taken back asks for none');
  await flow.press('visit-resume');
  await flow.room(2000);
  media.holdNext = 1;
  unplug('ended');
  await settle(20);
  await plug();
  await plug();
  media.refused = true;
  media.waiting.shift()();
  await flow.room(2000);
  assert.deepEqual([flow.sign(), media.asks.length], ['NOT RECORDING', 8], 'refused in the end: not asked again for each device that came or went');
  await flow.press('visit-pause');
  flow.whole();
  D.endAll('test');
});

test('a microphone refused only after Pause was pressed changes nothing of that pause', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(3000);
  await flow.press('visit-pause');
  media.holdNext = 1;
  await flow.press('visit-resume');
  await flow.press('visit-pause');
  media.refused = true;
  media.waiting.shift()();
  const since = clock.wall;
  await flow.room(170000, { step: 500 });
  assert.deepEqual([flow.sign(), flow.one('#visitWhy'), flow.tones(since)], ['Paused - not recording', null, []], 'the doctor chose it');
  flow.whole();
  D.endAll('test');
});

test('devices that come and go while a visit records leave its microphone alone', async () => {
  const flow = await visiting();
  await flow.start();
  const { live } = media;
  const settings = live.getSettings();
  live.getSettings = () => ({ ...settings, groupId: 'told otherwise by now' });
  await plug('a headset');
  D.onVisibility();
  await flow.room(6000);
  assert.deepEqual([flow.sign(), media.live === live, live.readyState, media.asks.length], ['Recording', true, 'live', 1]);
  await flow.press('visit-pause');
  flow.whole();
  D.endAll('test');
});

test('an audio thread that stands still: Pause is a pause at once, its take ends at its last sound, and Resume opens one microphone', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  deaf();
  await flow.press('visit-pause');
  unplug('ended');
  await settle(20);
  assert.equal(flow.sign(), 'Paused - not recording', 'no loss is told of a pause');
  media.device = 'device-synthetic';
  await flow.press('visit-resume');
  await plug();  // both before the wait for the thread is over
  await flow.room(3000);
  assert.deepEqual([flow.sign(), listening(), media.asks.length], ['Recording', 1, 2]);
  await flow.press('visit-pause');
  assert.deepEqual(flow.pieces.map(({ take, release }) => [take, release !== '']), [[true, true], [true, true]]);
  flow.whole();
  D.endAll('test');
});

test('Finish pressed while a take is still ending waits for its last sound', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  deaf();
  await flow.press('visit-pause');
  await flow.room(1000, { thread: false });
  press(flow, doing('visit-finish'));
  await flow.room(1000, { thread: false });
  assert.equal(flow.state, 'transcribing');
  flow.whole();
  D.endAll('test');
});

test('a microphone that has ended as it is given is a loss as soon as the visit is there', async () => {
  const flow = await atStart();
  const { getUserMedia } = media;
  media.getUserMedia = async constraints => {
    const stream = await getUserMedia(constraints);
    media.live.readyState = 'ended';
    return stream;
  };
  await flow.press('visit-start');
  assert.deepEqual([flow.sign(), listening()], ['NOT RECORDING', 0]);
  await flow.press('visit-pause');
  assert.deepEqual(flow.buttons(), ['Resume', 'Discard'], 'nothing to finish yet');
  D.endAll('test');
});

test('the gap told: a second at least, five figures at most, and from Resume where that found no sound', async () => {
  let flow = await visiting();
  await flow.start();
  await flow.room(5000);
  unplug('ended');
  await plug();
  await flow.room(3000);
  await flow.press('visit-pause');
  assert.deepEqual(gaps(flow), ['', 'lost:1']);
  await flow.room(60000);
  await flow.press('visit-resume');
  await flow.room(15000, { thread: false });
  assert.equal(flow.sign(), 'NOT RECORDING');
  await flow.room(3000);
  assert.equal(flow.sign(), 'Recording');
  await flow.press('visit-pause');
  assert.match(gaps(flow)[2], /^lost:1[567]$/, 'the pause before it was the doctor\'s own');
  assert.match(flow.lines(), /^1[678] seconds of this visit were not recorded\.$/);
  D.endAll('test');

  for (const [ago, gap] of [[300000, 'lost:99999'], [undefined, 'lost:1']]) {  // opened again after days; not said how long after
    const pieces = [{ index: 1, key: 'key 1', digest: '', size: 32000, gap: '', take: true, release: '0' }];
    flow = await visiting({ address: `#d/${DICTATION_ID}`, stored: { pieces, size: 32000, ago } });
    await flow.press('visit-resume');
    await flow.room(2000);
    await flow.press('visit-pause');
    assert.equal(gaps(flow)[1], gap);
    assert.deepEqual(flow.problems, []);
    D.endAll('test');
  }
});

test('a visit opened from the list stands paused without a sound; a full one can only be finished or discarded', async () => {
  const pieces = [{ index: 1, key: 'key 1', digest: '', size: 480000, gap: '', take: true, release: '' }];
  for (const [shell, sign, buttons] of [[{}, 'Paused - not recording', ['Resume', 'Finish', 'Discard']],
    [{ seconds: 15 }, 'The recording is full', ['Finish', 'Discard']], [{ pieces: 1 }, 'The recording is full', ['Finish', 'Discard']]]) {
    const flow = await visiting({ shell, stored: { pieces, size: 480000 } });
    await at(`#d/${DICTATION_ID}`);
    await flow.room(60000);
    assert.deepEqual([flow.sign(), flow.buttons(), flow.tones()], [sign, buttons, []]);
    D.endAll('test');
  }
});

test('a visit opened again goes on behind what the server has, also behind what another computer added', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  await flow.press('visit-pause');
  await at('');
  flow.pieces.push({ index: 2, key: 'another computer', digest: '', size: 320000, gap: 'paused:9', take: true, release: '1' });
  flow.size += 320000;
  await at(`#d/${DICTATION_ID}`);
  assert.equal(flow.one('#clock').text, '0:16 of 60:00');
  await flow.press('visit-resume');
  await flow.room(3000);
  await flow.press('visit-pause');
  assert.deepEqual([flow.pieces.map(({ index }) => index), flow.sign(), flow.problems], [[1, 2, 3], 'Paused - not recording', []]);
  D.endAll('test');
});

test('an answer made before the last piece was stored, and read after it, takes nothing back: the next take is stored behind that piece', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(20000);
  const [visit, older] = [flow.visit(), flow.serve(`/api/dictations/${DICTATION_ID}`, { method: 'GET' })];
  flow.answer = url => (url.endsWith('/segments') ? { hold: true } : undefined);
  await flow.press('visit-pause');
  await at('');
  await flow.press('visit-leave');
  await at(hash.value);
  let reads = 0;  // the visit is read twice, and the second answer is a slow one
  flow.answer = url => (url.endsWith(DICTATION_ID) && reads++ ? { hold: true } : undefined);
  hash.value = `#d/${DICTATION_ID}`;
  const opening = D.route();
  await settle(20);
  const { url, headers, body } = flow.calls('/segments').at(-1);
  heldOut(each => each.endsWith('/segments')).release(flow.serve(url, { method: 'POST', headers, body }));
  await settle(20);
  assert.deepEqual([older.body.segments.length, flow.pieces.length, visit.holds], [1, 2, false]);
  heldOut(each => each.endsWith(DICTATION_ID)).release(older);
  await opening;
  assert.deepEqual([flow.visit(), standsAt(flow)], [visit, PAUSED_AT('0:21')]);
  await flow.press('visit-resume');
  await flow.room(3000);
  await flow.press('visit-pause');
  assert.deepEqual([flow.pieces.map(({ index }) => index), flow.problems], [[1, 2, 3], []]);
  flow.whole();
  D.endAll('test');
});

test('Finish answered while its visit is being opened again: an answer made before it builds no visit in a pause over it', async () => {
  for (const way of ['from the list', 'after a new sign-in']) {
    const flow = await visiting();
    let reads = 0;  // the visit is read twice, and the second answer is a slow one
    const slow = url => (url.endsWith('/segments') || (url.endsWith(DICTATION_ID) && ++reads === 2) ? { hold: true } : undefined);
    await flow.start();
    await flow.room(20000);
    flow.answer = way === 'from the list' ? slow : url => (url.endsWith('/segments') ? 'offline' : undefined);
    await flow.press('visit-pause');
    await flow.press('visit-finish');
    if (way === 'from the list') {
      await at('');
      await flow.press('visit-leave');
      await at(hash.value);
      hash.value = `#d/${DICTATION_ID}`;
      D.route();
      await settle(20);
    } else {
      flow.capAt = clock.wall;
      await D.sendActivity();
      await flow.room(1000);
      flow.signIn({ answer: slow });
      await flow.room(31000);
    }
    flow.answer = () => undefined;
    const older = flow.serve(`/api/dictations/${DICTATION_ID}`, { method: 'GET' });
    const { url, headers, body } = flow.calls('/segments').at(-1);
    heldOut(each => each.endsWith('/segments')).release(flow.serve(url, { method: 'POST', headers, body }));
    await settle(40);
    assert.deepEqual([older.body.state, flow.state], ['recording', 'transcribing'], way);
    heldOut(each => each.endsWith(DICTATION_ID)).release(older);
    await settle(20);
    assert.deepEqual([D.page.screen, doc.title, flow.one('[data-action="visit-resume"]'), D.page.visits.size],
      ['status', 'Writing down what was said - QuillMD Dictation Studio', null, 0], way);
    flow.whole();
    D.endAll('test');
  }
});

test('a press meant for Pause as the visit turns by itself is no Resume', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  unplug('ended');
  while (flow.sign() !== 'Paused - not recording') await flow.room(100);
  await plug();
  const asked = media.asks.length;
  await flow.room(300);
  press(flow, doing('visit-resume'));
  await flow.room(300);
  assert.deepEqual([flow.sign(), media.asks.length], ['Paused - not recording', asked]);
  await flow.press('visit-resume');
  await flow.room(1000);
  assert.equal(flow.sign(), 'Recording');
  D.endAll('test');
});

test('a page put away while a start is out lets the microphone go at once, and its visit is discarded once it is known', async () => {
  const flow = await atStart();
  flow.answer = (url, method) => (method === 'POST' && url === '/api/dictations' ? { hold: true } : undefined);
  await flow.press('visit-start');
  assert.equal(listening(), 1);
  listeners.findLast(([type]) => type === 'pagehide')[1]({ persisted: true });
  assert.equal(listening(), 0);
  flow.answer = () => undefined;
  const [{ body }] = flow.calls('/api/dictations');
  heldOut(url => url === '/api/dictations').release(flow.serve('/api/dictations', { method: 'POST', body, headers: {} }));
  await flow.room(20000);
  assert.deepEqual([flow.state, flow.size, D.page.visits.size], ['discarded', 0, 0]);
  D.endAll('test');
});

test('a visit discarded on another computer ends here at once, and no sound is said to be lost; its row goes from the list, which is read once', async () => {
  for (const [left, finished] of [[false, false], [true, false], [true, true]]) {
    const flow = await visiting();
    await flow.start();
    const buffers = everyBuffer(flow);
    await flow.room(5000);
    if (left) {
      flow.answer = url => (url.endsWith('/segments') ? { status: 503, body: { error: 'x' } } : undefined);
      if (finished) {
        await flow.press('visit-pause');
        await flow.press('visit-finish');
      }
      await at('');
      await flow.press('visit-leave');
      await at(hash.value);
      if (finished) assert.match(flow.one('.row-state').text, /^Finished\. What is left of it is being sent/);
      flow.answer = () => undefined;
    }
    flow.state = 'discarded';
    const from = requests.length;
    await flow.room(61000);
    assert.match(flow.one('h1').text, left ? /^Your dictations$/ : / removed$/);
    assert.deepEqual([flow.said('listError'), flow.said('messageError'), flow.all('.row').length], ['', '', 0]);
    assert.deepEqual(requests.slice(from).filter(({ url }) => url !== D.ACTIVITY_URL).map(({ url }) => url),
      [`/api/dictations/${DICTATION_ID}/segments`, ...(left ? ['/api/dictations'] : [])], 'and nothing more is asked of it');
    assert.deepEqual([D.page.visits.size, listening()], [0, 0]);
    assert.ok(buffers().length && buffers().every(allZero));
    D.endAll('test');
  }
});

test('the patient typed on the start screen goes with it', async () => {
  const flow = await atStart();
  const field = flow.one('#typed-patient');
  await at('');
  assert.equal(field.attrs.value, '');
  D.endAll('test');
});
// --- a visit: the end of the sign-in ---
// All that a page shows whose sign-in ended while the sound of a visit waits on it: one sentence, in the box of a pause, and a
// link that signs in beside this page. No name, no patient, no number of the visit.
const onlySays = (flow, words, why = '', title = 'Not recording - ') => {
  assert.equal(flow.screen.main.innerHTML, `<section class="screen visit"><h1 id="visitSign" class="visit-sign paused" tabindex="-1">${words}</h1>`
    + '<p><a class="button primary" href="/login/?next=/dictation/" target="_blank" rel="noopener">Sign in</a></p></section>', why);
  assert.deepEqual([doc.title, flow.status.textContent], [`${title}QuillMD Dictation Studio`, words], why);
  assert.equal(flow.screen.state.focused.at(-1), 'visitSign', `${why}: the next Tab is the link`);
  assert.deepEqual([flow.discardDialog.open, flow.idleDialog.open, flow.notice.hidden, assigned.length], [false, false, true, 0], why);
  assert.ok(media.tracks.every(({ readyState }) => readyState === 'ended'), `${why}: a microphone is on`);
  assert.ok(asksToStay(), 'the browser asks before the page is closed');
};
const again = last => `Sign in again in another tab, then come back to this one: the last ${last} sent from here.`;
// What a page says that was emptied by an end nobody pressed for on it, with sound of a visit that was not sent: how much is
// lost, over a link to where it would have gone.
const lostText = minutes_ => (minutes_ === 1 ? 'The last minute of a visit was not sent, and is lost.'
  : `The last ${minutes_} minutes of a visit were not sent, and are lost.`);
const saysLost = (flow, minutes_, why = '', [address, name] = ['/login/?reason=expired&amp;next=%2Fdictation%2F', 'Sign in']) => {
  assert.equal(flow.screen.main.innerHTML, '<section class="screen visit"><h1 id="visitSign" class="visit-sign lost" tabindex="-1">'
    + `${lostText(minutes_)}</h1><p><a class="button primary" href="${address}">${name}</a></p></section>`, why);
  assert.deepEqual([doc.title, flow.status.textContent, flow.screen.state.focused.at(-1)],
    ['Not recording - QuillMD Dictation Studio', lostText(minutes_), 'visitSign'], why);
  assert.deepEqual([D.page.visits.size, assigned, asksToStay()], [0, [], false], `${why}: it stays, and nothing more can be lost with it`);
  assert.equal(flow.replaced.at(-1), '/dictation/', `${why}: whoever signs in here next asks for no visit by its number`);
  assert.ok(media.tracks.every(({ readyState }) => readyState === 'ended'), `${why}: a microphone is on`);
};
const askedSince = from => [...new Set(requests.slice(from).map(({ url, headers }) => [url, headers['X-CPT-Poll'] === '1' ? 'poll' : ''].join(' ')))];

test('no connection for twenty and for sixty minutes: the sign-in is over by then, so it is told at once, and signed in again every byte is sent', async () => {
  for (const [minutes_, last, before, after] of [[20, '21 minutes are', 'Recording', 'Paused - not recording'],
    [60, '60 minutes are', 'The recording is full', 'The recording is full']]) {
    const flow = await visiting();
    await flow.start();
    await flow.room(59000, { step: 500 });
    flow.offline = true;
    await flow.room(minutes_ * 60000, { step: 500 });
    assert.deepEqual([flow.sign(), flow.idleDialog.open], [before, false], 'a lost connection stops nothing');
    flow.offline = false;
    const since = clock.wall;
    await flow.room(15500, { step: 500 });
    onlySays(flow, `Not recording. ${again(last)}`, String(minutes_));
    assert.match(flow.tones(since)[0], / loud$/);
    const from = requests.length;
    await flow.room(300000, { step: 500 });
    D.scheduleIdle();  // the doctor looks at another tab, and comes back
    D.onVisibility();
    await flow.room(30000, { step: 500 });
    assert.deepEqual(askedSince(from), [`${D.ACTIVITY_URL} poll`], 'nothing goes but pings, which are nobody\'s activity');
    assert.ok(requests.length - from >= 20);
    onlySays(flow, `Not recording. ${again(last)}`, String(minutes_));
    flow.signIn();
    await flow.room(15500, { step: 500 });
    assert.deepEqual([flow.sign(), doc.title, D.idle.session], [after, 'Not recording - QuillMD Dictation Studio', flow.session]);
    assert.ok(Math.abs(D.idle.capEnd - flow.capAt) < 20000 && D.idle.deadline > clock.wall + 800000, 'by the new sign-in\'s times at once');
    if (minutes_ === 20) assert.equal(flow.one('#visitWhy').text, D.SIGN_IN_OVER_TEXT);
    flow.whole();
    assert.doesNotMatch(flow.lines(), /Not sent yet/, 'what waited went at once');
    if (minutes_ === 20) {
      await flow.press('visit-resume');
      await flow.room(5000);
      assert.equal(flow.sign(), 'Recording');
      await flow.press('visit-pause');
      assert.equal(gaps(flow).length, 2);
      assert.match(gaps(flow)[1], /^lost:3\d\d$/, 'the minutes between are no recording');
    }
    await flow.press('visit-finish');
    assert.deepEqual([flow.state, D.page.screen], ['transcribing', 'status']);
    flow.whole();
    D.endAll('test');
  }
});

test('fifteen minutes in a pause without a connection: the page hides the visit; it comes back by itself where the sign-in still stands', async () => {
  for (const stands of [true, false]) {
    const flow = await visiting();
    await flow.start();
    await flow.room(50000, { step: 500 });
    flow.offline = true;
    await flow.room(1200000, { step: 500 });
    await flow.press('visit-pause');
    await flow.room(890000, { step: 500 });
    assert.deepEqual([flow.sign(), flow.idleDialog.open], ['Paused - not recording', false], 'Resume stands, however long the connection is gone');
    await flow.room(25000, { step: 500 });
    onlySays(flow, again('21 minutes are'));
    assert.ok(flow.tones().every(tone_ => tone_.endsWith('soft')), 'a pause the doctor chose');
    const from = requests.length;
    await flow.room(31000, { step: 500 });
    assert.deepEqual(askedSince(from), [`${D.ACTIVITY_URL} poll`]);
    if (stands) flow.seen = clock.wall - 800000;  // the server counts from a piece it had after the last ping
    else flow.over = true;
    flow.offline = false;
    await flow.room(16000, { step: 500 });
    if (!stands) {
      onlySays(flow, again('21 minutes are'));
      flow.signIn();
      await flow.room(16000, { step: 500 });
    }
    assert.deepEqual([flow.sign(), flow.one('#visitWhy')], ['Paused - not recording', null]);
    await flow.room(31000, { step: 500 });
    flow.whole();
    assert.equal(D.visitBusy(), false);
    D.endAll('test');
  }
});

test('the end of the sign-in told by another tab: a time that ran out is asked of the server, a hand\'s sign-out wipes', async () => {
  const news = async reason => {
    D.receiveSession({ type: 'signed-out', reason, session: D.idle.session });
    await settle(20);
  };
  const flow = await visiting();
  await flow.start();
  flow.offline = true;
  await flow.room(20000);
  await news('idle');  // the other tab has no connection either
  await flow.room(2000);
  assert.equal(flow.sign(), 'Recording');
  flow.offline = false;
  await news('idle');
  assert.equal(flow.sign(), 'Recording', 'the server says that the sign-in stands');
  D.idle.deadline = clock.wall + 1000;  // the end of the eight hours, which the other tab saw a moment earlier
  flow.over = true;
  await news('expired');
  onlySays(flow, `Not recording. ${again('minute is')}`);
  D.endAll('test');

  const signedOut = await visiting();
  await signedOut.start();
  await signedOut.room(5000);
  const buffers = everyBuffer(signedOut);
  await news('expired');
  assert.ok(buffers().length && buffers().every(allZero));
  await signedOut.room(1000);
  saysLost(signedOut, 1);
  const from = requests.length;
  D.receiveSession({ type: 'page', session: '' });
  await signedOut.room(31000);
  assert.equal(requests.length, from, 'a page that was left asks nothing more');
});

test('a sign-in that ran out in another tab is told as that, and keeps what a visit here has not sent; one that a hand ended there takes it', async () => {
  for (const over of [true, undefined]) {  // hours before any end of the sign-in that this page knows of
    const flow = await visiting();
    await flow.start();
    await flow.room(5000);
    const buffers = everyBuffer(flow);
    const news = async () => {
      D.receiveSession({ type: 'signed-out', reason: 'expired', over, session: D.idle.session });
      await settle(20);
      await flow.room(2000);
    };
    if (over) {
      await news();
      assert.equal(flow.sign(), 'Recording', 'the server says that the sign-in stands');
    }
    flow.over = true;
    await news();
    if (over) {
      onlySays(flow, `Not recording. ${again('minute is')}`);
      flow.signIn();
      await flow.room(16000);
      assert.equal(flow.sign(), 'Paused - not recording');
      flow.whole();
    } else {
      saysLost(flow, 1);
      assert.ok(buffers().length && buffers().every(allZero));
    }
    D.endAll('test');
  }
  // who says so: a page that has it from the server, or whose own time is over; never one on which Sign out is pressed
  const says = act => {
    const told = [];
    reset();
    D.idle.channel = { postMessage: ({ type, reason, over }) => told.push([type, reason, over]) };
    act();
    return told;
  };
  for (const reason of ['idle', 'expired']) {
    for (const ends of [D.sessionEnded, D.signOutIdle]) assert.deepEqual(says(() => ends(reason)), [['signed-out', reason, true]]);
  }
  assert.deepEqual(says(D.onSignOut), [['signed-out', 'expired', undefined]]);
  reset();
});

test('a signed-out browser\'s answer to a piece, after another tab had the first word of it, keeps the sound; Dictation switched off does not', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(10000);
  flow.over = true;
  let hold = true;
  flow.answer = () => undefined;
  const { serve } = flow;
  flow.serve = (url, init) => (hold && url === D.ACTIVITY_URL ? { hold: true } : serve(url, init));
  await flow.room(6000);
  assert.deepEqual([flow.calls('/segments').length, flow.sign()], [1, 'Recording'], 'not known yet whether the sign-in is over');
  await flow.room(59000);
  hold = false;
  await flow.room(5000);  // a ping without an answer is given up, the piece goes again, and the next ping is answered
  onlySays(flow, `Not recording. ${again('2 minutes are')}`);
  flow.signIn();
  await flow.room(46000);
  flow.whole();
  D.endAll('test');

  const back = await visiting();
  await back.start();
  await back.room(10000);
  back.over = true;
  const { serve: own } = back;
  back.serve = (url, init) => {
    if (url === D.ACTIVITY_URL) back.signIn();  // ... by the time the page asks
    return own(url, init);
  };
  await back.room(10000);
  assert.deepEqual([back.sign(), back.tones(), D.idle.session], ['Recording', [], back.session]);
  await back.press('visit-pause');
  await back.room(3000);
  back.whole();
  D.endAll('test');
});

test('another doctor signs in: no sound goes to them, and all of it is wiped; so where the visit was discarded meanwhile', async () => {
  const meanwhile = { 'another doctor': { stranger: true }, 'discarded at another computer': { state: 'discarded' },
    'somebody without Dictation': { answer: url => (url === D.ACTIVITY_URL ? undefined : { status: 404, html: true }) } };
  for (const [name, change] of Object.entries(meanwhile)) {
    const flow = await visiting();
    await flow.start();
    const buffers = everyBuffer(flow);
    await flow.room(20000);
    flow.capAt = clock.wall;
    await D.sendActivity();
    await flow.room(1000);
    onlySays(flow, `Not recording. ${again('minute is')}`, name);
    const from = requests.length;
    flow.signIn(change);
    await flow.room(16000);
    assert.ok(buffers().length > 1 && buffers().every(allZero), name);
    saysLost(flow, 1, name);
    await flow.room(60000);
    assert.deepEqual(askedSince(from), [`${D.ACTIVITY_URL} poll`, '/api/dictations poll'], `${name}: whose sign-in it is, is asked without a visit's number`);
    assert.equal(requests.slice(from).filter(({ url }) => url === '/api/dictations').length, 1, name);
  }
});

test('signed in again on a bad connection, or after an update: nothing goes before the visit was asked for, then all of it', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(20000);
  flow.capAt = clock.wall;
  await D.sendActivity();
  await flow.room(1000);
  flow.signIn();
  const from = requests.length;
  const never = [D.ACTIVITY_URL, '/api/dictations'];
  flow.answer = url => (url === never[0] ? { hold: never.shift() } : url === D.ACTIVITY_URL ? undefined : 'offline');
  await flow.room(200000, { step: 500 });
  assert.deepEqual(never, [], 'an answer that never comes, to the ping and to the question, is given up after a minute');
  onlySays(flow, `Not recording. ${again('minute is')}`, 'not known yet whose sign-in it is');
  assert.deepEqual(askedSince(from), [`${D.ACTIVITY_URL} poll`, '/api/dictations poll']);
  assert.ok(requests.length - from > 8, 'and asked again');
  flow.answer = url => (/\/(?:segments|finish|activity)$/.test(url) ? undefined : OUTDATED_409);
  await flow.room(46000);
  assert.deepEqual([flow.notice.hidden, D.page.visits.size, flow.over], [false, 1, false], 'the update is told once all of it is sent');
  flow.whole();
  D.endAll('test');
});

test('signed in again in another tab: this page goes on as soon as it hears of it, or is looked at; a hand\'s sign-out there wipes', async () => {
  for (const heard of [flow => D.receiveSession({ type: 'deadline', deadline: clock.wall + 900000, warningMs: 120000, cap: flow.capAt, session: flow.session }),
    () => D.scheduleIdle()]) {
    const flow = await visiting();
    await flow.start();
    const buffers = everyBuffer(flow);
    await flow.room(20000);
    flow.over = true;
    await flow.room(16000);
    onlySays(flow, `Not recording. ${again('minute is')}`);
    flow.signIn();
    await settle(40);
    onlySays(flow, `Not recording. ${again('minute is')}`);
    heard(flow);
    await settle(40);
    assert.deepEqual([flow.sign(), D.idle.session], ['Paused - not recording', flow.session]);
    D.receiveSession({ type: 'signed-out', reason: 'expired', session: flow.session });
    await settle(20);
    assert.ok(buffers().length > 1 && buffers().every(allZero));
    assert.deepEqual([D.page.visits.size, flow.screen.main.innerHTML, assigned.length], [0, '', 1]);
  }
});

test('signed in anew in another tab while a visit records: it goes on; as another doctor, it is wiped', async () => {
  for (const stranger of [false, true]) {
    const flow = await visiting();
    await flow.start();
    await flow.room(5000);
    const buffers = everyBuffer(flow);
    flow.signIn({ stranger });
    const from = requests.length;
    await flow.room(61000);
    if (stranger) {
      saysLost(flow, 1);
      assert.ok(buffers().every(allZero));
    } else {
      assert.deepEqual([flow.sign(), flow.tones(), D.idle.session], ['Recording', [], flow.session]);
      assert.deepEqual(requests.slice(from).filter(({ method }) => method === 'GET').map(({ headers }) => headers['X-CPT-Poll']), ['1'],
        'asked for once, as nobody\'s activity, and its screen is not drawn anew');
      await flow.press('visit-pause');
      flow.whole();
    }
    D.endAll('test');
  }
});

test('signed in anew in another tab while a visit\'s last piece goes: it stays, though nothing of it waits any more', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  flow.signIn();
  flow.answer = (url, method) => (method === 'GET' ? { hold: true } : undefined);
  await D.sendActivity();
  flow.answer = url => (url === D.ACTIVITY_URL ? { hold: true } : undefined);
  await flow.press('visit-pause');
  await flow.room(3000);
  assert.equal(D.visitBusy(), false);
  heldOut(url => url === '/api/dictations').release({ status: 200, body: { dictations: [{ id: DICTATION_ID }] } });
  await settle(20);
  heldOut(url => url === D.ACTIVITY_URL).release({ status: 200, body: { session: flow.session, idle_seconds: 900 } });
  await settle(20);
  assert.deepEqual([flow.sign(), D.idle.session, assigned.length], ['Paused - not recording', flow.session, 0]);
  flow.whole();
  D.endAll('test');
});

const soundOf = tones => tones.map(tone => tone.split(' ')[1]);

test('the sign-in ended after Finish: told aloud, for nobody may be there, and again every three minutes; signed in, the rest goes, and the visit is finished', async () => {
  for (const screen of ['status', 'list']) {  // the doctor stayed with it, or went on to the list
    const flow = await visiting();
    await flow.start();
    flow.offline = true;
    await flow.room(130000, { step: 500 });
    await flow.press('visit-pause');
    await flow.press('visit-finish');
    if (screen === 'list') {
      await flow.press('visit-list');
      await at(hash.value);
      await flow.press('visit-leave');
      await at(hash.value);
      assert.ok(FakeContext.made.every(({ state }) => state === 'closed'), 'its engine went with its screen: the next one sleeps at first');
    }
    const since = clock.wall;
    flow.over = true;
    flow.offline = false;
    await flow.room(31000);
    onlySays(flow, again('3 minutes are'), 'the doctor was done with it: whoever hears its tones finds the tab', 'Not sent - ');
    assert.deepEqual(soundOf(flow.tones(since)), ['loud'], screen);
    await flow.room(361000, { step: 500 });
    assert.deepEqual(soundOf(flow.tones(since)), ['loud', 'soft', 'soft'], screen);
    flow.answer = url => (url.endsWith('/finish') ? { hold: true } : undefined);
    flow.signIn();
    await flow.room(46000);
    assert.deepEqual([flow.pieces.length, D.visitBusy(), doc.title], [9, true, 'QuillMD Dictation Studio'], `${screen}: it is being sent`);
    flow.answer = () => undefined;
    heldOut(url => url.endsWith('/finish')).release(NO_ANSWER);
    await flow.room(5000);
    assert.deepEqual([flow.state, D.page.screen, D.page.visits.size], ['transcribing', screen, 0]);
    flow.whole();
    await flow.room(200000, { step: 500 });
    assert.equal(flow.tones(since).length, 3, `${screen}: nothing waits any more`);
    D.endAll('test');
  }
});

// The visit here is left with sound still to send, and another one is begun, whose requests get through; `more` answers first.
async function andAnother(flow, more = () => undefined) {
  let index = 0;
  flow.answer = (url, method) => more(url) || (url === '/api/dictations' && method === 'POST' ? { status: 201, body: { id: SECOND_ID, state: 'recording' } }
    : url === `/api/dictations/${SECOND_ID}/segments` ? { status: 201, body: { index: ++index } } : url.endsWith('/segments') ? NO_ANSWER : undefined);
  await flow.press('visit-pause');
  await at('#visit');
  await flow.press('visit-leave');
  await at(hash.value);
  flow.tick();
  await flow.press('visit-start');
  await flow.room(5000);
}

test('the sign-in ends over a visit whose microphone is gone and of which nothing waits: it is heard, alone or beside one that is still being sent', async () => {
  for (const beside of [false, true]) {
    const flow = await visiting();
    await flow.start();
    await flow.room(5000);
    if (beside) await andAnother(flow);
    unplug('ended');
    await flow.room(3000);
    const [gone, since] = [flow.visit(), clock.wall];
    assert.deepEqual([flow.sign(), gone.unsent, gone.busy, D.page.visits.size], ['NOT RECORDING', 0, true, beside ? 2 : 1]);
    flow.over = true;
    await D.checkSession();
    await settle(20);
    assert.deepEqual([flow.tones(since), gone.wiped, assigned.length], [['0 loud'], true, 0], 'and the page does not go before its tones are over');
    if (beside) onlySays(flow, again('minute is'), 'the page stays for the other');
    else assert.equal(doc.title, 'Not recording - QuillMD Dictation Studio');
    await flow.room(2000);
    assert.equal(assigned.length, beside ? 0 : 1);
    D.endAll('test');
  }
});

test('the sign-in ends at the read after a Finish while another visit is still being sent: what that one waits for stands there, with its link', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  const second = `/api/dictations/${SECOND_ID}`;
  await andAnother(flow, url => ({ [second]: { hold: true }, [`${second}/finish`]: { status: 200, body: { id: SECOND_ID, state: 'transcribing' } } }[url]));
  await flow.press('visit-pause');
  await flow.press('visit-finish');
  await settle(20);
  flow.over = true;
  heldOut(url => url === second).release({ status: 401, body: { error: 'signed_out', reason: 'idle' } });
  await settle(20);
  onlySays(flow, again('minute is'), 'nothing is drawn over it');
  D.endAll('test');
});

test('signed in beside, and the visit on the screen was discarded on another device: that is said there, and the one before it goes on being sent', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  await andAnother(flow, url => (url.endsWith(SECOND_ID) ? { status: 404, body: { error: 'Not found.' } } : undefined));
  await flow.press('visit-pause');
  await flow.room(5000);
  assert.deepEqual([flow.sign(), [...D.page.visits.keys()], flow.pieces.length], ['Paused - not recording', [DICTATION_ID, SECOND_ID], 0]);
  flow.signIn();
  D.receiveSession({ type: 'deadline', deadline: clock.wall + 900000, cap: flow.capAt, warningMs: 120000, session: flow.session });
  await settle(20);
  assert.deepEqual([flow.one('h1').text, flow.sign(), [...D.page.visits.keys()], assigned], ['Visit removed', null, [DICTATION_ID], []]);
  flow.answer = () => undefined;
  await flow.room(31000);
  assert.deepEqual([flow.one('h1').text, flow.pieces.length], ['Visit removed', 1]);
  D.endAll('test');
});

test('the sign-in ended on another screen while a visit left is still being sent: nothing of that screen stays, and it comes back', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  flow.answer = url => (url.endsWith('/segments') ? { status: 503, body: { error: 'x' } } : undefined);
  await at('');
  await flow.press('visit-leave');
  await at(hash.value);
  assert.equal(flow.one('h1').text, 'Your dictations');
  flow.answer = () => OUTDATED_409;
  await D.api('/api/dictations').catch(() => {});  // CPT Studio was updated, too: that waits
  flow.answer = (url, method) => (url === '/api/dictations' && method === 'GET' ? { hold: true } : undefined);
  D.route();  // the list is read once more, and answered after the end
  await settle(20);
  flow.over = true;
  await flow.room(16000);
  onlySays(flow, again('minute is'));
  heldOut(url => url === '/api/dictations').release({ status: 200, body: { dictations: [], held: false } });
  for (const address of [`#d/${SECOND_ID}`, '#practice', '#new', '#visit']) {  // the browser's Back, or one typed by hand
    await at(address);
    onlySays(flow, again('minute is'), address);
  }
  hash.value = '';
  flow.answer = () => undefined;
  flow.signIn();
  await flow.room(46000);
  assert.deepEqual([flow.one('h1').text, D.page.screen, flow.notice.hidden], ['Your dictations', 'list', false]);
  flow.whole();
  D.endAll('test');
});

test('the sign-in ended with several visits: the one that recorded is the one shown, one all sent is not kept, and the keys of a dictation do nothing', async () => {
  const flow = await visiting();
  const ended = [];
  const other = (id, more) => ({ busy: true, still: false, chosen: true, state: 'sending', since: 0, waiting: 2, end: () => { ended.push(id); D.page.visits.delete(id); }, ...more });
  D.page.visits.set(SECOND_ID, other(SECOND_ID)).set('all sent', other('all sent', { busy: false }));
  await flow.start();
  await flow.room(10000);
  flow.over = true;
  await flow.room(6000);
  onlySays(flow, `Not recording. ${again('3 minutes are')}`);
  assert.equal(flow.tones().length, 1, 'three tones');
  assert.deepEqual([ended, [...D.page.visits.keys()]], [['all sent'], [SECOND_ID, DICTATION_ID]]);
  await flow.room(20000);
  assert.equal(flow.tones().length, 2, 'and again, as for every stop nobody chose');
  D.endAll('test');

  const left = await visiting();
  await left.start();
  await left.room(5000);
  left.answer = url => (url.endsWith('/segments') ? { status: 503, body: { error: 'x' } } : undefined);
  await at('');
  await left.press('visit-leave');
  await at('#new');
  assert.equal(D.page.screen, 'dictate', 'another dictation is being made');
  left.over = true;
  await left.room(16000);
  onlySays(left, again('minute is'));
  const space = { code: 'Space', key: ' ', target: { tagName: 'BODY' }, preventDefault() {} };
  D.onKeyDown(space);
  D.onKeyUp(space);
  onlySays(left, again('minute is'));
  D.endAll('test');

  const one = await visiting();
  await one.start();
  await one.room(10000);
  D.page.visits.set(SECOND_ID, other(SECOND_ID));
  one.over = true;
  await one.room(6000);
  const list = { status: 200, body: { dictations: [{ id: SECOND_ID, state: 'recording', template: {}, times: {} }] } };
  one.signIn({ state: 'discarded', answer: (url, method) => (url === '/api/dictations' && method === 'GET' ? list : undefined) });
  await one.room(16000);
  assert.deepEqual([[...D.page.visits.keys()], D.idle.kept, assigned.length], [[SECOND_ID], false, 0], 'the one discarded meanwhile is gone, the other goes on');
  assert.deepEqual([one.one('h1').text, one.said('messageError')], ['Dictation removed', lostText(1)], 'and what went with it is said once the page goes on');
  D.endAll('test');
  D.idle.kept = false;  // for a test that begins with reset() alone
});

test('the sign-in ended while a visit\'s Discard is out: it goes out again with the same doctor\'s next one, and nothing else of the visit; a Discard refused before changes nothing', async () => {
  const cases = { refused: { status: 409, body: { error: CONTRACT.sentences.discard_on_hold } }, 'signed out': undefined, 'no answer': { hold: true },
    'a piece was refused before': NO_ANSWER, 'another doctor signs in': NO_ANSWER };
  for (const [name, answer] of Object.entries(cases)) {
    const flow = await visiting();
    await flow.start();
    await flow.room(20000);
    const buffers = everyBuffer(flow);
    const piece = name === 'a piece was refused before' ? { status: 400, body: { error: CONTRACT.sentences.segment_timing_unreadable } } : 'offline';
    flow.answer = url => (url.endsWith('/discard') ? answer : url.endsWith('/segments') ? piece : undefined);
    await flow.press('visit-pause');
    await flow.room(1000);
    if (name === 'signed out') flow.capAt = clock.wall;
    const since = clock.wall;
    press(flow, doing('discard'));
    click({ action: 'discard-go' });
    await flow.room(1000);
    if (name === 'refused') {
      flow.capAt = clock.wall;
      await D.sendActivity();
      await flow.room(1000);
      onlySays(flow, again('minute is'));
      D.endAll('test');
      D.idle.kept = false;
      continue;
    }
    flow.offline = true;  // where no answer came, the page's own time runs out
    if (name !== 'signed out') await flow.room(931000, { step: 500 });
    onlySays(flow, 'Sign in again in another tab, then come back to this one: the visit you discarded is deleted from here.', name);
    assert.deepEqual(soundOf(flow.tones(since)), ['loud'], name);
    await flow.room(181000, { step: 500 });
    assert.deepEqual(soundOf(flow.tones(since)), ['loud', 'soft'], name);
    assert.ok(buffers().some(each => !allZero(each)), `${name}: kept until the Discard is answered`);
    const from = requests.length;
    Object.assign(flow, { offline: false, answer: () => undefined });
    const stranger = name === 'another doctor signs in';
    flow.signIn({ stranger });
    await flow.room(16000);
    assert.ok(buffers().length > 1 && buffers().every(allZero), name);
    assert.deepEqual(requests.slice(from).filter(({ url, method }) => method === 'POST' && url !== D.ACTIVITY_URL).map(({ url }) => url),
      stranger ? [] : [`/api/dictations/${DICTATION_ID}/discard`], name);
    assert.deepEqual([D.page.visits.size, flow.state, assigned.length], stranger ? [0, 'recording', 1] : [0, 'discarded', 0], name);
    const { textContent } = flow.status;
    await flow.room(31000);  // the next try would be by now
    assert.equal(flow.status.textContent, textContent, `${name}: a visit that is gone says nothing more`);
    if (!stranger) assert.deepEqual([flow.one('h1').text, flow.one('.screen p').text], ['Visit removed', D.VISIT_GONE_TEXT], `${name}: whoever is there reads it`);
    D.endAll('test');
    D.idle.kept = false;
  }
});

test('the link that signs in stands under the sentence that asks for it: in this tab, and back to where the doctor is, unless a visit waits here', async () => {
  const shown = flow => flow.one('#visitSignIn').attr('hidden') === null;
  const goes = () => {
    const link = { dataset: { action: 'sign-in' } };
    D.onClick({ detail: 1, target: { closest: () => link } });
    return [link.href, link.target];
  };
  let flow = await atStart({ cap: 2460 });
  assert.deepEqual([shown(flow), flow.one('#visitSignIn').attr('href')], [false, '/login/?next=/dictation/'], 'opened by hand in another tab it leads back here');
  await flow.press('visit-start');
  assert.match(flow.said(), /Sign in again first\.$/);
  assert.deepEqual([shown(flow), goes()], [true, ['/login/?next=%2Fdictation%2F%23visit%2Fback', '']]);
  await flow.press('visit-start');
  assert.deepEqual([flow.said(), shown(flow)], [`Nothing is recorded. ${D.AGREE_FIRST_TEXT}`, false], 'only under that sentence');
  D.endAll('test');

  for (const waits of [false, true]) {
    flow = await visiting({ cap: 3700 });
    await flow.start();
    await flow.room(9000);
    flow.answer = url => (waits && url.endsWith('/segments') ? NO_ANSWER : undefined);
    await flow.press('visit-pause');
    await flow.room(200000, { step: 500 });
    assert.equal(shown(flow), false);
    await flow.press('visit-resume');
    assert.deepEqual([flow.said(), flow.sign(), media.asks.length],
      ['Your sign-in ends in 58 minutes, and a visit can take 60. Sign in again first.', 'Paused - not recording', 1]);
    flow.visit().draw();
    assert.deepEqual([shown(flow), goes()], [true, waits ? ['/login/?next=%2Fdictation%2F', '_blank']
      : [`/login/?next=%2Fdictation%2F%23d%2F${DICTATION_ID}%2Fpaused-2`, '']], 'also after another drawing');
    if (waits) {  // signed in beside this page: its first press goes on
      flow.answer = () => undefined;
      flow.signIn();
      await flow.press('visit-resume');
      await flow.room(3000);
      assert.deepEqual([flow.sign(), flow.said(), assigned], ['Recording', '', []]);
      await flow.press('visit-pause');
      await flow.room(31000);
      flow.whole();
    }
    D.endAll('test');
  }

  flow = await visiting({ cap: 3700 });  // the next patient, while the visit before is still sent from here
  await flow.start();
  flow.answer = url => (url.endsWith('/segments') ? NO_ANSWER : undefined);
  await flow.press('visit-pause');
  await at('#visit');
  await flow.press('visit-leave');
  await at(hash.value);
  await flow.room(200000, { step: 500 });
  flow.tick();
  await flow.press('visit-start');
  assert.deepEqual([shown(flow), goes(), media.asks.length], [true, ['/login/?next=%2Fdictation%2F', '_blank'], 1]);
  flow.signIn();
  flow.answer = (url, method) => (url === '/api/dictations' && method === 'POST' ? { status: 201, body: { id: SECOND_ID, state: 'recording' } }
    : url.includes(SECOND_ID) ? { status: 201, body: {} } : undefined);
  flow.tick();
  await flow.press('visit-start');
  await flow.room(2000);
  assert.deepEqual([flow.sign(), D.page.dictationId, assigned], ['Recording', SECOND_ID, []]);
  D.endAll('test');
});

test('signed in beside this page when all that waited here is sent: the visit on the screen goes on at the first press, for its own doctor alone', async () => {
  const heard = async flow => {  // as every page tells the others
    D.receiveSession({ type: 'deadline', deadline: clock.wall + 900000, cap: flow.capAt, warningMs: 120000, session: flow.session });
    await settle(20);
    await flow.room(2000);
  };
  for (const [back, stranger] of [[2, false], [12, false], [22, false], [31, false], [31, true]]) {
    const flow = await visiting({ cap: 3700 });
    await flow.start();
    await flow.room(9000);
    flow.answer = url => (url.endsWith('/segments') ? NO_ANSWER : undefined);
    await flow.press('visit-pause');
    await flow.room(200000, { step: 500 });
    await flow.press('visit-resume');
    assert.match(flow.said(), /Sign in again first\.$/);
    flow.answer = () => undefined;  // the connection is back while the doctor signs in
    await flow.room(back * 1000);
    flow.signIn({ stranger });
    await heard(flow);
    if (stranger) assert.deepEqual([D.page.visits.size, flow.screen.main.innerHTML, assigned.length], [0, '', 1], 'another doctor\'s sign-in');
    else {
      await flow.press('visit-resume');
      await flow.room(2000);
      assert.deepEqual([flow.sign(), flow.said(), assigned], ['Recording', '', []], `${back} seconds`);
      await flow.press('visit-pause');
      await flow.room(31000);
      flow.whole();
    }
    D.endAll('test');
  }

  for (const [status, waits] of [[503, false], [409, false], [503, true], [409, true]]) {
    // whose sign-in it is, nobody knows: no name stays on the screen for it, but where sound still waits it is not wiped for that
    const flow = await visiting();
    await flow.start();
    flow.answer = (url, method) => (url === '/api/dictations' && method === 'GET' ? { status, body: { error: 'x' } }
      : waits && url.endsWith('/segments') ? NO_ANSWER : undefined);
    await flow.press('visit-pause');
    flow.signIn({ stranger: true });
    await heard(flow);
    assert.deepEqual([D.page.visits.size, !flow.screen.main.innerHTML, assigned.length], waits ? [1, false, 0] : [0, true, 1], `the list answers ${status}`);
    D.endAll('test');
  }

  let flow = await visiting();  // a visit this page only knows holds no other screen for whoever signs in
  await flow.start();
  await flow.press('visit-pause');
  await at('');
  flow.signIn();
  await heard(flow);
  assert.deepEqual([flow.screen.main.innerHTML, assigned.length], ['', 1]);
  D.endAll('test');

  flow = await atStart({ cap: 2460 });  // whose sign-in it is, nothing tells on the start screen: the page goes, but not silently
  flow.signIn();
  await flow.press('visit-start');
  const since = clock.wall;
  assert.deepEqual([flow.tones(since), doc.title, assigned], [['0 loud'], 'Not recording - QuillMD Dictation Studio', []]);
  await flow.room(2000);
  assert.deepEqual([assigned.length, requests.filter(({ url }) => url === '/api/dictations')], [1, []], 'and asks for nothing more');
  D.endAll('test');
});

test('signed in again in another tab, a page with nothing to lose is loaded anew; with something typed or not sent on it, it asks for the sign-in', async () => {
  const [anew, asks] = ['/dictation/', '/login/?reason=expired&next=%2Fdictation%2F'];
  const unsentTake = { wiped: false, queue: [1], segmenter: { open: [] }, end() {} };
  const cases = {
    'the list': ['', () => {}, anew],
    'the start screen of a visit': ['#visit', () => {}, anew],
    'a visit in a pause, of which nothing waits, behind the list': [`#d/${DICTATION_ID}`, () => at(''), anew],
    'a name typed on a screen since left': ['#visit', flow => { type(flow, 'typed-patient', 'ZZPATIENTZZ'); return at(''); }, anew],
    'a patient\'s name': ['#visit', flow => type(flow, 'typed-patient', 'ZZPATIENTZZ'), asks],
    'the doctor\'s own name': ['', () => { D.page.typedName = 'Dr Other Synthetic'; }, asks],
    'the practice\'s telephone': ['', () => { D.page.details = { phone: '555 0100' }; }, asks],
    'a change asked for, on a document since left': ['', () => D.page.aside.set(OTHER_ID, { editing: null, typed: { askText: 'Shorter' } }), asks],
    'a take': ['', () => D.page.pauses.add(unsentTake), asks],
    'a start that is out': ['#visit', () => { D.page.visit.starting = true; }, asks],
  };
  for (const [name, [address, meanwhile, to]] of Object.entries(cases)) {
    const flow = await visiting({ address, stored: address.startsWith('#d') ? {} : null });
    await meanwhile(flow);
    flow.signIn();
    D.receiveSession({ type: 'page', session: '' });  // as the page of the sign-in says it
    await settle(20);
    await flow.room(2000);
    assert.deepEqual([assigned, flow.screen.main.innerHTML], [[to], ''], name);
    D.endAll('test');
  }
  // whoever signed in may have no Dictation: this page does not exist for them, and nothing stands on it while that is asked
  for (const [name, answers] of [['no Dictation', { status: 404, html: true }], ['no answer', null]]) {
    const flow = await visiting();
    flow.answer = url => (url === '/api/dictations' ? { hold: true } : undefined);
    flow.signIn();
    D.receiveSession({ type: 'page', session: '' });
    await settle(20);
    assert.deepEqual([assigned, flow.screen.main.innerHTML], [[], ''], name);
    assert.equal(requests.filter(({ url }) => url === '/api/dictations').at(-1).headers['X-CPT-Poll'], '1', 'as nobody\'s activity');
    if (answers) heldOut(url => url === '/api/dictations').release(answers);
    else await flow.room(D.GIVE_UP_MS, { step: 5000 });
    await settle(20);
    assert.deepEqual(assigned, [asks], name);
    D.endAll('test');
  }
});

test('after a sign-in in this same tab the doctor\'s own pause is still one, a loss still a loss, and one Back leads to the list', async () => {
  // how long it was tells the server: `flow.ago`, 40 seconds, and what goes by here until Resume
  const [own, other] = [`#d/${DICTATION_ID}`, `#d/${OTHER_ID}`];
  const cases = { 'their own pause': [[], /^paused:4\d$/], 'a loss': [['loud'], /^lost:4\d$/], 'loaded again by hand': [['loud'], /^lost:4\d$/],
    'the pause of another one, which is gone': [[], /^lost:4\d$/],
    'their own pause, after which more was recorded: on another device, or here before one Back to that sign-in': [['loud'], /^lost:4\d$/],
    'their own pause, after which another tab went on and closed before anything was sent': [[], /^lost:\d\d$/],
    'their own pause, after which another device stored as many pieces as had not arrived from here': [['loud'], /^lost:4\d$/] };
  for (const [name, [rings, gap]] of Object.entries(cases)) {
    const flow = await visiting({ cap: 3700 });
    // how what came from elsewhere ended nobody here knows
    const more = () => {
      flow.pieces.push({ ...flow.pieces.at(-1), index: flow.pieces.length + 1, key: '', digest: '' });
      flow.size += flow.pieces.at(-1).size;
    };
    const cut = name.includes('not arrived');
    await flow.start();
    await flow.room(cut ? 19000 : 9000);
    if (cut) flow.answer = url => (url.endsWith('/segments') ? 'offline' : undefined);
    if (name === 'a loss') unplug('ended');
    else await flow.press('visit-pause');
    await flow.room(200000, { step: 500 });
    await flow.press('visit-resume');
    assert.match(flow.said(), /Sign in again first\.$/);
    if (cut) {
      more();
      flow.answer = () => undefined;
      await flow.room(31000);
      assert.deepEqual([flow.sign(), flow.visit().segmenter.nextIndex - flow.pieces.length], ['NOT RECORDING', 1], 'no number tells it');
    }
    const link = { dataset: { action: 'sign-in' } };
    D.onClick({ detail: 1, target: { closest: () => link } });
    const next = new URLSearchParams(link.href.split('?')[1]).get('next');
    flow.signIn();
    const since = clock.wall;
    D.endAll('pagehide');
    flow.answer = url => (url.endsWith(OTHER_ID) ? { status: 404, body: { error: 'This dictation was discarded or deleted.' } } : undefined);
    if (name.includes('more was recorded')) more();
    const from = { 'loaded again by hand': own, 'the pause of another one, which is gone': `${other}/paused-2` }[name] || next.slice('/dictation/'.length);
    const tab = await secondTab(flow, from, { boots: true });
    const stood = tab.hash;
    assert.deepEqual([stood, tab.visited], [from.startsWith(other) ? other : own, [stood]], name);
    if (stood !== own) await tab.at(own);
    await flow.room(2000);
    assert.deepEqual([tab.sign(), soundOf(tab.tones(since))], ['Paused - not recording', rings], name);
    await plug();
    if (name.includes('another tab')) {
      flow.answer = url => (url.endsWith('/segments') ? 'offline' : undefined);
      const beside = await secondTab(flow, own);
      await beside.press('visit-resume');
      await flow.room(2000);
      assert.deepEqual([beside.sign(), tab.sign()], ['Recording', 'This visit is open in another tab']);
      beside.own.endAll('pagehide');
      flow.answer = () => undefined;
      await tab.at('');
      await tab.at(own);
    }
    await tab.press('visit-resume');
    // a browser's Back may pass over what a page puts behind itself with no press of a hand
    const behind = from === own || stood === other ? [stood] : ['/dictation/', own];
    assert.deepEqual(tab.visited, behind, name);
    await flow.room(2000);
    assert.equal(tab.sign(), 'Recording');
    assert.equal(/not recorded/.test(tab.lines()), name !== 'their own pause', `${name}: ${tab.lines()}`);
    await tab.press('visit-pause');
    assert.match(gaps(flow).at(-1), gap, name);
    assert.deepEqual(tab.visited, behind, `${name}: once`);
    if (!name.includes('after which')) flow.whole();
    more();
    await tab.at('');
    await tab.at(own);
    await tab.press('visit-resume');
    await flow.room(2000);
    await tab.press('visit-pause');
    assert.match(gaps(flow).at(-1), /^lost:4\d$/, name);
    tab.own.endAll('test');
  }
  const flow = await visiting();  // and from the start screen, where nothing of a visit is known yet
  const tab = await secondTab(flow, '#visit/back', { boots: true });
  assert.deepEqual([tab.visited, tab.one('h1').text], [['#visit'], 'Record a visit']);
  await tab.press('visit-start');
  assert.deepEqual([tab.visited, tab.one('h1').text], [['/dictation/', '#visit'], 'Record a visit']);
  tab.own.endAll('test');
});

test('the link that signs in opens beside the page that waits: a press on it lets go of nothing', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(50000);
  flow.capAt = clock.wall;
  await flow.room(16000);
  onlySays(flow, `Not recording. ${again('minute is')}`);
  const waits = () => [D.page.visits.get(flow.id).queue.length, requests.length, hash.value, timers.list.length];
  const before = waits();
  let stopped = false;
  D.onClick({ detail: 1, target: targetOf(flow.one('a')), preventDefault() { stopped = true; } });
  await settle(20);
  assert.deepEqual([stopped, waits()], [false, before], 'the browser opens it, and the page does nothing');
  onlySays(flow, `Not recording. ${again('minute is')}`);
  flow.signIn();
  await flow.room(46000);
  assert.equal(flow.sign(), 'Paused - not recording', 'it goes on by itself');
  flow.whole();
  D.endAll('test');
});

// --- a visit: losses that outlast their minute, add up or begin with zeros; hurried hands; refusals for good ---
// The device sleeps for so long: the clock of the wall goes on, its timers stand still with it. The page's next second is
// `rest` ms away as it wakes.
const asleep = (visit, ms, rest) => {
  clock.wall += ms;
  for (const timer of timers.list) timer.at += ms;
  timers.list.find(({ id }) => id === visit.timer).at = clock.wall + rest;
};

test('a loss that outlasts its minute while the device sleeps ends in a pause, whatever wakes first: nothing goes on by itself', async () => {
  const lost = () => unplug('ended');
  const back = () => { media.device = 'device-synthetic'; };
  const wakings = {
    'the device is told to be back': [lost, 900, plug],
    'the page is shown again': [lost, 900, () => { back(); D.onVisibility(); }],
    'the next second of the page': [lost, 1, async () => { timers.advance(1); await plug(); }],
    'the sound of a microphone given again before the sleep': [flow => { unplug('mute'); return flow.room(3500, { zeros: true }); }, 900, () => {}],
    'the end of the microphone, told only now': [() => {}, 900, () => media.live.lose('ended')],
    'the first sound after a Resume': [async flow => { await flow.press('visit-pause'); await flow.press('visit-resume'); }, 900, () => {}],
  };
  for (const [name, [before, rest, first]] of Object.entries(wakings)) {
    const flow = await visiting();
    await flow.start();
    await flow.room(5000);
    await before(flow);
    await settle(20);
    const [{ kept }, given, asked] = [flow, flow.given.copy(), media.asks.length];
    asleep(flow.visit(), 600000, rest);
    const woke = clock.wall;
    await first();
    await flow.room(700);
    assert.deepEqual([flow.sign(), flow.buttons(), media.asks.length], ['Paused - not recording', ['Resume', 'Finish', 'Discard'], asked], name);
    assert.ok(media.tracks.every(({ readyState }) => readyState === 'ended'), `${name}: a microphone is on`);
    await flow.room(41000);
    assert.match(flow.tones(woke).join(), /^[01] loud,2[01] loud,4[01] loud$/, `${name}: told as a pause nobody chose`);
    assert.equal(flow.size, kept, `${name}: nothing heard after it is kept`);
    Object.assign(flow, { kept, given });
    await flow.press('visit-resume');
    await flow.room(2000);
    assert.equal(flow.sign(), 'Recording', name);
    await flow.press('visit-pause');
    assert.match(gaps(flow).at(-1), /^lost:64\d$/, `${name}: all of it is told`);
    flow.whole();
    D.endAll('test');
  }
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  lost();
  asleep(flow.visit(), 50000, 900);
  await plug();
  await flow.room(2000);
  assert.equal(flow.sign(), 'Recording', 'awake again within the minute');
  await flow.press('visit-pause');
  assert.deepEqual(gaps(flow), ['', 'lost:50']);
  flow.whole();
  D.endAll('test');
});

test('sound that is lost a little at a time is told as what it comes to; sound that only comes late is not', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  for (let i = 0; i < 20; i++) {  // a machine too busy to hear all of it
    await flow.room(700, { thread: false });
    await flow.room(1300, { step: 20 });
  }
  const told = Number(/(\d+) seconds of this visit were not recorded\.$/.exec(flow.lines())?.[1]);
  assert.ok(told === 13 || told === 14, `fourteen seconds are missing, and ${told} are told`);
  assert.deepEqual([flow.sign(), flow.tones()], ['Recording', []]);
  await flow.press('visit-pause');
  assert.equal(gaps(flow).slice(1).reduce((sum, gap) => sum + Number(gap.replace('lost:', '')), 0), told, 'each take says its share');
  assert.ok(flow.pieces.every(({ size, release, take }, i) => (flow.pieces[i + 1]?.take ?? true) === (release === String(size / 2)) && (i > 0 || take)), 'and where it ended');
  flow.whole();
  D.endAll('test');

  const late = await visiting();
  await late.start();
  await late.room(63000, { step: 900 });  // held up again and again, but all of it came
  assert.deepEqual([late.sign(), late.lines()], ['Recording', '']);
  await late.room(60000, { rate: 17 });  // a microphone whose own clock is quick
  await late.room(3000, { thread: false });
  await late.room(1000);
  assert.equal(late.lines(), '3 seconds of this visit were not recorded.', 'what came too early hides no break');
  await late.press('visit-pause');
  assert.deepEqual(gaps(late), ['', 'lost:3']);
  late.whole();
  D.endAll('test');
});

test('a loss is told as long as it was: over a Resume that brought no sound, and over the zeros before the next one', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  unplug('ended');
  await flow.room(240000);
  await plug();
  await flow.press('visit-resume');
  await flow.room(12000, { zeros: true });
  assert.equal(flow.sign(), 'NOT RECORDING');
  await flow.room(3000);
  assert.deepEqual([flow.sign(), flow.lines()], ['Recording', 'Say once: “We\'re recording now, and everyone here has agreed.”4 minutes of this visit were not recorded.']);
  await flow.press('visit-pause');
  assert.deepEqual(gaps(flow), ['', 'lost:253']);
  flow.whole();
  D.endAll('test');

  const zeros = {
    // the microphone given again sounds only once the call is over; the second until the call is noticed is kept as it was
    'a call': [async called => { unplug('mute'); await called.room(41000, { zeros: true }); }, 'NOT RECORDING', 40],
    // the same microphone all along: it stood still for three seconds, and gave zeros after them
    'a stall': [async stalled => {
      await stalled.room(3000, { thread: false });
      FakeNode.made.at(-1).sounded = false;
      await stalled.room(20000, { zeros: true });
      assert.equal(stalled.visit().level, 0);
    }, 'Recording', 23],
  };
  for (const [name, [silence, sign, seconds]] of Object.entries(zeros)) {
    const one = await visiting();
    await one.start();
    await one.room(60000);
    await silence(one);
    const { offset } = one.visit();
    assert.deepEqual([one.sign(), one.size + one.visit().segmenter.open.reduce((sum, { length }) => sum + length * 2, 0)], [sign, offset * 2], name);
    assert.equal(one.kept, offset * 2, `${name}: zeros before the next sound are not kept`);
    await one.room(5000);
    assert.deepEqual([one.sign(), one.lines()], ['Recording', `${seconds} seconds of this visit were not recorded.`], name);
    await one.press('visit-pause');
    assert.deepEqual(gaps(one), ['', `lost:${seconds}`], name);
    assert.equal(one.pieces.at(-1).release, String(one.pieces.at(-1).size / 2), `${name}: the take ends where its sound does`);
    one.whole();
    D.endAll('test');
  }
});

test('a take that brought zeros alone leaves no piece and no mark behind, and what is told of the gap is the doctor\'s pause or the loss', async () => {
  const empty = {
    'Resume on a mute microphone, and Pause': [async flow => {
      await flow.press('visit-pause');
      await flow.room(10000);
      await flow.press('visit-resume');
      await flow.room(3000, { zeros: true });
      assert.equal(flow.sign(), 'Not recording yet', 'zeros are no recording');
      press(flow, doing('visit-pause'));
      await settle(20);
    }, /^paused:1[3-7]$/, ''],
    'a stall, and zeros for the minute after it': [async flow => {
      await flow.room(3000, { thread: false });
      FakeNode.made.at(-1).sounded = false;
      await flow.room(63000, { zeros: true });
    }, /^lost:6[5-9]$/, /^1 minute of this visit was not recorded\.$/],
  };
  for (const [name, [nothing, gap, line]] of Object.entries(empty)) {
    const flow = await visiting();
    await flow.start();
    await flow.room(20000);
    await nothing(flow);
    assert.equal(flow.sign(), 'Paused - not recording', name);
    const { length } = flow.pieces;
    assert.equal(length, 2, `${name}: no piece of it`);
    await flow.press('visit-resume');
    await flow.room(1000);
    assert.match(flow.lines().replace(/^Say once: .*?”/, ''), line || /^$/, name);
    await flow.room(20000);
    await flow.press('visit-pause');
    await flow.press('visit-finish');
    assert.deepEqual([flow.pieces.map(({ index, take }) => [index, take]), flow.state], [[[1, true], [2, false], [3, true], [4, false]], 'transcribing'], name);
    assert.match(gaps(flow)[1], gap, name);
    flow.whole();
    D.endAll('test');
  }
});

test('a microphone that something else holds is asked for every five seconds of its minute, and goes on as soon as it is free', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  let asked = media.asks.length;
  media.refused = true;
  media.live.lose('ended');
  await flow.room(12000);
  assert.deepEqual([flow.sign(), media.asks.length - asked], ['NOT RECORDING', 3], 'at once, after five seconds and after ten');
  media.refused = false;  // which nothing tells
  await flow.room(5000);
  assert.deepEqual([flow.sign(), media.asks.length - asked], ['Recording', 4]);
  asked = media.asks.length;
  media.holdNext = 1;  // a browser that lets the ask wait, as behind another page: there is one at a time
  media.live.lose('ended');
  await flow.room(30000);
  assert.deepEqual([flow.sign(), media.asks.length - asked], ['NOT RECORDING', 1]);
  media.refused = true;
  media.waiting.pop()();
  await flow.room(60000);
  assert.deepEqual([flow.sign(), media.asks.length - asked], ['Paused - not recording', 7], 'and none once its minute is over');
  await flow.press('visit-finish');
  assert.deepEqual([flow.pieces.length, flow.state], [2, 'transcribing']);
  flow.whole();
  D.endAll('test');
});

test('a new password asked for in mid-visit: the visit pauses, its sound waits for it, and all of it goes once it is chosen', async () => {
  const asked = url => (url === D.ACTIVITY_URL ? undefined : { status: 403, body: { error: 'password_change_required' } });
  const flow = await visiting();
  await flow.start();
  await flow.room(20000);
  flow.answer = asked;
  const since = clock.wall;
  await flow.room(15000);
  onlySays(flow, `Not recording. ${again('minute is')}`);
  assert.match(flow.tones(since)[0], / loud$/);
  const sent_ = flow.calls('/segments').length;
  const [kept, sign] = [D.idle.kept, flow.one('#visitSign')];
  await flow.room(60000);
  assert.equal(flow.calls('/segments').length, sent_, 'the ping is answered, the visit is not: nothing of it goes yet');
  assert.ok(D.idle.kept === kept && flow.one('#visitSign') === sign, 'and the page that waits is not drawn and said anew each time it asks');
  onlySays(flow, `Not recording. ${again('minute is')}`);
  flow.answer = () => undefined;
  await flow.room(16000);
  assert.deepEqual([flow.sign(), D.idle.kept], ['Paused - not recording', false]);
  await flow.press('visit-resume');
  await flow.room(2000);
  await flow.press('visit-pause');
  await flow.press('visit-finish');
  assert.deepEqual([flow.state, assigned], ['transcribing', []]);
  flow.whole();
  D.endAll('test');

  // told to the list while a visit left is still being sent: no message of that screen covers what the doctor has to do
  const left = await visiting();
  await left.start();
  await left.room(5000);
  left.offline = true;
  await at('');
  await left.press('visit-leave');
  await at(hash.value);
  Object.assign(left, { offline: false, answer: asked });
  await at('');
  onlySays(left, again('minute is'), 'on the list');
  D.endAll('test');

  const sent = await visiting();
  await sent.start();
  await sent.press('visit-pause');
  sent.answer = asked;
  await D.sendActivity();
  await D.api('/api/dictations').catch(() => {});
  assert.deepEqual([assigned, D.page.visits.size], [['/account/?required=1'], 0], 'nothing waits here: the page goes on to the new password');
  D.endAll('test');
});

test('Pause pressed again and again is heard, and none of those presses resumes; a key held down is one press', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  await flow.press('visit-pause');
  await flow.press('visit-resume');  // by mistake
  const signs = [];
  for (let i = 0; i < 12; i++) {
    await flow.room(400);
    press(flow, flow.one(doing('visit-pause')) ? doing('visit-pause') : doing('visit-resume'));
    await settle(20);
    signs.push(flow.sign());
  }
  assert.notEqual(signs[0], 'Paused - not recording', 'the second half of a double press');
  assert.deepEqual(signs.slice(1), Array(11).fill('Paused - not recording'), 'then it is heard, and the presses after it are for no other button');
  await flow.room(800);
  for (let i = 0; i < 20; i++) {  // the key stays down, and presses what stands under it by then
    press(flow, flow.one(doing('visit-pause')) ? doing('visit-pause') : doing('visit-resume'), 0);
    await flow.room(100);
  }
  assert.equal(flow.sign(), 'Recording');
  await flow.press('visit-pause');
  assert.equal(flow.sign(), 'Paused - not recording');
  D.endAll('test');
});

test('what the server says of a visit that went on elsewhere: one sentence, no way to go wrong, and nothing deleted there', async () => {
  const { segment_conflict: conflict, dictation_finished: finished } = CONTRACT.sentences;
  assert.deepEqual([...D.WENT_ON.keys()], [conflict, finished], 'the server\'s own');
  const ends = [[conflict, 'This visit went on from another device, so what this page still holds cannot be added to it.'],
    [finished, 'This visit is finished. Nothing more can be added to it.']];
  for (const [error, why] of ends) {
    const flow = await visiting();
    await flow.start();
    await flow.room(20000);
    flow.answer = url => (url.endsWith('/segments') ? { status: 409, body: { error } } : undefined);
    await flow.room(15000);
    assert.deepEqual([flow.sign(), flow.one('#visitWhy').text, flow.buttons(), flow.all('.visit .note').length], ['NOT RECORDING', why, ['Your dictations'], 0], error);
    await flow.room(61000);
    assert.deepEqual([flow.lines(), flow.last()], ['1 minute of this visit is not sent.', ''], 'no try is offered that cannot help, and its last sound was not this page\'s');
    await flow.press('visit-list');
    await at(hash.value);
    assert.ok(flow.one('.notice').text.startsWith(D.LEAVE_LOST_TEXT));
    await flow.press('visit-leave');
    await at(hash.value);
    assert.equal(flow.one('h1').text, 'Your dictations');
    D.endAll('test');
  }
});

// --- a visit: what an end takes before it is sent; what is read anew; the words of a pause; tones that are heard ---
test('an end nobody pressed for here takes sound that still waits, after Finish or in a pause: three tones, and a page that stays and says how much', async () => {
  const byHand = () => D.receiveSession({ type: 'signed-out', reason: 'expired', session: TAG });
  const another = flow => { flow.signIn({ stranger: true }); return D.checkSession(); };
  for (const [name, minutes_, finish, end] of [['a pause, signed out by hand in another tab', 4, false, byHand],
    ['after Finish, another doctor signed in', 1, true, another]]) {
    const flow = await visiting();
    await flow.start();
    const buffers = everyBuffer(flow);
    flow.answer = url => (url.endsWith('/segments') ? 'offline' : undefined);
    await flow.room(minutes_ * 60000 - 20000, { step: 500 });
    await flow.press('visit-pause');
    if (finish) await flow.press('visit-finish');
    const since = clock.wall;
    await end(flow);
    await settle(40);
    assert.deepEqual(flow.tones(since), ['0 loud'], name);
    saysLost(flow, minutes_, name);
    assert.ok(buffers().length && buffers().every(allZero), name);
    const from = requests.length;
    for (const back of ['#visit', `#d/${SECOND_ID}`]) await at(back);  // the browser's Back
    await flow.room(1200000, { step: 1000 });
    saysLost(flow, minutes_, `${name}: nothing comes in its place, nor takes it away`);
    assert.deepEqual([requests.length, flow.tones(since)], [from, ['0 loud']], name);
    D.endAll('test');
  }
});

test('a visit refused for good, when the sign-in ends or a new password is asked for: its sound is lost, and the page says so however long nobody is at it', async () => {
  const ends = { 'the sign-in ended': [flow => { flow.over = true; return D.checkSession(); }],
    'a new password': [flow => {
      flow.answer = url => (url === D.ACTIVITY_URL ? undefined : { status: 403, body: { error: 'password_change_required' } });
      return D.api('/api/dictations').catch(() => {});
    }, ['/account/?required=1', 'Choose a new password']] };
  for (const [name, [end, way]] of Object.entries(ends)) {
    const flow = await visiting();
    const [form, ask] = [element({ tagName: 'FORM' }), doc.querySelector];
    doc.querySelector = selector => (selector === '#signoutForm' ? form : ask(selector));
    await flow.start();
    await flow.room(20000);
    flow.answer = url => (url.endsWith('/segments') ? { status: 400, body: { error: CONTRACT.sentences.segment_timing_unreadable } } : undefined);
    await flow.room(15000);
    assert.equal(flow.sign(), 'NOT RECORDING', name);
    const since = clock.wall;
    await end(flow);
    await settle(20);
    assert.deepEqual(flow.tones(since), ['0 loud'], name);
    saysLost(flow, 1, name, way);
    await flow.room(1200000, { step: 1000 });
    saysLost(flow, 1, `${name}, twenty minutes later`, way);
    assert.deepEqual([flow.idleDialog.open, form.submitted ?? 0], [false, 0], `${name}: no warning, no sign-out`);
    D.endAll('test');
  }
});

test('the list that cannot be read is asked for again while a visit is still sent from here, until it stands; with nothing to send it is not', async () => {
  const lists = from => requests.slice(from).filter(({ url, method }) => url === '/api/dictations' && method === 'GET').length;
  const none = await visiting();
  none.offline = true;
  await at('');
  assert.equal(D.page.screen, 'message');
  const once = requests.length;
  await none.room(60000);
  assert.equal(lists(once), 0, 'nothing is sent from here: its link leaves nothing behind');
  D.endAll('test');

  for (const [came, why, times] of [[undefined, 'the server could not be reached.', 4], [{ status: 200, html: true }, 'The server answered in a way this page cannot read.', 4],
    [{ status: 403, body: { error: 'Not now.' } }, 'Not now.', 1]]) {
    const flow = await visiting();
    await flow.start();
    await flow.room(20000);
    flow.offline = !came;
    flow.answer = (url, method) => (url.endsWith('/segments') ? 'offline' : came && url === '/api/dictations' && method === 'GET' ? came : undefined);
    await flow.press('visit-pause');
    await flow.press('visit-finish');
    await flow.press('visit-list');
    await at(hash.value);
    const from = requests.length;
    await flow.press('visit-leave');
    await at(hash.value);
    assert.deepEqual([D.page.screen, flow.one('h1').text, flow.one('p').text], ['message', 'Your dictations',
      `Your dictations cannot be shown just now: ${why} A visit is still being sent from this page: keep it open.`]);
    const drawn = flow.one('h1');
    await flow.room(37000);
    assert.deepEqual([lists(from), flow.one('h1') === drawn], [times, true], 'every twelve seconds, and what stands there does not blink');
    assert.ok(requests.slice(from).filter(({ url }) => url === '/api/dictations').slice(1).every(({ headers }) => headers['X-CPT-Poll'] === '1'), 'as nobody\'s activity');
    if (came) {
      D.endAll('test');
      continue;
    }
    await at(`#d/${DICTATION_ID}`);
    const seen = requests.length;
    await flow.room(20000);
    assert.deepEqual([lists(seen), D.page.screen, flow.sign()], [0, 'visit', 'Sending the last minute. Keep this page open.'], 'not over another screen');
    const leave = async () => {
      await flow.press('visit-list');
      await at(hash.value);
      await flow.press('visit-leave');
      await at(hash.value);
    };
    await leave();
    Object.assign(flow, { offline: false, answer: (url, method) => (url.endsWith('/segments') ? 'offline' : url === '/api/dictations' && method === 'GET' ? { hold: true } : 'offline') });
    await flow.room(13000);
    await at(`#d/${SECOND_ID}`);  // looked for meanwhile, and not to be read either
    heldOut(url => url === '/api/dictations').release({ status: 200, body: { dictations: [] } });
    await settle(20);
    assert.deepEqual([D.page.screen, flow.one('h1').text], ['message', 'Dictation'], 'an answer that comes too late draws nothing over it');
    flow.answer = () => 'offline';
    await at('');
    flow.answer = () => undefined;
    await flow.room(13000);
    assert.equal(D.page.screen, 'list', 'it stands with the connection');
    await flow.room(31000);
    assert.equal(flow.state, 'transcribing');
    flow.whole();
    D.endAll('test');
  }
});

test('a dictation\'s press is told to the other tabs, where a visit would hear it too; without such a channel it is the same dictation', async () => {
  const seen = [];
  for (const channel of [true, false]) {
    const { node, talk } = await heardScreen();
    const said = [];
    D.page.visitTabs = null;
    channelImpl = channel ? class { constructor(name) { this.name = name; } postMessage(data) { said.push([this.name, data]); } } : null;
    await heldTake(node, 2);
    assert.deepEqual(said, channel ? [[D.VISIT_CHANNEL, { id: DICTATION_ID, records: true }]] : [], 'once, with the press');
    await D.page.recorder.finish();
    seen.push([requests.map(({ url, method, headers, body }) => [url, method, Object.keys(headers).join(), body?.length ?? body?.byteLength ?? 0]), talk.attrs]);
    D.endAll('test');
    D.page.visitTabs = null;
  }
  assert.ok(seen[0][0].some(([url]) => url.endsWith('/segments')));
  assert.deepEqual(seen[0], seen[1]);
});

test('told of another visit recorded in another tab, one that stands in the doctor\'s own pause, or is being sent, stays as it is', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  await flow.press('visit-pause');
  const stands = () => [flow.screen.main.innerHTML, flow.tones(), doc.title, flow.status.textContent];
  const hears = async why => {
    const before = stands();
    flow[D.VISIT_CHANNEL].onmessage({ data: { id: SECOND_ID, records: true } });
    await settle(20);
    assert.deepEqual(stands(), before, why);
  };
  await hears('in a pause');
  flow.answer = url => (url.endsWith('/finish') ? { hold: true } : undefined);
  await flow.press('visit-finish');
  assert.match(flow.sign(), /^Sending/);
  await hears('after Finish');
  D.endAll('test');
});

test('asked before the page is left, "Leave" leads where the doctor wanted, though the browser tells of the address put back meanwhile', async () => {
  const flow = await visiting();
  const { setHash } = D.env;
  D.env.setHash = value => { hash.value = value; setImmediate(() => D.route()); };
  try {
    await flow.start();
    await flow.room(5000);
    hash.value = '';  // the browser's Back
    D.route();
    await settle(20);
    assert.deepEqual([hash.value, flow.one('.notice p').text], [`#d/${DICTATION_ID}`, D.LEAVE_RUNNING_TEXT]);
    await flow.press('visit-leave');
    await settle(20);
    assert.deepEqual([D.page.screen, hash.value], ['list', '']);
  } finally {
    D.env.setHash = setHash;
  }
  flow.whole();
  D.endAll('test');
});

test('a telephone may miss the word of another tab: a visit in a pause with all of it sent is read anew when its page is shown again', async () => {
  const flow = await visiting();
  const reads = () => requests.filter(({ url, method }) => method === 'GET' && url.endsWith(DICTATION_ID)).length;
  const shown = async () => {
    const from = reads();
    D.onVisibility();
    await flow.room(300);
    return reads() - from;
  };
  await flow.start();
  await flow.room(20000);
  assert.equal(await shown(), 0, 'it records');
  flow.offline = true;
  await flow.press('visit-pause');
  assert.equal(await shown(), 0, 'something of it waits here');
  flow.offline = false;
  await flow.room(31000);
  const stands = standsAt(flow);
  flow.offline = true;
  assert.equal(await shown(), 1);
  assert.deepEqual([standsAt(flow), flow.said()], [stands, ''], 'without an answer it stays as it is');
  flow.offline = false;
  assert.ok(await shown() > 0);
  assert.deepEqual(standsAt(flow), stands, 'as it was, where nothing came of it elsewhere');
  flow.pieces.push({ index: flow.pieces.length + 1, key: 'x', digest: 'x', size: 480000, gap: '', take: true, release: '' });  // recorded in another tab
  flow.size += 480000;
  await shown();
  assert.deepEqual(standsAt(flow), PAUSED_AT('0:37'));
  await at('');
  assert.deepEqual([await shown(), D.page.screen], [0, 'list'], 'nothing is read of one on no screen');
  D.endAll('test');
});

test('after Finish the page says that the server cannot be reached exactly while the last try did not get through', async () => {
  const slow = await visiting();
  await slow.start();
  slow.offline = true;
  await slow.room(130000, { step: 500 });
  await slow.press('visit-pause');
  Object.assign(slow, { offline: false, answer: url => (url.endsWith('/segments') ? { hold: true } : undefined) });
  await slow.room(31000);  // the next try is out, and is answered slowly
  await slow.press('visit-finish');
  assert.equal(slow.lines(), 'The server cannot be reached now. It is tried again by itself. If it stays away for 15 minutes, you must '
    + 'sign in again before the rest is sent.', 'the last answer was none');
  const { answer } = slow;
  for (let left = 9; left > 0; left--) {
    const { url, ...init } = slow.calls('/segments').at(-1);
    slow.answer = () => undefined;
    const stored = slow.serve(url, init);
    slow.answer = left > 1 ? answer : slow.answer;
    heldOut(asked => asked.endsWith('/segments')).release(stored);
    await slow.room(3000);
    assert.equal(slow.lines(), '', `${left} pieces were left`);
  }
  assert.equal(slow.state, 'transcribing');
  slow.whole();
  D.endAll('test');

  const flow = await visiting();
  await flow.start();
  await flow.room(20000);
  await flow.press('visit-pause');
  flow.offline = true;
  await flow.press('visit-finish');
  await flow.room(1000);
  assert.deepEqual([flow.sign(), flow.lines()], ['Sending the last minute. Keep this page open.', D.TRIED_AGAIN_TEXT], 'nothing waits but its Finish');
  flow.offline = false;
  await flow.room(31000);
  assert.deepEqual([flow.state, D.page.visits.size], ['transcribing', 0]);
  D.endAll('test');
});

test('what the doctor may say if they ask: the sound goes after thirty days, or is kept while the practice must keep its records, as the last answer had it', async () => {
  const flow = await visiting();
  const says = async () => {
    await at('#visit');
    return flow.all('.note').map(({ text }) => text).filter(line => line.startsWith('If they ask'));
  };
  assert.deepEqual(await says(), [VISIT.if_asked]);
  for (const legal of [true, false]) {  // set, and lifted, after the page was loaded: the list tells of it
    flow.legal = legal;
    await at('');
    assert.deepEqual(await says(), [legal ? VISIT.if_asked_held : VISIT.if_asked]);
  }
  D.endAll('test');
});

test('a microphone that goes and does not come back: the pause says how long ago the last sound came; after the doctor\'s own Pause nothing is said', async () => {
  const flow = await visiting();
  const line = () => flow.last();
  await flow.start();
  await flow.room(599000, { step: 500 });
  unplug('ended');
  await flow.room(59000, { step: 500 });
  assert.equal(line(), '', 'not a minute yet');
  await flow.room(2000);
  assert.deepEqual([flow.sign(), line()], ['Paused - not recording', 'Its last sound came 1 minute ago.']);
  await D.sendActivity();  // somebody is at the page: the sign-in goes on
  await flow.room(838000, { step: 500 });
  assert.equal(line(), 'Its last sound came 14 minutes ago.', 'whole ones that are over');
  await flow.room(2000);
  assert.equal(line(), 'Its last sound came 15 minutes ago.');
  await plug();
  await flow.press('visit-resume');
  assert.equal(line(), '');
  await flow.room(5000);
  assert.deepEqual([flow.sign(), line()], ['Recording', '']);
  await flow.press('visit-pause');
  await flow.room(600000, { step: 1000 });
  assert.equal(line(), '', 'the doctor pressed Pause');
  await flow.press('visit-resume');
  await flow.room(11000, { thread: false });
  assert.deepEqual([flow.sign(), line()], ['NOT RECORDING', 'Its last sound came 10 minutes ago.'], 'a Resume that brought none: the true last one');
  D.endAll('test');

  const zeros = await visiting();
  await zeros.start();
  await zeros.room(20000);
  await zeros.room(61000, { zeros: true });
  assert.equal(zeros.last(), 'Its last sound came 1 minute ago.', 'a minute of zeros was no sound');
  D.endAll('test');

  const anew = await visiting({ address: `#d/${DICTATION_ID}`, stored: { pieces: [{ index: 1, size: 32000 }], size: 32000 } });
  const ends = 'What was sent of this visit ends at 0:01 (14 Jan 2027, 9:42 PM PST). What was said after that is not in it.';
  assert.equal(anew.last(), ends, 'recorded on another page: as the server has it');
  await anew.press('visit-resume');
  await anew.room(75000, { thread: false });
  assert.equal(anew.last(), ends, 'also after a Resume that brought none');
  D.endAll('test');
});

test('a visit opened on another device while the first records: where what was sent of it ends, and not that it broke off, however long its last piece is', async () => {
  const says = async (sizes, shell = {}) => {
    const flow = await visiting({ address: `#d/${DICTATION_ID}`, shell,
      stored: { pieces: sizes.map((size, i) => ({ index: i + 1, size })), size: sizes.reduce((sum, size) => sum + size, 0) } });
    const words = flow.last();
    D.endAll('test');
    return words;
  };
  const ends = at => `What was sent of this visit ends at ${at} (${LAST_SOUND}). What was said after that is not in it.`;
  assert.equal(await says([480000]), ends('0:15'));
  assert.equal(await says([480000, 32000]), ends('0:16'));
  assert.equal(await says([480000, 480000], { seconds: 30 }), ends('0:30'), 'also of a full one');
  assert.equal(await says([]), '', 'nothing of it is stored');
});

test('a browser that lets the page look but once a minute still notices an audio thread that stands still', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  const minute = async () => {
    clock.wall += 59999;
    for (const timer of timers.list) timer.at = Math.max(timer.at, clock.wall + 1);
    await flow.room(1, { step: 1, thread: false });
  };
  await minute();
  assert.equal(flow.sign(), 'Recording', 'the sound of meanwhile may come after a late look');
  const since = clock.wall;
  await minute();
  assert.deepEqual([flow.sign(), doc.title, flow.tones(since)], ['Paused - not recording', 'Not recording - QuillMD Dictation Studio', ['60 loud']]);
  D.endAll('test');
});

test('Finish over an hour of sound that waits: it goes on being sent, and is not told to stand still for it', async () => {
  const flow = await visiting();
  await flow.start();
  flow.answer = url => (url.endsWith('/segments') ? 'offline' : undefined);
  await flow.room(3600000, { step: 500 });
  assert.ok(flow.visit().queue.length >= D.MOST_WAITING);
  await flow.press('visit-finish');
  await flow.room(5000);
  assert.deepEqual([flow.sign(), flow.one('#visitWhy'), flow.buttons()], ['Sending the last 60 minutes. Keep this page open.', null, ['Your dictations']]);
  D.endAll('test');
});

test('a tone found its engine asleep: it is woken, and the tone comes a second later, not with the next alarm', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  const engine = flow.visit().engine;
  engine.become('suspended');
  const since = clock.wall;
  unplug('ended');
  await flow.room(500);
  assert.deepEqual([flow.sign(), engine.state, flow.tones(since)], ['NOT RECORDING', 'running', []]);
  await flow.room(5000);
  assert.deepEqual(flow.tones(since), ['1 loud']);
  assert.doesNotMatch(flow.lines(), /cannot make a sound/);
  D.endAll('test');
});

test('one ping a minute keeps the sign-in of a visit that records or is still being sent, never more', async () => {
  const flow = await visiting();
  await flow.start();
  const spaces = async () => {
    const from = flow.pings.length;
    await flow.room(600000, { step: 500 });
    const pings = flow.pings.slice(from).map(([when]) => when);
    assert.ok(pings.length >= 9 && pings.length <= 10, String(pings.length));
    assert.ok(pings.every((when, i) => !i || when - pings[i - 1] >= 60000), 'a minute lies between two');
  };
  await spaces();
  flow.answer = url => (url.endsWith('/segments') ? 'offline' : undefined);
  await flow.room(20000);
  await flow.press('visit-pause');
  await flow.press('visit-finish');
  await spaces();
  await at('');
  await flow.press('visit-leave');
  await at(hash.value);
  assert.equal(D.page.screen, 'list');
  await spaces();
  D.endAll('test');
});

// --- a visit: whose sign-in it is, what the practice must keep, and the odd ways of microphones ---
test('signed in again where the list of documents is cut: only a visit that may be missing from it is asked for by its number', async () => {
  const own = `/api/dictations/${DICTATION_ID}`;
  const cut = (...states) => url => (url === '/api/dictations'
    ? { status: 200, body: { more: true, held: false, dictations: states.map(state => ({ id: SECOND_ID, state, template: {}, times: {} })) } } : undefined);
  const over = async change => {
    const flow = await visiting();
    await flow.start();
    await flow.room(20000);
    flow.capAt = clock.wall;
    await D.sendActivity();
    await flow.room(1000);
    onlySays(flow, `Not recording. ${again('minute is')}`);
    const from = requests.length;
    flow.signIn(change);
    await flow.room(31000);
    return [flow, askedSince(from).filter(each => !each.startsWith(D.ACTIVITY_URL))];
  };
  const goesOn = flow => {
    assert.equal(flow.sign(), 'Paused - not recording');
    assert.doesNotMatch(flow.screen.main.innerHTML, /lost/);
    flow.whole();
    D.endAll('test');
  };
  let [flow, asked] = await over({ answer: cut('review') });
  assert.deepEqual(asked.slice(0, 2), ['/api/dictations poll', `${own} poll`], 'behind a hundred younger ones');
  goesOn(flow);
  for (const [name, states, asks] of [['a hundred not signed', ['review'], [`${own} poll`]], ['more than a hundred, the last of them signed', ['review', 'signed'], []]]) {
    [flow, asked] = await over({ stranger: true, answer: cut(...states) });
    assert.deepEqual(asked, ['/api/dictations poll', ...asks], `another doctor with ${name}`);
    saysLost(flow, 1, name);
    D.endAll('test');
  }
  [flow, asked] = await over({ answer: url => (url === own ? 'offline' : cut('review')(url)) });
  assert.deepEqual([asked, requests.filter(({ url }) => url === own).length], [['/api/dictations poll', `${own} poll`], 2], 'no answer is none: asked again');
  onlySays(flow, `Not recording. ${again('minute is')}`);
  flow.answer = cut('review');
  await flow.room(16000);
  goesOn(flow);
});

test('signed in again with two visits here, one of them discarded in another tab: only that one goes', async () => {
  const flow = await visiting();
  const ends = [];
  D.page.visits.set(SECOND_ID, { state: 'paused', end: why => { ends.push(why); D.page.visits.delete(SECOND_ID); } });
  await flow.start();
  flow.signIn({ answer: url => (url === '/api/dictations' ? { status: 200, body: { more: true, dictations: [] } }
    : url.endsWith(SECOND_ID) ? { status: 404, body: { error: 'Not found.' } } : undefined) });
  await D.sendActivity();
  await settle(20);
  assert.deepEqual([[...D.page.visits.keys()], ends], [[DICTATION_ID], ['signed-out']]);
  D.endAll('test');
});

test('the times of a new sign-in are taken from the answer that tells of it: the end of the old one signs nobody out', async () => {
  const flow = await visiting();
  await flow.start();
  flow.capAt = clock.wall + 60000;
  await D.sendActivity();  // so much is known here
  await flow.room(65000, { step: 500 });
  onlySays(flow, `Not recording. ${again('minute is')}`);
  let pings = 0;
  flow.signIn({ answer: url => (url === D.ACTIVITY_URL && ++pings > 1 ? 'offline' : undefined) });
  await flow.room(61000);
  assert.deepEqual([pings > 1, D.idle.gone, flow.sign()], [true, false, 'Paused - not recording']);
  flow.whole();
  D.endAll('test');
});

test('a visit begun while it is asked whose sign-in it is, is nobody\'s to wipe', async () => {
  const flow = await visiting();
  await flow.start();
  flow.signIn({ answer: (url, method) => (url === '/api/dictations' && method === 'GET' ? { hold: true } : undefined) });
  await D.sendActivity();
  D.page.visits.set(SECOND_ID, { state: 'paused', end: () => assert.fail('it was not there to ask for') });
  heldOut(url => url === '/api/dictations').release({ status: 200, body: { dictations: [{ id: DICTATION_ID }] } });
  await settle(20);
  assert.deepEqual([[...D.page.visits.keys()], D.idle.session], [[DICTATION_ID, SECOND_ID], flow.session]);
  D.page.visits.delete(SECOND_ID);
  D.endAll('test');
});

test('another doctor signs in, and a piece is the first to be refused: what waits is told as lost, not let go of like a visit discarded', async () => {
  const flow = await visiting();
  await flow.start();
  const buffers = everyBuffer(flow);
  flow.answer = url => (url.endsWith('/segments') ? 'offline' : undefined);
  await flow.room(105000, { step: 500 });
  await D.sendActivity();  // the next one is a minute away
  const from = requests.length;
  flow.signIn({ stranger: true, answer: url => (url === D.ACTIVITY_URL ? 'offline' : undefined) });
  await flow.room(31000);
  assert.deepEqual([flow.sign(), askedSince(from)], ['Recording', [`/api/dictations/${DICTATION_ID}/segments `, `${D.ACTIVITY_URL} poll`]],
    'who is signed in is not known yet, so nothing is let go of');
  flow.answer = () => undefined;
  const since = clock.wall;
  await flow.room(31000);
  assert.equal(askedSince(from).at(-1), '/api/dictations poll');
  assert.match(flow.tones(since).join(), /^\d+ loud$/);
  saysLost(flow, 3);
  assert.ok(buffers().every(allZero));
  D.endAll('test');
});

test('two visits still held when the doctor signs out in another tab: what is lost is told as the sum of both', async () => {
  const flow = await visiting();
  flow.answer = url => (url.endsWith('/segments') ? 'offline' : undefined);
  await flow.start();
  await flow.room(100000, { step: 500 });
  await at('');
  await flow.press('visit-leave');
  await at(hash.value);
  Object.assign(flow, { id: SECOND_ID, key: '', state: '' });  // the server's next one
  await flow.start();
  await flow.room(100000, { step: 500 });
  assert.deepEqual([...D.page.visits.keys()], [DICTATION_ID, SECOND_ID]);
  D.receiveSession({ type: 'signed-out', reason: 'expired', session: TAG });
  await settle(40);
  saysLost(flow, 4);
  D.endAll('test');
});

test('a visit recorded while the practice must keep all its records: a pause offers the way back, and says what keeps it from being sent', async () => {
  let flow = await visiting();
  flow.legal = true;
  await at('');  // the list tells of it
  await flow.start();
  await flow.press('visit-pause');
  const says = () => [flow.buttons(), textsOf(flow.all('.note'))];
  assert.deepEqual(says(), [['Resume', 'Finish', 'Your dictations'], [D.SAY_REST_TEXT, D.RESUME_WHEN_TEXT, D.NOT_WANTED_HELD_TEXT]]);
  await flow.press('list');
  await at(hash.value);
  assert.equal(D.page.screen, 'list');
  D.endAll('test');

  flow = await visiting({ address: `#d/${DICTATION_ID}`, stored: { legal: true } });
  assert.deepEqual(says(), [['Resume', 'Your dictations'], [D.SAY_REST_TEXT, D.RESUME_WHEN_TEXT]], 'paused before any sound: nothing is there to be sent');
  D.endAll('test');
});

test('where recording visits is not open Resume says so and takes no microphone; what is stored can be finished at once', async () => {
  const pieces = [{ index: 1, key: 'key 1', digest: '', size: 32000, gap: '', take: true, release: '0' }];
  const flow = await visiting({ address: `#d/${DICTATION_ID}`, shell: { open: false }, stored: { pieces, size: 32000 } });
  await flow.room(2000);  // the page was loaded again, and has rung for that
  await flow.press('visit-resume');
  assert.deepEqual([flow.said(), flow.sign(), media.asks.length, flow.tones(clock.wall)],
    [CONTRACT.sentences.visit_not_open, 'Paused - not recording', 0, ['0 loud']], 'the doctor may have turned to the patient');
  await flow.press('visit-finish');
  assert.deepEqual([finishes(), flow.state], [[{ segment_count: 1, byte_total: 32000 }], 'transcribing']);
  D.endAll('test');
});

test('a browser without an audio engine says that it cannot record; one that tells nothing of its microphone records, and asks for none by itself', async () => {
  let flow = await atStart();
  D.env.AudioContext = () => undefined;
  await flow.press('visit-start');
  assert.deepEqual([flow.said(), posted(), locked(flow)], [`Nothing is recorded. ${D.CANNOT_RECORD_TEXT}`, [], [false, false, false]]);
  D.endAll('test');

  flow = await visiting();
  const { getUserMedia } = media;
  media.getUserMedia = async constraints => {
    const stream = await getUserMedia(constraints);
    stream.getTracks()[0].getSettings = undefined;
    return stream;
  };
  await flow.start();
  await flow.room(5000);
  unplug('ended');
  await plug();
  await flow.room(30000);
  assert.deepEqual([flow.sign(), media.asks.length], ['NOT RECORDING', 1], 'whether it is the same one could not be told');
  await flow.room(31000);
  await flow.press('visit-resume');
  await flow.room(2000);
  assert.deepEqual([flow.sign(), media.asks.length], ['Recording', 2]);
  await flow.press('visit-pause');
  flow.whole();
  D.endAll('test');
});

test('a microphone given back while a call still mutes it is kept, and its first sound goes on', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  unplug('ended');
  await plug();
  media.live.lose('mute');
  const asked = media.asks.length;
  await flow.room(4000);
  assert.deepEqual([flow.sign(), listening(), media.asks.length], ['NOT RECORDING', 1, asked]);
  media.live.muted = false;
  await flow.room(200);
  assert.equal(flow.sign(), 'Recording');
  await flow.press('visit-pause');
  flow.whole();
  D.endAll('test');
});

test('a loss within a loss: its words follow it, its minute is no longer, and a microphone that goes as it is given is not asked for without a rest', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  const last = clock.wall;
  const why = () => flow.one('#visitWhy').text.replace(` ${D.COMES_BACK_TEXT}`, '');
  await flow.room(6500, { thread: false });
  assert.deepEqual([flow.sign(), why()], ['NOT RECORDING', D.MIC_SILENT_TEXT]);
  const { getUserMedia } = media;
  media.getUserMedia = async constraints => {
    const stream = await getUserMedia(constraints);
    setImmediate(() => stream.getTracks()[0].lose('ended'));
    return stream;
  };
  media.live.lose('ended');
  await settle(20);
  assert.deepEqual([flow.sign(), why()], ['NOT RECORDING', D.MIC_LOST_TEXT]);
  const [asked, pause] = [media.asks.length, flow.one('#visitTurn')];
  await flow.room(20000);
  assert.ok(media.asks.length - asked <= 4, `asked for ${media.asks.length - asked} times in twenty seconds`);
  assert.equal(flow.one('#visitTurn'), pause, 'Pause stands under the hand: nothing is drawn or said again for a loss already told');
  await flow.room(last + 61500 - clock.wall);
  assert.equal(flow.sign(), 'Paused - not recording', 'a minute after the last sound, whatever came between');
  D.endAll('test');
});

test('Pause pressed as the device falls asleep stays the doctor\'s own, whenever the last sound of the take comes', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  const node = FakeNode.made.at(-1);
  const waits = [];
  node.port.postMessage = message => waits.push(message);
  await flow.press('visit-pause');
  asleep(flow.visit(), 600000, 900);
  const woke = clock.wall;
  node.recorder.push(heardInRoom(3000, 160));  // what the audio thread still had
  for (const message of waits) node.command(message);
  await flow.room(30000);
  assert.deepEqual([flow.sign(), flow.one('#visitWhy'), flow.tones(woke)], ['Paused - not recording', null, ['1 soft']], 'a pause to remind of, no alarm');
  D.endAll('test');
});

// --- a visit lives in one tab ---
// A second tab of the same browser: the page's script once more, with a screen, an address, timers and tones of its own. The
// server, the microphone, the clock, the locks and what is said between tabs are those of the first.
async function secondTab(flow, address = '', { boots = false } = {}) {
  const file = path.join(STATIC, 'dictation.js');
  const first = require.cache[file];
  delete require.cache[file];
  const own = require(file);
  require.cache[file] = first;
  assert.notEqual(own, D);
  const Tones = class extends VisitContext {};
  Tones.tones = [];
  const soon = async () => {  // the browser's locks are asked twice, a tenth of a second apart
    await settle(20);
    await flow.room(200);
    await settle(20);
  };
  const tab = Object.assign(tabScreen(), { own, hash: '', gone: [], timers: new Set(),
    at: async to => {
      tab.hash = to;
      own.route();
      await soon();
    },
    press: async action => {
      await flow.room(1000);
      const el = tab.one(doing(action));
      assert.ok(el, `drawn there: ${action}`);
      for (const each of [...tab.takers]) {  // the page's listeners that take a click before it comes to the button
        if (each.once) tab.takers.delete(each);
        each.act();
      }
      own.onClick({ detail: 1, target: targetOf(el) });
      await soon();
    },
    takers: new Set(),
    tones: since => heardAs(Tones.tones, since) });
  Object.assign(own.env, D.env, { document: () => tab.screen.doc, AudioContext: () => Tones, assign: url => { tab.gone.push(url); },
    hash: () => tab.hash, setHash: value => { tab.hash = value; }, replaceHash: value => { tab.hash = value; },
    setTimeout: (fn, ms) => {
      const id = timers.set(fn, ms);
      tab.timers.add(id);
      return id;
    } });
  if (boots) {  // the page loaded anew in its tab, from its first line; `visited`: what the tab's history holds from there on
    const comes = (value, at) => {
      tab.visited[at] = value;
      tab.hash = value.slice(`${value}#`.indexOf('#'));  // an address without a hash has none
    };
    Object.assign(tab, { hash: address, visited: [address] });
    tab.screen.doc.addEventListener = (type, act, how) => { if (type === 'click' && how?.capture) tab.takers.add({ act, once: how.once }); };
    Object.assign(own.env, { replaceHash: value => comes(value, tab.visited.length - 1), pushHash: value => comes(value, tab.visited.length) });
    const { printName, workletUrl, visit } = D.page.shell;
    Object.assign(tab.screen.doc.body.dataset, { printName, worklet: workletUrl, visitJson: JSON.stringify(visit), idleSeconds: '900', capSeconds: '36000',
      warningSeconds: '120', session: flow.session });
    own.boot();
    await soon();
    return tab;
  }
  Object.assign(own.page, { shell: D.page.shell, printName: D.page.printName });
  if (!D.idle.channel) D.openSessionChannel();
  // the page is a moment older than its first ping, whose answer it tells the others
  own.startIdleWatch({ idleSeconds: '899', capSeconds: '36000', warningSeconds: '120', session: flow.session });
  await tab.at(address);
  return tab;
}
// The first tab stands still, as one in the background of a telephone does: no timer of it runs and no word reaches it, and
// both come at once when it is looked at again, by what this gives back.
function standsStill(tab) {
  const [mine, waiting] = [timers.list.filter(({ id }) => !tab.timers.has(id)), []];
  timers.list = timers.list.filter(({ id }) => tab.timers.has(id));
  const channels = [D.page.visitTabs, D.idle.channel].map(channel => [channel, channel.onmessage]);
  for (const [channel, heard] of channels) channel.onmessage = event => { waiting.push([heard, event]); };
  return async () => {
    for (const [channel, heard] of channels) channel.onmessage = heard;
    for (const timer of mine) timer.at = Math.max(timer.at, clock.wall);
    timers.list.push(...mine);
    for (const [heard, event] of waiting) heard(event);
    D.onVisibility();
    D.scheduleIdle();
    await settle(40);
  };
}
const bothGone = tab => {
  D.endAll('test');
  tab.own.endAll('test');
};
const standsAt = tab => [tab.sign(), tab.one('#clock')?.text, tab.buttons(), tab.screen.doc.title.replace('QuillMD Dictation Studio', '')];
const PAUSED_AT = length => ['Paused - not recording', `${length} of 60:00`, ['Resume', 'Finish', 'Discard'], 'Not recording - '];
const RECORDS_AT = length => ['Recording', `${length} of 60:00`, ['Pause'], 'Recording - '];
const ELSEWHERE = ['This visit is open in another tab', '', ['Your dictations'], ''];
const NO_ANSWER = { status: 503, body: { error: 'x' } };
const saidToTabs = flow => flow.news.filter(([channel]) => channel === D.VISIT_CHANNEL).map(([, data]) => data);

test('a visit that is recorded in one tab is open in no other: the second says where it is, offers nothing, and reads it anew once it may', async () => {
  const flow = await visiting();
  await flow.start();
  assert.deepEqual([...flow.browser.ends.keys()], [`${D.VISIT_CHANNEL}:${DICTATION_ID}`]);
  await flow.room(20000);
  const tab = await secondTab(flow, `#d/${DICTATION_ID}`);
  const from = requests.length;
  for (let look = 0; look < 3; look++) {
    assert.deepEqual(standsAt(tab), ELSEWHERE);
    assert.deepEqual([tab.one('#visitWhy').text, tab.lines(), textsOf(tab.all('.note')), tab.tones()], [D.ELSEWHERE_TEXT, '', [], []]);
    assert.equal(tab.status.textContent, `This visit is open in another tab. ${D.ELSEWHERE_TEXT}`);
    await flow.room(20000);
  }
  assert.equal(requests.slice(from).some(({ method }) => method === 'GET'), false, 'nothing is asked of the server for it meanwhile');
  assert.deepEqual([flow.sign(), flow.tones()], ['Recording', []]);
  await flow.press('visit-pause');
  await flow.room(2000);
  assert.deepEqual([standsAt(tab), standsAt(flow), tab.tones()], [PAUSED_AT('1:22'), PAUSED_AT('1:22'), []]);
  assert.deepEqual(requests.slice(from).filter(({ method }) => method === 'GET').map(({ headers }) => headers['X-CPT-Poll']), ['1'],
    'read once, and a tab that looks by itself keeps no sign-in');
  bothGone(tab);
});

test('a visit gone on with in the second tab: the first says so, loses nothing, and either goes on from what the other stored', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(19000);
  await flow.press('visit-pause');
  const tab = await secondTab(flow, `#d/${DICTATION_ID}`);
  assert.deepEqual([standsAt(flow), standsAt(tab)], [PAUSED_AT('0:20'), PAUSED_AT('0:20')], 'at work in neither: open in both');
  await flow.room(1000);  // a page just loaded tells its pause aloud
  const since = clock.wall;
  await tab.press('visit-resume');
  await flow.room(9000);
  assert.deepEqual([standsAt(tab), standsAt(flow), flow.tones(since)], [RECORDS_AT('0:30'), ELSEWHERE, []]);
  await tab.press('visit-pause');
  await flow.room(2000);
  assert.deepEqual([standsAt(tab), standsAt(flow)], [PAUSED_AT('0:31'), PAUSED_AT('0:31')], 'with what the second recorded');
  await flow.press('visit-resume');
  await flow.room(17000);
  assert.deepEqual([standsAt(flow), standsAt(tab)], [RECORDS_AT('0:47'), ELSEWHERE]);
  assert.equal(flow.pieces.length, 4, 'taken as the next one');
  await flow.press('visit-pause');
  await flow.room(2000);
  assert.deepEqual(standsAt(tab), PAUSED_AT('0:48'));
  assert.deepEqual(saidToTabs(flow), [1, 2, 3].map(() => ({ id: DICTATION_ID, records: true })), 'at the first sound of each take');
  await tab.press('visit-finish');
  await flow.room(2000);
  assert.deepEqual(saidToTabs(flow).slice(3), [{ id: DICTATION_ID, records: false }], 'and once its Finish was taken');
  assert.deepEqual([flow.state, tab.own.page.screen, D.page.screen, D.page.visits.size], ['transcribing', 'status', 'status', 0]);
  assert.doesNotMatch(doc.title, /ecording - /);
  assert.deepEqual([flow.tones(), tab.tones(since), [...flow.browser.ends.keys()]], [[], [], []]);
  flow.whole();
  bothGone(tab);
});

test('a copy of the visit that is on no screen is let go of when another tab records it, and so is one the server has more of', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.press('visit-pause');
  await at('');
  const copy = D.page.visits.get(DICTATION_ID);
  assert.equal(copy.wiped, false);
  const tab = await secondTab(flow, `#d/${DICTATION_ID}`);
  D.page.visitTabs.onmessage({ data: { id: SECOND_ID, records: true } });
  assert.equal(copy.wiped, false, 'another visit');
  await tab.press('visit-resume');
  await flow.room(3000);
  assert.deepEqual([copy.wiped, D.page.visits.size, D.page.screen], [true, 0, 'list']);
  await tab.press('visit-pause');
  await flow.room(2000);
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual(standsAt(flow), standsAt(tab));
  bothGone(tab);

  const deaf = await visiting();  // a browser whose tabs do not hear each other
  await deaf.start();
  await deaf.press('visit-pause');
  await at('');
  const older = D.page.visits.get(DICTATION_ID);
  deaf.pieces.push({ index: 2, key: 'of another tab', digest: '', size: 320000, gap: 'paused:9', take: true, release: '' });
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual([older.wiped, D.page.visits.size, deaf.visit() === older], [true, 1, false]);
  assert.deepEqual(standsAt(deaf), PAUSED_AT('0:11'));
  D.endAll('test');
});

test('the press looks once more: a visit gone on with in another tab is neither resumed nor finished here', async () => {
  for (const action of ['visit-resume', 'visit-finish']) {
    const flow = await visiting();
    await flow.start();
    await flow.press('visit-pause');
    const tab = await secondTab(flow, `#d/${DICTATION_ID}`);
    media.holdNext = 1;  // its microphone is asked for, and no sound has come
    await tab.press('visit-resume');
    assert.deepEqual([tab.sign(), standsAt(flow)], ['Not recording yet', PAUSED_AT('0:01')], 'the first has heard nothing yet');
    const [asks, posts] = [media.asks.length, flow.calls('').length];
    await flow.press(action);
    await flow.room(200);
    assert.deepEqual([standsAt(flow), flow.one('#visitWhy').text], [ELSEWHERE, D.ELSEWHERE_TEXT], action);
    assert.deepEqual([media.asks.length, flow.calls('').length, flow.state], [asks, posts, 'recording'], `${action}: nothing is asked for, nothing is sent`);
    media.waiting.shift()();
    await flow.room(5000);
    assert.equal(tab.sign(), 'Recording');
    bothGone(tab);
  }
});

test('signed in again in a new tab and gone on there: nothing that waited in the first is lost, however soon and whatever is pressed', async () => {
  const goesOn = async (tab, flow) => {
    await tab.press('visit-resume');
    await flow.room(20000);
    assert.equal(tab.sign(), 'Recording');
  };
  const rows = { Finish: [0, () => {}], 'Finish, a slow doctor': [40000, () => {}], 'Resume and talk on': [0, goesOn],
    'Resume, and Pause at once': [0, async (tab, flow) => { await goesOn(tab, flow); await tab.press('visit-pause'); await flow.room(2000); }],
    'a telephone, the first tab standing still': [60000, () => {}, true] };
  for (const [name, [slow, act, still]] of Object.entries(rows)) {
    const flow = await visiting();
    await flow.start();
    await flow.room(15000);
    flow.answer = url => (url.endsWith('/segments') ? NO_ANSWER : undefined);
    await flow.room(40000);
    flow.capAt = clock.wall;
    await D.sendActivity();
    await flow.room(5000);
    onlySays(flow, `Not recording. ${again('minute is')}`, name);
    const stored = flow.pieces.length;
    flow.signIn();
    flow.answer = url => (url.endsWith('/segments') && !flow.sound ? { hold: true } : undefined);  // a slow way to the server
    const tab = await secondTab(flow);
    const looksAgain = still && standsStill(tab);
    await tab.at(`#d/${DICTATION_ID}`);
    assert.deepEqual([standsAt(tab), flow.pieces.length], [ELSEWHERE, stored], `${name}: while the first still has sound to send`);
    await flow.room(slow);
    if (still) {
      assert.deepEqual([standsAt(tab), flow.pieces.length], [ELSEWHERE, stored], `${name}: for as long as it stands still`);
      await looksAgain();
    } else assert.deepEqual([flow.sign(), standsAt(tab)], ['Paused - not recording', ELSEWHERE], name);
    flow.sound = true;
    const [asked] = flow.calls('/segments').slice(-1);
    heldOut(url => url === asked.url).release(flow.serve(asked.url, asked));
    await settle(60);
    assert.equal(D.visitBusy(), false, `${name}: sent without another moment's wait`);
    await flow.room(2000);
    assert.deepEqual(standsAt(tab), standsAt(flow), name);
    assert.deepEqual(standsAt(tab), PAUSED_AT('0:55'), name);
    await act(tab, flow);
    if (tab.sign() === 'Recording') {
      assert.deepEqual(standsAt(flow), ELSEWHERE, name);
      await tab.press('visit-pause');
      await flow.room(2000);
    }
    await tab.press('visit-finish');
    await flow.room(2000);
    assert.deepEqual([flow.state, tab.own.page.screen, D.page.screen], ['transcribing', 'status', 'status'], name);
    flow.whole();
    bothGone(tab);
  }
});

test('what waits is sent the moment the doctor is signed in again, however long the wait between two tries had become; and the tries begin anew', async () => {
  for (const [name, finish] of [['a visit in a pause', false], ['a visit whose Finish is out', true]]) {
    const flow = await visiting();
    await flow.start();
    await flow.room(16000);
    if (finish) await flow.press('visit-pause');
    const to = finish ? '/finish' : '/segments';
    if (finish) await flow.room(2000);
    flow.answer = url => (url.endsWith(to) ? NO_ANSWER : undefined);
    if (finish) await flow.press('visit-finish');
    await flow.room(100000, { step: 500 });
    flow.capAt = clock.wall;
    await D.sendActivity();
    await flow.room(1000);
    const [since, tried] = [clock.wall, flow.calls(to).length];
    flow.signIn();
    await D.checkSession();  // another tab told it
    await settle(40);
    assert.deepEqual([clock.wall, flow.calls(to).length], [since, tried + 1], `${name}: tried at once`);
    await flow.room(8000);
    assert.equal(flow.calls(to).length, tried + 3, `${name}: and after two and four seconds, not after thirty`);
    flow.answer = () => undefined;
    flow.over = true;
    await D.sendActivity();
    await flow.room(1000);
    flow.signIn();
    const then = clock.wall;
    await D.checkSession();
    await settle(80);
    assert.deepEqual([clock.wall, D.visitBusy(), flow.state], [then, false, finish ? 'transcribing' : 'recording'], name);
    flow.whole();
    D.endAll('test');
  }
});

test('a visit done with before the browser gave it its hold leaves nothing held', async () => {
  const flow = await visiting();
  let gone;
  flow.browser.request(`${D.VISIT_CHANNEL}:${DICTATION_ID}`, () => new Promise(resolve => { gone = resolve; }));  // of a tab that is closing
  await flow.start();
  await flow.room(5000);
  await flow.press('visit-pause');
  await flow.room(3000);
  assert.equal(D.visitBusy(), false);
  gone();
  await settle(20);
  assert.deepEqual([...flow.browser.ends.keys()], []);
  D.endAll('test');
});

test('a browser without locks, or whose locks fail, records and finishes a visit as if this were its only tab', async () => {
  const none = { 'no such thing': undefined, 'one that throws': { request() { throw new Error('browser words'); } },
    'one that refuses': { request: async () => { throw new Error('browser words'); } } };
  for (const [name, locks] of Object.entries(none)) {
    const flow = await visiting();
    D.env.locks = () => locks;
    await flow.start();
    await flow.room(5000);
    const tab = await secondTab(flow, `#d/${DICTATION_ID}`);
    assert.equal(tab.sign(), 'Paused - not recording', name);
    assert.equal(flow.sign(), 'Recording', name);
    await flow.press('visit-pause');
    await flow.press('visit-resume');
    await flow.room(5000);
    assert.equal(flow.sign(), 'Recording', name);
    await flow.press('visit-pause');
    await flow.press('visit-finish');
    await flow.room(1000);
    assert.deepEqual([flow.state, D.page.screen], ['transcribing', 'status'], name);
    flow.whole();
    bothGone(tab);
  }
});

test('an end that no press on this page brought while it records is heard to its last tone before the page goes', async () => {
  const ends = {
    'signed out by hand in another tab': [() => D.receiveSession({ type: 'signed-out', reason: 'expired', session: TAG }), ''],
    'another doctor signed in': [flow => { flow.signIn({ stranger: true }); return D.checkSession(); }, ''],
    'discarded at another computer': [async flow => { flow.state = 'discarded'; await D.api(`/api/dictations/${DICTATION_ID}`).catch(() => {}); }, ' removed'],
    'Dictation switched off': [async flow => {
      flow.answer = url => (url === D.ACTIVITY_URL ? undefined : { status: 404, html: true });
      await D.api('/api/dictations').catch(() => {});
    }, 'Dictation Studio'],
  };
  for (const sent of [false, true]) {
    for (const [name_, [end, says]] of Object.entries(ends)) {
      const name = `${name_}, ${sent ? 'all of it sent' : 'five seconds not sent'}`;
      const flow = await visiting();
      await flow.start();
      await flow.room(5000);
      if (sent) {  // the microphone is asked for again
        await flow.press('visit-pause');
        media.holdNext = 1;
        await flow.press('visit-resume');
      }
      const since = clock.wall;
      const open = () => FakeContext.made.filter(({ state }) => state !== 'closed').length;
      await end(flow);
      await settle(40);
      assert.deepEqual([flow.tones(since), media.live.readyState, D.page.visits.size], [['0 loud'], 'ended', 0], name);
      const lost = !sent && !says.endsWith('removed');  // they asked for the deletion
      for (const ms of [0, 900]) {
        timers.advance(ms);
        await settle(20);
        assert.deepEqual([doc.title, flow.status.textContent], ['Not recording - QuillMD Dictation Studio', lost ? lostText(1) : 'Not recording'], name);
        assert.deepEqual([open(), assigned.length, Boolean(flow.one('h1'))], [1, 0, Boolean(says) || lost], `${name}, after ${ms} ms: the tones still sound`);
      }
      timers.advance(200);
      await settle(20);
      assert.deepEqual([open(), assigned.join()], [0, says || lost ? '' : '/login/?reason=expired&next=%2Fdictation%2F'], name);
      if (says) {
        assert.ok(flow.one('h1').text.endsWith(says));
        assert.equal(flow.said('messageError'), lost ? lostText(1) : '', name);
        await at('');
        assert.equal(doc.title, 'QuillMD Dictation Studio', `${name}: said until its screen is left`);
        D.receiveSession({ type: 'signed-out', reason: 'expired', session: TAG });
        assert.equal(assigned.length, 1, `${name}: nothing is left to say when the page goes later`);
      } else if (lost) saysLost(flow, 1, name);
      media.waiting.splice(0).forEach(go => go());
      D.endAll('test');
    }
  }
});

test('an end the doctor chose, or of a visit that stands still, makes no sound and waits for none', async () => {
  const signedOut = () => D.receiveSession({ type: 'signed-out', reason: 'expired', session: TAG });
  const ends = { 'the sign-out here': [false, () => D.onSignOut(), 0], 'the page put away': [false, () => D.endAll('pagehide'), 0],
    'a pause, signed out in another tab': [true, signedOut, 1] };
  for (const [name, [pause, end, gone]] of Object.entries(ends)) {
    const flow = await visiting();
    await flow.start();
    await flow.room(5000);
    if (pause) await flow.press('visit-pause');
    end();
    await settle(20);
    assert.deepEqual([flow.tones(), FakeContext.made.filter(({ state }) => state !== 'closed').length, assigned.length, doc.title],
      [[], 0, gone, 'QuillMD Dictation Studio'], name);
    D.endAll('test');
  }
});

test('from a list that cannot be shown the doctor goes back to the visit that is still being sent, which stands there at once', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  flow.offline = true;
  await flow.press('visit-pause');
  await at('');
  await flow.press('visit-leave');
  await at(hash.value);
  assert.deepEqual([D.page.screen, flow.all('.screen button').map(({ text }) => text)], ['message', ['Back to the visit']]);
  flow.offline = false;
  flow.answer = (url, method) => (url.endsWith('/segments') ? NO_ANSWER : method === 'GET' ? { hold: true } : undefined);
  press(flow, doing('open'));
  assert.equal(hash.value, `#d/${DICTATION_ID}`);
  const going = D.route();
  await settle(20);
  assert.deepEqual(standsAt(flow), PAUSED_AT('0:06'), 'before the server has said anything');
  await at('');
  flow.answer = url => (url.endsWith('/segments') ? NO_ANSWER : undefined);
  heldOut(url => url.endsWith(DICTATION_ID)).release(flow.serve(`/api/dictations/${DICTATION_ID}`, {}));
  await going;
  assert.deepEqual(standsAt(flow), PAUSED_AT('0:06'));
  await flow.press('visit-stay');  // what was asked meanwhile is still asked after the answer
  // and one that is sent while the list is still away: the plain message, with the way out
  flow.answer = url => (url.endsWith('/segments') ? NO_ANSWER : url === '/api/dictations' ? 'offline' : undefined);
  await at('');
  await flow.press('visit-leave');
  await at(hash.value);
  flow.answer = url => (url === '/api/dictations' ? 'offline' : undefined);
  await flow.room(43000);
  assert.deepEqual([D.visitBusy(), D.page.screen, flow.one('p').text, textsOf(flow.all('.screen button'))], [false, 'message', NOT_REACHED, ['Try again']]);
  flow.whole();
  D.endAll('test');
});

test('a list that cannot be shown while a visit is being discarded says that it is not deleted yet; beside one that is still sent, that', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.press('visit-pause');
  flow.answer = url => (url.endsWith('/discard') ? NO_ANSWER : url === '/api/dictations' ? 'offline' : undefined);
  press(flow, doing('discard'));
  click({ action: 'discard-go' });
  await settle(20);
  const says = async () => {
    await at('');
    return [flow.one('p').text, flow.one(doing('open')).attr('data-id')];
  };
  const away = 'Your dictations cannot be shown just now: the server could not be reached. ';
  assert.deepEqual(await says(), [`${away}A visit is not deleted yet: keep this page open.`, DICTATION_ID]);
  D.page.visits.set(SECOND_ID, { dictationId: SECOND_ID, busy: true, state: 'sending', end() {} });
  assert.deepEqual(await says(), [`${away}A visit is still being sent from this page: keep it open.`, SECOND_ID]);
  D.endAll('test');
});

test('a list on the screen whose read has no answer is read again until there is one, one read after another; one that was refused is not', async () => {
  const lists = from => requests.slice(from).filter(({ url, method }) => url === '/api/dictations' && method === 'GET').length;
  const flow = await visiting();
  await flow.start();
  await flow.press('visit-pause');
  const dictated = state => ({ status: 200, body: { held: false, dictations: [{ id: SECOND_ID, state, template: {}, times: { started: STARTED } }] } });
  let list = dictated('writing');
  flow.answer = (url, method) => (url === '/api/dictations' && method === 'GET' ? list : url.endsWith('/discard') ? { hold: true } : undefined);
  press(flow, doing('discard'));
  click({ action: 'discard-go' });
  await settle(20);
  await at('');
  let from = requests.length;
  heldOut(url => url.endsWith('/discard')).release({ status: 200, body: { id: DICTATION_ID, discarded: true } });
  await flow.room(13000);
  assert.equal(lists(from), 1 + 4, 'read at once for the visit, then every three seconds as before');
  list = NO_ANSWER;
  from = requests.length;
  await flow.room(39000);
  assert.deepEqual([lists(from), D.page.screen, flow.said('listError')], [4, 'list', ''], 'after three seconds, then every twelve');
  assert.ok(requests.slice(from).every(({ headers }) => headers['X-CPT-Poll'] === '1'), 'as nobody\'s activity');
  const words = flow.one('.row-state').text;
  list = dictated('ready');
  await flow.room(12000);
  assert.notEqual(flow.one('.row-state').text, words);
  from = requests.length;
  await flow.room(60000);
  assert.equal(lists(from), 0, 'nothing is waited for any more');
  // refused, or answered after the doctor went on to a screen with a clock of its own
  for (const end of [{ status: 403, body: { error: 'Not now.' } }, NO_ANSWER]) {
    list = dictated('writing');
    await at('');
    list = { hold: true };
    await flow.room(3000);
    if (end === NO_ANSWER) {
      flow.state = 'transcribing';
      await at(`#d/${DICTATION_ID}`);
      assert.equal(D.page.screen, 'status');
    }
    from = requests.length;
    heldOut(url => url === '/api/dictations').release(end);
    await flow.room(30000);
    assert.equal(lists(from), 0);
    if (end === NO_ANSWER) assert.ok(requests.slice(from).filter(({ url }) => url === `/api/dictations/${DICTATION_ID}`).length > 5, 'which goes on');
  }
  D.endAll('test');
});

test('while a visit needs the page no link leads out of it: the one in the head keeps its room, and a message leads to the list', async () => {
  const css = fs.readFileSync(path.join(STATIC, 'dictation.css'), 'utf8');
  assert.ok(css.includes('\n.busy .back{visibility:hidden}\n.busy~.main a:is([href="/"],.link){display:none}\n'));
  assert.match(PAGE_HTML, /<header class="topbar">[^]*<a class="back" href="\/">[^]*<\/header>[^]*<main id="main" class="main"/);
  // no other link it draws leads out of this tab: the files are saved, and the sign-in opens beside it (onClick)
  const links = [...SOURCE.matchAll(/<a [^>]*href="[^>]*>/g)].map(([link]) => link);
  assert.deepEqual([links.length, links.filter(link => !/href="\/"|class="link"|\$\{files\}\/|data-action="sign-in"/.test(link))], [5, []]);
  const flow = await visiting();
  const unreadable = async () => {
    await at(`#d/${SECOND_ID}`);
    if (flow.one(doing('visit-leave'))) {
      await flow.press('visit-leave');
      await at(hash.value);
    }
    assert.deepEqual([D.page.screen, flow.one('h1').text], ['message', 'Dictation']);
    return flow.one('.screen').children.at(-1);
  };
  const away = url => (url.endsWith(SECOND_ID) ? { status: 503, body: { error: 'x' } } : undefined);
  flow.answer = away;
  const plain = await unreadable();
  assert.deepEqual([plain.all('a').map(link => link.attr('href')), flow.head.size], [['/'], 0]);
  await flow.start();
  assert.deepEqual([...flow.head], ['busy']);
  flow.answer = url => (url.endsWith('/segments') ? NO_ANSWER : away(url));
  await flow.press('visit-pause');
  assert.deepEqual([...flow.head], ['busy'], 'its last piece still waits');
  const beside = await unreadable();
  assert.deepEqual(textsOf(beside.all('button')), ['Try again', 'Your dictations']);
  press(flow, doing('list'));
  assert.equal(hash.value, '');
  await at('');
  flow.answer = away;
  await flow.room(31000);
  assert.equal(flow.head.size, 0, 'both are there again as soon as all of it is sent');
  assert.equal((await unreadable()).all('a').length, 1);
  D.endAll('test');
});

test('what could not be read is asked for again from its message, by its own name, and every way that is offered leads somewhere', async () => {
  const flow = await visiting();
  const ways = () => [flow.one('h1').text, textsOf(flow.all('.screen button')), flow.all('.screen a').map(link => link.attr('href'))];
  const rows = [[SECOND_ID, 'visit'], [OTHER_ID, 'dictation']].map(([id, recorded_as]) => ({ id, recorded_as, state: 'transcribing', template: NO_KIND, addenda: [],
    adds_to: null, times: { started: STARTED } }));
  let [list, read] = [];
  flow.answer = (url, method) => (method !== 'GET' ? undefined : url === '/api/dictations' ? list : url.startsWith('/api/dictation') ? read : undefined);
  const opens = async (id, answer) => {
    [list, read] = [{ status: 200, body: { dictations: rows } }, answer];
    await at('');
    press(flow, doing('open', { id }));
    await at(hash.value);
  };
  const again_ = async (action, answer) => {
    [list, read] = [answer, answer];
    const from = requests.length;
    press(flow, doing(action));
    await settle(20);
    return requests.slice(from).map(({ url }) => url.split('/').pop());
  };
  for (const [id, title, recorded_as] of [[SECOND_ID, 'Visit', 'visit'], [OTHER_ID, 'Dictation', 'dictation']]) {
    for (const answer of ['offline', NO_ANSWER, { status: 200, html: true }]) {
      await opens(id, answer);
      assert.deepEqual([ways(), flow.said('messageError')], [[title, ['Try again', 'Your dictations'], ['/']], '']);
      for (const _ of ['once more', 'and again']) {
        assert.deepEqual([await again_('open', answer), ways()[0], flow.said('messageError')], [[id], title, 'Tried again just now: still the same.']);
      }
    }
    assert.deepEqual([await again_('open', { status: 429, body: { error: 'x' } }), flow.said('messageError')], [[id], ''], 'something else is not the same');
    assert.deepEqual(await again_('open', { status: 200, body: { id, recorded_as, state: 'transcribing' } }), [id]);
    assert.deepEqual([D.page.screen, hash.value], ['status', `#d/${id}`], 'it is there');
    await opens(id, OUTDATED_409);
    assert.deepEqual(ways(), [title, [], ['/']], 'only a page loaded anew can read it, or the list');
    await opens(id, { status: 404, body: { error: 'x' } });
    assert.deepEqual(ways(), [`${title} removed`, ['Your dictations'], ['/']]);
    press(flow, doing('list'));
    assert.equal(hash.value, '');
  }
  // another one of the same title, by the browser's Back or a link: that one was not tried before
  await opens(OTHER_ID, 'offline');
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual([ways()[0], flow.said('messageError')], ['Dictation', '']);
  assert.deepEqual([await again_('open', 'offline'), flow.said('messageError')], [[DICTATION_ID], 'Tried again just now: still the same.']);
  // an addendum to be begun
  await opens(OTHER_ID, 'offline');
  await at(`#add/${OTHER_ID}`);
  assert.deepEqual(await again_('add', { status: 200, body: signedPage(OTHER_ID, COLONOSCOPY) }), [OTHER_ID]);
  assert.deepEqual([D.page.screen, hash.value], ['dictate', `#add/${OTHER_ID}`]);
  // the list, after a dictation that could not be read for the same reason: it was not tried before
  await opens(OTHER_ID, 'offline');
  list = 'offline';
  press(flow, doing('list'));
  await at(hash.value);
  assert.deepEqual([ways()[0], flow.said('messageError')], ['Your dictations', '']);
  // the list itself
  await at('#new');
  await at('');
  assert.deepEqual([ways(), flow.said('messageError')], [['Your dictations', ['Try again'], ['/']], '']);
  assert.deepEqual([await again_('list', 'offline'), flow.said('messageError')], [['dictations'], 'Tried again just now: still the same.']);
  assert.deepEqual([await again_('list', { status: 200, body: { dictations: rows } }), flow.all('.row').length], [['dictations'], 2]);
  // the screens of settings
  for (const [screen, title, body] of [['passkeys', 'Your passkeys', { passkeys: [], asked: '' }],
    ['practice', 'Practice details', { letterhead: LETTERHEAD, may_change: true, ...DETAILS }]]) {
    for (const [answer, offered] of [['offline', ['Try again', 'Your dictations']], [NO_ANSWER, ['Try again', 'Your dictations']], [OUTDATED_409, []]]) {
      [list, read] = [{ status: 200, body: { dictations: rows } }, answer];
      await at('');
      press(flow, doing(screen));
      await at(hash.value);
      assert.deepEqual([hash.value, ...ways()], [`#${screen}`, title, offered, ['/']]);
    }
    [list, read] = ['offline', 'offline'];
    await at('');
    await at(`#${screen}`);
    assert.equal(flow.said('messageError'), '', 'it was the list that could not be read a moment ago');
    await again_(screen, 'offline');
    assert.equal(flow.said('messageError'), 'Tried again just now: still the same.');
    assert.deepEqual(await again_(screen, { status: 200, body }), [`dictation-${screen === 'practice' ? 'practice-details' : screen}`]);
    assert.deepEqual([D.page.screen, flow.one('h1').text], [screen, title], 'it is there');
  }
  // where Dictation is switched off there is no list
  await opens(SECOND_ID, { status: 404, html: true });
  assert.deepEqual(ways(), ['Dictation Studio', [], ['/']]);
  D.endAll('test');
  // from an outgrown page the list leads back to a visit that is still being sent from it
  const sending = await visiting();
  let outgrown = false;
  sending.answer = (url, method) => (url.endsWith('/segments') ? NO_ANSWER : method !== 'GET' ? undefined : outgrown ? OUTDATED_409
    : url === '/api/dictations' ? { status: 200, body: { dictations: rows } } : undefined);
  await sending.start();
  await sending.room(5000);
  await sending.press('visit-pause');
  await at('');
  await sending.press('visit-leave');
  await at(hash.value);
  outgrown = true;
  press(sending, doing('open', { id: OTHER_ID }));
  await at(hash.value);
  assert.deepEqual(textsOf(sending.all('.screen button')), ['Your dictations']);
  press(sending, doing('list'));
  await at(hash.value);
  assert.deepEqual(textsOf(sending.all('.screen button')), ['Back to the visit']);
  D.endAll('test');
});

test('a visit this page still holds is drawn as the page knows it where it cannot be read now, or CPT Studio was updated', async () => {
  const answers = { 'no connection': 'offline', 'a server at its limit': NO_ANSWER, 'an answer nobody can read': { status: 200, html: true }, 'an update': OUTDATED_409 };
  for (const [name, answer] of Object.entries(answers)) {
    const flow = await visiting();
    await flow.start();
    await flow.room(5000);
    let reads = answer;
    flow.answer = (url, method) => (url.endsWith('/segments') ? NO_ANSWER : method !== 'GET' ? undefined
      : { [SECOND_ID]: { status: 200, body: { id: SECOND_ID, state: 'transcribing' } }, [DICTATION_ID]: reads }[url.split('/').pop()]);
    await at(`#d/${SECOND_ID}`);
    await flow.press('visit-leave');
    await at(hash.value);
    assert.equal(D.page.dictation.id, SECOND_ID, 'a dictation is looked at meanwhile');
    flow.status.textContent = '';
    await at(`#d/${DICTATION_ID}`);
    assert.deepEqual(standsAt(flow), PAUSED_AT('0:06'), name);
    assert.deepEqual([flow.one('.subtitle').text, flow.status.textContent], ['Synthetic <Patient>', 'Paused - not recording'], `${name}: whose it is, and said again`);
    assert.match(flow.lines(), /Not sent yet: 1 minute\. Keep this page open\./, name);
    press(flow, doing('discard'));
    assert.deepEqual([flow.discardDialog.open, flow.discardText.textContent], [true, D.VISIT_DISCARD_TEXT], `${name}: its buttons work`);
    click({ action: 'discard-cancel' });
    await flow.press('visit-resume');
    await flow.room(3000);
    assert.equal(flow.sign(), 'Recording', name);
    await flow.press('visit-pause');
    flow.answer = (url, method) => (method === 'GET' && url.endsWith(DICTATION_ID) ? reads : undefined);
    await flow.room(31000);
    assert.equal(D.visitBusy(), false);
    const drawn = flow.screen.main.innerHTML;
    await D.openDictation(DICTATION_ID, { poll: true });
    if (name !== 'an update') assert.equal(flow.screen.main.innerHTML, drawn, `${name}: what stands there stays`);
    await at('');
    await at(`#d/${DICTATION_ID}`);
    if (name === 'an update') assert.match(flow.one('p').text, /was updated\. Reload this page/, 'nothing waits here any more: it may say so');
    else assert.deepEqual(standsAt(flow), PAUSED_AT('0:10'), name);
    reads = undefined;
    await at('');
    await at(`#d/${DICTATION_ID}`);
    if (name !== 'an update') assert.match(flow.one('.subtitle').text, /14 Jan 2027/, `${name}: as the server has it`);
    flow.whole();
    D.endAll('test');
  }
});

test('the read of a visit this page knows is given up after a minute, and it stands as known here; not before, for another computer may have gone on with it', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  await flow.press('visit-pause');
  await at('');
  const reads = [];
  const { fetch } = D.env;
  D.env.fetch = (url, init) => {
    reads.push([url.split('/').at(-1), 'signal' in init]);
    return fetch(url, init);
  };
  flow.answer = (url, method) => (method !== 'GET' ? undefined
    : { [SECOND_ID]: { status: 200, body: { id: SECOND_ID, state: 'transcribing' } }, [DICTATION_ID]: { hold: true } }[url.split('/').at(-1)]);
  await at(`#d/${SECOND_ID}`);
  hash.value = `#d/${DICTATION_ID}`;
  const going = D.route();
  await flow.room(59000, { step: 500 });
  assert.equal(flow.sign(), null);
  await flow.room(2000);
  await going;
  assert.deepEqual(standsAt(flow), PAUSED_AT('0:06'));
  assert.deepEqual(reads.filter(([id]) => id.length === 36), [[SECOND_ID, false], [DICTATION_ID, true]], 'a dictation\'s is waited for as ever');
  D.endAll('test');
});

test('the read after a Finish is given up after a minute too: the page says so, and no longer that something is being sent', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  await flow.press('visit-pause');
  flow.answer = (url, method) => (method === 'GET' && url.endsWith(DICTATION_ID) ? { hold: true } : undefined);
  await flow.press('visit-finish');
  await flow.room(58000);
  assert.deepEqual([flow.state, D.page.visits.size], ['transcribing', 0]);
  assert.match(flow.sign(), /^Sending /);
  await flow.room(4000);
  assert.deepEqual([flow.one('h1').text, flow.one('.screen p').text, doc.title], ['Visit', 'The server could not be reached. Check the connection and try again.',
    'QuillMD Dictation Studio']);
  D.endAll('test');
});

test('what another tab says of a visit takes nothing of the sound that waits for it here', async () => {
  const flow = await visiting();
  await flow.start();
  flow.offline = true;
  await flow.room(40000);
  const told = async records => {
    flow[D.VISIT_CHANNEL].onmessage({ data: { id: DICTATION_ID, records } });
    await settle(20);
  };
  for (const records of [true, false]) {
    await told(records);
    assert.deepEqual([standsAt(flow), flow.one('#visitWhy').text], [PAUSED_AT('0:40'), D.OTHER_TAB_TEXT]);
  }
  await at('');
  await flow.press('visit-leave');
  await at(hash.value);
  for (const records of [true, false]) await told(records);
  assert.equal(D.page.visits.get(DICTATION_ID).holds, true);
  flow.offline = false;
  await flow.room(31000);
  flow.whole();
  D.endAll('test');
});

test('a visit finished at another computer while its last minute waits here: that minute is told as lost, never let go of in silence', async () => {
  const flow = await visiting();
  await flow.start();
  flow.answer = url => (url.endsWith('/segments') ? NO_ANSWER : undefined);
  await flow.room(5000);
  await at('');
  await flow.press('visit-leave');
  await at(hash.value);
  flow.state = 'transcribing';
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual([D.page.screen, D.page.visits.get(DICTATION_ID).holds], ['status', true]);
  flow.answer = () => undefined;
  await flow.room(31000);
  assert.deepEqual([flow.said('statusError'), D.page.visits.size], [`${D.WENT_ON.get(CONTRACT.sentences.dictation_finished)} ${D.VISIT_LOST_TEXT}`, 0]);
  doc.title = 'Not recording - QuillMD Dictation Studio';  // as after another visit that ended under this page
  D.page.tonesEnd = 1;
  await flow.room(4000);
  assert.equal(doc.title, 'Not recording - QuillMD Dictation Studio', 'a read by itself takes nothing from the title');
  D.endAll('test');
});

test('while the sound of a visit waits here, nothing the page says asks for a reload; once it is sent, it may again', async () => {
  const asks = Object.values(CONTRACT.sentences).filter(words => /reload/i.test(words));
  assert.ok(asks.length > 10);
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  await at('');
  flow.answer = url => (url.endsWith('/segments') ? NO_ANSWER : undefined);
  await flow.press('visit-leave');
  const says = async words => {
    flow.answer = (url, method) => (url.endsWith('/segments') ? NO_ANSWER : url === '/api/dictations' ? { status: 400, body: { error: words } } : undefined);
    await at('');  // the list refused: a message in its place
    const list = flow.one('p').text;
    await at('#visit');  // and the start of the next visit: a line of its own
    flow.tick();
    await flow.press('visit-start');
    return [list, flow.said()];
  };
  const list = why => `${D.LIST_AWAY_TEXT} ${why} ${D.VISIT_HERE_TEXT}`;
  for (const words of asks) {
    const [first] = words.split('Reload');
    assert.ok(first, words);
    assert.deepEqual(await says(words), [list(first.trim()), `Nothing is recorded. ${first}${D.NO_RELOAD_TEXT}`]);
    flow.answer = url => (url.endsWith('/segments') ? NO_ANSWER : url.endsWith(SECOND_ID) ? { status: 400, body: { error: words } } : undefined);
    await at(`#d/${SECOND_ID}`);  // another dictation that cannot be opened: a message in its place
    assert.equal(flow.one('p').text, first + D.NO_RELOAD_TEXT);
  }
  const stay = 'This did not work. Do not leave or reload this page.';
  assert.deepEqual(await says(stay), [list(stay), `Nothing is recorded. ${stay}`]);
  // a loss told of a screen left behind, aloud too
  await at('#new');
  const loss = `${CONTRACT.sentences.segment_conflict} Of another dictation.`;
  D.tellLoss(loss);
  assert.equal(flow.status.textContent, loss.replace('Reload the page.', D.NO_RELOAD_TEXT));
  D.page.visits.get(DICTATION_ID).end('test');
  for (const words of asks) assert.deepEqual(await says(words), [words, `Nothing is recorded. ${words}`]);
  D.endAll('test');
});

test('signed out with sound waiting: a new password asked for changes nothing of it, and once it is chosen all of it goes', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(20000);
  flow.capAt = clock.wall;
  await D.sendActivity();
  await flow.room(1000);
  flow.signIn();
  flow.answer = () => ({ status: 403, body: { error: 'password_change_required' } });
  await flow.room(31000);
  onlySays(flow, `Not recording. ${again('minute is')}`);
  assert.equal(D.page.visits.size, 1);
  flow.answer = () => undefined;
  await flow.room(16000);
  assert.equal(flow.sign(), 'Paused - not recording');
  flow.whole();
  D.endAll('test');
});

test('nobody signs in again: after twelve hours the sound is wiped, and the page says so', async () => {
  const flow = await visiting();
  await flow.start();
  const buffers = everyBuffer(flow);
  await flow.room(20000);
  flow.over = true;
  await D.sendActivity();
  await flow.room(1000);
  await slept(flow, 12 * 3600000 - 20000);
  onlySays(flow, `Not recording. ${again('minute is')}`);
  assert.ok(buffers().some(each => !allZero(each)));
  await flow.room(31000);
  assert.ok(buffers().length > 1 && buffers().every(allZero));
  saysLost(flow, 1);
  const from = requests.length;
  await flow.room(60000);
  assert.equal(requests.length, from);
  saysLost(flow, 1, 'a minute later');
});

test('a visit refused for good is not stuck: left, and opened again, it stands as the server has it and goes on from there', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(20000);
  // another device went on with it: its pieces have the numbers of this page's next ones
  for (const index of [2, 3, 4]) flow.pieces.push({ index, key: `${index} of another device`, digest: '', size: 320000, gap: index === 2 ? 'paused:9' : '', take: index === 2, release: '' });
  flow.size += 3 * 320000;
  await flow.room(11000);
  assert.deepEqual([flow.sign(), flow.one('#visitWhy').text], ['NOT RECORDING', D.WENT_ON.get(CONTRACT.sentences.segment_conflict)]);
  await D.openDictation(DICTATION_ID);
  assert.deepEqual([flow.sign(), D.page.visits.get(DICTATION_ID).holds], ['NOT RECORDING', true], 'read again, it lets go of nothing by itself');
  await at('');
  assert.ok(flow.one('.notice').text.startsWith(D.LEAVE_LOST_TEXT), 'said before it is let go of');
  await flow.press('visit-leave');
  await at(hash.value);
  assert.equal(flow.one('h1').text, 'Your dictations');
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual(standsAt(flow), PAUSED_AT('0:45'));
  await flow.press('visit-resume');
  await flow.room(3000);
  assert.equal(flow.sign(), 'Recording');
  await flow.press('visit-pause');
  await flow.room(1000);
  await flow.press('visit-finish');
  assert.deepEqual([flow.pieces.map(({ index }) => index), flow.state, D.page.screen, flow.problems], [[1, 2, 3, 4, 5], 'transcribing', 'status', []]);
  D.endAll('test');
});

test('a Finish whose answer never comes is given up after a minute, and asked again', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.press('visit-pause');
  let hold = true;
  flow.answer = url => (url.endsWith('/finish') && hold ? { hold } : undefined);
  await flow.press('visit-finish');
  await flow.room(59000);
  assert.equal(flow.calls('/finish').length, 1);
  hold = false;
  await flow.room(4000);
  assert.deepEqual([flow.calls('/finish').length, flow.state, D.page.screen], [2, 'transcribing', 'status']);
  D.endAll('test');
});

test('a visit left once asks again before it is left the next time', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.room(5000);
  flow.answer = url => (url.endsWith('/segments') ? NO_ANSWER : undefined);
  await at('');
  await flow.press('visit-leave');
  await at(hash.value);
  await at(`#d/${DICTATION_ID}`);
  assert.equal(flow.one('.notice'), null, 'the question of before is answered');
  await flow.press('visit-resume');
  await flow.room(3000);
  await at('');
  assert.deepEqual([flow.sign(), hash.value, textsOf(flow.all('.notice button'))], ['Recording', `#d/${DICTATION_ID}`, ['Stay here', 'Leave']]);
  assert.ok(flow.one('.notice').text.startsWith(D.LEAVE_RUNNING_TEXT));
  D.endAll('test');
});

test('the question before a visit is left goes away once nothing of it waits, or it is discarded, and the page stays where it is', async () => {
  for (const act of ['sent', 'discarded']) {
    const flow = await visiting();
    await flow.start();
    await flow.room(5000);
    flow.answer = url => (/\/(?:segments|discard)$/.test(url) ? NO_ANSWER : undefined);
    await flow.press('visit-pause');
    await at('');
    assert.equal(flow.one('.notice p').text, 'Not all of this visit is sent yet. It goes on being sent only while this page stays open.');
    if (act === 'discarded') {
      press(flow, doing('discard'));
      click({ action: 'discard-go' });
      await settle(20);
    } else {
      flow.answer = () => undefined;
      await flow.room(31000);
    }
    assert.deepEqual([flow.one('.notice'), D.page.screen, hash.value, flow.sign()], [null, 'visit', `#d/${DICTATION_ID}`,
      act === 'sent' ? 'Paused - not recording' : 'This visit is being discarded.'], act);
    await at('');
    assert.equal(D.page.screen, 'list', `${act}: left without a question`);
    D.endAll('test');
  }
});

test('a start answered without the visit\'s number has not begun: said, and pressed again it is another visit', async () => {
  for (const id of [undefined, '', 'a number of another kind', 'a page in place of an answer']) {
    const flow = await atStart();
    flow.answer = (url, method) => (url === '/api/dictations' && method === 'POST' ? { status: 201, body: { id, state: 'recording' }, html: / page /.test(id) } : undefined);
    await flow.press('visit-start');
    assert.match(flow.said(), /this page cannot read/, String(id));
    assert.deepEqual([D.page.visits.size, hash.value, flow.locks.length], [0, '#visit', 0], `${id}: nothing records`);
    assert.ok(media.tracks.every(({ readyState }) => readyState === 'ended'));
    flow.answer = () => undefined;
    flow.tick();
    await flow.press('visit-start');
    await flow.room(1000);
    const [first, repeated, second] = posted().map(({ client_key }) => client_key);
    assert.deepEqual([flow.sign(), repeated, second === first], ['Recording', first, false], 'the first was asked for again to let go of it');
    D.endAll('test');
  }
});

test('another tab went on with it and stored nothing: this one says so for as long, and stands as before after it', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.press('visit-pause');
  const tab = await secondTab(flow, `#d/${DICTATION_ID}`);
  media.holdNext = 1;
  await tab.press('visit-resume');
  assert.deepEqual([tab.sign(), standsAt(flow)], ['Not recording yet', PAUSED_AT('0:01')], 'nothing has told the first yet');
  await at('');
  hash.value = `#d/${DICTATION_ID}`;
  const opening = D.route();  // the copy this page has is no proof
  await flow.room(200);
  await opening;
  assert.deepEqual(standsAt(flow), ELSEWHERE);
  await tab.press('visit-pause');
  await flow.room(2000);
  assert.deepEqual([standsAt(flow), standsAt(tab)], [PAUSED_AT('0:01'), PAUSED_AT('0:01')]);
  media.waiting.shift()();
  await flow.press('visit-resume');
  await flow.room(3000);
  assert.deepEqual([flow.sign(), standsAt(tab)], ['Recording', ELSEWHERE], 'a tab that has only shown it hears of it too');
  bothGone(tab);
});

test('what the browser says of another tab too late changes nothing on the screen the doctor is on by then', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.press('visit-pause');
  await flow.room(2000);
  await at('');
  const { request } = flow.browser;
  const asked = [];
  flow.browser.request = (name, ...rest) => (rest[0]?.ifAvailable ? new Promise(answer => asked.push(() => answer(request(name, ...rest)))) : request(name, ...rest));
  const answered = async () => {
    assert.equal(asked.length, 1, 'one question at a time');
    asked.shift()();
    await settle(20);
  };
  const onTheList = why => assert.deepEqual([flow.one('h1').text, D.page.visit, media.asks.length], ['Your dictations', null, 1], why);
  hash.value = `#d/${DICTATION_ID}`;
  const opening = D.route();
  await settle(20);
  await at('');
  await answered();
  await opening;
  onTheList('opened, and left again');

  hash.value = `#d/${DICTATION_ID}`;
  const again_ = D.route();
  await settle(20);
  await answered();
  await answered();  // read once more, and asked for once more
  await again_;
  assert.deepEqual(standsAt(flow), PAUSED_AT('0:01'));
  await flow.press('visit-resume');
  await at('');
  await answered();
  onTheList('Resume, and left');
  assert.equal(D.page.visits.get(DICTATION_ID).state, 'paused');

  let gone;
  flow.browser.request(`${D.VISIT_CHANNEL}:${DICTATION_ID}`, () => new Promise(resolve => { gone = resolve; }));  // another tab's
  hash.value = `#d/${DICTATION_ID}`;
  const third = D.route();
  await settle(20);
  await answered();
  await flow.room(100);
  await answered();
  await third;
  assert.deepEqual(standsAt(flow), ELSEWHERE);
  await flow.room(5000);  // asked again by the second, and not answered
  await at('');
  gone();
  await settle(20);
  await answered();
  onTheList('looked for by itself, and left');
  assert.equal(asked.length, 0, 'and nothing more is asked for it');
  D.endAll('test');
});

test('once the other tab is done with it, it is asked for once at a time, however slow the server is', async () => {
  const flow = await visiting({ stored: { pieces: [{ index: 1, key: 'k', digest: '', size: 320000, gap: '', take: true, release: '' }], size: 320000 } });
  let gone;
  flow.browser.request(`${D.VISIT_CHANNEL}:${DICTATION_ID}`, () => new Promise(resolve => { gone = resolve; }));
  hash.value = `#d/${DICTATION_ID}`;
  const opening = D.route();
  await flow.room(200);
  await opening;
  assert.deepEqual(standsAt(flow), ELSEWHERE);
  flow.answer = (url, method) => (method === 'GET' ? { hold: true } : undefined);
  gone();
  const from = requests.length;
  await flow.room(6000);
  assert.equal(requests.slice(from).filter(({ method }) => method === 'GET').length, 1);
  flow.answer = () => undefined;
  heldOut(url => url.endsWith(DICTATION_ID)).release('offline');
  await flow.room(2000);
  assert.deepEqual(standsAt(flow), PAUSED_AT('0:10'), 'and asked again where no answer came');
  D.endAll('test');
});

test('this page\'s own hold on a visit, let go of only just now, is no other tab\'s', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.press('visit-pause');
  await flow.room(2000);
  await at('');
  const { request } = flow.browser;
  let first = true;
  flow.browser.request = (name, ...rest) => {
    if (!first || !rest[0]?.ifAvailable) return request(name, ...rest);
    first = false;
    return Promise.resolve(rest.pop()(null));
  };
  hash.value = `#d/${DICTATION_ID}`;
  const opening = D.route();
  await flow.room(200);
  await opening;
  assert.deepEqual([first, standsAt(flow)], [false, PAUSED_AT('0:01')]);
  D.endAll('test');
});

test('an answer read before the other tab had sent all it held is no way to go on: the visit is read once more', async () => {
  const flow = await visiting();
  await flow.start();
  flow.answer = url => (url.endsWith('/segments') ? NO_ANSWER : undefined);
  await flow.room(20000);
  await flow.press('visit-pause');
  const read = () => flow.serve(`/api/dictations/${DICTATION_ID}`, { method: 'GET' });
  const holdsTheRead = () => {
    let reads = 0;
    const { answer } = flow;
    flow.answer = (url, method) => (method === 'GET' && url.endsWith(DICTATION_ID) && !reads++ ? { hold: true } : answer(url, method));
    return heldAnswer => heldOut(url => url.endsWith(DICTATION_ID)).release(heldAnswer);
  };
  const before = read();
  let release = holdsTheRead();
  const tab = await secondTab(flow, `#d/${DICTATION_ID}`);
  flow.answer = () => undefined;
  await flow.room(31000);
  assert.deepEqual([[...flow.browser.ends.keys()], before.body.segments, flow.pieces.length], [[], [], 2], 'sent, and let go of');
  release(before);
  await flow.room(200);
  assert.deepEqual(standsAt(tab), PAUSED_AT('0:21'));

  // the copy the first tab has, where it heard nothing of the other
  await at('');
  const { onmessage } = D.page.visitTabs;
  D.page.visitTabs.onmessage = () => {};
  const older = read();
  await tab.press('visit-resume');
  await flow.room(5000);
  await tab.press('visit-pause');
  await flow.room(2000);
  D.page.visitTabs.onmessage = onmessage;
  release = holdsTheRead();
  hash.value = `#d/${DICTATION_ID}`;
  const opening = D.route();
  await settle(20);
  release(older);
  await flow.room(200);
  await opening;
  assert.deepEqual([standsAt(flow), standsAt(tab)], [PAUSED_AT('0:28'), PAUSED_AT('0:28')]);
  await flow.press('visit-resume');
  await flow.room(5000);
  await flow.press('visit-pause');
  await flow.press('visit-finish');
  await flow.room(1000);
  assert.equal(flow.state, 'transcribing');
  flow.whole();
  bothGone(tab);
});

test('a page put away while it waits for the sign-in keeps nothing', async () => {
  const flow = await visiting();
  await flow.start();
  const buffers = everyBuffer(flow);
  await flow.room(20000);
  flow.over = true;
  await D.sendActivity();
  await flow.room(1000);
  onlySays(flow, `Not recording. ${again('minute is')}`);
  listeners.findLast(([type]) => type === 'pagehide')[1]({ persisted: true });
  assert.ok(buffers().every(allZero));
  await flow.room(16000);
  assert.equal(assigned.length, 1, 'shown again, it goes to the sign-in');
  D.idle.kept = false;
});

// --- a visit: after its Finish ----------------------------------------------------------------------------------------------
// What the server answers for a finished visit (held to its contract file below): a conversation of five lines, in three
// voices and one the machine could not tell, over three seconds of sound in three pieces.
const TALK = 'd'.repeat(64);
const talkLine = (label, voice, words, start = null, end = null) => ({ label, text: words, voice, start_ms: start, end_ms: end });
const talkBreak = (after, why, seconds, at_ms = 0) => ({ after, why, seconds, at_ms });
const TALKED = { id: DICTATION_ID, machine_sha256: TALK, breaks: [], lines: [talkLine('S1', 1, 'What brings you in?', 0, 200),
  talkLine('S2', 2, 'My stomach burns at night.', 700, 1600), talkLine('S3', 3, 'He takes ibuprofen every day.', 1650, 1900),
  talkLine('S4', null, 'Since the summer.'), talkLine('S5', 1, 'Stop it, and take omeprazole.', 2700, 3000)] };
const talked = (more = {}) => ({ status: 200, body: { ...structuredClone(TALKED), ...more } });
const OFFICE = { id: 'gi.office_visit', version: 1, name: 'Office visit' };
// the latest step of a visit and how it stands
const stepOf = (kind, state) => ({ processing: { job: { kind, state }, speech_run: null, note_run: null, waits: false, responding: true } });
const OFFICE_VISIT = { id: 'gi.office_visit', name: 'Office visit', kind: 'visit', coded: true, auto: true, sure: true };
const PIECE_SIZES = [40000, 32000, 24000];
// the sound: each sample says its place in the recording, so what was played is told from its buffer alone
const SOUND = Int16Array.from({ length: 48000 }, (_, place) => place - 24000);
const pieceOf = part => {
  const start = PIECE_SIZES.slice(0, part).reduce((sum, size) => sum + size / 2, 0);
  return new Uint8Array(SOUND.slice(start, start + PIECE_SIZES[part] / 2).buffer);
};

function finishedVisit(review = {}, more = {}) {
  const detail = signable({ type: OFFICE_VISIT, clinician: 'Clinician', adds_to: null, not_said: ['Allergies'], voices: { V1: 'doctor', V2: 'patient', V3: '' },
    check: { state: 'done', compared: false, typed: false, findings: [] },
    note: { title: 'Office Visit', sections: [
      sectionOf('T1', 'History', 'text', { lines: [lineOf('N1', 'Epigastric burning at night.', ['S2']),
        lineOf('N2', 'He takes ibuprofen daily since the summer.', ['S2', 'S3', 'S4'], { para: true }), lineOf('N3', 'No weight loss.', []),
        lineOf('N4', 'Seen with his son.', [], { by: 'doctor' })] }),
      sectionOf('T2', 'Medicines', 'table', { columns: ['Medicine', 'Change'], rows: [rowOf('N5', ['Ibuprofen', 'Stopped'], ['S3', 'S5'])] }),
      sectionOf('T3', 'Plan', 'list', { lines: [lineOf('N6', 'Start omeprazole.', ['S5', 'DOCTOR']), lineOf('N7', 'Review in eight weeks.', ['DOCTOR'])] })] },
    ...review });
  const typed = { patient: 'ZZPATIENTZZ Synthetic', date_of_birth: '', date_of_service: '', place_of_service: '', insurance: 'unknown',
    referring_clinician: '' };
  return Object.assign(detail, { recorded_as: 'visit', agreed: '14 Jan 2027, 9:00 PM PST', template: OFFICE,
    typed_as_started: typed, held: false, print_name: { set: true, name: 'Dr Synthetic Signer', printable: true }, document: null,
    segments: PIECE_SIZES.map((size, at) => ({ index: at + 1, size })), audio: { parts: 3, bytes: 96000, ms: 3000 },
    transcript: { machine: null, doctor: null, machine_sha256: TALK, breaks: [] },
    ...stepOf('check_note', 'succeeded') }, more);
}
const SIGNED = { signed: 'Signed 14 Jan 2027, 9:30 PM PST', deletion: 'The recording is deleted on 13 Feb 2027' };
const NO_TALK = { machine: null, doctor: null, machine_sha256: null, breaks: [] };
const NO_KIND = { id: '', version: 0, name: '' };
// a visit at another place of its way than the review; `job`: the step under way, or the last one
const visitAt = (state, job, more = {}) => finishedVisit({}, { state, review: null, ...stepOf(job, 'running'), ...more });

// Each place where `value` departs from a shape of the contract file: a type's name, with '?' where it may be null, {ref}, {enum},
// {items}, {map}, or {keys} and what is optional among them.
function misfits(value, node, where = '') {
  if (node.ref) return value === null && node.nullable ? [] : misfits(value, CONTRACT.types[node.ref], where);
  if (value === null) return node.nullable || /\?$|^any$/.test(node) ? [] : [`${where} is null`];
  if (typeof node === 'string') {
    const name = node.replace('?', '');
    return name === 'any' || (name === 'integer' ? Number.isInteger(value) : typeof value === name) ? [] : [`${where} is no ${name}`];
  }
  if (node.enum) return node.enum.includes(value) ? [] : [`${where} is ${value}`];
  if (node.items) return value.flatMap((each, at) => misfits(each, node.items, `${where}[${at}]`));
  if (node.map) return Object.entries(value).flatMap(([key, each]) => misfits(each, node.map, `${where}.${key}`));
  const known = { ...node.optional, ...node.keys };
  return [...Object.keys(node.keys).filter(key => !Object.hasOwn(value, key)).map(key => `${where}.${key} is missing`),
    ...Object.entries(value).flatMap(([key, each]) =>
      (known[key] ? misfits(each, known[key], `${where}.${key}`) : [`${where}.${key} is not in the contract`]))];
}

// The sound engine as a visit's player uses it: a buffer it makes itself, and of each start the places of the recording that were
// played, read from the buffer at that moment.
class SampleContext extends FakeContext {
  constructor() { super(); Object.assign(this, { buffers: [], heard: [], stops: 0 }); }
  createBuffer(channels, length, rate) {
    this.buffers.push(new FakeBuffer(new Float32Array(length)));
    return Object.assign(this.buffers.at(-1), { numberOfChannels: channels, rate });
  }
  createBufferSource() {
    const context = this;
    return { buffer: null, connect(to) { this.to = to; }, stop() { context.stops += 1; }, start() {
      const places = Array.from(this.buffer.data, sample => Math.round(sample * 32768) + 24000);
      assert.ok(this.to === context.destination && places.every((place, at) => place === places[0] + at), 'every sample in its place, to the speaker');
      context.heard.push([places[0], places.at(-1) + 1, this.buffer.numberOfChannels, this.buffer.rate]);
    } };
  }
}

// A page that stays: each node of the small DOM keeps one face for as long as it stands, so what the page fills in its place, puts
// beside #main, gives the focus to or takes away is met as in a browser. It starts as the page's own template.
const { El, selectorSteps, matchSteps } = require('./mini_dom.cjs');
const PAGE_HTML = fs.readFileSync(path.join(ROOT, 'dictation', 'templates', 'dictation', 'page.html'), 'utf8');
const shownIn = el => el.children.filter(each => each instanceof El && !Object.hasOwn(each.attrs, 'hidden')).flatMap(each => [each, ...shownIn(each)]);
class Face {
  constructor(el, page) { Object.assign(this, { el, page, scrollTop: 0, filled: 0 }); }
  get id() { return this.el.attrs.id || ''; }
  set id(value) { this.el.attrs.id = value; }
  set className(value) { this.el.attrs.class = value; }
  get tagName() { return this.el.tag.toUpperCase(); }
  get type() { return this.el.attrs.type || ''; }
  get dataset() { return dataOf(this.el); }
  get classList() {
    const names = (this.el.attrs.class || '').split(/\s+/).filter(Boolean);
    const keep = list => { this.el.attrs.class = list.join(' '); };
    return { add: name => keep([...names, name]), toggle: (name, on) => keep([...names.filter(each => each !== name), ...(on ? [name] : [])]) };
  }
  get textContent() { return this.el.text; }
  set textContent(words) {
    this.el.children = [String(words)];
    this.filled += 1;
  }
  set innerHTML(html) {
    this.el.children = dom(String(html)).children;
    for (const child of this.el.children) if (child instanceof El) child.parent = this.el;
    this.filled += 1;
  }
  get value() {
    const chosen = this.el.tag === 'select' && (this.el.one('option[selected]') || this.el.one('option'));
    return this.el.attrs.value ?? (chosen ? chosen.attrs.value : this.el.tag === 'textarea' ? this.el.text : '');
  }
  set value(words) { this.el.attrs.value = String(words); }
  get isConnected() {
    for (let { el } = this; el !== this.page.root; el = el.parent) if (!el.parent?.children.includes(el)) return false;
    return true;
  }
  // as a browser: only what can take the focus, stands on the page and is not hidden
  focus() {
    let can = this.isConnected && (Object.hasOwn(this.el.attrs, 'tabindex')
      || (['button', 'a', 'input', 'textarea', 'select'].includes(this.el.tag) && !this.disabled));
    for (let { el } = this; el; el = el.parent) can &&= !Object.hasOwn(el.attrs, 'hidden');
    if (!can) return;
    this.page.active = this;
    this.page.focused.push([this.id, this.el.attrs.class || '']);
  }
  contains(face) { for (let el = face?.el; el; el = el.parent) if (el === this.el) return true; return false; }
  closest(selector) {
    for (let { el } = this; el.parent; el = el.parent) if (matchSteps(el, selectorSteps(selector))) return this.page.face(el);
    return null;
  }
  setAttribute(name, value) { this.el.attrs[name] = String(value); }
  after(face) {
    const { parent } = this.el;
    parent.children.splice(parent.children.indexOf(this.el) + 1, 0, face.el);
    face.el.parent = parent;
  }
  remove() { this.el.parent.children = this.el.parent.children.filter(each => each !== this.el); }
  // its place in the window: each element that is shown takes ten pixels, one below the other, less what was scrolled
  getBoundingClientRect() {
    const at = shownIn(this.page.root).indexOf(this.el);
    const [top, bottom] = at < 0 ? [0, 0] : [at, at + 1 + shownIn(this.el).length].map(place => place * 10 - this.page.scrolled);
    return { top, bottom };
  }
  showModal() { this.open = true; }
  close() { this.open = false; }
  addEventListener() {}
}
for (const [name, attribute] of [['hidden', 'hidden'], ['disabled', 'disabled'], ['readOnly', 'readonly'], ['open', 'open'], ['checked', 'checked']]) {
  Object.defineProperty(Face.prototype, name, { get() { return Object.hasOwn(this.el.attrs, attribute); },
    set(on) { if (on) this.el.attrs[attribute] = ''; else delete this.el.attrs[attribute]; } });
}

// A finished visit on the page and its server behind it: a read answers `page.detail` as it now is, the conversation
// `page.words()`, a piece of the sound `page.sound(part)`, an act `page.answer(url, body)`.
async function afterFinish(t, detail = finishedVisit()) {
  reset();
  Object.assign(D.page, { conversation: null, tab: '' });
  const { height, scrollBy } = D.env;
  Object.assign(D.env, { AudioContext: () => SampleContext, height: () => 800, scrollBy: (x, y) => { page.scrolled += y; } });
  const faces = new Map();
  const page = { root: dom(PAGE_HTML), active: null, focused: [], scrolled: 0, detail, given: [], answer: () => ({ status: 200, body: {} }),
    words: () => talked(), sound: part => ({ status: 200, bytes: pieceOf(part) }) };
  page.face = el => {
    if (el && !faces.has(el)) faces.set(el, new Face(el, page));
    return el ? faces.get(el) : null;
  };
  page.all = selector => selector.split(',').flatMap(part => page.root.all(part));  // one it cannot read throws: never an empty answer
  page.one = selector => page.all(selector)[0] || null;
  page.at = selector => page.face(page.one(selector));
  page.press = selector => {
    const face = page.at(selector);
    assert.ok(face && !face.disabled, `drawn, and on: ${selector}`);
    face.focus();
    D.onClick({ detail: 1, target: face });
  };
  page.act = async selector => { page.press(selector); await settle(20); };
  // the lines of the conversation shown under the line `id` of the note, or in the finding `id`, or what else `what` is of their
  // place; null where none stands for them
  page.under = (id, what = 'li') => {
    const beside = (page.one(`#line-${id}`) || { parent: { children: [] } }).parent.children.filter(each => each instanceof El);
    const next = beside[beside.indexOf(page.one(`#line-${id}`)) + 1];
    const place = page.one(`#finding-${id} .said`) || (/^(said|row-said)$/.test(next?.attr('class')) ? next : null);
    return place && textsOf(place.all(what));
  };
  page.conversation = () => (page.one('#conversation') ? textsOf(page.all('#conversationLines li')) : null);
  page.told = () => ['#noteError', '#conversationError'].map(box => (page.at(box).hidden ? '' : page.one(box).text));  // why an act failed
  page.asked = what => requests.filter(({ url }) => url.includes(what)).map(({ url }) => url.split(what)[1]);
  page.buttons = (place = '#main') => textsOf(page.all(`${place} button`));
  doc = { hidden: false, cookie: '', title: page.one('title').text, body: page.at('body'), addEventListener() {},
    createElement: tag => page.face(new El(tag, {}, null)), querySelector: page.at,
    querySelectorAll: selector => page.all(selector).map(page.face), get activeElement() { return page.active?.isConnected ? page.active : this.body; } };
  respond = (url, init) => {
    if (url === D.ACTIVITY_URL) return { status: 200, body: { idle_seconds: 900, cap_seconds: 36000, warning_seconds: 120, session: TAG } };
    if (init.method === 'POST') return page.answer(url, JSON.parse(init.body));
    if (url === '/api/dictations') return { status: 200, body: { dictations: page.rows || [], held: false } };
    if (url.endsWith('/words')) return page.words(url);
    if (url.includes('/audio?part=')) {
      const answer = page.sound(Number(url.split('=')[1]));
      if (!answer.bytes) return answer;
      page.given.push(answer.bytes);  // the page's own memory of it: whether it is zeroed can be looked at
      return { ...answer, bytes: { slice: () => answer.bytes } };
    }
    return { status: 200, body: structuredClone(page.detail) };
  };
  t.after(() => {
    D.endAll('test');
    Object.assign(D.env, { AudioContext: () => FakeContext, height, scrollBy });
  });
  await at(`#d/${DICTATION_ID}`);
  return page;
}

test("what these tests answer for a finished visit has the shapes of the server's contract file, and what the page asks its routes", async t => {
  const { answer } = route('detail');
  const details = [finishedVisit(), visitAt('transcribing', 'transcribe', { transcript: NO_TALK, audio: null }), visitAt('failed', 'write_note')];
  for (const detail of details) assert.deepEqual(misfits(detail, answer), []);
  assert.deepEqual(misfits(finishedVisit().review, CONTRACT.types.review), []);
  assert.deepEqual(misfits(TALKED, route('words').answer), []);
  assert.deepEqual(misfits(VISIT, CONTRACT.types.visit_page), []);
  const wrong = { ...TALKED, id: 7, breaks: [{ after: 1, why: 'bored', seconds: 2, place: 3 }] };
  assert.equal(misfits(wrong, route('words').answer).length, 4, 'a wrong type, a word outside its list, a key missing and one too many are found');
  // a walk over the reads and the acts of a finished visit
  const page = await afterFinish(t);
  for (const selector of [doing('show-said'), doing('play-line', { label: 'S2' }), doing('edit', { what: 'line', id: 'N1' })]) await page.act(selector);
  D.page.editing.value = ['Epigastric burning.'];
  await page.act(doing('save-edit'));
  await page.act('#rewrite-again');
  await page.act(doing('write-as'));
  for (const [state, job, more, act] of [['failed', 'write_note', {}, 'try-again'], ['failed', 'transcribe', { transcript: NO_TALK }, 'transcribe-again']]) {
    page.detail = visitAt(state, job, { failure_kind: 'busy', ...more });
    await at(`#d/${DICTATION_ID}`);
    await page.act(doing(act));
  }
  page.detail = visitAt('choosing', 'pick_type', { template: NO_KIND });
  await at(`#d/${DICTATION_ID}`);
  D.onInput({ target: Object.assign(page.at('#newType'), { value: 'gi.egd' }) });
  await page.act(doing('choose-type'));
  assert.deepEqual(sent().map(([name]) => name), ['note', 'write-again', 'write-again', 'transcribe-again', 'choose-type']);
  for (const [name, body] of sent()) assert.deepEqual(bodyProblems(name.replaceAll('-', '_'), body), [], name);
  const routes = CONTRACT.routes.map(each => `${each.method} ${each.path}`);
  for (const { method, url } of requests.filter(request => request.url !== D.ACTIVITY_URL)) {
    assert.ok(routes.includes(`${method} ${url.replace(DICTATION_ID, '<id>').replace(/part=\d+$/, 'part=<n>')}`), url);
  }
});

// the lines of the conversation as they stand under a line of the note
const QUOTED = { S1: 'voice 1 (doctor): What brings you in? Play Show in the conversation',
  S2: 'voice 2 (patient): My stomach burns at night. Play Show in the conversation',
  S3: 'voice 3: He takes ibuprofen every day. Play Show in the conversation', S4: 'Since the summer. Show in the conversation',
  S5: 'voice 1 (doctor): Stop it, and take omeprazole. Play Show in the conversation' };

test('under each line of a visit\'s note stand the lines of the conversation it rests on, with their voices, once the doctor asks for them', async t => {
  const page = await afterFinish(t);
  assert.deepEqual([page.all('.said').length, page.asked('/words').length], [0, 0], 'nothing is read before it is wanted');
  await page.act(doing('show-said'));
  assert.deepEqual(page.under('N1'), [QUOTED.S2]);
  assert.deepEqual(page.under('N2'), [QUOTED.S2, QUOTED.S3, QUOTED.S4],
    'three lines: a voice with its name, one without, and none known, whose time is not known either');
  assert.deepEqual(page.under('N5'), [QUOTED.S3, QUOTED.S5], 'under a row of a table');
  assert.deepEqual(['N6', 'N3', 'N4', 'N7'].map(id => page.under(id)), [[QUOTED.S5], null, null, null], 'and none under what was not said on the visit');
  assert.deepEqual(['N3', 'N4', 'N6'].map(id => page.one(`#line-${id} .tag`).text), ['Not heard in the conversation', 'Typed by you', 'From the change you asked for']);
  assert.equal(page.one('.said q').text, 'My stomach burns at night.', 'the words themselves are marked as a quotation');
  assert.equal(page.one(`.said ${doing('play-line', { label: 'S2' })}`).attr('aria-label'), 'Play: My stomach burns at night.');
  assert.equal(page.at(doing('show-said')).textContent, 'Hide what was said');
  assert.equal(doc.activeElement.dataset.action, 'show-said', 'the focus stays on the button');
  await page.act(doing('show-said'));
  assert.deepEqual([page.all('.said').length, page.asked('/words').length], [0, 1]);
});

test('a line that rests on the tenth line of the conversation shows that one alone, whether the conversation is there or comes later', async t => {
  const page = await afterFinish(t);
  page.words = () => ({ hold: true });
  const [history, , plan] = page.detail.review.note.sections;
  [history.lines[0].from, history.lines[1].from, plan.lines[0].from] = [['S10'], ['S11', 'S12'], ['S1']];
  await at(`#d/${DICTATION_ID}`);
  await page.act(doing('show-said'));
  heldOut(url => url.endsWith('/words')).release(talked({ lines: Array.from({ length: 12 }, (_, at) => talkLine(`S${at + 1}`, null, `The ${at + 1}. sentence`)) }));
  await settle(20);
  const numbers = () => ['N1', 'N2', 'N6'].map(id => page.under(id).map(words => parseInt(words.slice(4), 10)));
  assert.deepEqual(numbers(), [[10], [11, 12], [1]]);
  await page.act(doing('show-said'));
  await page.act(doing('show-said'));  // hidden, and drawn again
  assert.deepEqual(numbers(), [[10], [11, 12], [1]]);
  await page.act(`.said ${doing('in-conversation', { label: 'S10' })}`);
  assert.equal(doc.activeElement.id, 'said-S10');
});

test('under a line that was changed stand also the words it was changed for, and under words of the doctor\'s that they are not their source', async t => {
  const page = await afterFinish(t);
  // the note with these findings of its check, and with these changes of its lines
  const shows = async (findings, changes) => {
    page.detail = finishedVisit({ check: { state: 'done', compared: false, typed: false, findings } });
    const { sections } = page.detail.review.note;
    for (const line of sections.flatMap(({ lines, rows }) => [...lines, ...rows])) Object.assign(line, changes[line.id]);
    assert.deepEqual(misfits(page.detail.review, CONTRACT.types.review), []);
    await at(`#d/${DICTATION_ID}`);
    await page.act(doing('show-said'));
  };
  const stands = id => [page.under(id), page.under(id, 'p')];
  const editing = () => ['li', 'p'].map(what => textsOf(page.all(`.editor .said ${what}`)));
  const alike = async ids => {
    for (const id of ids) {
      const under = stands(id);
      await page.act(doing('edit', { what: 'line', id }));
      assert.deepEqual(editing(), under, `the open editor of ${id} says the same`);
      await page.act(doing('cancel-edit'));
    }
  };
  // as the server gives one that was used: its words alone are left of its correction (tests.test_dictation_visit_note)
  const used = (id, line, said, fix, more) => findingOf(id, 'changed', 'T1', line, 'Is this so?', said, '', fix, { answered: 'used', ...more });
  const daily = 'Epigastric burning every day.';
  const halved = ['Ibuprofen', 'Halved'];
  const findings = [used('F1', 'N1', ['S3', 'S2'], daily), used('F2', 'N3', ['S5'], 'He lost weight.'), used('F3', 'N5', ['S1'], halved),
    used('F4', 'N2', ['S1'], '', { answered: 'kept' }), used('F5', 'N2', ['S1'], 'No.', { do: 'replace', answered: '' }),
    used('F6', '', ['S4'], 'It began in summer.')];
  const doubt = used('F7', 'N2', ['S5', 'S3'], '', { kind: 'unclear', answered: 'edited' });
  const theirs = more => ({ by: 'doctor', ...more });
  await shows(findings, { N1: theirs({ text: daily }), N3: theirs({ text: 'He lost weight.' }), N5: theirs({ cells: halved }),
    N6: theirs({ text: 'It began in summer.', from: ['S4'] }), N7: theirs({ text: 'Review soon.', from: ['S99'] }) });
  assert.deepEqual(stands('N1'), [[QUOTED.S2, QUOTED.S3], []], 'those it rested on and those it was corrected by, each once, in the order of the talk');
  assert.deepEqual(stands('N5'), [[QUOTED.S1, QUOTED.S3, QUOTED.S5], []], 'in a table too');
  assert.deepEqual(stands('N2'), [[QUOTED.S2, QUOTED.S3, QUOTED.S4], []], 'and none of a correction that was not used');
  assert.deepEqual(stands('N6'), [[QUOTED.S4], []], 'a line that a correction put in is AI\'s own');
  assert.deepEqual([stands('N3'), page.all('#line-N3 .tag').length], [[[QUOTED.S5], []], 0], 'one that nobody had said until it was corrected');
  assert.deepEqual(stands('N7'), [[], []], 'nothing is said of a line that is not in the conversation');
  await alike(['N1', 'N2', 'N3', 'N5', 'N6', 'N7']);
  // the doctor then typed over them, or changed a line that the check was in doubt about
  await shows([...findings, doubt], { N1: theirs({ text: 'Burning.' }), N2: theirs({ text: 'He takes ibuprofen.' }), N3: theirs({ text: 'He lost some.' }),
    N5: theirs({ cells: ['Ibuprofen', 'Stopped today'] }) });
  const line = 'You changed this line. What was said about it, or about the one it replaced:';
  assert.deepEqual(stands('N1'), [[QUOTED.S2, QUOTED.S3], [line]]);
  assert.deepEqual(stands('N2'), [[QUOTED.S2, QUOTED.S3, QUOTED.S4, QUOTED.S5], [line]], 'the words that the doubt named among them');
  assert.deepEqual([stands('N3'), page.one('#line-N3 .tag').text], [[[QUOTED.S5], [line]], 'Typed by you']);
  assert.deepEqual(stands('N5'), [[QUOTED.S1, QUOTED.S3, QUOTED.S5], ['You changed this row. What was said about it, or about the one it replaced:']]);
  assert.deepEqual([page.under('N4'), page.under('F5', 'p')], [null, []], 'none where they wrote a line of their own, nor at a finding');
  await alike(['N1', 'N2', 'N3', 'N5']);
  // a correction that names nothing said leaves a line as unheard as it was: the doctor typed none of it
  await shows([used('F1', 'N3', [], 'No fever or weight loss.')], { N3: theirs({ text: 'No fever or weight loss.' }) });
  assert.deepEqual([page.under('N3'), textsOf(page.all('#line-N3 .tag'))], [null, ['Not heard in the conversation']]);
  // the next check forgets what the one before it found: a line keeps its own source alone, and the sentence is true of one that a
  // correction replaced and of one that it put in
  await shows([], { N1: theirs({ text: daily }), N6: theirs({ text: 'It began in summer.', from: ['S4'] }) });
  assert.deepEqual([stands('N1'), stands('N6')], [[[QUOTED.S2], [line]], [[QUOTED.S4], [line]]]);
  // it is said with the quotes, and never before they are there: an open editor says that they are on their way
  page.words = () => ({ hold: true });
  await shows(findings, { N1: theirs({ text: 'Burning.' }) });
  assert.deepEqual(stands('N1'), [[], []]);
  await page.act(doing('edit', { what: 'line', id: 'N1' }));
  assert.deepEqual(editing(), [[], [D.CONVERSATION_COMES_TEXT]]);
  heldOut(url => url.endsWith('/words')).release(talked());
  await settle(20);
  assert.deepEqual(editing(), [[QUOTED.S2, QUOTED.S3], [line]]);
  await page.act(doing('cancel-edit'));
  assert.deepEqual([stands('N1'), stands('N2')], [[[QUOTED.S2, QUOTED.S3], [line]], [[QUOTED.S2, QUOTED.S3, QUOTED.S4], []]]);
  // or why they cannot be had, and a press there asks for them again
  page.words = () => NO_ANSWER;
  await shows(findings, { N1: theirs({ text: 'Burning.' }) });
  await page.act(doing('edit', { what: 'line', id: 'N1' }));
  assert.deepEqual(editing(), [[], [`${D.CONVERSATION_FAILED_TEXT} The server could not do this just now. Try again in a moment. Try again`]]);
  page.words = () => talked();
  await page.act(`.editor ${doing('conversation-again')}`);
  assert.deepEqual(editing(), [[QUOTED.S2, QUOTED.S3], [line]]);
});

test('a row of a visit\'s table is marked as a line of its text is, and what was said under it stands over the whole table', async t => {
  const page = await afterFinish(t);
  const { rows } = page.detail.review.note.sections[1];
  rows.push(rowOf('N8', ['Aspirin', 'Kept'], []), { ...rowOf('N9', ['Omeprazole', 'Started'], []), by: 'doctor' });
  await at(`#d/${DICTATION_ID}`);
  await page.act(doing('show-said'));
  assert.deepEqual(['N5', 'N8', 'N9'].map(id => textsOf(page.all(`#line-${id} .tag`))), [[], ['Not heard in the conversation'], ['Typed by you']]);
  assert.deepEqual(['N5', 'N8', 'N9'].map(id => page.under(id)?.length), [2, undefined, undefined]);
  assert.equal(Number(page.one('.row-said td').attr('colspan')), page.all('#line-N5 > td').length);
});

test('what was said and the names of the voices are drawn as text, whatever is in them', async t => {
  const evil = '<img src=x onerror=alert(1)>"\'`&';
  const page = await afterFinish(t, finishedVisit({ voices: { V1: evil, V2: evil, V3: evil }, open: { findings: ['F1'] },
    check: { state: 'done', compared: false, typed: false, findings: [findingOf('F1', 'unclear', 'T1', 'N1', evil, ['S2'], '', '')] } }));
  page.words = () => talked({ machine_sha256: 'e'.repeat(64), lines: TALKED.lines.map(line => ({ ...line, text: evil })) });
  page.detail.transcript.machine_sha256 = 'e'.repeat(64);
  await at(`#d/${DICTATION_ID}`);
  await page.act(doing('show-said'));
  await page.act(doing('conversation'));
  assert.deepEqual([page.under('F1'), page.under('N1')], Array(2).fill([`voice 2 (${evil}): ${evil} Play Show in the conversation`]));
  assert.equal(page.conversation()[1], `0:00 voice 2 (${evil}) ${evil} Play`);
  assert.deepEqual(page.all('img'), []);
  assert.ok(page.all(doing('play-line')).every(play => play.attr('aria-label') === `Play: ${evil}`));
  // and where it cannot be had: the server's sentence
  page.words = () => ({ status: 503, body: { error: evil } });
  page.detail.transcript.machine_sha256 = 'f'.repeat(64);
  await at(`#d/${DICTATION_ID}`);
  assert.match(page.one('#finding-F1 .said').text, /^The conversation could not be opened\. <img src=x/);
  assert.deepEqual(page.all('img'), []);
});

test('the findings of the check show what they rest on at once; the whole conversation is read once for everything that shows it', async t => {
  const finding = findingOf('F1', 'changed', 'T1', 'N2', 'Whose words are these?', ['S3', 'S4'], '', '');
  const check = { state: 'done', compared: false, typed: false, findings: [finding] };
  const page = await afterFinish(t, finishedVisit({ check, open: { findings: ['F1'] }, can_sign: false }));
  await settle(20);
  assert.deepEqual(page.under('F1'), ['voice 3: He takes ibuprofen every day. Play Show in the conversation', 'Since the summer. Show in the conversation']);
  const read = requests.find(({ url }) => url.endsWith('/words'));
  assert.equal(read.headers[D.POLL_HEADER], '1', 'nobody pressed for it, so it does not keep the doctor signed in');
  for (const selector of [doing('show-said'), doing('conversation'), doing('in-conversation', { label: 'S3' })]) await page.act(selector);
  assert.equal(page.conversation().length, 5);
  await D.openDictation(DICTATION_ID);
  await settle(20);
  assert.equal(page.asked('/words').length, 1);
  assert.equal(page.under('N2').length, 3, 'and it still stands under the note drawn anew');
});

test('the conversation is read again when another one was written down, and one that is not the note\'s is not shown', async t => {
  const page = await afterFinish(t);
  await page.act(doing('show-said'));
  await page.act(doing('conversation'));
  assert.equal(requests.find(({ url }) => url.endsWith('/words')).headers[D.POLL_HEADER], undefined, 'the doctor asked for it');
  const other = 'e'.repeat(64);
  page.detail.transcript.machine_sha256 = other;
  await D.openDictation(DICTATION_ID);  // the server still answers the one before
  await settle(20);
  assert.deepEqual([page.asked('/words').length, page.under('N1'), page.conversation()], [2, [], []]);
  for (const place of ['#conversationLines', '#main [role="status"]']) {
    assert.match(page.one(place).text, /^The conversation could not be opened\. The server answered in a way this page cannot read\./);
  }
  page.words = () => talked({ machine_sha256: other, lines: [talkLine('S2', 1, 'Another recording.', 0, 100)] });
  await page.act(`#conversationLines ${doing('conversation-again')}`);
  assert.deepEqual([page.asked('/words').length, page.under('N1'), page.conversation()],
    [3, ['voice 1 (doctor): Another recording. Play Show in the conversation'], ['0:00 voice 1 (doctor) Another recording. Play']]);
  // the answer to the read before, come after that of the new one was asked for
  const answers = { ['f'.repeat(64)]: 'Too late.', [TALK]: 'The latest.' };
  page.words = () => ({ hold: true });
  for (const digest of Object.keys(answers)) {
    page.detail.transcript.machine_sha256 = digest;
    await D.openDictation(DICTATION_ID);
  }
  for (const [digest, words] of Object.entries(answers)) {
    heldOut(url => url.endsWith('/words')).release(talked({ machine_sha256: digest, lines: [talkLine('S2', 1, words)] }));
    await settle(20);
    assert.deepEqual(page.conversation(), digest === TALK ? ['voice 1 (doctor) The latest.'] : []);
  }
});

test('a conversation on its way says so, one that cannot be had says why and is asked for again, and the note stays usable', async t => {
  const page = await afterFinish(t);
  page.words = () => ({ hold: true });
  await page.act(doing('show-said'));
  await page.act(doing('conversation'));
  const said = words => page.one('#main').text.split(words).length - 1;
  assert.deepEqual([said(D.CONVERSATION_COMES_TEXT), page.asked('/words').length], [1, 1], 'said once over the note, not under each of its lines');
  const places = () => ['#main [role="status"]', '#conversationLines'].map(place => page.one(place).text);
  assert.deepEqual(places(), Array(2).fill(D.CONVERSATION_COMES_TEXT));
  heldOut(url => url.endsWith('/words')).release({ status: 503, body: { error: 'This could not be recorded. Try again.' } });
  await settle(20);
  assert.deepEqual(places(), Array(2).fill(`${D.CONVERSATION_FAILED_TEXT} This could not be recorded. Try again. Try again`));
  assert.equal(page.one('#status').text, D.CONVERSATION_FAILED_TEXT, 'told to a screen reader');
  assert.equal(said(D.CONVERSATION_FAILED_TEXT), 1);
  // the note is worked on meanwhile
  await page.act(doing('edit', { what: 'line', id: 'N1' }));
  assert.equal(page.at('#edit0').value, 'Epigastric burning at night.');
  await page.act(doing('cancel-edit'));
  assert.equal(page.asked('/words').length, 1, 'and nothing asks again by itself');
  page.words = () => ({ hold: true });
  await page.act(`#main ${doing('conversation-again')}`);
  assert.deepEqual(places(), Array(2).fill(D.CONVERSATION_COMES_TEXT), 'on its way again');
  heldOut(url => url.endsWith('/words')).release('offline');
  await settle(20);
  assert.match(page.one('#conversationLines').text, /The server could not be reached/);
  assert.equal(doc.activeElement, page.at('#main [role="status"]'), 'the focus is not lost with the button that was pressed');
  page.words = () => talked();
  await page.act(`#conversationLines ${doing('conversation-again')}`);
  assert.equal(doc.activeElement, page.at('#conversationLines'));
  assert.deepEqual([page.under('N1').length, page.conversation().length, page.asked('/words').length], [1, 5, 3]);
});

test('at a finding whose quotes are asked for again there the focus stays, on its way and once they are there', async t => {
  const page = await afterFinish(t);
  const which = findingOf('F1', 'unclear', 'T1', 'N1', 'Which one?', ['S2'], '', '');
  page.detail = finishedVisit({ check: { state: 'done', compared: false, typed: false, findings: [which] }, open: { findings: ['F1'] }, can_sign: false });
  page.words = () => ({ status: 503, body: { error: 'This could not be recorded. Try again.' } });
  await at(`#d/${DICTATION_ID}`);
  page.words = () => ({ hold: true });
  await page.act(`#finding-F1 ${doing('conversation-again')}`);
  const place = page.at('#finding-F1 .said');
  assert.deepEqual([place.textContent, doc.activeElement === place], [D.CONVERSATION_COMES_TEXT, true]);
  heldOut(url => url.endsWith('/words')).release(talked());
  await settle(20);
  assert.deepEqual([page.under('F1'), doc.activeElement === place], [[QUOTED.S2], true]);
});

test('a conversation that comes after the doctor went elsewhere is not drawn, there or in another visit, nor kept', async t => {
  const page = await afterFinish(t);
  const others = talked({ id: OTHER_ID, machine_sha256: 'e'.repeat(64), lines: [talkLine('S2', 1, 'The other patient.')] });
  page.words = url => (url.includes(OTHER_ID) ? others : { hold: true });
  await page.act(doing('show-said'));
  page.detail = finishedVisit({}, { id: OTHER_ID, transcript: { ...finishedVisit().transcript, machine_sha256: 'e'.repeat(64) } });
  await at(`#d/${OTHER_ID}`);
  assert.deepEqual([page.under('N1'), page.conversation()], [null, []], 'each visit is opened with its conversation closed');
  await page.act(doing('show-said'));
  heldOut(url => url.includes(DICTATION_ID)).release(talked());
  await settle(20);
  assert.deepEqual(page.under('N1'), ['voice 1 (doctor): The other patient. Show in the conversation']);
  await at('');
  assert.deepEqual([D.page.conversation, page.conversation()], [null, null], 'the list shows none, and nothing of it stays in memory');
  // nor is a late failure told there, or over another visit that has its own open
  const another = page.detail;
  for (const to of ['', `#d/${OTHER_ID}`]) {
    page.detail = finishedVisit();
    await at(`#d/${DICTATION_ID}`);
    await page.act('#conversationOpen');
    page.detail = another;
    await at(to);
    if (to) await page.act('#conversationOpen');
    heldOut(url => url.includes(DICTATION_ID)).release('offline');
    await settle(20);
    assert.ok(!page.one('body').text.includes(D.CONVERSATION_FAILED_TEXT));
    assert.deepEqual(page.conversation(), to ? ['voice 1 (doctor) The other patient.'] : null);
  }
});

test('every end of the page lets the conversation go, from the page and from its memory', async t => {
  const page = await afterFinish(t);
  const open = async () => {
    page.detail = finishedVisit();
    await at(`#d/${DICTATION_ID}`);
    await page.act(doing('conversation'));
    assert.equal(page.conversation().length, 5);
  };
  for (const [name, end] of [['the end of the list', () => D.endAll('test')], ['gone', () => D.dictationGone(DICTATION_ID)],
    ['signed', () => { page.detail.state = 'signed'; return D.openDictation(DICTATION_ID); }], ['left', () => at('#new')],
    ['signed out', () => D.leaveSignedOut('idle')]]) {
    await open();
    await end();
    await settle(20);
    assert.deepEqual([D.page.conversation, page.conversation()], [null, null], name);
  }
});

test('the conversation stands in a place of its own, which no drawing of the note touches', async t => {
  const page = await afterFinish(t);
  const opener = page.at('#conversationOpen');
  const place = page.at('#conversationLines');
  assert.equal(page.at('#conversation').el.parent.tag, 'body', 'beside the screen, not in it');
  assert.deepEqual([opener.textContent, opener.el.attr('aria-expanded'), place.hidden], ['Open the conversation', 'false', true]);
  assert.equal(page.one(`#${page.one('#conversation').attr('aria-labelledby')}`).text, 'The conversation');
  assert.ok(page.one('#conversation').text.includes('A machine wrote this down and told the voices apart. Both can be wrong.'));
  await page.act('#conversationOpen');
  assert.deepEqual([opener.textContent, opener.el.attr('aria-expanded'), place.hidden], ['Close the conversation', 'true', false]);
  assert.deepEqual(page.conversation(), ['0:00 voice 1 (doctor) What brings you in? Play', '0:00 voice 2 (patient) My stomach burns at night. Play',
    '0:01 voice 3 He takes ibuprofen every day. Play', 'Since the summer.', '0:02 voice 1 (doctor) Stop it, and take omeprazole. Play']);
  // the doctor reads in it: another drawing of the note leaves its lines, its scroll and the focus as they are
  const lines = page.all('#conversationLines li');
  place.scrollTop = 480;
  page.at('#said-S3').focus();
  const drawn = place.filled;
  const names = page.all('#conversationLines .who').map(page.face);
  page.detail = finishedVisit({ draft: 3, voices: { V1: 'doctor', V2: 'patient', V3: 'son' } });
  await D.openDictation(DICTATION_ID);
  await settle(20);
  await page.act(`#main ${doing('show-said')}`);
  page.at('#said-S3').focus();
  await D.openDictation(DICTATION_ID, { poll: true });
  await settle(20);
  assert.ok(page.all('#conversationLines li').every((line, at) => line === lines[at]), 'the same lines, not others in their place');
  assert.deepEqual([place.filled, place.scrollTop, doc.activeElement.id], [drawn, 480, 'said-S3']);
  assert.equal(page.conversation()[2], '0:01 voice 3 (son) He takes ibuprofen every day. Play', 'a new note tells anew who the voices are');
  assert.deepEqual(names.map(name => name.filled), [1, 1, 2, 0, 1], 'and nothing is written that did not change: what the doctor marked there stays marked');
  await page.act('#conversationOpen');
  assert.deepEqual([page.conversation(), place.hidden, page.asked('/words').length], [[], true, 1]);
});

test('one more check that was not made is told to a doctor who reads the conversation or types meanwhile, and leaves them there', async t => {
  const typed = { check: { state: 'done', compared: false, typed: true, findings: [] } };
  const page = await afterFinish(t, finishedVisit(typed));
  page.answer = () => {
    page.detail = visitAt('writing', 'check_note');
    return { status: 200, body: { state: 'writing' } };
  };
  const comes = async () => {
    page.detail = finishedVisit(typed, { failure_kind: 'busy', ...stepOf('check_note', 'failed') });
    timers.advance(15000);
    await settle(20);
    return [page.one('#changedSince p').text, doc.activeElement.id];
  };
  const words = 'You changed it after the check. It was not checked again. The service was busy.';
  await page.act(`#changedSince ${doing('check-again')}`);
  await page.act('#conversationOpen');
  page.at('#said-S3').focus();
  assert.deepEqual([...await comes(), page.at('#conversationError').textContent], [words, 'said-S3', words], 'told where the doctor reads');
  // the read after the next press is lost, so the note stays on the screen, and with it the failure from before
  const serves = respond;
  respond = (url, init) => (init.method === 'POST' ? serves(url, init) : 'offline');
  await page.act(`#changedSince ${doing('check-again')}`);
  await page.act(`#main ${doing('show-said')}`);
  assert.notEqual(doc.activeElement.id, 'changedSince', 'which is no answer to this press');
  page.at('#askText').focus();
  respond = serves;
  assert.deepEqual([...await comes(), page.at('#status').textContent], [words, 'askText', words], 'nothing is typed into another place');
});

test('what the doctor reads keeps its place in the window when the note, or the quotes under it, are drawn above it', async t => {
  const page = await afterFinish(t);
  const top = selector => page.at(selector).getBoundingClientRect().top;
  // the conversation is opened while the note is being written; `goes`: what the doctor does then; the note comes by itself
  const comes = async (goes = () => {}) => {
    page.detail = visitAt('writing', 'check_note');
    await at('');
    page.scrolled = 0;
    await at(`#d/${DICTATION_ID}`);
    await page.act('#conversationOpen');
    page.scrolled = 50;
    await goes();
    const read = top('#conversationLines');
    page.detail = finishedVisit();
    timers.advance(3000);
    await settle(20);
    assert.equal(page.one('h1').attr('id'), 'noteTitle');
    return [top('#conversationLines') - read, page.scrolled - 50];
  };
  const [stays, moved] = await comes();
  assert.ok(stays === 0 && moved > 300, 'the window follows what is read');
  const asInSafari = () => ['#main h1', '#conversation'].forEach(each => page.at(each).focus());
  assert.deepEqual(await comes(asInSafari), [0, moved], 'also where a button that is pressed takes no focus');
  // and the note comes from its beginning for a doctor who is not reading there
  assert.deepEqual(await comes(() => page.at('#main h1').focus()), [moved, 0]);
  assert.deepEqual((await comes(() => page.act('#conversationOpen')))[1], 0, 'it was closed again');
  assert.deepEqual(await comes(() => { D.env.height = () => 100; }), [moved, 0], 'it is below what the window shows');
  D.env.height = () => 800;
  // the quotes come late: the first line that shows under the bar stays, or the conversation where no line of the note shows any
  // more, or where that is read
  const press = () => page.act('#conversationOpen');
  for (const [read, goes, first = read] of [['#line-N2', () => {}], ['#line-N2', () => press().then(press)], ['#conversation', () => {}],
    ['#conversationLines', press, '#line-N6']]) {
    await at('');
    page.scrolled = 0;
    page.words = () => ({ hold: true });
    await at(`#d/${DICTATION_ID}`);
    await page.act(doing('show-said'));
    await goes();
    page.scrolled = top(first) - 95;
    const [before, { scrolled }] = [top(read), page];
    assert.ok(before < 800, 'it is in view');
    heldOut(url => url.endsWith('/words')).release(talked());
    await settle(20);
    assert.deepEqual([top(read), page.scrolled > scrolled, page.under('N1').length], [before, true, 1], read);
  }
});

// a note with these doubts of its check still open: F1 at its first line, F2 at its second
const DOUBTS = [findingOf('F1', 'unclear', 'T1', 'N1', 'Is this so?', ['S2'], '', ''), findingOf('F2', 'unclear', 'T1', 'N2', 'And this?', ['S3'], '', '')];
const doubtful = (...ids) => finishedVisit({ open: { findings: ids }, can_sign: false,
  check: { state: 'done', compared: false, typed: false, findings: DOUBTS.filter(({ id }) => ids.includes(id)) } });

test('the answer to an act leaves the doctor in the conversation if they went there meanwhile, and else takes them on', async t => {
  const page = await afterFinish(t);
  page.answer = () => ({ hold: true });
  for (const goes of [true, false]) {
    page.detail = doubtful('F1', 'F2');
    await at(`#d/${DICTATION_ID}`);
    await page.act(`#finding-F1 ${doing('keep-line')}`);
    if (goes) await page.act(`#finding-F2 ${doing('in-conversation')}`);
    page.detail = doubtful('F2');
    heldOut(url => url.endsWith('/note')).release({ status: 200, body: {} });
    await settle(20);
    assert.deepEqual([page.all('#finding-F1').length, doc.activeElement.id], [0, goes ? 'said-S3' : 'finding-F2']);
  }
});

test('why an act failed is told in the conversation too where the doctor went there meanwhile, until the next press', async t => {
  const page = await afterFinish(t, doubtful('F1', 'F2'));
  const away = { status: 503, body: { error: 'This could not be recorded. Try again.' } };
  const words = away.body.error;
  const others = respond;
  page.answer = () => ({ hold: true });
  const keeps = [`#finding-F1 ${doing('keep-line')}`];
  const discards = [doing('discard'), '#discardDialog [data-action="discard-go"]'];
  // the act is refused; it is taken, but the note cannot be read again; Discard is refused
  for (const [presses, answer, read] of [[keeps, away], [keeps, { status: 200, body: {} }, away], [discards, { status: 409, body: { error: words } }]]) {
    for (const goes of [true, false]) {
      respond = others;
      await at(`#d/${DICTATION_ID}`);
      for (const press of presses) await page.act(press);
      if (goes) await page.act(`#finding-F2 ${doing('in-conversation')}`);
      if (read) respond = (url, init) => (init.method === 'POST' ? others(url, init) : read);
      heldOut((url, method) => method === 'POST').release(answer);
      await settle(20);
      assert.deepEqual([page.told(), page.at('#conversation').contains(doc.activeElement)], [[words, goes ? words : ''], goes]);
      await page.act('#conversationOpen');
      assert.deepEqual(page.told(), ['', '']);
    }
  }
});

test('a quote is shown in the conversation, and from there the doctor goes back to where they were', async t => {
  const page = await afterFinish(t);
  await page.act(doing('in-conversation', { label: '' }));  // from the head of the note
  assert.deepEqual([page.conversation().length, doc.activeElement.id], [5, 'conversationTitle']);
  await page.act('#conversationBack');
  assert.deepEqual(doc.activeElement.dataset, { action: 'in-conversation', label: '' });
  await page.act('#conversationOpen');
  await page.act(doing('show-said'));
  const from = page.at(`.row-said ${doing('in-conversation', { label: 'S5' })}`);
  from.focus();
  D.onClick({ detail: 1, target: from });
  await settle(20);
  assert.deepEqual([page.conversation().length, doc.activeElement.id], [5, 'said-S5'], 'opened there');
  await page.act('#conversationBack');
  assert.equal(doc.activeElement, from);
  // or with one key, from any line there: behind it lies a Play for each line above
  D.onClick({ detail: 1, target: from });
  const escape = selector => D.onKeyDown({ key: 'Escape', target: page.at(selector) });
  escape(`#conversation ${doing('play-line', { label: 'S5' })}`);
  assert.equal(doc.activeElement, from);
  assert.equal(page.one('#conversationBack').text, 'Back to the note, or press Esc');
  page.at('#noteTitle').focus();
  escape('#noteTitle');
  assert.equal(doc.activeElement.id, 'noteTitle', 'and from nowhere else');
  D.onClick({ detail: 1, target: from });
  await D.openDictation(DICTATION_ID);  // the note was drawn anew since
  page.at('#said-S5').focus();
  await page.act('#conversationBack');
  assert.equal(doc.activeElement.id, 'noteTitle');
  // while the screen is being left its place still stands, and does nothing
  const answers = respond;
  respond = (url, init) => (url === '/api/dictations' ? { hold: true } : answers(url, init));
  const leaving = at('');
  await settle(5);
  page.at('#said-S5').focus();
  escape('#said-S5');
  await page.act('#conversationOpen');
  await page.act(`#conversation ${doing('play-line', { label: 'S5' })}`);
  assert.deepEqual([page.conversation().length, page.asked('/audio?part=').length, D.page.conversation], [5, 0, null]);
  heldOut(url => url === '/api/dictations').release('offline');
  await leaving;
});

test('of a long conversation the lines around the one asked for are laid out before it is shown', async t => {
  const page = await afterFinish(t);
  page.detail.review.note.sections[0].lines[0].from = ['S900'];
  page.words = () => talked({ lines: Array.from({ length: 1250 }, (_, at) => talkLine(`S${at + 1}`, 1, 'Yes.', at * 10, at * 10 + 5)) });
  await at(`#d/${DICTATION_ID}`);
  await page.act(doing('show-said'));
  page.focused.length = 0;
  await page.act(doing('in-conversation', { label: 'S900' }));
  assert.deepEqual(page.focused.at(-1), ['said-S900', 'near'], 'its own height and its neighbours\' are known when it takes the focus');
  const near = page.all('#conversationLines .near').map(line => Number(line.attr('id').slice(6)));
  assert.deepEqual([near[0], near.at(-1), near.length], [800, 999, 200]);
});

test('a pause, a loss and a part that could not be written down stand in the conversation where they were; over the note stand the last two alone', async t => {
  const page = await afterFinish(t);
  const breaks = [talkBreak(0, 'paused', 45), talkBreak(2, 'paused', 240, 1600), talkBreak(2, 'lost', 125, 1600),
    talkBreak(5, 'lost', 61, 3000), talkBreak(5, 'unread', 180, 3000)];
  page.detail.transcript.breaks = breaks;
  page.words = () => talked({ breaks });
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual(textsOf(page.all('#main .notice p')), ['2 minutes of this visit were not recorded, after 0:01.',
    '1 minute of this visit was not recorded, after 0:03.',
    '3 minutes of this visit could not be written down, after 0:03.']);
  await page.act(doing('conversation'));
  const words = page.conversation().map(line => line.replace(/^\d:\d\d voice \d( \(\w+\))? | Play$/g, ''));
  assert.deepEqual(words, ['Paused for 45 seconds', 'What brings you in?', 'My stomach burns at night.', 'Paused for 4 minutes', 'Not recorded for 2 minutes',
    'He takes ibuprofen every day.', 'Since the summer.', 'Stop it, and take omeprazole.', 'Not recorded for 1 minute', '3 minutes could not be written down']);
  assert.equal(page.all('#conversationLines .break').length, 5);
  assert.equal(page.conversation()[5], '0:01 voice 3 He takes ibuprofen every day. Play', 'each voice at its own line, past the breaks');
  page.detail.transcript.breaks = [breaks[0], breaks[1]];
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual(textsOf(page.all('#main .notice p')), [], 'the doctor paused it themself');
  // a page that went in mid-take: how much is missing nobody knows
  page.detail.transcript.breaks = [talkBreak(5, 'lost', 0, 300000)];
  page.words = () => talked({ breaks: page.detail.transcript.breaks });
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual(textsOf(page.all('#main .notice p')), ['The recording broke off at 5:00. What was said after that is missing.']);
  await page.act(doing('conversation'));
  assert.equal(page.conversation().at(-1), 'The recording broke off here');
  // of a visit on which nothing was said for a note, what is missing is told too: it may have been said there. Of no other failure
  const failed = async (missing, failure_kind = 'nothing', more = {}) => {
    page.detail = visitAt('failed', 'write_note', { failure_kind, transcript: { ...page.detail.transcript, breaks: missing }, ...more });
    await at(`#d/${DICTATION_ID}`);
    return textsOf(page.all('#main .notice, #main .refusal'));
  };
  const nothing = 'Nothing was said that belongs in a note. Try again, or dictate the note in a new dictation.';
  assert.deepEqual(await failed(breaks), ['2 minutes of this visit were not recorded, after 0:01.1 minute of this visit was not recorded, after 0:03.'
    + '3 minutes of this visit could not be written down, after 0:03.', nothing]);
  assert.deepEqual([await failed(breaks.slice(0, 2)), await failed([])], [[nothing], [nothing]]);
  for (const kind of Object.keys(D.VISIT_NOTE_FAILURES).filter(each => each !== 'nothing')) {
    assert.deepEqual(await failed(breaks, kind), [D.VISIT_NOTE_FAILURES[kind][0]], kind);
  }
  assert.deepEqual(await failed([], 'nothing', { transcript: { ...NO_TALK, breaks } }), [D.VISIT_TRANSCRIPTION_FAILURES.nothing[0]], 'nor before it was written down');
  assert.deepEqual([0, 1, 59, 60, 89, 90, 3600].map(D.lengthOf), ['1 second', '1 second', '59 seconds', '1 minute', '1 minute', '2 minutes', '60 minutes']);
});

test('in the written-down talk what is missing does not look like a pause', async t => {
  const page = await afterFinish(t);
  const breaks = [talkBreak(0, 'paused', 45), talkBreak(2, 'lost', 125, 1600), talkBreak(5, 'unread', 180, 3000), talkBreak(5, 'lost', 0, 3000)];
  page.detail.transcript.breaks = breaks;
  page.words = () => talked({ breaks });
  await at(`#d/${DICTATION_ID}`);
  await page.act(doing('conversation'));
  assert.deepEqual(page.all('#conversationLines .break').map(each => [each.text, each.attr('class')]), [['Paused for 45 seconds', 'break'],
    ['Not recorded for 2 minutes', 'break missing'], ['3 minutes could not be written down', 'break missing'], ['The recording broke off here', 'break missing']]);
  const css = fs.readFileSync(path.join(STATIC, 'dictation.css'), 'utf8');
  assert.ok(css.indexOf('\n.spoken .missing{border-left:4px solid;background:var(--warn-bg);color:var(--warn-ink);font-weight:600}\n') > css.indexOf('\n.spoken .break{'),
    'as the notice of it over the note, and after the rule of a pause');
});

test('a line of a visit is played from the pieces it spans alone, half a second before to half a second after, each piece fetched once', async t => {
  const page = await afterFinish(t);
  await page.act(doing('conversation'));
  const play = label => page.press(`#conversation ${doing('play-line', { label })}`);
  play('S1');
  assert.equal(SampleContext.made.length, 1, 'the sound engine is made in the press itself: Safari starts none later');
  const [context] = SampleContext.made;
  await settle(20);
  assert.deepEqual([context.heard, page.asked('/audio?part=')], [[[0, 11200, 1, 16000]], ['0']], 'from the very beginning');
  play('S5');
  await settle(20);
  assert.deepEqual(context.heard.at(-1), [35200, 48000, 1, 16000], 'to the very end');
  assert.deepEqual(page.asked('/audio?part='), ['0', '1', '2'], 'from the second and the third piece');
  play('S2');
  await settle(20);
  assert.deepEqual(context.heard.at(-1), [3200, 33600, 1, 16000], 'across two pieces');
  play('S3');
  await settle(20);
  assert.deepEqual(context.heard.at(-1), [18400, 38400, 1, 16000], 'across three');
  assert.deepEqual([page.asked('/audio?part=').length, context.stops, SampleContext.made.length], [3, 3, 1], 'nothing fetched twice; each play ends the one before');
  assert.deepEqual(context.buffers.map(({ data }) => allZero(data)), [true, true, true, false], 'the sound played before is zeroed');
  context.state = 'suspended';
  play('S1');
  assert.equal(context.state, 'running', 'and woken in the press');
  D.endAll('test');
  assert.ok(context.buffers.every(({ data }) => allZero(data)), 'every buffer is zeroed at the end');
  assert.ok(page.given.length === 3 && page.given.every(allZero), 'and every piece');
  assert.equal(context.state, 'closed');
});

test('a piece that cannot be fetched is said where the doctor pressed, and only that one is fetched again', async t => {
  const page = await afterFinish(t);
  const { told } = page;
  page.words = () => talked({ lines: [...TALKED.lines, talkLine('S6', 1, 'Behind the end.', 99000, 99500)] });
  const refused = 'This could not be recorded. Try again.';
  await page.act(doing('show-said'));
  page.sound = part => (part === 1 ? { status: 503, body: { error: refused } } : { status: 200, bytes: pieceOf(part) });
  await page.act(`#main ${doing('play-line', { label: 'S2' })}`);
  assert.deepEqual([told(), SampleContext.made[0].heard], [[refused, ''], []]);
  await page.act('#conversationOpen');
  assert.deepEqual(told(), ['', ''], 'taken away by the next press');
  await page.act(`#conversation ${doing('play-line', { label: 'S2' })}`);
  assert.deepEqual(told(), ['', refused]);
  page.sound = part => ({ status: 200, bytes: pieceOf(part) });
  await page.act(`#conversation ${doing('play-line', { label: 'S2' })}`);
  assert.deepEqual([told(), SampleContext.made[0].heard.length, page.asked('/audio?part=')], [['', ''], 1, ['0', '1', '1', '1']]);
  // a time that the recording does not have, and a browser that plays nothing
  await page.act(`#conversation ${doing('play-line', { label: 'S6' })}`);
  assert.deepEqual(told(), ['', 'The recording cannot be played.']);
  D.env.AudioContext = () => undefined;
  await at('');
  await at(`#d/${DICTATION_ID}`);
  await page.act('#conversationOpen');
  await page.act(`#conversation ${doing('play-line', { label: 'S1' })}`);
  assert.deepEqual([told(), page.asked('/audio?part=').length], [['', 'The recording cannot be played.'], 4]);
});

test('of two lines pressed one after the other the last is played, and none once the doctor has left; what comes late is zeroed', async t => {
  const page = await afterFinish(t);
  await page.act(doing('conversation'));
  const waiting = [];
  page.sound = () => ({ hold: true });
  page.press(`#conversation ${doing('play-line', { label: 'S2' })}`);  // parts 0 and 1
  page.press(`#conversation ${doing('play-line', { label: 'S1' })}`);  // part 0, asked for already
  const answer = part => {
    const bytes = pieceOf(part);
    waiting.push(bytes);
    heldOut(url => url.endsWith(`part=${part}`)).release({ status: 200, bytes: { slice: () => bytes } });
    return settle(20);
  };
  await answer(0);
  await answer(1);
  const [context] = SampleContext.made;
  assert.deepEqual([context.heard, page.asked('/audio?part=')], [[[0, 11200, 1, 16000]], ['0', '1']]);
  page.press(`#conversation ${doing('play-line', { label: 'S5' })}`);  // part 2 is on its way as the doctor leaves
  await at('');
  await answer(2);
  assert.deepEqual([context.heard.length, D.page.player, context.state], [1, null, 'closed']);
  assert.ok(waiting.length === 3 && waiting.every(allZero) && context.buffers.every(({ data }) => allZero(data)));
  await at(`#d/${DICTATION_ID}`);
  await page.act(doing('show-said'));
  page.press(`#main ${doing('play-line', { label: 'S2' })}`);
  await at('');
  heldOut(url => url.endsWith('part=0')).release('offline');
  await settle(20);
  assert.equal(page.one('#listError').attr('hidden'), '', 'nothing is said of it on the list');
});

test('of a line that another press followed no failure is told, of the last one it is', async t => {
  const page = await afterFinish(t);
  await page.act(doing('show-said'));
  await page.act('#conversationOpen');
  page.sound = part => (part === 2 ? { hold: true } : { status: 200, bytes: pieceOf(part) });
  const lost = 'The server could not be reached. Check the connection and try again.';
  for (const [place, told] of [['#main', [lost, '']], ['#conversation', ['', lost]]]) {
    const play = label => page.act(`${place} ${doing('play-line', { label })}`);
    const fails = async () => {
      heldOut(url => url.endsWith('part=2')).release('offline');
      await settle(20);
      return page.told();
    };
    await play('S5');  // its last piece is on its way
    await play('S2');
    assert.deepEqual([await fails(), SampleContext.made[0].heard.at(-1)], [['', ''], [3200, 33600, 1, 16000]]);
    await play('S5');
    assert.deepEqual(await fails(), told);
  }
});

test('sound that breaks off on its way is told as a lost connection, a visit\'s and a dictation\'s, and is asked for again', async t => {
  const page = await afterFinish(t);
  const lost = 'The server could not be reached. Check the connection and try again.';
  const broken = { get buffer() { throw new TypeError('Load failed'); } };
  const play = async bytes => {
    page.sound = () => ({ status: 200, bytes });
    await page.act(`#conversation ${doing('play-line', { label: 'S1' })}`);
    return [page.told()[1], SampleContext.made[0].heard.length, page.asked('/audio?part=')];
  };
  await page.act('#conversationOpen');
  assert.deepEqual(await play(broken), [lost, 0, ['0']]);
  const short = pieceOf(0).slice(0, 30000);
  assert.deepEqual([await play(short), allZero(short)], [[lost, 0, ['0', '0']], true]);
  assert.deepEqual(await play(pieceOf(0)), ['', 1, ['0', '0', '0']]);
  page.detail = needsYou();
  page.sound = () => ({ status: 200, bytes: broken });
  await at(`#d/${DICTATION_ID}`);
  await page.act(doing('play-all'));
  assert.equal(page.one('#noteError').text, lost);
});

test('why a line could not be played goes with the conversation it was said in, and never stands over another visit', async t => {
  const page = await afterFinish(t);
  page.sound = () => ({ status: 503, body: { error: 'This could not be recorded. Try again.' } });
  const fails = async () => {
    await page.act(`#conversation ${doing('play-line', { label: 'S1' })}`);
    assert.deepEqual(page.told(), ['', 'This could not be recorded. Try again.']);
  };
  await page.act('#conversationOpen');
  await fails();
  for (const state of ['closed', 'opened again']) {
    await page.act('#conversationOpen');
    assert.deepEqual(page.told(), ['', ''], state);
  }
  await fails();
  page.detail = finishedVisit({}, { id: OTHER_ID });
  await at(`#d/${OTHER_ID}`);  // by its address, not by way of the list
  assert.deepEqual([page.told(), page.conversation(), doc.activeElement.id], [['', ''], [], 'noteTitle'], 'nor is the focus lost with it');
});

test('a visit is played line by line only, and nothing offers to play what was deleted', async t => {
  const page = await afterFinish(t);
  const plays = () => page.buttons('body').filter(words => /^Play/.test(words)).length;
  await page.act(doing('show-said'));
  await page.act(doing('conversation'));
  assert.deepEqual([page.buttons().includes('Play the whole recording'), plays()], [false, 10]);
  page.detail.audio = null;
  await D.openDictation(DICTATION_ID);
  await settle(20);
  assert.deepEqual([plays(), page.conversation().length, page.under('N2').length], [0, 5, 3], 'its words stay');
});

// The sentences of the design for a visit whose note was not written, each with whether it can be tried again; and, over a note that
// stands, for a visit that has reached its limit.
const INTERRUPTED = ['Writing the note was interrupted, and whether it finished is not known. Try again.', true];
const NOT_WRITTEN = {
  ceiling: ['This visit has reached its limit, so nothing more can be done with it. Dictate the note in a new dictation.', false],
  hold: ['Writing notes is paused on this installation. Try again later.', true],
  busy: ['Writing the note is busy. Try again in a few minutes.', true],
  document: ['The note was not written from this visit. Try again, or dictate it in a new dictation.', true],
  declined: ['The note was not written from this visit. Try again, or dictate it in a new dictation.', true],
  unreadable: ['The note that came back could not be read. Try again.', true],
  unknown: INTERRUPTED, reconcile: INTERRUPTED, settled: INTERRUPTED,
  failed: ['The note could not be written from this visit. Try again.', true],
  unavailable: ['Writing the note is not available right now. Try again later.', true],
  too_long: ['The note could not be finished because it became too long. Try again, or dictate it in a new dictation.', true],
  nothing: ['Nothing was said that belongs in a note. Try again, or dictate the note in a new dictation.', true],
};
const NO_MORE = {
  write_note: 'This visit has reached its limit, so nothing more can be written from it.',
  check_note: 'This visit has reached its limit, so its note cannot be checked for you.',
  fix_note: 'This visit has reached its limit, so changes can no longer be made for you. You can change the note yourself.',
};

test('a visit\'s sentences for its note, for its limit and for its end are those of the design, word for word', () => {
  assert.deepEqual([D.VISIT_NOTE_FAILURES, D.VISIT_LIMIT_REACHED], [NOT_WRITTEN, NO_MORE]);
  assert.equal(D.VISIT_GONE_TEXT, 'This visit was discarded or deleted, so it is no longer here.');
});

test('why a visit\'s note is not there is said in a sentence of its own, and the way on asks for what is missing', async t => {
  const page = await afterFinish(t);
  const kinds = [...new Set([...Object.keys(D.NOTE_FAILURES), ...Object.keys(D.TRANSCRIPTION_FAILURES), ...Object.keys(D.VISIT_TRANSCRIPTION_FAILURES)])];
  assert.deepEqual(kinds.filter(kind => !D.VISIT_NOTE_FAILURES[kind]), ['storage'], 'the sound is read before there is a talk alone');
  const draws = async (failure_kind, more) => {
    page.detail = visitAt('failed', more.transcript ? 'transcribe' : 'write_note', { failure_kind, ...more });
    await at(`#d/${DICTATION_ID}`);
    return [page.one('h1').text, page.one('.refusal').text, ...page.buttons()];
  };
  for (const kind of [...kinds, 'one-nobody-knows']) {
    // `waits` is false for a visit, so what is not known to have ended is the doctor's own to try again
    const key = ['unknown', 'reconcile'].includes(kind) ? 'settled' : kind;
    for (const [rows, more, act, asked] of [[D.VISIT_TRANSCRIPTION_FAILURES, { transcript: NO_TALK }, 'transcribe-again', ['transcribe-again', {}]],
      [D.VISIT_NOTE_FAILURES, {}, 'try-again', ['write-again', { template: OFFICE.id, draft: null, revision: null }]]]) {
      const [sentence, again] = rows[key] || rows.failed;
      assert.deepEqual(await draws(kind, more), ['Office visit', sentence, ...(again ? ['Try again'] : []), 'New dictation', 'Your dictations', 'Discard'], `${kind}, ${act}`);
      if (!again) continue;
      requests.length = 0;
      await page.act(doing(act));
      assert.deepEqual(sent(), [asked]);
    }
  }
  assert.deepEqual(Object.values(D.VISIT_NOTE_FAILURES).filter(([, again]) => !again), [D.VISIT_NOTE_FAILURES.ceiling]);
  // a kind that was never found out is chosen here, once there are words to write it from
  assert.deepEqual(await draws('busy', { template: NO_KIND }), ['Visit', D.VISIT_NOTE_FAILURES.busy[0], 'Write it', 'New dictation', 'Your dictations', 'Discard']);
  requests.length = 0;
  await page.act(doing('write-as'));
  assert.deepEqual([sent(), page.one('#failedError').text, doc.activeElement.id], [[], 'Choose the kind of document first.', 'newType']);
  D.onInput({ target: Object.assign(page.at('#newType'), { value: 'gi.egd' }) });
  await page.act(doing('write-as'));
  assert.deepEqual(sent(), [['write-again', { template: 'gi.egd', draft: null, revision: null }]]);
  for (const more of [{ transcript: NO_TALK }, {}]) {
    await draws('ceiling', { template: NO_KIND, ...more });
    assert.deepEqual([page.all('#newType').length, page.all(doing('write-as')).length], [0, 0], 'no kind is asked for where nothing can be written');
  }
  await page.act(doing('new'));
  assert.equal(hash.value, '#new', 'the way to the new dictation the sentence speaks of');
});

test('what is busy, paused or not available just now is told with when to try again, beside the button for it', () => {
  for (const rows of [D.TRANSCRIPTION_FAILURES, D.VISIT_TRANSCRIPTION_FAILURES, D.NOTE_FAILURES, D.VISIT_NOTE_FAILURES]) {
    for (const kind of ['busy', 'hold', 'unavailable']) {
      assert.match(rows[kind][0], / Try again (later|in a few minutes)\.$/, `${kind}: ${rows[kind][0]}`);
      assert.equal(rows[kind][1], true, kind);
    }
  }
});

test('the screen of a dictation or a visit that failed says whose it is and when it began, and leads to the list', async t => {
  const page = await afterFinish(t);
  for (const recorded_as of ['visit', 'dictation']) {
    for (const [patient, name] of [['ZZPATIENTZZ <b>', 'ZZPATIENTZZ <b>'], ['', 'No name typed']]) {
      for (const job of ['transcribe', 'write_note']) {
        page.detail = visitAt('failed', job, { recorded_as, failure_kind: 'busy', typed_as_started: { patient }, ...(job === 'transcribe' && { transcript: NO_TALK }) });
        await at(`#d/${DICTATION_ID}`);
        assert.deepEqual(textsOf(page.all('#main .subtitle')), [`${name} - ${page.detail.times.started}`], `${recorded_as}, ${job}`);
        assert.deepEqual(textsOf(page.all('#main .subtitle bdi')), [name], 'a name read from the right moves nothing beside it');
        page.press(doing('list'));
        assert.equal(hash.value, '');
        await at('');
      }
    }
  }
});

test('"Try again" of a transcription reads the recording again whatever came of the press, and says an error only where it still stands as failed', async t => {
  const page = await afterFinish(t);
  const lost = 'The server could not be reached. Check the connection and try again.';
  const refused = { status: 409, body: { error: 'This recording cannot be transcribed again now.' } };
  const done = { status: 200, body: {} };
  const dictation = (state, job) => ({ ...needsYou(), state, failure_kind: job === 'failed' ? 'busy' : '', review: null, transcript: NO_TALK,
    ...stepOf('transcribe', job) });
  const visit = (state, job) => ({ ...dictation(state, job), recorded_as: 'visit' });
  for (const [failed, running, ready] of [[visit('failed', 'failed'), visit('transcribing', 'running'), finishedVisit()],
    [dictation('failed', 'failed'), dictation('transcribing', 'running'), needsYou()]]) {
    const press = async (answer, after) => {
      page.detail = failed;
      await at('');
      await at(`#d/${DICTATION_ID}`);
      requests.length = 0;
      page.answer = () => {
        page.detail = after;
        return answer;
      };
      await page.act(doing('transcribe-again'));
      return [D.page.screen, textsOf(shownIn(page.root).filter(el => el.attr('class') === 'form-error')).join(''), sent().length, reads()];
    };
    assert.deepEqual(await press(done, running), ['status', '', 1, 1]);
    assert.deepEqual(sent(), [['transcribe-again', {}]]);
    assert.deepEqual(await press('offline', running), ['status', '', 1, 1], 'the answer alone was lost');
    assert.deepEqual(await press({ status: 502, html: true }, ready), ['note', '', 1, 1]);
    assert.deepEqual(await press(refused, ready), ['note', '', 1, 1], 'it was tried again in another window');
    assert.deepEqual(await press('offline', failed), ['failed', lost, 1, 1]);
    assert.deepEqual(await press(refused, failed), ['failed', refused.body.error, 1, 1]);
    assert.ok(!page.at(doing('transcribe-again')).disabled, 'and it can be pressed again');
    page.answer = () => ({ hold: true });
    requests.length = 0;
    page.press(doing('transcribe-again'));
    await page.act(doing('transcribe-again'));
    assert.equal(sent().length, 1, 'but not while the answer is out');
    heldOut(url => url.endsWith('/transcribe-again')).release(done);
    await settle(20);
  }
});

test('a refused step over a visit\'s note says why, and that nothing more can be written, checked or changed once its limit is reached', async t => {
  const page = await afterFinish(t);
  const draws = async (kind, failure_kind, review = {}) => {
    page.detail = finishedVisit(review, { failure_kind, ...stepOf(kind, 'failed') });
    await at(`#d/${DICTATION_ID}`);
    return textsOf(page.all('#main .notice'));
  };
  // true beside the note they stand over: that nothing can be done, was said or was written of this visit would not be
  const refused = 'It could not be written again: the AI did not write it this time.';
  const own = { ceiling: `It could not be written again. ${NO_MORE.write_note}`, document: refused, declined: refused,
    nothing: 'It could not be written again: the AI found nothing in the conversation that belongs in a note.' };
  for (const [kind, [sentence]] of Object.entries(NOT_WRITTEN)) {
    const why = own[kind] || `It could not be written again. ${sentence}`;
    assert.deepEqual(await draws('write_note', kind), [`${why} This is the document you had.`], kind);
  }
  const panel = () => textsOf(page.all('.panel > p'));
  const anew = 'It is written anew from the conversation. The changes you made to this one are lost.';
  await page.act('#rewrite-again');
  assert.deepEqual(panel(), [anew]);
  await draws('write_note', 'ceiling');
  await page.act('#rewrite-again');
  assert.deepEqual(panel(), [anew, NO_MORE.write_note]);
  assert.deepEqual([page.buttons('.panel'), page.all('#rewrite-other').length], [['Keep this one'], 0]);
  const unchecked = { check: { state: 'failed', compared: false, typed: false, findings: [] }, open: { check: ['none'] }, can_sign: false };
  const not = 'Not checked against the conversationThe check of this document against the conversation was not made. ';
  assert.deepEqual(await draws('check_note', 'busy', unchecked),
    [`${not}The service was busy. Have it checked again, or compare it with the conversation yourself.Check againI compared it myself`]);
  assert.ok(page.buttons('#stillOpen').includes('The check against the conversation'));
  assert.deepEqual(await draws('check_note', 'ceiling', unchecked),
    [`${not}${D.VISIT_LIMIT_REACHED.check_note} Compare it with the conversation yourself.I compared it myself`]);
  await draws('fix_note', 'ceiling');
  assert.ok(page.one('.ask').text.endsWith(D.VISIT_LIMIT_REACHED.fix_note) && !page.buttons('.ask').includes('Make the change'));
  await draws('check_note', '', { check: { state: 'failed', compared: true, typed: false, findings: [] } });
  assert.equal(page.one('#checkDone').text, 'You compared it with the conversation yourself.');
  page.detail = { ...needsYou(), failure_kind: 'ceiling', ...stepOf('write_note', 'failed') };
  await at(`#d/${DICTATION_ID}`);
  assert.equal(page.one('#main .notice').text, `It could not be written again. ${D.NOTE_FAILURES.ceiling[0]} This is the document you had.`, 'a dictation\'s own');
});

test('that AI wrote the note and checked it is said over it only where it was checked, with things left to check or none', async t => {
  const page = await afterFinish(t);
  const said = () => page.one('#main').text.split(D.AI_WROTE_TEXT).length - 1;
  const wrote = 'AI wrote this from the written-out conversation and checked it against that, not against '
    + 'the sound. Words can be misheard or missing: read every line before you sign.';
  assert.equal(page.one('#checkDone').text, wrote);
  assert.equal(page.one('#changedSince'), null);
  const changed = dom(D.reviewView(finishedVisit({ check: { state: 'done', compared: false, typed: true, findings: [] } }), SHELL));
  assert.deepEqual([changed.one('#checkDone').text, changed.one('#changedSince').text], [wrote, 'You changed it after the check.Check again']);
  assert.equal(said(), 1);
  assert.ok(textsOf(page.all('.note')).includes('Choose any line below to see what was said for it, or to change it.'));
  assert.ok(textsOf(dom(D.reviewView(signable(), SHELL)).all('.note')).includes('Choose any line below to change it.'), 'a dictation shows nothing else');
  const findings = [findingOf('F1', 'added', 'T1', 'N3', 'This was not said.', [], 'remove', '')];
  for (const [state, open, times] of [['done', findings, 1], ['failed', findings, 0], ['failed', [], 0]]) {
    page.detail = finishedVisit({ check: { state, compared: false, typed: false, findings: open }, open: { findings: open.map(({ id }) => id) }, can_sign: false });
    await at(`#d/${DICTATION_ID}`);
    assert.equal(said(), times, `${state}, ${open.length}`);
  }
});

test('the steps of a visit are named as what is done with it, and the browser\'s tab says which one it is at, never whose visit it is', async t => {
  const page = await afterFinish(t);
  const own = page.one('title').text;
  const title = words => `${words} - ${own}`;
  assert.deepEqual([own, doc.title], ['QuillMD Dictation Studio', title('Ready to review')]);
  const steps = async (state, job, more = {}) => {
    page.detail = visitAt(state, job, more);
    await at(`#d/${DICTATION_ID}`);
    return [page.one('#statusWords').text, ...textsOf(page.all('.steps li'))];
  };
  const down = 'Writing down what was said';
  const which = 'Working out what kind of document this is';
  const write = 'Writing the note';
  const check = 'Checking it against what was said';
  const last = 'Correcting it, if needed';
  assert.deepEqual(await steps('transcribing', 'transcribe', { transcript: NO_TALK }), [down, `${down} Now`, which, write, check, last]);
  // told once, and a read that finds the same step again draws nothing
  const { filled } = page.at('#main');
  assert.deepEqual([doc.title, page.one('#status').text], [title(down), down]);
  page.at('#status').textContent = '';
  timers.advance(3000);
  await settle(20);
  assert.deepEqual([page.at('#main').filled, page.one('#status').text], [filled, '']);
  assert.deepEqual(await steps('transcribing', 'transcribe', { transcript: NO_TALK, choose_mode: 'doctor' }), [down, `${down} Now`, write, check, last]);
  assert.deepEqual(await steps('writing', 'pick_type'), [which, `${down} Done`, `${which} Now`, write, check, last]);
  assert.deepEqual(await steps('writing', 'write_note', { choose_mode: 'doctor' }), [write, `${down} Done`, `${write} Now`, check, last]);
  assert.deepEqual(await steps('writing', 'check_note'), [check, `${down} Done`, `${which} Done`, `${write} Done`, `${check} Now`, last]);
  assert.equal(doc.title, title(check));
  assert.equal((await steps('writing', 'fix_note'))[0], 'Correcting it', 'said only while it is done');
  assert.equal((await steps('writing', '', {}))[0], which, 'the first step after the talk while the next is not begun');
  const { review } = finishedVisit({ asked: 'Move the plan up' });
  assert.deepEqual(await steps('writing', 'fix_note', { review }), ['Making your change', 'Making your change Now', check]);
  assert.match(page.one('#main .note').text, /start the next visit meanwhile\.$/);
  // told once to a screen reader, and by the tab, as it goes on
  page.detail = visitAt('writing', 'write_note');
  timers.advance(3000);
  await settle(20);
  assert.deepEqual([page.one('#status').text, doc.title], [write, title(write)]);
  for (const [detail, words] of [[visitAt('failed', 'write_note', { failure_kind: 'busy' }), 'Needs your action'],
    [visitAt('choosing', 'pick_type', { template: NO_KIND }), 'Choose the kind of document']]) {
    page.detail = detail;
    await at(`#d/${DICTATION_ID}`);
    assert.equal(doc.title, title(words));
  }
  await at('');
  assert.equal(doc.title, own, 'the page\'s own again');
  page.detail = needsYou();
  await at(`#d/${DICTATION_ID}`);
  assert.equal(doc.title, own, 'a dictation\'s tab is what it was');
  page.detail = finishedVisit();
  await at('');
  await at(`#d/${DICTATION_ID}`);
  doc.title = `Recording - ${doc.title}`;  // the sign of a visit that records, put there before its screen is drawn
  await at('');
  assert.equal(doc.title, title('Recording'), 'another\'s sign stays, and the step is not left behind it');
});

test('while a visit\'s note is written its conversation can be read, and the read every three seconds touches nothing of it', async t => {
  const page = await afterFinish(t, visitAt('writing', 'write_note'));
  assert.deepEqual([page.asked('/words').length, page.at('#conversationBack').hidden], [0, true], 'there is no note to go back to yet');
  await page.act('#conversationOpen');
  await page.act(`#conversation ${doing('play-line', { label: 'S1' })}`);
  const [main, place] = [page.at('#main'), page.at('#conversationLines')];
  const lines = page.all('#conversationLines li');
  page.at('#said-S2').focus();
  place.scrollTop = 300;
  const still = () => [main.filled, place.filled, place.scrollTop, doc.activeElement.id,
    page.all('#conversationLines li').every((line, at) => line === lines[at])];
  const before = still();
  for (let read = 0; read < 3; read++) {
    timers.advance(3000);
    await settle(20);
  }
  assert.deepEqual(still(), before);
  assert.equal(reads(), 4, 'it was read three times more');
  page.press(`#conversation ${doing('play-line', { label: 'S1' })}`);
  assert.deepEqual([SampleContext.made.length, SampleContext.made[0].stops, page.asked('/audio?part=')], [1, 1, ['0']],
    'the sound plays on, and is not fetched again');
  page.at('#said-S2').focus();
  page.detail = visitAt('writing', 'check_note');
  timers.advance(3000);
  await settle(20);
  assert.deepEqual(still(), [before[0] + 1, ...before.slice(1)], 'the next step is drawn, and nothing else');
  page.detail = finishedVisit();
  timers.advance(3000);
  await settle(20);
  assert.deepEqual([page.one('h1').attr('id'), page.at('#conversationBack').hidden], ['noteTitle', false]);
  assert.deepEqual(still().slice(1), before.slice(1), 'nor is it closed when the note is there');
  // a read that nobody asked for leaves an open editor as the doctor is typing in it
  await page.act(doing('show-said'));
  await page.act(doing('edit', { what: 'line', id: 'N1' }));
  const typing = main.filled;
  D.onInput({ target: Object.assign(page.at('#edit0'), { value: 'Epigastric burn' }) });
  await D.openDictation(DICTATION_ID, { poll: true });
  await settle(20);
  assert.deepEqual([main.filled, page.at('#edit0').value], [typing, 'Epigastric burn']);
  // and what comes for the quotes meanwhile is drawn in their own places
  Object.assign(D.page.conversation, { digest: '', lines: null });
  D.drawConversation();
  await settle(20);
  assert.deepEqual([main.filled, page.at('#edit0').value, page.under('N2').length], [typing, 'Epigastric burn', 3]);
});

test('what was typed over a line of a note that was written anew meanwhile is said, and never put to the line that has its number now', async t => {
  const page = await afterFinish(t);
  for (const made of [finishedVisit, needsYou]) {
    for (const [draft, words, said] of [[2, ['Typed by the doctor.'], ''], [3, [], `${D.EDIT_LOST_TEXT} “Typed by the doctor.”`]]) {
      page.detail = made();
      await at(`#d/${DICTATION_ID}`);
      await page.act('#line-N1');
      D.onInput({ target: Object.assign(page.at('#edit0'), { value: 'Typed by the doctor.' }) });
      await at('');
      page.detail.review.draft = draft;
      await at(`#d/${DICTATION_ID}`);
      assert.deepEqual([textsOf(page.all('#edit0')), page.one('#noteError').text], [words, said], `${made.name}, draft ${draft}`);
      if (words.length) await page.act(doing('cancel-edit'));
      await at('');
    }
  }
});

test('the day of the visit is offered as its date of service under a name of its own, and a value that was heard as one that was heard', async t => {
  const page = await afterFinish(t);
  const field = (heard, more = {}) => ({ name: 'date_of_service', label: 'Date of service', value: '', shown: '', required: true, problem: 'empty',
    heard, heard_shown: '14 Jan 2027', ...more });
  const row = async (each, more) => {
    page.detail = finishedVisit({ fields: [each], can_sign: false, open: { fields: ['date_of_service'] } }, more);
    await at(`#d/${DICTATION_ID}`);
    return page.one('.heard').text;
  };
  assert.equal(await row(field('2027-01-14')), 'Heard: 14 Jan 2027 Use it');
  assert.equal(await row(field('2027-01-14', { heard_day: true }), { times: {} }), 'The day of this visit: 14 Jan 2027 Use it');
  assert.equal(await row(field('2027-01-14', { heard_day: true })), 'The day of this visit: 14 Jan 2027, 9:02 PM PST Use it', 'the clock it is the day by');
  assert.deepEqual(misfits(page.detail.review, CONTRACT.types.review), []);
  assert.equal(page.one(doing('use-heard')).attr('aria-label'), 'Use it: 14 Jan 2027', 'the day alone is entered');
  await page.act(doing('use-heard'));
  assert.deepEqual(sent(), [['note', { draft: 2, revision: 5, op: { op: 'field', field: 'date_of_service', value: '2027-01-14' } }]]);
});

test('the list names a visit by its kind, its patient as typed, its day and its length, and the one still to be finished comes first', async t => {
  const page = await afterFinish(t);
  const row = (id, state, more = {}) => ({ id, state, failure_kind: '', recorded_as: 'visit', template: NO_KIND, adds_to: null, addenda: [],
    times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: '' }, visit: { patient: '', ms: 1260000 }, ...more });
  const plain = { recorded_as: 'dictation', visit: undefined };
  const ids = Array.from({ length: 9 }, (_, at) => `00000000-0000-4000-8000-00000000000${at}`);
  const nameless = ms => ({ visit: { patient: '', ms } });
  page.rows = [row(ids[0], 'review', { template: OFFICE, visit: { patient: 'ZZPATIENTZZ <b>', ms: 61000 } }), row(ids[1], 'recording', plain),
    row(ids[2], 'transcribing'), row(ids[3], 'writing', nameless(0)), row(ids[4], 'recording', nameless(45000)),
    row(ids[5], 'failed'), row(ids[6], 'transcribed'), row(ids[7], 'choosing'),
    row(ids[8], 'signed', { template: OFFICE })].map(each => JSON.parse(JSON.stringify(each)));
  const list = { dictations: page.rows, more: false, held: false, print_name: { set: false, name: null, printable: false } };
  assert.deepEqual(misfits(list, route('list').answer), []);
  await at('');
  const day = '14 Jan 2027, 9:02 PM PST';
  assert.deepEqual(textsOf(page.all('.row')), [
    `Visit No name typed${day} 45 secondsNot finished: open it and press Finish to have the note written.`,
    `Office visit ZZPATIENTZZ <b>${day} 1 minuteReady to review`,
    `Dictation${day}Recording, not finished`,
    `Visit No name typed${day} 21 minutesWriting down what was said`,
    `Visit No name typed${day}Writing the note`,
    `Visit No name typed${day} 21 minutesNeeds your action`,
    `Visit No name typed${day} 21 minutesNeeds your action`,
    `Visit No name typed${day} 21 minutesChoose the kind of document`,
    `Office visit No name typed${day} 21 minutesSigned`]);
});

test('the list asks for Finish only where it was not pressed: once it was, the row says that the rest is being sent, until it is or is refused', async () => {
  const asks = 'Not finished: open it and press Finish to have the note written.';
  for (const refused of [false, true]) {
    const flow = await visiting();
    const row = () => ({ id: flow.id, state: flow.state, failure_kind: '', recorded_as: 'visit', template: NO_KIND, adds_to: null, addenda: [],
      times: { started: STARTED, signed: null, deletion: '' }, visit: { patient: '', ms: 6000 } });
    let answers = { segments: NO_ANSWER };
    flow.answer = (url, method) => {
      if (url === '/api/dictations' && method === 'GET') return { status: 200, body: { dictations: [row()], more: false, held: false } };
      const answer = answers[url.split('/').pop()];
      if (answer && url.endsWith('/finish')) flow.state = 'transcribing';  // taken, and its answer lost
      return answer;
    };
    const said = () => [D.page.screen, [...D.page.visits.values()][0]?.state, flow.one('.row-state').text];
    const listed = async () => {
      await at('');
      await flow.press('visit-leave');
      await at(hash.value);
      return said();
    };
    await flow.start();
    await flow.room(5000);
    await flow.press('visit-pause');
    assert.deepEqual(await listed(), ['list', 'paused', asks]);
    await at(`#d/${flow.id}`);
    await flow.press('visit-finish');
    assert.deepEqual(await listed(), ['list', 'sending', 'Finished. What is left of it is being sent: keep this page open.']);
    answers = refused ? { segments: CONFLICT } : { finish: NO_ANSWER };
    await flow.room(31000);
    if (refused) {
      assert.deepEqual([...said(), flow.said('listError')], ['list', undefined, asks, `${D.WENT_ON.get(CONTRACT.sentences.segment_conflict)} ${D.VISIT_LOST_TEXT}`]);
    } else {
      await D.showList();
      assert.deepEqual(said(), ['list', 'sending', 'Writing down what was said'], 'the server has all of it, and knows more than this page');
      answers = {};
      await flow.room(31000);
      assert.deepEqual(said(), ['list', undefined, 'Writing down what was said']);
      flow.whole();
    }
    D.endAll('test');
  }
});

test('the row of a visit of which no sound has arrived says what can be done with it: there is no Finish yet, and it may be recording elsewhere', async () => {
  const flow = await visiting({ stored: {} });
  const row = () => flow.one('.row-state').text;
  for (const [held, buttons] of [[false, ['Resume', 'Discard']], [true, ['Resume', 'Your dictations']]]) {
    flow.legal = held;
    await at('');
    assert.equal(row(), 'No sound has arrived yet. Open it, unless it is still open on another device.');
    await at(`#d/${DICTATION_ID}`);
    assert.deepEqual(flow.buttons(), buttons, 'and that is what stands there');
  }
  D.endAll('test');
  // sound of it that only this page has is sound
  const own = await visiting();
  await own.start();
  await own.room(5000);
  own.answer = url => (url.endsWith('/segments') ? NO_ANSWER : undefined);
  await own.press('visit-pause');
  await at('');
  await own.press('visit-leave');
  await at(hash.value);
  assert.equal(own.one('.row-state').text, 'Not finished: open it and press Finish to have the note written.');
  D.endAll('test');
});

test('the choosing and the failed screen of a visit show its conversation where there is one, and offer nobody to write it by hand', async t => {
  const page = await afterFinish(t, visitAt('choosing', 'pick_type', { template: NO_KIND }));
  assert.match(page.one('#main .note').text, /^We could not tell for certain from what was said\. It is written as the kind you choose\.$/);
  assert.deepEqual(page.buttons(), ['Your dictations', 'Discard', 'Write it']);
  assert.equal(page.all('#main .note').length, 1);
  await page.act('#conversationOpen');
  assert.deepEqual([page.conversation().length, page.at('#conversationBack').hidden], [5, true]);
  await page.act(`#conversation ${doing('play-line', { label: 'S1' })}`);
  assert.deepEqual(SampleContext.made[0].heard, [[0, 11200, 1, 16000]], 'and it can be heard');
  D.onInput({ target: Object.assign(page.at('#newType'), { value: 'gi.egd' }) });
  await page.act(doing('choose-type'));
  assert.deepEqual(sent(), [['choose-type', { template: 'gi.egd' }]]);
  page.detail = visitAt('failed', 'write_note', { failure_kind: 'busy' });
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual(page.conversation(), [], 'closed until it is opened');
  await page.act('#conversationOpen');
  assert.equal(page.conversation().length, 5);
  page.detail = visitAt('failed', 'transcribe', { failure_kind: 'busy', transcript: NO_TALK });
  await at(`#d/${DICTATION_ID}`);
  assert.equal(page.conversation(), null, 'nothing was written down yet');
});

test('a visit that an earlier release wrote down as a dictation can only be discarded, or read', async t => {
  const page = await afterFinish(t, visitAt('transcribed', 'transcribe', { template: NO_KIND }));
  assert.deepEqual([page.one('h1').text, page.one('.refusal').text, page.buttons()],
    ['Visit', 'This visit cannot be written any further. Dictate the note in a new dictation.', ['Your dictations', 'Discard']]);
  await page.act('#conversationOpen');
  assert.equal(page.conversation().length, 5);
  page.detail.held = true;
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual(page.buttons(), ['Your dictations'], 'or left, while the practice must keep all its records');
  // there the doctor may have confirmed what was said as if they had dictated it: that made it nobody's own words
  const { transcript } = finishedVisit();
  page.detail = visitAt('failed', 'write_note', { failure_kind: 'busy', transcript: { ...transcript, doctor: { text: 'Hello.', segments: [] } } });
  await at('');
  await at(`#d/${DICTATION_ID}`);
  assert.deepEqual(page.buttons(), ['Try again', 'New dictation', 'Your dictations', 'Discard']);
  assert.doesNotMatch(page.one('#main').text, /yourself/);
});

test('a signed visit shows neither its conversation nor its sound', async t => {
  const page = await afterFinish(t);
  await page.act(doing('show-said'));
  await page.act('#conversationOpen');
  await page.act(`#conversation ${doing('play-line', { label: 'S1' })}`);
  const { conversation } = D.page;
  const type = { id: OFFICE.id, name: OFFICE.name, kind: 'visit', coded: true };
  Object.assign(page.detail, { state: 'signed', files: { pdf: true, docx: true }, times: { started: '14 Jan 2027, 9:02 PM PST', ...SIGNED },
    review: { schema: 'dictation-review@1', dictation: DICTATION_ID, signed: true, signature: 'x', type } });
  assert.deepEqual(misfits(page.detail.review, CONTRACT.types.review_signed), []);
  page.scrolled = page.at('#conversationLines').getBoundingClientRect().top - 95;
  const { scrolled } = page;
  await D.openDictation(DICTATION_ID);
  await settle(20);
  assert.deepEqual([page.one('h1').text, page.conversation(), page.all('.said').length, page.all(doing('play-line')).length], ['Office visit', null, 0, 0]);
  assert.equal(page.scrolled, scrolled, 'nor is the window moved for what is gone');
  assert.ok(!/voice \d|stomach|conversation/i.test(page.one('body').text), 'none of it stands on the page');
  assert.ok(conversation && D.page.conversation === null && page.given.every(allZero) && SampleContext.made[0].state === 'closed');
  assert.match(page.one('#main').text, /The recording is deleted on 13 Feb 2027\./);
});

test('a visit that is gone, or is being discarded, is spoken of as a visit', async t => {
  const page = await afterFinish(t);
  page.answer = () => ({ hold: true });
  await page.act(doing('discard'));
  await page.act('#discardDialog [data-action="discard-go"]');
  await page.act('#conversationOpen');
  assert.deepEqual([page.conversation().length, page.at('#noteError').hidden], [5, true], 'what was said can be read while something is out');
  await page.act(doing('edit', { what: 'line', id: 'N1' }));
  assert.equal(page.one('#noteError').text, 'This visit is being discarded.');
  heldOut(url => url.endsWith('/discard')).release({ status: 404, body: { error: 'Not found.' } });
  await settle(20);
  assert.deepEqual([page.one('h1').text, page.one('#main p').text, page.conversation()], ['Visit removed', D.VISIT_GONE_TEXT, null]);
  page.detail = needsYou();
  await at(`#d/${DICTATION_ID}`);
  D.dictationGone(DICTATION_ID);
  assert.equal(page.one('h1').text, 'Dictation removed');
});

test('the Discard of a finished visit goes out again too, and its screen says that it is not deleted yet', async t => {
  const page = await afterFinish(t);
  const off = { status: 503, body: { error: 'x' } };
  const discards = () => page.asked('/discard').length;
  page.answer = () => ({ hold: true });
  await page.act(doing('discard'));
  await page.act('#discardDialog [data-action="discard-go"]');
  assert.deepEqual([page.told()[0], page.one('#main').attr('class')], ['This visit is being discarded.', 'main'], 'said, so nothing is dimmed');
  page.answer = url => (url.endsWith('/discard') ? off : undefined);
  heldOut(url => url.endsWith('/discard')).release(off);
  await settle(20);
  assert.deepEqual([page.told()[0], discards()], [D.NOT_DELETED_TEXT, 1]);
  await page.act(doing('edit', { what: 'line', id: 'N1' }));
  assert.equal(page.told()[0], 'This visit is being discarded.', 'nothing else is done with it');
  timers.advance(2000);
  await settle(20);
  assert.deepEqual([page.told()[0], discards()], [D.NOT_DELETED_TEXT, 2]);
  page.answer = () => ({ status: 200, body: { id: DICTATION_ID, discarded: true } });
  timers.advance(4000);
  await settle(20);
  assert.deepEqual([discards(), hash.value], [3, '']);
});

test('that a finished visit is not deleted yet is said once, on its own screen; its row goes from a list that is on the screen then', async t => {
  const lists = () => requests.filter(({ url }) => url === '/api/dictations').length;
  for (const screen of ['', '#new']) {
    const page = await afterFinish(t);
    page.answer = () => ({ status: 503, body: { error: 'x' } });
    await page.act(doing('discard'));
    await page.act('#discardDialog [data-action="discard-go"]');
    const [box, { filled }] = [page.at('#noteError'), page.at('#noteError')];
    timers.advance(2000);
    await settle(20);
    assert.deepEqual([page.asked('/discard').length, page.told()[0], box.filled], [2, D.NOT_DELETED_TEXT, filled], 'not at every try');
    await at(screen);
    const from = lists();
    timers.advance(4000);
    await settle(20);
    assert.deepEqual([page.asked('/discard').length, D.page.said], [3, ''], `${screen}: not on another screen`);
    page.answer = () => ({ status: 200, body: { id: DICTATION_ID, discarded: true } });
    timers.advance(8000);
    await settle(20);
    assert.deepEqual([page.asked('/discard').length, lists() - from, D.page.screen], [4, screen ? 0 : 1, screen ? 'dictate' : 'list'], screen);
    D.endAll('test');
  }
});

test('a finished visit whose Discard is refused no longer says that it is being discarded, and takes no word from another screen', async t => {
  const refusal = { status: 409, body: { error: CONTRACT.sentences.discard_on_hold } };
  const page = await afterFinish(t, visitAt('failed', 'write_note', { failure_kind: 'nothing' }));
  page.answer = () => refusal;
  await page.act(doing('discard'));
  await page.act('#discardDialog [data-action="discard-go"]');
  assert.equal(page.one('#failedError').text, refusal.body.error);
  await D.openDictation(DICTATION_ID, { poll: true });
  assert.doesNotMatch(page.one('#failedError').text, /being discarded/, 'nor as its screen is drawn again');
  page.answer = () => ({ hold: true });
  await page.act(doing('discard'));
  await page.act('#discardDialog [data-action="discard-go"]');
  page.detail = { ...needsYou(), id: OTHER_ID };
  await at(`#d/${OTHER_ID}`);
  D.page.said = 'Why something failed there.';
  const from = requests.length;
  heldOut(url => url.endsWith('/discard')).release(refusal);
  await settle(20);
  assert.deepEqual([D.page.said, D.page.notice, requests.slice(from)], ['Why something failed there.', refusal.body.error, []], 'nor is the list read there');
});

test('a dictation\'s Discard says nothing while it is out; answered, its row goes from the list, and a refusal is told on its own screen alone', async () => {
  const lists = () => requests.filter(({ url }) => url === '/api/dictations').length;
  for (const answer of [{ status: 200, body: { id: DICTATION_ID, discarded: true } }, { status: 409, body: { error: CONTRACT.sentences.discard_on_hold } }]) {
    const flow = await opened(signable());
    flow.answer = () => ({ hold: true });
    press(flow, doing('discard'));
    click({ action: 'discard-go' });
    await settle(20);
    assert.equal(flow.said(), '');
    await at('');
    const from = lists();
    heldOut(url => url.endsWith('/discard')).release(answer);
    await settle(20);
    assert.deepEqual([lists() - from, flow.said('listError'), D.page.notice || ''], [answer.status === 200 ? 1 : 0, '', ''], String(answer.status));
    D.endAll('test');
  }
});

test('a visit opened from the list that is gone, or cannot be read, is called a visit, and a dictation a dictation', async t => {
  const page = await afterFinish(t);
  const others = respond;
  const row = more => ({ id: OTHER_ID, state: 'review', failure_kind: '', template: OFFICE, times: { started: '14 Jan 2027, 9:02 PM PST' }, ...more });
  const opens = async (more, answer) => {
    page.rows = [row(more)];
    await at('');
    respond = (url, init) => (url === `/api/dictations/${OTHER_ID}` ? answer : others(url, init));
    await at(`#d/${OTHER_ID}`);
    respond = others;
    return [page.one('#main h1').text, page.one('#main p').text];
  };
  const away = { status: 503, body: { error: 'This could not be recorded. Try again.' } };
  const gone = { status: 404, body: { error: 'Not found.' } };
  const visit = { recorded_as: 'visit', visit: { patient: '', ms: 5 } };
  const lost = 'The server could not be reached. Check the connection and try again.';
  assert.deepEqual(await opens(visit, gone), ['Visit removed', D.VISIT_GONE_TEXT]);
  assert.deepEqual([await opens(visit, away), await opens(visit, 'offline')], [['Visit', away.body.error], ['Visit', lost]]);
  for (const recorded_as of ['dictation', undefined]) {
    assert.deepEqual(await opens({ recorded_as }, gone), ['Dictation removed', 'This dictation was discarded or deleted, so it is no longer here.']);
    assert.deepEqual(await opens({ recorded_as }, away), ['Dictation', away.body.error]);
  }
});

test('the warning before the sign-out speaks of no microphone and no button over a visit, and of both over a dictation', async t => {
  const page = await afterFinish(t);
  const warned = async detail => {
    page.detail = detail;
    await at(`#d/${DICTATION_ID}`);
    D.showIdleWarning(60000);
    const words = page.one('#idleText').text;
    D.hideIdleWarning();
    return words;
  };
  const off = 'You will be signed out after a while without activity. The microphone is off; press the button again when you are back.';
  for (const detail of [finishedVisit(), visitAt('writing', 'write_note'), visitAt('failed', 'transcribe', { failure_kind: 'busy', transcript: NO_TALK })]) {
    assert.equal(await warned(detail), 'You will be signed out after a while without activity.');
  }
  assert.equal(await warned(needsYou()), off);
  await warned(finishedVisit());
  await at('#new');
  D.showIdleWarning(60000);
  assert.equal(page.one('#idleText').text, off, 'nor is a new dictation taken for the visit that was open before it');
  D.hideIdleWarning();
});

test('an addendum to a visit\'s note is dictated, and its screens speak of a dictation', async t => {
  const page = await afterFinish(t, { ...addendum(), recorded_as: 'dictation', agreed: null });
  assert.deepEqual([page.one('#checkDone').text, page.conversation(), page.all(doing('show-said')).length], ['Checked against your words.', null, 0]);
  await page.act('#rewrite-again');
  assert.deepEqual(page.buttons('.panel'), ['Write it', 'Write it yourself', 'Keep this one']);
});

// --- a dictation: its own way where the page chooses between it and a visit ---
test('a dictation\'s Finish is out until it is answered, however long that takes, with a microphone and without one', async t => {
  const { fetch } = D.env;
  t.after(() => { D.env.fetch = fetch; });
  for (const refused of [false, true]) {
    const { screen, row } = await storedScreen({ refused });
    D.env.fetch = (url, init) => new Promise((answered, failed) => {  // a request given up fails as a browser's does
      init.signal?.addEventListener('abort', () => failed(new DOMException('given up', 'AbortError')));
      fakeFetch(url, init).then(answered, failed);
    });
    model.hold = url => (url.endsWith('/finish') ? 'before' : false);
    assert.equal(Boolean(D.page.recorder), !refused);
    const pressed = D.finishDictation();
    await settle(20);
    timers.advance(10 * D.GIVE_UP_MS);
    await settle(20);
    assert.deepEqual([screen.els['#dictateError'].textContent, screen.els['#finishButton'].disabled], ['', true], 'no answer is not called a loss');
    letGo();
    await pressed;
    assert.deepEqual([row.state, hash.value, requests.filter(({ url }) => url.endsWith('/finish')).length], ['transcribing', '', 1]);
    D.endAll('test');
  }
});

test('opened after a visit, a dictation shows none of its words over the open points and before a Discard, nor its button once it failed', async t => {
  const page = await afterFinish(t);
  const findings = [findingOf('F1', 'added', 'T1', 'N3', 'This was not said.', [], 'remove', '')];
  const visit = finishedVisit({ check: { state: 'done', compared: false, typed: false, findings }, open: { findings: ['F1'] }, can_sign: false });
  const shown = async detail => {
    page.detail = detail;
    await at(`#d/${DICTATION_ID}`);
    const points = [page.one('#checkTitle').text, page.one('#main').text.includes(D.AI_WROTE_TEXT)];
    await page.act(doing('discard'));
    const asked = page.one('#discardText').text;
    page.detail = { ...detail, state: 'failed', failure_kind: 'busy', review: null, transcript: NO_TALK };
    await at(`#d/${DICTATION_ID}`);
    return [...points, asked, page.all(doing('new')).length];
  };
  assert.deepEqual(await shown(visit), ['Please check', true, D.VISIT_DISCARD_TEXT, 1]);
  assert.deepEqual(await shown(needsYou()), ['Please check', false, D.DISCARD_TEXT, 0]);
});

test('the sound of a dictation is let go of once its words are confirmed', async t => {
  const machine = { text: 'Reached.', sha256: TALK, segments: [], words: [machineWord(0, 'Reached.', 100, 300)] };
  const page = await afterFinish(t, { ...needsYou(), state: 'transcribed', review: null, transcript: { machine, doctor: null, machine_sha256: TALK } });
  await page.act(doing('play-all'));
  const { context, buffer } = D.page.player;
  const now = () => [D.page.screen, Boolean(D.page.player), context.state, allZero(buffer.getChannelData(0))];
  assert.deepEqual(now(), ['words', true, 'running', false]);
  page.answer = () => ({ status: 201, body: { id: DICTATION_ID, state: page.detail.state = 'writing' } });
  await page.act(doing('confirm-words'));
  assert.deepEqual(now(), ['status', false, 'closed', true]);
});

test('the list a hand opens is asked for as something the doctor did, which keeps them signed in, and what the page reads by itself is not', async t => {
  const page = await afterFinish(t, needsYou());
  page.rows = [{ ...needsYou(), state: 'writing' }];
  const from = requests.length;
  await at('');
  assert.deepEqual(askedSince(from), ['/api/dictations ']);
  timers.advance(3000);  // the row is still being written: the page looks again
  await settle(20);
  assert.deepEqual(askedSince(from), ['/api/dictations ', '/api/dictations poll']);
});

test('a dictation is told of in its own words while it is written, before it is written anew, in what was not said, where its kind is asked for, and when it failed for a reason this page does not know', () => {
  const drawn = (state, more) => ({ ...needsYou(), state, review: null, ...more });
  const first = (view, selector) => dom(view).one(selector).text;
  D.page.rewriting = 'again';
  const review = dom(D.reviewView(signable({ not_said: ['The withdrawal time'] }), SHELL));
  D.page.rewriting = '';
  const failed = dom(D.failedView(drawn('failed', { failure_kind: 'of a later release', transcript: { machine: null, doctor: null } }), SHELL));
  assert.deepEqual([first(D.statusView(drawn('writing'), ''), '.note'), review.one('#rewritePanel p').text, review.one('#notSaidTitle').text,
    first(D.chooseView(drawn('choosing', { template: { id: '', version: 0, name: '' } }), SHELL), '.note'), failed.one('.refusal').text],
  ['This goes on by itself. You may leave this page, or start the next dictation meanwhile.',
    'It is written anew from your words. The changes you made to this one are lost.', 'You did not say',
    'We could not tell for certain from what you said. It is written as the kind you choose.',
    'This recording could not be transcribed. Record it again.']);
  assert.deepEqual(failed.all('button').map(each => each.attr('data-action')), ['list', 'discard'], 'and Try again is not offered');
});

// --- a visit: sound that comes late, a second microphone, the last piece, a long silence, its tones, its row in the list ---
// The page stands still while its audio thread goes on: what that heard comes late, all at once, and says when it was heard.
async function heldUp(meanwhile) {
  const { port } = FakeNode.made.at(-1);
  const [{ onmessage }, waiting, late] = [port, timers.list, []];
  port.onmessage = message => late.push(message);
  timers.list = [];
  await meanwhile();
  port.onmessage = onmessage;
  timers.list.push(...waiting.map(timer => Object.assign(timer, { at: Math.max(timer.at, clock.wall) })));
  for (const message of late) onmessage(message);
}

test('a page held up while the audio thread goes on has lost nothing: what comes late, all at once, says when it was heard', async () => {
  for (const ms of [3000, 90000]) {
    const flow = await visiting();
    await flow.start();
    await flow.room(10000);
    await heldUp(() => flow.room(ms));
    await flow.room(5000);
    assert.deepEqual([flow.sign(), /not recorded/.test(flow.lines()), flow.tones()], ['Recording', false, []], `${ms / 1000} seconds`);
    await flow.press('visit-pause');
    assert.deepEqual(gaps(flow), ['']);
    flow.whole();
    D.endAll('test');
  }
});

test('a microphone that goes while the page is held up, and one that then gives nothing but zeros: both count from the last sound', async () => {
  let flow = await visiting();
  await flow.start();
  await flow.room(20000);
  await heldUp(async () => {
    await flow.room(2000);
    await flow.room(28000, { thread: false });
  });
  unplug('ended');  // the browser tells it once the page is free
  await flow.room(1000);
  await plug();
  await flow.room(3000);
  await flow.press('visit-pause');
  assert.match(gaps(flow)[1], /^lost:(?:29|3[01])$/);
  D.endAll('test');

  flow = await visiting();
  await flow.start();
  await flow.room(20000);
  await heldUp(async () => {
    await flow.room(1000);
    await flow.room(49000, { zeros: true });
  });
  await flow.room(15000, { zeros: true });
  assert.equal(flow.sign(), 'Paused - not recording', 'a minute of zeros, most of it while the page stood still');
  D.endAll('test');
});

test('after a Resume on another microphone it is that one which is asked for again, and which goes on by itself', async () => {
  const flow = await visiting();
  await flow.start();
  await flow.press('visit-pause');
  await plug('another');
  await flow.press('visit-resume');
  await flow.room(3000);
  unplug('ended');
  await plug('another');
  await flow.room(3000);
  assert.deepEqual([flow.sign(), media.asks.at(-1).deviceId], ['Recording', { exact: 'another' }]);
  D.endAll('test');
});

test('a visit whose pieces run out while it records is full: it says so, and offers its Finish', async () => {
  const flow = await visiting({ shell: { pieces: 1 } });
  await flow.start();
  await flow.room(16000);
  assert.deepEqual([flow.sign(), flow.buttons()], ['The recording is full', ['Finish', 'Discard']]);
  await flow.press('visit-finish');
  assert.deepEqual([flow.state, flow.pieces.length, flow.problems], ['transcribing', 1, []]);
  D.endAll('test');
});

test('the level goes up and down with the talk; who goes on in silence is asked again only after five minutes more of it', async () => {
  const flow = await visiting();
  await flow.start();
  const levels = [];
  for (let second = 0; second < 5; second++) {
    await flow.room(1000);
    levels.push(Number(flow.one('#visitLevel').attr('value')));
  }
  assert.ok(Math.max(...levels) - Math.min(...levels) > 20, levels.join());
  const asked = async ms => {
    await flow.room(ms, { step: 500, talk: false });
    return Boolean(flow.one('.notice'));
  };
  assert.equal(await asked(310000), true);
  press(flow, doing('visit-here'));
  assert.deepEqual([await asked(290000), await asked(20000), flow.sign()], [false, true, 'Recording']);
  D.endAll('test');
});

test('where a browser lets a page sound only from a press on, a loss is heard after Start and after the Resume of a visit opened again', async t => {
  const { onClick } = D;
  t.after(() => { D.onClick = onClick; });
  D.onClick = event => {  // an engine starts if the press itself asks for it, and at no other time
    VisitContext.silent = false;
    onClick(event);
    setImmediate(() => { VisitContext.silent = true; });
  };
  const flow = await visiting({ silent: true });
  const heard = async () => {
    await flow.room(3000);
    const since = clock.wall;
    unplug('ended');
    await flow.room(1000);
    return [flow.sign(), flow.tones(since)];
  };
  await flow.start();
  assert.deepEqual(await heard(), ['NOT RECORDING', ['0 loud']]);
  await plug();
  await flow.press('visit-pause');
  await at('');
  await at(`#d/${flow.id}`);
  await flow.press('visit-resume');
  assert.deepEqual(await heard(), ['NOT RECORDING', ['0 loud']]);
  D.endAll('test');
});

test('a Finish answered while the doctor is on the list changes the row there by itself', async () => {
  const flow = await visiting();
  let away = true;
  flow.answer = url => (url.endsWith('/finish') && away ? 'offline' : undefined);
  await flow.start();
  await flow.press('visit-pause');
  await flow.press('visit-finish');
  await at('');
  await flow.press('visit-leave');
  await at(hash.value);
  const row = () => [D.page.screen, flow.state, flow.one('.row-state').text];
  assert.deepEqual(row(), ['list', 'recording', 'Finished. What is left of it is being sent: keep this page open.']);
  away = false;
  await flow.room(31000);
  assert.deepEqual(row(), ['list', 'transcribing', 'Writing down what was said']);
  D.endAll('test');
});

test('in a pause nobody is told to press Pause before the sign-in ends; nearly two minutes lost are told as two', async () => {
  const flow = await visiting({ cap: 700, shell: { seconds: 300 } });
  await flow.start();
  await slept(flow, 59000);
  await slept(flow, 59000);
  assert.match(flow.lines(), /Press Pause before that.*2 minutes of this visit were not recorded\.$/);
  await flow.press('visit-pause');
  assert.equal(flow.lines(), '2 minutes of this visit were not recorded.');
  D.endAll('test');
});

test('in a conversation of more than nine lines, too, the line that was pressed is the one that is played', async t => {
  const page = await afterFinish(t);
  page.words = () => talked({ lines: Array.from({ length: 12 }, (_, i) => talkLine(`S${i + 1}`, 1, `Line ${i + 1}.`, 200 * i, 200 * i + 100)) });
  await page.act(doing('conversation'));
  await page.act(`#conversation ${doing('play-line', { label: 'S10' })}`);
  assert.deepEqual(SampleContext.made[0].heard, [[20800, 38400, 1, 16000]]);
});

// The styles of this part, [selector without its pseudo-classes, style].
function visitStyles() {
  const css = fs.readFileSync(path.join(STATIC, 'dictation.css'), 'utf8').split(/\/\* (?:the end of )?a visit after its Finish/)[1];
  const plainly = selector => selector.replace(/:not\((?:[^()]|\([^()]*\))*\)|:[a-z-]+/g, '').trim();
  return [...css.replace(/^.*?\*\/|\/\*[\s\S]*?\*\//g, '').matchAll(/([^{}]+)\{([^{}]*)\}/g)]
    .flatMap(([, selectors, style]) => selectors.split(',').map(selector => [plainly(selector), style]));
}

test('the styles of a finished visit touch nothing that a dictation shows, and hide nothing that may hold the focus', () => {
  const screens = [...[crowded(), needsYou()].flatMap(detail => everyScreen(detail, SHELL)), PAGE_HTML].map(html => dom(`<main class="main">${html}</main>`));
  assert.ok(screens.some(screen => screen.one('.paper .said .link')), 'a dictation too shows what was said, in the paper while its line is edited');
  assert.ok(visitStyles().length > 15);
  for (const [selector, style] of visitStyles()) {
    assert.ok(!screens.some(screen => screen.one(selector)), selector);
    assert.doesNotMatch(style, /display:none|visibility:hidden/, selector);
  }
});

// Every screen of a finished visit, as the page draws it with everything on it that can be opened: its words, the names of its
// controls, the choices of its lists and the browser's tab.
async function everyVisitScreen(page) {
  const shown = [];
  const idle = new Set(visitStyles().map(([selector]) => selector));
  const words = [...page.root.walk()].filter(el => el.tag === 'body')[0];
  const keep = where => {
    shown.push([where, [doc.title, words.text, ...[...words.walk()].flatMap(el => ['aria-label', 'label'].map(name => el.attr(name) || ''))].join(' \n ')]);
    for (const selector of idle) if (page.one(selector)) idle.delete(selector);
  };
  const open = async (where, detail) => {
    page.detail = detail;
    await at(`#d/${DICTATION_ID}`);
    if (page.one('#conversationOpen')) await page.act('#conversationOpen');
    keep(where);
  };
  const kinds = [...Object.keys(D.VISIT_NOTE_FAILURES), 'storage', 'one-nobody-knows'];
  const breaks = [talkBreak(1, 'paused', 240, 200), talkBreak(1, 'lost', 125, 200), talkBreak(3, 'unread', 600, 1900)];
  const talk = { ...finishedVisit().transcript, breaks };
  page.words = () => talked({ breaks });
  for (const job of ['transcribe', 'pick_type', 'write_note', 'check_note', 'fix_note']) {
    const { processing } = visitAt('writing', job);
    for (const [state, transcript] of [['transcribing', NO_TALK], ['writing', talk]]) {
      await open(`${state} ${job}`, visitAt(state, job, { transcript, processing: { ...processing, responding: false } }));
    }
    await open(`change ${job}`, visitAt('writing', job, { review: finishedVisit({ asked: 'Move the plan up' }).review }));
  }
  for (const failure_kind of kinds) {
    for (const template of [NO_KIND, finishedVisit().template]) {
      await open(`failed ${failure_kind} before`, visitAt('failed', 'transcribe', { failure_kind, transcript: NO_TALK, template }));
      await open(`failed ${failure_kind} after`, visitAt('failed', 'write_note', { failure_kind, transcript: talk, template }));
    }
    for (const job of ['write_note', 'check_note', 'fix_note']) {
      for (const state of ['done', 'failed']) {
        const review = { asked: 'Move the plan up', check: { state, compared: false, typed: false, findings: [] }, open: { check: ['none'] }, can_sign: false };
        await open(`review ${job} ${failure_kind} ${state}`, finishedVisit(review, { failure_kind, transcript: talk, ...stepOf(job, 'failed') }));
        await page.act('#rewrite-again');
        keep(`review ${job} ${failure_kind} ${state}, written again`);
      }
    }
  }
  await open('transcribed', visitAt('transcribed', 'transcribe', { template: NO_KIND }));
  await open('choosing', visitAt('choosing', 'pick_type', { template: NO_KIND }));
  const crowd = crowded().review;
  const findings = crowd.check.findings.map(finding => ({ ...finding, note: 'Is this so?' }));  // the checking agent's own words
  for (const type of [OFFICE_VISIT, { ...OFFICE_VISIT, sure: false }]) {
    const { note, voices } = finishedVisit().review;
    note.sections[0].lines[0].by = 'doctor';
    await open('review', finishedVisit({ ...crowd, asked: '', type, note, voices, check: { ...crowd.check, findings, compared: true } }, { transcript: talk }));
    for (const selector of [doing('show-said'), '#rewrite-other', doing('rewrite', { as: '' }), doing('edit', { what: 'line', id: 'N1' }), doing('cancel-edit'),
      '#field-patient', doing('cancel-edit'),
      doing('edit', { what: 'line', id: 'N5' }), doing('save-edit')]) {
      await page.act(selector);
      keep(`review, ${selector}`);
    }
  }
  await open('review, to sign', finishedVisit());
  await page.act('#signButton');
  keep('sign');
  page.words = () => ({ status: 503, body: { error: 'This could not be recorded. Try again.' } });
  const unclear = findingOf('F1', 'unclear', 'T1', 'N1', 'Which one?', ['S2'], '', '');
  await open('no conversation', finishedVisit({ check: { state: 'done', compared: false, typed: false, findings: [unclear] } }));
  for (const coded of [true, false]) {
    await open('signed', finishedVisit({ type: { ...OFFICE_VISIT, coded } }, { state: 'signed', times: { started: 'now', ...SIGNED } }));
  }
  D.showIdleWarning(60000);
  keep('the warning before the sign-out');
  D.hideIdleWarning();
  page.rows = ['recording', 'transcribing', 'transcribed', 'writing', 'review', 'signed', 'failed', 'choosing'].map((state, at) =>
    ({ ...finishedVisit({}, { state }), id: `00000000-0000-4000-8000-00000000000${at}`, visit: { patient: '', ms: 5 } }));
  await at('');
  keep('the list');
  assert.deepEqual([...idle], [], 'each of the styles meets something that a visit shows');
  return shown;
}

test('no screen of a finished visit, each failed one among them, says what is true of a dictation alone', async t => {
  const page = await afterFinish(t);
  const shown = await everyVisitScreen(page);
  D.dictationGone(DICTATION_ID);
  shown.push(['texts', [D.VISIT_GONE_TEXT, D.VISIT_OVER_TEXT, ...Object.values(D.VISIT_LIMIT_REACHED)].join(' ')]);
  assert.ok(shown.length > 180 && new Set(shown.map(([, words]) => words)).size > 90, `${shown.length} screens were drawn`);
  for (const [where, words] of shown) {
    assert.doesNotMatch(words, /\bhold|press and|press the button|microphone|fifteen|15 minutes/i, where);
    assert.doesNotMatch(words, /your words|you said|you say|you did not say|dictated|record it again|write it yourself/i, where);
    // the word itself stands only where a new dictation, the list of them or the product's own name is spoken of
    const left = words.replace(/new dictation|Your dictations|Dictation Studio|the dictation service|CPT Studio/gi, '');
    assert.doesNotMatch(left, /dictation/i, `${where}: ${left.slice(Math.max(0, left.search(/dictation/i) - 60)).slice(0, 120)}`);
    assert.doesNotMatch(words, /\b(job|draft|revision|findings?|payload|template|agent|server's|model|refusal|transcript)\b|\u2014|undefined|null|NaN|\[object/i, where);
  }
  for (const drawn of [D.VISIT_NOTE_FAILURES.nothing[0], 'voice 2 (patient)', 'You changed this line.']) {
    assert.ok(shown.some(([, words]) => words.includes(drawn)), drawn);
  }
});
