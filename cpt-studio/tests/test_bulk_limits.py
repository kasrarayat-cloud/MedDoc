"""The bulk upload's limits, approved by the owner (D636, 2026-12-04, verbatim "i apporve perffect"; the lead's proposal
D632), superseding the default told under D555 (200 files a batch; one batch at a time meaning uploads spaced 60 s):

  1. A batch takes at most settings.BULK_FILES_PER_BATCH files - 20 to start (the owner plans 50 once bulk upload has run
     cleanly in real use, by this one setting). Everything that copied 200 follows it: a batch's read, a confirm's items
     and the page's own limit (GET /api/bulk's limit). A 21st file sent straight to the API is refused batch_full.
  2. One batch at a time a person UNTIL IT FINISHES: a new batch's first file is refused (details.bulk batch_running, its
     sentence naming the batch still running) while any batch of the person's - in any practice - still has a file being
     read (its date stage queued or running) or coded (a round queued or running). A file waiting for a person's date
     (held for a paused reading or not), stopped, left out, coded or failed does not count; a batch Stop that leaves
     nothing running frees the person at once. Decided under the locks intake takes, the person's account first: two
     tabs racing to start two batches start exactly one (real threads, in one practice and in two). Single uploads (30 per
     10 minutes) and other members' batches are unaffected.

Each test fails on 957d0915a (repair 8's head before the limits). Synthetic notes; no worker runs a job here, so a file
uploaded stays being read (its date job queued) until a test says otherwise."""
import json
import threading
import uuid
from datetime import datetime, timedelta, timezone as dt_timezone
from unittest import mock

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connections
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from studio import bulk, intake, jobs, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import rounds as r

Encounter, Job = models.Encounter, models.Job


def note(words):
    return b.note(f'{words} (synthetic)', 'Seen in clinic.')


class LimitCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)

    def file(self, words, batch, client=None, workspace=None):
        return b.upload(client or self.client, note(words), batch=batch, workspace=workspace or self.ws.pk)

    def made(self, words, batch, **kwargs):
        """A file of ``batch`` taken (201): its document."""
        answer = self.file(words, batch, **kwargs)
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        return Encounter.objects.get(pk=answer.json()['id'])

    def single(self, words, client=None):
        """A single upload as the dashboard's dialog posts it: no batch, its own date."""
        return (client or self.client).post('/api/encounters', data={
            'file': SimpleUploadedFile('single-note.pdf', note(words), content_type='application/pdf'),
            'insurance': 'medicare', 'service_date': '2026-09-14', 'synthetic_attestation': 'yes',
            'client_key': str(uuid.uuid4())})

    def stored(self, batch):
        return Encounter.objects.filter(**{f'user_values__{bulk.BATCH_KEY}': str(batch)}).count()

    def jobs_of(self, batch):
        return Job.objects.filter(**{f'encounter__user_values__{bulk.BATCH_KEY}': str(batch)})

    def finish(self, batch):
        """Every job of ``batch`` done: nothing of it is read or coded any more."""
        self.jobs_of(batch).update(state=Job.SUCCEEDED)

    def code_job(self, enc, state):
        """A coding job of ``enc`` in ``state`` (its round's), beside its date job."""
        date = Job.objects.filter(encounter=enc).first()
        return Job.objects.create(encounter=enc, revision=date.revision, kind=jobs.CODE, state=state,
                                  idempotency_key=f'code:{enc.pk}:{uuid.uuid4()}', requested_by=self.reviewer,
                                  deadline_at=timezone.now() + timedelta(hours=1))


# --- 1. a batch takes 20 files: the one setting, which nothing copies ---------------------------------------------------

class TwentyFilesTests(LimitCase):
    def test_the_one_setting_is_twenty_and_a_twenty_first_file_sent_straight_to_the_api_is_refused_batch_full(self):
        self.assertEqual(settings.BULK_FILES_PER_BATCH, 20)
        batch = uuid.uuid4()
        codes = [self.file(f'NOTE {i}', batch).status_code for i in range(20)]
        refused = self.file('NOTE 20', batch)
        self.assertEqual((codes, refused.status_code), ([201] * 20, 409))
        self.assertEqual(refused.json(), {'error': bulk.BATCH_FULL_TEXT.format(limit=20), 'details': {'bulk': 'batch_full'}})
        self.assertEqual(self.stored(batch), 20, 'the twenty-first file was stored')
        listed = self.client.get(f'/api/bulk?batch={batch}&workspace={self.ws.pk}').json()
        self.assertEqual((len(listed['documents']), listed['limit']), (20, 20))

    @override_settings(BULK_FILES_PER_BATCH=3)
    def test_what_copied_two_hundred_follows_the_setting_a_batch_s_read_a_confirm_and_the_page_s_limit(self):
        batch = uuid.uuid4()
        made = [self.file(f'NOTE {i}', batch).json()['id'] for i in range(3)]
        Encounter.objects.create(workspace=self.ws, title='A fourth (synthetic)', created_by=self.reviewer,
                                 state=bulk.READING, user_values={'insurance': 'unknown', 'batch': str(batch)})
        listed = self.client.get(f'/api/bulk?batch={batch}&workspace={self.ws.pk}').json()
        self.assertEqual(([row['id'] for row in listed['documents']], listed['limit']), (made, 3))
        self.assertEqual(self.client.get('/api/bulk').json()['limit'], 3)
        too_many = {'items': [{'id': str(uuid.uuid4()), 'leave_out': True} for _ in range(4)]}
        answer = self.client.post('/api/bulk/dates', data=json.dumps(too_many), content_type='application/json')
        self.assertEqual(answer.status_code, 400, 'a confirm took more items than a batch takes')
        three = {'items': [{'id': str(uuid.uuid4()), 'leave_out': True} for _ in range(3)]}
        self.assertEqual(self.client.post('/api/bulk/dates', data=json.dumps(three), content_type='application/json')
                         .status_code, 200)


# --- 2. one batch at a time a person until it finishes ----------------------------------------------------------------

class OneBatchTests(LimitCase):
    def test_a_new_batch_is_refused_while_the_person_s_batch_is_still_read_its_own_files_singles_and_others_go_on(self):
        first, second = uuid.uuid4(), uuid.uuid4()
        enc = self.made('FIRST 1', first)
        refused = self.file('SECOND 1', second)
        self.assertEqual(refused.status_code, 409, refused.content[:300])
        body = refused.json()
        since = enc.created_at.astimezone(dt_timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')
        self.assertEqual(body['details'], {'bulk': 'batch_running', 'batch': str(first), 'since': since,
                                           'workspace': str(self.ws.pk), 'practice': self.ws.name, 'total': 1})
        self.assertEqual(body['error'], bulk.running_text(bulk.running(self.reviewer)))
        self.assertIn(f'in {self.ws.name} (1 file) is still being read or coded', body['error'])
        self.assertRegex(body['error'], r'^Your batch started \d{1,2} [A-Z][a-z]{2} \d{4}, \d{1,2}:\d{2} [AP]M P[SD]T in ')
        self.assertEqual(self.stored(second), 0, 'a file of the refused batch was stored')
        # the running batch goes on; a single upload and another member's batch are not this person's batch
        self.assertEqual(self.file('FIRST 2', first).status_code, 201)
        self.assertEqual(self.single('SINGLE 1').status_code, 201)
        other = f.member(self.ws)
        self.assertEqual(self.file('OTHER 1', uuid.uuid4(), client=self.client_for(other)).status_code, 201)

    def test_any_practice_of_the_person_s_counts(self):
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        first = uuid.uuid4()
        self.made('FIRST 1', first)
        refused = self.file('ELSEWHERE 1', uuid.uuid4(), workspace=self.other_ws.pk)
        details = refused.json().get('details') or {}
        self.assertEqual((refused.status_code, details.get('bulk'), details.get('practice')), (409, 'batch_running', self.ws.name))

    def test_the_running_batch_s_start_is_told_in_the_time_zone_of_its_own_practice(self):  # DA-27
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        models.Workspace.objects.filter(pk=self.other_ws.pk).update(time_zone='Pacific/Honolulu')  # the one uploaded to
        enc = self.made('FIRST 1', uuid.uuid4())
        Encounter.objects.filter(pk=enc.pk).update(created_at=datetime(2026, 12, 5, 4, 30, tzinfo=dt_timezone.utc))
        for zone, started in (('America/New_York', ' started 4 Dec 2026, 11:30 PM EST'),
                              (None, ' started 4 Dec 2026, 8:30 PM PST'),  # none chosen: the site's
                              ('Nowhere/Synthetic_Zone', '')):  # not loaded: left out, never told in another zone
            models.Workspace.objects.filter(pk=self.ws.pk).update(time_zone=zone)
            with self.subTest(zone=zone):
                refused = self.file('ELSEWHERE 1', uuid.uuid4(), workspace=self.other_ws.pk)
                self.assertEqual(refused.status_code, 409)
                self.assertTrue(refused.json()['error'].startswith(
                    f'Your batch{started} in {self.ws.name} (1 file) is still being read or coded'), refused.json()['error'])

    def test_a_file_waiting_for_a_person_s_date_held_stopped_left_out_coded_or_failed_does_not_count(self):
        cases = [  # (the first batch's file: its state, its date reason, its date job's state, a coding job's state)
            ('waiting for a person', bulk.NEEDS_DATE, 'unsure', Job.SUCCEEDED, None),
            ('held for a paused reading', bulk.NEEDS_DATE, 'hold', Job.CANCELLED, None),
            ('left out', bulk.LEFT_OUT, 'unsure', Job.SUCCEEDED, None),
            ('coded', 'reviewed', None, Job.SUCCEEDED, Job.SUCCEEDED),
            ('failed', 'failed', None, Job.SUCCEEDED, Job.FAILED),
            ('its reading failed', bulk.NEEDS_DATE, 'failed', Job.FAILED, None),
        ]
        for words, state, reason, date_state, code_state in cases:
            with self.subTest(words):
                first, after = uuid.uuid4(), uuid.uuid4()
                enc = self.made(f'FIRST {words}', first)
                values = dict(enc.user_values)
                if reason:
                    values[bulk.DATE_READ_KEY] = {'source': None, 'reason': reason, 'suggested': None, 'found': []}
                Encounter.objects.filter(pk=enc.pk).update(state=state, user_values=values)
                Job.objects.filter(encounter=enc).update(state=date_state)
                if code_state:
                    self.code_job(enc, code_state)
                taken = self.file(f'NEXT {words}', after)
                self.assertEqual(taken.status_code, 201, taken.content[:300])
                self.finish(after)  # the next case starts with nothing of the person's running
                self.assertIsNone(self.client.get('/api/bulk').json().get('running', 'no running key'))

    def test_a_date_stage_or_a_round_queued_or_running_counts(self):
        for kind, job_state in ((jobs.DATE, Job.QUEUED), (jobs.DATE, Job.RUNNING), (jobs.CODE, Job.QUEUED),
                                (jobs.CODE, Job.RUNNING)):
            with self.subTest(kind=kind, state=job_state):
                first = uuid.uuid4()
                enc = self.made(f'FIRST {kind} {job_state}', first)
                date = Job.objects.get(encounter=enc)
                if kind == jobs.CODE:
                    date.state = Job.SUCCEEDED
                    date.save(update_fields=['state'])
                    Encounter.objects.filter(pk=enc.pk).update(state='processing')
                    self.code_job(enc, job_state)
                else:
                    date.state = job_state
                    date.save(update_fields=['state'])
                self.assertEqual(self.file(f'NEXT {kind} {job_state}', uuid.uuid4()).status_code, 409)
                self.assertEqual((self.client.get('/api/bulk').json().get('running') or {}).get('batch'), str(first))
                self.finish(first)

    def test_a_batch_stop_that_leaves_nothing_running_frees_the_person_at_once(self):
        first = uuid.uuid4()
        for i in range(2):
            self.made(f'FIRST {i}', first)
        self.assertEqual(self.file('SECOND', uuid.uuid4()).status_code, 409)
        stopped = self.client.post('/api/bulk/dates', data=json.dumps({'items': [{'batch': str(first), 'stop': True}]}),
                                   content_type='application/json').json()['results']
        self.assertEqual([item['outcome'] for item in stopped], ['stopped', 'stopped'])
        self.assertEqual(self.file('SECOND', uuid.uuid4()).status_code, 201)

    def test_the_page_reads_the_running_batch_and_the_one_batch_going(self):
        before = self.client.get('/api/bulk').json()
        self.assertIn('running', before, 'the page is told no batch of the person\'s that runs')
        self.assertIsNone(before['running'])
        first = uuid.uuid4()
        self.made('FIRST 1', first)
        self.made('FIRST 2', first)
        listed = self.client.get('/api/bulk').json()
        self.assertEqual({key: listed['running'][key] for key in ('batch', 'workspace', 'practice', 'files', 'reading', 'total')},
                         {'batch': str(first), 'workspace': str(self.ws.pk), 'practice': self.ws.name, 'files': 2,
                          'reading': 2, 'total': 2})
        self.assertEqual([item['batch'] for item in listed['going']], [str(first)])
        # in a practice where the person reviews no more: still running (the page takes no files), never a Stop offered
        models.Membership.objects.filter(user=self.reviewer, workspace=self.ws).update(role=models.Membership.VIEWER)
        listed = self.client.get('/api/bulk').json()
        self.assertEqual((listed['running']['batch'], listed['going']), (str(first), []))


class TwoTabsTests(r.CustomerCase, TransactionTestCase):
    """Two tabs racing to start two batches of one person: both pass the view's own read (made before either file is
    stored), and the transactions that would store them are taken one after the other under the person's account lock -
    exactly one batch starts, in one practice or in two."""

    def race(self, workspaces):
        batches = [uuid.uuid4(), uuid.uuid4()]
        barrier, out = threading.Barrier(2), [None, None]
        real = intake.create_encounter

        def both_in_intake(*args, **kwargs):  # each past the view's read before either reaches intake's locks
            barrier.wait(timeout=30)
            return real(*args, **kwargs)

        def post(index):
            try:
                out[index] = b.upload(self.client_for(self.reviewer), note(f'TAB {index}'), batch=batches[index],
                                      workspace=workspaces[index]).status_code
            except Exception as exc:  # noqa: BLE001 - reported as the result
                out[index] = repr(exc)
            finally:
                connections.close_all()
        with mock.patch.object(intake, 'create_encounter', side_effect=both_in_intake):
            threads = [threading.Thread(target=post, args=(index,)) for index in range(2)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=120)
        started = {batch for batch in batches if Encounter.objects.filter(**{'user_values__batch': str(batch)}).exists()}
        return out, started

    def test_two_tabs_in_one_practice_start_one_batch(self):
        out, started = self.race([self.ws.pk, self.ws.pk])
        self.assertEqual((sorted(out, key=str), len(started)), ([201, 409], 1), out)

    def test_two_tabs_in_two_practices_start_one_batch(self):
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        out, started = self.race([self.ws.pk, self.other_ws.pk])
        self.assertEqual((sorted(out, key=str), len(started)), ([201, 409], 1), out)
