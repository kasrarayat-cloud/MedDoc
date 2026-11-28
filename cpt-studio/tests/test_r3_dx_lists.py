"""Release 3, R3-8 on lane R's real lists (lane C; D-F-4, D-F-42, D-X-53, D-X-74 (b), decisions-2 C-Q8): the job path of
tests/test_r3_dx_job.py with studio.reference.icd10cm itself - no seam replaced - over a synthetic release written into
lane R's tables (R3-2's fields: DiagnosisRelease, DiagnosisCode). Each assertion is held to lane R's own functions and
names as lane R built them (check_codes -> {code as given: fact}, checker_facts([(label, fact)]), FACTS_HEADING: laneR
NEEDS.md section 3), never to their words, so a wording fix in lane R moves the request pins
(tests/test_request_identity.py) and not these.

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
DAY = date(2026, 10, 5)  # the date of service of RealListsCase.code's documents
# a synthetic FY2027 window and its codes: (code, valid for submission); K21.0 a category, the others valid
SYNTHETIC_CODES = (('Z12.11', True), ('K63.5', True), ('K21.0', False), ('K21.00', True), ('K57.30', True))


def install_synthetic_release():
    """One synthetic release in lane R's tables (R3-2's fields), as the importer would leave it - no archive read. Every
    field the facts can carry is fixed, never now (loaded_at, which the database sets, is read by nothing the checker
    is told), so anything rendered from it - the checker's facts, pinned by tests/test_request_identity - is the same
    on every run."""
    retrieved = datetime(2026, 11, 1, 12, 0, tzinfo=dt_timezone.utc)
    release = models.DiagnosisRelease.objects.create(
        version='FY2027', fiscal_year=2027, effective_start=date(2026, 10, 1), fiscal_year_end=date(2027, 9, 30),
        archive_url='https://ftp.cdc.gov/pub/synthetic-lane-c.zip', archive_name='synthetic-lane-c.zip',
        archive_size=1, archive_sha256='0' * 64, codes_member='codes.txt', codes_sha256='1' * 64,
        order_member='order.txt', order_sha256='2' * 64, valid_count=4, header_count=1, retrieved_at=retrieved,
        source_note='Synthetic, for lane C tests.')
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

    @staticmethod
    def texts(fake):
        """(role, system, the user text) of each request sent."""
        return [(role, request.params['system'], request.params['messages'][0]['content'][1]['text'])
                for role, request in fake.calls]


class RealListsTests(RealListsCase):
    def test_the_checker_is_given_lane_r_s_facts_and_the_round_keeps_lane_r_s_references(self):
        install_synthetic_release()
        with CHECKER:
            round_, fake = self.code()
        checked = self.icd10cm.check_codes(['Z12.11', 'K63.5'], DAY)
        self.assertEqual([row['reference'] for row in round_.diagnoses[:2]], [checked['Z12.11'], checked['K63.5']])
        facts = self.icd10cm.checker_facts([(row['line'], row['reference']) for row in round_.diagnoses[:2]])
        self.assertTrue(facts)
        (_, _, reader_text), (_, _, checker_text) = self.texts(fake)
        self.assertEqual(checker_text.count(facts), 1)
        self.assertNotIn(facts, reader_text)  # never the reader's
        self.assertIs(round_.diagnosis_reference['lookups'][0]['installed'], True)

    def test_with_icd10_on_the_references_are_kept_and_no_fact_is_sent(self):
        install_synthetic_release()
        with ON:
            round_, fake = self.code()
        facts = self.icd10cm.checker_facts([(row['line'], row['reference']) for row in round_.diagnoses[:2]])
        self.assertNotIn(facts, self.texts(fake)[1][2])
        self.assertEqual(round_.diagnoses[2]['reference'], self.icd10cm.check_codes(['K57.30'], DAY)['K57.30'])

    def test_a_round_coded_before_any_release_is_installed_keeps_what_the_lists_said(self):
        with ON:
            round_, _fake = self.code()
        expected = self.icd10cm.check_codes(['Z12.11', 'K63.5'], DAY)
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual([row['reference'] for row in round_.diagnoses[:2]], [expected['Z12.11'], expected['K63.5']])
        self.assertEqual({row['reference']['state'] for row in round_.diagnoses}, {'not_installed'})

    def test_with_no_release_installed_a_checker_round_is_sent_what_an_on_round_is_sent(self):
        # decisions-2 C-Q8 on the real lists: no facts at all, not lane R's sentence for not_installed - the requests of
        # ICD10=on, byte for byte; the round keeps what the lists said, and that they held no release
        with CHECKER:
            round_, fake = self.code()
        with ON:
            _round_on, fake_on = self.code()
        self.assertEqual(self.texts(fake), self.texts(fake_on))
        self.assertNotIn(self.icd10cm.FACTS_HEADING, self.texts(fake)[1][2])
        self.assertIs(round_.diagnosis_reference['lookups'][0]['installed'], False)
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

    def test_a_code_line_whose_code_is_an_installed_icd10cm_code_is_listed_with_its_state(self):
        # D-X-74 (b): Z1211 reads as Z12.11, a code of the installed release - listed for the page's sentence, its row
        # unchanged; G0105 reads as G01.05, in no installed release - not listed
        install_synthetic_release()
        reader = f.reader_result([f.code('45385'), f.code('Z1211'), f.code('G0105')], diagnoses=[f.diagnosis('K63.5')])
        checker = f.checker_result([r.review('L1', '45385'), r.review('L2', 'Z1211'), r.review('L3', 'G0105')],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5')])
        with ON:
            round_, _fake = self.code(reader, checker)
        state = self.icd10cm.check_codes(['Z12.11'], DAY)['Z12.11']['state']
        self.assertEqual(round_.diagnosis_reference['cpt_lines'], {'L2': {'code': 'Z1211', 'dotted': 'Z12.11',
                                                                          'state': state}})
        self.assertEqual([(row['line'], row['code'], row['status']) for row in round_.codes],
                         [('L1', '45385', 'ready'), ('L2', 'Z1211', 'ready'), ('L3', 'G0105', 'ready')])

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
        self.assertEqual(round_.codes[0]['second_check']['diagnosis_pointers'], ['E1'])  # beside the reader's ['D1']
