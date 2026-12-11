"""The bulk upload's refutation 13 (the multi-lens workflow on f07b41dc8, repair 12's head: 12 CONFIRMED - 1 MEDIUM, 11
LOW - and one refuted) and the lead's direction for repair 13. The server's share, each test failing on f07b41dc8
unless it says it pins what held there too:
  R13S-1: a hold's release waits for a newer batch of its uploader's that may still be sent though nothing of it is stored
          yet - each file so far refused on its own (one the practice already holds, one that is not a PDF), "Upload
          these again anyway" still to choose: every file of a batch its person sends is noted as it comes, stored or not
          (bulk.SENT_EVENT), and a batch is sent while one of its files was sent within bulk.SENDING_SECONDS (on f07b41dc8
          only a stored file counted: the next tick read the older batch, and the newer batch's next file - or its
          "anyway" - was refused 409 naming it);
  R13S-2: a batch's Stop names a held file a person took over from its card - read again by itself, in its turn, once
          reading resumes, and coded if its date settles - among the files it does not reach (it said "Nothing of this
          batch was being read or coded" and named none);
  R13S-3: ... and never tells the person to stop a file on its own page where their role no longer lets them (it said
          "stop it there", and there the person's Stop is refused 403);
  R13-CARD-3 (the server's half): a refusal because the document waits for no date any more says so by its reason,
          'not_waiting', so the card's page reads the document again and draws it as it stands - its reading and that
          reading's Stop (the page read nothing, and the file was coded after its person chose Don't code it);
  R13-PAGE-5: a held or stopped file's words are true for whoever reads them - a viewer, an automated account: a person
          who reviews in this practice gives its date (it told them to do what they cannot);
  R13-MERGE-2: the operator console names a corrected batch file's first date by where it came from - read from the
          note, or entered by a person - as the page and the reports do (it said "entered at upload").
R13-MERGE-1 (the coder's request says "entered at upload" of a batch file's date) is a named limit of REPAIR-13.md: the
request is pinned (tests/test_request_identity.py) and the clinical path's change needs its own refutation. The page's
findings are tests/frontend/'s. Synthetic notes; DateCoder and FakeCoder fakes only - no provider is called; a worker's
stage runs only where a test says so."""
import json
import re
import uuid
from datetime import timedelta
from unittest import mock

from django.conf import settings
from django.db.models import F
from django.test import override_settings
from django.utils import timezone

from studio import bulk, jobs, maintenance, models, operator
from studio.fable import client as fable_client
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import operator as ops
from tests.support import rounds as r
from tests.test_bulk_refute3 import busy
from tests.test_bulk_refute11 import (SEEN, SEEN_ISO, Case, agreeing_coder, labelled, not_found_coder, plain,
                                      quota_coder)
from tests.test_merge_r42_bulk import PLAIN_STATIC
from tests.test_operator_console import open_content

Encounter, Job, Round = models.Encounter, models.Job, models.CodingRound
# the words and the event, written out (a tree without them fails on what it says, not on a missing name)
SENT = 'bulk.file_sent'
HELD_WORDS = ('The date of service of this document is read again by itself, in its turn, once reading dates resumes on '
              'this installation, and its coding starts if the readings settle it. To keep that from happening, a person '
              'who reviews in this practice gives its date, or chooses Don\'t code it, under Needs your date.')
STOPPED_WORDS = ('Reading the date of service of this note was stopped. A person who reviews in this practice has it read '
                 'again, or gives its date, under Needs your date; coding starts once a date is given.')
OWN_ONE = ('Nothing of this batch was stopped, and it takes no more files. One of its files is still being read or coded, '
           'at a person\'s request on its own page: stop it there.')
ROLE_ONE = ('Nothing of this batch was stopped, and it takes no more files. One of its files is still being read or coded, '
            'at a person\'s request on its own page; your role in Gastroenterology no longer lets you stop it.')
# a held file a person took over from its card: said held, its card's Don't code it the way to end it (restated for
# REFUTE-14's R14-PAGE-4: it was said "still being read or coded ... stop it there", where no Stop is drawn)
HELD_ONE = ('Nothing of this batch was stopped, and it takes no more files. One of its files is held for a paused '
            'reading, at a person\'s request on its own page: choose Don\'t code it there to end it.')
HELD_MORE = ('One more of its files is held for a paused reading, at a person\'s request on its own page: choose Don\'t '
             'code it there to end it.')
ROLE_MORE = ('One more of its files is still being read or coded, at a person\'s request on its own page; your role in '
             'Gastroenterology no longer lets you stop it.')
NOT_WAITING = 'This document is not waiting for its date of service any more. Reload the page.'
EARLIER_BYTES = 'ALREADY AMONG THE PRACTICE S DOCUMENTS'


def left(batch, minutes):
    """Every file of ``batch`` stored - and every file of it sent (SENT), stored or not - ``minutes`` earlier than it was:
    the clock moved on for that batch, without waiting for it (the audit rows are written once; this test alone moves
    them, through the table's base manager)."""
    Encounter.objects.filter(**{f'user_values__{bulk.BATCH_KEY}': str(batch)}).update(
        created_at=F('created_at') - timedelta(minutes=minutes))
    models.AuditEvent._base_manager.filter(event=SENT, data__batch=str(batch)).update(
        created_at=F('created_at') - timedelta(minutes=minutes))


# --- R13S-1: the release waits for a newer batch whose page may still be sending it, stored or not ----------------------

class SentTests(Case):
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

    def earlier(self):
        """A document the practice already holds - a finished batch's, long before - and its bytes."""
        self.use(not_found_coder())
        data = plain(EARLIER_BYTES)
        batch = self.name(uuid.uuid4(), 'EARLIER')
        self.made(data, batch)
        self.run_queued()
        return data, batch

    def anyway(self, data, batch):
        return b.upload(self.client, data, batch=batch, workspace=self.ws.pk, again='yes')

    def test_r13s_1_a_newer_batch_whose_one_file_the_practice_holds_holds_the_release_for_its_again_anyway(self):
        """REFUTE-13's P1a: nothing of SECOND is stored - its one file the practice holds, the page offering "Upload these
        again anyway" - and the tick after the release read FIRST."""
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        data, _ = self.earlier()
        earlier = self.held(first, 2, 'FIRST')
        self.release()
        self.use(not_found_coder())
        refused = self.send(data, second)
        self.assertEqual((refused.status_code, refused.json()['details']['bulk']), (409, bulk.UPLOADED_EARLIER))
        maintenance.bulk_sweep()  # the worker's next tick
        self.assertEqual(self.reading(earlier), [False, False], 'the release read FIRST while SECOND may still be sent')
        again = self.anyway(data, second)
        self.assertEqual(again.status_code, 201, f'the release cut SECOND: {again.content[:300]}')
        self.assertEqual(self.running_names(), ['SECOND'])

    def test_r13s_1_a_choice_still_pending_on_a_newer_batch_holds_the_release_past_another_batch_s_bound(self):
        """REFUTE-13's P1b: SECOND (stored, then left past the bound) held FIRST; THIRD - its one file the practice
        holds, its "anyway" still to choose - is the newest batch that may still be sent."""
        first, second, third = (self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND'),
                                self.name(uuid.uuid4(), 'THIRD'))
        data, before = self.earlier()
        earlier = self.held(first, 2, 'FIRST')
        self.release()
        self.use(not_found_coder())
        self.made(plain('SECOND 1'), second)
        self.run_queued()  # SECOND's file waits for a person: SECOND may still be sent
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [False, False], 'control: SECOND holds FIRST')
        refused = self.send(data, third)
        self.assertEqual((refused.status_code, refused.json()['details']['bulk']), (409, bulk.UPLOADED_EARLIER))
        minutes = settings.SESSION_IDLE_MEMBER_SECONDS // 60  # (bulk.SENDING_SECONDS)
        left(before, 4 * minutes), left(first, 3 * minutes), left(second, minutes + 1)  # SECOND left since
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [False, False], 'the release read FIRST while THIRD may still be sent')
        again = self.anyway(data, third)
        self.assertEqual(again.status_code, 201, f'the release cut THIRD: {again.content[:300]}')

    def test_r13s_1_a_newer_batch_is_never_cut_between_its_files_while_none_of_them_is_stored(self):
        """REFUTE-13's P1c: SECOND's file 1 the practice holds (the page goes on), the tick between its files 1 and 2."""
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        data, _ = self.earlier()
        earlier = self.held(first, 2, 'FIRST')
        self.release()
        self.use(not_found_coder())
        self.assertEqual(self.send(data, second).status_code, 409)
        maintenance.bulk_sweep()
        two = self.send(plain('SECOND 2 A NEW FILE'), second)
        self.assertEqual((self.reading(earlier), two.status_code), ([False, False], 201),
                         f'the release cut SECOND part-way: {two.content[:300]}')

    def test_r13s_1_a_file_refused_as_not_a_pdf_is_a_file_sent_too(self):
        """REFUTE-13's verifier: SECOND's file 1 is a text file (400: the page goes on), the tick, then its file 2."""
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        earlier = self.held(first, 2, 'FIRST')
        self.release()
        self.use(not_found_coder())
        text = b.upload(self.client, b'A text note (synthetic).', batch=second, workspace=self.ws.pk, name='visit.txt',
                        media='text/plain')
        self.assertEqual(text.status_code, 400, text.content[:300])
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [False, False], 'the release read FIRST while SECOND may still be sent')
        self.assertEqual(self.send(plain('SECOND 2'), second).status_code, 201)

    def test_r13s_1_a_batch_begun_during_the_hold_with_nothing_stored_is_waited_for(self):
        """REFUTE-13's verifier: SECOND begun while the hold stood (a tick then reads nothing), nothing of it stored."""
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        data, _ = self.earlier()
        earlier = self.held(first, 2, 'FIRST')
        self.assertEqual(self.send(data, second).status_code, 409)
        maintenance.bulk_sweep()  # the hold stands: nothing is read again
        self.release()
        self.use(not_found_coder())
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [False, False], 'the release read FIRST while SECOND may still be sent')
        self.assertEqual(self.anyway(data, second).status_code, 201)

    def test_a_newer_batch_nothing_of_which_was_sent_within_the_bound_holds_the_release_no_longer(self):
        """The bound holds for a batch nothing of which is stored too: plainly left, it holds the older batch no longer."""
        first, second = self.name(uuid.uuid4(), 'FIRST'), self.name(uuid.uuid4(), 'SECOND')
        data, before = self.earlier()
        earlier = self.held(first, 2, 'FIRST')
        self.release()
        self.use(not_found_coder())
        self.assertEqual(self.send(data, second).status_code, 409)
        minutes = settings.SESSION_IDLE_MEMBER_SECONDS // 60
        left(before, 4 * minutes), left(first, 3 * minutes), left(second, minutes - 1)
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [False, False], 'control: a minute inside the bound, FIRST waits')
        left(second, 2)  # a minute past it: plainly left
        maintenance.bulk_sweep()
        self.assertEqual(self.reading(earlier), [True, True], 'a batch left for good held the older one')

    def test_every_file_of_a_batch_sent_is_noted_stored_or_not_and_a_one_file_upload_is_not(self):
        """What the release reads: one row a file sent, the batch named, the person its actor - nothing of the file."""
        second = self.name(uuid.uuid4(), 'SECOND')
        data, _ = self.earlier()
        self.use(not_found_coder())
        self.assertEqual(self.send(data, second).status_code, 409)
        self.made(plain('SECOND 2'), second)
        rows = list(models.AuditEvent.objects.filter(event=SENT, data__batch=str(second))
                    .values_list('workspace_id', 'actor_id', 'encounter_id', 'data'))
        self.assertEqual(rows, [(self.ws.pk, self.reviewer.pk, None, {'batch': str(second)})] * 2)
        one = self.client.post('/api/encounters', data={'text': 'A pasted note (synthetic).', 'insurance': 'medicare',
                                                       'synthetic_attestation': 'yes'})
        self.assertEqual(one.status_code, 201, one.content[:300])
        self.assertEqual(models.AuditEvent.objects.filter(event=SENT).count(), 3, 'a one-file upload was noted')


# --- R13S-2 and R13S-3: a batch's Stop names every file it does not reach, truly ----------------------------------------

class BatchStopTests(Case):
    def stop(self, batch, client=None):
        answer = (client or self.client).post('/api/bulk/dates', content_type='application/json',
                                              data=json.dumps({'items': [{'batch': str(batch), 'stop': True}]}))
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()['results']

    def held_from_its_card(self, batch, words):
        """A file of ``batch`` its person took over from its card (Read again), whose read then met a hold: held, read
        again by itself at once once reading resumes (the batch's Stop never reaches it: D652 (2))."""
        self.use(b.DateCoder(busy(), view=busy()))  # the API refused both reads as busy: they may be made again
        enc = self.made(labelled(words), batch)
        self.run_queued()
        self.assertEqual(self.confirm(id=str(enc.pk), read_again=True, seen=self.shown(enc))['outcome'], 'reading')
        self.use(quota_coder())
        self.run_queued()
        enc.refresh_from_db()
        self.assertEqual((enc.state, enc.user_values[bulk.DATE_READ_KEY]['reason'], bulk.CARD_KEY in enc.user_values),
                         (bulk.NEEDS_DATE, 'hold', True))
        return enc

    def test_r13s_2_a_batch_stop_names_a_held_file_its_person_took_over_from_its_card(self):
        first = self.name(uuid.uuid4(), 'FIRST')
        own = self.held_from_its_card(first, 'FIRST OWN')
        self.assertEqual(self.stop(first), [{'batch': str(first), 'outcome': 'refused', 'reason': 'own_work',
                                             'error': HELD_ONE}], 'the Stop said nothing of the batch was read or coded')
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        self.use(agreeing_coder())
        maintenance.bulk_sweep()
        self.run_queued()
        self.assertTrue(Round.objects.filter(encounter=own).exists(), 'control: the file is read again and coded')

    def test_r13s_2_beside_a_file_it_stopped_the_batch_stop_names_the_held_file_it_did_not_reach(self):
        """REFUTE-13's verifier's V5: a held file of the batch's own and the held file taken over from its card."""
        first = self.name(uuid.uuid4(), 'FIRST')
        self.held_from_its_card(first, 'FIRST OWN')
        self.use(quota_coder())
        theirs = self.made(plain('FIRST HELD'), first)  # the batch's own file, held by the same hold
        self.run_queued()
        self.assertEqual(self.stop(first), [{'id': str(theirs.pk), 'outcome': 'stopped'},
                                            {'batch': str(first), 'outcome': 'refused', 'reason': 'own_work',
                                             'error': HELD_MORE}], 'the file the Stop did not reach was left unsaid')

    def viewer_now(self):
        """The person's role in the batch's practice turned to viewer (the console's set_role, at the practice's
        request); they review in a second practice, so POST /api/bulk/dates is still taken."""
        second = f.workspace('Second practice (synthetic)')
        models.Membership.objects.create(user=self.reviewer, workspace=second, role=models.Membership.REVIEWER)
        models.Membership.objects.filter(user=self.reviewer, workspace=self.ws).update(role=models.Membership.VIEWER)

    def test_r13s_3_a_batch_stop_never_tells_a_person_to_stop_where_their_role_no_longer_lets_them(self):
        """REFUTE-13's V2: the batch's one file read or coded at a colleague's request; the person a viewer there now."""
        first = self.name(uuid.uuid4(), 'FIRST')
        coded = self.coded_with_a_question(first, 'FIRST ONE')
        self.answered_by_the_colleague(coded)
        self.viewer_now()
        self.assertEqual(self.stop(first), [{'batch': str(first), 'outcome': 'refused', 'reason': 'own_work',
                                             'error': ROLE_ONE}], 'the Stop said "stop it there", where the role refuses it')
        there = self.client.post(f'/api/encounters/{coded.pk}/stop', data='{}', content_type='application/json')
        self.assertEqual(there.status_code, 403, 'control: their own Stop there is refused')

    def test_r13s_3_beside_the_files_it_could_not_stop_for_the_role_the_same_words(self):
        """REFUTE-13's V1: a file the Stop reaches refused for the role, beside the one read at a colleague's request."""
        first = self.name(uuid.uuid4(), 'FIRST')
        coded = self.coded_with_a_question(first, 'FIRST ONE')
        self.answered_by_the_colleague(coded)
        self.use(not_found_coder())
        reading = self.made(plain('FIRST READING'), first)
        self.viewer_now()
        self.assertEqual(self.stop(first), [
            {'id': str(reading.pk), 'outcome': 'refused',
             'error': 'Your role in Gastroenterology no longer lets you stop this file, so nothing more was done.'},
            {'batch': str(first), 'outcome': 'refused', 'reason': 'own_work', 'error': ROLE_MORE}])

    def test_a_reviewer_is_still_told_to_stop_it_there(self):
        """Pins what held on f07b41dc8 too (REFUTE-13's V3): a reviewer's Stop there is taken, so the words say so."""
        first = self.name(uuid.uuid4(), 'FIRST')
        coded = self.coded_with_a_question(first, 'FIRST ONE')
        self.answered_by_the_colleague(coded)
        self.assertEqual(self.stop(first)[0]['error'], OWN_ONE)


# --- R13-CARD-3 (the server's half): a press on a card whose document waits no more says why, by its reason ------------

class NotWaitingTests(Case):
    def test_r13_card_3_every_refusal_because_the_document_waits_no_more_names_its_reason(self):
        batch = self.name(uuid.uuid4(), 'FIRST')
        enc = self.waiting('FIRST WAITING', batch)
        seen = self.shown(enc)
        Encounter.objects.filter(pk=enc.pk).update(state=bulk.READING)  # its reading resumed (a hold's release, say)
        expected = {'id': str(enc.pk), 'outcome': 'refused', 'reason': 'not_waiting', 'error': NOT_WAITING}
        for item in ({'service_date': SEEN_ISO}, {'leave_out': True}, {'read_again': True}):
            with self.subTest(item=item):
                self.assertEqual(self.confirm(id=str(enc.pk), seen=seen, **item), expected)
        # each act's own reader, as its document waited no more under its lock (leave_out, read_again: the confirm reads
        # the state first; a settle refused by the stage's own expectation answers the same)
        Encounter.objects.filter(pk=enc.pk).update(state=bulk.NEEDS_DATE)
        with mock.patch.object(bulk, 'pending_state', return_value=bulk.NEEDS_DATE):
            Encounter.objects.filter(pk=enc.pk).update(state=bulk.READING)
            for item in ({'service_date': SEEN_ISO}, {'leave_out': True}, {'read_again': True}):
                with self.subTest(under_lock=item):
                    self.assertEqual(self.confirm(id=str(enc.pk), seen=seen, **item), expected)

    def test_a_document_of_no_practice_of_the_person_s_is_refused_with_the_same_reason(self):
        """Pins the words that held on f07b41dc8 too: an id the person's practices do not hold waits for nothing here."""
        answer = self.confirm(id=str(uuid.uuid4()), service_date=SEEN_ISO)
        self.assertEqual((answer['outcome'], answer['error']), ('refused', NOT_WAITING))


# --- R13-PAGE-5: a held or stopped file's words are true for whoever reads them ------------------------------------------

class ReaderWordsTests(Case):
    def page_for(self, user, enc):
        return self.client_for(user).get(f'/api/encounters/{enc.pk}').json()['progress']

    def test_r13_page_5_a_held_file_s_words_never_tell_a_viewer_or_an_automated_account_to_do_what_they_cannot(self):
        self.use(quota_coder())
        enc = self.made(plain('HELD 1'), self.name(uuid.uuid4(), 'FIRST'))
        self.run_queued()
        for user in (self.reviewer, self.viewer, self.agent):
            with self.subTest(user=user.username):
                self.assertEqual(self.page_for(user, enc)['message'], HELD_WORDS)

    def test_r13_page_5_a_stopped_reading_s_words_are_true_for_every_reader_too(self):
        """REFUTE-13's verifier: STOPPED_MESSAGE had the same imperative ("Read it again, or give its date")."""
        self.use(quota_coder())
        enc = self.made(plain('HELD 1'), self.name(uuid.uuid4(), 'FIRST'))
        self.run_queued()
        stopped = self.client.post(f'/api/encounters/{enc.pk}/stop', data='{}', content_type='application/json')
        self.assertEqual(stopped.status_code, 200, stopped.content[:300])
        for user in (self.reviewer, self.viewer, self.agent):
            with self.subTest(user=user.username):
                self.assertEqual(self.page_for(user, enc)['message'], STOPPED_WORDS)


# --- R13-MERGE-2: the operator console names a batch file's first date by where it came from ----------------------------

@override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',), STORAGES=PLAIN_STATIC)
class ConsoleDateTests(Case):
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
        """``enc`` coded, its date corrected a day earlier on its page, and coded again: the console's page, opened."""
        self.code_next()
        fixed = self.client.post(f'/api/encounters/{enc.pk}/answers', content_type='application/json',
                                 data=json.dumps({'service_date': (SEEN - timedelta(days=1)).isoformat()}))
        self.assertEqual(fixed.status_code, 201, fixed.content[:300])
        self.code_next()
        client = ops.admin_client(r.f.user('platform-operator'))
        open_content(client, enc)
        return client.get(f'/ops/encounters/{enc.pk}').content.decode()

    def contexts(self, page):
        """The rounds' Context rows (the page shows each run's request too, whose "entered at upload" is R13-MERGE-1's
        named limit: the pinned coding request, not changed here)."""
        return re.findall(r'<tr><th>Context</th><td>([^<]*)</td></tr>', page)

    def row(self, how):
        return (f'date of service {(SEEN - timedelta(days=1)).isoformat()} (corrected by the practice; {how} {SEEN_ISO}) '
                f'· insurance medicare · 0 answer(s)')

    def test_r13_merge_2_a_date_the_readings_settled_is_named_read_from_the_note(self):
        self.use(agreeing_coder())
        enc = self.made(labelled('AGREED 1'), uuid.uuid4())
        self.run_queued()
        rows = self.contexts(self.corrected(enc))
        self.assertEqual(rows, [self.row('read from the note'),  # round 2, then round 1 (whose row names no source)
                                f'date of service {SEEN_ISO} \u00b7 insurance medicare \u00b7 0 answer(s)'],
                         'a batch file\'s date said entered at upload')

    def test_r13_merge_2_a_date_a_person_gave_on_the_card_is_named_entered_by_a_person(self):
        enc = self.waiting('PERSON 1', uuid.uuid4())
        self.assertEqual(self.confirm(id=str(enc.pk), service_date=SEEN_ISO, seen=self.shown(enc))['outcome'], 'started')
        rows = self.contexts(self.corrected(enc))
        self.assertEqual(rows, [self.row('entered by a person'),
                                f'date of service {SEEN_ISO} \u00b7 insurance medicare \u00b7 0 answer(s)'])

    def test_a_date_entered_at_upload_keeps_its_words(self):
        """Pins what held on f07b41dc8 too: a one-file upload's date was entered at upload, and is named so."""
        enc = self.started(service_date=SEEN_ISO)
        rows = self.contexts(self.corrected(enc))
        self.assertEqual(rows[0], self.row('entered at upload'))
        view = operator.round_view(Round.objects.filter(encounter=enc).order_by('-number').first(), content=True)
        self.assertEqual(view['service_date'], SEEN_ISO)
