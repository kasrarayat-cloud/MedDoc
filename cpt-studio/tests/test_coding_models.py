"""The switch to Claude Opus 5.6 (the owner's order of 2026-12-21; DECISIONS D1259): what a container the installer
started sends, beside release 4.8's requests - each moved request 4.8's own with the model's name alone changed, each
request not moved 4.8's byte for byte.

INSTALLED_ENV is what ops/install.py writes into every container (install.coding_models_env), written here;
InstalledModelsTests holds it equal to the installer's in a checkout (ops/ is not shipped in the image, where that one
test says so and is skipped). Every other test codes through the shipped job path under those nine values, with the
shared fake coders, and compares with the requests tests/test_request_identity.py pins for release 4.8:
1. Moved - the reader and the checker of a document's own round (ICD-10 off, on, 'checker', and told the release in
   force), its quote check, and the specialty check (D1268, D1269): the pinned request once the model's name is put
   back, on the wire the same way, stored with the model it names and priced at that model's rates.
2. Not moved, since no paid test has shown the new model there - an anesthesia round's reader, checker and quote check;
   the reader and the checker of a round made after the practice answered or corrected the date of service; the date
   reads; the document search; Dictation: byte for byte what the defaults send.
3. A quote check, or a read of the specialty check, asking what a paid one asked is not paid for twice, nor sent again
   when that one may have been billed, whichever model it went to and whether or not an install came between.
4. A round's reader and checker are one model's: a later pass that reuses a paid reader never sends its checker to
   another model because an install came between.
5. A send the API refused with a 400 has its free control count asked of the model it named.
Synthetic data only; no network, no provider; every answer is a fake coder's."""
from __future__ import annotations

import dataclasses
import hashlib
import importlib.util
import tempfile
import uuid
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from dictation.note import request as note_request
from studio import console, dates, jobs, models, operator, spend
from studio.fable import BUSY, catalog, client, pricing
from studio.fable import specialty as fable_specialty
from tests import test_coding_job as job_tests
from tests import test_model_bench as bench
from tests import test_quote_check as quoted
from tests import test_request_identity as identity
from tests import test_specialty_check as checked
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_fable_client import document as pdf_document

Run, Round = models.ProviderRun, models.CodingRound
FABLE, OPUS, HAIKU = 'claude-fable-5-2', 'claude-opus-5-6', 'claude-haiku-5-5'
INSTALLER = Path(settings.BASE_DIR) / 'ops' / 'install.py'
INSTALLED_ENV = {'CPT_STUDIO_CODER_MODEL': FABLE, 'CPT_STUDIO_MODEL_READER': OPUS, 'CPT_STUDIO_MODEL_CHECKER': OPUS,
                 'CPT_STUDIO_MODEL_QUOTE_CHECK': OPUS, 'CPT_STUDIO_MODEL_SPECIALTY': OPUS,
                 'CPT_STUDIO_MODEL_ANSWER': FABLE, 'CPT_STUDIO_MODEL_DATE': FABLE, 'CPT_STUDIO_MODEL_ANESTHESIA': FABLE,
                 'CPT_STUDIO_MODEL_ANSWERED': FABLE}
INSTALLED = {name.removeprefix('CPT_STUDIO_'): model for name, model in INSTALLED_ENV.items()}


def put_back(role, request) -> tuple:
    """``request``'s identity as tests/test_request_identity.py pins one, its model's name put back to release 4.8's."""
    stored, params = (hashlib.sha256(client.canonical({**body, 'model': FABLE})).hexdigest()
                      for body in (request.stored, request.params))
    return role, stored, params, request.attempts


def models_of(calls) -> list:
    return [(role, request.params['model']) for role, request in calls]


class InstalledModelsTests(SimpleTestCase):
    def test_installed_env_is_what_the_installer_writes(self):
        if not INSTALLER.exists():
            self.skipTest('ops/ is not shipped here (the image ships without it); a checkout runs this test')
        spec = importlib.util.spec_from_file_location(f'install_models_{uuid.uuid4().hex}', INSTALLER)
        install = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(install)
        self.assertEqual(install.coding_models_env(), INSTALLED_ENV)

    def test_the_settings_read_each_back_and_default_to_release_4_8_s(self):
        fresh = bench.fresh_settings(**INSTALLED_ENV)
        self.assertEqual({name: getattr(fresh, name) for name in INSTALLED}, INSTALLED)
        # the nine are every model a setting names, and this process runs at the defaults the pins were measured at
        self.assertEqual(set(INSTALLED), set(bench.MODEL_SETTINGS))
        self.assertEqual({name: getattr(settings, name) for name in INSTALLED}, dict.fromkeys(INSTALLED, FABLE))

    def test_naming_the_reader_and_the_checker_moves_no_other_kind_of_round(self):
        fresh = bench.fresh_settings(CPT_STUDIO_MODEL_READER=OPUS, CPT_STUDIO_MODEL_CHECKER=OPUS)
        self.assertEqual((fresh.MODEL_ANESTHESIA, fresh.MODEL_ANSWERED), (FABLE, FABLE))

    @override_settings(**INSTALLED)
    def test_the_worker_starts_at_them(self):
        self.assertEqual(client.configuration_problems(), [])
        client.check_configuration()

    def test_a_kind_of_round_given_a_model_that_cannot_read_it_stops_the_worker(self):
        blind = dataclasses.replace(catalog.FACTS['claude-haiku-5-5'], pdf=False)
        for setting, sends in (
                ('MODEL_ANESTHESIA', ['anesthesia reader', 'anesthesia checker', 'anesthesia quote check']),
                ('MODEL_ANSWERED', ['answered reader', 'answered checker'])):
            with self.subTest(setting=setting), override_settings(**{**INSTALLED, setting: 'claude-haiku-5-5'}), \
                    mock.patch.dict(catalog.FACTS, {'claude-haiku-5-5': blind}):
                self.assertEqual([problem.partition(':')[0] for problem in client.configuration_problems()], sends)

    @override_settings(**INSTALLED)
    def test_the_date_reads_and_dictation_are_release_4_8_s(self):
        with override_settings(**dict.fromkeys(INSTALLED, FABLE)):
            today = dates.build_read_request(pdf_document())
        self.assertEqual(dates.build_read_request(pdf_document()).sha256, today.sha256)
        self.assertEqual((note_request.NOTE_MODEL, client.MODEL, pricing.MODEL), (FABLE, FABLE, FABLE))


# Five settings, five models, so a round sent to another setting's model is seen
EACH_ITS_OWN = {'MODEL_READER': 'claude-opus-5-6', 'MODEL_CHECKER': 'claude-opus-5-5',
                'MODEL_QUOTE_CHECK': 'claude-sonnet-5-5', 'MODEL_ANESTHESIA': 'claude-haiku-5-5',
                'MODEL_ANSWERED': 'claude-fable-5-2'}


@override_settings(**EACH_ITS_OWN)
class RoundModelTests(SimpleTestCase):
    def sends(self, context) -> tuple:
        """The settings whose models the reader, the checker and the quote check of a round of ``context`` go to."""
        named = {model: name for name, model in EACH_ITS_OWN.items()}
        round_ = SimpleNamespace(context=context)
        return tuple(named[jobs.round_model(round_, name)]
                     for name in ('MODEL_READER', 'MODEL_CHECKER', 'MODEL_QUOTE_CHECK'))

    def test_a_documents_own_round_takes_each_sends_own(self):
        own = ('MODEL_READER', 'MODEL_CHECKER', 'MODEL_QUOTE_CHECK')
        for context in ({}, None, [], {'answers': []}, {'answers': [], jobs.FOUND_KEY: []}, {jobs.ICD10_KEY: 'checker'},
                        # the anesthesia mark with no ICD-10 mode is no anesthesia round (round_anesthesia)
                        {jobs.ANESTHESIA_KEY: jobs.ANESTHESIA_MODE}):
            with self.subTest(context=context):
                self.assertEqual(self.sends(context), own)

    def test_a_later_rounds_reader_and_checker_take_the_answered_model(self):
        for context in ({'answers': [{'question': 'Q', 'answer': 'A'}]}, {'answers': [], jobs.FOUND_KEY: [{'id': 1}]},
                        {'answers': [], jobs.CORRECTED_DATE_KEY: '2026-11-03'}):
            with self.subTest(context=context):
                self.assertEqual(self.sends(context), ('MODEL_ANSWERED', 'MODEL_ANSWERED', 'MODEL_QUOTE_CHECK'))

    def test_every_send_of_an_anesthesia_round_takes_the_anesthesia_model_answered_or_not(self):
        marked = {jobs.ICD10_KEY: 'checker', jobs.ANESTHESIA_KEY: jobs.ANESTHESIA_MODE}
        for context in (marked, {**marked, 'answers': [{'question': 'Q', 'answer': 'A'}]}):
            with self.subTest(context=context):
                self.assertEqual(self.sends(context), ('MODEL_ANESTHESIA',) * 3)


class RequestCase(TestCase):
    """A STATE_DIR and an ORIGINALS_DIR of its own and the archive cache forgotten before and after, as
    tests/test_request_identity.py's classes have, so nothing on the host moves a request."""
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._folders = [tempfile.TemporaryDirectory(), tempfile.TemporaryDirectory()]
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._folders[0].name),
                                          STATE_DIR=Path(cls._folders[1].name))
        cls._override.enable()
        identity.forget_archives()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        for folder in cls._folders:
            folder.cleanup()
        identity.forget_archives()
        super().tearDownClass()

    def coded(self, coder, slug, scenario, cases) -> dict:
        """{case: the (role, Request) pairs} of ``cases`` coded by one of tests/test_request_identity.py's coders in a
        practice of ``slug`` under the installed models and ``scenario``."""
        ws = f.workspace(f'Installed models: {slug}', slug=slug)
        user, out = f.member(ws), {}
        with override_settings(**INSTALLED, **scenario):
            for case in cases:
                calls, final = coder(ws, user, case)
                self.assertEqual((final, [role for role, _ in calls]), (Round.DONE, ['reader', 'checker']), case)
                out[case] = calls
        return out


class MovedRequestsTests(RequestCase):
    def assert_moved(self, measured, pinned):
        self.assertTrue(measured)
        for case, calls in measured.items():
            with self.subTest(case=case):
                self.assertEqual(models_of(calls), [('reader', OPUS), ('checker', OPUS)])
                self.assertEqual(tuple(put_back(role, request) for role, request in calls), pinned[case])

    def test_with_icd10_off(self):
        self.assert_moved(self.coded(identity.coded, f.GI, {}, identity.CASES), identity.RELEASE_1_REQUESTS)

    def test_with_icd10_on(self):
        self.assert_moved(self.coded(identity.coded_dx, f.GI, identity.R3_ON, identity.CASES),
                          identity.R3_ICD10_ON_REQUESTS)

    def test_with_icd10_checker_as_installed(self):
        identity.install_pinned_release()
        self.assert_moved(self.coded(identity.coded_dx, f.GI, identity.R3_CHECKER, identity.CASES),
                          identity.R3_ICD10_CHECKER_REQUESTS)

    def test_told_the_release_in_force(self):
        identity.install_pinned_releases_with_a_delta()
        self.assert_moved(self.coded(identity.coded_dx, f.GI, identity.R3_CHECKER, identity.R3_RELEASE_CASES),
                          identity.R3_RELEASE_CHECKER_REQUESTS)

    def test_they_go_on_the_wire_stored_and_priced_as_the_model_they_name(self):
        calls = self.coded(identity.coded_dx, f.GI, identity.R3_ON, ['pdf'])['pdf']
        for role, request in calls:
            with self.subTest(role=role):
                sent, _status, _counted = identity.on_the_wire(request)  # the count, then the send
                self.assertEqual([(where, beta, version, workspace) for where, _, beta, version, workspace in sent],
                                 [(*identity.COUNT_ON_THE_WIRE, None), (*identity.SEND_ON_THE_WIRE, None)])
        runs = Run.objects.filter(purpose__in=(jobs.READER, jobs.CHECKER)).order_by('created_at', 'pk')
        self.assertEqual([run.requested_model for run in runs], [OPUS, OPUS])
        self.assertEqual([run.request_sha256 for run in runs], [request.sha256 for _, request in calls])
        # the fakes' 12,000 and 3,000 tokens: $0.108 at $4 and $20 a million, half of Fable's $0.216
        self.assertEqual([jobs.run_cost(run) for run in runs], [Decimal('0.108')] * 2)


class HeldBackRequestsTests(RequestCase):
    def assert_release_4_8_s(self, measured, pinned):
        self.assertTrue(measured)
        for case, calls in measured.items():
            with self.subTest(case=case):
                self.assertEqual(identity.r3_identities(calls), pinned[case])

    def test_an_anesthesia_round(self):
        self.assert_release_4_8_s(self.coded(identity.coded_anes, f.ANESTHESIA, identity.ANES_ON, identity.CASES),
                                  identity.ANESTHESIA_ON_REQUESTS)
        identity.install_pinned_release()
        self.assert_release_4_8_s(self.coded(identity.coded_anes, f.ANESTHESIA, identity.ANES_CHECKER, identity.CASES),
                                  identity.ANESTHESIA_CHECKER_REQUESTS)

    def two_rounds(self, named) -> list:
        """The (role, Request) pairs of a document's own round and of the round made after the practice answered it,
        under the models ``named``."""
        ws = f.workspace('A practice that answers', slug=f.GI)
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-11-02', insurance='medicare', title='Request identity case')
        revision, sent, round_ = f.paste(enc, user, text=identity.CASES['paste']['paste']), [], None
        with override_settings(**named, **identity.R3_CHECKER):
            for trigger in (Round.UPLOAD, Round.ANSWERS):
                if trigger == Round.ANSWERS:
                    models.CodingAnswer.objects.create(encounter=enc, round=round_, answer='Yes, by cold snare.',
                                                       question='Was the polyp removed by snare?', answered_by=user)
                round_ = jobs.start_round(enc, revision, trigger, user)
                fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(identity.RELEASE_3_DX_READER)),
                                   checker=f.succeeded(r.dx_checker_message(identity.RELEASE_3_DX_CHECKER)))
                with mock.patch.object(client, 'coder', return_value=fake):
                    jobs.run_job(jobs.claim_next())
                round_.refresh_from_db()
                self.assertEqual((round_.state, fake.roles()), (Round.DONE, ['reader', 'checker']))
                sent.append(list(fake.calls))
        self.assertEqual(len(round_.context['answers']), 1)
        return sent

    def test_an_answered_round(self):
        identity.install_pinned_release()
        today, installed = self.two_rounds({}), self.two_rounds(INSTALLED)
        self.assertEqual(models_of(installed[0]), [('reader', OPUS), ('checker', OPUS)])
        self.assertEqual(models_of(installed[1]), [('reader', FABLE), ('checker', FABLE)])
        self.assertEqual(identity.r3_identities(installed[1]), identity.r3_identities(today[1]))


    def test_a_round_told_a_corrected_date(self):
        ws = f.workspace('A practice that corrects a date', slug=f.GI)
        user = f.member(ws)
        with override_settings(**INSTALLED, **identity.R3_ON):
            for case in identity.R3_CORRECTED_CASES:
                with self.subTest(case=case):
                    calls, final, context = identity.coded_with_corrected_date(ws, user, case)
                    self.assertEqual((final, context['answers']), (Round.DONE, []))  # the date alone, no answer
                    self.assertEqual(identity.r3_identities(calls), identity.R3_CORRECTED_DATE_REQUESTS[case])


class SpecialtyCheckTests(checked.CheckCase):
    READS = ('specialty_text', 'specialty_pages', 'specialty_ref')

    def test_its_three_reads_are_moved_by_their_models_name_alone(self):
        sent = {}
        for named in ({}, INSTALLED):
            with override_settings(**named):
                self.document(checked.GI_NOTE)  # A and B do not settle it, so the third read is sent
                fake = self.answers(checked.ours(), checked.unsure(), checked.ours(sure=True))
                self.run_next()
            sent[bool(named)] = fake.calls
        self.assertEqual(models_of(sent[True]), [*((read, OPUS) for read in self.READS), ('reader', OPUS),
                                                 ('checker', OPUS)])
        self.assertEqual(models_of(sent[False])[:3], [(read, FABLE) for read in self.READS])
        for (role, today), (_role, installed) in zip(sent[False][:3], sent[True][:3]):
            with self.subTest(read=role):
                self.assertEqual(put_back(role, installed), put_back(role, today))

    def test_an_install_between_two_passes_pays_for_no_read_twice(self):
        for before, after in (({}, INSTALLED), (INSTALLED, {})):
            with self.subTest(before=before):
                enc = self.document(checked.GI_NOTE)
                with override_settings(**before):
                    self.answers(checked.ours(), checked.failed(BUSY, 529, 'overloaded_error'))
                    self.run_next()  # read A paid, read B refused and free: the round fails, nothing decided
                self.assertEqual((self.round_of(enc).failure_kind, self.post(enc, 'retry').status_code), (BUSY, 201))
                with override_settings(**after):
                    fake = self.answers(b=checked.ours())  # no answer for A: a second send of it is seen
                    self.run_next()
                self.assertEqual((self.round_of(enc).state, self.check_roles(fake)), (Round.DONE, ['specialty_pages']))
                [read_a] = Run.objects.filter(encounter=enc, purpose=fable_specialty.TEXT)
                self.assertEqual(read_a.requested_model, before.get('MODEL_SPECIALTY', FABLE))

    def test_a_read_that_may_have_been_billed_is_not_sent_again_on_the_new_model(self):
        enc = self.document(checked.GI_NOTE)
        self.answers(checked.raising(), checked.failed(BUSY, 529, 'overloaded_error'))
        self.run_next()  # read A unknown, read B refused and free
        self.assertEqual((self.round_of(enc).failure_kind, self.post(enc, 'retry').status_code), (BUSY, 201))
        with override_settings(**INSTALLED):
            fake = self.answers(b=checked.ours(), c=checked.ours(sure=True))  # none for A: a second send is seen
            self.run_next()
        self.assertEqual(self.check_roles(fake), ['specialty_pages', 'specialty_ref'])
        round_ = self.round_of(enc)
        self.assertEqual((round_.state, round_.specialty_check['reads']['a']['why']),
                         (Round.DONE, fable_specialty.UNKNOWN_RUN))
        self.assertEqual(Run.objects.get(encounter=enc, purpose=fable_specialty.TEXT).requested_model, FABLE)


class ControlledCoder(f.FakeCoder):
    """Records the model its free control count is asked of; the control counts, so it holds nothing."""
    controls = ()

    def count_control(self, effort, model=client.MODEL):
        self.controls = (*self.controls, (effort, model))


class RefusedSendTests(job_tests.CodingCase):
    def test_a_refused_sends_control_count_is_asked_of_the_model_it_named(self):
        # else a refusal of the new model alone (the account's) would read as the document's own fault
        for named, model in (({}, FABLE), (INSTALLED, OPUS)):
            with self.subTest(model=model), override_settings(**named):
                self.fresh_document()
                fake = self.use(ControlledCoder(reader=checked.failed(jobs.DOCUMENT, 400, client.INVALID_REQUEST_TYPE)))
                self.start()
                self.run_next()
                self.assertEqual((models_of(fake.calls), fake.controls), ([('reader', model)], (('high', model),)))


class IdentityTests(SimpleTestCase):
    def test_a_request_has_on_every_model_the_identity_it_is_built_with_there(self):
        built = {model: client.build_request(system='Read.', document=pdf_document(), instruction='Answer.',
                                             effort='high', model=model) for model in settings.CODER_MODELS}
        self.assertEqual(len({request.sha256 for request in built.values()}), len(settings.CODER_MODELS))
        for asked, request in built.items():
            for model in settings.CODER_MODELS:
                with self.subTest(asked=asked, model=model):
                    self.assertEqual(jobs.request_identity(request, model), built[model].sha256)


class KeptCheckTests(quoted.QuoteCheckCase):
    """Which of the runs already made of one request a check's step goes by (studio.jobs.kept_check)."""
    BILLED, FREE = {'sent': True, 'usage': {'input_tokens': 9}}, {'sent': False, 'usage': {}}
    RUNS = {'answered': (Run.SUCCEEDED, BILLED), 'unknown': (Run.UNKNOWN, FREE), 'sending': (Run.SENDING, FREE),
            'billed failure': (Run.FAILED, BILLED), 'reconciled': (Run.UNKNOWN, FREE), 'refused': (Run.FAILED, FREE),
            'not sent': (Run.NOT_SENT, FREE)}

    def test_one_that_answered_then_one_that_may_have_been_billed_then_the_newest(self):
        self.document()
        request = client.build_request(system='Read.', document=pdf_document(), instruction='Answer.', effort='high')
        spent = ('unknown', 'sending', 'billed failure')
        free = ('reconciled', 'refused', 'not sent')
        cases = [(('answered', later), 0) for later in (*spent, *free)] + [(('answered', 'answered'), 1)]
        cases += [((older, 'answered'), 1) for older in (*spent, *free)]
        cases += [((a, b), 0) for a in spent for b in free] + [((b, a), 1) for a in spent for b in free]
        cases += [((a, b), 1) for kinds in (spent, free) for a in kinds for b in kinds]
        round_ = SimpleNamespace(revision_id=self.enc.revisions.get().pk)
        self.assertIsNone(jobs.kept_check(round_, 'quote_check', request))
        now = timezone.now()
        for kinds, chosen in cases:
            with self.subTest(older=kinds[0], newer=kinds[1]):
                Run.objects.filter(encounter=self.enc).delete()
                made = []
                for at, (kind, model) in enumerate(zip(kinds, (OPUS, FABLE))):  # each sent to a model of its own
                    state, spend_ = self.RUNS[kind]
                    made.append(Run.objects.create(
                        encounter=self.enc, revision_id=round_.revision_id, provider='fable',
                        adapter_version='synthetic@1', request_sha256=jobs.request_identity(request, model),
                        request_body={}, contexts={}, purpose='quote_check', requested_model=model, state=state,
                        reconciled_at=now if kind == 'reconciled' else None, **spend_))
                    Run.objects.filter(pk=made[-1].pk).update(created_at=now + timedelta(minutes=at))
                self.assertEqual(jobs.kept_check(round_, 'quote_check', request).pk, made[chosen].pk)


@quoted.ON
class QuoteCheckTests(quoted.QuoteCheckCase):
    LINES = [quoted.line('45385', 'ready', quoted.quote(quoted.Q1, 1))]

    def sent(self, named):
        """The quote check's request for a document read from pictures, coded under the models ``named``."""
        self.document()
        with override_settings(**named):
            fake = self.fake(self.LINES, check=f.quote_check_answering('as_written'))
            self.assertEqual(self.code(fake).state, Round.DONE)
        return dict(fake.calls)['quote_check']

    def test_a_documents_own_is_moved_by_its_models_name_alone(self):
        today, installed = self.sent({}), self.sent(INSTALLED)
        self.assertEqual((today.params['model'], installed.params['model']), (FABLE, OPUS))
        self.assertEqual(put_back('quote_check', installed), put_back('quote_check', today))

    def test_an_answered_round_asking_the_same_pays_for_no_second_one(self):
        self.sent(INSTALLED)
        models.CodingAnswer.objects.create(encounter=self.enc, round=jobs.latest_round(self.enc), answer='Yes.',
                                           question='Was it a snare?', answered_by=self.user)
        with override_settings(**INSTALLED):
            fake = self.fake(self.LINES)  # no quote check answer: a second send fails the test
            self.assertEqual(self.code(fake, Round.ANSWERS).state, Round.DONE)
        self.assertEqual(models_of(fake.calls), [('reader', FABLE), ('checker', FABLE)])
        self.assertEqual([run.requested_model for run in self.check_runs()], [OPUS])

    def test_an_install_between_two_rounds_buys_no_second_one(self):
        for before, after in (({}, INSTALLED), (INSTALLED, {})):
            with self.subTest(before=before):
                self.sent(before)
                models.CodingAnswer.objects.create(encounter=self.enc, round=jobs.latest_round(self.enc), answer='Yes.',
                                                   question='Was it a snare?', answered_by=self.user)
                with override_settings(**after):
                    round_ = self.code(self.fake(self.LINES), Round.ANSWERS)  # a second send fails the test
                self.assertEqual((round_.state, self.rows(round_)['L1']['status']), (Round.DONE, 'ready'))
                self.assertEqual([run.requested_model for run in self.check_runs()],
                                 [before.get('MODEL_QUOTE_CHECK', FABLE)])

    def test_one_that_may_have_been_billed_is_not_sent_again_on_the_new_model(self):
        for state in (Run.UNKNOWN, Run.SENDING):
            with self.subTest(state=state):
                self.sent({})
                Run.objects.filter(pk=self.check_runs()[0].pk).update(state=state, reconciled_at=None)
                with override_settings(**INSTALLED):
                    round_ = self.code(self.fake(self.LINES), Round.ANSWERS)  # a second send fails the test
                self.assertHeldUnread(round_, 'unknown')
                self.assertEqual([run.requested_model for run in self.check_runs()], [FABLE])

    def sent_later(self, request, state, **changed):
        """A run of the same check on Claude Fable 5.2, minutes after the last one, as release 4.8 makes it after a
        switch-back: it looks for its own model's request alone."""
        later = self.check_runs()[-1]
        at = later.created_at + timedelta(minutes=5)
        later.pk, later.run_identity, later._state.adding = uuid.uuid4(), uuid.uuid4(), True
        later.requested_model, later.request_sha256 = FABLE, jobs.request_identity(request, FABLE)
        later.state, later.reconciled_at = state, None
        for name, value in changed.items():
            setattr(later, name, value)
        later.save()
        Run.objects.filter(pk=later.pk).update(created_at=at)

    def test_a_later_send_that_failed_hides_no_answer_paid_for(self):
        for state in (Run.FAILED, Run.UNKNOWN, Run.NOT_SENT):
            with self.subTest(state=state):
                self.sent_later(self.sent(INSTALLED), state)
                with override_settings(**INSTALLED):
                    round_ = self.code(self.fake(self.LINES), Round.ANSWERS)  # a second send fails the test
                self.assertEqual((round_.state, self.rows(round_)['L1']['status']), (Round.DONE, 'ready'))
                self.assertEqual([run.requested_model for run in self.check_runs()], [OPUS, FABLE])

    def test_a_later_free_failure_hides_none_that_may_have_been_billed(self):
        for state in (Run.UNKNOWN, Run.SENDING):
            for later in (Run.FAILED, Run.NOT_SENT):
                with self.subTest(state=state, later=later):
                    request = self.sent(INSTALLED)
                    Run.objects.filter(pk=self.check_runs()[0].pk).update(state=state, reconciled_at=None)
                    self.sent_later(request, later, sent=False, usage={})
                    with override_settings(**INSTALLED):
                        round_ = self.code(self.fake(self.LINES), Round.ANSWERS)  # a second send fails the test
                    self.assertHeldUnread(round_, 'unknown')
                    self.assertEqual([run.requested_model for run in self.check_runs()], [OPUS, FABLE])

    def test_one_paid_on_a_model_without_fallbacks_is_found_again(self):
        self.sent({**INSTALLED, 'MODEL_QUOTE_CHECK': HAIKU})
        with override_settings(**INSTALLED):
            round_ = self.code(self.fake(self.LINES), Round.ANSWERS)  # a second send fails the test
        self.assertEqual((round_.state, self.rows(round_)['L1']['status']), (Round.DONE, 'ready'))
        self.assertEqual([run.requested_model for run in self.check_runs()], [HAIKU])

    def test_other_quotes_are_a_request_of_their_own(self):
        self.sent({})
        with override_settings(**INSTALLED):
            self.code(self.fake([quoted.line('45385', 'ready', quoted.quote(quoted.Q2, 2))],
                                check=f.quote_check_answering('as_written')), Round.ANSWERS)
        self.assertEqual([run.requested_model for run in self.check_runs()], [FABLE, OPUS])

    def test_an_anesthesia_rounds_stays(self):
        self.ws = f.workspace('An anesthesia practice', slug=f.ANESTHESIA)
        self.user = f.member(self.ws)
        self.document()
        lines = [f.anesthetized(self.LINES[0])]
        with override_settings(**INSTALLED, **identity.ANES_ON):
            fake = self.fake(lines, check=f.quote_check_answering('as_written'))
            self.assertEqual(self.code(fake).state, Round.DONE)
        self.assertEqual(models_of(fake.calls), [('reader', FABLE), ('checker', FABLE), ('quote_check', FABLE)])


class SpendingTests(job_tests.CodingCase):
    def test_every_spending_view_reads_a_runs_model_with_its_row_and_prices_it_there(self):
        self.use(f.FakeCoder(reader=f.succeeded(f.reader_message(job_tests.READER)),
                             checker=f.succeeded(f.checker_message(job_tests.CHECKER))))
        with override_settings(**INSTALLED):
            self.start()
            self.run_next()
        seen, real, total = [], spend.run_spend, Decimal('0.216')  # two runs of $0.108: Fable's rates would say $0.432

        def recording(run):
            seen.append(run.get_deferred_fields())
            return real(run)
        with mock.patch.object(spend, 'run_spend', side_effect=recording):
            self.assertEqual(console.spending(range_='all')['total']['cost'], total)
            self.assertEqual(operator.revision_spend([self.rev.pk])[self.rev.pk]['known'], total)
            self.assertEqual(spend.document_costs(None), [total])
        self.assertEqual(['requested_model' in fields for fields in seen], [False] * 6)  # two runs, three views
        with self.assertNumQueries(1):  # one statement whatever the runs: a deferred field would be one more a run
            operator.revision_spend([self.rev.pk])
        self.assertEqual(jobs.spent_usd(self.rev), total)  # what a document's ceiling counts


class FinishedOnTheModelItBeganWithTests(job_tests.CodingCase):
    def resumed(self, first, then, *, stored=None) -> list:
        """The models a round's reader and checker were sent to: stopped after its reader under ``first``, resumed
        under ``then`` (``stored``: the model its paid reader is recorded with instead)."""
        self.fresh_document()
        fake = self.use(f.FakeCoder(reader=f.succeeded(f.reader_message(job_tests.READER)),
                                    checker=f.succeeded(f.checker_message(job_tests.CHECKER))))
        with override_settings(**first):
            round_ = self.start()
            with job_tests.CrashRecoveryTests.stop_during_the_spend_check(self, 2):
                self.run_next()
        self.assertEqual(fake.roles(), ['reader'])
        if stored is not None:
            Run.objects.filter(encounter=self.enc, purpose=jobs.READER).update(requested_model=stored)
        with override_settings(**then):
            self.assertIsNotNone(jobs.resume(self.enc, self.user))
            self.run_next()
        round_.refresh_from_db()
        self.assertEqual((round_.state, fake.roles()), (Round.DONE, ['reader', 'checker']))  # the reader reused
        return [request.params['model'] for _, request in fake.calls]

    def test_an_install_between_two_passes_moves_neither_way(self):
        self.assertEqual(self.resumed({}, INSTALLED), [FABLE, FABLE])
        self.assertEqual(self.resumed(INSTALLED, {}), [OPUS, OPUS])

    def test_a_round_no_install_came_between_takes_its_settings(self):
        self.assertEqual(self.resumed(INSTALLED, INSTALLED), [OPUS, OPUS])
        two = {**INSTALLED, 'MODEL_CHECKER': FABLE}  # settings that name two models keep naming two
        self.assertEqual(self.resumed(two, two), [OPUS, FABLE])

    def test_a_reader_of_a_model_no_longer_sent_leaves_the_setting(self):
        self.assertEqual(self.resumed({}, INSTALLED, stored='claude-fable-5-1'), [FABLE, OPUS])
