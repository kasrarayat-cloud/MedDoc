"""The bulk upload's refutation 12 (the multi-lens workflow on 170cbfaf8, main's release 4.2 merged in: 0 HIGH, 3 MEDIUM,
10 LOW, one refuted) and the lead's direction for repair 12. The server's share, each test failing on 170cbfaf8 unless it
says it pins what held there too:
  R12S-1 (MEDIUM): a hold's release reads an older held batch again only once no newer batch of its uploader's may still
          be sent - one stopped, full, of a closed practice or of one where its person no longer uploads is not, nor one
          no file of which was stored for bulk.SENDING_SECONDS (a member's idle limit, 15 minutes): so an upload paused
          part-way (offline, late, a limit, a session, a file to look at) goes on when its person goes on, and an upload
          plainly left holds the older batch no longer (on 170cbfaf8 the next tick read the older batch whenever nothing of
          the person's ran at that instant, and the upload's next files were refused 409 naming it);
  R12S-2 (LOW): the release reads the one-batch rule again for every file of a batch (on 170cbfaf8, once a file of a
          batch was read again, its later files skipped the rule: a batch the person started in that moment and the held
          batch ran at once);
  R12S-3 and R12-PAGE-2 (LOW): a batch's Stop says what is true of its files read or coded at a person's request on
          their own pages (a card's act, a colleague's round, a Resume - D652 (2): never reached by it) - never "Nothing of
          this batch was being read or coded" while they are, and beside the files it stopped, how many it did not reach;
  R12-PAGE-4 (LOW): a held file's words are true of a file a person took over from its card too (read again at once
          when reading resumes): in its turn - never "once no other batch of its uploader's is being read or coded";
  R12-MERGE-2 (LOW): a file the practice chose not to code (release 4.1's Don't code it, D572: "To code it, upload it
          again") is taken again in a batch, as the bulk upload's own left-out file is - never answered "uploaded
          earlier";
  R12-MERGE-3 (LOW): the reports - the PDF and the Excel file's About - name a corrected date's first date by where it
          came from, as the page does: read from the note, or entered by a person; never "entered at upload" for a batch
          file, which carries no date at upload.
R12-MERGE-1 is tests/test_merge_r42_bulk.py's own (its settles run); the page's findings are tests/frontend/'s.
Synthetic notes; DateCoder and FakeCoder fakes only - no provider is called; a worker's stage runs only where a test
says so."""
import io
import json
import re
import threading
import uuid
import zipfile
from datetime import timedelta
from unittest import mock

from django.conf import settings
from django.db import connections
from django.db.models import F
from django.test import TestCase, TransactionTestCase, override_settings
from pypdf import PdfReader

from studio import bulk, jobs, maintenance, models, physician_report, session_store, state
from studio.fable import client as fable_client
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_bulk_refute3 import busy, refused_for
from tests.test_bulk_refute11 import (SEEN, SEEN_ISO, Case, agreeing_coder, labelled, not_found_coder, plain,
                                      quota_coder)
from tests.test_merge_r42_bulk import KNEE_NOTE, PLAIN_STATIC, other

Encounter, Job, Round = models.Encounter, models.Job, models.CodingRound
# the words, written out (a tree without them fails on what it says, not on a missing name)
# (restated for REFUTE-13's R13-PAGE-5: said of whoever does it - a viewer and an automated account read it too)
HELD_WORDS = ('The date of service of this document is read again by itself, in its turn, once reading dates resumes on '
              'this installation, and its coding starts if the readings settle it. To keep that from happening, a person '
              'who reviews in this practice gives its date, or chooses Don\'t code it, under Needs your date.')
OWN_ONE = ('Nothing of this batch was stopped, and it takes no more files. One of its files is still being read or coded, '
           'at a person\'s request on its own page: stop it there.')
OWN_TWO = ('Nothing of this batch was stopped, and it takes no more files. 2 of its files are still being read or coded, '
           'at a person\'s request on their own pages: stop each there.')
MORE_ONE = 'One more of its files is still being read or coded, at a person\'s request on its own page: stop it there.'
NOTHING = 'Nothing of this batch was being read or coded, and it takes no more files.'


def back(batch, minutes):
    """Every file of ``batch`` stored - and sent (repair 13, REFUTE-13's R13S-1: bulk.SENT_EVENT) - ``minutes`` earlier
    than it was: the clock moved on, without waiting for it (the audit rows, written once, moved by this test alone
    through the table's base manager)."""
    Encounter.objects.filter(**{f'user_values__{bulk.BATCH_KEY}': str(batch)}).update(
        created_at=F('created_at') - timedelta(minutes=minutes))
    models.AuditEvent._base_manager.filter(event='bulk.file_sent', data__batch=str(batch)).update(
        created_at=F('created_at') - timedelta(minutes=minutes))


# --- R12S-1: the release never cuts an upload that may still be sent, and never waits for one left ----------------------

class ReleaseTests(Case):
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

    def test_the_bound_is_a_member_s_idle_limit(self):
        """Pins the bound (what held on 170cbfaf8 had none): a member's idle limit, 15 minutes - longer than any wait the
        page tells its person, the nginx limit's 'a few minutes' and its own 3 minutes for an answer."""
        self.assertEqual(getattr(bulk, 'SENDING_SECONDS', None), settings.SESSION_IDLE_MEMBER_SECONDS)
        self.assertEqual(settings.SESSION_IDLE_MEMBER_SECONDS, 15 * 60)

    def test_r12s_1_an_upload_paused_part_way_after_the_release_goes_on_and_the_older_batch_waits_for_it(self):
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        self.use(not_found_coder())
        older = plain('ALREADY AMONG THE PRACTICE S DOCUMENTS')
        self.made(older, self.name(uuid.uuid4(), 'EARLIER'))  # an earlier batch of the practice's, long finished
        self.run_queued()
        earlier = self.held(first, 2, 'FIRST')
        self.release()
        self.use(not_found_coder())
        self.made(plain('SECOND 1'), second)  # the person's next batch, begun after the release
        held_back = self.send(older, second)  # its file 2: the practice holds it (MONEY-1) - kept for "anyway"
        self.assertEqual((held_back.status_code, held_back.json()['details']['bulk']), (409, bulk.UPLOADED_EARLIER))
        maintenance.bulk_sweep()  # a tick while its first file is read: FIRST waits (D636)
        self.assertEqual((self.reading(earlier), self.running_names()), ([False, False], ['SECOND']))
        self.run_queued()  # SECOND's stored file is read (it waits for a person); the upload paused before its next file
        self.assertEqual(self.running_names(), [], 'control: nothing of the person\'s runs at this instant')
        maintenance.bulk_sweep()  # the worker's next tick
        self.assertEqual(self.reading(earlier), [False, False], 'the release read FIRST while SECOND may still be sent')
        self.assertEqual(self.listed(), (None, []))
        # the upload goes on - its next files (Try again), and Upload these again anyway - each taken
        self.assertEqual(self.send(plain('SECOND 2'), second).status_code, 201,
                         'the release cut the batch the person was uploading')
        anyway = b.upload(self.client, older, batch=second, workspace=self.ws.pk, again='yes')
        self.assertEqual(anyway.status_code, 201, anyway.content[:300])
        self.assertEqual(self.send(plain('SECOND 3'), second).status_code, 201)
        self.assertEqual(self.reading(earlier), [False, False])

    def test_r12s_1_an_upload_left_longer_than_the_bound_holds_the_older_batch_no_longer(self):
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        earlier = self.held(first, 2, 'FIRST')
        self.release()
        self.use(not_found_coder())
        self.made(plain('SECOND 1'), second)
        self.run_queued()  # SECOND's file read: it waits for a person, and no file of SECOND comes after it
        minutes = settings.SESSION_IDLE_MEMBER_SECONDS // 60  # (bulk.SENDING_SECONDS)
        back(first, 3 * minutes)  # FIRST stays the older batch, its files stored well before SECOND's
        back(second, minutes - 1)  # a minute inside the bound: SECOND may still be sent
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [False, False], 'control: SECOND may still be sent, so FIRST waits')
        back(second, 2)  # a minute past it: plainly left
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [True, True], 'an upload left for good held the older batch')
        self.assertEqual(self.running_names(), ['FIRST'])
        # SECOND's file sent after the bound meets FIRST read: refused, naming it (one batch at a time, D636)
        self.assertEqual(self.refused(self.send(plain('SECOND 2'), second)), (409, 'batch_running', 'FIRST'))

    def test_a_newer_batch_stopped_by_its_person_is_waited_for_no_longer(self):
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        earlier = self.held(first, 2, 'FIRST')
        self.release()
        self.use(not_found_coder())
        self.made(plain('SECOND 1'), second)
        self.run_queued()
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [False, False], 'control: SECOND may still be sent')
        self.assertEqual(self.confirm(batch=str(second), stop=True)['outcome'], 'refused')  # nothing ran: recorded
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [True, True], 'a stopped batch held the older one')

    @override_settings(BULK_FILES_PER_BATCH=2)
    def test_a_newer_batch_holding_every_file_a_batch_takes_is_waited_for_no_longer(self):
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        earlier = self.held(first, 2, 'FIRST')
        self.release()
        self.use(not_found_coder())
        self.made(plain('SECOND 1'), second)
        self.run_queued()
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [False, False], 'control: SECOND may still be sent')
        self.made(plain('SECOND 2'), second)  # the batch is full: no file of it can be sent any more
        self.run_queued()
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [True, True], 'a full batch held the older one')

    def test_r12s_1_every_older_held_batch_waits_for_the_upload_then_each_is_read_in_turn_the_newest_first(self):
        oldest, older = self.name(uuid.uuid4(), 'OLDEST'), self.name(uuid.uuid4(), 'OLDER')
        second = self.name(uuid.uuid4(), 'SECOND')
        first_docs, then_docs = self.held(oldest, 1, 'OLDEST'), self.held(older, 1, 'OLDER')
        self.release()
        self.use(not_found_coder())
        self.made(plain('SECOND 1'), second)
        for n in (2, 3, 4):  # the upload goes on file by file, each read and waiting for a person before the next
            self.run_queued()
            maintenance.bulk_sweep()
            self.assertEqual(self.send(plain(f'SECOND {n}'), second).status_code, 201,
                             f'SECOND {n}: an older held batch was read while the upload went on')
            self.assertEqual((self.reading(first_docs), self.reading(then_docs)), ([False], [False]))
        self.run_queued()
        minutes = settings.SESSION_IDLE_MEMBER_SECONDS // 60  # (bulk.SENDING_SECONDS)
        back(oldest, 4 * minutes), back(older, 3 * minutes), back(second, minutes + 1)  # SECOND left since
        maintenance.bulk_sweep()
        self.assertEqual((self.reading(first_docs), self.reading(then_docs)), ([False], [True]), 'the newest first')
        self.run_queued()  # OLDER read: its file waits for a person
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(first_docs), [True])

    def test_r12s_1_a_batch_begun_during_the_hold_and_paused_after_the_release_goes_on(self):
        """REFUTE-12's verifier's V2: repair 11's own P7 shape, its upload paused once the release had read it."""
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        earlier = self.held(first, 2, 'FIRST')
        mine = self.held(second, 2, 'SECOND')  # the person's next batch, uploading while the hold stood
        self.use(not_found_coder())
        self.release()
        maintenance.bulk_sweep()
        self.assertEqual((self.reading(earlier), self.reading(mine)), ([False, False], [True, True]))
        self.run_queued()  # SECOND's files read: they wait for a person; the upload paused
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [False, False], 'the release read FIRST while SECOND may still be sent')
        self.assertEqual(self.send(plain('SECOND 3'), second).status_code, 201, 'the release cut SECOND part-way')

    def test_r12s_1_an_upload_whose_file_was_coded_goes_on_too(self):
        """REFUTE-12's verifier's V3: SECOND's first file settled and coded rather than waiting for a person."""
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        earlier = self.held(first, 2, 'FIRST')
        self.release()
        self.use(agreeing_coder())
        self.made(labelled('SECOND 1'), second)
        self.run_queued()  # its date settled: round 1 queued, so SECOND runs
        maintenance.bulk_sweep()
        self.assertEqual((self.reading(earlier), self.running_names()), ([False, False], ['SECOND']))
        self.finish(second)  # round 1 done: nothing of SECOND runs
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [False, False], 'the release read FIRST while SECOND may still be sent')
        self.assertEqual(self.send(labelled('SECOND 2'), second).status_code, 201)

    def test_another_person_s_upload_never_holds_a_person_s_held_batch(self):
        """Pins what held on 170cbfaf8 too: the rule is each person's own - a colleague's newer batch, sent or not, is
        none of this person's."""
        mine = self.name(uuid.uuid4(), 'MINE')
        earlier = self.held(mine, 1, 'MINE')
        self.release()
        self.use(not_found_coder())
        theirs = b.upload(self.client_for(self.colleague), plain('THEIRS 1'), batch=uuid.uuid4(), workspace=self.ws.pk)
        self.assertEqual(theirs.status_code, 201)
        self.run_queued()
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [True])


class ReleaseRuleRaceTests(r.CustomerCase, TransactionTestCase):
    """R12S-2: the release reads the one-batch rule again for every held file, under the uploader's account lock - a
    batch they start between two files of the held batch (its first file read and ended at once) keeps the rest held."""

    def test_r12s_2_the_release_reads_the_rule_again_for_every_file_of_a_batch(self):
        held_batch, new_batch = uuid.uuid4(), uuid.uuid4()
        client = self.client_for(self.reviewer)
        quota = refused_for('quota', 429, 'billing_error')
        self.use(b.DateCoder(quota, view=quota, referee=quota))
        made = [b.upload(client, plain(f'HELD {n}'), batch=held_batch, workspace=self.ws.pk) for n in (1, 2)]
        self.assertEqual([m.status_code for m in made], [201, 201], [m.content[:200] for m in made])
        while (job := jobs.claim_next()) is not None:
            jobs.run_job(job)
        self.assertTrue(all(Encounter.objects.get(pk=m.json()['id']).user_values[bulk.DATE_READ_KEY]['reason'] == 'hold'
                            for m in made))
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        self.use(not_found_coder())
        main_thread, real_lock = threading.current_thread(), session_store.lock_accounts
        calls, out = {'n': 0}, {}

        def other_side():  # a worker thread runs the read just queued; the person's other tab starts a new batch
            try:
                job = jobs.claim_next()
                out['job'] = (job.kind, jobs.run_job(job).result) if job is not None else None
                out['upload'] = b.upload(self.client_for(self.reviewer), plain('NEW 1'), batch=new_batch,
                                         workspace=self.ws.pk).status_code
            except Exception as exc:  # noqa: BLE001 - reported as the result
                out['error'] = repr(exc)
            finally:
                connections.close_all()

        def lock(accounts):
            if threading.current_thread() is main_thread:
                calls['n'] += 1
                if calls['n'] == 2:  # between the release's first and second file of the held batch
                    thread = threading.Thread(target=other_side)
                    thread.start()
                    thread.join(timeout=60)
            return real_lock(accounts)
        with mock.patch.object(session_store, 'lock_accounts', side_effect=lock):
            queued = bulk.read_held_again()
        self.assertEqual((out.get('job'), out.get('upload')),
                         ((jobs.DATE, {'date': 'needs_person', 'reason': 'no_date'}), 201), out)
        names = {str(held_batch): 'HELD', str(new_batch): 'NEW'}
        running = [names.get(item['batch'], item['batch']) for item in bulk._batches(self.reviewer)]
        self.assertEqual((queued, running), (1, ['NEW']), 'two of one person\'s batches run at once')


# --- R12S-3 and R12-PAGE-2: a batch's Stop says what is true of the files it does not reach ------------------------------

class BatchStopWordsTests(Case):
    def stop(self, batch):
        answer = self.client.post('/api/bulk/dates', data=json.dumps({'items': [{'batch': str(batch), 'stop': True}]}),
                                  content_type='application/json')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()['results']

    def test_r12s_3_a_batch_stop_that_reaches_nothing_while_its_files_are_read_or_coded_from_their_cards_says_so(self):
        batch = self.name(uuid.uuid4(), 'FIRST')
        coded, again = self.waiting('FIRST CODED', batch), self.waiting('FIRST AGAIN', batch)
        values = dict(again.user_values)
        values[bulk.DATE_READ_KEY] = {**values[bulk.DATE_READ_KEY], 'reason': 'busy', 'not_made': ['busy']}
        Encounter.objects.filter(pk=again.pk).update(user_values=values)  # a read the API refused as busy
        self.assertEqual(self.confirm(id=str(coded.pk), service_date=SEEN_ISO, seen=self.shown(coded))['outcome'], 'started')
        self.assertEqual(self.confirm(id=str(again.pk), read_again=True, seen=self.shown(again))['outcome'], 'reading')
        self.assertEqual(self.stop(batch), [{'batch': str(batch), 'outcome': 'refused', 'reason': 'own_work',
                                             'error': OWN_TWO}], 'the Stop said nothing of the batch ran')
        # (D652 (2), unchanged: the batch's Stop reaches neither)
        self.assertEqual(sorted(Job.objects.filter(encounter__in=[coded, again], state=Job.QUEUED)
                                .values_list('kind', flat=True)), sorted([jobs.CODE, jobs.DATE]))
        self.assertEqual(self.send(plain('FIRST LATER'), batch).json()['details']['bulk'], bulk.BATCH_STOPPED,
                         'control: the batch takes no more files')

    def test_r12s_3_a_colleague_s_round_on_a_file_of_the_batch_is_said_too(self):
        first = self.name(uuid.uuid4(), 'FIRST')
        coded = self.coded_with_a_question(first, 'FIRST ONE')
        self.answered_by_the_colleague(coded)
        self.assertEqual(self.stop(first), [{'batch': str(first), 'outcome': 'refused', 'reason': 'own_work',
                                             'error': OWN_ONE}])
        self.assertTrue(Job.objects.filter(encounter=coded, kind=jobs.CODE, state=Job.QUEUED).exists())

    def test_r12_page_2_a_batch_stop_that_stops_some_files_names_the_ones_it_does_not_reach(self):
        batch = self.name(uuid.uuid4(), 'FIRST')
        coded = self.waiting('FIRST CODED', batch)
        self.assertEqual(self.confirm(id=str(coded.pk), service_date=SEEN_ISO, seen=self.shown(coded))['outcome'], 'started')
        self.use(not_found_coder())
        reading = self.made(plain('FIRST READING'), batch)  # the batch's own work: its date read queued
        self.assertEqual(self.stop(batch), [{'id': str(reading.pk), 'outcome': 'stopped'},
                                            {'batch': str(batch), 'outcome': 'refused', 'reason': 'own_work',
                                             'error': MORE_ONE}], 'the file the Stop did not reach was left unsaid')
        self.assertTrue(Job.objects.filter(encounter=coded, kind=jobs.CODE, state=Job.QUEUED).exists())

    def test_a_batch_stop_with_nothing_running_keeps_its_words(self):
        """Pins what held on 170cbfaf8 too: nothing of the batch runs, whoever asked - the Stop's one sentence."""
        batch = self.name(uuid.uuid4(), 'FIRST')
        self.waiting('FIRST WAITING', batch)
        self.assertEqual(self.stop(batch), [{'batch': str(batch), 'outcome': 'refused', 'reason': 'nothing_to_stop',
                                             'error': NOTHING}])


# --- R12-PAGE-4: a held file's words are true of one a person took over from its card -----------------------------------

class HeldWordsTests(Case):
    def test_r12_page_4_a_held_file_s_words_are_true_of_one_its_person_took_over_from_its_card(self):
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        self.use(b.DateCoder(busy(), view=busy()))  # the API refused both reads as busy: they may be made again
        own = self.made(plain('FIRST OWN'), first)
        self.run_queued()
        self.assertEqual(self.confirm(id=str(own.pk), read_again=True, seen=self.shown(own))['outcome'], 'reading')
        self.use(quota_coder())
        theirs = self.made(plain('FIRST HELD'), first)  # the batch's own file, held by the same hold
        self.run_queued()  # the person's reads and the batch's meet the hold
        for enc in (own, theirs):
            page = self.client.get(f'/api/encounters/{enc.pk}').json()
            self.assertEqual((page['date_read']['reason'], page['progress']['message']), ('hold', HELD_WORDS), enc.title)
        self.use(agreeing_coder())
        self.made(labelled('SECOND 1'), second)  # the person's next batch, read when the hold is released
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        maintenance.bulk_sweep()
        # the words held of both: the person's file read at once in its turn, the batch's own in its turn after SECOND
        self.assertEqual((Encounter.objects.get(pk=own.pk).state, Encounter.objects.get(pk=theirs.pk).state),
                         (bulk.READING, bulk.NEEDS_DATE))


# --- R12-MERGE-2: a file the practice chose not to code is taken again in a batch ---------------------------------------

@override_settings(SPECIALTY_CHECK='on', STORAGES=PLAIN_STATIC)
class NotCodedTests(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.ws = f.workspace('Synthetic digestive care', slug=f.GI)
        self.reviewer = f.member(self.ws)
        self.client = self.client_for(self.reviewer)
        patcher = mock.patch.object(jobs, 'REQUEUE_SECONDS', 0)
        patcher.start()
        self.addCleanup(patcher.stop)

    def stage(self, kind):
        job = jobs.claim_next()
        self.assertIsNotNone(job, 'no job was queued')
        self.assertEqual(job.kind, kind)
        return jobs.run_job(job)

    def test_r12_merge_2_a_file_the_practice_chose_not_to_code_is_uploaded_again_in_a_batch(self):
        response = b.upload(self.client, KNEE_NOTE, batch=uuid.uuid4(), workspace=self.ws.pk)
        self.assertEqual(response.status_code, 201, response.content[:300])
        enc = Encounter.objects.get(pk=response.json()['id'])
        self.use(b.DateCoder(b.answered({'date': SEEN_ISO, 'quote': f'DOS: {SEEN:%m/%d/%Y}', 'page': 1}),
                             view=b.seen(SEEN_ISO, f'DOS: {SEEN:%m/%d/%Y}')))
        self.stage(jobs.DATE)
        self.use(f.FakeCoder(specialty_text=other(), specialty_pages=other(cited=False)))
        self.stage(jobs.CODE)  # the specialty check stops round 1: the practice chooses Code it or Don't code it
        enc.refresh_from_db()
        self.assertEqual(enc.state, state.OTHER_SPECIALTY)
        waiting = b.upload(self.client, KNEE_NOTE, batch=uuid.uuid4(), workspace=self.ws.pk)
        self.assertEqual((waiting.status_code, waiting.json()['details']),
                         (409, {'bulk': bulk.UPLOADED_EARLIER, 'document': str(enc.pk)}),
                         'control: a document waiting for its practice\'s choice is the answer (its Code it codes it)')
        chose = self.client.post(f'/api/encounters/{enc.pk}/not-coded', data='{}', content_type='application/json')
        self.assertEqual(chose.status_code, 200, chose.content[:300])
        page = self.client.get(f'/api/encounters/{enc.pk}').json()
        self.assertIn('To code it, upload it again.', page['progress']['error']['text'], 'control: what it is told')
        again = b.upload(self.client, KNEE_NOTE, batch=uuid.uuid4(), workspace=self.ws.pk)
        self.assertEqual(again.status_code, 201, f'"upload it again" refused: {again.content[:300]}')
        self.assertEqual(Encounter.objects.get(pk=again.json()['id']).state, bulk.READING)


# --- R12-MERGE-3: the reports name a corrected date's first date by where it came from ----------------------------------

@override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',), STORAGES=PLAIN_STATIC)
class CorrectedReportTests(Case):
    def setUp(self):
        super().setUp()
        gi = f.workspace('GI category (synthetic)', slug=f.GI).category  # a specialty: release 3's features on
        models.Workspace.objects.filter(pk=self.ws.pk).update(category=gi)

    def code_next(self):
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_DX)),
                           checker=f.succeeded(r.dx_checker_message(r.CHECKER_DX)))
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            job = jobs.claim_next()
            self.assertEqual(job.kind, jobs.CODE)
            jobs.run_job(job)

    def corrected(self, enc):
        """``enc`` coded, its date corrected a day earlier on its page, and coded again."""
        self.code_next()
        fixed = self.client.post(f'/api/encounters/{enc.pk}/answers', content_type='application/json',
                                 data=json.dumps({'service_date': (SEEN - timedelta(days=1)).isoformat()}))
        self.assertEqual(fixed.status_code, 201, fixed.content[:300])
        self.code_next()
        return self.client.get(f'/api/encounters/{enc.pk}').json()

    def report(self, enc, kind, fmt):
        shown = self.client.get(f'/api/encounters/{enc.pk}').json()['round']
        made = self.client.post(f'/api/encounters/{enc.pk}/reports', content_type='application/json',
                                data=json.dumps({'kind': kind, 'fmt': fmt, 'round': shown['number']}))
        self.assertIn(made.status_code, (200, 201), made.content[:300])
        return self.client.get(made.json()['download_url']).content

    def pdf_text(self, data):
        return ' '.join(' '.join(page.extract_text() or '' for page in PdfReader(io.BytesIO(data)).pages).split())

    def first_date(self, text):
        """What the corrected date's sentence names the first date by: '<how>: <day>'."""
        found = re.search(r'Corrected by .*?\(([^()]*?: \d{1,2} [A-Z][a-z]{2} \d{4})\)', text)
        self.assertIsNotNone(found, 'no corrected date in the report')
        return found.group(1)

    def test_r12_merge_3_a_date_the_readings_settled_is_named_read_from_the_note_in_the_pdf_and_the_excel_file(self):
        self.use(agreeing_coder())
        enc = self.made(labelled('AGREED 1'), uuid.uuid4())
        self.run_queued()
        page = self.corrected(enc)
        self.assertEqual((page['date_read']['source'], page['context']['service_date']), (bulk.AGREED, SEEN_ISO))
        first = physician_report.service_day(SEEN_ISO)
        text = self.pdf_text(self.report(enc, 'draft', 'pdf'))
        self.assertEqual(self.first_date(text), f'read from the note: {first}')
        self.assertNotIn('entered at upload', text, 'a batch file\'s date said entered at upload')
        line = next(row for row in page['codes'] if row.get('status') in ('ready', 'needs_review'))
        self.assertEqual(self.decide(enc, line['line'], line['code'], 'approve').status_code, 201)
        with zipfile.ZipFile(io.BytesIO(self.report(enc, 'approved', 'xlsx'))) as book:
            about = book.read('xl/worksheets/sheet2.xml').decode('utf-8')
        self.assertEqual(self.first_date(re.sub(r'<[^>]+>', ' ', about)), f'read from the note: {first}')
        self.assertNotIn('entered at upload', about)

    def test_r12_merge_3_a_date_a_person_gave_on_the_card_is_named_entered_by_a_person(self):
        enc = self.waiting('PERSON 1', uuid.uuid4())
        self.assertEqual(self.confirm(id=str(enc.pk), service_date=SEEN_ISO, seen=self.shown(enc))['outcome'], 'started')
        page = self.corrected(enc)
        self.assertEqual(page['date_read']['source'], bulk.PERSON)
        text = self.pdf_text(self.report(enc, 'draft', 'pdf'))
        self.assertEqual(self.first_date(text), f'entered by a person: {physician_report.service_day(SEEN_ISO)}')
        self.assertNotIn('entered at upload', text)

    def test_a_date_entered_at_upload_keeps_its_words(self):
        """Pins what held on 170cbfaf8 too: a one-file upload's date was entered at upload, and is named so."""
        enc = self.started(service_date=SEEN_ISO)  # a one-file upload, its round 1 queued
        page = self.corrected(enc)
        self.assertIsNone(page['date_read'])
        text = self.pdf_text(self.report(enc, 'draft', 'pdf'))
        self.assertEqual(self.first_date(text), f'entered at upload: {physician_report.service_day(SEEN_ISO)}')
