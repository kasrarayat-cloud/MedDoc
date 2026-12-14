"""THE TABLE CHECKER'S JOB, ITS GATES AND ITS ROUTES (lane B's B6k: the owner's D889, by his standing D568).

- A table note's draft is stored with ONE check_table job queued in the same transaction (lane T's write_note), and its
  writer's send reserves the checker's worst case WITH its own - both counted (each audit row first) and both inside
  DICTATION_CEILING_USD; a note without a table queues none and counts its own request alone, as before.
- The job (dictation.note.labels.check_table): every gate a note send passes, the checker's read sent once (a valid read of
  the same request reused by a Write it again), the comparison, the referee's read sent once only for disputed cells, the
  record appended once; a read not made or not read is never a silent pass.
- While it is out Sign waits (its own sentence), Write it again and Discard say so; a check no thread took up ends by the
  line check's bound; a reload sends nothing.
The writer is tests.test_dictation_stage's FakeWriter (live mode, an in-process fake: nothing leaves the process); the
answers are fixtures (tests/dictation_table_checker_support.py). Made-up words only."""
from __future__ import annotations

import json
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import override_settings

from dictation import models as dm
from dictation import worker
from dictation.note import checks, compose, labels, stage
from dictation.note import request as note_request
from studio.fable import client as fable_client
from studio.fable import pricing
from studio.models import AuditEvent
from tests import dictation_table_checker_support as cs
from tests import dictation_table_support as tables
from tests.test_dictation_empty_retry import TableAnswerCase, written
from tests.test_dictation_stage import NOW, FakeWriter, StageCase, answered, message

ANSWER = tables.tag(tables.table_answer())  # the made-up table note, labelled as a labelled writer gives it


def said(text, **kwargs):
    return fable_client.message_outcome(message(text, **kwargs), sent=True)


class CheckerCase(TableAnswerCase):
    def setUp(self):
        super().setUp()
        # lane B's B6k: the check's job, its run purpose and its record exist - a run on a code without them fails here,
        # on an assertion, never on an import or a missing name
        self.assertTrue(hasattr(dm.DictationJob, 'CHECK_TABLE') and hasattr(labels, 'check_table'),
                        "lane B's B6k: the table check's job")

    def written(self, answer=ANSWER):
        """A table dictation of this doctor whose note the loop wrote: (dictation, draft, its queued check job)."""
        dictation, _transcript, job = self.table_dictation()
        writer = FakeWriter(dictation, [written(answer)])
        self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
        [draft] = self.drafts(dictation)
        [check] = dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_TABLE)
        return dictation, draft, check

    def as_written(self, dictation):
        return compose.load(dictation).evaluation

    def checked(self, dictation, check, outcomes, counted=5_000):
        """``check`` run by lane W's loop with a FakeWriter answering ``outcomes`` in turn: (writer, the job's end)."""
        writer = FakeWriter(dictation, outcomes, counted=counted)
        return writer, self.loop(writer, check)

    def records(self, draft):
        return [op for op in dm.NoteEdit.objects.filter(draft=draft).order_by('id').values_list('op', flat=True)
                if op.get('op') == labels.TABLE_CHECK]

    def check_items(self, dictation):
        return [item for item in compose.load(dictation).evaluation.open
                if item.get('table_check') or item['kind'] == checks.TABLE_CHECKING]

    def runs(self, dictation, purpose='check_table'):  # dm.DictationRun.CHECK_TABLE
        return list(dm.DictationRun.objects.filter(dictation=dictation, purpose=purpose).order_by('created_at'))


class TheWriterQueuesTheCheckTests(CheckerCase):
    def test_a_table_note_is_stored_with_one_check_job_queued_with_it(self):
        dictation, draft, check = self.written()
        self.assertEqual((check.state, check.params, check.requested_by_id),
                         (dm.DictationJob.QUEUED, {'draft': draft.pk, labels.CHECKER_WORST: str(  # lane B's B6n (R15-GATE-5)
                             pricing.worst_case_usd(5_000, labels.CHECK_MAX_TOKENS, attempts=1))}, self.user.pk))
        self.assertEqual(self.state(dictation), (dm.Dictation.REVIEW, ''))
        self.assertEqual(self.check_items(dictation)[0]['kind'], checks.TABLE_CHECKING, 'Sign waits for it')

    def test_the_writers_send_reserves_the_checkers_worst_case_with_its_own_each_counted_first(self):
        dictation, _transcript, job = self.table_dictation()
        writer = FakeWriter(dictation, [written(ANSWER)])
        self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
        checker = labels.build_check(self.template, [row['text'] for row in _transcript.segments])
        self.assertEqual(len(writer.counts), 2)
        self.assertEqual(writer.counts[1], checker.sha256, "the checker's request, counted")
        rows = [row.data for row in AuditEvent.objects.filter(event='dictation.note_counting')
                if row.data.get('dictation') == str(dictation.pk)]
        self.assertEqual(sorted((row['request_sha256'], row.get('read') or '') for row in rows),
                         sorted([(writer.counts[0], ''), (checker.sha256, labels.TABLE_CHECK)]))
        for at, sha in enumerate(writer.counts):  # each count's audit row written BEFORE it was asked
            self.assertIn(sha, [row['request_sha256'] for row in writer.at_count[at][0]])
        [run] = self.note_runs(dictation)
        self.assertEqual(run.worst_case_units, note_request.usd_units(note_request.worst_case_usd(5_000)),
                         'the writer run reserved at its own worst case')

    def test_a_ceiling_that_fits_the_writer_alone_sends_nothing(self):
        writer_worst = note_request.worst_case_usd(5_000)
        checker_worst = pricing.worst_case_usd(5_000, labels.CHECK_MAX_TOKENS, attempts=1)
        ceiling = writer_worst + checker_worst / 2
        with override_settings(DICTATION_CEILING_USD=str(ceiling)):
            dictation, _transcript, job = self.table_dictation()
            writer = FakeWriter(dictation, [written(ANSWER)])
            self.assertEqual(self.loop(writer, job), dm.DictationJob.FAILED)
        self.assertEqual(self.state(dictation), (dm.Dictation.FAILED, stage.CEILING))
        self.assertEqual((writer.sends, self.note_runs(dictation)), ([], []))
        self.assertFalse(dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_TABLE).exists())

    def test_no_count_of_the_checkers_request_sends_nothing(self):
        dictation, transcript, job = self.table_dictation()
        checker = labels.build_check(self.template, [row['text'] for row in transcript.segments])

        class Uncounted(FakeWriter):
            def count_input_tokens(self, request):
                return None if request.sha256 == checker.sha256 else super().count_input_tokens(request)
        writer = Uncounted(dictation, [written(ANSWER)])
        self.assertEqual(self.loop(writer, job), dm.DictationJob.FAILED)
        self.assertEqual((self.state(dictation), writer.sends), ((dm.Dictation.FAILED, stage.BUSY), []))
        self.assertTrue(AuditEvent.objects.filter(event='dictation.note_count_failed',
                                                  data__read=labels.TABLE_CHECK).exists())


class ANoteWithoutATableIsAsItWasTests(StageCase):
    """A note without a table (the colonoscopy fixture): its one count, its one send, no table check queued or read."""

    def test_its_write_counts_and_sends_its_own_request_alone_and_queues_no_check(self):
        self.assertTrue(hasattr(dm.DictationJob, 'CHECK_TABLE'), "lane B's B6k: the table check's job")
        writer = FakeWriter(self.dictation, [answered()])
        outcome = self.run_stage(writer)
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED)
        self.assertEqual((len(writer.counts), len(writer.sends)), (1, 1))
        self.assertEqual(writer.counts[0], writer.sends[0].sha256)
        self.assertFalse(dm.DictationJob.objects.filter(kind=dm.DictationJob.CHECK_TABLE).exists())
        self.assertFalse(AuditEvent.objects.filter(event='dictation.note_counting', data__read=labels.TABLE_CHECK).exists())
        evaluation = compose.load(self.dictation).evaluation
        self.assertFalse(evaluation.table_checking)
        self.assertEqual([item for item in evaluation.open if item.get('table_check')], [])


class TheJobTests(CheckerCase):
    def test_a_check_that_agrees_sends_once_records_checked_and_opens_nothing(self):
        dictation, draft, check = self.written()
        evaluation = self.as_written(dictation)
        writer, end = self.checked(dictation, check, [said(cs.agreeing_answer(evaluation))])
        self.assertEqual(end, dm.DictationJob.SUCCEEDED)
        [request] = writer.sends
        self.assertEqual(request.sha256, labels.build_check(self.template, list(tables.TABLE_SEGMENTS)).sha256)
        [run] = self.runs(dictation)
        self.assertEqual((run.adapter_version, run.state, run.account, run.job_id),
                         (labels.CHECK_VERSION, dm.DictationRun.SUCCEEDED, dm.DictationRun.ANTHROPIC, check.pk))
        self.assertEqual(run.worst_case_units, note_request.usd_units(
            pricing.worst_case_usd(5_000, labels.CHECK_MAX_TOKENS, attempts=1)))
        [made] = self.records(draft)
        self.assertEqual((made['state'], made['disputes'], made['run'], made['request']),
                         (labels.CHECKED, [], str(run.pk), request.sha256))
        self.assertEqual(self.check_items(dictation), [])
        self.assertTrue(AuditEvent.objects.filter(event='dictation.lines_counting', data__read=labels.TABLE_CHECK)
                        .exists())
        self.assertTrue(AuditEvent.objects.filter(event='dictation.table_checked', data__state=labels.CHECKED)
                        .exists())
        self.assertEqual(compose.load(dictation).revision, 0, 'a record that changes nothing leaves the revision')

    def test_a_dispute_sends_the_referee_once_and_its_answer_is_applied(self):
        dictation, draft, check = self.written()
        evaluation = self.as_written(dictation)
        cell = ('superficial', 1, 'reflux')
        heard = cs.agreeing_answer(evaluation, drop={cell})
        found = labels.disputes(evaluation, labels.read_check(heard, evaluation.transcript, self.template))
        self.assertEqual(len(found), 1)
        referee = cs.referee_answer(found, ['unsure'])
        writer, end = self.checked(dictation, check, [said(heard), said(referee)])
        self.assertEqual(end, dm.DictationJob.SUCCEEDED)
        self.assertEqual(len(writer.sends), 2)
        self.assertEqual(writer.sends[1].sha256, labels.build_referee(self.template, list(tables.TABLE_SEGMENTS),
                                                                      evaluation, found).sha256)
        self.assertEqual([run.adapter_version for run in self.runs(dictation)],
                         [labels.CHECK_VERSION, labels.REFEREE_VERSION])
        [made] = self.records(draft)
        self.assertEqual([dispute['answer'] for dispute in made['disputes']], [labels.UNSURE_COPY])
        self.assertEqual(made['referee']['state'], labels.CHECKED)
        [item] = self.check_items(dictation)
        self.assertEqual((item['kind'], item['table_check']), ('row', checks.DISPUTED))
        self.assertEqual(compose.load(dictation).revision, 1)

    def test_a_checker_answer_not_read_or_not_made_leaves_every_row_to_check(self):
        """Lane B's B6l (the owner's D894): a read that was made and failed is sent ONCE more - here it fails again, so
        every row is the doctor's to check (B6k: sent once, never again)."""
        for name, outcome, kind in (('unreadable', said('the rows are fine'), labels.UNREADABLE),
                                    ('declined', said('{}', stop='refusal'), 'declined'),
                                    ('cut', said('{"tables":', stop='max_tokens'), 'too_long')):
            with self.subTest(name=name):
                dictation, draft, check = self.written()
                writer, end = self.checked(dictation, check, [outcome, outcome])
                self.assertEqual(end, dm.DictationJob.FAILED)
                self.assertEqual(len(writer.sends), 2, 'sent once more, never a third time')
                [made] = self.records(draft)
                self.assertEqual((made['state'], made['kind']), (labels.NOT_CHECKED, kind))
                self.assertEqual(made['resent'][labels.TABLE_CHECK]['kind'], kind)
                items = self.check_items(dictation)
                self.assertEqual({item['table_check'] for item in items}, {checks.TABLE_NOT_CHECKED})
                self.assertEqual(len(items), 3, 'every row of the writer: two superficial, one perforator')

    def test_a_referee_not_read_leaves_its_disputes_for_the_doctor(self):
        dictation, draft, check = self.written()
        evaluation = self.as_written(dictation)
        heard = cs.agreeing_answer(evaluation, drop={('superficial', 0, 'diameter')})
        writer, end = self.checked(dictation, check, [said(heard), said('A'), said('A')])  # B6l (D894): once more
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 3))
        [made] = self.records(draft)
        self.assertEqual(([dispute['answer'] for dispute in made['disputes']], made['referee']['state'],
                          made['referee']['kind']), ([labels.NO_ANSWER], labels.NOT_CHECKED, labels.UNREADABLE))
        [item] = self.check_items(dictation)
        self.assertEqual(item['table_check'], checks.DISPUTED)

    def assert_not_sent(self, dictation, draft, check, kind):
        writer, end = self.checked(dictation, check, [])
        self.assertEqual(writer.sends, [])
        [made] = self.records(draft)
        self.assertEqual((made['state'], made['kind']), (labels.NOT_CHECKED, kind))
        self.assertEqual({item['table_check'] for item in self.check_items(dictation)}, {checks.TABLE_NOT_CHECKED})

    def test_a_hold_sends_nothing_and_leaves_every_row_to_check(self):
        dictation, draft, check = self.written()
        run = dm.DictationRun.objects.filter(dictation=dictation).first()
        dm.DictationHold.objects.create(account=dm.DictationRun.ANTHROPIC, reason='auth', run=run)
        self.assert_not_sent(dictation, draft, check, labels.HOLD)

    def test_an_unknown_run_sends_nothing_and_leaves_every_row_to_check(self):
        dictation, draft, check = self.written()
        dm.DictationRun.objects.filter(dictation=dictation).update(state=dm.DictationRun.UNKNOWN)
        self.assert_not_sent(dictation, draft, check, labels.UNKNOWN)

    def test_the_ceiling_sends_nothing_and_leaves_every_row_to_check(self):
        dictation, draft, check = self.written()
        spent = dm.DictationRun.objects.get(dictation=dictation).cost_units / Decimal(100_000_000)
        checker = pricing.worst_case_usd(5_000, labels.CHECK_MAX_TOKENS, attempts=1)
        with override_settings(DICTATION_CEILING_USD=str(spent + checker - Decimal('0.01'))):
            writer, end = self.checked(dictation, check, [])
        self.assertEqual(writer.sends, [])
        self.assertEqual(self.records(draft)[0]['kind'], labels.CEILING)

    def test_write_it_again_in_the_same_type_reuses_the_checkers_read_sending_nothing(self):
        dictation, draft, check = self.written()
        writer, _end = self.checked(dictation, check, [said(cs.agreeing_answer(self.as_written(dictation)))])
        self.assertEqual(self.write_again(self.template.id, dictation).status_code, 200)
        [job] = self.queued(dictation)
        writer = FakeWriter(dictation, [written(ANSWER)])
        self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
        draft2 = compose.live_draft(dictation)
        [check2] = dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_TABLE,
                                                  state=dm.DictationJob.QUEUED)
        writer, end = self.checked(dictation, check2, [])
        self.assertEqual((end, writer.sends), (dm.DictationJob.SUCCEEDED, []))
        self.assertEqual(len(self.runs(dictation)), 1, 'no second checker run')
        [made] = self.records(draft2)
        self.assertTrue(made.get('reused'))

    def test_a_hold_ends_the_check_before_a_stored_read_of_the_same_request_is_reused(self):
        dictation, draft, check = self.written()
        writer, _end = self.checked(dictation, check, [said(cs.agreeing_answer(self.as_written(dictation)))])
        self.assertEqual(self.write_again(self.template.id, dictation).status_code, 200)
        [job] = self.queued(dictation)
        self.assertEqual(self.loop(FakeWriter(dictation, [written(ANSWER)]), job), dm.DictationJob.SUCCEEDED)
        draft2 = compose.live_draft(dictation)
        [check2] = dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_TABLE,
                                                  state=dm.DictationJob.QUEUED)
        run = dm.DictationRun.objects.filter(dictation=dictation).first()
        dm.DictationHold.objects.create(account=dm.DictationRun.ANTHROPIC, reason='auth', run=run)
        writer, _end = self.checked(dictation, check2, [])
        self.assertEqual(writer.sends, [])
        [made] = self.records(draft2)
        self.assertEqual((made['state'], made['kind'], bool(made.get('reused'))), (labels.NOT_CHECKED, labels.HOLD, False))
        self.assertEqual(len(self.runs(dictation)), 1, 'the stored read was not read again')

    def test_a_job_that_already_sent_is_never_sent_again(self):
        dictation, draft, check = self.written()
        dm.DictationRun.objects.create(dictation=dictation, job=check, purpose=dm.DictationRun.CHECK_TABLE,
                                       account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.FAILED, sent=True,
                                       request_sha256='0' * 64)
        writer, end = self.checked(dictation, check, [])
        self.assertEqual((end, writer.sends), (dm.DictationJob.FAILED, []))
        self.assertEqual(self.records(draft)[0]['state'], labels.NOT_CHECKED)

    def test_a_reload_never_sends(self):
        dictation, draft, check = self.written()
        before = dm.DictationRun.objects.filter(dictation=dictation).count()
        for _ in range(3):
            compose.review_payload(dictation)
            self.client.get(f'/api/dictations/{dictation.pk}')
        self.assertEqual(dm.DictationRun.objects.filter(dictation=dictation).count(), before)
        self.assertEqual(dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_TABLE).count(), 1)


class TheRoutesTests(CheckerCase):
    def test_sign_waits_while_the_check_is_out_and_says_so(self):
        from dictation import views_note
        dictation, draft, check = self.written()
        response = self.client.post(f'/api/dictations/{dictation.pk}/sign',
                                    json.dumps({'shown_sha256': '0' * 64}), content_type='application/json')
        self.assertEqual(response.status_code, 409)
        self.assertEqual((response.json()['details']['refusal'], response.json()['error']),
                         ('checking', views_note.TABLE_CHECKING))
        items = compose.review_payload(dictation)['items']
        self.assertEqual([item['label'] for item in items if item['kind'] == checks.TABLE_CHECKING],
                         [checks.OTHER_MARKS[checks.TABLE_CHECKING]])

    def test_write_it_again_while_the_check_is_out_says_so(self):
        from dictation import views_note
        dictation, draft, check = self.written()
        response = self.write_again(self.template.id, dictation)
        self.assertEqual(response.status_code, 409)
        self.assertEqual((response.json()['details']['refusal'], response.json()['error']),
                         ('checking', views_note.TABLE_CHECKING_AGAIN))

    def test_discard_while_its_send_is_in_flight_says_so(self):
        from dictation import views
        dictation, draft, check = self.written()
        dm.DictationRun.objects.create(dictation=dictation, job=check, purpose=dm.DictationRun.CHECK_TABLE,
                                       account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.SENDING, sent=True,
                                       request_sha256='0' * 64)
        response = self.discard(dictation)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()['error'], views.SENTENCES['discard_while_table_checks'])
        self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())

    def test_a_check_no_thread_took_up_ends_by_the_line_checks_bound_and_every_row_is_his_to_check(self):
        from dictation.note import linecheck
        dictation, draft, check = self.written()
        later = check.created_at + timedelta(seconds=linecheck.CHECK_WAIT_SECONDS + 1)
        with mock.patch('studio.jobs.worker_responding', return_value=True):
            self.assertEqual(labels.end_unclaimed_checks(dictation, now=later), 1)
        check.refresh_from_db()
        self.assertEqual((check.state, check.error), (dm.DictationJob.FAILED, labels.WAITED))
        [made] = self.records(draft)
        self.assertEqual((made['state'], made['kind']), (labels.NOT_CHECKED, labels.WAITED_KIND))
        self.assertEqual({item['table_check'] for item in self.check_items(dictation)}, {checks.TABLE_NOT_CHECKED})
        self.assertFalse(compose.load(dictation).evaluation.table_checking)

    def test_a_late_answer_after_the_bound_is_not_recorded(self):
        dictation, draft, check = self.written()
        evaluation = self.as_written(dictation)

        class Late(FakeWriter):
            def send(self, request):
                dm.DictationJob.objects.filter(pk=check.pk).update(state=dm.DictationJob.FAILED)
                return super().send(request)
        writer = Late(dictation, [said(cs.agreeing_answer(evaluation))])
        with mock.patch.object(note_request, 'writer', return_value=writer):
            claimed = worker.claim_next(NOW)
            self.assertEqual(claimed.pk, check.pk)
            outcome = labels.check_table(claimed, now=NOW)
        self.assertEqual(outcome.state, dm.DictationJob.CANCELLED)
        self.assertEqual(self.records(draft), [])

    def test_the_loop_claims_the_check_with_the_line_check_ahead_of_older_work(self):
        dictation, draft, check = self.written()
        other, _transcript, job = self.table_dictation()
        dm.DictationJob.objects.filter(pk=job.pk).update(state=dm.DictationJob.QUEUED,
                                                         created_at=check.created_at - timedelta(minutes=5))
        claimed = worker.claim_next(NOW)
        self.assertEqual(claimed.pk, check.pk)
