"""The note of a visit recorded whole (DA-21), written from what everybody in the room said: what its four agents are told
and given to read - each line with its voice, and a line where the recording stopped -, how much each may use and what
that can cost, what becomes of an answer given wrongly, the review it ends in with who each voice was taken for, and that
it is checked again, changed and made anew as a dictation's note is. Synthetic data only; the agents' answers are given
(tests.dictation_agent_support)."""
from __future__ import annotations

import copy
import hashlib
import json
import sys
import zoneinfo
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from dictation import compose, library, visit
from dictation import models as dm
from dictation.agents import instructions, note, steps, visit_words
from dictation.render import note_text
from studio.fable import UNAVAILABLE, pricing
from studio.fable import client as fable_client
from tests import dictation_agent_support as a
from tests import dictation_support as ds
from tests.test_dictation_addendum import SAID, AddendumCase, before_since
from tests.test_dictation_api import shape_problems
from tests.test_dictation_review import ReviewCase

sys.path.insert(0, str(Path(settings.BASE_DIR) / 'ops'))
import scan_dictation  # noqa: E402

Dictation, Job, Run = dm.Dictation, dm.DictationJob, dm.DictationRun
OK, NOT = Job.SUCCEEDED, Job.FAILED
WHO = a.VISIT_NOTE['voices']
OTHER = library.find('gastroenterology.new_patient_consultation')
WRONG_DOSE = {'kind': 'changed', 'line': 'N4', 'said': ['S10'], 'note': 'Twenty milligrams were said; the row says 40 mg.',
              'do': 'replace', 'section': '', 'after': '',
              'fix': ['Omeprazole', '20 mg', 'Before breakfast', 'Evening dose stopped today']}
DOUBT = {'kind': 'unclear', 'line': 'N3', 'said': ['S8'], 'note': 'Is the evening tablet forgotten, or left out on purpose?',
         'do': '', 'section': '', 'after': '', 'fix': ''}


def gap(after, why=visit.PAUSED, seconds=75) -> dict:
    """A break in a talk after so many of its lines (dictation.visit.breaks)."""
    return {'after': after, 'why': why, 'seconds': seconds, 'at_ms': 1000 * after}


def answered(**changes) -> dict:
    """The writer's answer to the visit ds.TALK, a.VISIT_NOTE, with ``changes``."""
    return {**copy.deepcopy(a.VISIT_NOTE), **changes}


def without(key) -> dict:
    return {name: value for name, value in answered().items() if name != key}


def wrong_dose() -> dict:
    made = answered()
    made['sections'][1]['rows'][0]['cells'][1] = '40 mg'
    return made


# the visit of GOLDEN's last row: broken before its first line, twice at one place and after its last, its third line by
# nobody known
BROKEN = [gap(0, visit.UNREAD, 40), gap(6, visit.PAUSED, 130), gap(6, visit.LOST, 300), gap(22, visit.LOST, 8)]
UNKNOWN = tuple((None if at == 2 else voice, words) for at, (voice, words) in enumerate(ds.TALK))
# the requests of a visit written, found wrong, corrected and checked once more: each step, and how its request's sha256
# begins
GOLDEN = {
    'chosen': [(a.WRITE, 'e8d1e15ae46f4e1a'), (a.CHECK, '6cc0ffce11fc691f'), (a.FIX, 'd3b79d0b274a7d08'),
               (a.CHECK, 'f8f1527f530d87d0')],
    'heard': [(a.HEAR, '2253acf901a7af58'), (a.WRITE, '06e92d4b996d9662'), (a.CHECK, '03a1235c082fbde7'),
              (a.FIX, 'faf6bbc6d2eba75b'), (a.CHECK, '75ce1db49658f632')],
    'no kind': [(a.HEAR, '2253acf901a7af58'), (a.WRITE, '8a1f8d288569d3f2'), (a.CHECK, '8601028bc5547ee2'),
                (a.FIX, 'a88969d2a487b330'), (a.CHECK, '4ffef62a638f1cc3')],
    'broken': [(a.WRITE, 'af42b7c2234916ec'), (a.CHECK, 'c9e6b42b18b7b13e'), (a.FIX, 'a2cc219a7b50f104'),
               (a.CHECK, '021f34694a27f67d')],
}
# what the three agents after HEAR are told since dictation-agents@6, and the words it stands between, as
# tests.test_dictation_addendum has a dictation's: which steps of a schedule have a date where the doctor dated one, and a
# weekday that does not fit its date. Since @7: that what the doctor typed may be a slip of the hand
WRITTEN = [('write the rule alone.\n',
            '- Where the doctor gave the date of one step of such a schedule, every other step still to come gets its date '
            'too, reckoned from that one, wherever there can be no doubt about the day; such a date counts as said. A step '
            'that lay behind them when they spoke has a date only if somebody gave it. There is doubt where the rule can be '
            'counted in two ways ("monthly"; "weekly for four weeks, then every eight weeks", for the steps after the '
            'change); where a step after the dated one had come due by the day of the visit; and where anything else in the '
            'talk puts in question whether the course still runs by the rule (a step missed, moved, held or late; the '
            'patient "still on the 40" when the 30 was due). There write only the dates somebody gave, and keep the rule, '
            'unless the doctor says how it goes on (on schedule; the others stay; the later ones move with it; from a new '
            'date): then reckon by what they say. The day the visit was recorded stands above the talk only to show which '
            'year is meant and what is still to come. Take nothing else from it: do not write it down, add no year to any '
            'other date, and leave "today", "tomorrow", "next Thursday" and "in two weeks" as they were said.\n',
            '- A dose said without its unit')]
SINCE = {a.WRITE: WRITTEN, a.FIX: WRITTEN, a.CHECK: [
    ('a step the rule gives was said.',
     ' Where the doctor gave the date of one of the steps, every other step still to come has its date too, wherever there '
     'can be no doubt about the day: reckon each from that one, and compare; a date reckoned so was said. Of any other step '
     'a date is "added" unless somebody gave it: of one that lay behind them when they spoke; where the rule can be counted '
     'in two ways ("monthly"; "weekly for four weeks, then every eight weeks", for the steps after the change); where a '
     'step after the dated one had come due by the day of the visit; and where anything else in the talk puts in question '
     'whether the course still runs by the rule (a step missed, moved, held or late; the patient "still on the 40" when the '
     '30 was due). But where the doctor says how it goes on (on schedule; the others stay; the later ones move with it; '
     'from a new date), reckon by what they say. The day the visit was recorded stands above the talk only to show which '
     'year these dates are in and what is still to come; nothing else in the note can rest on it, no year beside another '
     'date either.',
     ' A dose that was said'),
    ('a number that cannot be right;',
     ' a weekday that does not fit its date (where other dates were reckoned from it, say that too);',
     " an interpreter's words"),
    ('of the note, report that as "unclear".',
     ' So too where what they typed, in a line, the title or a heading, looks like a slip of the hand: it says something else '
     'than was said in the talk, which would harm if it were a mistake, and nothing shows that they meant it (a dose ten times '
     'the one that was said, the other side, a drug whose name is nearly the same, a "no" that is gone). What may as well be a '
     'change of mind is theirs: do not ask. Nor ask again what they have answered; but a new slip is a new question, in the '
     'same line too.', '\n\nReport only real differences')]}


class WordsTests(SimpleTestCase):
    """dictation.agents.visit_words: what is told of a visit, whatever is said on it."""
    maxDiff = None

    def test_every_word_is_the_one_that_was_tried(self):
        self.assertEqual({step: ds.sha(agent.visit) for step, agent in steps.AGENTS.items()}, {
            a.HEAR: 'd40c9416d1a37fb4035871a6632f3863c0676836c35bfb95219e87c742c6196c',
            a.WRITE: '6bcbf10f0fb8104e31a005c05fceb9c2ec5d3ec89c27a8dfc7fcce35c4fe098f',
            a.CHECK: '8b2cd0af3fbe0546136df82204b28f4af6efd9953b48aeaa15f9c82ad839bdfe',
            a.FIX: 'a7820149a1e7acebe206ef5a1b55058e522bb995f511e1a491b9206e33101b38'})
        self.assertEqual((ds.sha(visit_words.HEARD), ds.sha(visit_words.HEARD_CHECK)), (
            '62b7c10303e932456fd2711c7b2bb5e12a18e076a82442c8f33f0bc7cc7b2ac9',
            '212aa50d6c69be1a68a1fc983bf0948f58dab82ffc4b8411334386a9149d0e0d'))

    def test_a_line_says_why_a_stretch_is_missing_and_about_how_long_it_was(self):
        for why, seconds, line in (
                (visit.PAUSED, 0, '(the doctor paused the recording here)'),
                (visit.PAUSED, 75, '(the doctor paused the recording here, for about a minute)'),
                (visit.PAUSED, 130, '(the doctor paused the recording here, for about 2 minutes)'),
                (visit.LOST, 0, '(the recording broke off here; how much is missing is not known)'),
                (visit.LOST, 8, '(the recording broke off here for a moment)'),
                (visit.LOST, 75, '(the recording broke off here; about a minute is missing)'),
                (visit.LOST, 300, '(the recording broke off here; about 5 minutes are missing)'),
                (visit.UNREAD, 8, '(a moment here could not be written down)'),
                (visit.UNREAD, 75, '(about a minute here could not be written down)'),
                (visit.UNREAD, 300, '(about 5 minutes here could not be written down)')):
            with self.subTest(why, seconds=seconds):
                self.assertEqual(visit_words.broken(gap(1, why, seconds)), line)

    def test_a_break_stands_where_the_recording_stopped(self):
        """Before the first line, between two, after the last, and several at one place in their order; a line is under the
        number of its voice, or under none."""
        lines = [{'label': f'S{number}', 'text': words, 'voice': voice, 'start_ms': 0, 'end_ms': 0} for number, (voice, words)
                 in enumerate(((1, 'Any chest pain?'), (None, 'No.'), (12, 'Sit up, please.')), 1)]
        breaks = [gap(0, visit.UNREAD, 40), gap(1, visit.PAUSED, 130), gap(1, visit.LOST, 300), gap(3, visit.LOST, 8)]
        kept = json.dumps([lines, breaks])
        self.assertEqual(visit_words.talk(visit_words.with_breaks(lines, breaks)).split('\n'), [
            'THE TALK (line | voice | words)',
            '(about a minute here could not be written down)',
            'S1 | V1 | Any chest pain?',
            '(the doctor paused the recording here, for about 2 minutes)',
            '(the recording broke off here; about 5 minutes are missing)',
            'S2 | ? | No.',
            'S3 | V12 | Sit up, please.',
            '(the recording broke off here for a moment)'])
        self.assertEqual(json.dumps([lines, breaks]), kept, 'what is given is not changed')

    def test_who_a_voice_is_is_read_for_its_form_alone(self):
        """Whatever an answer holds in its place."""
        for value in (None, [], 'V1 doctor', 5, {'V1': None}, {'V1': {'is': 'doctor'}}, {'V1': 'x' * 121},
                      {'V1': 'doc\ud800'}):
            with self.subTest(str(value)[:40]):
                self.assertEqual(visit_words.read_voices(value, [1]), {'V1': ''})
        several = "the patient's mother, perhaps the father too, and at the end somebody who works with the doctor"
        self.assertEqual(visit_words.read_voices({'V2': ' a  nurse\n', 'V3': 'nobody', 1: 'doctor', 'V4': several}, [1, 2, 4]),
                         {'V1': '', 'V2': 'a nurse', 'V4': several})


class VisitCase(ReviewCase):
    """A visit's steps through the loop, in a practice whose doctor has a page (tests.test_dictation_review)."""

    def runs(self, answers, made=None, **more):
        """(the visit after the loop, the sender, the jobs run)."""
        made = made or a.talked(self.membership)
        with a.answering(answers, **more) as sender:
            ran = a.loop()
        made.refresh_from_db()
        return made, sender, ran

    def reviewed(self, answer=None, *, checks=(a.NOTHING_WRONG,), **more):
        """A visit whose note ``answer`` waits for its doctor."""
        made, _sender, _ran = self.runs({a.WRITE: [answer or answered()], a.CHECK: list(checks)},
                                        a.talked(self.membership, **more))
        self.assertEqual(made.state, Dictation.REVIEW)
        return made

    def note_of(self, made):
        return compose.read(made, compose.live_draft(made))


class RequestsTests(VisitCase, AddendumCase):
    def test_the_requests_of_a_visit(self):
        """Every whole request, to the byte: of a visit whose kind the doctor chose, of one whose kind was heard, of one that
        is no kind of the library's, and of one with breaks in it - without the day and the sentences of SINCE."""
        other = a.heard('other', name='Fitness for duty statement', kind='letter')
        for name, hear, more in (('chosen', [], {}), ('heard', [a.heard(ds.VISIT_KIND.id)], {'kind': None}),
                                 ('no kind', [other], {'kind': None}),
                                 ('broken', [], {'said': UNKNOWN, 'breaks': BROKEN})):
            with self.subTest(name):
                made, sender, _ran = self.runs(
                    {a.HEAR: hear, a.WRITE: [wrong_dose()], a.CHECK: [{'findings': [WRONG_DOSE, DOUBT]}, a.NOTHING_WRONG],
                     a.FIX: [answered()]}, a.talked(self.membership, **more))
                self.assertEqual(made.state, Dictation.REVIEW)
                self.assertEqual([(step, hashlib.sha256(fable_client.canonical(before_since(step, request, SINCE)))
                                   .hexdigest()[:16]) for step, request in sender.requests], GOLDEN[name])

    def test_what_each_agent_is_told_and_given(self):
        """Its own instruction for a visit and never a dictation's; the talk, line by line; the second reader and the
        corrector who the writer took each voice for and what it named as not said; and no agent what the doctor typed of
        the patient."""
        made, sender, ran = self.runs(
            {a.HEAR: [a.heard(ds.VISIT_KIND.id)], a.WRITE: [wrong_dose()], a.FIX: [answered()],
             a.CHECK: [{'findings': [WRONG_DOSE]}, a.NOTHING_WRONG]}, a.talked(self.membership, kind=None, breaks=[gap(6)]))
        self.assertEqual(ran, [(step, OK) for step in (a.HEAR, a.WRITE, a.CHECK, a.FIX, a.CHECK)])
        who = "WHO THE WRITER TOOK EACH VOICE FOR: V1 doctor; V2 patient; V3 patient's daughter\n\n"
        for step, request in sender.requests:
            text = request.params['messages'][0]['content'][0]['text']
            with self.subTest(step):
                self.assertEqual(request.params['system'], steps.AGENTS[step].visit)
                self.assertIn('S6 | V2 | No, nothing like that.\n(the doctor paused the recording here, for about a minute)\n'
                              'S7 | V3 | Mom, tell the doctor about the tablets.\n', text)
                self.assertEqual(who in text, step in (a.CHECK, a.FIX))
                self.assertEqual('\n\nNAMED AS NOT SAID: Vital signs; Allergies' in text, step in (a.CHECK, a.FIX))
                self.assertEqual(visit_words.HEARD in text, step in (a.WRITE, a.FIX))
                self.assertEqual(visit_words.HEARD_CHECK in text, step == a.CHECK)
                for name, typed in ds.TYPED.items():
                    if (name, step) != ('insurance', a.HEAR):  # "commercial" is a word of the library's own
                        self.assertNotIn(typed, text, name)
        self.assertEqual({run.adapter_version for run in made.runs.all()}, {'dictation-agents@7'})
        self.assertEqual({run.text_sha256 for run in made.runs.all()}, {made.transcripts.get().sha256})

    def test_every_agent_but_the_one_that_hears_is_told_the_day_of_the_visit(self):
        """As a dictation's are (tests.test_dictation_steps.TheRecordedDayTests), and none where the zone cannot be loaded."""
        for loads, told in ((True, 'RECORDED ON Monday, December 28, 2026\n\n'), (False, '')):
            made = a.talked(self.membership, kind=None)
            Dictation.objects.filter(pk=made.pk).update(created_at=datetime(2026, 12, 29, 6, tzinfo=timezone.utc))
            with mock.patch('dictation.printzone.zoneinfo.ZoneInfo', **(
                    {'wraps': zoneinfo.ZoneInfo} if loads else {'side_effect': OSError('no such file')})):
                made, sender, ran = self.runs(
                    {a.HEAR: [a.heard(ds.VISIT_KIND.id)], a.WRITE: [wrong_dose()], a.FIX: [answered()],
                     a.CHECK: [{'findings': [WRONG_DOSE]}, a.NOTHING_WRONG]}, Dictation.objects.get(pk=made.pk))
            self.assertEqual((ran, made.state), ([(step, OK) for step in (a.HEAR, a.WRITE, a.CHECK, a.FIX, a.CHECK)],
                                                 Dictation.REVIEW))
            for step, text in sender.sent:
                with self.subTest(step, loads=loads):
                    line = '' if step == a.HEAR else told
                    self.assertEqual((text.count('RECORDED ON'), text.count(f'\n\n{line}THE TALK (line | voice | words)\n')),
                                     (int(bool(line)), 1))

    def test_an_addendum_to_a_visits_note_is_asked_for_as_any_addendum(self):
        """It is the doctor's own dictation: their words, beside the signed text."""
        first = ds.visit(self.membership, state=Dictation.SIGNED)
        self.addendum(first, begun=datetime(2026, 7, 5, 6, tzinfo=timezone.utc))
        signed = [note_text.without_header(first.signature.text)]
        [write, check] = self.sender.requests
        self.assertEqual((write[0], write[1].params['system'], write[1].params['messages'][0]['content'][0]['text']), (
            a.WRITE, instructions.WRITE + instructions.WRITE_ADDENDUM,
            instructions.write_text(library.ADDENDUM, list(SAID), signed, False, date(2026, 7, 4))))
        self.assertEqual((check[0], check[1].params['system']), (a.CHECK, instructions.CHECK + instructions.CHECK_ADDENDUM))

    def test_words_that_a_doctor_confirmed_are_nobodys_voice(self):
        """The page of an earlier release asks for them, whatever was recorded: its lines are read, and no voice is known."""
        made = a.talked(self.membership, breaks=[gap(6)], queue=False)
        a.says(made, a.SAID)
        made, sender, _ran = self.runs({a.WRITE: [{**a.note(), 'voices': WHO}], a.CHECK: [a.NOTHING_WRONG]}, made)
        self.assertIn('THE TALK (line | voice | words)\nS1 | ? | This is a colonoscopy report.\nS2 | ? | ',
                      sender.read_by(a.WRITE)[0])
        self.assertIn('WHO THE WRITER TOOK EACH VOICE FOR: nobody\n', sender.read_by(a.CHECK)[0])
        self.assertEqual((made.state, self.review(made)['voices']), (Dictation.REVIEW, {}))

    def test_nothing_is_sent_that_its_doctor_did_not_confirm_everybody_agreed_to(self):
        for kind, ran, left in ((None, (a.HEAR, NOT), (Dictation.CHOOSING, '')),
                                (ds.VISIT_KIND.id, (a.WRITE, NOT), (Dictation.FAILED, UNAVAILABLE))):
            with self.subTest(kind=kind):
                made = a.talked(self.membership, kind=kind)
                Dictation.objects.filter(pk=made.pk).update(agreed_at=None)
                made, sender, jobs = self.runs({}, made)
                self.assertEqual((jobs, (made.state, made.failure_kind), sender.requests), ([ran], left, []))
                self.assertFalse(made.runs.exists())

    def test_nothing_is_sent_without_a_word_to_write_from(self):
        """Of a visit without a line, and of a dictation whose doctor has confirmed no words."""
        for of in (Dictation.DICTATED, Dictation.VISIT):
            with self.subTest(of):
                made = (a.talked(self.membership, (), queue=False) if of == Dictation.VISIT
                        else ds.dictation(self.membership, state=Dictation.WRITING))
                Job.objects.create(dictation=made, kind=a.WRITE, requested_by=made.author)
                made, sender, jobs = self.runs({}, made)
                self.assertEqual((jobs, made.state, made.failure_kind, sender.requests),
                                 ([(a.WRITE, NOT)], Dictation.FAILED, UNAVAILABLE, []))


class AnswerTests(VisitCase):
    """What an agent answered wrongly, and what is kept of it."""

    def test_who_a_voice_is_never_costs_a_visit_its_note(self):
        """Kept is a short text for a voice of the talk, and nothing for one that has none: the note is read all the same."""
        nobody = dict.fromkeys(WHO, '')
        for given, kept in (
                (None, nobody), ([], nobody), ('V1 doctor', nobody), (['doctor'], nobody), ({}, nobody),
                ({'V1': ['doctor'], 'V2': None, 'V3': 5}, nobody), ({'1': 'doctor', 'v2': 'patient', 'V9': 'nurse'}, nobody),
                ({'V1': 'x' * 5000, 'V2': 'x' * 120, 'V3': 'x' * 121}, {'V1': '', 'V2': 'x' * 120, 'V3': ''}),
                ({'V3': ' the \n patient ', 'V4': 'nurse'}, {'V1': '', 'V2': '', 'V3': 'the patient'})):
            with self.subTest(str(given)[:60]):
                made, sender, ran = self.runs({a.WRITE: [answered(voices=given)], a.CHECK: [a.NOTHING_WRONG]})
                self.assertEqual(ran, [(a.WRITE, OK), (a.CHECK, OK)])  # not asked again
                self.assertEqual(compose.live_draft(made).answer['voices'], kept)
                self.assertEqual(self.review(made)['voices'], kept)
                self.assertIn('WHO THE WRITER TOOK EACH VOICE FOR: ' + '; '.join(
                    f'{voice} {said or "not told"}' for voice, said in kept.items()) + '\n', sender.read_by(a.CHECK)[0])
        made, _sender, _ran = self.runs({a.WRITE: [without('voices')], a.CHECK: [a.NOTHING_WRONG]})
        self.assertEqual(self.review(made)['voices'], nobody)

    def test_a_correction_keeps_who_the_writer_took_a_voice_for(self):
        """Where it does not say it itself."""
        others = {'V1': 'patient', 'V2': 'doctor', 'V3': 'nurse'}
        for given, kept in ((None, WHO), ('V1 patient', WHO), ({}, WHO), ({'V9': 'nurse'}, WHO),
                            ({'V3': 'nurse'}, {**WHO, 'V3': 'nurse'}), ({'V3': ''}, {**WHO, 'V3': ''}), (others, others)):
            with self.subTest(given):
                made, _sender, _ran = self.runs({
                    a.WRITE: [wrong_dose()], a.FIX: [{**without('voices'), **({} if given is None else {'voices': given})}],
                    a.CHECK: [{'findings': [WRONG_DOSE]}, a.NOTHING_WRONG]})
                self.assertEqual(self.review(made)['voices'], kept)
                self.assertEqual(self.note_of(made).note['sections'][1]['rows'][0]['cells'][1], '20 mg')

    def test_a_correction_keeps_what_was_heard_for_the_header(self):
        """Its agent is told nothing of it, so a field that it leaves empty is no correction: of a visit and of a dictation."""
        said = {'patient': 'Jane Synthetic', 'date_of_birth': '1970-02-01', 'date_of_service': '2027-01-12',
                'place_of_service': 'Synthetic Clinic', 'referring_clinician': 'Dr Referrer Synthetic'}
        nobody, other = dict.fromkeys(said, ''), {'patient': 'Joan Synthetic', 'date_of_birth': '1 February', 'insurance': 'x'}
        for of, note_, wrong, finding in ((a.talked, answered(), wrong_dose(), WRONG_DOSE),
                                          (a.confirmed, a.note(), a.wrong_note(), a.WRONG_SIZE)):
            for given, kept in ((None, said), ('Jane', said), (nobody, said), (other, {**said, 'patient': 'Joan Synthetic'})):
                with self.subTest(of.__name__, given=given):
                    made, _sender, ran = self.runs({
                        a.WRITE: [{**wrong, 'heard': said}], a.FIX: [{**note_, 'heard': given}],
                        a.CHECK: [{'findings': [finding]}, a.NOTHING_WRONG]}, of(self.membership))
                    self.assertEqual([step for step, _state in ran], [a.WRITE, a.CHECK, a.FIX, a.CHECK])
                    self.assertEqual(compose.live_draft(made).answer['heard'], kept)
                    self.assertEqual({one['name']: one['heard'] for one in self.review(made)['fields']}['patient'],
                                     kept['patient'])
                    made, _sender, _ran = self.runs({a.WRITE: [note_], a.CHECK: [a.NOTHING_WRONG]},
                                                    anew(made, library.find(made.template_id)))
                    self.assertEqual(compose.live_draft(made).answer['heard'], nobody, 'a note written anew is read alone')

    def test_a_talk_that_belongs_in_no_note_ends_there(self):
        """The writer says so, at once or where its first answer could not be read, and is not asked again: the visit has
        failed for that reason, or keeps the note it had."""
        nothing = answered(title='', sections=[], not_said=[])
        for first in ([], ['I could not.']):
            with self.subTest(first=first):
                ends, answers = [(a.WRITE, NOT)] * (len(first) + 1), {a.WRITE: [*first, nothing]}
                made, _sender, ran = self.runs(answers)
                self.assertEqual((ran, made.state, made.failure_kind), (ends, Dictation.FAILED, 'nothing'))
                job = made.jobs.order_by('-id').first()
                self.assertEqual((job.error, job.result), (steps.ERRORS['nothing'], {'failure_kind': 'nothing'}))
                self.assertEqual([bool(run.cost_units) for run in made.runs.all()], [True] * len(ends))
                self.assertIsNone(self.review(made))

                kept = self.reviewed()
                before = compose.live_draft(kept)
                made, _sender, ran = self.runs(answers, anew(kept, OTHER))
                self.assertEqual((ran, made.state, made.failure_kind), (ends, Dictation.REVIEW, 'nothing'))
                self.assertEqual((compose.live_draft(made).pk, made.template_id), (before.pk, ds.VISIT_KIND.id))

    def test_an_answer_without_a_note_that_does_not_say_so_is_asked_for_again(self):
        """Only the plain answer it was told to give counts as one."""
        empty = {'title': 'History', 'as': 'text', 'lines': [{'text': ' '}]}
        for given in (without('sections'), answered(sections=None), answered(sections=[empty]), answered(sections={}),
                      answered(sections='')):
            with self.subTest(str(given.get('sections', 'missing'))[:40]):
                made, sender, ran = self.runs({a.WRITE: [given, answered()], a.CHECK: [a.NOTHING_WRONG]})
                self.assertEqual((ran, made.state), ([(a.WRITE, NOT), (a.WRITE, OK), (a.CHECK, OK)], Dictation.REVIEW))
                self.assertIn('YOUR LAST ANSWER COULD NOT BE READ', sender.read_by(a.WRITE)[1])

    def test_a_character_the_files_cannot_print_is_corrected_like_a_finding(self):
        bad = answered()
        bad['sections'][0]['lines'][1]['text'] = 'No trouble swallowing \U0001f600.'
        made, sender, ran = self.runs({a.WRITE: [bad], a.CHECK: [a.NOTHING_WRONG] * 2, a.FIX: [answered()]})
        self.assertEqual([step for step, _state in ran], [a.WRITE, a.CHECK, a.FIX, a.CHECK])
        self.assertIn('The printed page cannot show this character: GRINNING FACE', sender.read_by(a.FIX)[0])
        self.assertEqual(compose.problems(self.note_of(made).note), [])

    def test_a_correction_never_empties_a_note_and_a_dictation_is_never_nothing(self):
        nothing = answered(sections=[])
        made, _sender, ran = self.runs({a.WRITE: [wrong_dose()], a.CHECK: [{'findings': [WRONG_DOSE]}],
                                        a.FIX: [nothing, nothing]})
        self.assertEqual(ran, [(a.WRITE, OK), (a.CHECK, OK), (a.FIX, NOT), (a.FIX, NOT)])
        self.assertEqual((made.state, made.failure_kind), (Dictation.REVIEW, 'unreadable'))
        current = self.note_of(made)
        self.assertEqual((current.note['sections'][1]['rows'][0]['cells'][1], current.voices), ('40 mg', WHO))
        made, _sender, ran = self.runs({a.WRITE: [a.note(sections=[])] * 2}, a.confirmed(self.membership))
        self.assertEqual((ran, made.state, made.failure_kind), ([(a.WRITE, NOT)] * 2, Dictation.FAILED, 'unreadable'))

    def test_a_source_that_is_not_in_the_talk_is_not_kept(self):
        """Neither a line it does not have nor a voice; the second reader sees a line that names none."""
        made = answered()
        made['sections'][0]['lines'][0]['from'] = ['S23', 'S0', 'V2', note.BY_REQUEST, 'S3', 'S3', 7]
        made['sections'][0]['lines'][1]['from'] = ['S99']
        made, sender, _ran = self.runs({a.WRITE: [made], a.CHECK: [{'findings': [{**DOUBT, 'said': ['S99', 'V2', 'S8']}]}]})
        shown = self.review(made)
        self.assertEqual([one['from'] for one in shown['note']['sections'][0]['lines']], [['S3'], [], ['S8']])
        self.assertEqual([one['said'] for one in shown['check']['findings']], [['S8']])
        self.assertIn('N2 | No trouble swallowing, no black stools, weight unchanged. | from nothing named',
                      sender.read_by(a.CHECK)[0])


class RoomTests(VisitCase):
    """What a step may use, and what a send of it can cost at the most: that is held back from the visit's limit."""

    @override_settings(DICTATION_CEILING_USD='12')  # the limit of a visit (dictation.visit.ceiling_usd)
    def test_a_short_and_a_very_long_visit_fit_their_limit(self):
        """Even where nothing were ever known of what a send had cost. ``counted``: as the made-up visits of 300 and of
        10,000 words were, all four agents tried on them. However short the visit, its writer and its corrector have room to
        think."""
        for words, lines, counted, rooms in (
                (300, 35, [11_923, 3_891, 3_385, 4_500, 3_400], [8_000, 16_000, 40_000, 16_000, 40_000]),
                (10_000, 1250, [30_234, 22_372, 29_293, 30_948, 29_821], [8_000, 64_000, 40_000, 64_000, 40_000])):
            with self.subTest(words=words):
                said = tuple((1 + at % 2, ' '.join(['word'] * (words // lines + (at < words % lines))))
                             for at in range(lines))
                made, sender, ran = self.runs(
                    {a.HEAR: [a.heard(ds.VISIT_KIND.id)], a.WRITE: [wrong_dose()], a.FIX: [answered()],
                     a.CHECK: [{'findings': [WRONG_DOSE]}, a.NOTHING_WRONG]},
                    a.talked(self.membership, said, kind=None), counted=list(counted))
                self.assertEqual([step for step, _state in ran], [a.HEAR, a.WRITE, a.CHECK, a.FIX, a.CHECK])
                self.assertEqual([request.params['max_tokens'] for _step, request in sender.requests], rooms)
                held = [Decimal(run.worst_case_units) / 10 ** 8 for run in made.runs.order_by('created_at')]
                for tokens, (_step, request), one in zip(counted, sender.requests, held, strict=True):
                    self.assertAlmostEqual(one, pricing.send_worst_case_usd(tokens, request), 6)
                self.assertLess(max(held), Decimal('3.6'))
                self.assertLess(sum(held), Decimal(visit.ceiling_usd(made)) - Decimal('0.5'))  # beside the speech

    def test_a_dictation_may_use_what_it_could(self):
        self.assertEqual({step: (agent.max_tokens, agent.visit_tokens or agent.max_tokens)
                          for step, agent in steps.AGENTS.items()},
                         {a.HEAR: (8_000, 8_000), a.WRITE: (24_000, 64_000), a.CHECK: (12_000, 40_000),
                          a.FIX: (24_000, 64_000)})
        _made, sender, _ran = self.runs(
            {a.WRITE: [a.wrong_note()], a.CHECK: [{'findings': [a.WRONG_SIZE]}, a.NOTHING_WRONG], a.FIX: [a.note()]},
            a.confirmed(self.membership, [*a.SAID, 'word ' * 2000]))
        self.assertEqual([request.params['max_tokens'] for _step, request in sender.requests],
                         [24_000, 12_000, 24_000, 12_000])


def anew(made, kind):
    """``made``'s note asked for once more, as ``kind``: what POST /write-again leaves queued."""
    Dictation.objects.filter(pk=made.pk).update(state=Dictation.WRITING, failure_kind='', template_id=kind.id,
                                                template_version=kind.version, template_sha256=kind.sha256)
    Job.objects.create(dictation=made, kind=a.WRITE, requested_by=made.author)
    return made


class WorkedOnTests(VisitCase):
    """The doctor's own work on a visit's note: every way there is on a dictation's."""

    def check_again(self, made, *findings):
        with a.answering({a.CHECK: [{'findings': list(findings)}]}) as sender:
            answer = self.post(made, 'check-again', {'draft': self.review(made)['draft']})
            self.assertEqual(answer.status_code, 200, answer.content[:300])
            self.assertEqual(a.loop(), [(a.CHECK, OK)])
        return sender.sent

    def asked(self, made, text, answer, *checks):
        with a.answering({a.FIX: [answer], a.CHECK: list(checks) or [a.NOTHING_WRONG]}) as sender:
            self.act(made, {'op': 'ask', 'text': text})
            self.assertEqual(a.loop(), [(a.FIX, OK), (a.CHECK, OK)])
        return sender.sent

    def test_what_the_doctor_typed_decided_and_asked_is_told_as_a_dictations_is(self):
        """The same note in the same doctor's hands, once of a visit and once of a dictation of the same words: from the
        note on, the checker and the corrector are given the same."""
        kept = {'kind': 'added', 'line': 'N3', 'said': [], 'note': 'Nobody said how often.', 'do': 'remove', 'section': '',
                'after': '', 'fix': ''}
        corrected = without('voices')
        corrected['sections'][0]['lines'][0]['text'] = 'Heartburn twice this month.'  # as the doctor typed it

        def given(made) -> list:
            sent = self.check_again(made, kept, DOUBT)
            self.act(made, {'op': 'line', 'id': 'N1', 'text': 'Heartburn twice this month.'},
                     {'op': 'finding', 'id': 'F1', 'as': 'kept'})
            sent += self.check_again(made)
            sent += self.asked(made, 'Put the plan first.', corrected)
            return [text[text.index('\nTitle: '):] for _step, text in sent]
        alone = a.in_review(self.membership, without('voices'), kind=ds.VISIT_KIND.id,
                            said=[words for _voice, words in ds.TALK])
        whole = given(self.reviewed())
        self.assertEqual(whole, given(alone))
        _first, second, asked, last = whole
        decided = ('WHAT THE DOCTOR HAS DECIDED SINCE (it stands)\n'
                   f"- Left as it stands, though it was pointed out: {kept['note']}")
        for text in (second, asked, last):
            self.assertIn('N1 | Heartburn twice this month. | typed by the doctor', text)
            self.assertIn(f'\n\nNAMED AS NOT SAID: Vital signs; Allergies\n\n{decided}', text)
        self.assertIn(f"ALREADY WAITING FOR THE DOCTOR'S ANSWER\n- {DOUBT['note']}", second)
        self.assertTrue(asked.endswith('\n\nTHE DOCTOR ASKS\nPut the plan first.'), asked[-200:])
        self.assertIn('- Asked in writing: Put the plan first.', last)

    def test_a_change_asked_for_in_words(self):
        made = self.reviewed(answered(heard={**a.VISIT_NOTE['heard'], 'patient': 'Jane Synthetic'}))
        changed = without('voices')
        changed['sections'][5]['lines'][0] = {'text': 'In three months.', 'from': [note.BY_REQUEST, 'S21']}
        self.asked(made, 'See her in three months.', changed)
        shown = self.review(made)
        line = shown['note']['sections'][5]['lines'][0]
        self.assertEqual((line['text'], line['from'], shown['voices']), ('In three months.', [note.BY_REQUEST, 'S21'], WHO))
        self.assertEqual({one['name']: one['heard'] for one in shown['fields']}['patient'], 'Jane Synthetic')
        self.assertEqual((shown['changed']['asked'], shown['changed']['lines']), ('See her in three months.', [line['id']]))
        self.assertEqual(shape_problems(shown, {'ref': 'review'}), [])

    def test_a_correction_is_told_what_the_note_names_as_not_said(self):
        """As the note stands now. What it answers is the list from then on, an empty one too: no code carries an entry over."""
        made = self.reviewed()
        for told, left in (('Vital signs; Allergies', ['Allergies']), ('Allergies', []), ('nothing', ['Weight'])):
            with self.subTest(told):
                [(_step, given), _checked] = self.asked(made, 'Put the plan first.', {**without('voices'), 'not_said': left})
                self.assertIn(f'\n\nNAMED AS NOT SAID: {told}\n\n', given)
                self.assertEqual(self.review(made)['not_said'], left)

    def test_written_anew_as_the_same_or_as_another_kind(self):
        """From the same talk, by what the writer says of its voices this time; the header the doctor typed stays theirs,
        and what only they can settle is asked again."""
        made = self.reviewed(checks=({'findings': [DOUBT]},))
        self.act(made, {'op': 'field', 'field': 'patient', 'value': 'ZZPATIENTZZ Corrected'})
        for kind, voices in ((ds.VISIT_KIND, {**WHO, 'V3': 'visitor'}), (OTHER, {**WHO, 'V3': 'caregiver'})):
            with self.subTest(kind.id):
                made, sender, ran = self.runs({a.WRITE: [answered(title='', voices=voices)], a.CHECK: [a.NOTHING_WRONG]},
                                              anew(made, kind))
                self.assertEqual(ran, [(a.WRITE, OK), (a.CHECK, OK)])
                self.assertEqual(sender.read_by(a.WRITE), [visit_words.write_text(
                    kind, visit_words.with_breaks(visit.words_of(made)[1], []), False, steps._day(made))])
                self.assertIn(f"ALREADY WAITING FOR THE DOCTOR'S ANSWER\n- {DOUBT['note']}", sender.read_by(a.CHECK)[0])
                shown = self.review(made)
                self.assertEqual((shown['type']['id'], shown['note']['title'], shown['voices']),
                                 (kind.id, library.title_of(kind, False), voices))
                self.assertEqual({one['name']: one['value'] for one in shown['fields']}['patient'], 'ZZPATIENTZZ Corrected')
                self.assertEqual([one['note'] for one in shown['check']['findings']], [DOUBT['note']])


class ReviewTests(VisitCase):
    def test_a_visit_is_heard_written_checked_corrected_and_shown(self):
        made, _sender, ran = self.runs(
            {a.HEAR: [a.heard(ds.VISIT_KIND.id)], a.WRITE: [wrong_dose()], a.FIX: [answered()],
             a.CHECK: [{'findings': [WRONG_DOSE, DOUBT]}, a.NOTHING_WRONG]},
            a.talked(self.membership, kind=None, breaks=BROKEN, typed={**ds.TYPED, 'date_of_service': ''}))
        self.assertEqual(ran, [(step, OK) for step in (a.HEAR, a.WRITE, a.CHECK, a.FIX, a.CHECK)])
        shown, version = self.review(made), made.transcripts.get()
        self.assertEqual(shape_problems(shown, {'ref': 'review'}), [])

        def hits(one) -> list:
            return [(hit['id'], hit['where']) for hit in scan_dictation.scan_answer(
                self.detail(one), [one.transcripts.order_by('-id').first().text])]
        named = [('forbidden_key', '$.failure_kind'), ('versioned_id', '$.review.schema')]  # the contract's own two names
        self.assertEqual((hits(made), hits(self.in_review())), (named, named))
        self.assertEqual((shown['type']['id'], shown['type']['auto'], shown['voices']), (ds.VISIT_KIND.id, True, WHO))
        self.assertEqual([(section['title'], [(one.get('text', one.get('cells')), one['from'])
                                              for one in (*section['rows'], *section['lines'])])
                          for section in shown['note']['sections']],
                         [(section['title'], [(one.get('text', one.get('cells')), one['from'])
                                              for one in (*section.get('rows', ()), *section['lines'])])
                          for section in a.VISIT_NOTE['sections']])
        self.assertEqual([one['note'] for one in shown['check']['findings']], [DOUBT['note']])
        self.assertEqual(shown['open'], {'fields': ['date_of_service'], 'findings': ['F2']})
        draft = compose.live_draft(made)
        self.assertEqual((draft.transcript, draft.answer['schema']), (version, 'dictation-note@1'))

    def test_a_dictations_answer_and_its_review_hold_nothing_of_a_visits(self):
        """Whatever its writer adds."""
        made = self.in_review({**a.note(), 'voices': WHO}, typed={**ds.TYPED, 'date_of_service': ''})
        self.assertNotIn('voices', compose.live_draft(made).answer)
        self.assertEqual(self.note_of(made).voices, {})
        shown = self.review(made)
        self.assertEqual(('voices' in shown, [one for one in shown['fields'] if 'heard_day' in one]), (False, []))
        self.assertEqual({one['name']: one['heard'] for one in shown['fields']}['date_of_service'], '')

    def test_a_correction_that_was_used_keeps_its_words(self):
        """The line is the doctor's from then on, as one they typed: by these words the page tells that AI wrote it, one that
        moved as it stood too. One that was kept or that they answered by an edit shows none, and none of a dictation does
        (tests.test_dictation_review)."""
        stood = a.VISIT_NOTE['sections'][0]['lines'][2]['text']
        put_in = {'kind': 'missing', 'line': '', 'said': ['S12'], 'note': 'It was said.', 'do': 'add', 'section': 'T1',
                  'after': 'N2', 'fix': 'No weight loss.'}
        moved = {'kind': 'misplaced', 'line': 'N3', 'said': ['S8'], 'note': 'It is of the plan.', 'do': 'move',
                 'section': 'T5', 'after': '', 'fix': ''}
        others = ({**WRONG_DOSE, 'line': 'N1', 'fix': 'Much better.'}, {**WRONG_DOSE, 'line': 'N2', 'fix': 'No trouble.'})
        for first, words in ((put_in, put_in['fix']), (moved, stood)):
            with self.subTest(first['do']):
                made = self.reviewed(wrong_dose())
                with a.answering({a.CHECK: [{'findings': [first, WRONG_DOSE, *others]}]}):
                    self.assertEqual(self.post(made, 'check-again', {'draft': self.review(made)['draft']}).status_code, 200)
                    self.assertEqual(a.loop(), [(a.CHECK, OK)])
                after = self.act(made, {'op': 'finding', 'id': 'F1', 'as': 'used'}, {'op': 'finding', 'id': 'F2', 'as': 'used'},
                                 {'op': 'finding', 'id': 'F3', 'as': 'kept'},
                                 {'op': 'line', 'id': 'N2', 'text': 'Swallows well.', 'finding': 'F4'})
                self.assertEqual([(one['answered'], one['do'], one['fix'], one['after'])
                                  for one in after['check']['findings']],
                                 [('used', '', words, ''), ('used', '', WRONG_DOSE['fix'], ''), ('kept', '', '', ''),
                                  ('edited', '', '', '')])
                self.assertCountEqual([one.get('text', one.get('cells')) for section in after['note']['sections']
                                       for one in (*section['rows'], *section['lines']) if one['by'] == 'doctor'],
                                      [words, WRONG_DOSE['fix'], 'Swallows well.'])
                # and it keeps them after one more check, beside what that one finds
                doubt = {'kind': 'unclear', 'line': 'N1', 'said': ['S2'], 'note': 'Is this so?', 'do': '', 'section': '',
                         'after': '', 'fix': ''}
                with a.answering({a.CHECK: [{'findings': [doubt]}]}):
                    self.assertEqual(self.post(made, 'check-again', {'draft': after['draft']}).status_code, 200)
                    self.assertEqual(a.loop(), [(a.CHECK, OK)])
                later = self.review(made)
                self.assertEqual([(one['id'], one['answered'], one['fix']) for one in later['check']['findings']],
                                 [('F1', 'used', words), ('F2', 'used', WRONG_DOSE['fix']), ('F4', 'edited', ''), ('F5', '', '')])
                self.assertEqual(later['open'].get('findings'), ['F5'])

    def test_what_the_doctor_typed_stays_theirs_where_a_correction_moves_it(self):
        """The check is told to leave it alone; where it moves it all the same, its words are not given as the correction's:
        not where it says them again either. Words of its own are."""
        for fix, words in (('', ''), ('Walks every day.', ''), ('Walks daily.', 'Walks daily.')):
            with self.subTest(fix=fix):
                made = self.reviewed(a.VISIT_NOTE)
                self.act(made, {'op': 'line', 'id': 'N3', 'text': 'Walks every day.'})
                with a.answering({a.CHECK: [{'findings': [{'kind': 'misplaced', 'line': 'N3', 'said': [], 'do': 'move',
                                                           'note': 'It is of the plan.', 'section': 'T5', 'after': '',
                                                           'fix': fix}]}]}):
                    self.assertEqual(self.post(made, 'check-again', {'draft': self.review(made)['draft']}).status_code, 200)
                    self.assertEqual(a.loop(), [(a.CHECK, OK)])
                [found] = self.review(made)['check']['findings']
                after = self.act(made, {'op': 'finding', 'id': found['id'], 'as': 'used'})
                self.assertEqual([(one['answered'], one['fix']) for one in after['check']['findings']], [('used', words)])
                self.assertEqual([(section['id'], one['text']) for section in after['note']['sections']
                                  for one in section['lines'] if one['by'] == 'doctor'], [('T5', words or 'Walks every day.')])

    def test_the_day_a_visit_was_recorded_on_is_offered_where_nobody_typed_one(self):
        """The day it was in the zone it was started in (V1-D-3, DA-27), whatever was said of it; offered and never filled
        in: Sign waits for the doctor."""
        def dated(made) -> dict:
            return next(one for one in self.review(made)['fields'] if one['name'] == 'date_of_service')
        late = datetime(2027, 1, 15, 7, 30, tzinfo=timezone.utc)  # half past eleven the evening before
        for typed, said, heard, day in (('', '', '2027-01-14', True), ('', '2026-01-14', '2027-01-14', True),
                                        ('2027-01-13', '', '', None), ('2027-01-13', '2026-01-14', '', None),
                                        ('13 January', '2027-01-14', '', None)):
            with self.subTest(typed=typed, said=said):
                made = self.reviewed(answered(heard={**a.VISIT_NOTE['heard'], 'date_of_service': said}),
                                     typed={**ds.TYPED, 'date_of_service': typed})
                Dictation.objects.filter(pk=made.pk).update(created_at=late)
                shown = dated(made)
                self.assertEqual((shown['value'], shown['heard'], shown.get('heard_day')), (typed, heard, day))
        made = self.reviewed(typed=dict.fromkeys(ds.TYPED, ''))
        Dictation.objects.filter(pk=made.pk).update(created_at=late)
        self.assertEqual([one['name'] for one in self.review(made)['fields'] if 'heard_day' in one or one['heard']],
                         ['date_of_service'])
        made = self.reviewed(typed={**ds.TYPED, 'date_of_service': ''})
        Dictation.objects.filter(pk=made.pk).update(created_at=late)
        self.assertEqual((dated(made)['heard_shown'], dated(made)['problem']), ('14 Jan 2027', 'date'))
        Dictation.objects.filter(pk=made.pk).update(time_zone=ds.NEW_YORK)  # half past two in the morning there
        self.assertEqual((dated(made)['heard'], dated(made)['heard_shown']), ('2027-01-15', '15 Jan 2027'))
        Dictation.objects.filter(pk=made.pk).update(time_zone='')
        self.assertEqual((self.review(made)['open'], self.review(made)['can_sign']), ({'fields': ['date_of_service']}, False))
        self.assertEqual(self.sign(made, '0' * 64).status_code, 409)
        after = self.act(made, {'op': 'field', 'field': 'date_of_service', 'value': '2027-01-14'})
        self.assertEqual((dated(made)['heard'], 'heard_day' in dated(made), after['open']), ('', False, {}))
        self.assertEqual([one['name'] for one in after['fields'] if 'heard_day' in one], [])

    def test_who_a_voice_is_names_no_vendor(self):
        """Unless the talk holds the name, as every word an agent says beside the note."""
        voices = {'V1': 'doctor', 'V2': 'patient', 'V3': 'Claude, a machine'}
        made = self.reviewed(answered(voices=voices))
        self.assertEqual(self.review(made)['voices'], {**voices, 'V3': 'The system, a machine'})
        self.assertEqual(compose.live_draft(made).answer['voices'], voices)
        named = self.reviewed(answered(voices=voices), said=(*ds.TALK, (3, 'I am Claude, her daughter.')))
        self.assertEqual(self.review(named)['voices'], voices)
