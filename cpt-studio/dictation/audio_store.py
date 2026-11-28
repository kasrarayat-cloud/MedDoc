"""Dictation's file store: segments, the WAV, the signed note's files (lane F; BUILD-PLAN 2.2; SPEC 3.3, DS-6;
revision 5's V1-D-11).

The root is STATE_DIR/dictation/<practice>/<dictation>/, never ORIGINALS_DIR (whose daily sweep deletes any file no
studio row names). The discipline is studio/storage.py's: names by pattern (48 lowercase hex characters and the kind's
suffix: .pcm a segment, .wav the recording, .pdf and .docx a signed note's files), exclusive create, no symbolic link
followed, mode 0600, fsync, the bytes read back and checked. Every write is sealed while FILES_ENCRYPTION is on
(studio.file_crypto.seal); every read is opened by the blob's own format, never by the switch: is_sealed(blob), then
open_sealed, else the plain bytes; the sha256 a row records is the plaintext's, checked after opening.

- store_segment(dictation, data) / read_segment(dictation, name, sha256): a segment's PCM (lane A writes, lane W reads);
- store_wav(dictation, data) / read_wav(dictation, name, sha256): the joined WAV (lane W writes; lanes A and W read);
- store_note_file(dictation, fmt, data) / read_note_file(dictation, name, sha256): a signed note's PDF or Word file
  (lane N writes inside the signing transaction; lane A serves it);
- remove_file(dictation, name): one stored file unlinked (lane W, the segments once the WAV is stored);
- remove_audio(workspace_id, dictation_id): the segments and the WAV, keeping the note files (the audio sweep, F2);
- remove_dictation(workspace_id, dictation_id): the dictation's whole folder (Discard, the unsigned sweep, the disposal).
A file is unlinked only after the transaction that deleted its row commits (the callers' order); a refused name, a
symbolic link or a changed byte raises StoreRefused, whose sentence names no file and no practice.

Contract stubs from lane F's first commit: each raises NotImplementedError until lane F's next commit replaces it.
"""
from dataclasses import dataclass

SEGMENT, WAV, PDF, DOCX = '.pcm', '.wav', '.pdf', '.docx'


class StoreRefused(Exception):
    """A name outside the pattern or the dictation's folder, a symbolic link, an existing file, or bytes that do not
    match their recorded sha256: refused, and nothing was written or returned."""


@dataclass(frozen=True)
class StoredFile:
    """What a row records of a stored file: its name in the dictation's folder, the plaintext's sha256 and size."""
    name: str
    sha256: str
    size: int


def store_segment(dictation, data: bytes) -> StoredFile:
    raise NotImplementedError('lane F')


def read_segment(dictation, name: str, sha256: str) -> bytes:
    raise NotImplementedError('lane F')


def store_wav(dictation, data: bytes) -> StoredFile:
    raise NotImplementedError('lane F')


def read_wav(dictation, name: str, sha256: str) -> bytes:
    raise NotImplementedError('lane F')


def store_note_file(dictation, fmt: str, data: bytes) -> StoredFile:
    raise NotImplementedError('lane F')


def read_note_file(dictation, name: str, sha256: str) -> bytes:
    raise NotImplementedError('lane F')


def remove_file(dictation, name: str) -> bool:
    raise NotImplementedError('lane F')


def remove_audio(workspace_id, dictation_id) -> int:
    raise NotImplementedError('lane F')


def remove_dictation(workspace_id, dictation_id) -> int:
    raise NotImplementedError('lane F')
