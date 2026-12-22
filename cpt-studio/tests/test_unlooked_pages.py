"""Release 5.1 (R51-6, SCANS-1): a page the page check never looked at may be a scan, and then nothing has read its
quotes again. So a ready line with no citation, one of whose quotes comes from such a page, waits for a person, and its
note says why, after the words it had: no check that ran, a page it could not read, a page past its last. Nothing is sent
for it. A cited line, a line on pages that were looked at, a text file and a paste are as before; a check that left pages
out is made again on a later pass, and the one that read more pages stands; and a check that could not be made or stored
is stored as not checked, so no page calls the round one coded before there was a check. Synthetic documents only; every
answer is the shared fake coder's."""
import json
from types import SimpleNamespace
from unittest import mock

from django.db import DatabaseError
from django.test import SimpleTestCase, override_settings

from studio import customer, jobs, models, pagecheck, quotecheck, state
from studio.fable import quotecheck as fq
from tests.support import coding as f
from tests.support import pdf_corpus as corpus
from tests.test_quote_check import ON, Q1, Q2, Q3, QuoteCheckCase, line, quote

Round = models.CodingRound


def not_checked(error='time'):
    return mock.patch.object(pagecheck, 'facts', return_value={'ok': False, 'error': error})


def waits(noun='code', words=pagecheck.NOTE_UNCITED):
    """The note of a line held because not every page was looked at: its own words, then why it waits."""
    return f"{words.format(noun=noun)} {pagecheck.WAITING['unlooked'].format(noun=noun)}"


def shown(round_, name, noun='code'):
    """The line's note as every surface shows it."""
    row = next(row for row in round_.codes if row['line'] == name)
    return customer.page_note(row, customer.citation_index(round_), round_.page_facts, noun)


@ON
class UnlookedTests(QuoteCheckCase):
    def test_a_check_that_did_not_run_holds_each_ready_line_with_no_citation_and_sends_nothing(self):
        lines = [line('45385', 'ready', quote(Q1, 1), quote(Q2, 2)), line('45380', 'ready', quote(Q2, 2)),
                 line('45378', 'not_supported', quote(Q3, 2)),
                 line('43239', 'needs_answer', quote(Q3, 1), question='Was a biopsy taken?')]
        for error in ('time', 'busy', 'memory', 'unreadable', 'failed'):
            with self.subTest(error=error), not_checked(error):
                self.document()
                fake = self.fake(lines, verdicts={'L2': 'disagree'})
                round_ = self.code(fake)
                self.assertEqual((round_.state, fake.roles()), (Round.DONE, ['reader', 'checker']))
                rows = self.rows(round_)
                self.assertEqual(rows['L1']['status'], 'needs_review')
                self.assertEqual(rows['L1'][quotecheck.KEY],
                                 {'v': 1, 'quotes': ['not_read', 'not_read'], 'why': 'unlooked', 'held': True})
                self.assertEqual([rows[name]['status'] for name in ('L2', 'L3', 'L4')],
                                 ['needs_review', 'not_supported', 'needs_answer'])
                for name in ('L2', 'L3', 'L4'):  # a person's already, or not a person's to approve: untouched
                    self.assertNotIn(quotecheck.KEY, rows[name])
                self.assertEqual(self.check_runs(), [])
                events = self.checked_events()
                self.assertEqual([{key: value for key, value in event.data.items() if key != 'round'}
                                  for event in events], [{'lines': 1, 'quotes': 0, 'as_written': 0, 'other_words': 0, 'not_on_page': 0,
                                   'unreadable': 0, 'not_read': 0, 'held': 1, 'reason': 'unlooked'}])
                note = shown(round_, 'L1')
                self.assertEqual((note['text'], note['reads'], note['pages']),
                                 (waits(), None, []))
                self.assertEqual(shown(round_, 'L2')['text'], pagecheck.NOTE_UNCITED.format(noun='code'))

    def test_nothing_else_of_a_held_row_changes(self):
        lines = [line('45385', 'ready', quote(Q1, 1))]
        made = {}
        for switch in ('off', 'on'):
            with override_settings(QUOTE_CHECK=switch), not_checked():
                self.document()
                made[switch] = self.rows(self.code(self.fake(lines)))['L1']
        self.assertEqual((made['off']['status'], quotecheck.KEY in made['off']), ('ready', False))
        self.assertEqual({key: value for key, value in made['on'].items() if key not in ('status', quotecheck.KEY)},
                         {key: value for key, value in made['off'].items() if key != 'status'})

    def test_a_cited_line_is_as_before(self):
        self.document(corpus.joined(corpus.typed(), corpus.typed()))
        with not_checked():
            round_ = self.code(self.fake([line('45385', 'ready', quote(Q1, 1))], cited=True))
        self.assertTrue(customer.cited(self.rows(round_)['L1'], customer.citation_index(round_)))
        self.assertEqual(self.rows(round_)['L1']['status'], 'ready')
        self.assertNotIn(quotecheck.KEY, self.rows(round_)['L1'])
        self.assertEqual(self.checked_events(), [])

    def test_a_text_file_and_a_paste_have_no_pages_and_are_as_before(self):
        text = f.encounter(self.ws, self.user, service_date='2026-10-05', insurance='medicare', title='Synthetic')
        pasted = f.encounter(self.ws, self.user, service_date='2026-10-05', insurance='medicare', title='Synthetic')
        for enc, rev in ((text, f.upload(text, self.user, data=b'Synthetic note.', filename='note.txt',
                                         media_type='text/plain')), (pasted, f.paste(pasted, self.user))):
            with self.subTest(kind=rev.kind):
                self.enc, self.rev = enc, rev
                round_ = self.code(self.fake([line('45385', 'ready', quote(Q1, None))]))
                self.assertEqual((round_.state, round_.page_facts), (Round.DONE, None))
                self.assertEqual(self.rows(round_)['L1']['status'], 'ready')
                self.assertNotIn(quotecheck.KEY, self.rows(round_)['L1'])
                self.assertEqual(shown(round_, 'L1')['text'], pagecheck.NOTE_UNCITED.format(noun='code'))

    def test_a_page_the_check_could_not_read_holds_the_lines_that_quote_it_and_no_other(self):
        data = corpus.joined(corpus.typed(), corpus.drawn(), corpus.drawn())
        raw = pagecheck.facts(data)
        self.assertTrue(raw['ok'])
        raw['page'] = [item if item['n'] != 2 else {'n': 2, 'read': False} for item in raw['page']]
        lines = [line('45385', 'ready', quote(Q1, 1)), line('45380', 'ready', quote(Q2, 2)),
                 line('45378', 'ready', quote(Q3, 3)), line('43239', 'ready', quote(Q1, 1), quote(Q2, 2)),
                 line('43235', 'ready', quote(Q3, 3), quote(Q2, 2))]
        self.document(data)
        with mock.patch.object(pagecheck, 'facts', return_value=raw):
            fake = self.fake(lines, check=f.quote_check_answering('as_written'))
            round_ = self.code(fake)
        rows = self.rows(round_)
        self.assertEqual(pagecheck.page_check(round_.page_facts)['state'], 'partly_checked')
        self.assertEqual(fake.roles(), ['reader', 'checker', 'quote_check'])
        self.assertEqual([rows[name]['status'] for name in ('L1', 'L2', 'L3', 'L4', 'L5')],
                         ['ready', 'needs_review', 'ready', 'needs_review', 'needs_review'])
        self.assertEqual([(rows[name].get(quotecheck.KEY) or {}).get('why') for name in ('L1', 'L2', 'L3', 'L4', 'L5')],
                         [None, 'unlooked', '', 'unlooked', 'unlooked'])
        self.assertEqual(sorted((event.data['reason'], event.data['lines'], event.data['held'])
                                for event in self.checked_events()), [('', 1, 0), ('unlooked', 3, 3)])
        self.assertEqual([shown(round_, name)['text'] == waits() for name in ('L1', 'L2', 'L3', 'L4', 'L5')],
                         [False, True, False, True, True])

    def test_the_note_keeps_naming_the_scanned_page_a_quote_may_come_from(self):
        # the refutation: on a file partly looked at, a quote that names no page may come from the scan the check did
        # find, or from the page it could not read. The line's own note names the scan; why it waits is said after it,
        # with the same kinds and pages, so the approval dialog and the PDF still name that page
        data = corpus.joined(corpus.typed(), corpus.drawn(), corpus.typed())
        raw = pagecheck.facts(data)
        raw['page'] = [item if item['n'] != 3 else {'n': 3, 'read': False} for item in raw['page']]
        self.document(data)
        with mock.patch.object(pagecheck, 'facts', return_value=raw):
            round_ = self.code(self.fake([line('45385', 'ready', quote(Q1, None))]))
        self.assertEqual(self.rows(round_)['L1']['status'], 'needs_review')
        plain = pagecheck.line_note(round_.page_facts, [{'text': Q1, 'page': None}], False)
        self.assertIn('page 2', plain['text'])
        note = shown(round_, 'L1')
        self.assertEqual(note, {**plain, 'text': waits(words=plain['text']), 'reads': None})
        self.assertEqual((note['pages'], pagecheck.possible(note)), ([2], True))
        self.assertEqual(pagecheck.quote_short(note, pagecheck.quote_words(round_.page_facts, note, False), None, 3),
                         pagecheck.NOTE_SHORT_POSSIBLE)

    def test_a_check_that_left_pages_out_is_made_again_and_the_fuller_one_stands(self):
        # the refutation: a busy moment left a typed file's last pages unread; the same partial record was then reused by
        # every later round, so its lines waited for good, each Retry a paid coding that could not help
        data = corpus.typed(pages=3)
        whole = pagecheck.facts(data)
        first = {**whole, 'page': whole['page'][:1], 'late': True}
        second = {**whole, 'page': whole['page'][:2], 'late': True}
        lines = [line('45385', 'ready', quote(Q1, 1)), line('45380', 'ready', quote(Q2, 2)),
                 line('45378', 'ready', quote(Q3, 3))]
        self.document(data)
        looks, seen = [second, first, {'ok': False, 'error': 'busy'}, whole], []
        for expected in (['ready', 'ready', 'needs_review'],) * 3 + (['ready'] * 3,) * 2:
            with mock.patch.object(pagecheck, 'facts', side_effect=lambda _data: seen.append(1) or looks[len(seen) - 1]):
                round_ = self.code(self.fake(lines))
            self.assertEqual([row['status'] for row in round_.codes], expected)
        self.assertEqual((round_.page_facts['checked'], len(seen)), (3, 4))  # the whole one is never made again

    def test_a_check_that_could_not_be_stored_is_stored_as_not_checked_and_holds(self):
        real, refused = jobs._update_round, []

        def once(round_, **fields):
            if 'page_facts' in fields and not refused:
                refused.append(1)
                raise DatabaseError('a refused row, quoting QUOKKA')
            return real(round_, **fields)

        self.document()
        with mock.patch.object(jobs, '_update_round', once), self.assertLogs('studio.jobs', level='ERROR') as logs:
            round_ = self.code(self.fake([line('45385', 'ready', quote(Q1, 1))]))
        self.assertNotIn('QUOKKA', '\n'.join(logs.output))
        self.assertEqual((round_.page_facts['ok'], round_.page_facts['error']), (False, 'failed'))
        self.assertEqual(pagecheck.page_check(round_.page_facts)['state'], 'not_checked')  # never CODED_BEFORE
        self.assertEqual(self.rows(round_)['L1']['status'], 'needs_review')
        self.enc.refresh_from_db()
        self.assertEqual(self.enc.state, state.NEEDS_REVIEW)  # and so the document waits in the queue

    def test_a_check_that_could_not_be_stored_at_all_holds_too(self):
        real = jobs._update_round

        def never(round_, **fields):
            if 'page_facts' in fields:
                raise DatabaseError('a refused row, quoting QUOKKA')
            return real(round_, **fields)

        self.document()
        with mock.patch.object(jobs, '_update_round', never), self.assertLogs('studio.jobs', level='ERROR') as logs:
            round_ = self.code(self.fake([line('45385', 'ready', quote(Q1, 1))]))
        self.assertNotIn('QUOKKA', '\n'.join(logs.output))
        self.assertEqual((round_.state, round_.page_facts), (Round.DONE, None))
        self.assertEqual(self.rows(round_)['L1'][quotecheck.KEY]['why'], 'unlooked')
        self.assertEqual(self.rows(round_)['L1']['status'], 'needs_review')
        self.assertEqual(shown(round_, 'L1')['text'], waits())


class LookedAtTests(SimpleTestCase):
    @ON
    def test_a_diagnosis_waits_as_a_code_does(self):
        codes = [{'line': 'L1', 'code': '45385', 'status': 'ready', 'evidence': [quote(Q1, 1)]}]
        diagnoses = [{'line': 'D1', 'code': 'K63.5', 'status': 'ready', 'evidence': [quote(Q2, 1)]},
                     {'line': 'D2', 'code': 'K57.30', 'status': 'needs_review', 'evidence': [quote(Q3, 1)]}]
        round_ = SimpleNamespace(pk='r', revision_id='v', page_facts=None)
        with mock.patch.object(quotecheck, '_reading', side_effect=AssertionError('sent')), \
                mock.patch.object(quotecheck, '_audit') as audited:
            combined, found = quotecheck.step(
                None, round_, SimpleNamespace(kind='pdf'), None, {'codes': codes, 'questions': []},
                {'diagnoses': diagnoses, 'diagnosis_reference': {}}, {})
        self.assertEqual([row['status'] for row in combined['codes'] + found['diagnoses']], ['needs_review'] * 3)
        self.assertEqual([(row.get(quotecheck.KEY) or {}).get('why') for row in combined['codes'] + found['diagnoses']],
                         ['unlooked', 'unlooked', None])
        self.assertEqual((audited.call_count, found['diagnosis_reference']), (1, {}))
        self.assertEqual([codes[0]['status'], diagnoses[0]['status']], ['ready', 'ready'])  # never changed in place

    def facts(self, pages=3, checked=3, unread=(), **values):
        page = [{**pagecheck.entry({'n': n, 'read': False}), 'kinds': []} for n in unread]
        return {'version': pagecheck.VERSION, 'pdf_sha256': None, 'ok': True, 'error': None, 'pages': pages,
                'checked': checked, 'form': {'fields': 0, 'xfa': False}, 'warnings': [], 'page': page, **values}

    def test_the_pages_a_check_looked_at(self):
        whole, one_unread, short = self.facts(), self.facts(checked=2, unread=(2,)), self.facts(pages=5, checked=3)
        failed = pagecheck.record({'ok': False, 'error': 'time'}, None)
        other = self.facts(version='cptstudio-page-check@1')
        for name, stored, pages, expected in (
                ('every page', whole, (1, 2, 3), True), ('no page named', whole, (None,), True),
                ('a page the file has not', whole, (9,), True),
                ('an unread page', one_unread, (2,), False), ('beside one looked at', one_unread, (1, 2), False),
                ('only the others', one_unread, (1, 3), True),
                ('past the last page looked at', short, (4,), False), ('the last one', short, (3,), True),
                ('no page named, one page unread', one_unread, (1, None), False),
                ('a page the file has not, one page unread', one_unread, (9,), False),
                ('no page named, not every page reached', short, (None,), False),
                ('no check', None, (1,), False), ('a check that did not run', failed, (1,), False),
                ('no check, no page named', None, (None,), False), ("another release's record", other, (1,), False)):
            with self.subTest(case=name):
                self.assertIs(pagecheck.looked_at(stored, [quote(Q1, page) for page in pages]), expected)

    def test_the_note_is_said_only_of_a_held_uncited_line(self):
        quotes = [{'text': Q1, 'page': 1}]
        for held, why, cited, expected in ((True, 'unlooked', False,
                                            f"{pagecheck.NOTE_UNCITED} {pagecheck.WAITING['unlooked']}"),
                                           (False, 'unlooked', False, pagecheck.NOTE_UNCITED),
                                           (True, 'failed', False, pagecheck.NOTE_UNCITED),
                                           (True, 'unlooked', True, None)):
            with self.subTest(held=held, why=why, cited=cited):
                for noun in pagecheck.NOUNS:
                    note = pagecheck.note(None, quotes, cited, noun, ['not_read'], why=why, held=held)
                    self.assertEqual(note and note['text'], expected and expected.format(noun=noun))
        self.assertEqual(json.loads(json.dumps(quotecheck.UNLOOKED)), 'unlooked')
        self.assertIn(fq.NOT_READ, fq.READINGS)
