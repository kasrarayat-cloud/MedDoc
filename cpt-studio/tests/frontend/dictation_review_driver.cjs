'use strict';
/*
 * What the server answers for a document in review, as small objects copied from its real answers (synthetic). The page's
 * node tests (dictation.test.cjs) and its browser scenarios (dictation_page_browser.cjs) draw these same documents.
 */
const ID = '0b6f6a2e-3c1d-4f7a-9e2b-5d8c7a6b4e3f';
const DIGEST = 'a'.repeat(64);
const COLONOSCOPY = { id: 'gi.colonoscopy', name: 'Colonoscopy', kind: 'procedure', coded: true, auto: true, sure: true };
const LETTER = { id: 'general.letter', name: 'Referral or results letter', kind: 'letter', coded: false, auto: false, sure: true };

const lineOf = (id, words, from, more = {}) => ({ id, text: words, from, by: 'agent', para: false, ...more });
const rowOf = (id, cells, from) => ({ id, cells, from, by: 'agent' });
const sectionOf = (id, title, as, more = {}) => ({ id, title, heading: title.toUpperCase(), as, lines: [], columns: [], rows: [], ...more });
const fieldOf = (name, label, value, more = {}) => ({ name, label, value, shown: value, required: false, problem: '', heard: '', heard_shown: '', ...more });
const saidOf = (label, words, start, end) => ({ label, text: words, start_ms: start, end_ms: end });
const findingOf = (id, kind, section, line, note, said, act, fix, more = {}) => (
  { id, kind, section, line, after: '', note, said, do: act, fix, answered: '', earlier: false, ...more });

// A colonoscopy report that waits for its doctor: a table, four things to check, and a date of birth and a referring
// clinician not typed but heard in the words.
function needsYou() {
  return {
    id: ID, state: 'review', failure_kind: '', client_key: '7c9e6679-7425-40de-944b-e07fc1f90ae7', choose_mode: 'auto',
    template: { id: 'gi.colonoscopy', version: 1, name: 'Colonoscopy' },
    times: { started: '14 Jan 2027, 9:02 PM PST', signed: null, deletion: 'Deleted on 13 Feb if not signed' },
    audio: { parts: 1, bytes: 96044, ms: 3000 }, files: { pdf: false, docx: false }, coded_document: null, coding_waits: false,
    processing: { job: { kind: 'check_note', state: 'succeeded' }, responding: true },
    transcript: { machine: null, machine_sha256: 'c'.repeat(64), doctor: { text: 'as said', segments: [
      saidOf('S1', 'Screening colonoscopy, average risk.', 0, 900), saidOf('S2', 'Six millimeter polyp in the ascending colon, cold snare.', 1000, 2000),
      saidOf('S3', 'Repeat in three years.', null, null), saidOf('S4', 'Doctor Rivera sent her.', 2100, 2600)] } },
    review: {
      schema: 'dictation-review@1', dictation: ID, signed: false, draft: 2, revision: 5,
      type: { ...COLONOSCOPY, sure: false }, print_name: 'Dr Synthetic Signer', clinician: 'Endoscopist',
      fields: [fieldOf('patient', 'Patient', 'ZZPATIENTZZ Synthetic', { required: true }),
        fieldOf('date_of_birth', 'Date of birth', '', { required: true, problem: 'date', heard: '1970-01-31', heard_shown: '31 Jan 1970' }),
        fieldOf('date_of_service', 'Date of service', '2027-01-14', { required: true, shown: '14 Jan 2027' }),
        fieldOf('place_of_service', 'Place of service', 'Synthetic Endoscopy Center'),
        fieldOf('referring_clinician', 'Referring clinician', '', { heard: 'Dr Rivera', heard_shown: 'Dr Rivera' }),
        fieldOf('insurance', 'Insurance', 'commercial')],
      note: { title: 'Colonoscopy Report', sections: [
        sectionOf('T1', 'Indication', 'text', { lines: [lineOf('N1', 'Average-risk screening.', ['S1']), lineOf('N2', 'No symptoms.', ['S1']),
          lineOf('N3', 'She tolerated it well.', [], { para: true })] }),
        sectionOf('T2', 'Polyps', 'table', { columns: ['Location', 'Size', 'Removal'],
          rows: [rowOf('N4', ['Ascending colon', '16 mm', 'Cold snare'], ['S2'])], lines: [lineOf('N5', 'It was retrieved.', ['S2'])] }),
        sectionOf('T3', 'Plan', 'list', { lines: [lineOf('N6', 'Repeat colonoscopy in three years.', ['S3']),
          lineOf('N7', 'Start omeprazole 20 mg daily.', [])] })] },
      letterhead: { practice: 'Synthetic Practice',
        lines: ['100 Synthetic Way', 'Phone: (555) 010-0100 \u00b7 Fax: (555) 010-0101'] },
      by_hand: false, not_said: ['Withdrawal time'], changed: null, asked: '',
      check: { state: 'done', compared: false, typed: false, findings: [
        findingOf('F1', 'changed', 'T2', 'N4', 'The polyp was said to be 6 mm; the row says 16 mm.', ['S2'], 'replace', ['Ascending colon', '6 mm', 'Cold snare']),
        findingOf('F2', 'added', 'T3', 'N7', 'Omeprazole was not said.', [], 'remove', ''),
        findingOf('F3', 'missing', 'T3', '', 'You said Doctor Rivera sent her; the document does not say it.', ['S4'], 'add', 'Referred by Dr. Rivera.'),
        findingOf('F4', 'unclear', 'T3', 'N6', 'Was it three years?', ['S3'], '', '')] },
      open: { fields: ['date_of_birth'], findings: ['F1', 'F2', 'F3', 'F4'] }, can_sign: false, shown_sha256: '', passkey: '',
    },
  };
}

// The same document with nothing left to do.
function signable(review = {}) {
  const detail = needsYou();
  for (const finding of detail.review.check.findings) finding.answered = 'kept';
  Object.assign(detail.review.fields[1], { value: '1970-01-01', shown: '1 Jan 1970', problem: '' });
  Object.assign(detail.review, { open: {}, can_sign: true, shown_sha256: DIGEST, type: COLONOSCOPY }, review);
  return detail;
}

// A dictated letter: one section, which prints without a heading.
function letter() {
  return signable({ type: LETTER, note: { title: 'Letter', sections: [
    sectionOf('T1', '', 'text', { lines: [lineOf('N1', 'Dear Dr. Rivera,', ['S1']), lineOf('N2', 'Thank you for sending her.', ['S4'], { para: true })] })] } });
}

// The signed document an addendum adds to, as the pages of both carry it, and an addendum to it with nothing to do.
const FIRST_ID = '2c4e6a8b-1d3f-4b5c-8e7a-9f0b1c2d3e4f';
const ADDENDUM = { id: 'addendum', name: 'Addendum', kind: 'report', coded: false, auto: false, sure: true };
const firstDocument = (addenda = []) => ({ id: FIRST_ID, title: 'Colonoscopy Report', reference: 'DS-7Q2K9',
  signed: '14 Jan 2027, 9:30 PM PST', addenda,
  fields: signable().review.fields.map(({ name, label, value, shown }) => ({ name, label, value, shown })) });

function addendum(review = {}) {
  const line = lineOf('N1', 'Under Polyps, the size of the polyp is given as 16 mm. The correct size is 6 mm.', ['S2']);
  return { ...signable({ type: ADDENDUM,
    adds_to: { label: 'Addendum to', text: 'Colonoscopy Report, DS-7Q2K9, signed 14 Jan 2027, 9:30 PM PST' },
    note: { title: 'Addendum: Colonoscopy Report',
      sections: [sectionOf('T1', 'Correction', 'text', { lines: [line] })] },
    ...review }),
  choose_mode: 'doctor', template: { id: 'addendum', version: 1, name: 'Addendum' }, document: firstDocument() };
}

// A document with everything on it at once: findings of every sort, marks, problems, a change that was made, one that was
// not, and a kept document after a failed one.
function crowded() {
  const detail = needsYou();
  const { review } = detail;
  Object.assign(detail, { failure_kind: 'busy', processing: { job: { kind: 'write_note', state: 'failed' }, responding: true } });
  review.check.findings.push(
    findingOf('F5', 'misplaced', 'T3', 'N1', 'It belongs to the plan.', ['S1'], 'move', '', { after: 'N6', earlier: true }),
    findingOf('F6', 'changed', '', 'title', 'Another title was said.', [], 'replace', 'Endoscopy Report'),
    findingOf('F7', 'unclear', 'T3', 'T3', 'Which plan?', [], '', ''),
    findingOf('F8', 'unclear', 'T2', 'T2', 'Is the second column the size?', ['S2'], '', ''));
  Object.assign(review, {
    asked: 'Make it a table', changed: { asked: 'Move the plan up', title: true, lines: ['N1'], gone: ['A line that went.'], moved: false },
    open: { ...review.open, name: ['unset'], findings: review.check.findings.map(finding => finding.id),
      problems: [{ code: 'character', part: 'title', section: '', line: '', what: 'GRINNING FACE' },
        { code: 'character', part: 'heading', section: 'T1', line: '', what: 'GRINNING FACE' },
        { code: 'character', part: 'columns', section: 'T2', line: '', what: 'GRINNING FACE' },
        { code: 'too_wide', part: 'line', section: 'T2', line: 'N4', what: 'Longword' }] } });
  return detail;
}

module.exports = { ID, DIGEST, COLONOSCOPY, LETTER, lineOf, rowOf, sectionOf, fieldOf, saidOf, findingOf, needsYou, signable, letter, crowded,
  FIRST_ID, firstDocument, addendum };
