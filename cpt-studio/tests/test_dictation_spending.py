"""What Dictation costs, on the operator's Spending page: the speech and the agents apart, each practice since the start,
and one dictation's cost, from the sends' own recorded costs (dictation.jobs.run_spend). Synthetic data only."""
from __future__ import annotations

import re

from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from dictation import jobs
from dictation import models as dm
from studio import console
from tests import dictation_support as ds
from tests.test_r4_console import ConsoleCase, live_when_read_with_semicolons, text

Run = dm.DictationRun
NOTHING = 'Nothing has been sent for a dictation yet.'


def cents(number) -> int:
    return number * jobs.UNITS_PER_USD // 100


class DictationSpendingTests(ConsoleCase):
    def dictation(self, workspace=None):
        return ds.dictation(ds.reviewer(workspace or ds.practice())[1], typed={**ds.TYPED, 'patient': 'Synthetic Spoken'})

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

    def test_one_question_whatever_the_number_of_sends_and_no_word_of_a_dictation_in_it(self):
        for number in range(4):
            made = self.dictation(ds.practice(f'Synthetic practice {number}'))
            self.sent(made, Run.TRANSCRIBE, 1)
            self.sent(made, Run.WRITE_NOTE, 1)
        with CaptureQueriesContext(connection) as asked:
            console.dictation_spending(None, 'Since the start')
        self.assertEqual(len(asked.captured_queries), 1)
        columns = set(re.findall(r'"(dictation_[a-z]+)"\."([a-z_]+)"', asked.captured_queries[0]['sql'].split(' FROM ')[0]))
        self.assertEqual({column for table, column in columns if table == 'dictation_dictation'}, {'id', 'workspace_id'})
        for path in ('/ops/spending', '/ops/spending/export.csv'):
            self.assertNotIn('Synthetic Spoken', self.ops.get(path).content.decode())
