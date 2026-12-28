"""A visit recorded whole, doctor and patient together (DA-21): what dictation.visit says of one and not of a dictation,
its start (nobody's visit begins before its doctor confirmed that everyone in the room was asked and said yes), its row
in the list and its detail, what was said on it (/words), the pieces its recording is sent in, its Finish and its sound,
every request in every state, who gets nothing of it, its note signed and the record of the coded document that note
becomes, and what is still owed before a real patient's. A dictation stays what it was. Synthetic data only."""
from __future__ import annotations

import hashlib
import io
import json
import sys
import uuid
import wave
import zipfile
from pathlib import Path
from unittest import mock

from django.apps import apps
from django.conf import settings
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from pypdf import PdfReader

from cptstudio import urls
from dictation import compose, owed, printzone, reads, views, views_note, visit
from dictation import models as dm
from dictation.agents import note as notes
from studio import client_contract, customer, models, read_audit
from tests import dictation_agent_support as das
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests.support import operator as operators
from tests.test_admin_console import use_throttle
from tests.test_dictation_api import (CONTRACT, NOT_FOUND, DictationCase, answer_problems, doctor_client, pcm,
                                      shape_problems, start_body, typed, with_files, with_wav)
from tests.test_dictation_review import ReviewCase
from tests.test_frontend import PLAIN_STATIC
from tests.test_second_factor import Clock

sys.path.insert(0, str(Path(settings.BASE_DIR) / 'ops'))
import scan_dictation  # noqa: E402

BREAKS = [{'after': 6, 'why': 'paused', 'seconds': 75, 'at_ms': 6900},
          {'after': 6, 'why': 'unread', 'seconds': 40, 'at_ms': 6900},
          {'after': 12, 'why': 'lost', 'seconds': 8, 'at_ms': 12900}]
PIECE = b'\x00\x01' * 240_000  # fifteen seconds, the most a piece holds


def scanned(answer, *said) -> list:
    """What the scan of a page's answer finds in it, but for the one key every dictation's answer has always had."""
    return [hit for hit in scan_dictation.scan_answer(answer, said) if hit.get('match') != 'failure_kind']


def visit_body(**changes) -> dict:
    return start_body(**{'recorded_as': 'visit', 'everyone_agreed': visit.AGREED, **changes})


class VisitTests(TestCase):
    """dictation.visit, the one place that knows what a visit is."""

    def setUp(self):
        self.ws = ds.practice()
        _, self.membership = ds.reviewer(self.ws)

    def test_what_holds_for_a_visit_and_for_a_dictation(self):
        whole, alone = ds.visit(self.membership), ds.dictation(self.membership)
        self.assertEqual([(visit.is_visit(one), visit.max_seconds(one), visit.max_pieces(one), visit.ceiling_usd(one))
                          for one in (whole, alone)], [(True, 3600, 480, '12'), (False, 900, 60, '3')])
        self.assertEqual((visit.agreed(whole), visit.agreed(alone)), (True, True))
        whole.agreed_at = None  # no start leaves one so
        self.assertFalse(visit.agreed(whole))
        self.assertGreaterEqual(visit.VISIT_PIECES * 15, settings.VISIT_MAX_SECONDS)

    def test_the_words_of_a_visit_are_the_machines_line_by_line_with_their_voices(self):
        made = ds.visit(self.membership, state=dm.Dictation.WRITING, breaks=BREAKS)
        version, lines = visit.words_of(made)
        self.assertEqual((version.kind, version.run, version.words), (dm.TranscriptVersion.MACHINE, None, []))
        self.assertEqual([(one['voice'], one['text']) for one in lines], list(ds.TALK))
        self.assertEqual(lines[1], {'label': 'S2', 'voice': 1, 'start_ms': 2000, 'end_ms': 2900,
                                    'text': 'How has the heartburn been since we started the omeprazole?'})
        self.assertEqual(visit.breaks(version), BREAKS)

    def test_a_dictation_has_words_only_once_its_doctor_confirmed_them(self):
        made = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED)
        machine = dm.TranscriptVersion.objects.create(dictation=made, kind=dm.TranscriptVersion.MACHINE, text='Heard.',
                                                      sha256=ds.sha('Heard.'))
        self.assertEqual(visit.words_of(made), (None, []))
        confirmed = dm.TranscriptVersion.objects.create(
            dictation=made, kind=dm.TranscriptVersion.DOCTOR, text='Said.', sha256=ds.sha('Said.'),
            segments=[{'label': 'S1', 'text': 'Said.', 'start_ms': None, 'end_ms': None}])
        self.assertEqual(visit.words_of(made), (confirmed, [
            {'label': 'S1', 'text': 'Said.', 'voice': None, 'start_ms': None, 'end_ms': None}]))
        self.assertEqual((visit.breaks(machine), visit.breaks(confirmed)), ([], []))
        self.assertEqual(visit.words_of(ds.visit(self.membership)), (None, []))  # and a visit once it is written down

    def test_words_a_doctor_confirmed_go_before_the_machines_on_a_visit_too(self):
        """The page of an earlier release asked for that confirmation, whatever was recorded."""
        made = ds.visit(self.membership, state=dm.Dictation.WRITING)
        confirmed = dm.TranscriptVersion.objects.create(
            dictation=made, kind=dm.TranscriptVersion.DOCTOR, text='Said.', sha256=ds.sha('Said.'),
            segments=[{'label': 'S1', 'text': 'Said.', 'start_ms': None, 'end_ms': None}])
        self.assertEqual(visit.words_of(made)[0], confirmed)

    def test_the_digest_is_of_the_words_the_voices_and_the_breaks(self):
        segment = {'label': 'S1', 'char_start': 0, 'char_end': 5, 'start_ms': 0, 'end_ms': 900, 'voice': 1}
        made = visit.transcript_row('Aloud', [segment], [], parts=1)
        self.assertEqual(made, visit.transcript_row('Aloud', [dict(segment)], [], parts=2) | {'counts': made['counts']})
        self.assertEqual(made['counts'], {'parts': 1, 'breaks': []})
        others = (('Aloue', [segment], []), ('Aloud', [{**segment, 'voice': 2}], []),
                  ('Aloud', [{**segment, 'end_ms': 901}], []), ('Aloud', [segment], BREAKS[:1]))
        self.assertEqual(len({made['sha256'], *(visit.transcript_row(*one)['sha256'] for one in others)}), 5)

    def test_what_the_page_is_told_is_the_contracts(self):
        told = visit.page_data()
        self.assertEqual(shape_problems(told, {'ref': 'visit_page'}), [])
        self.assertEqual((told['open'], told['seconds'], told['pieces'], told['agreed']),
                         (True, 3600, 480, 'visit-agreed-1'))
        self.assertIn(f'{settings.DICTATION_AUDIO_KEEP_DAYS} days after you sign', told['if_asked'])
        self.assertIn('must keep all its records for now, the sound too.', told['if_asked_held'])  # under a legal hold
        self.assertNotIn('delete', told['if_asked_held'])
        self.assertEqual(scanned(told), [])

    def test_the_lengths_told_are_this_installations(self):
        with override_settings(VISIT_MAX_SECONDS=1800, DICTATION_AUDIO_KEEP_DAYS=7):
            told = visit.page_data()
        self.assertEqual((told['seconds'], ' deleted 7 days after you sign' in told['if_asked']), (1800, True))

    def test_what_everybody_agreed_to_stands_under_its_name(self):
        """agreed_words is the stored proof of the wording that was ticked, after the words said to the room and before
        those said on the recording: whoever changes one of the three gives AGREED another name, and this test that name
        with their digest."""
        told = visit.page_data()
        words = '\n'.join([told['agreed_text'], told['say_first'], told['say_on']])
        self.assertEqual((told['agreed'], hashlib.sha256(words.encode()).hexdigest()),
                         ('visit-agreed-1', 'e08a976da366f348cf1a32b3a45ccb867b351f780804385fe5e66b71cd4ee84f'))

    def test_a_real_patients_visit_waits_for_what_is_owed(self):
        self.assertTrue(owed.VISIT)
        self.assertTrue(visit.open_now())
        with override_settings(SYNTHETIC_ONLY=False):
            self.assertFalse(visit.open_now())
            with mock.patch.object(owed, 'VISIT', ()):
                self.assertTrue(visit.open_now())


class StartTests(DictationCase):
    def start(self, body, status, **more):
        response = self.post_json('/api/dictations', body, **more)
        self.assertEqual(response.status_code, status, response.content[:300])
        return response.json()

    def test_a_visit_keeps_who_confirmed_what_and_when(self):
        for how in ({}, {'auto': True, 'template_id': None, 'template_version': None}):
            with self.subTest(how=how):
                body = {key: value for key, value in visit_body(**how).items() if value is not None}
                answer = self.start(body, 201)
                self.assertEqual(answer_problems(answer, 'start'), [])
                made = dm.Dictation.objects.get(pk=answer['id'])
                self.assertEqual((made.recorded_as, made.agreed_words, made.agreed_at), ('visit', 'visit-agreed-1',
                                                                                        made.attested_at))
                told = models.AuditEvent.objects.get(event='dictation.started', data__dictation=answer['id']).data
                self.assertEqual((told['recorded_as'], told['agreed']), ('visit', 'visit-agreed-1'))

    def test_no_visit_starts_before_everyone_agreed(self):
        writes = models.AuditEvent.objects.count()
        for given in (None, True, '', 'true', 'visit-agreed-0', ['visit-agreed-1']):
            with self.subTest(everyone_agreed=given):
                self.assertRefusedWith(self.post_json('/api/dictations', visit_body(everyone_agreed=given)), 400,
                                       'agreement_required')
        body = visit_body()
        del body['everyone_agreed']
        self.assertRefusedWith(self.post_json('/api/dictations', body), 400, 'agreement_required')
        self.assertRefusedWith(self.post_json('/api/dictations', visit_body(synthetic_attestation=False)), 400,
                               'attestation_required')
        self.assertEqual((dm.Dictation.objects.count(), models.AuditEvent.objects.count()), (0, writes))

    def test_what_is_recorded_is_one_of_two_words(self):
        for given in (None, '', 'Visit', 'visits', 1, True, ['visit'], {'visit': 1}):
            with self.subTest(recorded_as=given):
                self.assertRefusedWith(self.post_json('/api/dictations', visit_body(recorded_as=given)), 400,
                                       'recorded_as_unreadable')
        self.assertFalse(dm.Dictation.objects.exists())

    def test_a_dictation_is_asked_for_nobodys_agreement_and_keeps_none(self):
        for more in ({}, {'recorded_as': 'dictation'}, {'everyone_agreed': 'visit-agreed-1'}, {'everyone_agreed': 5}):
            with self.subTest(more=more):
                answer = self.start(start_body(**more), 201)
                made = dm.Dictation.objects.get(pk=answer['id'])
                self.assertEqual((made.recorded_as, made.agreed_at, made.agreed_words), ('dictation', None, ''))
                told = models.AuditEvent.objects.get(event='dictation.started', data__dictation=answer['id']).data
                self.assertEqual(set(told), {'dictation', 'template', 'version'})

    def test_the_same_start_again_is_the_same_visit_and_no_dictation(self):
        body = visit_body()
        first = self.start(body, 201)
        self.assertEqual(self.start(body, 200)['id'], first['id'])
        self.assertRefusedWith(self.post_json('/api/dictations', {**body, 'recorded_as': 'dictation'}), 409,
                               'client_key_used')
        alone = start_body()
        self.start(alone, 201)
        self.assertRefusedWith(self.post_json('/api/dictations', {
            **alone, 'recorded_as': 'visit', 'everyone_agreed': visit.AGREED}), 409, 'client_key_used')
        self.assertEqual(dm.Dictation.objects.count(), 2)

    def test_an_addendum_is_dictated(self):
        first = ds.visit(self.membership, state=dm.Dictation.SIGNED)
        body = {'client_key': str(uuid.uuid4()), 'adds_to': str(first.pk), 'synthetic_attestation': True}
        for more in ({'recorded_as': 'visit', 'everyone_agreed': visit.AGREED}, {'recorded_as': 'dictation'},
                     {'everyone_agreed': visit.AGREED}):
            with self.subTest(more=more):
                self.assertRefusedWith(self.post_json('/api/dictations', {**body, **more}), 400, 'addendum_alone')
        made = dm.Dictation.objects.get(pk=self.start(body, 201)['id'])
        self.assertEqual((made.adds_to_id, made.recorded_as), (first.pk, 'dictation'))

    def test_with_real_patients_a_dictation_starts_and_a_visit_waits(self):
        body = visit_body()
        with override_settings(SYNTHETIC_ONLY=False), mock.patch.object(owed, 'OWED', ()):
            self.assertRefusedWith(self.post_json('/api/dictations', body), 409, 'visit_not_open')
            self.assertFalse(dm.Dictation.objects.exists())
            self.start(start_body(), 201)
            with mock.patch.object(owed, 'VISIT', ()):
                started = self.start(body, 201)
            self.assertEqual(self.start(body, 200), started)  # one that is started is answered, whatever is owed

    def test_with_real_patients_a_visit_begun_before_takes_no_more_sound(self):
        """What it holds stands under the words for a made-up patient; it can be finished, and a dictation goes on."""
        made, said = ds.visit(self.membership), ds.dictation(self.membership)
        keys = [str(uuid.uuid4()) for _ in range(3)]

        def sent(one, index, key):
            return self.segment(one, index, pcm(10), key=key)
        self.assertEqual(sent(made, 1, keys[0]).status_code, 201)
        with override_settings(SYNTHETIC_ONLY=False), mock.patch.object(owed, 'OWED', ()):
            self.assertRefusedWith(sent(made, 2, keys[1]), 409, 'visit_not_open')
            self.assertEqual([sent(made, 1, keys[0]).status_code, sent(said, 1, keys[2]).status_code], [200, 201])
            self.assertEqual(self.finish(made, 1, len(pcm(10))).status_code, 200)
            other = ds.visit(self.membership)
            with mock.patch.object(owed, 'VISIT', ()):
                self.assertEqual(sent(other, 1, keys[1]).status_code, 201)


class LastSoundTests(SimpleTestCase):
    def test_the_last_sound_is_as_long_after_the_start_as_the_pieces_tell(self):
        """However late they came: each its length, the seconds of its break and the seconds after the start when it came."""
        made = dm.Dictation(created_at=timezone.now())
        for label, pieces, last in (
                ('one piece', ((15, '', 15.2),), 15),
                ('each in time', ((15, '', 15.2), (15, '', 30.1), (4, '', 34.3)), 34),
                ('the last waited', ((15, '', 15.2), (15, '', 30.1), (4, '', 900)), 34),
                ('all waited, over two breaks', ((15, '', 900), (15, 'paused:120', 901), (6, 'lost:7', 902)), 163),
                ('a break told longer than it was', ((15, '', 15.1), (1, 'lost:1', 16.6)), 16.6)):
            with self.subTest(label):
                found = visit.last_sound(made, [
                    {'size': size * visit.BYTES_PER_SECOND, 'gap': gap,
                     'created_at': made.created_at + timezone.timedelta(seconds=came)} for size, gap, came in pieces])
                self.assertEqual((found - made.created_at).total_seconds(), last)


class ListAndDetailTests(DictationCase):
    def test_a_visits_row_names_its_patient_and_how_much_is_recorded(self):
        running, unnamed = ds.visit(self.membership), ds.visit(self.membership, typed=typed(patient=''))
        done, alone = ds.visit(self.membership, state=dm.Dictation.REVIEW), ds.dictation(self.membership)
        for index, seconds in ((1, 15), (2, 5)):
            dm.AudioSegment.objects.create(dictation=running, index=index, client_key=uuid.uuid4(), sha256='0' * 64,
                                           size=seconds * 32000, stored_name=f'synthetic-{index}')
        answer = self.client.get('/api/dictations').json()
        self.assertEqual(answer_problems(answer, 'list'), [])
        rows = {row['id']: row for row in answer['dictations']}
        self.assertEqual([rows[str(one.pk)].get('visit') for one in (running, unnamed, done, alone)], [
            {'patient': ds.TYPED['patient'], 'ms': 20_000}, {'patient': '', 'ms': 0},
            {'patient': ds.TYPED['patient'], 'ms': 1000}, None])
        self.assertEqual([rows[str(one.pk)]['recorded_as'] for one in (running, alone)], ['visit', 'dictation'])

    def detail(self, one):
        response = self.client.get(f'/api/dictations/{one.pk}')
        self.assertEqual((response.status_code, answer_problems(response.json(), 'detail')), (200, []))
        return response.json()

    def test_the_detail_says_what_was_recorded_and_when_everyone_agreed(self):
        before = timezone.now() - timezone.timedelta(hours=1)  # no other time of the visit's is as old
        for one in (ds.visit(self.membership, agreed_at=before), ds.dictation(self.membership)):
            with self.subTest(recorded_as=one.recorded_as):
                answer = self.detail(one)
                self.assertEqual((answer['recorded_as'], answer['agreed']), (
                    one.recorded_as, printzone.stamp(one.agreed_at, one.time_zone) if one.agreed_at else None))
        night = ds.visit(self.membership, now=ds.NIGHT, time_zone=ds.NEW_YORK)
        self.assertEqual(self.detail(night)['agreed'], '15 Jan 2027, 1:00 AM EST')

    def test_the_detail_names_the_talk_and_where_it_stopped_and_never_reads_a_word_of_it(self):
        """The page asks for it every few seconds: what was said on an hour is another request's."""
        for state in ds.VISIT_STATES:
            made = ds.visit(self.membership, state=state, breaks=BREAKS)
            ds.speech_run(made)
            talk = made.transcripts.first()
            with self.subTest(state=state), CaptureQueriesContext(connection) as asked:
                answer = self.detail(made)
                self.assertEqual(answer['transcript'], {'machine': None, 'doctor': None, 'breaks': BREAKS if talk else [],
                                                        'machine_sha256': talk.sha256 if talk else None})
                self.assertEqual(scanned(answer), [])
            read = ' '.join(query['sql'] for query in asked.captured_queries)
            self.assertIn('"dictation_transcriptversion"."sha256"', read)
            self.assertIn('"dictation_dictationrun"."outcome"', read)
            for body in ('transcriptversion"."text"', 'transcriptversion"."segments"', 'transcriptversion"."words"',
                         'dictationrun"."request_body"', 'dictationrun"."response_bytes"'):
                self.assertNotIn(body, read, state)

    def test_the_detail_names_the_very_transcript_the_words_are_of(self):
        """Also of a visit whose words its doctor confirmed on the page of an earlier release."""
        made = ds.visit(self.membership, state=dm.Dictation.REVIEW)
        dm.TranscriptVersion.objects.create(
            dictation=made, kind=dm.TranscriptVersion.DOCTOR, text='Said.', sha256=ds.sha('Said.'),
            segments=[{'label': 'S1', 'text': 'Said.', 'start_ms': None, 'end_ms': None}])
        words = self.client.get(f'/api/dictations/{made.pk}/words').json()
        self.assertEqual([line['text'] for line in words['lines']], ['Said.'])
        self.assertEqual(self.detail(made)['transcript'], {'machine': None, 'doctor': None, 'breaks': [],
                                                           'machine_sha256': words['machine_sha256']})

    def test_the_detail_says_when_the_last_sound_came_only_while_it_records(self):
        made = ds.visit(self.membership, time_zone=ds.NEW_YORK)
        dm.Dictation.objects.filter(pk=made.pk).update(created_at=timezone.now() - timezone.timedelta(minutes=3))
        times = self.detail(made)['times']  # nothing of it is here: a page that opens it anew lost all since its start
        self.assertEqual(('last_sound' in times, times['last_sound_ago'] in range(180, 240)), (False, True))
        for index in (1, 2):
            self.assertEqual(self.segment(made, index, pcm(10)).status_code, 201)
        begun = timezone.now() - timezone.timedelta(hours=2)
        dm.Dictation.objects.filter(pk=made.pk).update(created_at=begun)
        made.segments.filter(index=2).update(gap='lost:600')  # its sound is of ten minutes after the start, and it came now
        times = self.detail(made)['times']
        self.assertEqual((times['last_sound'], times['last_sound_ago'] in range(6590, 6660)),
                         (printzone.stamp(begun + timezone.timedelta(minutes=10), made.time_zone), True))
        self.assertEqual(self.finish(made, 2, 40).status_code, 200)
        self.assertEqual(set(self.detail(made)['times']), {'started', 'signed', 'deletion'})
        alone = ds.dictation(self.membership)
        self.assertEqual(self.segment(alone, 1, pcm(10)).status_code, 201)
        self.assertEqual(set(self.detail(alone)['times']), {'started', 'signed', 'deletion'})
        self.assertEqual(set(self.detail(alone)['transcript']), {'machine', 'doctor', 'machine_sha256'})


class WordsTests(DictationCase):
    """GET /api/dictations/<id>/words."""

    def words(self, one, client=None):
        return (client or self.client).get(f'/api/dictations/{one.pk}/words')

    def test_what_was_said_is_answered_whole_and_every_read_is_recorded(self):
        made = ds.visit(self.membership, state=dm.Dictation.REVIEW, breaks=BREAKS)
        for reads in (1, 2):
            response = self.words(made)
            self.assertEqual((response.status_code, len(self.records())), (200, reads))
        answer, version = response.json(), made.transcripts.get()
        self.assertEqual(answer_problems(answer, 'words'), [])
        self.assertEqual(answer, {'id': str(made.pk), 'machine_sha256': version.sha256, 'breaks': BREAKS,
                                  'lines': visit.lines(version.text, version.segments)})
        self.assertEqual([(row.view, row.outcome, row.filters) for row in self.records()], [
            (read_audit.DICTATION_DETAIL, read_audit.SERVED, {'dictation': str(made.pk), 'words': True})] * 2)
        self.assertEqual(scanned(answer, version.text), [])

    def test_neither_read_keeps_the_other_from_being_recorded(self):
        """The detail is read every few seconds and recorded once a minute; the words are another read."""
        made = ds.visit(self.membership, state=dm.Dictation.REVIEW)
        for path in ('/words', '', '', '/words'):
            self.assertEqual(self.client.get(f'/api/dictations/{made.pk}{path}').status_code, 200)
        self.assertEqual([row.filters.get('words', False) for row in self.records()], [True, False, True])

    def test_only_a_visit_that_is_written_down_has_them(self):
        for state in (dm.Dictation.RECORDING, dm.Dictation.TRANSCRIBING, dm.Dictation.FAILED):
            with self.subTest(state=state):
                self.assertRefusedWith(self.words(ds.visit(self.membership, state=state)), 409, 'talk_not_ready')
        alone = self.words(ds.dictation(self.membership, state=dm.Dictation.REVIEW))
        self.assertEqual((alone.status_code, alone.json()), (404, NOT_FOUND))
        self.assertEqual(self.records(), [])

    def test_another_doctors_visit_is_a_missing_one(self):
        made = ds.visit(self.membership, state=dm.Dictation.REVIEW)
        colleague, _ = ds.reviewer(self.ws, name_to_print='Dr Colleague Synthetic')
        response = self.words(made, ds.doctor_client(colleague))
        self.assertEqual((response.status_code, response.json()), (404, NOT_FOUND))
        self.assertEqual([(row.outcome, row.filters) for row in self.records()], [
            (read_audit.REFUSED, {'dictation': str(made.pk), 'route': 'words'})])

    def test_what_cannot_be_recorded_is_not_shown(self):
        made = ds.visit(self.membership, state=dm.Dictation.REVIEW)
        with mock.patch.object(read_audit, 'record', side_effect=read_audit.NotRecorded()):
            response = self.words(made)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(ds.TALK[0][1].encode(), response.content)


class PieceTests(DictationCase):
    """A visit's pieces: more of them, longer in all, and the gap before a later take kept with its first piece."""

    def setUp(self):
        super().setUp()
        self.visit = ds.visit(self.membership)

    def test_a_visit_takes_more_pieces_than_a_dictation(self):
        for index in (1, 61, 480):
            self.assertEqual(self.segment(self.visit, index, pcm(10)).status_code, 201, index)
        self.assertRefusedWith(self.segment(self.visit, 481, pcm(10)), 409, 'recording_full')
        for index in ('0', '1000', 'one'):
            self.assertRefusedWith(self.segment(self.visit, index, pcm(10)), 400, 'segment_index_required')
        self.assertRefusedWith(self.segment(ds.dictation(self.membership), 61, pcm(10)), 409, 'recording_full')

    @override_settings(VISIT_MAX_SECONDS=60, DICTATION_MAX_SECONDS=30)
    def test_a_visit_has_a_length_of_its_own_and_the_same_piece_again_is_answered_when_it_is_full(self):
        key = str(uuid.uuid4())
        for index in range(1, 4):
            self.assertEqual(self.segment(self.visit, index, PIECE).status_code, 201)
        self.assertEqual(self.segment(self.visit, 4, PIECE, key=key).status_code, 201)
        writes = len(self.store.writes)
        self.assertRefusedWith(self.segment(self.visit, 5, pcm(1)), 409, 'recording_full')
        self.assertEqual(self.segment(self.visit, 4, PIECE, key=key).status_code, 200)
        self.assertEqual((len(self.store.writes), self.visit.segments.count()), (writes, 4))

    def test_the_gap_before_a_take_is_kept_as_it_was_sent(self):
        sent = {1: '', 2: 'paused:75', 3: 'lost:0', 4: 'lost:99999'}
        for index, gap in sent.items():
            self.assertEqual(self.segment(self.visit, index, pcm(10), x_dictation_gap=gap).status_code, 201)
        self.assertEqual(self.segment(self.visit, 5, pcm(10)).status_code, 201)
        self.assertEqual(dict(self.visit.segments.values_list('index', 'gap')), {**sent, 5: ''})
        for gap in ('paused', 'paused:', 'stopped:5', 'paused:123456', 'paused:-1', 'paused: 5', 'lost:٣', 'Paused:5',
                    'paused:5,lost:3'):
            with self.subTest(gap=gap):
                self.assertRefusedWith(self.segment(self.visit, 6, pcm(10), x_dictation_gap=gap), 400,
                                       'segment_timing_unreadable')
        self.assertEqual(self.visit.segments.count(), 5)

    def test_a_dictations_piece_names_no_gap(self):
        alone = ds.dictation(self.membership)
        for index, gap in ((1, 'paused:5'), (2, 'of another shape')):
            self.assertEqual(self.segment(alone, index, pcm(10), x_dictation_gap=gap).status_code, 201)
        self.assertEqual(set(alone.segments.values_list('gap', flat=True)), {''})

    def test_a_take_begins_with_its_piece(self):
        """No press falls inside a visit's piece and none has sound from before it: a dictation's may do both."""
        for presses, prerolls in (('5', '0'), ('0', '100'), ('0,50', '0,0')):
            with self.subTest(presses=presses, prerolls=prerolls):
                headers = {'x_dictation_presses': presses, 'x_dictation_prerolls': prerolls}
                self.assertRefusedWith(self.segment(self.visit, 1, pcm(100), **headers), 400,
                                       'segment_timing_unreadable')
                self.assertEqual(self.segment(ds.dictation(self.membership), 1, pcm(100), **headers).status_code, 201)
        self.assertEqual(self.segment(self.visit, 1, pcm(100), x_dictation_presses='0', x_dictation_prerolls='0',
                                      x_dictation_releases='100').status_code, 201)
        self.assertEqual(self.segment(self.visit, 2, pcm(100)).status_code, 201)


class SoundTests(speech.WholeSounds, DictationCase):
    """The Finish of a visit, and its recording, which stays in the pieces it was sent in."""

    def setUp(self):
        super().setUp()
        self.visit = ds.visit(self.membership)
        self.pieces = [PIECE, pcm(80_000), pcm(1_600, seed=2)]  # fifteen seconds, five and a tenth of one
        for index, piece in enumerate(self.pieces, 1):
            self.assertEqual(self.segment(self.visit, index, piece).status_code, 201)

    def finished(self):
        return self.finish(self.visit, 3, sum(map(len, self.pieces)))

    def part(self, number, one=None):
        return self.client.get(f'/api/dictations/{(one or self.visit).pk}/audio?part={number}')

    def audio(self, one=None):
        return self.client.get(f'/api/dictations/{(one or self.visit).pk}').json()['audio']

    def test_finish_says_how_long_the_sound_is_once(self):
        self.assertRefusedWith(self.finish(self.visit, 3, 5), 409, 'recording_incomplete')
        self.assertIsNone(self.audio())
        first = self.finished()
        self.assertEqual((first.status_code, answer_problems(first.json(), 'finish')), (200, []))
        self.assertEqual((self.finished().status_code, self.finished().json()), (200, first.json()))  # its answer was lost
        self.visit.refresh_from_db()
        self.assertEqual((self.visit.wav_name, self.visit.jobs.count()), ('', 1))
        self.assertIsNone(self.visit.audio_ms)  # as after the Finish of an earlier release, which stores no length of a visit
        self.assertEqual(self.audio(), {'parts': 3, 'bytes': sum(map(len, self.pieces)), 'ms': 20_100})
        self.assertRefusedWith(self.finish(ds.visit(self.membership), 0, 0), 409, 'nothing_recorded')
        alone = ds.dictation(self.membership)
        self.assertEqual(self.segment(alone, 1, pcm(1_600)).status_code, 201)
        self.assertEqual(self.finish(alone, 1, 3_200).status_code, 200)
        alone.refresh_from_db()
        self.assertEqual((alone.audio_ms, self.audio(alone)), (None, None))  # known once it is joined

    def test_a_part_of_the_sound_is_a_piece_as_it_was_sent(self):
        self.assertRefusedWith(self.part(0), 409, 'audio_not_ready')
        self.finished()
        parts = [self.part(number) for number in range(3)]
        self.assertEqual([part.status_code for part in parts], [200] * 3)
        self.assertEqual([part.content for part in parts], self.pieces)
        self.assertEqual([row.filters for row in self.records(view=read_audit.DICTATION_AUDIO)],
                         [{'dictation': str(self.visit.pk), 'part': number} for number in range(3)])
        alone = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED)
        with_wav(self.store, alone)
        # named as the parts of a dictation's are, so that no browser plays or saves one as a file of its own
        headers = [{name: value for name, value in answer.headers.items() if name != 'Content-Length'}
                   for answer in (self.part(0, alone), *parts)]
        self.assertEqual(headers, [headers[0]] * 4)
        self.assertEqual((headers[0]['Content-Type'], 'Content-Disposition' in headers[0]),
                         ('application/octet-stream', False))
        for query in ('3', '480', '-1', '01', ''):
            self.assertRefusedWith(self.part(query), 400, 'audio_part_required')
        dm.Dictation.objects.filter(pk=self.visit.pk).update(audio_deleted_at=timezone.now())
        self.assertRefusedWith(self.part(0), 409, 'audio_deleted')
        self.assertIsNone(self.audio())

    def test_a_piece_that_is_not_the_one_that_was_sent_is_not_played(self):
        self.finished()
        self.store.files[str(self.visit.pk), self.visit.segments.get(index=2).stored_name] = pcm(80_000, seed=5)
        self.assertRefusedWith(self.part(1), 409, 'audio_unreadable')
        self.assertEqual(self.records(view=read_audit.DICTATION_AUDIO), [])
        with mock.patch.object(read_audit, 'record', side_effect=read_audit.NotRecorded()):
            unrecorded = self.part(2)
        self.assertEqual((unrecorded.status_code, self.pieces[2] in unrecorded.content), (503, False))
        self.assertEqual(self.part(2).content, self.pieces[2])

    def test_each_piece_keeps_its_doctor_signed_in_also_on_a_page_of_the_release_before(self):
        """The page of a visit under way is told to reload by every answer but these, and must bring its sound home first."""
        outdated = {client_contract.WSGI_KEY: 'customer-2000-01-01'}
        with Clock() as clock:
            made, recording, idle = ds.visit(self.membership), doctor_client(self.user), doctor_client(self.user)
            for client in (recording, idle):
                client.defaults.update(outdated)
            for minute in range(1, 41):  # a page sends a piece four times as often
                clock.advance(60)
                self.assertEqual(self.segment(made, minute, pcm(160), client=recording).status_code, 201)
            self.assertEqual(self.finish(made, 40, 40 * 320, client=recording).status_code, 200)
            self.assertEqual(recording.post('/session/activity').status_code, 200)
            told = recording.get(f'/api/dictations/{made.pk}')
            self.assertEqual((told.status_code, told.json()['error_code']), (409, 'client_outdated'))
            signed_out = idle.get(f'/api/dictations/{made.pk}')  # the control: one that sent nothing
            self.assertEqual((signed_out.status_code, signed_out.json()), (401, {'error': 'signed_out', 'reason': 'idle'}))

    def test_a_visit_an_earlier_release_joined_is_played_by_the_same_pieces(self):
        """That release knows no visit: its worker makes one WAV of the pieces and removes their files."""
        self.finished()
        joined = io.BytesIO()
        with wave.open(joined, 'wb') as handle:
            handle.setparams((1, 2, 16_000, 0, 'NONE', ''))
            handle.writeframes(b''.join(self.pieces))
        self.store.files.clear()
        saved = self.store.store_wav(self.visit, joined.getvalue())
        dm.Dictation.objects.filter(pk=self.visit.pk).update(wav_name=saved.name, wav_size=saved.size,
                                                             wav_sha256=saved.sha256)
        self.visit.segments.update(removed_at=timezone.now())
        self.assertEqual([self.part(number).content for number in range(3)], self.pieces)
        self.assertRefusedWith(self.part(3), 400, 'audio_part_required')
        self.assertEqual(self.audio(), {'parts': 3, 'bytes': sum(map(len, self.pieces)), 'ms': 20_100})


def told(response) -> tuple:
    """(the status, the name of the sentence it is refused with or '')."""
    if response.status_code < 400:
        return response.status_code, ''
    body = response.json()
    [name] = [body['details']['refusal']] if 'refusal' in body['details'] else [
        name for name, sentence in views.SENTENCES.items() if sentence == body['error']]
    return response.status_code, name


class EveryStateTests(DictationCase):
    """A visit in every state through every request of its page: each does what the contract says, or is refused in its own
    words and changes nothing. (What the review's own acts do in review: SigningTests.)"""

    def made(self, state, **more):
        made = ds.visit(self.membership, state=state, **{
            'capture_drift_takes': 0, 'capture_clipped_takes': 0,
            'failure_kind': 'busy' if state == dm.Dictation.FAILED else '', **more})
        saved = self.store.store_segment(made, pcm(16_000))
        dm.AudioSegment.objects.create(dictation=made, index=1, client_key=uuid.uuid4(), size=saved.size,
                                       sha256=saved.sha256, stored_name=saved.name)
        if state == dm.Dictation.SIGNED:
            with_files(self.store, made)
        return made

    def test_every_request_in_every_state(self):
        recording, transcribing, choosing, writing, review, signed, failed = ds.VISIT_STATES
        note = {'template': ds.VISIT_KIND.id, 'draft': None, 'revision': None}
        shown = {'draft': 1, 'revision': 0, 'shown_sha256': '0' * 64}

        def everywhere(answer, **but):
            return {state: but.get(state, answer) for state in ds.VISIT_STATES}

        def post(route, body):
            return lambda made: self.post_json(f'/api/dictations/{made.pk}/{route}', body)

        def get(route):
            return lambda made: self.client.get(f'/api/dictations/{made.pk}{route}')

        done, not_now = (200, ''), (409, 'state')
        said = {**everywhere(done), recording: (409, 'talk_not_ready'), transcribing: (409, 'talk_not_ready'),
                   failed: (409, 'talk_not_ready')}
        signing = everywhere(not_now, review=(409, 'draft'), signed=(409, 'changed'))
        cases = {
            'detail': (get(''), everywhere(done)),
            'words': (get('/words'), said),
            'audio': (get('/audio?part=0'), everywhere(done, recording=(409, 'audio_not_ready'))),
            'file_pdf': (get('/files/pdf'), everywhere((409, 'file_not_signed'), signed=done)),
            'file_docx': (get('/files/docx'), everywhere((409, 'file_not_signed'), signed=done)),
            'segments': (lambda made: self.segment(made, 2, pcm(10)),
                         everywhere((409, 'dictation_finished'), recording=(201, ''))),
            'finish': (lambda made: self.finish(made, 1, 32_000), everywhere(done)),  # the same Finish again
            'transcript': (post('transcript', {'text': 'Said.', 'machine_sha256': '0' * 64}),
                           everywhere((409, 'words_not_ready'))),
            'by_hand': (post('by-hand', note), everywhere((409, 'not_for_a_visit'))),
            'transcribe_again': (post('transcribe-again', {}), everywhere((409, 'transcribe_again_not_now'), failed=done)),
            'choose_type': (post('choose-type', {'template': ds.VISIT_KIND.id}),
                            everywhere((409, 'type_not_now'), choosing=done)),
            'write_again': (post('write-again', note), everywhere(not_now, review=done, failed=(409, 'transcript'))),
            'note': (post('note', {'draft': 1, 'revision': 0, 'op': {'op': 'title', 'text': 'Visit'}}),
                     everywhere(not_now, review=(409, 'draft'))),
            'check_again': (post('check-again', {'draft': 1}), everywhere(not_now, review=(409, 'draft'))),
            # a signed one's: another drawing than the one that was signed
            'sign_options': (post('sign-options', shown), signing),
            'sign': (post('sign', {**shown, 'passkey': None}), signing),
            'discard': (post('discard', {}), everywhere(done, signed=(409, 'signed_not_discarded'))),
        }
        self.assertEqual(set(cases), {route['name'] for route in CONTRACT['routes'] if '<id>' in route['path']},
                         'every route that names a dictation')
        for name, (act, expected) in cases.items():
            for state in ds.VISIT_STATES:
                made = self.made(state, kind=None if state == choosing else ds.VISIT_KIND)
                before = (dm.Dictation.objects.values().get(pk=made.pk), made.jobs.count(),
                          models.AuditEvent.objects.count())
                with self.subTest(route=name, state=state):
                    answer = act(made)
                    self.assertEqual(told(answer), expected[state], answer.content[:300])
                    if answer.status_code >= 400:
                        self.assertEqual((dm.Dictation.objects.values().get(pk=made.pk), made.jobs.count(),
                                          models.AuditEvent.objects.count()), before, 'a refusal writes nothing')
                    elif answer['Content-Type'] == 'application/json':
                        self.assertEqual(answer_problems(answer.json(), name), [])
                        self.assertEqual(scanned(answer.json(), *(text for _, text in ds.TALK)), [])
        written = {name: set(entry['data']) for name, entry in CONTRACT['audit_events'].items() if 'data' in entry}
        for row in models.AuditEvent.objects.all():
            self.assertLessEqual(set(row.data), written.get(row.event, set(row.data)), row.event)

    def test_the_list_in_every_state(self):
        made = ds.visit_in_each_state(self.membership)
        answer = self.client.get('/api/dictations').json()
        self.assertEqual((answer_problems(answer, 'list'), scanned(answer)), ([], []))
        self.assertEqual({row['id']: (row['state'], row['recorded_as']) for row in answer['dictations']},
                         {str(one.pk): (state, 'visit') for state, one in made.items()})

    def test_a_visit_is_tried_again_after_every_failure_but_two(self):
        """The recording cannot be made again. Nothing is left to send once its limit is reached, or was heard on it."""
        passing = {'busy', 'failed', 'unknown', 'reconcile', 'hold', 'unavailable', 'storage'}
        for kind in (*sorted(passing), 'too_long', 'unreadable', 'document', 'ceiling', 'nothing'):
            for made, again in ((self.made(dm.Dictation.FAILED), kind not in ('ceiling', 'nothing')),
                                (ds.dictation(self.membership, state=dm.Dictation.FAILED), kind in passing)):
                dm.Dictation.objects.filter(pk=made.pk).update(failure_kind=kind, finished_at=timezone.now())
                with self.subTest(kind=kind, recorded_as=made.recorded_as):
                    answer = self.post_json(f'/api/dictations/{made.pk}/transcribe-again', {})
                    self.assertEqual(told(answer), (200, '') if again else (409, 'transcribe_again_not_now'))
                    self.assertEqual([job.kind for job in made.jobs.all()], [dm.DictationJob.TRANSCRIBE] * again)

    def test_a_send_nobody_knows_the_end_of_holds_no_visit_back(self):
        """The part is sent again only because the doctor pressed; a dictation's waits for an operator."""
        for made, why in ((self.made(dm.Dictation.FAILED), ''),
                          (ds.dictation(self.membership, state=dm.Dictation.FAILED), 'transcribe_again_operator')):
            dm.Dictation.objects.filter(pk=made.pk).update(failure_kind='unknown', finished_at=timezone.now())
            ds.speech_run(made, state=dm.DictationRun.UNKNOWN)
            with self.subTest(recorded_as=made.recorded_as):
                self.assertEqual(reads.waits(made.pk), bool(why))
                self.assertEqual(told(self.post_json(f'/api/dictations/{made.pk}/transcribe-again', {})),
                                 (409, why) if why else (200, ''))
        chosen = self.made(dm.Dictation.CHOOSING, kind=None)
        ds.speech_run(chosen, state=dm.DictationRun.UNKNOWN)
        self.assertEqual(told(self.post_json(f'/api/dictations/{chosen.pk}/choose-type', {'template': ds.VISIT_KIND.id})),
                         (200, ''))
        failed = self.made(dm.Dictation.REVIEW)
        dm.Dictation.objects.filter(pk=failed.pk).update(state=dm.Dictation.FAILED, failure_kind='unknown')
        ds.speech_run(failed, state=dm.DictationRun.UNKNOWN)
        self.assertEqual(told(self.post_json(f'/api/dictations/{failed.pk}/write-again', {
            'template': ds.VISIT_KIND.id, 'draft': None, 'revision': None})), (200, ''))

    def test_a_visit_without_its_talk_is_told_so(self):
        """Not that the doctor's words were not confirmed: nobody asks for those of a visit."""
        self.assertEqual(views_note.NO_TALK, views.SENTENCES['talk_not_ready'])
        body = {'template': ds.VISIT_KIND.id, 'draft': None, 'revision': None}
        for made, sentence in ((self.made(dm.Dictation.FAILED), views_note.NO_TALK),
                               (ds.dictation(self.membership, state=dm.Dictation.FAILED), views_note.NO_TRANSCRIPT)):
            answer = self.post_json(f'/api/dictations/{made.pk}/write-again', body)
            self.assertEqual((told(answer), answer.json()['error']), ((409, 'transcript'), sentence))

    def test_by_hand_is_refused_before_anything_else_is_read(self):
        made = self.made(dm.Dictation.REVIEW)
        for body in ('not json', '{}', '{"template": 5}'):
            answer = self.client.post(f'/api/dictations/{made.pk}/by-hand', body, content_type='application/json')
            self.assertEqual((told(answer), answer.json()['error']),
                             ((409, 'not_for_a_visit'), 'The conversation of a visit is not your own text. Try again, or '
                                                        'dictate the note in a new dictation.'))


class NobodyElseTests(DictationCase):
    """A visit answers its doctor alone: no colleague, no owner, no viewer and no operator gets anything of it."""

    def paths(self, made):
        """(the route's name, its method, its path) of every route that names a dictation."""
        return [(route['name'], route['method'], route['path'].replace('<id>', str(made.pk)).replace('<n>', '0'))
                for route in CONTRACT['routes'] if '<id>' in route['path']]

    def ask(self, client, method, path):
        return client.get(path) if method == 'GET' else self.post_json(path, {}, client=client)

    def assert_nothing_of(self, made, *clients):
        """Every route that names one of ``made`` answers each of ``clients`` as if it were not there, does nothing, and writes
        down that it was tried, in the practice the visit belongs to."""
        for number, client in enumerate(clients):
            for state, one in made.items():
                for name, method, path in self.paths(one):
                    with self.subTest(client=number, state=state, route=name):
                        tries = len(self.records(outcome=read_audit.REFUSED, workspace_id=self.ws.pk))
                        answer = self.ask(client, method, path)
                        self.assertEqual((answer.status_code, answer.json()), (404, NOT_FOUND))
                        self.assertEqual(len(self.records(outcome=read_audit.REFUSED, workspace_id=self.ws.pk)), tries + 1)
            self.assertEqual(client.get('/api/dictations').json()['dictations'], [])
        self.assertFalse(self.records(outcome=read_audit.SERVED, view=read_audit.DICTATION_DETAIL))
        self.assertEqual((self.discarded, dm.DictationJob.objects.count()), ([], 0))

    def test_a_colleague_and_the_owner_meet_a_missing_one_and_each_try_is_recorded(self):
        colleague, owner = ds.reviewer(self.ws, name_to_print='Dr Colleague Synthetic')[0], ds.owner(self.ws)[0]
        self.assert_nothing_of(ds.visit_in_each_state(self.membership), ds.doctor_client(colleague), ds.doctor_client(owner))

    def test_its_own_doctor_meets_a_missing_one_once_they_work_for_another_practice(self):
        """A visit stays the practice's in which it was recorded."""
        made = ds.visit_in_each_state(self.membership)
        models.Membership.objects.filter(pk=self.membership.pk).update(workspace=ds.practice())
        self.assert_nothing_of(made, self.client)

    def test_a_viewer_and_an_operator_meet_an_unknown_address(self):
        made = ds.visit(self.membership, state=dm.Dictation.SIGNED)
        unknown = self.client.get('/dictationx/')
        operator = models.User.objects.create_user(username='synthetic-operator-visit', password='synthetic-P-91!',
                                                   is_staff=True, is_superuser=True)
        for client in (ds.doctor_client(ds.viewer(self.ws)[0]), ds.doctor_client(operator)):
            for name, method, path in (*self.paths(made), ('list', 'GET', '/api/dictations'), ('page', 'GET', '/dictation/')):
                with self.subTest(route=name):
                    answer = self.ask(client, method, path)
                    self.assertEqual((answer.status_code, answer.content), (404, unknown.content))
        self.assertEqual(self.records(), [])


PLANTED = 'ZZSAIDZZ my neighbour takes the same tablets'  # said on the visit, and nothing its note rests on


def visit_in_review(membership, said=ds.TALK, **more):
    """A visit whose note das.VISIT_NOTE, written and checked, waits for its doctor, kept as the loop keeps one."""
    made = ds.visit(membership, state=dm.Dictation.REVIEW, said=said, **more)
    talk = made.transcripts.get()
    run = dm.DictationRun.objects.create(
        dictation=made, purpose=dm.DictationRun.WRITE_NOTE, account=dm.DictationRun.ANTHROPIC, sent=True,
        state=dm.DictationRun.SUCCEEDED, request_sha256=ds.sha(str(made.pk)), requested_by=made.author)
    written = notes.read_note(das.VISIT_NOTE, [line['label'] for line in talk.segments])
    draft = compose.keep(made, {**written, 'voices': das.VISIT_NOTE['voices']}, ds.VISIT_KIND, run=run, transcript=talk)
    dm.NoteEdit.objects.create(draft=draft, op={'op': 'check', 'state': 'done', 'findings': [], 'decided': []})
    return made


def opened(data: bytes) -> str:
    """What can be read in ``data``: a PDF's words, and all that a zip file holds, a Word file in a bundle too."""
    if data.startswith(b'%PDF'):
        return ' '.join(' '.join(page.extract_text() for page in PdfReader(io.BytesIO(data)).pages).split())
    if data.startswith(b'PK'):
        with zipfile.ZipFile(io.BytesIO(data)) as held:
            return '\n'.join(opened(held.read(name)) for name in held.namelist())
    return data.decode('utf-8', 'replace')


class SigningTests(ReviewCase):
    """The note of a visit: its doctor's acts on it, its signature, and what is told of the visit once it is coded."""

    def signed(self, made):
        with self.captureOnCommitCallbacks(execute=True):
            answer = self.sign(made)
        self.assertEqual((answer.status_code, answer_problems(answer.json(), 'sign')), (200, []), answer.content[:300])
        return made

    def record(self, made) -> dict:
        """The document's own block of the record that the bundle of ``made``'s coded document holds."""
        document = dm.DictationLink.objects.get(dictation=made).revision.encounter_id
        answer = self.client.get(f'/api/encounters/{document}/bundle')
        with zipfile.ZipFile(io.BytesIO(answer.content)) as held:
            return json.loads(held.read('record.json'))['document']['document']

    def test_the_acts_on_its_note_are_those_on_a_dictations(self):
        made = visit_in_review(self.membership)
        ds.speech_run(made, state=dm.DictationRun.UNKNOWN)  # holds nothing back that its doctor presses
        self.assertEqual(self.act(made, {'op': 'title', 'text': 'Follow-up visit'})['note']['title'], 'Follow-up visit')
        drawn = self.drawn(made)
        for route, job, body in (
                ('check-again', dm.DictationJob.CHECK_NOTE, {'draft': drawn['draft']}),
                ('write-again', dm.DictationJob.WRITE_NOTE, {'template': ds.VISIT_KIND.id, **drawn}),
                ('note', dm.DictationJob.FIX_NOTE, {**drawn, 'op': {'op': 'ask', 'text': 'Shorter, please.'}})):
            with self.subTest(route=route):
                answer = self.post(made, route, body)
                self.assertEqual((answer.status_code, answer_problems(answer.json(), route.replace('-', '_'))), (200, []))
                self.assertEqual([one.kind for one in made.jobs.filter(state=dm.DictationJob.QUEUED)], [job])
                made.jobs.update(state=dm.DictationJob.SUCCEEDED)
                dm.Dictation.objects.filter(pk=made.pk).update(state=dm.Dictation.REVIEW)

    def test_the_list_names_a_visit_as_its_note_does(self):
        """Begun in a hurry without a name, it is found again by the one its doctor typed in the note."""
        made = visit_in_review(self.membership, typed={**ds.TYPED, 'patient': ''})
        other = visit_in_review(self.membership)

        def names():
            rows = {row['id']: row['visit']['patient'] for row in self.client.get('/api/dictations').json()['dictations']}
            return rows[str(made.pk)], rows[str(other.pk)]

        self.assertEqual(names(), ('', ds.TYPED['patient']))
        for name in ('Synthetic Wrong', 'Synthetic Right'):
            self.act(made, {'op': 'field', 'field': 'patient', 'value': name})
            self.act(made, {'op': 'field', 'field': 'place_of_service', 'value': 'Office'})
            self.assertEqual(names(), (name, ds.TYPED['patient']))
        self.signed(made)
        self.assertEqual(names(), ('Synthetic Right', ds.TYPED['patient']))

    def test_none_is_signed_without_the_confirmation_that_everyone_agreed(self):
        made = visit_in_review(self.membership)
        dm.Dictation.objects.filter(pk=made.pk).update(agreed_at=None)  # no start leaves one so
        shown = {**self.drawn(made), 'shown_sha256': self.review(made)['shown_sha256']}
        for route, body in (('sign-options', shown), ('sign', {**shown, 'passkey': None})):
            answer = self.post(made, route, body)
            self.assert_refused(answer, 'agreement')
            self.assertEqual(answer.json()['error'], 'This visit has no confirmation of yours that everyone agreed, so '
                                                     'it cannot be signed.')
        self.assert_nothing_signed(made)
        dm.Dictation.objects.filter(pk=made.pk).update(agreed_at=made.agreed_at)
        self.signed(made)

    def test_the_record_of_its_document_says_what_it_was_and_when_everyone_agreed(self):
        made = visit_in_review(self.membership)
        made.agreed_at, made.time_zone = ds.NIGHT, ds.NEW_YORK
        made.save(update_fields=['agreed_at', 'time_zone'])
        block = self.record(self.signed(made))
        self.assertEqual((block['recorded_as'], block['agreed']), (
            'visit', 'The doctor confirmed at the start, 15 Jan 2027, 1:00 AM EST, that everyone in the room then had '
                     'agreed.'))
        with mock.patch.object(customer, 'signed_stamp', return_value=None):  # the zone's data is gone
            self.assertEqual(self.record(made)['agreed'],
                             'The doctor confirmed at the start that everyone in the room then had agreed.')
        alone = self.record(self.signed(self.in_review()))
        self.assertEqual({key for key in block if key not in alone}, {'recorded_as', 'agreed'})

    @override_settings(STORAGES=PLAIN_STATIC)
    def test_no_word_of_the_talk_goes_beyond_its_doctor(self):
        """A sentence said on the visit is planted, the note signed and handed over to be coded: then every address of the
        app is opened by a coder, a viewer, the owner and an operator who opened the document, and it is in none."""
        made = self.signed(visit_in_review(self.membership, (*ds.TALK, (2, f'{PLANTED}.')), breaks=BREAKS))
        document = dm.DictationLink.objects.get(dictation=made).revision.encounter_id
        ids = {'encounter_id': document, 'dictation_id': made.pk, 'workspace_id': self.practice.pk, 'user_id': self.user.pk}

        def addresses(patterns, root='/'):
            for one in patterns:
                path = root + str(one.pattern)
                if hasattr(one, 'url_patterns'):
                    yield from addresses(one.url_patterns, path)
                elif 'logout' not in path:
                    for name, value in ids.items():
                        path = path.replace(f'<uuid:{name}>', str(value))
                    yield path

        paths = [*addresses(urls.urlpatterns), f'/api/encounters/{document}/original?view=1',
                 f'/api/encounters/{document}/original?format=original', f'/api/dictations/{made.pk}/audio?part=0']
        self.assertEqual([path for path in paths if '<' in path], ['/api/reports/<uuid:report_id>/download'])
        use_throttle(self)
        operator = operators.admin_client(models.User.objects.create_user(username='synthetic-operator-talk'))
        opening = operator.post(f'/ops/encounters/{document}/content', {'reason': 'practice_check', 'reference': 'T-1'})
        self.assertEqual(opening['Location'], f'/ops/encounters/{document}?done=opened')
        readers = {'coder': ds.doctor_client(ds.reviewer(self.practice, name_to_print='Dr Coder Synthetic')[0]),
                   'viewer': ds.doctor_client(ds.viewer(self.practice)[0]),
                   'owner': ds.doctor_client(ds.owner(self.practice)[0]), 'operator': operator}
        for who, client in readers.items():
            read = {path: client.get(path) for path in paths}
            for path, answer in read.items():
                with self.subTest(who=who, path=path):
                    self.assertNotIn('ZZSAIDZZ', opened(answer.content))
            # that they were open: a member reads the note, an operator the page with the document's content open
            here = 'id="content-title"' if who == 'operator' else 'no tenderness'
            self.assertTrue(any(here in opened(answer.content) for answer in read.values()), who)
            self.assertGreater(sum(answer.status_code == 200 for answer in read.values()), 5, who)
            if who != 'operator':
                found = client.post('/api/encounters/search', {'text': 'ZZSAIDZZ'}, content_type='application/json')
                self.assertEqual((found.status_code, found.json()['encounters']), (200, []))
        for model in apps.get_app_config('studio').get_models():
            self.assertNotIn('ZZSAIDZZ', str(list(model.objects.values())), model)
        self.assertIn(PLANTED, self.client.get(f'/api/dictations/{made.pk}/words').content.decode())
