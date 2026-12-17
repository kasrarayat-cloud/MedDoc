"""Ruling R1 (the owner's D960; the anesthesia build plan's S1): the anesthesia mode a round is made with.

A round made in an anesthesia workspace with ICD-10 on keeps context['anesthesia_mode'] = 'anesthesia@1' (studio.jobs.
context_snapshot, from studio.features.anesthesia_for asked in modes_for), and is coded by it - jobs.round_anesthesia
reads it from the round alone - never by the live workspace or the settings: only a new round takes the mode in force.
A round made with ICD-10 off, outside the features' scope, or in any other category never carries the key, so its
context is as before. In S1 an anesthesia round is sent exactly the requests a gastroenterology round is sent (the
anesthesia texts are S2's), and the snapshot costs no statement more. Through the shipped job path with the shared fake
coder, the official lists stood in for at jobs' four seams as tests/test_r3_dx_job.py stands them in. The anesthesia
category is made here as provisioning makes it ('anesthesia', 'Anesthesia', 'fable-coding@1'). Synthetic data only;
nothing is sent."""
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext

from studio import jobs, models
from studio.fable import client as fable_client
from studio.fable import prompts
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_r3_dx_job import facts_text, lists_answer, not_checked_answer

Round = models.CodingRound
# the context's key - not the category's slug (S1's refutation, F2) - and the mode a new round is made with (ruling R1)
KEY, MODE = 'anesthesia_mode', 'anesthesia@1'
ALL_ON = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',))
ALL_CHECKER = override_settings(ICD10='checker', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',))
LISTED_ON = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('anesthesia',))
ALL_OFF = override_settings(ICD10='off', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',))
GI_ONLY_ON = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))
RELEASE_2_KEYS = {'service_date', 'insurance', 'answers'}


def anesthesia_workspace(name='Synthetic anesthesia group'):
    """A practice of the anesthesia category, the category made as provisioning makes it."""
    category, _ = models.Category.objects.get_or_create(
        slug='anesthesia', defaults={'name': 'Anesthesia', 'profiles_version': 'fable-coding@1'})
    return models.Workspace.objects.create(name=name, category=category)


class ModeCase(TestCase):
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
        for name, effect in (('_icd10_check', lists_answer), ('_icd10_not_checked', not_checked_answer),
                             ('_icd10_installed', lambda: True), ('_icd10_facts', facts_text)):
            patcher = mock.patch.object(jobs, name, side_effect=effect)
            self.addCleanup(patcher.stop)
            patcher.start()
        self.ws = anesthesia_workspace()
        self.user = f.member(self.ws)

    def document(self, ws=None):
        """A new document of ``ws`` (the anesthesia practice by default): (the encounter, its revision, its member)."""
        ws = ws or self.ws
        user = self.user if ws.pk == self.ws.pk else f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-10-05', insurance='medicare')
        return enc, f.upload(enc, user), user

    @staticmethod
    def made(enc, rev, user, trigger=Round.UPLOAD):
        """A new round of ``enc``, queued with its context as it is now (jobs.start_round)."""
        return jobs.start_round(enc, rev, trigger, user)

    def code_job(self, round_):
        """Run the queued job of ``round_`` with a fake coder answering the texts its own ICD-10 mode sends: (the round
        read again, done; the fake)."""
        dx = jobs.round_icd10(round_) is not None
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_DX) if dx else r.reader_message(r.READER)),
                           checker=f.succeeded(r.dx_checker_message(r.CHECKER_DX) if dx
                                               else r.checker_message(r.CHECKER)))
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.DONE)
        return round_, fake

    def coded(self, ws=None):
        """Round 1 of a new document of ``ws``, made and run under the settings in force."""
        enc, rev, user = self.document(ws)
        return self.code_job(self.made(enc, rev, user))


class MarkedWithIcd10OnTests(ModeCase):
    def test_a_round_made_in_an_anesthesia_workspace_with_icd10_on_is_marked_and_with_it_off_is_not(self):
        for override, icd10 in ((ALL_ON, 'on'), (ALL_CHECKER, 'checker'), (LISTED_ON, 'on')):
            with self.subTest(settings=override.options), override:
                round_, _fake = self.coded()
                self.assertEqual((round_.context.get('icd10'), round_.context.get(KEY)), (icd10, MODE))
                self.assertEqual(jobs.round_anesthesia(round_), MODE)
        # the control, the same practice: ICD-10 off, or the practice outside the features' scope - no mark, and the
        # context release 2's exactly
        for override in (ALL_OFF, GI_ONLY_ON):
            with self.subTest(settings=override.options), override:
                round_, _fake = self.coded()
                self.assertNotIn(KEY, round_.context)
                self.assertEqual(set(round_.context), RELEASE_2_KEYS)
                self.assertIsNone(jobs.round_anesthesia(round_))

    @ALL_CHECKER
    def test_no_other_category_is_ever_marked(self):
        added = models.Category.objects.create(slug='cardiology', name='Synthetic cardiology',
                                               profiles_version='synthetic@1')
        others = [f.workspace(f'Synthetic {slug} practice', slug=slug)
                  for slug in (f.GI, f.NEUROSURGERY, f.ORTHOPEDICS, f.VEIN, f.BARIATRICS)]
        others += [f.workspace('Synthetic practice'), models.Workspace.objects.create(name='Synthetic cardiology',
                                                                                     category=added)]
        for ws in others:
            with self.subTest(category=ws.category.slug):
                round_, _fake = self.coded(ws)
                self.assertEqual(round_.context.get('icd10'), 'checker')
                self.assertNotIn(KEY, round_.context)
                self.assertIsNone(jobs.round_anesthesia(round_))


class NewRoundsOnlyTests(ModeCase):
    def test_the_mode_is_fixed_when_the_round_is_made_not_when_it_is_run(self):
        # made with ICD-10 on, run after it went off: marked, and coded with the DX texts it was made for
        enc, rev, user = self.document()
        with ALL_ON:
            queued = self.made(enc, rev, user)
        with ALL_OFF:
            round_, fake = self.code_job(queued)
        self.assertEqual((round_.context.get(KEY), jobs.round_anesthesia(round_)), (MODE, MODE))
        self.assertEqual([request.params['system'] for _role, request in fake.calls],
                         [prompts.READER_SYSTEM_DX, prompts.CHECKER_SYSTEM_DX])
        # made with ICD-10 off, run after it went on: never marked
        enc, rev, user = self.document()
        with ALL_OFF:
            queued = self.made(enc, rev, user)
        with ALL_ON:
            round_, fake = self.code_job(queued)
        self.assertNotIn(KEY, round_.context)
        self.assertIsNone(jobs.round_anesthesia(round_))
        self.assertEqual([request.params['system'] for _role, request in fake.calls],
                         [prompts.READER_SYSTEM, prompts.CHECKER_SYSTEM])

    def test_only_a_new_round_takes_the_mode_in_force(self):
        enc, rev, user = self.document()
        with ALL_OFF:
            first, _ = self.code_job(self.made(enc, rev, user))
        with ALL_ON:
            second, _ = self.code_job(self.made(enc, rev, user, Round.RETRY))
            first.refresh_from_db()
            self.assertIsNone(jobs.round_anesthesia(first))  # the round made before keeps what it was made with
            self.assertNotIn(KEY, first.context)
        self.assertEqual((second.number, second.context.get(KEY), jobs.round_anesthesia(second)), (2, MODE, MODE))
        with ALL_OFF:
            third, _ = self.code_job(self.made(enc, rev, user, Round.RETRY))
            second.refresh_from_db()
            self.assertEqual(jobs.round_anesthesia(second), MODE)  # and keeps it after the switch went off
        self.assertEqual(third.number, 3)
        self.assertNotIn(KEY, third.context)
        self.assertIsNone(jobs.round_anesthesia(third))


class TodaysRequestsTests(ModeCase):
    def test_an_anesthesia_round_is_sent_what_a_gastroenterology_round_is_sent(self):
        # S1: the mark is recorded and nothing reads it on the coding path - the same document of the two practices is
        # sent byte-identical requests, with ICD-10 off, on and checker
        gi = f.workspace('Synthetic digestive care', slug=f.GI)
        for override in (ALL_OFF, ALL_ON, ALL_CHECKER):
            with self.subTest(settings=override.options), override:
                sent = {}
                for name, ws in (('anesthesia', self.ws), ('gi', gi)):
                    round_, fake = self.coded(ws)
                    sent[name] = [(role, request.sha256) for role, request in fake.calls]
                self.assertEqual([role for role, _sha in sent['gi']], ['reader', 'checker'])
                self.assertEqual(sent['anesthesia'], sent['gi'])


class SnapshotStatementTests(ModeCase):
    def test_the_snapshot_costs_no_statement_more(self):
        enc, _rev, _user = self.document()
        statements = {}
        for name, override in (('off', ALL_OFF), ('on', ALL_ON)):
            with override, CaptureQueriesContext(connection) as queries:
                snapshot = jobs.context_snapshot(enc)
            statements[name] = [query['sql'] for query in queries if 'SAVEPOINT' not in query['sql']]
            self.assertEqual(snapshot.get(KEY), MODE if name == 'on' else None)
        self.assertEqual(statements['on'], statements['off'])  # the mark read from the one read of the workspace
        gi = f.workspace('Synthetic digestive care', slug=f.GI)
        gi_enc = f.encounter(gi, f.member(gi), service_date='2026-10-05', insurance='medicare')
        with ALL_ON, CaptureQueriesContext(connection) as queries:
            self.assertNotIn(KEY, jobs.context_snapshot(gi_enc))
        self.assertEqual(len([query for query in queries if 'SAVEPOINT' not in query['sql']]), len(statements['on']))


class RoundAnesthesiaTests(SimpleTestCase):
    def test_the_round_s_own_context_alone_decides(self):
        cases = (
            ({'icd10': 'on', KEY: MODE}, MODE),
            ({'icd10': 'checker', KEY: MODE}, MODE),
            ({KEY: MODE}, None),  # no ICD-10 mode: coded as release 2 codes it
            ({'icd10': 'off', KEY: MODE}, None),
            ({'icd10': 'on', KEY: 'anesthesia@2'}, None),  # a mode this revision does not code
            ({'icd10': 'on', KEY: 'Anesthesia@1'}, None),
            ({'icd10': 'on', KEY: True}, None),
            ({'icd10': 'on', KEY: ['anesthesia@1']}, None),
            ({'icd10': 'on'}, None),
            ({}, None),
            (None, None),
            ('anesthesia@1', None),
        )
        for context, expected in cases:
            with self.subTest(context=context):
                self.assertEqual(jobs.round_anesthesia(SimpleNamespace(context=context)), expected)
        self.assertEqual((jobs.ANESTHESIA_KEY, jobs.ANESTHESIA_MODE, jobs.ANESTHESIA_MODES), (KEY, MODE, (MODE,)))
