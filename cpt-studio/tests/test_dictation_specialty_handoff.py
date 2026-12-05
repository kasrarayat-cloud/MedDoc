"""D572's TOLD 8 for dictated notes - "A dictated note made with one of the practice's own note types is not checked, one
made with a general note type is, and the doctor's signature is never held up" - with the specialty check's DESIGN 5.5
and the two semantic follow-ups its 9.3 gives the second branch to merge: (a) dictation.handoff._hand_off calls
studio.specialty.from_template right after intake.create_encounter returns, inside the signing transaction, with the
signed draft's template specialty; (b) a practice is offered the own note types of every specialty it holds
(studio.specialty.held) and the general set.

Every note goes through dictation's own hand-off (handoff.hand_off inside the signing transaction, as lane N's sign view
calls it; one case through the sign route itself) and the real coding job (studio.jobs.run_job: studio.specialty.gate
before the coder's first request), the shared fake coder answering the check's reads and the coder's - never a real AI
call. Money is the ledger's rows: a stop charges nothing; Code it charges once. Each test fails first on 0d89fbf3, the
merge before the wiring (laneINT2/merge-main/ff2): its own-type assertion, the one 0d89fbf3 cannot meet. Synthetic
data only."""
from __future__ import annotations

from unittest import mock

from django.db import transaction
from django.test import Client, TestCase, override_settings

from dictation import access, handoff, library
from dictation import models as dm
from studio import jobs, models, specialty, state
from studio.fable import client as fable_client
from tests import dictation_support as ds
from tests import test_dictation_handoff as h
from tests import test_specialty_check as sc
from tests.support import coding as f
from tests.support import rounds as r

GI, ORTHO = 'gastroenterology', 'orthopedic-surgery'
CODER = ['reader', 'checker']  # the coder's own reads: what a note never checked is sent
CHECKED = ['specialty_text', 'specialty_pages', 'reader', 'checker']  # the check's two reads first


class DictatedNoteCase(h.HandOffCase):
    """A gastroenterology practice (dictation_support.practice) and its doctor, as the hand-off's own tests make them."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(jobs, 'REQUEUE_SECONDS', 0)
        patcher.start()
        self.addCleanup(patcher.stop)

    def note(self, template_id):
        """A note signed on ``template_id`` at version 2 and handed off in its signing transaction: its encounter."""
        dictation = ds.dictation(self.membership, state=dm.Dictation.REVIEW, typed=h.STARTED, template_id=template_id,
                                 template_version=2)
        with self.captureOnCommitCallbacks(execute=True):
            with transaction.atomic():
                signature, text = self.signed(dictation=dictation)
                revision = self.hand_off(signature, text, dictation=dictation)
        self.assertTrue(dm.NoteSignature.objects.filter(pk=signature.pk).exists(), 'the signature committed')
        return revision.encounter

    def coded(self, a=None, b=None, c=None):
        """The next queued job run through the real code job, the fake coder answering the check's reads (a, b, c) and
        the coder's own; the fake, whose roles say what was sent."""
        fake = f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)), checker=f.succeeded(r.checker_message(r.CHECKER)),
                           counted=f.COUNTED, specialty_text=a, specialty_pages=b, specialty_ref=c)
        with mock.patch.object(fable_client, 'coder', return_value=fake), self.captureOnCommitCallbacks(execute=True):
            job = jobs.claim_next()
            self.assertIsNotNone(job, 'a coding job was queued')
            jobs.run_job(job)
        return fake

    def stop(self, enc):
        """Read A and read B both say Orthopedic Surgery, A citing words the note itself prints (so A is verified and no
        referee is asked)."""
        return sc.other(words='6 mm polyp removed by cold snare', text=enc.current_revision.pasted_text), \
            sc.other(cited=False)

    def record(self, enc):
        return models.CodingRound.objects.get(encounter=enc, number=1).specialty_check

    def ledger(self, enc):
        return [(row.kind, row.amount_cents) for row in models.LedgerEntry.objects.filter(encounter=enc).order_by('id')]

    def charges(self, enc):
        return [cents for kind, cents in self.ledger(enc) if kind == 'document_charge']

    def state_of(self, enc):
        enc.refresh_from_db()
        return enc.state

    def acted(self, enc, act):
        client = Client()
        client.force_login(self.user)  # the dictating doctor: a person at the practice, who may choose
        return client.post(f'/api/encounters/{enc.pk}/{act}', data={}, content_type='application/json')

    def assert_own_type(self, enc, slug=GI, mode='on'):
        record = self.record(enc)
        self.assertIsNotNone(record, 'a note on the practice\'s own note type is recorded as its specialty')
        self.assertEqual((record['outcome'], record['settled_by'], record['specialty'], record['mode']),
                         ('template', 'template', slug, mode))
        self.assertTrue(models.AuditEvent.objects.filter(encounter=enc, event='specialty.template').exists())


@override_settings(SPECIALTY_CHECK='on', BILLING='record')  # billing's every row written (off: every hook inert)
class TheOwnersToldDefaultTests(DictatedNoteCase):
    def test_a_note_on_the_practices_own_note_type_is_recorded_as_its_specialty_never_checked_and_charged_once(self):
        enc = self.note('gi.colonoscopy')
        self.assert_own_type(enc)
        fake = self.coded()
        self.assertEqual(fake.roles(), CODER, 'never checked: the coder alone is sent')
        self.assertEqual(models.CodingRound.objects.get(encounter=enc, number=1).state, models.CodingRound.DONE)
        self.assertEqual(len(self.charges(enc)), 1, 'coded and charged once, as any document')

    def test_a_note_on_a_general_note_type_is_checked_before_coding_like_a_paste(self):
        own = self.note('gi.colonoscopy')
        self.assert_own_type(own)  # the contrast, beside it: its own type is not checked
        self.assertEqual(self.coded().roles(), CODER)
        general = self.note('general.consultation')
        self.assertIsNone(self.record(general), 'a general note type is not the practice\'s own: nothing recorded')
        fake = self.coded(sc.ours(), sc.ours())
        self.assertEqual(fake.roles(), CHECKED, 'checked before the coder, as a paste is')
        self.assertEqual(len(self.charges(general)), 1)

    def test_a_general_note_the_check_stops_is_charged_nothing_and_offers_code_it_and_dont_code_it(self):
        own = self.note('gi.colonoscopy')
        self.assert_own_type(own)
        self.coded()
        stopped = self.note('general.consultation')
        fake = self.coded(*self.stop(stopped))
        self.assertEqual(fake.roles()[:2], ['specialty_text', 'specialty_pages'])
        self.assertEqual(self.state_of(stopped), state.OTHER_SPECIALTY)
        self.assertEqual(self.charges(stopped), [], 'a stop charges nothing')
        self.assertEqual([kind for kind, cents in self.ledger(stopped)], ['not_charged'])
        self.assertEqual(sum(cents for _kind, cents in self.ledger(stopped)), 0)
        self.assertEqual(self.acted(stopped, 'retry').status_code, 201)  # Code it
        self.assertEqual(self.coded().roles(), CODER, 'Code it is never checked again')
        self.assertEqual(len(self.charges(stopped)), 1, 'Code it charges once')
        other = self.note('general.follow_up')
        self.coded(*self.stop(other))
        self.assertEqual(self.acted(other, 'not-coded').status_code, 200)  # Don't code it: final, never charged
        self.assertEqual((self.state_of(other), self.charges(other)), (state.NOT_CODED, []))

    def test_the_signature_is_never_held_up_the_check_runs_in_the_coding_job_after_the_hand_off(self):
        own = self.note('gi.colonoscopy')
        self.assert_own_type(own)
        general = self.note('general.procedure')  # committed with its signature, its first round queued, nothing read
        self.assertEqual(models.CodingRound.objects.get(encounter=general, number=1).state, models.CodingRound.QUEUED)
        self.assertFalse(models.ProviderRun.objects.filter(encounter=general).exists(), 'no read inside the signing')

    def test_a_letter_is_never_coded(self):
        own = self.note('gi.colonoscopy')
        self.assert_own_type(own)
        dictation = ds.dictation(self.membership, state=dm.Dictation.REVIEW, typed=h.STARTED,
                                 template_id='general.letter', template_version=2)
        before = models.Encounter.objects.count()
        with self.assertRaises(handoff.HandOffRefused) as refused:
            with transaction.atomic():
                signature, text = self.signed(dictation=dictation)
                self.hand_off(signature, text, dictation=dictation)
        self.assertEqual(refused.exception.reason, 'not_coded')
        self.assertEqual(models.Encounter.objects.count(), before, 'no document, no check, no charge')
        self.assertFalse(models.LedgerEntry.objects.filter(encounter__workspace=self.workspace,
                                                           encounter__created_at__gte=own.created_at)
                         .exclude(encounter=own).exists())


@override_settings(BILLING='record')
class TheSwitchTests(DictatedNoteCase):
    """The check off, recording, on: a note on the practice's own note type is recorded as its specialty in every mode
    and never read; a general note type is read only where the switch reads documents."""

    def test_off_record_and_on(self):
        for mode, general_roles, stops in (('off', CODER, False), ('record', CHECKED, False), ('on', None, True)):
            with self.subTest(mode=mode), override_settings(SPECIALTY_CHECK=mode):
                own = self.note('gi.colonoscopy')
                self.assert_own_type(own, mode=mode)
                self.assertEqual(self.coded().roles(), CODER)
                self.assertEqual(len(self.charges(own)), 1)
                general = self.note('general.consultation')
                fake = self.coded(*self.stop(general))
                if stops:
                    self.assertEqual(self.state_of(general), state.OTHER_SPECIALTY)
                    self.assertEqual(self.charges(general), [])
                else:
                    self.assertEqual(fake.roles(), general_roles, f'{mode}: coded, never stopped')
                    self.assertEqual(len(self.charges(general)), 1)


@override_settings(SPECIALTY_CHECK='on', BILLING='record')
class SeveralSpecialtiesTests(DictatedNoteCase):
    """A gastroenterology practice an operator added Orthopedic Surgery to (studio.specialty.change)."""

    def setUp(self):
        super().setUp()
        models.Workspace.objects.filter(pk=self.workspace.pk).update(added_specialties=[ORTHO])
        self.workspace.refresh_from_db()

    def test_it_is_offered_each_specialtys_own_note_types_and_a_note_on_the_added_one_is_not_checked(self):
        workspace = models.Workspace.objects.select_related('category').get(pk=self.workspace.pk)
        offered = [record.id for record in library.enabled_templates(access.specialties(workspace))]
        self.assertTrue({'gi.colonoscopy', 'ortho.arthroscopy', 'general.consultation'} <= set(offered), offered)
        enc = self.note('ortho.arthroscopy')
        self.assert_own_type(enc, slug=ORTHO)
        self.assertEqual(self.coded().roles(), CODER)
        self.assertEqual(len(self.charges(enc)), 1)

    def test_a_note_on_a_specialty_removed_since_is_checked_like_a_paste(self):
        own = self.note('ortho.arthroscopy')
        self.assert_own_type(own, slug=ORTHO)  # while the practice holds it
        self.coded()
        models.Workspace.objects.filter(pk=self.workspace.pk).update(added_specialties=[])
        removed = self.note('ortho.arthroplasty')
        self.assertIsNone(self.record(removed))
        self.assertEqual(self.coded(sc.ours(), sc.ours()).roles(), CHECKED)
        self.assertEqual(len(self.charges(removed)), 1, 'checked, then coded and charged once')  # D640: money
        stopped = self.note('ortho.arthroplasty')
        self.coded(*self.stop(stopped))
        self.assertEqual((self.state_of(stopped), self.charges(stopped)), (state.OTHER_SPECIALTY, []), 'a stop: nothing')

    def test_lane_as_start_takes_the_added_specialtys_note_type_and_refuses_it_once_removed(self):
        """DESIGN 9.3 (b) where the doctor meets it: lane A's own start, the real library (no stand-in), takes a note type
        of a specialty the practice holds - its first's and the one added - and refuses one of a specialty it no longer
        holds; the general set always."""
        import json
        from tests.test_dictation_api import doctor_client, start_body
        client = doctor_client(self.user)

        @override_settings(DICTATION='on', FILES_ENCRYPTION='off', FILES_KEK_FILE='')  # as lane A's own tests
        def start(template_id):
            return client.post('/api/dictations', json.dumps(start_body(template_id=template_id, template_version=2)),
                               content_type='application/json')
        for template_id in ('ortho.arthroscopy', 'gi.colonoscopy', 'general.consultation'):
            with self.subTest(held=template_id):
                self.assertEqual(start(template_id).status_code, 201, template_id)
        models.Workspace.objects.filter(pk=self.workspace.pk).update(added_specialties=[])
        refused = start('ortho.arthroplasty')
        self.assertEqual(refused.status_code, 400, refused.content)
        self.assertEqual(dm.Dictation.objects.filter(template_id='ortho.arthroplasty').count(), 0)



class Sends:
    """A note writer stand-in (mode replay: no live gate, no count): it records each request and answers a refusal, so a
    stage that reached the writer ends 'declined', and one stopped before it ends otherwise. Nothing leaves the process."""
    mode, endpoint = 'replay', ''

    def __init__(self):
        self.requests = []

    def send(self, request):
        self.requests.append(request)
        return fable_client.message_outcome({
            'id': 'msg_synthetic_d640', 'type': 'message', 'role': 'assistant', 'model': 'claude-fable-5-2',
            'content': [{'type': 'text', 'text': '{}'}], 'stop_reason': 'refusal', 'stop_details': {'category': 'synthetic'},
            'usage': {'input_tokens': 1, 'output_tokens': 1}}, sent=False)


@override_settings(DICTATION='on', FILES_ENCRYPTION='off', FILES_KEK_FILE='', NOTE_MODE='replay')
class AStartedDictationKeepsItsNoteTypeTests(TestCase):
    """D640 (1), the lead's rule after the merge check (HAND-1 = MERGE-LENS-1): an operator's specialty change never stops
    a dictation already started (DESIGN 3.4). A dictation started on Orthopedic Surgery's note type, the specialty then
    removed in each state before review - his words waiting, the note being written, the note failed and written again -
    is written in that type, through lane A's routes and the dictation loop (claim_next, run_job; the writer a stand-in);
    a removed type still cannot START a dictation. Fails first on c8ded0c2 (laneINT2/d640/ff): the stage failed it
    'unavailable' with no send, and Write it again in its own type answered 409."""
    WORDS = 'In the right knee the medial meniscus tear was trimmed.'

    def setUp(self):
        from tests.test_dictation_api import doctor_client
        self.ws = ds.practice('Synthetic GI practice, Orthopedic Surgery added')
        self.user, self.membership = ds.reviewer(self.ws)
        self.client = doctor_client(self.user)
        self.assertEqual(specialty.change(self.workspace(), specialty.ADD, ORTHO), [ORTHO])

    def workspace(self):
        return models.Workspace.objects.select_related('category').get(pk=self.ws.pk)

    def remove(self):
        self.assertEqual(specialty.change(self.workspace(), specialty.REMOVE, ORTHO), [])

    def post(self, path, body):
        import json
        return self.client.post(path, json.dumps(body), content_type='application/json')

    def start(self, template_id='ortho.arthroscopy'):
        from tests.test_dictation_api import start_body
        return self.post('/api/dictations', start_body(template_id=template_id, template_version=2))

    def started(self):
        made = self.start()
        self.assertEqual(made.status_code, 201, made.content[:300])
        return dm.Dictation.objects.get(pk=made.json()['id'])

    def words(self, dictation):
        from tests.test_dictation_api import machine_transcript
        return machine_transcript(dictation, self.WORDS)  # the words ready to check

    def confirm(self, dictation, machine):
        answer = self.post(f'/api/dictations/{dictation.pk}/transcript', {'text': self.WORDS, 'machine_sha256': machine.sha256})
        self.assertEqual(answer.status_code, 201, answer.content[:300])

    def written(self, dictation):
        """The dictation loop's claim and run, the writer the stand-in: what it was sent, and the dictation after it."""
        from dictation import worker
        from dictation.note import request as note_request
        writer = Sends()
        with mock.patch.object(note_request, 'writer', return_value=writer):
            job = worker.claim_next()
            self.assertIsNotNone(job, 'the loop claimed the note')
            worker.run_job(job)
        dictation.refresh_from_db()
        return writer, dictation

    def assert_written_in_its_type(self, writer, dictation, when):
        self.assertEqual(len(writer.requests), 1, f'{when}: the note was sent to be written')
        self.assertNotEqual(dictation.failure_kind, 'unavailable', f'{when}: never "not available" for its own type')
        self.assertEqual((dictation.template_id, dictation.template_version), ('ortho.arthroscopy', 2))

    def test_removed_while_his_words_wait_the_note_is_still_written_in_its_type(self):
        dictation = self.started()
        machine = self.words(dictation)
        self.remove()
        self.confirm(dictation, machine)
        self.assert_written_in_its_type(*self.written(dictation), 'his words waiting')

    def test_removed_while_the_note_is_written_it_is_still_written(self):
        dictation = self.started()
        self.confirm(dictation, self.words(dictation))
        self.remove()
        self.assert_written_in_its_type(*self.written(dictation), 'being written')

    def test_failed_then_written_again_in_its_own_type_after_the_removal(self):
        dictation = self.started()
        self.confirm(dictation, self.words(dictation))
        self.written(dictation)  # the writer declines: the note failed, his words kept
        self.remove()
        again = self.post(f'/api/dictations/{dictation.pk}/write-again', {'template': 'ortho.arthroscopy'})
        self.assertEqual(again.status_code, 200, again.content[:300])
        self.assert_written_in_its_type(*self.written(dictation), 'written again')

    def test_a_removed_type_still_cannot_start_a_dictation_and_another_type_is_still_offered_by_the_current_ones(self):
        self.remove()
        refused = self.start('ortho.arthroscopy')
        self.assertEqual(refused.status_code, 400, refused.content[:300])
        self.assertEqual(self.start('general.procedure').status_code, 201)
        self.assertFalse(dm.Dictation.objects.filter(template_id='ortho.arthroscopy').exists())

    def test_hand2_a_review_read_reads_the_practices_specialties_with_its_workspace(self):
        """HAND-2 (LOW): compose.load reads added_specialties with the workspace, in one statement."""
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from dictation.note import compose
        dictation = ds.dictation(self.membership, state=dm.Dictation.REVIEW)
        note = dm.NoteDraft.objects.filter(dictation=dictation).first()
        if note is None:
            from tests import dictation_note_support as ns
            dictation, _draft = ns.review_dictation(self.membership, ns.clean_answer(), ns.CLEAN_TEXTS)
        with CaptureQueriesContext(connection) as seen:
            compose.load(dm.Dictation.objects.get(pk=dictation.pk))
        on_workspace = [q['sql'] for q in seen.captured_queries if 'FROM "studio_workspace"' in q['sql']]
        self.assertEqual(len(on_workspace), 1, on_workspace)
