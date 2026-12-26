"""One key per recording (dictation.recording_key; V1-D-11): while stored files are sealed, a recording opens by its own
key alone, and that key goes in the transaction that deletes the recording. Each deletion is judged by a copy of the
sealed file kept aside before it: put back, it must open no more. Synthetic data only."""
import base64
import os
from unittest import mock

from dictation import audio_store as store
from dictation import models as dm
from dictation import recording_key, sweeps
from studio import file_crypto
from tests import dictation_support as ds
from tests.test_dictation_store import PCM, StoreCase
from tests.test_dictation_sweeps import DAY, NOW, WAV, SweepCase
from tests.test_legal_hold import hold

KEYS = dm.RecordingKey.objects


class KeyTests(StoreCase):
    switch = 'on'

    def test_a_recording_has_one_key_of_its_own_kept_wrapped_and_a_signed_file_uses_the_practices(self):
        stored = [store.store_segment(self.dictation, PCM), store.store_segment(self.dictation, PCM),
                  store.store_wav(self.dictation, PCM)]
        for item in stored:
            self.assertTrue(recording_key.is_sealed(self.path(self.dictation, item).read_bytes()))
        row = KEYS.get()  # one for the three files
        self.assertEqual(row.dictation_id, self.dictation.pk)
        self.assertTrue(file_crypto.is_sealed(bytes(row.wrapped_key)))
        note = store.store_note_file(self.dictation, 'pdf', PCM)
        self.assertTrue(file_crypto.is_sealed(self.path(self.dictation, note).read_bytes()))
        store.store_segment(self.second, PCM)
        keys = [recording_key._key(self.ws.pk, pk, create=False) for pk in (self.dictation.pk, self.second.pk)]
        self.assertEqual([len(key) for key in keys], [32, 32])
        self.assertNotEqual(*keys)
        self.assertEqual(KEYS.count(), 2)

    def test_a_key_put_on_another_dictation_opens_nothing(self):
        mine, theirs = store.store_wav(self.dictation, PCM), store.store_wav(self.second, PCM)
        sweeps.delete_rows(dm.RecordingKey, 'dictation', [self.second.pk])
        KEYS.create(dictation=self.second, wrapped_key=KEYS.get(dictation=self.dictation).wrapped_key)
        with self.assertRaises(store.StoreRefused) as refused:
            store.read_wav(self.second, theirs.name, theirs.sha256)
        self.assertEqual(refused.exception.reason, 'no_key')  # the row is wrong, and nothing is said of the sound
        with self.assertRaises(file_crypto.KeyUnavailable):  # nor is anything sealed with it: it would outlive its own
            recording_key.seal(self.ws.pk, self.second.pk, PCM, 'a name')
        self.assertEqual(store.read_wav(self.dictation, mine.name, mine.sha256), PCM)

    def test_what_is_sealed_opens_only_whole_and_only_as_what_it_was(self):
        ids = (self.ws.pk, self.dictation.pk)
        blob, again = [recording_key.seal(*ids, PCM, 'a name') for _ in range(2)]
        self.assertEqual(recording_key.open_sealed(*ids, blob, 'a name'), PCM)
        header = recording_key.HEADER_BYTES
        self.assertNotEqual(blob[:header], again[:header])  # never the same nonce under one key
        for data, name in ((blob[:-1] + bytes([blob[-1] ^ 1]), 'a name'), (blob, 'another name')):
            with self.subTest(name=name), self.assertRaises(file_crypto.NotAuthentic):
                recording_key.open_sealed(*ids, data, name)

    def test_none_is_made_while_nothing_is_sealed(self):
        self.pin('off')
        stored = store.store_wav(self.dictation, PCM)
        self.assertEqual(self.path(self.dictation, stored).read_bytes(), PCM)
        self.assertFalse(KEYS.exists())

    def test_a_recording_that_does_not_open_as_it_was_written_is_not_stored(self):
        self.pin('off')
        with self.assertRaises(store.StoreRefused):  # bytes that wear the sealed mark: refused, never served as sound
            store.store_segment(self.dictation, recording_key.MAGIC + PCM)
        self.assertEqual(list(self.folder(self.dictation).iterdir()), [])


class ErasedTests(SweepCase):
    def setUp(self):
        super().setUp()
        self.sealing()

    def sealing(self):
        key = mock.patch.dict(os.environ, {file_crypto.KEK_NAME: base64.b64encode(os.urandom(32)).decode()})
        key.start()
        self.addCleanup(key.stop)
        on = self.settings(FILES_ENCRYPTION='on', FILES_KEK_FILE='')
        on.enable()
        self.addCleanup(on.disable)

    def recorded(self, membership=None, **kwargs):
        """A dictation with its recording, and the WAV's sealed bytes kept aside: (dictation, wav, bytes)."""
        dictation = ds.dictation(membership or self.membership, **kwargs)
        _, wav = self.with_audio(dictation)
        self.assertEqual(store.read_wav(dictation, wav.name, wav.sha256), WAV)
        return dictation, wav, (self.folder(dictation) / wav.name).read_bytes()

    def assert_erased(self, dictation, wav, kept):
        self.assertFalse(KEYS.filter(dictation_id=dictation.pk).exists())
        self.assertFalse((self.folder(dictation) / wav.name).exists())
        self.folder(dictation).mkdir(parents=True, exist_ok=True)
        (self.folder(dictation) / wav.name).write_bytes(kept)
        with self.assertRaises(store.StoreRefused) as refused:
            store.read_wav(dictation, wav.name, wav.sha256)
        self.assertEqual(refused.exception.reason, 'no_key')

    def test_the_audio_sweep_erases_the_recording_and_keeps_the_signed_file(self):
        due = dict(state=dm.Dictation.SIGNED, now=NOW - 31 * DAY, signed_at=NOW - 31 * DAY)
        gone = self.recorded(**due)
        note = self.with_note_file(gone[0])
        kept = self.recorded(state=dm.Dictation.SIGNED, now=NOW - DAY, signed_at=NOW - DAY)
        self.assertEqual(self.sweep()['audio_deleted'], 1)
        self.assert_erased(*gone)
        self.assertTrue(store.read_note_file(gone[0], note.name, note.sha256).startswith(b'%PDF'))
        self.assertEqual(store.read_wav(kept[0], kept[1].name, kept[1].sha256), WAV)

    def test_discard_and_the_unsigned_sweep_erase_it_too(self):
        discarded = self.recorded(state=dm.Dictation.TRANSCRIBED, now=NOW - DAY)
        expired = self.recorded(state=dm.Dictation.TRANSCRIBED, now=NOW - 31 * DAY)
        with self.captureOnCommitCallbacks(execute=True):
            sweeps.discard(discarded[0], self.doctor)
        self.assertEqual(self.sweep()['expired'], 1)
        for gone in (discarded, expired):
            self.assert_erased(*gone)

    def test_a_practice_under_a_legal_hold_keeps_its_keys(self):
        due = dict(state=dm.Dictation.SIGNED, now=NOW - 31 * DAY, signed_at=NOW - 31 * DAY)
        dictation, wav, _ = self.recorded(**due)
        hold(self.ws)
        self.assertEqual(self.sweep()['audio_deleted'], 0)
        self.assertEqual(store.read_wav(dictation, wav.name, wav.sha256), WAV)
