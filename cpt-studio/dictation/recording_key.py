"""One key per recording (V1-D-11 and V1-D-23; SPEC 3.3): while stored files are sealed (settings.FILES_ENCRYPTION), a
dictation's segments and its WAV are sealed with a key of their own, so that deleting a recording is a cryptographic
erase: the key's row goes in the transaction that deletes the recording (dictation.sweeps), and what is left of its files
on the disk opens no more. The key's own bytes stay in the database's freed pages until a later row is written over
them, and longer in its log and in the backups (ops/INSTALL.md, Known limits).

    seal(workspace_id, dictation_id, data, aad)          ``data`` sealed with the recording's key, made at its first seal
    open_sealed(workspace_id, dictation_id, blob, aad)   the data back; studio.file_crypto's NotAuthentic for a changed
                                                         byte or another record, KeyUnavailable when the key is gone,
                                                         or its row is damaged
    is_sealed(blob)                                      whether ``blob`` is in this format (it reads the format only)

The key is 32 random bytes, kept only wrapped: sealed by studio.file_crypto with the practice's own key, the dictation
named in its associated data, so a key put on another dictation's row opens nothing. A recording whose key's row is lost
is given no second one, as no practice is (studio.sealing's key_is_lost). The format: b'CPTR1', a 12-byte
random nonce, then the AES-256-GCM ciphertext and its 16-byte tag; the associated data is that mark, the practice and the
caller's ``aad`` (the kind, the dictation and the file's name). A signed document's files are not a recording: they are
kept while the practice is a customer and stay sealed with the practice's key.
"""
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from studio import file_crypto

from .models import RecordingKey

MAGIC = b'CPTR1'
NONCE_BYTES, TAG_BYTES, KEY_BYTES = 12, 16, 32
HEADER_BYTES = len(MAGIC) + NONCE_BYTES


def is_sealed(blob) -> bool:
    return len(blob) >= HEADER_BYTES + TAG_BYTES and bytes(blob[:len(MAGIC)]) == MAGIC


def _key(workspace_id, dictation_id, *, create) -> bytes:
    """The recording's key, made and stored wrapped at its first seal when ``create``."""
    aad = f'dictation-recording-key:{dictation_id}'
    row = RecordingKey.objects.filter(dictation_id=dictation_id).first()
    if row is None:
        if not create:
            raise file_crypto.KeyUnavailable('This recording has no key: it was deleted.')
        from studio import sealing  # it imports this module
        if sealing.key_is_lost(workspace_id, dictation_id):
            raise file_crypto.KeyUnavailable('This recording\'s key is lost: files of it are sealed, or cannot be '
                                             'read now.')
        wrapped = file_crypto.seal(workspace_id, os.urandom(KEY_BYTES), aad)
        # two first seals at once: the second finds the first's row and opens it (its own key is never used)
        row, _ = RecordingKey.objects.get_or_create(dictation_id=dictation_id, defaults={'wrapped_key': wrapped})
    try:
        return file_crypto.open_sealed(workspace_id, bytes(row.wrapped_key), aad)
    except file_crypto.NotAuthentic:  # the row is damaged, which says nothing of the sound: put back, it opens it again
        raise file_crypto.KeyUnavailable('This recording\'s key does not open with its practice\'s.') from None


def _data_aad(workspace_id, aad) -> bytes:
    return MAGIC + f'{workspace_id}:{aad}'.encode('utf-8')


def seal(workspace_id, dictation_id, data, aad) -> bytes:
    key, nonce = _key(workspace_id, dictation_id, create=True), os.urandom(NONCE_BYTES)
    return MAGIC + nonce + AESGCM(key).encrypt(nonce, data, _data_aad(workspace_id, aad))


def open_sealed(workspace_id, dictation_id, blob, aad) -> bytes:
    key = _key(workspace_id, dictation_id, create=False)
    try:
        return AESGCM(key).decrypt(blob[len(MAGIC):HEADER_BYTES], blob[HEADER_BYTES:], _data_aad(workspace_id, aad))
    except InvalidTag:
        raise file_crypto.NotAuthentic('The recording was changed, or sealed for another record.') from None
