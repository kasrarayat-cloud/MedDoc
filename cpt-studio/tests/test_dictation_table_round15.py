"""ROUND 15'S LOWS (lane B's B6n: the lead's D899, refute-r15/ROUND15-RESULT.json). Made-up words only; nothing is sent
anywhere - the writer is tests.test_dictation_stage's FakeWriter (in process) or replay, every answer a fixture.

- N3 (R15-WORDS-2, R15-IDEN-3): a source the claim leaves NOT PINNED keeps its reading when the writer gave its row's
  column a second cell - D792 (2) merges the cells after the claim - so the merged cell's N2 item is never 'Not found in
  your dictation' for words that were said. MOVED BY LANE B'S B6o (the lead's D906 (1), (2)): every source of a labelled
  answer whose labels fail is NOT PINNED and its card names both readings (SENTENCE_MARKS['labels']); B6m's other-row
  words and Evaluation.crossed are deleted - the variants stay, each one's expected words the card's."""
from __future__ import annotations

from django.test import SimpleTestCase

from dictation.note import checks
from tests import dictation_answer_walk as aw
from tests.test_dictation_table_check_exact import case_of, cell_texts, grouped, raw_of, record, source

NOT_FOUND = 'Not found in your dictation'
# lane B's B6o (D906 (2)): the card's words - this module's own reading of them
NOTHING = 'Nothing prints here until you answer.'
REST = 'Only its other words print here until you answer.'
SLIP = "the writer's labels point at '.5 seconds,' in your dictation, but its words say '5 seconds'"
DIAMETER = "the writer's labels point at '6 millimeters,' in your dictation, but its words say '5 millimeters'"
TWICE = "the writer's words say 'seconds', but its labels point at no word of your dictation"
NOWHERE = "the writer's labels point at '.5 seconds,' in your dictation, but its words say '7 seconds'"


def card(*readings, tail=NOTHING):
    return f"{'; '.join(readings)}. {tail}"


def cells(column, *sources):
    """One writer cell of ``column`` holding ``sources`` in order (the writer's text their words)."""
    return {'column': column, 'text': ' '.join(each['words'] for each in sources), 'sources': list(sources)}


def merged_draft(name, reflux, diameter=None):
    """The grouped '.5'/'5' dictation (R7-WORDS-1): row 1 (the junction) with the writer's ``reflux`` cells (and
    ``diameter`` cells, else its own diameter), row 2 (the proximal thigh) every cell valid on its own copy."""
    texts = grouped('.5', '5')
    row1 = [cells('vein', source(texts, 'S3', 'great saphenous vein at the junction'))]
    row1 += diameter(texts) if diameter else [cells('diameter', source(texts, 'S3', '6 millimeters,'))]
    row1 += reflux(texts)
    row2 = [cells('vein', source(texts, 'S3', 'proximal thigh')), cells('diameter', source(texts, 'S3', '5 millimeters.')),
            cells('reflux', source(texts, 'S4', '5 seconds.'))]
    return aw.Draft(case_of(f'B6n-R15-WORDS-2 {name}', texts), raw=raw_of(texts, [row1, row2]))


def slip(texts):
    """R14-WORDS-2's slip: labels right on the junction's '.5 seconds,', the quote '5 seconds' (the leading mark
    dropped) - its only copy by surface is '5 seconds.', which row 2's reflux cell cites."""
    return dict(source(texts, 'S4', '.5 seconds,'), words='5 seconds')


def diameter_slip(texts):
    """The same slip in the Diameter column: labels on the junction's '6 millimeters,', the quote row 2's value."""
    return dict(source(texts, 'S3', '6 millimeters,'), words='5 millimeters')


def twice(texts):
    """No valid tags, its words said twice in S4 by surface: NOT PINNED (said more than once)."""
    return {'segment': 'S4', 'tags': [], 'words': 'seconds'}


# every variant: (its reflux cells, its diameter cells or None, the N2 words its row 1 cell must say after its place -
# lane B's B6o: the card naming every reading of the merged cell, in the writer's order)
VARIANTS = {
    # the findings' inputs: a NOT PINNED source in the SECOND (or later) cell of a column, merged into the first
    'reflux_then_slip': (lambda t: [cells('reflux', source(t, 'S4', 'Reflux, junction')), cells('reflux', slip(t))],
                         None, card(SLIP, tail=REST)),
    'reflux_comma_then_slip': (lambda t: [cells('reflux', source(t, 'S4', 'Reflux,')), cells('reflux', slip(t))],
                               None, card(SLIP, tail=REST)),
    'two_crossed_in_one_merged_column': (lambda t: [cells('reflux', slip(t)), cells('reflux', diameter_slip(t))],
                                         None, card(SLIP, DIAMETER)),
    'not_pinned_then_slip': (lambda t: [cells('reflux', twice(t)), cells('reflux', slip(t))], None, card(TWICE, SLIP)),
    'three_cells_the_slip_third': (lambda t: [cells('reflux', source(t, 'S4', 'Reflux,')),
                                              cells('reflux', source(t, 'S4', 'junction')), cells('reflux', slip(t))],
                                   None, card(SLIP, tail=REST)),
    'diameter_then_slip': (lambda t: [cells('reflux', source(t, 'S4', '.5 seconds,'))],
                           lambda t: [cells('diameter', source(t, 'S3', 'Diameters,')), cells('diameter', diameter_slip(t))],
                           card(DIAMETER, tail=REST)),
    # controls
    'one_cell_slip': (lambda t: [cells('reflux', slip(t))], None, card(SLIP)),
    'slip_then_reflux': (lambda t: [cells('reflux', slip(t)), cells('reflux', source(t, 'S4', 'Reflux,'))], None,
                         card(SLIP, tail=REST)),
    'one_cell_not_pinned_then_slip': (lambda t: [cells('reflux', twice(t), slip(t))], None, card(TWICE, SLIP)),
    'slip_then_not_pinned': (lambda t: [cells('reflux', slip(t)), cells('reflux', twice(t))], None, card(SLIP, TWICE)),
    'diameter_one_cell_slip': (lambda t: [cells('reflux', source(t, 'S4', '.5 seconds,'))],
                               lambda t: [cells('diameter', diameter_slip(t))], card(DIAMETER)),
    'said_nowhere': (lambda t: [cells('reflux', dict(source(t, 'S4', '.5 seconds,'), words='7 seconds'))], None,
                     card(NOWHERE)),
}
FINDINGS = ('reflux_then_slip', 'reflux_comma_then_slip', 'two_crossed_in_one_merged_column', 'not_pinned_then_slip',
            'three_cells_the_slip_third', 'diameter_then_slip')


def n2_of_row_one(evaluation):
    """(label, detail, its choices' labels) of every N2 item of a row 1 cell."""
    return [(item['label'], item.get('detail', ''), [choice.get('label') for choice in item.get('choices', ())])
            for item in evaluation.review()['items'] if item['kind'] == 'not_found' and 'row 1' in item['label']
            or item['kind'] == 'not_found' and item['label'] == NOT_FOUND]


class N3CrossedIsKeyedOnTheMergedCellTests(SimpleTestCase):
    def test_every_variant_says_its_n2_words_of_the_merged_cell(self):
        """R15-WORDS-2's C2-C4 and R15-IDEN-3's B, E, G (and a third cell): the merged cell's N2 item names every reading
        of it - never 'Not found in your dictation' (lane B's B6o: the card's words, moved from B6m's other-row words)."""
        for name, (reflux, diameter, words) in VARIANTS.items():
            with self.subTest(variant=name):
                written = merged_draft(name, reflux, diameter).evaluate()
                self.assertTrue(written.readable, name)
                found = n2_of_row_one(written)
                self.assertEqual(len(found), 1, found)
                label = found[0][0]
                self.assertNotEqual(label, NOT_FOUND)
                self.assertTrue(label.startswith('Superficial veins, row 1, ') and label.endswith(words), label)

    def test_every_source_the_card_names_is_one_of_a_cell_the_note_holds_and_prints_nothing(self):
        """Lane B's B6o (moved from B6n's 'every crossed key names a source of a cell the note holds'): the card is read
        from the merged cell's own sources - each one that prints nothing is named by its quoted words, and only those."""
        for name, (reflux, diameter, _) in VARIANTS.items():
            with self.subTest(variant=name):
                written = merged_draft(name, reflux, diameter).evaluate()
                self.assertFalse(hasattr(written, 'crossed'), 'B6m\'s crossed is deleted: the claim pins by valid tags alone')
                for item in written.review()['items']:
                    if item['kind'] != 'not_found':
                        continue
                    held = written.find_sentence(item['sentence'])
                    self.assertIsNotNone(held, f'{name}: its card names {item["sentence"]}, a cell the note holds')
                    _, _, sentence = held
                    unlocated = [raw['words'] for raw, run in zip(sentence.raw_sources, sentence.sources) if run is None]
                    self.assertTrue(unlocated, name)
                    for words in unlocated:
                        self.assertIn(f"words say '{words}'", item['label'], (name, words))
                    for raw, run in zip(sentence.raw_sources, sentence.sources):
                        if run is not None:
                            self.assertNotIn(f"words say '{raw['words']}'", item['label'], (name, raw['words']))

    def test_nothing_but_the_words_changes_and_the_record_landing_keeps_them(self):
        """The findings' own counterfactual: the merged cell prints what it printed (its valid source's words), Sign waits
        on the N2 item, its choices are N2's own; and once a table check's record lands - checked, every referee answer,
        or not checked - the words stay true."""
        written = merged_draft('reflux_then_slip', *VARIANTS['reflux_then_slip'][:2]).evaluate()
        self.assertEqual(cell_texts(written, 'reflux'), ['Reflux, junction', '5 seconds.'])
        self.assertFalse(written.can_sign())
        [(label, detail, choices)] = n2_of_row_one(written)
        self.assertEqual(label, f'Superficial veins, row 1, Reflux: {card(SLIP, tail=REST)}')
        self.assertIn('Reflux, junction 5 seconds', detail)
        self.assertEqual(choices, ["Keep the writer's text as your own", 'Type it as it should read', 'Delete it'])
        draft = merged_draft('reflux_then_slip', *VARIANTS['reflux_then_slip'][:2])
        for made in (record([]), record([], state='not_checked')):
            with self.subTest(state=made['state']):
                after = draft.evaluate([('edit', 1, made)])
                self.assertEqual([found[0] for found in n2_of_row_one(after)],
                                 [f'Superficial veins, row 1, Reflux: {card(SLIP, tail=REST)}'])


# --- N4, N5, N6: the re-check's record and rows, the console's words, the counts and gates (lane B's B6n) -----------------
import datetime  # noqa: E402
from decimal import Decimal  # noqa: E402
from unittest import mock  # noqa: E402

from django.test import override_settings  # noqa: E402
from django.utils import timezone  # noqa: E402

from dictation import jobs as dictation_jobs  # noqa: E402
from dictation import models as dm  # noqa: E402
from dictation import worker  # noqa: E402
from dictation.note import labels, linecheck  # noqa: E402
from studio.fable import pricing  # noqa: E402
from studio.models import AuditEvent  # noqa: E402
from tests import dictation_table_checker_support as cs  # noqa: E402
from tests.test_dictation_stage import NOW, FakeWriter  # noqa: E402
from tests.test_dictation_table_checker_stage import said  # noqa: E402
from tests.test_dictation_table_round14 import DECLINED, GateCase, HookWriter, pricing_units  # noqa: E402

RESENT = 'dictation.table_check_resent'
REFUSED = 'dictation.table_check_resend_refused'  # lane B's B6n: a failed read's re-send refused, in its own words
REFUSED_SAYS = 'Dictated note table rows: a failed read not sent once more'
CHECKED_SAYS = 'Dictated note table rows: double-check ended'
WAITED_SAYS = 'Dictated note lines: check ended unfinished at its time limit'
CHECKER_WORST = 'checker_worst'  # the params key of a check job queued with its draft: its checker read's worst case


class Killed(BaseException):
    """The worker process killed (OOM, SIGKILL) between a read's reservation and its mark - nothing catches it."""


def rows_of(dictation, *events):
    """(event, data) of ``dictation``'s audit rows of ``events``, in the order written (created_at)."""
    return [(row.event, row.data) for row in AuditEvent.objects.filter(event__in=events).order_by('created_at')
            if row.data.get('dictation') == str(dictation.pk)]


def said_as(dictation, event):
    """(what, details) the console's Activity says of each of ``dictation``'s ``event`` rows."""
    from studio import console
    return [(console.describe(row)['what'], console.describe(row)['details'])
            for row in AuditEvent.objects.filter(event=event).order_by('created_at')
            if row.data.get('dictation') == str(dictation.pk)]


class RecheckGateCase(GateCase):
    def the_record(self, draft):
        """The draft's one check record - asserted to be exactly one first."""
        made = self.records(draft)
        self.assertEqual(len(made), 1, f'one check record: {made}')
        return made[0]

    def bound(self, dictation, check):
        """A hook: the server's bound ends ``check`` (the loop silent 600 s, the job started 1000 s ago) - R14-GATE-3."""
        def hook():
            self.beat(600)
            dm.DictationJob.objects.filter(pk=check.pk).update(
                started_at=timezone.now() - datetime.timedelta(seconds=1000))
            self.assertEqual(labels.end_unclaimed_checks(dictation.pk), 1)
        return hook

    def disputed(self, dictation):
        """A checker read hearing superficial row 2's reflux nowhere: (its answer text, the one dispute it makes)."""
        evaluation = self.as_written(dictation)
        heard = cs.agreeing_answer(evaluation, drop={('superficial', 1, 'reflux')})
        found = labels.disputes(evaluation, labels.read_check(heard, evaluation.transcript, self.template))
        self.assertEqual(len(found), 1)
        return heard, found

    def killed_at_mark(self, dictation, check, outcomes=()):
        """``check`` run by the loop, the writer answering ``outcomes``; the process killed at the NEXT read's mark
        (reserved, nothing sent); the startup sweep settles that run not_sent and fails the job with no record."""
        real = dictation_jobs.mark_sending
        marks = []

        def mark(run, **kwargs):
            marks.append(run.pk)
            if len(marks) > len(outcomes):
                raise Killed()
            return real(run, **kwargs)
        writer = HookWriter(dictation, list(outcomes))
        with mock.patch.object(dictation_jobs, 'mark_sending', side_effect=mark):
            with self.assertRaises(Killed):
                self.loop(writer, check)
        self.assertEqual(len(writer.sends), len(outcomes), 'the killed read sent nothing')
        worker.mark_stale(now=timezone.now(), startup=True)
        killed = dm.DictationRun.objects.get(pk=marks[-1])
        self.assertEqual((killed.state, killed.sent), (dm.DictationRun.NOT_SENT, False), 'swept: reserved, never sent')
        check.refresh_from_db()
        self.assertEqual(check.state, dm.DictationJob.FAILED)
        self.beat(0)


class N6aOnlyAReadSentIsAReadMadeTests(RecheckGateCase):
    """R15-GATE-1: the owner's one re-check (D894) is counted per draft by the reads SENT - a run reserved and settled
    not_sent (the process killed between its reservation and its mark) is no read made, so the check queued once more
    still gets its one re-send (B6m's own claim: 'a check lost before any send still gets its one re-send')."""

    def test_r15_gate_1_a_lost_check_whose_only_run_sent_nothing_still_gets_its_one_re_send(self):
        dictation, draft, check = self.written()
        self.killed_at_mark(dictation, check)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        again = self.check_jobs(dictation)[1]
        writer, end = self.checked(dictation, again, [DECLINED, self.agreeing(dictation)])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 2), 'its one re-send was made')
        made = self.the_record(draft)
        self.assertEqual((made['state'], (made.get('resent') or {}).get(labels.TABLE_CHECK, {}).get('kind')),
                         (labels.CHECKED, 'declined'))
        self.assertEqual(self.check_items(dictation), [])

    def test_r15_gate_1_the_referees_read_counts_the_same_way(self):
        """The referee arm (labels.py's referee count): the lost job's referee read reserved and killed before its mark -
        the job queued once more reuses the checker read and its referee read, declined, is sent once more."""
        dictation, draft, check = self.written()
        heard, found = self.disputed(dictation)
        self.killed_at_mark(dictation, check, [said(heard)])
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        again = self.check_jobs(dictation)[1]
        writer, end = self.checked(dictation, again, [DECLINED, said(cs.referee_answer(found, ['A']))])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 2), 'the referee read sent once more')
        made = self.the_record(draft)
        self.assertEqual((made['state'], made.get('reused'), made['referee']['state']),
                         (labels.CHECKED, True, labels.CHECKED))
        self.assertEqual(self.check_items(dictation), [], "the referee's answer: the writer's copy, nothing asked")

    def test_control_a_read_whose_outcome_is_unknown_is_a_read_made(self):
        """R14-GATE-4 stands: an unknown outcome may have been sent - it counts, and no read is sent a third time."""
        dictation, draft, check = self.lost(runs=[(dm.DictationRun.FAILED, 'declined'), (dm.DictationRun.UNKNOWN, '')])
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        writer, end = self.checked(dictation, self.check_jobs(dictation)[1], [said('the rows are fine'),
                                                                               self.agreeing(dictation)])
        self.assertEqual(len(writer.sends), 1)


class N6bTheRefereeIsReusedAsTheCheckerIsTests(RecheckGateCase):
    """R15-GATE-2: a succeeded referee read of exactly the same request whose answer is a full read is reused - never
    sent again, as the checker's read is (_reusable_check): a valid answer lost with its job is never paid for twice,
    and never turned into a question for the doctor because a later read of the same question failed."""

    def test_r15_gate_2_a_valid_referee_answer_lost_with_its_job_is_reused_and_nothing_is_asked(self):
        dictation, draft, check = self.written()
        heard, found = self.disputed(dictation)
        writer = HookWriter(dictation, [said(heard), DECLINED, said(cs.referee_answer(found, ['A']))],
                            hooks={3: self.bound(dictation, check)})
        self.loop(writer, check)
        self.assertEqual((len(writer.sends), self.records(draft)), (3, []), 'the re-send answered, the job lost')
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        writer2, end = self.checked(dictation, self.check_jobs(dictation)[1], [DECLINED, said('never asked')])
        self.assertEqual((end, len(writer2.sends)), (dm.DictationJob.SUCCEEDED, 0), 'checker and referee reused')
        made = self.the_record(draft)
        self.assertEqual((made['state'], made['referee']['state'], [d['answer'] for d in made['disputes']]),
                         (labels.CHECKED, labels.CHECKED, ['writer']))
        self.assertIs(made['referee'].get('reused'), True)
        self.assertEqual(self.check_items(dictation), [], 'the referee settled it: the writer\'s copy')
        runs = sorted(dm.DictationRun.objects.filter(dictation=dictation, adapter_version=labels.REFEREE_VERSION)
                      .values_list('state', flat=True))
        self.assertEqual(runs, [dm.DictationRun.FAILED, dm.DictationRun.SUCCEEDED], 'never a third referee read')

    def test_the_bound_during_the_referees_first_read_its_valid_answer_is_reused(self):
        dictation, draft, check = self.written()
        heard, found = self.disputed(dictation)
        writer = HookWriter(dictation, [said(heard), said(cs.referee_answer(found, ['A']))],
                            hooks={2: self.bound(dictation, check)})
        self.loop(writer, check)
        self.assertEqual(self.records(draft), [])
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        writer2, end = self.checked(dictation, self.check_jobs(dictation)[1], [DECLINED, said('never asked')])
        self.assertEqual((end, len(writer2.sends)), (dm.DictationJob.SUCCEEDED, 0))
        self.assertEqual(self.check_items(dictation), [])

    def test_control_a_referee_read_that_failed_is_never_reused(self):
        dictation, draft, check = self.written()
        heard, found = self.disputed(dictation)
        writer = HookWriter(dictation, [said(heard), DECLINED, DECLINED], hooks={3: self.bound(dictation, check)})
        self.loop(writer, check)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        writer2, end = self.checked(dictation, self.check_jobs(dictation)[1],
                                    [said(cs.referee_answer(found, ['A'])), said('never asked')])
        self.assertEqual((end, len(writer2.sends)), (dm.DictationJob.SUCCEEDED, 1), 'its referee read sent once')
        self.assertEqual(self.check_items(dictation), [])


class N6cTheReQueuesCeilingGateReadsTheSendsWorstCaseTests(RecheckGateCase):
    """R15-GATE-5: the lost check's re-queue reads, at its ceiling gate, the worst case its send will reserve - the
    checker request counted at CHECK_MAX_TOKENS (the writer's send counted it and reserved it with its own; the job it
    queued records it) - never the least a read can reserve: a re-queue never passes the gate and is then refused at
    the send, spending the owner's one re-check (D894) on the ceiling."""
    LEAST = pricing.worst_case_usd(1, labels.CHECK_MAX_TOKENS, attempts=1)
    REAL = pricing.worst_case_usd(5_000, labels.CHECK_MAX_TOKENS, attempts=1)  # FakeWriter counts 5,000

    def spend_to(self, dictation, target):
        spent = dictation_jobs.spent_usd(dictation)
        dm.DictationRun.objects.create(dictation=dictation, purpose=dm.DictationRun.CHECK_TABLE,
                                       account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.SUCCEEDED, sent=True,
                                       request_sha256='5' * 64, cost_units=pricing_units(str(target - spent)))
        self.assertEqual(dictation_jobs.spent_usd(dictation), target)

    def test_the_job_queued_with_its_draft_records_its_checker_reads_counted_worst_case(self):
        dictation, draft, check = self.written()
        self.assertEqual(getattr(labels, 'CHECKER_WORST', None), CHECKER_WORST)
        self.assertIn(CHECKER_WORST, check.params)
        self.assertEqual((check.params['draft'], Decimal(check.params[CHECKER_WORST])), (draft.pk, self.REAL))

    def test_r15_gate_5_inside_the_band_the_lost_check_waits_and_is_never_spent_on_the_ceiling(self):
        dictation, draft, check = self.lost()
        self.spend_to(dictation, Decimal(3) - (self.LEAST + self.REAL) / 2)  # the refuter's P6: inside the band
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0, 'it waits: its send could not fit')
        self.assertEqual((len(self.check_jobs(dictation)), self.records(draft)), (1, []), 'nothing queued or recorded')

    def test_below_the_band_it_is_queued_sent_and_checked(self):
        dictation, draft, check = self.lost()
        self.spend_to(dictation, Decimal(3) - self.REAL - Decimal('0.01'))
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        writer, end = self.checked(dictation, self.check_jobs(dictation)[1], [self.agreeing(dictation)])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 1))

    def test_at_the_exact_edge_the_send_fits_and_so_does_the_gate(self):
        dictation, draft, check = self.lost()
        self.spend_to(dictation, Decimal(3) - self.REAL)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        writer, end = self.checked(dictation, self.check_jobs(dictation)[1], [self.agreeing(dictation)])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 1), 'never refused at the send')

    def test_above_the_band_nothing_is_queued(self):
        dictation, draft, check = self.lost()
        self.spend_to(dictation, Decimal(3) - self.LEAST + Decimal('0.00000001'))
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)

    def test_a_job_queued_before_b6n_reads_the_reserve_of_its_own_reads(self):
        """A check job that records no worst case (queued before B6n): the reserve its lost job's checker reads made
        for the same request is what its send will reserve."""
        dictation, draft, check = self.lost(runs=[(dm.DictationRun.FAILED, 'declined')])
        dm.DictationJob.objects.filter(pk=check.pk).update(params={'draft': draft.pk})
        reserve = Decimal('0.70')  # GateCase.lost's runs reserve $0.70 each
        self.spend_to(dictation, Decimal(3) - (self.LEAST + reserve) / 2)
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)


class N4ARecordSaysOnlyWhatHappenedTests(RecheckGateCase):
    """R15-IDEN-1, R15-GATE-3: the re-send's audit row (dictation.table_check_resent) and the record's `resent` are
    written only once the re-send WAS SENT; a re-send refused - the job ended by the bound (`still`), the ceiling, a
    hold, a failed count, a Discard - is recorded as refused, in its own row and its own record key, never as sent."""

    def assert_refused(self, dictation, read, kind, refused):
        self.assertEqual(rows_of(dictation, RESENT), [], 'no row says a read was sent once more')
        refused_rows = rows_of(dictation, REFUSED)
        self.assertEqual(len(refused_rows), 1, f'one row says the re-send was refused: {refused_rows}')
        [(_, data)] = refused_rows
        self.assertEqual((data['read'], data['kind'], data['refused']), (read, kind, refused))
        self.assertEqual(said_as(dictation, REFUSED), [(REFUSED_SAYS, f'kind {kind} · read {read} · refused {refused}')])

    def test_r15_iden_1_a_the_bound_during_the_first_send(self):
        dictation, draft, check = self.written()
        writer = HookWriter(dictation, [DECLINED, self.agreeing(dictation)], hooks={1: self.bound(dictation, check)})
        self.loop(writer, check)
        self.assertEqual((len(writer.sends), len(writer.counts)), (1, 1), 'nothing counted or sent after the bound')
        self.assert_refused(dictation, labels.TABLE_CHECK, 'declined', labels.UNAVAILABLE)

    def test_r15_gate_3_b_the_ceiling_refuses_the_re_send(self):
        dictation, draft, check = self.written()
        writer_cost = dm.DictationRun.objects.get(dictation=dictation).cost_units / Decimal(100_000_000)
        failed_cost = pricing.cost_usd({'input_tokens': 5000, 'output_tokens': 3000})
        ceiling = writer_cost + failed_cost + pricing.worst_case_usd(5_000, labels.CHECK_MAX_TOKENS, attempts=1) \
            - Decimal('0.01')
        with override_settings(DICTATION_CEILING_USD=str(ceiling)):
            writer, end = self.checked(dictation, check, [said('the rows are fine'), said('never asked for')])
        self.assertEqual(len(writer.sends), 1)
        made = self.the_record(draft)
        runs = self.runs(dictation)
        self.assertEqual(len(runs), 1, 'the first read alone was made')
        first = runs[0]
        self.assertEqual((made['state'], made['kind'], made.get('resent')), (labels.NOT_CHECKED, labels.CEILING, None))
        self.assertEqual(made.get('resend_refused'), {labels.TABLE_CHECK: {'kind': labels.UNREADABLE, 'run': str(first.pk),
                                                                          'refused': labels.CEILING}})
        self.assert_refused(dictation, labels.TABLE_CHECK, labels.UNREADABLE, labels.CEILING)

    def test_a_hold_set_during_the_first_read(self):
        dictation, draft, check = self.written()
        writer = HookWriter(dictation, [DECLINED, self.agreeing(dictation)], hooks={1: lambda: self.hold(dictation)})
        self.loop(writer, check)
        self.assertEqual(len(writer.sends), 1)
        made = self.the_record(draft)
        self.assertEqual((made['state'], made['kind'], made.get('resent')), (labels.NOT_CHECKED, labels.HOLD, None))
        self.assert_refused(dictation, labels.TABLE_CHECK, 'declined', labels.HOLD)

    def test_the_referees_re_send_refused_by_a_hold(self):
        dictation, draft, check = self.written()
        heard, found = self.disputed(dictation)
        writer = HookWriter(dictation, [said(heard), DECLINED, said('never asked')],
                            hooks={2: lambda: self.hold(dictation)})
        self.loop(writer, check)
        self.assertEqual(len(writer.sends), 2, 'the checker and the referee once')
        made = self.the_record(draft)
        self.assertEqual((made['state'], made['referee']['state'], made['referee']['kind'], made.get('resent')),
                         (labels.CHECKED, labels.NOT_CHECKED, labels.HOLD, None))
        self.assertEqual(set(made.get('resend_refused') or {}), {labels.REFEREE_READ})
        self.assert_refused(dictation, labels.REFEREE_READ, 'declined', labels.HOLD)

    def test_the_re_sends_count_failing(self):
        class CountFails(FakeWriter):
            def count_input_tokens(self, request):
                counted = super().count_input_tokens(request)
                return counted if len(self.counts) == 1 else None
        dictation, draft, check = self.written()
        writer = CountFails(dictation, [DECLINED, self.agreeing(dictation)])
        self.loop(writer, check)
        self.assertEqual((len(writer.sends), len(writer.counts)), (1, 2))
        made = self.the_record(draft)
        self.assertEqual((made['state'], made['kind']), (labels.NOT_CHECKED, labels.BUSY))
        self.assert_refused(dictation, labels.TABLE_CHECK, 'declined', labels.BUSY)

    def test_a_discard_between_the_two_sends(self):
        dictation, draft, check = self.written()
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
        self.assertEqual((len(writer.sends), len(writer.counts)), (1, 1))
        self.assert_refused(dictation, labels.TABLE_CHECK, 'declined', labels.UNAVAILABLE)

    def test_a_re_send_made_is_said_once_it_was_sent_never_before(self):
        dictation, draft, check = self.written()
        writer, end = self.checked(dictation, check, [DECLINED, self.agreeing(dictation)])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 2))
        events = [event for event, _ in rows_of(dictation, RESENT, REFUSED, 'dictation.lines_sending')]
        self.assertEqual(events, ['dictation.lines_sending', 'dictation.lines_sending', RESENT],
                         'the row comes once the re-send went out, never before')
        made = self.the_record(draft)
        self.assertEqual(set(made.get('resent') or {}), {labels.TABLE_CHECK})
        self.assertNotIn('resend_refused', made)
        self.assertEqual(said_as(dictation, RESENT),
                         [('Dictated note table rows: a read sent once more', 'kind declined · read table_check')])


class N5TheTableCheckedRowIsTrueOfEveryArmTests(RecheckGateCase):
    """R15-GATE-4 (P5): the 'dictation.table_checked' row's words are true of every way a table check ends - checked,
    not checked with its kind, a 'waited' end recorded and one ended LOST by the silent bound (no record) - and the row
    tells the bound's two apart (recorded)."""

    def test_every_arm(self):
        dictation, draft, check = self.written()
        self.checked(dictation, check, [self.agreeing(dictation)])
        self.assertEqual(said_as(dictation, 'dictation.table_checked'), [(CHECKED_SAYS, 'state checked')])
        dictation, draft, check = self.written()
        self.checked(dictation, check, [DECLINED, DECLINED])
        self.assertEqual(said_as(dictation, 'dictation.table_checked'),
                         [(CHECKED_SAYS, 'kind declined · state not_checked')])
        for silent, recorded in ((False, 'True'), (True, 'False')):
            with self.subTest(silent=silent):
                dictation, draft, check = self.written()
                self.beat(130 if silent else 0)
                waited = linecheck.CHECK_WAIT_SILENT_SECONDS if silent else linecheck.CHECK_WAIT_SECONDS
                dm.DictationJob.objects.filter(pk=check.pk).update(
                    created_at=timezone.now() - datetime.timedelta(seconds=waited + 5))
                self.assertEqual(labels.end_unclaimed_checks(dictation.pk), 1)
                self.assertEqual(said_as(dictation, 'dictation.table_checked'),
                                 [(CHECKED_SAYS, f'kind waited · state not_checked · recorded {recorded} · state_was queued')])


from tests.test_dictation_line_check_stage import LineCheckCase  # noqa: E402


class N5TheLinesWaitedRowIsTrueOfBothArmsTests(LineCheckCase):
    """R15-IDEN-2, R15-GATE-4 (P4): 'dictation.lines_check_waited' is written for both arms of linecheck.end_unclaimed
    - a check no dictation thread took up in time (queued) and one a thread took up and lost with its loop (running,
    past the stale sweep's bound) - so its words are true of both, and the row says which (state_was)."""

    def test_both_arms_through_the_pages_read(self):
        from studio import client_contract, console
        from studio import jobs as house_jobs
        for arm in ('queued', 'running'):
            with self.subTest(arm=arm):
                dictation = self.chosen()
                self.asked(dictation)
                job = dm.DictationJob.objects.get(dictation=dictation, kind=dm.DictationJob.CHECK_LINES)
                if arm == 'running':  # taken up by the loop's own claim, then the loop lost
                    claimed = worker.claim_next(timezone.now() - datetime.timedelta(seconds=worker.STALE_JOB_SECONDS + 60))
                    self.assertEqual(claimed.pk, job.pk)
                else:
                    dm.DictationJob.objects.filter(pk=job.pk).update(
                        created_at=timezone.now() - datetime.timedelta(hours=1))
                house_jobs.beat(name=worker.LOOP_BEAT, now=timezone.now() - datetime.timedelta(minutes=10))
                response = self.client.get(f'/api/dictations/{dictation.pk}',
                                           HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION)
                self.assertEqual(response.status_code, 200)
                job.refresh_from_db()
                self.assertEqual((job.state, job.error),
                                 (dm.DictationJob.FAILED, linecheck.WAITED if arm == 'queued' else linecheck.LOST))
                [row] = [each for each in AuditEvent.objects.filter(event='dictation.lines_check_waited')
                         if each.data.get('dictation') == str(dictation.pk)]
                self.assertEqual(row.data['state_was'], arm)
                said = console.describe(row)
                self.assertEqual((said['what'], said['details']), (WAITED_SAYS, f'state_was {arm}'))


# --- the rules' edges, each pinned (lane B's B6n: what a mutation of each rule must break) --------------------------------
class N4AReSendTheWriterDidNotSendTests(RecheckGateCase):
    def test_a_re_send_whose_outcome_says_nothing_was_sent_is_refused_never_said_sent(self):
        """The re-send reserved and marked, but the writer answered that nothing was sent (a replay with no recorded
        answer, a transport that refused before sending): its run settles not_sent - no read made - so it is recorded as
        refused, never as sent."""
        from studio.fable import client as fable_client
        dictation, draft, check = self.written()
        unsent = fable_client.Outcome(state=fable_client.NOT_SENT_STATE, sent=False, failure_kind=labels.UNAVAILABLE,
                                      error='Synthetic: nothing was sent.')
        writer, end = self.checked(dictation, check, [DECLINED, unsent])
        runs = self.runs(dictation)
        self.assertEqual([run.state for run in runs], [dm.DictationRun.FAILED, dm.DictationRun.NOT_SENT])
        made = self.the_record(draft)
        self.assertEqual((made['state'], made['kind'], made.get('resent')), (labels.NOT_CHECKED, labels.UNAVAILABLE, None))
        self.assertEqual(made.get('resend_refused'), {labels.TABLE_CHECK: {'kind': 'declined', 'run': str(runs[0].pk),
                                                                       'refused': labels.UNAVAILABLE}})
        self.assertEqual(rows_of(dictation, RESENT), [])


class N6aEdgesTests(RecheckGateCase):
    def test_control_an_unknown_outcome_alone_is_a_read_made(self):
        """The lost job's one read whose outcome is unknown (settled by an operator) may have been sent: it counts, so the
        job queued once more makes its read and, that failing, sends no third."""
        dictation, draft, check = self.lost(runs=[(dm.DictationRun.UNKNOWN, '')])
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        writer, end = self.checked(dictation, self.check_jobs(dictation)[1], [DECLINED, self.agreeing(dictation)])
        self.assertEqual(len(writer.sends), 1, 'the draft made its two reads: no re-send')


class N6bEdgesTests(RecheckGateCase):
    def lost_with_a_valid_referee_answer(self):
        dictation, draft, check = self.written()
        heard, found = self.disputed(dictation)
        writer = HookWriter(dictation, [said(heard), DECLINED, said(cs.referee_answer(found, ['A']))],
                            hooks={3: self.bound(dictation, check)})
        self.loop(writer, check)
        self.assertEqual(self.records(draft), [])
        [answered] = dm.DictationRun.objects.filter(dictation=dictation, adapter_version=labels.REFEREE_VERSION,
                                                    state=dm.DictationRun.SUCCEEDED)
        return dictation, draft, found, answered

    def the_job_queued_once_more(self, dictation, found):
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 1)
        return self.checked(dictation, self.check_jobs(dictation)[1], [said(cs.referee_answer(found, ['A'])),
                                                                       said('never asked')])

    def test_control_a_referee_answer_of_another_request_is_never_reused(self):
        dictation, draft, found, answered = self.lost_with_a_valid_referee_answer()
        dm.DictationRun.objects.filter(pk=answered.pk).update(request_sha256='7' * 64)
        writer, end = self.the_job_queued_once_more(dictation, found)
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 1), 'its own referee read, once')

    def test_control_a_referee_answer_from_another_model_is_never_reused(self):
        dictation, draft, found, answered = self.lost_with_a_valid_referee_answer()
        dm.DictationRun.objects.filter(pk=answered.pk).update(returned_model='claude-another-model')
        writer, end = self.the_job_queued_once_more(dictation, found)
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 1), 'its own referee read, once')

    def test_control_a_referee_answer_that_is_no_full_read_is_never_reused(self):
        """A referee run that succeeded but whose answer is no full read (unreadable) is no answer to reuse."""
        dictation, draft, check = self.written()
        heard, found = self.disputed(dictation)
        writer = HookWriter(dictation, [said(heard), said('A'), said('A')], hooks={3: self.bound(dictation, check)})
        self.loop(writer, check)
        self.assertEqual(self.records(draft), [])
        self.assertEqual(dm.DictationRun.objects.filter(dictation=dictation, adapter_version=labels.REFEREE_VERSION,
                                                        state=dm.DictationRun.SUCCEEDED).count(), 2)
        writer2, end = self.the_job_queued_once_more(dictation, found)
        self.assertEqual((end, len(writer2.sends)), (dm.DictationJob.SUCCEEDED, 1), 'its own referee read, once')
        made = self.the_record(draft)
        self.assertEqual([d['answer'] for d in made['disputes']], ['writer'])


class N6cEdgesTests(RecheckGateCase):
    def test_a_recorded_worst_case_below_the_least_a_read_can_reserve_reads_the_least(self):
        """A job whose recorded worst case is below the least a checker read can reserve (written in replay, which counts
        nothing, and lost with the writer live now) reads the least - never less."""
        dictation, draft, check = self.lost()
        dm.DictationJob.objects.filter(pk=check.pk).update(params={'draft': draft.pk, CHECKER_WORST: '0'})
        least = pricing.worst_case_usd(1, labels.CHECK_MAX_TOKENS, attempts=1)
        N6cTheReQueuesCeilingGateReadsTheSendsWorstCaseTests.spend_to(self, dictation,
                                                                     Decimal(3) - least + Decimal('0.00000001'))
        self.assertEqual(labels.requeue_lost_checks(now=NOW), 0)
