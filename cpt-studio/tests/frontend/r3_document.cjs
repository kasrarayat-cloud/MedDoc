'use strict';
// The release-3 document of tests/frontend/app.test.cjs (R3-16, D-X-73, D-X-74): the asking fixture with every
// release-3 key filled. Shared with the structural hook reader tests/frontend/hooks_drawn.cjs (release 4, lane CU's
// round 1 repair, CU-r1-0-2; moved from app.test.cjs byte for byte), read through the contract's keys as the test reads
// every fixture (ops/dev_preview_server.cjs withContractKeys).
const fs = require('node:fs');
const path = require('node:path');
const preview = require('../../ops/dev_preview_server.cjs');

const FIXTURES = path.join(__dirname, '..', 'fixtures', 'customer');
const fixture = name => preview.withContractKeys(name, JSON.parse(fs.readFileSync(path.join(FIXTURES, name), 'utf8')));
const clone = value => JSON.parse(JSON.stringify(value));

const R3_FOUND = 'f9800000-0000-4000-8000-000000000001';
const R3_CONFLICT = 'f9800000-0000-4000-8000-000000000002';
const R3_IN_FORCE = 'f9800000-0000-4000-8000-000000000003';
const R3_WITHDRAWN = 'f9800000-0000-4000-8000-000000000004';
const R3_CHOSEN = 'f9800000-0000-4000-8000-000000000005';
const R3_PASSAGE = 'A 12 mm pedunculated polyp in the descending colon was removed.';
const R3_READING = 'The polyp was removed; the note does not say with what.';
const R3_PLANNED = 'Upper endoscopy was planned but is not recorded as performed.';
const R3_CECUM = 'The colonoscope was advanced to the cecum.';
const R3_HOLD = 'Answers found in the document are paused; answer the question yourself.';
const r3Choice = passage => `The document says: «${passage}»`;

function r3Diagnosis(line, letter, code, extra = {}) {
  return { line, letter, code, title: 'A synthetic official title', status: 'ready', status_label: 'Ready for approval', reason: 'Stated by the provider.',
    second_check: { agrees: true, reason: 'Agreed.' }, question: null, quotes: [{ text: R3_PASSAGE, page: null }],
    reference: { state: 'valid', text: 'Valid for submission in ICD-10-CM FY2027 (date of service 2026-11-05).', checked_on_read: false },
    decision: null, allowed_actions: ['approve', 'reject'], page_note: null, ...extra };
}

function r3Doc() {
  const doc = clone(fixture('encounter-awaiting-answer.json'));
  const [first, second] = doc.questions;
  first.found = { id: R3_FOUND, state: 'found', reading: R3_READING, quotes: [{ text: R3_PASSAGE, page: null }], options: [] };
  second.found = { id: R3_CONFLICT, state: 'conflicting', reading: null, quotes: [{ text: R3_PLANNED, page: null }, { text: R3_CECUM, page: null }],
    options: [{ text: R3_PLANNED, page: null, choice: r3Choice(R3_PLANNED) }, { text: R3_CECUM, page: null, choice: r3Choice(R3_CECUM) }] };
  doc.diagnoses = [r3Diagnosis('D1', 'A', 'K63.5'), r3Diagnosis('D2', 'B', 'Z12.11')];
  doc.codes[0].diagnoses = [{ letter: 'A', line: 'D1', code: 'K63.5' }, { letter: 'B', line: 'D2', code: 'Z12.11' }];
  doc.codes[0].second_check_diagnoses = [{ letter: 'B', line: 'D2', code: 'Z12.11' }, { letter: null, line: 'D9', code: null }];
  doc.codes[1].reference = { text: 'Z1211 also reads as ICD-10-CM Z12.11; if it was meant as a diagnosis, it belongs with the diagnoses.' };
  doc.answers = [
    { question: 'Was a biopsy taken?', answer: '', by: 'Reviewer', at: '2026-11-20T09:00:00Z', kind: 'found', id: R3_IN_FORCE,
      quotes: [{ text: R3_PASSAGE, page: null }], reading: 'A biopsy was taken.', withdrawn: null, can_change: true },
    { question: 'How many polyps?', answer: '', by: 'CPT Studio', at: '2026-11-20T09:01:00Z', kind: 'found', id: R3_WITHDRAWN,
      quotes: [{ text: R3_CECUM, page: null }], reading: 'Two.', withdrawn: '2026-11-22T10:00:00Z', can_change: true },
    { question: 'Which site?', answer: r3Choice(R3_CECUM), by: 'Reviewer', at: '2026-11-20T09:02:00Z', kind: 'chosen', id: R3_CHOSEN,
      quotes: [{ text: R3_CECUM, page: null }], reading: null, withdrawn: null, can_change: false },
  ];
  doc.service_date_corrected = { date: '2026-11-06', by: 'Owner', at: '2026-11-21T09:00:00Z' };
  doc.can_correct_date = true;
  return doc;
}

module.exports = { R3_FOUND, R3_CONFLICT, R3_IN_FORCE, R3_WITHDRAWN, R3_CHOSEN, R3_PASSAGE, R3_READING, R3_PLANNED, R3_CECUM, R3_HOLD, r3Choice, r3Diagnosis, r3Doc };
