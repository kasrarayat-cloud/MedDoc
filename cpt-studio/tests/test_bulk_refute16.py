"""The bulk upload's refutation 16 (the multi-lens workflow on 46087c798, repair 15's head: 14 CONFIRMED - 0 HIGH, 3
MEDIUM, 11 LOW) and the lead's D809 for repair 16. The server's share, each test failing on 46087c798 unless it says it
pins what held there too:
  D809 (3), D802's accepted hardening: the server records how a person's date was chosen - typed, their own date picked
          again, the readings' suggestion, a reading's date - beside the person and the version of the read it was
          chosen against; a pick the read it names does not offer is refused as a card that no longer shows it;
  R16S-2: the hold's release takes held files oldest first, practices taking turns and then their uploaders, so a
          practice's oldest held file never waits behind another practice's volume (on 46087c798 the release went
          through every practice's held files newest first: another practice's older file was read at tick 22 behind
          2,000 newer ones, at tick 64 behind 6,000) - the bound in ticks proved on the finding's shapes;
  R16S-1: a look at an uploader whose newer batch may not be being sent reads nothing of their history - their
          documents and their audit rows - and the rule read again for every file read again none either (on 46087c798
          each look read every document and every sent row of theirs: 79 s a tick at 20,000 earlier documents);
  R16-PAGEMERGE-4: a date read's reconciliation is listed under Date reads, never among the coding reviews;
  R16-PAGEMERGE-5: the Spending page's one-document figure counts what spend.document_costs counts - never a document
          with date reads alone;
  R16-PAGEMERGE-6: studio.dates says no more of the withdrawn pre-fill;
  R16-PAGEMERGE-7: CI's time limit leaves room over the job as measured.
The page's findings (D809 (1), (2), (4), (5): the card never drawn with a date in its box, a text box of the person's
typing alone, the focus after a double press, the house's rule on the coding page's Stop) are tests/frontend/'s and
tests/test_empty_box_browser.py's. Synthetic notes; DateCoder and FakeCoder fakes only - no provider is called; a
worker's stage runs only where a test says so."""
import html
import json
import re
import uuid
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.db.models import F
from django.test import override_settings
from django.utils import timezone

from studio import audit, bulk, console, dates, jobs, models, spend
from studio.fable import client as fable_client
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import operator as ops
from tests.test_bulk_refute11 import Case, plain, quota_coder
from tests.test_merge_r42_bulk import PLAIN_STATIC

Encounter, Job, Run, Round = models.Encounter, models.Job, models.ProviderRun, models.CodingRound
ROOT = Path(settings.BASE_DIR)
SUGGESTED, FOUND, TYPED = '2026-09-12', '2026-09-16', '2026-11-14'
NOTE = b.note('POST-OPERATIVE VISIT (synthetic)', 'Seen on 09/12/2026.', 'Date of surgery: 09/16/2026', 'Findings: synthetic.')


def unsure_coder():
    """Read A 09/12, read B 09/16 (they disagree); the referee unsure, its pick 09/12 - the card of rounds 14-16."""
    return b.DateCoder(b.answered({'date': SUGGESTED, 'quote': 'Seen on 09/12/2026.', 'page': 1}),
                       view=b.seen(FOUND, 'Date of surgery: 09/16/2026'),
                       referee=b.ruled(SUGGESTED, 'Seen on 09/12/2026.', sure=False, reason='Two dates are printed.'))


# --- D809 (3): how a person's date was chosen, recorded beside them and the read it was chosen against ---------------

class ChosenTests(Case):
    def waiting(self):
        """One batch file through the real date stage to its card: the referee's unsure 09/12 suggested, read B's 09/16
        among the readings' dates - and the card's seen, as the document page serves it."""
        self.use(unsure_coder())
        answer = self.send(NOTE, uuid.uuid4())
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.run_queued()
        enc = Encounter.objects.get(pk=answer.json()['id'])
        self.assertEqual((enc.state, enc.user_values[bulk.DATE_READ_KEY]['reason']), (bulk.NEEDS_DATE, 'unsure'))
        seen = self.client.get(f'/api/encounters/{enc.pk}').json()['date_read']
        self.assertEqual((seen['suggested']['date'], [item['date'] for item in seen['found']]), (SUGGESTED, [FOUND]))
        return enc, seen, enc.user_values[bulk.DATE_READ_KEY]['at']

    def code(self, enc, seen, date, chosen):
        return self.confirm(id=str(enc.pk), service_date=date, seen=seen, **({'chosen': chosen} if chosen else {}))

    def recorded(self, enc):
        enc.refresh_from_db()
        row = models.AuditEvent.objects.filter(encounter=enc, event=bulk.READ_EVENT).latest('created_at')
        return enc.user_values[bulk.DATE_READ_KEY], row.data

    def test_d809_3_a_typed_date_is_recorded_as_typed_beside_the_person_and_the_read_it_was_chosen_against(self):
        enc, seen, version = self.waiting()
        self.assertEqual(self.code(enc, seen, TYPED, 'typed')['outcome'], 'started')
        read, row = self.recorded(enc)
        self.assertEqual((read['source'], read['by'], read.get('chosen'), read.get('version'), enc.user_values['service_date']),
                         (bulk.PERSON, str(self.reviewer.pk), 'typed', version, TYPED))
        self.assertNotIn('read', read, 'a typed date is no reading\'s')
        self.assertEqual(row.get('chosen'), 'typed', 'the audit row does not say how the date was chosen')
        self.assertNotIn(TYPED, json.dumps(row), 'an audit row holds a date')

    def test_d809_3_the_suggestion_picked_is_recorded_as_the_readings_suggestion_with_its_reading(self):
        enc, seen, version = self.waiting()
        self.assertEqual(self.code(enc, seen, SUGGESTED, 'suggested')['outcome'], 'started')
        read, row = self.recorded(enc)
        self.assertEqual((read.get('chosen'), read.get('read'), read.get('version'), row.get('chosen')),
                         ('suggested', 'c', version, 'suggested'))

    def test_d809_3_a_reading_s_date_picked_is_recorded_with_its_reading(self):
        enc, seen, _version = self.waiting()
        self.assertEqual(self.code(enc, seen, FOUND, 'reading')['outcome'], 'started')
        read, _row = self.recorded(enc)
        self.assertEqual((read.get('chosen'), read.get('read')), ('reading', 'b'))

    def test_d809_3_the_person_s_own_date_picked_again_is_recorded_as_theirs(self):
        enc, seen, _version = self.waiting()
        self.assertEqual(self.code(enc, seen, TYPED, 'own')['outcome'], 'started')
        read, _row = self.recorded(enc)
        self.assertEqual((read.get('chosen'), read.get('read')), ('own', None))

    def test_d809_3_a_pick_the_read_does_not_offer_is_refused_as_changed_and_nothing_is_written(self):
        """A pick names a date of the read the card was drawn from: one that read does not offer - the suggestion's word
        beside another date, a reading's beside a date no reading gave - is a card that no longer shows the document,
        refused as changed, nothing written."""
        enc, seen, _version = self.waiting()
        for date, chosen in ((TYPED, 'suggested'), (TYPED, 'reading'), (SUGGESTED, 'reading')):
            with self.subTest(date=date, chosen=chosen):
                answer = self.code(enc, seen, date, chosen)
                self.assertEqual((answer['outcome'], answer.get('reason')), ('refused', 'changed'), answer)
                enc.refresh_from_db()
                self.assertEqual((enc.state, enc.user_values.get('service_date')), (bulk.NEEDS_DATE, None))

    def test_d809_3_an_unknown_way_is_refused_by_the_body_s_shape(self):
        """Pins what held on 46087c798 too (where every key but a date's was refused): a way that is not one of the four,
        or a way beside no date, is refused 400 before anything is read or written."""
        enc, seen, _version = self.waiting()
        for item in ({'id': str(enc.pk), 'service_date': TYPED, 'chosen': 'guessed', 'seen': seen},
                     {'id': str(enc.pk), 'service_date': TYPED, 'chosen': 1, 'seen': seen},
                     {'id': str(enc.pk), 'leave_out': True, 'chosen': 'typed', 'seen': seen}):
            with self.subTest(item=item):
                answer = self.client.post('/api/bulk/dates', data=json.dumps({'items': [item]}),
                                          content_type='application/json')
                self.assertEqual(answer.status_code, 400, answer.content[:300])
        enc.refresh_from_db()
        self.assertEqual(enc.state, bulk.NEEDS_DATE)

    def test_a_date_sent_without_a_way_is_recorded_as_before(self):
        """Restated for the lead's D813 (4) (it pinned that an item with no way - an API client, a page of an earlier
        build within its reload - was taken as before, its date the person's): a date sent without how it was chosen
        cannot be checked as the person's choice on the card, so it is refused as unchecked - nothing settled, no way
        guessed (tests/test_bulk_refute16b.py holds the rest of D813 (4))."""
        enc, seen, _version = self.waiting()
        item = {'id': str(enc.pk), 'service_date': TYPED, 'seen': seen, 'press': b.press(TYPED)}  # no way: as it was sent
        answer = self.client.post('/api/bulk/dates', data=json.dumps({'items': [item]}), content_type='application/json')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        self.assertEqual((answer.json()['results'][0]['outcome'], answer.json()['results'][0].get('reason')),
                         ('refused', 'unchecked'))
        enc.refresh_from_db()
        self.assertEqual((enc.state, enc.user_values.get('service_date'), bulk.READ_EVENT in set(
            models.AuditEvent.objects.filter(encounter=enc).values_list('event', flat=True))), (bulk.NEEDS_DATE, None, False))


# --- R16S-2: the release takes held files oldest first, practices taking turns, then uploaders -------------------------

class FairReleaseTests(Case):
    def setUp(self):
        super().setUp()
        if isinstance(getattr(bulk, '_held_cursor', None), dict):
            bulk._held_cursor.clear()  # the release's memory is the worker's own: each test starts as a worker that just started
        self.asked = []

        def read_again(encounter, *args, **kwargs):  # the release's order alone: which file it asks, and when
            self.asked.append(encounter.pk)
            Encounter.objects.filter(pk=encounter.pk).update(state=bulk.READING)
            return {'outcome': 'reading'}
        patcher = mock.patch.object(bulk, 'read_again', side_effect=read_again)
        patcher.start()
        self.addCleanup(patcher.stop)

    def held(self, ws, people, files, minutes):
        """One held batch of ``files`` files for each of ``people`` new reviewers of ``ws``, stored ``minutes`` ago (each
        person's a second apart), held as a hold leaves a batch: what the release reads of them is only their uploader,
        batch, practice and time. [[pk, ...] a person]"""
        made = []
        for n in range(people):
            person, batch = f.member(ws), str(uuid.uuid4())
            rows = Encounter.objects.bulk_create([
                Encounter(workspace=ws, title=f'Synthetic held {n}.{k}', created_by=person, state=bulk.NEEDS_DATE,
                          user_values={bulk.BATCH_KEY: batch, 'insurance': 'medicare',
                                       bulk.DATE_READ_KEY: {'source': None, 'reason': 'hold', 'found': [], 'suggested': None}})
                for k in range(files)])
            Encounter.objects.filter(pk__in=[row.pk for row in rows]).update(
                created_at=timezone.now() - timedelta(minutes=minutes, seconds=n))
            made.append([row.pk for row in rows])
        return made

    def tick_of(self, pk, ticks):
        """The tick, of at most ``ticks``, at which the release first asked for ``pk`` to be read again, or None."""
        for tick in range(1, ticks + 1):
            before = len(self.asked)
            bulk.read_held_again()
            if pk in self.asked[before:]:
                return tick
        return None

    def test_r16s_2_another_practice_s_oldest_held_file_is_read_again_at_the_first_tick_behind_100_reviewers(self):
        """REFUTE-16's R16S-2: practice A's 100 reviewers hold a batch of 20 files each (30 minutes ago); practice B's one
        held file is the oldest (2 hours ago). The practices take turns, oldest first: B's file is read again at the first
        tick - the bound, ceil(2 practices / 4 turns a tick) = 1 (on 46087c798: tick 22, behind all 2,000 of A's)."""
        self.held(self.ws, 100, 20, 30)
        [[other]] = self.held(self.other_ws, 1, 1, 120)
        self.assertEqual(self.tick_of(other, 3), 1, 'another practice\'s oldest held file waited behind this one\'s volume')

    def test_r16s_2_and_behind_300_reviewers(self):
        """The same with 300 reviewers in practice A (6,000 held files): still the first tick (on 46087c798: tick 64)."""
        self.held(self.ws, 300, 20, 30)
        [[other]] = self.held(self.other_ws, 1, 1, 120)
        self.assertEqual(self.tick_of(other, 3), 1, 'another practice\'s oldest held file waited behind this one\'s volume')

    def test_practices_take_turns_whatever_their_age(self):
        """Practice A's three batches of 20 are the oldest; B's one file and C's one file are newer. A tick of 21 looks
        reads one of A's batches whole; the next tick turns to B and C before A's next batch - a practice's files never
        wait behind another practice's older volume either. (Pins what held on 46087c798, which read the newest first;
        a release that only reads the oldest first reads B's at tick 4 - repair 16's mutation proof.)"""
        a_files = self.held(self.ws, 3, 20, 180)
        [[b_file]] = self.held(self.other_ws, 1, 1, 60)
        third = f.workspace('A third practice (synthetic)')
        [[c_file]] = self.held(third, 1, 1, 30)
        with mock.patch.object(bulk, 'HELD_LOOKS', 21):
            ticks = []
            for _ in range(2):
                bulk.read_held_again()
                ticks.append(set(self.asked))
        self.assertTrue({b_file, c_file} <= ticks[-1], 'a newer practice waited behind another practice\'s older batches')
        self.assertGreaterEqual(len(set(self.asked) & {pk for batch in a_files for pk in batch}), 20,
                                'control: practice A\'s oldest batch was read too')

    def test_every_practice_is_reached_within_the_stated_bound(self):
        """Nine practices, one reviewer's batch of 20 held in each, all as old: a tick completes at least four turns
        (HELD_LOOKS 100, a turn at most one look and 20 files), so every practice's first file is read again within
        ceil(9 / 4) = 3 ticks - and never one file twice. (Pins what held on 46087c798 too: 95 files a tick.)"""
        practices = [self.ws, self.other_ws] + [f.workspace(f'Practice {n} (synthetic)') for n in range(7)]
        firsts = [self.held(ws, 1, 20, 60)[0] for ws in practices]
        for _ in range(3):
            bulk.read_held_again()
        self.assertEqual([batch[0] in self.asked for batch in firsts], [True] * len(practices),
                         'a practice was not reached within the bound')
        self.assertEqual(len(self.asked), len(set(self.asked)), 'a file was asked twice')

    def test_one_batch_of_a_person_s_at_a_time_the_newer_first_whatever_the_turns(self):
        """Pins what held on 46087c798 too: a person's two held batches in one practice, among other people's - the newer
        is read again first, and the older not in the same tick (it waits until the newer has finished)."""
        person = f.member(self.ws)
        older, newer = [], []
        for minutes, out in ((90, older), (60, newer)):
            batch = str(uuid.uuid4())
            rows = Encounter.objects.bulk_create([
                Encounter(workspace=self.ws, title='Synthetic own', created_by=person, state=bulk.NEEDS_DATE,
                          user_values={bulk.BATCH_KEY: batch, 'insurance': 'medicare',
                                       bulk.DATE_READ_KEY: {'source': None, 'reason': 'hold', 'found': [], 'suggested': None}})
                for _ in range(3)])
            Encounter.objects.filter(pk__in=[row.pk for row in rows]).update(created_at=timezone.now() - timedelta(minutes=minutes))
            out.extend(row.pk for row in rows)
        self.held(self.ws, 3, 2, 120)
        bulk.read_held_again()
        self.assertTrue(set(newer) <= set(self.asked), 'the newer batch was not read again')
        self.assertFalse(set(older) & set(self.asked), 'the older batch was read again beside the newer one')


# --- R16S-1: a look reads nothing of the uploader's history ------------------------------------------------------------

class HistoryCostTests(Case):
    def setUp(self):
        super().setUp()
        if isinstance(getattr(bulk, '_held_cursor', None), dict):
            bulk._held_cursor.clear()

    def history(self, person, count):
        """``count`` earlier finished bulk documents of ``person``'s, a batch of 20 each, sent and read long ago: each
        with its sent row, its date job and its code job done."""
        rows = []
        for start in range(0, count, 20):
            batch = str(uuid.uuid4())
            rows += Encounter.objects.bulk_create([
                Encounter(workspace=self.ws, title='Synthetic earlier', created_by=person, state='ready',
                          user_values={bulk.BATCH_KEY: batch, 'insurance': 'medicare',
                                       bulk.DATE_READ_KEY: {'source': bulk.AGREED, 'reads': ['a', 'b']}})
                for _ in range(min(20, count - start))])
            for _ in range(min(20, count - start)):
                bulk.note_sent(person, self.ws, batch)
        long_ago = timezone.now() - timedelta(days=3)
        Encounter.objects.filter(pk__in=[row.pk for row in rows]).update(created_at=long_ago)
        models.AuditEvent._base_manager.filter(actor=person, event=bulk.SENT_EVENT).update(created_at=long_ago)
        back = timedelta(days=3)
        models.RateWindow.objects.filter(key=str(person.pk)).update(
            window_start=F('window_start') - back, last_at=F('last_at') - back)
        return rows

    def held_upload(self, person, words):
        """A batch of ``person``'s whose one file's date read met the provider's spend limit - held - its send long ago."""
        self.use(quota_coder())
        batch = uuid.uuid4()
        answer = b.upload(self.client_for(person), plain(words), batch=batch, workspace=self.ws.pk)
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.run_queued()
        enc = Encounter.objects.get(pk=answer.json()['id'])
        self.assertEqual(enc.user_values[bulk.DATE_READ_KEY]['reason'], 'hold')
        long_ago, back = timezone.now() - timedelta(hours=2), timedelta(hours=2)
        Encounter.objects.filter(pk=enc.pk).update(created_at=long_ago)
        models.AuditEvent._base_manager.filter(actor=person, event=bulk.SENT_EVENT, data__batch=str(batch)).update(
            created_at=long_ago)
        models.RateWindow.objects.filter(key=str(person.pk), window_start__gte=timezone.now() - timedelta(minutes=30)).update(
            window_start=F('window_start') - back, last_at=F('last_at') - back)
        return enc

    def test_r16s_1_a_look_at_an_uploader_with_nothing_sent_lately_reads_nothing_of_their_history(self):
        """REFUTE-16's R16S-1: an uploader with 60 earlier documents - each sent and read long ago - and one held batch,
        nothing else of theirs going. The tick reads the file again without reading their documents (bulk._batches) or
        their sent rows (bulk._sent_groups): neither in the look nor in the rule read again under their lock (on
        46087c798 both were read for the look and again for every file, so a look's cost grew with their history)."""
        person = f.member(self.ws)
        self.history(person, 60)
        held = self.held_upload(person, 'HELD WITH A HISTORY')
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        calls = []
        real_batches, real_groups = bulk._batches, bulk._sent_groups

        def batches(user, *args, **kwargs):
            calls.append(('documents', user.pk))
            return real_batches(user, *args, **kwargs)

        def groups(user, *args, **kwargs):
            calls.append(('sent rows', user.pk))
            return real_groups(user, *args, **kwargs)
        with mock.patch.object(bulk, '_batches', side_effect=batches), \
                mock.patch.object(bulk, '_sent_groups', side_effect=groups):
            self.assertEqual(bulk.read_held_again(), 1)
        self.assertEqual(Encounter.objects.get(pk=held.pk).state, bulk.READING, 'control: the held file was read again')
        self.assertEqual(calls, [], 'a look read the uploader\'s history')

    def test_r16s_1_who_sent_lately_is_still_read_by_the_whole_rule(self):
        """Pins what held on 46087c798 too (R12S-1, kept): an uploader who sent a file of a newer batch just now - their
        page may still be sending it - keeps their held batch waiting: the rule reads them whole."""
        person = f.member(self.ws)
        held = self.held_upload(person, 'HELD WHILE SENDING')
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        bulk.note_sent(person, self.ws, uuid.uuid4())  # a newer batch's file, refused on its own
        self.assertEqual(bulk.read_held_again(), 0)
        self.assertEqual(Encounter.objects.get(pk=held.pk).state, bulk.NEEDS_DATE)

    def test_a_file_of_a_newer_batch_sent_while_the_release_reads_stops_the_rest(self):
        """Pins what held on 46087c798 too (REFUTE-12's R12S-2, REFUTE-13's R13S-1, kept): the release reads the rule again
        under the uploader's lock for every file it reads again - a file of a newer batch of theirs sent meanwhile, refused
        on its own (nothing of it stored), keeps the rest of the held batch waiting, since that batch may still be sent.
        Repair 16's look reads the whole rule again once the person's counter of files sent has moved."""
        person = f.member(self.ws)
        batch, client = uuid.uuid4(), self.client_for(person)
        self.use(quota_coder())
        made = [b.upload(client, plain(f'HELD {n}'), batch=batch, workspace=self.ws.pk) for n in (1, 2, 3)]
        self.assertEqual([m.status_code for m in made], [201] * 3, [m.content[:200] for m in made])
        self.run_queued()
        held = [m.json()['id'] for m in made]
        self.assertEqual(Encounter.objects.filter(pk__in=held, **{f'user_values__{bulk.DATE_READ_KEY}__reason': 'hold'}).count(), 3)
        back = timedelta(hours=2)  # sent long ago: nothing of the person's sent lately at the look
        Encounter.objects.filter(pk__in=held).update(created_at=F('created_at') - back)
        models.AuditEvent._base_manager.filter(actor=person, event=bulk.SENT_EVENT).update(created_at=F('created_at') - back)
        models.RateWindow.objects.filter(key=str(person.pk)).update(window_start=F('window_start') - back, last_at=F('last_at') - back)
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        real, asked = bulk.read_again, []

        def read_again(encounter, *args, **kwargs):
            asked.append(str(encounter.pk))
            answer = real(encounter, *args, **kwargs)
            if len(asked) == 1:  # the person's other tab sends a file of a new batch, refused on its own
                bulk.note_sent(person, self.ws, uuid.uuid4())
            return answer
        with mock.patch.object(bulk, 'read_again', side_effect=read_again):
            queued = bulk.read_held_again()
        self.assertEqual((queued, len(asked)), (1, 1), 'the release read on while a newer batch of the person\'s may be sent')
        self.assertEqual(Encounter.objects.filter(pk__in=held, state=bulk.NEEDS_DATE).count(), 2)

    def test_the_running_batches_read_from_the_work_queued_are_those_the_one_batch_rule_reads(self):
        """The release reads which of an uploader's batches still run from the work queued or running (never their
        documents): the same batches studio.bulk._batches gives, in every state that decides it - a date read queued
        or running; a first round queued; a Resume's round and a later round not; a file taken over from its card not;
        a destroyed one not; a date job still running beside a file already waiting for its person not."""
        person = f.member(self.ws)

        def doc(state=bulk.READING, **values):
            enc = f.encounter(self.ws, person, title='Synthetic run')
            f.paste(enc, person)
            enc.refresh_from_db()
            batch = str(uuid.uuid4())
            Encounter.objects.filter(pk=enc.pk).update(state=state, user_values={bulk.BATCH_KEY: batch, **values})
            enc.refresh_from_db()
            return enc, batch

        def job(enc, kind, state=Job.QUEUED, key=''):
            return jobs.enqueue(kind, encounter=enc, revision=enc.current_revision, key=key or f'{kind}:{enc.pk}:{uuid.uuid4()}',
                                requested_by=person) and Job.objects.filter(encounter=enc, kind=kind).update(state=state)
        cases = {}
        enc, batch = doc()
        job(enc, jobs.DATE)
        cases['a date read queued'] = (batch, True)
        enc, batch = doc()
        job(enc, jobs.DATE, Job.RUNNING)
        cases['a date read running'] = (batch, True)
        enc, batch = doc(state='processing')
        jobs.start_round(enc, enc.current_revision, Round.UPLOAD, person)
        cases['a first round queued'] = (batch, True)
        enc, batch = doc(state='processing', **{bulk.CARD_KEY: {'act': 'date'}})
        jobs.start_round(enc, enc.current_revision, Round.UPLOAD, person)
        cases['taken over from its card'] = (batch, False)
        enc, batch = doc()
        job(enc, jobs.DATE)
        Encounter.objects.filter(pk=enc.pk).update(destroyed_at=timezone.now())
        cases['destroyed'] = (batch, False)
        enc, batch = doc(state=bulk.NEEDS_DATE)
        job(enc, jobs.DATE, Job.RUNNING)
        cases['a date job still running beside a file waiting for its person'] = (batch, False)
        enc, batch = doc(state='processing')
        job(enc, jobs.CODE, key=f'{jobs.CODE}:{enc.pk}:resume:{uuid.uuid4()}')
        cases['a Resume\'s round'] = (batch, False)
        expected = {item['batch'] for item in bulk._batches(person)}
        self.assertTrue(callable(getattr(bulk, '_running_batches', None)), 'no reader of the running batches from the work queued')
        found = bulk._running_batches(person)
        self.assertEqual(found, expected)
        for name, (batch, runs) in cases.items():
            with self.subTest(name):
                self.assertEqual(batch in found, runs)


# --- R16-PAGEMERGE-4: a date read's reconciliation is a date read's ----------------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)
class ConsoleReconciledTests(Case):
    def rows(self, query=''):
        """The Activity page's rows for ``query``: (what, event, details) each, read from its table (as
        tests/test_bulk_refute15.py reads them)."""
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

    def test_r16_pagemerge_4_a_date_read_s_reconciliation_is_listed_under_date_reads_never_coding(self):
        """REFUTE-16's R16-PAGEMERGE-4: read A's send fails with no answer known (unknown), and an operator records its
        reconciliation - listed under Date reads, in their own words, never among the coding reviews (on 46087c798
        Coding reviews listed it as 'Unknown run reconciled', and Date reads did not)."""
        self.use(b.DateCoder(ConnectionError('synthetic: no answer'), view=b.unseen()))
        answer = self.send(plain('NOT ANSWERED'), uuid.uuid4())
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.run_queued()
        enc = Encounter.objects.get(pk=answer.json()['id'])
        run = Run.objects.get(encounter=enc, purpose=dates.DATE_READER)
        self.assertEqual(run.state, Run.UNKNOWN, 'control: read A\'s outcome is not known')
        operator = f.user(f'platform-operator-{uuid.uuid4().hex[:8]}')
        self.assertTrue(jobs.reconcile(enc, run, operator, 'The vendor console shows one request (synthetic).'))
        _text, coding = self.rows('?kind=coding')
        self.assertNotIn('provider.reconciled', [event for _what, event, _details in coding],
                         'a date read\'s reconciliation listed among the coding reviews')
        _text, own = self.rows('?kind=dates')
        reconciled = [(what, details) for what, event, details in own if event == 'provider.reconciled']
        self.assertEqual(len(reconciled), 1, own)
        self.assertEqual(reconciled[0][0], 'Date read reconciled')
        self.assertIn('purpose date_reader', reconciled[0][1])

    def test_a_coding_run_s_reconciliation_stays_coding_work(self):
        """Pins what held on 46087c798 too: a coding run's reconciliation is listed under Coding reviews, in release 4.2's
        words, and never among the date reads."""
        enc = f.encounter(self.ws, self.reviewer)
        f.paste(enc, self.reviewer)
        enc.refresh_from_db()
        run = Run.objects.create(encounter=enc, revision=enc.current_revision, provider='anthropic', adapter_version='x',
                                 request_body={}, contexts=[], state=Run.UNKNOWN, sent=True, purpose=jobs.READER,
                                 endpoint=fable_client.ENDPOINT, started_at=timezone.now())
        operator = f.user(f'platform-operator-{uuid.uuid4().hex[:8]}')
        self.assertTrue(jobs.reconcile(enc, run, operator, 'The vendor console shows one request (synthetic).'))
        _text, coding = self.rows('?kind=coding')
        self.assertEqual([what for what, event, _details in coding if event == 'provider.reconciled'],
                         ['Unknown run reconciled'])
        _text, own = self.rows('?kind=dates')
        self.assertEqual([event for _what, event, _details in own if event == 'provider.reconciled'], [])


# --- R16-PAGEMERGE-5: one document on the Spending page is a document coded ------------------------------------------

class SpendingDocumentTests(Case):
    def test_r16_pagemerge_5_a_document_with_date_reads_alone_is_no_document_on_the_spending_page(self):
        """REFUTE-16's R16-PAGEMERGE-5: one document coded (a coding run and a date read), one left out after its two date
        reads: the Spending page's one-document figure counts the one document spend.document_costs counts - the
        billing console's average - never the left-out one (on 46087c798: counted 2, the median halved)."""
        now = timezone.now()

        def document(title):
            enc = f.encounter(self.ws, self.reviewer, title=title)
            f.paste(enc, self.reviewer)
            enc.refresh_from_db()
            return enc

        def run(enc, purpose, output_tokens):
            return Run.objects.create(encounter=enc, revision=enc.current_revision, provider='anthropic',
                                      adapter_version='x', request_body={}, contexts=[], state=Run.SUCCEEDED, sent=True,
                                      purpose=purpose, endpoint=fable_client.ENDPOINT, started_at=now,
                                      usage={'input_tokens': 2_000, 'output_tokens': output_tokens})
        coded, left = document('Coded (synthetic)'), document('Left out (synthetic)')
        run(coded, jobs.READER, 40_000)
        run(coded, dates.DATE_READER, 1_000)
        run(left, dates.DATE_READER, 1_000)
        run(left, dates.DATE_VIEWER, 1_000)
        Encounter.objects.filter(pk=left.pk).update(state=bulk.LEFT_OUT)
        costs = spend.document_costs(30)
        figure = console.spending(range_='30d')['upload']['document']
        self.assertEqual(len(costs), 1, 'control: the billing console\'s reader counts the coded document alone')
        self.assertEqual((figure['count'], figure['median']), (1, console.dollars(costs[0])),
                         'the Spending page counted a document never coded')

    def test_a_document_of_unknown_cost_is_left_out_by_both(self):
        """Pins what held on 46087c798 too: a coded document with a run of unknown cost is left out of both figures, and
        counted among the documents left out."""
        now = timezone.now()
        enc = f.encounter(self.ws, self.reviewer, title='Unknown (synthetic)')
        f.paste(enc, self.reviewer)
        enc.refresh_from_db()
        Run.objects.create(encounter=enc, revision=enc.current_revision, provider='anthropic', adapter_version='x',
                           request_body={}, contexts=[], state=Run.UNKNOWN, sent=True, purpose=jobs.READER,
                           endpoint=fable_client.ENDPOINT, started_at=now)
        upload = console.spending(range_='30d')['upload']
        self.assertEqual((spend.document_costs(30), upload['document']['count'], upload['documents_left_out']), ([], 0, 1))


# --- R16-PAGEMERGE-6 and R16-PAGEMERGE-7: words and the CI's room ------------------------------------------------------

class WordsTests(Case):
    def test_r16_pagemerge_6_studio_dates_says_nothing_of_the_withdrawn_pre_fill(self):
        """REFUTE-16's R16-PAGEMERGE-6: studio.dates' module text and offer()'s say the suggestion is the first date to
        pick, never one filled in (the lead's D799), and name the card's act as the card names it - Don't code it."""
        text = (ROOT / 'studio' / 'dates.py').read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'(?i)pre-?filled', text), [])
        self.assertNotIn('Leave out', text)
        self.assertIn('the first date to pick', dates.offer.__doc__)

    def test_r16_pagemerge_7_ci_s_limit_is_twice_the_job_as_measured(self):
        """REFUTE-16's R16-PAGEMERGE-7: cpt-studio.yml's limit for the job is about twice the longest job measured on this
        branch (80.6 minutes, run 48011272225), with the runs it was measured on in its comment (on 46087c798 the limit
        was 90 minutes, 11 minutes over a 79-minute job)."""
        workflow = ROOT.parent / '.github' / 'workflows' / 'cpt-studio.yml'
        if not workflow.is_file():
            self.skipTest('the tree holds no .github folder here, so there is no workflow to read')
        text = workflow.read_text(encoding='utf-8')
        [limit] = re.findall(r'(?m)^    timeout-minutes: (\d+)$', text)
        self.assertGreaterEqual(int(limit), 160)
        for run in ('48011272225', '48264904108', '48137555256'):
            self.assertIn(run, text)
