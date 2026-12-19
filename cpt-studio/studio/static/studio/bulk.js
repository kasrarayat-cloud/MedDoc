'use strict';
// CPT Studio, the bulk upload (studio/bulk.py; the owner's request of 2026-12-02): a practice's owner or reviewer uploads
// many PDFs at once. Each file is an ordinary upload (POST /api/encounters, with the batch's id and no date of service),
// one at a time, through every rule of the one-file upload; the page stops at the first refusal that stops every file
// after it - uploads paused by billing, the batch's limit, the session's end, a role that no longer uploads, a closed
// practice, another person's batch, a new build of the page - and each file's row says why it was not uploaded. The
// owner's D636: a batch takes at most the files the server says (GET /api/bulk's limit: settings.BULK_FILES_PER_BATCH,
// 20 now) - choosing more takes none, said before anything is sent - and a person runs one batch at a time until it
// finishes: while a batch of theirs is still read or coded (GET /api/bulk's running), choosing and uploading are out of
// use, one fixed sentence in the status place saying why, and in use again once it has finished. Each
// uploaded file's date of service is read from the note before it is coded, by readings that must agree (studio.dates:
// the owner's D566). The lead's D630: this page uploads, shows each file's progress in a list whose places never change
// size, and offers Stop - the batch's, a file's - and nothing else; a date the readings could not settle is given on its
// document's own page, in a "Needs your date" card this file draws there (one document at a time: the readings' dates
// to pick, a date box, Code it, Don't code it, Read again; POST /api/bulk/dates), and this page says how many wait, with
// the way to the documents list showing just those. Nothing but the person's own act changes the page (the lead's D626
// (A)): the view is drawn when it opens and after the person's acts; a read draws nothing - it writes words in places
// whose size never changes, and says in its own line of the status place what changed - and nothing scrolls the page,
// so nothing moves under the pointer or the keys. A read is applied only when it is the newest one asked: an answer that
// comes back after a later one was asked is dropped whole. It draws the view #bulk ("Upload many") through the page's
// registry, window.CPTStudio, and asks the server only through the registry's api (the build's header, the CSRF header,
// this origin, the page's own handling of a session that ended); its own refreshes are marked as polls, never the
// person's activity. A batch is bound to the practice it was started in (each file names it) and sends at most one file
// a second (nginx's upload zone). What the server sends is shown escaped, as sent. One thing is kept in the browser, in
// this tab's session storage only, so a batch survives a sign-in or a reload: one batch a person, under that person's
// own key - the batch's id, its practice, its person, and each file's attempt key, state, insurance and document under a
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
  // (the files one batch takes are the server's - GET /api/bulk's limit, the one setting: nothing here copies it)
  const KEPT_FILES = 1000;  // a kept batch's record, read back defensively: never more files than this
  const MAX_BYTES = 15 * 1024 * 1024;  // the one-file upload's own limit, which the server holds each file to
  const POLL_MS = 5000;
  // D621's fifth principle: an act's request is waited for this long, a file's upload longer (15 MB on a slow line); one
  // not answered by then is said as not known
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
  const WAITING = 'needs_date';
  // where a settled date came from: two readings agreeing, a third siding with one of them, or a person
  const SOURCES = { agreed: 'two readings agreed', referee: 'a third reading chose it', person: 'entered by a person' };
  // the readings, as the card names them: the note's text (a), the pages as printed (b), the third (c), both (ab)
  const READS = { a: 'The note\'s text', b: 'The pages as printed', c: 'A third reading', ab: 'Both readings' };
  // the documents list's filter of the files that wait for a person's date: app.js opens it at that status from a
  // button.state-tile[data-tile] (its Overview's tiles' own way in)
  const NEED_TILE = 'needs_date';

  const INTRO = 'Each file is uploaded on its own, and its date of service is read from the note before it is coded. A '
    + 'date the readings cannot settle is given on the document\'s own page.';
  // the files a batch takes, as the server says them (the owner's D636), in the view's first words
  const introText = limit => (Number.isInteger(limit) ? `Choose up to ${limit} PDF files. ${INTRO}` : `Choose PDF files. ${INTRO}`);
  const READ_ONLY = 'Your role in this practice cannot upload documents.';
  const ATTEST = 'I confirm these documents are synthetic and contain no real patient information.';
  // release 4.6 (R46-F): a batch takes PDF files only; any other file - a Word or text file, a photo or scan - is
  // uploaded on its own
  const PDF_ONLY = 'Not a PDF: upload it on its own, with its date of service.';
  const TOO_LARGE = 'Larger than 15 MB.';
  const EMPTY = 'The file is empty.';
  // more files chosen than a batch takes: none is taken, said before anything is sent (the owner's D636)
  const tooManyText = limit => `A batch takes at most ${limit} files: choose up to ${limit} now and upload the rest as the next batch.`;
  const LIMIT_UNKNOWN = 'How many files a batch takes could not be read yet: try again in a moment.';
  // R9-PAGE-1: why a file of such a choice was not taken
  const overText = limit => `a batch takes at most ${limit} files`;
  const LIMIT_WHY = 'how many files a batch takes is not known yet';
  const notTakenText = left => `${left} file${left === 1 ? ' was' : 's were'} not taken: each is listed with why.`;
  // one batch at a time a person until it finishes (the owner's D636): the one fixed sentence, in the status place's
  // line of its own, while the person's batch is still read or coded - choosing and uploading out of use meanwhile
  const RUNNING_TEXT = 'The next batch can be uploaded once yours is read and coded.';  // R10-PAGE-4: as short as the others
  // the page's own batch, or the one it keeps, a file of it uploaded, waiting for another batch of the person's (R11-PAGE-3)
  const OWN_WAIT_TEXT = 'This batch goes on once your other batch is read and coded.';
  // (R12-PAGE-3: while some of it can go on)
  const waitText = m => ([...m.entries, ...(m.restored?.files.values() || [])].some(item => item.status === 'uploaded')
    && (m.busy || m.restored || ['retry', 'again'].some(action => batchUse({ ...m, running: null }, action))) ? OWN_WAIT_TEXT : RUNNING_TEXT);
  const NOT_ATTESTED = 'Confirm that the documents are synthetic first.';
  const NONE_CHOSEN = 'Choose the PDF files to upload first.';
  const ALREADY_TEXT = 'Already uploaded in this batch.';
  const UNKNOWN_TEXT = 'The server did not answer in a way this page can read.';
  const STOPPING_TEXT = 'Stopping after this file…';
  // why a file was not uploaded, in its row - a few words of the page's own for an answer that stops the batch, whose
  // place never changes size (the lead's D629 (10), (11): REFUTE-8's R8-PAGE-3 - each file's state was cut to one line
  // of some ten characters, its reason in a tooltip); the server's own sentence for a file refused alone
  const STOP_WHY = {
    offline: 'the server could not be reached', session: 'your session ended', outdated: 'CPT Studio was updated: reload the page',
    late: 'no answer within 3 minutes, so it is not known', funds: 'uploads are paused until funds are added',
    bill_overdue: 'uploads are paused until an overdue bill is paid', billing: 'uploads are paused for this practice',
    batch_full: 'the batch is full: upload these as the next batch', batch_person: 'the batch was started by another person',
    batch_running: 'another batch of yours is still being read and coded',
    closed: 'this practice is closed', batch_stopped: 'this batch was stopped', role: 'your role no longer uploads here',
    limit: 'the server is taking many uploads: try again in a few minutes', server: 'the server did not take it',
    stopped: 'you stopped the upload before it',
    // R9-PAGE-7: never sent after a file with no answer
    unsent: 'not sent: an earlier file had no answer in time',
  };
  const EARLIER_WHY = 'already among this practice\'s documents';
  // what a read found that the page does not show: one short sentence at a time, in its own line of the status place
  // (D629 (10): REFUTE-8's R8-PAGE-2 - a read's news hid the act's outcome in a place of a fixed height)
  const LIST_OFFLINE = 'The server could not be reached. It is read again soon.';
  const LIST_FAILED = 'Your batches could not be read now. They are read again soon.';
  const NEWS_OUTDATED = 'CPT Studio was updated: reload the page.';
  const OTHER_PRACTICE = 'You are signed in to another practice now: reload the page.';
  const OTHER_PRACTICE_BUSY = 'Signed in to another practice: reload once this batch is sent.';
  const OTHER_KEPT = 'An upload you started in another practice stopped before every file was sent. It is offered again when that practice is yours.';
  const FORGET_TEXT = 'Start a new batch instead';
  const SHOW_TEXT = 'Show the new list';
  const AGAIN_TEXT = 'Upload these again anyway';
  // the batch's own Stop: every file of it still being read, coded, or waiting for a paused reading to resume
  // (REFUTE-4's R4-QUEUE-2 and R4-MONEY-1: a file past its reading, or held, could not be stopped from the batch)
  const STOP_READS_TEXT = 'Stop this batch';
  const NOT_MATCHED_TEXT = 'None of these files is one of the batch that stopped (by its name, size and last change). They go on in that batch: a file it already holds is not uploaded again.';
  // why a document waits for a person (date_read.reason), in its card: a few plain sentences, never the reason's own
  // word, and none of them says anything of a date it offers but what the readings said
  const REASONS = {
    unsure: 'A third reading could not settle the date of service. Check it.',
    no_date: 'No reading found the date of service in this note. Enter it, or choose not to code the file.',
    old: 'The readings found no date in the two years before the upload. Check it.',
    stopped: 'Reading the date was stopped.',
    // (its date chosen first: the box starts empty - R16-CARD-4)
    billing: 'The date was read, but coding could not start for billing. Choose its date, then Code it once billing allows it.',
    not_started: 'The date was read, but coding could not start. Choose its date, then Code it to start coding.',
    // a held date is read again by itself once reading resumes, and coding then starts with no one's word if the
    // readings settle it: said so (REFUTE-4's R4-MONEY-1) - in its turn (R12-PAGE-4)
    hold: 'This date is read again by itself in its turn once reading dates resumes, and coding starts if the readings settle it; you can give it now, or choose not to code the file.',
    // a closed practice's: nothing reads it again there (REFUTE-8's R8-READS-4)
    closed: 'This practice is closed, so no coding can be started. Its documents can still be read.',
    unknown: 'A reading of this date was sent, but whether it was answered is not known.',
  };
  const NOT_READ_TEXT = 'The date could not be read automatically this time.';
  const AGAIN_NOTE = 'It can be read again.';
  // D643: a read that is not the person's act, in the card's own place (two lines at 320 px)
  const CARD_CHANGED = 'It has changed since this card was drawn: reload to see it.';
  const CARD_OFFLINE = 'Whether it has changed could not be checked just now.';
  // a reading whose outcome is unknown is not sent again before an operator's check; the others are read again around it
  // (REFUTE-4's DATE4-2)
  const CHECK_NOTE = 'A reading whose outcome is not known is not sent again before an operator has checked it.';
  const CARD_TITLE = 'Needs your date';
  const CARD_DATE_TEXT = 'Enter the whole date of service (month, day and full year), or choose a reading\'s date, first.';
  // ... where no reading's date is offered (R16-PAGEMERGE-1)
  const CARD_DATE_ONLY = 'Enter the whole date of service (month, day and full year) first.';
  const CARD_DATE_OWN = 'Enter the whole date of service (month, day and full year), or choose your date, first.';
  const EMPTY_WORDS = [CARD_DATE_TEXT, CARD_DATE_ONLY, CARD_DATE_OWN];
  // the person's typed date on a card drawn anew, on its own line, saying what it is - exactly as they typed it (D813 (2)):
  // after the file changed (a press refused as changed or as it waited no more, the readings ended), or after a route
  // while its act went
  const ownText = (typed, why) => `You typed ${typed} before ${why === 'drawn' ? 'this card was drawn again' : 'this file changed'}.`;
  // a date later than today where the person is, refused on the page too (D813 (5)): the server's own sentence
  const FUTURE_TEXT = 'A date of service cannot be later than today.';
  // never silent: Code it names the date it sends, a chip's change is said (D809 (1))
  const codeText = day => (day ? `Code it for ${day}` : 'Code it');
  // a press of Code it whose words do not name the box's date - local midnight passed since they were written, a fill the
  // page did not hear - sends nothing: Code it names the date, said here (the lead's D817 (E))
  const staleText = day => `Code it now names ${day}. Check the date, then press Code it again.`;
  // ... and one whose words are not the page's own last-written words - something rewrote them, usually a page
  // translation that ignores translate="no" - sends nothing either: said so, the way on named (the lead's D820 (3))
  const LOST_TEXT = 'Nothing was sent: something changed Code it\'s words - usually page translation - so the date could not be confirmed. Turn translation off for this site, then press Code it again.';
  // the left-out document's own page, in the card's place: Bring it back (the lead's D820 Q2)
  const BACK_TITLE = 'Left out';
  const BACK_TEXT = 'Bring it back to give its date of service. Nothing is coded until a date is given.';
  // ... and, while its file stands as another live document of the practice's (a bring-back is refused 'duplicate'), that
  // document's link in its place (the lead's D836 (C), R19-PAGEMERGE-2) - in words that stand alone: the progress message
  // says the sentence, once (the lead's D840 (C), R20-PAGEMERGE-3)
  const COPY_LINK = 'Open the other document';
  const dateSetText = day => `Date set to ${day}.`;
  const dateChangedText = (from, to) => `Date changed from ${from} to ${to}.`;
  // Each act's own words (D621's sixth principle) for nothing done, the server not reached, its refusal, no answer in
  // time - never another act's (REFUTE-6's R6-PAGE-4): the page's Stop and Show, the card's three
  const ACTS = {
    stop: { none: 'Nothing was stopped.', offline: 'The server could not be reached, so nothing was stopped. Check the connection, then press Stop again.',
      failed: 'Nothing was stopped:', late: 'whether it was stopped' },
    show: { none: 'Your batches are shown as they are now.', offline: 'The server could not be reached, so the page is shown as it was. Try again in a moment.',
      failed: 'Your batches could not be read just now, so they are shown as they were:', late: 'how your batches stand now' },
    code: { sending: 'Coding it…', offline: 'The server could not be reached, so it was not coded. Check the connection, then try again.',
      failed: 'It was not coded:', late: 'whether it is coded' },
    skip: { sending: 'Leaving it out…', offline: 'The server could not be reached, so it was not left out. Check the connection, then try again.',
      failed: 'It was not left out:', late: 'whether it was left out' },
    again: { sending: 'Asking for its date to be read again…', offline: 'The server could not be reached, so it was not read again. Check the connection, then try again.',
      failed: 'It was not read again:', late: 'whether it is read again' },
    back: { sending: 'Bringing it back…', offline: 'The server could not be reached, so it was not brought back. Check the connection, then try again.',
      failed: 'It was not brought back:', late: 'whether it was brought back' },
  };
  const LATE_TEXT = 'The server did not answer within {s} seconds, so {what} is not known. It is read again: check it before you act again.';
  // ... said away from its card, where nothing reads it again (R14-PAGE-3)
  const LATE_AWAY = 'The server did not answer within {s} seconds, so {what} is not known. Open it to check it before you act again.';
  // a press refused as its document waits no more, said where the card was until the person moves on (R14-PAGE-1)
  const NO_LONGER_WAITS = 'This document no longer waits for its date of service. It is shown below as it stands now.';
  const AWAY_MS = 4200;  // the page's toast time (app.js): ends landing away within it are said together (R14-PAGE-2)
  // the going card's words for a batch drawn there that the person's Stop reaches nothing of any more (it ended, or the
  // person may stop it no longer: REFUTE-7's R7-MONEY-4), its Stop out of use (REFUTE-8's R8-READS-5); and for one it
  // does not show yet (said in the status place: D626 (A))
  const GOING_ENDED = 'Your Stop reaches nothing of this batch now.';
  const GOING_NEW = 'Another batch of yours is going: Show the new list.';
  // files dropped while an act goes are not taken: said once while it goes, and still said once it has been answered
  // (REFUTE-7's R7-PAGE-5)
  const DROP_WAIT = 'Files dropped now are not taken.';
  const DROP_AFTER = 'Files dropped meanwhile were not taken.';
  // the view's own read - the person's act of opening it: nothing in use until it has drawn the view (D626 (A))
  const OPEN_TEXT = 'Reading your batches…';
  const GONE_TEXT = 'No longer among the practice\'s documents.';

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

  // The box's date: a whole month/day/year (11/14/2026, 1-2-2026, 11142026 from a number pad) or 2026-11-14, else '' -
  // a whole date or nothing, typed by the person (D809 (2))
  function boxDay(value) {
    const raw = text(value).trim();
    const mdy = /^(\d{1,2})\s*[/.\- ]\s*(\d{1,2})\s*[/.\- ]\s*(\d{4})$/.exec(raw) || /^(\d{2})(\d{2})(\d{4})$/.exec(raw);
    const iso = mdy ? `${mdy[3]}-${mdy[1].padStart(2, '0')}-${mdy[2].padStart(2, '0')}` : /^\d{4}-\d{2}-\d{2}$/.test(raw) ? raw : '';
    return dayText(iso) ? iso : '';
  }

  // Today's date where the person is (their computer's clock at ``ms``), as YYYY-MM-DD (D813 (5))
  function localDay(ms) {
    const at = new Date(ms);
    return `${at.getFullYear()}-${String(at.getMonth() + 1).padStart(2, '0')}-${String(at.getDate()).padStart(2, '0')}`;
  }

  // A chip's date as the box writes it
  function boxText(day) {
    return dayText(day) ? `${day.slice(5, 7)}/${day.slice(8, 10)}/${day.slice(0, 4)}` : '';
  }

  // The empty-box words right for ``card`` (D809 (3))
  function emptyWords(card) {
    const kinds = [...card.querySelectorAll('[data-card="pick"]')].map(chip => chip.getAttribute('data-chosen'));
    return kinds.some(kind => kind !== 'own') ? CARD_DATE_TEXT : kinds.length ? CARD_DATE_OWN : CARD_DATE_ONLY;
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

  // The files chosen, as the batch takes them: a PDF by its name, of at most MAX_BYTES and not empty; every other is
  // refused here, with why (the server refuses them too). How many a batch takes is the chooser's rule (chooseFiles)
  function pickFiles(list, insurance = 'unknown', random = null) {
    const files = [];
    const refused = [];
    for (const file of Array.from(list || [])) {
      const name = text(file?.name) || 'file';
      if (!/\.pdf$/i.test(name)) refused.push({ name, why: PDF_ONLY });
      else if (!Number.isInteger(file.size) || file.size < 1) refused.push({ name, why: EMPTY });
      else if (file.size > MAX_BYTES) refused.push({ name, why: TOO_LARGE });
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
      || !Array.isArray(value.files) || value.files.length > KEPT_FILES) return null;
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

  // What one file's answer means for the batch: uploaded; refused, this file alone (a file the practice already holds
  // names its document, MONEY-1); or stopped - every file after it is not tried. ``why``: the words its row says, a few
  // of the page's own for a stop, the server's sentence for a file refused alone (D629 (10), (11))
  function outcome(answer) {
    const status = isObject(answer) && Number.isInteger(answer.status) ? answer.status : 0;
    const body = isObject(answer) && isObject(answer.body) ? answer.body : {};
    const stop = (reason, why = STOP_WHY[reason]) => ({ kind: 'stop', reason, why });
    if (status === 201 && typeof body.id === 'string' && UUID.test(body.id)) return { kind: 'uploaded', id: body.id };
    // a file the batch already holds (the same bytes, sent again after a sign-in): its document, nothing made again
    if (status === 200 && body.already_uploaded === true && typeof body.id === 'string' && UUID.test(body.id)) {
      return { kind: 'uploaded', id: body.id, already: true };
    }
    if (status === 0) return stop('offline');
    if (status === -1) return stop('late');  // no answer in time (the fifth)
    if (status === 401) return stop('session');
    if (status === 409 && body.error_code === 'client_outdated') return stop('outdated');
    const details = isObject(body.details) ? body.details : {};
    if (status === 409 && typeof details.billing === 'string') {
      return stop('billing', STOP_WHY[['funds', 'bill_overdue'].includes(details.billing) ? details.billing : 'billing']);
    }
    // the batch full, another person's batch (REFUTE-2's P-PERSON), the practice closed (L1), the batch stopped, another
    // batch of the person's still read or coded (the owner's D636): every file after it too
    if ((status === 409 || status === 400) && ['batch_full', 'batch_person', 'closed', 'batch_stopped', 'batch_running'].includes(details.bulk)) {
      return stop(details.bulk);
    }
    // a 429 is nginx's upload zone (the batch's own limits answer 409)
    if (status === 429) return stop('limit');
    if (status === 403 && body.error === 'password_change_required') return stop('session');
    // the member's role no longer uploads: every file after this one would be refused the same way
    if (status === 403) return stop('role');
    if (status === 409 && details.bulk === 'uploaded_earlier') {
      const earlier = typeof details.document === 'string' && UUID.test(details.document) ? details.document : '';
      return { kind: 'refused', earlier: earlier || true, why: EARLIER_WHY };
    }
    if ([400, 404, 409, 413].includes(status)) return { kind: 'refused', why: text(body.error) || UNKNOWN_TEXT };
    return stop('server');
  }

  // Uploading out of use: another batch of the person's runs - never the page's own, nor the one it keeps (R10S-2, R10-PAGE-6)
  const gated = ui => Boolean(ui.running) && ui.running.batch !== (ui.restored?.batch || ui.batch || '');

  // A file's name as the server titles its document: without its last extension, 160 characters at most (api.py)
  const stem = name => text(name).replace(/\.[^.]*$/, '').slice(0, 160);

  // what of a waiting document its card is drawn from (D643)
  const cardShape = doc => JSON.stringify([doc?.state, doc?.permissions?.can_review, doc?.date_read]);  // the server's seen too

  // Whether a Stop's answer took it: a result at least, not every one refused for access or another person's batch
  // (REFUTE-8's R8-READS-3: a Stop refused for access was taken as stopped)
  function stopTaken(answer) {
    const results = answer?.status === 200 && Array.isArray(answer.body?.results) ? answer.body.results.filter(isObject) : [];
    return results.length > 0 && !results.every(item => item.outcome === 'refused' && ['batch_access', 'batch_person'].includes(item.reason));
  }

  function counts(entries) {
    const out = { waiting: 0, uploading: 0, uploaded: 0, refused: 0, not_uploaded: 0 };
    for (const entry of entries) out[entry.status] = (out[entry.status] || 0) + 1;
    return out;
  }

  // The batch in one short sentence, in the status place (whose place an upload's words never grow: D629 (10), (11)):
  // how far the upload is, then how many were uploaded - each file's row says why one was not
  function summaryText(entries, busy) {
    const n = counts(entries);
    const total = entries.length;
    if (busy) return `Uploading ${n.uploaded + n.refused + n.not_uploaded + 1} of ${total}…`;
    const files = `file${total === 1 ? '' : 's'}`;
    return n.uploaded === total ? `${total} ${files} uploaded.` : `${n.uploaded} of ${total} ${files} uploaded.`;
  }

  // A row of GET /api/bulk, read defensively: null when it is not one this page can show
  function readRow(row) {
    if (!isObject(row) || typeof row.id !== 'string' || !UUID.test(row.id) || typeof row.state !== 'string') return null;
    const date = isObject(row.date) ? row.date : {};
    return { id: row.id, state: row.state, label: text(row.state_label) || row.state, title: text(row.title),
      service_date: dayText(row.service_date) ? row.service_date : null,
      corrected: dayText(row.service_date_corrected) ? row.service_date_corrected : null,
      source: Object.hasOwn(SOURCES, date.source) ? date.source : null, reason: text(date.reason) };
  }

  // An answer of GET /api/bulk: a batch's rows; the practice's; how many of its documents wait for a person's date (each
  // on its own page: the lead's D630); the person's batch going (one at most: the owner's D636), and the batch of theirs
  // still read or coded in any practice (running: the page takes no files meanwhile); the files a batch takes (limit)
  function readList(body) {
    if (!isObject(body) || !Array.isArray(body.documents)) return null;
    const count = value => (Number.isInteger(value) && value > 0 ? value : 0);
    const batchOf = item => ({ batch: item.batch, since: text(item.since), reading: count(item.reading),
      coding: count(item.coding), held: count(item.held), total: count(item.total),
      workspace: UUID.test(text(item.workspace)) ? item.workspace : '', practice: text(item.practice) });
    const going = Array.isArray(body.going) ? body.going.filter(item => isObject(item) && UUID.test(text(item.batch)))
      .map(batchOf).filter(item => item.reading + item.coding + item.held > 0).slice(0, 1) : [];
    const running = isObject(body.running) && UUID.test(text(body.running.batch)) ? batchOf(body.running) : null;
    const limit = Number.isInteger(body.limit) && body.limit > 0 && body.limit <= KEPT_FILES ? body.limit : null;
    return { rows: body.documents.map(readRow).filter(Boolean), workspace: text(body.workspace),
      needs: Number.isInteger(body.needs_date) && body.needs_date >= 0 ? body.needs_date : null, going, running, limit };
  }

  function reasonText(reason) {
    if (Object.hasOwn(REASONS, reason)) return REASONS[reason];
    return reason ? NOT_READ_TEXT : '';
  }

  // How many files wait for a person's date, as the way to the list of just those says it
  function needText(count) {
    if (!Number.isInteger(count)) return 'Files that need your date';
    return count ? `${count} file${count === 1 ? ' needs' : 's need'} your date` : 'No file needs your date';
  }

  function insuranceSelect(name, chosen, label, disabled = false, shown = '') {
    return `<label class="bulk-insurance">${shown ? `<span>${escapeHtml(shown)}</span>` : ''}<span class="bulk-sr">${escapeHtml(label)}</span> <select name="${escapeHtml(name)}"${disabled ? ' disabled' : ''}>`
      + INSURANCE.map(([value, words]) => `<option value="${value}"${value === chosen ? ' selected' : ''}>${escapeHtml(words)}</option>`).join('')
      + '</select></label>';
  }

  const ENTRY_WORDS = { waiting: 'Waiting', uploading: 'Uploading…', uploaded: 'Uploaded', refused: 'Not uploaded',
    not_uploaded: 'Not uploaded' };
  // R9-PAGE-6: a file the person stopped is said stopped, never as if it waited for the date that codes it
  const WAITING_WORDS = { stopped: 'Stopped: open it to read it again or give its date', closed: 'Not coded: this practice is closed',
    // R10-CARD-5 (R4-MONEY-1); in its turn (R12-PAGE-4), short (R12-PAGE-1)
    hold: 'Held: read again in its turn once reading resumes, coded if settled' };

  // A file's state in a few words, shown whole in a place whose size never changes (D626 (A), D629 (10), (11)): its
  // document's state and date - one whose date waits for a person is given it on its own page - or why it was not
  // uploaded. Never the note's words: they are on the document's page
  function entryWords(entry, rowsById) {
    const row = entry.id ? rowsById.get(entry.id) : null;
    if (row) {
      if (row.state === WAITING) return WAITING_WORDS[row.reason] || `${row.label}: open it to give its date`;
      if (row.corrected) return `${row.label}: ${dayText(row.corrected)}, corrected on the document`;
      if (row.service_date) return `${row.label}: ${dayText(row.service_date)}${row.source ? `, ${SOURCES[row.source]}` : ''}`;
      return row.label;
    }
    if (entry.gone) return GONE_TEXT;
    const label = ENTRY_WORDS[entry.status] || '';
    return entry.why ? `${label}: ${entry.why}` : label;
  }

  const docHref = id => (UUID.test(text(id)) ? `#doc/${encodeURIComponent(id)}` : '');

  // A file's row of the batch's list: its name a link once its document is known (the one this upload made, or the one
  // the practice already holds), its insurance, its Stop - drawn with the row, in use only while a Stop reaches the file
  // - and its state, in a place of its own whose size never changes; a read writes only the state's words, the link's
  // address and the Stop's use (D626 (A))
  function entryMarkup(entry, index, ui, rowsById) {
    const target = docHref(entry.id || (typeof entry.earlier === 'string' ? entry.earlier : ''));
    const insurance = ui.perFile && entry.status === 'waiting' && !ui.busy
      ? insuranceSelect(`insurance-${index}`, entry.insurance, ` of ${entry.name}`, false, 'Insurance')
      : escapeHtml(`Insurance: ${(INSURANCE.find(([value]) => value === entry.insurance) || INSURANCE[3])[1]}`);
    return `<li data-entry="${index}" data-status="${escapeHtml(entry.status)}"><span class="bulk-file"><a data-link="${index}"${target ? ` href="${escapeHtml(target)}"` : ''}>${escapeHtml(entry.name)}</a><small>${escapeHtml(sizeText(entry.size))}</small></span>`
      + `<button type="button" class="button secondary" data-bulk="stopfile" data-index="${index}" aria-label="${escapeHtml(`Stop ${entry.name}`)}"${fileStops(ui, entry) ? '' : ' disabled'}>Stop</button>`
      + `<span class="bulk-file-insurance">${insurance}</span><span class="bulk-state" data-words="${index}">${escapeHtml(entryWords(entry, rowsById))}</span></li>`;
  }

  // Whether a file's Stop reaches it, by its row's state as last read: its date being read, its coding queued or
  // running, or held for a paused reading (the server's own rule decides; REFUTE-4's R4-MONEY-1)
  function fileStops(ui, entry) {
    if (ui.busy || !ui.canReview || !entry.id || entry.gone) return false;
    const row = ui.rows.find(item => item.id === entry.id);
    return Boolean(row) && (MOVING.has(row.state) || (row.state === WAITING && row.reason === 'hold'));
  }

  // The batch's card: every button drawn with it, in use only while it can act, then each file's row; a read and an
  // upload's end draw nothing in it (D626 (A); REFUTE-7's R7-PAGE-3)
  function batchListMarkup(ui) {
    if (!ui.entries.length) return '';
    const rowsById = new Map(ui.rows.map(row => [row.id, row]));
    return `<ul class="bulk-files" aria-label="This batch's files">${ui.entries.map((entry, index) => entryMarkup(entry, index, ui, rowsById)).join('')}</ul>`;
  }

  // Whether this page's own card offers the Stop of the batch it holds (a batch it started, or a kept one it goes on
  // with): its Stop is there, and the going card leaves it to it
  const cardStops = ui => ui.canReview && ui.entries.length > 0 && UUID.test(ui.batch);

  // When each button is in use: nothing offered to try again where every file would be refused the same way - a batch
  // stopped, a closed practice, another person's batch (REFUTE-7's R7-READS-6, R7-MONEY-3)
  const BATCH_BUTTONS = [['stop', 'Stop after this file'], ['stopreads', STOP_READS_TEXT],
    ['retry', 'Try the files not uploaded again'], ['again', AGAIN_TEXT], ['clear', 'Choose other files']];
  function batchUse(ui, action) {
    const ended = ui.stopReason === 'batch_stopped' || ui.batchStopped === true;
    if (action === 'stop') return ui.busy && !ui.stopAsked;
    if (ui.busy) return false;
    if (action === 'stopreads') return cardStops(ui);
    // uploading files: out of use while the person's batch is still read or coded (the owner's D636), and never where
    // every file would be refused the same way (a full batch's rest is the next batch's, chosen once this one finishes)
    if (action === 'retry') return !gated(ui) && ui.entries.some(entry => entry.status === 'not_uploaded') && !ended && !['closed', 'batch_person', 'batch_full'].includes(ui.stopReason);
    if (action === 'again') return !gated(ui) && ui.entries.some(entry => entry.status === 'refused' && entry.earlier) && !ended;
    return true;
  }

  function actionsMarkup(ui) {
    if (!ui.entries.length) return '';
    return `<div class="bulk-actions" id="bulkActions">${BATCH_BUTTONS.map(([action, words]) => `<button type="button" class="button ${action === 'retry' ? 'primary' : 'secondary'}" data-bulk="${action}"${batchUse(ui, action) ? '' : ' disabled'}>${escapeHtml(words)}</button>`).join('')}</div>`;
  }

  function batchMarkup(ui) {
    if (!ui.canReview || !ui.entries.length) return '';
    return '<section class="card bulk-batch" aria-labelledby="bulkBatchTitle"><div class="section-heading"><h2 id="bulkBatchTitle" tabindex="-1">This batch</h2></div>'
      + `${actionsMarkup(ui)}${batchListMarkup(ui)}</section>`;
  }

  // The person's own batch the server says still runs - in a practice where they may stop it - unless this page's card
  // offers it: one at most (the owner's D636), with its Stop, from the server, never from this tab's record alone
  // (D612's fourth principle; REFUTE-5's R5-MONEY-1, REFUTE-6's R6-MONEY-2). Drawn by the person's acts alone: a read
  // writes its counts in their place, and says a batch the card does not show in the status place (D626 (A))
  function goingShown(ui) {
    return ui.going.filter(item => !(cardStops(ui) && item.batch === ui.batch)).slice(0, 1);
  }

  // Each Stop named beginning with the words it shows (WCAG 2.5.3, D629 (13): REFUTE-8's R8-PAGE-4 - "Stop this batch" was
  // named "Stop the batch of ...", so a spoken "Stop this batch" stopped the page's own batch), then its batch
  function goingMarkup(ui) {
    const [item] = goingShown(ui);  // one batch at a time a person (the owner's D636): the card holds one
    if (!item) return '';
    return '<section class="card bulk-going" aria-labelledby="bulkGoingTitle"><div class="section-heading"><h2 id="bulkGoingTitle" tabindex="-1">Your batch still going</h2></div><ul class="bulk-going-list">'
      + `<li data-going="${escapeHtml(item.batch)}"><span>${escapeHtml(`Your batch${goingName(item, ui.practice)}`)}</span>`
      + `<span class="bulk-going-now" data-going-words="${escapeHtml(item.batch)}">${escapeHtml(goingCounts(item))}</span>`
      + `<button type="button" class="button secondary" data-bulk="stopbatch" data-batch="${escapeHtml(item.batch)}" aria-label="${escapeHtml(`${STOP_READS_TEXT}${goingName(item, ui.practice)}`)}">${escapeHtml(STOP_READS_TEXT)}</button></li>`
      + '</ul></section>';
  }

  // A going batch named (D626 (C); REFUTE-7's R7-MONEY-2, R7-PAGE-9): its start - the day and the time to the minute,
  // as this computer shows them - its practice when it is not this page's, and how many files it holds; never a file's
  // title (REFUTE-8's R8-MONEY-1). The words after "batch"
  function goingName(item, practice) {
    const at = new Date(item.since);
    const time = number => String(number).padStart(2, '0');
    const when = Number.isNaN(at.getTime()) ? '' : ` of ${MONTHS[at.getMonth()]} ${at.getDate()}, ${at.getFullYear()} at ${time(at.getHours())}:${time(at.getMinutes())}`;
    const where = item.practice && item.workspace && item.workspace !== practice ? ` in ${item.practice}` : '';
    const total = item.total || item.reading + item.coding + item.held;
    return `${when}${where} (${total} file${total === 1 ? '' : 's'})`;
  }

  // what a going batch's files do now, in a few words
  function goingCounts(item) {
    const parts = [[item.reading, 'being read'], [item.coding, 'being coded'], [item.held, 'held for a paused reading']]
      .filter(([count]) => count > 0).map(([count, words]) => `${count} ${words}`);
    return parts.length ? `${parts.join(', ')}.` : GOING_ENDED;
  }

  // A batch this tab kept (a sign-in or a reload came between): how far it got, and how to go on with it
  function restoredText(record) {
    const all = [...record.files.values()];
    const uploaded = all.filter(item => item.status === 'uploaded').length;
    return `An upload of ${all.length} file${all.length === 1 ? '' : 's'} stopped before every file was sent: ${uploaded} `
      + `${uploaded === 1 ? 'was' : 'were'} uploaded. Choose the same files again to go on with it once no other batch of yours is being read or coded: the files already uploaded are not sent again.`;
  }

  function chooserMarkup(ui) {
    if (ui.entries.length) return '';
    return '<section class="card bulk-choose" aria-labelledby="bulkChooseTitle"><div class="section-heading"><h2 id="bulkChooseTitle" tabindex="-1">Choose the files</h2></div>'
      + (ui.restored ? `<div class="bulk-restored" role="status"><p>${escapeHtml(restoredText(ui.restored))}</p>`
        + `<button type="button" class="button secondary" data-bulk="forget">${escapeHtml(FORGET_TEXT)}</button></div>` : '')
      + (ui.keptElsewhere ? `<p class="bulk-muted">${escapeHtml(OTHER_KEPT)}</p>` : '')
      + `<label class="drop-zone bulk-drop"><input type="file" id="bulkFiles" accept=".pdf,application/pdf" multiple${gated(ui) ? ' disabled' : ''}>`
      + `<strong>Choose PDF files</strong><span>${escapeHtml(`or drop them here · ${Number.isInteger(ui.limit) ? `up to ${ui.limit} · ` : ''}up to 15 MB each`)}</span></label>`
      + '</section>';
  }

  // The files chosen that were not taken, each named with why, in a card of their own kept - through the upload - until
  // the person chooses again (R9-PAGE-1)
  function missingMarkup(ui) {
    if (!ui.canReview || !ui.refused.length) return '';
    return `<section class="card bulk-missing" aria-labelledby="bulkMissingTitle"><div class="section-heading"><h2 id="bulkMissingTitle" tabindex="-1">Not taken (${ui.refused.length})</h2></div>`
      + `<ul>${ui.refused.map(item => `<li>${escapeHtml(item.name)}: ${escapeHtml(item.why)}</li>`).join('')}</ul></section>`;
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
      + `<div class="bulk-actions"><button type="button" class="button primary" data-bulk="upload"${gated(ui) ? ' disabled' : ''}>Upload ${n} file${n === 1 ? '' : 's'}</button>`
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

  // The view's upper part in parts, each a container of its own (#id): the person's act draws again a part whose markup
  // changed; a read draws none (D626 (A))
  function topParts(ui) {
    const can = ui.canReview;
    return [['bulkChoose', can ? chooserMarkup(ui) : ''], ['bulkMissing', missingMarkup(ui)], ['bulkSettings', can ? settingsMarkup(ui) : ''],
      ['bulkBatch', batchMarkup(ui)], ['bulkGoing', goingMarkup(ui)]];
  }

  // The upper part whole: every part in its container
  function topMarkup(ui) {
    return topParts(ui).map(([id, html]) => `<div id="${id}" class="bulk-part">${html}</div>`).join('');
  }

  // The status place, always there (D621's sixth principle), at the screen's foot: what came of the person's last act,
  // in that act's own words, shown whole in a place of its own (only an act writes it); what a read found that the page
  // does not show, one short sentence in a line of its own (D629 (10): REFUTE-8's R8-PAGE-2); how many files wait for a
  // person's date, the way to the list of just those (the lead's D630); and Show the new list. The focus goes to the
  // first when the person's act puts the control that had it out of use (the fifth)
  function statusMarkup(ui) {
    return '<div class="bulk-foot">'
      + `<button type="button" class="state-tile bulk-need" id="bulkNeed" data-tile="${NEED_TILE}">${escapeHtml(needText(ui.need))}</button>`
      + `<button type="button" class="button secondary" data-bulk="show">${escapeHtml(SHOW_TEXT)}</button><div class="bulk-dock">`
      + `<p id="bulkStatus" class="bulk-status" role="status" tabindex="0">${escapeHtml(ui.status)}</p>`
      + `<p id="bulkNews" class="bulk-news" role="status">${escapeHtml(ui.news)}</p></div></div>`;
  }

  function viewMarkup(ui) {
    if (ui.otherPractice && !ui.entries.length) return `<p class="empty-state">${escapeHtml(OTHER_PRACTICE)}</p>${statusMarkup(ui)}`;
    return `<div class="bulk-view"><div class="heading-row bulk-heading"><div><h1 id="bulkViewTitle" tabindex="-1">${escapeHtml(VIEW_TITLE)}</h1><p>${escapeHtml(ui.canReview ? introText(ui.limit) : READ_ONLY)}</p></div></div>`
      + `<div id="bulkTop">${topMarkup(ui)}</div>${statusMarkup(ui)}</div>`;
  }

  // what became of a file at the person's Stop or at a card's act, a sentence each: the server's ``stopping`` in the
  // document page's own words (REFUTE-5's R5-READS-1)
  // (left out: true since Bring it back, in every state - the lead's D836 (C), R19-PAGEMERGE-1: 'it will not be coded'
  // was said of a file a person may bring back and code)
  const RESULT_WORDS = { started: 'Confirmed: coding has started.', left_out: 'Left out: it is not coded.',
    reading: 'Its date is being read again.', stopped: 'Stopped.', brought_back: 'Brought back: it waits for its date of service.',
    stopping: 'Stopping. A step that is already running finishes; nothing after it starts.' };

  // What a Stop did, in one sentence: how many were stopped, and how many are stopping
  function confirmedText(results) {
    const all = [...results.values()];
    const stopped = all.filter(item => item.outcome === 'stopped').length;
    const stopping = all.filter(item => item.outcome === 'stopping').length;
    const parts = [];
    if (stopped) parts.push(`${stopped} stopped`);
    if (stopping) parts.push(`${stopping} stopping: a step already running finishes, nothing after it starts`);
    return parts.length ? `${parts.join('; ')}.` : '';
  }

  // What a Stop did, in its own words (D621's sixth principle): how many were stopped or are stopping; each refusal in
  // its own words; a batch's own answer - its "nothing is running" left unsaid beside files the same Stop stopped
  // (REFUTE-6's R6-READS-3)
  function outcomeText(kind, fresh, body) {
    const all = [...fresh.values()];
    const refused = all.filter(result => result.outcome === 'refused');
    const stoppedAny = all.some(result => result.outcome === 'stopped' || result.outcome === 'stopping');
    const whole = (isObject(body) && Array.isArray(body.results) ? body.results : [])
      .filter(item => isObject(item) && typeof item.id !== 'string' && UUID.test(text(item.batch)) && !(stoppedAny && item.reason === 'nothing_to_stop'))
      .map(item => text(item.error) || UNKNOWN_TEXT);
    const refusals = [...new Set(refused.map(result => result.text))].map(words => `${refused.filter(result => result.text === words).length} could not be stopped: ${words}`);
    return [confirmedText(fresh), ...refusals, ...new Set(whole)].filter(Boolean).join(' ') || ACTS[kind].none;
  }

  // Why an act came to nothing, in its own words (D621's sixth principle): no answer in time, the server not reached, its
  // refusal ({status, body}: status -1 for no answer within ACT_MS)
  function failureText(kind, answer, away = false) {
    const words = ACTS[kind];
    if (answer?.status === -1) return (away ? LATE_AWAY : LATE_TEXT).replace('{s}', String(ACT_MS / 1000)).replace('{what}', words.late);
    if (!answer || answer.status === 0) return words.offline;
    return `${words.failed} ${text(answer.body?.error) || UNKNOWN_TEXT}`;
  }

  function readResults(body) {
    const out = new Map();
    for (const item of isObject(body) && Array.isArray(body.results) ? body.results : []) {
      if (!isObject(item) || typeof item.id !== 'string') continue;
      const words = RESULT_WORDS[item.outcome] || text(item.error) || UNKNOWN_TEXT;
      out.set(item.id, { outcome: Object.hasOwn(RESULT_WORDS, item.outcome) ? item.outcome : 'refused', text: words, changed: ['changed', 'not_waiting', 'not_left_out'].includes(item.reason),  // R13-CARD-3, D820 (6)
        waits: item.reason === 'not_waiting', copy: item.reason === 'duplicate' ? docHref(item.document) : '' });
    }
    return out;
  }

  // --- the document's own page: its date (the lead's D630, the owner's D566) ------------------------------------------

  // Where a bulk document's settled date came from, on its own page: read from the note - the readings that agreed, with
  // the note's own words - or entered by a person (my attack's R8A-2: a person's date was said read from the note)
  function sourceMarkup(doc, read) {
    const given = isObject(doc.context) ? doc.context : {};  // the date the document carries: the one the readings settled
    const day = dayText(given.service_date);
    if (!Object.hasOwn(SOURCES, read.source) || !day) return '';
    const how = read.source === 'person' ? SOURCES.person : `read from the note (${SOURCES[read.source]})`;
    const quote = read.source !== 'person' && text(read.quote) ? `: “${text(read.quote)}”` : '';
    // R9-CARD-6: corrected since, the date panel says the date coding uses
    const corrected = isObject(doc.service_date_corrected) && dayText(doc.service_date_corrected.date);
    const words = corrected ? `Before its correction, the date of service was ${day}, ${how}${quote}.` : `Date of service: ${day}, ${how}${quote}.`;
    return `<p class="bulk-card bulk-source">${escapeHtml(words)}</p>`;
  }

  // The "Needs your date" card of a document waiting for a person's date, on its own page, for a person who reviews in
  // its practice - one document at a time, never a list (the lead's D630): why it waits, the date a reading suggests with
  // the note's words, the readings' own dates to pick with one click - the suggestion the first of them - each named by
  // its reading - a date box named by its visible label, a
  // text box of the person's typing that every draw leaves EMPTY (D799, D809: a filled box let one press send a date) but
  // the date being sent while its act goes, Code it naming the date, Don't code it (never charged) and Read again where a
  // reading could not be made, and the person's own typed date - last, on a line of its own below the card's acts (D652
  // (3), D813 (2)); its status place, and a live region saying what a chip put in the box. ``memo``: what
  // the person typed and what the card's last act said, kept across the page's redraws, and
  // ``keep``, the mark under which the page keeps the card's element as it is when it draws its column again (data-keep:
  // what is typed in part and the focus stay - my attack's R8A-1). Every control has an id: the page puts the focus back
  // by id. Nothing in it moves but by the person's own act: the page reads it again only after one (D626 (A))
  function cardMarkup(doc, memo = {}) {
    const read = isObject(doc?.date_read) ? doc.date_read : null;
    if (!read || !UUID.test(text(doc?.id))) return '';
    if (doc.state !== WAITING) return sourceMarkup(doc, read);
    if (doc.permissions?.can_review !== true) return '';
    const reason = text(read.reason);
    // R9-CARD-3: a closed practice codes nothing - Don't code it alone
    const open = reason !== 'closed';
    const pick = open && isObject(read.suggested) && dayText(read.suggested.date) ? read.suggested : null;
    const found = (open && Array.isArray(read.found) ? read.found : []).filter(item => isObject(item) && dayText(item.date) && typeof item.quote === 'string'
      && item.date !== pick?.date);
    const offer = pick ? [pick] : [];  // the suggestion: a date to pick, never one filled in (D799)
    // the person's own date: a whole date they typed on this card, as typed, on its own line (D813 (2))
    const own = open && isObject(memo.typed) && dayText(memo.typed.day) ? memo.typed : null;
    const chips = [...offer, ...found].map((item, n) => ({ date: item.date, chosen: n < offer.length ? 'suggested' : 'reading',
      words: `${READS[item.read] ? `${READS[item.read]}: ` : ''}${dayText(item.date)}, “${text(item.quote)}”${text(item.event) ? ` (the pages say: ${text(item.event)}${item.this_encounter === false ? ', not the visit of this note' : ''})` : ''}` }));
    // (no draw fills the box: D809 (1); while its act goes, the date being sent: R12-CARD-2)
    const sending = memo.busy && dayText(memo.sent) ? memo.sent : '';
    const off = memo.busy ? ' disabled' : '';
    const again = open && read.again === true;
    const keep = Number.isInteger(memo.keep) ? ` data-keep="date-card-${escapeHtml(doc.id)}-${memo.keep}"` : '';
    // D813 (4): which drawing of the card this is; D813 (1): where the page lands the focus when it draws the card anew -
    // its note when it says something, else its heading
    const draw = Number.isInteger(memo.draw) ? ` data-draw="${memo.draw}"` : '';
    const said = text(memo.status) ? ' data-land' : '';
    return `<section class="bulk-card" aria-labelledby="needDateTitle" data-date-card="${escapeHtml(doc.id)}"${keep}${draw}><h2 id="needDateTitle" tabindex="-1"${said ? '' : ' data-land'}>${escapeHtml(CARD_TITLE)}</h2>`
      + `<p>${escapeHtml(reasonText(reason))}${again ? ` ${escapeHtml(AGAIN_NOTE)}` : ''}${read.checking === true ? ` ${escapeHtml(CHECK_NOTE)}` : ''}</p>`
      + (pick ? `<p class="bulk-read">Suggested by ${pick.read === 'ab' ? 'both readings' : 'a third reading'}: <strong>${escapeHtml(dayText(pick.date))}</strong>`
        + `${text(pick.quote) ? ` from <q>${escapeHtml(text(pick.quote))}</q>` : ''}${text(pick.why) ? `<small>${escapeHtml(text(pick.why))}</small>` : ''}</p>` : '')
      // D813 (3): the room the page keeps above the card's controls when it draws it anew
      + `<div class="bulk-room" data-room="${escapeHtml(doc.id)}" aria-hidden="true"></div>`
      + (chips.length ? `<div class="bulk-chips"><span class="bulk-chips-label">The readings:</span>${chips.map((chip, n) => `<button type="button" class="chip" id="needPick${n + 1}" data-card="pick" data-chosen="${chip.chosen}" data-date="${escapeHtml(chip.date)}" aria-pressed="false"${off}>${escapeHtml(chip.words)}</button>`).join('')}</div>` : '')
      + (open ? `<label class="bulk-card-date"><span>Date of service (month/day/year)</span><input type="text" id="needDate" inputmode="numeric" autocomplete="off" spellcheck="false" placeholder="MM/DD/YYYY" value="${escapeHtml(boxText(sending))}"${off}></label>` : '')
      + `<div class="bulk-actions">${open ? `<button type="button" class="button primary notranslate" id="needCode" data-card="code" translate="no" data-day="${escapeHtml(dayText(sending) ? sending : '')}"${off}>${escapeHtml(codeText(dayText(sending)))}</button>` : ''}<button type="button" class="button secondary" id="needSkip" data-card="skip"${off}>Don't code it</button>`
      + (again ? `<button type="button" class="button secondary" id="needAgain" data-card="again"${off}>Read again</button>` : '') + '</div>'
      // D813 (2): the person's own date's line, below the card's acts, kept on every card that takes a date - so nothing
      // moves when it is drawn, and the readings' dates keep their places
      + (open ? `<p class="bulk-own" id="needOwnLine">${own ? `<button type="button" class="chip" id="needOwn" data-card="pick" data-chosen="own" data-date="${escapeHtml(own.day)}" data-typed="${escapeHtml(own.text)}" aria-pressed="false"${off}>${escapeHtml(ownText(own.text, memo.why))}</button>` : ''}</p>` : '')
      + `<p class="bulk-card-status" id="needStatus" role="status" tabindex="-1"${memo.busy ? ' data-wait' : ''}${said}>${escapeHtml(text(memo.status))}</p>`
      + `<p class="bulk-card-news" id="needNews" role="status">${escapeHtml(text(memo.news))}</p><p class="bulk-sr" id="needSaid" role="status"></p></section>`;
  }

  // A left-out document's Bring it back (the lead's D820 Q2 (1)), on its own page in the card's place, for a person who
  // reviews in its open practice: drawn BELOW the room the page keeps (its kind among those the room keeps away from where
  // another kind stood - BRK-7), its status place and news as the card's; never a list's. ``memo``: as the card's. While
  // its file stands as another live document of the practice's (date_read.copy), that document's link instead - for any
  // reader: a viewer is told of it too, and a Bring it back would be refused 'duplicate' (the lead's D836 (C),
  // R19-PAGEMERGE-2)
  function backMarkup(doc, memo = {}) {
    const read = isObject(doc?.date_read) ? doc.date_read : null;
    const copy = docHref(read?.copy);
    if (!read || !UUID.test(text(doc?.id)) || doc.state !== 'left_out' || (!copy && doc.permissions?.can_review !== true) || read.reason === 'closed') return '';
    const keep = Number.isInteger(memo.keep) ? ` data-keep="date-card-${escapeHtml(doc.id)}-${memo.keep}"` : '';
    const draw = Number.isInteger(memo.draw) ? ` data-draw="${memo.draw}"` : '';
    const said = text(memo.status) ? ' data-land' : '';
    return `<section class="bulk-card" aria-labelledby="needBackTitle" data-date-card="${escapeHtml(doc.id)}"${keep}${draw}><h2 id="needBackTitle" tabindex="-1"${said ? '' : ' data-land'}>${escapeHtml(BACK_TITLE)}</h2>`
      + `${copy ? '' : `<p>${escapeHtml(BACK_TEXT)}</p>`}<div class="bulk-room" data-room="${escapeHtml(doc.id)}" aria-hidden="true"></div>`
      + `<div class="bulk-actions">${copy ? `<a href="${escapeHtml(copy)}" id="needCopy">${escapeHtml(COPY_LINK)}</a>`
        : `<button type="button" class="button secondary" id="needBack" data-card="back"${memo.busy ? ' disabled' : ''}>Bring it back</button>`}</div>`
      + `<p class="bulk-card-status" id="needStatus" role="status" tabindex="-1"${memo.busy ? ' data-wait' : ''}${said}>${escapeHtml(text(memo.status))}</p>`
      + `<p class="bulk-card-news" id="needNews" role="status">${escapeHtml(text(memo.news))}</p></section>`;
  }

  // A control's name for finding it again after its part is drawn anew (the focus kept across redraws: the design's
  // rule 5): the attributes this page gives its controls, each a UUID, an index or a fixed word it wrote itself
  function controlKey(el) {
    if (!el || typeof el.getAttribute !== 'function') return null;
    const action = el.getAttribute('data-bulk');
    if (action === 'stopbatch') return `[data-bulk="stopbatch"][data-batch="${el.getAttribute('data-batch')}"]`;
    if (action === 'stopfile') return `[data-bulk="stopfile"][data-index="${el.getAttribute('data-index')}"]`;
    if (action) return `[data-bulk="${action}"]`;
    if (el.id) return `#${el.id}`;
    const name = el.getAttribute('name');
    // radios share their name: each is its value (REFUTE-4's R4-PAGE-5 - the focus went to the other one)
    if (name && el.getAttribute('type') === 'radio') return `[name="${name}"][value="${el.getAttribute('value')}"]`;
    if (name) return `[name="${name}"]`;
    // a link of the batch's list: the document it opens (R4-PAGE-6 - a poll's redraw left the focus on the page's body)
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
  const PART_FOCUS = { bulkBatch: ['#bulkBatchTitle'], bulkSettings: ['#bulkSettingsTitle'], bulkChoose: ['#bulkChooseTitle'],
    bulkGoing: ['#bulkGoingTitle'], bulkMissing: ['#bulkMissingTitle'] };
  const VIEW_FOCUS = ['#bulkBatchTitle', '#bulkSettingsTitle', '#bulkChooseTitle', '#bulkViewTitle'];

  // --- browser wiring: one instance per page, its registry and browser parts given ------------------------------------

  function isRegistry(registry) {
    return isObject(registry) && ['api', 'session', 'onSession', 'registerView', 'slot', 'toast']
      .every(name => typeof registry[name] === 'function');
  }

  function freshUi() {
    return { entries: [], refused: [], rows: [], listError: '', batch: '', running: null, limit: null, busy: false, started: false,
      stopAsked: false, stopReason: '', batchStopped: false, perFile: false, insurance: 'unknown', attested: false,
      status: '', news: '', canReview: false, billing: null, practice: '', otherPractice: false, batchPractice: '',
      batchUser: '', record: new Map(), restored: null, keptElsewhere: false, going: [], need: null };
  }

  // ``store``: this tab's session storage behind {get, set, remove}, each of a key (browser wiring; none in a test that
  // gives none);
  // ``wait`` and ``clock``: a pause of n ms and the time in ms, which pace the uploads (none given: no pacing);
  // ``screen``: the page itself - the focused control, and the page's main region (none in a test: no focus is moved);
  // ``frame``: the browser's requestAnimationFrame (none in a test that gives none: a write is taken as painted at once)
  function createBulk({ registry, location: address, random, setTimer, clearTimer, Form, store, wait, clock, screen, frame } = {}) {
    const state = { registry: isRegistry(registry) ? registry : null, ui: freshUi(), slot: null, timer: null,
      reads: 0, registered: false, lastPost: null, drawn: new Map(), lost: null, dropped: false, going: new Map(),
      // ``act``: the person's act being sent, one at a time, and ``off`` the controls it put out of use (D621's fifth
      // principle); ``cards``: each document card's memory, by its document, ``keeps`` the marks given them
      act: null, off: [], cards: new Map(), keeps: 0,
      // D813: each drawing of a card numbered (draws), the room kept on a document's page (rooms: its height and the shape
      // it was grown for); D817 (A): what stood when a route to a document began (routeStood)
      draws: 0, rooms: new Map(), routeStood: null,
      // D820 (2): how many times the page wrote Code it's words (wrote) - and the lead's D836 (A): how many of those writes
      // a painted frame has shown (painted); D836 (B): every press heard and not yet used up by its click, in the order
      // they began (presses: onDown); D822: the point the last pointer press was made at (point); D827 (B): the control
      // the focus moved to with no press of its own begun (bare)
      wrote: 0, painted: 0, presses: [], point: null, bare: null };
    const ui = () => state.ui;
    const shown = () => Boolean(state.slot) && state.slot.isConnected !== false && address?.hash === VIEW_HASH;
    const session = () => {
      try { return state.registry.session(); } catch { return null; }
    };
    const nowMs = () => (typeof clock === 'function' ? clock() : Date.now());
    const kept = isObject(store) && ['get', 'set', 'remove'].every(name => typeof store[name] === 'function') ? store : null;
    const view = isObject(screen) ? screen : {};
    const active = () => (typeof view.active === 'function' ? view.active() : null);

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
      const focused = active();
      const inside = Boolean(focused) && typeof el.contains === 'function' && el.contains(focused);
      const key = inside ? controlKey(focused) : null;
      el.innerHTML = html;
      if (!inside) return;
      const again = key && typeof el.querySelector === 'function' ? el.querySelector(key) : null;
      // put back where it was, the page never scrolled to it (D612's first principle: every focus() of the page's own)
      if (again && typeof again.focus === 'function') again.focus({ preventScroll: true });
      // a control drawn out of use takes no focus: led on (R11-PAGE-2)
      if (!again || active() !== again) state.lost = { part: text(el.id), key };
    }

    // The focus led on after the person's own act took away the control that had it (REFUTE-4's R4-PAGE-6): the control
    // that act leads to, else the heading of the part it was in, else the view's first heading. A poll's or a read's draw
    // never moves it (D612's first principle; REFUTE-5's R5-PAGE-1)
    function refocus() {
      const lost = state.lost;
      state.lost = null;
      if (!lost || typeof view.active !== 'function') return;
      const focused = active();
      if (focused && focused.isConnected !== false && state.slot?.contains?.(focused)) return;  // put back already
      for (const selector of [...(NEXT_FOCUS[lost.key] || []), ...(PART_FOCUS[lost.part] || []), ...VIEW_FOCUS]) {
        const target = find(selector);
        if (target && typeof target.focus === 'function') {
          target.focus({ preventScroll: true });
          if (active() === target) return;
        }
      }
    }

    // The whole view, or (``part`` 'top') each part of its upper part whose markup changed - drawn by the person's own
    // acts, never by a read (D626 (A)); a slot that cannot find the parts is drawn whole. Nothing scrolls the page
    function draw(part) {
      if (!shown()) return;
      const m = ui();
      if (part === 'top' && !m.otherPractice && find('#bulkTop')) {
        for (const [id, html] of topParts(m)) {
          if (state.drawn.get(id) === html) continue;
          const el = find(`#${id}`);
          if (!el) { replace(find('#bulkTop'), topMarkup(m)); state.drawn = new Map(topParts(m)); break; }
          replace(el, html);
          state.drawn.set(id, html);
        }
      } else {
        replace(state.slot, viewMarkup(m));
        state.drawn = new Map(topParts(m));
      }
      state.going = new Map(goingShown(m).map(item => [item.batch, item]));  // the batches drawn, each Stop's name
      settle();
    }

    // What a draw leaves: the focus led on when the person's act took away the control that had it (refocus), and every
    // control it drew while the person's act goes out of use like the rest until the act's own read is answered (D621's
    // fifth principle; my own attack on repair 6, R6A-6)
    function settle() {
      refocus();
      if (state.act) freeze(state.act === 'upload');
    }

    function stopPolling() {
      if (state.timer !== null && typeof clearTimer === 'function') clearTimer(state.timer);
      state.timer = null;
    }

    // While the batch's rows still move (a date read, a coding review) - or the last read failed - read them again every
    // POLL_MS, view shown; the timer's reads are polls (X4): the server never counts them as the person's activity (B5)
    function schedule() {
      stopPolling();
      const m = ui();
      // (a batch of the person's still read or coded moves - the page takes files again once it has finished: the owner's
      // D636 -; one only held waits for an operator's release)
      const moving = m.busy || m.listError || Boolean(m.running) || m.going.some(item => item.reading || item.coding) || m.rows.some(row => MOVING.has(row.state))
        || (m.batch && m.entries.some(entry => entry.status === 'uploaded' && !entry.gone && !m.rows.some(row => row.id === entry.id)));
      // no 5 s read while the person's act goes: its own read is the one applied (D621's fifth principle)
      if (!moving || state.act || !shown() || typeof setTimer !== 'function') return;
      state.timer = setTimer(() => { state.timer = null; refresh(true); }, POLL_MS);
    }

    // Read the batch this view sent files in - in the practice it was started in, whichever is the session's now
    // (REFUTE-3's R3-ACCESS-3) - and the practice's count, the person's batch going and the one still running: the
    // answers, as they came
    async function readAll(poll) {
      const m = ui();
      const asked = m.batch ? [m.batch] : [];
      const own = UUID.test(m.batchPractice) ? `&workspace=${encodeURIComponent(m.batchPractice)}` : '';
      const urls = [...asked.map(batch => `${LIST_URL}?batch=${encodeURIComponent(batch)}${own}`), LIST_URL];
      const answers = await Promise.all(urls.map(url => state.registry.api(url, { poll: poll === true })));
      return { asked, batches: answers.slice(0, asked.length), list: answers[asked.length] };
    }

    function applyBatches(m, asked, answers) {
      const read = new Map(m.rows.map(row => [row.id, row]));
      asked.forEach((batch, index) => {
        const list = answers[index]?.status === 200 ? readList(answers[index].body) : null;
        if (!list || (UUID.test(m.batchPractice) && list.workspace && list.workspace !== m.batchPractice)) return;
        for (const row of list.rows) read.set(row.id, row);
        // R9-PAGE-7: a file whose answer never came takes the one document of the batch no file holds with its name
        const held = new Set(m.entries.map(entry => entry.id).filter(Boolean));
        const late = m.entries.filter(entry => entry.late && !entry.id && entry.batch === batch);
        for (const entry of late) {
          const named = list.rows.filter(row => !held.has(row.id) && row.title !== '' && row.title === stem(entry.name));
          if (named.length !== 1 || late.filter(other => stem(other.name) === stem(entry.name)).length !== 1) continue;
          Object.assign(entry, { status: 'uploaded', id: named[0].id, why: '', late: false });
          held.add(named[0].id);
          note(entry);
          keep();
        }
        const here = new Set(list.rows.map(row => row.id));
        // a document of this batch no read finds any more (destroyed): it moves no longer, its row dropped too, said gone,
        // and the batch's reads and Stop end (REFUTE-3's PAGE-12, REFUTE-4's R4-PAGE-4)
        for (const entry of m.entries) {
          if (entry.status === 'uploaded' && entry.batch === batch && !here.has(entry.id)) {
            entry.gone = true;
            read.delete(entry.id);
          }
        }
      });
      m.rows = [...read.values()];
    }

    // Apply the practice's answer: true when it was read. A failed read says so in the status place's line of its own and
    // is tried again (PAGE-3); a refused build says to reload (REFUTE-8's R8-PAGE-5: "read again in a few seconds" was
    // said of reads all refused until a reload). The batches going are the person's own in every practice, so another
    // practice's answer gives them too (REFUTE-7's R7-READS-5)
    function applyList(m, answer) {
      const list = answer?.status === 200 ? readList(answer.body) : null;
      if (!list) {
        m.listError = answer?.status === 0 ? LIST_OFFLINE : answer?.status === 409 && answer.body?.error_code === 'client_outdated' ? NEWS_OUTDATED : LIST_FAILED;
        return false;
      }
      m.going = list.going;
      m.running = list.running;
      if (list.limit !== null) m.limit = list.limit;
      m.listError = '';
      if (m.practice && list.workspace && list.workspace !== m.practice) {
        m.otherPractice = true;
        return false;
      }
      m.otherPractice = false;
      m.need = list.needs;
      return true;
    }

    // Read the batch and the practice again, applied only if no later read was asked (REFUTE-3's PAGE-1). A read draws
    // nothing (D626 (A)): words in places whose size never changes, controls in use or not, what changed said in its line
    // of the status place; only the person's act draws what it read (``draws``: 'open', 'view'), waited for ACT_MS at
    // most. {read, answer}
    async function refresh(poll = false, draws = '') {
      if (poll && state.act) return { read: false, answer: null };
      if (draws) stopPolling();  // a read the person's act draws: no 5 s read asked meanwhile (R4A-3)
      state.reads += 1;
      const number = state.reads;
      const m = ui();
      const late = { asked: [], batches: [], list: { status: -1, body: null } };
      const { asked, batches, list } = await (poll ? readAll(true) : within(readAll(false), ACT_MS, late));
      if (number !== state.reads || ui() !== m) return { read: false, answer: null };
      applyBatches(m, asked, batches);
      const read = applyList(m, list);
      // a read that failed draws nothing (R4-PAGE-1) - but the view's opening, which draws what it read or that it could
      // not (my own attack on repair 7, R7A-2)
      if (draws === 'open' || (read && draws === 'view')) draw('');
      inPlace(m);
      showNews(m, newsText(m));
      applyUse(m);
      schedule();
      return { read, answer: list };
    }

    // What changed that the page does not show, one sentence at a time (D629 (10)): another practice now, a read that
    // failed, the person's batch going that the card does not show (Show the new list draws it, with its Stop) - and
    // while a batch of theirs is still read or coded, the one fixed sentence saying why nothing can be uploaded (the
    // owner's D636)
    function newsText(m) {
      const card = find('#bulkGoing');
      const unseen = goingShown(m).some(item => !card?.querySelector?.(`[data-going="${item.batch}"]`));
      return (m.otherPractice ? (m.entries.length ? OTHER_PRACTICE_BUSY : OTHER_PRACTICE) : '') || m.listError || (unseen ? GOING_NEW : '')
        || (m.running ? (gated(m) ? waitText(m) : RUNNING_TEXT) : '');
    }

    // A read's words, in places whose size never changes (D626 (A), D629 (11)): each file's state in its row (its words
    // whole, wrapped in the space kept for them), its name's link once its document is known, each going batch's counts,
    // and how many files wait for a person's date - each written only when it changed
    function inPlace(m) {
      const rowsById = new Map(m.rows.map(row => [row.id, row]));
      const write = (el, words) => { if (el && el.textContent !== words) el.textContent = words; };
      m.entries.forEach((entry, index) => {
        write(find(`[data-words="${index}"]`), entryWords(entry, rowsById));
        const [link, row] = [find(`[data-link="${index}"]`), find(`[data-entry="${index}"]`)];
        const target = docHref(entry.id || (typeof entry.earlier === 'string' ? entry.earlier : ''));
        if (link && target && link.getAttribute('href') !== target) link.setAttribute('href', target);
        if (row && row.getAttribute('data-status') !== entry.status) row.setAttribute('data-status', entry.status);
      });
      for (const place of find('#bulkGoing')?.querySelectorAll?.('[data-going-words]') || []) {
        const item = m.going.find(going => going.batch === place.getAttribute('data-going-words'));
        write(place, item ? goingCounts(item) : GOING_ENDED);
      }
      write(find('#bulkNeed'), needText(m.need));
    }

    // The batch's buttons, each file's Stop and each going batch's Stop by how they stand - only put in use or out,
    // never drawn (D621's seventh principle, D626 (A)); the focused control stays in use (the first) until the focus
    // leaves it (``focused``: where the focus goes - REFUTE-7's R7-PAGE-8)
    function applyUse(m, focused = active()) {
      if (state.act) return;
      const set = (button, use) => { if (button && button !== focused && button.disabled === use) button.disabled = !use; };
      const actions = find('#bulkActions');
      for (const [action] of BATCH_BUTTONS) set(actions?.querySelector?.(`[data-bulk="${action}"]`), batchUse(m, action));
      // choosing and uploading files: out of use while the person's batch is still read or coded (the owner's D636)
      set(find('#bulkFiles'), !gated(m));
      set(find('[data-bulk="upload"]'), !gated(m));
      for (const button of find('#bulkBatch')?.querySelectorAll?.('[data-bulk="stopfile"]') || []) {
        const entry = m.entries[Number(button.getAttribute('data-index'))];
        set(button, Boolean(entry) && fileStops(m, entry));
      }
      // a going batch whose files a Stop reaches no more: its Stop out of use with its words (REFUTE-8's R8-READS-5)
      for (const button of find('#bulkGoing')?.querySelectorAll?.('[data-bulk="stopbatch"]') || []) {
        set(button, m.going.some(item => item.batch === button.getAttribute('data-batch')));
      }
    }

    // The status place's words (D621's sixth principle), kept with the page's memory so a view drawn anew shows them: an
    // act's own words replace what was said before, written by acts alone, its files dropped meanwhile said once, during
    // it and after it (REFUTE-7's R7-PAGE-5); a read's news in its own line, written only when it changed - a live region
    // re-written with the same words is said again (REFUTE-8's R8-PAGE-7)
    function say(m, words) {
      m.status = text(words);
      showStatus(m);
    }

    function showStatus(m) {
      const words = [m.status, state.dropped ? (state.act ? DROP_WAIT : DROP_AFTER) : ''].filter(Boolean).join(' ');
      const place = find('#bulkStatus');
      if (place && place.textContent !== words) place.textContent = words;
      else if (!place && state.slot && typeof state.slot.querySelector !== 'function') draw();  // a slot that cannot be read: whole
    }

    function showNews(m, words) {
      m.news = words;
      const place = find('#bulkNews');
      if (place && place.textContent !== words) place.textContent = words;
    }

    // Every control of the view out of use while the person's act goes (D621's fifth principle) - for an upload, every act
    // control but its own Stop after this file; the focus on one of them goes first to the status place, which says which
    // act is being sent: the act's own result, never the page's body (the first)
    const ACT_CONTROLS = new Set(['stopreads', 'stopbatch', 'stopfile', 'retry', 'again', 'upload', 'show', 'clear', 'forget']);
    const actControl = el => ACT_CONTROLS.has(el.getAttribute?.('data-bulk')) || el.id === 'bulkFiles';
    function freeze(upload) {
      const all = ['button', 'input', 'select'].flatMap(selector => [...(state.slot?.querySelectorAll?.(selector) || [])]);
      const off = all.filter(el => !el.disabled && el.getAttribute?.('data-bulk') !== 'stop' && (!upload || actControl(el)));
      const focused = active();
      if (focused && off.includes(focused)) find('#bulkStatus')?.focus?.({ preventScroll: true });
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
    // read has drawn what it changed - then in use again as their states say (D621's fifth and seventh principles). A
    // view drawn anew meanwhile for another practice is read once it ends (my own attack on repair 6, R6A-7)
    async function act(kind, words, run) {
      const m = ui();
      if (state.act) return undefined;  // never reached from the page: every control is out of use while one goes
      state.act = kind;
      state.dropped = false;
      state.reads += 1;  // a read already on its way is dropped: the act's own read is the one applied
      stopPolling();
      freeze(kind === 'upload');
      say(m, words);
      try {
        await run(m);
      } finally {
        for (const el of state.off.splice(0)) if (el.isConnected !== false) el.disabled = false;
        state.act = null;
        if (ui() === m) { applyUse(m); showStatus(m); schedule(); } else if (shown()) open();
      }
      return undefined;
    }

    // The view opened - the person's act (D626 (A)): nothing in use until its own read has drawn it, then nothing said
    // but what changed
    function open() {
      return act('open', OPEN_TEXT, async m => {
        await refresh(false, 'open');
        if (ui() === m) say(m, '');
      });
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
      return open();
    }

    // The files chosen. After a kept batch was offered, the files go on in that batch (PAGE-10: whether or not any of
    // them is one it holds - only Start a new batch starts another): a file it holds (by its fingerprint) takes back its
    // attempt key, its insurance and - once uploaded - its document; the server answers a file the batch already holds
    // as such, whatever its fingerprint
    function chooseFiles(list) {
      const m = ui();
      if (gated(m)) {  // R10-PAGE-1, R10-PAGE-2: each named with why, and said
        m.refused = Array.from(list || [], file => ({ name: text(file?.name) || 'file', why: STOP_WHY.batch_running }));
        draw('top');
        say(m, m.refused.length ? notTakenText(m.refused.length) : waitText(m));
        return;
      }
      const picked = pickFiles(list, m.insurance, random);
      // more than a batch takes (the server's limit): none is taken, said before anything is sent - and nothing taken
      // while the limit is not known yet (the owner's D636)
      if (!Number.isInteger(m.limit) || picked.files.length > m.limit) {
        const why = Number.isInteger(m.limit) ? overText(m.limit) : LIMIT_WHY;
        m.refused = [...picked.refused, ...picked.files.map(entry => ({ name: entry.name, why }))];
        draw('top');
        say(m, Number.isInteger(m.limit) ? tooManyText(m.limit) : LIMIT_UNKNOWN);
        return;
      }
      for (const entry of picked.files) entry.h = fingerprint(entry.file);
      const restored = m.restored;
      let matchNote = '';
      if (restored) {
        m.batch = restored.batch;
        m.batchPractice = restored.practice;
        m.batchUser = text(session()?.user?.id);
        m.record = new Map(restored.files);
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
        if (picked.files.length && !matched.length) matchNote = NOT_MATCHED_TEXT;
      }
      m.restored = null;
      m.entries = picked.files;
      m.refused = picked.refused;
      draw('top');
      const left = picked.refused.length;
      say(m, [left ? notTakenText(left) : '', matchNote].filter(Boolean).join(' '));
    }

    function upload() {
      const m = ui();
      if (state.act || m.busy) return undefined;
      if (gated(m)) { say(m, waitText(m)); return undefined; }  // R10-PAGE-2: said, never lost
      // its refusals said in the status place, as every act's are (D626 (B); REFUTE-7's R7-PAGE-6)
      if (!m.entries.length) { say(m, NONE_CHOSEN); return undefined; }
      if (!m.attested) { say(m, NOT_ATTESTED); return undefined; }
      const n = toSend(m.entries);
      return act('upload', `Uploading ${n} file${n === 1 ? '' : 's'}…`, () => sendFiles(m));
    }

    // The upload, one file at a time: its progress said in the status place and written in place in the batch's list
    // (no control drawn again under the person: D621's eighth principle), each file waited for UPLOAD_MS at most
    async function sendFiles(m) {
      // the batch is bound to the practice it is started in (X1): every file names it, and the server stores it there
      // or refuses it - never in whichever practice is active by then
      if (!m.batch) { m.batch = newKey(random); m.batchPractice = m.practice; m.batchUser = text(session()?.user?.id); }
      if (!m.perFile) for (const entry of m.entries) if (entry.status === 'waiting') entry.insurance = m.insurance;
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
          entry.why = STOP_WHY.stopped;
          continue;
        }
        entry.status = 'uploading';
        entry.batch = m.batch;
        inPlace(m);
        say(m, m.stopAsked ? STOPPING_TEXT : summaryText(m.entries, true));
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
          entry.why = result.why;
          entry.earlier = result.earlier || '';
        } else {
          // every file from this one on is not uploaded, and says why: the batch stops here - for a batch the person
          // stopped, for good (nothing kept to go on with: R6-MONEY-1)
          for (const rest of m.entries) {
            if (rest.status === 'uploading' || rest.status === 'waiting') {
              rest.status = 'not_uploaded';
              // R9-PAGE-7: the file with no answer may be stored; one after it was never sent
              rest.late = result.reason === 'late' && rest === entry;
              rest.why = result.reason === 'late' && rest !== entry ? STOP_WHY.unsent : result.why;
              rest.final = result.reason === 'batch_stopped';
              note(rest);
            }
          }
          m.stopReason = result.reason;
          keep();
          break;
        }
        entry.again = false;
        note(entry);
        keep();
        inPlace(m);
      }
      m.busy = false;
      m.stopAsked = false;
      inPlace(m);
      // the upload's end draws nothing (D626 (A); REFUTE-7's R7-PAGE-3): said in the status place, its own Stop out of
      // use at once - the focus on it led to the status place first, never the page's body (REFUTE-8's R8-PAGE-6) - the
      // other buttons once its read is answered (act)
      const own = find('#bulkActions')?.querySelector?.('[data-bulk="stop"]');
      if (own && active() === own) find('#bulkStatus')?.focus?.({ preventScroll: true });
      if (own) own.disabled = true;
      say(m, [summaryText(m.entries, false), m.refused.length ? notTakenText(m.refused.length) : ''].filter(Boolean).join(' '));
      await refresh();
    }

    // The files not uploaded, tried again with their keys, in the same batch (a full batch's rest is the next batch's:
    // chosen again once this one has finished - the owner's D636)
    function retry() {
      const m = ui();
      if (m.busy || state.act) return undefined;
      if (!batchUse(m, 'retry')) { if (gated(m)) say(m, waitText(m)); return undefined; }  // R10-PAGE-2
      m.stopReason = '';
      for (const entry of m.entries) if (entry.status === 'not_uploaded') { entry.status = 'waiting'; entry.why = ''; }
      return upload();
    }

    // The files the practice already holds, sent again because the person chose to (MONEY-1: never by itself)
    function uploadAgain() {
      const m = ui();
      if (m.busy || state.act) return undefined;
      if (!batchUse(m, 'again')) { if (gated(m)) say(m, waitText(m)); return undefined; }  // R10-PAGE-2
      for (const entry of m.entries) {
        if (entry.status === 'refused' && entry.earlier) Object.assign(entry, { status: 'waiting', why: '', earlier: '', again: true });
      }
      return upload();
    }

    // Send a Stop's ``items`` (the person's own act), waited for ACT_MS at most: what it did said in the status place in
    // the Stop's own words, its failure too (D621's sixth principle), each file's row then written by the Stop's own read.
    // ``about``: the batch or the file a Stop is of, named before its words (REFUTE-7's R7-PAGE-9, R7-MONEY-2). The answer
    async function send(items, about = '') {
      const m = ui();
      const answer = await within(state.registry.api(DATES_URL, { method: 'POST', json: { items } }), ACT_MS);
      if (ui() !== m) return answer;
      say(m, `${about}${answer.status === 200 ? outcomeText('stop', readResults(answer.body), answer.body) : failureText('stop', answer)}`);
      await refresh();
      return answer;
    }

    // Stop this batch (REFUTE-3's Q3-S1): the server's one Stop of the batch this view sent files in, its later files
    // refused (D612's third principle, D621's ninth); answered with the Stop taken, nothing is offered to upload more of
    // it (R7-READS-6) and nothing of it is kept to go on with (REFUTE-8's R8-READS-3: a reload offered the batch again) -
    // a Stop refused for access ends nothing (R8-READS-3: it was taken as stopped)
    function stopReads() {
      const m = ui();
      if (state.act || m.busy || !m.canReview) return undefined;
      const { batch } = m;
      if (!UUID.test(batch)) return undefined;
      return act('stop', 'Stopping this batch…', async () => {
        const answer = await send([{ batch, stop: true }], 'This batch: ');
        if (!stopTaken(answer)) return;
        m.batchStopped = true;
        for (const item of m.record.values()) if (item.status === 'pending') item.status = 'done';
        keep();
      });
    }

    // A batch going's Stop, in whichever practice of the person's it is (REFUTE-6's R6-MONEY-2): the server decides; the
    // batch named in what is said - as it was drawn, ended or not (REFUTE-8's R8-READS-5)
    function stopBatch(batch) {
      if (state.act || !UUID.test(text(batch))) return undefined;
      const m = ui();
      const item = m.going.find(going => going.batch === batch) || state.going.get(batch);
      const name = item ? goingName(item, m.practice) : '';
      return act('stop', `Stopping the batch${name}…`, async () => {
        const answer = await send([{ batch, stop: true }], `The batch${name}: `);
        // R9-PAGE-5: the batch this tab kept, stopped here, is offered no more (as R8-READS-3)
        if (!stopTaken(answer) || ui() !== m || m.restored?.batch !== batch) return;
        m.restored = null;
        forget();
        draw('top');
      });
    }

    // A file's own Stop (the lead's D630): the server's one Stop of its document, named by the file - pressed, it always
    // asks the server, whose words say what came of it (R9-PAGE-4, R5A-2)
    function stopFile(index) {
      const m = ui();
      const entry = m.entries[Number(index)];
      if (state.act || m.busy || !entry || !UUID.test(text(entry.id))) return undefined;
      return act('stop', `Stopping ${entry.name}…`, () => send([{ id: entry.id, stop: true }], `${entry.name}: `));
    }

    // Show the new list: the person's act - the view drawn as the server has it now, said
    function show() {
      if (state.act) return undefined;
      return act('show', 'Reading your batches again…', async m => {
        const { read, answer } = await refresh(false, 'view');
        // another practice now: the batch's sentence only where the page holds a batch (REFUTE-7's R7-PAGE-7)
        if (ui() === m && answer) say(m, read ? ACTS.show.none : m.otherPractice ? (m.entries.length ? OTHER_PRACTICE_BUSY : OTHER_PRACTICE) : failureText('show', answer));
      });
    }

    // --- the "Needs your date" card, on the document's own page (the lead's D630) ---

    // Its markup (the document page draws it with its column). A card in sight is drawn again as it was until the
    // person's own act ends it: no read of its document - a held file's poll that finds its reading resumed (my attack's
    // R8A-1: the card was taken away under the date being typed, the focus left on the page's body) - takes it away or
    // changes it; the page keeps its element as it is (data-keep), and a press meets the server's own answer (D626 (A)
    // on the card). A page drawn anew draws the document as it stands, with nothing of an earlier visit's
    function cardPart(doc) {
      const id = text(doc?.id);
      const memo = state.cards.get(id);
      const shown = view.find?.(`[data-date-card="${id}"]`);
      const note = view.find?.(`[data-date-note="${id}"]`);
      // D813 (3), widened by the lead's D817 (A): on every draw of a bulk document's page, what stood a moment before -
      // every control on the screen, measured before the page writes anything of the document (app.js), or at a route's
      // first draw the point the route was pressed on (D822) - so that, once drawn, nothing that fills or sends stands
      // where, or within a finger's reach of where, a control of another kind stood
      const route = state.routeStood;
      state.routeStood = null;
      // ... after a ROUTE, the one control the route was pressed on alone - its point with KEPT px around it, every control
      // that fills or sends kept REACH px from that box (the lead's D822, D827 (D): never every control of the list that
      // stood, which drew the card's controls below the screen's foot)
      const stood = UUID.test(id) && isObject(doc?.date_read) ? route || standing() : null;
      const backable = doc?.state === 'left_out' && session()?.user?.actor_kind !== 'agent' && Boolean(backMarkup(doc));
      // a page-made draw: the card, the refusal said in its place, or its room on the page; else a visit begins (a route)
      const inPlace = Boolean(shown || note || view.find?.(`[data-room="${id}"]`));
      if (!inPlace) state.rooms.delete(id);  // no room of an earlier visit
      const room = stood ? `<div class="bulk-room" data-room="${escapeHtml(id)}" aria-hidden="true"></div>` : '';
      const grown = shape => { if (stood) queueMicrotask(() => grow(id, stood, shape)); };
      // R14-PAGE-1: its press refused as it waits no more, said where the card was, on every draw of this visit
      if (memo?.note && doc?.state !== WAITING && (shown || note) && !backable) {
        grown(`note ${cardShape(doc)}`);
        return `<p class="bulk-card" id="needStatus" role="status" tabindex="-1" data-date-note="${escapeHtml(id)}">${escapeHtml(memo.note)}</p>${cardMarkup(doc)}${room}`;
      }
      // R10A-3: kept only while it shows the document drawn - else drawn anew, what was typed carried (R10-CARD-4: shown)
      const kept = !memo?.ended && cardShape(doc) === cardShape(memo?.drawn);
      // ... carried where the card was shown, or its refusal said in its place (REFUTE-15's R15-CARD-1: the card drawn
      // when the document waited again had lost the date typed) - on its own line below the card's acts, never into its
      // box (D813 (2)); a pick never (D809)
      const carry = Boolean(shown || note);
      if (memo?.drawn && kept && UUID.test(id) && shown) {
        grown(`card ${cardShape(memo.drawn)}`);
        return (memo.back ? backMarkup : cardMarkup)(memo.drawn, drew(memo, true));
      }
      state.cards.delete(id);
      // D820 Q2 (1): a left-out document's Bring it back - a person's, who reviews in its open practice - in the card's
      // place, below the room (its own markup carries it); never an automated account's. A press refused as its document
      // waits no more is said there (R14-PAGE-1)
      if (backable) {
        state.keeps += 1;
        const back = { drawn: doc, keep: state.keeps, back: true, status: memo?.note || (carry && memo?.ended ? memo.status : ''),
          ...(memo?.busy && memo.back ? { busy: true, status: memo.status, act: memo.act } : {}) };
        state.cards.set(id, back);
        grown(`back ${cardShape(doc)}`);
        return backMarkup(doc, drew(back, inPlace));
      }
      // R9-CARD-5: no card for an automated account - a person confirms these dates
      if (doc?.state === WAITING && session()?.user?.actor_kind === 'agent') { grown(`page ${cardShape(doc)}`); return room; }  // R10-CARD-3
      if (!UUID.test(id) || doc?.state !== WAITING || doc?.permissions?.can_review !== true) {
        grown(`page ${cardShape(doc)}`);
        return `${cardMarkup(doc)}${room}`;
      }
      state.keeps += 1;
      // R9-CARD-2, R9-CARD-4: drawn anew after the person's act, what they typed comes with it - and what the card said,
      // after its own act
      const fresh = { drawn: doc, keep: state.keeps, ...(carry ? { typed: memo?.typed, why: 'changed', status: memo?.ended ? memo.status : '' } : {}),
        // D652 (1): its act in flight keeps it out of use, drawn anew after a route too (R11-CARD-1), its date (R12-CARD-2)
        ...(memo?.busy ? { busy: true, status: memo.status, sent: memo.sent, typed: memo.typed, why: 'drawn', act: memo.act } : {}) };
      state.cards.set(id, fresh);
      grown(`card ${cardShape(doc)}`);
      return cardMarkup(doc, drew(fresh, inPlace));
    }

    // D817 (A): what stood as a route to a document begins (app.js asks before it writes anything) - the first draw of
    // that document's page keeps its controls that fill or send from it
    function routeBefore() {
      // ... narrowed by the lead's D822: the one control the route was pressed on - the point of the pointer press whose
      // link or button names this route - within REACH; none when no pointer press made it (a key, Back, a script) -
      // with KEPT px around it (the lead's D827 (D), R18-CARD-1: a slow double tap's second tap lands a finger's width
      // off the first, 4-12 px, where Chromium's touch adjustment would take a control within REACH of that point)
      const at = state.point;
      state.point = null;
      const pressed = at && (at.to === address?.hash || (at.open && `#doc/${at.open}` === address?.hash));
      state.routeStood = pressed ? [{ kind: 'route', box: { left: at.x - KEPT, top: at.y - KEPT, right: at.x + 1 + KEPT,
        bottom: at.y + 1 + KEPT } }] : [];
    }
    const KEPT = 12;  // measured: the least margin past which second taps moved 4-12 px meet nothing (11 px: a 1 px scan's did)

    // A card's memory as it is drawn into the page once more: the drawing's number and time, and whether the page drew
    // it anew where it (or what stood in its place) was shown - a page-made redraw - or a route drew it (D813 (4))
    function drew(memo, redrawn) {
      state.draws += 1;
      state.presses = [];  // a press begun on an earlier drawing never ends on this one (D836 (B))
      // its box drawn empty (but while its act goes): nothing picked, filled or entered in it yet - no date a chip filled
      // there, nor when (D817 (B), (C): a drawing's own)
      return Object.assign(memo, { draw: state.draws, drawnAt: nowMs(), redrawn: redrawn === true, pick: null, fill: null, entered: null,
        filled: new Map(), filledAt: null });
    }

    // D813 (3): every control shown on the document page, with its kind - the card's act (a reading's date, the person's
    // own, Code it, Don't code it, Read again), its box, the page's own act (data-action), or the control itself - and its
    // place on the screen
    // ... and the live copy's link drawn in Bring it back's place, kept as they are: a slow double tap's second tap
    // (detail 1) never follows it (the lead's D840 (C), R20-CARD-2)
    const SENDS = new Set(['pick', 'own', 'code', 'skip', 'again', 'back', 'stop', 'resume', 'retry', 'needCopy']);
    function standing() {
      return (view.all?.('#main button, #main input, #main select, #main textarea, #main a[href]') || []).map(el => {
        const act = text(el.getAttribute('data-card'));
        const kind = act === 'pick' && el.getAttribute('data-chosen') === 'own' ? 'own' : act || (el.id === 'needDate' ? 'box' : '')
          || text(el.getAttribute('data-action')) || el.id || el.tagName;
        return { kind, box: el.getBoundingClientRect() };
      }).filter(item => item.box.width > 0 && item.box.height > 0);
    }

    // D813 (3), D817 (A): once a draw of a bulk document's page has landed, the room above the card's controls - or below
    // what the page drew in the card's place - grown until no control below it that fills or sends stands within REACH of
    // where a control of another kind stood on the screen a moment before (``stood``; a control off the screen took no
    // press). Grown from what stood at this draw alone: from nothing where what the page draws there changed (``shape``:
    // the card, the refusal said in its place, the reading or coding page - each as the document stands), from the height
    // kept while it is drawn again unchanged (a poll's redraw moves nothing) - never added up round after round. So the
    // room is never taller than the screen and the controls it moves (they stop once below the screen's foot); kept while
    // the person stays on the document's page
    const REACH = 16;  // a finger's reach: Chromium's touch adjustment takes a control up to 16 px from a tap
    function grow(id, stood, shape) {
      const room = view.find?.(`[data-room="${id}"]`);
      if (!room?.style) return;
      const screen = view.size?.() || null;
      const clip = box => (screen ? { left: Math.max(0, box.left), top: Math.max(0, box.top), right: Math.min(screen.width, box.right),
        bottom: Math.min(screen.height, box.bottom) } : box);
      const old = stood.map(item => ({ kind: item.kind, box: clip(item.box) })).filter(item => item.box.right > item.box.left && item.box.bottom > item.box.top);
      const kept = state.rooms.get(id);
      let height = kept?.shape === shape ? kept.height : 0;
      for (let n = 0; n < 8; n += 1) {
        room.style.height = `${height}px`;
        room.toggleAttribute?.('data-grown', height > 0);  // in the flow once grown: empty, it takes no place (bulk.css)
        const below = room.getBoundingClientRect().bottom - 1;
        // for each control below that fills or sends and each of another kind that stood across from it: the distances
        // down at which it would stand within reach - the least distance in none of them
        const spans = standing().filter(item => SENDS.has(item.kind) && item.box.top >= below).flatMap(item => old
          .filter(was => was.kind !== item.kind && Math.min(item.box.right, was.box.right + REACH) > Math.max(item.box.left, was.box.left - REACH))
          .map(was => [was.box.top - REACH - item.box.bottom, was.box.bottom + REACH - item.box.top]));
        let push = 0;
        for (let moved = true; moved;) {
          moved = false;
          for (const [low, high] of spans) if (push > low && push < high) { push = high; moved = true; }
        }
        if (push <= 0) break;
        height += Math.ceil(push);
      }
      state.rooms.set(id, { height, shape });
    }

    // The lead's D836 (B), R19-REC-2: every press heard, in the order it began (state.presses) - its beginning (onDown: a
    // pointerdown of the main button, or Enter's or Space's keydown on a button), its pointer (pointerId and kind), the
    // writes of Code it's words the page had made then and whether a frame had shown the last of them (D820 (2), D836
    // (A)), the focus moved first (D827 (B)), its mousedown's detail, and the input that ends it (a pointerup, Enter's
    // keydown, Space's keyup: onInput) - each tied to its own press, never the last one heard: behind a long task Chromium
    // dispatches two taps' pointer events before the first tap's click (measured, REPAIR-19.md). Each click takes the
    // oldest press of its own pointer (takePress) - so an abandoned press's input never counts for a later click: a press
    // whose own end makes no click (pointercancel - a touch turned into a scroll -, contextmenu - a long press) is put
    // away by it (onCancel), a pointer's earlier press by its next one, an older press of the kind by the click a later
    // one makes, and every press by a key that makes no click or by a draw of the card (drew)
    const KEYS = ['Enter', ' '];
    const pressFor = (event, pointer) => event?.target?.closest?.('button') || (pointer ? event?.target : null) || null;
    const idOf = event => (typeof event?.pointerId === 'number' ? event.pointerId : undefined);
    const own = (press, id) => id === undefined || press.id === undefined || press.id === id;
    // a press of the mouse, or of a pointer that named no kind - a screen reader's activation fires the mouse's events
    // (measured: REPAIR-18.md), a touch's or a pen's never (the lead's D840 (B), R20-REC-3)
    const ofMouse = press => press.pointer && press.kind !== 'touch' && press.kind !== 'pen';
    function onInput(event) {
      const type = event?.type;
      if (type === 'keydown' && !(KEYS.includes(event.key) && pressFor(event, false))) { state.presses = []; return; }  // a key that makes no click
      if (type === 'keydown' ? event.key !== 'Enter' : type === 'keyup' ? event.key !== ' ' : type !== 'pointerup') return;
      const pointer = type === 'pointerup';
      const input = { type: text(type), target: event?.target?.closest?.('button') || event?.target?.closest?.('input') || event?.target || null,
        pointer: text(event?.pointerType), repeat: event?.repeat === true };
      const id = idOf(event);
      // its own press, waiting for this input: a pointer's by its pointerId, else the oldest still able to make a click (an
      // ended one - a long press's - when no other waits); Enter's the newest (its own keydown)
      const list = state.presses.filter(press => press.pointer === pointer && !press.input && (pointer ? own(press, id)
        : press.key === event.key && press.target === input.target));
      const press = pointer ? list.find(each => id !== undefined && each.id === id) || list.find(each => !each.ended) || list[0] : list.at(-1);
      if (press) press.input = input;
      else state.presses.push({ begun: false, pointer, id, kind: pointer ? text(event?.pointerType) : '', key: pointer ? '' : event.key, input });
    }

    // Where a press begins - its pointerdown, or Enter's or Space's keydown on a button (D820 (2)) - with how many writes
    // of Code it's words the page had made then and whether a painted frame had shown the last of them (D836 (A)); D822:
    // a pointer press's point, and the route its link or button names
    function onDown(event) {
      const key = event?.type === 'keydown';
      const target = pressFor(event, !key);
      if (key && !(KEYS.includes(event.key) && target)) state.presses = [];  // a key that makes no click
      // a pointer's main button (another makes no click: auxclick); a key's keydown - but a held Space's auto-repeats,
      // which begin no press: it is one press, its keyup its input (the lead's D840 (A), R20-REC-1)
      else if (key ? !(event.key === ' ' && event.repeat === true) : !(Number(event?.button) > 0)) {
        const id = key ? undefined : idOf(event);
        if (id !== undefined) state.presses = state.presses.filter(press => !(press.pointer && press.id === id));  // its last never clicked
        const press = { begun: true, pointer: !key, id, kind: key ? '' : text(event?.pointerType), key: key ? event.key : '', target,
          wrote: state.wrote, unpainted: state.painted !== state.wrote, input: null };
        state.presses.push(Object.assign(press, { bare: ofMouse(press) && state.bare === target }));
      }
      state.bare = null;
      const named = key ? null : event?.target?.closest?.('a[href]') || event?.target?.closest?.('[data-open]');
      state.point = key ? null : { x: Number(event?.clientX) || 0, y: Number(event?.clientY) || 0, to: text(named?.getAttribute?.('href')),
        open: text(named?.getAttribute?.('data-open')) };
    }
    // ... a press whose own end makes no click: a touch turned into a scroll (pointercancel), a long press (contextmenu) -
    // kept as ended, so its pointerup (a long press's comes) ends with it, never counts for a click (with no pointerId: the
    // newest pointer press with no input yet)
    function onCancel(event) {
      const id = idOf(event);
      const live = state.presses.filter(press => press.pointer && !press.ended && (id === undefined ? !press.input : press.id === id));
      const press = id === undefined ? live.at(-1) : live[0];
      if (press) press.ended = true;
    }
    // ... and the press a click ends: the oldest of its own pointer (a click carries its pointerId: a mouse's 1, each touch
    // contact its own, a screen reader's 1 - measured), of the kind its pointerType names (a key's or a script's: '',
    // pointerId -1; none: by its detail); every older one of that kind is put away - it never became a click
    function takePress(event) {
      const named = ['mouse', 'pen', 'touch'].includes(event?.pointerType);
      const pointer = named || (event?.pointerType !== '' && (Number(event?.detail) || 0) > 0);
      const id = named ? idOf(event) : undefined;
      const kind = press => press.pointer === pointer && (!named || !press.kind || press.kind === event.pointerType);
      const at = state.presses.findIndex(press => kind(press) && !press.ended && own(press, id));
      const press = at < 0 ? null : state.presses[at];
      if (press) state.presses = state.presses.filter((each, n) => n > at || (n < at && !kind(each)));
      return press;
    }

    // The lead's D827 (B): the control the focus moved to while no press of the mouse had begun (a screen reader's
    // activation moves it first, then fires its pointer events - measured, REPAIR-18.md), and the mouse's press's mousedown
    // detail - a touch's or a pen's waiting press (two fingers that made no click, a finger resting) takes neither and
    // stops neither, and is never bare (the lead's D840 (B), R20-REC-3)
    function onFocusIn(event) {
      state.bare = state.presses.some(press => ofMouse(press) && press.begun && !press.ended) ? null : event?.target?.closest?.('button') || null;
    }
    function onMouseDown(event) {
      const target = event?.target?.closest?.('button') || event?.target;
      const press = state.presses.find(each => ofMouse(each) && each.begun && !each.ended && each.detail === undefined && each.target === target);
      if (press) press.detail = Number(event.detail) || 0;
    }

    // The record of a press of the card's act (``button``: Code it, Don't code it, Read again - D813 (4), D817 (G)) on
    // ``card``: the drawing it is sent from and the one a date entered the box in, the time since the page last drew the
    // card anew (null: a route drew it) and since a chip filled the box on this drawing (null: none did - D817 (C)), the
    // input heard before this click (``heard``: used up by it) when it pressed this very button and its kind agrees with
    // the click - else a click, an assistive technology's or a script's - its repeat flag, and the button's own text
    function pressOf(card, memo, event, button, heard, down) {
      const at = nowMs();
      // the lead's D827 (B), R18-REC-2: an assistive technology's activation - its mousedown of detail 0, or, none heard,
      // the focus moved to the control before its pointerdown - is a click with no pointer, whatever pointer events it
      // fired (a real pointer's mousedown carries detail 1)
      const assist = down?.target === button && down.pointer && (down.detail === 0 || (down.bare && down.detail === undefined));
      const input = !assist && heard?.target === button && (heard.type === 'pointerup') === ((event?.detail || 0) > 0) ? heard : null;
      return { drawn: Number(card.getAttribute('data-draw')) || 0, entered: Number.isInteger(memo.entered) ? memo.entered : null,
        since_redraw_ms: memo.redrawn === true && Number.isFinite(memo.drawnAt) ? Math.max(0, Math.round(at - memo.drawnAt)) : null,
        since_fill_ms: Number.isFinite(memo.filledAt) ? Math.max(0, Math.round(at - memo.filledAt)) : null,
        event: input ? input.type : 'click', pointer: input?.type === 'pointerup' && ['mouse', 'touch', 'pen'].includes(input.pointer) ? input.pointer : '',
        repeat: Boolean(input?.repeat), text: text(button?.textContent) };
    }

    // Code it's words written only when they change - never replaced under a press with the same words (D817 (D)) - by
    // the page's own record of them (data-day, the date they name), never by what stands there: words a translator
    // rewrote are never written over under a press (the lead's D820 (3)); each write counted (D820 (2)) and unpainted
    // until a frame has been painted after it - the frame's requestAnimationFrame, then a task (the lead's D836 (A),
    // R19-REC-1: behind a long task Chromium dispatches a queued press after the write and before any frame shows it -
    // measured, REPAIR-19.md; a press beginning while they are unpainted is void, as one written under is)
    function label(code, day) {
      const named = dayText(day) ? day : '';
      if (!code || code.getAttribute('data-day') === named) return;
      code.setAttribute('data-day', named);
      code.textContent = codeText(dayText(named));
      const at = (state.wrote += 1);
      const shown = () => { if (state.painted < at) state.painted = at; };
      if (typeof frame !== 'function') shown();
      else frame(() => (typeof setTimer === 'function' ? setTimer(shown, 0) : shown()));
    }

    // The card's act (``kind``: 'code', 'skip', 'again'): one at a time, every control of the card out of use until the
    // server answers - the focus on one led to the card's status place - its outcome said there, whole, in the act's own
    // words; a document whose state moved on is read again by the page, which draws it as it now stands
    async function cardAct(card, kind, event, heard = null, down = null) {
      const id = card.getAttribute('data-date-card');
      const memo = state.cards.get(id) || {};
      if (memo.busy || !UUID.test(text(id))) return undefined;
      // R14-CARD-4: its own mark, carried by a card drawn anew while it goes; a card drawn after it (a route back) is not its
      const act = {};
      memo.act = act;
      const mine = () => state.cards.get(id)?.act === act;
      // the card as the page shows it now, while it is this act's (a poll, a route: drawn anew from its memory)
      const now = () => (card.isConnected === false ? (mine() && view.find?.(`[data-date-card="${id}"]`)) || card : card);
      const controls = () => ['button', 'input'].flatMap(selector => [...now().querySelectorAll(selector)]);
      // its memory, and that of the card drawn anew meanwhile for it (R11-CARD-1)
      const memos = () => new Set([memo, ...(mine() ? [state.cards.get(id)] : [])]);
      // (the translation sentence's room - fixed, in the Tab order - given up once the place says anything else: the
      // lead's D840 (C), R20-PAGEMERGE-4)
      const tell = words => {
        for (const each of memos()) each.status = words;
        const status = now().querySelector('#needStatus');
        if (status) status.textContent = words;
        if (status && words !== LOST_TEXT) { status.removeAttribute?.('data-lost'); status.setAttribute?.('tabindex', '-1'); }
      };
      const box = card.querySelector('#needDate');
      // the box's whole date is sent, never kept as typed (D652 (3); R11S-2; D809)
      const date = boxDay(box?.value);
      state.cards.set(id, memo);
      const code = card.querySelector('#needCode');
      const draw = Number(card.getAttribute('data-draw')) || null;
      if (kind === 'code' && (!date || date > localDay(nowMs()))) {
        // nothing sent: said in words right for the card - a future date in the server's own (D813 (5)) - their room
        // kept, the focus put in the box (D799; D809 (3)); Code it naming no date
        label(code, '');
        tell(date ? FUTURE_TEXT : emptyWords(card));
        card.querySelector('#needStatus')?.setAttribute?.('data-said', '');
        box?.focus?.({ preventScroll: true });
        return undefined;
      }
      // D820 (2): Code it's words written between this press's pointerdown or key and its click (D817 (E)'s relabel at an
      // earlier click, a chip's fill, the person's input) - or, the lead's D836 (A), the press began before a painted frame
      // had shown the last write (a press queued behind a long task: heard after the write, made before it) - a press void
      const voided = kind === 'code' && down?.target === code && (down.wrote !== state.wrote || down.unpainted === true);
      if (kind === 'code' && !voided && text(code?.textContent) !== codeText(dayText(code?.getAttribute('data-day')))) {
        // D820 (3): Code it's words are not the page's own last-written words - something rewrote them, usually a page
        // translation: nothing sent, said so in a room of its own (bulk.css), its words never written over
        tell(LOST_TEXT);
        card.querySelector('#needStatus')?.setAttribute?.('data-lost', '');
        // ... in the Tab order, so the keys reach and scroll its fixed room - a translator's longer words may outgrow it,
        // the way on last (the lead's D836 (C), R19-PAGEMERGE-4); a status place, heard whole by a screen reader
        card.querySelector('#needStatus')?.setAttribute?.('tabindex', '0');
        return undefined;
      }
      if (kind === 'code' && (voided || text(code?.textContent) !== codeText(dayText(date)) || memo.entered !== draw)) {
        // D817 (E): Code it's words do not name the box's date, or the page heard it enter no box of this drawing (local
        // midnight passed since the words were written; a fill the page did not hear): nothing sent - Code it names the
        // date, entered on this drawing as named, the card says to check it and press again, the focus in the box
        label(code, date);
        memo.entered = draw;
        tell(staleText(dayText(date)));
        card.querySelector('#needStatus')?.setAttribute?.('data-said', '');
        box?.focus?.({ preventScroll: true });
        return undefined;
      }
      // how the date was chosen, recorded by the server (D809 (3)), and the record of every act's press (D813 (4), D817
      // (G): Don't code it's and Read again's too - the quiet time's evidence)
      const chosen = memo.pick?.date === date ? memo.pick.chosen : 'typed';
      const press = pressOf(card, memo, event, card.querySelector({ code: '#needCode', skip: '#needSkip', again: '#needAgain', back: '#needBack' }[kind]), heard, down);
      // R10A-2: what it was drawn from - refused if the document changed under it since (D643)
      const seen = isObject(memo.drawn?.date_read) ? { seen: memo.drawn.date_read } : {};
      const items = [kind === 'code' ? { id, service_date: date, chosen, press, ...seen } : kind === 'skip' ? { id, leave_out: true, press, ...seen }
        : kind === 'back' ? { id, bring_back: true, press, ...seen } : { id, read_again: true, press, ...seen }];
      if (controls().includes(active())) card.querySelector('#needStatus')?.focus?.({ preventScroll: true });
      // D643: the room its late words take, given at the press
      card.querySelector('#needStatus')?.setAttribute?.('data-wait', '');
      memo.sent = kind === 'code' ? date : undefined;
      memo.busy = true;
      for (const el of controls()) el.disabled = true;
      tell(ACTS[kind].sending);
      const answer = await within(state.registry.api(DATES_URL, { method: 'POST', json: { items } }), ACT_MS);
      for (const each of memos()) Object.assign(each, { busy: false, sent: undefined });
      const result = answer.status === 200 ? readResults(answer.body).get(id) : null;
      // its document read again only while the page shows the card: another document's page is not its to draw (R11A-1)
      const shown = Boolean(view.find?.(`[data-date-card="${id}"]`)), here = shown && typeof state.registry.refresh === 'function';
      const said = answer.status === 200 ? (result ? result.text : UNKNOWN_TEXT) : failureText(kind, answer, !shown);  // R14-PAGE-3
      tell(said);
      // D827 (E), R18-PAGEMERGE-3 (b): a bring-back refused for a live copy of its file links that document
      const told = result?.copy && now().querySelector('#needStatus');
      if (told) told.innerHTML = `${escapeHtml(said)} <a href="${escapeHtml(result.copy)}">${escapeHtml(COPY_LINK)}</a>`;
      if (result?.waits) for (const each of memos()) each.note = `${ACTS[kind].failed} ${NO_LONGER_WAITS}`;
      // (R12-CARD-2) a card drawn anew meanwhile is put in use with an empty box (D809 (1))
      const restBox = now().querySelector?.('#needDate');
      if (now() !== card && restBox) {
        restBox.value = '';
        showBox(now(), null, '');
      }
      // R13-PAGE-1: its card not on the page, its end is said where the person is, its document named - with any other
      // said there within the toast's time (R14-PAGE-2)
      if (!shown) {
        const at = nowMs();
        state.away = [...(state.away || []).filter(item => at - item.at < AWAY_MS), { at, words: `${text(memo.drawn?.title) || 'A document'}: ${said}` }];
        state.registry.toast(state.away.map(item => item.words).join(' '));
      }
      if (result && (result.outcome !== 'refused' || result.changed)) for (const each of memos()) each.ended = true;
      if (result && (result.outcome !== 'refused' || result.changed) && here) {
        // the person's own act: the page draws the document as it now stands - its controls out of use until that read
        // has drawn it anew, nothing drawn under typing (D637; R13-CARD-1), or ACT_MS has passed: in use, said changed
        const drawn = now();
        await within(state.registry.refresh(result.changed ? { force: true } : undefined), ACT_MS);  // R10A-3
        if (now() === drawn && drawn.isConnected !== false) cardNews(null, 'gone');
        // the card gone with the state it was for: the focus never left on the page's body (D612's first principle) - on
        // the refusal said in its place (R14-PAGE-1)
        const gone = now().isConnected === false;
        const note = view.find?.(`[data-date-note="${id}"]`);
        if (gone && (!active() || active() === view.body?.())) (note || view.main?.())?.focus?.({ preventScroll: true });
      }
      for (const el of controls()) el.disabled = false;
      if (answer.status === -1 && here) {
        // R9-CARD-4, R10-CARD-1: a late answer reads the document again as a poll does - the card never drawn anew
        await state.registry.refresh({ poll: true });
      }
      return answer;
    }

    // What the box holds, shown: its chip pressed, Code it naming the date, the empty-box words cleared once met (D809)
    function showBox(card, button, day) {
      for (const chip of card.querySelectorAll('[data-card="pick"]')) chip.setAttribute('aria-pressed', String(chip === button));
      // Code it names a date it sends - never one later than today (D813 (5)) - its words written only when they change
      label(card.querySelector('#needCode'), day > localDay(nowMs()) ? '' : day);
      const memo = state.cards.get(text(card.getAttribute('data-date-card')));
      const status = card.querySelector('#needStatus');
      if (day && memo && [...EMPTY_WORDS, FUTURE_TEXT].includes(memo.status)) {
        memo.status = '';
        if (status) status.textContent = '';
      }
    }

    // D643: a read that is not the person's act draws nothing on the document page - app.js tells it here, said in the
    // card's own place; the card is never drawn anew, and its next press meets the server's own answer
    function cardNews(doc, kind) {
      const card = view.find?.('[data-date-card]');
      const id = text(card?.getAttribute?.('data-date-card'));
      const memo = state.cards.get(id);
      // a failed read says nothing newer than what is said (R10A-1)
      if (!memo || (doc && text(doc.id) !== id) || (kind === 'offline' && memo.news)) return;
      memo.news = kind === 'outdated' ? NEWS_OUTDATED : kind === 'offline' ? CARD_OFFLINE
        : kind === 'gone' || (doc && cardShape(doc) !== cardShape(memo.drawn)) ? CARD_CHANGED : '';
      const place = card.querySelector('#needNews');
      if (place && place.textContent !== memo.news) place.textContent = memo.news;
    }

    // A press inside a card (a document's own, by its id): one of its four acts, never another control's
    function onCard(event, heard = null, down = null) {
      const card = event.target?.closest?.('[data-date-card]');
      const id = text(card?.getAttribute?.('data-date-card'));
      const button = UUID.test(id) ? event.target.closest('[data-card]') : null;
      const action = text(button?.getAttribute?.('data-card'));
      if (!button || !['pick', 'code', 'skip', 'again', 'back'].includes(action)) return false;
      if (button.disabled) return true;
      // the second (or third) click of one gesture - a double click - is not a choice of its own (the house's rule, as
      // app.js's exports and billing.js have it: the lead's D799) - the focus its press took put back in the box (D809 (4))
      if (event.detail > 1) {
        const box = card.querySelector('#needDate');
        if (action === 'code' && box && !box.disabled && !boxDay(box.value)) box.focus?.({ preventScroll: true });
        return true;
      }
      if (action === 'pick') {
        const box = card.querySelector('#needDate');
        const date = button.getAttribute('data-date');
        if (box && dayText(date)) {  // in place - shown and said (D809 (1)), the focus left on the chip pressed (D813 (2))
          const before = boxDay(box.value);
          const own = button.getAttribute('data-chosen') === 'own';
          box.value = own ? text(button.getAttribute('data-typed')) : boxText(date);  // the person's own exactly as typed
          const memo = state.cards.get(id) || {};
          memo.pick = { date, chosen: text(button.getAttribute('data-chosen')) || 'reading' };
          memo.fill = own ? null : box.value;  // a reading's date in the box: never the person's typing (D813 (2))
          memo.entered = Number(card.getAttribute('data-draw')) || null;  // D813 (4)
          // the date this chip filled on this drawing, and when: its own whenever the box holds it again (D817 (B), (C))
          (memo.filled ||= new Map()).set(date, memo.pick.chosen);
          memo.filledAt = nowMs();
          state.cards.set(id, memo);
          showBox(card, button, date);
          const live = card.querySelector('#needSaid');
          if (live) live.textContent = before && before !== date ? dateChangedText(dayText(before), dayText(date)) : dateSetText(dayText(date));
          if (active() !== button) button.focus?.({ preventScroll: true });
        }
      } else cardAct(card, action, event, heard, down);
      return true;
    }

    function onClick(event) {
      // the press this click ends - its input heard (D813 (4)) and where it began (D820 (2)) - used up by it, whatever it
      // presses: it counts for this click alone (the lead's D817 (C), D836 (B): the oldest press of its own pointer)
      const press = takePress(event);
      const heard = press?.input || null;
      const down = press?.begun ? press : null;
      if (onCard(event, heard, down)) return;
      if (!shown() || !state.slot.contains?.(event.target)) return;
      const button = event.target.closest?.('[data-bulk]');
      if (!button || button.disabled) return;  // a control out of use is never pressed (D621's fifth principle)
      const m = ui();
      const action = button.getAttribute('data-bulk');
      if (action === 'upload') upload();
      else if (action === 'stop') {
        // Stop after this file: put out of use in place and said - nothing drawn (D626 (A)), the focus led to the status
        // place first (the first principle)
        if (m.busy && !m.stopAsked) {
          m.stopAsked = true;
          if (active() === button) find('#bulkStatus')?.focus?.({ preventScroll: true });
          button.disabled = true;
          say(m, STOPPING_TEXT);
        }
      } else if (action === 'retry') retry();
      else if (action === 'again') uploadAgain();
      else if (action === 'stopreads') stopReads();
      else if (action === 'stopbatch') stopBatch(button.getAttribute('data-batch'));
      else if (action === 'stopfile') stopFile(button.getAttribute('data-index'));
      else if ((action === 'clear' || action === 'forget') && !m.busy && !state.act) {
        forget();
        const left = { practice: m.practice, canReview: m.canReview, billing: m.billing, going: m.going, need: m.need,
          status: m.status, news: m.news, running: m.running, limit: m.limit };
        state.ui = Object.assign(freshUi(), left);
        draw('top');
      } else if (action === 'show') show();
    }

    function onChange(event) {
      const target = event.target;
      if (target?.id === 'needDate') {  // a card's date box: the person's own typing (D809 (1))
        // ... its input alone: its change (its blur, an Enter in it) writes nothing - Code it's words come from the person's
        // input, a chip, a page draw or D817 (E)'s relabel, never as a press takes the focus (the lead's D827 (A),
        // R18-REC-1: a screen reader's activation moves the focus before its pointerdown)
        if (event.type === 'change') return;
        const card = target.closest?.('[data-date-card]');
        if (card) {
          const memo = state.cards.get(card.getAttribute('data-date-card')) || {};
          const day = boxDay(target.value);
          if (!text(target.value).trim()) memo.fill = null;  // emptied by the person: what they type next is theirs alone
          // a whole date a chip filled on this drawing is that chip's, however it came back - Undo, Redo, edited back, its
          // digits typed again: its choice, shown pressed, never the person's typing (the lead's D817 (B))
          const chip = day ? memo.filled?.get(day) : undefined;
          memo.pick = chip ? { date: day, chosen: chip } : null;
          if (chip && chip !== 'own') memo.fill = target.value;  // a reading's date in the box again
          if (day && !chip && !memo.fill) memo.typed = { text: target.value, day };  // a whole date they typed, as typed (D813 (2))
          memo.entered = day ? Number(card.getAttribute('data-draw')) || null : null;  // D813 (4)
          state.cards.set(card.getAttribute('data-date-card'), memo);
          showBox(card, chip ? [...card.querySelectorAll('[data-card="pick"]')].find(el => el.getAttribute('data-date') === day
            && el.getAttribute('data-chosen') === chip) || null : null, day);
        }
        return;
      }
      if (!shown() || !state.slot.contains?.(target) || target.disabled) return;
      const m = ui();
      if (target.id === 'bulkFiles') {
        chooseFiles(target.files);
        if (!m.entries.length && 'value' in target) target.value = '';  // none taken: the same files can be chosen again
      }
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
      }
    }

    function onDrop(event) {
      if (!shown() || !event.target.closest?.('.bulk-drop')) return;
      event.preventDefault?.();
      // files dropped while an act goes are not taken: said once while it goes, and once it has been answered (my own
      // attack on repair 6, R6A-1; REFUTE-7's R7-PAGE-5)
      if (state.act) { state.dropped = true; showStatus(ui()); return; }
      if (!ui().busy && !ui().started) chooseFiles(event.dataTransfer?.files);
    }

    // A control kept in use only while it held the focus (the first principle) is out of use once the focus leaves it,
    // whether or not a read comes after (REFUTE-7's R7-PAGE-8)
    function onFocusOut(event) {
      if (shown() && state.slot.contains?.(event.target)) applyUse(ui(), event.relatedTarget || null);
    }

    function start(page) {
      if (!state.registry) return false;
      if (!state.registered) {
        state.registered = state.registry.registerView(VIEW, { title: VIEW_TITLE, render: renderView }) === true;
        // the document page's own part: a bulk document's date (the lead's D630)
        if (typeof state.registry.part === 'function') state.registry.part(cardPart, cardNews, routeBefore);
      }
      if (page && typeof page.addEventListener === 'function') {
        page.addEventListener('click', onClick);
        page.addEventListener('change', onChange);
        page.addEventListener('input', event => { if (event.target?.id === 'needDate') onChange(event); });
        page.addEventListener('drop', onDrop);
        page.addEventListener('dragover', event => { if (event.target.closest?.('.bulk-drop')) event.preventDefault?.(); });
        page.addEventListener('focusout', onFocusOut);
        // D820 (2), D822: where a press begins - heard before its input (D836 (B): a keydown's press, then its input)
        for (const type of ['pointerdown', 'keydown']) page.addEventListener(type, onDown, true);
        // D813 (4): the input that presses a control, heard before its click
        for (const type of ['pointerup', 'keydown', 'keyup']) page.addEventListener(type, onInput, true);
        // D836 (B): a press whose own end makes no click
        for (const type of ['pointercancel', 'contextmenu']) page.addEventListener(type, onCancel, true);
        // D827 (B): the focus moved first, a mousedown's detail
        page.addEventListener('focusin', onFocusIn, true);
        page.addEventListener('mousedown', onMouseDown, true);
      }
      return true;
    }

    return { state, start, renderView, refresh, upload, retry, uploadAgain, stopReads, stopBatch, stopFile, show,
      chooseFiles, onClick, onChange, onDrop, onFocusOut, onInput, onDown, onCancel, onFocusIn, onMouseDown, cardPart, cardAct, routeBefore };
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
      escapeHtml, dayText, sizeText, newKey, fingerprint, pickFiles, uploadForm, batchRecord, readRecord, outcome,
      summaryText, readRow, readList, reasonText, needText, entryWords, entryMarkup, batchMarkup, batchListMarkup,
      actionsMarkup, batchUse, BATCH_BUTTONS, restoredText, chooserMarkup, missingMarkup, settingsMarkup, viewMarkup, readResults,
      confirmedText, billingText, controlKey, createBulk, isRegistry, freshUi, cardMarkup, backMarkup, sourceMarkup, fileStops,
      LOST_TEXT, BACK_TITLE, BACK_TEXT,
      VIEW, VIEW_TITLE, UPLOAD_URL, LIST_URL, DATES_URL, KEPT_FILES, MAX_BYTES, POLL_MS, PACE_MS, STORE_KEY, STORE_MS,
      REASONS, NOT_READ_TEXT, PDF_ONLY, TOO_LARGE, tooManyText, LIMIT_UNKNOWN, RUNNING_TEXT, OWN_WAIT_TEXT, introText, INTRO, EMPTY, STOP_WHY, EARLIER_WHY, STOPPING_TEXT, ALREADY_TEXT,
      READ_ONLY, NOT_ATTESTED, NONE_CHOSEN, FORGET_TEXT, SHOW_TEXT, AGAIN_TEXT, STOP_READS_TEXT, LIST_OFFLINE,
      LIST_FAILED, NEWS_OUTDATED, OTHER_PRACTICE, OTHER_PRACTICE_BUSY, OTHER_KEPT, NOT_MATCHED_TEXT, AGAIN_NOTE,
      CHECK_NOTE, SOURCES, READS, topMarkup, topParts, toSend, goingMarkup, goingName, goingCounts, RESULT_WORDS, ACT_MS,
      UPLOAD_MS, ACTS, GOING_ENDED, GOING_NEW, DROP_WAIT, DROP_AFTER, OPEN_TEXT, GONE_TEXT, outcomeText, failureText,
      statusMarkup, NEED_TILE, CARD_TITLE, CARD_DATE_TEXT, CARD_DATE_ONLY, CARD_DATE_OWN, ownText, FUTURE_TEXT, localDay, boxDay, boxText, codeText,
      UNKNOWN_TEXT, WAITING_WORDS, overText, LIMIT_WHY, notTakenText,
      stem, stopTaken, LATE_TEXT, CARD_CHANGED, CARD_OFFLINE, gated, cardShape,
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
      frame: fn => window.requestAnimationFrame(fn),
      screen: { active: () => document.activeElement, body: () => document.body, main: () => document.getElementById('main'),
        find: selector => document.querySelector(selector), all: selector => [...document.querySelectorAll(selector)],
        size: () => ({ width: window.innerWidth, height: window.innerHeight }) } }).start(document);
  }
}
