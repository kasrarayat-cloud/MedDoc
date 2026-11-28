"""Release 3's installer settings (FEATURES-SPEC R3-1 and 9.9; D430, D-F-8, D-F-21, D-F-55; D-X-44, D-X-45).

ops/install.py holds four constants beside CODING_EFFORT - ICD10, AUTO_ANSWER, ANSWER_EFFORT and FEATURE_SPECIALTIES -
and runtime_env writes them, as FEATURE_SETTINGS_ENV names them, into every container it gives the coder's effort:
- the web and the worker of an app phase, and the incoming web of a blue/green install (service_args);
- a switch-back's earlier pair: the same service_args, given the earlier revision, its image and its modes, as the
  switch-back passes them (no coding mode for a revision before the coder);
- every one-shot of the app image: oneshot's own default environment, migrate_bounded's and the dispose step's, each
  built from runtime_env.
Release 3 installs both features off ('off', 'off'), the answer sends at 'high' and the features scoped to
gastroenterology. These are declared values: a feature is turned on, or a specialty added to the scope, only by a
reviewed change of its constant and an app phase (9.9), so a change to any of them fails here until this test changes
with it, in that same reviewed commit. The names are the variables cptstudio/settings.py reads, and the installer's
specialties and scope are the settings' own slugs (both read from settings.py's source; nothing is imported from it).
Each app phase's receipt records the four as 'features', by environment name, from the one mapping runtime_env writes
(install.feature_settings_env): in the receipt of a success and in that of a failure once the new pair runs, following
the constants when a reviewed change moves one (9.9); FEATURES-SPEC 9.6's post-check reads the same four names from the
running containers.

This file is new for release 3: ops/test_install_r3.py is release 2's round-3 refutation tests of the installer, a
different file (D-X-44). No Docker, sudo, nginx or network: test_install's host guard, and the calls that would start a
container are replaced by recorders.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_*.py' -v
"""
import ast
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import TemporaryDirectoryTest, guard_host, release_host  # noqa: E402
from test_install_harness import AppWorld, app_args  # noqa: E402  (phase_app with Docker and the database stood in for)

APP_ROOT = Path(__file__).resolve().parents[1]
REVISION = 'a' * 40
EARLIER = 'b' * 40  # a switch-back's earlier revision
IMAGE = 'sha256:' + 'c' * 64
EARLIER_IMAGE = 'sha256:' + 'd' * 64
RULING = 'docs/foundation/rulings/2026-10-23-cpt-studio-gi.md'
# What every container is given at release 3's install: both features off, the answer sends at 'high', the features in
# gastroenterology alone (R3-1)
DECLARED = {'CPT_STUDIO_ICD10': 'off', 'CPT_STUDIO_AUTO_ANSWER': 'off', 'CPT_STUDIO_ANSWER_EFFORT': 'high',
            'CPT_STUDIO_FEATURE_SPECIALTIES': 'gastroenterology'}
# The names cptstudio/settings.py reads them by (its _env('<name>', default) calls)
SETTING_NAMES = {'icd10': 'ICD10', 'auto_answer': 'AUTO_ANSWER', 'answer_effort': 'ANSWER_EFFORT',
                 'feature_specialties': 'FEATURE_SPECIALTIES'}


def setUpModule():
    guard_host()  # no test here reaches Docker, sudo, nginx or a live port (test_install)


def tearDownModule():
    release_host()


def flags(argv, flag):
    return [argv[i + 1] for i, part in enumerate(argv) if part == flag]


def entries(argv) -> list:
    """Every -e entry of ``argv`` as (name, value), in order, a repeated name kept twice (an entry with no '=' reads as
    a name with an empty value, so it fails an assertion rather than the reading)."""
    return [item.partition('=')[::2] for item in flags(argv, '-e')]


def settings_source() -> ast.Module:
    return ast.parse((APP_ROOT / 'cptstudio' / 'settings.py').read_text(encoding='utf-8'))


def settings_env_names() -> list:
    """The names cptstudio/settings.py reads with _env('<name>', ...), in order, each as often as it is read."""
    return [node.args[0].value for node in ast.walk(settings_source())
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == '_env'
            and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)]


def settings_literal(name):
    """A module-level literal of cptstudio/settings.py (read with ast; nothing is imported)."""
    for node in settings_source().body:
        if isinstance(node, ast.Assign) and any(getattr(target, 'id', None) == name for target in node.targets):
            return ast.literal_eval(node.value)
    raise LookupError(name)


class DeclaredValuesTests(unittest.TestCase):
    def test_release_3_installs_both_features_off_at_high_and_scoped_to_gastroenterology(self):
        self.assertEqual((install.ICD10, install.AUTO_ANSWER), ('off', 'off'))
        self.assertEqual(install.ANSWER_EFFORT, 'high')
        self.assertEqual(install.FEATURE_SPECIALTIES, ('gastroenterology',))
        self.assertIsInstance(install.FEATURE_SPECIALTIES, tuple)
        self.assertEqual(install.CODING_EFFORT, 'high')  # the coder's effort, which the four travel with

    def test_the_one_mapping_runtime_env_writes_and_the_receipt_records(self):
        self.assertEqual(install.feature_settings_env(), DECLARED)

    def test_the_names_are_the_variables_the_settings_read(self):
        read = settings_env_names()
        for key, name in SETTING_NAMES.items():
            with self.subTest(setting=name):
                self.assertEqual(install.FEATURE_SETTINGS_ENV[key], f'CPT_STUDIO_{name}')
                self.assertEqual(read.count(name), 1)  # settings.py reads it, once
        self.assertEqual(set(install.FEATURE_SETTINGS_ENV), set(SETTING_NAMES))
        self.assertEqual(set(install.FEATURE_SETTINGS_ENV.values()), set(DECLARED))

    def test_the_specialties_and_the_scope_are_the_settings_own_slugs(self):
        # D-X-45: settings.py holds the slugs as a literal; tests/test_features.py holds it equal to provisioning's too
        slugs = settings_literal('SPECIALTY_SLUGS')
        self.assertEqual(set(install.SPECIALTY_NAMES), slugs)
        self.assertLessEqual(set(install.FEATURE_SPECIALTIES), slugs)
        self.assertEqual(len(set(install.FEATURE_SPECIALTIES)), len(install.FEATURE_SPECIALTIES))  # each once
        self.assertTrue(install.FEATURE_SPECIALTIES)  # settings.py refuses an empty list


class EveryContainerTests(unittest.TestCase):
    """The four, at their declared values, in every kind of container the installer starts, each named once."""

    def assert_carries_the_four(self, argv):
        given = entries(argv)
        names = [name for name, _ in given]
        for name, value in DECLARED.items():
            with self.subTest(variable=name):
                self.assertEqual(names.count(name), 1)
                self.assertEqual(dict(given)[name], value)
        self.assertIn(('CPT_STUDIO_CODING_EFFORT', 'high'), given)  # beside the coder's effort

    def test_the_one_shots_default_environment(self):
        # what oneshot gives a one-shot when it is given no environment of its own, and what migrate_bounded and the
        # dispose step extend
        self.assert_carries_the_four(install.runtime_env('disabled', ''))
        self.assert_carries_the_four(install.runtime_env('disabled', '', coding_file=True))

    def test_a_one_shot_is_started_with_them(self):
        started = []

        def recorder(argv, **_kwargs):
            started.append(argv)
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')

        with mock.patch.object(install, 'run', recorder), mock.patch.object(install, 'journal'):
            install.oneshot(IMAGE, ['manage', 'check'], b'ENV=1\n')
        self.assertEqual(len(started), 1)
        self.assertEqual(started[0][:2], [install.DOCKER, 'run'])
        self.assert_carries_the_four(started[0])

    def test_the_migrate_one_shot_is_started_with_them(self):
        calls = []

        def recorder(image_id, command, env_bytes, **kwargs):
            calls.append((image_id, command, kwargs))
            return SimpleNamespace(returncode=0, stdout=b'Applying studio... OK\n', stderr=b'')

        with mock.patch.object(install, 'oneshot', recorder):
            install.migrate_bounded(IMAGE, b'ENV=1\n')
        self.assertEqual([(image_id, command) for image_id, command, _ in calls], [(IMAGE, ['migrate'])])
        environment = calls[0][2]['environment']
        self.assertEqual(environment[-2:], ['-e', f'PGOPTIONS=-c lock_timeout={install.MIGRATE_LOCK_TIMEOUT}'])
        self.assert_carries_the_four(environment)

    def test_the_web_and_the_worker_of_an_app_phase(self):
        for coding in (None, 'disabled', 'live'):
            for role in ('web', 'worker'):
                with self.subTest(role=role, coding=coding):
                    argv = install.service_args(role, IMAGE, REVISION, 'disabled', RULING if coding == 'live' else '',
                                                **({'coding': coding} if coding else {}))
                    self.assertEqual(argv[-2:], [IMAGE, role])
                    self.assert_carries_the_four(argv)

    def test_the_incoming_web_of_a_blue_green_install(self):
        argv = install.service_args('web', IMAGE, REVISION, 'disabled', '', name=install.INCOMING_WEB, port=9151)
        self.assertEqual(flags(argv, '--name'), [install.INCOMING_WEB])
        self.assert_carries_the_four(argv)

    def test_a_switch_backs_earlier_pair(self):
        # the switch-back starts the earlier revision's web as the incoming web on the idle port, then its worker, with
        # that revision's own modes - its participants, its interpreter, and a coding mode only when it has a coder
        # (ops/install.py, B2 and B8); release 2's settings read named keys only and ignore the four (BASE risk 6)
        for provider_mode, ruling, participants, interpreter, coding in (
                ('disabled', '', {'astra': 'disabled', 'fable': 'disabled'}, 'disabled', None),
                ('live', RULING, {'astra': 'live', 'fable': 'disabled'}, 'live', None),
                ('disabled', RULING, None, None, 'live'),
                ('disabled', '', None, None, 'disabled')):
            extra = {'coding': coding} if coding else {}
            with self.subTest(provider_mode=provider_mode, participants=participants, interpreter=interpreter,
                              coding=coding):
                web = install.service_args('web', EARLIER_IMAGE, EARLIER, provider_mode, ruling, participants,
                                           name=install.INCOMING_WEB, port=9151, interpreter=interpreter, **extra)
                worker = install.service_args('worker', EARLIER_IMAGE, EARLIER, provider_mode, ruling, participants,
                                              interpreter=interpreter, **extra)
                self.assertEqual((web[-2:], worker[-2:]), ([EARLIER_IMAGE, 'web'], [EARLIER_IMAGE, 'worker']))
                self.assert_carries_the_four(web)
                self.assert_carries_the_four(worker)

    def test_the_scope_is_written_comma_separated_as_the_settings_read_it(self):
        # cptstudio/settings.py splits CPT_STUDIO_FEATURE_SPECIALTIES on commas, refusing a space: a scope of two (a
        # reviewed change, 9.9) is written so
        with mock.patch.object(install, 'FEATURE_SPECIALTIES', ('gastroenterology', 'neurosurgery')):
            given = dict(entries(install.runtime_env('disabled', '')))
        self.assertEqual(given['CPT_STUDIO_FEATURE_SPECIALTIES'], 'gastroenterology,neurosurgery')


class AppReceiptTests(TemporaryDirectoryTest):
    """The REAL phase_app in test_install_harness's AppWorld (Docker, the database and the in-image scripts stood in
    for): its receipt records the four as 'features' - by environment name, at the values runtime_env gives every
    container - in the receipt of a success and in that of a failure once the new pair runs, and it follows the
    constants when a reviewed change moves one (FEATURES-SPEC 9.9). Each check reads the key with .get, so a receipt
    without it fails the assertion instead of erroring."""

    def app(self, world, args):
        patches = world.patches()
        for patcher in patches:
            patcher.start()
        try:
            return install.phase_app(install.Context(args, self.tmp))
        finally:
            for patcher in reversed(patches):
                patcher.stop()

    @staticmethod
    def given():
        """The four as runtime_env writes them into a container (its -e entries), by name."""
        written = dict(entries(install.runtime_env('disabled', '')))
        return {name: written.get(name) for name in install.FEATURE_SETTINGS_ENV.values()}

    def test_the_receipt_records_the_four_at_the_declared_values(self):
        for coding in ('live', 'disabled'):
            with self.subTest(coding=coding):
                details = self.app(AppWorld(self.tmp), app_args(self.tmp, coding=coding))
                self.assertEqual(details.get('features'), DECLARED)
                self.assertEqual(details.get('features'), self.given())  # what the pair was started with
                self.assertEqual((details['coding']['mode'], details['coding']['effort']), (coding, 'high'))

    def test_a_failure_once_the_new_pair_runs_records_them_too(self):
        world = AppWorld(self.tmp)
        answer = world.app_script

        def recompute_fails(image_id, env_bytes, body, params, **kwargs):
            if body == install.RECOMPUTE_STATES:
                raise install.InstallError('synthetic: the recompute did not finish')
            return answer(image_id, env_bytes, body, params, **kwargs)

        with mock.patch.object(world, 'app_script', recompute_fails), self.assertRaises(install.InstallError) as caught:
            self.app(world, app_args(self.tmp))
        details = caught.exception.details or {}
        self.assertIn('states_recomputed', details)  # the receipt of a pair that runs, not an earlier refusal
        self.assertIn('the stored list states were not recomputed', str(caught.exception))
        self.assertEqual(details.get('features'), DECLARED)
        self.assertEqual((details.get('coding') or {}).get('mode'), 'live')

    def test_a_reviewed_change_of_a_constant_is_what_the_receipt_records(self):
        # FEATURES-SPEC 9.9: a feature is turned on, or a specialty added, by a reviewed change of its constant and an
        # app phase; that app's receipt names the new values, as its containers are given them
        changed = {'ICD10': 'checker', 'AUTO_ANSWER': 'show', 'ANSWER_EFFORT': 'max',
                   'FEATURE_SPECIALTIES': ('gastroenterology', 'neurosurgery')}
        with mock.patch.multiple(install, **changed):
            details = self.app(AppWorld(self.tmp), app_args(self.tmp))
            given = self.given()
        self.assertEqual(details.get('features'), {
            'CPT_STUDIO_ICD10': 'checker', 'CPT_STUDIO_AUTO_ANSWER': 'show', 'CPT_STUDIO_ANSWER_EFFORT': 'max',
            'CPT_STUDIO_FEATURE_SPECIALTIES': 'gastroenterology,neurosurgery'})
        self.assertEqual(details.get('features'), given)


if __name__ == '__main__':
    unittest.main()
