"""The bulk upload's refutation 14 (the multi-lens workflow on 15569d6ec, repair 13's head: 11 CONFIRMED - 1 HIGH, 4
MEDIUM, 6 LOW) and the lead's direction for repair 14 (D794). The server's share, each test failing on 15569d6ec unless
it says it pins what held there too:
  R14S-1: a hold's release reaches every held file in bounded time - the window of a tick counts the files it reads
          again, never the ones that wait for their uploader's other batch (on 15569d6ec it looked at the 500 newest held
          files of the whole installation alone: while their uploaders' newer batches went on - a refused file each 14
          minutes was enough - an older held file, another practice's, was never read again);
  R14S-2: a batch's Stop whose files are read or coded at a person's request in a practice where its person is no longer
          a member says it could not be stopped from here (it said nothing of the batch was being read or coded while a
          colleague's round of it was queued there);
  R14-PAGE-4: ... and says a held file it does not reach - one a person took over from its card - is held, its card's
          Don't code it the way to end it (it said "still being read or coded ... stop it there" of a file neither read
          nor coded, whose page draws no Stop);
  R14-MERGE-1: the operator console's Activity names every event the bulk upload writes in plain words - kept on the
          page, whose every audit event it shows (ARCHITECTURE.md), the row a file of a batch sent among them: what the
          release's rule reads (it showed bulk.file_sent, and six more of the upload's events, by their raw names).
The page's findings are tests/frontend/'s (the class R14-CARD-1..3 closed by the lead's D799 since - the card's box
empty - met in real Chromium by tests/test_empty_box_browser.py, restating repair 14's guard test, removed with the guard
- and the release reaching every held file bounded a tick by tests/test_bulk_refute15.py). Synthetic notes; DateCoder and
FakeCoder fakes only - no provider is called; a worker's stage runs only where a test says so."""
import ast
import html
import json
import re
import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.db.models import F
from django.test import override_settings
from django.utils import timezone

from studio import bulk, console, jobs, maintenance, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import operator as ops
from tests.support import rounds as r
from tests.test_bulk_refute3 import busy
from tests.test_bulk_refute11 import Case, labelled, not_found_coder, plain, quota_coder
from tests.test_merge_r42_bulk import PLAIN_STATIC

Encounter, Job, Round = models.Encounter, models.Job, models.CodingRound
WINDOW = 500  # bulk.read_held_again's own: the most files one tick reads again
# the sentences, written out (a tree without them fails on what it says, not on a missing name)
NOTHING = 'Nothing of this batch was being read or coded, and it takes no more files.'
ACCESS = 'This batch is in a practice where you are no longer a member, so it could not be stopped from here.'
OWN_ONE = ('Nothing of this batch was stopped, and it takes no more files. One of its files is still being read or coded, '
           "at a person's request on its own page: stop it there.")
ROLE_ONE = ('Nothing of this batch was stopped, and it takes no more files. One of its files is still being read or coded, '
            "at a person's request on its own page; your role in Gastroenterology no longer lets you stop it.")
HELD_ONE = ('Nothing of this batch was stopped, and it takes no more files. One of its files is held for a paused '
            "reading, at a person's request on its own page: choose Don't code it there to end it.")
HELD_MORE = ("One more of its files is held for a paused reading, at a person's request on its own page: choose Don't "
             'code it there to end it.')
HELD_ROLE = ('Nothing of this batch was stopped, and it takes no more files. One of its files is held for a paused '
             "reading, at a person's request on its own page; your role in Gastroenterology no longer lets you end it.")
BOTH = ('Nothing of this batch was stopped, and it takes no more files. One of its files is still being read or coded, '
        "at a person's request on its own page: stop it there. One more of its files is held for a paused reading, at a "
        "person's request on its own page: choose Don't code it there to end it.")


def release(by):
    """Every standing hold released by ``by`` (as the operator console records it), and none left."""
    jobs.release_holds(user=by, note='synthetic: the spend limit was raised')
    assert not jobs.standing_holds().exists(), 'a hold still stands'


# --- R14S-1: the release reaches every held file, however many newer ones wait for their uploaders -------------------

class WindowTests(Case):
    def held_upload(self, user, ws, words, batch):
        """One file of ``batch`` uploaded to ``ws`` by ``user`` through the real API, its date read refused by the
        provider's spend limit: held (a hold stands)."""
        self.use(quota_coder())
        answer = b.upload(self.client_for(user), plain(words), batch=batch, workspace=ws.pk)
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.run_queued()
        enc = Encounter.objects.get(pk=answer.json()['id'])
        self.assertEqual((enc.state, enc.user_values[bulk.DATE_READ_KEY]['reason']), (bulk.NEEDS_DATE, 'hold'))
        return enc

    def older(self, enc, minutes):
        """``enc`` stored - and its batch's sends noted (bulk.SENT_EVENT) - ``minutes`` earlier than it was."""
        Encounter.objects.filter(pk=enc.pk).update(created_at=timezone.now() - timedelta(minutes=minutes))
        models.AuditEvent._base_manager.filter(event=bulk.SENT_EVENT, data__batch=enc.user_values[bulk.BATCH_KEY]).update(
            created_at=timezone.now() - timedelta(minutes=minutes))

    def held_batches(self, by, ws, batches, files, minutes):
        """``batches`` batches of ``files`` files each of ``by``'s in ``ws``, held as a hold leaves a batch's files (waiting
        for their date, reason 'hold'), stored ``minutes`` ago - written at once: the release reads of each only its
        uploader, batch, practice and time."""
        rows = []
        for _ in range(batches):
            batch = str(uuid.uuid4())
            rows += [Encounter(workspace=ws, title=f'Synthetic held {n}', created_by=by, state=bulk.NEEDS_DATE,
                               user_values={bulk.BATCH_KEY: batch, 'insurance': 'medicare',
                                            bulk.DATE_READ_KEY: {'source': None, 'reason': 'hold', 'found': [],
                                                                 'suggested': None}}) for n in range(files)]
        made = Encounter.objects.bulk_create(rows)
        Encounter.objects.filter(pk__in=[row.pk for row in made]).update(
            created_at=timezone.now() - timedelta(minutes=minutes))
        return [row.pk for row in made]

    def still_sending(self, by, ws):
        """A newer batch of ``by``'s whose page may still be sending it: one file of it sent just now, refused on its own
        (repair 13's note of every file sent, stored or not) - so ``by``'s older held batches wait for it (D652 (2))."""
        bulk.note_sent(by, ws, uuid.uuid4())

    def still_held(self, pks):
        return Encounter.objects.filter(pk__in=pks, state=bulk.NEEDS_DATE,
                                        **{f'user_values__{bulk.DATE_READ_KEY}__reason': 'hold'}).count()

    def test_r14s_1_another_practice_s_held_file_past_the_window_is_read_again_at_the_first_tick(self):
        """REFUTE-14's T1: another practice's file held first; five reviewers of this practice then hold five batches of
        21 files each - more files than the window - and after the release each goes on sending a new batch (a file
        refused each time). Their held batches wait for them; the older file is another person's, read at once."""
        victim = self.held_upload(self.outsider, self.other_ws, 'ANOTHER PRACTICE', uuid.uuid4())
        self.older(victim, 120)
        uploaders = [f.member(self.ws) for _ in range(5)]
        waiting = [pk for person in uploaders for pk in self.held_batches(person, self.ws, 5, 21, 60)]
        self.assertGreater(len(waiting), WINDOW)
        release(self.reviewer)
        for person in uploaders:
            self.still_sending(person, self.ws)
        self.assertIsNone(bulk.running(self.outsider), 'control: nothing of the outsider\'s runs')
        self.assertIsNone(bulk.sending(self.outsider, victim.user_values[bulk.BATCH_KEY]), 'control: nor may be sent')
        maintenance.bulk_sweep()  # the worker's next tick
        self.assertEqual(Encounter.objects.get(pk=victim.pk).state, bulk.READING,
                         'another practice\'s held file was left behind the window of newer held files')
        self.assertEqual(self.still_held(waiting), len(waiting), 'control: each uploader\'s held batches wait for them')

    def test_r14s_1_another_uploader_s_held_file_of_the_same_practice_too(self):
        """The same, the older file another reviewer's of this very practice."""
        victim = self.held_upload(self.colleague, self.ws, 'A COLLEAGUE', uuid.uuid4())
        self.older(victim, 90)
        uploaders = [f.member(self.ws) for _ in range(3)]
        waiting = [pk for person in uploaders for pk in self.held_batches(person, self.ws, 9, 20, 45)]
        self.assertGreater(len(waiting), WINDOW)
        release(self.reviewer)
        for person in uploaders:
            self.still_sending(person, self.ws)
        maintenance.bulk_sweep()
        self.assertEqual(Encounter.objects.get(pk=victim.pk).state, bulk.READING,
                         'a colleague\'s held file was left behind the window of newer held files')
        self.assertEqual(self.still_held(waiting), len(waiting))

    def test_r14s_1_the_window_counts_the_files_read_again_and_every_one_is_reached_tick_by_tick(self):
        """Seven held files of seven people, nothing else of theirs going, under twelve newer held files whose uploaders
        go on sending: a window of three reads three each tick - the newest first - and the third tick the last of them
        (on 15569d6ec the window held the twelve, and none of the seven was ever read)."""
        self.use(quota_coder())
        people = [f.member(self.ws) for _ in range(7)]
        seven = [self.held_upload(person, self.ws, f'ONE OF SEVEN {n}', uuid.uuid4()) for n, person in enumerate(people)]
        for n, enc in enumerate(seven):
            self.older(enc, 200 - n)  # the newest of them the last made
        busy_people = [f.member(self.ws) for _ in range(3)]
        waiting = [pk for person in busy_people for pk in self.held_batches(person, self.ws, 2, 2, 30)]
        release(self.reviewer)
        for person in busy_people:
            self.still_sending(person, self.ws)
        reached = []
        for _ in range(3):
            self.assertLessEqual(bulk.read_held_again(limit=3), 3)
            reached.append(sum(Encounter.objects.get(pk=enc.pk).state == bulk.READING for enc in seven))
        self.assertEqual(reached, [3, 6, 7], 'a held file was not reached in its turn')
        self.assertEqual([Encounter.objects.get(pk=enc.pk).state == bulk.READING for enc in seven[-3:]], [True] * 3,
                         'the newest first')
        self.assertEqual(self.still_held(waiting), len(waiting))

    def test_each_person_s_own_newer_batch_still_keeps_their_older_held_batch_waiting(self):
        """Pins what held on 15569d6ec too: the rule is each person's own (D652 (2)) - their own newer batch going on
        keeps their older held batch waiting, whatever the window."""
        mine = self.held_upload(self.reviewer, self.ws, 'MINE', uuid.uuid4())
        self.older(mine, 60)
        release(self.reviewer)
        self.still_sending(self.reviewer, self.ws)
        maintenance.bulk_sweep()
        self.assertEqual(Encounter.objects.get(pk=mine.pk).state, bulk.NEEDS_DATE)


# --- R14S-2 and R14-PAGE-4: a batch's Stop says what is true of the files it does not reach ---------------------------

class StopWordsTests(Case):
    def setUp(self):
        super().setUp()
        self.owner = f.member(self.ws, role=models.Membership.OWNER)
        self.second = f.workspace('Second practice (synthetic)')
        models.Membership.objects.create(user=self.reviewer, workspace=self.second, role=models.Membership.REVIEWER)

    def stop(self, batch):
        answer = self.client.post('/api/bulk/dates', content_type='application/json',
                                  data=json.dumps({'items': [{'batch': str(batch), 'stop': True}]}))
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()['results']

    def access_off(self):
        """An owner of Gastroenterology turns the person's access there off (studio.api's member access); they still
        review in a second practice, so POST /api/bulk/dates is taken."""
        answer = self.client_for(self.owner).post(f'/api/members/{self.reviewer.pk}/access',
                                                  content_type='application/json', data=json.dumps({'active': False}))
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        self.assertFalse(models.Membership.objects.get(user=self.reviewer, workspace=self.ws).active)

    def viewer_now(self):
        models.Membership.objects.filter(user=self.reviewer, workspace=self.ws).update(role=models.Membership.VIEWER)

    def colleague_s_round(self, batch):
        coded = self.coded_with_a_question(batch, 'FIRST ONE')
        self.answered_by_the_colleague(coded)
        return coded

    def run_dates_of(self, enc):
        """``enc``'s own queued date jobs through the real stage, each claimed as the worker claims one (RUNNING, one
        attempt more) - whatever else waits in the queue (an older job, a colleague's round, would come first)."""
        for job in Job.objects.filter(encounter=enc, kind=jobs.DATE, state=Job.QUEUED).order_by('created_at'):
            Job.objects.filter(pk=job.pk).update(state=Job.RUNNING, started_at=timezone.now(), attempts=F('attempts') + 1)
            jobs.run_job(Job.objects.get(pk=job.pk))

    def held_from_its_card(self, batch, words):
        """A file of ``batch`` its person took over from its card (Read again), whose read then met a hold."""
        self.use(b.DateCoder(busy(), view=busy()))
        enc = self.made(labelled(words), batch)
        self.run_dates_of(enc)
        self.assertEqual(self.confirm(id=str(enc.pk), read_again=True, seen=self.shown(enc))['outcome'], 'reading')
        self.use(quota_coder())
        self.run_dates_of(enc)
        enc.refresh_from_db()
        self.assertEqual((enc.state, enc.user_values[bulk.DATE_READ_KEY]['reason'], bulk.CARD_KEY in enc.user_values),
                         (bulk.NEEDS_DATE, 'hold', True))
        return enc

    def test_r14s_2_a_colleague_s_round_where_the_person_is_no_longer_a_member_could_not_be_stopped_from_here(self):
        """REFUTE-14's V1: the batch's one file, a colleague's round of it queued; the person's access there turned off."""
        first = self.name(uuid.uuid4(), 'FIRST')
        coded = self.colleague_s_round(first)
        self.access_off()
        self.assertEqual(self.stop(first), [{'batch': str(first), 'outcome': 'refused', 'reason': 'batch_access',
                                             'error': ACCESS}], 'the Stop said nothing of the batch was read or coded')
        self.assertTrue(Job.objects.filter(encounter=coded, kind=jobs.CODE, state=Job.QUEUED).exists(),
                        'control: the colleague\'s round still goes')

    def test_r14s_2_the_same_with_the_colleague_s_round_running_when_the_stop_lands(self):
        """REFUTE-14's V1b: the round claimed by the worker (RUNNING) as the Stop lands."""
        first = self.name(uuid.uuid4(), 'FIRST')
        coded = self.colleague_s_round(first)
        self.access_off()
        self.use(f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)),
                             checker=f.succeeded(r.checker_message(r.CHECKER))))
        job = jobs.claim_next()
        self.assertEqual((job.encounter_id, job.kind), (coded.pk, jobs.CODE))
        self.assertEqual(self.stop(first)[0]['reason'], 'batch_access')
        jobs.run_job(job)

    def test_r14s_2_a_held_file_taken_over_from_its_card_where_the_person_is_no_longer_a_member(self):
        first = self.name(uuid.uuid4(), 'FIRST')
        self.held_from_its_card(first, 'FIRST OWN')
        self.access_off()
        self.assertEqual(self.stop(first), [{'batch': str(first), 'outcome': 'refused', 'reason': 'batch_access',
                                             'error': ACCESS}])

    def test_nothing_running_where_the_person_is_no_longer_a_member_is_nothing_to_stop(self):
        """Pins what held on 15569d6ec too (REFUTE-14's C4): there, the batch's sentence is true."""
        first = self.name(uuid.uuid4(), 'FIRST')
        self.coded_with_a_question(first, 'FIRST ONE')  # the colleague never answers: nothing is queued
        self.access_off()
        self.assertEqual(self.stop(first), [{'batch': str(first), 'outcome': 'refused', 'reason': 'nothing_to_stop',
                                             'error': NOTHING}])

    def test_a_viewer_and_a_reviewer_of_the_practice_keep_their_words(self):
        """Pins what held on 15569d6ec too (REFUTE-14's C1 and C2: R13S-3's words, and a reviewer's)."""
        first = self.name(uuid.uuid4(), 'FIRST')
        self.colleague_s_round(first)
        self.assertEqual(self.stop(first)[0]['error'], OWN_ONE)
        self.viewer_now()
        self.assertEqual(self.stop(first)[0]['error'], ROLE_ONE)

    def test_r14_page_4_a_held_file_taken_over_from_its_card_is_said_held_its_card_s_choice_named(self):
        """REFUTE-14's R14-PAGE-4: the file is neither read nor coded, and its page draws no Stop - Don't code it, on its
        card, ends it (the lead's D652 (1))."""
        first = self.name(uuid.uuid4(), 'FIRST')
        own = self.held_from_its_card(first, 'FIRST OWN')
        self.assertEqual(self.stop(first), [{'batch': str(first), 'outcome': 'refused', 'reason': 'own_work',
                                             'error': HELD_ONE}], 'a held file was said read or coded, to stop there')
        page = self.client.get(f'/api/encounters/{own.pk}').json()
        self.assertEqual((page['state'], page['date_read']['reason'], page['permissions']['can_review']),
                         (bulk.NEEDS_DATE, 'hold', True), 'control: its page draws the card, whose Don\'t code it ends it')
        self.assertEqual(self.confirm(id=str(own.pk), leave_out=True, seen=self.shown(own))['outcome'], 'left_out')

    def test_r14_page_4_beside_a_file_it_stopped_and_beside_a_file_still_coded(self):
        first = self.name(uuid.uuid4(), 'FIRST')
        self.held_from_its_card(first, 'FIRST OWN')
        self.use(quota_coder())
        theirs = self.made(plain('FIRST HELD'), first)  # the batch's own file, held by the same hold
        self.run_queued()
        self.assertEqual(self.stop(first), [{'id': str(theirs.pk), 'outcome': 'stopped'},
                                            {'batch': str(first), 'outcome': 'refused', 'reason': 'own_work',
                                             'error': HELD_MORE}])
        second = self.name(uuid.uuid4(), 'SECOND')
        release(self.reviewer)  # the first batch's hold ended: a standing hold refuses a read, and Read again
        self.colleague_s_round(second)
        self.held_from_its_card(second, 'SECOND OWN')
        self.assertEqual(self.stop(second), [{'batch': str(second), 'outcome': 'refused', 'reason': 'own_work',
                                              'error': BOTH}])

    def test_r14_page_4_where_the_person_s_role_no_longer_lets_them_end_it(self):
        first = self.name(uuid.uuid4(), 'FIRST')
        self.held_from_its_card(first, 'FIRST OWN')
        self.viewer_now()
        self.assertEqual(self.stop(first)[0]['error'], HELD_ROLE)


# --- R14-MERGE-1: every event the bulk upload writes is in plain words on the console's Activity --------------------

def written_events():
    """Every audit event name studio/bulk.py writes (audit.record's second argument: a literal, or a name of the
    module's), read from the code itself."""
    tree = ast.parse(Path(bulk.__file__).read_text(encoding='utf-8'))
    out = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'record'
                and isinstance(node.func.value, ast.Name) and node.func.value.id == 'audit' and len(node.args) >= 2):
            event = node.args[1]
            out.add(event.value if isinstance(event, ast.Constant) else getattr(bulk, event.id))
    return out


@override_settings(STORAGES=PLAIN_STATIC)
class ActivityWordsTests(Case):
    def test_r14_merge_1_every_event_the_bulk_upload_writes_has_its_plain_words(self):
        events = written_events()
        self.assertTrue({bulk.SENT_EVENT, bulk.STOP_EVENT, bulk.AGAIN_EVENT, bulk.LEFT_OUT_EVENT, bulk.READ_EVENT,
                         bulk.NEEDED_EVENT, bulk.QUEUED_EVENT} <= events, sorted(events))
        unlabelled = sorted(event for event in events if not console.EVENT_LABELS.get(event, '').strip()
                            or console.EVENT_LABELS[event] == event)
        self.assertEqual(unlabelled, [], 'an event of the bulk upload is shown by its raw name')

    def test_r14_merge_1_a_batch_s_files_sent_read_in_plain_words_on_the_activity_page(self):
        batch = uuid.uuid4()
        self.use(not_found_coder())
        self.assertEqual(self.send(labelled('STORED'), batch).status_code, 201)
        refused = b.upload(self.client, b'synthetic plain text, not a PDF', batch=batch, workspace=self.ws.pk,
                           name='synthetic-note.txt', media='text/plain')
        self.assertEqual(refused.status_code, 400)
        self.assertEqual(models.AuditEvent.objects.filter(event=bulk.SENT_EVENT, workspace=self.ws).count(), 2)
        page = ops.admin_client(f.user('platform-operator')).get('/ops/activity').content.decode()
        rows = [(html.unescape(what), html.unescape(event)) for what, event in
                re.findall(r'<td>([^<]*)<br><span class="muted mono">([^<]*)</span></td>', page)]
        self.assertIn(('Document added', 'encounter.created'), rows, 'control: the table is read')
        sent = [what for what, event in rows if event == bulk.SENT_EVENT]
        self.assertNotIn(bulk.SENT_EVENT, sent, 'a row shown by its raw name')
        words = console.EVENT_LABELS.get(bulk.SENT_EVENT, '(none)')
        self.assertEqual(sent, [words] * 2)
        listed = ops.admin_client(f.user('platform-operator-2')).get('/ops/activity?kind=bulk').content.decode()
        self.assertEqual(len(re.findall(re.escape(f'<td>{html.escape(words)}<br>'), listed)), 2,
                         'no kind of the Activity page lists the upload\'s rows')
