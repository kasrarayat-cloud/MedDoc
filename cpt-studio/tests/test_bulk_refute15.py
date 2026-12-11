"""The bulk upload's refutation 15 (the multi-lens workflow on 63a1e1730, repair 14's head: 11 CONFIRMED - 1 HIGH, 6
MEDIUM, 4 LOW) and the lead's D799 for repair 15. The server's share, each test failing on 63a1e1730 unless it says it
pins what held there too:
  R15S-1: a hold's release costs a bounded amount a tick - a cursor through the held files, a fixed budget a tick, each
          uploader's batches read once a tick, a 'paused' refusal ending the tick - while every held file is still
          reached in bounded time and a person's batches are read one at a time (on 63a1e1730 a tick read every held
          file's uploader again for each of their waiting batches - 30.8 s and 3,922 statements a tick at 10,001 held
          files, reading nothing - and went on through every held file once a hold stood again: 5,000 refusals, 110 s);
  R15S-2: an automated account's batch Stop names the act its page offers for a held file it does not reach - that
          file's own Stop (it was told to choose Don't code it, an act refused to it, its page drawing no card);
  R15-PAGEMERGE-3: the operator console lists the reads of a batch file's date under a kind of their own, in words of
          their own - never among the coding reviews, never as coding requests.
The page's findings (D799: the card's box empty on every draw, the press guard removed) are tests/frontend/'s and
tests/test_empty_box_browser.py's. Synthetic notes; DateCoder and FakeCoder fakes only - no provider is called; a
worker's stage runs only where a test says so."""
import html
import json
import re
import uuid
from datetime import timedelta
from unittest import mock

from django.db import connection
from django.test import override_settings
from django.utils import timezone

from studio import audit, bulk, dates, jobs, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import operator as ops
from tests.test_bulk_refute3 import busy
from tests.test_bulk_refute11 import Case, agreeing_coder, labelled, not_found_coder, plain, quota_coder
from tests.test_merge_r42_bulk import PLAIN_STATIC

Encounter, Job = models.Encounter, models.Job
# the sentences, written out (a tree without them fails on what it says, not on a missing name)
HELD_ONE = ('Nothing of this batch was stopped, and it takes no more files. One of its files is held for a paused '
            "reading, at a person's request on its own page: choose Don't code it there to end it.")
AGENT_HELD_ONE = ('Nothing of this batch was stopped, and it takes no more files. One of its files is held for a paused '
                  "reading, at a person's request on its own page: stop it there.")
AGENT_HELD_MORE = ("One more of its files is held for a paused reading, at a person's request on its own page: stop it "
                   'there.')
# the console's words for a date read's provider rows (R15-PAGEMERGE-3)
DATE_READ_WORDS = {'provider.counting': 'Date read: token count requested', 'provider.sending': 'Date read sent',
                   'provider.finished': 'Date read ended', 'provider.count_failed': 'Date read: token count failed'}
CODING_WORDS = ('Token count requested', 'Coding request sent', 'Coding request ended', 'Token count failed')


def release(by):
    """Every standing hold released by ``by`` (as the operator console records it), and none left."""
    jobs.release_holds(user=by, note='synthetic: the spend limit was raised')
    assert not jobs.standing_holds().exists(), 'a hold still stands'


class Statements:
    """The statements run while it is open, counted with no cap (connection.execute_wrapper)."""

    def __init__(self):
        self.count = 0

    def __call__(self, execute, sql, params, many, context):
        self.count += 1
        return execute(sql, params, many, context)

    def __enter__(self):
        self._wrapped = connection.execute_wrapper(self)
        self._wrapped.__enter__()
        return self

    def __exit__(self, *exc):
        return self._wrapped.__exit__(*exc)


class ReleaseCase(Case):
    def setUp(self):
        super().setUp()
        # the release's cursor is the worker's own memory: each test starts where a worker that just started does
        if isinstance(getattr(bulk, '_held_cursor', None), dict):
            bulk._held_cursor.clear()

    def held_batches(self, by, ws, batches, files, minutes, revision=True):
        """``batches`` batches of ``files`` files each of ``by``'s in ``ws``, held as a hold leaves a batch's files (waiting
        for their date, reason 'hold'), stored ``minutes`` ago - written at once, each batch a second apart (the newest
        first by its index): the release reads of each only its uploader, batch, practice and time; each given a
        revision of its own (``revision``), which a read again's date job names."""
        made = []
        for n in range(batches):
            batch = str(uuid.uuid4())
            rows = Encounter.objects.bulk_create([
                Encounter(workspace=ws, title=f'Synthetic held {n}.{k}', created_by=by, state=bulk.NEEDS_DATE,
                          user_values={bulk.BATCH_KEY: batch, 'insurance': 'medicare',
                                       bulk.DATE_READ_KEY: {'source': None, 'reason': 'hold', 'found': [],
                                                            'suggested': None}}) for k in range(files)])
            for row in rows if revision else ():
                f.paste(row, by, text='SYNTHETIC HELD NOTE')
            Encounter.objects.filter(pk__in=[row.pk for row in rows]).update(
                created_at=timezone.now() - timedelta(minutes=minutes, seconds=n))
            made.append([row.pk for row in rows])
        return made

    def still_sending(self, by, ws):
        """A newer batch of ``by``'s whose page may still be sending it: one file of it sent just now, refused on its own
        (repair 13's note of every file sent, stored or not) - so ``by``'s older held batches wait for it."""
        bulk.note_sent(by, ws, uuid.uuid4())

    def reading(self, pks):
        return Encounter.objects.filter(pk__in=pks, state=bulk.READING).count()


# --- R15S-1: the release's cost a tick is bounded, and every held file is still reached ------------------------------

class TickTests(ReleaseCase):
    def test_r15s_1_a_hold_standing_again_while_the_tick_reads_ends_the_tick(self):
        """REFUTE-15's R15S-1 (b): the hold released too early - the first file read again meets the spend limit as the
        worker runs it, so a hold stands again: the next file's refusal ('paused') ends the tick, and the next tick once
        that hold is released goes on from it (on 63a1e1730 the tick went on asking every held file: 5,000 refusals).
        Restated for the lead's D809 (6): the release takes the oldest held file first, so the first is made the oldest."""
        self.use(quota_coder())
        first = b.upload(self.client, plain('THE FIRST HELD'), batch=uuid.uuid4(), workspace=self.ws.pk)
        self.assertEqual(first.status_code, 201, first.content[:300])
        self.run_queued()
        first = Encounter.objects.get(pk=first.json()['id'])
        self.assertEqual(first.user_values[bulk.DATE_READ_KEY]['reason'], 'hold')
        Encounter.objects.filter(pk=first.pk).update(created_at=timezone.now() - timedelta(minutes=60))  # the oldest
        rest = [pk for _ in range(11) for [pk] in self.held_batches(f.member(self.ws), self.ws, 1, 1, 30)]
        release(self.reviewer)
        real, asked = bulk.read_again, []

        def read_again(encounter, *args, **kwargs):
            answer = real(encounter, *args, **kwargs)
            asked.append(answer.get('outcome'))
            if encounter.pk == first.pk and answer.get('outcome') == 'reading':
                self.run_queued()  # a worker thread reads it now, meeting the spend limit again: a hold stands
            return answer
        with mock.patch.object(bulk, 'read_again', side_effect=read_again):
            queued = bulk.read_held_again()
        self.assertTrue(jobs.standing_holds().exists(), 'control: the hold stood again')
        self.assertEqual((queued, asked), (1, ['reading', 'refused']),
                         'the tick went on asking held files once a hold stood again')
        self.assertEqual(self.reading(rest), 0)
        release(self.reviewer)
        self.use(not_found_coder())
        # the next tick: the eleven the refusal left, and the first - held again by the spend limit - once more
        self.assertEqual(bulk.read_held_again(), 12, 'the next tick did not go on with the files the refusal left')
        self.assertEqual(self.reading(rest), 11)

    def test_r15s_1_each_uploader_s_batches_are_read_once_a_tick_whatever_their_number(self):
        """REFUTE-15's R15S-1 (a): people whose newer batch may still be sent keep their held batches waiting; a tick's
        statements are the same for two waiting batches a person as for twelve (on 63a1e1730 each waiting batch was
        read again under its uploader's lock, every tick: 3,922 statements a tick at 490 waiting batches)."""
        def tick(batches):
            people = [f.member(self.ws) for _ in range(3)]
            made = [pk for person in people for batch in self.held_batches(person, self.ws, batches, 2, 60, revision=False)
                    for pk in batch]
            for person in people:
                self.still_sending(person, self.ws)
            if isinstance(getattr(bulk, '_held_cursor', None), dict):
                bulk._held_cursor.clear()  # each count a worker's first tick: one read of the held files' window
            with Statements() as counted:
                queued = bulk.read_held_again()
            self.assertEqual((queued, self.reading(made)), (0, 0), 'control: every one of them waits for its person')
            Encounter.objects.filter(pk__in=made).update(state=bulk.LEFT_OUT)  # out of the next count's way
            return counted.count
        self.assertFalse(jobs.standing_holds().exists(), 'control: no hold stands')
        few, many = tick(2), tick(12)
        self.assertEqual(many, few, f'a tick read each waiting batch again: {few} statements for 6 batches, {many} for 36')

    def test_r15s_1_a_cursor_reaches_every_held_file_tick_by_tick_within_a_fixed_number_a_tick(self):
        """Ten held files of ten people, none of whom has anything else going: a tick takes at most its looks of them
        (here eight: each person's rule and their file, so four), from where the last one stopped - the oldest first, the
        lead's D809 (6), restated from repair 15's newest first and rows a tick - so the tenth is read at the third tick;
        never one twice (on 63a1e1730 every one was read at the first tick: no budget)."""
        people = [f.member(self.ws) for _ in range(10)]
        files = [self.held_batches(person, self.ws, 1, 1, 100 - n)[0][0] for n, person in enumerate(people)]
        with mock.patch.object(bulk, 'HELD_LOOKS', 8):
            reached = []
            for n in range(4):
                bulk.read_held_again()
                reached.append(self.reading(files))
                if n == 0:
                    self.assertEqual(self.reading(files[:4]), 4, 'the oldest first')
        self.assertEqual(reached, [4, 8, 10, 10], 'a tick went beyond its looks, or a held file was not reached in its turn')
        self.assertEqual(Job.objects.filter(encounter_id__in=files, kind=jobs.DATE).count(), 10, 'a file read twice')

    def test_r15s_1_waiting_files_are_gone_through_on_the_way_to_a_held_file_behind_them(self):
        """Three people whose newer batch may still be sent hold six files, the oldest; five newer files of five other
        people behind them: a tick of six looks passes the waiting ones - a look each - and reaches every other one, one
        look for its person and one for its file, within three ticks, never reading a waiting one (on 63a1e1730 every one
        was read at the first tick: no budget). Restated for the lead's D809 (6): the oldest first, a tick's looks."""
        busy_people = [f.member(self.ws) for _ in range(3)]
        waiting = [pk for person in busy_people for batch in self.held_batches(person, self.ws, 1, 2, 200) for pk in batch]
        for person in busy_people:
            self.still_sending(person, self.ws)
        older = [self.held_batches(f.member(self.ws), self.ws, 1, 1, 100 - n)[0][0] for n in range(5)]
        with mock.patch.object(bulk, 'HELD_LOOKS', 6):
            reached = []
            for _ in range(4):
                bulk.read_held_again()
                reached.append(self.reading(older))
        # six looks a tick: the three waiting people a look each, then a person and their file two looks each - one the
        # first tick (its next person's turn cut short), three the second, the last the third
        self.assertEqual(reached, [1, 4, 5, 5], 'a tick went beyond its looks, or a held file was not reached')
        self.assertEqual(self.reading(waiting), 0, 'a file waiting for its person\'s newer batch was read again')

    def test_one_batch_of_a_person_s_at_a_time_whichever_batch_the_cursor_meets_first(self):
        """Pins what held on 63a1e1730 too (where every tick read every held file, the newest first): a person's two held
        batches are read one at a time, the newer first - also when a tick's rows begin among the older batch's files
        (the cursor left there), and when a tick ends between the newer batch's files; the older is read once the newer
        has finished."""
        newer_older = self.held_batches(self.reviewer, self.ws, 2, 3, 40)  # [newer, older] by time
        newer, older = newer_older
        release_cursor = getattr(bulk, '_held_cursor', None)
        if isinstance(release_cursor, dict):  # the cursor left among the older batch's files (a worker's earlier tick)
            last = Encounter.objects.filter(pk__in=newer).order_by('created_at', 'pk').first()
            release_cursor['at'] = (last.created_at, last.pk)
        running = []
        with mock.patch.object(bulk, 'HELD_LOOKS', 2):  # restated for D809 (6): a tick's looks, not its rows
            for _ in range(5):
                bulk.read_held_again()
                running.append(len(bulk._batches(self.reviewer)))
                self.assertEqual(self.reading(older), 0, 'the older batch was read before the newer one finished')
        self.assertEqual(max(running), 1, 'two batches of one person read at once')
        self.assertEqual(self.reading(newer), 3)
        Job.objects.filter(encounter_id__in=newer).update(state=Job.SUCCEEDED, finished_at=timezone.now())
        Encounter.objects.filter(pk__in=newer).update(state=bulk.LEFT_OUT)  # its reads ended
        with mock.patch.object(bulk, 'HELD_LOOKS', 2):  # restated for D809 (6): a tick's looks, not its rows
            for _ in range(4):
                bulk.read_held_again()
        self.assertEqual(self.reading(older), 3, 'the older batch was never read once the newer one finished')


# --- R15S-2: an automated account's batch Stop names what its page offers ---------------------------------------------

class AgentStopWordsTests(ReleaseCase):
    def held_from_a_card(self, uploader, words, batch):
        """A file of ``uploader``'s ``batch`` whose reads were refused busy, read again from its card by a colleague (a
        person), that read meeting the spend limit: held for a paused reading, a person's own work (CARD_KEY)."""
        self.use(b.DateCoder(busy(), view=busy()))
        answer = b.upload(self.client_for(uploader), labelled(words), batch=batch, workspace=self.ws.pk)
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        enc = Encounter.objects.get(pk=answer.json()['id'])
        self.run_queued()
        colleague = self.client_for(self.colleague)
        seen = colleague.get(f'/api/encounters/{enc.pk}').json()['date_read']
        again = colleague.post('/api/bulk/dates', content_type='application/json',
                               data=json.dumps({'items': [{'id': str(enc.pk), 'read_again': True, 'seen': seen}]}))
        self.assertEqual(again.json()['results'][0]['outcome'], 'reading', again.content[:300])
        self.use(quota_coder())
        self.run_queued()
        enc.refresh_from_db()
        self.assertEqual((enc.state, enc.user_values[bulk.DATE_READ_KEY]['reason'], bulk.CARD_KEY in enc.user_values),
                         (bulk.NEEDS_DATE, 'hold', True))
        return enc

    def stop(self, user, batch):
        answer = self.client_for(user).post('/api/bulk/dates', content_type='application/json',
                                            data=json.dumps({'items': [{'batch': str(batch), 'stop': True}]}))
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()['results']

    def test_r15s_2_an_automated_account_is_told_its_held_file_s_own_stop(self):
        """REFUTE-15's R15S-2: the automated account's batch Stop, its one file held from a colleague's card: told to
        stop it there - the Stop its page draws for the file, which it may press - never to choose Don't code it, an act
        refused to it (403) on a page that draws it no card."""
        batch = uuid.uuid4()
        enc = self.held_from_a_card(self.agent, 'AGENT HELD', batch)
        self.assertEqual(self.stop(self.agent, batch), [{'batch': str(batch), 'outcome': 'refused', 'reason': 'own_work',
                                                         'error': AGENT_HELD_ONE}])
        page = self.client_for(self.agent).get(f'/api/encounters/{enc.pk}').json()
        self.assertTrue(page['progress']['can_stop'], 'control: its page offers the account the file\'s Stop')
        stopped = self.client_for(self.agent).post(f'/api/encounters/{enc.pk}/stop', data='{}',
                                                   content_type='application/json')
        self.assertEqual(stopped.status_code, 200, 'control: the Stop the words name works for the account')

    def test_r15s_2_beside_a_file_it_stopped_too(self):
        """The same beside a file of the batch the Stop reached - a second file whose date read is still queued: it is
        stopped, and "One more of its files is held ...: stop it there." is said of the held one."""
        batch = uuid.uuid4()
        self.held_from_a_card(self.agent, 'AGENT HELD', batch)
        second = b.upload(self.client_for(self.agent), labelled('AGENT QUEUED'), batch=batch, workspace=self.ws.pk)
        self.assertEqual(second.status_code, 201, second.content[:300])  # its date job queued: nothing runs it here
        results = self.stop(self.agent, batch)
        self.assertEqual(results, [{'id': second.json()['id'], 'outcome': 'stopped'},
                                   {'batch': str(batch), 'outcome': 'refused', 'reason': 'own_work',
                                    'error': AGENT_HELD_MORE}])

    def test_a_person_keeps_their_words(self):
        """Pins what held on 63a1e1730 too: a person's batch Stop, the same file held from a colleague's card - its card's
        Don't code it, theirs to press."""
        batch = uuid.uuid4()
        self.held_from_a_card(self.reviewer, 'PERSON HELD', batch)
        self.assertEqual(self.stop(self.reviewer, batch), [{'batch': str(batch), 'outcome': 'refused', 'reason': 'own_work',
                                                            'error': HELD_ONE}])


# --- R15-PAGEMERGE-3: the console lists date reads under their own kind -----------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)
class ConsoleDateReadsTests(ReleaseCase):
    def rows(self, query=''):
        """The Activity page's rows for ``query``: (what, event, details) each, read from its table."""
        page = ops.admin_client(f.user(f'platform-operator-{uuid.uuid4().hex[:8]}')).get(f'/ops/activity{query}')
        self.assertEqual(page.status_code, 200)
        text = page.content.decode()
        rows = []
        for row in text.split('<tr>')[1:]:
            named = re.search(r'<td>([^<]*)<br><span class="muted mono">([^<]*)</span></td>', row)
            details = re.search(r'<td class="mono">([^<]*)</td></tr>', row)
            if named:
                rows.append((html.unescape(named.group(1)), html.unescape(named.group(2)),
                             html.unescape(details.group(1)) if details else ''))
        return text, rows

    def test_r15_pagemerge_3_a_file_s_date_reads_are_never_listed_as_coding_work(self):
        """REFUTE-15's R15-PAGEMERGE-3: one batch file whose two reads agree on its date - each read's token count, send
        and end are listed under the date reads' own kind, in their own words, and not under Coding reviews (on
        63a1e1730 Coding reviews listed six "Coding request" rows of the two reads, and Upload many none)."""
        self.use(agreeing_coder())
        answer = self.send(labelled('READ TWICE'), uuid.uuid4())
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.run_queued()
        enc = Encounter.objects.get(pk=answer.json()['id'])
        self.assertEqual(enc.user_values[bulk.DATE_READ_KEY]['source'], bulk.AGREED, 'control: the reads settled it')
        provider = list(models.AuditEvent.objects.filter(encounter=enc, event__startswith='provider.')
                        .values_list('event', 'data__purpose'))
        self.assertTrue(provider and all(purpose in dates.PURPOSES for _event, purpose in provider), provider)
        _text, coding = self.rows('?kind=coding')
        listed = [what for what, event, _details in coding if event.startswith('provider.')]
        self.assertEqual(listed, [], 'a date read listed among the coding reviews')
        self.assertIn('coding.round_queued', [event for _what, event, _details in coding], 'control: the coding view is read')
        text, own = self.rows('?kind=dates')
        self.assertIn('<option value="dates" selected>Date reads</option>', text, 'no kind of their own offered')
        words = sorted(what for what, event, _details in own if event.startswith('provider.'))
        self.assertEqual(len(words), len(provider), own)
        self.assertEqual(set(words), {DATE_READ_WORDS[event] for event, _purpose in provider})
        self.assertTrue(all('purpose date_' in details for _what, event, details in own if event.startswith('provider.')),
                        'a date read listed without its read named')
        _text, everything = self.rows()
        said = [what for what, event, _details in everything if event.startswith('provider.')]
        self.assertTrue(said and not set(said) & set(CODING_WORDS), f'a date read said as coding work: {said}')

    def test_a_coding_review_s_own_rows_stay_coding_work(self):
        """A coding review's provider rows (the coder's own purposes) keep their words and stay under Coding reviews -
        which pins what held on 63a1e1730 too - and are never listed among the date reads (a kind 63a1e1730 did not have:
        its page showed every row for it)."""
        coded = f.encounter(self.ws, self.reviewer)
        for event in ('provider.counting', 'provider.sending', 'provider.finished'):
            audit.record(self.ws, event, encounter=coded, purpose=jobs.PURPOSES[0])
        _text, coding = self.rows('?kind=coding')
        self.assertEqual(sorted(what for what, event, _d in coding if event.startswith('provider.')),
                         ['Coding request ended', 'Coding request sent', 'Token count requested'])
        _text, own = self.rows('?kind=dates')
        self.assertEqual([event for _what, event, _d in own if event.startswith('provider.')], [],
                         'a coding review\'s row listed among the date reads')
