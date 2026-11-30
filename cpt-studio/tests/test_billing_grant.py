"""Release 4, lane BS (PLAN 3.5, R4-18 as the lead's R4-5 leaves it): manage.py billing_grant, the installer's ruled act
that funds named synthetic practices with one bonus each - repeatable by its grant reference (a nonce per practice),
all or nothing in one transaction with its own SecurityEvent, refused with nothing granted while billing is off or for
any argument outside its rules. Lane BC's part is played by tests.test_billing_api's FakeBilling (see that module).

Synthetic data only; nothing is sent.
"""
from __future__ import annotations

import hashlib
import io
import os
import tempfile
import uuid
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.utils import timezone

from studio import billing, models
from studio.management.commands import billing_grant
from tests.support import rounds as r
from tests.test_billing_api import BillingCase, FakeEntry

REASON = 'Release 4 install: test money for the synthetic practices (ruling R4-18 of the plan).'


class GrantTests(BillingCase):
    def setUp(self):
        super().setUp()
        self.reason_file = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8')
        self.reason_file.write(REASON)
        self.reason_file.close()
        self.addCleanup(os.unlink, self.reason_file.name)
        self.third = r.f.workspace('Synthetic third practice')

    def grant(self, *workspaces, **changes):
        options = {'amount_cents': 4000, 'bonus_reason': 'welcome', 'grant_ref': 'R4-GRANT-20261201',
                   'by': 'Jordan Rivera', 'reason_file': self.reason_file.name, 'note': 'Test money for this release.'}
        options.update(changes)
        out = io.StringIO()
        call_command('billing_grant', *[f'--workspace={workspace}' for workspace in workspaces],
                     *[f'--{name.replace("_", "-")}={value}' for name, value in options.items()], stdout=out)
        return out.getvalue()

    def events(self):
        return list(models.SecurityEvent.objects.filter(event=billing_grant.EVENT).order_by('created_at'))

    def bonuses(self):
        return list(FakeEntry.objects.filter(kind=billing.BONUS).order_by('account__workspace_id'))

    def test_each_named_practice_gets_one_bonus_and_the_act_is_recorded(self):
        out = self.grant(self.ws.pk, self.third.pk)
        rows = self.bonuses()
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual((row.amount_cents, row.reason, row.note, row.requested_by, row.actor_id, row.actor_kind),
                             (4000, 'welcome', 'Test money for this release.', 'Ruled act R4-GRANT-20261201', None,
                              'system'))
        self.assertEqual({row.account.workspace_id for row in rows}, {self.ws.pk, self.third.pk})
        self.assertEqual({row.idem_key for row in rows},
                         {f'nonce:{billing_grant.nonce_of("R4-GRANT-20261201", pk)}' for pk in (self.ws.pk, self.third.pk)})
        self.assertEqual(models.AuditEvent.objects.filter(event='billing.bonus_given').count(), 2)
        event, = self.events()
        self.assertEqual((event.actor_label, event.data), ('Jordan Rivera', {
            'grant_ref': 'R4-GRANT-20261201', 'amount_cents': 4000, 'workspaces': 2, 'granted': 2, 'already': 0,
            'reason_sha256': hashlib.sha256(REASON.encode()).hexdigest(), 'reason_chars': len(REASON)}))
        self.assertIn('a bonus of $40.00 recorded for 2 practice(s)', out)
        for private in ('test money', 'Jordan', 'Test money', REASON[:20]):
            self.assertNotIn(private, out)
        # the practice reads it as CPT Studio's bonus, with its reason and the note
        page = self.page()
        self.assertEqual((page['ledger'][0]['text'], page['ledger'][0]['detail']),
                         ('Bonus from CPT Studio', 'A welcome bonus for a new practice. Test money for this release.'))

    def test_the_same_act_again_grants_nothing_more_and_another_reference_grants_again(self):
        self.grant(self.ws.pk, self.third.pk)
        out = self.grant(self.ws.pk, self.third.pk)
        self.assertEqual(len(self.bonuses()), 2)
        self.assertIn('recorded for 0 practice(s); 2 already granted by this reference', out)
        self.assertEqual([event.data['granted'] for event in self.events()], [2, 0])
        self.grant(self.ws.pk, grant_ref='R4-GRANT-20261202')
        self.assertEqual(len(self.bonuses()), 3)

    def test_nothing_is_granted_while_billing_is_off(self):
        with override_settings(BILLING=billing.OFF), self.assertRaisesMessage(CommandError, 'Billing is off'):
            self.grant(self.ws.pk)
        self.assertEqual((self.bonuses(), self.events(), self.fake.calls), ([], [], []))

    def test_an_argument_outside_its_rules_grants_nothing(self):
        models.Workspace.objects.filter(pk=self.third.pk).update(closed_at=timezone.now())
        for changes, workspaces, words in (
                ({'amount_cents': 900}, (self.ws.pk,), '--amount-cents is one of'),
                ({'bonus_reason': 'nope'}, (self.ws.pk,), '--bonus-reason is one of'),
                ({'bonus_reason': 'uploaded_by_mistake'}, (self.ws.pk,), '--bonus-reason is one of'),
                ({'grant_ref': 'no digits here'}, (self.ws.pk,), '--grant-ref is at most 60'),
                ({'grant_ref': 'R' * 60 + '1'}, (self.ws.pk,), '--grant-ref is at most 60'),
                ({'note': 'x' * 201}, (self.ws.pk,), '--note is at most 200'),
                ({'note': 'Hidden​mark'}, (self.ws.pk,), '--note holds a character'),
                ({'note': '!!!'}, (self.ws.pk,), '--note needs a letter'),
                ({'note': 'Ten credits of test money'}, (self.ws.pk,), '--note holds a word the practice never reads'),
                ({'note': 'Claude test funds'}, (self.ws.pk,), '--note holds a word the practice never reads'),
                ({'note': 'Funds for the walk, see ticket REQ-1029384.'}, (self.ws.pk,),
                 '--note holds a word the practice never reads'),  # a hard rule of the denylist (round 1, BS-r1-2-0)
                ({}, ('not-a-workspace',), 'A --workspace is not a workspace id'),
                ({}, (uuid.uuid4(),), 'No workspace has the id'),
                ({}, (self.ws.pk, self.ws.pk), 'is named twice'),
                ({}, (self.ws.pk, self.third.pk), 'is closed'),  # all or nothing: the open one is not granted
                ({'by': 'the operator'}, (self.ws.pk,), '--by names the person'),
                ({'by': ''}, (self.ws.pk,), '--by names the person'),
                ({'reason_file': '/nonexistent/reason.txt'}, (self.ws.pk,), 'The reason file cannot be read')):
            with self.subTest(changes=changes, workspaces=workspaces), self.assertRaisesMessage(CommandError, words):
                self.grant(*workspaces, **changes)
        self.assertEqual((self.bonuses(), self.events()), ([], []))
        self.assertEqual([call for call in self.fake.calls if call[0] == 'give_bonus'], [])

    def test_a_refusal_midway_rolls_every_bonus_back(self):
        grant = self.fake.give_bonus
        calls = []

        def second_refused(account, **kwargs):
            calls.append(account.workspace_id)
            if len(calls) == 2:
                raise billing.ActRefused('closed')
            return grant(account, **kwargs)
        with mock.patch.object(billing, 'give_bonus', side_effect=second_refused), \
                self.assertRaisesMessage(CommandError, 'A bonus was refused (closed); nothing was granted.'):
            self.grant(self.ws.pk, self.third.pk)
        self.assertEqual(len(calls), 2)
        self.assertEqual((self.bonuses(), self.events()), ([], []))
        self.assertEqual(models.AuditEvent.objects.filter(event='billing.bonus_given').count(), 0)
