"""The lead's ruling on a departed doctor's signed note (D584; laneINT2/MERGE-TEMPLATES.md): a signed dictated note whose
doctor is no longer an active member who may dictate is still handed off to coding, under the practice's longest-standing
active owner as the requester, the original signer recorded beside it, charged like any upload under the same billing
rules (a paused practice waits; billing never blocks the signature); if the practice has no active owner the note waits
with a plain line on the console.

Before the ruling (the review repair's SV-1, df168845a) such a note waited outside the dictation loop's pass, uncoded,
until its doctor could dictate again. Lane R's waiting pass is real here (dictation.handoff.hand_off_waiting), with
studio.intake, studio.jobs and studio.billing behind it; the notes are tests.dictation_support's signed chains. Synthetic
data only: no vendor or AI call."""
from __future__ import annotations

import logging
import uuid
from datetime import timedelta

from django.db import transaction
from django.test import TestCase, override_settings
from django.utils import timezone

from dictation import access, handoff
from dictation import models as dm
from studio import billing, intake
from studio import models as house
from tests import dictation_support as ds

NO_OWNER = 'dictation.coding_no_owner'
NOTHING = {'handed_off': 0, 'waiting': 0, 'closed': 0, 'refused': 0}


def waiting(membership, *, hours=3):
    """A note ``membership``'s doctor signed ``hours`` ago whose coding waits (no document yet)."""
    signed_at = timezone.now() - timedelta(hours=hours)
    return ds.dictation(membership, state=dm.Dictation.SIGNED, now=signed_at, signed_at=signed_at)


def made(membership, *, days_ago):
    """``membership`` as if made ``days_ago`` days ago (Membership.created_at is set when the row is made)."""
    house.Membership.objects.filter(pk=membership.pk).update(created_at=timezone.now() - timedelta(days=days_ago))
    return house.Membership.objects.select_related('user').get(pk=membership.pk)


@override_settings(BILLING='off')
class DepartedDoctorTests(TestCase):

    def setUp(self):
        self.practice = ds.practice()
        self.doctor, self.member = ds.reviewer(self.practice)
        self.owner_user, self.owner = ds.owner(self.practice)
        self.owner = made(self.owner, days_ago=30)

    def depart(self, **membership):
        house.Membership.objects.filter(pk=self.member.pk).update(**(membership or {'active': False}))

    def link(self, note):
        return dm.DictationLink.objects.filter(dictation=note).select_related('revision__encounter').first()

    def lines(self, note=None):
        rows = house.AuditEvent.objects.filter(event=NO_OWNER)
        return rows.filter(data__dictation=str(note.pk)) if note is not None else rows

    def test_a_departed_doctors_note_is_handed_off_under_the_longest_standing_active_owner(self):
        note = waiting(self.member)
        signature = dm.NoteSignature.objects.get(dictation=note)
        self.depart()
        self.assertEqual(handoff.hand_off_waiting(timezone.now()), {**NOTHING, 'handed_off': 1})
        link = self.link(note)
        self.assertIsNotNone(link, 'the note is coded')
        revision, encounter = link.revision, link.revision.encounter
        self.assertEqual(revision.pasted_text, signature.text)  # N13: the coded text is the signed text
        # the requester is the owner: the document, its revision and its coding round are made under him
        self.assertEqual((encounter.created_by_id, revision.created_by_id, revision.synthetic_attested_by_id),
                         (self.owner_user.pk,) * 3)
        self.assertEqual(house.Job.objects.get(encounter=encounter).requested_by_id, self.owner_user.pk)
        # the original signer recorded beside it: the signature stays his, and the hand-off's row names both
        self.assertEqual(dm.NoteSignature.objects.get(dictation=note).signed_by_id, self.doctor.pk)
        row = house.AuditEvent.objects.get(event='dictation.handed_off', data__dictation=str(note.pk))
        self.assertEqual(row.data, {'dictation': str(note.pk), 'signature': str(signature.pk),
                                    'revision': str(revision.pk), 'waited': True,
                                    'requester': str(self.owner_user.pk), 'signer': str(self.doctor.pk)})
        self.assertEqual(handoff.hand_off_waiting(timezone.now()), NOTHING)
        self.assertFalse(self.lines().exists())

    def test_every_way_a_doctor_stops_dictating_hands_his_note_off_under_the_owner(self):
        ways = {'membership off': {'active': False}, 'a viewer now': {'role': house.Membership.VIEWER}}
        for way, change in [*ways.items(), ('account off', None)]:
            with self.subTest(way=way):
                doctor, member = ds.reviewer(self.practice)
                note = waiting(member)
                if change is None:
                    house.User.objects.filter(pk=doctor.pk).update(is_active=False)
                else:
                    house.Membership.objects.filter(pk=member.pk).update(**change)
                self.assertFalse(access.may_dictate(house.Membership.objects.select_related('user').get(pk=member.pk)))
                self.assertEqual(handoff.hand_off_waiting(timezone.now())['handed_off'], 1)
                self.assertEqual(self.link(note).revision.encounter.created_by_id, self.owner_user.pk)
        # a doctor who may still dictate is his own note's requester, as before
        note = waiting(self.member)
        self.assertEqual(handoff.hand_off_waiting(timezone.now())['handed_off'], 1)
        self.assertEqual(self.link(note).revision.encounter.created_by_id, self.doctor.pk)
        row = house.AuditEvent.objects.get(event='dictation.handed_off', data__dictation=str(note.pk))
        self.assertNotIn('requester', row.data)

    def test_the_longest_standing_active_owner_is_the_earliest_made_who_may_act(self):
        """Owners that may not act are passed over (membership off, account off, an agent's account), and among those
        that may, the earliest made - by Membership.created_at, not by id."""
        _user, off = ds.owner(self.practice)
        made(house.Membership.objects.filter(pk=off.pk).get(), days_ago=90)
        house.Membership.objects.filter(pk=off.pk).update(active=False)
        account_off, account_off_member = ds.owner(self.practice)
        made(account_off_member, days_ago=80)
        house.User.objects.filter(pk=account_off.pk).update(is_active=False)
        _agent, agent_member = ds.owner(self.practice, kind=house.User.AGENT)
        made(agent_member, days_ago=70)
        later_id_user, later_id = ds.owner(self.practice)  # made last (the highest id), dated earliest of those that act
        later_id = made(later_id, days_ago=60)
        self.assertGreater(later_id.pk, self.owner.pk)
        note = waiting(self.member)
        self.depart()
        self.assertEqual(handoff.hand_off_waiting(timezone.now())['handed_off'], 1)
        self.assertEqual(self.link(note).revision.encounter.created_by_id, later_id_user.pk)
        self.assertEqual(handoff.longest_standing_owner(self.practice.pk), later_id)

    def test_with_no_active_owner_the_note_waits_with_one_plain_line_on_the_console(self):
        house.Membership.objects.filter(pk=self.owner.pk).update(active=False)
        ds.viewer(self.practice)
        note = waiting(self.member)
        signature = dm.NoteSignature.objects.get(dictation=note)
        self.depart()
        with self.assertNoLogs('dictation.handoff', level=logging.WARNING):
            for _tick in range(3):
                self.assertEqual(handoff.hand_off_waiting(timezone.now()), NOTHING)
        self.assertIsNone(self.link(note))
        self.assertEqual(self.lines().count(), 1, 'one line, written once over three ticks')
        line = self.lines().get()
        self.assertEqual((line.workspace_id, line.actor_id, line.data),
                         (self.practice.pk, None, {'dictation': str(note.pk), 'signature': str(signature.pk)}))
        from studio import console
        self.assertEqual(console.describe(line)['what'],
                         "Dictated note's coding waits: its doctor no longer dictates and the practice has no active owner")
        # the practice has an owner again: the note is handed off under him, and no second line is written
        house.Membership.objects.filter(pk=self.owner.pk).update(active=True)
        self.assertEqual(handoff.hand_off_waiting(timezone.now()), {**NOTHING, 'handed_off': 1})
        self.assertEqual(self.link(note).revision.encounter.created_by_id, self.owner_user.pk)
        self.assertEqual(self.lines().count(), 1)
        row = house.AuditEvent.objects.get(event='dictation.handed_off', data__dictation=str(note.pk))
        self.assertEqual((row.data['requester'], row.data['signer']), (str(self.owner_user.pk), str(self.doctor.pk)))
        # ids are kept for the operator's record and never shown beside an event (studio.console.DETAIL_KEYS)
        self.assertEqual(console.describe(row), {**console.describe(row), 'what': 'Dictated note sent for coding',
                                                 'details': ''})

    def test_a_closed_practice_and_a_letter_never_get_a_line_or_a_hand_off(self):
        # a closed practice's note waits as it always did: no hand-off, owner or not, and no line
        closed = ds.practice(closed=True)
        _closed_doctor, closed_member = ds.reviewer(closed)
        ds.owner(closed)
        closed_note = waiting(closed_member)
        house.Membership.objects.filter(pk=closed_member.pk).update(active=False)
        # a departed doctor's letter is never coded (D562): no hand-off under the owner, and none waits for want of one
        letter = ds.dictation(self.member, state=dm.Dictation.SIGNED, template_id='general.letter',
                              signed_at=timezone.now() - timedelta(hours=2))
        ownerless = ds.practice()
        _ownerless_doctor, ownerless_member = ds.reviewer(ownerless)
        ownerless_letter = ds.dictation(ownerless_member, state=dm.Dictation.SIGNED, template_id='general.letter',
                                        signed_at=timezone.now() - timedelta(hours=2))
        house.Membership.objects.filter(pk__in=(self.member.pk, ownerless_member.pk)).update(active=False)
        for _tick in range(2):
            self.assertEqual(handoff.hand_off_waiting(timezone.now()), NOTHING)
        for note in (closed_note, letter, ownerless_letter):
            self.assertIsNone(self.link(note))
        self.assertFalse(self.lines().exists())

    def test_a_practice_with_more_than_a_tick_of_ownerless_notes_gets_every_line_in_turn(self):
        house.Membership.objects.filter(pk=self.owner.pk).update(active=False)
        notes = [waiting(self.member, hours=30 - n) for n in range(handoff.WAITING_BATCH + 3)]
        self.depart()
        handoff.hand_off_waiting(timezone.now())
        self.assertEqual(self.lines().count(), handoff.WAITING_BATCH)
        handoff.hand_off_waiting(timezone.now())
        self.assertEqual(sorted(line.data['dictation'] for line in self.lines()), sorted(str(n.pk) for n in notes))


@override_settings(BILLING='enforce')
class DepartedDoctorBillingTests(TestCase):
    """Charged like any upload, under the same billing rules: a paused practice's note waits; once billing admits it,
    it is handed off under the owner, with the document's billable row at the flat price."""

    def test_a_paused_practice_waits_and_the_owners_hand_off_is_charged_once_funds_return(self):
        practice = ds.practice()
        doctor, member = ds.reviewer(practice)
        owner_user, owner = ds.owner(practice)
        for n in range(2):  # the new practice's starting credit held: its uploads paused for funds
            intake.create_encounter(membership=owner, user=owner_user, title=f'Synthetic pasted note {n}',
                                    text=f'Synthetic pasted note number {n}.', client_key=uuid.uuid4())
        self.assertEqual(billing.figures(billing.account_for(practice)).paused, billing.NO_FUNDS)
        note = waiting(member)
        house.Membership.objects.filter(pk=member.pk).update(active=False)
        self.assertEqual(handoff.hand_off_waiting(timezone.now()), {**NOTHING, 'waiting': 1})
        self.assertFalse(dm.DictationLink.objects.filter(dictation=note).exists())
        billing.give_bonus(billing.account_for(practice), amount_cents=800, reason='goodwill',
                           note='Synthetic bonus.', requested_by='Synthetic Operator', by=None, nonce=uuid.uuid4())
        self.assertEqual(handoff.hand_off_waiting(timezone.now()), {**NOTHING, 'handed_off': 1})
        encounter = dm.DictationLink.objects.get(dictation=note).revision.encounter
        self.assertEqual(encounter.created_by_id, owner_user.pk)
        self.assertEqual(house.BillableDocument.objects.get(encounter=encounter).price_cents, billing.price_cents())
        self.assertEqual(dm.NoteSignature.objects.get(dictation=note).signed_by_id, doctor.pk)


@override_settings(BILLING='off')
class DepartedPartiesTests(TestCase):
    """hand_off takes the owner as requester only when told (departed=True: the waiting pass alone) and checks it."""

    def setUp(self):
        self.practice = ds.practice()
        self.doctor, self.member = ds.reviewer(self.practice)
        self.owner_user, self.owner = ds.owner(self.practice)
        self.owner = made(self.owner, days_ago=30)
        self.note = waiting(self.member)
        self.signature = dm.NoteSignature.objects.get(dictation=self.note)

    def hand_off(self, membership, *, departed):
        with transaction.atomic():
            return handoff.hand_off(dictation=self.note, signature=self.signature, text=self.signature.text,
                                    membership=membership, user=membership.user, service_date='',
                                    insurance='unknown', departed=departed)

    def assertRefused(self, reason, membership, *, departed):
        with self.assertRaises(handoff.HandOffRefused) as refused:
            self.hand_off(membership, departed=departed)
        self.assertEqual(refused.exception.reason, reason)
        self.assertFalse(dm.DictationLink.objects.filter(dictation=self.note).exists())

    def test_the_owner_is_a_requester_only_for_a_departed_doctor_and_only_the_longest_standing_one(self):
        self.assertRefused('not_the_dictating_doctor', self.owner, departed=False)  # the sign view's rule, unchanged
        self.assertRefused('doctor_may_dictate', self.owner, departed=True)  # he has not departed
        house.Membership.objects.filter(pk=self.member.pk).update(active=False)
        _colleague, colleague = ds.reviewer(self.practice)
        self.assertRefused('not_the_owner', colleague, departed=True)
        _second, second = ds.owner(self.practice)
        self.assertRefused('not_the_owner', made(second, days_ago=1), departed=True)
        revision = self.hand_off(self.owner, departed=True)
        self.assertEqual(revision.encounter.created_by_id, self.owner_user.pk)


class WaitingPassRuleTests(TestCase):
    """The pass's two SQL readers held to their Python readers over every membership shape: the doctor's
    (access.may_dictate, the one requester() reads) and the owner's (longest_standing_owner). Each shape in a practice
    of its own, so one practice's members never decide another's."""
    SHAPES = [(active, role, kind, user_active)
              for active in (True, False)
              for role in (house.Membership.OWNER, house.Membership.REVIEWER, house.Membership.VIEWER)
              for kind in (house.User.HUMAN, house.User.AGENT)
              for user_active in (True, False)]

    def shaped(self, practice, shape):
        active, role, kind, user_active = shape
        user, member = ds.reviewer(practice)
        house.Membership.objects.filter(pk=member.pk).update(active=active, role=role)
        house.User.objects.filter(pk=user.pk).update(actor_kind=kind, is_active=user_active)
        return house.Membership.objects.select_related('user').get(pk=member.pk)

    def test_the_owner_rule_in_sql_is_longest_standing_owners(self):
        able = (True, house.Membership.OWNER, house.User.HUMAN, True)
        expected, every, made_ = set(), set(), []
        for shape in self.SHAPES:
            practice = ds.practice()
            _doctor, departed = ds.reviewer(practice)
            note = waiting(departed)
            house.Membership.objects.filter(pk=departed.pk).update(active=False)
            made_.append((practice, self.shaped(practice, shape), shape))
            every.add(note.pk)
            if shape == able:
                expected.add(note.pk)
        self.assertEqual(len(self.SHAPES), 24)
        self.assertEqual(len(expected), 1, 'an active owner, a person with an active account')
        self.assertEqual(set(handoff.waiting_notes().values_list('pk', flat=True)), expected)
        # the Python reader agrees, shape by shape, and the notes without an owner are the ones that wait with a line
        for practice, other, shape in made_:
            with self.subTest(shape=shape):
                self.assertEqual(handoff.longest_standing_owner(practice.pk), other if shape == able else None)
        self.assertEqual(set(handoff.ownerless_notes().values_list('pk', flat=True)), every - expected)
