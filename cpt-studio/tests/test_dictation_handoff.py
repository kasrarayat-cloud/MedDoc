"""Lane R: the hand-off of a signed note to CPT Studio's coding (DS-26 as revision 5 shrinks it; V1-D-19; D-DB-15).

Each case runs the part of lane N's signing transaction the hand-off sits in (signing.signed: the note document built,
the coding text rendered, the NoteSignature and the two NoteFile rows written), then dictation.handoff.hand_off:
- the coded document's sha256 (studio.fable.document.prepare, the coder's own) equals the signed text's, revision 1's
  pasted text is the signed text, the DictationLink names them, and the encounter's client_key is the signature's UUID;
- **a dictated note's coding request equals a paste's of the same text byte for byte** - the paste made through the
  API's own POST /api/encounters, both rounds coded through the shipped job path (studio.jobs.run_job) by one fake
  coder's answers - in a gastroenterology practice, with release 3's flags off and again with ICD10=on and
  AUTO_ANSWER=show, set before either encounter is made (studio/jobs.py fixes a round's ICD-10 mode as it is made);
- the title holds no typed field (as started or as edited), and the date of service and insurance are the
  composition's, never the typed form as started;
- a failure inside create_encounter, or a refusal after it, rolls back the signature, the files' rows, the link and the
  encounter; outside a transaction the hand-off refuses and writes nothing;
- the text must be the signed text (canonical, printable, the signature's own), the parties the signing ones (the
  dictating doctor, a person, his practice), the date and insurance well formed; a second hand-off of one signature
  makes no second encounter; nothing it writes or logs holds the patient, the name to print or a typed value;
- a note signed as a letter or a schedule, or whose draft does not say what it is, is never coded.

A whole note, its tables included, written by the agents, signed through its route and handed off:
tests/test_dictation_review.py.

Synthetic data only; no network: the fake coder answers in memory (tests.support.coding.FakeCoder).
"""
from __future__ import annotations

import hashlib
import logging
import uuid
import zoneinfo
from datetime import date, datetime
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.db import transaction
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from dictation import handoff
from dictation import models as dm
from dictation.render import note_document, note_docx, note_pdf, note_text
from studio import audit, features, jobs, models
from studio.fable import client as fable_client
from studio.fable import document as fable_document
from studio.fable import prompts
from tests import dictation_support as ds
from tests.support import coding as f
from tests.support import rounds as r

PACIFIC = zoneinfo.ZoneInfo('America/Los_Angeles')
WINTER = datetime(2027, 1, 14, 21, 30, tzinfo=PACIFIC)
# The typed form as started; lane N's composition carries the values as edited ([Edit] after start, V1-D-19)
STARTED = {'patient': 'ZZSTARTEDZZ Patient', 'date_of_birth': '1960-02-02', 'date_of_service': '2027-01-10',
           'place_of_service': 'ZZSTARTEDPLACEZZ Center', 'insurance': 'medicare',
           'referring_clinician': 'ZZSTARTEDREFZZ Example'}
EDITED = {'patient': 'ZZPATIENTZZ Edited', 'date_of_birth': '3 Mar 1961', 'date_of_service': '14 Jan 2027',
          'service_date': '2027-01-14', 'place_of_service': 'ZZEDITEDPLACEZZ Center', 'insurance': 'commercial',
          'referring_clinician': 'ZZEDITEDREFZZ Example'}


def composition(name, values=EDITED, *, sections=None):
    """dictation.compose's composition (dictation.render.note_document's contract), its lines as edited."""
    def line(key, label, text):
        return {'key': key, 'label': label, 'text': text}

    def section(title, *items, numbered=False):
        return {'title': title, 'numbered': numbered, 'columns': [], 'rows': [], 'items': list(items)}
    return {
        'title': 'Colonoscopy Report',
        'identity': [line('patient', 'Patient', values['patient']),
                     line('date_of_birth', 'Date of birth', values['date_of_birth'])],
        'header': [line('date_of_service', 'Date of service', values['date_of_service']),
                   line('place_of_service', 'Place of service', values['place_of_service']),
                   line('clinician', 'Clinician', name),
                   line('referring_clinician', 'Referring clinician', values['referring_clinician'])],
        'sections': sections or [
            section('Procedure', 'Colonoscopy with cold snare polypectomy.'),
            section('Sedation and monitoring', 'Propofol, given by the anesthesia team.'),
            section('Findings', 'In the sigmoid colon there was a 6 mm polyp removed by cold snare.',
                    'It was retrieved.', numbered=True)],
    }


def sha(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


class HandOffCase(TestCase):
    def setUp(self):
        super().setUp()
        self.workspace = ds.practice('Synthetic GI hand-off practice')
        self.user, self.membership = ds.reviewer(self.workspace)
        self.name = dm.PrintName.objects.filter(membership=self.membership).latest('id')
        self.dictation = ds.dictation(self.membership, state=dm.Dictation.REVIEW, typed=STARTED)

    def draft(self, dictation=None, answer=None):
        dictation = dictation or self.dictation
        run = dm.DictationRun.objects.create(
            dictation=dictation, purpose=dm.DictationRun.WRITE_NOTE, account=dm.DictationRun.ANTHROPIC,
            state=dm.DictationRun.SUCCEEDED, sent=True, request_sha256=ds.sha(uuid.uuid4().hex),
            requested_by=dictation.author)
        confirmed = dm.TranscriptVersion.objects.create(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR,
                                                        text='synthetic confirmed words', sha256=ds.sha('words'),
                                                        created_by=dictation.author)
        return dm.NoteDraft.objects.create(dictation=dictation, run=run, transcript=confirmed,
                                           template_id=dictation.template_id,
                                           template_version=dictation.template_version,
                                           template_sha256=dictation.template_sha256,
                                           answer=ds.answer_as(dictation.template_id) if answer is None else answer,
                                           answer_sha256=ds.sha('answer'))

    def signed(self, *, values=EDITED, dictation=None, user=None, print_name=None, signed_at=WINTER, answer=None):
        """The signing transaction's rows before the hand-off, as lane N's sign view writes them: the document built,
        the coding text rendered, the NoteSignature saved with that text, and both NoteFile rows. (The note files'
        bytes go to dictation.audio_store, lane F's, which this lane does not call.)"""
        dictation, user, print_name = dictation or self.dictation, user or self.user, print_name or self.name
        signature = dm.NoteSignature(dictation=dictation, draft=self.draft(dictation, answer), print_name=print_name,
                                     signed_by=user, signed_at=signed_at, shown_sha256='0' * 64)
        document = note_document.build(composition(print_name.name, values), signature)
        text = note_text.render(document)
        signature.text, signature.text_sha256 = text, sha(text)
        signature.save()
        for fmt, data in (('pdf', note_pdf.render(document)), ('docx', note_docx.render(document))):
            dm.NoteFile.objects.create(signature=signature, fmt=fmt, stored_name=uuid.uuid4().hex + '0' * 16 + f'.{fmt}',
                                       download_name=note_document.download_name(document, fmt),
                                       sha256=hashlib.sha256(data).hexdigest(), size=len(data),
                                       renderer_version=(note_pdf if fmt == 'pdf' else note_docx).VERSION)
        return signature, text

    def hand_off(self, signature, text, **overrides):
        arguments = {'dictation': self.dictation, 'signature': signature, 'text': text, 'membership': self.membership,
                     'user': self.user, 'service_date': EDITED['service_date'], 'insurance': EDITED['insurance']}
        arguments.update(overrides)
        return handoff.hand_off(**arguments)

    def counts(self) -> dict:
        return {model.__name__: model.objects.count() for model in (
            dm.NoteSignature, dm.NoteFile, dm.DictationLink, models.Encounter, models.SourceRevision,
            models.CodingRound, models.Job, models.AuditEvent)}

    def assert_refused(self, reason, call):
        before = self.counts()
        with self.assertRaises(handoff.HandOffRefused) as refused:
            with transaction.atomic():
                call()
        self.assertEqual(refused.exception.reason, reason)
        self.assertEqual(str(refused.exception), handoff.REFUSED_TEXT)
        self.assertEqual(self.counts(), before)


class TheCodedDocumentTests(HandOffCase):
    def test_the_coded_document_is_the_signed_text_and_the_link_names_it(self):
        with transaction.atomic():
            signature, text = self.signed()
            revision = self.hand_off(signature, text)
        encounter = revision.encounter
        self.assertEqual((revision.number, revision.kind, revision.source_file_id), (1, models.SourceRevision.PASTE,
                                                                                     None))
        self.assertEqual(revision.pasted_text, text)
        # a numbered item's later line is indented in the coding text, and is handed off as signed
        self.assertIn('\n1. In the sigmoid colon there was a 6 mm polyp removed by cold snare.\n2. It was retrieved.\n',
                      text)
        self.assertEqual(fable_document.prepare(revision).sha256, signature.text_sha256)
        self.assertEqual(signature.text_sha256, sha(text))
        self.assertEqual(fable_document.canonical_text(text), text)
        link = dm.DictationLink.objects.get(dictation=self.dictation)
        self.assertEqual((link.signature_id, link.revision_id, link.text_sha256),
                         (signature.pk, revision.pk, signature.text_sha256))
        self.assertEqual(encounter.client_key, signature.pk)
        self.assertEqual((encounter.created_by_id, encounter.workspace_id), (self.user.pk, self.workspace.pk))
        self.assertEqual(revision.synthetic_attested_by_id, self.user.pk)
        self.assertEqual(models.CodingRound.objects.filter(encounter=encounter).count(), 1)

    def test_the_title_is_the_print_title_and_the_signing_day_and_holds_no_typed_field(self):
        # signed the morning after the procedure, so the signing day is not the date of service's text: the title's
        # date is the signature's (a server fact), and nothing of the typed form reaches the title
        with transaction.atomic():
            signature, text = self.signed(signed_at=datetime(2027, 1, 15, 10, 0, tzinfo=PACIFIC))
            revision = self.hand_off(signature, text)
        title = revision.encounter.title
        self.assertEqual(title, 'Colonoscopy Report, signed 15 Jan 2027')
        typed = list(STARTED.values()) + list(EDITED.values()) + ['2 Feb 1960', '10 Jan 2027', '2027-01-14',
                                                                  self.name.name, self.user.username]
        self.assertFalse([value for value in typed if value and value in title])

    def test_the_titles_day_is_the_one_its_text_was_signed_on_in_its_own_zone(self):
        night = ds.dictation(self.membership, state=dm.Dictation.REVIEW, typed=STARTED, time_zone=ds.NEW_YORK)
        with transaction.atomic():
            signature, text = self.signed(dictation=night, signed_at=ds.NIGHT)
            revision = self.hand_off(signature, text, dictation=night)
        self.assertEqual(text.split('\n')[-1], f'Electronically signed by {self.name.name} on 15 Jan 2027 at 1:00 AM EST')
        self.assertEqual(revision.encounter.title, 'Colonoscopy Report, signed 15 Jan 2027')
        # one that a release put back signed: its paper has the site's day, whatever the dictation's row says
        there = ds.dictation(self.membership, state=dm.Dictation.REVIEW, typed=STARTED)
        with transaction.atomic():
            signature, text = self.signed(dictation=there, signed_at=ds.NIGHT)
            dm.Dictation.objects.filter(pk=there.pk).update(time_zone=ds.NEW_YORK)
            there.refresh_from_db()
            revision = self.hand_off(signature, text, dictation=there)
        self.assertEqual(text.split('\n')[-1], f'Electronically signed by {self.name.name} on 14 Jan 2027 at 10:00 PM PST')
        self.assertEqual(revision.encounter.title, 'Colonoscopy Report, signed 14 Jan 2027')
        self.assertEqual(handoff._title('Letter\n\nNo line.', signature, ds.NEW_YORK), 'Letter, signed 15 Jan 2027')

    def test_the_date_of_service_and_insurance_are_the_compositions_never_the_typed_form_as_started(self):
        with transaction.atomic():
            signature, text = self.signed()
            revision = self.hand_off(signature, text)
        encounter = revision.encounter
        self.assertEqual(encounter.user_values, {'service_date': '2027-01-14', 'insurance': 'commercial'})
        round_ = models.CodingRound.objects.get(encounter=encounter)
        self.assertEqual((round_.context['service_date'], round_.context['insurance']), ('2027-01-14', 'commercial'))
        self.assertNotEqual(self.dictation.typed['date_of_service'], '2027-01-14')  # the typed form as started differs

    def test_nothing_written_or_logged_holds_the_patient_the_name_or_a_typed_value(self):
        records = []
        handler = logging.Handler(logging.DEBUG)
        handler.emit = lambda record: records.append(record.getMessage())
        root = logging.getLogger()
        root.addHandler(handler)
        try:
            with transaction.atomic():
                signature, text = self.signed()
                revision = self.hand_off(signature, text)
        finally:
            root.removeHandler(handler)
        rows = [str(row) for row in models.AuditEvent.objects.filter(encounter=revision.encounter).values()]
        rows += [str(row) for row in dm.DictationLink.objects.values()]
        rows += [str(row) for row in models.CodingRound.objects.filter(encounter=revision.encounter).values()]
        self.assertTrue(rows)
        needles = ['ZZPATIENTZZ', 'ZZSTARTED', 'ZZEDITED', self.name.name, *[value for value in STARTED.values()]]
        self.assertFalse([needle for needle in needles if any(needle in row for row in rows)])
        self.assertFalse([message for message in records if any(needle in message for needle in needles)])
        self.assertNotIn('ZZPATIENTZZ', text)  # the coding text is identity-free (the render test holds the rest)


class TheCodingRequestTests(HandOffCase):
    """D-DB-15: a dictated note is coded exactly as a paste of the same text, release 3's flags off and on."""

    ARMS = {
        'flags off': ({}, ('off', 'off'),
                      lambda: dict(reader=f.succeeded(r.reader_message(r.READER)),
                                   checker=f.succeeded(r.checker_message(r.CHECKER)))),
        'ICD10=on, AUTO_ANSWER=show': ({'ICD10': 'on', 'AUTO_ANSWER': 'show'}, ('on', 'show'),
                                       lambda: dict(reader=f.succeeded(r.dx_reader_message(r.READER_DX)),
                                                    checker=f.succeeded(r.dx_checker_message(r.CHECKER_DX)))),
    }

    def coded(self, job, answers) -> tuple:
        fake = f.FakeCoder(**answers(), answer_finder=f.succeeded(r.finder_message(
            [r.found('q1', 'not_answered', answer='', value='')])), answer_checker=f.succeeded(
            r.answer_checker_message([r.verdict('q1')])))
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(job)
        sent = [(role, request.sha256, hashlib.sha256(fable_client.canonical(request.params)).hexdigest(),
                 request.attempts) for role, request in fake.calls]
        self.systems = getattr(self, 'systems', {})
        self.systems[job.encounter_id] = [request.stored['system'] for _, request in fake.calls]
        return sent, models.CodingRound.objects.get(encounter_id=job.encounter_id)

    def pasted(self, client, text, service_date):
        made = client.post('/api/encounters', {'text': text, 'service_date': service_date,
                                               'insurance': EDITED['insurance'], 'synthetic_attestation': 'yes'})
        self.assertEqual(made.status_code, 201, made.content)
        return models.Encounter.objects.get(pk=made.json()['id'])

    def test_a_dictated_notes_coding_request_equals_a_pastes_of_the_same_text(self):
        self.assertEqual((settings.ICD10, settings.AUTO_ANSWER), ('off', 'off'))  # the defaults, as release 3 ships
        for arm, (switches, modes, answers) in self.ARMS.items():
            with self.subTest(arm), override_settings(**switches):
                dictation = ds.dictation(self.membership, state=dm.Dictation.REVIEW, typed=STARTED)
                loaded = models.Workspace.objects.select_related('category').get(pk=self.workspace.pk)
                self.assertEqual(tuple(features.for_workspace(loaded)), modes)  # in scope: gastroenterology
                with transaction.atomic():
                    signature, text = self.signed(dictation=dictation)
                    revision = self.hand_off(signature, text, dictation=dictation)
                client = Client()
                client.force_login(self.user)
                pasted = self.pasted(client, text, EDITED['service_date'])
                self.assertEqual(pasted.current_revision.pasted_text, revision.pasted_text)
                # the controls, which must differ: the same text on another date, and the text one character changed
                other_date = self.pasted(client, text, '2027-01-13')
                other_text = self.pasted(client, text.replace('6 mm', '7 mm'), EDITED['service_date'])
                sent = {}
                for _ in range(4):
                    job = jobs.claim_next()
                    self.assertIsNotNone(job)
                    sent[job.encounter_id] = self.coded(job, answers)
                self.assertIsNone(jobs.claim_next())
                dictated_requests, dictated_round = sent[revision.encounter_id]
                pasted_requests, pasted_round = sent[pasted.pk]
                self.assertEqual({round_.state for _, round_ in sent.values()}, {models.CodingRound.DONE})
                self.assertEqual([role for role, *_ in dictated_requests][:2], ['reader', 'checker'])
                self.assertEqual(dictated_requests, pasted_requests)
                self.assertEqual(dictated_round.context, pasted_round.context)
                for control in (other_date, other_text):
                    control_requests, _ = sent[control.pk]
                    self.assertEqual(len(control_requests), len(dictated_requests))
                    self.assertNotEqual([sent_[1] for sent_ in control_requests],
                                        [sent_[1] for sent_ in dictated_requests])
                reader_system = self.systems[revision.encounter_id][0]
                if modes[0] == 'on':
                    self.assertEqual(dictated_round.context.get(jobs.ICD10_KEY), 'on')
                    # release 3's reader, not release 2's, told the codes of 2027: the note's date of service is in it
                    self.assertEqual(reader_system, f.year_system(prompts.READER_SYSTEM_DX))
                else:
                    self.assertNotIn(jobs.ICD10_KEY, dictated_round.context)
                    self.assertEqual(reader_system, prompts.READER_SYSTEM)


class RollbackTests(HandOffCase):
    def test_a_failure_inside_create_encounter_rolls_back_the_signature_the_files_and_the_link(self):
        before = self.counts()
        for where, patcher in (
                ('the first coding round', mock.patch.object(jobs, 'start_round',
                                                             side_effect=RuntimeError('synthetic failure'))),
                ('the encounter.created audit row', mock.patch.object(audit, 'record',
                                                                      side_effect=RuntimeError('synthetic failure')))):
            with self.subTest(where):
                with self.assertRaises(RuntimeError):
                    with transaction.atomic():  # lane N's signing transaction
                        signature, text = self.signed()
                        self.assertEqual(dm.NoteFile.objects.filter(signature=signature).count(), 2)
                        with patcher:
                            self.hand_off(signature, text)
                self.assertEqual(self.counts(), before)

    def test_a_caller_that_swallows_the_failure_still_commits_nothing(self):
        # a sign view that caught the error inside its own block and answered, instead of letting it out
        before = self.counts()
        for why, overrides, patcher, caught in (
                ('a failure inside create_encounter', {},
                 mock.patch.object(jobs, 'start_round', side_effect=RuntimeError('synthetic failure')), RuntimeError),
                ('a refusal before it', {'insurance': 'blue-cross'}, mock.patch.object(jobs, 'start_round'),
                 handoff.HandOffRefused)):
            with self.subTest(why):
                with transaction.atomic():
                    signature, text = self.signed()
                    try:
                        with patcher:
                            self.hand_off(signature, text, **overrides)
                    except caught:
                        pass
                self.assertEqual(self.counts(), before)

    def test_a_refusal_after_create_encounter_rolls_the_encounter_back_too(self):
        before = self.counts()
        with mock.patch.object(fable_document, 'prepare',
                               return_value=SimpleNamespace(sha256='f' * 64)):
            self.assert_refused('coded_document_differs', lambda: self.hand_off(*self.signed()))
        self.assertEqual(self.counts(), before)

    def test_a_second_hand_off_of_one_signature_makes_no_second_encounter(self):
        with transaction.atomic():
            signature, text = self.signed()
            self.hand_off(signature, text)
        before = self.counts()
        self.assert_refused('encounter_exists', lambda: self.hand_off(signature, text))
        self.assertEqual(self.counts(), before)
        self.assertEqual(models.Encounter.objects.filter(client_key=signature.pk).count(), 1)

    def test_a_closed_practice_takes_no_document(self):
        self.workspace.closed_at = timezone.now()
        self.workspace.save(update_fields=['closed_at'])
        self.assert_refused('refused_by_intake', lambda: self.hand_off(*self.signed()))

    def test_outside_a_transaction_it_refuses_and_writes_nothing(self):
        with transaction.atomic():
            signature, text = self.signed()
        before = self.counts()
        with mock.patch.object(handoff.transaction, 'get_connection',
                               return_value=SimpleNamespace(in_atomic_block=False)):
            with self.assertRaises(handoff.HandOffRefused) as refused:
                self.hand_off(signature, text)
        self.assertEqual(refused.exception.reason, 'not_in_transaction')
        self.assertEqual(self.counts(), before)


# --- lane B's B1, T11: a signed table note hands off (BUILD-PLAN 3.9, 5.1; no hand-off change expected) ---------------

# The made-up table draft's rows (tests/dictation_table_support.py's table_answer, written in vein.duplex@3's tables) as
# the signed text prints them (BP-11), written out here
TABLE_ROWS = [
    'Vein and segment: Great saphenous vein at the junction; Diameter: six millimeters; Reflux: with reflux of two '
    'seconds',
    'Vein and segment: Mid thigh; Diameter: five millimeters; Reflux: no reflux',
    'Perforator and site: Perforator at the mid calf; Diameter: three millimeters; Reflux: with reflux',
]


class OutsideATransactionTests(TransactionTestCase):
    """The same refusal with no transaction at all (no TestCase's own): nothing may commit on its own."""

    def test_called_outside_a_transaction_it_refuses_and_nothing_commits(self):
        workspace = ds.practice('Synthetic GI practice, autocommit')
        user, membership = ds.reviewer(workspace)
        dictation = ds.dictation(membership, state=dm.Dictation.REVIEW, typed=STARTED)
        case = HandOffCase()
        case.dictation, case.user, case.membership = dictation, user, membership
        case.name = dm.PrintName.objects.filter(membership=membership).latest('id')
        signature, text = case.signed()
        self.assertFalse(transaction.get_connection().in_atomic_block)
        with self.assertRaises(handoff.HandOffRefused) as refused:
            handoff.hand_off(dictation=dictation, signature=signature, text=text, membership=membership, user=user,
                             service_date=EDITED['service_date'], insurance=EDITED['insurance'])
        self.assertEqual(refused.exception.reason, 'not_in_transaction')
        self.assertEqual((models.Encounter.objects.count(), dm.DictationLink.objects.count()), (0, 0))


class RefusalTests(HandOffCase):
    def holding(self, text):
        """A new dictation of the doctor's, and its saved NoteSignature holding ``text`` as the signed text, as a sign
        view that let ``text`` through would have written it (ImmutableModel: a signature is never rewritten)."""
        dictation = ds.dictation(self.membership, state=dm.Dictation.REVIEW, typed=STARTED)
        signature = dm.NoteSignature.objects.create(
            dictation=dictation, draft=self.draft(dictation), print_name=self.name, signed_by=self.user,
            signed_at=WINTER, text=text, text_sha256=sha(text), shown_sha256='0' * 64)
        return dictation, signature

    def test_the_text_must_be_the_signed_text_canonical_and_printable(self):
        signature, text = self.signed()
        cases = {
            'not_canonical CRLF': text.replace('\n', '\r\n'),
            'not_canonical NFD': text + '\nCafe\u0301.',
            'not_printable U+202E': text.replace('6 mm', '6\u202e mm'),
            'not_printable U+200B': text.replace('6 mm', '6\u200b mm'),
            'not_printable a tab': text.replace('6 mm', '6\t mm'),
        }
        for label, changed in cases.items():
            reason = label.split(' ')[0]
            with self.subTest(label):
                self.assertNotEqual(changed, text)
                dictation, holder = self.holding(changed)
                self.assert_refused(reason, lambda: self.hand_off(holder, changed, dictation=dictation))
        self.assert_refused('not_the_signed_text', lambda: self.hand_off(signature, text + '\nAdded.'))
        self.assert_refused('no_text', lambda: self.hand_off(signature, '   '))
        with override_settings(MAX_PASTE_CHARS=100):
            self.assert_refused('too_long', lambda: self.hand_off(signature, text))

    def test_the_parties_must_be_the_signing_ones(self):
        signature, text = self.signed()
        other_user, other_membership = ds.reviewer(self.workspace)
        elsewhere = ds.practice('Another synthetic practice')
        _, foreign_membership = ds.reviewer(elsewhere)
        other_dictation = ds.dictation(self.membership, state=dm.Dictation.REVIEW, typed=STARTED)
        unsaved = dm.NoteSignature(dictation=self.dictation, print_name=self.name, signed_by=self.user,
                                   signed_at=WINTER, text=text, text_sha256=sha(text))
        self.assert_refused('signature_not_saved', lambda: self.hand_off(unsaved, text))
        self.assert_refused('not_this_dictation', lambda: self.hand_off(signature, text, dictation=other_dictation))
        self.assert_refused('not_the_dictating_doctor',
                            lambda: self.hand_off(signature, text, user=other_user, membership=other_membership))
        self.assert_refused('not_the_practice', lambda: self.hand_off(signature, text, membership=foreign_membership))
        # the signing doctor's own membership, in another practice
        own_elsewhere = models.Membership.objects.create(user=self.user, workspace=elsewhere,
                                                         role=models.Membership.REVIEWER)
        self.assert_refused('not_the_practice', lambda: self.hand_off(signature, text, membership=own_elsewhere))
        models.Membership.objects.filter(pk=self.membership.pk).update(active=False)
        self.membership.refresh_from_db()
        self.assert_refused('may_not_sign', lambda: self.hand_off(signature, text))

    def test_a_letter_a_schedule_and_a_note_that_does_not_say_what_it_is_are_never_coded(self):
        unsaid = {key: value for key, value in ds.ANSWER.items() if key != 'type'}
        for label, answer in (('a letter', ds.answer_as('general.letter')),
                              ('a schedule', ds.answer_as('schedules.tapering_schedule')),
                              ('no type', unsaid), ('no answer', {}),
                              ('a type that does not say', {**unsaid, 'type': {'id': 'gastroenterology.colonoscopy'}}),
                              ('a text where yes or no belongs', {**unsaid, 'type': {'coded': 'true'}})):
            with self.subTest(label), transaction.atomic():
                dictation = ds.dictation(self.membership, state=dm.Dictation.REVIEW, typed=STARTED)
                signature, text = self.signed(dictation=dictation, answer=answer)
                self.assert_refused('not_coded', lambda: self.hand_off(signature, text, dictation=dictation))

    def test_the_review_agent_never_hands_off(self):
        agent, agent_membership = ds.agent(self.workspace)
        dictation = ds.dictation(agent_membership, state=dm.Dictation.REVIEW, typed=STARTED)
        name = ds.print_name(agent_membership, 'Synthetic Agent Name')
        signature, text = self.signed(dictation=dictation, user=agent, print_name=name)
        self.assert_refused('may_not_sign', lambda: self.hand_off(signature, text, dictation=dictation, user=agent,
                                                                  membership=agent_membership))

    def test_the_date_and_insurance_are_refused_unless_well_formed(self):
        signature, text = self.signed()
        for value in ('14/01/2027', '2027-1-4', '20270114', '2027-W02-4', '2027-02-30', datetime(2027, 1, 14),
                      None, 20270114):
            with self.subTest(service_date=value):
                self.assert_refused('service_date', lambda: self.hand_off(signature, text, service_date=value))
        for value in ('blue-cross', '', None, 'Medicare'):
            with self.subTest(insurance=value):
                self.assert_refused('insurance', lambda: self.hand_off(signature, text, insurance=value))

    def test_a_date_object_and_no_date_are_taken_as_the_api_takes_them(self):
        with transaction.atomic():
            signature, text = self.signed()
            revision = self.hand_off(signature, text, service_date=date(2027, 1, 14))
        self.assertEqual(revision.encounter.user_values['service_date'], '2027-01-14')
        second = ds.dictation(self.membership, state=dm.Dictation.REVIEW, typed=STARTED)
        with transaction.atomic():
            signature, text = self.signed(dictation=second)
            revision = self.hand_off(signature, text, dictation=second, service_date='')
        self.assertEqual(revision.encounter.user_values, {'insurance': 'commercial'})
