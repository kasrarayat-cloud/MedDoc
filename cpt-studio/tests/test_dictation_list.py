"""The list and its hold, through POST /api/dictations/<id>/note behind the gate (lane N; V1-D-20 points 1-4, DS-24).

Each test names the bad shape it fails on: an edit, a delete or a keep-as-own accepted on a sentence an undecided entry
holds (on either side), or anything appended when one is refused; a hold lifted for a sentence another undecided entry
still holds; a decision stored by something other than its entry's positions, or without who and when; another
doctor's dictation answered as his own; an act on a draft the page did not load.
"""
from dictation import models as dm
from studio import models as house_models
from tests import dictation_note_support as ns
from tests import dictation_support as ds

S, src = ns.sentence, ns.src
NoteRouteCase = ns.make_route_case()

TEXTS = ['Colonoscopy with cold snare polypectomy.', 'Screening, average risk.', 'Moderate sedation from 9:02 to 9:20.',
         'In the sigmoid colon um a 5 mm polyp.', 'No, um, it was removed with a cold snare.']
# positions: S1 0-4, S2 5-7, S3 8-13, S4 In 14 the 15 sigmoid 16 colon 17 um 18 a 19 5 20 mm 21 polyp. 22,
# S5 No, 23 um, 24 it 25 was 26 removed 27 with 28 a 29 cold 30 snare. 31


def held_answer():
    return ns.clean_answer(
        sections={'procedure': [[S(src('S1'))]], 'indication': [[S(src('S2'))]], 'sedation': [[S(src('S3'))]],
                  'findings': [[S(src('S4', 'In the sigmoid colon'), src('S4', 'a 5 mm polyp.'))],
                               [S(src('S5', 'it was removed with a cold snare.'))]]},
        set_aside=[ns.aside('S4', 'um'), ns.aside('S5', 'No,', why='other'), ns.aside('S5', 'um,')],
        facts=[ns.fact('indication_type', 'dictated', src('S2', 'Screening,')),
               ns.fact('sedation_time', 'dictated', src('S3', 'from 9:02 to 9:20.')),
               ns.fact('lesion_site', 'dictated', src('S4', 'In the sigmoid colon'), item=1),
               ns.fact('lesion_action', 'dictated', src('S4', 'a 5 mm polyp.'), item=1),
               ns.fact('lesion_site', 'dictated', src('S5', 'it was removed'), item=2),
               ns.fact('lesion_action', 'dictated', src('S5', 'with a cold snare.'), item=2)])


class HoldRouteTests(NoteRouteCase):
    def setUp(self):
        super().setUp()
        self.dictation, self.draft = ns.review_dictation(self.membership, held_answer(), TEXTS)

    def counts(self):
        return (dm.NoteEdit.objects.filter(draft=self.draft).count(),
                dm.NoteDecision.objects.filter(draft=self.draft).count(),
                house_models.AuditEvent.objects.filter(event='dictation.note_edited').count(),
                dm.Dictation.objects.get(pk=self.dictation.pk).last_change_at)

    def test_the_payload_shows_the_holds(self):
        payload = self.payload(self.dictation)
        held = {s['id']: s['held_by'] for section in payload['sections'] for item in section['items']
                for s in item['sentences'] if s['held']}
        # "um" (18) lies inside s4; "No," (23) and "um," (24) lie between s4 and s5: they hold both
        self.assertEqual(held, {'s4': ['18:19', '23:24', '24:25'], 's5': ['23:24', '24:25']})
        self.assertEqual([entry['id'] for entry in payload['not_in_note']], ['18:19', '23:24', '24:25'])
        offers = {entry['id']: [offer['sentence'] for offer in entry['offers']] for entry in payload['not_in_note']}
        self.assertEqual(offers, {'18:19': ['s4'], '23:24': ['s4', 's5'], '24:25': ['s4', 's5']})
        self.assertFalse(payload['can_sign'])

    def test_an_edit_a_delete_and_a_keep_as_own_of_a_held_sentence_are_refused_and_nothing_is_appended(self):
        before = self.counts()
        for sentence in ('s4', 's5'):
            for op in ({'op': 'edit', 'sentence': sentence, 'text': 'A retyped sentence.'},
                       {'op': 'delete', 'sentence': sentence}, {'op': 'keep_own', 'sentence': sentence},
                       {'op': 'delete_item', 'item': 'i4' if sentence == 's4' else 'i5'}):
                with self.subTest(op=op):
                    response = self.post(self.dictation, 'note', {'draft': self.draft.pk,
                                                                  'revision': self.revision(self.dictation), 'op': op})
                    self.assertEqual(response.status_code, 409)
                    self.assertEqual(self.refusal(response), 'held')
                    self.assertEqual(self.counts(), before)

    def test_a_sentence_held_by_two_entries_stays_held_after_one_is_decided(self):
        self.act(self.dictation, {'op': 'decide', 'start': 23, 'end': 24, 'choice': 'leave_out'})
        response = self.post(self.dictation, 'note', {'draft': self.draft.pk, 'revision': self.revision(self.dictation),
                                                      'op': {'op': 'delete', 'sentence': 's5'}})
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'held'))
        self.act(self.dictation, {'op': 'decide', 'start': 24, 'end': 25, 'choice': 'leave_out'})
        self.act(self.dictation, {'op': 'edit', 'sentence': 's5', 'text': 'It was removed with a cold snare.'})
        payload = self.payload(self.dictation)
        removed = [entry for entry in payload['not_in_note'] if entry['kind'] == 'edit']
        self.assertEqual([entry['positions'] for entry in removed], [list(range(25, 32))])

    def test_after_leave_it_out_and_after_put_back_the_same_edit_is_accepted(self):
        self.act(self.dictation, {'op': 'decide', 'start': 23, 'end': 24, 'choice': 'put_back', 'sentence': 's5'})
        self.act(self.dictation, {'op': 'decide', 'start': 24, 'end': 25, 'choice': 'leave_out'})
        payload = self.payload(self.dictation)
        s5 = next(s for section in payload['sections'] for item in section['items'] for s in item['sentences']
                  if s['id'] == 's5')
        self.assertEqual((s5['text'], s5['kept']), ('No, it was removed with a cold snare.', [23]))
        self.assertEqual(s5['held_by'], [])
        answer = self.act(self.dictation, {'op': 'edit', 'sentence': 's5', 'text': 'No, it was removed.'})
        self.assertEqual((answer['edits'], answer['decisions']), (1, 2))
        self.act(self.dictation, {'op': 'decide', 'start': 18, 'end': 19, 'choice': 'leave_out'})
        self.act(self.dictation, {'op': 'edit', 'sentence': 's4', 'text': 'In the sigmoid colon a 5 mm polyp.'})

    def test_a_decision_is_stored_by_its_entrys_positions_with_who_and_when(self):
        self.act(self.dictation, {'op': 'edit', 'sentence': 's1', 'text': 'Colonoscopy with polypectomy.'})
        self.act(self.dictation, {'op': 'decide', 'start': 23, 'end': 24, 'choice': 'put_back', 'sentence': 's4'})
        decision = dm.NoteDecision.objects.get(draft=self.draft)
        edit = dm.NoteEdit.objects.get(draft=self.draft)
        self.assertEqual((decision.start, decision.end, decision.choice), (23, 24, 'put_back'))
        self.assertEqual(decision.data, {'after_edit': edit.pk, 'sentence': 's4'})
        self.assertEqual(decision.decided_by_id, self.user.pk)
        self.assertIsNotNone(decision.created_at)
        events = house_models.AuditEvent.objects.filter(event='dictation.note_edited')  # UUID keys: by its own data
        event = next(each for each in events if each.data['act'] == 'put_back')
        self.assertEqual(set(event.data), {'dictation', 'draft', 'act', 'edits', 'decisions', 'open'})
        self.assertEqual((event.data['act'], event.data['edits'], event.data['decisions']), ('put_back', 1, 1))

    def test_a_choice_not_offered_and_a_decided_entry_are_refused(self):
        for op, code in (({'op': 'decide', 'start': 23, 'end': 24, 'choice': 'put_back', 'sentence': 's1'}, 'choice'),
                         ({'op': 'decide', 'start': 23, 'end': 24, 'choice': 'put_back'}, 'choice'),
                         ({'op': 'decide', 'start': 23, 'end': 24, 'choice': 'keep_this_one'}, 'choice'),
                         ({'op': 'decide', 'start': 22, 'end': 24, 'choice': 'leave_out'}, 'missing')):
            response = self.post(self.dictation, 'note', {'draft': self.draft.pk,
                                                          'revision': self.revision(self.dictation), 'op': op})
            self.assertEqual((response.status_code, self.refusal(response)), (409, code), op)
        self.act(self.dictation, {'op': 'decide', 'start': 23, 'end': 24, 'choice': 'leave_out'})
        response = self.post(self.dictation, 'note', {'draft': self.draft.pk, 'revision': self.revision(self.dictation),
                                                      'op': {'op': 'decide', 'start': 23, 'end': 24, 'choice': 'put_back',
                                                             'sentence': 's4'}})
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'decided'))

    def test_only_his_own_dictation_and_only_the_draft_the_page_loaded(self):
        other_user, other = ds.reviewer(self.workspace, name_to_print='Dr Other Synthetic')
        theirs, their_draft = ns.review_dictation(other, held_answer(), TEXTS)
        response = self.post(theirs, 'note', {'draft': their_draft.pk, 'revision': 0,
                                              'op': {'op': 'delete', 'sentence': 's1'}})
        self.assertEqual(response.status_code, 404)
        response = self.post(self.dictation, 'note', {'draft': self.draft.pk + 1000, 'revision': self.revision(self.dictation),
                                                      'op': {'op': 'delete', 'sentence': 's1'}})
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'draft'))
        for body in ({'draft': self.draft.pk}, {'draft': str(self.draft.pk), 'op': {}},
                     {'draft': self.draft.pk, 'op': {'op': 'delete', 'sentence': 's1', 'extra': 1}}):
            response = self.post(self.dictation, 'note', body)
            self.assertIn(response.status_code, (400, 409), body)
        self.assertEqual(dm.NoteEdit.objects.count(), 0)
