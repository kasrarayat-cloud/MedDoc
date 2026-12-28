"""Release 3, lane U (FEATURES-SPEC R3-17; the lead's U-Q1 and U-Q4): the reports a doctor downloads, as PDFs.

Held here:
- flags-off identity (U-Q4): a round with no release-3 content - no diagnosis, no answer found in the document - gives
  release 2's snapshot and release 2's PDF, byte for byte, @3. "Release 2's" is release 2's own exports.py,
  physician_report.py and physician_pdf.py, vendored under tests/fixtures/release-2/ and each checked against its git
  blob before it is loaded, so the comparison runs wherever the tests run (lane C's tests/support/release2.py pattern).
  Release 3.1 (R4-7) changed every report in two ways - the AMA's line on every page and the ® mark where the report
  names the CPT® code set - so the oracle is release 2's own modules with exactly those changes applied, as written
  here (RELEASE_31_PDF, RELEASE_31_REPORT): the parity holds today's report to release 2's bytes and those changes.
  Release 4.6 (R46-6) words the coding review's quotation plainly (physician_report.REVIEW_QUOTE, "Quoted by the coding
  review, not matched to the file word for word"), on every uncited quote of every report: the oracle carries that one
  change too, as written here (RELEASE_46_REPORT).
  DA-27 prints every time in the practice's zone, which the snapshot names, where release 2 printed UTC: the oracle
  carries that as tests/support/report_times.py writes it (AS_NOW), and release 2's own report reads as today's once each
  of its times is told in that zone.
  Release 4.5's per-line note (the lead's D988: a line whose quotes include none the API located is noted, with no page
  check too) is the page's and the API's alone - the PDF labels every such quote the coding review's quotation, not
  checked against the document, already, so it prints nothing of the note (the lead's D991) - and the parity holds
  byte for byte for rounds with uncited lines, which the API notes (assert_uncited_noted_by_the_api_alone), as for a
  round with every line cited;
- what a report adds, @4: the Diagnoses section (letters A.. in the coding review's order; the approved report lists the
  approved diagnoses only, re-lettered among themselves, and prints "not approved" for a pointer to one that is not), each
  code line's letters with the second check's where they differ and its CPT-line fact, the official-list note as the page
  computes it, the sentence that the order and pointers are the coding review's suggestion (D-F-32), the draft's answers
  found in the document (passages as the document's words, readings labelled as the coding review's, who acted on which),
  the approved report's answers this coding review used (found, typed, chosen) with the addendum sentence and the lines a
  chosen answer affects, and the corrected date of service - all shown by the round's own ICD-10 mode (U-Q1);
- the customer scanner's reading of those PDFs (ops/scan_customer.py): the document's words set aside, the reading never;
- a stored report is answered again only while nothing it prints changed (refutation round 1, bytes-0), judged by the
  state it carries (the lead's D-X-84; refutation round 2, repairs-0 to -2): a withdrawal or an ICD-10-CM install in
  flight while a report is made, on two real connections, and the answer step switched after a draft is made.
The other lanes' rows are doubles of their contracts (lane C's diagnosis rows and jobs.round_icd10, lane A's found
answers and their acts, lane R's check); phase U2's merged-tree cases are listed in laneU AFTER-HOLD.md. Synthetic data.
"""
import copy
import hashlib
import io
import json
import re
import sys
import tempfile
import threading
import time
import types
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from pypdf import PdfReader

from studio import (ama, audit, customer, decisions, exports, jobs, models, operator, physician_report, security_events,
                    state)
from studio.reference import icd10cm_import
from tests.support import coding as f
from tests.support import found_answers as fa
from tests.support import report_times
from tests.support import rounds as r
from tests.support.found_answers import Action, FoundAnswersMixin, act as found_act

Round = models.CodingRound
DRAFT, APPROVED = exports.DRAFT, exports.APPROVED
T0 = datetime(2026, 11, 20, 8, 0, tzinfo=dt_timezone.utc)
FIXTURES = Path(settings.BASE_DIR) / 'tests' / 'fixtures' / 'release-2'
# release 2's git blobs at a680d837b0d1e9895683cb1eb27b3dc59a1af03e
BLOBS = {'exports.py': 'f991f23f2f3bf39c819e8408e87a87201d6d0b64',
         'physician_report.py': '57e5334f424e8f4b594f9b283aa3e266effca03c',
         'physician_pdf.py': '7d1b9720404b8019eb25efee389196fd38e21e46'}
_ORACLES: dict = {}
# Release 3.1 (R4-7): what release 3.1 changed in every report, applied to release 2's own modules - each anchor read
# exactly once, so a release 2 module that no longer reads as these expect fails loudly instead of comparing nothing:
# the AMA's line drawn after the running footer on every page, and the ® after "CPT" where the report names the code
# set (its Subject, its title, the draft's heading, row caption and no-code sentence). The place, face, size and colour
# are written here, never read from today's modules (only the words are the one constant's, studio.ama.AMA_LINE), so a
# change to any of them fails the parity below until it is made here too, in the open.
RELEASE_31_PDF = (
    ("subject='CPT coding summary',", "subject='CPT® coding summary',"),
    ("                   SECONDARY, align='right')\n        canv.restoreState()\n",
     "                   SECONDARY, align='right')\n"
     "        _draw_text(canv, MARGIN_X, FOOTER_RULE_Y - 25, AMA_LINE, BODY, 7, SECONDARY)\n"
     "        canv.restoreState()\n"),
)
# Release 4.6 (R46-6; the plan's section 4.4): the coding review's quotation in plain words, the one change release 4.6
# made to a report with no release-3 content - its anchor read exactly once, as release 3.1's are; the words written
# here, never read from today's module, so a change to them fails the parity below until it is made here too
RELEASE_2_REVIEW_QUOTE = "The coding review's quotation, not checked against the document"
RELEASE_46_REPORT = (
    (f'REVIEW_QUOTE = "{RELEASE_2_REVIEW_QUOTE}"',
     "REVIEW_QUOTE = 'Quoted by the coding review, not matched to the file word for word'"),
    # the repair round (the clinical lens's R46-LENS-8): the review-scope row of a report whose every quote is the
    # coding review's own, in release 4.6's words as REVIEW_QUOTE's were
    ("return ('Source excerpts', \"The coding review's own quotations, not checked against the document\", True)",
     "return ('Source excerpts', \"The coding review's own quotations, not matched to the file word for word\", True)"),
)
RELEASE_31_REPORT = (
    ("caption='CPT suggestion',", "caption='CPT® suggestion',"),
    ("'CPT suggestions', 'Status and saved decision of each line'",
     "'CPT® suggestions', 'Status and saved decision of each line'"),
    ("'The coding review found no CPT code to report for this document.'",
     "'The coding review found no CPT® code to report for this document.'"),
    ("title='Approved CPT codes' if kind == APPROVED else 'CPT coding summary',",
     "title='Approved CPT® codes' if kind == APPROVED else 'CPT® coding summary',"),
)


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


def _release_31(text: str, changes) -> str:
    """``text`` (a release 2 module) with release 3.1's ``changes``, each anchor found exactly once."""
    for old, new in changes:
        if text.count(old) != 1:
            raise AssertionError(f"release 2's module no longer reads {old.strip()!r} once, as release 3.1's changes expect")
        text = text.replace(old, new)
    return text


def _exec(name: str, text: str, names: dict) -> types.ModuleType:
    module_name = f'laneu_release_2_{name}'
    module = types.ModuleType(module_name)
    module.__dict__.update(names)
    module.__dict__['__file__'] = str(Path(settings.BASE_DIR) / 'studio' / f'{name}.py')  # the shipped report fonts
    sys.modules[module_name] = module  # a dataclass reads its module's namespace through sys.modules
    exec(compile(text, f'release-2 studio/{name}.py', 'exec'), module.__dict__)  # noqa: S102 - the oracle
    return module


def oracle(name: str, *, release_31: bool = True) -> types.ModuleType:
    """Release 2's studio module ``name`` - 'physician_pdf', 'physician_report' or 'exports' - loaded once from its pinned
    fixture. Its relative imports are answered by today's customer, decisions, models, audit and state (which keep
    release 2's behaviour for a round with no release-3 content: the point under test), except that release 2's report
    draws with release 2's physician_pdf and release 2's exports names release 2's physician_report. The report and the
    drawing carry release 3.1's changes (RELEASE_31_PDF, RELEASE_31_REPORT); ``release_31`` False loads release 2's own
    two, as they were, for the control that the changes are there and are the only ones. Release 2's report carries
    release 4.6's REVIEW_QUOTE words with release 3.1's changes (RELEASE_46_REPORT), and DA-27's times."""
    key = name if release_31 or name == 'exports' else f'{name}_without_31'
    if key in _ORACLES:
        return _ORACLES[key]
    if name == 'physician_pdf':
        text = _source('physician_pdf.py')
        loaded = _exec(key, _release_31(text, RELEASE_31_PDF) if release_31 else text, {'AMA_LINE': ama.AMA_LINE})
    elif name == 'physician_report':
        text = _replaced(_source('physician_report.py'), 'from . import customer, decisions, models\n')
        text = _replaced(text, 'from . import physician_pdf as pdf\n')
        changes = RELEASE_31_REPORT + RELEASE_46_REPORT + report_times.AS_NOW
        loaded = _exec(key, _release_31(text, changes) if release_31 else text,
                       {'customer': customer, 'decisions': decisions, 'models': models, **report_times.AS_NOW_NAMES,
                        'pdf': oracle('physician_pdf', release_31=release_31)})
    else:
        text = _replaced(_source('exports.py'),
                         'from . import audit, customer, decisions, models, physician_report, state\n')
        loaded = _exec(name, text, {'audit': audit, 'customer': customer, 'decisions': decisions, 'models': models,
                                    'physician_report': oracle('physician_report'), 'state': state})
    _ORACLES[key] = loaded
    return loaded


# --- doubles of the stored rows ------------------------------------------------------------------------------------------

MEMBER = SimpleNamespace(pk=uuid.uuid4(), label=lambda: 'Dana Reviewer')
AGENT = SimpleNamespace(pk=uuid.uuid4(), label=lambda: 'Review agent (automated agent)')
USER = SimpleNamespace(label=lambda: 'Dana Reviewer')


def decided(action='approve', who=MEMBER, kind='human', at=T0):
    return SimpleNamespace(pk=uuid.uuid4(), action=action, reviewer=who, reviewer_id=who.pk, reviewer_kind=kind,
                           created_at=at, note='')


def encounter_double(*, event=None):
    """What the snapshot and the report read of an encounter: its title, its practice's specialty and time zone (none
    chosen: Pacific), its uploaded file (none: a pasted text) and, for the corrected date, its newest
    encounter.service_date_corrected audit row."""
    chain = SimpleNamespace(first=lambda: event)
    return SimpleNamespace(pk=uuid.uuid4(), title='Synthetic colonoscopy note',
                           workspace=SimpleNamespace(category=SimpleNamespace(name='Gastroenterology'), time_zone=None),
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
    return r.pdf_words(data)


def uncited_lines(round_) -> set:
    """Release 4.5 (the lead's D988): the code lines of ``round_`` whose quotes include none the API located - each
    takes the per-line note on the page and in the API, with no page check too (none, on these doubles)."""
    index = customer.citation_index(round_)
    return {row['line'] for row in customer.line_rows(round_)
            if customer.quotes(row, index) and not customer.cited(row, index)}


UNCITED_START = 'The quotes for this code were not matched to the file word for word.'


def assert_uncited_noted_by_the_api_alone(test, snap, round_):
    """Release 4.5 (the lead's D988 and D991): the per-line note is the page's and the API's, never the PDF's - so the
    byte-for-byte parity beside it is not vacuous: every uncited line of ``round_`` takes the note in the API
    (code_json's page_note with the round's page_facts, none on these rounds: the rule alone, no kind, no page), no
    cited line does, and the snapshot prints nothing of the page part ('pages' None, as release 4.4's report of such a
    round)."""
    index = customer.citation_index(round_)
    facts = getattr(round_, 'page_facts', None)
    notes = {row['line']: customer.code_json(row, index, None, False, page_facts=facts)['page_note']
             for row in customer.line_rows(round_)}
    test.assertEqual({line for line, note in notes.items() if note}, uncited_lines(round_))
    for line in uncited_lines(round_):
        test.assertEqual((notes[line]['kinds'], notes[line]['pages']), ([], []))
        test.assertTrue(notes[line]['text'].startswith(UNCITED_START), notes[line]['text'])
    test.assertIsNone(snap['release_3']['pages'])


def round_icd10_double(round_):
    """lane C's jobs.round_icd10 (D-X-54), for a tree without it: the context's 'icd10' when it is 'on' or 'checker'."""
    mode = (round_.context if isinstance(round_.context, dict) else {}).get('icd10')
    return mode if mode in ('on', 'checker') else None


ROUND_ICD10 = getattr(jobs, 'round_icd10', None) or round_icd10_double


# --- flags-off identity (U-Q4) ---------------------------------------------------------------------------------------------

class ReleaseTwoParityTests(TestCase):
    """A round with no release-3 content: the snapshot's release-2 keys and the PDF are release 2's, byte for byte - with
    release 3.1's line and marks (RELEASE_31_PDF, RELEASE_31_REPORT) and nothing else - and the report says @3: with an
    uncited line too, whose release 4.5 per-line note (the lead's D988) the page and the API show and the PDF never
    prints (D991). The round doubles carry release 2's context (no ICD-10 mode) and the encounter no found answer."""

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
            # release 4.5 (D991): a round with every quoted line cited, beside the three above with uncited lines
            ('every line cited', round_double(codes[:2], citations={
                'L1': [{'text': quote, 'page': 1, 'source': 'reader'}],
                'L2': [{'text': 'Two biopsies of the sigmoid colon were taken.', 'page': 1, 'source': 'reader'}]}),
             current),
        ]

    def test_a_report_with_no_release_3_content_is_release_2s_byte_for_byte(self):
        # release 4.5 (the lead's D991): repair 3 of the per-line rule (D988) printed an uncited line's note under its
        # quotes, so this parity held only with the notes set aside; the PDF prints none of it again - each uncited
        # quote already reads "The coding review's quotation, not checked against the document" - so a report of a
        # round with an uncited line is release 2's bytes exactly, as release 4.4's was, and the API still notes it
        r2_exports, r2_report = oracle('exports'), oracle('physician_report')
        now = T0 + timedelta(hours=1)
        rounds = self.rounds()
        self.assertTrue([name for name, round_, _ in rounds if uncited_lines(round_)])
        self.assertEqual([name for name, round_, _ in rounds if not uncited_lines(round_)], ['every line cited'])
        for name, round_, current in rounds:
            for kind in (DRAFT, APPROVED):
                with self.subTest(case=name, kind=kind), mock.patch.object(jobs, 'round_icd10', ROUND_ICD10, create=True):
                    encounter = encounter_double()
                    expected = r2_exports.snapshot(encounter, round_, current, kind, USER, now)
                    snap = exports.snapshot(encounter, round_, current, kind, USER, now)
                    self.assertIs(snap['release_3']['shown'], False)
                    self.assertEqual({key: value for key, value in snap.items() if key != 'release_3'},
                                     {**expected, 'zone': 'America/Los_Angeles'})
                    made = physician_report.render(snap, encounter=encounter, round_=round_)
                    self.assertEqual(made, r2_report.render(expected, encounter=encounter, round_=round_))
                    assert_uncited_noted_by_the_api_alone(self, snap, round_)
                    self.assertIn('cpt-studio-customer-export@3', flat(made))
                    self.assertNotIn(UNCITED_START, flat(made))

    def test_the_oracle_is_release_2s_own_files(self):
        for name, blob in BLOBS.items():
            self.assertEqual(_blob_id((FIXTURES / f'{name}.txt').read_bytes()), blob)
        # release 2's snapshot, not today's: only today's reads what release 3 adds
        self.assertNotIn('release_3_snapshot', oracle('exports').snapshot.__code__.co_names)
        self.assertIn('release_3_snapshot', exports.snapshot.__code__.co_names)

    def test_the_oracle_carries_release_31s_changes_and_release_2s_own_report_differs_by_them_alone(self):
        # release 3.1 (R4-7), the control of the parity above: release 2's own two modules, as they were, draw no AMA
        # line and no mark, so today's report is not their bytes; with RELEASE_31_* applied it is, and the two read the
        # same, page for page, once the line and the marks are set aside and its times, which are UTC, are told in the
        # practice's zone (DA-27) - nothing else changed
        r2_exports = oracle('exports')
        own = oracle('physician_report', release_31=False)
        self.assertIsNot(own, oracle('physician_report'))
        now = T0 + timedelta(hours=1)
        _name, round_, current = self.rounds()[0]
        for kind in (DRAFT, APPROVED):
            with self.subTest(kind=kind), mock.patch.object(jobs, 'round_icd10', ROUND_ICD10, create=True):
                encounter = encounter_double()
                expected = r2_exports.snapshot(encounter, round_, current, kind, USER, now)
                # the round's uncited lines' per-line notes (D988) are not printed (D991): nothing to set aside
                made = physician_report.render(exports.snapshot(encounter, round_, current, kind, USER, now),
                                               encounter=encounter, round_=round_)
                theirs = own.render(expected, encounter=encounter, round_=round_)
                self.assertNotEqual(made, theirs)
                self.assertEqual(made, oracle('physician_report').render(expected, encounter=encounter, round_=round_))
                today = [page.extract_text() for page in PdfReader(io.BytesIO(made)).pages]
                then = [page.extract_text() for page in PdfReader(io.BytesIO(theirs)).pages]
                self.assertEqual(len(today), len(then))
                self.assertTrue(all(page.count(ama.AMA_LINE) == 1 for page in today))
                self.assertFalse(any('American Medical Association' in page or '®' in page for page in then))
                self.assertIn('Prepared 20 Nov 2026, 09:00 UTC by Dana Reviewer', ' '.join(' '.join(then).split()))
                self.assertIn('Prepared 20 Nov 2026, 1:00 AM PST by Dana Reviewer', ' '.join(' '.join(today).split()))
                # and release 4.6's REVIEW_QUOTE words (RELEASE_46_REPORT), whose longer locator may wrap elsewhere: the
                # pages compared with their white space squeezed once those words are set back
                self.assertEqual(any(physician_report.REVIEW_QUOTE in ' '.join(page.split()) for page in today),
                                 kind == DRAFT)  # the draft prints the uncited L2's quote; the approved, L1 alone
                for now_page, then_page in zip(today, then):
                    now_page = ' '.join(now_page.replace(f'\n{ama.AMA_LINE}', '').replace('CPT®', 'CPT').split())
                    self.assertEqual(now_page.replace(physician_report.REVIEW_QUOTE, RELEASE_2_REVIEW_QUOTE),
                                     report_times.retold(' '.join(then_page.split())))
                self.assertEqual(PdfReader(io.BytesIO(theirs)).metadata['/Subject'], 'CPT coding summary')
                self.assertEqual(PdfReader(io.BytesIO(made)).metadata['/Subject'], 'CPT® coding summary')


class ReleaseTwoParityStoredRowsTests(r.CustomerCase, TestCase):
    """Refutation round 1, bytes-2 (U-Q4 over stored rows): a typed answer beside found answers the page never shows is
    release 2's content - the draft and the approved report are release 2's snapshot and bytes, @3 (with release 3.1's
    line and marks: the oracle's RELEASE_31_* changes) - where the doubles above could not reach exports' rule (no found
    row, so the typed answers were never read). The control: a found answer in force is release 3's, @4."""
    Q = 'Were biopsies taken?'
    NONE = dict(answer='', value='', quotes=[], verdict='', alone=None, accepted=False, reason='not_answered')
    UNSEEN = {'not in the document': dict(NONE, outcome='not_in_document'),
              'not documented, asked by an earlier round': dict(NONE, outcome='not_documented'),
              'a conflict with no located passage': dict(NONE, outcome='conflicting'),
              'a proposal not confirmed': dict(NONE, outcome='answered', answer='Two biopsies.', value='yes',
                                               quotes=[{'text': 'Two biopsies were taken.', 'page': 1}],
                                               verdict='disagree', alone=False, reason='not_agreed')}

    def coded(self, fields, used=False):
        """Round 1 asking Q, its found answer ``fields``, the practice's typed answer; round 2 done, L1 approved."""
        enc = self.encounter(pdf=False)
        first = r.write_round(enc, codes=[r.row('45385', 'ready'), r.row('45380', 'needs_answer', question=self.Q)],
                              questions=[{'id': 'q1', 'text': self.Q, 'lines': ['L2'], 'source': 'reader'}])
        row = models.FoundAnswer.objects.create(round=first, question_key='q1', question=self.Q, **fields)
        if used:
            models.FoundAnswerAction.objects.create(found_answer=row, action='used', actor=self.reviewer)
        models.CodingAnswer.objects.create(encounter=enc, round=first, question=self.Q, answer='Yes.',
                                           answered_by=self.reviewer)
        second = r.write_round(enc, codes=[r.row('45385', 'ready')], trigger=Round.ANSWERS)
        self.assertEqual(self.decide(enc, 'L1', '45385', 'approve').status_code, 201)
        return enc, Round.objects.get(pk=second.pk)

    def reports(self, enc, round_):
        now = T0 + timedelta(hours=1)
        current = state.current_decisions(round_)
        for kind in (DRAFT, APPROVED):
            yield kind, exports.snapshot(enc, round_, current, kind, self.reviewer, now), current, now

    def test_a_typed_answer_beside_found_answers_never_shown_is_release_2s_byte_for_byte(self):
        r2_exports, r2_report = oracle('exports'), oracle('physician_report')
        for name, fields in self.UNSEEN.items():
            enc, round_ = self.coded(fields)
            for kind, snap, current, now in self.reports(enc, round_):
                with self.subTest(found=name, kind=kind):
                    self.assertIs(snap['release_3']['shown'], False)
                    expected = r2_exports.snapshot(enc, round_, current, kind, self.reviewer, now)
                    self.assertEqual({key: value for key, value in snap.items() if key != 'release_3'},
                                     {**expected, 'zone': 'America/Los_Angeles'})
                    made = physician_report.render(snap, encounter=enc, round_=round_)
                    # release 4.5 (D991): byte for byte again - the uncited L1's per-line note is the API's alone
                    self.assertEqual(made, r2_report.render(expected, encounter=enc, round_=round_))
                    assert_uncited_noted_by_the_api_alone(self, snap, round_)
                    self.assertIn('cpt-studio-customer-export@3', flat(made))

    ACCEPTED = dict(outcome='answered', answer='Two biopsies.', value='yes',
                    quotes=[{'text': 'Two biopsies were taken.', 'page': 1}], verdict='agree', alone=True,
                    accepted=True, reason='accepted')

    def test_the_control_a_found_answer_in_force_is_release_3s(self):
        enc, round_ = self.coded(self.ACCEPTED, used=True)
        for kind, snap, _current, _now in self.reports(enc, round_):
            with self.subTest(kind=kind):
                self.assertIs(snap['release_3']['shown'], True)
                self.assertIn('cpt-studio-customer-export@4', flat(physician_report.render(snap, encounter=enc,
                                                                                           round_=round_)))

    def test_the_approved_report_of_a_round_release_2_coded_beside_a_found_answer_in_force_is_release_2s(self):
        # the lead's D-X-108 (2): release 2 coded round 2 after a switch-back - its context holds no found block - while
        # the found answer stayed in force by its acts; its coder never had it, so its approved report lists none: it is
        # release 2's snapshot and bytes, @3 (the draft follows the page, which lists it until the next round, D-X-108 (6))
        enc, round_ = self.coded(self.ACCEPTED, used=True)
        self.assertTrue(jobs.found_named(round_))
        Round.objects.filter(pk=round_.pk).update(context={key: value for key, value in round_.context.items()
                                                          if key != jobs.FOUND_KEY})
        round_ = Round.objects.get(pk=round_.pk)
        r2_exports, r2_report = oracle('exports'), oracle('physician_report')
        now = T0 + timedelta(hours=1)
        current = state.current_decisions(round_)
        snap = exports.snapshot(enc, round_, current, APPROVED, self.reviewer, now)
        self.assertEqual([entry['kind'] for entry in snap['release_3']['used']], ['typed'])
        self.assertIs(snap['release_3']['shown'], False)
        expected = r2_exports.snapshot(enc, round_, current, APPROVED, self.reviewer, now)
        self.assertEqual({key: value for key, value in snap.items() if key != 'release_3'},
                         {**expected, 'zone': 'America/Los_Angeles'})
        made = physician_report.render(snap, encounter=enc, round_=round_)
        self.assertEqual(made, r2_report.render(expected, encounter=enc, round_=round_))  # D991: exactly, as before
        assert_uncited_noted_by_the_api_alone(self, snap, round_)
        self.assertIn('cpt-studio-customer-export@3', flat(made))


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
    the document of every kind - the doubles every test below reads. ``anesthesia``: the round is an anesthesia round's
    and its first line carries its anesthesia details."""

    def __init__(self, *, anesthesia=False):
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
        if anesthesia:
            cpt[0]['anesthesia'] = f.anesthesia()
            self.round.context[jobs.ANESTHESIA_KEY] = jobs.ANESTHESIA_MODE
        created = self.round.created_at
        self.current = {'L1': decided(at=T0), 'L2': decided(at=T0), 'L3': decided(at=T0), 'D1': decided(at=T0),
                        'D2': decided(at=T0)}
        earlier = uuid.uuid4()
        self.used = found_row('How was the polyp removed?', [{'text': SNARE, 'page': 2}], answer='Removed with a cold '
                              'snare.', round_id=earlier)
        # the round was coded with it: its context's found block names it (jobs.found_named), as release 3's
        # context_snapshot writes one - the approved report lists only what the round's own coder had (D-X-108 (2))
        self.round.context['found'] = [{'found_answer': str(self.used.pk), 'question': self.used.question,
                                        'reading': self.used.answer, 'quotes': self.used.quotes}]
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
        # the answer step on for the doubled workspace (the draft lists what this round offers only then, as the page)
        stack.enter_context(mock.patch.object(customer, 'feature_modes', return_value=('on', 'show')))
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
        self.assertIn('Z1211 also reads as ICD-10-CM Z12.11; if it was meant as a diagnosis, it belongs with the diagnoses.', details(report, 'Z1211'))
        self.assertIn('2 diagnosis lines have no saved decision: K57.30 (D3), K21.0 (E1).', report.review_items)
        self.assertIn(('Date of service', 'Corrected by Dana Reviewer on 19 Nov 2026, 11:35 PM PST: 3 Oct 2026 '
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
        self.assertEqual(used.lines, ('Found in the document', 'Used by Dana Reviewer on 19 Nov 2026, 10:55 PM PST.'))
        self.assertEqual([(item.quote, item.locator) for item in used.evidence], [(SNARE, 'Page 2')])
        self.assertEqual(used.reading, 'The coding review read this as: Removed with a cold snare.')
        chosen = by_question['Question: Was a biopsy taken?']
        self.assertEqual(chosen.lines, ('Chosen by Dana Reviewer on 19 Nov 2026, 11:25 PM PST between passages that say '
                                        'different things (pages 1, 2)',))
        self.assertEqual([item.quote for item in chosen.evidence], ['No biopsy.'])
        acted = by_question['Question: Was the prep adequate?']
        self.assertEqual((acted.evidence, acted.reading), ((), None), 'its passages are the page\'s no longer')
        self.assertEqual(acted.lines[-1], 'Marked not right by Dana Reviewer on 19 Nov 2026, 10:25 PM PST.')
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
                                             'Answered by Dana Reviewer on 19 Nov 2026, 8:55 PM PST'))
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
        self.assertEqual(found_entry.lines[-1], 'Withdrawn by CPT Studio on 20 Nov 2026, 11:55 PM PST.')

    def test_a_found_answer_its_round_was_not_coded_with_is_not_listed_as_used(self):
        # the lead's D-X-108 (2): in force by its acts when the round was made, but absent from the round's own context
        # (a round release 2 coded after a switch-back): its coder never had it, so the approved report does not say so
        scenario = Scenario()
        scenario.round.context = {key: value for key, value in scenario.round.context.items() if key != 'found'}
        snap, report = scenario.report(APPROVED)
        self.assertEqual([entry['kind'] for entry in snap['release_3']['used']], ['typed', 'chosen'])
        self.assertNotIn(SNARE, [item.quote for entry in report.answers for item in entry.evidence])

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

    def test_every_time_of_both_reports_is_in_the_practice_s_zone(self):
        """DA-27, on reports that print a time of every kind: each approval, the latest of them, the corrected date of
        service, each answer typed, used, chosen, marked not right and withdrawn, the end of the coding review and when
        the report was prepared. Each is New York's here, and nowhere in the PDF is there a time in another form but those
        of the anesthesia, which the record states."""
        withdrawn = T0 + timedelta(days=1)

        def before(*minutes):
            return [T0 - timedelta(minutes=5 + count) for count in minutes]  # before the round was made
        both = [T0] * 6 + [T0 + timedelta(hours=1), withdrawn]  # five approvals, the end of the review, prepared
        both += before(20, 30, 60)  # the date corrected, an answer chosen, one used
        for kind, moments in ((DRAFT, before(120, 90)),  # an answer used and marked not right
                              (APPROVED, [T0] + before(180))):  # the latest approval, the typed answer
            for anesthesia in (False, True):
                with self.subTest(kind=kind, anesthesia=anesthesia):
                    scenario = Scenario(anesthesia=anesthesia)
                    scenario.encounter.workspace.time_zone = 'America/New_York'
                    scenario.found.actions[scenario.used.pk].append(act(scenario.used, 'withdrawn', withdrawn))
                    snap, report = scenario.report(kind)
                    self.assertEqual((snap['zone'], report.zone), ('America/New_York', 'America/New_York'))
                    text = flat(physician_report.pdf.render_report(report))
                    self.assertIn(f'cpt-studio-customer-export@{5 if anesthesia else 4}', text)
                    self.assertEqual(Counter(re.findall(report_times.TIME, text)), Counter(
                        report_times.told(moment, report_times.NEW_YORK) for moment in both + moments))
                    self.assertIn('Prepared 20 Nov 2026, 4:00 AM EST by Dana Reviewer', text)
                    rest = re.sub(report_times.TIME, '', text)
                    self.assertNotIn('UTC', rest)
                    self.assertEqual(re.findall(r'\d*:\d\d', rest), ['08:02', '08:29'] if anesthesia else [])

    def test_a_time_without_the_name_of_its_zone_is_refused(self):
        """DA-27: a report that lost the practice's zone fails; it never prints the site's as if it were the practice's."""
        scenario = Scenario()
        snap = scenario.snapshot(APPROVED)

        def build(snap):
            return physician_report.build(snap, encounter=scenario.encounter, round_=scenario.round, all_lines=3)
        self.assertEqual(build(snap).zone, 'America/Los_Angeles')  # the control
        for lost in ('', None):
            for attempt in (lambda: physician_report.when(T0, lost), lambda: build({**snap, 'zone': lost}),
                            lambda: physician_report.when_text('2026-11-20T08:00:00Z', lost)):
                with self.subTest(zone=lost), self.assertRaisesMessage(ValueError, 'needs the name of its zone'):
                    attempt()
        with self.assertRaises(KeyError):
            build({key: value for key, value in snap.items() if key != 'zone'})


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


class DraftFoundAnswersTests(r.CustomerCase, TestCase):
    """Refutation round 1, truth-4: the draft lists what the latest round offers of the answers found in the document
    exactly as the page shows them - only with the answer step on for the workspace (customer.page_questions); with it
    off, or outside the features' scope, neither the page nor the draft shows them, and the draft stays release 2's
    (@3). Real rows: a GI and a neurosurgery practice, through the API (exports.create's locked read)."""

    def searched_in(self, slug):
        """A pasted document of a new practice of category ``slug`` whose round 1 is done, asked lane A's two questions,
        its found answer to q1 accepted and acted on by nobody: (the document, its reviewer)."""
        ws = f.workspace(f'Practice {slug}', slug=slug)
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-11-02', insurance='medicare')
        f.paste(enc, user)
        fa.found(r.write_round(enc, codes=fa.CODES, questions=fa.QUESTIONS))
        return enc, user

    def test_the_draft_lists_what_the_round_offers_only_where_the_page_shows_it(self):
        for slug, auto_answer, shown in ((f.GI, 'off', False), (f.NEUROSURGERY, 'auto', False), (f.GI, 'show', True)):
            with self.subTest(practice=slug, auto_answer=auto_answer), override_settings(
                    ICD10='off', AUTO_ANSWER=auto_answer, FEATURE_SPECIALTIES=('gastroenterology',)):
                enc, user = self.searched_in(slug)
                client = self.client_for(user)
                page = client.get(f'/api/encounters/{enc.pk}').json()
                self.assertEqual([question['found'] is not None for question in page['questions']], [shown, False])
                locked = models.Encounter.objects.select_related('workspace__category').get(pk=enc.pk)
                round_ = state.latest_round(enc)
                snap = exports.snapshot(locked, round_, {}, DRAFT, user, T0)
                self.assertEqual(([entry['kind'] for entry in snap['release_3']['found']], snap['release_3']['shown']),
                                 (['offered'] if shown else [], shown))
                made = client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
                    {'kind': 'draft', 'fmt': 'pdf', 'round': round_.number}), content_type='application/json')
                self.assertEqual(made.status_code, 201, made.content[:300])
                text = flat(client.get(made.json()['download_url']).content)
                self.assertEqual(f'The coding review read this as: {fa.READING}' in text, shown)
                self.assertIn(exports.FORMAT_VERSION_R3 if shown else exports.FORMAT_VERSION, text)


class StoredReportCurrencyTests(FoundAnswersMixin, r.CustomerCase, TestCase):
    """Refutation round 1, bytes-0: a stored report is answered again only while nothing it prints has changed - a
    decision on its round (release 1), and since release 3 an act on a found answer of the document (CPT Studio's
    withdrawal starts no round and records no decision, yet both reports print it, R3-17) and, for a round whose notes
    are checked again on reading, an ICD-10-CM release installed (D-F-40). The page marks such a report earlier, and the
    next request makes a fresh one, which a request after it answers again."""

    def listed(self, enc):
        return sorted((item['kind'], item['current'])
                      for item in self.client.get(f'/api/encounters/{enc.pk}').json()['reports'])

    def made(self, enc, kind):
        """(status, the export as answered, its PDF's text) of a request for the ``kind`` report of the round shown."""
        response = self.client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': kind, 'fmt': 'pdf', 'round': state.latest_round(enc).number}), content_type='application/json')
        answered = response.json()
        return response.status_code, answered, flat(self.client.get(answered['download_url']).content)

    def test_a_withdrawal_after_a_report_marks_it_earlier_and_the_next_request_prints_it(self):
        enc, _first, row = self.searched()
        self.members_round(enc, row)  # round 2, done: L1 45385, coded with row, which the reviewer used
        self.assertEqual(self.decide(enc, 'L1', '45385', 'approve').status_code, 201)
        for kind in ('approved', 'draft'):
            status, _answered, text = self.made(enc, kind)
            self.assertEqual(status, 201)
            self.assertNotIn('Withdrawn by CPT Studio', text)
        self.assertEqual(self.listed(enc), [('approved', True), ('draft', True)])
        rounds, decided = models.CodingRound.objects.filter(encounter=enc).count(), models.CodeDecision.objects.count()
        found_act(row, Action.WITHDRAWN, actor=f.user('platform-operator'))  # CPT Studio's withdrawal
        self.assertEqual((models.CodingRound.objects.filter(encounter=enc).count(), models.CodeDecision.objects.count()),
                         (rounds, decided), 'no round started, no decision recorded')
        self.assertEqual(self.listed(enc), [('approved', False), ('draft', False)])
        for kind in ('approved', 'draft'):
            with self.subTest(report=kind):
                status, fresh, text = self.made(enc, kind)
                self.assertEqual(status, 201, 'made again: the stored copy omits the withdrawal')
                self.assertIn('Withdrawn by CPT Studio', text)
                status, again, _text = self.made(enc, kind)
                self.assertEqual((status, again['id']), (200, fresh['id']), 'the fresh copy is current: answered again')

    def test_a_release_installed_after_a_report_whose_note_is_checked_again_marks_it_earlier(self):
        from tests.test_r3_dx_lists import install_synthetic_release  # lane R's synthetic FY2027 (lane C's tests)

        def coded(state_):
            enc = self.encounter()  # date of service 2026-11-02: in FY2027
            round_ = r.write_round(enc, codes=[r.row('45385', 'ready')], diagnoses=[r.diagnosis_row(
                'D1', 'K63.5', 'ready', reference=r.synthetic_fact('K63.5', state_))])
            Round.objects.filter(pk=round_.pk).update(context={**round_.context, jobs.ICD10_KEY: 'on'})
            return enc
        checked_again, stored = coded('not_installed'), coded('valid')
        status, _answered, text = self.made(checked_again, 'draft')
        self.assertEqual(status, 201)
        self.assertIn('not installed yet', text)
        self.assertEqual(self.made(stored, 'draft')[0], 201)
        install_synthetic_release()
        self.assertEqual((self.listed(checked_again), self.listed(stored)), ([('draft', False)], [('draft', True)]),
                         'only a report whose note was checked again on reading')
        status, fresh, text = self.made(checked_again, 'draft')
        self.assertEqual(status, 201, 'made again: the stored copy still says the lists are not installed')
        self.assertNotIn('not installed yet', text)
        self.assertIn(customer.CHECKED_ON_OPEN, text)
        self.assertEqual(self.made(checked_again, 'draft')[:2][0], 200)
        self.assertEqual(self.made(stored, 'draft')[0], 200, 'a note never checked again: the stored copy stands')


# --- the state a stored report carries (the lead's D-X-84; refutation round 2, repairs-0 to -2) ---------------------------

WITHDRAWN_LINE = 'Withdrawn by CPT Studio'
NOT_INSTALLED = 'not installed yet'


def report_request(client, enc, kind):
    """(status, the answer's id, the PDF's text) of a request for the ``kind`` report of the round the page shows."""
    response = client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
        {'kind': kind, 'fmt': 'pdf', 'round': state.latest_round(enc).number}), content_type='application/json')
    answered = response.json()
    text = flat(client.get(answered['download_url']).content) if 'download_url' in answered else None
    return response.status_code, answered.get('id'), text


def listed_reports(client, enc) -> list:
    """[(kind, current)] of the document's reports as its page lists them, newest first."""
    return [(item['kind'], item['current']) for item in client.get(f'/api/encounters/{enc.pk}').json()['reports']]


def recorded_state(export_id):
    """The state the export.created row of export ``export_id`` carries (D-X-84), or None."""
    row = models.AuditEvent.objects.get(event=customer.EXPORT_MADE, data__export=export_id)
    return row.data.get(customer.MADE_FROM)


class ReportStateTests(FoundAnswersMixin, r.CustomerCase, TestCase):
    """D-X-84: every report made records on its export.created row the state it was made from - the acts on the
    document's found answers (how many, the newest one's id), the installed ICD-10-CM releases' versions and, for a
    draft, whether it listed what its round offers of the answers found (None when the round offers none); release 3.1
    (R4-7; its refutation, complete-0), the AMA's line it was drawn with - and is answered again only while that is
    still the state. A report stored before D-X-84 carries none: it was made before release 3.1, without the line, so it
    is made again (refutation round 1's time marks judged it until release 3.1); a state that cannot be read makes the
    report again."""

    def stored_without_state(self, enc, state_=None):
        """A draft of the latest round stored as a build before D-X-84 stored it - its export.created row with no state -,
        or with ``state_`` as its state."""
        round_, content = state.latest_round(enc), b'%PDF-1.4 synthetic\n%%EOF'
        export = models.ExportArtifact.objects.create(
            encounter=enc, round=round_, kind=DRAFT, fmt=exports.PDF, filename='CPT-Studio-draft-earlier.pdf',
            content=content, sha256=hashlib.sha256(content).hexdigest(), created_by=self.reviewer)
        data = {} if state_ is None else {customer.MADE_FROM: state_}
        audit.record(self.ws, customer.EXPORT_MADE, encounter=enc, actor=self.reviewer, export=str(export.pk),
                     round=str(round_.pk), number=round_.number, kind=DRAFT, fmt=exports.PDF, **data)
        return export

    def post(self, enc, kind='draft'):
        response = self.client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': kind, 'fmt': 'pdf', 'round': state.latest_round(enc).number}), content_type='application/json')
        return response.status_code, response.json()['id']

    def test_each_report_records_the_state_it_was_made_from(self):
        from tests.test_r3_dx_lists import install_synthetic_release  # lane R's synthetic FY2027 (lane C's tests)
        install_synthetic_release()
        enc, _first, row = self.searched()
        self.members_round(enc, row)  # round 2, done, coded with row, which the reviewer used: one act
        self.assertEqual(self.decide(enc, 'L1', '45385', 'approve').status_code, 201)
        used = Action.objects.get(found_answer=row)
        for kind in ('approved', 'draft'):
            with self.subTest(report=kind):
                status, made, _text = report_request(self.client, enc, kind)
                self.assertEqual(status, 201)
                # round 2 offers no found answer of its own: the answer step changes nothing its draft prints; release
                # 3.1 (R4-7; its refutation, complete-0): the AMA's line it was drawn with. Release 4.5 (the lead's
                # D991): no 'pages' - the round has no page check, and its uncited line's per-line note (D988) is the
                # page's and the API's alone, never printed, so never in a report's state (repair 3 had marked it).
                # Release 4.6 (the clinical lens's R46-LENS-7): 'quotes' - that line's quotes ARE printed, each
                # labelled REVIEW_QUOTE, so the state carries those words
                round_ = state.latest_round(enc)
                self.assertTrue(uncited_lines(round_))
                self.assertRegex(customer.quote_mark(round_), r'^quotes-[0-9a-f]{32}$')
                self.assertEqual(recorded_state(made), {'acts': [1, used.pk], 'lists': ['FY2027'], 'offers': None,
                                                        'notice': ama.AMA_LINE,
                                                        'quotes': customer.quote_mark(round_)})
                self.assertIsNone(customer.page_mark(round_))
        self.assertEqual(listed_reports(self.client, enc), [('draft', True), ('approved', True)])

    def test_a_report_stored_before_its_state_was_recorded_is_made_again_with_the_line(self):
        # release 3.1 (R4-7; its refutation, complete-0): a report stored before D-X-84 was made before release 3.1, so
        # without the AMA's line - nothing since, yet it is listed earlier and the next request makes it again (until
        # release 3.1, refutation round 1's time marks judged it current here and the request answered it: 200)
        enc, _first, row = self.searched()
        self.members_round(enc, row)
        earlier = self.stored_without_state(enc)
        self.assertEqual(listed_reports(self.client, enc), [('draft', False)], 'it carries no line')
        status, made = self.post(enc)
        self.assertEqual(status, 201)
        self.assertNotEqual(made, str(earlier.pk))
        self.assertEqual(recorded_state(made)['notice'], ama.AMA_LINE)
        self.assertEqual(recorded_state(made)['acts'], [1, Action.objects.filter(found_answer=row).latest('pk').pk])
        self.assertEqual(listed_reports(self.client, enc), [('draft', True), ('draft', False)])
        self.assertEqual(self.post(enc), (200, made), 'the fresh copy carries the line: answered again')
        served = self.client.get(f'/api/reports/{earlier.pk}/download')
        self.assertEqual((served.status_code, served.content), (200, b'%PDF-1.4 synthetic\n%%EOF'))  # as stored
        found_act(row, Action.WITHDRAWN, actor=f.user('platform-operator'))  # and D-X-84's state still decides
        self.assertEqual(listed_reports(self.client, enc), [('draft', False), ('draft', False)])

    def test_a_state_that_cannot_be_read_makes_the_report_again(self):
        for written in ('not a state', ['acts', 1], 7):
            with self.subTest(state=written):
                enc, _first, row = self.searched()
                self.members_round(enc, row)
                earlier = self.stored_without_state(enc, written)
                self.assertEqual(listed_reports(self.client, enc), [('draft', False)])
                status, made = self.post(enc)
                self.assertEqual(status, 201)
                self.assertNotEqual(made, str(earlier.pk))
                self.assertEqual(self.post(enc), (200, made), 'the fresh copy carries a state that can be read')


class DraftAnswerStepTests(r.CustomerCase, TestCase):
    """Refutation round 2, repairs-1 (D-X-84): the draft lists what its round offers of the answers found only with the
    answer step on for the workspace (refutation round 1, truth-4), so a draft made before the step is switched - by
    setting or by the features' scope - prints what the page no longer shows, or leaves out what it now shows: its state
    says which way it listed them, and once the step is switched it is listed earlier and made again. Between 'show' and
    'auto' nothing it prints changes and it stands; a round that offers no found answer is never made again for it."""

    searched_in = DraftFoundAnswersTests.searched_in

    @staticmethod
    def features(auto_answer, scope=(f.GI,)):
        return override_settings(ICD10='off', AUTO_ANSWER=auto_answer, FEATURE_SPECIALTIES=scope)

    def test_a_draft_made_before_the_answer_step_is_switched_is_made_again(self):
        reading = f'The coding review read this as: {fa.READING}'
        for first, then, scope in (('show', 'off', (f.GI,)), ('off', 'show', (f.GI,)),
                                   ('show', 'show', (f.NEUROSURGERY,))):
            with self.subTest(first=first, then=then, scope=scope):
                with self.features(first):
                    enc, user = self.searched_in(f.GI)
                    client = self.client_for(user)
                    status, made, text = report_request(client, enc, 'draft')
                    self.assertEqual((status, reading in text), (201, first != 'off'))
                shown_then = then != 'off' and scope == (f.GI,)
                with self.features(then, scope):
                    page = client.get(f'/api/encounters/{enc.pk}').json()
                    self.assertEqual(page['questions'][0]['found'] is not None, shown_then)
                    self.assertEqual(listed_reports(client, enc), [('draft', False)],
                                     'it no longer prints what the page shows')
                    status, fresh, text = report_request(client, enc, 'draft')
                    self.assertEqual((status, reading in text), (201, shown_then))
                    self.assertIn(exports.FORMAT_VERSION_R3 if shown_then else exports.FORMAT_VERSION, text)
                    self.assertNotEqual(fresh, made)
                    self.assertEqual(report_request(client, enc, 'draft')[:2], (200, fresh))
                # each says which way it listed what the round offers
                self.assertEqual((recorded_state(made)['offers'], recorded_state(fresh)['offers']),
                                 (first != 'off', shown_then))

    def test_a_switch_that_changes_nothing_a_draft_prints_leaves_it_current(self):
        with self.features('show'):
            enc, user = self.searched_in(f.GI)
            client = self.client_for(user)
            status, made, _text = report_request(client, enc, 'draft')
            self.assertEqual(status, 201)
        with self.features('auto'):  # both on: the draft lists what it listed
            self.assertEqual(listed_reports(client, enc), [('draft', True)])
            self.assertEqual(report_request(client, enc, 'draft')[:2], (200, made))
        # a round that offers no found answer of its own (its only one acted on): the step changes nothing it prints
        with self.features('show'):
            enc, user = self.searched_in(f.GI)
            found_act(models.FoundAnswer.objects.get(round__encounter=enc), Action.REJECTED, actor=user)
            client = self.client_for(user)
            status, made, _text = report_request(client, enc, 'draft')
            self.assertEqual(status, 201)
        with self.features('off'):
            self.assertEqual(listed_reports(client, enc), [('draft', True)])
            self.assertEqual(report_request(client, enc, 'draft')[:2], (200, made))
        self.assertIsNone(recorded_state(made)['offers'])


class ReusedDraftCopyTests(r.CustomerCase, TestCase):
    """Refutation round 3 (the check of round 2's repairs: two LOWs in D-X-84's answer step). A request for a report the
    page lists as current answers that stored copy (release 1, C5), and says current as the page lists it:
    - the 200's current: a draft whose round offers an answer found records in its state which way it listed it, and
      the request's answer judged that state without the answer step - so every such 200 said current: false while the
      page listed the same copy current (exports.current_export now hands the copy the step it was judged with);
    - the step is the one part of a draft's state that switches back: after 'show', 'off' and 'show' again the page
      lists the first draft current again, and a request stored a third copy - two current drafts of one round - because
      only the newest copy was judged (exports.current_export now judges every copy, newest first).
    Real rows through the API: a GI practice, ICD-10 off, round 1 offering q1's accepted found answer nobody acted on."""

    searched_in = DraftFoundAnswersTests.searched_in
    features = staticmethod(DraftAnswerStepTests.features)

    @staticmethod
    def request(client, enc, kind='draft'):
        """(status, the whole answer) of a request for the ``kind`` report of the round the page shows."""
        response = client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': kind, 'fmt': 'pdf', 'round': state.latest_round(enc).number}), content_type='application/json')
        return response.status_code, response.json()

    @staticmethod
    def listed(client, enc) -> list:
        """The document's reports as its page lists them, newest first, each whole."""
        return client.get(f'/api/encounters/{enc.pk}').json()['reports']

    def test_a_stored_copy_answered_again_says_current_as_the_page_lists_it(self):
        for step in ('show', 'off', 'auto'):
            with self.subTest(step=step), self.features(step):
                enc, user = self.searched_in(f.GI)
                client = self.client_for(user)
                status, made = self.request(client, enc)
                self.assertEqual((status, made['current']), (201, True))
                self.assertEqual(recorded_state(made['id'])['offers'], step != 'off', 'its state carries the step')
                self.assertEqual(self.listed(client, enc), [made])
                status, again = self.request(client, enc)
                self.assertEqual((status, again['id']), (200, made['id']))
                self.assertIs(again['current'], True, 'the page lists this very copy as current')
                self.assertEqual(again, made, 'the 200 answers the stored copy in the shape the page lists it')
                self.assertEqual(self.listed(client, enc), [again])
        # the control: an approved report that lists no answer carries no step (one whose answers were all typed does:
        # tests/test_r3_answer_step_off.py), and its 200 said current before
        with self.features('show'):
            enc, user = self.searched_in(f.GI)
            client = self.client_for(user)
            self.assertEqual(self.decide(enc, 'L1', '45385', 'approve', user=user).status_code, 201)
            status, made = self.request(client, enc, 'approved')
            self.assertEqual(status, 201)
            self.assertIsNone(recorded_state(made['id'])['offers'])
            self.assertEqual(self.request(client, enc, 'approved'), (200, made))

    def test_after_the_step_is_switched_back_a_request_answers_the_copy_the_page_lists_current(self):
        with self.features('show'):
            enc, user = self.searched_in(f.GI)
            client = self.client_for(user)
            status, first = self.request(client, enc)
            self.assertEqual(status, 201)
        with self.features('off'):
            status, second = self.request(client, enc)
            self.assertEqual(status, 201)
            self.assertEqual([(item['id'], item['current']) for item in self.listed(client, enc)],
                             [(second['id'], True), (first['id'], False)])
        with self.features('show'):  # back on: the page lists the first draft current again
            self.assertEqual([(item['id'], item['current']) for item in self.listed(client, enc)],
                             [(second['id'], False), (first['id'], True)])
            self.assertEqual(self.request(client, enc), (200, first), 'the copy the page lists current, answered again')
            self.assertEqual([(item['id'], item['current']) for item in self.listed(client, enc)],
                             [(second['id'], False), (first['id'], True)], 'no third copy, one current draft')
        with self.features('off'):  # and off again: the second
            self.assertEqual(self.request(client, enc), (200, second))
            self.assertEqual([(item['id'], item['current']) for item in self.listed(client, enc)],
                             [(second['id'], True), (first['id'], False)])
        self.assertEqual(models.ExportArtifact.objects.filter(encounter=enc).count(), 2)
        self.assertEqual(models.AuditEvent.objects.filter(encounter=enc, event='export.reused').count(), 2)

    def test_an_older_copy_is_answered_only_while_nothing_else_it_prints_changed(self):
        # whatever the step, a copy older than a decision or an act on the document's found answers is never answered
        for later in ('a decision', 'an act'):
            with self.subTest(later=later):
                with self.features('show'):
                    enc, user = self.searched_in(f.GI)
                    client = self.client_for(user)
                    status, first = self.request(client, enc)
                    self.assertEqual(status, 201)
                with self.features('off'):
                    status, second = self.request(client, enc)
                    self.assertEqual(status, 201)
                if later == 'a decision':
                    self.assertEqual(self.decide(enc, 'L1', '45385', 'approve', user=user).status_code, 201)
                else:  # CPT Studio's withdrawal: an act that starts no round and records no decision (R3-13)
                    found_act(models.FoundAnswer.objects.get(round__encounter=enc), Action.WITHDRAWN,
                              actor=f.user('platform-operator'))
                with self.features('show'):
                    self.assertEqual([(item['id'], item['current']) for item in self.listed(client, enc)],
                                     [(second['id'], False), (first['id'], False)])
                    status, third = self.request(client, enc)
                    self.assertEqual(status, 201)
                    self.assertNotIn(third['id'], (first['id'], second['id']))
                    self.assertEqual([(item['id'], item['current']) for item in self.listed(client, enc)],
                                     [(third['id'], True), (second['id'], False), (first['id'], False)])


class InFlightWithdrawalTests(FoundAnswersMixin, r.CustomerCase, TransactionTestCase):
    """Refutation round 2, repairs-0 (HIGH), and D-X-84: a report made while CPT Studio's withdrawal is in flight - its act
    inserted before the report, committed after it - is never left current, on two real connections and the real
    operator path (operator.set_answer_hold with a date): shape A, the withdrawal held after its act while both reports
    are made; shape B, the withdrawal untouched while a report draws its PDF under the document's lock; shape C, a
    withdrawal committed between a report's snapshot and its row - the state is read before the snapshot, so it is never
    newer than what the report prints. Each report made meanwhile prints the withdrawal's absence (it was not committed),
    is then listed earlier, and the next request makes it again with "Withdrawn by CPT Studio"; the request after it
    answers the fresh copy. Orderings are forced through the database's own lock waits (pg_blocking_pids)."""

    def setUp(self):
        super().setUp()
        self.operator_user = f.user('platform-operator')
        self.enc, _first, self.row = self.searched()
        self.members_round(self.enc, self.row)  # round 2, done: L1 45385, coded with row, which the reviewer used
        self.assertEqual(self.decide(self.enc, 'L1', '45385', 'approve').status_code, 201)
        self.results, self.pids = {}, {}

    def start(self, name, act):
        """``act`` on a thread of its own, named ``name``, on its own connection: its backend's pid, then its outcome."""
        def run():
            try:
                with connection.cursor() as cursor:
                    cursor.execute('SELECT pg_backend_pid()')
                    self.pids[name] = cursor.fetchone()[0]
                self.results[name] = ('done', act())
            except BaseException as exc:  # noqa: BLE001 - kept for the assertions
                self.results[name] = ('raised', exc)
            finally:
                connection.close()
        thread = threading.Thread(target=run, name=name, daemon=True)
        thread.start()
        return thread

    def waits_for(self, waiter, holder) -> bool:
        if waiter not in self.pids or holder not in self.pids:
            return False
        with connection.cursor() as cursor:
            cursor.execute('SELECT %s::int = ANY(pg_blocking_pids(%s::int))', [self.pids[holder], self.pids[waiter]])
            return bool(cursor.fetchone()[0])

    def until(self, condition, message, timeout=30.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if condition():
                return
            time.sleep(0.02)
        self.fail(message)

    def withdraw(self):
        return operator.set_answer_hold(user=self.operator_user, note='Synthetic: the answers used today are wrong.',
                                        withdraw_since=timezone.localdate())

    def made_again(self, kinds, line=True):
        """Each report listed earlier; the next request makes it again - with the withdrawal (``line``) -; the one after
        answers it."""
        client = self.client_for(self.reviewer)
        self.assertEqual(sorted(listed_reports(client, self.enc)), sorted((kind, False) for kind in kinds),
                         'an act committed after the report was made: it is not current')
        for kind in kinds:
            with self.subTest(report=kind):
                status, fresh, text = report_request(client, self.enc, kind)
                self.assertEqual(status, 201, 'made again: the stored copy omits an act')
                if line:
                    self.assertIn(WITHDRAWN_LINE, text)
                self.assertEqual(report_request(client, self.enc, kind)[:2], (200, fresh))

    def test_a_shape_reports_made_while_the_withdrawal_is_held_after_its_act(self):
        inserted, go = threading.Event(), threading.Event()
        real = jobs.cancel_withdrawn_rounds

        def held(withdrawn):
            if threading.current_thread().name == 'withdrawal':
                inserted.set()  # its act is inserted, not committed
                go.wait(60)
            return real(withdrawn)

        made = {}
        with mock.patch.object(jobs, 'cancel_withdrawn_rounds', side_effect=held):
            worker = self.start('withdrawal', self.withdraw)
            try:
                self.assertTrue(inserted.wait(60), 'the withdrawal never reached its act')
                self.assertEqual(Action.objects.filter(found_answer=self.row).count(), 1, 'its act is not committed')
                client = self.client_for(self.reviewer)
                for kind in ('approved', 'draft'):
                    made[kind] = report_request(client, self.enc, kind)
            finally:
                go.set()
                worker.join(60)
        self.assertEqual(self.results['withdrawal'][0], 'done', self.results)
        for kind, (status, _id, text) in made.items():
            self.assertEqual((kind, status, WITHDRAWN_LINE in text), (kind, 201, False))
        withdrawn = Action.objects.get(found_answer=self.row, action=Action.WITHDRAWN)
        self.assertLess(withdrawn.created_at, models.ExportArtifact.objects.get(pk=made['approved'][1]).created_at,
                        'the act was inserted before the report it is not in: no time order can tell')
        self.made_again(('approved', 'draft'))

    def shape_b(self, kind):
        rendering, go = threading.Event(), threading.Event()
        real = exports.render_pdf

        def slow(snap, encounter, round_):
            if threading.current_thread().name == 'report':
                rendering.set()  # its snapshot is read and the document's row is locked
                go.wait(60)
            return real(snap, encounter, round_)

        threads = []
        with mock.patch.object(exports, 'render_pdf', side_effect=slow):
            try:
                threads.append(self.start('report', lambda: report_request(self.client_for(self.reviewer), self.enc,
                                                                           kind)))
                self.assertTrue(rendering.wait(60), 'the report never reached its PDF')
                threads.append(self.start('withdrawal', self.withdraw))  # the real path, nothing in it touched
                self.until(lambda: self.waits_for('withdrawal', 'report'), 'the withdrawal never waited for the report')
            finally:
                go.set()
                for thread in threads:
                    thread.join(60)
        self.assertEqual([self.results[name][0] for name in ('report', 'withdrawal')], ['done', 'done'], self.results)
        status, _id, text = self.results['report'][1]
        self.assertEqual((status, WITHDRAWN_LINE in text), (201, False))
        self.made_again((kind,))

    def test_b_shape_an_untouched_withdrawal_while_the_approved_report_draws(self):
        self.shape_b('approved')

    def test_b_shape_an_untouched_withdrawal_while_the_draft_draws(self):
        self.shape_b('draft')

    def test_c_shape_a_withdrawal_committed_between_the_snapshot_and_the_report(self):
        real = exports.snapshot

        def then_withdrawn(*args, **kwargs):
            snap = real(*args, **kwargs)
            if threading.current_thread() is threading.main_thread():
                worker = self.start('withdrawal', lambda: found_act(self.row, Action.WITHDRAWN,
                                                                    actor=self.operator_user))
                worker.join(60)  # committed while the report is still open
            return snap

        client = self.client_for(self.reviewer)
        with mock.patch.object(exports, 'snapshot', side_effect=then_withdrawn):
            status, _id, text = report_request(client, self.enc, 'draft')
        self.assertEqual(self.results['withdrawal'][0], 'done', self.results)
        self.assertEqual((status, WITHDRAWN_LINE in text), (201, False))
        self.made_again(('draft',))

    def test_e_shape_an_act_inserted_before_another_and_committed_after_it(self):
        # the count beside the newest id: an act inserted first and committed last leaves the newest id where it was
        # when the report read it, and the count still moves (report_state: whenever it was inserted)
        inserted, go = threading.Event(), threading.Event()

        def early():
            with transaction.atomic():
                rejected = found_act(self.row, Action.REJECTED, actor=self.reviewer)
                inserted.set()
                go.wait(60)
            return rejected.pk

        worker = self.start('early', early)
        try:
            self.assertTrue(inserted.wait(60), 'the early act was never inserted')
            later = found_act(self.row, Action.WITHDRAWN, actor=self.operator_user)  # committed first
            status, made, _text = report_request(self.client_for(self.reviewer), self.enc, 'draft')
        finally:
            go.set()
            worker.join(60)
        self.assertEqual(self.results['early'][0], 'done', self.results)
        self.assertLess(self.results['early'][1], later.pk, 'inserted first: the lower id')
        self.assertEqual(status, 201)
        self.made_again(('draft',), line=False)
        self.assertEqual(recorded_state(made)['acts'], [2, later.pk], 'the newest id it saw is still the newest')


class InFlightInstallTests(r.CustomerCase, TransactionTestCase):
    """Refutation round 2, repairs-2, and D-X-84: a report of a round whose notes are checked again on reading (D1 stored
    not_installed), made while an ICD-10-CM release is installed - lane R's real importer over its synthetic FY2027
    archive (tests.test_icd10cm), its release row inserted before the report and committed after it - is never left
    current: held open at its last write while the draft is made (A), or committed while the draft draws its PDF (D).
    The draft says the lists are not installed (they were not, for it), is then listed earlier, and the next request
    makes it again with the note checked now; the request after it answers the fresh copy."""

    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        patcher = mock.patch.object(icd10cm_import, 'MIN_VALID_CODES', 1)  # the synthetic release's size (lane R's)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.enc = self.encounter()  # date of service 2026-11-02: in FY2027
        round_ = r.write_round(self.enc, codes=[r.row('45385', 'ready')], diagnoses=[r.diagnosis_row(
            'D1', 'K63.5', 'ready', reference=r.synthetic_fact('K63.5', 'not_installed'))])
        Round.objects.filter(pk=round_.pk).update(context={**round_.context, jobs.ICD10_KEY: 'on'})
        self.results = {}

    def install(self):
        from tests.test_icd10cm import FY27, build_archive, pins_for, synthetic_rows  # lane R's synthetic release
        rows = synthetic_rows(FY27)
        data, codes_bytes, order_bytes = build_archive(FY27, rows)
        path = self.folder / 'fy2027.zip'
        path.write_bytes(data)
        return icd10cm_import.import_release(str(path), pins_for(FY27, data, codes_bytes, order_bytes, rows),
                                             no_earlier=True)

    def start(self, name, act):
        def run():
            try:
                self.results[name] = ('done', act())
            except BaseException as exc:  # noqa: BLE001 - kept for the assertions
                self.results[name] = ('raised', exc)
            finally:
                connection.close()
        thread = threading.Thread(target=run, name=name, daemon=True)
        thread.start()
        return thread

    def made_again(self):
        client = self.client_for(self.reviewer)
        self.assertEqual(listed_reports(client, self.enc), [('draft', False)],
                         'the release committed after the draft was made: it is not current')
        status, fresh, text = report_request(client, self.enc, 'draft')
        self.assertEqual(status, 201, 'made again: the stored copy says the lists are not installed')
        self.assertNotIn(NOT_INSTALLED, text)
        self.assertIn(customer.CHECKED_ON_OPEN, text)
        self.assertEqual(report_request(client, self.enc, 'draft')[:2], (200, fresh))

    def test_a_shape_a_draft_made_inside_an_open_install(self):
        written, go = threading.Event(), threading.Event()
        real = security_events.record

        def held(event, **data):
            if event == icd10cm_import.EVENT and threading.current_thread().name == 'install':
                written.set()  # the release row and its codes are inserted, not committed
                go.wait(120)
            return real(event, **data)

        with mock.patch.object(security_events, 'record', held):
            worker = self.start('install', self.install)
            try:
                self.assertTrue(written.wait(120), 'the install never reached its last write')
                self.assertFalse(models.DiagnosisRelease.objects.exists(), 'its release is not committed')
                status, made, text = report_request(self.client_for(self.reviewer), self.enc, 'draft')
            finally:
                go.set()
                worker.join(120)
        self.assertEqual(self.results['install'][0], 'done', self.results)
        self.assertEqual((status, NOT_INSTALLED in text), (201, True))
        self.assertLess(models.DiagnosisRelease.objects.get().loaded_at,
                        models.ExportArtifact.objects.get(pk=made).created_at,
                        'the release row was inserted before the draft it is not in: no time order can tell')
        self.made_again()

    def test_d_shape_an_install_committed_while_the_draft_draws(self):
        rendering, go = threading.Event(), threading.Event()
        real = exports.render_pdf

        def slow(snap, encounter, round_):
            if threading.current_thread().name == 'report':
                rendering.set()
                go.wait(120)
            return real(snap, encounter, round_)

        threads = []
        with mock.patch.object(exports, 'render_pdf', side_effect=slow):
            try:
                threads.append(self.start('report', lambda: report_request(self.client_for(self.reviewer), self.enc,
                                                                           'draft')))
                self.assertTrue(rendering.wait(120), 'the draft never reached its PDF')
                threads.append(self.start('install', self.install))
                threads[-1].join(120)  # committed while the draft is still open: it locks no document
                self.assertEqual(self.results['install'][0], 'done', self.results)
            finally:
                go.set()
                for thread in threads:
                    thread.join(120)
        self.assertEqual(self.results['report'][0], 'done', self.results)
        status, _made, text = self.results['report'][1]
        self.assertEqual((status, NOT_INSTALLED in text), (201, True))
        self.made_again()
