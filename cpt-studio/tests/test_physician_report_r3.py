"""Release 3, lane U (FEATURES-SPEC R3-17; the lead's U-Q1 and U-Q4): the reports a doctor downloads, as PDFs.

Held here:
- flags-off identity (U-Q4): a round with no release-3 content - no diagnosis, no answer found in the document - gives
  release 2's snapshot and release 2's PDF, byte for byte, @3. "Release 2's" is release 2's own exports.py,
  physician_report.py and physician_pdf.py, vendored under tests/fixtures/release-2/ and each checked against its git
  blob before it is loaded, so the comparison runs wherever the tests run (lane C's tests/support/release2.py pattern);
- what a report adds, @4: the Diagnoses section (letters A.. in the coding review's order; the approved report lists the
  approved diagnoses only, re-lettered among themselves, and prints "not approved" for a pointer to one that is not), each
  code line's letters with the second check's where they differ and its CPT-line fact, the official-list note as the page
  computes it, the sentence that the order and pointers are the coding review's suggestion (D-F-32), the draft's answers
  found in the document (passages as the document's words, readings labelled as the coding review's, who acted on which),
  the approved report's answers this coding review used (found, typed, chosen) with the addendum sentence and the lines a
  chosen answer affects, and the corrected date of service - all shown by the round's own ICD-10 mode (U-Q1);
- the customer scanner's reading of those PDFs (ops/scan_customer.py): the document's words set aside, the reading never.
The other lanes' rows are doubles of their contracts (lane C's diagnosis rows and jobs.round_icd10, lane A's found
answers and their acts, lane R's check); phase U2's merged-tree cases are listed in laneU AFTER-HOLD.md. Synthetic data.
"""
import copy
import hashlib
import io
import sys
import types
import uuid
from datetime import datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.test import TestCase
from pypdf import PdfReader

from studio import audit, customer, decisions, exports, jobs, models, physician_report, state
from tests.support import rounds as r

Round = models.CodingRound
DRAFT, APPROVED = exports.DRAFT, exports.APPROVED
T0 = datetime(2026, 11, 20, 8, 0, tzinfo=dt_timezone.utc)
FIXTURES = Path(settings.BASE_DIR) / 'tests' / 'fixtures' / 'release-2'
# release 2's git blobs at a680d837b0d1e9895683cb1eb27b3dc59a1af03e
BLOBS = {'exports.py': 'f991f23f2f3bf39c819e8408e87a87201d6d0b64',
         'physician_report.py': '57e5334f424e8f4b594f9b283aa3e266effca03c',
         'physician_pdf.py': '7d1b9720404b8019eb25efee389196fd38e21e46'}
_ORACLES: dict = {}


# --- release 2's report, as the oracle ---------------------------------------------------------------------------------

def _blob_id(data: bytes) -> str:
    return hashlib.sha1(b'blob %d\x00' % len(data) + data).hexdigest()


def _source(name: str) -> str:
    """Release 2's studio/<name> (tests/fixtures/release-2/<name>.txt), which must be its git blob: never skipped."""
    data = (FIXTURES / f'{name}.txt').read_bytes()
    if _blob_id(data) != BLOBS[name]:
        raise AssertionError(f"tests/fixtures/release-2/{name}.txt is not release 2's blob {BLOBS[name]}")
    return data.decode('utf-8')


def _replaced(text: str, anchor: str) -> str:
    if text.count(anchor) != 1:
        raise AssertionError(f"release 2's module no longer reads {anchor.strip()!r} as this oracle expects")
    return text.replace(anchor, '\n')


def _exec(name: str, text: str, names: dict) -> types.ModuleType:
    module_name = f'laneu_release_2_{name}'
    module = types.ModuleType(module_name)
    module.__dict__.update(names)
    module.__dict__['__file__'] = str(Path(settings.BASE_DIR) / 'studio' / f'{name}.py')  # the shipped report fonts
    sys.modules[module_name] = module  # a dataclass reads its module's namespace through sys.modules
    exec(compile(text, f'release-2 studio/{name}.py', 'exec'), module.__dict__)  # noqa: S102 - the oracle
    return module


def oracle(name: str) -> types.ModuleType:
    """Release 2's studio module ``name`` - 'physician_pdf', 'physician_report' or 'exports' - loaded once from its pinned
    fixture. Its relative imports are answered by today's customer, decisions, models, audit and state (which keep
    release 2's behaviour for a round with no release-3 content: the point under test), except that release 2's report
    draws with release 2's physician_pdf and release 2's exports names release 2's physician_report."""
    if name in _ORACLES:
        return _ORACLES[name]
    if name == 'physician_pdf':
        loaded = _exec(name, _source('physician_pdf.py'), {})
    elif name == 'physician_report':
        text = _replaced(_source('physician_report.py'), 'from . import customer, decisions, models\n')
        text = _replaced(text, 'from . import physician_pdf as pdf\n')
        loaded = _exec(name, text, {'customer': customer, 'decisions': decisions, 'models': models,
                                    'pdf': oracle('physician_pdf')})
    else:
        text = _replaced(_source('exports.py'),
                         'from . import audit, customer, decisions, models, physician_report, state\n')
        loaded = _exec(name, text, {'audit': audit, 'customer': customer, 'decisions': decisions, 'models': models,
                                    'physician_report': oracle('physician_report'), 'state': state})
    _ORACLES[name] = loaded
    return loaded


# --- doubles of the stored rows ------------------------------------------------------------------------------------------

MEMBER = SimpleNamespace(pk=uuid.uuid4(), label=lambda: 'Dana Reviewer')
AGENT = SimpleNamespace(pk=uuid.uuid4(), label=lambda: 'Review agent (automated agent)')
USER = SimpleNamespace(label=lambda: 'Dana Reviewer')


def decided(action='approve', who=MEMBER, kind='human', at=T0):
    return SimpleNamespace(pk=uuid.uuid4(), action=action, reviewer=who, reviewer_id=who.pk, reviewer_kind=kind,
                           created_at=at, note='')


def encounter_double(*, event=None):
    """What the snapshot and the report read of an encounter: its title, its practice's specialty, its uploaded file (none:
    a pasted text) and, for the corrected date, its newest encounter.service_date_corrected audit row."""
    chain = SimpleNamespace(first=lambda: event)
    return SimpleNamespace(pk=uuid.uuid4(), title='Synthetic colonoscopy note',
                           workspace=SimpleNamespace(category=SimpleNamespace(name='Gastroenterology')),
                           files=SimpleNamespace(order_by=lambda *names: SimpleNamespace(first=lambda: None)),
                           audit_events=SimpleNamespace(filter=lambda **kw: SimpleNamespace(
                               select_related=lambda *names: SimpleNamespace(order_by=lambda *names: chain))))


def round_double(codes, *, diagnoses=None, cpt_lines=None, questions=(), problems=(), citations=None, context=None,
                 number=2, trigger=Round.ANSWERS):
    return SimpleNamespace(pk=uuid.uuid4(), number=number, trigger=trigger, state=Round.DONE, codes=list(codes),
                           questions=list(questions), problems=list(problems), citations=citations or {},
                           context=context or {'service_date': '2026-10-03', 'insurance': 'medicare'},
                           finished_at=T0, created_at=T0 - timedelta(minutes=5), started_at=T0 - timedelta(minutes=5),
                           checker_result={}, reader_result={}, revision=SimpleNamespace(number=1),
                           diagnoses=diagnoses,
                           diagnosis_reference={'cpt_lines': cpt_lines} if cpt_lines is not None else None)


def flat(data: bytes) -> str:
    """The PDF's text, every page, white space squeezed."""
    return ' '.join(' '.join(page.extract_text() or '' for page in PdfReader(io.BytesIO(data)).pages).split())


def round_icd10_double(round_):
    """lane C's jobs.round_icd10 (D-X-54), for a tree without it: the context's 'icd10' when it is 'on' or 'checker'."""
    mode = (round_.context if isinstance(round_.context, dict) else {}).get('icd10')
    return mode if mode in ('on', 'checker') else None


ROUND_ICD10 = getattr(jobs, 'round_icd10', None) or round_icd10_double


# --- flags-off identity (U-Q4) ---------------------------------------------------------------------------------------------

class ReleaseTwoParityTests(TestCase):
    """A round with no release-3 content: the snapshot's release-2 keys and the PDF are release 2's, byte for byte, and
    the report says @3. The round doubles carry release 2's context (no ICD-10 mode) and the encounter no found answer."""

    def rounds(self):
        quote = 'A 9 mm polyp in the sigmoid colon was removed with a cold snare.'
        codes = [r.row('45385', 'ready', line='L1', reason='A polyp was removed by cold snare.'),
                 r.row('45380', 'needs_review', line='L2', agrees=False, reason='A biopsy is documented.',
                       check_reason='The second check reads it as part of the polypectomy.'),
                 r.row('45378', 'needs_answer', line='L3', question='Was the cecum reached?'),
                 r.row('99999', 'not_supported', line='L4', reason='Not documented.')]
        questions = [{'id': 'q1', 'text': 'Was the cecum reached?', 'lines': ['L3'], 'source': 'reader'}]
        current = {'L1': decided(), 'L2': decided('reject')}
        agent = {'L1': decided(who=AGENT, kind='agent'), 'L2': decided()}
        return [
            ('answered', round_double(codes, questions=questions, problems=['The signature is missing.'],
                                      citations={'L1': [{'text': quote, 'page': 2, 'source': 'reader'}]}), current),
            ('agent', round_double(codes[:2], citations={'L1': [{'text': quote, 'page': 1}]}), agent),
            ('typed answers only, with ICD-10 off', round_double(codes[:1], context={
                'service_date': '2026-10-03', 'insurance': 'commercial',
                'answers': [{'question': 'Was the cecum reached?', 'answer': 'Yes.'}]}), {'L1': decided()}),
        ]

    def test_a_report_with_no_release_3_content_is_release_2s_byte_for_byte(self):
        r2_exports, r2_report = oracle('exports'), oracle('physician_report')
        now = T0 + timedelta(hours=1)
        for name, round_, current in self.rounds():
            for kind in (DRAFT, APPROVED):
                with self.subTest(case=name, kind=kind), mock.patch.object(jobs, 'round_icd10', ROUND_ICD10, create=True):
                    encounter = encounter_double()
                    expected = r2_exports.snapshot(encounter, round_, current, kind, USER, now)
                    snap = exports.snapshot(encounter, round_, current, kind, USER, now)
                    self.assertIs(snap['release_3']['shown'], False)
                    self.assertEqual({key: value for key, value in snap.items() if key != 'release_3'}, expected)
                    made = physician_report.render(snap, encounter=encounter, round_=round_)
                    self.assertEqual(made, r2_report.render(expected, encounter=encounter, round_=round_))
                    self.assertIn('cpt-studio-customer-export@3', flat(made))

    def test_the_oracle_is_release_2s_own_files(self):
        for name, blob in BLOBS.items():
            self.assertEqual(_blob_id((FIXTURES / f'{name}.txt').read_bytes()), blob)
        # release 2's snapshot, not today's: only today's reads what release 3 adds
        self.assertNotIn('release_3_snapshot', oracle('exports').snapshot.__code__.co_names)
        self.assertIn('release_3_snapshot', exports.snapshot.__code__.co_names)


# --- what a report adds (R3-17) ---------------------------------------------------------------------------------------------

def reference(state_, text, title=None, release=None):
    return {'state': state_, 'text': text, 'written': None, 'title': title, 'release': release}


def dx(line, code, status='ready', ref=None, listed_by='reader'):
    return {'line': line, 'code': code, 'status': status, 'reason': 'Stated in the impression.', 'evidence': [],
            'question': None, 'listed_by': listed_by,
            'second_check': None if listed_by == 'checker' else {'agrees': True, 'verdict': 'agree',
                                                                 'reason': 'Agreed.'},
            'reference': ref or reference('valid', 'Valid for submission in ICD-10-CM FY2027 (date of service '
                                                   '2026-10-03).', 'A title', 'FY2027')}


def act(found, name, at, who=None):
    return SimpleNamespace(found_answer_id=found.pk, action=name, created_at=at, actor=who,
                           actor_id=who.pk if who is not None else None)


def found_row(question, quotes, *, outcome='answered', accepted=True, answer='', round_id=None, key='q1'):
    return SimpleNamespace(pk=uuid.uuid4(), round_id=round_id or uuid.uuid4(), question_key=key, question=question,
                           outcome=outcome, accepted=accepted, answer=answer, quotes=quotes)


def typed(question, answer, at, chosen_from=None):
    return SimpleNamespace(pk=uuid.uuid4(), question=question, answer=answer, answered_at=at, answered_by=MEMBER,
                           chosen_from_id=chosen_from)


SNARE = 'The polyp was removed with a cold snare.'
CECUM = 'The cecum was reached and photographed.'


class Scenario:
    """One round coded with ICD-10 on, with diagnoses, pointers, a CPT-line fact, a corrected date and answers found in
    the document of every kind - the doubles every test below reads."""

    def __init__(self):
        cpt = [r.row('45385', 'ready', line='L1'), r.row('45380', 'ready', line='L2'), r.row('Z1211', 'ready', line='L3')]
        cpt[0]['diagnosis_pointers'] = ['D1', 'D2']
        cpt[0]['second_check']['diagnosis_pointers'] = ['D2', 'D1']  # differs: shown beside (decisions-4 SHAPES)
        cpt[1]['diagnosis_pointers'] = ['D3', 'D9']  # D3 is not approved; D9 names no diagnosis
        self.diagnoses = [
            dx('D1', 'K63.5', ref=reference('valid', 'Valid for submission in ICD-10-CM FY2027 (date of service '
                                                     '2026-10-03).', 'Polyp of colon', 'FY2027')),
            dx('D2', 'Z12.11', ref=reference('not_checked', '')),  # checked again on reading
            dx('D3', 'K57.30', status='needs_review'),
            dx('E1', 'K21.0', status='needs_review', listed_by='checker', ref=reference(
                'header', 'A category in FY2027, not valid for submission. Valid codes under it: K21.00, K21.01.',
                'Gastro-esophageal reflux disease with esophagitis', 'FY2027'))]
        self.round = round_double(
            cpt, diagnoses=self.diagnoses,
            cpt_lines={'L3': {'code': 'Z1211', 'dotted': 'Z12.11', 'state': 'valid'}},  # lane C's shape (SHAPES)
            citations={'L1': [{'text': SNARE, 'page': 2}], 'D1': [{'text': 'A 9 mm polyp was seen.', 'page': 2}]},
            context={'service_date': '2026-09-30', 'insurance': 'medicare', 'icd10': 'on',
                     'service_date_corrected': '2026-10-03'})
        created = self.round.created_at
        self.current = {'L1': decided(at=T0), 'L2': decided(at=T0), 'L3': decided(at=T0), 'D1': decided(at=T0),
                        'D2': decided(at=T0)}
        earlier = uuid.uuid4()
        self.used = found_row('How was the polyp removed?', [{'text': SNARE, 'page': 2}], answer='Removed with a cold '
                              'snare.', round_id=earlier)
        self.conflict = found_row('Was a biopsy taken?', [{'text': 'Biopsy taken.', 'page': 1},
                                                          {'text': 'No biopsy.', 'page': 2}],
                                  outcome='conflicting', round_id=earlier, key='q2')
        self.offered = found_row('Was the cecum reached?', [{'text': CECUM, 'page': 3}], answer='The cecum was reached.',
                                 round_id=self.round.pk, key='q1')
        self.rejected = found_row('Was the prep adequate?', [{'text': 'The prep was fair.', 'page': 1}],
                                  answer='The prep was adequate.', round_id=earlier, key='q3')
        self.found = customer.FoundRecord(
            {row.pk: row for row in (self.used, self.conflict, self.offered, self.rejected)},
            {self.used.pk: [act(self.used, 'used', created - timedelta(hours=1), MEMBER)],
             self.rejected.pk: [act(self.rejected, 'used', created - timedelta(hours=2), MEMBER),
                                act(self.rejected, 'rejected', created - timedelta(minutes=90), MEMBER)]})
        self.answers = [typed('Was there a second polyp?', 'No second polyp.', created - timedelta(hours=3)),
                        typed('Was a biopsy taken?', 'The document says: «No biopsy.» (page 2)',
                              created - timedelta(minutes=30), chosen_from=self.conflict.pk)]
        self.event = SimpleNamespace(actor=MEMBER, actor_id=MEMBER.pk, created_at=created - timedelta(minutes=20))
        self.encounter = encounter_double(event=self.event)

    def lists(self):
        return SimpleNamespace(check_codes=mock.Mock(return_value={'Z12.11': reference(
            'valid', 'Valid for submission in ICD-10-CM FY2027 (date of service 2026-10-03).', 'Encounter for screening '
            'for malignant neoplasm of colon', 'FY2027')}))

    def patches(self, stack):
        stack.enter_context(mock.patch.object(jobs, 'round_icd10', ROUND_ICD10, create=True))
        stack.enter_context(mock.patch.object(customer, '_icd10cm', self.lists()))
        stack.enter_context(mock.patch.object(customer, 'found_records', return_value=self.found))
        stack.enter_context(mock.patch.object(customer, 'workspace_members', return_value={MEMBER.pk}))
        stack.enter_context(mock.patch.object(exports, '_answers_before', return_value=self.answers))
        stack.enter_context(mock.patch.object(exports, '_chosen_codes', return_value={'45380'}))

    def snapshot(self, kind):
        from contextlib import ExitStack
        with ExitStack() as stack:
            self.patches(stack)
            return exports.snapshot(self.encounter, self.round, self.current, kind, USER, T0 + timedelta(hours=1))

    def report(self, kind):
        snap = self.snapshot(kind)
        return snap, physician_report.build(snap, encounter=self.encounter, round_=self.round, all_lines=3)


def details(report, code):
    return [row for row in report.rows if row.code == code][0].details


class ReportContentTests(TestCase):
    def test_the_draft_lists_every_diagnosis_with_its_letter_note_release_and_the_order_sentence(self):
        scenario = Scenario()
        snap, report = scenario.report(DRAFT)
        self.assertIs(snap['release_3']['shown'], True)
        self.assertIn(('Report format', 'PDF · cpt-studio-customer-export@4', False), report.scope)
        self.assertEqual(report.diagnoses_heading, 'Diagnoses (ICD-10-CM)')
        self.assertEqual(report.diagnoses_note, physician_report.ORDER_SENTENCE)
        self.assertEqual([row.code for row in report.diagnosis_rows], ['A K63.5', 'B Z12.11', 'C K57.30', 'D K21.0'])
        d2 = report.diagnosis_rows[1]
        self.assertTrue(any(line.endswith('Checked when this page was opened.') for line in d2.details))
        e1 = report.diagnosis_rows[3]
        self.assertIn('Official title: Gastro-esophageal reflux disease with esophagitis', e1.details)
        self.assertIn('Line E1 · ICD-10-CM FY2027', e1.details)
        self.assertEqual([row.units_shown for row in report.diagnosis_rows], [False] * 4)
        self.assertEqual([row.evidence_ref for row in report.diagnosis_rows][0], 'Evidence 04', 'numbered on')
        self.assertIn('Diagnoses: A K63.5 · B Z12.11', details(report, '45385'))
        self.assertIn('Second check suggests: B Z12.11 · A K63.5', details(report, '45385'))
        self.assertIn('Diagnoses: C K57.30 · D9 names no diagnosis', details(report, '45380'))
        self.assertIn('Z1211 is ICD-10-CM Z12.11, not a CPT or HCPCS code.', details(report, 'Z1211'))
        self.assertIn('2 diagnosis lines have no saved decision: K57.30 (D3), K21.0 (E1).', report.review_items)
        self.assertIn(('Date of service', 'Corrected by Dana Reviewer on 20 Nov 2026, 07:35 UTC: 3 Oct 2026 '
                                          '(entered at upload: 30 Sep 2026)', True), report.scope)
        self.assertEqual(report.strip[1].value, '3 Oct 2026')

    def test_the_approved_report_lists_approved_diagnoses_only_relettered_and_marks_the_rest_not_approved(self):
        snap, report = Scenario().report(APPROVED)
        self.assertEqual([row.code for row in report.diagnosis_rows], ['A K63.5', 'B Z12.11'])
        self.assertEqual([item['line'] for item in snap['release_3']['diagnoses']], ['D1', 'D2'])
        self.assertIn('Diagnoses: not approved · D9 names no diagnosis', details(report, '45380'))
        self.assertIn('Diagnoses: A K63.5 · B Z12.11', details(report, '45385'))
        self.assertEqual(report.diagnoses_note, physician_report.ORDER_SENTENCE)
        self.assertEqual(report.diagnoses_side_note, 'Only diagnoses with a current saved approval')
        self.assertIn(physician_report.CHOSEN_LINE, details(report, '45380'))
        self.assertNotIn(physician_report.CHOSEN_LINE, details(report, '45385'))

    def test_the_draft_lists_the_answers_found_as_the_page_shows_them_and_who_acted_on_which(self):
        snap, report = Scenario().report(DRAFT)
        kinds = [entry['kind'] for entry in snap['release_3']['found']]
        self.assertEqual(kinds, ['found', 'chosen', 'offered', 'acted'])
        by_question = {entry.question: entry for entry in report.answers}
        used = by_question['Question: How was the polyp removed?']
        self.assertEqual(used.lines, ('Found in the document', 'Used by Dana Reviewer on 20 Nov 2026, 06:55 UTC.'))
        self.assertEqual([(item.quote, item.locator) for item in used.evidence], [(SNARE, 'Page 2')])
        self.assertEqual(used.reading, 'The coding review read this as: Removed with a cold snare.')
        chosen = by_question['Question: Was a biopsy taken?']
        self.assertEqual(chosen.lines, ('Chosen by Dana Reviewer on 20 Nov 2026, 07:25 UTC between passages that say '
                                        'different things (pages 1, 2)',))
        self.assertEqual([item.quote for item in chosen.evidence], ['No biopsy.'])
        acted = by_question['Question: Was the prep adequate?']
        self.assertEqual((acted.evidence, acted.reading), ((), None), 'its passages are the page\'s no longer')
        self.assertEqual(acted.lines[-1], 'Marked not right by Dana Reviewer on 20 Nov 2026, 06:25 UTC.')
        offered = by_question['Question: Was the cecum reached?']
        self.assertEqual(offered.lines, ('Found in the document',))
        self.assertEqual(report.answers_title, 'Answers found in the document')
        self.assertEqual(report.answers_closing, '')

    def test_the_approved_report_lists_the_answers_used_with_the_addendum_sentence(self):
        snap, report = Scenario().report(APPROVED)
        self.assertEqual([entry['kind'] for entry in snap['release_3']['used']], ['typed', 'found', 'chosen'])
        self.assertEqual(report.answers_title, 'Answers this coding review used')
        typed_entry, found_entry, chosen_entry = report.answers
        self.assertEqual(typed_entry.lines, ('Answer: No second polyp.',
                                             'Answered by Dana Reviewer on 20 Nov 2026, 04:55 UTC'))
        self.assertEqual([(item.quote, item.locator) for item in found_entry.evidence],
                         [(SNARE, 'Found in the document (page 2)')])
        self.assertEqual(found_entry.reading, 'The coding review read this as: Removed with a cold snare.')
        self.assertEqual([item.quote for item in chosen_entry.evidence], ['No biopsy.'])
        self.assertEqual(report.answers_closing, physician_report.ADDENDUM)

    def test_a_found_answer_not_in_force_when_the_round_was_made_is_not_listed_as_used(self):
        scenario = Scenario()
        created = scenario.round.created_at
        scenario.found.actions[scenario.used.pk].append(act(scenario.used, 'withdrawn', created - timedelta(minutes=1)))
        snap, _report = scenario.report(APPROVED)
        self.assertEqual([entry['kind'] for entry in snap['release_3']['used']], ['typed', 'chosen'])
        later = Scenario()
        later.found.actions[later.used.pk].append(act(later.used, 'withdrawn', later.round.created_at + timedelta(days=1)))
        snap, report = later.report(APPROVED)
        found_entry = [entry for entry in report.answers if entry.evidence and entry.evidence[0].quote == SNARE][0]
        self.assertTrue(found_entry.lines[-1].startswith('Withdrawn by CPT Studio on 21 Nov 2026'))

    def test_shown_by_the_rounds_own_mode_never_the_live_setting(self):
        # U-Q1: the reports read no live setting at all; a round coded with ICD-10 off shows no diagnosis whatever is on now
        scenario = Scenario()
        scenario.round.context = {key: value for key, value in scenario.round.context.items() if key != 'icd10'}
        scenario.found = customer.NO_FOUND
        snap, report = scenario.report(DRAFT)
        self.assertIs(snap['release_3']['shown'], False)
        self.assertEqual((report.diagnoses_heading, report.diagnosis_rows), ('', ()))
        self.assertIn(('Report format', 'PDF · cpt-studio-customer-export@3', False), report.scope)

    def test_the_pdfs_print_the_order_sentence_the_letters_and_the_reading_apart(self):
        scenario = Scenario()
        for kind in (DRAFT, APPROVED):
            with self.subTest(kind=kind):
                _snap, report = scenario.report(kind)
                text = flat(physician_report.pdf.render_report(report))
                self.assertIn(physician_report.ORDER_SENTENCE, text)
                self.assertIn('cpt-studio-customer-export@4', text)
                self.assertIn(f'“{SNARE}”', text)  # the document's own words, as a quotation
                self.assertIn('The coding review read this as: Removed with a cold snare.', text)
                self.assertNotIn('“Removed with a cold snare.”', text)  # a reading is never printed as a passage
        approved = flat(physician_report.pdf.render_report(scenario.report(APPROVED)[1]))
        self.assertIn('A K63.5', approved)
        self.assertNotIn('K57.30', approved, 'a diagnosis not approved is neither listed nor lettered')
        self.assertIn('not approved', approved)
        self.assertIn(physician_report.ADDENDUM, approved)


class ReportScanTests(TestCase):
    """The scanner's reading of the release-3 PDFs: the document's words - every passage the page carries - set aside,
    and everything else scanned, the coding review's reading included."""

    def payload(self, scenario):
        """The page's quotations of the scenario, as GET /api/encounters/<id> carries them."""
        return {'codes': [{'quotes': [{'text': SNARE, 'page': 2}]}],
                'diagnoses': [{'quotes': [{'text': 'A 9 mm polyp was seen.', 'page': 2}]}],
                'questions': [{'found': {'quotes': [{'text': CECUM, 'page': 3}], 'options': []}}],
                'answers': [{'quotes': [{'text': SNARE, 'page': 2}]}, {'quotes': [{'text': 'No biopsy.', 'page': 2}]}]}

    def test_the_release_3_pdfs_pass_the_customer_scan(self):
        sc = r.scan_customer()
        scenario = Scenario()
        ctx = sc.scan_context(sc.quotations(self.payload(scenario)))
        for kind in (DRAFT, APPROVED):
            with self.subTest(kind=kind):
                data = physician_report.pdf.render_report(scenario.report(kind)[1])
                self.assertEqual(sc.scan_pdf(sc.read_pdf(data), ctx, f'{kind}.pdf'), [])

    def test_a_passage_naming_a_vendor_is_set_aside_and_a_reading_saying_tokens_is_not(self):
        sc = r.scan_customer()
        scenario = Scenario()
        vendor = 'Dr. Claude Example removed the polyp with a cold snare.'
        scenario.used.quotes = [{'text': vendor, 'page': 2}]
        scenario.used.answer = 'The note lists 1,204 tokens.'
        payload = copy.deepcopy(self.payload(scenario))
        payload['answers'][0]['quotes'] = [{'text': vendor, 'page': 2}]
        data = physician_report.pdf.render_report(scenario.report(APPROVED)[1])
        hits = sc.scan_pdf(sc.read_pdf(data), sc.scan_context(sc.quotations(payload)), 'approved.pdf')
        self.assertEqual({hit['id'] for hit in hits}, {'token'}, hits)  # the reading's words, scanned whole
        bare = sc.scan_pdf(sc.read_pdf(data), sc.scan_context(), 'approved.pdf')
        self.assertIn('provider_name', {hit['id'] for hit in bare})  # the control: the name is printed, in the passage


class ChosenCodesTests(r.CustomerCase, TestCase):
    def test_the_lines_a_chosen_answer_affects_are_those_its_question_named_read_by_their_code(self):
        enc = self.encounter()
        asked = r.write_round(enc, codes=[r.row('45385', 'ready'), r.row('45380', 'needs_answer')],
                              questions=[{'id': 'q2', 'text': 'Was a biopsy taken?', 'lines': ['L2'], 'source': 'reader'}])
        conflict = found_row('Was a biopsy taken?', [{'text': 'Biopsy taken.', 'page': 1}, {'text': 'No biopsy.', 'page': 2}],
                             outcome='conflicting', round_id=asked.pk, key='q2')
        record = customer.FoundRecord({conflict.pk: conflict}, {})
        answer = typed('Was a biopsy taken?', 'The document says: «No biopsy.» (page 2)', T0, chosen_from=conflict.pk)
        self.assertEqual(exports._chosen_codes(record, [answer]), {'45380'})
        self.assertEqual(exports._chosen_codes(record, [typed('Was a biopsy taken?', 'No.', T0)]), set())
