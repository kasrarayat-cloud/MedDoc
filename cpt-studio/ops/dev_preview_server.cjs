'use strict';
// Local visual-check server for the CPT Studio customer page. NOT used in production.
//
// Serves studio/templates/studio/*.html rendered as plain HTML (only the template tags those files use are supported;
// anything else fails loudly), the files in studio/static/studio/ (the PDF library's as its manifest lists them, with
// exactly the headers the site sends for them, its own policy included), and a
// mock of the customer JSON API (client contract customer-2026-12-16) backed by the hand-made customer fixtures in
// tests/fixtures/customer/. Binds 127.0.0.1 on the port given as --port=N, else on the first free port in 9170-9179.
// A decision names the coding review the page shows and a line of it, as the server takes it ({round, line, code,
// action, acknowledgement, note}, and for an Undo the decision it undoes: {..., decision}): a round that is not the
// document's latest finished one, a line it does not have, a code that is not that line's, or an Undo naming another
// decision than the line's current one is answered 409 with the server's sentence (decisionAnswer). A download names
// the coding review the page shows ({kind, fmt, round}: a draft or approved pdf, or the approved report's xlsx, D437):
// another round is answered 409 the same way (reportAnswer). A PDF download is a one-page synthetic PDF made here, and an
// Excel download a workbook laid out as the server's first sheet (previewWorkbook) - neither is the server's report.
//
// Request headers understood by the mock: "X-Preview-Session: agent" serves the agent session;
// "X-Preview-Encounters: empty" serves an empty document list, and "X-Preview-Encounters: <n>" a synthetic practice of n
// documents made from the fixtures' rows (up to 20,000; its documents open no review: 404).
// A new upload answers 201 with the reading fixture's id and plays it forward on each read of the document: reading,
// then checking, then questions for you; sending answers plays a second coding review forward to ready for approval.
// The same client_key from the same session answers with the same id and creates nothing. A retry the document offers
// (the failed fixture's Retry, the earlier review's Review again) plays that document forward the same way. Every other
// change (decisions, stop, resume, downloads) answers as the real server does on success and never changes a fixture.
// The original document of every fixture is a synthetic one made here (SYNTHETIC_DOCUMENTS): a two-page PDF, plain text
// or a Word file. GET .../original downloads it; GET .../original?view=1 serves what the page's viewer shows, inline
// and framable by this origin only: the PDF or the text, and for a Word document the PDF of its pages (as the server
// serves the PDF the coding review read) - once converted: a Word document of an earlier review, or one uploaded here
// before its second read, has no view (404). The fixtures quote these documents exactly, on the pages given
// (tests/frontend/app.test.cjs).
// POST /__preview__/reset restarts the uploads and the retried documents; POST /__preview__/outdated makes every API
// call answer 409 {"error_code": "client_outdated"} until the next reset; POST /__preview__/offline makes reads of a
// document fail (503) until the next reset, which shows the page's reconnecting line; POST /__preview__/unrecorded makes
// every view of a document (?view=1) answer 503 with the server's sentence until the next reset - the server's answer
// when the view's read record cannot be written (studio/api.py original: read_audit.NOT_RECORDED), whatever asks: the
// page's own download, a re-open with its tag, the frame it falls back to (integrated refutation round 1, failclosed-1).
// POST /__preview__/reconvert begins a later coding review of the Word fixture, as another member's answers would, that
// converts the file again (release 2, C8): its next reads play it forward (reading, checking, then the Word document's
// codes, one quoting words only the new conversion has), and from its second read - once the round has stored its own
// conversion, as the worker does before it sends anything - the view is that conversion (other bytes, another tag) and
// document.view_conversion names it; until the next reset (integrated refutation round 1, viewer-0). POST
// /__preview__/reread begins one that reads back the same stored conversion, as a clean Word file's answers round does:
// the same reads, the Word document's own codes, the same view and the same view_conversion throughout (integrated
// refutation round 2, viewer-1). A stored conversion's name is shaped as studio.customer.view_conversion_of's: a UUID
// bound to this run, the document and the conversion, never its bytes (the fixture's own for the Word fixture's).
// Release 2 (R2-1, R2-17): the shell carries the session as data-session-json - the payload GET /api/session answers
// for the same request - and POST /session/activity answers as the server answers a signed-in session (ACTIVITY),
// outside the client contract as there; the page pings it at load, so a 404 there was an error in every page.
// Release 2 (R2-19, R2-20): the lists a page at a time, as the server pages them - GET /api/encounters?list=documents|
// queue|recent[&before=<cursor>] answers {encounters, next, total}, 50 rows a page (the recent 5), newest first by
// created_at then id, the cursor '<UTC microseconds>~<id>', total on a first page of the documents or the queue, and
// opens_pdf on each row (a first file that is a PDF of at most 1 MiB, R2-16; a fixture row's own value where it has
// one); an unknown list or an unreadable cursor answers 400 with the server's sentences. POST /api/encounters/search
// {text, before} answers the rows whose text - the page's own documentRow's, release 1's rule - holds the words, 50 at a
// time, total null; blank words answer 400, words past 240 characters or holding a NUL or a lone surrogate an empty page.
// Release 2 (R2-15): a PDF view carries an ETag shaped as the server's (a quoted UUID, never a hash of the file: here an
// HMAC of this run's key, the document and its bytes), and a request whose If-None-Match names it (its weak form too,
// never '*') is answered 304 with no body, as studio.api answers the copy a page holds. A converted Word view's 200 and
// 304 name the stored conversion served at that read (X-CPT-View-Conversion, document.view_conversion's value), as
// studio.api names it (integrated refutation round 2, I2-1).
// Release 3 (ruling D-X-72; FEATURES-SPEC R3-11 to R3-16): the answers POST takes, beside answers, found ([{found_answer,
// use}]: "Use" or "Not right"), changes ([{found_answer, text}]: an earlier found answer changed in his own words), an
// answer's chosen_from (a passage chosen in a conflict, its text exactly the option's choice) and service_date (the
// corrected date, where the document offers it), a send with no typed answer included, as studio.api takes them;
// anything else is refused as the server refuses it (answersAnswer). POST /__preview__/release3 plays every upload from
// then on, until the next reset, through the answer step: reading, checking, answering (the answers looked for in the
// document), then a document with a found answer, a conflict offered as two options and a question not found, two
// diagnoses with their official-list notes and a line's pointers, and the date of service correctable; the send plays a
// second round whose earlier answers carry what he used, chose or changed. POST /__preview__/automatic begins, on that
// upload, the automatic round instead (round.automatic, the answers it used, one of them withdrawn by CPT Studio). POST
// /__preview__/hold makes a "Use" answer 409 with the hold's sentence until the next reset. Every other document, and
// every upload before /__preview__/release3, plays as release 2's (the walk's and the speed gate's documents unchanged).
// A decision may name a diagnosis line of the round shown (R3-9), decided as a code line is: its approval carries the
// session's diagnosis_acknowledgement, a code line's the acknowledgement, never the other (decisionAnswer). Every send a
// played document accepts plays one more coding review, numbered one higher than the one the page showed, as the send's
// 201 answer says - and so does the automatic round - so a second send is round 3, never round 2 again (decisions-3,
// M-Q5).
// Release 4 (lane S0's contract, J1 to J5 and section 10; lane RL): billing.js and billing.css are served as the page's
// other two files are. Billing is off - release 3's behaviour (G1): the session's billing null, and every billing route
// 404 {"error": "Not found."} - unless the request names a state with "X-Preview-Billing: <state>" (BILLING_STATES:
// prepaid, low, paused, monthly, overdue). Then the session's billing block, in GET /api/session and in the shell's
// data-session-json alike, is that state's figures, frozen here and made to add up as the server's would (the mock
// computes no figure: the page draws the server's, CONTRACT section D); GET /api/billing answers its summary and its
// ledger (the charges naming the fixtures' first documents, never the id an upload here is given), GET
// /api/billing/activity.csv its CSV; a document uploaded while a state is asked for is that practice's: once its first
// round has settled, its charge (written done) or its not-charged row (failed, stopped) leads that state's ledger and CSV
// (round 1 of lane RL, RL-r1-0-3: so the walk's billing steps run against the preview in a browser); POST
// /api/billing/funds-request and /api/billing/method answer as J4 and J5 say - an owner's 201 or 200 (the same
// client_key from the same session again answers the same request, 200, and nothing changes), a non-owner's 403, an
// amount's 400, a monthly practice's or the same method's 409 - and change no state: the next read is the state's own
// again. "X-Preview-Session: owner" serves the reviewer fixture's session as an owner's (role owner, team managed), so
// the owner's acts show; billing's can_act follows it.
// The bulk upload: bulk.js and bulk.css are served as the page's other files are. Its two routes (GET /api/bulk and
// POST /api/bulk/dates) are not played here: its view reads them only once it is shown, and the walk does not open it.

const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');

const { readAmaLine } = require('./ama_line.cjs');

const ROOT = path.resolve(__dirname, '..');
const TEMPLATES = path.join(ROOT, 'studio', 'templates', 'studio');
const STATIC = path.join(ROOT, 'studio', 'static', 'studio');
const FIXTURES = path.join(ROOT, 'tests', 'fixtures', 'customer');
const HOST = '127.0.0.1';
const PORTS = Array.from({ length: 10 }, (_, i) => 9170 + i);
const MAX_BODY = 16 * 1024 * 1024;
const MAX_ANSWER_CHARS = 2000;
const CSRF = crypto.randomBytes(16).toString('hex');
const STATIC_TYPES = { 'styles.css': 'text/css; charset=utf-8', 'app.js': 'text/javascript; charset=utf-8', 'session_news.js': 'text/javascript; charset=utf-8',
  'favicon.svg': 'image/svg+xml',
  // release 4 (lane S0's contract, section 10): the page's second script and its stylesheet (lane CB's files)
  'billing.js': 'text/javascript; charset=utf-8', 'billing.css': 'text/css; charset=utf-8',
  // the bulk upload's script and stylesheet, which the page shell loads after billing's
  'bulk.js': 'text/javascript; charset=utf-8', 'bulk.css': 'text/css; charset=utf-8' };
// The PDF library the review page loads for a PDF view (studio/static/studio/lib/): exactly the files its manifest lists,
// served with exactly the headers the site sends for them (Django and WhiteNoise, through studio.access.
// SecurityHeadersMiddleware, which wraps WhiteNoise: tests/test_frontend.py holds the two equal), so a local check sees
// the production truth - above all the module worker's own policy (STATIC_CSP), which is what binds the worker that
// parses the document, not the page's. Scripts are JavaScript (a module or module worker of another type is refused
// under nosniff), anything else is bytes.
const PDF_LIB = 'lib/pdfjs-6.5.438/';
const PDF_LIB_FILES = new Set(JSON.parse(fs.readFileSync(path.join(STATIC, PDF_LIB, 'MANIFEST.json'), 'utf8')).files.map(file => `${PDF_LIB}${file.path}`));
const PDF_LIB_TYPES = { '.mjs': 'text/javascript; charset="utf-8"', '.js': 'text/javascript; charset="utf-8"' };
// studio.access.SecurityHeadersMiddleware.STATIC_CSP: the site's policy with base-uri 'none'.
const STATIC_CSP = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; font-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'";
// The page's policy, as studio.access.SecurityHeadersMiddleware sends it, with the viewer's frame allowed from this
// origin only, so violations surface here.
const CSP = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; font-src 'self'; frame-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'";
// The in-page view of an original: framable by this origin only.
const VIEW_CSP = "frame-ancestors 'self'";
const UUID = '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}';
const ACTIONS = new Set(['approve', 'reject', 'revoke']);
// The server's answer to a decision made on a coding review, or a line, that is no longer what it has.
const CHANGED = 'This coding review has changed. Reload to see the latest.';
const DOCX_TYPE = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
const UPLOAD_TYPES = { pdf: 'application/pdf', txt: 'text/plain', docx: DOCX_TYPE };
const INSURANCE = new Set(['medicare', 'medicaid', 'commercial', 'unknown']);
// studio.views.activity_ping's answer for a signed-in session: how long it has before it idles out and before its cap
// (the member's limits), the warning's lead, and the session's tag - empty here, as the shell's data-session is.
const ACTIVITY = { idle_seconds: 900, cap_seconds: 28800, warning_seconds: 120, session: '' };

// The synthetic documents the fixtures' quotes come from: invented, no real patient.
const SYNTHETIC_DOCUMENTS = {
  'synthetic-egd-colonoscopy.pdf': {
    type: 'application/pdf',
    pages: [
      ['SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT - NOT FOR CLINICAL USE', 'Endoscopy report (fictional)',
        'Patient: Riley Synthetic. Date of service: 2026-11-02.', 'Procedures: upper endoscopy (EGD) and colonoscopy.',
        'EGD: The endoscope was passed to the second part of the duodenum.', 'Patchy erythema was seen in the gastric antrum.',
        'Cold forceps biopsies were taken from the gastric antrum.'],
      ['Colonoscopy: The colonoscope was advanced to the cecum.', 'The appendiceal orifice and the ileocecal valve were identified.',
        'A 9 mm sessile polyp in the sigmoid colon was removed with a cold snare.', 'A 4 mm polyp in the ascending colon was removed with cold forceps.',
        'Bowel preparation quality was not recorded.', 'Impression: antral erythema; two colon polyps removed.'],
    ],
  },
  'synthetic-colonoscopy-note.txt': {
    type: 'text/plain',
    pages: [['SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT - NOT FOR CLINICAL USE', 'Colonoscopy note (fictional)',
      'Patient: Jordan Synthetic. Date of service: 2026-11-05.', 'The colonoscope was advanced to the cecum.',
      'A 12 mm pedunculated polyp in the descending colon was removed.', 'A 3 mm polyp in the rectum was seen and left in place.',
      'Upper endoscopy was planned but is not recorded as performed.']],
  },
  // one question for two lines (D370): the title names a biopsy the description does not, and the note's date of
  // service is not the one entered at upload
  'synthetic-colonoscopy-biopsy-title.txt': {
    type: 'text/plain',
    pages: [['SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT - NOT FOR CLINICAL USE', 'Procedure: colonoscopy with biopsy (fictional)',
      'Patient: Avery Synthetic. Date of service: 2026-11-12.', 'The colonoscope was advanced to the cecum and the mucosa was examined on withdrawal.',
      'The mucosa appeared normal throughout, and the scope was withdrawn.', 'Moderate sedation was given by the endoscopist; no start or stop time is recorded.']],
  },
  'pasted-cancelled-colonoscopy': {
    type: 'text/plain',
    pages: [['SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT - NOT FOR CLINICAL USE', 'Procedure note (fictional)',
      'Patient: Casey Synthetic. Date of service: 2026-11-06.', 'The patient arrived for colonoscopy.',
      'The procedure was cancelled before sedation because the patient had eaten that morning.', 'No scope was inserted.']],
  },
  // a Word file of two pages; its view is the PDF of the same pages, so the quoted pages are the pages shown
  'synthetic-colonoscopy-report.docx': {
    type: DOCX_TYPE,
    pages: [
      ['SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT - NOT FOR CLINICAL USE', 'Colonoscopy report (fictional)',
        'Patient: Morgan Synthetic. Date of service: 2026-11-09.', 'Indication: surveillance after an earlier polyp removal.',
        'The colonoscope was advanced to the cecum and the terminal ileum was entered.',
        'Two biopsies were taken from the cecum with cold forceps.'],
      ['A 7 mm sessile polyp in the transverse colon was removed with a cold snare.',
        'The polypectomy site was marked with a submucosal ink injection.', 'The bowel preparation was rated good.',
        'Impression: one transverse colon polyp removed and its site marked; cecal biopsies taken.'],
    ],
  },
};

// The words a later round's conversion of the Word fixture shows on page 1 that its first conversion does not (as R2-30's
// QUOTE keeps a field's words release 1 lost): POST /__preview__/reconvert.
const RECONVERTED_LINE = 'A further biopsy was taken from the descending colon, a separate site.';

function pdfText(value) {
  return value.replace(/[\\()]/g, ch => `\\${ch}`);
}

// A minimal, valid PDF of plain text pages (Helvetica 11 pt), so the viewer has real pages to open at #page=N.
function syntheticPdf(pages) {
  const objects = [];
  objects[1] = '<< /Type /Catalog /Pages 2 0 R >>';
  objects[2] = `<< /Type /Pages /Kids [${pages.map((_, i) => `${4 + i * 2} 0 R`).join(' ')}] /Count ${pages.length} >>`;
  objects[3] = '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>';
  pages.forEach((lines, i) => {
    const stream = ['BT', '/F1 11 Tf', '16 TL', '56 740 Td', ...lines.flatMap(line => [`(${pdfText(line)}) Tj`, 'T*']), 'ET'].join('\n');
    objects[4 + i * 2] = `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents ${5 + i * 2} 0 R >>`;
    objects[5 + i * 2] = `<< /Length ${Buffer.byteLength(stream, 'latin1')} >>\nstream\n${stream}\nendstream`;
  });
  let body = '%PDF-1.4\n';
  const offsets = [];
  for (let id = 1; id < objects.length; id += 1) {
    offsets[id] = Buffer.byteLength(body, 'latin1');
    body += `${id} 0 obj\n${objects[id]}\nendobj\n`;
  }
  const xref = Buffer.byteLength(body, 'latin1');
  body += `xref\n0 ${objects.length}\n0000000000 65535 f \n${offsets.slice(1).map(offset => `${String(offset).padStart(10, '0')} 00000 n \n`).join('')}`;
  body += `trailer\n<< /Size ${objects.length} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(body, 'latin1');
}

const CRC_TABLE = Array.from({ length: 256 }, (_, value) => {
  let crc = value;
  for (let bit = 0; bit < 8; bit += 1) crc = crc & 1 ? 0xedb88320 ^ (crc >>> 1) : crc >>> 1;
  return crc >>> 0;
});

function crc32(bytes) {
  let crc = 0xffffffff;
  for (const byte of bytes) crc = CRC_TABLE[(crc ^ byte) & 0xff] ^ (crc >>> 8);
  return (crc ^ 0xffffffff) >>> 0;
}

// A ZIP archive of [name, bytes] entries, stored without compression (all a Word file needs to open).
function storedZip(entries) {
  const parts = [];
  const directory = [];
  let offset = 0;
  for (const [name, data] of entries) {
    const file = Buffer.from(name, 'utf8');
    const crc = crc32(data);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0);
    local.writeUInt16LE(20, 4);
    local.writeUInt16LE(0x21, 12);  // 1 January 1980
    local.writeUInt32LE(crc, 14);
    local.writeUInt32LE(data.length, 18);
    local.writeUInt32LE(data.length, 22);
    local.writeUInt16LE(file.length, 26);
    const central = Buffer.alloc(46);
    central.writeUInt32LE(0x02014b50, 0);
    central.writeUInt16LE(20, 4);
    central.writeUInt16LE(20, 6);
    central.writeUInt16LE(0x21, 14);
    central.writeUInt32LE(crc, 16);
    central.writeUInt32LE(data.length, 20);
    central.writeUInt32LE(data.length, 24);
    central.writeUInt16LE(file.length, 28);
    central.writeUInt32LE(offset, 42);
    parts.push(local, file, data);
    directory.push(central, file);
    offset += local.length + file.length + data.length;
  }
  const listing = Buffer.concat(directory);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0);
  end.writeUInt16LE(entries.length, 8);
  end.writeUInt16LE(entries.length, 10);
  end.writeUInt32LE(listing.length, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...parts, listing, end]);
}

function xmlText(value) {
  return value.replace(/[&<>]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[ch]));
}

// A minimal, valid Word file: one paragraph per line and a page break between pages.
function syntheticDocx(pages) {
  const head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
  const paragraph = line => `<w:p><w:r><w:t xml:space="preserve">${xmlText(line)}</w:t></w:r></w:p>`;
  const body = pages.map(lines => lines.map(paragraph).join('')).join('<w:p><w:r><w:br w:type="page"/></w:r></w:p>');
  return storedZip([
    ['[Content_Types].xml', Buffer.from(`${head}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>`, 'utf8')],
    ['_rels/.rels', Buffer.from(`${head}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>`, 'utf8')],
    ['word/document.xml', Buffer.from(`${head}<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>${body}<w:sectPr><w:pgSz w:w="12240" w:h="15840"/></w:sectPr></w:body></w:document>`, 'utf8')],
  ]);
}

// One synthetic document's bytes and type as uploaded: a PDF of its pages, a Word file of them, or its lines as plain
// text.
function documentBytes(name) {
  const source = SYNTHETIC_DOCUMENTS[name] || SYNTHETIC_DOCUMENTS['synthetic-colonoscopy-note.txt'];
  if (source.type === 'application/pdf') return { bytes: syntheticPdf(source.pages), type: source.type };
  if (source.type === DOCX_TYPE) return { bytes: syntheticDocx(source.pages), type: source.type };
  return { bytes: Buffer.from(`${source.pages.flat().join('\n')}\n`, 'utf8'), type: 'text/plain; charset=utf-8' };
}

// What the viewer is served of one synthetic document: the PDF or text as uploaded, and for a Word file the PDF of its
// pages (the server serves the PDF the coding review read: the converted file).
function viewBytes(name, play = null) {
  if (SYNTHETIC_DOCUMENTS[name]?.type === DOCX_TYPE) {
    const [first, ...rest] = SYNTHETIC_DOCUMENTS[name].pages;
    // a later round's own conversion, once that round has stored it (POST /__preview__/reconvert)
    const pages = play?.reconverted && play.again && reconvertedNow(play) ? [[...first, RECONVERTED_LINE], ...rest] : [first, ...rest];
    return { bytes: syntheticPdf(pages), type: 'application/pdf' };
  }
  return documentBytes(name);
}

// The synthetic document a fixture's original stands for: by its name, a pasted text by its own key, else by its type.
function documentFor(doc) {
  const name = doc?.document?.name;
  if (typeof name === 'string' && Object.hasOwn(SYNTHETIC_DOCUMENTS, name)) return name;
  if (doc?.document?.kind === 'paste') return 'pasted-cancelled-colonoscopy';
  const type = doc?.document?.media_type;
  if (type === DOCX_TYPE) return 'synthetic-colonoscopy-report.docx';
  return type === 'application/pdf' ? 'synthetic-egd-colonoscopy.pdf' : 'synthetic-colonoscopy-note.txt';
}

// The fixtures, read when the server starts (requiring this file for its documents reads nothing). The played
// stages are named by file, never by which fixture a directory listing happens to give first.
let fixtures = null;

// Release 4 (CONTRACT J7; lane S0's repair of its review's finding 3): lane SV's payload keys reach every fixture this
// mock reads - and tests/frontend/app.test.cjs's, which reads them through withContractKeys - and the rounds it answers
// from the contract file, each once ops/verification/customer-contract.json lists it: session.counts.states, a session
// fixture's documents by state (encounters.json's rows, the documents it counts), and a round's icd10 and
// date_correction, false (coded with ICD-10 off, not started by a date correction). So SV's change of that file and
// the fixtures, this mock and their tests never wait on each other's commit; a fixture that names one keeps its own
// value. The contract is read on first use, never on require.
const CONTRACT_FILE = path.join(ROOT, 'ops', 'verification', 'customer-contract.json');
let contractKeys = null;

function j7Keys() {
  if (!contractKeys) {
    const contract = JSON.parse(fs.readFileSync(CONTRACT_FILE, 'utf8'));
    contractKeys = {
      states: Object.keys(contract.session.keys.counts.keys.states?.keys || {}),
      round: ['icd10', 'date_correction'].filter(key => Object.hasOwn(contract.encounter.keys.round.keys, key)),
    };
  }
  return contractKeys;
}

// A round's J7 keys the contract lists, each false.
function contractRoundKeys() {
  return Object.fromEntries(j7Keys().round.map(key => [key, false]));
}

// The fixture `name`, read as `value`, with the J7 keys the contract lists and the fixture does not name.
function withContractKeys(name, value) {
  const { states, round } = j7Keys();
  if (/^session.*\.json$/.test(name) && states.length && value?.counts && !Object.hasOwn(value.counts, 'states')) {
    const rows = JSON.parse(fs.readFileSync(path.join(FIXTURES, 'encounters.json'), 'utf8')).encounters;
    value.counts.states = Object.fromEntries(states.map(state => [state, rows.filter(row => row.state === state).length]));
  }
  if (/^encounter-.+\.json$/.test(name) && value?.round) {
    for (const key of round) if (!Object.hasOwn(value.round, key)) value.round[key] = false;
  }
  return value;
}

function loadFixtures() {
  const readJson = name => withContractKeys(name, JSON.parse(fs.readFileSync(path.join(FIXTURES, name), 'utf8')));
  return {
    session: readJson('session.json'),
    agent: readJson('session-agent.json'),
    encounters: readJson('encounters.json'),
    empty: readJson('encounters-empty.json'),
    byId: new Map(fs.readdirSync(FIXTURES).filter(name => /^encounter-.+\.json$/.test(name)).sort().map(name => {
      const doc = readJson(name);
      return [doc.id, doc];
    })),
    reading: readJson('encounter-reading.json'),
    checking: readJson('encounter-checking.json'),
    asking: readJson('encounter-awaiting-answer.json'),
    results: readJson('encounter-ready.json'),
  };
}

// R2-19, R2-20: the lists' pages and the search, as the server answers them.
const LIST_PAGE = 50;
const RECENT_PAGE = 5;
const QUEUE_STATES = new Set(['awaiting_answer', 'needs_review', 'ready']);
const LIST_CURSOR = new RegExp(`^(\\d{1,20})~(${UUID})$`);
const SEARCH_CHARS = 240;
const LIST_UNKNOWN = 'That list is not available.';
const CURSOR_UNREADABLE = 'That part of the list could not be read. Open the list again.';
const SEARCH_BLANK = 'Type the words to search for.';
let pageScript = null;

// Whether a fixture's document opens as a PDF of at most 1 MiB (R2-16's opens_pdf): its first file is an uploaded PDF.
function opensPdf(id) {
  const part = fixtures.byId.get(id)?.document;
  return Boolean(part) && part.kind === 'upload' && part.media_type === 'application/pdf' && Number.isInteger(part.size) && part.size <= 1048576;
}

// The practice the request reads: the fixtures' rows (each with opens_pdf), none, or a synthetic practice of n rows.
function practiceRows(req) {
  const asked = String(req.headers['x-preview-encounters'] || '');
  if (asked === 'empty') return [];
  const rows = fixtures.encounters.encounters.map(row => ({ ...row, opens_pdf: Object.hasOwn(row, 'opens_pdf') ? row.opens_pdf : opensPdf(row.id) }));
  if (!/^\d{1,5}$/.test(asked)) return rows;
  const start = Date.parse('2026-11-20T10:00:00Z');
  return Array.from({ length: Math.min(Number(asked), 20000) }, (_, n) => {
    const from = rows[n % rows.length];
    const id = `5e${(n % rows.length).toString(16).padStart(6, '0')}-0000-4000-8000-${n.toString(16).padStart(12, '0')}`;
    return { ...from, id, title: `${from.title} (${n + 1})`, created_at: iso(start - n * 60000) };
  });
}

const placeOf = row => [Date.parse(row.created_at) * 1000, row.id];
const newestFirst = (a, b) => {
  const [timeA, idA] = placeOf(a);
  const [timeB, idB] = placeOf(b);
  return timeB - timeA || (idB > idA ? 1 : idB < idA ? -1 : 0);
};

// [status, payload] of one page of `rows` (already the list's), from the place `before` names (null: the first page).
function listAnswer(rows, which, before) {
  const ordered = rows.slice().sort(newestFirst);
  let start = 0;
  if (before !== null) {
    const match = LIST_CURSOR.exec(before);
    if (!match) return [400, { error: CURSOR_UNREADABLE }];
    const [time, id] = [Number(match[1]), match[2]];
    start = ordered.findIndex(row => { const [rowTime, rowId] = placeOf(row); return rowTime < time || (rowTime === time && rowId < id); });
    if (start < 0) start = ordered.length;
  }
  const size = which === 'recent' ? RECENT_PAGE : LIST_PAGE;
  const shown = ordered.slice(start, start + size);
  const more = which !== 'recent' && start + size < ordered.length;
  const last = shown[shown.length - 1];
  return [200, { encounters: shown, next: more ? `${placeOf(last)[0]}~${last.id}` : null,
    total: which !== 'recent' && before === null ? rows.length : null }];
}

// The text the page's search reads of a row: its own documentRow's (release 1's rule), as the server rebuilds it.
function rowText(row) {
  pageScript = pageScript || require(path.join(STATIC, 'app.js'));
  return pageScript.documentRow(row).replace(/<[^>]*>/g, '')
    .replace(/&(?:amp|lt|gt|quot|#x27|#x60);/g, entity => ({ '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#x27;': "'", '&#x60;': '`' })[entity]);
}

// [status, payload] of POST /api/encounters/search.
function searchAnswer(rows, body) {
  const words = body?.text;
  if (typeof words !== 'string' || !words.trim()) return [400, { error: SEARCH_BLANK }];
  const before = body.before ?? null;
  if (before !== null && typeof before !== 'string') return [400, { error: CURSOR_UNREADABLE }];
  if ([...words].length > SEARCH_CHARS || words.includes('\u0000') || /\p{Cs}/u.test(words)) return [200, { encounters: [], next: null, total: null }];
  const wanted = words.toLowerCase();
  const [status, payload] = listAnswer(rows.filter(row => rowText(row).toLowerCase().includes(wanted)), 'documents', before);
  return [status, status === 200 ? { ...payload, total: null } : payload];
}

const uploads = new Map();  // '<session> <client_key>' -> encounter id
// encounter id -> {reads, at, started, answered, round, trigger, title, name, kind, mediaType, size, context, answers,
// converted}: an uploaded or retried document, played forward
const plays = new Map();
const reports = new Map();
const flags = { outdated: false, offline: false, unrecorded: false, release3: false, hold: false };
const NOT_RECORDED = 'This could not be recorded, so nothing was shown.';  // studio/read_audit.py's, word for word

// --- release 4: billing (lane S0's contract, J1 to J5) ------------------------------------------------------------------

const BILLING_OFF = { error: 'Not found.' };
const BILLING_CSV_HEADER = 'When,What,Document,Amount,On the monthly bill,Balance after';
// the sentences this mock answers with; the page shows whatever the server serves (lane BS's own may differ but for J4's)
const FUNDS_ONLY_OWNERS = "Only your practice's owners can add funds.";
const FUNDS_AMOUNT = 'Give an amount between $8 and $2,000, a multiple of $8.';
const FUNDS_MONTHLY = 'Your practice pays as you go, so there is no balance to add funds to.';
const METHOD_ONLY_OWNERS = "Only your practice's owners can change how it pays.";
const METHOD_UNKNOWN = 'Choose a prepaid balance or pay as you go.';
const METHOD_SAME = 'That is already how your practice pays.';
const METHOD_DONE = { monthly: 'Your method is now pay as you go.', prepaid: 'Your method is now a prepaid balance.' };
const BILLING_PRICE = 800;
const FUNDS_MIN = 800;
const FUNDS_MAX = 200000;
const billingRequests = new Map();  // '<session> <client_key>' -> the funds request it made (J4: the same key, the same)
// round 1 of lane RL (RL-r1-0-3): each document uploaded here while a billing state was asked for -> {state, settled}:
// its first round, once settled (settled: its phase, when and its title, kept from then on), is that practice's charge
// (or its not-charged row) in GET /api/billing and its CSV
const billingUploads = new Map();

// A ledger row as J2 serves it; `document` names a fixture's document (its id and title) or none.
function ledgerRow(number, kind, text, amount, balance, { detail = null, document = null, bill = null } = {}) {
  return { id: `fb000000-0000-4000-8000-0000000000${String(number).padStart(2, '0')}`,
    at: `2026-11-2${Math.min(number, 9)}T09:${String(number).padStart(2, '0')}:00Z`, kind, text, detail, document,
    amount_cents: amount, on_bill: bill !== null, bill_period: bill, balance_after_cents: bill === null ? balance : null };
}

// The frozen states. Each adds up as the contract's figures do (J1: available = balance - held + credit limit, documents
// left = floor(max(available, 0) / price), credit used = max(0, held - balance)); a bill's dates are its month's last day
// plus 15 and 30 days (section 9). Built once the fixtures are read, so a charge names a fixture's document - never the
// one every upload here is given (encounter-reading.json's id): a frozen charge naming it would be read as the upload's
// own (round 1 of lane RL, RL-r1-0-3: billing.charge.once passed with no upload charged).
let billingStatesBuilt = null;
function billingStates() {
  if (billingStatesBuilt) return billingStatesBuilt;
  const rows = fixtures.encounters.encounters.filter(row => row.id !== fixtures.reading.id);
  const doc = index => ({ id: rows[index % rows.length].id, title: rows[index % rows.length].title });
  const november = { period: '2026-11-01', documents: 2, amount_cents: 1600, paid_cents: 0, state: 'open', due_on: '2026-12-15', pauses_on: '2026-12-30' };
  const october = { period: '2026-10-01', documents: 3, amount_cents: 2400, paid_cents: 0, state: 'overdue', due_on: '2026-11-15', pauses_on: '2026-11-30' };
  const started = ledgerRow(1, 'method_changed', 'Prepaid balance started', 0, 0);
  const welcome = (amount, balance) => ledgerRow(2, 'bonus', 'Bonus from CPT Studio', amount, balance, { detail: 'A welcome bonus for a new practice' });
  const charge = (number, index, balance) => ledgerRow(number, 'document_charge', 'Document', -BILLING_PRICE, balance, { document: doc(index) });
  const monthly = ledgerRow(1, 'method_changed', 'Pay as you go started', 0, 0);
  const block = figures => ({ method: 'prepaid', price_cents: BILLING_PRICE, held_cents: 0, credit_limit_cents: 1600, paused: null,
    can_upload: true, can_act: false, bill: null, unpaid_bill: null, funds_request: null, ...figures });
  billingStatesBuilt = {
    prepaid: { session: block({ balance_cents: 7200, credit_used_cents: 0, available_cents: 8800, documents_left: 11, state: 'ok' }),
      ledger: [charge(3, 0, 7200), welcome(8000, 8000), started] },
    low: { session: block({ balance_cents: 0, held_cents: 800, credit_used_cents: 800, available_cents: 800, documents_left: 1, state: 'low' }),
      ledger: [charge(3, 0, 0), welcome(800, 800), started] },
    paused: { session: block({ balance_cents: -1600, credit_used_cents: 1600, available_cents: 0, documents_left: 0, state: 'paused',
      paused: 'funds', can_upload: false }), ledger: [charge(5, 2, -1600), charge(4, 1, -800), charge(3, 0, 0), welcome(800, 800), started] },
    monthly: { session: block({ method: 'monthly', balance_cents: 0, credit_limit_cents: 0, credit_used_cents: 0, available_cents: null,
      documents_left: null, state: 'ok', bill: november }),
    ledger: [ledgerRow(3, 'document_charge', 'Document', -BILLING_PRICE, null, { document: doc(1), bill: '2026-11-01' }),
      ledgerRow(2, 'document_charge', 'Document', -BILLING_PRICE, null, { document: doc(0), bill: '2026-11-01' }), monthly] },
    overdue: { session: block({ method: 'monthly', balance_cents: 0, credit_limit_cents: 0, credit_used_cents: 0, available_cents: null,
      documents_left: null, state: 'paused', paused: 'bill_overdue', can_upload: false, bill: november, unpaid_bill: october }),
    ledger: [ledgerRow(2, 'document_charge', 'Document', -BILLING_PRICE, null, { document: doc(0), bill: '2026-11-01' }), monthly] },
  };
  return billingStatesBuilt;
}

// The state a request names ("X-Preview-Billing: <state>"), or null: billing off.
function billingStateOf(req) {
  const name = String(req.headers['x-preview-billing'] || '');
  return Object.hasOwn(billingStates(), name) ? name : null;
}

// The session a request is served: the agent's, an owner's (the reviewer fixture as an owner's), or the reviewer's;
// with the billing block of the state it names (can_act for an owner), or null.
function sessionFor(req) {
  const asked = req.headers['x-preview-session'];
  const base = asked === 'agent' ? fixtures.agent : fixtures.session;
  const owner = asked === 'owner';
  const state = billingStateOf(req);
  const billing = state === null ? null : { ...billingStates()[state].session, can_act: owner };
  return { ...base, ...(owner ? { role: 'owner', can_review: true, can_manage_team: true } : {}), billing };
}

// Whole cents as dollars, sign first, two decimals - integer arithmetic only: J3's '-8.00' (no separator, so a
// spreadsheet reads the number), and with `grouped` a sentence's '2,000.00'.
function dollars(cents, grouped = false) {
  if (!Number.isSafeInteger(cents)) throw new Error(`not a whole number of cents: ${cents}`);
  const whole = String(Math.floor(Math.abs(cents) / 100));
  return `${cents < 0 ? '-' : ''}${grouped ? whole.replace(/\B(?=(\d{3})+$)/g, ',') : whole}.${String(Math.abs(cents) % 100).padStart(2, '0')}`;
}

// J3: the activity as a CSV, its amounts in dollars with a sign, never Credit or Debit.
function billingCsv(ledger) {
  const cell = value => (/[",\r\n]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value);
  const lines = ledger.map(row => [row.at.replace('T', ' ').replace(/:00Z$/, ' UTC'), row.text, row.document?.title || '',
    dollars(row.amount_cents), row.on_bill ? 'Yes' : 'No', row.balance_after_cents === null ? '' : dollars(row.balance_after_cents)].map(cell).join(','));
  return `${[BILLING_CSV_HEADER, ...lines].join('\r\n')}\r\n`;
}

// The rows the server writes for the documents a state's practice uploaded here (the lead's R4-2; round 1 of lane RL,
// RL-r1-0-3), newest first, each once its first round has settled - the document read as it stands, never moved on by
// this read: a charge of the price naming the document (its id and title) when that round was written done, on the
// month's bill for a monthly practice; a not-charged row when it failed or was stopped; nothing while it runs. The first
// settled round is kept, so a later round (an answers send, the automatic round) leaves the row as it was: later rounds
// are free. The mock moves no figure (the session's block stays the state's own), so these rows carry no balance after
// them.
function uploadLedgerRows(state) {
  const rows = [];
  for (const [id, upload] of billingUploads) {
    if (upload.state !== state) continue;
    if (!upload.settled) {
      const doc = encounterFor(id);
      const phase = doc?.progress?.phase;
      if (phase === 'done' || phase === 'failed' || phase === 'stopped') {
        upload.settled = { phase, at: doc.progress.finished_at || doc.updated_at, title: doc.title };
      }
    }
    if (!upload.settled) continue;
    const { phase, at, title } = upload.settled;
    const charged = phase === 'done';
    const monthly = billingStates()[state].session.method === 'monthly';
    rows.push({ id: `fb000000-0000-4000-8000-0000000001${String(rows.length).padStart(2, '0')}`, at,
      kind: charged ? 'document_charge' : 'not_charged', text: charged ? 'Document' : 'Not charged',
      detail: charged ? null : `The coding review ${phase === 'failed' ? 'could not finish' : 'was stopped'}.`,
      document: { id, title }, amount_cents: charged ? -BILLING_PRICE : 0, on_bill: charged && monthly,
      bill_period: charged && monthly ? '2026-11-01' : null, balance_after_cents: null });
  }
  return rows.reverse();
}

// The billing routes (J2 to J5): a 404 while billing is off, else the state's answers - its ledger the rows of this
// preview's uploads (uploadLedgerRows) before the state's frozen ones.
async function handleBilling(req, res, route, session) {
  const state = billingStateOf(req);
  if (state === null) return json(res, 404, BILLING_OFF);
  const frozen = billingStates()[state];
  const ledger = [...uploadLedgerRows(state), ...frozen.ledger];
  if (route === '/api/billing') {
    if (req.method !== 'GET') return apiError(res, 405, 'Method not allowed.');
    return json(res, 200, { billing: session.billing, ledger, next: null,
      bills: [session.billing.bill, session.billing.unpaid_bill].filter(Boolean), funds_requests: [], workspace: session.workspace.id });
  }
  if (route === '/api/billing/activity.csv') {
    if (req.method !== 'GET') return apiError(res, 405, 'Method not allowed.');
    const day = new Date().toISOString().slice(0, 10);
    return send(res, 200, billingCsv(ledger), { 'Content-Type': 'text/csv; charset=utf-8',
      'Content-Disposition': `attachment; filename="cpt-studio-billing-${day}.csv"` });
  }
  if (req.method !== 'POST') return apiError(res, 405, 'Method not allowed.');
  const body = parseJson(await readBody(req));
  if (route === '/api/billing/funds-request') {
    if (session.role !== 'owner') return apiError(res, 403, FUNDS_ONLY_OWNERS);
    if (!body || !new RegExp(`^${UUID}$`).test(String(body.client_key || ''))) {
      return apiError(res, 400, 'This request could not be identified. Reload the page and try again.');
    }
    const amount = body.amount_cents;
    if (!Number.isInteger(amount) || amount < FUNDS_MIN || amount > FUNDS_MAX || amount % BILLING_PRICE !== 0) {
      return apiError(res, 400, FUNDS_AMOUNT);
    }
    if (session.billing.method !== 'prepaid') return apiError(res, 409, FUNDS_MONTHLY);
    const key = `${session.user.id} ${body.client_key}`;
    const seen = billingRequests.get(key);
    if (seen) return json(res, 200, seen);
    const answer = { funds_request: { id: crypto.randomUUID(), amount_cents: amount, at: new Date().toISOString().replace(/\.\d{3}Z$/, 'Z'),
      by: session.user.label, answered: false },
    message: `CPT Studio received your request for $${dollars(amount, true)}. It will send your practice the payment details.` };
    billingRequests.set(key, answer);
    return json(res, 201, answer);
  }
  if (route === '/api/billing/method') {
    if (session.role !== 'owner') return apiError(res, 403, METHOD_ONLY_OWNERS);
    const method = body?.method;
    if (!Object.hasOwn(METHOD_DONE, String(method))) return apiError(res, 400, METHOD_UNKNOWN);
    if (method === session.billing.method) return apiError(res, 409, METHOD_SAME);
    const other = billingStates()[method === 'monthly' ? 'monthly' : 'prepaid'].session;
    return json(res, 200, { billing: { ...other, can_act: true }, message: METHOD_DONE[method] });
  }
  return apiError(res, 404, 'Not found.');
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#x27;' }[ch]));
}

// Release 3.1 (R4-7): the AMA's line, as the site's {% ama_line %} prints it (studio/templatetags/ama_line.py) - read from
// its one constant, studio/ama.py, as written there (one plain string literal on one line), never copied here, by the
// reader the walk shares (ops/ama_line.cjs); read when a template first asks for it, so a require of this module reads
// nothing more.
let amaLineRead = null;
function amaLine() {
  if (amaLineRead === null) amaLineRead = readAmaLine(path.join(ROOT, 'studio', 'ama.py'));
  return amaLineRead;
}

function renderTemplate(name, context = {}) {
  const html = fs.readFileSync(path.join(TEMPLATES, name), 'utf8')
    .replace(/\{%\s*load\s+static(?:\s+ama_line)?\s*%\}/g, '')
    .replace(/\{%\s*static\s+'([^']+)'\s*%\}/g, (_, file) => `/static/${file}`)
    .replace(/\{%\s*csrf_token\s*%\}/g, `<input type="hidden" name="csrfmiddlewaretoken" value="${CSRF}">`)
    .replace(/\{%\s*ama_line\s*%\}/g, () => escapeHtml(amaLine()))
    .replace(/\{%\s*if\s+(\w+)\s*%\}([\s\S]*?)\{%\s*endif\s*%\}/g, (_, key, body) => (context[key] ? body : ''))
    .replace(/\{\{\s*(\w+)\s*\}\}/g, (_, key) => escapeHtml(context[key]));
  if (/\{[%{]/.test(html)) throw new Error(`${name}: template syntax the preview renderer does not support`);
  return html;
}

function send(res, status, body, headers = {}) {
  res.writeHead(status, {
    'Content-Security-Policy': CSP, 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'same-origin',
    'X-Frame-Options': 'DENY', 'Cache-Control': 'no-store', ...headers,
  });
  res.end(body);
}

const json = (res, status, data) => send(res, status, JSON.stringify(data), { 'Content-Type': 'application/json' });

// One file of the PDF library with the site's headers for it and nothing else: WhiteNoise's (its type, CORS, caching of
// an unhashed name, Vary, validators), Django's SecurityMiddleware's (nosniff, referrer, opener) and the site's own
// (STATIC_CSP, no-index, permissions); no X-Frame-Options and no no-store, as on the site.
function sendLibraryFile(res, name) {
  const file = path.join(STATIC, name);
  const stat = fs.statSync(file);
  res.writeHead(200, {
    'Access-Control-Allow-Origin': '*', 'Cache-Control': 'max-age=60, public', 'Content-Length': String(stat.size),
    'Content-Security-Policy': STATIC_CSP, 'Content-Type': PDF_LIB_TYPES[path.extname(name)] || 'application/octet-stream',
    'Cross-Origin-Opener-Policy': 'same-origin', ETag: `"${Math.floor(stat.mtimeMs / 1000).toString(16)}-${stat.size.toString(16)}"`,
    'Last-Modified': stat.mtime.toUTCString(), 'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
    'Referrer-Policy': 'same-origin', Vary: 'Accept-Encoding', 'X-Content-Type-Options': 'nosniff', 'X-Robots-Tag': 'noindex, nofollow',
  });
  res.end(fs.readFileSync(file));
}
const apiError = (res, status, message, details = {}) => json(res, status, { error: message, details });

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on('data', chunk => {
      size += chunk.length;
      if (size > MAX_BODY) {
        reject(new Error('body too large'));
        req.destroy();
      } else {
        chunks.push(chunk);
      }
    });
    req.on('end', () => resolve(Buffer.concat(chunks)));
    req.on('error', reject);
  });
}

// R2-15: a PDF view's tag, shaped as studio.api.view_tag's: a quoted UUID, bound to this run and the document.
function viewTag(id, bytes) {
  const hex = crypto.createHmac('sha256', CSRF).update(`${id}:`).update(crypto.createHash('sha256').update(bytes).digest('hex')).digest('hex');
  return `"${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20, 32)}"`;
}

// Whether an If-None-Match header names `tag`, as studio.api._held reads it (django.utils.http.parse_etags): the weak form
// counts, '*' never does.
function namesTag(header, tag) {
  return String(header || '').split(',').map(item => item.trim().replace(/^W\//, '')).some(item => item !== '*' && item === tag);
}

function parseJson(buffer) {
  try {
    const value = JSON.parse(buffer.toString('utf8') || '{}');
    return value && typeof value === 'object' ? value : null;
  } catch {
    return null;
  }
}

// One multipart field's text value (the mock reads only the small text fields it needs).
function formField(body, name) {
  const match = new RegExp(`name="${name}"\\r\\n\\r\\n([^\\r]*)\\r\\n`).exec(body);
  return match ? match[1] : '';
}

// The uploaded file's name, if the upload carried a file.
function formFileName(body) {
  const match = /name="file"; filename="([^"\r\n]*)"/.exec(body);
  return match ? match[1] : '';
}

const iso = ms => new Date(ms).toISOString().replace(/\.\d{3}Z$/, 'Z');
const clone = value => JSON.parse(JSON.stringify(value));

// What the viewer shows of a played document, as the server builds it: a PDF or a text as uploaded; a Word file nothing
// until the coding review has converted it (here from its second read on), then that PDF, under the name of the stored
// conversion it is (view_conversion: an answers round reads back the same one; a reconverted play's is the fixture's
// until its second read).
function playedView(id, play) {
  const view = `/api/encounters/${id}/original?view=1`;
  if (play.mediaType !== DOCX_TYPE) {
    return { view_url: view, view_media_type: play.mediaType === 'application/pdf' ? 'application/pdf' : 'text/plain', converted: false, view_conversion: null };
  }
  if (play.reconverted) return { view_url: view, view_media_type: 'application/pdf', converted: true, view_conversion: playedConversion(id, play) };
  play.converted = play.converted || play.reads > 1;
  return play.converted ? { view_url: view, view_media_type: 'application/pdf', converted: true, view_conversion: playedConversion(id, play) }
    : { view_url: null, view_media_type: null, converted: false, view_conversion: null };
}

// I2-2: the name of a stored conversion, as studio.customer.view_conversion_of names it - a UUID bound to this run, the
// document and the conversion, never its bytes.
function conversionName(id, which) {
  const hex = crypto.createHmac('sha256', CSRF).update(`${id}:conversion:${which}`).digest('hex');
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20, 32)}`;
}

// The stored conversion a played Word document's view serves: a reconverted play's own once it has stored it, else the
// fixture's (a reread play, and a reconverted one before its second read); an uploaded or retried one's own.
function playedConversion(id, play) {
  if (!play.reconverted) return conversionName(id, 'first');
  return play.again && reconvertedNow(play) ? conversionName(id, 'again') : play.reconverted.document.view_conversion;
}

// Whether a reconverted play's round has stored its own conversion yet: from its second read.
const reconvertedNow = play => play.reads >= 2;

// The Word fixture's codes once its reconverted round has finished: the cecal biopsies' line also quotes the words only
// the new conversion has.
function reconvertedResults(word) {
  const done = clone(word);
  done.codes.find(code => code.code === '45380').quotes.push({ text: RECONVERTED_LINE, page: 1 });
  return done;
}

// POST /__preview__/reconvert (again) and /__preview__/reread: the Word fixture's next coding review, begun elsewhere,
// converting the file again - or reading back the same stored conversion.
function reconvert(again = true) {
  const word = [...fixtures.byId.values()].find(doc => doc.document?.media_type === DOCX_TYPE && doc.document.converted === true);
  startPlay(word.id, {
    at: Date.parse(word.created_at), answers: word.answers || [], round: word.round.number, trigger: 'answers', answered: true,
    reconverted: word, again, title: word.title, name: word.document.name, kind: word.document.kind, mediaType: word.document.media_type,
    size: word.document.size, context: word.context,
  });
}

// The number of the coding review a play shows: its round, or the next one once a send or the automatic round began it.
const shownRound = play => play.round + (play.answered || play.automatic ? 1 : 0);

// An uploaded or retried document, one stage further on each read of it (advance), with its times taken from the upload
// or the retry.
function played(id, advance) {
  const play = plays.get(id);
  if (advance) play.reads += 1;
  const now = Date.now();
  const { reading, checking, asking, results } = fixtures;
  const stages = play.reconverted ? [[1, reading], [2, checking], [Infinity, play.again ? reconvertedResults(play.reconverted) : play.reconverted]]
    : play.automatic ? [[2, reading], [4, checking], [Infinity, results]]
      : play.answered ? [[2, reading], [4, checking], [Infinity, results]]
        : play.release3 ? [[2, reading], [5, checking], [7, answeringStage()], [Infinity, releaseThreeAsking()]]
          : [[2, reading], [5, checking], [Infinity, asking]];
  const base = clone(stages.find(([limit]) => play.reads <= limit)[1]);
  const done = !base.progress.busy;
  const next = play.answered || play.automatic;
  return {
    ...base, id, title: play.title, created_at: iso(play.at), updated_at: iso(now), context: play.context,
    document: {
      ...base.document, name: play.name, kind: play.kind, media_type: play.mediaType, size: play.size,
      original_url: play.kind === 'paste' ? null : `/api/encounters/${id}/original`, ...playedView(id, play),
    },
    progress: { ...base.progress, started_at: iso(play.started), server_time: iso(now), finished_at: done ? iso(now - 1000) : null },
    round: { number: shownRound(play), trigger: next ? 'answers' : play.trigger, finished_at: done ? iso(now - 1000) : null,
      automatic: Boolean(play.automatic), found_used: foundUsed(play), ...contractRoundKeys() },
    answers: play.automatic ? automaticAnswers(play) : play.answers,
    // release 3: the corrected date once sent; the date correctable while nothing runs
    ...(play.release3 ? { service_date_corrected: play.corrected || null, can_correct_date: done } : {}),
  };
}

// --- release 3 (D-X-72): the answer step's documents and the answers POST, as the server serves and takes them -------

const R3_FOUND = 'f9900000-0000-4000-8000-000000000001';
const R3_CONFLICT = 'f9900000-0000-4000-8000-000000000002';
const R3_NOT_FOUND = 'f9900000-0000-4000-8000-000000000003';
const R3_AUTO_USED = 'f9900000-0000-4000-8000-000000000004';
const R3_AUTO_WITHDRAWN = 'f9900000-0000-4000-8000-000000000005';
const HOLD = 'Answers found in the document are paused; answer the question yourself.';  // the server's, word for word
// the server's sentences for a malformed send, word for word (studio.decisions FOUND_ITEM and FOUND_TWICE, studio.api
// CORRECTED_DATE_FORM); a stale page's is CHANGED, studio.decisions.ROUND_CHANGED (the lead's decisions-3 A-Q2;
// refutation round 1, contract-3)
const FOUND_ITEM = 'Each found answer is named by its id, with use true or false.';
const FOUND_TWICE = 'Name each found answer once.';
const DATE_FORM = 'Service date must be a date in YYYY-MM-DD form.';
// an answer's or a change's text, and a send with nothing in it, as studio.decisions.answer_items and change_send read
// them before anything is read (refutation round 2, repairs-5): the server's words, word for word
const NOT_TEXT = 'An answer must be text.';
const EMPTY = 'An answer cannot be empty. Write it, or leave that question out.';
const TOO_LONG = 'An answer can be at most 2,000 characters. Shorten it, then send.';
const CHANGE_ITEM = 'Each change names the found answer it replaces and gives your answer.';
const NOTHING = 'Write an answer to at least one question, then send.';
// refutation round 3 (repairs-5's leftovers): the rest of the server's words for an answers POST, word for word -
// studio.decisions answer_items, _text, _items_of, _named, record_answers and record_changes, studio.jobs.BUSY_MESSAGE
// and studio.api.api_view's 404 - each read in the server's own order (answersAnswer)
const NAMES_QUESTION = 'Each answer names the question it answers.';
const ANSWER_ONCE = 'Answer each question once.';
const CHOSEN_ITEM = 'Each chosen passage names the found answer it was chosen from.';
const MAX_ANSWERS = 50;  // studio.decisions.MAX_ANSWERS
const AT_MOST = `Send at most ${MAX_ANSWERS} answers at once.`;
const UNSTORABLE = 'An answer contains a NUL character or an invalid Unicode code point; remove it and try again.';
const TOO_LONG_TO_READ = 'An answer can be at most 20,000 characters.';  // _text's own limit, 10 * Answer.MAX_CHARS
const NO_QUESTIONS = 'There are no questions to answer now.';
const STALE_QUESTIONS = 'These questions are no longer asked. Reload the page to see the current questions.';
const BUSY = 'Wait for processing to finish (or stop it) first.';
const NOT_FOUND = 'Not found.';  // a found answer named by an id that is no UUID: _found_of's 404, answered with no details
// Python's white space (str.strip), which is not String.prototype.trim's: it takes U+001C to U+001F and U+0085, and leaves
// U+FEFF - so a text of a byte-order mark alone is an answer there, and one of a unit separator alone is empty
const PY_SPACE = '\\t\\n\\v\\f\\r\\x1c-\\x20\\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000';
const PY_STRIP = new RegExp(`^[${PY_SPACE}]+|[${PY_SPACE}]+$`, 'g');
// studio.decisions.UNSTORABLE ('[\x00\ud800-\udfff]' over code points): a NUL, or a surrogate standing alone
const UNSTORABLE_TEXT = /\u0000|[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/;
const UUID_FORM = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
// a date as studio.api._service_date takes one: YYYY-MM-DD and a day of the calendar, year 1 on (date.fromisoformat)
// (Date.parse is NaN for a month 13 or a day 32, where toISOString would throw; V8 rolls 2026-02-30 over to March)
const calendarDate = value => {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value) || value < '0001-01-01') return false;
  const time = Date.parse(`${value}T00:00:00Z`);
  return !Number.isNaN(time) && new Date(time).toISOString().slice(0, 10) === value;
};
// the answers found in the document a played round was coded with (customer.round_json's found_used): those in force
// when it started - the automatic round's two among them, the second withdrawn by CPT Studio only since
const foundUsed = play => (play.answers || []).filter(item => item.kind === 'found' && !item.withdrawn).length + (play.automatic ? 2 : 0);
// the passages the release-3 documents quote: the colonoscopy note's own lines (SYNTHETIC_DOCUMENTS), so the page can mark them
const NOTE_LINES = () => SYNTHETIC_DOCUMENTS['synthetic-colonoscopy-note.txt'].pages[0];
const choiceOf = quote => (quote.page ? `The document says: «${quote.text}» (page ${quote.page})` : `The document says: «${quote.text}»`);

function diagnosisRow(line, letter, code, title) {
  return { line, letter, code, title, status: 'ready', status_label: 'Ready for approval', reason: 'The provider states it for this encounter.',
    second_check: { agrees: true, reason: 'Agreed.' }, question: null, quotes: [{ text: NOTE_LINES()[4], page: null }],
    reference: { state: 'valid', text: 'Valid for submission in ICD-10-CM FY2027 (date of service 2026-11-05).', checked_on_read: false },
    decision: null, allowed_actions: ['approve', 'reject'], page_note: null };
}

// The round while the answers are looked for in the document: the codes and the second check are in, nothing shown yet.
function answeringStage() {
  fixtures = fixtures || loadFixtures();
  const doc = clone(fixtures.checking);
  doc.progress = { ...doc.progress, phase: 'answering' };
  return doc;
}

// The asking document of release 3: a found answer, a conflict offered as two options, a question not found; two
// diagnoses and a line's pointers; the date of service correctable.
function releaseThreeAsking() {
  fixtures = fixtures || loadFixtures();
  const doc = clone(fixtures.asking);
  const lines = NOTE_LINES();
  const [first, second] = doc.questions;
  first.found = { id: R3_FOUND, state: 'found', reading: 'The polyp was removed; the note does not say with what.', quotes: [{ text: lines[4], page: null }], options: [] };
  const passages = [{ text: lines[6], page: null }, { text: lines[3], page: null }];
  second.found = { id: R3_CONFLICT, state: 'conflicting', reading: null, quotes: passages, options: passages.map(passage => ({ ...passage, choice: choiceOf(passage) })) };
  doc.questions.push({ id: 'f3100000-0000-4000-8000-000000000009', text: 'Was the bowel preparation adequate?', codes: [], lines: [],
    found: { id: R3_NOT_FOUND, state: 'not_found', reading: null, quotes: [], options: [] } });
  doc.diagnoses = [diagnosisRow('D1', 'A', 'K63.5', 'Polyp of colon'), diagnosisRow('D2', 'B', 'Z12.11', 'Encounter for screening for malignant neoplasm of colon')];
  doc.codes[0].diagnoses = [{ letter: 'A', line: 'D1', code: 'K63.5' }, { letter: 'B', line: 'D2', code: 'Z12.11' }];
  doc.can_correct_date = true;
  return doc;
}

// The automatic round's earlier answers: the two it used, used by CPT Studio, the second withdrawn by CPT Studio since.
function automaticAnswers(play) {
  const lines = NOTE_LINES();
  const used = (id, question, line, withdrawn) => ({ question, answer: '', by: 'CPT Studio', at: iso(play.started - 60000), kind: 'found', id,
    quotes: [{ text: lines[line], page: null }], reading: 'The note states it.', withdrawn, can_change: true });
  return [...(play.answers || []), used(R3_AUTO_USED, 'How was the 12 mm descending colon polyp removed?', 4, null),
    used(R3_AUTO_WITHDRAWN, 'Was the upper endoscopy performed?', 6, iso(play.started))];
}

// A send the server refuses: its status and answer ({error, details}; a 404 is {error} alone, as studio.api answers it).
class SendRefused extends Error {
  constructor(status, error, details = {}) {
    super(error);
    this.status = status;
    this.answer = details === null ? { error } : { error, details };
  }
}
const refuse = (status, error, details = {}) => { throw new SendRefused(status, error, details); };
const isObject = value => value !== null && typeof value === 'object' && !Array.isArray(value);  // a JSON object: a dict
const pyLength = value => [...value].length;  // len() over code points (a surrogate alone is refused before any length)
const present = value => value !== undefined && value !== null;  // what data.get(name) is not None reads

// An answer's or a change's text as studio.decisions._text and its callers read it: absent or null is empty; else text,
// storable and at most 20,000 characters as sent; then stripped of Python's white space - empty, or over 2,000
// characters, is refused.
function answerText(value) {
  const raw = present(value) ? value : '';
  if (typeof raw !== 'string') refuse(400, NOT_TEXT);
  if (UNSTORABLE_TEXT.test(raw)) refuse(400, UNSTORABLE);
  if (pyLength(raw) > 10 * MAX_ANSWER_CHARS) refuse(400, TOO_LONG_TO_READ);
  const text = raw.replace(PY_STRIP, '');
  if (!text) refuse(400, EMPTY);
  if (pyLength(text) > MAX_ANSWER_CHARS) refuse(400, TOO_LONG);
  return text;
}

// studio.decisions.answer_items: a list of 1 to 50 answers, each an object naming its question by a text id, then its
// text, then each question answered once - item by item, in that order.
function answerItems(value) {
  if (!Array.isArray(value) || !value.length) refuse(400, NOTHING);
  if (value.length > MAX_ANSWERS) refuse(400, AT_MOST);
  const seen = new Set();
  return value.map(item => {
    if (!isObject(item) || typeof item.question_id !== 'string') refuse(400, NAMES_QUESTION);
    const text = answerText(item.text);
    if (seen.has(item.question_id)) refuse(400, ANSWER_ONCE);
    seen.add(item.question_id);
    return { question: item.question_id, text, item };
  });
}

// A found answer's id as studio.decisions._canonical reads it, str(uuid.UUID(ident)): the spellings Python's uuid reads
// in ASCII - letter case, braces, urn:uuid:, hyphens anywhere, white space around, a + sign or a 0x prefix, single
// underscores between digits - in the canonical form; anything else as written (studio.decisions._found_of then answers
// 404). Python's int() also reads a digit of another script (U+0661, U+FF10, ...), which no page or tool writes: the
// preview keeps such an id as written, and answers it 404 where the server reads it.
function canonicalId(ident) {
  const hex = ident.split('urn:').join('').split('uuid:').join('').replace(/^[{}]+|[{}]+$/g, '').split('-').join('');
  const digits = pyLength(hex) === 32
    ? new RegExp(`^[${PY_SPACE}]*\\+?(?:0[xX]_?)?([0-9a-fA-F](?:_?[0-9a-fA-F])*)[${PY_SPACE}]*$`).exec(hex) : null;
  if (!digits) return ident;
  const value = digits[1].split('_').join('').toLowerCase().padStart(32, '0');
  return `${value.slice(0, 8)}-${value.slice(8, 12)}-${value.slice(12, 16)}-${value.slice(16, 20)}-${value.slice(20)}`;
}

// studio.decisions._named and _items_of: a found answer named by a non-empty text (canonical), and a send's found or
// changes - none when absent or null, else a list of at most 50.
const namedId = (value, message) => (typeof value === 'string' && value ? canonicalId(value) : refuse(400, message));
function itemsOf(value, message) {
  if (!present(value)) return [];
  if (!Array.isArray(value)) refuse(400, message);
  if (value.length > MAX_ANSWERS) refuse(400, AT_MOST);
  return value;
}

// studio.decisions.release_3_send: a service_date that is not null, a found or changes that is not [], or an answer
// with a chosen_from. Any other send is release 2's, answered exactly as release 2 answers it (record_answers).
const releaseThreeSend = body => present(body.service_date)
  || ['found', 'changes'].some(name => present(body[name]) && !(Array.isArray(body[name]) && body[name].length === 0))
  || (Array.isArray(body.answers) && body.answers.some(item => isObject(item) && present(item.chosen_from)));

// studio.decisions.change_send: the typed answers (when there are any) read as release 2 reads them, then each one's
// chosen_from, then found, then changes; every found answer named once across the three; something to record.
function changeSend(body, date) {
  const raw = body.answers;
  const typed = present(raw) && !(Array.isArray(raw) && raw.length === 0) ? answerItems(raw) : [];
  const items = typed.map(entry => ({ ...entry, chosen: present(entry.item.chosen_from) ? namedId(entry.item.chosen_from, CHOSEN_ITEM) : null }));
  const found = itemsOf(body.found, FOUND_ITEM).map(item => {
    if (!isObject(item) || typeof item.use !== 'boolean') refuse(400, FOUND_ITEM);
    return { id: namedId(item.found_answer, FOUND_ITEM), use: item.use };
  });
  const changes = itemsOf(body.changes, CHANGE_ITEM).map(item => {
    if (!isObject(item)) refuse(400, CHANGE_ITEM);
    return { id: namedId(item.found_answer, CHANGE_ITEM), text: answerText(item.text) };
  });
  const named = [...found.map(item => item.id), ...changes.map(item => item.id), ...items.map(item => item.chosen).filter(Boolean)];
  if (new Set(named).size !== named.length) refuse(400, FOUND_TWICE);
  if (!items.length && !found.length && !changes.length && !date) refuse(400, NOTHING);
  return { items, found, changes, date };
}

// Typed answers need the latest round done and asking them (studio.decisions.record_answers and record_changes):
// {question id: question} of what it asks.
function askedBy(doc, items) {
  const asked = doc.round && doc.progress?.phase === 'done' ? new Map((doc.questions || []).map(question => [question.id, question])) : new Map();
  if (!asked.size) refuse(409, NO_QUESTIONS);
  if (items.some(item => !asked.has(item.question))) refuse(409, STALE_QUESTIONS);
  return asked;
}

// Whether ICD-10 is on for the document, as far as what it serves says: it offers the correction (an owner or reviewer,
// ICD-10 on, nothing running), or it is one of this preview's release-3 plays (ICD-10 on) while a job runs.
const icd10On = doc => doc.can_correct_date === true || (doc.progress?.busy === true && plays.get(doc.id)?.release3 === true);

// POST answers, as studio.api takes it (R3-14), its checks in the server's order and words: [status, answer]; a send the
// document accepts is played forward.
function answersAnswer(doc, body, session) {
  let send;
  try {
    send = checkedSend(doc, body);
  } catch (error) {
    if (error instanceof SendRefused) return [error.status, error.answer];
    throw error;
  }
  const { items, found, changes, date, offered, earlier } = send;
  // the round this send starts is coded with every found answer in force after it (customer.round_json's found_used,
  // which the server reads from the round's context 'found': lane A's phase A2, R3-12 - a server without it answers 0)
  const gone = new Set([...found.filter(item => !item.use).map(item => item.id), ...changes.map(item => item.id)]);
  const used = [...earlier.values()].filter(item => !item.withdrawn && !gone.has(item.id)).length + found.filter(item => item.use).length;
  const play = plays.get(doc.id);
  if (play) {
    const at = iso(Date.now());
    const by = session.user.label;
    const questions = new Map((doc.questions || []).map(question => [question.id, question]));
    const row = (question, answer, extra = {}) => ({ question, answer, by, at, kind: 'practice', id: crypto.randomUUID(), quotes: [], reading: null, withdrawn: null, can_change: false, ...extra });
    // a send of release 2's shape plays as release 2's did (its answers alone); a release-3 send keeps the answers in force
    const kept = found.length || changes.length || date ? (play.answers || []).filter(item => !gone.has(item.id)) : [];
    play.answers = [...kept,
      ...items.map(item => {
        const option = item.chosen === null ? null : offered.get(item.chosen).found.options.find(entry => entry.choice === item.text);
        return row(questions.get(item.question).text, item.text, option ? { kind: 'chosen', quotes: [{ text: option.text, page: option.page ?? null }] } : {});
      }),
      ...found.filter(item => item.use).map(item => {
        const question = offered.get(item.id);
        return row(question.text, '', { kind: 'found', id: item.id, quotes: question.found.quotes, reading: question.found.reading, can_change: true });
      }),
      ...changes.map(item => row(earlier.get(item.id).question, item.text))];
    if (date) play.corrected = { date, by, at };
    // the round this send starts is one more than the round the page showed, so every later send moves it again
    play.round = shownRound(play);
    play.answered = true;
    play.automatic = false;
    play.reads = 0;
    play.started = Date.now() + 1000;
  }
  return [201, { round: { number: (doc.round?.number || 0) + 1, trigger: 'answers', finished_at: null, automatic: false, found_used: used,
    ...contractRoundKeys() } }];
}

// An answers POST checked as the server checks it, in its order (studio.api.answers, then studio.decisions:
// release 2's send through answer_items and record_answers; any other through the date, change_send and
// record_changes): the send, with what it names of the document - or SendRefused.
function checkedSend(doc, body) {
  const offered = new Map((doc.questions || []).filter(question => question.found).map(question => [question.found.id, question]));
  const earlier = new Map((doc.answers || []).filter(item => item.kind === 'found').map(item => [item.id, item]));
  const busy = doc.progress?.busy === true;  // studio.jobs.busy: a job of the document queued or running
  if (!releaseThreeSend(body)) {
    const items = answerItems(body.answers);
    askedBy(doc, items);
    if (busy) refuse(409, BUSY);
    return { items: items.map(item => ({ ...item, chosen: null })), found: [], changes: [], date: '', offered, earlier };
  }
  const date = present(body.service_date) ? body.service_date : '';
  if (present(body.service_date) && !calendarDate(date)) refuse(400, DATE_FORM);  // an empty one too (D-X-64)
  const send = changeSend(body, date);
  const { items, found, changes } = send;
  if (date && !icd10On(doc)) refuse(409, CHANGED);  // the page offered a correction this practice no longer allows (A-Q2)
  // every found answer named must be the document's: an id that is no UUID names none (_found_of: 404, no details). A
  // UUID naming no found answer of the document is 404 there too, but the preview knows only the found answers the
  // page lists, so it answers such an id as a found answer it no longer offers: 409 CHANGED, as below
  const ids = [...found.map(item => item.id), ...changes.map(item => item.id), ...items.map(item => item.chosen).filter(Boolean)];
  if (ids.some(id => !UUID_FORM.test(id))) refuse(404, NOT_FOUND, null);
  if (items.length) askedBy(doc, items);
  if (busy) refuse(409, BUSY);
  if (!doc.round) refuse(409, CHANGED);
  // the correction in force sent again alone: a page left open (refutation round 1, A-r1-idempotent-3)
  if (date && date === doc.service_date_corrected?.date && !items.length && !found.length && !changes.length) refuse(409, CHANGED);
  for (const item of items) {
    // a chosen passage: one of the options the latest round offers that very question (studio.fable.answers.options)
    const own = item.chosen === null ? null : offered.get(item.chosen);
    if (item.chosen !== null && !(own && own.id === item.question && own.found.state === 'conflicting'
                                  && own.found.options.some(option => option.choice === item.text))) refuse(409, CHANGED);
  }
  if (found.some(item => item.use) && flags.hold) refuse(409, HOLD);
  for (const item of found) {
    // "Use" names a found answer of this round nobody acted on; "Not right" such a one, or an earlier one in force
    const fresh = offered.get(item.id)?.found.state === 'found';
    const inForce = earlier.has(item.id) && !earlier.get(item.id).withdrawn;
    if (!(fresh || (!item.use && inForce))) refuse(409, CHANGED);
  }
  for (const item of changes) {
    if (earlier.get(item.id)?.can_change !== true) refuse(409, CHANGED);  // in force or withdrawn
  }
  // a question used and answered in one send (studio.decisions.ANSWER_ONCE)
  const typedQuestions = new Set(items.map(item => item.question));
  if (found.some(item => item.use && typedQuestions.has(offered.get(item.id).id))) refuse(400, ANSWER_ONCE);
  return { ...send, offered, earlier };
}

// POST retry, as studio.api takes it: [status, answer] - the act answers customer.round_json, every key of the contract's
// round with it (refutation round 1, contract-4); a document that offers Retry is played forward from here, as an upload
// is: a new coding review of it (an earlier review's first), coded with the found answers in force (none withdrawn)
function retryAnswer(doc) {
  if (!doc.progress?.can_retry) return [409, { error: 'This document cannot be retried right now.', details: {} }];
  const number = (doc.round?.number || 0) + 1;
  const answers = doc.answers || [];
  startPlay(doc.id, {
    at: Date.parse(doc.created_at), answers, round: number, trigger: 'retry', title: doc.title,
    name: doc.document.name, kind: doc.document.kind, mediaType: doc.document.media_type, size: doc.document.size, context: doc.context,
  });
  return [201, { round: { number, trigger: 'retry', finished_at: null, automatic: false, found_used: foundUsed({ answers }),
    ...contractRoundKeys() } }];
}

// POST /__preview__/automatic: the played upload's next coding review is the automatic one (R3-12), numbered one higher
// than the one it shows, as a send's is; false when no upload was played through the answer step.
function beginAutomatic(id) {
  const play = plays.get(id);
  if (!play?.release3) return false;
  Object.assign(play, { round: shownRound(play), automatic: true, answered: false, reads: 0, started: Date.now() + 1000 });
  return true;
}

// A document by id: a played one (only a read of the document itself moves it on), else a fixture.
function encounterFor(id, advance = false) {
  fixtures = fixtures || loadFixtures();
  if (plays.has(id)) return played(id, advance);
  return fixtures.byId.get(id) || null;
}

// The play of a document from now on: an upload, or a retry of a fixture that offers one.
function startPlay(id, from) {
  plays.set(id, { reads: 0, started: Date.now() + 1000, answered: false, converted: false, ...from });
}

async function handleApi(req, res, url) {
  const method = req.method;
  const route = url.pathname;
  if (method === 'POST' && req.headers['x-csrftoken'] !== CSRF) {
    return send(res, 403, '<h1>Forbidden (403)</h1><p>CSRF verification failed. Request aborted.</p>', { 'Content-Type': 'text/html; charset=utf-8' });
  }
  if (flags.outdated) return json(res, 409, { error: 'CPT Studio was updated. Reload the page.', error_code: 'client_outdated' });
  const agent = req.headers['x-preview-session'] === 'agent';
  const session = agent ? fixtures.agent : fixtures.session;
  if (method === 'GET' && route === '/api/session') return json(res, 200, sessionFor(req));
  if (route === '/api/billing' || route.startsWith('/api/billing/')) return handleBilling(req, res, route, sessionFor(req));
  if (method === 'GET' && route === '/api/encounters') {
    const which = url.searchParams.has('list') ? url.searchParams.get('list') : 'documents';
    if (!['documents', 'queue', 'recent'].includes(which)) return json(res, 400, { error: LIST_UNKNOWN });
    const rows = practiceRows(req);
    const [status, payload] = listAnswer(which === 'queue' ? rows.filter(row => QUEUE_STATES.has(row.state)) : rows, which, url.searchParams.get('before'));
    return json(res, status, status === 200 ? { ...payload, workspace: session.workspace.id } : payload);  // the practice read (I1-2)
  }
  if (route === '/api/encounters/search') {
    if (method !== 'POST') return apiError(res, 405, 'Method not allowed.');
    const [status, payload] = searchAnswer(practiceRows(req), parseJson(await readBody(req)));
    return json(res, status, status === 200 ? { ...payload, workspace: session.workspace.id } : payload);
  }
  if (method === 'POST' && route === '/api/encounters') {
    const body = (await readBody(req)).toString('latin1');
    if (!/^multipart\/form-data/.test(req.headers['content-type'] || '')) return apiError(res, 400, 'Send the document as a file or as pasted text.');
    if (formField(body, 'synthetic_attestation') !== 'yes') return apiError(res, 400, 'Confirm that the document is synthetic.');
    if (!/name="(file|text)"/.test(body)) return apiError(res, 400, 'Attach a file or paste the text.');
    const insurance = formField(body, 'insurance') || 'unknown';
    if (!INSURANCE.has(insurance)) return apiError(res, 400, 'Choose the insurance, or Not sure.');
    const key = formField(body, 'client_key');
    if (!new RegExp(`^${UUID}$`).test(key)) return apiError(res, 400, 'This upload could not be identified. Reload the page and try again.');
    const seen = uploads.get(`${agent ? 'agent' : 'human'} ${key}`);
    if (seen) return json(res, 201, { id: seen });
    const id = fixtures.reading.id;
    const file = formFileName(body);
    const date = formField(body, 'service_date');
    // the played document keeps one type and size from the upload on, as a real one does
    const mediaType = file ? UPLOAD_TYPES[(/\.(pdf|docx|txt)$/i.exec(file) || [])[1]?.toLowerCase()] || 'text/plain' : 'text/plain';
    const shown = documentFor({ document: { name: file, kind: file ? 'upload' : 'paste', media_type: mediaType } });
    uploads.set(`${agent ? 'agent' : 'human'} ${key}`, id);
    // round 1 of lane RL (RL-r1-0-3): an upload while a billing state is asked for is that practice's billable document
    // (its round's row in GET /api/billing, uploadLedgerRows); one with billing off is never billable
    const billed = billingStateOf(req);
    if (billed === null) billingUploads.delete(id);
    else billingUploads.set(id, { state: billed, settled: null });
    startPlay(id, {
      at: Date.now(), answers: [], round: 1, trigger: 'upload', release3: flags.release3,
      title: file ? file.replace(/\.(pdf|docx|txt)$/i, '') : 'Pasted clinical text', name: file || null, kind: file ? 'upload' : 'paste',
      mediaType, size: documentBytes(shown).bytes.length,
      context: { service_date: /^\d{4}-\d{2}-\d{2}$/.test(date) ? date : null, insurance },
    });
    return json(res, 201, { id });
  }
  let match = new RegExp(`^/api/encounters/(${UUID})$`).exec(route);
  if (match && method === 'GET') {
    if (flags.offline) return apiError(res, 503, 'The service is not available right now.');
    const doc = encounterFor(match[1], true);
    return doc ? json(res, 200, doc) : apiError(res, 404, 'Not found.');
  }
  match = new RegExp(`^/api/encounters/(${UUID})/original$`).exec(route);
  if (match && method === 'GET') {
    const doc = encounterFor(match[1]);
    if (!doc) return apiError(res, 404, 'Not found.');
    const view = url.searchParams.get('view') === '1';
    if (view && !doc.document.view_url) return apiError(res, 404, 'Not found.');
    // the read is recorded before anything is served: a record that cannot be written serves nothing, to any request
    if (view && flags.unrecorded) return apiError(res, 503, NOT_RECORDED);
    if (!view && !doc.document.original_url) return apiError(res, 404, 'This document was pasted, so there is no original file.');
    const name = documentFor(doc);
    const filename = doc.document.name || 'pasted-text.txt';
    if (!view) {
      const { bytes, type } = documentBytes(name);
      return send(res, 200, bytes, { 'Content-Type': type, 'Content-Disposition': `attachment; filename="${filename}"` });
    }
    // a converted Word document is served as the PDF it became, under the Word file's name (studio/customer.py)
    const { bytes, type } = viewBytes(name, plays.get(match[1]));
    const shownName = doc.document.converted === true ? `${filename.replace(/\.[^.]*$/, '')}.pdf` : filename;
    // R2-15: a PDF view carries its tag, and the copy the page holds is answered 304, with no body and no type; I2-1: a
    // converted Word view names the stored conversion it serves at this read, on the 200 and the 304 alike
    const tag = type === 'application/pdf' ? viewTag(match[1], bytes) : '';
    const named = doc.document.converted === true && doc.document.view_conversion ? { 'X-CPT-View-Conversion': doc.document.view_conversion } : {};
    if (tag && namesTag(req.headers['if-none-match'], tag)) {
      return send(res, 304, '', { ETag: tag, 'X-Frame-Options': 'SAMEORIGIN', 'Content-Security-Policy': VIEW_CSP, ...named });
    }
    return send(res, 200, bytes, {
      'Content-Type': type, 'Content-Disposition': `inline; filename="${shownName}"`, 'X-Frame-Options': 'SAMEORIGIN', 'Content-Security-Policy': VIEW_CSP,
      ...(tag ? { ETag: tag } : {}), ...named,
    });
  }
  match = new RegExp(`^/api/encounters/(${UUID})/(answers|decisions|stop|resume|retry|reports)$`).exec(route);
  if (match) {
    const doc = encounterFor(match[1]);
    if (!doc) return apiError(res, 404, 'Not found.');
    if (method !== 'POST') return apiError(res, 405, 'Method not allowed.');
    const body = parseJson(await readBody(req));
    if (!body) return apiError(res, 400, 'This could not be saved. Reload the page and try again.');
    return handleChange(res, doc, match[2], body, session);
  }
  match = new RegExp(`^/api/reports/(${UUID})/download$`).exec(route);
  if (match && method === 'GET') {
    const report = reports.get(match[1]);
    if (!report) return apiError(res, 404, 'Not found.');
    return send(res, 200, report.content, { 'Content-Type': report.type, 'Content-Disposition': `attachment; filename="${report.filename}"` });
  }
  return apiError(res, 404, 'Not found.');
}

// Whether `round` is the number of `doc`'s latest coding review and that review has finished: what a decision and a
// download must name.
function latestFinished(doc, round) {
  return doc.progress?.phase === 'done' && Number.isInteger(doc.round?.number) && round === doc.round.number;
}

// [status, payload] of POST decisions on `doc`, as the server answers it: 409 CHANGED unless `round` is the number of the
// document's latest coding review, that review has finished, `line` is one of its lines - a code line, or (release 3,
// R3-9) a diagnosis line - and `code` is that line's code; then the line's own allowed actions, the exact approval
// statement of its kind (a diagnosis's diagnosis_acknowledgement, a code's acknowledgement, never the other), and for
// an Undo the id of the line's current decision (an Undo naming another one is 409 CHANGED: it would undo a decision
// the member never saw). Nothing here changes a fixture.
function decisionAnswer(doc, body, session) {
  const diagnoses = doc.diagnoses || [];
  const line = latestFinished(doc, body.round) ? [...(doc.codes || []), ...diagnoses].find(item => item.line === body.line) : null;
  if (!line || line.code !== body.code) return [409, { error: CHANGED, details: {} }];
  if (!ACTIONS.has(body.action)) return [400, { error: 'Choose approve, reject or undo.', details: {} }];
  if (!line.allowed_actions.includes(body.action)) return [409, { error: 'This action is not available for this line right now.', details: {} }];
  if (body.action === 'revoke' && (typeof body.decision !== 'string' || body.decision !== line.decision?.id)) return [409, { error: CHANGED, details: {} }];
  const attestation = diagnoses.includes(line) ? session.diagnosis_acknowledgement : session.acknowledgement;
  if (body.action === 'approve' && body.acknowledgement !== attestation) return [400, { error: 'An approval needs the exact confirmation statement.', details: {} }];
  return [201, { line: line.line, code: line.code, id: crypto.randomUUID(), action: body.action, by: session.user.label, at: iso(Date.now()), note: typeof body.note === 'string' ? body.note : '' }];
}

// [status, payload] of POST reports on `doc`, as the server answers it: 400 (the server's sentence) for a pair it does not
// make (a draft or approved PDF, or the approved Excel file: exports.makes, D437; a draft spreadsheet is refused before
// the round is read, as there); 409 CHANGED unless `round` is the number of the document's latest coding review and that review has
// finished; 409 with the readiness blockers when the download asked for is not available; else 201 with the report as
// the page lists it. The download is a mock (registered in `reports`): a one-page PDF made here (syntheticPdf), or a
// workbook laid out as the server's first sheet (previewWorkbook), named as the server names it - never the server's
// report; nothing here changes a fixture.
const FORMAT_REQUIRED = 'Choose a draft or an approved PDF report, or the approved Excel file.';
const XLSX_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';
const REPORT_TYPES = { pdf: 'application/pdf', xlsx: XLSX_TYPE };
const PREVIEW_MARKER = 'SYNTHETIC - NOT FOR BILLING';
const SHEET_HEADERS = ['No.', 'CPT® code', 'Modifiers', 'Units', 'Date of service', 'Approved by', 'Approved at (UTC)', 'Review type',
  'Line', 'Encounter', 'Evidence in the PDF', 'Diagnoses', 'Second check suggests', 'Notes'];
const DX_SHEET_HEADERS = ['No.', 'Letter', 'ICD-10-CM code', 'Official title', 'Line', 'ICD-10-CM release', 'Approved by',
  'Approved at (UTC)', 'Review type', 'Official list note', 'Encounter'];

// The preview's Excel file: the server's layout (studio/physician_xlsx.py, its second writer) - on the first sheet its
// marker in A1, a title in A2, row 3 empty, the fourteen headers in row 4, from row 5 the document's codes whose decision
// is approve, in order, their codes in B, then an empty row, the AMA's line (studio/ama.py, as the site prints it) and
// the marker; on the third, the diagnoses whose decision is approve, their codes in C from row 5, each numbered in A on
// from the codes, as the PDF numbers them (the independent refutation's truth-0) - every cell an inline
// string, its entries stored (storedZip). So the walk's reader (ops/walk.cjs xlsxProblems) meets here the layout it
// meets from the server. A mock, not the server's file.
function previewWorkbook(doc) {
  const esc = value => String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const cell = (ref, value) => `<c r="${ref}" s="2" t="inlineStr"><is><t xml:space="preserve">${esc(value)}</t></is></c>`;
  const row = (number, cells) => `<row r="${number}">${cells.join('')}</row>`;
  const head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
  const main = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main';
  const rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships';
  const sheet = rows => `${head}<worksheet xmlns="${main}" xmlns:r="${rel}"><sheetData>${rows.join('')}</sheetData></worksheet>`;
  const close = last => [row(last - 1, [cell(`A${last - 1}`, amaLine())]), row(last, [cell(`A${last}`, PREVIEW_MARKER)])];
  const approved = (doc.codes || []).filter(code => code.decision?.action === 'approve');
  const last = approved.length + 7;
  const codes = sheet([row(1, [cell('A1', PREVIEW_MARKER)]), row(2, [cell('A2', 'Approved CPT® codes · CPT Studio preview mock download')]),
    row(4, SHEET_HEADERS.map((header, index) => cell(`${'ABCDEFGHIJKLMN'[index]}4`, header))),
    ...approved.map((code, index) => row(index + 5, [cell(`A${index + 5}`, index + 1), cell(`B${index + 5}`, code.code), cell(`I${index + 5}`, code.line ?? '')])),
    ...close(last)]);
  const about = sheet([row(1, [cell('A1', PREVIEW_MARKER)]), row(2, [cell('A2', 'Report'), cell('B2', 'Approved CPT® codes')]), ...close(4)]);
  const diagnoses = (Array.isArray(doc.diagnoses) ? doc.diagnoses : []).filter(dx => dx?.decision?.action === 'approve');
  const third = sheet([row(1, [cell('A1', PREVIEW_MARKER)]), row(2, [cell('A2', 'Approved diagnoses (ICD-10-CM) · CPT Studio preview mock download')]),
    row(4, DX_SHEET_HEADERS.map((header, index) => cell(`${'ABCDEFGHIJK'[index]}4`, header))),
    ...diagnoses.map((dx, index) => row(index + 5, [cell(`A${index + 5}`, approved.length + index + 1), cell(`C${index + 5}`, dx.code), cell(`E${index + 5}`, dx.line ?? '')])),
    row(diagnoses.length + 6, [cell(`A${diagnoses.length + 6}`, diagnoses.length ? 'The order of the diagnoses is the coding review\'s suggestion.' : 'This report lists no diagnosis.')]),
    ...close(diagnoses.length + 8)]);
  const override = name => `<Override PartName="/xl/worksheets/${name}" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`;
  const types = `${head}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>${override('sheet1.xml')}${override('sheet2.xml')}${override('sheet3.xml')}<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>`;
  const rels = `${head}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="${rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>`;
  const workbook = `${head}<workbook xmlns="${main}" xmlns:r="${rel}"><sheets><sheet name="Approved codes" sheetId="1" r:id="rId1"/><sheet name="About this file" sheetId="2" r:id="rId2"/><sheet name="Approved diagnoses" sheetId="3" r:id="rId4"/></sheets></workbook>`;
  const workbookRels = `${head}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="${rel}/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="${rel}/worksheet" Target="worksheets/sheet2.xml"/><Relationship Id="rId3" Type="${rel}/styles" Target="styles.xml"/><Relationship Id="rId4" Type="${rel}/worksheet" Target="worksheets/sheet3.xml"/></Relationships>`;
  const styles = `${head}<styleSheet xmlns="${main}"><fonts count="1"><font/></fonts><fills count="1"><fill/></fills><borders count="1"><border/></borders><cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/><xf numFmtId="0" fontId="0" fillId="0" borderId="0" quotePrefix="1"/></cellXfs></styleSheet>`;
  return storedZip([['[Content_Types].xml', types], ['_rels/.rels', rels], ['xl/workbook.xml', workbook], ['xl/_rels/workbook.xml.rels', workbookRels],
    ['xl/styles.xml', styles], ['xl/worksheets/sheet1.xml', codes], ['xl/worksheets/sheet2.xml', about], ['xl/worksheets/sheet3.xml', third]]
    .map(([name, text]) => [name, Buffer.from(text, 'utf8')]));
}

function reportAnswer(doc, body) {
  if (!['draft', 'approved'].includes(body.kind) || typeof body.fmt !== 'string' || !Object.hasOwn(REPORT_TYPES, body.fmt)
    || (body.fmt === 'xlsx' && body.kind !== 'approved')) return [400, { error: FORMAT_REQUIRED, details: {} }];
  if (!latestFinished(doc, body.round)) return [409, { error: CHANGED, details: {} }];
  if (body.kind === 'approved' && doc.readiness?.approved !== true) {
    return [409, { error: 'The approved download is not available yet.', details: { blockers: doc.readiness?.blockers || [] } }];
  }
  if (body.kind === 'draft' && doc.readiness?.draft !== true) return [409, { error: 'Nothing can be downloaded yet.', details: { blockers: doc.readiness?.blockers || [] } }];
  const id = crypto.randomUUID();
  const stamp = new Date().toISOString().replace(/[-:]/g, '').slice(0, 15);  // the server's UTC stamp, YYYYMMDDTHHMMSS
  const filename = body.fmt === 'xlsx' ? `CPT-Studio-approved-r${body.round}-${stamp}.xlsx` : `cpt-studio-preview-${body.kind}.${body.fmt}`;
  const lines = [PREVIEW_MARKER, `CPT Studio preview mock download (${body.kind}).`, 'The real download is built by the server from the saved decisions.'];
  const content = body.fmt === 'xlsx' ? previewWorkbook(doc) : syntheticPdf([lines]);
  reports.set(id, { content, filename, type: REPORT_TYPES[body.fmt] });
  return [201, { id, kind: body.kind, fmt: body.fmt, filename, generated_at: iso(Date.now()), download_url: `/api/reports/${id}/download`, current: true }];
}

// A download the preview registered: {content, filename, type}, or null.
function reportFile(id) {
  return reports.get(id) || null;
}

function handleChange(res, doc, action, body, session) {
  if (action === 'answers') {
    const [status, payload] = answersAnswer(doc, body, session);
    return json(res, status, payload);
  }
  if (action === 'decisions') {
    const [status, payload] = decisionAnswer(doc, body, session);
    return json(res, status, payload);
  }
  if (action === 'stop') return doc.progress?.can_stop ? json(res, 200, { stopped: true }) : apiError(res, 409, 'Nothing is running for this document.');
  if (action === 'resume') return doc.progress?.can_resume ? json(res, 201, { resumed: true }) : apiError(res, 409, 'There is nothing to resume for this document.');
  if (action === 'retry') {
    const [status, payload] = retryAnswer(doc);
    return json(res, status, payload);
  }
  const [status, payload] = reportAnswer(doc, body);
  return json(res, status, payload);
}

async function handle(req, res) {
  let url;
  try {
    url = new URL(req.url, `http://${HOST}`);
  } catch {
    return send(res, 400, 'Bad request');
  }
  if (url.pathname.startsWith('/api/')) return handleApi(req, res, url);
  if (req.method === 'POST' && url.pathname === '/__preview__/reset') {
    uploads.clear();
    plays.clear();
    flags.outdated = false;
    flags.offline = false;
    flags.unrecorded = false;
    flags.release3 = false;
    flags.hold = false;
    billingRequests.clear();
    billingUploads.clear();
    return send(res, 204, '');
  }
  // release 3 (D-X-72): uploads played through the answer step; the automatic round on the played upload; the hold
  if (req.method === 'POST' && url.pathname === '/__preview__/release3') {
    flags.release3 = true;
    return send(res, 204, '');
  }
  if (req.method === 'POST' && url.pathname === '/__preview__/hold') {
    flags.hold = true;
    return send(res, 204, '');
  }
  if (req.method === 'POST' && url.pathname === '/__preview__/automatic') {
    if (!beginAutomatic(fixtures.reading.id)) return send(res, 409, 'Upload a document after POST /__preview__/release3 first.');
    return send(res, 204, '');
  }
  if (req.method === 'POST' && url.pathname === '/__preview__/outdated') {
    flags.outdated = true;
    return send(res, 204, '');
  }
  if (req.method === 'POST' && url.pathname === '/__preview__/offline') {
    flags.offline = true;
    return send(res, 204, '');
  }
  if (req.method === 'POST' && url.pathname === '/__preview__/unrecorded') {
    flags.unrecorded = true;
    return send(res, 204, '');
  }
  if (req.method === 'POST' && (url.pathname === '/__preview__/reconvert' || url.pathname === '/__preview__/reread')) {
    reconvert(url.pathname === '/__preview__/reconvert');
    return send(res, 204, '');
  }
  if (req.method === 'GET' && url.pathname === '/') {
    // the shell as studio.views.index renders it, carrying the session GET /api/session would answer this request
    const session = sessionFor(req);
    const shell = renderTemplate('index.html', { specialty: fixtures.session.workspace.specialty, session_json: JSON.stringify(session) });
    return send(res, 200, shell, {
      'Content-Type': 'text/html; charset=utf-8', 'Set-Cookie': `cptstudio_csrf=${CSRF}; Path=/; SameSite=Strict`,
    });
  }
  if (url.pathname === '/login/') {
    if (req.method === 'POST') return send(res, 302, '', { Location: '/' });
    const context = { error: url.searchParams.has('error') ? 'The username or password is not correct.' : '', username: url.searchParams.get('username') || '', next: url.searchParams.get('next') || '' };
    return send(res, 200, renderTemplate('login.html', context), {
      'Content-Type': 'text/html; charset=utf-8', 'Set-Cookie': `cptstudio_csrf=${CSRF}; Path=/; SameSite=Strict`,
    });
  }
  if (req.method === 'POST' && url.pathname === '/logout/') return send(res, 302, '', { Location: '/login/' });
  if (url.pathname === '/session/activity') {
    // as the site answers it: a POST past the CSRF check, any other method 405
    if (req.method !== 'POST') return send(res, 405, '', { Allow: 'POST', 'Content-Type': 'text/html; charset=utf-8' });
    if (req.headers['x-csrftoken'] !== CSRF) {
      return send(res, 403, '<h1>Forbidden (403)</h1><p>CSRF verification failed. Request aborted.</p>', { 'Content-Type': 'text/html; charset=utf-8' });
    }
    return json(res, 200, ACTIVITY);
  }
  const name = url.pathname.startsWith('/static/studio/') ? url.pathname.slice('/static/studio/'.length) : '';
  if (req.method === 'GET' && Object.hasOwn(STATIC_TYPES, name)) {
    return send(res, 200, fs.readFileSync(path.join(STATIC, name)), { 'Content-Type': STATIC_TYPES[name] });
  }
  if (req.method === 'GET' && PDF_LIB_FILES.has(name)) return sendLibraryFile(res, name);
  // Dictation Studio (DS-28): a stub of its page, with the header its view sets on that page alone (the site's other
  // answers keep microphone=()), and its three files; the preview mocks none of Dictation's API
  if (req.method === 'GET' && url.pathname === '/dictation/') {
    const stub = { idle_seconds: 900, cap_seconds: 43200, warning_seconds: 120, session: '', preroll_ms: 400, postroll_ms: 300,
      print_name: 'Dr Preview Synthetic', templates_json: JSON.stringify([{ id: 'gi.colonoscopy', version: 1, title: 'Colonoscopy', cues: [], lines: [] }]) };
    return send(res, 200, renderTemplate(path.join('..', '..', '..', 'dictation', 'templates', 'dictation', 'page.html'), stub),
      { 'Content-Type': 'text/html; charset=utf-8', 'Permissions-Policy': 'camera=(), microphone=(self), geolocation=()' });
  }
  const dictationFile = /^\/static\/dictation\/(dictation\.js|dictation-worklet\.js|dictation\.css)$/.exec(url.pathname);
  if (req.method === 'GET' && dictationFile) {
    return send(res, 200, fs.readFileSync(path.join(ROOT, 'dictation', 'static', 'dictation', dictationFile[1])),
      { 'Content-Type': dictationFile[1].endsWith('.css') ? 'text/css; charset=utf-8' : 'text/javascript; charset=utf-8' });
  }
  return send(res, 404, 'Not found', { 'Content-Type': 'text/plain; charset=utf-8' });
}

function listen(ports) {
  fixtures = fixtures || loadFixtures();
  const [port, ...rest] = ports;
  if (port === undefined) {
    process.stderr.write('No free port.\n');
    process.exit(1);
  }
  const server = http.createServer((req, res) => {
    handle(req, res).catch(error => {
      process.stderr.write(`${req.method} ${req.url} failed: ${error.message}\n`);
      if (!res.headersSent) send(res, 500, 'Preview server error', { 'Content-Type': 'text/plain; charset=utf-8' });
    });
  });
  server.once('error', error => {
    if (error.code === 'EADDRINUSE') listen(rest);
    else throw error;
  });
  server.listen(port, HOST, () => {
    process.stdout.write(`CPT Studio dev preview (mock API, not production): http://${HOST}:${port}/ pid ${process.pid}\n`);
  });
  const stop = () => {
    server.closeAllConnections();
    server.close(() => process.exit(0));
  };
  process.once('SIGINT', stop);
  process.once('SIGTERM', stop);
}

if (require.main === module) {
  const asked = process.argv.map(arg => /^--port=(\d{2,5})$/.exec(arg)).find(Boolean);
  listen(asked ? [Number(asked[1])] : PORTS);
}

module.exports = { SYNTHETIC_DOCUMENTS, syntheticPdf, syntheticDocx, documentBytes, viewBytes, documentFor, decisionAnswer, reportAnswer, reportFile, CHANGED, FORMAT_REQUIRED, STATIC_CSP,
  viewTag, namesTag, listAnswer, searchAnswer, rowText, RECONVERTED_LINE,
  // the approved report's Excel file (owner direction D437)
  previewWorkbook, storedZip, XLSX_TYPE,
  answersAnswer, answeringStage, releaseThreeAsking, automaticAnswers, HOLD, flags, startPlay, encounterFor, beginAutomatic, plays,
  retryAnswer, withContractKeys, contractRoundKeys, renderTemplate,
  // release 4 (lane S0's contract, J1 to J5)
  STATIC_TYPES, billingStates, billingStateOf, sessionFor, billingCsv, dollars, handleBilling, billingRequests, BILLING_OFF,
  billingUploads, uploadLedgerRows,
  BILLING_CSV_HEADER, loadFixtures, setFixtures: value => { fixtures = value; billingStatesBuilt = null; }, handle,
  csrfToken: () => CSRF };
