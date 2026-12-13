"""THE CHECK COMES FIRST, AND ONE AUTOMATIC RE-CHECK (lane B's B6l: the lead's D893 P2 and the OWNER's D894, "do your
recommend" - the checker run again once automatically, about $0.06-0.12 a note, over the doctor confirming every row).

- P2: while a table note's check is out (its check_table job queued or running) every act of his through the note route
  is refused 409 `checking` with Sign's own sentence, appending nothing - so the check's record always stands before his
  acts; once it lands his acts are taken.
- P4b (i): a checker read that was made and failed (declined, too long, unreadable, failed) is sent ONCE more in the same
  job - and so is a failed referee read; every re-send through every gate (its count row first, the $3 ceiling with ITS
  worst case, a hold, an unknown outcome); never a second re-send; only then the fail-closed end, as before.
- P4b (ii): a table draft whose check was LOST (its job ended with no record) is queued ONCE more - never twice for one
  draft, never once an act of his stands on it, never over a send whose outcome is unknown.
The writer is tests.test_dictation_stage's FakeWriter (live mode, in process: nothing leaves it); the answers are
fixtures (tests/dictation_table_checker_support.py). Made-up words only."""
from __future__ import annotations

import json
from decimal import Decimal
from unittest import mock

from django.test import override_settings

from dictation import models as dm
from dictation import worker
from dictation.note import checks, compose, labels
from studio.fable import client as fable_client
from studio.fable import pricing
from studio.models import AuditEvent
from tests import dictation_table_checker_support as cs
from tests.test_dictation_stage import NOW, FakeWriter
from tests.test_dictation_table_checker_stage import ANSWER, CheckerCase, said

def pricing_units(usd):
    """Lane B's B6m: a reserve of ``usd`` dollars in the run's own units."""
    from dictation.note import request as note_request
    return note_request.usd_units(Decimal(usd))


FAILED_SEND = fable_client.Outcome(state='failed', sent=True, failure_kind='failed', http_status=500,
                                   error='synthetic server error')
# each way a read that was made can fail: (name, its outcome, the kind its record says)
FAILURES = (('unreadable', said('the rows are fine'), labels.UNREADABLE),
            ('declined', said('{}', stop='refusal'), 'declined'),
            ('cut', said('{"tables":', stop='max_tokens'), 'too_long'),
            ('failed', FAILED_SEND, 'failed'))


class RecheckCase(CheckerCase):
    def act(self, dictation, op):
        review = compose.review_payload(dm.Dictation.objects.get(pk=dictation.pk))
        return self.client.post(f'/api/dictations/{dictation.pk}/note', json.dumps(
            {'draft': review['draft'], 'revision': review['revision'], 'op': op}), content_type='application/json')

    def his_ops(self, dictation):
        """Every answer the review offers now, and a typed field's [Edit]: what his acts can be."""
        review = compose.review_payload(dm.Dictation.objects.get(pk=dictation.pk))
        ops = [{'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Vein Center'}]
        for item in review['items']:
            for choice in item.get('choices', ()):
                op = dict(choice['op'])
                if choice.get('text'):
                    op[choice['text']] = 'Synthetic typed answer.'
                ops.append(op)
        for entry in review['not_in_note'] + review['used_and_set_aside']:
            for choice in entry.get('choices', ()):
                ops.append({'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': choice})
        return ops

    def counts(self, dictation):
        draft = compose.live_draft(dictation)
        return (dm.NoteEdit.objects.filter(draft=draft).count(), dm.NoteDecision.objects.filter(draft=draft).count(),
                dm.Dictation.objects.get(pk=dictation.pk).last_change_at)


class TheCheckComesFirstTests(RecheckCase):
    def test_every_act_of_his_waits_while_the_check_is_queued_or_running_and_is_taken_once_it_lands(self):
        from dictation import views_note
        dictation, draft, check = self.written()
        ops = self.his_ops(dictation)
        self.assertGreaterEqual(len(ops), 4)
        for state in (dm.DictationJob.QUEUED, dm.DictationJob.RUNNING):
            dm.DictationJob.objects.filter(pk=check.pk).update(state=state)
            before = self.counts(dictation)
            for op in ops:
                with self.subTest(state=state, op=op):
                    response = self.act(dictation, op)
                    self.assertEqual(response.status_code, 409, response.content[:300])
                    self.assertEqual((response.json()['details']['refusal'], response.json()['error']),
                                     ('checking', views_note.TABLE_CHECKING_ACT))  # B6m (R14-VIEW-2): its own words
            self.assertEqual(self.counts(dictation), before, 'nothing appended')
        dm.DictationJob.objects.filter(pk=check.pk).update(state=dm.DictationJob.QUEUED)
        writer, end = self.checked(dictation, check, [said(cs.agreeing_answer(self.as_written(dictation)))])
        self.assertEqual(end, dm.DictationJob.SUCCEEDED)
        response = self.act(dictation, ops[0])
        self.assertEqual(response.status_code, 200, response.content[:300])
        loaded = compose.load(dictation)
        self.assertTrue(loaded.evaluation.table_check_first, "the record stands before his act")
        # never a dead button once it landed: every answer offered now is taken or refused for its own reason - none waits
        for op in self.his_ops(dictation):
            with self.subTest(after=op):
                response = self.act(dictation, op)
                self.assertFalse(response.status_code == 409 and response.json()['details']['refusal'] == 'checking',
                                 response.content[:300])

    def test_the_contract_names_the_refusal(self):
        from tests.test_dictation_sign_path import CONTRACT
        note = next(route for route in CONTRACT['routes'] if route['name'] == 'note')
        self.assertIn("or checking (lane B's B6l", note['refused'])
        from dictation import views_note
        self.assertIn(views_note.TABLE_CHECKING_ACT, note['refused'])  # B6m (R14-VIEW-2): the act's own words


class ReSendCase(RecheckCase):
    def setUp(self):
        super().setUp()
        # a run on a code without the owner's D894 fails here, on an assertion - never on an import or a missing name
        self.assertTrue(hasattr(labels, 'RESEND_KINDS') and hasattr(labels, 'requeue_lost_check'),
                        "lane B's B6l: the owner's D894 - one automatic re-check")


class TheOneReCheckOfTheCheckersReadTests(ReSendCase):
    def test_each_failure_of_a_read_made_is_sent_once_more_and_its_answer_applied(self):
        for name, first, kind in FAILURES:
            with self.subTest(name=name):
                dictation, draft, check = self.written()
                agreeing = said(cs.agreeing_answer(self.as_written(dictation)))
                writer, end = self.checked(dictation, check, [first, agreeing])
                self.assertEqual(end, dm.DictationJob.SUCCEEDED)
                self.assertEqual(len(writer.sends), 2)
                self.assertEqual(writer.sends[0].sha256, writer.sends[1].sha256, 'the same request, once more')
                runs = self.runs(dictation)
                self.assertEqual([run.adapter_version for run in runs], [labels.CHECK_VERSION] * 2)
                [made] = self.records(draft)
                self.assertEqual((made['state'], made['run']), (labels.CHECKED, str(runs[1].pk)))
                self.assertEqual(made['resent'], {labels.TABLE_CHECK: {'kind': kind, 'run': str(runs[0].pk)}})
                self.assertEqual(self.check_items(dictation), [])
                self.assertTrue(AuditEvent.objects.filter(event='dictation.table_check_resent',
                                                          data__dictation=str(dictation.pk), data__kind=kind).exists())
                counting = [row for row in AuditEvent.objects.filter(event='dictation.lines_counting')
                            if row.data.get('dictation') == str(dictation.pk)]
                self.assertEqual(len(counting), 2, "each send's count row first")

    def test_a_second_failure_ends_fail_closed_and_is_never_sent_a_third_time(self):
        for name, first, kind in FAILURES:
            with self.subTest(name=name):
                dictation, draft, check = self.written()
                writer, end = self.checked(dictation, check, [first, FAILED_SEND, said('never asked for')])
                self.assertEqual(end, dm.DictationJob.FAILED)
                self.assertEqual(len(writer.sends), 2, 'never a second re-send')
                [made] = self.records(draft)
                self.assertEqual((made['state'], made['kind']), (labels.NOT_CHECKED, 'failed'))
                self.assertEqual(made['resent'][labels.TABLE_CHECK]['kind'], kind)
                items = self.check_items(dictation)
                self.assertEqual(({item['table_check'] for item in items}, len(items)), ({checks.TABLE_NOT_CHECKED}, 3))

    def test_an_unknown_outcome_is_never_sent_again(self):
        dictation, draft, check = self.written()
        unknown = fable_client.unknown_outcome(RuntimeError('cut'), sent=True)
        writer, end = self.checked(dictation, check, [unknown, said('never asked for')])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.UNKNOWN, 1))
        [made] = self.records(draft)
        self.assertEqual((made['state'], made['kind'], made.get('resent')), (labels.NOT_CHECKED, labels.UNKNOWN, None))

    def test_the_ceiling_refuses_a_re_send_that_would_not_fit(self):
        dictation, draft, check = self.written()
        writer_cost = dm.DictationRun.objects.get(dictation=dictation).cost_units / Decimal(100_000_000)
        checker = pricing.worst_case_usd(5_000, labels.CHECK_MAX_TOKENS, attempts=1)
        failed_cost = pricing.cost_usd({'input_tokens': 5000, 'output_tokens': 3000})
        # the first send fits; with its cost counted, the re-send's worst case does not
        ceiling = writer_cost + failed_cost + checker - Decimal('0.01')
        self.assertGreater(ceiling, writer_cost + checker)
        with override_settings(DICTATION_CEILING_USD=str(ceiling)):
            writer, end = self.checked(dictation, check, [said('the rows are fine'), said('never asked for')])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.FAILED, 1))
        [made] = self.records(draft)
        self.assertEqual((made['state'], made['kind']), (labels.NOT_CHECKED, labels.CEILING))
        # lane B's B6n (R15-IDEN-1, R15-GATE-3): the re-send was refused, never sent - recorded as refused in its own key
        # (B6l recorded it under `resent`, as if it had been sent)
        self.assertEqual((made.get('resent'), made['resend_refused'][labels.TABLE_CHECK]['kind'],
                          made['resend_refused'][labels.TABLE_CHECK]['refused']), (None, labels.UNREADABLE, labels.CEILING))

    def test_a_gate_that_refuses_the_first_send_is_never_tried_again(self):
        """An unknown outcome, the ceiling or a hold refusing the FIRST send is no read made: nothing is sent, nor tried
        again - one count at most, no `resent` (the same gate would meet the same end). The hold last: a hold row is
        never deleted, and it stands for every later note of this test."""
        dictation, draft, check = self.written()
        dm.DictationRun.objects.filter(dictation=dictation).update(state=dm.DictationRun.UNKNOWN)
        writer, end = self.checked(dictation, check, [said('never asked for')])
        self.assertEqual((writer.sends, len(writer.counts)), ([], 0), "the job's own gate: nothing counted")
        [record] = self.records(draft)
        self.assertEqual((record['kind'], record.get('resent')), (labels.UNKNOWN, None))
        dictation, draft, check = self.written()
        spent = dm.DictationRun.objects.get(dictation=dictation).cost_units / Decimal(100_000_000)
        checker = pricing.worst_case_usd(5_000, labels.CHECK_MAX_TOKENS, attempts=1)
        with override_settings(DICTATION_CEILING_USD=str(spent + checker - Decimal('0.01'))):
            writer, end = self.checked(dictation, check, [said('never asked for')])
        self.assertEqual((writer.sends, len(writer.counts)), ([], 1))
        [record] = self.records(draft)
        self.assertEqual((record['kind'], record.get('resent')), (labels.CEILING, None))
        dictation, draft, check = self.written()
        run = dm.DictationRun.objects.filter(dictation=dictation).first()
        dm.DictationHold.objects.create(account=dm.DictationRun.ANTHROPIC, reason='auth', run=run)
        writer, end = self.checked(dictation, check, [said('never asked for')])
        self.assertEqual((writer.sends, len(writer.counts)), ([], 0), "the job's own gate: nothing counted")
        [record] = self.records(draft)
        self.assertEqual((record['kind'], record.get('resent')), (labels.HOLD, None))

    def test_a_hold_placed_after_the_first_send_refuses_the_re_send(self):
        dictation, draft, check = self.written()

        class Holding(FakeWriter):
            def send(self, request):
                outcome = super().send(request)
                run = dm.DictationRun.objects.filter(dictation=dictation).first()
                dm.DictationHold.objects.get_or_create(account=dm.DictationRun.ANTHROPIC, reason='auth', run=run)
                return outcome
        writer = Holding(dictation, [said('the rows are fine'), said('never asked for')])
        end = self.loop(writer, check)
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.FAILED, 1))
        [made] = self.records(draft)
        self.assertEqual((made['state'], made['kind']), (labels.NOT_CHECKED, labels.HOLD))

    def test_sign_and_every_act_wait_throughout_the_re_send(self):
        from dictation import views_note
        dictation, draft, check = self.written()
        test = self
        seen = []

        class Watching(FakeWriter):
            def send(self, request):
                seen.append((compose.load(dictation).evaluation.table_checking,
                             test.act(dictation, {'op': 'field', 'field': 'place_of_service', 'value': 'X Center'})
                             .status_code,
                             test.client.post(f'/api/dictations/{dictation.pk}/sign', json.dumps({'shown_sha256': '0' * 64}),
                                              content_type='application/json').json()['details']['refusal']))
                return super().send(request)
        writer = Watching(dictation, [said('the rows are fine'), said(cs.agreeing_answer(self.as_written(dictation)))])
        self.assertEqual(self.loop(writer, check), dm.DictationJob.SUCCEEDED)
        self.assertEqual(seen, [(True, 409, 'checking')] * 2)
        self.assertEqual(views_note.TABLE_CHECKING.split('.')[0], 'A second reading of your dictation checks the table rows '
                                                                  'before you sign')


class TheOneReCheckOfTheRefereesReadTests(ReSendCase):
    def disputed(self):
        dictation, draft, check = self.written()
        evaluation = self.as_written(dictation)
        heard = cs.agreeing_answer(evaluation, drop={('superficial', 1, 'reflux')})
        found = labels.disputes(evaluation, labels.read_check(heard, evaluation.transcript, self.template))
        self.assertEqual(len(found), 1)
        return dictation, draft, check, said(heard), found

    def test_a_failed_referee_read_is_sent_once_more_and_its_answer_applied(self):
        for name, first, kind in FAILURES:
            with self.subTest(name=name):
                dictation, draft, check, heard, found = self.disputed()
                writer, end = self.checked(dictation, check, [heard, first, said(cs.referee_answer(found, ['A']))])
                self.assertEqual(end, dm.DictationJob.SUCCEEDED)
                self.assertEqual(len(writer.sends), 3)
                self.assertEqual(writer.sends[1].sha256, writer.sends[2].sha256)
                [made] = self.records(draft)
                self.assertEqual(([d['answer'] for d in made['disputes']], made['referee']['state']),
                                 ([labels.WRITER_COPY], labels.CHECKED))
                self.assertEqual(made['resent'][labels.REFEREE_READ]['kind'], kind)
                self.assertEqual(self.check_items(dictation), [])

    def test_a_referee_failing_twice_leaves_its_disputes_for_the_doctor(self):
        dictation, draft, check, heard, found = self.disputed()
        writer, end = self.checked(dictation, check, [heard, said('A'), said('B'), said('never asked for')])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 3))
        [made] = self.records(draft)
        self.assertEqual(([d['answer'] for d in made['disputes']], made['referee']['state'], made['referee']['kind']),
                         ([labels.NO_ANSWER], labels.NOT_CHECKED, labels.UNREADABLE))
        [item] = self.check_items(dictation)
        self.assertEqual(item['table_check'], checks.DISPUTED)


class TheLostCheckIsQueuedOnceMoreTests(ReSendCase):
    def lost(self, state=dm.DictationJob.FAILED, error='This job names no dictation stage.'):
        """A table note whose check job ended with no record - as release 4.3's loop ends one it cannot run."""
        dictation, draft, check = self.written()
        dm.DictationJob.objects.filter(pk=check.pk).update(state=state, error=error, finished_at=NOW)
        self.assertEqual(self.records(draft), [])
        return dictation, draft, check

    def check_jobs(self, dictation):
        return list(dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_TABLE).order_by('id'))

    def test_a_lost_check_is_queued_once_more_by_the_loops_tick_and_runs_as_a_first_check(self):
        dictation, draft, check = self.lost()
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        first, again = self.check_jobs(dictation)
        self.assertEqual((again.state, again.params, again.requested_by_id),
                         (dm.DictationJob.QUEUED, {'draft': draft.pk, labels.AGAIN: check.pk}, self.user.pk))
        self.assertTrue(compose.load(dictation).evaluation.table_checking, 'Sign and his acts wait for it')
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0, 'never twice')
        writer, end = self.checked(dictation, again, [said(cs.agreeing_answer(self.as_written(dictation)))])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 1))
        [made] = self.records(draft)
        self.assertEqual(made['state'], labels.CHECKED)
        self.assertEqual(self.check_items(dictation), [])
        self.assertTrue(AuditEvent.objects.filter(event='dictation.table_check_requeued',
                                                  data__dictation=str(dictation.pk)).exists())

    def loop_beats(self):
        """Lane B's B6m (the lead's D896 Q3, R14-GATE-1): the dictation loop there to run it - its beat fresh; a route's
        read queues a lost check only then (the loop's own tick always)."""
        from django.utils import timezone

        from studio import jobs as house_jobs
        house_jobs.beat(name=worker.LOOP_BEAT, now=timezone.now())

    def test_the_pages_read_queues_it_too_before_he_can_act(self):
        dictation, draft, check = self.lost()
        self.loop_beats()
        self.assertEqual(self.client.get(f'/api/dictations/{dictation.pk}').status_code, 200)
        self.assertEqual(len(self.check_jobs(dictation)), 2)
        response = self.act(dictation, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Vein Center'})
        self.assertEqual((response.status_code, response.json()['details']['refusal']), (409, 'checking'))

    def test_his_act_route_queues_it_before_it_reads_the_note(self):
        dictation, draft, check = self.lost()
        self.loop_beats()
        response = self.act(dictation, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Vein Center'})
        self.assertEqual((response.status_code, response.json()['details']['refusal']), (409, 'checking'))
        self.assertEqual(len(self.check_jobs(dictation)), 2)

    def test_a_second_loss_is_never_queued_again(self):
        dictation, draft, check = self.lost()
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        again = self.check_jobs(dictation)[1]
        dm.DictationJob.objects.filter(pk=again.pk).update(state=dm.DictationJob.FAILED, finished_at=NOW)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)
        self.assertEqual(len(self.check_jobs(dictation)), 2)
        items = self.check_items(dictation)
        self.assertEqual(({item['table_check'] for item in items}, len(items)), ({checks.TABLE_NOT_CHECKED}, 3),
                         'every printed row his to check, as before')

    def test_no_re_queue_once_an_act_of_his_stands_on_the_draft(self):
        dictation2, draft2, check2 = self.lost()
        with mock.patch.object(labels, 'requeue_lost_check', return_value=0):
            self.assertEqual(self.act(dictation2, {'op': 'field', 'field': 'place_of_service',
                                                   'value': 'Synthetic Vein Center'}).status_code, 200)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)
        self.assertEqual(len(self.check_jobs(dictation2)), 1)

    def test_no_re_queue_over_an_unknown_outcome_until_it_is_settled(self):
        dictation, draft, check = self.lost(state=dm.DictationJob.UNKNOWN, error='The worker stopped while this stage was sending.')
        # lane B's B6m (R14-GATE-2): an unknown send counts at the reserve it was sent at - a run with none counts as the
        # whole ceiling (dictation.jobs.held_units), which the re-queue's ceiling gate now reads as a re-check it cannot send
        run = dm.DictationRun.objects.create(dictation=dictation, job=check, purpose=dm.DictationRun.CHECK_TABLE,
                                             account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.UNKNOWN, sent=True,
                                             request_sha256='0' * 64, worst_case_units=pricing_units('0.70'))
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)
        dm.DictationRun.objects.filter(pk=run.pk).update(reconciled_at=NOW)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)

    def test_a_check_that_recorded_its_end_is_not_lost(self):
        dictation, draft, check = self.written()
        writer, end = self.checked(dictation, check, [FAILED_SEND, FAILED_SEND])
        self.assertEqual(end, dm.DictationJob.FAILED)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)
        self.assertEqual(len(self.check_jobs(dictation)), 1)

    def test_the_loops_tick_runs_the_step(self):
        dictation, draft, check = self.lost()
        with mock.patch.object(labels, 'requeue_lost_checks', wraps=labels.requeue_lost_checks) as step:
            worker.tick(NOW, claims=False)
        step.assert_called_once()
        self.assertEqual(len(self.check_jobs(dictation)), 2)
