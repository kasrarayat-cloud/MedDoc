"""Lane W's test helpers for Dictation's speech and worker (named so the suite tool, which runs tests/test_*.py, never
runs it as a module). Synthetic only: tones and ramps made in memory, the patient ZZPATIENTZZ, no file in the tree.

- pcm(frames), wav(seconds): synthetic 16 kHz mono 16-bit audio.
- MemoryStore / memory_store(): an in-memory stand-in for dictation.audio_store's contract (lane F's store, still a
  stub on this branch), kept to that contract's shape: every write sealed with the practice's key while
  FILES_ENCRYPTION is on (studio.file_crypto.seal), every read opened by the blob's own format (is_sealed, then
  open_sealed, else the plain bytes) and its sha256 checked. A test that needs the real store uses it directly and is
  marked so in lane W's AFTER.md.
- recorded(membership, parts): a dictation as lane A leaves it at Finish (state transcribing, its segments stored and
  their rows written, the totals set) with its transcribe job queued.
"""
from __future__ import annotations

import base64
import contextlib
import hashlib
import os
import struct
import uuid
from unittest import mock

from django.test import override_settings
from django.utils import timezone

from dictation import audio_store
from dictation import models as dm
from dictation.speech import audio
from studio import file_crypto
from tests import dictation_support as ds

CANARY = 'ZZPATIENTZZ'


def pcm(frames: int, *, start: int = 0) -> bytes:
    """``frames`` samples, each its own position mod 30000: any reordering or loss shows in the bytes."""
    return b''.join(struct.pack('<h', (start + n) % 30000) for n in range(frames))


def wav(seconds: float = 1.0) -> bytes:
    return audio.build_wav([(1, pcm(int(seconds * audio.RATE)))])


class MemoryStore:
    """See the module. ``blobs`` maps (dictation id, name) to the bytes as stored (sealed or plain)."""

    def __init__(self):
        self.blobs = {}
        self.removed = []

    @staticmethod
    def _aad(name):
        return f'dictation-audio:{name}'

    def _store(self, dictation, data, suffix):
        name = uuid.uuid4().hex + uuid.uuid4().hex[:16] + suffix
        data = bytes(data)
        blob = file_crypto.seal(dictation.workspace_id, data, self._aad(name)) if file_crypto.enabled() else data
        self.blobs[(str(dictation.pk), name)] = blob
        return audio_store.StoredFile(name=name, sha256=hashlib.sha256(data).hexdigest(), size=len(data))

    def _read(self, dictation, name, sha256):
        blob = self.blobs.get((str(dictation.pk), name))
        if blob is None:
            raise audio_store.StoreRefused('No such stored file.')
        data = file_crypto.open_sealed(dictation.workspace_id, blob, self._aad(name)) if file_crypto.is_sealed(
            blob) else blob
        if hashlib.sha256(data).hexdigest() != sha256:
            raise audio_store.StoreRefused('The stored bytes do not match their sha256.')
        return data

    def store_segment(self, dictation, data):
        return self._store(dictation, data, audio_store.SEGMENT)

    def read_segment(self, dictation, name, sha256):
        return self._read(dictation, name, sha256)

    def store_wav(self, dictation, data):
        return self._store(dictation, data, audio_store.WAV)

    def read_wav(self, dictation, name, sha256):
        return self._read(dictation, name, sha256)

    def remove_file(self, dictation, name):
        self.removed.append(name)
        return self.blobs.pop((str(dictation.pk), name), None) is not None

    def stored(self, dictation, name):
        return self.blobs[(str(dictation.pk), name)]


@contextlib.contextmanager
def sealing(switch: str):
    """FILES_ENCRYPTION pinned to ``switch`` with exactly one key source (V1-D-11: every test that stores or reads bytes
    pins both, so release 1b's flip changes no Dictation test): 'on' with a fresh test key in the environment, 'off' with
    none; FILES_KEK_FILE empty either way."""
    environment = {name: value for name, value in os.environ.items() if name != file_crypto.KEK_NAME}
    if switch == 'on':
        environment[file_crypto.KEK_NAME] = base64.b64encode(os.urandom(32)).decode('ascii')
    with override_settings(FILES_ENCRYPTION=switch, FILES_KEK_FILE=''), mock.patch.dict(os.environ, environment,
                                                                                        clear=True):
        yield


@contextlib.contextmanager
def memory_store():
    store = MemoryStore()
    with mock.patch.multiple(audio_store, store_segment=store.store_segment, read_segment=store.read_segment,
                             store_wav=store.store_wav, read_wav=store.read_wav, remove_file=store.remove_file):
        yield store


def recorded(membership, parts, *, store, typed=None, now=None, queue=True):
    """(dictation, job): a dictation of ``membership``'s doctor at Finish, its ``parts`` (PCM bytes, in index order
    1..n) stored as segments through ``store``, with a queued transcribe job (``queue``)."""
    now = now or timezone.now()
    dictation = ds.dictation(membership, state=dm.Dictation.TRANSCRIBING, typed=typed, now=now)
    for index, data in enumerate(parts, start=1):
        stored = store.store_segment(dictation, data)
        dm.AudioSegment.objects.create(dictation=dictation, index=index, client_key=uuid.uuid4(), size=stored.size,
                                       sha256=stored.sha256, stored_name=stored.name)
    dm.Dictation.objects.filter(pk=dictation.pk).update(segment_count=len(parts),
                                                        byte_total=sum(len(data) for data in parts))
    dictation.refresh_from_db()
    job = None
    if queue:
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.TRANSCRIBE,
                                             requested_by=membership.user)
    return dictation, job
