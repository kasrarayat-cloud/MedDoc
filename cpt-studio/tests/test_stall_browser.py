"""The lead's D836 (A) and (B) (repair 19; REFUTE-19's R19-REC-1 and R19-REC-2) in real headed Chromium under Xvfb, its
ATK bridge on a REAL accessibility bus (a private dbus-daemon as the AT-SPI bus; the system's dbus-python presses through
org.a11y.atspi.Action.DoAction: tests/frontend/ax_stall.py), driven by tests/frontend/stall_browser.cjs on the real page
served by the LIVE server - each document made here by the real date stage with DateCoder fakes and each act taken by
this server, judged on what the database then holds. Every press of a probe is made while the page's main thread is busy
with one long task (a slow or loaded device, a GC pause, another script) and heard after it:
  (A) R19-REC-1 - a press that began before the page painted its last write of Code it's words is void: at local
      midnight in Etc/GMT+8 and Etc/GMT-13 (the person's tomorrow typed, the box focused) and after a fill the page did
      not hear (noon), two presses of Code it in one long task of 1.0-3.0 s - a mouse's 600-1000 ms apart, a touch's
      700 ms apart, a screen reader's 300-1500 ms apart - send nothing: the first meets D817 (E) (Code it names the
      date, its words said), the second began before any frame showed them; the designed controls kept: one press in
      the long task meets D817 (E) alone; with no long task, 700 ms apart, the second sends; a long task ending between
      the presses, the second sends; Enter twice and a double click in the long task send nothing;
  (B) R19-REC-2 - two taps queued in one long task, the first on what stood on the card (its box, or its heading), the
      second on Code it, Don't code it, Read again or Bring it back: each act taken with its true record (pointerup,
      touch) on its own row - never 'click' with no pointer, which the record defines as an assistive technology's or a
      script's.
Skipped where node or Playwright is not installed (the reason beginning 'no Playwright at'), or where the bus's tools are
not (xvfb-run, dbus-daemon, the system's dbus-python: 'no accessibility bus'). Firefox and Safari do not run on this host
(REPAIR-16b.md L12). Synthetic data only; nothing beyond 127.0.0.1; no AI or speech call (DateCoder fakes; a coding round
a send starts is only queued)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
import uuid
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.test import LiveServerTestCase, override_settings
from django.utils import timezone

from studio import bulk, jobs, models
from tests.support import bulk as b
from tests.support import rounds as r
from tests.test_ax_browser import BUS_CONF, PASSWORD, PRESS, _bus_missing
from tests.test_bulk_flow import NOT_FOUND
from tests.test_bulk_refute3 import busy
from tests.test_room_browser import unsure_coder
from tests.test_session_news import _TheSiteItself, _live_port, _playwright

ROOT = Path(settings.BASE_DIR)
DRIVER = ROOT / 'tests' / 'frontend' / 'stall_browser.cjs'
STALE = 'Code it now names Dec 9, 2026. Check the date, then press Code it again.'
NAMED = 'Code it for Dec 9, 2026'
ROWS = {'code': bulk.READ_EVENT, 'skip': bulk.LEFT_OUT_EVENT, 'again': bulk.AGAIN_EVENT, 'back': bulk.BROUGHT_BACK_EVENT}
OUTCOME = {'code': 'started', 'skip': 'left_out', 'again': 'reading', 'back': 'brought_back'}
# (A): presses that began before Code it's words were painted - nothing sent
STALLED = [
    {'name': 'mouse 600 ms, 1.0 s long task @gmt+8', 'press': 'mouse', 'n': 2, 'gap': 600, 'stall': 1000, 'lead': 120, 'zone': 'gmt+8'},
    {'name': 'mouse 1000 ms, 2.5 s long task @gmt-13', 'press': 'mouse', 'n': 2, 'gap': 1000, 'stall': 2500, 'zone': 'gmt-13'},
    {'name': 'touch 700 ms, 1.5 s long task @gmt+8', 'press': 'touch', 'n': 2, 'gap': 700, 'stall': 1500, 'zone': 'gmt+8'},
    {'name': 'touch 700 ms, 3.0 s long task @gmt-13', 'press': 'touch', 'n': 2, 'gap': 700, 'stall': 3000, 'zone': 'gmt-13'},
    {'name': 'screen reader 500 ms, 1.2 s long task @gmt-13', 'press': 'ax', 'n': 2, 'gap': 500, 'stall': 1200, 'lead': 120, 'zone': 'gmt-13'},
    {'name': 'screen reader 1500 ms, 3.0 s long task @gmt+8', 'press': 'ax', 'n': 2, 'gap': 1500, 'stall': 3000, 'zone': 'gmt+8'},
    {'name': 'screen reader 300 ms, 1.5 s long task @gmt+8', 'press': 'ax', 'n': 2, 'gap': 300, 'stall': 1500, 'zone': 'gmt+8'},
    {'name': 'silent fill: mouse 800 ms, 2.0 s long task', 'press': 'mouse', 'n': 2, 'gap': 800, 'stall': 2000, 'fill': True},
    {'name': 'silent fill: screen reader 700 ms, 2.5 s long task', 'press': 'ax', 'n': 2, 'gap': 700, 'stall': 2500, 'fill': True},
]
# ... and the designed controls: what each sends
CONTROLS = [
    ({'name': 'control: one press in a 2.5 s long task', 'press': 'mouse', 'n': 1, 'gap': 0, 'stall': 2500, 'zone': 'gmt+8'}, 0),
    ({'name': 'control: no long task, 700 ms apart', 'press': 'mouse', 'n': 2, 'gap': 700, 'stall': 0, 'zone': 'gmt+8'}, 1),
    ({'name': 'control: a 600 ms long task ending between, 700 ms apart', 'press': 'mouse', 'n': 2, 'gap': 700, 'stall': 600,
      'lead': 100, 'zone': 'gmt+8'}, 1),
    ({'name': 'control: Enter twice in a 1.5 s long task', 'press': 'enter', 'n': 2, 'gap': 300, 'stall': 1500, 'zone': 'gmt+8'}, 0),
    ({'name': 'control: a double click in a 1.5 s long task', 'press': 'dbl', 'n': 2, 'gap': 200, 'stall': 1500, 'zone': 'gmt+8'}, 0),
]
# (B): two taps queued, the first on what stood on the card
RECORDS = [{'name': f'two taps queued: {act}', 'act': act, 'first': first, 'press': 'touch', 'n': 2, 'gap': 700, 'stall': 1500}
           for act, first in (('code', '#needDate'), ('skip', '#needDate'), ('again', '#needDate'), ('back', '#needBackTitle'))]


@b.several_batches  # every document in a batch of its own, side by side
class StallBrowserTests(r.CustomerCase, LiveServerTestCase):
    host = '127.0.0.1'
    static_handler = _TheSiteItself

    @classmethod
    def setUpClass(cls):
        if shutil.which('node') is None:
            raise unittest.SkipTest('no Playwright at any path: node is not installed')
        if not (Path(_playwright()) / 'package.json').exists():
            raise unittest.SkipTest(f'no Playwright at {_playwright()}')
        missing = _bus_missing()
        if missing:
            raise unittest.SkipTest(f'no accessibility bus: {missing} not installed')
        cls.port = _live_port()
        cls._tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        root = Path(cls._tmp.name)
        cls._settings = override_settings(STATIC_ROOT=root / 'static', ORIGINALS_DIR=root / 'originals')
        cls._settings.enable()
        call_command('collectstatic', interactive=False, verbosity=0)  # the manifest storage, as the image is built
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._settings.disable()
        cls._tmp.cleanup()

    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)

    def run_date(self):
        while True:
            job = jobs.claim_next()
            if job is None:
                return
            if job.kind != jobs.DATE:
                models.Job.objects.filter(pk=job.pk).update(state=models.Job.CANCELLED, finished_at=timezone.now())
                continue
            jobs.run_job(job)

    def waiting(self, coder, n):
        self.use(coder)
        answer = b.upload(self.client, b.note('POST-OPERATIVE VISIT (synthetic)', f'Reference S{n} {uuid.uuid4().hex[:8]}.',
                                              'Seen on 09/12/2026.', 'Date of surgery: 09/16/2026', 'Findings: synthetic.'),
                          batch=uuid.uuid4(), workspace=self.ws.pk, name=f'synthetic-stall-{n}.pdf')
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.run_date()
        enc = models.Encounter.objects.get(pk=answer.json()['id'])
        self.assertEqual(enc.state, bulk.NEEDS_DATE)
        return enc

    def document(self, act, n):
        if act == 'again':
            return self.waiting(b.DateCoder(busy(), view=busy()), n)
        if act == 'back':
            enc = self.waiting(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()), n)
            seen = self.client.get(f'/api/encounters/{enc.pk}').json()['date_read']
            left = self.client.post('/api/bulk/dates', data=json.dumps({'items': [{'id': str(enc.pk), 'leave_out': True,
                                    'press': PRESS, 'seen': seen}]}), content_type='application/json').json()['results'][0]
            self.assertEqual(left['outcome'], 'left_out', left)
            return enc
        return self.waiting(unsure_coder(), n)

    def drive(self, probes):
        """The driver under Xvfb with a private accessibility bus: a dbus-daemon of the test's own, stopped by its pid."""
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as folder:
            base = Path(folder)
            (base / 't').mkdir()
            socket = base / 'a11y.sock'
            conf = base / 'a11y.conf'
            conf.write_text(BUS_CONF.format(socket=socket))
            plan = base / 'plan.json'
            plan.write_text(json.dumps({'probes': probes, 'user': self.reviewer.get_username(), 'password': PASSWORD}))
            read_fd, write_fd = os.pipe()
            daemon = subprocess.Popen(['dbus-daemon', f'--config-file={conf}', '--nofork', f'--print-address={write_fd}'],
                                      pass_fds=(write_fd,), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os.close(write_fd)
            try:
                with os.fdopen(read_fd) as pipe:
                    address = pipe.readline().strip()
                self.assertTrue(address.startswith('unix:'), f'the accessibility bus did not start: {address!r}')
                env = {**os.environ, 'AT_SPI_BUS_ADDRESS': address, 'TMPDIR': 't'}
                done = subprocess.run(['xvfb-run', '-a', '-s', '-screen 0 1400x1000x24', 'node', str(DRIVER), self.live_server_url,
                                       str(plan)], cwd=base, env=env, capture_output=True, text=True, timeout=3000, check=False)
            finally:
                daemon.terminate()
                daemon.wait(timeout=10)
        lines = done.stdout.splitlines()
        self.assertIn('DONE', lines, done.stdout[-3000:] + done.stderr[-3000:])
        return [json.loads(line[len('RESULT '):]) for line in lines if line.startswith('RESULT ')]

    def test_d836_presses_queued_behind_a_long_task_send_nothing_unnamed_and_keep_their_own_records(self):
        probes = [{**item, 'doc': str(self.document('code', n).pk)} for n, item in enumerate(STALLED + [c for c, _ in CONTROLS])]
        probes += [{**item, 'doc': str(self.document(item['act'], len(probes) + n).pk)} for n, item in enumerate(RECORDS)]
        found = {item['name']: item for item in self.drive(probes)}
        self.client = self.client_for(self.reviewer)  # (a member's idle limit: signed in again after the driver's run)
        print('STALL', json.dumps({name: [len(item['sent']), (item.get('after') or {}).get('status'), item['errors'][:1]]
                                   for name, item in found.items()}), flush=True)
        self.assertEqual(sorted(found), sorted(item['name'] for item in probes), 'a probe did not run')

        # --- (A) R19-REC-1: nothing sent that Code it did not name when it was pressed ----------------------------------
        for item in STALLED:
            name = item['name']
            with self.subTest(probe=name):
                run = found[name]
                self.assertEqual(run['errors'], [], run['errors'])
                self.assertEqual(run['before']['code'], 'Code it', f'control: Code it named a date before the presses: {run["before"]}')
                if item['press'] == 'ax':
                    presses = json.loads(run['ax'][len('DONE '):])['presses']
                    self.assertEqual([p['name_before'] for p in presses], ['Code it', 'Code it'], f'control: what the screen reader heard: {presses}')
                self.assertEqual(run['sent'], [], f'R19-REC-1: a date sent that Code it did not name when it was pressed: {run["sent"]}')
                named, said = (('Code it for Nov 14, 2026', 'Code it now names Nov 14, 2026. Check the date, then press Code it again.')
                               if item.get('fill') else (NAMED, STALE))
                self.assertEqual((run['after']['code'], run['after']['status']), (named, said), f'D817 (E) not met: {run["after"]}')
                enc = models.Encounter.objects.get(pk=run['doc'])
                self.assertEqual((enc.state, enc.user_values.get('service_date')), (bulk.NEEDS_DATE, None), f'{name}: the document moved')
                self.assertFalse(models.CodingRound.objects.filter(encounter=enc).exists(), f'{name}: a round was started')
                self.assertTrue(run['log']['stall'] and run['log']['stall'].get('end'), f'control: the long task did not run: {run["log"]}')

        # --- the designed controls ---------------------------------------------------------------------------------------
        for item, sends in CONTROLS:
            name = item['name']
            with self.subTest(probe=name):
                run = found[name]
                self.assertEqual(run['errors'], [], run['errors'])
                self.assertEqual(len(run['sent']), sends, f'{name}: {run["sent"]} {run["after"]}')
                enc = models.Encounter.objects.get(pk=run['doc'])
                if sends:
                    self.assertEqual(run['answers'][0]['body']['results'][0]['outcome'], 'started', run['answers'])
                    self.assertEqual((enc.user_values.get('service_date'), run['sent'][0]['items'][0]['press']['text']), ('2026-12-09', NAMED))
                else:
                    self.assertEqual(enc.state, bulk.NEEDS_DATE, f'{name}: the document moved')
        self.assertEqual(found['control: one press in a 2.5 s long task']['after']['status'], STALE, 'control: D817 (E) alone')

        # --- (B) R19-REC-2: two taps queued keep their own records ------------------------------------------------------
        for item in RECORDS:
            name, act = item['name'], item['act']
            with self.subTest(probe=name):
                run = found[name]
                self.assertEqual(run['errors'], [], run['errors'])
                self.assertEqual(len(run['sent']), 1, f'{name}: {run["sent"]} {run["after"]} {run["log"]}')
                sent = run['sent'][0]['items'][0]
                self.assertEqual((sent['press']['event'], sent['press']['pointer']), ('pointerup', 'touch'),
                                 f'R19-REC-2: a finger\'s press recorded as another\'s: {sent["press"]}')
                self.assertEqual(run['answers'][0]['body']['results'][0]['outcome'], OUTCOME[act], run['answers'])
                rows = list(models.AuditEvent.objects.filter(encounter_id=run['doc'], event=ROWS[act]).order_by('created_at', 'pk')
                            .values_list('data', flat=True))
                self.assertEqual((rows[-1].get('input'), rows[-1].get('pointer')), ('pointerup', 'touch'), f'{name}: its row: {rows[-1]}')
                events = [(e['type'], e['id']) for e in run['log']['events'] if e['type'] in ('pointerdown', 'pointerup', 'click')]
                self.assertEqual([t for t, _ in events][:4], ['pointerdown', 'pointerup', 'pointerdown', 'pointerup'],
                                 f'control: the taps were not queued behind the long task: {events}')
