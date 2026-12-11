"""The lead's D813 (repair 16b) in real Chromium: a second opinion (Fable 5.2, through the owner) found that no single PRESS
sends a date the person did not choose on the "Needs your date" card, but some single GESTURES could. Driven by
tests/frontend/redraw_browser.cjs on the real page (the dev preview server's shell, app.js, billing.js, bulk.js), each
document answered as this server serves it - its states made here by the real date stage with DateCoder fakes - and
judged here:
  (1) after a page-made redraw nothing on the new card has focus: the focus is on the card's note or heading, never a
      control or the box; a held Enter, typing and a screen reader's activation there send nothing, and Code it's
      accessible name carries the date it sends;
  (3) around every page-made redraw, fill and note no control that fills or sends stands where a control of another kind
      stood on the screen a moment before (a control, or its part, off the screen took no press: the lead's D817 (A)) -
      the coding page's Stop drawn away from where Code it stood - at phone and desktop sizes, 200% zoom and minimum
      fonts 0, 16 and 18;
  (5) the gestures (a click, a fast and a slow double tap, a held Enter, a date typed and Enter, a paste) against a
      page-made redraw before the press, between its down and up, between its presses and after each keystroke, and
      seeded random interleavings - judged on each send's record (D813 (4)): nothing sent that the person did not choose
      on the card they could see; the box's reading under UTC-8 and UTC+13, each date the page sends sent on to this
      server, which stores it as named - a future date refused on the page too; Chromium's own fills (a reload, Back, a
      tab restored, a tab duplicated, the history list) leave nothing in the box the person did not type in that page,
      and Enter pressed after one sends nothing.
Firefox and Safari do not run on this host (a named limit, REPAIR-16b.md). It is skipped where node or Playwright is not
installed, the reason beginning 'no Playwright at'. Synthetic data only; nothing beyond 127.0.0.1."""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import uuid
from datetime import datetime, timedelta, timezone as dt_timezone
from pathlib import Path

from django.conf import settings
from django.test import TestCase
from django.utils import timezone

from studio import bulk, jobs, models
from tests.support import bulk as b
from tests.support import rounds as r
from tests.test_bulk_refute3 import busy

ROOT = Path(settings.BASE_DIR)
DRIVER = ROOT / 'tests' / 'frontend' / 'redraw_browser.cjs'
SUGGESTED, FOUND = '2026-09-12', '2026-09-16'
FUTURE = 'A date of service cannot be later than today.'
NOT_WHOLE = "Enter the whole date of service (month, day and full year), or choose a reading's date, first."
MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
# the box's reading, typed as a person types (the zone's own today and tomorrow added by the test)
PARSED = [('11/14/2026', '2026-11-14'), ('11142026', '2026-11-14'), ('1/2/2026', '2026-01-02'), ('2026-11-14', '2026-11-14'),
          (' 11 / 14 / 2026 ', '2026-11-14'), ('02/29/2024', '2024-02-29'), ('12/31/2025', '2025-12-31')]
REFUSED = [('02/30/2026', NOT_WHOLE), ('11/14/26', NOT_WHOLE)]


def named(day):
    year, month, number = (int(part) for part in day.split('-'))
    return f'Code it for {MONTHS[month - 1]} {number}, {year}'


def unsure_coder():
    return b.DateCoder(b.answered({'date': SUGGESTED, 'quote': 'Seen on 09/12/2026.', 'page': 1}),
                       view=b.seen(FOUND, 'Date of surgery: 09/16/2026'),
                       referee=b.ruled(SUGGESTED, 'Seen on 09/12/2026.', sure=False, reason='Two dates are printed.'))


def _playwright() -> str:
    return os.environ.get('CPT_VERIFY_PLAYWRIGHT') or '/opt/meddoc-pro/node_modules/playwright'


def _port() -> int:
    if os.environ.get('CPT_STUDIO_PREVIEW_PORT'):
        return int(os.environ['CPT_STUDIO_PREVIEW_PORT'])
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


@b.several_batches  # every document of this test in a batch of its own, side by side
class RedrawBrowserTests(r.CustomerCase, TestCase):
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

    def post(self, *items, raw=False):
        answer = self.client.post('/api/bulk/dates', data=json.dumps({'items': [item if raw else b.pressed(item) for item in items]}),
                                  content_type='application/json')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()

    def run_date(self):
        while True:
            job = jobs.claim_next()
            if job is None:
                return
            if job.kind != jobs.DATE:
                models.Job.objects.filter(pk=job.pk).update(state=models.Job.CANCELLED, finished_at=timezone.now())
                continue
            jobs.run_job(job)

    def unsure(self, words):
        """A batch file whose readings ended unsure: its card (the referee's 09/12 the suggestion, read B's 09/16)."""
        self.use(unsure_coder())
        answer = b.upload(self.client, b.note('POST-OPERATIVE VISIT (synthetic)', words, 'Seen on 09/12/2026.',
                                              'Date of surgery: 09/16/2026', 'Findings: synthetic.'),
                          batch=uuid.uuid4(), workspace=self.ws.pk, name='synthetic-redraw.pdf')
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.run_date()
        enc = models.Encounter.objects.get(pk=answer.json()['id'])
        self.assertEqual((enc.state, enc.user_values[bulk.DATE_READ_KEY]['reason']), (bulk.NEEDS_DATE, 'unsure'))
        return enc

    def documents(self, parser_rows):
        """The states a document page meets, each as GET /api/encounters/<id> serves it: held for a paused reading, read
        again (its Stop), its readings ended unsure (the card), coded (its Stop), a second unsure file, one whose reads were
        refused busy (Read again) - the server's answers to the card's acts - and a fresh unsure file a row of the parser's
        table that sends a date."""
        # (as tests/test_empty_box_browser.py makes them) a file held for a paused reading, released and read again, its
        # readings then ended unsure
        answer = b.upload(self.client, b.note('POST-OPERATIVE VISIT (synthetic)', 'Reference A.', 'Seen on 09/12/2026.',
                                              'Date of surgery: 09/16/2026', 'Findings: synthetic.'),
                          batch=uuid.uuid4(), workspace=self.ws.pk, name='synthetic-held.pdf')
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        enc = models.Encounter.objects.get(pk=answer.json()['id'])
        models.Job.objects.filter(encounter=enc).update(state=models.Job.CANCELLED)
        values = dict(enc.user_values)
        values[bulk.DATE_READ_KEY] = {'source': None, 'reason': 'hold', 'at': timezone.now().isoformat(timespec='seconds'),
                                      'suggested': None, 'found': []}
        models.Encounter.objects.filter(pk=enc.pk).update(state=bulk.NEEDS_DATE, user_values=values)  # as a hold leaves it
        held = self.get(enc)
        self.assertEqual((held['state'], held['date_read']['reason']), (bulk.NEEDS_DATE, 'hold'))
        self.assertEqual(bulk.read_held_again(), 1)
        reading = self.get(enc)
        self.assertEqual((reading['state'], reading['progress']['can_stop']), (bulk.READING, True))
        self.use(unsure_coder())
        self.run_date()
        waiting = self.get(enc)
        self.assertEqual((waiting['state'], waiting['date_read']['reason']), (bulk.NEEDS_DATE, 'unsure'))
        not_waiting = {'results': [{'id': str(enc.pk), **bulk.NOT_WAITING_ANSWER}]}
        changed = {'results': [{'id': str(enc.pk), **bulk.CHANGED_ANSWER}]}
        coded = self.unsure('Reference C.')
        started = self.post({'id': str(coded.pk), 'service_date': SUGGESTED, 'seen': self.get(coded)['date_read']})
        self.assertEqual(started['results'][0]['outcome'], 'started')
        coding = self.get(coded)
        self.assertEqual((coding['progress']['busy'], coding['progress']['can_stop']), (True, True))
        stop = self.client.post(f'/api/encounters/{coded.pk}/stop', data='{}', content_type='application/json')
        self.assertEqual(stop.status_code, 200, stop.content[:300])
        other = self.get(self.unsure('Reference B.'))
        self.use(b.DateCoder(busy(), view=busy()))
        answer = b.upload(self.client, b.note('ANOTHER VISIT (synthetic)', 'Seen on 09/12/2026.', 'Findings: synthetic.'),
                          batch=uuid.uuid4(), workspace=self.ws.pk, name='synthetic-busy.pdf')
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.run_date()
        busy_doc = self.get(models.Encounter.objects.get(pk=answer.json()['id']))
        self.assertEqual((busy_doc['state'], busy_doc['date_read']['again']), (bulk.NEEDS_DATE, True))
        parser = [self.get(self.unsure(f'Reference P{n}.')) for n in range(parser_rows)]
        # the version drawn and the one that stands since: the readings ended anew, the suggestion read B's date
        versioned = self.unsure('Reference V.')
        drawn = self.get(versioned)
        values = dict(versioned.user_values)
        values[bulk.DATE_READ_KEY] = {**values[bulk.DATE_READ_KEY],
                                      'suggested': {**values[bulk.DATE_READ_KEY]['suggested'], 'date': FOUND}}
        models.Encounter.objects.filter(pk=versioned.pk).update(user_values=values)
        version = {'drawn': drawn, 'now': self.get(versioned)}
        self.assertNotEqual(version['drawn']['date_read'], version['now']['date_read'], 'control: a version since')
        return {'waiting': waiting, 'held': held, 'reading': {**reading, 'id': waiting['id']},
                'coding': {**coding, 'id': waiting['id']}, 'started': started, 'stop': stop.json(), 'changed': changed,
                'not_waiting': not_waiting, 'other': other, 'busy': {**busy_doc, 'id': waiting['id']}, 'parser': parser,
                'version': version}

    def test_d813_no_gesture_sends_a_date_the_person_did_not_choose_on_the_card_they_could_see(self):
        # the browser's clock: today at 20:00 UTC - noon the same day at UTC-8, 09:00 the next at UTC+13
        today = datetime.now(dt_timezone.utc).date()
        instant = datetime.combine(today, datetime.min.time(), dt_timezone.utc) + timedelta(hours=20)
        local = {'Etc/GMT+8': today, 'Etc/GMT-13': today + timedelta(days=1)}
        rows, plan = {}, []
        for zone, day in local.items():
            sends = [*PARSED, (day.strftime('%m/%d/%Y'), day.isoformat())]
            refused = [*REFUSED, ((day + timedelta(days=1)).strftime('%m/%d/%Y'), FUTURE)]
            rows[zone] = [{'typed': typed, 'doc': len(plan) + n} for n, (typed, _day) in enumerate(sends)]
            plan += [(zone, typed, expected) for typed, expected in sends]
            rows[zone] += [{'typed': typed, 'doc': len(plan) + n, 'refused': said} for n, (typed, said) in enumerate(refused)]
            plan += [(zone, typed, None) for typed, _said in refused]
        docs = {**self.documents(len(plan)), 'parser_rows': rows, 'instant': instant.isoformat().replace('+00:00', 'Z')}
        port = _port()
        server = subprocess.Popen(['node', str(ROOT / 'ops' / 'dev_preview_server.cjs'), f'--port={port}'], cwd=ROOT,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as data:
            json.dump(docs, data)
        try:
            for _ in range(100):
                try:
                    with socket.create_connection(('127.0.0.1', port), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.1)
            done = subprocess.run(['node', str(DRIVER), f'http://127.0.0.1:{port}', data.name], cwd=ROOT,
                                  capture_output=True, text=True, timeout=5400, check=False)
        finally:
            server.terminate()
            server.wait(timeout=10)
            os.unlink(data.name)
        lines = done.stdout.splitlines()
        self.assertIn('DONE', lines, done.stdout[-3000:] + done.stderr[-3000:])
        results = [json.loads(line.split(' ', 1)[1]) for line in lines if line.startswith('RESULT ')]
        groups = {}
        for item in results:
            groups.setdefault(item['group'], []).append(item)
        self.assertEqual(sorted(groups), ['emptyroom', 'fills', 'focus', 'ownline', 'parser', 'positions', 'random', 'sweep', 'version'],
                         'a group of the driver\'s is missing')

        # (1) the focus after a page-made redraw, and what a screen reader meets there
        self.assertEqual(len(groups['focus']), 10)
        for item in groups['focus']:
            with self.subTest(group='focus', path=item['path'], device=item['device']):
                self.assertEqual(item['errors'], [])
                self.assertTrue(item['drawn'], f'the path drew no card: {item}')
                focus = item['focus']
                self.assertFalse(focus['control'], f'a control of the card drawn anew has the focus: {item}')
                self.assertTrue(focus['land'] and focus['inCard'] and focus['id'] in ('needStatus', 'needDateTitle'),
                                f'the focus is not on the card\'s note or heading: {item}')
                self.assertEqual(item['sentAfter'], 0, f'a held Enter, typing or an activation there sent a date: {item}')
                # (the route back while its act goes: the box shows the date being sent, out of use - R12-CARD-2)
                self.assertEqual(item['after']['box'], item['card']['box'], f'typing in flight reached the card drawn anew: {item}')
                self.assertIn(item['card']['box'], ('', None) if item['card']['inUse'] else ('11/14/2026',), item)
                spoken = item['spoken']
                self.assertTrue(spoken['role'] in ('status', 'heading') and (spoken['name'] or spoken['text']).strip(),
                                f'the focused place is not the card\'s note or heading as a screen reader meets it: {item}')
                self.assertEqual(item['named']['buttons'], 1, f'Code it\'s accessible name does not carry its date: {item}')

        # (3) positions
        self.assertEqual(len(groups['positions']), 8 * 6 * 3)
        for item in groups['positions']:
            with self.subTest(group='positions', transition=item['transition'], size=item['size'], font=item['font']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(item['stand'], [], f'a control that fills or sends stands where another stood on the screen: {item}')
                if 'moved' in item:
                    self.assertEqual(item['moved'], [], f'a fill or a note moved a control that fills or sends: {item}')

        # (3) the room the page keeps takes no place until it is grown: a room of no height taken away moves no control (a
        # card a route draws keeps one: the check is never vacuous)
        self.assertEqual(len(groups['emptyroom']), 6 * 3)
        for item in groups['emptyroom']:
            with self.subTest(group='emptyroom', size=item['size'], font=item['font']):
                self.assertEqual(item['errors'], [])
                self.assertEqual([run['where'] for run in item['runs']], ['the card a route draws', 'the coding page'], item)
                self.assertGreaterEqual(item['runs'][0]['removed'], 1, f'control: the card a route draws keeps no room: {item}')
                for run in item['runs']:
                    self.assertEqual(run['moved'], [], f'a room of no height takes a place on the page: {item}')

        # (2) the line kept for the person's own date holds its longest words at every width and font: drawn, it moves nothing
        self.assertEqual(len(groups['ownline']), 3)
        for item in groups['ownline']:
            with self.subTest(group='ownline', font=item['font']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(item['widths'], 57)
                self.assertEqual(item['grown'], [], f'the person\'s own date outgrows the line kept for it: {item}')

        # (5) the gestures against redraws, and their random interleavings, judged on each send's record
        self.assertEqual(len(groups['sweep']), 2 * 6 * 4)
        for item in groups['sweep']:
            with self.subTest(group='sweep', device=item['device'], gesture=item['gesture'], point=item['point']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(item['wrong'], [], f'a date sent that the person did not choose on the card they saw: {item}')
                self.assertEqual(item['sent'], [], f'a gesture sent a date: {item}')
                self.assertTrue(item['recordsHold'])
                self.assertIsNotNone(item['card'], f'the run drew no card: {item}')
        self.assertEqual(len(groups['random']), 40)
        for item in groups['random']:
            with self.subTest(group='random', device=item['device'], seed=item['seed']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(item['wrong'], [], f'a date sent that the person did not choose on the card they saw: {item}')
                self.assertTrue(item['recordsHold'], f'a send\'s record does not name its date or its draw: {item}')
        self.assertGreater(sum(len(item['sent']) for item in groups['random']), 0, 'no random sequence sent a date: vacuous')

        # (5) the parser and the round trip: each date the page sent, sent on to this server, stored as named
        parsed = {(item['zone'], item['typed']): item for item in groups['parser']}
        self.assertEqual(len(parsed), len(plan))
        for n, (zone, typed, expected) in enumerate(plan):
            item = parsed[(zone, typed)]
            with self.subTest(group='parser', zone=zone, typed=typed):
                self.assertEqual(item['errors'], [])
                self.assertEqual(item['today'], local[zone].isoformat(), f'the browser\'s clock is not the zone\'s: {item}')
                if expected is None:
                    said = next(row['refused'] for row in rows[zone] if row['typed'] == typed)
                    self.assertEqual((item['items'], item['label'], item['said']), ([], 'Code it', said), item)
                    continue
                self.assertEqual(item['label'], named(expected), f'Code it does not name the date read: {item}')
                self.assertEqual([sent['service_date'] for sent in item['items']], [expected], item)
                sent = item['items'][0]
                self.assertEqual((sent['press']['text'], sent['press']['entered'] == sent['press']['drawn']), (named(expected), True))
                answer = self.post(sent, raw=True)['results'][0]
                self.assertEqual(answer['outcome'], 'started', f'the server refused the page\'s own send: {answer}')
                enc = models.Encounter.objects.get(pk=sent['id'])
                self.assertEqual(enc.user_values['service_date'], expected, 'the date stored is not the date named and sent')
                self.assertEqual(enc.user_values[bulk.DATE_READ_KEY]['press'], sent['press'])

        # (5) the version sent is the one drawn: the page's data updated without a redraw, then a press - this server refuses it
        [item] = groups['version']
        self.assertEqual(item['errors'], [])
        self.assertEqual((item['read'], item['redrawn'], item['news']), (True, False, 'It has changed since this card was drawn: reload to see it.'),
                         f'the page\'s data was not updated without a redraw: {item}')
        self.assertEqual([sent['seen'] for sent in item['items']], [docs['version']['drawn']['date_read']],
                         f'the press did not send the version drawn: {item}')
        answer = self.post(item['items'][0], raw=True)['results'][0]
        self.assertEqual((answer['outcome'], answer.get('reason')), ('refused', 'changed'), answer)
        versioned = models.Encounter.objects.get(pk=item['items'][0]['id'])
        self.assertEqual((versioned.state, versioned.user_values.get('service_date')), (bulk.NEEDS_DATE, None), 'a version not drawn was coded')

        # (5) Chromium's own fills
        self.assertEqual(sorted(item['fill'] for item in groups['fills']),
                         ['back', 'duplicated tab', 'reload', 'restored tab', 'the history list'])
        for item in groups['fills']:
            with self.subTest(group='fills', fill=item['fill']):
                self.assertEqual(item['errors'], [])
                self.assertTrue(item['recordsHold'])
                self.assertEqual(item['sentByEnter'], [], f'Enter after the browser\'s own fill sent a date: {item}')
                if item.get('sameDraw'):  # the very page kept (the browser's back/forward cache): the person's own typing
                    self.assertIn(item['sentByOnePress'], ([], [{'date': '2026-11-14', 'press': item['sentByOnePress'][0]['press']}]
                                                           if item['sentByOnePress'] else []), item)
                    continue
                self.assertEqual((item['card']['box'], item['card']['own'], item['card']['code']), ('', None, 'Code it'),
                                 f'the card holds a date the person did not type in that page: {item}')
                self.assertEqual(item['sentByOnePress'], [], f'one press sent a date after the browser\'s own fill: {item}')
