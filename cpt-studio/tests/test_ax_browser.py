"""The lead's D827 (A) and (B) (repair 18; REFUTE-18's R18-REC-1 and R18-REC-2) on a REAL accessibility bus: a private
dbus-daemon as the AT-SPI bus, headed Chromium under Xvfb with its ATK bridge (--force-renderer-accessibility), the
system's dbus-python calling org.a11y.atspi.Action.DoAction (tests/frontend/ax_act.py) - a screen reader's activation as
Orca's is (NVDA's, JAWS's, VoiceOver's and TalkBack's reach the same Blink default action: not run here): the focus moved to the
control first, then its pointer and mouse events (the mousedown's detail 0), then the click. Driven by
tests/frontend/ax_browser.cjs on the real page served by the LIVE server (its templates, the static files collected with
the manifest storage and served by WhiteNoise, sessions, CSRF, the client contract), each document made here by the real
date stage with DateCoder fakes and each act taken by this server - judged here on what the database then holds:
  (A) B3 by every path - the person's tomorrow typed, local midnight passing with the box focused (Etc/GMT+8 and
      Etc/GMT-13): a screen reader's activation of Code it - and one on a Code it it focused first, a mouse, a touch, a
      pen and Tab then Enter - sends nothing at its first press (Code it named no date when it was activated: D817 (E) -
      Code it names the date, its words said, the focus in the box); the next press of the same kind sends that date,
      taken by this server; before midnight the date is refused on the page as a future one;
  (B) every screen-reader activation recorded as one - the date's press record and its encounter.service_date_read row
      (Code it), the encounter.left_out row (Don't code it), the bulk.date_read_again row (Read again) and the
      encounter.brought_back row (Bring it back) say input 'click' and no pointer; a mouse, a touch and a pen keep theirs.
Skipped where node or Playwright is not installed (the reason beginning 'no Playwright at'), or where the bus's tools are
not (xvfb-run, dbus-daemon, the system's dbus-python: 'no accessibility bus'). Firefox and Safari do not run on this host
(REPAIR-16b.md L12); only Linux's AT-SPI does (REPAIR-18.md L20). Synthetic data only; nothing beyond 127.0.0.1; no AI
or speech call (the date stage runs on DateCoder fakes; a coding round a send starts is only queued)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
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
from tests.test_bulk_flow import NOT_FOUND
from tests.test_bulk_refute3 import busy
from tests.test_room_browser import unsure_coder
from tests.test_session_news import _TheSiteItself, _live_port, _playwright

ROOT = Path(settings.BASE_DIR)
DRIVER = ROOT / 'tests' / 'frontend' / 'ax_browser.cjs'
PASSWORD = 'synthetic-pass-123!'  # tests.support.coding.user's
PRESS = {'drawn': 1, 'entered': None, 'since_redraw_ms': None, 'since_fill_ms': None, 'event': 'pointerup',
         'pointer': 'mouse', 'repeat': False, 'text': "Don't code it"}
STALE = 'Code it now names Dec 9, 2026. Check the date, then press Code it again.'
NAMED = 'Code it for Dec 9, 2026'
ROWS = {'code': bulk.READ_EVENT, 'skip': bulk.LEFT_OUT_EVENT, 'again': bulk.AGAIN_EVENT, 'back': bulk.BROUGHT_BACK_EVENT}
RECORD = {'ax': ('click', ''), 'axfocused': ('click', ''), 'mouse': ('pointerup', 'mouse'), 'touch': ('pointerup', 'touch'),
          'pen': ('pointerup', 'pen'), 'keys': ('keydown', '')}
MIDNIGHT = [(press, zone) for zone in ('gmt+8', 'gmt-13') for press in ('ax', 'axfocused', 'mouse', 'touch', 'pen', 'keys')]
ACTS = [(act, press) for act in ('skip', 'again', 'back') for press in ('ax', 'mouse')] + [('code', 'ax'), ('code', 'touch')]
BUS_CONF = """<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig><type>accessibility</type><listen>unix:path={socket}</listen><auth>EXTERNAL</auth>
<policy context="default"><allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/></policy>
</busconfig>
"""


def _bus_missing() -> str:
    missing = [tool for tool in ('xvfb-run', 'dbus-daemon') if shutil.which(tool) is None]
    try:
        dbus = subprocess.run(['/usr/bin/python3', '-I', '-c', 'import dbus'], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        dbus = False
    return ', '.join(missing + ([] if dbus else ["the system Python's dbus"]))


@b.several_batches  # every document in a batch of its own, side by side
class AxBrowserTests(r.CustomerCase, LiveServerTestCase):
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
        answer = b.upload(self.client, b.note('POST-OPERATIVE VISIT (synthetic)', f'Reference X{n} {uuid.uuid4().hex[:8]}.',
                                              'Seen on 09/12/2026.', 'Date of surgery: 09/16/2026', 'Findings: synthetic.'),
                          batch=uuid.uuid4(), workspace=self.ws.pk, name=f'synthetic-ax-{n}.pdf')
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
            # Chrome's singleton socket and the bus's socket: their paths kept short (a unix socket path is at most 107
            # bytes) - the driver runs from this folder with a relative temp folder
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

    def rows(self, enc, event):
        return list(models.AuditEvent.objects.filter(encounter_id=enc, event=event).order_by('created_at', 'pk')
                    .values_list('data', flat=True))

    def test_d827_a_and_b_a_screen_reader_s_activation_at_midnight_and_its_record_on_a_real_accessibility_bus(self):
        probes = []
        for n, (press, zone) in enumerate(MIDNIGHT):
            probes.append({'name': f'{press}@{zone}', 'act': 'code', 'press': press, 'zone': zone, 'doc': str(self.document('code', n).pk)})
        for n, (act, press) in enumerate(ACTS, start=len(probes)):
            probes.append({'name': f'{act}:{press}', 'act': act, 'press': press, 'zone': None, 'doc': str(self.document(act, n).pk)})
        probes.append({'name': 'axbefore', 'act': 'code', 'press': 'ax', 'zone': 'gmt+8', 'before': True,
                       'doc': str(self.document('code', len(probes)).pk)})
        found = {item['name']: item for item in self.drive(probes)}
        print('AX', json.dumps({name: [(p['before'] or {}).get('code'), (p['ax'] or {}).get('name_before'), p['sends']]
                                for name, item in found.items() for p in item['presses'][:1]}), flush=True)
        self.assertEqual(sorted(found), sorted(item['name'] for item in probes), 'a probe did not run')

        # --- the control: before midnight the same activation is refused on the page, a future date ------------------
        before = found['axbefore']
        self.assertEqual((before['errors'], before['presses'][0]['sends']), ([], 0), before)
        self.assertEqual(before['presses'][0]['after']['status'], 'A date of service cannot be later than today.', before['presses'][0])

        # --- (A) B3 by every path: nothing sent at the first press after midnight; the next press sends, as pressed --
        for press, zone in MIDNIGHT:
            name = f'{press}@{zone}'
            with self.subTest(probe=name):
                item = found[name]
                self.assertEqual(item['errors'], [], item['errors'])
                first, second = item['presses']
                self.assertEqual(first['before']['code'], 'Code it', f'control: Code it named a date before the press: {first}')
                if press in ('ax', 'axfocused'):
                    self.assertEqual((first['ax'] or {}).get('name_before'), 'Code it', f'the accessible name at the request: {first["ax"]}')
                    self.assertTrue((first['ax'] or {}).get('ok'), first['ax'])
                self.assertEqual(first['sends'], 0, f'R18-REC-1: a date sent that Code it did not name when it was activated: {item}')
                self.assertEqual((first['after']['code'], first['after']['status'], first['after']['active']), (NAMED, STALE, 'needDate'),
                                 f'D817 (E) not met: {first["after"]}')
                self.assertEqual(second['sends'], 1, f'the next press did not send: {second}')
                [sent] = item['sent']
                self.assertEqual((sent['items'][0]['service_date'], sent['items'][0]['press']['text']), ('2026-12-09', NAMED))
                self.assertEqual(item['answers'][0]['body']['results'][0]['outcome'], 'started', item['answers'])
                enc = models.Encounter.objects.get(pk=item['doc'])
                self.assertEqual(enc.user_values['service_date'], '2026-12-09')
                stored = enc.user_values[bulk.DATE_READ_KEY]['press']
                self.assertEqual((stored['event'], stored['pointer']), RECORD[press], f'{name}: recorded as another press: {stored}')
                [row] = self.rows(enc.pk, bulk.READ_EVENT)
                self.assertEqual((row.get('input'), row.get('pointer')), RECORD[press], f'{name}: its row: {row}')

        # --- (B) every screen-reader activation recorded as one; a mouse's and a touch's keep theirs ------------------
        for act, press in ACTS:
            name = f'{act}:{press}'
            with self.subTest(probe=name):
                item = found[name]
                self.assertEqual(item['errors'], [], item['errors'])
                self.assertEqual(item['presses'][0]['sends'], 1, f'{name}: not sent: {item}')
                outcome = item['answers'][0]['body']['results'][0]['outcome']
                self.assertEqual(outcome, {'code': 'started', 'skip': 'left_out', 'again': 'reading', 'back': 'brought_back'}[act], item['answers'])
                rows = self.rows(item['doc'], ROWS[act])
                row = rows[-1]
                self.assertEqual((row.get('input'), row.get('pointer')), RECORD[press], f'R18-REC-2: {name} recorded as another press: {row}')
                self.assertEqual(item['sent'][0]['items'][0]['press']['event'], RECORD[press][0])
