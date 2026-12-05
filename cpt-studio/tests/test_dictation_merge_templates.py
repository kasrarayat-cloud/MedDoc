"""The templates merge (laneINT2/MERGE-TEMPLATES.md): what the merge itself had to add so that both branches' behaviour
holds together - a hunk git merged without a conflict that would have broken one side.

A letter is never coded (the templates branch, D562: goes_to_coding false, so lane N's sign writes no hand-off, encounter
or link for it), and a coded note signed while its practice's uploads are paused is signed with its coding waiting,
handed off by the dictation loop once billing admits it (the review repair's FAIL-1, the owner's told default D551).
Merged as git made it, the loop read a signed letter - no DictationLink, as a waiting note has none - as a note whose
coding waits: once funds returned it pasted the letter into CPT Studio and charged it, and lane A's detail said the
letter's coding waits. Every lane real: lane T's replayed letter, lane A's detail, the shipped page's own clicks under
node, lane N's sign, lane R's hand-off and its waiting pass, studio.billing under enforce. Synthetic data only.
"""
import uuid
from unittest import mock

from django.test import override_settings
from django.utils import timezone

from dictation import handoff
from dictation import models as dm
from dictation.note import replay_answers
from studio import billing, intake
from studio import models as house
from tests import dictation_support as ds
from tests import test_dictation_template_sign as template_sign

LETTER = 'general.letter'


@override_settings(BILLING='enforce')
class LetterNeverWaitsTests(template_sign.TemplateSignTests):
    """A letter signed while its practice's uploads are paused, beside a coded note of the same practice whose coding
    waits: the letter is signed and printed, never waits, and is never handed off - before or after funds return - while
    the coded note waits and is handed off, charged like an upload."""

    def pastes(self, count):
        for n in range(count):
            intake.create_encounter(membership=self.membership, user=self.user, title=f'Synthetic pasted note {n}',
                                    text=f'Synthetic pasted note number {n}.', client_key=uuid.uuid4())

    def paused(self):
        return billing.figures(billing.account_for(self.practice)).paused

    def written(self, event, dictation):
        return house.AuditEvent.objects.filter(event=event, data__dictation=str(dictation.pk)).count()

    def test_a_letter_signed_while_uploads_are_paused_never_waits_and_is_never_handed_off(self):
        fixed = self.enter(LETTER)
        with mock.patch.dict(replay_answers.FIXED, {LETTER: fixed}):
            letter, template = self.replayed(LETTER)
        self.assertIs(template.goes_to_coding, False)
        detail, page, _acts = self.resolve(letter)
        self.assertTrue(page['count']['signable'])
        sign = self.click(detail, {'action': 'sign-go'})
        # a coded note of the same practice, signed with no document yet: the control, whose coding waits
        coded = ds.dictation(self.membership, state=dm.Dictation.SIGNED, signed_at=timezone.now())
        self.pastes(2)  # the new practice's starting credit held: its uploads paused for funds
        self.assertEqual(self.paused(), billing.NO_FUNDS)
        encounters = house.Encounter.objects.filter(workspace=self.practice).count()
        billable = house.BillableDocument.objects.filter(encounter__workspace=self.practice).count()

        response = self.send(sign)
        self.assertEqual(response.status_code, 200, response.content[:400])  # billing never blocks a signature
        signature = dm.NoteSignature.objects.get(dictation=letter)
        self.assertEqual(dm.NoteFile.objects.filter(signature=signature).count(), 2)  # signed and printed
        self.assertEqual(dm.Dictation.objects.get(pk=letter.pk).state, dm.Dictation.SIGNED)
        self.assertFalse(dm.DictationLink.objects.filter(dictation=letter).exists())
        self.assertEqual(house.Encounter.objects.filter(workspace=self.practice).count(), encounters)
        self.assertEqual(self.written('dictation.signed', letter), 1)
        self.assertEqual(self.written('dictation.coding_waits', letter), 0, 'a letter\'s coding never waits')
        self.assertEqual(self.written('dictation.handed_off', letter), 0)
        self.assertEqual((self.detail(letter)['coding_waits'], self.detail(letter)['coded_document']), (False, None))
        self.assertEqual(self.detail(coded)['coding_waits'], True, 'the coded note of the same practice waits')
        self.assertEqual(set(handoff.waiting_notes().values_list('pk', flat=True)), {coded.pk})

        # the dictation loop's tick while paused: the coded note waits; the letter is no part of the pass
        self.assertEqual(handoff.hand_off_waiting(timezone.now()),
                         {'handed_off': 0, 'waiting': 1, 'closed': 0, 'refused': 0})
        # funds return (an operator's bonus): the coded note is handed off and charged; the letter never is
        billing.give_bonus(billing.account_for(self.practice), amount_cents=800, reason='goodwill',
                           note='Synthetic bonus.', requested_by='Synthetic Operator', by=None, nonce=uuid.uuid4())
        self.assertIsNone(self.paused())
        self.assertEqual(handoff.hand_off_waiting(timezone.now()),
                         {'handed_off': 1, 'waiting': 0, 'closed': 0, 'refused': 0})
        self.assertTrue(dm.DictationLink.objects.filter(dictation=coded).exists())
        self.assertFalse(dm.DictationLink.objects.filter(dictation=letter).exists())
        self.assertEqual(house.Encounter.objects.filter(workspace=self.practice).count(), encounters + 1)
        self.assertEqual(house.BillableDocument.objects.filter(encounter__workspace=self.practice).count(), billable + 1)
        self.assertEqual(self.written('dictation.handed_off', letter), 0)
        self.assertEqual(handoff.hand_off_waiting(timezone.now()),
                         {'handed_off': 0, 'waiting': 0, 'closed': 0, 'refused': 0})
        self.assertEqual(list(handoff.waiting_notes()), [])
        self.assertEqual((self.detail(letter)['coding_waits'], self.detail(letter)['coded_document']), (False, None))

    def test_coded_reads_goes_to_coding_as_the_sign_reads_it_and_never_guesses(self):
        """dictation.handoff.coded, the one reader of whether a signed note is handed off: lane T's goes_to_coding, as
        lane N's TemplateView reads it at signing (only a false value is not coded); a template that cannot be loaded is
        not known to be coded, so nothing is handed off on a guess."""
        self.assertIs(handoff.coded(LETTER, 1), False)
        for template_id in ('gi.colonoscopy', 'gi.egd', 'general.consultation', 'general.procedure', 'neuro.acdf'):
            with self.subTest(template=template_id):
                self.assertIs(handoff.coded(template_id, 1), True)
        for template_id, version in (('general.letter', 2), ('gi.flexsig', 1), (None, None), ('gi.colonoscopy', 0)):
            with self.subTest(template=template_id, version=version):
                self.assertIs(handoff.coded(template_id, version), False)


for _name in list(vars(template_sign.TemplateSignTests)):
    if _name.startswith('test_'):  # the 25 walks are the template sign module's own: not run again here
        setattr(LetterNeverWaitsTests, _name, None)
