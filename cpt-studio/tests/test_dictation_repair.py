"""The review repair of Dictation Studio's note path (laneINT2/REVIEW-REPAIR-1.md; the lead's D570): each confirmed
finding of the multi-lens refutation (workflow wf_d205ca7d-836) ported from its lens's reproduction into a test that
fails on fc1129857 and passes on the repair. Every lane real where the lens ran it real - the sign path's own walk (lane
T's replayed note, lane A's detail, the shipped page's own clicks under node, lane N's sign, lane R's hand-off into
studio.intake), lane A's routes, lane W's worker and settle, lane F2's sweeps - and billing set by override_settings
only. Replay, fakes and synthetic data only: no vendor or AI call, no network.

The page's own findings (PAGE-1 to PAGE-8, ID-1, FAIL-2's page half, FID-1 to FID-3's page half) are tested in
tests/frontend/dictation.test.cjs; their server halves are here. The repair's own attack (REVIEW-REPAIR-1.md section 4:
three lenses on 5aabe7da) is at the end: each counterexample a lens reproduced, failing first on 5aabe7da."""
from __future__ import annotations

import hashlib
import json
import logging
import uuid
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from dictation import access, handoff, jobs, sweeps, views_note, worker
from dictation import models as dm
from dictation import views
from dictation.note import checks
from dictation.render import note_document
from dictation.speech import client, elevenlabs, fake
from studio import billing, intake
from studio import models as house
from tests import dictation_note_support as ns
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests import test_dictation_sign_path as sign_path
from tests.test_dictation_api import DictationCase, doctor_client, pcm

ROOT = Path(__file__).resolve().parents[1]
REAL_DISCARD = sweeps.discard  # lane F2's own Discard (lane A's DictationCase records a stand-in in its place)
S = ns.sentence
src = ns.src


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
        answer = self.client.get(f'/api/dictations/{a.pk}', HTTP_X_CPT_STUDIO_CLIENT=sign_path.client_contract.VERSION)
        self.assertEqual(answer.json()['client_key'], str(a.client_key))
        self.assertIs(answer.json()['coding_waits'], False)


# --- FAIL-1: billing never blocks a signature; the coding waits and starts when funds return --------------------------

class BillingSignTests(sign_path.SignPathTests):
    """The owner's told default (D551): a doctor's signature is never blocked by billing; a signed dictated note's
    coding is charged like an upload; while the practice is paused its coding waits and starts when funds return. Run
    under --billing off, record and enforce, as the failure lens ran it (tests/test_lens_failure_billing.py)."""
    test_a_replayed_colonoscopy_is_signed_shown_coded_and_printed_byte_for_byte = None
    test_a_replayed_upper_endoscopy_signs_v1_d_26s_line_from_lane_ts_template = None

    def signable(self):
        dictation, _template = self.replayed('colonoscopy')
        detail, page, _acts = self.resolve(dictation)
        detail, page = self.checked(dictation, detail, page)  # D609: the lines he chose, checked first
        self.assertTrue(page['count']['signable'])
        return dictation, self.click(detail, {'action': 'sign-go'})

    def earlier_pastes(self, count):
        for n in range(count):
            intake.create_encounter(membership=self.membership, user=self.user, title=f'Synthetic pasted note {n}',
                                    text=f'Synthetic pasted note number {n}.', client_key=uuid.uuid4())

    def paused(self):
        return billing.figures(billing.account_for(self.practice)).paused

    def assertSignedAndCoded(self, dictation, *, price=None):
        link = dm.DictationLink.objects.get(dictation=dictation)
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        self.assertEqual(link.revision.pasted_text, signature.text)  # N13: the coded text is the signed text
        billable = house.BillableDocument.objects.filter(encounter_id=link.revision.encounter_id).first()
        if price is None:
            self.assertIsNone(billable)
        else:
            self.assertEqual(billable.price_cents, price)  # charged like an upload: the one flat price
        return link

    @override_settings(BILLING='off')
    def test_billing_off_signs_and_hands_off_at_once_with_no_billable_row(self):
        dictation, sign = self.signable()
        self.assertEqual(self.send(sign).status_code, 200)
        self.assertSignedAndCoded(dictation)
        self.assertFalse(self.detail(dictation)['coding_waits'])

    @override_settings(BILLING='record')
    def test_billing_record_signs_and_the_dictated_note_is_billable_like_an_upload(self):
        dictation, sign = self.signable()
        self.assertEqual(self.send(sign).status_code, 200)
        self.assertSignedAndCoded(dictation, price=billing.price_cents())

    @override_settings(BILLING='enforce')
    def test_enforce_paused_signs_the_note_and_its_coding_waits_until_funds_return(self):
        dictation, sign = self.signable()
        self.earlier_pastes(2)  # two documents held against the new practice's starting credit
        self.assertEqual(self.paused(), billing.NO_FUNDS)
        encounters = house.Encounter.objects.filter(workspace=self.practice).count()
        response = self.send(sign)
        self.assertEqual(response.status_code, 200, response.content[:400])  # the signature is never blocked
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        self.assertEqual(dm.NoteFile.objects.filter(signature=signature).count(), 2)
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.SIGNED)
        self.assertFalse(dm.DictationLink.objects.filter(dictation=dictation).exists())
        self.assertEqual(house.Encounter.objects.filter(workspace=self.practice).count(), encounters)
        waits = house.AuditEvent.objects.get(event='dictation.coding_waits')
        self.assertEqual(waits.data, {'dictation': str(dictation.pk), 'signature': str(signature.pk),
                                      'billing': billing.NO_FUNDS})
        detail = self.detail(dictation)
        self.assertEqual((detail['coding_waits'], detail['coded_document']), (True, None))
        # the dictation loop's tick: still paused, it waits and writes nothing
        self.assertEqual(worker.handoff.hand_off_waiting(timezone.now())['waiting'], 1)
        self.assertFalse(dm.DictationLink.objects.filter(dictation=dictation).exists())
        # funds return (an operator's bonus): the next tick hands it off, charged like an upload
        billing.give_bonus(billing.account_for(self.practice), amount_cents=800, reason='goodwill',
                           note='Synthetic bonus.', requested_by='Synthetic Operator', by=None, nonce=uuid.uuid4())
        self.assertIsNone(self.paused())
        self.assertEqual(worker.handoff.hand_off_waiting(timezone.now())['handed_off'], 1)
        link = self.assertSignedAndCoded(dictation, price=billing.price_cents())
        self.assertEqual(link.signature_id, signature.pk)
        detail = self.detail(dictation)
        self.assertEqual((detail['coding_waits'], detail['coded_document']),
                         (False, str(link.revision.encounter_id)))
        self.assertEqual(worker.handoff.hand_off_waiting(timezone.now()), {'handed_off': 0, 'waiting': 0, 'closed': 0,
                                                                            'refused': 0})

    @override_settings(BILLING='enforce')
    def test_enforce_with_funds_signs_and_hands_off_at_once(self):
        dictation, sign = self.signable()
        self.assertEqual(self.send(sign).status_code, 200)
        self.assertSignedAndCoded(dictation, price=billing.price_cents())

    @override_settings(BILLING='enforce')
    def test_the_waiting_hand_off_codes_the_service_date_and_insurance_the_signature_composed(self):
        dictation, sign = self.signable()
        self.earlier_pastes(2)
        self.assertEqual(self.send(sign).status_code, 200)
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        service, insurance = worker.handoff.coding_context(dictation, signature)
        self.assertEqual((service, insurance), ('2027-01-14', ds.TYPED['insurance']))
        billing.give_bonus(billing.account_for(self.practice), amount_cents=800, reason='goodwill',
                           note='Synthetic bonus.', requested_by='Synthetic Operator', by=None, nonce=uuid.uuid4())
        worker.handoff.hand_off_waiting(timezone.now())
        encounter = dm.DictationLink.objects.get(dictation=dictation).revision.encounter
        self.assertEqual(encounter.user_values, {'service_date': service, 'insurance': insurance})


# --- ID-1, PAGE-2: Sign signs exactly the lines drawn; never while a change is open --------------------------------

class EditBoxSignTests(sign_path.SignPathTests):
    """The identity lens's and the page lens's reproduction, every lane real: Edit on a sentence, words typed into its
    box and never saved, then Sign and the dialog's Sign. The page sends nothing; and a Sign made of what was drawn with
    the box open (a line missing) is refused by the server and writes nothing."""
    test_a_replayed_colonoscopy_is_signed_shown_coded_and_printed_byte_for_byte = None
    test_a_replayed_upper_endoscopy_signs_v1_d_26s_line_from_lane_ts_template = None

    def test_sign_with_an_edit_box_open_sends_nothing_and_a_digest_of_the_drawn_lines_is_refused(self):
        dictation, _template = self.replayed('colonoscopy')
        detail, page, _acts = self.resolve(dictation)
        detail, page = self.checked(dictation, detail, page)  # D609: the lines he chose, checked first
        self.assertTrue(page['count']['signable'])
        edit = next(button['dataset'] for button in page['buttons'] if button['dataset'].get('action') == 'edit-sentence')
        made = self.page(detail, {'kind': 'edit-then-sign', 'dataset': edit,
                                  'typed': 'Synthetic correction typed by the doctor and never saved.'})
        self.assertEqual(made['requests'], [], 'nothing is sent: no save, no sign')
        self.assertTrue(made['sign_disabled'], 'Sign is drawn off while the box is open')
        self.assertEqual(len(made['lines']), len(detail['review']['lines']) - 1, 'the edited line is not drawn')
        self.assertNothingSigned(dictation)
        # what was on the screen when Sign was pressed is not the note: a Sign of it is refused, writing nothing
        drawn = '\n'.join(made['lines'])
        by_hand = {'url': f'/api/dictations/{dictation.pk}/sign', 'method': 'POST',
                   'headers': {'Accept': 'application/json', sign_path.client_contract.HEADER:
                               sign_path.client_contract.VERSION, 'Content-Type': 'application/json'},
                   'body': json.dumps({'shown_sha256': hashlib.sha256(drawn.encode('utf-8')).hexdigest()})}
        self.assertRefused(self.send(by_hand), 409, 'changed')
        self.assertNothingSigned(dictation)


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
        self.assertEqual([row.data for row in rows], [{'dictation': str(dictation.pk)}])
        # the anchor is nobody's: no list shows it, every route answers its id the missing one's 404
        listed = self.client.get('/api/dictations', HTTP_X_CPT_STUDIO_CLIENT=sign_path.client_contract.VERSION).json()
        self.assertEqual(listed['dictations'], [])
        self.assertEqual(self.client.get(f'/api/dictations/{anchor.pk}',
                                         HTTP_X_CPT_STUDIO_CLIENT=sign_path.client_contract.VERSION).status_code, 404)

    def test_a_note_run_in_flight_is_refused_in_its_own_words(self):
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING)
        run = ds.speech_run(dictation, state=dm.DictationRun.SENDING)
        dm.DictationRun.objects.filter(pk=run.pk).update(purpose=dm.DictationRun.WRITE_NOTE, account='anthropic')
        response = self.client.post(f'/api/dictations/{dictation.pk}/discard')
        self.assertRefusedWith(response, 409, 'discard_while_writing')
        self.assertEqual(views.SENTENCES['discard_while_writing'], 'Writing the note. You can discard it when this ends.')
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
                                HTTP_X_CPT_STUDIO_CLIENT=sign_path.client_contract.VERSION)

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


# --- ACC-5: lane N's three routes record a probe as lane A's do -------------------------------------------------------

@override_settings(DICTATION='on')
class ProbeRecordTests(TestCase):
    def test_another_members_note_write_again_and_sign_answer_404_with_a_refused_row(self):
        practice = ds.practice()
        _doctor, membership = ds.reviewer(practice, name_to_print='Dr Owner Synthetic')
        dictation = ds.dictation(membership, state=dm.Dictation.REVIEW)
        colleague, _ = ds.reviewer(practice, name_to_print='Dr Colleague Synthetic')
        other = doctor_client(colleague)
        for route, body in (('note', {'draft': 1, 'op': {'op': 'delete', 'sentence': 's1'}}),
                            ('write-again', {'template': 'gi.colonoscopy'}), ('sign', {'shown_sha256': '0' * 64})):
            with self.subTest(route=route):
                response = other.post(f'/api/dictations/{dictation.pk}/{route}', json.dumps(body),
                                      content_type='application/json',
                                      HTTP_X_CPT_STUDIO_CLIENT=sign_path.client_contract.VERSION)
                self.assertEqual((response.status_code, response.json()), (404, {'error': 'Not found.'}))
                rows = house.AccessRecord.objects.filter(filters__route=route)
                self.assertEqual([(row.outcome, row.actor_id, row.filters) for row in rows],
                                 [('refused', colleague.pk, {'dictation': str(dictation.pk), 'route': route})])


# --- ID-2, ID-4: the page, the PDF and Word print a typed value in one order, with its spaces ---------------------------

class PrintableTests(TestCase):
    def test_arabic_digits_are_refused_as_right_to_left_letters_are_and_become_a_must_act_part(self):
        for value in ('Room \u0663 \u0661\u0665', 'Room \u0663-\u0661\u0665', 'Room \u0628'):
            with self.subTest(value=value):
                self.assertIsNotNone(note_document.printable_problem(value))
                self.assertEqual(checks.field_problem('place_of_service', value), 'unprintable')
        self.assertIsNone(note_document.printable_problem('Room 3 15'))
        self.assertEqual(checks.field_problem('place_of_service', 'Room 3 15'), '')

    def test_white_space_the_pdf_would_print_as_one_space_is_a_must_act_part(self):
        for value in ('Synthetic  Endoscopy Center', 'Synthetic\u2003Endoscopy', 'Synthetic\u202fCenter', 'Synthetic\u1680Center'):
            with self.subTest(value=repr(value)):
                self.assertEqual(note_document.printable_problem(value), 'white space the PDF would print as one space')
                self.assertEqual(checks.field_problem('place_of_service', value), 'unprintable')
        self.assertIsNone(note_document.printable_problem('Synthetic\u00a0Center'))  # printed as itself
        # the must-act part's own way out: the [Edit] stores the value with its white space runs one space
        self.assertEqual(checks.field_value('place_of_service', 'Synthetic  Endoscopy'), 'Synthetic Endoscopy')


# --- FID-1, FID-2: every must-act part is resolvable with its own buttons; a judged fact can be answered ------------

class ChecksRepairTests(TestCase):
    def session(self, sections, texts, set_aside=(), facts=(), template=None):
        raw = ns.answer(sections, set_aside=set_aside, facts=facts)
        return ns.Session(raw, texts, template=template or ns.PLAIN)

    def item(self, evaluation, item_id):
        return next(item for item in evaluation.review()['items'] if item['id'] == item_id)

    def test_an_unlocated_writer_sentence_offers_edit_and_delete_and_its_soft_hyphen_dead_end_resolves(self):
        session = self.session({'findings': [[S(src('S9', 'nothing'), text='No perfo\u00adration.')]]},
                               ['The cecum was reached.'], [ns.aside('S1', 'The cecum was reached.', why='other')])
        evaluation = session.evaluation()
        item = self.item(evaluation, 'n2:s1')
        self.assertEqual([choice['choice'] for choice in item['choices']], ['keep_own', 'edit', 'delete'])
        self.assertEqual(session.refused({'op': 'keep_own', 'sentence': 's1'}), 'keep_own')  # the writer's words: no
        delete = next(choice for choice in item['choices'] if choice['choice'] == 'delete')['op']
        after = session.do(delete)
        self.assertNotIn('n2:s1', [opened['id'] for opened in after.open])
        edit = next(choice for choice in item['choices'] if choice['choice'] == 'edit')
        self.assertEqual((edit['op'], edit['text']), ({'op': 'edit', 'sentence': 's1'}, 'text'))

    def test_the_doctor_answers_a_fact_the_writer_judged_dictated_and_his_answer_prints(self):
        template = ns.COLONOSCOPY
        fact_key = next(fact['key'] for fact in template['facts'] if fact['scope'] == 'note' and fact['label'])
        section = next(fact['section'] for fact in template['facts'] if fact['key'] == fact_key)
        session = self.session({section: [[S(src('S1', 'Given by me.'))]]}, ['Given by me.'],
                               facts=[ns.fact(fact_key, 'dictated', src('S1', 'Given by me.'))], template=template)
        judged = next(fact for fact in session.evaluation().review()['facts'] if fact['fact'] == fact_key)
        self.assertEqual((judged['state'], judged['reason']), ('resolved', 'dictated'))
        self.assertIn('typed', judged['choices'])
        after = session.do({'op': 'fact', 'fact': fact_key, 'item': '', 'answer': 'not_done'})
        answered = next(fact for fact in after.review()['facts'] if fact['fact'] == fact_key)
        self.assertEqual(answered['state'], 'answered')
        label = next(fact['label'] for fact in template['facts'] if fact['key'] == fact_key)
        self.assertIn(f'{label}: not done.', after.text)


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
    def test_every_transcription_sentence_of_lane_w_is_the_pages_own(self):
        source = (ROOT / 'dictation' / 'static' / 'dictation' / 'dictation.js').read_text(encoding='utf-8')
        start = source.index('const TRANSCRIPTION_FAILURES = {')
        block = source[start:source.index('};', start)]
        for kind, sentence in jobs.TRANSCRIPTION_TEXT.items():
            with self.subTest(kind=kind):
                self.assertIn(f"  {kind}: ['{sentence}',", block)


# === the repair's own attack (REVIEW-REPAIR-1.md section 4): each counterexample, failing first on 5aabe7da ===========

class AttackSignTests(sign_path.SignPathTests):
    """The sign lens's SG-2 to SG-5, every lane real: lane T's replayed note, lane A's detail, the shipped page's own
    clicks under node (its Sign through the box it opens), lane N's acts and sign."""
    test_a_replayed_colonoscopy_is_signed_shown_coded_and_printed_byte_for_byte = None
    test_a_replayed_upper_endoscopy_signs_v1_d_26s_line_from_lane_ts_template = None

    def replayed_typed(self, name, typed):
        """A replayed note whose dictation was started with the typed form ``typed`` (the start route stores an empty
        date as typed), written by lane T's stage."""
        from dictation import library
        from dictation.note import replay_answers, stage
        fixed = replay_answers.FIXED[name]
        template = library.load(*fixed.template)
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING, template_id=fixed.template[0],
                                 template_version=fixed.template[1], now=sign_path.NOW, typed=typed)
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=template.sha256)
        text = replay_answers.confirmed_text(name)
        dm.TranscriptVersion.objects.create(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text,
                                            segments=replay_answers.segment_rows(name), sha256=ds.sha(text),
                                            created_by=self.user)
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                             state=dm.DictationJob.RUNNING, params={}, requested_by=self.user)
        self.assertEqual(stage.write_note(job, now=sign_path.NOW).state, dm.DictationJob.SUCCEEDED)
        return dictation

    def test_sg2_a_second_sign_answers_the_signature_only_for_the_drawing_that_was_signed(self):
        dictation, _template = self.replayed('colonoscopy')
        r0, page0, _ = self.resolve(dictation)
        r0, page0 = self.checked(dictation, r0, page0)  # D609: the lines he chose, checked first
        stale = self.click(r0, {'action': 'sign-go'})  # tab B's Sign over its drawing r0, to arrive late
        place = next(button['dataset'] for button in page0['buttons']
                     if button['dataset'] == {'action': 'edit-typed', 'field': 'place_of_service'})
        self.assertEqual(self.send(self.click(r0, place, 'Synthetic Other Center')).status_code, 200)  # tab A edits
        again = self.click(self.detail(dictation), {'action': 'sign-go'})
        self.assertEqual(self.send(again).status_code, 200)  # tab A signs what it drew
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        self.assertRefused(self.send(stale), 409, 'changed')  # tab B is never answered "Signed" over r0
        repeat = self.send(again)  # the signed drawing's own Sign again (a double click, a lost answer): the signature
        self.assertEqual((repeat.status_code, repeat.json()['signature']), (200, str(signature.pk)))
        self.assertEqual(dm.NoteSignature.objects.filter(dictation=dictation).count(), 1)

    def test_sg3_his_one_click_answer_to_a_judged_fact_is_answered_again_with_the_pages_own_buttons(self):
        dictation, _template = self.replayed('colonoscopy')
        r0, page0, _ = self.resolve(dictation)
        fact = next(f for f in r0['review']['facts'] if f['fact'] == 'sedation_time' and f['state'] == 'resolved')
        one_click = next(button['dataset'] for button in page0['buttons'] if button['dataset'].get('action') == 'answer-fact'
                         and button['dataset'].get('fact') == fact['id']
                         and button['dataset'].get('choice') == 'not_applicable')
        self.assertEqual(self.send(self.click(r0, one_click)).status_code, 200)
        r1 = self.detail(dictation)
        fixed = f"{fact['label']}: not applicable."
        self.assertTrue(any(fixed in line['text'] for line in r1['review']['lines']), 'his answer prints its fixed line')
        offered = {button['dataset']['choice']: button['dataset'] for button in self.drawn(r1)['buttons']
                   if button['dataset'].get('action') == 'answer-fact' and button['dataset'].get('fact') == fact['id']}
        self.assertEqual(sorted(offered), sorted(choice for choice in fact['choices'] if choice != 'not_applicable'),
                         'the question is offered again, his own answer aside')
        self.assertIn('typed', offered)
        # Type it: his words take the fixed line's place
        self.assertEqual(self.send(self.click(r1, offered['typed'], 'Sedation from 10:02 to 10:20.')).status_code, 200)
        r2 = self.detail(dictation)
        self.assertFalse(any(fixed in line['text'] for line in r2['review']['lines']))
        typed = next(sentence['id'] for line in r2['review']['lines'] for sentence in line['sentences']
                     if sentence['text'] == 'Sedation from 10:02 to 10:20.')
        # and his typed answer deleted, the question is the writer's again: judged from his dictation, nothing fixed
        self.assertEqual(self.send(self.click(r2, {'action': 'delete-sentence', 'sentence': typed})).status_code, 200)
        r3 = self.detail(dictation)
        again = next(f for f in r3['review']['facts'] if f['id'] == fact['id'])
        self.assertEqual((again['state'], again['reason']), ('resolved', fact['reason']))
        self.assertFalse(any('Sedation from 10:02' in line['text'] or fixed in line['text'] for line in r3['review']['lines']))
        self.assertTrue(self.drawn(r3)['count']['signable'])

    def test_sg4_a_date_left_empty_at_the_start_says_its_form_and_takes_it_typed(self):
        dictation = self.replayed_typed('colonoscopy', dict(ds.TYPED, date_of_birth=''))
        r0 = self.detail(dictation)
        item = next(i for i in r0['review']['items'] if i['id'] == 'field:date_of_birth')
        self.assertIn('year-month-day, for example 1970-01-31', item['label'])
        answer = next(button['dataset'] for button in self.drawn(r0)['buttons'] if button['dataset'].get('action') == 'answer'
                      and button['dataset'].get('item') == 'field:date_of_birth')
        for value in ('01/01/1970', '1 Jan 1970', 'Jan 1, 1970'):
            with self.subTest(value=value):
                refused = self.send(self.click(r0, answer, value))
                self.assertRefused(refused, 409, 'field')
                self.assertEqual(refused.json()['error'], checks.REFUSALS['date'])
        self.assertEqual(self.send(self.click(r0, answer, '1970-01-01 ')).status_code, 200)
        self.assertIn('Date of birth: 1 Jan 1970', self.detail(dictation)['review']['identity_lines'])

    def test_sg5_a_line_reading_like_the_patient_line_is_refused_at_sign_in_its_own_words(self):
        dictation, _template = self.replayed('colonoscopy')
        r0, _page0, _ = self.resolve(dictation)
        sentence = next(line for line in r0['review']['lines'] if line['section'] == 'procedure'
                        and line['kind'] == 'sentence')['sentences'][0]['id']
        patient = r0['review']['identity_lines'][0]
        edit = {'action': 'edit-sentence', 'sentence': sentence}
        self.assertEqual(self.send(self.click(r0, edit, patient)).status_code, 200)
        r1 = self.detail(dictation)
        r1, _page1 = self.checked(dictation, r1, self.drawn(r1))  # D609: the edit is checked again with the lines
        refused = self.send(self.click(r1, {'action': 'sign-go'}))
        self.assertRefused(refused, 409, 'identity')
        self.assertEqual(refused.json()['error'], views_note.IDENTITY_LINE)
        self.assertNothingSigned(dictation)
        # the way out it names: the line changed, the note signs
        changed = next(line for line in r1['review']['lines'] if line['text'] == patient and line['kind'] == 'sentence')
        self.assertEqual(self.send(self.click(r1, {'action': 'edit-sentence', 'sentence': changed['sentences'][0]['id']},
                                              'The procedure was performed.')).status_code, 200)
        r2 = self.detail(dictation)
        r2, _page2 = self.checked(dictation, r2, self.drawn(r2))
        self.assertEqual(self.send(self.click(r2, {'action': 'sign-go'})).status_code, 200)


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
