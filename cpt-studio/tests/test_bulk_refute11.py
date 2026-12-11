"""The bulk upload's refutation 11 (the multi-lens workflow on 6a9d97326, repair 10's head: 0 HIGH, 5 MEDIUM, 6 LOW, none
refuted) and the lead's D652 - three rules, each swept by a test. The server's share, each test failing on 6a9d97326
unless it says it pins what held there too:
  rule (2), coding started from a document's own card is that document's work, not its batch's: what a person asks of one
          document - its date or its reads again from its "Needs your date" card, a later round (a colleague's answers,
          a corrected date), a Resume - never makes its batch run again (the owner's one batch at a time until it
          finishes, D636), is never reached by its batch's Stop, and is queued as a person's request (REFUTE-11's
          R11-PAGE-1, R11S-1 P1, P2 and P5, R11S-3: a card's Code it, a colleague's answers or a date's correction made a
          finished batch run again - the batch being uploaded cut file by file, a new batch refused, and the finished
          batch's Stop cancelled the colleague's round);
  the hold's release reads one batch of a person's at a time, the newest first, never while another batch of theirs
          runs (R11S-1 P7: the release read an earlier batch again and the upload going on was refused file by file;
          REFUTE-10's R10S-3: every held batch of a person's was read at once);
  R11S-4: a repeat of an attempt already stored, or a file the batch already holds, answers its document while another
          batch of the person's runs - the one-batch rule is read after the batch's own answers, under intake's locks
          (it answered 409 "another batch of yours is still being read", and the page named an uploaded file as not
          uploaded);
  R11-CARD-3: a page no browser's number holds exactly is served as none, so a card's ``seen`` comes back as it went
          (every press of its card was refused 'changed', for good).
Rule (1) and rule (3) are the page's (tests/frontend/bulk.test.cjs and app.test.cjs; in real Chromium
tests/test_bulk_layout_browser.py); the queue's half of rule (2) is in tests/test_bulk_queue.py. Synthetic notes;
DateCoder and FakeCoder fakes only - no provider is called; a worker's stage runs only where a test says so."""
import json
import threading
import uuid
from datetime import timedelta
from unittest import mock

from django.conf import settings
from django.db import connections
from django.db.models import F
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from studio import bulk, dates, jobs, maintenance, models, state
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_bulk_refute3 import busy, refused_for

Encounter, Job, Round = models.Encounter, models.Job, models.CodingRound
SEEN = dates.today_utc() - timedelta(days=80)
SEEN_US, SEEN_ISO = SEEN.strftime('%m/%d/%Y'), SEEN.isoformat()
# the sentence, written out (a tree without it fails on what it says, not on a missing name)
EVERY_FILE = 'is still being read or coded, so no file of another batch can be uploaded until it has finished.'
QUESTION = 'Was a biopsy taken from a separate site?'


def labelled(words):
    """A synthetic note whose date of service is printed with its label (reads A and B agree on it)."""
    return b.note(f'OPERATIVE REPORT {words} (synthetic)', 'Patient DOB: 01/02/1960', f'DOS: {SEEN_US}',
                  'Findings: synthetic.')


def plain(words):
    """A synthetic note with no date of service at all."""
    return b.note(f'{words} (synthetic)', 'Seen in clinic.', 'Assessment: synthetic.')


def agreeing_coder():
    return b.DateCoder(b.answered({'date': SEEN_ISO, 'quote': f'DOS: {SEEN_US}', 'page': 1}),
                       view=b.seen(SEEN_ISO, f'DOS: {SEEN_US}'))


def not_found_coder():
    return b.DateCoder(b.answered({'date': None, 'quote': None, 'page': None}), view=b.unseen())


def quota_coder():
    """The provider's spend limit: every read refused, and a hold set (as the coding path's own refusals set one)."""
    quota = refused_for('quota', 429, 'billing_error')
    return b.DateCoder(quota, view=quota, referee=quota)


class Case(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)
        self.colleague = f.member(self.ws)  # another reviewer of the practice
        self.names = {}

    def name(self, batch, words):
        self.names[str(batch)] = words
        return batch

    def send(self, data, batch, client=None, key=None):
        return b.upload(client or self.client, data, batch=batch, workspace=self.ws.pk, key=key)

    def made(self, data, batch, **kwargs):
        answer = self.send(data, batch, **kwargs)
        self.assertEqual(answer.status_code, 201, answer.content[:400])
        return Encounter.objects.get(pk=answer.json()['id'])

    def run_queued(self, kinds=(jobs.DATE,)):
        """Every queued job of ``kinds`` through the real stage, as the worker claims them (another kind is left queued)."""
        ran = []
        while True:
            job = jobs.claim_next()
            if job is None:
                return ran
            if job.kind not in kinds:
                Job.objects.filter(pk=job.pk).update(state=Job.QUEUED, started_at=None, attempts=job.attempts - 1)
                return ran
            ran.append((job.kind, jobs.run_job(job).result))

    def finish(self, batch):
        """Every job of ``batch``'s documents done: nothing of it is read or coded any more."""
        Job.objects.filter(**{f'encounter__user_values__{bulk.BATCH_KEY}': str(batch)}).update(
            state=Job.SUCCEEDED, finished_at=timezone.now())

    def running_names(self):
        """The person's batches that still run, by name (studio.bulk's own reader of the one-batch rule)."""
        return [self.names.get(item['batch'], item['batch']) for item in bulk._batches(self.reviewer)]

    def listed(self):
        """GET /api/bulk's running and going, by name."""
        body = self.client.get('/api/bulk').json()
        return (self.names.get((body['running'] or {}).get('batch'), body['running']),
                [self.names.get(item['batch'], item['batch']) for item in body['going']])

    def refused(self, answer):
        body = answer.json()
        details = body.get('details') or {}
        return answer.status_code, details.get('bulk'), self.names.get(details.get('batch'), details.get('batch'))

    def confirm(self, client=None, **item):
        # a date as the card sends it, with its press's record (the lead's D813 (4): b.pressed)
        answer = (client or self.client).post('/api/bulk/dates', data=json.dumps({'items': [b.pressed(item)]}),
                                              content_type='application/json')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()['results'][0]

    def shown(self, enc):
        """The document's date_read as its card is drawn from it (GET /api/encounters/<id>)."""
        return self.client.get(f'/api/encounters/{enc.pk}').json()['date_read']

    def waiting(self, words, batch):
        """A file of ``batch`` whose reads found no date: it waits for a person's date, its batch running no more."""
        self.use(not_found_coder())
        enc = self.made(plain(words), batch)
        self.run_queued()
        enc.refresh_from_db()
        self.assertEqual((enc.state, enc.user_values[bulk.DATE_READ_KEY]['reason']), (bulk.NEEDS_DATE, 'no_date'))
        return enc

    def coded_with_a_question(self, batch, words):
        """A file of ``batch`` whose date the reads settled and whose round 1 is done, asking one question - written in
        the shape studio.jobs stores (its job succeeded): its batch runs no more."""
        self.use(agreeing_coder())
        enc = self.made(labelled(words), batch)
        self.run_queued()
        round_ = Round.objects.get(encounter=enc)
        Round.objects.filter(pk=round_.pk).update(
            state=Round.DONE, codes=[{'line': 'L1', **r.row('45380', 'needs_answer', question=QUESTION)}],
            questions=[{'id': 'q1', 'text': QUESTION, 'codes': ['45380'], 'lines': ['L1'], 'source': 'reader'}],
            finished_at=timezone.now())
        Job.objects.filter(encounter=enc, kind=jobs.CODE).update(state=Job.SUCCEEDED, finished_at=timezone.now())
        state.refresh(enc)
        enc.refresh_from_db()
        self.assertIsNone(bulk.running(self.reviewer), 'control: the batch has finished')
        return enc

    def answered_by_the_colleague(self, enc):
        """The colleague answers the coded document's question: its next round is queued (theirs)."""
        colleague = self.client_for(self.colleague)
        question = colleague.get(f'/api/encounters/{enc.pk}').json()['questions'][0]['id']
        answer = colleague.post(f'/api/encounters/{enc.pk}/answers', content_type='application/json',
                                data=json.dumps({'answers': [{'question_id': question, 'text': 'No.'}]}))
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.assertTrue(Job.objects.filter(encounter=enc, kind=jobs.CODE, state=Job.QUEUED).exists())
        return answer


# --- rule (2): a card's act, a later round and a Resume are one document's own work -------------------------------------

class CardWorkTests(Case):
    def test_r11_page_1_a_card_s_code_it_on_an_earlier_batch_never_cuts_the_batch_being_uploaded(self):
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        earlier = self.waiting('FIRST ONE', first)
        self.assertIsNone(bulk.running(self.reviewer), 'control: a file waiting for a person does not run')
        self.use(agreeing_coder())
        self.assertEqual([self.send(labelled(f'SECOND {n}'), second).status_code for n in (1, 2)], [201, 201])
        # meanwhile (another tab, or the page's own Need your date) the person codes FIRST's file from its card
        self.assertEqual(self.confirm(id=str(earlier.pk), service_date=SEEN_ISO, seen=self.shown(earlier))['outcome'],
                         'started')
        self.assertTrue(Job.objects.filter(encounter=earlier, kind=jobs.CODE, state=Job.QUEUED).exists())
        self.assertEqual(self.running_names(), ['SECOND'], 'the card\'s coding made its finished batch run again')
        # the upload goes on: its next file, and its Try again, are taken
        self.assertEqual(self.send(labelled('SECOND 3'), second).status_code, 201,
                         'the person\'s own card act cut the batch they were uploading')
        self.assertEqual(self.listed(), ('SECOND', ['SECOND']))
        # SECOND finished: the next batch starts while the card's coding still runs - it is the document's own
        self.finish(second)
        self.assertEqual(self.listed(), (None, []))
        third = self.name(uuid.uuid4(), 'THIRD')
        self.assertEqual(self.send(labelled('THIRD 1'), third).status_code, 201)
        self.assertTrue(Job.objects.filter(encounter=earlier, kind=jobs.CODE, state=Job.QUEUED).exists())

    def test_a_card_s_code_it_and_read_again_are_never_reached_by_their_batch_s_stop(self):
        batch = self.name(uuid.uuid4(), 'FIRST')
        coded, again = self.waiting('FIRST CODED', batch), self.waiting('FIRST AGAIN', batch)
        values = dict(again.user_values)
        values[bulk.DATE_READ_KEY] = {**values[bulk.DATE_READ_KEY], 'reason': 'busy', 'not_made': ['busy']}
        Encounter.objects.filter(pk=again.pk).update(user_values=values)  # a read the API refused as busy
        self.assertEqual(self.confirm(id=str(coded.pk), service_date=SEEN_ISO, seen=self.shown(coded))['outcome'], 'started')
        self.assertEqual(self.confirm(id=str(again.pk), read_again=True, seen=self.shown(again))['outcome'], 'reading')
        self.assertEqual(self.running_names(), [], 'what the person asked of two documents made their batch run')
        stopped = self.confirm(batch=str(batch), stop=True)
        # (repair 12, REFUTE-12's R12S-3: the answer says what it did not reach - reason own_work, not nothing_to_stop)
        self.assertEqual((stopped['outcome'], stopped.get('reason')), ('refused', 'own_work'))
        self.assertTrue(Job.objects.filter(encounter=coded, kind=jobs.CODE, state=Job.QUEUED).exists(),
                        'the batch\'s Stop cancelled coding the person started from its card')
        self.assertTrue(Job.objects.filter(encounter=again, kind=jobs.DATE, state=Job.QUEUED).exists(),
                        'the batch\'s Stop cancelled reads the person asked for from its card')
        # each document's own Stop still reaches it (the one Stop of its page)
        self.assertEqual(self.client.post(f'/api/encounters/{coded.pk}/stop').status_code, 200)
        self.assertFalse(Job.objects.filter(encounter=coded, kind=jobs.CODE, state=Job.QUEUED).exists())

    def test_the_hold_release_s_reads_of_a_batch_stay_its_batch_s_work(self):
        """Pins what held on 6a9d97326 too: only a person's act takes a document over - the release's own reads of a held
        batch are the batch's work, so the batch runs while they do (the owner's D636)."""
        batch = self.name(uuid.uuid4(), 'FIRST')
        self.use(quota_coder())
        self.made(plain('FIRST HELD'), batch)
        self.run_queued()
        self.assertEqual(self.running_names(), [], 'control: a held file does not run (D641)')
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        maintenance.bulk_sweep()
        self.assertEqual(self.running_names(), ['FIRST'])


class LaterRoundTests(Case):
    def test_r11s_1_p2_a_colleague_s_answers_on_an_earlier_coded_document_never_cut_the_person_s_batch(self):
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        third = self.name(uuid.uuid4(), 'THIRD')
        coded = self.coded_with_a_question(first, 'FIRST ONE')
        self.use(agreeing_coder())
        self.assertEqual([self.send(labelled(f'SECOND {n}'), second).status_code for n in (1, 2)], [201, 201])
        self.answered_by_the_colleague(coded)
        self.assertEqual(self.send(labelled('SECOND 3'), second).status_code, 201,
                         'a colleague\'s answers cut the person\'s batch mid-upload')
        self.assertEqual(self.running_names(), ['SECOND'])
        self.finish(second)
        self.assertEqual(self.send(labelled('THIRD 1'), third).status_code, 201,
                         'a colleague\'s round on a finished batch\'s document refused the person\'s next batch')

    def test_r11s_3_a_batch_s_stop_never_reaches_a_round_another_member_asked_for(self):
        first = self.name(uuid.uuid4(), 'FIRST')
        coded = self.coded_with_a_question(first, 'FIRST ONE')
        self.answered_by_the_colleague(coded)
        self.assertEqual(self.listed(), (None, []), 'the colleague\'s round was offered as the person\'s batch going')
        stopped = self.confirm(batch=str(first), stop=True)
        self.assertEqual((stopped['outcome'], stopped.get('reason')), ('refused', 'own_work'))  # (repair 12: R12S-3)
        self.assertEqual(list(Round.objects.filter(encounter=coded).order_by('number').values_list('number', 'state')),
                         [(1, Round.DONE), (2, Round.QUEUED)], 'the batch\'s Stop cancelled the colleague\'s round')
        self.assertTrue(Job.objects.filter(encounter=coded, kind=jobs.CODE, state=Job.QUEUED).exists())

    def test_a_resume_of_a_batch_document_s_round_1_is_the_person_s_own_request(self):
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        self.use(agreeing_coder())
        enc = self.made(labelled('FIRST ONE'), first)
        self.run_queued()  # settled: its round 1 queued
        self.assertEqual(self.client.post(f'/api/encounters/{enc.pk}/stop').status_code, 200)
        self.assertIsNone(bulk.running(self.reviewer), 'control: its round stopped, the batch runs no more')
        self.assertEqual(self.client.post(f'/api/encounters/{enc.pk}/resume').status_code, 201)
        self.assertTrue(Job.objects.filter(encounter=enc, kind=jobs.CODE, state=Job.QUEUED,
                                           idempotency_key__contains=':resume:').exists())
        self.assertEqual(self.running_names(), [], 'a Resume made the finished batch run again')
        self.assertEqual(self.send(labelled('SECOND 1'), second).status_code, 201)


@override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))
class DateCorrectionTests(Case):
    def test_r11s_1_p5_a_date_correction_on_an_earlier_coded_document_never_cuts_the_person_s_batch(self):
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        gi = f.workspace('GI category (synthetic)', slug=f.GI).category  # a specialty: release 3's features on
        models.Workspace.objects.filter(pk=self.ws.pk).update(category=gi)
        coded = self.coded_with_a_question(first, 'FIRST ONE')
        self.assertTrue(self.client.get(f'/api/encounters/{coded.pk}').json().get('can_correct_date'))
        self.use(agreeing_coder())
        self.assertEqual([self.send(labelled(f'SECOND {n}'), second).status_code for n in (1, 2)], [201, 201])
        fixed = self.client_for(self.colleague).post(f'/api/encounters/{coded.pk}/answers', content_type='application/json',
                                                     data=json.dumps({'service_date': (SEEN - timedelta(days=1)).isoformat()}))
        self.assertEqual(fixed.status_code, 201, fixed.content[:300])
        self.assertEqual(self.send(labelled('SECOND 3'), second).status_code, 201,
                         'a colleague\'s date correction cut the person\'s batch mid-upload')
        self.assertEqual(self.running_names(), ['SECOND'])


# --- the hold's release: one batch of a person's at a time ------------------------------------------------------------

class HoldReleaseTests(Case):
    def held(self, batch, count, words):
        self.use(quota_coder())
        docs = [self.made(plain(f'{words} {n}'), batch) for n in range(count)]
        self.run_queued()
        self.assertTrue(all(Encounter.objects.get(pk=enc.pk).user_values[bulk.DATE_READ_KEY]['reason'] == 'hold'
                            for enc in docs))
        return docs

    def reading(self, docs):
        return [Encounter.objects.get(pk=enc.pk).state == bulk.READING for enc in docs]

    def release(self):
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        maintenance.bulk_sweep()  # the worker's next tick

    def left(self, batch, bounds):
        """Every file of ``batch`` stored - and sent (repair 13, REFUTE-13's R13S-1: bulk.SENT_EVENT) - ``bounds`` times
        the release's bound earlier (repair 12, REFUTE-12's R12S-1: a newer batch may still be sent until no file of it
        has been stored or sent for bulk.SENDING_SECONDS; the audit rows, written once, moved by this test alone through
        the table's base manager)."""
        Encounter.objects.filter(**{f'user_values__{bulk.BATCH_KEY}': str(batch)}).update(
            created_at=F('created_at') - timedelta(seconds=bounds * settings.SESSION_IDLE_MEMBER_SECONDS))
        models.AuditEvent._base_manager.filter(event='bulk.file_sent', data__batch=str(batch)).update(
            created_at=F('created_at') - timedelta(seconds=bounds * settings.SESSION_IDLE_MEMBER_SECONDS))

    def test_r11s_1_p7_a_hold_s_release_never_cuts_the_batch_being_uploaded(self):
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        earlier = self.held(first, 2, 'FIRST')
        self.assertIsNone(bulk.running(self.reviewer), 'control: held files do not run (D641)')
        mine = self.held(second, 2, 'SECOND')  # the person's next batch, uploading while the hold stands
        self.use(not_found_coder())
        self.release()
        self.assertEqual((self.reading(earlier), self.reading(mine)), ([False, False], [True, True]),
                         'the release read an earlier batch while the person\'s newest ran')
        self.assertEqual(self.running_names(), ['SECOND'])
        self.assertEqual(self.send(plain('SECOND 3'), second).status_code, 201,
                         'the release cut the batch the person was uploading')
        # once SECOND has finished - and, since it may still be sent, been left (repair 12, REFUTE-12's R12S-1) - the next
        # tick reads FIRST again
        self.run_queued()
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [False, False], 'FIRST read while SECOND may still be sent')
        self.left(first, 3), self.left(second, 1.1)
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [True, True])
        self.assertEqual(self.running_names(), ['FIRST'])

    def test_r10s_3_a_person_s_held_batches_are_read_again_one_at_a_time_the_newest_first(self):
        batches = [self.name(uuid.uuid4(), name) for name in ('A', 'B', 'C')]
        held = [self.held(batch, 2, name) for batch, name in zip(batches, 'ABC')]
        for batch, bounds in zip(batches, (4, 3, 2)):  # each upload left before the release (repair 12: R12S-1)
            self.left(batch, bounds)
        self.use(not_found_coder())
        self.release()
        self.assertEqual([self.reading(docs) for docs in held], [[False, False], [False, False], [True, True]],
                         'every held batch of one person was read again at once')
        maintenance.bulk_sweep()  # a tick while C is read: nothing more
        self.assertEqual(self.running_names(), ['C'])
        for expected in ('B', 'A'):
            self.run_queued()  # the batch read again finishes (its files wait for a person)
            maintenance.bulk_sweep()
            self.assertEqual(self.running_names(), [expected])
        self.run_queued()
        maintenance.bulk_sweep()
        self.assertEqual(self.running_names(), [])
        self.assertEqual(Encounter.objects.filter(state=bulk.NEEDS_DATE, **{
            f'user_values__{bulk.DATE_READ_KEY}__reason': 'hold'}).count(), 0, 'a held file was never read again')

    def test_another_person_s_held_batch_is_read_again_while_this_person_s_runs(self):
        """Pins what held on 6a9d97326 too: the rule is each person's own (another member's batch is read at once)."""
        mine, theirs = self.name(uuid.uuid4(), 'MINE'), self.name(uuid.uuid4(), 'THEIRS')
        self.use(quota_coder())
        other = b.upload(self.client_for(self.colleague), plain('THEIRS 1'), batch=theirs, workspace=self.ws.pk)
        self.assertEqual(other.status_code, 201)
        self.run_queued()
        self.use(agreeing_coder())
        self.made(labelled('MINE 1'), mine)  # this person's batch, being read when the hold is released
        self.release()
        self.assertEqual(Encounter.objects.get(pk=other.json()['id']).state, bulk.READING)

    def test_a_held_file_a_person_took_over_from_its_card_is_read_again_at_once(self):
        """A file whose reads a person asked for again from its card, refused by the hold, is that document's own work -
        read again at once, while the newest batch runs, and never counted as its batch running (on 6a9d97326 every held
        file was read at once, and these reads made FIRST run beside SECOND)."""
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        self.use(b.DateCoder(busy(), view=busy()))  # the API refused both reads as busy: they may be made again
        own = self.made(plain('FIRST OWN'), first)
        self.run_queued()
        own.refresh_from_db()
        self.assertEqual(own.user_values[bulk.DATE_READ_KEY]['reason'], 'busy')
        self.assertEqual(self.confirm(id=str(own.pk), read_again=True, seen=self.shown(own))['outcome'], 'reading')
        self.use(quota_coder())
        self.run_queued()  # its reads, sent again at the person's request, meet the hold
        own.refresh_from_db()
        self.assertEqual(own.user_values[bulk.DATE_READ_KEY]['reason'], 'hold')
        self.use(agreeing_coder())
        self.made(labelled('SECOND 1'), second)
        self.release()
        self.assertEqual(Encounter.objects.get(pk=own.pk).state, bulk.READING)
        self.assertEqual(self.running_names(), ['SECOND'])


class HoldReleaseRaceTests(r.CustomerCase, TransactionTestCase):
    """The release and a batch the person starts at that moment, both reading the one-batch rule at once (real threads;
    each read of it held until the other's, when both can be inside it): exactly one of the two runs - the release reads
    the rule under the person's account lock, the lock intake reads it under."""

    def test_a_release_and_a_new_batch_s_first_file_at_one_moment_run_one_batch(self):
        held, started = uuid.uuid4(), uuid.uuid4()
        client = self.client_for(self.reviewer)
        quota = refused_for('quota', 429, 'billing_error')
        self.use(b.DateCoder(quota, view=quota, referee=quota))
        made = b.upload(client, plain('HELD 1'), batch=held, workspace=self.ws.pk)
        self.assertEqual(made.status_code, 201, made.content[:200])
        job = jobs.claim_next()
        jobs.run_job(job)
        self.assertEqual(Encounter.objects.get(pk=made.json()['id']).user_values[bulk.DATE_READ_KEY]['reason'], 'hold')
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        start, inside, out = threading.Barrier(2), threading.Barrier(2, timeout=5), {}
        real = bulk.running

        def both_inside(*args, **kwargs):  # each read of the rule waits for the other's, when the other can be inside
            found = real(*args, **kwargs)
            try:
                inside.wait()
            except threading.BrokenBarrierError:
                pass
            return found

        def release():
            try:
                start.wait(timeout=30)
                out['release'] = bulk.read_held_again()
            except Exception as exc:  # noqa: BLE001 - reported as the result
                out['release'] = repr(exc)
            finally:
                connections.close_all()

        def upload():
            try:
                start.wait(timeout=30)
                out['upload'] = b.upload(self.client_for(self.reviewer), plain('STARTED 1'), batch=started,
                                         workspace=self.ws.pk).status_code
            except Exception as exc:  # noqa: BLE001 - reported as the result
                out['upload'] = repr(exc)
            finally:
                connections.close_all()
        with mock.patch.object(bulk, 'running', side_effect=both_inside):
            threads = [threading.Thread(target=release), threading.Thread(target=upload)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=120)
        self.assertIn((out.get('release'), out.get('upload')), ((1, 409), (0, 201)), out)
        self.assertEqual(len(bulk._batches(self.reviewer)), 1, f'two of one person\'s batches run at once: {out}')


# --- R11S-4: a repeat of an attempt, or a file the batch holds, answers its document --------------------------------------

class RepeatTests(Case):
    def test_r11s_4_a_repeat_of_a_stored_attempt_answers_its_document_while_another_batch_runs(self):
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        key, data = uuid.uuid4(), plain('FIRST ONE')  # the same bytes, sent twice (reportlab's PDFs differ call to call)
        self.use(not_found_coder())
        stored = self.made(data, first, key=key)  # its answer lost on the way back to the page, say
        self.run_queued()
        self.use(agreeing_coder())
        self.made(labelled('SECOND 1'), second)  # another tab's batch runs
        counts = lambda: (Encounter.objects.count(), Job.objects.count(), models.SourceFile.objects.count())  # noqa: E731
        before = counts()
        again = self.send(data, first, key=key)  # the page sends the same attempt again
        self.assertEqual((again.status_code, again.json()), (201, {'id': str(stored.pk)}),
                         'a stored file was answered as not uploaded')
        # the same bytes under another key (sent again after a sign-in): the batch already holds them
        held = self.send(data, first)
        self.assertEqual((held.status_code, held.json()), (200, {'id': str(stored.pk), 'already_uploaded': True}))
        self.assertEqual(counts(), before, 'something was made again')
        # a new file of FIRST is still refused while SECOND runs (the owner's D636, every file: R10S-2)
        refused = self.send(plain('FIRST TWO'), first)
        self.assertEqual(self.refused(refused), (409, 'batch_running', 'SECOND'))
        self.assertTrue(refused.json()['error'].endswith(EVERY_FILE), refused.json()['error'])
        self.assertEqual(counts(), before)


# --- R11-CARD-3: a page no browser number holds exactly ------------------------------------------------------------------

def as_a_browser_holds_it(value):
    """``value`` (JSON) as a page holds it and sends it back: every whole number through a JavaScript number (a double),
    so one beyond 2**53 comes back rounded."""
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, int):
        return int(float(value))
    if isinstance(value, list):
        return [as_a_browser_holds_it(item) for item in value]
    if isinstance(value, dict):
        return {key: as_a_browser_holds_it(item) for key, item in value.items()}
    return value


class PageBoundTests(Case):
    def waiting_with(self, page, words, settled=False):
        batch = uuid.uuid4()
        enc = self.waiting(words, batch)
        values = dict(enc.user_values)
        values[bulk.DATE_READ_KEY] = {
            'source': None, 'reason': 'unsure', 'found': [{'date': SEEN_ISO, 'quote': f'Seen {SEEN_US}', 'read': 'a'}],
            'suggested': {'date': SEEN_ISO, 'quote': f'DOS {SEEN_US}', 'page': page, 'read': 'c', 'why': 'The visit line.'}}
        Encounter.objects.filter(pk=enc.pk).update(user_values=values)
        return enc

    def test_r11_card_3_a_page_no_browser_number_holds_is_served_as_none_and_the_card_s_press_acts(self):
        beyond, largest = 2 ** 53 + 1, 2 ** 53 - 1
        enc, exact = self.waiting_with(beyond, 'BEYOND 1'), self.waiting_with(largest, 'LARGEST 1')
        self.assertIsNone(self.shown(enc)['suggested']['page'], 'a page the browser cannot hold was served')
        self.assertEqual(self.shown(exact)['suggested']['page'], largest, 'control: the largest exact page is served')
        listed = self.client.get(f'/api/bulk?batch={enc.user_values[bulk.BATCH_KEY]}&workspace={self.ws.pk}').json()
        self.assertIsNone(listed['documents'][0]['date']['suggested']['page'])
        for doc in (enc, exact):  # each card's press as the browser sends it back
            with self.subTest(page=self.shown(doc)['suggested']['page']):
                seen = as_a_browser_holds_it(self.shown(doc))
                self.assertEqual(self.confirm(id=str(doc.pk), service_date=SEEN_ISO, seen=seen)['outcome'], 'started',
                                 'a card nothing changed under was refused')

    def test_a_settled_date_s_page_is_bounded_too(self):
        enc = self.waiting_with(1, 'SETTLED 1')
        values = dict(Encounter.objects.get(pk=enc.pk).user_values)
        values[bulk.DATE_READ_KEY] = {'source': bulk.AGREED, 'reads': ['a', 'b'], 'quote': f'DOS: {SEEN_US}',
                                      'page': 2 ** 53 + 1}
        Encounter.objects.filter(pk=enc.pk).update(user_values=values)
        self.assertIsNone(self.shown(enc)['page'])
