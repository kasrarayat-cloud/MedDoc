"""Release 3, D-X-55 (lane C): the shared fake coder is a written contract. It routes each send to one of four roles by
its system text alone - the reader (release 2's and release 3's ICD-10 text), the checker (both), and lane A's finder and
answer checker (studio.fable.answers' two texts, once that module exists) - and a system text it does not know raises
UnknownSystem, which studio.jobs._send cannot record as an unknown outcome (it is no Exception), so a misrouted send
errors the test instead of passing it for the wrong reason (validate-coding A13). The builders of release 2's shapes are
unchanged when no release-3 argument is given. Synthetic text only; nothing reaches the network."""
import sys
import tempfile
import types
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase, TestCase, override_settings

import studio.fable
from studio import jobs, models
from studio.fable import client as fable_client
from studio.fable import document as fable_document
from studio.fable import prompts
from tests.support import coding as f
from tests.support import rounds as r


def request_with(system):
    """A stand-in for a built request: the fake reads only its stored system text."""
    return types.SimpleNamespace(stored={'system': system}, params={'system': system})


class RoutingTests(SimpleTestCase):
    def test_each_coder_text_routes_to_its_role(self):
        fake = f.FakeCoder(reader='reader answer', checker='checker answer', answer_finder='finder answer',
                           answer_checker='answer checker answer')
        for system, role, answer in ((prompts.READER_SYSTEM, 'reader', 'reader answer'),
                                     (prompts.READER_SYSTEM_DX, 'reader', 'reader answer'),
                                     (prompts.CHECKER_SYSTEM, 'checker', 'checker answer'),
                                     (prompts.CHECKER_SYSTEM_DX, 'checker', 'checker answer')):
            with self.subTest(role=role, dx=system in (prompts.READER_SYSTEM_DX, prompts.CHECKER_SYSTEM_DX)):
                self.assertEqual(fake.send(request_with(system)), answer)
        self.assertEqual(fake.roles(), ['reader', 'reader', 'checker', 'checker'])
        self.assertEqual(f.ROLES, ('reader', 'checker', 'answer_finder', 'answer_checker'))

    def test_an_unknown_system_raises_and_is_no_exception(self):
        fake = f.FakeCoder(reader='reader answer', checker='checker answer')
        for system in ('You are a coder.', prompts.READER_SYSTEM + ' ', '', None, prompts.CHECKER_SYSTEM[:-1]):
            with self.subTest(system=str(system)[:20]), self.assertRaises(f.UnknownSystem):
                fake.send(request_with(system))
        self.assertEqual(fake.calls, [])  # nothing was answered, as any role
        self.assertFalse(issubclass(f.UnknownSystem, Exception))  # studio.jobs._send's `except Exception` cannot take it

    def test_a_known_role_with_no_answer_is_release_2_s_assertion(self):
        fake = f.FakeCoder(reader='reader answer')
        with self.assertRaises(AssertionError):
            fake.send(request_with(prompts.CHECKER_SYSTEM_DX))

    def test_lane_a_s_texts_join_from_its_module_and_only_from_it(self):
        answers = types.ModuleType('studio.fable.answers')
        answers.FINDER_SYSTEM, answers.ANSWER_CHECKER_SYSTEM = 'synthetic finder text', 'synthetic answer checker text'
        with mock.patch.dict(sys.modules, {'studio.fable.answers': answers}), \
                mock.patch.object(studio.fable, 'answers', answers, create=True):
            fake = f.FakeCoder(answer_finder='found', answer_checker='verified')
            self.assertEqual(fake.send(request_with('synthetic finder text')), 'found')
            self.assertEqual(fake.send(request_with('synthetic answer checker text')), 'verified')
            self.assertEqual(fake.roles(), ['answer_finder', 'answer_checker'])
        # without the module (before lane A's merge) the two texts are unknown, never the checker's
        with mock.patch.dict(sys.modules, {'studio.fable.answers': None}), mock.patch.dict(vars(studio.fable)):
            vars(studio.fable).pop('answers', None)
            self.assertEqual(f._answer_systems(), {})
            with self.assertRaises(f.UnknownSystem):
                f.FakeCoder(checker='checker answer').send(request_with('synthetic finder text'))
        # a module that exists without the two names is an error, never an empty contract
        with mock.patch.dict(sys.modules, {'studio.fable.answers': types.ModuleType('studio.fable.answers')}), \
                mock.patch.object(studio.fable, 'answers', sys.modules['studio.fable.answers'], create=True):
            with self.assertRaises(AttributeError):
                f.systems()


class BuilderShapeTests(SimpleTestCase):
    def test_release_2_s_shapes_are_unchanged_without_release_3_arguments(self):
        self.assertEqual(set(f.reader_result([f.code()])),
                         {'document_kind', 'services_found', 'codes', 'documentation_problems', 'questions'})
        self.assertEqual(set(f.checker_result([f.review()])), {'reviews', 'missed_codes', 'questions'})
        self.assertEqual(f.workspace.__defaults__, ('Synthetic practice', 'synthetic-coding'))

    def test_the_release_3_builders(self):
        self.assertEqual(f.reader_result([], diagnoses=[f.diagnosis()])['diagnoses'],
                         [{'code': 'K63.5', 'status': 'ready', 'reason': 'The provider states it.',
                           'evidence': [{'quote': f.DX_QUOTE, 'page': 1}], 'question_ids': []}])
        self.assertEqual(f.pointed(f.code(), 'D1', 'E1')['diagnosis_pointers'], ['D1', 'E1'])
        checker = f.checker_result([], diagnosis_reviews=[f.dx_review('D1')], missed_diagnoses=[f.diagnosis('K57.30')])
        self.assertEqual((checker['diagnosis_reviews'][0]['line'], checker['missed_diagnoses'][0]['code']),
                         ('D1', 'K57.30'))
        text = ''.join(block['text'] for block in r.dx_reader_message(r.READER_DX)['content'])
        self.assertIn('\nLINE L2 45380\n', text)
        self.assertIn('\nDX D1 Z12.11\n', text)
        self.assertIn('\nDX D2 K63.5\n', text)
        self.assertIn('\nEND\n', text)
        text = ''.join(block['text'] for block in r.dx_checker_message(r.CHECKER_DX)['content'])
        for marker in ('\nREVIEW L1 45385\n', '\nDXREVIEW D2 K63.5\n', '\nDXMISSED E1 K57.30\n', '\nEND\n'):
            with self.subTest(marker=marker):
                self.assertIn(marker, text)
        finder = ''.join(block['text'] for block in r.finder_message([r.found('q1'), r.found('q2', 'not_documented')])
                         ['content'])
        self.assertIn('\nANSWER q1\n', finder)
        self.assertIn('"outcome": "not_documented"', finder)
        checked = ''.join(block['text'] for block in r.answer_checker_message([r.verdict('q1')])['content'])
        self.assertIn('\nVERIFY q1\n', checked)
        self.assertIn('"alone": true', checked)


class UnknownSystemThroughTheJobTests(TestCase):
    """Through the shipped send (studio.jobs._send): a request whose system text no role sends errors the test - it is
    never recorded as an unknown outcome or a failed round."""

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

    def test_the_send_does_not_swallow_an_unknown_system(self):
        ws = f.workspace()
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-10-05', insurance='medicare')
        revision = f.paste(enc, user)
        round_ = jobs.start_round(enc, revision, models.CodingRound.UPLOAD, user)
        job = jobs.claim_next()
        request = fable_client.build_request(system='You are not a system the coding path sends.',
                                             document=fable_document.prepare(revision),  # a paste needs no file
                                             instruction='Code this document.', effort='high')
        fake = f.FakeCoder(reader=f.succeeded(f.reader_message(f.reader_result([f.code()]))))
        with self.assertRaises(f.UnknownSystem):
            jobs._send(job, round_, jobs.READER, request, fake)
        run = models.ProviderRun.objects.get(encounter=enc)
        self.assertEqual(run.state, models.ProviderRun.SENDING)  # left as the dead worker leaves it: never unknown, never
        self.assertEqual(fake.calls, [])                          # failed, and no role answered it
