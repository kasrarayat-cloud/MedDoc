"""Release 4, lane BS (PLAN 3.5; CONTRACT sections T, R and A): the operator console's billing pages, acts and fragments,
studio.billing_console - every page recorded before it is built and naming documents by reference only; every act
refused without a recent key, without "Requested by", with a reason outside its list, or with a nonce already used
(a refund: once per charge, its nonce read for its form only - CONTRACT M keys it by its charge; NEEDS 21, G8's wording
the lead's), and otherwise writing exactly its one row (lane BC's writer, which writes its audit event); a closed practice's account
read-only; the workspace card and the document line in each of their forms; nothing at all while billing is off. Lane
BC's part is played by tests.test_billing_api's FakeBilling (see that module).

Synthetic data only; nothing is sent.
"""
from __future__ import annotations

import csv
import html
import io
import json
import re
import threading
import time
import uuid
from datetime import date, timedelta
from unittest import mock

from django.conf import settings
from django.db import connection
from django.template.loader import get_template, render_to_string
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import audit, billing, billing_api, billing_console, models, read_audit, record_bundle, request_meta
from tests.support import operator as ops
from tests.support import rounds as r
from tests.test_billing_api import (S0_7_PHRASE, BillingCase, ConcurrentCase, FakeAccount, FakeEntry, FakeRequest,
                                    utc)
from tests.test_billing_csv import LINE_BREAK_NAMES, live_when_read_with_semicolons, records_read
from tests.test_frontend import PLAIN_STATIC

Round = models.CodingRound
CONSOLE_VIEWS = (read_audit.OPS_BILLING, read_audit.OPS_BILLING_ACCOUNT, read_audit.OPS_BILLING_EXPORT)
WRITERS = ('request_funds', 'change_method', 'record_payment', 'give_bonus', 'refund_document', 'set_credit_limit')


@override_settings(STORAGES=PLAIN_STATIC)  # the console's pages name their fonts by the static tag
class ConsoleCase(BillingCase):
    def setUp(self):
        super().setUp()
        self.operator = r.f.user('platform-operator')
        self.console = ops.admin_client(self.operator)
        self.url = f'/ops/billing/{self.ws.pk}'

    def stale(self, client=None):
        """The console client with its key touched an hour ago: every act asks for it again."""
        client = client or self.console
        session = client.session
        session[request_meta.SESSION_SECOND_FACTOR_AT] = request_meta.epoch_seconds() - 3600
        session.save()
        return client

    def act(self, name, client=None, **fields):
        return (client or self.console).post(f'{self.url}/{name}', fields, secure=True,  # the form's own origin
                                             HTTP_REFERER=f'https://{settings.ADMIN_HOST}{self.url}')

    def page(self, url=None, **query):
        response = self.console.get(url or self.url, query)
        self.assertEqual(response.status_code, 200, response.content[:400])
        return html.unescape(response.content.decode())

    def console_reads(self, view):
        return list(models.AccessRecord.objects.filter(view=view).order_by('created_at', 'pk'))

    def writes(self):
        return [call for call in self.fake.calls if call[0] in WRITERS]

    def document(self, title='Synthetic colonoscopy note', workspace=None):
        workspace = workspace or self.ws
        return r.f.encounter(workspace, self.reviewer if workspace == self.ws else self.outsider, title=title)

    def assertBack(self, response, key, code):
        self.assertEqual(response.status_code, 303, response.content[:300])
        self.assertEqual(response['Location'], f'{self.url}?{key}={code}')

    def method_form(self, method, **changes):
        """The method form as the account page draws it now, with its hidden fields (round 1, BS-r1-0-1: the number of
        changes of the method the page was drawn after), choosing ``method``."""
        drawn = re.search(rf'action="{self.url}/method">(.*?)</form>', self.page(), re.S).group(1)
        form = dict(re.findall(r'<input type="hidden" name="(?!csrfmiddlewaretoken)([a-z_]+)" value="([^"]*)">', drawn))
        form.update({'method': method, 'requested_by': 'Grace Mbeki, owner, by phone'})
        form.update(changes)
        return form


def payment_form(**changes):
    form = {'amount': '80.00', 'paid_by': billing.BANK_TRANSFER, 'reference': 'WIRE 2026-1130',
            'received_on': '2026-11-29', 'requested_by': 'Grace Mbeki, by phone', 'nonce': str(uuid.uuid4())}
    form.update(changes)
    return form


def bonus_form(**changes):
    form = {'amount': '1600', 'reason': 'service_down', 'note': 'With our apologies.',
            'requested_by': 'Grace Mbeki, by phone', 'nonce': str(uuid.uuid4())}
    form.update(changes)
    return form


def limit_form(**changes):
    form = {'use': 'own', 'limit': '40.00', 'reason': 'practice_asked', 'requested_by': 'Grace Mbeki, ticket 1042',
            'nonce': str(uuid.uuid4())}
    form.update(changes)
    return form


class OffTests(ConsoleCase):
    @override_settings(BILLING=billing.OFF)
    def test_off_every_page_and_act_answers_an_operator_what_an_unknown_address_answers(self):
        unknown = self.console.get('/ops/billing-nothing-here')
        for method, url in ([('get', path) for path in ('/ops/billing', '/ops/billing/export.csv', self.url)]
                            + [('post', f'{self.url}/{act}') for act in ('payment', 'bonus', 'refund', 'method',
                                                                         'credit-limit')]):
            for client in (self.console, self.stale(ops.admin_client(r.f.user()))):
                with self.subTest(url=url):
                    response = getattr(client, method)(url, payment_form() if method == 'post' else None)
                    self.assertEqual((response.status_code, response.content), (404, unknown.content))
        self.assertEqual(models.AccessRecord.objects.filter(view__in=CONSOLE_VIEWS).count(), 0)
        self.assertEqual((self.fake.calls, FakeAccount.objects.count()), ([], 0))

    @override_settings(BILLING=billing.OFF)
    def test_off_the_workspace_and_document_pages_draw_no_billing(self):
        enc = self.done()
        for url in (f'/ops/workspaces/{self.ws.pk}', f'/ops/encounters/{enc.pk}'):
            with self.subTest(url=url):
                text = self.page(url)
                self.assertNotIn('Billing account', text)
                self.assertNotIn('Charged to the practice', text)
        self.assertEqual(self.fake.calls, [])


class IndexTests(ConsoleCase):
    def test_every_practice_is_listed_by_its_figures_and_the_read_names_no_document(self):
        account = self.account()
        enc = self.document('Synthetic Quokka colonoscopy title')
        self.fake.entry(account, billing.PAYMENT, amount=8000, paid_by=billing.CHECK, reference='CHK 1',
                        received_on=date(2026, 11, 2), at=utc(2026, 11, 2, 9))
        self.fake.charge(account, enc)
        models.Workspace.objects.filter(pk=self.other_ws.pk).update(closed_at=timezone.now())
        text = self.page('/ops/billing')
        for words in (self.ws.name, self.other_ws.name, 'Closed', 'Prepaid balance', '$72.00', '2026-11-02', 'Never',
                      'Export CSV', '$8.00 per document', 'Not measured yet', '$25.00'):
            with self.subTest(words=words):
                self.assertIn(words, text)
        self.assertNotIn('Quokka', text)
        record, = self.console_reads(read_audit.OPS_BILLING)
        self.assertEqual((record.encounter_ids, record.count, record.actor_role, record.workspace_id),
                         ([], 2, read_audit.OPERATOR_ROLE, None))

    def test_the_tiles_and_the_practices_that_cannot_upload(self):
        stuck = self.account()
        FakeAccount.objects.filter(pk=stuck.pk).update(credit_limit_cents=0)  # nothing available: uploads pause
        other = self.account(self.other_ws)
        self.fake.entry(other, billing.PAYMENT, amount=40000, paid_by=billing.CHECK, reference='CHK 2',
                        received_on=date(2026, 11, 1))
        now = timezone.now()
        self.fake.entry(other, billing.BONUS, amount=1600, reason='goodwill', at=now)
        self.fake.entry(other, billing.BONUS, amount=800, reason='goodwill', at=now - timedelta(days=40))
        refunded = self.fake.charge(other, self.document(workspace=self.other_ws), at=now)
        self.fake.entry(other, billing.REFUND, amount=800, refund_of=refunded, encounter_id=refunded.encounter_id,
                        reason='review_failed', at=now)
        text = self.page('/ops/billing')
        self.assertIn(f'1 open practice cannot upload: <a href="{self.url}">{self.ws.name}</a>.', text)
        self.assertIn('$424.00', text)  # in balances: 400 + 16 - 8 + 8 + 8 (the older bonus, the other practice)
        self.assertIn('$24.00', text)  # bonuses and refunds this month: the $16.00 bonus and the $8.00 refund
        self.assertIn('Practices that cannot upload, of 2 open', text)

    def test_a_balance_below_zero_is_owed_and_never_netted_against_money_held(self):
        # round 2, BS-r2-2-3 (R4-3; CONTRACT J1: a balance is below 0 while credit is in use): a practice's negative
        # balance is money it owes CPT Studio, not money in a balance - the tile sums the balances above zero, and says
        # apart what the balances below zero owe
        paid = self.account()
        self.fake.entry(paid, billing.PAYMENT, amount=10000, paid_by=billing.CHECK, reference='CHK 1',
                        received_on=date(2026, 11, 1))
        owing = self.account(self.other_ws)
        for number in range(2):  # two documents charged, nothing paid: the tier's $16.00 of credit used
            self.fake.charge(owing, self.document(f'Synthetic note {number}', workspace=self.other_ws))
        self.assertEqual(billing.figures(owing).balance_cents, -1600)
        text = self.page('/ops/billing')
        self.assertIn('<span class="value">$100.00</span><span class="label">In balances, bonuses included, closed '
                      'practices too; balances below zero owe $16.00</span>', text)
        self.assertNotIn('$84.00', text)  # never the two netted

    def test_a_read_that_cannot_be_recorded_shows_nothing(self):
        with mock.patch.object(read_audit, 'record', side_effect=read_audit.NotRecorded(read_audit.NOT_RECORDED)):
            response = self.console.get('/ops/billing')
        self.assertEqual((response.status_code, response.content.decode()), (503, read_audit.NOT_RECORDED))

    def test_the_page_says_what_each_act_needs_as_the_acts_ask_for_it(self):
        # round 3, BS-r3-0-1 (K22's words, on the Billing page too): every act needs the key and who at the practice
        # asked, but only a bonus, a refund and a credit limit a reason from their list - a payment is asked how it was
        # received, and a change of method has no reason (CONTRACT P2; NEEDS 20) - so the page never says every act
        # needs a reason, and says what each act asks as the account page does
        text = self.page('/ops/billing')
        self.assertIn('Every act needs your security key and who at the practice asked; a bonus, a refund and a credit '
                      'limit also need a reason from their list, and a payment how it was received. Every act is '
                      'recorded in Activity.', text)
        self.assertNotIn('a reason and who at the practice asked', text)
        # the sentence's facts: a payment and a change of method, sent with no reason, are done; the three are refused
        self.assertBack(self.act('payment', **payment_form()), 'done', 'payment')
        self.assertBack(self.act('method', **self.method_form(billing.MONTHLY)), 'done', 'method')
        for name, form in (('bonus', bonus_form(reason='')), ('credit-limit', limit_form(reason='')),
                           ('refund', {'document': str(uuid.uuid4()), 'reason': '', 'requested_by': 'Grace',
                                       'nonce': str(uuid.uuid4())})):
            with self.subTest(act=name):
                self.assertBack(self.act(name, **form), 'error', 'reason')
        # and the account page's own comment, which no page shows: a refund's nonce guards its form only (NEEDS 21)
        source = get_template('studio/ops_billing_account.html').template.source
        self.assertNotIn('the nonce of a payment, a bonus, a refund or a credit limit', source)
        self.assertIn("the nonce of a payment, a bonus or a credit limit, and the method form's count of the changes of "
                      "the method its page was drawn after; a refund's nonce is read for its form only", source)


class AccountTests(ConsoleCase):
    def test_documents_show_by_reference_never_by_title_and_the_read_names_them_first(self):
        account = self.account()
        first, second = self.document('Synthetic Quokka title one'), self.document('Synthetic Quokka title two')
        self.fake.entry(account, billing.PAYMENT, amount=8000, paid_by=billing.CHECK, reference='CHK 1',
                        received_on=date(2026, 11, 1), at=utc(2026, 11, 1, 1))
        self.fake.charge(account, first, at=utc(2026, 11, 1, 2))
        self.fake.charge(account, second, at=utc(2026, 11, 1, 3))
        self.fake.not_charged(account, second, 2, 'failed', at=utc(2026, 11, 1, 4))
        text = self.page()
        self.assertNotIn('Quokka', text)
        for enc in (first, second):
            self.assertIn(f'href="/ops/encounters/{enc.pk}">{str(enc.pk)[:8]}</a>', text)
        self.assertIn('Not charged', text)
        self.assertIn('The coding review could not finish.', text)
        self.assertIn('$64.00', text)  # the balance after the newest row
        record, = self.console_reads(read_audit.OPS_BILLING_ACCOUNT)
        self.assertEqual((record.workspace_id, record.count, record.filters), (self.ws.pk, 4, {'before': None}))
        self.assertEqual(set(record.encounter_ids), {str(first.pk), str(second.pk)})
        with mock.patch.object(read_audit, 'record', side_effect=read_audit.NotRecorded(read_audit.NOT_RECORDED)):
            refused = self.console.get(self.url)
        self.assertEqual((refused.status_code, refused.content.decode()), (503, read_audit.NOT_RECORDED))

    def test_the_operator_reads_who_acted_and_who_asked_and_a_closed_practice_offers_only_its_three_acts(self):
        self.act('bonus', **bonus_form())
        self.fake.charge(self.account(), self.document())
        text = self.page()
        self.assertIn(f'{self.operator.label()} ({self.operator.username})', text)
        self.assertIn('Requested by Grace Mbeki, by phone', text)
        self.assertIn('CPT Studio', text)  # the charge, a row no person wrote
        for act in ('payment', 'bonus', 'refund', 'method', 'credit-limit'):
            self.assertIn(f'action="{self.url}/{act}"', text)
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        text = self.page()
        # the lead's R4-20 (lane INT re-pinned this test, which held "its account cannot be changed here"): a closed
        # practice takes a payment of what it still owes, the refund of a document charged after it closed, and the
        # reversal of a payment or a bonus - never a bonus, a credit limit or a change of method
        self.assertIn('This practice is closed: only a payment of what it still owes, the refund of a document charged '
                      'after it closed and the reversal of a payment or a bonus can be recorded here.', text)
        self.assertIn('no rule yet for paying back the balance of a closed practice', text)
        for act in ('bonus', 'method', 'credit-limit'):
            self.assertNotIn(f'action="{self.url}/{act}"', text)
        self.assertIn(f'action="{self.url}/refund"', text)  # its form: no document charged after the close
        self.assertIn('No charged document to refund that was charged after the practice closed.', text)
        self.assertIn('It owes nothing, so no payment can be recorded for it.', text)  # its balance holds $8.00
        self.assertNotIn(f'action="{self.url}/payment"', text)
        self.assertEqual(text.count('#reverse">Reverse</a>'), 1)  # the bonus, reversible: R4-19 allows it too

    def test_a_closed_practice_that_owes_its_credit_is_told_so_never_that_money_is_in_its_balance(self):
        # round 2, BS-r2-2-3: the closed notice's "still in its balance" is for money the practice holds; a closed
        # practice whose balance is below zero owes it, and the notice says that instead
        account = self.account()
        for number in range(2):
            self.fake.charge(account, self.document(f'Synthetic note {number}'))
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        text = self.page()
        self.assertIn('Its people can still sign in and read; it owes $16.00 of the credit it used.', text)
        self.assertNotIn('still in its balance', text)
        FakeEntry.objects.filter(kind=billing.DOCUMENT_CHARGE).delete()
        self.fake.entry(account, billing.BONUS, amount=1600, reason='goodwill')  # the control: money it holds
        self.assertIn('$16.00 is still in its balance, and there is no rule yet for paying back the balance of a '
                      'closed practice.', self.page())

    def test_the_page_says_where_who_asked_reaches_the_practice(self):
        # round 1, BS-r1-1-4: who asked is never in the practice's Billing view or its CSV. Round 1 of the integration's
        # refutation, INT-r1-2-0 and INT-r1-5-0 (PLAN R4-15 "never shown to the practice", CONTRACT M "console only",
        # R4-19 5 with D509 10): nor in the audit rows of its end-of-contract export (studio.record_bundle's), which had
        # held every billing act's Requested by - so the page now says the practice never sees who asked, anywhere,
        # while the operators' own record keeps it (D509 8)
        self.act('bonus', **bonus_form())
        self.assertTrue(models.AuditEvent.objects.filter(event='billing.bonus_given',
                                                         data__requested_by='Grace Mbeki, by phone').exists())
        trail = [row for row in record_bundle._audit_trail(self.ws) if row['event'] == 'billing.bonus_given']
        self.assertEqual([(row['data'].get('requested_by'), row['by']) for row in trail], [(None, 'CPT Studio')])
        self.assertNotIn('Grace Mbeki', self.owner_client.get('/api/billing').content.decode())
        self.assertNotIn('Grace Mbeki', self.owner_client.get('/api/billing/activity.csv').content.decode())
        page = self.page()
        self.assertNotIn("recorded in the practice's audit trail", page)
        self.assertIn('Who asked is never shown to the practice, there or in the data it receives at the end of its '
                      "contract, which names each act CPT Studio's and leaves out a credit limit's reason too.", page)

    def test_the_page_says_what_of_each_act_the_practice_reads(self):
        # round 2, BS-r2-0-1 (K22): the practice reads a bonus and a refund with their reason (CONTRACT J2: the reason's
        # sentence), a payment with how it was received, and a credit limit with its new limit - never the limit's
        # reason, which is written for the operator ('Its payments were late') - so the page says exactly that.
        # Round 3, BS-r3-1-2 and BS-r3-2-2: and a payment with its reference (J2: "and its reference"), a bonus with its
        # note - what an operator types as a reference is read by the practice, so the sentence and the reference's
        # hint say so before the act, as the note's hint does
        self.assertBack(self.act('credit-limit', **limit_form()), 'done', 'credit_limit')
        self.assertBack(self.act('bonus', **bonus_form()), 'done', 'bonus')
        self.assertBack(self.act('payment', **payment_form(reference='INV 2026 KR 1001')), 'done', 'payment')
        ledger = self.owner_client.get('/api/billing').json()['ledger']
        text = self.owner_client.get('/api/billing/activity.csv').content.decode('utf-8')
        detail = {row['kind']: row['detail'] for row in ledger}
        self.assertEqual(detail[billing.CREDIT_LIMIT_CHANGED], billing_api.LIMIT_SET.format(amount='$40.00'))
        self.assertIn(billing.BONUS_REASONS['service_down'], detail[billing.BONUS])
        self.assertTrue(detail[billing.BONUS].endswith('With our apologies.'))  # and its note
        self.assertEqual(detail[billing.PAYMENT], 'Bank transfer, INV 2026 KR 1001')  # how, and its reference
        self.assertIn('Payment received: Bank transfer, INV 2026 KR 1001', text)
        for reason in billing.CREDIT_LIMIT_REASONS.values():
            with self.subTest(reason=reason):
                self.assertNotIn(reason, json.dumps(ledger))
                self.assertNotIn(reason, text)
        page = self.page()
        self.assertIn('The practice sees each act in its own account activity as CPT Studio\'s, never with your name - '
                      'a bonus with its reason and its note, a refund with its reason, a payment with how it was '
                      'received and its reference, and a credit limit with its new limit but not its reason.', page)
        self.assertNotIn("with its reason and as CPT Studio's", page)
        self.assertNotIn('a payment with how it was received, and a credit limit', page)
        self.assertIn('<label>Its reference<input type="text" name="reference" required maxlength="60"><span '
                      'class="hint">Letters, digits, spaces and . _ : / # -, with at least one digit. Shown in the '
                      "practice's account activity. Never patient details.</span></label>", page)

    def test_the_console_reads_an_asker_with_no_name_of_their_own_by_their_label(self):
        # round 3, BS-r3-1-4 (A3, NEEDS 23: the console keeps the label): an owner with no display name, and one whose
        # display name is the username (manage.py provision's default), each read as "an owner of your practice" on the
        # practice's surfaces (round 1, BS-r1-1-3) - but the operator's account activity and export read the label,
        # as its Requests table and Who do, never words addressed to the practice
        owner = models.Membership.OWNER
        nameless, provisioned = r.f.member(self.ws, role=owner), r.f.member(self.ws, role=owner)
        models.User.objects.filter(pk=nameless.pk).update(display_name='')
        models.User.objects.filter(pk=provisioned.pk).update(display_name=provisioned.username)
        for user in (nameless, provisioned):
            user.refresh_from_db()
            asked = self.post(self.client_for(user), '/api/billing/funds-request',
                              {'amount_cents': 8000, 'client_key': str(uuid.uuid4())})
            self.assertEqual(asked.status_code, 201, asked.content)
        page = self.page()
        export = self.console.get('/ops/billing/export.csv').content.decode('utf-8')
        asks = {(row[3], row[5]) for row in csv.reader(io.StringIO(export, newline=''))
                if row[3].startswith('Funds requested')}
        labels = {user.label(): user.username for user in (nameless, provisioned)}
        self.assertEqual(set(labels), {nameless.username, provisioned.username})  # each label is the username here
        for label, username in labels.items():
            with self.subTest(label=label):
                self.assertIn(f'<span class="muted">$80.00, asked by {label}</span>', page)
                self.assertIn((f'Funds requested: $80.00, asked by {label}', f'{label} ({username})'), asks)
        self.assertEqual(len(asks), 2)
        self.assertNotIn(billing_api.UNNAMED_ASKER, page)
        self.assertNotIn(billing_api.UNNAMED_ASKER, export)
        # the practice's own surfaces keep their words (round 1, BS-r1-1-3)
        ledger = self.owner_client.get('/api/billing').json()['ledger']
        self.assertEqual([row['detail'] for row in ledger if row['kind'] == billing.FUNDS_REQUESTED],
                         [f'$80.00, asked by {billing_api.UNNAMED_ASKER}'] * 2)
        practice_csv = self.owner_client.get('/api/billing/activity.csv').content.decode('utf-8')
        self.assertEqual(practice_csv.count(f'Funds requested: $80.00, asked by {billing_api.UNNAMED_ASKER}'), 2)
        for username in labels.values():
            self.assertNotIn(username, practice_csv)

    def test_the_console_reads_a_payment_or_a_refund_in_parts_as_parts_of_one_act(self):
        # round 4, BS-r4-2-0: the account page's activity and the export's What read each part of an act lane BC writes
        # in parts as the practice reads it - what of the act's whole it is and where it went
        self.plant_parts()
        page = self.page()
        for _kind, _text, detail in self.PARTS_READ:
            if detail:
                with self.subTest(detail=detail):
                    self.assertIn(detail, page)
        export = list(csv.reader(io.StringIO(self.console.get('/ops/billing/export.csv').content.decode('utf-8'),
                                             newline='')))
        self.assertEqual([row[3] for row in export[1:] if row[1] == str(self.ws.pk)],
                         [text if detail is None else f'{text}: {detail}' for _kind, text, detail in self.PARTS_READ])

    def test_a_later_page_follows_the_cursor_and_an_unreadable_one_shows_the_newest(self):
        account = self.account()
        for number in range(55):
            self.fake.charge(account, self.document(f'Synthetic note {number}'),
                             at=utc(2026, 11, 1) + timedelta(minutes=number))
        first = self.page()
        self.assertIn('Older &rarr;'.replace('&rarr;', '→'), first)
        cursor = self.fake.ledger_page(account)[1]
        older = self.page(before=cursor)
        self.assertIn('← Newest', older)
        self.assertEqual(older.count('href="/ops/encounters/'), 5)
        newest = self.page(before='not-a-cursor')
        self.assertIn('could not be read, so its newest entries are shown', newest)
        self.assertEqual([record.filters for record in self.console_reads(read_audit.OPS_BILLING_ACCOUNT)],
                         [{'before': None}, {'before': cursor}, {'before': None}])


class ActTests(ConsoleCase):
    def test_each_act_writes_its_one_row_with_what_the_form_gave_and_answers_done(self):
        account = self.account()
        charged = self.document('Synthetic charged note')
        charge = self.fake.charge(account, charged)
        asked = FakeRequest.objects.create(account=account, amount_cents=8000, requested_by_id=self.owner.pk,
                                           client_key=uuid.uuid4())
        forms = {'payment': payment_form(funds_request=str(asked.pk)), 'bonus': bonus_form(),
                 'credit-limit': limit_form(),
                 'refund': {'document': str(charged.pk), 'reason': 'review_failed', 'requested_by': 'Grace',
                            'nonce': str(uuid.uuid4())},
                 'method': self.method_form(billing.MONTHLY, requested_by='Grace, owner, by email')}
        for act, form in forms.items():
            with self.subTest(act=act):
                self.assertBack(self.act(act, **form), 'done', act.replace('-', '_'))
        writes = self.writes()
        nonce = {name: uuid.UUID(form['nonce']) for name, form in forms.items() if 'nonce' in form}
        self.assertEqual(writes, [
            ('record_payment', account.pk, 8000, billing.BANK_TRANSFER, 'WIRE 2026-1130', date(2026, 11, 29),
             'Grace Mbeki, by phone', self.operator.pk, nonce['payment'], asked.pk),
            ('give_bonus', account.pk, 1600, 'service_down', 'With our apologies.', 'Grace Mbeki, by phone',
             self.operator.pk, nonce['bonus']),
            ('set_credit_limit', account.pk, 4000, 'practice_asked', 'Grace Mbeki, ticket 1042', self.operator.pk,
             nonce['credit-limit']),
            ('refund_document', account.pk, charge.pk, 'review_failed', 'Grace', self.operator.pk, nonce['refund']),
            ('change_method', account.pk, billing.MONTHLY, self.operator.pk, 'Grace, owner, by email')])
        self.assertEqual(sorted(FakeEntry.objects.exclude(kind=billing.DOCUMENT_CHARGE).values_list('kind', flat=True)),
                         sorted([billing.PAYMENT, billing.BONUS, billing.CREDIT_LIMIT_CHANGED, billing.REFUND,
                                 billing.METHOD_CHANGED]))
        self.assertEqual(models.AuditEvent.objects.filter(event__in=(
            'billing.payment_recorded', 'billing.bonus_given', 'billing.credit_limit_changed',
            'billing.document_refunded', 'billing.method_changed')).count(), 5)
        done = self.page(self.url, done='bonus')
        self.assertIn(billing_console.DONE['bonus'], done)

    def test_every_act_without_a_recent_key_is_sent_to_the_key_and_writes_nothing(self):
        charged = self.document()
        self.fake.charge(self.account(), charged)
        stale = self.stale()
        forms = {'payment': payment_form(), 'bonus': bonus_form(), 'credit-limit': limit_form(),
                 'refund': {'document': str(charged.pk), 'reason': 'review_failed', 'requested_by': 'Grace',
                            'nonce': str(uuid.uuid4())},
                 'method': {'method': billing.MONTHLY, 'requested_by': 'Grace'}}
        for act, form in forms.items():
            with self.subTest(act=act):
                response = self.act(act, client=stale, **form)
                self.assertEqual(response.status_code, 303)
                self.assertTrue(response['Location'].startswith('/login/second-factor?next='), response['Location'])
                self.assertIn('%2Fops%2Fbilling%2F', response['Location'])
        self.assertEqual(self.writes(), [])

    def test_every_act_is_refused_without_requested_by_or_with_a_reason_outside_its_list(self):
        charged = self.document()
        self.fake.charge(self.account(), charged)
        refund = {'document': str(charged.pk), 'reason': 'review_failed', 'nonce': str(uuid.uuid4())}
        for act, form in (('payment', payment_form()), ('bonus', bonus_form()), ('credit-limit', limit_form()),
                          ('refund', refund), ('method', {'method': billing.MONTHLY})):
            for requested in ('', '   ', 'x' * 121, '​Grace', '...'):
                with self.subTest(act=act, requested=requested):
                    self.assertBack(self.act(act, **{**form, 'requested_by': requested}), 'error', 'requested_by')
            if act != 'method':
                for reason in ('', 'nope', 'Service_down', 'welcome' if act != 'bonus' else 'uploaded_by_mistake'):
                    with self.subTest(act=act, reason=reason):
                        form = {**form, 'requested_by': 'Grace', 'nonce': str(uuid.uuid4())}
                        if act == 'payment':  # a payment's "reason" is how it was received
                            self.assertBack(self.act(act, **{**form, 'paid_by': reason}), 'error', 'paid_by')
                        elif act == 'credit-limit':
                            self.assertBack(self.act(act, **{**form, 'reason': reason}), 'error', 'reason')
                        else:
                            self.assertBack(self.act(act, **{**form, 'reason': reason}), 'error', 'reason')
        self.assertEqual(self.writes(), [])

    def test_a_nonce_already_used_writes_nothing_more_whatever_the_form_asks(self):
        for act, form, changed in (('payment', payment_form(), {'amount': '800.00'}),
                                   ('bonus', bonus_form(), {'amount': '8000'}),
                                   ('credit-limit', limit_form(), {'limit': '400.00'})):
            with self.subTest(act=act):
                self.assertBack(self.act(act, **form), 'done', act.replace('-', '_'))
                self.assertBack(self.act(act, **form), 'error', 'reused')  # the form sent twice
                self.assertBack(self.act(act, **{**form, **changed}), 'error', 'reused')  # and its nonce reused
        self.assertEqual(sorted(FakeEntry.objects.values_list('kind', flat=True)),
                         sorted([billing.PAYMENT, billing.BONUS, billing.CREDIT_LIMIT_CHANGED]))
        self.assertEqual(len(self.writes()), 3)
        for act, form in (('payment', payment_form(nonce='')), ('bonus', bonus_form(nonce='not-a-uuid')),
                          ('credit-limit', limit_form(nonce=str(uuid.uuid4())[:-1]))):
            with self.subTest(act=act):
                self.assertBack(self.act(act, **form), 'error', 'form')
        self.assertEqual(len(self.writes()), 3)

    def test_a_refund_is_once_and_only_of_this_practices_charged_document(self):
        account = self.account()
        charged, uncharged = self.document('Synthetic charged'), self.document('Synthetic uncharged')
        self.fake.charge(account, charged)
        foreign = self.document('Synthetic foreign', workspace=self.other_ws)
        foreign_charge = self.fake.charge(self.account(self.other_ws), foreign)

        def refund(document):
            return self.act('refund', document=document, reason='uploaded_by_mistake', requested_by='Grace',
                            nonce=str(uuid.uuid4()))
        self.assertBack(refund(str(charged.pk)), 'done', 'refund')
        # the same refund again: lane BC's writer (and the fake, since round 3) answers its first row, a replay that
        # writes nothing - read as already refunded, never as done (round 3, BS-r3-1-1)
        self.assertBack(refund(str(charged.pk)), 'error', 'refunded')
        for document in (str(uncharged.pk), str(foreign.pk), 'not-a-document', '', str(uuid.uuid4())):
            with self.subTest(document=document):
                self.assertBack(refund(document), 'error', 'not_charged')
        self.assertEqual(FakeEntry.objects.filter(kind=billing.REFUND).count(), 1)
        # another practice's charge is never handed to lane BC (whose own rule is a second guard)
        self.assertEqual([call for call in self.writes() if call[0] == 'refund_document' and call[2] == foreign_charge.pk],
                         [])

    def test_a_refunds_nonce_is_read_for_its_form_and_a_refund_is_once_per_charge(self):
        # round 1, BS-r1-1-0: CONTRACT M keys a refund by its charge (refund:<entry>), never by the form's nonce, so the
        # nonce is checked for its form only - a refund form sent again naming another charged document refunds that
        # document too, once (an act the operator chose, behind the key, with its reason and Requested by), and the
        # same document is never refunded twice
        account = self.account()
        first, second = self.document('Synthetic refund one'), self.document('Synthetic refund two')
        charges = [self.fake.charge(account, first), self.fake.charge(account, second)]
        nonce = str(uuid.uuid4())
        form = {'reason': 'review_failed', 'requested_by': 'Grace', 'nonce': nonce}
        self.assertBack(self.act('refund', document=str(first.pk), **form), 'done', 'refund')
        self.assertBack(self.act('refund', document=str(second.pk), **form), 'done', 'refund')
        # lane BC (and the fake) answers it as a replay, which writes nothing: already refunded (round 3, BS-r3-1-1)
        self.assertBack(self.act('refund', document=str(first.pk), **form), 'error', 'refunded')
        refunds = FakeEntry.objects.filter(kind=billing.REFUND)
        self.assertEqual(sorted(refunds.values_list('refund_of_id', flat=True)), sorted(charge.pk for charge in charges))
        self.assertFalse(FakeEntry.objects.filter(idem_key=f'nonce:{nonce}').exists())  # the nonce keys no row
        for bad in ('', 'not-a-uuid', nonce[:-1], None):
            with self.subTest(nonce=bad):
                sent = {key: value for key, value in form.items() if key != 'nonce' or bad is not None}
                if bad is not None:
                    sent['nonce'] = bad
                self.assertBack(self.act('refund', document=str(second.pk), **sent), 'error', 'form')
        self.assertEqual(refunds.count(), 2)

    def test_a_refund_sent_again_from_a_second_tab_is_answered_already_refunded_and_writes_nothing(self):
        # round 3, BS-r3-1-1: two tabs of the account page, both drawn before any refund (each with its own nonce, both
        # offering the document). The second tab's refund - the same document, reason and Requested by - is lane BC's
        # replay of the first (it answers the first row and writes nothing), so the operator reads that the document
        # was already refunded, as for another reason or another Requested by, never that it was refunded now
        account = self.account()
        charged = self.document('Synthetic refunded note')
        self.fake.charge(account, charged)

        def tab():
            drawn = re.search(rf'action="{self.url}/refund">(.*?)</form>', self.page(), re.S).group(1)
            self.assertIn(f'<option value="{charged.pk}">', drawn)  # the document is offered
            return re.search(r'name="nonce" value="([^"]+)"', drawn).group(1)
        first, second = tab(), tab()
        self.assertNotEqual(first, second)
        form = {'document': str(charged.pk), 'reason': 'review_failed', 'requested_by': 'Grace Mbeki, by phone'}
        self.assertBack(self.act('refund', nonce=first, **form), 'done', 'refund')

        def written():
            return (FakeEntry.objects.filter(kind=billing.REFUND).count(),
                    models.AuditEvent.objects.filter(event='billing.document_refunded').count())
        self.assertEqual(written(), (1, 1))
        for name, sent in (('the second tab', {**form, 'nonce': second}),
                           ('the first tab sent again', {**form, 'nonce': first}),
                           ('Requested by typed with other spaces', {**form, 'nonce': second,
                                                                     'requested_by': '  Grace  Mbeki,  by phone '}),
                           ('another reason', {**form, 'nonce': second, 'reason': 'uploaded_by_mistake'}),
                           ('another Requested by', {**form, 'nonce': second, 'requested_by': 'Ticket 4471'})):
            with self.subTest(name):
                self.assertBack(self.act('refund', **sent), 'error', 'refunded')
                self.assertEqual(written(), (1, 1))
        self.assertIn(billing_console.ERRORS['refunded'], self.page(self.url, error='refunded'))
        self.assertNotIn(f'<option value="{charged.pk}">', self.page())  # a page drawn now offers it no longer

    def test_amounts_are_read_as_exact_cents(self):
        for index, (typed, cents) in enumerate((('80', 8000), ('80.00', 8000), ('0.01', 1), ('1234567.89', 123456789),
                                                (' 8.50 ', 850))):
            with self.subTest(typed=typed):  # five payments, five references (one reference twice is asked: BS-r1-2-1)
                self.assertBack(self.act('payment', **payment_form(amount=typed, reference=f'WIRE {index}')),
                                'done', 'payment')
                self.assertEqual(self.writes()[-1][2], cents)
        for typed in ('0', '0.00', '-5', '8.5', '8.000', '1e3', '$8', '8,00', '', '12345678', '8.', '.50', '٨'):
            with self.subTest(typed=typed):
                self.assertBack(self.act('payment', **payment_form(amount=typed)), 'error', 'payment_amount')
        self.assertBack(self.act('credit-limit', **limit_form(limit='0')), 'done', 'credit_limit')
        self.assertEqual(self.writes()[-1][2], 0)
        self.assertBack(self.act('credit-limit', **limit_form(use='tier', limit='garbage')), 'done', 'credit_limit')
        self.assertIsNone(self.writes()[-1][2])
        for form in (limit_form(limit='40.5'), limit_form(limit='-1'), limit_form(use=''), limit_form(use='both')):
            with self.subTest(form=form):
                self.assertBack(self.act('credit-limit', **form), 'error', 'limit')

    def test_a_payments_reference_day_and_request_are_checked(self):
        account = self.account()
        mine = FakeRequest.objects.create(account=account, amount_cents=8000, requested_by_id=self.owner.pk,
                                          client_key=uuid.uuid4())
        theirs = FakeRequest.objects.create(account=self.account(self.other_ws), amount_cents=8000,
                                            requested_by_id=self.outsider.pk, client_key=uuid.uuid4())
        tomorrow = (timezone.now() + timedelta(days=1)).date().isoformat()
        for changes, code in (({'reference': 'WIRE'}, 'reference'), ({'reference': 'A' * 60 + '1'}, 'reference'),
                              ({'reference': 'Jane Doe <1>'}, 'reference'), ({'received_on': tomorrow}, 'received_on'),
                              ({'received_on': '2026-02-30'}, 'received_on'), ({'received_on': '29/11/2026'},
                                                                               'received_on'),
                              ({'funds_request': str(theirs.pk)}, 'funds_request'),
                              ({'funds_request': 'nope'}, 'funds_request')):
            with self.subTest(changes=changes):
                self.assertBack(self.act('payment', **payment_form(**changes)), 'error', code)
        self.assertEqual(self.writes(), [])
        self.assertBack(self.act('payment', **payment_form(funds_request=str(mine.pk), paid_by=billing.CHECK)),
                        'done', 'payment')
        self.assertEqual(self.writes()[-1][3], billing.CHECK)

    def test_one_payment_received_is_recorded_once_whichever_tab_sends_it(self):
        # round 1, BS-r1-2-1: two loads of the page give two nonces, and both offer the owner's request; the payment sent
        # from one answers it, and the same payment sent from the other is refused - the server holds the page's rule
        asked = self.post(self.owner_client, '/api/billing/funds-request',
                          {'amount_cents': 8000, 'client_key': str(uuid.uuid4())}).json()['funds_request']['id']
        tabs = [self.page(), self.page()]
        nonces = [re.search(rf'action="{self.url}/payment">.*?name="nonce" value="([0-9a-f-]{{36}})"', page, re.S)
                  .group(1) for page in tabs]
        self.assertNotEqual(nonces[0], nonces[1])
        for page in tabs:
            self.assertIn(f'<option value="{asked}">', page)
        form = payment_form(amount='80.00', paid_by=billing.CHECK, reference='CHK 1001', funds_request=asked)
        self.assertBack(self.act('payment', **{**form, 'nonce': nonces[0]}), 'done', 'payment')
        self.assertNotIn(f'<option value="{asked}">', self.page())  # a fresh page no longer offers it
        self.assertBack(self.act('payment', **{**form, 'nonce': nonces[1]}), 'error', 'answered')
        # a payment naming the answered request is refused whatever its reference, until it names none
        self.assertBack(self.act('payment', **{**form, 'reference': 'CHK 1002'}), 'error', 'answered')
        self.assertEqual(FakeEntry.objects.filter(kind=billing.PAYMENT).count(), 1)
        self.assertEqual(self.owner_client.get('/api/billing').json()['billing']['balance_cents'], 8000)
        self.assertIn(billing_console.ERRORS['answered'], self.page(self.url, error='answered'))

    def test_a_reference_already_recorded_is_refused_unless_another_payment_is_said(self):
        # round 1, BS-r1-2-1: the payment's reference, as received, keys it - one check recorded twice from a stale tab
        # or by two operators is refused; another payment that truly shares it is recorded when the form says so.
        # Round 2, BS-r2-1-0 and BS-r2-2-0: "case and spaces aside" is every space, not only runs of them and the ends -
        # a space typed or left out inside the reference is the same reference
        self.assertBack(self.act('payment', **payment_form(paid_by=billing.CHECK, reference='CHK 1001')),
                        'done', 'payment')
        for reference in ('CHK 1001', 'chk  1001', ' Chk 1001 ', 'CHK1001', 'chk1001', 'chk 10 01', 'C HK 10 01'):
            with self.subTest(reference=reference):
                self.assertBack(self.act('payment', **payment_form(paid_by=billing.CHECK, reference=reference)),
                                'error', 'same_reference')
        self.assertBack(self.act('payment', **payment_form(paid_by=billing.CHECK, reference='CHK 1001',
                                                           same_reference='on')), 'error', 'same_reference')
        self.assertEqual(len(self.writes()), 1)
        for form in (payment_form(paid_by=billing.CHECK, reference='CHK 1001', same_reference='yes'),
                     payment_form(paid_by=billing.CHECK, reference='CHK 1002'),
                     payment_form(paid_by=billing.BANK_TRANSFER, reference='CHK 1001')):
            with self.subTest(form=form):  # said to be another, another reference, received another way
                self.assertBack(self.act('payment', **form), 'done', 'payment')
        self.assertEqual(FakeEntry.objects.filter(kind=billing.PAYMENT).count(), 4)
        # the other way round: recorded with no space where a later send types one
        self.assertBack(self.act('payment', **payment_form(reference='WIRE 20261130')), 'done', 'payment')
        self.assertBack(self.act('payment', **payment_form(reference='WIRE 2026 1130')), 'error', 'same_reference')
        self.assertEqual(FakeEntry.objects.filter(kind=billing.PAYMENT).count(), 5)
        self.assertIn('<input type="checkbox" name="same_reference" value="yes">', self.page())
        self.assertIn(billing_console.ERRORS['same_reference'], self.page(self.url, error='same_reference'))

    def test_a_bonus_takes_only_a_listed_amount_and_a_short_visible_note(self):
        for changes, code in (({'amount': '900'}, 'amount'), ({'amount': '800.00'}, 'amount'), ({'amount': ''}, 'amount'),
                              ({'note': 'x' * 201}, 'note'), ({'note': 'Hidden​mark'}, 'note'),
                              ({'note': '...'}, 'note')):
            with self.subTest(changes=changes):
                self.assertBack(self.act('bonus', **bonus_form(**changes)), 'error', code)
        self.assertEqual(self.writes(), [])
        for amount in billing.BONUS_AMOUNTS:
            with self.subTest(amount=amount):
                self.assertBack(self.act('bonus', **bonus_form(amount=str(amount), note='')), 'done', 'bonus')

    def test_a_note_or_reference_the_practice_reads_holds_no_word_it_never_reads(self):
        # a bonus's note and a payment's reference are shown to the practice (CONTRACT J2), so neither may carry a word
        # CORE-UX-DESIGN.md section 0 rule 6 keeps from it, nor an AI vendor's or model's name (customer.shown)
        for note in ('Two credits for you', 'tokens back', 'Our cost, not yours', 'The provider was down',
                     'Claude was slow', 'GEMINI', 'Credit limit raised',
                     # the customer denylist's other hard rules (round 1, BS-r1-2-0)
                     'Sorry for the HTTP 503 errors on Monday.', 'Our vendor had an outage on 28 November.',
                     'With our apologies for the latency this week.', 'An endpoint was down for 2 hours.'):
            with self.subTest(note=note):
                self.assertBack(self.act('bonus', **bonus_form(note=note)), 'error', 'note')
        for reference in ('CREDIT 1001', 'TOKEN 7', 'Fable 5', 'COST 12', 'provider 9',
                          # the customer denylist's other hard rules (round 1, BS-r1-2-0)
                          'ACH trace 091000019', 'REQ-20261130', 'Request ID 4471', 'WIRE/OPS/2026-11',
                          'CPT.INV 1042'):
            with self.subTest(reference=reference):
                self.assertBack(self.act('payment', **payment_form(reference=reference)), 'error', 'reference')
        self.assertEqual(self.writes(), [])
        for note, reference in (('Credited in full, thank you 2', 'WIRE 2026-1130'), ('Thanks', 'CHK 1001')):
            with self.subTest(note=note):  # a longer word is not the word
                self.assertBack(self.act('bonus', **bonus_form(note=note)), 'done', 'bonus')
                self.assertBack(self.act('payment', **payment_form(reference=reference)), 'done', 'payment')

    def test_every_text_a_hard_rule_of_the_denylist_catches_is_refused_and_what_is_served_scans_clean(self):
        # round 1, BS-r1-2-0 (A18, V6 for what an operator types): every customer-denylist vector a hard rule hits, on
        # the surfaces a note or a reference reaches, is refused as a bonus's note and as a payment's reference, and
        # nothing is written; a clean note and reference are admitted, and the practice's billing page and its CSV
        # then pass the shipped scanner (S0-7's phrase allowed, until lane RL's denylist allows it)
        denylist = r.denylist()
        hard = {pattern['id'] for pattern in denylist['patterns'] if pattern['severity'] == 'hard'}
        texts = [vector['text'] for vector in denylist['vectors']
                 if vector['surface'] in ('dom', 'json', 'file') and hard & set(vector['hits'])]
        self.assertGreaterEqual(len(texts), 40)
        admitted = []
        for text in texts:
            for act, form, code in (('bonus', bonus_form(note=text), 'note'),
                                    ('payment', payment_form(reference=text), 'reference')):
                location = self.act(act, **form)['Location']
                if location != f'{self.url}?error={code}':
                    admitted.append((act, text, location))
        self.assertEqual(admitted, [])
        self.assertEqual(self.writes(), [])
        self.assertBack(self.act('bonus', **bonus_form(note='With our apologies for Monday.')), 'done', 'bonus')
        self.assertBack(self.act('payment', **payment_form(reference='CHK 1001')), 'done', 'payment')
        allowed = self.sc.scan_context(allowed=(S0_7_PHRASE,))
        page = self.owner_client.get('/api/billing').json()
        text = self.owner_client.get('/api/billing/activity.csv').content.decode('utf-8')
        self.assertEqual([row['detail'] for row in page['ledger']],  # the control: what was admitted is served
                         ['Bank transfer, CHK 1001', 'The service was down or slow. With our apologies for Monday.'])
        self.assertEqual([hit for hit in self.sc.scan_json(page, allowed) if hit['severity'] == 'hard'], [])
        self.assertEqual([hit for hit in self.sc.scan_file(text, allowed, 'billing.csv', 'csv')
                          if hit['severity'] == 'hard'], [])

    def test_a_method_change_to_the_method_in_force_or_an_unknown_one_is_refused(self):
        self.assertBack(self.act('method', **self.method_form(billing.PREPAID)), 'error', 'same_method')
        self.assertBack(self.act('method', **self.method_form('payg')), 'error', 'method')
        form = self.method_form(billing.MONTHLY)
        self.assertBack(self.act('method', **form), 'done', 'method')
        # the same form again: its own change stands, so it was already sent (round 4, BS-r4-1-0), never "out of date"
        self.assertBack(self.act('method', **form), 'error', 'reused')
        self.assertBack(self.act('method', **self.method_form(billing.MONTHLY)), 'error', 'same_method')
        self.assertEqual(FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).count(), 1)

    def test_a_method_form_sent_twice_is_answered_as_already_sent_and_its_change_stands(self):
        # round 4, BS-r4-1-0: the form sent twice - a double click, or Back then Send - once its own change was made is
        # answered as already sent ('reused': "nothing more was done"), never as out of date ('form': "Reload the page
        # and try again", which tells the operator the act did not happen), and writes nothing more. Only the form's own
        # change counts as its own: the one change since the page was drawn, by this operator, with this Requested by,
        # to the method this form asks for; any other form drawn before it stays out of date
        form = self.method_form(billing.MONTHLY)
        self.assertEqual(form['changes'], '0')
        self.assertBack(self.act('method', **form), 'done', 'method')
        self.assertBack(self.act('method', **form), 'error', 'reused')
        self.assertIn(billing_console.ERRORS['reused'], self.page(self.url, error='reused'))
        self.assertBack(self.act('method', **{**form, 'requested_by': 'Sam Ortiz, owner, by email'}), 'error', 'form')
        self.assertBack(self.act('method', **{**form, 'method': billing.PREPAID}), 'error', 'form')
        other = ops.admin_client(r.f.user('platform-operator-2'))
        self.assertBack(self.act('method', client=other, **form), 'error', 'form')  # another operator's tab
        self.assertEqual(FakeAccount.objects.get(workspace_id=self.ws.pk).method, billing.MONTHLY)
        self.assertEqual(FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).count(), 1)
        self.assertEqual(models.AuditEvent.objects.filter(event='billing.method_changed').count(), 1)
        # the owner's own switch to the same method after the page was drawn is not this form's: out of date
        switched_back = self.method_form(billing.PREPAID)
        self.assertBack(self.act('method', **switched_back), 'done', 'method')
        drawn = self.method_form(billing.MONTHLY)
        self.assertEqual(self.post(self.owner_client, '/api/billing/method', {'method': billing.MONTHLY}).status_code,
                         200)
        self.assertBack(self.act('method', **drawn), 'error', 'form')
        self.assertEqual(FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).count(), 3)
        # only the one change since the form was drawn can be its own: the first form, sent once more after this
        # operator switched back and forth again (its method in force again, by this operator, with this Requested
        # by), is out of date - five changes were made since it was drawn, its own the first
        for method in (billing.PREPAID, billing.MONTHLY):
            self.assertBack(self.act('method', **self.method_form(method)), 'done', 'method')
        self.assertBack(self.act('method', **form), 'error', 'form')
        self.assertEqual(FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).count(), 5)

    def test_a_method_form_sent_again_after_the_owner_switched_back_changes_nothing(self):
        # round 1, BS-r1-0-1 and BS-r1-1-1: the operator switches the practice to the monthly bill at an owner's
        # request, the owner switches it back, and the operator's form is sent again (Back, then Send): refused as out
        # of date, so the owner's latest choice stands
        form = self.method_form(billing.MONTHLY)
        self.assertBack(self.act('method', **form), 'done', 'method')
        switched = self.post(self.owner_client, '/api/billing/method', {'method': billing.PREPAID})
        self.assertEqual(switched.status_code, 200, switched.content)
        self.assertBack(self.act('method', **form), 'error', 'form')
        self.assertEqual(FakeAccount.objects.get(workspace_id=self.ws.pk).method, billing.PREPAID)
        self.assertEqual(list(FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).order_by('created_at', 'id')
                              .values_list('requested_by', flat=True)), ['Grace Mbeki, owner, by phone', ''])
        self.assertEqual(models.AuditEvent.objects.filter(event='billing.method_changed').count(), 2)
        self.assertEqual(form.get('changes'), '0')  # the page drew the number of changes it was drawn after

    def test_a_method_form_drawn_before_another_change_or_carrying_no_count_is_refused(self):
        # a second tab drawn before the owner's switches is as out of date as the form sent again; the count is read
        # as the page writes it, and a form without it (or with any other text) is refused, writing nothing
        stale_tab = self.method_form(billing.MONTHLY)
        for wanted in (billing.MONTHLY, billing.PREPAID):  # the owner switches, and back
            self.assertEqual(self.post(self.owner_client, '/api/billing/method', {'method': wanted}).status_code, 200)
        self.assertBack(self.act('method', **stale_tab), 'error', 'form')
        for token in ('', 'x', '-1', '1.0', '+2', '٢', '0' * 10, None):
            with self.subTest(token=token):
                form = self.method_form(billing.MONTHLY)
                form.pop('changes', None) if token is None else form.update(changes=token)
                self.assertBack(self.act('method', **form), 'error', 'form')
        self.assertEqual(FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).count(), 2)  # the owner's two
        fresh = self.method_form(billing.MONTHLY)
        self.assertEqual(fresh['changes'], '2')
        self.assertBack(self.act('method', **fresh), 'done', 'method')
        self.assertEqual(FakeAccount.objects.get(workspace_id=self.ws.pk).method, billing.MONTHLY)

    def test_cpt_studios_own_limit_holds_after_any_switch_and_a_monthly_practice_is_told_where_it_applies(self):
        # round 2, BS-r2-0-0: an operator's own limit is CPT Studio's act. The owner cannot switch to pay as you go while
        # it is set (billing_api.METHOD_HELD), the operator's switch stays the operator's decision, and the owner's
        # switch back to a prepaid balance is never held - so the limit holds after any switch. On a practice that pays
        # as it goes no credit limit applies (CONTRACT P2), and the act says so instead of claiming the limit holds there
        self.assertBack(self.act('credit-limit', **limit_form(limit='0', reason='late_payments')), 'done',
                        'credit_limit')
        held = self.post(self.owner_client, '/api/billing/method', {'method': billing.MONTHLY})
        self.assertEqual((held.status_code, held.json()['error']), (409, billing_api.METHOD_HELD))
        self.assertBack(self.act('method', **self.method_form(billing.MONTHLY)), 'done', 'method')
        # round 3, BS-r3-1-0 and BS-r3-2-1: the owner's Billing view drawn before the operator's switch still offers pay
        # as you go - its request reads the method in force, never the hold, whatever the limit
        same = self.post(self.owner_client, '/api/billing/method', {'method': billing.MONTHLY})
        self.assertEqual((same.status_code, same.json()['error']), (409, billing_api.METHOD_SAME))
        self.assertBack(self.act('credit-limit', **limit_form(limit='0', reason='late_payments')), 'done',
                        'credit_limit_monthly')
        same = self.post(self.owner_client, '/api/billing/method', {'method': billing.MONTHLY})
        self.assertEqual((same.status_code, same.json()['error']), (409, billing_api.METHOD_SAME))
        self.assertIn(billing_console.DONE['credit_limit_monthly'], self.page(self.url, done='credit_limit_monthly'))
        self.assertNotEqual(billing_console.DONE['credit_limit_monthly'], billing_console.DONE['credit_limit'])
        self.assertEqual(self.post(self.owner_client, '/api/billing/method', {'method': billing.PREPAID}).status_code,
                         200)
        again = self.post(self.owner_client, '/api/billing/method', {'method': billing.MONTHLY})
        self.assertEqual((again.status_code, again.json()['error']), (409, billing_api.METHOD_HELD))
        self.assertEqual(FakeAccount.objects.get(workspace_id=self.ws.pk).method, billing.PREPAID)
        # the method form says the practice's own switch has these limits
        self.assertIn('The practice can switch by itself in its Billing view, but not to pay as you go while its '
                      'uploads are paused or while its own credit limit is set here.', self.page())

    def test_a_closed_practices_account_is_refused_every_act_before_anything_is_read(self):
        # the lead's R4-20 (lane INT re-pinned this test, which held all five refused here): a bonus, a credit limit
        # and a change of method are still refused before anything is read; a payment and a refund reach lane BC, whose
        # rule judges them under the account's lock (its own tests: tests.test_billing_reversal) - here the fake's,
        # which refuses a closed practice's every act 'closed'
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        self.fake.calls.clear()
        for act, form in (('bonus', bonus_form()), ('credit-limit', limit_form()),
                          ('method', {'method': billing.MONTHLY, 'requested_by': 'Grace'})):
            with self.subTest(act=act):
                self.assertBack(self.act(act, **form), 'error', 'closed')
        self.assertEqual(self.fake.calls, [])
        charged = self.document()
        self.fake.charge(self.account(), charged)
        self.fake.calls.clear()
        self.assertBack(self.act('payment', **payment_form()), 'error', 'closed')
        self.assertBack(self.act('refund', document=str(charged.pk), reason='review_failed', requested_by='G',
                                 nonce=str(uuid.uuid4())), 'error', 'closed')
        self.assertEqual([call[0] for call in self.writes()], ['record_payment', 'refund_document'])

    def test_a_refusal_lane_bc_gives_is_answered_by_its_code(self):
        # each writer's refusal by its own code - and lane BC's 'amount' by the amount sentence of the act it refused
        # (round 2, BS-r2-2-1): a payment's or a credit limit's free-text dollars are never answered with the bonus
        # form's "Choose one of the amounts offered."
        acts = {'record_payment': ('payment', payment_form, 'payment_amount'), 'give_bonus': ('bonus', bonus_form, 'amount'),
                'set_credit_limit': ('credit-limit', limit_form, 'limit')}
        for writer, (act, form, amount_code) in acts.items():
            for code in billing.ACT_REFUSALS:
                with self.subTest(writer=writer, code=code), mock.patch.object(billing, writer,
                                                                               side_effect=billing.ActRefused(code)):
                    self.assertBack(self.act(act, **form()), 'error', amount_code if code == 'amount' else code)
                    self.assertIn(code, billing_console.ERRORS)
        self.assertIn(billing_console.ERRORS['reused'], self.page(self.url, error='reused'))
        self.assertNotIn('alert(1)', self.page(self.url, error='<script>alert(1)</script>'))  # never reflected

    def test_an_amount_lane_bc_refuses_as_too_large_is_answered_with_the_figure_it_may_not_pass(self):
        # round 2, BS-r2-2-1: lane BC refuses a payment and an own credit limit above its backstop ($100,000.00,
        # billing_console.BACKSTOP_CENTS); the console's form takes up to $9,999,999.99, so the sentence the operator
        # reads names the figure. S0's stub has no such constant: at the join, lane BC's own figure is the one named
        cap = billing_console.money(billing_console.BACKSTOP_CENTS)
        self.assertEqual(cap, '$100,000.00')
        for code in ('payment_amount', 'limit'):
            with self.subTest(code=code):
                self.assertIn(cap, billing_console.ERRORS[code])
                self.assertIn(billing_console.ERRORS[code], self.page(self.url, error=code))
        for name in ('PAYMENT_MAX_CENTS', 'CREDIT_LIMIT_MAX_CENTS'):
            with self.subTest(name=name):  # lane BC's backstops, once its module is joined: the same figure
                self.assertEqual(getattr(billing, name, billing_console.BACKSTOP_CENTS), billing_console.BACKSTOP_CENTS)
        self.assertNotIn(cap, billing_console.ERRORS['amount'])  # the bonus form's own sentence offers its amounts

    def test_an_amount_refused_for_its_decimals_is_answered_with_the_rule_it_broke(self):
        # round 4, BS-r4-2-4: cents_of reads whole dollars or exactly two decimals (K9), so '80.5' is refused; the
        # sentence the operator then reads states that rule - never "at most two decimals", which '80.5' keeps - and the
        # credit limit's states one at all. The examples each sentence gives are accepted
        for act, form, code, field, refused in (('payment', payment_form, 'payment_amount', 'amount', ('80.5', '8.5')),
                                                ('credit-limit', limit_form, 'limit', 'limit', ('40.5', '0.5'))):
            sentence = billing_console.ERRORS[code]
            self.assertIn('whole dollars or with exactly two decimals', sentence)
            self.assertNotIn('at most two decimals', sentence)
            for typed in refused:
                with self.subTest(act=act, typed=typed):
                    response = self.act(act, **form(**{field: typed}))
                    self.assertBack(response, 'error', code)
                    self.assertIn(sentence, self.page(response['Location']))
        self.assertEqual(self.writes(), [])
        for index, typed in enumerate(('80', '80.50')):
            self.assertBack(self.act('payment', **payment_form(amount=typed, reference=f'WIRE 7{index}')), 'done',
                            'payment')
        for typed in ('40', '40.50'):
            self.assertBack(self.act('credit-limit', **limit_form(limit=typed)), 'done', 'credit_limit')
        self.assertEqual([call[2] for call in self.writes()], [8000, 8050, 4000, 4050])
        self.assertIn('such as 80 or 80.50', billing_console.ERRORS['payment_amount'])
        self.assertIn('such as 40 or 40.50', billing_console.ERRORS['limit'])


class FragmentTests(ConsoleCase):
    def test_the_workspace_card_in_each_of_its_forms(self):
        account = self.account()
        self.fake.entry(account, billing.PAYMENT, amount=8000, paid_by=billing.CHECK, reference='CHK 1',
                        received_on=date(2026, 11, 1))
        card = billing_console.workspace_card(self.ws)
        self.assertEqual(card, {'url': self.url, 'chip': 'Can upload', 'tone': 'ok',
                                'line': 'Prepaid balance, $8.00 a document. $120.00 available.'})
        enc = self.started()
        self.fake.billable(account, enc)
        FakeEntry.objects.filter(kind=billing.PAYMENT).delete()
        card = billing_console.workspace_card(self.ws)  # $8.00 held, nothing paid: credit in use
        self.assertEqual((card['chip'], card['line']), ('Low balance', 'Prepaid balance, $8.00 a document. $8.00 '
                                                        'available. Using credit: $8.00 of $16.00.'))
        FakeAccount.objects.filter(pk=account.pk).update(method=billing.MONTHLY)
        self.assertEqual(billing_console.workspace_card(self.ws)['line'],
                         "Pay as you go, $8.00 a document. $0.00 on this month's bill.")
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        self.ws.refresh_from_db()
        self.assertEqual(billing_console.workspace_card(self.ws)['chip'], 'Closed')
        text = self.page(f'/ops/workspaces/{self.ws.pk}')
        self.assertIn(f'<a href="{self.url}">Billing account</a>', text)
        self.assertIn('<span class="chip ">Closed</span>', text)

    def test_the_document_line_in_each_of_its_forms(self):
        account = self.account()
        before = self.done()
        self.assertEqual(billing_console.encounter_line(before)['text'], 'Not charged: uploaded while billing was off')
        running = self.started()
        self.fake.billable(account, running)
        self.assertEqual(billing_console.encounter_line(running)['text'], '$8.00 held until the coding review finishes')
        monthly = self.started()
        self.fake.billable(account, monthly, method=billing.MONTHLY)
        # round 2, BS-r2-2-2: a monthly document's first finished review charges it from the balance when that covers
        # the price, else onto the bill (CONTRACT P2), so the line names no destination before the charge
        self.assertEqual(billing_console.encounter_line(monthly)['text'], '$8.00, charged when the coding review finishes')
        charged = self.done()
        entry = self.fake.charge(account, charged)
        self.assertEqual(billing_console.encounter_line(charged)['text'], '$8.00, from the balance')
        self.fake.entry(account, billing.REFUND, amount=800, encounter_id=charged.pk, refund_of=entry,
                        reason='review_failed')
        self.assertEqual(billing_console.encounter_line(charged)['text'], '$8.00, from the balance, then refunded')
        on_bill = self.done()
        self.fake.charge(account, on_bill, on_bill=True, period=date(2026, 11, 1))
        self.assertEqual(billing_console.encounter_line(on_bill)['text'], '$8.00, on the monthly bill')
        for ended, words in (('failed', 'could not finish'), ('stopped', 'was stopped'),
                             ('interrupted', 'was interrupted')):
            with self.subTest(ended=ended):
                failed = self.done()
                Round.objects.filter(encounter=failed).update(state=Round.FAILED)
                self.fake.not_charged(account, failed, 1, ended)
                self.assertEqual(billing_console.encounter_line(failed)['text'],
                                 f'Not charged: the coding review {words}')
        pending = self.done()
        Round.objects.filter(encounter=pending).update(state=Round.CANCELLED)
        self.fake.billable(account, pending)
        self.assertEqual(billing_console.encounter_line(pending)['text'], 'Not charged: the coding review did not finish')
        text = self.page(f'/ops/encounters/{charged.pk}')
        self.assertIn(f'<tr><th>Charged to the practice</th><td>$8.00, from the balance, then refunded · '
                      f'<a href="{self.url}">Billing account</a></td></tr>', text)
        # a monthly practice whose balance covers the price: its charge will come from the balance, and the line still
        # names no destination before its charge row (round 2, BS-r2-2-2). By now the monthly document's round 1 was
        # coded - each done() above ran the oldest round queued, its own document's coming later - and its charge row is
        # not written, so the line says a review finished (round 5, BS-r5-0-0), never that the review is yet to finish
        FakeAccount.objects.filter(pk=account.pk).update(method=billing.MONTHLY)
        self.fake.entry(account, billing.BONUS, amount=1600, reason='goodwill')
        figures = billing.figures(account)
        self.assertGreaterEqual(figures.balance_cents - figures.held_cents, figures.price_cents)
        self.assertEqual(list(Round.objects.filter(encounter=monthly).values_list('number', 'state')),
                         [(1, Round.DONE)])
        line = billing_console.encounter_line(monthly)['text']
        self.assertEqual(line, '$8.00: a coding review finished, and its charge is not recorded yet')
        self.assertNotIn('bill', line)
        self.assertNotIn('balance', line)

    def test_a_not_charged_row_reads_its_own_ending_first_on_the_document_line_and_the_account_page(self):
        # round 2 (BS-r2-1-3, BS-r2-2-4; NEEDS 3): lane BC writes a not-charged row's ending into its reason, so the
        # row's own ending is read first - on the document line and in the account's ledger alike - and its round's
        # billing.not_charged event only for a row that carries none
        account = self.account()
        stopped = self.done()
        Round.objects.filter(encounter=stopped).update(state=Round.CANCELLED)
        self.fake.billable(account, stopped)
        self.fake.entry(account, billing.NOT_CHARGED, encounter_id=stopped.pk, round_number=1, reason='stopped',
                        idem_key=f'nocharge:{stopped.pk}:1')
        self.assertEqual(billing_console.encounter_line(stopped)['text'], 'Not charged: the coding review was stopped')
        self.assertIn('The coding review was stopped.', self.page())

    def test_a_document_whose_review_finished_reads_held_whatever_a_later_round_did(self):
        # round 4, BS-r4-2-2: a document's charge is owed from the first of its rounds written done, whatever a later
        # round did (R4-2; CONTRACT P2's charge), and lane BC holds a prepaid one's price until the settle or the sweep
        # writes the charge row (its _held_documents: any round written done, no charge row yet) - so meanwhile the line
        # reads held (or, paid as it goes, its price with no destination), never "Not charged", as the account's
        # figures hold it; the fake holds as lane BC does. Round 5, BS-r5-0-0: and it says that a review finished, never
        # "until the coding review finishes" - no review is running, and the hold becomes the charge, never released
        account = self.account()
        finished = 'a coding review finished, and its charge is not recorded yet'
        for method, words in ((billing.PREPAID, f'$8.00 held: {finished}'), (billing.MONTHLY, f'$8.00: {finished}')):
            for later in (Round.FAILED, Round.CANCELLED):
                with self.subTest(method=method, later=later):
                    enc = self.done()
                    self.fake.billable(account, enc, method=method)
                    r.write_round(enc, state_=later)  # a later round (after answers) ended before the charge row
                    self.assertEqual(billing_console.encounter_line(enc)['text'], words)
        self.assertEqual(billing.figures(account).held_cents, 2 * 800)  # the two prepaid ones, held as lane BC holds
        self.assertIn('<tr><th>Held for running reviews</th><td>$16.00</td></tr>', self.page())
        # rounds failed, done, failed, round 1's not-charged row written: held, never round 1's ending; once the charge
        # row is written, the charge
        enc = self.started()
        Round.objects.filter(encounter=enc).update(state=Round.FAILED)
        self.fake.not_charged(account, enc, 1, 'failed')
        r.write_round(enc, state_=Round.DONE)
        r.write_round(enc, state_=Round.FAILED)
        self.assertEqual(billing_console.encounter_line(enc)['text'], f'$8.00 held: {finished}')
        self.fake.charge(account, enc, round_number=2)
        self.assertEqual(billing_console.encounter_line(enc)['text'], '$8.00, from the balance')
        # the controls: a document whose only round failed is not charged, and holds nothing
        failed = self.started()
        self.fake.billable(account, failed)
        Round.objects.filter(encounter=failed).update(state=Round.FAILED)
        self.fake.not_charged(account, failed, 1, 'failed')
        self.assertEqual(billing_console.encounter_line(failed)['text'], 'Not charged: the coding review could not finish')
        self.assertEqual(billing.figures(account).held_cents, 2 * 800)

    def test_a_finished_review_waiting_for_its_charge_row_is_never_said_to_be_still_running(self):
        # round 5, BS-r5-0-0: once one of a document's rounds was written done its charge is owed (R4-2) and only the
        # row is still to come - from the settle at that round's commit or, when the settle did not run (billing off, a
        # switch-back, a settle that failed), the next sweep or the worker's start. Meanwhile the line says that a
        # review finished - prepaid with its price held, paid as it goes naming no destination (BS-r2-2-2) - whatever
        # came after it: nothing ("No codes found" included), or a later round queued, running, done, failed or stopped.
        # The design's "until the coding review finishes" (A:264) stays for a round queued or running while none was
        # written done: round 1, or a retry or a resume after a round that did not finish
        account = self.account()
        finished = 'a coding review finished, and its charge is not recorded yet'
        for method, words in ((billing.PREPAID, f'$8.00 held: {finished}'), (billing.MONTHLY, f'$8.00: {finished}')):
            for later in (None, Round.QUEUED, Round.RUNNING, Round.DONE, Round.FAILED, Round.CANCELLED):
                with self.subTest(method=method, later=later):
                    enc = self.encounter()
                    self.fake.billable(account, enc, method=method)
                    r.write_round(enc, state_=Round.DONE)  # no codes: the page's State reads "No codes found"
                    if later is not None:
                        r.write_round(enc, state_=later)
                    line = billing_console.encounter_line(enc)['text']
                    self.assertEqual(line, words)
                    self.assertNotIn('bill', line)  # no destination before the charge row
                    self.assertNotIn('balance', line)
        page = self.encounter()
        self.fake.billable(account, page)
        r.write_round(page, state_=Round.DONE)
        r.write_round(page, state_=Round.FAILED)
        self.assertIn(f'<tr><th>Charged to the practice</th><td>$8.00 held: {finished} · '
                      f'<a href="{self.url}">Billing account</a></td></tr>', self.page(f'/ops/encounters/{page.pk}'))
        for method, words in ((billing.PREPAID, '$8.00 held until the coding review finishes'),
                              (billing.MONTHLY, '$8.00, charged when the coding review finishes')):
            for states in ((Round.QUEUED,), (Round.RUNNING,), (Round.FAILED, Round.QUEUED),
                           (Round.CANCELLED, Round.RUNNING)):
                with self.subTest(method=method, states=states):
                    enc = self.encounter()
                    self.fake.billable(account, enc, method=method)
                    for state_ in states:
                        r.write_round(enc, state_=state_)
                    self.assertEqual(billing_console.encounter_line(enc)['text'], words)
        self.fake.charge(account, page, round_number=1)  # the row at last: the charge
        self.assertEqual(billing_console.encounter_line(page)['text'], '$8.00, from the balance')

    def test_the_document_line_reads_of_a_round_its_state_alone(self):
        account = self.account()
        enc = self.started()
        self.fake.billable(account, enc)
        with CaptureQueriesContext(connection) as queries:
            billing_console.encounter_line(enc)
        rounds = [query['sql'] for query in queries.captured_queries if '"studio_codinground"' in query['sql']]
        self.assertEqual(len(rounds), 1)
        self.assertRegex(rounds[0], r'^SELECT "studio_codinground"\."state"(?: AS "state")? FROM ')  # one column

    def test_the_fragments_render_their_context_and_nothing_for_none(self):
        card = render_to_string('studio/ops_billing_card.html', {'billing_card': {
            'url': self.url, 'chip': 'Can upload', 'tone': 'ok', 'line': 'Prepaid balance <b>x</b>'}})
        self.assertIn('Prepaid balance &lt;b&gt;x&lt;/b&gt;', card)  # escaped
        self.assertEqual(render_to_string('studio/ops_billing_card.html', {'billing_card': None}), '')
        line = render_to_string('studio/ops_billing_line.html', {'billing_line': {'text': 'Not charged yet',
                                                                                  'url': self.url}})
        self.assertTrue(line.startswith('<tr><th>Charged to the practice</th>'), line)
        self.assertEqual(render_to_string('studio/ops_billing_line.html', {}), '')


STUCK_TILE = '<span class="value">{}</span><span class="label">Practices that cannot upload, of 2 open</span>'


class RecordModeTests(ConsoleCase):
    """Round 3, BS-r3-2-3 (CONTRACT section 9: under record every row is written and nothing is refused): lane BC's
    figures still read a practice paused, but its uploads are admitted - its own block reads can_upload true - so the
    console says of no practice that it cannot upload: not its chip on the index, the account page or the workspace
    card, not the index's notice or its tile, not the account page's notice. Under enforce the same practice reads
    exactly as before."""

    @override_settings(BILLING=billing.RECORD)
    def test_under_record_no_practice_is_said_to_be_unable_to_upload(self):
        account = self.account()
        for number in range(2):  # two documents charged, nothing paid: the tier's $16.00 used, $0.00 available
            self.fake.charge(account, self.document(f'Synthetic note {number}'))
        state = billing.figures(account)
        self.assertEqual((state.state, state.paused, state.available_cents), (billing.PAUSED, billing.NO_FUNDS, 0))
        self.assertTrue(self.client_for(self.reviewer).get('/api/session').json()['billing']['can_upload'])
        pages = ('/ops/billing', self.url, f'/ops/workspaces/{self.ws.pk}')
        index, page, card = (self.page(url) for url in pages)
        for text in (index, page, card):
            self.assertNotIn('Cannot upload', text)
            self.assertIn('<span class="chip warn">Would be paused</span>', text)
        self.assertNotIn('open practice cannot upload', index)
        self.assertIn(STUCK_TILE.format(0), index)
        self.assertNotIn('This practice cannot upload', page)
        with override_settings(BILLING=billing.ENFORCE):  # the same practice while billing refuses: as before
            index, page, card = (self.page(url) for url in pages)
            for text in (index, page, card):
                self.assertIn('<span class="chip bad">Cannot upload</span>', text)
                self.assertNotIn('Would be paused', text)
            self.assertIn(f'1 open practice cannot upload: <a href="{self.url}">{self.ws.name}</a>.', index)
            self.assertIn(STUCK_TILE.format(1), index)
            self.assertIn('This practice cannot upload. What it has available, credit included, is below the price '
                          'of one document.', page)

    def test_under_record_a_bill_overdue_holds_no_practice_either(self):
        # a monthly practice whose bill is unpaid past its pause day: the same under record, and as before under enforce
        overdue = billing.Figures(method=billing.MONTHLY, price_cents=800, balance_cents=0, held_cents=0,
                                  credit_limit_cents=1600, credit_used_cents=0, available_cents=None,
                                  documents_left=None, state=billing.PAUSED, paused=billing.BILL_OVERDUE,
                                  open_bill=None, unpaid_bill=None, paid_total_cents=0)
        unpaid = f'A monthly bill is unpaid {billing.bill_pause_days()} days past its due date.'
        with mock.patch.object(billing, 'figures', return_value=overdue):
            with override_settings(BILLING=billing.RECORD):
                index, page = self.page('/ops/billing'), self.page()
                for text in (index, page):
                    self.assertNotIn('Cannot upload', text)
                self.assertNotIn(unpaid, page)
                self.assertNotIn('open practices cannot upload', index)
            index, page = self.page('/ops/billing'), self.page()  # enforce, the case's own setting
            self.assertIn('<span class="chip bad">Cannot upload</span>', page)
            self.assertIn(f'This practice cannot upload. {unpaid}', page)
            self.assertIn('2 open practices cannot upload', index)


class ExportTests(ConsoleCase):
    def test_the_export_lists_every_practices_ledger_by_reference_and_is_recorded(self):
        models.Workspace.objects.filter(pk=self.other_ws.pk).update(name='=HYPERLINK("x")')
        mine, theirs = self.account(), self.account(self.other_ws)
        first = self.document('Synthetic Quokka title')
        self.fake.charge(mine, first, at=utc(2026, 11, 1, 2))
        self.fake.entry(mine, billing.PAYMENT, amount=8000, paid_by=billing.CHECK, reference='CHK 1',
                        received_on=date(2026, 11, 1), at=utc(2026, 11, 1, 1), requested_by='Grace',
                        actor_id=self.operator.pk, actor_kind='human')
        foreign = self.document('Synthetic other title', workspace=self.other_ws)
        self.fake.charge(theirs, foreign, at=utc(2026, 11, 1, 3))
        response = self.console.get('/ops/billing/export.csv')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertIn('attachment; filename="cpt-studio-billing-all-', response['Content-Disposition'])
        text = response.content.decode('utf-8')
        self.assertNotIn('Quokka', text)
        self.assertNotIn('other title', text)
        rows = list(csv.reader(io.StringIO(text, newline='')))
        self.assertEqual(rows[0], list(billing_console.EXPORT_HEADER))
        by_practice = {row[0]: row for row in rows[1:]}
        self.assertEqual(by_practice["'=HYPERLINK(\"x\")"][4], str(foreign.pk)[:8])
        self.assertIn([self.ws.name, str(self.ws.pk), '2026-11-01T01:00:00Z', 'Payment received: Check, CHK 1', '',
                       f'{self.operator.label()} ({self.operator.username})', '80.00', '', '80.00', 'Grace'], rows)
        record, = self.console_reads(read_audit.OPS_BILLING_EXPORT)
        self.assertEqual((record.count, set(record.encounter_ids)), (3, {str(first.pk), str(foreign.pk)}))

    def test_no_cell_of_the_export_is_live_when_a_spreadsheet_reads_it_with_semicolons(self):
        # round 2, BS-r2-2-5: the export's text cells - a practice's name, Who, Requested by - pass the same neutral()
        # as the practice's own file, so read with ';' as the list separator none of them is live
        models.Workspace.objects.filter(pk=self.other_ws.pk).update(name='Synthetic practice;=1+1;x')
        theirs = self.account(self.other_ws)
        self.fake.entry(theirs, billing.PAYMENT, amount=8000, paid_by=billing.CHECK, reference='CHK 1',
                        received_on=date(2026, 11, 1), requested_by='Grace; @SUM(1)', actor_id=self.operator.pk,
                        actor_kind='human')
        # round 3, BS-r3-2-0: askers whose display name (as manage.py provision stores it) holds a line break or a tab,
        # in the export's What ("asked by" its label) and its Who ("<label> (<username>)")
        for name in LINE_BREAK_NAMES:
            asker = r.f.member(self.other_ws, role=models.Membership.OWNER)
            models.User.objects.filter(pk=asker.pk).update(display_name=name)
            asker.refresh_from_db()
            self.fake.request_funds(theirs, amount_cents=4000, by=asker, client_key=uuid.uuid4())
        # round 4, BS-r4-2-1: two bonuses through the console's own act, the newer one's Requested by - the record's last
        # cell - quoted and ending with ';': written as it was, a ';' reader opened a cell at its closing quote that ran
        # through the line break into the older bonus's record ('\r\n...': live, and two records read as one)
        for requested_by in ('Ben Ortiz', 'Ann Lee, front desk;'):
            self.assertBack(self.act('bonus', **bonus_form(requested_by=requested_by)), 'done', 'bonus')
        text = self.console.get('/ops/billing/export.csv').content.decode('utf-8')
        self.assertEqual(live_when_read_with_semicolons(text), [])
        self.assertEqual(records_read(text, ';'), records_read(text, ','))
        self.assertEqual(records_read(text, ','), 1 + 1 + len(LINE_BREAK_NAMES) + 2)
        self.assertIn("Synthetic practice;'=1+1;x", text)  # the control: the name is in the file, inert
        self.assertIn("Funds requested: $40.00, asked by Dr. Ann =1+1;'", text)  # and each asker, on one line
        self.assertIn(""",16.00,,32.00,"Ann Lee, front desk;'"\r\n""", text)  # and the record's last cell, inert


HOLD = 1.5  # seconds a first send is held inside lane BC's writer, its row written and not yet committed


@override_settings(STORAGES=PLAIN_STATIC)
class PaymentRaceTests(ConcurrentCase):
    """Round 1, BS-r1-2-1: one payment received, sent from two tabs at the same moment - each send from its own
    connection, the first held inside lane BC's writer (its row written under the account's lock, not yet committed)
    while the second runs."""

    def setUp(self):
        super().setUp()
        self.operator = r.f.user('platform-operator')
        self.url = f'/ops/billing/{self.ws.pk}'
        self.account = self.fake.account_for(self.ws, create=True)
        self.asked = FakeRequest.objects.create(account=self.account, amount_cents=8000,
                                                requested_by_id=self.owner.pk, client_key=uuid.uuid4())

    def test_two_tabs_sending_one_payment_at_once_record_it_once(self):
        tabs = {name: ops.admin_client(self.operator) for name in ('first', 'second')}
        inside, record = threading.Event(), audit.record

        def held(workspace, event, *args, **kwargs):
            if event == 'billing.payment_recorded' and threading.current_thread().name == 'first':
                inside.set()
                time.sleep(HOLD)
            return record(workspace, event, *args, **kwargs)

        def send(name):
            def post():
                if name == 'second' and not inside.wait(30):
                    raise AssertionError('the first send never reached the writer')
                form = payment_form(paid_by=billing.CHECK, reference='CHK 1001', funds_request=str(self.asked.pk))
                return tabs[name].post(f'{self.url}/payment', form, secure=True,
                                       HTTP_REFERER=f'https://{settings.ADMIN_HOST}{self.url}')['Location']
            return name, post
        with mock.patch.object(audit, 'record', side_effect=held):
            answers = self.in_threads(send('first'), send('second'))
        self.assertEqual(answers, {'first': f'{self.url}?done=payment', 'second': f'{self.url}?error=answered'})
        self.assertEqual(FakeEntry.objects.filter(kind=billing.PAYMENT).count(), 1)
        self.assertEqual(models.AuditEvent.objects.filter(event='billing.payment_recorded').count(), 1)


@override_settings(STORAGES=PLAIN_STATIC)
class InFlightNonceTests(ConcurrentCase):
    """Round 2, BS-r2-1-1 (K7; PLAN 5.5 G8): a bonus or credit-limit form sent again with its nonce while the first send
    is still in flight - its row written under the account's lock, not yet committed - is refused as already sent,
    with other figures or the same, as a payment's is: each act judges its nonce under the account's lock, the lock
    lane BC's writer takes first, so the second send waits for the first's commit and then sees its row. The method
    form, which carries no nonce, is judged by its count of changes under the same lock: its own second send is
    answered as already sent too (round 4, BS-r4-1-0)."""

    def setUp(self):
        super().setUp()
        self.operator = r.f.user('platform-operator')
        self.url = f'/ops/billing/{self.ws.pk}'
        self.account = self.fake.account_for(self.ws, create=True)

    def race(self, act, event, first, second):
        """POST ``first`` from one tab, held inside lane BC's writer at its audit ``event``, and ``second`` from
        another while it is held: each one's Location."""
        tabs = {name: ops.admin_client(self.operator) for name in ('first', 'second')}
        inside, record = threading.Event(), audit.record

        def held(workspace, name, *args, **kwargs):
            if name == event and threading.current_thread().name == 'first':
                inside.set()
                time.sleep(HOLD)
            return record(workspace, name, *args, **kwargs)

        def send(name, form):
            def post():
                if name == 'second' and not inside.wait(30):
                    raise AssertionError('the first send never reached the writer')
                return tabs[name].post(f'{self.url}/{act}', form, secure=True,
                                       HTTP_REFERER=f'https://{settings.ADMIN_HOST}{self.url}')['Location']
            return name, post
        with mock.patch.object(audit, 'record', side_effect=held):
            return self.in_threads(send('first', first), send('second', second))

    def test_a_bonus_form_sent_again_while_the_first_is_in_flight_is_refused_as_already_sent(self):
        for changes in ({'amount': '8000'}, {}):  # the form corrected and sent again; the same form twice
            with self.subTest(changes=changes):
                FakeEntry.objects.all().delete()
                form = bonus_form()
                answers = self.race('bonus', 'billing.bonus_given', form, {**form, **changes})
                self.assertEqual(answers, {'first': f'{self.url}?done=bonus', 'second': f'{self.url}?error=reused'})
                self.assertEqual(list(FakeEntry.objects.values_list('kind', 'amount_cents', 'idem_key')),
                                 [(billing.BONUS, 1600, f'nonce:{form["nonce"]}')])

    def test_a_credit_limit_form_sent_again_while_the_first_is_in_flight_is_refused_as_already_sent(self):
        for changes in ({'limit': '400.00'}, {}):
            with self.subTest(changes=changes):
                FakeEntry.objects.all().delete()
                form = limit_form()
                answers = self.race('credit-limit', 'billing.credit_limit_changed', form, {**form, **changes})
                self.assertEqual(answers, {'first': f'{self.url}?done=credit_limit',
                                           'second': f'{self.url}?error=reused'})
                self.assertEqual(list(FakeEntry.objects.values_list('kind', 'idem_key')),
                                 [(billing.CREDIT_LIMIT_CHANGED, f'nonce:{form["nonce"]}')])
                self.assertEqual(FakeAccount.objects.get(pk=self.account.pk).credit_limit_cents, 4000)

    def test_a_payment_form_sent_again_while_the_first_is_in_flight_is_refused_as_already_sent(self):
        form = payment_form()  # the shape the two acts above now share (the control)
        answers = self.race('payment', 'billing.payment_recorded', form, {**form, 'amount': '800.00'})
        self.assertEqual(answers, {'first': f'{self.url}?done=payment', 'second': f'{self.url}?error=reused'})
        self.assertEqual(list(FakeEntry.objects.values_list('kind', 'amount_cents')), [(billing.PAYMENT, 8000)])

    def test_a_method_form_sent_twice_while_the_first_is_in_flight_is_answered_as_already_sent(self):
        # round 4, BS-r4-1-0: a double click on the method form - the second send waits for the account's lock while the
        # first, inside lane BC's writer, has written its row - is answered as already sent once the first commits
        # ('reused', its change standing), never as out of date; a second tab's other Requested by stays out of date
        for changes, second in (({}, 'reused'), ({'requested_by': 'Sam Ortiz, owner, by email'}, 'form')):
            with self.subTest(changes=changes):
                FakeEntry.objects.all().delete()
                FakeAccount.objects.filter(pk=self.account.pk).update(method=billing.PREPAID)
                form = {'method': billing.MONTHLY, 'requested_by': 'Grace Mbeki, owner, by phone', 'changes': '0'}
                answers = self.race('method', 'billing.method_changed', form, {**form, **changes})
                self.assertEqual(answers, {'first': f'{self.url}?done=method', 'second': f'{self.url}?error={second}'})
                self.assertEqual(list(FakeEntry.objects.values_list('kind', 'requested_by')),
                                 [(billing.METHOD_CHANGED, 'Grace Mbeki, owner, by phone')])
                self.assertEqual(FakeAccount.objects.get(pk=self.account.pk).method, billing.MONTHLY)
