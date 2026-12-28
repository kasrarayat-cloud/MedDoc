"""Release 3, the answers endpoint's new fields (FEATURES-SPEC R3-14; D-F-31, D-F-33, D-F-35 to D-F-37; rulings D-X-63,
D-X-64, D-X-66 and D-X-70): a member's "Use" and "Not right" of a found answer, his change of one, a passage chosen in a
conflict and the corrected date of service, with every refusal; release 2's sends answered exactly as release 2 answers
them; and the answer hold's lock taken before the encounter's row (studio.jobs: the answer hold).

The rounds, found answers and acts are tests.support.found_answers'. The corrected date's cases read lane F's
studio.features (for_workspace), merged into this branch before its tests run. Nothing is sent. Synthetic data only.
"""
from __future__ import annotations

import json
import uuid
from datetime import date

from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import api, customer, decisions, jobs, models, state
from studio.fable import answers, prompts
from tests.support import rounds as r
from tests.support.found_answers import (BIOPSY, CECUM, CODES, Q1, Q3, QUESTIONS, Action, FoundAnswersMixin, Round, act,
                                         acts, found, qid, quote)

NOT_FOUND = {'error': 'Not found.'}
EMPTY = 'An answer cannot be empty. Write it, or leave that question out.'
GASTRO = 'gastroenterology'


class AnswersCase(FoundAnswersMixin, r.CustomerCase, TestCase):
    pass


class ReleaseTwoSendTests(AnswersCase):
    def test_a_send_with_no_field_of_release_3_is_answered_exactly_as_release_2_answers_it(self):
        enc, round_, _ = self.searched()
        body = {'answers': [{'question_id': qid(round_, 'q1'), 'text': 'Yes, from the cecum.'}], 'found': [],
                'changes': [], 'service_date': None}
        self.assertFalse(decisions.release_3_send(body))
        started = self.accepted(enc, body)
        self.assertEqual((started['number'], started['trigger']), (2, 'answers'))
        answer = models.CodingAnswer.objects.get(encounter=enc)
        self.assertEqual((answer.answer, answer.replaces_found_id, answer.chosen_from_id),
                         ('Yes, from the cecum.', None, None))
        self.assertFalse(Action.objects.exists())
        # round 2 is queued: release 2's record_answers answers "no questions", where record_changes would say "busy"
        again = self.send(enc, body)
        self.assertEqual((again.status_code, again.json()['error']), (409, decisions.NO_QUESTIONS))

    def test_each_field_of_release_3_routes_a_send_to_record_changes(self):
        answer = {'question_id': 'x', 'text': 'Yes.'}
        for body, expected in (({'answers': [answer]}, False), ({'answers': [answer], 'found': None}, False),
                               ({'service_date': None, 'changes': [], 'found': []}, False),
                               ({'answers': [{**answer, 'chosen_from': None}]}, False),
                               ({'service_date': ''}, True), ({'service_date': '2026-11-01'}, True),
                               ({'found': [{}]}, True), ({'found': {}}, True), ({'changes': 'x'}, True),
                               ({'answers': [{**answer, 'chosen_from': 'y'}]}, True)):
            with self.subTest(body=body):
                self.assertEqual(decisions.release_3_send(body), expected)


class UseAndNotRightTests(AnswersCase):
    def test_use_records_his_use_starts_one_round_and_touches_no_other_found_answer(self):
        enc, round_, first = self.searched()
        second = found(round_, 'q2', quotes=[quote(CECUM)])
        started = self.accepted(enc, {'found': [{'found_answer': str(first.pk), 'use': True}]})
        self.assertEqual((started['number'], started['trigger']), (2, 'answers'))
        self.assertEqual(acts(first), [(Action.USED, self.reviewer.pk)])
        self.assertEqual(acts(second), [])  # nothing is used or rejected for him by default (D-F-35)
        self.assertFalse(models.CodingAnswer.objects.exists())
        latest = state.latest_round(enc)
        self.assertEqual((latest.number, latest.trigger, latest.state), (2, Round.ANSWERS, Round.QUEUED))
        event = models.AuditEvent.objects.get(encounter=enc, event='answers.found_used')
        self.assertEqual((event.actor_id, event.data), (self.reviewer.pk, {'round': str(round_.pk), 'number': 1,
                                                                           'count': 1}))
        self.assertFalse(models.AuditEvent.objects.filter(encounter=enc, event='answers.recorded').exists())

    def test_use_all_found_answers_names_each_of_them(self):
        enc, round_, first = self.searched()
        second = found(round_, 'q2', quotes=[quote(CECUM)])
        self.accepted(enc, {'found': [{'found_answer': str(first.pk), 'use': True},
                                      {'found_answer': str(second.pk), 'use': True}]})
        self.assertEqual([acts(first), acts(second)], [[(Action.USED, self.reviewer.pk)]] * 2)
        self.assertEqual(models.AuditEvent.objects.get(encounter=enc, event='answers.found_used').data['count'], 2)

    def test_use_is_refused_on_one_not_accepted_already_acted_on_or_not_of_the_latest_round(self):
        enc, round_, first = self.searched()
        unaccepted = found(round_, 'q2', accepted=False, quotes=[quote(CECUM)])
        self.refused(enc, {'found': [{'found_answer': str(unaccepted.pk), 'use': True}]}, 409, decisions.ROUND_CHANGED)
        act(first, Action.REJECTED, actor=self.reviewer)
        self.refused(enc, {'found': [{'found_answer': str(first.pk), 'use': True}]}, 409, decisions.ROUND_CHANGED)
        later, _round, fresh = self.searched(title='Synthetic later note')
        r.write_round(later, codes=CODES, questions=QUESTIONS[:1])  # round 2, done: round 1's found answers are past
        self.refused(later, {'found': [{'found_answer': str(fresh.pk), 'use': True}]}, 409, decisions.ROUND_CHANGED)

    def test_a_standing_hold_refuses_use_with_its_sentence_and_lets_not_right_through(self):
        enc, round_, first = self.searched()
        second = found(round_, 'q2', quotes=[quote(CECUM)])
        operator_user = r.f.user('synthetic-operator')
        # set after the page was read: the click reads the hold again (D-F-36)
        hold = models.AnswerHold.objects.create(note='Synthetic: paused.', set_by=operator_user)
        self.refused(enc, {'found': [{'found_answer': str(first.pk), 'use': True}]}, 409, decisions.ANSWERS_PAUSED)
        self.assertEqual(decisions.ANSWERS_PAUSED,
                         'Answers found in the document are paused; answer the question yourself.')
        self.accepted(enc, {'found': [{'found_answer': str(second.pk), 'use': False}]})
        self.assertEqual(acts(second), [(Action.REJECTED, self.reviewer.pk)])
        self.assertEqual(models.AuditEvent.objects.get(encounter=enc, event='answers.found_rejected').data,
                         {'round': str(round_.pk), 'number': 1, 'count': 1})
        models.AnswerHoldRelease.objects.create(hold=hold, released_by=operator_user, note='Synthetic: resumed.')
        later, _round, fresh = self.searched(title='Synthetic second note')
        self.accepted(later, {'found': [{'found_answer': str(fresh.pk), 'use': True}]})
        self.assertEqual(acts(fresh), [(Action.USED, self.reviewer.pk)])

    def test_not_right_alone_starts_a_round_after_an_automatic_round_that_asks_nothing(self):
        enc, round_, first = self.searched()
        auto = self.automatic(enc, round_, first)
        self.assertEqual(decisions.round_questions(auto), [])  # release 2's record_answers would refuse: no question
        self.assertEqual(self.accepted(enc, {'found': [{'found_answer': str(first.pk), 'use': False}]})['number'], 3)
        self.assertEqual(acts(first), [(Action.USED_AUTO, None), (Action.REJECTED, self.reviewer.pk)])
        self.assertEqual(models.AuditEvent.objects.get(encounter=enc, event='answers.found_rejected').data,
                         {'round': str(auto.pk), 'number': 2, 'count': 1})

    def test_not_right_and_a_change_are_accepted_while_the_automatic_round_asks_something(self):
        enc, round_, first = self.searched()
        second = found(round_, 'q2', quotes=[quote(CECUM)])
        self.automatic(enc, round_, first, second,
                       questions=[{'id': 'q1', 'text': Q3, 'lines': ['L1'], 'codes': ['45385'], 'source': 'reader'}])
        self.accepted(enc, {'found': [{'found_answer': str(first.pk), 'use': False}],
                            'changes': [{'found_answer': str(second.pk), 'text': 'It was not reached.'}]})
        self.assertEqual((acts(first)[-1], acts(second)[-1]),
                         ((Action.REJECTED, self.reviewer.pk), (Action.CHANGED, self.reviewer.pk)))

    def test_a_rejection_of_one_not_in_force_and_a_change_of_one_neither_in_force_nor_withdrawn_are_refused(self):
        enc, round_, first = self.searched()
        second = found(round_, 'q2', quotes=[quote(CECUM)])
        self.automatic(enc, round_, first, second)
        act(first, Action.REJECTED, actor=self.reviewer)
        act(second, Action.WITHDRAWN, actor=r.f.user('synthetic-operator'))
        for body in ({'found': [{'found_answer': str(first.pk), 'use': False}]},
                     {'changes': [{'found_answer': str(first.pk), 'text': 'No.'}]},
                     {'found': [{'found_answer': str(second.pk), 'use': False}]},
                     {'found': [{'found_answer': str(second.pk), 'use': True}]}):
            with self.subTest(body=body):
                self.refused(enc, body, 409, decisions.ROUND_CHANGED)
        other, other_round, _ = self.searched(title='Synthetic third note')
        unaccepted = found(other_round, 'q2', accepted=False, quotes=[quote(CECUM)])
        self.refused(other, {'found': [{'found_answer': str(unaccepted.pk), 'use': False}]}, 409,
                     decisions.ROUND_CHANGED)


class ChangeTests(AnswersCase):
    def test_a_change_alone_puts_his_own_answer_in_place_of_the_found_one(self):
        enc, round_, first = self.searched()
        self.automatic(enc, round_, first)
        self.assertEqual(self.accepted(enc, {'changes': [{'found_answer': str(first.pk),
                                                          'text': '  No biopsy was taken.  '}]})['number'], 3)
        answer = models.CodingAnswer.objects.get(encounter=enc)
        self.assertEqual((answer.round_id, answer.question, answer.answer, answer.answered_by_id,
                          answer.replaces_found_id, answer.chosen_from_id),
                         (round_.pk, Q1, 'No biopsy was taken.', self.reviewer.pk, first.pk, None))
        self.assertEqual(acts(first), [(Action.USED_AUTO, None), (Action.CHANGED, self.reviewer.pk)])
        self.assertEqual(models.AuditEvent.objects.get(encounter=enc, event='answers.found_changed').data,
                         {'found_answer': str(first.pk)})
        latest = state.latest_round(enc)
        self.assertEqual((latest.number, latest.trigger), (3, Round.ANSWERS))
        self.assertEqual(latest.context['answers'], [{'question': Q1, 'answer': 'No biopsy was taken.'}])

    def test_a_found_answer_the_operator_withdrew_can_be_changed(self):
        enc, round_, first = self.searched()
        self.automatic(enc, round_, first)
        act(first, Action.WITHDRAWN, actor=r.f.user('synthetic-operator'))
        self.accepted(enc, {'changes': [{'found_answer': str(first.pk), 'text': 'Yes, two from the cecum.'}]})
        self.assertEqual(acts(first)[-1], (Action.CHANGED, self.reviewer.pk))
        self.assertEqual(models.CodingAnswer.objects.get(encounter=enc).replaces_found_id, first.pk)


class BoundToTheEncounterTests(AnswersCase):
    def test_a_found_answer_of_any_other_encounter_is_the_same_404(self):
        enc, round_, _ = self.searched()
        sibling_enc, _round, sibling = self.searched(title='Synthetic sibling note')
        act(sibling, Action.USED_AUTO)  # in force: if it were not bound, its rejection or change would be accepted
        stranger_enc = r.f.encounter(self.other_ws, self.outsider, title='Synthetic other practice note')
        r.f.paste(stranger_enc, self.outsider)
        stranger = found(r.write_round(stranger_enc, codes=CODES, questions=QUESTIONS))
        act(stranger, Action.USED_AUTO)
        unknown = self.client.post(f'/api/encounters/{uuid.uuid4()}/answers', data=json.dumps({'answers': []}),
                                   content_type='application/json')
        self.assertEqual((unknown.status_code, unknown.json()), (404, NOT_FOUND))
        for name, ident in (('this practice', str(sibling.pk)), ('another practice', str(stranger.pk)),
                            ('no found answer', str(uuid.uuid4())), ('no id at all', 'not-an-id')):
            for form, body in (('use', {'found': [{'found_answer': ident, 'use': True}]}),
                               ('not right', {'found': [{'found_answer': ident, 'use': False}]}),
                               ('change', {'changes': [{'found_answer': ident, 'text': 'No.'}]}),
                               ('chosen', {'answers': [{'question_id': qid(round_, 'q1'), 'text': 'x',
                                                        'chosen_from': ident}]})):
                with self.subTest(found_answer=name, form=form):
                    self.assertEqual(self.refused(enc, body, 404, 'Not found.').json(), NOT_FOUND)
        self.assertEqual([acts(sibling), acts(stranger)], [[(Action.USED_AUTO, None)]] * 2)
        self.assertEqual([Round.objects.filter(encounter=item).count() for item in (sibling_enc, stranger_enc)], [1, 1])


class ChosenPassageTests(AnswersCase):
    def conflict(self, quotes):
        enc = self.encounter(pdf=False)
        round_ = r.write_round(enc, codes=CODES, questions=QUESTIONS)
        return enc, round_, found(round_, 'q1', accepted=False, outcome=answers.CONFLICTING, quotes=quotes)

    def chosen(self, round_, text, key='q1', ident=None):
        return {'answers': [{'question_id': qid(round_, key), 'text': text, 'chosen_from': ident}]}

    def test_a_passage_he_chose_is_his_answer_with_chosen_from_and_anything_else_is_refused(self):
        enc, round_, conflict = self.conflict([quote(BIOPSY, 1), quote('No biopsy was taken.', 2)])
        options = answers.options({'outcome': conflict.outcome, 'quotes': conflict.quotes})
        self.assertEqual(options, [f'The document says: «{BIOPSY}» (page 1)',
                                   'The document says: «No biopsy was taken.» (page 2)'])
        ident = str(conflict.pk)
        for name, body in (('an altered passage', self.chosen(round_, options[0].replace('Two', 'Three'), ident=ident)),
                           ('the other question', self.chosen(round_, options[0], key='q2', ident=ident)),
                           ('his own words', self.chosen(round_, 'Yes, two biopsies.', ident=ident))):
            with self.subTest(case=name):
                # release 2's refusal of a stale page, exactly: the page reloads (the lead's decision A-Q2)
                self.assertEqual(self.refused(enc, body, 409, decisions.ROUND_CHANGED).json(),
                                 {'error': 'This coding review has changed. Reload to see the latest.', 'details': {}})
        answered = found(round_, 'q2', quotes=[quote(CECUM)])  # accepted: no conflict, so no option
        self.refused(enc, self.chosen(round_, f'The document says: «{CECUM}» (page 1)', key='q2',
                                      ident=str(answered.pk)), 409, decisions.ROUND_CHANGED)
        self.accepted(enc, self.chosen(round_, options[1], ident=ident))
        answer = models.CodingAnswer.objects.get(encounter=enc)
        self.assertEqual((answer.question, answer.answer, answer.chosen_from_id, answer.replaces_found_id),
                         (Q1, options[1], conflict.pk, None))
        self.assertEqual(acts(conflict), [])  # a choice is his own answer, never an act on the found answer
        self.assertEqual(models.AuditEvent.objects.get(encounter=enc, event='answers.recorded').data,
                         {'round': str(round_.pk), 'number': 1, 'count': 1})

    def test_with_one_located_passage_there_is_no_option(self):
        enc, round_, conflict = self.conflict([quote(BIOPSY, 1)])
        self.refused(enc, self.chosen(round_, f'The document says: «{BIOPSY}» (page 1)', ident=str(conflict.pk)), 409,
                     decisions.ROUND_CHANGED)

    def test_one_sentence_a_pasted_text_says_twice_is_one_passage_and_no_option(self):
        # refutation round 1 (A-r1-support-2): its two places render alike (no page, D-X-66), so it is one passage - help,
        # never chosen "between passages that say different things" - as the page shows it (customer.found_quotes)
        said = 'No polyps were seen.'
        enc, round_, conflict = self.conflict([{'text': said, 'page': None, 'start': 62, 'end': 82},
                                               {'text': said, 'page': None, 'start': 120, 'end': 140}])
        self.assertEqual(answers.options({'outcome': conflict.outcome, 'quotes': conflict.quotes}), [])
        self.refused(enc, self.chosen(round_, f'The document says: «{said}»', ident=str(conflict.pk)), 409,
                     decisions.ROUND_CHANGED)
        self.assertFalse(models.CodingAnswer.objects.filter(encounter=enc).exists())

    def test_no_passage_is_an_option_when_one_cannot_fit_an_answer(self):
        # D-X-66: offering some passages and not others would be selective, so one that cannot fit withholds them all
        edge = answers.CODING_ANSWER_CHARS - len(answers.chosen_rendering(quote('', 2)))
        for length, fits in ((edge, True), (edge + 1, False)):
            with self.subTest(length=length):
                enc, round_, conflict = self.conflict([quote(BIOPSY, 1), quote('x' * length, 2)])
                body = self.chosen(round_, answers.chosen_rendering(quote(BIOPSY, 1)), ident=str(conflict.pk))
                if fits:
                    self.accepted(enc, body)
                else:
                    self.refused(enc, body, 409, decisions.ROUND_CHANGED)
        # all or none: two passages that fit are no options beside a third that cannot fit, so neither is chosen
        enc, round_, conflict = self.conflict([quote(BIOPSY, 1), quote(CECUM, 3), quote('x' * (edge + 1), 2)])
        for text in (BIOPSY, CECUM):
            with self.subTest(chosen=text):
                page = 1 if text == BIOPSY else 3
                body = self.chosen(round_, answers.chosen_rendering(quote(text, page)), ident=str(conflict.pk))
                self.refused(enc, body, 409, decisions.ROUND_CHANGED)


class CorrectedDateTests(AnswersCase):
    """The corrected date of service (D-F-31, D-X-64): ICD-10 on for the workspace, read through lane F's
    studio.features.for_workspace."""

    def setUp(self):
        super().setUp()
        specialty, _ = models.Category.objects.get_or_create(
            slug=GASTRO, defaults={'name': 'Gastroenterology', 'profiles_version': 'synthetic@1'})
        models.Workspace.objects.filter(pk=self.ws.pk).update(category=specialty)
        self.enc = self.encounter(pdf=False)  # entered at upload: 2026-11-02, medicare
        r.write_round(self.enc, codes=[r.row('45385', 'ready')])  # done, asking nothing

    @override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=(GASTRO,))
    def test_a_corrected_date_alone_is_kept_beside_the_entered_one_and_audited_without_it(self):
        self.assertEqual(self.accepted(self.enc, {'service_date': '2026-10-30'})['number'], 2)
        self.assertEqual(models.Encounter.objects.get(pk=self.enc.pk).user_values,
                         {'service_date': '2026-11-02', 'insurance': 'medicare', 'service_date_corrected': '2026-10-30'})
        event = models.AuditEvent.objects.get(encounter=self.enc, event='encounter.service_date_corrected')
        self.assertEqual((event.actor_id, event.data), (self.reviewer.pk, {}))
        self.assertFalse([data for data in models.AuditEvent.objects.values_list('data', flat=True)
                          if '2026-10-30' in json.dumps(data)])

    @override_settings(ICD10='checker', AUTO_ANSWER='off', FEATURE_SPECIALTIES=(GASTRO,))
    def test_checker_is_icd10_on(self):
        self.accepted(self.enc, {'service_date': '2026-10-30'})

    # A correction where ICD-10 is off is refused as release 2 refuses a stale page, so the page reloads without it (the
    # lead's decision A-Q2): 409 and "This coding review has changed. Reload to see the latest.", details empty.
    @override_settings(ICD10='off', AUTO_ANSWER='off', FEATURE_SPECIALTIES=(GASTRO,))
    def test_with_icd10_off_a_correction_is_refused(self):
        self.assertEqual(self.refused(self.enc, {'service_date': '2026-10-30'}, 409, decisions.ROUND_CHANGED).json(),
                         {'error': 'This coding review has changed. Reload to see the latest.', 'details': {}})

    @override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('neurosurgery',))
    def test_outside_the_features_specialties_a_correction_is_refused(self):
        self.refused(self.enc, {'service_date': '2026-10-30'}, 409, decisions.ROUND_CHANGED)

    @override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=(GASTRO,))
    def test_an_empty_or_malformed_date_and_a_viewers_correction_are_refused(self):
        for value in ('', '   ', '2026-13-01', '2026-02-30', '20261030', 20261030, ['2026-10-30']):
            with self.subTest(value=value):
                self.refused(self.enc, {'service_date': value}, 400, api.CORRECTED_DATE_FORM)
        self.refused(self.enc, {'service_date': '2026-10-30'}, 403, api.REVIEWER_ONLY,
                     client=self.client_for(self.viewer))

    def finish(self, enc):
        """The round the last send queued, done as the worker leaves it (its job succeeded): nothing runs."""
        models.Job.objects.filter(encounter=enc, state=models.Job.QUEUED).update(state=models.Job.SUCCEEDED)
        Round.objects.filter(pk=state.latest_round(enc).pk).update(state=Round.DONE)

    @override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=(GASTRO,))
    def test_the_round_a_correction_starts_carries_it_and_its_coder_is_told_it(self):
        # refutation round 1 (A-r1-idempotent-1; D-X-65, R3-14, D-F-31): the next round's context carries the corrected
        # date beside the date entered at upload, its coder is told it in D-X-65's own sentence, and the official lists
        # are read for it - as the page reads it - never for the date typed at upload
        first = state.latest_round(self.enc)
        self.assertNotIn('service_date_corrected', first.context)
        self.accepted(self.enc, {'service_date': '2026-10-30'})
        second = state.latest_round(self.enc)
        # round 1 was written before ICD-10 was on (setUp): round 2 adds the mode and the correction, nothing else
        self.assertEqual(second.context, {**first.context, 'icd10': 'on', 'service_date_corrected': '2026-10-30'})
        self.assertEqual(second.context['service_date'], '2026-11-02')  # the date entered at upload stays
        told = ('The practice corrected the date of service after upload (not part of the document): 2026-10-30.')
        self.assertEqual(prompts.reader_instruction(second.context),
                         prompts.reader_instruction(first.context).replace('insurance: Medicare.',
                                                                           f'insurance: Medicare. {told}'))
        self.assertNotIn(told, prompts.reader_instruction(first.context))
        self.assertEqual((jobs._lists_date(first), jobs._lists_date(second)), (date(2026, 11, 2), date(2026, 10, 30)))
        self.assertEqual(customer.round_service_date(second), date(2026, 10, 30))

    @override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=(GASTRO,))
    def test_the_round_a_correction_starts_is_coded_with_it(self):
        # the shipped path, end to end: the endpoint, then the code stage with the fake coder (nothing is sent) - both
        # requests carry the correction, and the round records the lists as read for the corrected date
        self.accepted(self.enc, {'service_date': '2026-10-30'})
        fake = self.use(r.f.FakeCoder(reader=r.f.succeeded(r.dx_reader_message(r.READER_DX)),
                                      checker=r.f.succeeded(r.dx_checker_message(r.CHECKER_DX))))
        self.run_next()
        second = state.latest_round(self.enc)
        self.assertEqual(second.state, Round.DONE)
        told = 'The practice corrected the date of service after upload (not part of the document): 2026-10-30.'
        self.assertEqual([(role, told in json.dumps(request.params)) for role, request in fake.calls],
                         [('reader', True), ('checker', True)])
        self.assertEqual(second.diagnosis_reference['service_date_used'], '2026-10-30')

    def test_a_round_made_with_icd10_off_never_carries_a_correction(self):
        # D-X-65: the key only with ICD-10 on - a round made once ICD-10 is off keeps release 2's context exactly, its
        # coder told the date entered at upload alone
        models.Encounter.objects.filter(pk=self.enc.pk).update(
            user_values={'service_date': '2026-11-02', 'insurance': 'medicare', 'service_date_corrected': '2026-10-30'})
        for settings_ in ({'ICD10': 'off', 'FEATURE_SPECIALTIES': (GASTRO,)},
                          {'ICD10': 'on', 'FEATURE_SPECIALTIES': ('neurosurgery',)}):
            with self.subTest(**settings_), override_settings(AUTO_ANSWER='off', **settings_):
                context = jobs.context_snapshot(models.Encounter.objects.get(pk=self.enc.pk))
                self.assertEqual(context, {'service_date': '2026-11-02', 'insurance': 'medicare', 'answers': []})
                self.assertNotIn('corrected', prompts.practice_context(context))

    @override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=(GASTRO,))
    def test_the_correction_in_force_sent_again_is_a_page_left_open(self):
        # refutation round 1 (A-r1-idempotent-3; R3-14: a page left open is refused 409): the same correction sent again
        # - a second tab, the form offered again after a lost response - changes nothing and would pay for the same reads
        # again, so it is refused as release 2 refuses a stale page and nothing is recorded; a different date is not
        self.accepted(self.enc, {'service_date': '2026-10-30'})
        self.finish(self.enc)
        self.refused(self.enc, {'service_date': '2026-10-30'}, 409, decisions.ROUND_CHANGED)
        self.assertEqual(self.accepted(self.enc, {'service_date': '2026-10-29'})['number'], 3)
        self.finish(self.enc)
        # beside another field the same date is dropped: his answer is recorded, the correction is not again
        asking = r.write_round(self.enc, codes=CODES, questions=QUESTIONS)
        self.assertEqual(self.accepted(self.enc, {'service_date': '2026-10-29', 'answers': [
            {'question_id': qid(asking, 'q1'), 'text': 'Yes, two from the cecum.'}]})['number'], 5)
        self.assertEqual(models.CodingAnswer.objects.get(encounter=self.enc).answer, 'Yes, two from the cecum.')
        self.assertEqual(models.AuditEvent.objects.filter(encounter=self.enc,
                                                          event='encounter.service_date_corrected').count(), 2)
        self.assertEqual(models.Encounter.objects.get(pk=self.enc.pk).user_values['service_date_corrected'],
                         '2026-10-29')

    @override_settings(ICD10='on', AUTO_ANSWER='off', CMS_FACTS='checker', FEATURE_SPECIALTIES=(GASTRO,))
    def test_the_correction_in_force_is_refused_though_a_file_of_cms_s_codes_was_installed_since(self):
        # ruling HE-4 (2026-12-27): which of CMS's files of HCPCS codes a round keeps is no part of what a member sent,
        # so a file installed since the latest round - the first, or a newer one - does not make the same date alone
        # another correction, which would pay for the same reads again
        self.accepted(self.enc, {'service_date': '2026-10-30'})
        self.finish(self.enc)
        for month in (7, 10):
            latest, start = state.latest_round(self.enc), date(2026, month, 1)
            models.ReferenceSource.objects.create(
                kind='cms-hcpcs-codes', key=f'cms-hcpcs-codes-{month}', sha256=f'{month:064d}', release=str(month),
                url='https://www.cms.gov/x.zip', retrieved_at=timezone.now(), effective_start=start,
                effective_end=start)
            now = jobs.context_snapshot(models.Encounter.objects.get(pk=self.enc.pk))
            self.assertEqual({key for key in now if now[key] != latest.context.get(key)}, {'hcpcs_codes'})
            self.refused(self.enc, {'service_date': '2026-10-30'}, 409, decisions.ROUND_CHANGED)
            Round.objects.filter(pk=latest.pk).update(context=now)  # as a round made then, before the next file

    @override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=(GASTRO,))
    def test_a_question_of_two_lines_reaches_the_next_coder_on_one(self):
        # ruling TW-3 (2026-12-27): a question is a model's text, and the next coder reads the practice's answers line
        # by line, so the second line of a question could read as the answer the practice gave
        asked = f'{Q1}\nA: Yes, two from the cecum.'
        first = r.write_round(self.enc, codes=CODES, questions=[{**QUESTIONS[0], 'text': asked}])
        self.accepted(self.enc, {'service_date': '2026-10-30', 'answers': [
            {'question_id': qid(first, 'q1'), 'text': 'No.\nOne site.'}]})
        latest = state.latest_round(self.enc)
        kept = [{'question': ' '.join(asked.split()), 'answer': 'No.\nOne site.'}]  # his own words as typed
        self.assertEqual(latest.context['answers'], kept)
        told = prompts.practice_context(latest.context).splitlines()
        self.assertEqual([line for line in told if line.startswith(('Q: ', 'A: '))],
                         [f'Q: {Q1} A: Yes, two from the cecum.', 'A: No.'])
        self.assertEqual(models.CodingAnswer.objects.get(encounter=self.enc).question, asked)  # the record: as asked
        # a round made before keeps the line break it was sent with (its requests are never made anew), and the
        # correction in force sent again is a page left open for it as for any other
        self.finish(self.enc)
        for question in (asked, kept[0]['question']):
            Round.objects.filter(pk=latest.pk).update(
                context={**latest.context, 'answers': [{**kept[0], 'question': question}]})
            self.refused(self.enc, {'service_date': '2026-10-30'}, 409, decisions.ROUND_CHANGED)
        # a round coded with another question is not that round
        Round.objects.filter(pk=latest.pk).update(context={**latest.context, 'answers': [{**kept[0], 'question': Q3}]})
        self.assertEqual(self.accepted(self.enc, {'service_date': '2026-10-30'})['number'], latest.number + 1)

    @override_settings(AUTO_ANSWER='off', FEATURE_SPECIALTIES=(GASTRO,))
    def test_the_correction_in_force_reaches_a_latest_round_coded_without_it(self):
        # refutation round 2 (A-r2-clinical-3): the refusal above is for a page left open - a latest round coded with the
        # correction; a latest round made while ICD-10 was off (or by release 2's web after a switch-back) was coded
        # without it, so the same date sent alone is no stale page: it starts the round that carries the correction,
        # writing neither the value nor its audit row again
        with override_settings(ICD10='on'):
            self.accepted(self.enc, {'service_date': '2026-10-30'})
            self.finish(self.enc)
        with override_settings(ICD10='off'):
            third = r.write_round(self.enc, codes=[r.row('45385', 'ready')])  # done, asking nothing
        self.assertEqual(third.context, {'service_date': '2026-11-02', 'insurance': 'medicare', 'answers': []})
        with override_settings(ICD10='on'):
            self.assertEqual(self.accepted(self.enc, {'service_date': '2026-10-30'})['number'], 4)
            fourth = state.latest_round(self.enc)
            self.assertEqual(fourth.context, {**third.context, 'icd10': 'on', 'service_date_corrected': '2026-10-30'})
            self.assertEqual(models.AuditEvent.objects.filter(encounter=self.enc,
                                                              event='encounter.service_date_corrected').count(), 1)
            self.assertEqual(models.Encounter.objects.get(pk=self.enc.pk).user_values['service_date_corrected'],
                             '2026-10-30')
            # coded with it now: the same date sent alone again is a page left open
            self.finish(self.enc)
            self.refused(self.enc, {'service_date': '2026-10-30'}, 409, decisions.ROUND_CHANGED)


def unknown_send(round_, purpose=jobs.READER):
    """A send of ``round_`` that may have reached the vendor with no outcome known and no operator's reconcile (FIX-SPEC
    4): an UNKNOWN run of it, as the stale sweep leaves one after a worker died inside the send."""
    return models.ProviderRun.objects.create(
        encounter=round_.encounter, revision=round_.revision, provider=jobs.PROVIDER, adapter_version=jobs.ADAPTER_VERSION,
        request_sha256='0' * 64, request_body={}, contexts=[], state=models.ProviderRun.UNKNOWN, sent=True,
        purpose=purpose, scope={'round': str(round_.pk), 'worst_usd': '0.01'})


class ReconcileFirstTests(AnswersCase):
    """FIX-SPEC 4 (refutation round 1, A-r1-idempotent-0): while a send of the latest round may have reached the vendor
    with no outcome known and no operator's reconcile, its read is sent again by nobody - a corrected date, a "Not right"
    or a change no more than Retry and Resume (jobs.awaiting_reconcile, RECONCILE_FIRST, release 2's sentence); each is
    accepted once the run is reconciled."""

    def unknown(self, round_, round_state=Round.FAILED):
        fields = ({'failure_kind': jobs.UNKNOWN, 'error': jobs.FAILURE_TEXT[jobs.UNKNOWN]} if round_state == Round.FAILED
                  else {})
        Round.objects.filter(pk=round_.pk).update(state=round_state, **fields)
        run = unknown_send(round_)
        self.assertTrue(jobs.awaiting_reconcile(round_))
        return run

    def reconcile(self, enc, run):
        operator_user = models.User.objects.filter(username='synthetic-operator').first() or r.f.user('synthetic-operator')
        self.assertTrue(jobs.reconcile(enc, run, operator_user, 'The vendor console shows one bill.'))

    @override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=(GASTRO,))
    def test_a_corrected_date_waits_for_the_reconcile_as_retry_and_resume_do(self):
        specialty, _ = models.Category.objects.get_or_create(
            slug=GASTRO, defaults={'name': 'Gastroenterology', 'profiles_version': 'synthetic@1'})
        models.Workspace.objects.filter(pk=self.ws.pk).update(category=specialty)
        for round_state, act in ((Round.FAILED, 'retry'), (Round.CANCELLED, 'resume')):
            with self.subTest(round_state=round_state):
                enc = self.encounter(pdf=False, title=f'Synthetic {round_state} note')
                run = self.unknown(r.write_round(enc, codes=[r.row('45385', 'ready')]), round_state)
                self.refused(enc, {'service_date': '2026-10-30'}, 409, jobs.RECONCILE_FIRST)
                release_2 = self.client.post(f'/api/encounters/{enc.pk}/{act}')  # release 2's own door, alike
                self.assertEqual((release_2.status_code, release_2.json()['error']), (409, jobs.RECONCILE_FIRST))
                self.reconcile(enc, run)
                self.assertEqual(self.accepted(enc, {'service_date': '2026-10-30'})['number'], 2)

    def test_not_right_and_a_change_wait_for_the_reconcile(self):
        for name, body in (('not right', lambda row: {'found': [{'found_answer': str(row.pk), 'use': False}]}),
                           ('a change', lambda row: {'changes': [{'found_answer': str(row.pk),
                                                                  'text': 'No biopsy was taken.'}]})):
            with self.subTest(send=name):
                enc, _round, row = self.searched(title=f'Synthetic note, {name}')
                mine = self.members_round(enc, row)  # his "Use" started round 2: the found answer is in force
                run = self.unknown(mine)  # its reader's send ended unknown, nobody reconciled it
                self.refused(enc, body(row), 409, jobs.RECONCILE_FIRST)
                self.assertEqual(acts(row), [(Action.USED, self.reviewer.pk)])
                self.reconcile(enc, run)
                self.assertEqual(self.accepted(enc, body(row))['number'], 3)


class AgentTests(AnswersCase):
    @override_settings(SYNTHETIC_ONLY=False, ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=(GASTRO,))
    def test_on_real_documents_an_agent_may_correct_the_date_and_choose_a_passage(self):
        # refutation round 1 (A-r1-agent-2): the refusal's limit - R3-14 and D-F-37 refuse an agent's found answers and
        # changes only; D-X-64 lets can_review correct the date, and a chosen passage is his own answer (D-F-33), not an
        # act on the found answer - so neither is refused on real documents
        specialty, _ = models.Category.objects.get_or_create(
            slug=GASTRO, defaults={'name': 'Gastroenterology', 'profiles_version': 'synthetic@1'})
        models.Workspace.objects.filter(pk=self.ws.pk).update(category=specialty)
        agent = self.client_for(self.agent)
        enc = self.encounter(pdf=False)
        r.write_round(enc, codes=[r.row('45385', 'ready')])  # done, asking nothing
        self.accepted(enc, {'service_date': '2026-10-30'}, client=agent)
        self.assertEqual(models.Encounter.objects.get(pk=enc.pk).user_values['service_date_corrected'], '2026-10-30')
        other = self.encounter(pdf=False, title='Synthetic conflict note')
        round_ = r.write_round(other, codes=CODES, questions=QUESTIONS)
        conflict = found(round_, 'q1', accepted=False, outcome=answers.CONFLICTING,
                         quotes=[quote(BIOPSY, 1), quote('No biopsy was taken.', 2)])
        option = answers.options({'outcome': conflict.outcome, 'quotes': conflict.quotes})[1]
        self.accepted(other, {'answers': [{'question_id': qid(round_, 'q1'), 'text': option,
                                           'chosen_from': str(conflict.pk)}]}, client=agent)
        self.assertEqual(models.CodingAnswer.objects.get(encounter=other).chosen_from_id, conflict.pk)

    @override_settings(SYNTHETIC_ONLY=False)
    def test_on_real_documents_an_agents_found_answers_and_changes_are_refused(self):
        enc, round_, first = self.searched()
        second = found(round_, 'q2', quotes=[quote(CECUM)])
        agent = self.client_for(self.agent)
        for body in ({'found': [{'found_answer': str(first.pk), 'use': True}]},
                     {'found': [{'found_answer': str(first.pk), 'use': False}]},
                     {'changes': [{'found_answer': str(second.pk), 'text': 'No.'}]}):
            with self.subTest(body=body):
                self.refused(enc, body, 403, decisions.PERSON_APPROVES, client=agent)
        self.assertEqual(decisions.PERSON_APPROVES, 'On real documents a person approves this.')
        # one constant for the two same-word refusals - this one and record's of a diagnosis (A-12 of the lead's
        # decisions-5): no second name in decisions holds the sentence
        self.assertEqual([name for name, value in vars(decisions).items() if value == decisions.PERSON_APPROVES],
                         ['PERSON_APPROVES'])
        self.accepted(enc, {'found': [{'found_answer': str(first.pk), 'use': True}]})  # a person is not refused
        self.assertEqual(acts(first), [(Action.USED, self.reviewer.pk)])

    def test_on_synthetic_documents_an_agent_may_use_a_found_answer(self):
        enc, round_, first = self.searched()
        self.accepted(enc, {'found': [{'found_answer': str(first.pk), 'use': True}]}, client=self.client_for(self.agent))
        self.assertEqual(acts(first), [(Action.USED, self.agent.pk)])


class SendRuleTests(AnswersCase):
    def test_a_send_while_a_job_of_the_encounter_runs_is_refused(self):
        enc, round_, first = self.searched()
        self.automatic(enc, round_, first)
        jobs.start_round(enc, enc.current_revision, Round.ANSWERS, self.reviewer)  # round 3 queued, with its job
        for body in ({'found': [{'found_answer': str(first.pk), 'use': False}]},
                     {'changes': [{'found_answer': str(first.pk), 'text': 'No.'}]}):
            with self.subTest(body=body):
                self.refused(enc, body, 409, jobs.BUSY_MESSAGE)

    def test_the_shape_of_a_send_is_checked_before_anything_is_read(self):
        enc, round_, first = self.searched()
        ident = str(first.pk)
        for body, message in (
                ({'found': 'all'}, decisions.FOUND_ITEM),
                ({'found': [ident]}, decisions.FOUND_ITEM),
                ({'found': [{'found_answer': ident, 'use': 'yes'}]}, decisions.FOUND_ITEM),
                ({'found': [{'found_answer': ident, 'use': 1}]}, decisions.FOUND_ITEM),
                ({'found': [{'use': True}]}, decisions.FOUND_ITEM),
                ({'changes': {'found_answer': ident}}, decisions.CHANGE_ITEM),
                ({'changes': ['No.']}, decisions.CHANGE_ITEM),
                ({'changes': [{'text': 'No.'}]}, decisions.CHANGE_ITEM),
                ({'changes': [{'found_answer': ident}]}, EMPTY),
                ({'changes': [{'found_answer': ident, 'text': '   '}]}, EMPTY),
                ({'changes': [{'found_answer': ident, 'text': 7}]}, 'An answer must be text.'),
                ({'changes': [{'found_answer': ident, 'text': 'x' * 2001}]},
                 'An answer can be at most 2,000 characters. Shorten it, then send.'),
                ({'found': [{'found_answer': ident, 'use': True}, {'found_answer': ident, 'use': False}]},
                 decisions.FOUND_TWICE),
                ({'found': [{'found_answer': ident.upper(), 'use': False}],
                  'changes': [{'found_answer': ident, 'text': 'No.'}]}, decisions.FOUND_TWICE),
                ({'found': [{'found_answer': ident, 'use': False}] * 51}, 'Send at most 50 answers at once.'),
                # a malformed chosen_from is a malformed send: plain words, never the reload (the lead's decision A-Q2)
                ({'answers': [{'question_id': qid(round_, 'q2'), 'text': 'Yes.', 'chosen_from': 7}]},
                 decisions.CHOSEN_ITEM),
                ({'answers': [{'question_id': qid(round_, 'q2'), 'text': 'Yes.', 'chosen_from': ''}]},
                 decisions.CHOSEN_ITEM),
                ({'found': [{'found_answer': ident, 'use': False}], 'answers': 'Yes.'},
                 'Write an answer to at least one question, then send.')):
            with self.subTest(body=str(body)[:90]):
                self.refused(enc, body, 400, message)
        # accepted as written, in plain words (the lead's decision A-Q4 of decisions-4), so pinned word for word; the
        # other sentence that decision accepted, WITHDRAWN_AGENT_REFUSED, is pinned beside its refusal
        # (tests/test_answer_holds.py)
        self.assertEqual(decisions.CHOSEN_ITEM, 'Each chosen passage names the found answer it was chosen from.')

    def test_a_question_used_and_answered_in_one_send_is_refused_and_not_right_beside_his_answer_is_not(self):
        enc, round_, first = self.searched()
        answer = {'question_id': qid(round_, 'q1'), 'text': 'Yes, two.'}
        self.refused(enc, {'found': [{'found_answer': str(first.pk), 'use': True}], 'answers': [answer]}, 400,
                     decisions.ANSWER_ONCE)
        self.accepted(enc, {'found': [{'found_answer': str(first.pk), 'use': False}], 'answers': [answer]})
        self.assertEqual(acts(first), [(Action.REJECTED, self.reviewer.pk)])
        self.assertEqual(models.CodingAnswer.objects.get(encounter=enc).answer, 'Yes, two.')

    def test_typed_answers_beside_found_answers_keep_release_2s_checks(self):
        enc, round_, first = self.searched()
        self.automatic(enc, round_, first)  # round 2 asks nothing
        self.refused(enc, {'found': [{'found_answer': str(first.pk), 'use': False}],
                           'answers': [{'question_id': qid(round_, 'q2'), 'text': 'Yes.'}]}, 409, decisions.NO_QUESTIONS)
        other, other_round, fresh = self.searched(title='Synthetic second note')
        self.refused(other, {'found': [{'found_answer': str(fresh.pk), 'use': True}],
                             'answers': [{'question_id': str(uuid.uuid4()), 'text': 'Yes.'}]}, 409,
                     decisions.STALE_QUESTIONS)


class HoldLockOrderTests(AnswersCase):
    def test_an_act_on_found_answers_takes_the_holds_lock_before_the_encounters_row_and_reads_the_hold_after(self):
        enc, round_, first = self.searched()
        with CaptureQueriesContext(connection) as queries:
            self.accepted(enc, {'found': [{'found_answer': str(first.pk), 'use': True}]})
        sql = [query['sql'] for query in queries.captured_queries]
        shared = next(index for index, text in enumerate(sql) if 'pg_advisory_xact_lock_shared(' in text)
        row = next(index for index, text in enumerate(sql) if 'FOR UPDATE' in text)
        hold = next(index for index, text in enumerate(sql) if '"studio_answerhold"' in text)
        self.assertLess(shared, row)
        self.assertLess(row, hold)
        self.assertIn(str(jobs.ANSWER_HOLD_LOCK_KEY), sql[shared])

    def test_release_2s_answers_take_no_hold_lock(self):
        enc, round_, _ = self.searched()
        with CaptureQueriesContext(connection) as queries:
            self.accepted(enc, {'answers': [{'question_id': qid(round_, 'q1'), 'text': 'Yes.'}]})
        self.assertEqual([query['sql'] for query in queries.captured_queries if 'pg_advisory' in query['sql']], [])
