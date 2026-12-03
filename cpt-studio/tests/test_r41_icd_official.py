"""Release 4.1, the ICD-10 follow-up (the lead's D569, on the owner's D568: Fable decides; code only retrieves official
data): in a round coded with ICD10=checker the second check is given, for the release in force on its date of service,
the ICD-10-CM Official Guidelines' sections D569 names, the Tabular List's notes on every code the first coder proposed,
and the Alphabetic Index entry each diagnosis was coded from, as the first coder named it in its new "index_entry"
(studio.reference.icd10cm_official, studio.jobs._with_official).

The owner's test's eleven ICD-10 misses (D527, D564), each replayed through the shipped job path with the fake coder -
the ten extra codes (M48.02 beside M47.12, twice; L84 with hammertoes; K64.4; Z12.11 on a surveillance exam; R97.8
from a history mention; Z98.62; an incidental M65.971; W19 for a snowboard fall; Z51.0 out of sequence) and the one
missing (an atypical meningioma coded D32.0, D42.0 by the Index) - in synthetic answers of this module's own words:
each asserts the checker's request carries the official text the case turns on, and that the round holds what the
replayed reads wrote (no code drops, adds or changes a diagnosis: the checker decides, measured only by a paid run).
The rule beyond them: a combination code with its component, a symptom with its diagnosis, a history that affects care
(which must stay) and a correct external cause (which must stay, the owner's D561) are given the same retrieval.

The Table-and-Index archive is a subset of CMS's FY2026-April one (tests/fixtures/icd10cm_tables, whole elements,
MANIFEST.json naming the source's sha256), zipped here under the official member names and pinned for the test as
icd10cm_official.TABLES pins the real ones. Synthetic answers; nothing reaches the network. Every test fails on
3d74dea8: the module does not exist there, and no checker is given any of this."""
import hashlib
import importlib
import io
import re
import tempfile
import zipfile
from datetime import date, datetime
from datetime import timezone as dt_timezone
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from studio import models
from studio.fable import prompts
from tests import test_r3_dx_job as dxjob
from tests.support import coding as f
from tests.support import rounds as r

FIXTURE = Path(settings.BASE_DIR) / 'tests' / 'fixtures' / 'icd10cm_tables'
DAY = '2026-09-22'  # in FY2026-April's window: the owner's test's dates of service
RELEASE = {'version': 'FY2026-April', 'fiscal_year': 2026, 'effective_start': date(2026, 4, 1),
           'fiscal_year_end': date(2026, 9, 30), 'archive_url': 'https://www.cms.gov/synthetic-acc41.zip',
           'archive_name': 'synthetic-acc41.zip', 'archive_size': 1, 'archive_sha256': '0' * 64,
           'codes_member': 'codes.txt', 'codes_sha256': '1' * 64, 'order_member': 'order.txt',
           'order_sha256': '2' * 64, 'valid_count': 1, 'header_count': 0,
           'retrieved_at': datetime(2026, 11, 1, 12, 0, tzinfo=dt_timezone.utc), 'source_note': 'Synthetic, acc41.'}
SECTIONS = ('I.A.12', 'I.B.4-6', 'I.B.9', 'I.C.20', 'I.C.21.c.3', 'I.C.21.c.4', 'I.C.21.c.5', 'I.C.21.c.8', 'IV')


def official():
    """studio.reference.icd10cm_official, or None where the tree has none (a failure in the tests, never an error)."""
    try:
        return importlib.import_module('studio.reference.icd10cm_official')
    except ModuleNotFoundError:
        return None


def fixture_zip() -> bytes:
    """The fixture's four XML members under CMS's own names, zipped with a fixed time (the same bytes every run)."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as archive:
        for kind in ('tabular', 'index', 'eindex', 'neoplasm'):
            info = zipfile.ZipInfo(f'Table and Index/icd10cm_{kind}_2026.xml', date_time=(2026, 1, 1, 0, 0, 0))
            archive.writestr(info, (FIXTURE / f'{kind}.xml').read_bytes())
    return out.getvalue()


def listed_in(version):
    """A stand-in for the lists' check (studio.jobs._icd10_check, as dxjob stands in for it) whose facts name the
    release ``version`` in force - the release the official text is for, read from the round's kept first lookup."""
    def answer(codes, service_date):
        iso = service_date.isoformat() if service_date else None
        return {code: {**r.synthetic_fact(code, 'valid', date=iso), 'release': version} for code in codes}
    return answer


def dx(code, entry, status='ready'):
    """One diagnosis as the reader writes it with the release-4.1 field: its code and the Index entry it named."""
    return {**f.diagnosis(code, status), 'index_entry': entry}


# The eleven cases: (category, the reader's diagnoses as [(code, the Index entry named)], what the checker must be
# given beside the guidelines - [(text that must be in its request)] -, the case's own words)
CASES = {
    'M48.02 beside M47.12 (1)': (f.NEUROSURGERY, [('M47.12', 'Spondylosis, with, myelopathy'),
                                                  ('M48.02', 'Stenosis, spinal, cervical region')],
                                 ['D2 M48.02, the Tabular List on its code:', 'M48.0 Spinal stenosis',
                                  'section I.B.9: 9. Combination Code A combination code is a single code']),
    'M48.02 beside M47.12 (2)': (f.ORTHOPEDICS, [('M47.12', 'Spondylosis'), ('M48.02', 'Stenosis, spinal')],
                                 ['D1 M47.12, the Tabular List on its code:', 'M47.1 Other spondylosis with myelopathy',
                                  '    cervical region M48.02']),
    'L84 with hammertoes': (f.ORTHOPEDICS, [('M20.41', 'Deformity, toe, hammer toe'), ('L84', 'Corn')],
                            ['D2 L84, the Alphabetic Index entry the first coder named ("Corn"):',
                             'Corn (infected) L84', 'section I.B.4-6: 4. Signs and symptoms']),
    'K64.4 integral': (f.GI, [('K64.1', 'Hemorrhoids, second degree'), ('K64.4', 'Tag, hemorrhoidal')],
                       ['  hemorrhoidal K64.4', 'D2 K64.4, the Tabular List on its code:',
                        'section I.B.4-6: 4. Signs and symptoms']),
    'Z12.11 on a surveillance exam': (f.GI, [('Z12.11', 'Screening, neoplasm, colon'),
                                             ('Z86.010', 'History, personal, polyps, colon')],
                                      ['    colon Z12.11', 'section I.C.21.c.5: 5) Screening',
                                       'section I.C.21.c.8: 8) Follow-up']),
    'R97.8 from a history mention': (f.GI, [('C18.7', 'Neoplasm, colon, sigmoid'),
                                            ('R97.8', 'Elevated, elevation, tumor marker')],
                                     ['D2 R97.8, the Tabular List on its code:', 'R97 Abnormal tumor markers',
                                      'section I.C.21.c.4: 4) History (of)']),
    'Z98.62 not affecting the visit': (f.NEUROSURGERY, [('M54.16', 'Radiculopathy, lumbar region'),
                                                        ('Z98.62', 'Status, angioplasty, peripheral')],
                                       ['  angioplasty (peripheral) Z98.62', 'section I.C.21.c.3: 3) Status',
                                        'section IV: Section IV. Diagnostic Coding and Reporting Guidelines']),
    'an incidental M65.971': (f.ORTHOPEDICS, [('S82.61XA', 'Fracture, traumatic, fibula, lateral malleolus'),
                                              ('M65.971', 'Synovitis, ankle')],
                              ['D2 M65.971, the Tabular List on its code:', '  ankle and foot M65.97-',
                               'section IV: Section IV.']),
    'W19 for a snowboard fall': (f.ORTHOPEDICS, [('S42.255A', 'Fracture, traumatic, humerus, greater tuberosity'),
                                                 ('W19.XXXA', 'Fall, falling')],
                                 ['D2 W19.XXXA, the External Cause Index entry the first coder named ("Fall, falling"):',
                                  'Fall, falling (accidental) W19', 'W19 Unspecified fall',
                                  'section I.C.20: 20. Chapter 20: External Causes of Morbidity']),
    'Z51.0 out of sequence': (f.NEUROSURGERY, [('Z51.0', 'Encounter, radiation therapy'),
                                               ('C79.31', 'Neoplasm, brain, malignant secondary')],
                              ['  radiation therapy (antineoplastic) Z51.0', 'Z51 Encounter for other aftercare',
                               'section IV: Section IV.']),
    'atypical meningioma coded D32.0': (f.NEUROSURGERY, [('D32.0', 'Meningioma')],
                                        ['  atypical - see Neoplasm, meninges, uncertain behavior',
                                         'seeAlso: Neoplasm Table', 'Uncertain Behavior D42.0']),
}
# beyond the eleven: (category, the reader's diagnoses, what must be given)
BEYOND = {
    'a combination code with its component': (f.NEUROSURGERY, [('M47.22', 'Spondylosis, with, radiculopathy'),
                                                               ('M54.12', 'Radiculopathy, cervical region')],
                                              ['radiculopathy with spondylosis (M47.2-)', 'section I.A.12']),
    'a symptom with its diagnosis': (f.GI, [('K35.80', 'Appendicitis, acute'), ('R10.31', 'Pain, abdominal')],
                                     ['D2 R10.31, the Tabular List on its code:', 'R10 Abdominal and pelvic pain',
                                      'section I.B.4-6: 4. Signs and symptoms']),
    'a history that affects care (it must stay)': (f.GI, [('Z09', 'Follow-up'),
                                                          ('Z86.010', 'History, personal, polyps, colon')],
                                                   ['Code first: any follow-up examination after treatment (Z09)',
                                                    'section I.C.21.c.4: 4) History (of)',
                                                    'section I.C.21.c.8: 8) Follow-up']),
    'a correct external cause (it must stay, D561)': (f.ORTHOPEDICS, [('S42.255A', 'Fracture, traumatic, humerus'),
                                                                      ('V00.321A', 'Fall, falling'),
                                                                      ('Y93.23', 'Activity, skiing')],
                                                      ['D2 V00.321A, the Tabular List on its code:',
                                                       'V00 Pedestrian conveyance accident',
                                                       'D3 Y93.23, the External Cause Index entry',
                                                       'section I.C.20: 20. Chapter 20']),
}


class OfficialRoundCase(dxjob.DiagnosisJobCase):
    """dxjob's job path (the lists stood in for) with a release in force for DAY and the fixture archive installed in
    the files volume's reference/ folder, pinned as the release's."""

    def setUp(self):
        super().setUp()
        self.module = official()  # None on a tree without it (3d74dea8): the cases then fail on what the checker is sent
        state = tempfile.TemporaryDirectory()
        self.addCleanup(state.cleanup)
        data = fixture_zip()
        self.pin = {'name': 'fixture.zip', 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
                    'year': '2026', 'url': 'https://www.cms.gov/files/zip/april-1-2026-code-tables-tabular-index.zip'}
        (Path(state.name) / 'reference').mkdir()
        (Path(state.name) / 'reference' / f"{self.pin['sha256']}.zip").write_bytes(data)
        self.enterContext(override_settings(STATE_DIR=Path(state.name)))
        if self.module is not None:
            self.enterContext(mock.patch.dict(self.module.TABLES, {'FY2026-April': self.pin}, clear=True))
            self.module.tables.cache_clear()
            self.addCleanup(self.module.tables.cache_clear)
        models.DiagnosisRelease.objects.create(**RELEASE)
        self.check = self.patch('_icd10_check', listed_in('FY2026-April'))

    def run_case(self, slug, diagnoses, mode='checker', day=DAY):
        ws = f.workspace(f'Practice {slug} {models.Workspace.objects.count()}', slug=slug)
        self.user = f.member(ws)
        enc = f.encounter(ws, self.user, service_date=day, insurance='commercial')
        reader = f.reader_result([f.pointed(f.code('99213'), 'D1')], diagnoses=[dx(code, entry) for code, entry in diagnoses])
        checker = f.checker_result([r.review('L1', '99213')],
                                   diagnosis_reviews=[f.dx_review(f'D{n}', code) for n, (code, _) in
                                                      enumerate(diagnoses, start=1)])
        with override_settings(ICD10=mode, AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',)):
            round_, fake = self.code(enc, f.upload(enc, self.user), reader, checker)
        return round_, fake

    def checker_text(self, fake):
        texts = self.texts(fake)
        self.assertEqual([role for role, _, _ in texts], ['reader', 'checker'])
        return texts[1][2]

    def assert_given(self, round_, fake, diagnoses, musts):
        text = self.checker_text(fake)
        self.assertIn('Official ICD-10-CM text for the date of service 2026-09-22', text)
        for section in SECTIONS:
            self.assertIn(f'ICD-10-CM Official Guidelines for Coding and Reporting FY2026, section {section}: ', text)
        for number, (code, entry) in enumerate(diagnoses, start=1):
            self.assertIn(f'D{number} {code}, the Tabular List on its code:', text)
            self.assertTrue(f'D{number} {code}, the ' in text and f'("{entry}")' in text or
                            f'the first coder named no Index entry the Index holds ("{entry}")' in text, (code, entry))
        for words in musts:
            self.assertIn(words, text)
        # the coder unchanged otherwise (D358, D568): the round holds every diagnosis the replayed reads wrote
        self.assertEqual([row['code'] for row in round_.diagnoses if row['line'].startswith('D')],
                         [code for code, _ in diagnoses])
        self.assertEqual(round_.state, models.CodingRound.DONE)


class ElevenCasesTests(OfficialRoundCase):
    def test_each_of_the_eleven_cases_s_checker_is_given_the_official_text_it_turns_on(self):
        for case, (slug, diagnoses, musts) in CASES.items():
            with self.subTest(case=case):
                round_, fake = self.run_case(slug, diagnoses)
                self.assert_given(round_, fake, diagnoses, musts)


class BeyondTheElevenTests(OfficialRoundCase):
    def test_every_member_of_the_class_is_given_the_same_retrieval_and_kept_lines_stay(self):
        for case, (slug, diagnoses, musts) in BEYOND.items():
            with self.subTest(case=case):
                round_, fake = self.run_case(slug, diagnoses)
                self.assert_given(round_, fake, diagnoses, musts)
                # the lines that must stay are ready, as the replayed reads wrote them
                self.assertEqual({row['code']: row['status'] for row in round_.diagnoses}.get(diagnoses[-1][0]),
                                 'ready')

    def test_the_reader_is_asked_for_the_index_entry_and_the_checker_s_texts_are_unchanged(self):
        self.assertIn('"index_entry": "the Alphabetic Index entry you coded it from', prompts.READER_SYSTEM_DX)
        self.assertNotIn('index_entry', prompts.READER_SYSTEM + prompts.CHECKER_SYSTEM + prompts.CHECKER_SYSTEM_DX)


class WhenNothingIsGivenTests(OfficialRoundCase):
    """The block's bounds: 'checker' alone (D-F-4), a release in force alone, the archive's pins alone."""

    def test_a_round_coded_with_icd10_on_is_given_none_of_it(self):
        _, fake = self.run_case(f.GI, [('K64.4', 'Tag, hemorrhoidal')], mode='on')
        self.assertNotIn('Official ICD-10-CM text', self.checker_text(fake))

    def test_a_first_lookup_that_found_no_release_in_force_gives_none_of_it(self):
        self.patch('_icd10_check', listed_in(None))  # the lists answered, and named no release in force
        _, fake = self.run_case(f.GI, [('K64.4', 'Tag, hemorrhoidal')], day='2027-12-01')
        self.assertNotIn('Official ICD-10-CM text', self.checker_text(fake))

    def test_no_archive_installed_or_one_not_pinned_gives_the_guidelines_alone(self):
        self.assertIsNotNone(self.module, 'the tree has no studio.reference.icd10cm_official')
        for pin in ({**self.pin, 'sha256': 'f' * 64}, {**self.pin, 'size': self.pin['size'] + 1}):
            self.module.TABLES['FY2026-April'] = pin
            self.module.tables.cache_clear()
            with self.subTest(pin=pin['sha256'][:8], size=pin['size']):
                _, fake = self.run_case(f.GI, [('K64.4', 'Tag, hemorrhoidal')])
                text = self.checker_text(fake)
                self.assertIn('section I.B.9: 9. Combination Code', text)
                self.assertNotIn('the Tabular List on its code', text)
                self.assertNotIn('Index entry the first coder named', text)


class GuidelinesFilesTests(SimpleTestCase):
    def test_each_fiscal_year_s_file_names_cms_s_pdf_and_holds_every_section_from_its_heading(self):
        module = official()
        self.assertIsNotNone(module)
        for fy in ('FY2026', 'FY2027'):
            book = module.guidelines(fy)
            with self.subTest(fy=fy):
                self.assertEqual(book['fiscal_year'], fy)
                self.assertTrue(book['source']['url'].startswith('https://www.cms.gov/files/document/fy-'))
                self.assertRegex(book['source']['sha256'], '^[0-9a-f]{64}$')
                self.assertEqual([section['id'] for section in book['sections']], list(SECTIONS))
                for section in book['sections']:
                    self.assertGreater(len(section['text']), 400, section['id'])
                    self.assertNotIn('.....', section['text'])  # never the table of contents' line

    def test_only_studio_jobs_imports_the_module(self):
        root = Path(settings.BASE_DIR)
        importing = re.compile(r'import[^\n]*\bicd10cm_official\b')
        found = sorted(str(path.relative_to(root)) for path in (root / 'studio').rglob('*.py')
                       if importing.search(path.read_text(encoding='utf-8')) and path.name != 'icd10cm_official.py')
        self.assertEqual(found, ['studio/jobs.py'])


SYNTHETIC_INDEX = b"""<ICD10CM.index><letter><title>F</title>
<mainTerm><title>Fracture, burst</title><term level="1"><title>vertebra</title><code>S00.0</code></term></mainTerm>
<mainTerm><title>Fracture, pathological</title><term level="1"><title>femur</title><code>S00.1</code></term></mainTerm>
<mainTerm><title>Fracture, traumatic</title><term level="1"><title>femur</title><code>S00.2</code></term></mainTerm>
</letter></ICD10CM.index>"""
EMPTY_INDEX = b'<ICD10CM.index></ICD10CM.index>'
SYNTHETIC_TABULAR = b"""<ICD10CM.tabular><chapter><name>9</name><desc>A chapter</desc>
<notes><note>A chapter note that is long enough to matter.</note></notes>
<section id="S00-S01"><desc>A block</desc><diag><name>S00</name><desc>A category</desc>
<excludes1><note>a synthetic exclusion (T00)</note></excludes1>
<diag><name>S00.0</name><desc>First</desc></diag><diag><name>S00.1</name><desc>Second</desc></diag></diag></section>
</chapter></ICD10CM.tabular>"""


class RefutationRepairTests(SimpleTestCase):
    """The build's own refutation (BUILD.md): a first word several main terms share is never resolved by the file's
    order; a level given for an earlier diagnosis is named, not repeated; the whole block is bounded."""

    def found(self):
        module = official()
        self.assertIsNotNone(module)
        return module, module.parse_tables({'tabular': SYNTHETIC_TABULAR, 'index': SYNTHETIC_INDEX,
                                            'eindex': EMPTY_INDEX, 'neoplasm': EMPTY_INDEX})

    def test_a_shared_first_word_is_chosen_by_the_named_path_or_named_never_guessed(self):
        module, found = self.found()
        # the full title named: that main term
        self.assertEqual(module.index_entry(found, 'Fracture, traumatic, femur', 'S00.2')[1][0], 'Fracture, traumatic')
        # the next part held by one candidate alone: that one
        self.assertEqual(module.index_entry(found, 'Fracture, vertebra', 'S00.0')[1][0], 'Fracture, burst')
        # held by two: neither chosen - both named, no entry given
        lines = module.index_entry(found, 'Fracture, femur', 'S00.2')[1]
        self.assertEqual(lines, [module.SEVERAL.format(
            titles='Fracture, burst; Fracture, pathological; Fracture, traumatic')])

    def test_a_level_given_above_is_named_and_the_block_is_bounded(self):
        module, found = self.found()
        given = set()
        first = module.tabular_notes(found, 'S00.0', given)
        second = module.tabular_notes(found, 'S00.1', given)
        self.assertIn('  Excludes1: a synthetic exclusion (T00)', first)
        self.assertIn('Chapter 9 A chapter: as given above', second)
        self.assertIn('S00 A category: as given above', second)
        self.assertNotIn('  Excludes1: a synthetic exclusion (T00)', second)
        with mock.patch.object(module, 'tables', return_value=found), mock.patch.object(module, 'MAX_BLOCK_CHARS', 200):
            block = module.checker_block([('D1', 'S00.0', None), ('D2', 'S00.1', None)], 'FY2026-April', date(2026, 9, 22))
        self.assertIn('D1 S00.0: not given - the block has reached its bound of 200 characters.', block)
        self.assertIn('D2 S00.1: not given - the block has reached its bound of 200 characters.', block)
