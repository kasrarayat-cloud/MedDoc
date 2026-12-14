"""ROUND 14'S LOWS (lane B's B6m: the lead's D896 Q3, refute-r14/ROUND14-RESULT.json). Made-up words only; nothing is sent
anywhere - the writer is tests.test_dictation_stage's FakeWriter (in process) or replay, every answer a fixture.

- R14-WORDS-2: a source whose tags are NOT valid never falls back to a pin on another row's copy - when its quoted words'
  only copy holds a word another row's cell cites, it is NOT PINNED (asked, in true words), never pinned by surface there;
  the refuter's grouped '.5'/'5' input both ways, pure and signed end to end through the page's clicks. MOVED BY LANE B'S
  B6o (the lead's D906 (1), (2)): every source of a labelled answer whose tags fail is NOT PINNED - another row's copy or
  not - and its card names both readings (SENTENCE_MARKS['labels']); the other-row words and Evaluation.crossed are
  deleted."""
from __future__ import annotations

from django.test import SimpleTestCase

from dictation import models as dm
from dictation.note import checks, labels
from tests import dictation_answer_walk as aw
from tests import dictation_table_support as tables
from tests import test_dictation_sign_path as sign_path
from tests.test_dictation_table_check_exact import (at, case_of, cell, cell_texts, checker_text, grouped, raw_of, record,
                                                     source)
from tests.test_dictation_table_check_signed import SEGMENTS, SignedCase, grouped_answer

# lane B's B6o (D906 (2)): the card's words, this module's own reading of them
NOTHING = 'Nothing prints here until you answer.'


def labels_card(place, pointed, quoted):
    return f"{place}: the writer's labels point at '{pointed}' in your dictation, but its words say '{quoted}'. {NOTHING}"


def slipped(junction_quote=None, proximal_quote=None):
    """The grouped dictation (R7-WORDS-1, '.5' and '5'): each row's reflux cell labelled on its OWN copy, quoting
    ``junction_quote`` / ``proximal_quote`` instead of its own words when given (the slip of a leading mark)."""
    texts = grouped('.5', '5')
    one, two = source(texts, 'S4', '.5 seconds,'), source(texts, 'S4', '5 seconds.')
    if junction_quote is not None:
        one = dict(one, words=junction_quote)
    if proximal_quote is not None:
        two = dict(two, words=proximal_quote)
    rows = [[cell('vein', source(texts, 'S3', 'great saphenous vein at the junction')),
             cell('diameter', source(texts, 'S3', '6 millimeters,')), cell('reflux', one)],
            [cell('vein', source(texts, 'S3', 'proximal thigh')), cell('diameter', source(texts, 'S3', '5 millimeters.')),
             cell('reflux', two)]]
    draft = aw.Draft(case_of('B6m-R14-WORDS-2', texts), raw=raw_of(texts, rows))
    return texts, draft


def n2(evaluation):
    """{the cell's text as its N2 item names it: (its label, its marks)} of every not-found item."""
    review = evaluation.review()
    return {item['label']: item for item in review['items'] if item['kind'] == 'not_found'}


class AnInvalidTagNeverPinsAnotherRowsCopyTests(SimpleTestCase):
    def test_r14_words_2_a_one_slip_prints_nothing_and_is_asked_never_the_other_rows_value(self):
        """(a) the junction's labels right, its quote '5 seconds' (the leading mark dropped): its only copy is the
        proximal thigh's, which that row cites - NOT PINNED, asked by its own N2 item in true words; the proximal thigh
        prints its own copy; nothing is used twice (B6l printed the proximal thigh's value in both rows)."""
        texts, draft = slipped(junction_quote='5 seconds')
        written = draft.evaluate()
        self.assertEqual(cell_texts(written, 'reflux'), ['', '5 seconds.'])
        items = n2(written)
        self.assertEqual(list(items), [labels_card('Superficial veins, row 1, Reflux', '.5 seconds,', '5 seconds')])
        self.assertFalse([item for item in written.open if item['kind'] == 'used_twice'])
        # the table check then finds nothing to dispute (a cell that prints nothing is no dispute), whatever the referee
        heard = labels.read_check(checker_text(written, [
            (0, 'vein', at(texts, 'S3', 'great saphenous vein at the junction')), (0, 'diameter', at(texts, 'S3', '6 millimeters,')),
            (0, 'reflux', at(texts, 'S4', '.5 seconds,')), (1, 'vein', at(texts, 'S3', 'proximal thigh')),
            (1, 'diameter', at(texts, 'S3', '5 millimeters.')), (1, 'reflux', at(texts, 'S4', '5 seconds.'))]),
            written.transcript, draft.template)
        self.assertEqual(labels.disputes(written, heard), [])
        after = draft.evaluate([['edit', 1, record([])]])
        self.assertEqual(cell_texts(after, 'reflux'), ['', '5 seconds.'])
        self.assertIn(labels_card('Superficial veins, row 1, Reflux', '.5 seconds,', '5 seconds'), n2(after))

    def test_r14_words_2_b_quotes_exchanged_both_cells_print_nothing_and_both_are_asked(self):
        """(b) each cell's labels right, its quote the other row's words: both NOT PINNED, both asked - never each row
        printing the other's reflux time (B6l: a tenfold exchange asked only by the table check)."""
        _, draft = slipped(junction_quote='5 seconds', proximal_quote='.5 seconds')
        written = draft.evaluate()
        self.assertEqual(cell_texts(written, 'reflux'), ['', ''])
        self.assertEqual(sorted(n2(written)), [labels_card('Superficial veins, row 1, Reflux', '.5 seconds,', '5 seconds'),
                                               labels_card('Superficial veins, row 2, Reflux', '5 seconds.', '.5 seconds')])

    def test_controls_a_slip_said_nowhere_and_an_invalid_tag_whose_only_copy_no_other_row_cites(self):
        """MOVED BY LANE B'S B6o (the lead's D906 (1), (2); the brief's round14:92): a quote said nowhere prints nothing and
        its card names both readings (B6m: 'Not found in your dictation'); labels wrong but the quote said once where no
        other row cites now prints NOTHING too and is asked (B6m printed that copy by the said-once rule: the code cannot
        tell this right quote on wrong labels from right labels on a slipped quote - R15-WORDS-1)."""
        _, nowhere = slipped(junction_quote='7 seconds')
        written = nowhere.evaluate()
        self.assertEqual(cell_texts(written, 'reflux'), ['', '5 seconds.'])
        self.assertEqual([item['label'] for item in n2(written).values()],
                         [labels_card('Superficial veins, row 1, Reflux', '.5 seconds,', '7 seconds')])
        texts = grouped('.5', '5')
        own = dict(source(texts, 'S4', '.5 seconds,'), tags=[tables.label(p) for p in at(texts, 'S3', 'Diameters,')]
                   + [tables.label(at(texts, 'S3', 'Diameters,')[0] + 1)])
        rows = [[cell('vein', source(texts, 'S3', 'great saphenous vein at the junction')),
                 cell('diameter', source(texts, 'S3', '6 millimeters,')), cell('reflux', own)],
                [cell('vein', source(texts, 'S3', 'proximal thigh')), cell('diameter', source(texts, 'S3', '5 millimeters.')),
                 cell('reflux', source(texts, 'S4', '5 seconds.'))]]
        draft = aw.Draft(case_of('B6m-R14-WORDS-2-own', texts), raw=raw_of(texts, rows))
        self.assertEqual(cell_texts(draft.evaluate(), 'reflux'), ['', '5 seconds.'], 'nothing guessed: asked')
        self.assertEqual([item['label'] for item in n2(draft.evaluate()).values()],
                         [labels_card('Superficial veins, row 1, Reflux', 'Diameters, great', '.5 seconds,')])

    def test_control_an_invalid_tag_whose_only_copy_its_own_row_cites_is_no_other_rows_value(self):
        """The junction's reflux cell quoting its OWN row's diameter words ('6 millimeters,', said once) on labels that
        are not valid. MOVED BY LANE B'S B6o (the lead's D906 (1), (2); the brief's round14:106-109): B6m pinned it by
        surface (the row's own diameter printed in its Reflux column, asked only as 'used twice'); now nothing prints there
        and its card names both readings - the dictated '.5 seconds,' its labels point at, and its words."""
        texts = grouped('.5', '5')
        own_row = dict(source(texts, 'S3', '6 millimeters,'),
                       tags=[tables.label(p) for p in at(texts, 'S4', '.5 seconds,')])
        rows = [[cell('vein', source(texts, 'S3', 'great saphenous vein at the junction')),
                 cell('diameter', source(texts, 'S3', '6 millimeters,')), cell('reflux', own_row)],
                [cell('vein', source(texts, 'S3', 'proximal thigh')), cell('diameter', source(texts, 'S3', '5 millimeters.')),
                 cell('reflux', source(texts, 'S4', '5 seconds.'))]]
        written = aw.Draft(case_of('B6m-R14-WORDS-2-own-row', texts), raw=raw_of(texts, rows)).evaluate()
        self.assertEqual(cell_texts(written, 'reflux'), ['', '5 seconds.'])
        self.assertEqual(list(n2(written)), [labels_card('Superficial veins, row 1, Reflux', '.5 seconds,', '6 millimeters,')])
        self.assertFalse([item for item in written.open if item['kind'] == 'used_twice'], 'one cell prints its words')

    def test_the_n2_items_words_are_true_of_every_input_that_makes_them(self):
        """Every cell the claim leaves NOT PINNED for this reason has an only copy holding a word another row's cell
        cites, and its labels are not valid - over the punctuation set both ways."""
        from tests.test_dictation_table_check_exact import APART
        for one, two in APART:
            for quote in ('junction', 'both'):
                with self.subTest(pair=(one, two), quote=quote):
                    texts = grouped(one, two)
                    first, second = source(texts, 'S4', f'{one} seconds,'), source(texts, 'S4', f'{two} seconds.')
                    first = dict(first, words=f'{two} seconds')
                    if quote == 'both':
                        second = dict(second, words=f'{one} seconds')
                    rows = [[cell('vein', source(texts, 'S3', 'great saphenous vein at the junction')),
                             cell('diameter', source(texts, 'S3', '6 millimeters,')), cell('reflux', first)],
                            [cell('vein', source(texts, 'S3', 'proximal thigh')),
                             cell('diameter', source(texts, 'S3', '5 millimeters.')), cell('reflux', second)]]
                    written = aw.Draft(case_of('B6m-apart', texts), raw=raw_of(texts, rows)).evaluate()
                    printed = cell_texts(written, 'reflux')
                    self.assertEqual(printed[0], '', 'never the other row\'s value')
                    self.assertNotEqual(printed[1], f'{one} seconds,')
                    # lane B's B6o: each source that prints nothing is named by its own two readings, and only those
                    for item in written.review()['items']:
                        if item['kind'] == 'not_found':
                            sentence = written.find_sentence(item['sentence'])[2]
                            for raw, run in zip(sentence.raw_sources, sentence.sources):
                                self.assertIsNone(run)
                                self.assertIn(f"its words say '{raw['words']}'", item['label'])


class R14Words2SignedOneSlipTests(SignedCase):
    """R14-WORDS-2 (a) signed end to end: the junction's reflux cell prints nothing and its N2 item asks; the doctor types
    the value he dictated (the item's own 'Type it as it should read'); it is signed exactly - never the proximal thigh's
    value in the junction's row."""
    BOTH = False

    def writer_answer(self):
        raw = grouped_answer()
        rows = raw['tables']['superficial']['rows']
        rows[0]['cells'][2]['sources'][0]['words'] = '5 seconds'  # the leading mark dropped; its labels right
        if self.BOTH:
            rows[1]['cells'][2]['sources'][0]['words'] = '.5 seconds'
        return raw

    def checker_cells(self, evaluation):
        return [(0, 'vein', at(SEGMENTS, 'S3', 'great saphenous vein at the junction')),
                (0, 'diameter', at(SEGMENTS, 'S3', '6 millimeters,')), (0, 'reflux', at(SEGMENTS, 'S4', '.5 seconds,')),
                (1, 'vein', at(SEGMENTS, 'S3', 'proximal thigh')), (1, 'diameter', at(SEGMENTS, 'S3', '5 millimeters.')),
                (1, 'reflux', at(SEGMENTS, 'S4', '5 seconds.'))]

    TYPED = {'Superficial veins, row 1, Reflux': '.5 seconds', 'Superficial veins, row 2, Reflux': '5 seconds'}

    def next_click(self, review, buttons, chosen):
        answer = [button['dataset'] for button in buttons if button['dataset'].get('action') == 'answer']
        for item in review['items']:
            if item['kind'] == 'not_found' and item['label'].endswith(NOTHING):
                self.asked.append(item['label'])
                place = item['label'].split(':')[0]
                return next(d for d in answer if d.get('item') == item['id'] and d.get('choice') == 'edit'), self.TYPED[place]
        return sign_path.SignPathTests.next_click(self, review, buttons, chosen)

    def test_the_cell_is_asked_and_signs_exactly_what_he_typed(self):
        self.asked = []
        dictation = self.walked()
        self.assertEqual(self.printed_before[0][2], '')
        expected = [labels_card('Superficial veins, row 1, Reflux', '.5 seconds,', '5 seconds')]
        if self.BOTH:
            expected.append(labels_card('Superficial veins, row 2, Reflux', '5 seconds.', '.5 seconds'))
        self.assertEqual(sorted(self.asked), sorted(expected))
        rows = self.signed_rows(dictation)
        self.assertIn('great saphenous vein at the junction; Diameter: 6 millimeters,; Reflux: .5 seconds', '\n'.join(rows))
        self.assertIn('Vein and segment: proximal thigh; Diameter: 5 millimeters.; Reflux: 5 seconds', '\n'.join(rows))
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.SIGNED)


class R14Words2SignedQuotesExchangedTests(R14Words2SignedOneSlipTests):
    """R14-WORDS-2 (b) signed end to end: both cells print nothing, both are asked, each signs what he typed."""
    BOTH = True


# --- R14-GATE-1..5: the one re-check through every gate (lane B's B6m: the lead's D896 Q3; the owner's D894) ------------
import datetime  # noqa: E402

from django.test import override_settings  # noqa: E402
from django.utils import timezone  # noqa: E402

from dictation import jobs as dictation_jobs  # noqa: E402
from dictation import worker  # noqa: E402
from dictation.note import compose  # noqa: E402
from studio import jobs as house_jobs  # noqa: E402
from studio.models import AuditEvent  # noqa: E402
from tests import dictation_table_checker_support as cs  # noqa: E402
from tests.test_dictation_stage import NOW, FakeWriter  # noqa: E402
from tests.test_dictation_table_checker_stage import said  # noqa: E402
from tests.test_dictation_table_recheck import RecheckCase  # noqa: E402

DECLINED = said('{}', stop='refusal')


def pricing_units(usd):
    """A reserve of ``usd`` dollars in a run's own units."""
    from decimal import Decimal

    from dictation.note import request as note_request
    return note_request.usd_units(Decimal(usd))


class HookWriter(FakeWriter):
    """FakeWriter with a hook run during send ``n`` (1-based), before its outcome returns: what happens meanwhile."""

    def __init__(self, dictation, outcomes=(), counted=5_000, hooks=None):
        super().__init__(dictation, outcomes, counted=counted)
        self.hooks = dict(hooks or {})

    def send(self, request):
        hook = self.hooks.get(len(self.sends) + 1)
        if hook is not None:
            hook()
        return super().send(request)


class GateCase(RecheckCase):
    def lost(self, *, runs=()):
        """A table note whose check job ended with NO record (a switch-back's: release 4.3's loop fails a check_table job
        it cannot run) - with ``runs`` [(state, kind)] of the checker's reads it made before it was lost."""
        dictation, draft, check = self.written()
        for state, kind in runs:
            dm.DictationRun.objects.create(dictation=dictation, job=check, purpose=dm.DictationRun.CHECK_TABLE,
                                           account=dm.DictationRun.ANTHROPIC, state=state, sent=True,
                                           adapter_version=labels.CHECK_VERSION, request_sha256='0' * 64,
                                           worst_case_units=pricing_units('0.70'),
                                           reconciled_at=NOW if state == dm.DictationRun.UNKNOWN else None)
        dm.DictationJob.objects.filter(pk=check.pk).update(state=dm.DictationJob.FAILED, finished_at=NOW,
                                                           error='This job names no dictation stage.')
        self.assertEqual(self.records(draft), [])
        return dictation, draft, check

    def check_jobs(self, dictation):
        return list(dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_TABLE).order_by('id'))

    def beat(self, seconds_ago):
        house_jobs.beat(name=worker.LOOP_BEAT, now=timezone.now() - datetime.timedelta(seconds=seconds_ago))

    def agreeing(self, dictation):
        return said(cs.agreeing_answer(self.as_written(dictation)))

    def hold(self, dictation):
        """An Anthropic hold standing (a refused send set it: its run answered 429, which counts nothing)."""
        run = dm.DictationRun.objects.create(dictation=dictation, purpose=dm.DictationRun.CHECK_TABLE,
                                             account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.FAILED, sent=True,
                                             http_status=429, request_sha256='1' * 64)
        return dm.DictationHold.objects.create(account=dm.DictationRun.ANTHROPIC, reason=dm.DictationHold.QUOTA, run=run)


class R14Gate1ASilentLoopLosesTheCheckItNeverRefusesItTests(GateCase):
    """R14-GATE-1: the switch-back's window (4.4's worker parked, its web serving) - the doctor's read past the silent
    bound ends the queued check; it is LOST (no record), never queued into the silent loop, and the loop's first tick
    when it is back queues it once more: the owner's D894 re-check runs (B6l: a 'waited' record, never re-checked)."""

    def test_a_read_in_the_window_ends_it_lost_and_the_loop_back_runs_it_once_more(self):
        dictation, draft, check = self.written()
        self.beat(130)
        dm.DictationJob.objects.filter(pk=check.pk).update(created_at=timezone.now() - datetime.timedelta(seconds=125))
        self.assertEqual(self.client.get(f'/api/dictations/{dictation.pk}').status_code, 200)
        check.refresh_from_db()
        self.assertEqual((check.state, check.error), (dm.DictationJob.FAILED, labels.WAITED))
        self.assertEqual(self.records(draft), [], 'lost, not refused: no record')
        self.assertEqual(len(self.check_jobs(dictation)), 1, 'the read queued nothing into the silent loop')
        rows = {item['table_check'] for item in self.check_items(dictation)}
        self.assertEqual(rows, {checks.TABLE_NOT_CHECKED}, 'meanwhile every printed row his to check, Sign never waits')
        self.assertEqual(self.client.get(f'/api/dictations/{dictation.pk}').status_code, 200)
        self.assertEqual(len(self.check_jobs(dictation)), 1, 'nothing queued into a silent loop')
        self.beat(0)  # the loop is back: its tick
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        again = self.check_jobs(dictation)[1]
        self.assertEqual(again.params, {'draft': draft.pk, labels.AGAIN: check.pk})
        writer, end = self.checked(dictation, again, [self.agreeing(dictation)])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 1))
        self.assertEqual([made['state'] for made in self.records(draft)], [labels.CHECKED])
        self.assertEqual(self.check_items(dictation), [])

    def test_a_running_check_lost_with_its_loop_is_ended_lost_and_queued_once_more_at_the_restart(self):
        """The crash variant: the check was running when the loop died; read 16 minutes later."""
        dictation, draft, check = self.written()
        self.beat(960)
        dm.DictationJob.objects.filter(pk=check.pk).update(state=dm.DictationJob.RUNNING,
                                                           started_at=timezone.now() - datetime.timedelta(seconds=960))
        self.assertEqual(self.client.get(f'/api/dictations/{dictation.pk}').status_code, 200)
        check.refresh_from_db()
        self.assertEqual((check.state, check.error, self.records(draft)), (dm.DictationJob.FAILED, labels.LOST, []))
        self.beat(0)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)

    def test_a_responding_loops_long_wait_still_ends_fail_closed_with_its_record(self):
        """Unchanged: a check that waited past the bound while the loop RESPONDS (busy) ends with its 'waited' record -
        every row his to check - and is not queued again."""
        dictation, draft, check = self.written()
        self.beat(0)
        from dictation.note import linecheck
        dm.DictationJob.objects.filter(pk=check.pk).update(
            created_at=timezone.now() - datetime.timedelta(seconds=linecheck.CHECK_WAIT_SECONDS + 60))
        self.assertEqual(self.client.get(f'/api/dictations/{dictation.pk}').status_code, 200)
        self.assertEqual([(made['state'], made['kind']) for made in self.records(draft)],
                         [(labels.NOT_CHECKED, labels.WAITED_KIND)])
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)


class R14Gate2EveryGateOfAFirstCheckTests(GateCase):
    """R14-GATE-2: the lost check's re-queue reads every gate a first check passes - so the one re-check is never spent on
    a gate that stands (B6l queued it, the job met the gate and recorded 'hold' or 'unavailable': every row to the
    doctor for good); it waits, and is queued once the gate opens."""

    def test_a_hold_holds_the_re_queue_until_its_release(self):
        dictation, draft, check = self.lost()
        hold = self.hold(dictation)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)
        self.assertEqual((len(self.check_jobs(dictation)), self.records(draft)), (1, []))
        dictation_jobs.release_holds(dm.DictationRun.ANTHROPIC, by='operator', note='Synthetic release of the hold.')
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        writer, end = self.checked(dictation, self.check_jobs(dictation)[1], [self.agreeing(dictation)])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 1))
        self.assertTrue(hold.pk)

    def test_notes_off_hold_the_re_queue_until_they_are_on(self):
        dictation, draft, check = self.lost()
        with override_settings(NOTE_MODE='disabled'):
            self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)

    def test_dictation_off_for_him_holds_the_re_queue(self):
        dictation, draft, check = self.lost()
        with mock_on_for(False):
            self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)

    def test_a_send_in_flight_holds_the_re_queue_until_it_settles(self):
        dictation, draft, check = self.lost()
        run = dm.DictationRun.objects.create(dictation=dictation, purpose=dm.DictationRun.CHECK_TABLE,
                                             account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.SENDING, sent=False,
                                             request_sha256='2' * 64, worst_case_units=pricing_units('0.70'))
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)
        dm.DictationRun.objects.filter(pk=run.pk).update(state=dm.DictationRun.FAILED, http_status=500)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)

    def test_the_live_gate_holds_the_re_queue_until_it_opens(self):
        """The live gate (V1-D-23): no recorded go of the owner (NOTE_AUTHORIZATION_REF empty) - a first check would send
        nothing, so the one re-check is not spent on it: it waits, and is queued once the go stands."""
        from dictation.note import request as note_request
        dictation, draft, check = self.lost()
        self.assertEqual(note_request.writer().mode, note_request.LIVE, 'the live writer: its gate is read')
        with override_settings(NOTE_AUTHORIZATION_REF=''):
            self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)
        self.assertEqual((len(self.check_jobs(dictation)), self.records(draft)), (1, []))
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)

    def test_no_room_under_the_ceiling_never_queues_a_check_it_cannot_send(self):
        dictation, draft, check = self.lost()
        dm.DictationRun.objects.create(dictation=dictation, purpose=dm.DictationRun.CHECK_TABLE,
                                       account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.SUCCEEDED, sent=True,
                                       request_sha256='3' * 64, cost_units=pricing_units('2.90'))
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)
        self.assertEqual(len(self.check_jobs(dictation)), 1)


def mock_on_for(value):
    from unittest import mock

    from dictation import access
    return mock.patch.object(access, 'on_for', return_value=value)


class R14Gate3ABoundEndedJobSendsNothingMoreTests(GateCase):
    """R14-GATE-3: the job's `still` reads the job - once the server's bound has ended it (the loop silent past the stale
    bound while its thread sends), no read is sent again: neither the checker's re-send nor the referee's (B6l: up to
    three paid reads sent after the bound, none recorded)."""

    def test_the_bound_during_the_first_send_leaves_no_re_send(self):
        dictation, draft, check = self.written()

        def bound():
            self.beat(600)
            dm.DictationJob.objects.filter(pk=check.pk).update(started_at=timezone.now() - datetime.timedelta(seconds=1000))
            self.assertEqual(labels.end_unclaimed_checks(dictation.pk), 1)
        writer = HookWriter(dictation, [DECLINED, self.agreeing(dictation)], hooks={1: bound})
        self.loop(writer, check)
        self.assertEqual((len(writer.sends), len(writer.counts)), (1, 1), 'nothing counted or sent after the bound')
        self.assertEqual(self.records(draft), [], 'lost (a silent loop): no record - the loop back re-checks it')


class R14Gate4OneReCheckADraftTests(GateCase):
    """R14-GATE-4: the owner's one re-check is counted per DRAFT - a check lost with its re-send and queued once more
    never re-sends again (B6l: four checker sends for one draft); a check lost before any send still gets its one."""

    def test_a_lost_re_send_queued_once_more_sends_once_and_never_again(self):
        dictation, draft, check = self.lost(runs=[(dm.DictationRun.FAILED, 'declined'),
                                                  (dm.DictationRun.UNKNOWN, '')])
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        again = self.check_jobs(dictation)[1]
        writer, end = self.checked(dictation, again, [said('the rows are fine'), self.agreeing(dictation)])
        self.assertEqual(len(writer.sends), 1, 'no re-send: the draft has had its re-check')
        [made] = self.records(draft)
        self.assertEqual((made['state'], made['kind'], made.get('resent')), (labels.NOT_CHECKED, labels.UNREADABLE, None))
        reads = dm.DictationRun.objects.filter(adapter_version=labels.CHECK_VERSION, dictation=dictation).count()
        self.assertEqual(reads, 3, 'two of the lost job, one of the job queued once more')

    def test_a_lost_referee_re_send_queued_once_more_sends_the_referee_once_and_never_again(self):
        """The referee's read is counted the same way: the lost job made its checker read and its referee's read twice
        (failed, then the re-send lost at the switch-back, its unknown outcome settled) - the job queued once more makes
        its checker read and ONE referee read: failing, it is not sent again, and the dispute is the doctor's."""
        dictation, draft, check = self.lost(runs=[(dm.DictationRun.SUCCEEDED, '')])
        for state in (dm.DictationRun.FAILED, dm.DictationRun.UNKNOWN):
            dm.DictationRun.objects.create(dictation=dictation, job=check, purpose=dm.DictationRun.CHECK_TABLE,
                                           account=dm.DictationRun.ANTHROPIC, state=state, sent=True,
                                           adapter_version=labels.REFEREE_VERSION, request_sha256='4' * 64,
                                           worst_case_units=pricing_units('0.10'),
                                           reconciled_at=NOW if state == dm.DictationRun.UNKNOWN else None)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        evaluation = self.as_written(dictation)
        heard = cs.agreeing_answer(evaluation, drop={('superficial', 1, 'reflux')})
        found = labels.disputes(evaluation, labels.read_check(heard, evaluation.transcript, self.template))
        self.assertEqual(len(found), 1)
        writer, end = self.checked(dictation, self.check_jobs(dictation)[1],
                                   [said(heard), said('A'), said(cs.referee_answer(found, ['A']))])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 2), 'no referee re-send: the draft had its')
        [made] = self.records(draft)
        self.assertEqual((made['referee']['state'], made['referee']['kind'], labels.REFEREE_READ in made.get('resent', {})),
                         (labels.NOT_CHECKED, labels.UNREADABLE, False))
        [item] = self.check_items(dictation)
        self.assertEqual(item['table_check'], checks.DISPUTED)
        reads = dm.DictationRun.objects.filter(adapter_version=labels.REFEREE_VERSION, dictation=dictation).count()
        self.assertEqual(reads, 3, 'two of the lost job, one of the job queued once more')

    def test_a_check_lost_before_any_send_still_gets_its_one_re_send(self):
        dictation, draft, check = self.lost()
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        writer, end = self.checked(dictation, self.check_jobs(dictation)[1], [DECLINED, self.agreeing(dictation)])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 2))
        [made] = self.records(draft)
        self.assertEqual((made['state'], made['resent'][labels.TABLE_CHECK]['kind']), (labels.CHECKED, 'declined'))


class R14Gate5NoCountForADictationGoneTests(GateCase):
    """R14-GATE-5: a Discard between the two sends (allowed: no send in flight) - the re-send's count is never asked and its
    count row never written for the dictation already gone (B6l counted, and named it in an audit row, then refused)."""

    def test_a_discard_after_the_first_read_fails_leaves_no_count_and_no_count_row(self):
        from unittest import mock
        dictation, draft, check = self.written()
        # lane B's B6n (R15-IDEN-1): the re-send's row is written only once the re-send was sent, so the Discard is made
        # where the re-send is decided - the per-draft count read - between the two sends, as it was
        real = labels._reads_made
        said_ = []

        def reads_made(*args, **kwargs):
            if not said_:
                said_.append(self.client.post(f'/api/dictations/{dictation.pk}/discard').status_code)
            return real(*args, **kwargs)
        writer = FakeWriter(dictation, [DECLINED, self.agreeing(dictation)])
        with mock.patch.object(labels, '_reads_made', side_effect=reads_made):
            self.loop(writer, check)
        self.assertEqual(said_, [200])
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())
        self.assertEqual((len(writer.counts), len(writer.sends)), (1, 1))
        rows = [row for row in AuditEvent.objects.filter(event='dictation.lines_counting')
                if row.data.get('dictation') == str(dictation.pk)]
        self.assertEqual(len(rows), 1, 'the first read\'s count row alone: none for the dictation gone')


# --- R14-IDEN-1: every dictation audit event in plain words; R14-VIEW-2: the act's own sentence ----------------------------
class R14Iden1EveryDictationEventInPlainWordsTests(SimpleTestCase):
    def test_every_audit_event_the_dictation_code_writes_is_listed_and_labelled(self):
        """The console's Activity names every dictation audit event in words and the contract lists each (B6l's two
        re-check events and release 4.2's four had neither): read from the code itself, every `audit.record(...,
        'dictation.<event>'` under dictation/ - never a list kept by hand."""
        import re
        from pathlib import Path

        from studio import console
        from tests.test_dictation_sign_path import CONTRACT
        root = Path(__file__).resolve().parent.parent / 'dictation'
        written = set()
        for path in root.rglob('*.py'):
            if 'migrations' in path.parts:
                continue
            written |= set(re.findall(r"audit\.record\(\s*[^,()]+,\s*'(dictation\.[a-z_]+)'", path.read_text()))
        self.assertGreater(len(written), 30)
        self.assertEqual(sorted(written - set(CONTRACT['audit_events'])), [])
        self.assertEqual(sorted(written - set(console.EVENT_LABELS)), [])
        for name in ('dictation.table_check_resent', 'dictation.table_check_requeued'):
            self.assertIn(name, written)

    def test_a_re_sends_row_says_which_read_and_no_other_rows_details_change(self):
        from types import SimpleNamespace

        from studio import console

        def row(event, **data):
            return SimpleNamespace(event=event, data=data, encounter_id=None)
        resent = console.describe(row('dictation.table_check_resent', dictation='d', job='1', read='table_referee',
                                      kind='unreadable'))
        self.assertEqual((resent['what'], resent['details']),
                         ('Dictated note table rows: a read sent once more', 'kind unreadable · read table_referee'))
        requeued = console.describe(row('dictation.table_check_requeued', dictation='d', job='2', lost='1',
                                        lost_state='failed'))
        self.assertEqual(requeued['what'], 'Dictated note table rows: a lost check queued once more')
        counting = console.describe(row('dictation.lines_counting', dictation='d', read='table_check'))
        # MOVED BY LANE B'S B6o (the lead's D903 (3)): a check's narrow read row says which read it is - its words are
        # true of the line check's read and the table reads alike; no other event shows a read
        self.assertEqual((counting['what'], counting['details']),
                         ('Dictated note check: token count requested', 'read table_check'))
        drafted = console.describe(row('dictation.note_drafted', dictation='d', read='table_check'))
        self.assertEqual(drafted['details'], '', 'no other event shows a read it did not show before')


class R14View2TheActsOwnSentenceTests(GateCase):
    def test_an_act_while_the_check_is_out_says_it_was_not_made_and_sign_keeps_its_own(self):
        from dictation import views_note
        dictation, draft, check = self.written()
        refused = self.act(dictation, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Vein Center'})
        self.assertEqual((refused.status_code, refused.json()['details']['refusal']), (409, 'checking'))
        said = refused.json()['error']
        self.assertEqual(said, 'A second reading of your dictation checks the table rows, and every answer waits for it, '
                               'so this answer was not made. Answer again when it ends.', 'its own words, never Sign\'s')
        self.assertEqual(said, getattr(views_note, 'TABLE_CHECKING_ACT', None))
        sign = self.client.post(f'/api/dictations/{dictation.pk}/sign', '{"shown_sha256": "' + '0' * 64 + '"}',
                                content_type='application/json')
        self.assertEqual((sign.status_code, sign.json()['error']), (409, views_note.TABLE_CHECKING))
        [item] = [item for item in compose.review_payload(dictation)['items'] if item['kind'] == checks.TABLE_CHECKING]
        self.assertEqual(item['label'], 'A second reading of your dictation checks the table rows: every answer waits '
                                        'for it, and so does Sign.')
