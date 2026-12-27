"""Dictation's file store (lane F; DS-6 as revision 5 widens it; V1-D-11): STATE_DIR/dictation/<practice>/<dictation>/,
studio/storage.py's discipline, sealing while FILES_ENCRYPTION is on and every read opened by the blob's own format.

Each test names the shape it fails on: a name outside the pattern or of another practice read; a link followed; an
existing file overwritten; a changed byte served; clear bytes written while sealing is on (mutation F-5); a read that
picks open_sealed by the switch instead of by the blob (mutation F-6), which refuses a file stored before the flip or one
sealed while the switch is off; a file left under ORIGINALS_DIR; a Dictation system check.

Every byte test pins FILES_ENCRYPTION and exactly one key source (studio.file_crypto.key_encryption_key refuses both
set): FILES_KEK_FILE is empty and CPT_STUDIO_FILES_KEK is a key this test makes. Every file lives in a
tempfile.TemporaryDirectory() under TMPDIR, removed by the test; the bytes are synthetic.
"""
import base64
import errno
import hashlib
import itertools
import os
import shutil
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from django.core import checks
from django.test import TestCase, override_settings

from dictation import audio_store as store
from dictation import recording_key
from studio import file_crypto
from tests import dictation_support as ds

PCM = bytes(range(256)) * 125  # 32,000 bytes: one second of 16 kHz mono 16-bit PCM, synthetic
WAV = b'RIFF' + (36 + len(PCM)).to_bytes(4, 'little') + b'WAVEfmt ' + b'\x00' * 24 + b'data' + PCM
PDF_BYTES = b'%PDF-1.7\n% a synthetic signed note\n%%EOF\n'
DOCX_BYTES = b'PK\x03\x04 a synthetic Word file'
# (store, read, data) for every kind the store writes
KINDS = {
    'segment': (store.store_segment, store.read_segment, PCM),
    'wav': (store.store_wav, store.read_wav, WAV),
    'pdf': (lambda d, data: store.store_note_file(d, 'pdf', data), store.read_note_file, PDF_BYTES),
    'docx': (lambda d, data: store.store_note_file(d, 'docx', data), store.read_note_file, DOCX_BYTES),
}
# a recording is sealed with a key of its own, a signed document's file with the practice's
SEALERS = {'segment': recording_key, 'wav': recording_key, 'pdf': file_crypto, 'docx': file_crypto}


def kek_text():
    return base64.b64encode(os.urandom(32)).decode('ascii')


@contextmanager
def before_call(number, act, *, once=lambda: True):
    """``act`` done before the store's ``number``-th call of the file system, where another process's may come between;
    counted from the first at which ``once`` holds. Given: the calls that were counted, by name (fewer than ``number``:
    it was never done)."""
    met = []

    class Calls:
        def __getattr__(self, name):
            call = getattr(os, name)
            if name not in ('listdir', 'mkdir', 'open', 'rmdir', 'stat', 'unlink'):
                return call

            def called(*args, **kwargs):
                if met or once():
                    met.append(name)
                    if len(met) == number:
                        act()
                return call(*args, **kwargs)
            return called
    with mock.patch.object(store, 'os', Calls()):
        yield met


class StoreCase(TestCase):
    """A temporary STATE_DIR (and ORIGINALS_DIR beside it), FILES_ENCRYPTION pinned (``switch``), one key source."""
    switch = 'off'

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = Path(self.tmp.name) / 'state'
        self.originals = self.state / 'originals'
        self.pin(self.switch)
        environment = mock.patch.dict(os.environ, {file_crypto.KEK_NAME: kek_text()})
        environment.start()
        self.addCleanup(environment.stop)
        self.ws, self.other_ws = ds.practice(), ds.practice()
        _, self.membership = ds.reviewer(self.ws)
        _, self.other_membership = ds.reviewer(self.other_ws)
        self.dictation = ds.dictation(self.membership)
        self.second = ds.dictation(self.membership)
        self.other = ds.dictation(self.other_membership)

    def pin(self, switch):
        override = override_settings(STATE_DIR=self.state, ORIGINALS_DIR=self.originals, FILES_ENCRYPTION=switch,
                                     FILES_KEK_FILE='')
        override.enable()
        self.addCleanup(override.disable)

    def folder(self, dictation):
        return self.state / 'dictation' / str(dictation.workspace_id) / str(dictation.pk)

    def path(self, dictation, stored):
        return self.folder(dictation) / stored.name


class LayoutTests(StoreCase):
    def test_every_kind_is_stored_once_by_pattern_0600_in_its_dictations_folder_and_reads_back(self):
        for kind, (put, get, data) in KINDS.items():
            with self.subTest(kind=kind):
                stored = put(self.dictation, data)
                self.assertRegex(stored.name, store.NAME_RE)
                self.assertEqual((stored.sha256, stored.size), (hashlib.sha256(data).hexdigest(), len(data)))
                path = self.path(self.dictation, stored)
                self.assertEqual(path.read_bytes(), data)  # the switch is off: the plain bytes
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
                self.assertEqual(get(self.dictation, stored.name, stored.sha256), data)
        for folder in (self.state / 'dictation', self.state / 'dictation' / str(self.ws.pk), self.folder(self.dictation)):
            self.assertEqual(stat.S_IMODE(folder.stat().st_mode), 0o700, folder.name)
        self.assertFalse(self.originals.exists())  # never under ORIGINALS_DIR, whose sweep deletes unnamed files

    def test_the_kinds_suffix_is_its_own(self):
        segment = store.store_segment(self.dictation, PCM)
        wav = store.store_wav(self.dictation, WAV)
        pdf = store.store_note_file(self.dictation, 'pdf', PDF_BYTES)
        self.assertTrue((segment.name.endswith('.pcm'), wav.name.endswith('.wav'), pdf.name.endswith('.pdf')))
        for get, name, sha in ((store.read_segment, wav.name, wav.sha256), (store.read_wav, segment.name, segment.sha256),
                               (store.read_wav, pdf.name, pdf.sha256), (store.read_note_file, wav.name, wav.sha256)):
            with self.subTest(read=get.__name__, name=name[-4:]), self.assertRaises(store.StoreRefused) as refused:
                get(self.dictation, name, sha)
            self.assertEqual(refused.exception.reason, 'name')
        with self.assertRaises(store.StoreRefused):
            store.store_note_file(self.dictation, 'txt', b'synthetic')

    def test_two_stores_of_the_same_bytes_are_two_files(self):
        first, second = store.store_segment(self.dictation, PCM), store.store_segment(self.dictation, PCM)
        self.assertNotEqual(first.name, second.name)
        self.assertEqual(len(list(self.folder(self.dictation).iterdir())), 2)


class RefusalTests(StoreCase):
    def test_a_name_outside_the_pattern_is_refused_before_anything_is_read(self):
        stored = store.store_segment(self.dictation, PCM)
        other = store.store_segment(self.other, PCM)
        names = ['../' + stored.name, f'{self.ws.pk}/{stored.name}', f'{self.other.pk}/{other.name}',
                 str(self.path(self.dictation, stored)), stored.name.upper(), stored.name[:-4], stored.name + '.pcm',
                 stored.name[1:], 'a' * 47 + '.pcm', '', None, 12, stored.name.replace('.pcm', '.PCM'),
                 stored.name + '\x00']
        for name in names:
            with self.subTest(name=name), self.assertRaises(store.StoreRefused) as refused:
                store.read_segment(self.dictation, name, stored.sha256)
            self.assertEqual(refused.exception.reason, 'name')
            self.assertNotIn(str(self.ws.pk), str(refused.exception))  # the sentence names no practice or file

    def test_another_practices_file_is_never_reached_through_this_dictation(self):
        theirs = store.store_segment(self.other, PCM)
        before = self.path(self.other, theirs).read_bytes()
        for dictation in (self.dictation, self.second):
            with self.subTest(dictation=str(dictation.pk)[:8]), self.assertRaises(store.StoreRefused) as refused:
                store.read_segment(dictation, theirs.name, theirs.sha256)
            self.assertEqual(refused.exception.reason, 'missing')
        self.assertFalse(store.remove_file(self.dictation, theirs.name))
        self.assertEqual(self.path(self.other, theirs).read_bytes(), before)

    def test_a_symbolic_link_anywhere_on_the_path_is_refused_never_followed(self):
        stored = store.store_segment(self.dictation, PCM)
        outside = Path(self.tmp.name) / 'outside'
        outside.mkdir()
        (outside / stored.name).write_bytes(PCM)
        path = self.path(self.dictation, stored)
        # the file itself
        path.unlink()
        path.symlink_to(outside / stored.name)
        with self.assertRaises(store.StoreRefused) as refused:
            store.read_segment(self.dictation, stored.name, stored.sha256)
        self.assertEqual(refused.exception.reason, 'link')
        # the dictation's folder, the practice's folder and the root, each replaced by a link to a copy that holds it
        levels = [self.folder(self.dictation), self.folder(self.dictation).parent, self.state / 'dictation']
        for level in levels:
            with self.subTest(level=level.relative_to(self.state).as_posix()):
                copy = Path(self.tmp.name) / f'copy-{len(level.parts)}'
                os.rename(level, copy)
                level.symlink_to(copy, target_is_directory=True)
                try:
                    with self.assertRaises(store.StoreRefused) as refused:
                        store.read_segment(self.dictation, stored.name, stored.sha256)
                    self.assertEqual(refused.exception.reason, 'link')
                    with self.assertRaises(store.StoreRefused):
                        store.store_segment(self.dictation, PCM)  # nothing is written through it either
                finally:
                    level.unlink()
                    os.rename(copy, level)

    def test_an_existing_name_is_never_overwritten(self):
        stored = store.store_segment(self.dictation, PCM)
        with mock.patch.object(store.secrets, 'token_hex', return_value=stored.name[:-4]), \
                self.assertRaises(store.StoreRefused) as refused:
            store.store_segment(self.dictation, b'\x01\x02' * 100)
        self.assertEqual(refused.exception.reason, 'exists')
        self.assertEqual(self.path(self.dictation, stored).read_bytes(), PCM)

    def test_a_changed_byte_is_refused_on_read(self):
        for kind, (put, get, data) in KINDS.items():
            with self.subTest(kind=kind):
                stored = put(self.dictation, data)
                path = self.path(self.dictation, stored)
                changed = bytearray(path.read_bytes())
                changed[len(changed) // 2] ^= 0x01
                path.write_bytes(bytes(changed))
                with self.assertRaises(store.StoreRefused) as refused:
                    get(self.dictation, stored.name, stored.sha256)
                self.assertEqual(refused.exception.reason, 'changed')
                with self.assertRaises(store.StoreRefused):
                    get(self.dictation, stored.name, 'not a sha256')

    def test_a_failed_read_back_leaves_no_file(self):
        with mock.patch.object(store, '_read_back', return_value=b'not what was written'), \
                self.assertRaises(store.StoreRefused):
            store.store_segment(self.dictation, PCM)
        self.assertEqual(list(self.folder(self.dictation).iterdir()), [])


class SealedStoreTests(StoreCase):
    """FILES_ENCRYPTION patched on (release 1b's switch): every write sealed, every read opened (mutation F-5)."""
    switch = 'on'

    def test_every_kind_is_written_sealed_and_opens_on_read(self):
        for kind, (put, get, data) in KINDS.items():
            with self.subTest(kind=kind):
                stored = put(self.dictation, data)
                on_disk = self.path(self.dictation, stored).read_bytes()
                sealer = SEALERS[kind]
                self.assertTrue(sealer.is_sealed(on_disk))
                self.assertNotIn(data[:24], on_disk)
                self.assertEqual(len(on_disk), sealer.HEADER_BYTES + len(data) + sealer.TAG_BYTES)
                self.assertEqual(stored.sha256, hashlib.sha256(data).hexdigest())  # the plaintext's
                self.assertEqual(get(self.dictation, stored.name, stored.sha256), data)

    def test_a_blob_sealed_for_another_practice_or_another_record_is_refused(self):
        stored = store.store_segment(self.dictation, PCM)
        path = self.path(self.dictation, stored)
        aad = f'{store.AUDIO_AAD}:{self.dictation.pk}/{stored.name}'
        planted = {
            'another practice': file_crypto.seal(self.other_ws.pk, PCM, aad),
            'another dictation': file_crypto.seal(self.ws.pk, PCM, f'{store.AUDIO_AAD}:{self.second.pk}/{stored.name}'),
            'another kind': file_crypto.seal(self.ws.pk, PCM, f'{store.NOTE_AAD}:{self.dictation.pk}/{stored.name}'),
        }
        for name, blob in planted.items():
            with self.subTest(sealed_for=name):
                path.write_bytes(blob)
                with self.assertRaises(store.StoreRefused) as refused:
                    store.read_segment(self.dictation, stored.name, stored.sha256)
                self.assertEqual(refused.exception.reason, 'not_authentic')
        path.write_bytes(file_crypto.seal(self.ws.pk, PCM, aad))  # the control: sealed for this record, it opens
        self.assertEqual(store.read_segment(self.dictation, stored.name, stored.sha256), PCM)

    def test_a_changed_sealed_byte_is_refused(self):
        stored = store.store_wav(self.dictation, WAV)
        path = self.path(self.dictation, stored)
        changed = bytearray(path.read_bytes())
        changed[-1] ^= 0x01
        path.write_bytes(bytes(changed))
        with self.assertRaises(store.StoreRefused) as refused:
            store.read_wav(self.dictation, stored.name, stored.sha256)
        self.assertEqual(refused.exception.reason, 'not_authentic')

    def test_no_dictation_system_check_and_no_message_of_its_own(self):
        found = checks.run_checks(include_deployment_checks=False)
        self.assertEqual([message for message in found if 'dictation' in f'{message.id} {message.msg}'.lower()], [])
        self.assertEqual([message.id for message in found if message.level >= checks.ERROR], [])  # the key is set


class OpenedByFormatTests(StoreCase):
    """V1-D-11: every read is opened by the blob's own format, never by the switch (mutation F-6), so release 1b's flip
    changes nothing a Dictation reader sees: a file stored off opens on, and one sealed on opens off."""

    def test_a_file_stored_with_the_switch_off_opens_with_it_on(self):
        stored = {kind: (put(self.dictation, data), get, data) for kind, (put, get, data) in KINDS.items()}
        self.pin('on')
        for kind, (item, get, data) in stored.items():
            with self.subTest(kind=kind):
                self.assertFalse(SEALERS[kind].is_sealed(self.path(self.dictation, item).read_bytes()))
                self.assertEqual(get(self.dictation, item.name, item.sha256), data)

    def test_a_file_sealed_with_the_switch_on_opens_with_it_off(self):
        self.pin('on')
        stored = {kind: (put(self.dictation, data), get, data) for kind, (put, get, data) in KINDS.items()}
        self.pin('off')
        for kind, (item, get, data) in stored.items():
            with self.subTest(kind=kind):
                self.assertTrue(SEALERS[kind].is_sealed(self.path(self.dictation, item).read_bytes()))
                self.assertEqual(get(self.dictation, item.name, item.sha256), data)

    def test_a_sealed_file_with_no_key_is_refused_never_served_sealed(self):
        self.pin('on')
        stored = store.store_segment(self.dictation, PCM)
        self.pin('off')
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(file_crypto.KEK_NAME, None)
            with self.assertRaises(store.StoreRefused) as refused:
                store.read_segment(self.dictation, stored.name, stored.sha256)
        self.assertEqual(refused.exception.reason, 'no_key')


class RemovalTests(StoreCase):
    def test_remove_file_unlinks_one_file_and_says_whether_it_was_there(self):
        stored = store.store_segment(self.dictation, PCM)
        self.assertTrue(store.remove_file(self.dictation, stored.name))
        self.assertFalse(store.remove_file(self.dictation, stored.name))
        self.assertFalse(self.path(self.dictation, stored).exists())
        self.assertFalse(store.remove_file(ds.dictation(self.membership), stored.name))  # no folder: nothing to do

    def test_remove_audio_keeps_the_note_files(self):
        segment, wav = store.store_segment(self.dictation, PCM), store.store_wav(self.dictation, WAV)
        pdf, docx = (store.store_note_file(self.dictation, 'pdf', PDF_BYTES),
                     store.store_note_file(self.dictation, 'docx', DOCX_BYTES))
        theirs = store.store_wav(self.second, WAV)
        self.assertEqual(store.remove_audio(self.ws.pk, self.dictation.pk), 2)
        self.assertEqual(sorted(path.name for path in self.folder(self.dictation).iterdir()),
                         sorted([pdf.name, docx.name]))
        self.assertFalse(any(self.path(self.dictation, item).exists() for item in (segment, wav)))
        self.assertTrue(self.path(self.second, theirs).exists())
        self.assertEqual(store.remove_audio(self.ws.pk, self.dictation.pk), 0)

    def test_remove_dictation_takes_its_folder_and_the_practices_once_empty(self):
        store.store_segment(self.dictation, PCM)
        store.store_note_file(self.dictation, 'pdf', PDF_BYTES)
        theirs = store.store_segment(self.second, PCM)
        stray = self.folder(self.dictation) / 'not-a-store-name.tmp'
        stray.write_bytes(b'synthetic')
        self.assertEqual(store.remove_dictation(self.ws.pk, self.dictation.pk), 3)
        self.assertFalse(self.folder(self.dictation).exists())
        self.assertTrue(self.path(self.second, theirs).exists())  # the practice's folder stays for the other one
        self.assertEqual(store.remove_dictation(self.ws.pk, self.second.pk), 1)
        self.assertFalse((self.state / 'dictation' / str(self.ws.pk)).exists())
        self.assertEqual(store.remove_dictation(self.ws.pk, self.second.pk), 0)

    def test_a_link_in_the_folder_is_unlinked_never_followed(self):
        store.store_segment(self.dictation, PCM)
        target = Path(self.tmp.name) / 'keep-me'
        target.write_bytes(b'synthetic, outside the store')
        (self.folder(self.dictation) / ('b' * 48 + '.wav')).symlink_to(target)
        self.assertEqual(store.remove_audio(self.ws.pk, self.dictation.pk), 2)
        self.assertEqual(target.read_bytes(), b'synthetic, outside the store')

    def goes_as_it_is_read(self, gone, at):
        """Another process takes ``gone`` away as the folder ``at`` is read: after it, or before it where they are one."""
        listdir = os.listdir

        def listed(folder):
            names = [] if folder == gone else listdir(folder)
            if folder == at or (isinstance(folder, int) and os.path.samestat(os.fstat(folder), at.stat())):
                shutil.rmtree(gone) if gone.is_dir() else gone.unlink()
            return names or listdir(folder)
        return mock.patch.object(store.os, 'listdir', listed)

    def test_a_file_that_the_worker_takes_away_meanwhile_keeps_no_other_one_there(self):
        """A dictation is discarded as the worker, its sound joined, takes the pieces away one by one."""
        folder = self.folder(self.dictation)
        for remove, left in ((store.remove_audio, 1), (store.remove_dictation, 0)):
            for _ in range(3):
                store.store_segment(self.dictation, PCM)
            store.store_wav(self.dictation, WAV)
            if left:
                store.store_note_file(self.dictation, 'pdf', PDF_BYTES)
            first = min(path for path in folder.iterdir() if path.suffix != '.pdf')
            with self.subTest(remove.__name__):
                with self.goes_as_it_is_read(first, folder):
                    removed = remove(self.ws.pk, self.dictation.pk)
                stays = [path.suffix for path in folder.iterdir()] if folder.exists() else []
                self.assertEqual((removed, stays), (3, ['.pdf']) if left else (4, []))

    def test_what_goes_while_the_store_is_listed_is_passed_over(self):
        theirs, folder = store.store_segment(self.other, PCM), self.folder(self.dictation)
        practice, root = folder.parent, folder.parent.parent
        for gone, at in ((practice, root), (practice, practice), (folder, practice), (folder, folder), (None, folder)):
            stored = store.store_segment(self.dictation, PCM)
            gone = gone or self.path(self.dictation, stored)
            with self.subTest(gone=gone.name, at=at.name), self.goes_as_it_is_read(gone, at):
                self.assertEqual([(entry.dictation, entry.name) for entry in store.stored_entries()],
                                 [(str(self.other.pk), theirs.name)])
                self.assertFalse(gone.exists())
        with self.assertRaises(store.StoreRefused):
            list(store.stored_entries(''))  # no practice is not every practice

    def test_what_another_removes_at_the_same_moment_is_gone_and_no_fault(self):
        """A Discard, the sweep of the files that no row names and the worker meet in one folder: between whatever two
        calls of the one another takes all that is there."""
        folder = self.folder(self.dictation)

        def another():
            taken.append(sum(path.is_file() for path in folder.parent.rglob('*')))
            shutil.rmtree(folder.parent)
        for name, remove in (('a dictation', lambda: store.remove_dictation(self.ws.pk, self.dictation.pk)),
                             ('its sound', lambda: store.remove_audio(self.ws.pk, self.dictation.pk)),
                             ('one file', lambda: store.remove_file(self.dictation, names[0]))):
            for number in itertools.count(1):
                names, taken = [store.store_segment(self.dictation, PCM).name for _ in range(2)], []
                with self.subTest(name, number=number), before_call(number, another):
                    removed = remove()
                stays = len(list(folder.glob('*')))
                self.assertEqual(removed + sum(taken) + stays, 2, (name, number))
                self.assertFalse(taken and folder.parent.exists(), (name, number))
                if not taken:
                    break
            self.assertGreater(number, 8, 'the control: that many points there are')
            shutil.rmtree(folder.parent, ignore_errors=True)

    def test_a_file_that_goes_as_it_is_read_is_missing(self):
        for number in itertools.count(1):
            stored, gone = store.store_segment(self.dictation, PCM), []
            with self.subTest(number), before_call(
                    number, lambda: gone.append(shutil.rmtree(self.folder(self.dictation).parent))):
                try:
                    self.assertEqual(store.read_segment(self.dictation, stored.name, stored.sha256), PCM)
                except store.StoreRefused as refused:
                    self.assertEqual((refused.reason, len(gone)), ('missing', 1))
            if not gone:
                break
        self.assertGreater(number, 8, 'the control: that many points there are')

    def test_what_is_put_there_at_that_moment_is_refused_as_ever(self):
        """A link in the folder's place, a folder that nobody may open now, a file in a folder that was just emptied."""
        folder, outside = self.folder(self.dictation), Path(self.tmp.name) / 'outside'
        outside.mkdir()
        (outside / ('c' * 48 + '.pcm')).write_bytes(b'synthetic, outside the store')

        def linked():
            folder.rename(Path(tempfile.mkdtemp(dir=self.tmp.name)) / 'aside')
            folder.symlink_to(outside, target_is_directory=True)

        def closed():
            raise PermissionError(errno.EACCES, 'synthetic')

        def filled():
            (folder / ('d' * 48 + '.pcm')).write_bytes(PCM)

        def remove():
            return store.remove_dictation(self.ws.pk, self.dictation.pk)
        store.store_segment(self.dictation, PCM)
        with before_call(0, None) as met:
            remove()
        opens, removes = met.index('listdir'), met.index('rmdir') + 1  # its own folder, by the number of the call
        for number, act, refusal in ((opens, linked, 'link'), (opens, closed, 'unreadable'), (removes - 1, linked, 'link'),
                                     (removes, linked, NotADirectoryError), (removes, filled, OSError)):
            store.store_segment(self.dictation, PCM)
            with self.subTest(met[number - 1], put=act.__name__):
                with before_call(number, act), self.assertRaises((store.StoreRefused, OSError)) as refused:
                    remove()
                self.assertEqual(getattr(refused.exception, 'reason', type(refused.exception)), refusal)
            folder.unlink() if folder.is_symlink() else shutil.rmtree(folder)
        self.assertEqual([path.read_bytes() for path in outside.iterdir()], [b'synthetic, outside the store'])

    def test_a_sub_folder_refuses_the_removal(self):
        store.store_segment(self.dictation, PCM)
        (self.folder(self.dictation) / 'sub').mkdir()
        with self.assertRaises(store.StoreRefused) as refused:
            store.remove_dictation(self.ws.pk, self.dictation.pk)
        self.assertEqual(refused.exception.reason, 'folder')

    def test_stored_entries_walk_every_level_without_entering_a_link(self):
        segment = store.store_segment(self.dictation, PCM)
        store.store_segment(self.other, PCM)
        (self.state / 'dictation' / 'stray-file').write_bytes(b'x')
        linked = Path(self.tmp.name) / 'linked'
        linked.mkdir()
        (linked / ('c' * 48 + '.pcm')).write_bytes(b'x')
        (self.state / 'dictation' / str(self.ws.pk) / str(self.second.pk)).symlink_to(linked, target_is_directory=True)
        entries = list(store.stored_entries())
        mine = [entry for entry in entries if entry.dictation == str(self.dictation.pk)]
        self.assertEqual([(entry.name, entry.kind, entry.size) for entry in mine], [(segment.name, 'file', len(PCM))])
        self.assertIn((None, None, 'stray-file', 'file'),
                      [(entry.practice, entry.dictation, entry.name, entry.kind) for entry in entries])
        self.assertIn((str(self.ws.pk), None, str(self.second.pk), 'link'),
                      [(entry.practice, entry.dictation, entry.name, entry.kind) for entry in entries])
        self.assertNotIn('c' * 48 + '.pcm', [entry.name for entry in entries])  # the link was not entered
        self.assertEqual({entry.practice for entry in store.stored_entries(self.other_ws.pk)}, {str(self.other_ws.pk)})
        self.assertEqual(store.practice_folder(self.ws.pk), self.state / 'dictation' / str(self.ws.pk))
