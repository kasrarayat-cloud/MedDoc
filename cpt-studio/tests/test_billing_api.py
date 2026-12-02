"""Release 4, lane BS (PLAN 3.5; CONTRACT J1-J5): the customer's billing API, studio.billing_api - the session's block,
the billing page and its ledger, and an owner's two acts - held to the frozen contract
(/home/claude/cpt-r4-20261130/s0/CONTRACT.md and ops/verification/customer-contract.json).

Lane BC's part (studio.billing's figures and writers, CONTRACT section P2, over the tables of section M) is played here
by FakeBilling: the same names and signatures (a test holds them to S0's stubs), the same rules for what lane BS reads -
the account's row lock first, idempotency by a nonce or a client key, one audit event per new row (section A), the act
refusals of ACT_REFUSALS - over tables of its own, made in the test database by schema_editor for each test class and
rolled back with it (lane BC's migration is not in this lane's tree, and a test never edits lane BC's files). The fake's
models live in a registry of their own (FAKE_APPS), so no other test sees them: studio's model graph, its migrations and
the disposal graph are untouched. Their fields are section M's, by name; a field naming one of studio's models (the
workspace, a document, an account) is that model's id column, which is all lane BS's code reads of it (it filters by
<name>_id and loads what it shows in bulk), so the fake needs no foreign key into studio's tables.

Synthetic data only; nothing is sent.
"""
from __future__ import annotations

import inspect
import json
import threading
import time
import uuid
from datetime import date, datetime, timedelta, timezone as dt_timezone
from unittest import mock

from django.apps.registry import Apps
from django.db import DatabaseError, connection, models as dj, transaction
from django.db.models import Sum
from django.test import Client, SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import audit, billing, billing_api, customer, models, paging, read_audit
from tests.support import rounds as r

Round = models.CodingRound
ORIGINAL = {name: getattr(billing, name) for name in (
    'account_for', 'figures', 'ledger_page', 'bills', 'funds_requests', 'request_funds', 'change_method',
    'record_payment', 'give_bonus', 'refund_document', 'set_credit_limit')}
FAKE_APPS = Apps()
OWNER = models.Membership.OWNER
# CONTRACT S0-7: until lane RL's denylist allows R4-3's phrases, its 'credit' pattern hits this row's text - the one
# hit a billing answer may carry, and only at a credit_limit_changed row's text
S0_7_PHRASE = 'Credit limit changed by CPT Studio'
# ... and once it does - its allowed_phrases (lane RL's, PLAN 3.8; CONTRACT S0-7's "allowed" list), "credit limit" on
# dom, json and file - no hit at all. Each pin expects exactly the state the denylist of this tree is in, so lane BS's
# suite is green on both sides of lane RL's join and stays exact on each (round 4, BS-r4-2-3)
S0_7_ALLOWED = 'allowed_phrases' in r.denylist()


def utc(*parts):
    return datetime(*parts, tzinfo=dt_timezone.utc)


def _now():
    """The fake's created_at default: the clock read when the row is made (a test that patches timezone.now orders
    rows by it, as auto_now_add orders lane BC's)."""
    return timezone.now()


# --- lane BC's tables, as CONTRACT section M names their fields ------------------------------------------------------

class FakeAccount(dj.Model):
    id = dj.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace_id = dj.UUIDField(unique=True)
    method = dj.CharField(max_length=10, default=billing.PREPAID)
    method_changed_at = dj.DateTimeField(null=True)
    credit_limit_cents = dj.BigIntegerField(null=True)
    credit_limit_set_at = dj.DateTimeField(null=True)
    credit_limit_set_by_id = dj.UUIDField(null=True)
    created_at = dj.DateTimeField(default=_now)

    class Meta:
        apps, app_label, db_table = FAKE_APPS, 'r4bs_fake', 'r4bs_fake_account'

    @property
    def workspace(self):
        return models.Workspace.objects.get(pk=self.workspace_id)


class FakeBillable(dj.Model):
    id = dj.BigAutoField(primary_key=True)
    encounter_id = dj.UUIDField(unique=True)
    account = dj.ForeignKey(FakeAccount, on_delete=dj.PROTECT, related_name='+')
    price_cents = dj.IntegerField()
    method_at_upload = dj.CharField(max_length=10)
    mode = dj.CharField(max_length=10, default=billing.ENFORCE)
    created_at = dj.DateTimeField(default=_now)

    class Meta:
        apps, app_label, db_table = FAKE_APPS, 'r4bs_fake', 'r4bs_fake_billable'


class FakeRequest(dj.Model):
    id = dj.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = dj.ForeignKey(FakeAccount, on_delete=dj.PROTECT, related_name='+')
    amount_cents = dj.BigIntegerField()
    requested_by_id = dj.UUIDField()
    client_key = dj.UUIDField()
    created_at = dj.DateTimeField(default=_now)

    class Meta:
        apps, app_label, db_table = FAKE_APPS, 'r4bs_fake', 'r4bs_fake_request'
        constraints = [dj.UniqueConstraint(fields=['requested_by_id', 'client_key'], name='r4bs_fake_request_key')]


class FakeEntry(dj.Model):
    id = dj.BigAutoField(primary_key=True)
    account = dj.ForeignKey(FakeAccount, on_delete=dj.PROTECT, related_name='+')
    kind = dj.CharField(max_length=24)
    amount_cents = dj.BigIntegerField(default=0)
    on_bill = dj.BooleanField(default=False)
    bill_period = dj.DateField(null=True)
    encounter_id = dj.UUIDField(null=True)
    round_number = dj.IntegerField(null=True)
    refund_of = dj.ForeignKey('self', null=True, on_delete=dj.PROTECT, related_name='+')
    # the lead's R4-19 (lane INT): the row a reversal reverses, as lane BC's LedgerEntry.reverses, and whether it made a
    # paid bill owe again (LedgerEntry.reopens) - lane BC's readers that the console calls unfaked (owed_cents) read both
    reverses = dj.OneToOneField('self', null=True, on_delete=dj.PROTECT, related_name='+')
    reopens = dj.BooleanField(default=False)
    reason = dj.CharField(max_length=40, default='', blank=True)
    note = dj.CharField(max_length=200, default='', blank=True)
    requested_by = dj.CharField(max_length=120, default='', blank=True)
    paid_by = dj.CharField(max_length=20, default='', blank=True)
    received_on = dj.DateField(null=True)
    reference = dj.CharField(max_length=60, default='', blank=True)
    funds_request = dj.ForeignKey(FakeRequest, null=True, on_delete=dj.PROTECT, related_name='+')
    actor_id = dj.UUIDField(null=True)
    actor_kind = dj.CharField(max_length=8, default='system')
    idem_key = dj.CharField(max_length=80, unique=True)
    created_at = dj.DateTimeField(default=_now)

    class Meta:
        apps, app_label, db_table = FAKE_APPS, 'r4bs_fake', 'r4bs_fake_entry'

    @property
    def encounter(self):
        """The document, as lane BC's ledger_page answers rows "with the encounter loaded"."""
        if '_loaded_encounter' not in self.__dict__:
            self.__dict__['_loaded_encounter'] = (models.Encounter.objects.filter(pk=self.encounter_id).first()
                                                  if self.encounter_id else None)
        return self.__dict__['_loaded_encounter']


class FakeBill(dj.Model):
    id = dj.BigAutoField(primary_key=True)
    account = dj.ForeignKey(FakeAccount, on_delete=dj.PROTECT, related_name='+')
    period = dj.DateField()
    documents = dj.IntegerField(default=0)
    amount_cents = dj.BigIntegerField(default=0)
    paid_cents = dj.BigIntegerField(default=0)  # the fake's own: lane BC reads a bill's paid state from the ledger
    closed_at = dj.DateTimeField(null=True)

    class Meta:
        apps, app_label, db_table = FAKE_APPS, 'r4bs_fake', 'r4bs_fake_bill'
        constraints = [dj.UniqueConstraint(fields=['account', 'period'], name='r4bs_fake_bill_period')]


FAKE_MODELS = (FakeAccount, FakeBillable, FakeRequest, FakeEntry, FakeBill)
FAKE_NAMES = {'BillingAccount': FakeAccount, 'BillableDocument': FakeBillable, 'FundsRequest': FakeRequest,
              'LedgerEntry': FakeEntry, 'MonthlyBill': FakeBill}
FAKE_TABLES = tuple(model._meta.db_table for model in FAKE_MODELS)


class FakeBilling:
    """Lane BC's functions of CONTRACT section P2 over the fake tables, for lane BS's tests. ``calls`` lists each call
    with the arguments lane BS passed (no figures)."""

    def __init__(self):
        self.calls = []

    def functions(self) -> dict:
        return {name: getattr(self, name) for name in ORIGINAL}

    # --- reading ---
    def account_for(self, workspace, *, create=False, lock=False):
        self.calls.append(('account_for', workspace.pk, create, lock))
        query = FakeAccount.objects.filter(workspace_id=workspace.pk)
        if create and not query.exists():
            FakeAccount.objects.create(workspace_id=workspace.pk)
        return (query.select_for_update() if lock else query).first()

    def _held(self, account):
        """The hold as lane BC holds it (its _held_documents, BC-r1-0-0): a prepaid billable document not charged whose
        latest round is queued or running, or one of whose rounds was written done - its charge is owed from the first
        done write, whatever a later round did - so a fake that read the latest round alone no longer hides a document
        held after a later round failed (round 4, BS-r4-2-2)."""
        held = 0
        for document in FakeBillable.objects.filter(account=account, method_at_upload=billing.PREPAID):
            if FakeEntry.objects.filter(encounter_id=document.encounter_id, kind=billing.DOCUMENT_CHARGE).exists():
                continue
            states = list(Round.objects.filter(encounter_id=document.encounter_id).order_by('-number')
                          .values_list('state', flat=True))
            if (states and states[0] in (Round.QUEUED, Round.RUNNING)) or Round.DONE in states:
                held += document.price_cents
        return held

    def _bill(self, row, now):
        due, pauses = billing.bill_due_on(row.period), billing.bill_pauses_on(row.period)
        today = now.astimezone(dt_timezone.utc).date()
        if row.closed_at is None:
            state = 'open'
        elif row.paid_cents >= row.amount_cents:
            state = 'paid'
        else:
            state = 'overdue' if today >= pauses else 'due'
        return billing.Bill(row.period, row.documents, row.amount_cents, row.paid_cents, state, due, pauses)

    def bills(self, account, *, limit=12):
        self.calls.append(('bills', account.pk, limit))
        now = timezone.now()
        return [self._bill(row, now) for row in FakeBill.objects.filter(account=account).order_by('-period')[:limit]]

    def figures(self, account, *, now=None):
        self.calls.append(('figures', account.pk))
        now = now or timezone.now()
        account = FakeAccount.objects.get(pk=account.pk)
        price = billing.price_cents()
        entries = FakeEntry.objects.filter(account=account)
        balance = entries.filter(on_bill=False).aggregate(total=Sum('amount_cents'))['total'] or 0
        paid = entries.filter(kind=billing.PAYMENT).aggregate(total=Sum('amount_cents'))['total'] or 0
        held = self._held(account) if account.method == billing.PREPAID else 0
        limit = (account.credit_limit_cents if account.credit_limit_cents is not None
                 else billing.credit_limit_for(max(paid, 0)))
        bills = [self._bill(row, now) for row in FakeBill.objects.filter(account=account).order_by('period')]
        period = billing.bill_period(now)
        open_bill = next((bill for bill in bills if bill.period == period), None)
        if open_bill is None and account.method == billing.MONTHLY:
            on_bill = entries.filter(on_bill=True, bill_period=period)
            open_bill = billing.Bill(period, on_bill.filter(kind=billing.DOCUMENT_CHARGE).count(),
                                     -(on_bill.aggregate(total=Sum('amount_cents'))['total'] or 0), 0, 'open',
                                     billing.bill_due_on(period), billing.bill_pauses_on(period))
        unpaid = next((bill for bill in bills if bill.state in ('due', 'overdue')), None)
        if account.method == billing.PREPAID:
            available = balance - held + limit
            left = max(available, 0) // price
            paused = billing.NO_FUNDS if available < price else None
            used = max(0, held - balance)
        else:
            available = left = None
            used = 0
            paused = billing.BILL_OVERDUE if unpaid is not None and unpaid.state == 'overdue' else None
        state = (billing.PAUSED if paused else billing.LOW
                 if account.method == billing.PREPAID and left < billing.low_balance_documents() else billing.OK)
        return billing.Figures(account.method, price, balance, held, limit, used, available, left, state, paused,
                               open_bill, unpaid, paid)

    def ledger_page(self, account, *, before=None, limit=billing.LEDGER_PAGE, titles=True):
        self.calls.append(('ledger_page', account.pk, before, limit))
        query, _ = paging.older_than(FakeEntry.objects.filter(account=account).order_by('-created_at', '-pk'), before,
                                     integer_pk=True)
        if query is None:
            raise ValueError('That is no cursor of this ledger.')
        rows = list(query[:limit + 1])
        after = paging.cursor_of(rows[limit - 1].created_at, rows[limit - 1].pk) if len(rows) > limit else None
        rows = rows[:limit]
        documents = models.Encounter.objects.in_bulk({row.encounter_id for row in rows if row.encounter_id})
        for row in rows:
            row.__dict__['_loaded_encounter'] = documents.get(row.encounter_id)
        return rows, after

    def funds_requests(self, account, *, limit=10):
        self.calls.append(('funds_requests', account.pk, limit))
        return list(FakeRequest.objects.filter(account=account).order_by('-created_at', '-pk')[:limit])

    # --- writing: the account's lock first, the rule, idempotency, the row, its audit event ---
    @staticmethod
    def _locked(account):
        account = FakeAccount.objects.select_for_update().get(pk=account.pk)
        if models.Workspace.objects.get(pk=account.workspace_id).closed_at is not None:
            raise billing.ActRefused('closed')
        return account

    @staticmethod
    def _actor(by):
        return (None, 'system') if by is None else (by.pk, by.actor_kind)

    def request_funds(self, account, *, amount_cents, by, client_key):
        self.calls.append(('request_funds', account.pk, amount_cents, by.pk, client_key))
        with transaction.atomic():
            account = self._locked(account)
            if account.method != billing.PREPAID:
                raise billing.ActRefused('not_prepaid')
            least, most = billing.funds_request_bounds()
            if (isinstance(amount_cents, bool) or not isinstance(amount_cents, int)
                    or not least <= amount_cents <= most or amount_cents % billing.price_cents()):
                raise billing.ActRefused('amount')
            earlier = FakeRequest.objects.filter(requested_by_id=by.pk, client_key=client_key).first()
            if earlier is not None:
                return earlier
            row = FakeRequest.objects.create(account=account, amount_cents=amount_cents, requested_by_id=by.pk,
                                             client_key=client_key)
            actor_id, actor_kind = self._actor(by)
            FakeEntry.objects.create(account=account, kind=billing.FUNDS_REQUESTED, funds_request=row,
                                     actor_id=actor_id, actor_kind=actor_kind, idem_key=f'request:{row.pk}')
            audit.record(account.workspace, 'billing.funds_requested', actor=by, amount_cents=amount_cents,
                         request=str(row.pk))
            return row

    def change_method(self, account, *, method, by, requested_by=''):
        self.calls.append(('change_method', account.pk, method, getattr(by, 'pk', None), requested_by))
        with transaction.atomic():
            account = self._locked(account)
            if method == account.method:
                raise billing.ActRefused('same_method')
            before = account.method
            FakeAccount.objects.filter(pk=account.pk).update(method=method, method_changed_at=timezone.now())
            actor_id, actor_kind = self._actor(by)
            entry = FakeEntry.objects.create(account=account, kind=billing.METHOD_CHANGED, requested_by=requested_by,
                                             actor_id=actor_id, actor_kind=actor_kind, idem_key=f'nonce:{uuid.uuid4()}')
            audit.record(account.workspace, 'billing.method_changed', actor=by, requested_by=requested_by,
                         **{'from': before, 'to': method})
            return entry

    def _nonce(self, nonce):
        return FakeEntry.objects.filter(idem_key=f'nonce:{nonce}').first()

    def record_payment(self, account, *, amount_cents, paid_by, reference, received_on, requested_by, by, nonce,
                       funds_request=None):
        self.calls.append(('record_payment', account.pk, amount_cents, paid_by, reference, received_on, requested_by,
                           getattr(by, 'pk', None), nonce, getattr(funds_request, 'pk', None)))
        with transaction.atomic():
            account = self._locked(account)
            if isinstance(amount_cents, bool) or not isinstance(amount_cents, int) or amount_cents <= 0:
                raise billing.ActRefused('amount')
            earlier = self._nonce(nonce)
            if earlier is not None:
                return earlier
            actor_id, actor_kind = self._actor(by)
            entry = FakeEntry.objects.create(
                account=account, kind=billing.PAYMENT, amount_cents=amount_cents, paid_by=paid_by, reference=reference,
                received_on=received_on, requested_by=requested_by, funds_request=funds_request, actor_id=actor_id,
                actor_kind=actor_kind, idem_key=f'nonce:{nonce}')
            audit.record(account.workspace, 'billing.payment_recorded', actor=by, amount_cents=amount_cents,
                         paid_by=paid_by, received_on=received_on.isoformat(), on_bill=False, bill_period=None,
                         request=str(funds_request.pk) if funds_request else None, requested_by=requested_by)
            return entry

    def give_bonus(self, account, *, amount_cents, reason, note, requested_by, by, nonce):
        self.calls.append(('give_bonus', account.pk, amount_cents, reason, note, requested_by,
                           getattr(by, 'pk', None), nonce))
        with transaction.atomic():
            account = self._locked(account)
            if amount_cents not in billing.BONUS_AMOUNTS:
                raise billing.ActRefused('amount')
            if reason not in billing.BONUS_REASONS:
                raise billing.ActRefused('reason')
            earlier = self._nonce(nonce)
            if earlier is not None:
                return earlier
            actor_id, actor_kind = self._actor(by)
            entry = FakeEntry.objects.create(account=account, kind=billing.BONUS, amount_cents=amount_cents,
                                             reason=reason, note=note, requested_by=requested_by, actor_id=actor_id,
                                             actor_kind=actor_kind, idem_key=f'nonce:{nonce}')
            audit.record(account.workspace, 'billing.bonus_given', actor=by, amount_cents=amount_cents, reason=reason,
                         note=bool(note), requested_by=requested_by)
            return entry

    def refund_document(self, account, *, entry, reason, requested_by, by, nonce):
        self.calls.append(('refund_document', account.pk, entry.pk, reason, requested_by, getattr(by, 'pk', None),
                           nonce))
        with transaction.atomic():
            account = self._locked(account)
            if entry.kind != billing.DOCUMENT_CHARGE or entry.account_id != account.pk:
                raise billing.ActRefused('not_charged')
            earlier = FakeEntry.objects.filter(idem_key=f'refund:{entry.pk}').first()
            if earlier is not None:  # as lane BC's writer (round 3, BS-r3-1-1): the same refund sent again - the same
                # operator, reason and Requested by - answers its first row, marked replayed; any other is refused
                if (earlier.actor_id, earlier.reason, earlier.requested_by) == (getattr(by, 'pk', None), reason,
                                                                              requested_by):
                    earlier.replayed = True
                    return earlier
                raise billing.ActRefused('refunded')
            if reason not in billing.REFUND_REASONS:
                raise billing.ActRefused('reason')
            actor_id, actor_kind = self._actor(by)
            refund = FakeEntry.objects.create(
                account=account, kind=billing.REFUND, amount_cents=-entry.amount_cents, on_bill=entry.on_bill,
                bill_period=entry.bill_period, encounter_id=entry.encounter_id, refund_of=entry, reason=reason,
                requested_by=requested_by, actor_id=actor_id, actor_kind=actor_kind, idem_key=f'refund:{entry.pk}')
            audit.record(account.workspace, 'billing.document_refunded', actor=by,
                         encounter=models.Encounter.objects.get(pk=entry.encounter_id),
                         amount_cents=-entry.amount_cents, reason=reason, on_bill=entry.on_bill,
                         refund_of=str(entry.pk), requested_by=requested_by)
            refund.replayed = False
            return refund

    def set_credit_limit(self, account, *, limit_cents, reason, requested_by, by, nonce):
        self.calls.append(('set_credit_limit', account.pk, limit_cents, reason, requested_by,
                           getattr(by, 'pk', None), nonce))
        with transaction.atomic():
            account = self._locked(account)
            if limit_cents is not None and (isinstance(limit_cents, bool) or not isinstance(limit_cents, int)
                                            or limit_cents < 0):
                raise billing.ActRefused('amount')
            if reason not in billing.CREDIT_LIMIT_REASONS:
                raise billing.ActRefused('reason')
            earlier = self._nonce(nonce)
            if earlier is not None:
                return earlier
            previous = account.credit_limit_cents
            FakeAccount.objects.filter(pk=account.pk).update(credit_limit_cents=limit_cents,
                                                              credit_limit_set_at=timezone.now(),
                                                              credit_limit_set_by_id=getattr(by, 'pk', None))
            actor_id, actor_kind = self._actor(by)
            entry = FakeEntry.objects.create(account=account, kind=billing.CREDIT_LIMIT_CHANGED, reason=reason,
                                             requested_by=requested_by, actor_id=actor_id, actor_kind=actor_kind,
                                             idem_key=f'nonce:{nonce}')
            audit.record(account.workspace, 'billing.credit_limit_changed', actor=by, from_cents=previous,
                         to_cents=limit_cents, reason=reason, requested_by=requested_by)
            return entry

    # --- the tests' own rows (what lane BC's settle and sweep write) ---
    @staticmethod
    def entry(account, kind, *, amount=0, at=None, **fields):
        fields.setdefault('idem_key', f'test:{uuid.uuid4()}')
        return FakeEntry.objects.create(account=account, kind=kind, amount_cents=amount,
                                        created_at=at or timezone.now(), **fields)

    @staticmethod
    def billable(account, encounter, *, price=800, method=billing.PREPAID):
        return FakeBillable.objects.get_or_create(encounter_id=encounter.pk, defaults={
            'account': account, 'price_cents': price, 'method_at_upload': method})[0]

    def charge(self, account, encounter, *, at=None, on_bill=False, period=None, round_number=1, price=800):
        self.billable(account, encounter, price=price)
        entry = self.entry(account, billing.DOCUMENT_CHARGE, amount=-price, at=at, encounter_id=encounter.pk,
                           on_bill=on_bill, bill_period=period, round_number=round_number,
                           idem_key=f'charge:{encounter.pk}')
        audit.record(encounter.workspace, 'billing.document_charged', encounter=encounter, amount_cents=price,
                     on_bill=on_bill, bill_period=period.isoformat() if period else None, round=round_number)
        return entry

    def not_charged(self, account, encounter, round_number, ended, *, at=None, event=True):
        self.billable(account, encounter)
        entry = self.entry(account, billing.NOT_CHARGED, at=at, encounter_id=encounter.pk, round_number=round_number,
                           idem_key=f'nocharge:{encounter.pk}:{round_number}')
        if event:
            audit.record(encounter.workspace, 'billing.not_charged', encounter=encounter, round=round_number,
                         ended=ended)
        return entry


# --- the cases ---------------------------------------------------------------------------------------------------

def make_fake_tables():
    """The fake's tables, made afresh: any left by a run that died before dropping its committed ones (a
    TransactionTestCase's, under --keepdb) are dropped first, so no class meets a table it did not make."""
    with connection.schema_editor() as editor:
        editor.execute(f'DROP TABLE IF EXISTS {", ".join(FAKE_TABLES)} CASCADE')
        for model in FAKE_MODELS:
            editor.create_model(model)


class FakeTables:
    """The fake's tables, made inside the test class's transaction (TestCase's) and rolled back with it."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        make_fake_tables()


@override_settings(BILLING=billing.ENFORCE)
class BillingCase(FakeTables, r.CustomerCase, TestCase):
    """A practice with an owner, two reviewers (one an automated agent) and a viewer (r.CustomerCase), and another
    practice's member; billing on (enforce) and lane BC's part played by FakeBilling."""

    def setUp(self):
        super().setUp()
        self.sc = r.scan_customer()
        self.fake = FakeBilling()
        for patcher in (mock.patch.multiple(models, create=True, **FAKE_NAMES),
                        mock.patch.multiple(billing, **self.fake.functions())):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.owner = r.f.member(self.ws, role=OWNER)
        self.owner_client = self.client_for(self.owner)

    def account(self, workspace=None):
        return self.fake.account_for(workspace or self.ws, create=True)

    def post(self, client, url, body):
        return client.post(url, data=json.dumps(body), content_type='application/json')

    def page(self, client=None, **query):
        response = (client or self.owner_client).get('/api/billing', query)
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def billing_reads(self, view=read_audit.MEMBER_BILLING):
        return list(models.AccessRecord.objects.filter(view=view).order_by('created_at', 'pk'))

    def fake_queries(self, queries):
        return [query['sql'] for query in queries.captured_queries
                if any(table in query['sql'] for table in FAKE_TABLES)]

    def hard_hits(self, value, *, allowance=()):
        context = self.sc.scan_context(allowed=allowance)
        return [hit for hit in self.sc.scan_json(value, context) if hit['severity'] == 'hard']

    # round 4, BS-r4-2-0: what the practice reads of acts lane BC writes in parts, newest first (plant_parts)
    PARTS_READ = [
        ('payment', 'Payment received', 'Bank transfer, WIRE 2001'),  # the control: an act of one row reads as before
        ('refund', 'Refund from CPT Studio', 'A coding review failed or was wrong. $5.00 of $8.00, into the balance.'),
        ('refund', 'Refund from CPT Studio',
         'A coding review failed or was wrong. $3.00 of $8.00, off the November 2026 bill.'),
        ('document_charge', 'Document', None),
        ('payment', 'Payment received', 'Check, CHK 1001: $4.00 of $20.00, into the balance'),
        ('payment', 'Payment received', 'Check, CHK 1001: $8.00 of $20.00, to the November 2026 bill'),
        ('payment', 'Payment received', 'Check, CHK 1001: $8.00 of $20.00, to the October 2026 bill'),
        ('document_charge', 'Document', None),
        ('document_charge', 'Document', None),
    ]

    def plant_parts(self):
        """Rows in the shapes lane BC's writers give an act in parts (round 4, BS-r4-2-0; lane BC 08ecab4d8): its
        record_payment writes one payment row a part - each bill still owed, oldest first, up to what it owes, then the
        rest into the balance - the first keyed nonce:<n>, each later one nonce:<n>:<k>; its refund_document writes the
        part off the charge's bill keyed refund:<charge> and the rest into the balance refund:<charge>:balance; the parts
        of one act at one moment. Beside them, the control: a payment of one row. What the practice reads of them is
        PARTS_READ."""
        account = self.account()
        october, november = date(2026, 10, 1), date(2026, 11, 1)
        documents = [r.f.encounter(self.ws, self.reviewer, title=f'Synthetic parts note {number}') for number in range(3)]
        self.fake.charge(account, documents[0], at=utc(2026, 10, 20, 1), on_bill=True, period=october)
        self.fake.charge(account, documents[1], at=utc(2026, 11, 2, 1), on_bill=True, period=november)
        nonce, paid = uuid.uuid4(), dict(paid_by=billing.CHECK, reference='CHK 1001', received_on=date(2026, 11, 2),
                                         requested_by='Grace, by phone')
        for key, amount, period in ((f'nonce:{nonce}', 800, october), (f'nonce:{nonce}:2', 800, november),
                                    (f'nonce:{nonce}:3', 400, None)):
            self.fake.entry(account, billing.PAYMENT, amount=amount, at=utc(2026, 11, 2, 2), on_bill=period is not None,
                            bill_period=period, idem_key=key, **paid)
        charge = self.fake.charge(account, documents[2], at=utc(2026, 11, 2, 3), on_bill=True, period=november)
        for key, amount, period in ((f'refund:{charge.pk}', 300, november), (f'refund:{charge.pk}:balance', 500, None)):
            self.fake.entry(account, billing.REFUND, amount=amount, at=utc(2026, 11, 2, 4), on_bill=period is not None,
                            bill_period=period, encounter_id=documents[2].pk, round_number=1, refund_of=charge,
                            reason='review_failed', requested_by='Grace, by phone', idem_key=key)
        self.fake.entry(account, billing.PAYMENT, amount=1600, at=utc(2026, 11, 2, 5), paid_by=billing.BANK_TRANSFER,
                        reference='WIRE 2001', received_on=date(2026, 11, 2), idem_key=f'nonce:{uuid.uuid4()}')
        return account


class CommittedFakeTables:
    """The fake's tables for a TransactionTestCase: made and committed for the class, so every thread's own connection
    sees them, emptied before each test (TransactionTestCase's flush knows only studio's tables) and dropped after the
    class, so no later test meets them."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        make_fake_tables()

    @classmethod
    def tearDownClass(cls):
        with connection.schema_editor() as editor:
            for model in reversed(FAKE_MODELS):
                editor.delete_model(model)
        super().tearDownClass()

    def setUp(self):
        with connection.cursor() as cursor:
            cursor.execute(f'TRUNCATE {", ".join(FAKE_TABLES)}')
        super().setUp()


@override_settings(BILLING=billing.ENFORCE)
class ConcurrentCase(CommittedFakeTables, r.CustomerCase, TransactionTestCase):
    """BillingCase's practice for races between real connections (round 1: BS-r1-0-2, BS-r1-1-2, BS-r1-2-1): each
    request runs in a thread of its own with its own connection, and lane BC's part is FakeBilling over committed
    tables. Nothing here holds a transaction open for the test, as production's views do not."""

    def setUp(self):
        super().setUp()
        self.sc = r.scan_customer()
        self.fake = FakeBilling()
        for patcher in (mock.patch.multiple(models, create=True, **FAKE_NAMES),
                        mock.patch.multiple(billing, **self.fake.functions())):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.owner = r.f.member(self.ws, role=OWNER)

    def in_threads(self, *jobs, timeout=60):
        """Run each (name, function) in a thread of that name, each closing its own connection; each one's answer, or
        the exception it raised, re-raised here."""
        answers = {}

        def run(name, function):
            try:
                answers[name] = function()
            except BaseException as exc:  # re-raised in the test's own thread below
                answers[name] = exc
            finally:
                connection.close()  # this thread's connection only
        threads = [threading.Thread(target=run, args=job, name=job[0]) for job in jobs]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout)
            self.assertFalse(thread.is_alive(), f'{thread.name} did not finish')
        for name, _function in jobs:
            if isinstance(answers.get(name), BaseException):
                raise answers[name]
        return answers


def figures(**changes):
    """A billing.Figures as lane BC would give it: a prepaid practice with $56.00 and $8.00 held."""
    values = dict(method=billing.PREPAID, price_cents=800, balance_cents=5600, held_cents=800, credit_limit_cents=1600,
                  credit_used_cents=0, available_cents=6400, documents_left=8, state=billing.OK, paused=None,
                  open_bill=None, unpaid_bill=None, paid_total_cents=8000)
    values.update(changes)
    return billing.Figures(**values)


CUSTOMER_ROUTES = (('get', '/api/billing'), ('get', '/api/billing/activity.csv'),
                   ('post', '/api/billing/funds-request'), ('post', '/api/billing/method'))


class ConformanceTests(SimpleTestCase):
    def test_the_fake_plays_lane_bcs_frozen_signatures(self):
        # Release 4's join of lanes BC and BS (lane INT, join 3): lane BC's bodies replaced S0's stubs, so the reference
        # is lane BC's own function - never S0's stub, whose marker is gone - and the fake still plays every call shape
        # it has: each of the fake's parameters is the real function's, in order, with its kind and default. A parameter
        # lane BC added beyond the frozen contract is keyword-only with a default (bills' now), so every call lane BS's
        # code makes through the fake's shape is one the real function reads alike.
        def shape(function):  # each parameter's name, kind and default: what a caller's call depends on
            return [(item.name, item.kind, item.default) for item in inspect.signature(function).parameters.values()]
        fake = FakeBilling()
        self.assertEqual(len(ORIGINAL), 11)
        for name, real in ORIGINAL.items():
            with self.subTest(name=name):
                self.assertNotIn('_lane_bc', inspect.getsource(real))  # lane BC's body, not S0's stub, is the reference
                plays, has = shape(getattr(fake, name)), shape(real)
                self.assertEqual(has[:len(plays)], plays)
                for added, kind, default in has[len(plays):]:
                    self.assertEqual(kind, inspect.Parameter.KEYWORD_ONLY, added)
                    self.assertIsNot(default, inspect.Parameter.empty, added)

    def test_money_is_integer_cents_shown_to_the_cent(self):
        for value, shown, plain in ((0, '$0.00', '0.00'), (1, '$0.01', '0.01'), (-1, '-$0.01', '-0.01'),
                                    (800, '$8.00', '8.00'), (-800, '-$8.00', '-8.00'),
                                    (200000, '$2,000.00', '2000.00'), (-123456789, '-$1,234,567.89', '-1234567.89')):
            with self.subTest(value=value):
                self.assertEqual((billing_api.money(value), billing_api.plain_amount(value)), (shown, plain))
        self.assertEqual((billing_api.dollars(800), billing_api.dollars(200000), billing_api.dollars(850)),
                         ('$8', '$2,000', '$8.50'))
        from decimal import Decimal
        for wrong in (8.0, Decimal('8'), True, '800', None):
            with self.subTest(wrong=wrong), self.assertRaises(TypeError):
                billing_api.money(wrong)

    def test_the_amount_sentence_is_the_contracts(self):
        self.assertEqual(billing_api.amount_rule(), 'Give an amount between $8 and $2,000, a multiple of $8.')

    def test_never_read_repeats_the_denylists_hard_rules_and_allows_nothing_more(self):
        # ops/ is not in the image (deploy/.dockerignore), so billing_api repeats the customer denylist's hard rules and
        # its allowed strings, as studio.customer repeats its name rules (round 1, BS-r1-2-0): every hard rule of the
        # file is repeated exactly (its id, its source, whether it reads case as written), and no string is allowed
        # that the file does not allow - a new or changed hard rule of the file turns this red until it is repeated
        denylist = r.denylist()
        repeated = set(billing_api.DENYLIST_HARD)
        hard = [pattern for pattern in denylist['patterns'] if pattern['severity'] == 'hard']
        self.assertGreaterEqual(len(hard), 28)
        for pattern in hard:
            with self.subTest(rule=pattern['id']):
                self.assertIn((pattern['id'], pattern['source'], pattern.get('case_sensitive') is True), repeated)
                # a note or a reference reaches the page (dom), the JSON and the CSV (file): each rule covers all three
                self.assertLessEqual({'dom', 'json', 'file'}, set(pattern['surfaces']))
        self.assertLessEqual(set(billing_api.DENYLIST_ALLOWED), set(denylist['allowed']))

    def test_never_read_refuses_every_text_a_hard_rule_of_the_denylist_catches(self):
        # the class, not a list of words (round 1, BS-r1-2-0): every vector the file says a hard rule hits, on a surface
        # an operator's note or reference reaches, is text the practice never reads; the clean ones are not
        denylist = r.denylist()
        hard = {pattern['id'] for pattern in denylist['patterns'] if pattern['severity'] == 'hard'}
        vectors = [vector['text'] for vector in denylist['vectors']
                   if vector['surface'] in ('dom', 'json', 'file') and hard & set(vector['hits'])]
        self.assertGreaterEqual(len(vectors), 40)  # the loop is never empty
        for text in vectors:
            with self.subTest(text=text):
                self.assertTrue(billing_api.never_read(text))
        for text in ('ACH trace 091000019', 'REQ-20261130', 'Request ID 4471', 'WIRE/OPS/2026-11', 'CPT.INV 1042',
                     'Sorry for the HTTP 503 errors on Monday.', 'Our vendor had an outage on 28 November.',
                     'With our apologies for the latency this week.', 'An endpoint was down for 2 hours.',
                     'Funds for the walk, see ticket REQ-1029384.'):
            with self.subTest(text=text):  # the round's own inputs
                self.assertTrue(billing_api.never_read(text))
        for text in ('Report format: cpt-studio-customer-report@1', 'Visit https://cpt.quillmd.com for help',
                     'WIRE 2026-1130', 'CHK 1001', 'With our apologies.', 'Test money for this release.',
                     'Credited in full, thank you 2', ''):
            with self.subTest(text=text):  # the file's allowed strings are allowed; a longer word is not the word
                self.assertFalse(billing_api.never_read(text))

    def test_every_sentence_a_practice_reads_passes_the_denylist(self):
        sc = r.scan_customer()
        sentences = [value for name, value in vars(billing_api).items()
                     if name.isupper() and isinstance(value, str) and ' ' in value]
        sentences += [*billing_api.TEXTS.values(), *billing_api.METHOD_STARTED.values(), *billing_api.ENDED.values(),
                      *billing_api.METHOD_DONE.values(), billing_api.amount_rule(),
                      *billing_api.PART_WHERE.values(), *billing_api.PART_A_BILL.values()]  # round 4, BS-r4-2-0
        self.assertGreater(len(sentences), 25)
        hit = []
        for text in sentences:
            hit += [(text, found['id']) for found in sc.scan_text(text, sc.scan_context(), 'json')
                    if found['severity'] == 'hard']
        # S0-7's one, until lane RL's denylist allows it; then none (round 4, BS-r4-2-3)
        self.assertEqual(hit, [] if S0_7_ALLOWED else [(S0_7_PHRASE, 'credit')])


class FakeTablesTests(FakeTables, TestCase):
    def test_tables_a_dead_run_left_behind_are_made_afresh(self):
        # the committed tables of a TransactionTestCase whose run died before its tearDownClass (under --keepdb) would
        # make the next run's every class fail at its setup; each class drops them first
        FakeAccount.objects.create(workspace_id=uuid.uuid4())
        make_fake_tables()  # what the next class does when it meets them
        self.assertEqual(FakeAccount.objects.count(), 0)


class OffTests(BillingCase):
    @override_settings(BILLING=billing.OFF)
    def test_off_every_endpoint_answers_404_and_reads_and_records_nothing(self):
        before = models.AccessRecord.objects.count()
        for method, url in CUSTOMER_ROUTES:
            with self.subTest(url=url), CaptureQueriesContext(connection) as queries:
                body = {'amount_cents': 8000, 'client_key': str(uuid.uuid4()), 'method': billing.MONTHLY}
                response = (self.post(self.owner_client, url, body) if method == 'post'
                            else self.owner_client.get(url))
                self.assertEqual((response.status_code, response.json()), (404, {'error': 'Not found.'}))
                self.assertEqual(self.fake_queries(queries), [])
        self.assertEqual(models.AccessRecord.objects.count(), before)
        self.assertEqual(self.fake.calls, [])
        self.assertIsNone(self.owner_client.get('/api/session').json()['billing'])
        self.assertEqual(FakeAccount.objects.count(), 0)


class SessionBlockTests(BillingCase):
    def test_the_block_is_lane_bcs_figures_with_each_members_rights(self):
        given = figures(open_bill=billing.Bill(date(2026, 11, 1), 0, 0, 0, 'open', date(2026, 12, 15),
                                               date(2026, 12, 30)))
        with mock.patch.object(billing, 'figures', return_value=given):
            for user, can_act in ((self.owner, True), (self.reviewer, False), (self.viewer, False),
                                  (self.agent, False)):
                with self.subTest(user=user.username):
                    session = self.client_for(user).get('/api/session').json()
                    self.assertEqual(self.sc.shape_problems(session, self.sc.CONTRACT['session']), [])
                    self.assertEqual(session['billing'], {
                        'method': 'prepaid', 'price_cents': 800, 'balance_cents': 5600, 'held_cents': 800,
                        'credit_limit_cents': 1600, 'credit_used_cents': 0, 'available_cents': 6400,
                        'documents_left': 8, 'state': 'ok', 'paused': None, 'can_upload': True, 'can_act': can_act,
                        'bill': {'period': '2026-11-01', 'documents': 0, 'amount_cents': 0, 'paid_cents': 0,
                                 'state': 'open', 'due_on': '2026-12-15', 'pauses_on': '2026-12-30'},
                        'unpaid_bill': None, 'funds_request': None})

    def test_uploads_read_paused_only_while_billing_refuses_and_a_closed_practice_acts_on_nothing(self):
        paused = figures(state=billing.PAUSED, paused=billing.NO_FUNDS, available_cents=400, documents_left=0)
        with mock.patch.object(billing, 'figures', return_value=paused):
            block = self.owner_client.get('/api/session').json()['billing']
            self.assertEqual((block['can_upload'], block['can_act'], block['state']), (False, True, 'paused'))
            with override_settings(BILLING=billing.RECORD):  # record refuses nothing, so an upload is admitted
                self.assertTrue(self.owner_client.get('/api/session').json()['billing']['can_upload'])
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        with mock.patch.object(billing, 'figures', return_value=figures()):
            block = self.owner_client.get('/api/session').json()['billing']
        self.assertEqual((block['can_upload'], block['can_act']), (False, False))

    def test_the_newest_request_carries_its_askers_label_and_whether_a_payment_answered_it(self):
        account = self.account()
        older = FakeRequest.objects.create(account=account, amount_cents=4000, requested_by_id=self.owner.pk,
                                           client_key=uuid.uuid4(), created_at=utc(2026, 11, 29, 9))
        newer = FakeRequest.objects.create(account=account, amount_cents=8000, requested_by_id=self.owner.pk,
                                           client_key=uuid.uuid4(), created_at=utc(2026, 11, 30, 9))
        block = self.owner_client.get('/api/session').json()['billing']
        self.assertEqual(block['funds_request'], {'id': str(newer.pk), 'amount_cents': 8000,
                                                  'at': '2026-11-30T09:00:00Z', 'by': self.owner.label(),
                                                  'answered': False})
        self.fake.entry(account, billing.PAYMENT, amount=8000, funds_request=newer, paid_by=billing.CHECK,
                        reference='CHK 1001', received_on=date(2026, 11, 30))
        self.fake.entry(account, billing.PAYMENT, amount=4000, funds_request=older, paid_by=billing.CHECK,
                        reference='CHK 1000', received_on=date(2026, 11, 29))
        block = self.owner_client.get('/api/session').json()['billing']
        self.assertTrue(block['funds_request']['answered'])
        # the owner's own name, which is not their username (the case of an asker with none: the test below)
        self.assertEqual(block['funds_request']['by'], self.owner.label())
        self.assertNotEqual(self.owner.label(), self.owner.username)

    def test_an_asker_with_no_name_of_their_own_is_never_read_by_their_username(self):
        # round 1, BS-r1-1-3 (J1: "the member's label (never a username)"): an owner with no display name (the console
        # takes a person's name as optional) and one whose display name is the username (manage.py provision's
        # default) each read as the same fixed words on every surface the practice reads; a named owner keeps theirs
        nameless, provisioned = r.f.member(self.ws, role=OWNER), r.f.member(self.ws, role=OWNER)
        models.User.objects.filter(pk=nameless.pk).update(display_name='')
        models.User.objects.filter(pk=provisioned.pk).update(display_name=provisioned.username)
        unnamed = 'an owner of your practice'
        for user in (nameless, provisioned):
            user.refresh_from_db()
            with self.subTest(user=user.username):
                client = self.client_for(user)
                made = self.post(client, '/api/billing/funds-request',
                                 {'amount_cents': 8000, 'client_key': str(uuid.uuid4())})
                self.assertEqual(made.status_code, 201, made.content)
                session = client.get('/api/session').json()['billing']
                page = self.page(client)
                text = client.get('/api/billing/activity.csv').content.decode('utf-8')
                asked = [row['detail'] for row in page['ledger'] if row['kind'] == billing.FUNDS_REQUESTED][0]
                self.assertEqual((made.json()['funds_request']['by'], session['funds_request']['by'],
                                  page['billing']['funds_request']['by'], page['funds_requests'][0]['by'], asked),
                                 (unnamed, unnamed, unnamed, unnamed, f'$80.00, asked by {unnamed}'))
                self.assertIn(f'Funds requested: $80.00, asked by {unnamed}', text)
                for served in (made.content.decode(), json.dumps(session), json.dumps(page), text):
                    self.assertNotIn(user.username, served)
        named = self.post(self.owner_client, '/api/billing/funds-request',
                          {'amount_cents': 8000, 'client_key': str(uuid.uuid4())}).json()
        self.assertEqual(named['funds_request']['by'], self.owner.label())  # the control: a named owner's name

    def test_lane_bs_adds_one_statement_to_the_block(self):
        # the block's budget (PLAN 3.5: at most 2, "recorded in the open"): lane BC's account_for and figures are its
        # own statements (CONTRACT P2: at most two for figures); this module's own is the newest request with its
        # asker and whether it was answered, in one statement. Measured with lane BC's two answered without one.
        membership = models.Membership.objects.select_related('workspace').get(user=self.owner, workspace=self.ws)
        account = self.account()
        with mock.patch.object(billing, 'account_for', return_value=account), \
                mock.patch.object(billing, 'figures', return_value=figures()), \
                CaptureQueriesContext(connection) as queries:
            block = billing_api.session_block(membership)
        self.assertEqual(len(queries.captured_queries), 1, [query['sql'] for query in queries.captured_queries])
        self.assertIsNone(block['funds_request'])

    def test_a_figure_that_is_not_whole_cents_is_never_served(self):
        from decimal import Decimal
        membership = models.Membership.objects.select_related('workspace').get(user=self.owner, workspace=self.ws)
        for wrong in ({'balance_cents': 56.0}, {'held_cents': Decimal('800')}, {'documents_left': True}):
            with self.subTest(wrong=wrong), mock.patch.object(billing, 'figures', return_value=figures(**wrong)), \
                    self.assertRaises(TypeError):
                billing_api.session_block(membership)

    def test_the_block_names_no_ai_cost_username_or_forbidden_key(self):
        account = self.account()
        FakeRequest.objects.create(account=account, amount_cents=8000, requested_by_id=self.owner.pk,
                                   client_key=uuid.uuid4())
        session = self.owner_client.get('/api/session').json()
        self.assertIsNotNone(session['billing'])  # the control: a block was served (a null one passes any scan)
        self.assertEqual(session['billing']['funds_request']['amount_cents'], 8000)
        self.assertEqual(self.hard_hits(session['billing']), [])
        self.assertEqual(self.sc.shape_problems(session, self.sc.CONTRACT['session']), [])


class SummaryTests(BillingCase):
    def document(self, title='Synthetic colonoscopy note', workspace=None):
        workspace = workspace or self.ws
        return r.f.encounter(workspace, self.reviewer if workspace == self.ws else self.outsider, title=title)

    def test_the_page_holds_the_contract_and_is_recorded_naming_the_documents_it_titles(self):
        account = self.account()
        first, second = self.document('Synthetic note one'), self.document('Synthetic note two')
        self.fake.entry(account, billing.PAYMENT, amount=8000, at=utc(2026, 11, 1, 8), paid_by=billing.BANK_TRANSFER,
                        reference='WIRE 2026-11-01', received_on=date(2026, 11, 1))
        self.fake.charge(account, first, at=utc(2026, 11, 2, 8))
        self.fake.charge(account, second, at=utc(2026, 11, 3, 8))
        self.fake.not_charged(account, second, 2, 'failed', at=utc(2026, 11, 4, 8))
        page = self.page()
        self.assertEqual(self.sc.shape_problems(page, self.sc.CONTRACT['billing']), [])
        self.assertEqual((page['workspace'], page['next'], len(page['ledger'])), (str(self.ws.pk), None, 4))
        record, = self.billing_reads()
        self.assertEqual((record.workspace_id, record.encounter_ids, record.count, record.filters, record.outcome),
                         (self.ws.pk, [str(second.pk), str(first.pk)], 4, {'before': None}, 'served'))
        self.assertEqual(record.actor_role, OWNER)

    def test_each_kind_of_row_reads_as_the_server_writes_it(self):
        account = self.account()
        doc = self.document()
        refunded = self.document('Synthetic refunded note')
        asked = FakeRequest.objects.create(account=account, amount_cents=8000, requested_by_id=self.owner.pk,
                                           client_key=uuid.uuid4())
        at = iter(utc(2026, 11, 1, hour) for hour in range(1, 24))
        rows = [
            self.fake.entry(account, billing.FUNDS_REQUESTED, at=next(at), funds_request=asked, actor_id=self.owner.pk,
                            actor_kind='human'),
            self.fake.entry(account, billing.PAYMENT, amount=8000, at=next(at), paid_by=billing.BANK_TRANSFER,
                            reference='WIRE 1001', received_on=date(2026, 11, 1), funds_request=asked),
            self.fake.charge(account, doc, at=next(at)),
            self.fake.not_charged(account, doc, 2, 'failed', at=next(at)),
            self.fake.not_charged(account, refunded, 1, 'stopped', at=next(at)),
            self.fake.not_charged(account, refunded, 2, 'interrupted', at=next(at)),
            self.fake.not_charged(account, refunded, 3, 'failed', at=next(at), event=False),
            self.fake.entry(account, billing.BONUS, amount=1600, at=next(at), reason='service_down',
                            note='With our apologies.', requested_by='Grace, by phone'),
            self.fake.entry(account, billing.BONUS, amount=800, at=next(at), reason='welcome'),
            self.fake.entry(account, billing.METHOD_CHANGED, at=next(at)),  # the owner's: prepaid -> monthly
            self.fake.entry(account, billing.METHOD_CHANGED, at=next(at), requested_by='Grace, by phone'),
        ]
        charge = self.fake.charge(account, refunded, at=next(at))
        rows.append(charge)
        rows.append(self.fake.entry(account, billing.REFUND, amount=800, at=next(at), encounter_id=refunded.pk,
                                    refund_of=charge, reason='review_failed', requested_by='Grace'))
        for limit in (4000, None):
            nonce = uuid.uuid4()
            with mock.patch.object(timezone, 'now', return_value=next(at)):
                rows.append(self.fake.set_credit_limit(account, limit_cents=limit, reason='practice_asked',
                                                       requested_by='Grace', by=None, nonce=nonce))
        page = self.page()
        said = [(row['kind'], row['text'], row['detail'], (row['document'] or {}).get('title')) for row in page['ledger']]
        self.assertEqual(said, [
            ('credit_limit_changed', S0_7_PHRASE, 'Back to the limit your payments give', None),
            ('credit_limit_changed', S0_7_PHRASE, 'The new limit is $40.00', None),
            ('refund', 'Refund from CPT Studio', 'A coding review failed or was wrong.', 'Synthetic refunded note'),
            ('document_charge', 'Document', None, 'Synthetic refunded note'),
            ('method_changed', 'Prepaid balance started', 'By CPT Studio', None),
            ('method_changed', 'Pay as you go started', None, None),
            ('bonus', 'Bonus from CPT Studio', 'A welcome bonus for a new practice.', None),
            ('bonus', 'Bonus from CPT Studio', 'The service was down or slow. With our apologies.', None),
            ('not_charged', 'Not charged', 'The coding review did not finish.', 'Synthetic refunded note'),
            ('not_charged', 'Not charged', 'The coding review was interrupted.', 'Synthetic refunded note'),
            ('not_charged', 'Not charged', 'The coding review was stopped.', 'Synthetic refunded note'),
            ('not_charged', 'Not charged', 'The coding review could not finish.', 'Synthetic colonoscopy note'),
            ('document_charge', 'Document', None, 'Synthetic colonoscopy note'),
            ('payment', 'Payment received', 'Bank transfer, WIRE 1001', None),
            ('funds_requested', 'Funds requested', f'$80.00, asked by {self.owner.label()}', None)])
        self.assertEqual(self.sc.shape_problems(page, self.sc.CONTRACT['billing']), [])
        # no operator's "Requested by", no username and no AI cost reach the practice
        body = json.dumps(page)
        self.assertNotIn('Grace', body)
        self.assertEqual(self.hard_hits(page, allowance=(S0_7_PHRASE,)), [])
        hits = self.hard_hits(page)
        self.assertEqual({(hit['id'], hit['where']) for hit in hits},  # S0-7's, until lane RL allows it (BS-r4-2-3)
                         set() if S0_7_ALLOWED else {('credit', '$.ledger[0].text'), ('credit', '$.ledger[1].text')})

    def test_a_payment_or_a_refund_lane_bc_writes_in_parts_reads_as_parts_of_one_act(self):
        # round 4, BS-r4-2-0: lane BC writes one payment received, or one document's refund, as a row a part - each bill
        # it goes to, then the rest into the balance - and each part read as the whole act: one check read as two (or
        # three) payments received, one refund as two refunds. Each part now says what of the act's whole it is and
        # where it went; every row's cents and balance after are as before, and an act of one row reads as before
        self.plant_parts()
        page = self.page()
        self.assertEqual([(row['kind'], row['text'], row['detail']) for row in page['ledger']], self.PARTS_READ)
        self.assertEqual([row['balance_after_cents'] for row in page['ledger']],
                         [2500, 900, None, None, 400, None, None, None, None])
        self.assertEqual(page['billing']['balance_cents'], 2500)
        self.assertEqual(self.sc.shape_problems(page, self.sc.CONTRACT['billing']), [])
        self.assertEqual(self.hard_hits(page), [])
        self.assertNotIn('Grace', json.dumps(page))

    def test_a_part_on_another_page_reads_the_whole_of_its_act(self):
        # round 4, BS-r4-2-0: a page that ends between two parts of one payment - each part, on its own page, reads the
        # whole of its act: every part is counted, on any page, in the page's own snapshot
        account = self.account()
        nonce, paid = uuid.uuid4(), dict(paid_by=billing.CHECK, reference='CHK 1001', received_on=date(2026, 11, 2))
        self.fake.entry(account, billing.PAYMENT, amount=800, at=utc(2026, 11, 2, 1), on_bill=True,
                        bill_period=date(2026, 11, 1), idem_key=f'nonce:{nonce}', **paid)
        self.fake.entry(account, billing.PAYMENT, amount=7200, at=utc(2026, 11, 2, 1), idem_key=f'nonce:{nonce}:2',
                        **paid)
        for number in range(billing.LEDGER_PAGE - 1):
            self.fake.charge(account, self.document(f'Synthetic note {number}'),
                             at=utc(2026, 11, 3) + timedelta(minutes=number))
        first = self.page()
        second = self.page(before=first['next'])
        self.assertEqual((len(first['ledger']), len(second['ledger']), second['next']), (billing.LEDGER_PAGE, 1, None))
        self.assertEqual((first['ledger'][-1]['detail'], second['ledger'][0]['detail']),
                         ('Check, CHK 1001: $72.00 of $80.00, into the balance',
                          'Check, CHK 1001: $8.00 of $80.00, to the November 2026 bill'))

    def test_two_not_charged_rows_of_one_round_each_read_their_own_ending(self):
        # round 2, BS-r2-1-3 and BS-r2-2-4: lane BC writes a round stopped (or interrupted), resumed and then failed as
        # two rows of one round number - nocharge:<doc>:<round> and nocharge:<doc>:<round>:failed - each with its own
        # billing.not_charged event and its ending in the row's reason (NEEDS 3's closing): each row reads its own
        # ending, on the page and in the CSV, never the round's last
        for earlier in ('interrupted', 'stopped'):
            with self.subTest(earlier=earlier):
                FakeEntry.objects.all().delete()
                account, doc = self.account(), self.document(f'Synthetic {earlier} note')
                self.fake.billable(account, doc)
                for hour, ending, key in ((1, earlier, f'nocharge:{doc.pk}:1'),
                                          (2, 'failed', f'nocharge:{doc.pk}:1:failed')):
                    self.fake.entry(account, billing.NOT_CHARGED, at=utc(2026, 11, 1, hour), encounter_id=doc.pk,
                                    round_number=1, reason=ending, idem_key=key)
                    audit.record(doc.workspace, 'billing.not_charged', encounter=doc, round=1, ended=ending)
                own = billing_api.ENDED[earlier]
                self.assertEqual([row['detail'] for row in self.page()['ledger']],
                                 ['The coding review could not finish.', own])
                text = self.owner_client.get('/api/billing/activity.csv').content.decode('utf-8')
                self.assertEqual([line.split(',')[1] for line in text.splitlines()[1:]],
                                 ['Not charged: The coding review could not finish.', f'Not charged: {own}'])
        # a row whose reason is not an ending (the fake's own rows carry none) reads its round's event, as before
        self.fake.not_charged(account, self.document('Synthetic evented note'), 3, 'stopped', at=utc(2026, 11, 1, 3))
        self.assertEqual(self.page()['ledger'][0]['detail'], 'The coding review was stopped.')

    def test_an_operators_typed_words_reach_the_practice_without_a_vendors_name(self):
        # a second guard behind the console's refusal: a note or reference written by any path is served as
        # customer.shown serves the coding review's words - an AI vendor's or model's name read as "the system"
        account = self.account()
        self.fake.entry(account, billing.BONUS, amount=800, reason='goodwill', note='Claude was slow today.',
                        at=utc(2026, 11, 1, 2))
        self.fake.entry(account, billing.PAYMENT, amount=800, paid_by=billing.CHECK, reference='FABLE 5 REF',
                        received_on=date(2026, 11, 1), at=utc(2026, 11, 1, 1))
        page = self.page()
        self.assertEqual([row['detail'] for row in page['ledger']],
                         ['A goodwill bonus. The system was slow today.', 'Check, The system REF'])
        self.assertEqual(self.hard_hits(page), [])

    def test_each_rows_balance_after_runs_down_from_the_balance_and_a_row_on_a_bill_shows_none(self):
        account = self.account()
        a, b = self.document('Synthetic note a'), self.document('Synthetic note b')
        self.fake.entry(account, billing.PAYMENT, amount=8000, at=utc(2026, 11, 1, 1), paid_by=billing.CHECK,
                        reference='CHK 1', received_on=date(2026, 11, 1))
        self.fake.charge(account, a, at=utc(2026, 11, 1, 2))
        self.fake.charge(account, b, at=utc(2026, 11, 1, 3), on_bill=True, period=date(2026, 11, 1))
        self.fake.entry(account, billing.BONUS, amount=1600, at=utc(2026, 11, 1, 4), reason='goodwill')
        ledger = self.page()['ledger']
        self.assertEqual([(row['kind'], row['amount_cents'], row['on_bill'], row['bill_period'],
                           row['balance_after_cents']) for row in ledger],
                         [('bonus', 1600, False, None, 8800), ('document_charge', -800, True, '2026-11-01', None),
                          ('document_charge', -800, False, None, 7200), ('payment', 8000, False, None, 8000)])
        self.assertEqual(self.page()['billing']['balance_cents'], 8800)

    def test_a_later_page_continues_the_balance_the_method_and_the_limits_from_its_cursor(self):
        account = self.account()
        at = iter(utc(2026, 11, 1) + timedelta(minutes=minute) for minute in range(200))
        self.fake.entry(account, billing.PAYMENT, amount=200000, at=next(at), paid_by=billing.CHECK,
                        reference='CHK 1', received_on=date(2026, 11, 1))
        for limit in (4000, 0):  # two limit rows and two method rows on the second page
            with mock.patch.object(timezone, 'now', return_value=next(at)):
                self.fake.set_credit_limit(account, limit_cents=limit, reason='payment_history', requested_by='Ann',
                                           by=None, nonce=uuid.uuid4())
        self.fake.entry(account, billing.METHOD_CHANGED, at=next(at))
        self.fake.entry(account, billing.METHOD_CHANGED, at=next(at))
        for number in range(60):
            self.fake.charge(account, self.document(f'Synthetic note {number}'), at=next(at),
                             on_bill=number % 7 == 3, period=date(2026, 11, 1) if number % 7 == 3 else None)
        with mock.patch.object(timezone, 'now', return_value=next(at)):
            self.fake.set_credit_limit(account, limit_cents=20000, reason='practice_asked', requested_by='Ann',
                                       by=None, nonce=uuid.uuid4())
        self.fake.entry(account, billing.METHOD_CHANGED, at=next(at))  # the newest: prepaid -> monthly
        FakeAccount.objects.filter(pk=account.pk).update(method=billing.MONTHLY)
        first = self.page()
        second = self.page(before=first['next'])
        self.assertIsNone(second['next'])
        rows = first['ledger'] + second['ledger']
        self.assertEqual(len(rows), 1 + 2 + 2 + 60 + 1 + 1)
        # one walk down the whole ledger, from the balance, gives every row's balance after
        balance = first['billing']['balance_cents']
        for row in rows:
            with self.subTest(row=row['id']):
                if row['on_bill']:
                    self.assertIsNone(row['balance_after_cents'])
                else:
                    self.assertEqual(row['balance_after_cents'], balance)
                    balance -= row['amount_cents']
        self.assertEqual(balance, 0)
        methods = [row['text'] for row in rows if row['kind'] == 'method_changed']
        self.assertEqual(methods, ['Pay as you go started', 'Prepaid balance started', 'Pay as you go started'])
        limits = [row['detail'] for row in rows if row['kind'] == 'credit_limit_changed']
        self.assertEqual(limits, ['The new limit is $200.00', 'The new limit is $0.00', 'The new limit is $40.00'])
        self.assertEqual([record.filters for record in self.billing_reads()],
                         [{'before': None}, {'before': first['next']}])

    def test_a_cursor_that_is_not_the_ledgers_is_refused_before_anything_is_read(self):
        self.account()
        self.fake.calls.clear()
        good = paging.cursor_of(utc(2026, 11, 1), 7)
        for query in ({'before': 'not-a-cursor'}, {'before': good.replace('~7', '~07')}, {'before': [good, good]},
                      {'before': paging.cursor_of(utc(2026, 11, 1), uuid.uuid4())}):
            with self.subTest(query=query):
                response = self.owner_client.get('/api/billing', query)
                self.assertEqual((response.status_code, response.json()),
                                 (400, {'error': billing_api.CURSOR_UNREADABLE, 'details': {}}))
        self.assertEqual((self.fake.calls, self.billing_reads()), ([], []))

    def test_a_destroyed_document_shows_no_title_and_another_practices_document_is_never_named(self):
        account = self.account()
        gone = self.document('Synthetic destroyed note')
        models.Encounter.objects.filter(pk=gone.pk).update(destroyed_at=timezone.now(), title='')
        foreign = self.document('Synthetic other practice note', workspace=self.other_ws)
        self.fake.charge(account, gone, at=utc(2026, 11, 1, 1))
        self.fake.entry(account, billing.DOCUMENT_CHARGE, amount=-800, at=utc(2026, 11, 1, 2),
                        encounter_id=foreign.pk)
        response = self.owner_client.get('/api/billing')
        page = response.json()
        self.assertEqual([row['document'] for row in page['ledger']],
                         [None, {'id': None, 'title': 'A destroyed document'}])
        self.assertNotIn(b'other practice', response.content)
        self.assertEqual(self.billing_reads()[0].encounter_ids, [])

    def test_a_limit_row_gets_no_detail_while_its_events_do_not_line_up(self):
        account = self.account()
        self.fake.set_credit_limit(account, limit_cents=4000, reason='practice_asked', requested_by='Ann', by=None,
                                   nonce=uuid.uuid4())
        audit.record(self.ws, 'billing.credit_limit_changed', from_cents=None, to_cents=999999, reason='closing',
                     requested_by='Ann')  # an event with no row of its own
        self.assertEqual([row['detail'] for row in self.page()['ledger']], [None])

    def test_a_read_that_cannot_be_recorded_answers_503_and_shows_nothing(self):
        account = self.account()
        self.fake.charge(account, self.document('Synthetic secret title'))
        with mock.patch.object(read_audit, 'record', side_effect=read_audit.NotRecorded(read_audit.NOT_RECORDED)):
            response = self.owner_client.get('/api/billing')
        self.assertEqual((response.status_code, response.json()),
                         (503, {'error': read_audit.NOT_RECORDED, 'details': {}}))
        self.assertNotIn(b'secret', response.content)

    def test_a_member_reads_only_the_practice_of_their_own_active_membership(self):
        account = self.account()
        self.fake.charge(account, self.document('Synthetic practice x note'))
        page = self.page(self.client_for(self.outsider))
        self.assertEqual((page['workspace'], page['ledger']), (str(self.other_ws.pk), []))
        for user in (self.reviewer, self.viewer, self.agent):  # every member of the practice reads it
            with self.subTest(user=user.username):
                self.assertEqual(len(self.page(self.client_for(user))['ledger']), 1)
        models.Membership.objects.filter(user=self.viewer).update(active=False)
        self.assertEqual(self.client_for(self.viewer).get('/api/billing').status_code, 404)

    def test_billing_events_never_reach_a_documents_history(self):
        enc = self.done()
        membership = models.Membership.objects.get(user=self.reviewer, workspace=self.ws)
        before = customer.encounter_json(enc, membership, user=self.reviewer)['activity']
        account = self.account()
        self.fake.charge(account, enc)
        self.fake.not_charged(account, enc, 2, 'failed')
        audit.record(self.ws, 'billing.document_refunded', encounter=enc, amount_cents=800, reason='review_failed',
                     on_bill=False, refund_of='1', requested_by='Grace')
        self.assertEqual(models.AuditEvent.objects.filter(encounter=enc, event__startswith='billing.').count(), 3)
        self.assertEqual(customer.encounter_json(enc, membership, user=self.reviewer)['activity'], before)


class FundsRequestTests(BillingCase):
    URL = '/api/billing/funds-request'

    def ask(self, client=None, **body):
        body.setdefault('amount_cents', 8000)
        body.setdefault('client_key', str(uuid.uuid4()))
        return self.post(client or self.owner_client, self.URL, body)

    def test_an_owner_asks_once_and_the_same_attempt_answers_its_request_again(self):
        key = str(uuid.uuid4())
        made = self.ask(client_key=key)
        self.assertEqual(made.status_code, 201, made.content)
        body = made.json()
        self.assertEqual(self.sc.shape_problems(body, self.sc.CONTRACT['billing_funds_request']), [])
        self.assertEqual(body['message'], 'CPT Studio received your request for $80.00. It will send your practice '
                                          'the payment details.')
        again = self.ask(client_key=key, amount_cents=16000)
        self.assertEqual((again.status_code, again.json()), (200, body))
        again = self.ask(client_key=key, amount_cents=7)  # the same attempt is its request, whatever amount it repeats
        self.assertEqual((again.status_code, again.json()), (200, body))
        self.assertEqual(FakeRequest.objects.count(), 1)
        self.assertEqual(FakeEntry.objects.filter(kind=billing.FUNDS_REQUESTED).count(), 1)
        self.assertEqual(models.AuditEvent.objects.filter(event='billing.funds_requested').count(), 1)
        self.assertEqual(body['funds_request']['by'], self.owner.label())
        self.assertEqual([call[0] for call in self.fake.calls].count('request_funds'), 1)
        self.assertEqual(self.hard_hits(body), [])

    def test_only_an_owner_may_ask_and_another_role_changes_nothing(self):
        for user in (self.reviewer, self.viewer, self.agent):
            with self.subTest(user=user.username):
                response = self.ask(self.client_for(user))
                self.assertEqual((response.status_code, response.json()),
                                 (403, {'error': billing_api.OWNERS_FUNDS, 'details': {}}))
        self.assertEqual((FakeRequest.objects.count(), self.fake.calls), (0, []))

    def test_an_amount_outside_the_rule_is_refused_with_the_contracts_sentence(self):
        for amount in (0, 7, 799, 801, 800 * 251, -800, '8000', 8000.0, True, None, [8000]):
            with self.subTest(amount=amount):
                response = self.ask(amount_cents=amount)
                self.assertEqual((response.status_code, response.json()),
                                 (400, {'error': billing_api.amount_rule(), 'details': {}}))
        # lane BS refuses them itself, before lane BC is asked (lane BC's own rule is a second guard): no call of lane
        # BC's at all, so a refused request makes no account either (round 1, BS-r1-1-5)
        self.assertEqual((self.fake.calls, FakeAccount.objects.count()), ([], 0))
        for amount in (800, 200000):  # the bounds themselves are admitted
            with self.subTest(amount=amount):
                self.assertEqual(self.ask(amount_cents=amount).status_code, 201)

    def test_the_key_must_be_a_uuid_and_the_body_json(self):
        for key in ('', 'not-a-key', None, 7, str(uuid.uuid4())[:-1]):
            with self.subTest(key=key):
                self.assertEqual(self.ask(client_key=key).json(), {'error': billing_api.FUNDS_KEY, 'details': {}})
        response = self.owner_client.post(self.URL, {'amount_cents': 8000})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(FakeRequest.objects.count(), 0)

    def test_a_monthly_account_a_closed_practice_and_another_practices_attempt_are_refused(self):
        account = self.account()
        FakeAccount.objects.filter(pk=account.pk).update(method=billing.MONTHLY)
        self.assertEqual(self.ask().json(), {'error': billing_api.FUNDS_MONTHLY, 'details': {}})
        FakeAccount.objects.filter(pk=account.pk).update(method=billing.PREPAID)
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        response = self.ask()
        self.assertEqual((response.status_code, response.json()), (409, {'error': billing_api.CLOSED, 'details': {}}))
        # an owner of two practices: an attempt's key asked in one is never answered in the other
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=None)
        key = str(uuid.uuid4())
        self.assertEqual(self.ask(client_key=key).status_code, 201)
        models.Membership.objects.filter(user=self.owner, workspace=self.ws).update(active=False)
        models.Membership.objects.create(user=self.owner, workspace=self.other_ws, role=OWNER)
        response = self.ask(client_key=key)
        self.assertEqual((response.status_code, response.json()),
                         (409, {'error': billing_api.FUNDS_OTHER_PRACTICE, 'details': {}}))
        self.assertEqual(FakeRequest.objects.count(), 1)


class MethodTests(BillingCase):
    URL = '/api/billing/method'

    def test_an_owner_switches_and_reads_the_block_as_it_now_stands(self):
        response = self.post(self.owner_client, self.URL, {'method': billing.MONTHLY})
        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(self.sc.shape_problems(body, self.sc.CONTRACT['billing_method']), [])
        self.assertEqual((body['billing']['method'], body['message']),
                         (billing.MONTHLY, 'Your method is now pay as you go.'))
        changes = [call for call in self.fake.calls if call[0] == 'change_method']
        self.assertEqual(changes, [('change_method', self.account().pk, billing.MONTHLY, self.owner.pk, '')])
        again = self.post(self.owner_client, self.URL, {'method': billing.MONTHLY})
        self.assertEqual((again.status_code, again.json()), (409, {'error': billing_api.METHOD_SAME, 'details': {}}))
        back = self.post(self.owner_client, self.URL, {'method': billing.PREPAID}).json()
        self.assertEqual(back['message'], 'Your method is now a prepaid balance.')
        self.assertEqual(FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).count(), 2)

    def test_another_role_an_unknown_method_and_a_closed_practice_are_refused(self):
        for user in (self.reviewer, self.viewer, self.agent):
            with self.subTest(user=user.username):
                response = self.post(self.client_for(user), self.URL, {'method': billing.MONTHLY})
                self.assertEqual((response.status_code, response.json()),
                                 (403, {'error': billing_api.OWNERS_METHOD, 'details': {}}))
        for wanted in ('payg', 'MONTHLY', '', None, 1, ['monthly']):
            with self.subTest(wanted=wanted):
                response = self.post(self.owner_client, self.URL, {'method': wanted})
                self.assertEqual((response.status_code, response.json()),
                                 (400, {'error': billing_api.METHOD_UNKNOWN, 'details': {}}))
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        response = self.post(self.owner_client, self.URL, {'method': billing.MONTHLY})
        self.assertEqual((response.status_code, response.json()), (409, {'error': billing_api.CLOSED, 'details': {}}))
        self.assertEqual(FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).count(), 0)

    def held(self):
        """The owner's switch to pay as you go, refused as held, having written nothing and asked lane BC nothing."""
        refused = self.post(self.owner_client, self.URL, {'method': billing.MONTHLY})
        self.assertEqual((refused.status_code, refused.json()), (409, {'error': billing_api.METHOD_HELD, 'details': {}}))
        self.assertEqual([call for call in self.fake.calls if call[0] == 'change_method'], [])
        self.assertEqual(FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).count(), 0)

    def test_an_owner_cannot_switch_to_pay_as_you_go_while_uploads_are_paused(self):
        # round 2, BS-r2-0-0 (R4-3): uploads paused because what is available cannot pay for one more document start
        # again when CPT Studio records a payment or raises the limit - an operator's act, with the key - and no credit
        # limit applies to pay as you go (CONTRACT P2), so an owner's switch would end the pause alone: refused while the
        # practice cannot upload, writing nothing; once a payment is recorded the switch is the owner's again
        account = self.account()
        for number in range(2):  # two documents charged, nothing paid: the $16.00 of credit its tier gives is used up
            self.fake.charge(account, r.f.encounter(self.ws, self.reviewer, title=f'Synthetic note {number}'))
        block = self.owner_client.get('/api/session').json()['billing']
        self.assertEqual((block['balance_cents'], block['available_cents'], block['paused'], block['can_upload']),
                         (-1600, 0, billing.NO_FUNDS, False))
        self.held()
        block = self.owner_client.get('/api/session').json()['billing']
        self.assertEqual((block['method'], block['paused'], block['can_upload']), (billing.PREPAID, billing.NO_FUNDS, False))
        # paused for an unpaid bill, the switch is held too: lane BC's figures read an overdue bill before the funds,
        # so a funds pause beneath it would otherwise end with the bill's payment
        with mock.patch.object(billing, 'figures', return_value=figures(state=billing.PAUSED,
                                                                        paused=billing.BILL_OVERDUE)):
            self.held()
        self.fake.entry(account, billing.PAYMENT, amount=4000, paid_by=billing.CHECK, reference='CHK 1001',
                        received_on=date(2026, 11, 30))  # a payment recorded: uploads start again
        self.assertTrue(self.owner_client.get('/api/session').json()['billing']['can_upload'])
        switched = self.post(self.owner_client, self.URL, {'method': billing.MONTHLY})
        self.assertEqual((switched.status_code, switched.json()['billing']['method']), (200, billing.MONTHLY))

    def test_an_owner_cannot_switch_to_pay_as_you_go_while_cpt_studios_own_limit_is_set(self):
        # round 2, BS-r2-0-0 (R4-3: an operator may set a practice's own limit, to $0 even, with a reason): a limit CPT
        # Studio set is held against the owner's switch to pay as you go, paused or not - with $40.00 of balance the
        # practice still uploads - until CPT Studio puts it back to the limit its payments give
        account = self.account()
        self.fake.entry(account, billing.BONUS, amount=4000, reason='goodwill')
        self.fake.set_credit_limit(account, limit_cents=0, reason='late_payments', requested_by='Ticket 4411', by=None,
                                   nonce=uuid.uuid4())
        block = self.owner_client.get('/api/session').json()['billing']
        self.assertEqual((block['paused'], block['can_upload'], block['credit_limit_cents']), (None, True, 0))
        self.held()
        self.fake.set_credit_limit(account, limit_cents=None, reason='payment_history', requested_by='Ticket 4412',
                                   by=None, nonce=uuid.uuid4())
        self.assertEqual(self.post(self.owner_client, self.URL, {'method': billing.MONTHLY}).status_code, 200)
        # the switch back to a prepaid balance is never held
        self.fake.set_credit_limit(account, limit_cents=0, reason='late_payments', requested_by='Ticket 4413', by=None,
                                   nonce=uuid.uuid4())
        back = self.post(self.owner_client, self.URL, {'method': billing.PREPAID})
        self.assertEqual((back.status_code, back.json()['billing']['method']), (200, billing.PREPAID))
        # a closed practice is refused as closed - CPT Studio cannot change its account either - never as held
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        response = self.post(self.owner_client, self.URL, {'method': billing.MONTHLY})
        self.assertEqual((response.status_code, response.json()), (409, {'error': billing_api.CLOSED, 'details': {}}))

    @override_settings(BILLING=billing.RECORD)
    def test_under_record_nothing_is_paused_so_only_cpt_studios_own_limit_holds_the_switch(self):
        # under record every upload is admitted (the block's can_upload), so there is no pause for the switch to end;
        # a limit CPT Studio set is still its own, and holds
        account = self.account()
        for number in range(2):
            self.fake.charge(account, r.f.encounter(self.ws, self.reviewer, title=f'Synthetic note {number}'))
        block = self.owner_client.get('/api/session').json()['billing']
        self.assertEqual((block['paused'], block['can_upload']), (billing.NO_FUNDS, True))
        self.fake.set_credit_limit(account, limit_cents=0, reason='late_payments', requested_by='Ticket 4411', by=None,
                                   nonce=uuid.uuid4())
        self.held()
        self.fake.set_credit_limit(account, limit_cents=None, reason='payment_history', requested_by='Ticket 4412',
                                   by=None, nonce=uuid.uuid4())
        self.assertEqual(self.post(self.owner_client, self.URL, {'method': billing.MONTHLY}).status_code, 200)

    def test_a_practice_that_already_pays_as_it_goes_is_told_so_never_that_its_switch_is_held(self):
        # round 3, BS-r3-1-0 and BS-r3-2-1 (J5: 409 for the method in force): the hold is for a switch to pay as you go
        # from a prepaid balance. A practice that already pays as it goes - a page drawn before the switch, a second
        # tab - is answered with its method in force whatever CPT Studio's limit or its pause, never told to ask CPT
        # Studio for a change it does not need; nothing is written either way
        account = self.account()

        def same():
            rows = FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).count()
            refused = self.post(self.owner_client, self.URL, {'method': billing.MONTHLY})
            self.assertEqual((refused.status_code, refused.json()), (409, {'error': billing_api.METHOD_SAME,
                                                                           'details': {}}))
            self.assertEqual(FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).count(), rows)
        self.fake.set_credit_limit(account, limit_cents=0, reason='late_payments', requested_by='Ticket 4411', by=None,
                                   nonce=uuid.uuid4())
        self.held()  # the control: prepaid with CPT Studio's own limit, the switch is held
        self.fake.change_method(account, method=billing.MONTHLY, by=None, requested_by='Grace Mbeki, by phone')
        with self.subTest('CPT Studio set its limit, then switched the practice at an owner\'s request'):
            same()
        with self.subTest('the same under record'), override_settings(BILLING=billing.RECORD):
            same()
        self.fake.set_credit_limit(account, limit_cents=None, reason='payment_history', requested_by='Ticket 4412',
                                   by=None, nonce=uuid.uuid4())
        with self.subTest('paused for a bill unpaid past its pause day, under enforce'), mock.patch.object(
                billing, 'figures', return_value=figures(method=billing.MONTHLY, state=billing.PAUSED,
                                                         paused=billing.BILL_OVERDUE, available_cents=None,
                                                         documents_left=None)):
            same()
        self.assertEqual(self.post(self.owner_client, self.URL, {'method': billing.PREPAID}).status_code, 200)
        self.assertEqual(self.post(self.owner_client, self.URL, {'method': billing.MONTHLY}).status_code, 200)
        self.fake.set_credit_limit(account, limit_cents=4000, reason='practice_asked', requested_by='Ticket 4413',
                                   by=None, nonce=uuid.uuid4())
        with self.subTest('the owner switched, then CPT Studio set its limit'):
            same()
        self.assertEqual(FakeAccount.objects.get(pk=account.pk).method, billing.MONTHLY)


HOLD = 1.5  # seconds a read is held inside its first ledger page: what a long ledger costs
COUPLING = 4.0  # the longest a held read waits for a writer's commit before it reads its page (a locked read: always)


class ReadLockTests(ConcurrentCase):
    """Round 1, BS-r1-0-2: a member's read of the account - a viewer's download of the whole ledger above all - takes
    no row lock, so no writer waits for it (an upload's check, the worker's settle, a restart and an operator's act each
    take the account's lock first), and the page it serves is still one moment's: one REPEATABLE READ snapshot."""

    def setUp(self):
        super().setUp()
        self.account = self.fake.account_for(self.ws, create=True)
        at = iter(utc(2026, 11, 1) + timedelta(minutes=minute) for minute in range(100))
        self.fake.entry(self.account, billing.PAYMENT, amount=80000, at=next(at), paid_by=billing.CHECK,
                        reference='CHK 1', received_on=date(2026, 11, 1))
        for _ in range(30):
            self.fake.entry(self.account, billing.DOCUMENT_CHARGE, amount=-800, at=next(at))

    def held(self, url, writer, *, before_the_page=False):
        """The viewer's GET of ``url`` in a thread of its own, held inside its first ledger page - after reading it
        (HOLD s), or ``before_the_page`` until ``writer`` has committed (at most COUPLING s) - while ``writer()`` runs
        on the test's own connection. Returns the read's answer and the moments that order the two."""
        inside, committed, marks, page = threading.Event(), threading.Event(), {}, billing.ledger_page

        def held_page(account, *, before=None, limit=billing.LEDGER_PAGE, titles=True):
            first = threading.current_thread().name == 'reader' and not inside.is_set()
            if first and before_the_page:
                inside.set()
                marks['saw_the_commit'] = committed.wait(COUPLING)
            rows = page(account, before=before, limit=limit, titles=titles)
            if first and not before_the_page:
                inside.set()
                time.sleep(HOLD)
                marks['read_left_the_page'] = time.monotonic()
            return rows

        def read():
            try:
                marks['answer'] = self.client_for(self.viewer).get(url)
            finally:
                connection.close()  # this thread's connection only
        with mock.patch.object(billing, 'ledger_page', held_page):
            reader = threading.Thread(target=read, name='reader')
            reader.start()
            self.assertTrue(inside.wait(30), 'the read never reached its ledger page')
            started = time.monotonic()
            try:
                marks['writer'] = writer()
            finally:
                marks['writer_waited'] = time.monotonic() - started
                marks['writer_done'] = time.monotonic()
                committed.set()
            reader.join(60)
            self.assertFalse(reader.is_alive())
        return marks

    def lock_the_account(self, *, nowait):
        def writer():
            try:
                with transaction.atomic():  # every writer's first statement: lane BC's _locked, check_upload, settle
                    FakeAccount.objects.select_for_update(nowait=nowait).get(pk=self.account.pk)
                return 'locked'
            except DatabaseError:
                return 'refused'
        return writer

    def test_a_viewers_download_of_the_whole_ledger_makes_no_writer_wait(self):
        marks = self.held('/api/billing/activity.csv', self.lock_the_account(nowait=True))
        self.assertEqual(marks['answer'].status_code, 200)
        self.assertEqual(marks['writer'], 'locked')  # FOR UPDATE NOWAIT: the account's row is free
        self.assertLess(marks['writer_done'], marks['read_left_the_page'])  # while the read was still inside

    def test_a_writer_waiting_for_the_lock_is_not_kept_waiting_by_a_viewers_billing_page(self):
        marks = self.held('/api/billing', self.lock_the_account(nowait=False))
        self.assertEqual((marks['answer'].status_code, marks['writer']), (200, 'locked'))
        self.assertLess(marks['writer_waited'], 0.5)
        self.assertLess(marks['writer_done'], marks['read_left_the_page'])

    def test_a_page_read_while_an_operators_bonus_commits_is_one_moments(self):
        # the lock the read no longer takes was buying exactness: with neither the lock nor the snapshot, the page
        # would list the bonus with balances counted from figures read before it (every row off by its amount)
        def bonus():
            return self.fake.give_bonus(self.account, amount_cents=800, reason='goodwill', note='',
                                        requested_by='Synthetic', by=self.owner, nonce=uuid.uuid4())
        marks = self.held('/api/billing', bonus, before_the_page=True)
        page = marks['answer'].json()
        truth, running = {}, 0
        for row in FakeEntry.objects.filter(account=self.account).order_by('created_at', 'id'):
            running += 0 if row.on_bill else row.amount_cents
            truth[str(row.pk)] = running
        self.assertEqual([(row['id'], row['balance_after_cents']) for row in page['ledger']],
                         [(row['id'], truth[row['id']]) for row in page['ledger']])
        self.assertEqual(page['ledger'][0]['balance_after_cents'], page['billing']['balance_cents'])
        self.assertEqual(len(page['ledger']), 31)  # the page is the moment its figures were read: the bonus is newer


BARRIER = 2.0  # seconds a POST waits at the writer's door for the other one before it goes on alone


class FundsRequestRaceTests(ConcurrentCase):
    """Round 1, BS-r1-1-2 (CONTRACT J4: "the same client_key again answers the same request (200)"): two POSTs of one
    attempt - a double send, or a retry while the first is in flight - each from its own connection, give one request,
    answered 201 to one POST and 200 to the other."""
    URL = '/api/billing/funds-request'

    def setUp(self):
        super().setUp()
        self.fake.account_for(self.ws, create=True)  # a prepaid account, as the first billing read makes it

    def race(self, interleaving):
        """``held``: the first POST is held inside lane BC's writer - its lock taken, its row written, not committed -
        while the second runs; ``looked``: both POSTs pass the view's first look before either writes (a door at the
        writer, given up after BARRIER s when the other POST is held before it)."""
        body = json.dumps({'amount_cents': 8000, 'client_key': str(uuid.uuid4())})
        clients = {name: self.client_for(self.owner) for name in ('first', 'second')}
        inside, door = threading.Event(), threading.Barrier(2)
        record, request_funds = audit.record, billing.request_funds

        def held_record(workspace, event, *args, **kwargs):
            if (interleaving == 'held' and event == 'billing.funds_requested'
                    and threading.current_thread().name == 'first'):
                inside.set()
                time.sleep(HOLD)
            return record(workspace, event, *args, **kwargs)

        def at_the_writer(account, **given):
            if interleaving == 'looked':
                try:
                    door.wait(BARRIER)
                except threading.BrokenBarrierError:
                    pass  # the other POST did not reach the writer meanwhile: it waited for this one's commit
            return request_funds(account, **given)

        def send(name):
            def post():
                if name == 'second' and interleaving == 'held' and not inside.wait(30):
                    raise AssertionError('the first POST never reached the writer')
                return clients[name].post(self.URL, data=body, content_type='application/json')
            return name, post
        with mock.patch.object(audit, 'record', side_effect=held_record), \
                mock.patch.object(billing, 'request_funds', side_effect=at_the_writer):
            answers = self.in_threads(send('first'), send('second'))
        return answers['first'], answers['second']

    def check(self, interleaving):
        first, second = self.race(interleaving)
        self.assertEqual(sorted((first.status_code, second.status_code)), [200, 201], (first.content, second.content))
        self.assertEqual(first.json(), second.json())  # the same request, the same message
        self.assertEqual(FakeRequest.objects.count(), 1)
        self.assertEqual(FakeEntry.objects.filter(kind=billing.FUNDS_REQUESTED).count(), 1)
        self.assertEqual(models.AuditEvent.objects.filter(event='billing.funds_requested').count(), 1)

    def test_a_second_post_while_the_first_is_inside_the_writer_answers_its_request_200(self):
        self.check('held')

    def test_two_posts_past_the_first_look_together_answer_201_and_200(self):
        self.check('looked')


class MethodLockTests(ConcurrentCase):
    """Round 2, BS-r2-0-0: an owner's switch is judged and made under the account's lock - the lock every writer of
    lane BC's takes first (a charge's settle, an upload's check, an operator's act) - so nothing lands between the
    check that the practice may switch to pay as you go and the switch."""
    URL = '/api/billing/method'

    def test_the_switch_is_judged_and_made_under_the_accounts_lock(self):
        account = self.fake.account_for(self.ws, create=True)
        inside, tried, figures_of = threading.Event(), threading.Event(), billing.figures

        def judged(account, **kwargs):  # the guard's read of the figures, held until the other connection has tried
            answer = figures_of(account, **kwargs)
            if threading.current_thread().name == 'owner' and not inside.is_set():
                inside.set()
                tried.wait(30)
            return answer

        def owner():
            return self.client_for(self.owner).post(self.URL, data=json.dumps({'method': billing.MONTHLY}),
                                                    content_type='application/json')

        def writer():  # what a writer's first statement does (lane BC's _locked): the account's row, at once
            try:
                if not inside.wait(30):
                    raise AssertionError('the switch never reached its check')
                with transaction.atomic():
                    FakeAccount.objects.select_for_update(nowait=True).get(pk=account.pk)
                return 'locked'
            except DatabaseError:
                return 'refused'
            finally:
                tried.set()
        with mock.patch.object(billing, 'figures', side_effect=judged):
            answers = self.in_threads(('owner', owner), ('writer', writer))
        self.assertEqual(answers['writer'], 'refused')  # the owner's transaction held the account's row
        self.assertEqual((answers['owner'].status_code, answers['owner'].json()['billing']['method']),
                         (200, billing.MONTHLY))
        self.assertEqual(FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).count(), 1)


class OwnerRaceTests(ConcurrentCase):
    """Round 3, BS-r3-0-0 (A16, A17; R4-6.7: only a practice's owners act on its money): an owner's act waits for the
    account's lock - held by a writer, as an upload's check holds it until the upload commits - while the owner loses the
    practice and that commits: another owner turns their access off, CPT Studio makes them a viewer, or CPT Studio
    switches their account off. The act is judged again once it holds the lock, as studio.api's _set_member_access
    judges its owner: 403 with nothing written and lane BC never asked, never the act of someone no longer an owner."""
    ACTS = {'method': ('/api/billing/method', billing_api.OWNERS_METHOD),
            'funds': ('/api/billing/funds-request', billing_api.OWNERS_FUNDS)}

    def setUp(self):
        super().setUp()
        self.other_owner = r.f.member(self.ws, role=OWNER)
        self.account = self.fake.account_for(self.ws, create=True)  # prepaid, as the first billing read makes it
        self.mine = models.Membership.objects.get(user=self.owner, workspace=self.ws)

    def waiting_for_the_account(self) -> list:
        """The statements of this test database's other connections that wait for the account's row lock."""
        with connection.cursor() as cursor:
            cursor.execute("SELECT query FROM pg_stat_activity WHERE datname = current_database() "
                           "AND wait_event_type = 'Lock' AND pid <> pg_backend_pid()")
            return [query for (query,) in cursor.fetchall()
                    if FakeAccount._meta.db_table in query and 'FOR UPDATE' in query]

    def turned_off(self):
        """Another owner turns the owner's access to the practice off (studio.api's member access act)."""
        response = self.client_for(self.other_owner).post(f'/api/members/{self.owner.pk}/access',
                                                          data=json.dumps({'active': False}),
                                                          content_type='application/json')
        self.assertEqual(response.status_code, 200, response.content)

    def made_a_viewer(self):
        """What the console's change of role commits: the membership's role, in its own transaction."""
        self.assertEqual(models.Membership.objects.filter(pk=self.mine.pk).update(role=models.Membership.VIEWER), 1)

    def switched_off(self):
        """What the console's access off everywhere commits: the account's is_active."""
        self.assertEqual(models.User.objects.filter(pk=self.owner.pk).update(is_active=False), 1)

    def race(self, act, demote):
        """The owner's ``act`` sent while another connection holds the account's row lock; once the act is seen waiting
        for it, ``demote`` (None: nothing) runs and commits; once the act is seen still waiting, the lock is released.
        The act's answer."""
        url, _refusal = self.ACTS[act]
        body = ({'method': billing.MONTHLY} if act == 'method'
                else {'amount_cents': 8000, 'client_key': str(uuid.uuid4())})
        client, held, release, answers = self.client_for(self.owner), threading.Event(), threading.Event(), {}

        def hold():
            with transaction.atomic():  # every writer's first statement (lane BC's _locked, check_upload, settle)
                FakeAccount.objects.select_for_update().get(pk=self.account.pk)
                held.set()
                release.wait(30)

        def send():
            return client.post(url, data=json.dumps(body), content_type='application/json')

        def started(name, function):
            def run():
                try:
                    answers[name] = function()
                except BaseException as exc:  # re-raised in the test's own thread below
                    answers[name] = exc
                finally:
                    connection.close()  # this thread's connection only
            thread = threading.Thread(target=run, name=name)
            thread.start()
            return thread
        threads = [started('holder', hold)]
        try:
            self.assertTrue(held.wait(10), "the holder never took the account's lock")
            threads.append(started('act', send))
            deadline = time.monotonic() + 15
            while not self.waiting_for_the_account() and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(self.waiting_for_the_account(), "the act never waited for the account's lock")
            if demote is not None:
                demote()
                self.assertTrue(self.waiting_for_the_account(), "the act stopped waiting before the lock's release")
        finally:
            release.set()
            for thread in threads:
                thread.join(30)
        self.assertFalse(any(thread.is_alive() for thread in threads), 'a thread did not finish')
        for name in ('holder', 'act'):
            if isinstance(answers.get(name), BaseException):
                raise answers[name]
        return answers['act']

    def refused(self, act, demote):
        answer = self.race(act, demote)
        self.assertEqual((answer.status_code, answer.json()), (403, {'error': self.ACTS[act][1], 'details': {}}))
        self.assertEqual(FakeEntry.objects.filter(kind__in=(billing.METHOD_CHANGED, billing.FUNDS_REQUESTED)).count(),
                         0)
        self.assertEqual((FakeRequest.objects.count(), FakeAccount.objects.get(pk=self.account.pk).method),
                         (0, billing.PREPAID))
        self.assertEqual([call for call in self.fake.calls if call[0] in ('change_method', 'request_funds')], [])
        self.assertFalse(models.AuditEvent.objects.filter(
            event__in=('billing.method_changed', 'billing.funds_requested')).exists())

    def test_a_switch_waiting_for_the_lock_is_refused_once_another_owner_turned_its_owner_off(self):
        self.refused('method', self.turned_off)

    def test_a_switch_waiting_for_the_lock_is_refused_once_its_owner_was_made_a_viewer(self):
        self.refused('method', self.made_a_viewer)

    def test_a_switch_waiting_for_the_lock_is_refused_once_its_owners_account_was_switched_off(self):
        self.refused('method', self.switched_off)

    def test_a_request_to_add_funds_waiting_for_the_lock_is_refused_once_another_owner_turned_its_owner_off(self):
        self.refused('funds', self.turned_off)

    def test_a_request_to_add_funds_waiting_for_the_lock_is_refused_once_its_owner_was_made_a_viewer(self):
        self.refused('funds', self.made_a_viewer)

    def test_a_request_to_add_funds_waiting_for_the_lock_is_refused_once_its_owners_account_was_switched_off(self):
        self.refused('funds', self.switched_off)

    def test_an_act_that_waits_for_the_lock_by_an_owner_who_stays_one_is_made(self):
        # the control: the same waits with no demotion - the request (on the prepaid account), then the switch
        asked = self.race('funds', None)
        self.assertEqual(asked.status_code, 201, asked.content)
        switched = self.race('method', None)
        self.assertEqual((switched.status_code, switched.json()['billing']['method'],
                          switched.json()['billing']['can_act']), (200, billing.MONTHLY, True))
        self.assertEqual((FakeRequest.objects.count(), FakeEntry.objects.filter(kind=billing.METHOD_CHANGED).count()),
                         (1, 1))
