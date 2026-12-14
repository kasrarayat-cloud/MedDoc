"""The lead's D817 (repair 17; REFUTE-17 on 0a1f80fc2) in real Chromium, driven by tests/frontend/room_browser.cjs on the
real page (the dev preview server's shell, app.js, billing.js, bulk.js, bulk.css), each document answered as this server
serves it - its states made here by the real date stage with DateCoder fakes - and judged here:
  (A) ROOM - on every draw of a bulk document's page no control that fills or sends stands where, or within 16 px (a
      finger's reach: Chromium's touch adjustment) of where, a control of another kind stood on the screen a moment
      before: the reading page a route drew, then its poll drawing the card (held, busy, unsure: R17-CARD-1 (a)); the
      Stop's own read drawing the card it leaves (R17-CARD-1 (b)); the documents list, then a route to the card
      (R17-CARD-2) - its read answered at once, or 400 ms on (the page's loading view drawn between) - restated for the
      lead's D822 (repair 17b): after a ROUTE the card is kept from the one control the route was pressed on, its point
      within 16 px, never from every control of the list that stood (whose rule drew the card's controls below the
      screen's foot, A17-1) - so on some routes the card's controls now stand where list rows stood, and Code it is on
      the screen; the card refused as it waits no more, the reading, then the poll drawing it back
      under a heading of
      another height (R17-CARD-4) - every width from 320 to 1440 px in steps of 20 and the findings' own sizes, phones
      with touch, at minimum fonts 0, 16 and 18; PRESSES - at the findings' sizes a press aimed at what stood there (the
      Stop's centre ~120 ms after the poll's draw; a slow double tap on the Stop or on a list row, its second tap 450-600
      ms on at detail 1) sends nothing of the card and fills nothing; ROUNDS - six rounds of a press refused as it waits
      no more (and of Read again) and the poll drawing the card back: the room grown from what stood at each draw alone,
      bounded (never taller than the screen plus 16 px), no round adding to the last, Code it on a phone's screen after
      six rounds (R17-CARD-5);
  (B) UNDO - a pressed suggestion back in the box by Undo after select-all and Delete, Undo after Backspace, Redo, or its
      digits typed again is the chip's: shown pressed, sent and stored as its choice, never offered as the person's
      (R17-CARD-3);
  (C) RECORDS - since_fill_ms null on a drawing no chip filled (a route away and back; refused as changed, then typed);
      Enter or Space refused on the page then a click with no key recorded 'click' (R17-REC-1, R17-REC-2);
  (D) TRANSLATE - Chrome's page translation simulated as the findings did (each text node replaced by <font
      style="vertical-align: inherit;"><font>...</font></font>, again after each write of the page; translate="no" and
      the notranslate class honoured, as Chrome does): every ordinary send - a chip then Code it, typed then a click,
      Tab and Enter, a screen reader's activation, a phone's tap - is sent naming its date in English and taken by this
      server, and the first click after typing reaches Code it (R17-REC-3, R17S-1, R17-PAGEMERGE-1);
  (E) MIDNIGHT - under UTC-8 and UTC+13, a date typed before local midnight as the person's tomorrow and pressed after it
      sends nothing: Code it names it, the card says to check it and press again; the next press sends it, taken by this
      server (R17-REC-4, R17-PAGEMERGE-2);
  (G) ACTS - Don't code it and Read again send the record of their press, taken by this server and recorded on their rows
      (R17S-3).
Firefox and Safari do not run on this host (a named limit, REPAIR-16b.md L12). It is skipped where node or Playwright is
not installed, the reason beginning 'no Playwright at'. Synthetic data only; nothing beyond 127.0.0.1."""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import uuid
from datetime import date as dt_date, datetime, timedelta, timezone as dt_timezone
from pathlib import Path

from django.conf import settings
from django.test import TestCase
from django.utils import timezone

from studio import bulk, jobs, models
from tests.support import bulk as b
from tests.support import rounds as r
from tests.test_bulk_refute3 import busy

ROOT = Path(settings.BASE_DIR)
DRIVER = ROOT / 'tests' / 'frontend' / 'room_browser.cjs'
SUGGESTED, FOUND = '2026-09-12', '2026-09-16'
MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
PRESS_KEYS = ['drawn', 'entered', 'event', 'pointer', 'repeat', 'since_fill_ms', 'since_redraw_ms', 'text']
NUMBERS = ('drawn', 'entered', 'since_redraw_ms', 'since_fill_ms', 'input', 'pointer', 'repeat')
# the zones of (E), and the local day the driver's clock stands on - three days before today (UTC), so the date it sends
# is one this server takes whatever day the suite runs
ZONES = {'Etc/GMT+8': -8, 'Etc/GMT-13': 13}
# what the driver runs (its own counts, written out here so a missing run fails)
ROOM_TRANSITIONS = ['poll: held', 'poll: busy', 'poll: unsure', "the Stop's own read", 'the list, then a slow route',
                    'the list, then a route', 'the heading changed']
FONTS = [0, 16, 18]
WIDTHS = list(range(320, 1441, 20))
EXTRA = [[505, 900, True], [1005, 900, False], [495, 900, True], [515, 900, True], [715, 900, False], [740, 900, False],
         [995, 900, False], [1020, 900, False], [565, 900, True], [830, 900, False], [1095, 900, False], [1110, 900, False],
         [1160, 900, False], [1180, 900, False], [412, 915, True], [430, 932, True], [1024, 768, False], [1280, 800, False],
         [1366, 768, False], [1440, 900, False]]
TRANSLATE_PATHS = ['chip, then Code it', 'typed, then a click', 'typed, Tab and Enter', "chip, then a screen reader's activation"]
UNDO_WAYS = ['select-all and Delete, then Undo', 'Backspace, then Undo', 'Undo, then Redo', 'the same digits typed again']
RECORD_PATHS = ['a route away and back', 'refused as changed, then typed', 'Enter refused on the page, then a click',
                'Space refused on the page, then a click', "control: a chip's fill on this drawing"]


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
class RoomBrowserTests(r.CustomerCase, TestCase):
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

    def post(self, item):
        """The page's own item, sent on to this server as it was sent: its answer."""
        answer = self.client.post('/api/bulk/dates', data=json.dumps({'items': [item]}), content_type='application/json')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()['results'][0]

    def run_date(self):
        while True:
            job = jobs.claim_next()
            if job is None:
                return
            if job.kind != jobs.DATE:
                models.Job.objects.filter(pk=job.pk).update(state=models.Job.CANCELLED, finished_at=timezone.now())
                continue
            jobs.run_job(job)

    def upload(self, words, coder):
        self.use(coder)
        answer = b.upload(self.client, b.note('POST-OPERATIVE VISIT (synthetic)', words, 'Seen on 09/12/2026.',
                                              'Date of surgery: 09/16/2026', 'Findings: synthetic.'),
                          batch=uuid.uuid4(), workspace=self.ws.pk, name='synthetic-room.pdf')
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        return models.Encounter.objects.get(pk=answer.json()['id'])

    def unsure(self, words):
        """A batch file whose readings ended unsure: its card (the referee's 09/12 the suggestion, read B's 09/16)."""
        enc = self.upload(words, unsure_coder())
        self.run_date()
        enc.refresh_from_db()
        self.assertEqual((enc.state, enc.user_values[bulk.DATE_READ_KEY]['reason']), (bulk.NEEDS_DATE, 'unsure'))
        return enc

    def busy_waiting(self, words):
        enc = self.upload(words, b.DateCoder(busy(), view=busy()))
        self.run_date()
        doc = self.get(enc)
        self.assertEqual((doc['state'], doc['date_read']['again']), (bulk.NEEDS_DATE, True))
        return enc

    def documents(self, fresh, busy_fresh):
        """The states the page meets, as GET /api/encounters/<id> serves them: held for a paused reading, read again (its
        Stop), its readings ended unsure (the card), refused busy (Read again), stopped while it was read (the card the
        Stop's own read draws); the server's answers to a Stop and to the card's acts; the documents list; and fresh
        documents whose sends the module posts on to this server, each its own."""
        enc = self.upload('Reference A.', unsure_coder())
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
        # a file being read, stopped by its person: the card the Stop's own read draws
        read = self.upload('Reference S.', unsure_coder())
        self.assertEqual(self.get(read)['progress']['can_stop'], True)
        stop = self.client.post(f'/api/encounters/{read.pk}/stop', data='{}', content_type='application/json')
        self.assertEqual(stop.status_code, 200, stop.content[:300])
        stopped = self.get(read)
        self.assertEqual((stopped['state'], stopped['date_read']['reason']), (bulk.NEEDS_DATE, 'stopped'))
        busy_doc = self.get(self.busy_waiting('Reference B.'))
        listed = self.client.get('/api/encounters?list=documents').json()
        return {'waiting': waiting, 'held': {**held, 'id': waiting['id']}, 'reading': {**reading, 'id': waiting['id']},
                'stopped': {**stopped, 'id': waiting['id']}, 'busy': {**busy_doc, 'id': waiting['id']}, 'stop': stop.json(),
                'not_waiting': {'results': [{'id': waiting['id'], **bulk.NOT_WAITING_ANSWER}]},
                'changed': {'results': [{'id': waiting['id'], **bulk.CHANGED_ANSWER}]}, 'list': listed,
                'fresh': [self.get(self.unsure(f'Reference F{n}.')) for n in range(fresh)],
                'fresh_busy': [self.get(self.busy_waiting(f'Reference G{n}.')) for n in range(busy_fresh)]}

    def midnight(self):
        """(E)'s clocks: in each zone, 23:59:40 and 00:00:10 local on a day three days before today (UTC) - the date typed
        is that zone's tomorrow before midnight and its today after."""
        day = datetime.now(dt_timezone.utc).date() - timedelta(days=3)
        runs = []
        for zone, hours in ZONES.items():
            local = datetime.combine(day, datetime.min.time()) + timedelta(hours=23, minutes=59, seconds=40)
            before = (local - timedelta(hours=hours)).replace(tzinfo=dt_timezone.utc)
            after = before + timedelta(seconds=30)
            typed = day + timedelta(days=1)
            for press in ('keys', 'mouse'):
                runs.append({'zone': zone, 'press': press, 'before': int(before.timestamp() * 1000),
                             'after': int(after.timestamp() * 1000), 'typed': typed.strftime('%m/%d/%Y'), 'iso': typed.isoformat()})
        return runs

    def test_d817_the_room_on_every_draw_a_suggestion_never_theirs_a_true_record_a_translated_page_and_a_stale_label(self):
        midnight = self.midnight()
        fresh_wanted = len(TRANSLATE_PATHS) * 2 * 2 + len(midnight) + len(UNDO_WAYS) + len(RECORD_PATHS) + 1
        docs = self.documents(fresh_wanted, 1)
        docs['midnight'] = midnight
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
        # the driver's run may outlast a member's idle limit (15 minutes) under load, as test_d820_browser's did: the
        # server's checks sign in again, as the person would - what they judge is the page's own sends, never the session
        self.client = self.client_for(self.reviewer)
        results = [json.loads(line.split(' ', 1)[1]) for line in lines if line.startswith('RESULT ')]
        groups = {}
        for item in results:
            groups.setdefault(item['group'], []).append(item)
        self.assertEqual(sorted(groups), ['acts', 'midnight', 'presses', 'records', 'room', 'rounds', 'translate', 'undo'],
                         'a group of the driver\'s is missing')

        def taken(item, what):
            """The page's own send, posted on to this server for the run's own document: taken (and stored as sent)."""
            answer = self.post(item)
            self.assertEqual(answer['outcome'], 'started', f'{what}: this server refused the page\'s own send: {answer}')
            enc = models.Encounter.objects.get(pk=item['id'])
            self.assertEqual(enc.user_values['service_date'], item['service_date'])
            return enc

        # (A) positions on every draw: no control that fills or sends within reach of where another kind stood
        sizes = len(WIDTHS) + len(EXTRA)
        self.assertEqual(len(groups['room']), sizes * len(FONTS) * len(ROOM_TRANSITIONS))
        for item in groups['room']:
            with self.subTest(group='room', transition=item['transition'], size=item['size'], font=item['font']):
                self.assertEqual(item['errors'], [])
                self.assertTrue(item['drawn'], f'the transition drew nothing: {item}')
                self.assertEqual(item['stand'], [], f'a control that fills or sends stands within reach of where another kind stood: {item}')
                self.assertLessEqual(item['room'], int(item['size'].split('x')[1]) + 16, f'a room taller than the screen: {item}')
        self.assertTrue(any(item['grown'] for item in groups['room']), 'no transition grew a room: the sweep is vacuous')
        # D822: kept from the route's point alone - the card's controls stand where list rows stood on some routes (the
        # list-wide rule never allowed it), and Code it is on the screen after most routes at no minimum font
        routes = [item for item in groups['room'] if 'route' in item['transition']]
        self.assertTrue(routes and all('listStand' in item for item in routes), 'the route transitions record nothing of the list')
        self.assertTrue(any(item['listStand'] for item in routes), 'no route drew a control where a list row stood: the narrower rule is vacuous')
        plain = [item for item in routes if item['font'] == 0]
        self.assertGreaterEqual(sum(item['codeOn'] for item in plain), len(plain) * 0.75,
                                f"Code it below the screen's foot after most routes: {[item['size'] for item in plain if not item['codeOn']]}")
        for item in groups['presses']:
            with self.subTest(group='presses', path=item['path'], size=item['size'], font=item['font']):
                self.assertEqual(item['errors'], [])
                self.assertTrue(item['pressed'], f'no press was made: {item}')
                self.assertEqual(item['acts'], item['own'], f'a press aimed at what stood there acted on the card drawn anew: {item}')
                self.assertEqual(item['box'], '', f'a press aimed at what stood there filled the card\'s box: {item}')
        self.assertGreaterEqual(len(groups['presses']), 30)
        # D827 (D), R18-CARD-1: slow double taps whose second tap landed a finger's width off the first, each judged above
        moved = [item for item in groups['presses'] if ' px toward the nearest control ' in item['path']]
        self.assertGreaterEqual(len(moved), 48, 'the moved second taps did not all run')

        # (A) the room bounded: six rounds
        for item in groups['rounds']:
            with self.subTest(group='rounds', path=item['path'], size=item['size'], font=item['font']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(len(item['rounds']), 6, item)
                for n, one in enumerate(item['rounds'], 1):
                    self.assertLessEqual(one['room'], item['height'] + 16, f'round {n}: a room taller than the screen: {item}')
                    if item['fresh']['codeOn']:
                        self.assertTrue(one['codeOn'], f'round {n}: Code it is off the screen it was on: {item}')
                self.assertLessEqual(item['rounds'][-1]['room'], item['rounds'][1]['room'] + 1, f'the room added up round after round: {item}')
        self.assertTrue(any(item['fresh']['codeOn'] and item['touch'] for item in groups['rounds']),
                        'control: no phone size had Code it on its screen')

        # (B) a pressed suggestion back in the box is the chip's
        self.assertEqual(sorted(item['way'] for item in groups['undo']), sorted(UNDO_WAYS))
        for item in groups['undo']:
            with self.subTest(group='undo', way=item['way']):
                self.assertEqual(item['errors'], [])
                self.assertEqual((item['day'], item['pressed']), (SUGGESTED, 'true'), f'the chip\'s date back in the box is not shown as the chip\'s: {item}')
                self.assertEqual([sent['chosen'] for sent in item['sent']], ['suggested'], item)
                self.assertIsNone(item['own'], f'the suggestion came back as the person\'s own date: {item}')
                enc = taken(item['sent'][0], item['way'])
                self.assertEqual(enc.user_values[bulk.DATE_READ_KEY].get('chosen'), 'suggested', 'stored as another choice')

        # (C) the record true to its press
        self.assertEqual(sorted(item['path'] for item in groups['records']), sorted(RECORD_PATHS))
        for item in groups['records']:
            with self.subTest(group='records', path=item['path']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(len(item['sent']), 1, item)
                press = item['sent'][0]['press']
                if item['path'].startswith('control'):
                    self.assertTrue(isinstance(press['since_fill_ms'], int), f'a fill on this drawing not timed: {item}')
                elif 'refused on the page' in item['path']:
                    self.assertEqual((press['event'], press['pointer']), ('click', ''), f'a key used up by a press refused on the page counted for a later click: {item}')
                else:
                    self.assertIsNone(press['since_fill_ms'], f'a chip\'s fill on an earlier drawing was timed on this one: {item}')
                enc = taken(item['sent'][0], item['path'])
                self.assertEqual(enc.user_values[bulk.DATE_READ_KEY]['press'], press)

        # (D) a translated page sends what Code it names
        self.assertEqual(len(groups['translate']), len(TRANSLATE_PATHS) * 2 * 2)
        for item in groups['translate']:
            with self.subTest(group='translate', path=item['path'], device=item['device'], delay=item['delay']):
                self.assertEqual(item['errors'], [])
                self.assertTrue(item['translated'], f'control: the page was not translated: {item}')
                self.assertEqual(len(item['sent']), 1, f'the press sent nothing - the first click lost - or more: {item}')
                sent = item['sent'][0]
                self.assertEqual(sent['press']['text'], named(sent['service_date']), f'Code it\'s words were translated: {item}')
                self.assertEqual(sent['press']['entered'], sent['press']['drawn'], item)
                taken(sent, f"translate {item['path']}")

        # (E) a stale label sends nothing; the next press sends what Code it names
        self.assertEqual(len(groups['midnight']), len(midnight))
        for item in groups['midnight']:
            with self.subTest(group='midnight', zone=item['zone'], press=item['press']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(item['label'], 'Code it', f'control: the person\'s tomorrow named before midnight: {item}')
                self.assertEqual(item['first'], [], f'a press after midnight sent a date Code it did not name: {item}')
                self.assertEqual(item['named'], named(item['iso']), item)
                self.assertEqual(item['said'], f"Code it now names {named(item['iso'])[len('Code it for '):]}. Check the date, then press Code it again.", item)
                self.assertEqual(len(item['next']), 1, f'the next press sent nothing: {item}')
                sent = item['next'][0]
                self.assertEqual((sent['service_date'], sent['press']['text']), (item['iso'], named(item['iso'])), item)
                taken(sent, f"midnight {item['zone']}")

        # (G) every card act carries its press
        self.assertEqual(sorted(item['act'] for item in groups['acts']), ['again', 'skip'])
        for item in groups['acts']:
            with self.subTest(group='acts', act=item['act']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(len(item['sent']), 1, item)
                sent = item['sent'][0]
                self.assertEqual(sorted(sent.get('press') or {}), PRESS_KEYS, f'the act sent no record of its press: {item}')
                self.assertEqual((sent['press']['drawn'], sent['press']['text']), (item['draw'], item['words']), item)
                answer = self.post(sent)
                self.assertEqual(answer['outcome'], 'left_out' if item['act'] == 'skip' else 'reading', answer)
                row = models.AuditEvent.objects.filter(encounter_id=sent['id'], event='encounter.left_out' if item['act'] == 'skip'
                                                       else 'bulk.date_read_again').latest('created_at').data
                self.assertEqual(row.get('drawn'), item['draw'], f'the act\'s row does not carry its press: {row}')
                self.assertEqual(row.get('input'), sent['press']['event'])
