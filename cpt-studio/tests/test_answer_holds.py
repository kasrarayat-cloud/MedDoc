"""Release 3, the console's part of the document search (FEATURES-SPEC R3-13; D-F-19, D-F-36; rulings D-X-68, D-X-69 and
the lead's decision 5 of 2026-11-28): the kill switch on the admin host - the answer hold, set with a note and released
with one, both behind the operator's second factor; the withdrawal of exactly the found answers in force used since a
day; the holds page's list of the documents resting on such answers, ids and counts only, recorded as ops.list before
it is served, while the two acts record no read; the hold's lock, taken exclusive by a hold - and the purposes' labels,
jobs.PURPOSE_LABELS, read by the round card and the standing holds.

The rounds, found answers and acts are tests.support.found_answers'. Synthetic data only; nothing is sent.
"""
from __future__ import annotations

import re
import threading
import time
from datetime import timedelta
from unittest import mock

from django.db import DatabaseError, connection
from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import decisions, jobs, models, operator, read_audit, state
from tests.support import operator as ops
from tests.support import rounds as r
from tests.support.found_answers import (BIOPSY, CODES, READING, Action, FoundAnswersMixin, Round, act, acts,
                                         day_start, found)
from tests.test_frontend import PLAIN_STATIC
from tests.test_operator_console import open_content

HOLDS = '/ops/answers/holds'
RELEASE = '/ops/answers/release'


@override_settings(STORAGES=PLAIN_STATIC)  # the console names its fonts by the static tag (R2-26)
class KillSwitchCase(FoundAnswersMixin, r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.operator_user = r.f.user('platform-operator')
        self.ops = ops.admin_client(self.operator_user)

    def hold(self, **fields):
        return self.ops.post(HOLDS, fields)

    def landed(self, response, kind, code):
        """``response`` is a 303 to the holds page with its ``kind`` (error or done) ``code``, whose sentence that page
        names."""
        self.assertEqual((response.status_code, response['Location']), (303, f'{HOLDS}?{kind}={code}'))
        sentences = operator.ERRORS if kind == 'error' else operator.DONE
        self.assertIn(sentences[code], self.ops.get(response['Location']).content.decode())


# --- the hold and its release -----------------------------------------------------------------------------------------------

class KillSwitchTests(KillSwitchCase):
    def test_the_holds_routes_answer_a_password_alone_and_a_member_as_an_unknown_url(self):
        password_only = ops.admin_client(self.operator_user, second_factor=False)
        member = self.client_for(self.reviewer)
        for label, caller in (('a password alone', password_only), ('a member', member)):
            for method, path in (('get', HOLDS), ('post', HOLDS), ('post', RELEASE)):
                with self.subTest(caller=label, method=method, path=path):
                    if method == 'get':
                        response = caller.get(f'{path}?since=2026-11-01')
                    else:
                        response = caller.post(path, {'note': 'Synthetic: a note long enough for any act.'})
                    self.assertEqual(response.status_code, 404)
        self.assertFalse(models.AnswerHold.objects.exists())
        self.assertFalse(models.AccessRecord.objects.filter(view=read_audit.OPS_LIST).exists())

    def test_a_hold_is_set_with_a_note_released_with_one_and_both_acts_check_the_token(self):
        page = self.ops.get(HOLDS)
        self.assertEqual(page.status_code, 200)
        self.assertIn('No answer hold stands', page.content.decode())
        self.landed(self.hold(note='   '), 'error', 'answer-note')
        strict = ops.admin_client(self.operator_user, enforce_csrf_checks=True)
        for path in (HOLDS, RELEASE):
            self.assertEqual(strict.post(path, {'note': 'Synthetic: no token.'}).status_code, 403)
        self.assertFalse(models.AnswerHold.objects.exists())
        self.landed(self.hold(note='  Synthetic: a wrong found answer was reported.  '), 'done', 'answers-held')
        hold = models.AnswerHold.objects.get()
        self.assertEqual((hold.set_by_id, hold.note, hold.withdraw_since),
                         (self.operator_user.pk, 'Synthetic: a wrong found answer was reported.', None))
        self.assertTrue(jobs.answer_hold_stands())
        page = self.ops.get(HOLDS).content.decode()
        for text in ('Synthetic: a wrong found answer was reported.', 'Release every answer hold',
                     '0 found answers in 0 documents'):
            self.assertIn(text, page)
        self.landed(self.ops.post(RELEASE, {'note': ' '}), 'error', 'release-note')
        self.landed(self.ops.post(RELEASE, {'note': 'Synthetic: checked.'}), 'done', 'answers-released')
        release = models.AnswerHoldRelease.objects.get(hold=hold)
        self.assertEqual((release.released_by_id, release.note), (self.operator_user.pk, 'Synthetic: checked.'))
        self.assertFalse(jobs.answer_hold_stands())
        self.landed(self.ops.post(RELEASE, {'note': 'Synthetic: nothing stands.'}), 'error', 'no-hold')

    def test_the_pages_lead_says_where_the_document_search_runs_whichever_way_the_answer_step_is_set(self):
        # INT-PREP's refutation of 2ba08eb7e, finding 3: release 3 installs AUTO_ANSWER 'off' (D-X-140 (3)), and no
        # search runs where the step is off - the lead said, whatever the step, that the search runs before the doctor
        # is asked. The console reads no feature setting (studio.features is their one reader), so its lead is one
        # paragraph true of every workspace: the search runs only where the step is on, and a hold matters only there
        lead = ("Wherever the answer step is on (<code>AUTO_ANSWER</code> <code>show</code> or <code>auto</code>, in a "
                "workspace inside the features' scope), the document search looks in the document for the answers to "
                "the coding review's questions before the doctor is asked; wherever it is off, nothing is searched and "
                "the doctor is asked. A hold stops the search at once, with no deploy: while one stands, no found answer "
                "is accepted, no member can use one and no automatic round is queued, and the next round of every "
                "document searches nothing. Rounds finish as before.")
        for auto_answer in ('off', 'show', 'auto'):
            with self.subTest(auto_answer=auto_answer), override_settings(ICD10='on', AUTO_ANSWER=auto_answer,
                                                                          FEATURE_SPECIALTIES=('all',)):
                page = self.ops.get(HOLDS).content.decode()
                self.assertEqual(re.findall(r'<p class="lead">(.*?)</p>', page, re.S), [lead])

    def test_withdraw_since_withdraws_exactly_the_found_answers_in_force_used_since_that_day(self):
        since = timezone.localdate() - timedelta(days=3)
        start = day_start(since)
        questions = [{'id': f'q{n}', 'text': f'Synthetic question {n}?', 'lines': ['L1'], 'codes': ['45385'],
                      'source': 'reader'} for n in range(1, 7)]
        enc = self.encounter(pdf=False)
        round_ = r.write_round(enc, codes=CODES, questions=questions)
        edge, before, after, rejected, unused, withdrawn = (found(round_, f'q{n}') for n in range(1, 7))
        act(before, Action.USED_AUTO, at=start - timedelta(microseconds=1))
        act(edge, Action.USED_AUTO, at=start)
        act(after, Action.USED, actor=self.reviewer, at=start + timedelta(days=1))
        act(rejected, Action.USED_AUTO, at=start + timedelta(hours=1))
        act(rejected, Action.REJECTED, actor=self.reviewer, at=start + timedelta(hours=2))
        act(withdrawn, Action.USED_AUTO, at=start + timedelta(hours=1))
        act(withdrawn, Action.WITHDRAWN, actor=self.operator_user, at=start + timedelta(hours=3))
        other = self.encounter(pdf=False, title='Synthetic second note')
        elsewhere = found(r.write_round(other, codes=CODES, questions=questions[:1]))
        act(elsewhere, Action.USED_AUTO, at=start + timedelta(hours=5))
        self.landed(self.hold(note='Synthetic: the answers used since then are wrong.', withdraw_since=since.isoformat()),
                    'done', 'answers-held')
        hold = models.AnswerHold.objects.get()
        self.assertEqual(hold.withdraw_since, since)
        made = Action.objects.filter(action=Action.WITHDRAWN).exclude(found_answer=withdrawn)
        self.assertEqual(sorted((str(item.found_answer_id), item.actor_id) for item in made),
                         sorted((str(row.pk), self.operator_user.pk) for row in (edge, after, elsewhere)))
        for row in (before, rejected, unused):
            with self.subTest(untouched=row.question_key):
                self.assertNotIn(Action.WITHDRAWN, [action for action, _ in acts(row)])
        self.assertEqual([action for action, _ in acts(withdrawn)], [Action.USED_AUTO, Action.WITHDRAWN])
        events = {event.encounter_id: (event.actor_id, event.data)
                  for event in models.AuditEvent.objects.filter(event='answers.found_withdrawn')}
        self.assertEqual(events, {enc.pk: (self.operator_user.pk, {'count': 2, 'hold': str(hold.pk)}),
                                  other.pk: (self.operator_user.pk, {'count': 1, 'hold': str(hold.pk)})})
        self.assertIn('3 found answers in 2 documents', self.ops.get(HOLDS).content.decode())
        self.ops.post(RELEASE, {'note': 'Synthetic: checked.'})
        for row in (edge, after, elsewhere):  # a release reinstates none
            self.assertEqual(acts(row)[-1][0], Action.WITHDRAWN)

    def test_a_withdrawal_date_is_a_date_no_later_than_today(self):
        today = timezone.localdate()
        for value in ((today + timedelta(days=2)).isoformat(), '2026-02-30', '30/10/2026', 'yesterday'):
            with self.subTest(value=value):
                self.landed(self.hold(note='Synthetic: a hold.', withdraw_since=value), 'error', 'withdraw-since')
        self.assertFalse(models.AnswerHold.objects.exists())
        self.assertEqual((operator.clean_withdraw_since(''), operator.clean_withdraw_since('  ')), (None, None))
        self.assertEqual(operator.clean_withdraw_since(today.isoformat()), today)

    def test_the_consoles_first_page_links_the_holds_page_whether_or_not_a_hold_stands(self):
        # the lead's decision A-Q1 of 2026-11-28: one line of ops_index.html, outside both branches of its standing holds
        link = f'<a href="{HOLDS}">Answer holds</a>'
        page = self.ops.get('/ops/').content.decode()
        self.assertIn('No hold stands', page)
        self.assertIn(link, page)
        reader = models.ProviderRun.objects.get(encounter=self.done(title='Synthetic held note'), purpose=jobs.READER)
        models.InterpreterHold.objects.create(reason='auth', http_status=401, vendor_status='authentication_error',
                                              violations=[], run=reader)
        page = self.ops.get('/ops/').content.decode()
        self.assertIn('Release every standing hold', page)
        self.assertIn(link, page)


# --- the holds page's list --------------------------------------------------------------------------------------------------

class HoldsListTests(KillSwitchCase):
    def test_the_list_names_the_documents_resting_on_found_answers_used_since_a_day_by_ids_and_counts(self):
        since = timezone.localdate() - timedelta(days=3)
        documents = {name: self.searched(title=f'ZZ-TITLE-{name} synthetic note') for name in 'abcde'}
        resting_a = self.automatic(*documents['a'])  # its latest round rests on its found answer, used today
        enc_b, round_b, row_b = documents['b']
        self.automatic(enc_b, round_b, row_b)
        act(row_b, Action.REJECTED, actor=self.reviewer)
        r.write_round(enc_b, codes=CODES)  # the round his "Not right" started: it rests on nothing
        self.automatic(*documents['c'], at=day_start(since) - timedelta(days=1))  # used before the day given
        resting_d = self.automatic(*documents['d'])
        act(documents['d'][2], Action.WITHDRAWN, actor=self.operator_user)  # withdrawn: its latest round still rests on it
        self.automatic(*documents['e'])
        models.Encounter.objects.filter(pk=documents['e'][0].pk).update(destroyed_at=timezone.now())
        now = timezone.now()
        Round.objects.filter(pk=resting_a.pk).update(created_at=now - timedelta(hours=2))
        Round.objects.filter(pk=resting_d.pk).update(created_at=now - timedelta(hours=1))
        enc_a, enc_d = documents['a'][0], documents['d'][0]
        rows, total = operator.resting_on_found(since)
        self.assertEqual(total, 2)
        self.assertEqual([(row['encounter_id'], row['reference'], row['workspace_id'], row['round'], row['used'],
                           row['withdrawn']) for row in rows],
                         [(enc_d.pk, str(enc_d.pk)[:8], self.ws.pk, 2, 1, 1),
                          (enc_a.pk, str(enc_a.pk)[:8], self.ws.pk, 2, 1, 0)])  # the latest rounds newest first
        page = self.ops.get(f'{HOLDS}?since={since.isoformat()}').content.decode()
        for name in 'ad':
            self.assertIn(str(documents[name][0].pk)[:8], page)
        for name in 'bce':
            self.assertNotIn(str(documents[name][0].pk)[:8], page)
        for words in ('ZZ-TITLE', BIOPSY, READING):  # ids and counts only
            self.assertNotIn(words, page)
        record = models.AccessRecord.objects.get(view=read_audit.OPS_LIST)
        self.assertEqual((record.encounter_ids, record.count, record.filters, record.actor_role),
                         ([str(enc_d.pk), str(enc_a.pk)], 2, {'list': 'answer_holds', 'since': since.isoformat()},
                          'operator'))
        self.ops.get(HOLDS)  # no day given: no list, and a read of nothing is recorded too
        empty = models.AccessRecord.objects.get(view=read_audit.OPS_LIST, filters__since=None)
        self.assertEqual((empty.encounter_ids, empty.count, empty.filters), ([], 0, {'list': 'answer_holds',
                                                                                    'since': None}))

    def test_the_list_is_recorded_before_it_is_served_and_the_two_acts_record_no_read(self):
        with mock.patch.object(read_audit, 'record', side_effect=read_audit.NotRecorded(read_audit.NOT_RECORDED)):
            refused = self.ops.get(f'{HOLDS}?since=2026-11-01')
            self.assertEqual((refused.status_code, refused.content.decode()), (503, read_audit.NOT_RECORDED))
            held = self.hold(note='Synthetic: a hold.')
            self.assertEqual((held.status_code, held['Location']), (303, f'{HOLDS}?done=answers-held'))
            released = self.ops.post(RELEASE, {'note': 'Synthetic: checked.'})
            self.assertEqual((released.status_code, released['Location']), (303, f'{HOLDS}?done=answers-released'))
        self.assertFalse(models.AccessRecord.objects.exists())
        self.assertEqual((models.AnswerHold.objects.count(), models.AnswerHoldRelease.objects.count()), (1, 1))


# --- the hold's lock (studio.jobs: the answer hold) ----------------------------------------------------------------------

class HoldLockTests(KillSwitchCase):
    def test_setting_a_hold_takes_the_lock_exclusive_before_it_writes_and_again_to_withdraw(self):
        with CaptureQueriesContext(connection) as queries:
            operator.set_answer_hold(user=self.operator_user, note='Synthetic: held.')
        sql = [query['sql'] for query in queries.captured_queries]
        exclusive = next(index for index, text in enumerate(sql) if 'pg_advisory_xact_lock(' in text)
        insert = next(index for index, text in enumerate(sql) if text.startswith('INSERT INTO "studio_answerhold"'))
        self.assertLess(exclusive, insert)
        self.assertIn(str(jobs.ANSWER_HOLD_LOCK_KEY), sql[exclusive])
        with CaptureQueriesContext(connection) as queries:
            operator.set_answer_hold(user=self.operator_user, note='Synthetic: held.', withdraw_since=timezone.localdate())
        self.assertEqual(sum('pg_advisory_xact_lock(' in query['sql'] for query in queries.captured_queries), 2)

    def test_the_hold_stands_even_if_its_withdrawal_fails(self):
        # the kill switch's first duty is to stop: its withdrawal runs after the hold is committed, never with it; the
        # failure is raised as WithdrawalNotRun (refutation round 1, A-r1-withdraw-0), never as a hold that withdrew
        raised = None
        with mock.patch.object(operator, 'withdraw_found_answers', side_effect=DatabaseError('synthetic failure')):
            try:
                operator.set_answer_hold(user=self.operator_user, note='Synthetic: held.',
                                         withdraw_since=timezone.localdate())
            except operator.WithdrawalNotRun as exc:
                raised = exc
            except DatabaseError as exc:  # the failure left as it came: a 500 that says nothing of the hold
                self.fail(f'the failed withdrawal was not named as one: {exc!r}')
        self.assertIsInstance(raised, operator.WithdrawalNotRun)
        self.assertIsInstance(raised.__cause__, DatabaseError)
        self.assertTrue(jobs.answer_hold_stands())

    def test_a_withdrawal_that_did_not_run_says_so_names_what_is_in_force_and_runs_again_under_its_hold(self):
        # refutation round 1 (A-r1-withdraw-0, A-r1-idempotent-2): the withdrawal fails late - after its acts and its
        # cancellation were written - and rolls back whole while the hold stands. The operator is told so, never "the
        # hold is set" alone; the holds page names the found answers still in force (the rule the withdrawal applies),
        # never "0 found answers in 0 documents" alone, which reads like a withdrawal that found nothing; and its row
        # runs the withdrawal again under the same hold, with no second hold
        today = timezone.localdate()
        done_enc, _done_from, done_row = self.searched(title='Synthetic done note')
        done = self.members_round(done_enc, done_row)  # round 2 rests on its found answer
        queued_enc, _queued_from, queued_row = self.searched(title='Synthetic queued note')
        queued = self.members_round(queued_enc, queued_row, state_=Round.QUEUED)  # round 2 queued, carrying it
        real = operator.audit.record

        def refused_at_its_last_row(workspace, event, *args, **kwargs):
            if event == 'answers.found_withdrawn':
                raise DatabaseError('synthetic: the database refused the withdrawal')
            return real(workspace, event, *args, **kwargs)

        quiet = ops.admin_client(self.operator_user, raise_request_exception=False)  # a 500 is an answer, not a raise
        with mock.patch.object(operator.audit, 'record', side_effect=refused_at_its_last_row):
            response = quiet.post(HOLDS, {'note': 'Synthetic: the answers used today are wrong.',
                                          'withdraw_since': today.isoformat()})
        self.assertEqual(response.status_code, 303, 'the failed withdrawal answered without saying so')
        self.landed(response, 'error', 'withdrawal-not-run')
        hold = models.AnswerHold.objects.get()
        self.assertEqual(hold.withdraw_since, today)
        self.assertTrue(jobs.answer_hold_stands())
        # rolled back whole: both still in force, the queued round and its job still queued, the agent not refused
        self.assertEqual([acts(row) for row in (done_row, queued_row)], [[(Action.USED, self.reviewer.pk)]] * 2)
        self.assertEqual((models.Job.objects.get(encounter=queued_enc).state, Round.objects.get(pk=queued.pk).state),
                         (models.Job.QUEUED, Round.QUEUED))
        self.assertFalse(jobs.automatic_carries_withdrawn(done))
        self.assertEqual(len(operator.in_force_used_since(today)), 2)
        page = self.ops.get(HOLDS).content.decode()
        self.assertIn('<span class="flag warn">Not withdrawn</span> 2 found answers used since then still in force', page)
        self.assertIn(f'name="withdraw_again" value="{hold.pk}"', page)
        # the row runs it again under the same hold: both withdrawn, the queued round cancelled, its rows naming it
        self.landed(self.ops.post(HOLDS, {'withdraw_again': str(hold.pk)}), 'done', 'answers-withdrawn')
        self.assertEqual(models.AnswerHold.objects.count(), 1)
        self.assertEqual([acts(row)[-1] for row in (done_row, queued_row)],
                         [(Action.WITHDRAWN, self.operator_user.pk)] * 2)
        self.assertEqual((models.Job.objects.get(encounter=queued_enc).state, Round.objects.get(pk=queued.pk).state),
                         (models.Job.CANCELLED, Round.CANCELLED))
        events = {event.encounter_id: event.data
                  for event in models.AuditEvent.objects.filter(event='answers.found_withdrawn')}
        self.assertEqual(events, {done_enc.pk: {'count': 1, 'hold': str(hold.pk)},
                                  queued_enc.pk: {'count': 1, 'hold': str(hold.pk), 'cancelled_round': str(queued.pk),
                                                  'cancelled_number': 2}})
        self.assertTrue(jobs.automatic_carries_withdrawn(done))
        page = self.ops.get(HOLDS).content.decode()
        self.assertIn('2 found answers in 2 documents', page)
        self.assertNotIn('Not withdrawn', page)
        # run again with nothing left, it withdraws nothing
        self.landed(self.ops.post(HOLDS, {'withdraw_again': str(hold.pk)}), 'done', 'answers-withdrawn')
        self.assertEqual(models.FoundAnswerAction.objects.filter(action=Action.WITHDRAWN).count(), 2)
        self.assertEqual(models.AuditEvent.objects.filter(event='answers.found_withdrawn').count(), 2)
        # only a standing hold given a withdrawal date runs one
        undated, _withdrawn = operator.set_answer_hold(user=self.operator_user, note='Synthetic: held, nothing withdrawn.')
        released = models.AnswerHold.objects.create(note='Synthetic: released.', set_by=self.operator_user,
                                                    withdraw_since=today)
        models.AnswerHoldRelease.objects.create(hold=released, released_by=self.operator_user, note='Synthetic: done.')
        for ident in (str(undated.pk), str(released.pk), '00000000-0000-0000-0000-000000000000', 'not-an-id'):
            with self.subTest(withdraw_again=ident):
                self.landed(self.ops.post(HOLDS, {'withdraw_again': ident}), 'error', 'withdraw-again')

    def test_a_release_refuses_while_a_holds_withdrawal_is_owed_and_releases_once_it_has_run(self):
        # refutation round 2 (A-r2-clinical-1): a release of a hold whose withdrawal did not run erased the only trace of
        # it - the hold's row and its "Not withdrawn" flag - left the found answers in force for every later context, and
        # closed the door that runs the withdrawal again; a release now refuses whole while any standing hold given a
        # date still leaves found answers in force used since it, under the hold's lock, and goes through once it ran
        today = timezone.localdate()
        done_enc, _done_from, done_row = self.searched(title='Synthetic done note')
        done = self.members_round(done_enc, done_row)  # round 2 rests on its found answer
        queued_enc, _queued_from, queued_row = self.searched(title='Synthetic queued note')
        queued = self.members_round(queued_enc, queued_row, state_=Round.QUEUED)  # round 2 queued, carrying it
        real = operator.audit.record

        def refused_at_its_last_row(workspace, event, *args, **kwargs):
            if event == 'answers.found_withdrawn':
                raise DatabaseError('synthetic: the database refused the withdrawal')
            return real(workspace, event, *args, **kwargs)

        quiet = ops.admin_client(self.operator_user, raise_request_exception=False)
        with mock.patch.object(operator.audit, 'record', side_effect=refused_at_its_last_row):
            response = quiet.post(HOLDS, {'note': 'Synthetic: the answers used today are wrong.',
                                          'withdraw_since': today.isoformat()})
        self.landed(response, 'error', 'withdrawal-not-run')
        hold = models.AnswerHold.objects.get()
        flag = '<span class="flag warn">Not withdrawn</span> 2 found answers used since then still in force'
        # refused whole: nothing released, the hold, its flag and its door still there, both answers still in force
        self.landed(self.ops.post(RELEASE, {'note': 'Synthetic: checked.'}), 'error', 'withdrawal-owed')
        with CaptureQueriesContext(connection) as queries, self.assertRaises(operator.WithdrawalOwed):
            operator.release_answer_holds(user=self.operator_user, note='Synthetic: checked.')
        sql = [query['sql'] for query in queries.captured_queries]
        exclusive = next((index for index, text in enumerate(sql) if 'pg_advisory_xact_lock(' in text), None)
        read = next((index for index, text in enumerate(sql) if 'FROM "studio_answerhold"' in text), None)
        self.assertIsNotNone(exclusive, 'the release took no exclusive lock')
        self.assertLess(exclusive, read)  # the holds are read under the hold's exclusive lock
        self.assertFalse(models.AnswerHoldRelease.objects.exists())
        self.assertTrue(jobs.answer_hold_stands())
        page = self.ops.get(HOLDS).content.decode()
        self.assertIn(flag, page)
        self.assertIn(f'name="withdraw_again" value="{hold.pk}"', page)
        self.assertEqual(len(operator.in_force_used_since(today)), 2)
        self.assertEqual(Round.objects.get(pk=queued.pk).state, Round.QUEUED)
        # a page left open beside an undated hold - a second tab, a second operator - releases nothing either
        undated, _withdrawn = operator.set_answer_hold(user=self.operator_user, note='Synthetic: held, nothing withdrawn.')
        self.landed(self.ops.post(RELEASE, {'note': 'Synthetic: from a second tab.'}), 'error', 'withdrawal-owed')
        self.assertFalse(models.AnswerHoldRelease.objects.exists())
        with self.assertRaises(operator.WithdrawalOwed):
            operator.release_answer_holds(user=self.operator_user, note='Synthetic: checked.')
        # "Withdraw them now" runs it; then the release goes through, every standing hold released
        self.landed(self.ops.post(HOLDS, {'withdraw_again': str(hold.pk)}), 'done', 'answers-withdrawn')
        self.landed(self.ops.post(RELEASE, {'note': 'Synthetic: checked.'}), 'done', 'answers-released')
        self.assertEqual(set(models.AnswerHoldRelease.objects.values_list('hold_id', flat=True)), {hold.pk, undated.pk})
        self.assertEqual([acts(row)[-1] for row in (done_row, queued_row)],
                         [(Action.WITHDRAWN, self.operator_user.pk)] * 2)
        self.assertEqual(Round.objects.get(pk=queued.pk).state, Round.CANCELLED)
        self.assertTrue(jobs.automatic_carries_withdrawn(done))
        self.assertNotIn(flag, self.ops.get(HOLDS).content.decode())


class HoldLockGuardTests(SimpleTestCase):
    def test_the_lock_is_refused_outside_a_transaction(self):
        # outside one, a transaction lock would end with its own statement and guard nothing
        with self.assertRaises(RuntimeError):
            jobs.answer_hold_lock()


# --- a withdrawal and the rounds already made (studio.jobs; the lead's decisions A-Q4 of 2026-11-28, A-Q1 and A-Q3 of
# decisions-4) ---------------------------------------------------------------------------------------------------------

class WithdrawnRoundTests(KillSwitchCase):
    def withdraw_today(self):
        self.landed(self.hold(note='Synthetic: the answers used today are wrong.',
                              withdraw_since=timezone.localdate().isoformat()), 'done', 'answers-held')
        return models.AnswerHold.objects.get()

    def test_a_withdrawal_cancels_each_queued_round_carrying_an_answer_it_withdraws_and_no_other(self):
        queued_enc, queued_from, queued_row = self.searched(title='Synthetic queued note')
        queued = self.automatic(queued_enc, queued_from, queued_row, state_=Round.QUEUED)
        running_enc, running_from, running_row = self.searched(title='Synthetic running note')
        running = self.automatic(running_enc, running_from, running_row, state_=Round.RUNNING)
        # a round his own "Use" started carries the answer too: cancelled alike (the lead's decision A-Q1 of decisions-4)
        member_enc, _member_from, member_row = self.searched(title='Synthetic member note')
        member = self.members_round(member_enc, member_row, state_=Round.QUEUED)
        # an automatic round carrying only a found answer used before the day given: its document's other found answer,
        # used today, is withdrawn, but the round does not carry it - left queued
        kept_enc, kept_from, kept_row = self.searched(title='Synthetic kept note')
        kept = self.automatic(kept_enc, kept_from, kept_row, state_=Round.QUEUED,
                              at=day_start(timezone.localdate()) - timedelta(days=1))
        kept_other = found(kept_from, 'q2')
        act(kept_other, Action.USED, actor=self.reviewer)
        hold = self.withdraw_today()
        for label, enc, cancelled in (('automatic', queued_enc, queued), ('his own', member_enc, member)):
            with self.subTest(round=label):
                job = models.Job.objects.get(encounter=enc)
                self.assertEqual((job.state, job.error), (models.Job.CANCELLED, jobs.WITHDRAWN_JOB_ERROR))
                self.assertIsNotNone(job.finished_at)
                self.assertEqual(Round.objects.get(pk=cancelled.pk).state, Round.CANCELLED)
                self.assertEqual(models.Encounter.objects.get(pk=enc.pk).state, 'stopped')
                self.assertEqual(models.AuditEvent.objects.get(encounter=enc, event='answers.found_withdrawn').data,
                                 {'count': 1, 'hold': str(hold.pk), 'cancelled_round': str(cancelled.pk),
                                  'cancelled_number': 2})
        # a running one finishes; the round carrying nothing withdrawn is untouched
        self.assertEqual((models.Job.objects.get(encounter=running_enc).state, Round.objects.get(pk=running.pk).state),
                         (models.Job.RUNNING, Round.RUNNING))
        self.assertEqual((models.Job.objects.get(encounter=kept_enc).state, Round.objects.get(pk=kept.pk).state),
                         (models.Job.QUEUED, Round.QUEUED))
        for enc in (running_enc, kept_enc):
            self.assertEqual(models.AuditEvent.objects.get(encounter=enc, event='answers.found_withdrawn').data,
                             {'count': 1, 'hold': str(hold.pk)})
        self.assertEqual([acts(row)[-1][0] for row in (queued_row, running_row, member_row, kept_other)],
                         [Action.WITHDRAWN] * 4)
        self.assertEqual(acts(kept_row), [(Action.USED_AUTO, None)])
        # a cancelled round is never resumed; his own answer to the withdrawn question starts the next round
        for enc in (queued_enc, member_enc):
            self.assertIsNone(jobs.resume(enc, self.reviewer))
            resumed = self.client.post(f'/api/encounters/{enc.pk}/resume')
            self.assertEqual((resumed.status_code, resumed.json()['error']),
                             (409, 'There is no stopped coding review to resume.'))
            self.assertEqual(models.Job.objects.filter(encounter=enc).count(), 1)
        self.assertEqual(Round.objects.get(pk=queued.pk).state, Round.CANCELLED)
        started = self.accepted(queued_enc, {'changes': [{'found_answer': str(queued_row.pk),
                                                          'text': 'No biopsy was taken.'}]})
        self.assertEqual((started['number'], started['trigger']), (3, 'answers'))

    def test_a_round_the_withdrawal_cancelled_is_retried_as_a_new_round_never_resumed(self):
        # the lead's decision A-Q3 of decisions-4: it is shown as a failed round is, with release 2's Retry (lane U's
        # page reads decisions.retry_offered), and no new refusal is named: Retry is offered and works
        enc, round_, row = self.searched()
        mine = self.members_round(enc, row, state_=Round.QUEUED)
        self.withdraw_today()
        cancelled = Round.objects.get(pk=mine.pk)
        self.assertEqual(cancelled.state, Round.CANCELLED)
        self.assertTrue(decisions.retry_offered(models.Encounter.objects.get(pk=enc.pk), cancelled))
        self.assertIsNone(jobs.resume(enc, self.reviewer))
        retried = self.client.post(f'/api/encounters/{enc.pk}/retry')
        self.assertEqual(retried.status_code, 201, retried.content[:300])
        self.assertEqual((retried.json()['round']['number'], retried.json()['round']['trigger']), (3, Round.RETRY))
        third = Round.objects.get(encounter=enc, number=3)
        self.assertEqual(third.state, Round.QUEUED)
        self.assertNotIn(str(row.pk), jobs.found_named(third))  # read afresh: a context names found answers in force only
        self.assertEqual(models.Job.objects.get(idempotency_key=f'{jobs.CODE}:{third.pk}').state, models.Job.QUEUED)
        # release 2's rule is unchanged for a round a Stop cancelled with nothing withdrawn: resumed, never retried
        other, _other_from, other_row = self.searched(title='Synthetic second note')
        stopped = self.members_round(other, other_row, state_=Round.QUEUED)
        self.assertEqual(jobs.stop_encounter(other, self.reviewer), 1)
        self.assertFalse(decisions.retry_offered(models.Encounter.objects.get(pk=other.pk),
                                                 Round.objects.get(pk=stopped.pk)))
        refused = self.client.post(f'/api/encounters/{other.pk}/retry')
        self.assertEqual((refused.status_code, refused.json()['error']), (409, jobs.RETRY_NOTHING))
        self.assertIsNotNone(jobs.resume(other, self.reviewer))

    def test_the_page_shows_a_round_the_withdrawal_cancelled_as_failed_with_retry_and_never_resume(self):
        # the lead's decisions-4 A-Q3 and decisions-5 on the merged tree, over lane A's real withdrawal and rule (lane
        # U's own tests double the rule): lane U's page shows the cancelled round as failed with its sentence, offers
        # Retry, which works, and never Resume; the control, a round his Stop cancelled with nothing withdrawn, is
        # release 2's
        enc, _round, row = self.searched()
        self.members_round(enc, row, state_=Round.QUEUED)
        self.withdraw_today()
        progress = self.client.get(f'/api/encounters/{enc.pk}').json()['progress']
        self.assertEqual((progress['phase'], progress['error'], progress['can_resume'], progress['can_retry']),
                         ('failed', {'text': 'Stopped: an answer it used was withdrawn.'}, False, True))
        retried = self.client.post(f'/api/encounters/{enc.pk}/retry')
        self.assertEqual(retried.status_code, 201, retried.content[:300])
        self.assertEqual(self.client.get(f'/api/encounters/{enc.pk}').json()['round']['number'], 3)
        other, _other_from, other_row = self.searched(title='Synthetic second note')
        self.members_round(other, other_row, state_=Round.QUEUED)
        self.assertEqual(jobs.stop_encounter(other, self.reviewer), 1)
        control = self.client.get(f'/api/encounters/{other.pk}').json()['progress']
        self.assertEqual((control['phase'], control['can_resume'], control['can_retry']), ('stopped', True, False))

    def test_the_encounters_row_is_locked_before_the_job_which_is_read_again_under_its_lock(self):
        enc, round_, row = self.searched()
        self.automatic(enc, round_, row, state_=Round.QUEUED)
        with CaptureQueriesContext(connection) as queries:
            operator.set_answer_hold(user=self.operator_user, note='Synthetic: held.', withdraw_since=timezone.localdate())
        sql = [query['sql'] for query in queries.captured_queries]
        encounter_lock = next(index for index, text in enumerate(sql)
                              if 'FROM "studio_encounter"' in text and text.rstrip().endswith('FOR UPDATE'))
        job_lock = next(index for index, text in enumerate(sql) if 'FROM "studio_job"' in text and 'FOR UPDATE' in text)
        # a member's Stop takes the encounter's row, then its jobs': the same order, so neither waits on the other
        self.assertLess(encounter_lock, job_lock)
        self.assertNotIn('SKIP LOCKED', sql[job_lock])  # it waits for a claim in progress, so a claimed job is seen
        self.assertEqual(models.Job.objects.get(encounter=enc).state, models.Job.CANCELLED)

    def test_a_job_the_worker_claims_after_the_withdrawal_read_it_is_left_to_finish(self):
        enc, round_, row = self.searched()
        auto = self.automatic(enc, round_, row, state_=Round.QUEUED)
        job = models.Job.objects.get(encounter=enc)
        real, calls = jobs._job_round, []

        def claimed_meanwhile(item):
            if not calls:  # the worker's claim, committed between the withdrawal's read of the queue and its lock
                models.Job.objects.filter(pk=job.pk).update(state=models.Job.RUNNING, started_at=timezone.now(),
                                                            attempts=1)
            calls.append(item)
            return real(item)

        with mock.patch.object(jobs, '_job_round', side_effect=claimed_meanwhile):
            operator.set_answer_hold(user=self.operator_user, note='Synthetic: held.', withdraw_since=timezone.localdate())
        self.assertEqual(models.Job.objects.get(pk=job.pk).state, models.Job.RUNNING)
        self.assertEqual(Round.objects.get(pk=auto.pk).state, Round.QUEUED)
        self.assertEqual(acts(row)[-1][0], Action.WITHDRAWN)
        self.assertNotIn('cancelled_round', models.AuditEvent.objects.get(event='answers.found_withdrawn').data)

    def test_a_stopped_round_carrying_a_withdrawn_answer_is_never_resumed_but_may_be_retried(self):
        enc, round_, row = self.searched()
        auto = self.automatic(enc, round_, row, state_=Round.QUEUED)
        self.assertEqual(jobs.stop_encounter(enc, self.reviewer), 1)  # his Stop: the round is cancelled, resumable
        act(row, Action.WITHDRAWN, actor=self.operator_user)
        self.assertIsNone(jobs.resume(enc, self.reviewer))
        self.assertEqual((Round.objects.get(pk=auto.pk).state, models.Job.objects.filter(encounter=enc).count()),
                         (Round.CANCELLED, 1))
        self.assertTrue(decisions.retry_offered(models.Encounter.objects.get(pk=enc.pk), Round.objects.get(pk=auto.pk)))
        self.assertEqual(jobs.retry(enc, self.reviewer).number, 3)  # a new round, read afresh (A-Q3 of decisions-4)
        other, other_from, other_row = self.searched(title='Synthetic second note')
        self.automatic(other, other_from, other_row, state_=Round.QUEUED)
        jobs.stop_encounter(other, self.reviewer)
        self.assertIsNotNone(jobs.resume(other, self.reviewer))  # nothing withdrawn: Resume continues it, as in release 2


class WithdrawnRoundApprovalTests(KillSwitchCase):
    def approve(self, enc, user, kind, line='L1', code='45385'):
        return self.decide(enc, line, code, 'approve', user=user, kind=kind)

    def test_no_agent_approves_a_line_of_a_round_carrying_a_withdrawn_answer(self):
        enc, round_, row = self.searched()
        self.automatic(enc, round_, row)  # done: L1 45385 and L2 45380, ready
        act(row, Action.WITHDRAWN, actor=self.operator_user)
        refused = self.approve(enc, self.agent, 'agent')
        self.assertEqual((refused.status_code, refused.json()),
                         (403, {'error': decisions.WITHDRAWN_AGENT_REFUSED, 'details': {}}))
        # accepted as written, in plain words (the lead's decision A-Q4 of decisions-4); it reads true of a round his own
        # "Use" started as well (below)
        self.assertEqual(decisions.WITHDRAWN_AGENT_REFUSED,
                         'A person approves this: it was coded with a found answer CPT Studio withdrew.')
        act(row, Action.CHANGED, actor=self.reviewer)  # his change ends the withdrawal's being the latest act, not the rule
        self.assertEqual(self.approve(enc, self.agent, 'agent').status_code, 403)
        with override_settings(SYNTHETIC_ONLY=False):  # on real documents too, where D-F-37's refusal may answer first
            refused = self.approve(enc, self.agent, 'agent')
            self.assertEqual(refused.status_code, 403)
            self.assertIn(refused.json()['error'], (decisions.WITHDRAWN_AGENT_REFUSED, decisions.PERSON_APPROVES))
        self.assertFalse(models.CodeDecision.objects.filter(encounter=enc).exists())
        rejected = self.decide(enc, 'L1', '45385', 'reject', user=self.agent, kind='agent')  # approval only is refused
        self.assertEqual(rejected.status_code, 201, rejected.content[:300])
        self.assertEqual(self.approve(enc, self.reviewer, 'human', line='L2', code='45380').status_code, 201)
        # a round his own "Use" started, alike (the lead's decision A-Q1 of decisions-4)
        mine_enc, _mine_from, mine_row = self.searched(title='Synthetic member note')
        self.members_round(mine_enc, mine_row)
        act(mine_row, Action.WITHDRAWN, actor=self.operator_user)
        refused = self.approve(mine_enc, self.agent, 'agent')
        self.assertEqual((refused.status_code, refused.json()),
                         (403, {'error': decisions.WITHDRAWN_AGENT_REFUSED, 'details': {}}))
        self.assertFalse(models.CodeDecision.objects.filter(encounter=mine_enc).exists())
        self.assertEqual(self.approve(mine_enc, self.reviewer, 'human').status_code, 201)

    def test_an_agent_approves_as_before_where_no_round_carries_a_withdrawn_answer(self):
        enc, round_, row = self.searched()
        self.automatic(enc, round_, row)  # its found answer stands
        self.assertEqual(self.approve(enc, self.agent, 'agent').status_code, 201)
        # a round his own "Use" started, its found answer standing, is approved as in release 2's synthetic life - even
        # beside a withdrawn found answer of the same document that the round does not carry
        mine_enc, mine_from, mine_row = self.searched(title='Synthetic member note')
        self.members_round(mine_enc, mine_row)
        elsewhere = found(mine_from, 'q2')
        act(elsewhere, Action.USED, actor=self.reviewer)
        act(elsewhere, Action.WITHDRAWN, actor=self.operator_user)
        self.assertEqual(self.approve(mine_enc, self.agent, 'agent').status_code, 201)

    def test_the_action_list_never_offers_an_agent_the_approval_record_refuses(self):
        # the lead's decisions-5 (L-12, A-15): decisions.allowed_actions never offers approve to an agent on a round
        # carrying a withdrawn found answer, whoever started the round, so the list and record's 403 agree; reject and
        # the undo stay his, and a person - or an agent on a round carrying nothing withdrawn - is offered both
        enc, round_, row = self.searched()
        auto = self.automatic(enc, round_, row)  # done: L1 45385 and L2 45380, ready
        lines = {item['line']: item for item in auto.codes}

        def offered(user, shown, item, decision=None, **kwargs):
            return decisions.allowed_actions(item, decision, True, user=user, round_=shown, **kwargs)

        self.assertEqual(offered(self.agent, auto, lines['L1']), ['approve', 'reject'])  # nothing withdrawn yet
        act(row, Action.WITHDRAWN, actor=self.operator_user)
        ever = jobs.ever_withdrawn(jobs.found_named(auto))
        for line, item in lines.items():
            with self.subTest(line=line):
                self.assertEqual(offered(self.agent, auto, item), ['reject'])
                with self.assertNumQueries(0):  # given the withdrawn ids already read, as the page holds them
                    self.assertEqual(offered(self.agent, auto, item, withdrawn=ever), ['reject'])
                with self.assertNumQueries(0):  # nothing is read for a person
                    self.assertEqual(offered(self.reviewer, auto, item), ['approve', 'reject'])
                self.assertEqual(decisions.allowed_actions(item, None, True), ['approve', 'reject'])  # release 2's call
        # the list and record agree: the approval it does not offer is refused, what it offers is recorded
        refused = self.approve(enc, self.agent, 'agent')
        self.assertEqual((refused.status_code, refused.json()),
                         (403, {'error': decisions.WITHDRAWN_AGENT_REFUSED, 'details': {}}))
        rejected = self.decide(enc, 'L1', '45385', 'reject', user=self.agent, kind='agent')
        self.assertEqual(rejected.status_code, 201, rejected.content[:300])
        self.assertEqual(offered(self.agent, auto, lines['L1'], state.current_decisions(auto)['L1']), ['revoke'])
        self.assertEqual(self.approve(enc, self.reviewer, 'human', line='L2', code='45380').status_code, 201)
        # a round his own "Use" started, alike; a round beside a withdrawn answer it does not carry, as before
        mine_enc, _mine_from, mine_row = self.searched(title='Synthetic member note')
        mine = self.members_round(mine_enc, mine_row)
        act(mine_row, Action.WITHDRAWN, actor=self.operator_user)
        self.assertEqual(offered(self.agent, mine, mine.codes[0]), ['reject'])
        kept_enc, kept_from, kept_row = self.searched(title='Synthetic kept note')
        kept = self.members_round(kept_enc, kept_row)
        elsewhere = found(kept_from, 'q2')
        act(elsewhere, Action.USED, actor=self.reviewer)
        act(elsewhere, Action.WITHDRAWN, actor=self.operator_user)
        self.assertEqual(offered(self.agent, kept, kept.codes[0]), ['approve', 'reject'])
        self.assertEqual(self.approve(kept_enc, self.agent, 'agent').status_code, 201)
        # a round naming no found answer - every release-2 round - reads nothing for an agent either
        first = next(item for item in round_.codes if item['line'] == 'L1')
        with self.assertNumQueries(0):
            self.assertEqual(offered(self.agent, round_, first), ['approve', 'reject'])

    def test_the_rule_has_one_name_and_every_reader_calls_it(self):
        # the lead's decisions-5: jobs.automatic_carries_withdrawn keeps its name and signature for resume, record,
        # retry and the page (A-Q1's wider scope accepted), so a double of that one name is a double for every reader:
        # none reads a second name or a copy of the rule
        self.assertFalse(hasattr(jobs, 'carries_withdrawn'), 'one rule, one name')
        done_enc, done_from, done_row = self.searched()
        done = self.automatic(done_enc, done_from, done_row)  # done, its found answer standing: nothing withdrawn
        stopped_enc, stopped_from, stopped_row = self.searched(title='Synthetic stopped note')
        stopped = self.automatic(stopped_enc, stopped_from, stopped_row, state_=Round.QUEUED)
        self.assertEqual(jobs.stop_encounter(stopped_enc, self.reviewer), 1)  # cancelled by his Stop: resumable
        stopped.refresh_from_db()
        line = next(item for item in done.codes if item['line'] == 'L1')
        rule = mock.Mock(return_value=True)
        with mock.patch.object(jobs, 'automatic_carries_withdrawn', rule):
            listed, _total = operator.resting_on_found(timezone.localdate())
            readers = {
                'retryable': jobs.retryable(stopped),
                'retry_offered': decisions.retry_offered(models.Encounter.objects.get(pk=stopped_enc.pk), stopped),
                'allowed_actions': decisions.allowed_actions(line, None, True, user=self.agent, round_=done),
                'record': self.approve(done_enc, self.agent, 'agent').status_code,
                'holds list': {item['encounter_id']: item['person'] for item in listed}[done_enc.pk],
                'resume': jobs.resume(stopped_enc, self.reviewer),
            }
        self.assertEqual(readers, {'retryable': True, 'retry_offered': True, 'allowed_actions': ['reject'],
                                   'record': 403, 'holds list': True, 'resume': None})
        self.assertEqual({call.args[0].pk for call in rule.call_args_list}, {done.pk, stopped.pk})
        # the control: the real rule, on the same rounds, finds nothing withdrawn
        stopped.refresh_from_db()
        self.assertEqual((jobs.retryable(stopped), decisions.allowed_actions(line, None, True, user=self.agent,
                                                                             round_=done)),
                         (False, ['approve', 'reject']))
        self.assertEqual(self.approve(done_enc, self.agent, 'agent').status_code, 201)
        self.assertIsNotNone(jobs.resume(stopped_enc, self.reviewer))

    def test_the_holds_list_marks_a_round_carrying_a_withdrawn_answer_for_a_person(self):
        since = timezone.localdate()
        running_enc, running_from, running_row = self.searched(title='Synthetic running note')
        self.automatic(running_enc, running_from, running_row, state_=Round.RUNNING)
        standing_enc, standing_from, standing_row = self.searched(title='Synthetic standing note')
        self.automatic(standing_enc, standing_from, standing_row)
        mine_enc, _mine_from, mine_row = self.searched(title='Synthetic member note')
        self.members_round(mine_enc, mine_row)
        for row in (running_row, mine_row):
            act(row, Action.WITHDRAWN, actor=self.operator_user)
        rows, total = operator.resting_on_found(since)
        self.assertEqual(total, 3)
        self.assertEqual({row['encounter_id']: (row['round'], row['state'], row['withdrawn'], row['person'])
                          for row in rows},
                         {running_enc.pk: (2, Round.RUNNING, 1, True), standing_enc.pk: (2, Round.DONE, 0, False),
                          mine_enc.pk: (2, Round.DONE, 1, True)})  # his own round alike (A-Q1 of decisions-4)
        page = self.ops.get(f'{HOLDS}?since={since.isoformat()}').content.decode()
        self.assertEqual(page.count('<span class="flag warn">A person only</span>'), 2)

    def test_an_agents_approvals_made_before_the_withdrawal_stand_and_the_list_counts_them_for_a_person(self):
        # the lead's decision A-Q2 of decisions-4: they are listed for a person ("A person only"), never revoked
        today = timezone.localdate()
        enc, round_, row = self.searched()
        auto = self.automatic(enc, round_, row)  # done: L1 45385 and L2 45380, ready
        self.assertEqual(self.approve(enc, self.agent, 'agent').status_code, 201)  # nothing withdrawn yet: allowed
        self.assertEqual(self.approve(enc, self.reviewer, 'human', line='L2', code='45380').status_code, 201)
        # his own round, whose agent's approval a person undid: nothing of it stands
        mine_enc, _mine_from, mine_row = self.searched(title='Synthetic member note')
        self.members_round(mine_enc, mine_row)
        self.assertEqual(self.approve(mine_enc, self.agent, 'agent').status_code, 201)
        undone = str(models.CodeDecision.objects.get(encounter=mine_enc).pk)
        self.assertEqual(self.decide(mine_enc, 'L1', '45385', 'revoke', decision=undone).status_code, 201)
        # a round whose found answer was used the day before, which the withdrawal leaves alone: not counted
        kept_enc, kept_from, kept_row = self.searched(title='Synthetic kept note')
        self.automatic(kept_enc, kept_from, kept_row, at=day_start(today) - timedelta(hours=1))
        self.assertEqual(self.approve(kept_enc, self.agent, 'agent').status_code, 201)
        decided = list(models.CodeDecision.objects.order_by('sequence').values_list('pk', 'action', 'reviewer_kind'))
        states = {pk: models.Encounter.objects.get(pk=pk).state for pk in (enc.pk, mine_enc.pk, kept_enc.pk)}
        self.landed(self.hold(note='Synthetic: the answers used today are wrong.', withdraw_since=today.isoformat()),
                    'done', 'answers-held')
        self.assertEqual([acts(item)[-1][0] for item in (row, mine_row, kept_row)],
                         [Action.WITHDRAWN, Action.WITHDRAWN, Action.USED_AUTO])
        # the withdrawal revoked nothing: the same decisions, the same current ones, the same states
        self.assertEqual(
            list(models.CodeDecision.objects.order_by('sequence').values_list('pk', 'action', 'reviewer_kind')), decided)
        self.assertEqual({line: (item.action, item.reviewer_kind) for line, item in state.current_decisions(auto).items()},
                         {'L1': ('approve', 'agent'), 'L2': ('approve', 'human')})
        self.assertEqual({pk: models.Encounter.objects.get(pk=pk).state for pk in states}, states)
        since = today - timedelta(days=1)
        rows, _total = operator.resting_on_found(since)
        self.assertEqual({item['encounter_id']: (item['person'], item['agent_approvals']) for item in rows},
                         {enc.pk: (True, 1), mine_enc.pk: (True, 0), kept_enc.pk: (False, 0)})
        page = self.ops.get(f'{HOLDS}?since={since.isoformat()}').content.decode()
        self.assertEqual(page.count('1 code approved by an agent'), 1)

    def test_no_round_marked_for_a_person_is_ever_cut_from_the_list(self):
        # refutation round 1 (A-r1-agent-0; the lead's decision A-Q2 of decisions-4): the list stops at its limit, newest
        # first - and the rounds made before a withdrawal are the oldest - so the cut fell on exactly the rows a person
        # must see. Every round marked "A person only" is listed, first; the others fill the rest, newest first
        today = timezone.localdate()
        old_enc, old_from, old_row = self.searched(title='Synthetic oldest note')
        oldest = self.automatic(old_enc, old_from, old_row)  # done: L1 45385 and L2 45380, ready
        self.assertEqual(self.approve(old_enc, self.agent, 'agent').status_code, 201)  # nothing withdrawn yet: allowed
        newer = [self.searched(title=f'Synthetic newer note {n}') for n in range(3)]
        rounds = [self.automatic(*item) for item in newer]
        act(old_row, Action.WITHDRAWN, actor=self.operator_user)
        now = timezone.now()
        Round.objects.filter(pk=oldest.pk).update(created_at=now - timedelta(hours=5))
        for hours, round_ in zip((3, 2, 1), rounds):
            Round.objects.filter(pk=round_.pk).update(created_at=now - timedelta(hours=hours))
        rows, total = operator.resting_on_found(today, limit=2)
        self.assertEqual(total, 4)
        self.assertEqual([(item['encounter_id'], item['person'], item['agent_approvals']) for item in rows],
                         [(old_enc.pk, True, 1), (newer[2][0].pk, False, 0)])
        # the page, with the console's limit lowered: the marked document and its agent's approval are on it
        with mock.patch.object(operator, 'LIST_LIMIT', 2):
            page = self.ops.get(f'{HOLDS}?since={today.isoformat()}').content.decode()
        self.assertIn(str(old_enc.pk)[:8], page)
        self.assertEqual(page.count('1 code approved by an agent'), 1)
        self.assertIn('2 of 4 shown: every document marked "A person only" first', page)
        record = models.AccessRecord.objects.filter(view=read_audit.OPS_LIST).latest('created_at')
        self.assertEqual(record.encounter_ids, [str(old_enc.pk), str(newer[2][0].pk)])
        # more marked rounds than the limit: every one is listed, and nothing else
        for _enc, _from, row in newer[:2]:
            act(row, Action.WITHDRAWN, actor=self.operator_user)
        rows, total = operator.resting_on_found(today, limit=2)
        self.assertEqual((total, [(item['encounter_id'], item['person']) for item in rows]),
                         (4, [(newer[1][0].pk, True), (newer[0][0].pk, True), (old_enc.pk, True)]))


# --- a withdrawal racing a member's act, on two real connections (refutation round 1, A-r1-withdraw-1) ------------------

class WithdrawalRaceTests(FoundAnswersMixin, r.CustomerCase, TransactionTestCase):
    """His "Use" started round 2, carrying the found answer F; his Stop cancelled it. He clicks Resume while an operator
    sets a hold withdrawing F. The withdrawal locks the rows of the encounters it withdraws from before it reads the
    queue, and every member act takes its encounter's row first (studio.jobs.cancel_withdrawn_rounds), so the two are
    serialized either way round: a Resume already in flight commits first and the withdrawal cancels the round it queued;
    a Resume that comes after waits for the withdrawal and reads it. Each ordering is forced through the database's own
    lock waits (pg_blocking_pids), never a sleep inside a transaction; both ended with round 2 queued again, carrying a
    withdrawn answer, before that round."""

    def setUp(self):
        super().setUp()
        self.operator_user = r.f.user('platform-operator')
        self.enc, _from, self.row = self.searched()
        self.mine = self.members_round(self.enc, self.row, state_=Round.QUEUED)
        self.assertEqual(jobs.stop_encounter(self.enc, self.reviewer), 1)  # round 2 cancelled by his Stop: resumable
        self.results, self.pids = {}, {}

    def start(self, name, act):
        """``act`` on a thread of its own, named ``name``, on its own connection: its backend's pid, then its outcome."""
        def run():
            try:
                with connection.cursor() as cursor:
                    cursor.execute('SELECT pg_backend_pid()')
                    self.pids[name] = cursor.fetchone()[0]
                self.results[name] = ('done', act())
            except BaseException as exc:  # noqa: BLE001 - kept for the assertions
                self.results[name] = ('raised', exc)
            finally:
                connection.close()
        thread = threading.Thread(target=run, name=name, daemon=True)
        thread.start()
        return thread

    def waits_for(self, waiter, holder) -> bool:
        if waiter not in self.pids or holder not in self.pids:
            return False
        with connection.cursor() as cursor:
            cursor.execute('SELECT %s::int = ANY(pg_blocking_pids(%s::int))', [self.pids[holder], self.pids[waiter]])
            return bool(cursor.fetchone()[0])

    def until(self, condition, message, timeout=20.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if condition():
                return
            time.sleep(0.02)
        self.fail(message)

    def resume(self):
        return jobs.resume(self.enc, self.reviewer)

    def withdraw(self):
        return operator.set_answer_hold(user=self.operator_user, note='Synthetic: the answers used today are wrong.',
                                        withdraw_since=timezone.localdate())

    def assert_no_round_carries_it_queued(self):
        self.assertEqual(acts(self.row)[-1], (Action.WITHDRAWN, self.operator_user.pk))
        self.assertEqual(Round.objects.get(pk=self.mine.pk).state, Round.CANCELLED)
        self.assertFalse(models.Job.objects.filter(encounter=self.enc, state=models.Job.QUEUED).exists())
        self.assertIsNone(jobs.claim_next())  # nothing the worker could code with the withdrawn answer

    def test_a_resume_in_flight_commits_first_and_the_withdrawal_cancels_the_round_it_queued(self):
        read, go = threading.Event(), threading.Event()
        real = jobs.automatic_carries_withdrawn

        def read_then_wait(round_, withdrawn=None):
            answer = real(round_, withdrawn)
            if threading.current_thread().name == 'resume':
                read.set()  # Resume holds the encounter's row and has read "not withdrawn"
                go.wait(30)
            return answer

        threads = []
        with mock.patch.object(jobs, 'automatic_carries_withdrawn', side_effect=read_then_wait):
            try:
                threads.append(self.start('resume', self.resume))
                self.assertTrue(read.wait(20), 'the Resume never read the rule')
                threads.append(self.start('withdrawal', self.withdraw))
                self.until(lambda: self.waits_for('withdrawal', 'resume'), 'the withdrawal never waited for the Resume')
            finally:
                go.set()
                for thread in threads:
                    thread.join(30)
        self.assertEqual([self.results[name][0] for name in ('resume', 'withdrawal')], ['done', 'done'], self.results)
        resumed = self.results['resume'][1]
        self.assertIsNotNone(resumed)  # it committed first, re-queuing round 2 ...
        self.assertEqual((models.Job.objects.get(pk=resumed.pk).state, models.Job.objects.get(pk=resumed.pk).error),
                         (models.Job.CANCELLED, jobs.WITHDRAWN_JOB_ERROR))  # ... and the withdrawal cancelled it
        self.assertEqual(models.AuditEvent.objects.get(event='answers.found_withdrawn').data['cancelled_round'],
                         str(self.mine.pk))
        self.assert_no_round_carries_it_queued()

    def test_a_resume_after_the_withdrawal_read_its_queue_waits_for_it_and_reads_it(self):
        paused, go = threading.Event(), threading.Event()
        real = operator.audit.record

        def paused_after_the_queue(workspace, event, *args, **kwargs):
            if event == 'answers.found_withdrawn' and threading.current_thread().name == 'withdrawal':
                paused.set()  # its acts written and the queue read, not yet committed
                go.wait(30)
            return real(workspace, event, *args, **kwargs)

        threads = []
        with mock.patch.object(operator.audit, 'record', side_effect=paused_after_the_queue):
            try:
                threads.append(self.start('withdrawal', self.withdraw))
                self.assertTrue(paused.wait(20), 'the withdrawal never reached its audit row')
                threads.append(self.start('resume', self.resume))
                self.until(lambda: 'resume' in self.results or self.waits_for('resume', 'withdrawal'),
                           'the Resume neither finished nor waited')
            finally:
                go.set()
                for thread in threads:
                    thread.join(30)
        self.assertEqual([self.results[name][0] for name in ('withdrawal', 'resume')], ['done', 'done'], self.results)
        self.assertIsNone(self.results['resume'][1])  # it waited, then read the withdrawal: nothing to resume
        self.assert_no_round_carries_it_queued()


# --- a release racing a hold's withdrawal, on two real connections (refutation round 2, A-r2-repairs-2) ------------------

@override_settings(STORAGES=PLAIN_STATIC)
class ReleaseRaceTests(FoundAnswersMixin, r.CustomerCase, TransactionTestCase):
    """A withdrawal looks its hold up, then takes the hold's exclusive lock in a transaction of its own: "Withdraw them
    now" (_withdraw_again) and a hold's first withdrawal (set_answer_hold's second transaction). A release by another
    operator, or another tab, that commits in between - it owes nothing, so it is not refused - lets a member's "Use"
    through, since no hold stands; the withdrawal then reads the hold again under its lock and withdraws nothing, so a
    use made after the release is never credited to a released hold. The withdrawal thread is held just before it asks
    for the lock (the lock's own function, wrapped to wait and then call itself: no statement of it has run, so no
    transaction is open); the release and the "Use" then run on the test's own connection, and every wait is an event,
    never a sleep."""

    def setUp(self):
        super().setUp()
        self.operator_user = r.f.user('platform-operator')
        self.other_operator = r.f.user('platform-operator-two')
        self.enc, _from, self.row = self.searched(title='Synthetic second note')  # accepted, nobody has acted on it
        self.results, self.locks = {}, []

    def start(self, act):
        """``act`` on a thread named "withdrawal", on its own connection; its outcome kept."""
        def run():
            try:
                self.results['withdrawal'] = ('done', act())
            except BaseException as exc:  # noqa: BLE001 - kept for the assertions
                self.results['withdrawal'] = ('raised', exc)
            finally:
                connection.close()
        thread = threading.Thread(target=run, name='withdrawal', daemon=True)
        thread.start()
        return thread

    def held_before(self, nth, asked, go):
        """jobs.answer_hold_lock, waiting in the withdrawal thread before its ``nth`` exclusive request until ``go``."""
        real = jobs.answer_hold_lock

        def lock(*, exclusive=False):
            if exclusive and threading.current_thread().name == 'withdrawal':
                self.locks.append('exclusive')
                if len(self.locks) == nth:
                    asked.set()
                    self.assertTrue(go.wait(30), 'the test never let the withdrawal go on')
            return real(exclusive=exclusive)
        return lock

    def release_and_use(self):
        """Another operator releases every hold (it owes nothing, so it goes through), then the reviewer uses the found
        answer - no hold stands - and his "Use" is recorded."""
        released = ops.admin_client(self.other_operator).post(RELEASE, {'note': 'Synthetic: checked, resume it.'})
        self.assertEqual((released.status_code, released['Location']), (303, f'{HOLDS}?done=answers-released'))
        self.assertFalse(jobs.answer_hold_stands())
        used = self.send(self.enc, {'found': [{'found_answer': str(self.row.pk), 'use': True}]})
        self.assertEqual(used.status_code, 201, used.content[:300])
        self.assertEqual(acts(self.row), [(Action.USED, self.reviewer.pk)])

    def assert_nothing_withdrawn(self):
        self.assertEqual(acts(self.row), [(Action.USED, self.reviewer.pk)])
        self.assertFalse(models.AuditEvent.objects.filter(event='answers.found_withdrawn').exists())
        self.assertFalse(Action.objects.filter(action=Action.WITHDRAWN).exists())

    def test_withdraw_them_now_reads_the_hold_again_under_its_lock(self):
        # a dated hold whose withdrawal ran and found nothing; a page left open still offers "Withdraw them now"
        hold, withdrawn = operator.set_answer_hold(user=self.operator_user, note='Synthetic: held.',
                                                   withdraw_since=timezone.localdate())
        self.assertEqual(withdrawn, {})
        asked, go = threading.Event(), threading.Event()
        operator_a = ops.admin_client(self.operator_user)
        with mock.patch.object(jobs, 'answer_hold_lock', side_effect=self.held_before(1, asked, go)):
            thread = self.start(lambda: operator_a.post(HOLDS, {'withdraw_again': str(hold.pk)}))
            try:
                self.assertTrue(asked.wait(20), 'the withdrawal never asked for the lock')  # it looked the hold up
                self.release_and_use()
            finally:
                go.set()
                thread.join(30)
        self.assertEqual(self.results['withdrawal'][0], 'done', self.results)
        response = self.results['withdrawal'][1]
        self.assertEqual((response.status_code, response['Location']), (303, f'{HOLDS}?error=withdraw-again'))
        self.assert_nothing_withdrawn()

    def test_a_holds_first_withdrawal_reads_the_hold_again_under_its_lock(self):
        # the hold is committed in its own transaction; a release lands before its withdrawal's transaction takes the lock
        asked, go = threading.Event(), threading.Event()
        operator_a = ops.admin_client(self.operator_user)
        with mock.patch.object(jobs, 'answer_hold_lock', side_effect=self.held_before(2, asked, go)):
            thread = self.start(lambda: operator_a.post(HOLDS, {'note': 'Synthetic: the answers used today are wrong.',
                                                                'withdraw_since': timezone.localdate().isoformat()}))
            try:
                self.assertTrue(asked.wait(20), "the hold's withdrawal never asked for the lock")
                self.assertTrue(jobs.answer_hold_stands())  # its first transaction committed the hold
                self.release_and_use()
            finally:
                go.set()
                thread.join(30)
        self.assertEqual(self.results['withdrawal'][0], 'done', self.results)
        response = self.results['withdrawal'][1]
        self.assertEqual((response.status_code, response['Location']), (303, f'{HOLDS}?error=hold-released'))
        self.assertEqual(self.locks, ['exclusive', 'exclusive'])
        self.assert_nothing_withdrawn()


# --- the purposes' labels (D-X-68) ----------------------------------------------------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)
class PurposeLabelTests(r.CustomerCase, TestCase):
    def test_each_of_the_four_purposes_has_its_label_and_they_are_studio_run_round3s(self):
        self.assertEqual(jobs.PURPOSE_LABELS, {'coding_reader': 'Coding review', 'coding_checker': 'Second check',
                                               'answer_finder': 'Document search',
                                               'answer_checker': 'Document search check'})
        self.assertEqual((jobs.ANSWER_FINDER, jobs.ANSWER_CHECKER), ('answer_finder', 'answer_checker'))
        self.assertLessEqual(set(jobs.PURPOSES), set(jobs.PURPOSE_LABELS))
        [index] = [item for item in models.ProviderRun._meta.indexes if item.name == 'studio_run_round3']
        self.assertEqual(index.condition.children, [('purpose__in', list(jobs.PURPOSE_LABELS))])
        self.assertLessEqual(max(map(len, jobs.PURPOSE_LABELS)),
                             models.ProviderRun._meta.get_field('purpose').max_length)

    def test_the_round_card_and_the_standing_holds_name_a_run_by_its_label(self):
        enc = self.done(title='Synthetic labels note')
        reader = models.ProviderRun.objects.get(encounter=enc, purpose=jobs.READER)
        checker = models.ProviderRun.objects.get(encounter=enc, purpose=jobs.CHECKER)
        self.assertEqual((operator.run_view(reader)['role'], operator.run_view(checker)['role']),
                         ('Coding review', 'Second check'))
        models.InterpreterHold.objects.create(reason='auth', http_status=401, vendor_status='authentication_error',
                                              violations=[], run=reader)
        page = ops.admin_client(r.f.user('platform-operator')).get('/ops/').content.decode()
        self.assertIn(f'{reader.pk}</a> (Coding review)', page)


# --- the round card's date of service (refutation round 2, A-r2-clinical-4) -----------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)
class RoundCardDateTests(r.CustomerCase, TestCase):
    """The round card says what the coding review read (release 1, C2): for a round coded with a date of service the
    practice corrected (R3-5: the round's date of service is its context's service_date_corrected when it has one - its
    coder was told it and its lists read for it), that date, beside the one entered at upload; a round with no correction
    keeps release 1's row byte for byte, and the card shows neither date until the content is opened."""

    def test_the_card_names_the_corrected_date_its_round_was_coded_with(self):
        enc = self.encounter(pdf=False)  # entered at upload: 2026-11-02, medicare
        first = r.write_round(enc, codes=[r.row('45385', 'ready')])
        second = r.write_round(enc, codes=[r.row('45385', 'ready')])
        Round.objects.filter(pk=second.pk).update(
            context={**second.context, jobs.ICD10_KEY: 'on', jobs.CORRECTED_DATE_KEY: '2026-10-30'})
        second.refresh_from_db()
        view = operator.round_view(second, content=True)
        self.assertEqual((view.get('service_date'), view.get('service_date_corrected')), ('2026-11-02', '2026-10-30'))
        self.assertIsNone(operator.round_view(first, content=True).get('service_date_corrected'))
        closed = operator.round_view(second)
        self.assertEqual({'service_date', 'service_date_corrected'} & set(closed), set())
        client = ops.admin_client(r.f.user('platform-operator'))
        metadata = client.get(f'/ops/encounters/{enc.pk}').content.decode()
        self.assertNotIn('2026-10-30', metadata)
        open_content(client, enc)
        page = client.get(f'/ops/encounters/{enc.pk}').content.decode()
        self.assertIn('date of service 2026-10-30 (corrected by the practice; entered at upload 2026-11-02) · '
                      'insurance medicare · 0 answer(s)', page)
        self.assertIn('<td>date of service 2026-11-02 · insurance medicare · 0 answer(s)</td>', page)  # round 1
