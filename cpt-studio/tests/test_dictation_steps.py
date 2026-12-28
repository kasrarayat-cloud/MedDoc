"""The agents' steps (dictation.agents.steps) through the dictation loop: hear, write, check, correct, check once more;
what each step without an answer leaves; and that nothing is sent that may not be, or sent twice."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

import anthropic
import httpx2
from django.test import TestCase, override_settings

from dictation import compose, library
from dictation import jobs as dictation_jobs
from dictation import models as dm
from dictation.agents import instructions, note, steps
from studio.fable import UNAVAILABLE, pricing
from studio.fable import client as fable_client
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
            for name, typed in ds.TYPED.items():
                if (name, text) != ('insurance', hear):  # "commercial" is a word of the library's own
                    self.assertNotIn(typed, text, name)
        self.assertIn(f'{a.COLONOSCOPY} | ', hear)
        self.assertIn('orthopedic-surgery.', hear)  # every other kind too, by name
        self.assertIn('Outline (section | form | what it usually holds):', write)
        self.assertIn('N2 | Location: Ascending colon ; Size: 6 mm ; Shape: Sessile ; Removal: Cold snare | from S3', check)
        self.assertIn('NAMED AS NOT SAID: Quality of the bowel preparation', check)
        for nothing in ('WHAT THE DOCTOR HAS DECIDED', 'ALREADY WAITING', 'COULD NOT BE READ', 'DOCTOR ASKS'):
            self.assertNotIn(nothing, hear + write + check)

    def test_what_the_checker_finds_is_corrected_and_checked_once_more(self):
        dictation, sender, ran = self.run_with(
            {a.WRITE: [a.wrong_note()], a.CHECK: [{'findings': [a.WRONG_SIZE]}, a.NOTHING_WRONG], a.FIX: [a.note()]})
        self.assertEqual(ran, [(a.WRITE, OK), (a.CHECK, OK), (a.FIX, OK), (a.CHECK, OK)])
        current = self.note_of(dictation)
        self.assertEqual(current.note['sections'][1]['rows'][0]['cells'][1], '6 mm')
        self.assertEqual((dictation.state, current.checked, current.findings, current.changed),
                         (Dictation.REVIEW, 'done', [], None))
        self.assertIn('N2 | changed | said in S3 | The polyp was said to be 6 mm; the row says 16 mm. | suggested: write: '
                      'Ascending colon ; 6 mm ; Sessile ; Cold snare', sender.read_by(a.FIX)[0])
        self.assertEqual(dm.NoteDraft.objects.filter(replaced_at__isnull=True).count(), 1)

    def test_a_correction_is_told_what_the_document_names_as_not_said(self):
        """What it answers is the list from then on, an empty one too: no code carries an entry over."""
        for named, told, left in ((['Allergies', 'Weight'], 'Allergies; Weight', ['Weight']), (['Weight'], 'Weight', []),
                                  ([], 'nothing', ['Weight'])):
            with self.subTest(told):
                dictation, sender, _ran = self.run_with(
                    {a.WRITE: [{**a.wrong_note(), 'not_said': named}], a.FIX: [a.note(not_said=left)],
                     a.CHECK: [{'findings': [a.WRONG_SIZE]}, a.NOTHING_WRONG]})
                self.assertIn(f"\n\nNAMED AS NOT SAID: {told}\n\nTHE SECOND READER'S FINDINGS\n", sender.read_by(a.FIX)[0])
                self.assertEqual(self.note_of(dictation).not_said, left)

    def test_a_second_check_never_corrects_again(self):
        """What is still wrong after one correction is shown to the doctor, never sent round in a circle."""
        dictation, _sender, ran = self.run_with(
            {a.WRITE: [a.wrong_note()], a.CHECK: [{'findings': [a.WRONG_SIZE]}] * 2, a.FIX: [a.wrong_note()]})
        self.assertEqual([kind for kind, _state in ran], [a.WRITE, a.CHECK, a.FIX, a.CHECK])
        current = self.note_of(dictation)
        [found] = current.findings
        self.assertEqual((dictation.state, found['line'], found['answered']), (Dictation.REVIEW, 'N2', ''))
        self.assertNotIn('earlier', found)  # this check's own
        self.assertEqual(note.corrected(current.note, found)['sections'][1]['rows'][0]['cells'], a.WRONG_SIZE['fix'])

    def test_a_doubt_only_the_doctor_can_settle_is_never_corrected_and_never_lost(self):
        """It is not sent to the correcting agent, and when a newer note is not doubted again it is still asked."""
        dictation, sender, _ran = self.run_with(
            {a.WRITE: [a.wrong_note()], a.CHECK: [{'findings': [a.WRONG_SIZE, a.DOUBT]}, a.NOTHING_WRONG],
             a.FIX: [a.note()]})
        self.assertNotIn(a.DOUBT['note'], sender.read_by(a.FIX)[0])
        first, second = sender.read_by(a.CHECK)
        self.assertNotIn(a.DOUBT['note'], first)
        self.assertIn(f"ALREADY WAITING FOR THE DOCTOR'S ANSWER\n- {a.DOUBT['note']}", second)
        [doubt] = self.note_of(dictation).findings
        self.assertEqual((doubt['kind'], doubt['note'], doubt['line']), ('unclear', a.DOUBT['note'], 'N3'))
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
        """But a title that the writer left out is not that name."""
        dictation, sender, _ran = self.run_with(
            {a.HEAR: [a.heard('other', name='Fitness for duty statement', kind='letter')], a.WRITE: [a.note(title='')],
             a.CHECK: [a.NOTHING_WRONG]}, a.confirmed(self.membership, kind=None))
        current = self.note_of(dictation)
        self.assertEqual((dictation.template_id, current.note['title'], current.kind.name, current.coded),
                         ('other', 'Letter', 'Fitness for duty statement', False))
        self.assertTrue(sender.read_by(a.WRITE)[0].startswith(
            f'Document: Fitness for duty statement\n{instructions.HEARD}\nKind: letter\nNo outline'))

    def test_the_name_of_a_kind_that_was_only_heard_is_no_source(self):
        """A new and a returning patient are coded differently. Each agent after HEAR is told so right under the name, and
        nothing of it where the doctor chose the kind; nor does the name become a title that the writer left out."""
        visit = library.find('neurology.new_patient_visit')
        for chosen in (None, visit.id):
            _dictation, sender, ran = self.run_with(
                {a.HEAR: [a.heard(visit.id)], a.WRITE: [{**a.wrong_note(), 'title': ''}], a.FIX: [a.note()],
                 a.CHECK: [{'findings': [a.WRONG_SIZE]}, a.NOTHING_WRONG]}, a.confirmed(self.membership, kind=chosen))
            self.assertEqual([kind for kind, _state in ran][-4:], [a.WRITE, a.CHECK, a.FIX, a.CHECK])
            self.assertIn(f"THE DOCUMENT\nTitle: {'Visit note' if chosen is None else visit.name}\n",
                          sender.read_by(a.CHECK)[0])
            for step, told in ((a.WRITE, instructions.HEARD), (a.CHECK, instructions.HEARD_CHECK), (a.FIX, instructions.HEARD)):
                for read in sender.read_by(step):
                    with self.subTest(step=step, chosen=chosen):
                        _named, _line, rest = read.partition(f'Document: {visit.name}\n')
                        self.assertEqual((_named, rest.startswith(f'{told}\n')), ('', chosen is None))
                        self.assertEqual(read.count('not chosen by the doctor'), 1 if chosen is None else 0)


class TheRecordedDayTests(StepsCase):
    """The day above what was said, by which a schedule's dates are in the right year (ruling DA-25)."""
    ANSWERS = {a.HEAR: [a.heard()], a.WRITE: [a.wrong_note()], a.FIX: [a.note()],
               a.CHECK: [{'findings': [a.WRONG_SIZE]}, a.NOTHING_WRONG]}
    STEPS = [(a.HEAR, OK), (a.WRITE, OK), (a.CHECK, OK), (a.FIX, OK), (a.CHECK, OK)]

    def recorded(self, moment, zone):
        """A dictation begun at ``moment`` in ``zone``, whose words are confirmed now."""
        made = a.confirmed(self.membership, kind=None)
        Dictation.objects.filter(pk=made.pk).update(created_at=moment, time_zone=zone)
        return Dictation.objects.get(pk=made.pk)

    def test_every_agent_but_the_one_that_hears_is_told_the_day_it_was_recorded_on(self):
        """As it was in the zone it was started in, with its weekday; the days its words were confirmed and written are no
        matter."""
        for moment, zone, day in ((datetime(2026, 12, 29, 6, tzinfo=timezone.utc), '', 'Monday, December 28, 2026'),
                                  (datetime(2027, 7, 4, 7, tzinfo=timezone.utc), '', 'Sunday, July 4, 2027'),
                                  (ds.NIGHT, ds.NEW_YORK, 'Friday, January 15, 2027')):
            _made, sender, ran = self.run_with(self.ANSWERS, self.recorded(moment, zone))
            self.assertEqual(ran, self.STEPS)
            for number, (step, text) in enumerate(sender.sent):
                with self.subTest(day, step=step, number=number):
                    told = step != a.HEAR
                    self.assertEqual((text.count('RECORDED ON'), text.count(
                        f'\n\nRECORDED ON {day}\n\nTHE DICTATION\nS1 | {a.SAID[0]}\n')), (told, told))

    def test_where_the_practices_zone_cannot_be_loaded_no_day_is_told_and_nothing_stops(self):
        with mock.patch('dictation.printzone.zoneinfo.ZoneInfo', side_effect=OSError('no such file')):
            made, sender, ran = self.run_with(self.ANSWERS)
        self.assertEqual((ran[-4:], made.state), (self.STEPS[1:], Dictation.REVIEW))
        for step, text in sender.sent:
            self.assertEqual((text.count('RECORDED ON'), text.count(f'\n\nTHE DICTATION\nS1 | {a.SAID[0]}\n')), (0, 1), step)


class WithoutAnAnswerTests(StepsCase):
    def test_an_answer_that_cannot_be_read_is_asked_for_once_more_and_told_why(self):
        short = a.note()
        short['sections'][1]['rows'][1]['cells'] = ['Sigmoid colon', '4 mm', 'Cold forceps']  # the shape left out
        for unread, why in (('I could not.', 'no JSON object ends the answer'),
                            (short, 'a row does not hold exactly one cell for each column')):
            with self.subTest(why):
                dictation, sender, ran = self.run_with({a.WRITE: [unread, a.note()], a.CHECK: [a.NOTHING_WRONG]})
                self.assertEqual(ran, [(a.WRITE, AGAIN), (a.WRITE, OK), (a.CHECK, OK)])
                self.assertEqual(dictation.state, Dictation.REVIEW)
                first, second = sender.read_by(a.WRITE)
                self.assertNotIn('COULD NOT BE READ', first)
                self.assertEqual(second, instructions.once_more(first, why))
                self.assertIn(why, second)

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

    def test_what_was_found_wrong_stays_open_when_the_corrected_note_could_not_be_checked(self):
        """The corrector may have left it as it was: until a check says so, no finding of the first one is dropped."""
        dictation, _sender, ran = self.run_with(
            {a.WRITE: [a.wrong_note()], a.CHECK: [{'findings': [a.WRONG_SIZE, a.DOUBT]}, 'No.', 'No.'],
             a.FIX: [a.wrong_note()]})
        self.assertEqual([kind for kind, _state in ran], [a.WRITE, a.CHECK, a.FIX, a.CHECK, a.CHECK])
        current = self.note_of(dictation)
        self.assertEqual((dictation.state, current.checked), (Dictation.REVIEW, 'failed'))
        self.assertEqual([(one['note'], one['line'], one.get('earlier', False), one['do'], one['answered'])
                          for one in current.findings],
                         [(a.DOUBT['note'], 'N3', False, '', ''), (a.WRONG_SIZE['note'], 'N2', True, '', '')])
        self.assertEqual(compose.open_items(current, 'Dr Reviewer Synthetic', 'x'),
                         {'findings': ['F2', 'F1'], 'check': ['failed']})

    def test_a_busy_vendor_is_asked_once_more_and_no_more(self):
        busy = a.refused(529, 'overloaded_error', kind='busy')
        dictation, _sender, ran = self.run_with({a.WRITE: [busy, a.note()], a.CHECK: [a.NOTHING_WRONG]})
        self.assertEqual((ran[0], dictation.state), ((a.WRITE, AGAIN), Dictation.REVIEW))
        dictation, _sender, ran = self.run_with({a.WRITE: [busy, busy]})
        self.assertEqual((len(ran), dictation.state, dictation.failure_kind), (2, Dictation.FAILED, 'busy'))
        before = set(AuditEvent.objects.values_list('pk', flat=True))
        uncounted, sender, ran = self.run_with({}, counted=[None, None])
        self.assertEqual((sender.sent, len(ran), uncounted.failure_kind), ([], 2, 'busy'))
        self.assertEqual(list(AuditEvent.objects.exclude(pk__in=before).order_by('created_at').values_list('event', flat=True)),
                         ['dictation.note_counting', 'dictation.note_count_failed'] * 2)
        self.assertFalse(Run.objects.filter(dictation=uncounted).exists(), 'nothing was reserved')
        again, sender, _ran = self.run_with({a.WRITE: [busy, a.note()], a.CHECK: [a.NOTHING_WRONG]})
        self.assertEqual(*sender.read_by(a.WRITE))  # a busy vendor is no fault of the answer: the same words again

    def test_a_send_of_unknown_outcome_is_never_made_again(self):
        dictation, sender, ran = self.run_with({a.WRITE: [RuntimeError('the socket closed')]})
        self.assertEqual((ran, len(sender.sent)), ([(a.WRITE, Job.UNKNOWN)], 1))
        self.assertEqual((dictation.state, dictation.failure_kind), (Dictation.FAILED, 'unknown'))
        self.assertEqual(Run.objects.get(dictation=dictation).state, Run.UNKNOWN)
        checked, sender, ran = self.run_with({a.WRITE: [a.note()], a.CHECK: [RuntimeError('the socket closed')]})
        self.assertEqual((len(sender.sent), checked.state, self.note_of(checked).checked),
                         (2, Dictation.REVIEW, 'failed'))

    def test_an_outcome_that_could_not_be_recorded_is_unknown_and_stores_no_note(self):
        """dictation.jobs.settle writes what it cannot record as unknown and never raises: no note may stand on an answer
        whose run says so."""
        dictation = a.confirmed(self.membership)
        with a.answering({a.WRITE: [a.note()]}), mock.patch.object(
                dictation_jobs, '_record_hold', side_effect=RuntimeError('the database went away')), \
                self.assertLogs('dictation.jobs', 'ERROR'):
            self.assertEqual(a.loop(), [(a.WRITE, Job.UNKNOWN)])
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, dictation.failure_kind), (Dictation.FAILED, 'unknown'))
        self.assertEqual(Run.objects.get(dictation=dictation).state, Run.UNKNOWN)
        self.assertFalse(dm.NoteDraft.objects.filter(dictation=dictation).exists())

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

    def test_while_the_coders_own_hold_stands(self):
        """The same account pays for both: refused before even the count is asked for."""
        dictation = a.confirmed(self.membership)
        with a.answering({}) as sender, mock.patch.object(sender, 'count_input_tokens') as counted, mock.patch.object(
                steps.house_jobs, 'standing_holds', return_value=SimpleNamespace(exists=lambda: True)):
            a.loop()
        dictation.refresh_from_db()
        self.assertEqual((sender.sent, dictation.state, dictation.failure_kind), ([], Dictation.FAILED, 'hold'))
        counted.assert_not_called()
        self.assertFalse(Run.objects.filter(dictation=dictation).exists())

    def test_after_the_account_was_refused(self):
        """A refusal of the account itself holds every later note send, until an operator releases it."""
        first, second = a.confirmed(self.membership), None
        refusal = a.refused(401, 'authentication_error', kind='hold', hold='auth')
        with a.answering({a.WRITE: [refusal]}) as sender:
            a.loop()
            second = a.confirmed(self.membership)
            a.loop()
        self.assertEqual(len(sender.sent), 1)
        for one in (first, second):
            one.refresh_from_db()
            self.assertEqual((one.state, one.failure_kind), (Dictation.FAILED, 'hold'))
        self.assertEqual(dm.DictationHold.objects.get().account, Run.ANTHROPIC)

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

    def test_a_send_whose_outcome_is_never_known_leaves_room_for_another(self):
        """It counts at its worst case for good (dictation.jobs): after one, the longest dictation can still be written."""
        longest = a.confirmed(self.membership, (' '.join(['word'] * 25),) * 90)  # 2,250 words in 90 lines
        with a.answering({a.WRITE: [RuntimeError('the socket closed')]}, counted=12_000):
            self.assertEqual(a.loop(), [(a.WRITE, Job.UNKNOWN)])
        lost = Run.objects.get(dictation=longest)
        self.assertEqual(lost.request_body['max_tokens'], 24_000)
        Run.objects.filter(pk=lost.pk).update(reconciled_at=lost.created_at)  # an operator looked at it
        Dictation.objects.filter(pk=longest.pk).update(state=Dictation.WRITING)
        Job.objects.create(dictation=longest, kind=a.WRITE, requested_by=self.user)
        written, sender, ran = self.run_with({a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]}, longest, counted=12_000)
        self.assertEqual((ran, written.state), ([(a.WRITE, OK), (a.CHECK, OK)], Dictation.REVIEW))

    def test_the_room_an_answer_gets_grows_with_the_words(self):
        """For so many words: the tokens the writer may use, as the send carries them."""
        for words, room in ((40, 8_000), (500, 11_000), (1_000, 17_000), (2_250, 24_000)):
            with self.subTest(words):
                dictation = a.confirmed(self.membership, (' '.join(['word'] * words),))
                with a.answering({a.WRITE: [a.outcome('', stop='refusal')]}):
                    a.loop()
                run = Run.objects.get(dictation=dictation)
                self.assertEqual(run.request_body['max_tokens'], room)
                self.assertIn(f'max_tokens {room};', run.worst_case_basis)

    def test_the_exact_worst_case_is_reserved_before_the_send(self):
        """Every attempt the vendor may bill at its price: the send's own and its one fallback's."""
        dictation, reserved = a.confirmed(self.membership), []
        with a.answering({a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]}, counted=4_000) as sender:
            real = sender.send

            def send(request):
                run = Run.objects.get(dictation=dictation, state=Run.SENDING)
                reserved.append((run.purpose, run.worst_case_units, dictation_jobs.spent_units(dictation), request.attempts))
                return real(request)
            with mock.patch.object(sender, 'send', send):
                a.loop()
        write, check = reserved
        settled = Run.objects.get(dictation=dictation, purpose=a.WRITE).cost_units
        for (purpose, worst, held, attempts), room, before in ((write, 8_000, 0), (check, 12_000, settled)):
            with self.subTest(purpose):
                request = steps.request_of(steps.replace(steps.AGENTS[purpose], max_tokens=room), 'x')
                expected = steps._units(pricing.send_worst_case_usd(4_000, request))
                self.assertEqual((worst, held, attempts), (expected, before + expected, 2))
                self.assertGreater(Decimal(worst) / 10 ** 8, Decimal(2 * room * 20) / 10 ** 6)  # two whole answers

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
        heard, _sender, _ran = self.run_with(
            {a.HEAR: [a.heard()], a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]}, a.confirmed(self.membership, kind=None))
        self.assertEqual(Run.objects.get(dictation=heard, purpose=a.HEAR).cost_units,
                         round((4000 * 0.1 + 1500 * 0.5) / 1_000_000 * 10 ** 8))


def sse(events) -> bytes:
    return ''.join(f'event: {name}\ndata: {json.dumps(data)}\n\n' for name, data in events).encode('utf-8')


OVERLOAD = ('error', {'type': 'error', 'error': {'type': 'overloaded_error', 'message': 'Overloaded'}})
START = ('message_start', {'type': 'message_start', 'message': {
    'id': 'msg_synthetic', 'type': 'message', 'role': 'assistant', 'model': steps.OPUS, 'content': [], 'stop_reason': None,
    'stop_sequence': None, 'usage': {'input_tokens': 5000, 'output_tokens': 1}}})
BLOCK = ('content_block_start', {'type': 'content_block_start', 'index': 0, 'content_block': {'type': 'text', 'text': ''}})
DELTA = ('content_block_delta', {'type': 'content_block_delta', 'index': 0, 'delta': {'type': 'text_delta', 'text': '{"ti'}})


class AnOverloadInsideAStreamTests(StepsCase):
    """The vendor sends an overload inside a stream as an error event after its HTTP 200 (anthropic._streaming): the run
    counts at what the stream reported before it, so a few of them never use up the dictation's limit. The real SDK and
    the real sender over an in-memory transport: a closed local address, a made-up key, no network."""

    def runs_of(self, answer):
        """The runs of a note whose every send the vendor answers with ``answer``: the step's own second try, too."""
        def handler(request):
            if request.url.path.endswith('/count_tokens'):
                return httpx2.Response(200, json={'input_tokens': 5000})
            return answer()

        def sdk(**given):
            given['base_url'] = 'http://127.0.0.1:9'
            return anthropic.Anthropic(http_client=httpx2.Client(transport=httpx2.MockTransport(handler)), **given)
        using = steps.Sender(credentials_file='(synthetic: the loader is replaced)', read_timeout=5, sdk=sdk)
        dictation, quiet = a.confirmed(self.membership), logging.root.manager.disable
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, quiet)
        with override_settings(**a.LIVE), mock.patch.object(steps, 'BUSY_SECONDS', 0), mock.patch.object(
                steps, 'sender', return_value=using), mock.patch.object(
                fable_client.fable_credentials, 'load', return_value=SimpleNamespace(api_key='synthetic', workspace_id='')):
            self.assertEqual(a.loop(), [(a.WRITE, AGAIN)] * 2)
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, dictation.failure_kind), (Dictation.FAILED, 'busy'))
        runs = list(Run.objects.filter(dictation=dictation).order_by('created_at'))
        self.assertEqual([(run.state, run.outcome, run.sent) for run in runs], [('failed', 'busy', True)] * 2)
        self.assertEqual(dictation_jobs.spent_units(dictation), sum(dictation_jobs.held_units(run) for run in runs))
        return runs

    @staticmethod
    def streamed(*events):
        return lambda: httpx2.Response(200, headers={'content-type': 'text/event-stream'}, content=sse(events))

    def test_after_the_message_began_it_counts_at_the_usage_reported(self):
        reported = {'input_tokens': 5000, 'output_tokens': 1}
        for run in self.runs_of(self.streamed(START, OVERLOAD)):
            self.assertEqual((run.http_status, run.usage), (200, reported))
            self.assertEqual(dictation_jobs.held_units(run), steps._units(pricing.cost_usd(reported, steps.OPUS)))
            self.assertLess(dictation_jobs.held_units(run) * 20, run.worst_case_units)

    def test_before_anything_was_streamed_it_costs_nothing(self):
        for run in self.runs_of(self.streamed(OVERLOAD)):
            self.assertEqual((run.usage, dictation_jobs.held_units(run)), ({'input_tokens': 0, 'output_tokens': 0}, 0))
        for run in self.runs_of(lambda: httpx2.Response(529, json=OVERLOAD[1])):  # the plain HTTP overload
            self.assertEqual((run.http_status, run.usage, dictation_jobs.held_units(run)), (529, {}, 0))

    def test_after_text_was_streamed_it_counts_at_its_worst(self):
        """No usage count tells what was written before the error: not known, so the whole worst case."""
        for run in self.runs_of(self.streamed(START, BLOCK, DELTA, OVERLOAD)):
            self.assertEqual((run.usage, run.cost_units, dictation_jobs.held_units(run)), ({}, None, run.worst_case_units))


def a_lines(current):
    from dictation.agents import note
    return note.lines(current.note)
