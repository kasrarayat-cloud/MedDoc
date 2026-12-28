"""--phase db-update (ops/INSTALL.md, db-update): the database's container replaced on the same data, put back whenever
the new one is not proved, and --back. No Docker, root helper or network: World stands in for Docker behind the real
install.run, keeps the containers with their restart policies, and writes down by itself every moment at which two
servers could run on the one volume - now, or once the host has started again.

Run from cpt-studio/:  python3 -B -m unittest ops.test_install_db_update -v
"""
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import TemporaryDirectoryTest, guard_host, release_host  # noqa: E402

REVISION, OLDER = 'a' * 40, 'b' * 40  # this installer's revision; the one of the pair that serves
IMAGES = {install.POSTGRES_IMAGE: 'sha256:' + '2' * 64, install.POSTGRES_IMAGE_BEFORE: 'sha256:' + '1' * 64}
NEW, OLD = IMAGES[install.POSTGRES_IMAGE], IMAGES[install.POSTGRES_IMAGE_BEFORE]
DB, PARKED = install.DB_CONTAINER, install.DB_CONTAINER + '-previous'
CHANGES = {'stop', 'rename', 'update', 'run', 'rm', 'start', 'restart', 'kill', 'create', 'volume', 'network', 'cp'}
SECRET = 'synthetic-database-password-0123456789'
LOG = ('2026-12-28 10:18:01.952 UTC [1] LOG:  starting PostgreSQL 17.12 on x86_64-pc-linux-musl, 64-bit\n'
       '2026-12-28 10:18:01.974 UTC [23] LOG:  database system was shut down at 2026-12-28 10:17:59 UTC\n'
       '2026-12-28 10:18:01.997 UTC [24] FATAL:  the database system is starting up\n'
       '2026-12-28 10:18:02.010 UTC [1] LOG:  database system is ready to accept connections\n')


def setUpModule():
    guard_host()


def tearDownModule():
    release_host()


def answers(version, /, **other):
    """What a started server answers: DB_FACTS' values as psql prints them, each table's (rows, those that were there),
    'touched' - each table's rows ever changed or removed, and ever removed - at one read after the other, the beats
    since its start and 'lately', in the last two minutes, and the rest the phase reads."""
    return {'version': version, 'cluster': '7724294174968012828|202406281', 'timeline': '1', 'checksums': '0',
            'rows': {'public.studio_user': (2, 2), 'public.studio_securityevent': (9, 9),
                     'public.dictation_dictation': (4, 4)}, 'touched': [{'public.studio_securityevent': (7, 0)}],
            'settings': dict(install.DB_LOG_SETTINGS), 'beats': ['dictation', 'worker'],
            'lately': ['dictation', 'worker'], 'under_way': [0] * 5,
            'cgroup': {'memory.max': str(install.DB_MEMORY_BYTES), 'memory.swap.max': '0'}, 'log': LOG, 'ready': True,
            'ends': None, 'web': 200, 'psql_says': '', **other}


def flags(argv, name):
    return [argv[i + 1] for i, part in enumerate(argv) if part == name]


class Killed(BaseException):
    """The installer's process is gone: nothing of it runs any more."""


class World:
    """Docker with the database and the web in it. ``old`` and ``new`` are what the server that stands and the one that
    is started answer; ``trouble`` is asked at every docker call and may raise, or give the call's exit code. ``late``:
    a container Docker still makes after its `docker run` was cut off - (at which call it stands, from which on its name
    is taken, whether it runs then). ``taken``: how many starts find the database's port taken."""

    def __init__(self, tmp, *, runs=install.POSTGRES_IMAGE_BEFORE, old=None, new=None, web=True):
        self.tmp, self.calls, self.violations, self.kept, self.since, self.now = tmp, [], [], [], [], 0.0
        self.late, self.taken, self.phase = None, 0, True
        self.images = {reference: {'Id': image, 'Config': {'Env': [
            'PG_MAJOR=17', f'PG_VERSION={reference.split(":")[1].split("-")[0]}', 'PGDATA=/var/lib/postgresql/data']}}
            for reference, image in IMAGES.items()}
        self.old = answers('170011' if runs == install.POSTGRES_IMAGE_BEFORE else '170012', **(old or {}))
        self.new = answers('170012' if runs == install.POSTGRES_IMAGE_BEFORE else '170011', **(new or {}))
        self.containers, self.trouble = {}, lambda args: None
        self.create(install.db_args(runs), 'old-1' * 13, self.old)
        self.calls.clear()
        self.violations.clear()
        if web:
            self.containers[install.SERVICES['web']] = {
                'Id': 'web-1', 'Image': 'sha256:' + 'c' * 64, 'State': {'Running': True},
                'Config': {'Labels': {install.LABEL: '1', install.ROLE_LABEL: 'web', install.REVISION_LABEL: OLDER}},
                'HostConfig': {'PortBindings': {'8000/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '9150'}]},
                               'RestartPolicy': {'Name': 'unless-stopped'}}}

    # --- docker ---

    def run(self, argv, *, input=None, **_):
        if argv[0] != install.DOCKER:
            raise AssertionError(f'a test tried to run {argv[:3]}')
        args = tuple(argv[1:])
        self.calls.append(args)
        if self.late and len(self.calls) >= self.late[0]:
            running, self.late = self.late[2], None
            if DB not in self.containers:  # nobody has got the name first
                self.create(install.db_args(), 'new-1' * 13, self.new, running=running)
                self.look()
        code = self.trouble(args)
        if code:
            return subprocess.CompletedProcess(argv, code, b'', b'made-up trouble')
        code, out, err = getattr(self, f'do_{args[0]}')(args, input)
        self.look()
        return subprocess.CompletedProcess(argv, code, out.encode(), err.encode())

    def find(self, name):
        return next((each for key, each in self.containers.items() if name in (key, each['Id'])), None)

    def on_the_volume(self):
        return {name: each for name, each in self.containers.items()
                if install.DB_VOLUME in [mount['Name'] for mount in each.get('Mounts', [])]}

    def look(self):
        """At most one server runs on the volume, and at most one would after the host has started again."""
        for what, on in (('run', lambda each: each['State']['Running']),
                         ('run after a restart of the host', lambda each: self.comes_again(each))):
            names = [name for name, each in self.on_the_volume().items() if on(each)]
            if len(names) > 1:
                self.violations.append(f'{names} {what} on one volume after {self.calls[-1][:4]}')
        if self.phase and DB in self.containers and self.containers[DB]['HostConfig']['RestartPolicy']['Name'] == 'no':
            self.violations.append(f'{DB} would stay down with the host after {self.calls[-1][:4]}')

    @staticmethod
    def comes_again(container):
        return container['HostConfig']['RestartPolicy']['Name'] != 'no' and not container['by_hand']

    def create(self, argv, container_id, server, *, running=True):
        """A container as Docker makes it of db_args' arguments, running, or made and never started."""
        _, host_port, _ = flags(argv, '-p')[0].split(':')
        mount = dict(part.split('=') for part in flags(argv, '--mount')[0].split(','))
        image = argv[argv.index('/dev/stdin') + 1]
        name = flags(argv, '--name')[0]
        others = {key for key, each in self.on_the_volume().items()
                  if each['State']['Running'] or self.comes_again(each)}
        if others and running:
            self.violations.append(f'{name} was started beside {others}')
        self.containers[name] = {
            'Id': container_id, 'Image': IMAGES.get(image, image), 'RestartCount': 0, 'by_hand': False,
            'server': server,
            'State': {'Running': True, 'ExitCode': 0, 'OOMKilled': False, 'StartedAt': f'{container_id[:5]} began'},
            'Config': {'Labels': dict(part.split('=') for part in flags(argv, '--label'))},
            'NetworkSettings': {'Networks': {flags(argv, '--network')[0]: {}}},
            'HostConfig': {'PortBindings': {'5432/tcp': [{'HostIp': '127.0.0.1', 'HostPort': host_port}]},
                           'RestartPolicy': {'Name': flags(argv, '--restart')[0]}, 'CapDrop': flags(argv, '--cap-drop'),
                           'Memory': install.docker_bytes(flags(argv, '--memory')[0]),
                           'MemorySwap': int(flags(argv, '--memory-swap')[0]),
                           'ShmSize': install.docker_bytes(flags(argv, '--shm-size')[0]),
                           'Ulimits': [{'Name': 'core', 'Soft': 0, 'Hard': 0}] if 'core=0' in argv else []},
            'Mounts': [{'Type': mount['type'], 'Name': mount['src'], 'Destination': mount['dst']}]}
        if server['ends'] is not None or not running:
            self.containers[name]['State'].update(Running=False, ExitCode=server['ends'] or 0)
        self.containers[name]['by_hand'] = not running  # one never started does not come up with the host either

    def do_image(self, args, _):
        found = self.images.get(args[2])
        return (0, json.dumps([found]), '') if found else (1, '', f'Error: No such image: {args[2]}')

    def do_container(self, args, _):
        found = self.find(args[2])
        return ((0, json.dumps([{key: value for key, value in found.items() if key != 'server'}]), '') if found
                else (1, '', f'Error: No such container: {args[2]}'))

    def do_ps(self, args, _):
        assert args[1:] == ('--filter', f'volume={install.DB_VOLUME}', '--format', '{{.Names}}'), args
        return 0, ''.join(f'{name}\n' for name, each in self.on_the_volume().items() if each['State']['Running']), ''

    def do_logs(self, args, _):
        found = self.find(args[-1])
        lines = found['server']['log'].splitlines()
        return 0, '', ''.join(('2026-12-28T10:18:01.952000000Z ' if '--timestamps' in args else '') + line + '\n'
                              for line in lines)

    def do_stop(self, args, _):
        assert args[1:-1] in (('--time', '60'), ()), args  # without it the container's own limit, the same
        found = self.find(args[-1])
        if found is None:
            return 1, '', 'Error: No such container'
        if found['State']['Running']:
            found['State'].update(Running=False, ExitCode=found['server'].get('stops_with', 0))
        found['by_hand'], self.now = True, self.now + 1
        return 0, args[-1], ''

    def do_rename(self, args, _):
        was = next(name for name, each in self.containers.items() if args[1] in (name, each['Id']))
        if args[2] in self.containers or args[2] == DB and self.late and len(self.calls) >= self.late[1]:
            return 1, '', 'Error: Conflict. The container name is already in use'
        self.containers[args[2]] = self.containers.pop(was)
        return 0, '', ''

    def do_update(self, args, _):
        assert args[1] == '--restart', args
        self.find(args[3])['HostConfig']['RestartPolicy']['Name'] = args[2]
        return 0, '', ''

    def do_run(self, args, given):
        assert args[1] == '-d' and given == f'POSTGRES_PASSWORD={SECRET}\n'.encode(), args
        if DB in self.containers:
            return 125, '', 'Error: Conflict. The container name is already in use'
        self.create(args, 'new-1' * 13, self.new, running=not self.taken)
        self.now += 0.5
        if self.taken:
            return 125, '', self.port_is_taken(self.containers[DB])
        return 0, 'new-1' * 13, ''

    def port_is_taken(self, container):
        self.taken -= 1
        container['NetworkSettings']['Networks'] = {}  # as Docker 29.1.3 leaves it
        return 'Error response from daemon: driver failed programming external connectivity: port is already allocated'

    def do_network(self, args, _):
        assert args[1:3] == ('connect', install.NETWORK), args
        self.find(args[3])['NetworkSettings']['Networks'] = {install.NETWORK: {}}
        return 0, '', ''

    def do_start(self, args, _):
        found = self.find(args[1])
        others = {name for name, each in self.on_the_volume().items() if each is not found}
        if others:
            self.violations.append(f'{args[1][:12]} was started beside {others}')
        if self.taken and not found['State']['Running']:
            return 1, '', self.port_is_taken(found)
        found['State'].update(Running=True, ExitCode=0)
        found['by_hand'], self.now = False, self.now + 0.25
        return 0, '', ''

    def do_rm(self, args, _):
        found, name = self.find(args[-1]), next(key for key, each in self.containers.items() if args[-1] in (
            key, each['Id']))
        assert set(args[1:-1]) <= {'--force'}, args  # never -v: a volume is not this phase's to remove
        if found['State']['Running'] and '--force' not in args:
            return 1, '', 'Error: cannot remove a running container'
        if found['State']['Running']:
            self.violations.append(f'{name} was killed, not stopped')
        del self.containers[name]
        return 0, '', ''

    def do_exec(self, args, given):
        args = args[1:] if args[1] != '-i' else args[2:]
        found = self.find(args[0])
        if found is None or not found['State']['Running']:
            return 1, '', 'Error: container is not running'
        server = found['server']
        if args[1] == 'pg_isready':
            return (0 if self.next_of(server, 'ready') else 2), '', ''
        if args[1] == 'sh':
            return 0, ''.join(f'{name}={value}\n' for name, value in server['cgroup'].items()), ''
        assert args[1] == 'psql' and install.DB_USER in args, args
        lines = list(self.psql(server, flags(args, '-c'), given))
        return server.get('psql_ends', 0), ''.join(f'{line}\n' for line in lines), server['psql_says']

    @staticmethod
    def next_of(server, name):
        """``server``'s answer to this ask: of a list one after the other, the last of them from then on."""
        if isinstance(server[name], list):
            answer, *later = server[name]
            server[name] = later or [answer]
            return answer
        return server[name]

    def psql(self, server, statements, script):
        if script:
            self.since.append(re.search(r"'(\d+)', nspname", script.decode()).group(1))
            yield from (f'{name}|{server[name]}' for name in ('version', 'cluster', 'timeline', 'checksums'))
            yield from (f'rows {table}|{rows}|{old}' for table, (rows, old) in server['rows'].items())
        elif statements == ['SELECT pg_snapshot_xmin(pg_current_snapshot())']:
            yield 983 if server is self.old else 1024
        elif statements == [install.DB_TOUCHED]:
            yield from (f'{table}|{changed}|{removed}'
                        for table, (changed, removed) in self.next_of(server, 'touched').items())
        elif statements == list(install.DB_UNDER_WAY.values()):
            yield from server['under_way']
        elif statements[0].startswith('SHOW '):
            yield from (server['settings'][statement[5:]] for statement in statements)
        else:
            yield from server[{install.DB_BEATS % "now() - interval '2 minutes'": 'lately',
                               install.DB_BEATS % 'pg_postmaster_start_time()': 'beats'}[statements[0]]]

    # --- beside docker ---

    def probe(self, scheme, host, path, *, port, connect_ip, **_):
        assert (scheme, host, path, port, connect_ip) == ('http', install.DOMAIN, '/health/', 9150, '127.0.0.1')
        database = self.containers.get(DB)
        serves = (database is not None and database['State']['Running']
                  and install.NETWORK in database['NetworkSettings']['Networks']
                  and self.next_of(database['server'], 'web') == 200)
        return {'status': 200 if serves else 503, 'error': None, 'json': {
            'status': 'ok' if serves else 'degraded', 'service': 'cpt-studio', 'data_mode': 'synthetic-only',
            'database': 'ok' if serves else 'unavailable', 'release': OLDER}}

    def sleep(self, seconds):
        self.now += seconds

    def write_root_log(self, name, data):
        self.kept.append((name, data.decode(), len(self.calls)))
        return {'sha256': install.sha256(data)}

    def update(self, back=None, **patches):
        """The real phase in this world: (its details, None), or (None, the InstallError)."""
        receipts = Path(tempfile.mkdtemp(dir=self.tmp))
        ctx = install.Context(SimpleNamespace(phase='db-update', revision=REVISION, receipts=str(receipts), back=back),
                              receipts)
        given = {'read_protected_env': mock.Mock(return_value=f'POSTGRES_PASSWORD={SECRET}\n'.encode()),
                 'write_root_log': self.write_root_log, 'probe': self.probe, **patches}
        with mock.patch.object(subprocess, 'run', self.run), mock.patch.multiple(install, **given), \
                mock.patch.multiple(install.time, sleep=self.sleep, monotonic=lambda: self.now):
            try:
                return install.phase_db_update(ctx), None
            except install.InstallError as error:
                return None, error
            except Killed:
                return None, None

    def changes(self):
        return [args for args in self.calls if args[0] in CHANGES]


class DbUpdateTest(TemporaryDirectoryTest):
    def serves(self, world, container_id, image):
        """One database stands, runs under its own name on ``image``, and is the one Docker starts again."""
        self.assertEqual(world.violations, [])
        self.assertEqual(list(world.on_the_volume()), [DB])
        found = world.containers[DB]
        self.assertEqual((found['Id'][:5], found['Image'], found['State']['Running'], found['RestartCount']),
                         (container_id, image, True, 0))
        self.assertTrue(world.comes_again(found))


class GoodWayTests(DbUpdateTest):
    def test_the_container_is_replaced_on_the_same_volume_and_the_old_one_removed_once_the_new_one_is_proved(self):
        world = World(self.tmp)
        details, error = world.update()
        self.assertIsNone(error, error)
        self.serves(world, 'new-1', NEW)
        # the order: the old one out of the way before the new one starts, and gone only at the end
        self.assertEqual([args[:3] for args in world.changes()], [
            ('stop', '--time', '60'), ('rename', DB, PARKED), ('update', '--restart', 'no'), ('run', '-d', '--name'),
            ('rm', 'old-1' * 13)])
        self.assertEqual(world.calls[-1], ('rm', 'old-1' * 13))
        self.assertEqual((details['state'], details['from']['version'], details['to']['version']),
                         ('replaced', [17, 11], [17, 12]))
        self.assertEqual((details['to']['container'], details['to']['started_at']), ('new-1' * 13, 'new-1 began'))
        # both times the rows older than what was the oldest transaction still open at the first look
        self.assertEqual(world.since, ['983', '983'])
        self.assertEqual(details['before']['rows'], details['after']['rows'])
        self.assertIn('3 tables as before', details['summary'])
        self.assertNotIn(SECRET, json.dumps(details) + repr(world.calls))

    def test_the_receipt_says_how_long_the_site_had_no_database(self):
        world = World(self.tmp)
        waited = iter([2, 2, 2])  # three answers of a server that is still starting, 0.2 s after each
        world.trouble = lambda args: (next(waited, None) if world.containers[DB]['Id'][:3] == 'new'
                                      and 'pg_isready' in args else None) if DB in world.containers else None
        details, error = world.update()
        self.assertIsNone(error, error)
        self.assertEqual(details['away_seconds'], 2.1)  # the stop 1.0, the start 0.5, the waits 0.6
        self.assertIn('away for 2.1 s', details['summary'])

    def test_its_log_is_kept_ids_only_before_anything_changes(self):
        world = World(self.tmp, old={'log': LOG + '2026-12-28 10:19:00.000 UTC [31] ERROR:  invalid input: "a name"\n'})
        details, error = world.update()
        self.assertIsNone(error, error)
        (name, kept, at), = world.kept
        self.assertRegex(name, r'^db-unlabelled-\d{8}T\d{6}Z\.log$')
        self.assertIn('ready to accept connections', kept)
        self.assertNotIn('a name', kept)
        self.assertEqual([args for args in world.calls[:at] if args[0] in CHANGES], [])
        self.assertEqual((details['log']['kept'], details['log']['dropped']), (4, 1))

    def test_run_again_it_says_present_and_changes_nothing(self):
        world = World(self.tmp)
        world.update()
        world.calls.clear()
        details, error = world.update()
        self.assertIsNone(error, error)
        self.assertEqual((details['state'], world.changes()), ('present', []))
        self.assertEqual([details[name] for name in ('container', 'image', 'started_at')],
                         ['new-1' * 13, NEW, 'new-1 began'])
        self.serves(world, 'new-1', NEW)

    def test_the_same_version_built_anew_is_taken_and_so_is_an_older_one_than_the_image_before(self):
        for version in ('170012', '170009'):
            with self.subTest(version):
                world = World(self.tmp, old={'version': version})
                world.containers[DB]['Image'] = 'sha256:' + '7' * 64  # an image this installer does not name
                details, error = world.update()
                self.assertIsNone(error, error)
                self.serves(world, 'new-1', NEW)

    def test_what_the_site_adds_changes_and_removes_all_the_while_is_no_difference(self):
        world = World(self.tmp, new={
            'rows': {'public.studio_user': (2, 1),  # one of the two was changed
                     'public.studio_securityevent': (12, 9),  # three are new
                     'public.dictation_dictation': (3, 2)},  # two were removed, and one is new
            # the server counts what a connection did up to 10 s later: here at the first ask, and at the sixth
            'touched': [{}, *[{'public.dictation_dictation': (2, 2)}] * 5,
                        {'public.dictation_dictation': (2, 2), 'public.studio_user': (40, 0)}]})
        details, error = world.update()
        self.assertIsNone(error, error)
        self.serves(world, 'new-1', NEW)
        # its rows are those of the one look: somebody at work goes on changing others, which no later count is held to
        self.assertEqual((details['after']['rows'], len(world.since)), (
            {'public.studio_user': 2, 'public.studio_securityevent': 12, 'public.dictation_dictation': 3}, 2))
        self.assertEqual(details['after']['touched']['public.studio_user'], [40, 0])
        _, error = World(self.tmp, new={'touched': [{}]}).update()  # a count that began anew, and no row missing
        self.assertIsNone(error, error)

    def test_a_host_with_the_database_alone_has_no_web_and_no_worker_to_wait_for(self):
        world = World(self.tmp, web=False, old={'lately': []}, new={'beats': []})
        details, error = world.update()
        self.assertIsNone(error, error)
        self.serves(world, 'new-1', NEW)
        self.assertEqual(details['beating'], [])
        self.assertIn('3 tables as before, no web and no worker to ask; away for', details['summary'])

    def test_a_web_that_answers_only_after_a_while_and_a_loop_that_beats_only_then_are_waited_for(self):
        world, reads = World(self.tmp, new={'web': [503, 503, 503, 200]}), iter([['dictation'], []])
        plain = world.psql
        world.psql = lambda server, statements, script: (
            next(reads, ['dictation', 'worker']) if statements and 'pg_postmaster_start_time' in statements[0]
            else plain(server, statements, script))
        details, error = world.update()
        self.assertIsNone(error, error)
        self.assertIn('the web answers and the worker beats', details['summary'])
        self.assertIsNone(next(reads, None))

    def test_what_the_database_held_is_kept_beside_the_receipts_before_anything_changes(self):
        world, kept = World(self.tmp), []
        world.trouble = lambda args: kept.extend(self.tmp.rglob('db-update-*-before.log')) if args[0] == 'stop' else None
        details, error = world.update()
        self.assertIsNone(error, error)
        self.assertEqual([str(path) for path in kept], [details['before_kept']])
        self.assertEqual(json.loads(kept[0].read_text())['rows'], details['before']['rows'])


class RefusalTests(DbUpdateTest):
    """Every reason that can be found is found before anything changes."""

    def refused(self, world, said, back=None, **patches):
        before = json.dumps(world.containers, sort_keys=True)
        details, error = world.update(back=back, **patches)
        self.assertIsNotNone(error, f'it went on: {details}')
        self.assertIn(said, str(error))
        self.assertEqual(world.changes(), [])
        self.assertEqual(json.dumps(world.containers, sort_keys=True), before)

    def test_no_image_no_container_or_one_that_is_not_ours_does_not_run_or_does_not_answer(self):
        world = World(self.tmp)
        del world.images[install.POSTGRES_IMAGE]
        self.refused(world, f'docker pull {install.POSTGRES_IMAGE}. Nothing was changed')
        world = World(self.tmp)
        del world.containers[DB]
        self.refused(world, 'is not present; run --phase db first')
        for path, value, said in ((('Config', 'Labels'), {}, 'is not present; run --phase db first'),
                                  (('State', 'Running'), False, 'is not running'),
                                  (('server', 'ready'), False, 'did not become ready')):
            with self.subTest(said=said, path=path):
                world = World(self.tmp)
                world.containers[DB][path[0]][path[1]] = value
                self.refused(world, said)

    def test_a_container_that_differs_in_more_than_its_image(self):
        for path, value, said in (
                (('HostConfig', 'PortBindings'), {}, 'is not published on 127.0.0.1 only'),
                (('HostConfig', 'CapDrop'), [], 'does not drop every capability'),
                (('HostConfig', 'RestartPolicy'), {'Name': 'no'}, 'has another restart policy')):
            with self.subTest(said):
                world = World(self.tmp)
                world.containers[DB][path[0]][path[1]] = value
                self.refused(world, said)

    def test_its_memory_limits_do_not_hold_it_up_since_the_new_one_gets_its_own(self):
        world = World(self.tmp)
        world.containers[DB]['HostConfig'].update(Memory=0, MemorySwap=-1)
        details, error = world.update()
        self.assertIsNone(error, error)
        self.assertEqual(world.containers[DB]['HostConfig']['Memory'], install.DB_MEMORY_BYTES)

    def test_data_that_does_not_stand_where_the_new_image_looks_for_it(self):
        # an image that found no database there would make an empty one
        said = f'its data does not stand on {install.DB_VOLUME} at /var/lib/postgresql/data'
        for mount in ({'Name': install.DB_VOLUME, 'Destination': '/var/lib/postgresql'},
                      {'Name': 'another', 'Destination': '/var/lib/postgresql/data'}):
            with self.subTest(mount):
                world = World(self.tmp)
                world.containers[DB]['Mounts'][0].update(mount)
                self.refused(world, said)
        world = World(self.tmp)
        world.images[install.POSTGRES_IMAGE]['Config']['Env'][-1] = 'PGDATA=/var/lib/postgresql/18/docker'
        self.refused(world, said)

    def test_another_container_that_runs_on_the_volume_and_an_answer_that_names_nobody(self):
        world = World(self.tmp)
        world.containers['somebody'] = {'Id': 'x', 'State': {'Running': True}, 'by_hand': False,
                                        'HostConfig': {'RestartPolicy': {'Name': 'no'}},
                                        'Mounts': [{'Name': install.DB_VOLUME, 'Destination': '/backup'}]}
        self.refused(world, 'is held by')
        world = World(self.tmp)
        world.do_ps = lambda args, given: (0, '', '')
        self.refused(world, 'is held by []')

    def test_a_server_of_another_major_or_a_newer_one(self):
        for version, said in (('160014', 'runs PostgreSQL 16.14'), ('180001', 'runs PostgreSQL 18.1'),
                              ('170013', 'runs PostgreSQL 17.13')):
            with self.subTest(version):
                world = World(self.tmp, old={'version': version})
                self.refused(world, said + ': only an image of the same major that is no older may take over its '
                                           'data, and this one is PostgreSQL 17.12')

    def test_a_container_left_from_a_run_that_was_cut_off(self):
        world = World(self.tmp)
        world.containers[PARKED] = {'Id': 'left', 'State': {'Running': False}}
        self.refused(world, f'{PARKED} is left from a run that was cut off')

    def test_a_web_that_does_not_answer_already(self):
        world = World(self.tmp, old={'web': 503})
        self.refused(world, "does not answer now ({'status': 503")

    def test_a_worker_that_is_silent_already(self):
        # nobody could tell afterwards whether it works on the new server
        for lately, silent in (([], 'dictation, worker'), (['worker'], 'dictation'), (['dictation'], 'worker')):
            with self.subTest(silent):
                self.refused(World(self.tmp, old={'lately': lately}),
                             f'{install.SERVICES["worker"]} has written no beat of {silent} for two minutes')
        world = World(self.tmp, old={'lately': []})
        world.containers[install.SERVICES['worker']] = world.containers.pop(install.SERVICES['web'])  # a worker alone
        self.refused(world, 'has written no beat of dictation, worker for two minutes')

    def test_each_thing_under_way_that_would_lose_its_connection(self):
        for index, name in enumerate(install.DB_UNDER_WAY):
            with self.subTest(name):
                world = World(self.tmp, old={'under_way': [2 if each == index else 0 for each in range(5)]})
                self.refused(world, f'Something is under way that would lose its connection: 2 {name}. Nothing was')

    def test_what_is_under_way_is_read_last_right_before_the_stop(self):
        world = World(self.tmp)
        world.update()
        stop = next(index for index, args in enumerate(world.calls) if args[0] == 'stop')
        self.assertEqual(flags(world.calls[stop - 1], '-c'), list(install.DB_UNDER_WAY.values()))

    def test_a_read_that_warns_a_log_that_cannot_be_kept_and_a_secrets_file_that_cannot_be_read(self):
        world = World(self.tmp, old={'psql_says': 'WARNING:  database "cptstudio" has a collation version mismatch'})
        self.refused(world, 'A read of the database failed or warned (psql exit 0)')
        self.refused(World(self.tmp, old={'psql_ends': 3}), 'A read of the database failed or warned (psql exit 3)')
        world = World(self.tmp)
        self.refused(world, 'log copy did not read back', write_root_log=mock.Mock(return_value={'sha256': 'x'}))
        world = World(self.tmp)
        self.refused(world, 'no secrets', read_protected_env=mock.Mock(side_effect=install.InstallError('no secrets')))


class PutBackTests(DbUpdateTest):
    """Whatever speaks against the new one, the old one serves again by itself and the phase has failed."""

    def put_back(self, world, said, *, started=True):
        details, error = world.update()
        self.assertIsNotNone(error, 'it did not fail')
        self.assertIn(said, str(error))
        self.assertRegex(str(error), r'\. PostgreSQL 17\.11 serves again on the same data; away for [\d.]+ s in all; '
                                     r'the web answers\.$')
        self.serves(world, 'old-1', OLD)
        self.assertEqual('run' in [args[0] for args in world.calls], started)
        self.assertGreater(error.details['away_seconds'], 0)
        self.assertNotIn(SECRET, json.dumps(error.details) + repr(world.calls) + str(error))
        return error

    def test_an_old_one_that_had_to_be_killed_is_started_again_and_the_new_one_never_was(self):
        world = World(self.tmp, old={'stops_with': 137})
        self.put_back(world, f'{DB} did not stop cleanly (exit 137; 137 is killed, after 60 s)', started=False)
        self.assertNotIn('rename', [args[0] for args in world.calls])

    def test_a_step_on_the_way_that_docker_refuses(self):
        for verb, said, started in (('stop', 'docker stop', False), ('rename', 'docker rename', False),
                                    ('update', 'docker update', False), ('run', 'docker run', True)):
            with self.subTest(verb):
                world, refused = World(self.tmp), iter([125])
                world.trouble = lambda args: next(refused, None) if args[0] == verb else None
                error = self.put_back(world, said, started=started)
                self.assertEqual(error.output, b'' if verb == 'run' else b'made-up trouble')

    def test_a_docker_that_gives_no_answer_in_time_though_it_does_what_it_was_told(self):
        for verb in ('stop', 'rename', 'run'):
            with self.subTest(verb):
                world, first = World(self.tmp), iter([True])

                def trouble(args):
                    if args[0] == verb and next(first, False):
                        getattr(world, f'do_{verb}')(args, f'POSTGRES_PASSWORD={SECRET}\n'.encode())
                        raise subprocess.TimeoutExpired(args, 60)
                world.trouble = trouble
                self.put_back(world, f'docker {verb}', started=verb == 'run')

    def test_a_container_that_came_onto_the_volume_meanwhile(self):
        world, held = World(self.tmp), iter(['', 'somebody\n', ''])
        plain = world.do_ps
        world.do_ps = lambda args, given: (0, next(held) or plain(args, given)[1], '')
        self.put_back(world, f'somebody still runs on the volume {install.DB_VOLUME}: no server was started on it',
                      started=False)
        # one that stays keeps the old one down as well: never two on one volume
        world, held = World(self.tmp), iter([''])
        plain = world.do_ps
        world.do_ps = lambda args, given: (0, plain(args, given)[1] if next(held, None) == '' else 'somebody\n', '')
        _, error = world.update()
        self.assertIn('And PostgreSQL 17.11 could not be put back (somebody still runs on the volume', str(error))
        self.assertEqual({'run', 'start'} & {args[0] for args in world.calls}, set())

    def test_an_old_one_that_somebody_started_again_after_its_stop(self):
        world, first = World(self.tmp), iter([True])
        plain = world.do_stop

        def stop(args, given):
            answer = plain(args, given)
            if next(first, False):
                world.containers[DB]['State']['Running'] = True
            return answer
        world.do_stop = stop
        self.put_back(world, f'{PARKED} still runs on the volume', started=False)

    def test_a_new_one_that_ends_by_itself_is_given_up_at_once_and_one_that_never_answers_after_a_minute(self):
        why = '2026-12-28 10:18:01.952 GMT [1] FATAL:  unrecognized configuration parameter "no_such_setting"\n'
        world = World(self.tmp, new={'ends': 1, 'log': why})
        error = self.put_back(world, f'{DB} ended by itself after its start.')
        self.assertLess(error.details['away_seconds'], 5)
        kept, = self.tmp.rglob('db-update-*-new-database.log')  # it is gone by now: this is what is left to go by
        self.assertIn('FATAL:  unrecognized configuration parameter "..."\n', kept.read_text())
        world = World(self.tmp, new={'ready': False})
        error = self.put_back(world, f'{DB} did not answer after its start')
        self.assertGreater(error.details['away_seconds'], 60)

    def test_a_web_that_does_not_come_back_and_a_loop_of_the_worker_that_does_not_beat(self):
        self.put_back(World(self.tmp, new={'web': 503}), 'does not answer on the new server')
        for beats, silent in ((['worker'], 'dictation'), (['dictation'], 'worker'), ([], 'dictation, worker')):
            with self.subTest(silent):
                world = World(self.tmp, new={'beats': beats})
                error = self.put_back(world, f'no beat of {silent} in 120 reads, one a second')
                self.assertGreater(world.now, 120)
                self.assertLess(error.details['away_seconds'], 5)  # it had a database while the new one was watched

    def test_what_the_web_answers_on_the_old_one_is_said_as_it_is_and_the_old_one_is_waited_for(self):
        world = World(self.tmp, old={'web': [200, 503]}, new={'web': 503})
        _, error = world.update()
        self.assertIn('PostgreSQL 17.11 serves again on the same data; away for ', str(error))
        self.assertTrue(str(error).endswith('; the web does not answer yet.'), error)
        self.assertIs(error.details['web_answers'], False)
        world = World(self.tmp, old={'ready': [True, False, False, True]}, new={'web': 503})
        self.put_back(world, 'does not answer on the new server')
        started = world.calls.index(('start', 'old-1' * 13))
        self.assertEqual(['pg_isready' in args for args in world.calls[started:]].count(True), 3)

    def test_each_fact_that_differs(self):
        rows, settings, cgroup = (answers('170012')[name] for name in ('rows', 'settings', 'cgroup'))
        users, events = 'public.studio_user', 'public.studio_securityevent'
        for new, said in (
                ({'version': '170011'}, 'its version reads [17, 11], not [17, 12]'),
                ({'cluster': '1|202406281'}, "its cluster reads ['1', '202406281']"),
                ({'timeline': '2'}, "its timeline reads ['2'], not ['1']"),
                ({'checksums': '1'}, "its checksums reads ['1'], not ['0']"),
                ({'settings': {**settings, 'log_error_verbosity': 'default'}}, 'its settings reads'),
                ({'cgroup': {**cgroup, 'memory.swap.max': 'max'}}, 'its cgroup allows swap'),
                ({'rows': {**rows, users: (1, 1)}}, f'{users} holds 1 of the 2 rows it held, and 0 were changed'),
                # an old row was changed, which is no difference, and another one is gone: the server counts none removed
                ({'rows': {**rows, users: (1, 1)}, 'touched': [{users: (1, 0)}]},
                 f'{users} holds 1 rows and held 2, and 0 were removed since'),
                ({'rows': {**rows, events: (7, 7)}, 'touched': [{events: (17, 1)}]},
                 f'{events} holds 7 rows and held 9, and 1 were removed since'),
                ({'rows': {**rows, users: (2, 1)}}, f'{users} holds 1 of the 2 rows it held, and 0 were changed'),
                ({'rows': {**rows, events: (9, 6)}, 'touched': [{events: (9, 0)}]},
                 f'{events} holds 6 of the 9 rows it held, and 2 were changed or removed since'),
                ({'rows': {**rows, events: (9, 8)}, 'touched': [{}]},  # a count that began anew tells nothing
                 f'{events} holds 8 of the 9 rows it held, and 0 were changed or removed since'),
                ({'rows': {**rows, users: (3, 3)}}, f'{users} holds 3 of the 2 rows it held'),
                ({'rows': {**rows, 'public.new': (0, 0)}}, 'public.new holds 0 of the None rows it held'),
                ({'rows': dict(list(rows.items())[1:])}, f'{users} holds None of the 2 rows it held')):
            with self.subTest(said):
                error = self.put_back(World(self.tmp, new=new), said)
                self.assertIn(said, ' '.join(error.details['problems']))

    def test_a_line_of_its_log_that_speaks_against_it(self):
        for line in ('WARNING:  database "cptstudio" has a collation version mismatch', 'PANIC:  could not fsync file',
                     'LOG:  database system was interrupted; last known up at 2026-12-28 10:17:59 UTC',
                     'LOG:  database system was not properly shut down; automatic recovery in progress'):
            with self.subTest(line):
                world = World(self.tmp, new={'log': LOG + f'2026-12-28 10:18:02.010 UTC [1] {line}\n'})
                self.put_back(world, f'The log of {DB} holds 1 line(s) that speak against it')

    def test_an_interrupt_at_any_moment(self):
        good = World(self.tmp)
        good.update()
        first, last = (next(i for i, args in enumerate(good.calls) if args[0] == verb) for verb in ('stop', 'rm'))
        self.assertGreater(last - first, 10)
        for stop in (KeyboardInterrupt(), install.Interrupted('SIGTERM')):
            for at in range(first, last):
                with self.subTest(at=at, call=good.calls[at][:3], stop=type(stop).__name__):
                    world = World(self.tmp)

                    def trouble(args):
                        if len(world.calls) == at + 1:
                            raise stop
                    world.trouble = trouble
                    details, error = world.update()
                    self.assertIn(str(stop) or 'KeyboardInterrupt', str(error))
                    self.serves(world, 'old-1', OLD)

    def test_the_end_of_the_new_one_s_log_is_kept_ids_only_and_a_log_that_cannot_be_keeps_nothing_down(self):
        log = LOG + '2026-12-28 10:18:03.000 UTC [9] ERROR:  about "a name"\n'
        self.put_back(World(self.tmp, new={'web': 503, 'log': log}), 'does not answer on the new server')
        kept, = self.tmp.rglob('db-update-*-new-database.log')
        self.assertIn('ready to accept connections', kept.read_text())
        self.assertNotIn('a name', kept.read_text())
        world = World(self.tmp, new={'web': 503})
        with mock.patch.object(install, 'log_tail', side_effect=OSError('no space left')):
            self.put_back(world, 'does not answer on the new server')

    def test_a_log_that_breaks_off_puts_the_old_one_back_and_none_of_its_lines_goes_with_the_failure(self):
        world = World(self.tmp, new={'log': LOG + '2026-12-28 10:18:03.000 UTC [9] ERROR:  invalid input: "a name"\n'})
        plain = world.do_logs

        def logs(args, given):
            code, out, err = plain(args, given)
            return (code, out, err) if '--timestamps' in args else (1, out + err, 'Error grabbing logs')
        world.do_logs = logs
        error = self.put_back(world, f'The log of {DB} could not be read to its end (exit 1)')
        self.assertIn(('logs', DB), world.calls)
        self.assertNotIn('a name', str(error) + repr(error.output) + json.dumps(error.details))

    def test_an_old_one_is_never_started_while_the_new_one_stands(self):
        world = World(self.tmp, new={'web': 503})
        world.trouble = lambda args: 1 if args[:2] == ('rm', '--force') else None
        details, error = world.update()
        self.assertIn('does not answer on the new server', str(error))
        self.assertIn(f'And PostgreSQL 17.11 could not be put back ({DB} still is another container, new-1new-1ne, and '
                      'could not be removed)', str(error))
        self.assertIn('Go by ops/INSTALL.md, Recovery notes, now.', str(error))
        self.assertEqual(([args for args in world.calls if args[0] == 'start'], world.violations), ([], []))

    def test_an_old_one_that_cannot_be_removed_after_the_proof_is_said_and_the_new_one_serves_on(self):
        for stop, why in ((None, 'docker rm old-1'), (install.Interrupted('SIGTERM'), 'SIGTERM'),
                          (KeyboardInterrupt(), 'KeyboardInterrupt')):
            with self.subTest(why):
                world = World(self.tmp)

                def trouble(args):
                    if args[0] == 'rm':
                        if stop:
                            raise stop
                        return 1
                world.trouble = trouble
                details, error = world.update()
                self.assertIn(f'PostgreSQL 17.12 serves and is proved, but {PARKED} could not be removed ({why}', str(error))
                self.assertIn(f'(docker rm {PARKED}) and never start it', str(error))
                self.assertEqual(error.details['to']['container'], 'new-1' * 13)
                self.assertEqual((world.containers[DB]['Image'], world.containers[DB]['State']['Running']), (NEW, True))
                self.assertEqual((world.containers[PARKED]['State']['Running'], world.violations), (False, []))

    def test_a_container_that_docker_still_makes_after_its_start_was_cut_off_never_keeps_the_old_one_down(self):
        """Docker goes on making the container of a `docker run` that was interrupted, or given up: its name is taken
        first, then it is there, made or running already. At whatever call of the way back that is."""
        for stop in (install.Interrupted('SIGTERM'), subprocess.TimeoutExpired('docker', 60)):
            for running in (False, True):
                for stands in range(1, 16):
                    for named in range(1, stands + 1):
                        with self.subTest(stop=type(stop).__name__, running=running, stands=stands, named=named):
                            world = World(self.tmp)

                            def trouble(args):
                                if args[0] == 'run':
                                    at = len(world.calls)
                                    world.late = (at + stands, at + named, running)
                                    raise stop
                            world.trouble = trouble
                            _, error = world.update()
                            self.assertIn('PostgreSQL 17.11 serves again on the same data', str(error))
                            for _ in range(20):  # what Docker still does after the phase has ended
                                world.run([install.DOCKER, 'ps', '--filter', f'volume={install.DB_VOLUME}', '--format',
                                           '{{.Names}}'])
                            self.serves(world, 'old-1', OLD)

    def test_a_port_that_somebody_took_meanwhile_and_the_network_a_failed_start_takes_away(self):
        world = World(self.tmp)
        world.trouble = lambda args: setattr(world, 'taken', 6) if args[0] == 'run' else None
        self.put_back(world, f'docker run {DB} failed with exit 125')
        self.assertEqual(list(world.containers[DB]['NetworkSettings']['Networks']), [install.NETWORK])
        for refused in ('start', 'network'):  # a start that failed otherwise, and a network not given back at once
            with self.subTest(refused):
                world, left = World(self.tmp), [1]

                def trouble(args):
                    if args[0] == 'run':
                        world.taken = 2 if refused == 'network' else 1
                    elif args[0] == refused and left:
                        return left.pop()
                world.trouble = trouble
                self.put_back(world, f'docker run {DB} failed with exit 125')
                self.assertEqual((list(world.containers[DB]['NetworkSettings']['Networks']), left), ([install.NETWORK], []))
        world = World(self.tmp)  # and one that stays taken: said, with what is left as the Recovery notes name it
        world.trouble = lambda args: setattr(world, 'taken', 1000) if args[0] == 'run' else None
        _, error = world.update()
        self.assertIn(f'could not be put back (docker start {DB} failed with exit 1, or left it without {install.NETWORK})',
                      str(error))
        self.assertEqual((list(world.on_the_volume()), world.containers[DB]['State']['Running'], world.violations),
                         ([DB], False, []))

    def test_a_signal_while_the_old_one_is_put_back_is_held_and_said_and_no_failure_of_it(self):
        world = World(self.tmp, new={'web': 503})

        def trouble(args):  # what main's handler does inside signals_deferred
            if args[0] == 'start':
                install.SIGNALS_HELD['pending'] = 'SIGTERM'
        world.trouble = trouble
        _, error = world.update()
        self.assertRegex(str(error), r'does not answer on the new server .*; and SIGTERM, which came while PostgreSQL '
                                     r'17\.11 was put back\. PostgreSQL 17\.11 serves again on the same data; away')
        self.assertNotIn('could not be put back', str(error))
        self.serves(world, 'old-1', OLD)

    def test_a_command_given_while_a_signal_is_held_has_a_session_of_its_own(self):
        # a signal to the installer's process group would else end docker's command line half way
        asked = [sys.executable, '-c', 'import os; print(os.getsid(0) == os.getpid())']
        self.assertEqual(install.run(asked).stdout, b'False\n')
        with install.signals_deferred():
            self.assertEqual(install.run(asked).stdout, b'True\n')
        self.assertEqual(install.run(asked).stdout, b'False\n')


class CutOffTests(DbUpdateTest):
    def test_a_run_killed_at_any_moment_leaves_one_of_the_three_states_the_recovery_notes_name(self):
        good, seen = World(self.tmp), set()
        good.update()
        for at in range(len(good.calls)):
            world = World(self.tmp)

            def trouble(args):  # nothing of the process is left to do anything after it
                if len(world.calls) > at:
                    raise Killed
            world.trouble = trouble
            world.update()
            self.assertEqual(world.violations, [])
            state = {name: (each['Id'][:3], each['State']['Running'], world.comes_again(each))
                     for name, each in world.on_the_volume().items()}
            with self.subTest(at=at, call=good.calls[at][:3], state=state):
                if set(state) == {DB}:
                    # the old one, or it stopped with its policy as it was: docker start is enough; or all was done
                    self.assertIn(state[DB], (('old', True, True), ('old', False, False)))
                    self.assertEqual(world.containers[DB]['HostConfig']['RestartPolicy']['Name'], 'unless-stopped')
                else:
                    self.assertFalse(state[PARKED][1] or state[PARKED][2])  # it runs neither now nor after a restart
                    self.assertIn(state.get(DB), (None, ('new', True, True)))
                seen.add(tuple(sorted(state)) + (state.get(DB, (None, None))[1],))
        self.assertEqual(seen, {(DB, True), (DB, False), (PARKED, None), (DB, PARKED, True)})


    def follow_the_notes(self, world):
        """What ops/INSTALL.md, Recovery notes, says to do in the state that ``world`` was left in, to the letter."""
        def docker(*args):
            self.assertEqual(world.run([install.DOCKER, *args]).returncode, 0, args)
        world.trouble, world.phase = lambda args: None, False
        if PARKED in world.containers:
            if DB in world.containers:
                docker('stop', DB)
                docker('rm', DB)
            docker('rename', PARKED, DB)
        docker('update', '--restart', 'unless-stopped', DB)
        docker('start', DB)
        if install.NETWORK not in world.containers[DB]['NetworkSettings']['Networks']:
            docker('network', 'connect', install.NETWORK, DB)
        self.assertEqual((list(world.on_the_volume()), world.violations), ([DB], []))
        self.assertTrue(world.comes_again(world.containers[DB]))  # after a restart of the host too
        self.assertEqual(world.probe('http', install.DOMAIN, '/health/', port=9150, connect_ip='127.0.0.1')['status'], 200)

    def test_a_run_killed_at_any_moment_comes_back_by_the_recovery_notes_whether_it_went_well_or_was_putting_back(self):
        for way in ({}, {'new': {'web': 503}}, {'new': {'ends': 1}}, {'old': {'stops_with': 137}}, {'taken': 4}):
            taken = way.pop('taken', 0)

            def made(trouble=None):
                world = World(self.tmp, **{name: dict(answer) for name, answer in way.items()})

                def first(args):  # the port is taken from the moment the new one is started
                    if args[0] == 'run':
                        world.taken = taken
                    return trouble(world) if trouble else None
                world.trouble = first
                world.update()
                return world
            whole = made()
            for at in range(len(whole.calls)):
                def killed(world):
                    if len(world.calls) > at:
                        raise Killed
                with self.subTest(way=way, taken=taken, at=at, call=whole.calls[at][:3]):
                    world = made(killed)
                    world.taken = 0  # by the time somebody goes by the notes the port is free again
                    self.follow_the_notes(world)

    def test_a_docker_that_refuses_once_while_the_old_one_is_put_back_leaves_what_the_notes_name(self):
        for verb, why in (('update', 'docker update unless-stopped failed with exit 1'),
                          ('rename', f'docker rename {DB} failed with exit 1'),
                          ('start', f'docker start {DB} failed with exit 1')):
            with self.subTest(verb):
                world = World(self.tmp, new={'web': 503})
                world.trouble = lambda args: 1 if args[0] == verb and args[-1] != PARKED and (
                    ('run', '-d') in [call[:2] for call in world.calls]) else None
                _, error = world.update()
                self.assertIn(f'could not be put back ({why}', str(error))
                self.assertIn('Go by ops/INSTALL.md, Recovery notes, now.', str(error))
                self.follow_the_notes(world)


class BackTests(DbUpdateTest):
    def test_back_puts_the_image_before_in_again_the_same_way(self):
        world = World(self.tmp, runs=install.POSTGRES_IMAGE)
        details, error = world.update(back=True)
        self.assertIsNone(error, error)
        self.serves(world, 'new-1', OLD)
        self.assertEqual((details['from']['version'], details['to']['version']), ([17, 12], [17, 11]))
        self.assertIn('PostgreSQL 17.11 serves in place of PostgreSQL 17.12', details['summary'])
        world.calls.clear()
        details, error = world.update(back=True)
        self.assertEqual((details['state'], world.changes()), ('present', []))

    def test_back_leads_from_this_revision_s_image_alone(self):
        world = World(self.tmp)
        world.containers[DB]['Image'] = 'sha256:' + '7' * 64
        details, error = world.update(back=True)
        self.assertIn('--back leads from postgres:17.12-alpine alone', str(error))
        self.assertEqual(world.changes(), [])

    def test_a_way_back_that_fails_ends_on_the_image_it_started_from(self):
        world = World(self.tmp, runs=install.POSTGRES_IMAGE, new={'web': 503})
        details, error = world.update(back=True)
        self.assertIn('PostgreSQL 17.12 serves again on the same data', str(error))
        self.serves(world, 'old-1', NEW)

    def test_the_flag_is_this_phase_s_alone(self):
        common = ['--revision', REVISION, '--receipts', str(self.tmp)]
        self.assertIs(install.parse_args(['--phase', 'db-update', *common, '--back']).back, True)
        self.assertIsNone(install.parse_args(['--phase', 'db-update', *common]).back)
        for phase in ('db', 'app', 'switch-back'):
            with self.subTest(phase), contextlib.redirect_stderr(io.StringIO()) as said, self.assertRaises(SystemExit):
                install.parse_args(['--phase', phase, *common, '--back'])
            self.assertIn(f'--back is not used by --phase {phase}.', said.getvalue())


class BesideTests(DbUpdateTest):
    """The phases around it: which hold the container to this revision's image, and which do not."""

    def ask(self, world, act):
        with mock.patch.object(subprocess, 'run', world.run), mock.patch.object(install.time, 'sleep'):
            return act()

    def test_app_refuses_until_the_database_runs_this_revision_s_image_and_no_other_phase_does(self):
        world = World(self.tmp)
        with self.assertRaisesRegex(install.InstallError, 'does not run this revision\'s image '
                                                          r'\(postgres:17\.12-alpine\): run --phase db-update first'):
            self.ask(world, lambda: install.require_db(pinned=True))
        self.ask(world, install.require_db)
        world.update()
        self.ask(world, lambda: install.require_db(pinned=True))
        source = Path(install.__file__).read_text(encoding='utf-8')
        app = source[source.index('def phase_app(ctx)'):source.index('def phase_switch_back(ctx)')]
        self.assertEqual((app.count('require_db(pinned=True)'), source.count('require_db(pinned=True)')), (1, 1))
        # and before anything of the app phase that costs or changes
        self.assertLess(app.index('require_db(pinned=True)'), app.index('migrate_bounded('))

    def test_phase_db_makes_and_starts_no_other_one_beside_a_container_left_from_a_run_that_was_cut_off(self):
        for left in ((PARKED,), (DB, PARKED)):
            with self.subTest(left):
                world = World(self.tmp)
                world.containers[PARKED] = {**world.containers[DB], 'State': {'Running': False}, 'by_hand': True}
                if DB not in left:
                    del world.containers[DB]
                with self.assertRaisesRegex(install.InstallError, f'{PARKED} is left from a db-update that was cut off'):
                    self.ask(world, lambda: install.phase_db(None))
                self.assertEqual(world.changes(), [])

    def test_phase_db_goes_on_refusing_another_image(self):
        world = World(self.tmp)
        with mock.patch.multiple(install, ensure_network=mock.Mock(), ensure_volume=mock.Mock(),
                                 files_volume_helper=mock.Mock()), \
                self.assertRaisesRegex(install.InstallError, "runs another image. Nothing was changed.* owner's call"):
            self.ask(world, lambda: install.phase_db(None))
        self.assertEqual(world.changes(), [])


class ConstantTests(unittest.TestCase):
    def test_both_images_are_named_by_tag_and_digest_the_one_before_being_an_older_minor_of_the_same_major(self):
        shape = re.compile(r'postgres:(\d+)\.(\d+)-alpine@sha256:[0-9a-f]{64}')
        now, before = (tuple(int(part) for part in shape.fullmatch(image).groups())
                       for image in (install.POSTGRES_IMAGE, install.POSTGRES_IMAGE_BEFORE))
        self.assertEqual(now[0], before[0])
        self.assertLessEqual(before, now)
        self.assertNotEqual(install.POSTGRES_IMAGE, install.POSTGRES_IMAGE_BEFORE)

    def test_the_container_is_started_on_the_image_named_and_on_this_revision_s_otherwise(self):
        said = ['-c', 'log_min_error_statement=panic', '-c', 'log_error_verbosity=terse']
        for argv, image in ((install.db_args(), install.POSTGRES_IMAGE),
                            (install.db_args(install.POSTGRES_IMAGE_BEFORE), install.POSTGRES_IMAGE_BEFORE)):
            self.assertEqual(argv[-5:], [image, *said])

    def test_the_facts_are_read_in_one_transaction_that_can_write_nothing(self):
        script = install.DB_FACTS % {'since': 3}
        self.assertTrue(script.startswith('BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;\n'))
        self.assertTrue(script.endswith('COMMIT;\n'))
        for statement in re.split(r'[;\n]\n?(?=[A-Z])', script):
            self.assertRegex(statement.strip(), r'^(BEGIN|SELECT|WHERE|FROM|COMMIT)')
        for statement in (*install.DB_UNDER_WAY.values(), install.DB_BEATS, install.DB_TOUCHED):
            self.assertTrue(statement.startswith('SELECT '))

    def test_a_kept_line_of_its_log_loses_what_it_quotes_and_answers_nobody_s_statement(self):
        at = '2026-12-28T10:18:01.952000000Z 2026-12-28 10:18:01.952 UTC [1] '
        kept = {line: line for line in (
            'LOG:  database system is ready to accept connections', 'FATAL:  the database system is starting up',
            'LOG:  server process (PID 41) was terminated by signal 9: Killed',
            'WARNING:  no usable system locales were found', 'PANIC:  could not write to log file 0 at offset 8192')}
        kept.update({
            'LOG:  listening on Unix socket "/run/postgresql/.s.PGSQL.5432"': 'LOG:  listening on Unix socket "..."',
            'FATAL:  could not open file "a \'name\'": Permission denied':
                'FATAL:  could not open file "...": Permission denied',
            # a value that holds quotes of its own, and two of them: from the first to the last
            'FATAL:  password authentication failed for user "a "name" b"':
                'FATAL:  password authentication failed for user "..."',
            'FATAL:  database "a name" is not for "another"': 'FATAL:  database "..."'})
        dropped = ['ERROR:  division by zero', 'LOG:  checkpoint starting: time', 'FATAL:  one "quote alone: a name',
                   "LOG:  a 'name'", 'LOG:  statement: SELECT "a", name FROM b', 'LOG:  duration: 5.1 ms  plan: a name',
                   'LOG:  execute s1: SELECT name', 'DETAIL:  Key (name)=(a name) already exists.', 'a name']
        log = ''.join(f'{at}{line}\n' for line in [*kept, *dropped])
        lines, count = install.ids_only_lines('db', b'', log.encode())
        self.assertEqual(sorted(line.removeprefix(at) for line in lines), sorted(kept.values()))
        self.assertEqual(count, len(dropped))


if __name__ == '__main__':
    unittest.main()
