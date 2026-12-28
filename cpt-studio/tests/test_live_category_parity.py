"""The lead's D1152 (on the anesthesia build's S6): the anesthesia surfaces - a code row's anesthesia details, the second
check's, CMS's base units, CPT Studio's reason first on a code row (S2's R3-CLIN-5), the reports' @5 and the Excel file's
columns O to R - are an anesthesia round's alone. For a round of any of the six live categories (gastroenterology,
neurosurgery, orthopedic-surgery, vascular-surgery-vein, bariatrics-weight-loss, ophthalmology-eyes) every customer
surface is main 78d6f6b0's for the same round. Each is rendered here twice - by main 78d6f6b0's own modules
(tests/support/main_78d6f6b0.py: vendored, each pinned by its git blob id) and by this branch's - and compared:
- the draft and the approved PDF (their format labels included), the approved report's Excel file, record.json, the
  document's bundle (its zip, built in memory) and the practice export (every file of it): byte for byte - the export
  once Dictation Studio's part is set aside (without_dictation: its table and the manifest's two keys, which say here
  that the practice has none);
  the reports are held to main's own modules with DA-27's one change, that their times are in the practice's zone
  (tests/support/main_78d6f6b0.py: DA27), and OracleTests holds that the times are all that change is;
- the API's payload of the document (customer.encounter_json, which GET /api/encounters/<id> serves as JsonResponse) and
  the code rows that GET serves: byte for byte once the three keys the contract lists on every code row - anesthesia,
  second_check_anesthesia and base_units, each null on these rows - are set aside. That is the strongest equivalent the
  code allows: the customer contract's closed world lists every key on every code row
  (ops/verification/customer-contract.json), and tests/test_anesthesia_surfaces.py, unchanged, holds the three null on a
  GI round's rows;
- the page: tests/frontend/main_parity.test.cjs draws every customer fixture with main 78d6f6b0's app.js and this
  branch's and compares the markup byte for byte.

The rounds, in a practice of each live category: a DX round as combine stores one (release 3: its diagnoses, pointers,
questions and notes); a round coded with ICD-10 off (release 2's rows, one held while every review agreed and one
carrying another CPT Studio reason); and a round whose stored rows carry what an anesthesia round's do - the block on
every code row, CPT Studio's reasons (R3-CLIN-5's), the second check's details - which main reads as its rows' reasons
alone, and so must this branch: whether a round is an anesthesia round is its own mark (studio.customer.anesthesia_round,
studio.jobs.round_anesthesia), never anything its rows carry. On S6's head (2b3ad3c78) this module fails for every live
category (measured with S6's five studio modules put back in this tree): the DX round's Excel file (columns O to R, its
writer @3), the ICD-10-off round's API payload (R3-CLIN-5's sentence opening a live category's reason), the
anesthesia-shaped round's three keys (not null: its details shown) and the practice export (the keys in its record.json
files); and the Excel worlds' tests besides.

The controls, so no green here is vacuous: the oracle is main's own code (its blobs, and the names only this branch
defines absent from it); and an anesthesia round - marked as studio.jobs marks one - keeps S6's surfaces, which differ
from main's on every surface the comparison reads.

S8's repair (the lead's D1176 (3), the rulings' Clarification 11), L3-A1: a report's state marks an anesthesia round's
PDF content, so a PDF main's own exports.create made of an anesthesia round - release 4.7's web after a switch-back - is
made again here, never answered as current; every other round's state carries no mark, and main's PDF of a live
category's round is answered again as main answers it (AnesthesiaReportStateTests).

Re-aimed by the merge of main's release 4.7 into the anesthesia build (the lead's D1180): the oracle became main
09dee0ef's code (release 4.7 - its code rows' page_note carries 'reads', its review page a second-reading line), where
it was main 2a9ff087's (release 4.6 with eyes); so a live category's round was held to main's surfaces as main then
was, and a PDF main's own exports.create makes of an anesthesia round is release 4.7's - the release a switch-back
from the anesthesia build returns to.

Re-aimed again by main's model words (#1590, main 78d6f6b0; the verifier's F3, the lead's D1222): the oracle is main
78d6f6b0's code - release 4.7 with every field the coding review writes through the vendor-name filter (a code row's
modifiers; a diagnosis's code of no ICD-10-CM shape, wherever it is repeated) -, where it was main 09dee0ef's, which
served those fields as written. An oracle left there held this branch's filtered surfaces to release 4.7's unfiltered
ones and passed only because no round here named a vendor: the vendor-name round (vendor_kind) names one - L1's
modifiers '59' and 'per Claude', which main and this branch serve as '59' and 'per the system' - and fails against
main 09dee0ef's oracle. The model words move nothing a report's state marks (customer.report_state is the same code
on both) and nothing a round naming no vendor prints, so main's exports.create still makes release 4.7's PDF of an
anesthesia round (AnesthesiaReportStateTests).

Synthetic data only; nothing is sent.
"""
import copy
import hashlib
import importlib
import io
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from datetime import date, datetime, timezone as dt_timezone
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.http import JsonResponse
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from studio import customer, exports, jobs, models, physician_report, physician_xlsx, record_bundle, state, zones
from studio.fable import prompts
from studio.fable import result
from tests.support import coding as f
from tests.support import main_78d6f6b0 as main
from tests.support import report_times
from tests.support import rounds as r

NOW = datetime(2026, 12, 20, 9, 30, tzinfo=dt_timezone.utc)
DRAFT, APPROVED = exports.DRAFT, exports.APPROVED
# the six live categories (the lead's D1152), each a workspace category provisioned as the others are
LIVE = (f.GI, f.NEUROSURGERY, f.ORTHOPEDICS, f.VEIN, f.BARIATRICS, f.EYES)
# the three keys S6 put on every code row the API serves (studio.customer.code_json), null on any other round's
KEYS = record_bundle.ANESTHESIA_LINE_KEYS
DX_CONTEXT = {'service_date': '2026-10-05', 'insurance': 'medicare', jobs.ICD10_KEY: 'checker'}
PLAIN_CONTEXT = {'service_date': '2026-10-05', 'insurance': 'commercial'}
HELD_BY_STUDIO = 'CPT Studio held this line for a person.'  # a CPT Studio reason no live category's row is given


def dx_kind():
    """A DX round (release 3) as combine stores one: r.READER_DX and r.CHECKER_DX."""
    out = result.combine(r.READER_DX, r.CHECKER_DX, diagnoses=True)
    return 'DX round', out['codes'], out, DX_CONTEXT


def plain_kind():
    """A round coded with ICD-10 off (release 2's rows): a ready line, one held while every review agreed, one carrying
    another CPT Studio reason, a line not supported and a line the second check added."""
    rows = [r.row('45385', 'ready', reason='A 6 mm sigmoid polyp was removed by cold snare.', line='L1'),
            {**r.row('45380', 'needs_review', reason='A biopsy is documented.', line='L2'),
             'studio_reason': result.HELD_WHILE_AGREEING},
            {**r.row('45378', 'needs_review', reason='A diagnostic colonoscopy is documented.', line='L3'),
             'studio_reason': HELD_BY_STUDIO},
            r.row('43251', 'not_supported', reason='No snare was used in the upper tract.', line='L4'),
            r.row('43239', 'ready', reason='An upper endoscopy with biopsy is documented.', line='M1',
                  listed_by='checker')]
    extra = {'questions': [], 'problems': ['The note is not signed.'], 'diagnoses': None}
    return 'ICD-10 off round', rows, extra, PLAIN_CONTEXT


def anesthesia_rows():
    """The code rows an anesthesia round stores (combine with anesthesia, answered): L1 a time line the second check
    states 25 minutes for (CPT Studio's reason, its block, the second check's), L2 a separate line waiting for an answer;
    and two more as combine writes them in such a round - L3 whose block did not read (ANSWER_PART_UNREAD), L4 a
    qualifying circumstance held while the direction facts were never asked (DIRECTION_UNASKED)."""
    checker = copy.deepcopy(r.CHECKER_ANES)
    checker['reviews'][0]['correct_anesthesia'] = {**checker['reviews'][0]['correct_anesthesia'], 'minutes': 25}
    out = result.combine(r.READER_ANES, checker, diagnoses=True, anesthesia=True, answered=True,
                         service_date=date(2026, 10, 5))
    qualifying = result.anesthesia_block(f.anesthesia('qualifying', segments=(), minutes=None, add_on_to='L1',
                                                      procedure=None))
    rows = out['codes'] + [
        {**r.row('00811', 'needs_review', reason='The record documents the anesthesia.', units=None, line='L3'),
         prompts.ANESTHESIA_BLOCK: None, 'studio_reason': result.ANSWER_PART_UNREAD},
        {**r.row('99100', 'needs_review', reason='A qualifying circumstance is documented.', line='L4'),
         prompts.ANESTHESIA_BLOCK: qualifying, 'studio_reason': result.DIRECTION_UNASKED}]
    return rows, out


def anesthesia_shaped_kind():
    """A round of a live category whose stored rows carry what an anesthesia round's do (anesthesia_rows), its context
    a DX round's - no anesthesia mark."""
    rows, out = anesthesia_rows()
    return 'anesthesia-shaped round', rows, out, DX_CONTEXT


def anesthesia_kind():
    """The same rows in an anesthesia round: its context marked as studio.jobs marks one (ICD-10 on, anesthesia@1)."""
    rows, out = anesthesia_rows()
    return 'anesthesia round', rows, out, {**DX_CONTEXT, jobs.ANESTHESIA_KEY: jobs.ANESTHESIA_MODE}


def vendor_kind():
    """A round coded with ICD-10 off whose model-written field names a vendor (the verifier's F3, the lead's D1222):
    L1's modifiers as the coding review wrote them, '59' and 'per Claude', which every surface of main 78d6f6b0 (the
    model words, #1590: customer._modifiers) shows as '59' and 'per the system'; L2 a line that names none."""
    rows = [r.row('45385', 'ready', reason='A 6 mm sigmoid polyp was removed by cold snare.',
                  modifiers=['59', 'per Claude'], line='L1'),
            r.row('45380', 'needs_review', reason='A biopsy is documented.', line='L2')]
    extra = {'questions': [], 'problems': [], 'diagnoses': None}
    return 'vendor-name round', rows, extra, PLAIN_CONTEXT


def plain(test, payload):
    """``payload`` (an API payload, or a {'codes': [...]}) with the three keys set aside from each code row, each
    asserted null there first."""
    out = copy.deepcopy(payload)
    for row in out['codes']:
        test.assertEqual(tuple(row[key] for key in KEYS), (None, None, None), row['line'])
        for key in KEYS:
            del row[key]
    return out


def same(test, ours: bytes, theirs: bytes, what: str):
    """Byte for byte, or a message naming the first byte that differs (never the whole file)."""
    if ours == theirs:
        return
    at = next((n for n, (a, b) in enumerate(zip(ours, theirs)) if a != b), min(len(ours), len(theirs)))
    test.fail(f"{what} is not main 78d6f6b0's: {len(ours)} bytes against {len(theirs)}, first difference at byte {at}: "
              f'{ours[max(0, at - 60):at + 60]!r} against {theirs[max(0, at - 60):at + 60]!r}')


def surfaces(modules, enc, round_, membership, user) -> dict:
    """What ``modules`` (customer, exports, physician_report, record_bundle: main's or this branch's) give a customer of
    ``round_``, the document's latest: the API's payload, the draft and approved PDFs, the approved Excel file,
    record.json and the bundle - all read at NOW, by ``user`` (the reviewer) and ``membership`` (theirs)."""
    customer_, exports_, report_, bundle_ = modules
    current = state.current_decisions(round_)
    drafted = exports_.snapshot(enc, round_, current, DRAFT, user, NOW)
    approved = exports_.snapshot(enc, round_, current, APPROVED, user, NOW)
    return {'api': customer_.encounter_json(enc, membership, now=NOW, user=user),
            'the draft PDF': report_.render(drafted, encounter=enc, round_=round_),
            'the approved PDF': report_.render(approved, encounter=enc, round_=round_),
            'the approved Excel file': exports_.render_xlsx(approved, enc, round_),
            'record.json': bundle_._json_bytes(bundle_.record_json(enc, membership, now=NOW)),
            'the bundle': bundle_.bundle(enc, membership, now=NOW)}


def ours():
    return customer, exports, physician_report, record_bundle


def theirs(da27=True):
    return tuple(main.module(name, da27=da27) for name in ('customer', 'exports', 'physician_report', 'record_bundle'))


def files_of(root: Path) -> dict:
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in sorted(root.rglob('*')) if path.is_file()}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def without_dictation(test, files: dict) -> dict:
    """The files of a practice export as they would stand without Dictation Studio's part (dictation.export): its table,
    the manifest's two keys, and that table among the files listed and summed - each asserted to hold no dictation."""
    out, manifest = dict(files), json.loads(files['manifest.json'])
    test.assertEqual(out.pop('dictations.csv').splitlines(), [b'id,folder,title,signed_by,signed_at,document,adds_to'])
    test.assertEqual((manifest.pop('dictations'), manifest.pop('unsigned_dictations')), ([], 0))
    listed = [row for row in manifest['files'] if row['path'] != 'dictations.csv']
    test.assertEqual(len(listed), len(manifest['files']) - 1)
    out['manifest.json'] = record_bundle._json_bytes({**manifest, 'files': listed})
    sums = files['SHA256SUMS'].decode('utf-8').splitlines(keepends=True)
    kept = [line for line in sums if line != f"{sha(files['dictations.csv'])}  dictations.csv\n"]
    test.assertEqual(len(kept), len(sums) - 1)
    out['SHA256SUMS'] = ''.join(kept).replace(sha(files['manifest.json']), sha(out['manifest.json'])).encode('utf-8')
    return out


def pdf_text(data: bytes) -> str:
    return r.pdf_words(data)


def sheet1(content: bytes) -> str:
    return zipfile.ZipFile(io.BytesIO(content)).read('xl/worksheets/sheet1.xml').decode('utf-8')


def repacked(content: bytes, old: str, new: str) -> bytes:
    """``content`` (an Excel file) with ``old`` in its first sheet replaced by ``new`` - once - and packed again as the
    writer packs it (physician_xlsx._package), so the gate reads the change and nothing else."""
    archive = zipfile.ZipFile(io.BytesIO(content))
    text = archive.read('xl/worksheets/sheet1.xml').decode('utf-8')
    assert text.count(old) == 1, (text.count(old), old)
    return physician_xlsx._package(text.replace(old, new).encode('utf-8'), archive.read('xl/worksheets/sheet2.xml'),
                                   archive.read('xl/worksheets/sheet3.xml'))


class LiveCategoryCase(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals = tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name))
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        super().tearDownClass()

    def practice(self, slug):
        ws = f.workspace(f'Synthetic {slug} practice', slug=slug)
        owner = f.member(ws, role=models.Membership.OWNER)
        return ws, owner, models.Membership.objects.get(user=owner, workspace=ws)

    def document(self, ws, owner, kind):
        """A new document of ``ws`` whose round 1 is ``kind``'s, written as studio.jobs stores a round and its context
        set to the kind's (every other key of the snapshot kept, no ICD-10, anesthesia or CMS key but the kind's); its
        first line that can be approved approved by ``owner``, so the approved reports have a line: (its encounter,
        the round)."""
        _name, rows, extra, context = kind
        enc = f.encounter(ws, owner, service_date=context['service_date'], insurance=context['insurance'])
        f.upload(enc, owner)
        round_ = r.write_round(enc, codes=rows, questions=extra['questions'], problems=extra['problems'],
                               diagnoses=extra['diagnoses'])
        kept = {key: value for key, value in round_.context.items()
                if key not in (jobs.ICD10_KEY, jobs.ANESTHESIA_KEY, jobs.CMS_FACTS_KEY)}
        models.CodingRound.objects.filter(pk=round_.pk).update(context={**kept, **context})
        round_.refresh_from_db()
        line = next(row for row in customer.line_rows(round_) if row['status'] in ('ready', 'needs_review'))
        models.CodeDecision.objects.create(encounter=enc, round=round_, line=line['line'], code=line['code'],
                                           action=models.CodeDecision.APPROVE, reviewer=owner,
                                           reviewer_kind=owner.actor_kind)
        return enc, round_


class OracleTests(LiveCategoryCase):
    """The oracle is main 78d6f6b0's own code, so a comparison with it is never a comparison with this branch."""

    def test_the_oracle_is_main_78d6f6b0s_own_files_and_code(self):
        for name, blob in main.BLOBS.items():
            with self.subTest(name=name):
                self.assertEqual(main.git_blob_id((main.FIXTURES / f'{name}.txt').read_bytes()), blob)
        loaded = {name: main.module(name) for name in main.IMPORTS}
        for name, module in loaded.items():
            with self.subTest(module=name):
                self.assertIsNot(module, importlib.import_module(f'studio.{name}'))
        # main's names, never this branch's: no scope rule, no third writer, no anesthesia keys on a row
        self.assertNotIn('anesthesia_round', vars(loaded['customer']))
        self.assertNotIn('code_reason', vars(loaded['customer']))
        self.assertEqual(loaded['physician_xlsx'].WRITER, 'xlsx-writer@2')
        self.assertEqual(len(loaded['physician_xlsx'].HEADERS), 14)
        self.assertNotIn('FORMAT_VERSION_ANESTHESIA', vars(loaded['physician_report']))
        self.assertNotIn('ANESTHESIA_LINE_KEYS', vars(loaded['record_bundle']))
        # and each names the others' oracles, never today's modules
        self.assertIs(loaded['exports'].customer, loaded['customer'])
        self.assertIs(loaded['exports'].physician_report, loaded['physician_report'])
        self.assertIs(loaded['exports'].physician_xlsx, loaded['physician_xlsx'])
        self.assertIs(loaded['physician_report'].customer, loaded['customer'])
        self.assertIs(loaded['physician_xlsx'].physician_report, loaded['physician_report'])
        self.assertIs(loaded['record_bundle'].customer, loaded['customer'])
        self.assertEqual(loaded['customer'].code_json.__code__.co_filename, 'main-78d6f6b0 studio/customer.py')

    def test_da_27_s_change_of_its_reports_is_their_times_and_nothing_else(self):
        """Main's own reports, as main made them, print UTC. Once each of their times is told in the practice's zone, and
        so the day of the latest approval, which is another day there, they read word for word as today's; and the Excel
        file's cells once its two headings no longer name the zone."""
        from tests.test_physician_xlsx import cells_of
        ws, owner, membership = self.practice(f.GI)
        evening = datetime(2026, 12, 20, 3, 40, tzinfo=dt_timezone.utc)  # 7:40 PM of the 19th
        for kind in (dx_kind(), plain_kind()):
            with mock.patch.object(timezone, 'now', return_value=evening):
                enc, round_ = self.document(ws, owner, kind)
            mine, main_ = (surfaces(modules, enc, round_, membership, owner) for modules in (ours(), theirs(da27=False)))
            for name, approvals in (('the draft PDF', 0), ('the approved PDF', 1)):
                with self.subTest(round=kind[0], report=name):
                    said = pdf_text(main_[name])
                    self.assertIn('Prepared 20 Dec 2026, 09:30 UTC by', said)
                    figure = re.compile(r'20 Dec 2026(?= Approved code Not approved, not listed Latest approval)')
                    self.assertEqual(len(figure.findall(said)), approvals)
                    self.assertEqual(pdf_text(mine[name]), report_times.retold(figure.sub('19 Dec 2026', said)))
            with self.subTest(round=kind[0], report='the Excel file'):
                got, had = (cells_of(files['the approved Excel file']) for files in (mine, main_))
                headings = 0
                for sheet, cells in had.items():
                    for ref, (type_, value, style) in cells.items():
                        if value == 'Approved at (UTC)':
                            value, headings = 'Approved at', headings + 1
                        elif value == '20 Dec 2026' and cells.get(ref.replace('B', 'A'))[1] == 'Latest approval':
                            value = '19 Dec 2026'
                        cells[ref] = (type_, report_times.retold(value), style)
                self.assertEqual(headings, 2)
                self.assertEqual(got, had)


class LiveCategoryParityTests(LiveCategoryCase):
    """Every live category's round, on every customer surface, is main 78d6f6b0's (module docstring)."""

    def assert_main(self, enc, round_, membership, user, what):
        mine, main_ = surfaces(ours(), enc, round_, membership, user), surfaces(theirs(), enc, round_, membership, user)
        same(self, JsonResponse(plain(self, mine.pop('api'))).content, JsonResponse(main_.pop('api')).content,
             f'{what}: the API payload (the three null keys set aside)')
        for name, data in main_.items():
            same(self, mine[name], data, f'{what}: {name}')

    def test_every_live_category_s_rounds_are_main_s_on_every_surface(self):
        kinds = (dx_kind(), plain_kind(), anesthesia_shaped_kind())
        # the cases are what they say: the anesthesia-shaped rows carry blocks, CPT Studio's reasons and the second
        # check's details, which S6 shows wherever it finds them
        rows = kinds[2][1]
        self.assertTrue(all(prompts.ANESTHESIA_BLOCK in row for row in rows))
        self.assertGreaterEqual(sum(1 for row in rows if result.reason_shown_first(row)), 3)
        self.assertTrue(any(isinstance((row.get('second_check') or {}).get(prompts.ANESTHESIA_BLOCK), dict)
                            for row in rows))
        self.assertTrue(any(result.reason_shown_first(row) for row in kinds[1][1]))
        for slug in LIVE:
            ws, owner, membership = self.practice(slug)
            for kind in kinds:
                with self.subTest(category=slug, round=kind[0]):
                    enc, round_ = self.document(ws, owner, kind)
                    self.assertIsNone(jobs.round_anesthesia(round_))  # no anesthesia mark: a live category's round
                    self.assert_main(enc, round_, membership, owner, f'{slug}, {kind[0]}')
                    # the code rows GET /api/encounters/<id> serves, as served
                    client = Client()
                    client.force_login(owner)
                    response = client.get(f'/api/encounters/{enc.pk}')
                    self.assertEqual(response.status_code, 200)
                    main_codes = main.module('customer').encounter_json(enc, membership, now=NOW, user=owner)['codes']
                    same(self, JsonResponse(plain(self, {'codes': response.json()['codes']})).content,
                         JsonResponse({'codes': main_codes}).content, f'{slug}, {kind[0]}: GET\'s code rows')
            with self.subTest(category=slug, surface='the practice export'):
                self.assert_practice_export_is_main_s(ws)

    def test_a_live_category_s_round_whose_model_written_field_names_a_vendor_is_main_s_on_every_surface(self):
        # the verifier's F3 (the lead's D1222): main moved by #1590 (the model words: every model-written field passes
        # the vendor-name filter), so a live category's round is held to main 78d6f6b0's surfaces - an oracle still at
        # main 09dee0ef serves L1's modifiers as written, ['59', 'per Claude'], where this branch serves
        # ['59', 'per the system'], and fails here on GET's code rows
        kind = vendor_kind()
        for slug in LIVE:
            ws, owner, membership = self.practice(slug)
            with self.subTest(category=slug, round=kind[0]):
                enc, round_ = self.document(ws, owner, kind)
                self.assertIsNone(jobs.round_anesthesia(round_))  # no anesthesia mark: a live category's round
                # the case is what it says: the stored row names a vendor, and the page's code rows never show it
                self.assertEqual(next(row for row in round_.codes if row['line'] == 'L1')['modifiers'],
                                 ['59', 'per Claude'])
                client = Client()
                client.force_login(owner)
                response = client.get(f'/api/encounters/{enc.pk}')
                self.assertEqual(response.status_code, 200)
                served = response.json()['codes']
                self.assertEqual(next(row for row in served if row['line'] == 'L1')['modifiers'],
                                 ['59', 'per the system'])
                self.assertNotIn(b'Claude', JsonResponse({'codes': served}).content)
                # the code rows GET serves first (the field the model words filter), then every surface
                main_codes = main.module('customer').encounter_json(enc, membership, now=NOW, user=owner)['codes']
                same(self, JsonResponse(plain(self, {'codes': served})).content,
                     JsonResponse({'codes': main_codes}).content, f"{slug}, {kind[0]}: GET's code rows")
                self.assert_main(enc, round_, membership, owner, f'{slug}, {kind[0]}')
            with self.subTest(category=slug, round=kind[0], surface='the practice export'):
                self.assert_practice_export_is_main_s(ws, documents=1)  # the practice's one document, its record.json

    def assert_practice_export_is_main_s(self, ws, documents=3):
        with tempfile.TemporaryDirectory() as parent:
            mine = record_bundle.export_practice(ws, Path(parent) / 'branch', now=NOW)
            main_ = main.module('record_bundle').export_practice(ws, Path(parent) / 'main', now=NOW)
            written, theirs_ = files_of(Path(parent) / 'branch'), files_of(Path(parent) / 'main')
            ours_ = without_dictation(self, written)
            counted = lambda files: (len(files), sum(map(len, files.values())), sha(files['manifest.json']))
            self.assertEqual((mine['files'], mine['bytes'], mine['manifest_sha256']), counted(written))
            mine.update(zip(('files', 'bytes', 'manifest_sha256'), counted(ours_)))
            self.assertEqual((mine.pop('dictations'), mine.pop('unsigned_dictations')), (0, 0))
            self.assertEqual(mine, main_)
            self.assertEqual(sorted(ours_), sorted(theirs_))
            self.assertGreaterEqual(len([name for name in theirs_ if name.endswith('/record.json')]), documents)
            for name, data in theirs_.items():
                same(self, ours_[name], data, f'the practice export: {name}')

    def test_the_excel_file_of_a_live_category_is_main_s_writer_s_and_is_answered_again_as_main_answers_it(self):
        ws, owner, _membership = self.practice(f.GI)
        enc, round_ = self.document(ws, owner, anesthesia_shaped_kind())
        made = exports.create(enc, owner, APPROVED, exports.XLSX, round_number=round_.number)
        self.assertFalse(made.reused)
        event = models.AuditEvent.objects.get(event=customer.EXPORT_MADE, data__export=str(made.pk))
        self.assertEqual(event.data['writer'], physician_xlsx.WRITER)
        self.assertEqual(physician_xlsx.WRITER, main.module('physician_xlsx', da27=True).WRITER)
        self.assertEqual(main.module('physician_xlsx', da27=True).problems(f.report_bytes(made.pk)), ())
        again = exports.create(enc, owner, APPROVED, exports.XLSX, round_number=round_.number)
        self.assertEqual((again.pk, again.reused), (made.pk, True))  # main's writer's stored file: answered again


class AnesthesiaRoundControlTests(LiveCategoryCase):
    """The control: an anesthesia round, marked as studio.jobs marks one, keeps S6's surfaces - so the comparison above
    tells this branch's from main's on every surface it reads, and the scope rule reads the round's mark."""

    def test_an_anesthesia_round_keeps_the_anesthesia_build_s_surfaces_and_differs_from_main_on_each(self):
        ws = f.workspace('Synthetic anesthesia group', slug=f.ANESTHESIA)
        owner = f.member(ws, role=models.Membership.OWNER)
        membership = models.Membership.objects.get(user=owner, workspace=ws)
        enc, round_ = self.document(ws, owner, anesthesia_kind())
        self.assertTrue(customer.anesthesia_round(round_))
        mine, main_ = surfaces(ours(), enc, round_, membership, owner), surfaces(theirs(), enc, round_, membership, owner)
        stored = {row['line']: row for row in round_.codes}
        rows = {row['line']: row for row in mine['api']['codes']}
        # the API: CPT Studio's reason first (R3-CLIN-5), the details and the second check's; main shows neither
        for line in ('L1', 'L3', 'L4'):
            with self.subTest(line=line):
                said = result.reason_shown_first(stored[line])
                self.assertTrue(rows[line]['reason'].startswith(said))
                theirs_row = next(row for row in main_['api']['codes'] if row['line'] == line)
                self.assertFalse(theirs_row['reason'].startswith(said))
        self.assertEqual(rows['L1'][prompts.ANESTHESIA_BLOCK]['minutes'], 27)
        self.assertEqual(rows['L1']['second_check_anesthesia']['minutes'], 25)
        self.assertNotIn(prompts.ANESTHESIA_BLOCK, next(iter(main_['api']['codes'])))
        # the reports: @5 and the anesthesia lines; main's are @4 without them
        for name in ('the draft PDF', 'the approved PDF'):
            with self.subTest(report=name):
                self.assertIn('export@5', pdf_text(mine[name]))
                self.assertIn('Anesthesia: ', pdf_text(mine[name]))
                self.assertNotIn('export@5', pdf_text(main_[name]))
        # the Excel file: the anesthesia writer's, O to R; main's has no O
        self.assertIn('Anesthesia details', sheet1(mine['the approved Excel file']))
        self.assertIn('<dimension ref="A1:R', sheet1(mine['the approved Excel file']))
        self.assertIn('<dimension ref="A1:N', sheet1(main_['the approved Excel file']))
        # record.json and the bundle: the three keys on the rows; main's carry none
        self.assertIn(b'"second_check_anesthesia"', mine['record.json'])
        self.assertNotIn(b'"second_check_anesthesia"', main_['record.json'])
        self.assertNotEqual(mine['the bundle'], main_['the bundle'])
        # and through the reports API: the anesthesia writer's file, recorded as such - and, its writer being the
        # round's own, answered again while it is current (D-X-29's filter reads the round's writer, never WRITER alone)
        made = exports.create(enc, owner, APPROVED, exports.XLSX, round_number=round_.number)
        event = models.AuditEvent.objects.get(event=customer.EXPORT_MADE, data__export=str(made.pk))
        self.assertEqual(event.data['writer'], physician_xlsx.ANESTHESIA_WRITER)
        self.assertEqual(physician_xlsx.problems(f.report_bytes(made.pk), writer=physician_xlsx.ANESTHESIA_WRITER), ())
        again = exports.create(enc, owner, APPROVED, exports.XLSX, round_number=round_.number)
        self.assertEqual((again.pk, again.reused), (made.pk, True))

    def test_whether_a_round_is_an_anesthesia_round_is_its_mark_never_its_rows(self):
        # the same rows, read without a round, are an anesthesia round's (combine writes the block key on every row of
        # one); read with a round that has no mark, never - what the round says wins wherever a round is given
        rows, _out = anesthesia_rows()
        row = rows[0]
        self.assertTrue(customer.anesthesia_row(row))
        self.assertTrue(customer.code_reason(row).startswith(result.reason_shown_first(row)))
        unmarked = models.CodingRound(context=dict(DX_CONTEXT), state=models.CodingRound.DONE)
        marked = models.CodingRound(context={**DX_CONTEXT, jobs.ANESTHESIA_KEY: jobs.ANESTHESIA_MODE},
                                    state=models.CodingRound.DONE)
        self.assertEqual((customer.anesthesia_round(unmarked), customer.anesthesia_round(marked),
                          customer.anesthesia_round(None)), (False, True, False))
        plain_row = customer.code_json(row, {}, None, False, round_=unmarked)
        self.assertEqual(plain_row['reason'], customer._shown_or(row.get('reason'), ''))
        self.assertEqual(tuple(plain_row[key] for key in KEYS), (None, None, None))
        shown = customer.code_json(row, {}, None, False, round_=marked)
        self.assertTrue(shown['reason'].startswith(result.reason_shown_first(row)))
        self.assertIsNotNone(shown[prompts.ANESTHESIA_BLOCK])
        # and a round with an ICD-10 mode is needed for the mark to count (studio.jobs.round_anesthesia)
        no_icd10 = models.CodingRound(context={'service_date': '2026-10-05', jobs.ANESTHESIA_KEY: jobs.ANESTHESIA_MODE},
                                      state=models.CodingRound.DONE)
        self.assertFalse(customer.anesthesia_round(no_icd10))


class ExcelWorldsTests(LiveCategoryCase):
    """The approved Excel file's gate holds each writer's closed world (physician_xlsx.problems, the lead's D1152):
    main 78d6f6b0's A to N for every report but an anesthesia round's, A to R for that one - the round's own writer when
    the caller names it (exports.render_xlsx), else the world the file's used range names - and nothing of the other."""

    def files(self):
        gi_ws, gi_owner, _membership = self.practice(f.GI)
        gi_enc, gi_round = self.document(gi_ws, gi_owner, anesthesia_shaped_kind())
        anes_ws = f.workspace('Synthetic anesthesia group', slug=f.ANESTHESIA)
        anes_owner = f.member(anes_ws, role=models.Membership.OWNER)
        anes_enc, anes_round = self.document(anes_ws, anes_owner, anesthesia_kind())
        made = []
        for enc, round_, owner in ((gi_enc, gi_round, gi_owner), (anes_enc, anes_round, anes_owner)):
            snap = exports.snapshot(enc, round_, state.current_decisions(round_), APPROVED, owner, NOW)
            made.append(exports.render_xlsx(snap, enc, round_))
        return made

    def test_each_writer_s_file_passes_its_own_world_and_no_other(self):
        gi, anes = self.files()
        plain_writer, anesthesia_writer = physician_xlsx.WRITER, physician_xlsx.ANESTHESIA_WRITER
        self.assertEqual((plain_writer, anesthesia_writer), ('xlsx-writer@4', 'xlsx-writer@5'))  # DA-27; @2, @3 until then
        self.assertEqual(physician_xlsx.problems(gi), ())
        self.assertEqual(physician_xlsx.problems(gi, writer=plain_writer), ())
        self.assertIn('cell-unexpected', physician_xlsx.problems(gi, writer=anesthesia_writer))
        self.assertEqual(physician_xlsx.problems(anes), ())
        self.assertEqual(physician_xlsx.problems(anes, writer=anesthesia_writer), ())
        self.assertIn('cell-unexpected', physician_xlsx.problems(anes, writer=plain_writer))
        # main's gate, with DA-27's headings: the live category's file is its own; the anesthesia round's is no file main
        # makes; and as main had it, it takes neither, whose headings name no zone
        self.assertEqual(main.module('physician_xlsx', da27=True).problems(gi), ())
        self.assertNotEqual(main.module('physician_xlsx', da27=True).problems(anes), ())
        self.assertNotEqual(main.module('physician_xlsx').problems(gi), ())

    def test_a_cell_outside_a_writer_s_columns_is_refused(self):
        gi, anes = self.files()
        notes = '<t xml:space="preserve">Notes</t></is></c></row>'
        planted = repacked(gi, notes, '<t xml:space="preserve">Notes</t></is></c><c r="O4" s="1" t="inlineStr"><is>'
                                      '<t xml:space="preserve">Anesthesia details</t></is></c></row>')
        self.assertIn('cell-unexpected', physician_xlsx.problems(planted))
        self.assertIn('cell-unexpected', physician_xlsx.problems(planted, writer=physician_xlsx.WRITER))
        last = "<t xml:space=\"preserve\">Second check's anesthesia details</t></is></c></row>"
        planted = repacked(anes, last, last[:-len('</row>')] + '<c r="S4" s="1" t="inlineStr"><is>'
                                                              '<t xml:space="preserve">More</t></is></c></row>')
        self.assertIn('cell-unexpected', physician_xlsx.problems(planted))
        self.assertIn('cell-unexpected', physician_xlsx.problems(planted, writer=physician_xlsx.ANESTHESIA_WRITER))

    def test_the_gate_holds_a_file_to_its_round_s_writer_never_to_the_one_the_file_names(self):
        # a writer that laid a live category's report out in the anesthesia writer's columns (the layout told so, as a
        # fault would tell it) makes a file the gate alone could take for an anesthesia round's: exports.render_xlsx
        # names the round's own writer, so it is refused and nothing is stored (NotMade), never answered
        ws, owner, _membership = self.practice(f.GI)
        enc, round_ = self.document(ws, owner, anesthesia_shaped_kind())
        snap = exports.snapshot(enc, round_, state.current_decisions(round_), APPROVED, owner, NOW)
        with mock.patch.object(physician_xlsx, 'anesthesia_report', return_value=True):
            report = physician_report.build(snap, encounter=enc, round_=round_, all_lines=len(round_.codes))
            wide = physician_xlsx.write(report, snap['items'], snap['release_3'])
            self.assertIn('<dimension ref="A1:R', sheet1(wide))
            self.assertEqual(physician_xlsx.problems(wide), ())  # a file of the anesthesia writer's world, by itself
            with self.assertRaises(exports.NotMade):
                exports.render_xlsx(snap, enc, round_)
        self.assertNotEqual(physician_xlsx.problems(wide, writer=physician_xlsx.WRITER), ())

    def test_a_live_category_s_report_printing_an_anesthesia_line_is_refused_never_cut(self):
        # a report of a round that is no anesthesia round whose line printed an anesthesia line (none can: code_json
        # shows none there) is no file main's writer can carry: refused (line-notes-differ), never written without it
        ws, owner, _membership = self.practice(f.GI)
        enc, round_ = self.document(ws, owner, anesthesia_shaped_kind())
        snap = exports.snapshot(enc, round_, state.current_decisions(round_), APPROVED, owner, NOW)
        block = customer.anesthesia_shown(result.anesthesia_block(f.anesthesia()))
        items = [{**item, prompts.ANESTHESIA_BLOCK: block} for item in snap['items']]
        report = physician_report.build({**snap, 'items': items}, encounter=enc, round_=round_,
                                        all_lines=len(round_.codes))
        self.assertTrue(any(line.startswith(physician_report.ANESTHESIA_PREFIX) for line in report.rows[0].details))
        with self.assertRaises(physician_xlsx.Refused) as caught:
            physician_xlsx.write(report, items, snap['release_3'])
        self.assertEqual(caught.exception.args, ('line-notes-differ',))
        self.assertNotIn('anesthesia_round', snap['release_3'])


class PageParityTests(SimpleTestCase):
    """The page (module docstring): tests/frontend/main_parity.test.cjs, run by node as the Django suite runs app.test.cjs
    (tests/test_frontend.py BrowserLogicTests) - every test it declares passed, none skipped or todo, the two
    comparisons among them by name."""

    def test_every_fixture_is_drawn_as_main_78d6f6b0_draws_it(self):
        node = shutil.which('node')
        if node is None:
            self.skipTest('node is not installed; the page parity test needs it')
        path = Path(settings.BASE_DIR) / 'tests' / 'frontend' / 'main_parity.test.cjs'
        declared = len(re.findall(r'(?m)^test(?:\.(?:skip|todo|only))?\(', path.read_text(encoding='utf-8')))
        done = subprocess.run([node, '--test', '--test-reporter=tap', str(path)], cwd=settings.BASE_DIR,
                              capture_output=True, text=True, timeout=120, check=False)
        self.assertEqual(done.returncode, 0, done.stdout[-4000:] + done.stderr[-2000:])

        def total(name):
            return [int(n) for n in re.findall(rf'(?m)^# {name} (\d+)$', done.stdout)]
        self.assertGreaterEqual(declared, 4)
        self.assertEqual((total('fail')[-1:], total('skipped')[-1:], total('todo')[-1:]), ([0], [0], [0]))
        self.assertEqual(total('pass')[-1:], [declared])
        for name in ("every customer fixture's review page is main 78d6f6b0's, byte for byte \\(D1152\\)",
                     "every code row and every line's review-dialog detail is main 78d6f6b0's, byte for byte "
                     "\\(D1152\\)"):
            self.assertRegex(done.stdout, rf'(?m)^ok \d+ - {name}$')


class AnesthesiaReportStateTests(LiveCategoryCase):
    """S8's repair, L3-A1 (the lead's D1176 (3); the rulings' Clarification 11): a report's state marks an anesthesia
    round's PDF content (customer.report_state's 'anesthesia': this release's anesthesia format, export@5), as releases
    4.5, 4.6 and 4.7 each marked theirs - so after a switch-back and a return a PDF release 4.7 made of an anesthesia
    round (export@4: no minutes, no anesthesia details, no CPT Studio reasons) is made again here, never answered as the
    current report, while this release's own copy is answered again while it is current. The refutation's probe
    (build/s8/act/test_zz_lens_an8_probe.py.txt, LensReportReuseProbe) kept as a regression test: release 4.7's web is
    main's own exports.create (tests/support/main_78d6f6b0.py: release 4.7's with the model words, which move nothing
    a report's state marks - module docstring). Every other round's state is main's - no
    mark -, so a live category's PDF main made is answered again here as main answers it; and an Excel file carries
    no mark (its writer decides it, D-X-29)."""

    def test_l3_a1_a_pdf_release_4_7_made_of_an_anesthesia_round_is_made_again_here(self):
        ws = f.workspace('Synthetic anesthesia group', slug=f.ANESTHESIA)
        owner = f.member(ws, role=models.Membership.OWNER)
        membership = models.Membership.objects.get(user=owner, workspace=ws)
        enc, round_ = self.document(ws, owner, anesthesia_kind())
        self.assertTrue(customer.anesthesia_round(round_))
        for kind in (APPROVED, DRAFT):
            with self.subTest(kind=kind):
                theirs = main.module('exports').create(enc, owner, kind, 'pdf', round_number=round_.number)
                self.assertNotIn('Anesthesia: ', pdf_text(bytes(theirs.content)))  # release 4.7's: none of it
                ours = exports.create(enc, owner, kind, exports.PDF, round_number=round_.number)
                self.assertNotEqual(ours.pk, theirs.pk)
                self.assertFalse(ours.reused)
                text = pdf_text(f.report_bytes(ours.pk))
                self.assertIn('Anesthesia: ', text)
                self.assertIn('export@5', text)
                listed = {item['id']: item['current'] for item in
                          customer.encounter_json(enc, membership, now=NOW, user=owner)['reports']}
                self.assertEqual((listed[str(theirs.pk)], listed[str(ours.pk)]), (False, True))
                # this release's own copy is answered again while it is current (release 1, C5)
                again = exports.create(enc, owner, kind, exports.PDF, round_number=round_.number)
                self.assertEqual((again.pk, again.reused), (ours.pk, True))
        made = customer.report_state(enc.pk, round_, 'pdf')
        self.assertEqual(made['anesthesia_content'], physician_report.FORMAT_VERSION_ANESTHESIA)
        self.assertNotIn('anesthesia_content', customer.report_state(enc.pk, round_, 'xlsx'))

    def test_every_other_round_s_state_carries_no_mark_and_main_s_pdf_is_answered_again_as_main_answers_it(self):
        ws, owner, _membership = self.practice(f.GI)
        for kind in (dx_kind(), plain_kind(), anesthesia_shaped_kind()):
            with self.subTest(round=kind[0]):
                enc, round_ = self.document(ws, owner, kind)
                self.assertFalse(customer.anesthesia_round(round_))
                self.assertNotIn('anesthesia_content', customer.report_state(enc.pk, round_, 'pdf'))
                theirs = main.module('exports').create(enc, owner, APPROVED, 'pdf', round_number=round_.number)
                ours = exports.create(enc, owner, APPROVED, exports.PDF, round_number=round_.number)
                self.assertEqual((ours.pk, ours.reused), (theirs.pk, True))

    def test_a_report_made_before_da_27_is_given_out_as_it_was_made(self):
        """Main's own, whose times are UTC's and say so, for a practice that has chosen a zone since. Each stays listed as
        current and is downloaded as stored. A request for the PDF is answered with it; one for the Excel file, which
        another writer made (D-X-29), makes the file again."""
        from tests.test_physician_xlsx import cells_of
        ws, owner, _membership = self.practice(f.GI)
        enc, _round = self.document(ws, owner, dx_kind())
        made = {fmt: main.module('exports').create(enc, owner, APPROVED, fmt, round_number=1)
                for fmt in (exports.PDF, exports.XLSX)}
        zones.change(ws, 'America/New_York')
        client = Client()
        client.force_login(owner)
        listed = client.get(f'/api/encounters/{enc.pk}').json()['reports']
        self.assertEqual({row['id']: row['current'] for row in listed}, {str(export.pk): True for export in made.values()})
        for fmt, status in ((exports.PDF, 200), (exports.XLSX, 201)):
            with self.subTest(fmt=fmt):
                answer = client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
                    {'kind': APPROVED, 'fmt': fmt, 'round': 1}), content_type='application/json')
                self.assertEqual((answer.status_code, answer.json()['id'] == str(made[fmt].pk)), (status, status == 200))
                content = client.get(f'/api/reports/{made[fmt].pk}/download').content
                self.assertEqual(content, bytes(made[fmt].content))
                said = pdf_text(content) if fmt == exports.PDF else ' '.join(
                    value for sheet in cells_of(content).values() for _kind, value, _style in sheet.values())
                self.assertRegex(said, r'Prepared \d{1,2} [A-Z][a-z]{2} \d{4}, \d\d:\d\d UTC by ')
