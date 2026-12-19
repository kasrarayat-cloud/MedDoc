'use strict';
// QuillMD Dictation Studio's page (DS-28 to DS-31; revision 5's V1-D-3, -4, -9, -16, -19 to -21, -24 and -26).
//
// Three steps on one page: Dictate, Review and Sign. Push to talk records through an AudioWorklet
// (dictation-worklet.js: a pre-roll ring, a post-roll, 16 kHz mono 16-bit samples, offsets that are the dictation's);
// this script cuts the takes into 15-second segments, sends each with its offsets, and sends a failed one again with the
// same index and key. The microphone is armed only on the Dictate screen and released, every track stopped and the audio
// context closed, at Finish, Discard, the cap, on leaving the screen, on a hidden tab, at the idle warning and at every
// end of the wipe list (the sign-out, the idle end, a 401, a forced password change, another tab's sign-out, a 404 of the
// dictation, pagehide); every audio buffer it held is overwritten with zeros then. Audio and typed text live in page
// memory only: nothing is written to Web Storage, IndexedDB or the Cache API, but for the session channel's own fallback
// message, which holds a deadline or a sign-out and the session's tag. Review draws the transcript with tap-to-hear
// (the stored recording fetched in parts, joined and decoded by the Web Audio API: no media element, so the site's
// policy needs no media source), then the note exactly as it prints, every word it leaves out struck through at its place
// in its line of transcript, each one the doctor's own act. Every time and date shown is the server's text. The page's
// idle timer speaks exactly the doctors' protocol (app.js): the channel, the message types, the tag, the fallback.
// Server text is escaped wherever it is drawn; nothing builds code from a string.

const CLIENT_HEADER = 'X-CPT-Studio-Client';
const CLIENT_VERSION = 'customer-2026-12-19';
const POLL_HEADER = 'X-CPT-Poll';
const ACTIVITY_URL = '/session/activity';
const ACTIVITY_EVERY_MS = 60000;  // the activity ping goes at most once a minute
const ACTIVITY_INPUTS = ['pointerdown', 'keydown', 'wheel', 'scroll', 'touchstart'];
const SESSION_CHANNEL = 'cpt-studio-session';  // the tabs of this browser share one idle timer (app.js)
const ACCOUNT_REQUIRED_URL = '/account/?required=1';
const DEFAULT_IDLE_SECONDS = 900;
const RETRY_MS = 15000;
const PAGE_PATH = '/dictation/';
const API = '/api/dictations';
const PRINT_NAME_URL = '/api/dictation-print-name';

const OUTPUT_RATE = 16000;
const SAMPLES_PER_MS = OUTPUT_RATE / 1000;
const SEGMENT_SAMPLES = 15 * OUTPUT_RATE;  // 15 seconds: 480,000 bytes
const CAP_BYTES = 28800000;  // 15 minutes of pressed audio (DS-D-6)
const CAP_SAMPLES = CAP_BYTES / 2;
const MAX_SEGMENTS = 60;
const FULL_SCALE = 32767;
const DRIFT_SHARE = 0.01;  // V1-D-24: a take whose sample count is off its own clock by more than 1%
const CLIP_SHARE = 0.001;  // V1-D-24: a take with 0.1% or more of its samples at full scale
const EDGE_MS = 50;  // V1-D-12 (c): a first or last word within 50 ms of a measured edge is at risk
const HEAR_PAD_S = 0.5;  // tap a word: from half a second before it to half a second after
const STOP_WAIT_MS = 1500;
const POLL_MS = 3000;
const MICROPHONE = { channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false };
const TYPED_FIELDS = [
  ['patient', 'Patient', 'text'], ['date_of_birth', 'Date of birth', 'date'], ['date_of_service', 'Date of service', 'date'],
  ['place_of_service', 'Place of service', 'text'], ['insurance', 'Insurance', 'select'],
  ['referring_clinician', 'Referring clinician', 'text'],
];
const INSURANCE_CHOICES = [['medicare', 'Medicare'], ['medicaid', 'Medicaid'], ['commercial', 'Commercial or other'],
  ['unknown', 'Not sure']];
const TYPED_CHARS = 200;

const PRESS_TEXT = 'Press, then speak; let go after your last word. It also records a moment before you press and after you let go.';
const BROWSER_TEXT = 'Dictation Studio works in desktop Chrome and Edge only.';
const SYNTHETIC_TEXT = 'This dictation is synthetic. It contains no real patient information.';
const REFUSAL_TEXT = 'The note could not be written from this dictation. Try again, or discard it.';
const DRAFT_TEXT = 'Draft written by the AI assistant from your dictation. Check it before you sign.';
// Lane B's B2, A7 (BUILD-PLAN 2.2, 4.1, 4.4; the lead's D777): Auto - the note type read from what he says - is the
// picker's first choice and the Dictate screen's when it opens (Q1); its value is never a template id (each holds a dot)
const AUTO = 'auto';
const AUTO_TITLE = 'Auto: chosen from what you say';
const CHOOSE_TEXT = 'The note type could not be chosen for certain from what you said. Choose the type to write the note in.';
const AGAIN_TEXT = 'Writing it again is a new note: your changes to this one are lost.';
const CAP_TEXT = 'Recording stopped at 15:00, the most one dictation can hold. Finish it, or discard it; the rest is a new dictation.';
// PAGE-6 (the review repair): the pieces run out before 15:00 when pauses each sealed a short one (lane A takes 60)
const FULL_TEXT = 'Recording stopped: this dictation holds the most pieces one dictation can. Finish it, or discard it; the rest is a new dictation.';
// FAIL-2: a segment that cannot be sent stops the recording, so no more than what waits here can ever be lost
const UNSENT_TEXT = 'The recording is not reaching the server. Recording stopped; what you said is kept on this page and sent when the connection is back. Do not leave or reload this page.';
const SENT_AGAIN_TEXT = 'The recording reached the server. You can go on.';
// FAIL2-R2-1, PG2-5: a start the server refused for good (never a passing failure, which is sent again) keeps nothing
const NOT_KEPT_TEXT = 'What you recorded was not kept.';
const LEFT_NOT_KEPT_TEXT = 'What you recorded for the dictation you left was not kept.';  // DR2AP-3: said elsewhere
// D609: Sign's first step checks the lines the doctor chose by one click against his dictation (lane N's `line_check`);
// while that check is out the review is read only, and polled; each fixed line he chose is marked as his
const CHECKING_TEXT = 'Checking the lines you chose against your dictation…';
const CHECK_NOTE_TEXT = 'Sign first checks the lines you chose against your dictation.';
// D619 (5): a check no dictation thread has taken up yet says it waits, and how long at most (the server's bound,
// dictation.note.linecheck.CHECK_WAIT_SECONDS: 1,320 s since D622); meanwhile Discard, Play and leaving stay open
const CHECK_QUEUED_TEXT = 'Waiting for the dictation service to check the lines you chose.';
const CHECK_LIMIT_TEXT = 'If they are not checked within 22 minutes, you confirm each line yourself.';
// D624: while the dictation service does not respond nothing will take the check up: the server ends it at 120 s
// (dictation.note.linecheck.CHECK_WAIT_SILENT_SECONDS)
const CHECK_SILENT_LIMIT_TEXT = 'If they are not checked within 2 minutes, you confirm each line yourself.';
// the attack's C-1: a check taken up while the service fell silent ends on the server at its stale bound (900 s)
const CHECK_LOST_LIMIT_TEXT = 'If the check has not ended within 15 minutes, you confirm each line yourself.';
// D5FAIL-3 of round 5 (D627): a check already taken up when the service fell silent does not continue when it is back
// (a restart ends it), so its words promise nothing more; and a press whose check ended with no verdict on the note as
// it stands (a restart's sweep, a check that could not run, the note changed elsewhere meanwhile) is told so
const SERVICE_WAIT_TEXT = 'Waiting for the dictation service.';
const CHECK_ENDED_TEXT = 'The lines you chose were not checked against the note as it stands, so nothing was signed. Press Sign to check them again.';
// Lane B's B6c (the lead's D833 (B)): no check reads a table's rows - the doctor checks them by eye against his
// dictation, drawn beside each table - so the check's sentences above are every note's, a table note's too (D784's row
// wording went with the row check it named)
// D833 (B-4): beside each table, the lines of his dictation its rows print words of, each row's words marked with the
// row's number (lane N's own located words: each cell is a sentence of the review's sections, its `positions` the
// dictated words it prints)
const TABLE_DICTATION_TEXT = 'Your dictation for this table, each row\'s words marked with its row number:';
// D833 (B-5): the Sign box of a note that prints a table says he has checked each table's rows against his dictation
const TABLES_CHECKED_TEXT = 'By signing, you confirm you have checked each table\'s rows against your dictation.';
const CHOSEN_TEXT = 'Your one-click line';
// SIGN3-1: a note whose Sign is answering is drawn read only wherever it is opened, and an act on it says why
const SIGNING_TEXT = 'This note is being signed. Wait for the signature to finish.';
// R3PG-1: a Discard the server refused, after what was recorded and not yet stored had been let go with it
const DISCARD_LOST_TEXT = 'What you recorded since it last reached the server was not kept.';
// PAGE-8: every Discard asks first; a discard deletes at once and for good
const DISCARD_TEXT = 'Discard this dictation? Its recording, its words and its note are deleted at once and cannot be brought back.';
// ID-1, PAGE-2: Sign signs exactly the lines drawn on the screen, never a line an open box hides
const EDIT_OPEN_TEXT = 'Save or cancel the change you are making before you sign.';
const NOT_DRAWN_TEXT = 'A line of the note is not on the screen, so it cannot be signed. Reload the page and check it again.';
// SG-1, PA-8 (the repair's own attack): the Sign box signs the drawing it named, or nothing
const REDRAWN_TEXT = 'The note changed while the Sign box was open, so nothing was signed. Read it again, then press Sign.';
// D627: what the idle warning cancelled as it opened (nothing ever covers an open act box)
const SIGN_COVERED_TEXT = 'The sign-out warning cancelled your Sign, so nothing was signed. Press Sign again.';
const DISCARD_COVERED_TEXT = 'The sign-out warning cancelled your Discard, so nothing was discarded. Press Discard again.';
// and the box rule's own attack (A5-1): a click this soon after the warning closed - a double click's second press, or
// one aimed at the warning as it closed by itself - acts on nothing it now lands on (onClick)
const CLICK_THROUGH_MS = 700;
// FAIL-1 (the owner's told default, D551): billing never blocks a signature; the coding waits while uploads are paused
const CODING_WAITS_TEXT = 'Its coding waits: your practice\'s uploads are paused. It starts by itself when they start again.';
const CANNOT_RECORD_TEXT = 'This browser cannot record here. Use desktop Chrome or Edge.';
const MIC_REFUSED_TEXT = 'The microphone could not be used. Allow it for this site in the browser, then try again.';
const OFFLINE_TEXT = 'The server could not be reached. Check the connection and try again.';
const OUTDATED_TEXT = 'Dictation Studio was updated. Reload this page to continue.';
const SIGNED_OUT_TEXT = 'Your session has ended. Sign in again.';
const GONE_TEXT = 'This dictation was discarded or deleted, so it is no longer here.';
const OFF_TEXT = 'Dictation Studio is not available for your account now.';
const UNREADABLE_TEXT = 'The server answered in a way this page cannot read. Reload the page and try again.';
const IDLE_TEXT = 'You will be signed out after a while without activity. The microphone is off; press the button again when you are back.';
const SESSION_CAP_TEXT = 'This session has reached its time limit. The microphone is off; finish what you are typing, then sign in again.';
const SENDING_TEXT = 'Sending the recording…';
const PAUSED_TEXT = 'Waiting for the dictation service. It continues when it is back; nothing is lost.';
// A failed dictation's sentence and whether Try again is offered, by lane A's `failure_kind` (PAGE-7, FAIL-5; SPEC 3.4
// and 3.6; V1-D-9). Before the words were confirmed: lane W's TRANSCRIPTION_TEXT (dictation/jobs.py, "Lane P shows
// them"; tests/test_dictation_repair.py holds them equal); after: the note writer's, the spec's own where it has one.
const TRANSCRIPTION_FAILURES = {
  ceiling: ['This dictation reached its spending limit.', false],
  hold: ['Transcription is paused on this installation. Try again later.', true],
  busy: ['Transcription is busy. Try again in a few minutes.', true],
  document: ['This recording could not be transcribed. Record it again.', false],
  unreadable: ['The transcript could not be read. Record the dictation again.', false],
  unknown: ['Transcription was interrupted, and whether it finished is not known. It can be tried again once it has been checked.', true],
  reconcile: ['Transcription was interrupted, and whether it finished is not known. It can be tried again once it has been checked.', true],
  failed: ['Transcription did not finish. Try again.', true],
  unavailable: ['Transcription is not available right now.', true],
  storage: ['The recording could not be read back. Record it again.', false],
  too_long: ['This dictation is longer than 15 minutes. Record the rest as a new dictation.', false],
};
const NOTE_FAILURES = {
  ceiling: 'This dictation has reached its limit.',
  hold: 'Writing the note is paused on this installation. Try again later, or discard it.',
  busy: 'Writing the note is busy. Try again in a few minutes, or discard it.',
  unavailable: 'Writing the note is not available right now. Try again later, or discard it.',
  // IDEN-4 of B1's refutation: a write in a version of its note type the library has retired - Try again writes it in
  // the current version at once
  retired: 'This note type was updated after this dictation started. Press Try again to write the note in the new version now, or discard it.',
  unknown: 'Writing the note was interrupted, and whether it finished is not known. It can be tried again once it has been checked.',
  reconcile: 'Writing the note was interrupted, and whether it finished is not known. It can be tried again once it has been checked.',
  too_long: 'The note could not be finished. Try again.',
};
const STATE_LABELS = {
  recording: 'Recording, not finished', transcribing: 'Transcribing', transcribed: 'Words ready to check',
  writing: 'Writing the note', review: 'Note ready to review', signed: 'Signed', failed: 'Needs your action',
  choosing: 'Choose the note type',
};
const REASON_LABELS = {
  filler: 'Filler', spoken_command: 'Spoken command', not_for_the_note: 'Not for the note',
  self_correction: 'Self-correction', repetition: 'Repetition', identifier: 'The patient\'s identity', other: 'Other',
};
// The lead's B4 brief (repair 3's left item, after D800 (1) removed Keep this one): a self-correction's or a
// repetition's entry says, in fixed words, how to keep the first version
const FIRST_VERSION_TEXT = 'To keep the first version instead, edit that value.';
// D859 (N3): an entry whose words a sentence or a cell prints (used_and_set_aside) is drawn under 'Not in the note',
// its card saying they print now; D885 (3): its one Leave it out names every place, and this line no button (R11-VIEW-3)
const USED_ENTRY_TEXT = 'These words print in the note now: an answer takes them out only of the places it names.';
// The lead's D811 (2): words inside a table row's part (or before a table's first row) are that row's item's - one item,
// no one-by-one answer: their entry (the review's `within`, the item's id) says so; the item shows the part beside the
// row it prints, and is marked only when the server marks it (D811 (3): the reads only add marks)
const IN_ITEM_TEXT = 'These words are answered with their row\'s item, under Questions and gaps.';
// the lead's D818 (F) (ROWS-R4-7): an entry inside the words before a table's first row - there is no row: its item is
// the one of those words
const BEFORE_ITEM_TEXT = 'These words are answered with the item of the words said before the table\'s first row, under Questions and gaps.';
// D818 (E): while a row's row item asks words, the row's other Deletes - the grid's, a marked item's, the row check's - are
// held (lane N refuses them 'held'); its own Delete the row names its part and says every word it leaves out
const ROW_ITEM_HELD_TEXT = 'Held until you answer the words this row leaves out, under Questions and gaps';
const PART_ROW_TEXT = 'It prints:';
const MACHINE_WORD = /^[a-z][a-z0-9_]*$/;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const OFFSETS = /^[0-9]+(?:,[0-9]+)*$/;
const HTML_ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#x27;', '`': '&#x60;' };

// The browser objects the page uses, each reached through here so the node tests can put fakes in their place.
const env = {
  fetch: (...args) => globalThis.fetch(...args),
  media: () => globalThis.navigator?.mediaDevices,
  AudioContext: () => globalThis.AudioContext,
  AudioWorkletNode: () => globalThis.AudioWorkletNode,
  BroadcastChannel: () => globalThis.BroadcastChannel,
  storage: () => globalThis.localStorage,
  now: () => (typeof globalThis.performance?.now === 'function' ? globalThis.performance.now() : Date.now()),
  wall: () => Date.now(),
  setTimeout: (fn, ms) => globalThis.setTimeout(fn, ms),
  clearTimeout: id => globalThis.clearTimeout(id),
  uuid: () => globalThis.crypto.randomUUID(),
  assign: url => globalThis.location.assign(url),
  hash: () => String(globalThis.location?.hash || ''),
  setHash: value => { globalThis.location.hash = value; },
  document: () => (typeof document === 'undefined' ? null : document),
  listen: (type, handler) => globalThis.addEventListener?.(type, handler),
};

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"'`]/g, ch => HTML_ESCAPES[ch]);
}

function text(value) {
  return typeof value === 'string' ? value : '';
}

function items(value) {
  return Array.isArray(value) ? value.filter(item => item && typeof item === 'object' && !Array.isArray(item)) : [];
}

function strings(value) {
  return Array.isArray(value) ? value.filter(item => typeof item === 'string') : [];
}

function $(selector) {
  return env.document()?.querySelector(selector) || null;
}

function $$(selector) {
  return [...(env.document()?.querySelectorAll(selector) || [])];
}

function durationText(samples) {
  const total = Math.floor(Math.max(0, samples) / OUTPUT_RATE);
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`;
}

function delay(ms) {
  return new Promise(resolve => env.setTimeout(resolve, ms));
}

// --- the digest of the text the page showed (the sign request's N12 value; the server composes the same text again) ---
const DIGEST_START = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19];
const DIGEST_ROUND = [
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
  0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
  0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
  0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
  0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
  0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
  0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
  0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
];

function rotate(value, by) {
  return (value >>> by) | (value << (32 - by));
}

// The standard 256-bit digest (FIPS 180-4) of the text's UTF-8 bytes, as 64 lower-case hex digits.
function textDigest(value) {
  const bytes = new TextEncoder().encode(String(value));
  const total = Math.ceil((bytes.length + 9) / 64) * 64;
  const padded = new Uint8Array(total);
  padded.set(bytes);
  padded[bytes.length] = 0x80;
  const view = new DataView(padded.buffer);
  const bits = bytes.length * 8;
  view.setUint32(total - 8, Math.floor(bits / 0x100000000));
  view.setUint32(total - 4, bits >>> 0);
  const h = DIGEST_START.slice();
  const w = new Uint32Array(64);
  for (let offset = 0; offset < total; offset += 64) {
    for (let i = 0; i < 16; i++) w[i] = view.getUint32(offset + i * 4);
    for (let i = 16; i < 64; i++) {
      const s0 = rotate(w[i - 15], 7) ^ rotate(w[i - 15], 18) ^ (w[i - 15] >>> 3);
      const s1 = rotate(w[i - 2], 17) ^ rotate(w[i - 2], 19) ^ (w[i - 2] >>> 10);
      w[i] = (w[i - 16] + s0 + w[i - 7] + s1) >>> 0;
    }
    let [a, b, c, d, e, f, g, k] = h;
    for (let i = 0; i < 64; i++) {
      const t1 = (k + (rotate(e, 6) ^ rotate(e, 11) ^ rotate(e, 25)) + ((e & f) ^ (~e & g)) + DIGEST_ROUND[i] + w[i]) >>> 0;
      const t2 = ((rotate(a, 2) ^ rotate(a, 13) ^ rotate(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) >>> 0;
      k = g;
      g = f;
      f = e;
      e = (d + t1) >>> 0;
      d = c;
      c = b;
      b = a;
      a = (t1 + t2) >>> 0;
    }
    const next = [a, b, c, d, e, f, g, k];
    for (let i = 0; i < 8; i++) h[i] = (h[i] + next[i]) >>> 0;
  }
  w.fill(0);
  padded.fill(0);
  return h.map(word => word.toString(16).padStart(8, '0')).join('');
}

// --- the idle timer: the doctors' protocol, copied (app.js B5) ---------------------------------------------------------
const idle = {
  deadline: 0, idleEnd: 0, capEnd: 0, warningMs: 120000, lastPing: 0, pinging: null, checking: null, timer: 0, closedAt: null,
  channel: null, gone: false, started: false, session: '', capClosed: 0, held: 0, warned: false,
};

function seconds(value) {
  const number = Number(value);
  return Number.isFinite(number) && number >= 0 ? number : null;
}

// The seconds the server put on the page (studio.sessions.page_config) and the session's tag, read as app.js reads them.
function pageSession(dataset) {
  const data = dataset || {};
  const number = value => (typeof value === 'string' && value.trim() !== '' ? seconds(value) : null);
  return { idle: number(data.idleSeconds), cap: number(data.capSeconds), warning: number(data.warningSeconds),
    session: typeof data.session === 'string' ? data.session : '' };
}

function armFromPage(dataset, now = env.wall()) {
  const config = pageSession(dataset);
  idle.session = config.session;
  adoptDeadline(now + (config.idle ?? DEFAULT_IDLE_SECONDS) * 1000, config.warning === null ? null : config.warning * 1000,
    false, config.cap === null ? null : now + config.cap * 1000);
}

// Every message names this tab's session; a BroadcastChannel, else the one storage key the channel falls back to.
function shareSession(message) {
  const data = { ...message, session: idle.session, at: env.wall() };
  try {
    if (idle.channel) {
      idle.channel.postMessage(data);
      return;
    }
  } catch {
    // fall through to the storage events
  }
  try {
    env.storage().setItem(SESSION_CHANNEL, JSON.stringify(data));
  } catch {
    // no storage here: this tab keeps its own timer
  }
}

// Another tab's news: acted on when it is of this tab's session; any other (session_news.js's {type: 'page'} of
// another session included) makes this tab ask the server which session it is in, marked a poll, never adopt it.
function receiveSession(message) {
  if (!message || typeof message !== 'object' || idle.gone) return;
  if (message.session !== idle.session) {
    checkSession();
    return;
  }
  if (message.type === 'deadline') adoptDeadline(Number(message.deadline), Number(message.warningMs), false, Number(message.cap));
  else if (message.type === 'signed-out') leaveSignedOut(message.reason === 'idle' ? 'idle' : 'expired');
}

function openSessionChannel() {
  try {
    const Channel = env.BroadcastChannel();
    idle.channel = typeof Channel === 'function' ? new Channel(SESSION_CHANNEL) : null;
    if (idle.channel) idle.channel.onmessage = event => receiveSession(event.data);
  } catch {
    idle.channel = null;
  }
  try {
    env.listen('storage', event => {
      if (event.key !== SESSION_CHANNEL || !event.newValue) return;
      try {
        receiveSession(JSON.parse(event.newValue));
      } catch {
        // not a message of this protocol
      }
    });
  } catch {
    // no storage events here
  }
}

function idleStep(deadline, warningMs, now) {
  if (!Number.isFinite(deadline) || deadline <= 0) return { step: 'wait', in: null, left: null };
  if (now >= deadline) return { step: 'out', in: 0, left: 0 };
  if (now >= deadline - warningMs) return { step: 'warn', in: deadline - now, left: deadline - now };
  return { step: 'wait', in: deadline - warningMs - now, left: deadline - now };
}

function adoptDeadline(deadline, warningMs, share = true, cap = null) {
  if (Number.isFinite(warningMs) && warningMs > 0) idle.warningMs = warningMs;
  let moved = false;
  if (Number.isFinite(deadline) && deadline > idle.idleEnd) {
    idle.idleEnd = deadline;
    moved = true;
  }
  if (Number.isFinite(cap) && cap > 0 && (!idle.capEnd || cap < idle.capEnd)) {
    idle.capEnd = cap;
    moved = true;
  }
  if (!moved) return;
  idle.deadline = idle.capEnd ? Math.min(idle.idleEnd, idle.capEnd) : idle.idleEnd;
  if (share) shareSession({ type: 'deadline', deadline: idle.idleEnd, cap: idle.capEnd, warningMs: idle.warningMs });
  scheduleIdle();
}

function applySessionAnswer(data, share) {
  const tag = typeof data?.session === 'string' ? data.session : '';
  if (tag && idle.session && tag !== idle.session) {
    leaveSignedOut('expired');
    return;
  }
  const left = seconds(data?.idle_seconds);
  const cap = seconds(data?.cap_seconds);
  const lead = seconds(data?.warning_seconds);
  const now = env.wall();
  if (left !== null) adoptDeadline(now + left * 1000, lead === null ? null : lead * 1000, share, cap === null ? null : now + cap * 1000);
}

function sendActivity() {
  if (idle.gone) return Promise.resolve();
  if (idle.pinging) return idle.pinging;
  idle.lastPing = env.wall();
  idle.pinging = (async () => {
    try {
      applySessionAnswer(await api(ACTIVITY_URL, { method: 'POST', json: {} }), true);
    } catch (error) {
      if (error?.status !== 401) idle.lastPing = env.wall() - ACTIVITY_EVERY_MS + RETRY_MS;
    } finally {
      idle.pinging = null;
    }
  })();
  return idle.pinging;
}

function checkSession() {
  if (idle.gone) return Promise.resolve();
  if (idle.checking) return idle.checking;
  idle.checking = (async () => {
    try {
      applySessionAnswer(await api(ACTIVITY_URL, { method: 'POST', json: {}, poll: true }), false);
    } catch {
      // a 401 has already ended the page; offline, the timer stands
    } finally {
      idle.checking = null;
    }
  })();
  return idle.checking;
}

function noteInput() {
  if (idle.gone || idle.pinging) return;
  if (env.wall() - idle.lastPing >= ACTIVITY_EVERY_MS) sendActivity();
}

// DS-D-7: a held talk button is the doctor's input, so it pings at most once a minute while held; a released one is a
// doctor thinking or away, and counts as nothing.
function holdPings(held) {
  env.clearTimeout(idle.held);
  idle.held = 0;
  if (!held || idle.gone) return;
  noteInput();
  const tick = () => {
    noteInput();
    idle.held = env.setTimeout(tick, ACTIVITY_EVERY_MS);
  };
  idle.held = env.setTimeout(tick, ACTIVITY_EVERY_MS);
}

function capFirst() {
  return Boolean(idle.capEnd) && idle.capEnd <= idle.idleEnd;
}

function warningTitle(ms) {
  const minutes = Math.max(1, Math.ceil(ms / 60000));
  const unit = minutes === 1 ? 'minute' : 'minutes';
  return capFirst() ? `Your session ends in ${minutes} ${unit}` : `You will be signed out in ${minutes} ${unit}`;
}

function scheduleIdle() {
  env.clearTimeout(idle.timer);
  if (idle.gone) return;
  const next = idleStep(idle.deadline, idle.warningMs, env.wall());
  if (next.step === 'out') {
    signOutIdle(capFirst() ? 'expired' : 'idle');
    return;
  }
  if (next.step === 'warn' && !(capFirst() && idle.capClosed === idle.capEnd)) showIdleWarning(next.left);
  else hideIdleWarning();
  if (next.in === null) return;
  idle.timer = env.setTimeout(scheduleIdle, next.step === 'warn' ? Math.min(1000, next.in) : Math.max(1000, next.in));
}

// The idle warning releases the microphone (a take ends at once, its segment is sent); the doctor arms it again by
// coming back to the Dictate screen.
function showIdleWarning(left) {
  if (!idle.warned) {
    idle.warned = true;
    pauseRecording('idle-warning');
  }
  const dialog = $('#idleDialog');
  if (!dialog) return;
  const title = $('#idleTitle');
  if (title) title.textContent = warningTitle(left);
  const copy = $('#idleText');
  if (copy) copy.textContent = capFirst() ? SESSION_CAP_TEXT : IDLE_TEXT;
  const stay = $('#idleStay');
  if (stay) stay.hidden = capFirst();
  const close = $('#idleClose');
  if (close) close.hidden = !capFirst();
  if (dialog.open) return;
  // D627 (R5-SIGN-1): the warning, which opens by itself, covers no open act box - it closes first, its act cancelled
  const cancelled = closeActs();
  openBox(dialog);
  if (cancelled) {
    showError(ERROR_BOXES[page.screen] || 'noteError', cancelled);
    announce(cancelled);
    // said through the check of his lines, and once more at its end, which then opens no box (showNote)
    if (page.screen === 'note') page.checkSaid = { id: page.dictationId, words: cancelled, stays: true };
  }
}

function hideIdleWarning() {
  const dialog = $('#idleDialog');
  const was = idle.warned;
  idle.warned = false;
  if (dialog?.open) {
    dialog.close();
    idle.closedAt = env.now();  // A5-1: a click this soon after acts on nothing (onClick)
  }
  if (was) maybeArm();
}

function leaveSignedOut(reason) {
  if (idle.gone) return;
  idle.gone = true;
  env.clearTimeout(idle.timer);
  endAll('signed-out');
  goToLogin(reason);
}

function sessionEnded(reason) {
  if (!idle.gone) shareSession({ type: 'signed-out', reason });
  idle.gone = true;
  env.clearTimeout(idle.timer);
  endAll('session-ended');
  goToLogin(reason);
}

function signOutIdle(reason = 'idle') {
  if (idle.gone) return;
  idle.gone = true;
  env.clearTimeout(idle.timer);
  shareSession({ type: 'signed-out', reason });
  endAll('idle-end');
  page.leaving = true;
  const form = $('#signoutForm');
  if (!form) return;
  form.setAttribute('action', `/logout/?reason=${reason === 'expired' ? 'expired' : 'idle'}`);
  form.submit?.();
}

function goToLogin(reason = 'expired') {
  if (page.leaving) return;
  page.leaving = true;
  env.assign(`/login/?${new URLSearchParams({ reason, next: PAGE_PATH })}`);
}

function goToAccount() {
  if (page.leaving) return;
  endAll('password-change');
  page.leaving = true;
  env.assign(ACCOUNT_REQUIRED_URL);
}

// The sign-out form sent (the idle end submits it too): every tab of the session is told, and this one wipes first.
function onSignOut() {
  if (!idle.gone) shareSession({ type: 'signed-out', reason: 'expired' });
  idle.gone = true;
  env.clearTimeout(idle.timer);
  endAll('sign-out');
}

function startIdleWatch(dataset) {
  if (idle.started) return;
  idle.started = true;
  armFromPage(dataset);
  openSessionChannel();
  const doc = env.document();
  for (const type of ACTIVITY_INPUTS) doc?.addEventListener(type, noteInput, { capture: true, passive: true });
  doc?.addEventListener('visibilitychange', () => { if (!doc.hidden) scheduleIdle(); });
  $('#signoutForm')?.addEventListener('submit', onSignOut);
  sendActivity();
}

// --- the server ---------------------------------------------------------------------------------------------------------
class ApiError extends Error {
  constructor(message, status = 0, data = null) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

function readCookie(cookies, name) {
  for (const part of String(cookies || '').split(';')) {
    const index = part.indexOf('=');
    if (index < 0 || part.slice(0, index).trim() !== name) continue;
    try {
      return decodeURIComponent(part.slice(index + 1).trim());
    } catch {
      return '';
    }
  }
  return '';
}

// Release 4's look (the join of 2026-12-02): the theme a doctor chose in CPT Studio's top bar is the cookie app.js writes
// (THEME_COOKIE there, light or dark). Read at load, it sets <html data-theme> as app.js does, so both studios show the
// one choice; with none the page follows the device (dictation.css). Read only: this page has no switch and writes no
// cookie.
const THEME_COOKIE = 'cpt_theme';
function startTheme(doc) {
  const chosen = readCookie(doc?.cookie, THEME_COOKIE);
  const root = doc?.documentElement;
  if (root?.dataset && (chosen === 'light' || chosen === 'dark')) root.dataset.theme = chosen;
}

function csrfValue() {
  const doc = env.document();
  const name = globalThis.location?.protocol === 'https:' ? '__Host-cptstudio_csrf' : 'cptstudio_csrf';
  return readCookie(doc?.cookie, name) || $('input[name="csrfmiddlewaretoken"]')?.value || '';
}

function signedOutReason(data) {
  return data?.error === 'signed_out' && data.reason === 'idle' ? 'idle' : 'expired';
}

function isClientOutdated(status, data) {
  return status === 409 && Boolean(data) && typeof data === 'object' && data.error_code === 'client_outdated';
}

function errorText(status, data) {
  const served = typeof data?.error === 'string' ? data.error.trim() : '';
  if (served && !MACHINE_WORD.test(served)) return served;
  if (status === 429) return 'Too many requests in a short time. Wait a minute, then try again.';
  if (status === 400) return 'This could not be saved. Check what you typed and try again.';
  if (status === 404) return GONE_TEXT;
  if (status === 409) return 'This is not available right now. The page now shows the latest.';
  if (status === 413) return 'This piece of the recording is too large to send.';
  if (status >= 500) return 'The server could not do this just now. Try again in a moment.';
  return 'This did not work. Reload the page and try again.';
}

// The dictation a path names, for a 404 that means it was discarded or deleted elsewhere.
function dictationOf(path) {
  const match = /^\/api\/dictations\/([0-9a-f-]{36})(?:[/?]|$)/.exec(path);
  return match && UUID.test(match[1]) ? match[1] : '';
}

// A dictation's own address names its id (PG2-2: Finish once went to /api/dictations//finish, whose HTML 404 read as the
// gate's and ended every other dictation's pause): an address without one is never sent.
const DICTATION_PATH = /^\/api\/dictations\/[0-9a-f-]{36}(?:[/?]|$)/;

async function call(path, { method = 'GET', json, body, headers: extra = {}, poll = false } = {}) {
  if (path.startsWith(`${API}/`) && !DICTATION_PATH.test(path)) throw new ApiError(UNREADABLE_TEXT, -1);
  const headers = { Accept: 'application/json', [CLIENT_HEADER]: CLIENT_VERSION, ...extra };
  if (poll) headers[POLL_HEADER] = '1';
  if (method !== 'GET') headers['X-CSRFToken'] = csrfValue();
  let payload = body;
  if (json !== undefined) {
    headers['Content-Type'] = 'application/json';
    payload = JSON.stringify(json);
  }
  let response;
  try {
    response = await env.fetch(path, { method, headers, body: payload, credentials: 'same-origin', cache: 'no-store' });
  } catch {
    throw new ApiError(OFFLINE_TEXT, 0);
  }
  const isJson = (response.headers?.get?.('Content-Type') || '').includes('application/json');
  if (response.status === 401 || (response.redirected && String(response.url || '').includes('/login'))) {
    const answer = isJson ? await response.json().catch(() => null) : null;
    sessionEnded(signedOutReason(answer));
    throw new ApiError(SIGNED_OUT_TEXT, 401);
  }
  return { response, isJson };
}

// One call to a Dictation route or the session ping: a 401 ends the page (every tab is told), a forced password change
// goes to the account page, an old build is told to reload, the gate's own 404 (Dictation switched off for this
// account) and a 404 of the dictation itself are ends of the wipe list. An act's answer may be empty; a read must be JSON.
async function api(path, options = {}) {
  const { response, isJson } = await call(path, options);
  const data = isJson ? await response.json().catch(() => null) : null;
  if (response.status === 403 && data?.error === 'password_change_required') {
    goToAccount();
    throw new ApiError('Choose a new password to continue.', 403, data);
  }
  if (isClientOutdated(response.status, data)) {
    showUpdateNotice();
    throw new ApiError(OUTDATED_TEXT, 409, data);
  }
  if (response.status === 404 && path.startsWith('/api/dictation')) {
    if (!isJson) {
      studioGone();
      throw new ApiError(OFF_TEXT, 404, data);
    }
    const gone = dictationOf(path);
    if (gone) dictationGone(gone);
  }
  if (!response.ok) throw new ApiError(errorText(response.status, data), response.status, data);
  if (data && typeof data === 'object') return data;
  // an act's empty answer reads as done - but not one that must be lane A's own (R3AP-6: a segment's)
  if ((options.method || 'GET') !== 'GET' && !options.answer) return {};
  throw new ApiError(UNREADABLE_TEXT, response.status);
}

// A part of the stored recording, as bytes (V1-D-4); never cached (every Dictation answer is no-store).
async function apiBytes(path) {
  const { response, isJson } = await call(path);
  if (!response.ok) {
    const data = isJson ? await response.json().catch(() => null) : null;
    if (response.status === 404 && !isJson) studioGone();
    else if (response.status === 404) dictationGone(dictationOf(path));
    throw new ApiError(errorText(response.status, data), response.status, data);
  }
  return new Uint8Array(await response.arrayBuffer());
}

function retryable(error) {
  const status = error?.status ?? 0;
  return status === 0 || status === 429 || status >= 500;
}

// --- capture counts and edge counts (V1-D-24, V1-D-12 (c)) -----------------------------------------------------------
// A take's two capture flags: its sample count off its own clock (the press to its last release, or to the cut that
// ended it) plus its pre-roll and post-roll as applied by more than 1%; and 0.1% or more of its samples at full scale.
function captureFlags(take, receivedAt) {
  const end = take.releaseT ?? take.cutT ?? receivedAt;
  const clockMs = end - take.pressT;
  const expected = clockMs * SAMPLES_PER_MS + take.preroll + take.postroll;
  const drift = !(Number.isFinite(expected) && expected >= 0) || Math.abs(take.samples - expected) > DRIFT_SHARE * expected;
  const clipped = take.samples > 0 && take.fullScale >= CLIP_SHARE * take.samples;
  return { drift, clipped };
}

function offsetsOf(value) {
  if (typeof value === 'string') return value === '' ? [] : OFFSETS.test(value) ? value.split(',').map(Number) : null;
  if (Array.isArray(value)) return value.every(Number.isSafeInteger) ? value.slice() : null;
  return value === undefined || value === null ? [] : null;
}

// The takes the stored offsets describe, as lane A stores them (each segment's presses, pre-rolls and releases are
// offsets into that segment's own samples, DICT-R-7; its `size` in bytes places it in the recording): a take's first
// sample is its press less its pre-roll; it ends where the next take begins, the last at the recording's end; its
// release is the one release inside it, else its end (it was cut). A take after the first whose pre-roll is shorter than
// the full ring is a seam: the page arms the ring full before the first press of a dictation that already holds audio,
// so only a cut at the previous take's last sample shortens it. null when the offsets cannot be read (no counts then).
function storedTakes(segments, prerollFull) {
  const presses = [];
  const prerolls = [];
  const releases = [];
  let base = 0;
  for (const segment of items(segments).slice().sort((a, b) => a.index - b.index)) {
    const p = offsetsOf(segment.presses);
    const r = offsetsOf(segment.prerolls);
    const e = offsetsOf(segment.releases);
    if (!p || !r || !e || p.length !== r.length || !Number.isSafeInteger(segment.size / 2)) return null;
    presses.push(...p.map(at => base + at));
    prerolls.push(...r);
    releases.push(...e.map(at => base + at));
    base += segment.size / 2;
  }
  const takes = presses.map((press, k) => ({ press, preroll: prerolls[k], first: press - prerolls[k] }))
    .sort((a, b) => a.first - b.first);
  takes.forEach((take, k) => {
    take.end = k + 1 < takes.length ? takes[k + 1].first : base;
    const inside = releases.filter(at => at >= take.press && at <= take.end);
    take.release = inside.length ? Math.max(...inside) : take.end;
    take.seam = k > 0 && take.preroll < prerollFull;
  });
  return takes;
}

function msOf(secondsValue) {
  return Math.round(secondsValue * 1e6) / 1e3;
}

// Counts (1) and (1b) over the stored answer's word times: a take's first word starting less than EDGE_MS after the
// take's first sample (or before it) is at risk, as is a last word ending less than EDGE_MS before the take's last sample
// ends (or after it); neither is counted at a seam, where no sample was lost. A take spans its first sample's start,
// first / 16 ms, to its last sample's end, end / 16 ms. Also the two tallies the first doctor's gate
// needs five of: takes with a whole pre-roll whose first word began before the press, and takes ending at a measured
// edge whose last word ended after the release. Numbers only.
function edgeCounts(takes, words, prerollFull) {
  const timed = items(words).filter(word => Number.isFinite(word.start) && Number.isFinite(word.end) && word.end >= word.start)
    .sort((a, b) => a.start - b.start || a.end - b.end);
  const counts = { takes: takes.length, first_at_risk: 0, last_at_risk: 0, began_before_press: 0, ended_after_release: 0 };
  takes.forEach((take, k) => {
    const next = takes[k + 1];
    const fromMs = take.first / SAMPLES_PER_MS;
    const endMs = take.end / SAMPLES_PER_MS;
    const inside = timed.filter(word => msOf(word.end) > fromMs && msOf(word.start) < endMs);
    if (!inside.length) return;
    const firstWord = inside[0];
    const lastWord = inside.reduce((a, b) => (b.end > a.end ? b : a));
    if (!take.seam) {
      if (msOf(firstWord.start) - fromMs < EDGE_MS) counts.first_at_risk += 1;
      if (take.preroll >= prerollFull && msOf(firstWord.start) < take.press / SAMPLES_PER_MS) counts.began_before_press += 1;
    }
    if (!(next && next.seam)) {
      if (endMs - msOf(lastWord.end) < EDGE_MS) counts.last_at_risk += 1;
      if (msOf(lastWord.end) > take.release / SAMPLES_PER_MS) counts.ended_after_release += 1;
    }
  });
  return counts;
}

// --- segments ---------------------------------------------------------------------------------------------------------
// Takes cut into segments of SEGMENT_SAMPLES (15 seconds). The worklet's offsets are the dictation's; each segment is sent
// with offsets into its own samples, as lane A takes them and lane W reads them (DICT-R-7; SPEC 3.2: "the sample offsets
// where presses start in this segment"): the press and pre-roll of each take whose press sample is in it (below its
// sample count), and the last release of each take released in it (at most its sample count). A full segment stays open
// until a later sample arrives, and from a release (or Finish) until its take's end is reported, every segment that may
// hold the release stays open (`holdFrom`): its take's end comes a post-roll later, when the next segment may have begun.
class Segmenter {
  constructor({ startOffset = 0, nextIndex = 1, segmentSamples = SEGMENT_SAMPLES, maxSegments = MAX_SEGMENTS } = {}) {
    this.offset = startOffset;
    this.nextIndex = nextIndex;
    this.segmentSamples = segmentSamples;
    this.maxSegments = maxSegments;
    this.open = [];
    this.sealed = [];
    this.pending = [];
    this.full = false;
    this.lost = 0;
    this.holdFrom = -1;
  }

  openSegment() {
    if (this.nextIndex > this.maxSegments) {
      this.full = true;
      return null;
    }
    const segment = { index: this.nextIndex, start: this.offset, pcm: new Int16Array(this.segmentSamples), length: 0,
      presses: [], prerolls: [], releases: [] };
    this.nextIndex += 1;
    this.open.push(segment);
    return segment;
  }

  append(samples) {
    let at = 0;
    while (at < samples.length) {
      let segment = this.open[this.open.length - 1];
      if (!segment || segment.length === this.segmentSamples) segment = this.openSegment();
      if (!segment) return;
      const n = Math.min(samples.length - at, this.segmentSamples - segment.length);
      segment.pcm.set(samples.subarray(at, at + n), segment.length);
      segment.length += n;
      at += n;
      this.offset += n;
    }
    this.pending = this.pending.filter(start => !this.place(start));
  }

  holding(offset) {
    return this.open.find(segment => offset >= segment.start && offset < segment.start + segment.length) || null;
  }

  place(start) {
    const segment = this.holding(start.press);
    if (!segment) return false;
    segment.presses.push(start.press - segment.start);
    segment.prerolls.push(start.preroll);
    return true;
  }

  noteStart(event) {
    const start = { first: event.first, press: event.press, preroll: event.preroll };
    if (this.place(start)) return;
    if (start.press >= this.offset) this.pending.push(start);  // its press sample has not arrived yet
    else this.lost += 1;
  }

  noteEnd(event) {
    const waiting = this.pending.findIndex(start => start.first === event.first);
    if (waiting >= 0) this.pending.splice(waiting, 1);  // a take cut before its press sample came sends no press
    this.holdFrom = -1;
    if (!(event.samples > 0)) return;  // a take that kept no sample sends nothing
    const segment = this.open.find(item => event.release >= item.start && event.release <= item.start + item.length);
    if (segment) segment.releases.push(event.release - segment.start);
    else this.lost += 1;
  }

  // From a release (or Finish) on, keep open every segment that may hold it: the release comes at or after `offset`.
  hold(offset) {
    this.holdFrom = offset;
  }

  seal(segment) {
    const bytes = new Uint8Array(segment.length * 2);
    const view = new DataView(bytes.buffer);
    for (let i = 0; i < segment.length; i++) view.setInt16(i * 2, segment.pcm[i], true);
    segment.pcm.fill(0);
    return { index: segment.index, start: segment.start, samples: segment.length, bytes, presses: segment.presses,
      prerolls: segment.prerolls, releases: segment.releases, key: '' };
  }

  settle() {
    while (this.open.length > 1 && !(this.holdFrom >= 0 && this.open[0].start + this.open[0].length >= this.holdFrom)) {
      this.sealed.push(this.seal(this.open.shift()));
    }
  }

  sealAll() {
    for (const segment of this.open) this.sealed.push(this.seal(segment));
    this.open = [];
    this.pending = [];
  }

  wipe() {
    for (const segment of this.open) segment.pcm.fill(0);
    for (const segment of this.sealed) segment.bytes.fill(0);
    this.open = [];
    this.sealed = [];
    this.pending = [];
  }
}

// Every upload names the dictation it was recorded for twice: the path's id, and the start key of the Dictate screen
// that recorded it (`X-Dictation-Start`: the start's client_key, or a reopened dictation's own), which lane A checks
// against the dictation's (PAGE-1): a take can never be stored in another dictation.
function segmentHeaders(segment, startKey = '') {
  return {
    'Content-Type': 'application/octet-stream', 'X-Dictation-Segment': String(segment.index), 'X-Dictation-Key': segment.key,
    'X-Dictation-Start': startKey,
    'X-Dictation-Presses': segment.presses.join(','), 'X-Dictation-Prerolls': segment.prerolls.join(','),
    'X-Dictation-Releases': segment.releases.join(','),
  };
}

function sendSegment(dictationId, segment, startKey = '') {
  // R3AP-6: stored only on lane A's own JSON answer, never on a 2xx this page cannot read (a proxy's HTML 200): that is a
  // passing trouble, and the piece is sent again (the same key and index)
  return api(`${API}/${dictationId}/segments`, { method: 'POST', body: segment.bytes, headers: segmentHeaders(segment, startKey),
    answer: true });
}

function appliedSettings(track) {
  let settings = {};
  try {
    settings = (track && typeof track.getSettings === 'function' && track.getSettings()) || {};
  } catch {
    settings = {};
  }
  const kept = {};
  for (const name of ['sampleRate', 'channelCount', 'sampleSize', 'latency', 'echoCancellation', 'noiseSuppression',
    'autoGainControl']) {
    if (typeof settings[name] === 'number' || typeof settings[name] === 'boolean') kept[name] = settings[name];
  }
  return kept;
}

// --- the recorder on the page's side ---------------------------------------------------------------------------------
class Recorder {
  constructor({ dictationId = '', startOffset = 0, nextIndex = 1, prerollMs = 400, postrollMs = 300, workletUrl = '',
    send = sendSegment, onChange = () => {}, startKey = '', form = null } = {}) {
    this.dictationId = dictationId;
    // the Dictate screen (one dictation) this recorder records for, and that dictation's start key (PAGE-1)
    this.startKey = startKey;
    this.form = form;
    this.segmenter = new Segmenter({ startOffset, nextIndex });
    this.prerollSamples = prerollMs * SAMPLES_PER_MS;
    this.postrollSamples = postrollMs * SAMPLES_PER_MS;
    this.postrollMs = postrollMs;
    this.workletUrl = workletUrl;
    this.send = send;
    this.onChange = onChange;
    this.stored = { segments: nextIndex - 1, bytes: startOffset * 2 };
    this.stream = null;
    this.tracks = [];
    this.context = null;
    this.node = null;
    this.source = null;
    this.sink = null;
    this.settings = {};
    this.armed = false;
    this.ready = false;
    this.held = false;
    this.stopped = '';
    this.waiters = [];
    this.takes = [];
    this.capture = { drift: 0, clipped: 0 };
    this.queue = [];
    this.uploading = null;
    this.retries = 0;
    this.failed = null;
    this.wiped = false;
    this.ended = false;
    this.behind = false;  // FAIL-2: a segment could not be sent, or a second one was sealed before the first was stored
  }

  get offset() {
    return this.segmenter.offset;
  }

  async arm() {
    if (this.wiped || this.ended || this.node || this.stopped) return false;
    const media = env.media();
    const Context = env.AudioContext();
    const Node = env.AudioWorkletNode();
    if (!media || typeof media.getUserMedia !== 'function' || typeof Context !== 'function' || typeof Node !== 'function') {
      throw new ApiError(CANNOT_RECORD_TEXT);
    }
    let stream;
    try {
      stream = await media.getUserMedia({ audio: MICROPHONE, video: false });
    } catch {
      throw new ApiError(MIC_REFUSED_TEXT);
    }
    this.stream = stream;
    this.tracks = typeof stream.getTracks === 'function' ? stream.getTracks() : [];
    // ended, wiped, or paused while the browser gave the microphone (its screen left): released at once (PA-5)
    if (this.ended || this.wiped || this.pausing) {
      this.releaseMic();
      return false;
    }
    this.settings = appliedSettings(this.tracks[0]);
    const context = new Context();
    this.context = context;
    try {
      await context.audioWorklet.addModule(this.workletUrl);
    } catch {
      this.releaseMic();
      throw new ApiError(CANNOT_RECORD_TEXT);
    }
    if (this.ended || this.wiped || this.pausing || !this.context) {
      this.releaseMic();
      return false;
    }
    const node = new Node(context, 'dictation-recorder', {
      numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1],
      processorOptions: { prerollSamples: this.prerollSamples, postrollSamples: this.postrollSamples, capSamples: CAP_SAMPLES,
        startOffset: this.segmenter.offset },
    });
    node.port.onmessage = event => this.receive(event.data);
    const source = context.createMediaStreamSource(stream);
    const sink = context.createGain();
    sink.gain.value = 0;
    source.connect(node);
    node.connect(sink);
    sink.connect(context.destination);
    this.node = node;
    this.source = source;
    this.sink = sink;
    if (context.state === 'suspended' && typeof context.resume === 'function') await context.resume();
    this.armed = true;
    // a dictation that already holds audio waits for a full ring before its first press, so a short pre-roll there is
    // always a seam (storedTakes)
    this.ready = this.segmenter.offset === 0;
    this.onChange();
    return true;
  }

  receive(message) {
    const audio = message && message.audio;
    if (this.wiped || !message || typeof message !== 'object') {
      if (audio && typeof audio.fill === 'function') audio.fill(0);
      return;
    }
    if (audio && audio.length) {
      this.segmenter.append(audio);
      audio.fill(0);
    }
    for (const event of items(message.events)) this.handle(event);
    this.segmenter.settle();
    this.collect();
    // a second sealed segment while the first is still not stored: the connection cannot keep up, so the recording
    // stops here rather than pile up audio only this page holds (FAIL-2)
    if (this.queue.length > 1 && !this.stopped) this.behind = true;
    if (this.segmenter.full && !this.stopped) this.cutNow('full');
    this.onChange();
  }

  handle(event) {
    if (event.type === 'take-start') {
      this.segmenter.noteStart(event);
    } else if (event.type === 'take-end') {
      this.segmenter.noteEnd(event);
      if (event.samples > 0) {
        const flags = captureFlags(event, env.now());
        if (flags.drift) this.capture.drift += 1;
        if (flags.clipped) this.capture.clipped += 1;
        this.takes.push({ first: event.first, press: event.press, preroll: event.preroll, release: event.release,
          end: event.end, seam: Boolean(event.seam) });
      }
    } else if (event.type === 'ring-full') {
      this.ready = true;
    } else if (event.type === 'continued') {
      this.segmenter.hold(-1);  // a press inside the post-roll: the release is void, the take goes on
    } else if (event.type === 'stopped') {
      this.stopped = typeof event.reason === 'string' ? event.reason : 'stopped';
      this.held = false;
      const waiting = this.waiters;
      this.waiters = [];
      for (const resolve of waiting) resolve();
      if (this.stopped === 'cap' || this.stopped === 'full') {
        this.segmenter.sealAll();
        this.collect();
        this.releaseMic();
        if (typeof page.onCap === 'function') page.onCap(this);
      } else if (this.stopped === 'refused') {
        // the server refused a segment: nothing more can be sent, so nothing more is recorded and the microphone is off
        this.releaseMic();
      }
    }
  }

  collect() {
    while (this.segmenter.sealed.length) this.queue.push(this.segmenter.sealed.shift());
    this.pump();
  }

  // Segments go one at a time, in order; one that failed for a passing reason is sent again with the same index and
  // key; one the server refused stops the sending and says why.
  pump() {
    if (this.uploading || !this.dictationId || this.wiped || this.failed || !this.queue.length) return this.uploading;
    this.uploading = (async () => {
      while (this.queue.length && !this.wiped && !this.failed) {
        const segment = this.queue[0];
        if (!segment.key) segment.key = env.uuid();
        try {
          await this.send(this.dictationId, segment, this.startKey);
          this.stored.segments = segment.index;
          this.stored.bytes += segment.samples * 2;
          segment.bytes.fill(0);
          this.queue.shift();
          this.retries = 0;
          if (this.behind && !this.queue.length) {
            this.behind = false;
            this.onChange();
          }
        } catch (error) {
          if (this.wiped) break;
          if (!retryable(error) && error.message !== UNREADABLE_TEXT) {  // R3AP-6: an unreadable 2xx is sent again
            this.failed = error;
            this.cutNow('refused');
            break;
          }
          // a passing failure is sent again, but the doctor is told at once and the recording stops (FAIL-2)
          this.retries += 1;
          if (!this.behind) {
            this.behind = true;
            this.onChange();
          }
          await delay(Math.min(30000, 1000 * 2 ** Math.min(this.retries, 5)));
        }
      }
    })().finally(() => {
      this.uploading = null;
      this.onChange();
    });
    return this.uploading;
  }

  async sent() {
    while (this.queue.length && !this.wiped && !this.failed && this.dictationId) await this.pump();
    if (this.failed) throw this.failed;
  }

  press() {
    if (!this.node || !this.ready || this.stopped || this.held) return false;
    this.held = true;
    this.node.port.postMessage({ type: 'press', t: env.now() });
    return true;
  }

  release() {
    if (!this.held) return;
    this.held = false;
    this.segmenter.hold(this.segmenter.offset);
    if (this.node) this.node.port.postMessage({ type: 'release', t: env.now() });
  }

  ask(type, reason, waitMs) {
    if (!this.node || this.stopped) return Promise.resolve();
    return new Promise(resolve => {
      const timer = env.setTimeout(resolve, waitMs);
      this.waiters.push(() => {
        env.clearTimeout(timer);
        resolve();
      });
      this.held = false;
      this.segmenter.hold(this.segmenter.offset);  // Finish releases a held take: its release is reported a post-roll later
      this.node.port.postMessage({ type, reason, t: env.now() });
    });
  }

  cutNow(reason) {
    if (this.node && !this.stopped) this.node.port.postMessage({ type: 'cut', reason, t: env.now() });
  }

  // Finish: a running post-roll runs out, the last segment is sealed and sent, the microphone released.
  async finish() {
    await this.ask('finish', 'finished', this.postrollMs + STOP_WAIT_MS);
    this.segmenter.sealAll();
    this.collect();
    this.releaseMic();
    await this.sent();
  }

  // A hidden tab, leaving the screen, the idle warning: the take ends at once, what was recorded is sealed and sent, the
  // microphone released; the buffers are zero once it is sent.
  async pause(reason) {
    await this.ask('cut', reason, STOP_WAIT_MS);
    this.segmenter.sealAll();
    this.collect();
    this.releaseMic();
    await this.sent().catch(() => {});
  }

  // Discard and every end of the wipe list: the take ends at once and nothing more is sent.
  end(reason) {
    this.ended = true;
    this.cutNow(reason);
    this.wipe();
  }

  wipe() {
    this.wiped = true;
    this.segmenter.wipe();
    for (const segment of this.queue) segment.bytes.fill(0);
    this.queue = [];
    const waiting = this.waiters;
    this.waiters = [];
    for (const resolve of waiting) resolve();
    this.releaseMic();
  }

  releaseMic() {
    for (const track of this.tracks) {
      try {
        track.stop();
      } catch {
        // already ended
      }
    }
    try {
      this.source?.disconnect();
    } catch {
      // gone
    }
    try {
      if (this.node) {
        // a message the worklet sent before it stopped may still arrive: its audio is zeroed, never kept
        this.node.port.onmessage = event => {
          const audio = event?.data?.audio;
          if (audio && typeof audio.fill === 'function') audio.fill(0);
        };
        this.node.disconnect();
      }
    } catch {
      // gone
    }
    try {
      this.sink?.disconnect();
    } catch {
      // gone
    }
    const context = this.context;
    this.context = null;
    this.node = null;
    this.source = null;
    this.sink = null;
    this.stream = null;
    this.armed = false;
    this.ready = false;
    this.held = false;
    if (context && context.state !== 'closed' && typeof context.close === 'function') {
      try {
        const closing = context.close();
        if (closing && typeof closing.catch === 'function') closing.catch(() => {});
      } catch {
        // closed meanwhile
      }
    }
  }
}

// --- playback (V1-D-4): the parts fetched in order, joined, decoded, played through Web Audio ----------------------------
class Player {
  constructor(dictationId, parts) {
    this.dictationId = dictationId;
    this.parts = Number.isSafeInteger(parts) && parts > 0 ? parts : 0;
    this.context = null;
    this.buffer = null;
    this.source = null;
    this.loading = null;
    this.wiped = false;
  }

  load() {
    if (this.loading) return this.loading;
    this.loading = (async () => {
      if (!this.parts) throw new ApiError('The recording cannot be played.');
      const pieces = [];
      try {
        for (let part = 0; part < this.parts; part++) pieces.push(await apiBytes(`${API}/${this.dictationId}/audio?part=${part}`));
        if (this.wiped) throw new ApiError(GONE_TEXT);
        const length = pieces.reduce((sum, piece) => sum + piece.length, 0);
        const joined = new Uint8Array(length);
        let at = 0;
        for (const piece of pieces) {
          joined.set(piece, at);
          at += piece.length;
        }
        const Context = env.AudioContext();
        if (typeof Context !== 'function') throw new ApiError(CANNOT_RECORD_TEXT);
        this.context = new Context();
        const copy = joined.buffer.slice(0);
        joined.fill(0);
        this.buffer = await this.context.decodeAudioData(copy);
        if (this.wiped) this.wipe();
        return this.buffer;
      } finally {
        for (const piece of pieces) piece.fill(0);
      }
    })();
    return this.loading;
  }

  stop() {
    try {
      this.source?.stop();
    } catch {
      // not started
    }
    this.source = null;
  }

  async play(from = 0, to = null) {
    const buffer = await this.load();
    if (this.wiped || !this.context) return;
    this.stop();
    const start = Math.max(0, Math.min(from, buffer.duration));
    const end = to === null ? buffer.duration : Math.max(start, Math.min(to, buffer.duration));
    const source = this.context.createBufferSource();
    source.buffer = buffer;
    source.connect(this.context.destination);
    source.start(0, start, end - start);
    this.source = source;
  }

  wipe() {
    this.wiped = true;
    this.stop();
    if (this.buffer) {
      for (let channel = 0; channel < this.buffer.numberOfChannels; channel++) this.buffer.getChannelData(channel).fill(0);
    }
    this.buffer = null;
    const context = this.context;
    this.context = null;
    if (context && context.state !== 'closed') {
      try {
        context.close()?.catch?.(() => {});
      } catch {
        // closed meanwhile
      }
    }
  }
}

// The range a tapped word plays: from half a second before its start to half a second after its end; null when its time
// is missing or wrong (the whole recording plays then).
function hearRange(word) {
  if (!word || !Number.isFinite(word.start) || !Number.isFinite(word.end) || word.end < word.start || word.start < 0) return null;
  return { from: Math.max(0, word.start - HEAR_PAD_S), to: word.end + HEAR_PAD_S };
}

// --- the confirmed words kept on their times after an edit: an alignment of word keys, positions only ----------------
function wordKey(word) {
  return String(word).normalize('NFC').replace(/^\p{P}+|\p{P}+$/gu, '').toLowerCase();
}

function splitWords(value) {
  return String(value).split(/\s+/u).filter(Boolean);
}

const ALIGN_CELLS = 4000000;

// For each typed word, the machine word it keeps the time of (its index), or -1: the common start and end, then the
// longest common run of keys for the middle; a middle too large to align falls back to its machine words' times.
function alignWords(machine, typed) {
  const a = machine.map(word => wordKey(word.text));
  const b = typed.map(wordKey);
  const matched = new Array(b.length).fill(-1);
  let head = 0;
  while (head < a.length && head < b.length && a[head] === b[head]) {
    matched[head] = head;
    head += 1;
  }
  let tail = 0;
  while (tail < a.length - head && tail < b.length - head && a[a.length - 1 - tail] === b[b.length - 1 - tail]) {
    matched[b.length - 1 - tail] = a.length - 1 - tail;
    tail += 1;
  }
  const n = a.length - head - tail;
  const m = b.length - head - tail;
  if (n > 0 && m > 0 && n * m <= ALIGN_CELLS) {
    const table = new Uint32Array((n + 1) * (m + 1));
    for (let i = n - 1; i >= 0; i--) {
      for (let j = m - 1; j >= 0; j--) {
        table[i * (m + 1) + j] = a[head + i] === b[head + j] ? table[(i + 1) * (m + 1) + j + 1] + 1
          : Math.max(table[(i + 1) * (m + 1) + j], table[i * (m + 1) + j + 1]);
      }
    }
    let i = 0;
    let j = 0;
    while (i < n && j < m) {
      if (a[head + i] === b[head + j]) {
        matched[head + j] = head + i;
        i += 1;
        j += 1;
      } else if (table[(i + 1) * (m + 1) + j] >= table[i * (m + 1) + j + 1]) {
        i += 1;
      } else {
        j += 1;
      }
    }
    table.fill(0);
  }
  return matched;
}

// The typed words with the time each keeps: a matched word its machine word's, an added word the stretch between its
// matched neighbours (or none).
function timedWords(machine, typedText) {
  const typed = splitWords(typedText);
  const matched = alignWords(machine, typed);
  return typed.map((word, j) => {
    const i = matched[j];
    if (i >= 0) return { text: word, start: machine[i].start, end: machine[i].end, kept: true };
    let before = j - 1;
    while (before >= 0 && matched[before] < 0) before -= 1;
    let after = j + 1;
    while (after < typed.length && matched[after] < 0) after += 1;
    const from = before >= 0 ? machine[matched[before]].end : null;
    const to = after < typed.length ? machine[matched[after]].start : null;
    return { text: word, start: from, end: to !== null && from !== null && to >= from ? to : null, kept: false };
  });
}

function wordsChanged(machine, typedText) {
  const typed = splitWords(typedText);
  const kept = alignWords(machine, typed).filter(i => i >= 0).length;
  return machine.length - kept + typed.length - kept;
}

// --- what the page draws (HTML from escaped text only) ----------------------------------------------------------------
function templatesOf(shell) {
  return items(shell?.templates).filter(t => typeof t.id === 'string' && Number.isSafeInteger(t.version));
}

function templateTitle(shell, id) {
  return text(templatesOf(shell).find(t => t.id === id)?.title);
}

// Lane A's times of a dictation (types.times: `started`, `signed`, `deletion`), each the server's print-zone text.
function timesOf(row) {
  return row?.times && typeof row.times === 'object' ? row.times : {};
}

// A dictation's name on every screen: its note type's title, read from the page's own templates by lane A's
// `template.id` (the list and the detail send the id, never a title).
function dictationTitle(shell, row) {
  return templateTitle(shell, text(row?.template?.id)) || 'Dictation';
}

// The doctor's own list as lane A sends it (types.list_row): each row's title, `times.started` and `times.deletion`.
function listView(data, shell = page.shell) {
  const rows = items(data?.dictations).filter(row => typeof row.id === 'string' && UUID.test(row.id));
  const open = rows.filter(row => row.state !== 'signed');
  const signed = rows.filter(row => row.state === 'signed');
  const row = item => `<li><button type="button" class="row" data-action="open" data-id="${escapeHtml(item.id)}">`
    + `<span class="row-title">${escapeHtml(dictationTitle(shell, item))}</span><span class="row-time">${escapeHtml(text(timesOf(item).started))}</span>`
    + `<span class="row-state">${escapeHtml(STATE_LABELS[item.state] || 'Open')}</span>`
    + (text(timesOf(item).deletion) ? `<span class="row-note">${escapeHtml(timesOf(item).deletion)}</span>` : '') + '</button></li>';
  const group = (title, entries, empty) => `<h2>${title}</h2>`
    + (entries.length ? `<ul class="rows">${entries.map(row).join('')}</ul>` : `<p class="empty">${empty}</p>`);
  return '<section class="screen" aria-labelledby="listTitle"><div class="screen-head"><h1 id="listTitle">Your dictations</h1>'
    + '<button type="button" class="button primary" data-action="new">New dictation</button></div>'
    + '<p class="form-error" id="listError" role="alert" hidden></p>'
    + group('To finish', open, 'Nothing to finish.') + group('Signed', signed, 'No signed notes yet.') + '</section>';
}

function inputAttrs() {
  return 'autocomplete="off" spellcheck="false"';
}

function signerView(name, editing) {
  if (name && !editing) {
    return `<p class="signer">Signed as <strong id="signerName">${escapeHtml(name)}</strong> `
      + '<button type="button" class="link" data-action="change-name">Change</button></p>';
  }
  return '<div class="signer"><label for="printName">Your name as it prints on your notes</label>'
    + `<input id="printName" type="text" maxlength="120" ${inputAttrs()} value="${escapeHtml(name)}">`
    + '<button type="button" class="button" data-action="save-name">Save</button>'
    + '<p class="form-error" id="nameError" role="alert" hidden></p></div>';
}

function cuesView(template) {
  const cues = items(template?.cues).filter(cue => text(cue.title));
  if (!cues.length) return '';
  return '<div class="cues"><p>Speak in this order. Nothing is filled in for you:</p><ol>'
    + cues.map(cue => `<li><strong>${escapeHtml(cue.title)}</strong>${text(cue.cue) ? ` ${escapeHtml(cue.cue)}` : ''}</li>`).join('')
    + '</ol></div>';
}

// The Dictate screen's two lines (V1-D-21, V1-D-26) are the chosen template's own; in Auto (A7) the shell's own two;
// with no choice, only the lines every offered template shares: once a practice is offered more than one kind of note
// (D562), their lines differ, and an operation's would contradict a procedure's.
function dictateLines(shell, template = null, auto = false) {
  if (template) return strings(template.lines);
  if (auto) return strings(shell?.autoLines);
  const all = templatesOf(shell).map(each => strings(each.lines));
  return all.length ? all[0].filter(line => all.every(lines => lines.includes(line))) : [];
}

function dictateLinesView(shell, template = null, auto = false) {
  return dictateLines(shell, template, auto).map(line => `<p class="dictate-line">${escapeHtml(line)}</p>`).join('');
}

function dictateView(shell, { resume = null, name = '', editingName = false, chosen = AUTO } = {}) {
  const templates = templatesOf(shell);
  const chosenTemplate = templates.find(t => t.id === chosen) || null;
  const head = resume
    ? `<h1 id="dictateTitle">${escapeHtml(dictationTitle(shell, resume))}</h1><p class="note">The recording continues where it stopped.</p>`
    : '<h1 id="dictateTitle">New dictation</h1>';
  const form = resume ? '' : `<div id="signerHolder">${signerView(name, editingName)}</div>`
    + '<div class="field"><label for="template">Template</label><select id="template">'
    + `<option value="${AUTO}"${chosen === AUTO ? ' selected' : ''}>${AUTO_TITLE}</option>`
    + templates.map(t => `<option value="${escapeHtml(t.id)}"${t.id === chosen ? ' selected' : ''}>${escapeHtml(text(t.title))}</option>`).join('')
    + '</select></div>'
    + `<div id="dictateLines">${dictateLinesView(shell, chosenTemplate, chosen === AUTO)}</div>`
    + '<fieldset class="typed"><legend>Typed, never spoken</legend>'
    + TYPED_FIELDS.map(([key, label, kind]) => {
      if (kind === 'select') {
        return `<div class="field"><label for="typed-${key}">${label}</label><select id="typed-${key}" data-typed="${key}">`
          + INSURANCE_CHOICES.map(([value, words]) => `<option value="${value}"${value === 'unknown' ? ' selected' : ''}>${words}</option>`).join('')
          + '</select></div>';
      }
      // a typed value holds at most lane A's 200 characters (limits.typed_field_chars), so no start is refused for it
      return `<div class="field"><label for="typed-${key}">${label}</label><input id="typed-${key}" data-typed="${key}" `
        + `type="${kind}"${kind === 'text' ? ` maxlength="${TYPED_CHARS}"` : ''} ${inputAttrs()}></div>`;
    }).join('')
    + '</fieldset>'
    + `<label class="check"><input type="checkbox" id="attest"> ${escapeHtml(SYNTHETIC_TEXT)}</label>`;
  return `<section class="screen dictate" aria-labelledby="dictateTitle">${head}${form}`
    + `<p class="browser-line">${escapeHtml(BROWSER_TEXT)}</p>`
    + '<div class="talk-row"><button type="button" id="talk" class="talk" aria-pressed="false" disabled>Hold to talk, or hold Space</button>'
    + '<span id="clock" class="clock" aria-live="off">0:00 of 15:00</span></div>'
    + `<p class="press-line">${escapeHtml(PRESS_TEXT)}</p>`
    + `<div id="cues">${cuesView(chosenTemplate || (resume ? templates.find(t => t.id === text(resume.template?.id)) : null))}</div>`
    + '<p class="form-error" id="dictateError" role="alert" hidden></p>'
    + '<div class="actions"><button type="button" class="button" data-action="discard">Discard</button>'
    + '<button type="button" class="button primary" data-action="finish" id="finishButton" disabled>Finish</button></div></section>';
}

// "Transcribing" or "Writing the note", and that processing is paused when the dictation loop's beat is old (SPEC 3.4,
// DICT-R-9: lane A's `processing.responding` false); a refused Discard is shown here, in its own box (`statusError`).
function statusView(detail, words, shell = page.shell) {
  return `<section class="screen" aria-labelledby="statusTitle"><h1 id="statusTitle">${escapeHtml(dictationTitle(shell, detail))}</h1>`
    + `<p class="progress" id="statusWords" role="status">${escapeHtml(words)}</p>`
    + (paused(detail) ? `<p class="note" id="statusPaused">${escapeHtml(PAUSED_TEXT)}</p>` : '')
    + '<p class="note">You may start the next dictation meanwhile.</p>'
    + '<p class="form-error" id="statusError" role="alert" hidden></p>'
    + '<div class="actions"><button type="button" class="button" data-action="list">Your dictations</button>'
    + '<button type="button" class="button" data-action="discard">Discard</button></div></section>';
}

function paused(detail) {
  return detail?.processing?.responding === false;
}

function wordsView(detail, typedText, machine, shell = page.shell) {
  const words = timedWords(machine, typedText);
  return '<section class="screen review" aria-labelledby="wordsTitle"><div class="screen-head">'
    + `<h1 id="wordsTitle">Review: the words</h1><button type="button" class="button" data-action="play-all">Play all</button></div>`
    + `<p class="subtitle">${escapeHtml([dictationTitle(shell, detail), text(timesOf(detail).started)].filter(Boolean).join(' - '))}</p>`
    + '<p class="words" id="words">'
    + words.map((word, i) => `<button type="button" class="word${word.kept ? '' : ' typed'}" data-action="hear" data-i="${i}">${escapeHtml(word.text)}</button>`).join(' ')
    + '</p><div class="field"><label for="fixText">Fix the words by typing. Nothing rewrites your words.</label>'
    + `<textarea id="fixText" rows="10" ${inputAttrs()}>${escapeHtml(typedText)}</textarea></div>`
    + '<p class="form-error" id="wordsError" role="alert" hidden></p>'
    + '<div class="actions"><button type="button" class="button" data-action="discard">Discard</button>'
    + '<button type="button" class="button primary" data-action="confirm-words">Confirm the words</button></div></section>';
}

// The note's printed lines, each drawn exactly as the server composed it (identity lines, header lines, body; lane N's
// review payload `lines`, laid out by lane R's own function: the sign repair's DICT-R-2 to DICT-R-4); the digest the
// Sign request carries is of these very strings, joined by line breaks (N12).
function noteLines(review) {
  return items(review?.lines).filter(line => typeof line.text === 'string');
}

function shownText(review) {
  return noteLines(review).map(line => line.text).join('\n');
}

// Lane B's B1 (BUILD-PLAN 3.7; BP-11): a table section's rows are lines of kind 'row', one a row, each carrying its cells
// (lane N's review `cells`: one a column, in column order, each {column, title, text, sentences}); one run of row lines
// of one section is one table, drawn as one (tableView) and read back as one (drawnLines).
const ROW_SEPARATOR = '; ';
const LABEL_SEPARATOR = ': ';

function sameTable(before, line) {
  return Boolean(before) && before.kind === 'row' && line.kind === 'row' && before.section === line.section;
}

// BP-11's row line, the page's one copy of lane R's rule (dictation/render/note_document.printed_row): each cell that
// holds words, after its column's title and ': ', in column order, joined by '; '. The page reads a row line back by it
// from the cells and titles it drew (drawnLines), never from the payload's text: the server signs only when the digest
// of the text so read is the text it composes (N12).
function rowText(titles, cells) {
  return cells.map((cell, at) => (cell ? `${titles[at]}${LABEL_SEPARATOR}${cell}` : '')).filter(Boolean).join(ROW_SEPARATOR);
}

// Release 4.5 (the lead's D958): a cell's bold run as lane N names it - `strong`, [i, j], its words i to j by the one
// space they are joined with - or null for none (and for anything that is no run inside the cell's words: the page never
// draws a run of its own). cellWords draws it: the words before it in a plain .cell-lead span, the run in <strong>, the
// words after it plain - the joining words keep their weight and size, never greyed or shrunk - and drawnRuns reads it
// back from that drawing, as drawnLines reads each row line back from its cells.
function cellRun(cell) {
  const run = cell?.strong;
  const words = text(cell?.text);
  if (!words || !Array.isArray(run) || run.length !== 2 || !run.every(Number.isSafeInteger)) return null;
  return run[0] >= 0 && run[0] <= run[1] && run[1] < words.split(' ').length ? run : null;
}

function cellWords(cell) {
  const run = cellRun(cell);
  if (!run) return escapeHtml(text(cell?.text));
  const words = text(cell.text).split(' ');
  const lead = run[0] ? `<span class="cell-lead">${escapeHtml(`${words.slice(0, run[0]).join(' ')} `)}</span>` : '';
  const after = run[1] + 1 < words.length ? escapeHtml(` ${words.slice(run[1] + 1).join(' ')}`) : '';
  return `${lead}<strong>${escapeHtml(words.slice(run[0], run[1] + 1).join(' '))}</strong>${after}`;
}

// The sentences a line holds: a line's own, and on a row line each cell's (a cell is a sentence, acted on by its id).
function lineSentences(line) {
  return items(line?.sentences).concat(...items(line?.cells).map(cell => items(cell.sentences)));
}

// Where a cell stands, for the words of Put it back (BUILD-PLAN 3.5: "Superficial veins, row 2, Diameter", as lane N's
// own _where names it): the row's place among its table's rows and its column's title; null for a sentence that is no
// cell.
function cellPlace(review, sentenceId) {
  const lines = noteLines(review);
  let row = 0;
  for (let at = 0; at < lines.length; at += 1) {
    if (lines[at].kind !== 'row') continue;
    row = sameTable(lines[at - 1], lines[at]) ? row + 1 : 1;
    const cell = items(lines[at].cells).find(each => items(each.sentences).some(sentence => sentence.id === sentenceId));
    if (cell) return { row, title: text(cell.title) };
  }
  return null;
}

function undecided(value) {
  return value === null || value === undefined || value === '';
}

// Each confirmed word of lane N's transcript by its position: its text and its segment's place.
function transcriptWords(review) {
  const words = new Map();
  items(review?.transcript).forEach((segment, at) => {
    for (const word of items(segment.words)) {
      if (Number.isSafeInteger(word.position) && typeof word.text === 'string') words.set(word.position, { text: word.text, segment: at });
    }
  });
  return words;
}

// The words of the entry's line of transcript before its first word and after its last (V1-D-20: struck through at
// its place in the line around it).
function aroundEntry(words, positions) {
  if (!positions.length) return { before: '', after: '' };
  const first = words.get(positions[0]);
  const last = words.get(positions[positions.length - 1]);
  const before = [];
  const after = [];
  for (const [position, word] of words) {
    if (first && word.segment === first.segment && position < positions[0]) before.push([position, word.text]);
    if (last && word.segment === last.segment && position > positions[positions.length - 1]) after.push([position, word.text]);
  }
  const join = list => list.sort((a, b) => a[0] - b[0]).map(item => item[1]).join(' ');
  return { before: join(before), after: join(after) };
}

// "Not in the note" (V1-D-20), read from lane N's payload: every entry of `not_in_note` and of `used_and_set_aside`
// (words set aside and also printed, their own act), each with its words, the line of transcript around it, its
// decision ('' while undecided), whether an edit of the doctor's decided it, the sentences its Put it back offers and
// its choices as the server labels them.
function reviewEntries(review) {
  const words = transcriptWords(review);
  return items(review?.not_in_note).concat(items(review?.used_and_set_aside))
    .filter(entry => typeof entry.id === 'string')
    .map(entry => {
      const positions = (Array.isArray(entry.positions) ? entry.positions : []).filter(Number.isSafeInteger).sort((a, b) => a - b);
      const byEdit = entry.reason === 'edit';
      const kept = (Array.isArray(entry.kept_as) ? entry.kept_as : []).filter(Number.isSafeInteger).sort((a, b) => a - b);
      return {
        id: entry.id, start: entry.start, end: entry.end, reason: text(entry.reason), reason_label: text(entry.reason_label),
        words: text(entry.words), positions, ...aroundEntry(words, positions), by_edit: byEdit,
        decided: byEdit ? (text(entry.decision) || text(entry.reason)) : text(entry.decision),
        put_back: items(entry.offers).filter(offer => typeof offer.sentence === 'string').map(offer => ({
          sentence: offer.sentence, section: text(offer.section_title), item: offer.item_number, words: text(offer.text),
          cell: cellPlace(review, offer.sentence) })),
        choices: items(entry.choices),
        // the copy kept (FID-3; N7's side-by-side view): its positions and words, as lane N links them - shown as words,
        // naming no place (D800 (1): the link may have chosen another copy of the same words)
        kept, kept_words: text(entry.kept_as_words),
        // lane B's B6p (the lead's D912 P1, B6o's Left (a)): a kept copy whose labels fail - its two readings, as the
        // review's open entry item says them ('' for every other entry)
        kept_readings: text(items(review?.open).find(open => open?.id === `entry:${entry.id}`)?.kept_readings),
        // D859 (N3): words a sentence or a cell prints now (the server's used_positions)
        used: (Array.isArray(entry.used_positions) ? entry.used_positions : []).some(Number.isSafeInteger),
        within: text(entry.within),  // D811 (2): the row item that answers it, by the server's positions ('' none)
      };
    });
}

// The sentences of the shown lines, by id: each one's own text and the entries that hold it (V1-D-20 point 4).
function lineSentence(review, sentenceId) {
  for (const line of noteLines(review)) {
    for (const sentence of lineSentences(line)) if (sentence.id === sentenceId) return sentence;
  }
  return null;
}

// The undecided entries holding a sentence, as the server computes the hold (`held_by`).
function holders(review, sentenceId) {
  const heldBy = strings(lineSentence(review, sentenceId)?.held_by);
  return reviewEntries(review).filter(entry => !entry.by_edit && undecided(entry.decided) && heldBy.includes(entry.id));
}

// The fit mark (V1-D-21): lane N's `fit` when it is a misfit, else nothing.
function reviewFit(review) {
  return review?.fit && typeof review.fit === 'object' && review.fit.misfit === true ? review.fit : null;
}

function openCount(review) {
  // D811 (2): words a row item answers are counted once, as that item
  const entries = reviewEntries(review).filter(entry => !entry.by_edit && !entry.within && undecided(entry.decided)).length;
  const others = items(review?.items).filter(item => undecided(item.decided)).length;
  const fit = reviewFit(review) ? 1 : 0;
  const pageCount = entries + others + fit;
  const served = Number.isSafeInteger(review?.open_count) && review.open_count >= 0 ? review.open_count : null;
  return { page: pageCount, server: served, shown: served === null ? pageCount : Math.max(pageCount, served),
    signable: pageCount === 0 && served === 0 };
}

function entryChoiceLabel(choice, reason) {
  const pair = reason === 'self_correction' || reason === 'repetition';
  if (choice === 'put_back') return reason === 'identifier' ? 'This is not the patient\'s identity: keep it' : pair ? 'Keep both' : 'Put it back';
  if (choice === 'leave_out') return pair ? 'Keep the printed one' : reason === 'identifier' ? 'Leave out' : 'Leave it out';
  return '';
}

function targetWords(target) {
  const where = [text(target.section), target.cell ? `row ${target.cell.row}`
    : Number.isSafeInteger(target.item) && target.item > 0 ? `item ${target.item}` : '', target.cell ? target.cell.title : '']
    .filter(Boolean).join(', ');
  return `${where}${where ? ': ' : ''}“${text(target.words)}”`;
}

// An entry's choices as buttons. Put it back names the sentence the words go into (V1-D-20: one of the sentences
// offered, neither preselected; lane N refuses a put-back of listed words without one, whatever their reason), so it
// is one button per offered sentence; an entry with nothing offered (words also printed: they stay where they print)
// gets one plain button.
function entryChoices(entry) {
  const buttons = [];
  for (const choice of items(entry.choices)) {
    const id = text(choice.choice);
    const label = text(choice.label) || entryChoiceLabel(id, entry.reason);
    if (!decision(id) || !label) continue;  // D800 (1): never a choice the page does not know
    const targets = items(entry.put_back).filter(target => typeof target.sentence === 'string');
    if (id === 'put_back' && targets.length) {
      for (const target of targets) {
        buttons.push(`<button type="button" class="button" data-action="decide" data-entry="${escapeHtml(entry.id)}" data-choice="put_back" `
          + `data-sentence="${escapeHtml(target.sentence)}">${escapeHtml(label)} into ${escapeHtml(targetWords(target))}</button>`);
      }
      continue;
    }
    buttons.push(`<button type="button" class="button" data-action="decide" data-entry="${escapeHtml(entry.id)}" `
      + `data-choice="${escapeHtml(id)}">${escapeHtml(label)}</button>`);
  }
  return buttons.join('');
}

// One entry of "Not in the note": its words struck through at their place in the line of transcript around them, its
// reason, play, and its choices (V1-D-20): never folded behind a count.
function entryView(entry) {
  const decided = !undecided(entry.decided);
  const reason = entry.by_edit ? (text(entry.reason_label) || 'Removed by your edit')
    : REASON_LABELS[entry.reason] || text(entry.reason_label) || 'Set aside';
  const inItem = text(entry.within) && !decided;  // D811 (2): its row item answers it
  const state = entry.by_edit || inItem ? '' : decided ? '<span class="entry-done">Decided</span>' : '<span class="entry-open">Needs your choice</span>';
  // a self-correction or a repetition: the kept words and the set-aside words side by side, each with play, so Keep
  // both or Keep the printed one is chosen seeing both (N7; V1-D-20 point 2; FID-3) - the kept words as words (D800 (1))
  const pair = (entry.reason === 'self_correction' || entry.reason === 'repetition') && text(entry.kept_words);
  const kept = pair ? `<p class="entry-kept"><span class="entry-copy">Kept: “${escapeHtml(text(entry.kept_words))}”</span> `
    + `<button type="button" class="link" data-action="play-kept" data-entry="${escapeHtml(entry.id)}">Play</button> `
    + `<span class="entry-copy">Set aside: “${escapeHtml(text(entry.words))}”</span></p>` : '';
  // B4: an undecided self-correction or repetition says how to keep the first version - his Edit of that value; D862 (L),
  // R10-VIEW-4: never a used entry's, whose words print (Keep it in the note keeps them)
  const first = (entry.reason === 'self_correction' || entry.reason === 'repetition') && !entry.by_edit && !decided
    && !entry.used ? `<p class="entry-first">${escapeHtml(FIRST_VERSION_TEXT)}</p>` : '';
  // D859 (N3): a used entry's card says its words print now and what its Leave it out does
  const used = entry.used && !entry.by_edit && !decided ? `<p class="entry-used">${escapeHtml(USED_ENTRY_TEXT)}</p>` : '';
  const readings = text(entry.kept_readings) && !decided ? `<p class="entry-kept">${escapeHtml(entry.kept_readings)}</p>` : '';
  return `<li class="entry${decided || entry.by_edit ? ' done' : ''}" id="entry-${escapeHtml(entry.id)}">`
    + `<p class="entry-line">${escapeHtml(text(entry.before))}${text(entry.before) ? ' ' : ''}<s class="set-aside">${escapeHtml(text(entry.words))}</s>`
    + `${text(entry.after) ? ' ' : ''}${escapeHtml(text(entry.after))}</p>`
    + kept + readings + first + used + (inItem ? `<p class="entry-in-item">${escapeHtml(text(entry.within).startsWith('left_out:before:')
      ? BEFORE_ITEM_TEXT : IN_ITEM_TEXT)}</p>` : '')
    + `<p class="entry-meta"><span class="entry-reason">${escapeHtml(reason)}</span> ${state} `
    + `<button type="button" class="link" data-action="play-entry" data-entry="${escapeHtml(entry.id)}">Play</button></p>`
    + (entry.by_edit || decided || inItem ? '' : `<div class="choices">${entryChoices(entry)}</div>`)
    + '</li>';
}

function notInNoteView(review) {
  const entries = reviewEntries(review);
  return '<section class="not-in-note" aria-labelledby="notInNoteTitle">'
    + `<h2 id="notInNoteTitle">Not in the note (${entries.length})</h2>`
    + (entries.length ? `<ol class="entries">${entries.map(entryView).join('')}</ol>` : '<p class="empty">Every word you confirmed is in the note.</p>')
    + '</section>';
}

// D828 (2): the items drawn with their words of the dictation and MARKED: a row item (D811), a segment question (B6b)
const PART_KINDS = new Set(['left_out', 'question']);
// D811 (2): a row item's part of the dictation (the review's `open` names its positions), each run of words the note
// leaves out marked, then the row as it prints; nothing drawn for another item, or a payload without the part
function partView(item, review) {
  const part = items(review?.open).find(entry => entry.id === item.id);
  if (!PART_KINDS.has(item.kind) || !part || !Number.isSafeInteger(part.start) || !Number.isSafeInteger(part.end)) return '';
  const out = new Set((Array.isArray(part.left_out) ? part.left_out : []).filter(Number.isSafeInteger));
  const words = [...transcriptWords(review)].filter(([at]) => at >= part.start && at < part.end).sort((a, b) => a[0] - b[0]);
  const runs = [];
  for (const [at, word] of words) {
    const left = out.has(at);
    if (runs.length && runs[runs.length - 1].left === left) runs[runs.length - 1].words.push(word.text);
    else runs.push({ left, words: [word.text] });
  }
  const drawn = runs.map(run => (run.left ? `<mark class="left-out">${escapeHtml(run.words.join(' '))}</mark>` : escapeHtml(run.words.join(' '))));
  return `<p class="part-words">${drawn.join(' ')}</p>`
    + (text(part.text) ? `<p class="part-row">${escapeHtml(PART_ROW_TEXT)} <span class="part-row-text">${escapeHtml(part.text)}</span></p>` : '');
}

function itemView(item, editing = null, again = '', review = null) {
  const decided = !undecided(item.decided);
  const choices = items(item.choices).filter(choice => text(choice.choice) && text(choice.label));
  const typing = editing && editing.target && editing.target.kind === 'item' && editing.target.item === item.id;
  // an item whose sentence says "Write it again" offers it here (FID-1: every must-act item has its own way out)
  const writeAgainHere = item.kind === 'empty_note' ? again : '';
  const opened = PART_KINDS.has(item.kind) ? items(review?.open).find(entry => entry.id === item.id) : null;
  const marked = strings(opened?.marks).length;
  // D818 (E): the row item's own Delete the row (its op names its part) is described by what it leaves out, the server's
  // words beside it
  const says = text(opened?.delete_says);
  const described = choice => Boolean(says) && choice.op?.op === 'delete_item' && text(choice.op?.part) === item.id;
  // D811 (2): a row item's Add a row is the table's own Add a row (its box of one text box a column), never a bare act
  const button = choice => (choice.op?.op === 'add_row' ? `<button type="button" class="button" data-action="add-row" `
    + `data-section="${escapeHtml(text(choice.op.section))}">${escapeHtml(choice.label)}</button>`
    : `<button type="button" class="button" data-action="answer" data-item="${escapeHtml(item.id)}" data-choice="${escapeHtml(choice.choice)}"`
      + `${choice.text ? ' data-text="1"' : ''}${described(choice) ? ` aria-describedby="delete-says-${escapeHtml(item.id)}"` : ''}>`
      + `${escapeHtml(choice.label)}</button>`);
  return `<li class="item${decided ? ' done' : ''}" id="item-${escapeHtml(item.id)}"><p>${marked ? '<strong class="marked">Marked</strong> ' : ''}`
    + `<strong>${escapeHtml(text(item.label))}</strong>`
    + (text(item.detail) ? ` <span class="detail">${escapeHtml(item.detail)}</span>` : '') + '</p>' + partView(item, review)
    + (decided ? '<p class="entry-done">Answered</p>' : `<div class="choices">${choices.map(button).join('')}${writeAgainHere}</div>`)
    + (!decided && choices.some(described) ? `<p class="delete-says" id="delete-says-${escapeHtml(item.id)}">${escapeHtml(says)}</p>` : '')
    + (typing ? `<div class="type-answer"><label for="lineEdit">Type it</label><textarea id="lineEdit" rows="2" ${inputAttrs()}>${escapeHtml(editing.value || '')}</textarea>`
      + '<button type="button" class="button primary" data-action="save-line">Save</button>'
      + '<button type="button" class="button" data-action="cancel-line">Cancel</button></div>' : '')
    + '</li>';
}

// The template the note was written in: the draft's own (lane N's review `template`), else the dictation's (lane A).
function noteTemplateId(detail) {
  return text(detail?.review?.template?.id) || text(detail?.template?.id);
}

// D640 (1) on the page, D640R-1 of its re-check (D644): the dictation's own note type to write it again in - from the
// page's list when it holds it, else from the review's own template, which the server sends with the note - so an
// operator's specialty change never takes it away; the list (the practice's current specialties) decides only the
// OTHER types offered, and a NEW dictation's
function ownType(shell, detail) {
  const noteId = noteTemplateId(detail);
  const own = detail?.review?.template;
  return templatesOf(shell).find(t => t.id === noteId)
    || (noteId && text(own?.id) === noteId && text(own?.title) ? { id: noteId, title: text(own.title) } : null);
}

// The fit mark (V1-D-21): Write it again as the template the writer named, when the practice is offered it; when it
// named none, as each other template the practice is offered (the doctor picks; with more than two offered, D562, no
// one of them is "the other"); or as the same one; or Discard.
function fitView(shell, detail, fit) {
  if (!fit || typeof fit !== 'object') return '';
  const noteId = noteTemplateId(detail);
  const offered = templatesOf(shell);
  const same = ownType(shell, detail);
  const named = text(fit.better_template);
  const better = named && named !== noteId ? offered.find(t => t.id === named) || null : null;
  const others = better ? [better] : offered.filter(t => t.id !== noteId);
  const again = template => (template ? `<button type="button" class="button" data-action="write-again" data-template="${escapeHtml(template.id)}">`
    + `Write it again as ${escapeHtml(text(template.title))}</button>` : '');
  return `<div class="fit" role="status"><p>${escapeHtml(text(fit.sentence))}</p>`
    + `<p class="note">${AGAIN_TEXT}</p>`
    + `<div class="choices">${others.map(again).join('')}${again(same)}`
    + '<button type="button" class="button" data-action="discard">Discard</button></div></div>';
}

// B2's repair WT-2 (D795): a type named as his picker names it - its picker title, then its printed title when that
// differs: "Colonoscopy (printed as Colonoscopy Report)" (a payload without the picker title names the printed one);
// compared without case (D800 (3), WT2-CASE-1), as lane N compares them for the Sign box's printed_as
function typeName(title, printed) {
  const named = text(title) || text(printed);
  return text(printed) && text(printed).toLowerCase() !== named.toLowerCase() ? `${named} (printed as ${text(printed)})` : named;
}

// A7 (BUILD-PLAN 2.2, 4.4): an Auto dictation's note names the type it is written in - "Written as <picker title>
// (printed as <printed title>) - Change" (lane N's review.note_type; WT-2) - and Change opens his other types, each
// today's Write it again
function typeView(shell, detail, page_) {
  const type = detail?.review?.note_type;
  if (type?.choose_mode !== AUTO) return '';
  const noteId = noteTemplateId(detail);
  return `<div class="note-type" id="noteType"><p>Written as <strong>${escapeHtml(typeName(type.title, type.print_title))}</strong> - `
    + '<button type="button" class="link" data-action="change-type">Change</button></p>'
    + (page_.more === detail.review.draft ? `<p class="note">${AGAIN_TEXT}</p><div class="choices">`
      + templatesOf(shell).filter(t => t.id !== noteId).map(t => '<button type="button" class="button" data-action="write-again" '
        + `data-template="${escapeHtml(t.id)}">Write it again as ${escapeHtml(text(t.title))}</button>`).join('')
      + '<button type="button" class="button" data-action="cancel-change">Cancel</button></div>' : '')
    + '</div>';
}

// A7 (BUILD-PLAN 2.2): "Choose the note type" - Auto's two reads did not agree on one type (two, none, a read not made):
// one fixed sentence, a button for each type they named that his list holds (lane A's offered_types, in their order),
// Another type for the rest of his list (all of it at once when they named none), and Discard. It waits on his list.
function chooseView(detail, shell = page.shell) {
  const offered = templatesOf(shell);
  const named = strings(detail?.offered_types).map(id => offered.find(t => t.id === id)).filter(Boolean);
  const button = t => `<button type="button" class="button" data-action="choose-type" data-template="${escapeHtml(t.id)}">`
    + `${escapeHtml(text(t.title))}</button>`;
  return '<section class="screen" aria-labelledby="chooseTitle"><h1 id="chooseTitle">Choose the note type</h1>'
    + `<p class="subtitle">${escapeHtml([dictationTitle(shell, detail), text(timesOf(detail).started)].filter(Boolean).join(' - '))}</p>`
    + `<p id="chooseText">${CHOOSE_TEXT}</p><div class="choices">${named.map(button).join('')}`
    + (named.length && page.more !== detail?.id ? '<button type="button" class="button" data-action="other-types">Another type</button>'
      : offered.filter(t => !named.includes(t)).map(button).join(''))
    + '</div><p class="form-error" id="chooseError" role="alert" hidden></p>'
    + '<div class="actions"><button type="button" class="button" data-action="list">Your dictations</button>'
    + '<button type="button" class="button" data-action="discard">Discard</button></div></section>';
}

// Write it again in this note's template and in each other one the practice is offered (the fit mark's buttons when the
// writer named none, without the fit's own: with more than two templates offered, D562, no one of them is "the other").
function writeAgainButtons(shell, detail) {
  const noteId = noteTemplateId(detail);
  const offered = templatesOf(shell);
  const same = ownType(shell, detail);
  return [same, ...offered.filter(t => t.id !== noteId)].filter(Boolean).map(template => `<button type="button" class="button" data-action="write-again" `
    + `data-template="${escapeHtml(template.id)}">Write it again as ${escapeHtml(text(template.title))}</button>`).join('');
}

const FACT_STATES = { dictated: 'In your dictation', not_applicable: 'Not applicable, from your dictation' };
const FACT_ANSWERS = { typed: 'Type it', not_done: 'Not done', not_applicable: 'Not applicable' };
// SG-3 (the repair's own attack): his own one-click answer prints a fixed line; it is listed with the question's other
// answers, so a wrong click is answered again (Type it puts his words there instead: a sentence he can Delete, which
// asks the question again). A typed answer is not listed: its own sentence has Edit and Delete.
const FACT_YOURS = { not_done: 'Your answer: not done', not_applicable: 'Your answer: not applicable',
  sedation_elsewhere: 'Your answer' };

// The facts the writer judged from the doctor's own words (FID-2; SPEC 3.6: "Facts judged dictated are listed with
// their words, so a wrong 'dictated' can be seen"): each question, the judgment, and the words it rests on, with the
// question's own answers, so he can answer it himself instead (lane N's fact act; his answer is the one printed).
function factsView(review, editing = null) {
  const facts = items(review?.facts).filter(fact => (fact.state === 'resolved' && FACT_STATES[fact.reason])
    || (fact.state === 'answered' && FACT_YOURS[fact.reason]));
  if (!facts.length) return '';
  const row = fact => {
    const id = text(fact.id);
    const typing = editing && editing.target && editing.target.kind === 'fact' && editing.target.id === id;
    const yours = fact.state === 'answered';
    const answers = strings(fact.choices).filter(answer => FACT_ANSWERS[answer] && !(yours && answer === fact.reason));
    // D609: his answer is named by the exact line it printed, and each one-click button by the line it would add
    const lineOf = answer => text(fact.lines && typeof fact.lines === 'object' ? fact.lines[answer] : '');
    const yoursLine = lineOf(fact.reason) || (fact.reason === 'sedation_elsewhere' ? text(fact.elsewhere_line) : '');
    const said = yours
      ? (yoursLine ? `Your answer: “${escapeHtml(yoursLine)}”` : escapeHtml(FACT_YOURS[fact.reason]))
      : `${escapeHtml(FACT_STATES[fact.reason])}${text(fact.words) ? `: “${escapeHtml(fact.words)}”` : ''}`;
    // the attack's F3: on a question he answered, a one-click button puts its line instead of his ("Instead: ...")
    const labelOf = answer => (answer !== 'typed' && lineOf(answer) ? `${yours ? 'Instead' : 'Add'}: ${lineOf(answer)}`
      : FACT_ANSWERS[answer]);
    // FID2R-3: two findings' rows of one question are told apart by the finding each names
    return `<li class="fact" id="fact-${escapeHtml(id)}"><p><strong>${escapeHtml(text(fact.question) || text(fact.label))}</strong> `
      + `<span class="detail">${text(fact.where) ? `${escapeHtml(fact.where)} - ` : ''}${said}</span></p>`
      + `<div class="choices">${answers.map(answer => `<button type="button" class="button" data-action="answer-fact" `
        + `data-fact="${escapeHtml(id)}" data-choice="${escapeHtml(answer)}"${answer === 'typed' ? ' data-text="1"' : ''}>`
        + `${escapeHtml(labelOf(answer))}</button>`).join('')}</div>`
      + (typing ? `<div class="type-answer"><label for="lineEdit">Type it</label><textarea id="lineEdit" rows="2" ${inputAttrs()}>${escapeHtml(editing.value || '')}</textarea>`
        + '<button type="button" class="button primary" data-action="save-line">Save</button>'
        + '<button type="button" class="button" data-action="cancel-line">Cancel</button></div>' : '')
      + '</li>';
  };
  return '<section class="facts" aria-labelledby="factsTitle"><h2 id="factsTitle">Answered from your words</h2>'
    + `<ul>${facts.map(row).join('')}</ul></section>`;
}

// A fact's answer as lane N's fact act takes it: {op: 'fact', fact, item, answer}, with the typed text for Type it.
function factAct(fact, answer, typed) {
  if (!fact || !strings(fact.choices).includes(answer)) return null;
  const op = { op: 'fact', fact: text(fact.fact), item: text(fact.item), answer };
  if (answer === 'typed') op.text = String(typed ?? '');
  return op;
}

// One printed line, its text drawn exactly as sent (and nothing else inside the line's text): a heading, a blank line
// between parts, or a line with its acts after it - an identity or header line's [Edit], and each sentence's Edit and
// Delete on a line of sentences (a paragraph can hold several: numbered when it does).
function lineView(line, index, review, editing) {
  const kind = text(line.kind);
  const lineText = `<span class="line-text">${escapeHtml(line.text)}</span>`;
  if (kind === 'heading') return `<h3 class="note-line heading" data-line="${index}">${lineText}</h3>`;
  let actions = '';
  if ((kind === 'identity' || kind === 'header') && text(line.field)) {
    actions = `<button type="button" class="link" data-action="edit-typed" data-field="${escapeHtml(line.field)}">Edit</button>`;
  } else if (kind === 'sentence') {
    const sentences = items(line.sentences).filter(sentence => typeof sentence.id === 'string');
    const many = sentences.length > 1;
    actions = sentences.map((sentence, at) => {
      const id = escapeHtml(sentence.id);
      const which = many ? ` sentence ${at + 1}` : '';
      return `<button type="button" class="link" data-action="edit-sentence" data-sentence="${id}">Edit${which}</button>`
        + `<button type="button" class="link" data-action="delete-sentence" data-sentence="${id}">Delete${which}</button>`;
    }).join('') + (sentences.some(sentence => holders(review, sentence.id).length)
      ? '<span class="held">Held until you decide the words beside it</span>' : '');
  }
  if (editing && editing.line === index) return `<div class="note-line editing" data-line="${index}">${editBox('line', editing)}</div>`;
  // D609: a fixed line he chose by one click is marked as his, beside its text and never inside it
  const chosen = text(line.fixed) ? ` <span class="chosen">${escapeHtml(CHOSEN_TEXT)}</span>` : '';
  return `<p class="note-line ${escapeHtml(kind || 'body')}" data-line="${index}">${lineText}${chosen}${actions ? ` <span class="line-actions">${actions}</span>` : ''}</p>`;
}

// The box an Edit opens, in place of what it changes (a line, or a table's cell): drawn open, the drawing is not the note
function editBox(what, editing, verb = 'Change') {
  return `<label for="lineEdit">${verb} this ${what}</label><textarea id="lineEdit" rows="3" ${inputAttrs()}>${escapeHtml(editing.value)}</textarea>`
    + '<button type="button" class="button primary" data-action="save-line">Save</button>'
    + '<button type="button" class="button" data-action="cancel-line">Cancel</button>';
}

// A table section's row lines, lines[start] to lines[end - 1] (BP-11; BUILD-PLAN 2.1 and 3.7): one table - its column
// titles, those of its first row's cells, as its header (<th scope="col">), then a table row a row line: each cell's
// words in their own .line-text span (a piece of the note's text the Sign reads back: drawnLines) with the cell's Edit
// and Delete beside them, never inside (a cell is a sentence: its acts are a sentence's, by id), and the row's Delete
// at its end. D792 (B1's second repair): a cell that prints nothing offers Type it - his own words typed into it (lane
// N's type_cell), in a box drawn in that cell. A cell a box is open over is drawn as the box alone, so the drawing is then
// not the note (ID-1). D843 (C), R7-VIEW-L1: each row opens with its number as the dictation view beside it says it -
// "Row 1" its table's first row - in a row header (<th scope="row">) a screen reader names the row by; no .line-text, so
// the note the page reads back, and its digest, are unchanged.
function tableView(lines, start, end, review, editing) {
  const head = items(lines[start].cells).map(cell => `<th scope="col"><span class="line-text col-title">${escapeHtml(text(cell.title))}</span></th>`);
  const rows = [];
  for (let index = start; index < end; index += 1) {
    const item = text(lines[index].item);
    const cells = items(lines[index].cells).map(cell => {
      const sentences = items(cell.sentences).filter(sentence => typeof sentence.id === 'string');
      const target = editing && editing.line === index ? editing.target : null;
      if (target && sentences.some(sentence => sentence.id === target.sentence)) return `<td>${editBox('cell', editing)}</td>`;
      if (target?.kind === 'cell' && target.item === item && target.column === cell.column && !text(cell.text)) {
        return `<td>${editBox('cell', editing, 'Type')}</td>`;
      }
      const which = at => (sentences.length > 1 ? ` sentence ${at + 1}` : '');
      const acts = sentences.map((sentence, at) => `<button type="button" class="link" data-action="edit-sentence" data-sentence="${escapeHtml(sentence.id)}">Edit${which(at)}</button>`
        + `<button type="button" class="link" data-action="delete-sentence" data-sentence="${escapeHtml(sentence.id)}">Delete${which(at)}</button>`).join('')
        + (sentences.some(sentence => holders(review, sentence.id).length) ? '<span class="held">Held until you decide the words beside it</span>' : '')
        + (text(cell.text) ? '' : `<button type="button" class="link" data-action="type-cell" data-item="${escapeHtml(item)}" data-column="${escapeHtml(text(cell.column))}">Type it</button>`);
      return `<td><span class="line-text cell-text">${cellWords(cell)}</span>${acts ? ` <span class="line-actions">${acts}</span>` : ''}</td>`;
    });
    // R5-ACTS-3: a held Delete is said held to a screen reader too - aria-disabled, described by its held words
    const held = rowItemAsks(review, item);
    // D958: a row a leg said on its own opens - its first cell's bold run - is drawn with a heavier rule above it (.side)
    const side = cellRun(items(lines[index].cells)[0]) ? ' class="side"' : '';
    rows.push(`<tr data-line="${index}"${side}><th scope="row"><span class="row-tag">Row ${index - start + 1}</span></th>${cells.join('')}`
      + '<td><button type="button" class="link" data-action="delete-row" '
      + `data-item="${escapeHtml(item)}"${held ? ` aria-disabled="true" aria-describedby="row-held-${escapeHtml(item)}"` : ''}>`
      + `Delete the row</button>${held ? `<span class="held" id="row-held-${escapeHtml(item)}">${escapeHtml(ROW_ITEM_HELD_TEXT)}</span>` : ''}</td></tr>`);
  }
  return `<table class="note-table"><thead><tr><td></td>${head.join('')}<td></td></tr></thead><tbody>${rows.join('')}</tbody></table>`;
}

// D833 (B-4): beside a table - lines[start] to lines[end - 1] - the lines of his dictation from the first its rows print a
// word of to the last, each run of a row's words marked with the row's number (row 1 its table's first row, as the
// grid draws them); plain text and marks only, nothing to press, nothing shown on hover, so a keyboard and a screen
// reader meet it as it is drawn; none for a table whose rows print no dictated word (his typed rows). D838 (B),
// R6-VIEW-1: a word several rows print (N6's used twice, open until he answers it) carries EVERY row that prints it -
// "Rows 1 and 2" - each run the words printed by the same rows. D843 (A) (3): the same words said more than once, which
// the server cannot tell apart by where they stand, are tagged so too - every copy (a cell's same_words) with every row
// printing one of them
function rowsTag(rows) {
  return rows.length === 1 ? `Row ${rows[0]}` : `Rows ${rows.slice(0, -1).join(', ')} and ${rows[rows.length - 1]}`;
}

function tableDictationView(review, lines, start, end) {
  const section = items(review?.sections).find(each => each.key === lines[start].section);
  const rowsOf = new Map();
  for (let index = start; index < end; index += 1) {
    const item = items(section?.items).find(each => each.id === lines[index].item);
    for (const sentence of items(item?.sentences)) {
      const positions = [sentence.positions, sentence.same_words].flatMap(each => (Array.isArray(each) ? each : []));
      for (const at of positions) {
        if (!Number.isSafeInteger(at)) continue;
        const rows = rowsOf.get(at) || [];
        if (!rows.includes(index - start + 1)) rows.push(index - start + 1);
        rowsOf.set(at, rows);
      }
    }
  }
  const words = transcriptWords(review);
  const touched = [...rowsOf.keys()].filter(at => words.has(at)).map(at => words.get(at).segment);
  if (!touched.length) return '';
  const first = Math.min(...touched);
  const last = Math.max(...touched);
  const drawn = [];
  items(review?.transcript).forEach((segment, at) => {
    if (at < first || at > last) return;
    const runs = [];
    for (const word of items(segment.words)) {
      if (typeof word.text !== 'string') continue;
      const rows = rowsOf.get(word.position) || [];
      const key = rows.join(',');
      if (runs.length && runs[runs.length - 1].key === key) runs[runs.length - 1].words.push(word.text);
      else runs.push({ key, rows, words: [word.text] });
    }
    drawn.push(`<p class="dictation-line">${runs.map(run => (run.rows.length ? `<mark class="row-words"><span class="row-tag">${rowsTag(run.rows)}</span> `
      + `${escapeHtml(run.words.join(' '))}</mark>` : escapeHtml(run.words.join(' ')))).join(' ')}</p>`);
  });
  return `<div class="table-dictation"><p class="table-dictation-title">${escapeHtml(TABLE_DICTATION_TEXT)}</p>${drawn.join('')}</div>`;
}

// D833 (B-5): whether the note prints a table row (its Sign box then says he has checked each table's rows)
function noteTables(review) {
  return noteLines(review).some(line => line.kind === 'row');
}

// D796 (1), the lead's: "Add a row" - a table of the note offers a row of his own typed words at its end (lane N's
// add_row; the row check then reads it; nothing dictated moves): the table sections lane N names with their columns
const ROW_EMPTY_TEXT = 'Type the words of at least one cell of the row.';
function tableSections(review) {
  return items(review?.sections).filter(section => section?.shape === 'table' && items(section.columns).length);
}

// Its button, or - while his Add a row of that table is open - its box in the button's place: one labelled text box a
// column, holding what he typed (page.editing.cells, kept through any redraw), Save and Cancel
function addRowView(section, editing) {
  const key = text(section.key);
  if (editing?.target?.kind !== 'row' || editing.target.section !== key) {
    return `<p class="table-add"><button type="button" class="link" data-action="add-row" data-section="${escapeHtml(key)}">`
      + `Add a row to ${escapeHtml(text(section.title))}</button></p>`;
  }
  const typed = editing.cells && typeof editing.cells === 'object' ? editing.cells : {};
  return `<div class="add-row" id="addRow"><p>Add a row to ${escapeHtml(text(section.title))}</p>`
    + items(section.columns).map((column, at) => `<label for="rowCell${at}">${escapeHtml(text(column.title))}</label>`
      + `<input type="text" id="rowCell${at}" data-column="${escapeHtml(text(column.key))}" ${inputAttrs()} `
      + `value="${escapeHtml(text(typed[text(column.key)]))}">`).join('')
    + '<button type="button" class="button primary" data-action="save-row">Save</button>'
    + '<button type="button" class="button" data-action="cancel-line">Cancel</button></div>';
}

// The note's lines as drawn: each by lineView, and each run of a table section's row lines as its one table (tableView),
// each table's Add a row after it - and after the lines, that of each table that prints no row (D796 (1))
function noteLinesView(review, editing) {
  const lines = noteLines(review);
  const tables = tableSections(review);
  const offered = new Set();
  let html = '';
  for (let at = 0; at < lines.length; at += 1) {
    if (lines[at].kind !== 'row') {
      html += lineView(lines[at], at, review, editing);
      continue;
    }
    let end = at + 1;
    while (end < lines.length && sameTable(lines[end - 1], lines[end])) end += 1;
    html += tableView(lines, at, end, review, editing) + tableDictationView(review, lines, at, end);
    const section = tables.find(each => each.key === lines[at].section && !offered.has(each.key));
    if (section) {
      offered.add(section.key);
      html += addRowView(section, editing);
    }
    at = end - 1;
  }
  for (const section of tables) if (!offered.has(section.key)) html += addRowView(section, editing);
  return html;
}

function askView(page_) {
  const ask = page_.ask;
  if (!ask) return '';
  return '<div class="ask" role="status"><p>Decide the words this sentence holds first:</p>'
    + `<ol class="entries">${ask.entries.map(entryView).join('')}</ol>`
    + '<button type="button" class="button" data-action="cancel-ask">Close</button></div>';
}

function beforeSignView(review, count) {
  const open = [];
  // ACTS-R4-4 (D818 (F)): words a row item answers are listed once, as that item - as openCount counts them; D862 (L),
  // R10-VIEW-3: a used entry's words print, and are listed so
  for (const entry of reviewEntries(review)) if (!entry.by_edit && !entry.within && undecided(entry.decided)) open.push(`${entry.used ? 'In the note and set aside' : 'Not in the note'}: “${text(entry.words)}”`);
  for (const item of items(review?.items)) if (undecided(item.decided)) open.push(text(item.label));
  if (reviewFit(review)) open.push('The note type does not fit this dictation');
  return '<section class="before-sign" aria-labelledby="beforeSignTitle">'
    + `<h2 id="beforeSignTitle">Before you sign (<span id="openCount" role="status">${count.shown}</span>)</h2>`
    + (open.length ? `<ul>${open.map(line => `<li>${escapeHtml(line)}</li>`).join('')}</ul>` : '')
    + (count.server !== null && count.page !== count.server ? '<p class="note">The page and the server count differently. Reload the page.</p>' : '')
    + '</section>';
}

// D609: where the check of the lines he chose stands: 'none' (no such line), 'needed', 'checking' or 'done'.
function lineCheckOf(review) {
  return text(review?.line_check?.state) || 'none';
}

// lane B's B6m (the lead's D896 Q2, R14-VIEW-1): a table note's check out - its review item (kind table_check) - or null:
// the note is then read only, says so at its top, and is polled; and whether a redraw took his focus (on <body>)
const tableCheckOf = review => items(review?.items).find(item => item.kind === 'table_check') || null;
// lane B's B6p (the lead's D912 P3, round 17's R17-IDEN-1 and R17-VIEW-1): the table check's wait is the PAGE's state -
// set once an act or a Sign of his is refused because the TABLE check is out (its 409 carries the additive key
// `table_check`, the sentence drawn at the top while it waits; the line check's - release 4.2's - never does, and no
// message's words are read), kept through every later read that fails, ended by the first read that succeeds
const tableWaitOf = id => (page.tableWait && page.tableWait.id === id && page.tableWait.nav === page.nav ? page.tableWait : null);
const tableCheckShown = detail => tableCheckOf(detail?.review)
  || (tableWaitOf(detail?.id) ? { kind: 'table_check', label: tableWaitOf(detail.id).sentence } : null);
function waitFor(id, refused) {
  const sentence = refused?.data?.details?.table_check;
  if (typeof sentence === 'string' && sentence) page.tableWait = { id, nav: page.nav, sentence };
}
const focusLost = () => !env.document()?.activeElement || env.document().activeElement === env.document().body;

// D619 (5): whether the check is out and no dictation thread has taken it up yet (lane A's `processing.job`, the
// dictation's newest job: the check his Sign queued) - then the server still accepts a Discard, and ends the check as
// "could not be checked" at its bound
function checkWaits(detail) {
  const job = detail?.processing?.job;
  return lineCheckOf(detail?.review) === 'checking' && job?.kind === 'check_lines' && job?.state === 'queued';
}

// D619 (5): what a check out says beyond "Checking...": the dictation service is silent (the status screens' own words,
// DICT-R-9), or the check waits to be taken up - and then, how long at most
function checkWaitView(detail) {
  const waits = checkWaits(detail);
  const silent = serviceSilent(detail);
  const limit = waits ? (silent ? CHECK_SILENT_LIMIT_TEXT : CHECK_LIMIT_TEXT) : silent ? CHECK_LOST_LIMIT_TEXT : '';
  const words = [silent ? (waits ? PAUSED_TEXT : SERVICE_WAIT_TEXT) : waits ? CHECK_QUEUED_TEXT : '', limit].filter(Boolean);
  return words.length ? `<p class="note" id="checkWaits">${escapeHtml(words.join(' '))}</p>` : '';
}

// D624: whether the dictation service is not responding as the server reads it for a check - lane A's
// processing.responding false (its beat silent) or null (no beat at all: studio.jobs.worker_responding is not True);
// the status screens' paused() reads false only
function serviceSilent(detail) {
  const responding = detail?.processing?.responding;
  return responding === false || responding === null;
}

// D619 (5): what stays open while the check is out - playing his dictation and leaving, always; Discard while the check
// waits to be taken up (the server refuses it only while the check's send is in flight). Everything else waits.
const OPEN_WHILE_CHECKING = new Set(['play-all', 'play-entry', 'play-kept', 'list']);

// R3AP-1: whether the note ``id``'s Sign is answering (each Sign out is held, never only the last one)
function signingNote(id) {
  return page.signingNow instanceof Set && Boolean(id) && page.signingNow.has(id);
}

// R3AP-5: whether a Finish of the dictation ``form`` records for is out, on any screen of it (by start key or id)
function finishingOf(form) {
  return Boolean(form) && page.finishingKeys instanceof Set
    && (page.finishingKeys.has(form.key) || (Boolean(form.dictationId) && page.finishingKeys.has(form.dictationId)));
}

// D838 (C), GATE-R6-2: a draft the server cannot read (lane N's review: readable false - an old table draft whose acts
// were made under an earlier claim rule, a template that cannot be loaded) is drawn as the server's own refusal sentence
// and V1-D-9's way out: Try again (lane N's write-again, in its own note type, which the server allows in review) or
// Discard - never the note screen's empty list, counts, mismatch or Sign
function unreadableView(detail) {
  return '<section class="screen note" aria-labelledby="noteTitle"><h1 id="noteTitle">Review: the note</h1>'
    + `<p class="refusal" role="status">${escapeHtml(text(detail?.review?.refusal) || REFUSAL_TEXT)}</p>`
    + `<p class="note">${escapeHtml(AGAIN_TEXT)}</p>`
    + '<p class="form-error" id="noteError" role="alert" hidden></p>'
    + '<div class="actions"><button type="button" class="button primary" data-action="try-again">Try again</button>'
    + '<button type="button" class="button" data-action="discard">Discard</button></div></section>';
}

function noteView(shell, detail, page_) {
  const review = detail?.review || {};
  if (review.readable === false) return unreadableView(detail);
  const count = openCount(review);
  const check = lineCheckOf(review);
  const table = tableCheckShown(detail);
  return `<section class="screen note" aria-labelledby="noteTitle"><div class="screen-head"><h1 id="noteTitle">Review: the note</h1>`
    + '<button type="button" class="button" data-action="play-all">Play all</button></div>'
    + `<p class="draft-notice">${escapeHtml(DRAFT_TEXT)}</p>`
    + (table ? `<p class="checking" id="tableCheck" role="status" tabindex="-1">${escapeHtml(text(table.label))}</p>` : '')
    + typeView(shell, detail, page_)
    + fitView(shell, detail, reviewFit(review))
    + askView(page_)
    + `<div class="note-lines" id="noteLines">${noteLinesView(review, page_.editing)}</div>`
    + notInNoteView(review)
    + (items(review.items).length ? `<section class="items" aria-labelledby="itemsTitle"><h2 id="itemsTitle">Questions and gaps</h2>`
      + `<ul>${items(review.items).map(item => itemView(item, page_.editing, writeAgainButtons(shell, detail), review)).join('')}</ul></section>` : '')
    + factsView(review, page_.editing)
    + beforeSignView(review, count)
    + (check === 'checking' ? `<p class="checking" id="lineCheck" role="status">${escapeHtml(CHECKING_TEXT)}</p>` + checkWaitView(detail)
      : check === 'needed' && count.signable ? `<p class="note" id="lineCheck">${escapeHtml(CHECK_NOTE_TEXT)}</p>` : '')
    + '<p class="form-error" id="noteError" role="alert" tabindex="-1" hidden></p>'
    // D619 (5): while the check is out he may go to his dictations (as the status screens offer it), and nothing waits on him
    + `<div class="actions">${check === 'checking' || table ? '<button type="button" class="button" data-action="list">Your dictations</button>' : ''}`
    + '<button type="button" class="button" data-action="discard">Discard</button>'
    + `<button type="button" class="button primary" data-action="sign" id="signButton"${count.signable && !page_.editing && !page_.acting
      && check !== 'checking' && !discardOut(detail.id) && (page_.drawnRead || 0) === (page_.reads || 0) ? '' : ' disabled'}>Sign</button></div></section>`;
}

// The Sign box (V1-D-19): the identity lines' values and the name to print, as lane N's `sign_box` gives them, and the
// note type Auto's reads agreed on (A7: its `note_type`, '' for a type he chose) by its picker title, the printed title
// after it when they differ (WT-2: `printed_as`); a note whose template is not coded (a letter: the shell's `coded`
// false, SPEC 3.7) is printed and never sent for coding.
function signBoxText(review, coded = true) {
  const box = review?.sign_box && typeof review.sign_box === 'object' ? review.sign_box : {};
  const named = text(box.note_type) && `, written as ${text(box.note_type)}${text(box.printed_as) ? ` (printed as ${text(box.printed_as)})` : ''},`;
  return `Sign this note${named || ''} for ${text(box.patient)}, born ${text(box.date_of_birth)}, as ${text(box.name_to_print)}? `
    + (coded ? 'It will be printed as PDF and Word and sent for coding.' : 'It will be printed as PDF and Word. A letter is not sent for coding.')
    + (noteTables(review) ? ` ${TABLES_CHECKED_TEXT}` : '');
}

// Whether the note of ``detail`` is sent for coding: false only when the shell names its template not coded (a letter).
function noteCoded(shell, detail) {
  return templatesOf(shell).find(t => t.id === noteTemplateId(detail))?.coded !== false;
}

// A dictation that failed: after the note writer (its words were confirmed) V1-D-9's refusal and its two actions, Try
// again or Discard; before it (the recording could not be transcribed), the page's sentence and Discard (lane A's detail
// names the failure by `failure_kind`, a word for the record, and carries no sentence).
function refusalView(detail, shell = page.shell) {
  const noteFailed = Boolean(detail?.transcript && typeof detail.transcript === 'object' && detail.transcript.doctor);
  const kind = text(detail?.failure_kind);
  // A7: a note never written in any type (an Auto dictation whose read failed) is tried again in the one he picks
  const types = noteFailed && !noteTemplateId(detail) ? templatesOf(shell) : [];
  let sentence = REFUSAL_TEXT;
  let again = noteFailed && !types.length ? 'try-again' : '';
  if (noteFailed) {
    sentence = NOTE_FAILURES[kind] || REFUSAL_TEXT;
  } else {
    const [words, offered] = TRANSCRIPTION_FAILURES[kind] || ['This recording could not be transcribed. Discard it, and dictate again.', false];
    sentence = words;
    again = offered ? 'transcribe-again' : '';
  }
  return `<section class="screen" aria-labelledby="failedTitle"><h1 id="failedTitle">${escapeHtml(dictationTitle(shell, detail))}</h1>`
    + `<p class="refusal" role="status">${escapeHtml(sentence)}</p>`
    + '<p class="form-error" id="failedError" role="alert" hidden></p>'
    + '<div class="actions">'
    + (again ? `<button type="button" class="button primary" data-action="${again}">Try again</button>` : '')
    + types.map(t => `<button type="button" class="button" data-action="write-again" data-template="${escapeHtml(t.id)}">`
      + `Try again as ${escapeHtml(text(t.title))}</button>`).join('')
    + '<button type="button" class="button" data-action="discard">Discard</button></div></section>';
}

// The signed note: every time and date is the server's text, drawn as sent (lane A's detail: `times.signed`, "Signed
// 14 Jan 2027, 9:30 PM PST"; `times.deletion`, the recording's whole phrase; `coded_document`, the encounter's id).
function signedView(detail) {
  const times = timesOf(detail);
  const id = escapeHtml(detail?.id || '');
  const encounter = text(detail?.coded_document);
  const coded = UUID.test(encounter) ? `/#doc/${escapeHtml(encounter)}` : '/#documents';
  // a letter is never coded (SPEC 3.7): no encounter, and the screen says so rather than point to coding; a coded note
  // signed while its practice's uploads were paused waits for its coding (FAIL-1: lane A's `coding_waits`)
  const letter = !noteCoded(page.shell, detail);
  const waits = !letter && detail?.coding_waits === true && !UUID.test(encounter);
  return `<section class="screen signed" aria-labelledby="signedTitle"><h1 id="signedTitle">${escapeHtml(text(times.signed) || 'Signed')}</h1>`
    + `<p class="downloads"><a class="button" href="${API}/${id}/files/pdf">Download PDF</a> `
    + `<a class="button" href="${API}/${id}/files/docx">Download Word</a>`
    + (letter ? ' <span class="note">A letter is not sent for coding.</span></p>'
      : waits ? `</p><p class="note" id="codingWaits">${escapeHtml(CODING_WAITS_TEXT)}</p>`
      : ` <a class="link" href="${coded}">Sent for coding: open in CPT Studio</a></p>`)
    + (text(times.deletion) ? `<p class="note">${escapeHtml(times.deletion)}.</p>` : '')
    + '<p class="form-error" id="signedError" role="alert" hidden></p>'
    + '<div class="actions"><button type="button" class="button" data-action="list">Your dictations</button></div></section>';
}

function messageView(title, words) {
  return `<section class="screen" aria-labelledby="messageTitle"><h1 id="messageTitle">${escapeHtml(title)}</h1>`
    + `<p>${escapeHtml(words)}</p><p class="form-error" id="messageError" role="alert" hidden></p>`
    + '<p><a class="button" href="/">Back to CPT Studio</a></p></section>';
}

// --- the page ---------------------------------------------------------------------------------------------------------
// `form` is the Dictate screen's one dictation (PAGE-1): {key (its start's client_key), dictationId, starting (the start
// in flight), startBody, discarded, recorders}; a recorder is made for one form and never records for another. `nav`
// counts the screens drawn by a navigation: an act's answer that arrives after the doctor went elsewhere draws nothing
// (PAGE-3). `pauses` holds the recorders whose pause is still sending (PAGE-4: no second recorder for that dictation
// until it ends). `acting` counts the note acts in flight (Sign waits for them: ID-1, PAGE-2). The repair's own attack:
// `drawnNav` is the navigation the screen in #main was drawn for, and a screen being left takes no act (PA-1); `signing`
// is what the open Sign box names - {nav, id, draft, digest of the drawn lines} - and its Sign signs that or nothing
// (SG-1, PA-8); `discarding` the same for the Discard box; `resume` holds each paused dictation's stored counts under its
// own id (PA-3).
const page = {
  shell: null, screen: '', dictation: null, dictationId: '', recorder: null, player: null,
  leaving: false, outdated: false, poll: 0, editing: null, ask: null, startKey: '', starting: null, editingName: false,
  printName: '', chosen: '', plays: 0, onCap: null, words: [], resume: null, form: null, nav: 0, pauses: new Set(),
  acting: 0, late: [], drawnNav: 0, signing: null, discarding: null,
  noteActOut: null,  // D800 (2): the one note act in flight, from its press until its answer is drawn (noteAct)
  signingNow: new Set(), notice: '', refused: new Map(),  // the notes whose Sign answers; a loss to say; refused ones
  reads: 0, finishingKeys: new Set(),  // R3AP-2: the latest detail read; R3AP-5: the dictations whose Finish is out
  lineCheck: null,  // D609: the check his Sign asked for ({nav, id, draft, pressed}): its end opens the Sign box
  // repair 4: the box drawn open (R4B-PG-7); a refusal said while a check is out ({id, words}: R4B-PG-5); the Discards
  // whose answer is out (D619 (3): no Sign box opens meanwhile)
  editingDrawn: null, checkSaid: null, discardsOut: 0,
  drawnRead: 0, givenBack: new Set(),  // the attack's S1: the read drawn; C-4: forms a refused Discard gave back
  more: null,  // A7: the dictation whose other types are shown, or the draft whose Change is open
};

function newForm(detail = null) {
  return { key: detail ? text(detail.client_key) : env.uuid(), dictationId: detail ? text(detail.id) : '', starting: null,
    startBody: null, discarded: false, recorders: new Set() };
}

function readShell(dataset) {
  const data = dataset || {};
  const parsed = value => {
    try {
      return JSON.parse(value || '[]');
    } catch {
      return [];
    }
  };
  const ms = (value, fallback) => {
    const number = Number(value);
    return Number.isInteger(number) && number >= 300 && number <= 500 ? number : fallback;
  };
  return { templates: parsed(data.templatesJson), autoLines: strings(parsed(data.autoLinesJson)),
    printName: typeof data.printName === 'string' ? data.printName : '',
    prerollMs: ms(data.prerollMs, 400), postrollMs: ms(data.postrollMs, 300),
    workletUrl: typeof data.worklet === 'string' ? data.worklet : '' };
}

function showUpdateNotice() {
  page.outdated = true;
  stopPolling();
  const notice = $('#updateNotice');
  if (notice) notice.hidden = false;
}

function announce(words) {
  const status = $('#status');
  if (status) status.textContent = words;
}

function draw(html) {
  const main = $('#main');
  if (main) main.innerHTML = html;
  // lane B's B6o (the lead's D908, R16-VIEW-3): anything drawn over the note clears the table check's drawing a poll
  // compares with (showNote sets it again after its own) - a note read from another screen is always drawn
  page.tableCheckHtml = null;
  page.drawnNav = page.nav;  // the screen now drawn takes acts; one being left does not (PA-1)
  // R3PG-3: a loss of a screen he left is said again by every drawing - a poll's included - until he leaves this one
  const box = page.notice ? ERROR_BOXES[page.screen] : '';
  if (box) showError(box, page.notice);
}

function showError(id, message) {
  const element = $(`#${id}`);
  if (!element) return;
  element.textContent = message;
  element.hidden = false;
}

function stopPolling() {
  env.clearTimeout(page.poll);
  page.poll = 0;
}

// What the doctor typed goes from the page: every box and the attestation; never a hidden field the page needs (the
// sign-out form's CSRF value, which the idle end submits after the wipe).
function clearTyped() {
  for (const field of $$('input, textarea')) {
    if (field.type === 'hidden') continue;
    if (field.type === 'checkbox') field.checked = false;
    else field.value = '';
  }
}

function dropPlayer() {
  page.player?.wipe();
  page.player = null;
}

// Every end of the wipe list: the take ends at once, nothing more is sent, every buffer is zeroed, the microphone and
// any playback released, the screen and its typed text cleared. A dictation gone ends its screen with `pauses` false:
// another dictation's pause still sending is not its to end (PA-4; dictationGone ends that dictation's own).
function endAll(reason, { pauses = true } = {}) {
  stopPolling();
  holdPings(false);
  if (page.recorder) page.recorder.end(reason);
  page.recorder = null;
  if (pauses) {
    for (const recorder of page.pauses) recorder.end(reason);
    page.pauses.clear();
  }
  page.form = null;
  page.acting = 0;
  page.noteActOut = null;
  page.signing = null;
  page.discarding = null;
  dropPlayer();
  page.dictation = null;
  page.words = [];
  page.editing = null;
  page.ask = null;
  clearTyped();
  draw('');
  for (const dialog of $$('dialog')) if (dialog.open) dialog.close();
  const signText = $('#signText');  // PG2-9: the box's sentence names the patient and his birth date
  if (signText) signText.textContent = '';
}

// A hidden tab, leaving the Dictate screen, the idle warning, a segment that cannot be sent: the recording so far is
// kept and sent, the microphone off. A take recorded before the start answered waits for the dictation's id, then is
// sent. Until the pause has sent everything (or failed), no other recorder is made for the same dictation (PAGE-4): the
// pause's end arms the next one, from what it stored.
function pauseRecording(reason) {
  holdPings(false);
  const recorder = page.recorder;
  if (!recorder || recorder.ended || recorder.pausing) return recorder?.pausing || Promise.resolve();
  setTalk(false);
  const form = recorder.form;
  const unsent = reason === 'unsent';  // a pause FAIL-2 made: the doctor is told when what waited has been sent
  // the pausing recorder leaves the page's slot at once (another screen arms its own meanwhile) and waits in
  // page.pauses, where every release, end and Finish still reaches it
  page.pauses.add(recorder);
  if (page.recorder === recorder) page.recorder = null;
  let wipedBefore = false;
  recorder.pausing = (async () => {
    await null;  // recorder.pausing is set before any of the pause runs (a worklet's answer may call back at once)
    await recorder.pause(reason);
    if (!recorder.dictationId && form?.starting && !recorder.wiped) {
      await form.starting.catch(() => {});
      if (recorder.dictationId) await recorder.sent().catch(() => {});
    }
  })().then(() => {
    wipedBefore = recorder.wiped;
    if (recorder.dictationId) {
      // what is stored, and the capture counts of every take so far (V1-D-24: Finish sends them all, not the last arm's),
      // under its own dictation: another dictation's pause ending later never overwrites it (PA-3)
      if (!(page.resume instanceof Map)) page.resume = new Map();
      page.resume.set(recorder.dictationId, { dictationId: recorder.dictationId, offset: recorder.stored.bytes / 2,
        next: recorder.stored.segments + 1, segments: recorder.stored.segments, bytes: recorder.stored.bytes,
        capture: { ...recorder.capture } });
    }
    // everything it recorded stored: the doctor told it was not reaching the server (FAIL-2) is told it did
    // R3PG-1: a take a Discard let go (wiped) was not kept, whatever its emptied queue reads
    const kept = Boolean(recorder.dictationId) && !wipedBefore && !recorder.queue.length && !recorder.failed;
    const told = recorder.told || (unsent && kept);
    recorder.wipe();  // a segment the server refused is lost, and said; nothing is kept in memory
    page.pauses.delete(recorder);
    form?.recorders.delete(recorder);
    if (page.screen !== 'dictate') return;
    if (page.form === form || (page.form && samePause(page.form, recorder))) {
      drawClock(recorder);
      if (recorder.failed) {
        // PG2-1: a piece refused while paused is said on its screen, and no recorder is armed over it
        showError('dictateError', recorder.failed.message);
        announce(recorder.failed.message);
        return;
      }
      if (told && kept && (form?.finishing || page.form?.finishing)) {
        // FAIL-2's sentence is no longer true, and "You can go on" is not true while a Finish is out: the box says nothing
        const box = $('#dictateError');
        if (box) {
          box.textContent = '';
          box.hidden = true;
        }
      } else if (told && kept) {
        showError('dictateError', SENT_AGAIN_TEXT);
      }
    }
    // the Dictate screen now shown arms again: this dictation's (a reopened screen of it too: maybeArm resumes after what
    // this pause stored), or another's that waited for nothing
    if (canArm()) maybeArm();
  });
  return recorder.pausing;
}

// The Dictate screen's recorder released before another screen is drawn: paused (sent) when it records for a dictation
// or a start in flight, else ended. No recorder is ever armed while another screen shows (PAGE-3).
function quietRecorder(reason) {
  const recorder = page.recorder;
  if (recorder && (recorder.dictationId || recorder.form?.starting)) pauseRecording(reason);
  else if (recorder) {
    recorder.end(reason);
    page.recorder = null;
  }
  holdPings(false);
}

// Whatever audio this page still holds that the server has not stored: a take or a segment not yet sent (FAIL-2).
function unsentAudio() {
  const recorders = [page.recorder, ...page.pauses].filter(Boolean);
  return recorders.some(recorder => !recorder.wiped && (recorder.queue.length > 0 || recorder.held
    || recorder.segmenter.open.some(segment => segment.length > 0)));
}

// A dictation the server no longer has: its own recorders end (nothing more of it can be stored), and its screen, when
// shown, says so. Another dictation's pause still sending goes on sending (PA-4).
function dictationGone(id) {
  if (!id) return;
  for (const recorder of [...page.pauses]) {
    if (recorder.dictationId !== id) continue;
    recorder.end('dictation-gone');
    page.pauses.delete(recorder);
  }
  if (page.resume instanceof Map) page.resume.delete(id);
  if (page.dictationId === id || page.recorder?.dictationId === id) {
    endAll('dictation-gone', { pauses: false });
    page.dictationId = '';
    page.screen = 'message';  // R3AP-4: its own box says a loss kept for the screen he is on
    draw(messageView('Dictation removed', GONE_TEXT));
  }
}

function studioGone() {
  endAll('studio-off');
  page.screen = 'message';
  draw(messageView('Dictation Studio', OFF_TEXT));
}

function leaveScreen() {
  page.notice = '';  // a loss said on the list is said until the doctor leaves it (DR2AP-3)
  page.lineCheck = null;  // D609: a check asked on the screen left opens no Sign box elsewhere
  page.checkSaid = null;  // R4B-PG-5: said on the screen left, never on the next
  page.editingDrawn = null;
  page.more = null;
  page.nav += 1;  // an act's answer from the screen being left draws nothing (PAGE-3), and the screen takes no act (PA-1)
  stopPolling();
  dropPlayer();
  page.editing = null;
  page.ask = null;
  page.acting = 0;  // an act of the screen left holds no Sign of the next one
  page.noteActOut = null;  // nor any act of it (D800 (2): the server refuses one made on a drawing it moved past)
  // a box asked on the screen being left closes: its Sign or its Discard would act on whatever is drawn next (PA-8)
  closeActs();
  quietRecorder('left-screen');
  if (page.screen === 'dictate') clearTyped();
  page.form = null;
  page.screen = '';
}

function go(hash) {
  const now = env.hash();
  if (now === hash || (hash === '' && now === '#')) route();
  else env.setHash(hash);
}

async function route() {
  leaveScreen();
  const hash = env.hash();
  const match = /^#d\/([0-9a-f-]{36})$/.exec(hash);
  if (hash === '#new') return showDictate(null);
  if (match && UUID.test(match[1])) return openDictation(match[1]);
  return showList();
}

async function showList() {
  const nav = page.nav;
  page.screen = 'list';
  page.dictationId = '';
  try {
    const data = await api(API);
    if (page.screen !== 'list') return;
    draw(listView(data));
    if (page.notice) showError('listError', page.notice);
    if (items(data.dictations).some(row => row.state === 'transcribing' || row.state === 'writing')) {
      page.poll = env.setTimeout(() => { if (page.screen === 'list') refreshList(); }, POLL_MS);
    }
  } catch (error) {
    // PG2-6: a list read the doctor has left (Back to his recording) draws nothing over the screen he is on
    if (page.nav === nav && page.screen === 'list' && error.status !== 401 && error.status !== 404) {
      page.screen = 'message';  // R3PG-2: its own box says a loss that arrives while it shows (never the hidden region only)
      draw(messageView('Your dictations', error.message));
    }
  }
}

async function refreshList() {
  try {
    const data = await api(API, { poll: true });
    if (page.screen !== 'list') return;
    draw(listView(data));
    if (page.notice) showError('listError', page.notice);
    if (items(data.dictations).some(row => row.state === 'transcribing' || row.state === 'writing')) {
      page.poll = env.setTimeout(() => { if (page.screen === 'list') refreshList(); }, POLL_MS);
    }
  } catch {
    // the list stands; a 401 has already ended the page
  }
}

async function openDictation(id, { poll = false } = {}) {
  const nav = page.nav;
  page.dictationId = id;
  const read = page.reads = (page.reads || 0) + 1;  // R3AP-2: a later read of the page's makes this one draw nothing
  let detail;
  try {
    detail = await api(`${API}/${id}`, { poll });
  } catch (error) {
    if (page.nav !== nav || read !== page.reads || error.status === 401 || error.status === 404) return;
    // D609: the review polled while its line check is out is kept the same way - and (lane B's B6n, R15-VIEW-1) while its
    // table check is out: the note drawn read only, his typed words in their box, read again after the longer wait
    const review = page.dictation?.review;
    // lane B's B6p (the lead's D912 P3): the page's own wait - an act or a Sign of his refused by the table check - read by
    // EVERY read, a poll's and an act's alike, until one succeeds (R17-VIEW-1: never one call's argument)
    const waiting = page.screen === 'note' && page.dictation?.id === id && Boolean(tableWaitOf(id));
    const polled = page.screen === 'status' || waiting
      || (page.screen === 'note' && (lineCheckOf(review) === 'checking' || Boolean(tableCheckOf(review))));
    // lane B's B6o (the lead's D908, R16-VIEW-2): and EVERY read made while the table check is out - its drawing's, or
    // (B6p) the page's own wait - keeps the note on failure, his typed words in their box, as a poll does
    const tableOut = waiting || (page.screen === 'note' && Boolean(tableCheckOf(review)));
    if ((poll ? polled : tableOut) && (retryable(error) || error.message === UNREADABLE_TEXT) && page.dictationId === id) {
      // B6p: the page's own wait not yet drawn (the read right after the refusal failed) - the note drawn read only with
      // the check's sentence at its top, as when a poll finds the check out, his typed words carried in their box
      if (waiting && !tableCheckOf(review) && !$('#tableCheck')) showNote(page.dictation);
      stopPolling();
      // PG2-10: a poll that could not reach the server keeps the screen; the next read goes after a longer wait
      page.poll = env.setTimeout(() => {
        if (page.dictationId === id && (page.screen === 'status' || page.screen === 'note')) openDictation(id, { poll: true });
      }, POLL_MS * 4);
      return;
    }
    page.screen = 'message';  // DR2AP-7: an act's refusal said after this read lands in this screen's own box
    draw(messageView('Dictation', error.message));
    return;
  }
  if (page.nav !== nav || page.dictationId !== id || read !== page.reads) return;  // elsewhere, or read again since
  page.drawnRead = read;  // the attack's S1: the latest read is the one drawn
  if (page.tableWait?.id === id) page.tableWait = null;  // B6p (D912 P3): a read that succeeds ends the page's own wait
  page.dictation = detail;
  const state = detail.state;
  if (state === 'recording') return showDictate(detail);
  quietRecorder('left-screen');  // a screen of this dictation, never with a recorder armed (PAGE-3)
  page.form = null;
  if (state === 'transcribing' || state === 'writing') {
    const words = state === 'writing' ? 'Writing the note' : 'Transcribing';
    // a poll that finds the same step leaves the screen as drawn, so a refused Discard stays shown
    const step = page.screen === 'status' && $('#statusWords')?.textContent === words;
    const redraw = !(poll && step && Boolean($('#statusPaused')) === paused(detail));
    page.screen = 'status';  // set before the drawing, which says a kept loss in this screen's own box (R3PG-3)
    if (redraw) draw(statusView(detail, words));
    if (!step) page.statusSaid = null;  // P5-PG-2 of round 5: a refusal of this step is said again by its new drawing
    else if (redraw && page.statusSaid?.nav === page.nav) showError('statusError', page.statusSaid.words);
    page.poll = env.setTimeout(() => { if (page.dictationId === id && page.screen === 'status') openDictation(id, { poll: true }); }, POLL_MS);
    return;
  }
  if (state === 'transcribed') return showWords(detail);
  if (state === 'choosing') {
    page.screen = 'choose';
    draw(chooseView(detail));
    return;
  }
  if (state === 'review') return showNote(detail, poll);
  if (state === 'signed') {
    page.screen = 'signed';
    draw(signedView(detail));
    return;
  }
  page.screen = 'failed';
  draw(refusalView(detail));
}

// --- Dictate -----------------------------------------------------------------------------------------------------------
function chosenTemplate() {
  return templatesOf(page.shell).find(t => t.id === page.chosen) || null;
}

// What lane A's detail says is stored of a recording (types.segment_row: each stored segment's index and size): the
// count, the bytes, the next sample's offset, and the next index (one past the highest stored).
function storedOf(detail) {
  const rows = items(detail?.segments).filter(row => Number.isSafeInteger(row.index) && Number.isSafeInteger(row.size));
  const bytes = rows.reduce((sum, row) => sum + row.size, 0);
  return { segments: rows.length, bytes, offset: bytes / 2, next: rows.reduce((top, row) => Math.max(top, row.index), 0) + 1,
    capture: { drift: 0, clipped: 0 } };
}

// This page's own record of a recording it paused (pauseRecording), for the dictation `id` (each its own: PA-3).
function resumeOf(id) {
  return id && page.resume instanceof Map ? page.resume.get(id) || null : null;
}

// A pause of the same start (its key) whose answer has not come - or was lost - learns its dictation from a reopened
// screen of it, and sends (PA-2): the dictation the server answers a repeat of that start with is this one.
function adoptPaused(form) {
  for (const recorder of page.pauses) {
    if (recorder.dictationId || recorder.ended || recorder.wiped || !form.key || recorder.startKey !== form.key) continue;
    recorder.dictationId = form.dictationId;
    recorder.pump();
  }
}

function showDictate(detail) {
  if (page.recorder && page.recorder.form !== page.form) quietRecorder('left-screen');
  page.screen = 'dictate';
  page.dictation = detail;
  page.dictationId = detail ? detail.id : '';
  page.form = newForm(detail);  // this screen's one dictation: every recorder made here records for it alone (PAGE-1)
  if (detail) adoptPaused(page.form);
  page.chosen = detail ? text(detail.template?.id) : AUTO;
  draw(dictateView(page.shell, { resume: detail, name: page.printName, editingName: page.editingName, chosen: page.chosen }));
  lockForm(page.form, Boolean(detail));  // a new screen's boxes are its own, open until its own start (PG2-7)
  sayPauses(page.form);
  maybeArm();
}

function canArm() {
  if (page.screen !== 'dictate' || page.leaving || idle.gone || idle.warned) return false;
  if (env.document()?.hidden) return false;
  // inside the session cap's warning the page sends what it has and lets the sign-out come; the cap never moves
  if (capFirst() && idle.capEnd - env.wall() <= idle.warningMs) return false;
  if (page.dictation) return true;
  return Boolean($('#attest')?.checked) && typeChosen() && Boolean(page.printName);
}

// A7: the Dictate screen names a type to start in - a template chosen by hand, or Auto (its type read from his words)
function typeChosen() {
  return page.chosen === AUTO || Boolean(chosenTemplate());
}

function setTalk(on) {
  const talk = $('#talk');
  if (talk) {
    talk.disabled = !on;
    if (!on) talk.setAttribute('aria-pressed', 'false');
  }
}

function drawClock(recorder) {
  const clock = $('#clock');
  if (clock && recorder) clock.textContent = `${durationText(recorder.offset)} of 15:00`;
  const finish = $('#finishButton');
  // R3AP-7: drawn off while a Finish of its dictation is out, wherever it was pressed
  if (finish && recorder) {
    finish.disabled = !(recorder.offset > 0 || recorder.stored.bytes > 0) || Boolean(recorder.form?.finishing)
      || finishingOf(recorder.form);
  }
}

function recorderChanged(recorder) {
  if (recorder.failed) refusedPiece(recorder);
  if (page.recorder !== recorder) {
    // PG2-1: a pause of the dictation this screen shows (its recorder left the page's slot when it paused) says its
    // trouble here too - a hidden tab's pause that cannot send, or a piece of it refused
    const form = page.form;
    if (page.screen !== 'dictate' || !form || !page.pauses.has(recorder) || !(recorder.form === form || samePause(form, recorder))) return;
    if (recorder.failed) showError('dictateError', recorder.failed.message);
    else if (recorder.behind && !recorder.told) {
      recorder.told = true;
      showError('dictateError', UNSENT_TEXT);
      announce(UNSENT_TEXT);
    }
    return;
  }
  setTalk(recorder.armed && recorder.ready && !recorder.stopped && !recorder.behind);
  drawClock(recorder);
  if (recorder.failed) showError('dictateError', recorder.failed.message);
  else if (recorder.behind) {
    // a segment could not be sent (or the connection cannot keep up): the recording stops now and what was recorded
    // is sent when the connection is back; the doctor is told, and the page asks before it is left (FAIL-2)
    recorder.told = true;
    showError('dictateError', UNSENT_TEXT);
    announce(UNSENT_TEXT);
    if (!recorder.pausing && !recorder.ended) pauseRecording('unsent');
  }
}

// A piece of a dictation refused (PG2-1, DR2AP-5): its screens say so, and no recorder is armed for it on this page -
// its own screen or a reopened one, whose stored counts would name the refused piece again - until a reload reads it.
function refusedPiece(recorder) {
  if (!(page.refused instanceof Map)) page.refused = new Map();
  if (recorder.form) recorder.form.refused = true;
  for (const key of [recorder.startKey, recorder.dictationId]) if (key) page.refused.set(key, recorder.failed.message);
}

function refusalOf(form) {
  if (!form || !(page.refused instanceof Map)) return '';
  return page.refused.get(form.key) || page.refused.get(form.dictationId) || '';
}

// What this dictation's pauses still owe the screen that shows it (DR2AP-4: a reopened screen said nothing while its
// pause could not send): a refusal in its own words, or FAIL-2's sentence.
function sayPauses(form) {
  if (!form || page.screen !== 'dictate') return;
  const refused = refusalOf(form);
  if (refused) showError('dictateError', refused);
  for (const recorder of page.pauses) {
    if (!(recorder.form === form || samePause(form, recorder))) continue;
    if (recorder.failed) showError('dictateError', recorder.failed.message);
    else if (recorder.behind) {
      recorder.told = true;
      showError('dictateError', UNSENT_TEXT);
    }
  }
}

// A recorder of the pause still sending for this screen's dictation (the same form, or a reopened screen of the same
// dictation): none other is made until it ends (PAGE-4).
function pauseInFlight(form) {
  return [...page.pauses].some(recorder => recorder.form === form || samePause(form, recorder));
}

// A pause of the dictation `form` records for: by its id, or by its start key while the start's answer is out (PA-2).
function samePause(form, recorder) {
  return Boolean((form.key && recorder.startKey === form.key)
    || (form.dictationId && (recorder.dictationId === form.dictationId || recorder.form?.dictationId === form.dictationId)));
}

async function maybeArm() {
  if (!canArm()) return;
  const form = page.form;
  // a piece of this dictation refused (PG2-1, DR2AP-5): its screens say to reload, and no recorder is armed over it;
  // a Finish in flight arms nothing either (DR2AP-1: a take recorded then was refused as the dictation finished)
  if (!form || form.discarded || form.refused || form.finishing || finishingOf(form) || refusalOf(form)) return;
  if (page.recorder && (page.recorder.armed || page.recorder.arming)) return;
  if (pauseInFlight(form)) return;  // its pause arms the next one when it has sent
  const detail = page.dictation;
  const resumed = resumeOf(form.dictationId);
  const stored = resumed || (detail ? storedOf(detail) : null);
  let recorder = page.recorder && !page.recorder.stopped && page.recorder.form === form ? page.recorder : null;
  if (!recorder) {
    // bound to this screen's dictation only (form.dictationId, '' until its own start answers), never to an id the
    // page last held for another screen (PAGE-1)
    recorder = new Recorder({
      dictationId: form.dictationId, startOffset: stored ? stored.offset : 0, nextIndex: stored ? stored.next : 1,
      prerollMs: page.shell.prerollMs, postrollMs: page.shell.postrollMs, workletUrl: page.shell.workletUrl,
      onChange: () => recorderChanged(recorder), startKey: form.key, form,
    });
    if (resumed) recorder.capture = { ...resumed.capture };
    form.recorders.add(recorder);
  }
  page.recorder = recorder;
  recorder.arming = true;
  try {
    await recorder.arm();
  } catch (error) {
    if (page.recorder === recorder) page.recorder = null;
    if (page.form === form) showError('dictateError', error.message);
  } finally {
    recorder.arming = false;
  }
  // armed after the doctor left this screen (or for a screen another replaced): released at once, nothing kept
  if ((page.screen !== 'dictate' || page.form !== form) && !recorder.dictationId && !form.starting) {
    recorder.end('left-screen');
    form.recorders.delete(recorder);
    if (page.recorder === recorder) page.recorder = null;
  } else if (page.screen !== 'dictate' || page.form !== form) {
    if (page.recorder === recorder) quietRecorder('left-screen');
    else if (!recorder.pausing) recorder.end('left-screen');
  }
}

function typedValues() {
  const values = {};
  for (const [key] of TYPED_FIELDS) {
    const field = $(`[data-typed="${key}"]`);
    values[key] = field ? String(field.value || '') : '';
  }
  return values;
}

// The dictation starts at the first press (the attestation, the template and the typed fields), before any audio leaves
// the browser: the take is recorded meanwhile, and its segments wait for the dictation's id. The start belongs to the
// recorder's own form (PAGE-1): its answer gives the id to that form and its recorders only, and to the page only while
// that form is still the Dictate screen's; a form discarded meanwhile has the dictation its start made discarded too
// (PAGE-5).
function ensureStarted(recorder) {
  const form = recorder.form;
  if (!form) return Promise.reject(new ApiError(UNREADABLE_TEXT));
  // PG2-2: a take that was not kept starts nothing (a second start would make a dictation it never reaches)
  if (recorder.ended || recorder.wiped) return Promise.reject(form.refusal || new ApiError(NOT_KEPT_TEXT));
  if (recorder.dictationId) return Promise.resolve(recorder.dictationId);
  if (form.dictationId) {
    adoptId(form, form.dictationId);
    return Promise.resolve(form.dictationId);
  }
  if (form.starting) return form.starting;
  const template = chosenTemplate();
  // A7: nothing chosen starts nothing (never a mode he did not choose); Auto's start names no type (lane A's request_auto)
  if (!template && page.chosen !== AUTO) return Promise.reject(new ApiError(NOT_KEPT_TEXT));
  form.startBody = template ? { client_key: form.key, template_id: template.id, template_version: template.version,
    typed: typedValues(), synthetic_attestation: true, mic_settings: recorder.settings }
    : { client_key: form.key, auto: true, typed: typedValues(), synthetic_attestation: true, mic_settings: recorder.settings };
  form.refusal = null;
  lockForm(form, true);  // PG2-7: what the start names is locked once it is sent, never only when it answers
  form.starting = (async () => {
    try {
      for (let attempt = 1; ; attempt += 1) {
        try {
          const answer = await api(API, { method: 'POST', json: form.startBody });
          const id = typeof answer.id === 'string' && UUID.test(answer.id) ? answer.id : '';
          if (!id) throw new ApiError(UNREADABLE_TEXT);
          // D619 (4): marked by another screen's Discard whose answer is out, this start waits for that answer - refused,
          // the dictation stays and this start goes on as any start; carried out, what it answered is discarded late
          if (form.discarded && form.discardPending) await form.discardPending;
          form.dictationId = id;
          if (form.discarded) {
            discardLate(form, id);
            throw new ApiError(GONE_TEXT);
          }
          if (page.form === form) page.dictationId = id;
          adoptId(form, id);
          return id;
        } catch (error) {
          if (form.discarded && form.discardPending) await form.discardPending;  // D619 (4): that Discard's answer first
          if (form.discarded) {
            if (!form.dictationId) discardLate(form, '');  // the answer was lost: the start is asked again for its id
            throw error;
          }
          // FAIL2-R2-1: a passing failure (a dropped connection, 5xx, 429) sends the same start again - the server
          // answers a repeat with the dictation it made - while what was recorded waits here, the doctor told (FAIL-2)
          if (retryable(error) && !idle.gone && liveRecorders(form).length) {
            for (const live of liveRecorders(form)) {
              if (live.behind) continue;
              live.behind = true;
              live.onChange();
            }
            form.retrying = true;  // nothing in flight meanwhile: a Discard sends its own late discard at once
            await delay(Math.min(30000, 1000 * 2 ** Math.min(attempt, 5)));
            form.retrying = false;
            if (form.discarded && form.discardPending) await form.discardPending;  // D619 (4)
            if (form.discarded) {
              if (!form.dictationId) discardLate(form, '');  // discarded meanwhile: its start is asked again for its id
              throw error;
            }
            if (!idle.gone && liveRecorders(form).length) continue;
            throw error;  // an end of the wipe list meanwhile: nothing is left to start for
          }
          startRefused(form, error);
          throw form.refusal || error;
        }
      }
    } finally {
      form.starting = null;
    }
  })();
  return form.starting;
}

// The live recorders of a Dictate screen's dictation: its own, paused or not.
function liveRecorders(form) {
  return [...form.recorders].filter(recorder => !recorder.ended && !recorder.wiped);
}

// The template, the box and the typed fields of a start, locked while it is sent (PG2-7) and opened again if refused.
function lockForm(form, locked) {
  if (page.form !== form) return;
  for (const field of $$('[data-typed], #template, #attest')) field.disabled = locked;
}

// A start the server refused for good (FAIL2-R2-1, PG2-5): none of its takes can be stored, so they end and the doctor
// is told they were not kept; the screen arms again, its boxes open, never left dead with Talk drawn pressed.
function startRefused(form, error) {
  for (const recorder of [...form.recorders]) {
    recorder.end('refused');
    page.pauses.delete(recorder);
    form.recorders.delete(recorder);
    if (page.recorder === recorder) page.recorder = null;
  }
  form.startBody = null;
  if (error.status === 401 || error.status === 404) return;  // a wipe-list end has already ended the page
  form.refusal = new ApiError(`${error.message} ${NOT_KEPT_TEXT}`, error.status, error.data);
  lockForm(form, false);
  if (page.form !== form || page.screen !== 'dictate') {
    tellLoss(`${error.message} ${LEFT_NOT_KEPT_TEXT}`);
    return;
  }
  setTalk(false);
  showError('dictateError', form.refusal.message);
  announce(form.refusal.message);
  maybeArm();
}

// A loss of a screen the doctor left (DR2AP-3): said in the box of the screen drawn now, and announced, never dropped.
// The list draws itself again every few seconds while a dictation transcribes, and a screen not yet drawn has no box:
// there it is kept as the notice the list says at each drawing, until the doctor leaves it.
function tellLoss(message) {
  announce(message);
  page.notice = message;  // R3PG-3: kept for every screen, which says it again at each drawing
  const box = ERROR_BOXES[page.screen];
  if (box) showError(box, message);
}

// The started dictation's id given to every live recorder of its form, whose waiting segments then go.
function adoptId(form, id) {
  for (const recorder of form.recorders) {
    if (recorder.ended || recorder.wiped) continue;
    if (!recorder.dictationId) recorder.dictationId = id;
    recorder.pump();
  }
}

// PA-6 (the repair's own attack): a late discard tries six times, 15 s apart and doubling to a minute (about 3 min 45 s
// in all), not 30 s - a connection back after half a minute still reaches the server
const LATE_TRIES = 6;
const lateDelay = attempt => Math.min(60000, RETRY_MS * 2 ** (attempt - 1));

// PAGE-5: a dictation discarded before its start answered is discarded when the answer comes - or, when the answer was
// lost, the same start is sent again (the server answers a repeat with the stored dictation, nothing new) to learn its
// id, and that is discarded. Nothing is drawn: the doctor has gone on.
async function discardLate(form, known) {
  if (form.lateDiscard) return form.lateDiscard;
  form.lateDiscard = (async () => {
    // D619 (4): never before the Discard that marked this start is answered, and never once that Discard was refused (its
    // marks given back): each try asks again whether the form is still discarded
    if (form.discardPending) await form.discardPending;
    let id = known;
    for (let attempt = 0; !id && attempt < LATE_TRIES && form.startBody && !idle.gone; attempt++) {
      if (attempt) await delay(lateDelay(attempt));
      if (!form.discarded) return;
      try {
        const answer = await api(API, { method: 'POST', json: form.startBody });
        id = typeof answer.id === 'string' && UUID.test(answer.id) ? answer.id : '';
      } catch (error) {
        if (!retryable(error)) break;
      }
    }
    if (!form.discarded) return;
    form.startBody = null;
    if (!id) return;
    form.dictationId = id;
    for (let attempt = 0; attempt < LATE_TRIES && !idle.gone; attempt++) {
      if (attempt) await delay(lateDelay(attempt));
      if (!form.discarded) return;
      try {
        await api(`${API}/${id}/discard`, { method: 'POST', json: {} });
        return;
      } catch (error) {
        if (!retryable(error)) return;
      }
    }
  })();
  page.late.push(form.lateDiscard);
  return form.lateDiscard;
}

function startable() {
  return Boolean($('#attest')?.checked) && typeChosen() && Boolean(page.printName);
}

function talkDown() {
  const recorder = page.recorder;
  if (!recorder || page.screen !== 'dictate' || !page.form || recorder.form !== page.form || recorder.behind) return;
  if (dialogOpen()) return;  // PG2-4: never a take behind the Discard (or any) dialog
  if (justClosed()) {
    // BOX5R-1: no take a press aimed at the closing idle warning would start (A5-1); MERGE-LENS-3: a press still held
    // once the window has passed is his own (a stray click is long released), and starts the take then
    env.clearTimeout(page.heldPress);
    page.heldPress = env.setTimeout(() => { page.heldPress = 0; talkDown(); },
      Math.max(0, CLICK_THROUGH_MS - (env.now() - idle.closedAt)));
    return;
  }
  if (!recorder.dictationId && !page.form.dictationId && !page.dictation && !startable()) return;
  if (!recorder.press()) return;
  $('#talk')?.setAttribute('aria-pressed', 'true');
  announce('Recording');
  holdPings(true);
  ensureStarted(recorder).catch(() => {});
}

// A release always counts, whatever screen is drawn now: a take never goes on after the doctor let go (PAGE-3).
function talkUp() {
  env.clearTimeout(page.heldPress);  // MERGE-LENS-3: released inside the window, it starts nothing
  page.heldPress = 0;
  holdPings(false);
  const held = [page.recorder, ...page.pauses].filter(recorder => recorder && recorder.held);
  if (!held.length) {
    $('#talk')?.setAttribute('aria-pressed', 'false');  // PG2-5: a take ended under the hand is not drawn as held
    return;
  }
  for (const recorder of held) recorder.release();
  $('#talk')?.setAttribute('aria-pressed', 'false');
  if (page.screen === 'dictate') announce('Not recording');
}

async function finishDictation() {
  const recorder = page.recorder;
  const form = page.form;
  const nav = page.nav;
  // R3PG-4, R3AP-5: one Finish of a dictation at a time, on any screen of it (its button is off meanwhile)
  if (!form || form.finishing || finishingOf(form)) return;
  form.finishing = true;  // DR2AP-1: no recorder is armed while Finish is out
  const keys = [form.key, form.dictationId].filter(Boolean);
  if (!(page.finishingKeys instanceof Set)) page.finishingKeys = new Set();
  for (const key of keys) page.finishingKeys.add(key);
  let finished = false;
  try {
    finished = await finishing(recorder, form, nav);
  } finally {
    form.finishing = false;
    for (const key of keys) page.finishingKeys.delete(key);
  }
  const same = page.screen === 'dictate' && page.form && page.form !== form
    && ((form.key && page.form.key === form.key) || (form.dictationId && page.form.dictationId === form.dictationId));
  if (finished && same && form.dictationId) {
    openDictation(form.dictationId);  // R3AP-5: a screen of it opened meanwhile shows it finished, never a microphone
    return;
  }
  // a Finish that did not finish, its takes ended under it (a start refused for good: PG2-5) or nothing to send: the
  // microphone is armed again as it would have been, now that Finish is no longer out - on its screen, or on a screen of
  // the same dictation opened meanwhile (R3AP-5)
  if (!finished && ((page.nav === nav && page.form === form) || same) && !page.recorder) maybeArm();
}

async function finishing(recorder, form, nav) {
  if (!recorder) {
    // a pause of this dictation still sending: Finish waits for it, then counts what it stored
    const pausing = [...page.pauses].find(other => other.form === form || samePause(form, other));
    const finish = $('#finishButton');
    if (finish) finish.disabled = true;  // R3PG-4: drawn off on this path too, as on the recorder's
    if (pausing) {
      setTalk(false);
      announce(SENDING_TEXT);
      await pausing.pausing;
      if (page.nav !== nav) return;
    }
    // nothing armed now: Finish sends what is stored, as this page paused it or as lane A's detail lists it
    const stored = resumeOf(form.dictationId) || (page.dictation ? storedOf(page.dictation) : null);
    if (!stored || !form.dictationId) {
      if (finish && page.nav === nav) finish.disabled = false;
      return;
    }
    try {
      await sendFinish(form.dictationId, stored, stored.capture, form.key);
      if (page.nav === nav) go('');
      return true;
    } catch (error) {
      if (finish && page.nav === nav) finish.disabled = false;
      if (page.nav === nav && error.status !== 401 && error.status !== 404) showError('dictateError', error.message);
    }
    return;
  }
  holdPings(false);
  setTalk(false);
  announce(SENDING_TEXT);
  const finish = $('#finishButton');
  if (finish) finish.disabled = true;
  try {
    await recorder.finish();
    if (!recorder.dictationId) await ensureStarted(recorder);
    if (recorder.ended || recorder.wiped || !UUID.test(recorder.dictationId)) throw form.refusal || new ApiError(NOT_KEPT_TEXT);
    await recorder.sent();
    await sendFinish(recorder.dictationId, recorder.stored, recorder.capture, recorder.startKey);
    if (page.recorder === recorder) page.recorder = null;
    recorder.wipe();
    form.recorders.delete(recorder);
    if (page.nav === nav) {
      clearTyped();
      go('');
    }
    return true;
  } catch (error) {
    if (page.nav !== nav) return;
    if (finish) finish.disabled = false;
    showError('dictateError', error.message);
  }
}

// Finish names its dictation's start key too, as every segment does (PAGE-1).
function sendFinish(id, stored, capture, startKey = '') {
  return api(`${API}/${id}/finish`, { method: 'POST', json: { segment_count: stored.segments, byte_total: stored.bytes },
    headers: { 'X-Dictation-Capture': `${capture.drift},${capture.clipped}`, 'X-Dictation-Start': startKey } });
}

// Each screen's own box for a refusal (a Discard is offered on every screen but the signed one).
const ERROR_BOXES = { note: 'noteError', words: 'wordsError', status: 'statusError', failed: 'failedError',
  signed: 'signedError', list: 'listError', message: 'messageError', dictate: 'dictateError', choose: 'chooseError' };

// Whether a Discard here would delete anything: any screen of a dictation, or a Dictate screen whose dictation was
// started, is starting, or holds recorded audio.
function somethingToDiscard() {
  if (page.screen !== 'dictate') return Boolean(page.dictationId);
  const form = page.form;
  if (!form) return false;
  if (form.dictationId || form.starting || form.startBody) return true;  // a start was sent: its dictation may be (PA-7b)
  return [...form.recorders].some(recorder => recorder.offset > 0 || recorder.queue.length > 0);
}

// Discard asks first (PAGE-8): a discard deletes the recording, the words and the note at once and for good; only the
// dialog's own Discard sends it. With nothing to delete it goes back to the list at once.
function askDiscard() {
  talkUp();  // DR2AP-8: a take held on Space (a foot switch) ends before the dialog opens, never recording behind it
  const dialog = $('#discardDialog');
  if (!somethingToDiscard()) return discardDictation();
  const words = $('#discardText');
  if (words) words.textContent = DISCARD_TEXT;
  const box = openBox(dialog);
  if (box) page.discarding = { nav: page.nav, id: page.screen === 'dictate' ? page.form?.dictationId || '' : page.dictationId, box };
  return undefined;
}

// The dialog's Discard: the screen it was asked on, or nothing when the doctor has gone elsewhere since.
function discardGo() {
  const dialog = $('#discardDialog');
  if (dialog?.open) dialog.close();
  const asked = page.discarding;
  page.discarding = null;
  // D627: and only from a box no other box has opened over since its own
  if (!asked || asked.nav !== page.nav || asked.box !== page.boxes) return undefined;
  return discardDictation();
}

// The screen's own dictation is discarded, and only it (PAGE-3: no recorder of another dictation is touched). A start
// still out is discarded when it answers (PAGE-5).
async function discardDictation() {
  const form = page.screen === 'dictate' ? page.form : null;
  const nav = page.nav;
  const id = page.screen === 'dictate' ? (form?.dictationId || '') : page.dictationId;
  // R3PG-1: what this Discard lets go before the server answers - audio recorded and not yet stored - is said if the
  // server then refuses it (the dictation stays, without that audio)
  const unsent = recorder => !recorder.wiped && (recorder.queue.length > 0 || recorder.offset * 2 > recorder.stored.bytes);
  const letGo = [page.recorder, ...(form ? form.recorders : []), ...page.pauses].filter(Boolean);
  const key0 = form?.key || text(page.dictation?.client_key);
  const lost = letGo.some(recorder => (recorder.form === form || (key0 && recorder.startKey === key0) || (id && recorder.dictationId === id))
    && unsent(recorder));
  if (page.recorder && (!form || page.recorder.form === form)) {
    page.recorder.end('discard');
    page.recorder = null;
  }
  if (form) {
    for (const recorder of form.recorders) recorder.end('discard');
    form.discarded = true;
  }
  // DR2AP-2: a first screen of the same dictation, still sending its start for a pause, ends with it - else its start,
  // sent again after the server deleted the dictation, would make it anew. D619 (4), the lead's decision after round 4
  // (R4B-PG-3): what this Discard marks WAITS for its answer (`discardPending`) before anything discards later - carried
  // out, the marks stand and a start answering meanwhile is discarded late; refused, the marks are given back first, so
  // no late, queued or retried request ever carries out a Discard the server refused
  const key = form?.key || text(page.dictation?.client_key);
  const marked = [];
  let settle = () => {};
  const outcome = new Promise(resolve => { settle = resolve; });
  const settled = carried => {
    for (const [other] of marked) if (other.discardPending === outcome) other.discardPending = null;
    settle(carried);
  };
  for (const other of [...page.pauses]) {
    if (other.form === form || !((key && other.startKey === key) || (id && other.dictationId === id))) continue;
    other.end('discard');
    page.pauses.delete(other);
    if (other.form) {
      marked.push([other.form, { dictationId: other.form.dictationId, discarded: other.form.discarded,
        startBody: other.form.startBody }]);
      // R3PG-5: a start of that screen in flight now may reach the server after the deletion and make it anew: its form
      // keeps its start, so its answer - or, lost, the start asked again - names what to discard late; a start waiting
      // to be sent again is never sent (DR2AP-2)
      const inFlight = Boolean(other.form.starting) && !other.form.retrying;
      other.form.discarded = true;
      other.form.discardPending = outcome;
      if (!inFlight) Object.assign(other.form, { dictationId: other.form.dictationId || id, startBody: null });
    }
  }
  // the attack's C-4 (repair 4): a first screen's form a refused Discard gave back (its recorder ended with that Discard,
  // its start still out) is marked again by this Discard of the same dictation, so a start of it made anew is discarded late
  for (const back of page.givenBack instanceof Set ? [...page.givenBack] : []) {
    if (back === form || !((key && back.key === key) || (id && back.dictationId === id))) continue;
    page.givenBack.delete(back);
    marked.push([back, { dictationId: back.dictationId, discarded: back.discarded, startBody: back.startBody }]);
    const inFlight = Boolean(back.starting) && !back.retrying;
    back.discarded = true;
    back.discardPending = outcome;
    if (!inFlight) Object.assign(back, { dictationId: back.dictationId || id, startBody: null });
  }
  holdPings(false);
  dropPlayer();
  const editing = page.editing;
  const typed = $$('input, textarea').filter(field => field.type !== 'hidden').map(field => [field, field.value, field.checked]);
  clearTyped();
  if (!id) {
    // a start whose answer never came, or that waits to be sent again (FAIL2-R2-1): nothing is asked of the server, so
    // nothing can refuse it - the marks stand
    settled(true);
    if (form && form.startBody && (!form.starting || form.retrying)) discardLate(form, '');
    if (page.nav === nav) go('');
    return undefined;
  }
  if (!(page.discardsOut instanceof Map)) page.discardsOut = new Map();  // D619 (3): no Sign box of it opens meanwhile
  page.discardsOut.set(id, (page.discardsOut.get(id) || 0) + 1);
  const signButton = $('#signButton');
  if (signButton) signButton.disabled = true;  // the attack's S4: nor is Sign offered meanwhile
  let refusal = null;
  try {
    await api(`${API}/${id}/discard`, { method: 'POST', json: {} });
  } catch (error) {
    refusal = error;
  } finally {
    const left = (page.discardsOut.get(id) || 1) - 1;
    if (left) page.discardsOut.set(id, left);
    else page.discardsOut.delete(id);
    offerSign();  // P5-PG-3 of round 5: the note drawn now - whichever it is - offers Sign by its own rule again
  }
  // carried out, or the dictation is gone anyway (a 404 has drawn "Dictation removed"); R4B-PG-6: an answer that never
  // came - or a proxy's page in place of lane A's - is no refusal: whether it was carried out is read from the server
  if (!refusal || refusal.status === 404) {
    settled(true);
    if (!refusal && page.nav === nav) go('');
    return undefined;
  }
  const said = lost ? `${refusal.message} ${DISCARD_LOST_TEXT}` : refusal.message;
  const sayIt = () => {
    if (refusal.status === 401) return;
    if (page.nav !== nav) {
      if (lost) tellLoss(said);  // the attack's C-5: what this Discard let go is said wherever he is now
      return;
    }
    showError(ERROR_BOXES[page.screen] || 'dictateError', said);
    announce(said);
    // R4B-PG-5, P5-PG-1 of round 5: said on the note screen, it stays said through the check of his lines, drawn yet or
    // not; P5-PG-2: said on a status screen, it is said again when the same step is drawn anew
    if (page.screen === 'note') page.checkSaid = { id, words: said };
    else if (page.screen === 'status') page.statusSaid = { nav, words: said };
    offerSign();  // the attack's S4: Sign as the screen offers it again
  };
  const unknown = outcomeUnknown(refusal);
  if (unknown) {
    // R4B-PG-6, and the attack's C-2 and C-3: an outcome not known is said at once as the failure it was, and read
    // again until known - the dictation gone (carried out: the marks stand, a start made anew is discarded late), or
    // there on two reads a late try apart (it was not); never known, it is answered as refused
    sayIt();
    if (await discardOutcome(id)) {
      settled(true);
      return undefined;
    }
  }
  // R3AP-3, D619 (4): refused, the dictation stays - so nothing discards it later: the other screens' forms are given
  // back (their late discard, if one waits, then does nothing), before anything that waited on this answer runs; and
  // remembered, so his next Discard of this dictation marks them again (the attack's C-4)
  for (const [other, before] of marked) {
    Object.assign(other, before, { lateDiscard: null });
    if (page.givenBack instanceof Set) page.givenBack.add(other);
  }
  settled(false);
  if (form && page.nav === nav && refusal.status !== 401) form.discarded = false;
  // P5-PG-5 of round 5: refused, what he had typed on this screen goes back into its boxes - into the box drawn now when
  // a redraw replaced the one emptied (BOX5R-5), and only into a box still as this Discard left it: never over what he
  // typed since, nor over what an earlier Discard gave back meanwhile (BOX5R-3, BOX5R-4)
  if (page.nav === nav && refusal.status !== 401) {
    for (const [field, value, checked] of typed) {
      const box = field.isConnected === false && field.id ? $(`#${field.id}`) : field;
      if (!box || (box.type === 'checkbox' ? box.checked : box.value !== '')) continue;
      Object.assign(box, { value, checked });
      if (box.id === 'lineEdit' && editing && page.editing === editing) editing.value = value;
    }
  }
  if (!unknown) sayIt();
  return undefined;
}

// The attack's C-2, C-3 (repair 4): whether a Discard of unknown outcome was carried out, read until known - true when
// the dictation is gone, false when it is there on two reads a late try apart (the server may still be finishing it on
// the first) or when it is never known.
async function discardOutcome(id) {
  let there = 0;
  for (let attempt = 0; attempt < LATE_TRIES && !idle.gone; attempt++) {
    if (attempt) await delay(lateDelay(attempt));
    const known = await discardHappened(id);
    if (known === true) return true;
    if (known === false && ++there === 2) return false;
  }
  return false;
}

// R4B-PG-6 (round 4): an act's answer whose outcome is not known - no answer came, or a page that is not lane A's own
// answer stood in for it (a proxy's 5xx). The server's own refusals carry its JSON, and say it did nothing.
function outcomeUnknown(error) {
  const status = error?.status ?? 0;
  return status === 0 || (status >= 500 && !(error?.data && typeof error.data === 'object'));
}

// R4B-PG-6: whether a Discard whose outcome is not known was carried out - the dictation read again: gone (404) means it
// was; there means it was not. A read that fails too leaves it not known, answered as refused: the dictation is given
// back and nothing discards it later behind his back (the refusal sentence says to try again).
async function discardHappened(id) {
  try {
    await api(`${API}/${id}`, { poll: true });
    return false;
  } catch (error) {
    return error.status === 404 ? true : null;  // gone; or not known (the read failed too)
  }
}

async function saveName() {
  const field = $('#printName');
  const name = String(field?.value || '').normalize('NFC').replace(/\s+/gu, ' ').trim();
  try {
    await api(PRINT_NAME_URL, { method: 'POST', json: { name } });
    page.printName = name;
    page.editingName = false;
    if (field) field.value = '';
    const holder = $('#signerHolder');
    if (holder) holder.innerHTML = signerView(page.printName, false);
    maybeArm();
  } catch (error) {
    showError('nameError', error.message);
  }
}

page.onCap = recorder => {
  if (page.recorder !== recorder) return;
  // 15:00 of pressed audio, or every one of the 60 pieces lane A takes used before it (pauses each seal one: PAGE-6)
  const words = recorder.stopped === 'full' ? FULL_TEXT : CAP_TEXT;
  showError('dictateError', words);
  announce(words);
  setTalk(false);
};

// --- Review: the words ---------------------------------------------------------------------------------------------------
// The machine transcript's words as lane W stores them (dictation/speech/contract.py Word.stored(): `start_ms` and
// `end_ms`, whole milliseconds or null), with their times in seconds for playback; a word without both has none.
function machineWords(detail) {
  return items(detail?.transcript?.machine?.words).filter(word => typeof word.text === 'string').map(word => {
    const timed = Number.isSafeInteger(word.start_ms) && Number.isSafeInteger(word.end_ms);
    return { text: word.text, start: timed ? word.start_ms / 1000 : null, end: timed ? word.end_ms / 1000 : null };
  });
}

function showWords(detail) {
  page.screen = 'words';
  page.words = machineWords(detail);
  page.plays = 0;
  page.player = new Player(detail.id, detail.audio?.parts);
  const typed = text(detail?.transcript?.machine?.text) || page.words.map(word => word.text).join(' ');
  draw(wordsView(detail, typed, page.words));
}

function redrawWords() {
  const box = $('#fixText');
  const holder = $('#words');
  if (!box || !holder) return;
  const words = timedWords(page.words, box.value);
  holder.innerHTML = words.map((word, i) => `<button type="button" class="word${word.kept ? '' : ' typed'}" data-action="hear" data-i="${i}">${escapeHtml(word.text)}</button>`).join(' ');
}

function hear(index) {
  const box = $('#fixText');
  const words = box ? timedWords(page.words, box.value) : page.words;
  const range = hearRange(words[index]);
  page.plays += 1;
  playOn(range ? range.from : 0, range ? range.to : null);
}

// A play of the screen's recording; its failure is said only while that recording is still the page's (PG2-11: a
// player wiped by leaving the screen threw "discarded or deleted" about a dictation that was neither).
function playOn(from, to) {
  const player = page.player;
  player?.play(from, to).catch(error => { if (page.player === player && !player.wiped) announce(error.message); });
}

async function confirmWords() {
  const id = page.dictationId;
  const box = $('#fixText');
  const nav = page.nav;
  if (!id || !box) return;
  const typedText = box.value;
  try {
    // lane A's confirmation (DICT-R-8): the words, the digest of the machine transcript the page showed (DICT-R-10: lane
    // A gives it under this very key), and the plays; lane A counts the words changed itself, and V1-D-12 (c)'s counts are
    // measured from the stored answer and offsets, never sent
    await api(`${API}/${id}/transcript`, { method: 'POST', json: { text: typedText,
      machine_sha256: text(page.dictation?.transcript?.machine_sha256), plays: page.plays } });
    if (page.nav !== nav) return;  // the doctor went elsewhere: nothing is drawn (PAGE-3)
    dropPlayer();
    openDictation(id);
  } catch (error) {
    if (page.nav === nav && error.status !== 401 && error.status !== 404) showError('wordsError', error.message);
  }
}

// --- Review: the note ----------------------------------------------------------------------------------------------------
function showNote(detail, poll = false) {
  // R4B-PG-7 (round 4): what he has typed in the box drawn open is kept through any redraw of it - an act's answer, the
  // check's own read - never redrawn from the words the box started from
  const box = $('#lineEdit');
  if (page.editing && page.editing === page.editingDrawn && box && typeof box.value === 'string') page.editing.value = box.value;
  if (page.editing && page.editing === page.editingDrawn && page.editing.target?.kind === 'row') {  // D796 (1): box by box
    const section = tableSections(detail.review).find(each => each.key === page.editing.target.section);
    items(section?.columns).forEach((column, at) => {
      const cell = $(`#rowCell${at}`);
      if (cell && typeof cell.value === 'string') page.editing.cells[text(column.key)] = cell.value;
    });
  }
  if (page.editing) page.editing = editingStill(page.editing, detail.review);
  page.screen = 'note';
  if (!page.player || page.player.dictationId !== detail.id) {
    dropPlayer();
    page.player = new Player(detail.id, detail.audio?.parts);
  }
  page.words = machineWords(detail);
  const html = noteView(page.shell, detail, page);
  const table = tableCheckShown(detail);
  // lane B's B6m (D896 Q2): while the table check is out, a poll finding the same drawing leaves it - and his focus - be
  // (lane B's B6n, R15-VIEW-2: and the focus moves only when this drawing changed - a poll that drew nothing moves none)
  const drew = !(poll && table && html === page.tableCheckHtml);
  if (drew) draw(html);
  page.tableCheckHtml = table ? html : null;
  page.editingDrawn = page.editing;
  if (page.noteActOut) noteBusy(true);  // B4: drawn while a note act is out - its other acts drawn busy
  if (signingNote(detail.id)) {
    // SIGN3-1: this note's Sign is answering (asked on an earlier screen of it): drawn read only, its answer redraws it
    for (const control of $$('#main button, #main textarea')) control.disabled = true;
    showError('noteError', SIGNING_TEXT);
    return;
  }
  const check = lineCheckOf(detail.review);
  if (check === 'checking' || table) {
    // D609: the note is read only while the check is out (its answer redraws the review), polled until it ends. D619 (5):
    // playing his dictation and leaving stay open, and Discard while no dictation thread has taken the check up. Lane B's
    // B6m (D896 Q2): a table note's table check too - every answer waits for it (lane N's 409 `checking`)
    // (the attack's C-1: and while the service is silent - lane A takes a Discard unless the check's send is in flight,
    // and says so when it is)
    const job = detail?.processing?.job;
    // B6p (D912 P3): in the page's own wait (no drawn item: the read after his refused act failed) no act is on
    const own = table && !tableCheckOf(detail.review);
    const open = [...OPEN_WHILE_CHECKING, ...(!own && (checkWaits(detail) || serviceSilent(detail)
      || (table && job?.kind === 'check_table' && job?.state === 'queued')) ? ['discard'] : [])];
    const was = page.checkOpen || [];
    const had = env.document()?.activeElement;
    let took = false;
    if (drew) {
      for (const control of $$('#main button, #main textarea')) control.disabled = true;
      for (const control of $$(open.map(action => `#main [data-action="${action}"]`).join(', '))) control.disabled = false;
    } else {
      // lane B's B6o (the lead's D908, R16-VIEW-1): a poll that drew nothing touches nothing - never every control off and
      // the open ones on again (Chromium sends the focus of a control it turns off to <body>, and turning it on does not
      // bring it back): only a control whose state changed is set, once (Discard, once the check is taken up)
      for (const action of was.filter(each => !open.includes(each))) {
        if (had?.dataset?.action === action) took = true;  // the control he is on: Chromium sends its focus to <body>
        for (const control of $$(`#main [data-action="${action}"]`)) control.disabled = true;
      }
      for (const action of open.filter(each => !was.includes(each))) {
        for (const control of $$(`#main [data-action="${action}"]`)) control.disabled = false;
      }
    }
    page.checkOpen = open;
    // R4B-PG-5: a refusal said while this check is out (his Discard's) stays said through the poll's redraws
    if (page.checkSaid && page.checkSaid.id === detail.id) showError('noteError', page.checkSaid.words);
    // B6m (D896 Q2, R14-VIEW-1): the sentence at the top takes the focus a redraw took from him - never <body> (lane B's
    // B6o, R16-VIEW-1: and the focus of the control he was on that this poll turned off, e.g. Discard once the check is
    // taken up; a poll that turned off nothing he was on moves no focus)
    if (table && ((drew && focusLost()) || took)) $('#tableCheck')?.focus?.();
    const id = detail.id;
    page.tableCheckWas = table ? id : null;
    stopPolling();
    page.poll = env.setTimeout(() => { if (page.dictationId === id && page.screen === 'note') openDictation(id, { poll: true }); }, POLL_MS);
    return;
  }
  // B6m (D896 Q2): the table check ended under his eyes - the screen takes the focus its redraw took, never <body>
  if (page.tableCheckWas === detail.id && focusLost()) $('#main')?.focus?.();
  page.tableCheckWas = null;
  // its check has ended: what it refused is no longer so - what stays true (the idle warning's cancelling) is said again
  if (page.checkSaid?.stays && page.checkSaid.id === detail.id) showError('noteError', page.checkSaid.words);
  page.checkSaid = null;
  const asked = page.lineCheck;
  page.lineCheck = null;
  if (asked && asked.nav === page.nav && asked.id === detail.id && check === 'needed') showError('noteError', CHECK_ENDED_TEXT);
  // D619 (3): the Sign box opens only as the result of his own Sign press - still pending (no act of his since: onClick
  // cancels it), over the very drawing it was pressed on, with nothing else open or pending: no box open (Discard's, the
  // Sign box itself, the idle warning: each read from the box itself, which Escape closes without a click - the attack's
  // S3) and no Discard, act or Sign of this note in flight
  if (asked && asked.nav === page.nav && asked.id === detail.id && asked.draft === detail.review?.draft && check === 'done'
    && signReady(detail.review) && !dialogOpen() && !$('#discardDialog')?.open && !$('#signDialog')?.open
    && !discardOut(detail.id) && textDigest(signedText(detail.review) ?? '') === asked.pressed) signNote();
}

// The lead's B4 brief (repair 3's left item): while one note act is out (D800 (2) sends no other), the note's other acts
// are drawn busy - each control of a note act out of use, the screen marked aria-busy - so a press is never dropped
// unseen; its answer's drawing (or the act's end) draws them back. Only the controls it took out of use are given back.
function noteBusy(on) {
  const main = $('#main');
  if (main?.setAttribute) {
    if (on) main.setAttribute('aria-busy', 'true');
    else main.removeAttribute?.('aria-busy');
  }
  // drawn read only meanwhile (a check out, D609; this note's Sign answering): nothing given back now - its own drawing
  // gives each control back
  const readOnly = !on && (lineCheckOf(page.dictation?.review) === 'checking' || tableCheckShown(page.dictation)
    || signingNote(page.dictationId));
  for (const control of $$('#main [data-action]')) {
    if (!NOTE_CLICKS.has(control?.dataset?.action)) continue;
    if (on && !control.disabled) {
      control.disabled = true;
      control.dataset.busy = '1';
    } else if (!on && control.dataset.busy) {
      delete control.dataset.busy;
      if (!readOnly) control.disabled = false;
    }
  }
}

// One act of the doctor's on the draft the page drew, as lane N's note route takes it: {draft, revision, op} (the draft's
// id from the review payload, so an act on a draft replaced in another tab is refused rather than applied to the new
// one; and the review's revision, so one made against a drawing the draft has since moved past is refused too - the
// lead's D800 (2): one act pressed twice lands once). The page sends no act while one is in flight - from its press until
// its answer is drawn (`acting`) - and none on the second click of a gesture (onClick).
async function noteAct(op, { fromBox = false } = {}) {
  const id = page.dictationId;
  const box = page.editing;  // the box open when this act was sent
  const draft = page.dictation?.review?.draft;
  const revision = page.dictation?.review?.revision;
  const nav = page.nav;
  if (!id || !Number.isSafeInteger(draft) || !Number.isSafeInteger(revision)) return;
  if (signingNote(id)) {  // SIGN2-2, SIGN3-1: nothing of this note is sent while its Sign answers, and that is said
    showError(ERROR_BOXES[page.screen] || 'noteError', SIGNING_TEXT);
    return;
  }
  if (lineCheckOf(page.dictation?.review) === 'checking') {  // D609: read only while the check is out, and said
    showError('noteError', CHECKING_TEXT);
    return;
  }
  if (tableCheckShown(page.dictation)) return $('#tableCheck')?.focus?.();  // B6m (D896 Q2): drawn read only, said
  if (page.noteActOut) return;  // D800 (2): a note act in flight - from its press until its answer is drawn - no second
  const out = {};
  page.noteActOut = out;
  noteBusy(true);  // B4: the other acts drawn busy meanwhile, never a press dropped unseen
  // an act in flight: Sign waits for its answer AND its redraw (ID-1, PAGE-2; SG-1: a box still drawn meanwhile - its
  // Cancel redraws the note as it was - never offers Sign over a note the server has already changed)
  page.acting += 1;
  const sign = $('#signButton');
  if (sign) sign.disabled = true;
  let refused = null;
  try {
    try {
      await api(`${API}/${id}/note`, { method: 'POST', json: { draft, revision, op } });
    } catch (error) {
      refused = error;
    }
    if (page.nav !== nav) return;  // the doctor went elsewhere: nothing is drawn (PAGE-3)
    if (refused && (refused.status === 401 || refused.status === 404)) return;
    // the attack's S2, S2b (repair 4): the answer closes only the box whose own Save this was, and only when the server
    // took it - a box opened while the act was out, or his Save refused, stays open with what he typed
    if (fromBox && !refused && page.editing === box) page.editing = null;
    page.ask = null;
    if (refused) waitFor(id, refused);  // B6p (D912 P3): refused by the TABLE check - its own key - the page waits
    await openDictation(id);
  } finally {
    if (page.noteActOut === out) {
      page.noteActOut = null;
      noteBusy(false);
    }
    if (page.nav === nav) {
      page.acting = Math.max(0, page.acting - 1);
      offerSign();
    }
  }
  if (refused && page.nav === nav) {
    sayRefused(id, refused.message);
    // B6m (D896 Q2, R14-VIEW-1): an answer the table check made wait is said where he looks, the focus there
    if (refused.data?.details?.refusal === 'checking' && focusLost()) ($('#tableCheck') || $('#noteError'))?.focus?.();
  }
}

// R4B-PG-5, P5-PG-2 of round 5: an act's refusal said on the note screen stays said through the check of his lines, in
// whatever order their answers fall (showNote says it again at each drawing of that check, and drops it at its end)
function sayRefused(id, words) {
  showError(ERROR_BOXES[page.screen] || 'noteError', words);
  if (page.screen === 'note') page.checkSaid = { id, words };
}

// Sign as the note screen offers it now, once an act's answer is drawn - by the drawn Sign button's own rule, so never
// while the check of his lines is out or this note's Sign answers (R4B-PG-8 of round 4)
function offerSign() {
  const button = $('#signButton');
  const review = page.dictation?.review;
  if (button && page.screen === 'note') {
    button.disabled = !(signReady(review) && lineCheckOf(review) !== 'checking' && !signingNote(page.dictationId));
  }
}

function entryById(review, id) {
  return reviewEntries(review).find(entry => entry.id === id) || null;
}

// A decision on an entry, by its positions [start, end) (lane N's decide act); Put it back names its sentence. The two
// choices an entry has (D800 (1): no Keep this one) and a used entry's Leave it out of each place (D879 (I2)) - no other.
const DECISION_CHOICES = new Set(['put_back', 'leave_out']);
const decision = id => DECISION_CHOICES.has(id) || /^leave_out_of:./.test(id);
function decide(entryId, choice, sentence) {
  const entry = entryById(page.dictation?.review, entryId);
  if (!entry || !decision(choice)) return;
  const op = { op: 'decide', start: entry.start, end: entry.end, choice };
  if (sentence) op.sentence = sentence;
  noteAct(op);
}

// A held sentence's Edit, Delete and keep-as-own first offer the choices of each undecided entry holding it.
function offerHolders(sentence) {
  const held = holders(page.dictation?.review, sentence);
  if (!held.length) return false;
  page.ask = { sentence, entries: held };
  showNote(page.dictation);
  return true;
}

// The attack's S2 (repair 4): a box kept through a redraw stands at the line of what it changes, found again by its target;
// one whose sentence, typed field, item or fact the note no longer holds is closed - never left open where nothing is drawn
function editingStill(editing, review) {
  const target = editing.target || {};
  if (target.kind === 'sentence' || target.kind === 'typed') {
    const line = lineIndexOf(review, entry => (target.kind === 'sentence'
      ? lineSentences(entry).some(sentence => sentence.id === target.sentence) : text(entry.field) && entry.field === target.field));
    return line >= 0 ? Object.assign(editing, { line }) : null;
  }
  if (target.kind === 'cell') {  // D792's Type it: its row still drawn, the cell still empty
    const line = lineIndexOf(review, entry => entry.kind === 'row' && entry.item === target.item
      && items(entry.cells).some(cell => cell.column === target.column && !text(cell.text)));
    return line >= 0 ? Object.assign(editing, { line }) : null;
  }
  if (target.kind === 'item') return items(review?.items).some(item => item.id === target.item) ? editing : null;
  if (target.kind === 'row') return tableSections(review).some(section => section.key === target.section) ? editing : null;
  if (target.kind === 'fact') return items(review?.facts).some(fact => fact.id === target.id) ? editing : null;
  return editing;
}

function startLineEdit(index, value, target) {
  page.editing = { line: index, value, target };
  showNote(page.dictation);
  $('#lineEdit')?.focus?.();  // PG2-12: the box drawn takes the focus its Edit button had
}

function lineIndexOf(review, predicate) {
  return noteLines(review).findIndex(predicate);
}

// The act a must-act item's choice sends: exactly the server's `op` for it (lane N's review `items`), with the text
// the doctor typed under the key the choice names (`text`), when it takes one. D854 (R8-VIEW-2): a button names its choice
// by id alone, so an id two choices share names neither - nothing is sent, never the first one's act
function itemAct(item, choiceId, typed) {
  const named = items(item?.choices).filter(entry => entry.choice === choiceId);
  const choice = named.length === 1 ? named[0] : null;
  if (!choice || !choice.op || typeof choice.op !== 'object' || Array.isArray(choice.op)) return null;
  const op = { ...choice.op };
  if (typeof choice.text === 'string' && choice.text) op[choice.text] = String(typed ?? '');
  return op;
}

// A row's Delete (lane N's delete_item of the row's item; BUILD-PLAN 3.6): whether a cell of the row is held - its
// holders then offered first, as for each held sentence's acts (lane N refuses a held row's delete_item)
function rowCellsHeld(review, itemId) {
  const line = noteLines(review).find(entry => entry.kind === 'row' && entry.item === itemId);
  return Boolean(line) && lineSentences(line).some(sentence => offerHolders(sentence.id));
}

// D818 (E): whether the row's row item asks words now (an open left_out item of that row, in lane N's `open`)
function rowItemAsks(review, itemId) {
  return items(review?.open).some(entry => entry?.kind === 'left_out' && entry.row === itemId);
}

// whether a Delete of the row, other than its row item's own, is held: its row item asks words, or a cell of it is held
function rowHeld(review, itemId) {
  return rowItemAsks(review, itemId) || rowCellsHeld(review, itemId);
}

// A gap's or a flag's answer: a fixed choice is sent at once; Type it opens a box in the item, sent by Save.
function answerItem(itemId, choice, needsText) {
  const item = items(page.dictation?.review?.items).find(entry => entry.id === itemId);
  if (!item) return;
  // a mark on a sentence an undecided entry holds (its Edit, Delete or keep as your own, or where a word used twice is
  // kept): the entries' choices first
  if ([item.sentence, ...strings(item.sentences)].some(sentence => text(sentence) && offerHolders(sentence))) return;
  // a doubted row's Delete the row: its held cells' entries first, as the grid's own Delete (Keep the row changes no word);
  // D818 (E): and while its row item asks words, any Delete the row but that item's own (which names its part) is held
  const chosen = itemAct(item, choice, '');
  if (chosen?.op === 'delete_item' && !chosen.part && rowItemAsks(page.dictation?.review, chosen.item)) {
    showError('noteError', ROW_ITEM_HELD_TEXT);
    return;
  }
  if (chosen?.op === 'delete_item' && rowCellsHeld(page.dictation?.review, chosen.item)) return;
  if (needsText) {
    page.editing = { line: -1, value: '', target: { kind: 'item', item: item.id, choice } };
    showNote(page.dictation);
    $('#lineEdit')?.focus?.();
    return;
  }
  const op = itemAct(item, choice, '');
  if (op) noteAct(op);
}

// What is drawn, read back from the document as the note's lines (ID-1, PAGE-2; N12): every piece of the note's text
// drawn is a .line-text span, read in the drawing's order - a line's whole text, and in a table (BP-11) its column
// titles once, then each row's cells. A line is its piece; a row line is rebuilt from its own drawn cells under its
// table's drawn titles (rowText). null when the pieces drawn are not as many as the lines need (one missing - a line or
// a cell an open box hides - or one more).
function drawnLines(review) {
  const pieces = $$('#noteLines .line-text').map(span => String(span.textContent ?? ''));
  const lines = noteLines(review);
  const out = [];
  let at = 0;
  let titles = [];
  lines.forEach((line, index) => {
    if (line.kind !== 'row') {
      out.push(pieces[at]);
      at += 1;
      return;
    }
    const width = items(line.cells).length;
    if (!sameTable(lines[index - 1], line)) {
      titles = pieces.slice(at, at + width);
      at += width;
    }
    out.push(rowText(titles, pieces.slice(at, at + width)));
    at += width;
  });
  return at === pieces.length ? out : null;
}

// The bold runs drawn (D958), read back from the drawing - each cell's <strong>, its place among the cell's words by the
// .cell-lead words drawn before it - as [line, column, i, j]: its row line's place among the note's lines, its cell's
// column, its first and last word, in the order lane R's note_text.strong_runs names them ([] for none); null when a
// drawn run is not one run of its cell's words where its lead says. The page's one copy of what the server signs after
// the shown text, as rowText is of the row line: read from what is drawn, never from the payload.
function drawnRuns(review) {
  const spans = $$('#noteLines .line-text');
  const lines = noteLines(review);
  const out = [];
  let at = 0;
  let whole = true;
  lines.forEach((line, index) => {
    if (line.kind !== 'row') {
      at += 1;
      return;
    }
    const width = items(line.cells).length;
    if (!sameTable(lines[index - 1], line)) at += width;  // its table's column titles, drawn once before its rows
    spans.slice(at, at + width).forEach((span, column) => {
      const strong = span?.querySelector?.('strong');
      if (!strong) return;
      const before = String(span.querySelector('.cell-lead')?.textContent ?? '');
      const bold = String(strong.textContent ?? '');
      const drawn = String(span.textContent ?? '');
      const next = drawn.slice(before.length + bold.length);
      if (!bold || bold.includes('  ') || !drawn.startsWith(before + bold) || (before && !before.endsWith(' '))
        || (next && !next.startsWith(' '))) whole = false;
      const first = before ? before.split(' ').length - 1 : 0;
      out.push([index, column, first, first + bold.split(' ').length - 1]);
    });
    at += width;
  });
  return whole ? out : null;
}

// What the Sign carries the digest of (N12; D958: the bold runs are part of what he signs): the drawn note (drawnNote)
// and - only when a cell is drawn bold - what lane R's note_text.signed_text adds after the shown text: a line break, the
// character U+0002 (which no printed line holds) and the compact JSON of the runs read back from the drawing (drawnRuns);
// null when what is drawn is not the note. A note with no bold run signs exactly the drawn note, as before.
const STRONG_TAIL = '\n\u0002';
function signedText(review) {
  const shown = drawnNote(review);
  const runs = shown === null ? null : drawnRuns(review);
  if (shown === null || runs === null) return null;
  return runs.length ? `${shown}${STRONG_TAIL}${JSON.stringify(runs)}` : shown;
}

// The note exactly as it is on the screen now (ID-1, PAGE-2): the drawn lines (drawnLines) joined by line breaks - or
// null when what is drawn is not every line of the note, each as the server composed it (a line an open box hides, a
// line missing, a cell drawn under another title), which nothing may sign. N12's digest is of this text; the server
// composes its own and refuses any other.
function drawnNote(review) {
  const drawn = drawnLines(review);
  const lines = noteLines(review).map(line => line.text);
  if (!lines.length || !drawn || drawn.length !== lines.length || drawn.some((line, at) => line !== lines[at])) return null;
  return drawn.join('\n');
}

// Sign is offered only with nothing open, no box of a change open and no act in flight (ID-1, PAGE-2).
// The attack's S1 and S4 (repair 4): and never while a later read of the note is still out (the drawing is about to change)
// or a Discard's answer is out (D619 (3): nothing else pending).
// D619 (3), P5-PG-3 of round 5: whether a Discard of this dictation has its answer out - only its own Sign waits
function discardOut(id) {
  return Boolean(id) && page.discardsOut instanceof Map && (page.discardsOut.get(id) || 0) > 0;
}

function signReady(review) {
  return Boolean(review) && openCount(review).signable && !page.editing && !page.acting && !discardOut(page.dictationId)
    && (page.drawnRead || 0) === (page.reads || 0);
}

async function signNote() {
  const review = page.dictation?.review;
  if (!review || !openCount(review).signable) return;
  if (!signReady(review)) {
    showError('noteError', EDIT_OPEN_TEXT);
    return;
  }
  // D609: Sign's first step - the lines he chose by one click are checked against his dictation; its end opens the box
  const check = lineCheckOf(review);
  if (check === 'checking') {
    showError('noteError', CHECKING_TEXT);
    return;
  }
  if (check === 'needed') {
    // D619 (3): his press is what may open the Sign box when the check ends - named now, at the press, over the drawing
    // it was pressed on (LC6-A); any act of his after it cancels it (onClick), and the check's end opens nothing else
    page.lineCheck = { nav: page.nav, id: page.dictationId, draft: review.draft, pressed: textDigest(signedText(review) ?? '') };
    checkLines(page.lineCheck);
    return;
  }
  const shown = signedText(review);  // D958: the drawn note, and the bold runs drawn when there are any
  if (shown === null) {
    showError('noteError', NOT_DRAWN_TEXT);
    return;
  }
  // the box names this drawing of this dictation: its Sign signs exactly these lines, or nothing (SG-1, PA-8)
  const words = $('#signText');
  if (words) words.textContent = signBoxText(review, noteCoded(page.shell, page.dictation));
  const box = openBox($('#signDialog'));
  if (box) page.signing = { nav: page.nav, id: page.dictationId, draft: review.draft, digest: textDigest(shown), box };
}

async function signGo() {
  const asked = page.signing;
  page.signing = null;
  const id = page.dictationId;
  const review = page.dictation?.review;
  const nav = page.nav;
  const dialog = $('#signDialog');
  if (dialog?.open) dialog.close();
  // the box was asked on another screen than this one (PA-8), or a box has opened over it since (D627): nothing is signed
  if (!asked || asked.nav !== nav || asked.id !== id || asked.box !== page.boxes) return;
  if (!id || !review || !openCount(review).signable) return;
  if (!signReady(review)) {
    showError('noteError', EDIT_OPEN_TEXT);
    return;
  }
  const shown = signedText(review);  // D958: the drawn note, and the bold runs drawn when there are any
  if (shown === null) {
    showError('noteError', NOT_DRAWN_TEXT);
    return;
  }
  const digest = textDigest(shown);
  if (review.draft !== asked.draft || digest !== asked.digest) {
    // redrawn while the box was open (SG-1): the box named another drawing, so it signs nothing
    showError('noteError', REDRAWN_TEXT);
    return;
  }
  page.acting += 1;
  if (!(page.signingNow instanceof Set)) page.signingNow = new Set();
  page.signingNow.add(id);  // SIGN2-2, SIGN3-1, R3AP-1: no act of this note is sent while its Sign answers
  for (const control of $$('#main button, #main textarea')) control.disabled = true;
  let refused = null;
  try {
    await api(`${API}/${id}/sign`, { method: 'POST', json: { shown_sha256: digest } });
  } catch (error) {
    refused = error;
  } finally {
    page.signingNow.delete(id);
    if (page.nav === nav) page.acting = Math.max(0, page.acting - 1);
  }
  if (page.nav !== nav) {
    // SIGN3-1: the doctor went elsewhere - and when that is this same note, opened again meanwhile (its read drawn or
    // still out: R3AP-2), it is read again now, so it shows what the Sign did (and its refusal, in its own box); the
    // read taken before the Sign answered is the older one, which draws nothing
    if (page.dictationId !== id || (refused && (refused.status === 401 || refused.status === 404))) return;
    const again = page.nav;
    await openDictation(id);
    if (refused && page.nav === again) showError(ERROR_BOXES[page.screen] || 'noteError', refused.message);
    return;
  }
  if (refused && (refused.status === 401 || refused.status === 404)) return;
  if (!refused) dropPlayer();
  if (refused) waitFor(id, refused);  // B6p (D912 P3): refused by the TABLE check - its own key - the page waits
  await openDictation(id);
  // SIGN2-3: said in the box of the screen now drawn - the signed one too, when another tab signed meanwhile
  if (refused && page.nav === nav) sayRefused(id, refused.message);
}

// D609: the check of the lines he chose, asked for by his Sign: lane N's check-lines act, {draft}; the review is then
// drawn as the server has it (read only while the check is out), and the check's end opens the Sign box.
async function checkLines(asked = null) {
  const id = page.dictationId;
  const draft = page.dictation?.review?.draft;
  const nav = page.nav;
  if (!id || !Number.isSafeInteger(draft) || page.acting || signingNote(id)) {
    if (page.lineCheck === asked) page.lineCheck = null;  // nothing was asked: his press opens nothing later
    return;
  }
  page.checkSaid = null;  // a refusal said before this check is not about it
  page.acting += 1;
  const sign = $('#signButton');
  if (sign) sign.disabled = true;
  let refused = null;
  try {
    await api(`${API}/${id}/check-lines`, { method: 'POST', json: { draft } });
  } catch (error) {
    refused = error;
  } finally {
    if (page.nav === nav) page.acting = Math.max(0, page.acting - 1);
  }
  if (page.nav !== nav) return;  // the doctor went elsewhere: nothing is drawn (PAGE-3)
  // refused: his press asks nothing more - an answer that never came is no refusal (P5-PG-2 of round 5): the read after
  // it says whether the check was queued, and its end opens the box, or says the check did not finish (showNote)
  if (refused && page.lineCheck === asked && !outcomeUnknown(refused)) page.lineCheck = null;
  if (refused && (refused.status === 401 || refused.status === 404)) return;
  await openDictation(id);
  // BOX5R-2: an answer that never came, while his press stands (the read shows the check out, or its end already opened
  // the Sign box) or the idle warning's cancelling is kept, is not said as a failure to try again - what the screen draws
  // is what is true
  const stands = outcomeUnknown(refused) && ((asked && page.lineCheck === asked) || Boolean(page.signing) || page.checkSaid?.stays);
  if (refused && page.nav === nav && !stands) sayRefused(id, refused.message);
}

// "Write it again" (V1-D-21) and "Try again" (V1-D-9): lane N's write-again act, {template}; the server takes the
// enabled version of that template.
async function writeAgain(templateId) {
  const id = page.dictationId;
  const nav = page.nav;
  // D640 (1): the dictation's own note type is always its own to write again in, listed by the page or not - an
  // operator's specialty change never stops a dictation already started; his practice's specialties decide the others
  const chosen = templatesOf(page.shell).find(t => t.id === templateId)?.id || noteTemplateId(page.dictation);
  if (!id || !chosen) return;
  try {
    await api(`${API}/${id}/write-again`, { method: 'POST', json: { template: chosen } });
    if (page.nav !== nav) return;  // the doctor went elsewhere: nothing is drawn (PAGE-3)
    dropPlayer();
    await openDictation(id);
  } catch (error) {
    if (page.nav === nav && error.status !== 401 && error.status !== 404) {
      showError(page.screen === 'failed' ? 'failedError' : 'noteError', error.message);
    }
  }
}

// A7: his choice at "Choose the note type" - lane A's choose-type, {template}, a type his list holds; one at a time (every
// button off while it is out), then the dictation read again; refused, said in the screen's own box, its buttons back
async function chooseType(templateId) {
  const id = page.dictationId;
  const nav = page.nav;
  const chosen = templatesOf(page.shell).find(t => t.id === templateId);
  if (!id || !chosen || page.acting) return;
  page.acting += 1;
  for (const control of $$('#main button')) control.disabled = true;
  try {
    await api(`${API}/${id}/choose-type`, { method: 'POST', json: { template: chosen.id } });
    if (page.nav === nav) await openDictation(id);
  } catch (error) {
    if (page.nav === nav && error.status !== 401 && error.status !== 404) {
      for (const control of $$('#main button')) control.disabled = false;
      showError('chooseError', error.message);
    }
  } finally {
    if (page.nav === nav) page.acting = Math.max(0, page.acting - 1);
  }
}

// "Try again" of a transcription that failed (FAIL-5; SPEC 3.4: busy is offered as Try again, a new run): lane A's
// transcribe-again act; the stored recording is sent again only when no answer of it was paid for (a paid answer is
// reused, FAIL-6).
async function transcribeAgain() {
  const id = page.dictationId;
  const nav = page.nav;
  if (!id) return;
  try {
    await api(`${API}/${id}/transcribe-again`, { method: 'POST', json: {} });
    if (page.nav !== nav) return;
    await openDictation(id);
  } catch (error) {
    if (page.nav === nav && error.status !== 401 && error.status !== 404) showError('failedError', error.message);
  }
}

// An entry's words played from the confirmed words' times (lane A's detail `transcript.doctor.words`, in the same
// order as lane N's positions: each segment's words in label order); no time, no range.
function entryPlay(detail, entry) {
  const words = items(detail?.transcript?.doctor?.words);
  const first = words[entry?.positions?.[0]];
  const last = words[entry?.positions?.[entry.positions.length - 1]];
  if (!first || !last || !Number.isFinite(first.start_ms) || !Number.isFinite(last.end_ms)) return null;
  return { start: first.start_ms / 1000, end: last.end_ms / 1000 };
}

function playEntry(entryId, { kept = false } = {}) {
  const entry = entryById(page.dictation?.review, entryId);
  const play = entry ? entryPlay(page.dictation, kept ? { positions: entry.kept } : entry) : null;
  const range = play ? hearRange(play) : null;
  playOn(range ? range.from : 0, range ? range.to : null);
}

// --- events ------------------------------------------------------------------------------------------------------------
const NOT_TEXT_INPUTS = new Set(['checkbox', 'radio', 'button', 'submit', 'reset', 'range', 'color', 'file', 'image']);

// A box that takes typed text (or a select, which Space opens): Space stays the box's own there.
function editable(target) {
  if (!target || typeof target !== 'object') return false;
  const tag = String(target.tagName || '').toUpperCase();
  if (tag === 'INPUT') return !NOT_TEXT_INPUTS.has(String(target.type || 'text').toLowerCase());
  return tag === 'TEXTAREA' || tag === 'SELECT' || Boolean(target.isContentEditable);
}

function isSpace(event) {
  return event.code === 'Space' || event.key === ' ';
}

// Where Space keeps its own meaning: a box that takes text, a select, a check box it ticks (PG2-8: the synthetic box
// could not be ticked from the keyboard), or anything while a dialog is open (PG2-4: its buttons answer Space).
function spaceIsOwn(target) {
  if (editable(target) || dialogOpen()) return true;
  return String(target?.tagName || '').toUpperCase() === 'INPUT'
    && ['checkbox', 'radio'].includes(String(target.type || '').toLowerCase());
}

function dialogOpen() {
  return $$('dialog').some(dialog => dialog.open);
}

// D627 (round 5's R5-SIGN-1): NOTHING EVER COVERS AN OPEN ACT BOX. Every box opens here, never over another (the idle
// warning, opening by itself, first closes the act box under it: showIdleWarning), and each opening is counted - the
// Sign and Discard boxes act only while no box has opened since their own (signGo, discardGo). 0: nothing opened.
function openBox(dialog) {
  if (dialogOpen()) return 0;
  page.boxes = (page.boxes || 0) + 1;
  if (dialog && typeof dialog.showModal === 'function') dialog.showModal();
  return page.boxes;
}

// A5-1, BOX5R-1: whether the idle warning closed within a double click's reach - a click or a press of Hold to talk then
// was aimed at it, and acts on nothing it now lands on (onClick, talkDown)
function justClosed() {
  return idle.closedAt !== null && env.now() - idle.closedAt < CLICK_THROUGH_MS;
}

// The Sign or Discard box closes and what it asked is cancelled, with a Sign press still waiting for its check: the
// sentence of what was cancelled, or ''
function closeActs() {
  const cancelled = page.signing || page.lineCheck ? SIGN_COVERED_TEXT : page.discarding ? DISCARD_COVERED_TEXT : '';
  Object.assign(page, { signing: null, discarding: null, lineCheck: null });
  for (const box of [$('#signDialog'), $('#discardDialog')]) if (box?.open) box.close();
  return cancelled;
}

// The acts a click may make while the screen in #main is one being left (its next one still loading): going elsewhere,
// and the boxes and notices outside #main, which check their own screen. Every other act is the drawn screen's (PA-1).
const ANY_TIME_ACTS = new Set(['new', 'list', 'open', 'discard-go', 'discard-cancel', 'sign-go', 'sign-cancel',
  'stay-signed-in', 'idle-close', 'reload']);
// D619 (3): the clicks that are not an act of his after a Sign press (onClick): Sign itself, its box's two buttons,
// listening to his dictation, and the idle warning's own buttons. Every other click cancels the pending Sign.
const KEEPS_SIGN = new Set(['sign', 'sign-go', 'sign-cancel', 'play-all', 'hear', 'play-entry', 'play-kept',
  'stay-signed-in', 'idle-close']);
// D800 (2): the clicks of the note's acts and their boxes - each sends lane N's act, or opens or closes the box whose Save
// sends one; the second (or third) click of one gesture - a double click - is no choice of its own on any of them (as
// app.js's exports and billing.js hold it), so it acts on nothing and opens or closes nothing
const NOTE_CLICKS = new Set(['decide', 'answer', 'answer-fact', 'edit-sentence', 'delete-sentence', 'type-cell', 'add-row',
  'save-row', 'delete-row', 'edit-typed', 'save-line', 'cancel-line', 'cancel-ask']);

function onClick(event) {
  const button = event.target?.closest?.('[data-action]');
  if (!button) return;
  if (justClosed() && !event.target?.closest?.('dialog[open]')) return;
  const action = button.dataset.action;
  const data = button.dataset;
  const review = page.dictation?.review;
  if (action === 'skip') {
    // the skip link moves the focus to the screen, never the address: an address the page does not know is the list
    event.preventDefault?.();
    $('#main')?.focus?.();
    return;
  }
  if (!ANY_TIME_ACTS.has(action) && page.drawnNav !== page.nav) return;  // a screen being left acts on nothing (PA-1)
  if ((event.detail || 0) > 1 && NOTE_CLICKS.has(action)) return;  // D800 (2): a gesture's second click is no act
  // D619 (3), the lead's decision after round 4 (R4B-PG-1, R4B-PG-2, R4B-PG-8): any act of his after his Sign press -
  // Discard pressed (answered or refused, or its box kept), an edit, an answer, leaving - cancels that press: the
  // check's end then opens no Sign box (Sign is pressed again). Listening, and the Sign box's own buttons, do not.
  if (!KEEPS_SIGN.has(action)) page.lineCheck = null;
  if (action === 'new') go('#new');
  else if (action === 'list') go('');
  else if (action === 'open' && UUID.test(data.id || '')) go(`#d/${data.id}`);
  else if (action === 'change-name') {
    page.editingName = true;
    const holder = $('#signerHolder');
    if (holder) holder.innerHTML = signerView(page.printName, true);
  } else if (action === 'save-name') saveName();
  else if (action === 'finish') finishDictation();
  else if (action === 'discard') askDiscard();
  else if (action === 'discard-go') discardGo();
  else if (action === 'discard-cancel') {
    page.discarding = null;
    $('#discardDialog')?.close();
  } else if (action === 'transcribe-again') transcribeAgain();
  else if (action === 'play-all') playOn(0, null);
  else if (action === 'hear') hear(Number(data.i));
  else if (action === 'confirm-words') confirmWords();
  else if (action === 'decide') decide(data.entry, data.choice, data.sentence);
  else if (action === 'play-entry') playEntry(data.entry);
  else if (action === 'play-kept') playEntry(data.entry, { kept: true });
  else if (action === 'answer-fact') {
    const fact = items(review?.facts).find(entry => entry.id === data.fact);
    if (!fact) return;
    if (data.text === '1') {
      page.editing = { line: -1, value: '', target: { kind: 'fact', id: fact.id, choice: data.choice } };
      showNote(page.dictation);
      $('#lineEdit')?.focus?.();
      return;
    }
    const op = factAct(fact, data.choice, '');
    if (op) noteAct(op);
  }
  else if (action === 'cancel-ask') {
    page.ask = null;
    showNote(page.dictation);
  } else if (action === 'edit-sentence' || action === 'delete-sentence') {
    const sentence = data.sentence;
    if (offerHolders(sentence)) return;
    const index = lineIndexOf(review, line => lineSentences(line).some(entry => entry.id === sentence));
    if (action === 'delete-sentence') noteAct({ op: 'delete', sentence });
    // the box starts from the sentence's own words, never its line's (a number, or the line's other sentences)
    else if (index >= 0) startLineEdit(index, text(lineSentence(review, sentence)?.text), { kind: 'sentence', sentence });
  } else if (action === 'type-cell') {
    // D792 (B1's second repair): Type it in an empty cell of a row - a box in that cell, sent by Save as lane N's type_cell
    const item = text(data.item);
    const column = text(data.column);
    const index = lineIndexOf(review, line => line.kind === 'row' && line.item === item
      && items(line.cells).some(cell => cell.column === column && !text(cell.text)));
    if (index >= 0) startLineEdit(index, '', { kind: 'cell', item, column });
  } else if (action === 'add-row') {
    // D796 (1): Add a row - its box drawn in the button's place, the focus on its first text box (PG2-12)
    const section = tableSections(review).find(each => each.key === data.section);
    if (!section) return;
    page.editing = { line: -1, value: '', target: { kind: 'row', section: section.key }, cells: {} };
    showNote(page.dictation);
    $('#rowCell0')?.focus?.();
  } else if (action === 'save-row') {
    const target = page.editing?.target;
    const section = target?.kind === 'row' ? tableSections(review).find(each => each.key === target.section) : null;
    if (!section) return;
    const cells = items(section.columns).map((column, at) => ({ column: text(column.key), text: String($(`#rowCell${at}`)?.value ?? '') }))
      .filter(cell => cell.text.trim());
    if (!cells.length) showError('noteError', ROW_EMPTY_TEXT);
    else noteAct({ op: 'add_row', section: section.key, cells }, { fromBox: true });
  } else if (action === 'delete-row') {
    if (rowItemAsks(review, data.item)) showError('noteError', ROW_ITEM_HELD_TEXT);  // D818 (E): its item answers first
    else if (!rowCellsHeld(review, data.item) && noteLines(review).some(line => line.kind === 'row' && line.item === data.item)) {
      noteAct({ op: 'delete_item', item: data.item });
    }
  } else if (action === 'edit-typed') {
    const index = lineIndexOf(review, line => text(line.field) && line.field === data.field);
    if (index >= 0) startLineEdit(index, text(noteLines(review)[index].value) || '', { kind: 'typed', field: data.field });
  } else if (action === 'save-line') {
    const box = $('#lineEdit');
    const target = page.editing?.target;
    if (!box || !target) return;
    if (target.kind === 'sentence') noteAct({ op: 'edit', sentence: target.sentence, text: box.value }, { fromBox: true });
    else if (target.kind === 'cell') noteAct({ op: 'type_cell', item: target.item, column: target.column, text: box.value }, { fromBox: true });
    else if (target.kind === 'typed') noteAct({ op: 'field', field: target.field, value: box.value }, { fromBox: true });
    else if (target.kind === 'item') {
      const op = itemAct(items(review?.items).find(entry => entry.id === target.item), target.choice, box.value);
      if (op) noteAct(op, { fromBox: true });
    } else if (target.kind === 'fact') {
      const op = factAct(items(review?.facts).find(entry => entry.id === target.id), target.choice, box.value);
      if (op) noteAct(op, { fromBox: true });
    }
  } else if (action === 'cancel-line') {
    page.editing = null;
    showNote(page.dictation);
  } else if (action === 'answer') answerItem(data.item, data.choice, data.text === '1');
  else if (action === 'write-again') writeAgain(data.template);
  else if (action === 'choose-type') chooseType(data.template);
  else if (action === 'other-types') {
    page.more = page.dictationId;
    draw(chooseView(page.dictation));
  } else if (action === 'change-type' || action === 'cancel-change') {
    page.more = action === 'change-type' ? review?.draft : null;
    showNote(page.dictation);
  }
  else if (action === 'try-again') writeAgain(noteTemplateId(page.dictation));
  else if (action === 'sign') signNote();
  else if (action === 'sign-go') signGo();
  else if (action === 'sign-cancel') {
    page.signing = null;
    $('#signDialog')?.close();
  }
  else if (action === 'stay-signed-in') {
    sendActivity();
    hideIdleWarning();
  } else if (action === 'idle-close') {
    idle.capClosed = idle.capEnd;
    hideIdleWarning();
  } else if (action === 'reload') globalThis.location?.reload();
}

function onChange(event) {
  const target = event.target;
  if (!target) return;
  if ((target.id === 'template' || target.id === 'attest') && (page.form?.starting || page.form?.dictationId)) return;
  if (target.id === 'template') {
    page.chosen = String(target.value || '');
    const holder = $('#cues');
    if (holder) holder.innerHTML = cuesView(chosenTemplate());
    const lines = $('#dictateLines');
    if (lines) lines.innerHTML = dictateLinesView(page.shell, chosenTemplate(), page.chosen === AUTO);
  }
  if (target.id === 'template' || target.id === 'attest') {
    const recorder = page.recorder;
    if (recorder && !recorder.dictationId && !page.dictation && !startable()) {
      recorder.end('unready');  // nothing started: the microphone is released and nothing was kept
      page.recorder = null;
      setTalk(false);
      return;
    }
    maybeArm();
  }
}

function onInput(event) {
  if (event.target?.id === 'fixText') redrawWords();
}

// Hold Space (or a foot switch that sends it) to talk, once the microphone is armed: anywhere on the Dictate screen
// but a text box, and never as a click on another button (Finish, Discard).
function onKeyDown(event) {
  if (!isSpace(event) || page.screen !== 'dictate' || !page.recorder?.armed || spaceIsOwn(event.target)) return;
  event.preventDefault?.();
  if (!event.repeat) talkDown();
}

// Letting go of Space always ends a held take, whatever screen an act's answer drew meanwhile (PAGE-3).
function onKeyUp(event) {
  if (!isSpace(event)) return;
  // D640R-2 (D644): a Space released anywhere - a box included - ends a press A5-1's window deferred (MERGE-LENS-3)
  env.clearTimeout(page.heldPress);
  page.heldPress = 0;
  const held = [page.recorder, ...page.pauses].some(recorder => recorder && recorder.held);
  // nothing held: Space is the talk key's only where its press was (an armed microphone, not a box's or dialog's own)
  if (!held && (page.screen !== 'dictate' || !page.recorder?.armed || spaceIsOwn(event.target))) return;
  event.preventDefault?.();
  talkUp();
}

// FAIL-2: leaving the page while it still holds audio the server has not stored asks first (the browser's own dialog).
function onBeforeUnload(event) {
  if (!unsentAudio()) return undefined;
  event.preventDefault?.();
  if (event) event.returnValue = true;  // Chrome and Edge before 119 ask only for a truthy returnValue
  return '';
}

function onVisibility() {
  const doc = env.document();
  if (doc?.hidden) {
    talkUp();
    pauseRecording('hidden');
    page.player?.stop();
  } else {
    sayPauses(page.form);
    maybeArm();
  }
}

// Every listener the page needs, on the document and the window.
function wire(doc) {
  doc.addEventListener('click', onClick);
  // the attack's S3 (repair 4): a box closed by Escape - the dialog's own close - is no longer asked: its Discard or Sign
  // is gone, and it holds back no press of his later
  doc.querySelector?.('#discardDialog')?.addEventListener?.('close', () => { page.discarding = null; });
  doc.querySelector?.('#signDialog')?.addEventListener?.('close', () => { page.signing = null; });
  doc.addEventListener('change', onChange);
  doc.addEventListener('input', onInput);
  doc.addEventListener('keydown', onKeyDown);
  doc.addEventListener('keyup', onKeyUp);
  doc.addEventListener('visibilitychange', onVisibility);
  doc.addEventListener('pointerdown', event => { if (event.target?.id === 'talk') { event.target.setPointerCapture?.(event.pointerId); talkDown(); } });
  // a release anywhere ends a held take: the talk button may have been redrawn away under the pointer (PAGE-3)
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) doc.addEventListener(type, () => talkUp());
  env.listen('blur', talkUp);
  env.listen('beforeunload', onBeforeUnload);
  env.listen('pagehide', () => endAll('pagehide'));
  // a page restored from the back-forward cache was wiped when it was left: it reads the server again
  env.listen('pageshow', event => { if (event?.persisted && !idle.gone) route(); });
  env.listen('hashchange', route);
}

function boot() {
  const doc = env.document();
  if (!doc) return;
  startTheme(doc);
  page.shell = readShell(doc.body?.dataset);
  page.printName = page.shell.printName;
  wire(doc);
  startIdleWatch(doc.body?.dataset);
  route();
}

if (typeof module === 'object' && module.exports) {
  module.exports = {
    CLIENT_HEADER, CLIENT_VERSION, POLL_HEADER, ACTIVITY_URL, ACTIVITY_EVERY_MS, ACTIVITY_INPUTS, SESSION_CHANNEL,
    OUTPUT_RATE, SAMPLES_PER_MS, SEGMENT_SAMPLES, CAP_BYTES, CAP_SAMPLES, MAX_SEGMENTS, EDGE_MS, PRESS_TEXT, BROWSER_TEXT,
    SYNTHETIC_TEXT, REFUSAL_TEXT, CAP_TEXT, env, idle, page, escapeHtml, textDigest, pageSession, armFromPage, shareSession,
    receiveSession, openSessionChannel, adoptDeadline, applySessionAnswer, sendActivity, checkSession, noteInput, holdPings,
    scheduleIdle, showIdleWarning, hideIdleWarning, leaveSignedOut, sessionEnded, signOutIdle, goToLogin, goToAccount,
    startIdleWatch, idleStep, api, apiBytes, call, ApiError, errorText, readCookie, captureFlags, storedTakes, edgeCounts,
    offsetsOf, Segmenter, segmentHeaders, sendSegment, appliedSettings, Recorder, Player, hearRange, wordKey, alignWords,
    timedWords, wordsChanged, listView, dictateView, dictateLines, dictateLinesView, cuesView, signerView, statusView, wordsView, noteView,
    noteLines, shownText, holders, openCount, entryView, entryChoices, notInNoteView, itemView, fitView, signBoxText, noteCoded,
    reviewEntries, reviewFit, itemAct, noteTemplateId, entryPlay, lineSentence, noteAct, decide, answerItem,
    refusalView, signedView, messageView, readShell, endAll, pauseRecording, dictationGone, studioGone, route, showList,
    openDictation, showDictate, maybeArm, ensureStarted, talkDown, talkUp, finishDictation, sendFinish, discardDictation,
    confirmWords, signGo, signNote, writeAgain, onClick, onChange, onKeyDown, onKeyUp, onVisibility, onSignOut, wire, boot, MICROPHONE,
    saveName, canArm, clearTyped, CANNOT_RECORD_TEXT,
    durationText, TYPED_FIELDS, THEME_COOKIE, startTheme, storedOf, resumeOf, machineWords, showWords, dictationTitle,
    TYPED_CHARS, ERROR_BOXES,
    // the review repair (laneINT2/REVIEW-REPAIR-1.md)
    FULL_TEXT, UNSENT_TEXT, SENT_AGAIN_TEXT, DISCARD_TEXT, EDIT_OPEN_TEXT, NOT_DRAWN_TEXT, CODING_WAITS_TEXT,
    TRANSCRIPTION_FAILURES, NOTE_FAILURES, newForm, quietRecorder, unsentAudio, onBeforeUnload, askDiscard, discardGo,
    somethingToDiscard, discardLate, adoptId, drawnNote, signReady, transcribeAgain, factsView, factAct, writeAgainButtons,
    playEntry, pauseInFlight, showNote,
    // repair 2 (laneINT2/REVIEW-REPAIR-2.md)
    NOT_KEPT_TEXT, liveRecorders, startRefused, spaceIsOwn, dialogOpen, playOn, startLineEdit, LEFT_NOT_KEPT_TEXT, tellLoss,
    sayPauses, refusalOf,
    // repair 3 (laneINT2/REVIEW-REPAIR-3.md; D609)
    CHECKING_TEXT, CHECK_NOTE_TEXT, CHOSEN_TEXT, lineCheckOf, checkLines, SIGNING_TEXT, DISCARD_LOST_TEXT, signingNote,
    finishingOf, openBox, closeActs, SIGN_COVERED_TEXT, DISCARD_COVERED_TEXT, justClosed, ownType,
    // lane B's B1, step T8 (BUILD-PLAN 3.7): a table section's rows drawn as one table, and read back from it
    rowText, drawnLines, tableView, noteLinesView, cellPlace, lineSentences, rowHeld,
    // release 4.5 (the lead's D958): a cell's bold run drawn, read back and signed
    cellRun, cellWords, drawnRuns, signedText, STRONG_TAIL,
    // lane B's B2, step A7 (BUILD-PLAN 2.2, 4.4): Auto on the page
    AUTO, STATE_LABELS, typeChosen, typeView, chooseView, chooseType,
    // lane B's B6c (the lead's D833 (B)): the dictation beside each table, its rows' words marked; the Sign box's sentence
    TABLE_DICTATION_TEXT, TABLES_CHECKED_TEXT, tableDictationView, noteTables,
    // D796 (1): Add a row
    ROW_EMPTY_TEXT, tableSections, addRowView,
    // B4: a correction's first version, the row an entry sits in (D805 (d)), the note's acts busy while one is out
    FIRST_VERSION_TEXT, noteBusy,
    // D859 (N3) (lane B's B6g): a used entry's card says its words print now and what its Leave it out does
    USED_ENTRY_TEXT,
    // D811 (2): the row item - its part beside the row it prints; an entry it answers
    IN_ITEM_TEXT, PART_ROW_TEXT, partView,
    // D818 (lane B's B6): a read not made said where he signs; the row's other Deletes held while its item asks words
    BEFORE_ITEM_TEXT, ROW_ITEM_HELD_TEXT, rowItemAsks, rowCellsHeld, beforeSignView,
  };
}
if (typeof document !== 'undefined' && !(typeof module === 'object' && module.exports)) boot();
