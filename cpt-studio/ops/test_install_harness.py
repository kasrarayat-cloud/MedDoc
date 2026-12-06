"""Unit tests for the harness additions to ops/install.py (cpt-studio/HARNESS.md): the participants' optional
credentials, their modes and mounts, the passages phase, the migration-safety check, the worker's stop timeout, and what
a rollback does with participant stages and codes. No Docker, sudo, network or database.

The Fable coding build (DECISIONS D351-D353) left the participants' modes to a switch-back's previous pair and removed
the access check; the app phase here is the coding build's (AppPhaseCodingTests: the coder's copy and loader check, the
pair started with every earlier provider disabled), on the same AppWorld.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_*.py' -v

Every refusal is proven to refuse BEFORE it acts: the acting call (the copy, the migrate, the replacement, the import,
the build, the stop) is recorded and asserted not to have happened. Root-helper bodies run in-process against temporary
directories, as in test_install. Every credential value here is synthetic.
"""
import ast
import base64
import io
import json
import os
import subprocess
import sys
import tarfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import HARDENED_LIMITS  # noqa: E402
from test_install import (FakeOwnership, TemporaryDirectoryTest, earlier_text, guard_host,  # noqa: E402
                          pre_switch_answer, release_host, run_body)


def setUpModule():
    guard_host()  # no test here reaches Docker, sudo, nginx or a live port (test_install)


def tearDownModule():
    release_host()


APP_ROOT = Path(__file__).resolve().parents[1]
REVISION = 'a' * 40
OTHER = 'b' * 40
IMAGE = 'sha256:' + 'c' * 64
RULING = 'docs/foundation/rulings/2026-10-23-cpt-studio-gi.md'
FILES_MOUNT = f'type=volume,src={install.FILES_VOLUME},dst={install.STATE_DIR}'
INSTALLED = {'exists': True, 'kind': 'file', 'uid': install.APP_UID, 'gid': install.APP_UID, 'mode': '0o400'}
ASTRA, FABLE = install.PARTICIPANTS['astra'], install.PARTICIPANTS['fable']
# Synthetic stand-ins for vendor keys: never real, long enough to be matched by the scan.
OPENAI_VALUE = 'sk-synthetic-openai-0123456789abcdefghijklmnopqrstuv'
ANTHROPIC_VALUE = 'sk-ant-synthetic-0123456789abcdefghijklmnopqrstuv'
OPENAI_FILE = f'# synthetic\nOPENAI_API_KEY={OPENAI_VALUE}\nOPENAI_PROJECT=proj_synthetic0123\n'.encode()
ANTHROPIC_FILE = f'export ANTHROPIC_API_KEY="{ANTHROPIC_VALUE}"  # synthetic\n'.encode()
ELEVENLABS_VALUE = 'sk_synthetic_elevenlabs_0123456789abcdefghijklmnopq'  # release 4.2: Dictation's speech key
ELEVENLABS_FILE = f'ELEVENLABS_API_KEY={ELEVENLABS_VALUE}\n'.encode()
CORTI_VALUE = 'synthetic-corti-client-secret-0123456789'
CORTI_FILE = (f'CORTI_CLIENT_ID=synthetic-client\nCORTI_CLIENT_SECRET={CORTI_VALUE}\nCORTI_ENVIRONMENT=eu\n'
              'CORTI_TENANT_NAME=synthetic-tenant\n').encode()
# The interpreter's credential (AMENDMENT-2 1.11): the Fable participant's file, whose synthetic stand-in is
# ANTHROPIC_FILE; the earlier Gemini interpreter's own key copy (DECISIONS D14: one line GEMINI_API_KEY=<53 characters>,
# 69 bytes), synthetic and in that shape, which the installer now only reports (install.LEGACY_INTERPRETER_COPY).
INTERPRETER = install.INTERPRETER
GEMINI_VALUE = 'synthetic-gemini-key-' + '0123456789abcdefghijklmnopqrstuvwxyz'[:32]
GEMINI_FILE = f'GEMINI_API_KEY={GEMINI_VALUE}\n'.encode()


def flags(argv, flag):
    return [argv[i + 1] for i, part in enumerate(argv) if part == flag]


def settings_value(name):
    """A literal assignment in the EARLIER revision's cptstudio/settings.py, read with ast (no Django settings are loaded
    here): the stage deadlines of the pipeline before the Fable coding build, whose worker this installer parks on the
    way in and starts again on a switch-back (test_install.earlier_text; skipped in a clone without that commit)."""
    tree = ast.parse(earlier_text('cptstudio/settings.py'))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError(f'{name} is not a literal assignment in settings.py')


# --- arguments ------------------------------------------------------------------------

class ParticipantArgumentTests(unittest.TestCase):
    BASE = ['--revision', REVISION, '--receipts', '/tmp/receipts']

    def parse(self, *extra):
        with mock.patch('sys.stderr', io.StringIO()):
            return install.parse_args([*self.BASE, *extra])

    def refused(self, *extra):
        stderr = io.StringIO()
        with self.assertRaises(SystemExit) as caught, mock.patch('sys.stderr', stderr):
            install.parse_args([*self.BASE, *extra])
        self.assertEqual(caught.exception.code, 2)
        return stderr.getvalue()

    def test_participants_are_a_switch_backs_and_disabled_unless_named_live(self):
        # the Fable coding build has no participant (DECISIONS D351): only a switch-back names one, for the previous pair
        args = self.parse('--phase', 'switch-back', '--provider-mode', 'disabled')
        self.assertEqual((args.astra_mode, args.fable_mode), ('disabled', 'disabled'))
        # release 1 (A8): a participant is never started live again (no BAA); disabled is the only mode left
        args = self.parse('--phase', 'switch-back', '--provider-mode', 'disabled', '--astra-mode', 'disabled',
                          '--fable-mode', 'disabled')
        self.assertEqual((args.astra_mode, args.fable_mode), ('disabled', 'disabled'))
        self.assertEqual(self.parse('--phase', 'passages').phase, 'passages')
        # an app phase names none: its pair runs them disabled (release 4, RL-r1-0-4: it names billing's mode)
        args = self.parse('--phase', 'app', '--coding-mode', 'disabled', '--billing', 'off', '--speech-mode', 'disabled', '--note-mode', 'disabled')
        self.assertEqual((args.astra_mode, args.fable_mode, args.provider_mode), ('disabled', 'disabled', None))

    def test_refusals(self):
        # release 1 (A8): live is refused whatever authority is given - no participant has a BAA
        for flag in ('--astra-mode', '--fable-mode'):
            for authority in ((), ('--authorization-ref', RULING)):
                with self.subTest(flag=flag, authority=authority):
                    said = self.refused('--phase', 'switch-back', '--provider-mode', 'disabled', flag, 'live', *authority)
                    self.assertIn(f'{flag} live is refused', said)
                    self.assertIn('business associate agreement', said)
        # replay is for tests and development only (HARNESS.md 8): the installer offers disabled and live
        self.refused('--phase', 'switch-back', '--provider-mode', 'disabled', '--astra-mode', 'replay')
        self.assertIn('only applies to',
                      self.refused('--phase', 'switch-back', '--provider-mode', 'disabled', '--astra-mode', 'disabled',
                                   '--authorization-ref', RULING))
        # the access check is gone with the participants (no phase takes it), and so is an app phase's participant
        self.assertIn('unrecognized arguments: --access-check',
                      self.refused('--phase', 'app', '--coding-mode', 'live', '--authorization-ref', RULING,
                                   '--access-check'))
        for phase in ('preflight', 'secrets', 'passages', 'verify', 'rollback-app', 'app'):
            for extra in (('--astra-mode', 'disabled'), ('--fable-mode', 'live'), ('--provider-mode', 'live')):
                with self.subTest(phase=phase, extra=extra):
                    said = self.refused('--phase', phase, *(('--coding-mode', 'disabled') if phase == 'app' else ()),
                                        *extra)
                    self.assertIn(f'{extra[0]} is not used by --phase {phase}', said)


# --- docker arguments -----------------------------------------------------------------

class ParticipantServiceArgumentTests(unittest.TestCase):
    def test_only_the_worker_mounts_a_live_participants_file_read_only(self):
        modes = {'astra': 'live', 'fable': 'disabled'}
        worker = install.service_args('worker', IMAGE, REVISION, 'disabled', RULING, modes)
        web = install.service_args('web', IMAGE, REVISION, 'disabled', RULING, modes)
        self.assertEqual(flags(worker, '--mount'), [
            FILES_MOUNT, f'type=bind,src={ASTRA["target"]},dst=/run/cpt-studio/openai-credentials.env,readonly'])
        self.assertEqual(flags(web, '--mount'), [FILES_MOUNT])  # the path, never the file
        for argv in (worker, web):
            env = flags(argv, '-e')
            for expected in ('CPT_STUDIO_ASTRA_MODE=live', 'CPT_STUDIO_FABLE_MODE=disabled',
                             'CPT_STUDIO_OPENAI_CREDENTIALS_FILE=/run/cpt-studio/openai-credentials.env',
                             f'CPT_STUDIO_AUTHORIZATION_REF={RULING}', 'CPT_STUDIO_PROVIDER_MODE=disabled'):
                self.assertIn(expected, env)
            self.assertFalse([item for item in env if item.startswith('CPT_STUDIO_ANTHROPIC_CREDENTIALS_FILE=')])
            self.assertFalse([item for item in env if item.startswith('CPT_STUDIO_CORTI_CREDENTIALS_FILE=')])

    def test_all_three_live(self):
        modes = {'astra': 'live', 'fable': 'live'}
        worker = install.service_args('worker', IMAGE, REVISION, 'live', RULING, modes)
        self.assertEqual(flags(worker, '--mount'), [
            FILES_MOUNT, f'type=bind,src={install.CORTI_TARGET},dst={install.CREDENTIALS_IN_CONTAINER},readonly',
            f'type=bind,src={ASTRA["target"]},dst={ASTRA["mounted"]},readonly',
            f'type=bind,src={FABLE["target"]},dst=/run/cpt-studio/anthropic-credentials.env,readonly'])
        env = flags(worker, '-e')
        self.assertIn('CPT_STUDIO_ANTHROPIC_CREDENTIALS_FILE=/run/cpt-studio/anthropic-credentials.env', env)
        self.assertIn('CPT_STUDIO_FABLE_MODE=live', env)
        web = install.service_args('web', IMAGE, REVISION, 'live', RULING, modes)
        self.assertEqual(flags(web, '--mount'), [FILES_MOUNT])
        self.assertEqual(flags(web, '-e'), env)  # the web is named everything the worker is, and holds no file

    def test_without_participants_both_are_disabled_and_no_participant_file_is_named(self):
        for role in ('web', 'worker'):
            for argv in (install.service_args(role, IMAGE, REVISION, 'live', RULING),
                         install.service_args(role, IMAGE, REVISION, 'disabled', '', {'astra': 'disabled'})):
                with self.subTest(role=role):
                    env = flags(argv, '-e')
                    self.assertIn('CPT_STUDIO_ASTRA_MODE=disabled', env)
                    self.assertIn('CPT_STUDIO_FABLE_MODE=disabled', env)
                    joined = ' '.join(argv).lower()
                    self.assertNotIn('openai', joined)
                    self.assertNotIn('anthropic', joined)

    def test_one_shots_never_run_a_participant(self):
        calls = []

        def fake_run(argv, **kwargs):
            calls.append(argv)
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
        with mock.patch.object(install, 'run', fake_run), mock.patch.object(install, 'inspect', return_value=None):
            install.oneshot(IMAGE, ['migrate'], b'')
            install.oneshot(IMAGE, ['manage', 'shell', '-c', install.PARTICIPANT_CREDENTIALS_CHECKS['fable']], b'',
                            network='none', participant_files=('fable',))
        plain, checked = calls
        self.assertIn('CPT_STUDIO_ASTRA_MODE=disabled', flags(plain, '-e'))
        self.assertIn('CPT_STUDIO_FABLE_MODE=disabled', flags(plain, '-e'))
        self.assertNotIn('anthropic', ' '.join(plain))
        # the parse check: the participant's file at the worker's path, read-only, named by its setting, offline,
        # and the participant itself still disabled
        self.assertEqual(flags(checked, '--network'), ['none'])
        self.assertEqual(flags(checked, '--mount'),
                         [f'type=bind,src={FABLE["target"]},dst={FABLE["mounted"]},readonly'])
        self.assertIn(f'CPT_STUDIO_ANTHROPIC_CREDENTIALS_FILE={FABLE["mounted"]}', flags(checked, '-e'))
        self.assertIn('CPT_STUDIO_FABLE_MODE=disabled', flags(checked, '-e'))
        self.assertIn('CPT_STUDIO_PROVIDER_MODE=disabled', flags(checked, '-e'))

    def test_the_parse_checks_call_the_applications_own_loaders(self):
        for name, loader, setting in (('astra', 'load_openai_credentials', 'OPENAI_CREDENTIALS_FILE'),
                                      ('fable', 'load_anthropic_credentials', 'ANTHROPIC_CREDENTIALS_FILE')):
            body = install.PARTICIPANT_CREDENTIALS_CHECKS[name]
            compile(body, name, 'exec')
            self.assertIn(f'from studio.participants.credentials import {loader}\n', body)
            self.assertIn(f'{loader}(settings.{setting})\n', body)
            # the setting the check reads is the one the EARLIER revision's settings.py defines from the variable the
            # installer sets: these checks run only on a switch-back, inside that revision's image (skipped in a clone
            # without that commit, as test_install.earlier_text says)
            source = earlier_text('cptstudio/settings.py')
            self.assertIn(f"{setting} = _env('{setting}', '')", source)
            # and the loader exists in that revision's studio/participants/credentials.py
            self.assertIn(f'def {loader}(', earlier_text('studio/participants/credentials.py'))
            self.assertEqual(install.PARTICIPANTS[name]['file_env'], f'CPT_STUDIO_{setting}')

    def test_no_secret_name_or_value_is_ever_an_argument(self):
        modes = {'astra': 'live', 'fable': 'live'}
        for argv in (install.service_args('worker', IMAGE, REVISION, 'live', RULING, modes),
                     install.service_args('web', IMAGE, REVISION, 'live', RULING, modes)):
            joined = ' '.join(argv)
            for name in ('API_KEY', 'WORKSPACE_ID', 'OPENAI_PROJECT', 'SECRET_KEY', 'DB_PASSWORD', 'CLIENT_SECRET'):
                self.assertNotIn(name, joined)


class StopTimeoutTests(unittest.TestCase):
    def test_the_worker_outlasts_every_send_deadline(self):
        participant = settings_value('PARTICIPANT_SEND_DEADLINE_SECONDS')
        corti = settings_value('PROVIDER_READ_TIMEOUT_SECONDS') + 30  # jobs._send's deadline_s
        self.assertEqual(participant, 330)
        self.assertGreater(install.STOP_SECONDS['worker'], participant)
        self.assertGreater(install.STOP_SECONDS['worker'], corti)
        self.assertEqual(flags(install.service_args('worker', IMAGE, REVISION, 'disabled', ''), '--stop-timeout'),
                         [str(install.STOP_SECONDS['worker'])])
        # the access check, which sent once and had its own bound, went with the participants (DECISIONS D351)
        self.assertFalse(hasattr(install, 'ACCESS_CHECK_SECONDS'))
        # AMENDMENT-2 1.12 (DECISIONS D289's G2-01): each of the interpreter's reading stages - its 1,320 s send, the
        # 15 s recording and 45 s of its own work: 1,380 s - ends before the worker is stopped (D49's 510/560 s are the
        # dormant Gemini adapter's alone now)
        deadlines = settings_value('JOB_DEADLINE_SECONDS')
        for kind, send in (('interpret', 'INTERPRETER_SEND_DEADLINE_SECONDS'),
                           ('appraise', 'APPRAISER_SEND_DEADLINE_SECONDS')):
            with self.subTest(kind=kind):
                self.assertEqual((settings_value(send), deadlines[kind]), (1320, 1380))
                self.assertGreater(deadlines[kind], settings_value(send))
                self.assertGreater(install.STOP_SECONDS['worker'], deadlines[kind])

    def test_the_worker_outlasts_every_stage_deadline(self):
        # W9R-BUILD-LIST B21 (G2-01 (i), F8's half; DECISIONS D289): with STOP_SECONDS['worker'] 3,600 (the Fable coding
        # build; 1,800 since round r3), the stop outlasts every stage kind's JOB_DEADLINE_SECONDS of the earlier worker
        # this installer stops, so a deploy's docker stop lets the stage it is in finish - a reading's or a question
        # round's sends included - instead of cutting it into an unknown outcome
        self.assertEqual(install.STOP_SECONDS['worker'], 3600)
        deadlines = settings_value('JOB_DEADLINE_SECONDS')
        self.assertGreaterEqual(len(deadlines), 12)  # positive control: the whole table was read
        self.assertEqual(max(deadlines.values()), 1588)  # the question stage's, the longest
        self.assertEqual(max(value for kind, value in deadlines.items() if kind != 'question'), 1380)  # the readings'
        for kind, deadline in deadlines.items():
            with self.subTest(kind=kind):
                self.assertGreater(install.STOP_SECONDS['worker'], deadline)

    def test_the_worker_outlasts_a_whole_tool_loop_and_every_stale_sweeps_bound(self):
        # harness@2 (HARNESS.md 11.2): one participant phase is a loop of at most PARTICIPANT_MAX_EXCHANGES exchanges
        # within PARTICIPANT_LOOP_DEADLINE_SECONDS; a stop must let it record its outcome, and a stage the stop
        # outlasts is one the stale-stage sweep settles as cut short anyway. AMENDMENT-2 1.12: the reading stages
        # have a stale threshold of their own (1,440 s; round r3: 1,560 s for appraise, which plans the first question
        # round, and 1,768 s for the question stage), and the stop (3,600 s) is above every threshold.
        loop, stale = settings_value('PARTICIPANT_LOOP_DEADLINE_SECONDS'), settings_value('STALE_RUNNING_SECONDS')
        by_kind = settings_value('STALE_RUNNING_SECONDS_BY_KIND')
        self.assertEqual((loop, stale, by_kind), (540, 600, {'interpret': 1440, 'appraise': 1560, 'question': 1768}))
        self.assertGreater(install.STOP_SECONDS['worker'], loop)
        self.assertGreater(install.STOP_SECONDS['worker'], max([stale, *by_kind.values()]))
        self.assertEqual(install.STOP_SECONDS['web'], 30)  # the web sends nothing: unchanged
        self.assertGreater(loop, settings_value('PARTICIPANT_EXCHANGE_READ_TIMEOUT_SECONDS'))

    def test_each_participant_stage_ends_before_the_sweep_and_the_stop_outlasts_it(self):
        # HARNESS.md 12.1: a phase-1 or peer stage's deadline covers the loop plus its own bookkeeping, below the
        # stale-stage sweep's bound, and the worker's stop timeout is above it
        loop, stale = settings_value('PARTICIPANT_LOOP_DEADLINE_SECONDS'), settings_value('STALE_RUNNING_SECONDS')
        deadlines = settings_value('JOB_DEADLINE_SECONDS')
        for kind in ('astra', 'fable', 'astra_peer', 'fable_peer'):
            with self.subTest(kind=kind):
                self.assertGreater(deadlines[kind], loop)
                self.assertLess(deadlines[kind], stale)
                self.assertGreater(install.STOP_SECONDS['worker'], deadlines[kind])

    def test_parking_and_removing_wait_for_the_whole_stop_timeout(self):
        calls = []

        def fake_docker(*args, **kwargs):
            calls.append((args, kwargs))
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
        worker = {'Id': 'w', 'Image': 'old', 'Config': {'Labels': {install.LABEL: '1', install.ROLE_LABEL: 'worker'}}}
        with mock.patch.object(install, 'docker', fake_docker), \
                mock.patch.object(install, 'inspect', side_effect=[None, worker, worker, worker]), \
                mock.patch.object(install, 'keep_container_log', return_value={'kept': 0}):  # A13, before its rm
            install.park('worker')
            install.remove_service_container(install.SERVICES['worker'], 'worker')
            install.stop_service_container(install.SERVICES['worker'], 'worker')
        stops = [(args, kwargs) for args, kwargs in calls if args[0] == 'stop']
        self.assertEqual([args[:3] for args, _ in stops], [('stop', '--time', '3600')] * 3)  # the Fable coding build
        self.assertTrue(all(kwargs['timeout'] > 3600 for _, kwargs in stops))


class ServiceMountTests(unittest.TestCase):
    def container(self, role, mounts, port=install.WEB_PORT):
        return {'Image': IMAGE, 'Config': {'User': f'{install.APP_UID}:{install.APP_UID}',
                                           'Labels': {install.LABEL: '1', install.ROLE_LABEL: role}},
                'HostConfig': {'ReadonlyRootfs': True, 'CapDrop': ['ALL'], 'SecurityOpt': ['no-new-privileges'],
                               **HARDENED_LIMITS,
                               'PortBindings': ({'8000/tcp': [{'HostIp': '127.0.0.1', 'HostPort': str(port)}]}
                                                if role == 'web' else {})},
                'Mounts': mounts}

    def bind(self, source, destination, writable=False):
        return {'Type': 'bind', 'Source': source, 'Destination': destination, 'RW': writable}

    def test_only_the_worker_holds_credentials_and_only_read_only(self):
        volume = {'Type': 'volume', 'Name': install.FILES_VOLUME, 'Destination': install.STATE_DIR, 'RW': True}
        credentials = [self.bind(install.CORTI_TARGET, install.CREDENTIALS_IN_CONTAINER),
                       self.bind(ASTRA['target'], ASTRA['mounted']), self.bind(FABLE['target'], FABLE['mounted'])]
        self.assertEqual(install.service_problems(self.container('worker', [volume, *credentials]), 'worker', IMAGE),
                         [])
        self.assertEqual(install.service_problems(self.container('web', [volume]), 'web', IMAGE), [])
        # either blue/green port, and exactly the one named when one is
        for port in install.WEB_PORTS:
            self.assertEqual(install.service_problems(self.container('web', [volume], port), 'web', IMAGE), [])
            self.assertEqual(install.service_problems(self.container('web', [volume], port), 'web', IMAGE, port=port),
                             [])
        self.assertEqual(install.service_problems(self.container('web', [volume], 9151), 'web', IMAGE, port=9150),
                         ['unexpected published ports'])
        self.assertEqual(install.service_problems(self.container('web', [volume], 9152), 'web', IMAGE),
                         ['unexpected published ports'])
        for role, mounts in (('web', [volume, self.bind(ASTRA['target'], ASTRA['mounted'])]),
                             ('worker', [volume, self.bind(ASTRA['target'], ASTRA['mounted'], writable=True)]),
                             ('worker', [volume, self.bind('/etc/passwd', ASTRA['mounted'])]),
                             ('worker', [volume, self.bind(ASTRA['target'], FABLE['mounted'])])):
            with self.subTest(role=role, mounts=mounts[1:]):
                self.assertEqual(len(install.service_problems(self.container(role, mounts), role, IMAGE)), 1)


# --- the participants' credentials: the secrets phase -----------------------------------

class ParticipantSecretsHelperTests(TemporaryDirectoryTest):
    """H_PARTICIPANT_SECRETS executed in-process; copied_credentials() builds its parameters and mounts for real. The
    helper is read here over both participants' specs, as earlier secrets phases ran it; the Fable coding build's
    secrets phase runs it over the coder's Anthropic file (coding_secrets) and, from release 4.2, in a run of its own,
    over Dictation's speech key (speech_secrets; the last tests below)."""

    def setUp(self):
        super().setUp()
        self.target = self.tmp / 'target'
        self.sources = self.tmp / 'sources'
        self.target.mkdir(mode=0o700)
        self.sources.mkdir(mode=0o700)
        os.chmod(self.sources, 0o700)
        self.fake = FakeOwnership()
        self.fake.owners[str(self.sources)] = (0, 0)
        self.helper_calls = []

    def source(self, name, data, *, mode=0o600, root=True):
        path = self.sources / name
        path.write_bytes(data)
        os.chmod(path, mode)
        if root:
            self.fake.owners[str(path)] = (0, 0)
        else:
            self.fake.owners.pop(str(path), None)  # the file's real owner, this test's user
        return path

    def helper(self, body, params, *, mounts, sensitive=False, **kwargs):
        """run_helper, the body run here: the real one's refusal on an 'error' answer included."""
        self.helper_calls.append({'params': params, 'mounts': mounts, 'sensitive': sensitive})
        result = run_body(body, params, {"'/target'": repr(str(self.target)), "'/sources'": repr(str(self.sources))},
                          self.fake)
        if result.get('error'):
            raise install.InstallError(f'Root helper refused: {result["error"]}', details=result)
        return result

    def secrets(self, folder=None):
        folder = folder or {'exists': True, 'kind': 'dir', 'uid': 0, 'gid': 0, 'mode': '0o700'}
        with mock.patch.object(install, 'helper_stat', return_value={install.PROVIDER_SOURCES: folder}), \
                mock.patch.object(install, 'run_helper', self.helper):
            return install.copied_credentials(install.PARTICIPANTS, 'participant')

    def refused(self, folder=None):
        before = sorted(path.name for path in self.target.iterdir())
        with self.assertRaises(install.InstallError) as caught:
            self.secrets(folder)
        self.assertEqual(sorted(path.name for path in self.target.iterdir()), before)  # nothing was written
        text = str(caught.exception) + json.dumps(caught.exception.details)
        for value in (OPENAI_VALUE, ANTHROPIC_VALUE, 'proj_synthetic0123', ELEVENLABS_VALUE):
            self.assertNotIn(value, text)
        return str(caught.exception)

    def speech(self, folder=None):
        """speech_secrets through the helper run here (release 4.2: Dictation's speech key, a run of its own)."""
        folder = folder or {'exists': True, 'kind': 'dir', 'uid': 0, 'gid': 0, 'mode': '0o700'}
        with mock.patch.object(install, 'helper_stat', return_value={install.PROVIDER_SOURCES: folder}), \
                mock.patch.object(install, 'run_helper', self.helper):
            return install.speech_secrets()

    def phase(self, folder=None):
        """phase_secrets with the two-file set stood in for and both credential runs through the helper run here."""
        folder = folder or {'exists': True, 'kind': 'dir', 'uid': 0, 'gid': 0, 'mode': '0o700'}
        stat = {install.PROVIDER_SOURCES: folder, install.LEGACY_INTERPRETER_COPY: {'exists': False}}

        def helper(body, params, **kwargs):
            if body is install.H_ETC_DIR:
                return {'etc_dir': 'present'}
            if body is install.H_SECRETS:
                return {'state': 'present', 'files': {}}
            return self.helper(body, params, **kwargs)
        with mock.patch.object(install, 'run_helper', helper), \
                mock.patch.object(install, 'helper_stat', side_effect=lambda paths: {p: stat[p] for p in paths}):
            return install.phase_secrets(SimpleNamespace())

    def owner(self, name):
        return self.fake.owners.get(str(self.target / name))

    def test_copies_each_source_once_byte_for_byte_and_reports_names_only(self):
        self.source('openai.env', OPENAI_FILE)
        self.source('anthropic.env', ANTHROPIC_FILE)
        report = self.secrets()
        self.assertEqual(report, {
            'astra': {'state': 'created', 'source': 'present', 'key_names': ['OPENAI_API_KEY', 'OPENAI_PROJECT']},
            'fable': {'state': 'created', 'source': 'present', 'key_names': ['ANTHROPIC_API_KEY']}})
        for name, data in (('openai-credentials.env', OPENAI_FILE), ('anthropic-credentials.env', ANTHROPIC_FILE)):
            path = self.target / name
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual(os.stat(path).st_mode & 0o777, 0o400)
            self.assertEqual(self.owner(name), (install.APP_UID, install.APP_UID))
        self.assertEqual(sorted(path.name for path in self.target.iterdir()),
                         ['anthropic-credentials.env', 'openai-credentials.env'])  # no staged file left
        call = self.helper_calls[0]
        self.assertTrue(call['sensitive'])
        self.assertEqual(call['mounts'], [f'type=bind,src={install.ETC_DIR},dst=/target',
                                          f'type=bind,src={install.PROVIDER_SOURCES},dst=/sources,readonly'])
        for value in (OPENAI_VALUE, ANTHROPIC_VALUE, 'proj_synthetic0123'):
            self.assertNotIn(value, json.dumps(report))
            self.assertNotIn(value, json.dumps(call['params']))
        again = self.secrets()
        self.assertEqual({name: entry['state'] for name, entry in again.items()},
                         {'astra': 'present', 'fable': 'present'})
        self.assertEqual((self.target / 'openai-credentials.env').read_bytes(), OPENAI_FILE)

    def test_a_missing_source_leaves_its_participant_not_provided(self):
        self.source('openai.env', OPENAI_FILE)
        report = self.secrets()
        self.assertEqual(report['astra']['state'], 'created')
        self.assertEqual(report['fable'], {'state': 'not provided', 'source': 'absent', 'key_names': []})
        self.assertFalse((self.target / 'anthropic-credentials.env').exists())

    def test_without_the_sources_directory_nothing_is_mounted_or_written(self):
        report = self.secrets({'exists': False})
        self.assertEqual({name: entry['state'] for name, entry in report.items()},
                         {'astra': 'not provided', 'fable': 'not provided'})
        self.assertEqual(self.helper_calls[0]['mounts'], [f'type=bind,src={install.ETC_DIR},dst=/target'])
        self.assertEqual(list(self.target.iterdir()), [])

    def test_a_copy_whose_source_was_removed_stays_present(self):
        source = self.source('openai.env', OPENAI_FILE)
        self.secrets()
        source.unlink()
        report = self.secrets()
        self.assertEqual(report['astra'], {'state': 'present', 'source': 'absent',
                                           'key_names': ['OPENAI_API_KEY', 'OPENAI_PROJECT']})

    def test_every_refusal_writes_nothing_for_either_participant(self):
        good = ('anthropic.env', ANTHROPIC_FILE)
        cases = {
            'group-readable source': (('openai.env', OPENAI_FILE, 0o640, True), 'not a root-owned 0600 regular file'),
            'source not owned by root': (('openai.env', OPENAI_FILE, 0o600, False), 'not a root-owned 0600'),
            'no API key name': (('openai.env', b'OPENAI_PROJECT=proj_synthetic0123\n', 0o600, True),
                                'lacks key name(s): OPENAI_API_KEY'),
            'another key': (('openai.env', OPENAI_FILE + b'OPENAI_ORG=org-synthetic-0123456789\n', 0o600, True),
                            '1 line(s) setting no key of OPENAI_API_KEY, OPENAI_PROJECT'),
            'a pasted key with no name': (('openai.env', OPENAI_FILE + OPENAI_VALUE.encode() + b'\n', 0o600, True),
                                          '1 line(s) setting no key'),
            'a repeated key': (('openai.env', OPENAI_FILE + f'OPENAI_API_KEY={OPENAI_VALUE}x\n'.encode(), 0o600, True),
                               'sets OPENAI_API_KEY more than once'),
            'too large': (('openai.env', OPENAI_FILE + b'#' * install.PARTICIPANT_FILE_LIMIT, 0o600, True),
                          'larger than'),
        }
        for label, ((name, data, mode, root), message) in cases.items():
            with self.subTest(label):
                for path in self.sources.iterdir():
                    path.unlink()
                self.source(*good)
                self.source(name, data, mode=mode, root=root)
                self.assertIn(message, self.refused())
        # A pasted key is counted, never echoed: the unknown "name" here would be the key itself.
        for path in self.sources.iterdir():
            path.unlink()
        self.source('openai.env', f'{OPENAI_VALUE}=\nOPENAI_API_KEY={OPENAI_VALUE}\n'.encode())
        self.assertIn('1 line(s) setting no key', self.refused())

    def test_a_link_a_non_root_directory_and_a_staged_leftover_are_refused(self):
        self.source('anthropic.env', ANTHROPIC_FILE)
        elsewhere = self.tmp / 'elsewhere.env'  # a file that would pass every check, but reached through a link
        elsewhere.write_bytes(OPENAI_FILE)
        os.chmod(elsewhere, 0o600)
        self.fake.owners[str(elsewhere)] = (0, 0)
        (self.sources / 'openai.env').symlink_to(elsewhere)
        self.fake.owners[str(self.sources / 'openai.env')] = (0, 0)  # what a followed link would report (the shim
        # keys owners by the path opened)
        self.assertIn('openai.env is not a root-owned 0600 regular file', self.refused())
        (self.sources / 'openai.env').unlink()
        self.fake.owners[str(self.sources)] = (os.getuid(), os.getgid())
        self.assertIn('is not a root-owned 0700 directory', self.refused())
        self.fake.owners[str(self.sources)] = (0, 0)
        (self.target / '.anthropic-credentials.env.new').write_bytes(b'interrupted')
        self.assertIn('from an interrupted run exists', self.refused())

    def test_the_phase_refuses_a_sources_directory_that_is_not_root_only_before_mounting_it(self):
        for folder in ({'exists': True, 'kind': 'dir', 'uid': 1000, 'gid': 0, 'mode': '0o700'},
                       {'exists': True, 'kind': 'dir', 'uid': 0, 'gid': 0, 'mode': '0o755'},
                       {'exists': True, 'kind': 'link', 'uid': 0, 'gid': 0, 'mode': '0o777'}):
            with self.subTest(folder=folder), \
                    mock.patch.object(install, 'helper_stat', return_value={install.PROVIDER_SOURCES: folder}), \
                    mock.patch.object(install, 'run_helper') as helper, self.assertRaises(install.InstallError):
                install.coding_secrets()
            helper.assert_not_called()

    def test_an_installed_copy_must_equal_its_source_with_its_owner_and_mode(self):
        source = self.source('openai.env', OPENAI_FILE)
        self.secrets()
        source.write_bytes(OPENAI_FILE.replace(b'0123', b'9999'))
        self.assertIn('differs from its source', self.refused())
        self.assertEqual((self.target / 'openai-credentials.env').read_bytes(), OPENAI_FILE)  # kept as it was
        source.write_bytes(OPENAI_FILE)
        os.chmod(self.target / 'openai-credentials.env', 0o440)
        self.assertIn('is not the 10150:10150 0400 regular file', self.refused())

    def test_phase_secrets_copies_the_coders_file_then_the_speech_key_each_in_its_own_run_after_the_two_file_set(self):
        order, copied = [], []

        def helper(body, params, **kwargs):
            order.append((body, kwargs.get('mounts')))
            if body is install.H_ETC_DIR:
                return {'etc_dir': 'present'}
            if body is install.H_SECRETS:
                self.assertEqual(params, {'app_keys': list(install.APP_ENV_KEYS), 'db_keys': list(install.DB_ENV_KEYS)})
                return {'state': 'present', 'files': {}}
            copied.append([(entry['name'], entry['source'], entry['target']) for entry in params['participants']])
            name = params['participants'][0]['name']
            return {'participants': {name: {'state': 'created', 'source': 'present',
                                            'key_names': [{'anthropic': 'ANTHROPIC_API_KEY',
                                                           'elevenlabs': 'ELEVENLABS_API_KEY'}[name]]}}}
        folder = {'exists': True, 'kind': 'dir', 'uid': 0, 'gid': 0, 'mode': '0o700'}
        for legacy, said in (({'exists': False}, 'absent'),
                             ({'exists': True, 'kind': 'file', 'uid': 10150, 'gid': 10150, 'mode': '0o400'}, 'present')):
            order.clear()
            copied.clear()
            stat = {install.PROVIDER_SOURCES: folder, install.LEGACY_INTERPRETER_COPY: legacy}
            with self.subTest(legacy=said), mock.patch.object(install, 'run_helper', helper), \
                    mock.patch.object(install, 'helper_stat', side_effect=lambda paths: {p: stat[p] for p in paths}):
                result = install.phase_secrets(SimpleNamespace())
                self.assertEqual([body for body, _ in order],
                                 [install.H_ETC_DIR, install.H_SECRETS, install.H_PARTICIPANT_SECRETS,
                                  install.H_PARTICIPANT_SECRETS])
                # Corti's source is no longer mounted: the two-file set reads nothing but /etc/cpt-studio
                self.assertEqual(order[1][1], [f'type=bind,src={install.ETC_DIR},dst=/target'])
                # two copy runs: the coder's Anthropic file first, then (release 4.2) Dictation's speech key, each
                # alone (no Astra source is read)
                self.assertEqual(copied, [[('anthropic', 'anthropic.env', 'anthropic-credentials.env')],
                                          [('elevenlabs', 'speech-elevenlabs.env',
                                            'speech-elevenlabs-credentials.env')]])
                self.assertIn('coding credentials: anthropic created; speech credentials: elevenlabs created',
                              result['summary'])
                self.assertEqual(result['coding_credentials'], {'anthropic': {
                    'state': 'created', 'source': 'present', 'key_names': ['ANTHROPIC_API_KEY']}})
                self.assertEqual(result['speech_credentials'], {'elevenlabs': {
                    'state': 'created', 'source': 'present', 'key_names': ['ELEVENLABS_API_KEY']}})
                for gone in ('participant_credentials', 'interpreter_credentials', 'corti_key_names_present'):
                    self.assertNotIn(gone, result)
                # the earlier interpreter's key copy is reported, never written, read or removed
                self.assertEqual(result['legacy_interpreter_copy']['state'], said)
                self.assertEqual(install.LEGACY_COPY_NOTE in result['summary'], said == 'present')

        def refusing(body, params, **kwargs):
            order.append((body, kwargs.get('mounts')))
            if body is install.H_SECRETS:
                raise install.InstallError('Root helper refused: partial secrets present')
            return {'etc_dir': 'present'}
        order.clear()
        with mock.patch.object(install, 'run_helper', refusing), self.assertRaises(install.InstallError):
            install.phase_secrets(SimpleNamespace())
        self.assertNotIn(install.H_PARTICIPANT_SECRETS, [body for body, _ in order])

    def test_an_answer_that_does_not_say_what_was_done_with_the_coders_file_refuses(self):
        folder = {'exists': True, 'kind': 'dir', 'uid': 0, 'gid': 0, 'mode': '0o700'}
        for answer in ({'participants': {}}, {'participants': {'anthropic': {}}},
                       {'participants': {'anthropic': {'state': None}}}):
            with self.subTest(answer=answer), \
                    mock.patch.object(install, 'helper_stat', return_value={install.PROVIDER_SOURCES: folder}), \
                    mock.patch.object(install, 'run_helper', return_value=answer), \
                    self.assertRaisesRegex(install.InstallError, 'did not say what it did with the Anthropic file'):
                install.coding_secrets()

    def test_speech_secrets_copies_the_key_once_byte_for_byte_and_reports_its_name_only(self):
        # release 4.2 (D682): through the real helper, a run of its own
        self.source('speech-elevenlabs.env', ELEVENLABS_FILE)
        report = self.speech()
        self.assertEqual(report, {'elevenlabs': {'state': 'created', 'source': 'present',
                                                 'key_names': ['ELEVENLABS_API_KEY']}})
        path = self.target / 'speech-elevenlabs-credentials.env'
        self.assertEqual(path.read_bytes(), ELEVENLABS_FILE)
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o400)
        self.assertEqual(self.owner('speech-elevenlabs-credentials.env'), (install.APP_UID, install.APP_UID))
        self.assertEqual(sorted(path.name for path in self.target.iterdir()), ['speech-elevenlabs-credentials.env'])
        call = self.helper_calls[0]
        self.assertEqual([(entry['name'], entry['source_path'], entry['target_path'], entry['required'],
                           entry['optional']) for entry in call['params']['participants']],
                         [('elevenlabs', install.SPEECH['source'], install.SPEECH['target'], ['ELEVENLABS_API_KEY'],
                           [])])
        self.assertTrue(call['sensitive'])
        self.assertNotIn(ELEVENLABS_VALUE, json.dumps(report))
        self.assertNotIn(ELEVENLABS_VALUE, json.dumps(call['params']))
        self.assertEqual(self.speech()['elevenlabs']['state'], 'present')
        self.assertEqual(path.read_bytes(), ELEVENLABS_FILE)

    def test_speech_secrets_without_a_source_says_not_provided_and_writes_nothing(self):
        self.source('anthropic.env', ANTHROPIC_FILE)  # the coder's source is not the speech run's to read
        self.assertEqual(self.speech(), {'elevenlabs': {'state': 'not provided', 'source': 'absent', 'key_names': []}})
        self.assertEqual(list(self.target.iterdir()), [])
        self.assertEqual(self.speech({'exists': False})['elevenlabs']['state'], 'not provided')

    def test_every_refusal_of_the_speech_key_writes_no_speech_copy(self):
        cases = {
            'group-readable (D545 first read it 0644)': (ELEVENLABS_FILE, 0o644, True,
                                                         'speech-elevenlabs.env is not a root-owned 0600 regular file'),
            'not owned by root': (ELEVENLABS_FILE, 0o600, False, 'not a root-owned 0600'),
            'another vendor\'s key': (ANTHROPIC_FILE, 0o600, True, 'lacks key name(s): ELEVENLABS_API_KEY'),
            'a pasted key with no name': (ELEVENLABS_VALUE.encode() + b'\n', 0o600, True,
                                          '1 line(s) setting no key of ELEVENLABS_API_KEY'),
            'a repeated key': (ELEVENLABS_FILE + ELEVENLABS_FILE, 0o600, True, 'sets ELEVENLABS_API_KEY more than once'),
            'too large': (ELEVENLABS_FILE + b'#' * install.PARTICIPANT_FILE_LIMIT, 0o600, True, 'larger than'),
        }
        for label, (data, mode, root, message) in cases.items():
            with self.subTest(label):
                for path in self.sources.iterdir():
                    path.unlink()
                self.source('speech-elevenlabs.env', data, mode=mode, root=root)
                with self.assertRaises(install.InstallError) as caught:
                    self.speech()
                self.assertIn(message, str(caught.exception))
                self.assertEqual(list(self.target.iterdir()), [])
                text = str(caught.exception) + json.dumps(caught.exception.details)
                self.assertNotIn(ELEVENLABS_VALUE, text)
                self.assertNotIn(ANTHROPIC_VALUE, text)

    def test_a_speech_copy_that_differs_from_its_source_is_refused_and_kept(self):
        source = self.source('speech-elevenlabs.env', ELEVENLABS_FILE)
        self.speech()
        source.write_bytes(ELEVENLABS_FILE.replace(b'0123', b'9999'))
        with self.assertRaises(install.InstallError) as caught:
            self.speech()
        self.assertIn('differs from its source', str(caught.exception))
        self.assertEqual((self.target / 'speech-elevenlabs-credentials.env').read_bytes(), ELEVENLABS_FILE)

    def test_a_refused_speech_key_never_holds_back_the_coders_copy(self):
        # the refutation of 9328c7a1d: one run for both let a mis-moded speech source block a coder key rotation (and
        # with preflight, the switch-back); the coder's file is copied in its own run first, and the refusal that
        # follows says so
        self.source('anthropic.env', ANTHROPIC_FILE)
        self.source('speech-elevenlabs.env', ELEVENLABS_FILE, mode=0o644)
        with self.assertRaises(install.InstallError) as caught:
            self.phase()
        message = str(caught.exception)
        self.assertIn('speech-elevenlabs.env is not a root-owned 0600 regular file', message)
        self.assertIn("The coder's file was handled first, in its own run (coding credentials: anthropic created)",
                      message)
        self.assertEqual(caught.exception.details['coding_credentials'],
                         {'anthropic': {'state': 'created', 'source': 'present', 'key_names': ['ANTHROPIC_API_KEY']}})
        self.assertEqual(sorted(path.name for path in self.target.iterdir()), ['anthropic-credentials.env'])
        self.assertEqual((self.target / 'anthropic-credentials.env').read_bytes(), ANTHROPIC_FILE)
        for value in (ANTHROPIC_VALUE, ELEVENLABS_VALUE):
            self.assertNotIn(value, message + json.dumps(caught.exception.details))
        # placed right, the phase completes: the coder's copy present, the speech copy created
        os.chmod(self.sources / 'speech-elevenlabs.env', 0o600)
        result = self.phase()
        self.assertEqual({name: entry['state'] for name, entry in
                          {**result['coding_credentials'], **result['speech_credentials']}.items()},
                         {'anthropic': 'present', 'elevenlabs': 'created'})
        # and a coder's source the helper refuses stops the phase before the speech run
        os.chmod(self.sources / 'anthropic.env', 0o640)
        (self.target / 'speech-elevenlabs-credentials.env').unlink()
        calls = len(self.helper_calls)
        with self.assertRaises(install.InstallError):
            self.phase()
        self.assertEqual(len(self.helper_calls), calls + 1)
        self.assertFalse((self.target / 'speech-elevenlabs-credentials.env').exists())

    def test_an_answer_that_does_not_say_what_was_done_with_the_speech_key_refuses(self):
        folder = {'exists': True, 'kind': 'dir', 'uid': 0, 'gid': 0, 'mode': '0o700'}
        for answer in ({'participants': {}}, {'participants': {'elevenlabs': {}}},
                       {'participants': {'elevenlabs': {'state': None}}},
                       {'participants': {'anthropic': {'state': 'present', 'source': 'present', 'key_names': []}}}):
            with self.subTest(answer=answer), \
                    mock.patch.object(install, 'helper_stat', return_value={install.PROVIDER_SOURCES: folder}), \
                    mock.patch.object(install, 'run_helper', return_value=answer), \
                    self.assertRaisesRegex(install.InstallError, 'did not say what it did with the ElevenLabs file'):
                install.speech_secrets()

    def test_preflight_reports_the_speech_source_and_never_refuses_on_it(self):
        # release 4.2: the speech key's source is reported (speech_source_state), never a problem - preflight gates
        # the switch-back to a release without Dictation (the refutation of 9328c7a1d)
        coder, speech = install.CODER['source'], install.SPEECH['source']
        folder = {'exists': True, 'kind': 'dir', 'uid': 0, 'gid': 0, 'mode': '0o700'}
        root_only = {'exists': True, 'kind': 'file', 'uid': 0, 'gid': 0, 'mode': '0o600'}
        for found, said in (({'exists': False}, {'path': speech, 'state': 'absent'}),
                            (root_only, {'path': speech, 'state': 'present',
                                         'judged': 'a root-owned 0600 regular file'}),
                            ({**root_only, 'mode': '0o644'}, {'path': speech, 'state': 'present',
                             'judged': 'not a root-owned 0600 regular file: the secrets phase refuses it, and '
                                       '--speech-mode live with it'}),
                            ({'exists': True, 'kind': 'link', 'uid': 0, 'gid': 0, 'mode': '0o777'},
                             {'path': speech, 'state': 'present',
                              'judged': 'not a root-owned 0600 regular file: the secrets phase refuses it, and '
                                        '--speech-mode live with it'})):
            with self.subTest(found=found):
                paths = {install.PROVIDER_SOURCES: folder, coder: root_only, speech: found}
                self.assertEqual(install.coding_source_problems(paths), [])
                self.assertEqual(install.speech_source_state(paths), said)
        self.assertEqual(install.speech_source_state({}), {'path': speech, 'state': 'not read'})

    def test_preflight_names_a_coder_source_that_is_not_root_only_and_accepts_one_that_is_absent(self):
        coder = install.CODER['source']
        paths = {install.PROVIDER_SOURCES: {'exists': False}, coder: {'exists': False}}
        self.assertEqual(install.coding_source_problems(paths), [])
        paths[install.PROVIDER_SOURCES] = {'exists': True, 'kind': 'dir', 'uid': 0, 'gid': 0, 'mode': '0o700'}
        paths[coder] = {'exists': True, 'kind': 'file', 'uid': 0, 'gid': 0, 'mode': '0o600'}
        self.assertEqual(install.coding_source_problems(paths), [])
        # an Astra source is no longer read: nothing is said of it, whatever its mode
        self.assertEqual(install.coding_source_problems({**paths, ASTRA['source']: {
            'exists': True, 'kind': 'file', 'uid': 1000, 'gid': 0, 'mode': '0o644'}}), [])
        paths[coder] = {'exists': True, 'kind': 'file', 'uid': 0, 'gid': 0, 'mode': '0o644'}
        paths[install.PROVIDER_SOURCES] = {'exists': True, 'kind': 'dir', 'uid': 0, 'gid': 0, 'mode': '0o755'}
        self.assertEqual(install.coding_source_problems(paths),
                         [f'{install.PROVIDER_SOURCES} is not a root-owned 0700 directory',
                          f'{coder} is not a root-owned 0600 regular file'])


class CredentialScanTests(TemporaryDirectoryTest):
    """H_CREDENTIAL_SCAN executed in-process, through credential_free with only run_helper replaced."""

    def setUp(self):
        super().setUp()
        (self.tmp / 'astra').write_bytes(OPENAI_FILE)
        (self.tmp / 'fable').write_bytes(ANTHROPIC_FILE)
        self.mounts = []

    def helper(self, body, params, *, mounts, sensitive=False, **kwargs):
        self.mounts.append((mounts, sensitive))
        return run_body(body, params, {"'/scan/'": repr(str(self.tmp) + '/')})

    def free(self, outputs, names):
        with mock.patch.object(install, 'run_helper', self.helper):
            return install.credential_free(outputs, names)

    def test_a_value_in_any_form_is_found_and_only_key_names_come_back(self):
        self.assertTrue(self.free([b'{"ok": true, "model": "gpt-6-astra"}', b''], ['astra']))
        self.assertFalse(self.free([b'Authorization: Bearer ' + OPENAI_VALUE.encode()], ['astra']))
        self.assertFalse(self.free([b'', b'project proj_synthetic0123 refused'], ['astra']))
        self.assertFalse(self.free([b'x-api-key: ' + ANTHROPIC_VALUE.encode()], ['fable']))  # quoted in the file
        self.assertTrue(self.free([b'x-api-key: ' + ANTHROPIC_VALUE.encode()], ['astra']))  # not this file's
        self.assertEqual(self.mounts[0], ([f'type=bind,src={ASTRA["target"]},dst=/scan/astra,readonly'], True))
        result = run_body(install.H_CREDENTIAL_SCAN, {'blob': base64.b64encode(OPENAI_VALUE.encode()).decode(),
                                                      'files': ['astra'], 'limit': 32000, 'min_length': 8},
                          {"'/scan/'": repr(str(self.tmp) + '/')})
        self.assertEqual(result, {'found': ['OPENAI_API_KEY']})

    def test_when_it_cannot_be_told_the_output_is_not_recorded(self):
        with mock.patch.object(install, 'run_helper', side_effect=install.InstallError('A root helper failed')):
            self.assertFalse(install.credential_free([b'anything'], ['astra']))
        with mock.patch.object(install, 'run_helper', return_value={}):
            self.assertFalse(install.credential_free([b'anything'], ['astra']))
        self.assertTrue(install.credential_free([b'anything'], []))


# --- the app phase: the Fable coder's mode and credential (DECISIONS D351-D353) -----------------

class AppWorld:
    """phase_app's surroundings with Docker, the database and the in-image scripts replaced: ``timeline`` records every
    call that acts or reads, in order; ``answers`` overrides a container's answer by (kind, holder)."""

    def __init__(self, tmp):
        self.tmp, self.timeline, self.answers = tmp, [], {}
        self.scan_dir = tmp / 'scan'
        self.scan_dir.mkdir(exist_ok=True)
        (self.scan_dir / 'astra').write_bytes(OPENAI_FILE)
        (self.scan_dir / 'fable').write_bytes(ANTHROPIC_FILE)
        (self.scan_dir / 'corti').write_bytes(CORTI_FILE)
        # the coder's credential is the Fable participant's file (install.CODER), scanned under its own name
        (self.scan_dir / install.CODER['name']).write_bytes(ANTHROPIC_FILE)
        self.stat = {ASTRA['target']: INSTALLED, FABLE['target']: INSTALLED, install.CORTI_TARGET: INSTALLED,
                     INTERPRETER['target']: INSTALLED, install.CODER['target']: INSTALLED}
        self.interpreter = None  # the interpreter mode replace_services was named with (None: not named)
        self.coding = None  # the coding mode replace_services was named with (None: not named)

    def respond(self, command, kwargs):
        if command[:2] == ['manage', 'shell'] and command[-1] == install.CODING_CREDENTIALS_CHECK:
            return self.answers.get(('parse', 'coding')) or SimpleNamespace(
                returncode=0, stdout=b'coding-credentials-parse-ok\n', stderr=b'')
        if command[:2] == ['manage', 'shell'] and command[-1] == install.CREDENTIALS_CHECK:
            return SimpleNamespace(returncode=0, stdout=b'corti-credentials-parse-ok\n', stderr=b'')
        if command[:2] == ['manage', 'shell'] and command[-1] == install.INTERPRETER_CREDENTIALS_CHECK:
            return self.answers.get(('parse', INTERPRETER['name'])) or SimpleNamespace(
                returncode=0, stdout=f'{INTERPRETER["name"]}-credentials-parse-ok\n'.encode(), stderr=b'')
        if command[:2] == ['manage', 'shell']:
            name = next(name for name, body in install.PARTICIPANT_CREDENTIALS_CHECKS.items() if body == command[-1])
            return self.answers.get(('parse', name)) or SimpleNamespace(
                returncode=0, stdout=f'{name}-credentials-parse-ok\n'.encode(), stderr=b'')
        return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')

    def oneshot(self, image_id, command, env_bytes, **kwargs):
        self.timeline.append(('oneshot', tuple(command[:2]), command, kwargs))
        return self.respond(command, kwargs)

    def app_script(self, image_id, env_bytes, body, params, **kwargs):
        self.timeline.append(('script', body))
        if pre_switch_answer(body) is not None:  # design v2's reads before the switch (step 6b)
            return self.answers.get(('script', body)) or pre_switch_answer(body)
        if body == install.UNRUNNABLE_STAGES:
            return {'known': ['analyze', 'assess', 'astra', 'extract', 'fable', 'predict', 'review2'], 'stuck': 0,
                    'kinds': []}
        return {'encounters': 0, 'changed': {}}

    def replace(self, ctx, image_id, env_bytes, mode, reference, participants=None, **named):
        self.timeline.append(('replace', mode, reference, participants))
        self.interpreter = named.pop('interpreter', None)
        self.coding = named.pop('coding', None)
        assert not named, named  # replace_services takes nothing else by name
        return {'started': {}, 'replaced': {}, 'worker_started_at': '2026-11-09T10:00:00.000Z'}

    def helper(self, body, params, *, mounts, sensitive=False, **kwargs):
        """run_helper for H_CREDENTIAL_SCAN, its body run here on the synthetic credentials files."""
        self.timeline.append(('helper', mounts, sensitive))
        return run_body(body, params, {"'/scan/'": repr(str(self.scan_dir) + '/')})

    def patches(self):
        return [mock.patch.object(install, 'run', return_value=SimpleNamespace(returncode=0)),
                mock.patch.object(install, 'installed_image', return_value=IMAGE),
                mock.patch.object(install, 'require_db'),
                mock.patch.object(install, 'helper_stat',
                                  side_effect=lambda paths: {path: self.stat.get(path, {'exists': False})
                                                             for path in paths}),
                mock.patch.object(install, 'read_protected_env', return_value=b'CPT_STUDIO_SECRET_KEY=synthetic\n'),
                mock.patch.object(install, 'oneshot', self.oneshot),
                mock.patch.object(install, 'app_script', self.app_script),
                mock.patch.object(install, 'replace_services', self.replace),
                mock.patch.object(install, 'retire_parked', return_value={}),  # release 1 (A13): the copies
                mock.patch.object(install, 'run_helper', self.helper)]


def app_args(tmp, *, coding='live', **legacy):
    """An app phase's arguments (the Fable coding build: --coding-mode and --authorization-ref). ``legacy`` sets an
    earlier revision's mode attributes (provider_mode, astra_mode, ...) on it as such args objects carried them: the
    app phase reads none of them."""
    reference = RULING if coding == 'live' else ''
    return SimpleNamespace(phase='app', revision=REVISION, receipts=str(tmp), coding_mode=coding,
                           authorization_ref=reference, **legacy)


class AppPhaseCodingTests(TemporaryDirectoryTest):
    """The REAL phase_app (credential_free included) in an AppWorld: the coder's copy and loader check before anything
    changes, the pair started with the coder in its mode and every earlier provider disabled, and no access check."""

    def setUp(self):
        super().setUp()
        self.world = AppWorld(self.tmp)

    def app(self, args):
        patches = self.world.patches()
        for patcher in patches:
            patcher.start()
        try:
            return install.phase_app(install.Context(args, self.tmp))
        finally:
            for patcher in reversed(patches):
                patcher.stop()

    def acted(self):
        """What changed anything: a migrate or the replacement."""
        return [event for event in self.world.timeline if event[0] == 'replace'
                or (event[0] == 'oneshot' and event[1] == ('migrate',))]

    def test_live_without_the_installed_copy_refuses_before_anything_changes(self):
        for state in ({'exists': False}, {**INSTALLED, 'mode': '0o440'}, {**INSTALLED, 'uid': 0, 'gid': 0},
                      {**INSTALLED, 'kind': 'link'}):
            self.world.timeline.clear()
            self.world.stat[install.CODER['target']] = state
            with self.subTest(state=state), self.assertRaises(install.InstallError) as caught:
                self.app(app_args(self.tmp))
            self.assertIn('--coding-mode live', str(caught.exception))
            self.assertIn(install.CODER['source'], str(caught.exception))
            self.assertFalse([event for event in self.world.timeline if event[0] in ('oneshot', 'replace', 'script')])

    def test_a_copy_its_loader_refuses_stops_before_migrating_and_its_error_is_kept_only_when_clean(self):
        for stderr, kept in ((b'CredentialsError: ANTHROPIC_API_KEY is missing from the credentials file.', True),
                             (b'CredentialsError: bad value ' + ANTHROPIC_VALUE.encode(), False)):
            self.world.timeline.clear()
            self.world.answers[('parse', 'coding')] = SimpleNamespace(returncode=1, stdout=b'', stderr=stderr)
            with self.subTest(kept=kept), self.assertRaises(install.InstallError) as caught:
                self.app(app_args(self.tmp))
            self.assertIn('cannot load /etc/cpt-studio/anthropic-credentials.env', str(caught.exception))
            self.assertIn('--coding-mode live', str(caught.exception))
            self.assertEqual(caught.exception.output, stderr if kept else b'')
            self.assertEqual(self.acted(), [])  # no migrate, no replacement
            self.assertNotIn(ANTHROPIC_VALUE, str(caught.exception))

    def test_the_loader_check_runs_offline_in_the_workers_layout_before_migrate(self):
        self.app(app_args(self.tmp))
        commands = [event for event in self.world.timeline if event[0] == 'oneshot']
        self.assertEqual([event[1] for event in commands], [('manage', 'shell'), ('migrate',)])
        self.assertEqual(commands[0][2][-1], install.CODING_CREDENTIALS_CHECK)
        self.assertEqual(commands[0][3], {'network': 'none', 'coding_file': True, 'timeout': 120})
        # the loader is the coder's own, moved from the participants (the build specification, section 4.1)
        self.assertEqual(install.CODING_CREDENTIALS_CHECK,
                         'from django.conf import settings\n'
                         'from studio.fable.credentials import load_anthropic_credentials\n'
                         'load_anthropic_credentials(settings.ANTHROPIC_CREDENTIALS_FILE)\n'
                         "print('coding-credentials-parse-ok')\n")

    def test_live_starts_the_coder_live_and_every_earlier_provider_disabled(self):
        details = self.app(app_args(self.tmp))
        self.assertIn(('replace', 'disabled', RULING, None), self.world.timeline)
        self.assertEqual((self.world.coding, self.world.interpreter), ('live', None))
        self.assertEqual(details['coding'], {'mode': 'live', 'effort': 'high', 'credentials_loaded': True,
                                             'figures': install.coding_figures()})
        self.assertEqual(details['authorization_ref'], RULING)
        for gone in ('provider_mode', 'participants', 'participant_credentials_loaded', 'access_checks', 'interpreter'):
            self.assertNotIn(gone, details)
        self.assertIn('(coding live, effort high)', details['summary'])
        # nothing was sent, so nothing was scanned: the only container the coder's file reached was the loader check
        self.assertFalse([event for event in self.world.timeline if event[0] == 'helper'])

    def test_disabled_needs_no_copy_and_no_check_and_names_no_mode(self):
        self.world.stat[install.CODER['target']] = {'exists': False}
        details = self.app(app_args(self.tmp, coding='disabled'))
        self.assertEqual([event[1] for event in self.world.timeline if event[0] == 'oneshot'], [('migrate',)])
        self.assertIn(('replace', 'disabled', '', None), self.world.timeline)
        self.assertIsNone(self.world.coding)  # not named: replace_services' default, as a stand-in always took it
        self.assertEqual((details['coding']['mode'], details['coding']['credentials_loaded']), ('disabled', False))
        self.assertIn('(coding disabled, effort high)', details['summary'])

    def test_an_earlier_revisions_modes_on_the_args_are_never_read(self):
        # (d): the app phase neither requires nor mounts Corti's or Astra's file, whatever an args object carries
        for path in (install.CORTI_TARGET, ASTRA['target']):
            self.world.stat[path] = {'exists': False}
        legacy = dict(provider_mode='live', astra_mode='live', fable_mode='live', interpreter_mode='live',
                      access_check=True)
        details = self.app(app_args(self.tmp, **legacy))
        checks = [event[2][-1] for event in self.world.timeline if event[0] == 'oneshot' and event[1] == ('manage', 'shell')]
        self.assertEqual(checks, [install.CODING_CREDENTIALS_CHECK])
        self.assertIn(('replace', 'disabled', RULING, None), self.world.timeline)
        self.assertEqual((self.world.coding, self.world.interpreter), ('live', None))
        self.assertEqual(details['coding']['mode'], 'live')

    def test_an_args_object_that_names_no_coding_mode_installs_it_disabled(self):
        args = SimpleNamespace(phase='app', revision=REVISION, receipts=str(self.tmp), authorization_ref='')
        details = self.app(args)
        self.assertEqual(details['coding']['mode'], 'disabled')
        self.assertIn(('replace', 'disabled', '', None), self.world.timeline)


class NoCredentialValueLeavesTheInstallerTests(TemporaryDirectoryTest):
    """End to end through main(): whatever the coder's loader check writes, no credential value reaches the installer's
    stdout, its stderr, the receipt or any log beside it."""

    def run_main(self, answers):
        world = AppWorld(self.tmp)
        world.answers = answers
        # One receipts directory per run (refutation round 5, R5-SENDS): main keeps the directory's lock for the rest of
        # the process, so every run after the first on a shared one was refused ("another phase is running on these
        # receipts") and its subtest read the first run's receipt.
        receipts = self.tmp / f'receipts-{len(list(self.tmp.glob("receipts-*")))}'
        stdout, stderr = io.StringIO(), io.StringIO()
        umask = os.umask(0o077)
        os.umask(umask)
        patches = world.patches() + [
            mock.patch.object(install, 'check_door', return_value={'declaration_commit': OTHER}),
            mock.patch.object(install, 'check_tree', return_value={'mode': 'exact'}),
            mock.patch('sys.stdout', stdout), mock.patch('sys.stderr', stderr)]
        for patcher in patches:
            patcher.start()
        try:
            code = install.main(['--phase', 'app', '--revision', REVISION, '--receipts', str(receipts),
                                 '--coding-mode', 'live', '--authorization-ref', RULING,
                                 '--billing', 'off',  # release 4 (RL-r1-0-4): the mode is always named
                                 '--speech-mode', 'disabled', '--note-mode', 'disabled'])  # release 4.2 (D682): so are Dictation's
        finally:
            for patcher in reversed(patches):
                patcher.stop()
            os.umask(umask)
        self.assertEqual(json.loads(stdout.getvalue().strip().splitlines()[-1]).get('receipt', '').rsplit('/', 1)[0],
                         str(receipts), 'main did not run: it wrote no receipt of its own')
        written = b''.join(path.read_bytes() for path in receipts.iterdir() if path.is_file())
        return code, stdout.getvalue(), stderr.getvalue(), written, receipts

    def test_no_value_reaches_stdout_stderr_a_receipt_or_a_log(self):
        leaks = {
            'loader check stderr': {('parse', 'coding'): SimpleNamespace(
                returncode=1, stdout=b'', stderr=f'Traceback: value {ANTHROPIC_VALUE} refused'.encode())},
            'loader check stdout and stderr': {('parse', 'coding'): SimpleNamespace(
                returncode=1, stdout=f'ANTHROPIC_API_KEY={ANTHROPIC_VALUE}\n'.encode(),
                stderr=f'401 for x-api-key {ANTHROPIC_VALUE}'.encode())},
        }
        for label, answers in leaks.items():
            with self.subTest(label):
                code, stdout, stderr, written, receipts = self.run_main(answers)
                self.assertEqual(code, 1)
                self.assertNotIn(ANTHROPIC_VALUE, stdout)
                self.assertNotIn(ANTHROPIC_VALUE, stderr)
                self.assertNotIn(ANTHROPIC_VALUE.encode(), written)
                record = json.loads(sorted(receipts.glob('app-*.json'))[-1].read_text())
                self.assertFalse(record['ok'])

    def test_controls_a_clean_run_records_every_receipt(self):
        code, stdout, _, written, receipts = self.run_main({})
        self.assertEqual(code, 0, stdout)
        record = json.loads(sorted(receipts.glob('app-*.json'))[-1].read_text())
        self.assertEqual(record['details']['coding']['mode'], 'live')
        self.assertIn(b'"credentials_loaded": true', written)


# --- the passages phase ------------------------------------------------------------------

class PassagesPhaseTests(TemporaryDirectoryTest):
    LISTING = (b'100644 blob ' + b'1' * 40 + b'\tcpt-studio/studio/reference/data/cms-claims-manual-ch12.json\0'
               b'100644 blob ' + b'2' * 40 + b'\tcpt-studio/studio/reference/data/cms-pfs-rvu26d-doc.json\0')

    def setUp(self):
        super().setUp()
        self.calls, self.results = [], {}

    def oneshot(self, image_id, command, env_bytes, **kwargs):
        self.calls.append(command)
        default = SimpleNamespace(returncode=0, stdout=f'Loaded {command[-1]}\n'.encode(), stderr=b'')
        return self.results.get(tuple(command), default)

    def passages(self, listing=None):
        ctx = install.Context(SimpleNamespace(phase='passages', revision=REVISION), self.tmp)
        listing = self.LISTING if listing is None else listing
        with mock.patch.object(install, 'run', return_value=SimpleNamespace(returncode=0, stdout=listing)) as run, \
                mock.patch.object(install, 'installed_image', return_value=IMAGE), \
                mock.patch.object(install, 'require_db'), \
                mock.patch.object(install, 'read_protected_env', return_value=b''), \
                mock.patch.object(install, 'oneshot', self.oneshot):
            details = install.phase_passages(ctx)
        self.assertEqual(run.call_args.args[0][3:], ['ls-tree', '-r', '-z', '--full-tree', REVISION, '--',
                                                     'cpt-studio/studio/reference/data/'])
        return details

    def test_each_committed_file_is_imported_after_migrations_are_checked(self):
        details = self.passages()
        self.assertEqual(self.calls, [
            ['manage', 'migrate', '--check'],
            ['manage', 'import_passages', '--data', '/app/studio/reference/data/cms-claims-manual-ch12.json'],
            ['manage', 'import_passages', '--data', '/app/studio/reference/data/cms-pfs-rvu26d-doc.json']])
        entry = details['files']['cms-pfs-rvu26d-doc.json']
        self.assertEqual(entry['git_blob'], '2' * 40)
        self.assertEqual(entry['output'], 'Loaded /app/studio/reference/data/cms-pfs-rvu26d-doc.json')
        self.assertTrue(Path(entry['log']).exists())

    def test_pending_migrations_refuse_before_any_import(self):
        self.results[('manage', 'migrate', '--check')] = SimpleNamespace(returncode=1, stdout=b'', stderr=b'')
        with self.assertRaisesRegex(install.InstallError, 'run --phase app first'):
            self.passages()
        self.assertEqual(self.calls, [['manage', 'migrate', '--check']])

    def test_a_link_a_submodule_or_no_file_refuses_before_any_container(self):
        for listing in (b'120000 blob ' + b'3' * 40 + b'\tcpt-studio/studio/reference/data/link.json\0',
                        b'160000 commit ' + b'4' * 40 + b'\tcpt-studio/studio/reference/data/module\0', b''):
            with self.subTest(listing=listing[:6]), self.assertRaises(install.InstallError):
                self.passages(listing)
            self.assertEqual(self.calls, [])

    def test_a_failed_import_names_its_file_and_what_was_imported_before_it(self):
        self.results[('manage', 'import_passages', '--data', '/app/studio/reference/data/cms-pfs-rvu26d-doc.json')] = \
            SimpleNamespace(returncode=1, stdout=b'', stderr=b'CommandError: a different file under the same release')
        with self.assertRaises(install.InstallError) as caught:
            self.passages()
        self.assertIn('import_passages cms-pfs-rvu26d-doc.json failed (exit 1)', str(caught.exception))
        self.assertEqual(list(caught.exception.details['imported']), ['cms-claims-manual-ch12.json'])

    def test_passage_files_reads_what_the_revision_commits(self):
        # The central reader, on a real repository (round 3, evidence:2: a reader mocked in every test).
        repo = self.tmp / 'repo'
        data = repo / 'cpt-studio' / 'studio' / 'reference' / 'data'
        data.mkdir(parents=True)

        def git(*args):
            return subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Synthetic', '-c',
                                   'user.email=synthetic@example.invalid', '-c', 'commit.gpgsign=false', *args],
                                  check=True, capture_output=True, text=True).stdout.strip()
        git('init', '-q')
        (data / 'b.json').write_text('{"b": 1}\n')
        (data / 'nested').mkdir()
        (data / 'nested' / 'a.json').write_text('{"a": 1}\n')
        (repo / 'cpt-studio' / 'studio' / 'reference' / 'other.json').write_text('{}\n')  # not under data/
        (data / 'untracked.json').write_text('{}\n')
        git('add', 'cpt-studio/studio/reference/data/b.json', 'cpt-studio/studio/reference/data/nested/a.json',
            'cpt-studio/studio/reference/other.json')
        git('commit', '-q', '--no-verify', '-m', 'synthetic data')
        commit = git('rev-parse', 'HEAD')
        with mock.patch.object(install, 'ROOT', repo):
            files = install.passage_files(commit)
            self.assertEqual(list(files), ['b.json', 'nested/a.json'])
            self.assertEqual(files['b.json'], git('rev-parse', f'{commit}:cpt-studio/studio/reference/data/b.json'))
            (data / 'link.json').symlink_to('b.json')
            git('add', 'cpt-studio/studio/reference/data/link.json')
            git('commit', '-q', '--no-verify', '-m', 'synthetic link')
            with self.assertRaisesRegex(install.InstallError, 'link.json is not a regular file'):
                install.passage_files(git('rev-parse', 'HEAD'))


# --- the migration-safety check ----------------------------------------------------------

MIGRATION = '''from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('studio', '0007_harness_participants_retrieval')]
    operations = [
{operations}
    ]
'''


def verdict(*operations):
    return install.migration_verdict(MIGRATION.format(operations='\n'.join(f'        {op},' for op in operations)))


class MigrationSafetyTests(TemporaryDirectoryTest):
    def test_the_committed_migrations_after_the_baseline_are_accepted_and_say_why(self):
        verdicts = install.migration_safety(APP_ROOT / 'studio' / 'migrations')
        self.assertIn('0006_services_completeness_second_review', verdicts)
        self.assertIn('0007_harness_participants_retrieval', verdicts)
        self.assertFalse([name for name in verdicts if int(name[:4]) <= install.ROLLING_BASELINE])
        for name, found in verdicts.items():
            self.assertTrue(found['safe'], (name, found))
        why = verdicts['0007_harness_participants_retrieval']['why']
        for column in ('assessment.participants', 'assessment.retrieval', 'providerrun.endpoint',
                       'providerrun.requested_model', 'providerrun.returned_model', 'providerrun.response_id'):
            self.assertIn(f"{column}: NOT NULL, given a database default by this migration's SQL", why)
        self.assertIn('PassageSource: a new table no older revision reads', why)
        self.assertIn('ReferencePassage: a new table no older revision reads', why)
        # harness@2: three new tables and constraints on two of them; no column of an existing table (so no AddField)
        self.assertEqual(verdicts['0008_harness2_exchanges_tools_confirmations'], {'safe': True, 'why': [
            'FindingConfirmation: a new table no older revision reads',
            'ProviderExchange: a new table no older revision reads',
            'ToolCall: a new table no older revision reads',
            'providerexchange: a constraint on a table this migration creates',
            'toolcall: a constraint on a table this migration creates']})

    def test_safe_shapes(self):
        cases = [
            "migrations.AddField(model_name='job', name='note', field=models.TextField(null=True))",
            "migrations.AddField(model_name='job', name='flag', field=models.BooleanField(db_default=False))",
            "migrations.AddField(model_name='job', name='other', field=models.ForeignKey(null=True, "
            "on_delete=models.PROTECT, to='studio.job'))",
            "migrations.AddIndex(model_name='job', index=models.Index(fields=['kind'], name='job_kind_idx'))",
            "migrations.CreateModel(name='Thing', fields=[('id', models.BigAutoField(primary_key=True))])",
            "migrations.AddConstraint(model_name='thing', constraint=models.UniqueConstraint(fields=['id'], "
            "name='u'))",
            "migrations.AddField(model_name='job', name='tier', field=models.CharField(default='x', max_length=4))",
            "migrations.RunSQL(sql=[\"ALTER TABLE studio_job ALTER COLUMN tier SET DEFAULT 'x'\"], reverse_sql=[])",
        ]
        found = verdict(*cases)
        self.assertTrue(found['safe'], found)
        self.assertEqual(len(found['why']), len(cases))

    def test_unsafe_operations_are_refused(self):
        cases = {
            'NOT NULL, no default': ["migrations.AddField(model_name='job', name='tier', "
                                     "field=models.CharField(default='x', max_length=4))"],
            'a default for another column': [
                "migrations.AddField(model_name='job', name='tier', field=models.CharField(default='x', max_length=4))",
                "migrations.RunSQL(sql=[\"ALTER TABLE studio_job ALTER COLUMN tiers SET DEFAULT 'x'\"])"],
            'a default on another table': [
                "migrations.AddField(model_name='job', name='tier', field=models.CharField(default='x', max_length=4))",
                "migrations.RunSQL(sql=[\"ALTER TABLE studio_encounter ALTER COLUMN tier SET DEFAULT 'x'\"])"],
            'removed column': ["migrations.RemoveField(model_name='job', name='attempts')"],
            'altered column': ["migrations.AlterField(model_name='job', name='kind', "
                               "field=models.CharField(max_length=20))"],
            'renamed column': ["migrations.RenameField(model_name='job', old_name='kind', new_name='stage')"],
            'removed table': ["migrations.DeleteModel(name='LoginAttempt')"],
            'python': ['migrations.RunPython(code=migrations.RunPython.noop)'],
            'other SQL': ["migrations.RunSQL(sql=['UPDATE studio_job SET kind = 1'])"],
            'SQL with a default and more': [
                "migrations.RunSQL(sql=[\"ALTER TABLE studio_job ALTER COLUMN kind SET DEFAULT 'x'\", "
                "'DROP TABLE studio_job'])"],
            'constraint on an existing table': [
                "migrations.AddConstraint(model_name='job', constraint=models.UniqueConstraint(fields=['kind'], "
                "name='u'))"],
            'many to many': ["migrations.AddField(model_name='job', name='tags', field=models.ManyToManyField("
                             "to='studio.job'))"],
            'positional arguments': ["migrations.AddField('job', 'note', models.TextField(null=True))"],
            'a non-null foreign key': ["migrations.AddField(model_name='job', name='other', field=models.ForeignKey("
                                       "on_delete=models.PROTECT, to='studio.job'))"],
        }
        for label, operations in cases.items():
            with self.subTest(label):
                found = verdict(*operations)
                self.assertFalse(found['safe'], found)
        self.assertFalse(install.migration_verdict('not python (')['safe'])
        self.assertFalse(install.migration_verdict('class Migration:\n    pass\n')['safe'])

    def test_a_file_that_is_not_a_migration_is_refused_and_the_baseline_is_not_read(self):
        directory = self.tmp / 'migrations'
        directory.mkdir()
        (directory / '__init__.py').write_text('')
        (directory / '0003_backfill.py').write_text(MIGRATION.format(
            operations='        migrations.RunPython(code=migrations.RunPython.noop),'))
        (directory / '0008_ok.py').write_text(MIGRATION.format(
            operations="        migrations.AddIndex(model_name='job', index=models.Index(fields=['kind'], name='i')),"))
        self.assertEqual(list(install.migration_safety(directory)), ['0008_ok'])  # 0003 is at or before the baseline
        (directory / 'notes.txt').write_text('synthetic')
        self.assertEqual(install.migration_safety(directory)['notes.txt']['safe'], False)

    def image_phase(self, operations):
        """The REAL phase_image on an archive whose migrations include ``operations``; docker is recorded."""
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode='w') as tar:
            for directory in ('cpt-studio', 'cpt-studio/studio', 'cpt-studio/studio/migrations', 'cpt-studio/deploy'):
                info = tarfile.TarInfo(directory)
                info.type = tarfile.DIRTYPE
                tar.addfile(info)
            files = {'cpt-studio/studio/migrations/__init__.py': b'',
                     'cpt-studio/studio/migrations/0008_synthetic.py': MIGRATION.format(operations='\n'.join(
                         f'        {op},' for op in operations)).encode(),
                     'cpt-studio/deploy/.dockerignore': b'', 'cpt-studio/deploy/Dockerfile': b'FROM synthetic\n'}
            for name, data in files.items():
                info = tarfile.TarInfo(name)
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        docker_calls = []

        def fake_docker(*args, **kwargs):
            docker_calls.append(args)
            return SimpleNamespace(returncode=1, stdout=b'', stderr=b'synthetic: no daemon here')
        ctx = install.Context(SimpleNamespace(phase='image', revision=REVISION), self.tmp)
        with mock.patch.object(install, 'run', return_value=SimpleNamespace(returncode=0, stdout=buffer.getvalue())), \
                mock.patch.object(install, 'docker', fake_docker), self.assertRaises(install.InstallError) as caught:
            install.phase_image(ctx)
        return caught.exception, docker_calls

    def test_the_image_phase_refuses_an_unsafe_migration_before_building(self):
        error, calls = self.image_phase(["migrations.RemoveField(model_name='job', name='attempts')"])
        self.assertIn('not additive for a pair that does not know them, so nothing was built', str(error))
        self.assertIn('0008_synthetic', str(error))
        self.assertEqual(calls, [])  # docker build never ran
        self.assertFalse(list(self.tmp.glob('build-*')))  # the build context was removed

    def test_controls_a_safe_migration_reaches_the_build(self):
        error, calls = self.image_phase(["migrations.AddIndex(model_name='job', index=models.Index(fields=['kind'], "
                                         "name='i'))"])
        self.assertIn('docker build failed', str(error))
        self.assertEqual([call[0] for call in calls], ['build'])


# --- rollback: participant stages and codes ------------------------------------------------

class RollbackParticipantTests(TemporaryDirectoryTest):
    def pair(self, revision=REVISION):
        return {role: {'Id': f'{role}-id', 'Image': IMAGE, 'Created': '2026-11-01T12:00:00.000000Z',
                       'State': {'Running': True},
                       'Config': {'Labels': {install.LABEL: '1', install.ROLE_LABEL: role,
                                             install.REVISION_LABEL: revision}}}
                for role in ('web', 'worker')}

    def test_no_older_worker_runs_a_participant_stage_so_every_undo_closes_them(self):
        self.assertNotIn('astra', install.COMMON_STAGE_KINDS)
        self.assertNotIn('fable', install.COMMON_STAGE_KINDS)
        self.assertEqual(install.stage_kinds_of(None, b''), list(install.COMMON_STAGE_KINDS))
        # 80df1831d168's worker, asked in its own image, runs these: the participants' kinds are not among them
        installed = ['analyze', 'assess', 'extract', 'predict', 'review2']
        with mock.patch.object(install, 'app_script', return_value={'known': installed, 'stuck': 0, 'kinds': []}):
            self.assertEqual(install.stage_kinds_of(IMAGE, b''), installed)
        # the close fails, as for a second review, every stage of a kind the next worker does not run
        self.assertIn('Job.objects.exclude(kind__in=kept)', install.CLOSE_STAGES)

    def test_rollback_app_closes_with_the_next_workers_kinds_and_a_message(self):
        live, closed = self.pair(), {}
        calls = []

        def fake_docker(*args, **kwargs):
            calls.append(args)
            if args[0] == 'rm':
                live.pop('web' if 'web' in args[2] else 'worker', None)
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')

        def keep(container, role, revision=None):  # A13: the ids-only copy, made before its removal
            calls.append(('keep-log', container['Id']))
            assert role in live, f'the {role} log was kept after its removal'
            return {'kept': 0, 'dropped': 0}

        def close(image_id, env_bytes, since, revision, reason, kinds):
            closed.update(kinds=kinds, reason=reason)
            return {'closed': 2, 'kinds': ['astra', 'fable'], 'hazards': {}, 'relabel': []}
        names = {install.SERVICES[role]: role for role in ('web', 'worker')}
        ended = []
        def counted(image_id, env_bytes, body, params, **kwargs):  # the declared note, read in this image
            if body == install.END_EVERY_SESSION:  # refutation round 2, sessions-2: no pair is parked, so the next
                ended.append((image_id, dict(params)))  # is not known, and every session is ended first
                return {'ended': 2, 'event': '0f8fad5b-d9cb-469f-a165-70867728950e'}
            self.assertEqual((image_id, body), (IMAGE, install.CODING_MADE))
            return {'coding': {'encounters': [], 'created': [], 'rounds': 0, 'answers': 0,
                               'decisions': {'approve': 0, 'reject': 0, 'revoke': 0}, 'approved': 0,
                               'exports': {'draft': 0, 'approved': 0}}}
        with mock.patch.object(install, 'inspect', side_effect=lambda kind, name: live.get(names.get(name))), \
                mock.patch.object(install, 'docker', fake_docker), \
                mock.patch.object(install, 'read_protected_env', return_value=b''), \
                mock.patch.object(install, 'require_db'), \
                mock.patch.object(install, 'undo_hazards', return_value={}), \
                mock.patch.object(install, 'close_undone_stages', close), \
                mock.patch.object(install, 'app_script', counted), \
                mock.patch.object(install, 'keep_container_log', keep), \
                mock.patch.object(install, 'put_back_states', return_value={'encounters': 0, 'changed': {}}):
            details = install.phase_rollback_app(install.Context(SimpleNamespace(phase='rollback-app',
                                                                                 revision=REVISION), self.tmp))
        # refutation, installer lens A-2: rollback-app removes the pair that served the site - each log kept first
        removals = [call for call in calls if call[0] in ('keep-log', 'rm')]
        self.assertEqual([call[0] for call in removals], ['keep-log', 'rm', 'keep-log', 'rm'])
        self.assertEqual([(image, params['from_revision'], params['to_revision']) for image, params in ended],
                         [(IMAGE, REVISION, None)])
        self.assertEqual(details['sessions_ended']['ended'], 2)
        self.assertEqual(details['not_carried_back']['note'],
                         'this revision coded no encounter: there is nothing of its own to carry back, and the earlier '
                         f'revision shows its own records only; {install.FOUR_TABLES_KEPT}')
        self.assertEqual(closed['kinds'], list(install.COMMON_STAGE_KINDS))
        self.assertEqual(closed['reason'], 'its web and worker were removed (rollback-app)')
        self.assertEqual(details['stages_closed']['kinds'], ['astra', 'fable'])
        note = ('Closed by the installer: its web and worker were removed (rollback-app) (revision aaaaaaaaaaaa), so '
                'this stage will not run.')
        with mock.patch.object(install, 'app_script', side_effect=lambda image, env, body, params, **kw: params):
            self.assertTrue(install.close_undone_stages(IMAGE, b'', install.dt.datetime(2026, 11, 1), REVISION,
                                                        closed['reason'], ['extract'])['note'].startswith(note))

    def test_a_participant_code_is_shown_wrongly_whatever_state_is_handed(self):
        self.assertIn('participant', install.SHOWN_HAZARDS)
        shown, acting = install.hazards_by_kind({'e1': ['participant'], 'e2': ['outcome', 'participant'],
                                                 'e3': ['unknown']})
        self.assertEqual(shown, {'e1': ['participant'], 'e2': ['participant']})
        self.assertEqual(acting, {'e2': ['outcome'], 'e3': ['unknown']})
        # the earlier pipeline's reason: this revision writes no proposal, so its own hazard read never names one
        self.assertNotIn('participant', install.UNDO_HAZARDS)
        compile(install.UNDO_HAZARDS_READ, 'undo-hazards', 'exec')

    def test_rollback_app_refuses_before_stopping_anything_while_a_participant_code_is_held(self):
        live, calls = self.pair(), []
        names = {install.SERVICES[role]: role for role in ('web', 'worker')}
        with mock.patch.object(install, 'inspect', side_effect=lambda kind, name: live.get(names.get(name))), \
                mock.patch.object(install, 'docker', side_effect=lambda *args, **kw: calls.append(args)), \
                mock.patch.object(install, 'read_protected_env', return_value=b''), \
                mock.patch.object(install, 'require_db'), \
                mock.patch.object(install, 'undo_hazards', return_value={'e1': ['participant']}), \
                mock.patch.object(install, 'close_undone_stages') as close, \
                self.assertRaises(install.InstallError) as caught:
            install.phase_rollback_app(install.Context(SimpleNamespace(phase='rollback-app', revision=REVISION),
                                                       self.tmp))
        self.assertIn('1 encounter(s): participant 1', str(caught.exception))
        self.assertIn('nothing was stopped or removed', str(caught.exception))
        self.assertEqual(calls, [])  # no docker stop
        close.assert_not_called()

    def test_a_failed_replacement_is_never_restored_over_a_participant_code(self):
        old = self.pair(OTHER)
        live = {install.SERVICES[role]: {**container, 'Id': f'old-{role}', 'Image': 'sha256:' + 'd' * 64}
                for role, container in old.items()}
        calls = []

        def fake_docker(*args, **kwargs):
            calls.append(args)
            if args[0] == 'rename':
                live[args[2]] = live.pop(args[1])
            elif args[0] == 'run':
                name = args[args.index('--name') + 1]
                role = 'web' if name == install.SERVICES['web'] else 'worker'
                live[name] = {**old[role], 'Id': f'new-{role}', 'Image': IMAGE}
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')

        def wait(role, revision, image_id, **kwargs):
            waited.append(role)
            if role == 'worker':
                raise install.InstallError('cpt-studio-worker did not become ready')
            return {'id': 'new-web'}
        waited = []
        ctx = install.Context(SimpleNamespace(phase='app', revision=REVISION), self.tmp)
        with mock.patch.object(install, 'inspect', side_effect=lambda kind, name: live.get(name)), \
                mock.patch.object(install, 'docker', fake_docker), mock.patch.object(install, 'wait_service', wait), \
                mock.patch.object(install, 'stage_kinds_of', return_value=list(install.COMMON_STAGE_KINDS)), \
                mock.patch.object(install, 'close_undone_stages',
                                  return_value={'closed': 1, 'hazards': {'e1': ['participant']}, 'relabel': []}), \
                mock.patch.object(install, 'put_back_states',
                                  return_value={'encounters': 0, 'changed': {}}) as put_back, \
                self.assertRaises(install.InstallError) as caught:
            install.replace_services(ctx, IMAGE, b'', 'disabled', RULING, {'astra': 'live', 'fable': 'live'})
        message = str(caught.exception)
        self.assertIn('1 encounter(s): participant 1', message)
        self.assertIn('a code only a harness participant proposed', message)
        self.assertIn('the new pair was left stopped and the previous pair parked', message)
        put_back.assert_not_called()
        self.assertFalse([call for call in calls if call[0] == 'rename' and call[1].endswith('-previous')])
        self.assertIn(install.SERVICES['web'] + '-previous', live)
        self.assertEqual(waited, ['web', 'worker'])  # it failed where it was meant to, at the worker


if __name__ == '__main__':
    unittest.main()
