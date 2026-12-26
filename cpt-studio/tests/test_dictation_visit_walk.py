"""A whole visit in a real browser against the real server, doctor and patient together: recorded, written down, its note read,
corrected and signed, and what may go wrong while a patient sits there (tests/frontend/dictation_visit_browser.cjs holds the
scenarios, one for each test here; tests.test_dictation_walk holds the harness and says how the test is started).

Real here: the page and its recording from a microphone, the upload of its pieces, the server, the dictation loop's jobs, the
signature, the files and the hand-off to coding. Stood in for: the speech service, which answers for each part it is really
sent (Room), and the agents (tests.dictation_agent_support). Nothing is sent anywhere; synthetic data only.
"""
from __future__ import annotations

import re
import wave
from unittest import mock

from dictation import models as dm
from dictation import visit, worker
from dictation.speech import client as speech_client
from dictation.speech import contract, fake
from studio import read_audit
from studio import jobs as house_jobs
from studio import models as house
from tests import dictation_agent_support as agents
from tests import dictation_support as ds
from tests import test_dictation_walk as walk

TAKES = ds.TALK[:12], ds.TALK[12:]  # what is said in the two takes of the visit that is walked the whole way
# the voices of the second take are numbered on, as nobody can say that they are the same people's: only the note tells who
VOICES = {'V1': 'doctor', 'V2': 'patient', 'V3': "patient's daughter", 'V4': 'doctor', 'V5': "patient's daughter",
          'V6': 'patient'}
LINE = 'Heartburn much better on omeprazole: twice this month.'
HEADER = {'date_of_birth': '1970-01-01', 'place_of_service': 'Synthetic Clinic', 'insurance': 'commercial'}
# what the page says of a dictation and must never say of a visit: nobody holds a button, and the words are not the doctor's
A_DICTATIONS = re.compile(r'\b(?:hold(?:s|ing)?|your words|you said|dictated|fifteen minutes|write it yourself)\b', re.I)


def visit_note(dose='20 mg'):
    """The note of ds.TALK recorded in two takes, the medication's ``dose`` as given."""
    made = {**agents.VISIT_NOTE, 'voices': VOICES}
    sections = [{**one, 'rows': [{**row, 'cells': [row['cells'][0], dose, *row['cells'][2:]]} for row in one['rows']]}
                if one.get('rows') else one for one in made['sections']]
    return {**made, 'sections': sections}


WRONG_DOSE = {**agents.WRONG_SIZE, 'line': 'N4', 'said': ['S10', 'S17'], 'note': 'The dose was said to be 20 mg; the row says 40 mg.',
              'fix': ['Omeprazole', '20 mg', 'Before breakfast', 'Evening dose stopped today']}
DOUBT = {**agents.DOUBT, 'line': 'N9', 'said': ['S18', 'S19'], 'note': 'Whether an endoscopy may be needed later was not said.'}


class Room(fake.FakeTransport):
    """The speech service of a visit. It is asked part by part, and answers for each part the server really sends with the next
    of ``talks``, spread over that part's own sound; its voices are numbered anew in every part, as the real one does. The same
    part sent again is answered the same. A talk of None is an answer that cannot be read."""

    def __init__(self, *talks):
        super().__init__()
        self.talks, self.heard = list(talks), {}

    def answer(self, request):
        if request.sha256 not in self.heard:
            self.heard[request.sha256] = self.talks.pop(0)
        said = self.heard[request.sha256]
        if said is None:
            return contract.Answer(status=200, body=b'{"text": 5}', request_id='room', latency_ms=1.0)
        words, numbers = [(word, voice) for voice, line in said for word in line.split()], {}
        each = (self._duration_ms(request) - 400) // max(1, len(words))
        self.script = fake.Script(
            name='room', text=' '.join(word for word, _ in words), voices=tuple(
                numbers.setdefault(voice, len(numbers)) for _, voice in words),
            words=tuple((word, 200 + at * each, 200 + at * each + each * 4 // 5, -0.05) for at, (word, _) in enumerate(words)))
        return super().answer(request)


class VisitWalkTests(walk.LiveDictation):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with wave.open(str(cls.root / 'voice.wav')) as once, wave.open(str(cls.root / 'visit.wav'), 'wb') as longer:
            longer.setparams(once.getparams())
            longer.writeframes(once.readframes(once.getnframes()) * 4)  # three minutes for Chromium's microphone

    def setUp(self):
        self.user, self.membership = ds.member(ds.practice(), name_to_print=walk.NAME)
        house_jobs.beat(name=worker.LOOP_BEAT)  # the page reads from it that the service is working

    # --- what the browser asks of the server besides ---------------------------------------------------------------------
    def answer(self, question):
        return getattr(self, f"ask_{question['ask']}")(**{name: value for name, value in question.items() if name != 'ask'})

    def ask_step(self):
        """The dictation loop's next job, run to its end."""
        job = worker.claim_next()
        worker.run_job(job)
        job.refresh_from_db()
        house_jobs.beat(name=worker.LOOP_BEAT)
        return {'kind': job.kind, 'state': job.state}

    # --- the drive -------------------------------------------------------------------------------------------------------
    def walk(self, scenario, user=None, *, talks=(), answers=None, **given) -> dict:
        """What the scenario showed; its screens are looked at here, whatever else a test makes of it."""
        self.room = Room(*talks)
        with mock.patch.object(speech_client, 'engine', return_value=self.room), agents.answering(answers or {}) as self.agents:
            shown = self.drive('dictation_visit_browser.cjs', user or self.user, scenario=scenario, wav=str(self.root / 'visit.wav'),
                               talk=[said for _, said in ds.TALK], **given)
        self.screens = {name.partition(':')[2]: shown.pop(name) for name in list(shown) if name.startswith('screen:')}
        self.assertEqual({name: screen['wide'] for name, screen in self.screens.items() if any(screen['wide'].values())}, {},
                         'every screen fits a phone and a desktop')
        self.assertEqual({name: found for name, screen in self.screens.items() if (found := A_DICTATIONS.findall(screen['text']))},
                         {}, 'no screen of a visit says what is true of a dictation alone')
        told = shown.pop('told')
        self.assertEqual(told['talk'], [], 'the talk is in no answer the page asks for every few seconds')
        self.assertGreater(told['answers'], 0)
        return shown

    def pieces(self, made):
        """The visit's stored pieces: numbered 1 to n, none of them twice."""
        rows = list(made.segments.order_by('index'))
        self.assertEqual([row.index for row in rows], list(range(1, len(rows) + 1)))
        self.assertEqual(len({row.sha256 for row in rows}), len(rows), 'no piece is stored twice')
        return rows

    # --- the scenarios ---------------------------------------------------------------------------------------------------
    def test_a_visit_is_recorded_in_two_takes_written_down_read_corrected_and_signed(self):
        user, _ = ds.member(self.membership.workspace)  # no name to print yet: the start screen asks for it
        dose = visit_note('40 mg')
        shown = self.walk('whole', user, talks=TAKES, name=walk.NAME, line=LINE, header=HEADER, answers={
            agents.HEAR: [agents.heard(ds.VISIT_KIND.id)], agents.WRITE: [dose], agents.FIX: [dose],
            agents.CHECK: [{'findings': [WRONG_DOSE]}, {'findings': [WRONG_DOSE, DOUBT]}]})
        made = dm.Dictation.objects.get()
        self.assertEqual({request['status'] for request in shown['requests']}, {200, 201})

        # nothing is asked of the microphone or the server before the doctor has said who signs and that everybody agreed
        start = shown['start']
        self.assertEqual((start['title'], start['say'], start['agreed']), ('Record a visit', [visit.SAY_FIRST], False))
        self.assertEqual(start['kind'], 'Kind of document: Automatic (heard from what is said)')
        self.assertEqual(start['refused'], ['Save your name as it prints on your notes first.',
                                            'Confirm that everyone in the room knows about the recording and said yes.'])
        self.assertEqual((start['asked'], start['started']), (0, 0))

        # it records, and says so; in the pause the microphone is let go
        take, pause, again = shown['take'], shown['pause'], shown['again']
        self.assertEqual((take['title'].split(' - ')[0], take['at']), ('Recording', f'#d/{made.pk}'))
        self.assertGreater(take['level'][1] - take['level'][0], 5, 'the level moves')
        self.assertEqual((take['asked'], take['live'], take['pieces']), (1, 1, 2), 'two pieces went up by themselves')
        self.assertRegex(pause['title'], r'(?i)^(paused - )?not recording - ', 'the tab says it too')
        self.assertEqual((pause['asked'], pause['live']), (1, 0))
        self.assertEqual((again['asked'], again['live']), (2, 1))

        # what the server holds of it
        rows = self.pieces(made)
        self.assertEqual([row.presses for row in rows], ['0', '', '', '0'], 'two takes')
        self.assertEqual([row.gap for row in rows[:3]], ['', '', ''])
        why, _, seconds = rows[3].gap.partition(':')
        self.assertEqual(why, 'paused')
        self.assertAlmostEqual(int(seconds), again['paused'], delta=2)
        self.assertEqual((made.recorded_as, made.agreed_words, made.agreed_at), (dm.Dictation.VISIT, visit.AGREED, made.attested_at))
        version = made.transcripts.get()
        self.assertEqual(visit.breaks(version), [{'after': 12, 'why': 'paused', 'seconds': int(seconds),
                                                  'at_ms': sum(row.size for row in rows[:3]) // 32}])
        self.assertEqual([one['text'] for one in visit.words_of(made)[1]], [said for _, said in ds.TALK])

        # written, checked, corrected, checked again; then read by the doctor
        checking = 'Checking it against what was said'
        self.assertEqual(shown['steps'], ['Writing down what was said', 'Working out what kind of document this is',
                                          'Writing the note', checking, 'Correcting it', checking])
        review = shown['review']
        self.assertEqual((review['kind'], review['title']), (ds.VISIT_KIND.name, agents.VISIT_NOTE['title']))
        self.assertEqual(review['findings'], [WRONG_DOSE['note'], DOUBT['note']])
        self.assertIn('AI wrote this and checked it against the recording. Both can miss things: read every line before you sign.',
                      review['asides'])
        self.assertEqual(review['notices'], [], 'a pause is not named over the note')

        # what each line rests on, in the voices as the note names them; its sound; its place in the conversation
        said = shown['said']
        lines = {f'S{number}': line for number, (_, line) in enumerate(ds.TALK, 1)}
        who = {one['label']: VOICES[f"V{one['voice']}"] for one in visit.words_of(made)[1]}
        voice = {one['label']: one['voice'] for one in visit.words_of(made)[1]}
        rests = [line['from'] for section in agents.VISIT_NOTE['sections'] for line in [*section.get('rows', ()), *section['lines']]]
        self.assertEqual([labels.split() for labels, _ in said['under']], rests)
        self.assertEqual([[line.partition(' Play ')[0] for line in quoted] for _, quoted in said['under']],
                         [[f'voice {voice[label]} ({who[label]}): {lines[label]}' for label in labels] for labels in rests])
        [[length, sound]] = said['played']
        one = next(one for one in visit.words_of(made)[1] if one['label'] == said['from'])
        self.assertTrue(sound and one['end_ms'] - one['start_ms'] <= length < one['end_ms'] - one['start_ms'] + 1500, said['played'])
        self.assertEqual((said['from'], said['back'], said['inView']), ('S2', 'S2', True))
        self.assertEqual(len(said['lines']), len(ds.TALK) + 1)
        self.assertRegex(said['lines'][12], r'^Paused for \d+ seconds?$')

        # answered, changed, the header filled, signed
        self.assertEqual(shown['checked']['open'], [])
        signature = dm.NoteSignature.objects.get(dictation=made)
        self.assertIn(LINE, signature.text)
        self.assertNotIn('40 mg', signature.text)
        self.assertEqual(shown['signed']['files'], {file.download_name: file.sha256 for file in signature.files.all()})
        self.assertEqual(len(shown['signed']['files']), 2)
        coded = made.link.revision
        self.assertEqual((shown['signed']['coded'], shown['signed']['talk']), (f'/#doc/{coded.encounter_id}', False))
        for given in (signature.text, coded.pasted_text):
            self.assertEqual([line for line in lines.values() if line in given], [], 'nothing of the talk goes to coding')

        # each fetch of the words is recorded; the next visit starts with an empty form
        fetched = [request for request in shown['requests'] if request['path'].endswith('/words')]
        kept = house.AccessRecord.objects.filter(view=read_audit.DICTATION_DETAIL, filters__words=True)
        self.assertEqual((len(fetched), kept.count()), (1, 1))
        self.assertEqual(shown['next'], {'agreed': False, 'patient': ''})
