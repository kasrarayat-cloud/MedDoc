"""Release 1's installer items (RELEASE-1-SPEC A3's database half, A5, A6, A8, B7's installer side, Section 1.3's
sentences): offline, every Docker, root-helper and in-image call replaced by a fake, under test_install's host guard.

Run from cpt-studio/:  python3 -B -m unittest ops.test_install_r1 -v
"""
import ast
import hashlib
import io
import json
import os
import re
import stat
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
import test_install  # noqa: E402
from test_install import FakeOwnership, TemporaryDirectoryTest, guard_host, release_host, run_body  # noqa: E402

APP_ROOT = Path(__file__).resolve().parents[1]
REVISION = 'a' * 40
OTHER = 'b' * 40
RULING = 'docs/foundation/rulings/2026-10-23-cpt-studio-gi.md'
BASE = ['--revision', REVISION, '--receipts', '/tmp/cpt-receipts']


def setUpModule():
    guard_host()  # no test here reaches Docker, sudo, nginx or a live port (test_install)


def tearDownModule():
    release_host()


def settings_literal(name):
    """A module-level string literal of cptstudio/settings.py (read with ast; nothing is imported)."""
    for node in ast.parse((APP_ROOT / 'cptstudio' / 'settings.py').read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and any(getattr(target, 'id', None) == name for target in node.targets):
            return ast.literal_eval(node.value)
    raise LookupError(name)


def healthy(**fields):
    return {'status': 'ok', 'service': 'cpt-studio', 'data_mode': 'synthetic-only', 'database': 'ok', **fields}


def parse(*extra):
    with mock.patch('sys.stderr', io.StringIO()):
        return install.parse_args([*BASE, *extra])


def refused(*extra) -> str:
    stderr = io.StringIO()
    with mock.patch('sys.stderr', stderr):
        try:
            install.parse_args([*BASE, *extra])
        except SystemExit as exc:
            assert exc.code == 2, exc.code
            return stderr.getvalue()
    raise AssertionError(f'{extra} was accepted')


class HealthDigestTests(unittest.TestCase):
    """B7, the installer side: either shape of /health/ is read, and a wrong digest is refused."""

    def test_the_digest_is_the_settings_prefix_and_the_release_cut_to_16_hex(self):
        self.assertEqual(install.HEALTH_DIGEST_PREFIX, settings_literal('HEALTH_DIGEST_PREFIX'))
        expected = hashlib.sha256(('cpt-studio-release:' + REVISION).encode()).hexdigest()[:16]
        self.assertEqual(install.release_digest(REVISION), expected)
        self.assertRegex(install.release_digest(REVISION), r'^[0-9a-f]{16}$')
        self.assertNotEqual(install.release_digest(REVISION), install.release_digest(OTHER))

    def test_health_ok_reads_the_shape_the_revision_answers_on_each_path(self):
        # refutation, rollback lens B-8: health_ok accepted 'release == revision' through nginx for a revision that has
        # B7 - an answer that means B7 is not in force. Now the revision decides (has_health_digest, from its tree).
        digest = install.release_digest(REVISION)
        with mock.patch.object(test_install, 'DIGEST_REVISIONS', {REVISION}):
            # through nginx, a B7 revision: the digest alone
            self.assertTrue(install.health_ok(healthy(release_digest=digest), REVISION, through_nginx=True))
            for label, body in (('its release (B7 not in force)', healthy(release=REVISION)),
                                ('both', healthy(release=REVISION, release_digest=digest)),
                                ('another digest', healthy(release_digest=install.release_digest(OTHER))),
                                ('a release given as a digest', healthy(release_digest=REVISION)),
                                ('no build at all', healthy()),
                                ('a sick database', {**healthy(release_digest=digest), 'database': 'unavailable'}),
                                ('not an object', [healthy(release_digest=digest)])):
                with self.subTest(label):
                    self.assertFalse(install.health_ok(body, REVISION, through_nginx=True))
            # its own port, directly (wait_service, the container's check): the release
            self.assertTrue(install.health_ok(healthy(release=REVISION), REVISION))
            self.assertFalse(install.health_ok(healthy(release_digest=digest), REVISION))
        # an older revision - R0, a switch-back's target - answers its release on both paths, never a digest
        for through in (True, False):
            with self.subTest(through_nginx=through):
                self.assertTrue(install.health_ok(healthy(release=OTHER), OTHER, through_nginx=through))
                self.assertFalse(install.health_ok(healthy(release_digest=install.release_digest(OTHER)), OTHER,
                                                   through_nginx=through))
                self.assertFalse(install.health_ok(healthy(release=REVISION), OTHER, through_nginx=through))

    def test_https_checks_pass_r0_after_a_switch_back_and_r1_only_with_its_digest(self):
        # refutation, rollback lens B-8/B-9: verify against R0 after a switch-back, and R1 after the second switch
        policy = {name: [value] for name, value in install.POLICY_HEADERS}

        def edge(health):
            def probe(scheme, host, path='/', *, headers=None, **kwargs):
                if host == install.APP_HEALTH_HOST:
                    return {'status': 421, 'headers': policy, 'cert_names': install.ADMIN_CERT_NAMES}
                if path == '/health/':
                    return {'status': 200, 'json': dict(health), 'headers': policy,
                            'cert_names': install.ADMIN_CERT_NAMES}
                raise AssertionError((scheme, host, path))
            return probe
        r0, r1 = OTHER, REVISION
        cases = ((r1, healthy(release=r1), False), (r1, healthy(release_digest=install.release_digest(r1)), True),
                 (r0, healthy(release=r0), True), (r0, healthy(release_digest=install.release_digest(r0)), False))
        for revision, answer, passes in cases:
            with self.subTest(revision=revision[:4], answer=sorted(answer)), \
                    mock.patch.object(test_install, 'DIGEST_REVISIONS', {r1}), \
                    mock.patch.multiple(install, probe=edge(answer), serves_admin_host=lambda revision: False,
                                        time=mock.Mock(sleep=lambda seconds: None)):
                problems, _ = install.https_checks(mock.Mock(revision=revision), revision)
                health = [problem for problem in problems if '/health/' in problem]
                self.assertEqual(not health, passes, problems)

    def test_has_health_digest_reads_the_revisions_tree_and_refuses_one_it_cannot_read(self):
        has = test_install.REAL_HAS_HEALTH_DIGEST
        answers = {f'{REVISION}:{install.HEALTH_DIGEST_FILE}': b"    return JsonResponse({'release_digest': d})\n",
                   f'{OTHER}:{install.HEALTH_DIGEST_FILE}': b"    return JsonResponse({'release': r})\n"}

        def fake_run(argv, **kwargs):
            data = answers.get(argv[-1])
            return SimpleNamespace(returncode=0 if data is not None else 128, stdout=data or b'', stderr=b'')
        with mock.patch.object(install, 'run', fake_run), mock.patch.dict(install._HEALTH_DIGEST_SEEN, clear=True):
            self.assertTrue(has(REVISION))
            self.assertFalse(has(OTHER))
            with self.assertRaisesRegex(install.InstallError, 'cannot read'):
                has('e' * 40)
            with self.assertRaisesRegex(install.InstallError, 'not a 40-character'):
                has('HEAD')

    def test_the_public_path_and_the_availability_record_read_the_digest(self):
        digest = install.release_digest(REVISION)
        with mock.patch.object(test_install, 'DIGEST_REVISIONS', {REVISION}), \
                mock.patch.object(install, 'probe', return_value={'status': 200, 'json': healthy(release_digest=digest)}):
            passed, observations = install.public_health(REVISION)
        self.assertTrue(passed)
        # a B7 revision answering its release through nginx is refused there (B7 not in force)
        with mock.patch.object(test_install, 'DIGEST_REVISIONS', {REVISION}), \
                mock.patch.object(install, 'probe', return_value={'status': 200, 'json': healthy(release=REVISION)}), \
                mock.patch.object(install.time, 'sleep'):
            passed, observations = install.public_health(REVISION)
        self.assertFalse(passed)
        recorder = install.AvailabilityRecorder(check=lambda: {'status': 200, 'json': healthy(release_digest=digest)})
        recorder.sample()
        recorder.check = lambda: {'status': 200, 'json': healthy(release=OTHER)}
        recorder.sample()
        self.assertEqual(recorder.record['releases_seen'], [digest, OTHER])  # whichever each answer carried
        self.assertEqual(install.health_release(healthy()), None)


class LegacyVendorTests(unittest.TestCase):
    """A8: no way back to a vendor that has no BAA, in app or in switch-back; the disabled starts still work."""

    def test_each_live_legacy_mode_is_refused_in_a_switch_back_whatever_authority_is_given(self):
        for flag in ('--provider-mode', '--astra-mode', '--fable-mode', '--interpreter-mode'):
            modes = {'--provider-mode': 'disabled', flag: 'live'}
            argv = ['--phase', 'switch-back', *[part for item in modes.items() for part in item]]
            for authority in ((), ('--authorization-ref', RULING)):
                with self.subTest(flag=flag, authority=authority):
                    said = refused(*argv, *authority)
                    self.assertIn(f'{flag} live is refused', said)
                    self.assertIn('business associate agreement', said)
        # an app phase names none of them at all (its pair runs them disabled)
        for flag in ('--provider-mode', '--astra-mode', '--fable-mode', '--interpreter-mode'):
            with self.subTest(app=flag):
                self.assertIn(f'{flag} is not used by --phase app',
                              refused('--phase', 'app', '--coding-mode', 'disabled', flag, 'live'))

    def test_the_disabled_starts_and_a_replayed_interpreter_still_parse(self):
        args = parse('--phase', 'switch-back', '--provider-mode', 'disabled', '--astra-mode', 'disabled',
                     '--fable-mode', 'disabled', '--interpreter-mode', 'replay')
        self.assertEqual((args.provider_mode, args.astra_mode, args.fable_mode, args.interpreter_mode),
                         ('disabled', 'disabled', 'disabled', 'replay'))
        args = parse('--phase', 'switch-back', '--provider-mode', 'disabled', '--coding-mode', 'live',
                     '--authorization-ref', RULING)
        self.assertEqual((args.provider_mode, args.coding_mode), ('disabled', 'live'))  # the Fable coder is not legacy

    def test_the_credentials_check_refuses_them_too_before_reading_anything(self):
        with mock.patch.object(install, 'helper_stat', side_effect=AssertionError('read a credentials path')):
            for mode, live, interpreter in (('live', [], 'disabled'), ('disabled', ['astra'], 'disabled'),
                                            ('disabled', ['fable'], 'disabled'), ('disabled', [], 'live')):
                with self.subTest(mode=mode, live=live, interpreter=interpreter):
                    with self.assertRaisesRegex(install.InstallError, 'live is refused'):
                        install.check_credential_files(mode, live, interpreter)
            install.check_credential_files('disabled', [], 'disabled')  # nothing live: nothing to read
            install.check_credential_files('disabled', [], 'replay')



MIB = 2 ** 20
POSTGRES_ID = 'sha256:' + 'e' * 64
IMAGE = 'sha256:' + 'c' * 64


def started(days):
    """Docker's State.StartedAt ``days`` ago (nanoseconds, as Docker writes it)."""
    import datetime
    moment = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    return moment.strftime('%Y-%m-%dT%H:%M:%S.123456789Z')


def db_container(*, memory=512 * MIB, swap=512 * MIB, cap_drop=('ALL',), core=True, shm=128 * MIB, running=True,
                 uptime_days=30):
    """The database container as docker inspect shows it - by default as db_args of a release before no_swap started it,
    30 days ago: with the equal numbers, which pass for the database alone, while its cgroup reads 0 (swaps_nothing)."""
    return {'Id': 'db-1', 'Image': POSTGRES_ID,
            'State': {'Running': running, 'StartedAt': started(uptime_days) if uptime_days is not None
                      else '0001-01-01T00:00:00Z'},
            'Config': {'Labels': {install.LABEL: '1', install.ROLE_LABEL: 'db'}},
            'NetworkSettings': {'Networks': {install.NETWORK: {}}},
            'HostConfig': {'PortBindings': {'5432/tcp': [{'HostIp': '127.0.0.1', 'HostPort': str(install.DB_PORT)}]},
                           'RestartPolicy': {'Name': 'unless-stopped'}, 'Memory': memory, 'MemorySwap': swap,
                           'CapDrop': list(cap_drop), 'ShmSize': shm,
                           'Ulimits': [{'Name': 'core', 'Soft': 0, 'Hard': 0}] if core else []}}


def service_container(role, memory, swap):
    """The web, the worker or the converter as docker inspect shows it when this installer started it, but for its
    memory and its memory + swap, which are the numbers given."""
    converts = role == 'converter'
    return {'Image': IMAGE,
            'Config': {'Labels': {install.LABEL: '1', install.ROLE_LABEL: role},
                       'User': f'{install.CONVERTER_UID if converts else install.APP_UID}:{install.APP_UID}'},
            'HostConfig': {'ReadonlyRootfs': True, 'CapDrop': ['ALL'], 'SecurityOpt': ['no-new-privileges'],
                           'Memory': memory, 'MemorySwap': swap, 'Ulimits': [{'Name': 'core', 'Soft': 0, 'Hard': 0}],
                           'NetworkMode': 'none' if converts else install.NETWORK, 'Init': converts,
                           'PortBindings': ({'8000/tcp': [{'HostIp': '127.0.0.1', 'HostPort': str(install.WEB_PORT)}]}
                                            if role == 'web' else {})},
            'Mounts': ([{'Type': 'volume', 'Name': install.CONVERT_VOLUME, 'Destination': install.CONVERT_DIR}]
                       if converts else [])}


class DbWorld:
    """The database container and its cgroup, as phase_db reads and changes them; every docker call recorded."""

    def __init__(self, container, *, peak=200 * MIB, swapped=30 * MIB, swap_max='max', shown=None, cgroup_readable=True,
                 swap_peak=None):
        self.container, self.calls = container, []
        # memory.swap.peak (refutation round 1, installer-2): the swap's high-water mark - by default what is in swap
        # now, never below it; '' leaves it out, as a kernel without the file does
        self.cgroup = {'memory.max': str(container['HostConfig']['Memory']) if container['HostConfig']['Memory']
                       else 'max', 'memory.swap.max': swap_max, 'memory.peak': str(peak),
                       'memory.swap.current': str(swapped)}
        if swap_peak != '':
            self.cgroup['memory.swap.peak'] = str(swapped if swap_peak is None else swap_peak)
        self.cgroup_readable = cgroup_readable
        self.settings = {'log_min_error_statement': 'error', 'log_error_verbosity': 'default'}
        self.shown = shown  # what SHOW answers whatever was set (None: what was set)

    def inspect(self, kind, name):
        if kind == 'image':
            return {'Id': POSTGRES_ID} if name == install.POSTGRES_IMAGE else None
        return json.loads(json.dumps(self.container)) if name == install.DB_CONTAINER else None

    def docker(self, *args, **kwargs):
        self.calls.append(args)
        out = b''
        if args[:3] == ('exec', install.DB_CONTAINER, 'sh'):
            if self.cgroup_readable:
                out = ''.join(f'{name}={value}\n' for name, value in self.cgroup.items()).encode()
        elif args[:3] == ('exec', install.DB_CONTAINER, 'psql'):
            commands = [args[i + 1] for i, part in enumerate(args) if part == '-c']
            if all(command.startswith('SHOW ') for command in commands):
                shown = self.shown if self.shown is not None else self.settings
                out = ''.join(f'{shown[command[5:]]}\n' for command in commands).encode()
            else:
                for command in commands:
                    if command.startswith('ALTER SYSTEM SET '):
                        name, _, value = command[len('ALTER SYSTEM SET '):].partition(' = ')
                        self.settings[name] = value.strip("'")
        elif args[0] == 'update':
            # the numbers it was given; the kernel counts swap in whole pages, so less than one reads 0
            memory = install.docker_bytes(args[args.index('--memory') + 1])
            swap = int(args[args.index('--memory-swap') + 1])
            self.container['HostConfig'].update(Memory=memory, MemorySwap=swap)
            self.cgroup.update({'memory.max': str(memory), 'memory.swap.max': str((swap - memory) // 4096 * 4096)})
        elif args[0] in ('start', 'run'):
            pass
        else:
            raise AssertionError(f'unexpected docker {args}')
        return SimpleNamespace(returncode=0, stdout=out, stderr=b'')

    def patches(self):
        return [mock.patch.multiple(install, inspect=self.inspect, docker=self.docker, wait_db_ready=mock.Mock(),
                                    ensure_network=mock.Mock(return_value='present'),
                                    ensure_volume=mock.Mock(return_value='present'),
                                    files_volume_helper=mock.Mock(return_value={'root': 'owned'}),
                                    read_protected_env=mock.Mock(return_value=b'POSTGRES_PASSWORD=synthetic\n'),
                                    port_problem=mock.Mock(return_value=''))]

    def run(self, tmp):
        patches = self.patches()
        for patcher in patches:
            patcher.start()
        try:
            ctx = install.Context(SimpleNamespace(phase='db', revision=REVISION, receipts=str(tmp)), tmp)
            return install.phase_db(ctx), None
        except install.InstallError as error:
            return None, error
        finally:
            for patcher in reversed(patches):
                patcher.stop()

    def acts(self, verb):
        return [call for call in self.calls if call[0] == verb]


class NoSwapTests(unittest.TestCase):
    """No swap is asked for as one byte more than the memory, which a daemon-reload on the host keeps: given the same
    number, the runtime leaves the limit out of the container's systemd unit, and the reload puts it back to max."""

    def test_no_swap_is_the_memory_and_one_byte_and_reads_only_the_limits_given_here(self):
        for memory, expected in (('512m', 512 * MIB + 1), ('768m', 768 * MIB + 1), ('1536m', 1536 * MIB + 1),
                                 ('2560m', 2560 * MIB + 1), ('1g', 1024 * MIB + 1)):
            with self.subTest(memory):
                self.assertEqual(install.no_swap(memory), str(expected))
        for wrong in ('', '512', '0m', '-1m', '1.5g', '512M', '1gb', ' 1g', '1g\n'):
            with self.subTest(wrong), self.assertRaises(ValueError):
                install.no_swap(wrong)

    def test_the_web_worker_converter_one_shots_and_database_ask_for_it_and_none_for_the_equal_number(self):
        limits = (install.WEB_LIMITS, install.WORKER_LIMITS, install.CONVERTER_LIMITS,
                  ('768m', 128, '256m'))  # the last: the one-shots' (oneshot)
        for argv in (*(install.hardening(*each) for each in limits), install.db_args()):
            memory, swap = argv[argv.index('--memory') + 1], argv[argv.index('--memory-swap') + 1]
            with self.subTest(memory):
                self.assertEqual(int(swap), install.docker_bytes(memory) + 1)
        source = Path(install.__file__).read_text(encoding='utf-8')
        given = re.findall(r"'--memory-swap',\s*([^,\]]+)", source)
        self.assertEqual(sorted(given), ['no_swap(DB_MEMORY)', 'no_swap(DB_MEMORY)', 'no_swap(memory)'])

    def test_a_memory_limit_with_one_byte_or_the_equal_number_swaps_nothing_and_no_other_does(self):
        limit = 1024 * MIB
        cases = ((limit, limit, True), (limit, limit + 1, True), (limit, limit + 2, False), (limit, limit + 4096, False),
                 (limit, 2 * limit, False), (limit, limit - 1, False), (limit, -1, False), (limit, 0, False),
                 (limit, None, False), (0, 0, False), (0, 1, False), (None, None, False))
        for memory, swap, nothing in cases:
            with self.subTest(memory=memory, swap=swap):
                self.assertIs(install.swaps_nothing({'Memory': memory, 'MemorySwap': swap}), nothing)
        self.assertIs(install.swaps_nothing({}), False)

    def test_a_web_a_worker_or_a_converter_with_the_equal_numbers_is_refused(self):
        # a daemon-reload on the host lifts the equal numbers, and of these three no cgroup is read, so a container set
        # back to them by hand must not pass; the database alone may have them (DatabaseMemoryTests)
        refused = ['its memory limit allows swap, now or after a daemon-reload on the host, or is not set']
        for role, limits in (('web', install.WEB_LIMITS), ('worker', install.WORKER_LIMITS),
                             ('converter', install.CONVERTER_LIMITS)):
            memory = install.docker_bytes(limits[0])
            for swap, problems in ((memory + 1, []), (memory, refused), (memory + 2, refused), (2 * memory, refused),
                                   (-1, refused), (0, refused), (None, refused)):
                with self.subTest(role=role, swap=swap):
                    container = service_container(role, memory, swap)
                    self.assertEqual(install.service_problems(container, role, IMAGE), problems)
            for unset in (0, None):
                with self.subTest(role=role, memory=unset):
                    container = service_container(role, unset, 1)
                    self.assertEqual(install.service_problems(container, role, IMAGE), refused)


class DatabaseMemoryTests(TemporaryDirectoryTest):
    """A3, the database half: no swap for the database - an existing container updated in place when its peak allows,
    drift reported - and its hardening held."""

    def test_db_args_start_it_with_no_swap_and_the_two_log_settings_after_the_image(self):
        argv = install.db_args()
        self.assertEqual((argv[argv.index('--memory') + 1], argv[argv.index('--memory-swap') + 1]),
                         ('512m', '536870913'))
        after = argv[argv.index(install.POSTGRES_IMAGE) + 1:]
        self.assertEqual(after, ['-c', 'log_min_error_statement=panic', '-c', 'log_error_verbosity=terse'])
        for flag in ('--cap-drop', '--shm-size', '--ulimit'):
            self.assertIn(flag, argv[:argv.index(install.POSTGRES_IMAGE)])

    def test_db_container_problems_reports_swap_and_every_hardening_drift(self):
        good = {'memory.max': str(512 * MIB), 'memory.swap.max': '0'}
        self.assertEqual(install.db_container_problems(db_container(), POSTGRES_ID, good), [])
        cases = {'cgroup swap max': (db_container(), {**good, 'memory.swap.max': 'max'}, 'allows swap'),
                 'unlimited swap': (db_container(swap=-1), good, 'memory and swap limits'),
                 'no memory limit': (db_container(memory=0, swap=0), good, 'memory and swap limits'),
                 'capabilities': (db_container(cap_drop=()), good, 'every capability'),
                 'core dumps': (db_container(core=False), good, 'core dumps'),
                 'shm': (db_container(shm=64 * MIB), good, '/dev/shm')}
        for label, (container, cgroup, said) in cases.items():
            with self.subTest(label):
                problems = install.db_container_problems(container, POSTGRES_ID, cgroup)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(said, problems[0])
        # db_container() has the equal numbers of the releases before no_swap, and no_swap's one byte is as good: the
        # cgroup decides
        self.assertEqual(install.db_container_problems(db_container(swap=512 * MIB + 1), POSTGRES_ID, good), [])
        self.assertEqual(install.db_container_problems(db_container(swap=512 * MIB + 1), POSTGRES_ID,
                                                       {**good, 'memory.swap.max': 'max'}),
                         ["its cgroup allows swap (memory.swap.max 'max', not 0)"])
        # the db phase's read before its in-place update leaves the memory limits out
        self.assertEqual(install.db_container_problems(db_container(swap=-1), POSTGRES_ID, memory=False), [])

    def test_an_existing_container_with_swap_is_updated_in_place_with_exactly_those_arguments(self):
        world = DbWorld(db_container(swap=-1), peak=200 * MIB, swapped=30 * MIB)
        details, error = world.run(self.tmp)
        self.assertIsNone(error, error and str(error))
        self.assertEqual(world.acts('update'), [('update', '--memory', '512m', '--memory-swap', '536870913',
                                                 install.DB_CONTAINER)])
        memory = details['memory']
        self.assertEqual(memory['state'], 'updated')
        self.assertEqual((memory['before']['memory_swap'], memory['after']['memory_swap']), (-1, 512 * MIB + 1))
        self.assertEqual((memory['before']['cgroup']['memory.swap.max'], memory['after']['cgroup']['memory.swap.max']),
                         ('max', '0'))
        self.assertEqual((memory['peak'], memory['swap_before']), (200 * MIB, 30 * MIB))
        self.assertEqual(world.acts('run'), [])  # never recreated: no restart, no connection dropped

    def test_a_container_whose_cgroup_swaps_despite_its_hostconfig_is_updated_too(self):
        world = DbWorld(db_container(), swap_max='max')
        details, error = world.run(self.tmp)
        self.assertIsNone(error, error and str(error))
        self.assertEqual(len(world.acts('update')), 1)
        self.assertEqual(details['cgroup']['memory.swap.max'], '0')

    def test_a_high_peak_or_an_unreadable_cgroup_refuses_and_changes_nothing(self):
        for label, world, said in (
                ('peak', DbWorld(db_container(swap=-1), peak=int(0.8 * 512 * MIB)), 'not below 80%'),
                ('unreadable', DbWorld(db_container(swap=-1), cgroup_readable=False), 'cannot be read')):
            with self.subTest(label):
                details, error = world.run(self.tmp)
                self.assertIsInstance(error, install.InstallError)
                self.assertIn(said, str(error))
                self.assertEqual(world.acts('update'), [])
                self.assertEqual([call for call in world.calls if 'ALTER SYSTEM' in ' '.join(call)], [])

    def test_hardening_drift_refuses_before_anything_changes(self):
        world = DbWorld(db_container(swap=-1, cap_drop=()))
        details, error = world.run(self.tmp)
        self.assertIn('does not drop every capability', str(error))
        self.assertIn("owner's call", str(error))
        self.assertEqual((world.acts('update'), world.acts('exec')), ([], []))

    def test_a_stopped_database_is_never_started_here(self):
        # refutation, installer lens A-6: the phase started it, then judged swap-off by the peak that start began
        world = DbWorld(db_container(swap=-1, running=False), peak=40 * MIB, swapped=0)
        details, error = world.run(self.tmp)
        self.assertIsInstance(error, install.InstallError)
        self.assertIn('exists but is stopped', str(error))
        self.assertIn('It was not started', str(error))
        self.assertEqual(world.calls, [])  # no start, no update, no exec

    def test_a_peak_younger_than_a_week_skips_the_swap_change_and_says_why(self):
        for days in (0.01, 2, 6.9, None):
            with self.subTest(days=days):
                world = DbWorld(db_container(swap=-1, uptime_days=days), peak=40 * MIB, swapped=0)
                details, error = world.run(self.tmp)
                self.assertIsNone(error, error and str(error))
                memory = details['memory']
                self.assertEqual(memory['state'], 'skipped')
                self.assertIn('under 7', memory['why'])
                self.assertEqual(world.acts('update'), [])
                self.assertIn('memory limits left as they are', details['summary'])
                self.assertEqual(details['statement_logging']['shown'], dict(install.DB_LOG_SETTINGS))  # A5 still set
        world = DbWorld(db_container(swap=-1, uptime_days=7.1), peak=40 * MIB, swapped=0)
        details, error = world.run(self.tmp)
        self.assertEqual(details['memory']['state'], 'updated')

    def test_what_sits_in_swap_counts_into_the_peak(self):
        # refutation, installer lens A-6: 300 MiB resident + 250 MiB in swap is 550 MiB, over 512 MiB
        world = DbWorld(db_container(swap=-1), peak=300 * MIB, swapped=250 * MIB)
        details, error = world.run(self.tmp)
        self.assertIsInstance(error, install.InstallError)
        self.assertIn('550.0 MiB together', str(error))
        self.assertIn('limits were left as they are', str(error))
        self.assertEqual(world.acts('update'), [])
        world = DbWorld(db_container(swap=-1), peak=300 * MIB, swapped=100 * MIB)  # 400 MiB, under 409.6
        details, error = world.run(self.tmp)
        self.assertIsNone(error, error and str(error))
        self.assertEqual(details['memory']['state'], 'updated')
        self.assertEqual(install.DB_PEAK_MIN_UPTIME_DAYS, 7)

    def test_a_container_as_installed_is_left_as_it_is(self):
        world = DbWorld(db_container(), swap_max='0')
        details, error = world.run(self.tmp)
        self.assertIsNone(error, error and str(error))
        self.assertEqual(details['memory']['state'], 'as installed')
        self.assertEqual(world.acts('update'), [])


class StatementLoggingTests(TemporaryDirectoryTest):
    """A5: the database's own log never holds statement text."""

    def test_alter_system_then_a_reload_then_show_reads_both_settings(self):
        world = DbWorld(db_container(), swap_max='0')
        details, error = world.run(self.tmp)
        self.assertIsNone(error, error and str(error))
        altered = [call for call in world.calls if call[:3] == ('exec', install.DB_CONTAINER, 'psql')
                   and any('ALTER SYSTEM' in part for part in call)]
        self.assertEqual(len(altered), 1)
        statements = [altered[0][i + 1] for i, part in enumerate(altered[0]) if part == '-c']
        self.assertEqual(statements, ["ALTER SYSTEM SET log_min_error_statement = 'panic'",
                                      "ALTER SYSTEM SET log_error_verbosity = 'terse'", 'SELECT pg_reload_conf()'])
        self.assertEqual(details['statement_logging']['shown'], {'log_min_error_statement': 'panic',
                                                                 'log_error_verbosity': 'terse'})
        self.assertIn('-U', altered[0])
        self.assertEqual(altered[0][altered[0].index('-U') + 1], install.DB_USER)

    def test_a_show_that_does_not_read_as_set_refuses(self):
        for shown in ({'log_min_error_statement': 'error', 'log_error_verbosity': 'terse'},
                      {'log_min_error_statement': 'panic', 'log_error_verbosity': 'verbose'}):
            with self.subTest(shown=shown), mock.patch.object(install.time, 'sleep'):
                world = DbWorld(db_container(), swap_max='0', shown=shown)
                details, error = world.run(self.tmp)
                self.assertIsInstance(error, install.InstallError)
                self.assertIn('does not read as set', str(error))

    def test_the_cgroup_reading_is_name_value_lines_and_ignores_anything_else(self):
        answer = SimpleNamespace(returncode=0, stdout=b'memory.max=536870912\nmemory.swap.max=0\nnoise\nother=1\n'
                                                      b'memory.peak=12\n', stderr=b'')
        with mock.patch.object(install, 'docker', return_value=answer) as docker:
            self.assertEqual(install.db_cgroup(), {'memory.max': '536870912', 'memory.swap.max': '0',
                                                   'memory.peak': '12'})
        args = docker.call_args[0]
        self.assertEqual(args[:4], ('exec', install.DB_CONTAINER, 'sh', '-c'))
        for name in install.DB_CGROUP_FILES:
            self.assertIn(name, args[4])



REVIEW_BY = (__import__('datetime').date.today() + __import__('datetime').timedelta(days=90)).isoformat()
WORKSPACE = '7a1c2e9b-4d3f-4b8a-9c6d-0e1f2a3b4c5d'
PLAN = '1b2c3d4e-5f60-4718-8293-a4b5c6d7e8f9'
DECLARATION = 'docs/foundation/mutations/x.md'
COMMIT = 'd' * 40
SECRET_VALUE = 'S' * 48


class ManageArgumentTests(unittest.TestCase):
    """A6: --phase manage runs one allow-listed act, each with the arguments it needs and no other."""

    def manage(self, *extra):
        return ('--phase', 'manage', *extra)

    def test_a_command_not_on_the_allowlist_is_refused(self):
        # release 4 (lane S0's contract, section 10; lane RL): billing-grant, the installer's ruled bonus act, joins
        # the allow-list (ops/test_install_release4.py holds it)
        self.assertEqual(sorted(install.MANAGE_COMMANDS), sorted([
            'revoke-operator', 'grant-operator', 'issue-enrolment', 'reset-second-factor', 'clear-signin-failures',
            'require-password-change', 'dispose', 'export-workspace', 'billing-grant',
            'dictation-access',  # Dictation Studio (DS-4): ops/test_install_dictation.py tests its act
            'dictation-hold', 'dictation-reconcile',  # Dictation (V1-D-10): ops/test_install_dictation_speech.py
            'legal-hold',  # ops/test_install_dictation.py tests its act
            'seal-stored-files']))  # ops/test_install_files_key.py tests its act
        for command in ('provision', 'shell', 'migrate', 'flush', 'createsuperuser', 'grant_operator', 'loaddata'):
            with self.subTest(command=command):
                self.assertIn('invalid choice', refused(*self.manage('--command', command, '--by', 'Ada Lovelace')))
        self.assertIn('needs --command', refused(*self.manage()))

    def test_each_act_needs_its_arguments_and_takes_no_other(self):
        reason = ('--reason-file', '/srv/reason.txt')
        by = ('--by', 'Ada Lovelace')
        accepted = [
            ('--command', 'revoke-operator', '--username', 'ops-agent', *reason, *by),
            ('--command', 'grant-operator', '--username', 'platform-operator', *reason, *by, '--review-by', REVIEW_BY),
            ('--command', 'issue-enrolment', '--username', 'platform-operator', *reason, *by),
            ('--command', 'reset-second-factor', '--username', 'platform-operator', *reason, *by),
            ('--command', 'clear-signin-failures', '--username', 'owner', *reason, *by),
            ('--command', 'require-password-change', '--all-human-accounts', *reason, *by),
            ('--command', 'require-password-change', '--username', 'owner', *reason, *by),
            # refutation round 1 (builder D's point): a reason exactly where the command reads one - close and plan
            ('--command', 'dispose', '--dispose-step', 'close', '--workspace-id', WORKSPACE, *reason, *by),
            ('--command', 'dispose', '--dispose-step', 'plan', '--workspace-id', WORKSPACE, *reason, *by),
            ('--command', 'dispose', '--dispose-step', 'plan', '--encounter-id', PLAN, *reason, *by),
            ('--command', 'dispose', '--dispose-step', 'execute', '--plan-id', PLAN, *by, '--approved-by', 'Grace Hopper'),
            ('--command', 'dispose', '--dispose-step', 'ledger', *by),
            ('--command', 'dispose', '--dispose-step', 'replay-ledger', '--ledger-file', '/srv/ledger.json', *by),
            ('--command', 'dispose', '--dispose-step', 'replay-ledger', '--ledger-file', '/srv/ledger.json', *by,
             '--execute', '--approved-by', 'Grace Hopper'),
            ('--command', 'export-workspace', '--workspace-id', WORKSPACE, *reason, *by),
        ]
        for extra in accepted:
            with self.subTest(accepted=extra):
                self.assertEqual(parse(*self.manage(*extra)).command, extra[1])
        refusals = {
            'no --by': (('--command', 'revoke-operator', '--username', 'ops-agent', *reason), 'needs --by'),
            'a role as --by': (('--command', 'revoke-operator', '--username', 'ops-agent', *reason, '--by', 'operator'),
                               'names a role'),
            'no reason': (('--command', 'revoke-operator', '--username', 'ops-agent', *by), 'needs --reason-file'),
            'a relative reason': (('--command', 'revoke-operator', '--username', 'ops-agent', '--reason-file', 'r.txt',
                                   *by), 'absolute'),
            'a grant without review date': (('--command', 'grant-operator', '--username', 'x-op', *reason, *by),
                                            'needs --review-by'),
            'a review date past': (('--command', 'grant-operator', '--username', 'x-op', *reason, *by, '--review-by',
                                    '2020-01-01'), 'after today'),
            'both kinds of require': (('--command', 'require-password-change', '--username', 'owner',
                                       '--all-human-accounts', *reason, *by), 'not both'),
            'neither kind of require': (('--command', 'require-password-change', *reason, *by), 'needs --username'),
            'one person runs and approves': (('--command', 'dispose', '--dispose-step', 'execute', '--plan-id', PLAN,
                                              *by, '--approved-by', 'ada lovelace'), 'differ'),
            'an execute without a plan': (('--command', 'dispose', '--dispose-step', 'execute', *by, '--approved-by',
                                           'Grace Hopper'), '--plan-id'),
            # refutation round 1 (builder D's point): the command reads a reason at close and plan, and no other step
            'a plan without a reason': (('--command', 'dispose', '--dispose-step', 'plan', '--workspace-id', WORKSPACE,
                                         *by), 'needs --reason-file'),
            'a close without a reason': (('--command', 'dispose', '--dispose-step', 'close', '--workspace-id',
                                          WORKSPACE, *by), 'needs --reason-file'),
            'an execute with a reason': (('--command', 'dispose', '--dispose-step', 'execute', '--plan-id', PLAN, *by,
                                          '--approved-by', 'Grace Hopper', *reason),
                                         '--reason-file is not used by --dispose-step execute'),
            'a ledger with a reason': (('--command', 'dispose', '--dispose-step', 'ledger', *by, *reason),
                                       '--reason-file is not used by --dispose-step ledger'),
            'a replay with a reason': (('--command', 'dispose', '--dispose-step', 'replay-ledger', '--ledger-file',
                                        '/srv/ledger.json', *by, *reason),
                                       '--reason-file is not used by --dispose-step replay-ledger'),
            'an approver outside execute': (('--command', 'dispose', '--dispose-step', 'close', '--workspace-id',
                                             WORKSPACE, *reason, *by, '--approved-by', 'Grace Hopper'),
                                            'belong to --dispose-step execute'),
            # refutation, installer lens A-5b: a replay that destroys data again is carried out by two named people
            'a replay carried out by one person': (('--command', 'dispose', '--dispose-step', 'replay-ledger',
                                                    '--ledger-file', '/srv/ledger.json', *by, '--execute'),
                                                   'replay-ledger --execute needs --approved-by'),
            'a replay run and approved by one person': (('--command', 'dispose', '--dispose-step', 'replay-ledger',
                                                         '--ledger-file', '/srv/ledger.json', *by,
                                                         '--execute', '--approved-by', 'ADA LOVELACE'), 'differ'),
            'an approver of a dry run': (('--command', 'dispose', '--dispose-step', 'replay-ledger', '--ledger-file',
                                          '/srv/ledger.json', *by, '--approved-by', 'Grace Hopper'),
                                         'replay-ledger --execute'),
            '--execute outside a replay': (('--command', 'dispose', '--dispose-step', 'execute', '--plan-id', PLAN,
                                            *by, '--approved-by', 'Grace Hopper', '--execute'),
                                           '--execute belongs to --dispose-step replay-ledger'),
            '--execute on another act': (('--command', 'revoke-operator', '--username', 'ops-agent', *reason, *by,
                                          '--execute'), 'not used by --command revoke-operator'),
            'a replay without its ledger': (('--command', 'dispose', '--dispose-step', 'replay-ledger', *by),
                                            '--ledger-file'),
            'a ledger file elsewhere': (('--command', 'dispose', '--dispose-step', 'ledger', '--ledger-file',
                                         '/srv/ledger.json', *by), '--ledger-file'),
            'an unknown step': (('--command', 'dispose', '--dispose-step', 'purge', *by), 'invalid choice'),
            'a workspace that is not a UUID': (('--command', 'export-workspace', '--workspace-id', 'Gastroenterology',
                                                *reason, *by), 'UUID'),
            'an argument the act does not use': (('--command', 'revoke-operator', '--username', 'ops-agent', *reason,
                                                  *by, '--workspace-id', WORKSPACE), 'not used by --command'),
            'a manage argument on another phase': (('--command', 'revoke-operator',), None),
        }
        for label, (extra, said) in refusals.items():
            with self.subTest(label):
                if said is None:
                    self.assertIn('not used by --phase verify', refused('--phase', 'verify', *extra))
                else:
                    self.assertIn(said, refused(*self.manage(*extra)))

    def test_clear_signin_failures_takes_a_username_or_an_address_never_both(self):
        # release 1, B1 (Lane 2's clear_signin_failures --address; integration): one network's refusal is cleared by
        # its IPv4 address or its IPv6 address or /64, written canonically, as the command itself reads it
        reason, by = ('--reason-file', '/srv/reason.txt'), ('--by', 'Ada Lovelace')
        for address in ('203.0.113.7', '2001:db8:1:2::/64', '2001:db8::1'):
            with self.subTest(accepted=address):
                args = parse(*self.manage('--command', 'clear-signin-failures', '--address', address, *reason, *by))
                argv = install.manage_argv(None, args, install.MANAGE_COMMANDS['clear-signin-failures'])
                self.assertEqual(argv, ['manage', 'clear_signin_failures', '--address', address, '--reason-file',
                                        f'{install.MANAGE_MOUNT}/reason', '--by', 'Ada Lovelace'])
        args = parse(*self.manage('--command', 'clear-signin-failures', '--username', 'owner', *reason, *by))
        self.assertEqual(install.manage_argv(None, args, install.MANAGE_COMMANDS['clear-signin-failures'])[2:4],
                         ['--username', 'owner'])
        refusals = {
            'both': (('--username', 'owner', '--address', '203.0.113.7'), 'not both'),
            'neither': ((), 'needs --username or --address'),
            'a /64 with host bits': (('--address', '2001:db8:1:2::1/64'), '--address must be'),
            'an IPv4 network': (('--address', '10.0.0.0/8'), '--address must be'),
            'a non-canonical spelling': (('--address', '2001:DB8::1'), '--address must be'),
            'not an address': (('--address', 'office'), '--address must be'),
        }
        for label, (extra, said) in refusals.items():
            with self.subTest(refused=label):
                self.assertIn(said, refused(*self.manage('--command', 'clear-signin-failures', *extra, *reason, *by)))
        self.assertIn('not used by --command', refused(*self.manage('--command', 'revoke-operator', '--username',
                                                                     'ops-agent', '--address', '203.0.113.7', *reason, *by)))


class ManageWorld:
    """The host for --phase manage: one-shots recorded (with what their RAM-only files held), the root file a folder
    standing in for /etc/cpt-studio, containers by name."""

    def __init__(self, tmp, *, output=b'done\n', exit_code=0, containers=(), grant=None, declared=(), serving=None):
        self.tmp, self.output, self.exit_code = tmp, output, exit_code
        # the pair under the canonical names, {role: its revision label (None: no such container)}, which a disposal
        # step that changes a row reads (install.serving_disposal_problem; refutation round 2, switchback-0): this
        # revision's web and worker unless a test says otherwise
        self.serving = {'web': REVISION, 'worker': REVISION} if serving is None else dict(serving)
        # what GRANT_CHECK reads of a grant-operator's account, and the words the committed declaration names
        self.grant = {'exists': True, 'operator': False, 'revoked': False} if grant is None else grant
        self.declared, self.scripts = tuple(declared), []
        self.etc = tmp / 'etc'
        self.etc.mkdir(mode=0o700, exist_ok=True)
        self.oneshots, self.mounted, self.containers = [], {}, set(containers)
        from test_install_bluegreen import FakeRootFile
        self.root = FakeRootFile(self.etc)
        self.helpers, self.owner = [], FakeOwnership()
        self.export_files = {}  # what the command writes into its --out folder: {name: bytes}

    def oneshot(self, image_id, command, env, **kwargs):
        self.oneshots.append((command, kwargs))
        if command == ['manage', 'migrate', '--check']:
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
        for mount in kwargs.get('mounts', ()):
            if mount.startswith('type=bind') and not mount.endswith(f'dst={install.EXPORT_MOUNT}'):
                source = mount.split('src=', 1)[1].split(',', 1)[0]
                self.mounted[Path(source).name] = (Path(source).read_text(), stat.S_IMODE(os.stat(source).st_mode),
                                                   stat.S_IMODE(os.stat(Path(source).parent).st_mode))
        for mount in kwargs.get('mounts', ()):
            if mount.endswith(f'dst={install.EXPORT_MOUNT}'):  # the command makes its --out subfolder and writes there
                folder = Path(mount.split('src=', 1)[1].split(',', 1)[0].replace(install.EXPORTS_DIR,
                                                                                    str(self.tmp / 'var-lib' /
                                                                                        'cpt-studio-exports')))
                out = command[command.index('--out') + 1]
                assert out.startswith(install.EXPORT_MOUNT + '/') and out != install.EXPORT_MOUNT, out
                folder = folder / out[len(install.EXPORT_MOUNT) + 1:]
                folder.mkdir()  # Lane 4 refuses a folder that already exists
                for name, data in self.export_files.items():
                    (folder / name).parent.mkdir(parents=True, exist_ok=True)
                    (folder / name).write_bytes(data)
        output = self.output(command) if callable(self.output) else self.output
        return SimpleNamespace(returncode=self.exit_code, stdout=output, stderr=b'')

    def inspect(self, kind, name):
        for role, revision in self.serving.items():
            if kind == 'container' and name == install.SERVICES[role] and revision is not None:
                return {'Id': name, 'Image': 'sha256:' + 'c' * 64, 'State': {'Running': True},
                        'Config': {'Labels': {install.LABEL: '1', install.ROLE_LABEL: role,
                                              install.REVISION_LABEL: revision}}}
        return {'Id': name} if name in self.containers else None

    def app_script(self, image_id, env, body, params, **kwargs):
        self.scripts.append((body, params))
        assert body is install.GRANT_CHECK, body[:60]
        return self.grant

    def run_helper(self, body, params, *, mounts, **kwargs):
        """The export folder's two helpers, their bodies run here on a temporary /var/lib; the RAM folder's two on the
        real /dev/shm, a chown recorded (FakeOwnership) instead of made."""
        if mounts == [install.SHM_MOUNT]:
            self.helpers.append(body)
            answer = run_body(body, params, {'/host-shm': '/dev/shm'}, fake_os=self.owner)
            if answer.get('error'):
                raise install.InstallError(f'Root helper refused: {answer["error"]}')
            return answer
        assert mounts == [install.EXPORTS_MOUNT], mounts
        var_lib = self.tmp / 'var-lib'
        var_lib.mkdir(exist_ok=True)
        self.helpers.append(body)
        answer = run_body(body, params, {'/host-var-lib': str(var_lib)}, fake_os=self.owner)
        if answer.get('error'):
            raise install.InstallError(f'Root helper refused: {answer["error"]}')
        return answer

    def run(self, *extra, reason=b'Ticket 4521: the practice asked to end access.\n', ledger=b'{"ledger": []}\n'):
        path = self.tmp / 'reason.txt'
        path.write_bytes(reason)
        (self.tmp / 'ledger.json').write_bytes(ledger)
        argv = ['--phase', 'manage', *extra]
        argv = [str(path) if part == 'REASON' else str(self.tmp / 'ledger.json') if part == 'LEDGER' else part
                for part in argv]
        args = parse(*argv)
        args.receipts = str(self.tmp)
        ctx = install.Context(args, self.tmp)
        ctx.door = {'declaration': DECLARATION, 'declaration_commit': COMMIT}
        with mock.patch.multiple(install, installed_image=mock.Mock(return_value='sha256:' + 'c' * 64),
                                 require_db=mock.Mock(), oneshot=self.oneshot, inspect=self.inspect,
                                 root_file=self.root, run_helper=self.run_helper, read_protected_env=mock.Mock(
                                     return_value=f'CPT_STUDIO_SECRET_KEY={SECRET_VALUE}\n'.encode()),
                                 app_script=self.app_script,
                                 declaration_names=lambda ctx, words: words in self.declared):
            return install.phase_manage(ctx)

    def acts(self):
        return [command for command, _ in self.oneshots if command != ['manage', 'migrate', '--check']]


class ManagePhaseTests(TemporaryDirectoryTest):
    """A6: the command lines the allow-listed acts are given, their RAM-only files, and receipts that hold no secret."""

    def test_revoke_operator_runs_the_command_with_its_reason_as_a_ram_only_file(self):
        world = ManageWorld(self.tmp)
        details = world.run('--command', 'revoke-operator', '--username', 'ops-agent', '--reason-file', 'REASON',
                            '--by', 'Ada Lovelace')
        self.assertEqual(world.acts(), [['manage', 'revoke_operator', '--username', 'ops-agent', '--reason-file',
                                         '/run/cpt-manage/reason', '--by', 'Ada Lovelace']])
        text, mode, folder = world.mounted['reason']
        self.assertEqual((text, mode, folder), ('Ticket 4521: the practice asked to end access.\n', 0o600, 0o700))
        command, kwargs = world.oneshots[-1]
        self.assertEqual(kwargs['user'], f'{os.getuid()}:{os.getgid()}')
        self.assertEqual(kwargs['what'], 'manage revoke_operator')
        self.assertEqual(kwargs['by'], 'Ada Lovelace')
        self.assertTrue(all(mount.startswith('type=bind,src=/dev/shm/') for mount in kwargs['mounts']))
        # the receipt keeps the reason's digest and size, never its text
        self.assertEqual(details['reason'], {'sha256': hashlib.sha256(b'Ticket 4521: the practice asked to end access.\n')
                                             .hexdigest(), 'bytes': 47})
        self.assertNotIn('Ticket 4521', json.dumps(details))
        self.assertFalse(list(Path('/dev/shm').glob('cpt-studio-manage-*')))

    def test_grant_operator_names_the_declaration_and_the_review_date(self):
        world = ManageWorld(self.tmp)
        world.run('--command', 'grant-operator', '--username', 'second-operator', '--reason-file', 'REASON', '--by',
                  'Ada Lovelace', '--review-by', REVIEW_BY)
        self.assertEqual(world.acts(), [['manage', 'grant_operator', '--username', 'second-operator', '--reason-file',
                                         '/run/cpt-manage/reason', '--by', 'Ada Lovelace', '--authorization-ref',
                                         f'{DECLARATION}@{COMMIT}', '--review-by', REVIEW_BY]])
        self.assertEqual(world.scripts, [(install.GRANT_CHECK, {'username': 'second-operator'})])

    def test_a_revoked_account_is_not_granted_again_at_the_door_unless_the_declaration_names_the_regrant(self):
        # refutation, installer lens A-1: the door held no revocation rule - ops-agent, revoked, was granted again
        grant = ['--command', 'grant-operator', '--username', 'ops-agent', '--reason-file', 'REASON', '--by',
                 'Ada Lovelace', '--review-by', REVIEW_BY]
        for state in ({'exists': True, 'operator': False, 'revoked': True}, {'exists': True, 'operator': False},
                      {'exists': True, 'revoked': None}, ['not', 'a', 'dict'], {'exists': False}, {}):
            for extra, declared in (((), ()), (('--regrant', 'ops-agent'), ()), ((), ('--regrant ops-agent',))):
                with self.subTest(state=state, extra=extra, declared=declared):
                    world = ManageWorld(self.tmp, grant=state, declared=declared)
                    with self.assertRaises(install.InstallError) as caught:
                        world.run(*grant, *extra)
                    self.assertEqual(world.acts(), [])  # nothing granted
                    self.assertRegex(str(caught.exception), 'stays revoked|is not an account here')
        # both given: the run names the re-grant and its declaration does - and the command is told
        world = ManageWorld(self.tmp, grant={'exists': True, 'operator': False, 'revoked': True},
                            declared=('--regrant ops-agent',))
        details = world.run(*grant, '--regrant', 'ops-agent')
        self.assertEqual(world.acts()[0][-1], '--regrant')
        self.assertEqual(details['grant_check'], {'exists': True, 'operator': False, 'revoked': True})
        # a --regrant for an account that was never revoked, or for another account, is refused
        world = ManageWorld(self.tmp, declared=('--regrant ops-agent',))
        with self.assertRaisesRegex(install.InstallError, 'never revoked'):
            world.run(*grant, '--regrant', 'ops-agent')
        self.assertEqual(world.acts(), [])
        self.assertIn('--regrant names the account', refused('--phase', 'manage', *[
            '/r' if part == 'REASON' else part for part in grant], '--regrant', 'platform-operator'))
        self.assertIn('--regrant is not used by --command revoke-operator', refused(
            '--phase', 'manage', '--command', 'revoke-operator', '--username', 'ops-agent', '--reason-file', '/r',
            '--by', 'Ada Lovelace', '--regrant', 'ops-agent'))

    def test_issue_enrolment_keeps_the_code_root_only_and_never_in_output_argv_or_receipt(self):
        world = ManageWorld(self.tmp)
        details = world.run('--command', 'issue-enrolment', '--username', 'platform-operator', '--reason-file', 'REASON',
                            '--by', 'Ada Lovelace')
        code = json.loads((world.etc / install.OPERATOR_ENROLMENT).read_text())['code']
        self.assertEqual(world.mounted['code'][:2], (code, 0o600))
        # refutation, installer lens A-5a: Lane 2's plain_code() reads only its own shape - 5 groups of 5 characters
        # of its alphabet, joined by hyphens (a cross-check against Lane 2's constants is added at integration)
        self.assertEqual((install.CODE_ALPHABET, install.CODE_GROUP, install.SETUP_CODE_GROUPS),
                         ('abcdefghjkmnpqrstuvwxyz23456789', 5, 5))
        self.assertRegex(code, r'^[abcdefghjkmnpqrstuvwxyz23456789]{5}(-[abcdefghjkmnpqrstuvwxyz23456789]{5}){4}$')
        codes = {install.new_setup_code() for _ in range(200)}
        self.assertEqual(len(codes), 200)
        self.assertTrue(all(len(each) == 29 and set(each) <= set(install.CODE_ALPHABET + '-') for each in codes))
        self.assertEqual(world.acts(), [['manage', 'issue_enrolment', '--username', 'platform-operator', '--code-file',
                                         '/run/cpt-manage/code', '--reason-file', '/run/cpt-manage/reason', '--by',
                                         'Ada Lovelace']])
        self.assertNotIn(code, json.dumps(details))
        for path in self.tmp.glob('*.log'):
            self.assertNotIn(code, path.read_text())
        # a command that printed the code: no code is kept, the staged code discarded - and the act ran, so its record
        # is kept with the code redacted (refutation round 1, phileak-1's class)
        again = self.tmp / 'again'
        again.mkdir()
        world = ManageWorld(again)
        world.output = lambda command: f'your code: {world.mounted["code"][0]}'.encode()
        with self.assertRaisesRegex(install.InstallError, 'printed the setup code') as caught:
            world.run('--command', 'reset-second-factor', '--username', 'platform-operator', '--reason-file', 'REASON',
                      '--by', 'Ada Lovelace')
        self.assertEqual(list(world.etc.iterdir()), [])  # neither the code nor its staged copy
        printed = world.mounted['code'][0]
        (log,) = again.glob('*.log')
        self.assertNotIn(printed, log.read_text())
        self.assertIn('[redacted by the installer]', log.read_text())
        self.assertEqual(caught.exception.details['redacted'], {'secret': 1, 'reason': 0})
        self.assertNotIn(printed, json.dumps(caught.exception.details))

    def test_an_application_secret_printed_by_an_act_is_never_kept_and_the_act_is_recorded(self):
        # refutation round 1, phileak-1's class: the act ran, so its record is kept with the secret redacted, counted
        world = ManageWorld(self.tmp, output=f'settings: {SECRET_VALUE}'.encode())
        details = world.run('--command', 'clear-signin-failures', '--username', 'owner', '--reason-file', 'REASON',
                            '--by', 'Ada Lovelace')
        self.assertEqual(details['redacted'], {'secret': 1, 'reason': 0})
        self.assertIn('FINDING: the command printed one', details['summary'])
        self.assertNotIn(SECRET_VALUE, json.dumps(details))
        logs = list(self.tmp.glob('*.log'))
        self.assertEqual(len(logs), 1)
        for path in logs:
            self.assertNotIn(SECRET_VALUE, path.read_text())

    def test_a_disposal_is_refused_while_an_install_or_switch_back_is_in_progress(self):
        for leftover in (install.INCOMING_WEB, 'cpt-studio-web-previous', 'cpt-studio-worker-previous'):
            with self.subTest(leftover=leftover):
                world = ManageWorld(self.tmp, containers=[leftover])
                with self.assertRaisesRegex(install.InstallError, 'in progress'):
                    world.run('--command', 'dispose', '--dispose-step', 'close', '--workspace-id', WORKSPACE,
                              '--reason-file', 'REASON', '--by', 'Ada Lovelace')
                self.assertEqual(world.acts(), [])  # no one-shot, so nothing was told the switch is idle

    def test_a_disposal_is_told_the_switch_is_idle_only_after_the_check_and_runs_with_the_files_volume(self):
        world = ManageWorld(self.tmp, output=f'disposal {PLAN}: 12 rows, 3 files\n'.encode())
        # refutation round 1 (builder D's point): execute reads no reason (the plan's own is used): none is given
        details = world.run('--command', 'dispose', '--dispose-step', 'execute', '--plan-id', PLAN, '--by',
                            'Ada Lovelace', '--approved-by', 'Grace Hopper')
        command, kwargs = world.oneshots[-1]
        self.assertEqual(command, ['manage', 'dispose', '--execute', '--plan', PLAN, '--by', 'Ada Lovelace',
                                   '--approved-by', 'Grace Hopper',
                                   '--authorization-ref', f'{DECLARATION}@{COMMIT}'])
        self.assertIn('CPT_STUDIO_SWITCH_STATE=idle', kwargs['environment'])
        self.assertIn('CPT_STUDIO_PROVIDER_MODE=disabled', kwargs['environment'])
        self.assertNotIn('user', kwargs)  # the application's own uid: the files are its own
        self.assertIn(f'type=volume,src={install.FILES_VOLUME},dst={install.STATE_DIR}', kwargs['mounts'])  # read-write
        self.assertEqual(details['stdout'], f'disposal {PLAN}: 12 rows, 3 files\n')  # ids and counts, in the receipt
        self.assertEqual(details['step'], 'execute')
        # refutation, installer lens A-3c: 0600 in 0700, handed to that uid by the root helper - never readable by
        # another local user - and wiped by it afterwards: a disposal step that reads a reason (plan; close alike)
        world.helpers.clear()
        world.run('--command', 'dispose', '--dispose-step', 'plan', '--workspace-id', WORKSPACE, '--reason-file',
                  'REASON', '--by', 'Ada Lovelace')
        command, kwargs = world.oneshots[-1]
        text, mode, folder = world.mounted['reason']
        self.assertEqual((mode, folder), (0o600, 0o700))
        source = next(mount for mount in kwargs['mounts'] if 'dst=/run/cpt-manage/reason,' in mount)
        path = source.split('src=', 1)[1].split(',', 1)[0]
        self.assertRegex(path, r'^/dev/shm/cpt-studio-manage-[0-9a-f]{32}/reason$')
        self.assertEqual(world.owner.owners[path], (install.APP_UID, install.APP_UID))
        self.assertEqual(world.owner.owners[str(Path(path).parent)], (install.APP_UID, install.APP_UID))
        self.assertEqual([body for body in world.helpers if body in (install.H_RAM_GIVE, install.H_RAM_WIPE)],
                         [install.H_RAM_GIVE, install.H_RAM_WIPE])
        self.assertFalse(Path(path).parent.exists())
        # no other act is ever told the switch is idle
        world.run('--command', 'revoke-operator', '--username', 'ops-agent', '--reason-file', 'REASON', '--by',
                  'Ada Lovelace')
        self.assertNotIn('environment', world.oneshots[-1][1])

    def test_each_dispose_step_has_its_command_line(self):
        world = ManageWorld(self.tmp)
        authority = ['--authorization-ref', f'{DECLARATION}@{COMMIT}']
        steps = {
            ('close', '--workspace-id', WORKSPACE, '--reason-file', 'REASON'):
                ['--close', '--workspace', WORKSPACE, '--reason-file', '/run/cpt-manage/reason', '--by', 'Ada Lovelace',
                 *authority],
            # refutation round 1 (builder D's point): the reason reaches the command exactly where it reads one
            ('plan', '--workspace-id', WORKSPACE, '--reason-file', 'REASON'):
                ['--plan', '--workspace', WORKSPACE, '--reason-file', '/run/cpt-manage/reason', '--by', 'Ada Lovelace',
                 *authority],
            ('plan', '--encounter-id', PLAN, '--reason-file', 'REASON'):
                ['--plan', '--encounter', PLAN, '--reason-file', '/run/cpt-manage/reason', '--by', 'Ada Lovelace',
                 *authority],
            ('ledger',): ['--ledger', '--by', 'Ada Lovelace', *authority],
            ('replay-ledger', '--ledger-file', 'LEDGER'):
                ['--replay-ledger', '/run/cpt-manage/ledger', '--by', 'Ada Lovelace', *authority],
            ('replay-ledger', '--ledger-file', 'LEDGER', '--execute', '--approved-by', 'Grace Hopper'):
                ['--replay-ledger', '/run/cpt-manage/ledger', '--execute', '--approved-by', 'Grace Hopper',
                 '--by', 'Ada Lovelace', *authority],
        }
        modes = {'close': 'executed', 'plan': 'dry run', 'ledger': 'read'}
        for (step, *extra), expected in steps.items():
            with self.subTest(step=step, extra=extra):
                details = world.run('--command', 'dispose', '--dispose-step', step, *extra, '--by', 'Ada Lovelace')
                command, kwargs = world.oneshots[-1]
                self.assertEqual(command, ['manage', 'dispose', *expected])
                self.assertIn('CPT_STUDIO_SWITCH_STATE=idle', kwargs['environment'])
                # refutation, installer lens A-5b: what the step did - a dry run never reads as done
                mode = modes.get(step) or ('executed' if '--execute' in extra else 'dry run')
                self.assertEqual(details['mode'], mode)
                if mode == 'dry run':
                    self.assertIn('dry run, nothing was changed', details['summary'])
                    self.assertNotRegex(details['summary'], r': done|executed')
                else:
                    # the ledger step's summary goes on with where the ledger is kept whole (refutation round 1,
                    # dataloss-1)
                    self.assertIn(f'{step}: {mode}' + ('; the ledger (' if step == 'ledger' else ''), details['summary'])
                    if step != 'ledger':
                        self.assertTrue(details['summary'].endswith(f'{step}: {mode}'), details['summary'])
        # the replayed ledger travelled as a RAM-only file, its digest in the receipt, never its text
        self.assertEqual(world.mounted['ledger'][0], '{"ledger": []}\n')
        self.assertEqual(details['ledger'], {'sha256': hashlib.sha256(b'{"ledger": []}\n').hexdigest(), 'bytes': 15})

    def test_a_replay_that_leaves_an_entry_to_a_person_is_recorded_so_never_done_nor_a_failure(self):
        # Lane 4's contract: --replay-ledger --execute exits 3 when an entry's commit outcome was unknown and nothing
        # else failed; every other non-zero exit is a failure
        said = b'replayed 7 of 8 entries; entry 3f2a0c1e-0000-4000-8000-000000000003 needs a decision\n'
        replay = ('--command', 'dispose', '--dispose-step', 'replay-ledger', '--ledger-file', 'LEDGER', '--by',
                  'Ada Lovelace')
        world = ManageWorld(self.tmp, output=said, exit_code=3)
        details = world.run(*replay, '--execute', '--approved-by', 'Grace Hopper')
        self.assertEqual(install.DISPOSE_DECISION_EXIT, 3)
        self.assertEqual((details['mode'], details['exit']), ("needs a person's decision", 3))
        self.assertEqual(details['stdout'], said.decode())  # the command's ids-only output, in the receipt
        self.assertIn("needs a person's decision", details['summary'])
        self.assertNotRegex(details['summary'], r': done|executed')
        # any other non-zero exit is a failure - with the ids-only output kept in the failure's receipt
        failed = b'replay refused: the ledger MAC did not verify\n'
        for code in (1, 2, 4, 125, 255):
            with self.subTest(code=code):
                world = ManageWorld(self.tmp, output=failed, exit_code=code)
                with self.assertRaisesRegex(install.InstallError, f'failed \\(exit {code}\\)') as caught:
                    world.run(*replay, '--execute', '--approved-by', 'Grace Hopper')
                self.assertEqual(caught.exception.details['stdout'], failed.decode())
                self.assertEqual(caught.exception.details['exit'], code)
        # exit 3 anywhere else - a dry run, a plan's execution - is a failure too
        for extra, step in (((), 'replay-ledger'),):
            world = ManageWorld(self.tmp, exit_code=3)
            with self.assertRaisesRegex(install.InstallError, 'failed'):
                world.run(*replay, *extra)
        world = ManageWorld(self.tmp, exit_code=3)
        with self.assertRaisesRegex(install.InstallError, 'failed'):
            world.run('--command', 'dispose', '--dispose-step', 'execute', '--plan-id', PLAN, '--by', 'Ada Lovelace',
                      '--approved-by', 'Grace Hopper')

    def test_an_export_is_written_into_a_new_folder_that_is_then_root_only(self):
        world = ManageWorld(self.tmp, output=f'exported {WORKSPACE}: 2 documents\n'.encode())
        world.export_files = {'manifest.json': b'{}', 'documents/one/record.json': b'{"x": 1}'}
        details = world.run('--command', 'export-workspace', '--workspace-id', WORKSPACE, '--reason-file', 'REASON',
                            '--by', 'Ada Lovelace')
        command, kwargs = world.oneshots[-1]
        folder = details['export']['folder']
        self.assertRegex(folder, rf'^{install.EXPORTS_DIR}/{WORKSPACE}-\d{{8}}T\d+Z$')
        name = folder.rsplit('/', 1)[1]
        # refutation, installer lens A-5d: --out is a NEW subfolder of the mounted folder, never the mount point,
        # which Lane 4's export_workspace refuses
        self.assertEqual(command, ['manage', 'export_workspace', '--workspace', WORKSPACE, '--out',
                                   f'/run/cpt-export/{name}', '--reason-file', '/run/cpt-manage/reason', '--by',
                                   'Ada Lovelace', '--authorization-ref', f'{DECLARATION}@{COMMIT}'])
        self.assertEqual(details['export']['out'], f'{folder}/{name}')
        self.assertNotIn('environment', kwargs)  # an export is told nothing about the switch
        self.assertIn(f'type=volume,src={install.FILES_VOLUME},dst={install.STATE_DIR},readonly', kwargs['mounts'])
        self.assertIn(f'type=bind,src={folder},dst={install.EXPORT_MOUNT}', kwargs['mounts'])
        self.assertEqual(world.helpers, [install.H_EXPORT_DIR, install.H_RAM_GIVE, install.H_RAM_WIPE,
                                         install.H_SEAL_EXPORT])
        self.assertEqual((details['export']['files'], details['export']['folders'], details['export']['bytes']), (2, 4, 10))
        # everything in it is root's: the folders 0700 and the files 0600; the base folder too
        local = self.tmp / 'var-lib' / 'cpt-studio-exports'
        for path in [local, *local.rglob('*')]:
            self.assertEqual(world.owner.owners.get(str(path)), (0, 0), path)
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o700 if path.is_dir() else 0o600, path)
        self.assertEqual(details['stdout'], f'exported {WORKSPACE}: 2 documents\n')
        self.assertNotIn('record.json', json.dumps(details))  # counted, never named

    def test_an_export_that_fails_is_sealed_root_only_too_and_a_link_in_it_refuses(self):
        world = ManageWorld(self.tmp, exit_code=1)
        world.export_files = {'partial.json': b'{'}
        with self.assertRaisesRegex(install.InstallError, 'failed'):
            world.run('--command', 'export-workspace', '--workspace-id', WORKSPACE, '--reason-file', 'REASON', '--by',
                      'Ada Lovelace')
        self.assertEqual(world.helpers, [install.H_EXPORT_DIR, install.H_RAM_GIVE, install.H_RAM_WIPE,
                                         install.H_SEAL_EXPORT])
        (partial,) = (self.tmp / 'var-lib' / 'cpt-studio-exports').rglob('partial.json')
        self.assertEqual(stat.S_IMODE(os.stat(partial).st_mode), 0o600)
        # a link the command left refuses the seal, and nothing is changed
        folder = self.tmp / 'var-lib' / 'cpt-studio-exports' / 'linked'
        folder.mkdir()
        (folder / 'outside').symlink_to('/etc')
        world2 = ManageWorld(self.tmp)
        with self.assertRaisesRegex(install.InstallError, 'neither a folder nor a regular file'):
            world2.run_helper(install.H_SEAL_EXPORT, {'dir': 'cpt-studio-exports', 'name': 'linked'},
                              mounts=[install.EXPORTS_MOUNT])

    def test_require_password_change_for_every_human_account(self):
        world = ManageWorld(self.tmp)
        world.run('--command', 'require-password-change', '--all-human-accounts', '--reason-file', 'REASON', '--by',
                  'Ada Lovelace')
        # refutation, installer lens A-5c: Lane 2's command names every human account --all
        self.assertEqual(world.acts(), [['manage', 'require_password_change', '--all', '--reason-file',
                                         '/run/cpt-manage/reason', '--by', 'Ada Lovelace']])

    def test_a_failed_act_fails_the_phase_and_a_bad_reason_file_runs_nothing(self):
        world = ManageWorld(self.tmp, exit_code=3)
        with self.assertRaisesRegex(install.InstallError, 'failed \\(exit 3\\)'):
            world.run('--command', 'revoke-operator', '--username', 'ops-agent', '--reason-file', 'REASON', '--by',
                      'Ada Lovelace')
        for reason in (b'', b'   \n', b'\xff\xfe', b'x' * 5000):
            with self.subTest(reason=reason[:8]):
                world = ManageWorld(self.tmp)
                with self.assertRaises(install.InstallError):
                    world.run('--command', 'revoke-operator', '--username', 'ops-agent', '--reason-file', 'REASON',
                              '--by', 'Ada Lovelace', reason=reason)
                self.assertEqual(world.acts(), [])

    def test_the_enrolment_code_lifetime_is_the_settings_one(self):
        self.assertEqual(install.ENROLMENT_CODE_SECONDS, ast.literal_eval(str(settings_number('ENROLMENT_CODE_SECONDS'))))


def settings_number(name):
    """A module-level number of cptstudio/settings.py (simple arithmetic allowed; nothing imported)."""
    for node in ast.parse((APP_ROOT / 'cptstudio' / 'settings.py').read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and any(getattr(target, 'id', None) == name for target in node.targets):
            return eval(compile(ast.Expression(node.value), 'settings', 'eval'), {'__builtins__': {}})  # noqa: S307
    raise LookupError(name)



class CountsFallbackTests(unittest.TestCase):
    """RELEASE-1-SPEC 1.3 (TEC-8 (5)): when install_counts cannot read the counts, its report never sends the operator
    to a restored copy of live; it names the synthetic rehearsal of 6.4."""

    def test_the_fallback_report_names_the_synthetic_rehearsal_and_no_restored_copy(self):
        reports = []
        with mock.patch.object(install, 'app_script', side_effect=install.InstallError('Counting failed (exit 1).')):
            reports.append(install.install_counts('sha256:' + 'a' * 64, b''))
        with mock.patch.object(install, 'app_script', return_value={'size': 'not counted'}):
            reports.append(install.install_counts('sha256:' + 'a' * 64, b''))
        for counted in reports:
            self.assertFalse(counted['counted'])
            self.assertEqual(len(counted['report']), 1)
            said = counted['report'][0]
            self.assertIn('synthetic rehearsal on the test instance (RELEASE-1-SPEC 6.4)', said)
            self.assertIn('report them to the owner as not counted', said)
            self.assertNotIn('restored dump', said)
            self.assertNotRegex(said, r'read them on|before reporting')
        self.assertTrue(reports[0]['report'][0].startswith('the install counts were not read: '))
        self.assertTrue(reports[1]['report'][0].startswith('the install counts did not say what they read: '))
        self.assertNotIn('restored dump', Path(install.__file__).read_text())



LOCK_TIMEOUT_OUTPUT = (b'Applying studio.0017_r1_security...\n'
                       b'psycopg.errors.LockNotAvailable: canceling statement due to lock timeout\n')


class MigrateLockTimeoutTests(TemporaryDirectoryTest):
    """RELEASE-1-SPEC 6.2: the migrate one-shot waits at most 5 s for a table's lock (PGOPTIONS, never the migration
    files the gate reads) and is run again on a lock timeout alone, up to 3 more times."""

    def run_bounded(self, answers):
        calls, pauses = [], []

        def oneshot(image_id, command, env_bytes, **kwargs):
            calls.append((image_id, list(command), env_bytes, kwargs))
            return answers.pop(0)
        with mock.patch.object(install, 'oneshot', oneshot), \
                mock.patch.object(install.time, 'sleep', side_effect=pauses.append):
            done, output, attempts = install.migrate_bounded('sha256:' + 'a' * 64, b'ENV=1\n')
        return done, output, attempts, calls, pauses

    def answer(self, code=0, out=b'', err=b''):
        return SimpleNamespace(returncode=code, stdout=out, stderr=err)

    def test_the_one_shot_carries_a_5_s_lock_timeout_and_runs_once_when_it_succeeds(self):
        done, output, attempts, calls, pauses = self.run_bounded([self.answer(0, b'Applying studio.0017... OK\n')])
        self.assertEqual((done.returncode, attempts, pauses), (0, 1, []))
        image, command, env_bytes, kwargs = calls[0]
        self.assertEqual((command, env_bytes), (['migrate'], b'ENV=1\n'))
        environment = kwargs['environment']
        self.assertEqual(environment[-2:], ['-e', 'PGOPTIONS=-c lock_timeout=5s'])
        self.assertEqual(environment[:-2], install.runtime_env('disabled', ''))  # every provider disabled, as before
        self.assertIn(b'--- migrate attempt 1 (exit 0)', output)

    def test_a_lock_timeout_is_tried_again_and_the_attempts_are_logged(self):
        done, output, attempts, calls, pauses = self.run_bounded([
            self.answer(1, err=LOCK_TIMEOUT_OUTPUT), self.answer(1, err=LOCK_TIMEOUT_OUTPUT), self.answer(0, b'OK\n')])
        self.assertEqual((done.returncode, attempts, len(calls)), (0, 3, 3))
        self.assertEqual(pauses, [install.MIGRATE_RETRY_PAUSE] * 2)
        for number, code in ((1, 1), (2, 1), (3, 0)):
            self.assertIn(f'--- migrate attempt {number} (exit {code})'.encode(), output)

    def test_at_most_three_retries_then_the_failure_stands(self):
        done, output, attempts, calls, pauses = self.run_bounded([self.answer(1, err=LOCK_TIMEOUT_OUTPUT)] * 5)
        self.assertEqual((done.returncode, attempts, len(calls), len(pauses)), (1, 4, 4, 3))

    def test_any_other_failure_is_never_retried(self):
        for said in (b'django.db.utils.ProgrammingError: relation "studio_x" already exists\n',
                     b'django.db.utils.OperationalError: connection refused\n', b''):
            with self.subTest(said=said):
                done, output, attempts, calls, pauses = self.run_bounded([self.answer(1, err=said), self.answer(0)])
                self.assertEqual((done.returncode, attempts, len(calls), pauses), (1, 1, 1, []))

    def test_the_lock_timeout_shapes_postgres_and_psycopg_print(self):
        for said in (b'ERROR:  canceling statement due to lock timeout', b'psycopg.errors.LockNotAvailable',
                     b'SQLSTATE 55P03'):
            self.assertTrue(install.LOCK_TIMEOUT_RE.search(said), said)
        self.assertIsNone(install.LOCK_TIMEOUT_RE.search(b'canceling statement due to statement timeout'))

    def test_a_lock_timeout_set_inside_a_migration_would_be_refused_by_the_gate(self):
        # why it is PGOPTIONS: RunSQL that does anything but set column defaults is not a safe operation
        source = ('from django.db import migrations\n\n\nclass Migration(migrations.Migration):\n'
                  '    dependencies = []\n    operations = [migrations.RunSQL("SET lock_timeout = 5000")]\n')
        self.assertFalse(install.migration_verdict(source)['safe'])

    def test_app_reports_a_lock_that_stayed_taken_and_records_the_attempts(self):
        from test_install_bluegreen import BlueGreenWorld, run_app

        class LockedWorld(BlueGreenWorld):
            def __init__(self, tmp, timeouts):
                super().__init__(tmp)
                self.timeouts = timeouts

            def oneshot(self, image_id, command, env_bytes, **kwargs):
                if list(command) == ['migrate']:
                    self.oneshots.append((image_id, list(command), dict(kwargs)))
                    if self.timeouts:
                        self.timeouts -= 1
                        return SimpleNamespace(returncode=1, stdout=b'', stderr=LOCK_TIMEOUT_OUTPUT)
                return super().oneshot(image_id, command, env_bytes, **kwargs)
        with mock.patch.object(install.time, 'sleep'):
            world = LockedWorld(self.tmp, timeouts=1)
            details, error = run_app(world)
            self.assertIsNone(error, error and str(error))
            self.assertEqual(details['migrate_attempts'], 2)
            log = Path(details['migrate_log']).read_bytes()
            self.assertIn(b'--- migrate attempt 2 (exit 0)', log)
            world = LockedWorld(self.tmp, timeouts=9)
            details, error = run_app(world)
        self.assertIsInstance(error, install.InstallError)
        self.assertIn('a table\'s lock was not free within 5s, 4 times', str(error))
        self.assertEqual(error.details, {'migrate_attempts': 4})
        self.assertEqual([command for _, command, _ in world.oneshots if command == ['migrate']], [['migrate']] * 4)
        self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost'), [])  # nothing switched



INSTALL_MD = Path(__file__).resolve().parent / 'INSTALL.md'


def section(text, heading):
    """The body of the ``## heading`` section of INSTALL.md, up to the next ## heading."""
    start = text.index(f'## {heading}\n')
    following = text.find('\n## ', start + 3)
    return text[start:following if following != -1 else len(text)]


class InstallDocR1Tests(unittest.TestCase):
    """INSTALL.md's release-1 sections: what the operator reads when something is locked, a disposal, a restore."""

    def setUp(self):
        self.text = INSTALL_MD.read_text(encoding='utf-8')

    def test_emergency_access_names_the_act_that_clears_each_locked_state(self):
        body = section(self.text, 'Emergency access (release 1, B8)')
        rows = [line for line in body.splitlines() if line.startswith('| ') and not line.startswith('| the state')
                and not line.startswith('|---')]
        self.assertEqual(len(rows), 7)
        delay, pair, address, forced, member, operator, keys = rows
        self.assertIn('15 minutes at most', delay)
        self.assertIn('--command clear-signin-failures', delay)
        # release 1 integration (Lane 2's B1): one username from one address, and a whole address, each have a way back
        self.assertIn('--address', pair)
        self.assertIn('--command clear-signin-failures --address', address)
        self.assertIn('IPv6 /64', address)
        self.assertIn('claimed in another browser', operator)
        self.assertIn('`/account/`', forced)
        self.assertIn('72 hours', member)
        self.assertIn('a reset in the console', member)
        self.assertIn('--command issue-enrolment', operator)
        self.assertIn('never printed', operator)
        self.assertIn('`/login/recovery`', keys)
        self.assertIn('--command reset-second-factor', keys)
        self.assertIn('voids the recovery codes', keys)
        self.assertIn('--by <person>', body)

    def test_the_ledger_is_replayed_after_a_restore_under_the_same_secret_key(self):
        body = section(self.text, 'Disposal, returns and the ledger (release 1, D1, D2)')
        for said in ('--dispose-step ledger', '--dispose-step replay-ledger', 'MAC-signed list of every',
                     'must keep the same secret key', 'CPT_STUDIO_SWITCH_STATE=idle', '--approved-by',
                     '/var/lib/cpt-studio-exports/'):
            self.assertIn(said, body)
        recovery = section(self.text, 'Recovery notes')
        self.assertIn('.operator-enrolment.json.new', recovery)
        self.assertNotIn('.ops-agent-credentials.json.new', recovery)

    def test_the_rehearsal_is_synthetic_and_the_release_1b_notes_are_recorded(self):
        self.assertIn('synthetic data only (RELEASE-1-SPEC 6.4): live is never restored', ' '.join(self.text.split()))
        self.assertNotIn('rehearsal on a restored copy of live', ' '.join(self.text.split()))
        limits = ' '.join(section(self.text, 'Known limits').split())
        self.assertIn('gunicorn runs no Django system checks, so F1\'s key check, `studio.E101`, would not stop the web '
                      'container', limits)
        for later in ('(A10;', '(A12)', 'malware scan', 'D21, an accepted capability loss'):
            self.assertIn(later, limits)



class RamFilesTests(TemporaryDirectoryTest):
    """Refutation, installer lens A-3c: a ruled act's RAM files are 0600, in a 0700 folder with an unguessable name."""

    def test_private_files_in_a_private_folder_with_an_unguessable_name_wiped_afterwards(self):
        names = set()
        for _ in range(3):
            with install.RamFiles('cpt-studio-manage-') as ram:
                mount = ram.add('reason', b'Ticket 4521.\n', '/run/cpt-manage/reason')
                self.assertRegex(ram.path.name, r'^cpt-studio-manage-[0-9a-f]{32}$')
                self.assertEqual(stat.S_IMODE(os.stat(ram.path).st_mode), 0o700)
                self.assertEqual(stat.S_IMODE(os.stat(ram.path / 'reason').st_mode), 0o600)
                self.assertEqual(mount, f'type=bind,src={ram.path}/reason,dst=/run/cpt-manage/reason,readonly')
                names.add(ram.path.name)
            self.assertFalse(ram.path.exists())
        self.assertEqual(len(names), 3)
        with self.assertRaisesRegex(install.InstallError, 'prefix'):
            install.RamFiles('../etc-')

    def test_a_folder_for_another_uid_is_handed_over_by_the_root_helper_and_wiped_by_it(self):
        world = ManageWorld(self.tmp)
        with mock.patch.object(install, 'run_helper', world.run_helper):
            with install.RamFiles('cpt-studio-manage-', owner=(install.APP_UID, install.APP_UID)) as ram:
                ram.add('reason', b'Ticket 4521.\n', '/run/cpt-manage/reason')
                self.assertEqual(ram.give(), {'given': 1, 'uid': install.APP_UID})
                self.assertIsNone(ram.give())  # once
                with self.assertRaisesRegex(install.InstallError, 'takes no more files'):
                    ram.add('ledger', b'{}', '/run/cpt-manage/ledger')
                for path in (ram.path, ram.path / 'reason'):
                    self.assertEqual(world.owner.owners[str(path)], (install.APP_UID, install.APP_UID))
                self.assertEqual((stat.S_IMODE(os.stat(ram.path).st_mode),
                                  stat.S_IMODE(os.stat(ram.path / 'reason').st_mode)), (0o700, 0o600))
        self.assertEqual(world.helpers, [install.H_RAM_GIVE, install.H_RAM_WIPE])
        self.assertFalse(ram.path.exists())
        # the helper refuses a folder or file that is not the installer user's private one, changing nothing
        folder = Path('/dev/shm') / f'cpt-studio-manage-{"e" * 32}'
        folder.mkdir(mode=0o711)
        try:
            os.chmod(folder, 0o711)
            with mock.patch.object(install, 'run_helper', world.run_helper), \
                    self.assertRaisesRegex(install.InstallError, 'not a 0700 folder'):
                world.run_helper(install.H_RAM_GIVE, {'name': folder.name, 'uid': 1, 'gid': 1, 'from': os.getuid()},
                                 mounts=[install.SHM_MOUNT])
            os.chmod(folder, 0o700)
            (folder / 'reason').write_bytes(b'x')
            os.chmod(folder / 'reason', 0o644)
            with self.assertRaisesRegex(install.InstallError, 'not 0600 files'):
                world.run_helper(install.H_RAM_GIVE, {'name': folder.name, 'uid': 1, 'gid': 1, 'from': os.getuid()},
                                 mounts=[install.SHM_MOUNT])
        finally:
            for path in folder.iterdir():
                path.unlink()
            folder.rmdir()


class ActTimeoutTests(unittest.TestCase):
    """Refutation, installer lens A-3b: an act ends well before the door's ceiling, leaving time for its cleanup."""

    def test_each_act_keeps_its_time_below_the_ceiling_less_the_cleanup(self):
        cases = ((None, 3600, 3300), (None, 600, 600), ('1200', 3600, 900), ('1200', 600, 600), ('700', 600, 400),
                 ('360', 600, 60))
        for ceiling, default, expected in cases:
            with self.subTest(ceiling=ceiling, default=default), \
                    mock.patch.dict(os.environ, {} if ceiling is None else {'RULED_ACT_MAX_SECS': ceiling}, clear=False):
                if ceiling is None:
                    os.environ.pop('RULED_ACT_MAX_SECS', None)
                self.assertEqual(install.act_timeout(default), expected)
        with mock.patch.dict(os.environ, {'RULED_ACT_MAX_SECS': '359'}), \
                self.assertRaisesRegex(install.InstallError, 'Raise RULED_ACT_MAX_SECS'):
            install.act_timeout(600)

    def test_a_disposal_and_an_export_are_given_the_ceiling_less_the_cleanup(self):
        with mock.patch.dict(os.environ, {'RULED_ACT_MAX_SECS': '3600'}):
            tmp = Path(__import__('tempfile').mkdtemp())
            try:
                world = ManageWorld(tmp)
                world.run('--command', 'dispose', '--dispose-step', 'ledger', '--by', 'Ada Lovelace')
                self.assertEqual(world.oneshots[-1][1]['timeout'], 3600 - install.MANAGE_CLEANUP_SECONDS)
                world.run('--command', 'revoke-operator', '--username', 'ops-agent', '--reason-file', 'REASON',
                          '--by', 'Ada Lovelace')
                self.assertEqual(world.oneshots[-1][1]['timeout'], 600)
            finally:
                __import__('shutil').rmtree(tmp)


SIGTERM_CHILD = r'''
import json, sys, time
from pathlib import Path
from unittest import mock
sys.path.insert(0, sys.argv[4])
import install, test_install
import test_install_r1 as r1
work, marker, command = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
(work / 'reason.txt').write_bytes(b'Ticket 4521: the operator lost the key.\n')
world = r1.ManageWorld(work)
real = world.oneshot


def oneshot(image_id, argv, env, **kwargs):
    if argv[:3] == ['manage', 'migrate', '--check']:
        return real(image_id, argv, env, **kwargs)
    ram = [m.split('src=', 1)[1].split(',', 1)[0] for m in kwargs.get('mounts', ()) if 'src=/dev/shm/' in m]
    marker.write_text(json.dumps({'ram': ram, 'timeout': kwargs.get('timeout')}))
    time.sleep(120)  # the act runs; the door's ceiling (timeout -k 15) sends SIGTERM here


args = {'issue-enrolment': ['--command', 'issue-enrolment', '--username', 'platform-operator'],
        'export-workspace': ['--command', 'export-workspace', '--workspace-id', r1.WORKSPACE]}[command]
test_install.guard_host()
try:
    with mock.patch.multiple(install, installed_image=mock.Mock(return_value='sha256:' + 'c' * 64),
                             require_db=mock.Mock(), oneshot=oneshot, inspect=world.inspect, root_file=world.root,
                             run_helper=world.run_helper, app_script=world.app_script,
                             read_protected_env=mock.Mock(return_value=b'CPT_STUDIO_SECRET_KEY=' + b'S' * 48 + b'\n'),
                             check_door=mock.Mock(return_value={'declaration': r1.DECLARATION,
                                                                'declaration_commit': r1.COMMIT}),
                             check_tree=mock.Mock(return_value={'mode': 'exact'})), mock.patch('sys.stdout'):
        code = install.main(['--phase', 'manage', '--revision', r1.REVISION, '--receipts', str(work / 'receipts'),
                             *args, '--reason-file', str(work / 'reason.txt'), '--by', 'Ada Lovelace'])
finally:
    test_install.release_host()
(work / 'helpers.json').write_text(json.dumps([install.helper_name(body) for body in world.helpers]))
sys.exit(code)
'''


class InterruptTests(TemporaryDirectoryTest):
    """Refutation, installer lens A-3a: the door's SIGTERM at its ceiling ran no cleanup - the setup code stayed in
    /dev/shm and no receipt was written. Now SIGTERM and SIGHUP raise where the phase is."""

    def run_child(self, command):
        import signal as signals
        import subprocess
        import time
        script = self.tmp / 'child.py'
        script.write_text(SIGTERM_CHILD)
        work = self.tmp / 'work'
        work.mkdir()
        marker = work / 'marker.json'
        ops = str(Path(install.__file__).resolve().parent)
        child = subprocess.Popen([sys.executable, '-B', str(script), str(work), str(marker), command, ops], cwd=ops,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for _ in range(400):
            if marker.exists() or child.poll() is not None:
                break
            time.sleep(0.05)
        self.assertTrue(marker.exists(), child.communicate(timeout=30)[0][-2000:] if child.poll() is not None else '')
        seen = json.loads(marker.read_text())
        child.send_signal(signals.SIGTERM)
        out, _ = child.communicate(timeout=60)
        return child.returncode, out, seen, work

    def test_a_sigterm_mid_act_wipes_the_setup_code_discards_the_staged_file_and_writes_an_interrupted_receipt(self):
        code, out, seen, work = self.run_child('issue-enrolment')
        self.assertEqual(code, 143, out[-2000:])
        self.assertTrue(seen['ram'])
        for path in seen['ram']:  # the setup code's RAM file and its folder are gone
            self.assertFalse(Path(path).exists(), path)
            self.assertFalse(Path(path).parent.exists(), path)
        self.assertEqual(list((work / 'etc').iterdir()), [])  # the staged enrolment discarded, nothing committed
        (receipt,) = (work / 'receipts').glob('manage-*.json')
        record = json.loads(receipt.read_text())
        self.assertEqual((record['ok'], record['interrupted']), (False, 'SIGTERM'))
        self.assertIn('interrupted by SIGTERM', record['error'])
        self.assertEqual(seen['timeout'], install.act_timeout(600))

    def test_a_sigterm_mid_export_still_wipes_its_ram_folder_and_seals_the_export(self):
        code, out, seen, work = self.run_child('export-workspace')
        self.assertEqual(code, 143, out[-2000:])
        for path in seen['ram']:
            self.assertFalse(Path(path).parent.exists(), path)
        helpers = json.loads((work / 'helpers.json').read_text())
        self.assertEqual(helpers, ['export-dir', 'ram-give', 'ram-wipe', 'seal-export'])
        (receipt,) = (work / 'receipts').glob('manage-*.json')
        self.assertEqual(json.loads(receipt.read_text())['interrupted'], 'SIGTERM')
        self.assertLess(seen['timeout'], install.door_ceiling(os.environ))

    def test_the_handlers_are_put_back_after_main(self):
        import signal as signals
        before = (signals.getsignal(signals.SIGTERM), signals.getsignal(signals.SIGHUP))
        receipts = self.tmp / 'receipts'
        with mock.patch.object(install, 'check_door', return_value={'declaration': 'd.md', 'declaration_commit': 'd' * 40}), \
                mock.patch.object(install, 'check_tree', return_value={'mode': 'exact'}), \
                mock.patch.dict(install.PHASES, {'verify': lambda ctx: {'summary': 'ok'}}), mock.patch('sys.stdout'):
            self.assertEqual(install.main(['--phase', 'verify', '--revision', REVISION, '--receipts', str(receipts)]), 0)
        self.assertEqual((signals.getsignal(signals.SIGTERM), signals.getsignal(signals.SIGHUP)), before)


class ReceiptBeforeJournalTests(TemporaryDirectoryTest):
    """Refutation, rollback lens B-10: a second Ctrl-C while the journal's helper ran, before write_receipt, left a
    finished app with no receipt - which a switch-back reads. The receipt is now written first."""

    def run_main(self, phase_body, helper):
        receipts = self.tmp / 'receipts'
        with mock.patch.multiple(install, check_door=mock.Mock(return_value={'declaration': 'd.md',
                                                                             'declaration_commit': 'd' * 40}),
                                 check_tree=mock.Mock(return_value={'mode': 'exact'}), run_helper=helper,
                                 flush_journal=test_install.REAL_FLUSH_JOURNAL), \
                mock.patch.dict(install.PHASES, {'verify': phase_body}), mock.patch('sys.stdout'):
            try:
                code = install.main(['--phase', 'verify', '--revision', REVISION, '--receipts', str(receipts)])
            except KeyboardInterrupt:
                code = 'KeyboardInterrupt'
        return code, [json.loads(path.read_text()) for path in sorted(receipts.glob('verify-*.json'))]

    def test_an_interrupt_while_the_journal_is_written_keeps_the_finished_phases_receipt(self):
        def finished(ctx):
            install.journal('oneshot', 'migrate', 0)
            return {'summary': 'verified'}

        def helper(body, params, **kwargs):
            assert body is install.H_JOURNAL
            raise KeyboardInterrupt  # the operator's second Ctrl-C, while the journal's helper container runs
        code, records = self.run_main(finished, helper)
        self.assertEqual(code, 0)
        (record,) = records
        self.assertTrue(record['ok'])
        self.assertEqual(record['details'], {'summary': 'verified'})
        self.assertEqual(record['oneshot_log'], {'written': False,
                                                 'why': 'interrupted while it was written (KeyboardInterrupt)'})
        self.assertEqual(list(self.tmp.joinpath('receipts').glob('.*.tmp')), [])

    def test_a_ctrl_c_in_the_phase_is_recorded_and_still_raised(self):
        def stopped(ctx):
            raise KeyboardInterrupt
        code, records = self.run_main(stopped, lambda *a, **k: {'appended': {}, 'pruned': {}})
        self.assertEqual(code, 'KeyboardInterrupt')
        (record,) = records
        self.assertEqual((record['ok'], record['interrupted']), (False, 'SIGINT'))



class MinorRepairTests(TemporaryDirectoryTest):
    """Refutation, installer lens A-7: the five smaller findings."""

    def test_a_command_that_echoes_its_reason_is_kept_with_the_reason_redacted(self):
        # refutation round 1, phileak-1: the act ran, so it is recorded - the reason never reaches its log or receipt
        reason = b'Ticket 4521.\nDr Smith asked to end access after the Jones complaint.\n'
        # the whole reason, or one of its lines (12 characters or more), echoed back
        for echoed in (b'revoked; reason: ' + reason, b'note: Dr Smith asked to end access after the Jones complaint.\n'):
            with self.subTest(echoed=echoed):
                world = ManageWorld(self.tmp, output=lambda command, said=echoed: said)
                details = world.run('--command', 'revoke-operator', '--username', 'ops-agent', '--reason-file',
                                    'REASON', '--by', 'Ada Lovelace', reason=reason)
                self.assertEqual(details['redacted'], {'secret': 0, 'reason': 1})
                self.assertNotIn('Jones', json.dumps(details))
                self.assertTrue(Path(details['log']).exists())
                self.assertFalse([path for path in self.tmp.glob('*.log') if b'Jones' in path.read_bytes()])
        self.assertEqual(install.reason_values(b'Short.\nA longer second line here\n'),
                         ['Short.\nA longer second line here', 'A longer second line here'])

    def test_a_reason_is_limited_by_what_is_read_and_a_proc_file_is_refused(self):
        for path in ('/proc/cpuinfo', '/proc/self/status'):
            with self.subTest(path=path), self.assertRaisesRegex(install.InstallError, 'not an ordinary file|regular'):
                install.read_reason_file(path)
        big = self.tmp / 'big.txt'
        big.write_bytes(b'x' * (install.REASON_LIMIT + 1))
        with self.assertRaisesRegex(install.InstallError, 'at most'):
            install.read_reason_file(str(big))
        exact = self.tmp / 'exact.txt'
        # in words (repair round 2, I2-7: a reason of one word is refused before the act), and exactly the limit
        exact.write_bytes((b'word ' * install.REASON_LIMIT)[:install.REASON_LIMIT - 1] + b'y')
        self.assertEqual(len(install.read_reason_file(str(exact))), install.REASON_LIMIT)
        link = self.tmp / 'link.txt'
        link.symlink_to(exact)
        with self.assertRaisesRegex(install.InstallError, 'cannot be read'):
            install.read_reason_file(str(link))
        with self.assertRaisesRegex(install.InstallError, 'not an ordinary file|regular'):
            install.read_ledger_file('/proc/cpuinfo')

    def test_a_kept_lines_static_file_name_is_a_fixed_token(self):
        line = ('2026-11-24T10:00:01.000000000Z [24/Nov/2026:10:00:01 +0000] 203.0.113.9 "GET /static/'
                'jane-doe-dob-1961-colon-cancer-stage-iii.0123456789ab.css HTTP/1.1" 404 9 1ms - -')
        kept, dropped = install.ids_only_lines('web', line.encode())
        self.assertEqual(dropped, 0)
        self.assertEqual(kept, [line.replace('jane-doe-dob-1961-colon-cancer-stage-iii', 'static-file')])
        self.assertNotIn('jane', kept[0])
        # the content hash and the extension stay; a route word or an id is untouched
        plain = ('2026-11-24T10:00:02.000000000Z [24/Nov/2026:10:00:02 +0000] 203.0.113.9 "GET /api/encounters/'
                 '0f8fad5b-d9cb-469f-a165-70867728950e HTTP/1.1" 200 9 1ms - -')
        self.assertEqual(install.ids_only_lines('web', plain.encode())[0], [plain])

    def test_a_foreign_converter_is_refused_before_the_volume_is_touched(self):
        import test_install_converter as tc
        foreign = tc.converter_container(**{'Config.Labels': {}})
        test = tc.ConverterPhaseTests('test_a_fresh_converter_is_started_sealed_on_its_owned_volume')
        test.tmp = self.tmp
        volumes = []
        with mock.patch.object(install, 'ensure_volume', side_effect=lambda *a: volumes.append(a) or 'created'):
            details, error, calls, helper, kept = test.run_phase(foreign)
        self.assertIn('not a CPT Studio converter container', str(error))
        helper.assert_not_called()  # the volume root was not re-owned


if __name__ == '__main__':
    unittest.main()


class CrossLaneConstantTests(unittest.TestCase):
    """Release 1 integration: two constants the installer holds as copies of another lane's, each held to its source so
    the two can never drift apart unnoticed."""

    APP = Path(__file__).resolve().parents[1]

    def test_the_setup_code_shape_is_the_second_factors_own(self):
        # Lane 2's studio/second_factor.py, read as source (it imports Django): the installer's setup codes must be the
        # only shape its plain_code() reads from a --code-file
        tree = ast.parse((self.APP / 'studio' / 'second_factor.py').read_text(encoding='utf-8'))
        wanted, found = {'CODE_ALPHABET', 'CODE_GROUP', 'SETUP_CODE_GROUPS'}, {}
        for node in tree.body:
            if not isinstance(node, ast.Assign):
                continue
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in wanted:
                    found[target.id] = ast.literal_eval(node.value)
                elif isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple):
                    for name, value in zip(target.elts, node.value.elts):
                        if isinstance(name, ast.Name) and name.id in wanted:
                            found[name.id] = ast.literal_eval(value)
        self.assertEqual(set(found), wanted)
        self.assertEqual((install.CODE_ALPHABET, install.CODE_GROUP, install.SETUP_CODE_GROUPS),
                         (found['CODE_ALPHABET'], found['CODE_GROUP'], found['SETUP_CODE_GROUPS']))
        code = install.new_setup_code()
        groups = code.split('-')
        self.assertEqual((len(groups), {len(group) for group in groups}), (found['SETUP_CODE_GROUPS'], {found['CODE_GROUP']}))
        self.assertTrue(set(code.replace('-', '')) <= set(found['CODE_ALPHABET']))

    def test_the_converter_gets_time_to_finish_its_conversion(self):
        # Lane 5's studio/converter_server.py loads no Django: its MIN_STOP_SECONDS is a running conversion plus the
        # kill of what it started plus a margin, and docker stop must allow at least that
        sys.path.insert(0, str(self.APP))
        try:
            from studio import converter_server
        finally:
            sys.path.remove(str(self.APP))
        self.assertGreaterEqual(install.CONVERTER_STOP_SECONDS, converter_server.MIN_STOP_SECONDS)
