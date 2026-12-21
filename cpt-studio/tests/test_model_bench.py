"""The bench patch (2026-12-20; the owner's "compare multiple claude models", the lead's D1194): the model of each
coding send, the effort of the coder's two reads, pricing by the run's model and the prompt cache - each a setting,
every default release 4.7's request byte for byte (tests/test_request_identity.py holds those; this module holds the
rest).

1. The settings (cptstudio/settings.py): CPT_STUDIO_CODER_MODEL and each purpose's own model - the reader's, the
   checker's, the specialty check's, the quote check's, the document search's and the date reads' - each one of the
   models the documentation names as current and refused at import otherwise; CPT_STUDIO_READER_EFFORT and
   CPT_STUDIO_CHECKER_EFFORT, each the coder's effort when not given; CPT_STUDIO_PROMPT_CACHE, off or on.
2. The catalog (studio.fable.catalog): what the documentation says of each model, as read on 2026-12-20.
3. The request (studio.fable.client.build_request): each current model, its output limit, its server-side fallbacks
   (none on claude-haiku-5-5), an effort it takes; the token count and the send with the request's own model; the
   control count with the refused request's model.
4. Each purpose through its shipped path, with the shared fake coders: its model and effort on every request it sends,
   the token count and the run's requested model the same, the run's worst case its request's.
5. Pricing (studio.fable.pricing): each model's documented rates, the cache's, claude-haiku-5-5's two tiers, each
   attempt at its own model's rates, the worst case per model with its fallback attempt at the most expensive model it
   may run on.
6. The prompt cache: off marks nothing; on marks each send's system text and nothing else.
7. The worker's start refuses a combination the documentation says a model does not take.
Synthetic data only; no network, no provider; every answer is a fake coder's."""
from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import importlib.util
import os
import subprocess
import sys
import tempfile
import uuid
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase, override_settings

from studio import bulk, dates, jobs, models
from studio.fable import answers as fable_answers
from studio.fable import catalog, client, pricing, prompts
from studio.fable import quotecheck as fable_quotecheck
from studio.fable import specialty as fable_specialty
from tests import test_answer_step as step
from tests import test_bulk_flow as flow
from tests import test_quote_check as quoted
from tests import test_specialty_check as checked
from tests.support import bulk as b
from tests.support import coding as f
from tests.test_fable_client import document as pdf_document

ROOT = Path(settings.BASE_DIR)
Run, Round = models.ProviderRun, models.CodingRound
FABLE, OPUS, SONNET, HAIKU = 'claude-fable-5-2', 'claude-opus-5-5', 'claude-sonnet-5-5', 'claude-haiku-5-5'
OPUS_5_6 = 'claude-opus-5-6'  # added 2026-12-21, the owner's test of it
MODEL_SETTINGS = ('CODER_MODEL', 'MODEL_READER', 'MODEL_CHECKER', 'MODEL_SPECIALTY', 'MODEL_QUOTE_CHECK',
                  'MODEL_ANSWER', 'MODEL_DATE',
                  'MODEL_ANESTHESIA', 'MODEL_ANSWERED')  # two kinds of round's own (D1259; tests/test_coding_models.py)
PURPOSE_MODELS = MODEL_SETTINGS[1:]
BENCH_VARIABLES = tuple(f'CPT_STUDIO_{name}' for name in (*MODEL_SETTINGS, 'READER_EFFORT', 'CHECKER_EFFORT',
                                                          'PROMPT_CACHE', 'CODING_EFFORT'))
REFUSED_MODELS = ('', 'claude-opus-5-6 ', 'claude-sonnet-5-6', 'claude-opus-4-8', 'claude-fable-5-1',
                  'claude-mythos-5-2', 'claude-sonnet-5', 'CLAUDE-FABLE-5-2',
                  ' claude-haiku-5-5', 'claude-sonnet-5-5 ', 'gpt-5', 'claude-fable-5-2,claude-opus-5-5')
MODEL_MESSAGE = ('must be claude-fable-5-2, claude-opus-5-5, claude-sonnet-5-5, claude-haiku-5-5 or '
                 'claude-opus-5-6')
SYNTHETIC = SimpleNamespace(api_key='synthetic-key-for-the-bench-tests-never-sent', workspace_id='')
BETA = 'server-side-fallback-2026-07-01'
INSTRUCTION = 'Code this document.'


def fresh_settings(**environment):
    """cptstudio/settings.py executed afresh: the bench patch's variables and the coder's effort cleared, then
    ``environment`` added to this process's (tests/test_features.py's way; django.conf.settings is untouched)."""
    path = ROOT / 'cptstudio' / 'settings.py'
    spec = importlib.util.spec_from_file_location(f'bench_settings_{uuid.uuid4().hex}', path)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(os.environ):
        for name in BENCH_VARIABLES:
            os.environ.pop(name, None)
        os.environ.update(environment)
        spec.loader.exec_module(module)
    return module


def build(model=None, effort='high', cache=None, system=prompts.READER_SYSTEM):
    return client.build_request(system=system, document=pdf_document(), instruction=INSTRUCTION, effort=effort,
                                model=model, cache=cache)


def release_4_7_body(block, effort, system=prompts.READER_SYSTEM):
    """Release 4.7's build_request body (studio/fable/client.py at d847cda1), written out: what every default must
    still build."""
    return {'model': FABLE, 'max_tokens': 96_000, 'system': system,
            'messages': [{'role': 'user', 'content': [block, {'type': 'text', 'text': INSTRUCTION}]}],
            'output_config': {'effort': effort}, 'betas': [BETA], 'fallbacks': 'default'}


# --- 1. the settings --------------------------------------------------------------------------------------------------

class SettingsTests(SimpleTestCase):
    def test_every_default_is_release_4_7_s(self):
        fresh = fresh_settings()
        self.assertEqual({name: getattr(fresh, name) for name in MODEL_SETTINGS}, dict.fromkeys(MODEL_SETTINGS, FABLE))
        self.assertEqual((fresh.READER_EFFORT, fresh.CHECKER_EFFORT, fresh.CODING_EFFORT), ('high', 'high', 'high'))
        self.assertEqual((fresh.PROMPT_CACHE, fresh.PROMPT_CACHE_MODES), ('off', ('off', 'on')))
        # this suite runs under them: the settings every pin of tests/test_request_identity.py was measured at
        self.assertEqual({name: getattr(settings, name) for name in MODEL_SETTINGS},
                         dict.fromkeys(MODEL_SETTINGS, FABLE))
        self.assertEqual((settings.READER_EFFORT, settings.CHECKER_EFFORT, settings.PROMPT_CACHE),
                         ('high', 'high', 'off'))
        self.assertEqual((client.MODEL, pricing.MODEL), (FABLE, FABLE))

    def test_the_models_are_the_documentations_four_and_opus_5_6(self):
        self.assertEqual(catalog.CURRENT, (FABLE, OPUS, SONNET, HAIKU, OPUS_5_6))
        self.assertEqual(fresh_settings().CODER_MODELS, catalog.CURRENT)
        self.assertEqual(settings.CODER_MODELS, catalog.CURRENT)

    def test_each_model_setting_takes_each_current_model_and_refuses_any_other(self):
        for name in MODEL_SETTINGS:
            for model in catalog.CURRENT:
                with self.subTest(setting=name, model=model):
                    self.assertEqual(getattr(fresh_settings(**{f'CPT_STUDIO_{name}': model}), name), model)
            for model in REFUSED_MODELS:
                with self.subTest(setting=name, refused=model), self.assertRaisesRegex(
                        RuntimeError, f'CPT_STUDIO_{name} {MODEL_MESSAGE}'):
                    fresh_settings(**{f'CPT_STUDIO_{name}': model})

    def test_each_purpose_follows_the_coder_model_unless_it_names_its_own(self):
        fresh = fresh_settings(CPT_STUDIO_CODER_MODEL=SONNET)
        self.assertEqual({name: getattr(fresh, name) for name in PURPOSE_MODELS}, dict.fromkeys(PURPOSE_MODELS, SONNET))
        for name in PURPOSE_MODELS:
            with self.subTest(purpose=name):
                fresh = fresh_settings(CPT_STUDIO_CODER_MODEL=SONNET, **{f'CPT_STUDIO_{name}': HAIKU})
                self.assertEqual({other: getattr(fresh, other) for other in PURPOSE_MODELS},
                                 {other: HAIKU if other == name else SONNET for other in PURPOSE_MODELS})
                self.assertEqual(fresh.CODER_MODEL, SONNET)

    def test_the_reader_and_the_checker_each_take_an_effort_of_their_own(self):
        for name in ('READER_EFFORT', 'CHECKER_EFFORT'):
            with self.subTest(setting=name):
                self.assertEqual(getattr(fresh_settings(CPT_STUDIO_CODING_EFFORT='medium'), name), 'medium')
            for value in sorted(catalog.EFFORTS):
                with self.subTest(setting=name, value=value):
                    fresh = fresh_settings(**{f'CPT_STUDIO_{name}': value})
                    self.assertEqual((getattr(fresh, name), fresh.CODING_EFFORT), (value, 'high'))
            for value in ('', 'HIGH', 'ultra', 'off', ' low', 'adaptive'):
                with self.subTest(setting=name, refused=value), self.assertRaisesRegex(
                        RuntimeError, f'CPT_STUDIO_{name} must be low, medium, high, xhigh or max'):
                    fresh_settings(**{f'CPT_STUDIO_{name}': value})
        both = fresh_settings(CPT_STUDIO_READER_EFFORT='low', CPT_STUDIO_CHECKER_EFFORT='max')
        self.assertEqual((both.READER_EFFORT, both.CHECKER_EFFORT, both.CODING_EFFORT), ('low', 'max', 'high'))
        self.assertEqual(settings.CODING_EFFORTS, catalog.EFFORTS)

    def test_the_prompt_cache_is_off_or_on(self):
        self.assertEqual(fresh_settings(CPT_STUDIO_PROMPT_CACHE='on').PROMPT_CACHE, 'on')
        self.assertEqual(fresh_settings(CPT_STUDIO_PROMPT_CACHE='off').PROMPT_CACHE, 'off')
        for value in ('', 'ON', 'Off', '1', 'true', 'yes', ' on'):
            with self.subTest(refused=value), self.assertRaisesRegex(RuntimeError,
                                                                     'CPT_STUDIO_PROMPT_CACHE must be off or on'):
                fresh_settings(CPT_STUDIO_PROMPT_CACHE=value)


# --- 2. the catalog ---------------------------------------------------------------------------------------------------

DOCUMENTED = {  # (max output, server-side fallback, permitted fallback targets, cache minimum), read 2026-12-20
    FABLE: (128_000, True, ('claude-fable-5-1', 'claude-opus-5', 'claude-opus-4-8'), 512),
    OPUS: (128_000, True, ('claude-opus-5', 'claude-opus-4-8'), 512),
    SONNET: (128_000, True, ('claude-sonnet-5',), 512),
    HAIKU: (128_000, False, (), 512),
    OPUS_5_6: (128_000, True, ('claude-opus-5-5', 'claude-opus-5', 'claude-opus-4-8'), 512),  # read 2026-12-21
}


class CatalogTests(SimpleTestCase):
    def test_what_the_documentation_says_of_each_current_model(self):
        self.assertEqual(set(DOCUMENTED), set(catalog.CURRENT))
        for model, (top, fallback, targets, minimum) in DOCUMENTED.items():
            with self.subTest(model=model):
                facts = catalog.current(model)
                self.assertEqual((facts.max_output, facts.server_fallback, facts.fallback_targets, facts.cache_minimum),
                                 (top, fallback, targets, minimum))
                self.assertEqual(facts.efforts, {'low', 'medium', 'high', 'xhigh', 'max'})
                self.assertEqual((facts.citations, facts.pdf, facts.thinks_by_default), (True, True, True))

    def test_every_model_a_send_or_its_fallback_may_run_on_has_facts_and_rates(self):
        targets = {target for model in catalog.CURRENT for target in catalog.FACTS[model].fallback_targets}
        # claude-opus-5-6 may fall back on claude-opus-5-5, which a send may name too
        self.assertEqual(targets - set(catalog.CURRENT), set(catalog.FALLBACK_ONLY))
        self.assertEqual(targets & set(catalog.CURRENT), {OPUS})
        self.assertEqual(set(catalog.FACTS), set(catalog.CURRENT) | set(catalog.FALLBACK_ONLY))
        self.assertEqual(set(pricing.MODEL_RATES), set(catalog.FACTS))
        self.assertFalse(catalog.FACTS['claude-opus-4-8'].thinks_by_default)  # its default is "Off"

    def test_a_model_nobody_read_the_documentation_of_is_refused(self):
        for model in ('claude-opus-4-7', 'gpt-5', '', None, 'claude-fable-5-1'):
            with self.subTest(model=model), self.assertRaises(ValueError):
                catalog.current(model)
        self.assertIs(catalog.facts('claude-fable-5-1'), catalog.FACTS['claude-fable-5-1'])  # a target: facts only
        with self.assertRaises(ValueError):
            catalog.facts('claude-opus-4-7')


# --- 3. the request ---------------------------------------------------------------------------------------------------

class RequestTests(SimpleTestCase):
    def test_every_default_builds_release_4_7_s_request(self):
        document = pdf_document()
        for effort in sorted(catalog.EFFORTS):
            with self.subTest(effort=effort):
                made = client.build_request(system=prompts.READER_SYSTEM, document=document, instruction=INSTRUCTION,
                                            effort=effort)
                sent, stored = release_4_7_body(document.block, effort), release_4_7_body(document.stored_block, effort)
                self.assertEqual(client.canonical(made.params), client.canonical(sent))
                self.assertEqual(list(made.params), list(sent))  # its keyword arguments in release 4.7's order
                self.assertEqual(made.stored, stored)
                self.assertEqual((made.sha256, made.attempts),
                                 (hashlib.sha256(client.canonical(stored)).hexdigest(), 2))
                self.assertEqual(made, build(FABLE, effort, cache=False))

    def test_each_current_model_is_sent_its_own_request(self):
        for model in catalog.CURRENT:
            with self.subTest(model=model):
                made = build(model)
                self.assertEqual((made.params['model'], made.stored['model'], made.params['max_tokens']),
                                 (model, model, 96_000))
                if catalog.FACTS[model].server_fallback:
                    self.assertEqual((made.params['betas'], made.params['fallbacks'], made.attempts),
                                     ([BETA], 'default', 2))
                else:
                    self.assertEqual(made.attempts, 1)
                counted = client.count_params(made)
                self.assertEqual(counted, {key: made.params[key] for key in client.COUNT_KEYS if key in made.params})
                self.assertEqual(counted['model'], model)
        self.assertEqual(len({build(model).sha256 for model in catalog.CURRENT}), 5)

    def test_claude_haiku_5_5_is_sent_no_fallbacks_and_one_attempt(self):
        made = build(HAIKU)
        self.assertEqual(set(made.params), {'model', 'max_tokens', 'system', 'messages', 'output_config'})
        self.assertEqual(set(client.count_params(made)), {'model', 'system', 'messages', 'output_config'})
        self.assertEqual(made.attempts, 1)

    def test_no_model_named_is_the_coder_model(self):
        self.assertEqual(build().params['model'], FABLE)
        with override_settings(CODER_MODEL=OPUS):
            self.assertEqual(build().params['model'], OPUS)
            self.assertEqual(build(SONNET).params['model'], SONNET)

    def test_a_model_or_an_effort_the_documentation_does_not_give_is_refused(self):
        for model in ('claude-opus-4-8', 'claude-fable-5-1', 'gpt-5', ''):
            with self.subTest(model=model), self.assertRaises(ValueError):
                build(model)
        with self.assertRaises(ValueError):
            build(effort='adaptive')
        lower = dataclasses.replace(catalog.FACTS[SONNET], efforts=frozenset({'low', 'medium', 'high'}))
        with mock.patch.dict(catalog.FACTS, {SONNET: lower}):
            with self.assertRaisesRegex(ValueError, "claude-sonnet-5-5 takes no effort 'max'"):
                build(SONNET, 'max')
            self.assertEqual(build(SONNET, 'high').params['output_config'], {'effort': 'high'})

    def test_a_request_asks_no_more_output_than_its_model_gives(self):
        smaller = dataclasses.replace(catalog.FACTS[HAIKU], max_output=64_000)
        with mock.patch.dict(catalog.FACTS, {HAIKU: smaller}):
            made = build(HAIKU)
        self.assertEqual(made.params['max_tokens'], 64_000)
        self.assertEqual(pricing.send_worst_case_usd(1_000, made), pricing.worst_case_usd(1_000, 64_000, model=HAIKU))


class FakeSDK:
    """The SDK client's count and stream, recording what each is asked."""

    def __init__(self, made, **kwargs):
        self.kwargs, self.counts, self.streams = kwargs, [], []
        self.beta = SimpleNamespace(messages=SimpleNamespace(count_tokens=self.count_tokens, stream=self.stream))
        made.append(self)

    def count_tokens(self, **params):
        self.counts.append(params)
        return SimpleNamespace(input_tokens=1_234)

    def stream(self, **params):
        self.streams.append(params)
        raise RuntimeError('synthetic: nothing is streamed here')

    def close(self):
        pass


class CountTests(SimpleTestCase):
    def coder(self, made):
        return client.LiveCoder(credentials_file='(synthetic: the loader is replaced)', read_timeout=5,
                                sdk=lambda **kwargs: FakeSDK(made, **kwargs))

    def test_the_count_and_the_send_carry_the_requests_own_model(self):
        for model in catalog.CURRENT:
            with self.subTest(model=model), mock.patch.object(client.fable_credentials, 'load', return_value=SYNTHETIC):
                made, request = [], build(model)
                coder = self.coder(made)
                self.assertEqual(coder.count_input_tokens(request), 1_234)
                coder.send(request)
                counted, sent = made[0].counts[0], made[1].streams[0]
                self.assertEqual({key: value for key, value in counted.items() if key != 'timeout'},
                                 client.count_params(request))
                self.assertEqual((counted['model'], sent), (model, request.params))

    def test_the_control_count_is_asked_with_the_refused_requests_model(self):
        control = {'model': FABLE, 'system': client.CONTROL_SYSTEM,
                   'messages': [{'role': 'user', 'content': [{'type': 'text', 'text': client.CONTROL_TEXT}]}],
                   'output_config': {'effort': 'high'}, 'betas': [BETA]}
        self.assertEqual(client.control_params('high'), control)  # release 4.6's, by default
        self.assertEqual(client.control_sha256('high'), hashlib.sha256(client.canonical(control)).hexdigest())
        self.assertEqual(client.control_sha256('high'), client.control_sha256('high', FABLE))
        for model in catalog.CURRENT:
            with self.subTest(model=model):
                params = client.control_params('high', model)
                self.assertEqual(params['model'], model)
                self.assertEqual('betas' in params, catalog.FACTS[model].server_fallback)
        self.assertEqual(len({client.control_sha256('high', model) for model in catalog.CURRENT}), 5)
        made = []
        with mock.patch.object(client.fable_credentials, 'load', return_value=SYNTHETIC):
            self.assertIsNone(self.coder(made).count_control('low', SONNET))
        (asked,) = made[0].counts
        self.assertEqual({key: value for key, value in asked.items() if key != 'timeout'},
                         client.control_params('low', SONNET))


# --- 4. each purpose through its shipped path -------------------------------------------------------------------------

class ControlRecorder(f.FakeCoder):
    """A live-like coder whose every count the API refused with ``refusal`` and whose control count answers
    ``control``, recording each (effort, model) it was asked at."""

    def __init__(self, refusal, control, **answers):
        super().__init__(**answers)
        self.refusal, self.control, self.controls = refusal, control, []

    def count_input_tokens(self, request):
        self.counts.append(request)
        self.refused_count = self.refusal
        return None

    def count_control(self, effort, model=client.MODEL):
        self.controls.append((effort, model))
        return self.control


def refused(status, error_type):
    return client.CountRefusal(http_status=status, error_type=error_type, error_code='',
                               detail=f'{error_type} (HTTP {status}): in memory: refused')


class CoderRoutingTests(TestCase):
    """The reader and the checker through the shipped job path (studio.jobs._code and _send)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.originals = tempfile.TemporaryDirectory()
        cls.override = override_settings(ORIGINALS_DIR=Path(cls.originals.name))
        cls.override.enable()

    @classmethod
    def tearDownClass(cls):
        cls.override.disable()
        cls.originals.cleanup()
        super().tearDownClass()

    def setUp(self):
        self.ws = f.workspace()
        self.user = f.member(self.ws)
        self.enc = f.encounter(self.ws, self.user, service_date='2026-10-05', insurance='medicare')
        self.rev = f.upload(self.enc, self.user)

    def fake(self):
        return f.FakeCoder(reader=f.succeeded(f.reader_message(f.reader_result([f.code('45385', 'ready')]))),
                           checker=f.succeeded(f.checker_message(f.checker_result([f.review('45385', 'agree',
                                                                                             line='L1')]))))

    def code(self, coder):
        with mock.patch.object(client, 'coder', return_value=coder):
            round_ = jobs.start_round(self.enc, self.rev, Round.UPLOAD, self.user)
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        return round_

    def runs(self):
        return list(Run.objects.filter(encounter=self.enc).order_by('created_at', 'pk'))

    def assert_sent_as(self, fake, expected):
        """Each send's (role, model, effort, attempts) as ``expected``; each counted with the very request it sent;
        each run recording its request's model, effort, attempts and worst case."""
        self.assertEqual([(role, request.params['model'], request.params['output_config']['effort'], request.attempts)
                          for role, request in fake.calls], expected)
        self.assertEqual([request for _, request in fake.calls], fake.counts)
        runs = self.runs()
        self.assertEqual(len(runs), len(expected))
        for run, (_, request) in zip(runs, fake.calls):
            self.assertEqual((run.requested_model, run.scope['effort'], run.scope['attempts'], run.scope['worst_usd'],
                              run.request_sha256),
                             (request.params['model'], request.params['output_config']['effort'], request.attempts,
                              pricing.usd(pricing.send_worst_case_usd(f.COUNTED, request)), request.sha256))
        return runs

    def test_by_default_both_reads_are_release_4_7_s(self):
        fake = self.fake()
        self.assertEqual(self.code(fake).state, Round.DONE)
        reader, checker = self.assert_sent_as(fake, [('reader', FABLE, 'high', 2), ('checker', FABLE, 'high', 2)])
        two = pricing.worst_case_usd(f.COUNTED, 96_000, attempts=2)
        self.assertEqual((reader.scope['worst_usd'], checker.scope['worst_usd']), (pricing.usd(two),) * 2)
        # the one figure the defaults move: the fallback attempt reserved at claude-fable-5-1's rates, the most
        # expensive model it may run on - release 4.7 reserved $8.544, its fallback at claude-fable-5-2's
        self.assertEqual(two, Decimal('9.708'))
        self.assertEqual(jobs.run_cost(reader), Decimal('0.216'))  # 12,000 and 3,000 tokens at $8 and $40

    @override_settings(MODEL_READER=OPUS, READER_EFFORT='medium', MODEL_CHECKER=HAIKU, CHECKER_EFFORT='low')
    def test_the_reader_and_the_checker_each_send_their_own_model_and_effort(self):
        fake = self.fake()
        self.assertEqual(self.code(fake).state, Round.DONE)
        reader, checker = self.assert_sent_as(fake, [('reader', OPUS, 'medium', 2), ('checker', HAIKU, 'low', 1)])
        self.assertNotIn('fallbacks', fake.calls[1][1].params)
        # each run priced at its own model's rates: 12,000 and 3,000 tokens at $4 and $20, then at $0.10 and $0.50
        self.assertEqual((jobs.run_cost(reader), jobs.run_cost(checker)), (Decimal('0.108'), Decimal('0.0027')))

    @override_settings(MODEL_READER=SONNET)
    def test_a_refused_count_is_checked_with_the_refused_requests_model(self):
        coder = ControlRecorder(refused(400, 'invalid_request_error'), refused(400, 'invalid_request_error'))
        round_ = self.code(coder)
        self.assertEqual((round_.state, round_.failure_kind), (Round.FAILED, 'hold'))
        self.assertEqual(coder.controls, [('high', SONNET)])
        (run,) = self.runs()
        self.assertEqual((run.purpose, run.requested_model), (jobs.COUNT_REFUSED, SONNET))
        self.assertEqual(models.InterpreterHold.objects.get(run=run).reason, 'account')
        control = models.AuditEvent.objects.get(encounter=self.enc, event='provider.counting',
                                                data__purpose=jobs.COUNT_CONTROL)
        self.assertEqual(control.data['request_sha256'], client.control_sha256('high', SONNET))

    @override_settings(PROMPT_CACHE='on')
    def test_with_the_cache_on_each_read_marks_its_system_text_and_the_round_is_coded(self):
        fake = self.fake()
        self.assertEqual(self.code(fake).state, Round.DONE)
        self.assertEqual(fake.roles(), ['reader', 'checker'])
        for (role, request), system in zip(fake.calls, (prompts.READER_SYSTEM, prompts.CHECKER_SYSTEM)):
            with self.subTest(role=role):
                self.assertEqual(request.params['system'], [{'type': 'text', 'text': system,
                                                             'cache_control': {'type': 'ephemeral'}}])
                self.assertEqual(request.stored['system'], request.params['system'])
        for run in self.runs():
            self.assertEqual(run.scope['worst_usd'],
                             pricing.usd(pricing.worst_case_usd(f.COUNTED, 96_000, attempts=2, cache_write=True)))


class SpecialtyRoutingTests(checked.CheckCase):
    @override_settings(MODEL_SPECIALTY=SONNET, SPECIALTY_CHECK_EFFORT='low')
    def test_the_specialty_checks_reads_send_its_own_model(self):
        enc = self.document(checked.GI_NOTE)
        fake = self.answers(checked.ours(), checked.ours())
        self.run_next()
        reads = [(role, request) for role, request in fake.calls if role in f.SPECIALTY_ROLES]
        self.assertEqual([role for role, _ in reads], ['specialty_text', 'specialty_pages'])
        self.assertEqual({(request.params['model'], request.params['output_config']['effort'], request.attempts)
                          for _, request in reads}, {(SONNET, 'low', 2)})
        self.assertEqual([(role, request.params['model']) for role, request in fake.calls if role in f.ROLES],
                         [('reader', FABLE), ('checker', FABLE)])
        runs = Run.objects.filter(encounter=enc, purpose__in=fable_specialty.PURPOSES)
        self.assertEqual(sorted(run.requested_model for run in runs), [SONNET, SONNET])


@quoted.ON
class QuoteCheckRoutingTests(quoted.QuoteCheckCase):
    @override_settings(MODEL_QUOTE_CHECK=HAIKU, QUOTE_CHECK_EFFORT='medium')
    def test_the_quote_check_sends_its_own_model(self):
        self.document()
        fake = self.fake([quoted.line('45385', 'ready', quoted.quote(quoted.Q1, 1))],
                         check=f.quote_check_answering('as_written'))
        self.assertEqual(self.code(fake).state, Round.DONE)
        self.assertEqual(fake.roles(), ['reader', 'checker', 'quote_check'])
        (check,) = [request for role, request in fake.calls if role == 'quote_check']
        self.assertEqual((check.params['model'], check.params['output_config'], check.attempts),
                         (HAIKU, {'effort': 'medium'}, 1))
        self.assertEqual([request.params['model'] for role, request in fake.calls if role != 'quote_check'],
                         [FABLE, FABLE])
        (run,) = self.check_runs()
        self.assertEqual((run.requested_model, run.scope['worst_usd']),
                         (HAIKU, pricing.usd(pricing.send_worst_case_usd(f.COUNTED, check))))


@step.SHOW
class AnswerRoutingTests(step.StepCase):
    @override_settings(MODEL_ANSWER=OPUS, ANSWER_EFFORT='low')
    def test_the_document_search_sends_its_own_model(self):
        fake = self.fake(answer_finder=step.finder(), answer_checker=step.checker())
        round_, _ = self.code(fake)
        self.assertEqual(fake.roles(), ['reader', 'checker', 'answer_finder', 'answer_checker'])
        sent = dict(fake.calls)
        self.assertEqual({(sent[role].params['model'], sent[role].params['output_config']['effort'])
                          for role in ('answer_finder', 'answer_checker')}, {(OPUS, 'low')})
        self.assertEqual((sent['reader'].params['model'], sent['checker'].params['model']), (FABLE, FABLE))
        self.assertEqual({run.requested_model for run in self.answer_runs(round_)}, {OPUS})


class DateRoutingTests(flow.BulkCase):
    @override_settings(MODEL_DATE=SONNET, CODING_EFFORT='medium')
    def test_the_date_reads_send_their_own_model_at_the_coders_effort(self):
        self.uploaded(b.note('POST-OPERATIVE VISIT (synthetic)', 'Seen on 10/14/2026.', 'Date of surgery: 09/16/2026'))
        coder = self.use(b.DateCoder(b.answered({'date': '2026-09-16', 'quote': 'Date of surgery: 09/16/2026'}),
                                     view=b.seen('2026-10-14', 'Seen on 10/14/2026.'),
                                     referee=b.ruled('2026-10-14', 'Seen on 10/14/2026.')))
        self.assertEqual(self.run_date().result, {'date': 'settled', 'source': bulk.REFEREE})
        self.assertEqual(coder.models(), [('a', SONNET), ('b', SONNET), ('c', SONNET)])
        self.assertEqual({request.params['output_config']['effort'] for request in coder.sent}, {'medium'})
        runs = list(Run.objects.filter(purpose__in=bulk.DATE_PURPOSES).order_by('created_at', 'pk'))
        self.assertEqual([run.requested_model for run in runs], [SONNET] * 3)
        self.assertEqual([run.scope['worst_usd'] for run in runs],
                         [pricing.usd(pricing.send_worst_case_usd(2_000, request)) for request in coder.sent])


# --- 5. pricing -------------------------------------------------------------------------------------------------------

DOCUMENTED_RATES = {  # input, 5-minute write, 1-hour write, cache read, output - US dollars a million tokens
    FABLE: ('8.00', '10.00', '16.00', '0.20', '40.00'),
    OPUS: ('4.00', '5.00', '8.00', '0.20', '20.00'),
    OPUS_5_6: ('4.00', '5.00', '8.00', '0.20', '20.00'),
    SONNET: ('2.00', '2.50', '4.00', '0.10', '10.00'),
    HAIKU: ('0.10', '0.125', '0.20', '0.01', '0.50'),
    'claude-fable-5-1': ('10.00', '12.50', '20.00', '0.25', '50.00'),
    'claude-opus-5': ('5.00', '6.25', '10.00', '0.50', '25.00'),
    'claude-opus-4-8': ('5.00', '6.25', '10.00', '0.50', '25.00'),
    'claude-sonnet-5': ('2.00', '2.50', '4.00', '0.20', '10.00'),
}
HAIKU_LONG = ('0.50', '0.625', '1.00', '0.05', '2.50')  # claude-haiku-5-5's for a prompt over 100,000 tokens
MILLION = 1_000_000


class PricingTests(SimpleTestCase):
    def test_each_models_rates_are_the_documented_ones(self):
        self.assertEqual(set(pricing.MODEL_RATES), set(DOCUMENTED_RATES))
        for model, rates in DOCUMENTED_RATES.items():
            with self.subTest(model=model):
                self.assertEqual(pricing.MODEL_RATES[model], dict(zip(pricing.KINDS, map(Decimal, rates))))
        self.assertEqual(pricing.LONG_PROMPT, {HAIKU: (100_000, dict(zip(pricing.KINDS, map(Decimal, HAIKU_LONG))))})
        self.assertIs(pricing.RATES, pricing.MODEL_RATES[FABLE])

    def test_a_usage_is_priced_at_its_run_models_rates_each_kind_at_its_own(self):
        # a prompt of 100,000 tokens - 40,000 uncached, 30,000 written to the cache, 30,000 read from it - and 7,000
        # out: under claude-haiku-5-5's longer prompts, so every model's first rates
        usage = {'input_tokens': 40_000, 'cache_creation_input_tokens': 30_000, 'cache_read_input_tokens': 30_000,
                 'output_tokens': 7_000}
        split = {**usage, 'cache_creation': {'ephemeral_5m_input_tokens': 10_000, 'ephemeral_1h_input_tokens': 20_000}}
        for model in catalog.CURRENT:
            given, write, write_1h, read, output = map(Decimal, DOCUMENTED_RATES[model])
            with self.subTest(model=model):
                self.assertEqual(pricing.cost_usd(usage, model),
                                 (40_000 * given + 30_000 * write + 30_000 * read + 7_000 * output) / MILLION)
                self.assertEqual(pricing.cost_usd(split, model), (40_000 * given + 10_000 * write + 20_000 * write_1h
                                                                  + 30_000 * read + 7_000 * output) / MILLION)
        self.assertEqual(pricing.cost_usd({'input_tokens': 12_000, 'output_tokens': 3_000}), Decimal('0.216'))

    def test_a_cache_split_that_does_not_add_up_cannot_be_priced(self):
        def written(split):
            return {'input_tokens': 1, 'output_tokens': 1, 'cache_creation_input_tokens': 10, 'cache_creation': split}
        for split in ({'ephemeral_5m_input_tokens': 4, 'ephemeral_1h_input_tokens': 5},
                      {'ephemeral_1h_input_tokens': 9},
                      {'ephemeral_5m_input_tokens': -1, 'ephemeral_1h_input_tokens': 11}, [10, 0], 'ten',
                      {'ephemeral_5m_input_tokens': 10.0}):
            with self.subTest(split=split):
                self.assertIsNone(pricing.cost_usd(written(split)))
        # a split naming one lifetime alone adds up when that one holds every write: $8, then $10 or $16, then $40
        self.assertEqual(pricing.cost_usd(written({'ephemeral_5m_input_tokens': 10})), Decimal('0.000148'))
        self.assertEqual(pricing.cost_usd(written({'ephemeral_1h_input_tokens': 10})), Decimal('0.000208'))
        self.assertEqual(pricing.cost_usd({'input_tokens': 0, 'output_tokens': 0, 'cache_creation_input_tokens': 0,
                                           'cache_creation': {}}), 0)
        self.assertEqual(pricing.cost_usd({'input_tokens': 0, 'output_tokens': 0, 'cache_creation': None}), 0)

    def test_each_attempt_is_priced_at_its_own_models_rates(self):
        attempts = {'iterations': [
            {'type': 'message', 'model': FABLE, 'input_tokens': MILLION, 'output_tokens': MILLION},
            {'type': 'fallback_message', 'model': 'claude-opus-4-8', 'input_tokens': MILLION,
             'output_tokens': MILLION}]}
        self.assertEqual(pricing.cost_usd(attempts), Decimal(48 + 30))
        self.assertEqual(pricing.cost_usd(attempts, SONNET), Decimal(48 + 30))  # each names its own model
        unnamed = {'iterations': [{'type': 'message', 'input_tokens': MILLION, 'output_tokens': MILLION},
                                  {'type': 'fallback_message', 'model': 'claude-sonnet-5', 'input_tokens': MILLION,
                                   'output_tokens': MILLION}]}
        self.assertEqual(pricing.cost_usd(unnamed, SONNET), Decimal(12 + 12))  # unnamed: the run's model
        self.assertEqual(pricing.cost_usd(unnamed, OPUS), Decimal(24 + 12))
        for model in ('claude-opus-4-7', 'gpt-5', 7, ''):
            with self.subTest(model=model):
                named = {'iterations': [{'type': 'message', 'model': model, 'input_tokens': 1, 'output_tokens': 1}]}
                self.assertIsNone(pricing.cost_usd(named))
                self.assertIsNone(pricing.cost_usd({'input_tokens': 1, 'output_tokens': 1}, model))

    def test_claude_haiku_5_5_is_priced_by_its_prompts_length_cache_reads_and_writes_included(self):
        for prompt, cached, rates in ((100_000, 0, DOCUMENTED_RATES[HAIKU]), (100_001, 0, HAIKU_LONG),
                                      (60_000, 40_000, DOCUMENTED_RATES[HAIKU]), (60_000, 40_001, HAIKU_LONG)):
            with self.subTest(prompt=prompt, cached=cached):
                given, _, _, read, output = map(Decimal, rates)
                usage = {'input_tokens': prompt, 'cache_read_input_tokens': cached, 'output_tokens': 1_000}
                self.assertEqual(pricing.cost_usd(usage, HAIKU),
                                 (prompt * given + cached * read + 1_000 * output) / MILLION)
        written = {'input_tokens': 50_000, 'cache_creation_input_tokens': 50_001, 'output_tokens': 0}
        self.assertEqual(pricing.cost_usd(written, HAIKU),
                         (50_000 * Decimal('0.50') + 50_001 * Decimal('0.625')) / MILLION)

    def test_the_worst_case_of_each_model(self):
        # one attempt: the count and the margin at the input rate, max_tokens at the output rate
        self.assertEqual(pricing.worst_case_usd(4_000, 96_000), (Decimal(6_000) * 8 + Decimal(96_000) * 40) / MILLION)
        # a fallback attempt reads the first's partial answer too, at the most expensive model it may run on
        cases = {  # model: (attempts, the first attempt's input and output rates, the later's)
            FABLE: (2, ('8', '40'), ('10', '50')),  # claude-fable-5-1's: more than claude-fable-5-2's own
            OPUS: (2, ('4', '20'), ('5', '25')),  # claude-opus-5's and claude-opus-4-8's
            OPUS_5_6: (2, ('4', '20'), ('5', '25')),  # the same two's: claude-opus-5-5's are its own
            SONNET: (2, ('2', '10'), ('2', '10')),  # claude-sonnet-5's
            HAIKU: (1, ('0.10', '0.50'), None),  # no server-side fallback: one attempt
        }
        for model, (attempts, first, later) in cases.items():
            with self.subTest(model=model):
                expected = Decimal(22_000) * Decimal(first[0]) + Decimal(96_000) * Decimal(first[1])
                if later:
                    expected += Decimal(22_000 + 96_000) * Decimal(later[0]) + Decimal(96_000) * Decimal(later[1])
                self.assertEqual(pricing.send_worst_case_usd(20_000, build(model)), expected / MILLION)
                self.assertEqual(build(model).attempts, attempts)
        # claude-haiku-5-5 at a prompt over 100,000 tokens, the margin included: its longer prompts' rates
        self.assertEqual(pricing.worst_case_usd(98_001, 96_000, model=HAIKU),
                         (Decimal(100_001) * Decimal('0.50') + Decimal(96_000) * Decimal('2.50')) / MILLION)
        self.assertEqual(pricing.worst_case_usd(98_000, 96_000, model=HAIKU),
                         (Decimal(100_000) * Decimal('0.10') + Decimal(96_000) * Decimal('0.50')) / MILLION)

    def test_no_answer_a_send_may_bill_passes_its_worst_case(self):
        # the most each model's two attempts can bill, the fallback on each model it may run on
        counted, top = 20_000, 96_000
        for model in (FABLE, OPUS, SONNET, OPUS_5_6):
            worst = pricing.send_worst_case_usd(counted, build(model))
            for target in catalog.FACTS[model].fallback_targets:
                with self.subTest(model=model, target=target):
                    most = {'iterations': [
                        {'type': 'message', 'model': model, 'input_tokens': counted + 2_000, 'output_tokens': top},
                        {'type': 'fallback_message', 'model': target, 'input_tokens': counted + 2_000 + top,
                         'output_tokens': top}]}
                    self.assertLessEqual(pricing.cost_usd(most, model), worst)
            self.assertEqual(max(pricing.cost_usd({'iterations': [
                {'type': 'message', 'model': model, 'input_tokens': counted + 2_000, 'output_tokens': top},
                {'type': 'fallback_message', 'model': target, 'input_tokens': counted + 2_000 + top,
                 'output_tokens': top}]}, model) for target in catalog.FACTS[model].fallback_targets), worst)

    def test_a_worst_case_needs_a_model_with_rates(self):
        for model in ('claude-opus-4-7', 'gpt-5'):
            with self.subTest(model=model), self.assertRaises(ValueError):
                pricing.worst_case_usd(1_000, 96_000, model=model)
        with mock.patch.dict(pricing.MODEL_RATES):
            del pricing.MODEL_RATES['claude-fable-5-1']
            # one attempt needs its own model's rates alone; a fallback's, every model it may run on
            self.assertEqual(pricing.worst_case_usd(1_000, 96_000),
                             (Decimal(3_000) * 8 + Decimal(96_000) * 40) / MILLION)
            with self.assertRaises(ValueError):
                pricing.worst_case_usd(1_000, 96_000, attempts=2)

    def test_a_run_is_priced_at_its_requested_model(self):
        usage = f.usage()  # 12,000 and 3,000 tokens
        for model, cost in ((FABLE, '0.216'), (OPUS, '0.108'), (SONNET, '0.054'), (HAIKU, '0.0027'), ('', '0.216')):
            with self.subTest(model=model):
                self.assertEqual(jobs.run_cost(SimpleNamespace(usage=usage, requested_model=model)), Decimal(cost))
        self.assertIsNone(jobs.run_cost(SimpleNamespace(usage=usage, requested_model='claude-opus-4-7')))
        self.assertEqual(pricing.estimate(usage, SONNET), {'estimated_usd': '0.054000', 'basis': pricing.BASIS})


# --- 6. the prompt cache ----------------------------------------------------------------------------------------------

def markers(value) -> int:
    """How many cache_control keys ``value`` holds, at any depth."""
    if isinstance(value, dict):
        return ('cache_control' in value) + sum(markers(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return sum(markers(item) for item in value)
    return 0


def every_purposes_request(document):
    """{purpose: request} of each send's builder, as its shipped caller builds it (the settings in force)."""
    practice = [('gastroenterology', 'Gastroenterology')]
    sent = [{'id': 'Q1', 'page': 1, 'quotation': 'Polyp removed by cold snare.'}]
    return {
        'reader': client.build_request(system=prompts.READER_SYSTEM, document=document, instruction=INSTRUCTION,
                                       effort=settings.READER_EFFORT, model=settings.MODEL_READER),
        'specialty': fable_specialty.request(document, purpose=fable_specialty.TEXT, practice=practice,
                                             effort=settings.SPECIALTY_CHECK_EFFORT, model=settings.MODEL_SPECIALTY),
        'quote check': fable_quotecheck.request(document, sent=sent, effort=settings.QUOTE_CHECK_EFFORT,
                                                model=settings.MODEL_QUOTE_CHECK),
        'finder': fable_answers.finder_request(document=document, questions=[], rows=[], context={},
                                               effort=settings.ANSWER_EFFORT, model=settings.MODEL_ANSWER),
        'date read': dates.build_read_request(document),
    }


class PromptCacheTests(SimpleTestCase):
    def test_off_marks_nothing(self):
        for purpose, request in every_purposes_request(pdf_document()).items():
            with self.subTest(purpose=purpose):
                self.assertEqual((markers(request.params), markers(request.stored)), (0, 0))
                self.assertIsInstance(request.params['system'], str)
                self.assertFalse(pricing.cache_marked(request.params))

    def test_on_marks_the_system_text_and_nothing_else(self):
        marked, plain = build(cache=True), build(cache=False)
        mark = [{'type': 'text', 'text': prompts.READER_SYSTEM, 'cache_control': {'type': 'ephemeral'}}]
        self.assertEqual((marked.params['system'], marked.stored['system']), (mark, mark))
        self.assertEqual((markers(marked.params), markers(marked.stored)), (1, 1))
        self.assertEqual({key: value for key, value in marked.params.items() if key != 'system'},
                         {key: value for key, value in plain.params.items() if key != 'system'})
        self.assertNotIn('cache_control', marked.params['messages'][0]['content'][0])  # the document: unmarked
        self.assertNotEqual(marked.sha256, plain.sha256)
        self.assertEqual(client.count_params(marked)['system'], mark)  # the count takes the marker as it is
        self.assertEqual(f.system_text(marked.params['system']), prompts.READER_SYSTEM)
        self.assertEqual(f.role_of(marked.stored['system']), 'reader')

    @override_settings(PROMPT_CACHE='on')
    def test_the_setting_marks_every_purposes_system_text(self):
        for purpose, request in every_purposes_request(pdf_document()).items():
            with self.subTest(purpose=purpose):
                (block,) = request.params['system']
                self.assertEqual((set(block), block['type'], block['cache_control']),
                                 ({'type', 'text', 'cache_control'}, 'text', {'type': 'ephemeral'}))
                self.assertEqual(markers(request.params), 1)
        self.assertEqual(markers(build(cache=False).params), 0)  # a caller may still say off

    def test_a_marked_request_reserves_its_prompt_at_the_cache_write_rate(self):
        marked, plain = build(cache=True), build(cache=False)
        self.assertEqual(pricing.send_worst_case_usd(10_000, marked),
                         pricing.worst_case_usd(10_000, 96_000, attempts=2, cache_write=True))
        self.assertEqual(pricing.send_worst_case_usd(10_000, plain), pricing.worst_case_usd(10_000, 96_000, attempts=2))
        self.assertGreater(pricing.send_worst_case_usd(10_000, marked), pricing.send_worst_case_usd(10_000, plain))
        self.assertEqual(pricing.worst_case_usd(4_000, 96_000, cache_write=True),
                         (Decimal(6_000) * 10 + Decimal(96_000) * 40) / MILLION)


# --- 7. the worker's start --------------------------------------------------------------------------------------------

START_PROBE = r'''
import dataclasses, sys
import django
django.setup()
from studio.fable import catalog
if sys.argv[1] == 'narrowed':
    catalog.FACTS['claude-sonnet-5-5'] = dataclasses.replace(catalog.FACTS['claude-sonnet-5-5'],
                                                             efforts=frozenset({'low', 'medium', 'high'}))
try:
    import studio.fable.client  # what the worker's start loads (studio/management/commands/run_worker.py)
except Exception as exc:
    print('REFUSED', type(exc).__name__, exc)
    sys.exit(3)
print('LOADED')
'''


class StartupCheckTests(SimpleTestCase):
    def test_the_defaults_and_every_current_model_on_every_purpose_pass(self):
        self.assertEqual(client.configuration_problems(), [])
        client.check_configuration()
        for model in catalog.CURRENT:
            for cache in ('off', 'on'):
                with self.subTest(model=model, cache=cache), override_settings(
                        **dict.fromkeys(MODEL_SETTINGS, model), PROMPT_CACHE=cache, READER_EFFORT='max',
                        CHECKER_EFFORT='low'):
                    self.assertEqual(client.configuration_problems(), [])

    def test_each_combination_the_documentation_does_not_allow_is_refused(self):
        def narrowed(model, **changes):
            return mock.patch.dict(catalog.FACTS, {model: dataclasses.replace(catalog.FACTS[model], **changes)})
        unpriced = dict(pricing.MODEL_RATES)
        del unpriced['claude-sonnet-5']  # claude-sonnet-5-5's one fallback target
        nothing = contextlib.nullcontext()
        cases = (
            ('an effort', narrowed(SONNET, efforts=frozenset({'low'})),
             {'MODEL_CHECKER': SONNET, 'CHECKER_EFFORT': 'max'},
             "checker: claude-sonnet-5-5 takes no effort 'max' (CHECKER_EFFORT)"),
            ('citations', narrowed(HAIKU, citations=False), {'MODEL_SPECIALTY': HAIKU},
             'specialty check: claude-haiku-5-5 takes no PDF document block with citations'),
            ('PDFs', narrowed(HAIKU, pdf=False), {'MODEL_QUOTE_CHECK': HAIKU},
             'quote check: claude-haiku-5-5 takes no PDF document block with citations'),
            ('thinking', narrowed(OPUS, thinks_by_default=False), {'MODEL_ANSWER': OPUS},
             'document search: claude-opus-5-5 does not think when a request omits thinking'),
            ('the cache', narrowed(SONNET, cache_minimum=None), {'MODEL_DATE': SONNET, 'PROMPT_CACHE': 'on'},
             'date reads: claude-sonnet-5-5 has no documented prompt cache'),
            ('a fallback with no rates', mock.patch.object(pricing, 'MODEL_RATES', unpriced),
             {'MODEL_READER': SONNET}, 'reader: no documented rates or facts for claude-sonnet-5, so no worst case'),
            ('a purpose model', nothing, {'MODEL_QUOTE_CHECK': 'gpt-5'},
             "quote check: MODEL_QUOTE_CHECK 'gpt-5' is not a current model"),
            ('the coder model', nothing, {'CODER_MODEL': 'claude-opus-4-8'},
             "CODER_MODEL 'claude-opus-4-8' is not a current model"),
            ('the list', nothing, {'CODER_MODELS': (*catalog.CURRENT, 'claude-opus-4-8')},
             'names a model the documentation does not name as current'),
            ('the switch', nothing, {'PROMPT_CACHE': 'maybe'}, "PROMPT_CACHE 'maybe' is neither off nor on"),
        )
        for name, patched, overrides, expected in cases:
            with self.subTest(case=name), patched, override_settings(**overrides):
                problems = client.configuration_problems()
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(expected, problems[0])
                with self.assertRaisesRegex(ImproperlyConfigured, 'The coding step cannot send what is configured'):
                    client.check_configuration()
        self.assertEqual(client.configuration_problems(), [])  # each patch undone

    def test_the_workers_start_refuses_it_before_any_document(self):
        environment = {**os.environ, 'CPT_STUDIO_MODEL_CHECKER': SONNET, 'CPT_STUDIO_CHECKER_EFFORT': 'max'}
        outcomes = {}
        for case in ('as documented', 'narrowed'):
            done = subprocess.run([sys.executable, '-B', '-c', START_PROBE, case], cwd=settings.BASE_DIR,
                                  env=environment, capture_output=True, timeout=300)
            outcomes[case] = (done.returncode, done.stdout.decode().strip().splitlines()[-1:])
        # the control: the same process loads the client when the documentation allows the combination
        self.assertEqual(outcomes['as documented'], (0, ['LOADED']))
        code, (line,) = outcomes['narrowed']
        self.assertEqual(code, 3)
        self.assertTrue(line.startswith('REFUSED ImproperlyConfigured The coding step cannot send what is configured'),
                        line)
        self.assertIn("checker: claude-sonnet-5-5 takes no effort 'max' (CHECKER_EFFORT)", line)
