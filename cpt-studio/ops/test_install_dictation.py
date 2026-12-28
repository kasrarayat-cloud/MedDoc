"""Dictation Studio's installer pieces, F1 (lane F; DS-3, DS-4; the build plan's D-DB-8; revision 5's V1-D-3, V1-D-22).

- The image gate (DS-3, D-DB-8): phase_image judged studio/migrations alone; it now judges every app folder of the
  archive that holds a migrations folder - studio's from ROLLING_BASELINE exactly as before, its verdicts still the
  receipt's 'migrations' byte for byte; Dictation's whole chain from baseline 0, under 'dictation_migrations'. A
  dictation migration holding RunPython refuses the build (mutation F-1: a gate reading studio alone fails here); a
  CreateModel-only chain passes; an archive with no dictation folder passes with the receipt unchanged; an app folder
  with migrations the installer has no baseline for refuses.
- The three install constants (DS-4, V1-D-3, V1-D-22): DICTATION 'on' (release 4.2, D682; Dict-1 installed 'off'),
  DICTATION_PRINT_TIME_ZONE 'America/Los_Angeles', DICTATION_VENDOR_DELETE 'hold', written by runtime_env into every
  container it gives the coder's
  effort, each once, and recorded in the app phase's receipt as 'dictation'.
- The manage act (DS-4; SPEC 3.11, 6.5): --phase manage --command dictation-access through the REAL phase_manage with
  Docker stood in for (test_install_r1.ManageWorld), on and off, its command line, its reason as a RAM-only file, and
  every argument it does not list refused before anything runs.

No Docker, sudo, nginx or network: test_install's host guard, and the calls that would start a container are recorders.
Run from cpt-studio/:  python3 -B -m unittest ops.test_install_dictation
"""
import ast
import hashlib
import io
import json
import os
import sys
import tarfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
import test_install  # noqa: E402
from test_install import TemporaryDirectoryTest, guard_host, release_host  # noqa: E402
from test_install_harness import AppWorld, app_args  # noqa: E402
from test_install_r1 import ManageWorld, refused  # noqa: E402
from test_install_release3 import entries, settings_env_names  # noqa: E402

APP_ROOT = Path(__file__).resolve().parents[1]
REVISION = 'a' * 40
OTHER = 'b' * 40
IMAGE = 'sha256:' + 'c' * 64
RULING = 'docs/foundation/rulings/2026-10-23-cpt-studio-gi.md'
WORKSPACE = '7a1c2e9b-4d3f-4b8a-9c6d-0e1f2a3b4c5d'
DECLARED = {'CPT_STUDIO_DICTATION': 'on', 'CPT_STUDIO_DICTATION_PRINT_TIME_ZONE': 'America/Los_Angeles',
            'CPT_STUDIO_DICTATION_VENDOR_DELETE': 'hold'}
CONVERTED = {'head': '%PDF-', 'bytes': 8123, 'sha256': 'e' * 64}
# lane B's B2, A1 (the lead's D777; BUILD-PLAN 4.6): 0007, Dictation.choose_mode with a database default
CHAIN = ['0001_access', '0002_dictation', '0003_dictation_author', '0004_print_name', '0005_signature', '0006_link',
         '0007_choose_mode', '0008_recording_key', '0009_signature_passkey', '0010_dictation_adds_to',
         '0011_practice_details', '0012_visit', '0013_dictation_time_zone']
RUN_PYTHON = b'''from django.db import migrations


def forwards(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [('studio', '0028_r3_run_lookups')]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
'''
CREATE_ONLY = b'''from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [('studio', '0028_r3_run_lookups')]
    operations = [
        migrations.CreateModel(name='SyntheticThing', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('size', models.PositiveIntegerField()),
        ]),
    ]
'''


def setUpModule():
    guard_host()


def tearDownModule():
    release_host()


def committed(app) -> dict:
    """{archive path: bytes} of an app's committed migrations, as git archive carries them."""
    return {f'cpt-studio/{app}/migrations/{path.name}': path.read_bytes()
            for path in sorted((APP_ROOT / app / 'migrations').glob('*.py'))}


def archive(files: dict) -> bytes:
    """A git archive of a revision holding ``files`` (archive path: bytes) and the deploy folder the image phase reads."""
    files = {**files, 'cpt-studio/deploy/.dockerignore': b'', 'cpt-studio/deploy/Dockerfile': b'FROM synthetic\n'}
    folders = sorted({'/'.join(name.split('/')[:depth]) for name in files for depth in range(1, name.count('/') + 1)})
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w') as tar:
        for folder in folders:
            info = tarfile.TarInfo(folder)
            info.type, info.mode = tarfile.DIRTYPE, 0o755
            tar.addfile(info)
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(data), 0o644
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


class ImageGateTests(TemporaryDirectoryTest):
    """The REAL phase_image through main(), Docker stood in for (ops/test_install_harness2.MigrationReceiptTests' way):
    the build runs only when every judged migration is additive."""

    def image_phase(self, files):
        image = {'Id': IMAGE, 'Size': 1,
                 'Config': {'User': f'{install.APP_UID}:{install.APP_UID}', 'Env': [f'CPT_STUDIO_RELEASE_SHA={REVISION}'],
                            'Labels': {install.LABEL: '1', install.ROLE_LABEL: 'app-image',
                                       install.REVISION_LABEL: REVISION}}}
        built = []

        def docker(*args, **kwargs):
            built.append(args[0] if args[0] == 'build' else args[-1])
            if 'soffice' in args and '--version' in args:
                return SimpleNamespace(returncode=0, stdout=b'LibreOffice 7.4.7.2 40(Build:2)\n', stderr=b'')
            if install.ANTHROPIC_SDK_SCRIPT in args:
                return SimpleNamespace(returncode=0, stdout=install.ANTHROPIC_SDK_VERSION.encode() + b'\n', stderr=b'')
            if args[-3:-1] == ('shell', '-c') and install.CONVERSION_GATE in args[-1]:
                return SimpleNamespace(returncode=0, stdout=(install.CONVERSION_ANSWER + json.dumps(CONVERTED)
                                                             + '\n').encode(), stderr=b'')
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
        receipts = self.tmp / f'receipts-{len(list(self.tmp.iterdir()))}'
        stdout = io.StringIO()
        with mock.patch.multiple(install, run=mock.Mock(return_value=SimpleNamespace(returncode=0,
                                                                                   stdout=archive(files))),
                                 docker=docker, inspect=mock.Mock(return_value=image),
                                 check_door=mock.Mock(return_value={'declaration_commit': OTHER}),
                                 check_tree=mock.Mock(return_value={'mode': 'exact'})), mock.patch('sys.stdout', stdout):
            code = install.main(['--phase', 'image', '--revision', REVISION, '--receipts', str(receipts)])
        record = json.loads(Path(json.loads(stdout.getvalue())['receipt']).read_text())
        return code, record, built

    def test_the_committed_chain_is_judged_whole_and_studios_receipt_is_unchanged(self):
        code, record, built = self.image_phase({**committed('studio'), **committed('dictation')})
        self.assertEqual(code, 0, record)
        self.assertEqual(built[0], 'build')
        alone_code, alone, _ = self.image_phase(committed('studio'))
        self.assertEqual(alone_code, 0)
        self.assertEqual(record['details']['migrations'], alone['details']['migrations'])  # studio's key, byte for byte
        self.assertEqual(record['details']['migrations']['baseline'], '0005')
        judged = record['details']['dictation_migrations']
        self.assertEqual(judged['baseline'], '0000')
        self.assertEqual(sorted(judged['after_baseline']), CHAIN)  # baseline 0: every migration of the chain
        self.assertTrue(all(verdict['safe'] for verdict in judged['after_baseline'].values()))
        self.assertEqual(judged['after_baseline']['0001_access'],
                         {'safe': True, 'why': ['DictationAccess: a new table no older revision reads']})
        # 0003 adds the second key to an existing table (studio_user) of each model that names one, nullable
        self.assertTrue(judged['after_baseline']['0003_dictation_author']['safe'])
        self.assertIn('dictation.author: nullable', judged['after_baseline']['0003_dictation_author']['why'])
        # 0007 (Auto mode, D777) adds a NOT NULL column to an existing table, safe only by its database default: an
        # older pair's insert names no mode and the database answers 'doctor'
        self.assertEqual(judged['after_baseline']['0007_choose_mode'],
                         {'safe': True, 'why': ['dictation.choose_mode: NOT NULL with a database default (db_default)']})
        self.assertEqual(judged['after_baseline']['0008_recording_key'],
                         {'safe': True, 'why': ['RecordingKey: a new table no older revision reads']})
        # an older pair's signature names no passkey
        self.assertEqual(judged['after_baseline']['0009_signature_passkey'],
                         {'safe': True, 'why': ['notesignature.passkey: nullable']})
        # an older pair's dictation names no document it adds to
        self.assertEqual(judged['after_baseline']['0010_dictation_adds_to'],
                         {'safe': True, 'why': ['dictation.adds_to: nullable']})
        # nor what prints under the practice's name: the pair before prints the name alone
        self.assertEqual(judged['after_baseline']['0011_practice_details'],
                         {'safe': True, 'why': ['PracticeDetails: a new table no older revision reads',
                                                'notesignature.practice_details: nullable']})
        # nor that a visit can be recorded whole: every row the pair before inserts is a dictation, with no gap
        self.assertEqual(judged['after_baseline']['0012_visit'], {'safe': True, 'why': [
            'dictation.recorded_as: NOT NULL with a database default (db_default)', 'dictation.agreed_at: nullable',
            'dictation.agreed_words: NOT NULL with a database default (db_default)',
            'audiosegment.gap: NOT NULL with a database default (db_default)']})
        # nor the zone it was started in: the pair before prints every time in the site's, which '' says
        self.assertEqual(judged['after_baseline']['0013_dictation_time_zone'], {'safe': True, 'why': [
            'dictation.time_zone: NOT NULL with a database default (db_default)']})

    def test_an_archive_with_no_dictation_folder_passes_with_the_receipt_unchanged(self):
        code, record, built = self.image_phase(committed('studio'))
        self.assertEqual((code, built[0]), (0, 'build'))
        self.assertNotIn('dictation_migrations', record['details'])
        self.assertEqual(sorted(key for key in record['details'] if key.endswith('migrations')), ['migrations'])

    def test_a_dictation_migration_holding_run_python_refuses_the_build(self):
        files = {**committed('studio'), 'cpt-studio/dictation/migrations/__init__.py': b'',
                 'cpt-studio/dictation/migrations/0001_initial.py': RUN_PYTHON}
        code, record, built = self.image_phase(files)
        self.assertEqual(code, 1)
        self.assertNotIn('build', built)  # refused before anything was built
        self.assertIn('migration(s) of another app are not additive', record['error'])
        self.assertIn('dictation/0001_initial', record['error'])
        self.assertFalse(record['details']['dictation_migrations']['0001_initial']['safe'])

    def test_a_create_model_only_chain_passes(self):
        files = {**committed('studio'), 'cpt-studio/dictation/migrations/__init__.py': b'',
                 'cpt-studio/dictation/migrations/0001_initial.py': CREATE_ONLY}
        code, record, built = self.image_phase(files)
        self.assertEqual((code, built[0]), (0, 'build'))
        self.assertEqual(record['details']['dictation_migrations'],
                         {'baseline': '0000', 'after_baseline': {'0001_initial': {
                             'safe': True, 'why': ['SyntheticThing: a new table no older revision reads']}}})

    def test_a_file_in_the_dictation_folder_that_is_not_a_migration_refuses(self):
        files = {**committed('studio'), **committed('dictation'),
                 'cpt-studio/dictation/migrations/helpers.py': b'x = 1\n'}
        code, record, built = self.image_phase(files)
        self.assertEqual(code, 1)
        self.assertNotIn('build', built)
        self.assertIn('dictation/helpers.py', record['error'])

    def test_an_app_with_migrations_the_installer_has_no_baseline_for_refuses(self):
        files = {**committed('studio'), 'cpt-studio/synthetic_app/migrations/__init__.py': b'',
                 'cpt-studio/synthetic_app/migrations/0001_initial.py': CREATE_ONLY}
        code, record, built = self.image_phase(files)
        self.assertEqual(code, 1)
        self.assertNotIn('build', built)
        self.assertIn('synthetic_app/migrations', record['error'])

    def test_studios_own_refusal_is_as_it_was(self):
        # the control for the widening: a studio migration after 0005 that is not additive still refuses with studio's
        # own sentence and details, before the other apps are read
        bad = {**committed('studio'), 'cpt-studio/studio/migrations/0099_synthetic.py': RUN_PYTHON}
        code, record, built = self.image_phase({**bad, **committed('dictation')})
        self.assertEqual(code, 1)
        self.assertNotIn('build', built)
        self.assertIn('migration(s) after 0005 are not additive', record['error'])
        self.assertIn('0099_synthetic', record['details']['migrations'])
        self.assertNotIn('dictation_migrations', record['details'])

    def test_app_migration_safety_reads_every_app_folder_but_studio(self):
        context = self.tmp / 'cpt-studio'
        for app, name, data in (('studio', '0006_x.py', CREATE_ONLY), ('dictation', '0001_initial.py', CREATE_ONLY)):
            (context / app / 'migrations').mkdir(parents=True)
            (context / app / 'migrations' / name).write_bytes(data)
        (context / 'ops').mkdir()
        self.assertEqual(sorted(install.app_migration_safety(context)), ['dictation'])
        self.assertEqual(install.APP_MIGRATION_BASELINES, {'dictation': 0})


class DeclaredValuesTests(unittest.TestCase):
    def test_dictation_installs_on_in_the_owners_zone_and_holding_vendor_copies(self):
        # release 4.2 (D682): on - which opens nothing by itself (a practice dictates only once its own ruled act has
        # switched it on, and only while SYNTHETIC_ONLY holds or dictation.owed is empty: dictation.access.on_for)
        self.assertEqual((install.DICTATION, install.DICTATION_PRINT_TIME_ZONE, install.DICTATION_VENDOR_DELETE),
                         ('on', 'America/Los_Angeles', 'hold'))
        self.assertEqual(install.dictation_settings_env(), DECLARED)

    def test_the_names_are_the_variables_the_settings_read(self):
        read = settings_env_names()
        for key, value in install.DICTATION_SETTINGS_ENV.items():
            with self.subTest(setting=key):
                name = value[len('CPT_STUDIO_'):]
                self.assertTrue(value.startswith('CPT_STUDIO_'))
                self.assertEqual(read.count(name), 1)
        self.assertEqual(set(install.DICTATION_SETTINGS_ENV.values()), set(DECLARED))

    def test_the_install_constants_are_the_settings_defaults(self):
        # cptstudio/settings.py's _env('<name>', '<default>') for each: the installer writes the default, so an install
        # and a checkout agree (read with ast; nothing is imported) - but for the global switch, by design from release
        # 4.2 (D682): the install says 'on' while a checkout stays 'off', so nothing run without the installer's
        # environment (a test, a developer's run) has Dictation on unless it says so (every test that needs it on sets
        # it); both values are pinned here, so neither moves alone
        defaults = {}
        tree = ast.parse((APP_ROOT / 'cptstudio' / 'settings.py').read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == '_env'
                    and len(node.args) == 2 and all(isinstance(arg, ast.Constant) for arg in node.args)):
                defaults[node.args[0].value] = node.args[1].value
        for name, value in DECLARED.items():
            with self.subTest(variable=name):
                if name == 'CPT_STUDIO_DICTATION':
                    self.assertEqual((defaults['DICTATION'], value), ('off', 'on'))
                else:
                    self.assertEqual(defaults[name[len('CPT_STUDIO_'):]], value)


class EveryContainerTests(unittest.TestCase):
    def assert_carries_the_three(self, argv):
        given = entries(argv)
        names = [name for name, _ in given]
        for name, value in DECLARED.items():
            with self.subTest(variable=name):
                self.assertEqual(names.count(name), 1)
                self.assertEqual(dict(given)[name], value)
        self.assertIn(('CPT_STUDIO_CODING_EFFORT', 'high'), given)

    def test_every_kind_of_container_is_given_them(self):
        self.assert_carries_the_three(install.runtime_env('disabled', ''))
        self.assert_carries_the_three(install.runtime_env('disabled', RULING, coding='live'))
        for role in ('web', 'worker'):
            with self.subTest(role=role):
                self.assert_carries_the_three(install.service_args(role, IMAGE, REVISION, 'disabled', ''))
        self.assert_carries_the_three(install.service_args('web', IMAGE, REVISION, 'disabled', '',
                                                           name=install.INCOMING_WEB, port=9151))
        started = []

        def recorder(argv, **_kwargs):
            started.append(argv)
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
        with mock.patch.object(install, 'run', recorder), mock.patch.object(install, 'journal'):
            install.oneshot(IMAGE, ['manage', 'check'], b'ENV=1\n')
        self.assert_carries_the_three(started[0])
        calls = []
        with mock.patch.object(install, 'oneshot', lambda image_id, command, env, **kwargs: calls.append(kwargs) or
                               SimpleNamespace(returncode=0, stdout=b'Applying studio... OK\n', stderr=b'')):
            install.migrate_bounded(IMAGE, b'ENV=1\n')
        self.assert_carries_the_three(calls[0]['environment'])

    def test_a_reviewed_change_of_a_constant_is_what_every_container_is_given(self):
        with mock.patch.multiple(install, DICTATION='off', DICTATION_VENDOR_DELETE='delete'):
            given = dict(entries(install.runtime_env('disabled', '')))
        self.assertEqual((given['CPT_STUDIO_DICTATION'], given['CPT_STUDIO_DICTATION_VENDOR_DELETE']),
                         ('off', 'delete'))


class AppReceiptTests(TemporaryDirectoryTest):
    """The REAL phase_app in test_install_harness's AppWorld: its receipt records the three as 'dictation', beside the
    coder's figures and release 3's 'features', on a success and on a failure once the new pair runs."""

    def app(self, world, args):
        patches = world.patches()
        for patcher in patches:
            patcher.start()
        try:
            return install.phase_app(install.Context(args, self.tmp))
        finally:
            for patcher in reversed(patches):
                patcher.stop()

    def test_the_receipt_records_the_three(self):
        details = self.app(AppWorld(self.tmp), app_args(self.tmp, coding='disabled'))
        self.assertEqual(details.get('dictation'), DECLARED)
        self.assertIn('figures', details['coding'])

    def test_a_failure_once_the_new_pair_runs_records_them_too(self):
        world = AppWorld(self.tmp)
        answer = world.app_script

        def recompute_fails(image_id, env_bytes, body, params, **kwargs):
            if body == install.RECOMPUTE_STATES:
                raise install.InstallError('synthetic: the recompute did not finish')
            return answer(image_id, env_bytes, body, params, **kwargs)
        with mock.patch.object(world, 'app_script', recompute_fails), self.assertRaises(install.InstallError) as caught:
            self.app(world, app_args(self.tmp))
        self.assertEqual((caught.exception.details or {}).get('dictation'), DECLARED)

    def test_a_reviewed_change_is_what_the_receipt_records(self):
        with mock.patch.multiple(install, DICTATION='off'):
            details = self.app(AppWorld(self.tmp), app_args(self.tmp, coding='disabled'))
        self.assertEqual(details.get('dictation'), {**DECLARED, 'CPT_STUDIO_DICTATION': 'off'})


class DictationAccessActTests(TemporaryDirectoryTest):
    """--phase manage --command dictation-access through the REAL phase_manage (test_install_r1.ManageWorld)."""
    ACT = ('--command', 'dictation-access', '--workspace-id', WORKSPACE, '--reason-file', 'REASON', '--by',
           'Ada Lovelace')

    def test_on_and_off_each_run_the_command_once_with_its_reason_as_a_ram_only_file(self):
        reason = b'Ticket 9001: switch Dictation on for the synthetic test practice.\n'
        for value in ('on', 'off'):
            with self.subTest(access=value):
                world = ManageWorld(self.tmp)
                details = world.run(*self.ACT, '--access', value, reason=reason)
                self.assertEqual(world.acts(), [['manage', 'dictation_access', '--workspace-id', WORKSPACE, '--access',
                                                 value, '--reason-file', '/run/cpt-manage/reason', '--by',
                                                 'Ada Lovelace']])
                command, kwargs = world.oneshots[-1]
                self.assertEqual(kwargs['what'], 'manage dictation_access')
                self.assertNotIn('environment', kwargs)  # the one-shot's own default: runtime_env, the three included
                self.assertEqual(world.mounted['reason'][0], reason.decode())
                self.assertEqual(details['command'], 'dictation-access')
                self.assertEqual(details['reason'], {'sha256': hashlib.sha256(reason).hexdigest(),
                                                     'bytes': len(reason)})
                self.assertNotIn('Ticket 9001', json.dumps(details))

    def test_the_act_needs_its_four_arguments_and_takes_no_other(self):
        base = ('--phase', 'manage', '--command', 'dictation-access', '--workspace-id', WORKSPACE, '--reason-file',
                '/srv/reason.txt', '--by', 'Ada Lovelace')
        self.assertIn('needs --access', refused(*base))
        self.assertIn('invalid choice', refused(*base, '--access', 'maybe'))
        self.assertIn('invalid choice', refused(*base, '--access', 'ON'))
        self.assertIn('needs --workspace-id', refused('--phase', 'manage', '--command', 'dictation-access',
                                                       '--access', 'on', '--reason-file', '/r', '--by', 'Ada Lovelace'))
        self.assertIn('needs --reason-file', refused('--phase', 'manage', '--command', 'dictation-access',
                                                      '--workspace-id', WORKSPACE, '--access', 'on', '--by', 'A B'))
        self.assertIn('needs --by', refused('--phase', 'manage', '--command', 'dictation-access',
                                             '--workspace-id', WORKSPACE, '--access', 'on', '--reason-file', '/r'))
        self.assertIn('names a role', refused(*base[:-2], '--by', 'operator', '--access', 'on'))
        self.assertIn('UUID', refused(*base[:5], 'Gastroenterology', *base[6:], '--access', 'on'))
        self.assertIn('absolute', refused(*base[:7], 'reason.txt', *base[8:], '--access', 'on'))
        for extra in (('--username', 'owner'), ('--encounter-id', WORKSPACE), ('--approved-by', 'Grace Hopper'),
                      ('--execute',), ('--plan-id', WORKSPACE), ('--dispose-step', 'close')):
            with self.subTest(extra=extra):
                self.assertIn('not used by --command dictation-access', refused(*base, '--access', 'on', *extra))

    def test_access_belongs_to_dictation_access_alone(self):
        self.assertIn('--access is not used by --command revoke-operator', refused(
            '--phase', 'manage', '--command', 'revoke-operator', '--username', 'ops-agent', '--reason-file', '/r',
            '--by', 'Ada Lovelace', '--access', 'on'))
        self.assertIn('--access is not used by --phase app', refused('--phase', 'app', '--coding-mode', 'disabled',
                                                                     '--access', 'on'))

    def test_the_tables_name_it(self):
        self.assertEqual(install.MANAGE_COMMANDS['dictation-access'],
                         {'command': 'dictation_access', 'needs': ('workspace_id', 'access', 'reason_file', 'by')})
        self.assertIn('access', install.MANAGE_ARGUMENTS)
        self.assertEqual(install.PHASE_ARGUMENTS['access'], {'manage'})
        self.assertEqual(install.DICTATION_ACCESS_VALUES, ('on', 'off'))


class LegalHoldActTests(TemporaryDirectoryTest):
    """--phase manage --command legal-hold (studio/legal_hold.py), as dictation-access above; and no release that reads
    no hold serves while one stands."""
    ACT = ('--command', 'legal-hold', '--workspace-id', WORKSPACE, '--reason-file', 'REASON', '--by', 'Ada Lovelace')

    def test_a_hold_is_not_set_while_a_release_that_reads_none_serves(self):
        with mock.patch.object(test_install, 'PRE_LEGAL_HOLD_REVISIONS', {OTHER}):
            for serving in ({'web': OTHER, 'worker': OTHER}, {'web': REVISION, 'worker': OTHER}):
                world = ManageWorld(self.tmp, serving=serving)
                with self.assertRaisesRegex(install.InstallError, f'{OTHER[:12]} serves.*Nothing was recorded'):
                    world.run(*self.ACT, '--hold', 'on')
                self.assertEqual(world.acts(), [])
            world.run(*self.ACT, '--hold', 'off')
            self.assertEqual(len(world.acts()), 1)
            world = ManageWorld(self.tmp, serving={})  # no pair at all: a restore onto a fresh host
            world.run(*self.ACT, '--hold', 'on')
            self.assertEqual(len(world.acts()), 1)

    def test_a_restored_database_is_migrated_by_the_acts_that_come_before_a_pair(self):
        """From a backup older than this revision's migrations: `app` would migrate it and start a worker at once, which
        would delete what the hold not yet set again keeps."""
        class Restored(ManageWorld):
            def __init__(self, tmp, *, running=(), fails=0, ends=None, **more):
                super().__init__(tmp, **more)
                self.pending, self.running, self.fails, self.ends = True, running, fails, ends

            def oneshot(self, image_id, command, env, **kwargs):
                if command not in (['manage', 'migrate', '--check'], ['migrate']):
                    if self.ends:
                        raise self.ends
                    return super().oneshot(image_id, command, env, **kwargs)
                self.oneshots.append((command, kwargs))
                if command == ['migrate']:
                    self.pending = bool(self.fails)
                return SimpleNamespace(returncode=int(self.pending), stdout=b'', stderr=b'')

            def inspect(self, kind, name):
                found = super().inspect(kind, name)
                return found and {**found, 'State': {'Running': name in self.running}}
        replay = ('--command', 'dispose', '--dispose-step', 'replay-ledger', '--ledger-file', 'LEDGER', '--by',
                  'Ada Lovelace')
        acts = ((*self.ACT, '--hold', 'on'), (*self.ACT, '--hold', 'off'), replay,
                (*replay, '--execute', '--approved-by', 'Grace Hopper'))
        for act in acts:
            for serving in (None, {}):  # the pair stopped, or none at all
                with self.subTest(act=act, serving=serving):
                    world = Restored(self.tmp, serving=serving)
                    done = world.run(*act)
                    self.assertEqual(done['migrate']['attempts'], 1)
                    self.assertIn(": this revision's migrations were applied; " + (
                        'dry run, nothing else was changed' if act == replay else 'done'
                        if act[1] == 'legal-hold' else 'executed'), done['summary'])
                    self.assertEqual([command[0] for command in world.acts()], ['migrate', 'manage'])
            for ends in (install.InstallError('no answer', details={'its': 'own'}), KeyboardInterrupt()):
                with self.subTest(act=act, ends=ends), self.assertRaises(type(ends)) as caught:
                    Restored(self.tmp, serving={}, ends=ends).run(*act)
                self.assertEqual(caught.exception.details['migrate']['attempts'], 1)  # the receipt still says it
                self.assertEqual(caught.exception.details.get('its'), 'own' if ends.args else None)
            with self.subTest(act=act, ceiling=300), mock.patch.dict(os.environ, {'RULED_ACT_MAX_SECS': '300'}):
                world = Restored(self.tmp, serving={})
                with self.assertRaisesRegex(install.InstallError, 'nothing was run. Raise RULED_ACT_MAX_SECS'):
                    world.run(*act)
                self.assertEqual(world.acts(), [])
            for name in (install.SERVICES['web'], install.SERVICES['worker'], install.INCOMING_WEB):
                with self.subTest(act=act, runs=name):
                    world = Restored(self.tmp, running={name}, containers={install.INCOMING_WEB})
                    with self.assertRaisesRegex(install.InstallError, f'stop what runs first: {name} .*Nothing was run'):
                        world.run(*act)
                    self.assertEqual(world.acts(), [])
            world = Restored(self.tmp, fails=1)
            with self.subTest(act=act, migrates=False), self.assertRaisesRegex(install.InstallError, 'Migrations failed'):
                world.run(*act)
            self.assertEqual(world.acts(), [['migrate']])
        world = Restored(self.tmp)  # any other act waits for `app`, as ever
        with self.assertRaisesRegex(install.InstallError, 'run --phase app first. Nothing was run'):
            world.run('--command', 'dictation-access', *self.ACT[2:], '--access', 'on')
        self.assertEqual(world.acts(), [])

    def test_no_way_back_to_a_release_that_reads_none_while_one_stands(self):
        def way_back(target, answer):
            with mock.patch.object(install, 'app_script', return_value=answer) as script, \
                    mock.patch.object(install, 'legal_holds', test_install.REAL_LEGAL_HOLDS), \
                    mock.patch.object(test_install, 'PRE_LEGAL_HOLD_REVISIONS', {OTHER}):
                refusal, counts = install.disposal_refusal(IMAGE, b'', target)
            return refusal, counts, [call.args[2] for call in script.call_args_list]
        read = [install.LEGAL_HOLD_COUNT]
        refusal, counts, scripts = way_back(OTHER, {'held': 2})
        self.assertIn(f'2 practice(s) are under a legal hold, and revision {OTHER[:12]} does not read that', refusal)
        self.assertEqual((counts, scripts), (None, read))
        refusal, counts, scripts = way_back(None, {'held': 1})  # with nothing closed or destroyed
        self.assertIn('the revision that runs next is not known and may not read that', refusal)
        self.assertEqual((counts, scripts), ({'closed': 0, 'destroyed': 0}, read))
        self.assertEqual(way_back(OTHER, {'held': 0}), ('', None, read))
        self.assertEqual(way_back(REVISION, {'held': 2}), ('', None, []))  # it reads them: nothing is asked
        for answer in ({}, {'held': None}, {'held': True}, {'held': -1}, {'held': '1'}, [], None):
            with self.subTest(answer=answer), self.assertRaisesRegex(install.InstallError, 'could be judged by'):
                way_back(OTHER, answer)

    def test_which_release_reads_them_is_read_from_its_tree(self):
        def git(commit, file):
            def run(argv, **kwargs):
                self.assertEqual(argv[:5], ['git', '-C', str(install.ROOT), 'cat-file', '-e'])
                return SimpleNamespace(returncode=commit if argv[5].endswith('^{commit}') else file)
            return run
        real, paths = test_install.REAL_HAS_LEGAL_HOLD, install.LEGAL_HOLD_FILES
        for file, reads in ((0, True), (128, False)):
            with mock.patch.object(install, 'run', git(0, file)):
                self.assertIs(real(REVISION), reads)
        for commit, revision in ((128, REVISION), (0, 'abc')):
            with mock.patch.object(install, 'run', git(commit, 0)), \
                    self.assertRaisesRegex(install.InstallError, 'cannot read'):
                real(revision)
        self.assertEqual(paths, ('cpt-studio/studio/legal_hold.py',))
        self.assertTrue((APP_ROOT.parent / paths[0]).is_file())

    def test_on_and_off_each_run_the_command_once_with_its_reason_as_a_ram_only_file(self):
        reason = b'Letter of counsel, matter 9001: keep every record of the synthetic practice.\n'
        for value in ('on', 'off'):
            with self.subTest(hold=value):
                world = ManageWorld(self.tmp)
                details = world.run(*self.ACT, '--hold', value, reason=reason)
                self.assertEqual(world.acts(), [['manage', 'legal_hold', '--workspace-id', WORKSPACE, '--hold', value,
                                                 '--reason-file', '/run/cpt-manage/reason', '--by', 'Ada Lovelace']])
                self.assertEqual(details['reason'], {'sha256': hashlib.sha256(reason).hexdigest(),
                                                     'bytes': len(reason)})
                self.assertNotIn('9001', json.dumps(details))

    def test_the_act_needs_its_four_arguments_and_the_hold_is_its_own(self):
        base = ('--phase', 'manage', '--command', 'legal-hold', '--workspace-id', WORKSPACE, '--reason-file',
                '/srv/reason.txt', '--by', 'Ada Lovelace')
        self.assertIn('needs --hold', refused(*base))
        self.assertIn('invalid choice', refused(*base, '--hold', 'maybe'))
        self.assertIn('needs --workspace-id', refused(*base[:4], *base[6:], '--hold', 'on'))
        self.assertIn('needs --reason-file', refused(*base[:6], *base[8:], '--hold', 'on'))
        self.assertIn('needs --by', refused(*base[:8], '--hold', 'on'))
        self.assertIn('names a role', refused(*base[:-2], '--by', 'operator', '--hold', 'on'))
        self.assertIn('--access is not used by --command legal-hold', refused(*base, '--hold', 'on', '--access', 'on'))
        self.assertIn('--hold is not used by --command dictation-access', refused(
            *base[:3], 'dictation-access', *base[4:], '--access', 'on', '--hold', 'on'))
        self.assertIn('--hold is not used by --phase app', refused('--phase', 'app', '--coding-mode', 'disabled',
                                                                   '--hold', 'on'))


if __name__ == '__main__':
    unittest.main()
