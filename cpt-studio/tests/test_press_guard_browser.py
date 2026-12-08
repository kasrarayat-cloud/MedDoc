"""The lead's D794 (REFUTE-14's R14-CARD-1, R14-CARD-2, R14-CARD-3, one class: a press landing on a control that was not
there when its gesture began), in real Chromium: ONE test of every path that draws a control under a pointer on the
document page - a route from the list, the card's own read, a poll, a hold released, online again, another tab, an
export ending, a failure - each met by a double click (desktop), two quick taps (phone) and a held key (both), at 16 and
18 px minimum font sizes too. tests/frontend/press_guard_browser.cjs drives the real page (the dev preview server's
shell, app.js, billing.js, bulk.js, bulk.css) with the document answered as this server serves it (its JSON read here,
through the API, the states made by the real date stage with DateCoder fakes); the page's own guard (app.js: SETTLE_MS)
is what is tested, never stubbed.
  For each path, gesture, size and font: the press that lands on the control the path drew is no choice - nothing is sent
for it, and what was drawn under the pointer is said, so a run whose draw put no control there fails rather than passes
(R14-CARD-1: the second click of a double click on a list row coded the referee's unsure pick as the person's date;
R14-CARD-2: the second press of Code it stopped the coding it started; R14-CARD-3: a press aimed at Stop coded the file).
And for each path, size and font, a control: the same control pressed once, deliberately, after the person could see it,
does what it says. It is skipped where node or Playwright is not installed, the reason beginning 'no Playwright at'.
Synthetic data only; nothing beyond 127.0.0.1."""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

from django.conf import settings
from django.test import TestCase
from django.utils import timezone

from studio import bulk, jobs, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import rounds as r

ROOT = Path(settings.BASE_DIR)
DRIVER = ROOT / 'tests' / 'frontend' / 'press_guard_browser.cjs'
PATHS = ['route', 'own read', 'poll', 'hold released', 'online again', 'another tab', 'export ending', 'failure']
# (device, its gestures): a desktop pressed by mouse and keys, a phone by touch and keys
GESTURES = {'desktop': ['double', 'held'], 'phone': ['taps', 'held']}
FONTS = [0, 16, 18]  # Chrome's minimum font size (0: none); the full Chromium build reads the preference
# what the path's own first press sends (the person's real act), never anything for the press the guard drops
FIRST_ACTS = {'own read': ['code'], 'hold released': ['skip'], 'export ending': ['report']}
# the act of the control each path draws, pressed once deliberately in the control run
CONTROL_ACTS = {'route': 'code', 'own read': 'stop', 'poll': 'code', 'hold released': 'skip', 'online again': 'code',
                'another tab': 'resume', 'export ending': 'report', 'failure': 'read'}
NOTE = b.note('POST-OPERATIVE VISIT (synthetic)', 'Seen on 09/12/2026.', 'Date of surgery: 09/16/2026', 'Findings: synthetic.')


def unsure_coder():
    """Read A 09/12, read B 09/16 (they disagree); the referee unsure, its pick 09/12 - the card of R14-CARD-1."""
    return b.DateCoder(b.answered({'date': '2026-09-12', 'quote': 'Seen on 09/12/2026.', 'page': 1}),
                       view=b.seen('2026-09-16', 'Date of surgery: 09/16/2026'),
                       referee=b.ruled('2026-09-12', 'Seen on 09/12/2026.', sure=False, reason='Two dates are printed.'))


def _playwright() -> str:
    return os.environ.get('CPT_VERIFY_PLAYWRIGHT') or '/opt/meddoc-pro/node_modules/playwright'  # as ops/walk.cjs reads it


def _port() -> int:
    if os.environ.get('CPT_STUDIO_PREVIEW_PORT'):
        return int(os.environ['CPT_STUDIO_PREVIEW_PORT'])
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


class PressGuardBrowserTests(r.CustomerCase, TestCase):
    """D794 at one place (app.js), met on every path that draws the document page."""

    def setUp(self):
        super().setUp()
        if shutil.which('node') is None:
            self.skipTest('no Playwright at any path: node is not installed')
        if not (Path(_playwright()) / 'package.json').exists():
            self.skipTest(f'no Playwright at {_playwright()}')
        self.client = self.client_for(self.reviewer)

    def get(self, enc):
        answer = self.client.get(f'/api/encounters/{enc.pk}')
        self.assertEqual(answer.status_code, 200)
        return answer.json()

    def post(self, *items):
        answer = self.client.post('/api/bulk/dates', data=json.dumps({'items': list(items)}), content_type='application/json')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()

    def run_date(self):
        job = jobs.claim_next()
        self.assertEqual(job.kind, jobs.DATE)
        return jobs.run_job(job).result

    def documents(self) -> dict:
        """One batch file through the states a document page meets, each as GET /api/encounters/<id> serves it: held for
        a paused reading; read again (its Stop); its readings ended unsure (the card: the referee's 09/12 filled in, read
        B's 09/16 a chip); coded from Code it (its Stop); stopped (its Resume) - and the real answers to the card's acts."""
        answer = b.upload(self.client, NOTE, batch=uuid.uuid4(), workspace=self.ws.pk, name='synthetic-guard.pdf')
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        enc = models.Encounter.objects.get(pk=answer.json()['id'])
        models.Job.objects.filter(encounter=enc).update(state=models.Job.CANCELLED)
        values = dict(enc.user_values)
        values[bulk.DATE_READ_KEY] = {'source': None, 'reason': 'hold', 'at': timezone.now().isoformat(timespec='seconds'),
                                      'suggested': None, 'found': []}
        models.Encounter.objects.filter(pk=enc.pk).update(state=bulk.NEEDS_DATE, user_values=values)  # as a hold leaves it
        held = self.get(enc)
        self.assertEqual((held['state'], held['date_read']['reason'], held['progress']['busy']), (bulk.NEEDS_DATE, 'hold', True))
        not_waiting = {'results': [{'id': str(enc.pk), **bulk.NOT_WAITING_ANSWER}]}
        changed = {'results': [{'id': str(enc.pk), **bulk.CHANGED_ANSWER}]}  # a press from a card drawn before the readings ended
        self.assertEqual(bulk.read_held_again(), 1)  # no hold stands: read again by itself
        reading = self.get(enc)
        self.assertEqual((reading['state'], reading['progress']['can_stop']), (bulk.READING, True))
        self.use(unsure_coder())
        self.run_date()
        waiting = self.get(enc)
        self.assertEqual((waiting['state'], waiting['date_read']['reason'], waiting['date_read']['suggested']['date']),
                         (bulk.NEEDS_DATE, 'unsure', '2026-09-12'))
        started = self.post({'id': str(enc.pk), 'service_date': '2026-09-12', 'seen': json.loads(json.dumps(waiting['date_read']))})
        self.assertEqual(started['results'][0]['outcome'], 'started')
        coding = self.get(enc)
        self.assertEqual((coding['state'], coding['progress']['busy'], coding['progress']['can_stop']), ('processing', True, True))
        stop = self.client.post(f'/api/encounters/{enc.pk}/stop', data='{}', content_type='application/json')
        self.assertEqual(stop.status_code, 200, stop.content[:300])
        stopped = self.get(enc)
        self.assertTrue(stopped['progress']['can_resume'], stopped['progress'])
        listed = self.client.get('/api/encounters?list=documents').json()
        return {'held': held, 'reading': reading, 'waiting': waiting, 'started': started, 'coding': coding,
                'stop': stop.json(), 'stopped': stopped, 'not_waiting': not_waiting, 'changed': changed, 'list': listed}

    def test_no_press_the_page_drew_under_its_gesture_is_a_choice_on_any_path(self):
        docs = self.documents()
        port = _port()
        server = subprocess.Popen(['node', str(ROOT / 'ops' / 'dev_preview_server.cjs'), f'--port={port}'], cwd=ROOT,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as data:
            json.dump(docs, data)
        try:
            for _ in range(100):  # the preview answers once it listens
                try:
                    with socket.create_connection(('127.0.0.1', port), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.1)
            done = subprocess.run(['node', str(DRIVER), f'http://127.0.0.1:{port}', data.name], cwd=ROOT,
                                  capture_output=True, text=True, timeout=2400, check=False)
        finally:
            server.terminate()
            server.wait(timeout=10)
            os.unlink(data.name)
        lines = done.stdout.splitlines()
        self.assertIn('DONE', lines, done.stdout[-3000:] + done.stderr[-3000:])
        results = [json.loads(line.split(' ', 1)[1]) for line in lines if line.startswith('RESULT ')]
        runs = {(item['path'], item['device'], item['gesture'], item['font']): item for item in results}
        wanted = [(path, device, gesture, font) for font in FONTS for device, gestures in GESTURES.items()
                  for path in PATHS for gesture in [*gestures, 'control']] + [('poll', 'desktop', 'aimed', font) for font in FONTS]
        self.assertEqual(sorted(runs), sorted(wanted), 'a run of the driver\'s is missing')
        for (path, device, gesture, font), item in sorted(runs.items()):
            with self.subTest(path=path, device=device, gesture=gesture, font=font, viewport=item.get('viewport')):
                self.assertEqual(item['errors'], [])
                if gesture == 'control':
                    # pressed once, deliberately, once the person could see it: it does what it says
                    self.assertIn(CONTROL_ACTS[path], item['acts'], f'the control drawn did nothing when pressed: {item}')
                    continue
                # the path drew its control where the gesture's second press lands: never vacuous - a held key's repeats
                # come after the draw, wherever the page leaves the focus (an export's option given it back, R14's own)
                if gesture == 'held':
                    self.assertGreater(item['repeats'], 0, f'no repeat of the held key came after the draw: {item}')
                else:
                    self.assertTrue(item['landed'], f'the path drew nothing under the press: {item}')
                # a tap or an aimed press judged only within the draw's 500 ms - a press of the gesture (a slow harness's
                # later press is made again by the driver, measured on the page's own clock)
                if gesture in ('taps', 'aimed') and path != 'export ending':
                    self.assertIsNotNone(item.get('gap'), f'the press was not measured against its draw: {item}')
                    self.assertLess(item['gap'], 500, f'the press came 500 ms or more after the draw: {item}')
                self.assertEqual(item['acts'], FIRST_ACTS.get(path, []),
                                 f'a press the page drew under its gesture was taken as a choice: {item}')
