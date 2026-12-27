"""Release 3 in every workspace category (the owner's D459, 2026-11-28: ICD-10 and the answer agent work for every
medical category the app has or adds, not for gastroenterology alone; the lead's D-X-92).

With ICD10 'checker' and the scope ('all',) - as ops/install.py installs them from release 3.2 (D-R32-7; release 3
installed ICD10 'on', D-X-90, D-X-92: the merged fix's refutation round 1, F-r1-3-0) - and AUTO_ANSWER 'show' -
the answer step on, as a reviewed change would turn it on (FEATURES-SPEC 9.9; release 3 installs it 'off', D-X-140) - a
document of a neurosurgery practice, of an orthopedic-surgery practice, of a vascular-surgery (vein) and of a
bariatrics (weight loss) practice (the owner's D558, 2026-12-03), of an ophthalmology (eyes) practice (the owner's
D1120, 2026-12-18), of an anesthesia practice (his D960, 2026-12-16), and of a practice whose category was added
later (its slug in no list: settings.SPECIALTY_SLUGS, provision.SPECIALTIES) is coded through the shipped job path
(jobs.start_round, then jobs.run_job of the claimed job) with lane C's fake coder (tests.support.coding.FakeCoder,
D-X-55, which records every send by its role): the reader and the checker are sent the ICD-10 texts, the round is coded
in the mode 'checker' - ICD-10 on, the checker alone told the official lists' facts, the one thing 'checker' changes
(studio/jobs.py) - and stores its diagnoses, each with the official lists' fact beside it; the answer step runs: the
finder and the answer checker are asked, the found answer, its passage located on its page, accepted; and the page
shows both (GET /api/encounters/<id>, through the real studio.features.for_workspace). The control is the scope gate
itself: the same documents under a scope of gastroenterology alone are coded and shown as release 2 codes and shows
them in each of those practices, while a gastroenterology practice's are coded with both - so the cases above can only
pass because the scope is every category. But for the answer step in an anesthesia practice: S2's third clinical
re-attack (R3-CLIN-2; the lead's D1057) turns it off there whatever AUTO_ANSWER says, the direction facts being only
ever the office's answers - so an anesthesia practice's document is coded with ICD-10 (the anesthesia texts) and shown
its diagnoses, and nothing is searched (its test amended on purpose).

The official lists are stood in for at the four seams studio.jobs names for them, as tests/test_r3_dx_job.py stands
them in (lane R's shapes, tests.support.rounds.synthetic_fact): no category is read there, and nothing here depends on
which releases are installed. Synthetic documents only; nothing reaches the network."""
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import Client, TestCase, override_settings

from studio import features, jobs, models
from studio.fable import client as fable_client
from studio.fable import prompts
from studio.management.commands import provision
from tests.support import coding as f
from tests.support import rounds as r

Round, Found = models.CodingRound, models.FoundAnswer
# Both features on in every category: ICD-10 and the scope as release 3.2 installs them (ops/install.py; D-R32-7 -
# release 3 installed ICD10 'on', D-X-90, D-X-92; the merged fix's refutation round 1, F-r1-3-0),
# the answer step showing as a reviewed change would turn it on (release 3 installs it 'off', D-X-140); and the gate's
# own control: gastroenterology alone
EVERY = override_settings(ICD10='checker', AUTO_ANSWER='show', FEATURE_SPECIALTIES=('all',))
GI_ONLY = override_settings(ICD10='checker', AUTO_ANSWER='show', FEATURE_SPECIALTIES=('gastroenterology',))
ADDED = 'cardiology'  # a category added later: no specialty of today's, in no list
Q1 = 'Was a biopsy taken from a separate site?'  # tests.support.rounds.READER_DX's one question, q1
DIAGNOSES = [('D1', 'Z12.11'), ('D2', 'K63.5'), ('E1', 'K57.30')]  # READER_DX's two and CHECKER_DX's missed one


def lists_answer(codes, service_date):
    """check_codes in lane R's shape: every code 'valid' in a synthetic release, on the date asked for."""
    day = service_date.isoformat() if service_date else None
    return {code: r.synthetic_fact(code, 'valid', date=day) for code in codes}


def not_checked_answer(codes, service_date):
    """not_checked in lane R's shape."""
    day = service_date.isoformat() if service_date else None
    return {code: r.synthetic_fact(code, 'not_checked', date=day) for code in codes}


class EveryCategoryTests(TestCase):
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
                             ('_icd10_installed', lambda: True), ('_icd10_facts', lambda labelled: 'SYNTHETIC FACTS')):
            patcher = mock.patch.object(jobs, name, side_effect=effect)
            self.addCleanup(patcher.stop)
            patcher.start()

    @staticmethod
    def practice(slug):
        """A practice of the category ``slug``: a specialty's as provisioning makes it, or one added later, made as a
        provisioning change would make its category (a slug, a name, a profiles_version label)."""
        if slug in provision.SPECIALTIES:
            return f.workspace(f'Synthetic {slug} practice', slug=slug)
        category = models.Category.objects.create(slug=slug, name=f'Synthetic {slug}', profiles_version='synthetic@1')
        return models.Workspace.objects.create(name=f'Synthetic {slug} practice', category=category)

    def code(self, ws):
        """Round 1 of a new document of ``ws``, uploaded by a reviewer and coded through the shipped job path with a fake
        coder that answers every role - an anesthesia practice's reader and checker with each line's block (ruling R1,
        the anesthesia build's S2: tests.support.rounds' READER_ANES, CHECKER_ANES): (the encounter, the reviewer, the
        round read again, the fake)."""
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-10-05', insurance='medicare')
        rev = f.upload(enc, user)
        anesthesia = ws.category.slug == f.ANESTHESIA
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_ANES if anesthesia else r.READER_DX)),
                           checker=f.succeeded(r.dx_checker_message(r.CHECKER_ANES if anesthesia else r.CHECKER_DX)),
                           answer_finder=f.succeeded(r.finder_message([r.found('q1')])),
                           answer_checker=f.succeeded(r.answer_checker_message([r.verdict('q1')])))
        round_ = jobs.start_round(enc, rev, Round.UPLOAD, user)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            job = jobs.claim_next()
            self.assertIsNotNone(job)
            jobs.run_job(job)
        round_.refresh_from_db()
        return enc, user, round_, fake

    def page(self, enc, user) -> dict:
        """The encounter as its reviewer's page reads it (GET /api/encounters/<id>)."""
        client = Client()
        client.force_login(user)
        response = client.get(f'/api/encounters/{enc.pk}')
        self.assertEqual(response.status_code, 200, response.content[:300])
        return response.json()

    def assert_both(self, ws, *, anesthesia=False):
        """A document of ``ws`` coded with ICD-10 and the answer step, and its page showing both; marked 'anesthesia@1'
        when ``anesthesia`` (ruling R1: an anesthesia practice's round made with ICD-10 on), else never - and then its
        answer step off, nothing searched and no found answer shown (S2's third clinical re-attack, R3-CLIN-2)."""
        self.assertEqual(features.for_workspace(models.Workspace.objects.select_related('category').get(pk=ws.pk)),
                         ('checker', 'off' if anesthesia else 'show'))
        enc, user, round_, fake = self.code(ws)
        self.assertEqual(round_.state, Round.DONE)
        # the answer step ran: the finder and the answer checker were asked, after the reader and the checker - but in
        # an anesthesia practice, where it never runs (R3-CLIN-2)
        self.assertEqual(fake.roles(), ['reader', 'checker'] if anesthesia
                         else ['reader', 'checker', 'answer_finder', 'answer_checker'])
        # the ICD-10 parts: the DX texts sent - an anesthesia practice's, the anesthesia texts in their place (ruling
        # R1, the anesthesia build's S2) -, the round's own mode, its diagnoses each with the lists' fact beside it
        pair = ([prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES] if anesthesia
                else [prompts.READER_SYSTEM_DX, prompts.CHECKER_SYSTEM_DX])
        self.assertEqual([request.params['system'] for _role, request in fake.calls[:2]],
                         [f.year_system(text, '2026-10-05') for text in pair])
        # the one thing 'checker' changes, in every category (studio/jobs.py): the official lists' facts reach the
        # checker's request, never the reader's
        texts = [request.params['messages'][0]['content'][1]['text'] for _role, request in fake.calls[:2]]
        self.assertNotIn('SYNTHETIC FACTS', texts[0])
        self.assertIn('SYNTHETIC FACTS', texts[1])
        self.assertEqual(round_.context.get('icd10'), 'checker')
        # ruling R1 (the owner's D960): the mark on an anesthesia practice's round alone, by which it was sent the
        # anesthesia texts; its rows carry their blocks, every other round's none
        self.assertEqual(round_.context.get(jobs.ANESTHESIA_KEY), 'anesthesia@1' if anesthesia else None)
        self.assertEqual([row.get('anesthesia') for row in round_.codes],
                         [line['anesthesia'] for line in r.READER_ANES['codes']] if anesthesia else [None, None])
        self.assertEqual(any('anesthesia' in row for row in round_.codes), anesthesia)
        self.assertEqual([(row['line'], row['code']) for row in round_.diagnoses or []], DIAGNOSES)
        self.assertEqual([row['reference']['state'] for row in round_.diagnoses], ['valid'] * len(DIAGNOSES))
        self.assertEqual(set(round_.diagnosis_reference or {}), {'service_date_used', 'lookups', 'cpt_lines'})
        if anesthesia:  # nothing searched, so no found answer, kept or shown (R3-CLIN-2)
            self.assertFalse(Found.objects.filter(round=round_).exists())
            self.assertEqual(Round.objects.filter(encounter=enc).count(), 1)
            payload = self.page(enc, user)
            self.assertEqual(sorted(item['code'] for item in payload['diagnoses']),
                             sorted(code for _, code in DIAGNOSES))
            self.assertIs(payload['can_correct_date'], True)
            self.assertTrue(payload['questions'])
            self.assertEqual({question['found'] for question in payload['questions']}, {None})
            return
        # the found answer: accepted, its passage located on its page
        found = list(Found.objects.filter(round=round_))
        self.assertEqual([(row.question_key, row.question, row.outcome, row.verdict, row.accepted) for row in found],
                         [('q1', Q1, 'answered', 'agree', True)])
        self.assertEqual([quote['page'] for quote in found[0].quotes], [1])
        self.assertEqual(Round.objects.filter(encounter=enc).count(), 1)  # 'show': no automatic round
        # the page shows both, read through the real scope
        payload = self.page(enc, user)
        self.assertEqual(sorted(item['code'] for item in payload['diagnoses']), sorted(code for _, code in DIAGNOSES))
        self.assertIs(payload['can_correct_date'], True)
        shown = [question['found'] for question in payload['questions'] if question['found'] is not None]
        self.assertEqual([(item['state'], len(item['quotes'])) for item in shown], [('found', 1)])

    def assert_release_2(self, ws):
        """A document of ``ws`` coded and shown as release 2 codes and shows it: no ICD-10, no answer step."""
        self.assertEqual(features.for_workspace(models.Workspace.objects.select_related('category').get(pk=ws.pk)),
                         ('off', 'off'))
        enc, user, round_, fake = self.code(ws)
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual(fake.roles(), ['reader', 'checker'])
        self.assertEqual([request.params['system'] for _role, request in fake.calls],
                         [prompts.READER_SYSTEM, prompts.CHECKER_SYSTEM])
        self.assertNotIn('icd10', round_.context)
        self.assertNotIn(jobs.ANESTHESIA_KEY, round_.context)  # ruling R1: never without ICD-10
        self.assertIsNone(round_.diagnoses)
        self.assertFalse(Found.objects.filter(round=round_).exists())
        payload = self.page(enc, user)
        self.assertEqual((payload['diagnoses'], payload['can_correct_date']), ([], False))
        self.assertTrue(payload['questions'])
        self.assertEqual({question['found'] for question in payload['questions']}, {None})

    @EVERY
    def test_a_neurosurgery_practice_is_coded_with_icd10_and_the_answer_step_and_shown_both(self):
        self.assert_both(self.practice(f.NEUROSURGERY))

    @EVERY
    def test_an_orthopedic_surgery_practice_is_coded_with_icd10_and_the_answer_step_and_shown_both(self):
        self.assert_both(self.practice(f.ORTHOPEDICS))

    @EVERY
    def test_a_vascular_surgery_vein_practice_is_coded_with_icd10_and_the_answer_step_and_shown_both(self):
        # the owner's D558: added like the others, so coded through the same job path with the same requests
        self.assert_both(self.practice(f.VEIN))

    @EVERY
    def test_a_bariatrics_practice_is_coded_with_icd10_and_the_answer_step_and_shown_both(self):
        self.assert_both(self.practice(f.BARIATRICS))

    @EVERY
    def test_an_ophthalmology_practice_is_coded_with_icd10_and_the_answer_step_and_shown_both(self):
        # the owner's D1120: added like the others, so coded through the same job path with the same requests
        self.assertIn(f.EYES, provision.SPECIALTIES)  # a specialty's practice, as provisioning makes it
        self.assert_both(self.practice(f.EYES))

    @EVERY
    def test_an_anesthesia_practice_is_coded_with_icd10_and_shown_it_its_answer_step_off(self):
        # the owner's D960 (rulings R1 to R3): a category inside ('all',) as the others are - its round marked
        # 'anesthesia@1', and sent the anesthesia texts (the build's S2), with ICD-10 as every other category; its answer
        # step off whatever AUTO_ANSWER says, the direction facts being only ever the office's answers (S2's third
        # clinical re-attack, R3-CLIN-2; S2's test gave it both features and is amended on purpose)
        self.assertIn(f.ANESTHESIA, provision.SPECIALTIES)  # a specialty's practice, as provisioning makes it
        self.assert_both(self.practice(f.ANESTHESIA), anesthesia=True)

    @EVERY
    def test_a_practice_of_a_category_added_later_gets_both(self):
        # a category no list holds yet - as one added after release 3 - is inside the scope 'all' with no change of it
        self.assertNotIn(ADDED, settings.SPECIALTY_SLUGS)
        self.assertNotIn(ADDED, provision.SPECIALTIES)
        self.assertEqual(settings.FEATURE_SPECIALTIES, ('all',))
        self.assertEqual(settings.FEATURE_SCOPE_ALL, 'all')
        self.assert_both(self.practice(ADDED))

    @GI_ONLY
    def test_the_control_a_scope_of_gastroenterology_alone_leaves_the_others_release_2s(self):
        # the gate itself stays proven: under a scope of slugs a practice outside it is release 2's whatever the
        # switches say, and the listed one has both - the same documents, the same fake coder
        for slug in (f.NEUROSURGERY, f.ORTHOPEDICS, f.VEIN, f.BARIATRICS, f.EYES, f.ANESTHESIA, ADDED):
            with self.subTest(slug=slug):
                self.assert_release_2(self.practice(slug))
        with self.subTest(slug=f.GI):
            self.assert_both(self.practice(f.GI))
