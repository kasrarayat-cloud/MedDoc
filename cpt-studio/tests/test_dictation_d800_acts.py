"""D800 (2), the lead's, after lane B's combined refutation (ACTS-R3-1, HIGH; the same class live in release 4.2: a
question's Type it sent twice printed the typed answer twice): EVERY NOTE ACT IS MADE ONCE. The review names its
`revision` - the number of acts the draft's log holds (his edits and decisions, and the dictation loop's check results:
dictation.note.compose.load) - and every op the page sends to the note route carries the revision of the review it
drew, {draft, revision, op}; the route refuses an op made against a draft that has changed since, 409 `changed` with its
sentence, appending nothing (dictation.views_note.note_edit, under the dictation's lock). A second press of one act -
a double click, Enter twice, two taps, a press during a slow round trip - can therefore never land twice, whatever the
page does; and the page itself sends no act while one is in flight and never on the second click of a gesture
(tests/frontend/dictation.test.cjs, and in Chromium tests/test_dictation_page_browser.py).

Each test fails on 731cb2be9 (the review names no revision; the route takes {draft, op} and makes an act again on any
later state). Made-up words only; no provider call (replayed answers; the check's answer stored for the replay writer).
"""
import json
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from dictation import models as dm
from dictation import views_note
from tests import dictation_line_check as lc
from tests import dictation_note_support as ns
from tests import dictation_table_support as tables
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

NoteRouteCase = ns.make_route_case()
QUOTE = 'Mid thigh five millimeters no reflux.'
CONTRACT = json.loads((Path(settings.BASE_DIR) / 'ops' / 'verification' / 'dictation-contract.json')
                      .read_text(encoding='utf-8'))


class ActsCase(tables.RouteMixin, NoteRouteCase):
    """A made-up @4 table dictation in review (tests/dictation_table_support.py), its list entries left out and its
    questions and gaps open, the check's answers stored for the replay writer."""

    def setUp(self):
        replay = tempfile.TemporaryDirectory()
        self.addCleanup(replay.cleanup)
        replaying = override_settings(NOTE_MODE='replay', NOTE_REPLAY_DIR=replay.name)
        replaying.enable()
        self.addCleanup(replaying.disable)
        super().setUp()
        self.dictation, self.draft = tables.review_dictation(self.membership, template=self.template,
                                                             others=[ns.COLONOSCOPY['id'], ns.EGD['id']])
        for entry in self.payload(self.dictation)['not_in_note']:
            payload = self.payload(self.dictation)
            # setup only: the revision when the review names one (a tree before D800 names none, so its failing-first
            # run reaches each test's own assertion)
            revision = {'revision': payload['revision']} if 'revision' in payload else {}
            response = self.post(self.dictation, 'note', {'draft': payload['draft'], **revision, 'op': {
                'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'leave_out'}})
            self.assertEqual(response.status_code, 200, response.content)

    def act(self, dictation, op, *, status=200):
        payload = self.payload(dictation)
        response = self.post(dictation, 'note', {'draft': payload['draft'], 'revision': payload['revision'], 'op': op})
        self.assertEqual(response.status_code, status, response.content)
        return response.json()

    def acts(self):
        return (dm.NoteEdit.objects.filter(draft=self.draft).count()
                + dm.NoteDecision.objects.filter(draft=self.draft).count())

    def line(self, text):
        return next(line for line in self.payload(self.dictation)['lines'] if line['text'] == text)

    def sentence_of(self, section):
        return next(item['sentences'][0]['id'] for shown in self.payload(self.dictation)['sections']
                    if shown['key'] == section for item in shown['items'] if item['sentences'])


class TheReviewNamesItsRevisionTests(AutomaticRowCheck, ActsCase):
    """The review's `revision` is the number of acts the draft's log holds; it moves by one with each act of his and
    with each check result the dictation loop appends, and the route's answer keys are as before."""

    def test_the_revision_counts_the_drafts_acts_and_moves_with_each_one(self):
        payload = self.payload(self.dictation)
        self.assertEqual(payload['revision'], self.acts())
        self.assertGreater(payload['revision'], 0, 'the list entries left out are acts')
        answer = self.act(self.dictation, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Suite One'})
        self.assertEqual(set(answer), {'dictation', 'draft', 'edits', 'decisions', 'open'}, 'the answer keys are as before')
        self.assertEqual(self.payload(self.dictation)['revision'], payload['revision'] + 1)
        self.assertEqual(lc.check_now(self.dictation, self.user), dm.DictationJob.SUCCEEDED)
        self.assertEqual(self.payload(self.dictation)['revision'], payload['revision'] + 2, "the loop's check result too")


class EveryNoteActIsMadeOnceTests(AutomaticRowCheck, ActsCase):
    """The same op sent twice with the revision of the one review the page drew - a double click, Enter twice, two taps
    or a press during a slow round trip, as the server meets them - lands once: the second is refused 409 `changed`
    with its sentence and appends nothing, for every kind of act the note route takes; and so does an act from a tab
    that drew the note before another act of his, or before a check result the loop appended."""
    maxDiff = None

    def twice(self, op):
        payload = self.payload(self.dictation)
        body = {'draft': payload['draft'], 'revision': payload['revision'], 'op': op}
        before = self.acts()
        first = self.post(self.dictation, 'note', body)
        self.assertEqual(first.status_code, 200, first.content)
        second = self.post(self.dictation, 'note', body)
        self.assertEqual((second.status_code, self.refusal(second)), (409, 'changed'), second.content)
        self.assertEqual(second.json()['error'], views_note.CHANGED_SINCE)
        self.assertEqual(self.acts(), before + 1, f'{op} landed once')
        return self.payload(self.dictation)

    def test_add_row_twice_makes_one_row(self):
        after = self.twice({'op': 'add_row', 'section': 'perforators', 'cells': [
            {'column': 'perforator', 'text': 'Perforator at the upper calf'}, {'column': 'diameter', 'text': 'two millimeters'},
            {'column': 'reflux', 'text': 'with reflux.'}]})
        added = 'Perforator and site: Perforator at the upper calf; Diameter: two millimeters; Reflux: with reflux.'
        self.assertEqual([line['text'] for line in after['lines']].count(added), 1)

    def test_type_it_in_an_empty_cell_twice_types_it_once(self):
        row_2 = self.line('Vein and segment: Mid thigh; Diameter: five millimeters; Reflux: no reflux.')
        diameter = next(cell for cell in row_2['cells'] if cell['column'] == 'diameter')
        self.act(self.dictation, {'op': 'delete', 'sentence': diameter['sentences'][0]['id']})
        after = self.twice({'op': 'type_cell', 'item': row_2['item'], 'column': 'diameter', 'text': 'six millimeters'})
        self.assertIn('Vein and segment: Mid thigh; Diameter: six millimeters; Reflux: no reflux.',
                      [line['text'] for line in after['lines']])

    def test_a_questions_type_it_twice_prints_his_answer_once(self):
        item = next(item for item in self.payload(self.dictation)['items'] if item['kind'] == 'flag')
        choice = next(choice for choice in item['choices'] if choice['text'])
        after = self.twice(dict(choice['op'], **{choice['text']: 'Synthetic answer typed once.'}))
        self.assertEqual(after['shown_text'].count('Synthetic answer typed once.'), 1)

    def test_an_edit_twice_is_one_edit(self):
        self.twice({'op': 'edit', 'sentence': self.sentence_of('study'), 'text': 'Venous duplex of the right leg, typed.'})

    def test_a_delete_twice_deletes_one_sentence(self):
        before = self.payload(self.dictation)['shown_text']
        superficial = next(shown for shown in self.payload(self.dictation)['sections'] if shown['key'] == 'superficial')
        sentence = next(each['id'] for item in superficial['items'] for each in item['sentences']
                        if each['text'] == 'The small saphenous vein is not dilated.')
        after = self.twice({'op': 'delete', 'sentence': sentence})
        self.assertNotIn('The small saphenous vein is not dilated.', after['shown_text'])
        self.assertIn('Reflux in the great saphenous vein.', after['shown_text'], 'nothing else deleted')
        self.assertEqual(len(before.split('\n')) - len(after['shown_text'].split('\n')), 1)

    def test_keep_the_row_twice_is_one_keep(self):
        from tests.test_dictation_tables import ROW_2
        self.assertEqual(lc.check_now(self.dictation, self.user, {ROW_2: QUOTE}), dm.DictationJob.SUCCEEDED)
        item = next(item for item in self.payload(self.dictation)['items'] if item['kind'] == 'row')
        self.twice(next(choice['op'] for choice in item['choices'] if choice['choice'] == 'keep_row'))
        self.assertEqual([item for item in self.payload(self.dictation)['items'] if item['kind'] == 'row'], [])

    def test_a_decision_a_typed_field_and_a_gap_twice_are_each_one_act(self):
        self.twice({'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Suite Two'})
        gap = next(item for item in self.payload(self.dictation)['items'] if item['kind'] == 'gap')
        typed = next(choice for choice in gap['choices'] if choice['text'])
        self.twice(dict(typed['op'], **{typed['text']: 'Synthetic gap typed once.'}))
        dictation, draft = tables.review_dictation(self.membership, template=self.template,
                                                   others=[ns.COLONOSCOPY['id'], ns.EGD['id']])
        self.dictation, self.draft = dictation, draft
        entry = self.payload(dictation)['not_in_note'][0]
        self.twice({'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'leave_out'})

    def test_a_tab_that_drew_the_note_before_his_other_act_or_a_check_result_is_refused_changed(self):
        stale = self.payload(self.dictation)
        self.act(self.dictation, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Suite Three'})
        before = self.acts()
        refused = self.post(self.dictation, 'note', {'draft': stale['draft'], 'revision': stale['revision'],
                                                     'op': {'op': 'edit', 'sentence': self.sentence_of('study'),
                                                            'text': 'Typed in the other tab.'}})
        self.assertEqual((refused.status_code, self.refusal(refused)), (409, 'changed'))
        self.assertEqual(self.acts(), before)
        drawn = self.payload(self.dictation)
        self.assertEqual(lc.check_now(self.dictation, self.user), dm.DictationJob.SUCCEEDED)
        refused = self.post(self.dictation, 'note', {'draft': drawn['draft'], 'revision': drawn['revision'],
                                                     'op': {'op': 'edit', 'sentence': self.sentence_of('study'),
                                                            'text': 'Typed before the check ended.'}})
        self.assertEqual((refused.status_code, self.refusal(refused)), (409, 'changed'))
        self.act(self.dictation, {'op': 'edit', 'sentence': self.sentence_of('study'), 'text': 'Typed on the new drawing.'})

    def test_an_act_without_the_revision_or_with_another_shape_is_refused_and_nothing_is_appended(self):
        payload = self.payload(self.dictation)
        op = {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Suite Four'}
        before = self.acts()
        old = self.post(self.dictation, 'note', {'draft': payload['draft'], 'op': op})
        self.assertEqual(old.status_code, 400, "release 4.2's body, {draft, op}: no act is made without the revision")
        for body in ({'draft': payload['draft'], 'revision': str(payload['revision']), 'op': op},
                     {'draft': payload['draft'], 'revision': True, 'op': op},
                     {'draft': payload['draft'], 'revision': payload['revision'], 'op': op, 'again': 1}):
            with self.subTest(body=sorted(body)):
                response = self.post(self.dictation, 'note', body)
                self.assertEqual(response.status_code, 400, response.content)
        for revision in (payload['revision'] - 1, payload['revision'] + 1, -1):
            with self.subTest(revision=revision):
                response = self.post(self.dictation, 'note', {'draft': payload['draft'], 'revision': revision, 'op': op})
                self.assertEqual((response.status_code, self.refusal(response)), (409, 'changed'))
        self.assertEqual(self.acts(), before)


class TheContractNamesTheRevisionTests(SimpleTestCase):
    """ops/verification/dictation-contract.json: the note route takes {draft, revision, op} and names its `changed`
    refusal; the review names its revision (an integer); the answer is as before."""

    def test_the_note_route_takes_the_revision_and_names_its_refusal(self):
        note = next(route for route in CONTRACT['routes'] if route['name'] == 'note')
        self.assertEqual(list(note['request']['keys']), ['draft', 'revision', 'op'])
        self.assertIn('review.revision', note['request']['keys']['revision'])
        self.assertIn('changed', note['refused'])
        self.assertEqual(set(note['answer']['keys']), {'dictation', 'draft', 'edits', 'decisions', 'open'})
        self.assertEqual(CONTRACT['types']['review']['keys']['revision'], 'integer')
