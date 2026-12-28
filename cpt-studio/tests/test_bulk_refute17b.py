"""The lead's D820 (brief 7's check, RESULT.json under fable7-check) and D822, for repair 17b - the server's share, each
test failing on a82dd90f0 unless it says it pins what held there too:
  D820 Q1 (4) SERVER-CAUSES: press_check's three causes - 'record', 'text', 'draw' - each refused with a sentence of its
          own, each beginning "Nothing was done" and none claiming what the card showed (C13: on a82dd90f0 one sentence
          for all three, untrue of 'text': "the card did not show this date"); CHECK_EVENT keeps the cause, how the date
          was chosen and the press's numbers - never the text, nor a date;
  D820 Q2 BRING IT BACK - {id, bring_back: true, press, seen}: a left-out document of a person who reviews in its open
          practice reopened as it waited, its card empty (the readings' dates offered again, never filled); an
          immutable encounter.brought_back row with the press's numbers and the milliseconds since the leave-out:
    (2) HELD (BRK-1, HIGH): a file held for a paused reading, left out and brought back, is never read, settled or coded
        by itself - left as stop_document leaves a held file (reason 'stopped', stopped_at set), so no release, sweep or
        tick touches it, before or after the release, a card's own work or not; its card offers Read again; the person's
        next batch is never refused because of it;
    (3) STALE CARD (BRK-2): the leave-out and the bring-back each change what date_read serves (its turns), so a card or
        a left-out page drawn before either is refused 'changed', nothing written;
    (4) BILLING (BRK-3): billing's hold counts a document whose latest left_out / brought_back row is a bring-back; with
        funds short the bring-back is refused with billing's own sentence and changes nothing; the console's line and
        the hold agree at every step (left out, brought back, coded);
    (5) DUPLICATE (BRK-4): refused, naming the document, while a live document of the same bytes exists; the left-out
        sentences and the retry's 409 name Bring it back on the file's page as the way to code it, beside uploading it
        again;
    (6) REFUSAL WORDS (BRK-6): a bring-back of a document no longer left out has its own reason and words, never
        'not_waiting';
    (7) FINDING THEM: the documents list's filter gains Left out (its page cost measured: the same statements as the
        list's other filters, constant in the practice's size); the operator console lists brought_back beside
        left_out;
    RECORD AND LOG, CLOSED PRACTICE, DURABLE (the server's half), WHO (an automated account and a viewer: 403), CONTRACT
    (the client build bumped with the new act; an old page's acts answered 409 client_outdated, never 400).
The page's share (the void press, translation told from staleness, Bring it back drawn and pressed, the narrower room
after a route: D820 Q1 (1)-(3), (5), Q2 (1); D822) is tests/frontend/'s and the browser modules'. Synthetic notes;
DateCoder fakes only - no provider is called; a worker's stage runs only where a test says so."""
import hashlib
import html
import json
import re
import threading
import time
import uuid
from datetime import timedelta
from pathlib import Path

from unittest import mock

from django.conf import settings
from django.db import connection
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import billing, billing_console, bulk, client_contract, console, customer, jobs, maintenance, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import operator as ops
from tests.support import rounds as r
from tests.test_bulk_flow import LABELLED, NOT_FOUND, SEEN_ISO, seeing
from tests.test_bulk_refute4 import DatesCase, quota
from tests.test_bulk_refute16b import PressCase, TYPED, record
from tests.test_cux_client_contract import BULK_FIRST_BUILD
from tests.test_merge_r42_bulk import PLAIN_STATIC

Encounter, Job, Round, AuditEvent = models.Encounter, models.Job, models.CodingRound, models.AuditEvent
ROOT = Path(settings.BASE_DIR)
# written out: the module never reads them from the code
LEFT_OUT, BACK, CHECK, AGAIN, READ = ('encounter.left_out', 'encounter.brought_back', 'bulk.date_send_refused',
                                      'bulk.date_read_again', 'encounter.service_date_read')
NUMBERS = ('drawn', 'entered', 'since_redraw_ms', 'since_fill_ms', 'input', 'pointer', 'repeat')
CAUSES = {  # D820 Q1 (4): each cause its own sentence, each beginning "Nothing was done"
    'record': ('Nothing was done: this date came without the record of how it was chosen and pressed on its card. Reload '
               'the page, then give the date again.'),
    'text': 'Nothing was done: the words sent from Code it did not name this date. Check the date, then press Code it again.',
    'draw': ('Nothing was done: this date was sent from another drawing of the card than the one it was entered on. '
             'Check the date, then press Code it again.'),
}
NOT_LEFT_OUT = 'This document is not left out any more, so it was not brought back. Reload the page.'
# the build that carries Bring it back: repair 17b's (the build of 2026-12-10, release 4.3's) until the merge of release
# 4.3 into lane B kept lane B's build over both (D795, tests/test_cux_client_contract.py) - which carries it too, as
# release 4.5's build (the page warnings) did, release 4.7's (the quote check) did, and the anesthesia build's
# (its surfaces) did - kept over release 4.7's by the merge of main into the anesthesia build (D795) - and Dictation by
# agents', its safety features', its passkeys', and its addenda's and letterhead's did, and the one that shows those
# addenda to the person who bills, the one that codes a note again with them and the one that records a visit did, and
# the one that tells its times in the practice's own time zone does
NEW_BUILD = 'customer-2026-12-31'


def act(words, **changes):
    """The record a card's act sends (D817 (G), D820 Q2): pressed on its second drawing 180 ms after the page drew it
    anew, by a touch, no date in a box, no chip's fill - and the button's own words."""
    return {'drawn': 2, 'entered': None, 'since_redraw_ms': 180, 'since_fill_ms': None, 'event': 'pointerup',
            'pointer': 'touch', 'repeat': False, 'text': words, **changes}


class Posting:
    """A page's acts, posted as the page posts them (each its own item, its seen as served)."""

    def post_item(self, item, client=None):
        answer = (client or self.client).post('/api/bulk/dates', data=json.dumps({'items': [item]}),
                                              content_type='application/json')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()['results'][0]

    def served(self, enc, client=None):
        answer = (client or self.client).get(f'/api/encounters/{enc.pk}')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()

    def leave_out(self, enc, seen=None, client=None):
        return self.post_item({'id': str(enc.pk), 'leave_out': True, 'press': act("Don't code it"),
                               'seen': seen if seen is not None else self.served(enc, client)['date_read']}, client=client)

    def bring_back(self, enc, seen=None, client=None, **press):
        return self.post_item({'id': str(enc.pk), 'bring_back': True, 'press': act('Bring it back', **press),
                               'seen': seen if seen is not None else self.served(enc, client)['date_read']}, client=client)

    def state_of(self, enc):
        enc = Encounter.objects.get(pk=enc.pk)
        read = enc.user_values.get(bulk.DATE_READ_KEY) or {}
        return (enc.state, enc.user_values.get('service_date'), read.get('reason'), enc.stopped_at is not None,
                Round.objects.filter(encounter=enc).exists())


# --- D820 Q1 (4), C13: the server's refusal per cause ------------------------------------------------------------------

class ServerCausesTests(PressCase):
    def test_each_cause_is_refused_in_its_own_words_each_beginning_nothing_was_done_and_none_saying_what_the_card_showed(self):
        sends = {'record': {'chosen': 'typed'}, 'text': {'chosen': 'typed', 'press': record(TYPED, text='Code it')},
                 'draw': {'chosen': 'typed', 'press': record(TYPED, entered=2, drawn=3)}}
        said = {}
        for cause, item in sends.items():
            with self.subTest(cause=cause):
                enc, seen = self.waiting()
                answer = self.confirm(id=str(enc.pk), service_date=TYPED, seen=seen, **item)
                self.assertEqual((answer['outcome'], answer.get('reason')), ('refused', 'unchecked'), answer)
                said[cause] = answer.get('error')
                self.assertEqual(said[cause], CAUSES[cause], f'{cause}: not refused in its own words')
                self.assertTrue(said[cause].startswith('Nothing was done'), said[cause])
                for claim in ('the card did not show', 'the card showed', 'was shown'):
                    self.assertNotIn(claim, said[cause], f'{cause}: the sentence claims what the card showed')
                self.untouched(enc, cause)
                [row] = AuditEvent.objects.filter(encounter=enc, event=CHECK)
                self.assertEqual(sorted(row.data), sorted(['check', 'chosen', *NUMBERS] if cause != 'record' else ['check', 'chosen']),
                                 f'{cause}: the refusal\'s record holds more or less than its cause, the choice and the numbers: {row.data}')
                self.assertEqual(row.data['check'], cause)
                self.assertNotIn(TYPED, json.dumps(row.data))
                self.assertNotIn('Nov 14', json.dumps(row.data))
                self.assertNotIn('text', row.data)
        self.assertEqual(len(set(said.values())), 3, f'the causes share a sentence: {said}')


# --- D820 Q2 (2), BRK-1 (HIGH): a brought-back file is never read, settled or coded by itself -------------------------

class HeldTests(Posting, DatesCase):
    def held(self, batch=None):
        """A batch file held for a paused reading (the provider's spend limit set a hold): NEEDS_DATE, reason 'hold'."""
        enc = self.uploaded(LABELLED, batch=batch or uuid.uuid4())
        self.use(b.DateCoder(quota(), view=seeing()))
        self.run_dates()
        self.assertEqual(self.settled_with(enc)[0::3], (bulk.NEEDS_DATE, 'hold'), 'control: the file is held')
        self.assertTrue(jobs.standing_holds().exists(), 'control: a hold stands')
        return enc

    def nothing_by_itself(self, enc, what):
        """Every automatic path run - the release's tick, the bulk sweep, the daily run, every date job - and the file is
        as the bring-back left it: waiting for a person, no date, no round, no date job queued."""
        maintenance.bulk_sweep()
        maintenance.run_daily()
        self.use(b.DateCoder(b.answered({'date': SEEN_ISO, 'quote': 'Seen.', 'page': 1}), view=seeing()))
        self.run_dates()
        state, day, reason, stopped, coded = self.state_of(enc)
        self.assertEqual((state, day, coded), (bulk.NEEDS_DATE, None, False), f'{what}: the brought-back file was read, settled or coded by itself')
        self.assertFalse(Job.objects.filter(encounter=enc, state__in=(Job.QUEUED, Job.RUNNING)).exists(), f'{what}: a job of it is queued')
        self.assertFalse(AuditEvent.objects.filter(encounter=enc, event__in=(READ, AGAIN)).exists(),
                         f'{what}: it was read again or settled')

    def test_brk1_a_held_file_left_out_and_brought_back_is_never_read_or_coded_by_the_release_or_any_tick(self):
        enc = self.held()
        self.assertEqual(self.leave_out(enc)['outcome'], 'left_out')
        self.assertEqual(self.bring_back(enc)['outcome'], 'brought_back')
        state, day, reason, stopped, coded = self.state_of(enc)
        self.assertEqual((state, reason, stopped), (bulk.NEEDS_DATE, 'stopped', True),
                         'the held file brought back is not left as a Stop leaves a held file')
        self.assertFalse(bulk.held(Encounter.objects.get(pk=enc.pk)), 'the release would read it again')
        doc = self.served(enc)
        self.assertEqual((doc['date_read']['reason'], doc['date_read']['again']), ('stopped', True), 'its card offers no Read again')
        self.assertEqual(doc['progress']['busy'], False)
        self.nothing_by_itself(enc, 'before the release')
        self.release_and_tick()
        self.nothing_by_itself(enc, 'after the release')

    def test_brk1b_brought_back_after_the_release_it_is_never_read_at_the_next_tick(self):
        enc = self.held()
        self.assertEqual(self.leave_out(enc)['outcome'], 'left_out')
        self.release_and_tick()
        self.assertIsNone(jobs.claim_next(), 'control: the release reads no file left out')
        self.assertEqual(self.bring_back(enc)['outcome'], 'brought_back')
        self.nothing_by_itself(enc, 'brought back after the release')

    def test_brk1c_a_file_a_person_took_over_from_its_card_is_never_read_by_itself_either(self):
        enc = self.held()
        values = dict(Encounter.objects.get(pk=enc.pk).user_values)
        values[bulk.CARD_KEY] = {'act': 'date', 'by': str(self.reviewer.pk), 'at': timezone.now().isoformat(timespec='seconds')}
        Encounter.objects.filter(pk=enc.pk).update(user_values=values)
        self.assertEqual(self.leave_out(enc)['outcome'], 'left_out')
        self.assertEqual(self.bring_back(enc)['outcome'], 'brought_back')
        self.nothing_by_itself(enc, 'a card\'s own work, before the release')
        self.release_and_tick()
        self.nothing_by_itself(enc, 'a card\'s own work, after the release')

    def test_the_data_any_earlier_release_reads_shows_it_stopped(self):
        """A switch-back's release reads reason 'hold' and stopped_at: the bring-back's data is a Stop's in both."""
        enc = self.held()
        self.leave_out(enc)
        self.bring_back(enc)
        found = Encounter.objects.get(pk=enc.pk)
        self.assertNotEqual(found.user_values[bulk.DATE_READ_KEY].get('reason'), 'hold')
        self.assertIsNotNone(found.stopped_at)
        self.assertFalse(bulk._held_files().filter(pk=enc.pk).exists())

    def test_a_file_not_held_brought_back_waits_as_it_waited(self):
        """Pins the other side: a file that waited for any other reason waits for it again - nothing stopped."""
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        enc = self.uploaded(b.note('OFFICE NOTE N (synthetic)', 'Seen.'), batch=uuid.uuid4())
        self.run_dates()
        self.assertEqual(self.leave_out(enc)['outcome'], 'left_out')
        self.assertEqual(self.bring_back(enc)['outcome'], 'brought_back')
        self.assertEqual(self.state_of(enc), (bulk.NEEDS_DATE, None, 'no_date', False, False))
        self.nothing_by_itself(enc, 'a file with no date found')


class HeldOneBatchTests(Posting, DatesCase):
    one_batch_rule = True  # the owner's D636 as it runs

    def test_brk1d_the_person_s_next_batch_is_never_refused_because_of_a_brought_back_file(self):
        enc = self.uploaded(LABELLED, batch=uuid.uuid4())
        self.use(b.DateCoder(quota(), view=seeing()))
        self.run_dates()
        self.leave_out(enc)
        self.assertEqual(self.bring_back(enc)['outcome'], 'brought_back')
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        maintenance.bulk_sweep()
        self.assertFalse(Job.objects.filter(encounter=enc, kind=jobs.DATE, state=Job.QUEUED).exists())
        answer = self.upload(b.note('ANOTHER VISIT (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.', 'Seen.'),
                             batch=uuid.uuid4(), again=None)
        self.assertEqual(answer.status_code, 201, f'the next batch was refused because of the brought-back file: {answer.content[:300]}')


# --- D820 Q2 (3), BRK-2: a new drawing at the leave-out and at the bring-back -----------------------------------------

class StaleCardTests(Posting, PressCase):
    def test_brk2_date_read_as_served_differs_before_the_leave_out_while_left_out_and_after_the_bring_back(self):
        enc, before = self.waiting()
        self.assertEqual(self.leave_out(enc, seen=before)['outcome'], 'left_out')
        left = self.served(enc)['date_read']
        self.assertEqual(self.bring_back(enc, seen=left)['outcome'], 'brought_back')
        after = self.served(enc)['date_read']
        self.assertNotEqual(before, left, 'the left-out page shows the waiting card\'s drawing')
        self.assertNotEqual(left, after, 'the card brought back shows the left-out page\'s drawing')
        self.assertNotEqual(before, after, 'the card brought back shows the drawing before the leave-out')
        self.assertEqual([before['turns'], left['turns'], after['turns']], [0, 1, 2])

    def test_brk2_every_act_of_a_card_drawn_before_the_leave_out_is_refused_changed_after_the_bring_back(self):
        enc, before = self.waiting()
        self.assertEqual(self.leave_out(enc, seen=before)['outcome'], 'left_out')
        self.assertEqual(self.bring_back(enc)['outcome'], 'brought_back')
        rows = AuditEvent.objects.filter(encounter=enc).count()
        for what, item in (('Code it', {'service_date': '2026-09-12', 'chosen': 'suggested',
                                        'press': record('2026-09-12', drawn=1, entered=1, since_redraw_ms=None, since_fill_ms=2400)}),
                           ("Don't code it", {'leave_out': True, 'press': act("Don't code it")}),
                           ('Read again', {'read_again': True, 'press': act('Read again')})):
            with self.subTest(act=what):
                answer = self.confirm(id=str(enc.pk), seen=before, **item)
                self.assertEqual(answer.get('reason'), 'changed', f'{what}: a card drawn before the leave-out was taken: {answer}')
                self.assertEqual(self.state_of(enc)[:2], (bulk.NEEDS_DATE, None), what)
        self.assertEqual(AuditEvent.objects.filter(encounter=enc).count(), rows, 'a refused act wrote a row')

    def test_brk2_a_bring_back_from_a_left_out_page_drawn_before_an_earlier_bring_back_is_refused_changed(self):
        enc, seen = self.waiting()
        self.assertEqual(self.leave_out(enc, seen=seen)['outcome'], 'left_out')
        stale = self.served(enc)['date_read']  # tab C's left-out page, drawn now
        self.assertEqual(self.bring_back(enc, seen=stale)['outcome'], 'brought_back')
        self.assertEqual(self.leave_out(enc)['outcome'], 'left_out')  # left out again, deliberately
        answer = self.bring_back(enc, seen=stale)
        self.assertEqual(answer.get('reason'), 'changed', f'a stale Bring it back was taken: {answer}')
        self.assertEqual(self.state_of(enc)[0], bulk.LEFT_OUT)
        self.assertEqual(AuditEvent.objects.filter(encounter=enc, event=BACK).count(), 1)


# --- D820 Q2 (4), BRK-3: the billing hold restored; the console and the hold agree --------------------------------

@override_settings(BILLING='enforce')
class BillingTests(Posting, DatesCase):
    def agree(self, account, enc, held, what):
        """billing's hold and the console's line read one fact the same way."""
        holds = billing._held_documents(account.pk).filter(encounter_id=enc.pk).exists()
        line = billing_console.encounter_line(Encounter.objects.get(pk=enc.pk))['text']
        self.assertEqual(holds, held, f'{what}: billing\'s hold of the file: {holds}')
        self.assertEqual(line.startswith('Not charged'), not held, f'{what}: the console says {line!r} while billing holds it: {holds}')
        return line

    def test_brk3_the_bring_back_restores_the_hold_and_with_funds_short_is_refused_with_billing_s_sentence(self):
        from tests.test_bulk_refute3 import MoneyCase
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        account = billing.account_for(self.ws, create=True)
        batch = uuid.uuid4()
        a = self.uploaded(b.note('OFFICE NOTE A (synthetic)', 'Seen.'), batch=batch, again=None)
        bb = self.uploaded(b.note('OFFICE NOTE B (synthetic)', 'Seen.'), batch=batch, again=None)
        self.run_dates()
        price = billing.figures(account).price_cents
        self.assertEqual(billing.figures(account).held_cents, 2 * price, 'control: both waiting files held')
        self.agree(account, a, True, 'waiting')
        self.assertEqual(self.upload(b.note('OFFICE NOTE C (synthetic)', 'Seen.'), batch=batch, again=None).status_code, 409,
                         'control: a third upload is refused for funds')
        self.assertEqual(self.leave_out(a)['outcome'], 'left_out')
        self.agree(account, a, False, 'left out')
        c = self.upload(b.note('OFFICE NOTE C (synthetic)', 'Seen.'), batch=batch, again=None)
        self.assertEqual(c.status_code, 201, 'control: the third upload admitted against the released hold')
        refused = self.bring_back(a)
        self.assertEqual((refused['outcome'], refused.get('billing')), ('refused', billing.NO_FUNDS), refused)
        # restated for the lead's D827 (E), R18-MONEY-1: billing's code, its reason in words naming the bring-back - its
        # own sentences speak of uploads and retries, which no left-out page offers (tests/test_bulk_refute18.py); and for
        # D836 (C), R19-MONEY-1: those words true at the file's stored price (tests/test_bulk_refute19.py)
        self.assertIn(refused['error'], (bulk.ERRORS['back_funds'], bulk.ERRORS['back_bill'], bulk.ERRORS['back_bill_prepaid']),
                      'not billing\'s reason in the bring-back\'s words')
        self.assertEqual(self.state_of(a)[0], bulk.LEFT_OUT, 'a refused bring-back changed the document')
        self.assertFalse(AuditEvent.objects.filter(encounter=a, event=BACK).exists(), 'a refused bring-back wrote its row')
        self.agree(account, a, False, 'refused for funds')
        MoneyCase.pay(self, 4 * price)
        self.assertEqual(self.bring_back(a)['outcome'], 'brought_back')
        self.assertEqual(billing.figures(account).held_cents, 3 * price, 'the brought-back file is not held again')
        line = self.agree(account, a, True, 'brought back')
        self.assertIn('held until its date of service is known', line)
        answer = self.post_item({'id': str(a.pk), 'service_date': SEEN_ISO, 'chosen': 'typed', 'press': b.press(SEEN_ISO),
                                 'seen': self.served(a)['date_read']})
        self.assertEqual(answer['outcome'], 'started', answer)
        self.agree(account, a, True, 'coded')
        self.assertEqual(billing.figures(account).held_cents, 3 * price)
        self.assertEqual(self.leave_out(bb)['outcome'], 'left_out')  # and a file left out again holds nothing
        self.agree(account, bb, False, 'the other left out')

    def test_left_out_brought_back_and_left_out_again_holds_nothing(self):
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        from tests.test_bulk_refute3 import MoneyCase
        MoneyCase.pay(self, 4000)
        account = billing.account_for(self.ws, create=True)
        a = self.uploaded(b.note('OFFICE NOTE R (synthetic)', 'Seen.'), batch=uuid.uuid4(), again=None)
        self.run_dates()
        for step, act_, held in (('left out', self.leave_out, False), ('brought back', self.bring_back, True),
                                 ('left out again', self.leave_out, False), ('brought back again', self.bring_back, True)):
            self.assertIn(act_(a)['outcome'], ('left_out', 'brought_back'), step)
            self.agree(account, a, held, step)


# --- D820 Q2 (5), BRK-4: one live document per file ---------------------------------------------------------------

@override_settings(BILLING='enforce')
class DuplicateTests(Posting, DatesCase):
    def test_brk4_a_bring_back_is_refused_naming_the_live_document_of_the_same_bytes(self):
        from tests.test_bulk_refute3 import MoneyCase
        MoneyCase.pay(self, 4000)
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        data = b.note('OFFICE NOTE X (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.', 'Seen.')
        x = self.uploaded(data, batch=uuid.uuid4(), again=None)
        self.run_dates()
        self.assertEqual(self.leave_out(x)['outcome'], 'left_out')
        retry = self.client.post(f'/api/encounters/{x.pk}/retry', data='{}', content_type='application/json')
        self.assertEqual(retry.status_code, 409)
        self.assertIn('Bring it back', retry.json()['error'], 'the retry\'s 409 does not name Bring it back')
        answer = self.upload(data, batch=uuid.uuid4(), again=None)
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        y = Encounter.objects.get(pk=answer.json()['id'])
        Encounter.objects.filter(pk=y.pk).update(title='Synthetic copy Y')
        self.run_dates()
        refused = self.bring_back(x)
        self.assertEqual((refused['outcome'], refused.get('reason'), refused.get('document')), ('refused', 'duplicate', str(y.pk)),
                         f'two live documents of one file: {refused}')
        # restated for the lead's D827 (E), R18-PAGEMERGE-3 (b): named by its id, which the page links - never by a title,
        # which a file uploaded again shares with the left-out page's own heading (tests/test_bulk_refute18.py)
        self.assertNotIn('Synthetic copy Y', refused['error'])
        self.assertIn('as another document', refused['error'], 'the refusal does not say a live document of the file is there')
        self.assertEqual(self.state_of(x)[0], bulk.LEFT_OUT)
        self.assertFalse(AuditEvent.objects.filter(encounter=x, event=BACK).exists())
        outs = [self.post_item({'id': str(enc.pk), 'service_date': SEEN_ISO, 'chosen': 'typed', 'press': b.press(SEEN_ISO),
                                'seen': self.served(enc)['date_read']})['outcome'] for enc in (x, y)]
        self.assertEqual(outs, ['refused', 'started'])
        self.assertEqual(Round.objects.filter(encounter__in=[x, y]).count(), 1, 'one file coded twice')

    def test_with_the_copy_left_out_too_the_first_is_brought_back_and_a_later_upload_is_told_it_is_there(self):
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        from tests.test_bulk_refute3 import MoneyCase
        MoneyCase.pay(self, 4000)
        data = b.note('OFFICE NOTE Z (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.', 'Seen.')
        x = self.uploaded(data, batch=uuid.uuid4(), again=None)
        self.run_dates()
        self.leave_out(x)
        y = Encounter.objects.get(pk=self.upload(data, batch=uuid.uuid4(), again=None).json()['id'])
        self.run_dates()
        self.assertEqual(self.leave_out(y)['outcome'], 'left_out')
        self.assertEqual(self.bring_back(x)['outcome'], 'brought_back', 'no live copy: the bring-back refused')
        self.assertEqual(self.bring_back(y).get('reason'), 'duplicate')
        third = self.upload(data, batch=uuid.uuid4(), again=None)
        self.assertEqual((third.status_code, third.json()['details'].get('bulk'), third.json()['details'].get('document')),
                         (409, 'uploaded_earlier', str(x.pk)))


class LeftOutWordsTests(SimpleTestCase):
    def test_brk4_the_left_out_sentences_name_bring_it_back_on_its_page_beside_uploading_again(self):
        for name, words in (('the page\'s message', bulk.MESSAGES[bulk.LEFT_OUT]), ('the blocker', bulk.BLOCKERS[bulk.LEFT_OUT]),
                            ('the retry\'s 409', bulk.RETRY_REFUSED[bulk.LEFT_OUT])):
            with self.subTest(name):
                self.assertRegex(words, r'[Bb]ring it back', f'{name} does not name Bring it back: {words}')
                self.assertIn('page', words)
                self.assertRegex(words, r'upload(s|ing)? it again|upload the file again', f'{name} no longer says it can be uploaded again')


# --- D820 Q2 (6), BRK-6: its own refusal reason and words ---------------------------------------------------------

class RefusalWordsTests(Posting, DatesCase):
    def test_brk6_a_second_tab_s_bring_back_is_refused_in_its_own_words_never_not_waiting(self):
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        enc = self.uploaded(b.note('OFFICE NOTE T (synthetic)', 'Seen.'), batch=uuid.uuid4())
        self.run_dates()
        self.assertEqual(self.leave_out(enc)['outcome'], 'left_out')
        seen = self.served(enc)['date_read']
        self.assertEqual(self.bring_back(enc, seen=seen)['outcome'], 'brought_back')
        second = self.bring_back(enc, seen=seen)
        self.assertEqual((second['outcome'], second.get('reason'), second.get('error')), ('refused', 'not_left_out', NOT_LEFT_OUT),
                         second)
        self.assertNotIn('waiting', second['error'])
        self.assertEqual(self.state_of(enc)[0], bulk.NEEDS_DATE)
        self.assertEqual(AuditEvent.objects.filter(encounter=enc, event=BACK).count(), 1)


# --- RECORD AND LOG, WHO, CLOSED PRACTICE -----------------------------------------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)  # the console's pages, served with the plain static files
class RecordTests(Posting, DatesCase):
    def left_out_file(self, words='OFFICE NOTE L (synthetic)'):
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        enc = self.uploaded(b.note(words, f'Reference {uuid.uuid4().hex[:10]}.', 'Seen.'), batch=uuid.uuid4())
        self.run_dates()
        self.assertEqual(self.leave_out(enc)['outcome'], 'left_out')
        return enc

    def test_a_bring_back_s_row_carries_its_press_s_numbers_and_the_time_since_the_leave_out_never_a_date_or_words(self):
        enc = self.left_out_file()
        answer = self.bring_back(enc, drawn=3, entered=None, since_redraw_ms=None, since_fill_ms=None, event='keydown',
                                 pointer='', repeat=True, text='Anything at all')
        self.assertEqual(answer, {'id': str(enc.pk), 'outcome': 'brought_back'})
        [row] = AuditEvent.objects.filter(encounter=enc, event=BACK)
        self.assertEqual({key: row.data.get(key, 'missing') for key in NUMBERS},
                         {'drawn': 3, 'entered': None, 'since_redraw_ms': None, 'since_fill_ms': None, 'input': 'keydown',
                          'pointer': '', 'repeat': True})
        self.assertTrue(isinstance(row.data.get('since_left_out_ms'), int) and row.data['since_left_out_ms'] >= 0, row.data)
        # + its turn, its place among the document's leave-outs and bring-backs (the lead's D827 (C))
        self.assertEqual(sorted(row.data), sorted([*NUMBERS, 'since_left_out_ms', 'turn']), row.data)
        self.assertEqual(row.data['turn'], 2)
        self.assertEqual((row.actor_id, row.workspace_id), (self.reviewer.pk, enc.workspace_id))
        self.assertFalse(re.search(r'\d{4}-\d{2}-\d{2}|Anything|Bring it back', json.dumps(row.data)), row.data)
        self.assertFalse(AuditEvent.objects.filter(encounter=enc, event=CHECK).exists(), 'a bring-back judged as a date send')
        self.assertEqual(self.state_of(enc)[0], bulk.NEEDS_DATE)

    def test_a_bring_back_of_another_shape_is_refused_400_and_nothing_is_written(self):
        enc = self.left_out_file()
        seen = self.served(enc)['date_read']
        whole = act('Bring it back')
        bad = [{'id': str(enc.pk), 'bring_back': True, 'seen': seen},  # no record
               {'id': str(enc.pk), 'bring_back': True, 'press': whole},  # no seen
               {'id': str(enc.pk), 'bring_back': False, 'press': whole, 'seen': seen},
               {'id': str(enc.pk), 'bring_back': 'yes', 'press': whole, 'seen': seen},
               {'id': str(enc.pk), 'bring_back': True, 'press': {**whole, 'drawn': 0}, 'seen': seen},
               {'id': str(enc.pk), 'bring_back': True, 'press': {**whole, 'extra': 1}, 'seen': seen},
               {'id': str(enc.pk), 'bring_back': True, 'press': whole, 'seen': 'x'},
               {'id': str(enc.pk), 'bring_back': True, 'leave_out': True, 'press': whole, 'seen': seen},
               {'id': str(enc.pk), 'bring_back': True, 'service_date': SEEN_ISO, 'press': whole, 'seen': seen}]
        for item in bad:
            with self.subTest(item=sorted(item)):
                answer = self.client.post('/api/bulk/dates', data=json.dumps({'items': [item]}), content_type='application/json')
                self.assertEqual(answer.status_code, 400, answer.content[:300])
        self.assertEqual(self.state_of(enc)[0], bulk.LEFT_OUT)
        self.assertFalse(AuditEvent.objects.filter(encounter=enc, event=BACK).exists())

    def test_who_an_automated_account_and_a_viewer_are_refused_403_and_the_document_stays_left_out(self):
        enc = self.left_out_file()
        item = {'id': str(enc.pk), 'bring_back': True, 'press': act('Bring it back'), 'seen': self.served(enc)['date_read']}
        for who in (self.agent, self.viewer):
            with self.subTest(who=who.username):
                answer = self.client_for(who).post('/api/bulk/dates', data=json.dumps({'items': [item]}),
                                                   content_type='application/json')
                self.assertEqual(answer.status_code, 403, answer.content[:300])
        self.assertEqual(self.state_of(enc)[0], bulk.LEFT_OUT)
        # a viewer here who reviews in another practice of theirs: refused for this practice, nothing done
        other = f.workspace('Synthetic other practice (back)')
        models.Membership.objects.create(user=self.viewer, workspace=other, role=models.Membership.REVIEWER, active=True)
        answer = self.client_for(self.viewer).post('/api/bulk/dates', data=json.dumps({'items': [item]}),
                                                   content_type='application/json')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        self.assertEqual(answer.json()['results'][0]['error'], bulk.ERRORS['access'])
        self.assertEqual(self.state_of(enc)[0], bulk.LEFT_OUT)

    def test_closed_practice_the_bring_back_is_refused_closed_and_the_page_is_told_the_practice_is_closed(self):
        enc = self.left_out_file()
        before = self.served(enc)['date_read']
        models.Workspace.objects.filter(pk=enc.workspace_id).update(closed_at=timezone.now())
        after = self.served(enc)['date_read']
        self.assertEqual(after['reason'], 'closed', 'the page cannot tell the practice is closed')
        # the page drawn before the practice closed, and the page as it is served now (a press on a page drawn in the
        # closed practice is refused for the practice, never let through because it shows the document as it stands)
        for when, seen in (('drawn before it closed', before), ('drawn after it closed', after)):
            with self.subTest(when=when):
                answer = self.bring_back(enc, seen=seen)
                self.assertEqual((answer['outcome'], answer.get('error')), ('refused', bulk.ERRORS['closed']), answer)
                self.assertEqual(self.state_of(enc)[0], bulk.LEFT_OUT)
                self.assertFalse(AuditEvent.objects.filter(encounter=enc, event=BACK).exists())

    def test_the_console_lists_brought_back_beside_left_out_with_its_numbers_and_the_history_shows_neither(self):
        enc = self.left_out_file()
        self.assertEqual(self.bring_back(enc, event='keydown', pointer='')['outcome'], 'brought_back')
        operator = ops.admin_client(f.user(f'platform-operator-{uuid.uuid4().hex[:8]}'))
        text = html.unescape(re.sub(r'\s+', ' ', operator.get('/ops/activity?kind=bulk').content.decode()))
        self.assertIn('Left out: not coded', text)
        self.assertIn('Brought back: its date of service asked for again', text, 'the console does not list the bring-back')
        self.assertRegex(text, r'drawn 2 · since_redraw_ms 180 · input keydown · repeat False · since_left_out_ms \d+',
                         'the bring-back is listed without its numbers')
        self.assertNotIn('Bring it back', text)
        self.assertIn(BACK, console.KINDS['bulk'][1])
        sends = html.unescape(re.sub(r'\s+', ' ', operator.get('/ops/activity?kind=sends').content.decode()))
        self.assertNotIn('Brought back', sends)
        history = ' '.join(item['text'] for item in self.served(enc)['activity'])
        self.assertNotIn('left out', history.lower())
        self.assertNotIn('brought back', history.lower(), 'the History shows the bring-back but not the leave-out')


# --- DURABLE (the server's half): no finish, no timer ------------------------------------------------------------------

class DurableTests(Posting, DatesCase):
    one_batch_rule = True

    def test_after_400_days_of_the_daily_run_a_fresh_sign_in_and_a_finished_batch_it_is_still_offered_and_brought_back(self):
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        batch = uuid.uuid4()
        enc = self.uploaded(b.note('OFFICE NOTE D (synthetic)', 'Seen.'), batch=batch)
        self.run_dates()
        self.assertEqual(self.leave_out(enc)['outcome'], 'left_out')
        self.assertEqual(bulk._batches(self.reviewer), [], 'control: its one-file batch has finished (D636)')
        later = timezone.now() + timedelta(days=400)
        maintenance.bulk_sweep()
        maintenance.run_daily(now=later)
        fresh = self.client_for(self.reviewer)  # a fresh sign-in
        doc = self.served(enc, fresh)
        self.assertEqual((doc['state'], doc['permissions']['can_review']), (bulk.LEFT_OUT, True))
        self.assertNotEqual(doc['date_read']['reason'], 'closed')
        self.assertEqual(self.bring_back(enc, client=fresh)['outcome'], 'brought_back')


# --- D820 Q2 (7): finding them - the documents list's Left out, its cost measured -----------------------------------

@override_settings(STORAGES=PLAIN_STATIC)
class LeftOutFilterTests(Posting, DatesCase):
    def test_the_documents_list_shows_just_the_left_out_files_read_from_the_server_and_recorded(self):
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        left = self.uploaded(b.note('OFFICE NOTE F1 (synthetic)', 'Seen.'), batch=uuid.uuid4())
        waiting = self.uploaded(b.note('OFFICE NOTE F2 (synthetic)', 'Seen.'), batch=uuid.uuid4())
        self.run_dates()
        self.leave_out(left)
        answer = self.client.get('/api/encounters?list=documents&state=left_out')
        self.assertEqual(answer.status_code, 200, f'the documents list has no Left out filter: {answer.content[:200]}')
        listed = answer.json()
        self.assertEqual(([row['id'] for row in listed['encounters']], listed['total']), ([str(left.pk)], 1))
        self.assertEqual(listed['encounters'][0]['state'], bulk.LEFT_OUT)
        record_ = models.AccessRecord.objects.filter(view='member.list').latest('created_at')
        self.assertEqual(record_.encounter_ids, [str(left.pk)], 'the filtered read is not recorded naming the document')
        self.assertEqual(self.client.get('/api/encounters?list=queue&state=left_out').status_code, 400,
                         'the filter is the documents list\'s alone')
        self.assertIn(bulk.LEFT_OUT, customer.FILTER_STATES)
        self.assertNotIn(str(waiting.pk), [row['id'] for row in listed['encounters']])

    def test_its_page_costs_what_the_other_filters_cost_and_the_same_at_51_and_5000_documents(self):
        from tests.test_lists import bulk_practice, membership_of
        from tests.test_read_audit import member_client
        counted = {}
        for name, size in (('small', 51), ('large', 5000)):
            ws = f.workspace(f'Synthetic {name} practice (left out)')
            user = f.member(ws)
            made = bulk_practice(ws, user, size, queue_every=3)
            no_round = [enc.pk for n, enc in enumerate(made) if n % 3][:60]
            Encounter.objects.filter(pk__in=no_round[:30]).update(state=bulk.LEFT_OUT, user_values={bulk.BATCH_KEY: str(uuid.uuid4())})
            Encounter.objects.filter(pk__in=no_round[30:]).update(state=bulk.NEEDS_DATE, user_values={bulk.BATCH_KEY: str(uuid.uuid4())})
            client = member_client(user)
            for state in ('left_out', 'needs_date', 'ready'):
                with CaptureQueriesContext(connection) as seen:
                    answer = client.get(f'/api/encounters?list=documents&state={state}')
                self.assertEqual(answer.status_code, 200)
                counted[(name, state)] = len(seen.captured_queries)
                if state == 'left_out':
                    self.assertEqual(answer.json()['total'], min(30, len(no_round)), name)
            membership = membership_of(user)
            with CaptureQueriesContext(connection) as seen:
                customer.list_page(membership, 'documents', state='left_out')
            counted[(name, 'builder')] = len(seen.captured_queries)
        print(f'\nLeft out filter statements: {counted}')
        # (the 'ready' filter's large page has a page after it, so it pays the list's COUNT: recorded, not compared)
        for state in ('left_out', 'needs_date', 'builder'):
            self.assertEqual(counted[('small', state)], counted[('large', state)], f'{state}: grows with the practice')
        self.assertEqual(counted[('large', 'left_out')], counted[('large', 'needs_date')], 'Left out costs more than Need your date')
        self.assertLessEqual(counted[('large', 'left_out')], 13)
        self.assertLessEqual(counted[('large', 'builder')], 4)


# --- CONTRACT: the client build bumped with the new act -----------------------------------------------------------

class ContractTests(Posting, DatesCase):
    def test_the_build_moved_with_the_new_act_and_an_old_page_s_acts_are_answered_409_never_400(self):
        self.assertEqual(client_contract.VERSION, NEW_BUILD)
        # (pinned together: a change to what a card's press sends moves the build in the same change)
        self.assertEqual(bulk.PRESS_KEYS, ('drawn', 'entered', 'since_redraw_ms', 'since_fill_ms', 'event', 'pointer', 'repeat', 'text'))
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        enc = self.uploaded(b.note('OFFICE NOTE K (synthetic)', 'Seen.'), batch=uuid.uuid4())
        self.run_dates()
        seen = self.served(enc)['date_read']
        old = self.client_for(self.reviewer)
        old.defaults[client_contract.WSGI_KEY] = BULK_FIRST_BUILD  # the bulk upload's first build (never installed)
        for item in ({'id': str(enc.pk), 'bring_back': True, 'press': act('Bring it back'), 'seen': seen},
                     {'id': str(enc.pk), 'leave_out': True, 'press': act("Don't code it"), 'seen': seen},
                     {'id': str(enc.pk), 'service_date': SEEN_ISO, 'chosen': 'typed', 'press': b.press(SEEN_ISO), 'seen': seen}):
            with self.subTest(item=sorted(item)):
                answer = old.post('/api/bulk/dates', data=json.dumps({'items': [item]}), content_type='application/json')
                self.assertEqual((answer.status_code, answer.json().get('error_code')), (409, 'client_outdated'))
        self.assertEqual(self.state_of(enc)[0], bulk.NEEDS_DATE)


# --- D820 Q2 (5) at one moment: two acts on one file's bytes at once ------------------------------------------------

class OneLiveDocumentRaceTests(r.CustomerCase, TransactionTestCase):
    """D820 (5) at one moment (my own attack, kept): two left-out copies of one file brought back by two people at once, and
    a bring-back racing another person's upload of the same bytes - each act's check held open 0.5 s so the two overlap:
    one live document of the file whatever the order (the practice's lock on the bytes, as intake takes it). Two PEOPLE,
    with billing off: one person's two tabs are taken one after the other by their membership's own lock, and billing's
    account lock takes two bring-backs one after the other when it is on - neither holds two people's acts while billing
    is off, so the bytes lock alone is what this measures (its mutant survived the first form, one person's two tabs)."""
    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)
        self.second = f.member(self.ws)  # a second person who reviews in the practice
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))

    def run_dates(self):
        while (job := jobs.claim_next()) is not None:
            jobs.run_job(job)

    def made(self, data):
        answer = b.upload(self.client, data, batch=uuid.uuid4(), workspace=self.ws.pk)
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        self.run_dates()
        return models.Encounter.objects.get(pk=answer.json()['id'])

    def post(self, client, item):
        answer = client.post('/api/bulk/dates', data=json.dumps({'items': [item]}), content_type='application/json')
        return answer.json()['results'][0] if answer.status_code == 200 else {'status': answer.status_code}

    def seen(self, enc):
        return self.client.get(f'/api/encounters/{enc.pk}').json()['date_read']

    def left(self, enc):
        self.assertEqual(self.post(self.client, {'id': str(enc.pk), 'leave_out': True, 'press': act("Don't code it"),
                                                 'seen': self.seen(enc)})['outcome'], 'left_out')

    def slow(self):
        real = bulk.practice_duplicate

        def held_open(*args, **kwargs):
            found = real(*args, **kwargs)
            time.sleep(0.5)
            return found
        return mock.patch.object(bulk, 'practice_duplicate', side_effect=held_open)

    def at_once(self, *acts):
        out = [None] * len(acts)
        gate = threading.Barrier(len(acts))

        def run(n, act):
            try:
                gate.wait()
                out[n] = act()
            finally:
                connection.close()
        threads = [threading.Thread(target=run, args=(n, act)) for n, act in enumerate(acts)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(30)
        return out

    def live(self, data):
        return models.Encounter.objects.filter(workspace=self.ws, destroyed_at__isnull=True, revisions__number=1,
                                               revisions__source_file__sha256=hashlib.sha256(data).hexdigest()).exclude(
            state=bulk.LEFT_OUT).count()

    def test_two_copies_brought_back_at_once_one_live_document(self):
        data = b.note('OFFICE NOTE RACE (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.', 'Seen.')
        x = self.made(data)
        self.left(x)
        y_answer = b.upload(self.client, data, batch=uuid.uuid4(), workspace=self.ws.pk)
        self.assertEqual(y_answer.status_code, 201)
        self.run_dates()
        y = models.Encounter.objects.get(pk=y_answer.json()['id'])
        self.left(y)
        other = self.client_for(self.second)
        sx, sy = self.seen(x), self.seen(y)
        with self.slow():
            answers = self.at_once(
                lambda: self.post(self.client, {'id': str(x.pk), 'bring_back': True, 'press': act('Bring it back'), 'seen': sx}),
                lambda: self.post(other, {'id': str(y.pk), 'bring_back': True, 'press': act('Bring it back'), 'seen': sy}))
        self.assertEqual(sorted(a.get('outcome') for a in answers), ['brought_back', 'refused'])
        self.assertEqual(self.live(data), 1)

    def test_a_bring_back_and_an_upload_of_the_same_bytes_at_once_one_live_document(self):
        data = b.note('OFFICE NOTE RACE 2 (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.', 'Seen.')
        x = self.made(data)
        self.left(x)
        sx = self.seen(x)
        other = self.client_for(self.second)
        with self.slow():
            answers = self.at_once(
                lambda: self.post(self.client, {'id': str(x.pk), 'bring_back': True, 'press': act('Bring it back'), 'seen': sx}),
                lambda: b.upload(other, data, batch=uuid.uuid4(), workspace=self.ws.pk).status_code)
        self.assertEqual(self.live(data), 1)
