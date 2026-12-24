"""The agents' steps (dictation.agents.steps) through the dictation loop: hear, write, check, correct, check once more;
what each step without an answer leaves; and that nothing is sent that may not be, or sent twice."""
from __future__ import annotations

from unittest import mock

from django.test import TestCase, override_settings

from dictation import compose, library
from dictation import models as dm
from dictation.agents import steps
from studio.fable import UNAVAILABLE
from studio.models import AuditEvent
from tests import dictation_agent_support as a
from tests import dictation_support as ds

Dictation, Job, Run = dm.Dictation, dm.DictationJob, dm.DictationRun
OK, AGAIN = Job.SUCCEEDED, Job.FAILED


class StepsCase(TestCase):
    def setUp(self):
        self.user, self.membership = ds.reviewer(ds.practice())

    def run_with(self, answers, dictation=None, **more):
        """(the dictation after the loop, the sender, the jobs run)."""
        dictation = dictation or a.confirmed(self.membership)
        with a.answering(answers, **more) as sender:
            ran = a.loop()
        dictation.refresh_from_db()
        return dictation, sender, ran

    def note_of(self, dictation):
        return compose.read(dictation, compose.live_draft(dictation))


class TheWholePathTests(StepsCase):
    def test_a_dictation_in_auto_is_heard_written_and_checked(self):
        dictation, sender, ran = self.run_with(
            {a.HEAR: [a.heard()], a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]},
            a.confirmed(self.membership, kind=None))
        self.assertEqual(ran, [(a.HEAR, OK), (a.WRITE, OK), (a.CHECK, OK)])
        kind = library.find(a.COLONOSCOPY)
        self.assertEqual((dictation.state, dictation.template_id, dictation.template_version, dictation.template_sha256),
                         (Dictation.REVIEW, kind.id, kind.version, kind.sha256))
        current = self.note_of(dictation)
        self.assertEqual((current.checked, current.findings, current.coded), ('done', [], True))
        self.assertEqual([line['id'] for _section, line in a_lines(current)], ['N1', 'N2', 'N3', 'N4'])
        self.assertEqual([run.purpose for run in Run.objects.order_by('created_at')], [a.HEAR, a.WRITE, a.CHECK])
        self.assertTrue(all(run.sent and run.cost_units and run.requested_model == run.returned_model
                            == steps.AGENTS[run.purpose].model for run in Run.objects.all()))
        self.assertEqual(list(AuditEvent.objects.filter(event__startswith='dictation.').order_by('created_at')
                              .values_list('event', flat=True)),
                         ['dictation.note_counting', 'dictation.note_sending', 'dictation.note_finished',
                          'dictation.type_heard',
                          'dictation.note_counting', 'dictation.note_sending', 'dictation.note_finished',
                          'dictation.note_drafted',
                          'dictation.note_counting', 'dictation.note_sending', 'dictation.note_finished',
                          'dictation.note_checked'])

    def test_what_each_agent_reads(self):
        """The writer reads the outline and the words, the checker the words and the note; no agent the typed header."""
        _dictation, sender, _ran = self.run_with(
            {a.HEAR: [a.heard()], a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]},
            a.confirmed(self.membership, kind=None))
        [hear], [write], [check] = (sender.read_by(step) for step in (a.HEAR, a.WRITE, a.CHECK))
        for text in (hear, write, check):
            self.assertIn('S3 | In the ascending colon there was a 6 mm sessile polyp', text)
            for typed in ds.TYPED.values():
                self.assertNotIn(typed, text) if len(typed) > 10 else None
        self.assertIn(f'{a.COLONOSCOPY} | ', hear)
        self.assertIn('orthopedic-surgery.', hear)  # every other kind too, by name
        self.assertIn('Outline (section | form | what it usually holds):', write)
        self.assertIn('N2 | Location: Ascending colon ; Size: 6 mm ; Shape: Sessile ; Removal: Cold snare | from S3', check)
        self.assertIn('NAMED AS NOT SAID: Quality of the bowel preparation', check)

    def test_what_the_checker_finds_is_corrected_and_checked_once_more(self):
        dictation, sender, ran = self.run_with(
            {a.WRITE: [a.wrong_note()], a.CHECK: [{'findings': [a.WRONG_SIZE]}, a.NOTHING_WRONG], a.FIX: [a.note()]})
        self.assertEqual(ran, [(a.WRITE, OK), (a.CHECK, OK), (a.FIX, OK), (a.CHECK, OK)])
        current = self.note_of(dictation)
        self.assertEqual(current.note['sections'][1]['rows'][0]['cells'][1], '6 mm')
        self.assertEqual((dictation.state, current.checked, current.findings, current.changed),
                         (Dictation.REVIEW, 'done', [], None))
        self.assertIn('The polyp was said to be 6 mm; the row says 16 mm. | suggested: Ascending colon ; 6 mm',
                      sender.read_by(a.FIX)[0])
        self.assertEqual(dm.NoteDraft.objects.filter(replaced_at__isnull=True).count(), 1)

    def test_a_second_check_never_corrects_again(self):
        """What is still wrong after one correction is shown to the doctor, never sent round in a circle."""
        dictation, _sender, ran = self.run_with(
            {a.WRITE: [a.wrong_note()], a.CHECK: [{'findings': [a.WRONG_SIZE]}] * 2, a.FIX: [a.wrong_note()]})
        self.assertEqual([kind for kind, _state in ran], [a.WRITE, a.CHECK, a.FIX, a.CHECK])
        [found] = self.note_of(dictation).findings
        self.assertEqual((dictation.state, found['line'], found['answered']), (Dictation.REVIEW, 'N2', ''))
        self.assertEqual(compose.correction(found), {'op': 'line', 'id': 'N2', 'cells': a.WRONG_SIZE['fix']})

    def test_a_doubt_only_the_doctor_can_settle_is_never_corrected_and_never_lost(self):
        """It is not sent to the correcting agent, and when a newer note is not doubted again it is still asked."""
        dictation, sender, _ran = self.run_with(
            {a.WRITE: [a.wrong_note()], a.CHECK: [{'findings': [a.WRONG_SIZE, a.DOUBT]}, a.NOTHING_WRONG],
             a.FIX: [a.note()]})
        self.assertNotIn(a.DOUBT['note'], sender.read_by(a.FIX)[0])
        [doubt] = self.note_of(dictation).findings
        self.assertEqual((doubt['kind'], doubt['note'], doubt['line']), ('unclear', a.DOUBT['note'], ''))
        alone, _sender, ran = self.run_with({a.WRITE: [a.note()], a.CHECK: [{'findings': [a.DOUBT]}]})
        self.assertEqual([kind for kind, _state in ran], [a.WRITE, a.CHECK])  # a doubt alone: straight to the doctor
        self.assertEqual(self.note_of(alone).findings[0]['line'], 'N3')

    def test_a_character_the_files_cannot_print_is_corrected_like_a_finding(self):
        bad = a.note()
        bad['sections'][0]['lines'][0]['text'] = 'Average risk screening \U0001f600.'
        dictation, sender, ran = self.run_with(
            {a.WRITE: [bad], a.CHECK: [a.NOTHING_WRONG] * 2, a.FIX: [a.note()]})
        self.assertEqual([kind for kind, _state in ran], [a.WRITE, a.CHECK, a.FIX, a.CHECK])
        self.assertIn('The printed page cannot show this character: GRINNING FACE', sender.read_by(a.FIX)[0])
        self.assertEqual(compose.problems(self.note_of(dictation).note), [])

    def test_a_document_no_type_fits_is_written_under_the_name_heard(self):
        dictation, sender, _ran = self.run_with(
            {a.HEAR: [a.heard('other', name='Fitness for duty statement', kind='letter')], a.WRITE: [a.note(title='')],
             a.CHECK: [a.NOTHING_WRONG]}, a.confirmed(self.membership, kind=None))
        current = self.note_of(dictation)
        self.assertEqual((dictation.template_id, current.note['title'], current.kind.name, current.coded),
                         ('other', 'Fitness for duty statement', 'Fitness for duty statement', False))
        self.assertIn('Document: Fitness for duty statement\nKind: letter\nNo outline', sender.read_by(a.WRITE)[0])


class WithoutAnAnswerTests(StepsCase):
    def test_an_answer_that_cannot_be_read_is_asked_for_once_more(self):
        dictation, _sender, ran = self.run_with({a.WRITE: ['I could not.', a.note()], a.CHECK: [a.NOTHING_WRONG]})
        self.assertEqual(ran, [(a.WRITE, AGAIN), (a.WRITE, OK), (a.CHECK, OK)])
        self.assertEqual(dictation.state, Dictation.REVIEW)

    def test_twice_unreadable_each_step_leaves_what_there_is(self):
        no = ['No.', '{"sections": []}']
        heard, _sender, _ran = self.run_with({a.HEAR: no}, a.confirmed(self.membership, kind=None))
        self.assertEqual((heard.state, heard.template_id, heard.failure_kind), (Dictation.CHOOSING, '', ''))
        written, _sender, _ran = self.run_with({a.WRITE: no})
        self.assertEqual((written.state, written.failure_kind), (Dictation.FAILED, 'unreadable'))
        checked, _sender, _ran = self.run_with({a.WRITE: [a.note()], a.CHECK: ['No.', '{"findings": "none"}']})
        current = self.note_of(checked)
        self.assertEqual((checked.state, current.checked), (Dictation.REVIEW, 'failed'))
        self.assertEqual(compose.open_items(current, 'Dr Reviewer Synthetic', 'x')['check'], ['failed'])
        corrected, _sender, _ran = self.run_with(
            {a.WRITE: [a.wrong_note()], a.CHECK: [{'findings': [a.WRONG_SIZE]}], a.FIX: no})
        current = self.note_of(corrected)
        self.assertEqual((corrected.state, current.checked, [one['answered'] for one in current.findings]),
                         (Dictation.REVIEW, 'done', ['']))

    def test_a_busy_vendor_is_asked_once_more_and_no_more(self):
        busy = a.refused(529, 'overloaded_error', kind='busy')
        dictation, _sender, ran = self.run_with({a.WRITE: [busy, a.note()], a.CHECK: [a.NOTHING_WRONG]})
        self.assertEqual((ran[0], dictation.state), ((a.WRITE, AGAIN), Dictation.REVIEW))
        dictation, _sender, ran = self.run_with({a.WRITE: [busy, busy]})
        self.assertEqual((len(ran), dictation.state, dictation.failure_kind), (2, Dictation.FAILED, 'busy'))
        uncounted, sender, ran = self.run_with({}, counted=[None, None])
        self.assertEqual((sender.sent, len(ran), uncounted.failure_kind), ([], 2, 'busy'))

    def test_a_send_of_unknown_outcome_is_never_made_again(self):
        dictation, sender, ran = self.run_with({a.WRITE: [RuntimeError('the socket closed')]})
        self.assertEqual((ran, len(sender.sent)), ([(a.WRITE, Job.UNKNOWN)], 1))
        self.assertEqual((dictation.state, dictation.failure_kind), (Dictation.FAILED, 'unknown'))
        self.assertEqual(Run.objects.get(dictation=dictation).state, Run.UNKNOWN)
        checked, sender, ran = self.run_with({a.WRITE: [a.note()], a.CHECK: [RuntimeError('the socket closed')]})
        self.assertEqual((len(sender.sent), checked.state, self.note_of(checked).checked),
                         (2, Dictation.REVIEW, 'failed'))

    def test_a_declined_and_a_cut_answer_are_not_asked_again(self):
        for stop, kind in (('refusal', 'declined'), ('max_tokens', 'too_long')):
            with self.subTest(stop):
                dictation, sender, _ran = self.run_with({a.WRITE: [a.outcome('', stop=stop)]})
                self.assertEqual((len(sender.sent), dictation.failure_kind), (1, kind))

    def test_a_step_that_breaks_leaves_the_dictation_as_a_step_without_an_answer(self):
        dictation = a.confirmed(self.membership)
        with a.answering({a.WRITE: [a.note()]}), mock.patch.object(steps.note, 'read_note', side_effect=KeyError('x')), \
                self.assertLogs('dictation.worker', 'ERROR'):
            ran = a.loop()
        dictation.refresh_from_db()
        self.assertEqual((ran, dictation.state, dictation.failure_kind),
                         ([(a.WRITE, AGAIN)], Dictation.FAILED, 'failed'))


class NothingIsSentTests(StepsCase):
    def nothing_sent(self, kind, *, settings=None, dictation=None):
        dictation = dictation or a.confirmed(self.membership)
        with a.answering({}) as sender, override_settings(**(settings or {})):
            a.loop()
        dictation.refresh_from_db()
        self.assertEqual((sender.sent, dictation.state, dictation.failure_kind), ([], Dictation.FAILED, kind))
        self.assertFalse(Run.objects.filter(dictation=dictation, sent=True).exists())

    def test_without_the_owners_go(self):
        self.nothing_sent(UNAVAILABLE, settings={'NOTE_AUTHORIZATION_REF': ''})

    def test_for_real_patients(self):
        dictation = a.confirmed(self.membership)
        with mock.patch('dictation.owed.OWED', ()):  # Dictation on, though the sends' own gate still holds
            self.nothing_sent(UNAVAILABLE, settings={'SYNTHETIC_ONLY': False}, dictation=dictation)

    def test_without_the_authors_own_confirmation_that_it_is_synthetic(self):
        dictation = a.confirmed(self.membership)
        Dictation.objects.filter(pk=dictation.pk).update(attested_by=ds.reviewer(self.membership.workspace)[0])
        self.nothing_sent(UNAVAILABLE, dictation=dictation)

    def test_for_another_persons_job(self):
        dictation = a.confirmed(self.membership)
        Job.objects.filter(dictation=dictation).update(requested_by=ds.reviewer(self.membership.workspace)[0])
        self.nothing_sent(UNAVAILABLE, dictation=dictation)

    def test_over_the_dictations_limit(self):
        self.nothing_sent('ceiling', settings={'DICTATION_CEILING_USD': '0.10'})

    def test_while_a_hold_of_the_account_stands(self):
        dictation = a.confirmed(self.membership)
        run = Run.objects.create(dictation=dictation, purpose=a.WRITE, account=Run.ANTHROPIC, state=Run.FAILED,
                                 requested_by=self.user)
        dm.DictationHold.objects.create(run=run, account=Run.ANTHROPIC, reason='quota', http_status=400)
        self.nothing_sent('hold', dictation=dictation)

    def test_for_a_dictation_that_moved_on(self):
        """Discarded, or no longer writing, meanwhile: the job ends and changes nothing."""
        dictation = a.confirmed(self.membership)
        Dictation.objects.filter(pk=dictation.pk).update(state=Dictation.REVIEW)
        with a.answering({}) as sender:
            self.assertEqual(a.loop(), [(a.WRITE, Job.CANCELLED)])
        dictation.refresh_from_db()
        self.assertEqual((sender.sent, dictation.state), ([], Dictation.REVIEW))


class ASendTests(StepsCase):
    def test_every_step_fits_the_dictations_limit_at_its_worst(self):
        """A 15-minute dictation (2,250 words) at the largest prompt: each step's worst case is inside the ceiling."""
        for step, agent in steps.AGENTS.items():
            request = steps.request_of(agent, 'x')
            self.assertLess(steps.pricing.send_worst_case_usd(40_000, request), 3, step)

    def test_the_request_names_its_model_its_effort_and_its_fallback(self):
        self.assertEqual({step: agent.model for step, agent in steps.AGENTS.items()},
                         {a.HEAR: steps.HAIKU, a.WRITE: steps.OPUS, a.CHECK: steps.OPUS, a.FIX: steps.OPUS})
        for agent in steps.AGENTS.values():
            params = steps.request_of(agent, 'x').params
            self.assertEqual((params['model'], params['output_config']), (agent.model, {'effort': agent.effort}))
            self.assertEqual('fallbacks' in params, agent.model != steps.HAIKU)  # the small model has none
            self.assertNotIn('tools', params)
            self.assertNotIn('format', params['output_config'])  # the text form: a schema's answers ended empty (D734)

    def test_the_cost_is_the_models_own(self):
        dictation, _sender, _ran = self.run_with({a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]})
        costs = set(Run.objects.filter(dictation=dictation).values_list('cost_units', flat=True))
        self.assertEqual(costs, {round((4000 * 4 + 1500 * 20) / 1_000_000 * 10 ** 8)})


def a_lines(current):
    from dictation.agents import note
    return note.lines(current.note)
