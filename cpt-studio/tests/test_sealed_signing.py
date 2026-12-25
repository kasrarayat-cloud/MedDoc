"""A signed note's two files while stored files are sealed (F1; studio.customer.signed_file, dictation.views_note.sign).

- One that cannot be read now - its key is not there, it is missing, the disk does not answer - is an OSError, as an
  original's is; only one that is not the file signed is a changed file.
- A signature and an upload that are both the practice's first sealed file, at the same moment, both end well; so does a
  signature that is sent again once the key is gone.

Through the real routes and stores. Synthetic data only; every key is made here and lives in the test's environment."""
from __future__ import annotations

import io
import os
import tempfile
import threading
from pathlib import Path
from unittest import mock

from django.core.management import CommandError, call_command
from django.db import connection, models as db_models
from django.test import TransactionTestCase, override_settings

from dictation import audio_store, handoff
from dictation import models as dm
from studio import billing, customer, file_crypto, intake, models, storage
from tests import dictation_support as ds
from tests.test_dictation_review import NAME, ReviewCase
from tests.test_sealed_files import PDF, Sealing, kek_text


class SignedFileTests(ReviewCase):
    """studio.customer.signed_file: the one reader of a signed note's files for the practice, its bundles and its exports."""
    kek, turn = Sealing.kek, Sealing.turn

    def setUp(self):
        super().setUp()
        self.kek(kek_text())
        self.turn('on')
        dictation = self.in_review()
        self.shown, self.as_drawn = self.review(dictation)['shown_sha256'], self.drawn(dictation)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.sign(dictation, self.shown, **self.as_drawn).status_code, 200)
        self.signature = dm.NoteSignature.objects.select_related('dictation').get()
        self.paths = {row.fmt: audio_store.practice_folder(self.practice.pk) / str(dictation.pk) / row.stored_name
                      for row in dm.NoteFile.objects.all()}

    def assertRaisedAs(self, kind):
        """What a reader of either file is told: exactly ``kind``."""
        for fmt in ('pdf', 'docx'):
            with self.assertRaises((storage.OriginalCorrupted, OSError)) as refused:
                customer.signed_file(self.signature, fmt)
            self.assertIs(type(refused.exception), kind, refused.exception)

    def test_a_key_that_cannot_be_had_is_no_changed_file(self):
        right = os.environ[file_crypto.KEK_NAME]
        for text in (None, kek_text()):
            with self.subTest(kek=text and len(text)):
                self.kek(text)
                self.assertRaisedAs(storage.StoreKeyUnavailable)
        with tempfile.TemporaryDirectory() as scratch:  # and the operator is told so
            reason = Path(scratch, 'reason.txt')
            reason.write_text('Synthetic: the practice asked for its data.', encoding='utf-8')
            with self.assertRaisesRegex(CommandError, r'\(StoreKeyUnavailable\); the export was abandoned'):
                call_command('export_workspace', '--workspace', str(self.practice.pk), '--out', str(Path(scratch, 'export')),
                             '--by', 'Synthetic Operator', '--reason-file', str(reason), stdout=io.StringIO())
        self.kek(right)
        self.assertTrue(customer.signed_file(self.signature, 'pdf')[1].startswith(b'%PDF-'))

    def test_a_file_that_is_missing_or_cannot_be_opened_is_no_changed_file(self):
        real = os.open

        def denied(path, *args, **folder):
            if str(path).endswith(('.pdf', '.docx')):
                raise PermissionError(13, 'Permission denied')
            return real(path, *args, **folder)
        with mock.patch.object(audio_store.os, 'open', denied):
            self.assertRaisedAs(OSError)
        for path in self.paths.values():
            path.unlink()
        self.assertRaisedAs(FileNotFoundError)

    def test_any_other_file_than_the_one_signed_is_a_changed_file(self):
        pdf, word = self.paths['pdf'].read_bytes(), self.paths['docx'].read_bytes()
        flipped = [data[:-1] + bytes([data[-1] ^ 1]) for data in (pdf, word)]
        for label, (first, second) in {'a changed byte': flipped,
                                       'its mark gone': (b'X' + pdf[1:], b'X' + word[1:]),
                                       'each in the other\'s place': (word, pdf)}.items():
            with self.subTest(label):
                self.paths['pdf'].write_bytes(first)
                self.paths['docx'].write_bytes(second)
                self.assertRaisedAs(storage.OriginalCorrupted)
        self.paths['pdf'].write_bytes(pdf)
        self.paths['docx'].write_bytes(word)
        for fmt in ('pdf', 'docx'):
            self.assertEqual(customer.signed_file(self.signature, fmt)[0].fmt, fmt)  # whole again: the control
        outside = Path(self.paths['pdf'].parent, 'outside')
        outside.write_bytes(pdf)
        for path in self.paths.values():
            path.unlink()
            path.symlink_to(outside)
        self.assertRaisedAs(storage.OriginalCorrupted)
        db_models.QuerySet(dm.NoteFile).update(stored_name='../another')
        self.assertRaisedAs(storage.OriginalCorrupted)

    def test_a_signature_sent_again_is_answered_without_the_key(self):
        """Nothing is sealed for it, and nothing opened."""
        self.kek(None)
        self.assertEqual(self.sign(self.signature.dictation, self.shown, **self.as_drawn).status_code, 200)
        self.assertEqual(dm.NoteSignature.objects.count(), 1)


@override_settings(DICTATION='on', SYNTHETIC_ONLY=True, BILLING='record')
class FirstSealedFileTests(Sealing, TransactionTestCase):
    """A practice that has no key for its files yet is given one with its first sealed file. An upload makes it while it
    holds the practice's billing account; a signature, whose hand-off waits for that account, must not hold it then."""
    switch = 'off'
    in_review, detail, review = ReviewCase.in_review, ReviewCase.detail, ReviewCase.review
    drawn, post, sign = ReviewCase.drawn, ReviewCase.post, ReviewCase.sign

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        override = override_settings(STATE_DIR=Path(folder.name), ORIGINALS_DIR=Path(folder.name) / 'originals')
        override.enable()
        self.addCleanup(override.disable)
        super().setUp()
        self.practice = ds.practice('Synthetic review practice')
        self.user, self.membership = ds.reviewer(self.practice, name_to_print=NAME)
        self.client = ds.doctor_client(self.user)

    def test_a_signature_and_an_upload_at_the_same_moment_both_end_well(self):
        dictation = self.in_review()  # recorded and written while nothing was sealed
        shown, as_drawn = self.review(dictation)['shown_sha256'], self.drawn(dictation)
        self.turn('on')
        self.assertFalse(models.FileKey.objects.exists())
        printed, account_held, uploaded = threading.Event(), threading.Event(), []
        real_hand_off, real_check = handoff.hand_off, billing.check_upload

        def hand_off(**kwargs):  # the signature's files are sealed; it goes on once the upload holds the account
            printed.set()
            self.assertTrue(account_held.wait(20))
            return real_hand_off(**kwargs)

        def check(membership):
            answer = real_check(membership)
            if threading.current_thread() is upload:
                account_held.set()
            return answer

        def store():
            try:
                self.assertTrue(printed.wait(20))
                uploaded.append(intake.create_encounter(
                    membership=self.membership, user=self.user, title='ZZPATIENTZZ Synthetic', service_date=None,
                    insurance='commercial', data=PDF, filename='a.pdf'))
            except Exception as failed:  # noqa: BLE001 - the assertion below shows it
                uploaded.append(failed)
            finally:
                connection.close()
        upload = threading.Thread(target=store)
        with mock.patch.object(handoff, 'hand_off', hand_off), mock.patch.object(billing, 'check_upload', check):
            upload.start()
            answer = self.sign(dictation, shown, **as_drawn)
            upload.join(60)
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        (stored,) = uploaded
        self.assertIsInstance(stored, models.Encounter, stored)
        self.assertEqual(storage.read_own_original(self.practice.pk, stored.files.get()), PDF)
        signature = dm.NoteSignature.objects.select_related('dictation').get()
        self.assertTrue(customer.signed_file(signature, 'pdf')[1].startswith(b'%PDF-'))
        self.assertEqual(models.FileKey.objects.get().workspace_id, self.practice.pk)
