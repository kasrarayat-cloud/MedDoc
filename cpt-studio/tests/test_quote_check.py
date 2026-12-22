"""Release 4.7 (R47-1 to R47-5, R47-7, R47-9; the build plan's 3.1 and 3.4-3.10, and 8): the quote check in the coding
stage (studio.quotecheck, through the shipped path studio.jobs._code). Off by default: nothing sent, every request and
done write as before. On: one request a pass, after the coder's two, for the lines whose quotes come only from pages with
no text layer (studio.pagecheck.reads_again, the one predicate); each such line keeps its reading (page_reading) in its
stored row, and a ready line whose quotes were not every one read on its page - a refused, failed, unknown, unread or
capped reading included - moves to needs_review, nothing else of any row changing; the round is written done whatever
ends the check. Its run is its own purpose, outside the coder's ceiling, reused for the very same request and never sent
again when it may have been billed. Synthetic documents only (tests/support/pdf_corpus.py); no real AI call: every
answer is the shared fake coder's."""
import json
import tempfile
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from studio import customer, decisions, jobs, models, pagecheck, quotecheck, state
from studio.fable import DECLINED, FAILED, TOO_LONG, UNAVAILABLE
from studio.fable import client as fable_client
from studio.fable import conversion
from studio.fable import quotecheck as fq
from tests.support import coding as f
from tests.support import pdf_corpus as corpus
from tests.support import rounds as r

Round, Run = models.CodingRound, models.ProviderRun
ON = override_settings(QUOTE_CHECK='on')
Q1, Q2, Q3 = 'Polyp removed by cold snare from the sigmoid colon.', 'No bleeding at the end.', 'Biopsies were taken.'


def quote(text, page):
    return {'quote': text, 'page': page}


def line(code, status='ready', *evidence, question=None):
    """A reader's code line with its own evidence quotes (the coding review's words and pages)."""
    return {**f.code(code, status, question=question), 'evidence': list(evidence)}


def plain_reader(result):
    """A reader answer with one section per code and no citation: every quote is the coding review's own."""
    blocks = [f.text_block('I read the whole note.\n')]
    for number, item in enumerate(result.get('codes', []), start=1):
        blocks += [f.text_block(f"\nLINE L{number} {item['code']}\n"), f.text_block('The note says so.')]
    return f.message(blocks + [f.text_block(f.fenced(result))])


def plain_checker(result):
    blocks = [f.text_block('I read the whole note first.\n')]
    for item in result.get('reviews', []):
        blocks += [f.text_block(f"\nREVIEW {item['line']} {item['code']}\n"), f.text_block('It is documented.')]
    return f.message(blocks + [f.text_block(f.fenced(result))])


def agree(lines, *, verdicts=None):
    verdicts = verdicts or {}
    return f.checker_result([f.review(item['code'], verdicts.get(f'L{number}', 'agree'), line=f'L{number}',
                                      status=item['status'] if item['status'] != 'needs_answer' else 'needs_answer')
                             for number, item in enumerate(lines, start=1)])


def outcome(state_, kind, *, sent=True, status=None):
    return fable_client.Outcome(state=state_, sent=sent, failure_kind=kind, http_status=status, error='synthetic')


class QuoteCheckCase(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.originals = tempfile.TemporaryDirectory()
        cls.override = override_settings(ORIGINALS_DIR=Path(cls.originals.name))
        cls.override.enable()
        cls.drawn = corpus.joined(corpus.drawn(), corpus.drawn())  # two pages whose words are drawn shapes
        cls.mixed = corpus.joined(corpus.typed(), corpus.drawn())  # page 1 typed, page 2 drawn

    @classmethod
    def tearDownClass(cls):
        cls.override.disable()
        cls.originals.cleanup()
        super().tearDownClass()

    def setUp(self):
        self.ws = f.workspace()
        self.user = f.member(self.ws)

    def document(self, data=None, **values):
        self.enc = f.encounter(self.ws, self.user, service_date=values.get('service_date', '2026-10-05'),
                               insurance=values.get('insurance', 'medicare'), title=values.get('title', 'Synthetic'))
        self.rev = f.upload(self.enc, self.user, data=self.drawn if data is None else data,
                            filename=values.get('filename', 'synthetic-note.pdf'))
        return self.rev

    def fake(self, lines, *, check=None, verdicts=None, cited=False, coder=f.FakeCoder, **kwargs):
        reader = f.reader_result(lines)
        made = f.reader_message if cited else plain_reader
        checked = f.checker_message if cited else plain_checker
        return coder(reader=f.succeeded(made(reader)), checker=kwargs.pop('checker', None)
                     or f.succeeded(checked(agree(lines, verdicts=verdicts))), quote_check=check, **kwargs)

    def code(self, fake, trigger=Round.UPLOAD, *, start=True):
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            if start:
                jobs.start_round(self.enc, self.rev, trigger, self.user)
            job = jobs.claim_next()
            jobs.run_job(job)
        round_ = jobs.latest_round(self.enc)
        round_.refresh_from_db()
        return round_

    def rows(self, round_):
        return {row['line']: row for row in round_.codes}

    def check_runs(self, enc=None):
        return list(Run.objects.filter(encounter=enc or self.enc, purpose=fq.PURPOSE).order_by('created_at', 'pk'))

    def checked_events(self, enc=None):
        return list(models.AuditEvent.objects.filter(encounter=enc or self.enc, event=quotecheck.EVENT)
                    .order_by('created_at', 'pk'))

    def assertHeldUnread(self, round_, why, lines=('L1',)):
        self.assertEqual(round_.state, Round.DONE)
        rows = self.rows(round_)
        for name in lines:
            with self.subTest(line=name, why=why):
                reading = rows[name][quotecheck.KEY]
                self.assertEqual(reading['why'], why)
                self.assertTrue(all(answer == fq.NOT_READ for answer in reading['quotes'] if answer is not None))
                self.assertEqual((rows[name]['status'], reading['held']), ('needs_review', True))


class SwitchTests(QuoteCheckCase):
    def test_off_by_default_nothing_is_sent_and_nothing_written(self):
        self.assertEqual(settings.QUOTE_CHECK, 'off')
        self.assertEqual(settings.QUOTE_CHECK_MODES, quotecheck.MODES)
        self.document()
        round_ = self.code(self.fake([line('45385', 'ready', quote(Q1, 1))]))  # no quote_check answer: never sent
        self.assertEqual(round_.state, Round.DONE)
        self.assertNotIn(quotecheck.KEY, self.rows(round_)['L1'])
        self.assertEqual(self.rows(round_)['L1']['status'], 'ready')
        self.assertEqual(self.check_runs(), [])
        self.assertEqual(self.checked_events(), [])

    @override_settings(QUOTE_CHECK='maybe')
    def test_a_value_outside_the_switch_is_refused(self):
        with self.assertRaises(ImproperlyConfigured):
            quotecheck.mode()

    def test_the_decidable_statuses_are_decisions(self):
        self.assertEqual(quotecheck.DECIDABLE, decisions.DECIDABLE)

    def test_with_no_line_in_the_check_every_request_and_done_write_is_as_before(self):
        # the differential: the switch off, and on over a round with no line in the check (lines cited on typed pages;
        # lines cited on page 1, typed, and on page 2, drawn - a citation release 5.1 leaves out; and uncited lines on a
        # typed page): the coder's requests and counts, and the done write, are the same
        made = {}
        typed = corpus.joined(corpus.typed(), corpus.typed())
        for name, data, cited, page in (('cited', typed, True, 1), ('cited, a page left out', self.mixed, True, 1),
                                        ('typed page', self.mixed, False, 1)):
            for switch in ('off', 'on'):
                with self.subTest(case=name, switch=switch), override_settings(QUOTE_CHECK=switch):
                    self.document(data)
                    fake = self.fake([line('45385', 'ready', quote(Q1, page)), line('45380', 'ready', quote(Q2, page))],
                                     cited=cited)
                    round_ = self.code(fake)
                    self.assertEqual(fake.roles(), ['reader', 'checker'])
                    made[(name, switch)] = (
                        [(fable_client.canonical(request.params), request.sha256) for _, request in fake.calls],
                        [fable_client.canonical(fable_client.count_params(request)) for request in fake.counts],
                        json.dumps([round_.codes, round_.diagnoses, round_.citations, round_.questions,
                                    round_.problems, round_.state], sort_keys=True, default=str))
            self.assertEqual(made[(name, 'off')][2], made[(name, 'on')][2])
            self.assertEqual(len(made[(name, 'off')][1]), 2)
        self.assertEqual(self.check_runs(), [])


@ON
class ReadingTests(QuoteCheckCase):
    def test_every_quote_on_its_page_holds_nothing_and_keeps_each_reading(self):
        self.document()
        lines = [line('45385', 'ready', quote(Q1, 1)), line('45380', 'ready', quote(Q2, 2), quote(Q3, 2))]
        fake = self.fake(lines, check=f.quote_check_answering('as_written', {Q3: 'other_words'}))
        round_ = self.code(fake)
        self.assertEqual((round_.state, fake.roles()), (Round.DONE, ['reader', 'checker', 'quote_check']))
        self.assertEqual(len(fake.counts), 3)  # the check's own free count, after the coder's two
        rows = self.rows(round_)
        self.assertEqual(rows['L1'][quotecheck.KEY], {'v': 1, 'quotes': ['as_written'], 'why': '', 'held': False})
        self.assertEqual(rows['L2'][quotecheck.KEY], {'v': 1, 'quotes': ['as_written', 'other_words'], 'why': '',
                                                     'held': False})
        self.assertEqual([rows[name]['status'] for name in ('L1', 'L2')], ['ready', 'ready'])  # in other words: on it
        runs = self.check_runs()
        self.assertEqual([(run.state, run.purpose, run.scope['round']) for run in runs],
                         [(Run.SUCCEEDED, 'quote_check', str(round_.pk))])
        self.assertNotIn('quote_check', jobs.PURPOSES)
        events = self.checked_events()
        self.assertEqual(len(events), 1)
        self.assertEqual({key: value for key, value in events[0].data.items() if key != 'round'},
                         {'lines': 2, 'quotes': 3, 'as_written': 2, 'other_words': 1, 'not_on_page': 0,
                          'unreadable': 0, 'not_read': 0, 'held': 0, 'reason': ''})
        self.assertEqual(events[0].data['round'], str(round_.pk))

    def test_a_quote_not_on_its_page_holds_its_ready_line_and_nothing_else(self):
        lines = [line('45385', 'ready', quote(Q1, 1)), line('45380', 'ready', quote(Q2, 2)),
                 line('45378', 'not_supported', quote(Q3, 2))]
        made = {}
        for switch in ('off', 'on'):
            with override_settings(QUOTE_CHECK=switch):
                self.document()
                check = f.quote_check_answering('as_written', {Q1: 'not_on_page', Q2: 'unreadable'})
                made[switch] = self.rows(self.code(self.fake(lines, check=check, verdicts={'L2': 'disagree'})))
        before, after = made['off'], made['on']
        self.assertEqual([before[name]['status'] for name in ('L1', 'L2', 'L3')],
                         ['ready', 'needs_review', 'not_supported'])
        self.assertEqual(after['L1']['status'], 'needs_review')  # held: toward a person
        self.assertEqual(after['L1'][quotecheck.KEY], {'v': 1, 'quotes': ['not_on_page'], 'why': '', 'held': True})
        self.assertEqual(after['L2']['status'], 'needs_review')  # already a person's: no other status moves
        self.assertEqual(after['L2'][quotecheck.KEY], {'v': 1, 'quotes': ['unreadable'], 'why': '', 'held': False})
        self.assertNotIn(quotecheck.KEY, after['L3'])  # not_supported: never checked
        for name in ('L1', 'L2', 'L3'):  # every other key of every row is as the switch off writes it
            with self.subTest(line=name):
                self.assertEqual({key: value for key, value in after[name].items() if key not in ('status', 'page_reading')},
                                 {key: value for key, value in before[name].items() if key != 'status'})
                self.assertNotIn('studio_reason', after[name])
        # the held line stays decidable and keeps the document in the queue
        self.enc.refresh_from_db()
        self.assertEqual(self.enc.state, state.NEEDS_REVIEW)
        self.assertIn('needs_review', decisions.DECIDABLE)

    def test_a_needs_answer_line_is_not_checked(self):
        self.document()
        lines = [line('45385', 'needs_answer', quote(Q1, 1), question='Was a snare used?')]
        round_ = self.code(self.fake(lines))  # no quote_check answer: never sent
        self.assertNotIn(quotecheck.KEY, self.rows(round_)['L1'])
        self.assertEqual(self.check_runs(), [])

    def test_a_shared_quote_is_asked_once_and_takes_one_answer_on_every_line(self):
        self.document()
        lines = [line('45385', 'ready', quote(Q1, 1), quote('  ', 1)), line('45380', 'ready', quote(Q1.replace(' ', '  '), 1))]
        fake = self.fake(lines, check=f.quote_check_answering('not_on_page'))
        rows = self.rows(self.code(fake))
        sent = fake.calls[-1][1]
        text = sent.stored['messages'][0]['content'][1]['text']
        listed = json.loads(text[text.index('['):text.index('\n\nRead ')])
        self.assertEqual(listed, [{'id': 'Q1', 'page': 1, 'quotation': Q1}])
        self.assertEqual(rows['L1'][quotecheck.KEY]['quotes'], ['not_on_page', None])  # a blank quote: None
        self.assertEqual(rows['L2'][quotecheck.KEY]['quotes'], ['not_on_page'])
        self.assertTrue(rows['L1'][quotecheck.KEY]['held'] and rows['L2'][quotecheck.KEY]['held'])

    def test_a_mixed_line_and_a_typed_line_are_not_checked_a_drawn_one_is(self):
        self.document(self.mixed)
        lines = [line('45385', 'ready', quote(Q1, 2)), line('45380', 'ready', quote(Q2, 1)),
                 line('45378', 'ready', quote(Q3, 1), quote(Q1, 2)), line('43239', 'ready', quote(Q2, 3))]
        fake = self.fake(lines, check=f.quote_check_answering('as_written'))
        rows = self.rows(self.code(fake))
        self.assertEqual([name for name in ('L1', 'L2', 'L3', 'L4') if quotecheck.KEY in rows[name]], ['L1'])
        self.assertIn('\n\nRead page 2 of the document as printed.', fake.calls[-1][1].stored['messages'][0]['content'][1]['text'])

    def test_the_request_carries_the_quotes_and_their_pages_and_nothing_else(self):
        markers = {'practice': 'Zqpracticemarker Clinic', 'member': 'zqmembermarker', 'title': 'Zqtitlemarker note',
                   'file': 'zqfilemarker.pdf', 'reason': 'Zqreasonmarker documents it.'}
        self.ws = f.workspace(markers['practice'])
        self.user = f.user(markers['member'])
        models.Membership.objects.create(user=self.user, workspace=self.ws, role=models.Membership.REVIEWER)
        self.document(title=markers['title'], filename=markers['file'], service_date='2026-07-19',
                      insurance='medicaid')
        lines = [{**line('45385', 'ready', quote(Q1, 1)), 'reason': markers['reason'], 'modifiers': ['59']}]
        fake = self.fake(lines, check=f.quote_check_answering('as_written'))
        round_ = self.code(fake)
        request = fake.calls[-1][1]
        stored = fable_client.canonical(request.stored).decode()
        for marker in (*markers.values(), 'zqfilemarker', '2026-07-19', 'medicaid', 'Medicaid', '45385', '"L1"',
                       'ready', 'needs_review', '"59"'):
            with self.subTest(marker=marker):
                self.assertNotIn(marker.lower(), stored.lower())
        block = request.stored['messages'][0]['content'][0]
        self.assertEqual((block['title'], 'citations' in block), ('Document', False))
        self.assertEqual(block['source'], fake.calls[0][1].stored['messages'][0]['content'][0]['source'])
        self.assertIn(json.dumps(Q1), request.stored['messages'][0]['content'][1]['text'])
        self.assertEqual(round_.state, Round.DONE)


@ON
class FailClosedTests(QuoteCheckCase):
    """Every way the check can end without its reading leaves each line in it not read, with why, and holds the ready
    ones; the round is written done (never failed, cancelled or queued again for the check)."""

    LINES = [line('45385', 'ready', quote(Q1, 1))]

    def run_with(self, check=None, **kwargs):
        self.document()
        return self.code(self.fake(self.LINES, check=check, **kwargs))

    def test_the_run_kinds(self):
        for why, check in (
                (FAILED, outcome('failed', FAILED, status=500)),
                (DECLINED, f.succeeded(f.quote_check_message({'Q1': 'as_written'}, stop='refusal'))),
                (TOO_LONG, f.succeeded(f.quote_check_message({'Q1': 'as_written'}, stop='max_tokens'))),
                (UNAVAILABLE, outcome('not_sent', UNAVAILABLE, sent=False)),
                ('unknown', mock.Mock(side_effect=RuntimeError('synthetic: the coder raised'))),
                ('reply', f.succeeded(f.message([f.text_block('Q1 is on the page.')])))):
            round_ = self.run_with(check)
            self.assertHeldUnread(round_, why)
            self.assertEqual(len(self.check_runs()), 1)
            self.assertEqual(self.checked_events()[0].data['reason'], why)

    def test_a_hold_set_after_the_coders_sends(self):
        def checker(request):
            first = Run.objects.filter(encounter=self.enc).order_by('created_at').first()
            models.InterpreterHold.objects.create(reason='auth', http_status=401, vendor_status='authentication_error',
                                                  violations=[], run=first)
            return f.succeeded(plain_checker(agree(self.LINES)))
        self.assertHeldUnread(self.run_with(checker=checker), 'hold')
        self.assertEqual(self.check_runs(), [])

    def test_a_failed_count(self):
        class CountFails(f.FakeCoder):
            def count_input_tokens(self, request):
                return None if request.stored['system'] == fq.SYSTEM else super().count_input_tokens(request)
        self.assertHeldUnread(self.run_with(f.quote_check_answering(), coder=CountFails), 'busy')
        self.assertEqual(self.check_runs(), [])

    def test_a_count_the_account_refused_is_held_as_release_4_6_holds_it_and_ends_only_the_check(self):
        # the merge of release 4.6 (R46-7): the check's own token count refused for the ACCOUNT is held as any send's
        # is - a run of its own purpose (jobs.COUNT_REFUSED, counted for the check, never sent) and the hold naming it,
        # which pauses every practice until an operator releases it - and it ends the check alone: the line not read,
        # why 'hold', held; the round is written done, and the check itself made no run
        class AccountRefused(f.FakeCoder):
            def count_input_tokens(self, request):
                if request.stored['system'] == fq.SYSTEM:
                    self.counts.append(request)
                    self.refused_count = fable_client.CountRefusal(http_status=401, error_type='authentication_error',
                                                                   error_code='', detail='synthetic: refused')
                    return None
                self.refused_count = None
                return super().count_input_tokens(request)
        round_ = self.run_with(f.quote_check_answering(), coder=AccountRefused)
        self.assertHeldUnread(round_, 'hold')
        self.assertEqual(self.check_runs(), [])
        (run,) = Run.objects.filter(encounter=self.enc, purpose=jobs.COUNT_REFUSED)
        self.assertEqual((run.scope['counted_for'], run.scope['round'], run.state, run.sent),
                         (fq.PURPOSE, str(round_.pk), Run.NOT_SENT, False))
        self.assertEqual(models.InterpreterHold.objects.get(run=run).reason, 'auth')
        self.assertEqual(self.checked_events()[0].data['reason'], 'hold')

    # the coder's two pass ($9.708, then $9.924); the check's would not ($10.140). Release 4.7's figures were
    # $8.544, $8.760 and $8.976 under a ceiling of $8.80: the bench patch prices a fallback attempt at
    # claude-fable-5-1's rates
    @override_settings(DOCUMENT_CEILING_USD='10')
    def test_the_ceiling_at_its_own_send(self):
        self.assertHeldUnread(self.run_with(f.quote_check_answering()), 'ceiling')
        self.assertEqual(self.check_runs(), [])

    def test_no_free_slot(self):
        taken, real = [], jobs._take_slot

        def slot():
            taken.append(1)
            if len(taken) == 3:
                raise jobs.Requeue('every provider slot is in use')
            return real()
        with mock.patch.object(jobs, '_take_slot', slot):
            round_ = self.run_with(f.quote_check_answering())
        self.assertHeldUnread(round_, 'busy')

    def test_a_members_stop(self):
        def checker(request):
            models.Encounter.objects.filter(pk=self.enc.pk).update(stopped_at=timezone.now())
            return f.succeeded(plain_checker(agree(self.LINES)))
        self.assertHeldUnread(self.run_with(f.quote_check_answering(), checker=checker), 'stopped')

    def test_the_worker_stopping(self):
        stopping = []

        def checker(request):
            stopping.append(True)
            return f.succeeded(plain_checker(agree(self.LINES)))
        with jobs.worker_stop_signal(lambda: bool(stopping)):
            round_ = self.run_with(f.quote_check_answering(), checker=checker)
        self.assertHeldUnread(round_, 'stopping')
        self.assertEqual(self.check_runs(), [])

    def test_an_exception_inside_the_step(self):
        with mock.patch.object(fq, 'request', side_effect=RuntimeError('synthetic')):
            self.assertHeldUnread(self.run_with(f.quote_check_answering()), 'error')

    def test_no_quote_that_can_be_sent(self):
        self.LINES = [line('45385', 'ready', quote('x' * (fq.QUOTE_CHARS + 1), 1))]
        self.assertHeldUnread(self.run_with(), 'unsent')
        self.assertEqual(self.check_runs(), [])

    def test_an_outcome_that_could_not_be_recorded(self):
        real = jobs._finish_run

        def finish(run, outcome_, **kwargs):
            if run.purpose == fq.PURPOSE:
                raise RuntimeError('synthetic: the write failed')
            return real(run, outcome_, **kwargs)
        with mock.patch.object(jobs, '_finish_run', finish):
            round_ = self.run_with(f.quote_check_answering())
        self.assertHeldUnread(round_, 'unknown')
        self.assertEqual([run.state for run in self.check_runs()], [Run.UNKNOWN])


@ON
class ReuseTests(QuoteCheckCase):
    LINES = [line('45385', 'ready', quote(Q1, 1))]

    def test_a_resume_after_a_reading_sends_nothing_and_reads_the_same(self):
        self.document()
        first = self.code(self.fake(self.LINES, check=f.quote_check_answering('not_on_page')))
        Round.objects.filter(pk=first.pk).update(state=Round.CANCELLED)
        fake = self.fake(self.LINES)  # nothing may be sent: neither the coder's reads nor the check
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.resume(self.enc, self.user)
        again = self.code(fake, start=False)
        self.assertEqual((again.pk, again.state, fake.roles()), (first.pk, Round.DONE, []))
        self.assertEqual(self.rows(again)['L1'][quotecheck.KEY], self.rows(first)['L1'][quotecheck.KEY])
        self.assertEqual(len(self.check_runs()), 1)

    def test_a_kept_run_that_may_have_been_billed_is_never_sent_again(self):
        for state_, why in ((Run.UNKNOWN, 'unknown'), (Run.SENDING, 'unknown')):
            with self.subTest(state=state_):
                self.document()
                first = self.code(self.fake(self.LINES, check=f.quote_check_answering()))
                Run.objects.filter(pk=self.check_runs()[0].pk).update(state=state_, reconciled_at=None)
                fake = self.fake(self.LINES)  # a Retry reads afresh, and never sends the check again
                Round.objects.filter(pk=first.pk).update(state=Round.FAILED, failure_kind=FAILED)
                with mock.patch.object(fable_client, 'coder', return_value=fake):
                    jobs.retry(self.enc, self.user)
                round_ = self.code(fake, start=False)
                self.assertEqual(fake.roles(), ['reader', 'checker'])
                self.assertHeldUnread(round_, why)
                self.assertEqual(len(self.check_runs()), 1)

    def test_a_later_round_reuses_the_same_quotes_and_sends_once_for_others(self):
        self.document()
        first = self.code(self.fake(self.LINES, check=f.quote_check_answering()))
        for lines, sends in ((self.LINES, 0), ([line('45385', 'ready', quote(Q2, 2))], 1)):
            Round.objects.filter(encounter=self.enc).update(state=Round.FAILED, failure_kind=FAILED)
            fake = self.fake(lines, check=f.quote_check_answering())
            with mock.patch.object(fable_client, 'coder', return_value=fake):
                jobs.retry(self.enc, self.user)
            round_ = self.code(fake, start=False)
            self.assertNotEqual(round_.pk, first.pk)
            self.assertEqual(fake.roles().count('quote_check'), sends)
            self.assertEqual(self.rows(round_)['L1'][quotecheck.KEY]['quotes'], ['as_written'])
        self.assertEqual(len(self.check_runs()), 2)


@ON
@override_settings(CONVERTER_SOCKET='', CONVERTER_REQUIRED=False)
class PictureUploadTests(QuoteCheckCase):
    """The merge of release 4.6 into release 4.7: release 4.6's common upload formats (R46-F) make a photo or scan into
    PDF pages before it is coded, and its page check reads every converted kind (jobs.PAGE_CHECKED_KINDS) - so a page
    made of a photo is a picture page (NO_TEXT_KINDS), an uncited line quoting it is in the quote check (the one
    predicate, pagecheck.reads_again), and the check reads the very PDF the coder read, made of the photo, with
    citations off. A later round reads the stored PDF back (jobs._stored_conversion), never a new conversion, so the
    same quotes on the same pages make the same request and reuse the kept reading: nothing is sent again."""

    def test_a_photos_page_is_read_again_from_the_pdf_made_of_it_and_a_later_round_reuses_the_reading(self):
        photo = corpus.png(1275, 1650)
        self.enc = f.encounter(self.ws, self.user, service_date='2026-10-05', insurance='medicare', title='Synthetic')
        self.rev = f.upload(self.enc, self.user, data=photo, filename='synthetic-note.png', media_type='image/png')
        lines = [line('45385', 'ready', quote(Q1, 1))]
        fake = self.fake(lines, check=f.quote_check_answering('not_on_page'))
        first = self.code(fake)
        self.assertEqual((first.state, fake.roles()), (Round.DONE, ['reader', 'checker', 'quote_check']))
        self.assertIn('picture', {item['kind'] for item in first.page_facts['warnings']})
        coder_block = fake.calls[0][1].stored['messages'][0]['content'][0]
        check_block = fake.calls[-1][1].stored['messages'][0]['content'][0]
        # one PDF, made of the photo: the coder's block with its citations, the check's titled 'Document' without
        for block in (coder_block, check_block):
            self.assertEqual(block['source']['data']['$original_sha256'], first.view_pdf_sha256)
            self.assertEqual(block['source']['data']['$converted_from']['media_type'], 'image/png')
        self.assertEqual(coder_block['citations'], {'enabled': True})
        self.assertNotIn('citations', check_block)
        self.assertEqual(check_block['title'], 'Document')
        row = self.rows(first)['L1']
        self.assertEqual((row['status'], row[quotecheck.KEY]),
                         ('needs_review', {'v': 1, 'quotes': ['not_on_page'], 'why': '', 'held': True}))
        note = customer.page_note(row, customer.citation_index(first), first.page_facts)
        self.assertEqual((note['kinds'], note['pages'], note['reads']), (['picture'], [1], ['not_on_page']))
        self.assertTrue(note['text'].startswith('A second reading of the page image did not find the quote for this '
                                                'code on page 1.'), note['text'])
        # a later round: the stored PDF read back, no conversion - the same request, the kept reading, nothing sent
        Round.objects.filter(encounter=self.enc).update(state=Round.FAILED, failure_kind=FAILED)
        again_fake = self.fake(lines)  # no quote_check answer: a send of the check would fail this fake
        with mock.patch.object(fable_client, 'coder', return_value=again_fake):
            jobs.retry(self.enc, self.user)
        with mock.patch.object(conversion, 'convert_in_child', side_effect=AssertionError('converted again')):
            again = self.code(again_fake, start=False)
        self.assertNotEqual(again.pk, first.pk)
        self.assertEqual((again.state, again_fake.roles(), again.view_pdf_sha256),
                         (Round.DONE, ['reader', 'checker'], first.view_pdf_sha256))
        self.assertEqual(self.rows(again)['L1'][quotecheck.KEY], row[quotecheck.KEY])
        self.assertEqual(len(self.check_runs()), 1)


class DiagnosisTests(SimpleTestCase):
    """The step over a diagnosis row (ICD-10 on): a D line in the check is read and held as a code line is."""

    def test_a_diagnosis_in_the_check_is_held_and_one_outside_is_not(self):
        facts = pagecheck.record({'ok': True, 'pages': 2, 'fields': 0, 'xfa': False, 'late': False,
                                  'page': [page(1, chars=0, paints=1500, turn=[0, 0, 0, 0]), page(2)]}, 'e' * 64)
        codes = [{'line': 'L1', 'code': '45385', 'status': 'ready', 'evidence': [quote(Q1, 2)]}]
        diagnoses = [{'line': 'D1', 'code': 'K63.5', 'status': 'ready', 'evidence': [quote(Q2, 1)]},
                     {'line': 'D2', 'code': 'K57.30', 'status': 'ready', 'evidence': [quote(Q3, 2)]}]
        round_ = SimpleNamespace(pk='r', revision_id='v', page_facts=facts)
        with override_settings(QUOTE_CHECK='on'), \
                mock.patch.object(quotecheck, '_reading', return_value=({'Q1': 'not_on_page'}, '', {})) as reading, \
                mock.patch.object(quotecheck, '_audit'):
            combined, found = quotecheck.step(None, round_, SimpleNamespace(kind='pdf'), None, {'codes': codes, 'questions': []},
                                              {'diagnoses': diagnoses, 'diagnosis_reference': {}}, {})
        sent = reading.call_args.args[4]
        self.assertEqual(sent, [{'id': 'Q1', 'page': 1, 'quotation': Q2}])
        self.assertEqual(combined['codes'], codes)  # page 2 is typed: not in the check
        self.assertEqual(found['diagnoses'][0]['status'], 'needs_review')
        self.assertEqual(found['diagnoses'][0][quotecheck.KEY], {'v': 1, 'quotes': ['not_on_page'], 'why': '',
                                                                 'held': True})
        self.assertEqual(found['diagnoses'][1], diagnoses[1])
        self.assertEqual(found['diagnosis_reference'], {})
        self.assertEqual(diagnoses[0]['status'], 'ready')  # the rows given are never changed in place


def page(n, **facts):
    base = {'n': n, 'read': True, 'chars': 1500, 'hidden': 0, 'cover': 0.0, 'dpi': None, 'paints': 0,
            'turn': [1500, 0, 0, 0], 'rotate': 0, 'wide': False, 'widgets': 0}
    return {**base, **facts}


SCAN = {'chars': 0, 'cover': 1.0, 'dpi': 300.0, 'turn': [0, 0, 0, 0]}
MAYBE = {'chars': 300, 'hidden': 0, 'body': 120, 'cover': 1.0, 'dpi': 300.0, 'turn': [300, 0, 0, 0]}
DRAWN = {'chars': 0, 'paints': 1500, 'turn': [0, 0, 0, 0]}
OCR = {'chars': 1400, 'hidden': 1400, 'cover': 1.0, 'dpi': 300.0}
FIELDS = {'widgets': 3}


class TriggerTests(SimpleTestCase):
    """R47-3: reads_again is line_note's NOTE_UNCHECKED branch with every quote's page in NO_TEXT_KINDS, over a grid of
    lines and pages; and the step's selection is the same rule (in_check, over customer.quotes and customer.cited)."""

    def facts(self, *, unread=False, total=None):
        pages = [page(1), page(2, **SCAN), page(3, **DRAWN), page(4, **OCR), page(5, **FIELDS), page(6, **MAYBE),
                 page(7, **{**SCAN, 'widgets': 2})]
        if unread:
            pages.append({'n': 8, 'read': False})
        return pagecheck.record({'ok': True, 'pages': total or len(pages), 'fields': 0, 'xfa': False, 'late': False,
                                 'page': pages}, 'e' * 64)

    def test_the_grid(self):
        records = {'checked': self.facts(), 'unread page': self.facts(unread=True),
                   'partly checked': self.facts(total=12), 'not checked': pagecheck.record(
                       {'ok': False, 'error': 'time', 'pages': 7}, 'e' * 64), 'none': None}
        page_sets = [(), (1,), (2,), (3,), (4,), (5,), (6,), (7,), (8,), (2, 3), (2, 1), (3, 4), (6, 3), (2, None),
                     (None,), (99,), (12,), (2, 2), (0,), ('2',)]
        seen = set()
        for record_name, stored in records.items():
            found = pagecheck.readable(stored)
            for numbers in page_sets:
                quotes = [{'text': f'Quote {index}.', 'page': n} for index, n in enumerate(numbers)]
                for cited in (False, True):
                    note = pagecheck.line_note(stored, quotes, cited)
                    unchecked = (note is not None and note['text'].startswith('The quotes for this code come from')
                                 and found is not None and found['ok']
                                 and all(set(found['page'][n]['kinds']) & set(pagecheck.NO_TEXT_KINDS)
                                         for n in note['pages']))
                    with self.subTest(record=record_name, pages=numbers, cited=cited):
                        self.assertEqual(pagecheck.reads_again(stored, quotes, cited), unchecked)
                        seen.add(unchecked)
        self.assertEqual(seen, {True, False})
        stored = self.facts()
        for numbers, expected in (((2,), True), ((3,), True), ((6,), True), ((7,), True), ((2, 3, 6), True),
                                  ((4,), False), ((5,), False), ((1,), False), ((2, 1), False), ((2, None), False)):
            with self.subTest(pages=numbers):
                self.assertEqual(pagecheck.reads_again(stored, [{'text': 'q', 'page': n} for n in numbers], False),
                                 expected)

    def test_the_steps_selection_is_the_surfaces_rule(self):
        stored = self.facts()
        rows = [{'line': f'L{index}', 'code': '45385', 'status': status, 'evidence': [quote(Q1, n) for n in numbers]}
                for index, (numbers, status) in enumerate(
                    (((2,), 'ready'), ((3,), 'needs_review'), ((2,), 'needs_answer'), ((2,), 'not_supported'),
                     ((1,), 'ready'), ((2, 1), 'ready'), ((4,), 'ready'), ((2,), 'ready'), ((2,), 'ready')), start=1)]
        # L8 is cited on page 1, typed; L9 on page 2 alone, a scan: no citation of its own (release 5.1, R51-1)
        citations = {'L8': [{'text': 'Cited words.', 'page': 1, 'source': 'reader'}],
                     'L9': [{'text': 'A fax line.', 'page': 2, 'source': 'reader'}]}
        index = customer.citations_index(citations, stored)
        chosen = [row['line'] for row in rows if quotecheck.in_check(row, index, stored)]
        self.assertEqual(chosen, ['L1', 'L2', 'L9'])
        for row in rows:
            with self.subTest(line=row['line']):
                self.assertEqual(quotecheck.in_check(row, index, stored),
                                 row['status'] in decisions.DECIDABLE and pagecheck.reads_again(
                                     stored, customer.quotes(row, index), customer.cited(row, index)))


# --- release 4.7's repair (the lead's D1092): the refutation's R47-ID-4, R47-ID-1 and R47-ID-2 ------------------------

class StaleThresholdTests(TestCase):
    """R47-ID-4 (the identity and money lens's StaleSweepProbe): the quote check's one more send is counted in a running
    code job's stale threshold only while the switch is on. Off, the sweep (studio.jobs.mark_stale through
    stale_threshold: the periodic sweep and run_worker --once's first) takes a dead code job after main's 7,200 s, as
    before release 4.7; on, only after 8,400 s, the eighth send's room."""

    def setUp(self):
        self.ws = f.workspace('Synthetic stale sweep')
        self.user = f.member(self.ws)

    def swept(self, seconds_ago):
        """A code job whose worker died ``seconds_ago`` seconds into its stage, after one sweep: (job's state, round's
        state)."""
        enc = f.encounter(self.ws, self.user, service_date='2026-11-02', insurance='medicare', title='Synthetic stale')
        jobs.start_round(enc, f.paste(enc, self.user), Round.UPLOAD, self.user)
        job = jobs.claim_next()
        models.Job.objects.filter(pk=job.pk).update(started_at=timezone.now() - timedelta(seconds=seconds_ago))
        Round.objects.filter(encounter=enc).update(state=Round.RUNNING)
        jobs.mark_stale()
        job.refresh_from_db()
        return job.state, Round.objects.get(encounter=enc).state

    @override_settings(QUOTE_CHECK='off')
    def test_off_a_dead_code_job_is_taken_after_the_release_befores_7200_s(self):
        self.assertEqual(jobs.stale_threshold(jobs.CODE), 7200)
        self.assertEqual(self.swept(7100), (models.Job.RUNNING, Round.RUNNING))
        self.assertEqual(self.swept(7300), (models.Job.CANCELLED, Round.CANCELLED))  # main f638499c's outcome

    @override_settings(QUOTE_CHECK='on')
    def test_on_the_quote_checks_send_is_counted(self):
        self.assertEqual(jobs.stale_threshold(jobs.CODE), 8400)
        self.assertEqual(self.swept(7300), (models.Job.RUNNING, Round.RUNNING))
        self.assertEqual(self.swept(8500), (models.Job.CANCELLED, Round.CANCELLED))


Q_BIOPSY, Q_CECUM = 'Was a biopsy taken from a separate site?', 'Was the cecum reached?'


@override_settings(ICD10='off', AUTO_ANSWER='show', FEATURE_SPECIALTIES=('gastroenterology',))
class AnswerStepTests(QuoteCheckCase):
    """R47-ID-1 and R47-ID-2 (the identity and money lens's probes B and D): the answer step is told each line's status
    as it stood before the quote check (studio.jobs._code), so the finder's and the answer checker's requests are byte
    for byte the same with the check off or on, and a Resume reuses their paid reads exactly as the release before
    does - while the check's hold still reaches the stored row, the page and the doctor. ICD-10 off with AUTO_ANSWER
    show is a pinned configuration (tests/test_answer_step.py's SHOW; its CHECKER_Q2: a second check's question naming a
    ready line - L1 here, the line the check reads again)."""

    def setUp(self):
        self.ws = f.workspace('GI practice', slug=f.GI)
        self.user = f.member(self.ws)

    def answering(self, check, *, proposed=False):
        """One pass's fake coder: L1 45385 ready, its quote on page 1; L2 45380 waiting for the reader's question; the
        second check's question C1 about L1; the finder finds no answer to q1 and - ``proposed`` - answers q2, the
        answer checker agreeing (else it finds none to q2 either, and no answer check is sent)."""
        lines = [line('45385', 'ready', quote(Q1, 1)), line('45380', 'needs_answer', quote(Q2, 2), question=Q_BIOPSY)]
        reader = f.reader_result(lines, questions=[{'question': Q_BIOPSY, 'affects': ['45380']}])
        checker = f.checker_result([f.review('45385', 'agree', line='L1'),
                                    f.review('45380', 'agree', line='L2', status='needs_answer')],
                                   questions=[{'id': 'C1', 'question': Q_CECUM, 'affects': ['L1']}])
        q2 = r.found('q2', 'answered', answer='Yes: the cecum was reached.') if proposed else r.found('q2', 'not_found')
        found = [r.found('q1', 'not_found'), q2]
        verdicts = f.succeeded(r.answer_checker_message([r.verdict('q2')])) if proposed else None
        return f.FakeCoder(reader=f.succeeded(plain_reader(reader)), checker=f.succeeded(plain_checker(checker)),
                           quote_check=check, answer_finder=f.succeeded(r.finder_message(found)),
                           answer_checker=verdicts)

    @staticmethod
    def told(request):
        """{question id: [(line, status), ...]}: the lines the finder's or the answer checker's request tells."""
        text = request.params['messages'][0]['content'][1]['text']
        listed, _end = json.JSONDecoder().raw_decode(text, text.index('['))
        return {item['id']: [(entry['line'], entry['status']) for entry in item['lines']] for item in listed}

    def test_the_finder_and_the_answer_checker_are_sent_the_same_bytes_with_the_check_off_or_on(self):
        sent, rows = {}, {}
        for switch in ('off', 'on'):
            with self.subTest(quote_check=switch), override_settings(QUOTE_CHECK=switch):
                self.document()
                fake = self.answering(f.quote_check_answering('not_on_page'), proposed=True)
                round_ = self.code(fake)
                self.assertEqual(round_.state, Round.DONE)
                self.assertEqual(fake.roles(), ['reader', 'checker', *(['quote_check'] if switch == 'on' else []),
                                                'answer_finder', 'answer_checker'])
                sent[switch] = dict(fake.calls)
                rows[switch] = self.rows(round_)
        for role in (f.READER_ROLE, f.CHECKER_ROLE, f.FINDER_ROLE, f.ANSWER_CHECKER_ROLE):
            with self.subTest(role=role):
                self.assertEqual(sent['on'][role].sha256, sent['off'][role].sha256)
                self.assertEqual(fable_client.canonical(sent['on'][role].params),
                                 fable_client.canonical(sent['off'][role].params))
        # the lines told, with the check on: each status as it stood before the check - L1 ready, not held
        self.assertEqual(self.told(sent['on'][f.FINDER_ROLE]),
                         {'q1': [('L2', 'needs_answer')], 'q2': [('L1', 'ready')]})
        self.assertEqual(self.told(sent['on'][f.ANSWER_CHECKER_ROLE]), {'q2': [('L1', 'ready')]})
        # and the check's hold reaches the stored row, the page and the doctor
        self.assertEqual((rows['off']['L1']['status'], rows['on']['L1']['status']), ('ready', 'needs_review'))
        self.assertEqual(rows['on']['L1'][quotecheck.KEY], {'v': 1, 'quotes': ['not_on_page'], 'why': '', 'held': True})
        client = Client()
        client.force_login(self.user)
        answer = client.get(f'/api/encounters/{self.enc.pk}')
        self.assertEqual(answer.status_code, 200)
        shown = {code['line']: code for code in answer.json()['codes']}
        self.assertEqual(shown['L1']['page_note']['reads'], ['not_on_page'])
        self.assertEqual(shown['L1']['status_label'], 'Needs your review')

    def test_a_resume_reuses_the_finders_paid_read_whatever_the_check_read_on_either_pass(self):
        made = {}
        for switch in ('off', 'on'):
            with self.subTest(quote_check=switch), override_settings(QUOTE_CHECK=switch):
                self.document()
                taken, real_slot = [], jobs._take_slot

                def slot():  # pass 1, the check on: no free provider slot at the check's send (the third)
                    taken.append(1)
                    if len(taken) == 3 and switch == 'on':
                        raise jobs.Requeue('every provider slot is in use')
                    return real_slot()

                def lost(*args, **kwargs):  # pass 1: the step's write is lost, and its guard's (a dead session)
                    raise RuntimeError('synthetic: the write was lost')
                first_fake = self.answering(f.quote_check_answering('as_written'))
                with mock.patch.object(jobs, '_take_slot', slot), mock.patch.object(jobs, '_end_search', lost), \
                        self.assertLogs('studio.jobs', 'ERROR'):
                    first = self.code(first_fake)
                self.assertEqual(first.state, Round.RUNNING)  # AnswerStepUnsettled: left to the stale sweep
                held = self.rows(Round.objects.get(pk=first.pk))['L1']  # as pass 1 wrote it before its search
                Round.objects.filter(pk=first.pk).update(state=Round.CANCELLED)  # as the sweep settles it
                finder = Run.objects.get(encounter=self.enc, purpose=jobs.ANSWER_FINDER)
                second_fake = self.answering(f.quote_check_answering('as_written'))
                with mock.patch.object(fable_client, 'coder', return_value=second_fake):
                    jobs.resume(self.enc, self.user)
                again = self.code(second_fake, start=False)
                self.assertEqual((again.pk, again.state), (first.pk, Round.DONE))
                self.assertEqual(again.answer_result['skipped'], '')  # the paid read reused, never 'changed'
                self.assertEqual(list(Run.objects.filter(encounter=self.enc, purpose=jobs.ANSWER_FINDER)), [finder])
                made[switch] = (first_fake.roles(), second_fake.roles(), finder.request_sha256, self.rows(again)['L1'],
                                held)
        self.assertEqual(made['off'][:2], (['reader', 'checker', 'answer_finder'], []))
        # the check on: pass 1 could not make its reading (busy) and held L1; the Resume makes it and sends nothing else
        self.assertEqual(made['on'][:2], (['reader', 'checker', 'answer_finder'], ['quote_check']))
        self.assertEqual(made['on'][2], made['off'][2])  # pass 1's finder told L1 ready either way
        self.assertNotIn(quotecheck.KEY, made['off'][4])
        self.assertEqual((made['off'][4]['status'], made['on'][4]['status'], made['on'][4][quotecheck.KEY]['why']),
                         ('ready', 'needs_review', 'busy'))  # pass 1, the check on: L1 held, its reading not made
        self.assertEqual((made['on'][3]['status'], made['on'][3][quotecheck.KEY]),
                         ('ready', {'v': 1, 'quotes': ['as_written'], 'why': '', 'held': False}))
