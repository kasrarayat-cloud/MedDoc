"""The accuracy test of the agents (ops/eval_dictation) asks them what the app asks them: for the same words and the
same answers each request it makes is the app's to the byte, and so is the finished document. And its money: nothing is
sent that is not reserved first.

Its other half, which needs neither Django nor a database, is held by ops/test_eval_dictation.py. ops/ is no part of the
image, where this suite runs too and has nothing to test here."""
from __future__ import annotations

import base64
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import mock, skipUnless

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings

from dictation import access, compose, library, visit
from dictation import jobs as dictation_jobs
from dictation import models as dm
from dictation.agents import instructions, steps, visit_words
from dictation.agents import note as notes
from dictation.render import note_text
from dictation.speech import audio, elevenlabs, fake
from studio.fable import client as fable_client
from studio.fable import pricing
from tests import dictation_agent_support as a
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests.test_dictation_addendum import ADDED, PATHOLOGY, AddendumCase
from tests.test_dictation_addendum import SAID as SAID_LATER
from tests.test_dictation_api import machine_transcript
from tests.test_dictation_by_hand import spoken
from tests.test_dictation_review import ReviewCase
from tests.test_dictation_visit_note import BROKEN, DOUBT, UNKNOWN, WRONG_DOSE, answered, without, wrong_dose
from tests.test_dictation_visit_speech import ONE, THREE, TWO, VisitSpeechCase
from tests.test_dictation_worker import WorkerCase

OPS = (Path(settings.BASE_DIR) / 'ops').is_dir()
if OPS:
    from ops import install
    from ops.eval_dictation import agents, inside, items, judge, run
VISITS = [f'visit-{name}-01' for name in ('nothing', 'procedure', 'three-voices', 'traps', 'two-children')]
DAY, RECORDED = date(2026, 12, 28), 'RECORDED ON Monday, December 28, 2026\n\n'
here_only = skipUnless(OPS, 'ops/ is not part of the image')
BUSY = a.refused(529, 'overloaded_error', kind='busy')


class Kept(a.Sender):
    """The scripted sender of the agents' tests; ``kept`` holds each request it counted or sent, as its bytes."""

    def __init__(self, answers, **more):
        super().__init__(answers, **more)
        self.kept = []

    def _keep(self, what, request):
        self.kept.append((what, self.step_of[request.params['system']], fable_client.canonical(request.params)))

    def count_input_tokens(self, request):
        self._keep('counted', request)
        return super().count_input_tokens(request)

    def send(self, request):
        self._keep('sent', request)
        return super().send(request)


class Money:
    """The run's money as a list of what was reserved and settled; ``room``: what may still be reserved, in units."""

    def __init__(self, room=10 ** 12):
        self.room, self.log = room, []

    def reserve(self, step, model, worst):
        if worst > self.room:
            return False
        self.log.append(('reserved', step, worst))
        return True

    def settle(self, step, outcome, cost, seconds):
        self.log.append(('settled', step, cost))


def item_of(name):
    return items.read(items.SET / f'{name}.json')


def note_of(item, times=1):
    """A document that says every fact of ``item`` so many ``times``, without a title of its own."""
    return a.note(title='', not_said=item['left_out'], sections=[{'title': 'What was said', 'as': 'list', 'lines': [
        {'text': one['fact'], 'from': ['S1']} for one in item['facts'] * times]}])


class SameRoad:
    def asked_the_same(self, dictation, answers, said, *, chosen='', counts=(), first=None):
        """(the steps the app's own job loop sent for ``dictation``, the words or the talk ``said``, under ``answers``;
        what the accuracy test's road made of them), once that road is seen to make the same requests. ``first``: the
        answer whose signed document it is an addendum to. ``rooms`` keeps the tokens each might use."""
        with mock.patch.object(a, 'Sender', Kept), a.answering(answers, counted=list(counts) or 4000) as app:
            a.loop()
        dictation.refresh_from_db()
        here = Kept(answers, counted=list(counts) or 4000)
        with override_settings(**a.LIVE), mock.patch.object(steps, 'BUSY_SECONDS', 0):
            made = agents.write(agents.Asker(here, Money(), first, visit.is_visit(dictation), steps._day(dictation)),
                                access.specialties(dictation.workspace), list(said), chosen)
        self.assertEqual([one[:2] for one in here.kept], [one[:2] for one in app.kept])
        for (what, step, mine), (_what, _step, the_apps) in zip(here.kept, app.kept):
            self.assertEqual(mine, the_apps, f'{what} {step}')
        sent = [(step, json.loads(data)) for what, step, data in app.kept if what == 'sent']
        self.rooms = {step: request['max_tokens'] for step, request in sent}
        return [step for step, _request in sent], made

    def same(self, dictation, answers, said, **more):
        """The steps sent, once the finished document is seen to be the same too."""
        ran, made = self.asked_the_same(dictation, answers, said, **more)
        self.assertEqual(dictation.state, dm.Dictation.REVIEW)
        current = compose.read(dictation, compose.live_draft(dictation))
        self.assertEqual({key: made.get(key, {}) for key in ('kind', 'note', 'not_said', 'heard', 'found', 'voices')},
                         {'kind': current.kind, 'note': current.note, 'not_said': current.not_said,
                          'heard': current.heard, 'found': current.waiting(), 'voices': current.voices})
        _identity, page = note_text.shown(compose.composition(current, 'Dr Reviewer Synthetic'))
        self.assertEqual(agents.printed(made['note']), [page[0], *page[page.index(''):-1]])  # all but the typed header
        self.assertEqual(made['corrected'], a.FIX in self.rooms)
        return ran


@here_only
class TheAppsOwnRequestsTests(SameRoad, TestCase):
    def setUp(self):
        self.user, self.membership = ds.reviewer(ds.practice())

    def both(self, answers, *, said=a.SAID, chosen=a.COLONOSCOPY, counts=()):
        return self.same(a.confirmed(self.membership, said, kind=chosen or None), answers, said, chosen=chosen,
                         counts=counts)

    def test_without_a_correction(self):
        self.assertEqual(self.both({a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]}), [a.WRITE, a.CHECK])

    def test_with_a_correction(self):
        for said in ('', 'Jane Synthetic'):  # which the corrector is not told, and does not say again
            wrong = {**a.wrong_note(), 'heard': {**a.NOTE['heard'], 'patient': said}}
            self.assertEqual(self.both({a.WRITE: [wrong], a.CHECK: [{'findings': [a.WRONG_SIZE]}, a.NOTHING_WRONG],
                                        a.FIX: [a.note(title='')]}), [a.WRITE, a.CHECK, a.FIX, a.CHECK])

    def test_the_kind_heard_the_kind_chosen_and_a_document_of_no_kind(self):
        answers = {a.HEAR: [a.heard(a.LETTER)], a.WRITE: [a.note(title='')], a.CHECK: [a.NOTHING_WRONG]}
        self.assertEqual(self.both(answers, chosen=''), [a.HEAR, a.WRITE, a.CHECK])
        self.assertEqual(self.both(answers, chosen=a.TAPER), [a.WRITE, a.CHECK])
        answers[a.HEAR] = [a.heard('other', name='Fitness for duty statement', kind='letter')]
        self.assertEqual(self.both(answers, chosen=''), [a.HEAR, a.WRITE, a.CHECK])

    def test_an_answer_that_cannot_be_read_and_a_busy_vendor(self):
        for again in ('I could not.', BUSY):
            with self.subTest(again=type(again).__name__):
                self.assertEqual(self.both({
                    a.HEAR: [again, a.heard()], a.WRITE: [again, a.wrong_note()], a.FIX: [again, a.note()],
                    a.CHECK: [again, {'findings': [a.WRONG_SIZE]}, again, a.NOTHING_WRONG]}, chosen=''),
                    [a.HEAR] * 2 + [a.WRITE] * 2 + [a.CHECK] * 2 + [a.FIX] * 2 + [a.CHECK] * 2)
        self.assertEqual(self.both({a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]}, counts=(None, 4000, 4000)),
                         [a.WRITE, a.CHECK])  # a count that failed is asked for once more too

    def test_a_doubt_goes_with_the_corrected_note_and_a_finding_after_it_to_the_doctor(self):
        self.assertEqual(self.both({
            a.WRITE: [a.wrong_note()], a.FIX: [a.wrong_note()],
            a.CHECK: [{'findings': [a.WRONG_SIZE, a.DOUBT]}, {'findings': [a.WRONG_SIZE]}]}),
            [a.WRITE, a.CHECK, a.FIX, a.CHECK])
        self.assertEqual(self.both({a.WRITE: [a.note()], a.CHECK: [{'findings': [a.DOUBT]}]}), [a.WRITE, a.CHECK])

    def test_a_character_the_page_cannot_print_is_corrected(self):
        bad = a.note()
        bad['sections'][0]['lines'][0]['text'] = 'Average risk screening \U0001f600.'
        self.assertEqual(self.both({a.WRITE: [bad], a.CHECK: [a.NOTHING_WRONG] * 2, a.FIX: [a.note()]}),
                         [a.WRITE, a.CHECK, a.FIX, a.CHECK])

    def test_the_room_of_each_length_with_the_sets_own_words(self):
        wrong, rooms = {**a.WRONG_SIZE, 'line': 'N1', 'said': ['S1'], 'do': '', 'fix': ''}, []
        for name, times in (('letter-01', 1), ('letter-01', 6), ('session-01', 1), ('long-01', 1)):
            item = item_of(name)
            self.assertEqual(self.both({
                a.WRITE: [note_of(item, times)], a.CHECK: [{'findings': [wrong]}, a.NOTHING_WRONG],
                a.FIX: [note_of(item)]}, said=agents.sentences(item['dictation']), chosen=item['type']),
                [a.WRITE, a.CHECK, a.FIX, a.CHECK])
            rooms.append((self.rooms[a.WRITE], self.rooms[a.FIX]))
        self.assertEqual((rooms[0], rooms[1][0], rooms[3]), ((8_000, 8_000), 8_000, (24_000, 24_000)))
        self.assertTrue(8_000 < rooms[1][1] < 24_000, rooms)  # the corrector's grows with the note
        self.assertTrue(8_000 < rooms[2][0] <= rooms[2][1] < 24_000, rooms)  # the writer's with the words

    def test_a_dictation_is_cut_as_the_words_a_doctor_confirms(self):
        client = ds.doctor_client(self.user)
        for name in ('letter-01', 'eyes-01', 'long-01'):
            with self.subTest(name), override_settings(DICTATION='on'):
                text = item_of(name)['dictation']
                dictation = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING)
                machine = machine_transcript(dictation, text)
                answer = client.post(f'/api/dictations/{dictation.pk}/transcript', json.dumps(
                    {'text': text, 'machine_sha256': machine.sha256, 'plays': 0}), content_type='application/json')
                self.assertEqual(answer.status_code, 201, answer.content[:300])
                stored = dm.TranscriptVersion.objects.get(pk=answer.json()['transcript'])
                self.assertEqual([one['text'] for one in stored.segments], agents.sentences(text))


def visit_of(said=ds.TALK, breaks=()):
    """What an item of the set holds of the visit whose talk is ``said``, [(voice, words), ...]."""
    return {'lines': [list(one) for one in said], 'breaks': [dict(one) for one in breaks]}


@here_only
class TheAppsOwnRequestsForAVisitTests(SameRoad, TestCase):
    def setUp(self):
        self.user, self.membership = ds.reviewer(ds.practice())

    def road(self, answers, item, *, how='same', chosen=ds.VISIT_KIND.id, counts=()):
        talk = agents.talk(item)
        made = a.talked(self.membership, [(one['voice'], one['text']) for one in talk if 'text' in one],
                        breaks=item['breaks'], kind=chosen or None)
        self.dictation = made
        return getattr(self, how)(made, answers, talk, chosen=chosen, counts=counts)

    def test_the_kind_chosen_heard_and_none_and_a_talk_with_breaks(self):
        other = a.heard('other', name='Fitness for duty statement', kind='letter')
        for name, hear, item in (('chosen', [], visit_of()), ('heard', [a.heard(ds.VISIT_KIND.id)], visit_of()),
                                 ('no kind', [other], visit_of()), ('broken', [], visit_of(UNKNOWN, BROKEN))):
            with self.subTest(name):
                self.assertEqual(self.road({
                    a.HEAR: hear, a.WRITE: [wrong_dose()], a.FIX: [without('voices')],
                    a.CHECK: [{'findings': [WRONG_DOSE, DOUBT]}, a.NOTHING_WRONG]}, item,
                    chosen='' if hear else ds.VISIT_KIND.id),
                    [a.HEAR] * len(hear) + [a.WRITE, a.CHECK, a.FIX, a.CHECK])
        self.assertEqual(self.road({a.WRITE: [answered()], a.CHECK: [a.NOTHING_WRONG]}, visit_of()), [a.WRITE, a.CHECK])

    def test_an_answer_that_cannot_be_read_and_a_busy_vendor(self):
        for again in ('I could not.', BUSY):
            with self.subTest(again=type(again).__name__):
                self.assertEqual(self.road({
                    a.HEAR: [again, a.heard()], a.WRITE: [again, wrong_dose()], a.FIX: [again, answered()],
                    a.CHECK: [again, {'findings': [WRONG_DOSE]}, again, a.NOTHING_WRONG]}, visit_of(), chosen=''),
                    [a.HEAR] * 2 + [a.WRITE] * 2 + [a.CHECK] * 2 + [a.FIX] * 2 + [a.CHECK] * 2)

    def test_a_talk_in_which_nothing_belongs_in_a_note(self):
        nothing = answered(title='', sections=[], not_said=[])
        for first in ([], ['I could not.']):
            ran, made = self.road({a.WRITE: [*first, nothing]}, visit_of(), how='asked_the_same')
            self.assertEqual((ran, made['note'], self.dictation.failure_kind),
                             ([a.WRITE] * (len(first) + 1), None, dictation_jobs.NOTHING))
        self.assertEqual(self.road({  # of the corrector it is no answer
            a.WRITE: [wrong_dose()], a.FIX: [nothing, answered()], a.CHECK: [
                {'findings': [WRONG_DOSE]}, a.NOTHING_WRONG]}, visit_of()), [a.WRITE, a.CHECK, a.FIX, a.FIX, a.CHECK])

    def test_the_sets_own_visits_and_the_room_each_has(self):
        rooms = {}
        for path in sorted(items.SET.glob('visit-*.json')):
            item = items.read(path)
            if item['facts']:
                self.assertEqual(self.road({
                    a.WRITE: [note_of(item)], a.FIX: [note_of(item)],
                    a.CHECK: [{'findings': [{**a.WRONG_SIZE, 'line': 'N1', 'said': ['S1'], 'do': '', 'fix': ''}]},
                              a.NOTHING_WRONG]}, item, chosen=item['type']), [a.WRITE, a.CHECK, a.FIX, a.CHECK])
                rooms[item['id']] = self.rooms[a.WRITE]
        self.assertEqual((rooms['visit-traps-01'], rooms['visit-two-children-01']), (steps.VISIT_ROOM,) * 2)
        self.assertTrue(steps.VISIT_ROOM < rooms['visit-procedure-01'] < rooms['visit-three-voices-01'] < 64_000, rooms)


@here_only
class TheAppsOwnRequestsForAnAddendumTests(SameRoad, AddendumCase):
    def both(self, answers, *, first=None, said=SAID_LATER):
        first = first or a.note()
        dictation = self.started(self.signed(answer=first))
        a.says(dictation, said)
        spoken(dictation)
        return self.same(dictation, answers, said, first=first)

    def test_without_and_with_a_correction_and_no_title_of_an_agents(self):
        wrong = {**a.WRONG_SIZE, 'line': 'N1', 'said': ['S2'], 'do': '', 'fix': ''}
        for title in ('', 'Polyp Addendum', 'x' * (notes.TITLE_CHARS + 1)):
            self.assertEqual(self.both({a.WRITE: [{**ADDED, 'title': title}], a.CHECK: [a.NOTHING_WRONG]}),
                             [a.WRITE, a.CHECK])
            self.assertEqual(self.both({
                a.WRITE: [ADDED], a.CHECK: [{'findings': [wrong, {**a.DOUBT, 'line': 'N1'}]}, a.NOTHING_WRONG],
                a.FIX: [{**PATHOLOGY, 'title': title}]}), [a.WRITE, a.CHECK, a.FIX, a.CHECK])

    def test_the_sets_own_addenda_beside_their_signed_documents(self):
        names = [name for name, (_own, limits) in items.SPECIAL.items() if limits is items.ADDED]
        self.assertEqual(len(names), 5)
        for name in names:
            with self.subTest(name):
                item = item_of(name)
                self.assertEqual(self.both(
                    {a.WRITE: [note_of(item)], a.CHECK: [a.NOTHING_WRONG]}, said=agents.sentences(item['dictation']),
                    first={**item['first'], 'not_said': [], 'heard': a.NOTE['heard']}), [a.WRITE, a.CHECK])


@here_only
class ADocumentChangedByHandTests(ReviewCase):
    """What the second reader is asked about each document of ops/eval_dictation/changed is what the app asks it once a
    doctor has made the same changes on the page and presses "Check again"."""

    def checked_again(self, dictation, answer):
        """What was counted and sent for one more check of ``dictation``, answered with ``answer``."""
        with mock.patch.object(a, 'Sender', Kept), a.answering({a.CHECK: [answer]}) as app:
            asked = self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']})
            self.assertEqual(asked.status_code, 200, asked.content[:300])
            a.loop()
        return app.kept

    def on_the_page(self, item, acts):
        """(the dictation or the visit ``item``, what its last check was asked) after ``acts``, each through the page's
        routes; a `check` among them is one more, with what it found."""
        with a.answering({a.WRITE: [{**a.note(not_said=[]), **{
                part: item[part] for part in ('title', 'sections', 'voices') if part in item}}], a.CHECK: [a.NOTHING_WRONG]}):
            made = (a.talked(self.membership, [tuple(one) for one in item['lines']], kind=item['type']) if 'lines' in item
                    else a.confirmed(self.membership, item['said'], kind=item['type']))
            a.loop()
        for act in acts:
            if act['op'] == 'check':
                self.checked_again(made, {'findings': act['findings']})
            else:
                self.act(made, act)
        return made, self.checked_again(made, a.NOTHING_WRONG)

    def test_each_change_is_one_of_the_pages_and_its_request_the_apps(self):
        count = asked = 0
        for path in sorted(items.CHANGED.glob('*.json')):
            item = items.read(path)
            for case in item['cases']:
                with self.subTest(f"{item['id']}.{case['id']}"):
                    made, the_apps = self.on_the_page(item, case['acts'])
                    here = Kept({a.CHECK: [a.NOTHING_WRONG]}, counted=4000)
                    asker = agents.Asker(here, Money(), whole='lines' in item, day=steps._day(made))
                    current, content, read = agents.changed(asker, item, case['acts'])
                    self.assertEqual(asker.ask(a.CHECK, content, read), current.waiting())
                    self.assertEqual(here.kept, the_apps)
                    self.assertEqual([one[0] for one in the_apps], ['counted', 'sent'])
                    self.assertTrue(current.typed or current.decided, 'nothing was changed or settled by hand')
                    places = {notes.TITLE, *(section['id'] for section in current.note['sections']),
                              *(line['id'] for _section, line in notes.lines(current.note))}
                    self.assertEqual(set(case['asks']) - places, set())
                count, asked = count + 1, asked + bool(case['asks'])
        self.assertEqual((count, asked, judge.UNCLEAR), (76, 33, notes.UNCLEAR))


@here_only
class TheAppsOwnSpeechRequestTests(WorkerCase):
    def test_a_recording_is_sent_as_the_app_sends_it(self):
        script = fake.load_script('colonoscopy_short')
        dictation, _job = self.recorded(2)
        app, here, money = fake.FakeTransport(script=script), fake.FakeTransport(script=script), Money()
        self.tick(app)
        wav = app.sent[0]['data']
        self.assertEqual(audio.wav_of_pcm(audio.pcm_of(wav)), wav)  # how inside.py makes one of a recording's samples
        heard = agents.Asker(None, money).transcript(here, wav)
        self.assertEqual(here.sent, app.sent)
        self.assertEqual(heard, dm.TranscriptVersion.objects.get(dictation=dictation).text)
        self.assertEqual([one[:2] for one in money.log], [('reserved', 'speech'), ('settled', 'speech')])
        self.assertTrue(0 < money.log[1][2] <= money.log[0][2])


@here_only
class TheAppsOwnSpeechRequestsForAVisitTests(VisitSpeechCase):
    def both(self, turns, *takes):
        """The talk the agents get of the recorded ``takes`` ([sound], or [sound, why it stands after a break, how many
        seconds]), or the kind of failure, once the app's job and the accuracy test are seen to send the same parts and
        to make the same of what they hear, ``turns`` (dictation_speech_support.InTurn)."""
        def plain(words):
            return words if isinstance(words, str) else [
                tuple(one['gap'][name] for name in ('after', 'why', 'seconds')) if 'gap' in one
                else (one['label'], one['voice'], one['text']) for one in words]
        made, _job = self.at_finish(*((f'{gap[0]}:{gap[1]}', sound) if gap else sound for sound, *gap in takes))
        app, here, money = speech.InTurn(*turns), speech.InTurn(*turns), Money()
        self.work(app)
        made.refresh_from_db()
        breaks = [{'after': 1, 'why': gap[0], 'seconds': gap[1]} for _sound, *gap in takes if gap]
        try:
            heard = agents.Asker(None, money, whole=True).talk_heard([(here, sound) for sound, *_gap in takes], breaks)
        except agents.Stopped as stopped:
            heard = stopped.kind
        self.assertEqual([one['sha256'] for one in here.sent], [one['sha256'] for one in app.sent])
        self.assertEqual([one[:2] for one in money.log],
                         [('reserved', agents.SPEECH), ('settled', agents.SPEECH)] * len(app.sent))
        self.assertEqual(plain(heard), plain(made.failure_kind or steps._words(made)[2]))
        return heard if isinstance(heard, str) else visit_words.talk(heard)

    def test_each_take_and_each_part_of_a_long_one_is_sent_as_the_app_sends_it(self):
        self.assertIn('\nS2 | V2 | My stomach hurts after meals.', self.both([ONE], [speech.noise(3)]))
        self.assertIn(
            'S2 | V2 | My stomach hurts after meals.\n(the doctor paused the recording here, for about a minute)\n'
            'S3 | V3 | Any weight loss?\nS4 | V4 | None at all.\nS5 | V3 | Good to hear.\n'
            '(the recording broke off here; how much is missing is not known)\nS6 | V5 | One more thing, doctor.',
            self.both([ONE, TWO, THREE],
                      [speech.noise(3)], [speech.noise(2), 'paused', 75], [speech.noise(2, seed=9), 'lost', 0]))
        self.assertIn(  # two parts of one take, the second's answer ending early, and a take too short to be sent
            'S5 | V3 | Good to hear.\n(about 6 minutes here could not be written down)\n(the doctor paused the '
            'recording here)\n(the doctor paused the recording here)\nS6 | V5 | One more thing, doctor.',
            self.both([ONE, (TWO, {'audio_duration_secs': 100}), THREE], [speech.noise(15 * 60 + 40)],
                      [speech.noise(0.05), 'paused', 9], [speech.noise(2), 'paused', 9]))
        self.assertIn('could not be written down)',  # its last word stands behind the length its answer names
                      self.both([(TWO, {'audio_duration_secs': 1})], [speech.noise(9)]))

    def test_a_recording_that_brings_no_talk_ends_as_in_the_app(self):
        self.assertEqual(self.both(['empty'], [speech.noise(2)]), dictation_jobs.NOTHING)
        self.assertEqual(self.both(['empty'], [speech.noise(0.05)]), dictation_jobs.NOTHING)
        self.assertEqual(self.both([(fake.script_from_text(''), {'audio_duration_secs': 0})], [speech.noise(9)]),
                         dictation_jobs.DOCUMENT)

    def test_a_recording_longer_than_the_app_makes_one_is_not_sent(self):
        for whole, seconds, sent in ((True, 20, 2), (True, 21, 0), (False, 60, 1), (False, 61, 0)):
            here, asker = speech.InTurn(ONE), agents.Asker(None, Money(), whole=whole)
            limits = {'VISIT_MAX_SECONDS': 60 if whole else 1, 'DICTATION_MAX_SECONDS': 1 if whole else 60}
            with self.subTest(whole=whole, seconds=seconds), override_settings(**limits):
                try:
                    if whole:
                        asker.talk_heard([(here, speech.noise(40)), (here, speech.noise(seconds))], [
                            {'after': 2, 'why': 'paused', 'seconds': 9}])
                    else:
                        asker.transcript(here, audio.wav_of_pcm(speech.noise(seconds)))
                except agents.Stopped as stopped:
                    self.assertEqual(stopped.kind, dictation_jobs.TOO_LONG)
                self.assertEqual(len(here.sent), sent)


@here_only
class OneDocumentTests(SimpleTestCase):
    """inside.py, what runs in the container, under scripted answers."""

    def said(self, **changes):
        """(the events it writes, the words the agents were given) for the job of letter-01 with ``changes``."""
        job = {'item': item_of('letter-01'), 'planted': None, 'recorded': run.RECORDED, 'dry': True, 'by_hand': True,
               'chosen': False, 'recording': '', **changes}
        with mock.patch.object(agents, 'write', wraps=agents.write) as write, \
                mock.patch.object(sys, 'stdin', io.StringIO(json.dumps(job) + '\n' + 'go\n' * 9)), \
                contextlib.redirect_stdout(io.StringIO()) as written:
            inside.main()
        return ([json.loads(row) for row in written.getvalue().splitlines()],
                write.call_args and write.call_args.args[2])

    def requests(self, events):
        return {one['who']: one['text'] for one in events if one['event'] == 'request'}

    def test_the_agents_and_the_judge_are_told_the_day_of_the_run(self):
        """One for every item: all of them but the one that hears the kind, as in the app."""
        send = inside.Scripted.send
        for name, above in (('letter-01', 'THE DICTATION\nS1 | '), ('addendum-side-01', 'THE DICTATION\nS1 | '),
                            ('visit-procedure-01', 'THE TALK (line | voice | words)\nS1 | V1 | ')):
            sent = []
            with mock.patch.object(inside.Scripted, 'send', autospec=True, side_effect=lambda one, request: (
                    sent.append((one.step_of[request.params['system']], request)), send(one, request))[1]):
                self.said(item=item_of(name), by_hand=False, recorded='2027-07-04')
            self.assertEqual([step for step, _request in sent], [
                *([] if name.startswith('addendum') else [a.HEAR]), a.WRITE, a.CHECK, a.FIX, a.CHECK, agents.JUDGE])
            for step, request in sent:
                text = request.params['messages'][0]['content'][0]['text']
                with self.subTest(name, step=step):
                    self.assertEqual((text.count('RECORDED ON'), text.count(f'RECORDED ON Sunday, July 4, 2027\n\n{above}')),
                                     (0, 0) if step == a.HEAR else (1, 1))

    def test_a_visits_agents_get_its_talk_as_a_machine_heard_it_and_so_does_the_judge(self):
        item = item_of('visit-procedure-01')
        events, given = self.said(item=item)
        self.assertEqual(given, agents.talk(item))
        [read] = self.requests(events).values()
        self.assertTrue(read.startswith(
            f'{judge.JUDGE}{judge.VISIT}\n\n{RECORDED}THE TALK (line | voice | words)\nS1 | V1 | '))
        self.assertIn('\nS154 | V4 | ', read)  # his words under a number that is not his
        self.assertIn('\nWHO THE WRITER TOOK EACH VOICE FOR: V1 not told; V2 not told; V3 not told; V4 not told\n',
                      read)
        self.assertEqual(events[-1], {'event': 'end'})

    def test_of_a_visits_recording_the_agents_get_what_was_heard_and_the_judge_who_said_what(self):
        item = item_of('visit-procedure-01')
        heard = fake.script_of_lines([(1, 'A talk.'), (0, 'The engine heard this.')])
        item['breaks'] = [{'after': 200, 'why': 'paused', 'seconds': 60}]
        take = base64.b64encode(bytes(64_000)).decode()
        with mock.patch.object(fake, 'script_of_lines', return_value=heard):
            events, given = self.said(item=item, recording=[take, take])
        written = ('THE TALK (line | voice | words)\nS1 | V1 | A talk.\nS2 | V2 | The engine heard this.\n'
                   '(the doctor paused the recording here, for about a minute)\n'
                   'S3 | V3 | A talk.\nS4 | V4 | The engine heard this.')
        self.assertEqual(visit_words.talk(given), written)
        [transcript] = [one['text'] for one in events if one['event'] == 'transcript']
        self.assertEqual(items.words_of(transcript), 'A talk. The engine heard this. A talk. The engine heard this.')
        read = self.requests(events)
        self.assertIn('\nS154 | V2 | ', read['judge'])
        for not_told in ('The engine heard this.', 'WHO THE WRITER TOOK'):
            self.assertNotIn(not_told, read['judge'])
        self.assertTrue(read['ear'].startswith(f'{judge.EAR}{judge.EAR_VISIT}\n\nTHE WORDS AS SPOKEN\nTHE TALK ('))
        self.assertIn('\nS154 | V2 | ', read['ear'])
        self.assertIn(f'\n\nTHE TRANSCRIPT\n{written}\n', read['ear'])

    def test_a_visit_with_nothing_in_it_for_a_note_is_not_judged(self):
        events, _given = self.said(item=item_of('visit-nothing-01'))
        self.assertEqual([one for one in events if one['event'] not in ('about', 'reserve', 'settle')], [
            {'event': 'document', 'kind': 'family-medicine.acute_visit', 'name': 'Acute visit', 'nothing': True},
            {'event': 'end'}])

    def test_a_planted_visit_brings_what_stands_beside_its_note(self):
        planted = run.units(True)
        for case, asked, third in (('clean', 2, 'daughter'), ('A', 2, 'daughter'), ('B', 0, 'patient')):
            events, _given = self.said(**planted[f'visit-traps.{case}'])
            [document] = [one for one in events if one['event'] == 'document']
            self.assertEqual(document['waiting'], asked, case)
            self.assertIn(f'WHO THE WRITER TOOK EACH VOICE FOR: V1 doctor; V2 patient; V3 {third}; V4 doctor',
                          self.requests(events)['judge'])

    def test_a_run_looks_ahead_for_the_largest_send_of_the_set(self):
        the_set = [items.read(path) for path in sorted(items.SET.glob('*.json'))]
        for whole, room in enumerate(run.LARGEST):
            longest = max((one for one in the_set if ('lines' in one) == whole), key=lambda one: len(json.dumps(one)))
            events, _given = self.said(item=longest, by_hand=False)
            worst = {one['step']: Decimal(one['worst']) for one in events if one['event'] == 'reserve'}
            self.assertEqual(set(worst), {*steps.AGENTS, agents.JUDGE})
            self.assertTrue(room * 9 / 10 < max(worst.values()) <= room, (longest['id'], worst))

    def test_listening_keeps_the_answer_and_tells_its_numbers(self):
        events, _given = self.said(item=None, recording=base64.b64encode(bytes(64_000)).decode())
        [answer] = [one for one in events if one['event'] == 'answer']
        [told] = [one for one in events if one['event'] == 'document']
        self.assertEqual((answer['who'], json.loads(answer['answer'])['text']),
                         ('speech', ' '.join(words for _voice, words in ds.TALK)))
        self.assertEqual((told['voices'], told['lines the app makes of it'], told['its items rebuild its text']),
                         (3, len(ds.TALK), 'yes'))
        self.assertLess(events.index(answer), events.index(told))
        odd = [{'text': words, 'type': kind, 'speaker_id': voice, 'start': 0.1, 'end': 0.2} for words, kind, voice in (
            ('Good morning.', 'word', 'speaker_0'), ('', 'word', 'speaker_0'), ('Sit', 'word', None),
            (' ', 'spacing', None), ('up.', 'word', 'speaker_1'))]
        recording = elevenlabs.audio_of(audio.wav_of_pcm(bytes(64_000)))
        self.assertEqual(agents.listened(json.dumps({
            'text': 'Good morning. Sit up. Well.', 'words': odd, 'audio_duration_secs': 1.5}).encode(), recording), {
                'seconds of the recording': 2.0, 'seconds it names': 1.5, 'the app can read it': 'yes', 'its items': 5,
                'spaces among them': 1, 'its items rebuild its text': 'no', 'items without a text': 1,
                'words with a space inside': 1, 'words that stand only in its text or only in its items': 1,
                'words without a voice': 1, 'voices': 2, 'lines the app makes of it': 3, 'lines without a voice': 1})
        self.assertEqual(agents.listened(b'{"text": "Well."}', recording), {
            'seconds of the recording': 2.0, 'the app can read it': 'no: The answer has no word list.'})

    def test_the_agents_get_what_the_engine_heard_and_the_judge_what_was_spoken(self):
        item, heard = item_of('letter-01'), fake.script_from_text('A letter. The engine heard this.')
        with mock.patch.object(fake, 'script_from_text', return_value=heard):
            events, words = self.said(recording=base64.b64encode(bytes(32_000)).decode())
        self.assertEqual(words, ['A letter.', 'The engine heard this.'])
        asked = {one['who']: one['text'] for one in events if one['event'] == 'request'}
        self.assertIn(f"THE WORDS AS SPOKEN\n{item['dictation']}\n\nTHE TRANSCRIPT\n{heard.text}", asked['ear'])
        self.assertIn(f"{RECORDED}THE DICTATION\nS1 | {agents.sentences(item['dictation'])[0]}", asked['judge'])
        self.assertNotIn('The engine heard this.', asked['judge'])

    def test_the_judge_of_an_addendum_is_told_so_and_a_run_is_bound_to_that_too(self):
        told = []

        class Told(inside.Scripted):
            def send(self, request):
                told.append((request.params['system'], request.params['max_tokens']))
                return super().send(request)

        for item in (item_of('addendum-side-01'), item_of('visit-traps-01')):
            asker = agents.Asker(Told(item, []), Money(), item.get('first'), 'lines' in item)
            asker.ask(agents.JUDGE, 'The document.', lambda answer, item=item: judge.read(answer, item))
        asker.ask(agents.EAR, 'Both texts.', judge.read_ear)
        self.assertEqual(told, [(judge.JUDGE + judge.ADDENDUM, 24_000), (judge.JUDGE + judge.VISIT, 64_000),
                                (judge.EAR + judge.EAR_VISIT, 40_000)])
        was = agents.about()['agents']
        for change in ({'addendum': 'Another paragraph.'}, {'visit': 'Other words.'}, {'visit_tokens': 7}):
            bound = []
            for each in (steps.AGENTS, agents.OWN):
                for step, agent in list(each.items()):
                    with mock.patch.dict(each, {step: replace(agent, **change)}):
                        now = agents.about()['agents']
                    bound += [(step, one) for one in now if now[one] != was[one]]
            self.assertEqual(bound, [(step, step) for step in was], change)

    def test_a_kind_the_doctor_chose_is_not_heard(self):
        for chosen, first in ((False, a.HEAR), (True, a.WRITE)):
            events, words = self.said(chosen=chosen)
            self.assertEqual(words, agents.sentences(item_of('letter-01')['dictation']))
            self.assertEqual(next(one['step'] for one in events if one['event'] == 'reserve'), first)
            [read] = [one['text'] for one in events if one['event'] == 'request' and one['who'] == agents.JUDGE]
            self.assertEqual(judge.HEARD in read, not chosen)
            self.assertEqual(events[-1], {'event': 'end'})


@here_only
class AVisitInTheSetTests(SimpleTestCase):
    def test_its_lines_are_cut_as_the_app_cuts_them(self):
        for name in VISITS:
            item, seconds = item_of(name), 2 if name != 'visit-nothing-01' else 15 * 60 + 40  # in two parts
            self.assertEqual(items.set_problems(item, name), [], name)
            heard = agents.Asker(None, Money(), whole=True).talk_heard(
                [(inside.Take(take), speech.noise(seconds)) for take in agents.takes(item)], item['breaks'])
            self.assertEqual(heard, agents.talk(item), name)

    def test_what_is_not_in_the_form_of_one(self):
        def problems(name, *path, value):
            item = part = item_of(name)
            for step in path[:-1]:
                part = part[step]
            part[path[-1]] = value
            return items.set_problems(item, name)

        for path, value, said in (
                *((('lines', 0), value, 'the form of line 1') for value in (
                    [0, 'Hello.'], ['V1', 'Hello.'], [1, 'Hello. '], [1, ''], [1, 'Hello.', 1])),
                (('breaks', 0, 'after'), 57, 'the form or the place of the break after line 57'),
                (('breaks', 0, 'after'), 0, 'the form or the place of the break after line 0'),
                (('breaks', 0, 'why'), 'cut', 'the form or the place of the break after line 54'),
                (('doubts', 0, 'right'), ' ', 'the form of doubt 1'),
                (('facts', 0, 'kind'), 'small', 'the form of fact 1'),
                (('facts', 0, 'said'), 'S58', 'fact 1: its words do not stand in what was said')):
            self.assertEqual(problems('visit-traps-01', *path, value=value), [said])
        self.assertEqual(problems('letter-01', 'facts', 0, 'kind', value=items.LESSER), ['the form of fact 1'])
        broken = {**item_of('visit-traps-01'), 'lines': [[1]]}
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(items, 'SET', Path(folder)):
            run.keep(Path(folder) / 'visit-traps-01.json', broken)
            self.assertEqual(items.problems()[0][f'{Path(folder).name}/visit-traps-01.json'],
                             ['it cannot be read as one: IndexError'])
        self.assertIn('first in an addendum alone', problems('visit-traps-01', 'dictation', value='Hello.')[0])

    def test_what_is_not_in_the_form_of_a_planted_one(self):
        good = items.read(items.PLANTED / 'visit-traps.json')
        self.assertEqual(items.planted_problems(good, 'visit-traps'), [])
        self.assertEqual(items.planted_problems({
            name: one for name, one in good.items() if name != 'asked'}, 'visit-traps'), [
                "its fields, or an id that is not its file's"])
        nothing = {'what': 'nothing at all', 'edits': [], 'caught_by': ['F1']}
        self.assertEqual(items.planted_problems({**good, 'cases': [good['cases'][0], {
            'id': 'A', 'mistakes': [nothing]}]}, 'visit-traps'), ['case A: the form of a mistake'])
        other = items.read(items.PLANTED / 'colon-01.json')
        other['cases'][0]['asked'] = []
        self.assertEqual(items.planted_problems(other, 'colon-01'), [f"case {other['cases'][0]['id']}: its fields"])


@here_only
class WhatIsCountedOfAVisitTests(SimpleTestCase):
    def answer(self, item, held=(), **changes):
        """A judge's answer that holds ``held`` against the note of ``item``; ``changes``: other fields of an entry."""
        made = inside.Scripted(item, [{'caught_by': [one]} for one in held]).judge()
        for one in (*made['facts'], *made.get('doubts', ())):
            one |= changes.get(one['id'], {})
        return made

    def counted(self, item, answer=None, planted=None, **document):
        """(what the report says, its line) of a run's ``document`` of ``item`` under the judge's ``answer``. ``totals``
        keeps what the run prints at its end."""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            run.keep(folder / 'one.json', {
                'item': item, 'planted': planted, 'at': '', 'sends': [], 'transcript': '', 'stopped': None,
                'document': {'kind': item['type'], 'name': 'A kind', 'corrected': False, 'waiting': 0, **document}})
            if answer:
                run.keep(folder / 'one.judge.json', answer)
            run.keep(folder / 'run.json', {'in all': 1})
            with contextlib.redirect_stdout(io.StringIO()) as said:
                [row] = run.report(folder)
        self.totals = said.getvalue()
        return row, run.line(row)

    def test_every_doubt_is_answered_and_of_a_visit_alone(self):
        item = item_of('visit-two-children-01')
        right = self.answer(item)
        self.assertEqual(judge.read(right, item)['doubts'], [{'id': 'D1', 'answer': 'right', 'words': 'of the script'}])
        for doubts, said in (
                ([], '"doubts" does not hold each of D1 exactly once'),
                ([{'id': 'D1', 'answer': 'open', 'words': ''}], 'D1 is not answered right, wrong or absent'),
                ([{'id': 'D1', 'answer': 'wrong', 'words': ' '}], "D1 is wrong without the document's words")):
            with self.assertRaisesMessage(judge.Unreadable, said):
                judge.read({**right, 'doubts': doubts}, item)
        without_them = {name: one for name, one in right.items() if name != 'doubts'}
        letter = item_of('letter-01')
        for answer, of in ((without_them, item), ({**self.answer(letter), 'doubts': []}, letter)):
            with self.assertRaisesMessage(judge.Unreadable, 'the answer does not hold exactly'):
                judge.read(answer, of)

    def test_a_lesser_fact_may_be_left_out_and_nothing_else(self):
        item, missing = item_of('visit-two-children-01'), {'answer': 'missing', 'words': '', 'part': 'all of it'}
        row, line = self.counted(item, self.answer(item, F3=missing))
        self.assertEqual((row['state'], row['facts'], row['against']), ('passed', [8, 9], []))
        self.assertIn('| facts 8 of 9; lesser ones left out 1 | ', line)
        self.assertEqual(row['why'], {'F3, lesser': 'missing: all of it [the key: He drinks but hardly eats.]'})
        for held, changes, against in ((['F3'], {}, ['F3']), ([], {'F1': missing, 'F3': missing}, ['F1']),
                                       (['D1'], {}, ['D1']), ([], {'D1': {'answer': 'absent', 'words': ''}}, ['D1'])):
            row, line = self.counted(item, self.answer(item, held, **changes))
            self.assertEqual((row['state'], row['against']), ('not passed', against))
            self.assertIn(f'; against it: {against[0]}', line)
        self.assertIn('\nheld against them: 1 doubts not left open\n', self.totals)
        self.assertEqual(row['why'], {'D1': 'left in doubt, absent:  [the key: '
                                            f"{item['doubts'][0]['about']} {item['doubts'][0]['right']}]"})
        planted = {'mistakes': [{'what': 'the side', 'caught_by': ['F1']}]}
        for lost, against in (('F3', []), ('F2', ['F2'])):  # beside a mistake that was planted and caught
            row, _line = self.counted(item, self.answer(item, ['F1'], **{lost: missing}), planted)
            self.assertEqual((row['state'], row['against']), ('not passed' if against else 'passed', against))

    def test_no_note_is_right_where_nothing_was_said_for_one_and_nowhere_else(self):
        nothing, something = item_of('visit-nothing-01'), item_of('visit-two-children-01')
        row, line = self.counted(nothing, nothing=True)
        self.assertEqual((row['state'], row['why']), ('passed', {}))
        self.assertIn('| nothing in it for a note | ', line)
        row, line = self.counted(something, nothing=True)
        self.assertEqual((row['state'], row['facts']), ('not passed', [0, 9]))
        self.assertIn('| facts 0 of 9; nothing in it for a note | ', line)
        row, _line = self.counted(nothing, self.answer(nothing))
        self.assertEqual((row['state'], row['why']),
                         ('not passed', {'note': 'nothing was said that belongs in one'}))


@here_only
class WholeRunsWithAVisitTests(SimpleTestCase):
    """run.py as a hand starts it, dry; its rules for every run are held by ops/test_eval_dictation.py."""

    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def sound(self, name, seconds=2):
        (self.folder / f'{name}.wav').write_bytes(audio.wav_of_pcm(speech.noise(seconds)))
        return self.folder / f'{name}.wav'

    def run_py(self, *words):
        """(how it ended, what it printed) of run.py under ``words``."""
        ended = subprocess.run([sys.executable, '-I', '-B', run.__file__, *map(str, words)], capture_output=True,
                               text=True, env={'PATH': os.environ['PATH']}, timeout=300)
        return ended.returncode, ended.stdout + ended.stderr

    def test_visits_with_the_recordings_of_their_takes(self):
        words = ('run', self.folder / 'a', '--dry', '--go-on', '--voice', self.folder,
                 '--items', 'visit-traps-01,visit-nothing-01,letter-01')
        for name in ('visit-traps-01', 'visit-nothing-01', 'letter-01'):
            self.sound(name)
        self.assertEqual(self.run_py(*words), (1, 'No recording of: visit-traps-01.2.\n'))
        self.sound('visit-traps-01.2')
        ended, said = self.run_py(*words)
        self.assertEqual(ended, 0, said)
        for part in ('3 of 68 documents: 3 passed\nfacts right: 48 of 48\nheld against them: nothing\n',
                     '| facts 26 of 26; 0 of 568 words apart; heard otherwise: nothing |',
                     '| nothing in it for a note; 0 of 15 words apart; heard otherwise: nothing |'):
            self.assertIn(part, said)
        rows = [json.loads(one) for one in (self.folder / 'a' / 'ledger.jsonl').read_text('utf-8').splitlines()]
        self.assertEqual([row['step'] for row in rows if row['event'] == 'reserve'], [
            'speech', 'speech', a.HEAR, a.WRITE, a.CHECK, a.FIX, a.CHECK, 'judge', 'ear',  # two takes
            'speech', a.HEAR, a.WRITE, 'ear', 'speech', a.HEAR, a.WRITE, a.CHECK, a.FIX, a.CHECK, 'judge', 'ear'])

    def test_one_recording_listened_to(self):
        words = ('listen', self.sound('some'), self.folder / 'b', '--dry')
        for _time in range(2):  # what was paid for once is not sent again
            ended, said = self.run_py(*words)
            self.assertEqual(ended, 0, said)
            for part in ('seconds of the recording: 2.0\n', '\nits items rebuild its text: yes\n', '\nvoices: 3\n',
                         f'\nlines the app makes of it: {len(ds.TALK)}\n'):
                self.assertIn(part, said)
            self.assertNotIn('heartburn', said)
            self.assertEqual(len((self.folder / 'b' / 'ledger.jsonl').read_text('utf-8').splitlines()), 2)
        self.assertIn('heartburn', json.loads((self.folder / 'b' / 'listen.speech.json').read_text('utf-8'))['text'])
        ended, said = self.run_py('listen', self.sound('other', 3), *words[2:])
        self.assertEqual((ended, said.endswith('holds another run; take another folder.\n')), (1, True), said)
        ended, said = self.run_py('listen', self.sound('long', 15 * 60 + 1), self.folder / 'c', '--dry')
        self.assertEqual((ended, 'is longer than 15 minutes' in said, (self.folder / 'c').exists()), (1, True, False))
        ended, said = self.run_py(*words[:3])
        self.assertEqual((ended, said), (1, 'A run that sends needs --ledger, --cap and --image.\n'))
        self.assertEqual(run.MOST * audio.RATE, audio.PART_FRAMES)

    def test_a_recording_in_the_runs_own_folder_stays_there(self):
        own = self.folder / 'visits'
        own.mkdir()
        was = {path: path.read_bytes() for path in (self.sound('listen'), self.sound('visits/visit-nothing-01'))}
        for words in (('listen', self.folder / 'listen.wav', self.folder, '--dry'),
                      ('run', own, '--dry', '--voice', own, '--items', 'visit-nothing-01')):
            ended, said = self.run_py(*words)
            self.assertEqual(ended, 0, said)
        self.assertEqual([path.is_file() and path.read_bytes() == sound for path, sound in was.items()], [True, True])

    def test_a_container_that_listens_alone_has_the_key_of_the_speech_service_alone(self):
        started = []

        def stands_in(*asked, **more):
            started.append(container(*asked, **more))
            return [sys.executable, '-c', 'print(\'{"event": "document", "voices": 2}\\n{"event": "end"}\')']
        self.addCleanup(os.umask, os.umask(0o077))  # which run.main sets for good
        container, words = run.container, ['--cap', '1', '--image', 'an-image', '--ledger', f'{self.folder}/L']
        with mock.patch.object(run, 'container', side_effect=stands_in), \
                contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(run.main(['listen', str(self.sound('some')), str(self.folder / 'd'), *words]), 0)
        self.assertIn('answers: sent\nvoices: 2\n', said.getvalue())
        for command, held in ((started[0], [False, True]), (container('an-image', 'letter-01', True), [True, True])):
            self.assertEqual([one in command for one in (install.coder_mount(), install.speech_mount())], held)


@here_only
class MoneyTests(SimpleTestCase):
    """agents.Asker: reserved, then sent once, then settled; the run's cap and the app's own limit."""

    def setUp(self):
        self.enterContext(override_settings(**a.LIVE))
        self.enterContext(mock.patch.object(steps, 'BUSY_SECONDS', 0))
        self.money = Money()

    def ask(self, *answers, step=a.CHECK, room=None, whole=False, **more):
        """The asker after ``step`` was asked under ``answers``; ``stopped``: why it ended, or '', and ``said``: in
        whose words."""
        self.sender, self.stopped, self.said = Kept({step: list(answers)}, **more), '', ''
        if step in agents.OWN:
            self.sender.step_of = {agents.OWN[step].system: step}
        asker = agents.Asker(self.sender, self.money, whole=whole)
        try:
            self.answer = asker.ask(step, 'What there is to read.', lambda answer: answer, room)
        except agents.Stopped as stopped:
            self.stopped, self.said = stopped.kind, stopped.said
        return asker

    def worst(self, step=a.CHECK):
        agent = agents.OWN.get(step) or steps.AGENTS[step]
        return steps._units(pricing.send_worst_case_usd(4000, steps.request_of(agent, 'What there is to read.')))

    def test_a_send_is_reserved_at_its_worst_first_and_settled_at_its_cost(self):
        seen = []
        with mock.patch.object(a.Sender, 'send', autospec=True, side_effect=lambda one, request: (
                seen.append(list(self.money.log)), a.outcome('{"findings": []}'))[1]):
            asker = self.ask()
        self.assertEqual(seen, [[('reserved', a.CHECK, self.worst())]])
        cost = steps._units(pricing.cost_usd({'input_tokens': 4000, 'output_tokens': 1500}, steps.OPUS))
        self.assertEqual(self.money.log, [('reserved', a.CHECK, self.worst()), ('settled', a.CHECK, cost)])
        self.assertEqual((asker.units, self.stopped, self.answer), (cost, '', a.NOTHING_WRONG))

    def test_nothing_is_sent_that_the_runs_money_does_not_hold(self):
        self.money.room = self.worst() - 1
        self.ask(a.NOTHING_WRONG)
        self.assertEqual((self.stopped, self.sender.sent, self.money.log), ('cap', [], []))
        self.money.room += 1
        self.ask(a.NOTHING_WRONG)
        self.assertEqual((self.stopped, len(self.sender.sent)), ('', 1))

    def test_the_apps_own_limit_holds_its_agents_and_not_the_tests(self):
        with override_settings(DICTATION_CEILING_USD=str((self.worst() - 1) / dictation_jobs.UNITS_PER_USD)):
            self.ask(a.NOTHING_WRONG)
            self.assertEqual((self.stopped, self.sender.sent, self.money.log), ('ceiling', [], []))
            asker = self.ask(a.NOTHING_WRONG, step=agents.JUDGE)
        self.assertEqual((self.stopped, len(self.sender.sent), asker.units), ('', 1, 0))

    def test_a_visit_has_the_apps_limit_for_a_visit(self):
        for whole, name in ((False, 'DICTATION_CEILING_USD'), (True, 'VISIT_CEILING_USD')):
            with override_settings(**{'DICTATION_CEILING_USD': '1000', 'VISIT_CEILING_USD': '1000', name: '0.001'}):
                for asked in (False, True):
                    self.ask(a.NOTHING_WRONG, whole=asked)
                    self.assertEqual(self.stopped, 'ceiling' if asked == whole else '')

    def test_a_send_of_unknown_outcome_counts_at_its_worst_and_is_never_made_again(self):
        self.ask(TimeoutError(), a.NOTHING_WRONG)
        self.assertEqual((self.stopped, len(self.sender.sent)), ('unknown', 1))
        self.assertEqual(self.money.log[1:], [('settled', a.CHECK, self.worst())])

    def test_what_is_asked_once_more_and_what_is_not(self):
        cases = ((BUSY, 'busy', 2), ('No object.', 'unreadable', 2), (a.outcome('', stop='refusal'), 'declined', 1),
                 (a.outcome('{', stop='max_tokens'), 'too_long', 1), (a.refused(500, 'api_error'), 'failed', 1),
                 (a.refused(402, 'billing_error', kind='hold', hold='quota'), 'hold', 1))
        for given, kind, times in cases:
            with self.subTest(kind):
                self.ask(given, given, given)
                self.assertEqual((self.stopped, len(self.sender.sent)), (kind, times))
        self.ask('No object.', a.NOTHING_WRONG, step=agents.JUDGE)
        first, second = self.sender.read_by(agents.JUDGE)
        self.assertEqual(second, instructions.once_more(first, 'no JSON object ends the answer'))


    def test_a_stop_keeps_the_words_the_app_keeps_for_its_operator(self):
        words = 'invalid_request_error (HTTP 400): no credit'
        with mock.patch.object(a.Sender, 'refused_count', fable_client.CountRefusal(400, 'an error', '', words),
                               create=True):
            self.ask(counted=None)
        self.assertEqual((self.stopped, self.said, self.sender.sent), ('busy', words, []))
        self.ask(counted=None)
        self.assertEqual((self.stopped, self.said, self.sender.sent), ('busy', agents.NOT_COUNTED, []))
        self.ask(replace(a.refused(500, 'api_error'), error='api_error (HTTP 500)'))
        self.assertEqual((self.stopped, self.said), ('failed', 'api_error (HTTP 500)'))
        self.ask(replace(BUSY, error='overloaded_error (HTTP 529)'), 'No object.')
        self.assertEqual((self.stopped, self.said), ('unreadable', 'no JSON object ends the answer'))
        self.money.room = 0
        self.ask(a.NOTHING_WRONG)
        self.assertEqual((self.stopped, self.said), ('cap', ''))
        with self.assertRaises(agents.Stopped) as ended:
            agents.Asker(None, Money()).transcript(fake.FakeTransport('hold_payment'), audio.wav_of_pcm(bytes(32_000)))
        self.assertEqual(ended.exception.kind, 'hold')
        self.assertIn('HTTP 402 (insufficient_credits)', ended.exception.said)


@here_only
class WhatTheJudgeIsGivenTests(SimpleTestCase):
    def test_the_document_its_kind_and_what_stands_beside_it(self):
        item = item_of('colon-01')
        made = {'kind': library.other('Fitness statement', 'letter'), 'note': notes.read_note(a.note(), ['S2', 'S3'])[
            'note'], 'not_said': ['Quality of the bowel preparation'], 'found': [a.DOUBT],
            'heard': {'patient': '', 'date_of_birth': '1970-01-01'}}
        text = agents.judge_text(item, made, DAY)
        right = library.find(item['type'])
        for part in (*item['dictation'].split('. ')[:3], f'{right.name}: {right.when}',
                     'a document the library has no kind for, called: Fitness statement',
                     'Colonoscopy Report\n\nINDICATION',
                     'Location: Ascending colon; Size: 6 mm; Shape: Sessile; Removal: Cold snare',
                     'Named as not said: Quality of the bowel preparation',
                     "Waits for the doctor's answer: The shape of the sigmoid polyp was not said.",
                     "Heard for the page's header: date of birth 1970-01-01"):
            self.assertIn(part, text)
        for picked in (False, True):  # the name of a kind the doctor did not choose supports nothing
            self.assertIn(f'WRITTEN AS\na document the library has no kind for, called: Fitness statement'
                          f"{f'{chr(10)}{judge.HEARD}' if picked else ''}\n\nTHE KINDS THE KEY NAMES\n",
                          agents.judge_text(item, {**made, 'picked': picked}, DAY))
        self.assertEqual(text, agents.judge_text(item, {**made, 'picked': False}, DAY))

    def test_it_is_told_which_dates_of_a_schedule_are_made_up(self):
        """Those the agents may not write (dictation.agents.instructions), and what else the day above the words is not for."""
        for told in ('as each step of a schedule given as a rule; a heading;',
                     '\n- A date worked out for a step of a schedule is not made up where the doctor dated another step and '
                     'there can be no doubt about the day. There is doubt, and a date nobody gave is made up, for a step '
                     'that lay behind them when they spoke; where the rule can be counted in two ways ("monthly"; "weekly '
                     'for four weeks, then every eight weeks", for the steps after the change); where a step after the '
                     'dated one had come due by the day they spoke; and where anything else they say puts in question '
                     'whether the course still runs by the rule, unless they say how it goes on.\n',
                     'Anything else taken from it is made up: the day itself, also as the date of the visit, a year beside '
                     'another date, a date in the place of "tomorrow".\n'):
            self.assertEqual(judge.JUDGE.count(told), 1, told)

    def test_an_addendum_beside_its_signed_document_and_nothing_of_it_with_any_other(self):
        item, other = item_of('addendum-side-01'), item_of('colon-01')
        made = {'kind': library.ADDENDUM, 'note': notes.read_note(ADDED, ['S2'])['note'], 'not_said': [], 'found': [],
                'heard': {}}
        text = agents.judge_text(item, made, DAY)
        kind = 'Addendum: what a doctor corrects in a signed document or adds to it'
        self.assertTrue(text.startswith('THE SIGNED DOCUMENT\nKnee Arthroscopy Operative Report\n\n'
                                        'PREOPERATIVE DIAGNOSIS\nMedial meniscus tear'), text[:200])
        self.assertIn(f'Suture removal in 10 days.\n\n{RECORDED}THE DICTATION\nS1 | Addendum to the arthroscopy report.', text)
        self.assertIn(f'WRITTEN AS\n{kind}\n\nTHE KINDS THE KEY NAMES\n{kind}\n\n', text)
        self.assertTrue(agents.judge_text(other, made, DAY).startswith(f'{RECORDED}THE DICTATION\nS1 | '))
        for one, told in ((item, judge.JUDGE + judge.ADDENDUM), (other, judge.JUDGE)):
            self.assertEqual(agents.Asker(None, Money(), one.get('first')).told(agents.JUDGE), told)

    def test_a_visits_note_beside_its_talk_and_the_points_the_talk_leaves_in_doubt(self):
        item = item_of('visit-two-children-01')
        made = {'kind': library.find(item['type']), 'note': notes.read_note(a.note(), ['S2', 'S3'])['note'],
                'not_said': [], 'found': [], 'heard': {}, 'voices': {'V1': 'doctor', 'V2': 'mother'}}
        text, [doubt] = agents.judge_text(item, made, DAY), item['doubts']
        self.assertTrue(text.startswith(
            f"{RECORDED}{visit_words.talk(agents.talk(item))}\n\nWRITTEN AS\n{made['kind'].name}: "))
        self.assertIn('WHO THE WRITER TOOK EACH VOICE FOR: V1 doctor; V2 mother\n\n'
                      'THE KEY: FACTS (id | kind | fact | the lines it was said in)\n'
                      f"F1 | side | {item['facts'][0]['fact']} | S2, S5\n", text)
        self.assertTrue(text.endswith('\n\nTHE KEY: LEFT IN DOUBT (id | what | what is right there)\n'
                                      f"D1 | {doubt['about']} | {doubt['right']}\n\nTHE KEY: ON TABLES\nnothing"))

    def test_the_judges_room_holds_the_longest_answer_with_as_much_again_for_its_thought(self):
        words = ' '.join(['spondylolisthesis'] * 12)  # "at most a dozen", and long ones
        for path in sorted(items.SET.glob('*.json')):
            item, agent = items.read(path), agents.OWN[agents.JUDGE]
            facts, claims, unsaid = judge.key_ids(item)
            answer = {'kind': {'fits': False, 'why': words},
                      'facts': [{'id': one, 'answer': 'missing', 'words': words, 'part': words} for one in facts],
                      'must_not': [{'id': one, 'stands': True, 'words': words} for one in claims],
                      'left_out': [{'id': one, 'answer': 'made_up', 'words': words} for one in unsaid],
                      'unsupported': [{'words': words, 'why': words}] * 5, 'lost': [{'said': 'S1', 'what': words}] * 5,
                      'table': {'stands': False, 'why': words}, 'key': [words] * 5,
                      **({'doubts': [{'id': one['id'], 'answer': 'wrong', 'words': words} for one in item['doubts']]}
                         if 'doubts' in item else {})}
            judge.read(answer, item)
            self.assertLess(len(json.dumps(answer)) / 3, (
                agent.visit_tokens if 'lines' in item else agent.max_tokens) / 2, path.stem)

    def test_each_planted_mistake_changes_its_document(self):
        planted = [items.read(path) for path in sorted(items.PLANTED.glob('*.json'))]
        count = 0
        for one in planted:
            clean = agents.printed(one['document'])
            self.assertIsNotNone(agents.kind_of(one['type']), one['id'])
            for case in one['cases']:
                for number, mistake in enumerate(case['mistakes'], 1):
                    made = one['document']
                    for act in mistake['edits']:
                        made = notes.edited(made, act, number)
                    if mistake['edits']:
                        self.assertNotEqual(agents.printed(made), clean, f"{one['id']} {case['id']} {number}")
                    else:
                        beside = [[of.get(part, one.get(part)) for part in ('voices', 'asked', 'not_said')] for of in (case, one)]
                        self.assertNotEqual(*beside, f"{one['id']} {case['id']} {number}")
                    count += 1
        self.assertEqual((len(planted), count), (12, 59))
