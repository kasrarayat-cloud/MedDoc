"""A letter is never handed off to coding or charged, on every path to the hand-off (SIGN2-1 of Dictation's refutation
round 2; laneINT2/REVIEW-REPAIR-2.md; SPEC 3.7 and 1.4, D562).

The paths, each tested here: lane N's sign view (which calls lane R's hand_off only for a coded template); the dictation
loop's waiting pass of a paused practice, once billing admits it (FAIL-1); the same pass for a departed doctor's note,
under the practice's longest-standing active owner (D584); and every later tick's retry of a waiting hand-off. Round 2
measured the hole: the waiting pass read which templates are letters from a snapshot of the signed notes, and nothing
under its lock asked again, so a letter signed while a tick ran was pasted into CPT Studio, coded and charged. Now
lane R's hand_off itself refuses a note whose signed draft's template is not coded (HandOffRefused 'not_coded'), and the
waiting pass selects by a fixed list of coded templates read from the library's ledger. Synthetic data only; no vendor
or AI call (NOTE_MODE replay)."""
from __future__ import annotations

import uuid
from datetime import timedelta
from unittest import mock

from django.db import connection, transaction
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from dictation import handoff
from dictation import models as dm
from dictation.note import replay_answers
from studio import billing, intake
from studio import models as house
from tests import dictation_support as ds
from tests import test_dictation_template_sign as template_sign

LETTER = 'general.letter'
NOTHING = {'handed_off': 0, 'waiting': 0, 'closed': 0, 'refused': 0}


def signed_letter(membership, *, hours=2):
    """A letter ``membership``'s doctor signed ``hours`` ago (the signed chain a Sign leaves: lane T's released letter)."""
    signed_at = timezone.now() - timedelta(hours=hours)
    return ds.dictation(membership, state=dm.Dictation.SIGNED, template_id=LETTER, template_version=1, now=signed_at,
                        signed_at=signed_at)


def coded_waiting(membership, *, hours=3):
    """A coded note ``membership``'s doctor signed ``hours`` ago whose coding waits (no document yet)."""
    signed_at = timezone.now() - timedelta(hours=hours)
    return ds.dictation(membership, state=dm.Dictation.SIGNED, now=signed_at, signed_at=signed_at)


class _Counts:
    """What a letter's hand-off would have left: a link, an encounter, a billable row, a handed_off row."""

    def snapshot(self, practice):
        return (house.Encounter.objects.filter(workspace=practice).count(),
                house.BillableDocument.objects.filter(encounter__workspace=practice).count())

    def assertNeverCoded(self, letter, practice, before):
        self.assertFalse(dm.DictationLink.objects.filter(dictation=letter).exists(), 'a letter was handed off to coding')
        self.assertEqual(house.AuditEvent.objects.filter(event='dictation.handed_off',
                                                         data__dictation=str(letter.pk)).count(), 0)
        self.assertEqual(self.snapshot(practice), before, 'no encounter and no billable row for the letter')


@override_settings(BILLING='record')
class LetterPathTests(_Counts, template_sign.TemplateSignTests):
    """The sign path and the waiting pass, with the letter signed by the page's own Sign through the real sign view."""

    def _letter_ready_to_sign(self):
        fixed = self.enter(LETTER)
        with mock.patch.dict(replay_answers.FIXED, {LETTER: fixed}):
            letter, template = self.replayed(LETTER)
        self.assertIs(template.goes_to_coding, False)
        detail, page, _acts = self.resolve(letter)
        self.assertTrue(page['count']['signable'])
        return letter, self.click(detail, {'action': 'sign-go'})

    def test_the_sign_path_a_letters_sign_hands_nothing_off_and_hand_off_itself_refuses_it(self):
        letter, sign = self._letter_ready_to_sign()
        before = self.snapshot(self.practice)
        self.assertEqual(self.send(sign).status_code, 200)
        self.assertNeverCoded(letter, self.practice, before)
        # lane R's hand-off itself, asked for the signed letter inside a transaction, refuses it and writes nothing
        signature = dm.NoteSignature.objects.get(dictation=letter)
        with self.assertRaises(handoff.HandOffRefused) as refused:
            with transaction.atomic():
                handoff.hand_off(dictation=letter, signature=signature, text=signature.text, membership=self.membership,
                                 user=self.user, service_date='', insurance='commercial')
        self.assertEqual(refused.exception.reason, 'not_coded')
        self.assertNeverCoded(letter, self.practice, before)
        # a second Sign of the same drawing (the page's retry) answers the signature and hands nothing off
        self.assertEqual(self.send(sign).status_code, 200)
        self.assertNeverCoded(letter, self.practice, before)

    def test_the_waiting_pass_a_letter_signed_while_the_tick_hands_off_another_practice_is_never_coded(self):
        letter, sign = self._letter_ready_to_sign()
        other = template_sign.practice('gastroenterology')
        _u, other_member = ds.reviewer(other, name_to_print='Dr Other Synthetic')
        early = coded_waiting(other_member, hours=2)
        mine = coded_waiting(self.membership, hours=1)
        before = self.snapshot(self.practice)
        real, signed = handoff._hand_off_waiting, {}

        def tick_meets_a_signature(pk):
            if pk == early.pk and not signed:  # the doctor presses Sign while the tick hands off the other note
                signed['status'] = self.send(sign).status_code
            return real(pk)

        with mock.patch.object(handoff, '_hand_off_waiting', side_effect=tick_meets_a_signature):
            counts = handoff.hand_off_waiting(timezone.now())
        self.assertEqual(signed['status'], 200)
        self.assertEqual(counts, {**NOTHING, 'handed_off': 2})
        self.assertTrue(dm.DictationLink.objects.filter(dictation__in=(early, mine)).count() == 2)
        self.assertNeverCoded(letter, self.practice, (before[0] + 1, before[1] + 1))  # the coded note's own rows only
        self.assertEqual(handoff.hand_off_waiting(timezone.now()), NOTHING)  # and at the next tick
        self.assertFalse(dm.DictationLink.objects.filter(dictation=letter).exists())

    def test_the_waiting_pass_a_letter_signed_after_the_pass_read_its_notes_is_never_coded(self):
        letter, sign = self._letter_ready_to_sign()
        before = self.snapshot(self.practice)
        real, signed = handoff.waiting_notes, {}

        def read_then_sign():
            notes = real()
            signed['status'] = self.send(sign).status_code  # the Sign commits after the pass took its notes
            return notes

        with mock.patch.object(handoff, 'waiting_notes', side_effect=read_then_sign):
            counts = handoff.hand_off_waiting(timezone.now())
        self.assertEqual(signed['status'], 200)
        self.assertEqual(counts, NOTHING)
        self.assertNeverCoded(letter, self.practice, before)


for _name in list(vars(template_sign.TemplateSignTests)):
    if _name.startswith('test_'):
        setattr(LetterPathTests, _name, None)


@override_settings(BILLING='enforce')
class PausedPracticeLetterTests(_Counts, TestCase):
    """The waiting pass of a paused practice (FAIL-1), before and after its funds return: the coded note waits and is
    handed off and charged; the letter never is, whichever path reaches it."""

    def setUp(self):
        self.practice = ds.practice()
        self.user, self.membership = ds.reviewer(self.practice)

    def test_a_letter_of_a_paused_practice_is_never_handed_off_before_or_after_funds_return(self):
        for n in range(2):
            intake.create_encounter(membership=self.membership, user=self.user, title=f'Synthetic pasted note {n}',
                                    text=f'Synthetic pasted note number {n}.', client_key=uuid.uuid4())
        self.assertEqual(billing.figures(billing.account_for(self.practice)).paused, billing.NO_FUNDS)
        coded = coded_waiting(self.membership)
        letter = signed_letter(self.membership)
        before = self.snapshot(self.practice)
        self.assertEqual(handoff.hand_off_waiting(timezone.now()), {**NOTHING, 'waiting': 1})
        billing.give_bonus(billing.account_for(self.practice), amount_cents=800, reason='goodwill',
                           note='Synthetic bonus.', requested_by='Synthetic Operator', by=None, nonce=uuid.uuid4())
        self.assertEqual(handoff.hand_off_waiting(timezone.now()), {**NOTHING, 'handed_off': 1})
        self.assertTrue(dm.DictationLink.objects.filter(dictation=coded).exists())
        self.assertNeverCoded(letter, self.practice, (before[0] + 1, before[1] + 1))
        # the pass's own per-note hand-off, reached for the letter all the same (a later tick's retry): refused under
        # its lock by lane R's hand-off, nothing written
        self.assertEqual(handoff._hand_off_waiting(letter.pk), 'refused')
        self.assertNeverCoded(letter, self.practice, (before[0] + 1, before[1] + 1))
        self.assertEqual(handoff.hand_off_waiting(timezone.now()), NOTHING)


@override_settings(BILLING='off')
class DepartedDoctorLetterTests(_Counts, TestCase):
    """The departed doctor's pass (D584): his coded note is handed off under the practice's longest-standing active
    owner; his letter never is, by the pass or by its per-note hand-off reached directly."""

    def setUp(self):
        self.practice = ds.practice()
        self.doctor, self.member = ds.reviewer(self.practice)
        self.owner_user, self.owner = ds.owner(self.practice)

    def test_a_departed_doctors_letter_is_never_handed_off_under_the_owner(self):
        coded = coded_waiting(self.member)
        letter = signed_letter(self.member)
        house.Membership.objects.filter(pk=self.member.pk).update(active=False)
        before = self.snapshot(self.practice)
        self.assertEqual(handoff._hand_off_waiting(letter.pk), 'refused')
        self.assertNeverCoded(letter, self.practice, before)
        self.assertEqual(handoff.hand_off_waiting(timezone.now()), {**NOTHING, 'handed_off': 1})
        self.assertTrue(dm.DictationLink.objects.filter(dictation=coded).exists())
        self.assertNeverCoded(letter, self.practice, (before[0] + 1, before[1]))
        self.assertFalse(house.AuditEvent.objects.filter(event=handoff.NO_OWNER).exists())


@override_settings(BILLING='off')
class WaitingPassCostTests(TestCase):
    """SV1-R2-1 (LOW): which templates are coded is read from the library, never from the signed notes, so an idle pass
    no longer fetches every signed letter (twice) on every tick of the dictation loop."""

    def test_an_idle_pass_reads_no_signed_letter_to_learn_which_templates_are_coded(self):
        practice = ds.practice()
        _user, membership = ds.reviewer(practice)
        for hours in (2, 3, 4):
            signed_letter(membership, hours=hours)
        with self.assertNumQueries(0):
            refs = handoff.coded_refs()
        self.assertNotIn((LETTER, 1), refs)
        self.assertIn(('gi.colonoscopy', 1), refs)
        with CaptureQueriesContext(connection) as queries:
            self.assertEqual(handoff.hand_off_waiting(timezone.now()), NOTHING)
        self.assertEqual(len(queries), 2, [query['sql'][:160] for query in queries])  # the practices, the ownerless
