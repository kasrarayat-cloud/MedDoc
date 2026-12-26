"""The review repair of Dictation Studio (laneINT2/REVIEW-REPAIR-1.md; the lead's D570), less the parts of the note the
agents now write (the owner's D1304; tests.test_dictation_review holds the note's review, Sign and billing): each
confirmed finding of the multi-lens refutation ported from its lens's reproduction. Lane A's routes, the worker and its
settle, the sweeps, the waiting hand-offs. Fakes and synthetic data only: no vendor or AI call, no network."""
from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from dictation import access, handoff, jobs, sweeps, worker
from dictation import models as dm
from dictation import views
from dictation.speech import client, elevenlabs, fake
from studio import billing, client_contract, intake
from studio import models as house
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests.dictation_support import doctor_client
from tests.test_dictation_api import DictationCase, pcm

ROOT = Path(__file__).resolve().parents[1]
REAL_DISCARD = sweeps.discard  # lane F2's own Discard (lane A's DictationCase records a stand-in in its place)


# --- PAGE-1: every upload and Finish names its own dictation's start key, checked by the server ----------------------

class StartKeyTests(DictationCase):
    """PAGE-1's server half: a take recorded on one Dictate screen is never stored in another dictation, whatever page
    state sent it - the path's id and X-Dictation-Start, that dictation's own start key, must agree."""

    def test_a_segment_naming_another_dictations_start_key_is_refused_and_stores_nothing(self):
        a = ds.dictation(self.membership)
        b = ds.dictation(self.membership)
        writes = len(self.store.writes)
        self.assertRefusedWith(self.segment(a, 1, pcm(160), start=str(b.client_key)), 409, 'start_key_other')
        self.assertRefusedWith(self.segment(a, 1, pcm(160), start=''), 400, 'start_key_required')
        self.assertRefusedWith(self.segment(a, 1, pcm(160), start='not-a-key'), 400, 'start_key_required')
        self.assertEqual(len(self.store.writes), writes)
        self.assertFalse(dm.AudioSegment.objects.filter(dictation=a).exists())
        self.assertEqual(self.segment(a, 1, pcm(160)).status_code, 201)  # its own key: stored

    def test_a_finish_naming_another_dictations_start_key_is_refused_and_queues_nothing(self):
        a = ds.dictation(self.membership)
        b = ds.dictation(self.membership)
        self.assertEqual(self.segment(a, 1, pcm(160)).status_code, 201)
        self.assertRefusedWith(self.finish(a, 1, 320, start=str(b.client_key)), 409, 'start_key_other')
        self.assertRefusedWith(self.finish(a, 1, 320, start=''), 400, 'start_key_required')
        self.assertEqual(dm.Dictation.objects.get(pk=a.pk).state, dm.Dictation.RECORDING)
        self.assertFalse(dm.DictationJob.objects.filter(dictation=a).exists())
        self.assertEqual(self.finish(a, 1, 320).status_code, 200)

    def test_the_detail_gives_the_start_key_the_page_names_again(self):
        a = ds.dictation(self.membership)
        answer = self.client.get(f'/api/dictations/{a.pk}', HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION)
        self.assertEqual(answer.json()['client_key'], str(a.client_key))
        self.assertIs(answer.json()['coding_waits'], False)


# --- FAIL-4, ACC-1, ACC-3, ACC-4: a held dictation is discarded and swept like any other ------------------------------

@override_settings(DICTATION='on', FILES_ENCRYPTION='off', FILES_KEK_FILE='')
class HeldDiscardTests(DictationCase):
    """Lane F2's own Discard behind lane A's route (not DictationCase's stand-in): a dictation whose own run set a vendor
    hold is discarded at once, in the doctor's own words, with one audit row, and the hold stands on a hold anchor."""

    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(sweeps, 'discard', REAL_DISCARD))

    def held(self, purpose=dm.DictationRun.TRANSCRIBE, account='elevenlabs'):
        dictation = ds.dictation(self.membership, state=dm.Dictation.FAILED)
        dm.Dictation.objects.filter(pk=dictation.pk).update(failure_kind='hold')
        run = ds.speech_run(dictation, state=dm.DictationRun.FAILED, transcription_id='')
        dm.DictationRun.objects.filter(pk=run.pk).update(purpose=purpose, account=account, http_status=401)
        hold = dm.DictationHold.objects.create(account=account, reason='auth', http_status=401, run=run)
        return dictation, run, hold

    def test_a_held_dictation_is_discarded_at_once_and_its_hold_stands_on_an_anchor(self):
        dictation, run, hold = self.held()
        response = self.client.post(f'/api/dictations/{dictation.pk}/discard')
        self.assertEqual((response.status_code, response.json()), (200, {'id': str(dictation.pk), 'discarded': True}))
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())
        self.assertTrue(jobs.standing_holds('elevenlabs').filter(pk=hold.pk).exists(), 'the account stays held')
        anchor = dm.Dictation.objects.get(runs=run)
        self.assertEqual((anchor.author_id, anchor.state, anchor.typed), (None, sweeps.HELD_ANCHOR, {}))
        # ACC-4: the act's one audit row, lane A's
        rows = house.AuditEvent.objects.filter(event='dictation.discarded')
        self.assertEqual([row.data for row in rows], [{'dictation': str(dictation.pk), 'sends': []}],
                         'its send is on the anchor, and is recorded when that goes')
        # the anchor is nobody's: no list shows it, every route answers its id the missing one's 404
        listed = self.client.get('/api/dictations', HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION).json()
        self.assertEqual(listed['dictations'], [])
        self.assertEqual(self.client.get(f'/api/dictations/{anchor.pk}',
                                         HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION).status_code, 404)

    def test_a_note_run_in_flight_is_refused_in_its_own_words(self):
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING)
        run = ds.speech_run(dictation, state=dm.DictationRun.SENDING)
        dm.DictationRun.objects.filter(pk=run.pk).update(purpose=dm.DictationRun.WRITE_NOTE, account='anthropic')
        response = self.client.post(f'/api/dictations/{dictation.pk}/discard')
        self.assertRefusedWith(response, 409, 'discard_while_writing')
        self.assertEqual(views.SENTENCES['discard_while_writing'], 'Writing the document. You can discard it when this ends.')
        self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())

    def test_the_unsigned_sweep_deletes_a_held_dictation_at_its_window(self):
        dictation, run, hold = self.held(purpose=dm.DictationRun.WRITE_NOTE, account='anthropic')
        dm.Dictation.objects.filter(pk=dictation.pk).update(last_change_at=timezone.now() - timedelta(days=31))
        counts = sweeps.run(timezone.now())
        self.assertEqual((counts['expired'], counts['skipped_held']), (1, 0))
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())
        self.assertTrue(jobs.standing_holds('anthropic').filter(pk=hold.pk).exists())


# --- FAIL-5, FAIL-6: a failed transcription can be tried again; a paid answer is never lost ---------------------------

LIVE_REF = 'docs/foundation/rulings/synthetic-speech-go.md'
SPEECH_ON = override_settings(DICTATION='on', SYNTHETIC_ONLY=True, SPEECH_AUTHORIZATION_REF=LIVE_REF,
                              DICTATION_CEILING_USD='3', DICTATION_VENDOR_DELETE='hold')


class TranscribeAgainTests(TestCase):
    """The failure lens's reproduction (tests/test_lens_failure_speech.py): lane W's real worker and settle, the speech
    fake, lane F's store in memory; Try again through lane A's real route."""

    def setUp(self):
        self.enterContext(SPEECH_ON)
        self.enterContext(speech.sealing('off'))
        self.store = self.enterContext(speech.memory_store())
        self.enterContext(mock.patch('dictation.sweeps.run', return_value={}))
        self.workspace = ds.practice()
        self.user, self.membership = ds.reviewer(self.workspace)
        self.client = doctor_client(self.user)

    def recorded(self, seconds=2):
        frames = seconds * 16_000
        parts = [speech.pcm(min(16_000, frames - start), start=start) for start in range(0, frames, 16_000)]
        return speech.recorded(self.membership, parts, store=self.store)

    def tick(self, transport_):
        with mock.patch.object(client, 'engine', return_value=transport_):
            return worker.tick(timezone.now(), engine=transport_)

    def again(self, dictation):
        return self.client.post(f'/api/dictations/{dictation.pk}/transcribe-again', '{}', content_type='application/json',
                                HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION)

    def test_a_busy_503_is_tried_again_by_the_doctor_and_a_healthy_vendor_then_transcribes_it(self):
        dictation, _job = self.recorded()
        self.tick(fake.FakeTransport('unavailable_503'))
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, dictation.failure_kind), (dm.Dictation.FAILED, jobs.BUSY))
        response = self.again(dictation)
        self.assertEqual(response.status_code, 200, response.content[:300])
        self.assertEqual(response.json()['state'], dm.Dictation.TRANSCRIBING)
        healthy = fake.FakeTransport('ok')
        self.tick(healthy)
        dictation.refresh_from_db()
        self.assertEqual(dictation.state, dm.Dictation.TRANSCRIBED)
        self.assertEqual(len(healthy.sent), 1)
        event = house.AuditEvent.objects.get(event='dictation.transcribe_again')
        self.assertEqual(set(event.data), {'dictation', 'job'})

    def test_a_recording_that_could_not_be_read_back_is_tried_again_once_it_can_be(self):
        dictation, _job = self.recorded()
        with mock.patch('dictation.worker._the_wav', side_effect=worker.StorageProblem('KeyUnavailable')):
            nothing = fake.FakeTransport('ok')
            self.tick(nothing)
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, dictation.failure_kind, nothing.sent), (dm.Dictation.FAILED, jobs.STORAGE, []))
        self.assertEqual(self.again(dictation).status_code, 200)
        healthy = fake.FakeTransport('ok')
        self.tick(healthy)
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, len(healthy.sent)), (dm.Dictation.TRANSCRIBED, 1))

    def test_a_kind_no_new_run_can_cure_an_unknown_run_and_a_standing_hold_are_refused_writing_nothing(self):
        dictation, _job = self.recorded()
        self.tick(fake.FakeTransport('unavailable_503'))
        for kind, sentence in (('document', 'transcribe_again_not_now'), ('ceiling', 'transcribe_again_not_now')):
            dm.Dictation.objects.filter(pk=dictation.pk).update(failure_kind=kind)
            response = self.again(dictation)
            self.assertEqual((response.status_code, response.json()['error']), (409, views.SENTENCES[sentence]), kind)
        dm.Dictation.objects.filter(pk=dictation.pk).update(failure_kind=jobs.UNKNOWN_KIND)
        run = ds.speech_run(dictation, state=dm.DictationRun.UNKNOWN)
        self.assertEqual(self.again(dictation).json()['error'], views.SENTENCES['transcribe_again_operator'])
        dm.DictationRun.objects.filter(pk=run.pk).update(reconciled_at=timezone.now(), reconciled_by='Synthetic Op')
        refused = ds.speech_run(dictation, state=dm.DictationRun.FAILED, transcription_id='')
        dm.DictationHold.objects.create(account='elevenlabs', reason='auth', http_status=401, run=refused)
        self.assertEqual(self.again(dictation).json()['error'], views.SENTENCES['transcribe_again_held'])
        self.assertEqual(dm.DictationJob.objects.filter(dictation=dictation, state=dm.DictationJob.QUEUED).count(), 0)
        self.assertFalse(house.AuditEvent.objects.filter(event='dictation.transcribe_again').exists())

    def test_a_worker_death_after_the_paid_answer_requeues_the_stage_which_reuses_it(self):
        """FAIL-6: the stage died after its send succeeded and was settled, before the transcript was stored."""
        dictation, job = self.recorded()
        paid = fake.FakeTransport('ok', bills=True)

        def die(*args, **kwargs):
            raise KeyboardInterrupt('a worker that died here (an out-of-memory kill, a host reset)')
        with mock.patch.object(worker, '_transcribed', side_effect=die), self.assertRaises(KeyboardInterrupt):
            self.tick(paid)
        run = dm.DictationRun.objects.get(dictation=dictation)
        self.assertEqual((run.state, dm.DictationJob.objects.get(pk=job.pk).state),
                         (dm.DictationRun.SUCCEEDED, dm.DictationJob.RUNNING))
        swept = worker.mark_stale(now=timezone.now(), startup=True)
        self.assertEqual(swept['jobs'], 1)
        dictation.refresh_from_db()
        self.assertEqual(dictation.state, dm.Dictation.TRANSCRIBING, 'never failed: its paid answer waits')
        self.assertEqual(dm.DictationJob.objects.get(pk=job.pk).state, dm.DictationJob.QUEUED)
        self.tick(paid)
        dictation.refresh_from_db()
        self.assertEqual(dictation.state, dm.Dictation.TRANSCRIBED)
        self.assertEqual(len(paid.sent), 1, 'the paid answer is reused, never resent')

    def test_a_stage_that_kills_the_worker_each_time_ends_failed_and_try_again_reuses_the_answer(self):
        dictation, job = self.recorded()
        paid = fake.FakeTransport('ok', bills=True)
        for state in (dm.DictationJob.QUEUED, dm.DictationJob.QUEUED, dm.DictationJob.FAILED):
            with mock.patch.object(worker, '_transcribed', side_effect=KeyboardInterrupt), \
                    self.assertRaises(KeyboardInterrupt):
                self.tick(paid)
            worker.mark_stale(now=timezone.now(), startup=True)
            self.assertEqual(dm.DictationJob.objects.get(pk=job.pk).state, state)
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, dictation.failure_kind), (dm.Dictation.FAILED, jobs.FAILED_KIND))
        self.assertEqual(self.again(dictation).status_code, 200)
        self.tick(paid)
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, len(paid.sent)), (dm.Dictation.TRANSCRIBED, 1))


# --- FAIL-3: an answered overload holds nothing against the ceiling ---------------------------------------------------

class CeilingHoldTests(TestCase):
    def test_an_answered_5xx_with_no_usage_holds_nothing_as_the_coders_reading_does(self):
        dictation = ds.dictation(ds.reviewer(ds.practice())[1])
        for status in (500, 503, 529):
            run = dm.DictationRun.objects.create(
                dictation=dictation, purpose=dm.DictationRun.WRITE_NOTE, account='anthropic', state=dm.DictationRun.FAILED,
                sent=True, http_status=status, usage={}, worst_case_units=133_600_000, request_sha256='1' * 64)
            self.assertEqual(jobs.held_units(run), 0, status)
        self.assertEqual(jobs.spent_usd(dictation), Decimal('0'))
        unknown = dm.DictationRun.objects.create(
            dictation=dictation, purpose=dm.DictationRun.WRITE_NOTE, account='anthropic', state=dm.DictationRun.UNKNOWN,
            sent=True, worst_case_units=133_600_000, request_sha256='2' * 64)
        self.assertEqual(jobs.held_units(unknown), 133_600_000, 'an outcome not known still holds its reserve')


# --- ACC-2: a word item the database cannot store never reaches a statement or a log ----------------------------------

class WordItemTests(TestCase):
    CANARY = 'ZZPATIENTZZ'

    def answer(self, word):
        return json.dumps({'text': f'Patient {self.CANARY} seen.', 'language_code': 'en', 'transcription_id': 'synth0001',
                           'words': [{'text': 'Patient', 'type': 'word', 'start': 0.0, 'end': 0.3},
                                     {'text': ' ', 'type': 'spacing', 'start': 0.3, 'end': 0.3},
                                     {'text': self.CANARY, 'type': 'word', 'start': 0.3, 'end': 0.8},
                                     {'text': ' ', 'type': 'spacing', 'start': 0.8, 'end': 0.8},
                                     {'text': word, 'type': 'word', 'start': 0.8, 'end': 1.0}]}).encode()

    def test_a_nul_or_a_lone_surrogate_in_a_word_item_is_unreadable_before_any_statement(self):
        for word in ('seen.\u0000', 'seen.\ud83d'):
            with self.subTest(word=repr(word)), self.assertRaises(elevenlabs.Unreadable):
                elevenlabs.transcript(self.answer(word), duration_ms=1000)
        self.assertEqual(elevenlabs.transcript(self.answer('seen.'), duration_ms=1000).text, f'Patient {self.CANARY} seen.')

    def test_the_workers_catch_all_logs_the_errors_type_never_its_message(self):
        dictation = ds.dictation(ds.reviewer(ds.practice())[1], state=dm.Dictation.TRANSCRIBING)
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.TRANSCRIBE, state='running')
        with mock.patch.object(worker, 'stage_transcribe', side_effect=RuntimeError(f'LINE 1: {self.CANARY} said')), \
                self.assertLogs('dictation.worker', level=logging.ERROR) as logged:
            worker.run_job(job, now=timezone.now())
        self.assertEqual([record.exc_info for record in logged.records], [None])
        self.assertNotIn(self.CANARY, '\n'.join(logged.output))
        self.assertIn('RuntimeError', '\n'.join(logged.output))


# --- FID-6: words confirmed with a line separator the note request refuses are refused at the confirmation -----------

class ConfirmLineBreakTests(DictationCase):
    def test_a_line_separator_inside_a_sentence_is_refused_and_stores_nothing(self):
        from tests.test_dictation_api import machine_transcript
        dictation = ds.dictation(self.membership)
        machine = machine_transcript(dictation, 'A six millimeter polyp was removed.')
        for separator in ('\u2028', '\u2029', '\u0085', '\x0b', '\x0c', '\x1c', '\x1d', '\x1e'):
            with self.subTest(separator=repr(separator)):
                response = self.post_json(f'/api/dictations/{dictation.pk}/transcript',
                                          {'text': f'A six millimeter{separator}polyp was removed.',
                                           'machine_sha256': machine.sha256, 'plays': 0})
                self.assertRefusedWith(response, 400, 'words_line_break')
        self.assertFalse(dm.TranscriptVersion.objects.filter(dictation=dictation, kind='doctor').exists())
        response = self.post_json(f'/api/dictations/{dictation.pk}/transcript',
                                  {'text': 'A six millimeter polyp was removed.\nNo complications.',
                                   'machine_sha256': machine.sha256, 'plays': 0})
        self.assertEqual(response.status_code, 201, 'a line feed is a line break the segments keep')


# --- PAGE-7: the page shows lane W's own words for a failed transcription ---------------------------------------------

class SentenceParityTests(TestCase):
    # the page's alone, beside its button: no doctor reads the server's own
    ADDS = {jobs.UNAVAILABLE: ' Try again later.'}

    def rows(self, name):
        """{kind: (its sentence, whether Try again is offered)} of the page's table ``name``."""
        source = (ROOT / 'dictation' / 'static' / 'dictation' / 'dictation.js').read_text(encoding='utf-8')
        start = source.index(f'const {name} = {{')
        found = re.findall(r"^  ([a-z_]+): \['(.*)', (true|false)\],", source[start:source.index('};', start)], re.M)
        return {kind: (sentence, again == 'true') for kind, sentence, again in found}

    def test_every_transcription_sentence_of_lane_w_is_the_pages_own(self):
        rows = self.rows('TRANSCRIPTION_FAILURES')
        for kind, sentence in jobs.TRANSCRIPTION_TEXT.items():
            with self.subTest(kind=kind):
                self.assertEqual(rows[kind][0], sentence + self.ADDS.get(kind, ''))

    def test_a_visits_sentences_are_the_same_on_both_sides_and_say_what_the_button_does(self):
        rows = self.rows('VISIT_TRANSCRIPTION_FAILURES')
        settled = rows.pop('settled')  # the page's own: an outcome nobody knew, looked at since
        self.assertEqual(settled, rows[jobs.UNKNOWN_KIND])
        said = {kind: sentence + self.ADDS.get(kind, '') for kind, sentence in jobs.VISIT_TRANSCRIPTION_TEXT.items()}
        self.assertEqual({kind: sentence for kind, (sentence, _again) in rows.items()}, said)
        self.assertEqual(set(rows), set(jobs.FAILURE_KINDS) - {jobs.DECLINED})  # only the note's writer declines
        for kind, (sentence, again) in rows.items():
            with self.subTest(kind=kind):
                self.assertEqual(jobs.transcription_text(kind, visit=True) + self.ADDS.get(kind, ''), sentence)
                self.assertEqual(again, kind not in (jobs.CEILING, jobs.NOTHING))
                if not again:  # what cannot be tried again says what to do instead
                    self.assertIn('Dictate the note in a new dictation.', sentence)
                    self.assertNotIn('Try again', sentence)
                # nobody can record a visit again, and nothing in it is a doctor's dictation
                self.assertNotRegex(sentence.lower(), r'record (?:it|the|again)|this dictation|your words')
        self.assertEqual(jobs.transcription_text('a kind nobody knows', visit=True),
                         jobs.VISIT_TRANSCRIPTION_TEXT[jobs.FAILED_KIND])


class WaitingFairnessTests(TestCase):
    """SV-1 of the server lens: the waiting hand-offs take their notes practice by practice, so a paused practice's
    notes, a closed practice's or a doctor's who may no longer dictate never hold another practice's coding."""

    def pastes(self, membership, user, count):
        for n in range(count):
            intake.create_encounter(membership=membership, user=user, title=f'Synthetic pasted note {n}',
                                    text=f'Synthetic pasted note number {n}.', client_key=uuid.uuid4())

    def waiting(self, membership, signed_at):
        return ds.dictation(membership, state=dm.Dictation.SIGNED, now=signed_at, signed_at=signed_at)

    def linked(self, dictation):
        return dm.DictationLink.objects.filter(dictation=dictation).exists()

    @override_settings(BILLING='enforce')
    def test_a_paused_practices_waiting_notes_never_hold_another_practices_note(self):
        base = timezone.now() - timedelta(days=2)
        paused = ds.practice()
        user_a, member_a = ds.reviewer(paused)
        self.pastes(member_a, user_a, 2)  # the starting credit held: its uploads paused for funds
        self.assertEqual(billing.figures(billing.account_for(paused)).paused, billing.NO_FUNDS)
        held = [self.waiting(member_a, base + timedelta(minutes=n)) for n in range(handoff.WAITING_BATCH)]
        _user_b, member_b = ds.reviewer(ds.practice())
        admitted = self.waiting(member_b, base + timedelta(hours=1))  # signed later; its practice admitted
        counts = handoff.hand_off_waiting(timezone.now())
        self.assertTrue(self.linked(admitted), counts)
        self.assertEqual(counts, {'handed_off': 1, 'waiting': 1, 'closed': 0, 'refused': 0})  # one try for the paused
        self.assertFalse(any(self.linked(note) for note in held))

    @override_settings(BILLING='off')
    def test_a_closed_practices_waiting_notes_never_hold_another_practices_note(self):
        base = timezone.now() - timedelta(days=2)
        closed = ds.practice()
        _user_a, member_a = ds.reviewer(closed)
        for n in range(handoff.WAITING_BATCH):
            self.waiting(member_a, base + timedelta(minutes=n))
        house.Workspace.objects.filter(pk=closed.pk).update(closed_at=timezone.now())
        _user_b, member_b = ds.reviewer(ds.practice())
        admitted = self.waiting(member_b, base + timedelta(hours=1))
        self.assertEqual(handoff.hand_off_waiting(timezone.now()),
                         {'handed_off': 1, 'waiting': 0, 'closed': 0, 'refused': 0})
        self.assertTrue(self.linked(admitted))

    @override_settings(BILLING='off')
    def test_a_doctor_who_may_no_longer_dictate_waits_unlogged_and_is_handed_off_once_he_may(self):
        practice = ds.practice()
        _user, member = ds.reviewer(practice)
        notes = [self.waiting(member, timezone.now() - timedelta(hours=3, minutes=n)) for n in range(3)]
        house.Membership.objects.filter(pk=member.pk).update(active=False)
        with self.assertNoLogs('dictation.handoff', level=logging.WARNING):
            for _tick in range(3):
                self.assertEqual(handoff.hand_off_waiting(timezone.now()),
                                 {'handed_off': 0, 'waiting': 0, 'closed': 0, 'refused': 0})
        house.Membership.objects.filter(pk=member.pk).update(active=True)
        self.assertEqual(handoff.hand_off_waiting(timezone.now())['handed_off'], 3)
        self.assertTrue(all(self.linked(note) for note in notes))

    def test_the_pass_reads_access_may_dictate_s_rule_for_every_membership_shape(self):
        """waiting_notes() reads in SQL the rule access.may_dictate reads in Python (the one _parties checks): held to it
        here for every shape of membership and account, so the two readers cannot drift apart. Each shape in a practice
        of its own since the lead's ruling on departed doctors (D584; laneINT2/MERGE-TEMPLATES.md): a practice with an
        active owner hands off every member's waiting note, under that owner when its doctor may no longer dictate, so
        one practice's shapes would decide each other's (tests/test_dictation_departed.py holds the owner's rule)."""
        expected, shapes = set(), 0
        for active in (True, False):
            for role in (house.Membership.OWNER, house.Membership.REVIEWER, house.Membership.VIEWER):
                for kind in (house.User.HUMAN, house.User.AGENT):
                    for user_active in (True, False):
                        user, member = ds.reviewer(ds.practice())
                        note = self.waiting(member, timezone.now() - timedelta(hours=1))
                        house.Membership.objects.filter(pk=member.pk).update(active=active, role=role)
                        house.User.objects.filter(pk=user.pk).update(actor_kind=kind, is_active=user_active)
                        member = house.Membership.objects.select_related('user').get(pk=member.pk)
                        if access.may_dictate(member):
                            expected.add(note.pk)
                        shapes += 1
        self.assertEqual(shapes, 24)
        self.assertEqual(len(expected), 2, 'an active owner and an active reviewer, each a person with an active account')
        self.assertEqual(set(handoff.waiting_notes().values_list('pk', flat=True)), expected)


class SettleFallbackLogTests(TestCase):
    """SV-2 of the server lens: a settle whose own write fails and whose fallback fails too logs error types only."""
    CANARY = 'QQDICTATEDQQ'

    def test_a_settle_whose_fallback_fails_too_logs_types_never_the_answer(self):
        dictation = ds.dictation(ds.reviewer(ds.practice())[1], state=dm.Dictation.TRANSCRIBING)
        run = ds.speech_run(dictation, state=dm.DictationRun.SENDING)
        body = json.dumps({'text': f'Patient {self.CANARY} seen.', 'transcription_id': 'synth0001'}).encode()
        # an answered status the column refuses (http_status >= 0): the settle and its fallback both write it
        outcome = jobs.Outcome(state=jobs.UNKNOWN, sent=True, failure_kind=jobs.UNKNOWN_KIND, http_status=-1,
                               response_bytes=body, error='HTTP -1: unknown')
        with self.assertLogs('dictation.jobs', level=logging.ERROR) as logged:
            jobs.settle(run, outcome)
        text = '\n'.join(logged.output)
        self.assertEqual(len(logged.records), 2, text)
        self.assertEqual([record.exc_info for record in logged.records], [None, None])
        self.assertNotIn(self.CANARY, text)
        self.assertNotIn(self.CANARY.encode().hex(), text)
        self.assertIn('IntegrityError', text)


class AnswerLanguageTests(TestCase):
    """SV-3 of the server lens: the answer's language, like its text and its words, holds nothing the database cannot
    store - unreadable before any statement, never a stage that fails for good on every Try again."""

    def test_a_nul_or_a_lone_surrogate_in_the_language_is_unreadable(self):
        def answer(language):
            return json.dumps({'text': 'Patient seen.', 'language_code': language, 'transcription_id': 'synth0001',
                               'words': [{'text': 'Patient', 'type': 'word', 'start': 0.0, 'end': 0.4},
                                         {'text': ' ', 'type': 'spacing', 'start': 0.4, 'end': 0.4},
                                         {'text': 'seen.', 'type': 'word', 'start': 0.4, 'end': 0.9}]}).encode()
        for language in ('\ud800', 'en\u0000'):
            with self.subTest(language=repr(language)), self.assertRaises(elevenlabs.Unreadable):
                elevenlabs.transcript(answer(language), duration_ms=1000)
        self.assertEqual(elevenlabs.transcript(answer('en'), duration_ms=1000).language, 'en')
