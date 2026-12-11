"""The bulk upload's refutation 17 (the multi-lens workflow on 0a1f80fc2, repairs 16 and 16b: 15 CONFIRMED) and the lead's
D817 for repair 17. The server's share, each test failing on 0a1f80fc2 unless it says it pins what held there too:
  D817 (F), REFUTE-17's R17S-2: a turn the release's budget (HELD_LOOKS) cut short is the next tick's first - as studio.bulk
          and REPAIR-16 say - and so is one a hold standing again cut short, once it is released; no file is lost or read
          twice, and every practice is still reached within ceil(P / 4) ticks of P practices with held files (on
          0a1f80fc2 the next tick ordered the practices by their oldest held file again: a never-served practice whose
          file was older than the cut batch's rest went first, the cut batch left half-read);
  D817 (G), REFUTE-17's R17S-3: Don't code it and Read again carry the record of their press, as Code it does (the card's
          same record: the drawing it was pressed on, the drawing a date entered its box in, the time since the page's
          redraw and since a chip's fill, the input, the pointer, the repeat flag and the button's own words) - its shape
          held to press_shape (400 on another, nothing written) - and it is recorded on encounter.left_out and
          bulk.date_read_again: its numbers and fixed words, never a date nor the button's words; press_check judges a
          date's send alone and never refuses these; the console lists them with their numbers and still counts the
          refused date sends alone (on 0a1f80fc2 a record beside them was refused 400, and their rows held nothing of the
          press: the quiet time's evidence, D813, could not see a stray Don't code it).
The page's share - the room on every draw, a pressed suggestion never the person's, the record true to its press, Code
it's words under a page translation, a stale label sending nothing, the docs (D817 (A)-(E), (H)) - is tests/frontend/'s
and tests/test_room_browser.py's. Synthetic notes; DateCoder fakes only - no provider is called; a worker's stage runs only
where a test says so."""
import html
import json
import re
import uuid
from datetime import timedelta
from math import ceil
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.utils import timezone

from studio import bulk, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import operator as ops
from tests.test_bulk_refute3 import busy
from tests.test_bulk_refute11 import Case
from tests.test_bulk_refute16b import PressCase, record, TYPED
from tests.test_merge_r42_bulk import PLAIN_STATIC

Encounter, AuditEvent = models.Encounter, models.AuditEvent
ROOT = Path(settings.BASE_DIR)
LEFT_OUT, AGAIN, CHECK = 'encounter.left_out', 'bulk.date_read_again', 'bulk.date_send_refused'  # written out
NUMBERS = ('drawn', 'entered', 'since_redraw_ms', 'since_fill_ms', 'input', 'pointer', 'repeat')  # an audit row's press


def act(words, **changes):
    """The record a card's other act sends (D817 (G)): pressed on the card's second drawing 180 ms after the page drew it
    anew, by a touch, no date in its box, no chip's fill - and the button's own words."""
    return {'drawn': 2, 'entered': None, 'since_redraw_ms': 180, 'since_fill_ms': None, 'event': 'pointerup',
            'pointer': 'touch', 'repeat': False, 'text': words, **changes}


# --- D817 (F), R17S-2: the cut turn first ----------------------------------------------------------------------------

class CutTurnTests(Case):
    def setUp(self):
        super().setUp()
        bulk._held_cursor.clear()  # the release's memory is the worker's own: each test starts as a worker that just started
        self.asked, self.pause_at = [], set()

        def read_again(encounter, *args, **kwargs):  # the release's order alone: which file it asks, and when
            if encounter.pk in self.pause_at:  # a hold stands again as this file is read: refused, the tick ends
                self.pause_at.discard(encounter.pk)
                return {'outcome': 'refused', 'error': bulk.ERRORS['paused']}
            self.asked.append(encounter.pk)
            Encounter.objects.filter(pk=encounter.pk).update(state=bulk.READING)
            return {'outcome': 'reading'}
        patcher = mock.patch.object(bulk, 'read_again', side_effect=read_again)
        patcher.start()
        self.addCleanup(patcher.stop)

    def batch(self, ws, times):
        """One new reviewer's held batch in ``ws``, a file stored at each of ``times`` (as a hold leaves it): its pks, in
        ``times``' order."""
        person, batch = f.member(ws), str(uuid.uuid4())
        rows = Encounter.objects.bulk_create([
            Encounter(workspace=ws, title=f'Synthetic held {n}', created_by=person, state=bulk.NEEDS_DATE,
                      user_values={bulk.BATCH_KEY: batch, 'insurance': 'medicare',
                                   bulk.DATE_READ_KEY: {'source': None, 'reason': 'hold', 'found': [], 'suggested': None}})
            for n in range(len(times))])
        for row, at in zip(rows, times):
            Encounter.objects.filter(pk=row.pk).update(created_at=at)
        return [row.pk for row in rows]

    def tick(self):
        before = len(self.asked)
        bulk.read_held_again()
        return self.asked[before:]

    def shapes(self):
        """REFUTE-17's R17S-2 input: four practices A0-A3 each hold one reviewer's batch of 20, the oldest; practice D one
        reviewer's batch of 20 stored from 100 minutes ago a second apart; practice E one file stored 5 s after D's first."""
        now = timezone.now()
        practices = [self.ws, self.other_ws] + [f.workspace(f'Practice A{n} (synthetic)') for n in (2, 3)]
        a = [self.batch(ws, [now - timedelta(minutes=300, seconds=n)] * 20) for n, ws in enumerate(practices)]
        start = now - timedelta(minutes=100)
        d = self.batch(f.workspace('Practice D (synthetic)'), [start + timedelta(seconds=k) for k in range(20)])
        [e] = self.batch(f.workspace('Practice E (synthetic)'), [start + timedelta(seconds=5)])
        return a, d, e

    def test_r17s_2_a_turn_the_budget_cut_short_is_the_next_tick_s_first(self):
        a, d, e = self.shapes()
        first = self.tick()
        self.assertEqual(set(first), {pk for batch in a for pk in batch} | set(d[:15]),
                         'control: tick 1 reads A0-A3 whole and D\'s first 15 files, its turn cut at HELD_LOOKS')
        second = self.tick()
        self.assertEqual(second[:5], d[15:], 'the turn the budget cut short was not the next tick\'s first')
        self.assertEqual(second[5:6], [e], 'E\'s file was not read after D\'s cut turn')
        self.assertEqual(sorted(self.asked), sorted({*self.asked}), 'a file was read twice')
        self.assertEqual(set(self.asked), {pk for batch in a for pk in batch} | set(d) | {e}, 'a file was lost')

    def test_a_turn_a_hold_cut_short_is_the_next_tick_s_first_once_it_is_released(self):
        """The same shapes, D's turn cut by a hold standing again at its seventh file ('paused'): once released, the next
        tick goes on from that turn - D's rest first, then E's (REFUTE-15's R15S-1: the next tick goes on from that turn)."""
        a, d, e = self.shapes()
        self.pause_at = {d[6]}
        first = self.tick()
        self.assertEqual(first[-6:], d[:6], 'control: D\'s turn began and the hold ended the tick at its seventh file')
        second = self.tick()
        self.assertEqual(second[:14], d[6:], 'the turn a hold cut short was not the next tick\'s first once released')
        self.assertEqual(second[14:15], [e], 'E\'s file was not read after D\'s turn')
        self.assertEqual(sorted(self.asked), sorted({*self.asked}), 'a file was read twice')

    def test_every_practice_is_still_reached_within_the_stated_bound_with_a_turn_cut_every_tick(self):
        """Thirteen practices, one reviewer's batch of 20 held in each, a turn cut at every tick: a tick still starts at
        least four practices' turns (the cut turn takes at most 21 looks of 100), so every practice's first file is read
        within ceil(13 / 4) = 4 ticks - and every file exactly once. (Pins what held on 0a1f80fc2 too.)"""
        now = timezone.now()
        practices = [self.ws, self.other_ws] + [f.workspace(f'Practice {n} (synthetic)') for n in range(11)]
        batches = [self.batch(ws, [now - timedelta(minutes=60, seconds=n)] * 20) for n, ws in enumerate(practices)]
        ticks = ceil(len(practices) / 4)
        for _ in range(ticks):
            self.tick()
        self.assertEqual([batch[0] in self.asked for batch in batches], [True] * len(practices),
                         'a practice was not reached within ceil(P / 4) ticks')
        self.assertEqual(len(self.asked), len(set(self.asked)), 'a file was read twice')
        for _ in range(3):
            self.tick()
        self.assertEqual(set(self.asked), {pk for batch in batches for pk in batch}, 'a file was lost')


# --- D817 (G), R17S-3: every card act carries its press --------------------------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)  # the console's pages, served with the plain static files
class CardActPressTests(PressCase):
    def busy_waiting(self):
        """A batch file whose reads were refused busy: its card offers Read again - and the card's seen."""
        self.use(b.DateCoder(busy(), view=busy()))
        answer = self.send(b.note('ANOTHER VISIT (synthetic)', f'Reference {uuid.uuid4().hex[:12]}.', 'Seen on 09/12/2026.',
                                  'Findings: synthetic.'), uuid.uuid4())
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.run_queued()
        enc = Encounter.objects.get(pk=answer.json()['id'])
        self.assertEqual((enc.state, enc.user_values[bulk.DATE_READ_KEY]['reason']), (bulk.NEEDS_DATE, 'busy'))
        return enc, self.client.get(f'/api/encounters/{enc.pk}').json()['date_read']

    def row(self, enc, event):
        rows = list(AuditEvent.objects.filter(encounter=enc, event=event))
        self.assertEqual(len(rows), 1, f'{event}: {len(rows)} rows')
        return rows[0].data

    def test_r17s_3_don_t_code_it_carries_its_press_recorded_on_its_row_never_its_words(self):
        enc, seen = self.waiting()
        press = act("Don't code it")
        answer = self.confirm(id=str(enc.pk), leave_out=True, seen=seen, press=press)
        self.assertEqual(answer['outcome'], 'left_out', answer)
        data = self.row(enc, LEFT_OUT)
        self.assertEqual({key: data.get(key, 'missing') for key in NUMBERS},
                         {'drawn': 2, 'entered': None, 'since_redraw_ms': 180, 'since_fill_ms': None, 'input': 'pointerup',
                          'pointer': 'touch', 'repeat': False}, f'the leave-out\'s row does not carry its press: {data}')
        self.assertNotIn("Don't code it", json.dumps(data), 'the button\'s words were recorded')
        self.assertNotIn('text', data)
        enc.refresh_from_db()
        self.assertEqual(enc.state, bulk.LEFT_OUT)
        self.assertFalse(AuditEvent.objects.filter(encounter=enc, event=CHECK).exists(), 'a leave-out was judged as a date send')

    def test_r17s_3_read_again_carries_its_press_recorded_on_its_row_never_a_date(self):
        enc, seen = self.busy_waiting()
        press = act('Read again', drawn=4, entered=4, since_redraw_ms=None, since_fill_ms=950, event='keydown', pointer='',
                    repeat=True)
        answer = self.confirm(id=str(enc.pk), read_again=True, seen=seen, press=press)
        self.assertEqual(answer['outcome'], 'reading', answer)
        data = self.row(enc, AGAIN)
        self.assertEqual({key: data.get(key, 'missing') for key in NUMBERS},
                         {'drawn': 4, 'entered': 4, 'since_redraw_ms': None, 'since_fill_ms': 950, 'input': 'keydown',
                          'pointer': '', 'repeat': True}, f'the read again\'s row does not carry its press: {data}')
        self.assertEqual((data.get('reason'), data.get('automatic')), ('busy', False), 'the row lost what it held before')
        self.assertNotIn('Read again', json.dumps(data))
        self.assertFalse(re.search(r'\d{4}-\d{2}-\d{2}', json.dumps(data)), f'a date on the row: {data}')

    def test_r17s_3_press_check_never_refuses_a_card_act_whatever_its_words_and_drawings(self):
        """press_check judges a date's send alone: a leave-out whose record would fail it as a date's (Code it's words that
        name no date, a box entered in another drawing) is taken, and nothing is recorded as a refused send."""
        enc, seen = self.waiting()
        answer = self.confirm(id=str(enc.pk), leave_out=True, seen=seen, press=act('Code it', entered=1, drawn=2))
        self.assertEqual(answer['outcome'], 'left_out', answer)
        self.assertFalse(AuditEvent.objects.filter(encounter=enc, event=CHECK).exists())

    def test_r17s_3_a_card_act_s_record_of_another_shape_is_refused_400_and_nothing_is_written(self):
        enc, seen = self.waiting()
        whole = act("Don't code it")
        bad = [{'drawn': 0}, {'drawn': '2'}, {'entered': 0}, {'since_redraw_ms': -1}, {'since_fill_ms': 'x'},
               {'event': 'mousedown'}, {'pointer': 'finger'}, {'repeat': 0}, {'text': None}, {'text': 'x' * 121}]
        for flag in ('leave_out', 'read_again'):
            for press in [{**whole, **changes} for changes in bad] + [
                    {key: value for key, value in whole.items() if key != 'text'}, {**whole, 'extra': 1}, [whole], 'press', None]:
                with self.subTest(flag=flag, press=press):
                    answer = self.post({'id': str(enc.pk), flag: True, 'seen': seen, 'press': press})
                    self.assertEqual(answer.status_code, 400, answer.content[:300])
        enc.refresh_from_db()
        self.assertEqual(enc.state, bulk.NEEDS_DATE, 'a body refused by its shape was acted on')
        self.assertFalse(AuditEvent.objects.filter(encounter=enc, event__in=(LEFT_OUT, AGAIN, CHECK)).exists())

    def test_a_card_act_sent_without_its_record_is_taken_as_before_and_a_stop_carries_none(self):
        """Pins what held on 0a1f80fc2: a leave-out with no record (an older page, the API) is taken, its row holding
        none; a Stop never carries a record - 400 - nor a date's item a record beside a Stop."""
        enc, seen = self.waiting()
        answer = self.post({'id': str(enc.pk), 'stop': True, 'press': act('Stop')})
        self.assertEqual(answer.status_code, 400, 'a Stop took a record')
        answer = self.confirm(id=str(enc.pk), leave_out=True, seen=seen)
        self.assertEqual(answer['outcome'], 'left_out', answer)
        self.assertEqual({key: value for key, value in self.row(enc, LEFT_OUT).items() if key in NUMBERS}, {})

    def test_the_console_lists_the_card_acts_with_their_numbers_and_counts_the_refused_date_sends_alone(self):
        left, seen = self.waiting()
        self.assertEqual(self.confirm(id=str(left.pk), leave_out=True, seen=seen, press=act("Don't code it"))['outcome'],
                         'left_out')
        again, again_seen = self.busy_waiting()
        self.assertEqual(self.confirm(id=str(again.pk), read_again=True, seen=again_seen,
                                      press=act('Read again', event='keydown', pointer=''))['outcome'], 'reading')
        refused, refused_seen = self.waiting()
        answer = self.confirm(id=str(refused.pk), service_date=TYPED, chosen='typed', seen=refused_seen,
                              press=record(TYPED, text='Code it'))
        self.assertEqual(answer.get('reason'), 'unchecked', answer)
        operator = ops.admin_client(f.user(f'platform-operator-{uuid.uuid4().hex[:8]}'))
        text = html.unescape(re.sub(r'\s+', ' ', operator.get('/ops/activity?kind=bulk').content.decode()))
        self.assertIn('1 date send refused', text, 'the count of refused date sends moved with the card\'s other acts')
        self.assertIn('Left out: not coded', text)
        self.assertIn('drawn 2 · since_redraw_ms 180 · input pointerup · pointer touch · repeat False', text,
                      'the leave-out is listed without its press\'s numbers')
        self.assertIn('drawn 2 · since_redraw_ms 180 · input keydown · repeat False', text,
                      'the read again is listed without its press\'s numbers')
        self.assertNotIn("Don't code it", text)
        sends = html.unescape(re.sub(r'\s+', ' ', operator.get('/ops/activity?kind=sends').content.decode()))
        self.assertIn('1 date send refused', sends)
        self.assertNotIn('Left out: not coded', sends, 'a leave-out was listed as a refused date send')


# --- D817 (H), R17-PAGEMERGE-3: the documents true to the code ------------------------------------------------------

class WordsTests(SimpleTestCase):
    def test_r17_pagemerge_3_the_design_and_the_code_say_where_the_person_s_own_date_is_drawn(self):
        """The person's own typed date is drawn last, on a line of its own below the card's acts (D813 (2)) - the design
        document and the code's own comments say so, and none says it comes first (on 0a1f80fc2 CORE-UX-DESIGN.md said 'as
        its first chip', bulk.js 'the person's own typed date first' and 'as its first chip')."""
        design = (ROOT / 'CORE-UX-DESIGN.md').read_text(encoding='utf-8')
        script = (ROOT / 'studio' / 'static' / 'studio' / 'bulk.js').read_text(encoding='utf-8')
        for name, text in (('CORE-UX-DESIGN.md', design), ('bulk.js', script)):
            with self.subTest(name):
                flat = re.sub(r'\s*//\s*|\s+', ' ', text)
                self.assertNotIn('first chip', flat)
                self.assertNotIn("the person's own typed date first", flat)
                self.assertIn("last, on a line of its own below the card's acts", flat)
