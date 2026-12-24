'use strict';
// Dictation Studio's browser walk (DS-30; revision 5's V1-D-12 (b); the build plan's gate G7): a HOST gate, never CI (CI
// has no browser). The integration lane first runs it whole, on the test stack with every lane merged, fake speech and
// hand-written replayed agents' answers (D-DB-26), under Dictation's quiet hold so load cannot drop frames.
//
//   node ops/test_dictation_walk.cjs --self-test
//       the scoring alone, on synthetic signals in a temporary folder: no browser, no server
//   node ops/test_dictation_walk.cjs
//       the walk; its settings come from the environment (nothing has a default that reaches a real host):
//       DICTATION_WALK_BASE_URL     the test stack, http://127.0.0.1:<port> (a secure context for the microphone)
//       DICTATION_WALK_CREDENTIALS  a JSON file {"username", "password"}: the synthetic doctor, Dictation on for
//                                   their synthetic practice
//       DICTATION_WALK_WHOLE        a clean WAV (one of D454's synthetic voices) for the whole case
//       DICTATION_WALK_EDGE         a clean WAV and DICTATION_WALK_EDGE_ANSWER, its stored answer (word times read as
//                                   numbers only, never its text), for the edge case
//       DICTATION_WALK_OTHER        another clean WAV, the first negative control's clip
//       CPT_VERIFY_PLAYWRIGHT       the Playwright module (/opt/meddoc-pro/node_modules/playwright)
//       TMPDIR                      where the walk's files go; every one is removed when it ends
//
// What it proves, in order:
// 1. The controls, before any recording of the page is scored: the source taken to 48 kHz and back by a reference
//    resampler that is not the page's, cut at a known offset (positive), and three negatives: another clip; the source
//    with two 15-second stretches swapped; the source hard-clipped. PASS_LINE, written into this file before the page's
//    WAV was first scored, must lie above every negative and below the positive, or the score cannot judge and the walk
//    fails saying so.
// 2. The whole case: Chromium's fake microphone plays the clean WAV once (%noloop); one press held for the source's length
//    less the pre-roll and the post-roll; the stored WAV (fetched in parts, as the page plays it) is compared at 16 kHz
//    with the stretch of its source found by cross-correlation: duration within 1%, similarity above PASS_LINE.
// 3. The edge case: a clean WAV cut at word times so a word begins at its first sample and another ends at its last; the
//    press 200 ms after the clip's first sample and the release 200 ms before its last; the stored WAV must hold the whole
//    clip, its first and last words' stretches each above PASS_LINE, its duration within 1% of the clip's.
// 4. The steps to the end on the first case's dictation: transcribe (fake), confirm, the document written and checked
//    (replayed agents' answers), an answer to everything the check found, sign, both files downloaded, and the document
//    found in CPT Studio's list.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const PASS_LINE = 0.9;  // written before the page's WAV was first scored (V1-D-12 (b)); never moved after a score is seen
const RATE = 16000;
const PREROLL_MS = 400;
const POSTROLL_MS = 300;
const EDGE_LEAD_MS = 200;
const DURATION_SHARE = 0.01;
const SWAP_SECONDS = 15;
const CLIP_SHARE = 0.05;  // the hard-clipped control: clipped at 5% of the source's peak
const LEAD_SECONDS = 1.5;  // silence before the clip in the fake microphone's file: it starts playing when the capture
// opens, a little before the page's worklet runs, so the clip itself must begin after the worklet is listening
const PLACEMENT_SLACK_MS = 60;  // how far the walk's press or release may land from where it meant to, else the run is void
const EDGE_MIN_SECONDS = 40;  // the edge clip keeps about 300 ms beyond itself (its rolls), so 1% needs 30 s or more
// the build the page names, read from the page's own script, so the walk never carries a copy of the value of its own
const CLIENT_HEADERS = { 'X-CPT-Studio-Client': (/const CLIENT_VERSION = '([^']+)';/.exec(
  fs.readFileSync(path.join(__dirname, '..', 'dictation', 'static', 'dictation', 'dictation.js'), 'utf8')) || [])[1] };

// --- WAV in and out ----------------------------------------------------------------------------------------------------
function readWav(bytes) {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const tag = at => String.fromCharCode(...bytes.subarray(at, at + 4));
  if (tag(0) !== 'RIFF' || tag(8) !== 'WAVE') throw new Error('not a WAV file');
  let at = 12;
  let format = null;
  while (at + 8 <= bytes.length) {
    const id = tag(at);
    const size = view.getUint32(at + 4, true);
    if (id === 'fmt ') {
      format = { code: view.getUint16(at + 8, true), channels: view.getUint16(at + 10, true), rate: view.getUint32(at + 12, true),
        bits: view.getUint16(at + 22, true) };
    } else if (id === 'data') {
      if (!format || format.code !== 1 || format.bits !== 16) throw new Error('only 16-bit PCM WAV files are read');
      const frames = Math.floor(size / (2 * format.channels));
      const samples = new Float64Array(frames);
      for (let i = 0; i < frames; i++) {
        let sum = 0;
        for (let c = 0; c < format.channels; c++) sum += view.getInt16(at + 8 + 2 * (i * format.channels + c), true);
        samples[i] = sum / format.channels / 32768;
      }
      return { rate: format.rate, samples };
    }
    at += 8 + size + (size % 2);
  }
  throw new Error('a WAV file with no data');
}

function writeWav(samples, rate) {
  const bytes = new Uint8Array(44 + samples.length * 2);
  const view = new DataView(bytes.buffer);
  const put = (at, text) => { for (let i = 0; i < 4; i++) bytes[at + i] = text.charCodeAt(i); };
  put(0, 'RIFF');
  view.setUint32(4, 36 + samples.length * 2, true);
  put(8, 'WAVE');
  put(12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, rate, true);
  view.setUint32(28, rate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  put(36, 'data');
  view.setUint32(40, samples.length * 2, true);
  for (let i = 0; i < samples.length; i++) view.setInt16(44 + i * 2, Math.max(-32768, Math.min(32767, Math.round(samples[i] * 32767))), true);
  return bytes;
}

// --- the reference resampler (never the page's: linear up, a Blackman-windowed sinc down) ----------------------------
function resample(samples, from, to) {
  if (from === to) return Float64Array.from(samples);
  const out = new Float64Array(Math.ceil((samples.length * to) / from));
  if (to > from) {
    for (let n = 0; n < out.length; n++) {
      const x = (n * from) / to;
      const i = Math.floor(x);
      const f = x - i;
      out[n] = (samples[i] || 0) * (1 - f) + (samples[i + 1] || 0) * f;
    }
    return out;
  }
  const cutoff = 0.42 * (to / from);
  const half = 24;
  for (let n = 0; n < out.length; n++) {
    const x = (n * from) / to;
    const center = Math.floor(x);
    let acc = 0;
    let weights = 0;
    for (let k = center - half + 1; k <= center + half; k++) {
      const d = x - k;
      const sinc = d === 0 ? 1 : Math.sin(2 * Math.PI * cutoff * d) / (Math.PI * d) / (2 * cutoff);
      const u = (d + half) / (2 * half);
      const w = u <= 0 || u >= 1 ? 0 : 0.42 - 0.5 * Math.cos(2 * Math.PI * u) + 0.08 * Math.cos(4 * Math.PI * u);
      const weight = sinc * w;
      acc += (samples[k] || 0) * weight;
      weights += weight;
    }
    out[n] = weights ? acc / weights : 0;
  }
  return out;
}

// --- alignment by cross-correlation and the similarity score --------------------------------------------------------
function fft(re, im, inverse = false) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      [re[i], re[j]] = [re[j], re[i]];
      [im[i], im[j]] = [im[j], im[i]];
    }
  }
  for (let size = 2; size <= n; size <<= 1) {
    const angle = ((inverse ? 2 : -2) * Math.PI) / size;
    const wr = Math.cos(angle);
    const wi = Math.sin(angle);
    for (let start = 0; start < n; start += size) {
      let cr = 1;
      let ci = 0;
      for (let k = 0; k < size / 2; k++) {
        const a = start + k;
        const b = a + size / 2;
        const tr = re[b] * cr - im[b] * ci;
        const ti = re[b] * ci + im[b] * cr;
        re[b] = re[a] - tr;
        im[b] = im[a] - ti;
        re[a] += tr;
        im[a] += ti;
        const next = cr * wr - ci * wi;
        ci = cr * wi + ci * wr;
        cr = next;
      }
    }
  }
  if (inverse) for (let i = 0; i < n; i++) { re[i] /= n; im[i] /= n; }
}

function decimate(samples, factor) {
  const out = new Float64Array(Math.floor(samples.length / factor));
  for (let i = 0; i < out.length; i++) {
    let sum = 0;
    for (let k = 0; k < factor; k++) sum += samples[i * factor + k];
    out[i] = sum / factor;
  }
  return out;
}

// The lag L (in samples) at which `part` best matches `whole` (part[t] ~ whole[t + L]); a coarse search by FFT at 1 kHz,
// then a fine one at 16 kHz around it.
function bestLag(part, whole) {
  const factor = 16;
  const a = decimate(part, factor);
  const b = decimate(whole, factor);
  let size = 1;
  while (size < a.length + b.length) size <<= 1;
  const ar = new Float64Array(size);
  const ai = new Float64Array(size);
  const br = new Float64Array(size);
  const bi = new Float64Array(size);
  ar.set(a);
  br.set(b);
  fft(ar, ai);
  fft(br, bi);
  for (let i = 0; i < size; i++) {
    const r = br[i] * ar[i] + bi[i] * ai[i];
    const im = bi[i] * ar[i] - br[i] * ai[i];
    br[i] = r;
    bi[i] = im;
  }
  fft(br, bi, true);
  let coarse = 0;
  let peak = -Infinity;
  for (let lag = -(a.length - 1); lag < b.length; lag++) {
    const value = br[(lag + size) % size];
    if (value > peak) {
      peak = value;
      coarse = lag;
    }
  }
  let best = coarse * factor;
  let bestScore = -Infinity;
  for (let lag = coarse * factor - 2 * factor; lag <= coarse * factor + 2 * factor; lag++) {
    let acc = 0;
    for (let t = 0; t < part.length; t += 4) {
      const w = whole[t + lag];
      if (w !== undefined) acc += part[t] * w;
    }
    if (acc > bestScore) {
      bestScore = acc;
      best = lag;
    }
  }
  return best;
}

function pearson(x, y) {
  const n = Math.min(x.length, y.length);
  if (n < 2) return 0;
  let sx = 0;
  let sy = 0;
  for (let i = 0; i < n; i++) { sx += x[i]; sy += y[i]; }
  const mx = sx / n;
  const my = sy / n;
  let sxy = 0;
  let sxx = 0;
  let syy = 0;
  for (let i = 0; i < n; i++) {
    const dx = x[i] - mx;
    const dy = y[i] - my;
    sxy += dx * dy;
    sxx += dx * dx;
    syy += dy * dy;
  }
  return sxx && syy ? sxy / Math.sqrt(sxx * syy) : 0;
}

// `recorded` scored against `source` (both 16 kHz): aligned by cross-correlation, then the correlation over the overlap.
function score(recorded, source) {
  const lag = bestLag(recorded, source);
  const from = Math.max(0, -lag);
  const to = Math.min(recorded.length, source.length - lag);
  if (to - from < RATE / 10) return { lag, similarity: 0, overlap: Math.max(0, to - from) };
  return { lag, similarity: pearson(recorded.subarray(from, to), source.subarray(from + lag, to + lag)), overlap: to - from };
}

function withinDuration(samples, expected) {
  return Math.abs(samples - expected) <= DURATION_SHARE * expected;
}

// --- the controls -----------------------------------------------------------------------------------------------------
function swapped(source) {
  const n = SWAP_SECONDS * RATE;
  if (source.length < 3 * n) throw new Error(`the source is shorter than ${3 * SWAP_SECONDS} s: two 15-second stretches cannot be swapped`);
  const out = Float64Array.from(source);
  out.set(source.subarray(2 * n, 3 * n), n);
  out.set(source.subarray(n, 2 * n), 2 * n);
  return out;
}

function hardClipped(source) {
  let peak = 0;
  for (const value of source) peak = Math.max(peak, Math.abs(value));
  const level = CLIP_SHARE * peak;
  return source.map(value => Math.max(-level, Math.min(level, value)));
}

// The positive control: the source taken to 48 kHz and back by the reference resampler, cut at a known offset.
function positive(source) {
  const round = resample(resample(source, RATE, 48000), 48000, RATE);
  return round.subarray(Math.floor(RATE * 0.25));
}

function controls(source, other) {
  const scores = {
    positive: score(positive(source), source).similarity,
    another_clip: score(other, source).similarity,
    swapped: score(swapped(source), source).similarity,
    hard_clipped: score(hardClipped(source), source).similarity,
  };
  const negatives = [scores.another_clip, scores.swapped, scores.hard_clipped];
  const judges = negatives.every(value => value < PASS_LINE) && scores.positive > PASS_LINE;
  return { scores, judges };
}

// --- the edge case's clip: cut at word times read as numbers ---------------------------------------------------------
function wordTimes(answer) {
  const words = Array.isArray(answer?.words) ? answer.words : [];
  return words.filter(word => word && (word.type === undefined || word.type === 'word') && Number.isFinite(word.start)
    && Number.isFinite(word.end) && word.end > word.start).map(word => ({ start: word.start, end: word.end }));
}

// The source cut at its first word's start and its last word's end, so a word begins at the clip's first sample and
// another ends at its last; the two words' times in the clip.
function edgeClip(source, words, minSeconds = EDGE_MIN_SECONDS) {
  if (words.length < 2) throw new Error('the edge case needs a stored answer with word times');
  const first = words[0];
  const last = words[words.length - 1];
  const from = Math.round(first.start * RATE);
  const to = Math.min(source.length, Math.round(last.end * RATE));
  if ((to - from) / RATE < minSeconds) throw new Error(`the edge clip is shorter than ${minSeconds} s`);
  return { clip: source.subarray(from, to), first: { start: 0, end: first.end - first.start },
    last: { start: last.start - first.start, end: last.end - first.start } };
}

function stretch(samples, word) {
  return samples.subarray(Math.round(word.start * RATE), Math.round(word.end * RATE));
}

// The recording's stretch for a word of the clip, given the alignment (recorded[t] ~ clip[t + lag]); null when the
// recording does not hold all of it.
function alignedStretch(recorded, lag, word) {
  const from = Math.round(word.start * RATE) - lag;
  const to = Math.round(word.end * RATE) - lag;
  return from < 0 || to > recorded.length ? null : recorded.subarray(from, to);
}

// The whole case's judgement: aligned to its source, above the pass line, its duration within 1%.
function judgeWhole(recorded, source) {
  const scored = score(recorded, source);
  const reasons = [];
  if (!(scored.similarity > PASS_LINE)) reasons.push(`similarity ${scored.similarity.toFixed(4)} is not above ${PASS_LINE}`);
  if (!withinDuration(recorded.length, source.length)) reasons.push(`duration ${recorded.length} is off ${source.length} by more than 1%`);
  return { lag: scored.lag, similarity: scored.similarity, reasons, passed: reasons.length === 0 };
}

// The edge case's judgement: the recording holds the whole clip, its first and last words' stretches each above the pass
// line, its duration within 1% of the clip's.
function judgeEdge(recorded, edge) {
  const scored = score(recorded, edge.clip);
  const reasons = [];
  if (scored.lag > 0) reasons.push('the recording begins after the clip\'s first sample');
  if (recorded.length + scored.lag < edge.clip.length) reasons.push('the recording ends before the clip\'s last sample');
  const words = {};
  for (const [name, word] of [['first', edge.first], ['last', edge.last]]) {
    const got = alignedStretch(recorded, scored.lag, word);
    words[name] = got ? pearson(got, stretch(edge.clip, word)) : 0;
    if (!(words[name] > PASS_LINE)) reasons.push(`the ${name} word's stretch scored ${words[name].toFixed(4)}`);
  }
  if (!withinDuration(recorded.length, edge.clip.length)) reasons.push(`duration ${recorded.length} is off ${edge.clip.length} by more than 1%`);
  return { lag: scored.lag, similarity: scored.similarity, words, reasons, passed: reasons.length === 0 };
}

// Where the walk's press and release actually landed, read from the offsets the page sent and the alignment: the run is
// void (never a pass, never a fail) unless the press is EDGE_LEAD_MS after the clip's first sample and the release
// EDGE_LEAD_MS before its last, within PLACEMENT_SLACK_MS.
function placement(offsets, lag, clipLength) {
  const clipStart = -lag;
  const clipEnd = clipStart + clipLength;
  const pressMs = (offsets.press - clipStart) / (RATE / 1000);
  const releaseMs = (clipEnd - offsets.release) / (RATE / 1000);
  const valid = Math.abs(pressMs - EDGE_LEAD_MS) <= PLACEMENT_SLACK_MS && Math.abs(releaseMs - EDGE_LEAD_MS) <= PLACEMENT_SLACK_MS;
  return { pressMs, releaseMs, valid };
}

// The page's offsets in the dictation's terms: each segment sends offsets into its own samples (DICT-R-7, lane A's
// contract), so each is placed by the samples of the segments before it. `sent` maps a segment's index to its body's
// length in bytes and its presses and releases as sent; a segment sent again (the same index) counts once.
function dictationOffsets(sent) {
  const offsets = { presses: [], releases: [] };
  let base = 0;
  for (const index of [...sent.keys()].sort((a, b) => a - b)) {
    const segment = sent.get(index);
    offsets.presses.push(...segment.presses.map(at => base + at));
    offsets.releases.push(...segment.releases.map(at => base + at));
    base += segment.size / 2;
  }
  return offsets;
}

// --- the self-test: the scoring on synthetic signals ------------------------------------------------------------------
function speechLike(seconds, seed) {
  let state = seed >>> 0;
  const random = () => ((state = (state * 1664525 + 1013904223) >>> 0) / 4294967296) * 2 - 1;
  const out = new Float64Array(Math.round(seconds * RATE));
  let low = 0;
  let band = 0;
  for (let i = 0; i < out.length; i++) {
    const syllable = Math.max(0, Math.sin((2 * Math.PI * i) / (RATE * 0.21) + seed)) ** 2;
    const word = (Math.floor(i / (RATE * 0.9)) + seed) % 5 === 0 ? 0.05 : 1;
    low += 0.08 * (random() - low);
    band += 0.5 * (low - band);
    out[i] = 0.4 * syllable * word * (band + 0.3 * Math.sin((2 * Math.PI * (140 + 30 * Math.sin(i / 4000)) * i) / RATE));
  }
  return out;
}

function selfTest() {
  const folder = fs.mkdtempSync(path.join(process.env.TMPDIR || os.tmpdir(), 'dictation-walk-self-'));
  const failures = [];
  const check = (ok, what) => { if (!ok) failures.push(what); console.log(`${ok ? 'ok' : 'FAIL'} - ${what}`); };
  try {
    const source = speechLike(50, 7);
    const other = speechLike(50, 91);
    const file = path.join(folder, 'source.wav');
    fs.writeFileSync(file, writeWav(source, RATE));
    const back = readWav(fs.readFileSync(file));
    check(back.rate === RATE && back.samples.length === source.length, 'a WAV written and read back keeps its rate and length');
    const result = controls(back.samples, other);
    console.log(JSON.stringify(result.scores));
    check(result.judges, `the pass line ${PASS_LINE} lies above every negative and below the positive`);
    // a faithful whole-case recording: it starts 0.2 s before the source and ends 0.1 s after it
    const recorded = new Float64Array(source.length + RATE * 0.3);
    recorded.set(source, RATE * 0.2);
    const whole = judgeWhole(recorded, source);
    check(whole.lag === -RATE * 0.2, `the alignment finds the stretch (lag ${whole.lag})`);
    check(whole.passed, `a faithful recording passes the whole case (${whole.similarity.toFixed(4)}) ${whole.reasons}`);
    check(!judgeWhole(source.subarray(0, Math.round(source.length * 0.98)), source).passed, 'a recording 2% short fails the whole case');
    check(!judgeWhole(hardClipped(source), source).passed, 'a clipped recording fails the whole case');
    const words = [];
    for (let t = 0.5; t < 49; t += 0.45) words.push({ start: t, end: t + 0.3, type: 'word', text: 'IGNORED' });
    const edge = edgeClip(source, wordTimes({ words }));
    check(Math.abs(edge.clip.length - Math.round((words[words.length - 1].end - words[0].start) * RATE)) <= 1,
      'the edge clip runs from the first word\'s start to the last word\'s end');
    // what the page keeps: a pre-roll 200 ms before the clip, a post-roll 100 ms past it
    const kept = new Float64Array(edge.clip.length + RATE * 0.3);
    kept.set(edge.clip, RATE * 0.2);
    const good = judgeEdge(kept, edge);
    check(good.passed, `a recording that holds the whole clip passes the edge case ${good.reasons}`);
    const offsets = { press: RATE * 0.4, release: RATE * 0.2 + edge.clip.length - RATE * 0.2 };
    check(placement(offsets, good.lag, edge.clip.length).valid, 'the press and release placement is read back from the offsets');
    check(!placement({ ...offsets, press: RATE * 0.6 }, good.lag, edge.clip.length).valid, 'a press 400 ms in makes the run void');
    const sent = new Map([[2, { size: 480000, presses: [], releases: [12345] }], [1, { size: 480000, presses: [6400], releases: [] }],
      [3, { size: 64000, presses: [100], releases: [31000] }]]);
    const placed = dictationOffsets(sent);
    check(JSON.stringify(placed) === JSON.stringify({ presses: [6400, 480100], releases: [252345, 511000] }),
      'each segment\'s own offsets are placed in the dictation by the segments before it (DICT-R-7)');
    // a roll dropped or cut below 200 ms: the clip's first (or last) word is lost, and the edge case fails
    const noPreroll = kept.subarray(RATE * 0.4);
    check(!judgeEdge(noPreroll, edge).passed, 'a recording with no pre-roll fails: its first word is missing');
    const noPostroll = kept.subarray(0, kept.length - RATE * 0.3);
    check(!judgeEdge(noPostroll, edge).passed, 'a recording with no post-roll fails: its last word is missing');
  } finally {
    fs.rmSync(folder, { recursive: true, force: true });
  }
  if (failures.length) {
    console.log(`self-test FAILED: ${failures.length}`);
    process.exitCode = 1;
  } else {
    console.log('self-test passed');
  }
}

// --- the walk -----------------------------------------------------------------------------------------------------------
function setting(name) {
  const value = process.env[name];
  if (!value) throw new Error(`${name} is not set: the walk has no default that could reach a real host`);
  return value;
}

async function signIn(page, credentials) {
  await page.goto('/login/');
  await page.fill('input[name="username"]', credentials.username);
  await page.fill('input[name="password"]', credentials.password);
  await Promise.all([page.waitForURL(url => !url.pathname.startsWith('/login')), page.click('button[type="submit"]')]);
}

async function storedWav(page, id, parts) {
  const pieces = [];
  for (let part = 0; part < parts; part++) {
    const response = await page.request.get(`/api/dictations/${id}/audio?part=${part}`, { headers: CLIENT_HEADERS });
    if (response.status() !== 200) throw new Error(`audio part ${part}: ${response.status()}`);
    pieces.push(new Uint8Array(await response.body()));
  }
  const joined = new Uint8Array(pieces.reduce((sum, piece) => sum + piece.length, 0));
  let at = 0;
  for (const piece of pieces) { joined.set(piece, at); at += piece.length; }
  return readWav(joined);
}

async function detail(page, id) {
  const response = await page.request.get(`/api/dictations/${id}`, { headers: { ...CLIENT_HEADERS, 'X-CPT-Poll': '1' } });
  if (response.status() !== 200) throw new Error(`the dictation's read: ${response.status()}`);
  return response.json();
}

async function waitFor(page, id, states, seconds = 180) {
  for (let i = 0; i < seconds; i++) {
    const read = await detail(page, id);
    if (states.includes(read.state)) return read;
    if (read.state === 'failed') throw new Error(`the dictation failed: ${read.failure_kind || 'no kind'}`);
    await page.waitForTimeout(1000);
  }
  throw new Error(`the dictation never reached ${states.join(' or ')}`);
}

// One recording through the page: Chromium's fake microphone plays `wav` once from when the page arms it; the press
// comes `pressMs` after arming and the release `holdMs` later.
async function record(playwright, baseURL, credentials, wav, { pressMs, holdMs, folder }) {
  const browser = await playwright.chromium.launch({ args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
    `--use-file-for-fake-audio-capture=${wav}%noloop`] });
  try {
    const context = await browser.newContext({ baseURL, acceptDownloads: true });
    const page = await context.newPage();
    const answers = [];
    let started = null;  // the start's own answer: the dictation's id (never another act's answer, which may hold an id)
    const sent = new Map();  // each segment as the page sent it: its offsets are its own (DICT-R-7)
    page.on('request', request => {
      if (!/\/segments$/.test(request.url())) return;
      const headers = request.headers();
      const list = name => (headers[name] ? headers[name].split(',').map(Number) : []);
      sent.set(Number(headers['x-dictation-segment']), { size: (request.postDataBuffer() || Buffer.alloc(0)).length,
        presses: list('x-dictation-presses'), releases: list('x-dictation-releases') });
    });
    page.on('response', async response => {
      if (/\/api\/dictations/.test(response.url()) && (response.headers()['content-type'] || '').includes('application/json')) {
        const answer = await response.json().catch(() => null);
        answers.push(answer);
        if (response.request().method() === 'POST' && new URL(response.url()).pathname === '/api/dictations' && response.status() < 300) {
          started = answer;
        }
      }
    });
    await signIn(page, credentials);
    await page.goto('/dictation/#new');
    if (await page.locator('#printName').count()) {
      await page.fill('#printName', 'Dr Walk Synthetic');
      await page.click('[data-action="save-name"]');
    }
    await page.selectOption('#template', { index: 1 });
    for (const [key, value] of Object.entries({ patient: 'ZZPATIENTZZ Walk', date_of_birth: '1970-01-01', date_of_service: '2027-01-14',
      place_of_service: 'Synthetic Endoscopy Center', referring_clinician: 'Dr Referring Example' })) {
      await page.fill(`[data-typed="${key}"]`, value);
    }
    await page.check('#attest');  // arms the microphone: the fake file starts now
    const armedAt = Date.now();
    await page.waitForSelector('#talk:not([disabled])');
    const talk = await page.locator('#talk').boundingBox();
    await page.waitForTimeout(Math.max(0, pressMs - (Date.now() - armedAt)));
    await page.mouse.move(talk.x + talk.width / 2, talk.y + talk.height / 2);
    await page.mouse.down();
    await page.waitForTimeout(holdMs);
    await page.mouse.up();
    await page.waitForTimeout(POSTROLL_MS + 200);
    await page.click('[data-action="finish"]');
    await page.waitForFunction(() => !location.hash.startsWith('#new'));
    if (!started || typeof started.id !== 'string') throw new Error('the start answered no dictation id');
    const read = await waitFor(page, started.id, ['transcribed']);
    const wavRead = await storedWav(page, started.id, read.audio.parts);  // lane A's detail: audio.parts
    fs.writeFileSync(path.join(folder, `answers-${started.id}.json`), JSON.stringify(answers));
    return { page, browser, id: started.id, read, wav: wavRead, offsets: dictationOffsets(sent) };
  } catch (error) {
    await browser.close();
    throw error;
  }
}

async function toTheEnd(page, id) {
  await page.goto(`/dictation/#d/${id}`);
  await page.click('[data-action="confirm-words"]');
  await waitFor(page, id, ['review']);  // the loop's agents wrote it, checked it and corrected what they found
  await page.reload();
  await page.waitForSelector('#docTitle');
  for (let round = 0; round < 200; round++) {
    if (await page.locator('#signButton:not([disabled])').count()) break;
    const next = page.locator('[data-action="use-fix"], [data-action="keep-line"], [data-action="compared"]').first();
    if (!(await next.count())) throw new Error('Sign stays off and nothing is left to act on');
    await next.click();
    await page.waitForLoadState('networkidle');
  }
  await page.click('#signButton');
  await page.click('[data-action="sign-go"]');
  const signed = await waitFor(page, id, ['signed'], 60);
  for (const [format, magic] of [['pdf', '%PDF'], ['docx', 'PK']]) {
    const response = await page.request.get(`/api/dictations/${id}/files/${format}`);
    const body = new Uint8Array(await response.body());
    if (response.status() !== 200 || String.fromCharCode(...body.subarray(0, magic.length)) !== magic) {
      throw new Error(`the ${format} download did not answer the stored file`);
    }
    body.fill(0);
  }
  // the document the signed note became (lane A's detail: coded_document, the encounter's id), found in CPT Studio's list
  const encounter = signed?.coded_document;
  if (typeof encounter !== 'string') throw new Error('the signed dictation names no CPT Studio document');
  const list = await page.request.get('/api/encounters?list=documents', { headers: CLIENT_HEADERS });
  const rows = (await list.json()).encounters || [];
  if (!rows.some(row => row && row.id === encounter)) throw new Error('the signed note is not in CPT Studio\'s list');
  return signed;
}

async function walk() {
  const baseURL = setting('DICTATION_WALK_BASE_URL');
  if (!/^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(baseURL)) throw new Error('the walk runs against a local test stack only');
  const credentials = JSON.parse(fs.readFileSync(setting('DICTATION_WALK_CREDENTIALS'), 'utf8'));
  const playwright = require(setting('CPT_VERIFY_PLAYWRIGHT'));
  const folder = fs.mkdtempSync(path.join(process.env.TMPDIR || os.tmpdir(), 'dictation-walk-'));
  const results = {};
  try {
    const toRate = file => { const read = readWav(fs.readFileSync(file)); return resample(read.samples, read.rate, RATE); };
    const whole = toRate(setting('DICTATION_WALK_WHOLE'));
    const other = toRate(setting('DICTATION_WALK_OTHER'));
    const control = controls(whole, other);
    results.controls = control.scores;
    if (!control.judges) throw new Error(`the score cannot judge: the pass line ${PASS_LINE} does not lie above every negative and below the positive ${JSON.stringify(control.scores)}`);
    const lead = new Float64Array(Math.round(LEAD_SECONDS * RATE));
    const padded = samples => { const out = new Float64Array(lead.length + samples.length); out.set(samples, lead.length); return out; };
    // the whole case: one press from PREROLL_MS into the source, held for its length less both rolls
    const wholeFile = path.join(folder, 'whole.wav');
    fs.writeFileSync(wholeFile, writeWav(padded(whole), RATE));
    const first = await record(playwright, baseURL, credentials, wholeFile,
      { pressMs: LEAD_SECONDS * 1000 + PREROLL_MS, holdMs: (whole.length / RATE) * 1000 - PREROLL_MS - POSTROLL_MS, folder });
    results.whole = judgeWhole(first.wav.samples, whole);
    if (!results.whole.passed) throw new Error(`the whole case failed: ${results.whole.reasons.join('; ')}`);
    results.signed = Boolean(await toTheEnd(first.page, first.id));
    await first.browser.close();
    // the edge case: the press EDGE_LEAD_MS after the clip's first sample, the release EDGE_LEAD_MS before its last
    const edgeSource = toRate(setting('DICTATION_WALK_EDGE'));
    const edge = edgeClip(edgeSource, wordTimes(JSON.parse(fs.readFileSync(setting('DICTATION_WALK_EDGE_ANSWER'), 'utf8'))));
    const edgeFile = path.join(folder, 'edge.wav');
    fs.writeFileSync(edgeFile, writeWav(padded(edge.clip), RATE));
    const second = await record(playwright, baseURL, credentials, edgeFile,
      { pressMs: LEAD_SECONDS * 1000 + EDGE_LEAD_MS, holdMs: (edge.clip.length / RATE) * 1000 - 2 * EDGE_LEAD_MS, folder });
    await second.browser.close();
    results.edge = judgeEdge(second.wav.samples, edge);
    const placed = placement({ press: second.offsets.presses[0], release: second.offsets.releases[second.offsets.releases.length - 1] },
      results.edge.lag, edge.clip.length);
    results.edge.placement = placed;
    if (second.offsets.presses.length !== 1 || !placed.valid) {
      console.log(JSON.stringify(results));
      console.log('walk VOID: the press or release did not land where the edge case needs it; run it again');
      process.exitCode = 2;
      return;
    }
    if (!results.edge.passed) throw new Error(`the edge case failed: ${results.edge.reasons.join('; ')}`);
    console.log(JSON.stringify(results));
    console.log('walk passed');
  } finally {
    fs.rmSync(folder, { recursive: true, force: true });
  }
}

if (require.main === module) {
  if (process.argv.includes('--self-test')) selfTest();
  else walk().catch(error => { console.error(`walk FAILED: ${error.message}`); process.exitCode = 1; });
}

module.exports = { PASS_LINE, readWav, writeWav, resample, bestLag, pearson, score, controls, swapped, hardClipped, positive,
  wordTimes, edgeClip, withinDuration, alignedStretch, judgeWhole, judgeEdge, placement, dictationOffsets };
