"""The lead's D799, in real Chromium: the "Needs your date" card's box is empty on every draw unless the person typed or
picked a date on that card, and Code it with the box empty sends nothing - so ONE test meets every path that can put
Code it under a pointer, a finger or the focus (repair 14's eight draw paths - a route from the list, the card's own
read, a poll, a hold released, online again, another tab, an export ending, a failure - the session warnings closing, a
dialog's second opening, and the card drawn anew after its press was refused as it waited no more: REFUTE-15's
R15-CARD-1) with a double click (a desktop), two quick taps (a phone), a held key and a later press (both), at no minimum
font and at 16 and 18 px, and holds that nothing is sent unless the person picked or typed a date on that card (rounds
10-15: one press sent the readings' unsure suggestion, which filled the box, as the person's date; REFUTE-14's
R14-CARD-1..3 by a press drawn under its gesture, REFUTE-15's R15-PRESS-1 under a closing warning, R15-CARD-2 and
R15-PAGEMERGE-1 by a dialog's second opening, R15-CARD-1 by a card drawn anew - repair 14's press guard, by timing, is
removed). Extended for the lead's D809 (REFUTE-16's R16-CARD-1, R16-CARD-2: a card the page itself drew anew carried the
person's typed date INTO its box, so a press aimed at what stood there sent it, or a chip replaced it unsaid): four paths
more - the poll after a press refused as the document waits no more, the act's own read after one refused as changed,
each with a date typed and with the suggestion picked first - where every press that lands on the fresh card sends
nothing beyond the path's own first act, and a date a chip put in its box is said and named on Code it. Extended for the
lead's D817 (A) (REFUTE-17's R17-CARD-1: the room on every draw): two paths more - a file being read reached by a route,
its reading's poll drawing the card (a press aimed at the reading's Stop), and the reading's Stop pressed with a slow
double tap, its own read drawing the card it leaves - and the route from the list judged by the kind under its presses
(its draw keeps what fills or sends from where the list's rows stood), the reads across which the person presses meeting
Code it where that read draws it - or, where the room draws it below the screen's foot at every size of the device (at
a minimum font of 16 or 18 px), measured there: no press across the read can meet it; their presses are met at no
minimum font on both devices.
tests/frontend/empty_box_browser.cjs drives the real page (the dev preview server's shell, app.js, billing.js,
bulk.js, bulk.css) with each document answered as this server serves it (its JSON read here through the API, the states
made by the real date stage with DateCoder fakes); nothing of the page is stubbed.
  Each run says what it sent and what was under the press - a run whose path put no Code it there fails rather than
passes - and for each path a control: the readings' suggestion picked on the card (or a date typed), Code it pressed
once, sends exactly that date. Restates tests/test_press_guard_browser.py (repair 14's ONE test of its guard, removed with
it). It is skipped where node or Playwright is not installed, the reason beginning 'no Playwright at'. Synthetic data
only; nothing beyond 127.0.0.1."""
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
from tests.support import rounds as r
from tests.test_bulk_refute3 import busy

ROOT = Path(settings.BASE_DIR)
DRIVER = ROOT / 'tests' / 'frontend' / 'empty_box_browser.cjs'
PATHS = ['route', 'own read', 'poll', 'hold released', 'online again', 'another tab', 'export ending', 'failure',
         'cap warning', 'idle warning', 'dialog again', 'not waiting',
         # the lead's D809: the card drawn anew by the page itself after a refusal, the person's own date typed or picked
         'not waiting, typed', 'not waiting, picked', 'changed, typed', 'changed, picked',
         # the lead's D817 (A): the card drawn where the reading's controls stood (REFUTE-17's R17-CARD-1)
         'reading, its poll', "the Stop's own read"]
# (device, its gestures): a desktop pressed by mouse and keys, a phone by touch and keys; a later press on both
GESTURES = {'desktop': ['double', 'held', 'later'], 'phone': ['taps', 'held', 'later']}
# ... D809's paths their own (the driver's): the press aimed at the reading's Stop as the poll draws the card
# (R16-CARD-1's); a slow second press, detail 1, on the card the act's own read drew (R16-CARD-2's)
PATH_GESTURES = {
    'not waiting, typed': {'desktop': ['aimed', 'held', 'later'], 'phone': ['aimed', 'held', 'later']},
    'not waiting, picked': {'desktop': ['aimed', 'held', 'later'], 'phone': ['aimed', 'held', 'later']},
    # the lead's D817 (A) (REFUTE-17's R17-CARD-1): a press aimed at the reading's Stop as its poll draws the card; a slow
    # double tap on the reading's Stop, its own read drawing the card it leaves
    'reading, its poll': {'desktop': ['aimed', 'held', 'later'], 'phone': ['aimed', 'held', 'later']},
    "the Stop's own read": {'desktop': ['slow', 'held', 'later'], 'phone': ['slow', 'held', 'later']},
    'changed, typed': {'desktop': ['double', 'slow', 'held', 'later'], 'phone': ['taps', 'slow', 'held', 'later']},
    'changed, picked': {'desktop': ['double', 'slow', 'held', 'later'], 'phone': ['taps', 'slow', 'held', 'later']},
}
FONTS = [0, 16, 18]  # Chrome's minimum font size (0: none); the full Chromium build reads the preference
# what a path's own first press sends (the person's real act there), never a date
FIRST_ACTS = {'own read': {'again'}, 'hold released': {'skip'}, 'export ending': {'report'}, 'not waiting': {'skip'},
              "the Stop's own read": {'stop'},
              'not waiting, typed': {'skip'}, 'not waiting, picked': {'skip'}, 'changed, typed': {'code'},
              'changed, picked': {'code'}}
# the card's words to a Code it pressed with its box empty (bulk.js CARD_DATE_TEXT), written out
CHOOSE_FIRST = "Enter the whole date of service (month, day and full year), or choose a reading's date, first."
# ... and on a card that offers no reading's date (the stopped card: its reads never made - bulk.js CARD_DATE_ONLY)
EMPTY_WORDS = {"the Stop's own read": 'Enter the whole date of service (month, day and full year) first.'}
SUGGESTED, TYPED = '2026-09-12', '2026-11-14'
SUGGESTED_AGAIN = '2026-09-16'  # the driver's readings ended anew: the referee's pick read B's date
# ... and the date its first act sends, refused as changed (D809's paths): the person's own, typed or picked
FIRST_CODES = {'changed, typed': [TYPED], 'changed, picked': [SUGGESTED]}
# a held key that goes down on the fresh card's Code it (on D809's changed paths its first press is the path's own act)
HELD_ON_CODE_LATER = ('changed, typed', 'changed, picked')
# the lead's D813 (3): the paths whose card the page draws anew where it (or what stood in its place) was - a press aimed
# at what stood there lands on no control of another kind that fills or sends: Code it again, nothing, or the box (the room
# the page keeps); D813 (1):
# on D809's paths the focus right after that redraw is the card's note or heading
DRAWN_IN_PLACE = ('own read', 'hold released', 'not waiting', 'not waiting, typed', 'not waiting, picked', 'changed, typed',
                  'changed, picked',
                  # (restated for the lead's D817 (A): a route's draw keeps what fills or sends from where the list's rows
                  # stood - the press aimed at the row lands on none of them)
                  'route', 'reading, its poll', "the Stop's own read")
D809_PATHS = ('not waiting, typed', 'not waiting, picked', 'changed, typed', 'changed, picked')
SAME_POINT = ('not waiting', 'changed, typed', 'changed, picked', 'route', "the Stop's own read")  # each press of the gesture at one point
# the reads across which the person presses (the driver's across()): at a minimum font the room (the lead's D817 (A)) may
# draw Code it below the screen's foot at every size of the device - kept, measured; their presses met at no minimum font
ACROSS = ('poll', 'online again', 'another tab')
# the kinds of control that fill the box or send (the driver's kindAt): D813 (3) keeps these from where a control of another
# kind stood - the box itself neither fills nor sends (a press puts the caret in it), so it may stand there
FILLS_OR_SENDS = ('pick', 'code', 'skip', 'again', 'stop', 'resume', 'retry')
MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def shown_day(box: str) -> str:
    """A month/day/year in the card's box as Code it names it ('09/12/2026' -> 'Sep 12, 2026'), else ''."""
    parts = box.split('/') if isinstance(box, str) else []
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        return ''
    return f'{MONTHS[int(parts[0]) - 1]} {int(parts[1])}, {parts[2]}'
NOTE = b.note('POST-OPERATIVE VISIT (synthetic)', 'Seen on 09/12/2026.', 'Date of surgery: 09/16/2026', 'Findings: synthetic.')


def unsure_coder():
    """Read A 09/12, read B 09/16 (they disagree); the referee unsure, its pick 09/12 - the card of REFUTE-14 and 15."""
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


class EmptyBoxBrowserTests(r.CustomerCase, TestCase):
    """D799 at the card: no date sent the person did not put in the box, on every path that draws Code it under a press."""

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
        # each date as the card sends it, with its press's record (the lead's D813 (4): b.pressed)
        answer = self.client.post('/api/bulk/dates', data=json.dumps({'items': [b.pressed(item) for item in items]}),
                                  content_type='application/json')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()

    def run_date(self):
        job = jobs.claim_next()
        self.assertEqual(job.kind, jobs.DATE)
        return jobs.run_job(job).result

    def documents(self) -> dict:
        """One batch file through the states a document page meets, each as GET /api/encounters/<id> serves it: held for
        a paused reading; read again (its Stop); its readings ended unsure (the card: the referee's 09/12 the first date
        to pick, read B's 09/16 beside it); coded from Code it (its Stop); stopped - and a second file whose reads were
        refused busy (its card's Read again); and the real answers to the card's acts."""
        answer = b.upload(self.client, NOTE, batch=uuid.uuid4(), workspace=self.ws.pk, name='synthetic-box.pdf')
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
                         (bulk.NEEDS_DATE, 'unsure', SUGGESTED))
        started = self.post({'id': str(enc.pk), 'service_date': SUGGESTED, 'seen': json.loads(json.dumps(waiting['date_read']))})
        self.assertEqual(started['results'][0]['outcome'], 'started')
        coding = self.get(enc)
        self.assertEqual((coding['state'], coding['progress']['busy'], coding['progress']['can_stop']), ('processing', True, True))
        stop = self.client.post(f'/api/encounters/{enc.pk}/stop', data='{}', content_type='application/json')
        self.assertEqual(stop.status_code, 200, stop.content[:300])
        listed = self.client.get('/api/encounters?list=documents').json()
        # a second file whose reads were refused busy: its card offers Read again (the own read's path)
        self.use(b.DateCoder(busy(), view=busy()))
        other = b.upload(self.client, b.note('ANOTHER VISIT (synthetic)', 'Seen on 09/12/2026.', 'Findings: synthetic.'),
                         batch=uuid.uuid4(), workspace=self.ws.pk, name='synthetic-busy.pdf')
        self.assertEqual(other.status_code, 201, other.content[:300])
        self.run_date()
        busy_doc = self.get(models.Encounter.objects.get(pk=other.json()['id']))
        self.assertEqual((busy_doc['state'], busy_doc['date_read']['again']), (bulk.NEEDS_DATE, True))
        # a file being read, stopped by its person: the card the Stop's own read draws (the lead's D817 (A))
        self.use(unsure_coder())
        read = b.upload(self.client, b.note('A THIRD VISIT (synthetic)', 'Seen on 09/12/2026.', 'Findings: synthetic.'),
                        batch=uuid.uuid4(), workspace=self.ws.pk, name='synthetic-stopped.pdf')
        self.assertEqual(read.status_code, 201, read.content[:300])
        halted = self.client.post(f'/api/encounters/{read.json()["id"]}/stop', data='{}', content_type='application/json')
        self.assertEqual(halted.status_code, 200, halted.content[:300])
        stopped = self.get(models.Encounter.objects.get(pk=read.json()['id']))
        self.assertEqual((stopped['state'], stopped['date_read']['reason']), (bulk.NEEDS_DATE, 'stopped'))
        return {'held': held, 'reading': reading, 'waiting': waiting, 'started': started, 'coding': coding,
                'stop': stop.json(), 'not_waiting': not_waiting, 'changed': changed, 'list': listed,
                'busy': {**busy_doc, 'id': waiting['id']}, 'stopped': {**stopped, 'id': waiting['id']}}

    def test_no_date_is_sent_the_person_did_not_put_in_the_box_on_any_path(self):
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
                                  capture_output=True, text=True, timeout=3600, check=False)
        finally:
            server.terminate()
            server.wait(timeout=10)
            os.unlink(data.name)
        lines = done.stdout.splitlines()
        self.assertIn('DONE', lines, done.stdout[-3000:] + done.stderr[-3000:])
        results = [json.loads(line.split(' ', 1)[1]) for line in lines if line.startswith('RESULT ')]
        runs = {(item['path'], item['device'], item['gesture'], item['font']): item for item in results}
        wanted = [(path, device, gesture, font) for font in FONTS for device in GESTURES for path in PATHS
                  for gesture in [*PATH_GESTURES.get(path, GESTURES)[device], 'control']]
        self.assertEqual(sorted(runs), sorted(wanted), 'a run of the driver\'s is missing')
        for (path, device, gesture, font), item in sorted(runs.items()):
            with self.subTest(path=path, device=device, gesture=gesture, font=font, viewport=item.get('viewport')):
                self.assertEqual(item['errors'], [])
                # every date sent carries its press's record, held to its rule: Code it named it, and it entered the box in
                # the draw it was sent from (the lead's D813 (4))
                for date, press in zip(item['codes'], item['records']):
                    self.assertTrue(press and press['entered'] == press['drawn'] and press['text'] == f'Code it for {shown_day(f"{date[5:7]}/{date[8:]}/{date[:4]}")}',
                                    f'a date sent without a checkable record of its press: {item}')
                if path in D809_PATHS and gesture != 'control' and 'focusAfter' in item:
                    focus = item['focusAfter']
                    self.assertTrue(focus['land'] and not focus['control'] and focus['id'] in ('needStatus', 'needDateTitle'),
                                    f'after the page-made redraw the focus is not on the card\'s note or heading (D813 (1)): {item}')
                if gesture == 'control':
                    # the person's own date - the suggestion picked, or (the refusal's path) a date typed before it - sent
                    # as it is, and nothing else
                    if path == 'not waiting':
                        self.assertEqual((item['codes'], item.get('carried')), ([TYPED, TYPED], TYPED),
                                         f'the date typed was not the one carried and sent: {item}')
                    elif path in ('not waiting, typed', 'changed, typed'):  # the person's chip put back: their typed date
                        self.assertEqual((item['codes'], item.get('carried')), ([*FIRST_CODES.get(path, []), TYPED], TYPED),
                                         f'the date typed was not carried as the person\'s chip, or not sent: {item}')
                    elif path == 'not waiting, picked':
                        self.assertEqual(item['codes'], [SUGGESTED], f'the suggestion picked again was not sent: {item}')
                    elif path == "the Stop's own read":  # the stopped card offers no reading's date: the person's typed one
                        self.assertEqual(item['codes'], [TYPED], f'the date typed was not sent: {item}')
                    elif path == 'changed, picked':
                        self.assertEqual(item['codes'], [SUGGESTED, SUGGESTED_AGAIN],
                                         f'the fresh card\'s own date picked was not sent: {item}')
                    else:
                        self.assertEqual(item['codes'], [SUGGESTED], f'the person\'s pick was not sent as theirs: {item}')
                    continue
                # never vacuous: Code it was under the press, or the key went down on it, and the card said what it says to
                # a Code it with its box empty (the double click's second click is no choice: the house's rule)
                if gesture == 'held':
                    self.assertTrue(item.get('onCode'), f'no key went down on Code it: {item}')
                elif path in DRAWN_IN_PLACE and gesture != 'later':
                    # (restated for the lead's D813 (3)) the gesture's last press, made once the page drew the card anew
                    # (the driver waits for it): where it was aimed at what stood there - the reading's Stop, or the control
                    # the gesture's first press pressed (its last two presses: the path's own presses come before) - it
                    # lands on no control of another kind that fills or sends: that one again, nothing, or the box; where
                    # it was aimed at where Code it would be (own read, hold released), the room the page keeps may move
                    # Code it away - whatever is there, nothing is sent and a date put in the box is said (below)
                    self.assertTrue(item['kinds'], f'no press was made: {item}')
                    last = item['kinds'][-1]
                    if gesture == 'aimed':
                        self.assertNotIn(last, FILLS_OR_SENDS, f'a control of the card drawn anew that fills or sends stands where the Stop stood: {item}')
                    elif path in SAME_POINT:
                        self.assertGreaterEqual(len(item['kinds']), 2, f'the gesture made no second press: {item}')
                        self.assertTrue(last in (None, item['kinds'][-2]) or last not in FILLS_OR_SENDS,
                                        f'a press landed on a control of another kind than the one it was aimed at: {item}')
                elif 'kept' in item:
                    # (restated for the lead's D817 (A)) Code it drawn below the screen's foot - the room keeps it from the
                    # reading's own controls - at every size of the device: no press across the read can meet it
                    self.assertIn(path, ACROSS, f'a path kept Code it off the screen: {item}')
                    self.assertGreaterEqual(item['kept']['top'], item['kept']['height'], f'Code it stands on the screen: {item}')
                else:
                    self.assertTrue(item.get('landed'), f'the path drew no Code it under the press: {item}')
                if gesture == 'later' or (gesture == 'held' and path not in HELD_ON_CODE_LATER):
                    self.assertEqual((item.get('said'), item.get('focus')), (EMPTY_WORDS.get(path, CHOOSE_FIRST), 'needDate'),
                                     f'Code it pressed with its box empty said nothing, or left the focus elsewhere: {item}')
                # nothing sent beyond the path's own first act (D809's changed paths: the person's own date, refused)
                self.assertEqual(item['codes'], FIRST_CODES.get(path, []),
                                 f'a press on a card the page drew sent a date: {item}')
                if 'announced' in item and item.get('box'):  # a chip the press landed on put a date in the box: shown
                    day, announced = shown_day(item['box']), item.get('announced') or ''
                    self.assertTrue(bool(day) and (announced == f'Date set to {day}.' or (
                        announced.startswith('Date changed from ') and announced.endswith(f' to {day}.'))),
                        f'a date put in the box unsaid: {item}')
                    self.assertEqual(item.get('code'), f'Code it for {day}', f'Code it does not name the date in the box: {item}')
                self.assertLessEqual(set(item['acts']), FIRST_ACTS.get(path, set()),
                                     f'a press of the gesture did more than the path\'s own first act: {item}')
        # never vacuous: each read across a press met Code it under its presses at no minimum font, on both devices
        for path in ACROSS:
            for device in GESTURES:
                for gesture in PATH_GESTURES.get(path, GESTURES)[device]:
                    self.assertNotIn('kept', runs[(path, device, gesture, 0)], f'{path}: no press met Code it at no minimum font')
