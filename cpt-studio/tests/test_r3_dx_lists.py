"""Release 3, R3-8 on lane R's real lists (lane C; D-F-4, D-F-42, D-X-53): the job path of tests/test_r3_dx_job.py with
studio.reference.icd10cm itself - no seam replaced - over a synthetic release written into lane R's tables (R3-2's
fields: DiagnosisRelease, DiagnosisCode). Each assertion is held to lane R's own functions, never to their words, so a
wording fix in lane R moves the request pins (tests/test_request_identity.py) and not these.

Needs lane R's head on this branch (studio/reference/icd10cm.py, migration 0022): until the lead merges it these tests
error - they are never skipped (lane C's AFTER-HOLD.md orders them after that merge). Synthetic data only; the codes are
test values, never coding advice; no archive is read."""
import importlib
import tempfile
from datetime import date, datetime
from datetime import timezone as dt_timezone
from pathlib import Path
from unittest import mock

from django.test import TestCase, override_settings

from studio import jobs, models
from studio.fable import client as fable_client
from studio.fable import result as fable_result
from tests.support import coding as f
from tests.support import rounds as r

Round = models.CodingRound
CHECKER = override_settings(ICD10='checker', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))
ON = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))
# a synthetic FY2027 window and its codes: (code, valid for submission); K21.0 a category, the others valid
SYNTHETIC_CODES = (('Z12.11', True), ('K63.5', True), ('K21.0', False), ('K21.00', True), ('K57.30', True))


def install_synthetic_release():
    """One synthetic release in lane R's tables (R3-2's fields), as the importer would leave it - no archive read. Its
    times are fixed, never now, so anything rendered from it - the checker's facts, pinned by tests/test_request_identity
    - is the same on every run."""
    now = datetime(2026, 11, 1, 12, 0, tzinfo=dt_timezone.utc)
    release = models.DiagnosisRelease.objects.create(
        version='FY2027', fiscal_year=2027, effective_start=date(2026, 10, 1), fiscal_year_end=date(2027, 9, 30),
        archive_url='https://ftp.cdc.gov/pub/synthetic-lane-c.zip', archive_name='synthetic-lane-c.zip',
        archive_size=1, archive_sha256='0' * 64, codes_member='codes.txt', codes_sha256='1' * 64,
        order_member='order.txt', order_sha256='2' * 64, valid_count=4, header_count=1, retrieved_at=now,
        loaded_at=now, source_note='Synthetic, for lane C tests.')
    models.DiagnosisCode.objects.bulk_create([
        models.DiagnosisCode(release=release, code=code, valid=valid, order_number=number,
                             short_title=f'Synthetic {code}', title=f'Synthetic title of {code}')
        for number, (code, valid) in enumerate(SYNTHETIC_CODES, start=1)])
    return release


class RealListsCase(TestCase):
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

    def setUp(self):
        self.icd10cm = importlib.import_module('studio.reference.icd10cm')  # lane R's: an ImportError here is the merge
        self.ws = f.workspace('GI practice', slug=f.GI)
        self.user = f.member(self.ws)

    def code(self, reader=r.READER_DX, checker=r.CHECKER_DX, service_date='2026-10-05'):
        enc = f.encounter(self.ws, self.user, service_date=service_date, insurance='medicare')
        rev = f.upload(enc, self.user)
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(reader)),
                           checker=f.succeeded(r.dx_checker_message(checker)))
        round_ = jobs.start_round(enc, rev, Round.UPLOAD, self.user)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        return round_, fake


class RealListsTests(RealListsCase):
    def test_the_checker_is_given_lane_r_s_facts_and_the_round_keeps_lane_r_s_references(self):
        install_synthetic_release()
        with CHECKER:
            round_, fake = self.code()
        checked = self.icd10cm.check_codes(['Z12.11', 'K63.5'], date(2026, 10, 5))
        self.assertEqual([row['reference'] for row in round_.diagnoses[:2]],
                         [checked['codes']['Z12.11'], checked['codes']['K63.5']])
        facts = self.icd10cm.checker_facts([(row['line'], row['code'], row['reference']) for row in round_.diagnoses[:2]])
        self.assertTrue(facts)
        checker_text = fake.calls[1][1].params['messages'][0]['content'][1]['text']
        self.assertEqual(checker_text.count(facts), 1)
        self.assertNotIn(facts, fake.calls[0][1].params['messages'][0]['content'][1]['text'])  # never the reader's

    def test_with_icd10_on_the_references_are_kept_and_no_fact_is_sent(self):
        install_synthetic_release()
        with ON:
            round_, fake = self.code()
        facts = self.icd10cm.checker_facts([(row['line'], row['code'], row['reference']) for row in round_.diagnoses[:2]])
        self.assertNotIn(facts, fake.calls[1][1].params['messages'][0]['content'][1]['text'])
        self.assertEqual(round_.diagnoses[2]['reference'],
                         self.icd10cm.check_codes(['K57.30'], date(2026, 10, 5))['codes']['K57.30'])

    def test_a_round_coded_before_any_release_is_installed_keeps_what_the_lists_said(self):
        with ON:
            round_, _fake = self.code()
        expected = self.icd10cm.check_codes(['Z12.11', 'K63.5'], date(2026, 10, 5))
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual([row['reference'] for row in round_.diagnoses[:2]],
                         [expected['codes']['Z12.11'], expected['codes']['K63.5']])
        self.assertEqual({row['reference']['state'] for row in round_.diagnoses}, {'not_installed'})

    def test_a_code_of_no_icd10cm_shape_is_kept_as_written_and_flagged_by_the_lists(self):
        install_synthetic_release()
        reader = f.reader_result([f.code('45385')], diagnoses=[f.diagnosis('k63.5'), f.diagnosis('K635')])
        checker = f.checker_result([r.review('L1', '45385')],
                                   diagnosis_reviews=[f.dx_review('D1', 'k63.5'), f.dx_review('D2', 'K635')])
        with ON:
            round_, _fake = self.code(reader, checker)
        self.assertEqual([(row['code'], row['reference']['state']) for row in round_.diagnoses],
                         [('k63.5', 'not_a_shape'), ('K63.5', 'valid')])  # kept as written; the dotless one read dotted

    def test_the_header_and_its_child_keep_their_codes_and_statuses(self):
        install_synthetic_release()
        reader = f.reader_result([f.pointed(f.code('43239'), 'D1')], diagnoses=[f.diagnosis('K21.0')])
        checker = f.checker_result([{**r.review('L1', '43239'), 'correct_diagnosis_pointers': ['E1']}],
                                   diagnosis_reviews=[f.dx_review('D1', 'K21.0', 'disagree', correct_code='K21.00')],
                                   missed_diagnoses=[f.diagnosis('K21.00')])
        with CHECKER:
            round_, _fake = self.code(reader, checker)
        combined = fable_result.combine(reader, checker, diagnoses=True)
        self.assertEqual([{key: value for key, value in row.items() if key != 'reference'} for row in round_.diagnoses],
                         combined['diagnoses'])  # the lists' facts changed no code and no status (D358, D-F-4)
        self.assertEqual([row['reference']['state'] for row in round_.diagnoses], ['header', 'valid'])
