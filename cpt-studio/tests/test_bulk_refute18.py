"""The lead's D827 for repair 18 (REFUTE-18 on e10b61a4f, refute-18/ROUND18-RESULT.json) - the server's share, each test
failing on e10b61a4f unless it says it pins what held there too:
  (C) R18-MONEY-2 - THE HOLD's LATEST ROW BY INSERT ORDER: billing's hold of a waiting document ends at a leave-out and is
      restored by a bring-back, the latest of the two rows deciding - chosen by the order the rows were written in (each
      row's turn: its place among the document's leave-outs and bring-backs, counted under the document's lock), never
      by the host's clock: a bring-back stamped before its leave-out (a clock stepped back), or both stamped alike, holds
      the file again; a leave-out stamped before the bring-back it follows holds nothing, for good; billing's figures,
      every upload and restart they admit, the person's date, the console's lines and its practice card agree with the
      document's state at every step, whatever the stamps; and the bring-back's time since the leave-out is read from
      the latest leave-out by that order (every reader of the rule);
  (E) R18-MONEY-1 - what no payment changes is told first: a bring-back refused while funds are short names the live
      document of the same bytes, a page drawn before a later act ('changed') and a closed practice before billing's
      own refusal - and billing's refusal of a bring-back names the bring-back, never a retry no page offers;
      R18S-1, R18-PAGEMERGE-2 - a left-out file's page in a closed practice: its message, its blocker and the retry's 409
      say what is true there - it was left out, the practice is closed - never "bring it back" nor "upload it again",
      both refused there; a waiting file's retry there says the practice is closed (never "give its date", which its
      card no longer takes);
      R18-PAGEMERGE-3 (b) - a bring-back refused for a live copy: words true whatever that copy's state (waiting, being
      coded, coded) - never "to code it" - naming no title (a re-upload keeps the file's name, the page's own heading),
      the copy's id in the answer for the page to link;
      R18-PAGEMERGE-4 - the documents true to Bring it back: API.md, ARCHITECTURE.md, ops/INSTALL.md, billing.py's and
      bulk.py's comments, test_static_weight's first sentence.
The page's share (D827 (A) Code it's words never written by the box's change, (B) an assistive activation recorded as
one, (D) the route's kept box, the page's words and rooms) is tests/frontend/bulk.test.cjs's and the browser modules'
(test_ax_browser on a real accessibility bus, test_room_browser, test_d820_browser). Synthetic notes; DateCoder and
FakeCoder fakes only - no provider is called."""
import json
import random
import re
import threading
import uuid
from datetime import timedelta
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.db import connection
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from django.utils import timezone

from studio import billing, billing_console, bulk, disposal, jobs, maintenance, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_bulk_flow import NOT_FOUND, SEEN_ISO
from tests.test_bulk_refute4 import DatesCase
from tests.test_bulk_refute17b import Posting

Encounter, Job, Round, AuditEvent = models.Encounter, models.Job, models.CodingRound, models.AuditEvent
ROOT = Path(settings.BASE_DIR)
# written out: the module never reads them from the code
LEFT_OUT, BACK = 'encounter.left_out', 'encounter.brought_back'
CLOSED = 'This practice is closed, so no coding can be started. Its documents can still be read.'
LEFT_OUT_CLOSED = ('This file was left out when its date of service was asked for, so it is not coded. This practice is '
                   'closed, so no coding can be started. Its documents can still be read.')
LEFT_OUT_CLOSED_BLOCKER = 'This file was left out, so it is not coded. This practice is closed.'
LEFT_OUT_COPY = ('This file was left out when its date of service was asked for, so it is not coded. It is among this '
                 'practice\'s documents again, as another document: open that document to see where it stands.')
LEFT_OUT_COPY_BLOCKER = 'This file was left out, so it is not coded: it is among this practice\'s documents again, as another document.'
DUPLICATE = 'This file is among this practice\'s documents again, as another document, so this one was not brought back.'
# (restated for the lead's D836 (C), R19-MONEY-1: billing's refusal of a bring-back true at the file's stored price -
# paused for funds and short alike, the file's own price unmet: tests/test_bulk_refute19.py)
BACK_FUNDS = ('It was not brought back: the prepaid balance has less available than the price it was uploaded at. It can '
              'be brought back once that much is available.')
# (and restated for the lead's D840 (C), R20-PAGEMERGE-1: in a practice now on the monthly bill - no prepaid balance -
# the monthly practice's words: tests/test_bulk_refute20.py)
BACK_FUNDS_MONTHLY = ('It was not brought back: the price it was uploaded at cannot be held now. It can be brought back once '
                      'CPT Studio records a payment that allows it.')
REAL_NOW = timezone.now  # the real clock, taken before any test moves it


def stamp(enc, event, moment, nth=-1):
    """The ``nth`` row of ``event`` of ``enc`` (in the order written) stamped ``moment`` - what a host clock stepped back
    (or stopped) writes. Rows are immutable to the code; a test moves its own through the table's base manager."""
    rows = sorted(AuditEvent.objects.filter(encounter=enc, event=event), key=lambda row: row.data.get('turn') or 0)
    AuditEvent._base_manager.filter(pk=rows[nth].pk).update(created_at=moment)
    return rows[nth]


def created(enc, event, nth=-1):
    rows = sorted(AuditEvent.objects.filter(encounter=enc, event=event), key=lambda row: row.data.get('turn') or 0)
    return rows[nth].created_at


# --- (C) R18-MONEY-2: the hold's latest row by insert order ------------------------------------------------------------

@override_settings(BILLING='enforce')
class HoldOrderTests(Posting, DatesCase):
    """Credit limit $16 (the first tier), nothing paid, a price of $8: A and B waiting hold all of it."""

    def setUp(self):
        super().setUp()
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        self.account = billing.account_for(self.ws, create=True)
        self.batch = uuid.uuid4()
        self.a = self.uploaded(b.note('OFFICE NOTE A (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.'), batch=self.batch,
                               again=None)
        self.b_ = self.uploaded(b.note('OFFICE NOTE B (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.'), batch=self.batch,
                                again=None)
        self.run_dates()
        self.price = billing.figures(self.account).price_cents
        self.assertEqual(billing.figures(self.account).held_cents, 2 * self.price, 'control: both waiting files held')

    def readers(self, enc, what):
        """Every reader of the rule, read once: billing's hold of the file, its figures (held, available, paused), the
        console's line for the file and its practice card, and the document's state - which the same transactions write."""
        state = Encounter.objects.get(pk=enc.pk).state
        holds = billing._held_documents(self.account.pk).filter(encounter_id=enc.pk).exists()
        figures = billing.figures(self.account)
        line = billing_console.encounter_line(Encounter.objects.get(pk=enc.pk))['text']
        card = billing_console.workspace_card(self.ws)
        return {'what': what, 'state': state, 'holds': holds, 'held': figures.held_cents, 'available': figures.available_cents,
                'paused': figures.paused, 'line': line, 'card': json.dumps(card, default=str)}

    def agree(self, enc, *, held, what):
        """The hold, the figures and the console agree with the state - and with ``held`` (whether the file is held)."""
        seen = self.readers(enc, what)
        waiting = seen['state'] != bulk.LEFT_OUT
        self.assertEqual(seen['holds'], waiting, f'{what}: billing\'s hold disagrees with the document\'s state: {seen}')
        self.assertEqual(seen['holds'], held, f'{what}: {seen}')
        self.assertEqual(seen['line'].startswith('Not charged'), not held, f'{what}: the console\'s line disagrees: {seen}')
        others = 1 if billing._held_documents(self.account.pk).filter(encounter_id=self.b_.pk).exists() else 0
        self.assertEqual(seen['held'], (others + (1 if held else 0)) * self.price, f'{what}: the figures\' hold: {seen}')
        return seen

    def date_for(self, enc):
        return self.post_item({'id': str(enc.pk), 'service_date': SEEN_ISO, 'chosen': 'typed', 'press': b.press(SEEN_ISO),
                               'seen': self.served(enc)['date_read']})

    def third_upload(self):
        return self.upload(b.note('OFFICE NOTE C (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.'), batch=self.batch,
                           again=None).status_code

    def test_c1_a_bring_back_stamped_before_its_leave_out_holds_the_file_again_and_every_reader_agrees(self):
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        self.agree(self.a, held=False, what='left out')
        self.assertEqual(self.bring_back(self.a)['outcome'], 'brought_back')
        # the host's clock stepped back ten minutes between the two acts: the bring-back's row stamped before the leave-out's
        stamp(self.a, BACK, created(self.a, LEFT_OUT) - timedelta(minutes=10))
        seen = self.agree(self.a, held=True, what='brought back, its row stamped ten minutes before the leave-out\'s')
        self.assertEqual((seen['available'], seen['paused']), (0, billing.NO_FUNDS), seen)
        self.assertIn('held until its date of service is known', seen['line'])
        self.assertEqual(self.third_upload(), 409, 'an upload admitted against the funds the brought-back file holds')
        self.assertEqual(self.date_for(self.a)['outcome'], 'started', 'the brought-back file\'s date refused for funds it holds')
        self.agree(self.a, held=True, what='its date given')

    def test_c2_one_stamp_for_the_leave_out_and_the_bring_back_holds_the_file_again(self):
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        self.assertEqual(self.bring_back(self.a)['outcome'], 'brought_back')
        stamp(self.a, BACK, created(self.a, LEFT_OUT))  # one timestamp for both rows
        self.agree(self.a, held=True, what='both rows stamped alike')
        self.assertEqual(self.third_upload(), 409)

    def test_c3_a_leave_out_stamped_before_the_bring_back_it_follows_holds_nothing_for_good(self):
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        self.assertEqual(self.bring_back(self.a)['outcome'], 'brought_back')
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        # left out again with the clock stepped back: its row stamped before the bring-back's (and the first leave-out's)
        stamp(self.a, LEFT_OUT, created(self.a, LEFT_OUT, 0) - timedelta(minutes=10))
        seen = self.agree(self.a, held=False, what='left out again, its row stamped before the bring-back\'s')
        self.assertEqual(seen['available'], self.price, seen)
        self.assertIn('Not charged: left out', seen['line'])
        later = REAL_NOW() + timedelta(days=30)
        with mock.patch('django.utils.timezone.now', lambda: later):
            maintenance.bulk_sweep()
            billing.sweep()
        self.agree(self.a, held=False, what='thirty days and the sweeps later')
        self.assertEqual(self.third_upload(), 201, 'an upload refused for a hold a left-out file keeps for good')

    def test_c4_one_stamp_for_a_bring_back_and_the_leave_out_after_it_holds_nothing(self):
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        self.assertEqual(self.bring_back(self.a)['outcome'], 'brought_back')
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        moment = created(self.a, BACK)
        stamp(self.a, LEFT_OUT, moment, 0)
        stamp(self.a, LEFT_OUT, moment, 1)  # every row of the document stamped alike
        self.agree(self.a, held=False, what='the leave-out after the bring-back, stamped alike')
        self.assertEqual(self.bring_back(self.a)['outcome'], 'brought_back')
        stamp(self.a, BACK, moment, 1)
        self.agree(self.a, held=True, what='brought back once more, stamped alike again')

    def test_c5_the_page_s_own_acts_under_a_host_clock_stepped_back(self):
        """The refuter's own case through the page's acts: the clock ten minutes fast at the leave-out and true at the
        bring-back (a backward step signs the session out - the person signs in again), then left out again with the
        clock ten minutes slow."""
        fast, slow = timedelta(minutes=10), -timedelta(minutes=10)
        with mock.patch('django.utils.timezone.now', lambda: REAL_NOW() + fast):
            self.client = self.client_for(self.reviewer)
            self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        self.client = self.client_for(self.reviewer)
        self.assertEqual(self.bring_back(self.a)['outcome'], 'brought_back')
        self.assertLess(created(self.a, BACK), created(self.a, LEFT_OUT), 'control: the bring-back stamped before the leave-out')
        self.agree(self.a, held=True, what='brought back after a backward step')
        self.assertEqual(self.third_upload(), 409)
        with mock.patch('django.utils.timezone.now', lambda: REAL_NOW() + slow):
            self.client = self.client_for(self.reviewer)
            self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        self.client = self.client_for(self.reviewer)
        self.agree(self.a, held=False, what='left out again on a slow clock')
        self.assertEqual(self.third_upload(), 201)

    def test_c6_any_order_of_stamps_the_hold_the_figures_and_the_console_agree_with_the_state_at_every_step(self):
        rng = random.Random(1827)
        base = REAL_NOW()
        for step in range(12):
            enc = Encounter.objects.get(pk=self.a.pk)
            leaving = enc.state != bulk.LEFT_OUT
            answer = self.leave_out(self.a) if leaving else self.bring_back(self.a)
            self.assertEqual(answer['outcome'], 'left_out' if leaving else 'brought_back', answer)
            # this act's row stamped anywhere in an hour around the others - before them, after them, or alike
            moment = rng.choice([base, base + timedelta(seconds=rng.randint(-3600, 3600))])
            stamp(self.a, LEFT_OUT if leaving else BACK, moment)
            self.agree(self.a, held=not leaving, what=f'step {step} ({"left out" if leaving else "brought back"}, '
                                                       f'stamped {moment.isoformat()})')

    def test_c7_the_bring_back_s_time_since_the_leave_out_is_read_from_the_latest_leave_out(self):
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        self.assertEqual(self.bring_back(self.a)['outcome'], 'brought_back')
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        # the second leave-out stamped a day back: by the clock the latest leave-out would be the first
        stamp(self.a, LEFT_OUT, REAL_NOW() - timedelta(days=1), 1)
        self.assertEqual(self.bring_back(self.a)['outcome'], 'brought_back')
        rows = sorted(AuditEvent.objects.filter(encounter=self.a, event=BACK), key=lambda row: row.data['turn'])
        since = rows[-1].data['since_left_out_ms']
        self.assertGreater(since, 23 * 3600 * 1000, f'the time since the leave-out read from another leave-out: {since} ms')

    def test_c8_every_row_carries_its_turn_its_place_among_the_document_s_leave_outs_and_bring_backs(self):
        acts = [self.leave_out, self.bring_back, self.leave_out, self.bring_back]
        for act_ in acts:
            self.assertIn(act_(self.a)['outcome'], ('left_out', 'brought_back'))
        rows = AuditEvent.objects.filter(encounter=self.a, event__in=(LEFT_OUT, BACK)).order_by('created_at', 'event')
        turns = [row.data.get('turn') if type(row.data.get('turn')) is int else None for row in rows]
        self.assertEqual(sorted(zip(turns, [row.event for row in rows]), key=lambda pair: (pair[0] is None, pair[0] or 0, pair[1])),
                         [(1, LEFT_OUT), (2, BACK), (3, LEFT_OUT), (4, BACK)], 'a row without its turn, or out of its place')
        # counted from the rows, whatever the document's own record of its turns says
        enc = Encounter.objects.get(pk=self.a.pk)
        values = {key: value for key, value in enc.user_values.items() if key != bulk.TURNS_KEY}
        Encounter.objects.filter(pk=enc.pk).update(user_values=values)
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        newest = max(AuditEvent.objects.filter(encounter=self.a, event=LEFT_OUT), key=lambda row: row.data.get('turn') or 0)
        self.assertEqual(newest.data.get('turn'), 5)
        self.agree(self.a, held=False, what='left out a third time')


# --- (E) R18-MONEY-1: what no payment changes is told first; billing's refusal names the bring-back ------------------

@override_settings(BILLING='enforce')
class BringBackOrderTests(Posting, DatesCase):
    def setUp(self):
        super().setUp()
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        self.account = billing.account_for(self.ws, create=True)
        self.batch = uuid.uuid4()
        self.data = b.note('OFFICE NOTE A (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.', 'Seen.')
        self.a = self.uploaded(self.data, batch=self.batch, again=None)
        self.run_dates()
        self.price = billing.figures(self.account).price_cents

    def short(self):
        """Funds short: more files waiting until they hold the whole limit (uploads paused for funds)."""
        for n in range(3):
            if billing.figures(self.account).paused == billing.NO_FUNDS:
                break
            self.uploaded(b.note(f'OFFICE NOTE F{n} (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.'), batch=uuid.uuid4(),
                          again=None)
        self.run_dates()
        figures = billing.figures(self.account)
        self.assertEqual((figures.available_cents, figures.paused), (0, billing.NO_FUNDS), 'control: funds short')

    def untouched(self, enc, what):
        self.assertEqual(Encounter.objects.get(pk=enc.pk).state, bulk.LEFT_OUT, f'{what}: the document changed')
        self.assertFalse(AuditEvent.objects.filter(encounter=enc, event=BACK).exists(), f'{what}: a refusal wrote its row')

    def test_m1_funds_short_and_a_live_copy_the_copy_is_named_first(self):
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        copy = self.uploaded(self.data, batch=uuid.uuid4(), again=None)  # the same bytes again: a live copy
        self.short()
        answer = self.bring_back(self.a)
        self.assertEqual((answer['outcome'], answer.get('reason'), answer.get('document')), ('refused', 'duplicate', str(copy.pk)),
                         f'pointed at a payment that can never bring it back: {answer}')
        self.assertEqual(answer['error'], DUPLICATE)
        self.untouched(self.a, 'the copy named')

    def test_m1_funds_short_and_a_page_drawn_before_a_later_act_is_refused_changed_first(self):
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        stale = self.served(self.a)['date_read']
        self.assertEqual(self.bring_back(self.a)['outcome'], 'brought_back')
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        self.short()
        answer = self.bring_back(self.a, seen=stale)
        self.assertEqual((answer['outcome'], answer.get('reason')), ('refused', 'changed'), answer)

    def test_m1_funds_short_in_a_closed_practice_the_practice_is_named_first(self):
        """A pin (held on e10b61a4f too: billing's guard reads no funds for a closed practice)."""
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        self.short()
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        answer = self.bring_back(self.a)
        self.assertEqual((answer['outcome'], answer.get('error')), ('refused', CLOSED), answer)
        self.untouched(self.a, 'closed')

    def test_m1_billing_s_refusal_of_a_bring_back_names_the_bring_back_paused_and_short(self):
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        self.short()
        paused = self.bring_back(self.a)
        self.assertEqual((paused['outcome'], paused.get('billing'), paused.get('error')), ('refused', billing.NO_FUNDS, BACK_FUNDS),
                         paused)
        self.untouched(self.a, 'paused')
        billing.change_method(self.account, method=billing.MONTHLY, by=f.user(f'synthetic-operator-{uuid.uuid4().hex[:6]}'),
                              requested_by='Dr Synthetic, by phone')
        short = self.bring_back(self.a)
        self.assertEqual((short['outcome'], short.get('billing'), short.get('error')), ('refused', billing.NO_FUNDS, BACK_FUNDS_MONTHLY),
                         short)
        self.untouched(self.a, 'short')
        for words in (BACK_FUNDS, BACK_FUNDS_MONTHLY):
            self.assertNotIn('retried', words)

    def test_pin_with_funds_enough_and_no_copy_the_bring_back_is_taken(self):
        """A pin (held on e10b61a4f too): nothing in the way, the bring-back is taken and holds the file again."""
        self.assertEqual(self.leave_out(self.a)['outcome'], 'left_out')
        self.assertEqual(self.bring_back(self.a)['outcome'], 'brought_back')
        self.assertTrue(billing._held_documents(self.account.pk).filter(encounter_id=self.a.pk).exists())


# --- (E) R18S-1, R18-PAGEMERGE-2: a left-out file's words in a closed practice ---------------------------------------

class ClosedWordsTests(Posting, DatesCase):
    def setUp(self):
        super().setUp()
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        self.data = b.note('OFFICE NOTE K (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.', 'Seen.')
        self.left = self.uploaded(self.data, batch=uuid.uuid4(), again=None)
        self.waiting = self.uploaded(b.note('OFFICE NOTE W (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.'), batch=uuid.uuid4(),
                                     again=None)
        self.run_dates()
        self.assertEqual(self.leave_out(self.left)['outcome'], 'left_out')

    def close(self):
        disposal.close(self.ws.pk, by='Synthetic Operator', reason='Synthetic: the practice ended.')
        self.assertTrue(jobs.practice_closed(self.ws.pk))

    def retry(self, enc):
        return self.client.post(f'/api/encounters/{enc.pk}/retry', data='{}', content_type='application/json')

    def test_s1_a_left_out_file_s_page_in_a_closed_practice_says_what_is_true_there(self):
        self.close()
        viewer = self.client_for(f.member(self.ws, role='viewer'))
        for who, client in (('the reviewer', self.client), ('a viewer', viewer)):
            with self.subTest(who=who):
                served = self.served(self.left, client)
                self.assertEqual(served['progress']['message'], LEFT_OUT_CLOSED, served['progress'])
                self.assertEqual(served['readiness']['blockers'], [LEFT_OUT_CLOSED_BLOCKER], served['readiness'])
                for words in (served['progress']['message'], *served['readiness']['blockers']):
                    self.assertNotRegex(words, r'[Bb]ring it back|upload it again', f'{who}: told an act the server refuses there')
        answer = self.retry(self.left)
        self.assertEqual((answer.status_code, answer.json()['error']), (409, CLOSED), answer.content[:300])
        # each act the words used to name, refused there - so the words name none of them
        self.assertEqual(self.bring_back(self.left)['error'], CLOSED)
        self.assertEqual(self.upload(self.data, batch=uuid.uuid4(), again=None).status_code, 400)

    def test_s1_a_waiting_file_s_retry_in_a_closed_practice_says_the_practice_is_closed(self):
        self.close()
        answer = self.retry(self.waiting)
        self.assertEqual((answer.status_code, answer.json()['error']), (409, CLOSED), answer.content[:300])

    def test_s1_a_file_left_out_in_the_closed_practice_itself_is_told_the_same(self):
        """The verifier's more reachable path: a closed practice's waiting card offers Don't code it alone."""
        self.close()
        self.assertEqual(self.leave_out(self.waiting)['outcome'], 'left_out')
        served = self.served(self.waiting)
        self.assertEqual(served['progress']['message'], LEFT_OUT_CLOSED)
        self.assertEqual(served['readiness']['blockers'], [LEFT_OUT_CLOSED_BLOCKER])

    def test_pin_in_an_open_practice_each_act_the_words_name_is_taken(self):
        """A pin (held on e10b61a4f too): open, the page names Bring it back beside uploading again, and each is taken."""
        served = self.served(self.left)
        self.assertRegex(served['progress']['message'], r'bring it back on this page')
        self.assertEqual(self.bring_back(self.left)['outcome'], 'brought_back')
        self.assertEqual(self.leave_out(self.left)['outcome'], 'left_out')
        self.assertEqual(self.upload(self.data, batch=uuid.uuid4()).status_code, 201)  # upload it again anyway


# --- (E) R18-PAGEMERGE-3 (b): the duplicate's words true whatever the copy's state ------------------------------------

@override_settings(BILLING='off')
class DuplicateWordsTests(Posting, DatesCase):
    def test_p3_a_bring_back_refused_for_a_live_copy_is_true_in_every_state_of_the_copy(self):
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        data = b.note('OFFICE NOTE X (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.', 'Seen.')
        x = self.uploaded(data, batch=uuid.uuid4(), again=None)
        self.run_dates()
        self.assertEqual(self.leave_out(x)['outcome'], 'left_out')
        y = self.uploaded(data, batch=uuid.uuid4(), again=None)  # uploaded again: the same name, so the same title
        self.run_dates()
        self.assertEqual(Encounter.objects.get(pk=y.pk).title, Encounter.objects.get(pk=x.pk).title, 'control: the same title')

        def refused(state_):
            answer = self.bring_back(x)
            self.assertEqual((answer['outcome'], answer.get('reason'), answer.get('document')), ('refused', 'duplicate', str(y.pk)),
                             f'{state_}: {answer}')
            self.assertEqual(answer['error'], DUPLICATE, f'{state_}: not words true in every state of the copy')
            self.assertNotIn(Encounter.objects.get(pk=y.pk).title, answer['error'], 'named by the page\'s own title')
            self.assertNotIn('to code it', answer['error'])

        refused('the copy waiting for its date')
        self.assertEqual(self.post_item({'id': str(y.pk), 'service_date': SEEN_ISO, 'chosen': 'typed', 'press': b.press(SEEN_ISO),
                                         'seen': self.served(y)['date_read']})['outcome'], 'started')
        refused('the copy being coded')
        self.use(f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)), checker=f.succeeded(r.checker_message(r.CHECKER))))
        while (job := jobs.claim_next()) is not None:
            jobs.run_job(job)
        self.assertTrue(Round.objects.filter(encounter=y, state=Round.DONE).exists(), 'control: the copy coded')
        refused('the copy coded')

    def test_attack_a_left_out_file_s_page_while_a_live_copy_stands_names_no_act_the_server_refuses(self):
        """My own attack (R18S-1's class): while a live document of its bytes stands, a left-out file's page, its blocker
        and the retry's 409 never say "bring it back" (refused 'duplicate') - they say the file is there again; once that
        copy is left out too, they name Bring it back again (a pin of the open words)."""
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        data = b.note('OFFICE NOTE Q (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.', 'Seen.')
        x = self.uploaded(data, batch=uuid.uuid4(), again=None)
        self.run_dates()
        self.assertEqual(self.leave_out(x)['outcome'], 'left_out')
        y = self.uploaded(data, batch=uuid.uuid4(), again=None)
        self.run_dates()
        viewer = self.client_for(f.member(self.ws, role='viewer'))
        for who, client in (('the reviewer', self.client), ('a viewer', viewer)):
            served = self.served(x, client)
            self.assertEqual(served['progress']['message'], LEFT_OUT_COPY, f'{who}: {served["progress"]}')
            self.assertEqual(served['readiness']['blockers'], [LEFT_OUT_COPY_BLOCKER], who)
        retry = self.client.post(f'/api/encounters/{x.pk}/retry', data='{}', content_type='application/json')
        self.assertEqual((retry.status_code, retry.json()['error']), (409, LEFT_OUT_COPY), retry.content[:300])
        self.assertEqual(self.bring_back(x).get('reason'), 'duplicate', 'control: the bring-back refused while the copy stands')
        self.assertEqual(self.leave_out(y)['outcome'], 'left_out')
        self.assertRegex(self.served(x)['progress']['message'], r'bring it back on this page', 'the copy left out: the open words again')


# --- (E) R18-PAGEMERGE-4: the documents true to Bring it back -------------------------------------------------------

class DocumentsTests(SimpleTestCase):
    def read(self, rel):
        return re.sub(r'\s+', ' ', (ROOT / rel).read_text(encoding='utf-8'))

    def test_p4_no_document_says_a_left_out_file_is_final(self):
        stale = {
            'API.md': [r'Leave out ends it as `left_out` - never coded, its billing hold ended'],
            'ARCHITECTURE.md': [r'\(`bulk\.LEFT_OUT`, never coded\)', r'confirm, leave out and read again,',
                                r'status filter takes `needs_date` \(Need your date\)\.'],
            'ops/INSTALL.md': [r'a left-out file stands for good'],
            'studio/billing.py': [r'left a bulk upload out before its round 1 - it is never coded'],
            'studio/bulk.py': [r'leaves it out \(LEFT_OUT, never coded; its billing hold ends\)', r'out: LEFT_OUT, never coded, and'],
        }
        for rel, patterns in stale.items():
            text = self.read(rel)
            for pattern in patterns:
                with self.subTest(rel=rel, pattern=pattern):
                    self.assertNotRegex(text, pattern, f'{rel} still says a left-out file is final')
        self.assertRegex(self.read('ARCHITECTURE.md'), r'[Bb]ring it back')
        self.assertRegex(self.read('ARCHITECTURE.md'), r'`left_out` \(Left out\)')
        self.assertRegex(self.read('ops/INSTALL.md'), r'[Bb]rought back')

    def test_p4_test_static_weight_s_first_sentence_states_its_budget(self):
        text = (ROOT / 'tests' / 'test_static_weight.py').read_text(encoding='utf-8')
        budget = int(re.search(r"^BUDGETS = \{'app\.js': (\d+),", text, re.M).group(1))
        said = re.search(r'app\.js may grow by ([\d,]+) B', text).group(1)
        self.assertEqual(int(said.replace(',', '')), budget, 'its first sentence states another budget than BUDGETS')


# --- (C) at one moment: two people's leave-outs and bring-backs of one file at once ----------------------------------

@override_settings(BILLING='enforce')
class HoldRaceTests(r.CustomerCase, TransactionTestCase):
    """D827 (C) under races (my own attack, kept): two people who review in the practice press Don't code it and Bring it
    back on one file at once, round after round - both the act its state allows, or one each - every row stamped at a
    random moment of an hour: whatever wins, the rows of the two alternate (their turns 1, 2, 3...: a leave-out odd, a
    bring-back even), and billing's hold, its figures and the console's line agree with the file's state after every
    round."""

    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)
        self.second = self.client_for(f.member(self.ws))
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        answer = b.upload(self.client, b.note('OFFICE NOTE RACE (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.'),
                          batch=uuid.uuid4(), workspace=self.ws.pk)
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        while (job := jobs.claim_next()) is not None:
            jobs.run_job(job)
        self.enc = Encounter.objects.get(pk=answer.json()['id'])
        self.account = billing.account_for(self.ws, create=True)

    def act(self, client, kind):
        seen = client.get(f'/api/encounters/{self.enc.pk}').json().get('date_read')
        press = {'drawn': 1, 'entered': None, 'since_redraw_ms': None, 'since_fill_ms': None, 'event': 'click', 'pointer': '',
                 'repeat': False, 'text': "Don't code it" if kind == 'leave_out' else 'Bring it back'}
        answer = client.post('/api/bulk/dates', data=json.dumps({'items': [{'id': str(self.enc.pk), kind: True, 'press': press,
                                                                            'seen': seen}]}), content_type='application/json')
        return answer.json()['results'][0]['outcome'] if answer.status_code == 200 else answer.status_code

    def at_once(self, *acts):
        out = [None] * len(acts)
        gate = threading.Barrier(len(acts))

        def run(n, fn):
            try:
                gate.wait()
                out[n] = fn()
            finally:
                connection.close()
        threads = [threading.Thread(target=run, args=(n, fn)) for n, fn in enumerate(acts)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(60)
        return out

    def test_c_two_people_at_once_the_rows_alternate_and_the_hold_agrees_with_the_state_after_every_round(self):
        rng = random.Random(18270)
        base = REAL_NOW()
        for n in range(10):
            state = Encounter.objects.get(pk=self.enc.pk).state
            allowed = 'leave_out' if state == bulk.NEEDS_DATE else 'bring_back'
            kinds = (allowed, allowed) if n % 2 == 0 else ('leave_out', 'bring_back')
            outcomes = self.at_once(lambda: self.act(self.client, kinds[0]), lambda: self.act(self.second, kinds[1]))
            for row in AuditEvent.objects.filter(encounter=self.enc, event__in=(LEFT_OUT, BACK)):
                AuditEvent._base_manager.filter(pk=row.pk).update(created_at=base + timedelta(seconds=rng.randint(-1800, 1800)))
            rows = sorted(AuditEvent.objects.filter(encounter=self.enc, event__in=(LEFT_OUT, BACK)), key=lambda row: row.data['turn'])
            self.assertEqual([row.data['turn'] for row in rows], list(range(1, len(rows) + 1)), f'round {n}: the turns: {outcomes}')
            self.assertEqual([row.event for row in rows], [LEFT_OUT if k % 2 == 0 else BACK for k in range(len(rows))],
                             f'round {n}: the rows do not alternate: {outcomes}')
            enc = Encounter.objects.get(pk=self.enc.pk)
            holds = billing._held_documents(self.account.pk).filter(encounter_id=enc.pk).exists()
            line = billing_console.encounter_line(enc)['text']
            self.assertEqual(holds, enc.state != bulk.LEFT_OUT, f'round {n}: the hold disagrees with the state {enc.state}: {outcomes}')
            self.assertEqual(line.startswith('Not charged'), not holds, f'round {n}: the console says {line!r}')
            self.assertEqual(billing.figures(self.account).held_cents, billing.figures(self.account).price_cents if holds else 0)
        self.assertGreaterEqual(AuditEvent.objects.filter(encounter=self.enc, event__in=(LEFT_OUT, BACK)).count(), 8,
                                'control: too few acts won to measure anything')
