"""Stored files sealed (F1; studio.storage and studio.exports over studio.file_crypto), built and switched off.

- Off, the store is what it was: the upload's own bytes on the disk, no key made, no key asked for.
- On, an original and a converted PDF are sealed before anything is written, for their practice and their own name; a
  key that fails leaves no file, and is an OSError - "try again" - for every caller.
- A read asks the file, never the switch: the recorded sha256 first, then the format. Without its key a sealed file
  "cannot be read"; a changed byte, or a file in another's place, "was changed".
- A file stored before is sealed in place (storage.seal_in_place): at every moment its name holds the old file or the new
  one, and both read.

Synthetic bytes only, on stores of the tests' own; every key is made here and lives in the test's environment."""
from __future__ import annotations

import base64
import hashlib
import os
import stat
from types import SimpleNamespace
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from studio import file_crypto, models, storage
from tests.support import coding as f
from tests.test_maintenance import OriginalsCase, stored_files

SENTENCE = b'SYNTHETIC PATIENT: the snare removed a 9 mm polyp from the sigmoid colon.'
PDF = b'%PDF-1.7\n% ' + SENTENCE + b'\n%%EOF\n'
# a text file whose first bytes are a sealed file's mark, by accident: long enough to pass for one (is_sealed)
LOOKALIKE = file_crypto.MAGIC + b' is how this synthetic note begins. ' + SENTENCE


def kek_text() -> str:
    return base64.b64encode(os.urandom(32)).decode('ascii')


class Sealing:
    """Mixin: the switch pinned (``switch``; turn() pins it again) and one key source, a key made here - before the set-up
    of the case it is mixed into stores anything."""
    switch = 'on'

    def setUp(self):
        self.kek(kek_text())
        self.turn(self.switch)
        super().setUp()

    def turn(self, switch):
        override = override_settings(FILES_ENCRYPTION=switch, FILES_KEK_FILE='')
        override.enable()
        self.addCleanup(override.disable)

    def kek(self, text):
        """``text`` as the key-encryption key from here on; None: no key at all."""
        environment = mock.patch.dict(os.environ, {file_crypto.KEK_NAME: text} if text is not None else {})
        environment.start()
        self.addCleanup(environment.stop)
        if text is None:
            os.environ.pop(file_crypto.KEK_NAME, None)


class StoreCase(Sealing, OriginalsCase, TestCase):
    def setUp(self):
        super().setUp()
        self.ws, self.other_ws = f.workspace(), f.workspace('Another synthetic practice')

    def store(self, data=PDF, filename='synthetic.pdf', ws=None):
        name, digest, size = storage.store_original((ws or self.ws).pk, data, filename)
        return SimpleNamespace(storage_name=name, sha256=digest, size=size)

    def path(self, stored):
        return self.root / stored.storage_name

    def on_disk(self, stored) -> bytes:
        return self.path(stored).read_bytes()

    def assertReads(self, stored, data=PDF, ws=None):
        self.assertEqual(storage.read_original(stored), data)
        self.assertEqual(storage.read_own_original((ws or self.ws).pk, stored), data)

    def assertUnreadable(self, stored, ws=None):
        """An OSError of the key's own, from both readers: never that the file was changed (OriginalCorrupted is none)."""
        for read in (lambda: storage.read_original(stored),
                     lambda: storage.read_own_original((ws or self.ws).pk, stored)):
            with self.assertRaises(storage.StoreKeyUnavailable) as refused:
                read()
            self.assertIsInstance(refused.exception, OSError)
            self.assertNotIsInstance(refused.exception, storage.OriginalCorrupted)

    def assertChanged(self, stored, ws=None):
        for read in (lambda: storage.read_original(stored),
                     lambda: storage.read_own_original((ws or self.ws).pk, stored)):
            with self.assertRaises(storage.OriginalCorrupted):
                read()


class SwitchedOffTests(StoreCase):
    """While the switch is off the store writes and reads the upload's own bytes, and asks for no key."""
    switch = 'off'

    def setUp(self):
        super().setUp()
        self.kek(None)  # as every install is today: no key anywhere

    def test_the_upload_s_own_bytes_are_stored_and_read_with_no_key_and_no_statement(self):
        with self.assertNumQueries(0), mock.patch.object(file_crypto, 'seal') as seal:
            for data, filename in ((PDF, 'a.pdf'), (b'PK\x03\x04 synthetic', 'b.docx'), (LOOKALIKE, 'c.txt'),
                                   (b'\x89PNG synthetic', 'd.png')):
                with self.subTest(filename=filename):
                    stored = self.store(data, filename)
                    self.assertEqual(self.on_disk(stored), data)
                    self.assertEqual((stored.sha256, stored.size), (hashlib.sha256(data).hexdigest(), len(data)))
                    self.assertEqual(storage.file_digest(self.path(stored)), (len(data), stored.sha256))
                    self.assertEqual(stat.S_IMODE(self.path(stored).stat().st_mode), 0o600)
                    self.assertReads(stored, data)
        seal.assert_not_called()
        self.assertFalse(models.FileKey.objects.exists())

    def test_bytes_that_no_longer_match_are_a_changed_file_as_before(self):
        stored = self.store()
        self.path(stored).write_bytes(PDF + b'x')
        self.assertChanged(stored)


class SealedStoreTests(StoreCase):
    """While files are sealed, what is written is sealed for its practice and its own name, or nothing is written."""

    def test_a_stored_file_is_sealed_and_shows_none_of_its_words(self):
        for data, filename in ((PDF, 'a.pdf'), (b'PK\x03\x04 ' + SENTENCE, 'b.docx'), (LOOKALIKE, 'c.txt'),
                               (b'\x89PNG ' + SENTENCE, 'd.png')):
            with self.subTest(filename=filename):
                stored = self.store(data, filename)
                blob = self.on_disk(stored)
                self.assertTrue(file_crypto.is_sealed(blob))
                for words in (SENTENCE, b'polyp', data[:12] if filename != 'c.txt' else b'synthetic note'):
                    self.assertNotIn(words, blob)
                self.assertRegex(stored.storage_name, storage.STORAGE_NAME_RE)
                self.assertEqual(stat.S_IMODE(self.path(stored).stat().st_mode), 0o600)
                # the row's sha256 and size are the upload's, whatever lies on the disk
                self.assertEqual((stored.sha256, stored.size), (hashlib.sha256(data).hexdigest(), len(data)))
                self.assertEqual(file_crypto.open_sealed(self.ws.pk, blob, f'original:{stored.storage_name}'), data)
                self.assertReads(stored, data)
        self.assertEqual(models.FileKey.objects.get().workspace_id, self.ws.pk)  # one key for the practice's files

    def test_the_size_limit_is_the_uploads_not_the_sealed_files(self):
        with self.settings(MAX_UPLOAD_BYTES=len(PDF)):
            stored = self.store()
            self.assertGreater(len(self.on_disk(stored)), len(PDF))
            self.assertReads(stored)
            with self.assertRaisesMessage(storage.ValidationError, 'larger than'):
                self.store(PDF + b'x')

    def test_without_its_key_nothing_is_written(self):
        first = self.store()
        for text, ws in ((None, self.ws), (kek_text(), self.ws), ('not base64!', self.ws), (None, self.other_ws)):
            with self.subTest(kek=text and len(text), first_seal=ws is self.other_ws):
                self.kek(text)
                with self.assertRaises(storage.StoreKeyUnavailable) as refused:
                    self.store(ws=ws)
                self.assertIsInstance(refused.exception, OSError)  # "try again", as a disk that does not answer
                self.assertEqual(stored_files(self.root), [first.storage_name])
        self.assertFalse((self.root / str(self.other_ws.pk)).exists())

    def test_what_was_written_is_opened_again_before_it_counts_as_stored(self):
        other = self.on_disk(self.store(b'%PDF-1.7 another synthetic file'))
        before = stored_files(self.root)

        def flipped(path):
            blob = bytearray(path.read_bytes())
            blob[-1] ^= 1
            return bytes(blob)
        for label, answer in {'a changed byte': flipped, 'another file': lambda path: other, 'nothing': lambda path: b'',
                              'the plain bytes': lambda path: PDF}.items():
            with self.subTest(label), mock.patch.object(storage, '_read_back', side_effect=answer):
                with self.assertRaises(storage.OriginalCorrupted):
                    self.store()
            self.assertEqual(stored_files(self.root), before)
        with mock.patch.object(storage, '_read_back', side_effect=OSError('synthetic read failure')):
            with self.assertRaises(OSError):
                self.store()
        real = storage._read_back

        def without_the_key(path):  # the key goes between the write and the check: it cannot be told, so nothing is kept
            self.kek(None)
            return real(path)
        with mock.patch.object(storage, '_read_back', side_effect=without_the_key):
            with self.assertRaises(storage.StoreKeyUnavailable):
                self.store()
        self.assertEqual(stored_files(self.root), before)


class SealedReadTests(StoreCase):
    """A sealed file without its key cannot be read; one changed, or put in another's place, was changed."""

    def test_a_missing_or_a_wrong_key_is_never_told_as_a_changed_file(self):
        right, stored = os.environ[file_crypto.KEK_NAME], self.store()
        for text in (None, kek_text(), 'not base64!'):
            with self.subTest(kek=text and len(text)):
                self.kek(text)
                self.assertUnreadable(stored)
        self.kek(right)
        self.assertReads(stored)
        models.FileKey.objects.update(destroyed_at=timezone.now())
        self.assertUnreadable(stored)
        models.FileKey.objects.all().delete()
        self.assertUnreadable(stored)

    def test_a_changed_byte_anywhere_is_a_changed_file(self):
        stored = self.store()
        blob = self.on_disk(stored)
        for position in (0, len(file_crypto.MAGIC), file_crypto.HEADER_BYTES - 1, file_crypto.HEADER_BYTES, len(blob) - 1):
            with self.subTest(position=position):
                changed = bytearray(blob)
                changed[position] ^= 1
                self.path(stored).write_bytes(bytes(changed))
                self.assertChanged(stored)
        for cut in (blob[:-1], blob[:file_crypto.HEADER_BYTES], b''):
            with self.subTest(length=len(cut)):
                self.path(stored).write_bytes(cut)
                self.assertChanged(stored)
        self.path(stored).write_bytes(blob)
        self.assertReads(stored)

    def test_a_sealed_file_in_the_place_of_another_does_not_open(self):
        mine, second = self.store(), self.store(b'%PDF-1.7 the second synthetic file')
        theirs = self.store(ws=self.other_ws)
        kept = self.on_disk(mine)
        for label, other in (('another file of the practice', second), ('another practice\'s', theirs)):
            with self.subTest(label):
                self.path(mine).write_bytes(self.on_disk(other))
                self.assertChanged(mine)
                # not even under the other's own sha256: what is asked for is the record, not only the bytes
                self.assertChanged(SimpleNamespace(storage_name=mine.storage_name, sha256=other.sha256))
        self.path(mine).write_bytes(kept)
        self.assertReads(mine)

    def test_a_sealed_file_whose_words_are_not_the_recorded_ones_is_a_changed_file(self):
        stored = self.store()
        self.assertChanged(SimpleNamespace(storage_name=stored.storage_name, sha256=hashlib.sha256(b'else').hexdigest()))

    def test_each_read_reads_the_file_once(self):
        stored = self.store()
        with mock.patch.object(storage, '_read_bytes', wraps=storage._read_bytes) as read:
            self.assertReads(stored)
        self.assertEqual(read.call_count, 2)  # one for each of the two readers


class MixedTests(StoreCase):
    """Plain and sealed files stand side by side, and each reads with the switch on or off."""
    switch = 'off'

    def test_a_file_reads_whatever_the_switch_says_now(self):
        plain = self.store()
        self.turn('on')
        sealed = self.store()
        self.assertEqual(self.on_disk(plain), PDF)
        self.assertTrue(file_crypto.is_sealed(self.on_disk(sealed)))
        for switch in ('on', 'off'):
            with self.subTest(switch=switch):
                self.turn(switch)
                self.assertReads(plain)
                self.assertReads(sealed)
        self.kek(None)  # a plain file never needs a key
        self.assertReads(plain)
        self.assertUnreadable(sealed)

    def test_a_text_that_begins_as_a_sealed_file_does_is_read_as_it_was_uploaded(self):
        stored = self.store(LOOKALIKE, 'synthetic.txt')
        self.assertTrue(file_crypto.is_sealed(self.on_disk(stored)))  # by its first bytes alone
        for switch in ('off', 'on'):
            with self.subTest(switch=switch):
                self.turn(switch)
                self.assertReads(stored, LOOKALIKE)
        self.kek(None)
        self.assertReads(stored, LOOKALIKE)
        self.path(stored).write_bytes(LOOKALIKE + b'x')  # no key can tell what it was: it is not said to be whole
        with self.assertRaises((storage.OriginalCorrupted, OSError)):
            storage.read_original(stored)


class SealInPlaceTests(StoreCase):
    """A plain file is sealed in place: its name holds the old file or the new one at every moment, and both read."""

    def plain(self, data=PDF, **kwargs):
        self.turn('off')
        stored = self.store(data, **kwargs)
        self.turn('on')
        return stored

    def test_a_plain_file_becomes_its_sealed_copy_once(self):
        stored = self.plain()
        self.assertIs(storage.seal_in_place(self.ws.pk, stored), True)
        blob = self.on_disk(stored)
        self.assertTrue(file_crypto.is_sealed(blob))
        self.assertNotIn(b'polyp', blob)
        self.assertEqual(stat.S_IMODE(self.path(stored).stat().st_mode), 0o600)
        self.assertEqual(stored_files(self.root), [stored.storage_name])
        self.assertReads(stored)
        self.assertIs(storage.seal_in_place(self.ws.pk, stored), False)  # sealed already: left byte for byte
        self.assertEqual(self.on_disk(stored), blob)

    def test_a_text_that_only_looks_sealed_is_sealed(self):
        stored = self.plain(LOOKALIKE, filename='synthetic.txt')
        self.assertIs(storage.seal_in_place(self.ws.pk, stored), True)
        self.assertNotIn(b'polyp', self.on_disk(stored))
        self.assertReads(stored, LOOKALIKE)

    def test_what_a_run_that_died_left_is_replaced(self):
        stored = self.plain()
        copy = self.root / storage.sealing_copy(stored.storage_name)
        copy.write_bytes(b'half of a sealed file')
        self.assertIs(storage.seal_in_place(self.ws.pk, stored), True)
        self.assertEqual(stored_files(self.root), [stored.storage_name])
        self.assertReads(stored)

    def test_a_file_that_is_not_the_recorded_one_is_left_as_it_is(self):
        stored = self.plain()
        self.path(stored).write_bytes(PDF + b'x')
        foreign = self.plain(ws=self.other_ws)
        for source in (stored, SimpleNamespace(storage_name=foreign.storage_name, sha256=foreign.sha256),
                       SimpleNamespace(storage_name=f'{self.ws.pk}/../{foreign.storage_name}', sha256=foreign.sha256)):
            with self.subTest(name=source.storage_name[-60:]), self.assertRaises(storage.OriginalCorrupted):
                storage.seal_in_place(self.ws.pk, source)
        self.assertEqual(self.on_disk(stored), PDF + b'x')
        self.assertEqual(self.on_disk(foreign), PDF)

    def test_stopped_anywhere_the_name_holds_a_file_that_reads(self):
        stops = {'the key': (file_crypto, 'seal'), 'the write': (storage.os, 'fsync'), 'the read back': (storage, '_read_back'),
                 'the rename': (storage.os, 'replace'), 'the folder': (storage, 'sync_folder')}
        for label, (where, name) in stops.items():
            for error in (OSError('synthetic'), KeyboardInterrupt()):
                with self.subTest(label, error=type(error).__name__):
                    stored = self.plain()
                    with mock.patch.object(where, name, side_effect=error), self.assertRaises(type(error)):
                        storage.seal_in_place(self.ws.pk, stored)
                    self.assertEqual(file_crypto.is_sealed(self.on_disk(stored)), label == 'the folder')
                    self.assertReads(stored)
                    self.assertNotIn(storage.sealing_copy(stored.storage_name), stored_files(self.root))
                    self.assertIs(storage.seal_in_place(self.ws.pk, stored), label != 'the folder')  # run again
                    self.assertReads(stored)

    def test_the_file_goes_only_after_its_copy_was_opened_and_synced(self):
        stored, seen = self.plain(), []
        real = os.replace

        def replace(copy, path):  # what is on the disk if the process dies right here
            seen.append((open(path, 'rb').read(), open(copy, 'rb').read(), synced.call_count))
            return real(copy, path)
        with mock.patch.object(storage.os, 'fsync', wraps=os.fsync) as synced, \
                mock.patch.object(storage.os, 'replace', side_effect=replace):
            storage.seal_in_place(self.ws.pk, stored)
        ((old, new, syncs),) = seen
        self.assertEqual(old, PDF)
        self.assertEqual(file_crypto.open_sealed(self.ws.pk, new, f'original:{stored.storage_name}'), PDF)
        self.assertEqual((syncs, synced.call_count), (1, 2))  # the copy before the rename, the folder after it
