"""Release 3, R3-8 (lane C; D430, D-X-53, D-X-54, D-X-81, decisions-2 C-Q8): the worker with ICD-10 - the round's own
mode, the DX texts, the two lookups of the official lists in savepoints of their own, the facts only for a round coded
with ICD10=checker whose first lookup found the lists holding a release (D-F-4, C-Q8), the diagnoses stored beside the
codes and the lookups in D-X-81's nested shape - through the shipped job path with the fake coder.

The four calls into lane R's code are the seams studio.jobs names for them (_icd10_check: check_codes' facts;
_icd10_not_checked: not_checked's facts of the codes a lookup could not read; _icd10_installed: whether the lists hold
any release; _icd10_facts: checker_facts' text), replaced here by synthetic answers in lane R's shapes as built (laneR
NEEDS.md section 3: {code as given: fact}, every key of icd10cm.FACT_KEYS - tests.support.rounds.synthetic_fact), so
these tests need lane F's settings and features but not lane R's lists; tests/test_r3_dx_lists.py runs the same path on
lane R's real module. The savepoint, the not_checked rule and everything else here are the shipped code. Synthetic
documents only; nothing reaches the network."""
import tempfile
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.db import DatabaseError, connection
from django.test import SimpleTestCase, TestCase, override_settings

from studio import customer, decisions, jobs, models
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
DAY = date(2026, 10, 5)  # the date of service of the documents below (DiagnosisJobCase.document)
# what the reader and the checker of a round of that day are told as their system with ICD-10 on
TOLD = tuple(f.year_system(text, DAY.isoformat()) for text in (prompts.READER_SYSTEM_DX, prompts.CHECKER_SYSTEM_DX))


def lists_with(states=None, default='valid'):
    """A stand-in for check_codes in lane R's shape: {each code as given: its fact}, its state ``states[code]`` or
    ``default``, on the date asked for. Synthetic: no state here is the lists' word on a real code."""
    def answer(codes, service_date):
        iso = service_date.isoformat() if service_date else None
        return {code: r.synthetic_fact(code, (states or {}).get(code, default), date=iso) for code in codes}
    return answer


lists_answer = lists_with()  # every code 'valid' in a synthetic release


def not_checked_answer(codes, service_date):
    """A stand-in for lane R's not_checked: each code's fact with state not_checked."""
    iso = service_date.isoformat() if service_date else None
    return {code: r.synthetic_fact(code, 'not_checked', date=iso) for code in codes}


def facts_text(labelled):
    """A stand-in for lane R's checker_facts: FACTS, then each line's label, the code as written and the state."""
    return FACTS + '\n' + '\n'.join(f"{line} {fact_.get('written')} {fact_.get('state')}" for line, fact_ in labelled)


def fact(code, state='valid'):
    """The fact lists_with gives ``code`` on the documents' date of service."""
    return r.synthetic_fact(code, state, date=DAY.isoformat())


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
        self.not_checked = self.patch('_icd10_not_checked', not_checked_answer)
        self.installed = self.patch('_icd10_installed', lambda: True)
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
        self.not_checked.assert_not_called()
        self.installed.assert_not_called()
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
        self.assertEqual((reader_system, checker_system), TOLD)
        self.assertEqual(reader_text, prompts.reader_instruction(round_.context))  # the reader's user text: release 2's
        self.assertEqual(checker_text, prompts.checker_instruction_dx(
            round_.context, fable_result.listing(r.READER_DX, diagnoses=True)))  # no facts with 'on' (C-9)
        self.assertNotIn(FACTS, checker_text)
        self.facts.assert_not_called()  # though the lists hold a release: the facts reach only 'checker' (D-F-4)
        self.installed.assert_called_once_with()  # recorded for every round with a diagnosis, one shape (D-X-81)
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual([(row['line'], row['code'], row['status'], row['reference']['state'])
                          for row in round_.diagnoses],
                         [('D1', 'Z12.11', 'ready', 'valid'), ('D2', 'K63.5', 'needs_review', 'valid'),
                          ('E1', 'K57.30', 'needs_review', 'valid')])
        self.assertEqual(round_.diagnoses[0]['reference'], fact('Z12.11'))  # the lists' fact, as they gave it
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
                         [(['Z12.11', 'K63.5'], DAY), (['K57.30'], DAY)])
        done = self.round_done(enc)
        self.assertEqual((done.data['codes'], done.data['diagnoses']), (2, 3))
        self.assertTrue(all(run.adapter_version == 'cptstudio-fable-coder@2' for run in Run.objects.filter(encounter=enc)))

    def test_the_lists_never_change_a_code_or_a_status_of_a_code_they_confirm(self):
        # the round stores exactly what the combination read (D358, F6): the references sit beside the rows. Release
        # 3.2 (D-R32-5) narrows this to a code the lists confirm - a ready line the list does not confirm goes to a
        # person, and a line the list rejects can take the second check's valid code (ListsHoldReadyTests,
        # CorrectionReachesTheLineTests) - so it no longer passes on lists that call every code valid: one non-valid
        # state is planted, on D2, a line the reads already send to a person and whose review names no other code
        self.check.side_effect = lists_with({'K63.5': 'not_in_release'})
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev)
        combined = fable_result.combine(r.READER_DX, r.CHECKER_DX, diagnoses=True)
        self.assertEqual(round_.codes, combined['codes'])
        self.assertEqual(round_.questions, combined['questions'])
        self.assertEqual(round_.problems, combined['problems'])
        self.assertEqual([{key: value for key, value in row.items() if key != 'reference'} for row in round_.diagnoses],
                         combined['diagnoses'])
        self.assertEqual([(row['line'], row['reference']['state']) for row in round_.diagnoses],
                         [('D1', 'valid'), ('D2', 'not_in_release'), ('E1', 'valid')])

    def test_the_round_keeps_its_lookups_in_d_x_81_s_nested_shape(self):
        # decisions-2 C-Q3, recorded as D-X-81: one entry per lookup - the lines it asked about and the lists' answer,
        # every code asked about in it; the first, the reader having listed a diagnosis, also whether the lists held a
        # release (C-Q8) - in both modes alike, and no one release or state standing for the round
        for override in (ON, CHECKER):
            with self.subTest(icd10=override.options['ICD10']), override:
                enc, rev = self.document()
                round_, _fake = self.code(enc, rev)
                reference = round_.diagnosis_reference
                self.assertEqual(set(reference), {'service_date_used', 'lookups', 'cpt_lines'})
                self.assertEqual([set(lookup) for lookup in reference['lookups']],
                                 [{'lines', 'result', 'installed'}, {'lines', 'result'}])
                self.assertIs(reference['lookups'][0]['installed'], True)
                for lookup in reference['lookups']:
                    self.assertEqual(set(lookup['result']), set(lookup['lines'].values()))
                self.assertEqual(reference['lookups'][0]['result']['Z12.11'], fact('Z12.11'))  # lane R's, verbatim

    def test_a_code_line_of_icd10cm_shape_is_asked_about_and_left_as_it_is(self):
        reader = f.reader_result([f.code('45380'), f.code('Z1211')], diagnoses=[f.diagnosis('K63.5')])
        checker = f.checker_result([r.review('L1', '45380'), r.review('L2', 'Z1211')],
                                   missed=[r.missed('G0121'), r.missed('G0105')],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5')])
        self.check.side_effect = lists_with({'G01.05': 'not_icd10cm'})
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev, reader, checker)
        self.assertEqual([(row['line'], row['code'], row['status']) for row in round_.codes],
                         [('L1', '45380', 'ready'), ('L2', 'Z1211', 'ready'), ('M1', 'G0121', 'needs_review'),
                          ('M2', 'G0105', 'needs_review')])
        self.assertEqual([lookup['lines'] for lookup in round_.diagnosis_reference['lookups']],
                         [{'D1': 'K63.5', 'L2': 'Z12.11'}, {'M1': 'G01.21', 'M2': 'G01.05'}])
        # D-X-74 (b), lane U's {code, dotted, state}: L and M lines alike; a code the lists hold in no installed
        # release (G0105, by these synthetic lists) shows no fact
        self.assertEqual(round_.diagnosis_reference['cpt_lines'],
                         {'L2': {'code': 'Z1211', 'dotted': 'Z12.11', 'state': 'valid'},
                          'M1': {'code': 'G0121', 'dotted': 'G01.21', 'state': 'valid'}})


class CptLineTests(SimpleTestCase):
    """D-X-74 (b): a code line whose code reads as an ICD-10-CM code is in diagnosis_reference['cpt_lines'] exactly when
    its fact says the code is in an installed release (valid, header, not_in_release, date_unknown) or that its lookup
    could not tell (not_checked, not_installed: checked again when read); its row is never changed. No statement: a
    round with nothing to ask a second time makes no second lookup."""

    def test_the_states_that_put_a_code_line_in_the_map(self):
        round_ = SimpleNamespace(context={'service_date': '2026-10-05'})
        row = {'line': 'L1', 'code': 'Z1211', 'status': 'ready', 'listed_by': 'reader'}
        combined = {'codes': [dict(row), {'line': 'L2', 'code': '45380', 'status': 'ready', 'listed_by': 'reader'}],
                    'diagnoses': []}
        shown = ('valid', 'header', 'not_in_release', 'date_unknown', 'not_checked', 'not_installed')
        for state in shown + ('not_icd10cm', 'no_release_for_date', 'not_a_shape'):
            with self.subTest(state=state):
                first = {'lines': {'L1': 'Z12.11'}, 'result': {'Z12.11': r.synthetic_fact('Z12.11', state)}}
                found = jobs._diagnosis_fields(round_, first, combined)['diagnosis_reference']['cpt_lines']
                self.assertEqual(found, {'L1': {'code': 'Z1211', 'dotted': 'Z12.11', 'state': state}}
                                 if state in shown else {})
        self.assertEqual(combined['codes'][0], row)


class FactsTests(DiagnosisJobCase):
    def test_the_facts_reach_the_checker_exactly_when_the_round_is_coded_with_checker(self):
        with CHECKER:
            enc, rev = self.document()
            round_, fake = self.code(enc, rev)
        self.assertEqual(round_.context['icd10'], 'checker')
        (_, _, reader_text), (_, checker_system, checker_text) = self.texts(fake)
        self.assertEqual(checker_system, TOLD[1])
        expected_facts = facts_text([('D1', fact('Z12.11')), ('D2', fact('K63.5'))])
        self.assertEqual(checker_text, prompts.checker_instruction_dx(
            round_.context, fable_result.listing(r.READER_DX, diagnoses=True), expected_facts))
        self.assertNotIn(FACTS, reader_text)  # the reader is never given the facts
        self.assertIs(round_.diagnosis_reference['lookups'][0]['installed'], True)
        self.installed.assert_called_once_with()

    def test_no_facts_when_the_lookup_failed_or_there_is_no_diagnosis(self):
        def broken(codes, service_date):
            raise DatabaseError('synthetic: the lists cannot be read')
        self.check.side_effect = broken
        with CHECKER:
            enc, rev = self.document()
            round_, fake = self.code(enc, rev)
        self.assertEqual(self.texts(fake)[1][2], prompts.checker_instruction_dx(
            round_.context, fable_result.listing(r.READER_DX, diagnoses=True)))  # ICD10=on's text: no facts
        self.facts.assert_not_called()
        self.assertEqual({row['reference']['state'] for row in round_.diagnoses}, {'not_checked'})
        self.assertIsNone(round_.diagnosis_reference['lookups'][0]['installed'])  # the lists' state is not known
        self.check.side_effect = lists_answer
        with CHECKER:
            enc, rev = self.document()
            reader = f.reader_result([f.code('45385')], diagnoses=[])
            round_, fake = self.code(enc, rev, reader, f.checker_result([r.review('L1', '45385')]))
        self.facts.assert_not_called()
        self.assertEqual(round_.diagnoses, [])
        self.assertNotIn('installed', round_.diagnosis_reference['lookups'][0])  # nothing to tell, nothing asked
        self.assertEqual(self.installed.call_count, 1)  # the first round's only

    def test_no_facts_when_the_lists_hold_no_release(self):
        # decisions-2 C-Q8: with ICD10=checker and no release installed, no facts at all - the round is sent what a
        # round coded with ICD10=on is sent, byte for byte, and the lists' staleness warning tells the operator
        self.installed.side_effect = lambda: False
        self.check.side_effect = lists_with(default='not_installed')
        with CHECKER:
            enc, rev = self.document()
            round_, fake = self.code(enc, rev)
        with ON:
            enc_on, rev_on = self.document()
            _round_on, fake_on = self.code(enc_on, rev_on)
        self.facts.assert_not_called()
        self.assertEqual(self.texts(fake), self.texts(fake_on))
        self.assertEqual(self.texts(fake)[1][2], prompts.checker_instruction_dx(
            round_.context, fable_result.listing(r.READER_DX, diagnoses=True)))
        self.assertIs(round_.diagnosis_reference['lookups'][0]['installed'], False)
        self.assertEqual({row['reference']['state'] for row in round_.diagnoses}, {'not_installed'})
        self.assertEqual(round_.state, Round.DONE)

    def test_no_facts_with_no_release_even_when_no_diagnosis_has_a_code_shape(self):
        # the lists' state is asked, never inferred from the facts: with every diagnosis written in no code shape no
        # fact says not_installed, and still nothing is told while no release is installed (C-Q8); with one installed
        # the same answer is told (the positive control: the withholding is the lists' state, nothing else)
        reader = f.reader_result([f.code('45385')], diagnoses=[f.diagnosis('k63.5')])
        checker = f.checker_result([r.review('L1', '45385')], diagnosis_reviews=[f.dx_review('D1', 'k63.5')])
        self.check.side_effect = lists_with(default='not_a_shape')
        for installed in (False, True):
            with self.subTest(installed=installed):
                self.installed.side_effect = lambda value=installed: value
                with CHECKER:
                    enc, rev = self.document()
                    round_, fake = self.code(enc, rev, reader, checker)
                checker_text = self.texts(fake)[1][2]
                self.assertEqual(FACTS in checker_text, installed)
                self.assertEqual('D1 k63.5 not_a_shape' in checker_text, installed)
                self.assertIs(round_.diagnosis_reference['lookups'][0]['installed'], installed)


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
        # each code asked about kept with lane R's not_checked fact, the code as written, so the page checks it again
        self.assertEqual([{code: (item['state'], item['written']) for code, item in lookup['result'].items()}
                          for lookup in round_.diagnosis_reference['lookups']],
                         [{'Z12.11': ('not_checked', 'Z12.11'), 'K63.5': ('not_checked', 'K63.5')},
                          {'K57.30': ('not_checked', 'K57.30')}])
        self.assertEqual([call.args for call in self.not_checked.call_args_list],
                         [(['Z12.11', 'K63.5'], DAY), (['K57.30'], DAY)])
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

    def test_a_code_the_lists_give_no_fact_for_is_kept_not_checked_and_nothing_is_told(self):
        # a lookup that answers for fewer codes than it was asked counts as failed (fail closed): the codes it left
        # out are kept not_checked, and the checker of a round coded with ICD10=checker is told nothing
        def partial(codes, service_date):
            return {codes[0]: r.synthetic_fact(codes[0], 'valid', date=service_date.isoformat())}
        self.check.side_effect = partial
        with CHECKER:
            enc, rev = self.document()
            round_, fake = self.code(enc, rev)
        self.assertEqual([(row['line'], row['reference']['state']) for row in round_.diagnoses],
                         [('D1', 'valid'), ('D2', 'not_checked'), ('E1', 'valid')])
        self.assertIsNone(round_.diagnosis_reference['lookups'][0]['installed'])
        self.facts.assert_not_called()
        self.assertNotIn(FACTS, self.texts(fake)[1][2])

    def test_an_error_that_is_no_database_error_is_a_defect_and_fails_the_round(self):
        self.check.side_effect = KeyError('synthetic: a defect in the lists module')
        with ON, self.assertLogs('studio.jobs', level='ERROR') as logged:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev)
        self.assertEqual(round_.state, Round.FAILED)  # never recorded as not_checked: only a database error is
        self.assertIn('the coding stage failed unexpectedly', logged.output[0])


class RoundModeTests(DiagnosisJobCase):
    """C-10: a round is coded by the ICD-10 mode it was made with, never the live setting (D-X-54) - each of its four
    parts: the checker's system, the reader's system (a reader never sent is sent as first built), whether the official
    facts are told (refutation round 1, C-r1-falsegreen-0: C-10r and C-10f in PROOFS.md), and the stored reading - the
    citations' diagnosis sections and D-X-83's reading of them, combine's diagnoses (refutation round 2,
    C-r2-repairs-1: C-10c and C-83j in PROOFS.md)."""

    def crash_before(self, enc, rev, purpose, reader_msg=None):
        """Start round 1 of ``enc`` and let its worker die as the send of ``purpose`` begins, after its request was
        built (the reader answering ``reader_msg`` when it is sent first): (the round, cancelled as a stale worker leaves
        it; the sha256 of the request built for ``purpose``)."""
        fake = f.FakeCoder(reader=f.succeeded(reader_msg) if reader_msg else None)
        round_ = jobs.start_round(enc, rev, Round.UPLOAD, self.user)
        job = jobs.claim_next()
        real_send = jobs._send
        built = {}

        def send(job_, round_arg, purpose_, request, coder):
            if purpose_ == purpose:
                built['sha256'] = request.sha256
                raise _Crash()
            return real_send(job_, round_arg, purpose_, request, coder)
        with mock.patch.object(fable_client, 'coder', return_value=fake), mock.patch.object(jobs, '_send', side_effect=send):
            with self.assertRaises(_Crash):
                jobs.run_job(job)
        jobs.mark_stale(startup=True)
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.CANCELLED)
        return round_, built['sha256']

    def crash_before_the_checker(self, enc, rev, reader_msg):
        return self.crash_before(enc, rev, jobs.CHECKER, reader_msg)[0]

    def resume(self, enc, checker_msg, reader_msg=None):
        fake = f.FakeCoder(reader=f.succeeded(reader_msg) if reader_msg else None, checker=f.succeeded(checker_msg))
        jobs.resume(enc, self.user)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        return fake

    def test_a_reader_never_sent_is_sent_as_first_built_after_the_flag_moves(self):
        # C-10r: the worker died before the reader was sent, so the Resume sends it - with the round's own system, never
        # one the live setting picks: no release-2 reader beside the DX checker (D-X-54), nor the DX reader beside
        # release 2's checker (decisions-3 C-Q1)
        for made, live, reader_msg, checker_msg, systems in (
                (ON, OFF, r.dx_reader_message(r.READER_DX), r.dx_checker_message(r.CHECKER_DX),
                 [('reader', TOLD[0]), ('checker', TOLD[1])]),
                (OFF, ON, r.reader_message(r.READER), r.checker_message(r.CHECKER),
                 [('reader', prompts.READER_SYSTEM), ('checker', prompts.CHECKER_SYSTEM)])):
            with self.subTest(made=made.options['ICD10'], live=live.options['ICD10']):
                with made:
                    enc, rev = self.document()
                    round_, first_built = self.crash_before(enc, rev, jobs.READER)
                with live:
                    fake = self.resume(enc, checker_msg, reader_msg=reader_msg)
                round_.refresh_from_db()
                self.assertEqual(round_.state, Round.DONE)
                self.assertEqual([(role, request.params['system']) for role, request in fake.calls], systems)
                self.assertEqual(fake.calls[0][1].sha256, first_built)  # the request first built, byte for byte

    def test_the_facts_follow_the_round_s_own_mode_across_a_resume(self):
        # C-10f: the checker is told the official facts exactly when the ROUND was made with 'checker' (D-F-4), whatever
        # the setting says when it is resumed - the request first built, byte for byte
        for made, live, told in ((ON, CHECKER, False), (CHECKER, ON, True)):
            with self.subTest(made=made.options['ICD10'], live=live.options['ICD10']):
                with made:
                    enc, rev = self.document()
                    round_, first_built = self.crash_before(enc, rev, jobs.CHECKER, r.dx_reader_message(r.READER_DX))
                with live:
                    fake = self.resume(enc, r.dx_checker_message(r.CHECKER_DX))
                round_.refresh_from_db()
                self.assertEqual(round_.state, Round.DONE)
                (role, system, text), = self.texts(fake)
                self.assertEqual((role, system), ('checker', TOLD[1]))
                self.assertIs(FACTS in text, told)
                self.assertEqual(fake.calls[0][1].sha256, first_built)

    def test_a_round_made_with_icd10_on_resumes_with_the_dx_checker_after_the_flag_goes_off(self):
        with ON:
            enc, rev = self.document()
            round_ = self.crash_before_the_checker(enc, rev, r.dx_reader_message(r.READER_DX))
        first_calls = self.check.call_count
        with OFF:
            fake = self.resume(enc, r.dx_checker_message(r.CHECKER_DX))
        round_.refresh_from_db()
        self.assertEqual([(role, request.params['system']) for role, request in fake.calls],
                         [('checker', TOLD[1])])  # the reader's paid read reused; the round's mode
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual(len(round_.diagnoses), 3)
        # the first lookup was stored and reused: one more call only, the second lookup's
        self.assertEqual(self.check.call_count, first_calls + 1)
        self.assertEqual(round_.diagnosis_reference['lookups'][0]['lines'], {'D1': 'Z12.11', 'D2': 'K63.5'})
        # the stored reading is the round's own too (refutation round 2, C-r2-repairs-1): its diagnosis sections file
        # under the D and E lines, never under a code line (C-10c: citations read with the live setting)
        self.assertEqual(round_.citations, fable_result.citations(
            r.dx_reader_message(r.READER_DX), r.dx_checker_message(r.CHECKER_DX), diagnoses=True))
        self.assertNotIn(f.DX_QUOTE, [item['text'] for item in round_.citations['L1'] + round_.citations['L2']])
        self.assertEqual([item['text'] for item in round_.citations['E1']], [f.DX_QUOTE])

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

    def test_a_round_made_with_icd10_off_reads_its_answers_as_release_2_after_the_flag_goes_on(self):
        # refutation round 2, C-r2-repairs-1, the other direction: a round made with ICD-10 off whose reader wrote DX
        # sections nobody asked for is read as release 2 reads it whatever the live setting is at its Resume - no D or
        # E line filed, its codes release 2's (C-10c in either form)
        reader_msg, checker_msg = r.dx_reader_message(r.READER_DX), r.dx_checker_message(r.CHECKER_DX)
        with OFF:
            enc, rev = self.document()
            round_ = self.crash_before_the_checker(enc, rev, reader_msg)
        with ON:
            self.resume(enc, checker_msg)
        round_.refresh_from_db()
        old = release2.module('result')
        self.assertEqual(round_.state, Round.DONE)
        self.assertIsNone(round_.diagnoses)
        self.assertEqual(round_.citations, old.citations(reader_msg, checker_msg))
        self.assertEqual(round_.codes, old.combine(old.read_reader(reader_msg), old.read_checker(checker_msg))['codes'])

    def test_the_round_s_own_mode_reads_its_diagnosis_sections_across_a_resume(self):
        # D-X-83 with D-X-54: a round made with ICD-10 on whose reader wrote a marker-like line is read failing closed
        # when the flag has gone off by its Resume - every D and E line needs a person (READER_DX rules none
        # not_supported; one it did would be what an exact read makes it, the reader's reply being the one unread:
        # D-X-134's repair, clinical-0), nothing is filed under one (C-83j: the reading asked by the live setting)
        reader_msg = r.dx_reader_message(r.READER_DX, sections=[
            f.text_block('\nLINE L1 45385\n'), f.text_block('A.', [f.page_cite('removed by cold snare', 1)]),
            f.text_block('\nDX D1 Z12.11\n'), f.text_block('B.', [f.page_cite(f.DX_QUOTE, 1)]),
            f.text_block('\n• DX D2 K63.5\n'), f.text_block('C.', [f.page_cite('a second polyp quote', 1)]),
            f.text_block('\nEND\n')])
        with ON:
            enc, rev = self.document()
            round_ = self.crash_before_the_checker(enc, rev, reader_msg)
        with OFF:
            self.resume(enc, r.dx_checker_message(r.CHECKER_DX))
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in round_.diagnoses],
                         [(line, 'needs_review', fable_result.SECTIONS_UNREAD) for line in ('D1', 'D2', 'E1')])
        self.assertEqual([key for key in round_.citations if key[0] in 'DE'], [])

    def test_a_resume_keeps_the_first_lookup_s_record_of_the_lists(self):
        # C-Q8 with D-X-54: the first lookup found no release installed; one installed before the Resume changes
        # nothing for this round - its checker is sent what it would have been sent first, with no facts
        self.installed.side_effect = lambda: False
        self.check.side_effect = lists_with(default='not_installed')
        with CHECKER:
            enc, rev = self.document()
            round_ = self.crash_before_the_checker(enc, rev, r.dx_reader_message(r.READER_DX))
        self.installed.side_effect = lambda: True
        self.check.side_effect = lists_answer
        with CHECKER:
            fake = self.resume(enc, r.dx_checker_message(r.CHECKER_DX))
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual(self.texts(fake), [('checker', TOLD[1], prompts.checker_instruction_dx(
            round_.context, fable_result.listing(r.READER_DX, diagnoses=True)))])
        self.facts.assert_not_called()
        self.installed.assert_called_once_with()
        self.assertIs(round_.diagnosis_reference['lookups'][0]['installed'], False)


class SectionsFailClosedJobTests(DiagnosisJobCase):
    """D-X-83 through the job (the lead's decisions-7; refutation round 2): a round whose reader or checker wrote a
    marker-like line that is no marker, or a marker repeated or out of order, sends every D and E line to needs_review
    with CPT Studio's reason (fable_result.SECTIONS_UNREAD) - but a D line the reader ruled not_supported, which, with
    that reason, keeps its status where the reader's own reply read exactly and is what an exact read makes it where
    it did not (the lead's D-X-134 and its repair, clinical-0: READER_DX lists none, and
    UnreadSectionsKeepARuledOutLineJobTests pins it) - and files no quote under a D or E line: one planted case per
    normalization; the code lines, the lookups and the reader's own reasons are what the round reads either way. The
    mutants that restore partial filing (C-83a, C-83b, C-83c) are in PROOFS.md (round 2)."""

    EXACT = ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', 'DX D2 K63.5', 'END')
    PLANTED = {'emphasis': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', '**DX D2 K63.5**', 'END'),
               'bullet': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', '• DX D2 K63.5', 'END'),
               'number': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', '1. DX D2 K63.5', 'END'),
               'letter': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', 'a) DX D2 K63.5', 'END'),
               'case': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', 'dx d2 k63.5', 'END'),
               'missing label letter': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', 'DX 2 K63.5', 'END'),
               'repeated': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', 'DX D1 Z12.11', 'DX D2 K63.5', 'END'),
               'out of order': ('LINE L1 45385', 'LINE L2 45380', 'DX D2 K63.5', 'DX D1 Z12.11', 'END'),
               # refutation round 3 (the CHECK of round 2): D-X-83's normalizations built out, and the shapes outside
               # them that filed a passage under another line with the round read as exact
               'a list number of another script': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11',
                                                   '\u2460 DX D2 K63.5', 'END'),
               'list letters in parts': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', '(a)(i) DX D2 K63.5',
                                         'END'),
               'emphasis inside the word': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', '**D**X D2 K63.5', 'END'),
               'markup': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', '<b>DX D2 K63.5</b>', 'END'),
               'a compatibility form': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', '\uff24\uff38 D2 K63.5',
                                        'END'),
               'an invisible character': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', 'D\u200bX D2 K63.5', 'END'),
               'another line break': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11',
                                      'The finding is described.\u2028DX D2 K63.5', 'END'),
               'a hyphen inside the word': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', 'D-X D2 K63.5', 'END'),
               'the word written longer': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', 'DXS D2 K63.5', 'END'),
               'a label number after "diagnosis"': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11',
                                                    'Diagnosis 2: K63.5', 'END'),
               'END written otherwise': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11', 'DX D2 K63.5', 'end'),
               'no END after the last diagnosis section': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 Z12.11',
                                                           'DX D2 K63.5', 'END-OF-SECTIONS')}

    def reader_with(self, lines):
        """READER_DX's answer whose sections are ``lines`` in order, each but END with its quote - a code marker's the
        code lines' ('removed by cold snare'), any other line's tests.support.coding.DX_QUOTE -, then the final JSON."""
        blocks = []
        for line in lines:
            blocks.append(f.text_block(f'\n{line}\n'))
            if line != 'END':
                quote = 'removed by cold snare' if line.startswith('LINE ') else f.DX_QUOTE
                blocks.append(f.text_block('A sentence.', [f.page_cite(quote, 1)]))
        return r.dx_reader_message(r.READER_DX, sections=blocks)

    def assert_unread(self, round_):
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in round_.diagnoses],
                         [(line, 'needs_review', fable_result.SECTIONS_UNREAD) for line in ('D1', 'D2', 'E1')])
        self.assertEqual([key for key in round_.citations if key[0] in 'DE'], [])  # no partial filing
        self.assertNotIn(f.DX_QUOTE, [item['text'] for key in ('L1', 'L2') for item in round_.citations.get(key, [])])
        combined = fable_result.combine(r.READER_DX, r.CHECKER_DX, diagnoses=True)
        self.assertEqual(round_.codes, combined['codes'])  # the code lines as the round reads them either way
        self.assertEqual(round_.questions, combined['questions'])
        # each line keeps what it read: the reader's reason, the second check, the lists' fact
        self.assertEqual([{key: value for key, value in row.items() if key not in ('status', 'studio_reason',
                                                                                  'reference')}
                          for row in round_.diagnoses],
                         [{key: value for key, value in row.items() if key != 'status'}
                          for row in combined['diagnoses']])
        self.assertEqual([row['reference']['state'] for row in round_.diagnoses], ['valid'] * 3)

    def test_the_exact_reply_is_read_and_filed(self):
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev, reader_msg=self.reader_with(self.EXACT))
        self.assertEqual([(row['line'], row['status']) for row in round_.diagnoses],
                         [('D1', 'ready'), ('D2', 'needs_review'), ('E1', 'needs_review')])
        self.assertFalse(any('studio_reason' in row for row in round_.diagnoses))
        self.assertEqual([item['text'] for item in round_.citations['D2']], [f.DX_QUOTE, f.DX_QUOTE])

    def test_one_planted_case_per_normalization_sends_every_diagnosis_line_to_review(self):
        for normalization, lines in self.PLANTED.items():
            with self.subTest(normalization=normalization):
                with ON:
                    enc, rev = self.document()
                    round_, _fake = self.code(enc, rev, reader_msg=self.reader_with(lines))
                self.assert_unread(round_)

    def test_the_checker_s_malformed_reply_does_the_same(self):
        checker_msg = r.dx_checker_message(r.CHECKER_DX, sections=[
            f.text_block('\nREVIEW L1 45385\n'), f.text_block('A.', [f.page_cite('cold snare', 2)]),
            f.text_block('\nREVIEW L2 45380\n'), f.text_block('B.', [f.page_cite('cold snare', 2)]),
            f.text_block('\n- DXREVIEW D1 Z12.11\n'), f.text_block('C.', [f.page_cite(f.DX_QUOTE, 2)]),
            f.text_block('\nDXREVIEW D2 K63.5\n'), f.text_block('D.', [f.page_cite(f.DX_QUOTE, 2)]),
            f.text_block('\nDXMISSED E1 K57.30\n'), f.text_block('E.', [f.page_cite(f.DX_QUOTE, 2)]),
            f.text_block('\nEND\n')])
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev, checker_msg=checker_msg)
        self.assert_unread(round_)

    def test_the_checker_s_words_joined_by_a_hyphen_send_every_diagnosis_line_to_review(self):
        # refutation round 3's medium, the finder's own reply through the job: an exact reader, a checker writing
        # "DX-REVIEW D1 K21.9" and "DX-MISSED E1 K29.70" - read as prose, the round read exact, D1 kept ready, and both
        # diagnosis passages filed under the CPT line 43239 (or, after an exact DXREVIEW, the gastropathy passage under
        # D1). Now the whole round's diagnosis lines go to a person and the code line keeps only its own quotes
        reader = f.reader_result([f.code('43239')], diagnoses=[f.diagnosis('K21.9')])
        checker = f.checker_result([r.review('L1', '43239')], diagnosis_reviews=[f.dx_review('D1', 'K21.9')],
                                   missed_diagnoses=[f.diagnosis('K29.70')])
        reader_msg = r.dx_reader_message(reader, sections=[
            f.text_block('\nLINE L1 43239\n'), f.text_block('A.', [f.page_cite('biopsies were obtained', 1)]),
            f.text_block('\nDX D1 K21.9\n'), f.text_block('B.', [f.page_cite('long-standing reflux', 1)]),
            f.text_block('\nEND\n')])
        for review_line, missed_line in (('DX-REVIEW D1 K21.9', 'DX-MISSED E1 K29.70'),
                                         ('DXREVIEW D1 K21.9', 'DX-MISSED E1 K29.70')):
            checker_msg = r.dx_checker_message(checker, sections=[
                f.text_block('\nREVIEW L1 43239\n'), f.text_block('C.', [f.page_cite('cold forceps biopsies', 2)]),
                f.text_block(f'\n{review_line}\n'), f.text_block('D.', [f.page_cite('reflux symptoms for years', 2)]),
                f.text_block(f'\n{missed_line}\n'), f.text_block('E.', [f.page_cite('erythematous gastropathy', 2)]),
                f.text_block('\nEND\n')])
            with self.subTest(review=review_line, missed=missed_line):
                with ON:
                    enc, rev = self.document()
                    round_, _fake = self.code(enc, rev, reader, checker, reader_msg=reader_msg,
                                              checker_msg=checker_msg)
                self.assertEqual(round_.state, Round.DONE)
                self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in round_.diagnoses],
                                 [('D1', 'needs_review', fable_result.SECTIONS_UNREAD),
                                  ('E1', 'needs_review', fable_result.SECTIONS_UNREAD)])
                self.assertEqual([item['text'] for item in round_.citations['L1']],
                                 ['biopsies were obtained', 'cold forceps biopsies'])
                self.assertEqual([key for key in round_.citations if key[0] in 'DE'], [])
                self.assertEqual(sorted(item['text'] for item in round_.citations['_document']),
                                 ['erythematous gastropathy', 'long-standing reflux', 'reflux symptoms for years'])

    def test_the_checker_s_reviews_in_another_order_are_read_and_filed(self):
        # refutation round 3 (round 2's over-trigger narrowed where it could misfile nothing): the checker reviews
        # L2 before L1 and D2 before D1 - the instructions give its reviews no order - and the round reads as exact
        checker_msg = r.dx_checker_message(r.CHECKER_DX, sections=[
            f.text_block('\nREVIEW L2 45380\n'), f.text_block('A.', [f.page_cite('second code', 2)]),
            f.text_block('\nREVIEW L1 45385\n'), f.text_block('B.', [f.page_cite('first code', 2)]),
            f.text_block('\nDXREVIEW D2 K63.5\n'), f.text_block('C.', [f.page_cite('the polyp', 2)]),
            f.text_block('\nDXREVIEW D1 Z12.11\n'), f.text_block('D.', [f.page_cite('the screening', 2)]),
            f.text_block('\nDXMISSED E1 K57.30\n'), f.text_block('E.', [f.page_cite('the diverticula', 2)]),
            f.text_block('\nEND\n')])
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev, reader_msg=self.reader_with(self.EXACT), checker_msg=checker_msg)
        self.assertEqual([(row['line'], row['status']) for row in round_.diagnoses],
                         [('D1', 'ready'), ('D2', 'needs_review'), ('E1', 'needs_review')])
        self.assertFalse(any('studio_reason' in row for row in round_.diagnoses))
        self.assertEqual([item['text'] for item in round_.citations['D1']], [f.DX_QUOTE, 'the screening'])
        self.assertEqual([item['text'] for item in round_.citations['D2']], [f.DX_QUOTE, 'the polyp'])
        self.assertEqual([item['text'] for item in round_.citations['E1']], ['the diverticula'])
        self.assertEqual([item['text'] for item in round_.citations['L1']], ['removed by cold snare', 'first code'])


class UnreadSectionsKeepARuledOutLineJobTests(DiagnosisJobCase):
    """The lead's D-X-134 through the shipped job path, the page and the scorer's reading of it (decisions-27: run 2's
    stop at P3's short document, round 1, in general terms only, on synthetic replies). The checker's reply holds one
    prose line inside its CPT reviews led by the diagnosis section's word and a D label - marker-like, no exact marker -
    so the round's diagnosis sections are unread (D-X-83, the detector unchanged). The round's D line the reader
    proposed and its E line go to a person with SECTIONS_UNREAD; its two D lines both reads ruled not_supported stay
    not_supported - the page shows them "Not supported" with no decision offered, and the scorer (ops/eval/score.py,
    reading the page as the export carries it, and the stored round) counts them as not suggested. Before, all four were
    needs_review: offered for review, and counted as suggested. When the READER's reply is the one that cannot be read
    (refutation clinical-0), its ruling is the unread read's: a line it ruled not_supported is what the exact read makes
    it - offered for a person's decision where the exact second check disagrees or says nothing. The mutants are in
    laneCF/PROOFS.md and laneCF/REPAIR.md."""

    READER = f.reader_result(
        [f.code('45385'), f.code('43251', 'not_supported', reason='No snare was used in the upper tract.')],
        diagnoses=[f.diagnosis('K63.5', reason='A polyp of the colon is stated.'),
                   f.diagnosis('K57.30', 'not_supported', reason='No diverticula are described.'),
                   f.diagnosis('Z86.010', 'not_supported', reason='No earlier polyp is stated.')])
    CHECKER = f.checker_result(
        [r.review('L1', '45385'), r.review('L2', '43251', status='not_supported')],
        diagnosis_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'K57.30', status='not_supported'),
                           f.dx_review('D3', 'Z86.010', status='not_supported')],
        missed_diagnoses=[f.diagnosis('K21.9', reason='Reflux is stated in the history.')])

    def checker_message(self, prose=None):
        """CHECKER's reply: REVIEW L1 (``prose`` inside it), REVIEW L2, DXREVIEW D1 to D3, DXMISSED E1 and END."""
        blocks = [f.text_block('\nREVIEW L1 45385\n'), f.text_block('A.', [f.page_cite('cold snare', 2)])]
        if prose is not None:
            blocks += [f.text_block(f'\n{prose}\n'), f.text_block('B.', [f.page_cite('a ruled-out finding', 2)])]
        blocks += [f.text_block('\nREVIEW L2 43251\n'), f.text_block('C.', [f.page_cite('no snare', 2)])]
        for line, code in (('D1', 'K63.5'), ('D2', 'K57.30'), ('D3', 'Z86.010')):
            blocks += [f.text_block(f'\nDXREVIEW {line} {code}\n'), f.text_block('D.', [f.page_cite(f.DX_QUOTE, 2)])]
        blocks += [f.text_block('\nDXMISSED E1 K21.9\n'), f.text_block('E.', [f.page_cite('reflux symptoms', 2)]),
                   f.text_block('\nEND\n')]
        return r.dx_checker_message(self.CHECKER, sections=blocks)

    def page_and_round(self, prose):
        """Round 1 of a new GI document coded with ICD-10 on through the job, and the page's JSON of it as the export
        carries it to the scorer (studio.customer.encounter_json, opened by the practice's reviewer)."""
        return self.coded(self.CHECKER, r.dx_reader_message(self.READER), self.checker_message(prose))

    @staticmethod
    def sections(lines):
        """Each of ``lines`` on a line of its own, each but END then a quote of its own: 'after <the line>'."""
        out = []
        for line in lines:
            out.append(f.text_block(f'\n{line}\n'))
            if line != 'END':
                out.append(f.text_block('A sentence.', [f.page_cite(f'after {line}', 1)]))
        return out

    def coded(self, checker, reader_msg, checker_msg):
        """page_and_round's round and page from READER, ``checker`` and the two replies given."""
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev, self.READER, checker, reader_msg=reader_msg, checker_msg=checker_msg)
            membership = models.Membership.objects.get(user=self.user, workspace=self.ws)
            lists_double = SimpleNamespace(check_codes=mock.Mock(return_value={}))
            with mock.patch.object(customer, '_icd10cm', lists_double):
                page = customer.encounter_json(enc, membership)
        self.assertEqual(round_.state, Round.DONE)
        return enc, round_, page

    def test_the_stop_s_shape_through_the_job_the_page_and_the_scorer(self):
        # the control: the same replies without such a line read exactly and are combined as before
        _enc, exact, _page = self.page_and_round(None)
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in exact.diagnoses],
                         [('D1', 'ready', None), ('D2', 'not_supported', None), ('D3', 'not_supported', None),
                          ('E1', 'needs_review', None)])
        enc, round_, page = self.page_and_round('Diagnosis D2 is not documented as a current condition.')
        unread = fable_result.SECTIONS_UNREAD
        # each part is read apart (a subtest each), so a failure of one never hides the others
        with self.subTest(part='the round as stored'):
            # the proposed line and the checker's addition go to a person, the two lines both reads ruled out stay
            # so, each with CPT Studio's reason; nothing is filed under a D or E line; the code lines as before
            self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in round_.diagnoses],
                             [('D1', 'needs_review', unread), ('D2', 'not_supported', unread),
                              ('D3', 'not_supported', unread), ('E1', 'needs_review', unread)])
            self.assertEqual([key for key in round_.citations if key[0] in 'DE'], [])
            self.assertEqual([(row['line'], row['status']) for row in round_.codes],
                             [('L1', 'ready'), ('L2', 'not_supported')])
            self.assertEqual(round_.codes, exact.codes)
            self.assertEqual(round_.questions, exact.questions)
        with self.subTest(part='the page'):
            # a line ruled out is shown "Not supported" with no decision offered; the others are offered for review
            offered = [decisions.APPROVE, decisions.REJECT]
            self.assertEqual([(row['line'], row['status'], row['status_label'], row['allowed_actions'])
                              for row in page['diagnoses']],
                             [('D1', 'needs_review', 'Needs your review', offered),
                              ('D2', 'not_supported', 'Not supported', []),
                              ('D3', 'not_supported', 'Not supported', []),
                              ('E1', 'needs_review', 'Needs your review', offered)])
            # release 3.2 (D-R32-5; refutation round 1, L-r1-2-6): SECTIONS_UNREAD is stored, never shown - each
            # line's reason on the page, which both PDFs and record.json read (customer.coded_round), is its review's
            # own as written
            self.assertEqual([(row['line'], row['reason']) for row in page['diagnoses']],
                             [(row['line'], row['reason']) for row in round_.diagnoses])
        with self.subTest(part="the scorer's reading (ops/eval/score.py)"):
            try:
                from ops.eval import score
            except ImportError:  # the image does not carry ops/ (deploy/.dockerignore)
                self.skipTest("no ops/ here: the page's statuses the export carries to the scorer are checked above")
            export = {'schema': score.EXPORT_SCHEMA, 'encounters': [{
                'id': str(enc.pk), 'customer': page,
                'rounds': [{'id': str(round_.pk), 'number': round_.number, 'state': round_.state,
                            'codes': round_.codes, 'diagnoses': round_.diagnoses, 'context': round_.context,
                            'questions': round_.questions}]}]}
            for name, carried in (('the page, as the export carries it', export),
                                  ('the stored round, read where the export holds no page',
                                   {**export, 'encounters': [{**export['encounters'][0], 'customer': None}]})):
                final = score.normalize(carried, str(enc.pk))['final']
                self.assertEqual([(row['line'], row['status']) for row in final['diagnoses']],
                                 [('D1', 'needs_review'), ('D2', 'not_supported'), ('D3', 'not_supported'),
                                  ('E1', 'needs_review')], name)
                self.assertEqual([row['line'] for row in final['diagnoses'] if row['status'] in score.SUGGESTED],
                                 ['D1', 'E1'], name)

    def test_a_ruling_out_in_the_reader_s_own_unread_reply_is_offered_where_an_exact_read_offers_it(self):
        # refutation clinical-0 through the job, the page and the scorer: the READER's reply holds one prose line led by
        # "diagnosis" and a label number in its D2 section, so it - and the round - cannot be read exactly, while the
        # checker's reply reads exactly. D2, which the reader ruled not_supported, is what the exact read makes it:
        # offered for a person's decision where the exact second check disagrees or says nothing, ruled out where it
        # agrees. Before, it was "Not supported" with no decision offered beside the disagreement. Last, the checker's
        # reply the unread one (the stop's shape) with the same disagreement: the reader's exact ruling stands as
        # D-X-134 rules - which also pins that the job tells combine whose reply could be read
        offered = [decisions.APPROVE, decisions.REJECT]
        unread = fable_result.SECTIONS_UNREAD
        reader_lines = ('LINE L1 45385', 'LINE L2 43251', 'DX D1 K63.5', 'DX D2 K57.30',
                        'Diagnosis 2 is not documented: no diverticula are described.', 'DX D3 Z86.010', 'END')
        exact_reader_lines = tuple(line for line in reader_lines if not line.startswith('Diagnosis'))
        agree = [f.dx_review('D2', 'K57.30', status='not_supported')]
        disagree = [f.dx_review('D2', 'K57.30', 'disagree', reason='Diverticulosis is stated in the impression.')]
        for view, d2_reviews, whose, d2 in (('agree', agree, 'reader', 'not_supported'),
                                            ('disagree', disagree, 'reader', 'needs_review'),
                                            ('no review', [], 'reader', 'needs_review'),
                                            ('disagree', disagree, 'checker', 'not_supported')):
            checker = f.checker_result(
                [r.review('L1', '45385'), r.review('L2', '43251', status='not_supported')],
                diagnosis_reviews=[f.dx_review('D1', 'K63.5'), *d2_reviews,
                                   f.dx_review('D3', 'Z86.010', status='not_supported')],
                missed_diagnoses=[f.diagnosis('K21.9', reason='Reflux is stated in the history.')])
            checker_lines = ('REVIEW L1 45385', 'REVIEW L2 43251', 'DXREVIEW D1 K63.5',
                             *(('DXREVIEW D2 K57.30',) if d2_reviews else ()), 'DXREVIEW D3 Z86.010',
                             'DXMISSED E1 K21.9', 'END')
            exact_checker_msg = r.dx_checker_message(checker, sections=self.sections(checker_lines))
            if whose == 'checker':
                reader_msg = r.dx_reader_message(self.READER, sections=self.sections(exact_reader_lines))
                prose = ('Diagnosis D2 is not documented as a current condition.',)
                unread_lines = checker_lines[:1] + prose + checker_lines[1:]
                checker_msg = r.dx_checker_message(checker, sections=self.sections(unread_lines))
            else:
                reader_msg = r.dx_reader_message(self.READER, sections=self.sections(reader_lines))
                checker_msg = exact_checker_msg
            # the round is unread; beside the checker's exact reply it reads exactly only where the reader's reply does
            self.assertFalse(fable_result.diagnosis_sections_read(reader_msg, checker_msg))
            self.assertIs(fable_result.diagnosis_sections_read(reader_msg, exact_checker_msg), whose == 'checker')
            enc, round_, page = self.coded(checker, reader_msg, checker_msg)
            label = {'needs_review': 'Needs your review', 'not_supported': 'Not supported'}[d2]
            with self.subTest(view=view, unread=f"the {whose}'s reply", part='the round as stored'):
                self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in round_.diagnoses],
                                 [('D1', 'needs_review', unread), ('D2', d2, unread), ('D3', 'not_supported', unread),
                                  ('E1', 'needs_review', unread)])
                self.assertEqual([key for key in round_.citations if key[0] in 'DE'], [])
                self.assertEqual([(row['line'], row['status']) for row in round_.codes],
                                 [('L1', 'ready'), ('L2', 'not_supported')])
            with self.subTest(view=view, unread=f"the {whose}'s reply", part='the page'):
                # offered for a decision exactly when needs_review; the second check shown as read either way
                (shown,) = [row for row in page['diagnoses'] if row['line'] == 'D2']
                self.assertEqual((shown['status'], shown['status_label'], shown['allowed_actions']),
                                 (d2, label, offered if d2 == 'needs_review' else []))
                self.assertEqual(shown['second_check']['agrees'], {'agree': True, 'disagree': False}.get(view))
            with self.subTest(view=view, unread=f"the {whose}'s reply", part="the scorer's reading"):
                try:
                    from ops.eval import score
                except ImportError:  # the image does not carry ops/ (deploy/.dockerignore)
                    self.skipTest("no ops/ here: the page's statuses are checked above")
                export = {'schema': score.EXPORT_SCHEMA, 'encounters': [{
                    'id': str(enc.pk), 'customer': page,
                    'rounds': [{'id': str(round_.pk), 'number': round_.number, 'state': round_.state,
                                'codes': round_.codes, 'diagnoses': round_.diagnoses, 'context': round_.context,
                                'questions': round_.questions}]}]}
                final = score.normalize(export, str(enc.pk))['final']
                self.assertEqual([row['line'] for row in final['diagnoses'] if row['status'] in score.SUGGESTED],
                                 ['D1', 'D2', 'E1'] if d2 == 'needs_review' else ['D1', 'E1'])


class ListsDateTests(DiagnosisJobCase):
    def test_the_lists_are_asked_for_the_rounds_date_of_service(self):
        with ON:
            enc, rev = self.document(service_date=None)
            self.code(enc, rev)
        self.assertEqual({call.args[1] for call in self.check.call_args_list}, {None})
        round_ = models.CodingRound.objects.get(encounter=enc)
        typed = '2026-09-30'
        for context, expected in (({'service_date': typed}, date(2026, 9, 30)),
                                  ({'service_date': typed, 'service_date_corrected': '2026-10-01'}, date(2026, 10, 1)),
                                  ({'service_date': typed, 'service_date_corrected': ''}, date(2026, 9, 30)),
                                  ({'service_date': typed, 'service_date_corrected': None}, date(2026, 9, 30)),
                                  # a corrected date that cannot be read is never replaced by the typed one
                                  ({'service_date': typed, 'service_date_corrected': 'not a date'}, None),
                                  ({'service_date': typed, 'service_date_corrected': {'date': '2026-10-02'}}, None),
                                  ({'service_date': typed, 'service_date_corrected': ' 2026-10-01'}, None),
                                  # only a calendar date written YYYY-MM-DD, as lane R's lists and the page read one
                                  ({'service_date': '20260930'}, None), ({'service_date': '2026-9-30'}, None),
                                  ({'service_date': '2026-02-30'}, None), ({'service_date': 'not a date'}, None),
                                  ({}, None)):
            with self.subTest(context=context):
                round_.context = context
                self.assertEqual(jobs._lists_date(round_), expected)


class _Crash(BaseException):
    """A worker that dies: nothing catches it."""


# --- release 3.2, fix 5 (D-R32-5; D-F-4 as amended; FIX-PLAN.json fix 5): the official list fails closed, and the second
# check's own valid code reaches a line the list rejects ------------------------------------------------------------------

def dated_fact(code, states_by_release):
    """A synthetic date_unknown fact of ``code`` (no date entered): one release per state given, each as icd10cm's
    'releases' item reads it ('valid', 'header' or 'absent')."""
    return {**r.synthetic_fact(code, 'date_unknown'),
            'releases': [{'version': f'SYNTHETIC-{number}', 'first': '2025-10-01', 'last': '2026-09-30', 'state': state}
                         for number, state in enumerate(states_by_release, start=1)]}


class ListsHoldReadyTests(DiagnosisJobCase):
    """D-R32-5 (a): a diagnosis line both reads keep ready stays ready only when the official list confirms its code for
    the date; otherwise it goes to a person with the list's own sentence, its code and reference unchanged, and the
    doctor decides it as before (approve and reject offered). Fails first on release 3 (main 2b480faea), which kept it
    ready whatever the list said. The mutants it exists to catch (BUILD.md; refutation round 2, L-r2-2-4): the hold
    dropped, the list's hold shown on the page as a D-R32-1 hold."""

    READER = f.reader_result([f.pointed(f.code('45385'), 'D1')], diagnoses=[f.diagnosis('K63.5')])
    CHECKER = f.checker_result([r.review('L1', '45385')], diagnosis_reviews=[f.dx_review('D1', 'K63.5')])

    def coded(self, states):
        self.check.side_effect = lists_with(states)
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev, self.READER, self.CHECKER)
            membership = models.Membership.objects.get(user=self.user, workspace=self.ws)
            with mock.patch.object(customer, '_icd10cm', SimpleNamespace(check_codes=mock.Mock(return_value={}))):
                page = customer.encounter_json(enc, membership)
        enc.refresh_from_db()
        return enc, round_, page

    def test_a_ready_line_whose_code_the_list_rejects_goes_to_a_person(self):
        enc, round_, page = self.coded({'K63.5': 'header'})
        (d1,) = round_.diagnoses
        self.assertEqual((d1['status'], d1.get('studio_reason')), ('needs_review', fact('K63.5', 'header')['text']))
        self.assertEqual((d1['code'], d1['reference']), ('K63.5', fact('K63.5', 'header')))  # code and fact as listed
        self.assertNotIn('listed_code', d1)
        self.assertEqual(enc.state, 'needs_review')  # release 3: ready
        (shown,) = page['diagnoses']
        self.assertEqual((shown['status'], shown['allowed_actions']), ('needs_review', [decisions.APPROVE,
                                                                                         decisions.REJECT]))
        # CPT Studio's reason shown first, then the coding review's own
        self.assertEqual(shown['reason'], f"{fact('K63.5', 'header')['text']} The provider states it.")
        # the second check shown as written: a hold from the list is not a D-R32-1 hold and never shows
        # HELD_WHILE_AGREEING in place of its agreement (refutation round 2, L-r2-2-4)
        self.assertEqual(shown['second_check'], {'agrees': True, 'reason': 'The provider states it.'})
        self.assertEqual(round_.codes[0]['status'], 'ready')  # a code line is never touched by the list

    def test_the_control_a_code_the_list_confirms_stays_ready(self):
        enc, round_, page = self.coded({})
        (d1,) = round_.diagnoses
        self.assertEqual((d1['status'], d1.get('studio_reason')), ('ready', None))
        self.assertEqual(enc.state, 'ready')
        self.assertEqual(page['diagnoses'][0]['reason'], 'The provider states it.')


class ListStateCensusTests(SimpleTestCase):
    """D-R32-5 (a) and (c) over every state of studio.reference.icd10cm.STATES, each classified exactly once: a ready,
    agreed D line stays ready exactly when the state confirms its code ('valid'; 'date_unknown' only where every
    installed release reads it valid); a needs_answer or not_supported D line and an E line are unchanged for every
    state; a state no reading classifies holds a ready line (that it adopts nothing is pinned where a review proposes a
    correction: CorrectionCensusTests.test_nothing_is_adopted_outside_the_rule; refutation round 1, L-r1-2-7). The
    mutants it exists to catch (BUILD.md; refutation round 2, L-r2-2-8): 'not_checked' read as a rejection, a blank
    sentence taken for the list's reason."""

    def test_every_state_is_classified_exactly_once(self):
        from studio.reference import icd10cm
        self.assertEqual(sorted(fable_result.LIST_STATE_READINGS), sorted(icd10cm.STATES))
        self.assertEqual(set(fable_result.LIST_STATE_READINGS.values()),
                         {fable_result.LIST_CONFIRMS, fable_result.LIST_CONFIRMS_IN_EVERY_RELEASE,
                          fable_result.LIST_REJECTS, fable_result.LIST_UNDETERMINED})
        self.assertEqual([state for state, reading in fable_result.LIST_STATE_READINGS.items()
                          if reading == fable_result.LIST_REJECTS],
                         ['header', 'not_in_release', 'not_icd10cm', 'not_a_shape'])

    def test_a_ready_agreed_line_stays_ready_exactly_when_the_state_confirms_its_code(self):
        from studio.reference import icd10cm
        facts = {state: r.synthetic_fact('K63.5', state) for state in icd10cm.STATES + ('a state never classified',)}
        facts.update({'date_unknown, valid in every release': dated_fact('K63.5', ['valid', 'valid']),
                      'date_unknown, a header in one release': dated_fact('K63.5', ['valid', 'header']),
                      'date_unknown, no release named': dated_fact('K63.5', []),
                      'no fact at all': None, 'a fact with no state': {'written': 'K63.5'},
                      # a sentence of white space only is none: the line holds with LIST_NO_FACT, never with a reason
                      # the page would drop (refutation round 2, L-r2-2-8)
                      'a header whose sentence is blank': {**r.synthetic_fact('K63.5', 'header'), 'text': '  '}})
        confirms = {'valid', 'date_unknown, valid in every release'}
        checker = f.checker_result([], diagnosis_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'K57.30')])
        for name, reference in facts.items():
            rows = [{**r.diagnosis_row(line, code, status, listed_by=by), 'reference': reference}  # None kept as None
                    for line, code, status, by in (('D1', 'K63.5', 'ready', 'reader'),
                                                   ('D2', 'K57.30', 'needs_answer', 'reader'),
                                                   ('D3', 'K21.9', 'not_supported', 'reader'),
                                                   ('E1', 'K29.70', 'needs_review', 'checker'))]
            with self.subTest(state=name):
                checked = fable_result.checked_diagnoses(rows, checker, {}, sections_read=True, asked_about=[])
                held = name not in confirms
                self.assertEqual(checked[0]['status'], 'needs_review' if held else 'ready')
                if held:
                    text = reference.get('text') if isinstance(reference, dict) else None
                    self.assertEqual(checked[0]['studio_reason'],  # a blank sentence is none (L-r2-2-8)
                                     text if isinstance(text, str) and text.strip() else fable_result.LIST_NO_FACT)
                self.assertEqual(checked[1:], rows[1:])  # needs_answer, not_supported and E lines: as stored
                self.assertEqual((checked[0]['code'], checked[0]['reference']), ('K63.5', reference))
                self.assertEqual(rows[0]['status'], 'ready')  # what was given is never changed


class CorrectionReachesTheLineTests(DiagnosisJobCase):
    """D-R32-5 (b): a line whose code the official list rejects takes the second check's own code when every review of
    it disagrees naming that one code, with correct_status ready (as amended by the merged fix's refutation round 1,
    F-r1-0-0: no longer ready or needs_answer - UndecidedCorrectionTests), the round's diagnosis sections read
    exactly, nothing is unplaced, the list confirms the code and no other line carries it - stored needs_review with
    the code listed kept, CPT Studio's sentence, and the pointers following the line. Fails first on release 3 (main
    2b480faea), where the correction never reached the line. The mutants it exists to catch (BUILD.md; refutation round
    2, L-r2-1-0): the correction adopted without the list's check of it, the line's own review read as a note tied to
    no line once the line carries the correction."""

    READER = f.reader_result([f.pointed(f.code('45385'), 'D1'), f.pointed(f.code('45380'), 'D1')],
                             diagnoses=[f.diagnosis('K63.5', reason='A polyp is stated.')])
    CHECKER = f.checker_result([r.review('L1', '45385'), r.review('L2', '45380')],
                               diagnosis_reviews=[f.dx_review('D1', 'K63.5', 'disagree', correct_code='K63.4',
                                                              reason='The code listed is not in this release.')])

    def test_the_second_check_s_valid_code_reaches_the_line_the_list_rejects(self):
        # synthetic states: K63.5 is no code of the stand-in lists, K63.4 a valid one
        self.check.side_effect = lists_with({'K63.5': 'not_icd10cm'})
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev, self.READER, self.CHECKER)
        lookups = round_.diagnosis_reference['lookups']
        self.assertEqual([lookup['lines'] for lookup in lookups], [{'D1': 'K63.5'}, {'D1 correction': 'K63.4'}])
        self.assertEqual([call.args for call in self.check.call_args_list], [(['K63.5'], DAY), (['K63.4'], DAY)])
        (d1,) = round_.diagnoses
        self.assertEqual((d1['line'], d1['code'], d1.get('listed_code'), d1['status'], d1['listed_status']),
                         ('D1', 'K63.4', 'K63.5', 'needs_review', 'ready'))
        self.assertEqual(d1['reference'], fact('K63.4'))
        self.assertEqual(d1['studio_reason'], fable_result.LIST_CORRECTED.format(listed='K63.5'))
        self.assertEqual((d1['reason'], d1['second_check']['correct_code']),
                         ('A polyp is stated.', 'K63.4'))  # the reasons and the second check as read
        for row in round_.codes:  # the pointers name the line, so they follow it (D-F-32)
            self.assertEqual(fable_result.resolve_pointers(row['diagnosis_pointers'], round_.diagnoses), [('D1', 'D1')])
        membership = models.Membership.objects.get(user=self.user, workspace=self.ws)
        decision = decisions.record(enc, self.user, membership, round_number=round_.number, line='D1', code='K63.4',
                                    action=decisions.APPROVE,
                                    acknowledgement=decisions.diagnosis_acknowledgement_for(self.user))
        self.assertEqual((decision.line, decision.code, decision.action), ('D1', 'K63.4', decisions.APPROVE))
        with mock.patch.object(customer, '_icd10cm', SimpleNamespace(check_codes=mock.Mock(return_value={}))):
            page = customer.encounter_json(enc, membership)
        (shown,) = page['diagnoses']
        self.assertEqual((shown['code'], shown['reason']),
                         ('K63.4', f"{fable_result.LIST_CORRECTED.format(listed='K63.5')} A polyp is stated."))
        # the line's own review stays placed on it, by the code it listed (D-R32-5 (b) as amended by refutation round
        # 2, L-r2-1-0): the page, the draft PDF and record.json carry no note saying the second check made a comment
        # that could not be tied to one line, and the page counts no unplaced review - as the combination counted
        self.assertEqual(fable_result.unplaced_diagnosis_reviews(round_.diagnoses, round_.checker_result), [])
        self.assertEqual((d1['second_check']['unplaced'], customer.notes_json(round_), page['notes']), (0, [], []))
        self.assertEqual((shown['second_check']['agrees'], shown['second_check']['reason']),
                         (False, 'The code listed is not in this release.'))

    def test_nothing_is_adopted_through_the_job_on_unread_sections(self):
        # the adopting round above with either reply's diagnosis sections unread (a bullet before the reader's DX
        # marker, or before the checker's DXREVIEW marker: D-X-83) takes no correction through the job's own wiring of
        # sections_read: no second lookup asks one, and D1 keeps the code listed, needs_review with SECTIONS_UNREAD -
        # the unread reply contributes nothing (D-X-134). studio/jobs.py has no blob pin, so this holds the wiring
        # (refutation round 1, L-r1-2-5)
        self.check.side_effect = lists_with({'K63.5': 'not_icd10cm'})

        def section(marker, quote):
            return [f.text_block(f'\n{marker}\n'), f.text_block('A sentence.', [f.page_cite(quote, 1)])]

        for unread in ('reader', 'checker'):
            dx = ('• ' if unread == 'reader' else '') + 'DX D1 K63.5'
            dxreview = ('• ' if unread == 'checker' else '') + 'DXREVIEW D1 K63.5'
            reader_msg = r.dx_reader_message(self.READER, sections=[
                *section('LINE L1 45385', 'removed by cold snare'), *section('LINE L2 45380', 'removed by cold snare'),
                *section(dx, f.DX_QUOTE), f.text_block('\nEND\n')])
            checker_msg = r.dx_checker_message(self.CHECKER, sections=[
                *section('REVIEW L1 45385', 'cold snare'), *section('REVIEW L2 45380', 'cold snare'),
                *section(dxreview, f.DX_QUOTE), f.text_block('\nEND\n')])
            self.assertFalse(fable_result.diagnosis_sections_read(reader_msg, checker_msg))
            self.assertIs(fable_result.reader_sections_read(reader_msg), unread == 'checker')
            self.check.reset_mock()
            with self.subTest(unread=f"the {unread}'s reply"):
                with ON:
                    enc, rev = self.document()
                    round_, _fake = self.code(enc, rev, self.READER, self.CHECKER, reader_msg=reader_msg,
                                              checker_msg=checker_msg)
                self.assertEqual([lookup['lines'] for lookup in round_.diagnosis_reference['lookups']],
                                 [{'D1': 'K63.5'}])
                self.assertEqual([call.args for call in self.check.call_args_list], [(['K63.5'], DAY)])
                (d1,) = round_.diagnoses
                self.assertEqual((d1['code'], d1.get('listed_code'), d1['status'], d1.get('studio_reason')),
                                 ('K63.5', None, 'needs_review', fable_result.SECTIONS_UNREAD))
                self.assertEqual(d1['reference'], fact('K63.5', 'not_icd10cm'))

    def test_the_control_a_correction_the_list_does_not_confirm_is_never_adopted(self):
        self.check.side_effect = lists_with({'K63.5': 'not_icd10cm', 'K63.4': 'not_in_release'})
        with ON:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev, self.READER, self.CHECKER)
        (d1,) = round_.diagnoses
        self.assertEqual((d1['code'], d1.get('listed_code'), d1['status'], d1.get('studio_reason')),
                         ('K63.5', None, 'needs_review', None))
        self.assertEqual(d1['reference'], fact('K63.5', 'not_icd10cm'))


class UndecidedCorrectionTests(DiagnosisJobCase):
    """D-R32-5 (b) as amended by the merged fix's refutation round 1 (F-r1-0-0): a line takes the second check's code
    only when every review of it gives correct_status exactly ready. With ICD10 'checker' (D-R32-7: what the merged fix
    installs) the checker is told the code listed is a category header; a review naming a valid code under it as
    correct_code but marking it needs_answer, beside its own question, names a code the second check did not decide -
    its text says to ask the office and not to decide it itself - so the line keeps the code listed, with no
    listed_code and no CPT Studio sentence, no lookup asks the proposed code, and the question is asked about the code
    listed. Fails first on the merged fix F (0c8106d69), which adopted the proposed code: shown as the second check's,
    approve and reject offered while the question was open. The control: the same correction marked ready is adopted,
    as before. And as amended by round 2 (F-r2-0-1): only when no review of it writes a question, or a reference to
    one, on itself - the checker's text gives a review's question_ids as the ids of the questions its code depends on,
    so a correction whose review asks depends on a question still open, whatever its correct_status says; marked ready,
    the line keeps the code listed and no lookup asks the proposed code (fails first on the merged fix at 813e11707,
    which adopted it). Synthetic states only: no state here is the lists' word on a real code."""

    READER = f.reader_result([f.pointed(f.code('45385'), 'D1', 'D2')],
                             diagnoses=[f.diagnosis('K57.3'), f.diagnosis('K92.2')])

    @staticmethod
    def checker(status):
        asks = status == 'needs_answer'
        return f.checker_result(
            [r.review('L1', '45385')],
            diagnosis_reviews=[f.dx_review('D1', 'K57.3', 'disagree', status=status, correct_code='K57.30',
                                           reason='The code listed is a category, not a code.',
                                           question_ids=['C1'] if asks else ()),
                               f.dx_review('D2', 'K92.2')],
            questions=[{'id': 'C1', 'question': 'Is bleeding from the diverticula documented?', 'affects': ['D1']}]
            if asks else ())

    def coded(self, status):
        self.check.side_effect = lists_with({'K57.3': 'header'})  # synthetic: K57.3 a header, every other code valid
        with CHECKER:
            enc, rev = self.document()
            round_, fake = self.code(enc, rev, self.READER, self.checker(status))
        return round_, fake

    def test_a_correction_its_review_marks_needs_answer_is_not_adopted(self):
        round_, fake = self.coded('needs_answer')
        self.assertIn(FACTS, self.texts(fake)[1][2])  # ICD10 'checker': the checker was told the list's facts
        # the one lookup of the codes listed; no lookup asks the proposed code (F: a second, 'D1 correction')
        self.assertEqual([lookup['lines'] for lookup in round_.diagnosis_reference['lookups']],
                         [{'D1': 'K57.3', 'D2': 'K92.2'}])
        d1 = round_.diagnoses[0]
        self.assertEqual((d1['line'], d1['code'], d1.get('listed_code'), d1['status'], d1.get('studio_reason')),
                         ('D1', 'K57.3', None, 'needs_review', None))
        self.assertEqual(d1['reference'], fact('K57.3', 'header'))
        self.assertEqual(d1['second_check']['correct_code'], 'K57.30')  # the second check as read, beside the line
        (question,) = round_.questions
        self.assertEqual((question['lines'], question['codes']), (['D1'], ['K57.3']))

    def test_the_control_the_same_correction_marked_ready_is_adopted(self):
        round_, _fake = self.coded('ready')
        self.assertEqual([lookup['lines'] for lookup in round_.diagnosis_reference['lookups']],
                         [{'D1': 'K57.3', 'D2': 'K92.2'}, {'D1 correction': 'K57.30'}])
        d1 = round_.diagnoses[0]
        self.assertEqual((d1['code'], d1.get('listed_code'), d1['status'], d1.get('studio_reason')),
                         ('K57.30', 'K57.3', 'needs_review', fable_result.LIST_CORRECTED.format(listed='K57.3')))
        self.assertEqual(d1['reference'], fact('K57.30'))
        self.assertEqual(round_.questions, [])

    def coded_review(self, review, questions=()):
        """The round above with D1's review ``review`` and the checker's ``questions``: (the round, the fake)."""
        self.check.side_effect = lists_with({'K57.3': 'header'})  # synthetic: K57.3 a header, every other code valid
        checker = f.checker_result([r.review('L1', '45385')], diagnosis_reviews=[review, f.dx_review('D2', 'K92.2')],
                                   questions=list(questions))
        with CHECKER:
            enc, rev = self.document()
            return self.code(enc, rev, self.READER, checker)

    def test_a_correction_whose_review_asks_is_not_adopted_though_it_says_ready(self):
        # D-R32-5 (b) as amended by the merged fix's refutation round 2 (F-r2-0-1): a review that writes a question, or a
        # reference to one, on itself says its code depends on a question still open, so its correction is a code the
        # second check did not decide, whatever its correct_status says. Marked ready, the line keeps the code listed,
        # no lookup asks the proposed code, and the question is asked as written. The merged fix at 813e11707 adopted
        # K57.30 in each case: the child shown as the second check's code, approve and reject offered while it was open
        text = 'Is bleeding from the diverticula documented?'
        ready = f.dx_review('D1', 'K57.3', 'disagree', correct_code='K57.30',
                            reason='The code listed is a category, not a code.')
        cases = (("question_ids naming the checker's question about D1", {'question_ids': ['C1']},
                  [{'id': 'C1', 'question': text, 'affects': ['D1']}], [(['D1'], ['K57.3'])]),
                 ('its own question text', {'question': text}, [], []),  # asked only by the fallback, as today
                 ('a question object with an id in its question_ids',
                  {'question_ids': [{'id': 'C1', 'question': text}]}, [], [(['D1'], ['K57.3'])]))
        for name, change, questions, asked in cases:
            with self.subTest(review=name):
                round_, _fake = self.coded_review({**ready, **change}, questions)
                self.assertEqual([lookup['lines'] for lookup in round_.diagnosis_reference['lookups']],
                                 [{'D1': 'K57.3', 'D2': 'K92.2'}])  # 813e11707: a second lookup, 'D1 correction'
                d1 = round_.diagnoses[0]
                self.assertEqual((d1['code'], d1.get('listed_code'), d1['status'], d1.get('studio_reason')),
                                 ('K57.3', None, 'needs_review', None))
                self.assertEqual(d1['reference'], fact('K57.3', 'header'))
                self.assertEqual((d1['second_check']['correct_code'], d1['second_check']['correct_status']),
                                 ('K57.30', 'ready'))  # the second check as read, beside the line
                self.assertEqual([(question['lines'], question['codes']) for question in round_.questions], asked)


class AskedLineCorrectionTests(DiagnosisJobCase):
    """D-R32-5 (b) as amended by the final fix's refutation (the lead's D519): "a correction is never adopted on a line
    the round asks about". With ICD10 'checker' the checker is told D1's code is a category header, and its review of D1
    names a valid code under it as correct_code with correct_status ready, asking nothing on itself; while the round
    asks about D1 - a question naming it by its affects (the reader's, the checker's) or naming the code it lists, D1's
    own question_ids naming a question (one about D1, or one about no line, which D1's id names), a question of the
    round naming no line (the reader's, or the checker's named by nothing), a question object with an id and blank text
    written on the review beside the checker's question about D1, D1's own reference naming no question (an id no
    question carries, an item of question_ids naming nothing, a question in a shape no question has) - D1 keeps the
    code listed, with no listed_code and no CPT Studio sentence, and no lookup asks the proposed code. d6a87b0cb adopted
    it in every case: the child shown as the line's code, approve and reject offered while the question that decides
    it was open (the final refutation's V7). The controls: nothing asks, or a question names D2 only - D1 takes the
    correction as before, and D2 is held. Synthetic states only: no state here is the lists' word on a real code."""

    TEXT = 'Is bleeding from the diverticula documented?'
    FIX = f.dx_review('D1', 'K57.3', 'disagree', correct_code='K57.30',
                      reason='The code listed is a category, not a code.')

    def coded(self, d1=None, questions=(), review=None, checker_questions=()):
        """The round with ICD10 'checker': L1 45385 pointing at D1 and D2; D1 (``d1``: K57.3 ready by default) and D2
        K92.2; the reader's ``questions``; D1's review ``review`` (FIX by default), D2's agreeing; the checker's
        ``checker_questions``."""
        self.check.side_effect = lists_with({'K57.3': 'header'})  # synthetic: K57.3 a header, every other code valid
        reader = f.reader_result([f.pointed(f.code('45385'), 'D1', 'D2')],
                                 diagnoses=[d1 or f.diagnosis('K57.3'), f.diagnosis('K92.2')],
                                 questions=list(questions))
        checker = f.checker_result([r.review('L1', '45385')],
                                   diagnosis_reviews=[review or self.FIX, f.dx_review('D2', 'K92.2')],
                                   questions=list(checker_questions))
        with CHECKER:
            enc, rev = self.document()
            round_, _fake = self.code(enc, rev, reader, checker)
        return round_

    def test_a_correction_on_a_line_the_round_asks_about_is_not_adopted(self):
        about = {'id': 'Q1', 'question': self.TEXT, 'affects': ['D1']}
        waits = f.diagnosis('K57.3', 'needs_answer', question_ids=['Q1'])
        cases = (
            ("the reader's question naming D1 by its affects", {'questions': [about]}),
            ("the checker's question naming D1 by its affects", {'checker_questions': [{**about, 'id': 'C1'}]}),
            ('a question naming the code D1 lists', {'questions': [{**about, 'affects': ['K57.3']}]}),
            ("D1 needs_answer, its question_ids naming the reader's question about it",
             {'d1': waits, 'questions': [about]}),
            ("D1 needs_answer, its question_ids naming a question that names no line by itself",
             {'d1': waits, 'questions': [{**about, 'affects': []}]}),
            ("the reader's question naming no line", {'questions': [{**about, 'affects': []}]}),
            ("the checker's question naming no line, named by nothing",
             {'checker_questions': [{**about, 'id': 'C1', 'affects': []}]}),
            ("a question object with an id and blank text on its review, beside the checker's question about D1",
             {'review': {**self.FIX, 'question': {'id': 'C1', 'question': ''}},
              'checker_questions': [{**about, 'id': 'C1'}]}),
            ("D1's question_ids naming an id no question carries",
             {'d1': f.diagnosis('K57.3', 'needs_answer', question_ids=['Q9'])}),
            ("D1's question_ids holding an item that names nothing",
             {'d1': f.diagnosis('K57.3', 'needs_answer', question_ids=[{'text': 'Which one?'}])}),
            ("D1's question in a shape no question has",
             {'d1': {**f.diagnosis('K57.3', 'needs_answer'), 'question': 5}}))
        for name, kwargs in cases:
            with self.subTest(asks=name):
                round_ = self.coded(**kwargs)
                self.assertEqual([lookup['lines'] for lookup in round_.diagnosis_reference['lookups']],
                                 [{'D1': 'K57.3', 'D2': 'K92.2'}])  # d6a87b0cb: a second lookup, 'D1 correction'
                d1 = round_.diagnoses[0]
                self.assertEqual((d1['line'], d1['code'], d1.get('listed_code'), d1['status'], d1.get('studio_reason')),
                                 ('D1', 'K57.3', None, 'needs_review', None))
                self.assertEqual(d1['reference'], fact('K57.3', 'header'))
                self.assertEqual((d1['second_check']['correct_code'], d1['second_check']['correct_status']),
                                 ('K57.30', 'ready'))  # the second check as read, beside the line

    def test_the_controls_a_correction_on_a_line_the_round_does_not_ask_about_is_adopted(self):
        for name, kwargs, d2 in (
                ('nothing asks', {}, ('ready', None)),
                ('a question names D2 only', {'questions': [{'id': 'Q1', 'question': self.TEXT, 'affects': ['D2']}]},
                 ('needs_review', fable_result.HELD_WHILE_AGREEING))):
            with self.subTest(round=name):
                round_ = self.coded(**kwargs)
                self.assertEqual([lookup['lines'] for lookup in round_.diagnosis_reference['lookups']],
                                 [{'D1': 'K57.3', 'D2': 'K92.2'}, {'D1 correction': 'K57.30'}])
                d1, second = round_.diagnoses
                self.assertEqual((d1['code'], d1.get('listed_code'), d1['status'], d1.get('studio_reason')),
                                 ('K57.30', 'K57.3', 'needs_review',
                                  fable_result.LIST_CORRECTED.format(listed='K57.3')))
                self.assertEqual(d1['reference'], fact('K57.30'))
                self.assertEqual((second['status'], second.get('studio_reason')), d2)


class CorrectionCensusTests(SimpleTestCase):
    """D-R32-5 (b) over STATES x STATES x correct_status: the second check's code is adopted exactly where the line's
    state is a rejection, the correction's is a confirmation and its status ready (D-R32-5 (b) as amended by the
    merged fix's refutation round 1, F-r1-0-0: a correction marked needs_answer is a code the second check did not
    decide, never adopted; it was ready or needs_answer) - a code the list
    accepts is never replaced, and no undetermined state swaps anything; and nothing is adopted on unread sections, with
    an unplaced review, with divided corrections, an agreeing review or none, one review of two not ready (round 2,
    F-r2-1-3), when the correction is already a line, or when a review of the line writes a question, or a reference to
    one, on itself (as amended by round 2, F-r2-0-1) - any one review of two, first or last (the final fix's refutation).
    The mutants it exists to catch (BUILD.md; refutation round 2, L-r2-2-7 and L-r2-1-0): adopting whatever the line's
    state, adopting on an unread round, a diagnosis review placed on an E line, an adopted line's reviews placed by the
    code it now carries."""

    def rows(self, state='not_icd10cm'):
        return [r.diagnosis_row('D1', 'K63.5', 'needs_review', agrees=False, reference=r.synthetic_fact('K63.5', state)),
                r.diagnosis_row('D2', 'K57.30', 'ready', reference=r.synthetic_fact('K57.30'))]

    @staticmethod
    def checker(*reviews):
        return f.checker_result([], diagnosis_reviews=[*reviews, f.dx_review('D2', 'K57.30')])

    def adopted(self, rows, checker, corrections, sections_read=True, asked_about=()):
        return fable_result.checked_diagnoses(rows, checker, corrections, sections_read=sections_read,
                                              asked_about=asked_about)[0]['code']

    def test_adoption_happens_exactly_where_the_rule_says(self):
        from studio.reference import icd10cm
        adopted_cases = 0
        corrections = {state: r.synthetic_fact('K63.4', state) for state in icd10cm.STATES}
        corrections['date_unknown, valid in every release'] = dated_fact('K63.4', ['valid', 'valid'])
        for line_state in icd10cm.STATES:
            for correction_state, correction in corrections.items():
                for status in ('ready', 'needs_answer', 'not_supported', None):
                    review = f.dx_review('D1', 'K63.5', 'disagree', correct_code='K63.4', status=status)
                    candidates = fable_result.diagnosis_corrections(self.rows(line_state), self.checker(review),
                                                                    sections_read=True, asked_about=[])
                    code = self.adopted(self.rows(line_state), self.checker(review), {'D1': correction})
                    want = (line_state in ('header', 'not_in_release', 'not_icd10cm', 'not_a_shape')
                            and correction_state in ('valid', 'date_unknown, valid in every release')
                            and status == 'ready')  # F-r1-0-0: it was ('ready', 'needs_answer')
                    with self.subTest(line=line_state, correction=correction_state, status=status):
                        self.assertEqual(code, 'K63.4' if want else 'K63.5')
                        # only a rejected line with a disagreeing review of the right status is ever looked up
                        self.assertEqual(candidates, {'D1': 'K63.4'} if (
                            line_state in ('header', 'not_in_release', 'not_icd10cm', 'not_a_shape')
                            and status == 'ready') else {})
                    adopted_cases += want
        self.assertEqual(adopted_cases, 4 * 2)  # 4 rejections x 2 confirmations x ready (it was 4 * 2 * 2)

    def test_nothing_is_adopted_outside_the_rule(self):
        disagree = f.dx_review('D1', 'K63.5', 'disagree', correct_code='K63.4')
        confirmed = {'D1': r.synthetic_fact('K63.4')}
        cases = {
            'the sections unread': (self.rows(), self.checker(disagree), False),
            'an unplaced diagnosis review': (self.rows(), self.checker(disagree, f.dx_review('D9', 'K63.5')), True),
            'a review that cannot be read': (self.rows(), self.checker(disagree, 'not an object'), True),
            # a diagnosis review naming an E line, with that line's code, is unplaced too: the combination places a
            # diagnosis review only on a D line (D-X-52), so the round adopts nothing (refutation round 2, L-r2-2-7)
            'a review naming an E line, holding its code': (
                self.rows() + [r.diagnosis_row('E1', 'K21.9', 'needs_review', listed_by='checker')],
                self.checker(disagree, f.dx_review('E1', 'K21.9')), True),
            'divided corrections': (self.rows(), self.checker(disagree, f.dx_review(
                'D1', 'K63.5', 'disagree', correct_code='K63.3')), True),
            'one review agreeing': (self.rows(), self.checker(disagree, f.dx_review('D1', 'K63.5')), True),
            # every review of the line says ready, not one of them: two reviews naming one and the same correction, one
            # marked needs_answer - first, then last (the merged fix's refutation round 2, F-r2-1-3: a rule reading the
            # first review's status, the last's, or any one's adopted here)
            'a second review marking the correction needs_answer': (
                self.rows(), self.checker(disagree, {**disagree, 'correct_status': 'needs_answer'}), True),
            'a first review marking the correction needs_answer': (
                self.rows(), self.checker({**disagree, 'correct_status': 'needs_answer'}, disagree), True),
            'an unclear verdict': (self.rows(), self.checker({**disagree, 'verdict': 'Disagree'}), True),
            # a review marked ready that writes a question, or a reference to one, on itself: its code depends on a
            # question still open (the merged fix's refutation round 2, F-r2-0-1) - an id, its own text, a question
            # object, an item of question_ids naming nothing, a question in a shape no question has
            'the review naming a question by its id': (
                self.rows(), self.checker({**disagree, 'question_ids': ['C1']}), True),
            'the review writing its own question': (
                self.rows(), self.checker({**disagree, 'question': 'Is it confirmed?'}), True),
            'the review writing a question object': (
                self.rows(), self.checker({**disagree, 'question_ids': [{'question': 'Is it confirmed?'}]}), True),
            "the review's item of question_ids naming nothing": (
                self.rows(), self.checker({**disagree, 'question_ids': [{'text': 'Is it confirmed?'}]}), True),
            "the review's question in a shape no question has": (
                self.rows(), self.checker({**disagree, 'question': 5}), True),
            # every review of the line writes no question, or reference to one, on itself - not one of them: two
            # reviews naming one and the same correction marked ready, one naming C1 by its id - second, then first
            # (the final fix's refutation: a rule reading the first review's references only, or the last's, adopted
            # here and passed every other test)
            'a second review naming a question by its id': (
                self.rows(), self.checker(disagree, {**disagree, 'question_ids': ['C1']}), True),
            'a first review naming a question by its id': (
                self.rows(), self.checker({**disagree, 'question_ids': ['C1']}, disagree), True),
            'no review': (self.rows(), self.checker(), True),
            # a fact the list's reading cannot classify is undetermined, never a rejection, whatever a review proposes
            # (refutation round 1, L-r1-2-7: each with a disagreeing review and a confirmed correction)
            'a state no reading classifies': (self.rows('a state never classified'), self.checker(disagree), True),
            'no fact': ([{**self.rows()[0], 'reference': None}, self.rows()[1]], self.checker(disagree), True),
            'a fact with no state': ([{**self.rows()[0], 'reference': {'written': 'K63.5'}}, self.rows()[1]],
                                     self.checker(disagree), True),
            'no correct_code': (self.rows(), self.checker({**disagree, 'correct_code': None}), True),
            'the line code named again': (self.rows(), self.checker({**disagree, 'correct_code': 'K635'}), True),
            'the correction already an E line': (
                self.rows() + [r.diagnosis_row('E1', 'K63.4', 'needs_review', listed_by='checker')],
                self.checker(disagree), True),
            'the correction already another D line': (
                [*self.rows(), r.diagnosis_row('D3', 'K63.4', 'ready', reference=r.synthetic_fact('K63.4'))],
                f.checker_result([], diagnosis_reviews=[disagree, f.dx_review('D2', 'K57.30'),
                                                        f.dx_review('D3', 'K63.4')]), True),
            'the correction proposed for two lines': (
                [*self.rows(), r.diagnosis_row('D3', 'K63.3', 'needs_review', agrees=False,
                                               reference=r.synthetic_fact('K63.3', 'header'))],
                f.checker_result([], diagnosis_reviews=[disagree, f.dx_review('D2', 'K57.30'), f.dx_review(
                    'D3', 'K63.3', 'disagree', correct_code='K63.4')]), True)}
        for name, (rows, checker, sections_read) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(fable_result.diagnosis_corrections(rows, checker, sections_read=sections_read,
                                                                    asked_about=[]), {})
                self.assertEqual(self.adopted(rows, checker, confirmed, sections_read), 'K63.5')
        # the control: the same round as the cases, within the rule
        self.assertEqual(self.adopted(self.rows(), self.checker(disagree), confirmed), 'K63.4')
        # and a review whose question_ids name nothing - written empty, a null or a blank item - or whose question is
        # blank asks nothing: the correction is adopted as before (F-r2-0-1's controls)
        for change in ({'question_ids': []}, {'question_ids': [None]}, {'question_ids': ['']}, {'question': ' '}):
            with self.subTest(control=change):
                self.assertEqual(self.adopted(self.rows(), self.checker({**disagree, **change}), confirmed), 'K63.4')
        # a fact for another code than the one proposed adopts nothing
        self.assertEqual(self.adopted(self.rows(), self.checker(disagree), {'D1': r.synthetic_fact('K63.3')}), 'K63.5')

    def test_an_adopted_line_keeps_its_reviews_placed_by_the_code_it_listed(self):
        # D-R32-5 (b) as amended by refutation round 2 (L-r2-1-0): every review of an adopted line names the code the
        # line listed - adoption needs each placed - so the stored rows place it by listed_code, never by the second
        # check's code the line now carries: no review of it reads as a comment tied to no line
        disagree = f.dx_review('D1', 'K63.5', 'disagree', correct_code='K63.4')
        checked = fable_result.checked_diagnoses(self.rows(), self.checker(disagree), {'D1': r.synthetic_fact('K63.4')},
                                                 sections_read=True, asked_about=[])
        self.assertEqual((checked[0]['code'], checked[0]['listed_code']), ('K63.4', 'K63.5'))
        self.assertEqual(fable_result.unplaced_diagnosis_reviews(checked, self.checker(disagree)), [])
        # what stays unplaced, as release 3 placed it: a review naming the adopted line by the correction (the
        # combination never placed one there: the line listed another code), one naming another code on a line that
        # took none, and one naming no line
        stray = [f.dx_review('D1', 'K63.4'), f.dx_review('D2', 'K57.31'), f.dx_review('D9', 'K63.5')]
        self.assertEqual([item['number'] for item in fable_result.unplaced_diagnosis_reviews(
            checked, f.checker_result([], diagnosis_reviews=[disagree, f.dx_review('D2', 'K57.30'), *stray]))],
            [3, 4, 5])
        # a row's listed_code that is no text places nothing by it: the row's code, as release 3 reads it
        rows = [{**checked[0], 'listed_code': None}, checked[1]]
        self.assertEqual([item['number'] for item in fable_result.unplaced_diagnosis_reviews(
            rows, self.checker(disagree))], [1])

    def test_nothing_is_adopted_on_a_line_the_round_asks_about(self):
        # D-R32-5 (b) as amended by the final fix's refutation (the lead's D519): "a correction is never adopted on a
        # line the round asks about" - a line among asked_about (combine's: the lines its asks() holds) is named for no
        # correction and keeps the code listed, whatever else is asked about; the line is taken off only by its own
        # label; and a caller that gives no list of the lines asked about adopts nothing (fail closed)
        disagree = f.dx_review('D1', 'K63.5', 'disagree', correct_code='K63.4')
        confirmed = {'D1': r.synthetic_fact('K63.4')}
        for asked_about in (['D1'], ['L1', 'D1', 'D2'], ('D1',), {'D1'}, frozenset({'D1', 'D2'})):
            with self.subTest(asked_about=asked_about):
                self.assertEqual(fable_result.diagnosis_corrections(self.rows(), self.checker(disagree),
                                                                    sections_read=True, asked_about=asked_about), {})
                self.assertEqual(self.adopted(self.rows(), self.checker(disagree), confirmed, asked_about=asked_about),
                                 'K63.5')
        # the controls: the round asks about other lines, or about none - D1 takes the correction, as before
        for asked_about in ([], (), ['D2'], ['L1', 'D2'], ['E1'], [None, 5, ['D1']]):
            with self.subTest(control=asked_about):
                self.assertEqual(fable_result.diagnosis_corrections(self.rows(), self.checker(disagree),
                                                                    sections_read=True, asked_about=asked_about),
                                 {'D1': 'K63.4'})
                self.assertEqual(self.adopted(self.rows(), self.checker(disagree), confirmed, asked_about=asked_about),
                                 'K63.4')
        # no list of the lines asked about: nothing named, nothing adopted
        for asked_about in (None, 'D1', 'D2', 5, {'D1': True}):
            with self.subTest(given=asked_about):
                self.assertEqual(fable_result.diagnosis_corrections(self.rows(), self.checker(disagree),
                                                                    sections_read=True, asked_about=asked_about), {})
                self.assertEqual(self.adopted(self.rows(), self.checker(disagree), confirmed, asked_about=asked_about),
                                 'K63.5')
