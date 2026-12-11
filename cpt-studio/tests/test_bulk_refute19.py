"""The lead's D836 for repair 19 (REFUTE-19 on 6990bbca4, refute-19/ROUND19-RESULT.json) - the server's share of (C), each
test failing on 6990bbca4 unless it says it pins what held there too:
  R19S-1 - a closed practice's waiting and held files serve the closed practice's own sentence as their blocker (as
      API.md says) - never "the date of service must be confirmed first", which is refused there;
  R19S-2 - the left-out blocker said per reader: a person who reviews in the practice is told to bring it back on this
      page or upload it again; a viewer and an automated account are told who can - neither act is a viewer's, and an
      automated account's bring-back is refused - and the retry's 409 to an automated account likewise; my own attack,
      the same class: a waiting file's retry never tells an automated account to give the date, which it cannot;
  R19-PAGEMERGE-2 - date_read.copy: a left-out file whose bytes stand as another live document of the practice serves
      that document's id (its page links it instead of a Bring it back refused 'duplicate'), for every reader; null
      for every other document, in a closed practice and once that copy is left out too; a left-out page drawn before
      the copy stood shows the document no more ('changed'); the contract file lists the key;
  R19-MONEY-1 - billing's refusal of a bring-back promises what is true at the file's stored price: short of funds for
      it (paused or not), after a price cut that restarts uploads too - "once that much is available"; a bill overdue -
      the file's own way back (pay as you go: the bill's payment; prepaid: that, and its stored price available);
  R19-PAGEMERGE-3 - API.md, CORE-UX-DESIGN.md and bulk.js's comments true to the code: the closed blocker, the void
      press's write (never the box's change), the route's kept box (its point with 12 px around it);
  my own attack (R19-PAGEMERGE-3's aside, R19S-1's class): Read again in a closed practice refused in the closed
      practice's own sentence, never "enter it".
The page's share (D836 (A) the press begun before its words were painted is void, (B) every press used up by its own
click, R19-PAGEMERGE-1, -2's link, -4) is tests/frontend/bulk.test.cjs's and the browser modules' (test_stall_browser on
a real accessibility bus). Synthetic notes; DateCoder fakes only - no provider is called."""
import json
import re
import uuid
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.utils import timezone

from studio import billing, bulk, disposal, jobs, models, record_bundle
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_bulk_flow import LABELLED, NOT_FOUND, SEEN_ISO, seeing
from tests.test_bulk_refute4 import DatesCase, quota
from tests.test_bulk_refute17b import Posting

Encounter, AuditEvent = models.Encounter, models.AuditEvent
ROOT = Path(settings.BASE_DIR)
# written out: the module never reads them from the code
CLOSED = 'This practice is closed, so no coding can be started. Its documents can still be read.'
WAITING_CLOSED_BLOCKER = 'The coding review has not started: this practice is closed, so no coding can be started.'
OPEN_BLOCKER = 'The coding review has not started: the date of service must be confirmed first.'
LEFT_OUT_BLOCKER = 'This file was left out, so it is not coded: bring it back on this page to code it, or upload it again.'
LEFT_OUT_OTHERS_BLOCKER = ('This file was left out, so it is not coded: a person who reviews in this practice can bring it '
                          'back on its page to code it, or upload it again.')
LEFT_OUT_RETRY = 'This file was left out, so it is not coded. Bring it back on its page to code it, or upload it again.'
LEFT_OUT_RETRY_OTHERS = ('This file was left out, so it is not coded. A person who reviews in this practice can bring it '
                         'back on its page to code it, or upload it again.')
WAITING_RETRY = 'Give the date of service of this document first, under Needs your date.'
WAITING_RETRY_OTHERS = 'A person who reviews in this practice gives the date of service of this document first, under Needs your date.'
BACK_FUNDS = ('It was not brought back: the prepaid balance has less available than the price it was uploaded at. It can '
              'be brought back once that much is available.')
BACK_BILL = 'It was not brought back: a monthly bill is unpaid past its due date. It can be brought back once CPT Studio records its payment.'
BACK_BILL_PREPAID = ('It was not brought back: a monthly bill is unpaid past its due date. It can be brought back once the '
                     'bill is paid and this file\'s price is available.')
BACK = 'encounter.brought_back'
# (restated for the lead's D840 (C), R20-PAGEMERGE-1: the funds words in a practice now on the monthly bill)
BACK_FUNDS_MONTHLY = ('It was not brought back: the price it was uploaded at cannot be held now. It can be brought back once '
                      'CPT Studio records a payment that allows it.')


def closed(ws):
    disposal.close(ws.pk, by='Synthetic Operator', reason='Synthetic: the practice ended.')
    assert jobs.practice_closed(ws.pk)


# --- R19S-1: a closed practice's waiting and held files ----------------------------------------------------------------

class ClosedBlockerTests(Posting, DatesCase):
    def typed(self, enc):
        return self.post_item({'id': str(enc.pk), 'service_date': SEEN_ISO, 'chosen': 'typed', 'press': b.press(SEEN_ISO),
                               'seen': self.served(enc)['date_read']})

    def judged(self, enc, what):
        for who, client in (('the reviewer', self.client), ('a viewer', self.client_for(self.viewer)),
                            ('an automated account', self.client_for(self.agent))):
            with self.subTest(file=what, who=who):
                served = self.served(enc, client)
                self.assertEqual((served['progress']['message'], served['date_read']['reason']), (CLOSED, 'closed'),
                                 f'control: {what} is told the practice is closed')
                self.assertEqual(served['readiness']['blockers'], [WAITING_CLOSED_BLOCKER],
                                 f'{who}: {what}\'s blocker is not the closed practice\'s own sentence')
                self.assertNotIn('confirmed', served['readiness']['blockers'][0])
        # record.json, as the practice's export reads the page
        record = record_bundle.record_json(Encounter.objects.get(pk=enc.pk), models.Membership.objects.get(user=self.reviewer, workspace=self.ws))
        self.assertEqual(record['document']['readiness']['blockers'], [WAITING_CLOSED_BLOCKER])
        # what the old blocker named is refused there
        self.assertEqual(self.typed(enc).get('error'), CLOSED)
        self.assertEqual(Encounter.objects.get(pk=enc.pk).state, bulk.NEEDS_DATE)

    def test_s1_a_waiting_file_s_blocker_in_a_closed_practice_is_the_closed_practice_s_own_sentence(self):
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        waiting = self.uploaded(b.note('OFFICE NOTE W (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.'), batch=uuid.uuid4(), again=None)
        self.run_dates()
        self.assertEqual(self.served(waiting)['readiness']['blockers'], [OPEN_BLOCKER], 'control: open, the open blocker')
        closed(self.ws)
        self.judged(waiting, 'a waiting file')

    def test_s1_a_held_file_s_blocker_in_a_closed_practice_is_the_closed_practice_s_own_sentence(self):
        held = self.uploaded(LABELLED, batch=uuid.uuid4())
        self.use(b.DateCoder(quota(), view=seeing()))
        self.run_dates()
        self.assertTrue(bulk.held(Encounter.objects.get(pk=held.pk)), 'control: held while open')
        closed(self.ws)
        self.judged(held, 'a held file')


# --- R19S-2: the left-out blocker, and the retry's 409, said per reader -------------------------------------------------

class ReaderWordsTests(Posting, DatesCase):
    def setUp(self):
        super().setUp()
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        self.data = b.note('OFFICE NOTE L (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.', 'Seen.')
        self.left = self.uploaded(self.data, batch=uuid.uuid4(), again=None)
        self.waiting = self.uploaded(b.note('OFFICE NOTE W (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.'), batch=uuid.uuid4(),
                                     again=None)
        self.run_dates()
        self.assertEqual(self.leave_out(self.left)['outcome'], 'left_out')

    def retry(self, enc, client):
        return client.post(f'/api/encounters/{enc.pk}/retry', data='{}', content_type='application/json')

    def test_s2_the_left_out_blocker_tells_a_person_who_reviews_what_to_do_and_every_other_reader_who_can(self):
        owner = f.member(self.ws, role=models.Membership.OWNER)
        for who, user, words in (('the reviewer', self.reviewer, LEFT_OUT_BLOCKER), ('an owner', owner, LEFT_OUT_BLOCKER),
                                 ('a viewer', self.viewer, LEFT_OUT_OTHERS_BLOCKER),
                                 ('an automated account', self.agent, LEFT_OUT_OTHERS_BLOCKER)):
            with self.subTest(who=who):
                served = self.served(self.left, self.client_for(user))
                self.assertEqual(served['readiness']['blockers'], [words], f'{who}: {served["readiness"]}')
        # the act the reviewer's words name is taken from the reviewer, and refused to the readers told who can: so their
        # words name no act of theirs
        for who in (self.viewer, self.agent):
            answer = self.client_for(who).post('/api/bulk/dates', data=json.dumps({'items': [
                {'id': str(self.left.pk), 'bring_back': True, 'press': {'drawn': 1, 'entered': None, 'since_redraw_ms': None,
                 'since_fill_ms': None, 'event': 'click', 'pointer': '', 'repeat': False, 'text': 'Bring it back'},
                 'seen': self.served(self.left, self.client_for(who))['date_read']}]}), content_type='application/json')
            self.assertEqual(answer.status_code, 403, f'control: {who.username}\'s bring-back is refused')
        self.assertEqual(self.bring_back(self.left)['outcome'], 'brought_back', 'control: the reviewer\'s is taken')

    def test_s2_the_retry_s_409_to_an_automated_account_names_no_act_refused_to_it(self):
        agent = self.client_for(self.agent)
        left = self.retry(self.left, agent)
        self.assertEqual((left.status_code, left.json()['error']), (409, LEFT_OUT_RETRY_OTHERS), left.content[:300])
        waiting = self.retry(self.waiting, agent)  # my own attack: "give the date" told to an account that cannot
        self.assertEqual((waiting.status_code, waiting.json()['error']), (409, WAITING_RETRY_OTHERS), waiting.content[:300])
        # a person who reviews keeps the words that tell them what to do (a pin, held on 6990bbca4 too)
        self.assertEqual(self.retry(self.left, self.client).json()['error'], LEFT_OUT_RETRY)
        self.assertEqual(self.retry(self.waiting, self.client).json()['error'], WAITING_RETRY)


# --- R19-PAGEMERGE-2: date_read.copy -------------------------------------------------------------------------------------

@override_settings(BILLING='off')
class CopyTests(Posting, DatesCase):
    def setUp(self):
        super().setUp()
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        self.data = b.note('OFFICE NOTE X (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.', 'Seen.')
        self.x = self.uploaded(self.data, batch=uuid.uuid4(), again=None)
        self.run_dates()

    def test_p2_a_left_out_file_whose_bytes_stand_as_another_live_document_serves_that_document_s_id_to_every_reader(self):
        self.assertIsNone(self.served(self.x)['date_read']['copy'], 'waiting: no copy')
        self.assertEqual(self.leave_out(self.x)['outcome'], 'left_out')
        drawn = self.served(self.x)['date_read']
        self.assertIsNone(drawn['copy'], 'left out, no live copy: none')
        y = self.uploaded(self.data, batch=uuid.uuid4(), again=None)  # uploaded again: a live document of the same bytes
        self.run_dates()
        for who, client in (('the reviewer', self.client), ('a viewer', self.client_for(self.viewer)),
                            ('an automated account', self.client_for(self.agent))):
            with self.subTest(who=who):
                self.assertEqual(self.served(self.x, client)['date_read']['copy'], str(y.pk))
        self.assertIsNone(self.served(y)['date_read']['copy'], 'the live copy itself (waiting): none')
        # the left-out page drawn before the copy stood shows the document no more; the page as served now is answered
        # 'duplicate', naming that document (as before)
        self.assertEqual(self.bring_back(self.x, seen=drawn).get('reason'), 'changed')
        self.assertEqual((self.bring_back(self.x).get('reason'), self.bring_back(self.x).get('document')), ('duplicate', str(y.pk)))
        # the copy left out too: none again, and the bring-back is taken
        self.assertEqual(self.leave_out(y)['outcome'], 'left_out')
        self.assertIsNone(self.served(self.x)['date_read']['copy'])
        self.assertEqual(self.bring_back(self.x)['outcome'], 'brought_back')

    def test_p2_in_a_closed_practice_no_copy_is_served(self):
        self.assertEqual(self.leave_out(self.x)['outcome'], 'left_out')
        self.uploaded(self.data, batch=uuid.uuid4(), again=None)
        self.run_dates()
        closed(self.ws)
        self.assertIsNone(self.served(self.x)['date_read']['copy'], 'the closed practice\'s words stand there, no link')

    def test_p2_the_contract_lists_date_read_copy_and_the_batch_list_s_rows_carry_it(self):
        contract = r.scan_customer().CONTRACT
        keys = contract['encounter']['keys']['date_read']['keys']
        self.assertEqual(keys.get('copy'), 'string?', 'the contract file does not list date_read.copy')
        self.assertEqual(self.leave_out(self.x)['outcome'], 'left_out')
        y = self.uploaded(self.data, batch=uuid.uuid4(), again=None)
        rows = self.client.get(f'/api/bulk?batch={self.x.user_values["batch"]}').json()['documents']
        self.assertEqual([row['date']['copy'] for row in rows if row['id'] == str(self.x.pk)], [str(y.pk)])


# --- R19-MONEY-1: billing's refusal of a bring-back, true at the file's stored price ---------------------------------------

@override_settings(BILLING='enforce', DOCUMENT_PRICE_CENTS=800)
class BackWordsTests(Posting, DatesCase):
    """Prepaid, the first credit tier (limit $16), nothing paid, a price of $8 at the start (the finding's own input)."""
    one_batch_rule = True

    def setUp(self):
        super().setUp()
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        self.account = billing.account_for(self.ws, create=True)
        self.operator = f.user(f'synthetic-operator-{uuid.uuid4().hex[:6]}')

    def note(self, label):
        return b.note(f'OFFICE NOTE {label} (synthetic)', f'Reference {uuid.uuid4().hex[:12]}.', 'Seen.')

    def pay(self, cents):
        return billing.record_payment(self.account, amount_cents=cents, paid_by=billing.CHECK,
                                      reference=f'Check {uuid.uuid4().int % 90000 + 10000}', received_on=timezone.now().date(),
                                      requested_by='Dr Synthetic, by phone', by=self.operator, nonce=str(uuid.uuid4()))

    def untouched(self, enc, what):
        self.assertEqual(Encounter.objects.get(pk=enc.pk).state, bulk.LEFT_OUT, f'{what}: the document changed')
        self.assertFalse(AuditEvent.objects.filter(encounter=enc, event=BACK).exists(), f'{what}: a refusal wrote its row')

    def paused(self, later_price):
        """A and B waiting at $8, A left out, the price set to ``later_price``, C waiting at it: uploads paused for funds."""
        batch = uuid.uuid4()
        a = self.uploaded(self.note('A'), batch=batch, again=None)
        self.uploaded(self.note('B'), batch=batch, again=None)
        self.run_dates()
        self.assertEqual(self.leave_out(a)['outcome'], 'left_out')
        price = self.settings(DOCUMENT_PRICE_CENTS=later_price)
        price.enable()
        self.addCleanup(price.disable)
        self.uploaded(self.note('C'), batch=uuid.uuid4(), again=None)
        self.run_dates()
        self.assertEqual(billing.figures(self.account).paused, billing.NO_FUNDS, 'control: uploads paused for funds')
        return a

    def test_m1_paused_after_a_price_cut_the_refusal_promises_the_stored_price_and_a_payment_that_restarts_uploads_keeps_it(self):
        a = self.paused(600)
        first = self.bring_back(a)
        self.assertEqual((first['outcome'], first.get('billing'), first.get('error')), ('refused', billing.NO_FUNDS, BACK_FUNDS), first)
        self.untouched(a, 'paused')
        self.pay(400)  # uploads start again at today's $6: $6 available
        self.assertIsNone(billing.figures(self.account).paused, 'control: uploads started again')
        self.assertEqual(self.upload(self.note('D'), batch=uuid.uuid4(), again=None).status_code, 201, 'control: an upload is admitted')
        second = self.bring_back(a)
        self.assertEqual((second['outcome'], second.get('error')), ('refused', BACK_FUNDS),
                         'the promise was untrue: uploads started again and the file was still refused, in other words')
        self.untouched(a, 'uploads started again')
        self.pay(800 - billing.figures(self.account).available_cents)  # what is available reaches its stored $8
        self.assertEqual(self.bring_back(a)['outcome'], 'brought_back', 'the promise kept: that much available')

    def test_m1_control_no_price_change_the_same_words_and_the_bring_back_once_that_much_is_available(self):
        a = self.paused(800)
        self.assertEqual(self.bring_back(a).get('error'), BACK_FUNDS)
        self.pay(800)
        self.assertEqual(self.bring_back(a)['outcome'], 'brought_back')

    def test_m1_a_bill_overdue_the_way_back_of_the_file_s_own_method(self):
        batch = uuid.uuid4()
        a = self.uploaded(self.note('A'), batch=batch, again=None)  # prepaid
        self.uploaded(self.note('B'), batch=batch, again=None)
        self.run_dates()
        self.assertEqual(self.leave_out(a)['outcome'], 'left_out')
        self.uploaded(self.note('C'), batch=uuid.uuid4(), again=None)  # B and C waiting: the prepaid limit held whole
        self.run_dates()
        billing.change_method(self.account, method=billing.MONTHLY, by=self.operator, requested_by='Dr Synthetic, by phone')
        m = self.uploaded(self.note('M'), batch=uuid.uuid4(), again=None)  # uploaded on the monthly bill
        self.run_dates()
        self.assertEqual(self.leave_out(m)['outcome'], 'left_out')
        real = billing.figures

        def overdue(account, **kwargs):
            return real(account, **kwargs)._replace(paused=billing.BILL_OVERDUE)
        with mock.patch.object(billing, 'figures', side_effect=overdue):
            for enc, words in ((m, BACK_BILL), (a, BACK_BILL_PREPAID)):
                with self.subTest(method=enc.pk == m.pk and 'monthly' or 'prepaid'):
                    answer = self.bring_back(enc)
                    self.assertEqual((answer['outcome'], answer.get('billing'), answer.get('error')),
                                     ('refused', billing.BILL_OVERDUE, words), answer)
                    self.untouched(enc, 'overdue')
        # the bill paid: the monthly file comes back; the prepaid one waits for its stored price, as its words said - in
        # this practice, now on the monthly bill, the monthly practice's words (R20-PAGEMERGE-1)
        self.assertEqual(self.bring_back(m)['outcome'], 'brought_back')
        self.assertEqual(self.bring_back(a).get('error'), BACK_FUNDS_MONTHLY)
        self.pay(800)  # ... until a payment allows it
        self.assertEqual(self.bring_back(a)['outcome'], 'brought_back')
        for words in (BACK_FUNDS, BACK_FUNDS_MONTHLY, BACK_BILL, BACK_BILL_PREPAID):
            self.assertTrue(words.startswith('It was not brought back: '))
            self.assertNotIn('uploads start again', words)


# --- my own attack: Read again in a closed practice ---------------------------------------------------------------------

class ClosedAgainTests(Posting, DatesCase):
    def test_attack_read_again_in_a_closed_practice_is_refused_in_the_closed_practice_s_own_sentence(self):
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        enc = self.uploaded(b.note('OFFICE NOTE R (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.'), batch=uuid.uuid4(), again=None)
        self.run_dates()
        closed(self.ws)
        answer = self.post_item({'id': str(enc.pk), 'read_again': True, 'seen': self.served(enc)['date_read']})
        self.assertEqual((answer['outcome'], answer.get('error')), ('refused', CLOSED), 'told to enter the date, refused there')


# --- R19-PAGEMERGE-3: the documents and comments true to the code ---------------------------------------------------------

class DocumentsTests(SimpleTestCase):
    def read(self, rel):
        """The file's words, its comments' too, read across their lines (a comment's next line's marker dropped)."""
        return ' '.join(re.sub(r'\n\s*(//|#)\s*', ' ', (ROOT / rel).read_text(encoding='utf-8')).split())

    def test_p3_the_void_press_s_write_is_never_said_to_be_the_box_s_change(self):
        for rel in ('CORE-UX-DESIGN.md', 'studio/static/studio/bulk.js'):
            with self.subTest(file=rel):
                self.assertNotIn('the box\'s change as the press', self.read(rel))

    def test_p3_the_route_s_kept_point_is_said_with_its_box(self):
        self.assertNotIn('its point, within REACH', self.read('studio/static/studio/bulk.js'))
        design = self.read('CORE-UX-DESIGN.md')
        self.assertNotIn('its point, within 16 px', design)
        self.assertIn('its point with 12 px around it', design)

    def test_p3_api_md_names_the_closed_blocker_the_reader_s_words_and_date_read_copy(self):
        api = self.read('API.md')
        self.assertIn(WAITING_CLOSED_BLOCKER, api)
        self.assertIn('a person who reviews in this practice can bring it back on its page', api)
        self.assertIn('`copy`', api)
        for gone in ('once uploads start again',):
            self.assertNotIn(gone, api)
