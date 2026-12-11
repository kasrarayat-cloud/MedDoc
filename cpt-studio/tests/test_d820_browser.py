"""The lead's D820 (repair 17b; brief 7's check, fable7-check/RESULT.json) in real Chromium, driven by
tests/frontend/d820_browser.cjs on the real page (the dev preview server's shell, app.js, billing.js, bulk.js, bulk.css),
each document answered as this server serves it - its states made here by the real date stage with DateCoder fakes and
by this server's own acts - and judged here:
  Q1 (2) MIDPRESS-1, B3: the person's tomorrow typed (America/New_York), local midnight passing with the box focused, a
      press by the mouse, a touch or Tab then Enter sends nothing - Code it names the date, D817 (E)'s words, the focus in
      the box - and the next press sends it, taken by this server (restated for the lead's D827 (A), repair 18: the box's
      change no longer names the date at the Tab, so Enter meets D817 (E) as the others do); the control: a key press
      whose words were written before its keydown - the zone's today typed, Tab then Enter - sends on its first press;
     (2) MIDPRESS-2, B1: under translators that ignore translate="no" (in place, a stale cache or fresh; 0, 300, 1500 ms),
      the date retyped or its day digits changed, pressed by the mouse with the box focused (pointer-events none inside
      Code it): the click always arrives, and either nothing is sent or the date sent is the only date Code it showed at
      the pointerdown;
     (5) VISIBLE-WORDS, B2: an append-style translator that honours the marker and one that ignores it - no send is taken
      while any words inside Code it named another date; BOX-FIXED: a translator honouring the marker leaves Code it's
      box as it was (320 px at a 24 px minimum font, 390, 1280) and nothing at Don't code it's former centre or edges is
      Code it;
     (3) PAGE-CAUSES, B5: midnight with the box left and a fill the page did not hear keep D817 (E) exactly (never
      "reload"); words that cannot be read and words naming another date say the translation sentence - in a room that
      fits it (320 px at 24 px, 390 at 18, 1280); nothing sent by any;
     (5) CLIP: Code it's words inside it and never clipped - 320 px at a 24 px minimum font, 640x400 at 2x (1280x800 at
      200%), 390, 1280; as written, uppercase by CSS, translated by a translator that ignores the marker; LOCALES: en-US,
      en-GB, es, ja, ar with no translation - the date named and sent alike, taken by this server; CARD-ACTS: Don't code it
      and Read again with no translator and with one that ignores the marker, taken, their rows holding no date nor words;
     (2) MIDPRESS-3, C4: MIDPRESS-1's midnight under a translator that ignores the marker - its element inside Code it -
      pressed by the mouse and a touch: the press meets Code it, never the translator's element (pointer-events none), so
      the click arrives, nothing sent - and it says the translation sentence (restated for D827 (A): the page writes no
      words of Code it at the press any more, so the translator's words stand there and say so), as does the next press
      (MB2 survived without pointer-events none before this group: the press met the translator's FONT);
     (E) LOSTMOVE, R18-PAGEMERGE-1 (repair 18): Download original moves at most once - a German translator that ignores the
      marker over the status place too, 300 ms late, a touch press at 320x740, 360x740, 390x844 with minimum fonts 0 and
      24: it moves at the press (the room given) and never again as the translator's words land; an English control;
  Q2 (1) PLACEMENT, BRK-7: every width 320-1440 px, minimum fonts 0, 16, 18, every card shape (unsure with chips, no date,
      held, busy, stopped, closed): a slow double tap on Don't code it sends the leave-out alone; Bring it back stands below
      the room, never within 16 px of where a control of another kind stood; a slow double tap on Bring it back sends it
      alone, and the card drawn after it has its box empty, no chip pressed and Code it naming no date; a closed
      practice's left-out page draws none - and the page's own presses of both acts, sent on to this server, are taken;
     KEYBOARD AND SCREEN READER: Enter or Space held on Don't code it never brings the file back; Enter held on Bring it
      back never fills or sends on the card drawn after it; the focus after either redraw on a note or heading, never a
      control; the control named by its words, its outcome said in a status place; a screen reader's activation sends
      it as a click;
     (6) REFUSAL WORDS, BRK-6: two tabs both press Bring it back - the second is told in its own words (this server's), and
      its waiting card never says it does not wait.
Firefox and Safari do not run on this host (REPAIR-16b.md L12), nor any translation service (REPAIR-17b.md L18): the
translators are simulated in the page. It is skipped where node or Playwright is not installed, the reason beginning 'no
Playwright at'. Synthetic data only; nothing beyond 127.0.0.1."""
from __future__ import annotations

import json
import os
import re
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
from tests.test_bulk_flow import NOT_FOUND
from tests.test_bulk_refute3 import busy
from tests.test_room_browser import SUGGESTED, named, unsure_coder, _playwright, _port

ROOT = Path(settings.BASE_DIR)
DRIVER = ROOT / 'tests' / 'frontend' / 'd820_browser.cjs'
LOST = ('Nothing was sent: something changed Code it\'s words - usually page translation - so the date could not be '
        'confirmed. Turn translation off for this site, then press Code it again.')
NOT_LEFT_OUT = 'This document is not left out any more, so it was not brought back. Reload the page.'
SHAPES = ['unsure', 'no_date', 'held', 'busy', 'stopped', 'closed']
WIDTHS = list(range(320, 1441, 20))
FONTS = [0, 16, 18]
FRESH = 4 + 12 + 8 + 3 + 6 + 12 + 5 + 2 + 2  # midpress1, midpress2, visible, boxfixed, causes, clip, locales, cardacts' skips, midpress3
PRESS = {'drawn': 1, 'entered': None, 'since_redraw_ms': None, 'since_fill_ms': None, 'event': 'pointerup',
         'pointer': 'mouse', 'repeat': False, 'text': ''}


def stale(day):
    return f'Code it now names {named(day)[len("Code it for "):]}. Check the date, then press Code it again.'


@b.several_batches  # every document of this test in a batch of its own, side by side
class D820BrowserTests(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        if shutil.which('node') is None:
            self.skipTest('no Playwright at any path: node is not installed')
        if not (Path(_playwright()) / 'package.json').exists():
            self.skipTest(f'no Playwright at {_playwright()}')
        self.client = self.client_for(self.reviewer)

    def get(self, enc):
        answer = self.client.get(f'/api/encounters/{enc.pk if hasattr(enc, "pk") else enc}')
        self.assertEqual(answer.status_code, 200)
        return answer.json()

    def post(self, item):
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
                          batch=uuid.uuid4(), workspace=self.ws.pk, name='synthetic-d820.pdf')
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        return models.Encounter.objects.get(pk=answer.json()['id'])

    def waiting(self, shape, words):
        """A batch file waiting for its date in ``shape`` (the card's every shape but closed, which is the unsure card of a
        closed practice: its JSON's reason)."""
        if shape in ('unsure', 'closed'):
            enc = self.upload(words, unsure_coder())
            self.run_date()
        elif shape == 'no_date':
            enc = self.upload(words, b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
            self.run_date()
        elif shape == 'busy':
            enc = self.upload(words, b.DateCoder(busy(), view=busy()))
            self.run_date()
        elif shape == 'stopped':
            enc = self.upload(words, unsure_coder())
            stop = self.client.post(f'/api/encounters/{enc.pk}/stop', data='{}', content_type='application/json')
            self.assertEqual(stop.status_code, 200, stop.content[:300])
        else:  # held: as a hold leaves it (its job cancelled, its record the hold's)
            enc = self.upload(words, unsure_coder())
            models.Job.objects.filter(encounter=enc).update(state=models.Job.CANCELLED)
            values = dict(enc.user_values)
            values[bulk.DATE_READ_KEY] = {'source': None, 'reason': 'hold', 'at': timezone.now().isoformat(timespec='seconds'),
                                          'suggested': None, 'found': []}
            models.Encounter.objects.filter(pk=enc.pk).update(state=bulk.NEEDS_DATE, user_values=values)
        enc.refresh_from_db()
        self.assertEqual(enc.state, bulk.NEEDS_DATE, shape)
        return enc

    def shape(self, shape, n):
        """A shape's documents as this server serves them: waiting, left out by this server's own act, and brought back."""
        enc = self.waiting(shape, f'Reference {shape} {n}.')
        doc = self.get(enc)
        left = self.post({'id': str(enc.pk), 'leave_out': True, 'press': {**PRESS, 'text': "Don't code it"}, 'seen': doc['date_read']})
        self.assertEqual(left['outcome'], 'left_out', left)
        gone = self.get(enc)
        back = self.post({'id': str(enc.pk), 'bring_back': True, 'press': {**PRESS, 'text': 'Bring it back'}, 'seen': gone['date_read']})
        self.assertEqual(back['outcome'], 'brought_back', back)
        again = self.get(enc)
        if shape == 'closed':  # a closed practice's: its reason 'closed' (this server's own rule, tests/test_bulk_refute17b)
            for one in (doc, gone):
                one['date_read'] = {**one['date_read'], 'reason': 'closed', 'again': False, 'found': [], 'suggested': None}
            again = None
        return {'waiting': doc, 'left': gone, 'back': again}

    def midpress(self):
        """MIDPRESS-1's clocks (America/New_York, UTC-5 in December): 23:58:30 local on a day three days before today (UTC)
        and two minutes later; the date typed that zone's tomorrow before midnight, its today after."""
        day = datetime.now(dt_timezone.utc).date() - timedelta(days=3)
        # 23:58:30 there is 04:58:30 UTC the next day (EST, UTC-5)
        before = (datetime.combine(day, datetime.min.time()) + timedelta(hours=23 + 5, minutes=58, seconds=30)).replace(tzinfo=dt_timezone.utc)
        typed = day + timedelta(days=1)
        runs = [{'press': press, 'before': int(before.timestamp() * 1000), 'after': int((before + timedelta(seconds=120)).timestamp() * 1000),
                 'typed': typed.strftime('%m/%d/%Y'), 'iso': typed.isoformat()} for press in ('mouse', 'touch', 'keys')]
        # D827 (A)'s control: the zone's today typed (its words written at the typing), Tab then Enter
        return runs + [{**runs[2], 'press': 'keystoday', 'typed': day.strftime('%m/%d/%Y'), 'iso': day.isoformat()}]

    def documents(self):
        unsure = [self.get(self.waiting('unsure', f'Reference F{n}.')) for n in range(FRESH)]
        busies = [self.get(self.waiting('busy', f'Reference G{n}.')) for n in range(2)]
        shapes = {shape: self.shape(shape, n) for n, shape in enumerate(SHAPES)}
        return {'waiting': unsure[0], 'fresh': unsure, 'fresh_busy': busies, 'shapes': shapes, 'midpress1': self.midpress(),
                'not_left_out': {key: value for key, value in bulk.NOT_LEFT_OUT_ANSWER.items()}}

    def test_d820_the_void_press_translation_told_from_staleness_and_bring_it_back_in_real_chromium(self):
        docs = self.documents()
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
        # the driver's run can outlast a member's idle limit (SESSION_IDLE_MEMBER_SECONDS, 15 minutes: its groups took 14 to
        # 16 under load, and every check below was then answered 401 'idle') - so the server's checks sign in again, as the
        # person would; what they judge is the page's own sends, never the session
        self.client = self.client_for(self.reviewer)
        groups = {}
        for item in (json.loads(line.split(' ', 1)[1]) for line in lines if line.startswith('RESULT ')):
            groups.setdefault(item['group'], []).append(item)
        self.assertEqual(sorted(groups), sorted(['midpress1', 'midpress2', 'visible', 'boxfixed', 'causes', 'clip', 'locales',
                                                 'cardacts', 'midpress3', 'lostmove', 'keys', 'tabs', 'placement']), 'a group of the driver\'s is missing')

        def taken(item, what):
            answer = self.post(item)
            self.assertEqual(answer['outcome'], 'started', f'{what}: this server refused the page\'s own send: {answer}')
            self.assertEqual(models.Encounter.objects.get(pk=item['id']).user_values['service_date'], item['service_date'])

        # --- Q1 (2) MIDPRESS-1 -------------------------------------------------------------------------------------
        self.assertEqual(sorted(item['press'] for item in groups['midpress1']), ['keys', 'keystoday', 'mouse', 'touch'])
        for item in groups['midpress1']:
            with self.subTest(group='midpress1', press=item['press']):
                self.assertEqual(item['errors'], [])
                if item['press'] == 'keystoday':  # the control: its words written at the typing, before the keydown
                    self.assertEqual(item['label'], named(item['iso']), f'control: today not named: {item}')
                    self.assertEqual([sent['service_date'] for sent in item['first']], [item['iso']],
                                     f'control: Tab then Enter did not send on its first press: {item}')
                    taken(item['first'][0], 'midpress1 keystoday')
                    continue
                self.assertEqual(item['label'], 'Code it', f'control: the person\'s tomorrow named before midnight: {item}')
                self.assertEqual(item['first'], [], f'B3: the press sent a date Code it did not name when it began: {item}')
                self.assertGreaterEqual(item['clicks'], 1, 'the click never arrived on Code it')
                self.assertEqual((item['named'], item['said'], item['focus']), (named(item['iso']), stale(item['iso']), 'needDate'), item)
                self.assertEqual([(sent['service_date'], sent['press']['text']) for sent in item['next']], [(item['iso'], named(item['iso']))], item)
                taken(item['next'][0], f"midpress1 {item['press']}")

        # --- Q1 (2) MIDPRESS-3, C4: the void press said under a translator's element inside Code it ----------------
        self.assertEqual(sorted(item['press'] for item in groups['midpress3']), ['mouse', 'touch'])
        for item in groups['midpress3']:
            with self.subTest(group='midpress3', press=item['press']):
                self.assertEqual(item['errors'], [])
                self.assertGreater(item['inside'], 0, f'control: the translator put nothing inside Code it: {item}')
                self.assertEqual(item['downOn'], ['needCode'], f'the press met the translator\'s element, not Code it: {item}')
                self.assertGreaterEqual(item['clicks'], 1, f'C4: the press was swallowed unsaid: {item}')
                self.assertEqual(item['first'], [], f'B3: the press sent a date Code it did not name when it began: {item}')
                self.assertIn(item['said'], (LOST, f'[es] {LOST}'), item)  # restated for D827 (A): no words written at the press
                self.assertEqual(item['next'], [], f'a send while Code it\'s words were the translator\'s: {item}')
                self.assertIn(item['saidNext'], (LOST, f'[es] {LOST}'), item)

        # --- Q1 (2) MIDPRESS-2 -------------------------------------------------------------------------------------
        self.assertEqual(len(groups['midpress2']), 12)
        for item in groups['midpress2']:
            with self.subTest(group='midpress2', mode=item['mode'], delay=item['delay'], edit=item['edit']):
                self.assertEqual(item['errors'], [])
                self.assertTrue(item['clickArrived'], f'the click was lost under the translator: {item}')
                for sent in item['sent']:
                    self.assertEqual(sorted(set(item['datesAtDown'])), [sent['service_date']],
                                     f'B1: sent a date while Code it showed another at the pointerdown: {item}')
                    taken(sent, 'midpress2')
                if not item['sent']:
                    self.assertIn(item['said'], (LOST, f'[es] {LOST}', stale('2026-11-16')), item)
        self.assertTrue(any(not item['sent'] and LOST in (item['said'] or '') for item in groups['midpress2']), 'no run met the translation sentence')
        self.assertTrue(any(item['sent'] for item in groups['midpress2']), 'control: no run sent inside a translator\'s delay')

        # --- Q1 (5) VISIBLE-WORDS, BOX-FIXED ---------------------------------------------------------------------
        self.assertEqual(len(groups['visible']), 8)
        for item in groups['visible']:
            with self.subTest(group='visible', honour=item['honour'], delay=item['delay'], path=item['path']):
                self.assertEqual(item['errors'], [])
                for sent in item['sent']:
                    self.assertEqual(sorted(set(item['datesAtDown'])), [sent['service_date']],
                                     f'B2: a send taken while words inside Code it named another date: {item}')
                    taken(sent, 'visible')
        self.assertEqual(len(groups['boxfixed']), 3)
        for item in groups['boxfixed']:
            with self.subTest(group='boxfixed', size=item['size'], font=item['font']):
                self.assertEqual(item['errors'], [])
                self.assertGreater(item['translated'], 0, 'control: nothing of the card was translated')
                # its size: the text above it, translated, may move the card down (a class the room cannot see - REPAIR-17b
                # L21, as brief 7's breakers measured on a82dd90f0), never Code it's own box
                for key in ('width', 'height'):
                    self.assertAlmostEqual(item['before'][key], item['after'][key], delta=0.5, msg=f'Code it\'s box changed under the translator: {item}')
                self.assertNotIn('code', item['hits'], f'a press at Don\'t code it\'s former place lands on Code it: {item}')

        # --- Q1 (3) PAGE-CAUSES ------------------------------------------------------------------------------------
        self.assertEqual(len(groups['causes']), 6)
        for item in groups['causes']:
            with self.subTest(group='causes', cause=item['cause'], size=item['size'], font=item['font']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(item['sent'], [], f'a send at a cause that sends nothing: {item}')
                if item['cause'] in ('midnight', 'unheard fill'):
                    self.assertTrue(item['said'].startswith('Code it now names '), item)
                    self.assertNotRegex(item['said'], r'(?i)reload|translation')
                else:  # (the simulated translator translates the sentence too - it is the person's to read)
                    self.assertIn(item['said'], (LOST, f'[es] {LOST}'), item)
                    self.assertTrue(item['room']['lost'], item)
                    # restated for D827 (E): the room fixed at the press - the page's own sentence never scrolls in it
                    self.assertLessEqual(item['room']['english'], item['room']['client'] + 1, f'the translation sentence does not fit its room: {item}')

        # --- (E) LOSTMOVE, R18-PAGEMERGE-1 (repair 18): Download original moves at most once ---------------------------
        self.assertEqual(len(groups['lostmove']), 7)
        for item in groups['lostmove']:
            with self.subTest(group='lostmove', size=item['size'], font=item['font'], lang=item['lang']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(item['sent'], 0, f'a send under a translator that ignores the marker: {item}')
                self.assertTrue(item['status']['lost'], f'the translation sentence not said: {item}')
                self.assertIsNotNone(item['moves'], f'no Download original below the card: {item}')
                self.assertGreater(item['moves'][0], 0, f'control: the room was not given at the press: {item}')
                self.assertAlmostEqual(item['moves'][1], 0, delta=0.5, msg=f'Download original moved again as the translator\'s words landed: {item}')
                if item['lang'] != 'en':
                    self.assertTrue(item['status']['translated'], f'control: the translator left the status place alone: {item}')
        self.assertTrue(any(item['status']['scroll'] > item['status']['client'] + 1 for item in groups['lostmove']),
                        'control: no translated sentence outgrew its room - the group is vacuous')
        # repair 19 (the lead's D836 (C), R19-PAGEMERGE-4): its way-on words reachable by the keyboard and heard whole
        for item in groups['lostmove']:
            with self.subTest(group='lostmove', size=item['size'], font=item['font'], lang=item['lang'], what='keys, heard'):
                self.assertTrue(item['keys']['reached'], f'Tab from Code it never reaches the translation sentence: {item["keys"]}')
                self.assertTrue(item['keys']['end'], f'the keys do not scroll the room to its last line: {item["keys"]}')
                self.assertEqual((item['heard']['role'], item['heard']['ignored']), ('status', False), item['heard'])
                way_on = 'erneut auf „Code it“.' if item['lang'] != 'en' else 'then press Code it again.'
                self.assertTrue(item['heard']['text'].endswith(way_on), f'a screen reader does not hear the way on: {item["heard"]}')
        self.assertTrue(any(item['keys']['top'] > 0 for item in groups['lostmove']), 'control: no room was scrolled by the keys - vacuous')

        # --- Q1 (5) CLIP, LOCALES, CARD-ACTS ----------------------------------------------------------------------
        self.assertEqual(len(groups['clip']), 12)
        for item in groups['clip']:
            with self.subTest(group='clip', size=item['size'], font=item['font'], variant=item['variant']):
                self.assertEqual(item['errors'], [])
                sw, cw, sh, ch = item['measure']['scroll']
                self.assertLessEqual(sw, cw + 1, f'Code it clipped across: {item}')
                self.assertLessEqual(sh, ch + 1, f'Code it clipped down: {item}')
                self.assertTrue(item['measure']['inside'] and not item['measure']['clipped'], f'Code it\'s words outside it: {item}')
        self.assertEqual(sorted(item['locale'] for item in groups['locales']), ['ar', 'en-GB', 'en-US', 'es', 'ja'])
        for item in groups['locales']:
            with self.subTest(group='locales', locale=item['locale']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(item['named'], 'Code it for Nov 14, 2026')
                self.assertEqual([(sent['service_date'], sent['press']['text']) for sent in item['sent']], [('2026-11-14', 'Code it for Nov 14, 2026')])
                taken(item['sent'][0], f"locale {item['locale']}")
        for item in groups['cardacts']:
            with self.subTest(group='cardacts', act=item['act'], translator=item['translator']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(len(item['sent']), 1, item)
                answer = self.post(item['sent'][0])
                self.assertEqual(answer['outcome'], 'left_out' if item['act'] == 'skip' else 'reading', answer)
                row = models.AuditEvent.objects.filter(encounter_id=item['sent'][0]['id'], event='encounter.left_out' if item['act'] == 'skip'
                                                       else 'bulk.date_read_again').latest('created_at').data
                self.assertFalse(re.search(r'\d{4}-\d{2}-\d{2}|Code it|code it|Read again', json.dumps(row)), row)

        # --- Q2 KEYBOARD AND SCREEN READER, REFUSAL WORDS -----------------------------------------------------------
        self.assertEqual(len(groups['keys']), 8)
        for item in groups['keys']:
            with self.subTest(group='keys', device=item['device'], path=item['path']):
                self.assertEqual(item['errors'], [])
                self.assertFalse(item['focus']['control'], f'the focus after the redraw is on a control: {item}')
                if 'Bring it back' in item['path']:
                    self.assertEqual(item['acts'], ['back'], f'held or activated Bring it back sent more: {item}')
                    self.assertEqual((item['card']['box'], item['card']['pressed'], item['card']['code']), ('', 0, 'Code it'),
                                     f'the card drawn after Bring it back was filled: {item}')
                    self.assertEqual(item['named'], 1, 'Bring it back is not named by its words')
                    self.assertEqual(item['card']['status'], 'Brought back: it waits for its date of service.', 'its outcome not said')
                    if item['path'].startswith('a screen reader'):
                        self.assertEqual(item['events'], ['click'])
                else:
                    self.assertEqual(item['acts'], ['skip'], f'a held key on Don\'t code it brought the file back: {item}')
        for item in groups['tabs']:
            with self.subTest(group='tabs', device=item['device']):
                self.assertEqual(item['errors'], [])
                self.assertEqual(item['acts'], ['back', 'back'])
                self.assertEqual(item['second']['status'], NOT_LEFT_OUT, item)
                self.assertNotRegex(item['second']['status'], r'not waiting|no longer waits')
                self.assertEqual(item['second']['box'], '')
        # this server's own answers to the two tabs' presses, in order: brought back, then refused in its own words
        left = docs['shapes']['unsure']['left']
        enc = self.waiting('unsure', 'Reference T.')
        self.post({'id': str(enc.pk), 'leave_out': True, 'press': {**PRESS, 'text': "Don't code it"}, 'seen': self.get(enc)['date_read']})
        seen = self.get(enc)['date_read']
        first, second = groups['tabs'][0]['items'][:2]
        answers = [self.post({**item, 'id': str(enc.pk), 'seen': seen}) for item in (first, second)]
        self.assertEqual([answers[0]['outcome'], answers[1].get('reason'), answers[1].get('error')], ['brought_back', 'not_left_out', NOT_LEFT_OUT])
        self.assertTrue(left['state'] == bulk.LEFT_OUT)

        # --- Q2 PLACEMENT ---------------------------------------------------------------------------------------------
        self.assertEqual(len(groups['placement']), len(WIDTHS) * len(FONTS) * len(SHAPES))
        samples = {}
        for item in groups['placement']:
            with self.subTest(group='placement', shape=item['shape'], size=item['size'], font=item['font']):
                self.assertEqual(item['errors'], [])
                self.assertTrue(item['done'], item)
                self.assertEqual(item['acts1'], ['skip'], f'a slow double tap on Don\'t code it sent more than the leave-out: {item}')
                self.assertEqual(item['stand1'], [], f'Bring it back stands within reach of where another kind stood: {item}')
                if item['shape'] == 'closed':
                    self.assertEqual(item['back'], [], f'a closed practice\'s left-out page draws Bring it back: {item}')
                    continue
                self.assertEqual(len(item['back']), 1, item)
                self.assertTrue(item['order'] and item['order']['roomFirst'] and item['order']['below'], f'Bring it back is not drawn below the room: {item}')
                self.assertEqual(item['acts2'], ['skip', 'back'], f'a slow double tap on Bring it back sent or filled more: {item}')
                self.assertEqual(item['stand2'], [], f'the card drawn after Bring it back stands within reach of where it stood: {item}')
                self.assertEqual((item['card']['box'], item['card']['pressed'], item['card']['code']), ('', 0, 'Code it'),
                                 f'the card drawn after Bring it back is filled: {item}')
                samples.setdefault(item['shape'], item)
        self.assertTrue(any((item.get('order') or {}).get('room', 0) > 0 for item in groups['placement']), 'no room grew: the sweep is vacuous')
        # the page's own presses of both acts, sent on to this server for a document of each shape: taken, each row its
        # press's numbers
        self.assertEqual(sorted(samples), sorted(set(SHAPES) - {'closed'}))
        for shape, item in samples.items():
            with self.subTest(group='placement sends', shape=shape):
                enc = self.waiting(shape, f'Reference S {shape}.')
                page_skip = next(sent for sent in item['sends'] if sent.get('leave_out'))
                page_back = next(sent for sent in item['sends'] if sent.get('bring_back'))
                self.assertEqual(self.post({**page_skip, 'id': str(enc.pk), 'seen': self.get(enc)['date_read']})['outcome'], 'left_out')
                self.assertEqual(self.post({**page_back, 'id': str(enc.pk), 'seen': self.get(enc)['date_read']})['outcome'], 'brought_back')
                row = models.AuditEvent.objects.filter(encounter=enc, event='encounter.brought_back').latest('created_at').data
                self.assertEqual(row.get('drawn'), page_back['press']['drawn'])
                self.assertIsInstance(row.get('since_left_out_ms'), int)

