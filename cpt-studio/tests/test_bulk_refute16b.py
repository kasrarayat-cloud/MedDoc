"""The lead's D813 for repair 16b of the bulk upload (a second opinion on repair 16's card, checked against its code at
dcad71d61), the server's share - each test failing on dcad71d61 unless it says it pins what held there too:
  D813 (4), A CHECKABLE SEND: with each date the card sends the record of the press that sent it - the draw of the card it
          was sent from and the draw the date entered the box in (a draw: one drawing of the card into the page, which
          the page numbers from 1 in each page load), the milliseconds since that draw and since the last chip filled
          the box, the input that pressed and its repeat flag, and Code it's own text; the server records it beside how
          the date was chosen (D802, D809 (3)) and REFUSES - one fixed sentence, nothing settled, the refusal recorded
          and counted on the console - a send whose Code it did not name the date sent, whose date entered the box in an
          earlier draw than the one it was sent from, or which came without its record;
  D813 (5), the server's tests: a missing date is refused, never defaulted to the readings' suggestion; the version sent
          is the one the card was drawn from - a document changed since is refused; the same press sent twice codes
          once; the card's words for a date are the server's (bulk.js's own, run under node) and the date stored is the
          date sent.
The page's share - the focus after a page-made redraw, the "Your date" chip, the positions, the record each press
sends, the gestures against redraws, Chromium's own fills, the parser under UTC-8 and UTC+13 - is tests/frontend/'s and
tests/test_redraw_browser.py's. Synthetic notes; DateCoder fakes only - no provider is called."""
import html
import json
import re
import shutil
import subprocess
import uuid
from datetime import date as dt_date, timedelta
from pathlib import Path

from django.conf import settings
from django.test import override_settings
from django.utils import timezone

from studio import bulk, dates, jobs, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import operator as ops
from tests.test_bulk_refute11 import Case
from tests.test_merge_r42_bulk import PLAIN_STATIC

Encounter, Round = models.Encounter, models.CodingRound
ROOT = Path(settings.BASE_DIR)
SUGGESTED, FOUND, TYPED = '2026-09-12', '2026-09-16', '2026-11-14'
MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
CHECK_EVENT = 'bulk.date_send_refused'  # the refusal's own record (written out: the module never reads it from the code)
# (restated for the lead's D820 Q1 (4): one sentence a cause, each beginning "Nothing was done", none saying what the card
# showed - tests/test_bulk_refute17b.py ServerCausesTests)
UNCHECKED = {
    'record': ('Nothing was done: this date came without the record of how it was chosen and pressed on its card. Reload '
               'the page, then give the date again.'),
    'text': 'Nothing was done: the words sent from Code it did not name this date. Check the date, then press Code it again.',
    'draw': ('Nothing was done: this date was sent from another drawing of the card than the one it was entered on. '
             'Check the date, then press Code it again.'),
}


def named(day):
    """Code it's words for ``day`` (YYYY-MM-DD) as the card writes them, written out here (never the server's own
    function): 'Code it for Nov 14, 2026'."""
    year, month, number = (int(part) for part in day.split('-'))
    return f'Code it for {MONTHS[month - 1]} {number}, {year}'


def record(day, **changes):
    """The press's record a card sends beside ``day``: drawn in its third draw - the page's redraw - the date entered
    there, pressed by a mouse 4.2 s after that redraw, no chip filled - and Code it naming the date."""
    return {'drawn': 3, 'entered': 3, 'since_redraw_ms': 4200, 'since_fill_ms': None, 'event': 'pointerup',
            'pointer': 'mouse', 'repeat': False, 'text': named(day), **changes}


def unsure_coder():
    """Read A 09/12, read B 09/16 (they disagree); the referee unsure, its pick 09/12 - the card of rounds 14-16."""
    return b.DateCoder(b.answered({'date': SUGGESTED, 'quote': 'Seen on 09/12/2026.', 'page': 1}),
                       view=b.seen(FOUND, 'Date of surgery: 09/16/2026'),
                       referee=b.ruled(SUGGESTED, 'Seen on 09/12/2026.', sure=False, reason='Two dates are printed.'))


@b.several_batches  # each test's files in batches of their own, side by side (the one-batch rule has its own tests)
class PressCase(Case):
    def waiting(self):
        """One batch file through the real date stage to its card: the referee's unsure 09/12 suggested, read B's 09/16
        among the readings' dates - and the card's seen, as the document page serves it."""
        # an earlier file's coding of this test queued is not this one's to run (the stage below runs the date reads)
        models.Job.objects.filter(state=models.Job.QUEUED).exclude(kind=jobs.DATE).update(
            state=models.Job.CANCELLED, finished_at=timezone.now())
        self.use(unsure_coder())
        # (its own words: a practice's file uploaded again is refused as one it already holds)
        answer = self.send(b.note('POST-OPERATIVE VISIT (synthetic)', f'Reference {uuid.uuid4().hex[:12]}.', 'Seen on 09/12/2026.',
                                  'Date of surgery: 09/16/2026', 'Findings: synthetic.'), uuid.uuid4())
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.run_queued()
        enc = Encounter.objects.get(pk=answer.json()['id'])
        self.assertEqual((enc.state, enc.user_values[bulk.DATE_READ_KEY]['reason']), (bulk.NEEDS_DATE, 'unsure'))
        seen = self.client.get(f'/api/encounters/{enc.pk}').json()['date_read']
        return enc, seen

    def post(self, *items):
        answer = self.client.post('/api/bulk/dates', data=json.dumps({'items': list(items)}), content_type='application/json')
        return answer

    def confirm(self, client=None, **item):
        """One item sent exactly as written (Case.confirm gives a date its press's record: b.pressed), its result."""
        answer = self.post(item)
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()['results'][0]

    def untouched(self, enc, what):
        """Nothing settled: the document still waits, no date, no round, no date settled on its record."""
        enc.refresh_from_db()
        self.assertEqual((enc.state, enc.user_values.get('service_date')), (bulk.NEEDS_DATE, None), f'{what}: a date was settled')
        self.assertFalse(Round.objects.filter(encounter=enc).exists(), f'{what}: coding started')
        self.assertFalse(models.AuditEvent.objects.filter(encounter=enc, event=bulk.READ_EVENT).exists(), f'{what}: a date settled')


# --- D813 (4): the press's record, recorded beside how the date was chosen; refused when it cannot show the choice --

@override_settings(STORAGES=PLAIN_STATIC)  # the console's pages, served with the plain static files
class CheckableSendTests(PressCase):
    def test_d813_4_a_date_sent_with_its_record_is_settled_and_the_record_kept_beside_how_it_was_chosen(self):
        enc, seen = self.waiting()
        sent = record(TYPED, drawn=5, entered=5, since_redraw_ms=4200, since_fill_ms=None, event='pointerup',
                      pointer='touch', repeat=False)
        answer = self.confirm(id=str(enc.pk), service_date=TYPED, chosen='typed', press=sent, seen=seen)
        self.assertEqual(answer['outcome'], 'started', answer)
        enc.refresh_from_db()
        read = enc.user_values[bulk.DATE_READ_KEY]
        self.assertEqual((read.get('chosen'), read.get('press'), enc.user_values['service_date']), ('typed', sent, TYPED),
                         'the press\'s record is not kept beside how the date was chosen')
        row = models.AuditEvent.objects.filter(encounter=enc, event=bulk.READ_EVENT).latest('created_at').data
        self.assertEqual({key: row.get(key) for key in ('chosen', 'drawn', 'entered', 'since_redraw_ms', 'since_fill_ms', 'input',
                                                        'pointer', 'repeat')},
                         {'chosen': 'typed', 'drawn': 5, 'entered': 5, 'since_redraw_ms': 4200, 'since_fill_ms': None,
                          'input': 'pointerup', 'pointer': 'touch', 'repeat': False},
                         'the audit row does not carry the press\'s numbers')
        self.assertNotIn(TYPED, json.dumps(row), 'an audit row holds the date')
        self.assertNotIn('Nov 14', json.dumps(row), 'an audit row holds Code it\'s text (it names the date)')
        # what the page is told of the date is unchanged: the record is never served back
        self.assertNotIn('press', json.dumps(self.client.get(f'/api/encounters/{enc.pk}').json()['date_read']))

    def test_d813_4_every_input_s_record_is_taken_a_key_s_repeat_flag_and_a_chip_s_fill_with_it(self):
        """A chip's date (the suggestion) sent by Enter's repeat, a reading's by Space, the person's own by an assistive
        technology's click, a date typed on a card a route drew (no redraw of the page's: null): each recorded as sent."""
        for chosen, date, changes in (('suggested', SUGGESTED, {'event': 'keydown', 'pointer': '', 'repeat': True,
                                                                  'since_fill_ms': 900}),
                                      ('reading', FOUND, {'event': 'keyup', 'pointer': '', 'since_fill_ms': 0}),
                                      ('own', TYPED, {'event': 'click', 'pointer': '', 'since_fill_ms': 31000,
                                                      'since_redraw_ms': 0, 'drawn': 2 ** 31 - 1, 'entered': 2 ** 31 - 1}),
                                      ('typed', TYPED, {'since_redraw_ms': None, 'drawn': 1, 'entered': 1})):
            with self.subTest(chosen=chosen):
                enc, seen = self.waiting()
                sent = record(date, **changes)
                answer = self.confirm(id=str(enc.pk), service_date=date, chosen=chosen, press=sent, seen=seen)
                self.assertEqual(answer['outcome'], 'started', answer)
                enc.refresh_from_db()
                self.assertEqual(enc.user_values[bulk.DATE_READ_KEY].get('press'), sent)

    def refused(self, enc, seen, date, check, what, **item):
        """One send refused as unchecked: the fixed sentence, nothing settled, the refusal recorded (``check``) with the
        press's numbers and never the date nor Code it's text."""
        before = models.AuditEvent.objects.filter(encounter=enc, event=CHECK_EVENT).count()
        answer = self.confirm(id=str(enc.pk), service_date=date, seen=seen, **item)
        self.assertEqual((answer['outcome'], answer.get('reason'), answer.get('error')), ('refused', 'unchecked', UNCHECKED[check]),
                         f'{what}: not refused as unchecked: {answer}')
        self.untouched(enc, what)
        rows = list(models.AuditEvent.objects.filter(encounter=enc, event=CHECK_EVENT).order_by('created_at', 'pk'))
        self.assertEqual(len(rows), before + 1, f'{what}: the refusal is not recorded')
        row = rows[-1]
        self.assertEqual((row.data.get('check'), row.actor_id, row.workspace_id), (check, self.reviewer.pk, enc.workspace_id), what)
        self.assertNotIn(date, json.dumps(row.data), f'{what}: the refusal\'s record holds the date')
        self.assertNotIn(named(date)[12:], json.dumps(row.data), f'{what}: the refusal\'s record holds Code it\'s text')
        return row

    def test_d813_4_a_send_whose_code_it_did_not_name_the_date_sent_is_refused_and_nothing_is_settled(self):
        enc, seen = self.waiting()
        for text in ('Code it', named(SUGGESTED), 'Code it for Nov 14 2026', 'Code it for November 14, 2026',
                     'code it for Nov 14, 2026', f' {named(TYPED)}', f'{named(TYPED)} ', 'Code it for Nov 14, 2026.', ''):
            with self.subTest(text=text):
                row = self.refused(enc, seen, TYPED, 'text', repr(text), chosen='typed', press=record(TYPED, text=text))
                self.assertEqual((row.data.get('drawn'), row.data.get('entered'), row.data.get('input')), (3, 3, 'pointerup'))
        # control: the same send naming its date is taken
        self.assertEqual(self.confirm(id=str(enc.pk), service_date=TYPED, chosen='typed', press=record(TYPED),
                                      seen=seen)['outcome'], 'started')

    def test_d813_4_a_send_whose_date_entered_the_box_in_another_draw_than_the_one_it_is_sent_from_is_refused(self):
        enc, seen = self.waiting()
        for entered, drawn in ((2, 3), (1, 7), (None, 3), (4, 3)):
            with self.subTest(entered=entered, drawn=drawn):
                row = self.refused(enc, seen, TYPED, 'draw', f'{entered} in {drawn}', chosen='own',
                                   press=record(TYPED, entered=entered, drawn=drawn))
                self.assertEqual((row.data.get('entered'), row.data.get('drawn'), row.data.get('chosen')), (entered, drawn, 'own'))

    def test_d813_4_a_date_sent_without_its_record_is_refused_and_nothing_is_settled(self):
        """Restates repair 16's pin (a date sent with no way was taken as before): a date that comes without how it was
        chosen or without its press's record cannot be checked as chosen on the card - refused, nothing settled."""
        enc, seen = self.waiting()
        for what, item in (('neither', {}), ('no record', {'chosen': 'typed'}), ('no way', {'press': record(TYPED)})):
            with self.subTest(what=what):
                self.refused(enc, seen, TYPED, 'record', what, **item)

    def test_d813_4_a_record_of_another_shape_is_refused_by_the_body_s_shape(self):
        """A record of another shape - a number of another type or out of range, a key missing or added, an input or a
        pointer the card never sends, Code it's text too long - is refused 400 before anything is read or written; a
        record beside a Stop likewise (restated for the lead's D817 (G): beside a leave out or a read again - the card's
        other acts - it is that act's own record now, tests/test_bulk_refute17.py)."""
        enc, seen = self.waiting()
        bad = [{'drawn': 0}, {'drawn': -1}, {'drawn': '3'}, {'drawn': 3.0}, {'drawn': True}, {'drawn': 2 ** 31},
               {'entered': 0}, {'entered': '3'}, {'since_redraw_ms': -1}, {'since_redraw_ms': '0'}, {'since_fill_ms': 'x'},
               {'since_fill_ms': -5}, {'event': 'mousedown'}, {'event': 'pointerdown'}, {'event': None},
               {'pointer': 'finger'}, {'pointer': None}, {'repeat': 'false'}, {'repeat': 0}, {'text': None},
               {'text': 'x' * 121}, {'text': ['Code it']}]
        for changes in bad:
            with self.subTest(changes=changes):
                answer = self.post({'id': str(enc.pk), 'service_date': TYPED, 'chosen': 'typed', 'seen': seen,
                                    'press': record(TYPED, **changes)})
                self.assertEqual(answer.status_code, 400, answer.content[:300])
        whole = record(TYPED)
        for press in ({key: value for key, value in whole.items() if key != 'text'}, {**whole, 'extra': 1}, [whole], 'press',
                      {**{key: value for key, value in whole.items() if key != 'since_redraw_ms'}, 'since_draw_ms': 4200},
                      None):
            with self.subTest(press=press):
                answer = self.post({'id': str(enc.pk), 'service_date': TYPED, 'chosen': 'typed', 'seen': seen, 'press': press})
                self.assertEqual(answer.status_code, 400, answer.content[:300])
        answer = self.post({'id': str(enc.pk), 'stop': True, 'press': whole})
        self.assertEqual(answer.status_code, 400, 'a record beside a Stop was taken')
        self.untouched(enc, 'a record of another shape')
        self.assertFalse(models.AuditEvent.objects.filter(encounter=enc, event=CHECK_EVENT).exists(),
                         'a body refused by its shape was recorded as a send')

    def test_d813_4_the_console_lists_and_counts_the_sends_it_refused(self):
        enc, seen = self.waiting()
        self.refused(enc, seen, TYPED, 'text', 'not named', chosen='typed', press=record(TYPED, text='Code it'))
        self.refused(enc, seen, TYPED, 'draw', 'an earlier draw', chosen='typed', press=record(TYPED, entered=1))
        operator = ops.admin_client(f.user(f'platform-operator-{uuid.uuid4().hex[:8]}'))
        page = operator.get('/ops/activity?kind=sends')
        self.assertEqual(page.status_code, 200)
        text = html.unescape(re.sub(r'\s+', ' ', page.content.decode()))
        self.assertIn('2 date sends refused', text, 'the console does not count the refused sends')
        self.assertEqual(text.count(f'{CHECK_EVENT}<'), 2, 'the console does not list each refused send')
        self.assertIn('check text', text)
        self.assertIn('check draw', text)
        self.assertNotIn('Nov 14', text, 'the console shows Code it\'s text')
        # also among the bulk upload's events, counted there too
        bulk_page = html.unescape(re.sub(r'\s+', ' ', operator.get('/ops/activity?kind=bulk').content.decode()))
        self.assertEqual(bulk_page.count(f'{CHECK_EVENT}<'), 2)
        self.assertIn('2 date sends refused', bulk_page)
        # one more, then a send taken: the count moves with the refusals alone
        self.refused(enc, seen, TYPED, 'record', 'no record', chosen='typed')
        self.assertEqual(self.confirm(id=str(enc.pk), service_date=TYPED, chosen='typed', press=record(TYPED),
                                      seen=seen)['outcome'], 'started')
        again = html.unescape(re.sub(r'\s+', ' ', operator.get('/ops/activity?kind=sends').content.decode()))
        self.assertIn('3 date sends refused', again)


# --- D813 (5): the server's tests ---------------------------------------------------------------------------------

class ServerTests(PressCase):
    def test_d813_5_a_missing_date_is_refused_never_defaulted_to_the_readings_suggestion(self):
        enc, seen = self.waiting()
        for item in ({'chosen': 'suggested', 'press': record(SUGGESTED)}, {'service_date': None, 'chosen': 'typed'},
                     {'service_date': 20261114, 'chosen': 'typed'}, {'chosen': 'own'}):
            with self.subTest(item=item):
                answer = self.post({'id': str(enc.pk), 'seen': seen, **item})
                self.assertEqual(answer.status_code, 400, answer.content[:300])
        for value in ('', '   ', 'Sep 12, 2026', '09/12/2026'):
            with self.subTest(value=value):
                answer = self.confirm(id=str(enc.pk), service_date=value, chosen='suggested', press=record(SUGGESTED),
                                      seen=seen)
                self.assertEqual((answer['outcome'], answer.get('error')), ('refused', bulk.ERRORS['date']), answer)
        self.untouched(enc, 'a missing date')

    def test_d813_5_the_version_sent_is_the_one_the_card_was_drawn_from_a_document_changed_since_is_refused(self):
        """Pins what held on dcad71d61 too (R10A-2, D643): the card sends what it was drawn from (seen); the document's
        readings ended anew since - another version - so the press is refused as changed, nothing settled."""
        enc, seen = self.waiting()
        values = dict(enc.user_values)
        values[bulk.DATE_READ_KEY] = {**values[bulk.DATE_READ_KEY], 'suggested': {**values[bulk.DATE_READ_KEY]['suggested'],
                                                                                   'date': FOUND}}
        Encounter.objects.filter(pk=enc.pk).update(user_values=values)  # the readings ended anew: another version
        self.assertNotEqual(self.client.get(f'/api/encounters/{enc.pk}').json()['date_read'], seen, 'control: a new version')
        answer = self.confirm(id=str(enc.pk), service_date=SUGGESTED, chosen='suggested', press=record(SUGGESTED), seen=seen)
        self.assertEqual((answer['outcome'], answer.get('reason')), ('refused', 'changed'), answer)
        self.untouched(enc, 'a version not drawn')

    def test_d813_5_the_same_press_sent_twice_codes_once(self):
        enc, seen = self.waiting()
        body = {'id': str(enc.pk), 'service_date': TYPED, 'chosen': 'typed', 'press': record(TYPED), 'seen': seen}
        first, second = self.post(body), self.post(body)
        self.assertEqual([first.status_code, second.status_code], [200, 200])
        self.assertEqual([first.json()['results'][0]['outcome'], second.json()['results'][0].get('reason')],
                         ['started', 'not_waiting'])
        self.assertEqual(Round.objects.filter(encounter=enc).count(), 1, 'the same press coded twice')
        self.assertEqual(models.AuditEvent.objects.filter(encounter=enc, event=bulk.READ_EVENT).count(), 1)

    def test_d813_5_the_cards_words_for_a_date_are_the_ones_the_server_checks_and_the_date_stored_is_the_date_sent(self):
        """bulk.js's own codeText(dayText(day)), run under node, for every month's first and last days, a leap day, the
        earliest date and today and tomorrow (UTC): each the words written out here - which the server takes as naming
        that date - and a send of each stores that very date."""
        today = dates.today_utc()
        days = [dt_date(2026, month, 1).isoformat() for month in range(1, 13)]
        days += [(dt_date(2026 + month // 12, month % 12 + 1, 1) - timedelta(days=1)).isoformat() for month in range(1, 13)]
        days += ['2028-02-29', '2000-01-01', today.isoformat(), (today + timedelta(days=1)).isoformat()]
        if shutil.which('node') is None:
            self.skipTest('node is not installed')
        script = ("const b=require(process.argv[1]);const days=JSON.parse(process.argv[2]);"
                  "console.log(JSON.stringify(days.map(d=>b.codeText(b.dayText(d)))));")
        done = subprocess.run(['node', '-e', script, str(ROOT / 'studio' / 'static' / 'studio' / 'bulk.js'), json.dumps(days)],
                              capture_output=True, text=True, timeout=60, check=True)
        page = json.loads(done.stdout)
        self.assertEqual(page, [named(day) for day in days], 'the card\'s words for a date are not the ones written out')
        for day in (days[0], days[13], '2028-02-29' if dt_date(2028, 2, 29) <= today else days[11], today.isoformat()):
            with self.subTest(day=day):
                enc, seen = self.waiting()
                answer = self.confirm(id=str(enc.pk), service_date=day, chosen='typed', press=record(day), seen=seen)
                self.assertEqual(answer['outcome'], 'started', answer)
                enc.refresh_from_db()
                self.assertEqual(enc.user_values['service_date'], day, 'the date stored is not the date sent')
                self.assertEqual(Round.objects.get(encounter=enc).context['service_date'], day)
