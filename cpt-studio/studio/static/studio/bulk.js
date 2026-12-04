'use strict';
// CPT Studio, the bulk upload (studio/bulk.py; the owner's request of 2026-12-02): a practice's owner or reviewer uploads
// many PDFs at once. Each file is an ordinary upload (POST /api/encounters, with the batch's id and no date of service),
// one at a time, through every rule of the one-file upload; the page stops at the first refusal that stops every file
// after it - uploads paused by billing, the batch's limit, the session's end, a role that no longer uploads, a closed
// practice, another person's batch, a new build of the page - and says which files were not uploaded and why. Each
// uploaded file's date of service is read from the note before it is coded, by readings that must agree (studio.dates:
// the owner's D566); each settled date is shown with the readings that agreed on it, and the page lists only the few
// documents the readings could not settle, the date a third reading suggests filled in with the note's words, for a
// person to confirm with one click (or to choose another reading's date, type one, leave the file out, or have a date
// that was not read read again) in one list (GET /api/bulk, POST /api/bulk/dates). That list is drawn when the view
// opens and after the person's own acts: the view's refreshes never redraw it - a date being typed and the focus stay
// where they are (REFUTE-2's P-REDRAW) - they say when it has changed, and Confirm sends exactly what the person sees
// and chose in the rows drawn at the moment of the click, read from the page itself (OC4; REFUTE-3's PAGE-1: never a
// value a late answer put in the page's memory). A read is applied only when it is the newest one asked: an answer
// that comes back after a later one was asked is dropped whole. The view's upper part is drawn in parts, and only a
// part whose words changed is drawn again, so a button being pressed is never replaced under the pointer or the keys
// (PAGE-4), and the list below keeps its place on the screen while the parts above it grow (PAGE-7). It draws the view
// #bulk ("Upload many") through the page's registry, window.CPTStudio, and asks the server only through the registry's
// api (the build's header, the CSRF header, this origin, the page's own handling of a session that ended); its own
// refreshes are marked as polls, never the person's activity. A batch is bound to the practice it was started in (each
// file names it) and sends at most one file a second (nginx's upload zone). What the server sends is shown escaped, as
// sent: titles, states, dates and the note's own words that state them. One thing is kept in the browser, in this
// tab's session storage only, so a batch survives a sign-in or a reload: one batch a person, under that person's own key
// - the batch's id, its practice, its person, and each file's attempt key, state, insurance and document under a
// fingerprint of the file, never a file's name or a byte of it - never read for another person (another person's
// sign-in on the tab leaves it: REFUTE-2's L2), dropped once the batch is done or after a day; a batch of another
// practice is kept for when that practice is the person's again (PAGE-9).
// Everything above "browser wiring" is pure and tested under node (tests/frontend/bulk.test.cjs).

// Every name below stays in this block (strict): app.js, billing.js and this file share the page's one global scope
{
  const VIEW = 'bulk';
  const VIEW_HASH = '#bulk';
  const VIEW_TITLE = 'Upload many';
  const UPLOAD_URL = '/api/encounters';
  const LIST_URL = '/api/bulk';
  const DATES_URL = '/api/bulk/dates';
  const MAX_FILES = 200;  // the files one batch takes (the server takes each file on its own)
  const MAX_BYTES = 15 * 1024 * 1024;  // the one-file upload's own limit, which the server holds each file to
  const POLL_MS = 5000;
  // D621's fifth principle: an act's request is waited for this long (a confirm of 200 documents under billing takes
  // seconds), a file's upload longer (15 MB on a slow line); one not answered by then is said as not known
  const ACT_MS = 45000;
  const UPLOAD_MS = 180000;
  const PACE_MS = 1000;  // at most one file a second: nginx's upload zone takes 60 a minute per client
  const STORE_KEY = 'cptstudio.bulk.batch';  // this page's keys in this tab's session storage: STORE_KEY.<person>
  // a kept batch is dropped after a day: by then it is a batch nobody went on with (a file already in the practice is
  // answered as such by the server whatever batch it is sent in: REFUTE-3's MONEY-1)
  const STORE_MS = 24 * 60 * 60 * 1000;
  const INSURANCE = [['medicare', 'Medicare'], ['medicaid', 'Medicaid'], ['commercial', 'Commercial or other'],
    ['unknown', 'Not sure']];
  const INSURANCE_VALUES = INSURANCE.map(([value]) => value);
  const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
  const ISO_DAY = /^(\d{4})-(\d{2})-(\d{2})$/;
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const HTML_ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#x27;', '`': '&#x60;' };
  // the states a batch's row is still moving in: its date read, or its coding
  const MOVING = new Set(['reading_date', 'processing']);
  const READING = 'reading_date';
  const PROCESSING = 'processing';  // a document whose coding review is queued or running (studio.state)
  const WAITING = 'needs_date';
  const LEFT_OUT = 'left_out';
  // where a settled date came from: two readings agreeing, a third siding with one of them, or a person
  const SOURCES = { agreed: 'two readings agreed', referee: 'a third reading chose it', person: 'entered by a person' };
  // the readings, as the list names them: the note's text (a), the pages as printed (b), the third (c), both (ab)
  const READS = { a: 'The note\'s text', b: 'The pages as printed', c: 'A third reading', ab: 'Both readings' };

  const INTRO = 'Choose up to 200 PDF files. Each one is uploaded on its own, and its date of service is read from the '
    + 'note before it is coded. You confirm only the dates the readings cannot settle.';
  const READ_ONLY = 'Your role in this practice cannot upload documents or confirm their dates.';
  const ATTEST = 'I confirm these documents are synthetic and contain no real patient information.';
  const PDF_ONLY = 'Not a PDF: upload a Word or text file on its own, with its date of service.';
  const TOO_LARGE = 'Larger than 15 MB.';
  const EMPTY = 'The file is empty.';
  const TOO_MANY = `More than ${MAX_FILES} files were chosen; this one was not.`;
  const NOT_ATTESTED = 'Confirm that the documents are synthetic first.';
  const NONE_CHOSEN = 'Choose the PDF files to upload first.';
  const OFFLINE_TEXT = 'The server could not be reached. Check the connection, then try the files not uploaded again.';
  const SESSION_TEXT = 'Your session has ended. Sign in again, then try the files not uploaded again.';
  const OUTDATED_TEXT = 'CPT Studio was updated. Reload the page, then upload the files not uploaded again.';
  const ALREADY_TEXT = 'Already uploaded in this batch.';
  const BUSY_TEXT = 'Not uploaded yet: the server is taking many uploads at once. Try these again in a few minutes.';
  const UNKNOWN_TEXT = 'The server did not answer in a way this page can read.';
  const STOPPED_TEXT = 'You stopped the upload before this file.';
  const STOPPING_TEXT = 'Stopping after this file…';
  const LOADING_TEXT = 'Loading…';
  // the list's own reads: a failed one leaves the rows drawn as they are, and is tried again (REFUTE-3's PAGE-3)
  const LIST_OFFLINE = 'The server could not be reached, so the dates to confirm may be out of date. They are read again in a few seconds.';
  const LIST_FAILED = 'The dates to confirm could not be read just now. They are read again in a few seconds.';
  const CONFIRM_OFFLINE = 'The server could not be reached, so nothing was confirmed. Check the connection, then confirm again.';
  const OTHER_PRACTICE = 'This page shows another practice than the one you are signed in to. Reload the page.';
  const OTHER_PRACTICE_BUSY = 'You are now signed in to another practice. This batch goes on in the practice it was started in; reload the page once it is sent.';
  const OTHER_KEPT = 'An upload you started in another practice stopped before every file was sent. It is offered again when that practice is yours.';
  const CONFIRM_NONE = 'Enter a date, or choose Leave out, for at least one document first.';
  // a box that shows what is no whole date (typed in part, a day no calendar has, a year typed short or long): never
  // sent as nothing, unsaid
  const BAD_DATE_TEXT = 'A date box shows something that is not a whole date of service (month, day and full year). Finish it or clear it, then confirm.';
  const FORGET_TEXT = 'Start a new batch instead';
  const REST_TEXT = 'Upload the rest as another batch';
  const CHANGED_TEXT = 'The dates to confirm have changed since this list was drawn.';
  const SHOW_TEXT = 'Show the new list';
  const AGAIN_TEXT = 'Upload these again anyway';
  // the batch's own Stop: every file of it still being read, coded, or waiting for a paused reading to resume
  // (REFUTE-4's R4-QUEUE-2 and R4-MONEY-1: a file past its reading, or held, could not be stopped from the batch)
  const STOP_READS_TEXT = 'Stop this batch';
  const NOT_MATCHED_TEXT = 'None of these files is one of the batch that stopped (by its name, size and last change). They go on in that batch: a file it already holds is not uploaded again.';
  // why a document waits for a person (date_read.reason): a few plain sentences, never the reason's own word, and
  // none of them says anything of a date it offers but what the readings said
  const REASONS = {
    unsure: 'A third reading could not settle the date of service. Check it.',
    no_date: 'No reading found the date of service in this note. Enter it, or leave the file out.',
    old: 'The readings found no date in the two years before the upload. Check it.',
    stopped: 'Reading the date was stopped.',
    billing: 'The date was read, but coding could not start for billing. Confirm it once billing allows it.',
    not_started: 'The date was read, but coding could not start. Confirm it to start coding.',
    // a held date is read again by itself once reading resumes, and coding then starts with no one's confirm if the
    // readings settle it: said so, never "coding starts once it is confirmed" (REFUTE-4's R4-MONEY-1)
    hold: 'Reading dates is paused on this installation. Once it resumes this date is read again, and coding starts if the readings settle it; you can enter it now, or leave the file out.',
    unknown: 'A reading of this date was sent, but whether it was answered is not known.',
  };
  const NOT_READ_TEXT = 'The date could not be read automatically this time.';
  const AGAIN_NOTE = 'It can be read again.';
  // a reading whose outcome is unknown is not sent again before an operator's check; the others are read again around it
  // (REFUTE-4's DATE4-2: a Read again before the check sent nothing and closed the way for good)
  const CHECK_NOTE = 'A reading whose outcome is not known is not sent again before an operator has checked it.';
  // a drawn row the server now has otherwise, marked in place (REFUTE-4's R4-PAGE-3)
  const ROW_CHANGED_TEXT = 'Changed since this list was drawn: Show the new list to see it as it is now.';
  // Each act's own words (D621's sixth principle) for nothing done, the server not reached, its refusal, no answer in
  // time - never another act's (REFUTE-6's R6-PAGE-4)
  const ACTS = {
    confirm: { none: 'Nothing was confirmed.', offline: CONFIRM_OFFLINE, failed: 'Nothing was confirmed:',
      late: 'whether your dates were confirmed', refused: 'not confirmed' },
    again: { none: 'No date was read again.', offline: 'The server could not be reached, so no date was read again. Check the connection, then try again.',
      failed: 'No date was read again:', late: 'whether the dates are read again', refused: 'not read again' },
    stop: { none: 'Nothing was stopped.', offline: 'The server could not be reached, so nothing was stopped. Check the connection, then press Stop again.',
      failed: 'Nothing was stopped:', late: 'whether it was stopped' },
    show: { none: 'The dates to confirm are shown as they are now.', offline: 'The server could not be reached, so the list is shown as it was. Try again in a moment.',
      failed: 'The list could not be read just now, so it is shown as it was:', late: 'what the list holds now' },
  };
  const LATE_TEXT = 'The server did not answer within {s} seconds, so {what} is not known. It is read again: check it before you act again.';
  const UPLOAD_LATE = 'The server did not answer within 3 minutes, so whether this file was uploaded is not known. Try the files not uploaded again: a file the server already has is not uploaded twice.';
  const READ_NONE = 'There is no date to read again now: each one shown is being read, or shows a date of your own.';
  // the going card's words for a batch drawn there that nothing reads or codes any more, and for one it does not show yet
  const GOING_ENDED = 'Nothing of this batch is being read or coded now.';
  const GOING_NEW = 'Another batch of yours is still going: Show the new list to see its Stop.';
  const DROP_WAIT = 'The files dropped were not taken: drop them again once this is answered.';

  // --- pure: words, values and markup ---------------------------------------------------------------------------------

  function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"'`]/g, char => HTML_ESCAPES[char]);
  }

  function isObject(value) {
    return Boolean(value) && typeof value === 'object' && !Array.isArray(value);
  }

  function text(value) {
    return typeof value === 'string' ? value : '';
  }

  // "Sep 14, 2026" for a real YYYY-MM-DD; '' for anything else
  function dayText(value) {
    const match = ISO_DAY.exec(text(value));
    if (!match) return '';
    const [year, month, day] = [Number(match[1]), Number(match[2]), Number(match[3])];
    if (year < 1000) return '';  // a year typed short is no year this page reads (REFUTE-4's R4-PAGE-7)
    const date = new Date(Date.UTC(year, month - 1, day));
    if (date.getUTCFullYear() !== year || date.getUTCMonth() !== month - 1 || date.getUTCDate() !== day) return '';
    return `${MONTHS[month - 1]} ${day}, ${year}`;
  }

  function sizeText(bytes) {
    if (!Number.isInteger(bytes) || bytes < 0) return '';
    if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  // A version 4 UUID from 16 random bytes (``random``: a function of a count giving that many bytes)
  function newKey(random) {
    const bytes = Array.from(random(16), value => value & 255);
    bytes[6] = (bytes[6] & 15) | 64;
    bytes[8] = (bytes[8] & 63) | 128;
    const hex = bytes.map(value => value.toString(16).padStart(2, '0')).join('');
    return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
  }

  // The files chosen, as the batch takes them: a PDF by its name, of at most MAX_BYTES and not empty, the first
  // MAX_FILES of them; every other is refused here, with why (the server refuses them too)
  function pickFiles(list, insurance = 'unknown', random = null) {
    const files = [];
    const refused = [];
    for (const file of Array.from(list || [])) {
      const name = text(file?.name) || 'file';
      if (!/\.pdf$/i.test(name)) refused.push({ name, why: PDF_ONLY });
      else if (!Number.isInteger(file.size) || file.size < 1) refused.push({ name, why: EMPTY });
      else if (file.size > MAX_BYTES) refused.push({ name, why: TOO_LARGE });
      else if (files.length >= MAX_FILES) refused.push({ name, why: TOO_MANY });
      else files.push({ name, size: file.size, file, insurance, key: random ? newKey(random) : '', status: 'waiting', why: '', id: '' });
    }
    return { files, refused };
  }

  // A file's fingerprint (53 bits, hex): its name, size and last change folded together, so a file chosen again after a
  // sign-in or a reload finds its attempt key - and the name itself is never kept
  function fingerprint(file) {
    const value = `${text(file?.name)}\u0000${Number(file?.size) || 0}\u0000${Number(file?.lastModified) || 0}`;
    let h1 = 0xdeadbeef;
    let h2 = 0x41c6ce57;
    for (let i = 0; i < value.length; i += 1) {
      const code = value.charCodeAt(i);
      h1 = Math.imul(h1 ^ code, 2654435761);
      h2 = Math.imul(h2 ^ code, 1597334677);
    }
    h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
    h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
    return (4294967296 * (2097151 & h2) + (h1 >>> 0)).toString(16).padStart(14, '0');
  }

  // One file's upload as the page posts it: the file, its insurance, the batch and the practice it was started in, its
  // attempt's key (the same on every try of this file, so a try whose answer was lost answers the document the first
  // made), the attestation - and, for a file the practice already holds that the person chose to upload again anyway
  // (MONEY-1), that choice
  function uploadForm(entry, batch, practice, Form = FormData) {
    const form = new Form();
    form.append('file', entry.file, entry.name);
    form.append('insurance', INSURANCE_VALUES.includes(entry.insurance) ? entry.insurance : 'unknown');
    form.append('batch', batch);
    form.append('workspace', practice);
    form.append('client_key', entry.key);
    form.append('synthetic_attestation', 'yes');
    if (entry.again === true) form.append('again', 'yes');
    return form;
  }

  // What this tab keeps of a batch (session storage, STORE_KEY): its id, practice and person, when, and each file's
  // fingerprint, attempt key, state (uploaded, pending, done: refused on its own) and document - no name, no byte
  function batchRecord(m, user, now) {
    const files = [...m.record.entries()].map(([h, item]) => ({ h, key: item.key, status: item.status, id: item.id,
      insurance: item.insurance }));
    return JSON.stringify({ v: 1, user, practice: m.batchPractice, batch: m.batch, at: now, files });
  }

  // A kept batch, read back defensively: null unless it is this person's, in this practice, less than a day old, and
  // every part of it is one this page wrote ({other: true} for this person's batch of another practice: kept, not
  // offered here - PAGE-9)
  function readRecord(raw, user, practice, now) {
    let value;
    try { value = JSON.parse(text(raw)); } catch { return null; }
    if (!isObject(value) || value.v !== 1 || !user || value.user !== user || !practice || !UUID.test(text(value.practice))
      || !UUID.test(text(value.batch)) || !Number.isFinite(value.at) || now - value.at > STORE_MS || now < value.at
      || !Array.isArray(value.files) || value.files.length > MAX_FILES) return null;
    const files = new Map();
    for (const item of value.files) {
      if (!isObject(item) || !/^[0-9a-f]{14}$/.test(text(item.h)) || !UUID.test(text(item.key))
        || !['uploaded', 'pending', 'done'].includes(item.status) || (item.status === 'uploaded' && !UUID.test(text(item.id)))) return null;
      files.set(item.h, { key: item.key, status: item.status, id: item.status === 'uploaded' ? item.id : '',
        insurance: INSURANCE_VALUES.includes(item.insurance) ? item.insurance : 'unknown' });
    }
    if (value.practice !== practice) return { other: true, batch: value.batch, practice: value.practice, files };
    return { batch: value.batch, practice: value.practice, files };
  }

  // What one file's answer means for the batch: uploaded; refused, this file alone (the server's own sentence - a file
  // the practice already holds names its document, MONEY-1); or stopped - every file after it is not tried - with the
  // sentence that says why
  function outcome(answer) {
    const status = isObject(answer) && Number.isInteger(answer.status) ? answer.status : 0;
    const body = isObject(answer) && isObject(answer.body) ? answer.body : {};
    if (status === 201 && typeof body.id === 'string' && UUID.test(body.id)) return { kind: 'uploaded', id: body.id };
    // a file the batch already holds (the same bytes, sent again after a sign-in): its document, nothing made again
    if (status === 200 && body.already_uploaded === true && typeof body.id === 'string' && UUID.test(body.id)) {
      return { kind: 'uploaded', id: body.id, already: true };
    }
    if (status === 0) return { kind: 'stop', reason: 'offline', text: OFFLINE_TEXT };
    if (status === -1) return { kind: 'stop', reason: 'late', text: UPLOAD_LATE };  // no answer in time (the fifth)
    if (status === 401) return { kind: 'stop', reason: 'session', text: SESSION_TEXT };
    if (status === 409 && body.error_code === 'client_outdated') return { kind: 'stop', reason: 'outdated', text: OUTDATED_TEXT };
    if (status === 409 && isObject(body.details) && typeof body.details.billing === 'string') {
      return { kind: 'stop', reason: 'billing', text: text(body.error) || UNKNOWN_TEXT };
    }
    // the batch full, another person's batch (REFUTE-2's P-PERSON), the practice closed (L1): every file after it too
    const bulkStop = isObject(body.details) && ['batch_full', 'batch_person', 'closed', 'batch_stopped'].includes(body.details.bulk)
      ? body.details.bulk : '';
    if ((status === 409 || status === 400) && bulkStop) return { kind: 'stop', reason: bulkStop, text: text(body.error) || UNKNOWN_TEXT };
    // a batch's own limit: one batch at a time a person (the server's rate_limited, with the seconds to wait) - whether
    // the other batch still uploads or has just ended (W1) - and a 429 with no such answer is nginx's
    if (status === 429) {
      const seconds = Number.isInteger(body.retry_after) && body.retry_after > 0 ? body.retry_after : null;
      if (seconds === null) return { kind: 'stop', reason: 'limit', retryAfter: null, text: BUSY_TEXT };
      const wait = seconds < 90 ? `${seconds} seconds` : `about ${Math.ceil(seconds / 60)} minutes`;
      return { kind: 'stop', reason: 'limit', retryAfter: seconds,
        text: `Not uploaded yet: CPT Studio takes one batch at a time, and another batch of yours had a file uploaded just now. Try these again in ${wait}.` };
    }
    if (status === 403 && body.error === 'password_change_required') return { kind: 'stop', reason: 'session', text: SESSION_TEXT };
    // the member's role no longer uploads: every file after this one would be refused the same way
    if (status === 403) return { kind: 'stop', reason: 'role', text: text(body.error) || READ_ONLY };
    if (status === 409 && isObject(body.details) && body.details.bulk === 'uploaded_earlier') {
      const earlier = typeof body.details.document === 'string' && UUID.test(body.details.document) ? body.details.document : '';
      return { kind: 'refused', earlier: earlier || true, text: text(body.error) || UNKNOWN_TEXT };
    }
    if ([400, 404, 409, 413].includes(status)) return { kind: 'refused', text: text(body.error) || UNKNOWN_TEXT };
    return { kind: 'stop', reason: 'server', text: text(body.error) || UNKNOWN_TEXT };
  }

  function counts(entries) {
    const out = { waiting: 0, uploading: 0, uploaded: 0, refused: 0, not_uploaded: 0 };
    for (const entry of entries) out[entry.status] = (out[entry.status] || 0) + 1;
    return out;
  }

  // The batch in one plain sentence: how many uploaded, and how many not
  function summaryText(entries, busy) {
    const n = counts(entries);
    const total = entries.length;
    if (busy) return `Uploading ${n.uploaded + n.refused + n.not_uploaded + 1} of ${total}…`;
    const missing = n.refused + n.not_uploaded;
    const head = `${total} file${total === 1 ? '' : 's'}: ${n.uploaded} uploaded`;
    return missing ? `${head}, ${missing} not uploaded.` : `${head}.`;
  }

  // A row of GET /api/bulk, read defensively: null when it is not one this page can show
  function readRow(row) {
    if (!isObject(row) || typeof row.id !== 'string' || !UUID.test(row.id) || typeof row.state !== 'string') return null;
    const date = isObject(row.date) ? row.date : {};
    const found = Array.isArray(date.found) ? date.found.filter(item => isObject(item) && dayText(item.date)
      && typeof item.quote === 'string') : [];
    const suggested = isObject(date.suggested) && dayText(date.suggested.date) ? date.suggested : null;
    return { id: row.id, title: text(row.title) || 'Untitled document', state: row.state,
      label: text(row.state_label) || row.state, service_date: dayText(row.service_date) ? row.service_date : null,
      corrected: dayText(row.service_date_corrected) ? row.service_date_corrected : null,
      source: Object.hasOwn(SOURCES, date.source) ? date.source : null, quote: text(date.quote), reason: text(date.reason),
      reads: Array.isArray(date.reads) ? date.reads.filter(name => ['a', 'b', 'c'].includes(name)) : [],
      found: suggested ? found.filter(item => item.date !== suggested.date) : found, suggested,
      again: date.again === true, checking: date.checking === true, mine: row.mine === true,
      batch: UUID.test(text(row.batch)) ? row.batch : '' };
  }

  // A list answer: its rows, its practice, and - for the list of dates to confirm - how many documents wait in the
  // practice in all, and the batches they are in (REFUTE-3's PAGE-5: a list that shows fewer than wait says so)
  function readList(body) {
    if (!isObject(body) || !Array.isArray(body.documents)) return null;
    const rows = body.documents.map(readRow).filter(Boolean);
    const batches = Array.isArray(body.batches) ? body.batches.filter(item => isObject(item) && UUID.test(text(item.batch))
      && Number.isInteger(item.waiting) && item.waiting > 0).map(item => ({ batch: item.batch, waiting: item.waiting,
      mine: item.mine === true, since: text(item.since).slice(0, 10) })) : [];
    const total = Number.isInteger(body.needs_date) && body.needs_date >= 0 ? body.needs_date : null;
    const count = value => (Number.isInteger(value) && value > 0 ? value : 0);
    const going = Array.isArray(body.going) ? body.going.filter(item => isObject(item) && UUID.test(text(item.batch)))
      .map(item => ({ batch: item.batch, since: text(item.since).slice(0, 10), reading: count(item.reading),
        coding: count(item.coding), held: count(item.held), workspace: UUID.test(text(item.workspace)) ? item.workspace : '',
        practice: text(item.practice) })).filter(item => item.reading + item.coding + item.held > 0) : [];
    return { rows, workspace: text(body.workspace), total, batches, going };
  }

  function reasonText(reason) {
    if (Object.hasOwn(REASONS, reason)) return REASONS[reason];
    return reason ? NOT_READ_TEXT : '';
  }

  // Where a settled date came from, in words, with the note's own words that state it (a person corrects it on the
  // document, the row's link; a date corrected there is the one shown, said so: REFUTE-3's PAGE-11)
  function dateMarkup(row) {
    if (row.corrected) return `<strong>${escapeHtml(dayText(row.corrected))}</strong> <span class="bulk-source">corrected on the document</span>`;
    if (!row.service_date) return '';
    const day = `<strong>${escapeHtml(dayText(row.service_date))}</strong>`;
    if (row.source === 'person') return `${day} <span class="bulk-source">${SOURCES.person}</span>`;
    if (row.source && row.quote) {
      return `${day} <span class="bulk-source">${escapeHtml(SOURCES[row.source])}:</span> <q>${escapeHtml(row.quote)}</q>`;
    }
    if (row.source) return `${day} <span class="bulk-source">${escapeHtml(SOURCES[row.source])}</span>`;
    return day;
  }

  function insuranceSelect(name, chosen, label, disabled = false) {
    return `<label class="bulk-insurance"><span class="bulk-sr">${escapeHtml(label)}</span><select name="${escapeHtml(name)}"${disabled ? ' disabled' : ''}>`
      + INSURANCE.map(([value, words]) => `<option value="${value}"${value === chosen ? ' selected' : ''}>${escapeHtml(words)}</option>`).join('')
      + '</select></label>';
  }

  const ENTRY_WORDS = { waiting: 'Waiting', uploading: 'Uploading…', uploaded: 'Uploaded', refused: 'Not uploaded',
    not_uploaded: 'Not uploaded' };

  // A file's row of the batch's table, its words apart from its controls: its document's state as a label, then the
  // rest - its date and where it came from, why it waits, what the person's last act did to it, why it was not uploaded
  // (a refresh writes these in place, never the row's controls: D621's eighth principle)
  function entryLabel(entry, rowsById) {
    const row = entry.id ? rowsById.get(entry.id) : null;
    return row ? row.label : (ENTRY_WORDS[entry.status] || '');
  }

  function entryWords(entry, ui, rowsById) {
    const row = entry.id ? rowsById.get(entry.id) : null;
    if (!row) return (entry.why ? `<small>${escapeHtml(entry.why)}</small>` : '') + (entry.gone ? '<small>No longer among the practice\'s documents.</small>' : '');
    const date = dateMarkup(row);
    let words = date ? `<small>${date}</small>` : row.state === WAITING ? `<small>${escapeHtml(reasonText(row.reason))}</small>` : '';
    // what the person's last act did to this file, in its own words (a Stop's refusal named for each file)
    const result = ui.results.get(row.id);
    if (result) words += `<small class="bulk-result" data-outcome="${escapeHtml(result.outcome)}">${escapeHtml(result.text)}</small>`;
    return words;
  }

  const docHref = id => (UUID.test(text(id)) ? `#doc/${encodeURIComponent(id)}` : '');

  // A file's row: its controls drawn once - its document's link and the earlier document's there from the start, shown
  // once known - so a refresh only ever writes words in it (D621's eighth principle; REFUTE-6's R6-PAGE-6)
  function entryMarkup(entry, index, ui, rowsById) {
    const label = escapeHtml(entryLabel(entry, rowsById));
    const earlier = typeof entry.earlier === 'string' ? entry.earlier : '';
    const insurance = ui.perFile && entry.status === 'waiting' && !ui.busy
      ? insuranceSelect(`insurance-${index}`, entry.insurance, `Insurance of ${entry.name}`)
      : escapeHtml((INSURANCE.find(([value]) => value === entry.insurance) || INSURANCE[3])[1]);
    return `<tr data-entry="${index}" data-status="${escapeHtml(entry.status)}"><td>${escapeHtml(entry.name)}<small>${escapeHtml(sizeText(entry.size))}</small></td>`
      + `<td>${insurance}</td><td><span data-label="${index}"${entry.id ? ' hidden' : ''}>${label}</span>`
      + `<a data-link="${index}" href="${escapeHtml(docHref(entry.id))}"${entry.id ? '' : ' hidden'}>${label}</a>`
      + `<span data-words="${index}">${entryWords(entry, ui, rowsById)}</span>`
      + `<a data-earlier="${index}" href="${escapeHtml(docHref(earlier))}"${earlier ? '' : ' hidden'}><small>Open the document uploaded earlier</small></a></td></tr>`;
  }

  // The batch's card in parts: how far it got (words), each file's row (the table: controls drawn by the person's acts
  // alone, words written in place by a refresh), what was not uploaded and why (words), its buttons (actionsMarkup)
  function batchHeadMarkup(ui) {
    if (!ui.entries.length) return '';
    return `<div class="section-heading"><p id="bulkSummary">${escapeHtml(summaryText(ui.entries, ui.busy))}</p></div>`
      + (ui.stopped ? `<p class="bulk-stopped" id="bulkStopped">${escapeHtml(ui.stopped)}</p>` : '')
      + (ui.matchNote ? `<p class="bulk-stopped">${escapeHtml(ui.matchNote)}</p>` : '');
  }

  function batchTableMarkup(ui) {
    if (!ui.entries.length) return '';
    const rowsById = new Map(ui.rows.map(row => [row.id, row]));
    return '<div class="bulk-scroll"><table class="bulk-table"><thead><tr><th scope="col">File</th><th scope="col">Insurance</th><th scope="col">Status</th></tr></thead>'
      + `<tbody>${ui.entries.map((entry, index) => entryMarkup(entry, index, ui, rowsById)).join('')}</tbody></table></div>`;
  }

  function batchFootMarkup(ui) {
    const missing = ui.entries.filter(entry => entry.status === 'refused' || entry.status === 'not_uploaded');
    return missing.length && !ui.busy ? `<div class="bulk-missing"><h3>Not uploaded (${missing.length})</h3><ul>${missing.map(entry => `<li>${escapeHtml(entry.name)}: ${escapeHtml(entry.why)}</li>`).join('')}</ul></div>` : '';
  }

  // Whether this page's own card offers the Stop of the batches it holds (a batch it started, or a kept one it goes on
  // with): their Stop is there, and the going card leaves them to it
  const cardStops = ui => ui.canReview && ui.entries.length > 0 && (UUID.test(ui.batch) || ui.batches.length > 0);

  // The batch's buttons, a part of their own that no refresh draws again (PAGE-4; D621's eighth principle): while the
  // files go, Stop after this file; after it, what can be done next - the batch's Stop whatever its last read showed,
  // the server answering what it reaches (REFUTE-6's R6-PAGE-6: a Stop taken away by a refresh took a press with it)
  function actionsMarkup(ui) {
    if (!ui.entries.length) return '';
    if (ui.busy) {
      return ui.stopAsked ? `<button type="button" class="button secondary" data-bulk="stop" aria-disabled="true">${escapeHtml(STOPPING_TEXT)}</button>`
        : '<button type="button" class="button secondary" data-bulk="stop">Stop after this file</button>';
    }
    // nothing to try again in a closed practice, another person's batch, or a batch the person stopped: every file would
    // be refused the same way
    const retry = ui.entries.some(entry => entry.status === 'not_uploaded') && !['closed', 'batch_person', 'batch_stopped'].includes(ui.stopReason);
    const again = ui.entries.some(entry => entry.status === 'refused' && entry.earlier);
    return (retry ? `<button type="button" class="button primary" data-bulk="retry">${ui.stopReason === 'batch_full' ? REST_TEXT : 'Try the files not uploaded again'}</button>` : '')
      + (again ? `<button type="button" class="button secondary" data-bulk="again">${escapeHtml(AGAIN_TEXT)}</button>` : '')
      + (cardStops(ui) ? `<button type="button" class="button secondary" data-bulk="stopreads">${escapeHtml(STOP_READS_TEXT)}</button>` : '')
      + '<button type="button" class="button secondary" data-bulk="clear">Choose other files</button>';
  }

  // The person's own batches the server says a Stop still reaches - in every practice where they may stop them - but
  // those this page's card offers: each with its Stop, from the server, never from this tab's record alone (D612's
  // fourth principle; REFUTE-5's R5-MONEY-1, REFUTE-6's R6-MONEY-2). Drawn by the person's acts, and by a refresh only
  // into an empty card; a refresh writes each one's words in place (D621's eighth principle)
  function goingShown(ui) {
    return ui.going.filter(item => !(cardStops(ui) && (ui.batches.includes(item.batch) || item.batch === ui.batch)));
  }

  function goingMarkup(ui) {
    const going = goingShown(ui);
    if (!going.length) return '';
    return '<section class="card bulk-going" aria-labelledby="bulkGoingTitle"><div class="section-heading"><h2 id="bulkGoingTitle" tabindex="-1">Your batches still going</h2></div><ul class="bulk-going-list">'
      + going.map(item => `<li data-going="${escapeHtml(item.batch)}"><span data-going-words="${escapeHtml(item.batch)}">${escapeHtml(goingText(item, ui.practice))}</span> <button type="button" class="button secondary" data-bulk="stopbatch" data-batch="${escapeHtml(item.batch)}">${escapeHtml(STOP_READS_TEXT)}</button></li>`).join('')
      + '</ul></section>';
  }

  // a batch going in words: its day, its practice when it is not this page's, what its files do
  function goingText(item, practice) {
    const parts = [[item.reading, 'being read'], [item.coding, 'being coded'], [item.held, 'held for a paused reading']]
      .filter(([count]) => count > 0).map(([count, words]) => `${count} ${words}`);
    const where = item.practice && item.workspace && item.workspace !== practice ? ` in ${item.practice}` : '';
    return `Your batch${dayText(item.since) ? ` of ${dayText(item.since)}` : ''}${where}: ${parts.join(', ')}.`;
  }

  // A batch this tab kept (a sign-in or a reload came between): how far it got, and how to go on with it
  function restoredText(record) {
    const all = [...record.files.values()];
    const uploaded = all.filter(item => item.status === 'uploaded').length;
    return `An upload of ${all.length} file${all.length === 1 ? '' : 's'} stopped before every file was sent: ${uploaded} `
      + `${uploaded === 1 ? 'was' : 'were'} uploaded. Choose the same files again to go on with it: the files already uploaded are not sent again.`;
  }

  function chooserMarkup(ui) {
    if (ui.entries.length) return '';
    return '<section class="card bulk-choose" aria-labelledby="bulkChooseTitle"><div class="section-heading"><h2 id="bulkChooseTitle" tabindex="-1">Choose the files</h2></div>'
      + (ui.restored ? `<div class="bulk-restored" role="status"><p>${escapeHtml(restoredText(ui.restored))}</p>`
        + `<button type="button" class="button secondary" data-bulk="forget">${escapeHtml(FORGET_TEXT)}</button></div>` : '')
      + (ui.keptElsewhere ? `<p class="bulk-muted">${escapeHtml(OTHER_KEPT)}</p>` : '')
      + '<label class="drop-zone bulk-drop"><input type="file" id="bulkFiles" accept=".pdf,application/pdf" multiple>'
      + '<strong>Choose PDF files</strong><span>or drop them here · up to 200 · up to 15 MB each</span></label>'
      + (ui.refused.length ? `<div class="bulk-missing"><h3>Not taken (${ui.refused.length})</h3><ul>${ui.refused.map(item => `<li>${escapeHtml(item.name)}: ${escapeHtml(item.why)}</li>`).join('')}</ul></div>` : '')
      + (ui.error ? `<p class="form-error" role="alert">${escapeHtml(ui.error)}</p>` : '')
      + '</section>';
  }

  // The files still to send (a kept batch's files already uploaded are never sent again: REFUTE-3's PAGE-13)
  function toSend(entries) {
    return entries.filter(entry => entry.status === 'waiting').length;
  }

  function settingsMarkup(ui) {
    if (!ui.entries.length || ui.started) return '';
    const n = toSend(ui.entries);
    const already = ui.entries.length - n;
    return '<section class="card bulk-settings" aria-labelledby="bulkSettingsTitle"><div class="section-heading"><h2 id="bulkSettingsTitle" tabindex="-1">Insurance and upload</h2></div>'
      + '<fieldset class="bulk-mode"><legend>Insurance</legend>'
      + `<label><input type="radio" name="bulkMode" value="same"${ui.perFile ? '' : ' checked'}> The same for all</label> `
      // the one select is used only for "the same for all": chosen for each file, it is not in use (PAGE-2)
      + insuranceSelect('bulkInsurance', ui.insurance, 'Insurance for every file', ui.perFile)
      + `<label><input type="radio" name="bulkMode" value="each"${ui.perFile ? ' checked' : ''}> Choose for each file</label></fieldset>`
      + `<label class="bulk-check"><input type="checkbox" id="bulkAttest"${ui.attested ? ' checked' : ''}> ${escapeHtml(ATTEST)}</label>`
      + (billingText(ui.billing, n) ? `<p class="bulk-billing" id="bulkBilling">${escapeHtml(billingText(ui.billing, n))}</p>` : '')
      + (ui.error ? `<p class="form-error" role="alert">${escapeHtml(ui.error)}</p>` : '')
      + `<div class="bulk-actions"><button type="button" class="button primary" data-bulk="upload">Upload ${n} file${n === 1 ? '' : 's'}</button>`
      + (already ? `<span class="bulk-muted">${already} already uploaded</span>` : '') + '</div></section>';
  }

  // Billing's word before a batch starts (the session's billing block, the server's own figures; nothing while billing
  // is off): uploads paused, or fewer documents left than files to send; the server still decides each file. A block
  // that reads paused while uploads are taken (can_upload: billing records and refuses nothing) says nothing of either:
  // no file is stopped (REFUTE-3's MONEY-3, billing.js's own reading)
  function billingText(block, files) {
    if (!isObject(block) || (block.paused && block.can_upload === true)) return '';
    if (block.paused === 'funds' || block.paused === 'bill_overdue') return 'Uploads are paused for this practice, so no file can be uploaded now.';
    const left = block.documents_left;
    if (block.method === 'prepaid' && Number.isInteger(left) && left >= 0 && left < files) {
      return `What is available covers ${left} more document${left === 1 ? '' : 's'}: the upload stops after the ${left === 1 ? 'first' : `first ${left}`}, and says which files were not uploaded.`;
    }
    return '';
  }

  // A row's date as the page's memory holds it: the person's own choice, else the date a reading suggested (prefilled:
  // one click). What a Confirm sends is read from the rows drawn on the page (seen), never from here, where the page can
  function chosenDate(row, typed) {
    const suggested = row.suggested ? row.suggested.date : '';
    const entry = typed.get(row.id);
    if (!entry) return { date: suggested, leave: false };
    // Leave out ticked on a row the person never changed: no date of theirs - its box shows the row's suggestion as the
    // list has it now, never a superseded reading's (REFUTE-4's R4-PAGE-2)
    return entry.own || !entry.leave ? entry : { ...entry, date: suggested };
  }

  // A batch to pick, when the list shows fewer documents than wait (PAGE-5): the person's own first
  function batchOption(item, chosen) {
    const whose = item.mine ? 'Your batch' : 'A colleague\'s batch';
    const since = dayText(item.since) ? ` of ${dayText(item.since)}` : '';
    return `<option value="${escapeHtml(item.batch)}"${item.batch === chosen ? ' selected' : ''}>${escapeHtml(`${whose}${since}: ${item.waiting} waiting`)}</option>`;
  }

  // The documents waiting for a person's date: one compact list - the rows drawn when it was last drawn
  // (ui.listed) - and its buttons. Each row: why it waits, the date a reading suggests filled in with the note's words,
  // the readings' own dates to pick with one click, each named by its reading, a date box and Leave out - each named by
  // its document (PAGE-8)
  function pendingMarkup(ui) {
    const rows = ui.listed.filter(row => row.state === WAITING);
    const total = Number.isInteger(ui.total) && !ui.listBatch ? Math.max(ui.total, rows.length) : rows.length;
    const choose = (total > rows.length || Boolean(ui.listBatch)) && ui.batchesWaiting.length > 0;
    if (!rows.length && !choose) return '';
    const can = ui.canReview;
    const items = rows.map(row => {
      const typed = chosenDate(row, ui.typed);
      const result = ui.results.get(row.id);
      const chips = row.found.map(item => ({ date: item.date,
        words: `${READS[item.read] ? `${READS[item.read]}: ` : ''}${dayText(item.date)}, “${text(item.quote)}”${text(item.event) ? ` (the pages say: ${text(item.event)}${item.this_encounter === false ? ', not the visit of this note' : ''})` : ''}` }));
      const pick = row.suggested;
      const read = pick ? `<p class="bulk-read">Suggested by ${pick.read === 'ab' ? 'both readings' : 'a third reading'}: <strong>${escapeHtml(dayText(pick.date))}</strong>`
        + `${text(pick.quote) ? ` from <q>${escapeHtml(text(pick.quote))}</q>` : ''}${text(pick.why) ? `<small>${escapeHtml(text(pick.why))}</small>` : ''}</p>` : '';
      const title = escapeHtml(row.title);
      return `<li class="bulk-pending-row" data-pending="${escapeHtml(row.id)}"><div><a href="#doc/${escapeHtml(encodeURIComponent(row.id))}">${title}</a>`
        + `<small>${escapeHtml(reasonText(row.reason))}${row.again ? ` ${escapeHtml(AGAIN_NOTE)}` : ''}${row.checking ? ` ${escapeHtml(CHECK_NOTE)}` : ''}</small>`
        + `<small class="bulk-row-changed" data-changed="${escapeHtml(row.id)}"${ui.changedRows?.has(row.id) ? '' : ' hidden'}>${escapeHtml(ROW_CHANGED_TEXT)}</small>`
        + read
        + (chips.length ? `<div class="bulk-chips"><span class="bulk-chips-label">${pick ? 'Other readings:' : 'The readings:'}</span>${chips.map(chip => (can
          ? `<button type="button" class="chip" data-bulk="pick" data-id="${escapeHtml(row.id)}" data-date="${escapeHtml(chip.date)}">${escapeHtml(chip.words)}</button>`
          : `<span class="chip">${escapeHtml(chip.words)}</span>`)).join('')}</div>` : '')
        // what became of the row at the person's last confirm, its place drawn always: written in place the moment the
        // confirm is answered, whether or not the list can be read after it (R4A-2)
        + `<small class="bulk-result" data-result="${escapeHtml(row.id)}"${result ? ` data-outcome="${escapeHtml(result.outcome)}"` : ' hidden'}>${result ? escapeHtml(result.text) : ''}</small>`
        + '</div>'
        + (can ? `<div class="bulk-confirm"><label><span>Date of service</span><input type="date" data-bulk-date="${escapeHtml(row.id)}" aria-label="Date of service of ${title}" value="${escapeHtml(typed.date)}"${typed.leave ? ' disabled' : ''}></label>`
          + `<label class="bulk-check"><input type="checkbox" data-bulk-leave="${escapeHtml(row.id)}" aria-label="Leave out ${title}"${typed.leave ? ' checked' : ''}> Leave out</label></div>` : '')
        + '</li>';
    }).join('');
    const again = can ? rows.filter(row => row.again).length : 0;
    return `<section class="card bulk-pending" aria-labelledby="bulkPendingTitle"><div class="section-heading"><h2 id="bulkPendingTitle" tabindex="-1">Dates to confirm</h2><span class="small-badge">${total}</span>`
      + '<p>The readings of these notes did not settle their date of service. The date a reading suggests is filled in: confirm it, choose another reading\'s date, enter another, or leave the file out. Coding starts once a date is confirmed, or once a paused reading resumes and settles it.</p></div>'
      + (choose ? `<p class="bulk-muted">${escapeHtml(ui.listBatch ? 'The list shows one batch\'s documents.' : `${total} documents wait for their date; the list shows ${rows.length}.`)} <label>Show <select name="bulkListBatch"><option value="">Every batch, yours first</option>${ui.batchesWaiting.map(item => batchOption(item, ui.listBatch)).join('')}</select></label></p>` : '')
      + `<ul class="bulk-pending-list">${items}</ul>`
      + (can ? '<div class="bulk-actions"><button type="button" class="button primary" data-bulk="confirm">Confirm and start coding</button>'
        + (again ? `<button type="button" class="button secondary" data-bulk="readagain">Read ${again === 1 ? 'that date' : `those ${again} dates`} again</button>` : '') + '</div>' : '')
      + '</section>';
  }

  // The notices above the list, words alone (a refresh writes them): a list that could not be read, another practice
  // now, a list that changed, a batch going the card does not show yet
  function noticeMarkup(ui) {
    return (ui.listError ? `<p class="bulk-changed" role="status">${escapeHtml(ui.listError)}</p>` : '')
      + (ui.otherPractice ? `<p class="bulk-changed" role="status">${escapeHtml(ui.entries.length ? OTHER_PRACTICE_BUSY : OTHER_PRACTICE)}</p>` : '')
      + (ui.listChanged ? `<p class="bulk-changed" role="status">${escapeHtml(CHANGED_TEXT)}</p>` : '')
      + (ui.goingNew ? `<p class="bulk-changed" role="status">${escapeHtml(GOING_NEW)}</p>` : '');
  }

  // Show the new list, a part of its own: drawn by the person's acts, and by a refresh only into its empty part - never
  // taken away by one (D621's eighth principle)
  function showMarkup(ui) {
    return ui.listChanged || ui.goingNew ? `<button type="button" class="button secondary" data-bulk="show">${escapeHtml(SHOW_TEXT)}</button>` : '';
  }

  // The view's upper part in parts, each a container of its own (#id), the batch's card holding four of them: an act
  // draws again a part whose markup changed, in order (a part inside another drawn again with it); a refresh draws only
  // a part that holds no control - words, or an empty part - and writes the words of the others in place (D621's
  // eighth principle). [id, markup] each; a card's own markup holds its parts' empty containers (the batch's heading in
  // its card itself: no part's redraw takes it - REFUTE-5's R5-PAGE-1)
  const BATCH_FRAME = '<section class="card bulk-batch" aria-labelledby="bulkBatchTitle"><div class="section-heading"><h2 id="bulkBatchTitle" tabindex="-1">This batch</h2></div><div id="bulkBatchHead" class="bulk-part"></div><div id="bulkBatchTable" class="bulk-part"></div><div id="bulkBatchFoot" class="bulk-part"></div><div id="bulkActions" class="bulk-part bulk-actions"></div></section>';
  const INSIDE = { bulkBatchHead: 'bulkBatch', bulkBatchTable: 'bulkBatch', bulkBatchFoot: 'bulkBatch', bulkActions: 'bulkBatch' };

  function topParts(ui) {
    const can = ui.canReview;
    const frame = can && ui.entries.length ? BATCH_FRAME : '';
    return [['bulkChoose', can ? chooserMarkup(ui) : ''], ['bulkSettings', can ? settingsMarkup(ui) : ''], ['bulkBatch', frame],
      ['bulkBatchHead', frame ? batchHeadMarkup(ui) : ''], ['bulkBatchTable', frame ? batchTableMarkup(ui) : ''],
      ['bulkBatchFoot', frame ? batchFootMarkup(ui) : ''], ['bulkActions', frame ? actionsMarkup(ui) : ''],
      ['bulkGoing', goingMarkup(ui)], ['bulkNotice', noticeMarkup(ui)], ['bulkShow', showMarkup(ui)]];
  }

  // The upper part whole: every part in its container, the batch's parts inside its card
  function topMarkup(ui) {
    const parts = new Map(topParts(ui));
    let frame = parts.get('bulkBatch');
    for (const id of Object.keys(INSIDE)) {
      const kind = id === 'bulkActions' ? 'bulk-part bulk-actions' : 'bulk-part';
      frame = frame.replace(`<div id="${id}" class="${kind}"></div>`, `<div id="${id}" class="${kind}">${parts.get(id)}</div>`);
    }
    return ['bulkChoose', 'bulkSettings', 'bulkBatch', 'bulkGoing', 'bulkNotice', 'bulkShow']
      .map(id => `<div id="${id}" class="bulk-part">${id === 'bulkBatch' ? frame : parts.get(id)}</div>`).join('');
  }

  function listMarkup(ui) {
    if (ui.otherPractice) return '';
    if (!ui.pendingLoaded) return ui.listError ? '' : `<p class="bulk-muted">${escapeHtml(LOADING_TEXT)}</p>`;
    return pendingMarkup(ui);
  }

  // The status place, always there (D621's sixth principle): which act is being sent, then what came of it or why
  // nothing did - in that act's own words; the focus goes here when the person's act puts the control that had it out
  // of use (the fifth)
  function statusMarkup(ui) {
    return `<p id="bulkStatus" class="bulk-status" role="status" tabindex="-1">${escapeHtml(ui.status)}</p>`;
  }

  function viewMarkup(ui) {
    if (ui.otherPractice && !ui.entries.length) return `<p class="empty-state">${escapeHtml(OTHER_PRACTICE)}</p>${statusMarkup(ui)}`;
    return `<div class="bulk-view"><div class="heading-row bulk-heading"><div><h1 id="bulkViewTitle" tabindex="-1">${escapeHtml(VIEW_TITLE)}</h1><p>${escapeHtml(ui.canReview ? INTRO : READ_ONLY)}</p></div></div>`
      + `<div id="bulkTop">${topMarkup(ui)}</div>`
      + `<div id="bulkList">${listMarkup(ui)}</div>`
      + `${statusMarkup(ui)}</div>`;
  }

  // The confirm's items: a date for each document given one (a real day), Leave out for each so chosen - from what the
  // person sees and chose (``typed``: the rows read from the page, else the page's memory)
  function confirmItems(rows, typed) {
    const items = [];
    for (const row of rows) {
      if (row.state !== WAITING) continue;
      const chosen = chosenDate(row, typed);
      if (chosen.leave) items.push({ id: row.id, leave_out: true });
      else if (dayText(chosen.date)) items.push({ id: row.id, service_date: chosen.date });
    }
    return items;
  }

  // what became of a file at the person's last act, a sentence each: the server's ``stopping`` in the document page's
  // own words (REFUTE-5's R5-READS-1: "Stopped." was said of a coding review that finished)
  const RESULT_WORDS = { started: 'Confirmed: coding has started.', left_out: 'Left out: it will not be coded.',
    reading: 'Its date is being read again.', stopped: 'Stopped.',
    stopping: 'Stopping. A step that is already running finishes; nothing after it starts.' };
  // the outcomes after which a row waits no longer: never sent again by a Confirm or a Read again while still drawn
  const DONE = new Set(['started', 'left_out', 'reading']);

  // What a confirm did, in one sentence for the page's notice: how many started coding, and how many were left out
  function confirmedText(results) {
    const all = [...results.values()];
    const started = all.filter(item => item.outcome === 'started').length;
    const left = all.filter(item => item.outcome === 'left_out').length;
    const reading = all.filter(item => item.outcome === 'reading').length;
    const stopped = all.filter(item => item.outcome === 'stopped').length;
    const stopping = all.filter(item => item.outcome === 'stopping').length;
    const parts = [];
    if (started) parts.push(`${started} confirmed: coding has started`);
    if (left) parts.push(`${left} left out`);
    if (reading) parts.push(`${reading} being read again`);
    if (stopped) parts.push(`${stopped} stopped`);
    if (stopping) parts.push(`${stopping} stopping: a step already running finishes, nothing after it starts`);
    return parts.length ? `${parts.join('; ')}.` : '';
  }

  // What an act did, in its own words (D621's sixth principle): how many started, were left out, are read again, were
  // stopped or are stopping; how many were refused (each row says why), each Stop refusal in its own words; a batch's
  // own answer - its "nothing is running" left unsaid beside files the same Stop stopped (REFUTE-6's R6-READS-3)
  function outcomeText(kind, fresh, body) {
    const all = [...fresh.values()];
    const refused = all.filter(result => result.outcome === 'refused');
    const stoppedAny = all.some(result => result.outcome === 'stopped' || result.outcome === 'stopping');
    const whole = (isObject(body) && Array.isArray(body.results) ? body.results : [])
      .filter(item => isObject(item) && typeof item.id !== 'string' && UUID.test(text(item.batch)) && !(stoppedAny && item.reason === 'nothing_to_stop'))
      .map(item => text(item.error) || UNKNOWN_TEXT);
    const refusals = kind === 'stop'
      ? [...new Set(refused.map(result => result.text))].map(words => `${refused.filter(result => result.text === words).length} could not be stopped: ${words}`)
      : (refused.length ? [`${refused.length} ${ACTS[kind].refused}: each row says why.`] : []);
    return [confirmedText(fresh), ...refusals, ...new Set(whole)].filter(Boolean).join(' ') || ACTS[kind].none;
  }

  // Why an act came to nothing, in its own words (D621's sixth principle): no answer in time, the server not reached, its
  // refusal ({status, body}: status -1 for no answer within ACT_MS)
  function failureText(kind, answer) {
    const words = ACTS[kind];
    if (answer?.status === -1) return LATE_TEXT.replace('{s}', String(ACT_MS / 1000)).replace('{what}', words.late);
    if (!answer || answer.status === 0) return words.offline;
    return `${words.failed} ${text(answer.body?.error) || UNKNOWN_TEXT}`;
  }

  function readResults(body) {
    const out = new Map();
    for (const item of isObject(body) && Array.isArray(body.results) ? body.results : []) {
      if (!isObject(item) || typeof item.id !== 'string') continue;
      const words = RESULT_WORDS[item.outcome] || text(item.error) || UNKNOWN_TEXT;
      out.set(item.id, { outcome: Object.hasOwn(RESULT_WORDS, item.outcome) ? item.outcome : 'refused', text: words });
    }
    return out;
  }

  // A control's name for finding it again after its part is drawn anew (the focus kept across redraws: the design's
  // rule 5): the attributes this page gives its controls, each a UUID, a date or a fixed word it wrote itself
  function controlKey(el) {
    if (!el || typeof el.getAttribute !== 'function') return null;
    for (const name of ['data-bulk-date', 'data-bulk-leave']) {
      const value = el.getAttribute(name);
      if (value) return `[${name}="${value}"]`;
    }
    const action = el.getAttribute('data-bulk');
    if (action === 'pick') return `[data-bulk="pick"][data-id="${el.getAttribute('data-id')}"][data-date="${el.getAttribute('data-date')}"]`;
    if (action === 'stopbatch') return `[data-bulk="stopbatch"][data-batch="${el.getAttribute('data-batch')}"]`;
    if (action) return `[data-bulk="${action}"]`;
    if (el.id) return `#${el.id}`;
    const name = el.getAttribute('name');
    // radios share their name: each is its value (REFUTE-4's R4-PAGE-5 - the focus went to the other one)
    if (name && el.getAttribute('type') === 'radio') return `[name="${name}"][value="${el.getAttribute('value')}"]`;
    if (name) return `[name="${name}"]`;
    // a link of the batch's table: the document it opens (R4-PAGE-6 - a poll's redraw left the focus on the page's body)
    const href = el.getAttribute('href');
    return href && /^#doc\/[0-9a-f-]{36}$/.test(href) ? `[href="${href}"]` : null;
  }

  // Where the focus goes when the person's own act took away the control that had it (REFUTE-4's R4-PAGE-6: it was left
  // on the page's body): the control that act leads to, else the heading of the part it was in, else the view's first
  // heading there is (an act sent to the server has led it to the status place before: D621's fifth principle)
  const NEXT_FOCUS = {
    '[data-bulk="clear"]': ['#bulkFiles', '#bulkChooseTitle'],
    '[data-bulk="forget"]': ['#bulkFiles', '#bulkChooseTitle'],
    '#bulkFiles': ['#bulkSettingsTitle'],
  };
  const PART_FOCUS = {
    bulkList: ['#bulkPendingTitle'], bulkNotice: ['#bulkPendingTitle'], bulkShow: ['#bulkPendingTitle'],
    bulkActions: ['#bulkBatchTitle'], bulkBatchHead: ['#bulkBatchTitle'], bulkBatchTable: ['#bulkBatchTitle'],
    bulkBatchFoot: ['#bulkBatchTitle'], bulkBatch: ['#bulkBatchTitle'], bulkSettings: ['#bulkSettingsTitle'],
    bulkChoose: ['#bulkChooseTitle'], bulkGoing: ['#bulkGoingTitle'],
  };
  const VIEW_FOCUS = ['#bulkBatchTitle', '#bulkPendingTitle', '#bulkSettingsTitle', '#bulkChooseTitle', '#bulkViewTitle'];

  // What a row of the list shows, to tell a row the server now has otherwise from the row drawn (REFUTE-4's R4-PAGE-3:
  // ids alone took the notice back while a drawn row's date was superseded)
  function rowShows(row) {
    return JSON.stringify([row.id, row.state, row.title, row.reason, row.again, row.checking,
      row.suggested ? [row.suggested.date, text(row.suggested.quote), text(row.suggested.read), text(row.suggested.why)] : null,
      row.found.map(item => [item.date, text(item.quote), text(item.read), text(item.event), item.this_encounter])]);
  }

  // --- browser wiring: one instance per page, its registry and browser parts given ------------------------------------

  function isRegistry(registry) {
    return isObject(registry) && ['api', 'session', 'onSession', 'registerView', 'slot', 'toast']
      .every(name => typeof registry[name] === 'function');
  }

  function freshUi() {
    return { entries: [], refused: [], rows: [], pending: [], listed: [], listChanged: false, pendingLoaded: false,
      listError: '', typed: new Map(), results: new Map(), batch: '', batches: [], busy: false, started: false,
      stopAsked: false, stopped: '', stopReason: '', perFile: false, insurance: 'unknown', attested: false, error: '',
      status: '', pendingAt: 0, goingNew: false, canReview: false, billing: null, practice: '', otherPractice: false,
      batchPractice: '', batchUser: '', record: new Map(), restored: null, keptElsewhere: false, matchNote: '',
      total: null, batchesWaiting: [], listBatch: '', changedRows: new Set(), going: [] };
  }

  // ``store``: this tab's session storage behind {get, set, remove}, each of a key (browser wiring; none in a test that
  // gives none);
  // ``wait`` and ``clock``: a pause of n ms and the time in ms, which pace the uploads (none given: no pacing);
  // ``screen``: the page itself - the focused control, the window's height and its scroll (none in a test: no focus is
  // moved and nothing scrolls)
  function createBulk({ registry, location: address, random, setTimer, clearTimer, Form, store, wait, clock, screen } = {}) {
    const state = { registry: isRegistry(registry) ? registry : null, ui: freshUi(), slot: null, timer: null,
      reads: 0, relist: false, registered: false, lastPost: null, drawn: new Map(), lost: null,
      // ``act``: the person's act being sent, one at a time, and ``off`` the controls it put out of use (D621's fifth
      // principle); ``serial`` orders the acts' answers against the list's reads (a row's state: the seventh)
      act: null, off: [], serial: 0 };
    const ui = () => state.ui;
    const shown = () => Boolean(state.slot) && state.slot.isConnected !== false && address?.hash === VIEW_HASH;
    const session = () => {
      try { return state.registry.session(); } catch { return null; }
    };
    const nowMs = () => (typeof clock === 'function' ? clock() : Date.now());
    const kept = isObject(store) && ['get', 'set', 'remove'].every(name => typeof store[name] === 'function') ? store : null;
    const view = isObject(screen) ? screen : {};

    // The batch this tab keeps for this person (X3: a sign-in or a reload loses nothing), under the person's own key
    // (L2: another person signing in on the tab neither reads nor drops it): written before every file is sent and after
    // every answer, so whatever ends the page - a session that ended, a sign-out, a reload - finds it; dropped when no
    // file of it is left to send. Never a file's name: its fingerprint
    const keyOf = user => `${STORE_KEY}.${user}`;

    function keep() {
      const m = ui();
      // under the key of the person the batch is (who started it): a second sign-in on the tab mid-batch never has it
      // kept under their name, and the batch's own record stays whole
      const user = m.batchUser;
      if (!kept || !user || !m.batch || !m.batchPractice) return;
      try {
        if ([...m.record.values()].some(item => item.status === 'pending')) kept.set(keyOf(user), batchRecord(m, user, nowMs()));
        else kept.remove(keyOf(user));
      } catch { /* storage refused (a private window, a full quota): the batch lives in this page's memory alone */ }
    }

    function forget() {
      const user = text(session()?.user?.id);
      try { if (user) kept?.remove(keyOf(user)); } catch { /* nothing kept */ }
    }

    // What became of one file, in the kept record: uploaded (its document), pending (to send again), done (refused on
    // its own)
    function note(entry) {
      const m = ui();
      const status = entry.status === 'uploaded' ? 'uploaded' : entry.status === 'refused' || entry.final ? 'done' : 'pending';
      m.record.set(entry.h, { key: entry.key, status, id: status === 'uploaded' ? entry.id : '', insurance: entry.insurance });
    }

    const find = selector => (state.slot && typeof state.slot.querySelector === 'function' ? state.slot.querySelector(selector) : null);

    // ``el``'s content replaced by ``html``, the focus kept on the control that had it (found again by controlKey); a
    // control the redraw took away leaves the focus to be put back once the draw is done (refocus)
    function replace(el, html) {
      const active = typeof view.active === 'function' ? view.active() : null;
      const inside = Boolean(active) && typeof el.contains === 'function' && el.contains(active);
      const key = inside ? controlKey(active) : null;
      el.innerHTML = html;
      if (!inside) return;
      const again = key && typeof el.querySelector === 'function' ? el.querySelector(key) : null;
      // put back where it was, the page never scrolled to it (D612's first principle: every focus() of the page's own)
      if (again && typeof again.focus === 'function') again.focus({ preventScroll: true });
      else state.lost = { part: text(el.id), key };
    }

    // The focus led on after the person's own act (``act``) took away the control that had it (REFUTE-4's R4-PAGE-6): the
    // control that act leads to, else the heading of the part it was in, else the view's first heading. A poll's or a
    // read's draw never moves it (D612's first principle; REFUTE-5's R5-PAGE-1)
    function refocus(act) {
      const lost = state.lost;
      state.lost = null;
      if (!act || !lost || typeof view.active !== 'function') return;
      const active = view.active();
      if (active && active.isConnected !== false && state.slot?.contains?.(active)) return;  // put back already
      for (const selector of [...(NEXT_FOCUS[lost.key] || []), ...(PART_FOCUS[lost.part] || []), ...VIEW_FOCUS]) {
        const target = find(selector);
        if (target && typeof target.focus === 'function') { target.focus({ preventScroll: true }); return; }
      }
    }

    // Whether ``el`` holds a control - a part a refresh never draws again (D621's eighth principle: a press is never lost
    // to a refresh, PAGE-4's rule everywhere; REFUTE-6's R6-PAGE-6)
    const CONTROLS = ['button', 'input', 'select', 'a[href]'];
    function holdsControl(el) {
      return Boolean(el) && typeof el.querySelector === 'function' && CONTROLS.some(selector => el.querySelector(selector));
    }

    // The list keeps its place on the screen while the parts above it are drawn again (PAGE-7): the page scrolls by
    // what they grew or shrank, whenever the list starts above the screen's foot
    function steady(change) {
      const list = find('#bulkList');
      const box = el => (el && typeof el.getBoundingClientRect === 'function' ? el.getBoundingClientRect().top : null);
      const before = box(list);
      change();
      if (before === null || typeof view.scrollBy !== 'function') return;
      const height = typeof view.height === 'function' ? view.height() : Infinity;
      const after = box(list);
      if (after !== null && after !== before && before < height) view.scrollBy(0, after - before);
    }

    // The whole view; or (``part`` 'top') each part of its upper part whose markup changed; or ('list') the list of
    // dates to confirm alone. A slot that cannot find the parts is drawn whole, or its upper part whole. ``act``: drawn
    // by the person's own act, not by a poll (refocus)
    function draw(part, act = true) {
      if (!shown()) return;
      const m = ui();
      const top = part && !m.otherPractice ? find('#bulkTop') : null;
      if (part === 'list') {
        const list = find('#bulkList');
        if (list) { replace(list, listMarkup(m)); settle(act); return; }
      } else if (part === 'top' && top) {
        const parts = topParts(m);
        steady(() => {
          const fresh = new Set();
          for (const [id, html] of parts) {
            if (state.drawn.get(id) === html && !fresh.has(INSIDE[id])) continue;
            const el = find(`#${id}`);
            // a refresh never draws again a part that holds a control - its words are written in place (inPlace); a
            // part with none, its words or empty, is drawn (D621's eighth principle)
            if (!act && (!el || holdsControl(el))) continue;
            if (!el) {  // a part this slot cannot find: the upper part whole (the person's act)
              replace(top, topMarkup(m));
              state.drawn = new Map(parts);
              return;
            }
            replace(el, html);
            state.drawn.set(id, html);
            fresh.add(id);
          }
          if (!act) inPlace(m);
        });
        settle(act);
        return;
      }
      replace(state.slot, viewMarkup(m));
      state.drawn = new Map(topParts(m));
      settle(act);
    }

    // What a draw leaves: the focus kept (refocus), and every control it drew while the person's act goes out of use like
    // the rest until the act's own read is answered (D621's fifth principle; my own attack on repair 6, R6A-6: the
    // buttons an upload drew as it ended were in use while its read went, and a press there was not taken, unsaid)
    function settle(act) {
      refocus(act);
      if (state.act) freeze(state.act === 'upload');
    }

    function stopPolling() {
      if (state.timer !== null && typeof clearTimer === 'function') clearTimer(state.timer);
      state.timer = null;
    }

    // While the batch's rows still move (a date read, a coding review) - or the last read of the list failed - read them
    // again every POLL_MS, view shown; the timer's reads are polls (X4): the server never counts them as the person's
    // activity (B5)
    function schedule() {
      stopPolling();
      const m = ui();
      // (a batch going whose files are read or coded moves; one only held waits for an operator's release)
      const moving = m.busy || m.listError || m.going.some(item => item.reading || item.coding) || m.rows.some(row => MOVING.has(row.state))
        || ((m.batch || m.batches.length) && m.entries.some(entry => entry.status === 'uploaded' && !entry.gone && !m.rows.some(row => row.id === entry.id)));
      // no 5 s read while the person's act goes: its own read is the one applied (D621's fifth principle)
      if (!moving || state.act || !shown() || typeof setTimer !== 'function') return;
      state.timer = setTimer(() => { state.timer = null; refresh(true); }, POLL_MS);
    }

    // Read every batch this view sent files in (a full batch's rest goes as another) - each in the practice it was
    // started in, whichever is the session's now (REFUTE-3's R3-ACCESS-3) - and the list: the answers, as they came
    async function readAll(poll) {
      const m = ui();
      const asked = [...new Set([...m.batches, ...(m.batch ? [m.batch] : [])])];
      const listUrl = m.listBatch ? `${LIST_URL}?batch=${encodeURIComponent(m.listBatch)}` : LIST_URL;
      const own = UUID.test(m.batchPractice) ? `&workspace=${encodeURIComponent(m.batchPractice)}` : '';
      const urls = [...asked.map(batch => `${LIST_URL}?batch=${encodeURIComponent(batch)}${own}`), listUrl];
      const answers = await Promise.all(urls.map(url => state.registry.api(url, { poll: poll === true })));
      return { asked, batches: answers.slice(0, asked.length), list: answers[asked.length] };
    }

    function applyBatches(m, asked, answers) {
      const read = new Map(m.rows.map(row => [row.id, row]));
      asked.forEach((batch, index) => {
        const list = answers[index]?.status === 200 ? readList(answers[index].body) : null;
        if (!list || (UUID.test(m.batchPractice) && list.workspace && list.workspace !== m.batchPractice)) return;
        for (const row of list.rows) read.set(row.id, row);
        const here = new Set(list.rows.map(row => row.id));
        // a document of this batch no read finds any more (destroyed): it moves no longer (REFUTE-3's PAGE-12)
        // - its row dropped too, whatever a read showed of it before: it is said gone, and the batch's reads and Stop
        // end (REFUTE-4's R4-PAGE-4)
        for (const entry of m.entries) {
          if (entry.status === 'uploaded' && entry.batch === batch && !here.has(entry.id)) {
            entry.gone = true;
            read.delete(entry.id);
          }
        }
      });
      m.rows = [...read.values()];
    }

    // Apply the list's answer: true when it was read. A failed read leaves the rows drawn, says so above the list, and is
    // tried again (PAGE-3); the page's own memory of the person's choices is never changed by a read (PAGE-1)
    function applyList(m, answer) {
      const list = answer?.status === 200 ? readList(answer.body) : null;
      if (!list) {
        m.listError = answer?.status === 0 ? LIST_OFFLINE : LIST_FAILED;
        return false;
      }
      if (m.practice && list.workspace && list.workspace !== m.practice) {
        m.otherPractice = true;
        return false;
      }
      m.otherPractice = false;  // the page's own practice again: its list comes back
      m.listError = '';
      m.pendingLoaded = true;
      m.pending = list.rows;
      m.pendingAt = (state.serial += 1);  // the rows' states as of now (applyUse)
      m.going = list.going;
      if (!m.listBatch) {
        m.total = list.total;
        m.batchesWaiting = list.batches;
      }
      return true;
    }

    // Read the batch and the waiting list again; an answer is applied only when no later read was asked meanwhile
    // (REFUTE-3's PAGE-1). The list is drawn again only by the read the person's act asked for (``relist``: the view
    // opened, Show, a batch chosen, a Confirm) - nothing in it could be touched meanwhile (D621's fifth principle) - or
    // by a refresh into a list part that holds no control (the eighth); otherwise its changed rows are marked in place,
    // Show offered (OC4). An act's read is waited for ACT_MS at most; no refresh runs while an act goes. {read, answer}
    async function refresh(poll = false, relist = false) {
      if (poll && state.act) return { read: false, answer: null };
      if (relist) { state.relist = true; stopPolling(); }
      state.reads += 1;
      const number = state.reads;
      const m = ui();
      const late = { asked: [], batches: [], list: { status: -1, body: null } };
      const { asked, batches, list } = await (poll ? readAll(true) : within(readAll(false), ACT_MS, late));
      if (number !== state.reads || ui() !== m) return { read: false, answer: null };
      const relisting = state.relist;
      state.relist = false;
      applyBatches(m, asked, batches);
      const read = applyList(m, list);
      // another practice now (PAGE-9): the person's act draws the view as it is; a refresh only says so
      if (m.otherPractice && !poll) {
        if (!m.entries.length) { draw(''); return { read, answer: list }; }
        if (m.listed.length) { m.listed = []; draw('list'); }
      }
      const waiting = m.pending.filter(row => row.state === WAITING);
      if (read && (relisting || !m.listed.length) && (!poll || !holdsControl(find('#bulkList')))) {
        m.listed = waiting;
        m.listChanged = false;
        m.changedRows = new Set();
        for (const row of waiting) if (DONE.has(m.results.get(row.id)?.outcome)) m.results.delete(row.id);  // back again
        draw('list', !poll);
      } else if (read) {
        // a drawn row the server now has otherwise - another date, another reason, read again, gone - or a row not
        // drawn: the list has changed, and each drawn row that did is marked in place (REFUTE-4's R4-PAGE-3)
        const now = new Map(waiting.map(row => [row.id, rowShows(row)]));
        m.changedRows = new Set(m.listed.filter(row => now.get(row.id) !== rowShows(row)).map(row => row.id));
        m.listChanged = m.changedRows.size > 0 || waiting.some(row => !m.listed.some(drawnRow => drawnRow.id === row.id));
        markChanged(m);
      }
      // a batch going the card does not show: said, its Stop drawn by the person's next act (a refresh adds no control)
      const goingPart = find('#bulkGoing');
      m.goingNew = poll && holdsControl(goingPart) && goingShown(m).some(item => !goingPart.querySelector?.(`[data-going-words="${item.batch}"]`));
      draw('top', !poll);
      applyUse(m);
      schedule();
      return { read, answer: list };
    }

    // Each drawn row's outcome at the person's confirm, written in place as soon as it is answered: a list that then
    // cannot be read leaves no refusal unsaid (my own attack on repair 4, R4A-2: the relist that failed was drawn by no
    // one, so a row refused was said nowhere)
    function markResults(m) {
      const list = find('#bulkList');
      if (!list || typeof list.querySelectorAll !== 'function') return;
      for (const place of list.querySelectorAll('[data-result]')) {
        const result = m.results.get(place.getAttribute('data-result'));
        if (!result) continue;
        place.textContent = result.text;
        place.setAttribute('data-outcome', result.outcome);
        place.hidden = false;
      }
    }

    // Each drawn row's mark of a change, shown or hidden in place: no row is drawn again (P-REDRAW)
    function markChanged(m) {
      const list = find('#bulkList');
      if (!list || typeof list.querySelectorAll !== 'function') return;
      for (const mark of list.querySelectorAll('[data-changed]')) mark.hidden = !m.changedRows.has(mark.getAttribute('data-changed'));
    }

    // A refresh's words in the parts that hold controls, written in place (D621's eighth principle): each file's row of
    // the batch's table - its document's link shown once known, the earlier document's too - and each batch going
    function inPlace(m) {
      const rowsById = new Map(m.rows.map(row => [row.id, row]));
      m.entries.forEach((entry, index) => {
        const place = name => find(`[data-${name}="${index}"]`);
        const label = entryLabel(entry, rowsById);
        const [plain, link, words, earlier, row] = [place('label'), place('link'), place('words'), place('earlier'), place('entry')];
        if (plain) { plain.textContent = label; plain.hidden = Boolean(entry.id); }
        if (link) {
          link.textContent = label;
          if (entry.id) { link.setAttribute('href', docHref(entry.id)); link.hidden = false; }
        }
        if (words) words.innerHTML = entryWords(entry, m, rowsById);
        if (earlier && typeof entry.earlier === 'string' && entry.earlier) { earlier.setAttribute('href', docHref(entry.earlier)); earlier.hidden = false; }
        if (row) row.setAttribute('data-status', entry.status);
      });
      for (const place of find('#bulkGoing')?.querySelectorAll?.('[data-going-words]') || []) {
        const item = m.going.find(going => going.batch === place.getAttribute('data-going-words'));
        place.textContent = item ? goingText(item, m.practice) : GOING_ENDED;
      }
    }

    // Whether a drawn row of the list is in use (D621's seventh principle): its state alone - the latest read of the list
    // shows it waiting, and no answer to the person's act since ended it (a confirm, Leave out, a read again)
    function inUse(m, id) {
      const result = m.results.get(id);
      return m.pending.some(row => row.id === id && row.state === WAITING)
        && !(result && DONE.has(result.outcome) && result.at > m.pendingAt);
    }

    // Each drawn row's controls - its box, Leave out, its readings' dates - in use or not by its state, in place, after
    // every read and every act (D621's seventh principle; REFUTE-6's R6-PAGE-3: a done row's dates re-opened its box,
    // R6-PAGE-5: a row read again stayed out of use once its read ended): a row back waiting once its read ended is in
    // use again, its "being read again" taken back; Leave out ticked keeps the box out of use; a read never puts the
    // focused control out of use (the browser would put the focus on the body - the first)
    function applyUse(m) {
      const list = find('#bulkList');
      if (state.act || !list || typeof list.querySelectorAll !== 'function') return;
      const active = typeof view.active === 'function' ? view.active() : null;
      for (const item of list.querySelectorAll('li[data-pending]')) {
        const id = item.getAttribute('data-pending');
        const result = m.results.get(id);
        if (result?.outcome === 'reading' && result.at < m.pendingAt && m.pending.some(row => row.id === id && row.state === WAITING)) {
          m.results.delete(id);
          const place = item.querySelector('[data-result]');
          if (place) { place.textContent = ''; place.removeAttribute?.('data-outcome'); place.hidden = true; }
        }
        const use = inUse(m, id);
        const leave = item.querySelector('input[data-bulk-leave]');
        for (const el of [...item.querySelectorAll('input'), ...item.querySelectorAll('button')]) {
          const off = !use || (el.hasAttribute('data-bulk-date') && leave?.checked === true);
          // the focused box of a row that waits no more takes no typing, the focus kept on it (my own attack, R6A-3)
          if (off && el === active) { if (!use && el.hasAttribute('data-bulk-date')) el.readOnly = true; continue; }
          if (el.disabled !== off) el.disabled = off;
          if (!off && el.readOnly) el.readOnly = false;
        }
      }
    }

    // The status place's words (D621's sixth principle), kept with the page's memory so a view drawn anew shows them
    function say(m, words) {
      m.status = text(words);
      const place = find('#bulkStatus');
      if (place) place.textContent = m.status;
      else if (state.slot && typeof state.slot.querySelector !== 'function') draw();  // a slot that cannot be read: whole
    }

    // Every control of the view out of use while the person's act goes (D621's fifth principle) - for an upload, every act
    // control but its own Stop after this file (the rows it leaves stay in use); the focus on one of them goes first to
    // the status place, which says which act is being sent: the act's own result, never the page's body (the first)
    // (an act control: one whose use starts an act - the batch's choice of the list included: my own attack, R6A-2)
    const ACT_CONTROLS = new Set(['confirm', 'readagain', 'stopreads', 'stopbatch', 'retry', 'again', 'upload', 'show', 'clear', 'forget']);
    const actControl = el => ACT_CONTROLS.has(el.getAttribute?.('data-bulk')) || el.id === 'bulkFiles' || el.getAttribute?.('name') === 'bulkListBatch';
    function freeze(upload) {
      const all = ['button', 'input', 'select'].flatMap(selector => [...(state.slot?.querySelectorAll?.(selector) || [])]);
      const off = all.filter(el => !el.disabled && el.getAttribute?.('data-bulk') !== 'stop' && (!upload || actControl(el)));
      const active = typeof view.active === 'function' ? view.active() : null;
      if (active && off.includes(active)) find('#bulkStatus')?.focus?.({ preventScroll: true });
      for (const el of off) el.disabled = true;
      state.off.push(...off);
    }

    // An act's request, waited for ``ms`` at most: ``late`` then, its late answer dropped (D621's fifth principle)
    function within(promise, ms, late = { status: -1, body: null }) {
      if (typeof setTimer !== 'function') return promise;
      return new Promise(resolve => {
        const timer = setTimer(() => resolve(late), ms);
        const done = answer => { if (typeof clearTimer === 'function') clearTimer(timer); resolve(answer); };
        Promise.resolve(promise).then(done, () => done({ status: 0, body: null }));
      });
    }

    // The person's act (``kind``): one at a time, its words said while it is sent, every control out of use until its own
    // read has drawn what it changed - then in use again as their states say (D621's fifth and seventh principles)
    async function act(kind, words, run) {
      const m = ui();
      if (state.act) return undefined;  // never reached from the page: every control is out of use while one goes
      state.act = kind;
      state.reads += 1;  // a read already on its way is dropped: the act's own read is the one applied
      stopPolling();
      freeze(kind === 'upload');
      say(m, words);
      try {
        await run(m);
      } finally {
        for (const el of state.off.splice(0)) if (el.isConnected !== false) el.disabled = false;
        state.act = null;
        // a view drawn anew meanwhile (another practice) waited for this act's read, which was the old view's: it is
        // read now (my own attack on repair 6, R6A-7: left "Loading...", nothing read and no poll)
        if (ui() === m) { applyUse(m); schedule(); } else if (shown()) refresh(false, true);
      }
      return undefined;
    }

    function renderView(slot) {
      stopPolling();
      state.slot = slot;
      const m = ui();
      const now = session();
      m.canReview = now?.can_review === true;
      m.billing = isObject(now?.billing) ? now.billing : null;
      const practice = text(now?.workspace?.id);
      if (m.practice && practice && practice !== m.practice) {
        state.ui = freshUi();
        return renderView(slot);
      }
      m.practice = practice || m.practice;
      const user = text(now?.user?.id);
      if (!m.entries.length && !m.restored && kept && user) {  // a batch this tab kept for this person: offered
        let raw = null;
        try { raw = kept.get(keyOf(user)); } catch { raw = null; }
        const record = raw ? readRecord(raw, user, m.practice, nowMs()) : null;
        const pending = record && [...record.files.values()].some(item => item.status === 'pending');
        // another practice's: kept for when that practice is this person's again (PAGE-9); a day old, or done: dropped
        if (pending && record.other) m.keptElsewhere = true;
        else if (pending) m.restored = record;
        else if (raw) forget();  // another person's is never read
      }
      draw();
      // an act still going (the person came back to the view): its controls drawn out of use, its read the one to come
      if (state.act) return undefined;
      return refresh(false, true);
    }

    // The files chosen. After a kept batch was offered, the files go on in that batch (PAGE-10: whether or not any of
    // them is one it holds - only Start a new batch starts another): a file it holds (by its fingerprint) takes back its
    // attempt key, its insurance and - once uploaded - its document; the server answers a file the batch already holds
    // as such, whatever its fingerprint
    function chooseFiles(list) {
      const m = ui();
      const picked = pickFiles(list, m.insurance, random);
      for (const entry of picked.files) entry.h = fingerprint(entry.file);
      const restored = m.restored;
      m.matchNote = '';
      if (restored) {
        m.batch = restored.batch;
        m.batchPractice = restored.practice;
        m.batchUser = text(session()?.user?.id);
        m.record = new Map(restored.files);
        m.batches = [restored.batch];
        const matched = picked.files.filter(entry => restored.files.has(entry.h));
        for (const entry of matched) {
          const before = restored.files.get(entry.h);
          Object.assign(entry, { key: before.key, insurance: before.insurance, id: before.id, batch: restored.batch,
            status: before.status === 'uploaded' ? 'uploaded' : 'waiting', why: before.status === 'uploaded' ? ALREADY_TEXT : '' });
        }
        // P-INS: the insurance the batch was given comes back with it - the same for all, or chosen for each file -
        // so the upload sends what the rows show (a file it did not hold takes the same, when it was the same for all)
        const given = new Set(matched.map(entry => entry.insurance));
        m.perFile = given.size > 1;
        if (given.size === 1) m.insurance = [...given][0];
        if (!m.perFile) for (const entry of picked.files) if (entry.status === 'waiting') entry.insurance = m.insurance;
        if (picked.files.length && !matched.length) m.matchNote = NOT_MATCHED_TEXT;
      }
      m.restored = null;
      m.entries = picked.files;
      m.refused = picked.refused;
      m.error = '';
      m.stopped = '';
      draw('top');
    }

    function upload() {
      const m = ui();
      if (state.act || m.busy) return undefined;
      if (!m.entries.length) { m.error = NONE_CHOSEN; draw('top'); return undefined; }
      if (!m.attested) { m.error = NOT_ATTESTED; draw('top'); return undefined; }
      const n = toSend(m.entries);
      return act('upload', `Uploading ${n} file${n === 1 ? '' : 's'}…`, () => sendFiles(m));
    }

    // The upload, one file at a time: its progress said in the status place and written in place in the batch's table
    // (no control drawn again under the person: D621's eighth principle), each file waited for UPLOAD_MS at most
    async function sendFiles(m) {
      // the batch is bound to the practice it is started in (X1): every file names it, and the server stores it there
      // or refuses it - never in whichever practice is active by then
      if (!m.batch) { m.batch = newKey(random); m.batchPractice = m.practice; m.batchUser = text(session()?.user?.id); }
      if (!m.batches.includes(m.batch)) m.batches.push(m.batch);
      if (!m.perFile) for (const entry of m.entries) if (entry.status === 'waiting') entry.insurance = m.insurance;
      m.error = '';
      m.stopped = '';
      m.stopReason = '';
      m.started = true;
      m.busy = true;
      m.stopAsked = false;
      for (const entry of m.entries) note(entry);
      keep();
      draw('top');
      for (const entry of m.entries) {
        if (entry.status !== 'waiting') continue;
        // at most one file a second (PACE_MS): nginx's upload zone takes 60 a minute per client
        if (typeof wait === 'function' && state.lastPost !== null) {
          const gap = state.lastPost + PACE_MS - nowMs();
          if (gap > 0) await wait(gap);
          if (ui() !== m) return;
        }
        if (m.stopAsked) {
          entry.status = 'not_uploaded';
          entry.why = STOPPED_TEXT;
          continue;
        }
        entry.status = 'uploading';
        entry.batch = m.batch;
        draw('top', false);
        say(m, summaryText(m.entries, true));
        state.lastPost = nowMs();
        const answer = await within(state.registry.api(UPLOAD_URL, { method: 'POST', form: uploadForm(entry, m.batch, m.batchPractice, Form) }), UPLOAD_MS);
        if (ui() !== m) return;
        const result = outcome(answer);
        if (result.kind === 'uploaded') {
          entry.status = 'uploaded';
          entry.id = result.id;
          entry.why = result.already ? ALREADY_TEXT : '';
        } else if (result.kind === 'refused') {
          entry.status = 'refused';
          entry.why = result.text;
          entry.earlier = result.earlier || '';
        } else {
          // every file from this one on is not uploaded, and says why: the batch stops here - for a batch the person
          // stopped, for good (nothing kept to go on with: R6-MONEY-1)
          for (const rest of m.entries) {
            if (rest.status === 'uploading' || rest.status === 'waiting') {
              rest.status = 'not_uploaded';
              rest.why = result.text;
              rest.final = result.reason === 'batch_stopped';
              note(rest);
            }
          }
          m.stopped = result.text;
          m.stopReason = result.reason;
          keep();
          break;
        }
        entry.again = false;
        note(entry);
        keep();
        draw('top', false);
      }
      m.busy = false;
      m.stopAsked = false;
      draw('top');
      say(m, m.stopped || summaryText(m.entries, false));
      await refresh();
    }

    // The files not uploaded, tried again with their keys - after a full batch as another batch (its files were never
    // stored, so their keys are free), since the full one takes none of them
    function retry() {
      const m = ui();
      if (m.busy || state.act) return undefined;
      if (m.stopReason === 'batch_full') {
        m.batch = '';
        m.record = new Map();
      }
      m.stopReason = '';
      for (const entry of m.entries) if (entry.status === 'not_uploaded') { entry.status = 'waiting'; entry.why = ''; }
      return upload();
    }

    // The files the practice already holds, sent again because the person chose to (MONEY-1: never by itself)
    function uploadAgain() {
      const m = ui();
      if (m.busy || state.act) return undefined;
      for (const entry of m.entries) {
        if (entry.status === 'refused' && entry.earlier) Object.assign(entry, { status: 'waiting', why: '', earlier: '', again: true });
      }
      return upload();
    }

    // What the person sees and chose in each row of the list drawn, at this moment: its date box and Leave out, read
    // from the page itself (REFUTE-3's PAGE-1) - or, where the page cannot be read, the page's memory of them
    function seen() {
      const list = find('#bulkList');
      if (!list || typeof list.querySelectorAll !== 'function') return ui().typed;
      const out = new Map();
      for (const item of list.querySelectorAll('li[data-pending]')) {
        const id = item.getAttribute('data-pending');
        const box = typeof item.querySelector === 'function' ? item.querySelector('input[data-bulk-date]') : null;
        const leave = typeof item.querySelector === 'function' ? item.querySelector('input[data-bulk-leave]') : null;
        const left = Boolean(leave && leave.checked === true);
        // bad: the box shows what cannot be sent as a date - a date typed in part (its value empty, its input bad), or a
        // whole one this page reads as no date (a year typed as 26 shows 0026; a six-digit year)
        const value = box ? text(box.value) : '';
        const bad = !left && (box?.validity?.badInput === true || (value !== '' && !dayText(value)));
        // what the page shows is what is sent: the person's own, whatever the page's memory holds (chosenDate)
        if (id && box) out.set(id, { date: value, leave: left, bad, own: true });
      }
      return out;
    }

    // Send ``items`` (the person's own act, ``kind`` 'confirm', 'again' or 'stop'), waited for ACT_MS at most: what became
    // of each is written in place - in its row of the list, in its file's row of the batch - and said in the status place
    // in the act's own words, its failure too (D621's sixth principle); only a Confirm draws the list again
    async function send(items, kind) {
      const m = ui();
      const answer = await within(state.registry.api(DATES_URL, { method: 'POST', json: { items } }), ACT_MS);
      if (ui() !== m) return;
      if (answer.status === 200) {
        const fresh = readResults(answer.body);
        const at = (state.serial += 1);
        for (const [id, result] of fresh) {
          m.results.set(id, { ...result, at });
          // a row that waits on - stopped, or refused - keeps what the person typed and ticked
          if (result.outcome !== 'refused' && result.outcome !== 'stopped') m.typed.delete(id);
        }
        markResults(m);
        say(m, outcomeText(kind, fresh, answer.body));
      } else say(m, failureText(kind, answer));
      await refresh(false, kind === 'confirm');
    }

    // Confirm the rows the person has in front of them (ui.listed) that are in use, each as they see it now - never a row
    // the list has not drawn (OC4), never a value the page's memory holds that the page does not show (PAGE-1)
    function confirm() {
      const m = ui();
      if (state.act || !m.canReview) return undefined;
      const now = seen();
      const open = m.listed.filter(row => inUse(m, row.id));
      // the page's memory takes what the page shows wherever the two differ: drawn again after the send, a row keeps it
      for (const row of open) {
        const shownNow = now.get(row.id);
        const held = chosenDate(row, m.typed);
        if (shownNow && (shownNow.date !== held.date || shownNow.leave !== held.leave)) {
          m.typed.set(row.id, { date: shownNow.date, leave: shownNow.leave, emptied: shownNow.date === '', own: true });
        }
      }
      // what is shown and is no whole date is never sent as nothing: the person finishes it or clears it first
      const bad = open.find(row => now.get(row.id)?.bad);
      if (bad) {
        say(m, BAD_DATE_TEXT);
        const box = controls(bad.id)?.box;
        if (box && typeof box.focus === 'function') box.focus({ preventScroll: true });
        return undefined;
      }
      const items = confirmItems(open, now);
      if (!items.length) { say(m, CONFIRM_NONE); return undefined; }
      return act('confirm', `Sending your answers for ${items.length} document${items.length === 1 ? '' : 's'}…`, () => send(items, 'confirm'));
    }

    // Have the dates not read read again: every row drawn and in use that can be, whose box the person left as the list
    // drew it
    function readAgain() {
      const m = ui();
      if (state.act || !m.canReview) return undefined;
      const now = seen();
      const items = m.listed.filter(row => row.state === WAITING && row.again && inUse(m, row.id)).filter(row => {
        const chosen = now.get(row.id) || chosenDate(row, m.typed);
        return !chosen.leave && (chosen.date || '') === (row.suggested ? row.suggested.date : '');
      }).map(row => ({ id: row.id, read_again: true }));
      if (!items.length) { say(m, READ_NONE); return undefined; }
      return act('again', `Asking for ${items.length === 1 ? 'that date' : `those ${items.length} dates`} to be read again…`, () => send(items, 'again'));
    }

    // Stop this batch (a batch uploaded by mistake: REFUTE-3's Q3-S1): the server's one Stop of each batch this view sent
    // files in - every file of it still being read, coded, or held for a paused reading, decided under each file's lock,
    // and the batch's later files refused (D612's third principle, D621's ninth) - pressed, it is the server's to answer
    function stopReads() {
      const m = ui();
      if (state.act || m.busy || !m.canReview) return undefined;
      const batches = [...new Set([...m.batches, m.batch])].filter(batch => UUID.test(batch));
      if (!batches.length) return undefined;
      return act('stop', 'Stopping this batch…', () => send(batches.map(batch => ({ batch, stop: true })), 'stop'));
    }

    // A batch going's Stop, in whichever practice of the person's it is (REFUTE-6's R6-MONEY-2): the server decides
    function stopBatch(batch) {
      if (state.act || !UUID.test(text(batch))) return undefined;
      return act('stop', 'Stopping the batch…', () => send([{ batch, stop: true }], 'stop'));
    }

    // Show the new list, or another batch's list: the person's act - the list drawn as the server has it now, said
    function show() {
      if (state.act) return undefined;
      return act('show', 'Reading the list again…', async m => {
        const { read, answer } = await refresh(false, true);
        if (ui() === m && answer) say(m, read ? ACTS.show.none : m.otherPractice ? OTHER_PRACTICE_BUSY : failureText('show', answer));
      });
    }

    // One row's controls on the page, to change in place (no list drawn again: the focus stays, PAGE-8), or null
    function controls(id) {
      const list = find('#bulkList');
      if (!list || typeof list.querySelector !== 'function' || !UUID.test(text(id))) return null;
      const box = list.querySelector(`input[data-bulk-date="${id}"]`);
      return box ? { box, leave: list.querySelector(`input[data-bulk-leave="${id}"]`) } : null;
    }

    function onClick(event) {
      if (!shown() || !state.slot.contains?.(event.target)) return;
      const button = event.target.closest?.('[data-bulk]');
      if (!button || button.disabled) return;  // a control out of use is never pressed (D621's fifth principle)
      const m = ui();
      const action = button.getAttribute('data-bulk');
      if (action === 'upload') upload();
      else if (action === 'stop') {
        if (m.busy && !m.stopAsked) { m.stopAsked = true; draw('top'); }
      } else if (action === 'retry') retry();
      else if (action === 'again') uploadAgain();
      else if (action === 'stopreads') stopReads();
      else if (action === 'stopbatch') stopBatch(button.getAttribute('data-batch'));
      else if ((action === 'clear' || action === 'forget') && !m.busy && !state.act) {
        forget();
        const left = { pending: m.pending, listed: m.listed, listChanged: m.listChanged, pendingLoaded: m.pendingLoaded,
          typed: m.typed, practice: m.practice, canReview: m.canReview, total: m.total, batchesWaiting: m.batchesWaiting,
          listBatch: m.listBatch, billing: m.billing, changedRows: m.changedRows, going: m.going, results: m.results,
          pendingAt: m.pendingAt, status: m.status };
        state.ui = Object.assign(freshUi(), left);
        draw('top');
      } else if (action === 'pick') {
        const id = button.getAttribute('data-id');
        const date = button.getAttribute('data-date');
        if (id && dayText(date) && inUse(m, id)) {  // a row done or being read takes no reading's date (R6-PAGE-3)
          m.typed.set(id, { date, leave: false, own: true });
          const found = controls(id);
          if (found) {  // in place: the row as it stands, its box given the reading's date
            found.box.value = date;
            found.box.disabled = false;
            if (found.leave) found.leave.checked = false;
          } else draw('list');
        }
      } else if (action === 'confirm') confirm();
      else if (action === 'readagain') readAgain();
      else if (action === 'show') show();
    }

    function onChange(event) {
      if (!shown() || !state.slot.contains?.(event.target) || event.target.disabled) return;
      const target = event.target;
      const m = ui();
      if (target.id === 'bulkFiles') chooseFiles(target.files);
      else if (target.id === 'bulkAttest') m.attested = target.checked === true;
      else if (target.name === 'bulkMode') {
        m.perFile = target.value === 'each';
        // the same for all again: every file waiting takes the one select's insurance, and its row shows it (PAGE-2)
        if (!m.perFile) for (const entry of m.entries) if (entry.status === 'waiting') entry.insurance = m.insurance;
        draw('top');
      } else if (target.name === 'bulkInsurance' && INSURANCE_VALUES.includes(target.value)) {
        if (m.perFile) return;  // not in use while each file has its own (it is drawn disabled)
        m.insurance = target.value;
        for (const entry of m.entries) if (entry.status === 'waiting') entry.insurance = target.value;
        draw('top');
      } else if (/^insurance-\d+$/.test(target.name || '') && INSURANCE_VALUES.includes(target.value)) {
        const entry = m.entries[Number(target.name.slice(10))];
        if (entry && entry.status === 'waiting' && m.perFile) entry.insurance = target.value;
      } else if (target.name === 'bulkListBatch') {
        const chosen = text(target.value);
        m.listBatch = UUID.test(chosen) ? chosen : '';
        show();
      } else if (target.hasAttribute?.('data-bulk-date')) {
        const id = target.getAttribute('data-bulk-date');
        const value = text(target.value);
        // a box the person emptied is their own choice too (REFUTE-3's PAGE-14): never filled in again by a tick
        m.typed.set(id, { date: value, leave: false, emptied: value === '', own: true });
      } else if (target.hasAttribute?.('data-bulk-leave')) {
        const id = target.getAttribute('data-bulk-leave');
        // a row that waits no more takes no tick: its Leave out, in use only while it holds the focus (the first
        // principle), shows what it held, and the row's box stays out of use (the seventh; my own attack, R6A-5)
        if (!inUse(m, id)) { target.checked = !target.checked; return; }
        const found = controls(id);
        const before = m.typed.get(id) || { date: '', leave: false };
        if (found) {  // in place: the box keeps what it holds, out of use while the file is left out
          found.box.disabled = target.checked === true;
          // unticked with nothing of the person's own, the row's entry is dropped and the box shows the row's suggestion
          // as the list has it now; ticked, the memory holds no reading's date as if the person had chosen it
          // (REFUTE-3's A2; REFUTE-4's R4-PAGE-2: ticked, drawn again, unticked)
          if (target.checked !== true && !before.own) {
            m.typed.delete(id);
            found.box.value = chosenDate(m.listed.find(item => item.id === id) || { id, suggested: null }, m.typed).date;
          } else if (before.own) {
            m.typed.set(id, { date: text(found.box.value), leave: target.checked === true, emptied: text(found.box.value) === '', own: true });
          } else m.typed.set(id, { date: '', leave: true, own: false });
          return;
        }
        // OC8: unticked with nothing of the person's own, the row is given back the date a reading suggested; a box the
        // person emptied is their own (PAGE-14)
        if (target.checked !== true && !before.own) m.typed.delete(id);
        else m.typed.set(id, { ...before, leave: target.checked === true });
        draw('list');
      }
    }

    function onDrop(event) {
      if (!shown() || !event.target.closest?.('.bulk-drop')) return;
      event.preventDefault?.();
      // files dropped while an act goes are not taken - said beside the act's words (my own attack, R6A-1)
      if (state.act) { say(ui(), `${ui().status} ${DROP_WAIT}`); return; }
      if (!ui().busy && !ui().started) chooseFiles(event.dataTransfer?.files);
    }

    function start(page) {
      if (!state.registry) return false;
      if (!state.registered) {
        state.registered = state.registry.registerView(VIEW, { title: VIEW_TITLE, render: renderView }) === true;
      }
      if (page && typeof page.addEventListener === 'function') {
        page.addEventListener('click', onClick);
        page.addEventListener('change', onChange);
        // a date box's every whole value, as it is typed: the page's memory follows the box
        page.addEventListener('input', event => { if (event.target?.hasAttribute?.('data-bulk-date')) onChange(event); });
        page.addEventListener('drop', onDrop);
        page.addEventListener('dragover', event => { if (event.target.closest?.('.bulk-drop')) event.preventDefault?.(); });
      }
      return true;
    }

    return { state, start, renderView, refresh, upload, retry, uploadAgain, confirm, readAgain, stopReads, stopBatch, show,
      chooseFiles, onClick, onChange, onDrop };
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
      escapeHtml, dayText, sizeText, newKey, fingerprint, pickFiles, uploadForm, batchRecord, readRecord, outcome,
      summaryText, readRow, readList, reasonText, dateMarkup, entryMarkup, batchHeadMarkup, batchFootMarkup, actionsMarkup, restoredText,
      chooserMarkup, settingsMarkup, chosenDate, pendingMarkup, viewMarkup, confirmItems, readResults, confirmedText,
      billingText, controlKey, createBulk, isRegistry, freshUi, VIEW, VIEW_TITLE, UPLOAD_URL, LIST_URL, DATES_URL,
      MAX_FILES, MAX_BYTES, POLL_MS, PACE_MS, STORE_KEY, STORE_MS, REASONS, NOT_READ_TEXT, PDF_ONLY, TOO_LARGE,
      TOO_MANY, EMPTY, OFFLINE_TEXT, SESSION_TEXT, OUTDATED_TEXT, STOPPED_TEXT, STOPPING_TEXT, ALREADY_TEXT, BUSY_TEXT,
      READ_ONLY, CONFIRM_NONE, NOT_ATTESTED, NONE_CHOSEN, FORGET_TEXT, REST_TEXT, CHANGED_TEXT, SHOW_TEXT, AGAIN_TEXT,
      STOP_READS_TEXT, LIST_OFFLINE, LIST_FAILED, CONFIRM_OFFLINE, OTHER_PRACTICE, OTHER_PRACTICE_BUSY, OTHER_KEPT,
      NOT_MATCHED_TEXT, AGAIN_NOTE, BAD_DATE_TEXT, SOURCES, READS, topMarkup, topParts, toSend, CHECK_NOTE,
      ROW_CHANGED_TEXT, rowShows, goingMarkup, RESULT_WORDS, ACT_MS, UPLOAD_MS, ACTS, UPLOAD_LATE, READ_NONE, GOING_ENDED,
      GOING_NEW, outcomeText, failureText, statusMarkup, batchTableMarkup,
    };
  }

  if (typeof window !== 'undefined' && typeof document !== 'undefined') {
    // the one thing kept: this tab's session storage, under STORE_KEY.<person> alone (a refusal reads as nothing kept)
    const tab = () => window.sessionStorage;
    createBulk({ registry: window.CPTStudio, location: window.location,
      random: count => window.crypto.getRandomValues(new Uint8Array(count)),
      setTimer: (fn, ms) => window.setTimeout(fn, ms), clearTimer: id => window.clearTimeout(id),
      store: { get: key => tab().getItem(key), set: (key, value) => tab().setItem(key, value), remove: key => tab().removeItem(key) },
      wait: ms => new Promise(resolve => window.setTimeout(resolve, ms)), clock: () => Date.now(),
      screen: { active: () => document.activeElement, height: () => window.innerHeight, scrollBy: (x, y) => window.scrollBy(x, y) } }).start(document);
  }
}
