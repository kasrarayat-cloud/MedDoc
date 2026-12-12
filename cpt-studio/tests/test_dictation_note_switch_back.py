"""AFTER A SWITCH-BACK, RELEASE 4.3'S CODE NEVER SIGNS A DRAFT ON OTHER COPIES OF THE WORDS (lane B's B6h: the lead's
D862 (R), after round 10's R10-IDEN-1 (HIGH), R10-WORDS-2 and R10-GATE-1 - B6g's Left (1), ROLLBACK, demonstrated).

Release 4.3's Dictation code is release 4.2's. It never reads a recorded claim rule, so after a switch-back from this
release it replayed an act made under NOTE_CLAIM under release 4.2's claim, on other copies of the words than the ones
the doctor saw: a stored Leave it out took a finding's 'no bleeding', an edit took the other copy, and release 4.3 signed
the note without the negation, nothing asked (R10-IDEN-1); a no-op Keep the printed one became a deletion (R10-WORDS-2);
a finding's words moved to another section (R10-GATE-1).

So every act of his on a note without a table read under NOTE_CLAIM - but a typed field's [Edit] - is STORED UNDER A KIND
RELEASE 4.2'S AND 4.3'S REPLAY DOES NOT KNOW (checks.CLAIMED): an edit as {op: claimed, claim, act: the edit}, a decision
as choice 'claimed' with his own choice in its data. Their replay ends on it - Unreadable('replay'): the page's Try again
or Discard, never a note to sign - and this release replays the act it wraps exactly as B6g replayed its stamped act. A
typed field's [Edit] (the header's typed form: the same under either claim, and what the hand-off reads from a signed
draft at any release) keeps release 4.2's row and decides no rule. A table note's acts keep their shape: no earlier
release has a table template. Release 4.2's replay dispatch is pinned here from its source (a9ccfd92b and acd18b7a8,
dictation/note/checks.py: Evaluation._apply_edit's and _apply_decision's arms, each other kind Unreadable('replay')); the
end-to-end proof against a git archive of release 4.3 itself is the builder's (BUILD-LOG, B6h). Made-up words only;
nothing is sent anywhere."""
from __future__ import annotations

import json

from django.test import SimpleTestCase

from dictation import handoff
from dictation import models as dm
from dictation.note import checks, compose
from studio import models as house_models
from tests import dictation_note_support as ns
from tests.test_dictation_note_honest_answers import Honest, egd_draft, plain, stored_act

# release 4.2's (and 4.3's: its Dictation code is release 4.2's) replay - the only kinds it applies; any other is
# Unreadable('replay') (its _apply_edit's last arm, its _apply_decision's)
RELEASE_4_2_EDIT_KINDS = frozenset({'edit', 'keep_own', 'delete', 'delete_item', 'place', 'fact', 'gap', 'field',
                                    'line_check', 'line_keep', 'line_remove'})
RELEASE_4_2_CHOICES = frozenset({'put_back', 'leave_out', 'keep_this_one'})


def release_4_2_replays(act) -> bool:
    """Whether release 4.2's replay applies ``act`` (an edit's op, or a decision's choice and data) rather than ending
    on it: its kind is one release 4.2 knows."""
    if act[0] == 'edit':
        return isinstance(act[2], dict) and act[2].get('op') in RELEASE_4_2_EDIT_KINDS
    return isinstance(act[5], dict) and act[4] in RELEASE_4_2_CHOICES


# R10-GATE-2's restart on lane N's PLAIN template: the writer sets the first saying aside, the finding cites the second,
# the impression restates it - the claim changes (the set-aside takes its own first saying; release 4.2's took the copy
# the finding prints), so the draft is read under NOTE_CLAIM
RESTART = (['Colonoscopy to the cecum.', 'Polyp in the sigmoid, polyp in the sigmoid, removed.'],
           {'procedure': [[[('S1', '')]]], 'findings': [[[('S2', 'polyp in the sigmoid,'), ('S2', 'removed.')]]],
            'impression': [[[('S2', 'polyp in the sigmoid,')]]]},
           [ns.aside('S2', 'Polyp in the sigmoid,', why='repetition', kept_as=[ns.src('S2', 'polyp in the sigmoid,')])])


class EveryActMadeUnderNoteClaimIsStoredSoReleaseFourTwoRefusesItTests(Honest):
    """R10-IDEN-1, R10-WORDS-2, R10-GATE-1: each act of his on a draft read under NOTE_CLAIM - every kind he can send on a
    note without a table but a typed field's [Edit] - is stored under a kind release 4.2's replay never applies, so its
    code reads the draft unreadable; the typed field's [Edit] is release 4.2's row exactly, naming no rule."""

    def acts_of_every_kind(self, draft):
        """(op sent, the act as the route stores it) for one act of each kind the page sends on ``draft``."""
        evaluation = draft.evaluate()
        self.assertEqual(evaluation.note_rule, checks.NOTE_CLAIM)
        review = evaluation.review()
        first = next(sentence for key in evaluation.template.section_keys for item in evaluation.sections[key]
                     for sentence in item.sentences if sentence.kind == checks.DICTATED)
        ops = [{'op': 'field', 'field': 'date_of_service', 'value': '2027-01-20'},
               {'op': 'edit', 'sentence': first.id, 'text': 'Typed line.'},
               {'op': 'delete', 'sentence': first.id},
               {'op': 'delete_item', 'item': evaluation.find_sentence(first.id)[0].id}]
        ops += [{'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': choice['choice']}
                for entry in review['not_in_note'] + review['used_and_set_aside'] if entry['choices']
                for choice in entry['choices'] if choice['choice'] == 'leave_out']
        ops += [choice['op'] for item in review['items'] for choice in item['choices'] if item['kind'] == 'used_twice']
        ops += [choice['op'] for item in review['items'] for choice in item['choices']
                if item['kind'] == 'gap' and choice['op'].get('answer') == 'leave_out']
        out = []
        for op in ops:
            stored = draft.then([], op)[-1]
            out.append((op, json.loads(json.dumps(stored))))
        return out

    def test_r10_iden_1_every_act_but_a_typed_field_is_stored_under_a_kind_release_4_2_never_replays(self):
        for name, draft in (('egd (R9-IDEN-1, R10-WORDS-2)', egd_draft()), ('restart (R10-GATE-2)', plain(*RESTART))):
            kinds = set()
            for op, act in self.acts_of_every_kind(draft):
                with self.subTest(draft=name, op=op['op']):
                    kinds.add(op['op'])
                    if op['op'] == 'field':
                        self.assertEqual(act, ['edit', 1, {'op': 'field', 'field': 'date_of_service',
                                                            'value': '2027-01-20'}])
                        self.assertTrue(release_4_2_replays(act))
                        continue
                    self.assertFalse(release_4_2_replays(act), act)
                    if act[0] == 'edit':
                        self.assertEqual(act[2], {'op': checks.CLAIMED, 'claim': checks.NOTE_CLAIM, 'act': op})
                    else:
                        self.assertEqual((act[4], act[5]['claim'], act[5]['act']),
                                         (checks.CLAIMED, checks.NOTE_CLAIM, op['choice']))
            self.assertTrue({'field', 'edit', 'delete', 'delete_item', 'decide'} <= kinds, kinds)

    def test_this_release_replays_the_act_it_wraps_exactly_as_it_was_decided(self):
        """R10-WORDS-2's own presses at this release (R9-IDEN-1's consistent writer): Keep the printed one on the listed
        repetition, Leave it out on the filler - both findings whole after them, as B6g read its stamped acts."""
        draft = egd_draft()
        review = draft.evaluate().review()
        acts = []
        for words in ('Mild erythema in the antrum,', 'uh,'):
            entry = next(each for each in review['not_in_note'] if each['words'] == words)
            acts = draft.then(acts, {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'leave_out'})
        self.assertEqual([act[4] for act in acts], [checks.CLAIMED, checks.CLAIMED])
        evaluation = draft.evaluate(acts)
        self.assertTrue(evaluation.readable, evaluation.reason)
        self.assertEqual(ns.texts_of(evaluation, 'findings'), ['1. Mild erythema in the antrum,.',
                                                               '2. Erythema, in the body.'])
        decided = {entry['words']: entry['decision'] for entry in evaluation.review()['not_in_note'] if entry['decided']}
        self.assertEqual(decided, {'Mild erythema in the antrum,': 'leave_out', 'uh,': 'leave_out'})

    def test_a_typed_fields_edit_decides_no_rule(self):
        """A typed field's [Edit] means the same under either claim: made first, the draft is still read under
        NOTE_CLAIM and his next act is stored under CLAIMED; recorded by release 4.2 (its row is the same), it does not
        bind the draft to release 4.2's claim - nothing he decided depends on a copy."""
        draft = plain(*RESTART)
        acts = draft.then([], {'op': 'field', 'field': 'date_of_service', 'value': '2027-01-20'})
        evaluation = draft.evaluate(acts)
        self.assertEqual((evaluation.readable, evaluation.note_rule), (True, checks.NOTE_CLAIM))
        entry = next(each for each in evaluation.review()['used_and_set_aside'])
        acts = draft.then(acts, {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'leave_out'})
        self.assertEqual((acts[-1][4], acts[-1][5]['act']), (checks.CLAIMED, 'leave_out'))
        self.assertTrue(draft.evaluate(acts).readable)

    def test_an_act_naming_note_claim_in_any_other_shape_reads_unreadable(self):
        """A stamped act in B6g's shape (its plain kind and a `claim`) - the shape release 4.3 would misread - is no act
        this release stores: the draft reads unreadable, as does any CLAIMED wrapper that is not exactly this release's."""
        rule = checks.NOTE_CLAIM
        shapes = {
            "B6g's stamped decision": ('decision', 1, 20, 25, 'leave_out', {'after_edit': 0, 'claim': rule}),
            "B6g's stamped edit": ('edit', 1, {'op': 'field', 'field': 'date_of_service', 'value': '2027-01-20',
                                               'claim': rule}),
            'a wrapped typed field': ('edit', 1, {'op': checks.CLAIMED, 'claim': rule,
                                                  'act': {'op': 'field', 'field': 'date_of_service',
                                                          'value': '2027-01-20'}}),
            'a wrapper naming another rule': ('decision', 1, 20, 25, checks.CLAIMED,
                                              {'after_edit': 0, 'claim': checks.TABLE_CLAIM, 'act': 'leave_out'}),
            'a wrapper with no rule': ('decision', 1, 20, 25, checks.CLAIMED, {'after_edit': 0, 'act': 'leave_out'}),
            'a wrapped retired choice': ('decision', 1, 20, 25, checks.CLAIMED,
                                         {'after_edit': 0, 'claim': rule, 'act': 'keep_this_one'}),
            'a wrapped wrapper': ('edit', 1, {'op': checks.CLAIMED, 'claim': rule,
                                              'act': {'op': checks.CLAIMED, 'claim': rule, 'act': {'op': 'delete'}}}),
            'a wrapped act naming its own rule': ('edit', 1, {'op': checks.CLAIMED, 'claim': rule,
                                                              'act': {'op': 'delete', 'sentence': 's1', 'claim': rule}}),
            # mutation run 3's survivors: an edit's wrapper is read only naming NOTE_CLAIM, and only with its three keys
            'an edit wrapper with no rule': ('edit', 1, {'op': checks.CLAIMED, 'claim': None,
                                                         'act': {'op': 'delete', 'sentence': 's1'}}),
            'a wrapper with a key of its own': ('edit', 1, {'op': checks.CLAIMED, 'claim': rule,
                                                            'act': {'op': 'delete', 'sentence': 's1'}, 'by': 'synthetic'}),
        }
        for name, act in shapes.items():
            with self.subTest(name):
                draft = egd_draft()
                draft.acts = [act]
                evaluation = draft.evaluate()
                self.assertEqual((evaluation.readable, evaluation.reason), (False, 'replay'))

    def test_the_page_never_sends_the_stored_kind(self):
        draft = egd_draft()
        evaluation = draft.evaluate()
        entry = self.the_entry(evaluation, 'Mild erythema in the antrum,', used=False)
        for op, code in (({'op': checks.CLAIMED, 'claim': checks.NOTE_CLAIM, 'act': {'op': 'delete', 'sentence': 's1'}},
                          'shape'),
                         ({'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': checks.CLAIMED},
                          'choice')):
            with self.subTest(op=op['op']):
                with self.assertRaises(checks.OpRefused) as refused:
                    checks.validate_op(evaluation, op)
                self.assertEqual(refused.exception.code, code)

    def test_r10_gate_2_a_draft_read_under_release_4_2s_claim_stores_release_4_2s_rows(self):
        """R10-GATE-2's input: the draft holds an act recorded by release 4.2's route (no rule), so it is read under
        release 4.2's claim - and his next act at this release is release 4.2's row exactly, which release 4.3 reads as
        it was decided (stamping it would make the draft read as acts under both rules)."""
        draft = plain(*RESTART)
        draft.acts = [('decision', 1, 4, 8, 'leave_out', {'after_edit': 0})]
        evaluation = draft.evaluate()
        self.assertEqual((evaluation.readable, evaluation.claims_differ, evaluation.note_rule), (True, True, None))
        sentence = next(each for item in evaluation.sections['impression'] for each in item.sentences)
        for op in ({'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Place'},
                   {'op': 'edit', 'sentence': sentence.id, 'text': 'Typed impression.'}):
            with self.subTest(op=op['op']):
                kind, stored = checks.validate_op(evaluation, op)
                self.assertEqual(stored, op)
                self.assertTrue(release_4_2_replays(('edit', 2, stored)))

    def test_r10_gate_2_the_documents_say_which_drafts_record_the_rule(self):
        """R10-GATE-2: no document says every act on a draft whose claim changes records NOTE_CLAIM - one read under
        release 4.2's claim records none - and each says how such an act is stored (CLAIMED)."""
        from pathlib import Path

        from django.conf import settings
        docs = ' '.join(checks.__doc__.split())
        validate = ' '.join(checks.validate_op.__doc__.split())
        model = ' '.join(dm.NoteDecision.__doc__.split())
        contract = (Path(settings.BASE_DIR) / 'ops' / 'verification' / 'dictation-contract.json').read_text(
            encoding='utf-8')
        source = (Path(settings.BASE_DIR) / 'dictation' / 'note' / 'checks.py').read_text(encoding='utf-8')
        for text in (docs, validate, model, contract, ' '.join(source.split())):
            self.assertNotIn('a draft whose claim that changes records the rule with each act of his', text)
            self.assertNotIn('every act made on such a draft from now records NOTE_CLAIM', text)
            self.assertNotIn('whose acts record that rule too', text)
        self.assertIn('a draft read under release 4.2\'s claim among them - it stores exactly what release 4.2 stores',
                      docs)
        self.assertIn('stored under CLAIMED', validate)
        self.assertIn("`choice` 'claimed'", model)
        self.assertIn("a decision as choice 'claimed' with data.act his own choice", contract)


NoteRouteCase = ns.make_route_case()


class TheNoteRouteStoresWhatReleaseFourTwoRefusesTests(NoteRouteCase):
    """Through lane N's note route and its sign: the rows a NOTE_CLAIM draft's acts leave are the ones release 4.2's
    replay ends on - but the typed field's [Edit], release 4.2's row, which the hand-off reads; the audit names each act
    as it always has; this release's review reads its own rows as it decided them; and a signed note is untouched by any
    of it (its review is ids only, its hand-off context read from its field edits)."""

    def setUp(self):
        super().setUp()
        self.lanes.templates[(ns.PLAIN['id'], ns.PLAIN['version'])] = ns.PLAIN

    def test_the_rows_the_route_stores_and_the_signed_note(self):
        texts, sections, set_aside = RESTART
        raw = ns.answer({key: [[ns.sentence(*(ns.src(*source) for source in each)) for each in item] for item in items]
                         for key, items in sections.items()}, set_aside=list(set_aside))
        dictation, draft = ns.review_dictation(self.membership, raw, texts, template=ns.PLAIN)
        payload = self.payload(dictation)
        self.assertTrue(payload['readable'], payload)
        [used] = payload['used_and_set_aside']
        self.act(dictation, {'op': 'field', 'field': 'date_of_service', 'value': '2027-01-20'})
        self.act(dictation, {'op': 'decide', 'start': used['start'], 'end': used['end'], 'choice': 'leave_out'})
        edits = list(dm.NoteEdit.objects.filter(draft=draft).order_by('id').values_list('op', flat=True))
        decisions = list(dm.NoteDecision.objects.filter(draft=draft).order_by('id').values_list('choice', 'data'))
        self.assertEqual(edits, [{'op': 'field', 'field': 'date_of_service', 'value': '2027-01-20'}])
        self.assertEqual(decisions, [(checks.CLAIMED, {'after_edit': dm.NoteEdit.objects.get(draft=draft).pk,
                                                       'claim': checks.NOTE_CLAIM, 'act': 'leave_out'})])
        for act in compose.acts_of(draft):
            self.assertEqual(release_4_2_replays(act), act[0] == 'edit', act)
        audit = sorted(house_models.AuditEvent.objects.filter(event='dictation.note_edited')
                       .values_list('data__act', flat=True))
        self.assertEqual(audit, ['field', 'leave_out'])
        evaluation = compose.load(dm.Dictation.objects.get(pk=dictation.pk)).evaluation
        self.assertEqual(ns.texts_of(evaluation, 'findings'), ['1. Polyp in the sigmoid, removed.'])
        self.assertEqual(ns.texts_of(evaluation, 'impression'), [])
        while True:  # every other open part answered as the page sends it (gaps typed), then Sign
            payload = self.payload(dictation)
            if payload['can_sign']:
                break
            item = next(each for each in payload['items'] if each['choices'])
            choice = item['choices'][0]
            op = dict(choice['op'], text='Synthetic typed answer.') if choice.get('text') else choice['op']
            self.act(dictation, op)
        self.assertTrue(all(not release_4_2_replays(act) for act in compose.acts_of(draft) if act[0] == 'decision'))
        response = self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']})
        self.assertEqual(response.status_code, 200, response.content)
        signed = dm.Dictation.objects.get(pk=dictation.pk)
        signature = dm.NoteSignature.objects.get(dictation=signed)
        self.assertIn('Polyp in the sigmoid, removed.', signature.text)
        self.assertEqual(compose.review_payload(signed), {'schema': compose.REVIEW_SCHEMA, 'dictation': str(signed.pk),
                                                          'signed': True, 'signature': str(signature.pk)})
        self.assertEqual(handoff.coding_context(signed, signature)[0], '2027-01-20')


class ATableNotesActsKeepTheirShapeTests(SimpleTestCase):
    """A table note's acts keep B6g's shape (their claim rule TABLE_CLAIM in op.claim or data.claim): no release before
    this one holds a table template, so its code reads such a draft unreadable ('template') whatever its acts."""

    def test_a_table_notes_act_is_not_wrapped(self):
        from tests import dictation_table_support as tables
        session = tables.TableSession()
        evaluation = session.evaluation()
        kind, stored = checks.validate_op(evaluation, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic'})
        self.assertEqual(stored, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic',
                                  'claim': checks.TABLE_CLAIM})
        entry = next(each for each in evaluation.review()['not_in_note'] if each['choices'])
        kind, stored = checks.validate_op(evaluation, {'op': 'decide', 'start': entry['start'], 'end': entry['end'],
                                                       'choice': 'leave_out'})
        self.assertEqual((stored['choice'], checks.decision_data(evaluation, stored)),
                         ('leave_out', {'after_edit': 0, 'claim': checks.TABLE_CLAIM}))
