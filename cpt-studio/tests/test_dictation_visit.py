"""A visit recorded whole, doctor and patient together (DA-21): what dictation.visit says of one and not of a dictation,
its start (nobody's visit begins before its doctor confirmed that everyone in the room was asked and said yes), its row
in the list and its detail, what was said on it (/words), the pieces its recording is sent in, and what is still owed
before a real patient's. A dictation stays what it was. Synthetic data only."""
from __future__ import annotations

import sys
import uuid
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import TestCase, override_settings

from dictation import models as dm
from dictation import owed, printzone, visit
from studio import models, read_audit
from tests import dictation_support as ds
from tests.test_dictation_api import (NOT_FOUND, DictationCase, answer_problems, pcm, shape_problems, start_body, typed)

sys.path.insert(0, str(Path(settings.BASE_DIR) / 'ops'))
import scan_dictation  # noqa: E402

BREAKS = [{'after': 6, 'why': 'paused', 'seconds': 75, 'at_ms': 6900},
          {'after': 6, 'why': 'unread', 'seconds': 40, 'at_ms': 6900},
          {'after': 12, 'why': 'lost', 'seconds': 8, 'at_ms': 12900}]
PIECE = b'\x00\x01' * 240_000  # fifteen seconds, the most a piece holds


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
        self.assertEqual(scan_dictation.scan_answer(told), [])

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

    def test_the_detail_says_what_was_recorded_and_when_everyone_agreed(self):
        for one in (ds.visit(self.membership), ds.dictation(self.membership)):
            with self.subTest(recorded_as=one.recorded_as):
                answer = self.client.get(f'/api/dictations/{one.pk}').json()
                self.assertEqual(answer_problems(answer, 'detail'), [])
                self.assertEqual((answer['recorded_as'], answer['agreed']), (
                    one.recorded_as, printzone.stamp(one.agreed_at) if one.agreed_at else None))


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
        self.assertEqual(scan_dictation.scan_answer(answer, [version.text]), [])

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
