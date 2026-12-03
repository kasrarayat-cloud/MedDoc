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
function fakeFetch(url, init = {}) {
  const body = init.body instanceof Uint8Array ? Uint8Array.from(init.body) : init.body;
  requests.push({ url, method: init.method || 'GET', headers: { ...(init.headers || {}) }, body });
  const answer = respond(url, init, requests.length) || {};
  if (answer === 'offline' || answer.offline) return Promise.reject(new TypeError('Failed to fetch'));
  const status = answer.status ?? 200;
  const json = answer.html ? false : true;
  return Promise.resolve({
    status, ok: status >= 200 && status < 300, redirected: false, url,
    headers: { get: name => (String(name).toLowerCase() === 'content-type' ? (json ? 'application/json' : 'text/html; charset=utf-8') : null) },
    json: async () => (answer.body === undefined ? {} : answer.body),
    arrayBuffer: async () => (answer.bytes ? answer.bytes.slice().buffer : new ArrayBuffer(0)),
  });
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
  tracks: [], asked: null,
  async getUserMedia(constraints) {
    media.asked = constraints;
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
    timer: 0, channel: null, gone: false, started: false, session: TAG, capClosed: 0, held: 0, warned: false });
  Object.assign(D.page, { shell: SHELL, screen: '', dictation: null, dictationId: '', recorder: null, player: null,
    leaving: false, outdated: false, poll: 0, editing: null, ask: null, startKey: '', starting: null, editingName: false,
    printName: SHELL.printName, chosen: '', plays: 0, words: [], resume: null });
  timers.list = [];
  requests.length = 0;
  storageLog.length = 0;
  assigned.length = 0;
  listeners.length = 0;
  media.tracks = [];
  FakeNode.made = [];
  FakeContext.made = [];
  FakeContext.rate = 48000;
  FakeContext.failModule = false;
  channelImpl = null;
  doc = null;
  hash.value = '';
  respond = () => ({ status: 200, body: {} });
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
  D.page.recorder = recorder;
  D.page.screen = 'dictate';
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
  D.page.recorder = recorder;
  D.page.screen = 'dictate';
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
    D.page.recorder = recorder;
    D.page.screen = 'dictate';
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
    schema: 'dictation-review@1', dictation: DICTATION_ID, draft: 7, signed: false, readable: true, reason: '',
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
        decided: false, decision: '', choices: [{ choice: 'put_back', label: 'Keep both' }, { choice: 'leave_out', label: 'Keep the printed one' },
          { choice: 'keep_this_one', label: 'Keep this one' }],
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
  assert.match(e2, />Keep this one</);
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

test("every act the page sends is lane N's: {draft, op}, a choice's op exactly as the server gave it", async () => {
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
    { draft: 7, op: { op: 'decide', start: 12, end: 13, choice: 'put_back', sentence: 's1' } });
  assert.deepEqual(await sent({ action: 'decide', entry: '20:21', choice: 'keep_this_one' }),
    { draft: 7, op: { op: 'decide', start: 20, end: 21, choice: 'keep_this_one' } });
  assert.deepEqual(await sent({ action: 'answer', item: 'fact:sedation_time:', choice: 'not_done' }),
    { draft: 7, op: { op: 'fact', fact: 'sedation_time', item: '', answer: 'not_done' } });
  assert.deepEqual(await sent({ action: 'answer', item: 'fact:sedation_time:', choice: 'sedation_elsewhere' }),
    { draft: 7, op: { op: 'fact', fact: 'sedation_time', item: '', answer: 'sedation_elsewhere' } });
  assert.deepEqual(await sent({ action: 'answer', item: 'fact:sedation_time:', choice: 'typed', text: '1' }, 'From 9:02 to 9:20.'),
    { draft: 7, op: { op: 'fact', fact: 'sedation_time', item: '', answer: 'typed', text: 'From 9:02 to 9:20.' } });
  assert.deepEqual(await sent({ action: 'edit-typed', field: 'date_of_service' }, '2027-01-15'),
    { draft: 7, op: { op: 'field', field: 'date_of_service', value: '2027-01-15' } });
  Object.assign(review.not_in_note[0], { decided: true, decision: 'leave_out', choices: [], offers: [] });  // s1, s2 free
  assert.deepEqual(await sent({ action: 'delete-sentence', sentence: 's1' }), { draft: 7, op: { op: 'delete', sentence: 's1' } });
  assert.deepEqual(await sent({ action: 'edit-sentence', sentence: 's2' }, 'The polyp was taken out.'),
    { draft: 7, op: { op: 'edit', sentence: 's2', text: 'The polyp was taken out.' } });
  requests.length = 0;
  review.draft = null;  // a review with no draft id: nothing is sent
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

test('the Dictate screen shows the chosen template\'s own two lines, and before a choice only the lines all share', () => {
  // D562: a practice is offered more than one kind of note, and an operation's lines would contradict a procedure's
  const operation = ['Everything done in this operation goes in one note.', 'Never say the patient\'s name.'];
  const procedure = ['One procedure per dictation.', 'Never say the patient\'s name.'];
  const shell = { ...SHELL, templates: [
    { id: 'neuro.acdf', version: 1, title: 'ACDF', cues: [], lines: operation },
    { id: 'general.procedure', version: 1, title: 'Procedure note', cues: [], lines: procedure }] };
  const lines = html => [...html.matchAll(/<p class="dictate-line">([^<]*)<\/p>/g)].map(match => match[1]);
  assert.deepEqual(lines(D.dictateView(shell, { name: '' })), [D.escapeHtml('Never say the patient\'s name.')],
    'before a choice: only what every offered template says');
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
  assert.doesNotMatch(speech, /try-again/);
  assert.match(speech, /This recording could not be transcribed\. Discard it, and dictate again\./);
  assert.match(speech, /<h1 id="failedTitle">Upper endoscopy<\/h1>/);
  assert.match(speech, /data-action="discard">Discard</);
});

test('the Dictate screen: the name to print, no template chosen, the two lines, the typed fields, the box and the browser line', () => {
  const unset = D.dictateView(SHELL, { name: '' });
  assert.match(unset, /<label for="printName">Your name as it prints on your notes<\/label>/);
  assert.match(unset, /<select id="template"><option value="" selected>Choose a template<\/option><option value="gi\.colonoscopy">Colonoscopy<\/option><option value="gi\.egd">Upper endoscopy<\/option><\/select>/);
  assert.equal((unset.match(/ selected/g) || []).length, 2, 'only the empty choice and "Not sure" are preselected');
  assert.match(unset, /One procedure per dictation\. Both in one session\? Dictate each as its own note\./);
  assert.match(unset, /Two procedures in one session\? Give the sedation times in one note only, and say so in the other\./);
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
  D.page.screen = 'dictate';
  D.page.dictation = { id: DICTATION_ID, state: 'recording', segments: [], template: { id: 'gi.colonoscopy', version: 1 } };
  D.page.dictationId = DICTATION_ID;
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
  D.page.screen = 'dictate';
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
  const listed = route(name).request.keys;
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
  D.page.screen = 'dictate';
  D.page.dictationId = DICTATION_ID;
  D.page.dictation = { id: DICTATION_ID, state: 'recording', template: { id: 'gi.colonoscopy', version: 1 }, segments: [] };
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
  Object.assign(D.page, { recorder, chosen: 'gi.colonoscopy', printName: 'Dr Synthetic Signer' });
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
