"""A visit written down after its Finish (dictation.worker, "A VISIT"): its recording sent to the speech service in parts,
each once, the voices told apart, one transcript of them all stored and the agents' first step queued; and where a part
fails, what the doctor reads, what is kept, and that Try again sends only what is missing. The service is the fake
(dictation.speech.fake) and nothing is sent to anybody; the sound is noise, the talk is made up.
"""
import contextlib
import hashlib
import itertools
import tracemalloc
from datetime import timedelta
from unittest import mock

from django.test import SimpleTestCase, override_settings

from dictation import jobs, sweeps, views, visit, worker
from dictation import models as dm
from dictation.speech import audio, client, contract, elevenlabs, fake, pricing
from studio import file_crypto
from studio import models as house
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests.test_dictation_api import DictationCase, answer_problems, start_body
from tests.test_dictation_worker import WorkerCase

Run, Job, Visit = dm.DictationRun, dm.DictationJob, dm.Dictation
SECOND = audio.BYTES_PER_SECOND
ONE = fake.script_of_lines([(0, 'Good morning, what brings you in?'), (1, 'My stomach hurts after meals.')])
TWO = fake.script_of_lines([(0, 'Any weight loss?'), (1, 'None at all.'), (0, 'Good to hear.')])
THREE = fake.script_of_lines([(1, 'One more thing, doctor.')])
SAID_ONE = [(1, 'Good morning, what brings you in?'), (2, 'My stomach hurts after meals.')]


def said(script, first_voice, begins_ms) -> list:
    """The lines of a part that heard ``script`` (one sentence each), as they are stored but for their places in the text:
    (voice, start, end), its voices from ``first_voice`` on and its sound from ``begins_ms`` on."""
    lines, numbers = [], {}
    for (text, start, end, _), voice in zip(script.words, script.voices):
        if not lines or lines[-1][3]:
            lines.append([numbers.setdefault(voice, first_voice + len(numbers)), begins_ms + start, 0, False])
        lines[-1][2:] = begins_ms + end, text[-1] in '.?'
    return [tuple(line[:3]) for line in lines]


class VisitSpeechCase(speech.WholeSounds, WorkerCase):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(worker, 'BUSY_WAITS', (0, 0)))

    def at_finish(self, *takes, **more):
        return speech.recorded_visit(self.membership, takes, store=self.store, **more)

    def work(self, service):
        """The waiting transcription claimed and run as a worker's thread does it; the job as it ended, None when it is
        gone. (tick() would go on to the agents' step; one that an earlier part of the test queued is taken away.)"""
        Job.objects.filter(state=Job.QUEUED).exclude(kind=Job.TRANSCRIBE).update(state=Job.CANCELLED)
        job = worker.claim_next()
        with mock.patch.object(client, 'engine', return_value=service):
            worker.run_job(job)
        return Job.objects.filter(pk=job.pk).first()

    def again(self, made, service):
        """The doctor's Try again where the visit has failed, as the server takes it, and the worker after it."""
        if Visit.objects.filter(pk=made.pk, state=Visit.FAILED).update(state=Visit.TRANSCRIBING, failure_kind=''):
            Job.objects.create(dictation=made, kind=Job.TRANSCRIBE, requested_by=self.user)
        return self.work(service)

    @contextlib.contextmanager
    def before_part(self, number, act):
        """``act`` done between two parts: when the ``number``-th is about to be read, the ones before it are settled."""
        write, count = audio.wav_of, itertools.count(1)

        def wav_of(pieces):
            if next(count) == number:
                act()
            return write(pieces)
        with mock.patch.object(audio, 'wav_of', side_effect=wav_of):
            yield

    def sent(self, service) -> list:
        """The sound of each send, without its header."""
        return [one['data'][audio.HEADER_BYTES:] for one in service.sent]

    def runs(self, made) -> list:
        return [run.state for run in Run.objects.filter(dictation=made).order_by('created_at')]

    def talk(self, made) -> tuple:
        """(what was said as (voice, words), the breaks) in the one transcript the visit has."""
        version = dm.TranscriptVersion.objects.get(dictation=made)
        return [(line['voice'], line['text']) for line in visit.lines(version.text, version.segments)], visit.breaks(version)

    def assertFailed(self, made, job, kind):
        """The visit ended so: its doctor reads the visit's sentence, nothing of a transcript is kept, nobody goes on."""
        made.refresh_from_db()
        self.assertEqual((made.state, made.failure_kind, job.error),
                         (Visit.FAILED, kind, jobs.VISIT_TRANSCRIPTION_TEXT[kind]))
        self.assertEqual(job.state, Job.UNKNOWN if kind == jobs.UNKNOWN_KIND else Job.FAILED)
        self.assertFalse(dm.TranscriptVersion.objects.filter(dictation=made).exists())
        self.assertFalse(Job.objects.filter(dictation=made, state=Job.QUEUED).exists())


class WholeSoundsTests(speech.WholeSounds, SimpleTestCase):
    def test_a_sound_that_came_back_wrong_is_told_by_its_digest(self):
        sound = speech.noise(0.25)
        self.assertEqual((201, [sound]), (201, [sound[:9] + sound[9:]]))
        for got, expected in (([sound], [sound[2:] + sound[:2]]), ((201, [sound]), (201, [sound[:-2]]))):
            with self.assertRaisesRegex(AssertionError, f'{len(sound)} bytes, sha256 '):
                self.assertEqual(got, expected)


class WrittenDownTests(VisitSpeechCase):
    def test_a_visit_of_one_take_is_one_part_with_its_voices(self):
        sound = speech.noise(91)
        made, _ = self.at_finish(sound)
        pieces = list(dm.AudioSegment.objects.filter(dictation=made).values())
        service = speech.InTurn(fake.load_script('visit_short'), bills=True)
        job = self.work(service)
        self.assertEqual(self.sent(service), [sound])
        self.assertEqual(service.sent[0]['fields'], elevenlabs.VISIT_FIELDS)
        self.assertEqual(self.talk(made), (list(ds.TALK), []))
        version = dm.TranscriptVersion.objects.get(dictation=made)
        self.assertEqual((version.kind, version.run, version.words, version.counts),
                         (dm.TranscriptVersion.MACHINE, None, [], {'parts': 1, 'unplaced': 0, 'breaks': []}))
        self.assertEqual([line['label'] for line in version.segments], [f'S{n}' for n in range(1, len(ds.TALK) + 1)])
        self.assertEqual((job.state, job.result), (Job.SUCCEEDED, {'transcript': version.pk, 'parts': 1}))
        run = Run.objects.get(dictation=made)
        self.assertEqual((run.state, run.purpose, run.requested_by, run.job, run.worst_case_units, run.cost_units),
                         (Run.SUCCEEDED, Run.TRANSCRIBE, self.user, job, pricing.worst_case_units(91, pricing.RATES[0]),
                          pricing.cost_units(91, pricing.RATES[0])))
        # its sound stays in its pieces, as they were
        made.refresh_from_db()
        self.assertEqual((made.state, made.failure_kind, made.wav_name, made.audio_ms), (Visit.WRITING, '', '', 91_000))
        self.assertEqual(list(dm.AudioSegment.objects.filter(dictation=made).values()), pieces)
        self.assertEqual((self.store.removed, len(self.store.blobs)), ([], 7))

    def test_a_recording_that_broke_off_ends_with_a_break_of_a_length_nobody_knows(self):
        """A page sends whole pieces, and the last of a take names its release: after a whole one without it the page was
        gone. A take that ends just where a piece is whole ends as any other."""
        whole = speech.noise(15)
        self.assertEqual((len(whole), views.SEGMENT_MAX_BYTES), (visit.FULL_PIECE, visit.FULL_PIECE))
        off = [{'after': 2, 'why': 'lost', 'seconds': 0, 'at_ms': 15_000}]
        for sound, gone, limits, breaks in ((whole, True, {}, off), (whole, False, {}, []), (whole[:-2], True, {}, []),
                                            (whole + whole[:-2], False, {}, []), (whole, True, {'VISIT_MAX_SECONDS': 15}, [])):
            with self.subTest(bytes=len(sound), gone=gone, **limits), self.settings(**limits):
                made, _ = self.at_finish(sound)
                if gone:
                    dm.AudioSegment.objects.filter(dictation=made).update(releases='')
                service = speech.InTurn(ONE)
                self.work(service)
                self.assertEqual((len(service.sent), self.talk(made)[1]), (1, breaks), 'nothing is sent for it')
        pieces = list(dm.AudioSegment.objects.filter(dictation=made))
        self.assertTrue(visit.broke_off(made, pieces))
        with mock.patch.object(visit, 'VISIT_PIECES', 1):
            self.assertFalse(visit.broke_off(made, pieces), 'it could hold no more pieces')
        self.assertFalse(visit.broke_off(made, []))

    def test_the_agents_go_on_from_it_in_the_doctors_name(self):
        """As confirming the words does it for a dictation: a kind the doctor chose is written, else it is heard first."""
        somebody_else, _ = ds.reviewer(self.workspace)
        for kind, step in ((ds.VISIT_KIND, Job.WRITE_NOTE), (None, Job.PICK_TYPE)):
            with self.subTest(step=step):
                made, job = self.at_finish(speech.noise(6), kind=kind, now=self.now - timedelta(days=1))
                Job.objects.filter(pk=job.pk).update(requested_by=somebody_else)
                Visit.objects.filter(pk=made.pk).update(failure_kind=jobs.BUSY)  # of an earlier try
                self.work(speech.InTurn(ONE))
                made.refresh_from_db()
                self.assertEqual((made.state, made.failure_kind), (Visit.WRITING, ''))
                self.assertGreater(made.last_change_at, self.now)
                following = Job.objects.get(dictation=made, state=Job.QUEUED)
                self.assertEqual((following.kind, following.requested_by_id), (step, made.author_id))
                self.assertEqual(worker.claim_next(), following)

    def test_three_takes_with_a_pause_and_a_loss_and_one_with_neither(self):
        sounds = [speech.noise(seconds, seed=seconds) for seconds in (6, 7, 8, 9)]
        made, _ = self.at_finish(sounds[0], ('paused:75', sounds[1]), ('lost:8', sounds[2]), sounds[3])
        service = speech.InTurn(ONE, TWO, THREE, ONE)
        self.work(service)
        self.assertEqual(self.sent(service), sounds)  # each take by itself, in order, every sample of it once
        version = dm.TranscriptVersion.objects.get(dictation=made)
        self.assertEqual(version.text, '\n'.join(script.text for script in (ONE, TWO, THREE, ONE)))
        self.assertEqual([(line['voice'], line['start_ms'], line['end_ms']) for line in version.segments],
                         said(ONE, 1, 0) + said(TWO, 3, 6000) + said(THREE, 5, 13_000) + said(ONE, 6, 21_000))
        self.assertEqual([line['label'] for line in version.segments], [f'S{n}' for n in range(1, 9)])
        lines, breaks = self.talk(made)
        self.assertEqual(lines, SAID_ONE + [
            (3, 'Any weight loss?'), (4, 'None at all.'), (3, 'Good to hear.'), (5, 'One more thing, doctor.'),
            (6, 'Good morning, what brings you in?'), (7, 'My stomach hurts after meals.')])
        self.assertEqual(breaks, [{'after': 2, 'why': 'paused', 'seconds': 75, 'at_ms': 6000},
                                  {'after': 5, 'why': 'lost', 'seconds': 8, 'at_ms': 13_000}])
        self.assertEqual(version.counts['parts'], 4)

    def test_a_voice_nobody_could_tell_has_no_number_and_takes_none(self):
        unsure = fake.script_of_lines([(None, 'Good morning.'), (1, 'My knee hurts.'), (None, 'Since when?')])
        made, _ = self.at_finish(speech.noise(6), speech.noise(6, seed=1))
        self.work(speech.InTurn(unsure, THREE))
        self.assertEqual(self.talk(made)[0], [(None, 'Good morning.'), (1, 'My knee hurts.'), (None, 'Since when?'),
                                              (2, 'One more thing, doctor.')])

    def test_the_voices_are_numbered_as_they_are_first_heard(self):
        """Not as the service names them: the one it calls speaker_1 speaks first here."""
        turned = fake.script_of_lines([(1, 'Good morning.'), (0, 'My knee hurts.'), (1, 'Since when?')])
        made, _ = self.at_finish(speech.noise(6), speech.noise(6, seed=1))
        self.work(speech.InTurn(turned))
        self.assertEqual([voice for voice, _ in self.talk(made)[0]], [1, 2, 1, 3, 4, 3])

    def test_a_line_at_the_very_beginning_of_its_part_has_its_time(self):
        at_once = fake.script_of_lines([(0, 'Good morning.')], start_ms=0)
        made, _ = self.at_finish(speech.noise(6), speech.noise(6, seed=1))
        self.work(speech.InTurn(at_once))
        version = dm.TranscriptVersion.objects.get(dictation=made)
        self.assertEqual([line['start_ms'] for line in version.segments], [0, 6000])

    def test_a_text_that_ends_early_loses_nothing_of_the_visit(self):
        """The list has it: every word of it stands in a line, with its own voice and its own time."""
        for written in ('Any weight', ''):
            with self.subTest(written=written):
                made, _ = self.at_finish(speech.noise(6), speech.noise(6, seed=1), speech.noise(6, seed=2))
                self.work(speech.InTurn(ONE, (TWO, {'text': written}), THREE))
                version = dm.TranscriptVersion.objects.get(dictation=made)
                self.assertEqual(version.text, f'{ONE.text}\n{TWO.text}\n{THREE.text}')
                self.assertEqual([(line['voice'], line['start_ms'], line['end_ms']) for line in version.segments],
                                 said(ONE, 1, 0) + said(TWO, 3, 6000) + said(THREE, 5, 12_000))
                self.assertEqual(version.counts, {'parts': 3, 'unplaced': 9 - len(written.split()), 'breaks': []})

    def test_a_word_that_only_the_text_has_is_nobodys_and_every_difference_is_counted(self):
        made, _ = self.at_finish(speech.noise(6), speech.noise(6, seed=1), speech.noise(6, seed=2))
        with self.assertLogs('dictation.worker', 'INFO') as logs:
            self.work(speech.InTurn((ONE, {'text': ONE.text.replace('hurts', f'{speech.CANARY} aches')}), TWO,
                                    (THREE, {'text': f'{THREE.text} Well.'})))
        self.assertEqual(self.talk(made)[0], [SAID_ONE[0], (2, f'My stomach {speech.CANARY} aches after meals.'),
                                              (3, 'Any weight loss?'), (4, 'None at all.'), (3, 'Good to hear.'),
                                              (5, 'One more thing, doctor.'), (None, 'Well.')])
        self.assertEqual(dm.TranscriptVersion.objects.get(dictation=made).counts['unplaced'], 4)
        first, _, third = Run.objects.filter(dictation=made).order_by('created_at')
        self.assertEqual([record.getMessage() for record in logs.records if 'words' in record.getMessage()], [
            f'dictation run {run.pk}: {count} words stand only in its text or only in its list'
            for run, count in ((first, 3), (third, 1))])  # another word in place of one: each of the two has its own
        self.assertNotIn(speech.CANARY, str(logs.output))

    def test_sealed_pieces_are_opened_and_sent_as_they_were_recorded(self):
        sounds = [speech.noise(20), speech.noise(6, seed=1)]
        with speech.sealing('on'):
            made, _ = self.at_finish(*sounds)
            self.assertEqual([file_crypto.is_sealed(blob) for blob in self.store.blobs.values()], [True] * 3)
            service = speech.InTurn(ONE, TWO)
            self.work(service)
        self.assertEqual(self.sent(service), sounds)
        self.assertEqual(len(self.talk(made)[0]), 5)

    def test_each_part_is_recorded_as_a_dictations_send_is(self):
        made, _ = self.at_finish(speech.noise(6), ('lost:8', speech.noise(7)))
        reserved = []

        def before_send(request):
            reserved.append(Run.objects.get(request_sha256=request.sha256).state)
        self.work(speech.InTurn(ONE, TWO, before_send=before_send))
        self.assertEqual(reserved, [Run.SENDING] * 2)  # each marked before anything left
        rows = house.AuditEvent.objects.filter(event__startswith='dictation.speech_').order_by('created_at')
        runs = [str(pk) for pk in Run.objects.filter(dictation=made).order_by('created_at').values_list('pk', flat=True)]
        self.assertEqual([(row.event, row.data['run']) for row in rows], [
            (event, run) for run in runs for event in ('dictation.speech_sending', 'dictation.speech_finished')])
        self.assertEqual([row.data['duration_ms'] for row in rows if 'duration_ms' in row.data], [6000, 7000])

    def test_a_second_run_of_the_job_adds_nothing(self):
        made, _ = self.at_finish(speech.noise(6))
        self.work(speech.InTurn(ONE))
        service = speech.InTurn(TWO)
        Job.objects.create(dictation=made, kind=Job.TRANSCRIBE, requested_by=self.user)
        job = self.work(service)
        self.assertEqual((job.state, 'skipped' in job.result, service.sent), (Job.SUCCEEDED, True, []))
        self.assertEqual(self.talk(made)[0], SAID_ONE)
        self.assertFalse(Job.objects.filter(dictation=made, state=Job.QUEUED).exists())
        # nor one that ran beside it, which finds the transcript only at its own end
        other, _ = self.at_finish(speech.noise(6, seed=1), speech.noise(6, seed=2))
        with self.before_part(2, lambda: ds.talk(other)):
            job = self.work(speech.InTurn(ONE))
        self.assertEqual((job.state, 'skipped' in job.result), (Job.SUCCEEDED, True))
        self.assertEqual(self.talk(other), (list(ds.TALK), []))
        self.assertFalse(Job.objects.filter(dictation=other, state=Job.QUEUED).exists())

    def test_an_answer_without_an_id_or_with_impossible_times_is_taken(self):
        for service in (speech.InTurn(ONE, transcription_id=''), speech.InTurn('times_out_of_range', script=ONE),
                        speech.InTurn('duration_longer', script=ONE)):
            with self.subTest(answer=service.turns[0], id=service.transcription_id):
                made, _ = self.at_finish(speech.noise(6))
                self.work(service)
                self.assertEqual(self.talk(made)[0], SAID_ONE)
                times = {(line['start_ms'], line['end_ms']) for line in dm.TranscriptVersion.objects.get(
                    dictation=made).segments}
                self.assertEqual(times == {(None, None)}, service.behaviour == 'times_out_of_range')  # none made up
                run = Run.objects.get(dictation=made)
                self.assertEqual(run.duration_mismatch, service.behaviour == 'duration_longer')
                # a copy the vendor may hold and no id names is counted, as a dictation's
                self.assertEqual(dm.VendorCopyDeletion.objects.filter(run_id=run.pk, no_id=True).exists(),
                                 service.transcription_id == '')

    def test_what_was_said_is_in_the_transcript_and_the_answer_and_nowhere_else(self):
        secret = fake.script_of_lines([(0, f'Good morning {speech.CANARY}.')])
        made, _ = self.at_finish(speech.noise(6), ('paused:9', speech.noise(6, seed=1)),
                                 ('lost:9', speech.noise(6, seed=2)))
        with self.assertLogs('dictation', 'DEBUG') as logs:
            self.work(speech.InTurn(secret, 'drift_keeps_id'))
            for turns in (('drift_keeps_id', 'timeout_after_send'), ('hold_auth',)):
                self.again(made, speech.InTurn(*turns, script=secret))
            jobs.release_holds(Run.ELEVENLABS, by=ds.OPERATOR, note='the key was replaced')
            self.again(made, speech.InTurn(secret))
        self.assertIn(speech.CANARY, dm.TranscriptVersion.objects.get(dictation=made).text)
        kept = [str(one) for model in (dm.DictationJob, house.AuditEvent, house.SecurityEvent, dm.DictationHold,
                                       dm.VendorCopyDeletion) for one in model.objects.values()]
        kept += [str({**row, 'response_bytes': ''}) for row in Run.objects.values()]
        kept += [str(dm.TranscriptVersion.objects.get(dictation=made).counts), *logs.output]
        self.assertGreater(len(kept), 20)
        self.assertEqual([one for one in kept if speech.CANARY in one], [])


class OverTheRoutesTests(speech.WholeSounds, DictationCase):
    """The same from the start on, over the real routes: no row of it is written by a test."""

    def test_a_visit_started_sent_finished_and_written_down(self):
        body = start_body(recorded_as='visit', everyone_agreed=visit.AGREED)
        made = Visit.objects.get(pk=self.post_json('/api/dictations', body).json()['id'])
        sounds = [speech.noise(16), speech.noise(7, seed=1), speech.noise(8, seed=2)]
        begins = {'x_dictation_presses': '0', 'x_dictation_prerolls': '0'}
        pieces = [(sounds[0][:speech.PIECE], begins), (sounds[0][speech.PIECE:], {}),
                  (sounds[1], {**begins, 'x_dictation_gap': 'paused:75'}),
                  (sounds[2], {**begins, 'x_dictation_gap': 'lost:8'})]
        for index, (sound, headers) in enumerate(pieces, 1):
            self.assertEqual(self.segment(made, index, sound, **headers).status_code, 201)
        self.assertEqual(self.finish(made, len(pieces), sum(map(len, sounds))).status_code, 200)
        service = speech.InTurn(ONE, TWO, THREE)
        with mock.patch.object(client, 'engine', return_value=service):
            worker.run_job(worker.claim_next())
        self.assertEqual([one['data'][audio.HEADER_BYTES:] for one in service.sent], sounds)
        answer = self.client.get(f'/api/dictations/{made.pk}/words').json()
        self.assertEqual(answer_problems(answer, 'words'), [])
        self.assertEqual([(line['voice'], line['start_ms'], line['end_ms']) for line in answer['lines']],
                         said(ONE, 1, 0) + said(TWO, 3, 16_000) + said(THREE, 5, 23_000))
        self.assertEqual(answer['breaks'], [{'after': 2, 'why': 'paused', 'seconds': 75, 'at_ms': 16_000},
                                            {'after': 5, 'why': 'lost', 'seconds': 8, 'at_ms': 23_000}])


class LongTakeTests(VisitSpeechCase):
    """The parts at their true length: a take over a quarter of an hour, and one as long as a visit may be."""

    def test_two_parts_cut_where_it_is_quiet_and_only_the_missing_one_sent_again(self):
        sound = bytearray(speech.noise(16 * 60 + 1))
        quiet = 7 * 60 + 41  # seconds: nineteen before the even cut
        sound[quiet * SECOND:quiet * SECOND + SECOND // 4] = bytes(SECOND // 4)
        made, _ = self.at_finish(speech.noise(6, seed=1), ('paused:30', bytes(sound)))
        first = speech.InTurn(ONE, TWO, 'busy')
        self.assertFailed(made, self.work(first), jobs.BUSY)
        _, begin, rest = self.sent(first)[:3]
        self.assertEqual(begin + rest, sound)
        self.assertTrue(quiet * SECOND <= len(begin) - SECOND // 10 and len(begin) + SECOND // 10
                        <= quiet * SECOND + SECOND // 4)  # the 200 ms around the cut are quiet
        second = speech.InTurn(THREE)
        self.again(made, second)
        self.assertEqual(self.sent(second), [rest])
        version = dm.TranscriptVersion.objects.get(dictation=made)
        self.assertEqual([(line['voice'], line['start_ms'], line['end_ms']) for line in version.segments],
                         said(ONE, 1, 0) + said(TWO, 3, 6000) + said(THREE, 5, 6000 + len(begin) // 32))
        self.assertEqual(version.counts, {'parts': 3, 'unplaced': 0, 'breaks': [  # the pause once, and none at a cut
            {'after': 2, 'why': 'paused', 'seconds': 30, 'at_ms': 6000}]})

    def test_an_hour_goes_in_four_parts_every_sample_once_and_in_order(self):
        sound = speech.noise(3600)
        digest, made = hashlib.sha256(sound).hexdigest(), self.at_finish(sound)[0]
        del sound
        heard, sizes = hashlib.sha256(), []

        def before_send(request):
            heard.update(memoryview(request.data)[audio.HEADER_BYTES:])
            sizes.append(len(request.data) - audio.HEADER_BYTES)
            service.sent.clear()  # the fake would keep the hour
        service = speech.InTurn(ONE, TWO, THREE, ONE, before_send=before_send)
        self.work(service)
        self.assertEqual((heard.hexdigest(), len(sizes)), (digest, 4))
        self.assertTrue(all(abs(size - 900 * SECOND) <= 60 * SECOND for size in sizes), sizes)
        self.assertEqual([voice for voice, _ in self.talk(made)[0]], [1, 2, 3, 4, 3, 5, 6, 7])

    def test_the_sound_of_one_part_at_a_time_is_held(self):
        """Sealed, for then every reading makes a piece's bytes anew, as a disk does: this store hands out its own."""
        def most(takes) -> int:
            self.at_finish(*(speech.noise(20, seed=seed) for seed in range(takes)))
            service = speech.InTurn(ONE, before_send=lambda request: service.sent.clear())  # the fake would keep it all
            tracemalloc.start()
            try:
                self.work(service)
                return tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
        with speech.sealing('on'):
            two, eight = most(2), most(8)
        self.assertGreater(two, 20 * SECOND)
        self.assertLess(eight, two + 20 * SECOND)


class WaitsTests(SimpleTestCase):
    def test_a_busy_service_is_asked_again_after_five_seconds_and_after_fifteen_more(self):
        self.assertEqual(worker.BUSY_WAITS, (5, 15))  # every other test here has them taken away, or its own


class PartFailsTests(VisitSpeechCase):
    """The first part is written down and paid for; what comes of the visit when its second is not."""

    def setUp(self):
        super().setUp()
        self.sounds = [speech.noise(6, seed=seed) for seed in range(3)]

    def visit_failed(self, *turns, **more):
        """A visit of two takes, the first heard, the second answered with ``turns``: (the visit, its job, the service)."""
        made, _ = self.at_finish(self.sounds[0], ('paused:30', self.sounds[1]))
        service = speech.InTurn(ONE, *turns, **more)
        return made, self.work(service), service

    def assertOnlyTheSecondSent(self, made, service):
        self.assertEqual(self.sent(service), [self.sounds[1]])
        self.assertEqual(self.talk(made), (SAID_ONE + [(3, 'Any weight loss?'), (4, 'None at all.'), (3, 'Good to hear.')],
                                           [{'after': 2, 'why': 'paused', 'seconds': 30, 'at_ms': 6000}]))

    def test_each_way_to_fail_once_and_try_again_sends_the_missing_part_alone(self):
        for turns, kind, sends in (
                (('busy',), jobs.BUSY, 3), (('unavailable_503',), jobs.BUSY, 3),
                (('busy', 'server_500'), jobs.FAILED_KIND, 2), (('server_500',), jobs.FAILED_KIND, 1),
                (('drift_keeps_id',), jobs.UNREADABLE, 1), (('bad_json',), jobs.UNREADABLE, 1),
                (('too_large',), jobs.UNREADABLE, 1), (('refused_audio',), jobs.DOCUMENT, 1),
                (('refused_422',), jobs.DOCUMENT, 1), (('not_sent',), jobs.UNAVAILABLE, 1),
                (('timeout_after_send',), jobs.UNKNOWN_KIND, 1), (('gateway_502',), jobs.UNKNOWN_KIND, 1),
                (('raised_after_send',), jobs.UNKNOWN_KIND, 1)):
            with self.subTest(turns=turns):
                made, job, service = self.visit_failed(*turns)
                self.assertFailed(made, job, kind)
                self.assertEqual(self.sent(service), [self.sounds[0]] + [self.sounds[1]] * sends)
                self.assertEqual(len(self.runs(made)), 1 + sends)  # each send a run of its own
                following = speech.InTurn(TWO)
                self.again(made, following)
                self.assertOnlyTheSecondSent(made, following)

    def test_busy_twice_and_then_heard_needs_nobody(self):
        with mock.patch.object(worker, 'BUSY_WAITS', (5, 15)), mock.patch.object(worker.time, 'sleep') as slept:
            made, job, service = self.visit_failed('busy', 'unavailable_503', TWO)
        self.assertEqual([call.args for call in slept.call_args_list], [(5,), (15,)])
        self.assertEqual((job.state, self.runs(made)), (Job.SUCCEEDED, [Run.SUCCEEDED, Run.FAILED, Run.FAILED,
                                                                        Run.SUCCEEDED]))

    def test_a_refusal_of_our_own_is_not_asked_again(self):
        made, _ = self.at_finish(self.sounds[0])
        jobs.reserve_run(made, Run.TRANSCRIBE, 0)  # another send of it is in flight
        service = speech.InTurn(ONE)
        with mock.patch.object(worker.time, 'sleep') as slept:
            self.assertFailed(made, self.work(service), jobs.BUSY)
        self.assertEqual((service.sent, slept.call_count), ([], 0))

    def test_a_part_that_twice_brought_nothing_is_passed_over(self):
        for once, twice in itertools.product(('drift_keeps_id', 'refused_audio'), repeat=2):
            with self.subTest(once=once, twice=twice):
                made, _ = self.at_finish(self.sounds[0], ('paused:30', self.sounds[1][:-900]), self.sounds[2])
                self.work(speech.InTurn(ONE, once))
                self.again(made, speech.InTurn('busy'))  # in between, which counts for nothing
                service = speech.InTurn(twice, THREE)
                self.again(made, service)
                self.assertEqual(self.sent(service), [self.sounds[1][:-900], self.sounds[2]])  # and it goes on
                lines, breaks = self.talk(made)
                self.assertEqual(lines, SAID_ONE + [(3, 'One more thing, doctor.')])
                self.assertEqual(breaks, [{'after': 2, 'why': 'paused', 'seconds': 30, 'at_ms': 6000},
                                          {'after': 2, 'why': 'unread', 'seconds': 6, 'at_ms': 6000}])
                self.assertEqual(dm.TranscriptVersion.objects.get(dictation=made).counts['parts'], 3)

    def test_a_visit_of_which_no_part_could_be_written_down(self):
        made, _ = self.at_finish(self.sounds[0], self.sounds[1])
        self.assertFailed(made, self.work(speech.InTurn('drift_keeps_id')), jobs.UNREADABLE)
        self.assertFailed(made, self.again(made, speech.InTurn('drift_keeps_id')), jobs.UNREADABLE)  # the second, once
        self.assertFailed(made, self.again(made, speech.InTurn('refused_audio')), jobs.DOCUMENT)  # and twice: none is left
        service = speech.InTurn(ONE)
        self.assertFailed(made, self.again(made, service), jobs.DOCUMENT)
        self.assertEqual(service.sent, [])  # neither is paid for a third time

    def test_a_hold_stops_it_until_it_is_released(self):
        made, job, _ = self.visit_failed('hold_auth')
        self.assertFailed(made, job, jobs.HOLD)
        service = speech.InTurn(TWO)
        self.assertFailed(made, self.again(made, service), jobs.HOLD)
        self.assertEqual(service.sent, [])
        jobs.release_holds(Run.ELEVENLABS, by=ds.OPERATOR, note='the key was replaced')
        self.again(made, service)
        self.assertOnlyTheSecondSent(made, service)

    def test_its_own_ceiling_stops_it_and_not_a_dictations(self):
        worst = pricing.worst_case_units(6, pricing.RATES[0])
        paid = pricing.cost_units(6, pricing.RATES[0])
        with override_settings(DICTATION_CEILING_USD='0', VISIT_CEILING_USD=f'0.{paid + worst - 1:08d}'):
            made, job, service = self.visit_failed(TWO, bills=True)
            self.assertFailed(made, job, jobs.CEILING)
            self.assertEqual(self.sent(service), [self.sounds[0]])
        with override_settings(DICTATION_CEILING_USD='0', VISIT_CEILING_USD=f'0.{paid + worst:08d}'):
            service = speech.InTurn(TWO, bills=True)
            self.again(made, service)
            self.assertOnlyTheSecondSent(made, service)

    def test_an_outcome_nobody_knows_holds_no_visit_back_and_stays_for_the_operator(self):
        made, job, _ = self.visit_failed('timeout_after_send', bills=True)
        lost = Run.objects.get(dictation=made, state=Run.UNKNOWN)
        self.assertEqual(jobs.held_units(lost), pricing.worst_case_units(6, pricing.RATES[0]))  # counted at its worst
        self.assertEqual(jobs.reserve_run(made, Run.WRITE_NOTE, 0).state, Run.RESERVED)  # nor a step of the agents
        with self.assertRaises(jobs.SendInFlight):  # one in flight still does
            jobs.reserve_run(made, Run.TRANSCRIBE, 0)
        held = jobs.held_units(lost)
        self.assertIsNotNone(jobs.reconcile(lost.pk, by=ds.OPERATOR, note='looked at the vendor history'))
        self.assertEqual(jobs.held_units(Run.objects.get(pk=lost.pk)), held)  # it gives nothing of the limit back
        alone = ds.dictation(self.membership, state=Visit.TRANSCRIBING)
        Run.objects.create(dictation=alone, purpose=Run.TRANSCRIBE, account=Run.ELEVENLABS, state=Run.UNKNOWN,
                           worst_case_units=0)
        with self.assertRaises(jobs.ReconcileFirst):  # a dictation waits, as it always has
            jobs.reserve_run(alone, Run.TRANSCRIBE, 0)

    def test_a_visit_nobody_agreed_to_is_never_sent_to_the_vendor(self):
        for agreed, sends in (({'agreed_at': None}, 0), ({}, 1)):
            with self.subTest(agreed=not agreed):
                made, _ = self.at_finish(self.sounds[0], **agreed)
                service = speech.InTurn(ONE)
                service.calls_vendor = True
                job = self.work(service)
                self.assertEqual(len(service.sent), sends)
                if not sends:
                    self.assertFailed(made, job, jobs.UNAVAILABLE)

    def test_nothing_is_built_for_another_engine(self):
        made, _ = self.at_finish(self.sounds[0])
        service = speech.InTurn(ONE)
        with override_settings(SPEECH_ENGINE='scribe_v3'):
            self.assertFailed(made, self.work(service), jobs.UNAVAILABLE)
        self.assertEqual((service.sent, self.runs(made)), ([], []))


class LittleSoundTests(VisitSpeechCase):
    def test_a_visit_on_which_nothing_was_said(self):
        made, _ = self.at_finish(speech.noise(6), ('lost:3', speech.noise(6, seed=1)))
        self.assertFailed(made, self.work(speech.InTurn('empty')), jobs.NOTHING)
        self.assertEqual(self.runs(made), [Run.SUCCEEDED] * 2)
        service = speech.InTurn(ONE)
        self.assertFailed(made, self.again(made, service), jobs.NOTHING)
        self.assertEqual(service.sent, [])

    def test_a_part_without_a_word_leaves_no_line_and_no_break(self):
        made, _ = self.at_finish(speech.noise(6), speech.noise(6, seed=1), ('paused:4', speech.noise(6, seed=2)))
        self.work(speech.InTurn(ONE, 'empty', TWO))
        version = dm.TranscriptVersion.objects.get(dictation=made)
        self.assertEqual(version.text, f'{ONE.text}\n{TWO.text}')
        self.assertEqual([(line['voice'], line['start_ms'], line['end_ms']) for line in version.segments],
                         said(ONE, 1, 0) + said(TWO, 3, 12_000))
        self.assertEqual(version.counts, {'parts': 3, 'unplaced': 0, 'breaks': [
            {'after': 2, 'why': 'paused', 'seconds': 4, 'at_ms': 12_000}]})

    def test_silence_beside_a_part_passed_over_is_not_called_nothing(self):
        made, _ = self.at_finish(speech.noise(6), speech.noise(6, seed=1))
        self.work(speech.InTurn('empty', 'drift_keeps_id'))
        self.assertFailed(made, self.again(made, speech.InTurn('drift_keeps_id')), jobs.DOCUMENT)

    def test_where_the_service_heard_less_than_it_was_sent_the_rest_is_told(self):
        """What it heard is kept, and the break stands where its answer ends, or its last word where that is later."""
        first, second, third = (speech.noise(6, seed=seed) for seed in range(3))
        for script, covers, ends, seconds in (
                (THREE, 3.5, 3500, 3), (THREE, 4.999, 4999, 2), (THREE, 5, None, 0), (THREE, None, None, 0),
                (THREE, 0, 1760, 5), (ONE, 3.5, 4455, 2)):
            with self.subTest(script=script.text, covers=covers):
                made, _ = self.at_finish(first, second, ('paused:4', third))
                self.work(speech.InTurn(TWO, (script, {'audio_duration_secs': covers}), TWO))
                lines, breaks = self.talk(made)
                self.assertEqual(' '.join(said for _, said in lines), f'{TWO.text} {script.text} {TWO.text}')
                after = len(lines) - 3
                rest = [{'after': after, 'why': 'unread', 'seconds': seconds, 'at_ms': 6000 + ends}] if ends else []
                self.assertEqual(breaks, rest + [{'after': after, 'why': 'paused', 'seconds': 4, 'at_ms': 12_000}])
                runs = Run.objects.filter(dictation=made).order_by('created_at')
                self.assertEqual([run.duration_mismatch for run in runs], [False, bool(ends), False])

    def test_silence_of_which_the_service_heard_only_a_part_is_not_called_nothing(self):
        made, _ = self.at_finish(speech.noise(6), speech.noise(6, seed=1))
        service = speech.InTurn(('empty', {'audio_duration_secs': 3.5}), 'empty')
        self.assertFailed(made, self.work(service), jobs.DOCUMENT)

    def test_less_than_the_shortest_sound_is_not_sent(self):
        made, _ = self.at_finish(speech.noise(0.09))
        service = speech.InTurn(ONE)
        self.assertFailed(made, self.work(service), jobs.NOTHING)
        self.assertEqual((service.sent, self.runs(made)), ([], []))
        made, _ = self.at_finish(speech.noise(6), ('lost:20', speech.noise(0.09)), ('paused:4', speech.noise(0.1)))
        self.work(speech.InTurn(ONE, THREE))
        lines, breaks = self.talk(made)
        self.assertEqual(lines, SAID_ONE + [(3, 'One more thing, doctor.')])
        self.assertEqual(breaks, [{'after': 2, 'why': 'lost', 'seconds': 20, 'at_ms': 6000},  # its gap is told all the same
                                  {'after': 2, 'why': 'paused', 'seconds': 4, 'at_ms': 6090}])
        self.assertEqual(dm.TranscriptVersion.objects.get(dictation=made).counts['parts'], 2)


class BetweenPartsTests(VisitSpeechCase):
    def setUp(self):
        super().setUp()
        self.sounds = [speech.noise(6, seed=seed) for seed in range(2)]
        self.made, _ = self.at_finish(*self.sounds)
        self.service = speech.InTurn(ONE, TWO)

    def close(self):
        house.Workspace.objects.filter(pk=self.workspace.pk).update(closed_at=self.now)

    def test_discarded_nothing_more_is_sent(self):
        def discarded(files_too):
            sweeps.discard(self.made, self.user)
            if files_too:
                self.store.blobs.clear()
        for files_too in (False, True):
            with self.subTest(files_too=files_too), self.before_part(2, lambda: discarded(files_too)):
                self.assertIsNone(self.work(self.service))
                self.assertEqual(self.sent(self.service), [self.sounds[0]])
                self.assertEqual((Visit.objects.count(), dm.TranscriptVersion.objects.count(), Job.objects.count()),
                                 (0, 0, 0))
            self.made, _ = self.at_finish(*self.sounds)
            self.service = speech.InTurn(ONE, TWO)

    def test_discarded_while_the_last_part_is_read_nothing_is_stored(self):
        lines_of = contract.lines_of

        def discarded_at_the_last(text, words):
            if len(self.service.sent) == 2:
                sweeps.discard(self.made, self.user)
            return lines_of(text, words)
        with mock.patch.object(contract, 'lines_of', side_effect=discarded_at_the_last), \
                self.assertNoLogs('dictation.worker', 'ERROR'):
            self.assertIsNone(self.work(self.service))
        self.assertEqual((Visit.objects.count(), dm.TranscriptVersion.objects.count(), Job.objects.count()), (0, 0, 0))

    def test_its_practice_closed_nothing_more_is_sent(self):
        with self.before_part(2, self.close):
            self.assertFailed(self.made, self.work(self.service), jobs.UNAVAILABLE)
        self.assertEqual(self.sent(self.service), [self.sounds[0]])

    def test_its_practice_closed_while_it_waits_for_the_service_nothing_more_is_sent(self):
        service = speech.InTurn(ONE, 'busy')
        with mock.patch.object(worker.time, 'sleep', side_effect=lambda seconds: self.close()):
            self.assertFailed(self.made, self.work(service), jobs.UNAVAILABLE)
        self.assertEqual(self.sent(service), self.sounds)

    def test_switched_off_nothing_more_is_sent_and_on_again_it_goes_on_where_it_was(self):
        with self.before_part(2, lambda: ds.set_access(self.workspace, False)), mock.patch.object(worker.time, 'sleep'):
            job = self.work(self.service)
        self.assertEqual((job.state, job.attempts, self.sent(self.service)), (Job.QUEUED, 0, [self.sounds[0]]))
        self.assertIsNone(worker.claim_next())
        ds.set_access(self.workspace, True)
        self.work(self.service)
        self.assertEqual(self.sent(self.service), self.sounds)
        self.assertEqual(len(self.talk(self.made)[0]), 5)

    def test_no_slot_free_it_waits_and_goes_on_where_it_was(self):
        take, slots = worker._take_slot, iter(('the first part has one', None))

        def one_slot():
            if next(slots):
                return take()
            raise jobs.Requeue('every dictation send slot is in use')
        with mock.patch.object(worker, '_take_slot', side_effect=one_slot), mock.patch.object(worker.time, 'sleep'):
            job = self.work(self.service)
        self.assertEqual((job.state, job.attempts, self.runs(self.made)), (Job.QUEUED, 0, [Run.SUCCEEDED]))
        self.work(self.service)
        self.assertEqual(self.sent(self.service), self.sounds)
        self.assertEqual(len(self.talk(self.made)[0]), 5)


class KilledTests(VisitSpeechCase):
    """The worker's process ends in the middle of a visit; the sweep of the next one's start finds its job."""

    class Killed(BaseException):
        pass

    def setUp(self):
        super().setUp()
        self.sounds = [speech.noise(6, seed=seed) for seed in range(3)]
        self.made, self.job = self.at_finish(*self.sounds)

    def killed(self, *_args):
        raise self.Killed

    def dies(self, service, act=None, part=2):
        with self.assertRaises(self.Killed), act or self.before_part(part, self.killed):
            self.work(service)
        self.assertEqual(worker.mark_stale(now=self.now, startup=True)['jobs'], 1)
        self.job.refresh_from_db()
        self.made.refresh_from_db()

    def test_after_the_first_part_was_paid_the_rest_is_sent_by_itself(self):
        self.dies(speech.InTurn(ONE))
        self.assertEqual((self.job.state, self.made.state), (Job.QUEUED, Visit.TRANSCRIBING))
        service = speech.InTurn(TWO, THREE)
        self.work(service)
        self.assertEqual(self.sent(service), self.sounds[1:])
        self.assertEqual(self.talk(self.made)[0][:2], SAID_ONE)

    def test_a_visit_that_kills_it_each_time_does_not_come_back_for_ever(self):
        """Each time the sweep queues it again it goes on from the answers it has; after the third it is the doctor's."""
        for part, sends, state in ((2, 1, Job.QUEUED), (3, 1, Job.QUEUED), (3, 0, Job.FAILED)):
            service = speech.InTurn(ONE)
            self.dies(service, part=part)
            self.assertEqual((len(service.sent), self.job.state), (sends, state))
        self.assertEqual((self.job.attempts, self.made.state, self.made.failure_kind),
                         (worker.STAGE_RUNS, Visit.FAILED, jobs.FAILED_KIND))
        service = speech.InTurn(THREE)
        self.again(self.made, service)
        self.assertEqual(self.sent(service), self.sounds[2:])
        self.assertEqual(len(self.talk(self.made)[0]), 5)

    def test_a_part_that_had_not_left_is_sent_by_itself(self):
        mark, marked = jobs.mark_sending, itertools.count(1)

        def killed_at_the_second(run, **more):
            return mark(run, **more) if next(marked) == 1 else self.killed()
        self.dies(speech.InTurn(ONE), mock.patch.object(jobs, 'mark_sending', side_effect=killed_at_the_second))
        self.assertEqual((self.runs(self.made), self.job.state), ([Run.SUCCEEDED, Run.NOT_SENT], Job.QUEUED))
        service = speech.InTurn(TWO, THREE)
        self.work(service)
        self.assertEqual(self.sent(service), self.sounds[1:])

    def test_while_a_part_was_on_its_way_nothing_is_sent_again_by_itself(self):
        def before_send(request):
            if len(service.sent) == 2:
                raise self.Killed
        service = speech.InTurn(ONE, before_send=before_send)
        self.dies(service, contextlib.nullcontext())
        self.assertEqual((self.job.state, self.made.state, self.made.failure_kind),
                         (Job.UNKNOWN, Visit.FAILED, jobs.UNKNOWN_KIND))
        service = speech.InTurn(TWO, THREE)
        self.again(self.made, service)
        self.assertEqual(self.sent(service), self.sounds[1:])

    def test_nor_where_it_ended_before_it_could_say_that_an_outcome_is_not_known(self):
        self.dies(speech.InTurn(ONE, 'timeout_after_send'), mock.patch.object(worker, '_fail', side_effect=self.killed))
        self.assertEqual(self.runs(self.made), [Run.SUCCEEDED, Run.UNKNOWN])
        self.assertEqual((self.job.state, self.made.state), (Job.FAILED, Visit.FAILED))

    def test_nor_where_an_answer_had_brought_nothing_and_it_ended_before_it_could_say_so(self):
        """The visit ends as if the worker had lived; the part is sent again when the doctor asks for it."""
        for turn, kind in (('drift_keeps_id', jobs.UNREADABLE), ('refused_audio', jobs.DOCUMENT),
                           ('server_500', jobs.FAILED_KIND)):
            with self.subTest(turn=turn):
                self.dies(speech.InTurn(ONE, turn), mock.patch.object(worker, '_fail', side_effect=self.killed))
                self.assertEqual((self.job.state, self.made.state), (Job.QUEUED, Visit.TRANSCRIBING))
                service = speech.InTurn(TWO, THREE)
                self.assertFailed(self.made, self.work(service), kind)
                self.assertEqual(service.sent, [])
                self.again(self.made, service)
                self.assertEqual(self.sent(service), self.sounds[1:])
                self.made, self.job = self.at_finish(*self.sounds)

    def test_a_part_that_its_job_passed_over_stays_so(self):
        self.work(speech.InTurn(ONE, 'drift_keeps_id'))
        Visit.objects.filter(pk=self.made.pk).update(state=Visit.TRANSCRIBING, failure_kind='')
        self.job = Job.objects.create(dictation=self.made, kind=Job.TRANSCRIBE, requested_by=self.user)
        self.dies(speech.InTurn('refused_audio'), part=3)  # its second, so the job went on to the next
        service = speech.InTurn(THREE)
        self.work(service)
        self.assertEqual(self.sent(service), self.sounds[2:])
        self.assertEqual([one['why'] for one in self.talk(self.made)[1]], ['unread'])

    def test_a_part_it_was_waiting_to_ask_for_again_is_asked_for_again(self):
        self.dies(speech.InTurn(ONE, 'busy'), mock.patch.object(worker.time, 'sleep', side_effect=self.killed))
        service = speech.InTurn(TWO, THREE)
        self.work(service)
        self.assertEqual(self.sent(service), self.sounds[1:])


class StoredSoundTests(VisitSpeechCase):
    def setUp(self):
        super().setUp()
        self.sounds = [speech.noise(20, seed=seed) for seed in range(2)]
        self.made, _ = self.at_finish(self.sounds[0], ('paused:30', self.sounds[1]))
        self.pieces = dm.AudioSegment.objects.filter(dictation=self.made).order_by('index')

    def test_a_piece_that_is_missing_or_not_as_it_was_stored_is_never_sent(self):
        blob = (str(self.made.pk), self.pieces[2].stored_name)  # the second take's first piece
        whole = self.store.blobs[blob]
        for wrong in ({blob: b'\x07' + whole[1:]}, {}):
            with self.subTest(wrong=bool(wrong)):
                self.store.blobs.pop(blob)
                self.store.blobs.update(wrong)
                self.assertFailed(self.made, self.again(self.made, speech.InTurn(ONE)), jobs.STORAGE)
                self.store.blobs[blob] = whole
        self.assertEqual(self.runs(self.made), [Run.SUCCEEDED])  # the first take alone was sent, and once
        service = speech.InTurn(TWO)
        self.again(self.made, service)
        self.assertEqual(self.sent(service), self.sounds[1:])

    def test_the_pieces_are_read_by_their_number_not_as_they_came(self):
        late = self.pieces[1]
        late.delete()
        late.save()  # sent once more after the others: its row is the newest
        self.assertEqual([piece.index for piece in self.pieces.order_by('pk')], [1, 3, 4, 2])
        service = speech.InTurn(ONE, TWO)
        self.work(service)
        self.assertEqual(self.sent(service), self.sounds)

    def test_pieces_that_do_not_make_the_recording_are_never_sent(self):
        hole = self.pieces[1]
        for change, back in (({'index': 9}, {'index': 2}), ({'size': hole.size - 2}, {'size': hole.size}),
                             ({'size': hole.size - 1}, {'size': hole.size})):
            with self.subTest(change=change):
                service = speech.InTurn(ONE)
                dm.AudioSegment.objects.filter(pk=hole.pk).update(**change)
                self.assertFailed(self.made, self.again(self.made, service), jobs.STORAGE)
                self.assertEqual(service.sent, [])
                dm.AudioSegment.objects.filter(pk=hole.pk).update(**back)

    def test_a_visit_that_has_lost_a_piece_is_never_sent_and_is_not_called_silent(self):
        for left in (3, 0):  # of four: the last one gone, then every one
            with self.subTest(left=left):
                dm.AudioSegment.objects.filter(dictation=self.made, index__gt=left).delete()
                service = speech.InTurn(ONE)
                self.assertFailed(self.made, self.again(self.made, service), jobs.STORAGE)
                self.assertEqual(service.sent, [])

    def test_the_first_take_needs_no_press_and_what_was_lost_before_it_is_told(self):
        another, _ = self.at_finish(self.sounds[0], ('paused:30', self.sounds[1]))
        lost = {'after': 0, 'why': 'lost', 'seconds': 5, 'at_ms': 0}
        for made, gap, before in ((self.made, '', []), (another, 'lost:5', [lost])):
            with self.subTest(gap=gap):
                dm.AudioSegment.objects.filter(dictation=made, index=1).update(presses='', gap=gap)
                service = speech.InTurn(ONE, TWO)
                self.work(service)
                self.assertEqual(self.sent(service), self.sounds)
                self.assertEqual(self.talk(made)[1],
                                 [*before, {'after': 2, 'why': 'paused', 'seconds': 30, 'at_ms': 20_000}])

    def test_a_gap_is_told_also_where_its_piece_names_no_press(self):
        dm.AudioSegment.objects.filter(pk=self.pieces[2].pk).update(presses='')
        service = speech.InTurn(ONE, TWO)
        self.work(service)
        self.assertEqual(self.sent(service), self.sounds)
        self.assertEqual(self.talk(self.made)[1], [{'after': 2, 'why': 'paused', 'seconds': 30, 'at_ms': 20_000}])

    def test_a_visit_an_earlier_release_joined_goes_in_the_same_parts(self):
        """It wrote its one WAV and took the pieces away; their rows still say where a take began and after what."""
        worker._the_wav(self.made, now=self.now)
        self.made.refresh_from_db()
        self.assertEqual((bool(self.made.wav_name), len(self.store.blobs)), (True, 1))
        first, service, whole = self.pieces[0], speech.InTurn(ONE, TWO), dict(self.store.blobs)
        dm.AudioSegment.objects.filter(pk=first.pk).update(size=first.size - 2)  # then the WAV is not of these pieces
        self.assertFailed(self.made, self.work(service), jobs.STORAGE)
        dm.AudioSegment.objects.filter(pk=first.pk).update(size=first.size)
        self.store.blobs.update({name: blob[:-1] + b'\x07' for name, blob in whole.items()})  # nor is it one gone bad
        self.assertFailed(self.made, self.again(self.made, service), jobs.STORAGE)
        self.assertEqual(service.sent, [])
        self.store.blobs.update(whole)
        self.again(self.made, service)
        self.assertEqual(self.sent(service), self.sounds)
        self.assertEqual(self.talk(self.made)[1], [{'after': 2, 'why': 'paused', 'seconds': 30, 'at_ms': 20_000}])
