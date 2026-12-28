'use strict';
// QuillMD Dictation Studio's page: a doctor dictates and confirms the words, AI agents write the document, check it
// against the words and correct it, and the doctor reads it, changes what is wrong and signs it.
//
// This script holds no medical rule and no opinion about a document. It draws what the server answers and sends what the
// doctor does; after every act the document is read from the server again and drawn as it now stands.
//
// Push to talk records through an AudioWorklet (dictation-worklet.js: a pre-roll ring, a post-roll, 16 kHz mono 16-bit
// samples, offsets that are the dictation's); this script cuts the takes into 15-second segments, sends each with its
// offsets, and sends a failed one again with the same index and key. A dictation's microphone is armed only on the Dictate
// screen and released, every track stopped and the audio context closed, at Finish, Discard, the cap, on leaving the
// screen, on a hidden tab, at the idle warning and at every end of the wipe list (the sign-out, the idle end, a 401, a
// forced password change, another tab's sign-out, a 404 of the dictation, pagehide); every audio buffer it held is
// overwritten with zeros then. A visit's is armed on the visit's own screen, by Start and Resume, and neither a hidden tab
// nor an idle hand ends its recording ("A visit: recording it"); its buffers are zeroed at the same ends, but that what
// is not sent yet when the sign-in ends waits for the same doctor's next one (keepVisits). Audio and typed
// text live in page memory only: nothing is written to Web Storage, IndexedDB or the Cache API, but
// for the session channel's own fallback message, which holds a deadline or a sign-out and the session's tag. The stored
// recording is played by the Web Audio API (fetched in parts, joined, decoded: no media element, so the site's policy
// needs no media source; of a visit only the parts a line was said in).
// Every time and date shown is the server's text. The page's idle timer speaks exactly the
// doctors' protocol (app.js): the channel, the message types, the tag, the fallback. Server text is escaped wherever it is
// drawn; nothing builds code from a string.

const CLIENT_HEADER = 'X-CPT-Studio-Client';
const CLIENT_VERSION = 'customer-2026-12-31';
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
const PASSKEYS_URL = '/api/dictation-passkeys';
const PASSKEYS_PATH = '#passkeys';
const PRACTICE_URL = '/api/dictation-practice-details';
const PRACTICE_PATH = '#practice';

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
const SYNTHETIC_TEXT = 'This dictation is synthetic. It contains no real patient information.';
// the type picker's first choice on the Dictate screen; never a type's id (each of those holds a dot)
const AUTO = 'auto';
const AUTO_TITLE = 'Automatic (heard from what you say)';
const PICK_TITLE = 'Choose the kind of document';
const CAP_TEXT = 'Recording stopped at 15:00, the most one dictation can hold. Finish it; the rest is a new dictation.';
// PAGE-6 (the review repair): the pieces run out before 15:00 when pauses each sealed a short one (lane A takes 60)
const FULL_TEXT = 'Recording stopped: this dictation holds the most pieces one dictation can. Finish it; the rest is a new dictation.';
// FAIL-2: a segment that cannot be sent stops the recording, so no more than what waits here can ever be lost
const UNSENT_TEXT = 'The recording is not reaching the server. Recording stopped; what you said is kept on this page and sent when the connection is back. Do not leave or reload this page.';
const SENT_AGAIN_TEXT = 'The recording reached the server. You can go on.';
// FAIL2-R2-1, PG2-5: a start the server refused for good (never a passing failure, which is sent again) keeps nothing
const NOT_KEPT_TEXT = 'What you recorded was not kept.';
const ADDENDUM_LINE = 'Say what is added or corrected. For a correction, say which part of the document it is in, '
  + 'what stands there and what is right.';
const FIRST_GONE_TEXT = 'The signed document is no longer in CPT Studio, so nothing can be added to it.';
const LEFT_NOT_KEPT_TEXT = 'What you recorded for the dictation you left was not kept.';  // DR2AP-3: said elsewhere
// R3PG-1: a Discard the server refused, after what was recorded and not yet stored had been let go with it
const DISCARD_LOST_TEXT = 'What you recorded since it last reached the server was not kept.';
const LEFT_LOST_TEXT = 'What you recorded for the dictation you left since it last reached the server was not kept.';  // said elsewhere
// PAGE-8: every Discard asks first; a discard deletes at once and for good
const DISCARD_TEXT = 'Discard this dictation? Its recording, its words and its document are deleted at once and cannot be brought back.';
// what the idle warning cancelled as it opened (nothing ever covers an open box that acts)
const SIGN_COVERED_TEXT = 'The sign-out warning cancelled your Sign, so nothing was signed. Press Sign again.';
const DISCARD_COVERED_TEXT = 'The sign-out warning cancelled your Discard, so nothing was discarded. Press Discard again.';
// a click this soon after the warning closed - a double click's second press, or one aimed at the warning as it closed by
// itself - acts on nothing it now lands on (onClick)
const CLICK_THROUGH_MS = 700;
// a microphone lost this soon after it was given is not asked for again by itself: the doctor presses for it
const MIC_BRIEF_MS = 3000;
const SOUND_WAIT_MS = 10000;  // a microphone given that gives no sound: said after this long
const SILENT_MS = 3000;  // zeros alone, or nothing at all, for this long in a held take: a room is never that quiet
const CANNOT_RECORD_TEXT = 'This browser cannot record here. Use a current Chrome, Edge, Firefox or Safari.';
const NOT_LOADED_TEXT = 'A part of this page could not be loaded. Check the connection and try again.';
const MIC_REFUSED_TEXT = 'The microphone could not be used. Allow it for this site in the browser, then try again.';
const MIC_LOST_TEXT = 'The microphone stopped: unplugged, muted or taken by a call.';
const AWAY_TEXT = 'The recording stopped when something else came in front of this page.';
// behind either, of a take it ended in mid-sentence
const CUT_TEXT = 'What you said before that is kept. Say your last sentence again when the button is on.';
// in place of both, of a take that ended while nothing was heard: a headset's silence, or a microphone that failed
const UNHEARD_TEXT = 'No sound came from your microphone at the end of that recording. If you were speaking then, check it and say that part again.';
const MIC_MUTED_TEXT = 'Your microphone is muted. Turn it on, then press again.';
const MIC_SILENT_TEXT = 'No sound comes from your microphone. Check it and the sound settings, then try again.';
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
const AGAIN_PAUSED_TEXT = 'It cannot be checked again now: the dictation service does not respond. Open this document again in a few minutes.';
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
  settled: ['Transcription was interrupted. That has been looked at since. Try again.', true],  // an `unknown` one, once it was
  failed: ['Transcription did not finish. Try again.', true],
  unavailable: ['Transcription is not available right now. Try again later.', true],
  storage: ['The recording could not be read back. Try again. If it fails again, record it again.', true],
  too_long: ['This dictation is longer than 15 minutes. Record the rest as a new dictation.', false],
};
// The same for a visit recorded whole: nobody can record it again, and its words are not the doctor's alone. The server's
// own (VISIT_TRANSCRIPTION_TEXT), and `settled` as above.
const VISIT_TRANSCRIPTION_FAILURES = {
  ceiling: ['This visit has reached its limit, so nothing more can be done with it. Dictate the note in a new dictation.', false],
  hold: ['Transcription is paused on this installation. Try again later.', true],
  busy: ['Transcription is busy. Try again in a few minutes.', true],
  document: ['The recording could not be written down. Try again. If it fails again, dictate the note in a new dictation.', true],
  unreadable: ['What was written down could not be read. Try again. If it fails again, dictate the note in a new dictation.', true],
  unknown: ['Writing down what was said was interrupted, and whether it finished is not known. Try again.', true],
  reconcile: ['Writing down what was said was interrupted, and whether it finished is not known. Try again.', true],
  settled: ['Writing down what was said was interrupted, and whether it finished is not known. Try again.', true],
  failed: ['Writing down what was said did not finish. Try again.', true],
  unavailable: ['Transcription is not available right now. Try again later.', true],
  storage: ['The recording could not be read back. Try again. If it fails again, dictate the note in a new dictation.', true],
  too_long: ['The recording could not be written down in one piece. Try again.', true],
  nothing: ['Nothing was heard on this recording. Dictate the note in a new dictation.', false],
};
// What a doctor reads of a document that could not be written, by the server's `failure_kind`, and whether Try again is
// offered: never while someone must look at what was sent first, nor once its limit is reached. No sentence speaks of
// Discard: its button stands beside, but not while the practice must keep all its records.
const NOTE_FAILURES = {
  unavailable: ['Writing the document is not available right now. Try again later.', true],
  hold: ['Writing documents is paused on this installation. Try again later.', true],
  ceiling: ['This dictation has reached its limit, so nothing more can be written from it.', false],
  busy: ['Writing the document is busy. Try again in a few minutes.', true],
  unreadable: ['The document that came back could not be read. Try again.', true],
  declined: ['The document was not written from these words. Try again.', true],
  too_long: ['The document could not be finished because it became too long. Try again.', true],
  unknown: ['Writing the document was interrupted, and whether it finished is not known. It can be tried again once it has been checked.', false],
  reconcile: ['Writing the document was interrupted, and whether it finished is not known. It can be tried again once it has been checked.', false],
  settled: ['Writing the document was interrupted. That has been looked at since. Try again.', true],  // an `unknown` one, once it was
  failed: ['The document could not be written from this dictation. Try again.', true],
};
// Why the document was not checked or not changed, where the doctor can use the reason. The limit is judged for each step
// by itself: only the last one that reached it is spoken of, and only that one is not offered again.
const STOPPED = {
  busy: 'The service was busy.',
  hold: 'This is paused on this installation.',
  unavailable: 'This is not available right now.',
};
const LIMIT_REACHED = {
  write_note: 'This dictation has reached its limit, so it cannot be written again for you. You can write it yourself.',
  check_note: 'This dictation has reached its limit, so it cannot be checked for you.',
  fix_note: 'This dictation has reached its limit, so changes can no longer be made for you. You can change the document yourself.',
};
// --- a visit recorded whole: how its recording is watched over, and what is said of it while it is made ---
const VISIT_PATH = '#visit';
const VISIT_CHANNEL = 'cpt-dictation-visit';  // the tabs of this browser: a visit lives in one, and two never record at once
const GIVE_UP_MS = 60000;  // a request without an answer for this long counts as no connection
const HOLE_MS = 1000;  // so much of the sound missing, at once or little by little, is a break that is said and kept
const QUIET_MS = 5000;  // nothing for this long, from the microphone while it records or from the server at a press: it is gone
const LOSS_MS = 60000;  // a loss this long, or zeros alone for as long, only the doctor's Resume ends
const ASK_AGAIN_MS = 5000;  // until then the lost microphone is asked for again this often
const ALARM_MS = 300000;  // a stop nobody chose is told by three tones for this long
const ALARM_EVERY_MS = 20000;  // ... this often; after that, as a pause the doctor chose from its beginning,
const REMIND_EVERY_MS = 180000;  // ... by a soft one
const ANSWER_MS = 120000;  // how long "Still in the visit?" waits for a press or a voice
const LEVELS = 300;  // the seconds whose loudness is kept: five minutes
const VOICE_DB = 10;  // the loudest and the quietest of them less than this apart: nobody spoke
const MOST_WAITING = 240;  // the pieces this page holds unsent at most: an hour of sound, 115 MB
const LAST_MINUTES = 10;  // the end of the recording's length, and of the sign-in, is said this long before it
const TONES_MS = 1000;  // three tones have sounded after this long
const KEPT_MS = 12 * 3600000;  // sound that waits here for a new sign-in waits this long at most
// no press on this page brings these ends
const UNASKED_ENDS = ['signed-out', 'session-ended', 'kept too long', 'password-change', 'dictation-gone', 'studio-off'];
const VISIT_TITLE = 'Record a visit';
const VISIT_AUTO_TITLE = 'Automatic (heard from what is said)';
const VISIT_SIGNS = { opening: 'Not recording yet', recording: 'Recording', lost: 'NOT RECORDING', refused: 'NOT RECORDING',
  paused: 'Paused - not recording', full: 'The recording is full', elsewhere: 'This visit is open in another tab',
  discarding: 'This visit is being discarded.' };
const NOT_STARTED_TEXT = 'Nothing is recorded.';  // before the reason
const START_SLOW_TEXT = 'Nothing is recorded yet. The browser may be asking for the microphone, or the connection is slow.';
const SIGN_IN_FIRST_TEXT = 'Sign in again first.';  // over the link that does it (sayBox)
const NOT_DELETED_TEXT = 'This visit is not deleted yet: the server could not be reached. '
  + 'It is tried again by itself. Keep this page open.';
const NAME_FIRST_TEXT = 'Save your name as it prints on your notes first.';
const AGREE_FIRST_TEXT = 'Confirm that everyone in the room knows about the recording and said yes.';  // the server's own
const NOT_OPEN_TEXT = 'Recording a visit is not open yet. Dictate the note instead.';  // the server's own
const PAUSE_WHEN_TEXT = 'Leaving the room, or something private? Press Pause. A visitor comes in? Pause and ask them too.';
const PHONE_TEXT = 'On a phone keep the screen on and this page in front.';
const SAY_REST_TEXT = 'What nobody said aloud is not in the note. When the patient has left, press Resume and say what you found and what you plan.';
const RESUME_WHEN_TEXT = 'Resume only when everyone who can be heard has said yes.';
const NOT_WANTED_TEXT = 'Somebody does not want it? Press Discard: all of it is deleted.';
const NOT_WANTED_HELD_TEXT = 'Somebody does not want it? Your practice must keep all its records for now, so this cannot be deleted. '
  + 'Do not press Finish: then it is sent to nobody.';
const VISIT_DISCARD_TEXT = 'Discard this visit? Its recording, the conversation and its note are deleted here at once and cannot be brought back.';
const STILL_TEXT = 'Still in the visit?';
const NOBODY_TEXT = 'Nobody answered “Still in the visit?”, so the recording was paused.';
const COMES_BACK_TEXT = 'It goes on by itself if the same microphone is back within a minute.';
const SIGN_IN_OVER_TEXT = 'Your sign-in had ended, so the recording was paused.';
const OTHER_TAB_TEXT = 'Another tab began to record, so this visit was paused.';
const ELSEWHERE_TEXT = 'It is still being recorded there, or sent from there. Go back to that tab.';
const RELOAD = /Reload th(?:e|is) page[^.]*\./;  // as the server's sentences and this page's ask for it
const NO_RELOAD_TEXT = 'Do not reload this page yet: a visit is still being sent from it.';
// What the server refuses of a visit because it went on without this page, by its own sentence, and what is said of it
// here: no new try helps, and a Discard would delete what was recorded there.
const WENT_ON = new Map([
  ['Another piece of the recording was already stored under this number or key. Reload the page.',
    'This visit went on from another device, so what this page still holds cannot be added to it.'],
  ['This dictation is finished. Nothing more can be added to it.', 'This visit is finished. Nothing more can be added to it.'],
]);
const HOUR_WAITS_TEXT = 'This page can hold no more of the recording unsent. Keep it open: all of it is sent once the server '
  + 'can be reached. Then press Resume.';
const TRIED_AGAIN_TEXT = 'The server cannot be reached now. It is tried again by itself. If it stays away for '
  + `${DEFAULT_IDLE_SECONDS / 60} minutes, you must sign in again before the rest is sent.`;
const GOES_DARK_TEXT = 'This device does not let the page keep its screen on. Touch it now and then: when it goes dark, '
  + 'the recording may stop.';
const NO_TONES_TEXT = 'This page cannot make a sound here until you press a button on it.';
const LEAVE_RUNNING_TEXT = 'Leaving this screen pauses this visit.';
const LEAVE_SENDING_TEXT = 'Not all of this visit is sent yet. It goes on being sent only while this page stays open.';
const LEAVE_LOST_TEXT = 'A part of this visit could not be sent. It is deleted when you leave this screen.';
const VISIT_LOST_TEXT = 'A part of the visit you left could not be sent, and is lost.';  // said elsewhere
const LIST_AWAY_TEXT = 'Your dictations cannot be shown just now:';  // before the reason
const VISIT_HERE_TEXT = 'A visit is still being sent from this page: keep it open.';
const VISIT_STAYS_TEXT = 'A visit is not deleted yet: keep this page open.';
// --- A visit, once it is finished: its own form of what the page says of a dictation ---
// Why its note was not written, once the conversation is there to write it from; before that VISIT_TRANSCRIPTION_FAILURES.
// The conversation is not the doctor's own text, so nothing offers to make the note of it by hand.
const VISIT_NOTE_FAILURES = {
  ceiling: VISIT_TRANSCRIPTION_FAILURES.ceiling,
  hold: ['Writing notes is paused on this installation. Try again later.', true],
  busy: ['Writing the note is busy. Try again in a few minutes.', true],
  document: ['The note was not written from this visit. Try again, or dictate it in a new dictation.', true],
  declined: ['The note was not written from this visit. Try again, or dictate it in a new dictation.', true],
  unreadable: ['The note that came back could not be read. Try again.', true],
  unknown: ['Writing the note was interrupted, and whether it finished is not known. Try again.', true],
  reconcile: ['Writing the note was interrupted, and whether it finished is not known. Try again.', true],
  settled: ['Writing the note was interrupted, and whether it finished is not known. Try again.', true],
  failed: ['The note could not be written from this visit. Try again.', true],
  unavailable: ['Writing the note is not available right now. Try again later.', true],
  too_long: ['The note could not be finished because it became too long. Try again, or dictate it in a new dictation.', true],
  nothing: ['Nothing was said that belongs in a note. Try again, or dictate the note in a new dictation.', true],
};
const VISIT_LIMIT_REACHED = {
  write_note: 'This visit has reached its limit, so nothing more can be written from it.',
  check_note: 'This visit has reached its limit, so its note cannot be checked for you.',
  fix_note: 'This visit has reached its limit, so changes can no longer be made for you. You can change the note yourself.',
};
const VISIT_STEPS = [['transcribe', 'Writing down what was said'], ['pick_type', 'Working out what kind of document this is'],
  ['write_note', 'Writing the note'], ['check_note', 'Checking it against what was said'], ['fix_note', 'Correcting it']];
const VISIT_CHANGE_STEPS = [['fix_note', 'Making your change'], ['check_note', 'Checking it against what was said']];
// where a visit's row in the list says something else than a dictation's (STATE_LABELS); the first two only this page knows,
// and one of which no sound has arrived (listView) has no Finish; another device may be recording it, with or without a connection
const VISIT_STATE_LABELS = {
  sending: 'Finished. What is left of it is being sent: keep this page open.', discarding: VISIT_SIGNS.discarding,
  recording: 'Not finished: open it and press Finish to have the note written.', transcribing: 'Writing down what was said',
  empty: 'No sound has arrived yet. Open it, unless it is still open on another device.',
  transcribed: 'Needs your action', writing: 'Writing the note',
};
// over a note that stands, where the sentence above would deny it
const VISIT_KEPT_TEXTS = {
  ceiling: `It could not be written again. ${VISIT_LIMIT_REACHED.write_note}`,
  nothing: 'It could not be written again: the AI found nothing in the conversation that belongs in a note.',
  document: 'It could not be written again: the AI did not write it this time.',
  declined: 'It could not be written again: the AI did not write it this time.',
};
const VISIT_IDLE_TEXT = 'You will be signed out after a while without activity.';
const VISIT_OVER_TEXT = 'This visit cannot be written any further. Dictate the note in a new dictation.';
const VISIT_AGAIN_TEXT = 'It is written anew from the conversation. The changes you made to this one are lost.';
const VISIT_DISCARDING_TEXT = VISIT_SIGNS.discarding;
const VISIT_GONE_TEXT = 'This visit was discarded or deleted, so it is no longer here.';
const AI_WROTE_TEXT = 'AI wrote this from the written-out conversation and checked it against that, not against the sound. '
  + 'Words can be misheard or missing: read every line before you sign.';
const CONVERSATION_TEXT = 'A machine wrote this down and told the voices apart. Both can be wrong.';
const CONVERSATION_COMES_TEXT = 'The conversation is being opened…';
const CONVERSATION_FAILED_TEXT = 'The conversation could not be opened.';
const STATE_LABELS = {
  recording: 'Recording, not finished', transcribing: 'Transcribing', transcribed: 'Words ready to check',
  writing: 'Writing the document', review: 'Ready to review', signed: 'Signed', failed: 'Needs your action',
  choosing: 'Choose the kind of document',
};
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
  credentials: () => (globalThis.PublicKeyCredential ? globalThis.navigator?.credentials : undefined),
  clipboard: () => globalThis.navigator?.clipboard,
  listen: (type, handler) => globalThis.addEventListener?.(type, handler),
  wakeLock: () => globalThis.navigator?.wakeLock,
  locks: () => globalThis.navigator?.locks,
  replaceHash: value => globalThis.history.replaceState(null, '', value),
  pushHash: value => globalThis.history.pushState(null, '', value),
  height: () => globalThis.innerHeight,
  scrollBy: (...by) => globalThis.scrollBy(...by),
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

// How long what failed for a passing reason, so many times by now, waits before it is tried again.
const pace = tries => delay(Math.min(30000, 1000 * 2 ** Math.min(tries, 5)));

// --- the idle timer: the doctors' protocol, copied (app.js B5) ---------------------------------------------------------
const idle = {
  deadline: 0, idleEnd: 0, capEnd: 0, warningMs: 120000, lastPing: 0, pinging: null, checking: null, timer: 0, closedAt: null,
  channel: null, gone: false, started: false, session: '', capClosed: 0, held: 0, warned: false,
  kept: false,  // since when, signed out, the sound of a visit waits here for the next sign-in (keepVisits)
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
// another session included) makes this tab ask the server which session it is in, marked a poll, never adopt it. So does
// a page whose visit waits for the next sign-in (keepVisits), and it goes on as soon as there is one.
function receiveSession(message) {
  if (!message || typeof message !== 'object') return;
  if (message.session !== idle.session) {
    checkSession();
    return;
  }
  if (message.type === 'deadline') adoptDeadline(Number(message.deadline), Number(message.warningMs), false, Number(message.cap));
  else if (message.type === 'signed-out') {
    // the sign-in ran out there (`over`; a page of the release before does not say it), and no hand ended it: a visit still
    // at work here asks the server itself
    if (visitBusy() && (message.over || message.reason === 'idle' || env.wall() > idle.deadline - GIVE_UP_MS)) checkSession();
    else leaveSignedOut(message.reason === 'idle' ? 'idle' : 'expired');
  }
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
  // another sign-in: whose it is, is asked for a visit that is at work here or stands on the screen; a page with nothing to
  // lose is loaded anew, and asks nobody to sign in once more
  if (tag && idle.session && tag !== idle.session) {
    if (visitBusy() || page.visit?.dictationId) return goOn(data);
    return leaveSignedOut(unkept() || page.typedOn === page.nav || page.visit?.starting ? 'expired' : '');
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
      applySessionAnswer(await api(ACTIVITY_URL, { method: 'POST', json: {}, giveUp: true }), true);
    } catch (error) {
      if (error?.status !== 401) idle.lastPing = env.wall() - ACTIVITY_EVERY_MS + RETRY_MS;
    } finally {
      idle.pinging = null;
    }
  })();
  return idle.pinging;
}

// Its answer is whether this page's own sign-in stands; a new one is taken over by then, where a visit is still at work here.
function checkSession() {
  if (idle.gone && !idle.kept) return Promise.resolve(false);
  if (idle.checking) return idle.checking;
  idle.checking = (async () => {
    try {
      const data = await api(ACTIVITY_URL, { method: 'POST', json: {}, poll: true, giveUp: true, asks: true });
      const own = data.session === idle.session;
      await (idle.kept ? goOn(data) : applySessionAnswer(data, false));
      return own;
    } catch {
      return false;  // a 401 has already ended the page; offline, the timer stands
    } finally {
      idle.checking = null;
    }
  })();
  return idle.checking;
}

// While the warning is open a scroll is no input of the doctor's: the browser makes one by itself to keep the reading
// place when the warning closes a box and says so above it, and it would keep the session of an empty chair open. So would
// a key that repeats itself, as a Space still held down after its take ended.
function noteInput(event) {
  if (idle.gone || idle.pinging || event?.repeat || (idle.warned && event?.type === 'scroll')) return;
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
    if (!heldTakes().length) return;  // it ended under the hand, at 15:00 or refused: the doctor may be gone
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
  if (idle.kept) {  // until the sign-in is back a ping goes now and then, and nothing else (call)
    idle.timer = env.setTimeout(scheduleIdle, RETRY_MS);
    if (env.wall() - idle.kept >= KEPT_MS) endAll('kept too long');
    if (page.visits.size) checkSession();
    else {  // nobody came back for them, or the page was put away, which wiped them, and is shown again
      idle.kept = false;
      goToLogin();
    }
    return;
  }
  if (idle.gone) return;
  const busy = visitBusy();
  if (busy && env.wall() >= idle.deadline && visitsRest() && keepVisits()) return;
  // a visit that records or is still being sent is no empty chair: looked at again once it no longer does
  const next = busy ? { step: 'wait', in: RETRY_MS } : idleStep(idle.deadline, idle.warningMs, env.wall());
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
  if (copy) copy.textContent = capFirst() ? SESSION_CAP_TEXT : either(page.dictation, IDLE_TEXT, VISIT_IDLE_TEXT);
  const stay = $('#idleStay');
  if (stay) stay.hidden = capFirst();
  const close = $('#idleClose');
  if (close) close.hidden = !capFirst();
  if (dialog.open) return;
  // D627 (R5-SIGN-1): the warning, which opens by itself, covers no open act box - it closes first, its act cancelled
  const cancelled = closeActs();
  openBox(dialog);
  if (cancelled) {
    say(cancelled);
    announce(cancelled);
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
  if (reason) goToLogin(reason);
  // loaded anew, for whoever has signed in; to somebody without Dictation this page does not exist, but the sign-in does
  else api(API, { poll: true, giveUp: true, asks: true }).then(() => goToLogin(''), () => goToLogin());
}

function sessionEnded(reason) {
  if (!idle.gone) shareSession({ type: 'signed-out', reason, over: true });
  idle.gone = true;
  env.clearTimeout(idle.timer);
  if (keepVisits()) return;
  endAll('session-ended');
  goToLogin(reason);
}

function signOutIdle(reason = 'idle') {
  if (idle.gone) return;
  idle.gone = true;
  env.clearTimeout(idle.timer);
  shareSession({ type: 'signed-out', reason, over: true });
  endAll('idle-end');
  page.leaving = true;
  const form = $('#signoutForm');
  if (!form) return;
  form.setAttribute('action', `/logout/?reason=${reason === 'expired' ? 'expired' : 'idle'}`);
  form.submit?.();
}

function goToLogin(reason = 'expired') {
  if (page.leaving) return;
  leaveFor(reason ? `/login/?${new URLSearchParams({ reason, next: PAGE_PATH })}` : PAGE_PATH, 'Sign in');
}

function goToAccount() {
  if (page.leaving || idle.kept || keepVisits()) return;  // the sound of a visit waits for the new password too
  endAll('password-change');
  leaveFor(ACCOUNT_REQUIRED_URL, 'Choose a new password');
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

// What a request of a page throws whose sign-in is over: nothing is drawn of it, and a piece of a visit that waits for the
// next sign-in (keepVisits) is tried again.
const signedOut = giveUp => new ApiError(SIGNED_OUT_TEXT, giveUp && idle.kept ? 0 : 401);

async function call(path, { method = 'GET', json, body, headers: extra = {}, poll = false, giveUp = false, asks = false } = {}) {
  if (path.startsWith(`${API}/`) && !DICTATION_PATH.test(path)) throw new ApiError(UNREADABLE_TEXT, -1);
  const headers = { Accept: 'application/json', [CLIENT_HEADER]: CLIENT_VERSION, ...extra };
  if (poll) headers[POLL_HEADER] = '1';
  if (method !== 'GET') headers['X-CSRFToken'] = csrfValue();
  let payload = body;
  if (json !== undefined) {
    headers['Content-Type'] = 'application/json';
    payload = JSON.stringify(json);
  }
  let response = null;
  let isJson = false;
  let data = null;
  const over = giveUp ? new AbortController() : null;  // an answer that never comes counts as no connection
  if (over) env.setTimeout(() => over.abort(), GIVE_UP_MS);
  try {
    if (!idle.gone || asks) response = await env.fetch(path, { method, headers, body: payload, credentials: 'same-origin', cache: 'no-store',
      ...(over && { signal: over.signal }) });
    isJson = (response?.headers?.get?.('Content-Type') || '').includes('application/json');
    if (isJson) data = await response.json().catch(() => null);
  } catch {
    // no answer came: said below
  }
  const out = response?.status === 401 || (response?.redirected && String(response.url || '').includes('/login'));
  if (out && !idle.gone) sessionEnded(signedOutReason(data));
  // signed out, here or in another window, before it was sent or while it was out
  if (out || (idle.gone && !asks)) throw signedOut(giveUp);
  if (!response) throw new ApiError(OFFLINE_TEXT, 0);
  return { response, isJson, data };
}

// One call to a Dictation route or the session ping: a 401 ends the page (every tab is told), a forced password change
// goes to the account page, an old build is told to reload, the gate's own 404 (Dictation switched off for this
// account) and a 404 of the dictation itself are ends of the wipe list. An act's answer may be empty; a read must be JSON.
async function api(path, options = {}) {
  const { response, isJson, data } = await call(path, options);
  if (response.status === 403 && data?.error === 'password_change_required') {
    goToAccount();
    throw idle.kept ? signedOut(options.giveUp) : new ApiError('Choose a new password to continue.', 403, data);
  }
  if (isClientOutdated(response.status, data)) {
    showUpdateNotice();
    throw new ApiError(OUTDATED_TEXT, 409, data);
  }
  if (response.status === 404 && !options.asks && path.startsWith('/api/dictation')) {
    if (!isJson) {
      // a signed-out browser gets this page too, once another window of it has had the 401: the ping tells the two apart
      if (visitBusy() && !await checkSession()) throw new ApiError(OFFLINE_TEXT, 0);
      studioGone();
      throw new ApiError(OFF_TEXT, 404, data);
    }
    const gone = dictationOf(path);
    // to another person, signed in over this page, a visit still at work here is not known either: the ping tells that too
    if (page.visits.get(gone)?.busy && !await checkSession()) throw new ApiError(OFFLINE_TEXT, 0);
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
  const { response, isJson, data } = await call(path);
  if (!response.ok) {
    if (response.status === 404 && !isJson) studioGone();
    else if (response.status === 404) dictationGone(dictationOf(path));
    throw new ApiError(errorText(response.status, data), response.status, data);
  }
  try {
    return new Uint8Array(await response.arrayBuffer());
  } catch {  // it broke off: a lost connection, whatever the browser calls it
    throw new ApiError(OFFLINE_TEXT);
  }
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
    ...(segment.gap ? { 'X-Dictation-Gap': segment.gap } : {}),  // a visit's alone: what was not recorded before it
  };
}

function sendSegment(dictationId, segment, startKey = '', giveUp = false) {
  // R3AP-6: stored only on lane A's own JSON answer, never on a 2xx this page cannot read (a proxy's HTML 200): that is a
  // passing trouble, and the piece is sent again (the same key and index)
  return api(`${API}/${dictationId}/segments`, { method: 'POST', body: segment.bytes, headers: segmentHeaders(segment, startKey),
    answer: true, giveUp });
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
    this.sending = null;  // the request under way, never the wait before the next try
    this.retries = 0;
    this.failed = null;
    this.wiped = false;
    this.ended = false;
    this.behind = false;  // FAIL-2: a segment could not be sent, or a second one was sealed before the first was stored
    this.lost = '';  // why the microphone is gone, as the doctor is told: the device took it back, or it gave no sound
    this.brief = false;  // ... as soon as it was given (MIC_BRIEF_MS), or before its first sound
    this.cut = false;  // ... while the button was held
    this.heardAt = 0;  // when the held take last had a sound in it
    this.silent = false;  // ... longer ago than SILENT_MS
    this.hushed = false;  // ... and the doctor told so
    this.listening = 0;
    this.capSamples = CAP_SAMPLES;
    this.microphone = MICROPHONE;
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
      stream = await media.getUserMedia({ audio: this.microphone, video: false });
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
      throw new ApiError(NOT_LOADED_TEXT);
    }
    if (this.ended || this.wiped || this.pausing || !this.context) {
      this.releaseMic();
      return false;
    }
    const node = new Node(context, 'dictation-recorder', {
      numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1],
      processorOptions: { prerollSamples: this.prerollSamples, postrollSamples: this.postrollSamples, capSamples: this.capSamples,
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
    // not waited for: a browser with nothing to play sound on never answers it
    if (context.state === 'suspended' && typeof context.resume === 'function') Promise.resolve(context.resume()).catch(() => {});
    // the button opens with the first whole ring of sound (`ready`), never with the microphone alone: a device may take
    // a second to give any, and what is said before it is in no take. So a shorter pre-roll is always a seam
    // (storedTakes)
    this.armed = true;
    this.watch(context);
    this.onChange();
    return true;
  }

  // The microphone gone while this recorder listens is noticed at once, and one that gives no sound soon: nobody
  // dictates into nothing.
  watch(context) {
    const since = env.now();
    const lost = words => {
      if (this.context !== context || this.lost || this.stopped) return;  // its own end is no loss
      this.lost = words;
      this.brief = !this.ready || env.now() - since < MIC_BRIEF_MS;
      this.cut = this.held;
      this.onChange();
    };
    const gone = () => lost(MIC_LOST_TEXT);
    for (const track of this.tracks) for (const type of ['ended', 'mute']) track.addEventListener?.(type, gone);
    context.addEventListener?.('statechange', () => { if (context.state !== 'running') gone(); });
    if (this.tracks.some(track => track.readyState === 'ended')) gone();
    env.setTimeout(() => { if (!this.ready) lost(MIC_SILENT_TEXT); }, SOUND_WAIT_MS);
  }

  // While the button is held: a microphone that gives zeros alone, or nothing at all, is noticed.
  listen() {
    env.clearTimeout(this.listening);
    if (!this.held) return;
    if (!this.silent && env.now() - this.heardAt >= SILENT_MS) {
      this.silent = true;
      this.onChange();
    }
    this.listening = env.setTimeout(() => this.listen(), 500);
  }

  get muted() {
    return this.tracks.some(track => track.muted === true);
  }

  receive(message) {
    const audio = message && message.audio;
    if (this.wiped || !message || typeof message !== 'object') {
      if (audio && typeof audio.fill === 'function') audio.fill(0);
      return;
    }
    if (audio && audio.length) {
      if (audio.some(sample => sample !== 0)) Object.assign(this, { heardAt: env.now(), silent: false });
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

  rest(tries = this.retries) {
    return pace(tries);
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
          await (this.sending = this.send(this.dictationId, segment, this.startKey));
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
            // lost, and said so wherever it is said: the page may have promised to keep it (UNSENT_TEXT)
            this.failed = new ApiError(`${error.message} ${DISCARD_LOST_TEXT}`, error.status, error.data);
            this.failed.why = error.message;
            this.cutNow('refused');
            break;
          }
          // a passing failure is sent again, but the doctor is told at once and the recording stops (FAIL-2)
          this.retries += 1;
          if (!this.behind) {
            this.behind = true;
            this.onChange();
          }
          await this.rest();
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
    Object.assign(this, { held: true, heardAt: env.now(), silent: false, hushed: false });
    this.listen();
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

  // The sound is made and started in the press itself: Safari starts none later.
  open() {
    const Context = env.AudioContext();
    if (!this.context && !this.wiped && this.parts && typeof Context === 'function') this.context = new Context();
    if (this.context && !['running', 'closed'].includes(this.context.state)) this.context.resume?.()?.catch?.(() => {});
  }

  // A load that failed is tried again at the next press.
  load() {
    this.open();
    if (this.loading) return this.loading;
    this.loading = (async () => {
      if (!this.parts) throw new ApiError('The recording cannot be played.');
      if (!this.context) throw new ApiError(CANNOT_RECORD_TEXT);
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
        const copy = joined.buffer.slice(0);
        joined.fill(0);
        this.buffer = await this.context.decodeAudioData(copy);
        if (this.wiped) this.wipe();
        return this.buffer;
      } finally {
        for (const piece of pieces) piece.fill(0);
      }
    })();
    this.loading.catch(() => { this.loading = null; });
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
// The kinds of document the library holds, one group a specialty, in the server's order (his practice's own first).
function typesOf(shell) {
  return items(shell?.library).flatMap(group => items(group.types));
}

function typeOf(shell, id) {
  return typesOf(shell).find(type => type.id === id) || null;
}

// The one list of kinds every screen picks from: Automatic first where it is offered, else a first line that chooses
// nothing until the doctor does. `auto` may be Automatic's own words, as a visit's are. `also` is a kind the library
// does not hold (a document no kind fits), kept choosable.
function typeSelect(shell, id, { chosen = '', auto = false, also = null } = {}) {
  const option = (value, words) => `<option value="${escapeHtml(value)}"${value === chosen ? ' selected' : ''}>${escapeHtml(words)}</option>`;
  return `<div class="field"><label for="${id}">Kind of document</label><select id="${id}">`
    + (auto ? option(AUTO, auto === true ? AUTO_TITLE : auto) : option('', PICK_TITLE))
    + (also?.id && !typeOf(shell, also.id) ? option(also.id, text(also.name)) : '')
    + items(shell?.library).map(group => `<optgroup label="${escapeHtml(text(group.name))}">`
      + items(group.types).map(type => option(type.id, text(type.name))).join('') + '</optgroup>').join('')
    + '</select></div>';
}

// Lane A's times of a dictation (types.times: `started`, `signed`, `deletion`), each the server's print-zone text.
function timesOf(row) {
  return row?.times && typeof row.times === 'object' ? row.times : {};
}

// A dictation's name on every screen: the kind of document it is, '' until that is known.
function dictationTitle(row) {
  return text(row?.template?.name) || either(row, 'Dictation', 'Visit');
}

// The header's fields as every screen draws them.
const NOT_GIVEN = '<span class="empty">Not given</span>';
const labelOf = ({ name, label }) => text(label) + (name === 'insurance' ? ' (not printed)' : '');
const shownOf = ({ name, value, shown }) =>
  text(name === 'insurance' ? INSURANCE_CHOICES.find(([key]) => key === value)?.[1] : shown);
const fieldRow = (label, body) => `<div><dt>${escapeHtml(label)}</dt><dd>${body}</dd></div>`;

// An addendum's page shows the signed document it adds to (types.document; null on any other's); each leads to the other.
const firstOf = detail => (detail?.document && detail.document.id !== detail.id ? detail.document : null);
const firstWords = ({ title, reference, signed }) => `This is an addendum to ${text(title)} (${text(reference)}), `
  + `signed ${text(signed)}. That document itself does not change.`;
const leadTo = (id, words, row = '') => button('open', words, { look: 'link', data: { id, row } });  // `row`: the one it stands in
// The addenda to the signed document `first` its doctor has begun and not signed: said where one more is begun.
const begunLines = first => items(first?.begun).map(({ id, begun }) =>
  `<p>You began an addendum on ${escapeHtml(text(begun))}. ${leadTo(id, 'Open it')}</p>`).join('');

// The doctor's own list as lane A sends it (types.list_row): each row's title, `times.started` and `times.deletion`.
function listView(data) {
  const rows = items(data?.dictations).filter(row => typeof row.id === 'string' && UUID.test(row.id));
  const open = rows.filter(row => row.state !== 'signed').sort((a, b) => unfinished(b) - unfinished(a));
  const signed = rows.filter(row => row.state === 'signed');
  const links = ({ id, adds_to: first, addenda }) =>
    (first ? leadTo(first.id, `Adds to ${text(first.name)}, signed ${text(first.signed)}`, id) : '')
    + items(addenda).map(one => leadTo(one.id, `An addendum was signed on ${text(one.signed)}`, id)).join('');
  // Finish or Discard was pressed on this page, and the server does not know yet
  const standsAt = ({ id, state, visit }, here = page.visits.get(id)) => (state !== 'recording' ? state
    : ATTENDED.has(here?.state) ? here.state : visit?.ms > 0 || here?.offset > 0 ? state : 'empty');
  const row = item => `<li><button type="button" class="row" data-action="open" data-id="${escapeHtml(item.id)}" data-row=""${either(item, '', ' data-as="visit"')}>`
    + `<span class="row-title">${escapeHtml(dictationTitle(item))}${rowName(item)}</span><span class="row-time">${escapeHtml(text(timesOf(item).started))}${rowLength(item)}</span>`
    + `<span class="row-state">${escapeHtml((isVisit(item) && VISIT_STATE_LABELS[standsAt(item)]) || STATE_LABELS[item.state] || 'Open')}</span>`
    + (text(timesOf(item).deletion) ? `<span class="row-note">${escapeHtml(timesOf(item).deletion)}</span>` : '')
    + `</button>${links(item)}</li>`;
  const group = (title, entries, empty) => `<h2>${title}</h2>`
    + (entries.length ? `<ul class="rows">${entries.map(row).join('')}</ul>` : `<p class="empty">${empty}</p>`);
  return '<section class="screen" aria-labelledby="listTitle"><div class="screen-head"><h1 id="listTitle" tabindex="-1">Your dictations</h1>'
    + `<div>${button('passkeys', 'Your passkeys', { look: 'link' })} `
    + `${button('practice', 'Practice details', { look: 'link' })} `
    + (page.shell?.visit?.open ? `${button('visit', VISIT_TITLE)} ` : '')
    + button('new', 'New dictation', { look: 'button primary' }) + '</div></div>'
    + '<p class="form-error" id="listError" role="alert" hidden></p>'
    + group('To finish', open, 'Nothing to finish.') + group('Signed', signed, 'No signed documents yet.') + '</section>';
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

// What such a document usually holds and what is often forgotten: a reminder to read while speaking, nothing more.
function cuesView(type) {
  const cue = (title, words) => (words.length ? `<p><strong>${title}</strong> ${escapeHtml(words.join('; '))}.</p>` : '');
  return cue('Such a document usually holds:', strings(type?.sections)) + cue('Often forgotten:', strings(type?.ask));
}

// `first`: the signed document an addendum adds to, whose header it has and whose kind it does not need. The address of
// a new one stays while it is recorded: a page loaded again there says that one is begun.
function dictateView(shell, { resume = null, name = '', editingName = false, chosen = AUTO,
  first = firstOf(resume) } = {}) {
  const head = resume
    ? `<h1 id="dictateTitle" tabindex="-1">${escapeHtml(dictationTitle(resume))}</h1><p class="note">The recording continues where it stopped.</p>`
    : `<h1 id="dictateTitle" tabindex="-1">${first ? 'New addendum' : 'New dictation'}</h1>`;
  const signed = !first ? '' : `<p>${escapeHtml(firstWords(first))}</p><dl class="note-fields">`
    + items(first.fields).map(field => fieldRow(labelOf(field), escapeHtml(shownOf(field)) || NOT_GIVEN)).join('')
    + `</dl>${begunLines(first)}`;
  const lines = first ? [ADDENDUM_LINE] : strings(shell?.lines);
  const typed = first ? '' : '<fieldset class="typed"><legend>Typed, never spoken</legend>'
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
    + typeSelect(shell, 'template', { chosen, auto: true });
  const form = resume ? '' : `<div id="signerHolder">${signerView(name, editingName)}</div>${typed}`
    + lines.map(line => `<p class="dictate-line">${escapeHtml(line)}</p>`).join('')
    + `<label class="check"><input type="checkbox" id="attest"> ${escapeHtml(SYNTHETIC_TEXT)}</label>`;
  return `<section class="screen dictate" aria-labelledby="dictateTitle">${head}${signed}${form}`
    + `<div id="cues" class="cues">${cuesView(typeOf(shell, resume ? text(resume.template?.id) : chosen))}</div>`
    + '<div class="talk-row"><button type="button" id="talk" class="talk" aria-pressed="false" disabled>Hold to talk<span class="keys">, or hold Space</span></button>'
    + '<span id="clock" class="clock" aria-live="off">0:00 of 15:00</span></div>'
    + `<p class="press-line">${escapeHtml(PRESS_TEXT)}</p>`
    + '<p class="form-error" id="dictateError" role="alert" hidden></p>'
    + '<p class="form-error" id="micError" role="alert" hidden></p>'
    + '<button type="button" class="button" data-action="mic" id="micButton" hidden>Try the microphone again</button>'
    + `<div class="actions">${discardOrBack(resume || shell)}`
    + '<button type="button" class="button primary" data-action="finish" id="finishButton" disabled>Finish</button></div></section>';
}

// Each step of the work on the confirmed words, in the order it is done, by the server's name for it.
const STEPS = [['pick_type', 'Working out what kind of document this is'], ['write_note', 'Writing the document'],
  ['check_note', 'Checking it against your words'], ['fix_note', 'Correcting it']];
const CHANGE_STEPS = [['fix_note', 'Making your change'], ['check_note', 'Checking it against your words']];

// {steps: their words, now: the one under way}: of a change the doctor asked for, or of the whole document.
function stepsOf(detail) {
  const kind = text(detail?.processing?.job?.kind);
  const change = !['pick_type', 'write_note'].includes(kind) && Boolean(text(detail?.review?.asked) || detail?.review?.changed);
  const steps = change ? either(detail, CHANGE_STEPS, VISIT_CHANGE_STEPS)
    : either(detail, STEPS, VISIT_STEPS).filter(([kind]) => kind !== 'pick_type' || detail?.choose_mode === 'auto');
  const now = steps.findIndex(([name]) => name === kind);
  const first = steps[0][0] === 'transcribe' && detail.state === 'writing' ? 1 : 0;  // what was said is written down by then
  return { steps: steps.map(([, words]) => words), now: Math.max(first, now) };
}

function stepsView({ steps, now }) {
  return '<ol class="steps">' + steps.map((words, at) => {
    if (at === now) return `<li class="now" aria-current="step"><strong id="statusWords">${escapeHtml(words)}</strong> <span class="tag">Now</span></li>`;
    return `<li>${escapeHtml(words)}${at < now ? ' <span class="tag">Done</span>' : words === 'Correcting it' ? ', if needed' : ''}</li>`;
  }).join('') + '</ol>';
}

// What is being done with the recording or the words, and that it waits when the dictation loop's beat is old (SPEC 3.4,
// DICT-R-9: lane A's `processing.responding` false); a refused Discard is shown here, in its own box (`statusError`).
function statusView(detail, words) {
  return `<section class="screen" aria-labelledby="statusTitle"><h1 id="statusTitle" tabindex="-1">${escapeHtml(dictationTitle(detail))}</h1>`
    + (detail?.state === 'writing' || isVisit(detail) ? stepsView(stepsOf(detail)) : `<p class="progress" id="statusWords" role="status">${escapeHtml(words)}</p>`)
    + (paused(detail) ? `<p class="note" id="statusPaused">${escapeHtml(PAUSED_TEXT)}</p>` : '')
    + `<p class="note">This goes on by itself. You may leave this page, or start the next ${either(detail, 'dictation', 'visit')} meanwhile.</p>`
    + '<p class="form-error" id="statusError" role="alert" hidden></p>'
    + '<div class="actions"><button type="button" class="button" data-action="list">Your dictations</button>'
    + `${discardButton(detail)}</div></section>`;
}

function paused(detail) {
  return detail?.processing?.responding === false;
}

function wordsView(detail, typedText, machine) {
  const words = timedWords(machine, typedText);
  return '<section class="screen review" aria-labelledby="wordsTitle"><div class="screen-head">'
    + `<h1 id="wordsTitle" tabindex="-1">Review: the words</h1><button type="button" class="button" data-action="play-all">Play all</button></div>`
    + `<p class="subtitle">${escapeHtml([dictationTitle(detail), text(timesOf(detail).started)].filter(Boolean).join(' - '))}</p>`
    + '<p class="words" id="words">'
    + words.map((word, i) => `<button type="button" class="word${word.kept ? '' : ' typed'}" data-action="hear" data-i="${i}">${escapeHtml(word.text)}</button>`).join(' ')
    + '</p><div class="field"><label for="fixText">Fix the words by typing. Nothing rewrites your words.</label>'
    + `<textarea id="fixText" rows="10" ${inputAttrs()}>${escapeHtml(typedText)}</textarea></div>`
    + '<p class="form-error" id="wordsError" role="alert" hidden></p>'
    + `<div class="actions">${discardOrBack(detail)}`
    + '<button type="button" class="button primary" data-action="confirm-words">Confirm the words</button></div></section>';
}

// The doctor's passkeys, and the way to set one up: the first with the account's password, each next with one they have.
// Nobody removes one here: whoever holds a lost device could otherwise do so too.
function passkeysView(answer, { done = false, name = 'This computer' } = {}) {
  const mine = items(answer?.passkeys);
  const row = ({ label, added, used }) => `<li class="row signed-row"><span class="row-title">${escapeHtml(label)}</span>`
    + `<span class="row-time">${escapeHtml(added)}</span><span class="row-time">${escapeHtml(used)}</span></li>`;
  const back = page.toSign ? button('open', 'Back to the document', { look: done ? 'button primary' : 'link', data: { id: page.toSign } })
    : button('list', 'Your dictations', { look: 'link' });
  return '<section class="screen" aria-labelledby="passkeysTitle"><div class="screen-head">'
    + `<h1 id="passkeysTitle" tabindex="-1">Your passkeys</h1>${back}</div>`
    + '<p class="form-error" id="passkeysError" role="alert" hidden></p>'
    + (done ? `<div class="notice info"><p>${PASSKEY_DONE_TEXT}</p></div>` : '')
    + `<p>${PASSKEYS_TEXT}</p>` + (mine.length ? `<ul class="rows">${mine.map(row).join('')}</ul>` : '')
    + `<h2>${mine.length ? 'Another device' : 'Set up a passkey'}</h2>`
    + (mine.length ? `<p class="note">${PASSKEY_NEXT_TEXT}</p>`
      : `<div class="field"><label for="passkeyPassword">Your password</label><input id="passkeyPassword" type="password" autocomplete="current-password"></div>`)
    + `<div class="field"><label for="passkeyName">A name for this device</label><input id="passkeyName" type="text" maxlength="${DEVICE_CHARS}" ${inputAttrs()} value="${escapeHtml(name)}"></div>`
    + `<div class="actions">${button('add-passkey', mine.length ? 'Add a passkey' : 'Set up a passkey', { look: done && page.toSign ? 'button' : 'button primary' })}</div>`
    + (mine.length ? `<p class="note">${PASSKEY_LOST_TEXT}</p>` : '') + '</section>';
}

// What prints at the top of a signed document: the practice's name and, under it, what an owner of its account set.
const letterheadView = letterhead => `<p class="letterhead"><strong>${escapeHtml(text(letterhead?.practice))}</strong>`
  + `${strings(letterhead?.lines).map(line => `<br>${escapeHtml(line)}`).join('')}</p>`;

// The practice's details, for whoever dictates there: what prints now, and an owner's boxes to change it, each holding
// what they `typed` in it and have not saved.
function practiceView(answer, typed = {}) {
  const field = ([name, label]) => {
    const attrs = `id="${name}" aria-describedby="${name}Error" ${inputAttrs()}`;
    const now = escapeHtml(typed[name] ?? text(answer[name]));
    return `<div class="field"><label for="${name}">${label}</label>`
      + (name === 'address' ? `<textarea rows="3" ${attrs}>${now}</textarea>`
        : `<input type="text" ${attrs} value="${now}">`)
      + `<p class="form-error" id="${name}Error" role="alert" hidden></p></div>`;
  };
  return '<section class="screen" aria-labelledby="practiceTitle"><div class="screen-head">'
    + '<h1 id="practiceTitle" tabindex="-1">Practice details</h1>'
    + `${button('list', 'Your dictations', { look: 'link' })}</div>`
    + '<p class="form-error" id="practiceError" role="alert" hidden></p>'
    + `<p>${PRACTICE_TEXT}</p><div class="paper" id="prints">${letterheadView(answer.letterhead)}</div>`
    + (answer.may_change ? PRACTICE_BOXES.map(field).join('') + '<div class="actions">'
      + `${button('save-practice', 'Save', { look: 'button primary' })}<span id="done" role="status">`
      + `${Object.keys(typed).length ? UNSAVED_TEXT : ''}</span></div>`
      : `<p>${PRACTICE_OWNER_TEXT}</p>`) + '</section>';
}

// `ways`: what leads on from it, beside the link out of the page, which is out of sight while a visit is still at work here
// (Visit.changed).
function messageView(title, words, ways = button('list', 'Your dictations')) {
  return `<section class="screen" aria-labelledby="messageTitle"><h1 id="messageTitle" tabindex="-1">${escapeHtml(title)}</h1>`
    + `<p>${escapeHtml(noReload(words))}</p><p class="form-error" id="messageError" role="alert" hidden></p>`
    + `<p${ways && ' class="actions"'}>${ways}<a class="button" href="/">Back to CPT Studio</a></p></section>`;
}

// What could not be read is asked for again from its message, and the list is offered beside it. The same message once more
// (of the same document) says that it was tried, for nothing else of it changes. A page that CPT Studio has outgrown reads
// nothing until it is loaded again: its list leads on only to a visit that is still at work here.
function drawUnread(title, error, act, data) {
  const words = () => [...['h1', 'p'].map(at => $(`#main ${at}`)?.textContent), $('#main [data-id]')?.dataset.id].join();
  const before = words();
  const outgrown = isClientOutdated(error.status, error.data);
  draw(messageView(title, error.message, (outgrown ? '' : button(act, 'Try again', { data }))
    + (act === 'list' || (outgrown && !visitBusy()) ? '' : button('list', 'Your dictations'))));
  if (words() === before) say('Tried again just now: still the same.');
}

// --- the document: what the agents wrote, drawn for the doctor to read, change and sign ---------------------------------
const PICK_FIRST_TEXT = 'Choose the kind of document first.';
const AGAIN_TEXT = 'It is written anew from your words. The changes you made to this one are lost.';
const BY_HAND_TEXT = 'You can also write it yourself: the words you confirmed become the document, and you go on from there.';
const WAITS_TEXT = 'CPT Studio is still looking at an earlier step of this dictation, so nothing more can be written for you yet. Go on with it yourself, or come back later.';
const SAVING_TEXT = 'Your last change is still being saved. Wait a moment, then try again.';
const SIGNING_TEXT = 'This document is being signed. Wait for the signature to finish.';
const DISCARDING_TEXT = 'This dictation is being discarded.';
const CONFIRMING_TEXT = 'Your words are still being saved. Wait a moment, then try again.';
const WORDS_LOST_TEXT = 'The words were already confirmed, so what you typed since was not kept.';
const WIDE_TEXT = 'This table is wider than the screen. Move it sideways to read every column.';
const EDIT_OPEN_TEXT = 'Save or cancel the change you are making first.';
const ASK_OPEN_TEXT = 'There is still a change in this box. Send it or empty the box, then sign.';
const ASK_WAITS_TEXT = 'The change you wrote here has not been made, and it cannot be sent now. Empty that box, then sign.';
const ASK_EMPTY_TEXT = 'Write what should change first.';
const CORRECT_TEXT = 'Correct what the check found.';
const DATE_PART_TEXT = 'Type the whole date, or cancel.';
const EDIT_LOST_TEXT = 'The part you were changing is no longer there, so your change was not kept. You had typed:';
// passkeys: the browser asks for one, or makes one, and this page says what came of it
const PASSKEYS_TEXT = 'A passkey is your fingerprint, your face or a PIN on a device you own. Once you have one, every signature asks for it, so nobody else can sign at your computer.';
const PASSKEY_NEXT_TEXT = 'Your browser asks for a passkey you have first, then makes the new one. If yours is only on another computer, add your phone there first. Your browser can then use the phone here.';
const PASSKEY_LOST_TEXT = 'If you lose a device, ask CPT Studio to remove your passkeys. Then set up a new one here.';
const PASSKEY_DONE_TEXT = 'Your passkey is set up. Every signature asks for it now.';
const SETTING_UP_TEXT = 'Your passkey is being set up. Answer your browser\'s question.';
const NOT_SET_UP_TEXT = 'Your browser did not finish, so no passkey was set up. Try again.';
const UNANSWERED_TEXT = 'The server did not answer. If your new passkey is in the list, it is set up. If not, set it up again.';
const NOT_USED_TEXT = 'Your passkey was not used, so nothing was signed. Press Sign to try again. If this computer has none of your passkeys, open “Your passkeys” below.';
const HAS_ONE_TEXT = 'This device already holds a passkey of yours.';
const NO_PASSKEYS_TEXT = 'This browser cannot use a passkey. Open Dictation Studio in a current Chrome, Edge, Firefox or Safari.';
const DEVICE_CHARS = 60;
const PRACTICE_BOXES = [['address', 'Address (at most three lines)'], ['phone', 'Phone'], ['fax', 'Fax']];
const PRACTICE_TEXT = 'The address, the phone and the fax print under your practice\'s name on every document signed '
  + 'from now on. What is empty prints nothing. A document that is already signed stays as it is.';
const PRACTICE_OWNER_TEXT = 'Only an owner of your practice\'s account can change this.';
const NOT_SAVED_TEXT = 'Your changes to Practice details may not be saved. Open it to check.';
const UNSAVED_TEXT = 'Not saved yet.';
const SAVED_TEXT = 'Saved.';
const COPIED_TEXT = 'Copied.';
const NOT_COPIED_TEXT = 'Your browser did not allow the copy. Open the PDF or the Word file and copy the text from '
  + 'there.';
const NOT_READ_TEXT = 'The text could not be opened, so nothing was copied. Reload the page and try again.';
const REDRAWN_TEXT = 'The document changed while the Sign box was open, so nothing was signed. Read it again, then press Sign.';
const READY_TEXT = 'The document is ready. Read it, then sign.';
const CODING_WAITS_TEXT = 'Your practice\'s uploads are paused. Coding starts when uploads start again.';
const NEEDED_TEXT = 'Needed before you can sign';
// the most characters each box of an editor takes, as the server does
const MOST = { title: 120, heading: 160, part: 160, columns: 80, line: 2000, cell: 400, field: TYPED_CHARS };
const MOST_PARTS = 40;
const FIELD_PROBLEMS = { date: 'This is not a date', empty: NEEDED_TEXT, insurance: 'Choose one before you can sign',
  too_long: 'Too long to print', unprintable: 'Holds a character that cannot be printed' };

// A button from escaped text only; `data` names what it acts on, `look` its class.
function button(action, words, { look = 'button', data = {}, id = '', label = '' } = {}) {
  return `<button type="button" class="${look}" data-action="${action}"`
    + Object.entries(data).map(([key, value]) => ` data-${key}="${escapeHtml(value)}"`).join('')
    + (id ? ` id="${escapeHtml(id)}"` : '') + (label ? ` aria-label="${escapeHtml(label)}"` : '') + `>${escapeHtml(words)}</button>`;
}

// Not offered while the practice must keep all its records (`held`: the server would refuse it, after the page let go of
// what had not reached it yet).
const discardButton = at => (at?.held === true ? '' : button('discard', 'Discard'));
// Where Discard is the only way off a screen, the way back to the list stands in its place then.
const discardOrBack = at => discardButton(at) || button('list', 'Your dictations');

const tag = (words, look = '') => ` <span class="tag${look ? ` ${look}` : ''}">${escapeHtml(words)}</span>`;
const sectionsOf = review => items(review?.note?.sections);
const sectionOf = (review, id) => sectionsOf(review).find(section => section.id === id) || null;
const linesOf = section => [...items(section?.rows), ...items(section?.lines)];
const lineIds = review => sectionsOf(review).flatMap(linesOf).map(line => line.id);
const openFindings = review => items(review?.check?.findings).filter(finding => !finding.answered);

// A section's name for a screen reader: its title, or what it is when it prints without one (a letter's text does).
const nameOf = (review, section) => text(section.title) || (review.type?.kind === 'letter' ? 'Letter text' : 'Text');

// The line or table row `id` names and the section it stands in; null once the document no longer holds it.
function lineOf(review, id) {
  const section = sectionsOf(review).find(each => linesOf(each).some(line => line.id === id));
  return section ? { section, line: linesOf(section).find(line => line.id === id) } : null;
}

const wordsOf = line => text(line?.text) || strings(line?.cells).filter(Boolean).join(', ');

// A part of the document: what its editor changes, and `to`, where it stands on the screen.
const partOf = (what, id = '') => ({ what, id, to: what === 'title' ? 'docTitle' : `${what}-${id}` });

// The part a finding is about. One about a section replaces its heading; without a correction, on a table, it is about the
// column titles. A heading that does not print has no editor, only its section's place; a line that is missing has the place
// of the line it would go after, or its section's.
function placeOf(review, finding) {
  const { line: id } = finding;
  if (id === 'title') return review.adds_to ? { to: 'docTitle' } : partOf('title');
  if (lineOf(review, id)) return partOf('line', id);
  if (lineOf(review, finding.after)) return { to: partOf('line', finding.after).to };
  const section = sectionOf(review, id) || sectionOf(review, finding.section);
  if (!section) return {};
  if (section.id === id && items(section.rows).length && !finding.do) return partOf('columns', id);
  return section.id === id && section.heading ? partOf('heading', id) : { to: `section-${section.id}` };
}

// The part of the document the files cannot print, as the server names it.
const problemAt = ({ part, section, line }) => partOf(part, part === 'line' ? line : section);

// The doctor's own sentences that `labels` name, each with a Play of its own when its time in the recording is known.
function saidView(detail, labels) {
  if (isVisit(detail)) return quotesPlace(detail, labels);
  const said = items(detail?.transcript?.doctor?.segments).filter(each => strings(labels).includes(each.label));
  if (!said.length) return '';
  return '<div class="said"><p>You said:</p><ul>' + said.map(each => `<li><q>${escapeHtml(text(each.text))}</q>`
    + (detail.audio && saidRange(each) ? ` ${button('play-said', 'Play', { look: 'link', data: { label: each.label }, label: `Play: ${text(each.text)}` })}` : '')
    + '</li>').join('') + '</ul></div>';
}

function saidRange(said) {
  if (!Number.isSafeInteger(said?.start_ms) || !Number.isSafeInteger(said?.end_ms)) return null;
  return hearRange({ start: said.start_ms / 1000, end: said.end_ms / 1000 });
}

// Rows under their column titles, in a box of their own that scrolls when they are wider than the screen, and says so.
const gridView = (name, titles, body) => `<div class="wide" hidden>${WIDE_TEXT}</div>`
  + `<div class="table-scroll" role="region" tabindex="0" aria-label="${escapeHtml(name)}">`
  + `<table><thead>${titles}</thead><tbody>${body}</tbody></table></div>`;

// A table's column titles; the first also holds what the doctor should know of them.
const titleCells = (columns, tags = '') => columns.map((title, at) => `<th scope="col" data-cell="${at}">${escapeHtml(title)}${at ? '' : tags}</th>`).join('');

// Where a correction puts a line or a `row`, in words: after or before a line that stays, a long one named by its beginning.
// The section's own id is the place before its first line or row; the end of a part without a title, where another follows
// it, is named by what stands last in it.
function whereTo(review, { section: id, line: moved, after }, row) {
  const section = sectionOf(review, id);
  const title = text(section?.title);
  const staying = lines => items(lines).filter(line => line.id !== moved);
  const last = after || title || section === sectionsOf(review).at(-1) ? null : staying(row ? section?.rows : linesOf(section)).at(-1);
  const behind = lineOf(review, after)?.line || last;
  const first = after && !behind ? staying(row ? section?.rows : section?.lines)[0] : null;
  const line = wordsOf(behind || first);
  const named = line.length > 70 ? `${line.slice(0, 60).replace(/\s+\S*$/, '')}…` : line;
  return (title ? ` under “${title}”,` : '') + (line ? ` ${behind ? 'after' : 'before'} “${named}”` : !after ? ` at the end${row ? ' of the table' : ''}`
    : !row && items(section?.rows).length ? ' under the table' : ' at the beginning');
}

// What a finding's correction does (`do`): it takes a line away, or it replaces, adds or moves one, drawn as it would
// read: words, or a table row under its column titles. A line moved with no `fix` of its own stays as it is.
function fixView(review, finding) {
  const found = lineOf(review, finding.line);
  if (!finding.do) return '';
  if (finding.do === 'remove') return `<p class="fix">This line would be deleted: <s>${escapeHtml(wordsOf(found?.line))}</s></p>`;
  const stays = !finding.fix?.length;
  const fix = stays ? found?.line.cells || found?.line.text : finding.fix;
  const section = finding.do === 'replace' ? found?.section : sectionOf(review, finding.section);
  const place = whereTo(review, finding, Array.isArray(fix));
  const words = { add: `To add${place}:`, move: `To move${place}:` }[finding.do]
    || (found ? 'Correction:' : finding.line === 'title' ? 'The title would read:' : 'The heading would read:');
  return `<div class="fix"><p>${escapeHtml(words)}</p>` + (Array.isArray(fix)
    ? gridView('Correction', `<tr>${titleCells(strings(section?.columns))}</tr>`, `<tr>${strings(fix).map(cell => `<td>${escapeHtml(cell)}</td>`).join('')}</tr>`)
    : `<p class="fix-words">${escapeHtml(text(fix))}</p>`) + '</div>';
}

function findingView(detail, finding) {
  const review = detail.review;
  const data = { id: finding.id };
  const { what, id, to } = placeOf(review, finding);
  return `<li class="finding" id="finding-${escapeHtml(finding.id)}" tabindex="-1"><p class="finding-note">${escapeHtml(text(finding.note))}`
    + `${finding.earlier ? tag('Found before the last change') : ''}</p>` + saidView(detail, finding.said) + fixView(review, finding) + '<div class="choices">'
    + (finding.do ? button('use-fix', finding.do === 'remove' ? 'Delete this line' : 'Use the correction', { look: 'button strong', data })
      : what ? button('edit', 'Change it', { look: 'button strong', data: { what, id, finding: finding.id } }) : '')
    + button('keep-line', 'Keep it as it is', { data })
    + (to ? button('goto', 'Show it', { look: 'link', data: { to } }) : '') + '</div></li>';
}

// Whether someone of CPT Studio must look at a send of this dictation before anything more can be sent of it.
const sendWaits = detail => detail?.processing?.waits === true;
// Why the latest step gave no answer about the document that stands, until the doctor's next act.
const lastStep = detail => detail.processing?.job?.kind;
const atLimit = (detail, step) => lastStep(detail) === step && detail.failure_kind === 'ceiling';
const whyStopped = (detail, step) => (atLimit(detail, step) ? either(detail, LIMIT_REACHED, VISIT_LIMIT_REACHED)[step] : lastStep(detail) === step && STOPPED[detail.failure_kind]) || '';

// Why no new document can be asked for, or ''.
const notAgain = detail => (sendWaits(detail) ? WAITS_TEXT : atLimit(detail, 'write_note') ? whyStopped(detail, 'write_note') : '');

// Whether the doctor changed the document by hand after the check that stands, which so has not read all of it.
const changedSince = review => review.check?.state === 'done' && review.check.typed === true;

// What the check against the doctor's words left for the doctor to decide, or that nothing is left.
function checkView(detail) {
  const review = detail.review;
  const open = openFindings(review);
  const made = review.check?.state === 'done';
  const first = review.by_hand && !review.check?.state;
  const waits = sendWaits(detail);
  const limit = atLimit(detail, 'check_note');
  const words = either(detail, 'your words', 'the conversation');
  return (made || review.check?.compared ? '' : '<section class="notice" id="checkBox" tabindex="-1" aria-labelledby="checkBoxTitle">'
      + `<h2 id="checkBoxTitle">Not checked against ${words}</h2><p>${waits ? 'CPT Studio is still looking at an earlier step of this dictation, so the document cannot be checked for you yet. Compare it with your words yourself, or come back later.'
        : first ? 'When the document is ready, have it checked against your words, or compare it with them yourself.'
        : [`The check of this document against ${words} was not made.`, whyStopped(detail, 'check_note'),
          limit ? `Compare it with ${words} yourself.` : `Have it checked again, or compare it with ${words} yourself.`].filter(Boolean).join(' ')}</p><div class="actions">`
      + (waits || limit ? '' : button('check-again', first ? 'Check it' : 'Check again', { look: 'button strong' })) + button('compared', 'I compared it myself') + '</div></section>')
    + (made && open.length && isVisit(detail) ? `<p>${AI_WROTE_TEXT}</p>` : '')
    + (open.length ? '<section class="check-list" aria-labelledby="checkTitle"><h2 id="checkTitle">Please check</h2>'
        + `<ol class="findings">${open.map(finding => findingView(detail, finding)).join('')}</ol>`
        + (made && !waits && !atLimit(detail, 'fix_note') && open.some(finding => finding.earlier && finding.kind !== 'unclear')
          ? `<p>Something here was found before the last change. ${button('correct', 'Have it corrected', { look: 'link' })}</p>` : '') + '</section>'
      : made ? `<p class="quiet" id="checkDone" tabindex="-1">${either(detail, `Checked against your words${changedSince(review) ? ' before you changed it' : ''}.`, AI_WROTE_TEXT)}</p>`
      : review.check?.compared ? `<p class="quiet" id="checkDone" tabindex="-1">You compared it with ${words} yourself.</p>` : '');
}

// The list of kinds and its button, to write the document anew: as another kind, or as the one it is (`again`), which
// an addendum stays.
function rewriteView(shell, { type, adds_to: addendum }, stop, detail) {
  return '<div class="panel" id="rewritePanel" tabindex="-1">' + `<p>${escapeHtml(either(detail, AGAIN_TEXT, VISIT_AGAIN_TEXT))}</p>`
    + (addendum ? '' : typeSelect(shell, 'newType', { chosen: page.typed.newType || '', also: type }))
    + (page.rewriting === 'again' && (stop || !isVisit(detail)) ? `<p>${escapeHtml(stop || BY_HAND_TEXT)}</p>` : '')
    + '<div class="actions">' + (stop ? '' : button('write-as', 'Write it', { look: page.editing ? 'button' : 'button primary' }))
    + (page.rewriting === 'again' && !isVisit(detail) ? button('by-hand', 'Write it yourself') : '')
    + button('rewrite', 'Keep this one', { data: { as: '' } }) + '</div></div>';
}

function typeView(shell, review, stop, detail) {
  const type = review.type || {};
  if (review.adds_to) return '';
  const other = stop ? '' : page.rewriting === 'other' ? rewriteView(shell, review, '', detail)
    : button('rewrite', 'Write it as another kind', { look: 'link', data: { as: 'other' }, id: 'rewrite-other' });
  if (type.auto && type.sure === false) {
    return `<div class="notice"><p>We were not sure what kind of document this is. It was written as: <strong>${escapeHtml(text(type.name))}</strong>.</p>${other}</div>`;
  }
  return `<div class="kind">${type.auto ? `<p class="subtitle">Heard from ${either(detail, 'your dictation', 'the conversation')}.</p>` : ''}${other}</div>`;
}

// The change that stands in its box, not made: typed there and not sent, or sent and come back.
const askedFor = detail => page.typed.askText ?? text(detail.review?.asked);

// What came of a change the doctor asked for: made (its lines are marked below, those that went are listed), or not.
function changeView(detail) {
  const { review } = detail;
  if (text(review.asked)) {
    const why = whyStopped(detail, 'fix_note');
    return `<div class="notice"><p>The change you asked for could not be made: <q>${escapeHtml(review.asked)}</q></p>` + (why ? `<p>${why}</p>` : '')
      + (sendWaits(detail) || atLimit(detail, 'fix_note') ? '' : button('goto', 'Ask for it again', { look: 'link', data: { to: 'askText' } })) + '</div>';
  }
  if (!review.changed) return '';
  const { moved } = review.changed;
  const marked = review.changed.title || strings(review.changed.lines).length;
  const gone = strings(review.changed.gone);
  return `<div class="notice info"><p>You asked: <q>${escapeHtml(text(review.changed.asked))}</q></p>`
    + (marked ? '<p>What changed is marked “Changed” below.</p>' : '')
    + (moved ? '<p>The lines are the same. They are laid out differently.</p>' : '')
    + (marked || moved || gone.length ? '' : '<p>Nothing in the document changed.</p>')
    + (gone.length ? `<p>No longer in the document:</p><ul>${gone.map(words => `<li>${escapeHtml(words)}</li>`).join('')}</ul>` : '') + '</div>';
}

// The header as it prints, each value changed in its place; a value heard in the dictation is offered, never filled in.
// An addendum's is the signed document's, which nothing changes, and names that document last.
function fieldsView(detail) {
  const review = detail.review;
  const first = review.adds_to;
  const signer = fieldRow(text(review.clinician), escapeHtml(text(review.print_name)) || NOT_GIVEN);
  const named = !first ? '' : fieldRow(text(first.label), `<span>${escapeHtml(text(first.text))}</span> `
    + leadTo(firstOf(detail)?.id, 'Open it'));
  return `<dl class="note-fields">${items(review.fields).map(field => {
    const { name, value } = field;
    const problem = field.problem && (value ? FIELD_PROBLEMS[field.problem] || NEEDED_TEXT : NEEDED_TEXT);
    const heard = field.heard && (text(field.heard_shown) || field.heard);
    // the day of a visit is that of the print zone, which can be another than the clinic's: the moment names its clock
    const told = field.heard_day ? `The day of this visit: ${text(timesOf(detail).started) || heard}` : `Heard: ${heard}`;
    const use = first ? '' : button('use-heard', 'Use it', { data: { field: name }, label: `Use it: ${heard}` });
    const edit = first ? '' : button('edit', 'Edit', { look: 'link', data: { what: 'field', id: name },
      id: `field-${name}`, label: `Edit ${text(field.label)}` });
    return (name === 'referring_clinician' ? signer : '')
      + fieldRow(labelOf(field), isOpen('field', name) ? editorView(detail)
        : `<span>${escapeHtml(shownOf(field)) || NOT_GIVEN}</span>${problem ? tag(problem, 'warn') : ''}`
          + (heard ? ` <span class="heard">${escapeHtml(told)} ${use}</span>` : '') + ` ${edit}`);
  }).join('')}${named}</dl>`;
}

// What the files cannot print of the part of the document that stands at `to`.
function problemTags(review, to) {
  return items(review.open?.problems).filter(each => problemAt(each).to === to).map(each => tag(each.code === 'too_wide'
    ? `This word is too long for its column: ${text(each.what)}` : `This character cannot be printed: ${text(each.what).toLowerCase()}`, 'warn long')).join('');
}

// What the doctor should know of the part of the document at `to`, always in words: colour alone never says it.
function marks(review, to, changed) {
  return (openFindings(review).some(finding => finding.line && placeOf(review, finding).to === to) ? tag('Please check', 'warn') : '')
    + (changed ? tag('Changed', 'info') : '');
}

// Where a line's words came from, when not from the dictation: the change the doctor asked for in words (DOCTOR in its
// `from`), what they typed themselves, or nothing that was said.
function lineTags(review, line, detail) {
  const ai = isVisit(detail) && wroteByAi(detail, line);
  const from = ai ? saidFor(detail, line) : strings(line.from);
  const { to } = partOf('line', line.id);
  return marks(review, to, strings(review.changed?.lines).includes(line.id))
    + (from.includes('DOCTOR') ? tag('From the change you asked for') : from.length ? ''
      : tag(line.by === 'doctor' && !ai ? either(detail, 'Typed by you, not dictated', 'Typed by you') : `Not heard in the ${either(detail, 'dictation', 'conversation')}`))
    + problemTags(review, to);
}

function lineView(detail, line) {
  if (isOpen('line', line.id)) return editorView(detail);
  return (isOpen('part', line.id) ? editorView(detail) : '')
    + `<span class="line" id="line-${escapeHtml(line.id)}" role="button" tabindex="0" data-action="edit" data-what="line" data-id="${escapeHtml(line.id)}">`
    + `${escapeHtml(text(line.text))}${lineTags(detail.review, line, detail)}</span>` + underLine(detail, line) + (isOpen('add', line.id) ? editorView(detail) : '');
}

// The lines of a section as they print: paragraphs, or a numbered list when it holds more than one.
function linesView(detail, section) {
  const lines = items(section.lines);
  if (section.as === 'list' && lines.length > 1) return `<ol class="note-list">${lines.map(line => `<li>${lineView(detail, line)}</li>`).join('')}</ol>`;
  const paragraphs = [];
  for (const line of lines) {
    if (line.para || !paragraphs.length) paragraphs.push([]);
    paragraphs[paragraphs.length - 1].push(lineView(detail, line));
  }
  return paragraphs.map(paragraph => `<div class="paragraph">${paragraph.join(' ')}</div>`).join('');
}

function tableView(detail, section) {
  const review = detail.review;
  const columns = strings(section.columns);
  const titles = partOf('columns', section.id);
  const editor = `<tr><td class="row-editor" colspan="${columns.length + 1}">${page.editing ? editorView(detail) : ''}</td></tr>`;
  const rows = items(section.rows).map(row => {
    const id = escapeHtml(row.id);
    if (isOpen('line', row.id)) return editor;
    return `<tr id="line-${id}" tabindex="-1" data-action="edit" data-what="line" data-id="${id}">`
      + strings(row.cells).map((cell, at) => `<td data-cell="${at}">${escapeHtml(cell)}${at ? '' : lineTags(detail.review, row, detail)}</td>`).join('')
      + `<td class="row-edit">${button('edit', 'Edit', { look: 'link', data: { what: 'line', id: row.id }, label: `Edit the row ${strings(row.cells)[0] || ''}`.trim() })}</td></tr>`
      + underRow(detail, row, columns.length + 1) + (isOpen('add', row.id) ? editor : '');
  }).join('');
  // the column titles print only over rows, so without one the table is not drawn
  const grid = rows || isOpen('columns', section.id) || isOpen('add', '', section.id);
  return (!grid ? '' : gridView(nameOf(review, section), isOpen('columns', section.id) ? editor
    : `<tr id="${escapeHtml(titles.to)}" tabindex="-1" data-action="edit" data-what="columns" data-id="${escapeHtml(section.id)}">`
      + titleCells(columns, marks(review, titles.to) + problemTags(review, titles.to))
      + `<td class="row-edit">${button('edit', 'Edit', { look: 'link', data: { what: 'columns', id: section.id }, label: 'Edit the column titles' })}</td></tr>`,
  rows + (isOpen('add', '', section.id) ? editor : '')))
    + button('edit', 'Add a row', { look: 'link', data: { what: 'add', section: section.id, cells: 1 }, id: `add-${section.id}` });
}

function noteBody(detail) {
  const review = detail.review;
  const heading = (level, { what, id, to }, words, changed) => (isOpen(what, id) ? editorView(detail)
    : `<${level}>${button('edit', words, { look: 'heading', data: { what, id }, id: to })}${marks(review, to, changed)}${problemTags(review, to)}</${level}>`);
  const title = text(review.note?.title);
  return (review.adds_to ? `<h2 id="docTitle" tabindex="-1">${escapeHtml(title)}${marks(review, 'docTitle')}</h2>`
    : heading('h2', partOf('title'), title, review.changed?.title))
    + (sectionsOf(review).map(section => `<section id="section-${escapeHtml(section.id)}" tabindex="-1"${section.heading ? '' : ` aria-label="${escapeHtml(nameOf(review, section))}"`}>`
      + (section.heading ? heading('h3', partOf('heading', section.id), section.heading) : marks(review, `section-${section.id}`))
      + (section.as === 'table' ? tableView(detail, section) : '') + linesView(detail, section) + '</section>').join('')
      || '<p class="empty">Nothing is written in this document.</p>');
}

// Whether a heading can be put in above the line `id`: a part with a heading begins with its own, and a document holds so
// many parts.
function canHead(review, id) {
  const { section, line } = lineOf(review, id) || {};
  return Boolean(line) && !line.cells && sectionsOf(review).length < MOST_PARTS && (!section.heading || linesOf(section)[0].id !== id);
}

// The one open editor, in the place of what it changes: one box, or one for each column (of a row, or of a table's titles),
// holding what was typed.
function editorView(detail) {
  const review = detail.review;
  const { what, id, section, cells, value } = page.editing;
  const field = what === 'field' ? items(review.fields).find(each => each.name === id) : null;
  const line = what === 'line' ? lineOf(review, id) : null;
  const labels = cells ? strings((line?.section || sectionOf(review, section))?.columns)
    : [{ title: 'Title', heading: 'Heading', part: 'New heading', add: 'New line', line: 'Change this line' }[what] || text(field?.label)];
  const kind = what === 'field' ? TYPED_FIELDS.find(([name]) => name === id)?.[2] : cells || (what !== 'line' && what !== 'add') ? 'text' : 'lines';
  const most = `maxlength="${MOST[cells && what !== 'columns' ? 'cell' : what] || MOST.line}"`;
  const box = (words, at) => {
    const own = `id="edit${at}" data-edit="${at}"`;
    if (kind === 'lines') return `<textarea ${own} rows="3" ${most} ${inputAttrs()}>${escapeHtml(words)}</textarea>`;
    if (kind !== 'select') return `<input ${own} type="${kind}" ${kind === 'text' ? most : ''} ${inputAttrs()} value="${escapeHtml(words)}">`;
    return `<select ${own}>${[...(words ? [] : [['', 'Choose']]), ...INSURANCE_CHOICES].map(([key, name]) => `<option value="${key}"${key === words ? ' selected' : ''}>${name}</option>`).join('')}</select>`;
  };
  const now = wordsAt(review, page.editing);
  const moved = now && String(now) !== String(page.editing.was);  // changed in another window meanwhile
  return '<div class="editor">' + value.map((words, at) => `<div class="field"><label for="edit${at}">${escapeHtml(labels[at] || `Column ${at + 1}`)}</label>${box(words, at)}</div>`).join('')
    + (moved ? `<p class="note">It now reads: ${escapeHtml(now.filter(Boolean).join(', '))}</p>` : '')
    + (!line ? '' : isVisit(detail) ? saidAt(detail, line.line, 'waits') : saidView(detail, line.line.from))
    + '<div class="actions">' + button('save-edit', 'Save', { look: 'button primary' }) + button('cancel-edit', 'Cancel')
    + (line ? button('remove-line', cells ? 'Delete this row' : 'Delete')
      + button('edit', cells ? 'Add a row after' : 'Add a line after', { data: { what: 'add', id, section: line.section.id, cells: cells ? 1 : '' } })
      + (canHead(review, id) ? button('edit', 'Add a heading above', { data: { what: 'part', id } }) : '') : '')
    + '</div></div>';
}

// A part of the document that the files cannot print, named.
const UNPRINTABLE = { title: 'The title', heading: 'A heading', columns: 'A column title', line: 'A line' };

// What still keeps the document from being signed: [words, the place it is put right, or the part whose editor to open].
function openItems(review, detail) {
  const open = review.open || {};
  const findings = strings(open.findings);
  const [problem, ...problems] = items(open.problems);
  return [
    ...strings(open.fields).map(name => [text(items(review.fields).find(field => field.name === name)?.label), `field-${name}`]),
    ...(findings.length ? [[findings.length === 1 ? 'One thing to check' : `${findings.length} things to check`, `finding-${findings[0]}`]] : []),
    ...(open.check ? [[`The check against ${either(detail, 'your words', 'the conversation')}`, 'checkBox']] : []),
    ...(problem ? [[`${problems.length ? `${problems.length + 1} places` : UNPRINTABLE[problem.part]} cannot be printed`, problemAt(problem)]] : []),
    ...(open.name ? [['Your name as it prints', 'printName']] : []),
    ...(open.passkey ? [['Your passkey, set up once', PASSKEYS_PATH]] : []),
    ...(open.empty ? [['The document is empty', 'rewrite-again']] : []),
  ];
}

// Beside Sign, once nothing else is open: that the doctor changed the document after its check, and the way to another one or
// why there is none now. An offer: the check that stands does not go for it, and Sign waits for neither.
function againView(detail) {
  if (!changedSince(detail.review)) return '';
  const offered = !sendWaits(detail) && !atLimit(detail, 'check_note') && !paused(detail);
  return `<div class="still-open" id="changedSince" tabindex="-1"><p>${escapeHtml(againWords(detail))}</p>`
    + `${offered ? button('check-again', 'Check again', { look: 'link' }) : ''}</div>`;
}

function againWords(detail) {
  const why = whyStopped(detail, 'check_note');
  const rest = atLimit(detail, 'check_note') ? [why] : [againMissed(detail) && 'It was not checked again.',
    ...(sendWaits(detail) ? [WAITS_TEXT] : [againMissed(detail) && why, paused(detail) && AGAIN_PAUSED_TEXT])];
  return ['You changed it after the check.', ...rest].filter(Boolean).join(' ');
}

// Whether the last thing asked for was one more check of what the doctor changed, and it was not made.
const againMissed = detail => changedSince(detail.review) && lastStep(detail) === 'check_note' && Boolean(text(detail.failure_kind));

const wayTo = ([words, to]) => `<li>${to === PASSKEYS_PATH ? button('passkeys', words, { look: 'link' })
  : typeof to === 'string' ? button('goto', words, { look: 'link', data: { to } })
  : button('edit', words, { look: 'link', data: { what: to.what, id: to.id } })}</li>`;

function barView(shell, detail) {
  const review = detail.review;
  const open = openItems(review, detail);
  const calm = !page.editing && !page.rewriting;  // one primary button in view: an open editor's or panel's own comes first
  return '<div class="bar">' + (page.rewriting === 'again' ? rewriteView(shell, review, notAgain(detail), detail) : '')
    + (open.length ? `<div class="still-open" id="stillOpen"><p>Before you can sign:</p><ul>${open.map(wayTo).join('')}</ul></div>` : '')
    + (open.length ? '' : againView(detail))
    + '<div class="actions">' + (detail.audio && !isVisit(detail) ? button('play-all', 'Play the whole recording') : '')
    + button('rewrite', 'Write it again', { data: { as: 'again' }, id: 'rewrite-again' }) + discardButton(detail)
    + (review.passkey === 'use' ? button('passkeys', 'Your passkeys', { look: 'link' }) : '')
    + `<button type="button" class="button${review.can_sign && calm ? ' primary' : ''}" id="signButton" data-action="sign"${review.can_sign ? '' : ' disabled aria-describedby="stillOpen"'}>`
    + `${page.out.get(detail.id) === SIGNING_TEXT ? 'Signing…' : 'Sign'}</button></div></div>`;
}

// What stopped a step, by its rows, and whether Try again is offered: never while a send must be looked at first, and once
// someone has looked at one whose end nobody knew, it is.
function whyFailed(rows, detail) {
  if (sendWaits(detail)) return [rows.unknown[0], false];
  const kind = text(detail?.failure_kind);
  return rows[(kind === 'unknown' || kind === 'reconcile') && detail?.processing?.waits === false ? 'settled' : kind];
}
function noteFailure(detail) {
  const rows = either(detail, NOTE_FAILURES, VISIT_NOTE_FAILURES);
  return whyFailed(rows, detail) || rows.failed;
}

// The doctor asked for the document to be written again and no new one could be made: why, over the one they had, which
// is theirs to keep. A check or a change that was not made says so in its own place.
function keptWords(detail) {
  const why = (isVisit(detail) && VISIT_KEPT_TEXTS[detail.failure_kind]) || `It could not be written again. ${noteFailure(detail)[0]}`;
  return text(detail.failure_kind) && !['check_note', 'fix_note'].includes(lastStep(detail))
    ? `${why} This is the document you had.` : '';
}

function reviewView(detail, shell = page.shell) {
  const review = detail.review;
  const not = strings(review.not_said);
  const kept = keptWords(detail);
  // changeView says of a change that came back that the limit was reached; the agents' own correction has no notice
  const stopped = sendWaits(detail) ? WAITS_TEXT : atLimit(detail, 'fix_note') && !text(review.asked) ? whyStopped(detail, 'fix_note') : '';
  return `<section class="screen document${either(detail, '', ' visit')}" aria-labelledby="noteTitle">` + '<p class="form-error" id="noteError" role="alert" hidden></p>'
    + `<div class="screen-head"><h1 id="noteTitle" tabindex="-1">${escapeHtml(text(review.type?.name))}</h1>${button('list', 'Your dictations', { look: 'link' })}</div>`
    + (kept ? `<div class="notice"><p>${escapeHtml(kept)}</p></div>` : '') + typeView(shell, review, notAgain(detail), detail)
    + (review.by_hand ? '<div class="notice info"><p>You are writing this document yourself. It starts as the words you confirmed. Change any line, or add a heading above it.</p></div>' : '')
    + changeView(detail)
    + (review.open?.name ? `<div class="notice"><p>Your name is needed before you can sign.</p><div id="signerHolder">${signerView(page.typedName ?? page.printName, true)}</div></div>` : '')
    + lostView(detail) + checkView(detail)
    + `<p class="note">Choose any line below ${either(detail, '', 'to see what was said for it, or ')}to change it.</p>`
    + `${sayingView(detail)}<div class="paper">`
    + `${letterheadView(review.letterhead)}${fieldsView(detail)}${noteBody(detail)}</div>`
    + (not.length ? `<section class="not-said" aria-labelledby="notSaidTitle"><h2 id="notSaidTitle">${either(detail, 'You did not say', 'Not said on this visit')}</h2><ul>${not.map(words => `<li>${escapeHtml(words)}</li>`).join('')}</ul></section>` : '')
    + '<section class="ask" aria-labelledby="askTitle"><h2 id="askTitle">Ask for a change</h2><div class="field">'
    + '<label for="askText">Say what should change, for example “Move the plan to the top” or “Make the medicines a table”.</label>'
    + `<textarea id="askText" rows="2" maxlength="${MOST.line}" ${inputAttrs()}>${escapeHtml(askedFor(detail))}</textarea></div>`
    + (stopped ? `<p>${escapeHtml(stopped)}</p>` : atLimit(detail, 'fix_note') ? '' : button('ask', 'Make the change')) + '</section>'
    + barView(shell, detail) + '</section>';
}

function chooseView(detail, shell = page.shell) {
  return '<section class="screen" aria-labelledby="chooseTitle"><h1 id="chooseTitle" tabindex="-1">Which kind of document is this?</h1>'
    + `<p class="note">We could not tell for certain from what ${either(detail, 'you said', 'was said')}. It is written as the kind you choose.</p>`
    + typeSelect(shell, 'newType', { chosen: page.typed.newType }) + either(detail, `<p class="note">${escapeHtml(sendWaits(detail) ? WAITS_TEXT : BY_HAND_TEXT)}</p>`, '')
    + '<p class="form-error" id="chooseError" role="alert" hidden></p><div class="actions">' + button('list', 'Your dictations')
    + discardButton(detail) + either(detail, button('by-hand', 'Write it yourself'), '') + (sendWaits(detail) ? '' : button('choose-type', 'Write it', { look: 'button primary' })) + '</div></section>';
}

// A dictation that failed: before its words were confirmed the recording could not be transcribed, after it the document
// could not be written, and whatever stopped the writer the doctor may write it themself. One whose kind was never known is
// written as the kind the doctor chooses here. Nobody writes a visit's by hand, for its words are not the doctor's alone: they
// may dictate the note instead. One that an earlier release wrote down as a dictation can only be discarded.
function failedView(detail, shell = page.shell) {
  const own = !isVisit(detail) && Boolean(detail?.transcript?.doctor);
  const written = own || hasTalk(detail);
  const over = isVisit(detail) && detail.state === 'transcribed';
  const [sentence, again] = over ? [VISIT_OVER_TEXT, false] : written ? noteFailure(detail)
    : whyFailed(either(detail, TRANSCRIPTION_FAILURES, VISIT_TRANSCRIPTION_FAILURES), detail)
      || either(detail, ['This recording could not be transcribed. Record it again.', false], VISIT_TRANSCRIPTION_FAILURES.failed);
  const pick = (own || (written && again)) && !text(detail.template?.id);
  return `<section class="screen" aria-labelledby="failedTitle"><h1 id="failedTitle" tabindex="-1">${escapeHtml(dictationTitle(detail))}</h1>${whose(detail)}`
    + (hasTalk(detail) && detail.failure_kind === 'nothing' ? lostView(detail) : '')  // it may have been said in what is missing
    + `<p class="refusal" role="status">${escapeHtml(sentence)}</p>` + (pick ? typeSelect(shell, 'newType', { chosen: page.typed.newType }) : '')
    + (own ? `<p class="note">${escapeHtml(BY_HAND_TEXT)}</p>` : '') + '<p class="form-error" id="failedError" role="alert" hidden></p><div class="actions">'
    + (!again ? '' : pick ? button('write-as', 'Write it', { look: 'button primary' })
      : button(written ? 'try-again' : 'transcribe-again', 'Try again', { look: 'button primary' }))
    + (own ? button('by-hand', 'Write it yourself', { look: again ? 'button' : 'button primary' })
      : isVisit(detail) && !over ? button('new', 'New dictation', { look: again ? 'button' : 'button primary' }) : '')
    + button('list', 'Your dictations') + discardButton(detail) + '</div></section>';
}

// Whose it is and when it began, on a screen that shows nothing else of it.
function whose(detail) {
  const [name, started] = [text(detail?.typed_as_started?.patient) || 'No name typed', text(timesOf(detail).started)].map(escapeHtml);
  return `<p class="subtitle"><span><bdi>${name}</bdi>${started && ' -'}</span>${started && ` ${started}`}</p>`;
}

// Whether the signed text goes on to coding, in words: the server says which kinds do. An addendum waits for a person: the
// note it adds to can be coded again with it.
function codingWords(type) {
  if (type?.coded) return 'It then goes to CPT coding.';
  if (type?.id === 'addendum') return 'An addendum is not sent to coding by itself. Your practice opens it in CPT Studio, under Signed documents, and can have a coded note coded again with it.';
  return `${{ letter: 'A letter', schedule: 'A schedule' }[type?.kind] || 'This document'} is not sent to coding. Your practice opens it in CPT Studio, under Signed documents.`;
}

function signText(review) {
  const shown = name => text(items(review.fields).find(field => field.name === name)?.shown);
  return `You sign as ${text(review.print_name)}. The document: ${text(review.type?.name)}, for ${shown('patient')}, born ${shown('date_of_birth')}. `
    + (review.adds_to ? `It adds to ${text(review.adds_to.text)}. ` : '')
    + `It is printed as PDF and Word. ${codingWords(review.type)}${review.passkey === 'use' ? ' Your browser asks for your passkey when you press Sign.' : ''}`;
}

// The signed document: every time and date is the server's text, drawn as sent (`times.signed`, `times.deletion`). It
// and each of its addenda lead to the other, and on either one more is begun, under the doctor's own not signed yet.
function signedView(detail) {
  const first = firstOf(detail);
  const beside = first ? `<p>${escapeHtml(firstWords(first))} ${leadTo(first.id, 'Open that document')}</p>`
    : items(detail.document?.addenda).map(({ id, signed }) =>
      `<p>An addendum was signed on ${escapeHtml(text(signed))}. ${leadTo(id, 'Open the addendum')}</p>`).join('');
  const type = detail.review?.type;
  const times = timesOf(detail);
  const files = `${API}/${escapeHtml(detail.id)}/files`;
  const wasCoded = UUID.test(text(detail.coded_document));
  const coded = wasCoded ? `/#doc/${detail.coded_document}` : '/#documents';
  const more = detail.document ? button('add', 'Add an addendum', { data: { id: detail.document.id } }) : '';
  return `<section class="screen signed" aria-labelledby="signedTitle"><h1 id="signedTitle" tabindex="-1">${escapeHtml(text(type?.name) || dictationTitle(detail))}</h1>`
    + `<p class="signed-at">${escapeHtml(text(times.signed) || 'Signed')}</p>${beside}`
    + `<p class="downloads"><a class="button" href="${files}/pdf">Download PDF</a> `
    + `<a class="button" href="${files}/docx">Download Word</a> ${button('copy-text', 'Copy text')} `
    + '<span id="done" role="status"></span></p>'
    + (!type?.coded && !wasCoded ? `<p>${escapeHtml(codingWords(type))}</p>`
      : detail.coding_waits ? `<p id="codingWaits">${escapeHtml(CODING_WAITS_TEXT)}</p>`
      : `<p><a class="link" href="${escapeHtml(coded)}">Sent to CPT coding: open it in CPT Studio</a></p>`)
    + (text(times.deletion) ? `<p class="note">${escapeHtml(times.deletion)}.</p>` : '')
    + `<p class="form-error" id="signedError" role="alert" hidden></p>${begunLines(detail.document)}`
    + `<div class="actions">${button('list', 'Your dictations')}${more}</div></section>`;
}

// --- A visit: after its Finish ----------------------------------------------------------------------------------------
// The one helper that chooses between what the page says of a dictation and what it says of a visit.
const either = (detail, dictation, visit) => (isVisit(detail) ? visit : dictation);

// Whether what was said on a visit has been written down: only then can its note be written and the conversation be read.
const hasTalk = detail => isVisit(detail) && Boolean(text(detail.transcript?.machine_sha256));

// A length as one says it: in seconds below a minute, else in whole minutes.
function lengthOf(seconds) {
  const whole = Math.max(1, Math.round(seconds));
  const [number, what] = whole < 60 ? [whole, 'second'] : [Math.round(whole / 60), 'minute'];
  return `${number} ${what}${number === 1 ? '' : 's'}`;
}

// The list: a visit that waits for its Finish stands first, and a visit's row also names its patient and its length.
const unfinished = row => Number(isVisit(row) && row.state === 'recording');
const rowMore = words => ` <span class="row-more">${escapeHtml(words)}</span>`;
const rowName = row => (isVisit(row) ? rowMore(text(row.visit?.patient) || 'No name typed') : '');
const rowLength = row => (isVisit(row) && row.visit?.ms > 0 ? rowMore(lengthOf(row.visit.ms / 1000)) : '');

// What is known here of a dictation that may never have been read: the row of the list it was opened from, or the button that
// asks for it again (tryAgain), which still stands, says whether it is a visit.
const knownOf = id => (page.dictation?.id === id ? page.dictation : { recorded_as: $(`#main [data-as][data-id="${id}"]`)?.dataset.as });

// The voice a line was said in, and who that is where the note tells it; '' where no voice is known.
function voiceOf(detail, { voice }) {
  if (!Number.isSafeInteger(voice)) return '';
  const who = text(detail.review?.voices?.[`V${voice}`]);
  return `voice ${voice}${who ? ` (${who})` : ''}`;
}

const playView = (detail, line) => (detail.audio && saidRange(line)
  ? ` ${button('play-line', 'Play', { look: 'link', data: { label: line.label }, label: `Play: ${text(line.text)}` })}` : '');

// What was said, as this very note rests on it: its lines, or null while they are not there.
const spokenOf = detail => (page.conversation?.digest === detail.transcript?.machine_sha256 && page.conversation?.lines) || null;

// That the conversation is on its way, or why it could not be had and the way to ask for it again.
const waitsView = () => (page.conversation?.failed
  ? `<p>${escapeHtml(`${CONVERSATION_FAILED_TEXT} ${page.conversation.failed}`)} ${button('conversation-again', 'Try again', { look: 'link' })}</p>`
  : `<p>${CONVERSATION_COMES_TEXT}</p>`);

// The lines of the conversation these labels name, each with its voice and its sound; `tells`: what their place says beside
// them: 'waits', why they are not there yet; 'line' or 'row', that the doctor changed the one they stand at.
function quotesView(detail, labels, tells) {
  const spoken = spokenOf(detail);
  if (!spoken) return tells.includes('waits') ? waitsView() : '';
  const quotes = spoken.filter(line => labels.includes(line.label)).map(line => {
    const voice = voiceOf(detail, line);
    return `<li>${voice && `${escapeHtml(voice)}: `}<q>${escapeHtml(text(line.text))}</q>${playView(detail, line)} `
      + `${button('in-conversation', 'Show in the conversation', { look: 'link', data: { label: line.label } })}</li>`;
  });
  const [changed] = /line|row/.exec(tells) || [];
  const told = changed ? `<p>You changed this ${changed}. What was said about it, or about the one it replaced:</p>` : '';
  return quotes.length ? `${told}<ul>${quotes.join('')}</ul>` : '';
}

// Their place in the note, which is filled when they come (fillQuotes). DOCTOR among the labels is the doctor's own request
// for a change, which nobody said on the visit.
function quotesPlace(detail, from, tells = 'waits') {
  const labels = strings(from).filter(label => label !== 'DOCTOR');
  if (!labels.length) return '';
  return `<div class="said" data-said="${escapeHtml(labels.join(' '))}" data-tells="${tells}" tabindex="-1">${quotesView(detail, labels, tells)}</div>`;
}

// What the check found at a line of the note, as far as the doctor answered it in one of these ways: with its correction (used),
// or by a change of their own (edited). A correction that put a line in names none.
const foundAt = (detail, id, ...ways) => items(detail.review.check?.findings).filter(one => ways.includes(one.answered) && one.line === id);

// What was said for a line of a visit's note: the lines of the conversation it rests on, and those it was changed for.
const saidFor = (detail, line) => [line.from, ...foundAt(detail, line.id, 'used', 'edited').map(one => one.said)].flatMap(strings);

// Whether its words are AI's: as it wrote them, or those of a correction that the doctor used.
function wroteByAi(detail, line) {
  const words = JSON.stringify(line.cells || line.text);
  return line.by !== 'doctor' || [line.id, ''].some(id => foundAt(detail, id, 'used').some(one => JSON.stringify(one.fix) === words));
}

// Its place, at the line and in its open editor alike. A line that is not AI's may say something else than was said there, or
// be a correction the doctor used before the last check, which nothing here tells apart: the sentence is true of both.
const saidAt = (detail, line, tells = '') => quotesPlace(detail, saidFor(detail, line),
  tells + (wroteByAi(detail, line) ? '' : line.cells ? ' row' : ' line'));
// Under the line it stands once the doctor asked to see what was said.
const underLine = (detail, line) => (page.conversation?.saying ? saidAt(detail, line) : '');
function underRow(detail, row, columns) {
  const said = underLine(detail, row);
  return said && `<tr class="row-said"><td colspan="${columns}">${said}</td></tr>`;
}

// Above the note: how much of the visit it cannot hold. A pause was the doctor's own. A loss of no length stands where the
// recording broke off: nobody knows how much is missing.
function lostView(detail) {
  const lost = items(detail.transcript?.breaks).filter(({ why }) => why === 'lost' || why === 'unread');
  return !lost.length ? '' : `<div class="notice">${lost.map(({ why, seconds, at_ms: at }) => {
    if (why === 'lost' && !seconds) return `<p>The recording broke off at ${durationText(at * SAMPLES_PER_MS)}. What was said after that is missing.</p>`;
    const length = lengthOf(seconds);
    const not = why === 'unread' ? 'could not be written down' : `${length.startsWith('1 ') ? 'was' : 'were'} not recorded`;
    return `<p>${length} of this visit ${not}, after ${durationText(at * SAMPLES_PER_MS)}.</p>`;
  }).join('')}</div>`;
}

// The two ways from the note to what was said: under every line of it, or the whole conversation.
const sayingView = detail => (!hasTalk(detail) ? '' : '<div class="actions">'
  + button('show-said', page.conversation?.saying ? 'Hide what was said' : 'Show what was said')
  + button('in-conversation', 'The conversation', { look: 'link', data: { label: '' } }) + '</div>'
  + (page.conversation?.saying && !spokenOf(detail) ? `<div class="said" data-said="" data-tells="waits" role="status" tabindex="-1">${waitsView()}</div>` : ''));

// The whole conversation, each line with its time, its voice (drawConversation) and its sound, and each break where it was:
// what is missing stands out from a pause, which the doctor chose.
function conversationView(detail, { lines, breaks }) {
  const length = each => lengthOf(each.seconds);
  const words = { paused: each => `Paused for ${length(each)}`, unread: each => `${length(each)} could not be written down`,
    lost: each => (each.seconds ? `Not recorded for ${length(each)}` : 'The recording broke off here') };
  const before = at => breaks.filter(each => each.after === at)
    .map(each => `<li class="break${each.why === 'paused' ? '' : ' missing'}">${words[each.why]?.(each) || ''}</li>`).join('');
  return `<ul>${lines.map((line, at) => `${before(at)}<li id="said-${escapeHtml(line.label)}" tabindex="-1">`
    + `<span class="when">${saidRange(line) ? durationText(line.start_ms * SAMPLES_PER_MS) : ''}</span> <span class="who"></span> `
    + `<span class="what">${escapeHtml(text(line.text))}</span>${playView(detail, line)}</li>`).join('')}${before(lines.length)}</ul>`;
}

const CONVERSATION_PLACE = '<div class="screen"><h2 id="conversationTitle" tabindex="-1">The conversation</h2>'
  + `<p class="note">${CONVERSATION_TEXT}</p><div class="actions"><button type="button" class="button" id="conversationOpen" `
  + 'data-action="conversation" aria-controls="conversationLines"></button>'
  + '<button type="button" class="link" id="conversationBack" data-action="to-note" aria-keyshortcuts="Escape">Back to the note<span class="keys">, or press Esc</span></button></div>'
  + '<p class="form-error" id="conversationError" role="alert" hidden></p>'
  + '<div id="conversationLines" class="spoken" role="region" tabindex="0" aria-labelledby="conversationTitle"></div></div>';
const CONVERSATION_SCREENS = new Set(['note', 'choose', 'failed', 'status']);

// A part of the screen drawn again in its place, which takes the focus when it was in it: it is never lost.
function refill(place, html) {
  const held = place.contains(env.document().activeElement);
  place.innerHTML = html;
  if (held) place.focus({ preventScroll: true });
}

// Whether the doctor is in the conversation: a press in it, or a way into it, leaves the focus there.
const inConversation = () => Boolean($('#conversation')?.contains(env.document().activeElement));

// Whether the doctor is in a box of the screen, as somebody who types is.
const inBox = () => $$('#main input, #main textarea').includes(env.document().activeElement);

// Its lines, while they are there and have them in view.
function readThere() {
  const lines = inConversation() && $('#conversationLines');
  const { top, bottom } = lines ? lines.getBoundingClientRect() : {};
  return bottom > 0 && top < env.height() ? lines : null;
}

// What the doctor reads, `seen`, keeps its place in the window while something is drawn above it: what this returns, called
// then, scrolls by what it was moved. Some browsers do that by themselves, but not each, nor always; one that did leaves nothing to do.
function holdPlace(seen) {
  const top = () => seen.getBoundingClientRect().top;
  const was = seen && top();
  return () => { if (seen?.isConnected) env.scrollBy(0, top() - was); };
}

// The conversation of a visit stands below its screen, in a place that no drawing of the screen touches: what the doctor reads
// there stays where it is. Closed until they open it; gone when the screen is another's, once the note is signed, and at every
// end of the wipe list.
function drawConversation() {
  const detail = page.dictation;
  const shown = CONVERSATION_SCREENS.has(page.screen) && hasTalk(detail);
  const place = $('#conversation');
  if (place && !(shown && page.conversation)) {  // none is shown here, or it is the one of the visit that was left
    const held = place.contains(env.document().activeElement);
    place.remove();
    if (held) $('#main h1')?.focus();
  }
  if (!shown) {
    page.conversation = null;
    return;
  }
  // `saying`: it stands under the lines of the note; `open`: in its own place; `from`: the control the doctor came from
  const now = page.conversation ||= { saying: false, open: false, from: null, digest: '', lines: null, breaks: [], failed: '', drawn: '' };
  if (!place?.isConnected) {
    const made = env.document().createElement('section');
    Object.assign(made, { id: 'conversation', className: 'main conversation', innerHTML: CONVERSATION_PLACE });
    made.setAttribute('aria-labelledby', 'conversationTitle');
    made.setAttribute('tabindex', '-1');  // Safari gives a button that is pressed no focus: this place takes it (inConversation)
    $('#main').after(made);
  }
  if (now.open || $('#main [data-said]')) readConversation(detail);
  $('#conversationBack').hidden = page.screen !== 'note';
  const drawn = JSON.stringify([now.open, now.digest, now.failed, Boolean(now.lines), Boolean(detail.audio)]);
  if (now.drawn !== drawn) {
    now.drawn = drawn;
    const opener = $('#conversationOpen');
    opener.textContent = `${now.open ? 'Close' : 'Open'} the conversation`;
    opener.setAttribute('aria-expanded', String(now.open));
    $('#conversationLines').hidden = !now.open;
    refill($('#conversationLines'), !now.open ? '' : now.lines ? conversationView(detail, now) : waitsView());
  }
  // each new note tells anew who the voices are: said in place, for the doctor may be reading there
  $$('#conversationLines .who').forEach((who, at) => {
    const voice = voiceOf(detail, now.lines[at]);
    if (who.textContent !== voice) who.textContent = voice;
  });
}

// It is read once, when it is first needed here, and again only when another one was written down: its digest moved. What
// comes after the doctor went elsewhere is not drawn.
async function readConversation(detail) {
  const now = page.conversation;
  const digest = detail.transcript.machine_sha256;
  if (now.digest === digest) return;
  Object.assign(now, { digest, lines: null, breaks: [], failed: '' });
  fillQuotes();
  const stands = () => page.conversation === now && now.digest === digest;
  try {
    const answer = await api(`${API}/${detail.id}/words`, { poll: !now.open && !now.saying });  // for a finding: nobody pressed
    if (!stands()) return;
    if (answer.machine_sha256 !== digest) throw new ApiError(UNREADABLE_TEXT, -1);
    Object.assign(now, { lines: items(answer.lines), breaks: items(answer.breaks) });
  } catch (error) {
    if (!stands()) return;
    now.failed = error.message;
    announce(CONVERSATION_FAILED_TEXT);
  }
  fillQuotes();
  drawConversation();
}

// The places in the note that wait for the conversation, and nothing else of it: the doctor may be typing there. Reading in the
// note, they keep the first line that shows under the page's bar (its 80 px, dictation.css) where it is.
function fillQuotes() {
  const first = $$('#main h1, #main .finding, #main .line, #main tr[id]').find(line => line.getBoundingClientRect().bottom > 100);
  const stay = holdPlace(readThere() || first || $('#conversation'));
  for (const place of $$('#main [data-said]')) refill(place, quotesView(page.dictation, place.dataset.said.split(' '), place.dataset.tells));
  stay();
}

// The sound of a visit is its pieces, raw samples, no file: part n is piece n + 1. A line is played from the pieces it spans;
// those alone are fetched, each once as long as the screen stands.
class VisitPlayer extends Player {
  constructor(detail) {
    super(detail.id, detail.audio?.parts);
    this.turn = 0;  // a play whose pieces come after a later press, or a stop, is not started
    let end = 0;
    this.pieces = items(detail.segments).map(({ index, size }) => {
      const start = end;
      end += size / 2;
      return { part: index - 1, start, end, bytes: null, loading: null };
    });
  }

  stop() {
    this.turn += 1;
    super.stop();
  }

  fetched(piece) {
    piece.loading ||= apiBytes(`${API}/${this.dictationId}/audio?part=${piece.part}`).then(bytes => {
      const whole = bytes.length === (piece.end - piece.start) * 2;
      if (this.wiped || !whole) bytes.fill(0);
      if (!whole) throw new ApiError(OFFLINE_TEXT);  // cut short on its way
      piece.bytes = bytes;
    });
    piece.loading.catch(() => { piece.loading = null; });
    return piece.loading;
  }

  async play(from, to) {
    this.open();
    this.stop();
    const { turn } = this;
    const [first, last] = [from, to].map(time => Math.round(time * OUTPUT_RATE));
    const spans = this.pieces.filter(piece => piece.start < last && piece.end > first);
    if (!this.context || !spans.length) throw new ApiError('The recording cannot be played.');
    const failed = await Promise.all(spans.map(piece => this.fetched(piece))).then(() => null, error => error);
    if (turn !== this.turn) return;  // neither the sound nor the failure of a press that another followed
    if (failed) throw failed;
    const buffer = this.context.createBuffer(1, Math.min(last, spans.at(-1).end) - first, OUTPUT_RATE);
    const samples = buffer.getChannelData(0);
    for (const { start, end, bytes } of spans) {
      const sound = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
      for (let n = Math.max(first, start); n < Math.min(last, end); n++) samples[n - first] = sound.getInt16((n - start) * 2, true) / (FULL_SCALE + 1);
    }
    this.buffer?.getChannelData(0).fill(0);  // the line played before
    this.buffer = buffer;
    this.source = this.context.createBufferSource();
    this.source.buffer = buffer;
    this.source.connect(this.context.destination);
    this.source.start();
  }

  wipe() {
    super.wipe();
    for (const piece of this.pieces) piece.bytes?.fill(0);
    this.pieces = [];
  }
}

// A line's sound; why it could not be played is said where the doctor pressed, in the note or in the conversation.
function playLine(label, there) {
  const range = saidRange(page.conversation?.lines?.find(line => line.label === label));
  if (!range) return;
  newPlayer(page.dictation);
  page.player.play(range.from, range.to).catch(({ message }) => {
    if (there) showError('conversationError', message);
    else say(message);
  });
}

// The browser's tab says which step a visit is at, for a doctor who is in another one; never whose visit it is. These words
// alone are put before the page's title and taken away again: another sign may stand there too.
function sayStep() {
  const words = isVisit(page.dictation) && { status: $('#statusWords')?.textContent, note: STATE_LABELS.review,
    choose: STATE_LABELS.choosing, failed: STATE_LABELS.failed }[page.screen];
  const tab = words ? `${words} - ` : '';
  if (tab === page.tab) return;
  const doc = env.document();
  doc.title = tab + doc.title.replace(page.tab, '');
  page.tab = tab;
}

// What the buttons above do. Each only shows or plays what was said, so each may be pressed while a request is out (WHILE_OUT).
const CONVERSATION_ACTS = {
  'show-said': () => {
    page.conversation.saying = !page.conversation.saying;
    showReview(page.dictation);
  },
  conversation: () => {
    page.conversation.open = !page.conversation.open;
    drawConversation();
  },
  'in-conversation': (data, event) => {
    Object.assign(page.conversation, { open: true, from: event.target.closest('[data-action]') });
    drawConversation();
    // a line takes its own height only once it is near the view (dictation.css): those around the one asked for take theirs
    // before it is shown, or they would push it out of the view again
    const lines = $$('#conversationLines li');
    const at = lines.findIndex(line => line.id === `said-${data.label}`);
    for (const line of lines.slice(Math.max(0, at - 100), at + 100)) line.classList.add('near');
    focusFirst([`said-${data.label}`, 'conversationTitle']);
  },
  'to-note': () => (page.conversation.from?.isConnected ? page.conversation.from.focus() : focusFirst(['noteTitle'])),
  'conversation-again': () => {
    page.conversation.digest = '';
    drawConversation();
  },
  'play-line': (data, event) => playLine(data.label, Boolean(event.target.closest('#conversation'))),
};

// R3AP-5: whether a Finish of the dictation ``form`` records for is out, on any screen of it (by start key or id)
function finishingOf(form) {
  return Boolean(form) && page.finishingKeys instanceof Set
    && (page.finishingKeys.has(form.key) || (Boolean(form.dictationId) && page.finishingKeys.has(form.dictationId)));
}

// Whether a dictation, or a row of the list, is a visit recorded whole, doctor and patient together.
const isVisit = detail => detail?.recorded_as === 'visit';

// --- the page ---------------------------------------------------------------------------------------------------------
// `form` is the Dictate screen's one dictation (PAGE-1): {key (its start's client_key), dictationId, first (the signed
// document an addendum adds to), starting (the start in flight), startBody, discarded, recorders}; a recorder is made
// for one form and never records for another. `nav`
// counts the screens drawn by a navigation: an act's answer that arrives after the doctor went elsewhere draws nothing
// (PAGE-3). `pauses` holds the recorders whose pause is still sending (PAGE-4: no second recorder for that dictation
// until it ends). `drawnNav` is the navigation the screen in #main was drawn for, and a screen being left takes no act
// (PA-1); `signing` is what the open Sign box names - {nav, id, shown: the value the server gave with that drawing} - and
// its Sign signs that or nothing; `discarding` the same for the Discard box; `resume` holds each paused dictation's stored
// counts under its own id (PA-3).
const page = {
  fingers: new Set(),  // what holds the button down, a finger or the mouse: the take ends when the last one lets go
  shell: null, screen: '', dictation: null, dictationId: '', recorder: null, player: null,
  leaving: false, outdated: false, poll: 0, startKey: '', starting: null,
  printName: '', typedName: undefined,  // the doctor's name, and what is typed for it and not saved, on whatever screen
  chosen: '', plays: 0, onCap: null, words: [], resume: null, form: null, nav: 0, pauses: new Set(),
  late: [], drawnNav: 0, signing: null, discarding: null,
  notice: '', refused: new Map(),  // a loss to say; the dictations with a refused piece
  reads: 0, finishingKeys: new Set(),  // R3AP-2: the latest detail read; R3AP-5: the dictations whose Finish is out
  listReads: 0, listDrawn: 0,  // the latest read of the list, and the one that is drawn: an older one draws nothing any more
  discardsOut: 0, givenBack: new Set(),  // the Discards whose answer is out; C-4: forms a refused Discard gave back
  // the document's own: the open editor (keepEditor); the list of kinds shown to write it anew, '' for none; what is typed
  // in its other boxes, by their ids; the sentence in its box; the one request out for each dictation and its words (send)
  editing: null, rewriting: '', typed: {}, said: '', out: new Map(),
  aside: new Map(),  // what was typed for each dictation and not sent when its screen was left (leaveScreen, route)
  recheck: null,  // where one more check was asked for: its screen (nav) and what was read then (was), until a later reading shows
  // the note again (showReview)
  asking: null,  // the browser's question about a passkey while it is open, so that whatever ends its screen ends it too
  passkeys: '',  // the passkeys on the screen, as the server answered them
  toSign: '',  // the dictation whose signature waits for the passkey the doctor sets up
  // the practice's details as last read, null where a lost answer left it open; what is typed over them and not saved, by box
  practice: {}, details: {},
  copies: 0,  // the presses of Copy text: the last one alone reaches the clipboard
  tonesEnd: 0, lost: 0,  // until when the tones that tell of a visit's end sound; the samples it took unsent (Visit.end)
  // the visit on the screen, its start screen's too; every visit this page has recorded or opened and not let go of, by its
  // id; when a visit's button was last pressed or changed; the channel to the other tabs
  visit: null, visits: new Map(), visitPressed: -Infinity, visitTabs: null,
  conversation: null, tab: '',  // what was said on the visit on the screen (drawConversation); what stands of it in the tab's title (sayStep)
  typedOn: 0, rested: '',  // the screen on which something was typed; the visit in the doctor's own pause, and its next piece (comesBack)
};

function newForm(detail = null, first = null) {
  return { key: detail ? text(detail.client_key) : env.uuid(), dictationId: detail ? text(detail.id) : '', first,
    starting: null, startBody: null, discarded: false, recorders: new Set(),
    // what is wrong with the microphone now; what ended a take in mid-sentence; whether it is asked for only by the button
    mic: { words: '', cut: '', again: false } };
}

// What is said of the microphone stands in a box of its own: it takes no other sentence's place, and none takes its.
function sayMic(form, changes) {
  if (!form) return;
  const { words, cut, again } = Object.assign(form.mic, changes);
  const said = [...new Set([cut, cut && cut !== UNHEARD_TEXT && CUT_TEXT, words])].filter(Boolean).join(' ');
  const [box, button] = [$('#micError'), $('#micButton')];
  if (button) button.hidden = !again;
  if (!box || (box.textContent || '') === said) return;
  Object.assign(box, { textContent: said, hidden: !said });
  if (said) announce(said);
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
  const visit = parsed(data.visitJson);  // what a visit needs (dictation/visit.py page_data), or null: none is offered
  return { library: items(parsed(data.libraryJson)), lines: strings(parsed(data.linesJson)),
    visit: visit && typeof visit === 'object' && !Array.isArray(visit) ? visit : null,
    printName: typeof data.printName === 'string' ? data.printName : '',
    prerollMs: ms(data.prerollMs, 400), postrollMs: ms(data.postrollMs, 300), held: data.held === '1',
    workletUrl: typeof data.worklet === 'string' ? data.worklet : '' };
}

function showUpdateNotice() {
  page.outdated = true;
  stopPolling();
  const notice = $('#updateNotice');
  if (notice) notice.hidden = visitBusy();  // said once the visit no longer records and its sound is sent (Visit.changed)
}

function announce(words) {
  const status = $('#status');
  if (status) status.textContent = noReload(words);
}

function draw(html) {
  const main = $('#main');
  const back = focusBack(main);
  const stay = holdPlace(readThere());
  if (main) main.innerHTML = html;
  page.drawnNav = page.nav;  // the screen now drawn takes acts; one being left does not (PA-1)
  sayBox();  // R3PG-3: a loss of a screen he left is said again by every drawing - a poll's included - until he leaves this one
  hold();
  markWide();
  drawConversation();
  sayStep();
  back();
  stay();
}

// A drawing takes the focus from the control the doctor was on. This gives it back: to the same control when it is drawn
// again, with the caret where it was, else to the screen's title, so the focus is never lost.
function focusBack(main) {
  const had = env.document()?.activeElement;
  if (!had || had === main || !main?.contains?.(had)) return () => {};
  const { id, dataset, selectionStart, selectionEnd } = had;
  const same = id ? `#${id}` : dataset?.action
    ? Object.entries(dataset).map(([key, value]) => `[data-${key}=${JSON.stringify(value)}]`).join('') : 'h1';
  return () => {
    const place = $(`#main ${same}`);
    if (!place) return $('#main h1')?.focus?.();
    place.focus({ preventScroll: true });  // where the doctor was looking stays where it was
    if (id && typeof selectionStart === 'number') place.setSelectionRange?.(selectionStart, selectionEnd);
    return undefined;
  };
}

// A table wider than its box says so in words: where no scroll bar stands, as on a phone, its last columns would be missed.
function markWide() {
  for (const hint of $$('#main .wide')) {
    const box = hint.nextElementSibling;
    hint.hidden = !(box?.scrollWidth > box?.clientWidth + 1);
  }
}

function showError(id, message) {
  const element = $(`#${id}`);
  if (!element) return;
  element.textContent = noReload(message);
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
// another dictation's pause still sending is not its to end (PA-4; dictationGone ends that dictation's own), nor is the
// name the doctor is typing, which is no dictation's. With `keep` a visit still at work is spared (keepVisits).
function endAll(reason, { pauses = true, keep = false } = {}) {
  stopPolling();
  holdPings(false);
  if (page.recorder) page.recorder.end(reason);
  page.recorder = null;
  if (pauses) {
    for (const recorder of [...page.pauses, ...page.visits.values(), page.visit]) if (!keep || !recorder?.busy) recorder?.end(reason);
    page.pauses.clear();
    page.aside.clear();
    Object.assign(page, { typedName: undefined, practice: {}, details: {} });
  }
  page.form = null;
  dropVisit();
  closeActs();
  dropPlayer();
  page.dictation = null;
  page.words = [];
  Object.assign(page, { editing: null, rewriting: '', typed: {}, said: '' });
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
  recorder.pausing = (async () => {
    await null;  // recorder.pausing is set before any of the pause runs (a worklet's answer may call back at once)
    await recorder.pause(reason);
    if (!recorder.dictationId && !recorder.wiped) await form?.starting?.catch(() => {});
    await recorder.sent().catch(() => {});  // its id may have come at any point of this
  })().then(() => {
    const over = recorder.wiped;  // let go by a Discard, a refused start or microphone: nothing of it counts, nor is said
    if (recorder.dictationId && !over) {
      // what is stored, and the capture counts of every take so far (V1-D-24: Finish sends them all, not the last arm's),
      // under its own dictation: another dictation's pause ending later never overwrites it (PA-3)
      if (!(page.resume instanceof Map)) page.resume = new Map();
      page.resume.set(recorder.dictationId, { dictationId: recorder.dictationId, offset: recorder.stored.bytes / 2,
        next: recorder.stored.segments + 1, segments: recorder.stored.segments, bytes: recorder.stored.bytes,
        capture: { ...recorder.capture } });
    }
    // everything it recorded stored: the doctor told it was not reaching the server (FAIL-2) is told it did
    const kept = Boolean(recorder.dictationId) && !recorder.queue.length && !recorder.failed;
    const told = recorder.told || (unsent && kept);
    recorder.wipe();  // a segment the server refused is lost, and said; nothing is kept in memory
    page.pauses.delete(recorder);
    form?.recorders.delete(recorder);
    const here = page.screen === 'dictate' && (page.form === form || (page.form && samePause(page.form, recorder)));
    if (recorder.failed && !over && !here) tellLoss(`${recorder.failed.why} ${LEFT_LOST_TEXT}`);  // wherever they are now
    if (page.screen !== 'dictate') return;
    if (!over && here) {
      if (recorder.failed) drawStored();  // what is stored, without the piece that was lost
      else drawClock(recorder);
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
    || recorder.segmenter.open.some(segment => segment.length > 0))) || [...page.visits.values()].some(visit => visit.holds);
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
  page.aside.delete(id);
  page.visits.get(id)?.end('dictation-gone');
  if (page.dictationId === id || page.recorder?.dictationId === id) {
    const was = knownOf(id);
    endAll('dictation-gone', { pauses: false });
    page.dictationId = '';
    page.screen = 'message';  // R3AP-4: its own box says a loss kept for the screen he is on
    draw(messageView(`${either(was, 'Dictation', 'Visit')} removed`, either(was, GONE_TEXT, VISIT_GONE_TEXT)));
  } else if (page.screen === 'list') refreshList();  // its row goes too
}

function studioGone() {
  endAll('studio-off');
  page.screen = 'message';
  draw(messageView('Dictation Studio', OFF_TEXT, ''));
  tellLost();
}

function leaveScreen() {
  // a loss said on the list is said until the doctor leaves it (DR2AP-3); a screen never drawn has said nothing
  if (page.drawnNav === page.nav) page.notice = '';
  if (page.dictationId && unsent(page)) page.aside.set(page.dictationId, { editing: page.editing, typed: page.typed });
  page.nav += 1;  // an act's answer from the screen being left draws nothing (PAGE-3), and the screen takes no act (PA-1)
  stopPolling();
  dropPlayer();
  Object.assign(page, { editing: null, rewriting: '', typed: {}, said: '', conversation: null });
  hold();
  // a box asked on the screen being left closes: its Sign or its Discard would act on whatever is drawn next (PA-8)
  closeActs();
  quietRecorder('left-screen');
  leaveVisit();
  if (['dictate', 'passkeys', 'visit'].includes(page.screen)) clearTyped();
  page.form = null;
  page.screen = '';
}

function go(hash) {
  const now = env.hash();
  if (now === hash || (hash === '' && now === '#')) route();
  else env.setHash(hash);
}

async function route() {
  const hash = env.hash();
  if (idle.gone || visitHolds(hash)) return undefined;
  leaveScreen();
  const match = /^#(d|add)\/([0-9a-f-]{36})$/.exec(hash);  // a dictation, or an addendum to that signed one
  if (hash === '#new') return showDictate(null);
  if (hash === VISIT_PATH && page.shell.visit?.open) return showVisitStart();
  if (hash === PRACTICE_PATH) return showPractice();
  if (hash === PASSKEYS_PATH) return showPasskeys();
  if (match && UUID.test(match[2])) {
    const nav = page.nav;
    const id = match[2];
    Object.assign(page, page.aside.get(id));  // what the doctor had typed here and not sent is in its boxes again
    page.aside.delete(id);
    await openDictation(id, { adding: match[1] === 'add' });
    // opened again while a request about it is out: said, and drawn again when it is answered (send, discardDictation)
    if (page.nav === nav && STAYS_DRAWN.has(page.screen)) waits(id);
    return undefined;
  }
  return showList();
}

// Whether the practice must keep all its records: every read tells it, for a hold may be set while the page is open.
function heldNow(answer) {
  if (page.shell) page.shell.held = answer.held === true;
  return answer;
}

// `again`: read by itself after it could not be read, while the message of that still stands.
async function showList(again = false) {
  const nav = page.nav;
  const stands = again ? 'message' : 'list';
  const read = page.listReads += 1;
  page.screen = stands;
  page.dictationId = '';
  try {
    const data = heldNow(await api(API, { poll: again }));
    if (page.screen !== stands || (again && page.nav !== nav) || read < page.listDrawn) return;
    Object.assign(page, { screen: 'list', listDrawn: read });
    draw(listView(data));
    if (page.notice) showError('listError', page.notice);
    if (items(data.dictations).some(row => row.state === 'transcribing' || row.state === 'writing')) listAgain(POLL_MS);
  } catch (error) {
    // PG2-6: a list read the doctor has left (Back to his recording) draws nothing over the screen he is on
    if (page.nav === nav && page.screen === stands && read > page.listDrawn && error.status !== 401 && error.status !== 404) {
      page.screen = 'message';  // R3PG-2: its own box says a loss that arrives while it shows (never the hidden region only)
      const all = [...page.visits.values()].filter(visit => visit.busy);
      const busy = all.find(({ state }) => state !== 'discarding') || all[0];
      if (!busy) drawUnread('Your dictations', error, 'list');
      else if (!again) {
        const why = error.status ? error.message.replace(RELOAD, '').trim() : 'the server could not be reached.';
        const back = button('open', 'Back to the visit', { data: { id: busy.dictationId } });
        const here = busy.state === 'discarding' ? VISIT_STAYS_TEXT : VISIT_HERE_TEXT;
        draw(messageView('Your dictations', `${LIST_AWAY_TEXT} ${why} ${here}`, back));
      }
      if (busy && (retryable(error) || error.message === UNREADABLE_TEXT)) page.poll = env.setTimeout(() => showList(true), POLL_MS * 4);
    }
  }
}

async function refreshList() {
  const read = page.listReads += 1;
  try {
    const data = heldNow(await api(API, { poll: true }));
    if (page.screen !== 'list' || read < page.listDrawn) return;
    page.listDrawn = read;
    draw(listView(data));
    if (page.notice) showError('listError', page.notice);
    if (items(data.dictations).some(row => row.state === 'transcribing' || row.state === 'writing')) listAgain(POLL_MS);
  } catch (error) {
    // the list stands; a 401 has already ended the page
    if (page.screen === 'list' && retryable(error)) listAgain(POLL_MS * 4);
  }
}

// The list on the screen is read again by itself, one read after another however many ask for it.
function listAgain(after) {
  stopPolling();
  page.poll = env.setTimeout(() => { if (page.screen === 'list') refreshList(); }, after);
}

// The screens on which a dictation that could not be read again stays as it was drawn, with why said in its box.
const STAYS_DRAWN = new Set(['note', 'words', 'choose', 'failed']);

// How a dictation stands, as one text: another one once it is in another state or its document is another drawing.
const standing = detail => [detail?.state, detail?.review?.draft, detail?.review?.revision].join(' ');

// `adding`: the Dictate screen is drawn for an addendum to it, once it is signed. `free`: a visit no other tab held any more
// when this read of it began.
async function openDictation(id, { poll = false, adding = false, free = false } = {}) {
  const nav = page.nav;
  page.dictationId = id;
  const read = page.reads = (page.reads || 0) + 1;  // R3AP-2: a later read of the page's makes this one draw nothing
  const here = page.visits.get(id);
  if (here?.holds) showKnown(here);  // however slow the server is
  let detail;
  try {
    detail = await api(`${API}/${id}`, { poll, giveUp: Boolean(here) || page.screen === 'visit' });  // also after its Finish
  } catch (error) {
    // a later screen or read stands, and so does what a page says whose sign-in is over (keepVisits)
    if (page.nav !== nav || read !== page.reads || idle.gone || error.status === 401 || error.status === 404) return;
    const stays = STAYS_DRAWN.has(page.screen) && page.dictation?.id === id;
    if (stays && !poll) say(error.message);
    if ((stays || (poll && page.screen === 'status')) && (retryable(error) || error.message === UNREADABLE_TEXT)) {
      stopPolling();
      // PG2-10: a read that could not reach the server keeps the screen; the next one goes after a longer wait
      page.poll = env.setTimeout(() => {
        if (page.dictationId === id && (page.screen === 'status' || STAYS_DRAWN.has(page.screen))) openDictation(id, { poll: true });
      }, POLL_MS * 4);
      return;
    }
    if (stays) return;
    const known = page.visits.get(id);
    if (known && (retryable(error) || error.message === UNREADABLE_TEXT || (known.holds && isClientOutdated(error.status, error.data)))) {
      if (page.visit !== known) showKnown(known);
      return;
    }
    page.screen = 'message';  // DR2AP-7: an act's refusal said after this read lands in this screen's own box
    const as = text(knownOf(id).recorded_as);
    drawUnread(as === 'visit' ? 'Visit' : 'Dictation', error, adding ? 'add' : 'open', { id, as });
    return;
  }
  if (page.nav !== nav || page.dictationId !== id || read !== page.reads) return;  // elsewhere, or read again since
  if (adding && detail.document) return showDictate(null, heldNow(detail).document);
  const state = detail.state;
  // a read nobody asked for never redraws a box being typed in: the words', or an open editor's whose Save was not sent
  if (poll && (page.screen === 'words' ? state === 'transcribed' : state === 'review' && page.screen === 'note' && page.editing && !page.editing.sent)) return;
  // what was said of the dictation is not said once it stands otherwise: an act whose answer was lost was carried out
  if (standing(detail) !== standing(page.dictation) || !STAYS_DRAWN.has(page.screen)) page.said = '';
  const keeps = page.dictation?.held === detail.held;
  page.dictation = heldNow(detail);
  keepTyped(detail);
  if (state === 'recording') return isVisit(detail) ? showVisit(detail, free) : showDictate(detail);
  if (!page.visits.get(id)?.holds) page.visits.get(id)?.end('finished elsewhere');
  if (page.visit) dropVisit();  // shown before it was read
  quietRecorder('left-screen');  // a screen of this dictation, never with a recorder armed (PAGE-3)
  page.form = null;
  if (state === 'review' && detail.review) return showReview(detail);
  if (state === 'transcribed' && !isVisit(detail)) return showWords(detail);
  if (!isVisit(detail) || state === 'signed') dropPlayer();  // a visit is played beside its other screens too
  if (state === 'transcribing' || state === 'writing') {
    const { steps, now } = stepsOf(detail);
    const words = state === 'writing' || isVisit(detail) ? steps[now] : 'Transcribing';
    // a poll that finds the same step leaves the screen as drawn, so a refused Discard stays shown
    const step = page.screen === 'status' && $('#statusWords')?.textContent === words;
    const redraw = !(poll && step && keeps && Boolean($('#statusPaused')) === paused(detail));
    page.screen = 'status';  // set before the drawing, which says a kept loss in this screen's own box (R3PG-3)
    if (redraw) draw(statusView(detail, words));
    if (!step) {
      page.statusSaid = null;  // P5-PG-2 of round 5: a refusal of this step is said again by its new drawing
      announce(words);
    } else if (redraw && page.statusSaid?.nav === page.nav) showError('statusError', page.statusSaid.words);
    page.poll = env.setTimeout(() => { if (page.dictationId === id && page.screen === 'status') openDictation(id, { poll: true }); }, POLL_MS);
    return;
  }
  if (state === 'signed') closeActs();  // a box to sign or to discard it would say what is not so
  // anything else needs the doctor: a failed dictation, or one in review whose document this release cannot read
  page.screen = { signed: 'signed', choosing: 'choose' }[state] || 'failed';
  draw({ signed: signedView, choosing: chooseView }[state]?.(detail) || failedView(detail));
  announce(page.screen === 'failed' ? STATE_LABELS.failed : STATE_LABELS[state]);
}

// --- A visit: recording it ---------------------------------------------------------------------------------------------
// The doctor lays this device between themself and the patient, presses Start once, and both talk for up to an hour. One
// recorder holds the visit over all its takes (a take lasts from Start or Resume to Pause, a loss or the limit), so its
// pieces wait in one queue and go in their order, and a lost connection stops nothing. Nothing is recorded before the
// server has the visit, nor after Pause; and nothing ends the recording without being told at once, by the sign, the
// page's title and three tones. After a loss the same microphone goes on by itself within a minute; after anything else
// only the doctor's Resume does. Lengths are counted by the clock of the wall: timers and the audio's own clock may stand
// still with a sleeping device.
const RUNNING = new Set(['opening', 'recording', 'lost']);  // the microphone is on or asked for, and Pause is the button
const ATTENDED = new Set(['sending', 'discarding']);  // its Finish or its Discard is seen to by the page: there is no button
const counted = (count, unit) => `${count} ${unit}${count === 1 ? '' : 's'}`;
const minutesText = count => counted(count, 'minute');
const lastText = count => `the last ${count === 1 ? 'minute' : minutesText(count)}`;
const minutesIn = samples => Math.max(1, Math.ceil(samples / OUTPUT_RATE / 60));
const decibels = power => 10 * Math.log10(1 + power);

class Visit extends Recorder {
  constructor(detail = null) {
    const { offset, next } = storedOf(detail);
    super({ dictationId: text(detail?.id), startOffset: offset, nextIndex: next, prerollMs: 0, postrollMs: 0,
      workletUrl: page.shell.workletUrl, startKey: text(detail?.client_key) || env.uuid() });
    const { seconds: longest, pieces } = page.shell.visit;
    this.segmenter.maxSegments = pieces;
    Object.assign(this, {
      capSamples: longest * OUTPUT_RATE, send: (...piece) => this.sendPiece(...piece), onChange: () => this.changed(),
      // '' on the start screen, then a sign's (VISIT_SIGNS), or 'sending' once Finish is pressed; why; whether the doctor
      // chose that it stands still; since when it is so
      state: '', why: '', chosen: false, since: 0,
      came: 0, heard: 0,  // when the microphone last gave anything, and when the last sound came that was kept, no zeros
      due: 0,  // when the sound of the take that runs was due by what came of it, 0 before its first
      lostAt: 0, asked: 0,  // when a loss began, and when the microphone was last asked for again
      // since when nothing is recorded, and why, for the first piece of the next take; what that says of the take that
      // runs; how much was lost so far, in milliseconds
      gapFrom: 0, reason: 'lost', gap: '', missed: 0,
      level: 0, power: 0, counted: 0, levels: [], askedAt: 0,  // how loud it is, by the second; when the silence was asked about
      ticked: 0, late: false, timer: 0, wasBusy: false,
      device: null, asking: null, ending: null,  // the microphone it began with; the ask for one, the end of a take under way
      engine: null, toned: 0, loud: false, soundless: false,  // what makes the tones; the last of them
      wake: null, dark: false,  // the screen kept on, or that this device does not
      leaving: null, left: false, linesDrawn: '',  // the address the doctor asked for while it records; that they do leave
      starting: false, discardPending: null,  // whether its Start is out; what comes of its Discard (discardDictation)
      detail, looking: false,  // what the server last said of it; whether another tab's hold on it is being asked about
    });
    // what a page now gone recorded and never sent was lost: it counts from the last sound the server has, or from the start
    if (detail) this.gapFrom = env.wall() - 1000 * (Number(timesOf(detail).last_sound_ago) || 0);
  }

  // A microphone given once nobody waits for it any more is let go (Recorder.arm).
  get pausing() {
    return Boolean(this.state) && !RUNNING.has(this.state);
  }

  // Whether something of it would be lost with this page; and whether it is still at work, which one whose piece the
  // server refused is only in its Discard: the usual sign-out comes then.
  get holds() {
    return !this.wiped && (RUNNING.has(this.state) || ATTENDED.has(this.state) || this.queue.length + this.segmenter.open.length > 0);
  }

  get busy() {
    return this.holds && (!this.failed || this.state === 'discarding');
  }

  get wentOn() {
    return WENT_ON.has(this.failed?.why);
  }

  get still() {
    return ['lost', 'paused', 'full', 'refused'].includes(this.state);
  }

  get waiting() {
    return minutesIn(this.queue.reduce((sum, piece) => sum + piece.samples, 0));
  }

  // What this page alone has of it, in samples.
  get unsent() {
    return [...this.queue, ...this.segmenter.open].reduce((sum, { samples, length }) => sum + (samples ?? length), 0);
  }

  get sign() {
    if (idle.kept) return `${this.still && !this.chosen ? 'Not recording. ' : ''}${signInAgain()}`;
    return this.state !== 'sending' ? text(VISIT_SIGNS[this.state]) : `Sending ${lastText(this.waiting)}. Keep this page open.`;
  }

  // How much another tab has recorded by now is not known here.
  get clock() {
    return this.state === 'elsewhere' ? '' : `${durationText(this.offset)} of ${durationText(this.capSamples)}`;
  }

  // The wait for another try ends early with a new sign-in (goOn).
  rest(...tries) {
    return Promise.race([super.rest(...tries), new Promise(go => { this.hurry = go; })]);
  }

  // A piece goes only once the answer to its visit's Discard is known, if it is still to go then.
  async sendPiece(id, piece, key) {
    await this.discardPending;
    if (this.wiped) throw new ApiError(GONE_TEXT, 404);
    return sendSegment(id, piece, key, true);
  }

  // The first piece of a take says how long nothing was recorded before it, and why; of the first take only what was lost.
  collect() {
    for (const piece of this.segmenter.sealed) if (piece.presses.length) piece.gap = this.gap;
    super.collect();
  }

  // An audio thread that stands still, as in a telephone's call, never reports the take's end: it ends at its last sound.
  async ask(...cut) {
    await super.ask(...cut);
    if (!this.stopped) this.segmenter.noteEnd({ first: -1, release: this.offset, samples: this.segmenter.open.length });
  }

  // The microphone, for Start and Resume, or asked for again after a loss: then only the same one goes on by itself. One
  // ask at a time, for a browser may hold one back until its page is in front, and answers it then.
  async open(same = false) {
    await this.ending;
    while (this.asking) await this.asking.catch(() => {});
    if (this.pausing) return;
    this.stopped = '';
    this.microphone = same ? { ...MICROPHONE, deviceId: { exact: this.device[0] } } : MICROPHONE;
    this.asking = this.arm();
    try {
      await this.asking;
    } finally {
      this.asking = null;
    }
    const { deviceId, groupId } = this.tracks[0]?.getSettings?.() || {};
    const device = [deviceId, groupId, this.tracks[0]?.label];
    if (!same) this.device = device;
    else if (String(device) !== String(this.device)) this.releaseMic();
  }

  // A microphone that ends is lost at once; one muted, or an engine that stands still, if it still is a second later.
  watch(context) {
    const gone = () => { if (this.context === context) this.lose(MIC_LOST_TEXT); };
    const look = () => env.setTimeout(() => {
      if (this.state !== 'lost' && (this.muted || context.state !== 'running')) gone();
    }, HOLE_MS);
    for (const track of this.tracks) {
      track.addEventListener?.('ended', gone);
      track.addEventListener?.('mute', look);
    }
    context.addEventListener?.('statechange', look);
    if (this.tracks.some(track => track.readyState === 'ended')) gone();
  }

  handle(event) {
    // the audio thread counts zeros too that are not kept here (receive)
    super.handle(event.type === 'take-end' ? { ...event, release: Math.min(event.release, this.offset) } : event);
    if (event.type === 'ring-full' && this.dictationId && RUNNING.has(this.state)) this.press();
    if (event.type === 'stopped' && ['cap', 'full'].includes(event.reason)) this.turn('full');
  }

  // The sound is stored before anything is drawn or told of it. A take begins with a sound: zeros before it are not kept,
  // nor is anything after a break too long to go on by itself.
  receive(message) {
    const audio = message?.audio;
    let loud = false;
    let kept = message;
    if (!this.wiped && audio?.length) {
      const at = message.at ?? env.wall();
      this.lapsed();
      if (this.due && at - this.due >= HOLE_MS) this.broke(at);
      loud = audio.some(Boolean);
      this.came = at;
      if (this.due || (loud && this.held)) {
        if (loud) this.heard = at;
        this.hears(audio, at);
      } else {
        audio.fill(0);
        kept = { events: message.events };
      }
    }
    super.receive(kept);
    if (!loud || !this.held || this.state === 'recording') return;
    this.turn('recording');
    tellTabs(this.dictationId, true);
  }

  // What is known of a sound as it is stored: when the next is due, how loud it is, and, of a take's first, what was not
  // recorded before it, in whole seconds: what is over of a loss is told with the next gap, so many small ones add up.
  hears(audio, at) {
    const due = this.due ? Math.min(at, this.due + audio.length / SAMPLES_PER_MS) : at;  // one that came late hides no break
    if (!this.due) {
      const lasted = this.gapFrom && Math.max(1000, at - this.gapFrom);
      const gone = Math.min(99999, Math.floor((lasted + this.missed % 1000) / 1000));
      this.gap = gone ? `${this.reason}:${gone}` : '';
      if (this.reason === 'lost') this.missed += lasted;
    }
    const power = audio.reduce((sum, sample) => sum + sample * sample, 0);
    Object.assign(this, { due, level: decibels(power / audio.length), power: this.power + power, counted: this.counted + audio.length });
    if (this.counted >= OUTPUT_RATE) {
      // the page's own tone is nobody's voice
      if (at - this.toned > 2000) this.levels = [...this.levels.slice(1 - LEVELS), decibels(this.power / this.counted)];
      Object.assign(this, { power: 0, counted: 0 });
    }
  }

  // A second or more of the sound is missing: this device slept, its audio stood still, or it was too busy to hear all of
  // it. What came before is a take of its own and what follows is another, unless the break was so long that nobody may
  // still know that it records.
  broke(at) {
    const gone = at - this.due;
    this.segmenter.noteEnd({ first: -1, release: this.offset, samples: 1 });
    this.segmenter.sealAll();
    this.collect();
    Object.assign(this, { gapFrom: this.due, reason: 'lost', due: 0, level: 0 });
    if (gone < LOSS_MS) {
      this.segmenter.noteStart({ first: this.offset, press: this.offset, preroll: 0 });
      if (gone >= QUIET_MS) this.beep(true);
    } else if (RUNNING.has(this.state)) {
      this.halt('paused', `Nothing was recorded for ${minutesText(Math.round(gone / 60000))}: this device was asleep, or something else had its microphone.`);
    }
  }

  // The take ends: what was said is kept and sent, the microphone is let go, and nothing opens one again by itself but the
  // end of a loss.
  halt(state, why = '', chosen = false) {
    if (state === 'lost' && this.state !== 'lost') this.lostAt = this.state === 'recording' ? this.came : this.since;
    this.turn(state, why, chosen);
    this.ending = (async () => {
      await this.ask('cut', state, STOP_WAIT_MS);
      this.segmenter.sealAll();
      this.collect();
      this.releaseMic();
      // a minute of zeros at the end of a take was no sound of the visit's
      if (this.due) Object.assign(this, { gapFrom: this.came - this.heard < LOSS_MS ? this.came : this.heard,
        reason: chosen ? 'paused' : 'lost', due: 0 });
    })();
  }

  // No sound comes, and nobody pressed Pause. Before the first sound of a take, what is lost began with its press, or with
  // the loss before it.
  lose(why) {
    const { state } = this;
    if (!state) this.releaseMic();  // the start is not answered yet: told once it is
    if (!RUNNING.has(state)) return;
    if (state === 'opening' && !(this.gapFrom && this.reason === 'lost')) Object.assign(this, { gapFrom: this.since, reason: 'lost' });
    this.halt('lost', why);
    if (state !== 'lost') this.again();
  }

  // The minute is over in which it goes on by itself: a pause. The ask for the microphone and the first sound of one both
  // look, for on a device that wakes from its sleep either may come first.
  lapsed() {
    const from = { opening: this.since, lost: this.lostAt }[this.state];
    if (!from || env.wall() - from < LOSS_MS) return false;
    if (this.state === 'opening') this.lose(MIC_SILENT_TEXT);
    else this.halt('paused', this.why);
    return true;
  }

  // After a loss: at once, when a device comes or goes, when the page is shown again, and every five seconds, for nothing
  // tells that something else let go of the microphone.
  async again() {
    if (this.state !== 'lost' || this.lapsed() || this.asking || !this.device?.[0]) return;
    this.asked = env.wall();
    await this.open(true).catch(() => {});
  }

  shown() {
    this.keepAwake(true);  // the browser let the screen go with the page
    this.again();
    // while the page stood still the visit may have gone on elsewhere, and no word of it have come through
    if (page.visit === this && !this.holds) openDictation(this.dictationId, { poll: true });
  }

  // What the visit does now, told by the sign, the page's title and, where it stands still and nobody chose it, aloud.
  turn(state, why = '', chosen = false) {
    const { state: was } = this;
    if (state === was && why === this.why) return;
    const now = env.wall();
    Object.assign(this, { state, why, chosen });
    if (state !== was) {
      Object.assign(this, { since: now, askedAt: 0, levels: [] });
      // a press meant for the button that stood there is none of the one in its place
      if (RUNNING.has(state) !== RUNNING.has(was)) page.visitPressed = env.now();
      if (chosen) this.toned = now;
      else if (this.still && was !== 'lost') this.beep(true);
    }
    this.stand();
    this.changed();
  }

  // On the screen and said to a screen reader as it now stands, and looked after by the second.
  stand() {
    this.draw();
    announce([this.sign, !idle.kept && this.why].filter(Boolean).join('. '));
    this.run();
  }

  changed() {
    if (this.failed && !this.wiped && this.state !== 'refused' && !ATTENDED.has(this.state)) this.refused();
    const { busy } = this;
    if (busy !== this.wasBusy) {
      this.claim(busy).catch(() => {});  // a browser without locks: as if this were its only tab
      $('.topbar')?.classList.toggle('busy', visitBusy());  // no link leads out of the page meanwhile (dictation.css)
    }
    if (this.wasBusy && !busy) {  // the usual sign-out goes on from what the server says, and a notice held back is shown
      checkSession();
      if (page.outdated) showUpdateNotice();
    }
    this.wasBusy = busy;
    // nothing would be lost with it any more: the question before it is left goes away
    if (this.leaving !== null && !this.holds && !this.wiped) Object.assign(this, { leaving: null }).draw();
    this.show();
  }

  // While it is at work here, no other tab of this browser goes on with it (elsewhere): a lock of the browser's own, which
  // goes with the page, however that ends. What lets go of it is made with the asking: the browser may give it later.
  async claim(on) {
    this.letGo?.();
    const over = new Promise(resolve => { this.letGo = resolve; });
    if (on) await env.locks().request(`${VISIT_CHANNEL}:${this.dictationId}`, () => over);
  }

  // Open in another tab: once that one has let go of it, it is read anew.
  async lookAgain() {
    if (this.looking) return;
    this.looking = true;
    const free = !await elsewhere(this.dictationId);
    if (free && page.visit === this && page.screen === 'visit') await openDictation(this.dictationId, { poll: true, free: true });
    this.looking = false;
  }

  // The server refuses a piece for good: nothing more of the visit can be sent. What waits stays while its screen does, and
  // nothing said of it asks for a reload, which would lose it.
  refused() {
    const why = WENT_ON.get(this.failed.why) ?? this.failed.why.replace(RELOAD, '').trim();
    if (page.visit === this) this.halt('refused', why);
    else {
      tellLoss(`${why} ${VISIT_LOST_TEXT}`);
      this.end('refused');
    }
  }

  run() {
    env.clearTimeout(this.timer);
    this.ticked = env.wall();
    this.timer = env.setTimeout(() => this.tick(), 1000);
  }

  // Once a second. A tick that comes late, after a sleep or on a page that was held up, may stand before the sound of
  // meanwhile: only the next one judges a silence.
  tick() {
    const now = env.wall();
    const sure = this.late || now - this.ticked < 2500;
    this.late = !sure;
    const { state } = this;
    if (RUNNING.has(state) && this.queue.length >= MOST_WAITING) this.halt('paused', HOUR_WAITS_TEXT);
    else if (state === 'opening' && now - this.since >= SOUND_WAIT_MS) this.lose(MIC_SILENT_TEXT);
    else if (state === 'lost' && now - this.asked >= ASK_AGAIN_MS) this.again();
    else if (state === 'recording' && sure && now - this.came >= QUIET_MS) this.lose(MIC_SILENT_TEXT);
    else if (state === 'recording' && sure && now - this.heard >= LOSS_MS) this.halt('paused', MIC_SILENT_TEXT);
    else if (state === 'recording') this.listenFor(now);
    else if (state === 'elsewhere') this.lookAgain();
    const waits = idle.kept && ATTENDED.has(this.state);  // nobody may be there to sign in for the rest of it
    const every = this.still && !this.chosen && now - this.since < ALARM_MS ? ALARM_EVERY_MS : REMIND_EVERY_MS;
    const woken = this.soundless && this.engine?.state === 'running';  // the tone before found the engine asleep, and woke it
    if ((this.still || waits) && page.visit === this && (woken || now - this.toned >= every)) {
      this.beep(woken ? this.loud : every === ALARM_EVERY_MS);
    }
    // a visit that records, or is being sent after Finish, keeps its sign-in; one in a pause does not
    if ((RUNNING.has(this.state) || this.state === 'sending') && now - idle.lastPing >= ACTIVITY_EVERY_MS) sendActivity();
    this.show();
    if (!this.wiped && (page.visit === this || this.busy)) this.run();
  }

  // Five minutes with no voice in them are asked about; a voice or a press is the answer.
  listenFor(now) {
    const voice = Math.max(...this.levels) - Math.min(...this.levels) >= VOICE_DB;
    if (this.askedAt && voice) this.here();
    else if (this.askedAt && now - this.askedAt >= ANSWER_MS) this.halt('paused', NOBODY_TEXT);
    else if (!this.askedAt && !voice && this.levels.length >= LEVELS) {
      this.askedAt = now;
      this.beep(false);
      this.draw();
    }
  }

  here() {
    Object.assign(this, { askedAt: 0, levels: [] });
    this.draw();
  }

  // Three clear tones, or one soft one, from the engine a press of the doctor's opened: without a press a browser gives
  // none, and the page says so.
  beep(loud) {
    Object.assign(this, { toned: env.wall(), loud });
    this.openEngine();
    this.soundless = this.engine?.state !== 'running';
    for (let tone = 0; !this.soundless && tone < (loud ? 3 : 1); tone++) {
      const [oscillator, gain] = [this.engine.createOscillator(), this.engine.createGain()];
      oscillator.frequency.value = loud ? 880 : 440;
      gain.gain.value = loud ? 0.3 : 0.08;
      oscillator.connect(gain);
      gain.connect(this.engine.destination);
      const at = this.engine.currentTime + tone * 0.3;
      oscillator.start(at);
      oscillator.stop(at + 0.2);
    }
  }

  openEngine() {
    const Context = env.AudioContext();
    if (!this.engine && typeof Context === 'function') this.engine = new Context();
    if (this.engine?.state !== 'running') this.engine?.resume?.()?.catch?.(() => {});
  }

  closeEngine() {
    const { engine } = this;
    this.engine = null;
    afterTones(() => engine?.close?.()?.catch?.(() => {}));
  }

  // The screen stays on, where the browser offers it, as long as the visit needs the page: a telephone puts a page behind
  // its lock to sleep, with the tones of a pause and with what is still to be sent. `anew`: asked for once more.
  keepAwake(anew = false) {
    const on = this.busy || (!this.wiped && this.still && page.visit === this);
    if (on === Boolean(this.wake) && !anew) return;
    this.wake?.then(lock => lock?.release?.()).catch(() => {});
    this.wake = on ? Promise.resolve(env.wakeLock()?.request?.('screen')).catch(() => null) : null;
    this.wake?.then(lock => { this.dark = !lock; });
  }

  // An end that no press on this page brought is told like any loss, by three tones, the page's title (dropVisit) and to a
  // screen reader: while it records or its Start is out, and where it takes sound that was not sent (lostText). A Discard
  // asked for that.
  end(reason) {
    const lost = reason === 'dictation-gone' || this.state === 'discarding' ? 0 : this.unsent;
    if (!this.wiped && (lost || this.starting || RUNNING.has(this.state)) && UNASKED_ENDS.includes(reason)) {
      this.beep(true);
      page.tonesEnd = env.now() + TONES_MS;
      page.lost += lost;
      announce('Not recording');
    }
    super.end(reason);
  }

  wipe() {
    super.wipe();
    this.detail = null;
    env.clearTimeout(this.timer);
    this.closeEngine();
    page.visits.delete(this.dictationId);
    this.changed();
  }

  draw() {
    if (page.visit !== this) return;
    titled({ recording: 'Recording', sending: idle.kept ? 'Not sent' : '', elsewhere: '' }[this.state] ?? 'Not recording');
    if (idle.kept) drawAlone(this.sign, 'paused', `href="/login/?next=${PAGE_PATH}" target="_blank" rel="noopener"`, 'Sign in');
    else draw(visitView(this, page.dictation));
  }

  // What changes while the screen stands: the sign, the clock, the level, and the lines beneath them.
  show() {
    this.keepAwake();
    if (page.visit !== this || !this.state) return;
    for (const [id, words] of [['visitSign', this.sign], ['clock', this.clock], ['visitLast', lastLine(this, page.dictation)]]) {
      const place = $(`#${id}`);
      if (place && place.textContent !== words) place.textContent = words;
    }
    const level = $('#visitLevel');
    if (level) level.value = this.level;
    const lines = visitLines(this, page.dictation);
    const place = $('#visitLines');
    if (place && lines !== this.linesDrawn) place.innerHTML = this.linesDrawn = lines;
  }
}

const visitBusy = () => [...page.visits.values()].some(visit => visit.busy);
// None records, nor did a moment ago: a pause during a long loss of the connection must still end by Resume.
const visitsRest = () => [...page.visits.values()].every(visit => !RUNNING.has(visit.state)
  && env.wall() - visit.since >= DEFAULT_IDLE_SECONDS * 1000);

// The sign-in is over while a visit still has sound to send: that sound stays, in this page's memory alone, for the same
// doctor's next sign-in. Everything else goes as at every such end, and the page says one sentence, with no name in it, over a
// link that signs in beside this page: any other way out of it would let go of the sound.
// The take ends too: nobody could pause it on such a page. A Discard that is not answered yet goes out again then.
function keepVisits() {
  // one that is lost with nothing left to send ends as it stands, and is heard (Visit.end)
  for (const visit of page.visits.values()) if (RUNNING.has(visit.state) && !visit.unsent) visit.end('signed-out');
  const kept = [...page.visits.values()].filter(visit => visit.busy);
  if (!kept.length) return false;
  for (const visit of kept) if (RUNNING.has(visit.state)) visit.halt('paused', SIGN_IN_OVER_TEXT);
  const shown = kept.includes(page.visit) ? page.visit : kept[0];
  Object.assign(idle, { gone: true, kept: env.wall() });
  endAll('signed-out', { keep: true });
  Object.assign(page, { dictationId: '', visit: shown });
  shown.draw();
  if (ATTENDED.has(shown.state)) shown.beep(true);  // one paused has its own tones
  scheduleIdle();
  return true;
}

// The whole of a page whose end left something to say of a visit: one sentence and a link.
function drawAlone(words, look, link, name) {
  draw(`<section class="screen visit"><h1 id="visitSign" class="visit-sign ${look}" tabindex="-1">${words}</h1>`
    + `<p><a class="button primary" ${link}>${name}</a></p></section>`);
  $('#visitSign')?.focus?.();  // endAll emptied the screen, and the focus went with it: from here the next Tab is the link
  announce(words);
}

function signInAgain() {
  const count = [...page.visits.values()].reduce((sum, visit) => sum + (visit.state === 'discarding' ? 0 : visit.waiting), 0);
  return `Sign in again in another tab, then come back to this one: ${!count ? 'the visit you discarded is deleted'
    : `${lastText(count)} ${count === 1 ? 'is' : 'are'} sent`} from here.`;
}

// Signed in again. Whose sign-in it is, the list of their dictations tells: a visit that is not in it is another doctor's,
// or was discarded elsewhere, and is wiped, and with none left the page goes too. Only one that a list cut at its end may
// have left out is asked for by its number, which the server would write down as another doctor's look at it. The same
// doctor's goes on where it was, and what waits is sent at once: they may be in the tab they signed in in, which can do
// nothing for the visit before (elsewhere).
async function goOn(data) {
  const known = [...page.visits.keys()];
  const ask = path => api(path, { poll: true, giveUp: true, asks: true });
  let own = [];  // of a person without Dictation, a 404
  try {
    const { dictations, more } = await ask(API);
    own = items(dictations).map(({ id }) => id);
    // the ones not signed yet stand first: a list that ends in a signed one has them all
    const cut = more && items(dictations).at(-1)?.state !== 'signed';
    for (const id of cut ? known.filter(each => !own.includes(each)) : []) {
      await ask(`${API}/${id}`).then(() => own.push(id), error => { if (error.status !== 404) throw error; });
    }
  } catch (error) {
    // with nothing unsent here no name stays on the screen for somebody nobody knows
    if (visitBusy()) {
      if (![404, 409].includes(error.status)) return;  // not known yet: the next ping asks again
      if (error.status === 409) own = known;  // a page older than CPT Studio is told nothing, and its sound is taken all the same
    }
  }
  for (const id of known) if (!own.includes(id)) page.visits.get(id)?.end('signed-out');
  const { kept } = idle;
  idle.gone = idle.kept = false;
  if (!page.visits.size) {
    leaveSignedOut('expired');
    return;
  }
  Object.assign(idle, { session: data.session, idleEnd: 0, capEnd: 0 });
  applySessionAnswer(data, true);
  for (const visit of page.visits.values()) {
    visit.retries = 0;
    visit.hurry?.();
  }
  if (kept || page.visit?.wiped) {  // or the one on the screen is no longer there
    dropVisit();
    route();
  }
  tellLost();  // of one beside them that the end of the sign-in took
}

// What an end that nobody pressed for here took of a visit before it was sent (Visit.end), said once.
function lostText() {
  const { lost } = page;
  const count = minutesIn(lost);
  page.lost = 0;
  return lost && (count === 1 ? 'The last minute of a visit was not sent, and is lost.'
    : `The last ${minutesText(count)} of a visit were not sent, and are lost.`);
}

function tellLost() {
  const lost = lostText();
  if (lost) tellLoss(lost);
}

// The page goes, once the last tone is over: to the sign-in, or to the new password. Where sound of a visit was lost with
// it, it stays, emptied, and says so: whoever was away, or at another tab, would never know.
function leaveFor(address, name) {
  page.leaving = true;
  const lost = lostText();
  if (!lost) {
    afterTones(() => env.assign(address));
    return;
  }
  idle.gone = true;  // where a new password is asked for the sign-in still stands: no warning and no sign-out over this
  env.replaceHash(PAGE_PATH);  // whoever signs in next, and loads this again or goes back to it, asks for no visit
  drawAlone(lost, 'lost', `href="${escapeHtml(address)}"`, name);
}

// The page's title says whether it records, before its own name; no patient's name ever stands there.
function titled(sign) {
  const doc = env.document();
  const was = text(doc?.title);
  const title = (sign ? `${sign} - ` : '') + was.replace(/^(?:Recording|Not recording|Not sent) - /, '');
  if (doc && title !== was) doc.title = title;
}

// At once, or, where three tones tell that a visit ended under this page, once they have sounded.
function afterTones(act) {
  const left = page.tonesEnd - env.now();
  if (left > 0) env.setTimeout(act, left);
  else act();
}

// While sound of a visit waits here to be sent, no sentence asks for a reload, which would lose it.
const noReload = words => (visitBusy() ? text(words).replace(RELOAD, NO_RELOAD_TEXT) : words);

// The channel to the other tabs of this browser. All that goes over it is the number of a visit or a dictation, and whether
// it records there now or was finished.
function otherTabs() {
  const Channel = env.BroadcastChannel();
  if (!page.visitTabs && typeof Channel === 'function') {
    page.visitTabs = new Channel(VISIT_CHANNEL);
    page.visitTabs.onmessage = event => hearTab(event.data);
  }
  return page.visitTabs;
}

const tellTabs = (id, records) => otherTabs()?.postMessage({ id, records });

// Whatever records in another tab pauses the visit that records here: loudly, but once, for the doctor pressed the button
// there. A copy here of that same visit with nothing left to send is no longer how it stands.
function hearTab({ id, records }) {
  for (const visit of [...page.visits.values()]) {
    if (records && RUNNING.has(visit.state)) {
      visit.halt('paused', OTHER_TAB_TEXT);
      visit.chosen = true;
    }
    if (visit.dictationId !== id || visit.holds) continue;
    if (page.visit === visit) {
      visit.turn('elsewhere', ELSEWHERE_TEXT);
      visit.lookAgain();
    } else visit.end('stored elsewhere');
  }
}

// Whether another tab of this browser records this visit, or still has sound of it to send (Visit.claim). Asked twice:
// this page may have let go of its own hold on it only just now.
async function elsewhere(id) {
  const held = () => env.locks().request(`${VISIT_CHANNEL}:${id}`, { ifAvailable: true }, lock => !lock);
  try {
    if (!await held()) return false;
    await delay(100);
    return await held();
  } catch {
    return false;  // a browser without locks
  }
}

// Resume and Finish of a visit with nothing left to send here look once more: another tab may have gone on with it. Whether
// the press still counts.
async function stillHere(visit) {
  const { state } = visit;
  const held = !visit.holds && await elsewhere(visit.dictationId);
  if (page.visit !== visit || visit.state !== state) return false;
  if (held) visit.turn('elsewhere', ELSEWHERE_TEXT);
  return !held;
}

const notSent = visit => (!visit.behind || !visit.queue.length ? ''
  : `Not sent yet: ${minutesText(visit.waiting)}. Keep this page open.`);

// The last line under the sign changes by the minute, so it stands outside of what a screen reader says by itself: what
// waits while it records, or when the last sound of one that stands still came. Of one this page has recorded nothing of
// the server knows it, and nobody whether it broke off there: another device may be recording it now.
function lastLine(visit, detail) {
  if (!visit.still) return visit.state === 'recording' ? notSent(visit) : '';
  const ago = Math.floor((env.wall() - visit.heard) / 60000);
  if (visit.heard) return visit.chosen || visit.wentOn || ago < 1 ? '' : `Its last sound came ${minutesText(ago)} ago.`;
  const last = text(timesOf(detail).last_sound);
  return last && `What was sent of this visit ends at ${durationText(visit.offset)} (${last}). What was said after that is not in it.`;
}

// The lines under the sign, each only while it is so.
function visitLines(visit, detail) {
  const { state } = visit;
  const missed = Math.floor(visit.missed / 1000);
  const running = RUNNING.has(state);
  const left = minutesIn(visit.capSamples - visit.offset);
  const signIn = idle.capEnd ? Math.max(1, Math.ceil((idle.capEnd - env.wall()) / 60000)) : Infinity;
  const [lost, unit] = missed < 60 ? [missed, 'second'] : [Math.round(missed / 60), 'minute'];
  const are = count => (count === 1 ? 'is' : 'are');
  return [
    state === 'recording' && visit.offset < 60 * OUTPUT_RATE && `Say once: “${text(page.shell.visit.say_on)}”`,
    running && left <= LAST_MINUTES && `${left === LAST_MINUTES ? 'Ten minutes' : minutesText(left)} ${are(left)} left. Keep some for what you found and what you plan.`,
    running && signIn <= LAST_MINUTES && `Your sign-in ends in ${minutesText(signIn)}. Press Pause before that, sign in again, then open this visit and press Resume.`,
    state === 'refused' ? `${minutesText(visit.waiting)} of this visit ${are(visit.waiting)} not sent.${visit.wentOn ? '' : ' Press Finish to try again.'}`
      : state === 'sending' ? visit.retries > 0 && TRIED_AGAIN_TEXT
        : !['discarding', 'recording'].includes(state) && notSent(visit),
    missed > 0 && `${counted(lost, unit)} of this visit ${lost === 1 ? 'was' : 'were'} not recorded.`,
    visit.still && visit.soundless && NO_TONES_TEXT,
    running && visit.dark && GOES_DARK_TEXT,
  ].filter(Boolean).map(line => `<p>${escapeHtml(line)}</p>`).join('');
}

// Under the sentence that asks for it (sayBox). Where it leads is known once it is pressed (onClick).
const SIGN_IN_LINK = '<a id="visitSignIn" class="button" data-action="sign-in" '
  + `href="/login/?next=${PAGE_PATH}" rel="noopener" hidden>Sign in</a>`;

// The visit's screen while it is recorded and until its Finish is answered. The buttons are the first thing under the
// clock, and what comes and goes by itself stands beneath them: Pause never moves under the hand.
function visitView(visit, detail) {
  const { state, why } = visit;
  const running = RUNNING.has(state);
  const away = visit.wentOn || ATTENDED.has(state) || state === 'elsewhere';  // nothing about it is to be pressed here
  const first = { id: 'visitTurn', look: 'button primary' };
  const buttons = running ? button('visit-pause', 'Pause', first)
    : away ? button('visit-list', 'Your dictations')
      : (state === 'paused' ? button('visit-resume', 'Resume', first) : '')
        + (visit.offset > 0 ? button('visit-finish', 'Finish') : '') + discardOrBack(detail);
  const hints = running ? [PAUSE_WHEN_TEXT, PHONE_TEXT] : away ? []
    : [...(state === 'paused' ? [SAY_REST_TEXT, RESUME_WHEN_TEXT] : []),
      ...(discardButton(detail) ? [NOT_WANTED_TEXT] : visit.offset > 0 ? [NOT_WANTED_HELD_TEXT] : [])];
  const asks = (words, ...answers) => `<div class="notice" role="alert"><p>${escapeHtml(words)}</p>${answers.join(' ')}</div>`;
  visit.linesDrawn = visitLines(visit, detail);
  return `<section class="screen visit" aria-labelledby="visitTitle"><h1 id="visitTitle" tabindex="-1">Visit</h1>${whose(detail)}`
    + `<p id="visitSign" class="visit-sign ${state}" role="status">${escapeHtml(visit.sign)}</p>`
    + `<div class="talk-row"><span id="clock" class="clock" aria-live="off">${visit.clock}</span>`
    + (state === 'recording' ? `<meter id="visitLevel" min="20" max="80" value="${Math.round(visit.level)}" aria-label="How loud it is"></meter>` : '')
    + `</div><div class="actions">${buttons}</div>`
    + (why ? `<p class="form-error" id="visitWhy">${escapeHtml(state === 'lost' ? `${why} ${COMES_BACK_TEXT}` : why)}</p>` : '')
    + `<p class="form-error" id="visitError" role="alert" hidden></p>${SIGN_IN_LINK}`
    + (visit.askedAt ? asks(STILL_TEXT, button('visit-here', 'Yes, go on')) : '')
    + (visit.leaving === null ? '' : asks(running ? LEAVE_RUNNING_TEXT : visit.failed ? LEAVE_LOST_TEXT : LEAVE_SENDING_TEXT,
      button('visit-stay', 'Stay here', { id: 'visitStay' }), button('visit-leave', 'Leave')))
    + `<div id="visitLines" class="visit-lines" aria-live="polite">${visit.linesDrawn}</div>`
    + `<div id="visitLast" class="visit-lines">${escapeHtml(lastLine(visit, detail))}</div>`
    + hints.map(line => `<p class="note">${escapeHtml(line)}</p>`).join('') + '</section>';
}

const visitKind = () => `Kind of document: ${text(chosenType()?.name) || VISIT_AUTO_TITLE}`;

// The start screen: what to say to everybody in the room, and one box for their yes, never ticked beforehand.
function visitStartView(shell, { name = '', editingName = false } = {}) {
  const { visit } = shell;
  const note = line => `<p class="note">${escapeHtml(line)}</p>`;
  return `<section class="screen visit" aria-labelledby="visitTitle"><h1 id="visitTitle" tabindex="-1">${VISIT_TITLE}</h1>`
    + '<div class="field"><label for="typed-patient">Patient</label><input id="typed-patient" data-typed="patient" type="text" '
    + `maxlength="${TYPED_CHARS}" ${inputAttrs()}></div><div id="signerHolder">${signerView(name, editingName)}</div>`
    + `<p>Ask everyone in the room first. You can say:</p><p class="say">${escapeHtml(text(visit.say_first))}</p>`
    + `${note(text(shell.held ? visit.if_asked_held : visit.if_asked))}`
    + `<details class="visit-kind"><summary id="visitKind">${escapeHtml(visitKind())}</summary>`
    + `${typeSelect(shell, 'template', { chosen: page.chosen, auto: VISIT_AUTO_TITLE })}</details>`
    + `<label class="check"><input type="checkbox" id="agreed"> ${escapeHtml(text(visit.agreed_text))}</label>`
    + `<p class="form-error" id="visitError" role="alert" hidden></p>${SIGN_IN_LINK}`
    + `<div class="actions">${button('visit-start', 'Start recording', { id: 'visitTurn', look: 'button primary' })}`
    + `${button('list', 'Your dictations')}<span id="visitSign" role="status"></span></div>`
    + `${strings(visit.tips).map(note).join('')}</section>`;
}

function showVisitStart() {
  Object.assign(page, { screen: 'visit', dictation: null, dictationId: '', visit: new Visit(), chosen: AUTO });
  draw(visitStartView(page.shell, { name: page.typedName ?? page.printName, editingName: page.typedName !== undefined }));
}

// What is said where the sign-in ends before the longest time the visit can still take, '' where it does not. The server is
// asked before that is said, for the doctor may have signed in again in another tab; but not for long: they wait for it.
async function signInShort(visit) {
  const takes = (visit.capSamples - visit.offset) / SAMPLES_PER_MS;
  const left = () => (idle.capEnd ? idle.capEnd - env.wall() : takes);
  if (left() < takes) await Promise.race([checkSession(), delay(QUIET_MS)]);
  if (left() >= takes) return '';
  const minutes = minutesText(Math.max(0, Math.floor(left() / 60000)));
  return `Your sign-in ends in ${minutes}, and a visit can take ${Math.ceil(takes / 60000)}. ${SIGN_IN_FIRST_TEXT}`;
}

// A Start that works makes no sound, so one that does not get through is told aloud, as a loss is: three tones, the page's
// title, and why. An engine made in this very press may need seconds to sound, with a wireless loudspeaker above all: the
// tones wait for it as long as what is said stands.
async function notStarted(visit, words) {
  if (page.visit !== visit) return;
  titled('Not recording');
  say(words);
  await Promise.race([visit.engine?.resume?.(), delay(SOUND_WAIT_MS)]).catch(() => {});
  if (page.visit === visit && page.said === words) visit.beep(true);
}

// Start: the microphone and the tones' engine are opened in the press itself, then the visit is begun at the server, and
// with its answer the first sound is kept. Every Start is one of its own: after one that failed the name and the kind can
// be changed, and the room is asked anew. What the server has of a start whose screen was left meanwhile, or may have of
// one whose answer was lost, is discarded as soon as it is known, unless nothing may be discarded now.
async function startVisit(visit) {
  if (visit.starting) return;
  const lock = (locked, sign) => {
    for (const box of $$('#typed-patient, #template, #agreed')) box.disabled = locked;
    if ($('#visitSign')) $('#visitSign').textContent = sign;
  };
  visit.starting = true;
  visit.openEngine();
  lock(true, VISIT_SIGNS.opening);
  titled('');
  const slow = env.setTimeout(() => notStarted(visit, START_SLOW_TEXT), SOUND_WAIT_MS);
  let body = null;
  try {
    const why = !page.printName ? NAME_FIRST_TEXT : !$('#agreed')?.checked ? AGREE_FIRST_TEXT : await signInShort(visit);
    if (why) throw new Error(why);
    await visit.open();
    if (visit.wiped) return;
    const type = chosenType();
    body = { client_key: visit.startKey, ...(type ? { template_id: type.id, template_version: type.version } : { auto: true }),
      typed: typedValues(), synthetic_attestation: true, mic_settings: visit.settings, recorded_as: 'visit',
      everyone_agreed: page.shell.visit.agreed };
    const { id } = await api(API, { method: 'POST', json: body, giveUp: true });
    if (!UUID.test(id)) throw new ApiError(UNREADABLE_TEXT);
    if (visit.wiped) {
      if (!page.shell.held) discardLate({ discarded: true }, id);
      return;
    }
    Object.assign(page, { dictationId: id, said: '', dictation: { id, state: 'recording', recorded_as: 'visit',
      client_key: visit.startKey, typed_as_started: body.typed, held: page.shell.held } });
    Object.assign(visit, { dictationId: id, detail: page.dictation });
    page.visits.set(id, visit);
    env.replaceHash(`#d/${id}`);
    visit.turn('opening');
    $('#visitSign')?.scrollIntoView?.({ block: 'nearest' });  // a small screen was scrolled down to its Start
    if (!visit.node) visit.lose(MIC_LOST_TEXT);
    else if (visit.ready) visit.press();
  } catch (error) {
    // an answer without its number is none
    if (body && retryable(error) && !page.shell.held) discardLate({ startBody: body, discarded: true }, '');
    if (visit.wiped) return;
    visit.releaseMic();
    visit.startKey = env.uuid();
    lock(false, '');
    notStarted(visit, `${NOT_STARTED_TEXT} ${error.message}`);
    $('#agreed').checked = false;
  } finally {
    env.clearTimeout(slow);
    visit.starting = false;
  }
}

// A visit still in recording is opened: one that another tab holds is left to that tab; else it stands as this page knows
// it, or, where the server has more or this page knows nothing of it, paused behind what is stored. An answer with less was
// made before the last piece from here was stored, and came after that piece's own. A page loaded again was no choice of
// the doctor's, but for their sign-in in the middle of a pause.
async function showVisit(detail, free) {
  const { id } = detail;
  const { nav } = page;
  otherTabs();
  const held = !page.visits.get(id)?.holds && await elsewhere(id);
  if (page.nav !== nav || page.dictation !== detail) return;  // left, or read again, meanwhile
  // what another tab sent before it let go of the visit may have been stored after this answer: it is read once more
  if (!held && !free) {
    await openDictation(id, { poll: true, free: true });
    return;
  }
  const known = page.visits.get(id);
  if (known?.holds || (known && !held && known.state !== 'elsewhere' && storedOf(detail).next <= known.segmenter.nextIndex)) {
    known.detail = detail;
    showKnown(known);
    return;
  }
  known?.end('stored elsewhere');
  const visit = new Visit(detail);
  Object.assign(page, { screen: 'visit', form: null, visit });
  page.visits.set(id, visit);
  const full = visit.offset >= visit.capSamples || visit.segmenter.nextIndex > visit.segmenter.maxSegments;
  const rested = page.rested === `${id}-${storedOf(detail).next}`;
  page.rested = '';
  if (rested) visit.reason = 'paused';
  if (held) visit.turn('elsewhere', ELSEWHERE_TEXT);
  else visit.turn(full ? 'full' : 'paused', '', page.nav > 1 || Boolean(known) || rested);
}

// A visit as this page knows it, also where the server gives no answer now.
function showKnown(visit) {
  if (page.visit !== visit) Object.assign(visit, { leaving: null, left: false });
  Object.assign(page, { screen: 'visit', form: null, visit, dictation: visit.detail });
  visit.stand();
}

// Resume: from its press on the visit is one that opens, whatever is still asked: its one button is Pause, which takes the
// press back.
async function resumeVisit(visit) {
  visit.openEngine();
  const no = (page.shell.visit.open ? '' : NOT_OPEN_TEXT) || (visit.queue.length >= MOST_WAITING ? HOUR_WAITS_TEXT : '');
  if (no) {
    say(no);
    visit.beep(true);  // the doctor may have turned to the patient
    return;
  }
  if (!await stillHere(visit)) return;
  visit.turn('opening');
  const { since } = visit;
  const why = await signInShort(visit);
  if (page.visit !== visit || visit.since !== since) return;  // taken back, also where Resume was pressed once more
  if (why) {
    visit.turn('paused');  // nobody chose that: it rings as after a microphone that was refused
    say(why);
    return;
  }
  await visit.open().catch(error => { if (!visit.pausing) visit.halt('paused', error.message); });
}

// Finish: what still waits is sent, then the visit is finished, however often either has to be tried and wherever the
// doctor is by then. A refusal is said over the visit as the server has it.
async function finishVisit(visit) {
  if (!await stillHere(visit)) return;
  const id = visit.dictationId;
  let refused = '';
  visit.failed = null;  // a piece refused before is tried once more
  visit.turn('sending');
  for (;;) {
    try {
      await visit.ending;
      await visit.sent();
      if (visit.wiped) return;
      await sendFinish(id, visit.stored, visit.capture, visit.startKey, true);
      break;
    } catch (error) {
      if (visit.wiped) return;
      if (visit.failed) {
        visit.refused();
        if (page.screen === 'list') refreshList();  // whose row says that it is being sent
        return;
      }
      refused = retryable(error) || error.message === UNREADABLE_TEXT ? '' : error.message;
      if (refused) break;
      visit.retries += 1;
      await visit.rest();
    }
  }
  visit.end('finished');
  if (refused) tellLoss(refused);
  else tellTabs(id, false);
  // also where it is being opened again: an answer made before this Finish would build a visit in a pause over it
  if (page.visit === visit) openDictation(id);
  else if (page.screen === 'list') refreshList();
}

// Leaving a visit that records or is not sent asks first, on its own screen: its address stays the page's meanwhile. One
// that is being discarded is left as the doctor likes: its Discard goes on.
function visitHolds(hash) {
  const { visit } = page;
  if (!visit?.dictationId || !visit.holds || visit.left || visit.state === 'discarding') return false;
  const own = `#d/${visit.dictationId}`;
  if (hash === own) return true;
  visit.leaving = hash;
  env.setHash(own);
  visit.draw();
  $('#visitStay')?.focus?.();
  return true;
}

// One that ended under this page is told of in the title, until the screen drawn in its place is left.
function dropVisit() {
  if (page.visit || page.tonesEnd) titled(env.now() < page.tonesEnd ? 'Not recording' : '');
  page.visit = null;
}

// The screen left: a visit that still runs is paused, and what it holds goes on being sent; what the server refused goes
// with the screen, as the question before said, but not while its Discard is out; and so does a visit whose start is out
// (startVisit sees to what comes of it).
function leaveVisit() {
  const { visit } = page;
  dropVisit();
  if (!visit) return;
  if (!visit.dictationId || (visit.failed && visit.state !== 'discarding')) visit.end('left-screen');
  else if (RUNNING.has(visit.state)) visit.halt('paused', '', true);
  visit.closeEngine();
}

const RECORDING_ACTS = {
  'visit-start': startVisit,
  'visit-pause': visit => visit.halt('paused', '', true),
  'visit-resume': resumeVisit,
  'visit-finish': finishVisit,
  'visit-here': visit => visit.here(),
  'visit-list': () => go(''),
  'visit-stay': visit => {
    visit.leaving = null;
    visit.draw();
  },
  'visit-leave': visit => {
    visit.left = true;
    go(visit.leaving);
  },
};

// One press is one act: a second one soon after, as of a double press or a key held down (`detail` 0), does nothing, and
// neither do more that follow as quickly; but Pause pressed again and again is heard. Nothing else is done while the visit's
// Discard is out, but going to the list.
function visitAct(action, detail) {
  const now = env.now();
  const again = now - page.visitPressed < CLICK_THROUGH_MS;
  if (!again || !detail || action !== 'visit-pause') page.visitPressed = now;
  if (again || !page.visit) return;
  say('');
  if (['visit-pause', 'visit-list'].includes(action) || !waits(page.visit.dictationId)) RECORDING_ACTS[action](page.visit);
}

// --- Dictate -----------------------------------------------------------------------------------------------------------
function chosenType() {
  return typeOf(page.shell, page.chosen);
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

// What is stored of a dictation: this page's own count of it, or the server's where that has more, as another device went
// on with it; how the takes were captured is known here alone.
function storedNow(id, detail) {
  const [mine, its] = [resumeOf(id), detail ? storedOf(detail) : null];
  return mine && its?.next > mine.next ? { ...its, capture: mine.capture } : mine || its;
}

// The clock and Finish of what is stored, with no microphone too.
function drawStored() {
  const stored = storedNow(page.form.dictationId, page.dictation);
  if (stored) drawClock({ offset: stored.offset, stored, form: page.form });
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

function showDictate(detail, first = firstOf(detail)) {
  quietRecorder('left-screen');  // no recorder outlives its form
  page.screen = 'dictate';
  page.dictation = detail;
  page.dictationId = detail ? detail.id : '';
  // this screen's one dictation: every recorder made here records for it alone (PAGE-1)
  page.form = newForm(detail, first);
  if (detail) adoptPaused(page.form);
  page.chosen = detail ? text(detail.template?.id) : AUTO;
  draw(dictateView(page.shell, { resume: detail, name: page.typedName ?? page.printName,
    editingName: page.typedName !== undefined, chosen: page.chosen, first }));
  lockForm(page.form, Boolean(detail));  // a new screen's boxes are its own, open until its own start (PG2-7)
  drawStored();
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

// The Dictate screen names a kind of document to start in: one chosen by hand, or Automatic (heard from the words)
function typeChosen() {
  return page.chosen === AUTO || Boolean(chosenType());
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
  // R3AP-7: drawn off while a Finish of its dictation is out, wherever it was pressed, or its Discard
  if (finish && recorder) {
    finish.disabled = !(recorder.offset > 0 || recorder.stored.bytes > 0)
      || Boolean(recorder.form?.finishing || recorder.form?.discarded) || finishingOf(recorder.form);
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
  const out = Boolean(recorder.form?.finishing);  // a Finish ends the take itself: a microphone that goes meanwhile is no loss
  setTalk(recorder.armed && recorder.ready && !recorder.stopped && !recorder.behind && !out);
  drawClock(recorder);
  if (recorder.failed) {
    showError('dictateError', recorder.failed.message);
    if (!recorder.pausing && !recorder.ended) pauseRecording('refused');  // the next Finish counts what is stored
  } else if (recorder.lost && !out) {
    // what was said before is kept and sent; the pause's end asks for the microphone again
    const cut = recorder.silent ? UNHEARD_TEXT : recorder.lost;
    sayMic(recorder.form, { words: recorder.lost, again: recorder.brief, ...(recorder.cut ? { cut } : {}) });
    if (!recorder.pausing && !recorder.ended) pauseRecording('lost');
  } else if (recorder.behind) {
    // a segment could not be sent (or the connection cannot keep up): the recording stops now and what was recorded
    // is sent when the connection is back; the doctor is told, and the page asks before it is left (FAIL-2)
    recorder.told = true;
    showError('dictateError', UNSENT_TEXT);
    announce(UNSENT_TEXT);
    if (!recorder.pausing && !recorder.ended) pauseRecording('unsent');
  } else if (recorder.silent !== recorder.hushed) {
    recorder.hushed = recorder.silent;
    sayMic(recorder.form, { words: recorder.silent ? MIC_SILENT_TEXT : '' });
  }
}

// A piece of a dictation refused (PG2-1, DR2AP-5): its screens say so, and no recorder is armed for it on this page -
// its own screen or a reopened one, whose stored counts would name the refused piece again - until a reload reads it.
function refusedPiece(recorder) {
  if (!(page.refused instanceof Map)) page.refused = new Map();
  if (recorder.form) recorder.form.refused = true;
  for (const key of [recorder.startKey, recorder.dictationId]) if (key) page.refused.set(key, recorder.failed.message);
  const form = page.form;  // nothing more is said of its microphone, nor that what was said is kept
  if (form && (form === recorder.form || samePause(form, recorder))) sayMic(form, { words: '', cut: '', again: false });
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
  if (refused) addError('dictateError', refused);  // behind a loss kept for this screen, or a refused Discard
  for (const recorder of page.pauses) {
    if (!(recorder.form === form || samePause(form, recorder))) continue;
    if (recorder.failed) addError('dictateError', recorder.failed.message);
    else if (recorder.behind) {
      recorder.told = true;
      addError('dictateError', UNSENT_TEXT);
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
  if (page.recorder) {  // at 15:00, or a Finish that failed: what it stored is counted before another goes on after it
    pauseRecording('stopped');
    return;
  }
  if (form.mic.again || pauseInFlight(form)) return;  // the doctor's press asks for it, or its pause when it has sent
  const stored = storedNow(form.dictationId, page.dictation);
  const full = !stored ? '' : stored.offset >= CAP_SAMPLES ? CAP_TEXT : stored.next > MAX_SEGMENTS ? FULL_TEXT : '';
  if (full) {  // it holds no more: no microphone, no sentence to say again, and Finish is what is left
    sayMic(form, { cut: '' });
    const goOn = $('#dictateError')?.textContent === SENT_AGAIN_TEXT;  // not true of it: said in its place
    return (goOn ? showError : addError)('dictateError', full);
  }
  // bound to this screen's dictation only (form.dictationId, '' until its own start answers), never to an id the
  // page last held for another screen (PAGE-1)
  const recorder = new Recorder({
    dictationId: form.dictationId, startOffset: stored ? stored.offset : 0, nextIndex: stored ? stored.next : 1,
    prerollMs: page.shell.prerollMs, postrollMs: page.shell.postrollMs, workletUrl: page.shell.workletUrl,
    onChange: () => recorderChanged(recorder), startKey: form.key, form,
  });
  if (stored) recorder.capture = { ...stored.capture };
  form.recorders.add(recorder);
  page.recorder = recorder;
  recorder.arming = true;
  try {
    if (await recorder.arm() && !recorder.lost) sayMic(form, { words: '', again: false });
  } catch (error) {
    recorder.end('refused');  // whatever of it was given is let go
    form.recorders.delete(recorder);
    if (page.recorder === recorder) {  // or another was given in its place
      page.recorder = null;
      // right after a loss that sentence says why; else the reason, never the browser's own words
      const why = error instanceof ApiError ? error.message : MIC_REFUSED_TEXT;
      sayMic(form, { words: form.mic.words === MIC_LOST_TEXT ? MIC_LOST_TEXT : why, again: true });
    }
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

function micAgain() {
  if (!canArm()) return;  // near the session's end none is given: the button stays
  sayMic(page.form, { words: '', again: false });
  maybeArm();
}

function typedValues() {
  const values = {};
  for (const [key] of TYPED_FIELDS) {
    const field = $(`[data-typed="${key}"]`);
    values[key] = field ? String(field.value || '') : '';
  }
  return values;
}

// The dictation starts at the first press (the attestation, the kind of document and the typed fields), before any audio leaves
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
  const type = chosenType();
  // nothing chosen starts nothing (never a mode he did not choose); an automatic start names no type (lane A's request_auto)
  if (!type && page.chosen !== AUTO) return Promise.reject(new ApiError(NOT_KEPT_TEXT));
  form.startBody = form.first ? { client_key: form.key, adds_to: form.first.id, synthetic_attestation: true,
    mic_settings: recorder.settings }
    : type ? { client_key: form.key, template_id: type.id, template_version: type.version,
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
        } catch (refusal) {
          // the start names no dictation of its own, so this 404 is of the signed document an addendum adds to
          const error = refusal.status === 404 && refusal.data ? new ApiError(FIRST_GONE_TEXT, 409) : refusal;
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

// The kind of document, the box and the typed fields of a start, locked while it is sent (PG2-7) and opened again if refused.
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
  sayMic(form, { cut: '' });
  showError('dictateError', form.refusal.message);
  announce(form.refusal.message);
  maybeArm();
}

// Said behind what is said already, once.
const behind = (words, message) => (words.includes(message) ? words : `${words} ${message}`.trim());

function addError(id, message) {
  const box = $(`#${id}`);
  if (box) showError(id, behind(box.hidden ? '' : text(box.textContent), message));
}

// A loss of a screen the doctor left (DR2AP-3): said in the box of the screen drawn now, and announced, never dropped.
// The list draws itself again every few seconds while a dictation transcribes, and a screen not yet drawn has no box:
// there it is kept as the notice the list says at each drawing, until the doctor leaves it. It is said behind what the box
// says by then, never in its place: another loss, or that the recording is not reaching the server.
function tellLoss(message) {
  announce(message);
  page.notice = behind(page.notice, message);  // R3PG-3: kept for every screen, which says it again at each drawing
  addError(ERROR_BOXES[page.screen], message);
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
        dictationGone(id);  // opened from the list meanwhile
        return;
      } catch (error) {
        if (retryable(error)) continue;
        if (![401, 404].includes(error.status)) tellLoss(`${error.message} ${LEFT_NOT_KEPT_TEXT}`);  // it stands, without them
        return;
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
  if (!recorder || page.screen !== 'dictate' || !page.form || recorder.form !== page.form || recorder.behind || page.form.finishing) return;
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
  if (recorder.muted) return sayMic(page.form, { words: MIC_MUTED_TEXT });
  if (!recorder.press()) return;
  sayMic(page.form, { words: '', cut: '' });  // it records: what was said of the microphone is over
  $('#talk')?.setAttribute('aria-pressed', 'true');
  announce('Recording');
  holdPings(true);
  ensureStarted(recorder).catch(() => {});
  tellTabs(recorder.dictationId, true);  // a visit that still records in another tab would hear these words too
}

const heldTakes = () => [page.recorder, ...page.pauses].filter(recorder => recorder?.held);

// A release always counts, whatever screen is drawn now: a take never goes on after the doctor let go (PAGE-3).
function talkUp() {
  page.fingers.clear();
  env.clearTimeout(page.heldPress);  // MERGE-LENS-3: released inside the window, it starts nothing
  page.heldPress = 0;
  holdPings(false);
  const held = heldTakes();
  if (!held.length) {
    $('#talk')?.setAttribute('aria-pressed', 'false');  // PG2-5: a take ended under the hand is not drawn as held
    return;
  }
  for (const recorder of held) {
    recorder.release();
    if (recorder.silent) sayMic(recorder.form, { words: '', cut: UNHEARD_TEXT });  // until the next take, whatever microphone comes
  }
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
  if (finished || !((page.nav === nav && page.form === form) || same)) return;
  if (page.recorder) {
    if (page.recorder.armed) recorderChanged(page.recorder);  // given while Finish was out: its button opens
    return;
  }
  drawStored();  // its Finish can be pressed again, with no microphone too
  maybeArm();
}

async function finishing(recorder, form, nav) {
  const detail = page.dictation;  // this screen's: the doctor may be at another by the time it is counted
  if (!recorder) {
    // a pause of this dictation still sending: Finish waits for it, then counts what it stored
    const pausing = [...page.pauses].find(other => other.form === form || samePause(form, other));
    const finish = $('#finishButton');
    if (finish) finish.disabled = true;  // R3PG-4: drawn off on this path too, as on the recorder's
    if (pausing) {
      setTalk(false);
      announce(SENDING_TEXT);
      await pausing.pausing;
      // a piece of it refused, and said: not finished without it by the same press; nor once it was let go (`ended`:
      // a Discard on any screen, a sign-out), its last words with it
      if (pausing.failed || pausing.ended) return;
    }
    // nothing armed now: Finish sends what is stored, as this page paused it or as lane A's detail lists it
    const stored = storedNow(form.dictationId, detail);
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
    // (a page hidden meanwhile, as by a call, has let it go once all of it was stored: that loses nothing)
    if (recorder.ended || !UUID.test(recorder.dictationId)) throw form.refusal || new ApiError(NOT_KEPT_TEXT);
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
function sendFinish(id, stored, capture, startKey = '', giveUp = false) {
  return api(`${API}/${id}/finish`, { method: 'POST', json: { segment_count: stored.segments, byte_total: stored.bytes },
    headers: { 'X-Dictation-Capture': `${capture.drift},${capture.clipped}`, 'X-Dictation-Start': startKey }, giveUp });
}

// Each screen's own box for a refusal (a Discard is offered on every screen but the signed one).
const ERROR_BOXES = { note: 'noteError', words: 'wordsError', status: 'statusError', failed: 'failedError', passkeys: 'passkeysError',
  practice: 'practiceError',
  signed: 'signedError', list: 'listError', message: 'messageError', dictate: 'dictateError', choose: 'chooseError',
  visit: 'visitError' };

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
  if (waits(page.dictationId)) return undefined;  // its Sign, another act or its Discard is out
  const dialog = $('#discardDialog');
  if (!somethingToDiscard()) return discardDictation();
  const words = $('#discardText');
  if (words) words.textContent = isVisit(page.dictation) ? VISIT_DISCARD_TEXT : DISCARD_TEXT;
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

// A visit's Discard is somebody's no: it goes out again, as its pieces do, until the server answers it, wherever the doctor
// is by then, also after the next sign-in (keepVisits), and nothing of the visit is sent before (sendPiece).
async function discardVisit(id) {
  for (let tries = 1; ; tries++) {
    try {
      return await api(`${API}/${id}/discard`, { method: 'POST', json: {}, answer: true, giveUp: true });
    } catch (error) {
      if (!retryable(error) && error.message !== UNREADABLE_TEXT) throw error;
    }
    const visit = page.visits.get(id);
    if (visit) visit.turn('discarding', NOT_DELETED_TEXT);
    else if (page.dictationId === id && page.said !== NOT_DELETED_TEXT) say(NOT_DELETED_TEXT);
    await (visit ? visit.rest(tries) : pace(tries));
  }
}

// The screen's own dictation is discarded, and only it (PAGE-3: no recorder of another dictation is touched). A start
// still out is discarded when it answers (PAGE-5).
async function discardDictation() {
  const form = page.screen === 'dictate' ? page.form : null;
  const nav = page.nav;
  const id = page.screen === 'dictate' ? (form?.dictationId || '') : page.dictationId;
  // R3PG-1: what this Discard lets go before the server answers - audio recorded and not yet stored - is said if the
  // server then refuses it (the dictation stays, without that audio)
  const key0 = form?.key || text(page.dictation?.client_key);
  const letGo = [page.recorder, ...(form ? form.recorders : []), ...page.pauses].filter(recorder => recorder
    && (recorder.form === form || (key0 && recorder.startKey === key0) || (id && recorder.dictationId === id)));
  const lost = letGo.some(recorder => !recorder.wiped
    && (recorder.queue.length > 0 || recorder.offset * 2 > recorder.stored.bytes));
  if (page.recorder && (!form || page.recorder.form === form)) {
    page.recorder.end('discard');
    page.recorder = null;
  }
  if (form) {
    for (const recorder of form.recorders) {
      recorder.end('discard');
      page.pauses.delete(recorder);
    }
    form.discarded = true;
    sayMic(form, { words: '', cut: '', again: false });
    setTalk(false);
    if ($('#finishButton')) $('#finishButton').disabled = true;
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
  const ofVisit = isVisit(page.dictation);
  const visit = page.visits.get(id);
  if (visit && RUNNING.has(visit.state)) visit.halt('paused', '', true);  // a Resume that came through behind the box
  const stood = visit && [visit.state, visit.why, true];
  // nothing of it is sent meanwhile: let go of, or going on, with the answer. It is left without a question (visitHolds)
  if (visit) Object.assign(visit, { discardPending: outcome, leaving: null });
  const settled = carried => {
    if (carried) visit?.end('discard');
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
  hold();
  if (visit) visit.turn('discarding');
  else if (ofVisit) say(VISIT_DISCARDING_TEXT);
  let refusal = null;
  try {
    await (ofVisit ? discardVisit(id) : api(`${API}/${id}/discard`, { method: 'POST', json: {} }));
  } catch (error) {
    refusal = error;
  } finally {
    const left = (page.discardsOut.get(id) || 1) - 1;
    if (left) page.discardsOut.set(id, left);
    else page.discardsOut.delete(id);
    hold();
    if (page.nav !== nav && page.dictationId === id && STAYS_DRAWN.has(page.screen)) {  // opened again meanwhile (route)
      say('');
      openDictation(id);
    }
  }
  // carried out, or the dictation is gone anyway (a 404 has drawn "Dictation removed"); R4B-PG-6: an answer that never
  // came - or a proxy's page in place of lane A's - is no refusal: whether it was carried out is read from the server
  if (!refusal || refusal.status === 404) {
    settled(true);
    page.aside.delete(id);
    if (!refusal && page.nav === nav) {
      Object.assign(page, { editing: null, typed: {} });  // what was typed for it went with it
      go('');
    } else if (!refusal) dictationGone(id);  // opened again meanwhile
    return undefined;
  }
  if (ofVisit && page.dictationId === id) page.said = '';
  if (visit && !visit.wiped) visit.turn(...stood);  // with its buttons
  if (ofVisit && page.screen === 'list') refreshList();  // whose row says that it is being discarded
  const said = lost ? `${refusal.message} ${DISCARD_LOST_TEXT}` : refusal.message;
  const sayIt = () => {
    if (refusal.status === 401) return;
    if (page.nav !== nav) {
      if (lost) tellLoss(`${refusal.message} ${LEFT_LOST_TEXT}`);  // the attack's C-5: what this Discard let go is said wherever they are now
      else if (ofVisit) tellLoss(refusal.message);
      return;
    }
    announce(said);
    const again = { note: showReview, words: showWords }[page.screen];
    if (again) {  // drawn again, with the recording this Discard let go of; said by every drawing (draw)
      page.said = said;
      again(page.dictation);
      return;
    }
    showError(ERROR_BOXES[page.screen] || 'dictateError', said);
    // P5-PG-2 of round 5: said on a status screen, it is said again when the same step is drawn anew
    if (page.screen === 'status') page.statusSaid = { nav, words: said };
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
  // P5-PG-5 of round 5: refused, what he had typed on this screen goes back into its boxes - into the box drawn now when
  // a redraw replaced the one emptied (BOX5R-5), and only into a box still as this Discard left it: never over what he
  // typed since, nor over what an earlier Discard gave back meanwhile (BOX5R-3, BOX5R-4)
  if (page.nav === nav && refusal.status !== 401) {
    for (const [field, value, checked] of typed) {
      const box = field.isConnected === false && field.id ? $(`#${field.id}`) : field;
      if (!box || (box.type === 'checkbox' ? box.checked : box.value !== '')) continue;
      Object.assign(box, { value, checked });
    }
  }
  if (!unknown) sayIt();
  if (form && refusal.status !== 401) {
    // its microphone went with that Discard, and its form records no more: opened anew once no piece is on its way, the
    // recording goes on after what the server has
    await Promise.allSettled(letGo.map(recorder => recorder.sending));
    if (page.form !== form) return undefined;  // left, or opened anew by another Discard's answer
    page.notice = behind(page.notice, said);  // said again by the drawing
    openDictation(id);
  }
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
    Object.assign(page, { printName: name, typedName: undefined });
    if (field) field.value = '';
    if (page.screen === 'note') {  // set to sign the document on the screen: what keeps it from being signed is read again
      openDictation(page.dictationId);
      return;
    }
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

// The words as they were heard, as one text: what the box holds until the doctor types in it.
const heardText = detail => text(detail?.transcript?.machine?.text) || machineWords(detail).map(word => word.text).join(' ');

function showWords(detail) {
  page.screen = 'words';
  page.words = machineWords(detail);
  if (newPlayer(detail)) page.plays = 0;
  draw(wordsView(detail, page.typed.fixText ?? heardText(detail), page.words));
}

// The player of this dictation's recording: the one the screen has, or a new one. Whether it is new.
function newPlayer(detail) {
  if (page.player?.dictationId === detail.id) return false;
  dropPlayer();
  page.player = isVisit(detail) ? new VisitPlayer(detail) : new Player(detail.id, detail.audio?.parts);
  return true;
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
  player?.play(from, to).catch(error => { if (page.player === player && !player.wiped) (page.screen === 'note' ? say : announce)(error.message); });
}

// The doctor's confirmation (DICT-R-8): the words, the digest of the machine transcript the page showed (DICT-R-10: lane A
// gives it under this very key), and the plays; lane A counts the words changed itself, and V1-D-12 (c)'s counts are
// measured from the stored answer and offsets, never sent.
function confirmWords() {
  const box = $('#fixText');
  const { typed } = page;
  if (!box) return undefined;
  say('');
  return send('transcript', { text: box.value, machine_sha256: text(page.dictation?.transcript?.machine_sha256), plays: page.plays },
    { words: CONFIRMING_TEXT, done: () => { typed.fixText = undefined; } });
}

// --- the document: what the doctor does with it ---------------------------------------------------------------------------
// page.editing is the one open editor: {what: 'title', 'heading', 'columns', 'line', 'add', 'part' or 'field', id: the section,
// line or field it changes (for a new line the one it follows, for a new heading the one it stands above), section, cells: whether it has a box for each column, finding:
// the one it was opened from, value: what its boxes hold, was: what they held when it was opened, draft, sent: {op, before:
// the lines there were} once a Save went out, saved once one was taken}. Its text lives there, so no redraw can lose it.
function isOpen(what, id, section = '') {
  const { editing } = page;
  return Boolean(editing) && editing.what === what && editing.id === id && (!section || editing.section === section);
}

function unsaved(editing = page.editing) {
  return Boolean(editing) && !editing.saved && editing.value.some((words, at) => words !== editing.was[at]);
}

// Whether something typed for a dictation has not been sent: in its open editor, as a change to ask for, or in its words.
function unsent({ editing, typed }) {
  return unsaved(editing) || Boolean(text(typed.askText).trim()) || typed.fixText !== undefined;
}

const nameUnsaved = () => Boolean(text(page.typedName).trim()) && page.typedName !== page.printName;
const detailsUnsaved = () => Object.keys(page.details).length > 0;
// Whether something here would be lost with the page: sound not sent yet, or words typed and not sent.
const unkept = () => unsentAudio() || nameUnsaved() || detailsUnsaved() || [page, ...page.aside.values()].some(unsent);

// What the document now holds where an editor stands, one text for each box; null once that place is gone.
function wordsAt(review, { what, id, section, cells }) {
  if (what === 'title') return [text(review.note?.title)];
  const line = lineOf(review, id)?.line;
  if (what === 'line') return line ? (cells ? strings(line.cells) : [text(line.text)]) : null;
  if (what === 'part') return canHead(review, id) ? [''] : null;
  const named = what === 'field' ? items(review.fields).find(field => field.name === id) : sectionOf(review, what === 'add' ? section : id);
  if (!named || (what === 'add' && id && !line)) return null;
  if (what === 'add') return cells ? strings(named.columns).map(() => '') : [''];
  if (what === 'columns') return strings(named.columns);
  return [text(what === 'field' ? named.value : named.title)];
}

const plain = words => text(words).normalize('NFC').replace(/\s+/gu, ' ').trim();

// Whether a change sent stands in the dictation: come back not made (one only `kept` in its box stands there already), or
// made, in a later document than it was asked of.
const holdsAsked = (review, { words, draft, kept }) => (!kept && plain(review?.asked) === plain(words))
  || (review?.draft !== draft && plain(review?.changed?.asked) === plain(words));

// Whether the document holds what an editor's last Save sent (`now`: the words at its place, null when that is gone): it was
// taken, though its answer was lost on the way.
function taken(review, { sent, id, section, value }, now) {
  const holds = words => words.length === value.length && words.every((each, at) => plain(each) === plain(value[at]));
  if (sent?.op === 'add') {
    return linesOf(sectionOf(review, section)).some(line => !sent.before.includes(line.id) && holds(Array.isArray(line.cells) ? line.cells : [line.text]));
  }
  if (sent?.op === 'part') {
    const above = lineOf(review, id)?.section;
    return items(above?.lines)[0]?.id === id && holds([above.title]);
  }
  return Boolean(sent) && (now ? sent.op !== 'remove' && holds(now) : sent.op === 'remove' || !value.some(plain));
}

// What the doctor typed over the dictation just read. The open editor closes once its change was taken, and is kept with
// what was typed while the place it changes is still there; what has no place any more is said rather than lost. A change
// asked for or words confirmed are not kept to be sent again where the dictation holds them, their answer lost or not.
function keepTyped(detail) {
  const { editing, typed } = page;
  const { review, state } = detail;
  const confirmed = text(detail.transcript?.doctor?.text);
  const lost = [];
  if (!page.printName && review && !review.open?.name) page.typedName = undefined;  // another window set the first one
  if (typed.asking && holdsAsked(review, typed.asking)) {
    if (plain(typed.askText) === plain(typed.asking.words)) typed.askText = undefined;
    typed.asking = undefined;
  }
  if (typed.fixText !== undefined && confirmed) {
    if (plain(typed.fixText) !== plain(confirmed)) tellLoss(WORDS_LOST_TEXT);
    typed.fixText = undefined;
  }
  if (editing) {
    const there = state === 'review' && review.draft === editing.draft;
    const now = there ? wordsAt(review, editing) : null;
    if (editing.saved || (there && taken(review, editing, now))) page.editing = null;
    else if (now?.length !== editing.value.length) {
      if (unsaved()) lost.push(editing.value.filter(Boolean).join(', '));
      page.editing = null;
    }
  }
  if (state === 'signed' && text(typed.askText).trim()) lost.push(typed.askText.trim());
  if (state === 'signed') typed.askText = undefined;
  if (lost.length) tellLoss(`${EDIT_LOST_TEXT} “${lost.join('”, “')}”`);
}

function showReview(detail) {
  const came = page.screen !== 'note';
  const { nav, was } = page.recheck || {};
  const read = nav === page.nav && was !== detail;  // for the first time since one more check was asked for on this very screen
  const missed = read && againMissed(detail);
  page.screen = 'note';
  if (read) page.recheck = null;
  newPlayer(detail);
  draw(reviewView(detail));
  // it was not made: the doctor goes on where they asked, which says why. Who reads the conversation or types meanwhile is told
  // and stays there
  if (missed && inConversation()) say(againWords(detail));
  else if (missed && $('#changedSince') && !inBox()) focusFirst(['changedSince']);
  else if (missed) announce(againWords(detail));
  else if (came) announce(keptWords(detail) || READY_TEXT);
}

// The first of these places that is on the screen takes the focus, which brings it into view.
function focusFirst(ids) {
  for (const id of ids) {
    const place = id && $(`#${id}`);
    if (!place) continue;
    place.focus();
    return;
  }
}

// A sentence for the doctor in the screen's own box ('' takes the last one away), said again by every drawing of the
// screen until the next act.
function say(words) {
  page.said = words;
  for (const id of [ERROR_BOXES[page.screen], 'conversationError']) {
    const box = $(`#${id}`);
    if (box) box.hidden = true;
  }
  sayBox();
}

function sayBox() {
  const words = [page.notice, page.said].filter(Boolean).join(' ');
  if (words && ERROR_BOXES[page.screen]) showError(ERROR_BOXES[page.screen], words);
  if (page.said && inConversation()) showError('conversationError', page.said);  // the box above is out of sight from there
  const link = $('#visitSignIn');
  if (link) link.hidden = !page.said.endsWith(SIGN_IN_FIRST_TEXT);
}

// Every drawing's boxes take typing only while none of it could be lost: not on a screen being left, nor while a request
// about its dictation is out, nor in an editor whose change was taken. The screen is dimmed when an answer takes long, but
// for a visit's Discard, which says so; no control is switched off, for that would lose the doctor's focus.
function hold() {
  const left = page.drawnNav !== page.nav;
  const out = left ? '' : outOf(page.screen === 'practice' ? PRACTICE_PATH : page.dictationId);
  $('#main')?.classList?.toggle('waiting', Boolean(out) && out !== VISIT_DISCARDING_TEXT);
  for (const box of $$('#main input, #main textarea')) box.readOnly = left || Boolean(out) || Boolean(page.editing?.saved);
}

function discardOut(id) {
  return Boolean(id) && page.discardsOut instanceof Map && (page.discardsOut.get(id) || 0) > 0;
}

// Why nothing about this dictation may be sent now, '' when it may: another request about it is out, or its Discard.
const outOf = id => page.out.get(id) || (discardOut(id) ? either(page.dictation, DISCARDING_TEXT, VISIT_DISCARDING_TEXT) : '');

function waits(id) {
  const why = outOf(id);
  if (why) say(why);
  return Boolean(why);
}

// One request about this dictation at a time, from the press until what came of it is drawn. Answered or refused, the
// dictation is read again and drawn as it now stands; a request whose answer was lost is not said to have failed over a
// dictation that has moved on since. Once the doctor went elsewhere nothing is drawn, unless it is this same dictation
// opened again: that screen then shows what the request did. `json` may be a function that asks for what is sent; `done`
// ends what was typed for it, wherever the doctor is now; `focus` names where they go on.
async function send(route, json, { words = SAVING_TEXT, done = null, focus = null } = {}) {
  const id = page.dictationId;
  const { nav, dictation } = page;
  if (!id || waits(id)) return;
  const asked = text(dictation?.review?.asked);  // the server lets go of a change that could not be made; its box does not
  if (asked && asked !== CORRECT_TEXT && page.typed.askText === undefined) {
    Object.assign(page.typed, { askText: asked, asking: { words: asked, draft: dictation.review.draft, kept: true } });
  }
  page.out.set(id, words);
  stopPolling();  // an earlier read, still to come or still out, draws nothing meanwhile: every act reads again itself
  page.reads += 1;
  hold();
  try {
    let refused = null;
    try {
      await api(`${API}/${id}/${route}`, { method: 'POST', json: typeof json === 'function' ? await json() : json });
    } catch (error) {
      refused = error;
    }
    if (!refused) done?.();
    // a session that ended and a dictation that is gone have drawn their own screen
    if (page.dictationId !== id || refused?.status === 401 || refused?.status === 404) return;
    const here = page.nav;
    page.said = '';
    page.out.set(id, SAVING_TEXT);  // answered: it holds back the next act only until the dictation is read again
    if (!page.outdated) await openDictation(id);
    if (page.nav !== here) return;
    // not said: an answer that was lost, once the dictation has moved on, nor any that it cannot be transcribed again, once
    // it is; a passkey not used, once another window signed
    const over = refused?.status < 0 ? page.dictation?.state === 'signed'
      : (outcomeUnknown(refused) || route === 'transcribe-again') && standing(page.dictation) !== standing(dictation);
    if (refused && !over) say(refused.message);
    else if (focus && here === nav && page.screen === 'note' && page.dictation !== dictation && !inConversation()) focusFirst(focus(page.dictation.review));
  } finally {
    page.out.delete(id);
    if (page.dictationId === id) hold();
  }
}

// The drawing on this screen, as the server names it: each act on the document says which it was made on, and on
// another one the server refuses it and the page draws the document as it now stands. Null twice where none is written.
function drawing() {
  const { draft = null, revision = null } = page.dictation.review || {};
  return { draft, revision };
}

function act(op, options) {
  return send('note', { ...drawing(), op }, options);
}

// Whether an open editor holds something the next act would leave behind (`any`: even with nothing typed yet).
function editorHolds(any = false) {
  if (!(any ? page.editing : unsaved())) return false;
  say(page.out.get(page.dictationId) || EDIT_OPEN_TEXT);
  focusFirst(['edit0']);
  return true;
}

function startEdit({ what, id = '', section = '', cells = '', finding = '' }, cell = 0) {
  const { review } = page.dictation;
  if (editorHolds()) return;
  const editing = { what, id, section, finding, cells: Boolean(cells) || what === 'columns' || Array.isArray(lineOf(review, id)?.line.cells), draft: review.draft };
  const was = wordsAt(review, editing);
  if (!was) return;
  page.editing = Object.assign(editing, { was, value: [...was] });
  showReview(page.dictation);
  focusFirst([`edit${cell}`]);
}

// Where the doctor goes on after an editor closed: what it changed, else the line that followed it.
function placesOf({ what, id, section }, before = []) {
  if (!['line', 'add', 'part'].includes(what)) return [partOf(what, id).to];
  const at = before.indexOf(id);
  return [id && `line-${id}`, ...before.slice(at + 1).map(each => `line-${each}`), what === 'add' ? `add-${section}` : '', 'docTitle'];
}

function closeEditor() {
  const { editing } = page;
  page.editing = null;
  showReview(page.dictation);
  focusFirst(placesOf(editing));
}

function saveEdit() {
  const { editing } = page;
  if (!editing) return;
  if ($('#edit0')?.validity?.badInput) {  // a date typed in part: the browser gives its box no value at all
    say(DATE_PART_TEXT);
    focusFirst(['edit0']);
    return;
  }
  if (!unsaved()) return closeEditor();
  const { what, id, section, cells, value, finding } = editing;
  const words = { ...(cells ? { cells: value } : { text: value[0] }), ...(finding ? { finding } : {}) };
  const op = { title: { op: 'title', ...words }, heading: { op: 'heading', section: id, ...words },
    columns: { op: 'columns', section: id, ...words }, line: { op: 'line', id, ...words }, part: { op: 'part', id, ...words },
    field: { op: 'field', field: id, value: value[0] }, add: { op: 'add', section, ...words, ...(id ? { after: id } : {}) } }[what];
  changeLines(op, editing);
}

// An edit sent, its editor closed once it is taken; the focus goes to the new line, to the changed one, or to the next.
function changeLines(op, editing) {
  const before = lineIds(page.dictation.review);
  const value = String(editing.value);
  editing.sent = { op: op.op, before };
  act(op, { done: () => { editing.saved = String(editing.value) === value; },
    focus: review => [...lineIds(review).filter(id => !before.includes(id)).map(id => `line-${id}`), ...placesOf(editing, before)] });
}

// The doctor's answer to a finding; the focus goes to the next one, or to the line that says nothing is left.
const nextFinding = review => [...openFindings(review).map(finding => `finding-${finding.id}`), 'checkDone', 'checkBox'];

function answer(id, as) {
  if (as === 'used' && editorHolds()) return;  // a Save of the older words would undo the correction
  act({ op: 'finding', id, as }, { focus: nextFinding });
}

// All that was found and not answered goes to the correcting agent, which reads the document as it now stands. The words
// name what was found and nothing else, for a line the doctor typed need not be in what they dictated.
function correct() {
  if (!editorHolds()) act({ op: 'ask', text: CORRECT_TEXT });
}

function askChange() {
  const { typed } = page;
  const words = text($('#askText')?.value).trim();
  if (editorHolds()) return;
  if (words) {
    typed.askText = words;
    typed.asking = { words, draft: page.dictation.review.draft };  // keepTyped looks for it
    act({ op: 'ask', text: words }, { done: () => { typed.askText = undefined; } });
  } else {
    say(ASK_EMPTY_TEXT);
    focusFirst(['askText']);
  }
}

// The document written as the kind chosen: at `choose-type` for the first time, at `write-again` anew, at `by-hand` by the
// doctor, from the words they confirmed.
function writeAs(route, template = page.typed.newType) {
  const { nav } = page;
  if (editorHolds()) return;
  if (template) send(route, route === 'choose-type' ? { template } : { template, ...drawing() }, { done: () => { if (page.nav === nav) page.rewriting = ''; } });
  else {
    say(PICK_FIRST_TEXT);
    focusFirst(['newType']);
  }
}

function rewrite(as) {
  const from = page.rewriting;
  page.rewriting = as;
  page.typed.newType = as === 'again' ? page.dictation.review.type.id : '';
  showReview(page.dictation);
  focusFirst(as ? ['newType', 'rewritePanel'] : [`rewrite-${from}`]);
}

function playSaid(label) {
  const range = saidRange(items(page.dictation?.transcript?.doctor?.segments).find(each => each.label === label));
  if (range) playOn(range.from, range.to);
}

// The Sign box names the drawing on the screen, by the values the server gave with it; its Sign signs that, or nothing.
function askSign() {
  const { review } = page.dictation;
  if (!review.can_sign || waits(page.dictationId) || editorHolds(true)) return;
  if (askedFor(page.dictation).trim()) {
    say(sendWaits(page.dictation) || atLimit(page.dictation, 'fix_note') ? ASK_WAITS_TEXT : ASK_OPEN_TEXT);
    focusFirst(['askText']);
    return;
  }
  const words = $('#signText');
  if (words) words.textContent = signText(review);
  const box = openBox($('#signDialog'));
  if (box) page.signing = { nav: page.nav, id: page.dictationId, drawn: { ...drawing(), shown_sha256: review.shown_sha256 }, box };
}

function signGo() {
  const asked = page.signing;
  page.signing = null;
  const dialog = $('#signDialog');
  if (dialog?.open) dialog.close();
  // asked on another screen than this one, or another box has opened over it since: nothing is signed
  if (!asked || asked.nav !== page.nav || asked.id !== page.dictationId || asked.box !== page.boxes) return;
  const review = page.dictation?.review;
  if (!review?.can_sign || Object.entries(asked.drawn).some(([key, value]) => review[key] !== value)) {
    say(REDRAWN_TEXT);
    return;
  }
  if (waits(asked.id) || editorHolds(true)) return;
  const sign = $('#signButton');
  if (sign) sign.textContent = 'Signing…';
  announce('Signing…');
  return send('sign', () => approved(asked.id, asked.drawn, review.passkey), { words: SIGNING_TEXT });
}

// --- passkeys ----------------------------------------------------------------------------------------------------------------
// The browser keeps them and asks for them; this page carries the server's question to it and its answer back, every byte
// string as base64url letters on the way. The server alone judges the answer.
const bytesOf = letters => Uint8Array.from(atob(letters.replace(/-/g, '+').replace(/_/g, '/')), letter => letter.charCodeAt(0));
const lettersOf = bytes => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');

function forBrowser(options) {
  const keys = list => items(list).map(key => ({ ...key, id: bytesOf(key.id) }));
  return { ...options, challenge: bytesOf(options.challenge),
    ...(options.user ? { user: { ...options.user, id: bytesOf(options.user.id) }, excludeCredentials: keys(options.excludeCredentials) }
      : { allowCredentials: keys(options.allowCredentials) }) };
}

function forServer({ id, rawId, type, authenticatorAttachment, response }) {
  const held = ['clientDataJSON', 'attestationObject', 'authenticatorData', 'signature', 'userHandle'].filter(name => response[name]);
  return { id, rawId: lettersOf(rawId), type, authenticatorAttachment: authenticatorAttachment || null,
    response: { ...Object.fromEntries(held.map(name => [name, lettersOf(response[name])])),
      ...(response.getTransports ? { transports: response.getTransports() } : {}) } };
}

// The browser asks the doctor to use a passkey (`act` get) or to make one (create), and its answer comes as the server
// reads it. `not` is said when they closed the question or something ended it: the screen it was asked on was left, or the
// sign-out warning opened over it. It is never asked on another screen, nor over another box.
async function askBrowser(act, options, nav, not) {
  const credentials = env.credentials();
  if (!credentials) throw new ApiError(NO_PASSKEYS_TEXT, -1);
  if (page.nav !== nav || dialogOpen()) throw new ApiError(not, -1);
  const asking = page.asking = new AbortController();
  try {
    const answer = await credentials[act]({ publicKey: forBrowser(options), signal: asking.signal });
    if (!asking.signal.aborted) return forServer(answer);
  } catch (error) {
    if (error?.name === 'InvalidStateError') throw new ApiError(HAS_ONE_TEXT, -1);
  } finally {
    if (page.asking === asking) page.asking = null;
  }
  throw new ApiError(not, -1);
}

// What a Sign sends: the drawing, and the passkey that approves this very drawing where a signature asks for one.
async function approved(id, drawn, asks) {
  if (asks !== 'use') return { ...drawn, passkey: null };
  const { nav } = page;
  const { options } = await api(`${API}/${id}/sign-options`, { method: 'POST', json: drawn });
  // none: this drawing is signed already, by a Sign whose answer was lost, and Sign answers that signature again
  return { ...drawn, passkey: options && await askBrowser('get', options, nav, NOT_USED_TEXT) };
}

function drawPasskeys(mine, options) {
  page.passkeys = JSON.stringify(mine);
  draw(passkeysView(mine, options));
}

// A screen of settings: what the server holds now, drawn, or why it could not be read.
async function showSettings(screen, title, url, drawn) {
  const { nav } = page;
  page.screen = screen;
  page.dictationId = '';
  try {
    const now = await api(url);
    if (page.nav === nav) drawn(now);
  } catch (error) {
    if (page.nav === nav && error.status !== 401 && error.status !== 404) {
      page.screen = 'message';
      drawUnread(title, error, screen);
    }
  }
}
const showPasskeys = () => showSettings('passkeys', 'Your passkeys', PASSKEYS_URL, mine => drawPasskeys(mine));
function showPractice() {
  const { practice } = page;
  return showSettings('practice', 'Practice details', PRACTICE_URL, now => {
    readPractice(page.practice === practice ? now : page.practice);  // a Save answered meanwhile is the later word
    draw(practiceView(page.practice, page.details));
    waits(PRACTICE_PATH);  // opened again while a Save is out: said, and no box takes typing until it is answered (hold)
  });
}

// The practice's details as the server holds them (`now`). What is typed and no different from them is typed no more, nor
// is what this account may no longer change: no box shows it.
function readPractice(now) {
  page.practice = now;
  for (const [name, words] of Object.entries(page.details)) {
    if (!now.may_change || words === now[name]) delete page.details[name];
  }
}

// What an act on this screen did, in words beside its button: nothing on a screen being left, which may have a button too.
function done(words) {
  const at = $('#done');
  if (at && page.drawnNav === page.nav) at.textContent = words;
}

// What was typed here alone is sent: null for a box that holds what was last read, which stays as it is in force by now,
// whatever another window set since. One Save at a time, and no box takes typing while it is out (hold). What came of it is
// said where the doctor is by then: on this screen, opened again or not, over what is in force; elsewhere only that it
// failed.
async function savePractice() {
  if (waits(PRACTICE_PATH)) return;
  let refused = null;
  say('');
  done('');
  page.out.set(PRACTICE_PATH, SAVING_TEXT);
  hold();
  try {
    const typed = Object.fromEntries(PRACTICE_BOXES.map(([name]) => [name, page.details[name] ?? null]));
    const now = await api(PRACTICE_URL, { method: 'POST', json: typed, answer: true });
    page.details = {};
    readPractice(now);
  } catch (error) {
    if (error.status === 401 || error.status === 404) return;
    refused = error;
    const details = error.data?.details;
    if (details?.refusal === 'owners_only') page.details = {};  // nothing typed here can be saved any more
    // its answer was lost, so what is in force by now is not known: whatever the box holds next counts as typed, whatever
    // a read says that was asked for before (showPractice)
    if (!(error.status >= 400 && error.status < 500)) {
      page.practice = { ...page.practice, ...Object.fromEntries(Object.keys(page.details).map(name => [name, null])) };
    }
  } finally {
    page.out.delete(PRACTICE_PATH);
    hold();
  }
  if (page.screen !== 'practice') {
    if (refused) tellLoss(NOT_SAVED_TEXT);
    return;
  }
  const prints = $('#prints');
  const problems = refused?.data?.details?.fields || {};
  if (prints) prints.innerHTML = letterheadView(page.practice.letterhead);
  for (const [name] of PRACTICE_BOXES) {
    const [box, why] = [$(`#${name}`), $(`#${name}Error`)];
    if (box) box.value = page.details[name] ?? text(page.practice[name]);
    if (why) Object.assign(why, { textContent: text(problems[name]), hidden: !problems[name] });
  }
  say(refused ? refused.message : '');
  done(refused ? '' : SAVED_TEXT);
}

// The signed text to the clipboard, exactly as it was signed. No page holds it: it is asked for now, where the practice
// opens what its doctors signed, and recorded as read. Any other answer (a page to sign in on, say) is never copied.
// The clipboard is asked at the press itself, with the text still to come: Safari lets a page write at no later moment. A
// text that comes after a later press is not written: it would take the place of the one the doctor asked for last.
async function copyText() {
  const { nav } = page;
  const press = page.copies += 1;
  const signed = call(`/signed/${page.dictationId}/text`).then(async ({ response }) => {
    if (!response.ok || !response.headers.get('Content-Type').startsWith('text/plain')) throw new Error(NOT_READ_TEXT);
    const words = await response.text();
    if (press !== page.copies) throw new Error(NOT_READ_TEXT);
    return new Blob([words], { type: 'text/plain' });
  });
  let words = COPIED_TEXT;
  done('');
  try {
    await env.clipboard().write([new ClipboardItem({ 'text/plain': signed })]);
  } catch {
    words = await signed.then(() => NOT_COPIED_TEXT, () => NOT_READ_TEXT);
  }
  if (page.nav === nav && press === page.copies) done(words);
}

// Sets one up: the server is shown that it is the doctor, by the password or by a passkey they have, and only then says
// what the browser needs to make the new one.
async function addPasskey() {
  if (waits(PASSKEYS_PATH)) return;
  const { nav } = page;
  const label = text($('#passkeyName')?.value);
  const post = (path, json) => api(`${PASSKEYS_URL}${path}`, { method: 'POST', json });
  let made = null;
  say('');
  announce(SETTING_UP_TEXT);
  page.out.set(PASSKEYS_PATH, SETTING_UP_TEXT);
  try {
    let next = await post('/options', { password: $('#passkeyPassword')?.value || null, passkey: null });
    if (next.ask === 'get') {
      next = await post('/options', { password: null, passkey: await askBrowser('get', next.options, nav, NOT_SET_UP_TEXT) });
    }
    made = await askBrowser('create', next.options, nav, NOT_SET_UP_TEXT);
    const mine = await post('', { credential: made, label });
    if (page.nav !== nav) return await sayPasskeys('');
    page.said = '';
    drawPasskeys(mine, { done: true });
    announce(PASSKEY_DONE_TEXT);
  } catch (error) {
    if (error.status === 401 || error.status === 404) return;
    // the screen left before the browser made one: nothing came of it, and nothing is said
    const words = page.nav === nav || made ? error.message : '';
    await sayPasskeys(made && outcomeUnknown(error) ? UNANSWERED_TEXT : words);
  } finally {
    page.out.delete(PASSKEYS_PATH);
  }
}

// What came of setting one up, on its screen or the same one opened again since, said over the passkeys as they are now:
// CPT Studio may have removed those on the screen, another window set one up, or the answer that kept the new one was lost,
// and then the list alone tells.
async function sayPasskeys(words) {
  const { nav } = page;
  if (page.screen !== 'passkeys') return;
  const mine = await api(PASSKEYS_URL).catch(() => null);
  if (page.nav !== nav) return;
  if (mine && JSON.stringify(mine) !== page.passkeys) drawPasskeys(mine, { name: $('#passkeyName')?.value });
  say(!mine && words === UNANSWERED_TEXT ? OFFLINE_TEXT : words);
}

// What each button of a document does, by the act it names; `data` is what the button acts on.
const DOCUMENT_ACTS = {
  edit: (data, event) => startEdit(data, event.target?.closest?.('[data-cell]')?.dataset.cell),
  'save-edit': saveEdit,
  'cancel-edit': closeEditor,
  'remove-line': () => changeLines({ op: 'remove', id: page.editing.id }, page.editing),
  'use-fix': data => answer(data.id, 'used'),
  'keep-line': data => answer(data.id, 'kept'),
  'use-heard': data => {
    const heard = items(page.dictation.review.fields).find(field => field.name === data.field)?.heard;
    act({ op: 'field', field: data.field, value: heard }, { focus: () => [`field-${data.field}`] });
  },
  compared: () => act({ op: 'compared' }, { focus: nextFinding }),
  'check-again': () => {
    if (editorHolds()) return undefined;
    page.recheck = { nav: page.nav, was: page.dictation };
    return send('check-again', { draft: page.dictation.review.draft });
  },
  correct,
  ask: askChange,
  rewrite: data => rewrite(data.as),
  'write-as': () => writeAs('write-again'),
  'choose-type': () => writeAs('choose-type'),
  'by-hand': () => writeAs('by-hand', page.typed.newType || text(page.dictation.template?.id)),
  'try-again': () => send('write-again', { template: text(page.dictation.template?.id), ...drawing() }),
  // "Try again" of a transcription that failed (FAIL-5): the stored recording is sent again only when no answer of it was
  // paid for (a paid answer is reused, FAIL-6)
  'transcribe-again': () => send('transcribe-again', {}),
  'play-said': data => playSaid(data.label),
  goto: data => focusFirst([data.to, 'edit0']),
  sign: askSign,
  'sign-go': signGo,
  ...CONVERSATION_ACTS,
};

// What may be pressed while a request about the dictation is out: every other act would be made on a drawing that is about
// to change. A change taken whose document could not be read since is such a drawing too: the next press reads it.
const WHILE_OUT = new Set(['play-said', 'goto', 'sign-go', ...Object.keys(CONVERSATION_ACTS)]);

function documentAct(action, data, event) {
  say('');  // what was said of the act before this one
  if (!WHILE_OUT.has(action)) {
    if (waits(page.dictationId)) return undefined;
    if (page.editing?.saved) return openDictation(page.dictationId);
  }
  return DOCUMENT_ACTS[action](data, event);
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

// The Sign or Discard box closes and what it asked is cancelled: the sentence of what was cancelled, or ''. The browser's
// question about a passkey ends too, and whoever asked it says so (askBrowser).
function closeActs() {
  page.asking?.abort();
  const cancelled = page.signing ? SIGN_COVERED_TEXT : page.discarding ? DISCARD_COVERED_TEXT : '';
  Object.assign(page, { signing: null, discarding: null });
  for (const box of [$('#signDialog'), $('#discardDialog')]) if (box?.open) box.close();
  return cancelled;
}

// The acts a click may make while the screen in #main is one being left (its next one still loading): going elsewhere,
// and the boxes and notices outside #main, which check their own screen. Every other act is the drawn screen's (PA-1).
const ANY_TIME_ACTS = new Set(['new', 'visit', 'add', 'list', 'passkeys', 'practice', 'open', 'discard-go', 'discard-cancel',
  'sign-go',
  'sign-cancel', 'stay-signed-in', 'idle-close', 'reload']);

function onClick(event) {
  const button = event.target?.closest?.('[data-action]');
  if (!button) return;
  if (justClosed() && !event.target?.closest?.('dialog[open]')) return;
  const action = button.dataset.action;
  const data = button.dataset;
  if (action === 'skip') {
    // the skip link moves the focus to the screen, never the address: an address the page does not know is the list
    event.preventDefault?.();
    $('#main')?.focus?.();
    return;
  }
  if (!ANY_TIME_ACTS.has(action) && page.drawnNav !== page.nav) return;  // a screen being left acts on nothing (PA-1)
  if (Object.hasOwn(DOCUMENT_ACTS, action)) {
    if ((event.detail || 0) < 2) documentAct(action, data, event);  // a double click's second click is no act of its own
    return;
  }
  if (Object.hasOwn(RECORDING_ACTS, action)) visitAct(action, event.detail);
  else if (action === 'new') go('#new');
  else if (action === 'visit') go(VISIT_PATH);
  else if (action === 'add' && UUID.test(data.id || '')) go(`#add/${data.id}`);
  else if (action === 'list') {
    if (!editorHolds()) go('');
  }
  else if (action === 'passkeys') {
    if (page.screen === 'passkeys' || editorHolds()) return;  // the second click of a double click: already on the way
    if (page.screen !== 'message') page.toSign = page.screen === 'note' ? page.dictationId : '';  // there it is asked for again
    go(PASSKEYS_PATH);
  } else if (action === 'add-passkey') addPasskey();
  else if (action === 'open' && UUID.test(data.id || '')) {
    if (!editorHolds()) go(`#d/${data.id}`);
  }
  else if (action === 'change-name') {
    page.typedName = page.printName;
    const holder = $('#signerHolder');
    if (holder) holder.innerHTML = signerView(page.printName, true);
  } else if (action === 'save-name') saveName();
  else if (action === 'practice') go(PRACTICE_PATH);
  else if (action === 'save-practice') savePractice();
  else if (action === 'copy-text' && (event.detail || 0) < 2) copyText();  // a double click is one read, recorded once
  else if (action === 'finish') finishDictation();
  else if (action === 'mic') micAgain();
  else if (action === 'discard') askDiscard();
  else if (action === 'discard-go') {
    if ((event.detail || 0) < 2) discardGo();  // the second click of a double click on Discard may land on this one
  } else if (action === 'discard-cancel' && (event.detail || 0) < 2) {  // or on this one
    page.discarding = null;
    $('#discardDialog')?.close();
  } else if (action === 'play-all') playOn(0, null);
  else if (action === 'hear') hear(Number(data.i));
  else if (action === 'confirm-words') confirmWords();
  else if (action === 'sign-cancel') {
    page.signing = null;
    $('#signDialog')?.close();
  } else if (action === 'stay-signed-in') {
    sendActivity();
    hideIdleWarning();
  } else if (action === 'idle-close') {
    idle.capClosed = idle.capEnd;
    hideIdleWarning();
  } else if (action === 'reload') globalThis.location?.reload();
  else if (action === 'sign-in') {
    // in this tab, and back to where the doctor is (comesBack); but beside it while a visit is still at work here, which goes
    // on with the new sign-in (goOn). A pause whose last sound never arrived is a loss
    const beside = visitBusy();
    const how = page.visit?.reason === 'paused' && !page.visit.unsent ? `paused-${page.visit.segmenter.nextIndex}` : 'back';
    const back = encodeURIComponent(PAGE_PATH + (beside ? '' : `${env.hash()}/${how}`));
    Object.assign(button, { target: beside ? '_blank' : '', href: `/login/?next=${back}` });
  }
}

function onChange(event) {
  const target = event.target;
  if (!target) return;
  if ((target.id === 'template' || target.id === 'attest') && (page.form?.starting || page.form?.dictationId)) return;
  if (target.id === 'template') {
    page.chosen = String(target.value || '');
    const holder = $('#cues');
    if (holder) holder.innerHTML = cuesView(chosenType());
    const kind = $('#visitKind');
    if (kind) kind.textContent = visitKind();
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

// What is typed for a dictation is kept in the page's state as it is typed, so no redraw of the screen can lose it.
const KEPT_BOXES = new Set(['askText', 'newType']);
function onInput(event) {
  const { id, value, dataset } = event.target || {};
  if (page.drawnNav !== page.nav) return;  // a screen being left takes no typing (hold)
  page.typedOn = page.nav;
  if (dataset?.edit !== undefined && page.editing) page.editing.value[Number(dataset.edit)] = value;
  else if (id === 'printName') page.typedName = value;
  else if (PRACTICE_BOXES.some(([name]) => name === id)) {
    page.details[id] = value;
    readPractice(page.practice);  // typed back to what is in force: nothing is typed
    done('');  // what was saved is no longer what the boxes hold
  }
  else if (KEPT_BOXES.has(id)) page.typed[id] = value;
  else if (id === 'fixText') {
    page.typed.fixText = value === heardText(page.dictation) ? undefined : value;
    redrawWords();
  }
}

// On a document, Enter in an editor's box saves it, and Enter or Space on a line opens its editor (a line is a button in
// all but its tag, so that it can run on inside a paragraph). Whether the key was one of these.
function documentKey(event) {
  const { target } = event;
  const enter = event.key === 'Enter' && !event.isComposing;
  const own = String(target?.tagName || '').toUpperCase() === 'BUTTON';
  if (page.screen !== 'note' || page.drawnNav !== page.nav || own || event.repeat) return false;
  if (enter && target?.dataset?.edit !== undefined) documentAct('save-edit');
  else if ((enter || isSpace(event)) && target?.dataset?.action === 'edit') documentAct('edit', target.dataset, event);
  else return false;
  event.preventDefault?.();
  return true;
}

// Hold Space (or a foot switch that sends it) to talk, once the microphone is armed: anywhere on the Dictate screen
// but a text box, and never as a click on another button (Finish, Discard).
function onKeyDown(event) {
  if (documentKey(event)) return;
  // from a line of the conversation back to the note, not through every line above it
  if (event.key === 'Escape' && page.conversation && event.target?.closest?.('#conversation')) CONVERSATION_ACTS['to-note']();
  const enters = event.key === 'Enter' && !event.isComposing && !event.repeat && page.drawnNav === page.nav && event.target?.id;
  if (['passkeyPassword', 'passkeyName'].includes(enters)) addPasskey();
  if (['phone', 'fax'].includes(enters)) savePractice();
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
  // nothing held: Space is the talk key's only where its press was (an armed microphone, not a box's or dialog's own)
  if (!heldTakes().length && (page.screen !== 'dictate' || !page.recorder?.armed || spaceIsOwn(event.target))) return;
  event.preventDefault?.();
  talkUp();
}

// FAIL-2: leaving the page while it still holds audio the server has not stored, or something typed and not sent, asks
// first (the browser's own dialog).
function onBeforeUnload(event) {
  if (!unkept()) return undefined;
  event.preventDefault?.();
  if (event) event.returnValue = true;  // Chrome and Edge before 119 ask only for a truthy returnValue
  return '';
}

// Another window, a call or a phone's lock in front of the page ends a take, and the doctor may go on speaking: it is said.
function putAway() {
  const recorder = page.recorder;
  const cut = recorder?.held && !recorder.silent;
  talkUp();
  if (cut) sayMic(recorder.form, { cut: AWAY_TEXT });
}

function onVisibility() {
  const doc = env.document();
  if (doc?.hidden) {
    putAway();
    pauseRecording('hidden');
    page.player?.stop();
  } else {
    sayPauses(page.form);
    maybeArm();
    for (const visit of page.visits.values()) visit.shown();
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
  doc.addEventListener('pointerdown', event => {
    const talk = event.target?.closest?.('#talk');  // its words are pressed as it is
    if (!talk) return;
    talk.setPointerCapture?.(event.pointerId);
    if (event.isPrimary !== false) page.fingers.clear();
    page.fingers.add(event.pointerId);
    talkDown();
  });
  // a finger held on it marks no text and opens no menu
  doc.addEventListener('touchstart', event => { if (event.target?.closest?.('#talk')) event.preventDefault(); }, { passive: false });
  // a release anywhere ends a held take: the talk button may have been redrawn away under the pointer (PAGE-3). Another
  // finger on the screen is not the one that holds it
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    doc.addEventListener(type, event => { if (page.fingers.delete(event.pointerId) && !page.fingers.size) talkUp(); });
  }
  env.listen('blur', putAway);
  env.listen('resize', markWide);
  env.listen('beforeunload', onBeforeUnload);
  env.listen('pagehide', () => endAll('pagehide'));
  // a page restored from the back-forward cache was wiped when it was left: it reads the server again
  env.listen('pageshow', event => { if (event?.persisted && !idle.gone) route(); });
  env.listen('hashchange', route);
  env.media()?.addEventListener?.('devicechange', () => { for (const visit of page.visits.values()) visit.again(); });
}

// Back from a sign-in in this same tab (onClick): the page is a new one, and knows of the pause the doctor made before only by
// its address. The tab keeps that address and may come by it again: it counts while no more of the visit is stored than then.
// Back leads to the list, as it did before, not to the sign-in once more: from the first press on, for Safari's button passes
// over what a page puts there by itself.
function comesBack() {
  const [, hash, next] = /^(#.+)\/(?:back|paused-(\d+))$/.exec(env.hash()) || [];
  if (!hash) return;
  if (next) page.rested = `${hash.slice('#d/'.length)}-${next}`;
  env.replaceHash(hash);
  env.document().addEventListener('click', () => {
    if (env.hash() !== hash) return;
    env.replaceHash(PAGE_PATH);
    env.pushHash(hash);
  }, { once: true, capture: true });
}

function boot() {
  const doc = env.document();
  if (!doc) return;
  startTheme(doc);
  page.shell = readShell(doc.body?.dataset);
  page.printName = page.shell.printName;
  wire(doc);
  startIdleWatch(doc.body?.dataset);
  comesBack();
  route();
}

if (typeof module === 'object' && module.exports) {
  module.exports = {
    CLIENT_HEADER, CLIENT_VERSION, POLL_HEADER, ACTIVITY_URL, ACTIVITY_EVERY_MS, ACTIVITY_INPUTS, SESSION_CHANNEL,
    OUTPUT_RATE, SAMPLES_PER_MS, SEGMENT_SAMPLES, CAP_BYTES, CAP_SAMPLES, MAX_SEGMENTS, EDGE_MS, PRESS_TEXT, MIC_LOST_TEXT, MIC_MUTED_TEXT, MIC_SILENT_TEXT, UNHEARD_TEXT,
    AWAY_TEXT, CUT_TEXT, MIC_REFUSED_TEXT,
    SYNTHETIC_TEXT, CAP_TEXT, env, idle, page, escapeHtml, pageSession, armFromPage, shareSession,
    receiveSession, openSessionChannel, adoptDeadline, applySessionAnswer, sendActivity, checkSession, noteInput, holdPings,
    scheduleIdle, showIdleWarning, hideIdleWarning, leaveSignedOut, sessionEnded, signOutIdle, goToLogin, goToAccount,
    startIdleWatch, idleStep, api, apiBytes, call, ApiError, errorText, readCookie, captureFlags, storedTakes, edgeCounts,
    offsetsOf, Segmenter, segmentHeaders, sendSegment, appliedSettings, Recorder, Player, hearRange, wordKey, alignWords,
    timedWords, wordsChanged, listView, dictateView, cuesView, signerView, statusView, wordsView, messageView, readShell,
    endAll, pauseRecording, dictationGone, studioGone, route, showList, openDictation, showDictate, maybeArm, ensureStarted,
    talkDown, talkUp, finishDictation, sendFinish, discardDictation, confirmWords, onClick, onChange, onInput, onKeyDown,
    onKeyUp, onVisibility, onSignOut, wire, boot, MICROPHONE, saveName, canArm, clearTyped, CANNOT_RECORD_TEXT,
    durationText, TYPED_FIELDS, THEME_COOKIE, startTheme, storedOf, resumeOf, machineWords, showWords, dictationTitle,
    WAITS_TEXT, ASK_WAITS_TEXT, TYPED_CHARS, ERROR_BOXES, FULL_TEXT, UNSENT_TEXT, SENT_AGAIN_TEXT, DISCARD_TEXT, TRANSCRIPTION_FAILURES, VISIT_TRANSCRIPTION_FAILURES, NOTE_FAILURES,
    newForm, quietRecorder, unsentAudio, onBeforeUnload, askDiscard, discardGo, somethingToDiscard, discardLate, adoptId,
    pauseInFlight, NOT_KEPT_TEXT, liveRecorders, startRefused, spaceIsOwn, dialogOpen, playOn,
    LEFT_NOT_KEPT_TEXT, FIRST_GONE_TEXT, tellLoss, sayPauses, refusalOf, DISCARD_LOST_TEXT, LEFT_LOST_TEXT,
    finishingOf, openBox, closeActs,
    SIGN_COVERED_TEXT, DISCARD_COVERED_TEXT, justClosed, STATE_LABELS, PAUSED_TEXT,
    // a visit: recording it
    isVisit, Visit, VISIT_PATH, VISIT_CHANNEL, GIVE_UP_MS, MOST_WAITING, VISIT_TITLE, VISIT_AUTO_TITLE, VISIT_SIGNS,
    NAME_FIRST_TEXT, AGREE_FIRST_TEXT, NOT_STARTED_TEXT, START_SLOW_TEXT, NOT_DELETED_TEXT, LIST_AWAY_TEXT, VISIT_HERE_TEXT,
    VISIT_STAYS_TEXT, PAUSE_WHEN_TEXT, PHONE_TEXT, SAY_REST_TEXT, RESUME_WHEN_TEXT, NOT_WANTED_TEXT,
    NOT_WANTED_HELD_TEXT, NOT_OPEN_TEXT, VISIT_DISCARD_TEXT,
    STILL_TEXT, NOBODY_TEXT, COMES_BACK_TEXT, SIGN_IN_OVER_TEXT, OTHER_TAB_TEXT, ELSEWHERE_TEXT, NO_RELOAD_TEXT, HOUR_WAITS_TEXT,
    TRIED_AGAIN_TEXT, NO_TONES_TEXT, GOES_DARK_TEXT, WENT_ON,
    LEAVE_RUNNING_TEXT, LEAVE_SENDING_TEXT, LEAVE_LOST_TEXT, VISIT_LOST_TEXT, visitLines, visitView, visitStartView, showVisit,
    visitBusy,
    // a visit: what comes after its Finish
    VISIT_NOTE_FAILURES, VISIT_LIMIT_REACHED, VISIT_OVER_TEXT, VISIT_GONE_TEXT, AI_WROTE_TEXT, CONVERSATION_TEXT, CONVERSATION_COMES_TEXT,
    CONVERSATION_FAILED_TEXT, VisitPlayer, lengthOf, conversationView, drawConversation, readConversation,
    // the kinds of document, and the document
    AUTO, AUTO_TITLE, typeSelect, typeOf, typeChosen, stepsOf, reviewView, chooseView, failedView, signedView, signText,
    openItems, startEdit, saveEdit, closeEditor, send, askSign, signGo, SAVING_TEXT, SIGNING_TEXT, DISCARDING_TEXT,
    passkeysView, addPasskey, forBrowser, forServer, PASSKEY_DONE_TEXT, SETTING_UP_TEXT, NOT_SET_UP_TEXT, NOT_USED_TEXT,
    HAS_ONE_TEXT, NO_PASSKEYS_TEXT, UNANSWERED_TEXT,
    practiceView, savePractice, copyText, PRACTICE_TEXT, PRACTICE_OWNER_TEXT, SAVED_TEXT, NOT_SAVED_TEXT, COPIED_TEXT, NOT_COPIED_TEXT,
    NOT_READ_TEXT,
    CONFIRMING_TEXT, WORDS_LOST_TEXT, EDIT_OPEN_TEXT, EDIT_LOST_TEXT, DATE_PART_TEXT, ASK_OPEN_TEXT, ASK_EMPTY_TEXT, CORRECT_TEXT, REDRAWN_TEXT, PICK_FIRST_TEXT, CODING_WAITS_TEXT,
  };
}
if (typeof document !== 'undefined' && !(typeof module === 'object' && module.exports)) boot();
