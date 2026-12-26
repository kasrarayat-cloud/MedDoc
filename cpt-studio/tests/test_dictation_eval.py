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
import sys
from dataclasses import replace
from pathlib import Path
from unittest import mock, skipUnless

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings

from dictation import access, compose, library
from dictation import jobs as dictation_jobs
from dictation import models as dm
from dictation.agents import instructions, steps
from dictation.agents import note as notes
from dictation.render import note_text
from dictation.speech import audio, fake
from studio.fable import client as fable_client
from studio.fable import pricing
from tests import dictation_agent_support as a
from tests import dictation_support as ds
from tests.test_dictation_addendum import ADDED, PATHOLOGY, AddendumCase
from tests.test_dictation_addendum import SAID as SAID_LATER
from tests.test_dictation_api import machine_transcript
from tests.test_dictation_by_hand import spoken
from tests.test_dictation_worker import WorkerCase

OPS = (Path(settings.BASE_DIR) / 'ops').is_dir()
if OPS:
    from ops.eval_dictation import agents, inside, items, judge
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
    def same(self, dictation, answers, said, *, chosen='', counts=(), first=None):
        """The steps the app's own job loop sent for ``dictation``, the words ``said``, under ``answers``, once the
        accuracy test's road is seen to make the same requests and the same document of them. ``first``: the answer
        whose signed document it is an addendum to. ``rooms`` keeps the tokens each might use."""
        with mock.patch.object(a, 'Sender', Kept), a.answering(answers, counted=list(counts) or 4000) as app:
            a.loop()
        dictation.refresh_from_db()
        self.assertEqual(dictation.state, dm.Dictation.REVIEW)
        here = Kept(answers, counted=list(counts) or 4000)
        with override_settings(**a.LIVE), mock.patch.object(steps, 'BUSY_SECONDS', 0):
            made = agents.write(agents.Asker(here, Money(), first), access.specialties(dictation.workspace), list(said),
                                chosen)
        self.assertEqual([one[:2] for one in here.kept], [one[:2] for one in app.kept])
        for (what, step, mine), (_what, _step, the_apps) in zip(here.kept, app.kept):
            self.assertEqual(mine, the_apps, f'{what} {step}')
        current = compose.read(dictation, compose.live_draft(dictation))
        self.assertEqual({key: made[key] for key in ('kind', 'note', 'not_said', 'heard', 'found')},
                         {'kind': current.kind, 'note': current.note, 'not_said': current.not_said,
                          'heard': current.heard, 'found': current.waiting()})
        _identity, page = note_text.shown(compose.composition(current, 'Dr Reviewer Synthetic'))
        self.assertEqual(agents.printed(made['note']), [page[0], *page[page.index(''):-1]])  # all but the typed header
        sent = [(step, json.loads(data)) for what, step, data in app.kept if what == 'sent']
        self.rooms = {step: request['max_tokens'] for step, request in sent}
        self.assertEqual(made['corrected'], a.FIX in self.rooms)
        return [step for step, _request in sent]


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
        self.assertEqual(len(names), 4)
        for name in names:
            with self.subTest(name):
                item = item_of(name)
                self.assertEqual(self.both(
                    {a.WRITE: [note_of(item)], a.CHECK: [a.NOTHING_WRONG]}, said=agents.sentences(item['dictation']),
                    first={**item['first'], 'not_said': [], 'heard': a.NOTE['heard']}), [a.WRITE, a.CHECK])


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
class OneDocumentTests(SimpleTestCase):
    """inside.py, what runs in the container, under scripted answers."""

    def said(self, **changes):
        """(the events it writes, the words the agents were given) for the job of letter-01 with ``changes``."""
        job = {'item': item_of('letter-01'), 'planted': None, 'dry': True, 'by_hand': True, 'chosen': False,
               'recording': '', **changes}
        with mock.patch.object(agents, 'write', wraps=agents.write) as write, \
                mock.patch.object(sys, 'stdin', io.StringIO(json.dumps(job) + '\n' + 'go\n' * 9)), \
                contextlib.redirect_stdout(io.StringIO()) as written:
            inside.main()
        return [json.loads(row) for row in written.getvalue().splitlines()], write.call_args.args[2]

    def test_the_agents_get_what_the_engine_heard_and_the_judge_what_was_spoken(self):
        item, heard = item_of('letter-01'), fake.script_from_text('A letter. The engine heard this.')
        with mock.patch.object(fake, 'script_from_text', return_value=heard):
            events, words = self.said(recording=base64.b64encode(bytes(32_000)).decode())
        self.assertEqual(words, ['A letter.', 'The engine heard this.'])
        asked = {one['who']: one['text'] for one in events if one['event'] == 'request'}
        self.assertIn(f"THE WORDS AS SPOKEN\n{item['dictation']}\n\nTHE TRANSCRIPT\n{heard.text}", asked['ear'])
        self.assertIn(f"THE DICTATION\nS1 | {agents.sentences(item['dictation'])[0]}", asked['judge'])
        self.assertNotIn('The engine heard this.', asked['judge'])

    def test_the_judge_of_an_addendum_is_told_so_and_a_run_is_bound_to_that_too(self):
        item, told = item_of('addendum-side-01'), []

        class Told(inside.Scripted):
            def send(self, request):
                told.append(request.params['system'])
                return super().send(request)

        agents.Asker(Told(item, []), Money(), item['first']).ask(
            agents.JUDGE, 'The document.', lambda answer: judge.read(answer, item))
        self.assertEqual(told, [judge.JUDGE + judge.ADDENDUM])
        was, bound = agents.about()['agents'], []
        for each in (steps.AGENTS, agents.OWN):
            for step, agent in list(each.items()):
                with mock.patch.dict(each, {step: replace(agent, addendum='Another paragraph.')}):
                    now = agents.about()['agents']
                bound += [(step, one) for one in now if now[one] != was[one]]
        self.assertEqual(bound, [(step, step) for step in was])

    def test_a_kind_the_doctor_chose_is_not_heard(self):
        for chosen, first in ((False, a.HEAR), (True, a.WRITE)):
            events, words = self.said(chosen=chosen)
            self.assertEqual(words, agents.sentences(item_of('letter-01')['dictation']))
            self.assertEqual(next(one['step'] for one in events if one['event'] == 'reserve'), first)
            [read] = [one['text'] for one in events if one['event'] == 'request' and one['who'] == agents.JUDGE]
            self.assertEqual(judge.HEARD in read, not chosen)
            self.assertEqual(events[-1], {'event': 'end'})


@here_only
class MoneyTests(SimpleTestCase):
    """agents.Asker: reserved, then sent once, then settled; the run's cap and the app's own limit."""

    def setUp(self):
        self.enterContext(override_settings(**a.LIVE))
        self.enterContext(mock.patch.object(steps, 'BUSY_SECONDS', 0))
        self.money = Money()

    def ask(self, *answers, step=a.CHECK, room=None, **more):
        """The asker after ``step`` was asked under ``answers``; ``stopped``: why it ended, or '', and ``said``: in
        whose words."""
        self.sender, self.stopped, self.said = Kept({step: list(answers)}, **more), '', ''
        if step in agents.OWN:
            self.sender.step_of = {agents.OWN[step].system: step}
        asker = agents.Asker(self.sender, self.money)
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
        text = agents.judge_text(item, made)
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
                          agents.judge_text(item, {**made, 'picked': picked}))
        self.assertEqual(text, agents.judge_text(item, {**made, 'picked': False}))

    def test_an_addendum_beside_its_signed_document_and_nothing_of_it_with_any_other(self):
        item, other = item_of('addendum-side-01'), item_of('colon-01')
        made = {'kind': library.ADDENDUM, 'note': notes.read_note(ADDED, ['S2'])['note'], 'not_said': [], 'found': [],
                'heard': {}}
        text = agents.judge_text(item, made)
        kind = 'Addendum: what a doctor corrects in a signed document or adds to it'
        self.assertTrue(text.startswith('THE SIGNED DOCUMENT\nKnee Arthroscopy Operative Report\n\n'
                                        'PREOPERATIVE DIAGNOSIS\nMedial meniscus tear'), text[:200])
        self.assertIn('Suture removal in 10 days.\n\nTHE DICTATION\nS1 | Addendum to the arthroscopy report.', text)
        self.assertIn(f'WRITTEN AS\n{kind}\n\nTHE KINDS THE KEY NAMES\n{kind}\n\n', text)
        self.assertTrue(agents.judge_text(other, made).startswith('THE DICTATION\nS1 | '))
        for one, told in ((item, judge.JUDGE + judge.ADDENDUM), (other, judge.JUDGE)):
            self.assertEqual(agents.Asker(None, Money(), one.get('first')).told(agents.JUDGE), told)

    def test_the_judges_room_holds_the_longest_answer_with_as_much_again_for_its_thought(self):
        words = ' '.join(['spondylolisthesis'] * 12)  # "at most a dozen", and long ones
        for path in sorted(items.SET.glob('*.json')):
            facts, claims, unsaid = judge.key_ids(items.read(path))
            answer = {'kind': {'fits': False, 'why': words},
                      'facts': [{'id': one, 'answer': 'missing', 'words': words, 'part': words} for one in facts],
                      'must_not': [{'id': one, 'stands': True, 'words': words} for one in claims],
                      'left_out': [{'id': one, 'answer': 'made_up', 'words': words} for one in unsaid],
                      'unsupported': [{'words': words, 'why': words}] * 5, 'lost': [{'said': 'S1', 'what': words}] * 5,
                      'table': {'stands': False, 'why': words}, 'key': [words] * 5}
            judge.read(answer, items.read(path))
            self.assertLess(len(json.dumps(answer)) / 3, agents.OWN[agents.JUDGE].max_tokens / 2, path.stem)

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
                    self.assertNotEqual(agents.printed(made), clean, f"{one['id']} {case['id']} {number}")
                    count += 1
        self.assertEqual((len(planted), count), (9, 42))
