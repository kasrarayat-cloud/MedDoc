"""What Dictation costs, on the operator's Spending page: the speech and the agents apart, each practice since the start,
and one dictation's cost and, apart from it, one visit's recorded whole, from the sends' own recorded costs
(dictation.jobs.sent_record), kept when a dictation is deleted. Synthetic data only."""
from __future__ import annotations

import re

from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from dictation import jobs, sweeps
from dictation import models as dm
from studio import console, models, record_bundle
from tests import dictation_support as ds
from tests.test_r4_console import ConsoleCase, live_when_read_with_semicolons, text

Run = dm.DictationRun
NOTHING = 'Nothing has been sent for a dictation yet.'


def cents(number) -> int:
    return number * jobs.UNITS_PER_USD // 100


class DictationSpendingTests(ConsoleCase):
    def dictation(self, workspace=None, make=ds.dictation):
        return make(ds.reviewer(workspace or ds.practice())[1], typed={**ds.TYPED, 'patient': 'Synthetic Spoken'})

    def sent(self, dictation, purpose, cost=None, *, days=0, **fields):
        """One send of ``dictation``, ``cost`` cents (None: not known, at most 50 cents), made ``days`` ago."""
        known = {'state': Run.SUCCEEDED, 'cost_units': cents(cost)} if cost is not None else {'state': Run.UNKNOWN}
        run = Run.objects.create(**{'dictation': dictation, 'purpose': purpose, 'account': jobs.ACCOUNT_OF[purpose],
                                    'sent': True, 'request_sha256': '0' * 64, 'worst_case_units': cents(50), **known,
                                    **fields})
        moment = timezone.now() - timezone.timedelta(days=days)
        Run.objects.filter(pk=run.pk).update(created_at=moment, started_at=moment)
        return run

    def rows(self, range_='30d') -> list:
        return [(row['label'], row['workspace'], row['dictations'], row['runs'], row['cost_text'], row['unpriced'],
                 row['worst_text']) for row in console.spending(range_=range_)['dictation']['rows']]

    def test_the_page_says_so_while_nothing_was_sent(self):
        self.sent(self.dictation(), Run.WRITE_NOTE, 9, sent=False)  # a fake's or a replay's: nothing was sent
        self.sent(self.dictation(), Run.TRANSCRIBE, state=Run.NOT_SENT, sent=False)
        self.sent(self.dictation(), Run.WRITE_NOTE, state=Run.SENDING, sent=False)
        self.sent(self.dictation(), Run.CHECK_NOTE, state=Run.UNKNOWN, sent=False)
        self.assertEqual(self.rows(), [])
        body = text(self.ops.get('/ops/spending'))
        self.assertIn(NOTHING, body)
        self.assertNotIn('Dictation.', self.ops.get('/ops/spending/export.csv').content.decode())

    def test_speech_and_agents_are_counted_apart_and_each_practice_once(self):
        busy, quiet = ds.practice('Synthetic busy practice'), ds.practice('Synthetic quiet practice')
        first, second, third = self.dictation(busy), self.dictation(busy), self.dictation(quiet)
        for made, speech, written, checked in ((first, 2, 6, 3), (second, 1, 4, 2), (third, 1, 1, 1)):
            self.sent(made, Run.TRANSCRIBE, speech)
            self.sent(made, Run.WRITE_NOTE, written)
            self.sent(made, Run.CHECK_NOTE, checked)
        self.sent(first, Run.FIX_NOTE, state=Run.FAILED, http_status=529, usage={})  # refused by the vendor: no charge
        self.assertEqual(self.rows(), [
            ('30 days: speech to words', '', 3, 3, '0.04', 0, '0.00'),
            ('30 days: the AI agents', '', 3, 7, '0.17', 0, '0.00'),
            ('30 days: both', '', 3, 10, '0.21', 0, '0.00'),
            ('Since the start', 'Synthetic busy practice', 2, 7, '0.18', 0, '0.00'),
            ('Since the start', 'Synthetic quiet practice', 1, 3, '0.03', 0, '0.00')])
        figures = console.spending()
        self.assertEqual(figures['dictation']['each'], {'count': 3, 'low': '0.03', 'high': '0.11', 'median': '0.07'})
        self.assertEqual((figures['total']['runs'], figures['workspaces']), (0, []), "none of it is in the coding's figures")
        body = text(self.ops.get('/ops/spending'))
        self.assertNotIn(NOTHING, body)
        self.assertIn('<td>30 days: speech to words</td><td class="num">3</td><td class="num">3</td>', body)
        self.assertIn('<td>Since the start: Synthetic busy practice</td><td class="num">2</td><td class="num">7</td>', body)
        self.assertIn('One dictation, over the same days: $0.03 at the lowest, $0.07 in the middle, $0.11 at the highest.', body)

    def test_a_send_of_unknown_cost_is_said_and_leaves_its_dictation_out_of_the_middle(self):
        practice = ds.practice('Synthetic practice')
        whole, open_ = self.dictation(practice), self.dictation(practice)
        self.sent(whole, Run.WRITE_NOTE, 8)
        self.sent(open_, Run.WRITE_NOTE, 90)
        self.sent(open_, Run.CHECK_NOTE)
        figures = console.spending()['dictation']
        self.assertEqual((figures['each'], figures['left_out']),
                         ({'count': 1, 'low': '0.08', 'high': '0.08', 'median': '0.08'}, 1))
        self.assertEqual(self.rows()[1], ('30 days: the AI agents', '', 2, 3, '0.98', 1, '0.50'))
        body = text(self.ops.get('/ops/spending'))
        self.assertIn('<span class="flag warn">1, up to $0.50 more</span>', body)
        self.assertIn('; 1 with a send of unknown cost left out.', body)

    def test_the_range_bounds_the_first_rows_and_each_practice_stays_since_the_start(self):
        made = self.dictation(ds.practice('Synthetic practice'))
        self.sent(made, Run.TRANSCRIBE, 5, days=45)
        self.sent(made, Run.WRITE_NOTE, 7, days=3)
        self.assertEqual([row[3:5] for row in self.rows('7d')], [(0, '0.00'), (1, '0.07'), (1, '0.07'), (2, '0.12')])
        self.assertEqual([row[3:5] for row in self.rows('90d')], [(1, '0.05'), (1, '0.07'), (2, '0.12'), (2, '0.12')])
        self.assertEqual([row[0] for row in self.rows('all')], ['Since the start: speech to words',
                         'Since the start: the AI agents', 'Since the start: both', 'Since the start'])
        Run.objects.filter(purpose=Run.WRITE_NOTE).update(created_at=timezone.now() - timezone.timedelta(days=8))
        self.assertEqual([row[3] for row in self.rows('7d')], [0, 1, 1, 2], 'the day it was sent, not the day it was asked for')
        Run.objects.filter(purpose=Run.WRITE_NOTE).update(created_at=timezone.now() - timezone.timedelta(days=40),
                                                          started_at=timezone.now() - timezone.timedelta(days=40))
        self.assertEqual([row[3] for row in self.rows('7d')], [0, 0, 0, 2], 'the practice stays though the range is empty')
        self.assertEqual(console.spending(range_='7d')['dictation']['each'], {'count': 0})

    def test_the_file_holds_the_same_rows_and_a_practice_s_name_is_inert_in_it(self):
        made = self.dictation(ds.practice('=1+1 practice'))
        self.sent(made, Run.WRITE_NOTE, 7)
        body = self.ops.get('/ops/spending/export.csv?range=7d').content.decode()
        self.assertEqual([line for line in body.split('\r\n') if line.startswith('Dictation.')], [
            'Dictation. 7 days: speech to words,,,,0,0.00,0,0.00', 'Dictation. 7 days: the AI agents,,,,1,0.07,0,0.00',
            'Dictation. 7 days: both,,,,1,0.07,0,0.00', "Dictation. Since the start,,'=1+1 practice,,1,0.07,0,0.00"])
        self.assertEqual(live_when_read_with_semicolons(body), [])

    def deleted(self, dictation, how):
        """``dictation`` deleted as the app deletes it: discarded by its doctor, or unsigned past its window (``how``)."""
        if how == 'discarded':
            with override_settings(DICTATION='on'):
                answer = ds.doctor_client(dictation.author).post(f'/api/dictations/{dictation.pk}/discard')
            self.assertEqual(answer.status_code, 200, answer.content[:200])
        else:
            dm.Dictation.objects.filter(pk=dictation.pk).update(last_change_at=timezone.now() - timezone.timedelta(days=31))
            self.assertEqual(sweeps.run(timezone.now())['expired'], 1)
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())

    def everything(self) -> dict:
        """All the page and its file show of Dictation, over every range."""
        shown = {}
        for range_, _days in console.RANGES:
            figures = console.spending(range_=range_)['dictation']
            lines = self.ops.get(f'/ops/spending/export.csv?range={range_}').content.decode().split('\r\n')
            shown[range_] = (self.rows(range_), figures['each'], figures['left_out'], figures['visits'],
                             [line for line in lines if line.startswith('Dictation.')])
        return shown

    def test_what_a_deleted_dictation_cost_stays_on_the_page_to_the_day_and_the_cent(self):
        for how in ('discarded', 'expired'):
            with self.subTest(how=how):
                practice = ds.practice(f'Synthetic practice, {how}')
                kept, gone = self.dictation(practice), self.dictation(practice)
                self.sent(kept, Run.WRITE_NOTE, 7)
                self.sent(gone, Run.TRANSCRIBE, 5, days=45)
                self.sent(gone, Run.WRITE_NOTE, 9, days=3)
                self.sent(gone, Run.CHECK_NOTE, days=3)  # its outcome is not known: up to 50 cents
                self.sent(gone, Run.FIX_NOTE, state=Run.FAILED, http_status=529, usage={}, days=3)  # no charge
                self.sent(gone, Run.CHECK_NOTE, 4, sent=False)  # a replay's: never counted
                before = self.everything()
                self.assertIn(('Since the start', practice.name, 2, 5, '0.21', 1, '0.50'), self.rows())
                self.deleted(gone, how)
                self.assertEqual(self.everything(), before)
                row = models.AuditEvent.objects.get(event=f'dictation.{how}', workspace=practice)
                self.assertEqual([[what, units, known] for what, _day, units, known in row.data['sends']], [
                    ['speech', cents(5), True], ['agents', cents(9), True], ['agents', cents(50), False],
                    ['agents', 0, True]])

    def test_a_deleted_dictation_whose_runs_stay_for_a_hold_is_counted_once_then_and_once_after(self):
        practice = ds.practice('Synthetic held practice')
        gone = self.dictation(practice)
        self.sent(gone, Run.TRANSCRIBE, 2)
        refused = self.sent(gone, Run.WRITE_NOTE, state=Run.FAILED, http_status=401, usage={})
        hold = dm.DictationHold.objects.create(account=Run.ANTHROPIC, reason='auth', http_status=401, run=refused)
        before = self.everything()
        self.deleted(gone, 'discarded')
        self.assertEqual(self.everything(), before)
        self.assertEqual(models.AuditEvent.objects.get(event='dictation.discarded').data['sends'], [])
        dm.DictationHoldRelease.objects.create(hold=hold, released_by=ds.OPERATOR, note='synthetic release')
        self.deleted(dm.Dictation.objects.get(runs=refused), 'expired')
        self.assertFalse(Run.objects.exists())
        self.assertEqual(self.everything(), before)

    def test_a_visit_has_a_figure_of_its_own_before_and_after_it_is_deleted(self):
        practice = ds.practice('Synthetic practice')
        dictations = [self.dictation(practice) for _ in range(2)]
        visits = [self.dictation(practice, ds.visit) for _ in range(4)]
        for made, speech, agents in zip((*dictations, *visits), (1, 1, 7, 7, 7, 7), (5, 7, 90, 60, 70, 40)):
            self.sent(made, Run.TRANSCRIBE, speech)
            self.sent(made, Run.WRITE_NOTE, agents)
        self.sent(visits[3], Run.CHECK_NOTE)  # its outcome is not known
        before = self.everything()
        figures = console.spending()['dictation']
        self.assertEqual((figures['each'], figures['left_out']),
                         ({'count': 2, 'low': '0.06', 'high': '0.08', 'median': '0.07'}, 0))
        self.assertEqual(figures['visits'], {'left_out': 1, 'each': {'count': 3, 'low': '0.67', 'high': '0.97',
                                                                    'median': '0.77'}})
        self.assertIn(('30 days: both', '', 6, 13, '3.02', 1, '0.50'), self.rows())
        self.assertIn('One dictation, over the same days: $0.06 at the lowest, $0.07 in the middle, $0.08 at the '
                      'highest.</p>\n  <p class="muted">One visit recorded whole, over the same days: $0.67 at the '
                      'lowest, $0.77 in the middle, $0.97 at the highest; 1 with a send of unknown cost left out.</p>',
                      text(self.ops.get('/ops/spending')))
        for made, how in ((visits[0], 'discarded'), (visits[1], 'expired'), (visits[3], 'discarded'),
                          (dictations[0], 'discarded')):
            self.deleted(made, how)
            told = models.AuditEvent.objects.get(event=f'dictation.{how}', data__dictation=str(made.pk)).data
            self.assertEqual(told.get('recorded_as'), 'visit' if made in visits else None)
            self.assertEqual(self.everything(), before)

    def test_a_deleted_visit_whose_runs_stay_for_a_hold_is_a_visit_all_the_while(self):
        gone = self.dictation(make=ds.visit)
        self.sent(gone, Run.TRANSCRIBE, 7)
        refused = self.sent(gone, Run.WRITE_NOTE, state=Run.FAILED, http_status=401, usage={})
        hold = dm.DictationHold.objects.create(account=Run.ANTHROPIC, reason='auth', http_status=401, run=refused)
        before = self.everything()
        self.assertEqual(console.spending()['dictation']['visits']['each']['count'], 1)
        self.deleted(gone, 'discarded')
        self.assertEqual(self.everything(), before)
        dm.DictationHoldRelease.objects.create(hold=hold, released_by=ds.OPERATOR, note='synthetic release')
        self.deleted(dm.Dictation.objects.get(runs=refused), 'expired')
        self.assertFalse(Run.objects.exists())
        self.assertEqual(self.everything(), before)

    def test_a_visit_discarded_while_a_send_of_it_is_out_is_counted_once_all_the_while(self):
        gone = self.dictation(make=ds.visit)
        self.sent(gone, Run.TRANSCRIBE, 7)
        out = self.sent(gone, Run.WRITE_NOTE, state=Run.SENDING)
        before = self.everything()
        self.assertEqual(console.spending()['dictation']['visits'], {'left_out': 1, 'each': {'count': 0}})
        self.deleted(gone, 'discarded')
        self.assertEqual(self.everything(), before)
        jobs.settle(out, jobs.Outcome(state=Run.SUCCEEDED, sent=True, http_status=200, cost_units=cents(40)))
        ended = self.everything()
        self.assertEqual(console.spending()['dictation']['visits'], {'left_out': 0, 'each': {
            'count': 1, 'low': '0.47', 'high': '0.47', 'median': '0.47'}})
        reading = console._dictation_sends()
        read = [next(reading), next(reading)]
        self.assertEqual(sweeps.run(timezone.now())['expired'], 1)
        self.assertEqual([*read, *reading], read, 'it went between the two reads')
        self.assertFalse(Run.objects.exists())
        self.assertEqual(self.everything(), ended)

    def test_only_a_visit_is_named_in_the_trail_the_console_shows(self):
        for event in ('dictation.started', 'dictation.discarded', 'dictation.expired'):
            self.assertEqual(console.EVENT_DETAIL_KEYS[event], ('recorded_as',))
        practice = ds.practice('Synthetic practice')
        for make in (ds.dictation, ds.visit):
            self.deleted(self.dictation(practice, make), 'discarded')
        body = text(self.ops.get('/ops/activity'))
        self.assertEqual((body.count('dictation.discarded'), body.count('recorded_as'), body.count('recorded_as visit')),
                         (2, 1, 1))

    def test_a_dictation_discarded_between_the_two_reads_is_counted_once(self):
        gone = self.dictation(ds.practice('Synthetic practice'))
        self.sent(gone, Run.TRANSCRIBE, 2)
        self.sent(gone, Run.WRITE_NOTE, 9)
        reading = console._dictation_sends()
        read = [next(reading), next(reading)]
        self.deleted(gone, 'discarded')
        self.assertEqual([*read, *reading], read)
        self.assertEqual(len(list(console._dictation_sends())), 2, 'and from its audit row the next time')

    def test_the_practice_s_own_export_never_says_what_its_sends_cost(self):
        practice = ds.practice('Synthetic practice')
        for how in ('discarded', 'expired'):
            made = self.dictation(practice)
            self.sent(made, Run.WRITE_NOTE, 9)
            self.deleted(made, how)
        trail = {row['event']: row['data'] for row in record_bundle._audit_trail(practice)}
        self.assertEqual(set(trail['dictation.discarded']), {'dictation'})
        self.assertEqual(set(trail['dictation.expired']), {'dictation', 'rows', 'vendor_copies_queued'})

    def test_two_questions_whatever_the_number_of_sends_and_no_word_of_a_dictation_in_them(self):
        for number in range(4):
            made = self.dictation(ds.practice(f'Synthetic practice {number}'))
            self.sent(made, Run.TRANSCRIBE, 1)
            self.sent(made, Run.WRITE_NOTE, 1)
        self.deleted(made, 'discarded')
        with CaptureQueriesContext(connection) as asked:
            console.dictation_spending(None, 'Since the start')
        self.assertEqual(len(asked.captured_queries), 2)
        columns = set(re.findall(r'"(dictation_[a-z]+)"\."([a-z_]+)"', asked.captured_queries[0]['sql'].split(' FROM ')[0]))
        self.assertEqual({column for table, column in columns if table == 'dictation_dictation'},
                         {'id', 'client_key', 'workspace_id', 'state', 'recorded_as'})
        for path in ('/ops/spending', '/ops/spending/export.csv'):
            self.assertNotIn('Synthetic Spoken', self.ops.get(path).content.decode())
