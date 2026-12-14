"""The lead's D840 for repair 20 (REFUTE-20 on bdb0102e9, refute-20/ROUND20-RESULT.json) - the server's share of (C), each
test failing on bdb0102e9 unless it says it pins what held there too:
  R20S-1 - the retry's 409 of a HELD waiting file - its date read again by itself once reading dates resumes - says what
      the server then does, to the reviewer and to an automated account alike, never that a person gives its date first;
      the control: a waiting file whose date no read found keeps repair 19's words for each reader;
  R20S-3 - API.md's Read again in a closed practice true to the order the code checks: the reviewer's access, the
      document still waiting and the card's seen first (a card drawn before the close is answered 'changed'), then the
      closed practice's own sentence - before not_again and a standing hold; the behaviour pinned in that order;
  R20-PAGEMERGE-1 - billing's refusal of a bring-back in a practice now on the monthly bill names no prepaid balance,
      which the practice no longer has, and its way on is one it can see happen: CPT Studio recording a payment that
      allows it - kept: a payment is recorded and the file comes back; a prepaid practice keeps repair 19's words.
The page's share (D840 (A) a held Space, (B) a screen reader after a stale touch press, R20-CARD-2, R20-PAGEMERGE-3 and -4)
is tests/frontend/bulk.test.cjs's and tests/test_hold_browser.py's. Synthetic notes; DateCoder fakes only - no provider
is called."""
import re
import uuid
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.utils import timezone

from studio import billing, bulk, jobs, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.test_bulk_flow import LABELLED, NOT_FOUND, agreeing, seeing
from tests.test_bulk_refute3 import busy
from tests.test_bulk_refute4 import DatesCase, quota
from tests.test_bulk_refute17b import Posting
from tests.test_bulk_refute19 import BACK_FUNDS, CLOSED, WAITING_RETRY, WAITING_RETRY_OTHERS, closed

Encounter, AuditEvent, Round = models.Encounter, models.AuditEvent, models.CodingRound
ROOT = Path(settings.BASE_DIR)
# written out: the module never reads them from the code
HELD_RETRY = ('The date of service of this document is read again by itself once reading dates resumes, and its coding '
              'starts if the readings settle it.')
BACK_FUNDS_MONTHLY = ('It was not brought back: the price it was uploaded at cannot be held now. It can be brought back once '
                      'CPT Studio records a payment that allows it.')
NOT_WAITING = 'This document is not waiting for its date of service any more. Reload the page.'
CHANGED = 'It changed since this card was drawn, so nothing was done. Check it again before you act.'
ACCESS = 'Your role in this practice no longer confirms dates, so nothing more was done.'


# --- R20S-1: a held file's retry ----------------------------------------------------------------------------------------

class HeldRetryTests(Posting, DatesCase):
    def retry(self, enc, user):
        return self.client_for(user).post(f'/api/encounters/{enc.pk}/retry', data='{}', content_type='application/json')

    def test_s1_a_held_file_s_retry_says_it_is_read_again_by_itself_to_the_reviewer_and_to_an_automated_account(self):
        enc = self.uploaded(LABELLED, batch=uuid.uuid4())
        self.use(b.DateCoder(quota(), view=seeing()))  # read A refused by the provider's spend limit: a hold
        self.run_dates()
        self.assertTrue(bulk.held(Encounter.objects.get(pk=enc.pk)), 'control: the file is held')
        for who, user in (('the reviewer', self.reviewer), ('an automated account', self.agent)):
            with self.subTest(who=who):
                answer = self.retry(enc, user)
                self.assertEqual((answer.status_code, answer.json()['error']), (409, HELD_RETRY),
                                 f'{who}: told a person gives the date first, which the server does not wait for')
                self.assertEqual(self.served(enc, self.client_for(user))['progress']['message'], bulk.HELD_MESSAGE,
                                 f'control: {who}\'s page says it is read again by itself')
        # ... and what the words say is what the server then does: the release, a tick, the date job - its reads agreeing,
        # the date settled with no person's date and its round started
        self.use(b.DateCoder(agreeing(), view=seeing()))
        self.release_and_tick()
        job = jobs.claim_next()
        self.assertEqual(getattr(job, 'kind', None), jobs.DATE, 'control: the release queued its read again')
        jobs.run_job(job)
        enc = Encounter.objects.get(pk=enc.pk)
        read = enc.user_values.get(bulk.DATE_READ_KEY) or {}
        self.assertEqual((read.get('source'), Round.objects.filter(encounter=enc).exists()), (bulk.AGREED, True),
                         'the file was not read and coded by itself, as its words say')

    def test_s1_control_a_waiting_file_no_read_dated_keeps_each_reader_s_words(self):
        """A pin, held on bdb0102e9 too: nothing reads such a file by itself - a person who reviews gives its date first."""
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        enc = self.uploaded(b.note('OFFICE NOTE W (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.'), batch=uuid.uuid4(), again=None)
        self.run_dates()
        self.assertFalse(bulk.held(Encounter.objects.get(pk=enc.pk)))
        self.assertEqual(self.retry(enc, self.reviewer).json()['error'], WAITING_RETRY)
        self.assertEqual(self.retry(enc, self.agent).json()['error'], WAITING_RETRY_OTHERS)


# --- R20S-3: Read again in a closed practice, in the order the code checks -------------------------------------------------

class ClosedReadAgainOrderTests(Posting, DatesCase):
    def again(self, enc, seen=..., client=None):
        item = {'id': str(enc.pk), 'read_again': True, **({} if seen is ... else {'seen': seen})}
        return self.post_item(item, client=client)

    def busy_file(self, label):
        self.use(b.DateCoder(busy(), view=busy()))  # both reads refused busy: it waits, Read again offered
        enc = self.uploaded(b.note(f'OFFICE NOTE {label} (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.'), batch=uuid.uuid4(),
                            again=None)
        self.run_dates()
        self.assertTrue(self.served(enc)['date_read']['again'], 'control: Read again offered while open')
        return enc

    def test_s3_a_card_drawn_before_the_close_is_answered_changed_the_page_as_served_after_it_the_closed_sentence(self):
        """A pin of the order, held on bdb0102e9 too (API.md said otherwise): changed before closed."""
        enc = self.busy_file('R1')
        drawn = self.served(enc)['date_read']
        closed(self.ws)
        self.assertEqual(self.again(enc, seen=drawn).get('error'), CHANGED, 'a card drawn before the close: changed first')
        self.assertEqual(self.again(enc, seen=self.served(enc)['date_read']).get('error'), CLOSED)
        self.assertEqual(self.again(enc).get('error'), CLOSED, 'no seen: the closed sentence')
        self.assertEqual(Encounter.objects.get(pk=enc.pk).state, bulk.NEEDS_DATE)
        self.assertFalse(AuditEvent.objects.filter(encounter=enc, event=bulk.AGAIN_EVENT).exists())

    def test_s3_access_and_not_waiting_before_the_closed_sentence_and_it_before_not_again(self):
        """A pin of the order, held on bdb0102e9 too: access and not_waiting first; the closed sentence before not_again."""
        left = self.busy_file('R2')
        self.assertEqual(self.leave_out(left)['outcome'], 'left_out')
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))  # no read found a date: never read again
        dateless = self.uploaded(b.note('OFFICE NOTE R3 (synthetic)', f'Reference {uuid.uuid4().hex[:10]}.'), batch=uuid.uuid4(), again=None)
        self.run_dates()
        self.assertFalse(self.served(dateless)['date_read']['again'], 'control: not offered while open')
        closed(self.ws)
        self.assertEqual(self.again(left).get('error'), NOT_WAITING, 'a left-out file: not_waiting first')
        self.assertEqual(self.again(dateless).get('error'), CLOSED, 'the closed sentence before not_again')
        # access first: the reviewer made a viewer here, still a reviewer of another practice (so not a whole 403)
        models.Membership.objects.create(user=self.reviewer, workspace=f.workspace('Synthetic Other Practice'),
                                         role=models.Membership.REVIEWER)
        models.Membership.objects.filter(user=self.reviewer, workspace=self.ws).update(role=models.Membership.VIEWER)
        self.assertEqual(self.again(dateless, seen=self.served(dateless)['date_read']).get('error'), ACCESS, 'access first')

    def test_s3_api_md_says_the_order_the_code_checks(self):
        api = ' '.join((ROOT / 'API.md').read_text(encoding='utf-8').split())
        self.assertNotIn('the closed practice\'s own sentence, before any other reason', api,
                         'API.md says the closed sentence comes before every other reason; the code answers access, '
                         'not_waiting and changed first')
        self.assertIn('refused in a closed practice in the closed practice\'s own sentence once the reviewer\'s access, the '
                      'document still waiting and the card\'s `seen` have been checked', api)
        self.assertIn('before `not_again` and a standing hold', api)
        code = ' '.join(re.sub(r'\n\s*#\s*', ' ', (ROOT / 'studio' / 'bulk.py').read_text(encoding='utf-8')).split())
        self.assertNotIn('a closed practice\'s own sentence first', code, 'read_again\'s comment says the closed sentence comes first')


# --- R20-PAGEMERGE-1: billing's refusal of a bring-back in a practice now on the monthly bill ------------------------------

@override_settings(BILLING='enforce', DOCUMENT_PRICE_CENTS=800)
class MonthlyBackWordsTests(Posting, DatesCase):
    """Prepaid, the first credit tier (limit $16), nothing paid, a price of $8 (the finding's own input)."""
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

    def left_out_a(self):
        """A and B waiting at $8, A left out, C waiting: B and C hold the $16 limit whole."""
        batch = uuid.uuid4()
        a = self.uploaded(self.note('A'), batch=batch, again=None)
        self.uploaded(self.note('B'), batch=batch, again=None)
        self.run_dates()
        self.assertEqual(self.leave_out(a)['outcome'], 'left_out')
        self.uploaded(self.note('C'), batch=uuid.uuid4(), again=None)
        self.run_dates()
        return a

    def test_p1_a_prepaid_file_left_out_in_a_practice_now_on_the_monthly_bill_is_refused_naming_no_prepaid_balance(self):
        a = self.left_out_a()
        billing.change_method(self.account, method=billing.MONTHLY, by=self.operator, requested_by='Dr Synthetic, by phone')
        self.assertIsNone(billing.figures(self.account).available_cents, 'control: no available figure on the monthly bill')
        answer = self.bring_back(a)
        self.assertEqual((answer['outcome'], answer.get('billing'), answer.get('error')), ('refused', billing.NO_FUNDS, BACK_FUNDS_MONTHLY),
                         answer)
        self.assertNotIn('prepaid', answer['error'], 'a prepaid balance named to a practice that has none')
        self.assertNotIn('available', answer['error'], 'a figure named that the monthly page never shows')
        self.assertEqual(Encounter.objects.get(pk=a.pk).state, bulk.LEFT_OUT, 'the refusal changed the document')
        # the way on as said: CPT Studio records a payment that allows it
        self.pay(800)
        self.assertEqual(self.bring_back(a)['outcome'], 'brought_back', 'the payment the words name did not bring it back')

    def test_p1_control_a_prepaid_practice_keeps_repair_19_s_words(self):
        """A pin, held on bdb0102e9 too."""
        a = self.left_out_a()
        self.assertEqual(billing.figures(self.account).available_cents, 0, 'control: B and C hold the limit whole')
        answer = self.bring_back(a)
        self.assertEqual((answer['outcome'], answer.get('error')), ('refused', BACK_FUNDS), answer)
        self.pay(800)
        self.assertEqual(self.bring_back(a)['outcome'], 'brought_back')

    def test_p1_api_md_names_the_monthly_words(self):
        api = ' '.join((ROOT / 'API.md').read_text(encoding='utf-8').split())
        self.assertIn(BACK_FUNDS_MONTHLY, api)


class WordsTests(SimpleTestCase):
    def test_the_new_words_are_their_own(self):
        self.assertNotEqual(HELD_RETRY, bulk.RETRY_REFUSED[bulk.NEEDS_DATE])
        self.assertTrue(BACK_FUNDS_MONTHLY.startswith('It was not brought back: '))
