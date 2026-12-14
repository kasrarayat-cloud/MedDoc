"""The bulk upload's refutation 5 (the multi-lens workflow on f04c61a0c, repair 4's head: 0 HIGH, 6 MEDIUM, 8 LOW
confirmed, none refuted) and the lead's D612: the page repaired by four page-wide principles rather than finding by
finding. The server's share of them is here - the third (every Stop, at every door, goes through one function with one
set of true sentences, held documents included) and the server half of the fourth (the person's batches still going
named by the server, and stopped by their batch) - with the server findings each principle closes (R5-READS-1..4,
R5-MONEY-1..3, R5-ACCESS-1), each test failing on f04c61a0c. The page's principles have their tests (findings and
sweeps) in tests/frontend/bulk.test.cjs.

The date rule stays the owner's (D566, D567, D568): three Fable reads decide each date; code keeps only plumbing and
small mechanical guards. Synthetic notes drawn with reportlab; the reads answered by tests.support.bulk.DateCoder and
tests.support.coding.FakeCoder; nothing reaches the network."""
import re
import threading
import uuid
from pathlib import Path
from unittest import mock

from django.db import connections
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from studio import billing, bulk, jobs, maintenance, models
from studio.fable import client as fable_client
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_bulk_flow import LABELLED, SEEN_ISO, SEEN_US, agreeing, agreeing_coder, seeing
from tests.test_bulk_refute3 import ListCase, MoneyCase, busy
from tests.test_bulk_refute4 import DatesCase, quota

Encounter, Job, Run, Round, Ledger = (models.Encounter, models.Job, models.ProviderRun, models.CodingRound,
                                      models.LedgerEntry)
STUDIO = Path(__file__).resolve().parents[1] / 'studio'
NOT_FOUND = {'date': None, 'quote': None, 'page': None}
# the one set of sentences (written out, so a tree without them fails on what it says, not on a missing name)
NOTHING_TO_STOP = 'Nothing is running to stop.'
# a batch's Stop that reached no file, recorded all the same (repair 7: D626 (C), REFUTE-7's R7-READS-3)
BATCH_NOTHING_RUNNING = 'Nothing of this batch was being read or coded, and it takes no more files.'
WAITS_FOR_PERSON = ('Nothing runs for this document: it waits for its date of service. Choose Don\'t code it on its page '
                    'to end it.')  # (the lead's D630: ended on its own page)
STOPPING_SENTENCE = 'Stopping. A step that is already running finishes; nothing after it starts.'  # app.js's own


class StopCase(MoneyCase, DatesCase):
    def held(self, count=1):
        docs = self.make_batch(count)
        self.use(b.DateCoder(quota(), view=seeing()))
        self.run_dates()
        self.assertTrue(all(reason == 'hold' for _, reason in self.states(docs)), self.states(docs))
        return docs

    def charges(self, docs):
        return [Ledger.objects.filter(encounter=doc, kind=billing.DOCUMENT_CHARGE).count() for doc in docs]

    def tick_at_the_batch_s_look(self):
        """The worker's tick (a hold just released: read_held_again) committing after the batch's Stop has loaded the
        file - at the confirm's role check, which both trees make before deciding anything about the file."""
        real, ran = bulk._reviewer_now, []

        def tick_then_check(pk):
            if not ran:
                ran.append(1)
                maintenance.bulk_sweep()
            return real(pk)
        return mock.patch.object(bulk, '_reviewer_now', tick_then_check)



# --- the third principle: one Stop, decided under the document's lock, one set of true sentences ---------------------------

@override_settings(BILLING='enforce')
class OneStopTests(StopCase):
    """R5-READS-2, R5-MONEY-2 (MEDIUM): a hold's release landing between the Stop's look at a held file and its lock -
    the batch's Stop said "nothing to stop", the page's 409 "Nothing is running to stop.", while the release's read was
    queued; the file (and every later file of the batch) was then read, coded and charged."""

    def test_the_batch_s_stop_meeting_the_release_stops_the_file(self):
        self.pay(4000)
        doc = self.held()[0]
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        with self.tick_at_the_batch_s_look():
            answer = self.confirm([{'id': str(doc.pk), 'stop': True}]).json()['results'][0]
        self.assertEqual(answer['outcome'], 'stopped', f'refused while the release reads the file: {answer}')
        self.assertFalse(Job.objects.filter(encounter=doc, state__in=(Job.QUEUED, Job.RUNNING)).exists())
        self.use(agreeing_coder())
        self.run_all()
        self.assertEqual((Round.objects.filter(encounter=doc).count(), self.charges([doc])), (0, [0]))

    def test_every_door_answers_the_same_for_every_state(self):
        """The sweep: for each state a document can be in, the document page's Stop, the batch's {id, stop} and the
        batch's {batch, stop} give one outcome and one sentence - and stop_document is what every door calls (the
        batch's {batch, stop} answering only for the files a Stop still reaches)."""
        self.pay(400000)  # eighteen documents, three of them coded

        def state_reading():
            return self.make_batch(1)[0]

        def state_held():
            return self.held()[0]

        def state_coding():
            doc = self.make_batch(1)[0]
            self.use(agreeing_coder())
            jobs.run_job(jobs.claim_next())  # its date settles: round 1 queued
            return doc

        def state_waiting():
            doc = self.make_batch(1)[0]
            self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
            self.run_dates()
            return doc

        def state_left_out():
            doc = state_waiting()
            self.confirm([{'id': str(doc.pk), 'leave_out': True}])
            return doc

        def state_done():
            doc = state_coding()
            from tests.support import rounds as rounds_
            self.use(f.FakeCoder(reader=f.succeeded(rounds_.reader_message(rounds_.READER)),
                                 checker=f.succeeded(rounds_.checker_message(rounds_.CHECKER))))
            jobs.run_job(jobs.claim_next())
            return doc

        expected = {'reading': ('stopped', None), 'held': ('stopped', None), 'coding': ('stopped', None),
                    'waiting': ('refused', WAITS_FOR_PERSON), 'left_out': ('refused', NOTHING_TO_STOP),
                    'done': ('refused', NOTHING_TO_STOP)}
        makers = {'reading': state_reading, 'held': state_held, 'coding': state_coding, 'waiting': state_waiting,
                  'left_out': state_left_out, 'done': state_done}
        calls = []
        real = getattr(bulk, 'stop_document', None)

        def counted(encounter, user, **kwargs):
            calls.append(str(encounter.pk))
            return real(encounter, user, **kwargs)
        for name, make in makers.items():
            for door in ('page', 'item', 'batch'):
                with self.subTest(state=name, door=door):
                    Job.objects.filter(state=Job.QUEUED).update(state=Job.CANCELLED)  # nothing of another subtest runs
                    if jobs.standing_holds().exists():  # the held state's hold: released before the next state
                        jobs.release_holds(user=self.reviewer, note='synthetic: released between the subtests')
                    doc = make()
                    before = len(calls)
                    with mock.patch.object(bulk, 'stop_document', counted, create=True):
                        if door == 'page':
                            response = self.client.post(f'/api/encounters/{doc.pk}/stop')
                            body = response.json()
                            got = (body.get('outcome'), body.get('note')) if response.status_code == 200 else (
                                'refused', body.get('error'))
                        else:
                            item = ({'id': str(doc.pk), 'stop': True} if door == 'item'
                                    else {'batch': doc.user_values['batch'], 'stop': True})
                            response = self.confirm([item])
                            answers = response.json().get('results') if response.status_code == 200 else [{
                                'outcome': f'HTTP {response.status_code}', 'error': response.json().get('error')}]
                            got = ((answers[0].get('outcome'), answers[0].get('error') or answers[0].get('note'))
                                   if answers else None)
                    if door == 'batch' and expected[name][0] == 'refused':
                        # the batch's Stop answers for the files it still reaches (none told a sentence that is not its
                        # own): of a batch with nothing to stop it says so, for the batch, and stops nothing (my own
                        # attack on repair 5, R5A-4 - this pin said nothing was answered at all, and the page then said
                        # nothing of the Stop pressed) - repair 7: in the batch's own words, for its Stop is recorded for
                        # the batch all the same, so it takes no more files (D626 (C); REFUTE-7's R7-READS-3)
                        self.assertEqual((got, calls[before:]), (('refused', BATCH_NOTHING_RUNNING), []))
                        self.assertEqual(answers[0].get('batch'), doc.user_values['batch'])
                        continue
                    self.assertEqual(got, expected[name])
                    self.assertEqual(calls[before:], [str(doc.pk)], 'a door that did not go through stop_document')

    def test_stop_document_is_the_only_code_that_stops(self):
        """The sweep in the code: studio.jobs.stop_encounter is called from bulk.stop_document alone, and the document
        page's Stop calls bulk.stop_document (no decision of its own before the lock)."""
        def enclosing(text, at):
            defs = [match for match in re.finditer(r'^def (\w+)\(', text, re.M) if match.start() < at]
            return defs[-1].group(1) if defs else None
        callers = []
        for path in sorted(STUDIO.glob('*.py')):
            text = path.read_text(encoding='utf-8')
            for match in re.finditer(r'\bstop_encounter\(', text):
                line = text[text.rfind('\n', 0, match.start()) + 1:match.start()]
                if not line.lstrip().startswith('def '):
                    callers.append((path.name, enclosing(text, match.start())))
        self.assertEqual(callers, [('bulk.py', 'stop_document')], 'a Stop that does not go through stop_document')
        api_text = (STUDIO / 'api.py').read_text(encoding='utf-8')
        view = api_text[api_text.index('def stop(request'):api_text.index('\ndef ', api_text.index('def stop(request'))]
        self.assertIn('bulk.stop_document(', view)
        self.assertNotIn('jobs.busy(', view)


@override_settings(BILLING='enforce')
@b.several_batches
class RealLocksTests(r.CustomerCase, TransactionTestCase):
    """R5-MONEY-2 with real concurrency (the money lens's own shape: two threads, two connections, the real row locks):
    the release's tick holds the document's row lock - moved to READING, its HELD date job being queued, uncommitted -
    while the person's Stop loads the document (what is committed: waiting, 'hold'). The hooks only pause each thread at
    a point it reaches by itself. On f04c61a0c both doors refused ("nothing to stop", 409) and the file was coded and
    charged; one Stop decided under the lock stops it."""

    def held_doc(self, name):
        client = self.client_for(self.reviewer)
        account = billing.account_for(self.ws, create=True)
        billing.record_payment(account, amount_cents=4000, paid_by=billing.CHECK, reference=f'Check {name}',
                               received_on=timezone.now().date(), requested_by='Dr Synthetic, by phone',
                               by=f.user(f'synthetic-billing-operator-{uuid.uuid4().hex[:6]}'), nonce=str(uuid.uuid4()))
        pdf = b.note('OFFICE VISIT (synthetic)', f'Patient: Synthetic {name}', f'DOS: {SEEN_US}', 'Assessment.')
        answer = b.upload(client, pdf, batch=uuid.uuid4(), workspace=self.ws.pk, name=f'visit-{name}.pdf')
        self.assertEqual(answer.status_code, 201, answer.content[:200])
        doc = Encounter.objects.get(pk=answer.json()['id'])
        self.use(b.DateCoder(quota(), view=seeing()))
        jobs.run_job(jobs.claim_next())
        doc.refresh_from_db()
        self.assertEqual((doc.state, doc.user_values[bulk.DATE_READ_KEY]['reason']), (bulk.NEEDS_DATE, 'hold'))
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        return doc

    def race(self, doc, send, mark_loaded):
        """The release's tick in one thread, paused inside its enqueue (the row locked, uncommitted) until the Stop in
        another thread has loaded the document; then both run on. ``mark_loaded``: the patches that say the Stop has
        loaded it. What each answered."""
        in_enqueue, loaded = threading.Event(), threading.Event()
        real_enqueue, out = jobs.enqueue, {}

        def enqueue(*args, **kwargs):
            if threading.current_thread().name == 'release':
                in_enqueue.set()
                loaded.wait(timeout=30)
            return real_enqueue(*args, **kwargs)

        def run(name, act):
            try:
                out[name] = act()
            except Exception as exc:  # noqa: BLE001 - reported as the result
                out[name] = repr(exc)
            finally:
                connections.close_all()

        patches = [mock.patch.object(jobs, 'enqueue', side_effect=enqueue)] + mark_loaded(loaded)
        for patch in patches:
            patch.start()
        try:
            releasing = threading.Thread(target=run, args=('release', bulk.read_held_again), name='release')
            releasing.start()
            self.assertTrue(in_enqueue.wait(timeout=30), 'the release never reached its enqueue')
            stopping = threading.Thread(target=run, args=('stop', send), name='stop')
            stopping.start()
            releasing.join(timeout=60)
            stopping.join(timeout=60)
        finally:
            for patch in reversed(patches):
                patch.stop()
        return out

    def coded_and_charged(self, doc):
        self.use(agreeing_coder())
        while Job.objects.filter(kind=jobs.DATE, state=Job.QUEUED).exists():
            jobs.run_job(jobs.claim_next())
        self.use(f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)),
                             checker=f.succeeded(r.checker_message(r.CHECKER))))
        while Job.objects.filter(kind=jobs.CODE, state=Job.QUEUED).exists():
            jobs.run_job(jobs.claim_next())
        billing.sweep()
        return (Round.objects.filter(encounter=doc).count(),
                Ledger.objects.filter(encounter=doc, kind=billing.DOCUMENT_CHARGE).count())

    def stop_marks(self, loaded, *names):
        """Patches setting ``loaded`` when the Stop's thread first calls bulk.<name> (wrapping the real one)."""
        patches = []
        for name in names:
            real = getattr(bulk, name, None)

            def marked(*args, _real=real, **kwargs):
                if threading.current_thread().name == 'stop':
                    loaded.set()
                return _real(*args, **kwargs)
            patches.append(mock.patch.object(bulk, name, side_effect=marked, create=real is None))
        return patches

    def test_the_batch_s_stop_meeting_the_release_s_lock(self):
        doc = self.held_doc('3003')

        def send():
            answer = self.client_for(self.reviewer).post(
                '/api/bulk/dates', data='{"items": [{"id": "%s", "stop": true}]}' % doc.pk,
                content_type='application/json')
            return answer.status_code, answer.json()
        # the confirm has loaded the document by its role check (both trees make it before deciding anything)
        out = self.race(doc, send, lambda loaded: self.stop_marks(loaded, '_reviewer_now'))
        self.assertEqual(out['stop'][1]['results'][0]['outcome'], 'stopped', out)
        self.assertEqual(self.coded_and_charged(doc), (0, 0), f'the Stop answered {out["stop"]}, and the file was coded')

    def test_the_document_s_own_stop_meeting_the_release_s_lock(self):
        doc = self.held_doc('3004')

        def send():
            answer = self.client_for(self.reviewer).post(f'/api/encounters/{doc.pk}/stop')
            return answer.status_code, answer.json()
        # the page's Stop has loaded the document: on f04c61a0c once it read busy() and held() on its copy; here once it
        # asks the one Stop (which decides under the lock)
        out = self.race(doc, send, lambda loaded: self.stop_marks(loaded, 'held', 'stop_document'))
        self.assertEqual(out['stop'][0], 200, out)
        self.assertEqual(self.coded_and_charged(doc), (0, 0), f'the Stop answered {out["stop"]}, and the file was coded')


@override_settings(BILLING='enforce')
class StoppingTests(StopCase):
    """R5-READS-1 (LOW): the batch's Stop of a file whose coding step was sending answered 'stopped' ("1 stopped."); the
    step finished, the round was written done, coded and charged. It now says 'stopping' with the document page's own
    words: the step already running finishes, and nothing after it starts."""

    def test_a_stop_while_a_coding_step_sends_says_it_is_stopping(self):
        from tests.support import rounds as rounds_
        self.pay(4000)
        doc = self.make_batch(1)[0]
        self.use(agreeing_coder())
        jobs.run_job(jobs.claim_next())  # the date settles: round 1 queued
        said = []

        def checker(request):
            said.append(self.confirm([{'id': str(doc.pk), 'stop': True}]).json()['results'][0])
            said.append(self.client.post(f'/api/encounters/{doc.pk}/stop').json())
            return f.succeeded(rounds_.checker_message(rounds_.CHECKER))
        self.use(f.FakeCoder(reader=f.succeeded(rounds_.reader_message(rounds_.READER)), checker=checker))
        jobs.run_job(jobs.claim_next())
        self.assertEqual([(item.get('outcome'), item.get('note')) for item in said],
                         [('stopping', STOPPING_SENTENCE)] * 2, f'told "stopped" of a step that finished: {said}')


class StoppedDuringAHeldSendTests(DatesCase):
    """R5-READS-4 (LOW): a Stop landing while a read was sending, the send then refused for the spend limit - the
    document waited 'hold' with its Stop kept, its row said the release would read it, and the release did queue a
    re-read (cancelled at the claim), dropping the readings' dates. It now waits 'stopped', its readings kept, and the
    release reads it no more."""

    def test_a_stop_during_a_send_the_hold_refuses(self):
        doc = self.make_batch(1)[0]

        def a_then_stop(request):
            self.confirm([{'id': str(doc.pk), 'stop': True}])
            return quota()
        self.use(b.DateCoder(agreeing(), view=a_then_stop))
        self.run_dates()
        self.assertEqual(self.states([doc]), [(bulk.NEEDS_DATE, 'stopped')], 'a stopped document waits "hold"')
        found = self.row(doc)['date']['found'] + ([self.row(doc)['date']['suggested']]
                                                   if self.row(doc)['date']['suggested'] else [])
        self.release_and_tick()
        self.assertFalse(Job.objects.filter(encounter=doc, kind=jobs.DATE, idempotency_key__contains=':held:').exists(),
                         'the release read again a document its person had stopped')
        after = self.row(doc)['date']
        self.assertEqual(after['found'] + ([after['suggested']] if after['suggested'] else []), found)


# --- the fourth principle, the server's half: the person's batches still going, from the server ------------------------

@override_settings(BILLING='enforce')
class GoingTests(StopCase):
    """R5-MONEY-1 (MEDIUM): the batch's Stop lived only in the tab that uploaded; after a reload, another tab, a
    sign-in or Choose other files, the view showed only the held files (Dates to confirm), none read or coded, and no
    Stop - every file not stopped one at a time was read, coded and charged. The list now names the person's batches a
    Stop still reaches (going), and {batch, stop} stops every file of one."""

    def test_the_list_names_the_person_s_batches_still_going_and_their_stop_stops_them(self):
        self.pay(4000)
        docs = self.make_batch(3)  # one coded, one held, one still being read
        self.use(agreeing_coder())
        first = jobs.claim_next()
        jobs.run_job(first)
        self.use(b.DateCoder(quota(), view=seeing()))
        jobs.run_job(jobs.claim_next())
        listed = self.client.get('/api/bulk').json()
        self.assertEqual([(item['files'], item['reading'], item['coding'], item['held'])
                          for item in listed.get('going') or []],
                         [(3, 1, 1, 1)], f'the batch is named nowhere a reloaded page reads: {listed.get("going")}')
        batch = listed['going'][0]['batch']
        self.assertEqual(batch, docs[0].user_values['batch'])
        colleague = self.client_for(f.member(self.ws, role=models.Membership.REVIEWER)).get('/api/bulk').json()
        self.assertEqual(colleague['going'], [], 'a colleague is offered another person\'s batch')
        answers = self.confirm([{'batch': batch, 'stop': True}]).json()['results']
        self.assertEqual(sorted(answer['id'] for answer in answers), sorted(str(doc.pk) for doc in docs))
        self.assertEqual([answer['outcome'] for answer in answers], ['stopped'] * 3, answers)
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        maintenance.bulk_sweep()
        self.use(agreeing_coder())
        self.run_all()
        self.assertEqual(self.charges(docs), [0, 0, 0])
        self.assertEqual(self.client.get('/api/bulk').json()['going'], [])


    def test_the_batch_s_stop_answers_for_the_files_it_reaches_and_every_list_read_names_the_batch(self):
        """The batch's Stop answers for its files a Stop still reaches (a file coded through is not told "nothing to
        stop"), and the list's read of one batch names the batches going too (the page's list may show one batch)."""
        from tests.support import rounds as rounds_
        self.pay(4000)
        first = self.make_batch(1)[0]
        batch = first.user_values['batch']
        self.use(agreeing_coder())
        jobs.run_job(jobs.claim_next())  # its date settles: round 1 queued
        self.use(f.FakeCoder(reader=f.succeeded(rounds_.reader_message(rounds_.READER)),
                             checker=f.succeeded(rounds_.checker_message(rounds_.CHECKER))))
        jobs.run_job(jobs.claim_next())  # and it is coded through
        second = self.uploaded(b.note('OFFICE VISIT (synthetic)', 'Patient: Synthetic 9', f'DOS: {SEEN_US}', 'Plan.'),
                               batch=uuid.UUID(batch), name='visit-9.pdf')
        listed = self.client.get(f'/api/bulk?batch={batch}').json()
        self.assertEqual([(item['batch'], item['files'], item['reading']) for item in listed['going']], [(batch, 1, 1)])
        answers = self.confirm([{'batch': batch, 'stop': True}]).json()['results']
        self.assertEqual([(answer['id'], answer['outcome']) for answer in answers], [(str(second.pk), 'stopped')])


# --- the reads' masking, the confirm's role, the earlier document's sentence -------------------------------------------

def too_long():
    """Read A answered and paid, cut at its output limit (stop reason max_tokens): FAILED, too_long, HTTP 200."""
    return fable_client.message_outcome(b.answer_message(NOT_FOUND, stop='max_tokens'), sent=True)


class MaskedRefusalTests(DatesCase):
    """R5-READS-3 (LOW): a busy read hid behind another reason - A's too_long, an old date, the referee's unsure - so
    Read again was not offered and the busy read was never read again."""

    def test_a_busy_read_is_offered_again_beside_any_reason(self):
        for name, coder in (
                ('too_long', b.DateCoder(too_long(), view=busy(529, 'overloaded_error'))),
                ('unsure', b.DateCoder(busy(), view=seeing(), referee=b.ruled(SEEN_ISO, f'DOS: {SEEN_US}', sure=False))),
                ('old', b.DateCoder(b.answered({'date': '2020-01-02', 'quote': 'Patient DOB: 01/02/1960', 'page': 1}),
                                    view=busy(529, 'overloaded_error')))):
            with self.subTest(beside=name):
                enc = self.uploaded(LABELLED, batch=uuid.uuid4())
                self.use(coder)
                self.run_dates()
                row = self.row(enc)['date']
                self.assertEqual((row['reason'], row['again']), (name, True), f'the busy read is never read again: {row}')
                answered = self.confirm([{'id': str(enc.pk), 'read_again': True}]).json()['results'][0]
                self.assertEqual(answered['outcome'], 'reading', answered)
                Job.objects.filter(state=Job.QUEUED).update(state=Job.CANCELLED)


class ViewerSessionTests(ListCase):
    """R5-ACCESS-1 (LOW): a viewer of the session's practice and a reviewer of B was refused 403 for their own batch in
    B, before any document was looked at; each item is now judged in its document's own practice."""

    def test_a_viewer_of_the_session_s_practice_confirms_their_own_batch_in_b(self):
        person = self.reviewer
        models.Membership.objects.create(user=person, workspace=self.other_ws, role=models.Membership.REVIEWER)
        models.Membership.objects.filter(user=person, workspace=self.ws).update(active=False)  # the session: B
        doc = self.uploaded(b.note('B NOTE (synthetic)', 'Seen in clinic.'), batch=uuid.uuid4(),
                            workspace=self.other_ws.pk)
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        while (job := jobs.claim_next()) is not None:
            jobs.run_job(job)
        models.Membership.objects.filter(user=person, workspace=self.ws).update(active=True,
                                                                                role=models.Membership.VIEWER)
        self.assertEqual(self.client.get('/api/session').json()['workspace']['id'], str(self.ws.pk))
        answer = self.confirm([{'id': str(doc.pk), 'service_date': '2026-10-14'}])
        self.assertEqual(answer.status_code, 200, f'refused before any document was looked at: {answer.content[:200]}')
        self.assertEqual(answer.json()['results'][0]['outcome'], 'started')
        only_viewer = self.client_for(f.member(self.ws, role=models.Membership.VIEWER))
        self.assertEqual(self.confirm([{'id': str(doc.pk), 'leave_out': True}], client=only_viewer).status_code, 403,
                         'a person who reviews nowhere is refused as before')


@override_settings(BILLING='enforce')
class EarlierSentenceTests(StopCase):
    """R5-MONEY-3 (LOW): a file already in the practice was answered "Upload it again anyway to code it once more"
    whatever became of the earlier document - held, waiting, stopped - never coded. The sentence is now true in each."""

    def test_the_earlier_document_s_sentence_claims_no_coding(self):
        self.pay(4000)
        from tests.test_bulk_refute3 import labelled
        data = labelled(77)
        self.assertEqual(self.upload(data, batch=uuid.uuid4(), again=None).status_code, 201)
        self.use(b.DateCoder(quota(), view=seeing()))
        self.run_dates()
        refused = self.upload(data, batch=uuid.uuid4(), again=None)
        self.assertEqual(refused.status_code, 409)
        self.assertNotIn('once more', refused.json()['error'], 'said of a document never coded')
        self.assertEqual(refused.json()['error'], bulk.UPLOADED_EARLIER_TEXT)


# --- my own attack on repair 5 (REPAIR-5.md section 5) ------------------------------------------------------------------

class EmptyBatchStopTests(StopCase):
    """R5A-4 (my own attack): a batch's Stop that reached no file answered nothing ({"results": []}), so the page said
    nothing of the Stop the person pressed - a Stop drawn from the page's last read, the batch ended since, or one kept
    under the person's focus (R5A-2). It is answered for the batch now, in the one Stop's words: nothing of it runs -
    or, its files running in a practice where the person is no longer a member, that their role ends it there. And
    R5A-5: the batch's Stop reaches every file a batch takes, not one read of the list's cut."""

    def test_a_batch_s_stop_that_reaches_no_file_says_so_for_the_batch(self):
        self.pay(4000)
        doc = self.make_batch(1)[0]
        batch = doc.user_values['batch']
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        self.run_dates()  # it waits for its date: nothing of the batch runs
        answers = self.confirm([{'batch': batch, 'stop': True}]).json()['results']
        # repair 6: the reason named too (R6-READS-3); repair 7: the batch's own sentence - recorded all the same, it takes
        # no more files (D626 (C); REFUTE-7's R7-READS-3) - an id no file carries yet as well (R7-READS-1)
        self.assertEqual(answers, [{'batch': batch, 'outcome': 'refused', 'reason': 'nothing_to_stop',
                                    'error': BATCH_NOTHING_RUNNING}])
        unknown = str(uuid.uuid4())
        self.assertEqual(self.confirm([{'batch': unknown, 'stop': True}]).json()['results'],
                         [{'batch': unknown, 'outcome': 'refused', 'reason': 'nothing_to_stop',
                           'error': BATCH_NOTHING_RUNNING}])

    def test_a_batch_running_where_the_person_is_no_longer_a_member_is_said_so(self):
        person = self.reviewer
        models.Membership.objects.create(user=person, workspace=self.other_ws, role=models.Membership.REVIEWER)
        doc = self.uploaded(b.note('B NOTE (synthetic)', 'Seen in clinic.'), batch=uuid.uuid4(),
                            workspace=self.other_ws.pk)
        batch = doc.user_values['batch']
        models.Membership.objects.filter(user=person, workspace=self.other_ws).update(active=False)
        answers = self.confirm([{'batch': batch, 'stop': True}]).json()['results']
        self.assertEqual(answers, [{'batch': batch, 'outcome': 'refused', 'reason': 'batch_access',
                                    'error': bulk.ERRORS['batch_access']}],  # repair 6: its own sentence (R6-READS-3)
                         'a batch still read is said to have nothing running')
        self.assertTrue(Job.objects.filter(encounter=doc, state=Job.QUEUED).exists(), 'a Stop out of reach stopped it')

    @override_settings(BULK_FILES_PER_BATCH=3)
    def test_the_batch_s_stop_reaches_every_file_a_batch_takes_whatever_one_list_read_names(self):
        """R5A-5 (my own attack): the batch's Stop took its files at the list's own cut (LIST_LIMIT, the documents one read
        names), not at what a batch takes (settings.BULK_FILES_PER_BATCH): equal then (200 and 200), but a batch larger
        than one read of the list had its first files stopped, the rest read, coded and charged, under "N stopped". Since
        the owner's D636 the list's cut is no copy: a batch's read and its Stop both take the one setting."""
        self.pay(4000)
        docs = self.make_batch(3)  # all three still read for their date
        answers = self.confirm([{'batch': docs[0].user_values['batch'], 'stop': True}]).json()['results']
        self.assertEqual(sorted(answer['id'] for answer in answers if answer['outcome'] == 'stopped'),
                         sorted(str(doc.pk) for doc in docs), answers)
        self.assertFalse(Job.objects.filter(encounter__in=docs, state__in=(Job.QUEUED, Job.RUNNING)).exists())
