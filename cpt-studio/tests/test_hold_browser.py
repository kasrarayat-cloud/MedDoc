"""The lead's D840 (repair 20; REFUTE-20's R20-CARD-1, R20-REC-1, R20-REC-3 and R20-CARD-2) in real headed Chromium under
Xvfb - real X11 key input through XTEST with the X server's own auto-repeat (tests/frontend/x_hold.py), Chromium's ATK
bridge on a REAL accessibility bus (a private dbus-daemon as the AT-SPI bus; the system's dbus-python presses through
org.a11y.atspi.Action.DoAction: tests/frontend/ax_act.py) - driven by tests/frontend/hold_browser.cjs on the real page
served by the LIVE server, each document made here by the real date stage with DateCoder fakes, each act taken by this
server and judged on what the database then holds:
  (A) a held Space is one press: held 1.3 s by real X11 input (a keydown, the X server's repeats, a keyup, a click) and
      by CDP keyDowns with autoRepeat, on Code it, Don't code it, Read again and Bring it back - each act taken, recorded
      'keyup' on its row, never 'click' with no pointer (an assistive technology's or a script's by the record's own
      definition); the controls: a quick Space recorded 'keyup', Enter held recorded 'keydown'; nothing left over - a
      held Space refused in place (every request answered by the driver, the card kept), then a quick Space and an Enter
      on the same button, each recorded as itself;
  (B) a screen reader's activation after a stale touch press - two fingers that made no click on Code it, or a finger
      resting on it - is recorded 'click' with no pointer on its row; the controls: the activation alone; a mouse and a
      tap after two fingers, a tap and a pen after Tab moved the focus with no press, each keeping its own record;
  (C) R20-CARD-2: a left-out page drawn before a live copy of its file stood, Bring it back double-tapped - its second
      tap 450 ms on (detail 1) and 250 ms on (detail 2), at a phone's size and a desktop's: the first refused 'changed',
      the page draws the copy's link where Bring it back stood and the room keeps it 16 px (a finger's reach) from that
      box - the second tap opens no other document.
Skipped where node or Playwright is not installed (the reason beginning 'no Playwright at'), where the bus's tools are
not (xvfb-run, dbus-daemon, the system's dbus-python: 'no accessibility bus'), or where X11's XTEST library is not ('no
XTEST'). Firefox and Safari do not run on this host (REPAIR-16b.md L12). Synthetic data only; nothing beyond 127.0.0.1;
no AI or speech call (DateCoder fakes; a coding round a send starts is only queued)."""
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
DRIVER = ROOT / 'tests' / 'frontend' / 'hold_browser.cjs'
ROWS = {'code': bulk.READ_EVENT, 'skip': bulk.LEFT_OUT_EVENT, 'again': bulk.AGAIN_EVENT, 'back': bulk.BROUGHT_BACK_EVENT}
OUTCOME = {'code': 'started', 'skip': 'left_out', 'again': 'reading', 'back': 'brought_back'}
WARM = {'do': 'warm'}
# (A): a held Space, by real X11 input and by CDP; the controls; nothing left over
HELD = [{'name': f'X11 Space held 1.3 s: {act}', 'act': act, 'steps': [WARM, {'do': 'xhold', 'key': 'space', 'ms': 1300}]}
        for act in ('code', 'skip', 'again', 'back')]
HELD += [{'name': f'CDP Space held, 6 auto-repeats: {act}', 'act': act, 'steps': [WARM, {'do': 'cdphold', 'repeats': 6}]}
         for act in ('code', 'skip')]
KEY_CONTROLS = [
    ({'name': 'control: X11 Space tapped 100 ms: code', 'act': 'code', 'steps': [WARM, {'do': 'xhold', 'key': 'space', 'ms': 100}]}, 'keyup'),
    ({'name': 'control: X11 Enter held 1.2 s: skip', 'act': 'skip', 'steps': [WARM, {'do': 'xhold', 'key': 'Return', 'ms': 1200}]}, 'keydown'),
]
LEFT_OVER = [{'name': f'a held Space refused in place, then Space and Enter: {act}', 'act': act, 'refuse': True,
              'steps': [WARM, {'do': 'xhold', 'key': 'space', 'ms': 1300, 'after': 900}, {'do': 'focus', 'after': 300},
                        {'do': 'xhold', 'key': 'space', 'ms': 100, 'after': 900}, {'do': 'focus', 'after': 300},
                        {'do': 'xhold', 'key': 'Return', 'ms': 100}]} for act in ('code', 'skip')]
# (B): a screen reader's activation after a stale touch press, and the controls
AX = {'do': 'ax'}
STALE_TOUCH = [
    {'name': 'a screen reader after two fingers on Code it', 'act': 'code', 'touch': True,
     'steps': [{'do': 'twofinger', 'after': 800}, AX]},
    {'name': 'a screen reader with a finger resting on Code it', 'act': 'code', 'touch': True,
     'steps': [{'do': 'touchdown', 'after': 300}, AX, {'do': 'wait', 'ms': 2500}, {'do': 'touchup'}]},
]
POINTER_CONTROLS = [
    ({'name': 'control: a screen reader alone', 'act': 'code', 'touch': True, 'steps': [AX]}, ('click', '')),
    ({'name': 'control: a mouse after two fingers', 'act': 'code', 'touch': True,
      'steps': [{'do': 'twofinger', 'after': 800}, {'do': 'mouse'}]}, ('pointerup', 'mouse')),
    ({'name': 'control: a tap after two fingers', 'act': 'code', 'touch': True,
      'steps': [{'do': 'twofinger', 'after': 800}, {'do': 'tap'}]}, ('pointerup', 'touch')),
    ({'name': 'control: Tab, then a tap', 'act': 'skip', 'touch': True,
      'steps': [{'do': 'tab', 'from': '#needCode', 'after': 300}, {'do': 'tap'}]}, ('pointerup', 'touch')),
    ({'name': 'control: Tab, then a pen', 'act': 'skip', 'touch': True,
      'steps': [{'do': 'tab', 'from': '#needCode', 'after': 300}, {'do': 'pen'}]}, ('pointerup', 'pen')),
]
# (C): Bring it back double-tapped on a page drawn before the live copy stood
COPY = [{'name': f'{label} double tap {gap} ms on a page drawn before the copy stood', 'act': 'back', 'touch': True,
         'mobile': mobile, 'size': size, 'steps': [{'do': 'doubletap', 'gap': gap}]}
        for label, size, mobile, gaps in (('phone 390x844', {'width': 390, 'height': 844}, True, (450, 250)),
                                          ('desktop 1280x800', {'width': 1280, 'height': 800}, False, (450,)))
        for gap in gaps]


def _xtest_missing() -> str:
    probe = ('import ctypes; ctypes.CDLL("libX11.so.6"); ctypes.CDLL("libXtst.so.6")')
    try:
        found = subprocess.run(['/usr/bin/python3', '-I', '-c', probe], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        found = False
    return '' if found else 'libX11 or libXtst'


@b.several_batches  # every document in a batch of its own, side by side
class HoldBrowserTests(r.CustomerCase, LiveServerTestCase):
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
        missing = _xtest_missing()
        if missing:
            raise unittest.SkipTest(f'no XTEST: {missing} not installed')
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

    def waiting(self, coder, n, data=None):
        self.use(coder)
        data = data or b.note('POST-OPERATIVE VISIT (synthetic)', f'Reference H{n} {uuid.uuid4().hex[:8]}.', 'Seen on 09/12/2026.',
                              'Date of surgery: 09/16/2026', 'Findings: synthetic.')
        answer = b.upload(self.client, data, batch=uuid.uuid4(), workspace=self.ws.pk, name=f'synthetic-hold-{n}.pdf')
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.run_date()
        enc = models.Encounter.objects.get(pk=answer.json()['id'])
        self.assertEqual(enc.state, bulk.NEEDS_DATE)
        return enc

    def left_out(self, enc):
        seen = self.client.get(f'/api/encounters/{enc.pk}').json()['date_read']
        left = self.client.post('/api/bulk/dates', data=json.dumps({'items': [{'id': str(enc.pk), 'leave_out': True,
                                'press': PRESS, 'seen': seen}]}), content_type='application/json').json()['results'][0]
        self.assertEqual(left['outcome'], 'left_out', left)
        return enc

    def document(self, act, n):
        if act == 'again':
            return self.waiting(b.DateCoder(busy(), view=busy()), n)
        if act == 'back':
            return self.left_out(self.waiting(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()), n))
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
        self.xinfo = next((json.loads(line[len('XINFO '):]) for line in lines if line.startswith('XINFO ')), {})
        return [json.loads(line[len('RESULT '):]) for line in lines if line.startswith('RESULT ')]

    def row(self, enc, act):
        rows = list(models.AuditEvent.objects.filter(encounter_id=enc, event=ROWS[act]).order_by('created_at', 'pk')
                    .values_list('data', flat=True))
        return rows[-1] if rows else {}

    def record(self, sent):
        press = sent['items'][0]['press']
        return press['event'], press['pointer']

    def test_d840_a_held_space_and_a_screen_reader_after_a_stale_touch_press_keep_true_records_and_a_stray_tap_opens_nothing(self):
        probes = []
        for n, item in enumerate(HELD + [c for c, _ in KEY_CONTROLS] + LEFT_OVER + STALE_TOUCH + [c for c, _ in POINTER_CONTROLS]):
            probes.append({**item, 'today': item['act'] == 'code', 'doc': str(self.document(item['act'], n).pk)})
        # (C): one left-out file, its page as served before the copy stood, then its bytes uploaded again
        data = b.note('OFFICE NOTE COPY (synthetic)', f'Reference HC {uuid.uuid4().hex[:8]}.', 'Seen.')
        x = self.left_out(self.waiting(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()), len(probes), data=data))
        stale = self.client.get(f'/api/encounters/{x.pk}').json()
        self.assertIsNone(stale['date_read']['copy'], 'control: no copy when the page was drawn')
        y = self.waiting(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()), len(probes) + 1, data=data)
        self.assertEqual(self.client.get(f'/api/encounters/{x.pk}').json()['date_read']['copy'], str(y.pk), 'control: the copy stands now')
        probes += [{**item, 'doc': str(x.pk), 'stale': stale} for item in COPY]
        found = {item['name']: item for item in self.drive(probes)}
        self.client = self.client_for(self.reviewer)  # (a member's idle limit: signed in again after the driver's run)
        print('HOLD', json.dumps({'xinfo': self.xinfo, **{name: [[self.record(s) for s in item['sent']], (item.get('after') or {}).get('hash'),
                                                                item['errors'][:1]] for name, item in found.items()}}), flush=True)
        print('COPY', json.dumps({item['name']: {'back before': found[item['name']].get('backBefore'),
                                                 'link after': (found[item['name']].get('after') or {}).get('copy'),
                                                 'clicks': [(e['target'], e['detail']) for e in found[item['name']].get('events', [])
                                                            if e['type'] == 'click']} for item in COPY if item['name'] in found}), flush=True)
        self.assertEqual(sorted(found), sorted(item['name'] for item in probes), 'a probe did not run')
        self.assertEqual(self.xinfo.get('global_auto_repeat'), 1, f'control: the X server repeats a held key: {self.xinfo}')

        # --- (A) a held Space: one press, recorded 'keyup' on its row ---------------------------------------------------
        for item in HELD:
            name, act = item['name'], item['act']
            with self.subTest(probe=name):
                run = found[name]
                self.assertEqual(run['errors'], [], run['errors'])
                repeats = [e for e in run['events'] if e['type'] == 'keydown' and e['key'] == ' ' and e['repeat']]
                self.assertGreaterEqual(len(repeats), 3, f'control: the key was not held past its auto-repeat delay: {run["events"][:30]}')
                self.assertEqual(len(run['sent']), 1, f'{name}: {run["sent"]} {run["after"]}')
                self.assertEqual(self.record(run['sent'][0]), ('keyup', ''),
                                 f'R20-REC-1: a held Space recorded as an assistive technology\'s or a script\'s press: {run["sent"][0]}')
                self.assertEqual(run['answers'][0]['body']['results'][0]['outcome'], OUTCOME[act], run['answers'])
                row = self.row(run['doc'], act)
                self.assertEqual((row.get('input'), row.get('pointer')), ('keyup', ''), f'{name}: its row: {row}')
        for item, event in KEY_CONTROLS:
            name = item['name']
            with self.subTest(probe=name):
                run = found[name]
                self.assertEqual(run['errors'], [], run['errors'])
                self.assertEqual([self.record(s) for s in run['sent']], [(event, '')], f'{name}: {run["sent"]}')
                self.assertEqual(self.row(run['doc'], item['act']).get('input'), event)
        for item in LEFT_OVER:
            name = item['name']
            with self.subTest(probe=name):
                run = found[name]
                self.assertEqual(run['errors'], [], run['errors'])
                self.assertEqual([self.record(s) for s in run['sent']], [('keyup', ''), ('keyup', ''), ('keydown', '')],
                                 f'R20-CARD-1: a press left over from the held Space took a later key\'s click: {run["sent"]}')

        # --- (B) a screen reader's activation after a stale touch press: recorded as one ---------------------------------
        for item in STALE_TOUCH:
            name = item['name']
            with self.subTest(probe=name):
                run = found[name]
                self.assertEqual(run['errors'], [], run['errors'])
                self.assertTrue(run['ax'] and run['ax'][0].get('ok'), f'control: the activation was not made: {run["ax"]}')
                self.assertTrue(run['sent'], f'{name}: nothing sent: {run["after"]}')
                self.assertEqual(self.record(run['sent'][0]), ('click', ''),
                                 f'R20-REC-3: a screen reader\'s activation recorded as a real pointer\'s: {run["sent"][0]}')
                self.assertEqual(run['answers'][0]['body']['results'][0]['outcome'], 'started', run['answers'])
                rows = list(models.AuditEvent.objects.filter(encounter_id=run['doc'], event=bulk.READ_EVENT).values_list('data', flat=True))
                self.assertEqual([(row.get('input'), row.get('pointer')) for row in rows], [('click', '')], f'{name}: its row')
                downs = [e for e in run['events'] if e['type'] == 'pointerdown']
                self.assertEqual([e['kind'] for e in downs][:2], ['touch', 'touch'] if 'two' in name else ['touch', 'mouse'],
                                 f'control: the stale touch press was not on the page first: {downs}')
        for item, record in POINTER_CONTROLS:
            name = item['name']
            with self.subTest(probe=name):
                run = found[name]
                self.assertEqual(run['errors'], [], run['errors'])
                self.assertEqual(len(run['sent']), 1, f'{name}: {run["sent"]} {run["after"]}')
                self.assertEqual(self.record(run['sent'][0]), record, f'{name}: recorded as another press: {run["sent"][0]}')
                self.assertEqual(run['answers'][0]['body']['results'][0]['outcome'], OUTCOME[item['act']], run['answers'])

        # --- (C) R20-CARD-2: the second tap of a double tap opens no other document ------------------------------------
        for item in COPY:
            name = item['name']
            with self.subTest(probe=name):
                run = found[name]
                self.assertEqual(run['errors'], [], run['errors'])
                self.assertEqual(len(run['sent']), 1, f'{name}: {run["sent"]}')
                self.assertEqual((run['answers'][0]['body']['results'][0]['outcome'], run['answers'][0]['body']['results'][0].get('reason')),
                                 ('refused', 'changed'), run['answers'])
                after, back = run['after'], run['backBefore']
                self.assertEqual(after['hash'], f'#doc/{x.pk}', f'R20-CARD-2: the stray second tap opened another document: {after}')
                self.assertEqual(after['copyHref'], f'#doc/{y.pk}', f'control: the copy\'s link was not drawn: {after}')
                clicks = [(e['target'], e['detail']) for e in run['events'] if e['type'] == 'click']
                self.assertNotIn('needCopy', [target for target, _ in clicks], f'{name}: the link took a click: {clicks}')
                copy = after['copy']
                apart = max(copy[1] - back[3], back[1] - copy[3], copy[0] - back[2], back[0] - copy[2])
                self.assertGreaterEqual(apart, 16, f'the link drawn within a finger\'s reach of where Bring it back stood: {copy} {back}')
                self.assertEqual(models.Encounter.objects.get(pk=x.pk).state, bulk.LEFT_OUT)
