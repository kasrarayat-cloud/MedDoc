"""Immutable original-file store.

Each upload is written exactly once under ``ORIGINALS_DIR/<workspace>/`` with
a random name, mode 0600, exclusive create (never overwrites), and its sha256
is verified by reading the stored bytes back. Reads verify the hash again, so
a modified original is detected rather than served.

A read takes only a name of the exact shape store_original writes (STORAGE_NAME_RE), never through a symbolic link and
never outside its folder; a reader acting for one practice reads only that practice's own files (own_path, the one test
every such reader and the disposal apply; release 1). What that protects against: a crafted or corrupted ROW naming
another practice's file, and symbolic links. What it does not: a hard link, or a copy, made by someone who can write to
the store - a residual, recorded (refutation round 3). No link-count check is made, deliberately: a hard-link snapshot
backup on the same filesystem would then refuse every read, and whoever can write to the store can copy the bytes
anyway.

A file whose write or read-back check fails is removed at once (release 1, D3): a failed store never leaves a file that
no row names. The deletion helpers below are the store's only other way to remove a file, and every caller is one of
release 1's ruled clean-ups: a practice's disposal (studio.disposal, D1), an upload whose transaction failed
(studio.intake, D3) and the orphan sweep (studio.maintenance, D3). Every path they take is resolved inside the store, so
nothing outside ORIGINALS_DIR is ever touched.

Sealing (F1; studio.file_crypto). While FILES_ENCRYPTION is on, store_original writes the bytes sealed with the
practice's own key, for the record 'original:<storage name>'; while it is off it writes them plain, as it always did. A
read never asks the switch: the file's own bytes decide, the recorded sha256 first - bytes that match it are the file as
it was uploaded, whatever they begin with -, then the sealed format, opened and its plaintext's sha256 compared. So
plain and sealed files stand side by side, and each reads with the switch on or off. The sha256 and the size a row
records, and the upload limit, are always the plaintext's; what a disposal lists (file_digest) is the file as it lies on
the disk. A key that cannot be had is StoreKeyUnavailable, an OSError: nothing is stored, or the file cannot be read now -
never that it was changed. seal_in_place seals a file stored before (studio.sealing calls it).
"""
import hashlib
import os
import re
import secrets
import stat
import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError

from . import file_crypto
from .fable import formats

# Release 4.6 (R46-F): beside a PDF, a Word file (.docx) and a text file, the common formats studio.fable.formats
# names - an old Word (.doc), RTF or OpenDocument text (.odt) file, and photos and scans (.jpg/.jpeg, .png, .heic/.heif,
# .tif/.tiff, .webp) - each made into a PDF before it is coded (studio.fable.document), its original stored as uploaded
ALLOWED_SUFFIXES = {'.pdf': 'application/pdf',
                    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                    '.txt': 'text/plain',
                    **{suffix: media_type for suffix, (_format, media_type) in formats.SUFFIXES.items()}}
# What each media type is read as (release 4.6): the word-processing files, which download as the PDF the coding review
# read and only by name as themselves (studio.customer: they can hold links and embedded content), and the pictures;
# both are made into a PDF the round keeps as its view (CONVERTED_TYPES)
WORD_TYPES = (ALLOWED_SUFFIXES['.docx'],) + formats.OFFICE_TYPES
PICTURE_TYPES = formats.PICTURE_TYPES
CONVERTED_TYPES = WORD_TYPES + PICTURE_TYPES
UPLOAD_TEXT = ('Upload a PDF, Word (DOCX or DOC), RTF, ODT or TXT file, or a photo or scan (JPG, PNG, HEIC, TIFF or '
               'WebP).')
# The suffixes a stored name carries: release 4.5's own (its ALLOWED_SUFFIXES), so every name this release stores is one
# release 4.5's STORAGE_NAME_RE takes - after a switch-back its every reader, a disposal's own_file and the weekly check
# read, and destroy, each file this release stored (the security lens's R46-SEC-1). An original of any other accepted
# format is stored under the bare name, with no suffix: what a stored file is comes from its row (SourceFile.media_type
# and original_name, a converted view's from its round), never from its stored name, which nothing reads for that.
STORED_SUFFIXES = ('.pdf', '.docx', '.txt')
READ_CHUNK = 1024 * 1024


class OriginalCorrupted(Exception):
    pass


class StoreKeyUnavailable(OSError):
    """A stored file can be neither sealed nor opened now, for want of its key (studio.file_crypto.KeyUnavailable): no
    key-encryption key or another one, or the practice's own key missing or destroyed. An OSError, as a disk that does
    not answer is: whoever says "try again" for that says it for this, and nobody says the file was changed."""


class StoreRefused(Exception):
    """A storage name or folder entry the deletion helpers will not act on: outside the store, or not a stored file."""


def _root() -> Path:
    root = Path(settings.ORIGINALS_DIR)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    return root


def media_type_for(filename: str, data: bytes) -> str:
    """Accept only the formats ALLOWED_SUFFIXES names, by extension AND content signature: a PDF, DOCX or TXT by its
    first 8 bytes, exactly as before release 4.6; every other format by its own bytes (release 4.6, R46-F:
    studio.fable.formats.agrees - a magic number, and for .doc and .odt a structure at a fixed place). A file whose
    bytes and suffix disagree is refused with a plain sentence, never guessed from either."""
    suffix = Path(filename or '').suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise ValidationError(UPLOAD_TEXT)
    head = data[:8]
    if suffix == '.pdf' and not head.startswith(b'%PDF-'):
        raise ValidationError('The file is named .pdf but is not a PDF document.')
    if suffix == '.docx' and not head.startswith(b'PK\x03\x04'):
        raise ValidationError('The file is named .docx but is not a Word (DOCX) document.')
    if suffix == '.txt' and b'\x00' in head:
        raise ValidationError('The file is named .txt but contains binary data.')
    if suffix in formats.SUFFIXES:
        fmt = formats.SUFFIXES[suffix][0]
        if not formats.agrees(fmt, data):
            raise ValidationError(f'The file is named {suffix} but is not {formats.NOUNS[fmt]}.')
    return ALLOWED_SUFFIXES[suffix]


def _record(path: Path) -> tuple:
    """(the practice's id, the record) a stored file is sealed for: 'original:' and its storage name, read from its path
    (<store>/<practice>/<name>), so a sealed file put under another name, or in another practice's folder, does not
    open."""
    return path.parent.name, f'original:{path.parent.name}/{path.name}'


def seal_record(workspace_id, record, data) -> bytes:
    """``data`` sealed for the practice's ``record`` (a stored file's, or a report's: studio.exports);
    StoreKeyUnavailable without a key."""
    try:
        return file_crypto.seal(workspace_id, data, record)
    except file_crypto.KeyUnavailable as exc:
        raise StoreKeyUnavailable(str(exc)) from None


def open_record(workspace_id, record, blob) -> bytes:
    """What ``blob`` holds, opened as the practice's ``record``: StoreKeyUnavailable without its key, OriginalCorrupted
    for bytes that were changed or sealed for another record."""
    try:
        return file_crypto.open_sealed(workspace_id, blob, record)
    except file_crypto.KeyUnavailable as exc:
        raise StoreKeyUnavailable(str(exc)) from None
    except file_crypto.NotAuthentic:
        raise OriginalCorrupted('What is stored does not open: it was changed, or sealed for another record.') from None


def is_sealed(stored, sha256) -> bool:
    """Whether bytes as stored are a sealed file or report: in the sealed format, and not themselves the recorded bytes -
    an uploaded text file may begin as a sealed one does. Told without a key."""
    return file_crypto.is_sealed(stored) and hashlib.sha256(stored).hexdigest() != sha256


def _read_back(path: Path) -> bytes:
    """The stored bytes as the read-back check reads them (a seam the tests use to make the check fail)."""
    return path.read_bytes()


def _write_once(at: Path, blob: bytes, digest: str, *, sealed_for: Path | None):
    """Write ``blob`` at ``at`` - 0600, exclusive create, fsync -, read it back and compare its sha256 with ``digest``;
    a sealed one (``sealed_for``: the stored file it is sealed for) is opened first, so the plaintext is what is
    compared. A write or a check that fails removes the file it wrote before raising (D3)."""
    fd = os.open(at, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(blob)
            handle.flush()
            os.fsync(handle.fileno())
        stored = _read_back(at)
        if sealed_for is not None:
            stored = open_record(*_record(sealed_for), stored)
        if hashlib.sha256(stored).hexdigest() != digest:
            raise OriginalCorrupted('Stored original does not match the uploaded bytes.')
    except BaseException:
        at.unlink(missing_ok=True)
        raise


def store_original(workspace_id, data: bytes, filename: str):
    """Write ``data`` once; return (storage_name, sha256, size). A write or a read-back check that fails removes the
    file it wrote before raising (D3), so a failed store leaves nothing behind. The name carries ``filename``'s suffix
    only when it is one of STORED_SUFFIXES (release 4.6: any other is stored under the bare name - R46-SEC-1). While
    files are sealed, ``data`` is sealed before anything is written, so a key that fails (StoreKeyUnavailable) leaves no
    file; a practice's first seal makes its key in the caller's transaction, which names the file, so neither stands
    without the other."""
    if len(data) == 0:
        raise ValidationError('The file is empty.')
    if len(data) > settings.MAX_UPLOAD_BYTES:
        raise ValidationError(f'The file is larger than {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB.')
    suffix = Path(filename or '').suffix.lower()
    suffix = suffix if suffix in STORED_SUFFIXES else ''
    digest = hashlib.sha256(data).hexdigest()
    folder = _root() / str(workspace_id)
    name = f'{secrets.token_hex(24)}{suffix}'
    path = folder / name
    sealing = file_crypto.enabled()
    blob = seal_record(*_record(path), data) if sealing else data
    folder.mkdir(mode=0o700, exist_ok=True)
    _write_once(path, blob, digest, sealed_for=path if sealing else None)
    return f'{workspace_id}/{name}', digest, len(data)


# The exact shape of a name store_original writes: '<the practice's id>/<48 lowercase hex characters><suffix>', the
# suffix one of STORED_SUFFIXES (intake checks an upload's; a converted PDF's is '.pdf') or none - release 4.5's
# pattern, character for character (release 4.6, R46-SEC-1: tests/test_r46_formats.py holds them equal). So one
# separator, and no '.', '..' or empty segment, no backslash and no capital letter.
STORAGE_NAME_RE = re.compile(r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})/([0-9a-f]{48}(?:'
                             + '|'.join(re.escape(suffix) for suffix in sorted(STORED_SUFFIXES)) + r')?)')


def _named(storage_name):
    """The match of ``storage_name`` against STORAGE_NAME_RE (practice id, file name); StoreRefused for any other name."""
    match = STORAGE_NAME_RE.fullmatch(storage_name) if isinstance(storage_name, str) else None
    if match is None:
        raise StoreRefused('not a name the store writes')
    return match


def _checked_path(match) -> Path:
    """The path of a matched name: neither its folder nor the file a symbolic link (lstat), the folder directly in the
    store, and the file's resolved path inside the folder's resolved path; StoreRefused otherwise. A path that does not
    exist passes (reading it then fails as a missing file). A hard link is a regular file to these checks: it passes
    (the module docstring says why, and what that leaves)."""
    root = root_path()
    folder = root / match.group(1)
    path = folder / match.group(2)
    for part in (folder, path):
        try:
            mode = os.lstat(part).st_mode
        except FileNotFoundError:
            break  # nothing exists below a part that does not
        if stat.S_ISLNK(mode):
            raise StoreRefused('a symbolic link')
    own = folder.resolve()
    if own.parent != root or not path.resolve().is_relative_to(own):
        raise StoreRefused('outside its folder')
    return path


def own_path(workspace_id, storage_name) -> Path:
    """The path of ``storage_name`` when it is one of practice ``workspace_id``'s own stored files: the one test every
    reader and destroyer acting for one practice applies (release 1; refutation finding 6 and round 2's first): a name of
    the exact shape store_original writes (STORAGE_NAME_RE) whose folder is this practice's id, then _checked_path - no
    symbolic link, and the resolved path inside the practice's own resolved folder. StoreRefused otherwise, before
    anything of another practice is touched; OSError when the folder cannot be looked at. A row of one practice that
    names any other file is a corrupted or crafted row: nothing outside the practice's folder is reached through it. It
    protects against such a row and against symbolic links - not against a hard link or a copy put in the folder by
    someone who can write to the store (the module docstring: a residual)."""
    try:
        practice = str(uuid.UUID(str(workspace_id)))
    except (TypeError, ValueError, AttributeError):
        raise StoreRefused('not a practice id') from None
    match = _named(storage_name)
    if match.group(1) != practice:
        raise StoreRefused('not a file of this practice')
    return _checked_path(match)


def in_practice_folder(workspace_id, storage_name) -> bool:
    """Whether ``storage_name`` is one of practice ``workspace_id``'s own stored files (own_path); False too when that
    cannot be told (an OSError): a name that cannot be checked is never taken for the practice's own."""
    try:
        own_path(workspace_id, storage_name)
    except (StoreRefused, OSError):
        return False
    return True


def _read_bytes(path: Path, size=-1) -> bytes:
    """Every byte of the stored file at ``path``, or its first ``size``, opened through its folder without following a
    symbolic link at either step (one put there after the checks is refused, ELOOP). The store's one read of a stored
    file: the tests count it."""
    nofollow = getattr(os, 'O_NOFOLLOW', 0)
    folder = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | nofollow)
    try:
        fd = os.open(path.name, os.O_RDONLY | nofollow, dir_fd=folder)
    finally:
        os.close(folder)
    with os.fdopen(fd, 'rb') as handle:
        return handle.read(size)


def _as_recorded(path: Path, sha256) -> tuple:
    """(the bytes of the stored file at ``path`` as they were uploaded, whether the file is sealed): the bytes as stored, or
    what a sealed file (is_sealed) holds, their sha256 the recorded one; OriginalCorrupted for anything else,
    StoreKeyUnavailable for a sealed file with no key."""
    data = _read_bytes(path)
    sealed = is_sealed(data, sha256)
    if sealed:
        data = open_record(*_record(path), data)
    if hashlib.sha256(data).hexdigest() != sha256:
        raise OriginalCorrupted('Stored original no longer matches its recorded sha256.')
    return data, sealed


def _verified(path: Path, sha256) -> bytes:
    return _as_recorded(path, sha256)[0]


def read_original(source_file) -> bytes:
    """The bytes of a stored file - a SourceFile, or anything with ``storage_name`` and ``sha256`` - checked against its
    sha256, a sealed file opened first (_as_recorded). OriginalCorrupted, before any byte is read, for a name that is not
    one the store writes or leads through a symbolic link or out of its folder (_checked_path), and when the bytes no
    longer match or do not open; OSError when the file is missing or cannot be read, and StoreKeyUnavailable, one, when
    its key cannot be had. It reads any practice's file: a reader acting for one practice uses read_own_original."""
    try:
        path = _checked_path(_named(source_file.storage_name))
    except StoreRefused:
        raise OriginalCorrupted('Original path escapes the original store.') from None
    return _verified(path, source_file.sha256)


def read_own_original(workspace_id, source_file) -> bytes:
    """read_original for a reader acting for one practice: OriginalCorrupted, before any byte is read, unless
    ``source_file``'s storage name is one of the practice's own stored files (own_path)."""
    try:
        path = own_path(workspace_id, getattr(source_file, 'storage_name', None))
    except StoreRefused:
        raise OriginalCorrupted('A stored file lies outside its practice\'s folder.') from None
    return _verified(path, source_file.sha256)


# --- a file stored before files were sealed (studio.sealing) ------------------------------------------------------------

SEALING_SUFFIX = '.sealing'


def lies_sealed(source_file) -> bool:
    """Whether a stored file lies sealed on the disk (is_sealed), told without a key, and by its first bytes unless they
    are a sealed one's; False for one that is not there. An OSError, the file being there and unreadable, is raised:
    nobody can say."""
    try:
        os.stat(settings.ORIGINALS_DIR)  # no store, so none of its files: asking never makes one
        path = _checked_path(_named(source_file.storage_name))
        return (file_crypto.is_sealed(_read_bytes(path, file_crypto.HEADER_BYTES + file_crypto.TAG_BYTES))
                and is_sealed(_read_bytes(path), source_file.sha256))
    except (StoreRefused, FileNotFoundError):
        return False


def sealing_copy(storage_name) -> str:
    """The name of the copy seal_in_place writes beside the stored file ``storage_name`` until it takes the file's place.
    No row names it and no read takes it (STORAGE_NAME_RE). One that a run which died left is removed by the next run,
    by the orphan sweep once it is an hour old, and with its file by a disposal."""
    return f'{storage_name}{SEALING_SUFFIX}'


def sealing_copy_of(storage_name):
    """The name of the stored file a sealing_copy name belongs to; any other name as it is."""
    return storage_name.removesuffix(SEALING_SUFFIX) if isinstance(storage_name, str) else storage_name


def seal_in_place(workspace_id, source_file, *, write=True) -> bool:
    """Seal one of the practice's own stored files that is still plain: True when it was, False for one sealed already.
    Whatever read_own_original refuses is refused here, and the file left as it is. The sealed copy is written beside it,
    read back, opened and its plaintext compared with the recorded sha256; only then does it take the file's name, in
    one rename, and the folder is synced. So the name holds the old file or the new one at every moment, and both read.
    With ``write`` False it only answers. The caller holds the locks, and has COMMITTED the practice's key
    (studio.sealing.make_key): a key that rolled back, or died with its transaction, after the rename would leave a file
    that nothing opens."""
    try:
        path = own_path(workspace_id, getattr(source_file, 'storage_name', None))
    except StoreRefused:
        raise OriginalCorrupted('A stored file lies outside its practice\'s folder.') from None
    data, sealed = _as_recorded(path, source_file.sha256)
    if sealed or not write:
        return not sealed
    copy, blob = path.with_name(sealing_copy(path.name)), seal_record(*_record(path), data)
    copy.unlink(missing_ok=True)  # left by a run that died: the file itself still stands
    _write_once(copy, blob, source_file.sha256, sealed_for=path)
    try:
        os.replace(copy, path)
    except BaseException:
        copy.unlink(missing_ok=True)
        raise
    sync_folder(path.parent)
    return True


# --- release 1: finding and removing stored files (D1 disposal, D3 clean-up) ------------------------------------------

def root_path() -> Path:
    """The store's root (ORIGINALS_DIR), resolved."""
    return _root().resolve()


def stored_path(storage_name) -> Path:
    """The path of ``storage_name`` ('<workspace>/<name>'), resolved inside the store and never followed through a
    symbolic link; StoreRefused for a name that is not of that form or leaves the store."""
    if not isinstance(storage_name, str) or not storage_name or '\x00' in storage_name:
        raise StoreRefused('not a storage name')
    parts = storage_name.split('/')
    if len(parts) != 2 or any(part in ('', '.', '..') for part in parts) or not _is_uuid(parts[0]):
        raise StoreRefused('a storage name is <workspace>/<file>')
    root = root_path()
    folder = root / parts[0]
    if folder.is_symlink() or (folder.exists() and folder.resolve().parent != root):
        raise StoreRefused('the folder leaves the store')
    return folder / parts[1]


def _is_uuid(text) -> bool:
    try:
        return str(uuid.UUID(text)) == text
    except (TypeError, ValueError, AttributeError):
        return False


def workspace_folder(workspace_id) -> Path:
    """The folder a practice's files are stored in (it may not exist)."""
    return root_path() / str(uuid.UUID(str(workspace_id)))


def file_digest(path: Path):
    """(size, sha256) of the regular file at ``path``, read in chunks; OSError when it cannot be read."""
    digest, size = hashlib.sha256(), 0
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
    with os.fdopen(fd, 'rb') as handle:
        for chunk in iter(lambda: handle.read(READ_CHUNK), b''):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


FILE, FOLDER, OTHER = 'file', 'folder', 'other'


def _kind(entry) -> str:
    if entry.is_symlink():
        return OTHER
    if entry.is_file(follow_symlinks=False):
        return FILE
    if entry.is_dir(follow_symlinks=False):
        return FOLDER
    return OTHER


def folder_entries(folder: Path):
    """Every entry directly in ``folder``: (name, FILE | FOLDER | OTHER), sorted by name. A symbolic link is OTHER
    whatever it points at, and so is anything that is neither a regular file nor a real folder: such an entry is never
    acted on. [] when the folder does not exist."""
    try:
        with os.scandir(folder) as found:
            entries = [(entry.name, _kind(entry)) for entry in found]
    except FileNotFoundError:
        return []
    return sorted(entries)


def delete_stored(storage_name) -> bool:
    """Remove the stored file ``storage_name``: True when a file was removed, False when none was there. A name outside
    the store, or an entry that is not a regular file, is refused (StoreRefused) and left as it is."""
    path = stored_path(storage_name)
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            raise StoreRefused('not a stored file')
        os.unlink(path)
    except FileNotFoundError:
        return False
    return True


def sync_folder(folder: Path) -> None:
    """fsync ``folder`` itself, so the removal of its entries is on the disk (a folder that is gone is skipped)."""
    try:
        fd = os.open(folder, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
    except FileNotFoundError:
        return
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def remove_empty_folder(folder: Path) -> bool:
    """Remove a practice's folder once nothing is left in it, then sync the store's root: True when it was removed.
    A folder that still holds anything stays (OSError is never swallowed for that case)."""
    try:
        folder.rmdir()
    except FileNotFoundError:
        return False
    sync_folder(folder.parent)
    return True
