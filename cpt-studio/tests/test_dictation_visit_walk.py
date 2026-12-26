"""A whole visit, doctor and patient together, in a real browser against the real server: recorded, written down, its
note read, corrected and signed, and what may go wrong while a patient sits there. The scenarios, one for each test
here, stand in tests/frontend/dictation_visit_browser.cjs; tests.test_dictation_walk holds the harness and says how it
is started.

Real here: the page and its recording from a microphone, the upload of its pieces, the server, the dictation loop's
jobs, the signature, the files and the hand-off to coding. Stood in for: the speech service, which answers for each part
it is really sent (Room), and the agents (tests.dictation_agent_support). Nothing is sent anywhere; synthetic data only.
"""
from __future__ import annotations

import os
import re
import time
import wave
from datetime import timedelta
from unittest import mock

from django.conf import settings
from django.contrib.sessions.models import Session
from django.db.models import F

from dictation import models as dm
from dictation import audio_store, jobs, visit, worker
from dictation.speech import audio, contract, fake
from dictation.speech import client as speech_client
from studio import jobs as house_jobs
from studio import models as house
from studio import read_audit, request_meta
from studio.session_store import SessionStore
from tests import dictation_agent_support as agents
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests import test_dictation_walk as walk

TAKES = ds.TALK[:12], ds.TALK[12:]  # what is said in the two takes of the visit that is walked the whole way
# the voices of the second take are numbered on, for nobody can say that they are the same people's: the note names them
VOICES = {'V1': 'doctor', 'V2': 'patient', 'V3': "patient's daughter", 'V4': 'doctor', 'V5': "patient's daughter",
          'V6': 'patient'}
LINE = 'Heartburn much better on omeprazole: twice this month.'
HEADER = {'date_of_birth': '1970-01-01', 'place_of_service': 'Synthetic Clinic', 'insurance': 'commercial'}
SIGN_IN = 'Sign in again in another tab, then come back to this one: the last minute is sent from here.'
# over a visit of which one whole piece was sent, on a page that has recorded nothing of it
SENT = r'^What was sent of this visit ends at 0:15 \(\S.+\)\. What was said after that is not in it\.'
# true of a dictation, never of a visit: nobody holds a button there, and the words are not the doctor's alone
A_DICTATIONS = re.compile(r'(?i)\b(?:(?<!what this page still )hold(?:s|ing)?|your words|you said|dictated|'
                          r'fifteen minutes|write it yourself)\b')


def visit_note(dose='20 mg'):
    """The note of ds.TALK recorded in two takes, the medication's ``dose`` as given."""
    made = {**agents.VISIT_NOTE, 'voices': VOICES}
    sections = [{**one, 'rows': [{**row, 'cells': [row['cells'][0], dose, *row['cells'][2:]]} for row in one['rows']]}
                if one.get('rows') else one for one in made['sections']]
    return {**made, 'sections': sections}


WRONG_DOSE = {**agents.WRONG_SIZE, 'line': 'N4', 'said': ['S9', 'S10', 'S17'],
              'note': 'The dose was said to be 20 mg; the row says 40 mg.',
              'fix': ['Omeprazole', '20 mg', 'Before breakfast', 'Evening dose stopped today']}
NOT_THERE = {'kind': 'missing', 'line': '', 'said': ['S9', 'S10'], 'do': 'add', 'section': 'T1', 'after': 'N3',
             'note': 'How much was taken until today was said; it is not in the note.',
             'fix': 'Took omeprazole 20 mg in the morning and 20 mg at night until today.'}
DOUBT = {**agents.DOUBT, 'line': 'N9', 'said': ['S18', 'S19'],
         'note': 'Whether an endoscopy may be needed later was not said.'}
NO_NOTE = {**agents.VISIT_NOTE, 'title': '', 'sections': [], 'not_said': []}  # nothing in the talk belongs in a note
KIND = [agents.heard(ds.VISIT_KIND.id)]
ALL_RIGHT = {agents.HEAR: KIND, agents.WRITE: [visit_note()], agents.CHECK: [agents.NOTHING_WRONG]}


def seconds_on(clock):
    """The page's clock ('1:05 of 60:00') in seconds."""
    minutes, _, rest = clock.partition(' ')[0].partition(':')
    return int(minutes) * 60 + int(rest)


def quoted(line):
    """A line of the talk as it stands under a line of the note, its voice named as the note names it."""
    return f"voice {line['voice']} ({VOICES['V%s' % line['voice']]}): {line['text']}"


class Room(fake.FakeTransport):
    """The speech service of a visit. It is asked part by part, and answers for each part the server really sends with
    the next of ``talks``, spread over that part's own sound; its voices are numbered anew in every part, as the real
    one's are. The same part sent again is answered the same. A talk of None is an answer that cannot be read."""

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
            name='room', text=' '.join(word for word, _ in words),
            voices=tuple(numbers.setdefault(voice, len(numbers)) for _, voice in words),
            words=tuple((word, 200 + at * each, 200 + at * each + each * 4 // 5, -0.05)
                        for at, (word, _) in enumerate(words)))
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

    # --- what the browser asks of the server besides ----------------------------------------------------------------
    def answer(self, question):
        return getattr(self, f"ask_{question.pop('ask')}")(**question)

    def ask_step(self):
        """The dictation loop's next job, run to its end."""
        job = worker.claim_next()
        worker.run_job(job)
        job.refresh_from_db()
        house_jobs.beat(name=worker.LOOP_BEAT)
        return {'kind': job.kind, 'state': job.state}

    def ask_earlier(self, seconds):
        """The pieces stored so far came this much earlier: the page was gone for so long."""
        return {'pieces': dm.AudioSegment.objects.update(created_at=F('created_at') - timedelta(seconds=seconds))}

    def ask_visit(self):
        """A visit whose talk has just been written down: the loop's next job writes its note."""
        return {'id': str(agents.talked(self.membership).pk)}

    def ask_hold(self):
        house.LegalHold.objects.create(workspace_id=self.membership.workspace_id, on=True, by='Synthetic Operator',
                                       reason_sha256='0' * 64)
        return {}

    def ask_sign_in(self, by, left):
        """By the server's clock the sign-in has so many seconds left, below 0 none: nobody did anything for that long,
        or its longest time is that near."""
        key, most = {'idle': (request_meta.SESSION_LAST_ACTIVE, settings.SESSION_IDLE_MEMBER_SECONDS),
                     'longest': (request_meta.SESSION_AUTH_AT, settings.SESSION_MAX_MEMBER_SECONDS)}[by]
        rows = list(Session.objects.all())
        for row in rows:
            session = SessionStore(row.session_key)
            session[key] = int(time.time()) - most + left
            session.save()
        return {}

    # --- the drive --------------------------------------------------------------------------------------------------
    def walk(self, scenario, user=None, *, talks=(), answers=None, **given) -> dict:
        """What the scenario showed; its screens are looked at here, whatever else a test makes of it."""
        with (mock.patch.object(speech_client, 'engine', return_value=Room(*talks)), agents.answering(answers or {})):
            shown = self.drive('dictation_visit_browser.cjs', user or self.user, scenario=scenario,
                               wav=str(self.root / 'visit.wav'), talk=[said for _, said in ds.TALK], **given)
        self.screens = {name.partition(':')[2]: shown.pop(name) for name in list(shown) if name.startswith('screen:')}
        wide = {name: screen['wide'] for name, screen in self.screens.items() if any(screen['wide'].values())}
        self.assertEqual(wide, {}, 'every screen fits a phone and a desktop')
        words = {name: A_DICTATIONS.findall(screen['text']) for name, screen in self.screens.items()}
        self.assertEqual({name: found for name, found in words.items() if found}, {}, 'words of a dictation alone')
        with self.subTest('no link leaves the page while a visit needs it, and one does otherwise'):
            self.assertEqual([name for name, one in self.screens.items() if one['leaves'] == one['needed']], [])
        told = shown.pop('told')
        self.assertEqual(told['talk'], [], 'the talk is in no answer the page asks for every few seconds')
        self.assertGreater(told['answers'], 0)
        return shown

    def pieces(self, made):
        """The visit's stored pieces: numbered 1 to n in the order in which they came, none of them twice."""
        rows = list(made.segments.order_by('created_at', 'pk'))
        self.assertEqual([row.index for row in rows], list(range(1, len(rows) + 1)))
        self.assertEqual(len({row.sha256 for row in rows}), len(rows), 'no piece is stored twice')
        return rows

    def lost(self, row) -> int:
        """The seconds of which the page said with this piece that they were lost before it."""
        self.assertRegex(row.gap, r'^lost:\d+$')
        return int(row.gap.partition(':')[2])

    def assertRecorded(self, rows, stood, seconds):
        """The pieces hold all that the page had recorded as it ``stood``: by its clock, and by the wall's."""
        held = sum(row.size for row in rows)
        self.assertEqual(held, stood['samples'] * 2)
        for each in (seconds_on(stood['clock']), seconds):
            self.assertAlmostEqual(held / 32000, each, delta=1)

    # --- the scenarios ----------------------------------------------------------------------------------------------
    def test_a_visit_is_recorded_in_two_takes_written_down_read_corrected_and_signed(self):
        user, _ = ds.member(self.membership.workspace)  # no name to print yet: the start screen asks for it
        dose = visit_note('40 mg')
        shown = self.walk('whole', user, talks=TAKES, name=walk.NAME, line=LINE, header=HEADER, answers={
            agents.HEAR: KIND, agents.WRITE: [dose], agents.FIX: [dose],
            agents.CHECK: [{'findings': [WRONG_DOSE]}, {'findings': [NOT_THERE, WRONG_DOSE, DOUBT]}]})
        made = dm.Dictation.objects.get()
        self.assertEqual({request['status'] for request in shown['requests']}, {200, 201})

        # nothing is asked of the microphone or the server before the doctor has said who signs and that all agreed
        start = shown['start']
        self.assertEqual((start['title'], start['say'], start['agreed']),
                         ('Record a visit', [visit.SAY_FIRST], False))
        self.assertEqual(start['kind'], 'Kind of document: Automatic (heard from what is said)')
        self.assertEqual(start['refused'], [
            'Nothing is recorded. Save your name as it prints on your notes first.',
            'Nothing is recorded. Confirm that everyone in the room knows about the recording and said yes.'])
        self.assertEqual((start['asked'], start['started'], start['tones']), (0, 0, [880] * 6), 'each told aloud')

        # it records, and says so; in the pause the microphone is let go
        take, pause, again = shown['take'], shown['pause'], shown['again']
        self.assertEqual((take['title'].split(' - ')[0], take['at']), ('Recording', f'#d/{made.pk}'))
        self.assertGreater(take['moves'][1] - take['moves'][0], 5, 'the level moves')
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
        self.assertEqual((made.recorded_as, made.agreed_words, made.agreed_at),
                         (dm.Dictation.VISIT, visit.AGREED, made.attested_at))
        self.assertEqual(visit.breaks(made.transcripts.get()), [
            {'after': 12, 'why': 'paused', 'seconds': int(seconds), 'at_ms': sum(row.size for row in rows[:3]) // 32}])
        lines = {line['label']: line for line in visit.words_of(made)[1]}
        self.assertEqual([line['text'] for line in lines.values()], [said for _, said in ds.TALK])

        # written, checked, corrected, checked again; then read by the doctor
        checking = 'Checking it against what was said'
        self.assertEqual(shown['steps'], ['Writing down what was said', 'Working out what kind of document this is',
                                          'Writing the note', checking, 'Correcting it', checking])
        review = shown['review']
        self.assertEqual((review['kind'], review['title']), (ds.VISIT_KIND.name, agents.VISIT_NOTE['title']))
        self.assertEqual(review['findings'], [one['note'] for one in (NOT_THERE, WRONG_DOSE, DOUBT)])
        self.assertIn('AI wrote this from the written-out conversation and checked it against that, not against the '
                      'sound. Words can be misheard or missing: read every line before you sign.', review['asides'])
        self.assertEqual([self.screens[name]['needed'] for name in ('start', 'recording', 'steps', 'review')],
                         [False, True, False, False])
        self.assertEqual(review['notices'], [], 'a pause is not named over the note')

        # what each line rests on, in the voices as the note names them; its sound; its place in the conversation
        def under(place):
            _, told, quotes = place
            return told, [quote.partition(' Play ')[0] for quote in quotes]

        def rest_on(*labels, told=''):
            return told, [quoted(lines[label]) for label in labels]
        said = shown['said']
        rests = [line['from'] for section in agents.VISIT_NOTE['sections']
                 for line in [*section.get('rows', ()), *section['lines']]]
        self.assertEqual([labels.split() for labels, *_ in said['under']], rests)
        self.assertEqual([under(place) for place in said['under']], [rest_on(*labels) for labels in rests])
        self.assertEqual((said['from'], said['back'], said['inView']), ('S2', 'S2', True))
        [[length, sound]] = said['played']
        spoken = lines['S2']['end_ms'] - lines['S2']['start_ms']
        self.assertTrue(sound and spoken <= length < spoken + 1500, said['played'])
        self.assertEqual(len(said['lines']), len(ds.TALK) + 1)
        self.assertRegex(said['lines'][12], r'^Paused for \d+ seconds?$')

        # answered, changed, the header filled, signed
        checked = shown['checked']
        self.assertEqual(checked['open'], [])
        for change, at, rests in (
                ('the correction that was used', 4, rest_on('S2', 'S9', 'S10', 'S17')),
                ('the line that a correction put in', 3, rest_on('S9', 'S10')),
                ("the doctor's own words", 0, rest_on('S2', 'S3', 'S4', told=(
                    'You changed this line. What was said about it, or about the one it replaced:')))):
            with self.subTest(change):
                self.assertEqual(under(checked['under'][at]), rests)
        signature = dm.NoteSignature.objects.get(dictation=made)
        for words in (LINE, NOT_THERE['fix']):
            self.assertIn(words, signature.text)
        self.assertNotIn('40 mg', signature.text)
        self.assertEqual(shown['signed']['files'], {file.download_name: file.sha256 for file in signature.files.all()})
        self.assertEqual(len(shown['signed']['files']), 2)
        coded = made.link.revision
        self.assertEqual((shown['signed']['coded'], shown['signed']['talk']), (f'/#doc/{coded.encounter_id}', False))
        for given in (signature.text, coded.pasted_text):
            self.assertEqual([said for _, said in ds.TALK if said in given], [], 'nothing of the talk goes to coding')

        # each fetch of the words is recorded; the next visit starts with an empty form
        fetched = [request for request in shown['requests'] if request['path'].endswith('/words')]
        kept = house.AccessRecord.objects.filter(view=read_audit.DICTATION_DETAIL, filters__words=True)
        self.assertEqual((len(fetched), kept.count()), (1, 1))
        self.assertEqual(shown['next'], {'agreed': False, 'patient': ''})

    def test_a_start_that_does_not_get_through_is_told_aloud_and_the_next_is_a_start_of_its_own(self):
        """A visit that records makes no sound: a silent failure would be taken for one."""
        shown = self.walk('starting')
        away = '. The server could not be reached. Check the connection and try again.'
        said = {'no-connection': '. A part of this page could not be loaded. Check the connection and try again.',
                'answer-lost': away,
                'not-answered': ' yet. The browser may be asking for the microphone, or the connection is slow.'}
        if os.environ.get('DICTATION_WALK_ENGINE', 'chromium') == 'chromium':
            said['no-connection'] = away  # its tests' lost connection lets the audio thread's file through
        for count, (name, says) in enumerate(said.items(), 1):
            one = shown[name]
            with self.subTest(name):
                self.assertEqual((one['says'], one['agreed'], one['tones'], one['asked'], one['live']),
                                 (f'Nothing is recorded{says}', name == 'not-answered', [880] * 3 * count, count, 0))
                self.assertRegex(one['title'], '^Not recording - ')
        begun = shown['begun']
        self.assertEqual((begun['sign'], begun['live'], len(begun['tones'])), ('Recording', 1, 9))
        self.assertRegex(begun['title'], '^Recording - ')
        self.assertEqual(dm.Dictation.objects.get().typed['patient'], walk.TYPED['patient'], 'one visit, of the last')

    def test_without_a_connection_a_visit_goes_on_and_all_of_it_arrives_once_and_in_order(self):
        shown = self.walk('offline')
        without, sent, sending = shown['without'], shown['with'], shown['sending']
        self.assertIn('Nothing to finish.', shown['left']['main'], 'a start that was left before its answer is gone')
        self.assertEqual((without['sign'], without['arrived'], without['live']), ('Recording', 0, 1))
        self.assertIn('Not sent yet: 1 minute. Keep this page open.', without['lines'])
        self.assertGreater(without['moves'][1] - without['moves'][0], 5, 'it hears the room')
        self.assertEqual((sent['sign'], sent['asked']), ('Recording', 1))
        self.assertGreaterEqual(sent['arrived'], 2)
        self.assertEqual((sending['sign'], sending['live']), ('Sending the last minute. Keep this page open.', 0))
        self.assertIn('The server cannot be reached now. It is tried again by itself. If it stays away for 15 minutes, '
                      'you must sign in again before the rest is sent.', sending['lines'])
        self.assertEqual(shown['unread']['main'], ['Your dictations', (
            'Your dictations cannot be shown just now: the server could not be reached. A visit is still being sent '
            'from this page: keep it open.'), 'Back to the visit'])
        self.assertIn('Finished. What is left of it is being sent: keep this page open.',
                      self.screens['list-while-it-sends']['text'])
        made = dm.Dictation.objects.get()
        rows = self.pieces(made)
        self.assertEqual((made.state, [row.presses for row in rows], {row.gap for row in rows}),
                         (dm.Dictation.TRANSCRIBING, ['0', *[''] * (len(rows) - 1)], {''}), 'one take, without a break')
        self.assertRecorded(rows, sending, sending['seconds'])

    def test_a_visit_loaded_again_waits_for_the_doctor_and_names_what_was_lost(self):
        shown = self.walk('reload', talks=TAKES, answers=ALL_RIGHT, earlier=420)
        loaded, again, talk = shown['loaded'], shown['again'], shown['talk']
        self.assertTrue(loaded['asks'], 'leaving a visit that records asks first')
        if os.environ.get('DICTATION_WALK_ENGINE') != 'firefox':  # Playwright's runs no page's handler of a reload
            self.assertEqual(loaded['dialogs'], ['beforeunload'])
        self.assertEqual((loaded['sign'], loaded['buttons'], loaded['asked']),
                         ('Paused - not recording', ['Resume', 'Finish', 'Discard'], 0), 'no microphone before Resume')
        self.assertRegex(' '.join(loaded['lines']), SENT)
        self.assertEqual((again['sign'], again['asked'], again['live']), ('Recording', 1, 1))
        self.assertIn('7 minutes of this visit were not recorded.', again['lines'])
        first, second = self.pieces(dm.Dictation.objects.get())
        gone = (second.created_at - first.created_at).total_seconds() - second.size / 32000
        self.assertAlmostEqual(self.lost(second), gone, delta=2, msg='from the last piece to the first sound after it')
        self.assertEqual(talk['notices'], ['7 minutes of this visit were not recorded, after 0:15.'])
        self.assertEqual(talk['lines'][12], 'Not recorded for 7 minutes')

    def test_what_is_lost_at_the_two_ends_of_a_visit_is_told(self):
        shown = self.walk('ends', talks=[ds.TALK], answers={**ALL_RIGHT, agents.WRITE: [agents.VISIT_NOTE]})
        again, talk = shown['again'], shown['talk']
        [row] = self.pieces(dm.Dictation.objects.get())
        self.assertEqual((row.size, row.presses), (480000, '0'), 'a whole piece, and no end of a take')
        seconds = self.lost(row)
        self.assertAlmostEqual(seconds, again['seconds'], delta=2, msg='from the start of the visit')
        self.assertIn(f'{seconds} seconds of this visit were not recorded.', again['lines'])
        self.assertRegex(' '.join(shown['opened']['lines']), SENT)
        self.assertEqual(' '.join(talk['notices']), (
            f'{seconds} seconds of this visit were not recorded, after 0:00. '
            'The recording broke off at 0:15. What was said after that is missing.'))
        self.assertEqual((talk['lines'][0], talk['lines'][-1]),
                         (f'Not recorded for {seconds} seconds', 'The recording broke off here'))

    def test_a_microphone_that_is_gone_is_told_at_once_and_only_the_same_one_goes_on_by_itself(self):
        said = ds.TALK[:6], ds.TALK[6:12], ds.TALK[12:16], ds.TALK[16:]
        shown = self.walk('microphone', talks=said, answers=ALL_RIGHT)
        lost, back, loose, another, resumed, end = (
            shown[name] for name in ('lost', 'back', 'loose', 'another', 'resumed', 'end'))
        self.assertLess(lost['after'], 2000)
        self.assertEqual((lost['sign'], lost['live'], lost['buttons'], lost['tones']),
                         ('NOT RECORDING', 0, ['Pause'], [880] * 3))
        self.assertEqual(lost['why'], ['The microphone stopped: unplugged, muted or taken by a call. '
                                       'It goes on by itself if the same microphone is back within a minute.'])
        self.assertRegex(lost['title'], '^Not recording - ')
        self.assertEqual(self.screens['microphone-gone']['first'], self.screens['recording']['first'],
                         'Pause stays where it is')
        self.assertEqual((back['sign'], back['live']), ('Recording', 1), 'the same microphone goes on by itself')
        self.assertGreater(back['moves'][1] - back['moves'][0], 5)
        self.assertEqual((loose['sign'], loose['live'], loose['asked']), ('Recording', 1, back['asked'] + 1),
                         'a loose plug opens one microphone, not two')
        self.assertEqual((another['sign'], another['live']), ('NOT RECORDING', 0), 'another one is let go')
        self.assertEqual((resumed['sign'], resumed['live'], resumed['exact'][-1]), ('Recording', 1, ''),
                         'until the doctor takes it')
        self.assertEqual((end['sign'], end['live']), ('Paused - not recording', 0), 'none stays open in the pause')
        lost_before = [self.lost(piece) for piece in self.pieces(dm.Dictation.objects.get())[1:]]
        for told, seconds in zip(lost_before, (back['seconds'], 1, resumed['seconds']), strict=True):
            self.assertAlmostEqual(told, seconds, delta=2)
        self.assertEqual([line for line in shown['talk']['lines'] if line.startswith('Not recorded for ')],
                         [f"Not recorded for {seconds} second{'s' * (seconds > 1)}" for seconds in lost_before])
        self.assertEqual(len(shown['talk']['notices']), 1)
        with self.subTest('while nothing is recorded no level stands there as if it were'):
            self.assertEqual([one for one in lost['level'] if one > 20], [])
        with self.subTest('nobody is told to say that it records while it does not'):
            self.assertEqual([line for line in lost['lines'] + another['lines'] if line.startswith('Say once')], [])

    def test_a_visit_started_in_another_tab_pauses_the_first_which_has_lost_nothing(self):
        shown = self.walk('tabs', second='ZZPATIENTZZ Second')
        first, second = shown['first'], shown['second']
        self.assertEqual((first['sign'], first['live']), ('Paused - not recording', 0))
        self.assertEqual(first['why'], ['Another tab began to record, so this visit was paused.'])
        self.assertRegex(first['title'], r'(?i)^(paused - )?not recording - ')
        self.assertEqual((second['sign'], second['live']), ('Recording', 1))
        made, later = dm.Dictation.objects.order_by('created_at')
        self.assertEqual((made.typed['patient'], later.typed['patient']), (walk.TYPED['patient'], 'ZZPATIENTZZ Second'))
        self.assertRecorded(self.pieces(made), first, first['seconds'])
        self.assertEqual([one.state for one in (made, later)], [dm.Dictation.TRANSCRIBING] * 2)
        self.assertEqual(shown['called'], [880] * 3, 'told aloud once: they pressed Start over there')

    def test_a_dictation_spoken_in_another_tab_pauses_the_visit_which_has_none_of_its_words(self):
        shown = self.walk('dictated')
        first, end = shown['first'], shown['end']
        self.assertEqual(shown['open']['sign'], 'Recording', 'the form of a dictation alone stops nothing')
        self.assertEqual((first['sign'], first['why'], first['live'], first['dictates']), (
            'Paused - not recording', ['Another tab began to record, so this visit was paused.'], 0, 'true'))
        self.assertEqual(shown['called'], [880] * 3, 'told aloud once: they pressed the button over there')
        made, dictated = dm.Dictation.objects.order_by('created_at')
        rows = self.pieces(made)
        then = [row.presses for row in rows].index('0', 1)  # the first piece after Resume
        self.assertRecorded(rows[:then], first, first['seconds'])
        self.assertAlmostEqual(self.lost(rows[then]), shown['again']['seconds'], delta=2)
        self.assertEqual(sum(row.size for row in rows), end['samples'] * 2)
        self.assertEqual((made.recorded_as, dictated.recorded_as), (dm.Dictation.VISIT, dm.Dictation.DICTATED))
        self.assertAlmostEqual(sum(row.size for row in dictated.segments.all()) / 32000, 4, delta=1.5)

    def test_a_visit_that_went_on_from_another_device_takes_nothing_more_from_the_first(self):
        """The first lost its microphone for longer than a minute, which is a pause that only the doctor ends."""
        shown = self.walk('device')
        minute, back, refused = shown['minute'], shown['back'], shown['refused']
        for tab in (minute, back):
            self.assertEqual((tab['sign'], tab['live'], tab['asked']), ('Paused - not recording', 0, minute['asked']))
        self.assertIn('Its last sound came 1 minute ago.', minute['lines'])
        self.assertGreater(minute['asked'], 9, 'until then the microphone was asked for again and again')
        self.assertEqual((refused['sign'], refused['why'], refused['pressed'], refused['live']), ('NOT RECORDING', [
            'This visit went on from another device, so what this page still holds cannot be added to it.'],
            ['Your dictations'], 0))
        self.assertEqual(refused['lines'], ['1 minute of this visit is not sent.'], 'its last sound came elsewhere')
        self.assertEqual(shown['asks']['says'], [
            'A part of this visit could not be sent. It is deleted when you leave this screen.'])
        [row] = self.pieces(dm.Dictation.objects.get())
        self.assertEqual({shown[name]['samples'] * 2 for name in ('second', 'opened')}, {row.size})

    def assertSignedOut(self, shown, says, title='Not recording - QuillMD Dictation Studio'):
        """The page of a visit whose sign-in is over says its one sentence, in the box of a pause, over the way to sign
        in beside it, and has let go of the microphone."""
        over, screen = shown['over'], self.screens['over']
        self.assertEqual((over['main'], over['link'], over['live']),
                         ([says, 'Sign in'], [['/login/?next=/dictation/', '_blank']], 0))
        self.assertEqual(screen['title'], title)
        self.assertNotIn('ZZPATIENTZZ', screen['text'])

    def test_a_sign_in_that_ends_in_mid_visit_keeps_its_sound_for_the_same_doctor(self):
        shown = self.walk('signin', talks=[ds.TALK[:12], ds.TALK[12:16], ds.TALK[16:]], answers=ALL_RIGHT)
        back, talk = shown['back'], shown['talk']
        self.assertSignedOut(shown, f'Not recording. {SIGN_IN}')
        self.assertEqual(shown['over']['colour'], back['colour'])
        self.assertEqual(shown['over']['tones'], [880] * 3, 'a pause nobody chose is told aloud')
        self.assertEqual(shown['meanwhile'], [['/session/activity', '1']], 'nothing but a ping, which is no activity')
        self.assertEqual((back['sign'], back['why'], back['live']),
                         ('Paused - not recording', ['Your sign-in had ended, so the recording was paused.'], 0))
        self.assertLess(back['waited'], 3, 'what waited is sent at once')
        made = dm.Dictation.objects.get()
        rows = self.pieces(made)
        _, first, then = [at for at, row in enumerate(rows) if row.presses == '0']  # where each take begins
        self.assertGreater(first, 1, 'more than one piece waited')
        self.assertRecorded(rows[:first], back, back['seconds'])
        self.assertEqual([sum(row.size for row in rows[:upto]) for upto in (then, None)],
                         [shown[name]['samples'] * 2 for name in ('returned', 'end')], 'each take is there, whole')
        self.assertAlmostEqual(self.lost(rows[first]), talk['seconds'], delta=2)
        self.assertEqual((made.state, talk['lines'][12]),
                         (dm.Dictation.REVIEW, f'Not recorded for {self.lost(rows[first])} seconds'))

    def test_on_a_small_screen_the_sign_the_clock_and_the_button_are_seen_from_the_first_moment(self):
        windows = {f'{width}x{height}': [width, height] for width, height in ((320, 454), (667, 331), (740, 280))}
        shown = self.walk('small', windows=list(windows.values()))
        self.assertEqual({name: shown[name] for name in windows},
                         dict.fromkeys(windows, {'recording': [], 'lost': [], 'paused': []}))

    def test_a_sign_in_that_would_end_before_the_visit_is_renewed_without_losing_the_place(self):
        shown = self.walk('renewed')
        for name, before, asked in (('before-start', 'Nothing is recorded. ', 0), ('before-resume', '', 1),
                                    ('while-it-sends', '', 1)):
            one = shown[name]
            with self.subTest(name):
                self.assertRegex(one['says'], rf'^{before}Your sign-in ends in \d\d minutes, and a visit can take 60\. '
                                              r'Sign in again first\.')
                self.assertEqual((one['asked'], one['live']), (asked, 0))
        # Resume is pressed, and the server's answer about the sign-in is on its way; then Pause
        for name, sign, buttons in (('asks', 'Not recording yet', ['Pause']),
                                    ('taken-back', 'Paused - not recording', ['Resume', 'Finish', 'Discard'])):
            one = shown[name]
            self.assertEqual((one['sign'], one['buttons'], one['asked'], one['live']), (sign, buttons, 2, 0), name)
        rows = self.pieces(dm.Dictation.objects.get())
        self.assertEqual(sum(row.size for row in rows), shown['end']['samples'] * 2, 'all of the four takes')
        self.assertEqual([row.gap.partition(':')[0] for row in rows if row.presses == '0'], ['', *['paused'] * 3],
                         'each pause is their own, also the one in which they signed in in this tab')
        self.assertNotIn('not recorded', shown['rested']['main'])

    def test_a_no_in_the_room_deletes_the_visit_also_while_the_server_is_out_of_reach(self):
        shown = self.walk('unwanted')
        self.assertIn('This visit is not deleted yet: the server could not be reached. It is tried again by itself. '
                      'Keep this page open.', shown['still-there']['main'])
        self.assertSignedOut(shown, 'Sign in again in another tab, then come back to this one: the visit you discarded '
                                    'is deleted from here.')
        self.assertEqual(shown['over']['tones'], [880] * 3)
        gone = shown['gone']
        self.assertEqual([at for at in gone['asked'] if at.endswith('/segments')], [], 'no sound after the no')
        for words in ('This visit was discarded or deleted, so it is no longer here.', 'Your dictations'):
            self.assertIn(words, gone['main'])
        self.assertFalse(dm.Dictation.objects.exists())

    def test_another_doctors_sign_in_and_a_sign_out_by_hand_leave_nothing_of_a_visit(self):
        other, _ = ds.member(self.membership.workspace, name_to_print='Dr Other Synthetic')
        shown = self.walk('stranger', other=other.get_username(), second='ZZPATIENTZZ Second')
        self.assertSignedOut(shown, SIGN_IN, 'Not sent - QuillMD Dictation Studio')
        self.assertEqual(shown['over']['tones'], [880] * 3, 'the doctor may be elsewhere by then')
        gone = shown['gone']
        [waited] = gone['waited']
        self.assertGreater(waited, 32000, 'three seconds of sound waited')
        self.assertEqual(gone['left'], [0], 'zeros now')
        self.assertEqual([(asked['method'], asked['path'], asked['status']) for asked in gone['sent']],
                         [('GET', '/api/dictations', 200)], 'their own list told whose sign-in it is')
        made, *_, last = visits = list(dm.Dictation.objects.order_by('created_at'))
        self.assertEqual([(one.author, one.state, one.segments.count()) for one in visits], [
            (self.user, dm.Dictation.RECORDING, 0), *[(other, dm.Dictation.RECORDING, 1)] * 2,
            (other, dm.Dictation.RECORDING, 0)])
        # by another sign-in, after the three tones of the first's end; by a sign-out in the other tab
        for name, one, tones in (('gone', made, 6), ('ended', last, 3)):
            tab = shown[name]
            with self.subTest(name):
                self.assertEqual((tab['main'], tab['tones'], tab['live'], tab['visits']), (
                    ['The last minute of a visit was not sent, and is lost.', 'Sign in'], [880] * tones, 0, 0))
                for whose in ('ZZPATIENTZZ', str(one.pk)):
                    self.assertNotIn(whose, tab['told'])
        self.assertIn('Not recording - ', shown['ended']['told'])
        self.assertNotIn('ZZPATIENTZZ', shown['back']['says'], "nor after a press on the browser's Back")
        self.assertEqual([at for at in shown['back']['asked'] if str(made.pk) in at], [],
                         'nobody else asks for it by its number')

    def assertHeldOff(self, tab):
        """A tab that shows a visit which another one holds says so and offers nothing to press but the way out."""
        self.assertEqual((tab['sign'], tab['why'], tab['pressed'], tab['title'], tab['live']), (
            'This visit is open in another tab',
            ['It is still being recorded there, or sent from there. Go back to that tab.'],
            ['Your dictations'], 'QuillMD Dictation Studio', 0))

    def assertTakenOver(self, shown):
        """The second tab showed the visit only once the first had sent all of it: the visit and its pieces."""
        first, free = shown['first'], shown['free']
        self.assertSignedOut(shown, f'Not recording. {SIGN_IN}')
        self.assertHeldOff(shown['elsewhere'])
        self.assertEqual((shown['elsewhere']['tones'], shown['elsewhere']['asked']), ([], 0))
        self.assertIn('Not sent yet: 1 minute. Keep this page open.', first['lines'])
        self.assertEqual((free['sign'], free['clock'], free['buttons'][:2]),
                         ('Paused - not recording', first['clock'], ['Resume', 'Finish']))
        self.assertLess(free['waited'], 10)
        made = dm.Dictation.objects.get()
        self.assertEqual(made.state, dm.Dictation.REVIEW)
        self.assertEqual([line['text'] for line in visit.words_of(made)[1]], [said for _, said in ds.TALK])
        return made, self.pieces(made)

    def test_a_visit_is_finished_in_the_tab_of_the_new_sign_in_once_the_first_has_sent_all_of_it(self):
        shown = self.walk('elsewhere', until=47, then='finish', talks=[ds.TALK],
                          answers={**ALL_RIGHT, agents.WRITE: [agents.VISIT_NOTE]})
        made, rows = self.assertTakenOver(shown)
        self.assertGreater(len(rows), 3, 'three pieces waited, and the end of the take')
        self.assertRecorded(rows, shown['first'], shown['first']['seconds'])
        self.assertEqual(([row.gap for row in rows], visit.breaks(made.transcripts.get())), ([''] * len(rows), []))

    def test_a_visit_resumed_in_a_second_tab_is_let_go_of_by_the_first(self):
        shown = self.walk('elsewhere', until=18, then='resume', talks=TAKES, answers=ALL_RIGHT)
        _, rows = self.assertTakenOver(shown)
        first = [row.presses for row in rows].index('0', 1)  # the first piece of the second tab's take
        self.assertRecorded(rows[:first], shown['first'], shown['first']['seconds'])
        self.assertEqual(sum(row.size for row in rows), shown['end']['samples'] * 2)
        self.assertHeldOff(shown['handed'])
        self.assertEqual((shown['returned']['sign'], shown['returned']['clock']),
                         ('Paused - not recording', shown['end']['clock']))
        self.assertRegex(shown['talk']['lines'][12], r'^Not recorded for \d+ seconds?$')
        with self.subTest('how long nothing was recorded, not how long ago the sound that waited came in'):
            self.assertAlmostEqual(self.lost(rows[first]), shown['handed']['seconds'], delta=2)

    def test_a_visit_that_comes_to_no_note_says_why_and_what_the_doctor_can_do(self):
        first_part = {**agents.VISIT_NOTE, 'sections': agents.VISIT_NOTE['sections'][:1]}
        shown = self.walk('nothing', second='ZZPATIENTZZ Second', talks=([], TAKES[0], None), answers={
            agents.HEAR: KIND, agents.WRITE: [NO_NOTE, first_part], agents.CHECK: [agents.NOTHING_WRONG]})
        silent, unread, empty = shown['nobody-spoke'], shown['unreadable'], shown['no-note']
        self.assertEqual(silent['says'], 'Nothing was heard on this recording. Dictate the note in a new dictation.')
        self.assertEqual(unread['says'], 'What was written down could not be read. Try again. If it fails again, '
                                         'dictate the note in a new dictation.')
        self.assertEqual(empty['says'], 'Nothing was said that belongs in a note. Try again, or dictate the note in a '
                                        'new dictation.')
        self.assertEqual([one['buttons'] for one in (silent, unread, empty)],
                         [['New dictation', 'Your dictations', 'Discard'],
                          *[['Try again', 'New dictation', 'Your dictations', 'Discard']] * 2])
        self.assertEqual([one['talk'] for one in (silent, unread, empty)], [False, False, True])
        for name, whose in (('nobody-spoke', ds.TYPED['patient']), ('unreadable', 'ZZPATIENTZZ Second')):
            self.assertRegex(self.screens[name]['text'], rf'(?m)^{re.escape(whose)} - \d')

        made, _ = dm.Dictation.objects.order_by('-created_at')
        first, second = self.pieces(made)
        paused, missed = visit.breaks(made.transcripts.get())
        seconds = audio.whole_seconds(second.size // 2)
        self.assertEqual((paused['why'], missed['why'], missed['seconds'], missed['at_ms']),
                         ('paused', 'unread', seconds, first.size // 32))
        self.assertEqual([re.fullmatch(r'0:0\d voice \d (.+) Play', line)[1] for line in shown['talk'][:12]],
                         [said for _, said in TAKES[0]])
        self.assertEqual(shown['talk'][13:], [f'{seconds} seconds could not be written down'])
        missing = [f'{seconds} seconds of this visit could not be written down, after 0:02.']
        self.assertEqual([one['notices'] for one in (silent, unread, empty, shown['note'])], [[], [], missing, missing],
                         'it may have been said in what is missing')

    def test_what_the_doctor_reads_keeps_its_place_while_something_is_drawn_above_it(self):
        shown = self.walk('reading', answers={agents.WRITE: [visit_note()] * 2,
                                              agents.CHECK: [agents.NOTHING_WRONG] * 2})
        self.assertEqual(set(shown['places']), {'talk-1280', 'note-1280', 'talk-360', 'note-360'})
        for name, place in shown['places'].items():
            with self.subTest(name):
                self.assertGreater(place['longer'], 1000, 'much was drawn')
                self.assertLess(abs(place['moved']), 5)

    def test_every_screen_fits_however_much_was_said(self):
        """An hour of 23 voices, one of them breathless; a note whose every line rests on ten lines of it."""
        said = [(number % 23 + 1, f'This is line {number} of a long visit, of the heartburn and the tablets.')
                for number in range(1, 1251)]
        said[624] = said[624][0], ' '.join(['heartburn'] * 400)
        breaks = [{'after': 630, 'why': why, 'seconds': seconds, 'at_ms': 630000}
                  for why, seconds in (('lost', 420), ('unread', 95))]
        voices = {f'V{number}': 'nurse' for number in range(1, 24)} | {
            'V1': 'doctor', 'V2': 'patient', 'V3': 'daughter-in-law of the patient, by phone', 'V4': 'interpreter' * 10}
        self.assertEqual(len(voices['V3']), 40)

        def ten(first):
            return [f'S{number}' for number in range(first, first + 10)]
        row = {'from': ten(621), 'cells': ['Omeprazole', '20 mg', 'By mouth', 'Before breakfast', 'Six months', '3',
                                           'Evening dose stopped']}
        plan = {'text': 'Reflux disease, well controlled.', 'from': ten(1241)}
        note = {**agents.VISIT_NOTE, 'voices': voices, 'not_said': ['Allergies ' * 8] * 8, 'sections': [
            {'title': 'Interval history', 'as': 'text', 'lines': [
                {'text': f'Statement {number} of the history, as long as a sentence of a note usually is.',
                 'from': ten(number * 100)} for number in range(1, 9)]},
            {'title': 'Medications', 'as': 'table', 'rows': [row] * 3, 'lines': [],
             'columns': ['Medication', 'Dose', 'Route', 'How often', 'For how long', 'Refills', 'Note']},
            {'title': 'Assessment and plan', 'as': 'list', 'lines': [plan] * 8}]}
        typed = {'patient': 'ZZPATIENTZZ ' + 'Longname' * 20, 'place_of_service': 'Synthetic-' * 20}
        with agents.answering({agents.WRITE: [note], agents.CHECK: [
                {'findings': [{**DOUBT, 'line': 'N1', 'said': ten(621)}]}]}):
            review = agents.talked(self.membership, said, breaks=breaks, typed=typed)
            self.assertEqual([state for _, state in agents.loop()], ['succeeded'] * 2)
        opened = {'review': str(review.pk)}
        for state in ds.VISIT_STATES:
            if state != dm.Dictation.REVIEW:
                made = ds.visit(self.membership, state=state, said=said, breaks=breaks, typed=typed)
                opened[state] = str(made.pk)
        ds.talk(dm.Dictation.objects.get(pk=opened[dm.Dictation.FAILED]), said, breaks)

        shown = self.walk('full', opened=opened, under=[
            ['note-line', '.paper .said[data-said]'], ['note-row', '.row-said'], ['note-finding', '.finding']], lines=[
            ['breathless', '#said-S625'], ['breaks', '#conversationLines li.break'], ['long-name', '#said-S2'],
            ['longest-name', '#said-S3'], ['last-line', '#said-S1250']])
        full = shown['full']
        self.assertEqual((full['lines'], full['quotes']), (1252, 190))
        self.assertLess(max(full['said'], full['talk']), 5000)
        for width in (360, 1280):
            style = shown[f'style-{width}']
            for rule, holds in (
                    ('Sign stands after the last line, over nothing', style['bar'] == 'static' and style['below'] > 0),
                    ('the conversation scrolls by itself', style['scrolled'] == [700, 0] and style['share'] <= 0.7),
                    ('a line far below is not laid out', style['far'] == 'auto'),
                    ('what is pressed is as high as a finger', style['pressed'] > 1600 and style['lowest'] >= 44)):
                with self.subTest(rule, width=width):
                    self.assertTrue(holds, style)
        for width in ('320', '390', '430', '1280'):
            tops, apart = zip(*(shown[f'buttons-{name}'][width] for name in ('paused', 'recording', 'lost', 'again')))
            with self.subTest('Pause never moves under the hand, and Finish stands apart from Resume', width=width):
                self.assertLess(max(tops) - min(tops), 1, tops)
                self.assertGreater(apart[-1], 23)
        self.assertIn('This device does not let the page keep its screen on.', self.screens['recording']['text'])
        self.assertEqual(shown['escape'], ['in-conversation', 'S621'])
        self.assertIn(voices['V3'], self.screens['long-name']['text'])

    def test_no_screen_on_which_a_visit_may_stand_speaks_of_a_dictation(self):
        """Its states, and what stopped it: before there was a talk, in the note's steps, over a note that stands. While
        the practice must keep all its records, each that offers Discard offers the way back instead."""
        opened = [(state, ds.visit(self.membership, state=state)) for state in ds.VISIT_STATES
                  if state not in (dm.Dictation.REVIEW, dm.Dictation.SIGNED, dm.Dictation.FAILED)]
        for kind in jobs.FAILURE_KINDS:
            early, late = (ds.visit(self.membership, state=dm.Dictation.FAILED, failure_kind=kind) for _ in range(2))
            ds.talk(late)
            with agents.answering({agents.WRITE: [visit_note()], agents.CHECK: [agents.NOTHING_WRONG]}):
                kept = agents.talked(self.membership)
                agents.loop()
            dm.DictationJob.objects.create(dictation=kept, kind=agents.WRITE, state=dm.DictationJob.FAILED,
                                           requested_by=self.user)
            dm.Dictation.objects.filter(pk=kept.pk).update(failure_kind=kind)
            opened += [(f'{kind}-early', early), (f'{kind}-late', late), (f'{kind}-kept', kept)]
        discard = [dm.Dictation.RECORDING, dm.Dictation.CHOOSING, 'failed-early', 'failed-late', 'failed-kept']
        opened = [(name, f'd/{made.pk}') for name, made in opened]
        begun, _ = speech.recorded_visit(self.membership, [b'\1\0' * 16000], store=audio_store)
        dm.Dictation.objects.filter(pk=begun.pk).update(state=dm.Dictation.RECORDING)
        held = [('start-held', 'visit'), ('begun-held', f'd/{begun.pk}'),
                *((f'{name}-held', at) for name, at in opened if name in discard)]
        self.walk('states', opened=opened + held, held='start-held', discard=discard)
        self.assertEqual(set(self.screens),
                         {name for name, _ in opened + held} | {f'{name}-discard' for name in discard})
        for name, _ in held:
            with self.subTest(name):
                text = self.screens[name]['text']
                self.assertEqual(('Discard' in text, 'Your dictations' in text), (False, True))
        self.assertIn('this cannot be deleted. Do not press Finish: then it is sent to nobody.',
                      self.screens['begun-held']['text'])
