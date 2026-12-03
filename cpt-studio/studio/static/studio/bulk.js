'use strict';
// CPT Studio, the bulk upload (studio/bulk.py; the owner's request of 2026-12-02): a practice's owner or reviewer uploads
// many PDFs at once. Each file is an ordinary upload (POST /api/encounters, with the batch's id and no date of service),
// one at a time, through every rule of the one-file upload; the page stops at the first refusal that stops every file
// after it - uploads paused by billing, the upload limit, the session's end, a new build of the page - and says which
// files were not uploaded and why. Each uploaded file's date of service is read from the note before it is coded; the
// page lists the documents whose date could not be read for certain, and a person confirms those (or leaves them out)
// in one list (GET /api/bulk, POST /api/bulk/dates). It draws the view #bulk ("Upload many") through the page's
// registry, window.CPTStudio, and asks the server only through the registry's api (the build's header, the CSRF
// header, this origin, the page's own handling of a session that ended). What the server sends is shown escaped, as
// sent: titles, states, dates and the note's own words that state them. Nothing is kept anywhere but this page's
// memory. Everything above "browser wiring" is pure and tested under node (tests/frontend/bulk.test.cjs).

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
  const SOURCES = { label: 'from the note', read: 'read by the system from the note', person: 'entered by' };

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
  const UNKNOWN_TEXT = 'The server did not answer in a way this page can read.';
  const STOPPED_TEXT = 'You stopped the upload before this file.';
  const LOADING_TEXT = 'Loading…';
  const LIST_FAILED = 'The documents waiting for their date could not be loaded. Reload the page and try again.';
  const OTHER_PRACTICE = 'This page shows another practice than the one you are signed in to. Reload the page.';
  const CONFIRM_NONE = 'Enter a date, or choose Leave out, for at least one document first.';
  // why a document waits for a person (date_read.reason): a few plain sentences, never the reason's own word
  const REASONS = {
    disagrees: 'The dates the note labels and the date the system read disagree.',
    doubted: 'The only date found is one the note gives for another event.',
    several_dates: 'The note gives more than one date that could be the date of service.',
    outside_window: 'The date found is later than today or before 2000.',
    no_date: 'The system found no date of service in the note.',
    stopped: 'Reading the date was stopped.',
    billing: 'The date was read, but coding could not start: uploads are paused. Confirm it when they start again.',
    not_started: 'The date was read, but coding could not start. Confirm it to start coding.',
  };
  const UNCHECKED = new Set(['quote_not_found', 'quote_without_the_date', 'quote_with_other_dates', 'birth_date',
    'no_quote', 'not_a_date', 'no_answer']);
  const UNCHECKED_TEXT = 'The system read a date, but it could not be checked against the note\'s own words.';
  const NOT_READ_TEXT = 'The date could not be read automatically this time.';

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

  // One file's upload as the page posts it: the file, its insurance, the batch, its attempt's key (the same on every
  // try of this file, so a try whose answer was lost answers the document the first made), the attestation
  function uploadForm(entry, batch, Form = FormData) {
    const form = new Form();
    form.append('file', entry.file, entry.name);
    form.append('insurance', INSURANCE_VALUES.includes(entry.insurance) ? entry.insurance : 'unknown');
    form.append('batch', batch);
    form.append('client_key', entry.key);
    form.append('synthetic_attestation', 'yes');
    return form;
  }

  // What one file's answer means for the batch: uploaded; refused, this file alone (the server's own sentence); or
  // stopped - every file after it is not tried - with the sentence that says why
  function outcome(answer) {
    const status = isObject(answer) && Number.isInteger(answer.status) ? answer.status : 0;
    const body = isObject(answer) && isObject(answer.body) ? answer.body : {};
    if (status === 201 && typeof body.id === 'string' && UUID.test(body.id)) return { kind: 'uploaded', id: body.id };
    if (status === 0) return { kind: 'stop', reason: 'offline', text: OFFLINE_TEXT };
    if (status === 401) return { kind: 'stop', reason: 'session', text: SESSION_TEXT };
    if (status === 409 && body.error_code === 'client_outdated') return { kind: 'stop', reason: 'outdated', text: OUTDATED_TEXT };
    if (status === 409 && isObject(body.details) && typeof body.details.billing === 'string') {
      return { kind: 'stop', reason: 'billing', text: text(body.error) || UNKNOWN_TEXT };
    }
    if (status === 429) {
      const seconds = Number.isInteger(body.retry_after) && body.retry_after > 0 ? body.retry_after : null;
      const wait = seconds === null ? 'a few minutes' : seconds < 90 ? `${seconds} seconds` : `about ${Math.ceil(seconds / 60)} minutes`;
      return { kind: 'stop', reason: 'limit', retryAfter: seconds,
        text: `Not uploaded yet: CPT Studio takes 30 uploads per person in 10 minutes. Try these again in ${wait}.` };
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
      found, suggested };
  }

  function readList(body) {
    if (!isObject(body) || !Array.isArray(body.documents)) return null;
    return { rows: body.documents.map(readRow).filter(Boolean), workspace: text(body.workspace) };
  }

  function reasonText(reason) {
    if (Object.hasOwn(REASONS, reason)) return REASONS[reason];
    if (UNCHECKED.has(reason)) return UNCHECKED_TEXT;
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

  function chooserMarkup(ui) {
    if (ui.entries.length) return '';
    return '<section class="card bulk-choose" aria-labelledby="bulkChooseTitle"><div class="section-heading"><h2 id="bulkChooseTitle">Choose the files</h2></div>'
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

  // The documents waiting for a person's date: one compact list, one button
  function pendingMarkup(ui) {
    if (ui.pendingError) return `<section class="card bulk-pending"><p class="empty-state">${escapeHtml(ui.pendingError)}</p></section>`;
    const rows = ui.pending.filter(row => row.state === WAITING);
    if (!rows.length) return '';
    const can = ui.canReview;
    const items = rows.map(row => {
      const typed = ui.typed.get(row.id) || { date: '', leave: false };
      const result = ui.results.get(row.id);
      const chips = [...row.found.map(item => ({ date: item.date, words: `${dayText(item.date)}: “${item.quote}”` })),
        ...(row.suggested ? [{ date: row.suggested.date, words: `${dayText(row.suggested.date)}, read by the system: “${text(row.suggested.quote)}”` }] : [])];
      return `<li class="bulk-pending-row" data-pending="${escapeHtml(row.id)}"><div><a href="#doc/${escapeHtml(encodeURIComponent(row.id))}">${escapeHtml(row.title)}</a>`
        + `<small>${escapeHtml(reasonText(row.reason))}</small>`
        + (chips.length ? `<div class="bulk-chips">${chips.map(chip => (can
          ? `<button type="button" class="chip" data-bulk="pick" data-id="${escapeHtml(row.id)}" data-date="${escapeHtml(chip.date)}">${escapeHtml(chip.words)}</button>`
          : `<span class="chip">${escapeHtml(chip.words)}</span>`)).join('')}</div>` : '')
        + (result ? `<small class="bulk-result" data-outcome="${escapeHtml(result.outcome)}">${escapeHtml(result.text)}</small>` : '')
        + '</div>'
        + (can ? `<div class="bulk-confirm"><label><span>Date of service</span><input type="date" data-bulk-date="${escapeHtml(row.id)}" value="${escapeHtml(typed.date)}"${typed.leave ? ' disabled' : ''}></label>`
          + `<label class="bulk-check"><input type="checkbox" data-bulk-leave="${escapeHtml(row.id)}"${typed.leave ? ' checked' : ''}> Leave out</label></div>` : '')
        + '</li>';
    }).join('');
    return `<section class="card bulk-pending" aria-labelledby="bulkPendingTitle"><div class="section-heading"><h2 id="bulkPendingTitle">Dates to confirm</h2><span class="small-badge">${rows.length}</span>`
      + '<p>The date of service of these documents could not be read for certain. Enter each date (or choose one the note gives), or leave the file out; coding starts once a date is confirmed.</p></div>'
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

  // The confirm's items: a date for each document given one (a real day), Leave out for each so chosen
  function confirmItems(rows, typed) {
    const items = [];
    for (const row of rows) {
      if (row.state !== WAITING) continue;
      const chosen = typed.get(row.id);
      if (!chosen) continue;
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
      practice: '', otherPractice: false };
  }

  function createBulk({ registry, location: address, random, setTimer, clearTimer, Form } = {}) {
    const state = { registry: isRegistry(registry) ? registry : null, ui: freshUi(), slot: null, timer: null,
      serial: 0, registered: false };
    const ui = () => state.ui;
    const shown = () => Boolean(state.slot) && state.slot.isConnected !== false && address?.hash === VIEW_HASH;
    const session = () => {
      try { return state.registry.session(); } catch { return null; }
    };

    function draw() {
      if (!shown()) return;
      state.slot.innerHTML = viewMarkup(ui());
    }

    function stopPolling() {
      if (state.timer !== null && typeof clearTimer === 'function') clearTimer(state.timer);
      state.timer = null;
    }

    // While the batch's rows still move (a date read, a coding review), read them again every POLL_MS, view shown
    function schedule() {
      stopPolling();
      const m = ui();
      const moving = m.busy || m.rows.some(row => MOVING.has(row.state))
        || (m.batch && m.entries.some(entry => entry.status === 'uploaded' && !m.rows.some(row => row.id === entry.id)));
      if (!moving || !shown() || typeof setTimer !== 'function') return;
      state.timer = setTimer(() => { state.timer = null; refresh(); }, POLL_MS);
    }

    async function readBatch() {
      const m = ui();
      if (!m.batch) return;
      const answer = await state.registry.api(`${LIST_URL}?batch=${encodeURIComponent(m.batch)}`);
      const list = answer.status === 200 ? readList(answer.body) : null;
      if (list && ui() === m) m.rows = list.rows;
    }

    async function readPending() {
      const m = ui();
      const answer = await state.registry.api(LIST_URL);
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

    async function refresh() {
      const serial = state.serial;
      await Promise.all([readBatch(), readPending()]);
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
      draw();
      return refresh();
    }

    function chooseFiles(list) {
      const m = ui();
      const picked = pickFiles(list, m.insurance, random);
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
      if (!m.batch) m.batch = newKey(random);
      if (!m.perFile) for (const entry of m.entries) if (entry.status === 'waiting') entry.insurance = m.insurance;
      m.error = '';
      m.stopped = '';
      m.started = true;
      m.busy = true;
      m.stopAsked = false;
      draw();
      for (const entry of m.entries) {
        if (entry.status !== 'waiting') continue;
        if (m.stopAsked) {
          entry.status = 'not_uploaded';
          entry.why = STOPPED_TEXT;
          continue;
        }
        entry.status = 'uploading';
        draw();
        const answer = await state.registry.api(UPLOAD_URL, { method: 'POST', form: uploadForm(entry, m.batch, Form) });
        if (ui() !== m) return;
        const result = outcome(answer);
        if (result.kind === 'uploaded') {
          entry.status = 'uploaded';
          entry.id = result.id;
          entry.why = '';
        } else if (result.kind === 'refused') {
          entry.status = 'refused';
          entry.why = result.text;
        } else {
          // every file from this one on is not uploaded, and says why: the batch stops here
          for (const rest of m.entries) {
            if (rest.status === 'uploading' || rest.status === 'waiting') {
              rest.status = 'not_uploaded';
              rest.why = result.text;
            }
          }
          m.stopped = result.text;
          break;
        }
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
      else if (action === 'clear' && !m.busy) {
        const kept = { pending: m.pending, pendingLoaded: m.pendingLoaded, typed: m.typed, practice: m.practice, canReview: m.canReview };
        state.ui = Object.assign(freshUi(), kept);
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
      escapeHtml, dayText, sizeText, newKey, pickFiles, uploadForm, outcome, summaryText, readRow, readList, reasonText,
      dateMarkup, entryMarkup, batchMarkup, chooserMarkup, settingsMarkup, pendingMarkup, viewMarkup, confirmItems,
      readResults, confirmedText, billingText, createBulk, isRegistry, freshUi, VIEW, VIEW_TITLE, UPLOAD_URL, LIST_URL, DATES_URL, MAX_FILES,
      MAX_BYTES, POLL_MS, REASONS, UNCHECKED_TEXT, NOT_READ_TEXT, PDF_ONLY, TOO_LARGE, TOO_MANY, EMPTY, OFFLINE_TEXT,
      SESSION_TEXT, OUTDATED_TEXT, STOPPED_TEXT, READ_ONLY, CONFIRM_NONE, NOT_ATTESTED, NONE_CHOSEN,
    };
  }

  if (typeof window !== 'undefined' && typeof document !== 'undefined') {
    createBulk({ registry: window.CPTStudio, location: window.location,
      random: count => window.crypto.getRandomValues(new Uint8Array(count)),
      setTimer: (fn, ms) => window.setTimeout(fn, ms), clearTimer: id => window.clearTimeout(id) }).start(document);
  }
}
