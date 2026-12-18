"""Release 3's installer settings (FEATURES-SPEC R3-1 and 9.9; D430, D-F-8, D-F-21, D-F-55; D-X-44, D-X-45).

ops/install.py holds four constants beside CODING_EFFORT - ICD10, AUTO_ANSWER, ANSWER_EFFORT and FEATURE_SPECIALTIES -
and runtime_env writes them, as FEATURE_SETTINGS_ENV names them, into every container it gives the coder's effort:
- the web and the worker of an app phase, and the incoming web of a blue/green install (service_args);
- a switch-back's earlier pair: the same service_args, given the earlier revision, its image and its modes, as the
  switch-back passes them (no coding mode for a revision before the coder);
- every one-shot of the app image: oneshot's own default environment, migrate_bounded's and the dispose step's, each
  built from runtime_env.
Release 3 installs ICD-10 on and the answer step off ('on', 'off'), the answer sends at 'high' (inert while the step
is off), and the features in every workspace category, ('all',), written 'all' (the lead's D-X-90 and D-X-92, on the
owner's D458 and D459; the answer step off by the lead's D-X-140 (3): its coverage cannot pass, D-X-131). Release
3.2 installs ICD-10 'checker' in its place - 'on', and the official list's facts in the checker's request - by D-R32-7
(the owner's D500, the lead's D502 (2): D-F-4's and D-X-90's hold until I9's report superseded for this release; its
residual, no paired on/checker comparison of release 3.2 exists). These are declared values: a feature is turned on or
off, or the scope narrowed to a list of slugs, only by a reviewed change
of its constant and an app phase (9.9), so a change to any of them fails here until this test changes with it, in that
same reviewed commit. The names are the variables cptstudio/settings.py reads, and the installer's specialties are the
settings' own slugs and its scope the settings' own FEATURE_SCOPE_ALL (both read from settings.py's source; nothing is
imported from it). Each reviewed change below moves every one of the four off its declared value, so a receipt that
did not follow the constants fails it.
Each app phase's receipt records the four as 'features', by environment name, from the one mapping runtime_env writes
(install.feature_settings_env): in the receipt of a success, in that of a blue/green switch that fails from S1 on
(whichever pair serves after its undo; never in a refusal before S1: the release-3 lead's decisions-4, F-Q1) and in
that of a failure once the new pair runs, following the constants when a reviewed change moves one (9.9);
FEATURES-SPEC 9.6's post-check reads the same four names from the running containers.
A switch-back's receipt records, the same way, the four it starts the earlier pair with (its web at B2, its worker at
B8): in the receipt of a success and in that of a failure from B2 on, never in a refusal before B2 (the release-3
lead's decisions-3, F-Q1).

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
import test_install_bluegreen as bluegreen  # noqa: E402  (phase_switch_back on its fake host, BlueGreenWorld)

APP_ROOT = Path(__file__).resolve().parents[1]
REVISION = 'a' * 40
EARLIER = 'b' * 40  # a switch-back's earlier revision
IMAGE = 'sha256:' + 'c' * 64
EARLIER_IMAGE = 'sha256:' + 'd' * 64
RULING = 'docs/foundation/rulings/2026-10-23-cpt-studio-gi.md'
# What every container is given at release 3.2's install: ICD-10 'checker' (D-R32-7; release 3 installed 'on'), the
# answer step off, the answer sends at 'high', the features in every workspace category - 'all', never spelled out as
# today's slugs (R3-1; D-X-90, D-X-92, D-X-140)
# D572 (the build specification 9.1.2 and 9.2 (11)): and the specialty check, on, written the same way
DECLARED = {'CPT_STUDIO_ICD10': 'checker', 'CPT_STUDIO_AUTO_ANSWER': 'off', 'CPT_STUDIO_ANSWER_EFFORT': 'high',
            'CPT_STUDIO_FEATURE_SPECIALTIES': 'all',
            # release 4.1 (D-R41-5): the CMS reference facts on, the fifth key (ops/test_install_cms_facts.py)
            'CPT_STUDIO_CMS_FACTS': 'checker',
            'CPT_STUDIO_SPECIALTY_CHECK': 'on',
            # release 4.7 (R47-7): and the quote check, on, the seventh
            'CPT_STUDIO_QUOTE_CHECK': 'on',
            # release 4.7 (R47-8 (a)): and the prompt cache, on, the eighth
            'CPT_STUDIO_PROMPT_CACHE': 'on'}
# The names cptstudio/settings.py reads them by (its _env('<name>', default) calls)
SETTING_NAMES = {'icd10': 'ICD10', 'auto_answer': 'AUTO_ANSWER', 'answer_effort': 'ANSWER_EFFORT',
                 'feature_specialties': 'FEATURE_SPECIALTIES', 'cms_facts': 'CMS_FACTS',
                 'specialty_check': 'SPECIALTY_CHECK', 'quote_check': 'QUOTE_CHECK', 'prompt_cache': 'PROMPT_CACHE'}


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
    def test_release_3_2_installs_icd10_checker_the_answer_step_off_at_high_in_every_category(self):
        # D-R32-7: ICD-10 'checker' - D-X-90's 'on', never 'checker' before I9's report (D-F-4), superseded for release
        # 3.2 by the owner's D500 (the lead's D502 (2)), no paired on/checker comparison of release 3.2 existing;
        # D-X-140 (3): the answer step 'off', its coverage cannot pass (D-X-131, D-X-137) - 'show' only by a reviewed
        # change once its gates pass, 'auto' waiting 14 days (D-F-43); D-X-92: every workspace category, present and
        # future (D459)
        self.assertEqual((install.ICD10, install.AUTO_ANSWER), ('checker', 'off'))
        self.assertEqual(install.ANSWER_EFFORT, 'high')
        self.assertEqual(install.FEATURE_SPECIALTIES, ('all',))
        self.assertIsInstance(install.FEATURE_SPECIALTIES, tuple)
        self.assertEqual(install.CODING_EFFORT, 'high')  # the coder's effort, which the four travel with
        # D572: the specialty check on at the install, its settings' default staying off (D-X-41); its effort is the
        # coder's, given no value of its own
        self.assertEqual(install.SPECIALTY_CHECK, 'on')
        self.assertEqual(settings_literal('SPECIALTY_CHECK_MODES'), ('off', 'record', 'on'))
        self.assertNotIn('CPT_STUDIO_SPECIALTY_CHECK_EFFORT', install.FEATURE_SETTINGS_ENV.values())
        # release 4.7 (R47-7): the quote check on at the install, its settings' default staying off (D-X-41); its
        # effort is the coder's, given no value of its own
        self.assertEqual(install.QUOTE_CHECK, 'on')
        self.assertEqual(settings_literal('QUOTE_CHECK_MODES'), ('off', 'on'))
        self.assertNotIn('CPT_STUDIO_QUOTE_CHECK_EFFORT', install.FEATURE_SETTINGS_ENV.values())
        # release 4.7 (R47-8 (a)): the prompt cache on at the install, its settings' default staying off (D-X-41)
        self.assertEqual(install.PROMPT_CACHE, 'on')
        self.assertEqual(settings_literal('PROMPT_CACHE_MODES'), ('off', 'on'))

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
        # the scope is settings.py's own 'all', alone (D-X-92) - the one value that is no slug - so the installer never
        # writes today's specialties for every category, which would leave a category added later out
        every = settings_literal('FEATURE_SCOPE_ALL')
        self.assertEqual(install.FEATURE_SPECIALTIES, (every,))
        self.assertNotIn(every, slugs)
        self.assertNotIn(every, install.SPECIALTY_NAMES)


class GuideTests(unittest.TestCase):
    """ops/INSTALL.md's section on release 3's features says what the constants install in every category (INT-PREP's
    refutation of 2ba08eb7e, finding 1: once AUTO_ANSWER was declared 'off', D-X-140 (3), the section's paragraph on
    the scope still said neurosurgery and orthopedic surgery had both features from the install, while its paragraph
    under the table said no answer step starts in any workspace). The section is read with its lines joined, so a
    sentence wrapped across lines is read whole."""

    @staticmethod
    def section() -> str:
        text = (APP_ROOT / 'ops' / 'INSTALL.md').read_text(encoding='utf-8')
        start = text.index("## Release 3's features: on, off, and a specialty added")
        return ' '.join(text[start:text.index('\n## ', start)].split())

    def test_the_scope_paragraph_says_what_every_category_has_from_the_install(self):
        # what the constants install: ICD-10 in every category, present and future, and the answer step in none
        self.assertEqual((install.ICD10, install.AUTO_ANSWER, install.FEATURE_SPECIALTIES),
                         ('checker', 'off', ('all',)))  # D-R32-7: 'checker' is ICD-10 on, with the facts
        section = self.section()
        head = '**Every category, and a narrower scope.**'
        self.assertEqual(section.count(head), 1)
        paragraph = section[section.index(head):]  # the section's last paragraph
        self.assertIn('neurosurgery and orthopedic surgery have ICD-10 from the install, as gastroenterology does, and '
                      'so does a category added later', paragraph)
        self.assertIn(f'No category has the answer step: release 3 installs `AUTO_ANSWER` `{install.AUTO_ANSWER}`',
                      paragraph)
        self.assertNotIn('both features', paragraph)
        self.assertNotIn('both features from the install', section)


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
        # cptstudio/settings.py splits CPT_STUDIO_FEATURE_SPECIALTIES on commas, refusing a space: the declared scope
        # ('all',) is written 'all', and a scope of two (a reviewed change, 9.9) is written so
        self.assertEqual(dict(entries(install.runtime_env('disabled', '')))['CPT_STUDIO_FEATURE_SPECIALTIES'], 'all')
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
        changed = {'ICD10': 'on', 'AUTO_ANSWER': 'show', 'ANSWER_EFFORT': 'max',  # each off its declared value
                   'FEATURE_SPECIALTIES': ('gastroenterology', 'neurosurgery'), 'CMS_FACTS': 'off',
                   'SPECIALTY_CHECK': 'record', 'QUOTE_CHECK': 'off', 'PROMPT_CACHE': 'off'}
        with mock.patch.multiple(install, **changed):
            details = self.app(AppWorld(self.tmp), app_args(self.tmp))
            given = self.given()
        self.assertEqual(details.get('features'), {
            'CPT_STUDIO_ICD10': 'on', 'CPT_STUDIO_AUTO_ANSWER': 'show', 'CPT_STUDIO_ANSWER_EFFORT': 'max',
            'CPT_STUDIO_FEATURE_SPECIALTIES': 'gastroenterology,neurosurgery', 'CPT_STUDIO_CMS_FACTS': 'off',
            'CPT_STUDIO_SPECIALTY_CHECK': 'record', 'CPT_STUDIO_QUOTE_CHECK': 'off', 'CPT_STUDIO_PROMPT_CACHE': 'off'})
        self.assertEqual(details.get('features'), given)


class SwitchBackReceiptTests(TemporaryDirectoryTest):
    """The release-3 lead's decisions-3, F-Q1: the REAL phase_switch_back on test_install_bluegreen's fake host
    (BlueGreenWorld: Docker, nginx and the in-image scripts stood in for) records the four it starts the earlier pair
    with as 'features' - the -e entries its web (B2) and its worker (B8) were started with - in the receipt of a success
    and in that of a failure from B2 on, following the constants when a reviewed change moves one; a refusal before B2
    started nothing and records none. A switch-back gives that pair this installer's constants, so it does not undo a
    settings change (FEATURES-SPEC 9.9): its receipt says which values the earlier image was started with. Each check
    reads the key with .get, so a receipt without it fails the assertion instead of erroring. A failure is driven at
    each of B2 to B8 (one fault per step, test_install_bluegreen's switch-back faults), and the refusals before B2 are
    phase_switch_back's (a hazard) and switch_back_services' own two (its baseline read, its session policy read)."""
    STEPS = ('B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8')
    DRIFT = ['app.quillmd.com /health/ changed']  # no longer as the preflight baseline recorded (refute-r2 L6-4)

    def world(self):
        """This revision serving on 9151 after a successful app that replaced the earlier pair (SwitchBackTests')."""
        world = bluegreen.BlueGreenWorld(self.tmp, live=9151, serving=(bluegreen.REVISION, bluegreen.IMAGE))
        install.write_receipt(self.tmp, 'app', {'phase': 'app', 'ok': True, 'revision': bluegreen.REVISION, 'details': {
            'replaced': {'web': {'id': 'web-old', 'image': bluegreen.OLD_IMAGE, 'revision': bluegreen.OLD},
                         'worker': {'id': 'worker-old', 'image': bluegreen.OLD_IMAGE, 'revision': bluegreen.OLD}}}})
        return world

    def switch_back(self, world, **extra):
        """(details or None, the InstallError or None) of the REAL phase_switch_back in ``world``."""
        return bluegreen.run_holding_the_key(world, install.phase_switch_back,
                                             bluegreen.switch_back_args(self.tmp, **extra))

    def started(self, world, role):
        """The four as the earlier pair's ``role`` was given them (its docker run's -e entries, by name): its web as the
        incoming web (B2), its worker under the worker's name (B8)."""
        argv = world.runs.get(bluegreen.NEXT if role == 'web' else bluegreen.WORKER) or []
        self.assertEqual(argv[-2:], [bluegreen.OLD_IMAGE, role])  # the earlier image, started as that role
        written = dict(entries(argv))
        return {name: written.get(name) for name in install.FEATURE_SETTINGS_ENV.values()}

    def test_the_receipt_records_the_four_it_started_the_earlier_pair_with(self):
        for coding in ('disabled', 'live'):  # a pair before the coder, and one that codes
            for path in [*self.tmp.glob('*.json'), *self.tmp.glob('*.log')]:
                path.unlink()
            with self.subTest(coding=coding):
                world = self.world()
                extra = {'coding_mode': 'live', 'authorization_ref': RULING} if coding == 'live' else {}
                details, error = self.switch_back(world, **extra)
                self.assertIsNone(error, error and str(error))
                self.assertEqual((details or {}).get('features'), DECLARED)
                self.assertEqual((details or {}).get('coding_mode'), coding)
                for role in ('web', 'worker'):
                    self.assertEqual(details.get('features'), self.started(world, role))

    @classmethod
    def fail_at(cls, world, step):
        """``world``, its switch-back made to fail at ``step`` as test_install_bluegreen's switch-back tests make it:
        before B5 this revision's pair resumes, from B5 on the earlier web serves (refutation round 1 of release 3,
        F-r1-installer-0: the claim is 'from B2 on', so each step is driven, as SwitchFailureReceiptTests drives S1 to
        S5)."""
        if step == 'B2':
            world.unhealthy.add(bluegreen.NEXT)  # the earlier web never becomes healthy
        elif step == 'B3':  # this revision's worker is not parked
            world.fail[('rename', bluegreen.WORKER, bluegreen.WORKER + '-previous')] = install.InstallError(
                'synthetic: docker rename failed')
        elif step == 'B4':
            world.ingress_answers = [[], list(cls.DRIFT)]  # the check before B2 passes, B4's own read drifts
        elif step == 'B5':  # the public check after the switch of the upstream
            world.fail[('https', world.idle)] = install.InstallError('synthetic: /health/ did not serve it')
        elif step == 'B6':  # this revision's web does not drain
            world.fail[('drain', world.live)] = install.InstallError('synthetic: the drain did not finish')
        elif step == 'B7':  # B7's close names a record: the earlier web serves, its worker held (SwitchBackTests')
            answers = iter([{'closed': 0, 'kinds': [], 'hazards': {}, 'relabel': []},
                            {'closed': 1, 'kinds': [], 'hazards': {'e1': ['unknown']}, 'relabel': []}])
            world.close = lambda *args: (world.act('close', args[0], tuple(args[5])), world.closes.append(args),
                                         world.done(next(answers)))[2]
        elif step == 'B8':
            world.unhealthy.add(bluegreen.WORKER)  # the earlier worker never becomes ready
        else:
            raise ValueError(step)
        return world

    def test_a_failure_from_b2_on_records_them_too(self):
        # whichever step fails, the receipt says what is left, and the values the earlier web was started with at B2 -
        # removed again before B5, serving from B5 on - and at B8 its worker's too
        for step in self.STEPS:
            for path in [*self.tmp.glob('*.json'), *self.tmp.glob('*.log')]:
                path.unlink()
            with self.subTest(failed_at=step):
                world = self.fail_at(self.world(), step)
                details, error = self.switch_back(world)
                self.assertIsNone(details, 'the switch-back passed')
                self.assertIsInstance(error, install.InstallError)
                details = error.details or {}
                self.assertEqual(details.get('failed_at'), step)  # the switch-back's own failure, at that step
                self.assertEqual(details.get('features'), DECLARED)
                self.assertEqual(details.get('features'), self.started(world, 'web'))
                if step == 'B8':
                    self.assertIn("the previous revision's worker did not become ready", str(error))
                    self.assertEqual(details.get('features'), self.started(world, 'worker'))

    def test_a_refusal_before_b2_started_nothing_and_records_none(self):
        world = self.world()
        world.hazards_answer = {'e1': ['unknown']}  # a record the earlier revision would act on wrongly (D51)
        details, error = self.switch_back(world)
        self.assertIsInstance(error, install.InstallError)
        self.assertIn('hold records an older revision would act on', str(error))
        self.assertEqual(world.acts('run'), [])  # nothing was started
        self.assertNotIn('features', error.details or {})

    # refutation round 1 of release 3, F-r1-installer-1: the refusal above is phase_switch_back's, made before
    # switch_back_services is called; these two are switch_back_services' own, before B2, beside the record it keeps
    def test_its_own_baseline_refusal_before_b2_started_nothing_and_records_none(self):
        world = self.world()
        world.ingress_answers = [list(self.DRIFT)]  # its first ingress_checks answer drifts
        details, error = self.switch_back(world)
        self.assertIsInstance(error, install.InstallError)
        self.assertIn('nothing was started or stopped', str(error))
        got = error.details or {}
        self.assertEqual(got.get('baseline'), self.DRIFT)  # switch_back_services' refusal, not an earlier one
        self.assertEqual(world.acts('run'), [])  # nothing was started
        self.assertNotIn('failed_at', got)
        self.assertNotIn('features', got)

    def test_its_own_session_policy_refusal_before_b2_started_nothing_and_records_none(self):
        world = self.world()
        unreadable = install.InstallError('synthetic: this checkout cannot read that revision.')
        with mock.patch.object(install, 'sessions_end_needed', side_effect=unreadable) as asked:
            details, error = self.switch_back(world)
        self.assertIsInstance(error, install.InstallError)
        self.assertIn('cannot read that revision. Nothing was started or stopped.', str(error))
        asked.assert_called_once_with(bluegreen.REVISION, bluegreen.OLD)  # switch_back_services' own read, before B2
        got = error.details or {}
        self.assertEqual(world.acts('run'), [])  # nothing was started
        self.assertNotIn('failed_at', got)
        self.assertNotIn('features', got)

    def test_a_reviewed_change_of_a_constant_is_what_the_receipt_records(self):
        # FEATURES-SPEC 9.9: after a reviewed change, a switch-back starts the earlier image with the new values - it
        # does not undo the setting - and its receipt names them, as its containers are given them
        changed = {'ICD10': 'on', 'AUTO_ANSWER': 'show', 'ANSWER_EFFORT': 'max',  # each off its declared value
                   'FEATURE_SPECIALTIES': ('gastroenterology', 'neurosurgery'), 'CMS_FACTS': 'off',
                   'SPECIALTY_CHECK': 'record', 'QUOTE_CHECK': 'off', 'PROMPT_CACHE': 'off'}
        world = self.world()
        with mock.patch.multiple(install, **changed):
            details, error = self.switch_back(world)
        self.assertIsNone(error, error and str(error))
        self.assertEqual((details or {}).get('features'), {
            'CPT_STUDIO_ICD10': 'on', 'CPT_STUDIO_AUTO_ANSWER': 'show', 'CPT_STUDIO_ANSWER_EFFORT': 'max',
            'CPT_STUDIO_FEATURE_SPECIALTIES': 'gastroenterology,neurosurgery', 'CPT_STUDIO_CMS_FACTS': 'off',
            'CPT_STUDIO_SPECIALTY_CHECK': 'record', 'CPT_STUDIO_QUOTE_CHECK': 'off', 'CPT_STUDIO_PROMPT_CACHE': 'off'})
        for role in ('web', 'worker'):
            self.assertEqual(details.get('features'), self.started(world, role))


class SwitchFailureReceiptTests(TemporaryDirectoryTest):
    """The release-3 lead's decisions-4, F-Q1: the REAL phase_app on test_install_bluegreen's fake host (BlueGreenWorld:
    Docker, nginx and the in-image scripts stood in for) records the four as 'features' in the receipt of a blue/green
    switch that fails from S1 on - the -e entries its incoming web (S1) and, once started, its new worker (S4) were
    given - whichever step failed and whichever pair serves after the undo, following the constants when a reviewed
    change moves one, as a switch-back's receipt does from B2 on; a refusal before S1 started nothing and records none.
    The faults are test_install_bluegreen.FailureArmTests', one per step. Each check reads the key with .get, so a
    receipt without it fails the assertion instead of erroring."""
    STEPS = ('S1', 'S2', 'S3', 'S4', 'S5')
    DRIFT = ['app.quillmd.com /health/ changed']  # no longer as the preflight baseline recorded (refute-r2 L6-4)

    @staticmethod
    def fail_at(world, step):
        """``world``, its switch made to fail at ``step`` as FailureArmTests makes it."""
        if step == 'S1':
            world.unhealthy.add(bluegreen.NEXT)  # the incoming web never becomes healthy
        elif step == 'S2':  # the old worker is not parked
            world.fail[('rename', bluegreen.WORKER, bluegreen.WORKER + '-previous')] = install.InstallError(
                'synthetic: docker rename failed')
        elif step == 'S3':  # the public check after the reload
            world.fail[('https', world.idle)] = install.InstallError('synthetic: /health/ did not serve it')
        elif step == 'S4':
            world.unhealthy.add(bluegreen.WORKER)  # the new worker never becomes ready
        elif step == 'S5':  # the incoming web does not take the canonical name
            world.fail[('rename', bluegreen.NEXT, bluegreen.WEB)] = install.InstallError(
                'synthetic: docker rename failed')
        else:
            raise ValueError(step)
        return world

    def failure(self, world):
        """The InstallError of the REAL phase_app in ``world``, which must not pass."""
        details, error = bluegreen.run_app(world)
        self.assertIsNone(details, 'the phase passed')
        self.assertIsInstance(error, install.InstallError)
        return error

    def started(self, world, role):
        """The four as this revision's ``role`` was given them in the switch (its docker run's -e entries, by name): the
        incoming web at S1, the new worker at S4."""
        argv = world.runs.get(bluegreen.NEXT if role == 'web' else bluegreen.WORKER) or []
        self.assertEqual(argv[-2:], [bluegreen.IMAGE, role])  # this revision's image, started as that role
        written = dict(entries(argv))
        return {name: written.get(name) for name in install.FEATURE_SETTINGS_ENV.values()}

    def test_a_failure_from_s1_on_records_the_four_the_pair_was_started_with(self):
        for step in self.STEPS:
            for path in [*self.tmp.glob('*.json'), *self.tmp.glob('*.log')]:
                path.unlink()
            with self.subTest(failed_at=step):
                world = self.fail_at(bluegreen.BlueGreenWorld(self.tmp), step)
                details = self.failure(world).details or {}
                self.assertEqual(details.get('failed_at'), step)  # the switch's own failure, at that step
                self.assertEqual(details.get('features'), DECLARED)
                self.assertEqual(details.get('features'), self.started(world, 'web'))
                if step in ('S4', 'S5'):  # the new worker was started too
                    self.assertEqual(details.get('features'), self.started(world, 'worker'))

    def test_a_refusal_before_s1_started_nothing_and_records_none(self):
        world = bluegreen.BlueGreenWorld(self.tmp)
        world.ingress_answers = [list(self.DRIFT)]  # the switch's own check before S1
        error = self.failure(world)
        details = error.details or {}
        self.assertIn('nothing was started or stopped', str(error))
        self.assertEqual(details.get('baseline'), self.DRIFT)  # switch_services' refusal, not an earlier one
        self.assertEqual(world.acts('run'), [])  # nothing was started
        self.assertNotIn('failed_at', details)
        self.assertNotIn('features', details)

    def test_a_reviewed_change_of_a_constant_is_what_the_receipt_records(self):
        # FEATURES-SPEC 9.9: the app of a reviewed change starts its pair with the new values, and the receipt of its
        # switch, failed at S4 (the old pair serves again), names them as the incoming web and the new worker got them
        changed = {'ICD10': 'on', 'AUTO_ANSWER': 'show', 'ANSWER_EFFORT': 'max',  # each off its declared value
                   'FEATURE_SPECIALTIES': ('gastroenterology', 'neurosurgery'), 'CMS_FACTS': 'off',
                   'SPECIALTY_CHECK': 'record', 'QUOTE_CHECK': 'off', 'PROMPT_CACHE': 'off'}
        world = self.fail_at(bluegreen.BlueGreenWorld(self.tmp), 'S4')
        with mock.patch.multiple(install, **changed):
            details = self.failure(world).details or {}
        self.assertEqual(details.get('failed_at'), 'S4')
        self.assertEqual(details.get('features'), {
            'CPT_STUDIO_ICD10': 'on', 'CPT_STUDIO_AUTO_ANSWER': 'show', 'CPT_STUDIO_ANSWER_EFFORT': 'max',
            'CPT_STUDIO_FEATURE_SPECIALTIES': 'gastroenterology,neurosurgery', 'CPT_STUDIO_CMS_FACTS': 'off',
            'CPT_STUDIO_SPECIALTY_CHECK': 'record', 'CPT_STUDIO_QUOTE_CHECK': 'off', 'CPT_STUDIO_PROMPT_CACHE': 'off'})
        for role in ('web', 'worker'):
            self.assertEqual(details.get('features'), self.started(world, role))


if __name__ == '__main__':
    unittest.main()
