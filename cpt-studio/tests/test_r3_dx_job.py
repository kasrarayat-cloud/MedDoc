"""Release 3, R3-8 (lane C; D430, D-X-53, D-X-54): the worker with ICD-10 - the round's own mode, the DX texts, the two
lookups of the official lists in savepoints of their own, the facts only for a round coded with ICD10=checker (D-F-4),
the diagnoses stored beside the codes - through the shipped job path with the fake coder.

The two calls into lane R's studio.reference.icd10cm are the seams studio.jobs names for them (_icd10_check, the
lists' answer; _icd10_facts, the checker's facts' text), replaced here by a synthetic answer in the contract's shape
(NEEDS.md), so these tests need lane F's settings and features but not lane R's lists; tests/test_r3_dx_lists.py runs
the same path on lane R's real module. The savepoint, the not_checked rule and everything else here are the shipped
code. Synthetic documents only; nothing reaches the network."""
import tempfile
from datetime import date
from pathlib import Path
from unittest import mock

from django.db import DatabaseError, connection
from django.test import TestCase, override_settings

from studio import jobs, models
from studio.fable import client as fable_client
from studio.fable import prompts
from studio.fable import result as fable_result
from tests.support import coding as f
from tests.support import release2
from tests.support import rounds as r

Round, Run = models.CodingRound, models.ProviderRun
ON = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))
CHECKER = override_settings(ICD10='checker', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))
OFF = override_settings(ICD10='off', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))
FACTS = 'SYNTHETIC OFFICIAL FACTS FOR THIS TEST'


def lists_answer(codes, service_date):
    """check_codes' answer in the shape lane C relies on (NEEDS.md): one reference per code as given, and the lookup's
    own facts. Synthetic: every code 'valid' in a synthetic release."""
    return {'codes': {code: {'state': 'valid', 'title': f'Synthetic title of {code}', 'known': True} for code in codes},
            'releases': ['FY2027'], 'service_date_used': service_date.isoformat() if service_date else None,
            'state': 'checked'}


def facts_text(items):
    return FACTS + '\n' + '\n'.join(f'{line} {code} {reference.get("state")}' for line, code, reference in items)


class DiagnosisJobCase(TestCase):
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
        self.ws = f.workspace('GI practice', slug=f.GI)
        self.user = f.member(self.ws)
        self.check = self.patch('_icd10_check', lists_answer)
        self.facts = self.patch('_icd10_facts', facts_text)

    def patch(self, name, effect):
        patcher = mock.patch.object(jobs, name, side_effect=effect)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def document(self, ws=None, service_date='2026-10-05'):
        enc = f.encounter(ws or self.ws, self.user, service_date=service_date, insurance='medicare')
        return enc, f.upload(enc, self.user)

    def code(self, enc, rev, reader=r.READER_DX, checker=r.CHECKER_DX, *, reader_msg=None, checker_msg=None):
        """Start round 1 of ``enc`` and run it with a fake coder answering ``reader`` and ``checker``: (the round, the
        fake)."""
        fake = f.FakeCoder(reader=f.succeeded(reader_msg or r.dx_reader_message(reader)),
                           checker=f.succeeded(checker_msg or r.dx_checker_message(checker)))
        round_ = jobs.start_round(enc, rev, Round.UPLOAD, self.user)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        return round_, fake

    def texts(self, fake):
        """(role, system, the user text) of each request sent."""
        return [(role, request.params['system'], request.params['messages'][0]['content'][1]['text'])
                for role, request in fake.calls]

    def round_done(self, enc):
        return models.AuditEvent.objects.filter(encounter=enc, event='coding.round_done').get()


class IcdOffTests(DiagnosisJobCase):
    def test_icd10_off_stores_nothing_new_and_sends_release_2_s_texts(self):
        for override, ws in ((OFF, self.ws), (ON, f.workspace('No specialty')),
                             (CHECKER, f.workspace('Neurosurgery practice', slug=f.NEUROSURGERY)),
                             (CHECKER, f.workspace('Orthopedic practice', slug=f.ORTHOPEDICS))):
            with self.subTest(icd10=override.options['ICD10'], slug=ws.category.slug), override:
                enc, rev = self.document(ws)
                round_, fake = self.code(enc, rev, reader=r.READER, checker=r.CHECKER,
                                         reader_msg=r.reader_message(r.READER),
                                         checker_msg=r.checker_message(r.CHECKER))
                self.assertEqual(round_.state, Round.DONE)
                self.assertNotIn('icd10', round_.context)
                self.assertEqual(set(round_.context), {'service_date', 'insurance', 'answers'})  # release 2's, exactly
                self.assertEqual([system for _, system, _ in self.texts(fake)],
                                 [prompts.READER_SYSTEM, prompts.CHECKER_SYSTEM])
                self.assertIsNone(round_.diagnoses)
                self.assertIsNone(round_.diagnosis_reference)
                done = self.round_done(enc)
                self.assertNotIn('diagnoses', done.data)
        self.check.assert_not_called()  # no lookup for a round coded with ICD-10 off
        self.facts.assert_not_called()

    def test_icd10_off_reads_an_unasked_diagnosis_answer_as_release_2_reads_it(self):
        # a reader that writes diagnoses, pointers and DX sections though it was never asked: release 2's reading,
        # exactly - no diagnosis stored, no pointer on a code line, the DX section's quote where release 2 files it
        with OFF:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev)
        old = release2.module('result')
        reader_msg, checker_msg = r.dx_reader_message(r.READER_DX), r.dx_checker_message(r.CHECKER_DX)
        reader, checker = old.read_reader(reader_msg), old.read_checker(checker_msg)
        self.assertIsNone(round_.diagnoses)
        self.assertEqual(round_.codes, old.combine(reader, checker)['codes'])
        self.assertFalse(any('diagnosis_pointers' in row for row in round_.codes))
        self.assertEqual(round_.citations, old.citations(reader_msg, checker_msg))
        self.check.assert_not_called()


class IcdOnTests(DiagnosisJobCase):
    def test_a_round_coded_with_icd10_on_sends_the_dx_texts_and_stores_its_diagnoses(self):
        with ON:
            enc, rev = self.document()
            round_, fake = self.code(enc, rev)
        self.assertEqual(round_.context['icd10'], 'on')
        (_, reader_system, reader_text), (_, checker_system, checker_text) = self.texts(fake)
        self.assertEqual((reader_system, checker_system), (prompts.READER_SYSTEM_DX, prompts.CHECKER_SYSTEM_DX))
        self.assertEqual(reader_text, prompts.reader_instruction(round_.context))  # the reader's user text: release 2's
        self.assertEqual(checker_text, prompts.checker_instruction_dx(
            round_.context, fable_result.listing(r.READER_DX, diagnoses=True)))  # no facts with 'on' (C-9)
        self.assertNotIn(FACTS, checker_text)
        self.facts.assert_not_called()
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual([(row['line'], row['code'], row['status'], row['reference']['state'])
                          for row in round_.diagnoses],
                         [('D1', 'Z12.11', 'ready', 'valid'), ('D2', 'K63.5', 'needs_review', 'valid'),
                          ('E1', 'K57.30', 'needs_review', 'valid')])
        lookups = round_.diagnosis_reference['lookups']
        self.assertEqual([lookup['lines'] for lookup in lookups], [{'D1': 'Z12.11', 'D2': 'K63.5'}, {'E1': 'K57.30'}])
        self.assertEqual(round_.diagnosis_reference['service_date_used'], '2026-10-05')
        self.assertEqual(round_.diagnosis_reference['cpt_lines'], {})
        # the DX sections' quotes are filed under their D and E lines (C-25), never under a code line
        self.assertEqual([(item['text'], item['source']) for item in round_.citations['D2']],
                         [(f.DX_QUOTE, 'reader'), (f.DX_QUOTE, 'checker')])
        self.assertEqual([item['text'] for item in round_.citations['E1']], [f.DX_QUOTE])
        self.assertNotIn(f.DX_QUOTE, [item['text'] for item in round_.citations['L1'] + round_.citations['L2']])
        self.assertEqual([call.args for call in self.check.call_args_list],
                         [(['Z12.11', 'K63.5'], date(2026, 10, 5)), (['K57.30'], date(2026, 10, 5))])
        done = self.round_done(enc)
        self.assertEqual((done.data['codes'], done.data['diagnoses']), (2, 3))
        self.assertTrue(all(run.adapter_version == 'cptstudio-fable-coder@2' for run in Run.objects.filter(encounter=enc)))

    def test_the_lists_never_change_a_code_or_a_status(self):
        # the round stores exactly what the combination read (D358, F6): the references sit beside the rows
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev)
        combined = fable_result.combine(r.READER_DX, r.CHECKER_DX, diagnoses=True)
        self.assertEqual(round_.codes, combined['codes'])
        self.assertEqual(round_.questions, combined['questions'])
        self.assertEqual(round_.problems, combined['problems'])
        self.assertEqual([{key: value for key, value in row.items() if key != 'reference'} for row in round_.diagnoses],
                         combined['diagnoses'])

    def test_a_code_line_of_icd10cm_shape_is_asked_about_and_left_as_it_is(self):
        reader = f.reader_result([f.code('45380'), f.code('Z1211')], diagnoses=[f.diagnosis('K63.5')])
        checker = f.checker_result([r.review('L1', '45380'), r.review('L2', 'Z1211')],
                                   missed=[r.missed('G0121')], diagnosis_reviews=[f.dx_review('D1', 'K63.5')])
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev, reader, checker)
        self.assertEqual([(row['line'], row['code'], row['status']) for row in round_.codes],
                         [('L1', '45380', 'ready'), ('L2', 'Z1211', 'ready'), ('M1', 'G0121', 'needs_review')])
        self.assertEqual([lookup['lines'] for lookup in round_.diagnosis_reference['lookups']],
                         [{'D1': 'K63.5', 'L2': 'Z12.11'}, {'M1': 'G01.21'}])
        self.assertEqual(round_.diagnosis_reference['cpt_lines'],
                         {'L2': {'code': 'Z1211', 'dotted': 'Z12.11', 'reference': lists_answer(['Z12.11'], None)
                                 ['codes']['Z12.11']},
                          'M1': {'code': 'G0121', 'dotted': 'G01.21', 'reference': lists_answer(['G01.21'], None)
                                 ['codes']['G01.21']}})


class FactsTests(DiagnosisJobCase):
    def test_the_facts_reach_the_checker_exactly_when_the_round_is_coded_with_checker(self):
        with CHECKER:
            enc, rev = self.document()
            round_, fake = self.code(enc, rev)
        self.assertEqual(round_.context['icd10'], 'checker')
        (_, _, reader_text), (_, checker_system, checker_text) = self.texts(fake)
        self.assertEqual(checker_system, prompts.CHECKER_SYSTEM_DX)
        expected_facts = facts_text([('D1', 'Z12.11', lists_answer(['Z12.11'], None)['codes']['Z12.11']),
                                     ('D2', 'K63.5', lists_answer(['K63.5'], None)['codes']['K63.5'])])
        self.assertEqual(checker_text, prompts.checker_instruction_dx(
            round_.context, fable_result.listing(r.READER_DX, diagnoses=True), expected_facts))
        self.assertNotIn(FACTS, reader_text)  # the reader is never given the facts

    def test_no_facts_when_the_lookup_failed_or_there_is_no_diagnosis(self):
        def broken(codes, service_date):
            raise DatabaseError('synthetic: the lists cannot be read')
        self.check.side_effect = broken
        with CHECKER:
            enc, rev = self.document()
            round_, fake = self.code(enc, rev)
        self.assertNotIn(FACTS, self.texts(fake)[1][2])
        self.facts.assert_not_called()
        self.assertEqual({row['reference']['state'] for row in round_.diagnoses}, {'not_checked'})
        self.check.side_effect = lists_answer
        with CHECKER:
            enc, rev = self.document()
            reader = f.reader_result([f.code('45385')], diagnoses=[])
            round_, fake = self.code(enc, rev, reader, f.checker_result([r.review('L1', '45385')]))
        self.facts.assert_not_called()
        self.assertEqual(round_.diagnoses, [])


class LookupFailureTests(DiagnosisJobCase):
    """C-11: a lookup that fails records not_checked and the round goes on; the savepoint keeps the transaction around
    it usable (D-X-53)."""

    def test_a_real_database_error_in_a_lookup_leaves_not_checked_and_the_round_done(self):
        def failing(codes, service_date):
            with connection.cursor() as cursor:  # a statement the database refuses, inside the lookup's savepoint
                cursor.execute('SELECT * FROM lanec_r3_no_such_table')
        self.check.side_effect = failing
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev)  # the test case's own transaction is around all of it
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual({row['reference']['state'] for row in round_.diagnoses}, {'not_checked'})
        self.assertEqual([lookup['result'] for lookup in round_.diagnosis_reference['lookups']], [None, None])
        self.assertEqual(models.CodingRound.objects.filter(pk=round_.pk).count(), 1)  # the transaction is still usable

    def test_the_second_lookup_failing_leaves_the_first_s_references(self):
        calls = []

        def second_fails(codes, service_date):
            calls.append(codes)
            if len(calls) == 2:
                raise DatabaseError('synthetic: the second lookup fails')
            return lists_answer(codes, service_date)
        self.check.side_effect = second_fails
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev)
        self.assertEqual([(row['line'], row['reference']['state']) for row in round_.diagnoses],
                         [('D1', 'valid'), ('D2', 'valid'), ('E1', 'not_checked')])

    def test_an_error_that_is_no_database_error_is_a_defect_and_fails_the_round(self):
        self.check.side_effect = KeyError('synthetic: a defect in the lists module')
        with ON, self.assertLogs('studio.jobs', level='ERROR') as logged:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev)
        self.assertEqual(round_.state, Round.FAILED)  # never recorded as not_checked: only a database error is
        self.assertIn('the coding stage failed unexpectedly', logged.output[0])


class RoundModeTests(DiagnosisJobCase):
    """C-10: a round is coded by the ICD-10 mode it was made with, never the live setting (D-X-54)."""

    def crash_before_the_checker(self, enc, rev, reader_msg):
        fake = f.FakeCoder(reader=f.succeeded(reader_msg))
        round_ = jobs.start_round(enc, rev, Round.UPLOAD, self.user)
        job = jobs.claim_next()
        real_send = jobs._send

        def send(job_, round_arg, purpose, request, coder):
            if purpose == jobs.CHECKER:
                raise _Crash()
            return real_send(job_, round_arg, purpose, request, coder)
        with mock.patch.object(fable_client, 'coder', return_value=fake), mock.patch.object(jobs, '_send', side_effect=send):
            with self.assertRaises(_Crash):
                jobs.run_job(job)
        jobs.mark_stale(startup=True)
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.CANCELLED)
        return round_

    def resume(self, enc, checker_msg):
        fake = f.FakeCoder(checker=f.succeeded(checker_msg))
        jobs.resume(enc, self.user)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        return fake

    def test_a_round_made_with_icd10_on_resumes_with_the_dx_checker_after_the_flag_goes_off(self):
        with ON:
            enc, rev = self.document()
            round_ = self.crash_before_the_checker(enc, rev, r.dx_reader_message(r.READER_DX))
        first_calls = self.check.call_count
        with OFF:
            fake = self.resume(enc, r.dx_checker_message(r.CHECKER_DX))
        round_.refresh_from_db()
        self.assertEqual([(role, request.params['system']) for role, request in fake.calls],
                         [('checker', prompts.CHECKER_SYSTEM_DX)])  # the reader's paid read reused; the round's mode
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual(len(round_.diagnoses), 3)
        # the first lookup was stored and reused: one more call only, the second lookup's
        self.assertEqual(self.check.call_count, first_calls + 1)
        self.assertEqual(round_.diagnosis_reference['lookups'][0]['lines'], {'D1': 'Z12.11', 'D2': 'K63.5'})

    def test_a_round_made_with_icd10_off_resumes_with_release_2_s_checker_after_the_flag_goes_on(self):
        with OFF:
            enc, rev = self.document()
            self.crash_before_the_checker(enc, rev, r.reader_message(r.READER))
        with ON:
            fake = self.resume(enc, r.checker_message(r.CHECKER))
        round_ = models.CodingRound.objects.get(encounter=enc)
        self.assertEqual([(role, request.params['system']) for role, request in fake.calls],
                         [('checker', prompts.CHECKER_SYSTEM)])
        self.assertNotIn('icd10', round_.context)
        self.assertIsNone(round_.diagnoses)
        self.check.assert_not_called()


class ListsDateTests(DiagnosisJobCase):
    def test_the_lists_are_asked_for_the_rounds_date_of_service(self):
        with ON:
            enc, rev = self.document(service_date=None)
            self.code(enc, rev)
        self.assertEqual({call.args[1] for call in self.check.call_args_list}, {None})
        round_ = models.CodingRound.objects.get(encounter=enc)
        for context, expected in (({'service_date': '2026-09-30'}, date(2026, 9, 30)),
                                  ({'service_date': '2026-09-30', 'service_date_corrected': '2026-10-01'},
                                   date(2026, 10, 1)),
                                  ({'service_date': '2026-09-30', 'service_date_corrected': {'date': '2026-10-02'}},
                                   date(2026, 10, 2)),
                                  ({'service_date': '2026-09-30', 'service_date_corrected': 'not a date'}, None),
                                  ({'service_date': 'not a date'}, None), ({}, None)):
            with self.subTest(context=context):
                round_.context = context
                self.assertEqual(jobs._lists_date(round_), expected)


class _Crash(BaseException):
    """A worker that dies: nothing catches it."""
