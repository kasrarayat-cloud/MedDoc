'use strict';
// CPT Studio, the bulk upload (studio/bulk.py; the owner's request of 2026-12-02): a practice's owner or reviewer uploads
// many PDFs at once. Each file is an ordinary upload (POST /api/encounters, with the batch's id and no date of service),
// one at a time, through every rule of the one-file upload; the page stops at the first refusal that stops every file
// after it - uploads paused by billing, the upload limit, the session's end, a new build of the page - and says which
// files were not uploaded and why. Each uploaded file's date of service is read from the note before it is coded, by
// two readings that must agree; the page lists the documents whose date they did not settle, the date the system read
// filled in with the note's words, and a person confirms those with one click (or picks a date the note labels, types
// one, or leaves the file out) in one list (GET /api/bulk, POST /api/bulk/dates). It draws the view #bulk ("Upload
// many") through the page's registry, window.CPTStudio, and asks the server only through the registry's api (the
// build's header, the CSRF header, this origin, the page's own handling of a session that ended); its own refreshes
// are marked as polls, never the person's activity. A batch is bound to the practice it was started in (each file
// names it) and sends at most one file a second (nginx's upload zone). What the server sends is shown escaped, as
// sent: titles, states, dates and the note's own words that state them. One thing is kept in the browser, in this
// tab's session storage only, so a batch survives a sign-in or a reload: the batch's id, its practice, its person, and
// each file's attempt key, state and document under a fingerprint of the file - never a file's name or a byte of it -
// dropped once the batch is done, after a day, or for another person or practice. Everything above "browser wiring"
// is pure and tested under node (tests/frontend/bulk.test.cjs).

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
  const PACE_MS = 1000;  // at most one file a second: nginx's upload zone takes 60 a minute per client
  const STORE_KEY = 'cptstudio.bulk.batch';  // the one key this page keeps, in this tab's session storage
  const STORE_MS = 24 * 60 * 60 * 1000;  // a kept batch is dropped after a day (the server refuses older attempt keys)
  const INSURANCE = [['medicare', 'Medicare'], ['medicaid', 'Medicaid'], ['commercial', 'Commercial or other'],
    ['unknown', 'Not sure']];
  const INSURANCE_VALUES = INSURANCE.map(([value]) => value);
  const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
  const ISO_DAY = /^(\d{4})-(\d{2})-(\d{2})$/;
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const HTML_ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#x27;', '`': '&#x60;' };
  // the states a batch's row is still moving in: its date read, or its coding
  const MOVING = new Set(['reading_date', 'processing']);
  const WAITING = 'needs_date';
  const LEFT_OUT = 'left_out';
  const SOURCES = { agreed: 'read from the note', person: 'entered by' };

  const INTRO = 'Choose up to 200 PDF files. Each one is uploaded on its own, and its date of service is read from the '
    + 'note before it is coded. You confirm only the dates the reading cannot settle for certain.';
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
  const LOADING_TEXT = 'Loading…';
  const LIST_FAILED = 'The documents waiting for their date could not be loaded. Reload the page and try again.';
  const OTHER_PRACTICE = 'This page shows another practice than the one you are signed in to. Reload the page.';
  const CONFIRM_NONE = 'Enter a date, or choose Leave out, for at least one document first.';
  const FORGET_TEXT = 'Start a new batch instead';
  // why a document waits for a person (date_read.reason, studio.dates.decide's): a few plain sentences, never the
  // reason's own word - and none of them says a date shown is another event's: such a date is never offered
  const REASONS = {
    disagrees: 'The date the system read and the date the note labels differ. Check which is the date of service.',
    unconfirmed: 'The date the system read is not confirmed by one date the note labels as its date of service. Check it.',
    day_first: 'This note writes its dates day first (day/month/year), so its date is not read automatically. Check it.',
    other_event: 'The date the system read is one the note gives for another event, so it is not offered. Choose or enter the date of service.',
    unchecked: 'The date the system read could not be checked against the note\'s own words, so it is not offered.',
    no_date: 'The system could not tell the date of service from the note.',
    stopped: 'Reading the date was stopped.',
    billing: 'The date was read, but coding could not start: uploads are paused. Confirm it when they start again.',
    not_started: 'The date was read, but coding could not start. Confirm it to start coding.',
  };
  const NOT_READ_TEXT = 'The date could not be read automatically this time.';
  const DAY_FIRST_TEXT = 'The dates shown are read day first, as this note writes them.';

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
  // made), the attestation
  function uploadForm(entry, batch, practice, Form = FormData) {
    const form = new Form();
    form.append('file', entry.file, entry.name);
    form.append('insurance', INSURANCE_VALUES.includes(entry.insurance) ? entry.insurance : 'unknown');
    form.append('batch', batch);
    form.append('workspace', practice);
    form.append('client_key', entry.key);
    form.append('synthetic_attestation', 'yes');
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
  // every part of it is one this page wrote
  function readRecord(raw, user, practice, now) {
    let value;
    try { value = JSON.parse(text(raw)); } catch { return null; }
    if (!isObject(value) || value.v !== 1 || !user || value.user !== user || !practice || value.practice !== practice
      || !UUID.test(text(value.batch)) || !Number.isFinite(value.at) || now - value.at > STORE_MS || now < value.at
      || !Array.isArray(value.files) || value.files.length > MAX_FILES) return null;
    const files = new Map();
    for (const item of value.files) {
      if (!isObject(item) || !/^[0-9a-f]{14}$/.test(text(item.h)) || !UUID.test(text(item.key))
        || !['uploaded', 'pending', 'done'].includes(item.status) || (item.status === 'uploaded' && !UUID.test(text(item.id)))) return null;
      files.set(item.h, { key: item.key, status: item.status, id: item.status === 'uploaded' ? item.id : '',
        insurance: INSURANCE_VALUES.includes(item.insurance) ? item.insurance : 'unknown' });
    }
    return { batch: value.batch, practice: value.practice, files };
  }

  // What one file's answer means for the batch: uploaded; refused, this file alone (the server's own sentence); or
  // stopped - every file after it is not tried - with the sentence that says why
  function outcome(answer) {
    const status = isObject(answer) && Number.isInteger(answer.status) ? answer.status : 0;
    const body = isObject(answer) && isObject(answer.body) ? answer.body : {};
    if (status === 201 && typeof body.id === 'string' && UUID.test(body.id)) return { kind: 'uploaded', id: body.id };
    // a file the batch already holds (the same bytes, sent again after a sign-in): its document, nothing made again
    if (status === 200 && body.already_uploaded === true && typeof body.id === 'string' && UUID.test(body.id)) {
      return { kind: 'uploaded', id: body.id, already: true };
    }
    if (status === 0) return { kind: 'stop', reason: 'offline', text: OFFLINE_TEXT };
    if (status === 401) return { kind: 'stop', reason: 'session', text: SESSION_TEXT };
    if (status === 409 && body.error_code === 'client_outdated') return { kind: 'stop', reason: 'outdated', text: OUTDATED_TEXT };
    if (status === 409 && isObject(body.details) && typeof body.details.billing === 'string') {
      return { kind: 'stop', reason: 'billing', text: text(body.error) || UNKNOWN_TEXT };
    }
    if (status === 409 && isObject(body.details) && body.details.bulk === 'batch_full') {
      return { kind: 'stop', reason: 'batch_full', text: text(body.error) || UNKNOWN_TEXT };
    }
    // a batch's own limit: one batch at a time a person (the server's rate_limited, with the seconds to wait); a 429
    // with no such answer is nginx's, the server taking many uploads at once
    if (status === 429) {
      const seconds = Number.isInteger(body.retry_after) && body.retry_after > 0 ? body.retry_after : null;
      if (seconds === null) return { kind: 'stop', reason: 'limit', retryAfter: null, text: BUSY_TEXT };
      const wait = seconds < 90 ? `${seconds} seconds` : `about ${Math.ceil(seconds / 60)} minutes`;
      return { kind: 'stop', reason: 'limit', retryAfter: seconds,
        text: `Not uploaded yet: another batch of yours is still being uploaded, and CPT Studio takes one batch at a time. Try these again in ${wait}.` };
    }
    if (status === 403 && body.error === 'password_change_required') return { kind: 'stop', reason: 'session', text: SESSION_TEXT };
    // the member's role no longer uploads: every file after this one would be refused the same way
    if (status === 403) return { kind: 'stop', reason: 'role', text: text(body.error) || READ_ONLY };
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
      source: Object.hasOwn(SOURCES, date.source) ? date.source : null, quote: text(date.quote), reason: text(date.reason),
      found: suggested ? found.filter(item => item.date !== suggested.date) : found, suggested,
      dayFirst: date.day_first === true };
  }

  function readList(body) {
    if (!isObject(body) || !Array.isArray(body.documents)) return null;
    return { rows: body.documents.map(readRow).filter(Boolean), workspace: text(body.workspace) };
  }

  function reasonText(reason) {
    if (Object.hasOwn(REASONS, reason)) return REASONS[reason];
    return reason ? NOT_READ_TEXT : '';
  }

  // Where a settled date came from, in words, with the note's own words that state it
  function dateMarkup(row) {
    if (!row.service_date) return '';
    const day = `<strong>${escapeHtml(dayText(row.service_date))}</strong>`;
    if (row.source === 'person') return `${day} <span class="bulk-source">entered by a person</span>`;
    if (row.source && row.quote) {
      return `${day} <span class="bulk-source">${escapeHtml(SOURCES[row.source])}:</span> <q>${escapeHtml(row.quote)}</q>`;
    }
    return day;
  }

  function insuranceSelect(name, chosen, label) {
    return `<label class="bulk-insurance"><span class="bulk-sr">${escapeHtml(label)}</span><select name="${escapeHtml(name)}">`
      + INSURANCE.map(([value, words]) => `<option value="${value}"${value === chosen ? ' selected' : ''}>${escapeHtml(words)}</option>`).join('')
      + '</select></label>';
  }

  const ENTRY_WORDS = { waiting: 'Waiting', uploading: 'Uploading…', uploaded: 'Uploaded', refused: 'Not uploaded',
    not_uploaded: 'Not uploaded' };

  function entryMarkup(entry, index, ui, rowsById) {
    const row = entry.id ? rowsById.get(entry.id) : null;
    let status = escapeHtml(ENTRY_WORDS[entry.status] || '');
    if (entry.why) status += `<small>${escapeHtml(entry.why)}</small>`;
    if (row) {
      status = `<a href="#doc/${escapeHtml(encodeURIComponent(row.id))}">${escapeHtml(row.label)}</a>`;
      const date = dateMarkup(row);
      if (date) status += `<small>${date}</small>`;
      else if (row.state === WAITING) status += `<small>${escapeHtml(reasonText(row.reason))}</small>`;
    }
    const insurance = ui.perFile && entry.status === 'waiting' && !ui.busy
      ? insuranceSelect(`insurance-${index}`, entry.insurance, `Insurance of ${entry.name}`)
      : escapeHtml((INSURANCE.find(([value]) => value === entry.insurance) || INSURANCE[3])[1]);
    return `<tr data-entry="${index}" data-status="${escapeHtml(entry.status)}"><td>${escapeHtml(entry.name)}<small>${escapeHtml(sizeText(entry.size))}</small></td>`
      + `<td>${insurance}</td><td>${status}</td></tr>`;
  }

  function batchMarkup(ui) {
    if (!ui.entries.length) return '';
    const rowsById = new Map(ui.rows.map(row => [row.id, row]));
    const missing = ui.entries.filter(entry => entry.status === 'refused' || entry.status === 'not_uploaded');
    const retry = !ui.busy && ui.entries.some(entry => entry.status === 'not_uploaded');
    return `<section class="card bulk-batch" aria-labelledby="bulkBatchTitle"><div class="section-heading"><h2 id="bulkBatchTitle">This batch</h2>`
      + `<p id="bulkSummary" role="status">${escapeHtml(summaryText(ui.entries, ui.busy))}</p></div>`
      + (ui.stopped ? `<p class="bulk-stopped" id="bulkStopped">${escapeHtml(ui.stopped)}</p>` : '')
      + `<div class="bulk-scroll"><table class="bulk-table"><thead><tr><th scope="col">File</th><th scope="col">Insurance</th><th scope="col">Status</th></tr></thead>`
      + `<tbody>${ui.entries.map((entry, index) => entryMarkup(entry, index, ui, rowsById)).join('')}</tbody></table></div>`
      + (missing.length && !ui.busy ? `<div class="bulk-missing"><h3>Not uploaded (${missing.length})</h3><ul>${missing.map(entry => `<li>${escapeHtml(entry.name)}: ${escapeHtml(entry.why)}</li>`).join('')}</ul></div>` : '')
      + '<div class="bulk-actions">'
      + (ui.busy ? '<button type="button" class="button secondary" data-bulk="stop">Stop after this file</button>' : '')
      + (retry ? '<button type="button" class="button primary" data-bulk="retry">Try the files not uploaded again</button>' : '')
      + (!ui.busy ? '<button type="button" class="button secondary" data-bulk="clear">Choose other files</button>' : '')
      + '</div></section>';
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
    return '<section class="card bulk-choose" aria-labelledby="bulkChooseTitle"><div class="section-heading"><h2 id="bulkChooseTitle">Choose the files</h2></div>'
      + (ui.restored ? `<div class="bulk-restored" role="status"><p>${escapeHtml(restoredText(ui.restored))}</p>`
        + `<button type="button" class="button secondary" data-bulk="forget">${escapeHtml(FORGET_TEXT)}</button></div>` : '')
      + '<label class="drop-zone bulk-drop"><input type="file" id="bulkFiles" accept=".pdf,application/pdf" multiple>'
      + '<strong>Choose PDF files</strong><span>or drop them here · up to 200 · up to 15 MB each</span></label>'
      + (ui.refused.length ? `<div class="bulk-missing"><h3>Not taken (${ui.refused.length})</h3><ul>${ui.refused.map(item => `<li>${escapeHtml(item.name)}: ${escapeHtml(item.why)}</li>`).join('')}</ul></div>` : '')
      + (ui.error ? `<p class="form-error" role="alert">${escapeHtml(ui.error)}</p>` : '')
      + '</section>';
  }

  function settingsMarkup(ui) {
    if (!ui.entries.length || ui.started) return '';
    const n = ui.entries.length;
    return '<section class="card bulk-settings" aria-labelledby="bulkSettingsTitle"><div class="section-heading"><h2 id="bulkSettingsTitle">Insurance and upload</h2></div>'
      + '<fieldset class="bulk-mode"><legend>Insurance</legend>'
      + `<label><input type="radio" name="bulkMode" value="same"${ui.perFile ? '' : ' checked'}> The same for all</label> `
      + insuranceSelect('bulkInsurance', ui.insurance, 'Insurance for every file')
      + `<label><input type="radio" name="bulkMode" value="each"${ui.perFile ? ' checked' : ''}> Choose for each file</label></fieldset>`
      + `<label class="bulk-check"><input type="checkbox" id="bulkAttest"${ui.attested ? ' checked' : ''}> ${escapeHtml(ATTEST)}</label>`
      + (billingText(ui.billing, n) ? `<p class="bulk-billing" id="bulkBilling">${escapeHtml(billingText(ui.billing, n))}</p>` : '')
      + (ui.error ? `<p class="form-error" role="alert">${escapeHtml(ui.error)}</p>` : '')
      + `<div class="bulk-actions"><button type="button" class="button primary" data-bulk="upload">Upload ${n} file${n === 1 ? '' : 's'}</button></div></section>`;
  }

  // Billing's word before a batch starts (the session's billing block, the server's own figures; nothing while billing
  // is off): uploads already paused, or fewer documents left than files chosen - the server still decides each file
  function billingText(block, files) {
    if (!isObject(block)) return '';
    if (block.paused === 'funds' || block.paused === 'bill_overdue') return 'Uploads are paused for this practice, so no file can be uploaded now.';
    const left = block.documents_left;
    if (block.method === 'prepaid' && Number.isInteger(left) && left >= 0 && left < files) {
      return `What is available covers ${left} more document${left === 1 ? '' : 's'}: the upload stops after the ${left === 1 ? 'first' : `first ${left}`}, and says which files were not uploaded.`;
    }
    return '';
  }

  // A row's date as the confirm takes it: the person's own choice, else the date the system read (prefilled: one click)
  function chosenDate(row, typed) {
    return typed.get(row.id) || { date: row.suggested ? row.suggested.date : '', leave: false };
  }

  // The documents waiting for a person's date: one compact list, one button. Each row: why it waits (a sentence that
  // never calls a date it offers another event's), the date the system read filled in with the note's words, the
  // dates the note labels to pick with one click, a date box and Leave out
  function pendingMarkup(ui) {
    if (ui.pendingError) return `<section class="card bulk-pending"><p class="empty-state">${escapeHtml(ui.pendingError)}</p></section>`;
    const rows = ui.pending.filter(row => row.state === WAITING);
    if (!rows.length) return '';
    const can = ui.canReview;
    const items = rows.map(row => {
      const typed = chosenDate(row, ui.typed);
      const result = ui.results.get(row.id);
      const chips = row.found.map(item => ({ date: item.date, words: `${dayText(item.date)}: “${item.quote}”` }));
      const read = row.suggested ? `<p class="bulk-read">Read by the system: <strong>${escapeHtml(dayText(row.suggested.date))}</strong>`
        + ` from <q>${escapeHtml(text(row.suggested.quote))}</q></p>` : '';
      return `<li class="bulk-pending-row" data-pending="${escapeHtml(row.id)}"><div><a href="#doc/${escapeHtml(encodeURIComponent(row.id))}">${escapeHtml(row.title)}</a>`
        + `<small>${escapeHtml(reasonText(row.reason))}${row.dayFirst ? ` ${escapeHtml(DAY_FIRST_TEXT)}` : ''}</small>`
        + read
        + (chips.length ? `<div class="bulk-chips"><span class="bulk-chips-label">The note labels:</span>${chips.map(chip => (can
          ? `<button type="button" class="chip" data-bulk="pick" data-id="${escapeHtml(row.id)}" data-date="${escapeHtml(chip.date)}">${escapeHtml(chip.words)}</button>`
          : `<span class="chip">${escapeHtml(chip.words)}</span>`)).join('')}</div>` : '')
        + (result ? `<small class="bulk-result" data-outcome="${escapeHtml(result.outcome)}">${escapeHtml(result.text)}</small>` : '')
        + '</div>'
        + (can ? `<div class="bulk-confirm"><label><span>Date of service</span><input type="date" data-bulk-date="${escapeHtml(row.id)}" value="${escapeHtml(typed.date)}"${typed.leave ? ' disabled' : ''}></label>`
          + `<label class="bulk-check"><input type="checkbox" data-bulk-leave="${escapeHtml(row.id)}"${typed.leave ? ' checked' : ''}> Leave out</label></div>` : '')
        + '</li>';
    }).join('');
    return `<section class="card bulk-pending" aria-labelledby="bulkPendingTitle"><div class="section-heading"><h2 id="bulkPendingTitle">Dates to confirm</h2><span class="small-badge">${rows.length}</span>`
      + '<p>Two readings of these notes did not settle their date of service. The date the system read is filled in where it could be checked against the note: confirm it, choose a date the note labels, enter another, or leave the file out. Coding starts once a date is confirmed.</p></div>'
      + `<ul class="bulk-pending-list">${items}</ul>`
      + (ui.confirmError ? `<p class="form-error" role="alert">${escapeHtml(ui.confirmError)}</p>` : '')
      + (can ? `<div class="bulk-actions"><button type="button" class="button primary" data-bulk="confirm"${ui.confirming ? ' disabled aria-busy="true"' : ''}>Confirm and start coding</button></div>` : '')
      + '</section>';
  }

  function viewMarkup(ui) {
    if (ui.otherPractice) return `<p class="empty-state">${escapeHtml(OTHER_PRACTICE)}</p>`;
    return `<div class="bulk-view"><div class="heading-row bulk-heading"><div><h1>${escapeHtml(VIEW_TITLE)}</h1><p>${escapeHtml(ui.canReview ? INTRO : READ_ONLY)}</p></div></div>`
      + (ui.canReview ? chooserMarkup(ui) + settingsMarkup(ui) + batchMarkup(ui) : '')
      + (ui.pendingLoaded ? pendingMarkup(ui) : `<p class="bulk-muted">${escapeHtml(LOADING_TEXT)}</p>`)
      + '</div>';
  }

  // The confirm's items: a date for each document given one (a real day: the person's, or the date the system read,
  // prefilled), Leave out for each so chosen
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

  const RESULT_WORDS = { started: 'Confirmed: coding has started.', left_out: 'Left out: it will not be coded.' };

  // What a confirm did, in one sentence for the page's notice: how many started coding, and how many were left out
  function confirmedText(results) {
    const all = [...results.values()];
    const started = all.filter(item => item.outcome === 'started').length;
    const left = all.filter(item => item.outcome === 'left_out').length;
    const parts = [];
    if (started) parts.push(`${started} confirmed: coding has started`);
    if (left) parts.push(`${left} left out`);
    return parts.length ? `${parts.join('; ')}.` : '';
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

  // --- browser wiring: one instance per page, its registry and browser parts given ------------------------------------

  function isRegistry(registry) {
    return isObject(registry) && ['api', 'session', 'onSession', 'registerView', 'slot', 'toast']
      .every(name => typeof registry[name] === 'function');
  }

  function freshUi() {
    return { entries: [], refused: [], rows: [], pending: [], pendingLoaded: false, pendingError: '', typed: new Map(),
      results: new Map(), batch: '', busy: false, started: false, stopAsked: false, stopped: '', perFile: false,
      insurance: 'unknown', attested: false, error: '', confirmError: '', confirming: false, canReview: false, billing: null,
      practice: '', otherPractice: false, batchPractice: '', record: new Map(), restored: null };
  }

  // ``store``: this tab's session storage behind {get, set, remove} (browser wiring; none in a test that gives none);
  // ``wait`` and ``clock``: a pause of n ms and the time in ms, which pace the uploads (none given: no pacing)
  function createBulk({ registry, location: address, random, setTimer, clearTimer, Form, store, wait, clock } = {}) {
    const state = { registry: isRegistry(registry) ? registry : null, ui: freshUi(), slot: null, timer: null,
      serial: 0, registered: false, lastPost: null };
    const ui = () => state.ui;
    const shown = () => Boolean(state.slot) && state.slot.isConnected !== false && address?.hash === VIEW_HASH;
    const session = () => {
      try { return state.registry.session(); } catch { return null; }
    };
    const nowMs = () => (typeof clock === 'function' ? clock() : Date.now());
    const kept = isObject(store) && ['get', 'set', 'remove'].every(name => typeof store[name] === 'function') ? store : null;

    // The batch this tab keeps (X3: a sign-in or a reload loses nothing): written before every file is sent and after
    // every answer, so whatever ends the page - a session that ended, a sign-out, a reload - finds it; dropped when no
    // file of it is left to send. Never a file's name: its fingerprint
    function keep() {
      const m = ui();
      const user = text(session()?.user?.id);
      if (!kept || !user || !m.batch || !m.batchPractice) return;
      try {
        if ([...m.record.values()].some(item => item.status === 'pending')) kept.set(batchRecord(m, user, nowMs()));
        else kept.remove();
      } catch { /* storage refused (a private window, a full quota): the batch lives in this page's memory alone */ }
    }

    function forget() {
      try { kept?.remove(); } catch { /* nothing kept */ }
    }

    // What became of one file, in the kept record: uploaded (its document), pending (to send again), done (refused on
    // its own)
    function note(entry) {
      const m = ui();
      const status = entry.status === 'uploaded' ? 'uploaded' : entry.status === 'refused' ? 'done' : 'pending';
      m.record.set(entry.h, { key: entry.key, status, id: status === 'uploaded' ? entry.id : '', insurance: entry.insurance });
    }

    function draw() {
      if (!shown()) return;
      state.slot.innerHTML = viewMarkup(ui());
    }

    function stopPolling() {
      if (state.timer !== null && typeof clearTimer === 'function') clearTimer(state.timer);
      state.timer = null;
    }

    // While the batch's rows still move (a date read, a coding review), read them again every POLL_MS, view shown
    // the timer's reads are polls (X4): the server never counts them as the person's activity (B5)
    function schedule() {
      stopPolling();
      const m = ui();
      const moving = m.busy || m.rows.some(row => MOVING.has(row.state))
        || (m.batch && m.entries.some(entry => entry.status === 'uploaded' && !m.rows.some(row => row.id === entry.id)));
      if (!moving || !shown() || typeof setTimer !== 'function') return;
      state.timer = setTimer(() => { state.timer = null; refresh(true); }, POLL_MS);
    }

    async function readBatch(poll) {
      const m = ui();
      if (!m.batch) return;
      const answer = await state.registry.api(`${LIST_URL}?batch=${encodeURIComponent(m.batch)}`, { poll: poll === true });
      const list = answer.status === 200 ? readList(answer.body) : null;
      if (list && ui() === m) m.rows = list.rows;
    }

    async function readPending(poll) {
      const m = ui();
      const answer = await state.registry.api(LIST_URL, { poll: poll === true });
      if (ui() !== m) return;
      const list = answer.status === 200 ? readList(answer.body) : null;
      m.pendingLoaded = true;
      if (!list) {
        m.pendingError = answer.status === 0 ? OFFLINE_TEXT : LIST_FAILED;
        return;
      }
      if (m.practice && list.workspace && list.workspace !== m.practice) {
        m.otherPractice = true;
        return;
      }
      m.pendingError = '';
      m.pending = list.rows;
      for (const id of [...m.typed.keys()]) if (!m.pending.some(row => row.id === id && row.state === WAITING)) m.typed.delete(id);
    }

    async function refresh(poll = false) {
      const serial = state.serial;
      await Promise.all([readBatch(poll), readPending(poll)]);
      if (serial !== state.serial) return;
      draw();
      schedule();
    }

    function renderView(slot) {
      state.serial += 1;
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
      if (!m.entries.length && !m.restored && kept) {  // a batch this tab kept: offered to go on with
        let raw = null;
        try { raw = kept.get(); } catch { raw = null; }
        const record = raw ? readRecord(raw, text(now?.user?.id), m.practice, nowMs()) : null;
        if (record && [...record.files.values()].some(item => item.status === 'pending')) m.restored = record;
        else if (raw) forget();  // another person's, another practice's, a day old, or done: never shown
      }
      draw();
      return refresh();
    }

    // The files chosen. After a kept batch was offered, a file it holds (by its fingerprint) takes back its attempt key,
    // its insurance and - once uploaded - its document, and goes on in that batch; none of them there, a new batch
    function chooseFiles(list) {
      const m = ui();
      const picked = pickFiles(list, m.insurance, random);
      for (const entry of picked.files) entry.h = fingerprint(entry.file);
      const restored = m.restored;
      if (restored && picked.files.some(entry => restored.files.has(entry.h))) {
        m.batch = restored.batch;
        m.batchPractice = restored.practice;
        m.record = new Map(restored.files);
        for (const entry of picked.files) {
          const before = restored.files.get(entry.h);
          if (!before) continue;
          Object.assign(entry, { key: before.key, insurance: before.insurance, id: before.id,
            status: before.status === 'uploaded' ? 'uploaded' : 'waiting', why: before.status === 'uploaded' ? ALREADY_TEXT : '' });
        }
      } else if (restored) {
        forget();
        m.batch = '';
        m.batchPractice = '';
        m.record = new Map();
      }
      m.restored = null;
      m.entries = picked.files;
      m.refused = picked.refused;
      m.error = '';
      m.stopped = '';
      draw();
    }

    async function upload() {
      const m = ui();
      if (m.busy) return;
      if (!m.entries.length) { m.error = NONE_CHOSEN; draw(); return; }
      if (!m.attested) { m.error = NOT_ATTESTED; draw(); return; }
      // the batch is bound to the practice it is started in (X1): every file names it, and the server stores it there
      // or refuses it - never in whichever practice is active by then
      if (!m.batch) { m.batch = newKey(random); m.batchPractice = m.practice; }
      if (!m.perFile) for (const entry of m.entries) if (entry.status === 'waiting') entry.insurance = m.insurance;
      m.error = '';
      m.stopped = '';
      m.started = true;
      m.busy = true;
      m.stopAsked = false;
      for (const entry of m.entries) note(entry);
      keep();
      draw();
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
        draw();
        state.lastPost = nowMs();
        const answer = await state.registry.api(UPLOAD_URL, { method: 'POST', form: uploadForm(entry, m.batch, m.batchPractice, Form) });
        if (ui() !== m) return;
        const result = outcome(answer);
        if (result.kind === 'uploaded') {
          entry.status = 'uploaded';
          entry.id = result.id;
          entry.why = result.already ? ALREADY_TEXT : '';
        } else if (result.kind === 'refused') {
          entry.status = 'refused';
          entry.why = result.text;
        } else {
          // every file from this one on is not uploaded, and says why: the batch stops here
          for (const rest of m.entries) {
            if (rest.status === 'uploading' || rest.status === 'waiting') {
              rest.status = 'not_uploaded';
              rest.why = result.text;
              note(rest);
            }
          }
          m.stopped = result.text;
          keep();
          break;
        }
        note(entry);
        keep();
      }
      m.busy = false;
      draw();
      return refresh();
    }

    function retry() {
      const m = ui();
      if (m.busy) return undefined;
      for (const entry of m.entries) if (entry.status === 'not_uploaded') { entry.status = 'waiting'; entry.why = ''; }
      return upload();
    }

    async function confirm() {
      const m = ui();
      if (m.confirming || !m.canReview) return;
      const items = confirmItems(m.pending, m.typed);
      if (!items.length) { m.confirmError = CONFIRM_NONE; draw(); return; }
      m.confirmError = '';
      m.confirming = true;
      draw();
      const answer = await state.registry.api(DATES_URL, { method: 'POST', json: { items } });
      if (ui() !== m) return;
      m.confirming = false;
      if (answer.status === 200) {
        m.results = readResults(answer.body);
        for (const [id, result] of m.results) if (result.outcome !== 'refused') m.typed.delete(id);
        const told = confirmedText(m.results);
        if (told) state.registry.toast(told);
      } else {
        m.confirmError = text(answer.body?.error) || (answer.status === 0 ? OFFLINE_TEXT : UNKNOWN_TEXT);
      }
      await refresh();
    }

    function onClick(event) {
      if (!shown() || !state.slot.contains?.(event.target)) return;
      const button = event.target.closest?.('[data-bulk]');
      if (!button) return;
      const m = ui();
      const action = button.getAttribute('data-bulk');
      if (action === 'upload') upload();
      else if (action === 'stop') { m.stopAsked = true; }
      else if (action === 'retry') retry();
      else if ((action === 'clear' || action === 'forget') && !m.busy) {
        forget();
        const left = { pending: m.pending, pendingLoaded: m.pendingLoaded, typed: m.typed, practice: m.practice, canReview: m.canReview };
        state.ui = Object.assign(freshUi(), left);
        draw();
      } else if (action === 'pick') {
        const id = button.getAttribute('data-id');
        const date = button.getAttribute('data-date');
        if (id && dayText(date)) {
          m.typed.set(id, { date, leave: false });
          draw();
        }
      } else if (action === 'confirm') confirm();
    }

    function onChange(event) {
      if (!shown() || !state.slot.contains?.(event.target)) return;
      const target = event.target;
      const m = ui();
      if (target.id === 'bulkFiles') chooseFiles(target.files);
      else if (target.id === 'bulkAttest') m.attested = target.checked === true;
      else if (target.name === 'bulkMode') { m.perFile = target.value === 'each'; draw(); }
      else if (target.name === 'bulkInsurance' && INSURANCE_VALUES.includes(target.value)) {
        m.insurance = target.value;
        for (const entry of m.entries) if (entry.status === 'waiting') entry.insurance = target.value;
      } else if (/^insurance-\d+$/.test(target.name || '') && INSURANCE_VALUES.includes(target.value)) {
        const entry = m.entries[Number(target.name.slice(10))];
        if (entry && entry.status === 'waiting') entry.insurance = target.value;
      } else if (target.hasAttribute?.('data-bulk-date')) {
        const id = target.getAttribute('data-bulk-date');
        m.typed.set(id, { date: text(target.value), leave: false });
      } else if (target.hasAttribute?.('data-bulk-leave')) {
        const id = target.getAttribute('data-bulk-leave');
        const before = m.typed.get(id) || { date: '', leave: false };
        m.typed.set(id, { date: before.date, leave: target.checked === true });
        draw();
      }
    }

    function onDrop(event) {
      if (!shown() || !event.target.closest?.('.bulk-drop')) return;
      event.preventDefault?.();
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
        page.addEventListener('drop', onDrop);
        page.addEventListener('dragover', event => { if (event.target.closest?.('.bulk-drop')) event.preventDefault?.(); });
      }
      return true;
    }

    return { state, start, renderView, refresh, upload, retry, confirm, chooseFiles, onClick, onChange, onDrop };
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
      escapeHtml, dayText, sizeText, newKey, fingerprint, pickFiles, uploadForm, batchRecord, readRecord, outcome,
      summaryText, readRow, readList, reasonText, dateMarkup, entryMarkup, batchMarkup, restoredText, chooserMarkup,
      settingsMarkup, chosenDate, pendingMarkup, viewMarkup, confirmItems, readResults, confirmedText, billingText,
      createBulk, isRegistry, freshUi, VIEW, VIEW_TITLE, UPLOAD_URL, LIST_URL, DATES_URL, MAX_FILES, MAX_BYTES, POLL_MS,
      PACE_MS, STORE_KEY, STORE_MS, REASONS, NOT_READ_TEXT, DAY_FIRST_TEXT, PDF_ONLY, TOO_LARGE, TOO_MANY, EMPTY,
      OFFLINE_TEXT, SESSION_TEXT, OUTDATED_TEXT, STOPPED_TEXT, ALREADY_TEXT, BUSY_TEXT, READ_ONLY, CONFIRM_NONE,
      NOT_ATTESTED, NONE_CHOSEN, FORGET_TEXT,
    };
  }

  if (typeof window !== 'undefined' && typeof document !== 'undefined') {
    // the one thing kept: this tab's session storage, under STORE_KEY alone (a refusal there reads as nothing kept)
    const tab = () => window.sessionStorage;
    createBulk({ registry: window.CPTStudio, location: window.location,
      random: count => window.crypto.getRandomValues(new Uint8Array(count)),
      setTimer: (fn, ms) => window.setTimeout(fn, ms), clearTimer: id => window.clearTimeout(id),
      store: { get: () => tab().getItem(STORE_KEY), set: value => tab().setItem(STORE_KEY, value), remove: () => tab().removeItem(STORE_KEY) },
      wait: ms => new Promise(resolve => window.setTimeout(resolve, ms)), clock: () => Date.now() }).start(document);
  }
}
