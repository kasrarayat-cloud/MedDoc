"""The bulk upload's page, and its "Needs your date" card on a document's own page, in real Chromium: the lead's D626 (A)
- nothing but the person's own act changes the page's layout - and his D629 rules (10) and (11), on what his D630 left
(the page uploads, shows each file's progress and offers Stop; a date the readings could not settle is given on its
document's own page). tests/frontend/bulk_layout_browser.cjs drives the real page (the dev preview server's shell,
app.js, billing.js, bulk.js and bulk.css; the bulk routes answered by the driver; the page's timers on Playwright's
clock):
  LAYOUT - every read the page can meet after the person's acts, with the longest names, counts and sentences: no
control, row, card, place or the foot moves, is drawn or is taken away, the page never scrolls, and nothing is wider
than the screen (REFUTE-8's R8-PAGE-1: a going batch's words, of one line, made the view's grid column wider than a
phone; R8-PAGE-3: a file's state was cut to one line) - a batch of the person's still read or coded and then finished
among them (the owner's D636: uploading out of use and back, one fixed sentence in the status place's news line). At 320, 360, 390 and 430 px (touch), 1280x800, and 1280x800 at
300% and 400% zoom.
  IN SIGHT - at 320x568, 390x844 and 1280x800, and on short screens (REFUTE-9's R9-PAGE-2: a phone sideways, 844x390;
1280x800 at 200% and 300%, 640x400 and 427x267) every sentence the page can write in each place (an act's outcome, a
read's news, a file's state, a going batch's counts, the files that need a date) is seen whole: none scrolls within,
clips or cuts its words, a place a read writes keeps its size, and the act's outcome stays on the screen at every size -
the news too but on a screen 300 px tall or less, the count but on a screen short and narrow (R8-PAGE-2: an act's
outcome was hidden below a read's news in a place of a fixed height; R9-PAGE-2: on a screen 480 px tall or less the foot
fell to the view's end). An act's outcome is in sight where it is said - Upload pressed before the
attestation, the batch's Stop refused by a busy server - and the files not taken are named with why, first after the
view's heading (in sight once chosen at 390x844 and 1280x800; on a smaller or shorter screen the shell's bar, the
heading and the foot fill the first screen), and kept through the upload (R9-PAGE-1).
  CARD - the document page of a waiting document as this server serves it (its JSON read here, through the API): its
card is no wider than the screen at every width and zoom, each of its sentences is seen whole, and its act refused
moves nothing but its own words. And a file held for a paused reading (the page polls it), as served, whose reading
resumes while a date is typed in part in its card with the keyboard: the poll that reads it as being read takes nothing
away and moves nothing - the card's element, the date typed and the focus stay - the keys typed after it complete the
date typed, which is the one sent, and a press meets the server's own answer. CARDSTILL (the lead's D643, D626's rule on
the card): that page holding its card, every read that is not the person's act (polls, the tab's return, a new build)
and an answer that did not come in time move no box of the review heading or column, never draw the card anew, keep
the typed date and the focus, and say what changed in the card's own place - at the layout sweep's sizes and at the
widths where the heading's badge wrapped (REFUTE-10's R10-CARD-2: the card moved 27 px; R10-CARD-1: a late answer's
read took the card away under the typing) (my attack's R8A-1: the card was taken away
under the typing; REFUTE-9's R9-CARD-1: taken out and put back, the date field began again at its month, and 12/01/2026
typed across the poll was sent as 2026-02-01).
  Repair 11 (the lead's D652; REFUTE-11): rule (1) - no Stop, Resume or Retry of the page beside the card, at the card's
first draw, after its poll and at every CARDSTILL step; CARDROUTE - Code it pressed, its answer slow, the person away to
the documents list and back: the card drawn anew is out of use and says the act, a press on it sends nothing, the answer
is said there, one act sent (R11-CARD-1). Rule (3) - CARRY, restated for the lead's D799 and D809: the box empty, Code it
sends nothing and says so; the suggestion picked, Code it refused as changed: the card drawn anew holds an empty box -
never the document's new suggestion, nor the pick of the read it no longer shows - and Code it sends nothing; a date
typed, refused as changed: the card drawn anew holds it as its first chip, "Your date", put back by one press, said
and named on Code it, then sent (R11S-2). MINFONT - CARDSTILL and the
page's layout run under Chrome's minimum font size of 16 px, and of 18 px where a sentence's lines hold (the full Chromium
build): nothing moves (R11-CARD-2).
GATEFOCUS - files chosen with the focus on the chooser while another batch runs: the focus on the chooser's heading
(R11-PAGE-2). DROPZONE - the drop zone out of use looks as at rest under the pointer and a file drag (R11-PAGE-4).
CARDAWAY (my attack on repair 11, R11A-1) - a card's answer landing while the person types in another document's card
draws nothing there.

It is skipped where node or Playwright is not installed, the reason beginning 'no Playwright at' (as
tests/test_session_news.py's). CPT_STUDIO_PREVIEW_PORT names the preview's port, else the system gives one. Synthetic
data only; nothing beyond 127.0.0.1."""
from __future__ import annotations

import ast
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from studio import api, bulk, intake, jobs, models
from tests.support import bulk as b
from tests.test_bulk_flow import BulkCase

ROOT = Path(settings.BASE_DIR)
DRIVER = ROOT / 'tests' / 'frontend' / 'bulk_layout_browser.cjs'
STEPS = 17  # the reads each layout run meets (the driver's own list): two since the owner's D636 (a batch runs, then not)
LAYOUT = ['320x568x1', '360x740x1', '390x844x1', '430x932x1', '1280x800x1', '427x267x3', '320x200x4']
SIGHT = ['320x568x1', '390x844x1', '1280x800x1', '844x390x1', '640x400x2', '427x267x3']
# what the page names of the files the sight run chooses that the batch does not take (R9-PAGE-1)
NOT_TAKEN = ['visit-4.docx: Not a PDF: upload a Word or text file on its own, with its date of service.',
             'visit-5.pdf: The file is empty.']
CARDSTILL = LAYOUT + ['505x800x1', '720x800x1', '810x800x1', '1000x800x1', '1090x800x1']
# repair 11's runs (the driver's own lists)
CARDROUTE = ['1280x800x1', '390x844x1', '320x568x1']
CARRY = ['1280x800x1', '390x844x1']
# R11-CARD-2: at 16 px everywhere; at 18 px where a sentence's lines hold (one more line than its room at the phone
# widths - the card's news at 320 px, a file's longest refusal at 390 px: REFUTE-9's R9-PAGE-3 class, in REPAIR-11.md)
MINFONT = [(16, size) for size in ('320x568x1', '390x844x1', '1090x800x1', '1280x800x1')] + [
    (18, size) for size in ('390x844x1', '1090x800x1', '1280x800x1')]
MINLAYOUT = [(16, '390x844x1'), (16, '1280x800x1'), (18, '1280x800x1')]
GATEFOCUS = ['1280x800x1', '390x844x1', '427x267x3']
DROPZONE = ['1280x800x1', '427x267x3']
CARDAWAY = ['1280x800x1', '390x844x1']  # my attack on repair 11, R11A-1
# the lead's D809 (3), my attack on repair 16: the waiting card's geometry frozen on a pick, by minimum font
PICKGEO = [(font, size) for font in (0, 16, 18) for size in ('360x740x1', '390x844x1', '430x932x1', '1024x768x1', '1280x800x1')]
PICKGEO_STEPS = {'the suggestion picked': 'Code it for Sep 12, 2026', 'a reading\'s date picked': 'Code it for Sep 15, 2026',
                 'a whole date typed': 'Code it for May 28, 2026'}
# each read's step, and what the card's own place says after it (the sentences written out)
CHANGED = 'It has changed since this card was drawn: reload to see it.'
CARDSTILL_NEWS = {'the reading resumed': CHANGED, 'coded elsewhere': CHANGED, 'held again': '',
                  'the server not answering': 'Whether it has changed could not be checked just now.',
                  'held still': '', 'not available': CHANGED,  # R10A-1: a 404 is no server unreached
                  'the reading resumed again': CHANGED, 'stopped in another tab': CHANGED,
                  'the tab back, the server not answering': CHANGED,  # R10A-1: what is said stands, no toast
                  'the tab back, the readings ended unsure': CHANGED,
                  'the tab back, a new build': 'CPT Studio was updated: reload the page.'}
CODING = 'Coding it\u2026'  # the card's words while Code it is sent (bulk.js ACTS.code.sending)
LATE_CODE = ('The server did not answer within 45 seconds, so whether it is coded is not known. It is read again: check it '
             'before you act again.')
# a reading's words with no place to break, the longest a card shows: its quote and its readings' picks
LONG_QUOTE = 'Date-of-Service:09/12/2026-signed-electronically-by-the-attending-physician-of-record-at-the-main-campus'


def refusals() -> list:
    """Every sentence the server can answer a batch's file with when it refuses that file on its own - each one a file's
    row shows whole (the page's own few words stand for a refusal that stops the batch, and for a file the practice
    already holds): read from the code itself - studio.api's upload and the helpers it calls (an ApiError of 400, 404,
    409 or 413 that names no bulk stop), studio.intake's and studio.storage's every ValidationError and upload key
    refusal. A sentence a module holds as a name is read from the module; an f-string is made with the settings."""
    out = set()
    modules = {'api': (api, {'encounters', '_batch_membership', '_service_date', '_insurance', '_client_key', '_storable',
                             '_clean_title', '_require_reviewer'}), 'intake': (intake, None), 'storage': (None, None)}
    for name, (module, functions) in modules.items():
        tree = ast.parse((ROOT / 'studio' / f'{name}.py').read_text(encoding='utf-8'))
        tops = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name in functions] if functions else [tree]
        for top in tops:
            for node in ast.walk(top):
                if not isinstance(node, ast.Call):
                    continue
                called = getattr(node.func, 'id', getattr(node.func, 'attr', ''))
                if called == 'ApiError':
                    status = node.args[0].value if node.args and isinstance(node.args[0], ast.Constant) else None
                    if status not in (400, 404, 409, 413) or len(node.args) < 2 or any(word.arg == 'bulk' for word in node.keywords):
                        continue
                    said = node.args[1]
                elif called in ('ValidationError', 'UploadKeyRefused') and node.args:
                    said = node.args[0]
                else:
                    continue
                try:
                    value = eval(compile(ast.Expression(said), name, 'eval'),  # noqa: S307 - the module's own words
                                 {'settings': settings, 'bulk': bulk, **vars(module or intake)})
                except Exception:  # an expression of a run's values (str(exc), a join): its words are the others'
                    continue
                if isinstance(value, str) and value:
                    out.add(value)
    return sorted(out)


def checked(sent):
    """What the card sent, each date's press record held to its rule - Code it naming the date, the date entered the box
    in the draw it was sent from (the lead's D813 (4)) - and then left out, so the claims below compare what they always
    compared."""
    out = []
    for items in sent:
        rows = []
        for item in items:
            item = dict(item)
            if 'service_date' in item:
                press = item.pop('press', None)
                assert press and press['entered'] == press['drawn'] and press['text'] == b.code_words(item['service_date']), \
                    f'a date sent without a checkable record of its press: {press}'
            rows.append(item)
        out.append(rows)
    return out


def _playwright() -> str:
    return os.environ.get('CPT_VERIFY_PLAYWRIGHT') or '/opt/meddoc-pro/node_modules/playwright'  # as ops/walk.cjs reads it


def _port() -> int:
    if os.environ.get('CPT_STUDIO_PREVIEW_PORT'):
        return int(os.environ['CPT_STUDIO_PREVIEW_PORT'])
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


class BulkLayoutBrowserTests(BulkCase):
    """D626 (A), D629 (10) and (11), swept in real Chromium on the page and the document's card (D630)."""

    def setUp(self):
        super().setUp()
        if shutil.which('node') is None:
            self.skipTest('no Playwright at any path: node is not installed')
        if not (Path(_playwright()) / 'package.json').exists():
            self.skipTest(f'no Playwright at {_playwright()}')

    def waiting_document(self) -> dict:
        """A document of a batch whose readings could not settle its date, as GET /api/encounters/<id> serves it to a
        reviewer: the referee's pick, the readings' own dates - each with words that have no place to break."""
        enc = self.uploaded(name='synthetic-card.pdf')
        models.Job.objects.filter(encounter=enc).update(state=models.Job.CANCELLED)  # no worker here: its read set aside
        values = dict(enc.user_values)
        values[bulk.DATE_READ_KEY] = {
            'source': None, 'reason': 'unsure', 'at': timezone.now().isoformat(timespec='seconds'),
            'suggested': {'date': '2026-09-12', 'quote': LONG_QUOTE, 'page': 1, 'read': 'c',
                          'why': 'The visit line names it, and the other reading gave a follow-up appointment.'},
            'found': [{'date': '2026-07-11', 'quote': LONG_QUOTE.replace('09/12', '07/11'), 'read': 'a'},
                      {'date': '2026-08-01', 'quote': LONG_QUOTE.replace('09/12', '08/01'), 'read': 'b',
                       'event': 'a follow-up appointment', 'this_encounter': False}]}
        models.Encounter.objects.filter(pk=enc.pk).update(state=bulk.NEEDS_DATE, user_values=values)
        self.assertFalse(jobs.practice_closed(enc.workspace_id))
        doc = self.client.get(f'/api/encounters/{enc.pk}').json()
        self.assertEqual((doc['state'], doc['permissions']['can_review'], doc['date_read']['reason']), ('needs_date', True, 'unsure'))
        self.assertEqual(doc['date_read']['suggested']['quote'], LONG_QUOTE)
        return doc

    def held_pair(self) -> dict:
        """A batch's file held for a paused reading, as GET /api/encounters/<id> serves it (the page polls it: busy), the
        same file once its reading resumed (being read), and the server's sentence for a date given to a file that waits
        no more."""
        enc = self.uploaded(b.note('HELD NOTE (synthetic)', 'Seen in clinic.'), name='synthetic-held.pdf')  # bytes of its own
        models.Job.objects.filter(encounter=enc).update(state=models.Job.CANCELLED)
        values = dict(enc.user_values)
        values[bulk.DATE_READ_KEY] = {'source': None, 'reason': 'hold', 'at': timezone.now().isoformat(timespec='seconds'),
                                      'suggested': None, 'found': []}
        models.Encounter.objects.filter(pk=enc.pk).update(state=bulk.NEEDS_DATE, user_values=values)
        held = self.client.get(f'/api/encounters/{enc.pk}').json()
        self.assertEqual((held['state'], held['date_read']['reason'], held['progress']['busy']), ('needs_date', 'hold', True))
        models.Encounter.objects.filter(pk=enc.pk).update(state=bulk.READING)  # the hold released: its reading resumed
        reading = self.client.get(f'/api/encounters/{enc.pk}').json()
        self.assertEqual((reading['state'], reading['progress']['busy']), (bulk.READING, True))
        # repair 10's CARDSTILL: the same file stopped in another tab, its readings ended unsure, then its date given
        # elsewhere through the real confirm - each as served
        values[bulk.DATE_READ_KEY] = {**values[bulk.DATE_READ_KEY], 'reason': 'stopped'}
        models.Encounter.objects.filter(pk=enc.pk).update(state=bulk.NEEDS_DATE, stopped_at=timezone.now(), user_values=values)
        stopped = self.client.get(f'/api/encounters/{enc.pk}').json()
        # repair 11's CARRY: the readings first ended unsure with an older suggestion, then another tab's Read again ended
        # with the one below
        values[bulk.DATE_READ_KEY] = {**values[bulk.DATE_READ_KEY], 'reason': 'unsure', 'found': [
            {'date': '2026-09-15', 'quote': 'Seen 09/15/2026', 'read': 'a'}], 'suggested': {
            'date': '2026-09-12', 'quote': 'DOS 09/12/2026', 'page': 1, 'read': 'c', 'why': 'The visit line names it.'}}
        models.Encounter.objects.filter(pk=enc.pk).update(state=bulk.NEEDS_DATE, stopped_at=None, user_values=values)
        unsure_old = self.client.get(f'/api/encounters/{enc.pk}').json()
        values[bulk.DATE_READ_KEY] = {**values[bulk.DATE_READ_KEY], 'reason': 'unsure', 'found': [
            {'date': '2026-09-15', 'quote': 'Seen 09/15/2026', 'read': 'a'}], 'suggested': {
            'date': '2026-09-16', 'quote': 'DOS 09/16/2026', 'page': 1, 'read': 'c', 'why': 'The visit line names it.'}}
        models.Encounter.objects.filter(pk=enc.pk).update(state=bulk.NEEDS_DATE, stopped_at=None, user_values=values)
        unsure = self.client.get(f'/api/encounters/{enc.pk}').json()
        self.assertEqual((stopped['date_read']['reason'], unsure['date_read']['reason']), ('stopped', 'unsure'))
        self.assertEqual((unsure_old['date_read']['suggested']['date'], unsure['date_read']['suggested']['date']),
                         ('2026-09-12', '2026-09-16'))
        given = self.client.post('/api/bulk/dates', data=json.dumps({'items': [b.pressed({'id': str(enc.pk), 'service_date': '2026-09-16'})]}),
                                 content_type='application/json').json()  # as the card sends it (the lead's D813 (4))
        self.assertEqual(given['results'][0]['outcome'], 'started')
        coded = self.client.get(f'/api/encounters/{enc.pk}').json()
        self.assertEqual((coded['state'], coded['progress']['busy']), ('processing', True))
        # my attack on repair 11 (R11A-1): another file of the batch, waiting for its date, as served
        second = self.uploaded(b.note('OTHER NOTE (synthetic)', 'Seen in clinic.'), name='synthetic-other.pdf')
        models.Job.objects.filter(encounter=second).update(state=models.Job.CANCELLED)
        others = dict(second.user_values)
        others[bulk.DATE_READ_KEY] = {'source': None, 'reason': 'unsure', 'at': timezone.now().isoformat(timespec='seconds'),
                                      'suggested': {'date': '2026-09-14', 'quote': 'DOS 09/14/2026', 'page': 1, 'read': 'c',
                                                    'why': 'The visit line names it.'}, 'found': []}
        models.Encounter.objects.filter(pk=second.pk).update(state=bulk.NEEDS_DATE, user_values=others)
        other = self.client.get(f'/api/encounters/{second.pk}').json()
        self.assertEqual((other['state'], other['date_read']['reason']), ('needs_date', 'unsure'))
        return {'held': held, 'reading': reading, 'stopped': stopped, 'unsure': unsure, 'coded': coded,
                'not_waiting': bulk.ERRORS['not_waiting'], 'unsure_old': unsure_old, 'changed': bulk.ERRORS['changed'],
                'other': other}

    def test_no_read_moves_anything_every_word_is_in_sight_and_the_card_fits(self):
        doc = self.waiting_document()
        pair = self.held_pair()
        port = _port()
        server = subprocess.Popen(['node', str(ROOT / 'ops' / 'dev_preview_server.cjs'), f'--port={port}'], cwd=ROOT,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as card:
            json.dump(doc, card)
        said = refusals()
        self.assertIn(intake.KEY_OTHER_DOCUMENT, said)
        self.assertIn(bulk.REFUSED_TEXT, said)
        self.assertIn('The file is named .pdf but is not a PDF document.', said)
        self.assertNotIn(bulk.BATCH_PERSON_TEXT, said, 'a refusal that stops the batch (its rows say the page\'s own words)')
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as words:
            json.dump(said, words)
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as held:
            json.dump(pair, held)
        try:
            for _ in range(100):  # the preview answers once it listens
                try:
                    with socket.create_connection(('127.0.0.1', port), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.1)
            done = subprocess.run(['node', str(DRIVER), f'http://127.0.0.1:{port}', card.name, words.name, held.name], cwd=ROOT,
                                  capture_output=True, text=True, timeout=1200, check=False)
        finally:
            server.terminate()
            server.wait(timeout=10)
            os.unlink(card.name)
            os.unlink(words.name)
            os.unlink(held.name)
        lines = done.stdout.splitlines()
        self.assertIn('DONE', lines, done.stdout[-3000:] + done.stderr[-3000:])
        results = [json.loads(line.split(' ', 1)[1]) for line in lines if line.startswith('RESULT ')]
        runs = {run: [result for result in results if result['run'] == run] for run in (
            'layout', 'sight', 'card', 'cardstill', 'cardroute', 'carry', 'minfont', 'minlayout', 'gatefocus', 'dropzone',
            'cardaway', 'pickgeo')}
        self.assertEqual([result['viewport'] for result in runs['layout']], LAYOUT)
        self.assertEqual([result['viewport'] for result in runs['sight']], SIGHT)
        self.assertEqual([result['viewport'] for result in runs['card']], LAYOUT)
        self.assertEqual([result['viewport'] for result in runs['cardstill']], CARDSTILL)
        self.assertEqual([result['viewport'] for result in runs['cardroute']], CARDROUTE)
        self.assertEqual([result['viewport'] for result in runs['carry']], CARRY)
        self.assertEqual([(result['minimum'], result['viewport']) for result in runs['minfont']], MINFONT)
        self.assertEqual([(result['minimum'], result['viewport']) for result in runs['minlayout']], MINLAYOUT)
        self.assertEqual([result['viewport'] for result in runs['gatefocus']], GATEFOCUS)
        self.assertEqual([result['viewport'] for result in runs['dropzone']], DROPZONE)
        self.assertEqual([result['viewport'] for result in runs['cardaway']], CARDAWAY)
        self.assertEqual([(result['minimum'], result['viewport']) for result in runs['pickgeo']], PICKGEO)
        for result in runs['pickgeo']:
            with self.subTest(run='pickgeo', viewport=result['viewport'], minimum=result['minimum']):
                self.assertEqual(result['errors'], [])
                # D809 (3): a pick, another, a date typed - Code it names each, and no part of the card moves or grows
                self.assertEqual({step['step']: step['code'] for step in result['steps']}, PICKGEO_STEPS)
                self.assertEqual({step['step']: step['changes'] for step in result['steps'] if step['changes']}, {},
                                 f'the card moved on a pick at {result["viewport"]}, minimum font {result["minimum"]}')
        for result in runs['layout'] + runs['minlayout']:
            with self.subTest(run=result['run'], viewport=result['viewport'], minimum=result.get('minimum')):
                self.assertEqual(result['errors'], [])
                self.assertEqual(len(result['steps']), STEPS, [step['step'] for step in result['steps']])
                self.assertEqual({step['step']: step['changes'] for step in result['steps'] if step['changes']}, {},
                                 f'a read changed the page at {result["viewport"]}')
                self.assertEqual({step['step']: step['wide'] for step in result['steps'] if step['wide']}, {},
                                 f'something is wider than the screen at {result["viewport"]}')
        for result in runs['sight']:
            with self.subTest(run='sight', viewport=result['viewport']):
                # R9-PAGE-1: the files not taken named with why - in sight once chosen where the first screen holds
                # them - and kept
                self.assertEqual(result.get('missing', {}).get('names'), NOT_TAKEN, result.get('errors'))
                if result['viewport'] in ('390x844x1', '1280x800x1'):
                    self.assertTrue(result['missing']['inView'], result['missing'])
                self.assertEqual(result.get('kept'), NOT_TAKEN, 'the upload took the files not taken out of the page')
                self.assertEqual(result.get('uploaded'), '1 file uploaded. 2 files were not taken: each is listed with why.')
                # R9-PAGE-2: each act's outcome in sight where it is said, at every viewport
                for act in ('unattested', 'stopRefused'):
                    self.assertTrue(result.get(act, {}).get('inView'), f'{act} said out of sight: {result.get(act)}')
                # R10-PAGE-7: the drop zone inside its card, inset on both sides
                zone = result.get('zone') or {}
                self.assertTrue(zone.get('left', 0) > 0 and zone.get('right', 0) > 0, zone)
                self.assertEqual(result['errors'], [])
                self.assertGreaterEqual(result['checked'], 60)
                self.assertEqual(result['wrong'], [])
        for result in runs['card']:
            with self.subTest(run='card', viewport=result['viewport']):
                self.assertEqual(result['errors'], [])
                self.assertEqual(result['reads']['dates'], 1, 'the card\'s act was not sent once')
                self.assertGreaterEqual(result['checked'], 15)
                self.assertEqual(result['wrong'], [])
                # R8A-1: the held file's poll, once its reading resumed, took nothing away and moved nothing
                self.assertEqual({key: result['held'][key] for key in ('kept', 'focus', 'moved', 'said', 'state')},
                                 {'kept': True, 'focus': 'needDate', 'moved': [], 'said': True, 'state': True})
                self.assertGreaterEqual(result['held']['reads'], 1, 'the page never read the held file again')
                # R9-CARD-1: the keys typed across the poll make the date typed - in the box and sent
                self.assertEqual(result['held']['value'], '2026-12-01', 'the poll changed the date under the typing')
                # R10A-2: with what the card was drawn from - the held file as first read
                drawn = pair['held']['date_read']
                self.assertEqual(checked(result['held']['sent']), [[{'id': pair['held']['id'], 'service_date': '2026-12-01', 'chosen': 'typed',
                                                             'seen': drawn}]])
                # the lead's D652 (1) (R11-CARD-1): no act of the page beside the card - the held file's Stop with it (my
                # attack's R9A-1 pressed it there; the page draws it no more)
                self.assertEqual(result['held']['acts'], [], 'an act of the page drawn beside the card')
        for result in runs['cardstill'] + runs['minfont']:
            with self.subTest(run=result['run'], viewport=result['viewport'], minimum=result.get('minimum')):
                self.assertEqual(result['errors'], [])
                steps = {step['step']: step for step in result['steps']}
                self.assertEqual(list(steps), list(CARDSTILL_NEWS))
                # D643: every read that is not the person's act read, and moved, drew, took away or scrolled nothing
                self.assertEqual({name: (step['read'], step['changes'], step['same'], step['scrolled'])
                                  for name, step in steps.items() if (step['read'], step['changes'], step['same'],
                                                                      step['scrolled']) != (True, [], True, False)}, {})
                self.assertEqual({name: step['news'] for name, step in steps.items()}, CARDSTILL_NEWS)
                self.assertEqual([name for name, step in steps.items() if step['toast'] is not False], [], 'a toast over the card')
                self.assertEqual({name: step['acts'] for name, step in steps.items() if step['acts']}, {},
                                 'an act of the page drawn beside the card (D652 (1))')
                self.assertEqual({steps[name]['focus'] for name in list(CARDSTILL_NEWS)[:-1]}, {'needDate'})
                self.assertEqual(steps['the tab back, a new build']['notice'], True, 'the update notice drawn above the card')
                # the date typed across every read is the one in the box and the one sent
                self.assertEqual(result['typed'], '2026-12-01')
                late = result['late']
                self.assertEqual((late['read'], late['changes'], late['same'], late['status'], late['news']),
                                 (True, [], True, LATE_CODE, CHANGED))
                self.assertEqual(checked(late['sent']), [[{'id': pair['held']['id'], 'service_date': '2026-12-01', 'chosen': 'typed',
                                                  'seen': pair['held']['date_read']}]])
        sending = CODING
        for result in runs['cardroute']:
            with self.subTest(run='cardroute', viewport=result['viewport']):
                self.assertEqual(result['errors'], [])
                self.assertEqual({key: result['pressed'][key] for key in ('off', 'status')}, {'off': True, 'status': sending})
                back = result['back']
                # drawn anew (the route: the page's own draw), out of use, the act's words, no other act beside it
                self.assertEqual({key: back[key] for key in ('drawn', 'mark', 'off', 'status', 'acts')},
                                 {'drawn': True, 'mark': None, 'off': True, 'status': sending, 'acts': []},
                                 'the card drawn anew while its act went was in use (R11-CARD-1)')
                self.assertEqual(result['sentBefore'], 1, 'a second act was sent beside the first')
                self.assertEqual({key: result['answered'][key] for key in ('on', 'status')}, {'on': True, 'status': pair['not_waiting']})
                self.assertEqual(checked(result['sent']), [[{'id': pair['held']['id'], 'service_date': '2026-12-01', 'chosen': 'typed',
                                                    'seen': pair['held']['date_read']}]])
        for result in runs['carry']:
            with self.subTest(run='carry', viewport=result['viewport']):
                self.assertEqual(result['errors'], [])
                # D799, D809: the box empty, Code it sending nothing; the pick of a read the card no longer shows not
                # carried into the card drawn anew - its box empty again, and Code it sends nothing (R11S-2)
                self.assertEqual((result['first'], result['empty'], result['picked'], result['anew']['box'], result['anew']['own']),
                                 ('', {'sent': 0, 'focus': 'needDate'}, '2026-09-12', '', None),
                                 'a date the person never chose in the box, or a pick carried into the card drawn anew')
                self.assertEqual(checked(result['sent']), [
                    [{'id': pair['unsure_old']['id'], 'service_date': '2026-09-12', 'chosen': 'suggested',
                      'seen': pair['unsure_old']['date_read']}]])
                # D809 (1): typed, refused as changed - the card drawn anew holds it as its first chip, its box empty;
                # one press puts it back, said and named on Code it, and the next press sends it as the person's own
                typed = result['typed']
                self.assertEqual((typed['anew']['box'], typed['anew']['own'], typed['anew']['code']), ('', '2026-10-14', 'Code it'))
                # (restated for the lead's D813 (2): put back exactly as typed - the number pad's 10142026)
                self.assertEqual((typed['put']['box'], typed['put']['said'], typed['put']['code']),
                                 ('10142026', 'Date set to Oct 14, 2026.', 'Code it for Oct 14, 2026'))
                self.assertEqual(checked(typed['sent']), [
                    [{'id': pair['unsure_old']['id'], 'service_date': '2026-10-14', 'chosen': 'typed',
                      'seen': pair['unsure_old']['date_read']}],
                    [{'id': pair['unsure']['id'], 'service_date': '2026-10-14', 'chosen': 'own', 'seen': pair['unsure']['date_read']}]])
        for result in runs['gatefocus']:
            with self.subTest(run='gatefocus', viewport=result['viewport']):
                self.assertEqual(result['errors'], [])
                self.assertEqual(result['kept'], {'focus': 'bulkFiles', 'off': False}, 'control: kept in use under the focus')
                after = result['after']
                self.assertEqual((after['off'], len(after['named']), after['said']),
                                 (True, 2, '2 files were not taken: each is listed with why.'))
                self.assertEqual(after['focus'], 'H2#bulkChooseTitle', 'the focus left on the page\'s body (R11-PAGE-2)')
        for result in runs['dropzone']:
            with self.subTest(run='dropzone', viewport=result['viewport']):
                self.assertEqual(result['errors'], [])
                use, out = result['inUse'], result['outOfUse']
                # control: in use it lights up under the pointer and a drag - the measure sees both
                self.assertNotEqual(use['hover'][:2], use['rest'][:2])
                self.assertEqual((use['drag'][:2] != use['rest'][:2], use['drag'][3]), (True, True))
                # out of use: as at rest, under the pointer and a drag alike (R11-PAGE-4)
                self.assertEqual((out['hover'][:3], out['drag'][:3]), (out['rest'][:3], out['rest'][:3]),
                                 'the drop zone out of use lit up as in use')
                self.assertEqual(out['rest'][2], 'not-allowed')
        for result in runs['cardaway']:
            with self.subTest(run='cardaway', viewport=result['viewport']):
                # my attack on repair 11 (R11A-1): the first card's answer drew nothing under the other card's typing
                self.assertEqual(result['errors'], [])
                self.assertEqual((result['after'], result['reread']), ({'same': True, 'focus': 'needDate'}, 0),
                                 'a card\'s answer drew another document\'s page under the typing')
                self.assertEqual(result['value'], '2026-11-15', 'the date typed in the other card is not the one in its box')
                self.assertEqual(len(result['sent']), 1)
