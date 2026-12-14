"""D572 (the build specification 8.6, 5.2 and N1): the specialty check's two states. state.derive reads the two failure
kinds and nothing else; the session's counts, the documents list's state filter, its sort by state and the search
carry both; the state sort's cursor reads a place of one or two digits - eleven states now take places 0 to 10, and 11
is a stored state none of today's - and refuses a place beyond them or written with a leading zero (N1: a page ending
on place 10 wrote a cursor the next page could not read); the activity names the stop and the person's choices; the
contract's vocabulary is the labels, in their order. Synthetic data only."""
import json
import urllib.parse
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings

from studio import audit, bulk, customer, jobs, models, paging, state
from tests.support import coding as f
from tests.support import rounds as r

ROOT = Path(settings.BASE_DIR)
Round = models.CodingRound
LIST = '/api/encounters'
UNREADABLE = {'error': 'That part of the list could not be read. Open the list again.', 'details': {}}


def stopped_round(enc, kind=state.SPECIALTY_STOP, error='Stopped before coding: synthetic.'):
    return r.write_round(enc, state_=Round.FAILED, failure_kind=kind, error=error)


class DeriveTests(SimpleTestCase):
    def test_derive_reads_the_two_kinds_only(self):
        for round_state, kind, shown in ((Round.FAILED, state.SPECIALTY_STOP, state.OTHER_SPECIALTY),
                                         (Round.FAILED, state.SPECIALTY_NOT_CODED, state.NOT_CODED),
                                         (Round.FAILED, 'busy', state.FAILED), (Round.FAILED, '', state.FAILED),
                                         (Round.CANCELLED, state.SPECIALTY_STOP, state.STOPPED),
                                         (Round.QUEUED, state.SPECIALTY_STOP, state.PROCESSING),
                                         (Round.RUNNING, state.SPECIALTY_NOT_CODED, state.PROCESSING)):
            with self.subTest(state=round_state, kind=kind):
                self.assertEqual(state.derive(Round(state=round_state, failure_kind=kind)), shown)
        self.assertEqual((state.label(state.OTHER_SPECIALTY), state.label(state.NOT_CODED)),
                         ('Other specialty?', 'Not coded'))
        width = Round._meta.get_field('failure_kind').max_length
        self.assertTrue(len(state.SPECIALTY_STOP) <= width and len(state.SPECIALTY_NOT_CODED) <= width)
        # the labels after no_codes, so the counts read "... no_codes, other_specialty, not_coded, earlier"
        self.assertEqual(list(customer.COUNT_STATES)[-3:], [state.OTHER_SPECIALTY, state.NOT_CODED, customer.EARLIER])
        self.assertEqual(customer.STATE_ORDER[0], state.FAILED)  # "Could not finish" still sorts first
        self.assertEqual(len(customer.STATE_ORDER), 11)
        # neither joins the review queue: its partial index stays pinned to three states
        self.assertNotIn(state.OTHER_SPECIALTY, customer.QUEUE_STATES)
        self.assertNotIn(state.NOT_CODED, customer.QUEUE_STATES)

    def test_the_contract_vocabulary_equals_the_labels_in_order(self):
        contract = json.loads((ROOT / 'ops' / 'verification' / 'customer-contract.json').read_text(encoding='utf-8'))
        vocabulary = contract['vocabulary']['states']
        self.assertEqual(list(vocabulary.items()), list(customer.STATE_LABELS.items()))
        # the merge with the bulk upload: the enum is the counted states, in their order, then the bulk upload's three -
        # a batch's document before its round 1 shows one, counted with no round (tests/test_bulk_flow ContractTests,
        # ops/verification/test_contract_v2)
        self.assertEqual(contract['types']['state']['enum'], list(customer.COUNT_STATES) + list(bulk.STATES))
        self.assertEqual(list(contract['session']['keys']['counts']['keys']['states']['keys']),
                         list(customer.COUNT_STATES))
        self.assertEqual(set(contract['session']['keys']['counts']['keys']['states']['keys'].values()), {'integer'})


@override_settings(STORAGES={**settings.STORAGES,
                             'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class ListTests(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.member = self.client_for(self.reviewer)

    def get(self, **query):
        return self.member.get(f'{LIST}?{urllib.parse.urlencode(query)}')

    def test_counts_filter_sort_and_search_carry_both_states(self):
        waiting = self.encounter(title='Synthetic waiting note')
        stopped_round(waiting)
        chosen = self.encounter(title='Synthetic chosen note')
        stopped_round(chosen, state.SPECIALTY_NOT_CODED, 'Not coded: synthetic.')
        failed = self.encounter(title='Synthetic busy note')
        r.write_round(failed, state_=Round.FAILED, failure_kind='busy', error=jobs.FAILURE_TEXT['busy'])
        counts = self.member.get('/api/session').json()['counts']['states']
        self.assertEqual((counts[state.OTHER_SPECIALTY], counts[state.NOT_CODED], counts[state.FAILED]), (1, 1, 1))
        for name, enc in ((state.OTHER_SPECIALTY, waiting), (state.NOT_CODED, chosen), (state.FAILED, failed)):
            with self.subTest(state=name):
                rows = self.get(list='documents', state=name).json()['encounters']
                self.assertEqual([(row['id'], row['state'], row['state_label']) for row in rows],
                                 [(str(enc.pk), name, customer.STATE_LABELS[name])])
        ordered = [row['state'] for row in self.get(list='documents', sort='state').json()['encounters']]
        self.assertEqual(ordered, [state.FAILED, state.NOT_CODED, state.OTHER_SPECIALTY])  # by the label shown
        self.assertEqual([row['state'] for row in self.get(list='documents', sort='-state').json()['encounters']],
                         list(reversed(ordered)))
        queue = self.get(list='queue').json()['encounters']
        self.assertEqual(queue, [])  # neither waits in the review queue
        for words, enc in (('Other specialty', waiting), ('Not coded', chosen)):
            with self.subTest(search=words):
                found = self.member.post('/api/encounters/search', data=json.dumps({'text': words}),
                                         content_type='application/json').json()['encounters']
                self.assertEqual([row['id'] for row in found], [str(enc.pk)])

    def test_the_state_sorts_cursor_reads_two_digits_and_refuses_beyond_the_range(self):
        for index in range(3):
            r.write_round(self.encounter(title=f'Synthetic failed note {index}'), state_=Round.FAILED,
                          failure_kind='busy', error=jobs.FAILURE_TEXT['busy'])
        stopped = []
        for index in range(52):
            enc = self.encounter(title=f'Synthetic stopped note {index}')
            r.write_round(enc, state_=Round.CANCELLED)
            stopped.append(enc)
        first = self.get(list='documents', sort='state').json()
        self.assertEqual(len(first['encounters']), customer.LIST_PAGE_ROWS)
        sort, place, rest = first['next'].split('~', 2)
        self.assertEqual((sort, place), ('state', str(customer.STATE_ORDER.index(state.STOPPED))))
        self.assertEqual(place, '10')  # the place N1 could not read
        second = self.get(list='documents', sort='state', before=first['next'])
        self.assertEqual(second.status_code, 200, second.content)
        shown = [row['id'] for row in first['encounters']] + [row['id'] for row in second.json()['encounters']]
        self.assertEqual(len(shown), len(set(shown)))  # no row twice
        self.assertEqual(len(shown), 55)  # and none skipped
        self.assertIsNone(second.json()['next'])
        beyond = len(customer.STATE_ORDER)  # the unknown state's place: readable, nothing after it
        self.assertEqual(self.get(list='documents', sort='state', before=f'state~{beyond}~{rest}').status_code, 200)
        for cursor in (f'state~{beyond + 1}~{rest}', f'state~05~{rest}', f'state~100~{rest}', f'state~-1~{rest}',
                       f'state~1 ~{rest}', f'state~٣~{rest}'):
            with self.subTest(cursor=cursor[:10]):
                answer = self.get(list='documents', sort='state', before=cursor)
                self.assertEqual((answer.status_code, answer.json()), (400, UNREADABLE))
        # read alone, for each place the sort writes and each it refuses
        moment, pk = paging.parse(rest)
        for written, read in (('0', 0), ('9', 9), ('10', 10), ('11', 11), ('12', None), ('01', None), ('011', None)):
            with self.subTest(place=written):
                found = customer.read_sorted_cursor('state', f'state~{written}~{rest}')
                self.assertEqual(found[0] if found else None, read)


class ActivityTests(r.CustomerCase, TestCase):
    def test_activity_sentences(self):
        enc = self.encounter()
        round_ = stopped_round(enc)
        audit.record(self.ws, 'coding.round_failed', encounter=enc, round=str(round_.pk), failure_kind=state.SPECIALTY_STOP)
        audit.record(self.ws, 'specialty.code_it', encounter=enc, actor=self.reviewer, round=str(round_.pk))
        audit.record(self.ws, 'specialty.not_coded', encounter=enc, actor=self.reviewer, round=str(round_.pk))
        busy = self.encounter()
        failed_round = r.write_round(busy, state_=Round.FAILED, failure_kind='busy')
        audit.record(self.ws, 'coding.round_failed', encounter=busy, round=str(failed_round.pk), failure_kind='busy')
        # an operator's act and a check's own events are never the practice's activity
        audit.record(self.ws, 'specialty.checked', encounter=enc, round=str(round_.pk), outcome='other')
        texts = [item['text'] for item in customer.activity_json(enc)]
        self.assertEqual(texts[-3:], ['Coding review 1 was stopped by the specialty check before coding.',
                                      f'{self.reviewer.label()} chose Code it.',
                                      f"{self.reviewer.label()} chose Don't code it."])
        self.assertEqual([item['text'] for item in customer.activity_json(busy)][-1],
                         'Coding review 1 could not finish.')
        outsider = f.user('platform-operator')
        audit.record(self.ws, 'specialty.code_it', encounter=enc, actor=outsider, round=str(round_.pk))
        self.assertEqual(customer.activity_json(enc)[-1]['text'], f'{customer.OPERATOR} chose Code it.')
        self.assertFalse(any('checked' in text for text in texts))
        self.assertIn('specialty.code_it', customer.ACTIVITY_EVENTS)
        self.assertNotIn('specialty.checked', customer.ACTIVITY_EVENTS)
