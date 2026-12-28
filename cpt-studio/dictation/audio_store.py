"""Dictation's file store: segments, the WAV, the signed note's files (lane F; BUILD-PLAN 2.2; SPEC 3.3, DS-6;
revision 5's V1-D-11).

The root is STATE_DIR/dictation/<practice>/<dictation>/, never ORIGINALS_DIR (whose daily sweep deletes any file no
studio row names). The discipline is studio/storage.py's: names by pattern (48 lowercase hex characters and the kind's
suffix: .pcm a segment, .wav the recording, .pdf and .docx a signed note's files), exclusive create, no symbolic link
followed, mode 0600, fsync, the bytes read back and checked. Every folder on the way is opened from the one above it
with O_NOFOLLOW (studio.storage._read_bytes' way), so a link put anywhere in the path is refused, never followed.

Sealing (V1-D-11). Every write is sealed while FILES_ENCRYPTION is on, with the kind, the dictation and the name as
associated data: a recording with a key of its own (dictation.recording_key), which goes when the recording is deleted, a
signed document's file with the practice's (studio.file_crypto). Every read is opened by the blob's own format, never by
the switch: is_sealed(blob), then open_sealed, else the plain bytes - CPT Studio's own mixed mode, so a file stored before
sealing was turned on still opens after it, and a sealed one opens with the switch off. The sha256 a row records is
always the plaintext's, checked after opening; a download serves the opened file, never the stored bytes. A file stored
before is sealed by seal_in_place (studio.sealing).

- store_segment(dictation, data) / read_segment(dictation, name, sha256): a segment's PCM (lane A writes, lane W reads);
- store_wav(dictation, data) / read_wav(dictation, name, sha256): the joined WAV (lane W writes; lanes A and W read);
- store_note_file(dictation, fmt, data) / read_note_file(dictation, name, sha256): a signed note's PDF or Word file
  (lane N writes inside the signing transaction; lane A serves it);
- seal_in_place(dictation, name, sha256): a file stored before files were sealed, sealed (studio.sealing);
- remove_file(dictation, name): one stored file unlinked (lane W, the segments once the WAV is stored);
- remove_audio(workspace_id, dictation_id): the segments and the WAV, keeping the note files (the audio sweep, F2);
- remove_dictation(workspace_id, dictation_id): the dictation's whole folder (Discard, the unsigned sweep, the disposal);
- stored_entries() and practice_folder(workspace_id): what the orphan sweep and the disposal walk (F2).
A file is unlinked only after the transaction that deleted its row commits (the callers' order). Every refusal - a name
outside the pattern or the kind, a symbolic link, an existing file, a missing one, bytes that do not open or do not
match their recorded sha256 - raises StoreRefused, whose sentence names no file and no practice (its ``reason`` is one
of REASONS, for a caller that must tell them apart). Nothing here asks dictation.access.on_for or the switch.
"""
import errno
import hashlib
import os
import re
import secrets
import stat
import uuid
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings

from studio import file_crypto
from studio.storage import sealing_copy

from . import recording_key

SEGMENT, WAV, PDF, DOCX = '.pcm', '.wav', '.pdf', '.docx'
AUDIO_SUFFIXES = (SEGMENT, WAV)
NOTE_SUFFIXES = {'pdf': PDF, 'docx': DOCX}
# The exact shape of a name this store writes: 48 lowercase hex characters (secrets.token_hex(24)) and one suffix.
NAME_RE = re.compile(r'[0-9a-f]{48}(\.pcm|\.wav|\.pdf|\.docx)')
SHA256_RE = re.compile(r'[0-9a-f]{64}')
ROOT_NAME = 'dictation'
# associated data kinds: a sealed blob opens only for its practice, its kind, its dictation and its name
AUDIO_AAD, NOTE_AAD = 'dictation-audio', 'dictation-note'
REASONS = ('name', 'link', 'exists', 'missing', 'changed', 'not_authentic', 'no_key', 'unreadable', 'folder')
_NOFOLLOW = getattr(os, 'O_NOFOLLOW', 0)
_SENTENCES = {
    'name': 'The stored file was refused: its name is not one this store writes.',
    'link': 'The stored file was refused: a symbolic link is never followed.',
    'exists': 'The stored file was refused: a file of that name exists already.',
    'missing': 'The stored file is not there.',
    'changed': 'The stored file no longer matches its recorded sha256.',
    'not_authentic': 'The stored file does not open: it was changed, or sealed for another record.',
    'no_key': 'The stored file is sealed and no key can open it now.',
    'unreadable': 'The stored file cannot be read.',
    'folder': 'The dictation\'s folder holds an entry this store does not write.',
}


class StoreRefused(Exception):
    """A name outside the pattern or the dictation's folder, a symbolic link, an existing file, a missing one, or bytes
    that do not open or do not match their recorded sha256: refused, and nothing was written or returned. The sentence
    names no file and no practice; ``reason`` is one of REASONS."""

    def __init__(self, reason):
        self.reason = reason if reason in REASONS else 'unreadable'
        super().__init__(_SENTENCES[self.reason])


def why(error) -> str:
    """What a log may say of ``error``: this store's reason, or the error's type, and never a file's name."""
    return error.reason if isinstance(error, StoreRefused) else type(error).__name__


@dataclass(frozen=True)
class StoredFile:
    """What a row records of a stored file: its name in the dictation's folder, the plaintext's sha256 and size."""
    name: str
    sha256: str
    size: int


def _uuid_text(value, what) -> str:
    value = getattr(value, 'pk', value)
    try:
        return str(uuid.UUID(str(value)))
    except (TypeError, ValueError, AttributeError):
        raise StoreRefused('name') from None


def root_path() -> Path:
    """The store's root, STATE_DIR/dictation (it may not exist yet)."""
    return Path(settings.STATE_DIR) / ROOT_NAME


def practice_folder(workspace_id) -> Path:
    """The folder a practice's dictations are stored under (it may not exist): what a disposal's manifest, its deletion
    after the commit and its empty-folder proof name (F2)."""
    return root_path() / _uuid_text(workspace_id, 'practice')


def _open_dir(name, *, dir_fd=None, create=False):
    """A directory fd for ``name`` (inside ``dir_fd`` when given), never through a symbolic link; made 0700 first when
    ``create`` and absent. StoreRefused('link') for a link, ('folder') for anything but a directory."""
    if create:
        try:
            os.mkdir(name, 0o700, dir_fd=dir_fd)
        except FileExistsError:
            pass
    try:
        info = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
    except FileNotFoundError:
        raise StoreRefused('missing') from None
    if stat.S_ISLNK(info.st_mode):
        raise StoreRefused('link')
    if not stat.S_ISDIR(info.st_mode):
        raise StoreRefused('folder')
    try:
        return os.open(name, os.O_RDONLY | os.O_DIRECTORY | _NOFOLLOW, dir_fd=dir_fd)
    except FileNotFoundError:  # removed since it was looked at
        raise StoreRefused('missing') from None
    except OSError as error:
        raise StoreRefused('link' if error.errno in (errno.ELOOP, errno.ENOTDIR) else 'unreadable') from None


def _dictation_dir(workspace_id, dictation_id, *, create=False):
    """The fd of STATE_DIR/dictation/<practice>/<dictation>/, each step opened from the one above without following a
    link (STATE_DIR itself is the install's mount and is followed); made 0700 on the way when ``create``."""
    practice, dictation = _uuid_text(workspace_id, 'practice'), _uuid_text(dictation_id, 'dictation')
    state = Path(settings.STATE_DIR)
    if create:
        state.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        state_fd = os.open(state, os.O_RDONLY | os.O_DIRECTORY)
    except FileNotFoundError:
        raise StoreRefused('missing') from None
    try:
        root_fd = _open_dir(ROOT_NAME, dir_fd=state_fd, create=create)
    finally:
        os.close(state_fd)
    try:
        practice_fd = _open_dir(practice, dir_fd=root_fd, create=create)
    finally:
        os.close(root_fd)
    try:
        return _open_dir(dictation, dir_fd=practice_fd, create=create)
    finally:
        os.close(practice_fd)


def _ids(dictation):
    """(practice id, dictation id) of a Dictation row (or anything with workspace_id and pk)."""
    return getattr(dictation, 'workspace_id', None), getattr(dictation, 'pk', None)


def _checked_name(name, suffixes) -> str:
    if not isinstance(name, str) or not NAME_RE.fullmatch(name) or not name.endswith(tuple(suffixes)):
        raise StoreRefused('name')
    return name


def _aad(kind, dictation_id, name) -> str:
    return f'{kind}:{_uuid_text(dictation_id, "dictation")}/{name}'


def _kind_of(name) -> str:
    return AUDIO_AAD if name.endswith(AUDIO_SUFFIXES) else NOTE_AAD


def _read_bytes(folder_fd, name) -> bytes:
    """Every byte of ``name`` in the folder, opened without following a link (a link there is refused, ELOOP)."""
    try:
        fd = os.open(name, os.O_RDONLY | _NOFOLLOW, dir_fd=folder_fd)
    except FileNotFoundError:
        raise StoreRefused('missing') from None
    except OSError as error:
        raise StoreRefused('link' if error.errno == errno.ELOOP else 'unreadable') from None
    with os.fdopen(fd, 'rb') as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise StoreRefused('folder')
        return handle.read()


def _opened(workspace_id, dictation_id, name, blob) -> bytes:
    """The plaintext of a stored blob, chosen by the blob's own format (V1-D-11): is_sealed, then open_sealed for the
    practice and the record the name is, with the recording's key or the practice's as the format says; otherwise the
    bytes as stored. Never by the FILES_ENCRYPTION switch."""
    practice, dictation = _uuid_text(workspace_id, 'practice'), _uuid_text(dictation_id, 'dictation')
    aad = _aad(_kind_of(name), dictation_id, name)
    try:
        if recording_key.is_sealed(blob):
            return recording_key.open_sealed(practice, dictation, blob, aad)
        return file_crypto.open_sealed(practice, blob, aad) if file_crypto.is_sealed(blob) else blob
    except file_crypto.KeyUnavailable:
        raise StoreRefused('no_key') from None
    except file_crypto.NotAuthentic:
        raise StoreRefused('not_authentic') from None


def _read(dictation, name, sha256, suffixes) -> bytes:
    workspace_id, dictation_id = _ids(dictation)
    name = _checked_name(name, suffixes)
    if not isinstance(sha256, str) or not SHA256_RE.fullmatch(sha256):
        raise StoreRefused('changed')
    folder = _dictation_dir(workspace_id, dictation_id)
    try:
        blob = _read_bytes(folder, name)
    finally:
        os.close(folder)
    data = _opened(workspace_id, dictation_id, name, blob)
    if hashlib.sha256(data).hexdigest() != sha256:
        raise StoreRefused('changed')
    return data


def _store(dictation, suffix, data) -> StoredFile:
    """Write ``data`` once under a new name of ``suffix`` in the dictation's folder: sealed while FILES_ENCRYPTION is
    on, 0600, exclusive create, fsync, then read back by format and checked against the plaintext's sha256. A write or a
    check that fails removes the file before raising, so a failed store leaves nothing behind."""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError('The store writes bytes.')
    data = bytes(data)
    workspace_id, dictation_id = _ids(dictation)
    digest = hashlib.sha256(data).hexdigest()
    name = secrets.token_hex(24) + suffix
    _checked_name(name, (suffix,))
    blob = _sealed(workspace_id, dictation_id, name, data) if file_crypto.enabled() else data
    folder = _dictation_dir(workspace_id, dictation_id, create=True)
    try:
        _write_once(folder, name, blob, digest, lambda stored: _opened(workspace_id, dictation_id, name, stored))
    finally:
        os.close(folder)
    return StoredFile(name=name, sha256=digest, size=len(data))


def _sealed(workspace_id, dictation_id, name, data) -> bytes:
    """``data`` sealed for the record ``name`` is: a recording's file with its own key, a signed note's file with the
    practice's (the module's Sealing)."""
    practice, aad = _uuid_text(workspace_id, 'practice'), _aad(_kind_of(name), dictation_id, name)
    if name.endswith(AUDIO_SUFFIXES):
        return recording_key.seal(practice, _uuid_text(dictation_id, 'dictation'), data, aad)
    return file_crypto.seal(practice, data, aad)


def _write_once(folder_fd, name, blob, digest, opened):
    """Write ``blob`` as ``name`` in the folder - 0600, exclusive create, fsync -, read it back and compare the sha256 of
    what ``opened`` makes of it with ``digest``. A write or a check that fails removes the file it wrote before raising."""
    try:
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW, 0o600, dir_fd=folder_fd)
    except FileExistsError:
        raise StoreRefused('exists') from None
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(blob)
            handle.flush()
            os.fsync(handle.fileno())
        if hashlib.sha256(opened(_read_back(folder_fd, name))).hexdigest() != digest:
            raise StoreRefused('changed')
    except BaseException:
        _unlink(folder_fd, name)
        raise


def _unlink(folder_fd, name) -> None:
    try:
        os.unlink(name, dir_fd=folder_fd)
    except FileNotFoundError:
        pass


def _read_back(folder_fd, name) -> bytes:
    """The stored bytes as the write's read-back check reads them (a seam the tests use to make the check fail)."""
    return _read_bytes(folder_fd, name)


def store_segment(dictation, data: bytes) -> StoredFile:
    """One segment's raw PCM, stored for ``dictation`` (lane A)."""
    return _store(dictation, SEGMENT, data)


def read_segment(dictation, name: str, sha256: str) -> bytes:
    """A segment's PCM, opened by format and checked against ``sha256`` (lane W joins them)."""
    return _read(dictation, name, sha256, (SEGMENT,))


def store_wav(dictation, data: bytes) -> StoredFile:
    """The one WAV the transcription job joins from the segments (lane W)."""
    return _store(dictation, WAV, data)


def read_wav(dictation, name: str, sha256: str) -> bytes:
    """The stored WAV, opened by format and checked against ``sha256`` (lane A's audio parts, lane W's send)."""
    return _read(dictation, name, sha256, (WAV,))


def store_note_file(dictation, fmt: str, data: bytes) -> StoredFile:
    """A signed note's file, ``fmt`` 'pdf' or 'docx' (lane N, inside the signing transaction)."""
    if fmt not in NOTE_SUFFIXES:
        raise StoreRefused('name')
    return _store(dictation, NOTE_SUFFIXES[fmt], data)


def read_note_file(dictation, name: str, sha256: str) -> bytes:
    """A signed note's PDF or Word file as rendered at signing, opened by format (lane A's downloads)."""
    return _read(dictation, name, sha256, tuple(NOTE_SUFFIXES.values()))


def seal_in_place(dictation, name: str, sha256: str, *, write=True) -> bool:
    """Seal one stored file of ``dictation`` that is still plain, as studio.storage.seal_in_place seals an original, with
    the key a new file of its kind is sealed with: True when it was plain, False when it was sealed already. The plain
    file is the one whose own sha256 is the recorded one; any other that does not open to it is refused (StoreRefused) and
    left. With ``write`` False it only answers. The caller holds the locks and has COMMITTED the key (studio.sealing)."""
    workspace_id, dictation_id = _ids(dictation)
    name = _checked_name(name, (SEGMENT, WAV, PDF, DOCX))
    folder = _dictation_dir(workspace_id, dictation_id)
    try:
        data = _read_bytes(folder, name)
        if hashlib.sha256(data).hexdigest() != sha256:
            if hashlib.sha256(_opened(workspace_id, dictation_id, name, data)).hexdigest() != sha256:
                raise StoreRefused('changed')
            return False
        if write:
            copy, blob = sealing_copy(name), _sealed(workspace_id, dictation_id, name, data)
            _unlink(folder, copy)  # left by a run that died: the file itself still stands
            _write_once(folder, copy, blob, sha256, lambda stored: _opened(workspace_id, dictation_id, name, stored))
            try:
                os.replace(copy, name, src_dir_fd=folder, dst_dir_fd=folder)
            except BaseException:
                _unlink(folder, copy)
                raise
            os.fsync(folder)
    finally:
        os.close(folder)
    return True


def remove_file(dictation, name: str) -> bool:
    """Unlink one stored file of ``dictation`` (never through a link); True when it was there, False when not."""
    workspace_id, dictation_id = _ids(dictation)
    name = _checked_name(name, (SEGMENT, WAV, PDF, DOCX))
    try:
        folder = _dictation_dir(workspace_id, dictation_id)
    except StoreRefused as refused:
        if refused.reason == 'missing':
            return False
        raise
    try:
        os.unlink(name, dir_fd=folder)
    except FileNotFoundError:
        return False
    finally:
        os.close(folder)
    return True


def _remove(workspace_id, dictation_id, suffixes, *, whole) -> int:
    """Unlink every entry of the dictation's folder named by the pattern with one of ``suffixes`` (a link is unlinked,
    never followed); with ``whole``, any other file or link too, then the folder, then the practice's folder when it is
    left empty. A sub-folder refuses (StoreRefused('folder')) and nothing more is removed. The count of entries
    unlinked; 0 when the folder is not there."""
    try:
        folder = _dictation_dir(workspace_id, dictation_id)
    except StoreRefused as refused:
        if refused.reason == 'missing':
            return 0
        raise
    removed = 0
    try:
        for entry in sorted(os.listdir(folder)):
            try:
                info = os.stat(entry, dir_fd=folder, follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    raise StoreRefused('folder')
                ours = bool(NAME_RE.fullmatch(entry)) and entry.endswith(tuple(suffixes))
                if ours or whole:
                    os.unlink(entry, dir_fd=folder)
                    removed += 1
            except FileNotFoundError:  # the worker took it away meanwhile, a piece whose sound it has joined
                continue
    finally:
        os.close(folder)
    if whole:
        practice = practice_folder(workspace_id)
        _rmdir_inside(practice, _uuid_text(dictation_id, 'dictation'))
        try:
            os.rmdir(practice)  # only when empty: another dictation's folder keeps it
        except OSError:
            pass
    return removed


def _rmdir_inside(parent: Path, name):
    """Remove the (empty) folder ``name`` in ``parent``, never through a link. One that another process removes at the
    same moment is gone, as it was to be."""
    try:
        info = os.stat(parent / name, follow_symlinks=False)
        if stat.S_ISLNK(info.st_mode):
            raise StoreRefused('link')
        os.rmdir(parent / name)
    except FileNotFoundError:
        return


def remove_audio(workspace_id, dictation_id) -> int:
    """Unlink the dictation's segments and WAV, keeping its note files (the audio sweep, DICTATION_AUDIO_KEEP_DAYS
    after signing). The count unlinked."""
    return _remove(workspace_id, dictation_id, AUDIO_SUFFIXES, whole=False)


def remove_dictation(workspace_id, dictation_id) -> int:
    """Unlink every file of the dictation and its folder (Discard, the unsigned sweep, the disposal). The count of
    files unlinked."""
    return _remove(workspace_id, dictation_id, (SEGMENT, WAV, PDF, DOCX), whole=True)


@dataclass(frozen=True)
class Entry:
    """One entry under the store's root, as the orphan sweep and a disposal's manifest read it: the practice's and the
    dictation's folder names (None above that level), the entry's name and kind ('file', 'link', 'folder', 'other'),
    its size and its last change time (st_mtime, seconds since the epoch)."""
    practice: str | None
    dictation: str | None
    name: str
    kind: str
    size: int
    mtime: float
    path: Path


def _kind(mode) -> str:
    if stat.S_ISLNK(mode):
        return 'link'
    if stat.S_ISREG(mode):
        return 'file'
    if stat.S_ISDIR(mode):
        return 'folder'
    return 'other'


def _listed(folder, names=None):
    """(name, path, its own stat, a link never followed) of every entry of ``folder``, or of ``names`` in it, in order.
    What another process takes away meanwhile is passed over, the folder itself too."""
    try:
        names = names or sorted(os.listdir(folder))
    except FileNotFoundError:
        return
    for name in names:
        try:
            info = os.stat(folder / name, follow_symlinks=False)
        except FileNotFoundError:
            continue
        yield name, folder / name, info


def stored_entries(workspace_id=None):
    """Every entry under the root (or under one practice's folder), never following a link: a practice folder's and a
    dictation folder's own entries, and each file in a dictation's folder. An entry that is not a folder where a folder
    belongs (a file or a link at the practice or dictation level) is reported with its kind, never entered."""
    only = None if workspace_id is None else [_uuid_text(workspace_id, 'practice')]
    for practice, path, info in _listed(root_path(), only):
        if not stat.S_ISDIR(info.st_mode):
            yield Entry(None, None, practice, _kind(info.st_mode), info.st_size, info.st_mtime, path)
            continue
        for dictation, folder, info in _listed(path):
            if not stat.S_ISDIR(info.st_mode):
                yield Entry(practice, None, dictation, _kind(info.st_mode), info.st_size, info.st_mtime, folder)
                continue
            for name, file, info in _listed(folder):
                yield Entry(practice, dictation, name, _kind(info.st_mode), info.st_size, info.st_mtime, file)
