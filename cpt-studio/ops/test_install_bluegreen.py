"""Offline tests of the blue/green install (ops/install.py switch_services and phase_switch_back; ops/INSTALL.md app,
switch-back), the availability record, the drain, the port-aware vhost phases, and the operators phase (the reassess
phase went with the Fable coding build, DECISIONS D351).
No Docker, sudo, nginx, database (but the marked in-image script tests) or network: the host guard of test_install
refuses every one of them.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_*.py' -v

The heart is BlueGreenWorld: the host as the installer sees it - containers by name, the vhost file, the port nginx
routes new requests to (moved only by a reload), the requests old nginx workers still hold on a port, the worker - with
every Docker, nginx and in-image call the installer makes replaced by a fake that acts on that model, and an invariant
checked after EVERY fake call: a running, healthy web publishes both the port nginx routes to and the port the file
names (so even a reload by someone else at that moment lands on a healthy web); at most one worker runs; no worker runs
when nginx's port moves; no web is stopped while requests are still in flight to it; the full recompute of the stored
list states never runs beside a container of another image. The success path, one test per row of the failure matrix,
and an interrupt at every single fake call of the success path all run the REAL phase_app / switch_services /
switch_upstream / publish_vhost / replacement_plan against it.
"""
import base64
import datetime as dt
import difflib
import hashlib
import http.server
import io
import json
import os
import stat
import sys
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
import test_install  # noqa: E402
from test_install import DB_CGROUP_OK  # noqa: E402
from test_install import (TemporaryDirectoryTest, guard_host, release_host, rendered,  # noqa: E402
                          HOST_GUARD_ATTEMPTS, pre_switch_answer, pre_admin, coupled)

APP_ROOT = Path(__file__).resolve().parents[1]
REVISION = 'a' * 40            # the revision being installed
OLD = 'b' * 40                 # the revision serving before it
IMAGE = 'sha256:' + 'c' * 64
OLD_IMAGE = 'sha256:' + 'd' * 64
RULING = 'docs/foundation/rulings/2026-10-23-cpt-studio-gi.md'
WEB, WORKER = install.SERVICES['web'], install.SERVICES['worker']
NEXT = install.INCOMING_WEB
KINDS_OLD = ['analyze', 'assess', 'astra', 'astra_peer', 'extract', 'fable', 'fable_peer', 'predict', 'review2']


def setUpModule():
    guard_host()


def tearDownModule():
    try:
        harness2 = sys.modules.get('test_install_harness2')
        if harness2 is not None and 'connection' in harness2._DATABASE:  # this module's database tests made it
            connection = harness2._DATABASE.pop('connection')
            connection.creation.destroy_test_db(harness2._DATABASE.pop('old_name'), verbosity=0)
    finally:
        release_host()


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def flags(argv, flag):
    return [argv[i + 1] for i, part in enumerate(argv) if part == flag]


def coded(encounters=(), created=(), rounds=0, answers=0, approve=0, reject=0, revoke=0, approved=0, draft=0,
          final=0) -> dict:
    """CODING_MADE's answer: what this revision coded, which no earlier pair is handed (the declared note)."""
    return {'coding': {'encounters': sorted(encounters), 'created': sorted(created), 'rounds': rounds,
                       'answers': answers, 'decisions': {'approve': approve, 'reject': reject, 'revoke': revoke},
                       'approved': approved, 'exports': {'draft': draft, 'approved': final}}}


class Interrupted(Exception):
    pass


class BlueGreenWorld:
    """The host, for the blue/green paths (see the module docstring). ``fail`` maps a fault point to the exception it
    raises once; ``interrupt_at`` raises KeyboardInterrupt at that fake call (1-based), once."""

    def __init__(self, tmp, *, live=9150, serving=(OLD, OLD_IMAGE)):
        self.tmp = tmp
        self.live, self.idle = live, install.other_port(live)
        self.confs = {port: rendered(port) for port in install.WEB_PORTS}
        self.containers = {}
        self.events, self.calls, self.interrupt_at, self.fail = [], 0, None, {}
        self.unhealthy, self.closes, self.put_backs, self.recomputes = set(), [], [], []
        self.nginx_answers = []     # the next nginx -t answers, in order (then: ok, no warning)
        self.checking = True
        self.hazards_answer = {}
        self.close_answer = {'closed': 0, 'kinds': [], 'hazards': {}, 'relabel': []}
        self.vhost_text = self.confs[live]['https']
        self.nginx_port = live
        self.generation = 1         # the configuration nginx runs: an applied reload starts new workers (refute-r2 L6-1)
        self.ingress_answers = []   # the next ingress_checks answers, in order (then: none)
        self.baseline_failure = None  # an exception rollback-app's own baseline read raises (refute-r3 D-1), else none
        self.inflight = {}          # port -> requests old nginx workers still hold to it
        self.availability = None    # the recorder's model: every invariant point it saw, served or not
        self.runs = {}              # container name -> the docker run arguments it was last started with
        self.smoked_admin = []      # (port, admin) of every smoke_web: the admin arm is asked of a web serving admin
        self.oneshots = []          # (image, command, keyword arguments) of every one-shot, in order
        # what CODING_MADE answers in this revision's image - the declared note's count of what is not carried back
        # (an exception: it raises that)
        self.coding_answer = coded()
        # DECISIONS D51: what the previous image's models read (TARGET_MODEL_READS: an old revision reads neither), and
        # the encounters this revision wrote a record for since its pair was created (TOUCHED_SINCE_READ: every one the
        # tests name, so the time filter drops nothing unless a test says so)
        self.target_model_reads = []
        self.touched_answer = {'e1', 'e2', 'e3', 'e4'}
        # DECISIONS D59: when set ({encounter id: [when each of its records was created]}), TOUCHED_SINCE_READ answers
        # as touched_since does - the encounters with a record created at or after P['since'] - instead of
        # touched_answer; every P['since'] it was asked with is kept, in order
        self.record_times = None
        self.touched_since_seen = []
        self.next_id = 0
        revision, image = serving
        self.add(WEB, 'web', image, revision, port=live)
        self.add(WORKER, 'worker', image, revision)
        self.stage_kinds = {OLD_IMAGE: KINDS_OLD, IMAGE: KINDS_OLD + ['synthetic_new']}
        self.preflight_receipt()

    # -- the model ---------------------------------------------------------------------------------------------------
    def add(self, name, role, image, revision, *, port=None, running=True):
        self.next_id += 1
        self.containers[name] = {'Id': f'{role}-{self.next_id}', 'Image': image, 'role': role, 'port': port,
                                 'running': running, 'healthy': name not in self.unhealthy, 'revision': revision,
                                 'created': f'2026-11-03T10:{self.next_id:02d}:00.000000Z'}

    def by_id(self, container_id):
        return next((name for name, c in self.containers.items() if c['Id'] == container_id), None)

    def web_on(self, port):
        found = [c for c in self.containers.values() if c['role'] == 'web' and c['port'] == port and c['running']]
        return found[0] if len(found) == 1 else None

    def file_port(self):
        return install.proxied_port(self.vhost_text)

    def invariant(self):
        if not self.checking:  # a host that serves nothing through the vhost has no blue/green invariant
            return
        where = self.events[-1] if self.events else 'start'
        for which, port in (('nginx', self.nginx_port), ('file', self.file_port())):
            web = self.web_on(port)
            assert web is not None and web['healthy'], f'I-web: no healthy web on the {which} port {port} after {where}'
        workers = [name for name, c in self.containers.items() if c['role'] == 'worker' and c['running']]
        assert len(workers) <= 1, f'I-worker: {workers} run together after {where}'
        for port, requests in self.inflight.items():
            if requests:
                assert self.web_on(port) is not None, f'a web was stopped with {requests} request(s) in flight on {port}'
        if self.availability is not None:
            served = self.web_on(self.nginx_port)
            self.availability.append(200 if served is not None and served['healthy'] else 503)

    def act(self, *event):
        self.calls += 1
        if self.interrupt_at is not None and self.calls == self.interrupt_at:
            self.interrupt_at = None
            self.events.append(('interrupted', *event))
            raise KeyboardInterrupt()
        self.events.append(event)
        for key in list(self.fail):  # a fault raised by the call it names (an event prefix), before it acts
            if tuple(event[:len(key)]) == key:
                raise self.fail.pop(key)

    def done(self, value=None):
        self.invariant()
        return value

    # -- receipts ----------------------------------------------------------------------------------------------------
    def preflight_receipt(self, revision=REVISION):
        install.write_receipt(self.tmp, 'preflight', {'phase': 'preflight', 'ok': True, 'revision': revision,
                                                      'details': {'routing': {}, 'app_health': {'status': 200}}})

    # -- fakes ---------------------------------------------------------------------------------------------------------
    def inspect(self, kind, name):
        self.act('inspect', kind, name)
        if kind == 'image':
            labels = {IMAGE: REVISION, OLD_IMAGE: OLD}
            found = None if name not in labels else {
                'Id': name, 'Config': {'Labels': {install.LABEL: '1', install.ROLE_LABEL: 'app-image',
                                                  install.REVISION_LABEL: labels[name]}}}
            return self.done(found)
        c = self.containers.get(name)
        if c is None:
            return self.done(None)
        bindings = ({'8000/tcp': [{'HostIp': '127.0.0.1', 'HostPort': str(c['port'])}]} if c['role'] == 'web' else {})
        return self.done({'Id': c['Id'], 'Image': c['Image'], 'Created': c['created'], 'RestartCount': 0,
                          'State': {'Running': c['running'], 'Restarting': False, 'ExitCode': 0},
                          'Config': {'User': f'{install.APP_UID}:{install.APP_UID}',
                                     'Labels': {install.LABEL: '1', install.ROLE_LABEL: c['role'],
                                                install.REVISION_LABEL: c['revision']}},
                          'HostConfig': {'PortBindings': bindings}})

    def docker(self, *args, **kwargs):
        verb = args[0]
        if verb == 'run':
            name = args[args.index('--name') + 1]
            role, image = args[-1], args[-2]
            port = int(flags(args, '-p')[0].split(':')[1]) if role == 'web' else None
            revision = next(value.split('=', 1)[1] for value in flags(args, '--label')
                            if value.startswith(install.REVISION_LABEL + '='))
            self.act('run', role, name, port, image)
            if name in self.containers:
                raise install.InstallError(f'docker run: the name {name} is in use')
            if role == 'worker':
                assert not [n for n, c in self.containers.items() if c['role'] == 'worker' and c['running']], \
                    'I-worker: a worker was started while another ran'
            self.add(name, role, image, revision, port=port)
            self.runs[name] = list(args)
        elif verb == 'stop':
            name, seconds = args[-1], args[args.index('--time') + 1]
            self.act('stop', name, seconds)
            if name in self.containers:
                self.containers[name]['running'] = False
        elif verb == 'rename':
            self.act('rename', args[1], args[2])
            if args[2] in self.containers or args[1] not in self.containers:
                raise install.InstallError(f'docker rename {args[1]} {args[2]} failed')
            self.containers[args[2]] = self.containers.pop(args[1])
        elif verb == 'rm':
            name = self.by_id(args[-1]) or args[-1]
            self.act('rm', name)
            self.containers.pop(name, None)
        elif verb == 'start':
            self.act('start', args[1])
            self.containers[args[1]]['running'] = True
        elif verb == 'logs':
            self.act('logs', args[-1])
        else:
            raise AssertionError(f'unexpected docker {args}')
        return self.done(SimpleNamespace(returncode=0, stdout=b'', stderr=b''))

    def wait_service(self, role, revision, image_id, *, name=None, port=install.WEB_PORT):
        name = name or install.SERVICES[role]
        self.act('wait', role, name, port if role == 'web' else None)
        c = self.containers.get(name)
        if c is None or not c['running'] or not c['healthy'] or c['revision'] != revision or c['Image'] != image_id \
                or (role == 'web' and c['port'] != port):
            raise install.InstallError(f'{name} did not become ready: readiness not observed.')
        return self.done({'id': c['Id'], 'observations': 2})

    def smoke_web(self, port, *, admin=False):
        self.act('smoke', port)
        self.smoked_admin.append((port, admin))  # whether the admin host's own answers were asked of that web
        assert self.web_on(port) is not None
        return self.done({'login': {'status': 200, 'content_type': 'text/html; charset=utf-8'},
                          'assets': {'/static/studio/styles.0123456789ab.css': 200}})

    def vhost_state(self):
        self.act('vhost-state')
        return self.done({'file_exists': True, 'file_sha256': sha(self.vhost_text), 'link_exists': True,
                          'link_target': install.VHOST_LINK_TARGET})

    def live_vhost_bytes(self):
        self.act('vhost-read')
        return self.done(self.vhost_text.encode())

    def vhost_operation(self, op, **params):
        content = base64.b64decode(params.get('content', '')).decode()
        self.act('vhost', op, install.proxied_port(content))
        assert op == 'replace', op
        if params['expected_sha256'] != sha(self.vhost_text):
            raise install.InstallError('Root helper refused: quillmd-cpt is not in the expected state')
        self.vhost_text = content
        return self.done({'done': 'replaced'})

    def nginx_test(self):
        self.act('nginx-t')
        answer = self.nginx_answers.pop(0) if self.nginx_answers else {}
        return self.done({'ok': True, 'warnings': [], 'output': 'nginx: configuration file test is successful',
                          **answer})

    def nginx_reload(self):
        self.act('reload', self.file_port())
        moved = self.file_port() != self.nginx_port
        if moved:
            assert not [n for n, c in self.containers.items() if c['role'] == 'worker' and c['running']], \
                'a worker still ran when nginx moved its traffic'
            self.inflight[self.nginx_port] = self.inflight.get(self.nginx_port, 0) + 2  # old workers finish these
        self.nginx_port = self.file_port()
        self.generation += 1
        return self.done()

    def nginx_generation(self):
        self.act('generation')
        return self.done((1, frozenset({f'worker-{self.generation}'})))

    def public_health(self, revision):
        self.act('health', self.nginx_port, revision)
        web = self.web_on(self.nginx_port)
        passed = web is not None and web['healthy'] and web['revision'] == revision
        return self.done((passed, [{'attempt': 0, 'status': 200 if passed else 503}]))

    def https_checks(self, ctx, revision=None):
        expected = revision or ctx.revision
        self.act('https', self.nginx_port, expected)
        web = self.web_on(self.nginx_port)
        passed = web is not None and web['healthy'] and web['revision'] == expected
        return self.done(([] if passed else [f'https://cpt.quillmd.com/health/ did not serve revision {expected[:12]}'],
                          {'observations': [{'attempt': 0, 'status': 200 if passed else 503}],
                           'final': {'status': 200 if passed else 503}}))

    def ingress_checks(self, ctx, preflight):
        self.act('ingress')
        return self.done(list(self.ingress_answers.pop(0)) if self.ingress_answers else [])

    def own_baseline(self):
        self.act('baseline')
        if self.baseline_failure is not None:
            raise self.baseline_failure
        return self.done({'phase': 'rollback-app', 'read_at': '2026-11-04T10:00:00.000Z',
                          'details': {'routing': {}, 'app_health': {'status': 200}}})

    def drain_web(self, port):
        self.act('drain', port)
        assert port != self.nginx_port, f'drained {port} while nginx still routes to it'
        self.inflight[port] = 0  # the drain's samples saw them end (DrainTests pin how)
        return self.done({'port': port, 'seconds': 130.0, 'samples': 131, 'bounded_out': False, 'connections': 2,
                          'shutting_down': 1, 'unreadable': 0, 'nginx_unseen': 0})

    def host_listening_ports(self):
        self.act('ports')
        return self.done({c['port'] for c in self.containers.values() if c['role'] == 'web' and c['running']})

    def close(self, image_id, env_bytes, since, revision, reason, kinds):
        self.act('close', image_id, tuple(kinds))
        self.closes.append({'image': image_id, 'since': since, 'revision': revision, 'reason': reason,
                            'kinds': list(kinds)})
        return self.done(json.loads(json.dumps(self.close_answer)))

    def put_back(self, closed, older_image, image_id, env_bytes):
        self.act('put_back', older_image)
        self.put_backs.append(older_image)
        return self.done({'encounters': 0, 'changed': {}})

    def stage_kinds_of(self, image_id, env_bytes):
        self.act('kinds', image_id)
        return self.done(list(self.stage_kinds.get(image_id, install.COMMON_STAGE_KINDS)))

    def undo_hazards(self, image_id, env_bytes, revision):
        self.act('hazards', image_id)
        return self.done(dict(self.hazards_answer))

    def app_script(self, image_id, env_bytes, body, params, **kwargs):
        if body == install.RECOMPUTE_STATES:
            self.act('recompute', image_id, 'some' if params.get('encounters') is not None else 'all')
            if params.get('encounters') is None and self.checking:
                others = [n for n, c in self.containers.items() if c['running'] and c['Image'] != image_id]
                assert not others, f'I-state: the stored list states were recomputed while {others} ran'
                self.recomputes.append(image_id)
            return self.done({'encounters': 0, 'changed': {}})
        if body == install.UNRUNNABLE_STAGES:
            self.act('unrunnable', image_id)
            return self.done({'known': self.stage_kinds.get(image_id, KINDS_OLD), 'stuck': 0, 'kinds': []})
        if pre_switch_answer(body) is not None:  # design v2's reads before the switch (step 6b)
            self.act('v1_rows' if body == install.V1_ROWS else 'install_counts', image_id)
            return self.done(pre_switch_answer(body))
        if body == install.TARGET_MODEL_READS:
            self.act('target_reads', image_id)
            return self.done({'reads': list(self.target_model_reads)})
        if body == install.TOUCHED_SINCE_READ:
            self.act('touched', image_id)
            self.touched_since_seen.append(params['since'])
            if self.record_times is not None:
                since = dt.datetime.fromisoformat(params['since'])
                return self.done({'touched': sorted(pk for pk, times in self.record_times.items()
                                                    if any(moment >= since for moment in times))})
            return self.done({'touched': sorted(self.touched_answer)})
        if body == install.CODING_MADE:
            self.act('coding', image_id)
            if isinstance(self.coding_answer, BaseException):
                raise self.coding_answer
            return self.done(json.loads(json.dumps(self.coding_answer)))
        raise AssertionError('unexpected in-image script')

    def oneshot(self, image_id, command, env_bytes, **kwargs):
        self.act('oneshot', tuple(command[:2]))
        self.oneshots.append((image_id, list(command), dict(kwargs)))
        if command[:2] == ['manage', 'shell'] and command[-1] == install.INTERPRETER_CREDENTIALS_CHECK:
            return self.done(SimpleNamespace(
                returncode=0, stdout=f'{install.INTERPRETER["name"]}-credentials-parse-ok\n'.encode(), stderr=b''))
        if command[:2] == ['manage', 'shell'] and command[-1] == install.CODING_CREDENTIALS_CHECK:
            return self.done(SimpleNamespace(returncode=0, stdout=b'coding-credentials-parse-ok\n', stderr=b''))
        return self.done(SimpleNamespace(returncode=0, stdout=b'corti-credentials-parse-ok\n', stderr=b''))

    def rendered_vhosts(self, revision, port=install.WEB_PORT):
        return self.confs[port]

    def keep_container_log(self, container, role, revision=None):
        # release 1 (A13): the ids-only copy of a container this installer removes, made before its removal
        name = self.by_id(container['Id']) or container['Id']
        self.act('keep-log', name, role)
        assert name in self.containers, f'the log of {name} was kept after it was removed'
        return self.done({'file': f'/var/log/cpt-studio/containers/{role}-x.log', 'sha256': '0' * 64, 'kept': 0,
                          'dropped': 0, 'bytes': 0})

    def recorder(self, world=None):
        world = self

        class Recorder:
            def start(self):
                world.act('recorder', 'start')
                world.availability = []
                return self

            def stop(self):
                world.act('recorder', 'stop')
                seen, world.availability = world.availability or [], None
                return {'samples': len(seen), 'statuses': {str(s): seen.count(s) for s in set(seen)},
                        'releases_seen': [], 'non_200': [], 'non_200_count': sum(1 for s in seen if s != 200)}
        return Recorder()

    def patches(self):
        # every stage here names the admin host (release 2 on): the coupling invariant's after state, read by app before
        # its migration (refutation R2 round 1, WAYBACK-5)
        return [mock.patch.object(install, 'read_coupling', return_value=coupled('after')), mock.patch.multiple(
            install, inspect=self.inspect, docker=self.docker, wait_service=self.wait_service,
            smoke_web=self.smoke_web, vhost_state=self.vhost_state, live_vhost_bytes=self.live_vhost_bytes,
            vhost_operation=self.vhost_operation, nginx_test=self.nginx_test, nginx_reload=self.nginx_reload,
            https_checks=self.https_checks, ingress_checks=self.ingress_checks, own_baseline=self.own_baseline,
            drain_web=self.drain_web,
            nginx_generation=self.nginx_generation, public_health=self.public_health, RELOAD_SEEN_ATTEMPTS=1,
            RELOAD_SEEN_INTERVAL=0,
            host_listening_ports=self.host_listening_ports, close_undone_stages=self.close,
            put_back_states=self.put_back, stage_kinds_of=self.stage_kinds_of, undo_hazards=self.undo_hazards,
            app_script=self.app_script, oneshot=self.oneshot, rendered_vhosts=self.rendered_vhosts,
            keep_container_log=self.keep_container_log,
            AvailabilityRecorder=self.recorder, installed_image=mock.Mock(return_value=IMAGE),
            require_db=mock.Mock(), helper_stat=mock.Mock(return_value={}),
            read_protected_env=mock.Mock(return_value=b'CPT_STUDIO_SECRET_KEY=synthetic\n'),
            run=mock.Mock(return_value=SimpleNamespace(returncode=0, stdout=b'', stderr=b'')))]

    # -- what the tests read ---------------------------------------------------------------------------------------------
    def names(self):
        return {name: (c['Image'], c['port'], c['running']) for name, c in self.containers.items()}

    def acts(self, *kinds):
        return [event for event in self.events if event[0] in kinds]


def app_args(tmp, **extra):
    """An app phase's arguments (the Fable coding build: --coding-mode and --authorization-ref)."""
    values = dict(phase='app', revision=REVISION, receipts=str(tmp), coding_mode='disabled', authorization_ref='')
    values.update(extra)
    return SimpleNamespace(**values)


def run_app(world, args=None):
    """The REAL phase_app in ``world``; (details or None, the InstallError or None)."""
    patches = world.patches()
    for patcher in patches:
        patcher.start()
    try:
        return install.phase_app(install.Context(args or app_args(world.tmp), world.tmp)), None
    except install.InstallError as error:
        return None, error
    finally:
        for patcher in reversed(patches):
            patcher.stop()


# --- the guard itself -------------------------------------------------------------------------------------------------

class HostGuardTests(unittest.TestCase):
    def test_controls_the_guard_refuses_docker_sudo_and_live_ports_and_records_them(self):
        before = len(HOST_GUARD_ATTEMPTS)
        for argv in ([install.DOCKER, 'version'], ['sudo', '-n', '/usr/sbin/nginx', '-t'], ['/usr/sbin/nginx', '-t']):
            with self.subTest(argv=argv), self.assertRaisesRegex(AssertionError, 'a test tried to run'):
                install.run(argv, check=False)
        for address in (('127.0.0.1', 443), ('127.0.0.1', 9150), ('127.0.0.1', 9151), ('127.0.0.1', 55451),
                        ('147.189.172.8', 8443), ('cpt.quillmd.com', 443)):
            with self.subTest(address=address), self.assertRaisesRegex(AssertionError, 'a test tried to connect'):
                install.socket.create_connection(address, 1)
        self.assertEqual(len(HOST_GUARD_ATTEMPTS), before + 9)
        del HOST_GUARD_ATTEMPTS[before:]  # these were this test's own: the module's teardown must not fail on them
        self.assertEqual(install.run(['git', '--version']).returncode, 0)  # what tests may run still runs


# --- rendering and ports --------------------------------------------------------------------------------------------------

class RenderTests(unittest.TestCase):
    def test_each_port_s_https_stage_begins_with_the_http_stage_and_they_differ_in_one_line(self):
        confs = {port: rendered(port) for port in install.WEB_PORTS}
        for port, conf in confs.items():
            self.assertTrue(conf['https'].startswith(conf['http']), port)
            self.assertEqual(conf['http'], confs[install.WEB_PORT]['http'])
        changed = [line for line in difflib.unified_diff(confs[9150]['https'].splitlines(),
                                                         confs[9151]['https'].splitlines(), lineterm='', n=0)
                   if line[:1] in '+-' and not line.startswith(('+++', '---'))]
        self.assertEqual(changed, ['-        proxy_pass http://127.0.0.1:9150;', '+        proxy_pass http://127.0.0.1:9151;'])

    def test_proxied_port_reads_one_loopback_web_port_and_nothing_else(self):
        for port in install.WEB_PORTS:
            self.assertEqual(install.proxied_port(rendered(port)['https']), port)
        https = rendered()['https']
        line = '        proxy_pass http://127.0.0.1:9150;\n'
        self.assertEqual(https.count(line), 1)
        cases = {'the HTTP stage': rendered()['http'], 'nothing': '', 'None': None,
                 'doubled': https.replace(line, line + line),
                 'another host': https.replace(line, '        proxy_pass http://10.0.0.1:9150;\n'),
                 'another port': https.replace(line, '        proxy_pass http://127.0.0.1:9152;\n'),
                 'https upstream': https.replace(line, '        proxy_pass https://127.0.0.1:9150;\n'),
                 'a path': https.replace(line, '        proxy_pass http://127.0.0.1:9150/x;\n'),
                 'a variable': https.replace(line, '        proxy_pass $upstream;\n'),
                 'only in a comment': https.replace(line, '        # proxy_pass http://127.0.0.1:9150;\n')}
        for label, text in cases.items():
            with self.subTest(label):
                self.assertIsNone(install.proxied_port(text))

    def test_the_renderings_are_the_http_stage_once_and_the_https_stage_per_port(self):
        with mock.patch.object(install, 'rendered_vhosts', side_effect=lambda revision, port: rendered(port)):
            found = install.vhost_renderings(REVISION)
        # R7 said four; the HTTP stage names no upstream, so one rendering of it serves both ports: three contents
        self.assertEqual(len(found), 3)
        self.assertEqual(sorted((info['kind'], info['port']) for info in found.values()),
                         [('http', None), ('https', 9150), ('https', 9151)])
        for digest, info in found.items():
            self.assertEqual(digest, sha(info['text']))
        with self.assertRaisesRegex(install.InstallError, 'must be one of 9150, 9151'):
            install.upstream(9152)


class PortArgumentTests(unittest.TestCase):
    def test_the_incoming_web_differs_from_the_serving_one_in_its_name_and_port_alone(self):
        modes = {'astra': 'live', 'fable': 'disabled'}
        serving = install.service_args('web', IMAGE, REVISION, 'live', RULING, modes)
        incoming = install.service_args('web', IMAGE, REVISION, 'live', RULING, modes, name=NEXT, port=9151)
        self.assertEqual(flags(incoming, '--name'), [NEXT])
        self.assertEqual(flags(incoming, '-p'), ['127.0.0.1:9151:8000'])
        normalised = [WEB if part == NEXT else '127.0.0.1:9150:8000' if part == '127.0.0.1:9151:8000' else part
                      for part in incoming]
        self.assertEqual(normalised, serving)
        self.assertEqual(install.service_args('web', IMAGE, REVISION, 'live', RULING, modes, port=9150), serving)

    def test_the_worker_has_one_name_and_no_port(self):
        worker = install.service_args('worker', IMAGE, REVISION, 'disabled', '')
        self.assertEqual(install.service_args('worker', IMAGE, REVISION, 'disabled', '', port=9151), worker)
        self.assertEqual(flags(worker, '-p'), [])
        for name in (NEXT, WORKER + '-previous', 'cpt-studio-worker-2'):
            with self.subTest(name=name), self.assertRaises(install.InstallError):
                install.service_args('worker', IMAGE, REVISION, 'disabled', '', name=name)
        for name in (WEB + '-previous', 'cpt-studio-web-2', WORKER):
            with self.subTest(name=name), self.assertRaises(install.InstallError):
                install.service_args('web', IMAGE, REVISION, 'disabled', '', name=name)
        with self.assertRaises(install.InstallError):
            install.service_args('web', IMAGE, REVISION, 'disabled', '', port=9152)

    def test_published_port_and_the_other_port(self):
        def web(port, host_ip='127.0.0.1', extra=None):
            bindings = {'8000/tcp': [{'HostIp': host_ip, 'HostPort': str(port)}], **(extra or {})}
            return {'HostConfig': {'PortBindings': bindings}}
        self.assertEqual(install.published_port(web(9150)), 9150)
        self.assertEqual(install.published_port(web(9151)), 9151)
        for container in (web(9152), web(9150, '0.0.0.0'), web(9150, extra={'9000/tcp': []}), {}, None,
                          {'HostConfig': {'PortBindings': {'8000/tcp': []}}}):
            with self.subTest(container=container):
                self.assertIsNone(install.published_port(container))
        self.assertEqual((install.other_port(9150), install.other_port(9151)), (9151, 9150))


# --- the success path -------------------------------------------------------------------------------------------------

ACTS = ('recorder', 'run', 'wait', 'smoke', 'stop', 'rename', 'vhost', 'reload', 'https', 'drain', 'rm', 'start',
        'close', 'put_back', 'recompute')


class SuccessPathTests(TemporaryDirectoryTest):
    def test_the_exact_order_of_S1_to_S6_and_the_final_names(self):
        world = BlueGreenWorld(self.tmp)
        details, error = run_app(world)
        self.assertIsNone(error)
        self.assertEqual(world.acts(*ACTS), [
            ('recorder', 'start'),
            ('run', 'web', NEXT, 9151, IMAGE), ('wait', 'web', NEXT, 9151), ('smoke', 9151),          # S1
            ('stop', WORKER, '3600'), ('rename', WORKER, WORKER + '-previous'),                           # S2
            ('vhost', 'replace', 9151), ('reload', 9151), ('https', 9151, REVISION),                     # S3
            ('run', 'worker', WORKER, None, IMAGE), ('wait', 'worker', WORKER, None),                    # S4
            ('drain', 9150), ('stop', WEB, '30'), ('rename', WEB, WEB + '-previous'), ('rename', NEXT, WEB),  # S5
            ('recorder', 'stop'),
            ('recompute', IMAGE, 'all'), ('rm', WORKER + '-previous'), ('rm', WEB + '-previous')])     # S6
        self.assertEqual(world.names(), {WEB: (IMAGE, 9151, True), WORKER: (IMAGE, None, True)})
        self.assertEqual((world.nginx_port, world.file_port()), (9151, 9151))
        migrate = world.events.index(('oneshot', ('migrate',)))
        self.assertLess(migrate, world.events.index(('run', 'web', NEXT, 9151, IMAGE)))  # migrations first
        self.assertEqual(world.closes, [])  # nothing is closed on success
        self.assertEqual(details['ports'], {'from': 9150, 'to': 9151})
        self.assertEqual(details['mode'], 'blue-green')
        self.assertEqual(details['replacement']['mode'], 'blue-green')
        switch = details['switch']
        self.assertEqual((switch['vhost_sha_before'], switch['vhost_sha_after']),
                         (sha(world.confs[9150]['https']), sha(world.confs[9151]['https'])))
        self.assertEqual(details['drain']['bounded_out'], False)
        self.assertEqual(details['availability']['non_200_count'], 0)
        self.assertGreater(details['availability']['samples'], 20)
        self.assertEqual(sorted(details['steps']), ['S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'done'])
        self.assertEqual(details['replaced']['web']['revision'], OLD)
        self.assertEqual(details['replaced']['worker']['image'], OLD_IMAGE)
        self.assertIn('switched blue/green 9150 -> 9151', details['summary'])
        self.assertIn('0 not 200', details['summary'])

    def test_a_second_install_flips_back_to_9150(self):
        world = BlueGreenWorld(self.tmp)
        self.assertIsNone(run_app(world)[1])
        # the next install's own receipt directory holds its preflight; the same revision installs again
        world.events.clear()
        details, error = run_app(world)
        self.assertIsNone(error)
        self.assertEqual(details['ports'], {'from': 9151, 'to': 9150})
        self.assertEqual(world.names(), {WEB: (IMAGE, 9150, True), WORKER: (IMAGE, None, True)})
        self.assertEqual((world.nginx_port, world.file_port()), (9150, 9150))

    def test_the_receipt_through_main(self):
        world = BlueGreenWorld(self.tmp)
        receipts = self.tmp / 'receipts'
        receipts.mkdir(mode=0o700)
        os.chmod(receipts, 0o700)
        install.write_receipt(receipts, 'preflight', {'phase': 'preflight', 'ok': True, 'revision': REVISION,
                                                      'details': {'routing': {}, 'app_health': {'status': 200}}})
        output = io.StringIO()
        patches = world.patches() + [
            mock.patch.object(install, 'check_door', return_value={'declaration_commit': OTHER_COMMIT}),
            mock.patch.object(install, 'check_tree', return_value={'mode': 'exact'}),
            mock.patch('sys.stdout', output)]
        for patcher in patches:
            patcher.start()
        try:
            code = install.main(['--phase', 'app', '--revision', REVISION, '--receipts', str(receipts),
                                 '--coding-mode', 'disabled', '--billing', 'off',  # release 4 (RL-r1-0-4)
                                 '--speech-mode', 'disabled', '--note-mode', 'disabled'])  # release 4.2 (D682)
        finally:
            for patcher in reversed(patches):
                patcher.stop()
        printed = json.loads(output.getvalue().strip().splitlines()[-1])
        self.assertEqual((code, printed['ok']), (0, True), printed)
        record = json.loads(Path(printed['receipt']).read_text())
        for key in ('ports', 'switch', 'drain', 'availability', 'steps', 'replacement', 'smoke'):
            self.assertIn(key, record['details'])
        self.assertEqual(set(record['details']['availability']),
                         {'samples', 'statuses', 'releases_seen', 'non_200', 'non_200_count'})

    def test_a_host_where_nothing_is_served_through_the_vhost_is_swapped_as_before(self):
        for case in ('no vhost', 'http stage', 'https stage, no running web'):
            world = BlueGreenWorld(self.tmp)
            world.checking = False
            if case == 'http stage':
                world.vhost_text = world.confs[9150]['http']
            elif case == 'https stage, no running web':
                world.containers[WEB]['running'] = False
            with self.subTest(case=case):
                patches = world.patches()
                if case == 'no vhost':
                    patches.append(mock.patch.object(install, 'vhost_state', return_value={
                        'file_exists': False, 'file_sha256': None, 'link_exists': False, 'link_target': None}))
                for patcher in patches:
                    patcher.start()
                try:
                    with mock.patch.object(install, 'swap_services',
                                           return_value={'started': {}, 'replaced': {}}) as swap, \
                            mock.patch.object(install, 'switch_services') as switch:
                        details = install.phase_app(install.Context(app_args(self.tmp), self.tmp))
                finally:
                    for patcher in reversed(patches):
                        patcher.stop()
                switch.assert_not_called()
                self.assertEqual(swap.call_args.kwargs, {'port': 9150})
                self.assertEqual(details['replacement']['mode'], 'fresh')


OTHER_COMMIT = 'e' * 40


# --- the failure matrix: one test per row -----------------------------------------------------------------------------

class FailureArmTests(TemporaryDirectoryTest):
    """Each arm runs the REAL undo; the world's invariant held after every call of it (or the test would have failed
    inside the fake), and each test asserts where it ended: which web serves, which worker runs or is held, the vhost
    bytes, and what was closed."""

    def failed(self, world):
        details, error = run_app(world)
        self.assertIsNone(details, 'the phase passed')
        self.assertIsInstance(error, install.InstallError)
        world.invariant()
        return str(error), error.details or {}

    def assert_old_pair_serves(self, world, *, worker_running=True):
        self.assertEqual(world.names(), {WEB: (OLD_IMAGE, 9150, True), WORKER: (OLD_IMAGE, None, worker_running)})
        self.assertEqual((world.nginx_port, world.file_port()), (9150, 9150))
        self.assertEqual(world.vhost_text, world.confs[9150]['https'])  # the exact bytes

    def test_s1_an_incoming_web_that_is_not_healthy_is_removed_and_nothing_else_changes(self):
        world = BlueGreenWorld(self.tmp)
        world.unhealthy.add(NEXT)
        message, details = self.failed(world)
        self.assert_old_pair_serves(world)
        self.assertIn('nothing else changed', message)
        self.assertEqual(details['failed_at'], 'S1')
        self.assertEqual(world.acts('stop', 'reload', 'close', 'vhost'), [('stop', NEXT, '30')])
        self.assertEqual(details['availability']['non_200_count'], 0)
        self.assertEqual(details['left']['vhost_port'], 9150)

    def test_s1_a_smoke_check_that_fails_removes_the_incoming_web(self):
        world = BlueGreenWorld(self.tmp)
        world.fail[('smoke',)] = install.InstallError('The incoming web did not serve its own pages: /login/ answered 500')
        message, details = self.failed(world)
        self.assert_old_pair_serves(world)
        self.assertIn('/login/ answered 500', message)
        self.assertNotIn(('stop', WORKER, '3600'), world.events)

    def test_s2_a_worker_rename_that_fails_restarts_the_old_worker(self):
        world = BlueGreenWorld(self.tmp)
        world.fail[('rename', WORKER, WORKER + '-previous')] = install.InstallError('docker rename failed')
        message, details = self.failed(world)
        self.assert_old_pair_serves(world)
        self.assertEqual(details['failed_at'], 'S2')
        self.assertIn(('start', WORKER), world.events)  # park's own restart
        self.assertEqual(world.closes, [])
        self.assertNotIn(NEXT, world.containers)

    def test_s3_nginx_t_failing_after_the_change_restores_the_bytes_and_resumes_the_old_worker(self):
        for label, answers in (('nginx -t fails', [{}, {'ok': False}]),
                               ('a new warning', [{}, {'warnings': ['conflicting server name "x"']}])):
            with self.subTest(label):
                world = BlueGreenWorld(self.tmp)
                world.nginx_answers = answers
                message, details = self.failed(world)
                self.assert_old_pair_serves(world)
                self.assertEqual(world.acts('reload'), [])  # never reloaded with the change
                self.assertEqual([close['kinds'] for close in world.closes], [KINDS_OLD])  # the old worker's kinds
                self.assertEqual(world.closes[0]['image'], IMAGE)  # in the new image, as every undo's close
                self.assertNotIn(('drain', 9151), world.events)  # it took no traffic
                self.assertIn('the vhost was put back', message)

    def test_s3_a_failed_verification_after_the_reload_drains_the_incoming_web_before_removing_it(self):
        world = BlueGreenWorld(self.tmp)
        world.fail[('https', 9151)] = install.InstallError('https://cpt.quillmd.com/health/ did not serve it')
        message, details = self.failed(world)
        self.assert_old_pair_serves(world)
        # the restore's reload, then the undo's own (refute-r2 L6-1): nginx proven back on the old web before anything
        self.assertEqual(world.acts('reload'), [('reload', 9151), ('reload', 9150), ('reload', 9150)])
        proven = world.events.index(('health', 9150, OLD))
        drain, stop = world.events.index(('drain', 9151)), world.events.index(('stop', NEXT, '30'))
        remove = world.events.index(('rm', NEXT))
        self.assertLess(proven, drain)
        self.assertLess(drain, stop)
        self.assertTrue(details['settle']['proven'])
        # closed when the file was put back, and again once the incoming web was drained (refute-r2 L6-3) AND stopped
        # (refute-r3 D-6: a request still held to it could queue a stage after a close that came before its stop)
        self.assertEqual(len(world.closes), 2)
        closes = [index for index, event in enumerate(world.events) if event[0] == 'close']
        self.assertLess(proven, closes[0])
        self.assertLess(closes[0], drain)
        self.assertLess(stop, closes[1])
        self.assertLess(closes[1], remove)
        self.assertGreaterEqual(world.closes[0]['since'], dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc))
        self.assertGreaterEqual(world.closes[1]['since'], world.closes[0]['since'])
        self.assertEqual(world.put_backs, [OLD_IMAGE, OLD_IMAGE])  # the old pair's own derivation, both times
        self.assertEqual(details['availability']['non_200_count'], 0)

    def test_s3_a_reload_that_fails_is_treated_as_possibly_applied(self):
        # refute-r2 L6-1: whatever the reload call answered, systemd may have taken the job, so the restored file is
        # reloaded too, and the undo reloads it once more and proves nginx runs it before the incoming web goes
        world = BlueGreenWorld(self.tmp)
        world.fail[('reload',)] = install.InstallError('sudo systemctl reload nginx failed with exit 1.')
        message, details = self.failed(world)
        self.assert_old_pair_serves(world)
        self.assertEqual(world.acts('reload'), [('reload', 9151), ('reload', 9150), ('reload', 9150)])
        self.assertTrue(details['settle']['proven'])
        self.assertLess(world.events.index(('drain', 9151)), world.events.index(('stop', NEXT, '30')))
        self.assertIn('nginx proven to run it again', message)

    def test_s3_acting_hazards_hold_the_old_worker_and_shown_ones_are_named_only(self):
        world = BlueGreenWorld(self.tmp)
        world.fail[('https', 9151)] = install.InstallError('it did not serve')
        world.close_answer = {'closed': 1, 'kinds': [], 'hazards': {'e1': ['unknown'], 'e2': ['participant']},
                              'relabel': []}
        message, details = self.failed(world)
        self.assert_old_pair_serves(world, worker_running=False)
        self.assertNotIn(('start', WORKER), world.events)
        self.assertIn('It is held - nothing can be sent', message)
        self.assertIn('unknown 1', message)
        self.assertIn('participant 1', message)

    def test_s4_an_unstable_new_worker_switches_back_without_interrupting_the_site(self):
        world = BlueGreenWorld(self.tmp)
        world.unhealthy.add(WORKER)
        message, details = self.failed(world)
        self.assert_old_pair_serves(world)
        self.assertEqual(world.acts('reload'), [('reload', 9151), ('reload', 9150)])
        order = [world.events.index(event) for event in (
            ('stop', WORKER, '3600'), ('close', IMAGE, tuple(KINDS_OLD)), ('put_back', OLD_IMAGE), ('reload', 9150),
            ('https', 9150, OLD), ('drain', 9151), ('stop', NEXT, '30'), ('rename', WORKER + '-previous', WORKER),
            ('start', WORKER))]
        self.assertEqual(order, sorted(order))
        self.assertIn('the vhost was switched back', message)
        self.assertEqual(details['failed_at'], 'S4')
        self.assertEqual(details['availability']['non_200_count'], 0)

    def test_s4_shown_hazards_keep_the_new_web_serving_with_nothing_processed(self):
        world = BlueGreenWorld(self.tmp)
        world.unhealthy.add(WORKER)
        world.close_answer = {'closed': 1, 'kinds': [], 'hazards': {'e1': ['participant']}, 'relabel': []}
        message, details = self.failed(world)
        self.assertEqual(world.names(), {NEXT: (IMAGE, 9151, True), WEB: (OLD_IMAGE, 9150, True),
                                         WORKER: (IMAGE, None, False), WORKER + '-previous': (OLD_IMAGE, None, False)})
        self.assertEqual((world.nginx_port, world.file_port()), (9151, 9151))
        self.assertEqual(world.acts('reload'), [('reload', 9151)])  # no switch back
        self.assertIn('the new web keeps serving on 9151', message)
        self.assertIn('participant 1', message)

    def test_s4_acting_hazards_switch_back_and_hold_the_old_worker(self):
        world = BlueGreenWorld(self.tmp)
        world.unhealthy.add(WORKER)
        world.close_answer = {'closed': 1, 'kinds': [], 'hazards': {'e1': ['outcome']}, 'relabel': []}
        message, details = self.failed(world)
        self.assert_old_pair_serves(world, worker_running=False)
        self.assertIn('It is held - nothing can be sent', message)

    def test_s4_a_close_that_fails_keeps_the_new_web_serving(self):
        world = BlueGreenWorld(self.tmp)
        world.unhealthy.add(WORKER)
        world.fail[('close',)] = install.InstallError('Closing the stages failed (exit 1).')
        message, details = self.failed(world)
        self.assertEqual((world.nginx_port, world.file_port()), (9151, 9151))
        # refute-r3 D-5: a close that raised may have committed first - never reported as having closed nothing
        self.assertIn('the close of the stages the new pair left open did not finish', message)
        self.assertIn('it may have closed some or all of them before it stopped', message)
        self.assertFalse(world.containers[WORKER]['running'])

    def test_s4_a_switch_back_that_fails_leaves_the_new_web_serving(self):
        world = BlueGreenWorld(self.tmp)
        world.unhealthy.add(WORKER)
        world.fail[('https', 9150)] = install.InstallError('it did not serve the old revision')
        message, details = self.failed(world)
        self.assertEqual((world.nginx_port, world.file_port()), (9151, 9151))
        self.assertEqual(world.vhost_text, world.confs[9151]['https'])
        self.assertIn('the switch back to the old web failed', message)
        self.assertIn('rerun --phase app, which recomputes them', message)

    def test_s5_a_rename_that_fails_leaves_the_new_pair_serving_and_says_what_is_left(self):
        world = BlueGreenWorld(self.tmp)
        world.fail[('rename', NEXT, WEB)] = install.InstallError('docker rename failed')
        message, details = self.failed(world)
        self.assertEqual((world.nginx_port, world.file_port()), (9151, 9151))
        self.assertEqual(world.names(), {NEXT: (IMAGE, 9151, True), WEB + '-previous': (OLD_IMAGE, 9150, False),
                                         WORKER: (IMAGE, None, True), WORKER + '-previous': (OLD_IMAGE, None, False)})
        self.assertIn('the incoming pair serves', message)
        self.assertNotIn(('recompute', IMAGE, 'all'), world.events)  # S6 never ran
        self.assertEqual(details['left']['containers'][NEXT]['port'], 9151)

    def test_s6_a_recompute_that_fails_says_the_parked_pair_is_left(self):
        world = BlueGreenWorld(self.tmp)
        world.fail[('recompute', IMAGE, 'all')] = install.InstallError('Recomputing the stored list states failed')
        message, details = self.failed(world)
        self.assertEqual((world.nginx_port, world.file_port()), (9151, 9151))
        self.assertIn('the stored list states were not recomputed', message)
        self.assertIn('the previous pair is still parked', message)

    def test_a_plan_refusal_changes_nothing(self):
        cases = {
            'the idle port is held': lambda world: world.add('foreign-web', 'web', 'sha256:' + 'f' * 64, OLD,
                                                             port=9151),
            'an incoming web is left': lambda world: world.add(NEXT, 'web', IMAGE, REVISION, port=9152,
                                                               running=False),
            'a parked worker is left': lambda world: world.add(WORKER + '-previous', 'worker', OLD_IMAGE, OLD,
                                                               running=False),
            'the vhost names another port than the web': lambda world: world.containers[WEB].update(port=9151),
            'the vhost is not ours': lambda world: setattr(world, 'vhost_text', world.confs[9150]['https'] + '#\n'),
            'the web carries no revision label': lambda world: world.containers[WEB].update(revision=''),
        }
        for label, change in cases.items():
            world = BlueGreenWorld(self.tmp)
            world.checking = False
            change(world)
            with self.subTest(label):
                details, error = run_app(world)
                self.assertIsInstance(error, install.InstallError)
                self.assertIn('nothing was started or stopped', str(error))
                self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost', 'reload', 'rm'), [])

    def test_without_a_preflight_receipt_the_switch_is_refused_before_anything_starts(self):
        world = BlueGreenWorld(self.tmp)
        for path in self.tmp.glob('preflight-*.json'):
            path.unlink()
        details, error = run_app(world)
        self.assertIn('No successful --phase preflight receipt', str(error))
        self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost', 'reload'), [])


# --- an interrupt at every fake call ------------------------------------------------------------------------------------

class InterruptAtEveryStepTests(TemporaryDirectoryTest):
    def test_ctrl_c_at_any_call_leaves_a_healthy_web_behind_the_vhost_and_says_what_is_left(self):
        clean = BlueGreenWorld(self.tmp)
        self.assertIsNone(run_app(clean)[1])
        total = clean.calls
        self.assertGreater(total, 40)
        outcomes = {'refused before acting': 0, 'undone or reported': 0, 'installed': 0}
        for k in range(1, total + 1):
            for path in self.tmp.glob('*.json'):
                path.unlink()
            for path in self.tmp.glob('*.log'):
                path.unlink()
            world = BlueGreenWorld(self.tmp)
            world.interrupt_at = k
            with self.subTest(call=k):
                try:
                    details, error = run_app(world)
                except KeyboardInterrupt:
                    # only before anything acted: the incoming web was never started
                    self.assertFalse([event for event in world.events if event[0] == 'run'], world.events[-3:])
                    outcomes['refused before acting'] += 1
                    world.invariant()
                    continue
                world.invariant()  # I-web, I-worker after the handling, whatever was left
                if error is None:
                    outcomes['installed'] += 1  # the interrupt landed in a call whose failure is recorded, not raised
                    continue
                outcomes['undone or reported'] += 1
                self.assertTrue(str(error))
                inside = error.details is not None and 'left' in error.details
                self.assertTrue(inside or 'web and worker running' in str(error), str(error))
        self.assertEqual(outcomes['installed'], 0)  # a Ctrl-C is never swallowed: the receipt says what is left
        self.assertGreater(outcomes['undone or reported'], 20)
        self.assertGreater(outcomes['refused before acting'], 5)


class StopTimeoutBlueGreenTests(TemporaryDirectoryTest):
    def test_no_path_stops_a_worker_with_less_than_600_seconds(self):
        worlds = []
        for fault in (None, 'S3', 'S4'):
            world = BlueGreenWorld(self.tmp)
            if fault == 'S3':
                world.fail[('https', 9151)] = install.InstallError('it did not serve')
            elif fault == 'S4':
                world.unhealthy.add(WORKER)
            run_app(world)
            worlds.append(world)
        for world in worlds:
            for event in world.acts('stop'):
                name, seconds = event[1], event[2]
                if name.startswith(WORKER):
                    self.assertEqual(seconds, '3600', event)  # the Fable coding build; 1800 since round r3 (D322 (4))
                else:
                    self.assertEqual(seconds, '30', event)


# --- the drain ------------------------------------------------------------------------------------------------------------

class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class DrainTests(unittest.TestCase):
    def drain(self, connections=lambda t: 0, shutting=lambda t: 0, visible=lambda t: 5, **bounds):
        clock = FakeClock()
        start = clock.now
        result = install.drain_web(9150, clock=clock, sleep=clock.sleep,
                                   sample=lambda: connections(clock.now - start),
                                   nginx=lambda: {'visible': visible(clock.now - start),
                                                  'shutting_down': shutting(clock.now - start)}, **bounds)
        return result, clock.now - start

    def test_it_waits_at_least_the_minimum_even_when_quiet_from_the_start(self):
        result, waited = self.drain()
        self.assertEqual((result['bounded_out'], waited), (False, install.DRAIN_MIN_SECONDS))
        self.assertEqual(result['seconds'], install.DRAIN_MIN_SECONDS)
        self.assertGreater(install.DRAIN_MIN_SECONDS, 120)  # above gunicorn's request timeout
        gunicorn = (APP_ROOT / 'deploy' / 'gunicorn.conf.py').read_text()
        self.assertIn('timeout = 120\n', gunicorn)

    def test_it_needs_quiet_consecutive_samples_after_the_last_connection(self):
        result, waited = self.drain(connections=lambda t: 1 if t <= 200 else 0)
        self.assertFalse(result['bounded_out'])
        self.assertEqual(waited, 201 + install.DRAIN_QUIET_SECONDS - 1)  # 10 quiet samples, one second apart
        self.assertEqual(result['connections'], 1)
        # a single busy sample inside the quiet run starts it again
        result, waited = self.drain(connections=lambda t: 1 if t <= 200 or t == 205 else 0)
        self.assertEqual(waited, 206 + install.DRAIN_QUIET_SECONDS - 1)

    def test_an_nginx_worker_still_shutting_down_keeps_it_waiting(self):
        result, waited = self.drain(shutting=lambda t: 1 if t < 300 else 0)
        self.assertEqual(waited, 300 + install.DRAIN_QUIET_SECONDS - 1)
        self.assertEqual(result['shutting_down'], 1)

    def test_it_gives_up_at_the_maximum_and_says_so(self):
        result, waited = self.drain(connections=lambda t: 3)
        self.assertEqual((result['bounded_out'], waited), (True, install.DRAIN_MAX_SECONDS))
        self.assertEqual(result['last'], {'connections': 3, 'shutting_down': 0})

    def test_what_cannot_be_told_counts_as_busy(self):
        # no nginx process seen at all (another mount namespace, a hidden /proc): never read as none shutting down
        result, waited = self.drain(visible=lambda t: 0)
        self.assertTrue(result['bounded_out'])
        self.assertEqual(result['nginx_unseen'], result['samples'])

        def broken():
            raise OSError('unreadable')
        clock = FakeClock()
        result = install.drain_web(9150, clock=clock, sleep=clock.sleep, sample=broken,
                                   nginx=lambda: {'visible': 2, 'shutting_down': 0})
        self.assertTrue(result['bounded_out'])
        self.assertEqual(result['unreadable'], result['samples'])

    def test_the_tcp_parsing_is_shared_with_listening_ports(self):
        tcp = ('  sl  local_address rem_address   st tx_queue\n'
               '   0: 0100007F:23BE 00000000:0000 0A 00000000\n'      # 127.0.0.1:9150 listening (docker-proxy)
               '   1: 0100007F:23BE 0100007F:C350 01 00000000\n'      # docker-proxy's side of a proxied request
               '   2: 0100007F:C351 0100007F:23BE 01 00000000\n'      # nginx's side of it
               '   3: 0100007F:C352 0100007F:23BE 06 00000000\n'      # time-wait: finished
               '   4: 0100007F:C353 0100007F:23BF 02 00000000\n'      # opening to 9151
               '   5: 0100007F:C354 0100007F:23BE 08 00000000\n')     # close-wait: the request ended
        tcp6 = ('  sl  local_address                         remote_address                        st\n'
                '   0: 0000000000000000FFFF00000100007F:C355 0000000000000000FFFF00000100007F:23BE 03\n')
        self.assertEqual(install.listening_ports([tcp, tcp6]), {9150})
        self.assertEqual(install.active_connections(9150, [tcp, tcp6]), 3)
        self.assertEqual(install.active_connections(9151, [tcp, tcp6]), 1)
        self.assertEqual(install.active_connections(9146, [tcp, tcp6]), 0)
        self.assertEqual(sorted(install.tcp_entries([tcp]))[0], (0x23BE, 0, '0A'))
        with mock.patch.object(install, 'proc_net_texts', return_value=[tcp, tcp6]):
            self.assertEqual(install.established_to(9150), 3)
            self.assertEqual(install.host_listening_ports(), {9150})


class NginxProcessTests(TemporaryDirectoryTest):
    def process(self, pid, cmdline, parent):
        (self.tmp / str(pid)).mkdir()
        (self.tmp / str(pid) / 'cmdline').write_bytes(cmdline)
        (self.tmp / str(pid) / 'stat').write_text(f'{pid} (nginx) S {parent} {pid} {pid} 0 -1\n')

    def test_only_the_host_master_s_workers_count_and_shutting_down_is_read_from_their_titles(self):
        self.process(100, b'nginx: master process /usr/sbin/nginx -g daemon on; master_process on;', 1)
        self.process(101, b'nginx: worker process' + b' ' * 40, 100)
        self.process(102, b'nginx: worker process is shutting down' + b'\0' * 8, 100)
        self.process(200, b'nginx: worker process is shutting down', 199)   # a co-tenant's container nginx
        self.process(300, b'python3 -m something nginx: worker process is shutting down', 100)
        (self.tmp / 'self').mkdir()
        (self.tmp / '400').mkdir()  # ended mid-scan: no cmdline
        pid_file = self.tmp / 'nginx.pid'
        pid_file.write_text('100\n')
        self.assertEqual(install.nginx_processes(self.tmp, pid_file),
                         {'visible': 3, 'shutting_down': 1, 'master': 100})
        # no readable pid file: every nginx process counts, which can only lengthen a drain
        self.assertEqual(install.nginx_processes(self.tmp, self.tmp / 'missing.pid'),
                         {'visible': 4, 'shutting_down': 2, 'master': None})


# --- the availability record ------------------------------------------------------------------------------------------

class AvailabilityRecorderTests(unittest.TestCase):
    def test_each_sample_is_counted_by_status_with_the_releases_in_the_order_seen(self):
        answers = iter([{'status': 200, 'json': {'release': OLD}}, {'status': 200, 'json': {'release': OLD}},
                        {'status': 503}, {'error': 'ConnectionResetError'}, {'status': 200, 'json': {'release': REVISION}}])
        recorder = install.AvailabilityRecorder(check=lambda: next(answers))
        for _ in range(5):
            recorder.sample()

        def raises():
            raise RuntimeError('boom')
        recorder.check = raises
        recorder.sample()
        record = recorder.stop()
        self.assertEqual(record['samples'], 6)
        self.assertEqual(record['statuses'], {'200': 3, '503': 1, 'error': 2})
        self.assertEqual(record['releases_seen'], [OLD, REVISION])
        self.assertEqual(record['non_200_count'], 3)
        self.assertEqual([(entry['status'], entry['error']) for entry in record['non_200']],
                         [(503, None), (None, 'ConnectionResetError'), (None, 'RuntimeError')])
        self.assertTrue(all(entry['at'].endswith('Z') for entry in record['non_200']))

    def test_the_kept_samples_are_bounded_and_all_are_counted(self):
        recorder = install.AvailabilityRecorder(check=lambda: {'status': 502})
        for _ in range(install.AVAILABILITY_KEPT + 7):
            recorder.sample()
        record = recorder.stop()
        self.assertEqual((len(record['non_200']), record['non_200_count']),
                         (install.AVAILABILITY_KEPT, install.AVAILABILITY_KEPT + 7))

    def test_the_thread_samples_until_stopped_and_ends(self):
        seen = []
        recorder = install.AvailabilityRecorder(interval=0.01, check=lambda: seen.append(1) or {'status': 200})
        recorder.start()
        deadline = time.monotonic() + 5
        while len(seen) < 3 and time.monotonic() < deadline:
            time.sleep(0.01)
        record = recorder.stop()
        self.assertGreaterEqual(record['samples'], 3)
        self.assertFalse(recorder._thread.is_alive())
        self.assertEqual(record['interval_seconds'], 0.01)
        self.assertTrue(record['started_at'] and record['finished_at'])
        count = len(seen)
        time.sleep(0.05)
        self.assertEqual(len(seen), count)  # nothing after stop

    def test_the_default_check_is_the_public_health_path(self):
        with mock.patch.object(install, 'probe', return_value={'status': 200}) as probe:
            install.AvailabilityRecorder().sample()
        probe.assert_called_once_with('https', install.DOMAIN, '/health/', timeout=3)


# --- the incoming web's own pages ---------------------------------------------------------------------------------------

LOGIN_PAGE = (b'<!doctype html><html><head><link rel="icon" href="/static/studio/favicon.0a1b2c3d4e5f.svg" '
              b'type="image/svg+xml"><link rel="stylesheet" href="/static/studio/styles.9f8e7d6c5b4a.css">'
              b'</head><body><form method="post"></form></body></html>')


class _LoginHandler(http.server.BaseHTTPRequestHandler):
    statuses = {}
    page = LOGIN_PAGE
    seen = []

    def log_message(self, *args):
        pass

    def do_GET(self):
        type(self).seen.append((self.path, self.headers.get('X-Forwarded-Proto'), self.headers.get('Host')))
        if self.path == '/login/':
            body, status, kind = type(self).page, 200, 'text/html; charset=utf-8'
        else:
            body, status, kind = b'asset', type(self).statuses.get(self.path, 200), 'text/css'
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class SmokeWebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _LoginHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        _LoginHandler.statuses, _LoginHandler.page, _LoginHandler.seen = {}, LOGIN_PAGE, []

    def test_the_sign_in_page_and_every_static_file_it_names_answer_200(self):
        record = install.smoke_web(self.port)
        self.assertEqual(record['login']['status'], 200)
        self.assertEqual(record['assets'], {'/static/studio/favicon.0a1b2c3d4e5f.svg': 200,
                                            '/static/studio/styles.9f8e7d6c5b4a.css': 200})
        self.assertEqual({(path, proto, host) for path, proto, host in _LoginHandler.seen},
                         {('/login/', 'https', install.DOMAIN),
                          ('/static/studio/favicon.0a1b2c3d4e5f.svg', 'https', install.DOMAIN),
                          ('/static/studio/styles.9f8e7d6c5b4a.css', 'https', install.DOMAIN)})

    def test_a_missing_static_file_or_a_page_naming_none_is_refused(self):
        _LoginHandler.statuses = {'/static/studio/styles.9f8e7d6c5b4a.css': 404}
        with self.assertRaisesRegex(install.InstallError, 'styles.9f8e7d6c5b4a.css answered 404'):
            install.smoke_web(self.port)
        _LoginHandler.statuses, _LoginHandler.page = {}, b'<html><body>no assets</body></html>'
        with self.assertRaisesRegex(install.InstallError, 'names no static file'):
            install.smoke_web(self.port)

    def test_the_committed_sign_in_template_names_static_files(self):
        template = (APP_ROOT / 'studio' / 'templates' / 'studio' / 'login.html').read_text(encoding='utf-8')
        self.assertIn("{% static '", template)


# --- preflight's ports, and the vhost phases on either port ---------------------------------------------------------------

def container_on(port, *, running=True, role='web'):
    return {'Id': f'{role}-x', 'Image': IMAGE, 'State': {'Running': running},
            'Config': {'Labels': {install.LABEL: '1', install.ROLE_LABEL: role, install.REVISION_LABEL: REVISION}},
            'HostConfig': {'PortBindings': {'8000/tcp': [{'HostIp': '127.0.0.1', 'HostPort': str(port)}]}
                           if role == 'web' else {}}}


class PreflightPortTests(unittest.TestCase):
    def layout(self, *, web_port=9150, listening=(9150,), holders=None, leftover=False, vhost=None):
        containers = {WEB: container_on(web_port) if web_port else None, NEXT: container_on(9151) if leftover else None}
        holders = holders or {9150: [WEB], 9151: [WEB]}
        with mock.patch.object(install, 'inspect', side_effect=lambda kind, name: containers.get(name)), \
                mock.patch.object(install, 'host_listening_ports', return_value=set(listening)), \
                mock.patch.object(install, 'published_by', side_effect=lambda port: holders.get(port, [])), \
                mock.patch.object(install, 'live_vhost_bytes', return_value=vhost):
            return install.web_port_layout()

    def test_the_active_port_held_by_the_web_and_the_idle_one_free_pass(self):
        for port in install.WEB_PORTS:
            with self.subTest(port=port):
                found = self.layout(web_port=port, listening=(port, 22))
                self.assertEqual(found, {'active': port, 'idle': install.other_port(port), 'problems': []})
        # a fresh host: no web, no vhost, nothing listening
        self.assertEqual(self.layout(web_port=None, listening=()), {'active': 9150, 'idle': 9151, 'problems': []})
        # no web container, but the live HTTPS stage names 9151: that is the active port
        self.assertEqual(self.layout(web_port=None, listening=(), vhost=rendered(9151)['https'].encode())['active'],
                         9151)

    def test_a_held_idle_port_or_a_leftover_incoming_web_refuses(self):
        held = self.layout(listening=(9150, 9151), holders={9150: [WEB], 9151: ['someone-else']})
        self.assertEqual(held['problems'], ["port 9151 is in use by ['someone-else'] (the incoming web's port must "
                                            "be free)"])
        foreign = self.layout(listening=(9150,), holders={9150: ['someone-else']})
        self.assertEqual(foreign['problems'], ["port 9150 is in use by ['someone-else']"])
        left = self.layout(leftover=True)
        self.assertEqual(left['problems'], [f'{NEXT} is left from an interrupted app (ops/INSTALL.md, Recovery notes)'])


class VerifyAndVhostPhaseTests(TemporaryDirectoryTest):
    def ctx(self, phase):
        return install.Context(SimpleNamespace(phase=phase, revision=REVISION, receipts=str(self.tmp)), self.tmp)

    def receipt(self, phase, details=None, revision=REVISION, ok=True):
        install.write_receipt(self.tmp, phase, {'phase': phase, 'ok': ok, 'revision': revision,
                                                'details': details or {}})

    def renderings(self):
        return mock.patch.object(install, 'rendered_vhosts', side_effect=lambda revision, port=9150: rendered(port))

    def state(self, text):
        return {'file_exists': True, 'file_sha256': sha(text), 'link_exists': True,
                'link_target': install.VHOST_LINK_TARGET}

    def verify(self, vhost_text, web_port=9151, quillmd_now=install.QUILLMD_VHOST_AFTER,
               quillmd_baseline=install.QUILLMD_VHOST_AFTER, converter=None):
        # this revision's stage names admin.quillmd.com (D396 release 2): the quillmd vhost it couples is the after state
        files = {'available': {'quillmd': quillmd_baseline, install.VHOST_NAME: '1' * 64},
                 'enabled': {'quillmd': 'quillmd', install.VHOST_NAME: install.VHOST_LINK_TARGET},
                 'nginx_conf_sha256': '2' * 64, 'conf_d': {}}
        self.receipt('preflight', {'nginx_files': files, 'routing': {}, 'app_health': {'status': 200},
                                   'cotenants': {'ok': True}, 'containers': {}, 'volumes': ['v'],
                                   'letsencrypt': {'renewal': {}, 'live': {}}})
        current = {**files, 'available': {**files['available'], 'quillmd': quillmd_now,
                                          install.VHOST_NAME: sha(vhost_text)}}
        running = {WEB: container_on(web_port), WORKER: container_on(None, role='worker'),
                   install.DB_CONTAINER: {'State': {'Running': True}, 'Id': 'db'}, install.CONVERTER: converter}
        problems, real = {}, install.service_problems  # the converter given is judged by the real one
        with self.renderings(), \
                mock.patch.object(test_install, 'CONVERTER_REVISIONS', {REVISION} if converter else set()), \
                mock.patch.object(install, 'installed_image', return_value=IMAGE), \
                mock.patch.object(install, 'nginx_file_state', return_value=current), \
                mock.patch.object(install, 'live_vhost_bytes', return_value=vhost_text.encode()), \
                mock.patch.object(install, 'ingress_checks', return_value=[]), \
                mock.patch.object(install, 'cotenant_check', return_value={'ok': True}), \
                mock.patch.object(install, 'containers', return_value={}), \
                mock.patch.object(install, 'volumes', return_value=['v']), \
                mock.patch.object(install, 'le_state', return_value={'renewal': {}, 'live': {}}), \
                mock.patch.object(install, 'inspect', side_effect=lambda kind, name: running.get(name) or (
                    {} if kind == 'image' else None)), \
                mock.patch.object(install, 'db_container_problems', return_value=[]), \
                mock.patch.object(install, 'db_cgroup', return_value=DB_CGROUP_OK), \
                mock.patch.object(install, 'db_settings_shown', return_value=dict(install.DB_LOG_SETTINGS)), \
                mock.patch.object(install, 'service_problems', side_effect=lambda c, role, image, port=None:
                                  real(c, role, image) if role == 'converter' else
                                  (problems.setdefault(role, port), [])[1]), \
                mock.patch.object(install, 'https_checks', return_value=([], {})), \
                mock.patch.object(install, 'acme_probe', side_effect=lambda ctx, label, host=install.DOMAIN: {
                    'passed': True, 'probe_removed': True, 'host': host}), \
                mock.patch.object(install, 'foreign_uid_tasks', return_value=0), \
                mock.patch.object(install, 'own_service_ids', return_value=[]):
            return install.phase_verify(self.ctx('verify')), problems

    def test_verify_accepts_the_9151_rendering_with_the_web_on_9151_and_checks_that_port(self):
        details, checked = self.verify(rendered(9151)['https'])
        self.assertIn('verified', details['summary'])
        self.assertEqual(details['web_port'], 9151)
        self.assertEqual(checked['web'], 9151)  # service_problems got the port the vhost names

    def test_verify_refuses_a_third_content_and_a_web_on_another_port(self):
        with self.assertRaisesRegex(install.InstallError, 'sites-available differs'):
            self.verify(rendered(9151)['https'] + '# edited\n')
        with self.assertRaisesRegex(install.InstallError, 'which the running cpt-studio-web does not publish'):
            self.verify(rendered(9151)['https'], web_port=9150)

    def test_verify_refuses_a_healthy_converter_whose_swap_limit_the_hosts_next_reload_lifts(self):
        # release 5.2 (R52-3): the equal numbers an earlier release gave are no lasting limit (install.no_swap)
        from test_install_converter import converter_container  # here: that module imports this one
        details, checked = self.verify(rendered(9151)['https'], converter=converter_container())
        self.assertIn('verified', details['summary'])
        with self.assertRaisesRegex(install.InstallError, 'cpt-studio-converter: its memory limit allows swap'):
            self.verify(rendered(9151)['https'], converter=converter_container(
                **{'HostConfig.MemorySwap': 1536 * 2 ** 20}))

    def test_cert_accepts_either_rendering_and_refuses_a_third(self):
        self.receipt('http-vhost')
        le = {'accounts': ['one', 'two'], 'live': {}, 'renewal': {}, 'dirs': {}}
        dns = [(2, 1, 6, '', (install.PUBLIC_IPV4, 80))]
        for text, expected in ((rendered(9151)['https'], 'Exactly one existing ACME account'),
                               (rendered(9150)['http'], 'Exactly one existing ACME account'),
                               (rendered(9151)['https'] + '#\n', 'not a stage this installer wrote')):
            with self.subTest(expected=expected), self.renderings(), \
                    mock.patch.object(install, 'vhost_state', return_value=self.state(text)), \
                    mock.patch.object(install.socket, 'getaddrinfo', return_value=dns), \
                    mock.patch.object(install, 'le_state', return_value=le), \
                    mock.patch.object(install, 'run_helper') as helper, \
                    self.assertRaisesRegex(install.InstallError, expected):
                install.phase_cert(self.ctx('cert'))
            helper.assert_not_called()

    def https_vhost(self, text, web_port, coupling='after'):
        self.receipt('preflight', {'routing': {}, 'app_health': {'status': 200}})
        self.receipt('cert')
        operations = []

        def publish(ctx, apply, undo, verify):
            apply()
            return {}
        with self.renderings(), \
                mock.patch.object(install, 'vhost_state', return_value=self.state(text)), \
                mock.patch.object(install, 'live_vhost_bytes', return_value=text.encode()), \
                mock.patch.object(install, 'read_coupling', return_value=coupled(coupling)), \
                mock.patch.object(install, 'le_state', return_value={'live': {install.CERT_NAME: {
                    'fullchain.pem': True, 'privkey.pem': True}}}), \
                mock.patch.object(install, 'inspect', side_effect=lambda kind, name: container_on(web_port)
                                  if name == WEB else None), \
                mock.patch.object(install, 'publish_vhost', side_effect=publish), \
                mock.patch.object(install, 'https_checks', return_value=([], {})), \
                mock.patch.object(install, 'probe', return_value={'status': 301, 'headers': {
                    'location': [f'https://{install.DOMAIN}/']}}), \
                mock.patch.object(install, 'acme_probe', return_value={'passed': True, 'probe_removed': True}), \
                mock.patch.object(install, 'ingress_checks', return_value=[]), \
                mock.patch.object(install, 'vhost_operation', side_effect=lambda op, **kw: operations.append(
                    (op, kw))):
            return install.phase_https_vhost(self.ctx('https-vhost')), operations

    def test_https_vhost_republishes_in_place_for_the_port_the_running_web_publishes(self):
        # Since release 2 of the admin move (the design: a later template change is an in-place replace between two
        # stages that both name admin; refutation INSTALLER-1) https-vhost replaces an earlier revision's HTTPS stage
        # in place; the first HTTPS stage - over the HTTP stage, or over a stage naming no admin host - is the ingress's.
        earlier = rendered(9151)['https'].replace('client_max_body_size 20m;', 'client_max_body_size 25m;')
        self.receipt('app', {'switch': {'vhost_sha_after': sha(earlier)}}, revision=OLD)
        details, operations = self.https_vhost(earlier, 9151)
        self.assertEqual(operations, [('replace', {'expected_sha256': sha(earlier), 'content': base64.b64encode(
            rendered(9151)['https'].encode()).decode()})])
        self.assertEqual((details['upstream_port'], details['vhost_sha256'], details['replaced']),
                         (9151, sha(rendered(9151)['https']), {'sha256': sha(earlier), 'recorded_by': OLD}))
        details, operations = self.https_vhost(rendered(9151)['https'], 9151)
        self.assertEqual((details['already_installed'], operations), (True, []))
        with self.assertRaisesRegex(install.InstallError, 'for another port than 9151'):
            self.https_vhost(rendered(9150)['https'], 9151)
        for text, coupling in ((rendered(9151)['http'], 'before'), (pre_admin(earlier), 'before')):
            self.receipt('app', {'switch': {'vhost_sha_after': sha(text)}}, revision=OLD)
            with self.assertRaisesRegex(install.InstallError, '--phase ingress') as caught:
                self.https_vhost(text, 9151, coupling=coupling)
            self.assertIn('Nothing was written', str(caught.exception))
        for coupling in ('before', 'both'):  # a stage naming admin while the quillmd vhost still does: never written on
            with self.assertRaisesRegex(install.InstallError, 'nothing was written'):
                self.https_vhost(earlier, 9151, coupling=coupling)

    def test_rollback_vhost_removes_a_stage_in_the_before_state_alone(self):
        self.receipt('preflight', {'routing': {}, 'app_health': {'status': 200}})
        earlier = pre_admin(rendered(9151)['https'])
        self.receipt('https-vhost', {'vhost_sha256': sha(earlier)}, revision=OLD)
        cases = ((rendered(9151)['http'], 'before', 'removed'), (earlier, 'before', 'removed'),
                 (rendered(9151)['http'] + '#\n', 'before', 'did not write'),
                 (rendered(9151)['https'], 'after', 'ingress-rollback'), (rendered(9150)['https'], 'after',
                                                                          'ingress-rollback'),
                 (rendered(9151)['https'], 'both', 'not coupled|half way'))
        for text, coupling, expected in cases:
            operations = []
            with self.subTest(coupling=coupling, expected=expected), self.renderings(), \
                    mock.patch.object(install, 'vhost_state', return_value=self.state(text)), \
                    mock.patch.object(install, 'live_vhost_bytes', return_value=text.encode()), \
                    mock.patch.object(install, 'read_coupling', return_value=coupled(coupling)), \
                    mock.patch.object(install, 'vhost_operation', side_effect=lambda op, **kw: operations.append(
                        (op, kw))), \
                    mock.patch.object(install, 'publish_vhost', side_effect=lambda ctx, apply, undo, verify:
                                      apply() or {}):
                if expected == 'removed':
                    install.phase_rollback_vhost(self.ctx('rollback-vhost'))
                    self.assertEqual(operations[0][0], 'remove')
                    self.assertEqual(sorted(operations[0][1]['allowed_sha256']),
                                     sorted({sha(rendered(9150)['http']), sha(rendered(9150)['https']),
                                             sha(rendered(9151)['https'])} | ({sha(earlier)} if text == earlier
                                                                             else set())))
                else:
                    with self.assertRaisesRegex(install.InstallError, expected):
                        install.phase_rollback_vhost(self.ctx('rollback-vhost'))
                    self.assertEqual(operations, [])

    def test_recorded_vhosts_read_the_switch_an_app_or_switch_back_receipt_made(self):
        after = sha(rendered(9151)['https'])
        self.receipt('app', {'switch': {'vhost_sha_after': after}}, revision=OLD)
        self.receipt('switch-back', {'switch': {'vhost_sha_after': 'f' * 64}})
        self.receipt('app', {'switch': {'vhost_sha_after': '9' * 64}}, ok=False)  # a failed one records nothing
        self.receipt('https-vhost', {'vhost_sha256': sha(rendered(9150)['https'])})
        found = install.recorded_vhosts(self.ctx('rollback-vhost'))
        self.assertEqual(found, {after: (OLD, 'https'), 'f' * 64: (REVISION, 'https'),
                                 sha(rendered(9150)['https']): (REVISION, 'https')})


# --- switch-back: the rollback that never stops the serving web ----------------------------------------------------------

def switch_back_args(tmp, **extra):
    values = dict(phase='switch-back', revision=REVISION, receipts=str(tmp), provider_mode='disabled',
                  authorization_ref='', astra_mode='disabled', fable_mode='disabled')
    values.update(extra)
    return SimpleNamespace(**values)


class SwitchBackTests(TemporaryDirectoryTest):
    def world(self, *, replaced=(OLD_IMAGE, OLD)):
        world = BlueGreenWorld(self.tmp, live=9151, serving=(REVISION, IMAGE))
        if replaced is not None:
            install.write_receipt(self.tmp, 'app', {'phase': 'app', 'ok': True, 'revision': REVISION, 'details': {
                'replaced': {'web': {'id': 'web-old', 'image': replaced[0], 'revision': replaced[1]},
                             'worker': {'id': 'worker-old', 'image': replaced[0], 'revision': replaced[1]}}}})
        return world

    def switch_back(self, world, args=None):
        patches = world.patches()
        for patcher in patches:
            patcher.start()
        try:
            return install.phase_switch_back(install.Context(args or switch_back_args(self.tmp), self.tmp)), None
        except install.InstallError as error:
            return None, error
        finally:
            for patcher in reversed(patches):
                patcher.stop()

    def test_the_switch_back_in_order_and_the_previous_pair_serving_after_it(self):
        world = self.world()
        details, error = self.switch_back(world)
        self.assertIsNone(error)
        self.assertEqual(world.acts(*ACTS), [
            ('recorder', 'start'),
            ('run', 'web', NEXT, 9150, OLD_IMAGE), ('wait', 'web', NEXT, 9150), ('smoke', 9150),        # B2
            ('stop', WORKER, '3600'), ('rename', WORKER, WORKER + '-previous'),                            # B3
            ('close', IMAGE, tuple(KINDS_OLD)), ('put_back', OLD_IMAGE),                                  # B4
            ('vhost', 'replace', 9150), ('reload', 9150), ('https', 9150, OLD),                           # B5
            ('drain', 9151), ('stop', WEB, '30'), ('rename', WEB, WEB + '-previous'), ('rename', NEXT, WEB),  # B6
            ('close', IMAGE, tuple(KINDS_OLD)), ('put_back', OLD_IMAGE),                                  # B7
            ('run', 'worker', WORKER, None, OLD_IMAGE), ('wait', 'worker', WORKER, None),                 # B8
            ('rm', WORKER + '-previous'), ('rm', WEB + '-previous'),                                      # B9
            ('recorder', 'stop')])
        self.assertEqual(world.names(), {WEB: (OLD_IMAGE, 9150, True), WORKER: (OLD_IMAGE, None, True)})
        self.assertEqual((world.nginx_port, world.file_port()), (9150, 9150))
        first, second = world.closes
        self.assertEqual(first['since'], dt.datetime(2026, 11, 3, 10, 1, tzinfo=dt.timezone.utc))  # the pair's start
        self.assertGreater(second['since'], first['since'])
        self.assertEqual(details['previous'], {'image': OLD_IMAGE, 'revision': OLD})
        self.assertEqual(details['availability']['non_200_count'], 0)
        self.assertIn('switched back to bbbbbbbbbbbb', details['summary'])
        # rollback-app's check, first, and again right before B4's close (refute-r2 L6-4)
        self.assertEqual(world.acts('hazards'), [('hazards', IMAGE), ('hazards', IMAGE)])
        self.assertLess(world.events.index(('hazards', IMAGE), world.events.index(('stop', WORKER, '3600'))),
                        world.events.index(('close', IMAGE, tuple(KINDS_OLD))))

    def test_it_refuses_before_starting_anything(self):
        cases = {'a hazard': (dict(), 'hold records an older revision would act on'),
                 'no app receipt': (dict(replaced=None), 'No successful --phase app receipt'),
                 'the same revision': (dict(replaced=(IMAGE, REVISION)), 'this same revision'),
                 'no previous image': (dict(replaced=('sha256:' + '7' * 64, OLD)), 'is not present'),
                 'not served by this revision': ('old', 'not served by this revision')}
        for label, (change, expected) in cases.items():
            for path in self.tmp.glob('*.json'):
                path.unlink()
            if change == 'old':
                world = BlueGreenWorld(self.tmp, live=9151, serving=(OLD, OLD_IMAGE))
                install.write_receipt(self.tmp, 'app', {'phase': 'app', 'ok': True, 'revision': REVISION, 'details': {
                    'replaced': {'web': {'image': OLD_IMAGE, 'revision': OLD}}}})
            else:
                world = self.world(**change)
            if label == 'a hazard':  # one no previous revision reads (D51: 'participant' is read by a harness worker)
                world.hazards_answer = {'e1': ['unknown']}
            with self.subTest(label):
                details, error = self.switch_back(world)
                self.assertIsInstance(error, install.InstallError)
                self.assertIn(expected, str(error))
                self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost', 'reload', 'close'), [])

    def test_a_close_naming_a_record_before_the_switch_resumes_this_revision(self):
        world = self.world()
        world.close_answer = {'closed': 1, 'kinds': [], 'hazards': {'e1': ['unknown']}, 'relabel': []}
        details, error = self.switch_back(world)
        self.assertIn('nothing was switched', str(error))
        self.assertEqual(world.names(), {WEB: (IMAGE, 9151, True), WORKER: (IMAGE, None, True)})
        self.assertEqual(world.acts('reload'), [])
        self.assertEqual(world.recomputes, [])  # nothing was put back, so nothing to recompute

    def test_a_switch_that_fails_resumes_this_revision_and_recomputes_its_states(self):
        world = self.world()
        world.fail[('https', 9150)] = install.InstallError('it did not serve the previous revision')
        details, error = self.switch_back(world)
        self.assertIn('nothing was switched', str(error))
        self.assertEqual(world.names(), {WEB: (IMAGE, 9151, True), WORKER: (IMAGE, None, True)})
        self.assertEqual((world.nginx_port, world.file_port()), (9151, 9151))
        self.assertEqual(world.recomputes, [IMAGE])  # the put-back states recomputed with this revision's derivation
        self.assertLess(world.events.index(('drain', 9150)), world.events.index(('stop', NEXT, '30')))

    def test_after_the_switch_a_record_holds_the_previous_worker_and_the_previous_web_serves(self):
        world = self.world()
        answers = iter([{'closed': 0, 'kinds': [], 'hazards': {}, 'relabel': []},
                        {'closed': 1, 'kinds': [], 'hazards': {'e1': ['unknown']}, 'relabel': []}])
        world.close = lambda *args: (world.act('close', args[0], tuple(args[5])), world.closes.append(args),
                                     world.done(next(answers)))[2]
        details, error = self.switch_back(world)
        self.assertIn("the previous revision's worker was not started", str(error))
        self.assertEqual((world.nginx_port, world.file_port()), (9150, 9150))
        self.assertEqual(world.names()[WEB], (OLD_IMAGE, 9150, True))
        self.assertFalse([name for name, c in world.containers.items() if c['role'] == 'worker' and c['running']])

    def test_a_previous_worker_that_does_not_become_ready_is_stopped(self):
        world = self.world()
        world.unhealthy.add(WORKER)
        details, error = self.switch_back(world)
        self.assertIn("the previous revision's worker did not become ready", str(error))
        self.assertEqual(world.names()[WEB], (OLD_IMAGE, 9150, True))
        self.assertFalse(world.containers[WORKER]['running'])

    def test_d51_hazards_the_previous_revision_reads_never_refuse(self):
        # D51 (the S17 rollback test, D15 assertion 5): the live data's legacy encounters named participant,
        # member_answer and modifier, which the revision switched back to reads - so nothing refuses
        world = self.world()
        world.hazards_answer = {'e1': ['participant'], 'e2': ['member_answer', 'modifier']}
        world.target_model_reads = ['member_answer', 'modifier']
        details, error = self.switch_back(world)
        self.assertIsNone(error)
        self.assertIn('switched back to bbbbbbbbbbbb', details['summary'])
        self.assertEqual(world.acts('target_reads'), [('target_reads', OLD_IMAGE)])

    def test_d51_an_encounter_nothing_was_written_for_since_never_refuses(self):
        world = self.world()
        world.hazards_answer = {'e1': ['unknown']}
        world.touched_answer = set()  # the pair before this one left it so: its own status quo
        details, error = self.switch_back(world)
        self.assertIsNone(error)
        self.assertEqual(world.acts('touched')[0], ('touched', IMAGE))

    def test_d66_a_hazard_answer_that_is_not_a_dict_refuses_before_anything_starts(self):
        # D66 (the D15 re-run's verifier): None, a list or a string from the hazard read is never read as "nothing named"
        for answer in (None, [], 'none', 0):
            world = self.world()
            world.undo_hazards = lambda *args, answer=answer: (world.act('hazards', args[0]), world.done(answer))[1]
            with self.subTest(answer=answer):
                details, error = self.switch_back(world)
                self.assertIsInstance(error, install.InstallError)
                self.assertIn('gave no answer it could be judged by', str(error))
                self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost', 'reload', 'close'), [])

    def test_d51_a_reason_the_previous_revision_does_not_read_still_refuses_before_anything_starts(self):
        for label, hazards, kinds in (('no participant stage', {'e1': ['participant']}, list(install.COMMON_STAGE_KINDS)),
                                      ('a new-path reinstatement', {'e1': ['reinstatement']}, KINDS_OLD)):
            world = self.world()
            world.hazards_answer = hazards
            world.stage_kinds[OLD_IMAGE] = kinds
            with self.subTest(label):
                details, error = self.switch_back(world)
                self.assertIsInstance(error, install.InstallError)
                self.assertIn('hold records an older revision would act on', str(error))
                self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost', 'reload', 'close'), [])



# --- the new phases' arguments -------------------------------------------------------------------------------------------

ENCOUNTER = '5f0c2a1e-8b9d-4c3e-a7f6-0123456789ab'


class ArgumentTestCase(unittest.TestCase):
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


class SwitchBackArgumentTests(ArgumentTestCase):
    def test_the_phase_is_in_the_table(self):
        self.assertIs(install.PHASES['switch-back'], install.phase_switch_back)

    def test_switch_back_takes_the_previous_pair_s_modes_like_app_and_no_access_check(self):
        # release 1 (A8): the previous pair's legacy providers are started disabled; live is refused (no BAA)
        args = self.parse('--phase', 'switch-back', '--provider-mode', 'disabled', '--astra-mode', 'disabled')
        self.assertEqual((args.provider_mode, args.astra_mode, args.fable_mode), ('disabled', 'disabled', 'disabled'))
        self.assertIn('--phase switch-back needs an explicit --provider-mode', self.refused('--phase', 'switch-back'))
        for extra in (('--provider-mode', 'live'), ('--provider-mode', 'live', '--authorization-ref', RULING),
                      ('--provider-mode', 'disabled', '--astra-mode', 'live', '--authorization-ref', RULING)):
            with self.subTest(extra=extra):
                self.assertIn('live is refused', self.refused('--phase', 'switch-back', *extra))
        self.refused('--phase', 'switch-back', '--provider-mode', 'disabled', '--access-check')


class OperatorsArgumentTests(ArgumentTestCase):
    def test_the_phases_are_in_the_table(self):
        self.assertIs(install.PHASES['operators'], install.phase_operators)
        self.assertIs(install.PHASES['manage'], install.phase_manage)  # release 1 (A6): the door for ruled acts
        # the Fable coding build has no reassess phase: its command, reassess_retained, read the retained responses of
        # the removed deterministic layer (DECISIONS D351)
        self.assertNotIn('reassess', install.PHASES)

    def test_operators_takes_reset_passwords_and_a_grants_people_and_date(self):
        self.assertIsNone(self.parse('--phase', 'operators').reset_passwords)
        self.assertTrue(self.parse('--phase', 'operators', '--reset-passwords').reset_passwords)
        args = self.parse('--phase', 'operators', '--by', 'Ada Lovelace', '--review-by', REVIEW_BY, '--regrant',
                          'platform-operator')
        self.assertEqual((args.by, args.review_by, args.regrant), ('Ada Lovelace', REVIEW_BY, 'platform-operator'))
        for extra in (('--owner-username', 'owner'), ('--provider-mode', 'disabled'), ('--encounter-id', ENCOUNTER),
                      ('--by', 'operator'), ('--by', 'Root'), ('--review-by', '2020-01-01'), ('--review-by', '2099-01-01'),
                      ('--review-by', 'tomorrow'), ('--regrant', 'Platform Operator'), ('--command', 'dispose')):
            with self.subTest(extra=extra):
                self.refused('--phase', 'operators', *extra)


# --- the operators phase ------------------------------------------------------------------------------------------------

class FakeRootFile:
    """root_file's helper (H_ROOT_FILE), on a directory standing in for /etc/cpt-studio."""

    def __init__(self, directory):
        self.directory, self.calls = directory, []

    def __call__(self, op, *, final=install.INITIAL_CREDENTIALS, staged=None, **params):
        staged = staged or f'.{final}.new'
        self.calls.append((op, final, staged))
        target, stage = self.directory / final, self.directory / staged
        if op == 'state':
            return {'final_exists': target.exists(), 'staged_exists': stage.exists()}
        if op == 'stage':
            install.write_private(self.directory, staged, base64.b64decode(params['content']))
            return {'staged': True}
        if op == 'commit':
            if target.exists() and not params.get('replace'):
                raise install.InstallError('Root helper refused: the credentials file already exists')
            os.replace(stage, target)
            return {'committed': True}
        if op == 'discard':
            if stage.exists() and sha(stage.read_text()) == params['sha256']:
                stage.unlink()
                return {'discarded': True}
            return {'discarded': False}
        raise AssertionError(op)


REVIEW_BY = (dt.date.today() + dt.timedelta(days=180)).isoformat()
DECLARATION = 'docs/foundation/mutations/x.md'


def operator_state(**overrides):
    return {'operator': True, 'memberships': 0, 'actor_kind': 'human', 'active': True, 'revoked': False, **overrides}


class OperatorsPhaseTests(TemporaryDirectoryTest):
    """Release 1 (A6): the human operator alone, an unusable password and a setup code in place of any password file,
    a grant by a named person tied to the declaration, and revoked stays revoked."""

    def setUp(self):
        super().setUp()
        self.etc = self.tmp / 'etc'
        self.etc.mkdir(mode=0o700)
        self.root = FakeRootFile(self.etc)
        self.scripts, self.oneshots, self.mounted = [], [], {}
        self.accounts_answer = None
        self.before = {'platform-operator': operator_state(operator=False)}
        self.after = {'platform-operator': operator_state()}
        self.exits = {}
        self.migrate_exit = 0
        self.declaration_text = f'revision {REVISION}\n'
        self.written = []

    def app_script(self, image_id, env, body, params, *, what, mounts=(), user=None, **kwargs):
        self.scripts.append((body, params, list(mounts), user))
        if body == install.OPERATOR_ACCOUNTS:
            return self.accounts_answer or {'accounts': {spec['username']: 'reset' if params['reset'] else 'created'
                                                         for spec in params['accounts']}}
        if body == install.OPERATOR_CHECK:  # read before the grants, then after them, in each run
            self.checks_this_run += 1
            return {'accounts': self.before if self.checks_this_run == 1 else self.after}
        raise AssertionError('unexpected script')

    def oneshot(self, image_id, command, env, **kwargs):
        self.oneshots.append((command, kwargs))
        if command == ['manage', 'migrate', '--check']:  # refute-r2 L6-2: the phase's first act
            return SimpleNamespace(returncode=self.migrate_exit, stdout=b'', stderr=b'')
        for mount in kwargs.get('mounts', ()):  # what the container would read: the RAM-only files, still there
            source = mount.split('src=', 1)[1].split(',', 1)[0]
            self.mounted[Path(source).name] = (Path(source).read_text(), stat.S_IMODE(os.stat(source).st_mode))
        return SimpleNamespace(returncode=self.exits.get(command[1], 0), stdout=b'done\n', stderr=b'')

    def run_phase(self, reset=None, *, by='Ada Lovelace', review_by=REVIEW_BY, regrant=None):
        ctx = install.Context(SimpleNamespace(phase='operators', revision=REVISION, receipts=str(self.tmp),
                                              reset_passwords=reset, by=by, review_by=review_by, regrant=regrant),
                              self.tmp)
        ctx.door = {'declaration': DECLARATION, 'declaration_commit': OTHER_COMMIT}
        self.checks_this_run = 0
        real_write = install.write_private

        def write_private(directory, name, data):
            self.written.append(str(Path(directory) / name))
            return real_write(directory, name, data)
        with mock.patch.multiple(install, installed_image=mock.Mock(return_value=IMAGE), require_db=mock.Mock(),
                                 read_protected_env=mock.Mock(return_value=b'CPT_STUDIO_SECRET_KEY=' + b's' * 40 + b'\n'),
                                 root_file=self.root, app_script=self.app_script, oneshot=self.oneshot,
                                 write_private=write_private, helper_stat=mock.Mock(return_value={
                                     install.LEGACY_OPERATOR_CREDENTIALS: {'exists': True}}),
                                 declaration_names=lambda ctx, words: words in self.declaration_text):
            return install.phase_operators(ctx)

    def commands(self):
        return [command for command, _ in self.oneshots]

    def test_the_spec_holds_the_human_operator_alone_and_no_agent_login_is_written(self):
        self.assertEqual(install.OPERATOR_ACCOUNTS_SPEC, (('platform-operator', 'human', 'CPT Studio platform operator'),))
        self.assertFalse([kind for _, kind, _ in install.OPERATOR_ACCOUNTS_SPEC if kind != 'human'])
        for gone in ('OPS_AGENT_CREDENTIALS', 'OPERATOR_CREDENTIALS', 'operator_document', 'operator_granted_by'):
            self.assertFalse(hasattr(install, gone), gone)
        details = self.run_phase()
        # nothing was written under the agent user's home, and no login file anywhere: the RAM-only reason and code
        # files under /dev/shm and the staged setup code are all
        self.assertFalse([path for path in self.written if 'ops-agent' in path or '.cpt-studio' in path])
        self.assertFalse([path for path in self.written if not path.startswith(('/dev/shm/', str(self.etc)))
                          and not (path.startswith(str(self.tmp)) and path.endswith('.log'))])  # the receipts' logs
        self.assertEqual(sorted(path.name for path in self.etc.iterdir()), [install.OPERATOR_ENROLMENT])
        self.assertEqual(details['legacy_files'], {install.LEGACY_OPERATOR_CREDENTIALS: 'present',
                                                   str(install.LEGACY_AGENT_LOGIN): 'present'
                                                   if install.LEGACY_AGENT_LOGIN.exists() else 'absent'})

    def test_a_new_account_gets_an_unusable_password_a_grant_by_a_person_and_a_setup_code(self):
        details = self.run_phase()
        body, params, mounts, user = self.scripts[0]
        self.assertEqual(body, install.OPERATOR_ACCOUNTS)
        self.assertEqual(params, {'reset': False, 'accounts': [
            {'username': 'platform-operator', 'kind': 'human', 'display_name': 'CPT Studio platform operator'}]})
        self.assertEqual(mounts, [])  # no password travels at all
        self.assertIn('set_unusable_password()', install.OPERATOR_ACCOUNTS)
        self.assertNotIn('password_file', install.OPERATOR_ACCOUNTS)
        commands = self.commands()
        self.assertEqual(commands[0], ['manage', 'migrate', '--check'])
        self.assertEqual(commands[1], ['manage', 'grant_operator', '--username', 'platform-operator', '--reason-file',
                                       '/run/cpt-manage/platform-operator.reason', '--by', 'Ada Lovelace',
                                       '--authorization-ref', f'{DECLARATION}@{OTHER_COMMIT}', '--review-by', REVIEW_BY])
        self.assertEqual(commands[2], ['manage', 'issue_enrolment', '--username', 'platform-operator', '--code-file',
                                       '/run/cpt-manage/code', '--reason-file', '/run/cpt-manage/reason', '--by',
                                       'Ada Lovelace'])
        # the code: a private RAM-only file for the command, root-only in operator-enrolment.json, nowhere else
        enrolment = json.loads((self.etc / install.OPERATOR_ENROLMENT).read_text())
        code = enrolment['code']
        self.assertEqual(self.mounted['code'], (code, 0o600))
        # Lane 2's shape (refutation A-5a): 5 groups of 5 of its 31 characters, about 124 bits
        self.assertRegex(code, r'^[abcdefghjkmnpqrstuvwxyz23456789]{5}(-[abcdefghjkmnpqrstuvwxyz23456789]{5}){4}$')
        self.assertEqual((enrolment['username'], enrolment['valid_seconds'], enrolment['url']),
                         ('platform-operator', 1800, 'https://admin.quillmd.com/login/enrol'))
        self.assertEqual(stat.S_IMODE((self.etc / install.OPERATOR_ENROLMENT).stat().st_mode), 0o600)
        self.assertNotIn(code, json.dumps(details))
        self.assertNotIn(code, ' '.join(' '.join(command) for command in commands))
        for path in self.tmp.glob('*.log'):
            self.assertNotIn(code, path.read_text())
        self.assertEqual(details['accounts'], {'platform-operator': 'created'})
        self.assertEqual(details['setup_codes']['platform-operator']['file'],
                         f'{install.ETC_DIR}/{install.OPERATOR_ENROLMENT}')
        self.assertEqual(self.oneshots[2][1]['user'], f'{os.getuid()}:{os.getgid()}')
        self.assertFalse(list(Path('/dev/shm').glob('cpt-studio-manage-*')))
        self.assertFalse(list(Path('/dev/shm').glob('cpt-studio-operators-*')))

    def test_an_existing_operator_is_kept_and_nothing_is_granted_or_issued(self):
        self.accounts_answer = {'accounts': {'platform-operator': 'kept'}}
        self.before = {'platform-operator': operator_state()}
        details = self.run_phase(by=None, review_by=None)
        self.assertEqual(self.commands(), [['manage', 'migrate', '--check']])
        self.assertEqual(details['grants'], {'platform-operator': 'already an operator'})
        self.assertEqual(details['setup_codes'], {})
        self.assertFalse(list(self.etc.iterdir()))

    def test_reset_makes_the_password_unusable_and_issues_a_new_setup_code(self):
        self.before = {'platform-operator': operator_state()}
        details = self.run_phase(reset=True)
        self.assertTrue(self.scripts[0][1]['reset'])
        self.assertEqual(details['accounts'], {'platform-operator': 'reset'})
        self.assertEqual([command[1] for command in self.commands()], ['migrate', 'issue_enrolment'])

    def test_a_revoked_account_is_not_granted_again_unless_the_declaration_names_the_regrant(self):
        self.before = {'platform-operator': operator_state(operator=False, revoked=True)}
        with self.assertRaisesRegex(install.InstallError, 'revoked grant stays revoked'):
            self.run_phase()
        self.assertEqual(self.commands(), [['manage', 'migrate', '--check']])  # no grant, no code
        with self.assertRaisesRegex(install.InstallError, 'revoked grant stays revoked'):
            self.run_phase(regrant='platform-operator')  # --regrant alone is not enough
        self.assertNotIn('grant_operator', [command[1] for command in self.commands()])
        self.declaration_text += 'grant: --regrant platform-operator (approved by the owner)\n'
        self.oneshots.clear()
        self.scripts.clear()
        details = self.run_phase(regrant='platform-operator')
        self.assertEqual([command[1] for command in self.commands()], ['migrate', 'grant_operator', 'issue_enrolment'])
        self.assertEqual(details['grants']['platform-operator']['exit'], 0)
        # the approved re-grant is said to the command, which refuses a revoked account without it (Lane 3's grant)
        self.assertEqual(self.commands()[1][-1], '--regrant')
        # an answer that does not say whether it was revoked is never read as "not revoked"
        self.before = {'platform-operator': {**operator_state(operator=False), 'revoked': None}}
        self.oneshots.clear()
        self.scripts.clear()
        with self.assertRaisesRegex(install.InstallError, 'revoked grant stays revoked'):
            self.run_phase()

    def test_a_grant_needs_a_person_and_a_review_date(self):
        for by, review_by in ((None, REVIEW_BY), ('Ada Lovelace', None), ('operator', REVIEW_BY)):
            with self.subTest(by=by, review_by=review_by):
                self.oneshots.clear()
                self.scripts.clear()
                with self.assertRaisesRegex(install.InstallError, 'needs --by'):
                    self.run_phase(by=by, review_by=review_by)
                self.assertNotIn('grant_operator', [command[1] for command in self.commands()])

    def test_a_failing_grant_or_code_or_read_back_fails_the_phase_and_keeps_no_code(self):
        self.exits = {'grant_operator': 2}
        with self.assertRaisesRegex(install.InstallError, 'grant_operator failed for platform-operator'):
            self.run_phase()
        self.exits = {'issue_enrolment': 1}
        with self.assertRaisesRegex(install.InstallError, 'issue_enrolment failed'):
            self.run_phase()
        self.assertFalse(list(self.etc.iterdir()))  # the staged code was discarded: none is kept that was not issued
        self.exits = {}
        for answer in (operator_state(operator=False), operator_state(memberships=1), operator_state(actor_kind='agent'),
                       operator_state(active=False)):
            self.after = {'platform-operator': answer}
            with self.subTest(answer=answer), self.assertRaisesRegex(install.InstallError, 'did not read back'):
                self.run_phase()

    def test_migrations_pending_refuse_before_any_account(self):
        self.migrate_exit = 1
        with self.assertRaisesRegex(install.InstallError, 'run --phase app first. No account was created'):
            self.run_phase()
        self.assertEqual((self.scripts, self.commands()), ([], [['manage', 'migrate', '--check']]))

    def test_the_in_image_scripts_compile_and_never_print_a_password(self):
        for body in (install.OPERATOR_ACCOUNTS, install.OPERATOR_CHECK):
            compile(install.APP_SCRIPT_PRELUDE.format(payload='e30=', answer=install.APP_SCRIPT_ANSWER) + body,
                    'script', 'exec')
        self.assertNotIn('print(password', install.OPERATOR_ACCOUNTS)
        self.assertIn('user.memberships.exists()', install.OPERATOR_ACCOUNTS)
        self.assertNotIn('Membership', install.OPERATOR_ACCOUNTS)  # it never creates one
        self.assertIn('from studio.operator import is_operator', install.OPERATOR_CHECK)
        self.assertIn('OperatorRevocation.objects.filter(grant__user=user)', install.OPERATOR_CHECK)


# --- the in-image scripts on a real database (CI's disposable PostgreSQL; skipped, never passed, without one) -----------

from test_install_harness2 import DatabaseTest, run_in_image  # noqa: E402


class OperatorAccountsOnTheDatabaseTests(DatabaseTest):
    """OPERATOR_ACCOUNTS and OPERATOR_CHECK as `manage shell -c` runs them, on real rows: no membership, an unusable
    password, refusals change nothing, and a revocation read back."""

    def specs(self):
        return [{'username': username, 'kind': kind, 'display_name': display}
                for username, kind, display in install.OPERATOR_ACCOUNTS_SPEC]

    def test_the_account_is_created_with_no_membership_and_no_usable_password_then_kept_or_reset(self):
        from studio import models
        answer = run_in_image(install.OPERATOR_ACCOUNTS, {'accounts': self.specs(), 'reset': False})
        self.assertEqual(answer, {'accounts': {'platform-operator': 'created'}})
        user = models.User.objects.get(username='platform-operator')
        self.assertEqual((user.actor_kind, user.memberships.count(), user.has_usable_password()), ('human', 0, False))
        user.set_password('synthetic-operator-pass-0123456789-A')
        user.save()
        kept = run_in_image(install.OPERATOR_ACCOUNTS, {'accounts': self.specs(), 'reset': False})
        self.assertEqual(kept, {'accounts': {'platform-operator': 'kept'}})
        self.assertTrue(models.User.objects.get(username='platform-operator').check_password(
            'synthetic-operator-pass-0123456789-A'))  # an existing operator keeps the password it has
        reset = run_in_image(install.OPERATOR_ACCOUNTS, {'accounts': self.specs(), 'reset': True})
        self.assertEqual(reset, {'accounts': {'platform-operator': 'reset'}})
        self.assertFalse(models.User.objects.get(username='platform-operator').has_usable_password())

    def test_a_member_account_or_another_kind_is_refused_and_a_revocation_is_read_back(self):
        from studio import models
        category, _ = models.Category.objects.get_or_create(slug='synthetic-ops', defaults={
            'name': 'Synthetic', 'profiles_version': 'synthetic@1'})
        workspace = models.Workspace.objects.create(name='Synthetic ops', category=category)
        member = models.User.objects.create(username='platform-operator', actor_kind='human')
        models.Membership.objects.create(user=member, workspace=workspace, role=models.Membership.OWNER)
        with self.assertRaisesRegex(SystemExit, 'holds a workspace membership'):
            run_in_image(install.OPERATOR_ACCOUNTS, {'accounts': self.specs(), 'reset': True})
        self.assertEqual(models.User.objects.get(pk=member.pk).password, member.password)  # its password untouched
        models.Membership.objects.filter(user=member).delete()
        member.actor_kind = 'agent'
        member.save()
        with self.assertRaisesRegex(SystemExit, 'another actor kind'):
            run_in_image(install.OPERATOR_ACCOUNTS, {'accounts': self.specs(), 'reset': True})
        member.actor_kind = 'human'
        member.save()
        grant = models.OperatorGrant.objects.create(user=member, reason='synthetic', granted_by='Ada Lovelace')
        found = run_in_image(install.OPERATOR_CHECK, {'usernames': ['platform-operator']})['accounts']['platform-operator']
        self.assertFalse(found['revoked'])
        models.OperatorRevocation.objects.create(grant=grant, reason='synthetic', revoked_by='Ada Lovelace')
        found = run_in_image(install.OPERATOR_CHECK, {'usernames': ['platform-operator']})['accounts']['platform-operator']
        self.assertEqual((found['revoked'], found['operator']), (True, False))


# --- what INSTALL.md says ---------------------------------------------------------------------------------------------------

class InstallDocTests(unittest.TestCase):
    """INSTALL.md says what the code does, with the code's own numbers (the doc-test style of test_install_r5_sends)."""

    @classmethod
    def setUpClass(cls):
        cls.text = (APP_ROOT / 'ops' / 'INSTALL.md').read_text(encoding='utf-8')
        cls.said = ' '.join(cls.text.split())

    def between(self, start, end):
        return self.said.split(start, 1)[1].split(end, 1)[0]

    def says(self, phrase, text):
        self.assertTrue(phrase in text, f'INSTALL.md does not say: {phrase}')

    def test_the_app_paragraph_names_the_incoming_web_the_idle_port_the_switch_and_the_drain(self):
        app = self.between('- **app** (live mode)', '- **reference**')
        for phrase in ('`cpt-studio-web-next` starts on the idle port', "**S3** the vhost's upstream is switched",
                       '**S5** the old web is drained', 'at least 130 s', '10 consecutive one-second samples',
                       'never longer than 600 s', 'every 0.5 s', '`availability`', 'never stops the serving web',
                       '`docker stop --time 3600`', 'graceful, 30 s', 'the two differ in their `proxy_pass` line alone'):
            self.says(phrase, app)
        self.assertEqual((install.DRAIN_MIN_SECONDS, install.DRAIN_QUIET_SECONDS, install.DRAIN_MAX_SECONDS),
                         (130, 10, 600))
        self.assertEqual((install.AVAILABILITY_INTERVAL_SECONDS, install.STOP_SECONDS),
                         (0.5, {'web': 30, 'worker': 3600}))  # the worker's outlasts a round's two sends
        for step in ('S1', 'S2', 'S3', 'S4', 'S5'):
            self.says(f'- {step} (', app)  # one row of the failure matrix each

    def test_the_tables_name_the_ports_and_the_new_phases(self):
        self.says('`127.0.0.1:9150` or `127.0.0.1:9151` → 8000', self.said)
        self.says('| 9a | `operators` |', self.said)
        self.assertNotIn('`reassess`', self.said)  # the phase is gone (DECISIONS D351)
        # release 1 (A6): no operator login file is written; the setup code is kept root-only
        self.says('`operator-enrolment.json` (root 0600', self.said)
        self.assertEqual(install.OPERATOR_ENROLMENT, 'operator-enrolment.json')

    def test_switching_back_and_the_recovery_notes(self):
        switch = self.between('## Switching back', '## Reinstalling an older revision')
        for step in ('**B2**', '**B3**', '**B4**', '**B5**', '**B6**', '**B7**', '**B8**', '**B9**'):
            self.says(step, switch)
        recovery = self.between('## Recovery notes', '## Local build and tests')
        for phrase in ('A `cpt-studio-web-next` left by an interrupted blue/green `app`',
                       'An installer killed outright inside S3', 'the TLS renewal deploy hook'):
            self.says(phrase, recovery)

    def test_d59_switching_back_states_its_since_and_what_the_fable_coding_build_hands_back(self):
        switch = self.between('## Switching back', '## Reinstalling an older revision')
        for phrase in ('`switch-back` to that pair, whatever it replaced and however it ended (DECISIONS D59, D65, '
                       'D82, D95 and D110)', "Never the current containers' creation", "the receipt's `touched_since`",
                       "counted again (the receipt's `not_carried_back`, B4's count kept as `not_carried_back_at_b4`; "
                       'read before the hold below',
                       '### Switching back to the pipeline before the Fable coding build',
                       '**(a) Coding jobs are closed before the earlier worker starts.**',
                       '**(b) No row of the four new tables is deleted; closed rounds are marked cancelled.**',
                       '**(c) The earlier pair derives the state of every encounter this revision coded, with its own '
                       'code.**',
                       '**(d) Approvals and answers made in this revision are not carried back - an accepted loss of a '
                       'rollback, declared before it.**',
                       '**The install declaration of a revision of this design must state this loss**',
                       '### Which image runs each in-image script'):
            self.says(phrase, switch)
        for script in ('INSTALL_COUNTS', 'RECOMPUTE_STATES', 'CLOSE_STAGES', 'CODING_MADE', 'PUT_BACK_STATES',
                       'UNDO_HAZARDS_READ', 'TOUCHED_SINCE_READ', 'TARGET_MODEL_READS', 'UNRUNNABLE_STAGES',
                       'CONVERSION_GATE', 'V1_ROWS'):
            self.says(f'`{script}`', switch)

    def test_the_known_limits_state_every_residual_of_the_design(self):
        limits = self.said.split('## Known limits', 1)[1]
        for number, phrase in ((1, 'a large upload'), (2, 'hashed names'), (3, 'keeps running the old `app.js`'),
                               (4, 'Processing pauses'), (5, 'host-global'), (6, 'alternates with the port'),
                               (7, 'During the drain'), (8, 'over-closing is the safe side'),
                               (9, 'An installer older than this one knows only port 9150'), (10, 'cannot ride the switch')):
            self.says(f'{number}. ', limits)
            self.says(phrase, limits)


# --- the interpreter (the Gemini migration: design/FINAL.md 13; ADJUDICATION P-1 and P-7): the fake-host blue/green run
# AMENDMENT-2 1.11: the interpreter's key is the Fable participant's file (install.INTERPRETER), one bind target

KEY = install.INTERPRETER
KEY_MOUNT = f'type=bind,src={KEY["target"]},dst={KEY["mounted"]},readonly'
INSTALLED_COPY = {'exists': True, 'kind': 'file', 'uid': install.APP_UID, 'gid': install.APP_UID, 'mode': '0o400'}
# the declared note of a switch-back after this revision coded 3 encounters (coding_note, from CODING_MADE's answer)
NOT_CARRIED_3 = ('this revision coded 3 encounters in 4 rounds (1 created here, 2 of the earlier review coded again); 2 '
                 'answers, 5 code decisions (3 codes approved now) and 1 export made here are not carried back: the '
                 f'earlier revision reads none of these tables ({install.FOUR_TABLES_KEPT}), so it shows no code, '
                 'answer or decision of this revision - an accepted loss of a rollback, declared before it; the 1 '
                 'encounter created here holds no reading the earlier revision made: it shows each by its own '
                 'derivation (states_put_back) and processes none of them unless the document is uploaded again there')


def holding_the_key(world):
    """The world's patches, its host holding the interpreter's installed copy (the file --phase secrets copies)."""
    return world.patches() + [mock.patch.object(install, 'helper_stat', side_effect=lambda paths: {
        path: INSTALLED_COPY if path == KEY['target'] else {'exists': False} for path in paths})]


def run_holding_the_key(world, phase, args):
    """The REAL ``phase`` (phase_app or phase_switch_back) in ``world``; (details or None, the InstallError or None)."""
    patches = holding_the_key(world)
    for patcher in patches:
        patcher.start()
    try:
        return phase(install.Context(args, world.tmp)), None
    except install.InstallError as error:
        return None, error
    finally:
        for patcher in reversed(patches):
            patcher.stop()


def live_app_args(tmp):
    """An app phase that installs the Fable coder live (DECISIONS D351-D353): its key is the same file, at the same
    worker path, as the interpreter's (install.CODER), so KEY_MOUNT is the coder's bind too."""
    return app_args(tmp, coding_mode='live', authorization_ref=RULING)


def webs_never_hold_the_key(test, world):
    for name, argv in world.runs.items():
        if argv[-1] == 'web':
            test.assertNotIn(KEY_MOUNT, flags(argv, '--mount'), name)


class InterpreterBlueGreenTests(TemporaryDirectoryTest):
    """The REAL phase_app with the Fable coder and phase_switch_back with the interpreter, on the fake host: the coder's
    key reaches the new worker alone and the switch is the one without it; a switch-back declares what was made from
    event inventories and goes on (P-1), and starts a previous pair that runs the interpreter with the mode it is given.
    The world's invariants held after every call, or the test would have failed inside the fake."""

    def test_a_live_coder_is_switched_in_with_its_key_in_the_new_worker_alone(self):
        world = BlueGreenWorld(self.tmp)
        details, error = run_holding_the_key(world, install.phase_app, live_app_args(self.tmp))
        self.assertIsNone(error, error and str(error))
        self.assertEqual(world.acts(*ACTS), [  # the switch is exactly the one without the interpreter
            ('recorder', 'start'),
            ('run', 'web', NEXT, 9151, IMAGE), ('wait', 'web', NEXT, 9151), ('smoke', 9151),          # S1
            ('stop', WORKER, '3600'), ('rename', WORKER, WORKER + '-previous'),                           # S2
            ('vhost', 'replace', 9151), ('reload', 9151), ('https', 9151, REVISION),                     # S3
            ('run', 'worker', WORKER, None, IMAGE), ('wait', 'worker', WORKER, None),                    # S4
            ('drain', 9150), ('stop', WEB, '30'), ('rename', WEB, WEB + '-previous'), ('rename', NEXT, WEB),  # S5
            ('recorder', 'stop'),
            ('recompute', IMAGE, 'all'), ('rm', WORKER + '-previous'), ('rm', WEB + '-previous')])     # S6
        self.assertEqual(world.names(), {WEB: (IMAGE, 9151, True), WORKER: (IMAGE, None, True)})
        worker, web = world.runs[WORKER], world.runs[NEXT]
        self.assertEqual(install.coder_mount(), KEY_MOUNT)  # the coder's file is the interpreter's, at its path
        self.assertEqual(flags(worker, '--mount')[-1], KEY_MOUNT)  # read-only, at the worker's path, once
        self.assertEqual(flags(worker, '--mount').count(KEY_MOUNT), 1)
        webs_never_hold_the_key(self, world)
        for argv in (worker, web):  # the web is given the mode and the path, and no file
            env = flags(argv, '-e')
            self.assertIn('CPT_STUDIO_CODING_MODE=live', env)
            self.assertIn('CPT_STUDIO_CODING_EFFORT=high', env)  # R2-33 (D434): 'max' in release 1
            self.assertIn(f'{install.CODER["file_env"]}={install.CODER["mounted"]}', env)
            for name, value in install.coding_figures().items():
                self.assertIn(f'{name}={value}', env)
            # every earlier provider disabled, and no file of theirs named or mounted
            for disabled in ('CPT_STUDIO_PROVIDER_MODE', 'CPT_STUDIO_GEMINI_MODE', 'CPT_STUDIO_ASTRA_MODE',
                             'CPT_STUDIO_FABLE_MODE'):
                self.assertIn(f'{disabled}=disabled', env)
            self.assertFalse([item for item in env if item.startswith(('CPT_STUDIO_CORTI_CREDENTIALS_FILE=',
                                                                       'CPT_STUDIO_OPENAI_CREDENTIALS_FILE='))])
            self.assertFalse([item for item in env if item.startswith('CPT_STUDIO_QUESTION_')])
        self.assertEqual(flags(worker, '--mount')[1:], [KEY_MOUNT])  # the files volume, then the coder's key alone
        # the loader read the copy offline in this revision's image, before migrate and before anything started
        image, command, kwargs = world.oneshots[0]
        self.assertEqual((image, command, kwargs),
                         (IMAGE, ['manage', 'shell', '-c', install.CODING_CREDENTIALS_CHECK],
                          {'network': 'none', 'coding_file': True, 'timeout': 120}))
        self.assertEqual(world.oneshots[1][1], ['migrate'])
        self.assertLess(world.events.index(('oneshot', ('manage', 'shell'))),
                        world.events.index(('run', 'web', NEXT, 9151, IMAGE)))
        self.assertEqual(details['coding'], {'mode': 'live', 'effort': 'high', 'credentials_loaded': True,
                                             'figures': install.coding_figures()})
        self.assertNotIn('interpreter', details)
        self.assertGreater(details['steps']['S4'], details['steps']['S1'])
        self.assertIn('(coding live, effort high)', details['summary'])

    def test_without_its_installed_copy_the_install_refuses_before_anything_starts(self):
        world = BlueGreenWorld(self.tmp)
        patches = world.patches() + [mock.patch.object(install, 'helper_stat', side_effect=lambda paths: {
            path: {'exists': False} for path in paths})]  # the secrets phase copied nothing: no source was placed
        for patcher in patches:
            patcher.start()
        try:
            with self.assertRaises(install.InstallError) as caught:
                install.phase_app(install.Context(live_app_args(self.tmp), self.tmp))
        finally:
            for patcher in reversed(patches):
                patcher.stop()
        self.assertIn(f'--coding-mode live: {install.CODER["target"]} is not the', str(caught.exception))
        self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost', 'oneshot', 'recorder'), [])
        self.assertEqual(world.names(), {WEB: (OLD_IMAGE, 9150, True), WORKER: (OLD_IMAGE, None, True)})

    def test_ctrl_c_at_any_call_of_a_live_coders_install_is_never_swallowed_and_no_web_holds_the_key(self):
        clean = BlueGreenWorld(self.tmp)
        self.assertIsNone(run_holding_the_key(clean, install.phase_app, live_app_args(self.tmp))[1])
        total = clean.calls
        self.assertGreater(total, 40)
        reported = 0
        for k in range(1, total + 1):
            for path in [*self.tmp.glob('*.json'), *self.tmp.glob('*.log')]:
                path.unlink()
            world = BlueGreenWorld(self.tmp)
            world.interrupt_at = k
            with self.subTest(call=k):
                try:
                    details, error = run_holding_the_key(world, install.phase_app, live_app_args(self.tmp))
                except KeyboardInterrupt:
                    self.assertFalse(world.acts('run'), world.events[-3:])  # only before anything acted
                    world.invariant()
                    continue
                world.invariant()
                self.assertIsNone(details, f'a Ctrl-C at call {k} ended the install as a success')
                self.assertIsNotNone(error)
                webs_never_hold_the_key(self, world)
                reported += 1
        self.assertGreater(reported, 20)

    def switched_in(self):
        """This revision, with the interpreter, serving on 9151 after a successful app that replaced the OLD pair (a
        revision before the interpreter, whose worker runs no interpret stage)."""
        world = BlueGreenWorld(self.tmp, live=9151, serving=(REVISION, IMAGE))
        world.stage_kinds[IMAGE] = KINDS_OLD + ['interpret']
        install.write_receipt(self.tmp, 'app', {'phase': 'app', 'ok': True, 'revision': REVISION, 'details': {
            'replaced': {'web': {'id': 'web-old', 'image': OLD_IMAGE, 'revision': OLD},
                         'worker': {'id': 'worker-old', 'image': OLD_IMAGE, 'revision': OLD}}}})
        return world

    def test_the_switch_back_proceeds_and_declares_what_is_not_carried_back(self):
        world = self.switched_in()
        world.coding_answer = coded(['e1', 'e2', 'e3'], ['e3'], rounds=4, answers=2, approve=4, revoke=1, approved=3,
                                    final=1)
        details, error = run_holding_the_key(world, install.phase_switch_back, switch_back_args(self.tmp))
        self.assertIsNone(error, error and str(error))
        self.assertEqual(world.names(), {WEB: (OLD_IMAGE, 9150, True), WORKER: (OLD_IMAGE, None, True)})
        self.assertEqual(details['not_carried_back'], {**world.coding_answer['coding'], 'note': NOT_CARRIED_3})
        self.assertTrue(details['summary'].endswith('; ' + NOT_CARRIED_3), details['summary'])
        self.assertEqual(details['interpreter_mode'], 'disabled')
        # counted with this revision's image once its worker is parked and its stages closed, before the switch (B4)
        read = world.events.index(('coding', IMAGE))
        self.assertLess(world.events.index(('rename', WORKER, WORKER + '-previous')), read)
        self.assertLess(world.events.index(('put_back', OLD_IMAGE)), read)
        self.assertLess(read, world.events.index(('vhost', 'replace', 9150)))
        # the closes keep only the previous worker's kinds, so every interpret stage is closed before it runs
        self.assertEqual([close['kinds'] for close in world.closes], [KINDS_OLD, KINDS_OLD])
        # the previous pair, a revision before the interpreter, starts with it disabled and without its key
        for argv in (world.runs[NEXT], world.runs[WORKER]):
            self.assertIn('CPT_STUDIO_GEMINI_MODE=disabled', flags(argv, '-e'))
            self.assertNotIn(KEY_MOUNT, flags(argv, '--mount'))
        self.assertEqual(world.acts('hazards'), [('hazards', IMAGE), ('hazards', IMAGE)])  # refusals as they were

    def test_a_note_that_cannot_be_read_never_stops_the_switch_back(self):
        world = self.switched_in()
        world.coding_answer = install.InstallError('Counting what was coded failed (exit 1).')
        details, error = run_holding_the_key(world, install.phase_switch_back, switch_back_args(self.tmp))
        self.assertIsNone(error, error and str(error))
        self.assertEqual(world.names(), {WEB: (OLD_IMAGE, 9150, True), WORKER: (OLD_IMAGE, None, True)})
        self.assertEqual((details['not_carried_back']['encounters'], details['not_carried_back']['approved']),
                         (None, None))
        self.assertIn('was not counted (Counting what was coded failed (exit 1).)', details['summary'])

    def test_a_ctrl_c_while_counting_resumes_this_revision_with_nothing_switched(self):
        world = self.switched_in()
        world.coding_answer = KeyboardInterrupt()
        details, error = run_holding_the_key(world, install.phase_switch_back, switch_back_args(self.tmp))
        self.assertIsInstance(error, install.InstallError)
        self.assertIn('nothing was switched', str(error))
        self.assertEqual(world.names(), {WEB: (IMAGE, 9151, True), WORKER: (IMAGE, None, True)})
        self.assertEqual(world.acts('reload'), [])

    def test_a_previous_pair_that_runs_the_interpreter_is_started_with_the_mode_it_is_given(self):
        # release 1 (A8): never live again (the earlier interpreter's vendor has no BAA) - refused, nothing started
        world = self.switched_in()
        args = switch_back_args(self.tmp, interpreter_mode='live', authorization_ref=RULING)
        details, error = run_holding_the_key(world, install.phase_switch_back, args)
        self.assertIsInstance(error, install.InstallError)
        self.assertIn('--interpreter-mode live is refused', str(error))
        self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost'), [])
        self.assertEqual([shot for shot in world.oneshots if shot[1][-1] == install.INTERPRETER_CREDENTIALS_CHECK], [])
        # replayed it sends nothing: started so, and no key is bound or checked
        world = self.switched_in()
        details, error = run_holding_the_key(world, install.phase_switch_back,
                                             switch_back_args(self.tmp, interpreter_mode='replay'))
        self.assertIsNone(error, error and str(error))
        self.assertNotIn(KEY_MOUNT, flags(world.runs[WORKER], '--mount'))
        webs_never_hold_the_key(self, world)
        self.assertIn('CPT_STUDIO_GEMINI_MODE=replay', flags(world.runs[NEXT], '-e'))
        self.assertIn('interpreter replay) on 9150', details['summary'])


    def test_a_previous_pair_that_codes_is_started_with_the_coding_mode_it_is_given(self):
        # a switch-back from a later Fable coding revision to an earlier one (DECISIONS D351-D353): --coding-mode is the
        # previous pair's, as its own app phase was given it
        world = self.switched_in()
        args = switch_back_args(self.tmp, coding_mode='live', authorization_ref=RULING)
        details, error = run_holding_the_key(world, install.phase_switch_back, args)
        self.assertIsNone(error, error and str(error))
        self.assertEqual(flags(world.runs[WORKER], '--mount')[-1], KEY_MOUNT)
        self.assertEqual(flags(world.runs[WORKER], '--mount').count(KEY_MOUNT), 1)
        webs_never_hold_the_key(self, world)
        for argv in (world.runs[NEXT], world.runs[WORKER]):
            self.assertIn('CPT_STUDIO_CODING_MODE=live', flags(argv, '-e'))
            self.assertIn('CPT_STUDIO_GEMINI_MODE=disabled', flags(argv, '-e'))
        # its loader check ran in the PREVIOUS pair's image, before anything was started
        (image, command, kwargs), = [shot for shot in world.oneshots
                                     if shot[1][-1] == install.CODING_CREDENTIALS_CHECK]
        self.assertEqual((image, kwargs), (OLD_IMAGE, {'network': 'none', 'coding_file': True, 'timeout': 120}))
        self.assertLess(world.events.index(('oneshot', ('manage', 'shell'))),
                        world.events.index(('run', 'web', NEXT, 9150, OLD_IMAGE)))
        self.assertEqual(details['coding_mode'], 'live')
        self.assertIn('coding live) on 9150', details['summary'])

    def test_a_previous_pair_before_the_coding_build_is_started_with_the_coder_disabled_and_no_key(self):
        world = self.switched_in()
        details, error = run_holding_the_key(world, install.phase_switch_back, switch_back_args(self.tmp))
        self.assertIsNone(error, error and str(error))
        for argv in (world.runs[NEXT], world.runs[WORKER]):
            self.assertIn('CPT_STUDIO_CODING_MODE=disabled', flags(argv, '-e'))
            self.assertNotIn(KEY_MOUNT, flags(argv, '--mount'))
        self.assertEqual(details['coding_mode'], 'disabled')
        self.assertNotIn('coding', details['summary'].split(' on ')[0])  # the summary names no mode it did not get


class SwitchBackTargetTests(unittest.TestCase):
    """DECISIONS D51 (the S17 rollback test, D15 assertion 5): a switch-back refuses only on what this revision wrote
    that the revision it returns to would act on, or show, wrongly. A reason that revision reads - participants and
    second reviews by the stage kinds its worker runs, a member's answer and a modifier by its own models - and an
    encounter with no record created since this revision's pair was created are never refusals."""

    def test_the_filter(self):
        hazards = {'a': ['participant', 'unknown'], 'b': ['member_answer'], 'c': ['reinstatement'], 'd': ['unknown']}
        reads = frozenset({'participant', 'member_answer'})
        self.assertEqual(install.switch_back_hazards(hazards, reads, {'a', 'b', 'c'}),
                         {'a': ['unknown'], 'c': ['reinstatement']})
        self.assertEqual(install.switch_back_hazards(hazards, frozenset(), set()), {})
        self.assertIsNone(install.switch_back_hazards(None, reads, {'a'}))  # an unread answer stays unread

    def test_what_the_previous_revision_reads(self):
        with mock.patch.object(install, 'app_script', return_value={'reads': ['member_answer', 'modifier', 'bogus']}):
            self.assertEqual(install.target_reads('img', b'', KINDS_OLD),
                             {'participant', 'second_review', 'second_review_refused', 'second_review_unread',
                              'member_answer', 'modifier'})
        with mock.patch.object(install, 'app_script', return_value={'reads': []}):
            self.assertEqual(install.target_reads('img', b'', install.COMMON_STAGE_KINDS), frozenset())


# --- DECISIONS D59 (the S17 refutation round 2, findings 12, 13 and 14): the switch-back's touched since, the count it
# keeps at B7, and the rollback limit its note states ---------------------------------------------------------------

DAY = dt.datetime(2026, 11, 3, tzinfo=dt.timezone.utc)  # BlueGreenWorld creates its Nth container at 10:0N:00 that day


def at(clock):
    """'HH:MM:SS' on the world's day, as an aware datetime."""
    hours, minutes, seconds = (int(part) for part in clock.split(':'))
    return DAY.replace(hour=hours, minute=minutes, second=seconds)


def replaced_old(tmp, **record):
    """A successful app receipt of this revision that replaced the OLD pair (switch-back's precondition)."""
    return install.write_receipt(tmp, 'app', {'phase': 'app', 'ok': True, 'revision': REVISION, **record, 'details': {
        'replaced': {'web': {'id': 'web-old', 'image': OLD_IMAGE, 'revision': OLD},
                     'worker': {'id': 'worker-old', 'image': OLD_IMAGE, 'revision': OLD}}}})


class SwitchBackSinceTests(TemporaryDirectoryTest):
    """DECISIONS D59 (finding 12): the since of the switch-back's touched filter (D51) is when this revision replaced
    the pair it returns to - the time the app receipt it reads that pair from records (main's started_at) - never the
    current containers' creation, which a later app phase of this same revision that installed a pair and then failed
    made. Through the REAL install.main - receipts written as an install writes them, its clock fixed on the world's
    day - phase_app and phase_switch_back, in BlueGreenWorld, whose TOUCHED_SINCE_READ answers by when each encounter's
    records were created (touched_since's rule)."""

    def setUp(self):
        super().setUp()
        self.receipts = self.tmp / 'receipts'
        self.receipts.mkdir(mode=0o700)
        os.chmod(self.receipts, 0o700)

    def main(self, world, phase, clock):
        """``phase`` through install.main, started at ``clock``: (exit code, the receipt it wrote). main() leaves its
        lock on <receipts>/.lock open, as a process does until it exits; it is closed here after each run (the
        pattern of test_install_r3's run_phase)."""
        output, lock_fds, real_open = io.StringIO(), [], os.open

        def tracking_open(path, flags, mode=0o777, *, dir_fd=None):
            fd = real_open(path, flags, mode, dir_fd=dir_fd)
            if str(path).endswith('/.lock'):
                lock_fds.append(fd)
            return fd
        patches = world.patches() + [
            mock.patch.object(install, 'check_door', return_value={'declaration_commit': OTHER_COMMIT}),
            mock.patch.object(install, 'check_tree', return_value={'mode': 'exact'}),
            mock.patch.object(install, 'utc_now', return_value=clock), mock.patch('sys.stdout', output),
            mock.patch.object(install.os, 'open', tracking_open)]
        for patcher in patches:
            patcher.start()
        try:
            # an app phase names the coder's mode (and, release 4, RL-r1-0-4, billing's); a switch-back the previous
            # pair's (here, Corti disabled)
            modes = (['--coding-mode', 'disabled', '--billing', 'off', '--speech-mode', 'disabled', '--note-mode', 'disabled'] if phase == 'app'
                     else ['--provider-mode', 'disabled'])  # release 4.2 (D682): app names Dictation's modes too
            code = install.main(['--phase', phase, '--revision', REVISION, '--receipts', str(self.receipts), *modes])
        finally:
            for patcher in reversed(patches):
                patcher.stop()
            for fd in lock_fds:
                os.close(fd)
        printed = json.loads(output.getvalue().strip().splitlines()[-1])
        self.assertIn('receipt', printed, printed)
        return code, json.loads(Path(printed['receipt']).read_text())

    def installed(self):
        """This revision's app R1 (started 10:02:30) replaced OLD, which served from 10:01: its pair at 10:03, 10:04."""
        world = BlueGreenWorld(self.receipts)
        code, first = self.main(world, 'app', '2026-11-03T10:02:30Z')
        self.assertEqual((code, first['ok'], first['details']['replaced']['web']['revision']), (0, True, OLD), first)
        self.assertEqual((world.containers[WEB]['created'], world.containers[WORKER]['created']),
                         ('2026-11-03T10:03:00.000000Z', '2026-11-03T10:04:00.000000Z'))
        return world

    def test_d59_a_failed_app_of_this_revision_after_a_reinstatement_never_hides_it_from_the_switch_back(self):
        world = self.installed()
        # a reviewer's reinstatement on a new-path assessment, on this revision's web under R1's pair
        world.hazards_answer, world.record_times = {'e1': ['reinstatement']}, {'e1': [at('10:04:30')]}
        # R2, this same revision again (a provider-mode switch): its pair is installed at 10:05 and 10:06, then its
        # recompute fails, so its receipt is not ok - and the newest successful one is still R1's
        world.fail[('recompute', IMAGE, 'all')] = install.InstallError('the recompute failed')
        code, second = self.main(world, 'app', '2026-11-03T10:04:45Z')
        self.assertEqual((code, second['ok']), (1, False))
        self.assertIn('still parked (*-previous): remove it by hand', second['error'])
        for name in (WEB + '-previous', WORKER + '-previous'):  # removed by hand, as R2's receipt says
            world.containers.pop(name)
        self.assertEqual(world.containers[WEB]['created'], '2026-11-03T10:05:00.000000Z')
        mark = len(world.events)
        code, back = self.main(world, 'switch-back', '2026-11-03T10:07:00Z')
        self.assertEqual((code, back['ok']), (1, False), back.get('details'))
        self.assertIn('1 encounter(s): reinstatement 1 hold records an older revision would act on', back['error'])
        self.assertIn('nothing was started or stopped', back['error'])
        self.assertEqual(back['details'], {'hazards': {'e1': ['reinstatement']},
                                           'touched_since': '2026-11-03T10:02:30+00:00'})
        self.assertEqual([event for event in world.events[mark:]
                          if event[0] in ('run', 'stop', 'rename', 'vhost', 'reload', 'close')], [])
        self.assertEqual(world.touched_since_seen, ['2026-11-03T10:02:30+00:00'])  # R1's start, not R2's pair (10:05)
        self.assertEqual(world.names(), {WEB: (IMAGE, 9150, True), WORKER: (IMAGE, None, True)})

    def test_d59_the_touched_since_is_the_receipts_own_time_and_the_closes_keep_this_pairs(self):
        world = self.installed()
        # what the pair before R1 left there - written before R1 began - is its own status quo (D51, as before)
        world.hazards_answer, world.record_times = {'e2': ['unknown']}, {'e2': [at('10:02:10')]}
        code, back = self.main(world, 'switch-back', '2026-11-03T10:07:00Z')
        self.assertEqual((code, back['ok']), (0, True), back.get('error'))
        self.assertEqual(world.names(), {WEB: (OLD_IMAGE, 9150, True), WORKER: (OLD_IMAGE, None, True)})
        # every touched read - the check, B4's and both closes' - from R1's start
        self.assertEqual(world.touched_since_seen, ['2026-11-03T10:02:30+00:00'] * 4)
        details = back['details']
        self.assertEqual((details['touched_since'], details['since']),
                         ('2026-11-03T10:02:30+00:00', '2026-11-03T10:03:00+00:00'))
        first, second = world.closes  # the closes keep their own since: this pair's creation, then B4's close
        self.assertEqual(first['since'], at('10:03:00'))
        self.assertGreater(second['since'], first['since'])
        # control: one record of e2 since R1 began - while the previous pair still served, before R1's pair existed -
        # and the same switch-back refuses (an earlier since names more encounters: fail-closed)
        for path in self.receipts.glob('switch-back-*.json'):
            path.unlink()
        world = self.installed()
        world.hazards_answer, world.record_times = {'e2': ['unknown']}, {'e2': [at('10:02:40')]}
        code, back = self.main(world, 'switch-back', '2026-11-03T10:07:00Z')
        self.assertEqual((code, back['details']['hazards']), (1, {'e2': ['unknown']}))

    def test_d65_the_earliest_app_of_this_revision_that_replaced_the_same_target_gives_the_since(self):
        # D65 (D59's review): app R1 replaced OLD at 10:02:30; a switch-back refused at B7; the recovery app R3 at 10:06:30
        # replaced OLD again. What this revision wrote between R1 and R3 is still its own: the since is R1's start.
        ctx = install.Context(switch_back_args(self.tmp), self.tmp)

        def put(name, started, target, ok=True, revision=REVISION):
            path = self.tmp / name
            path.write_text(json.dumps({'phase': 'app', 'ok': ok, 'revision': revision, 'started_at': started,
                                        'details': {'replaced': {'web': {'image': OLD_IMAGE, 'revision': target}}}}))
            return path
        put('app-20261103T100230000000Z.json', '2026-11-03T10:02:30Z', OLD)
        put('app-20261103T100630000000Z.json', '2026-11-03T10:06:30Z', OLD)
        entry = install.require_receipt_entry(ctx, 'app')
        self.assertEqual(entry[1]['started_at'], '2026-11-03T10:06:30Z')  # the receipt the target is read from: R3
        self.assertEqual(install.replaced_since(ctx, entry), at('10:02:30'))
        # another revision's receipt never moves the since
        put('app-20261103T100120000000Z.json', '2026-11-03T10:01:20Z', OLD, True, 'e' * 40)
        self.assertEqual(install.replaced_since(ctx, install.require_receipt_entry(ctx, 'app')), at('10:02:30'))
        # D110: one of this revision that parked nothing and failed moves it - every app receipt of this revision
        # counts, whatever it replaced and however it ended (it was 10:02:30 under D95)
        (self.tmp / 'app-20261103T100115000000Z.json').write_text(json.dumps(
            {'phase': 'app', 'ok': False, 'revision': REVISION, 'started_at': '2026-11-03T10:01:15Z',
             'details': {'replaced': {}}}))
        self.assertEqual(install.replaced_since(ctx, install.require_receipt_entry(ctx, 'app')), at('10:01:15'))
        # D95: one of this revision that served - failed once it had parked the old web, or successful over ANOTHER
        # target - moves it: what this revision wrote from then on was never the target's
        put('app-20261103T100110000000Z.json', '2026-11-03T10:01:10Z', OLD, False, REVISION)
        self.assertEqual(install.replaced_since(ctx, install.require_receipt_entry(ctx, 'app')), at('10:01:10'))
        put('app-20261103T100100000000Z.json', '2026-11-03T10:01:00Z', 'c' * 40, True, REVISION)
        self.assertEqual(install.replaced_since(ctx, install.require_receipt_entry(ctx, 'app')), at('10:01:00'))

    def test_d59_a_receipt_that_records_no_time_falls_back_to_the_pair_and_the_later_app_receipts(self):
        world = BlueGreenWorld(self.tmp, live=9151, serving=(REVISION, IMAGE))  # this revision's pair: 10:01, 10:02
        ctx = install.Context(switch_back_args(self.tmp), self.tmp)

        def put(name, **record):
            path = self.tmp / name
            path.write_text(json.dumps({'phase': 'app', 'revision': REVISION, **record}))
            return path
        target = put('app-20261103T100000000000Z.json', ok=True, details={'replaced': {}})
        entry = install.require_receipt_entry(ctx, 'app')
        self.assertEqual(entry, (target, json.loads(target.read_text())))  # the receipt latest_receipt gives
        since = lambda: install.replaced_since(ctx, install.require_receipt_entry(ctx, 'app'))  # noqa: E731
        patches = world.patches()
        for patcher in patches:
            patcher.start()
        try:
            self.assertEqual(since(), at('10:01:00'))  # no later receipt: the pair's creation
            # later app receipts of this revision, not ok: each counts from the earliest time it records, else from
            # when it was written; another revision's, or another phase's never
            put('app-20261103T100500000000Z.json', ok=False, revision=OLD, started_at='2026-11-03T09:10:00Z')
            put('rollback-app-20261103T100600000000Z.json', phase='rollback-app', ok=False,
                started_at='2026-11-03T09:20:00Z')
            self.assertEqual(since(), at('10:01:00'))
            # D110: an EARLIER one of this revision, not ok, counts too - no switch-back bounds it, and every app
            # receipt of this revision counts, however it ended (D95 left it out: 10:01:00). Removed again, so what
            # follows reads the fallback as before
            earlier = put('app-20261103T095900000000Z.json', ok=False, started_at='2026-11-03T09:00:00Z')
            self.assertEqual(since(), at('09:00:00'))
            earlier.unlink()
            self.assertEqual(since(), at('10:01:00'))
            put('app-20261103T100700000000Z.json', ok=False, details={'steps': {'S1': '2026-11-03T10:00:40.250Z'}})
            self.assertEqual(since(), at('10:00:40').replace(microsecond=250000))
            put('app-20261103T100800000000Z.json', ok=False, started_at='2026-11-03T10:00:30Z',
                details={'steps': {'S1': '2026-11-03T10:00:31.000Z'}})
            self.assertEqual(since(), at('10:00:30'))
            put('app-20261103T100010000000Z.json', ok=False)  # records nothing: when it was written
            self.assertEqual(since(), at('10:00:10'))
            # a receipt that records its time: that time, whatever the containers or the later receipts say - and,
            # D95 and D110, no later than any earlier app receipt of this revision: here the first one, which records
            # no time, counts from when it was written
            put('app-20261103T100900000000Z.json', ok=True, started_at='2026-11-03T10:30:00Z', details={'replaced': {}})
            self.assertEqual(since(), at('10:00:00'))
        finally:
            for patcher in reversed(patches):
                patcher.stop()
        self.assertEqual(install.receipt_moments({'started_at': 'never', 'details': {'steps': {'S1': 7}}}), [])
        self.assertEqual(install.written_moment(Path('app-20261103T100010000000Z.json')), at('10:00:10'))
        self.assertIsNone(install.written_moment(Path('app-latest.json')))


class DrainCountWorld(BlueGreenWorld):
    """CODING_MADE answers ``before`` until this revision's web has been drained, then ``after``: a member coded a
    document on that web while it drained, after B4's count (the S17 refutation, finding 14's shape)."""
    before = after = None

    def app_script(self, image_id, env_bytes, body, params, **kwargs):
        if body == install.CODING_MADE:
            drained = any(event[0] == 'drain' for event in self.events)
            self.coding_answer = self.after if drained else self.before
        return super().app_script(image_id, env_bytes, body, params, **kwargs)


class SwitchBackCountTests(TemporaryDirectoryTest):
    """DECISIONS D59 (finding 14): B7 counts again what this revision coded and does not carry back before its close may
    refuse - so a receipt that stops there, with the previous web serving those rows and its worker held, carries B7's
    count beside B4's - never refusing on it."""

    def world(self, cls=BlueGreenWorld):
        world = cls(self.tmp, live=9151, serving=(REVISION, IMAGE))
        world.stage_kinds[IMAGE] = KINDS_OLD + ['code']
        replaced_old(self.tmp)
        return world

    def counted(self, b7_hazards):
        world = self.world(DrainCountWorld)
        world.before = coded()
        world.after = coded(['e9'], ['e9'], rounds=1)
        answers = iter([{'closed': 0, 'kinds': [], 'hazards': {}, 'relabel': []},
                        {'closed': 1, 'kinds': ['code'], 'hazards': b7_hazards, 'relabel': ['e9']}])
        world.close = lambda *args: (world.act('close', args[0], tuple(args[5])), world.closes.append(args),
                                     world.done(next(answers)))[2]
        details, error = run_holding_the_key(world, install.phase_switch_back, switch_back_args(self.tmp))
        return world, details, error

    def test_d59_a_b7_refusal_carries_b7s_count_with_b4s_beside_it(self):
        world, details, error = self.counted({'e1': ['open_stage']})  # a coding job still open after B7's close
        self.assertIsInstance(error, install.InstallError)
        self.assertIn("the previous revision's worker was not started", str(error))
        record = error.details
        self.assertEqual(record['failed_at'], 'B7')
        self.assertEqual((record['not_carried_back']['created'], record['not_carried_back_at_b4']['created']),
                         (['e9'], []))
        self.assertIn('this revision coded 1 encounter in 1 round', record['not_carried_back']['note'])
        self.assertIn('coded no encounter', record['not_carried_back_at_b4']['note'])
        reads = [index for index, event in enumerate(world.events) if event == ('coding', IMAGE)]
        self.assertEqual(len(reads), 2)
        self.assertLess(world.events.index(('drain', 9151)), reads[1])  # once this revision's web was drained
        self.assertEqual(world.names()[WEB], (OLD_IMAGE, 9150, True))  # the previous web serves, its worker held
        self.assertFalse([name for name, c in world.containers.items() if c['role'] == 'worker' and c['running']])
        # control: with nothing named at B7 the switch-back finishes, and its record says the same
        world, details, error = self.counted({})
        self.assertIsNone(error, error and str(error))
        self.assertEqual((details['not_carried_back']['created'], details['not_carried_back_at_b4']['created']),
                         (['e9'], []))


# --- DECISIONS D82, D83 and D84 (refutation round 3, findings 13, 14 and 15): the switch-back's since never reaches
# across a completed switch-back to its target; after a same-revision re-run its target is the pair an earlier app since
# the last switch-back replaced; INSTALL.md states the since as replaced_since reads it -----------------------------------

C_IMAGE = 'sha256:' + '7' * 64  # an image no BlueGreenWorld holds (gone)
C_REVISION = 'c' * 40


class SwitchBackRound3Tests(TemporaryDirectoryTest):
    """DECISIONS D82 (finding 13): the since is the earliest time recorded by the app receipt the target is read from and
    by every successful app receipt of this revision that replaced the same target, counting only those written after
    this revision's newest successful switch-back to that target - what the target wrote while it served again after a
    completed switch-back is its own. D83 (finding 14): when the newest successful app receipt replaced this same
    revision, the target is the web replaced by the newest app receipt since the last successful switch-back that names
    another revision whose image is present - a successful one, or one that failed once its switch had finished - and
    the since is read from that receipt. D84 (finding 15): INSTALL.md says so. Through the REAL install.main in
    BlueGreenWorld (SwitchBackSinceTests.main), and on receipts written by hand."""

    def setUp(self):
        super().setUp()
        self.receipts = self.tmp / 'receipts'
        self.receipts.mkdir(mode=0o700)
        os.chmod(self.receipts, 0o700)

    def main(self, world, phase, clock):
        return SwitchBackSinceTests.main(self, world, phase, clock)

    def served(self, world, image, port):
        self.assertEqual(world.names(), {WEB: (image, port, True), WORKER: (image, None, True)})

    def put(self, phase, stamp, **record):
        """A receipt written by hand, named as write_receipt names it ('<phase>-<stamp>.json')."""
        path = self.receipts / f'{phase}-{stamp}.json'
        path.write_text(json.dumps({'phase': phase, 'revision': REVISION, **record}))
        return path

    def app(self, stamp, started, target, *, image=OLD_IMAGE, ok=True):
        return self.put('app', stamp, ok=ok, started_at=started,
                        details={'replaced': {'web': {'image': image, 'revision': target}}})

    def back(self, stamp, started, target=OLD, *, ok=True, revision=REVISION):
        return self.put('switch-back', stamp, ok=ok, revision=revision, started_at=started,
                        details={'previous': {'image': OLD_IMAGE, 'revision': target}})

    def ctx(self):
        return install.Context(switch_back_args(self.receipts), self.receipts)

    def target(self, world=None):
        """switch_back_target over the hand-written receipts, its image reads answered by ``world``: (the receipt's
        name, image, revision)."""
        world = world or BlueGreenWorld(self.tmp, live=9151, serving=(REVISION, IMAGE))
        with mock.patch.object(install, 'inspect', world.inspect):
            ctx = self.ctx()
            entry, image, revision = install.switch_back_target(ctx, install.require_receipt_entry(ctx, 'app'))
        return entry[0].name, image, revision

    # -- D82 -----------------------------------------------------------------------------------------------------------

    def test_d82_records_the_target_wrote_while_it_served_after_a_completed_switch_back_never_refuse(self):
        # finding 13's sequence: app R1 replaced OLD at 10:02:30; a switch-back completed at 10:07 (OLD serves again);
        # OLD's own worker writes e2's record at 10:20; app R2 replaces OLD at 10:30; a switch-back at 10:40
        world = BlueGreenWorld(self.receipts)
        code, first = self.main(world, 'app', '2026-11-03T10:02:30Z')
        self.assertEqual((code, first['details']['replaced']['web']['revision']), (0, OLD), first.get('error'))
        code, back = self.main(world, 'switch-back', '2026-11-03T10:07:00Z')
        self.assertEqual((code, back['ok']), (0, True), back.get('error'))
        self.served(world, OLD_IMAGE, 9150)
        for reason in ('unknown', 'outcome'):  # the reasons OLD writes itself and does not read
            with self.subTest(reason=reason):
                world.hazards_answer, world.record_times = {'e2': [reason]}, {'e2': [at('10:20:00')]}
                code, second = self.main(world, 'app', '2026-11-03T10:30:00Z')
                self.assertEqual((code, second['details']['replaced']['web']['revision']), (0, OLD), second.get('error'))
                world.touched_since_seen.clear()
                code, again = self.main(world, 'switch-back', '2026-11-03T10:40:00Z')
                self.assertEqual((code, again['ok']), (0, True), again.get('error'))
                self.assertEqual(again['details']['touched_since'], '2026-11-03T10:30:00+00:00')  # R2's start
                self.assertEqual(world.touched_since_seen, ['2026-11-03T10:30:00+00:00'] * 4)
                self.served(world, OLD_IMAGE, 9150)
        # control: a record written since R2 began is this revision's, and is named
        world.hazards_answer, world.record_times = {'e2': ['unknown']}, {'e2': [at('10:52:00')]}
        code, third = self.main(world, 'app', '2026-11-03T10:50:00Z')
        self.assertEqual(code, 0, third.get('error'))
        mark = len(world.events)
        code, refused = self.main(world, 'switch-back', '2026-11-03T11:00:00Z')
        self.assertEqual((code, refused['details']), (1, {'hazards': {'e2': ['unknown']},
                                                          'touched_since': '2026-11-03T10:50:00+00:00'}))
        self.assertIn('nothing was started or stopped', refused['error'])
        self.assertEqual([event for event in world.events[mark:]
                          if event[0] in ('run', 'stop', 'rename', 'vhost', 'reload', 'close')], [])

    def test_d82_only_a_completed_switch_back_to_the_same_target_bounds_the_since(self):
        self.app('20261103T100230000000Z', '2026-11-03T10:02:30Z', OLD)
        bound = self.back('20261103T100700000000Z', '2026-11-03T10:07:00Z')
        self.app('20261103T103000000000Z', '2026-11-03T10:30:00Z', OLD)
        since = lambda: install.replaced_since(self.ctx(), install.require_receipt_entry(self.ctx(), 'app'))  # noqa
        self.assertEqual(since(), at('10:30:00'))  # D82: never across the completed switch-back
        # a switch-back that did not complete (refused at B7: D65's recovery), one to another target, and another
        # revision's are no bound: the since reaches R1's start, as D65 reads it
        for change in ({'ok': False}, {'details': {'previous': {'image': C_IMAGE, 'revision': C_REVISION}}},
                       {'revision': 'e' * 40}):
            with self.subTest(change=change):
                bound.write_text(json.dumps({'phase': 'switch-back', 'revision': REVISION, 'ok': True,
                                             'started_at': '2026-11-03T10:07:00Z',
                                             'details': {'previous': {'image': OLD_IMAGE, 'revision': OLD}},
                                             **change}))
                self.assertEqual(since(), at('10:02:30'))
        # a later completed switch-back to the same target bounds it again, whatever came before it
        self.back('20261103T102000000000Z', '2026-11-03T10:20:00Z')
        self.assertEqual(since(), at('10:30:00'))

    def test_d82_a_receipt_older_than_that_switch_back_gives_the_switch_backs_own_start(self):
        # R1 replaced OLD; a switch-back to OLD completed; a later app over OLD failed (its receipt is not ok), so the
        # newest successful receipt - the one the target is read from - is R1's, older than the switch-back
        self.app('20261103T100230000000Z', '2026-11-03T10:02:30Z', OLD)
        self.back('20261103T100700000000Z', '2026-11-03T10:07:00Z')
        self.app('20261103T103000000000Z', '2026-11-03T10:30:00Z', OLD, ok=False)
        ctx = self.ctx()
        entry = install.require_receipt_entry(ctx, 'app')
        self.assertEqual(entry[1]['started_at'], '2026-11-03T10:02:30Z')
        self.assertEqual(install.replaced_since(ctx, entry), at('10:07:00'))  # never across it, fail-closed after it

    # -- D83 -----------------------------------------------------------------------------------------------------------

    def test_d83_a_same_revision_rerun_switches_back_to_the_pair_the_earlier_app_replaced(self):
        # finding 14 (a): app R1 replaced OLD at 10:02:30; app R2, this same revision again (a provider-mode switch),
        # replaced R1's pair at 10:10; the switch-back returns to OLD, its since R1's start
        world = BlueGreenWorld(self.receipts)
        code, first = self.main(world, 'app', '2026-11-03T10:02:30Z')
        self.assertEqual(code, 0, first.get('error'))
        code, second = self.main(world, 'app', '2026-11-03T10:10:00Z')
        self.assertEqual((code, second['details']['replaced']['web']['revision']), (0, REVISION), second.get('error'))
        self.served(world, IMAGE, 9150)
        code, back = self.main(world, 'switch-back', '2026-11-03T10:20:00Z')
        self.assertEqual((code, back['ok']), (0, True), back.get('error'))
        self.assertEqual(back['details']['previous'], {'image': OLD_IMAGE, 'revision': OLD})
        self.assertEqual(back['details']['touched_since'], '2026-11-03T10:02:30+00:00')
        self.assertIn('switched back to bbbbbbbbbbbb', back['details']['summary'])
        self.served(world, OLD_IMAGE, 9151)

    def test_d83_a_failed_first_app_recovered_and_run_again_switches_back_to_the_pair_it_replaced(self):
        # finding 14 (b): the first app over OLD (10:02:30) installs its pair and its recompute fails (not ok); the
        # parked pair is removed by hand, as its receipt says, and app runs again (10:10, replacing this revision)
        world = BlueGreenWorld(self.receipts)
        world.fail[('recompute', IMAGE, 'all')] = install.InstallError('the recompute failed')
        code, first = self.main(world, 'app', '2026-11-03T10:02:30Z')
        self.assertEqual((code, first['ok'], first['details']['replaced']['web']['revision']), (1, False, OLD))
        self.assertIn('still parked (*-previous): remove it by hand', first['error'])
        for name in (WEB + '-previous', WORKER + '-previous'):
            world.containers.pop(name)
        code, second = self.main(world, 'app', '2026-11-03T10:10:00Z')
        self.assertEqual((code, second['details']['replaced']['web']['revision']), (0, REVISION), second.get('error'))
        code, back = self.main(world, 'switch-back', '2026-11-03T10:20:00Z')
        self.assertEqual((code, back['ok']), (0, True), back.get('error'))
        self.assertEqual(back['details']['previous'], {'image': OLD_IMAGE, 'revision': OLD})
        self.assertEqual(back['details']['touched_since'], '2026-11-03T10:02:30+00:00')  # the failed first app's start
        self.served(world, OLD_IMAGE, 9151)

    def test_d83_the_since_is_read_from_the_receipt_the_target_is_read_from(self):
        # what this revision wrote under R1's pair, before the same-revision re-run, is its own: a reinstatement made
        # at 10:05 refuses the switch-back (the re-run's own start, 10:10, would drop it)
        world = BlueGreenWorld(self.receipts)
        self.assertEqual(self.main(world, 'app', '2026-11-03T10:02:30Z')[0], 0)
        world.hazards_answer, world.record_times = {'e1': ['reinstatement']}, {'e1': [at('10:05:00')]}
        self.assertEqual(self.main(world, 'app', '2026-11-03T10:10:00Z')[0], 0)
        mark = len(world.events)
        code, back = self.main(world, 'switch-back', '2026-11-03T10:20:00Z')
        self.assertEqual((code, back['details']), (1, {'hazards': {'e1': ['reinstatement']},
                                                       'touched_since': '2026-11-03T10:02:30+00:00'}))
        self.assertEqual([event for event in world.events[mark:]
                          if event[0] in ('run', 'stop', 'rename', 'vhost', 'reload', 'close')], [])
        self.served(world, IMAGE, 9150)

    def test_d83_the_target_is_the_newest_receipt_since_the_last_switch_back_naming_another_present_revision(self):
        self.app('20261103T100100000000Z', '2026-11-03T10:01:00Z', OLD)
        self.app('20261103T100200000000Z', '2026-11-03T10:02:00Z', C_REVISION, image=C_IMAGE)  # its image is gone
        self.app('20261103T100300000000Z', '2026-11-03T10:03:00Z', REVISION, image=IMAGE)
        self.assertEqual(self.target(), ('app-20261103T100100000000Z.json', OLD_IMAGE, OLD))  # C's is passed over
        # a failed app that recorded no replaced web (an undo, the S4 keep layout) is passed over; one that recorded the
        # web it replaced - its switch had finished - is read, newest first
        self.put('app', '20261103T100110000000Z', ok=False, started_at='2026-11-03T10:01:10Z',
                 details={'replaced': {'worker': {'image': OLD_IMAGE, 'revision': OLD}}})
        self.assertEqual(self.target()[0], 'app-20261103T100100000000Z.json')
        self.app('20261103T100120000000Z', '2026-11-03T10:01:20Z', OLD, ok=False)
        self.assertEqual(self.target()[0], 'app-20261103T100120000000Z.json')
        # another revision's receipt, or another phase's, is never read
        self.put('app', '20261103T100130000000Z', ok=True, revision='e' * 40, started_at='2026-11-03T10:01:30Z',
                 details={'replaced': {'web': {'image': OLD_IMAGE, 'revision': OLD}}})
        self.assertEqual(self.target()[0], 'app-20261103T100120000000Z.json')
        # the newest successful receipt naming another revision is the target, as before D83, with no search
        self.app('20261103T100400000000Z', '2026-11-03T10:04:00Z', OLD)
        self.assertEqual(self.target()[0], 'app-20261103T100400000000Z.json')

    def test_d83_a_receipt_before_the_last_switch_back_is_never_read_and_with_none_nothing_is_switched(self):
        self.app('20261103T100230000000Z', '2026-11-03T10:02:30Z', OLD)
        bound = self.back('20261103T100700000000Z', '2026-11-03T10:07:00Z')
        self.app('20261103T103000000000Z', '2026-11-03T10:30:00Z', REVISION, image=IMAGE)
        with self.assertRaisesRegex(install.InstallError, 'this same revision.*nothing to switch back to'):
            self.target()
        bound.write_text(json.dumps({'phase': 'switch-back', 'revision': REVISION, 'ok': False,
                                     'started_at': '2026-11-03T10:07:00Z'}))  # one that did not complete: no bound
        self.assertEqual(self.target()[0], 'app-20261103T100230000000Z.json')
        # through the phase: only receipts naming this same revision, and nothing is started or stopped
        for path in self.receipts.glob('*.json'):
            path.unlink()
        world = BlueGreenWorld(self.receipts, live=9151, serving=(REVISION, IMAGE))
        self.app('20261103T100230000000Z', '2026-11-03T10:02:30Z', REVISION, image=IMAGE)
        self.app('20261103T100300000000Z', '2026-11-03T10:03:00Z', C_REVISION, image=C_IMAGE)  # its image is gone
        self.app('20261103T100400000000Z', '2026-11-03T10:04:00Z', REVISION, image=IMAGE)
        code, back = self.main(world, 'switch-back', '2026-11-03T10:20:00Z')
        self.assertEqual(code, 1)
        self.assertIn('is this same revision, and no app receipt of this revision since its last switch-back names '
                      'another revision whose image is present: there is nothing to switch back to', back['error'])
        self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost', 'reload', 'close'), [])

    # -- D84 -----------------------------------------------------------------------------------------------------------

    def test_d84_install_md_states_the_since_and_the_target_as_they_are_read(self):
        said = ' '.join((APP_ROOT / 'ops' / 'INSTALL.md').read_text(encoding='utf-8').split())
        switch = said.split('## Switching back', 1)[1].split('## Reinstalling an older revision', 1)[0]
        for phrase in (
                # D95 and D110 (refutation round 4, finding 20): the since as replaced_since reads it
                'That time is the earliest `started_at` of the `app` receipt the pair is read from and of every `app` '
                "receipt of this revision written after this revision's last successful `switch-back` to that pair, "
                'whatever it replaced and however it ended (DECISIONS D59, D65, D82, D95 and D110)',
                'one undone after it parked a role; a swap undone after its web had served, whose receipt records '
                'nothing it replaced; one interrupted, or refused before anything changed',
                'an earlier time names more encounters, which only refuses more',
                'A receipt whose order cannot be told from its name is counted too',
                'It never reaches across that `switch-back`: what the pair wrote while it served again after it, '
                "until this revision's next `app` began, is its own",
                "A `switch-back` that did not complete, one to another revision and another revision's are no such "
                'bound',
                'the time is that `switch-back`\'s own `started_at`',
                'When that `app` replaced this same revision - a same-revision re-run',
                'the pair is read instead from the newest `app` receipt of this revision written since its last '
                'successful `switch-back` that names another revision whose image is still present (DECISIONS D83)',
                'or one that failed once its switch had finished',
                'With none, there is nothing to switch back to'):
            self.assertIn(phrase, switch)
        self.assertNotIn('the one the same `app` receipt records for its phase', switch)  # D59's wording, before D82
        for stale in ('every successful `app` receipt of this revision that replaced the same pair',
                      'until an `app` replaced it once more'):  # D82's wording, before D95 and D110
            self.assertNotIn(stale, switch)


class D95SinceAcrossServedAppsTests(TemporaryDirectoryTest):
    """DECISIONS D95 (the round-3 review of D82/D83): every app of this revision that served after the last completed
    switch-back sets the since - a failed first app whose switch had finished (D83 reads it as the target), and an app
    undone after its switch (it records replaced={'worker'}). Both sequences run through the real install.main; the
    safety property is that no switch-back completes while a reinstatement this revision's web wrote stands."""

    def setUp(self):
        super().setUp()
        self.receipts = self.tmp / 'receipts'
        self.receipts.mkdir(mode=0o700)
        os.chmod(self.receipts, 0o700)

    def main(self, world, phase, clock):
        return SwitchBackSinceTests.main(self, world, phase, clock)

    def test_d95_path_p_a_failed_first_apps_window_is_never_dropped(self):
        world = BlueGreenWorld(self.receipts)
        world.fail[('recompute', IMAGE, 'all')] = install.InstallError('the recompute failed (synthetic)')
        code, a0 = self.main(world, 'app', '2026-11-03T10:02:30Z')
        self.assertFalse(a0['ok'])
        for name in (WEB + '-previous', WORKER + '-previous'):
            world.containers.pop(name, None)
        self.main(world, 'app', '2026-11-03T10:10:00Z')
        world.record_times = {'e1': [at('10:21:00')]}  # a reinstatement written while SB1 drains this revision's web
        answers = iter([{'closed': 0, 'kinds': [], 'hazards': {}, 'relabel': []},
                        {'closed': 0, 'kinds': [], 'hazards': {'e1': ['reinstatement']}, 'relabel': []}])
        real_close = world.close

        def close(*args):
            world.act('close', args[0], tuple(args[5]))
            world.closes.append(args)
            return world.done(next(answers))
        world.close = close
        code, sb1 = self.main(world, 'switch-back', '2026-11-03T10:20:00Z')
        world.close = real_close
        self.assertFalse(sb1['ok'])
        for name in (WEB + '-previous', WORKER + '-previous'):
            world.containers.pop(name, None)
        self.main(world, 'app', '2026-11-03T10:30:00Z')
        world.hazards_answer = {'e1': ['reinstatement']}  # it still stands
        code, sb2 = self.main(world, 'switch-back', '2026-11-03T10:40:00Z')
        self.assertFalse(sb2['ok'])
        self.assertEqual((sb2.get('details') or {}).get('hazards'), {'e1': ['reinstatement']})

    def test_d95_an_app_undone_after_its_switch_still_counts(self):
        world = BlueGreenWorld(self.receipts)
        self.main(world, 'app', '2026-11-03T10:02:30Z')
        code, sb1 = self.main(world, 'switch-back', '2026-11-03T10:07:00Z')
        self.assertTrue(sb1['ok'])
        world.record_times = {'e1': [at('10:31:00')]}  # written through A2's web before its undo
        world.close_answer = {'closed': 1, 'kinds': [], 'hazards': {'e1': ['reinstatement']}, 'relabel': []}
        world.fail[('https', 9151)] = install.InstallError('https://cpt.quillmd.com/health/ did not serve it (synthetic)')
        code, a2 = self.main(world, 'app', '2026-11-03T10:30:00Z')
        self.assertFalse(a2['ok'])
        self.assertTrue(((a2.get('details') or {}).get('replaced') or {}))  # it parked something before its undo
        self.main(world, 'app', '2026-11-03T10:40:00Z')
        world.hazards_answer = {'e1': ['reinstatement']}  # it still stands
        code, sb2 = self.main(world, 'switch-back', '2026-11-03T10:50:00Z')
        self.assertFalse(sb2['ok'])
        self.assertEqual((sb2.get('details') or {}).get('hazards'), {'e1': ['reinstatement']})


class D110SinceCountsEveryAppReceiptTests(TemporaryDirectoryTest):
    """DECISIONS D110 (refutation round 4, findings 21 and 20): every app receipt of this revision written after the
    bound - this revision's last completed switch-back to the target (D82) - counts toward the since, whatever it
    replaced and however it ended. D95 counted a successful one, or one that parked a role ('replaced' non-empty); a
    swap undone after its web had served records no 'replaced', so its window was dropped and the switch-back handed a
    record written in it to the previous revision's worker. Through the REAL install.main in BlueGreenWorld
    (SwitchBackSinceTests.main), and on receipts written by hand. INSTALL.md (the D84 pin) and the docstrings state the
    since as replaced_since reads it (finding 20)."""

    def setUp(self):
        super().setUp()
        self.fresh('receipts')

    def fresh(self, label):
        """A receipts directory of its own, which main() then writes to."""
        self.receipts = self.tmp / label
        self.receipts.mkdir(mode=0o700)
        os.chmod(self.receipts, 0o700)
        return self.receipts

    def main(self, world, phase, clock):
        return SwitchBackSinceTests.main(self, world, phase, clock)

    def test_d110_finding_21_a_swap_undone_after_its_web_served_counts_while_its_record_stands(self):
        # finding 21: an outage state - the HTTPS stage proxies to 9150 and OLD's pair is stopped, so no web answers it
        # and A1 is a swap (replacement_plan's 'fresh', on 9150). A1 parks OLD's pair, starts this revision's web on
        # 9150 - in front of traffic - and its worker never becomes ready; the undo's close names e1 for a reason OLD's
        # worker acts on, so OLD's web is restored with its worker held, and the receipt asks for this revision again.
        # A2 replaces OLD blue/green; the switch-back comes while e1's record, written in A1's window, still stands.
        for reason in ('conflict', 'unknown', 'outcome'):
            with self.subTest(reason=reason):
                self.fresh(f'receipts-{reason}')
                world = BlueGreenWorld(self.receipts)
                world.checking = False  # nothing is served through the vhost: no blue/green invariant until A2
                for name in (WEB, WORKER):
                    world.containers[name]['running'] = False
                world.unhealthy.add(WORKER)
                names_e1 = {'closed': 1, 'kinds': [], 'hazards': {'e1': [reason]}, 'relabel': []}
                world.close_answer = json.loads(json.dumps(names_e1))
                world.record_times = {'e1': [at('10:03:30')]}  # e1's only record, written in A1's window
                code, first = self.main(world, 'app', '2026-11-03T10:02:30Z')
                self.assertEqual((code, first['ok']), (1, False))
                self.assertIn('Install this revision again', first['error'])
                for event in (('rename', WORKER, WORKER + '-previous'), ('rename', WEB, WEB + '-previous'),
                              ('run', 'web', WEB, 9150, IMAGE)):  # this revision's web on the HTTPS stage's port
                    self.assertIn(event, world.events)
                # what the receipt records: the undo's close, and no 'replaced' (D95 counted only one that has one);
                # design v2 (step 6b): and the install counts read before the switch (amendment 1, 9.5: printed into
                # the transcript whatever the phase's outcome)
                # release 1 (6.2; refutation A-7): and how many times the migration ran, on a failure too
                self.assertEqual(sorted(first['details']), ['hazards', 'install_counts', 'migrate_attempts',
                                                            'stages_closed', 'states_put_back'])
                self.assertEqual(first['details']['migrate_attempts'], 1)
                self.assertEqual(world.names(), {WEB: (OLD_IMAGE, 9150, True), WORKER: (OLD_IMAGE, None, False)})
                world.unhealthy.discard(WORKER)
                world.checking = True
                world.close_answer = {'closed': 0, 'kinds': [], 'hazards': {}, 'relabel': []}
                code, second = self.main(world, 'app', '2026-11-03T10:30:00Z')
                self.assertEqual((code, second['details']['replaced']['web']['revision']), (0, OLD),
                                 second.get('error'))
                world.hazards_answer = {'e1': [reason]}
                world.close_answer = json.loads(json.dumps(names_e1))  # every close would name it too
                world.touched_since_seen.clear()
                mark = len(world.events)
                code, back = self.main(world, 'switch-back', '2026-11-03T10:40:00Z')
                self.assertEqual((code, back['ok']), (1, False))
                self.assertEqual(back['details'], {'hazards': {'e1': [reason]},
                                                   'touched_since': '2026-11-03T10:02:30+00:00'})  # A1's start
                self.assertIn('nothing was started or stopped', back['error'])
                self.assertEqual(world.touched_since_seen, ['2026-11-03T10:02:30+00:00'])
                self.assertEqual([event for event in world.events[mark:]
                                  if event[0] in ('run', 'stop', 'rename', 'vhost', 'reload', 'close', 'start')], [])
                self.assertEqual(world.names(), {WEB: (IMAGE, 9151, True), WORKER: (IMAGE, None, True)})
                # cleared on this revision's web, the switch-back goes through: the since holds it only while it stands
                world.hazards_answer = {}
                world.close_answer = {'closed': 0, 'kinds': [], 'hazards': {}, 'relabel': []}
                code, back = self.main(world, 'switch-back', '2026-11-03T10:50:00Z')
                self.assertEqual((code, back['ok']), (0, True), back.get('error'))
                self.assertEqual(back['details']['touched_since'], '2026-11-03T10:02:30+00:00')
                self.assertEqual(world.names(), {WEB: (OLD_IMAGE, 9150, True), WORKER: (OLD_IMAGE, None, True)})

    def test_d110_every_app_receipt_of_this_revision_after_the_bound_counts_whatever_it_records(self):
        ctx = install.Context(switch_back_args(self.receipts), self.receipts)

        def put(stamp, started, *, phase='app', revision=REVISION, **record):
            path = self.receipts / f'{phase}-{stamp}.json'
            path.write_text(json.dumps({'phase': phase, 'revision': revision, **record,
                                        **({'started_at': started} if started else {})}))
            return path
        since = lambda: install.replaced_since(ctx, install.require_receipt_entry(ctx, 'app'))  # noqa: E731
        # the bound: a completed switch-back to OLD at 10:03; the target is read from a successful app over OLD at 10:30
        put('20261103T100300000000Z', '2026-11-03T10:03:00Z', phase='switch-back', ok=True,
            details={'previous': {'image': OLD_IMAGE, 'revision': OLD}})
        put('20261103T103000000000Z', '2026-11-03T10:30:00Z', ok=True,
            details={'replaced': {'web': {'image': OLD_IMAGE, 'revision': OLD}}})
        self.assertEqual(since(), at('10:30:00'))
        # never: one of this revision written before that switch-back (D82), another revision's, another phase's
        put('20261103T100200000000Z', '2026-11-03T10:02:00Z', ok=False, details={'replaced': {}})
        put('20261103T102500000000Z', '2026-11-03T10:25:00Z', revision='e' * 40, ok=False)
        put('20261103T102600000000Z', '2026-11-03T10:26:00Z', phase='rollback-app', ok=False)
        self.assertEqual(since(), at('10:30:00'))
        # D110: each of this revision written after it counts, whatever it records - D95 counted none of these
        for stamp, started, record, expected in (
                # a swap undone after its web had served (finding 21): its close, no 'replaced'
                ('20261103T102000000000Z', '2026-11-03T10:20:00Z',
                 {'details': {'hazards': {'e1': ['conflict']}, 'stages_closed': {'closed': 1}, 'states_put_back': {}}},
                 '10:20:00'),
                # interrupted: main's finally wrote it with no details (a KeyboardInterrupt passes its except arms)
                ('20261103T101500000000Z', '2026-11-03T10:15:00Z', {}, '10:15:00'),
                # refused before anything changed: its details name no 'replaced'
                ('20261103T101000000000Z', '2026-11-03T10:10:00Z', {'details': {'plan': {'mode': 'blue-green'}}},
                 '10:10:00'),
                # a blue/green app that failed at S1: it parked nothing
                ('20261103T100500000000Z', '2026-11-03T10:05:00Z', {'details': {'failed_at': 'S1', 'replaced': {}}},
                 '10:05:00'),
                # an InstallError raised with no details, recording no time: from when it was written
                ('20261103T100430000000Z', None, {'details': None}, '10:04:30')):
            with self.subTest(stamp=stamp):
                put(stamp, started, ok=False, **record)
                self.assertEqual(since(), at(expected))

    def test_d110_a_receipt_whose_order_cannot_be_told_from_its_name_is_counted(self):
        # INSTALL.md (Switching back): "A receipt whose order cannot be told from its name is counted too". An app
        # receipt of this revision whose name carries no stamp (receipt_stamp None, so written_after None) counts
        # toward the since as one written after the bound does: an earlier since refuses more (fail-closed). The
        # round-4 review's mutant ME (written_after(...) is not True) skipped it and passed every test before this one.
        ctx = install.Context(switch_back_args(self.receipts), self.receipts)

        def put(name, started, *, phase='app', revision=REVISION, **record):
            path = self.receipts / f'{phase}-{name}.json'
            path.write_text(json.dumps({'phase': phase, 'revision': revision, 'started_at': started, **record}))
            return path
        since = lambda: install.replaced_since(ctx, install.require_receipt_entry(ctx, 'app'))  # noqa: E731
        put('20261103T100300000000Z', '2026-11-03T10:03:00Z', phase='switch-back', ok=True,
            details={'previous': {'image': OLD_IMAGE, 'revision': OLD}})
        put('20261103T103000000000Z', '2026-11-03T10:30:00Z', ok=True,
            details={'replaced': {'web': {'image': OLD_IMAGE, 'revision': OLD}}})
        self.assertEqual(since(), at('10:30:00'))
        unstamped = put('copied-by-hand', '2026-11-03T10:12:00Z', ok=False, details={'replaced': {}})
        self.assertIsNone(install.receipt_stamp(unstamped))
        self.assertEqual(since(), at('10:12:00'))
        # control: another revision's unstamped receipt is never read
        unstamped.unlink()
        put('copied-by-hand', '2026-11-03T10:12:00Z', revision='e' * 40, ok=False)
        self.assertEqual(since(), at('10:30:00'))

    def test_d110_cost_an_app_that_failed_at_s1_counts_so_a_record_the_target_wrote_meanwhile_refuses(self):
        # the recorded cost (finding 18's control): A1 (10:02:30) fails at S1 - its incoming web never became ready,
        # nothing was parked and OLD served alone throughout; OLD writes e2's record at 10:20 ('unknown': a reason it
        # writes itself and does not read); A2 (10:30) replaces OLD. A1's receipt cannot say that its pair never served,
        # so its start is the since and e2 refuses: fail-closed, nothing is handed over (D95 read 10:30 and completed)
        world = BlueGreenWorld(self.receipts)
        world.unhealthy.add(NEXT)
        code, first = self.main(world, 'app', '2026-11-03T10:02:30Z')
        self.assertEqual((code, first['details']['failed_at'], first['details']['replaced']), (1, 'S1', {}))
        self.assertEqual(world.names(), {WEB: (OLD_IMAGE, 9150, True), WORKER: (OLD_IMAGE, None, True)})
        world.unhealthy.discard(NEXT)
        world.hazards_answer, world.record_times = {'e2': ['unknown']}, {'e2': [at('10:20:00')]}
        code, second = self.main(world, 'app', '2026-11-03T10:30:00Z')
        self.assertEqual((code, second['details']['replaced']['web']['revision']), (0, OLD), second.get('error'))
        mark = len(world.events)
        code, back = self.main(world, 'switch-back', '2026-11-03T10:40:00Z')
        self.assertEqual((code, back['details']), (1, {'hazards': {'e2': ['unknown']},
                                                       'touched_since': '2026-11-03T10:02:30+00:00'}))
        self.assertEqual([event for event in world.events[mark:]
                          if event[0] in ('run', 'stop', 'rename', 'vhost', 'reload', 'close', 'start')], [])
        self.assertEqual(world.names(), {WEB: (IMAGE, 9151, True), WORKER: (IMAGE, None, True)})

    def test_d110_finding_20_the_docstrings_state_the_since_as_it_is_read(self):
        since = ' '.join(install.replaced_since.__doc__.split())
        for phrase in ('D82, D95 and D110',
                       'Counted: ``entry`` and every app receipt of this revision written after the bound, whatever it '
                       'replaced and however it ended',
                       "a swap undone after its web had served, whose receipt records no 'replaced' (finding 21: "
                       'hazards, stages_closed and states_put_back)', 'so none is asked whether it served',
                       "the since is the earliest of that switch-back's own start and the receipts counted after it"):
            self.assertIn(phrase, since)
        phase = ' '.join(install.phase_switch_back.__doc__.split())
        self.assertIn('DECISIONS D59, D65, D82, D95 and D110', phase)
        self.assertIn('every app receipt of this revision written after its last successful switch-back to that pair, '
                      "whatever each replaced and however it ended (that switch-back's own start when the receipt the "
                      'pair is read from is older than it)', phase)
        for said, stale in ((since, 'every successful app receipt of this revision that replaced the same target'),
                            (phase, 'the app receipts that replaced it since the last successful switch-back to it')):
            self.assertNotIn(stale, said)  # D82's wording, before D95
