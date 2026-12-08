"""DS-21 (lane W): the installer's speech and note pieces, and the manage acts dictation-hold and dictation-reconcile
(V1-D-10). Offline: no Docker, sudo, nginx or network; every helper and one-shot is a fake, under test_install's host
guard. A canary key here is a value the test makes itself and writes into its own temporary folder.

Mutation W-7 (`fake` allowed on an install; the key written into an exception message) is killed here.
Run from cpt-studio/:  python3 -B -m unittest ops.test_install_dictation_speech -v
"""
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import TemporaryDirectoryTest, guard_host, release_host, run_body  # noqa: E402
from test_install_harness import AppWorld, app_args  # noqa: E402
from test_install_r1 import ManageWorld, refused  # noqa: E402

REVISION = 'a' * 40
IMAGE = 'sha256:' + 'c' * 64
RULING = 'docs/foundation/rulings/2026-10-23-cpt-studio-gi.md'
SPEECH, CODER = install.SPEECH, install.CODER
SPEECH_MOUNT = f'type=bind,src={SPEECH["target"]},dst={SPEECH["mounted"]},readonly'
CODER_MOUNT = f'type=bind,src={CODER["target"]},dst={CODER["mounted"]},readonly'
FILES_MOUNT = f'type=volume,src={install.FILES_VOLUME},dst={install.STATE_DIR}'
INSTALLED = {'exists': True, 'kind': 'file', 'uid': install.APP_UID, 'gid': install.APP_UID, 'mode': '0o400'}
CANARY_KEY = 'sk_canary_installer_W_0123456789abcdef'
BASE = ['--revision', REVISION, '--receipts', '/tmp/cpt-receipts']


def setUpModule():
    guard_host()  # no test here reaches Docker, sudo, nginx or a live port (test_install)


def tearDownModule():
    release_host()


def parse(*extra):
    with mock.patch('sys.stderr', io.StringIO()):
        return install.parse_args([*BASE, *extra])


def flags(argv, flag):
    return [argv[i + 1] for i, part in enumerate(argv) if part == flag]


def env_of(argv):
    return dict(item.split('=', 1) for item in flags(argv, '-e'))


def dictation(speech='disabled', note='disabled'):
    return {'speech': speech, 'note': note, 'speech_ref': RULING if speech == 'live' else '',
            'note_ref': RULING if note == 'live' else ''}


class FiguresPatched(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(install, 'coding_figures', return_value={
            'CPT_STUDIO_DOCUMENT_CEILING_USD': '25', 'CPT_STUDIO_CONCURRENT_DOCUMENTS': '4'})
        patcher.start()
        self.addCleanup(patcher.stop)


class ArgumentTests(unittest.TestCase):
    """Each DS-21 refusal, before anything runs."""

    def test_the_modes_an_install_allows_and_never_fake_or_replay(self):
        self.assertEqual((install.SPEECH_MODES, install.NOTE_MODES), (('disabled', 'live'), ('disabled', 'live')))
        for flag, mode in (('--speech-mode', 'fake'), ('--speech-mode', 'replay'), ('--note-mode', 'replay'),
                           ('--note-mode', 'fake'), ('--speech-mode', 'LIVE')):
            with self.subTest(flag=flag, mode=mode):
                self.assertIn('invalid choice', refused('--phase', 'app', '--coding-mode', 'disabled', flag, mode))
        for flag, mode in (('speech_mode', 'fake'), ('note_mode', 'replay')):
            with self.subTest(attribute=flag), self.assertRaises(install.InstallError):
                install.dictation_modes(SimpleNamespace(**{flag: mode}))

    def test_live_needs_its_own_authority_and_an_authority_needs_live(self):
        # release 4 (RL-r1-0-4): an app line names --billing, asked after every other refusal, so the refusals below
        # are Dictation's own with or without it, and the line parsed whole names it; release 4.2 (D682): it names the
        # speech and note modes too, asked after --billing
        app = ('--phase', 'app', '--coding-mode', 'disabled', '--billing', 'off')
        self.assertIn('--speech-mode live needs --speech-authorization-ref', refused(*app, '--speech-mode', 'live'))
        self.assertIn('--note-mode live needs --note-authorization-ref', refused(*app, '--note-mode', 'live'))
        self.assertIn('--speech-mode live needs --speech-authorization-ref',
                      refused('--phase', 'app', '--coding-mode', 'live', '--authorization-ref', RULING,
                              '--speech-mode', 'live'))  # the coder's authority covers no new vendor
        self.assertIn('--speech-authorization-ref only applies to --speech-mode live',
                      refused(*app, '--speech-authorization-ref', RULING))
        self.assertIn('--note-authorization-ref only applies to --note-mode live',
                      refused(*app, '--note-mode', 'disabled', '--note-authorization-ref', RULING))
        for ref in ('../outside.md', '/etc/passwd', 'a/../../b.md'):
            with self.subTest(ref=ref):
                self.assertIn('must be a relative repository path',
                              refused(*app, '--speech-mode', 'live', '--speech-authorization-ref', ref))
        args = parse(*app, '--speech-mode', 'live', '--speech-authorization-ref', RULING, '--note-mode', 'live',
                     '--note-authorization-ref', RULING)
        self.assertEqual(install.dictation_modes(args), dictation('live', 'live'))
        self.assertEqual(install.dictation_modes(parse(*app, '--speech-mode', 'disabled', '--note-mode', 'disabled')), dictation())
        # release 4.2 (D682; the refutation of 9328c7a1d): with Dictation on, an app line that leaves either mode out is
        # refused - it would restart the pair with Dictation's sends off while switched-on practices admit doctors
        for line in ((), ('--speech-mode', 'disabled'), ('--note-mode', 'disabled'),
                     ('--speech-mode', 'live', '--speech-authorization-ref', RULING)):
            with self.subTest(line=line):
                self.assertIn('--phase app needs an explicit --speech-mode and --note-mode (each disabled or live)',
                              refused(*app, *line))
        # asked last: a line missing --billing too still names --billing first
        self.assertIn('--phase app needs an explicit --billing', refused('--phase', 'app', '--coding-mode', 'disabled'))
        self.assertEqual(install.dictation_modes(SimpleNamespace()), dictation())  # an args object naming neither

    def test_the_switch_backs_earlier_pair_gets_neither_mode(self):
        switch = ('--phase', 'switch-back', '--provider-mode', 'disabled')
        for extra in (('--speech-mode', 'disabled'), ('--note-mode', 'live'), ('--speech-authorization-ref', RULING)):
            with self.subTest(extra=extra):
                self.assertIn('is not used by --phase switch-back', refused(*switch, *extra))
        for phase in ('db', 'manage', 'secrets'):
            with self.subTest(phase=phase):
                self.assertIn(f'is not used by --phase {phase}', refused('--phase', phase, '--speech-mode', 'disabled'))


class EnvironmentAndBindTests(FiguresPatched):
    def test_both_disabled_name_nothing_and_bind_none(self):
        worker = install.service_args('worker', IMAGE, REVISION, 'disabled', '')
        self.assertEqual(flags(worker, '--mount'), [FILES_MOUNT])
        self.assertFalse([name for name in env_of(worker) if 'SPEECH' in name or 'NOTE' in name])
        given = install.service_args('worker', IMAGE, REVISION, 'disabled', '', dictation=dictation())
        self.assertEqual(flags(given, '--mount'), [FILES_MOUNT])
        self.assertEqual((env_of(given)[SPEECH['mode_env']], env_of(given)[install.NOTE['mode_env']]),
                         ('disabled', 'disabled'))
        self.assertNotIn(SPEECH['file_env'], env_of(given))

    def test_speech_live_binds_the_key_into_the_worker_alone_and_the_web_gets_the_path(self):
        modes = dictation(speech='live')
        worker = install.service_args('worker', IMAGE, REVISION, 'disabled', '', dictation=modes)
        web = install.service_args('web', IMAGE, REVISION, 'disabled', '', name=install.INCOMING_WEB, port=9151,
                                   dictation=modes)
        self.assertEqual(flags(worker, '--mount'), [FILES_MOUNT, SPEECH_MOUNT])
        self.assertEqual(flags(web, '--mount'), [FILES_MOUNT])  # no web gets a bind
        for argv in (worker, web):
            env = env_of(argv)
            self.assertEqual((env[SPEECH['mode_env']], env[SPEECH['file_env']], env[SPEECH['ref_env']]),
                             ('live', SPEECH['mounted'], RULING))
        self.assertEqual(flags(web, '-e'), flags(worker, '-e'))  # the web is named everything the worker is
        self.assertNotIn('openai', ' '.join(worker))

    def test_notes_live_with_coding_disabled_binds_the_anthropic_file_once(self):
        for coding, modes, expected in (
                (None, dictation(note='live'), [FILES_MOUNT, CODER_MOUNT]),
                ('live', dictation(note='live'), [FILES_MOUNT, CODER_MOUNT]),
                ('live', dictation(speech='live', note='live'), [FILES_MOUNT, CODER_MOUNT, SPEECH_MOUNT]),
                (None, dictation(speech='live', note='live'), [FILES_MOUNT, CODER_MOUNT, SPEECH_MOUNT])):
            with self.subTest(coding=coding, modes=modes):
                worker = install.service_args('worker', IMAGE, REVISION, 'disabled', RULING if coding else '',
                                              coding=coding, dictation=modes)
                self.assertEqual(flags(worker, '--mount'), expected)
                env = env_of(worker)
                self.assertEqual((env[install.NOTE['mode_env']], env[install.NOTE['ref_env']], env[CODER['file_env']]),
                                 ('live', RULING, CODER['mounted']))
                self.assertEqual(env[CODER['mode_env']], coding or 'disabled')

    def test_the_mounts_bind_each_file_once(self):
        self.assertEqual(install.worker_credential_mounts([], False, coder=True, note=True), [CODER_MOUNT])
        self.assertEqual(install.worker_credential_mounts([], True, coder=True, note=True, speech=True),
                         [install.interpreter_mount(), SPEECH_MOUNT])  # the interpreter's file is the coder's
        self.assertEqual(install.worker_credential_mounts([], False), [])

    def test_an_unknown_mode_is_refused_rather_than_started(self):
        for modes in ({'speech': 'fake'}, {'note': 'replay'}, {'speech': 'LIVE'}):
            with self.subTest(modes=modes), self.assertRaises(install.InstallError):
                install.runtime_env('disabled', '', dictation=modes)

    def test_the_loader_checks_one_shot_names_the_speech_file(self):
        env = dict(item.split('=', 1) for item in install.runtime_env('disabled', '', speech_file=True)[1::2])
        self.assertEqual((env[SPEECH['mode_env']], env[SPEECH['file_env']]), ('disabled', SPEECH['mounted']))
        self.assertNotIn(SPEECH['ref_env'], env)

    def test_service_problems_allow_the_speech_pair_in_the_worker_only(self):
        def container(role, writable=False, source=SPEECH['target'], destination=SPEECH['mounted']):
            return {'Image': IMAGE, 'Config': {'Labels': {install.LABEL: '1', install.ROLE_LABEL: role},
                                               'User': f'{install.APP_UID}:{install.APP_UID}'},
                    'HostConfig': {'ReadonlyRootfs': True, 'CapDrop': ['ALL'], 'SecurityOpt': ['no-new-privileges'],
                                   'Memory': 1, 'MemorySwap': 1, 'Ulimits': [{'Name': 'core', 'Soft': 0, 'Hard': 0}],
                                   'PortBindings': ({'8000/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '9150'}]}
                                                    if role == 'web' else {})},
                    'Mounts': [{'Type': 'bind', 'Source': source, 'Destination': destination, 'RW': writable}]}
        self.assertEqual(install.service_problems(container('worker'), 'worker', IMAGE), [])
        self.assertEqual(install.service_problems(container('worker', True), 'worker', IMAGE),
                         ['a bind mount other than a read-only credentials file'])
        self.assertEqual(install.service_problems(container('worker', destination='/run/elsewhere'), 'worker', IMAGE),
                         ['a bind mount other than a read-only credentials file'])
        self.assertEqual(install.service_problems(container('web'), 'web', IMAGE, port=9150),
                         ['the web holds a bind-mounted file (only the worker holds credentials)'])


class CredentialCheckTests(unittest.TestCase):
    def test_speech_live_needs_the_copy_and_disabled_reads_nothing(self):
        for state in ({'exists': False}, {**INSTALLED, 'mode': '0o440'}, {**INSTALLED, 'uid': 0},
                      {**INSTALLED, 'kind': 'link'}):
            with self.subTest(state=state), \
                    mock.patch.object(install, 'helper_stat', return_value={SPEECH['target']: state}), \
                    self.assertRaises(install.InstallError) as caught:
                install.check_credential_files('disabled', [], speech='live')
            self.assertIn(f'--speech-mode live: {SPEECH["target"]} is not the 10150:10150 0400 copy',
                          str(caught.exception))
        with mock.patch.object(install, 'helper_stat', return_value={SPEECH['target']: INSTALLED}) as stat:
            install.check_credential_files('disabled', [], speech='live')
        stat.assert_called_once_with([SPEECH['target']])
        with mock.patch.object(install, 'helper_stat') as stat:
            install.check_credential_files('disabled', [], speech='disabled', note='disabled')
        stat.assert_not_called()

    def test_notes_live_need_the_coders_copy_even_with_coding_disabled(self):
        with mock.patch.object(install, 'helper_stat', return_value={CODER['target']: {'exists': False}}), \
                self.assertRaises(install.InstallError) as caught:
            install.check_credential_files('disabled', [], coding='disabled', note='live')
        self.assertIn('--note-mode live', str(caught.exception))
        with mock.patch.object(install, 'helper_stat', return_value={CODER['target']: INSTALLED}) as stat:
            install.check_credential_files('disabled', [], coding='live', note='live')
        stat.assert_called_once_with([CODER['target']])  # one file, asked once

    def test_the_loader_checks_are_dictations_own_offline_and_errors_kept_only_when_clean(self):
        compile(install.SPEECH_CREDENTIALS_CHECK, 'speech-credentials-check', 'exec')
        self.assertIn('from dictation.speech.credentials import load\n', install.SPEECH_CREDENTIALS_CHECK)
        self.assertNotIn('openai', install.SPEECH_CREDENTIALS_CHECK)
        for stderr, clean in ((b'CredentialsError: The speech credentials file sets something other than '
                               b'ELEVENLABS_API_KEY.', True), (f'leaked {CANARY_KEY}'.encode(), False)):
            seen = []

            def oneshot(image_id, command, env, **kwargs):
                seen.append((command, kwargs))
                return SimpleNamespace(returncode=1, stdout=b'', stderr=stderr)
            with self.subTest(clean=clean), mock.patch.object(install, 'oneshot', oneshot), \
                    mock.patch.object(install, 'credential_free', return_value=clean) as scan, \
                    self.assertRaises(install.InstallError) as caught:
                install.check_credential_parsing(IMAGE, b'', 'disabled', [], speech='live')
            self.assertEqual(caught.exception.output, stderr if clean else b'')
            self.assertNotIn(CANARY_KEY, str(caught.exception))
            scan.assert_called_once_with([stderr], ['elevenlabs'])
            self.assertEqual(seen, [(['manage', 'shell', '-c', install.SPEECH_CREDENTIALS_CHECK],
                                     {'network': 'none', 'speech_file': True, 'timeout': 120})])
        notes = []

        def note_oneshot(image_id, command, env, **kwargs):
            notes.append((command[-1], kwargs))
            return SimpleNamespace(returncode=0, stdout=b'coding-credentials-parse-ok\n', stderr=b'')
        with mock.patch.object(install, 'oneshot', note_oneshot):
            install.check_credential_parsing(IMAGE, b'', 'disabled', [], coding='disabled', note='live')
            install.check_credential_parsing(IMAGE, b'', 'disabled', [], coding='live', note='live')
        self.assertEqual(notes, [(install.CODING_CREDENTIALS_CHECK, {'network': 'none', 'coding_file': True,
                                                                     'timeout': 120})] * 2)  # once each, never twice
        with mock.patch.object(install, 'oneshot') as oneshot:
            install.check_credential_parsing(IMAGE, b'', 'disabled', [], speech='disabled', note='disabled')
        oneshot.assert_not_called()

    def test_a_canary_key_in_a_file_the_test_writes_is_found_by_the_scan_and_never_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            scan_dir = Path(folder) / 'scan'
            scan_dir.mkdir()
            (scan_dir / SPEECH['name']).write_text(f'ELEVENLABS_API_KEY={CANARY_KEY}\n')

            def helper(body, params, *, mounts, sensitive=False, **kwargs):
                self.assertEqual(mounts, [f'type=bind,src={SPEECH["target"]},dst=/scan/elevenlabs,readonly'])
                return run_body(body, params, {"'/scan/'": repr(str(scan_dir) + '/')})
            echoed = f'Traceback ... CredentialsError: ELEVENLABS_API_KEY={CANARY_KEY}'.encode()

            def oneshot(image_id, command, env, **kwargs):
                return SimpleNamespace(returncode=1, stdout=b'', stderr=echoed)
            with mock.patch.object(install, 'run_helper', helper), mock.patch.object(install, 'oneshot', oneshot), \
                    self.assertRaises(install.InstallError) as caught:
                install.check_credential_parsing(IMAGE, b'', 'disabled', [], speech='live')
        self.assertEqual(caught.exception.output, b'')  # the echo held the key: nothing of it is kept
        self.assertNotIn(CANARY_KEY, str(caught.exception))
        self.assertNotIn(CANARY_KEY, json.dumps(getattr(caught.exception, 'details', None) or {}))

    def test_the_legacy_openai_file_is_never_the_speech_file(self):
        self.assertNotEqual(SPEECH['source'], install.PARTICIPANTS['astra']['source'])
        self.assertNotEqual(SPEECH['target'], install.PARTICIPANTS['astra']['target'])
        self.assertEqual(SPEECH['required'], ('ELEVENLABS_API_KEY',))
        self.assertNotIn('openai', json.dumps(SPEECH))
        self.assertEqual(install.credentials_target(SPEECH['name']), SPEECH['target'])


class DictationAppWorld(AppWorld):
    """test_install_harness's AppWorld, with the speech copy installed (its scan file holding a canary key the test
    writes), the speech loader check answered, and the dictation modes replace_services is named with recorded."""

    def __init__(self, tmp):
        super().__init__(tmp)
        self.stat[SPEECH['target']] = INSTALLED
        (self.scan_dir / SPEECH['name']).write_text(f'ELEVENLABS_API_KEY={CANARY_KEY}\n')
        self.dictation = None

    def respond(self, command, kwargs):
        if command[:2] == ['manage', 'shell'] and command[-1] == install.SPEECH_CREDENTIALS_CHECK:
            return self.answers.get(('parse', 'speech')) or SimpleNamespace(
                returncode=0, stdout=b'speech-credentials-parse-ok\n', stderr=b'')
        return super().respond(command, kwargs)

    def replace(self, ctx, image_id, env_bytes, mode, reference, participants=None, **named):
        self.dictation = named.pop('dictation', None)
        return super().replace(ctx, image_id, env_bytes, mode, reference, participants, **named)


class AppPhaseSpeechTests(TemporaryDirectoryTest):
    """The REAL phase_app in an AppWorld: the speech copy and its loader checked before anything changes, the pair
    started with Dictation's modes, the receipt naming them."""

    def setUp(self):
        super().setUp()
        self.world = DictationAppWorld(self.tmp)

    def app(self, *, speech='disabled', note='disabled', coding='disabled'):
        args = app_args(self.tmp, coding=coding)
        args.speech_mode, args.note_mode = speech, note
        args.speech_authorization_ref = RULING if speech == 'live' else None
        args.note_authorization_ref = RULING if note == 'live' else None
        patches = self.world.patches()
        for patcher in patches:
            patcher.start()
        try:
            return install.phase_app(install.Context(args, self.tmp))
        finally:
            for patcher in reversed(patches):
                patcher.stop()

    def changed(self):
        return [event for event in self.world.timeline if event[0] == 'replace'
                or (event[0] == 'oneshot' and event[1] == ('migrate',))]

    def test_speech_live_checks_and_loads_its_copy_first_and_starts_the_pair_with_it(self):
        receipt = self.app(speech='live')
        checks = [index for index, event in enumerate(self.world.timeline)
                  if event[0] == 'oneshot' and event[2][-1] == install.SPEECH_CREDENTIALS_CHECK]
        migrate = [index for index, event in enumerate(self.world.timeline)
                   if event[0] == 'oneshot' and event[1] == ('migrate',)]
        self.assertEqual(len(checks), 1)
        self.assertLess(checks[0], migrate[0])  # loaded before anything changed
        self.assertEqual(self.world.timeline[checks[0]][3], {'network': 'none', 'speech_file': True, 'timeout': 120})
        self.assertEqual(self.world.dictation, dictation(speech='live'))
        self.assertEqual(receipt['dictation_modes'], {'speech': 'live', 'note': 'disabled',
                                                      'speech_authorization_ref': RULING,
                                                      'note_authorization_ref': ''})

    def test_both_disabled_name_nothing_and_read_no_speech_file(self):
        receipt = self.app()
        self.assertIsNone(self.world.dictation)  # replace_services was not named with Dictation's modes
        self.assertFalse([event for event in self.world.timeline
                          if event[0] == 'oneshot' and event[2][-1] == install.SPEECH_CREDENTIALS_CHECK])
        self.assertEqual(receipt['dictation_modes'], {'speech': 'disabled', 'note': 'disabled',
                                                      'speech_authorization_ref': '', 'note_authorization_ref': ''})

    def test_speech_live_without_its_copy_refuses_before_anything_changes(self):
        self.world.stat[SPEECH['target']] = {'exists': False}
        with self.assertRaises(install.InstallError) as caught:
            self.app(speech='live')
        self.assertIn('--speech-mode live', str(caught.exception))
        self.assertFalse([event for event in self.world.timeline if event[0] in ('oneshot', 'replace', 'script')])

    def test_a_copy_its_loader_refuses_stops_before_migrating_and_a_leaked_key_is_never_kept(self):
        for stderr, kept in ((b'CredentialsError: The speech credentials file must set ELEVENLABS_API_KEY exactly '
                              b'once.', True), (f'CredentialsError: {CANARY_KEY}'.encode(), False)):
            self.world.timeline.clear()
            self.world.answers[('parse', 'speech')] = SimpleNamespace(returncode=1, stdout=b'', stderr=stderr)
            with self.subTest(kept=kept), self.assertRaises(install.InstallError) as caught:
                self.app(speech='live')
            self.assertIn(f'cannot load {SPEECH["target"]}', str(caught.exception))
            self.assertEqual(caught.exception.output, stderr if kept else b'')
            self.assertEqual(self.changed(), [])
            self.assertNotIn(CANARY_KEY, str(caught.exception))

    def test_notes_live_with_coding_disabled_load_the_coders_file_once(self):
        receipt = self.app(note='live')
        loads = [event for event in self.world.timeline
                 if event[0] == 'oneshot' and event[2][-1] == install.CODING_CREDENTIALS_CHECK]
        self.assertEqual(len(loads), 1)
        self.assertEqual(self.world.dictation, dictation(note='live'))
        self.assertEqual(receipt['dictation_modes']['note'], 'live')


class ManageActTests(TemporaryDirectoryTest):
    """dictation-hold and dictation-reconcile through the REAL phase_manage, Docker faked (ManageWorld)."""
    BY = ('--by', 'Ada Lovelace')

    def test_the_arguments_each_act_takes_and_refuses(self):
        self.assertEqual(install.MANAGE_COMMANDS['dictation-hold'], {'command': 'dictation_hold',
                                                                     'needs': ('account', 'by')})
        self.assertEqual(install.MANAGE_COMMANDS['dictation-reconcile'],
                         {'command': 'dictation_reconcile', 'needs': ('run_id', 'reason_file', 'by')})
        for name in ('account', 'release', 'run_id'):
            self.assertIn(name, install.MANAGE_ARGUMENTS)
        manage = ('--phase', 'manage')
        for extra, words in (
                (('--command', 'dictation-hold', *self.BY), 'needs --account'),
                (('--command', 'dictation-hold', '--account', 'openai', *self.BY), 'invalid choice'),
                (('--command', 'dictation-hold', '--account', 'elevenlabs'), 'needs --by'),
                (('--command', 'dictation-hold', '--account', 'elevenlabs', '--release', *self.BY), '--release needs'),
                (('--command', 'dictation-hold', '--account', 'elevenlabs', '--reason-file', '/r', *self.BY),
                 '--release needs --reason-file, and only a release takes one'),
                (('--command', 'dictation-hold', '--account', 'elevenlabs', '--run-id', 'a' * 8, *self.BY),
                 '--run-id is not used by --command dictation-hold'),
                (('--command', 'dictation-reconcile', '--reason-file', '/r', *self.BY), 'needs --run-id'),
                (('--command', 'dictation-reconcile', '--run-id', 'not-a-uuid', '--reason-file', '/r', *self.BY),
                 '--run-id must be a lowercase UUID'),
                (('--command', 'dictation-reconcile', '--run-id', '0F8FAD5B-D9CB-469F-A165-70867728950E',
                  '--reason-file', '/r', *self.BY), '--run-id must be a lowercase UUID'),
                (('--command', 'dictation-reconcile', '--run-id', '0f8fad5b-d9cb-469f-a165-70867728950e', *self.BY),
                 'needs --reason-file'),
                (('--command', 'dictation-reconcile', '--run-id', '0f8fad5b-d9cb-469f-a165-70867728950e',
                  '--reason-file', '/r', '--account', 'elevenlabs', *self.BY),
                 '--account is not used by --command dictation-reconcile'),
                (('--command', 'revoke-operator', '--username', 'ops-agent', '--reason-file', '/r', '--release',
                  *self.BY), '--release is not used by --command revoke-operator'),
        ):
            with self.subTest(extra=extra):
                self.assertIn(words, refused(*manage, *extra))

    def test_dictation_hold_reads_without_a_reason_and_releases_with_one(self):
        world = ManageWorld(self.tmp)
        details = world.run('--command', 'dictation-hold', '--account', 'elevenlabs', *self.BY)
        self.assertEqual(world.acts(), [['manage', 'dictation_hold', '--account', 'elevenlabs']])
        self.assertIsNone(details['reason'])
        world = ManageWorld(self.tmp)
        reason = b'Credits topped up and the key checked.\n'
        details = world.run('--command', 'dictation-hold', '--account', 'anthropic', '--release', '--reason-file',
                            'REASON', *self.BY, reason=reason)
        self.assertEqual(world.acts(), [['manage', 'dictation_hold', '--account', 'anthropic', '--release',
                                         '--reason-file', '/run/cpt-manage/reason', '--by', 'Ada Lovelace']])
        self.assertEqual(details['reason'], {'sha256': hashlib.sha256(reason).hexdigest(), 'bytes': len(reason)})
        self.assertNotIn('topped up', json.dumps(details))
        self.assertEqual(world.mounted['reason'][0], reason.decode())

    def test_dictation_reconcile_runs_the_command_with_its_reason(self):
        world = ManageWorld(self.tmp)
        run_id = '0f8fad5b-d9cb-469f-a165-70867728950e'
        details = world.run('--command', 'dictation-reconcile', '--run-id', run_id, '--reason-file', 'REASON',
                            *self.BY)
        self.assertEqual(world.acts(), [['manage', 'dictation_reconcile', '--run-id', run_id, '--reason-file',
                                         '/run/cpt-manage/reason', '--by', 'Ada Lovelace']])
        command, kwargs = world.oneshots[-1]
        self.assertEqual(kwargs['what'], 'manage dictation_reconcile')
        self.assertNotIn('Ticket 4521', json.dumps(details))


if __name__ == '__main__':
    unittest.main()
