"""What was stored before files were sealed, sealed now (F1): the act behind `manage.py seal_stored_files`.

While FILES_ENCRYPTION is on every file and report is sealed as it is stored (studio.storage, studio.exports,
dictation.audio_store). What was stored before stays plain, and is read so, until this act seals it: a practice's
originals and converted PDFs, its reports in the database (those of the engine before the Fable build too, which
nothing reads any more), and its dictations' segments, recordings and signed files.

    run(write=False, workspace_id=None, limit=None, by='')   the act: one practice or all; it counts, and with
                                                             ``write`` seals
    unopened_keys()                                          the practices whose file key this site's key does not open
    sealed_now()                                             whether an original or a report stands sealed, told without
                                                             a key (the installer asks both before it starts a pair)
    key_is_lost(practice, dictation=None)                    whether a first key would be a second one (asked before one
                                                             is made: studio.file_crypto, dictation.recording_key)

One file at a time, so a run can be stopped anywhere, or killed, and run again:
1. the key the file is sealed with, the practice's or a recording's own, is made, and COMMITTED, before anything is
   sealed with it (make_key): a key that went with its transaction after a file had taken its sealed bytes would leave a
   file that nothing opens;
2. in a transaction of its own, under the lock every deletion takes (legal_hold.deleting: a file's old bytes are removed)
   and the lock of the row the file belongs to - its document, its dictation, the report itself -, the row that names the
   file is read again: one deleted since is passed over, and nothing of a practice under a legal hold is touched, only
   counted;
3. its store seals it in place (seal_in_place of storage, exports and audio_store): the old bytes are checked against the
   recorded sha256 first, and stay until the sealed ones, read back and opened, are the same file.
So a file is the old one or the new one at every moment, and both read. A killed run leaves at most one more file, the
copy it was writing (storage.sealing_copy), which the next run, the orphan sweep or a disposal removes. A segment the
worker is unlinking at that very moment can come back sealed, named by no row: the orphan sweep removes it too.

A file whose bytes are not the recorded ones, one that is missing, one that lies sealed and that no key opens, and one
that cannot be read or sealed now is left exactly as it is, counted, and named by the id of its row. Nothing runs
while files are not being sealed, without the key-encryption key, or with one that opens none of the keys the
practices already have: that is another site's key, and every key made under it would be one more that the right one
does not open. One that opens any of them is the right one: a row it does not open is damaged, and that practice is
left out whole and named.

What the act cannot reach: a file's old bytes in the disk's freed blocks, a report's in the database's freed pages (a
VACUUM follows every finished run that finds one sealed, now or by a run before it: one that was stopped had none) and
its log, and whatever a backup or a snapshot made before still holds. A database restored from a backup older than the
keys made here does not open what they sealed (ops/INSTALL.md).
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from types import SimpleNamespace

from django.db import transaction
from django.db.models import BinaryField, F
from django.db.models.functions import Substr

from dictation import audio_store, recording_key
from dictation import models as dm

from . import disposal, exports, file_crypto, legal_hold, security_events, storage
from .models import CodingRound, Encounter, ExportArtifact, FileKey, ReportArtifact, SourceFile, Workspace

EVENT = 'storage.files_sealed'
PLAIN, SEALED, ALREADY, HELD, GONE = 'plain', 'sealed', 'already', 'held', 'gone'
CHANGED, MISSING, NO_KEY, FAILED = 'changed', 'missing', 'no_key', 'failed'
PROBLEMS = (CHANGED, MISSING, NO_KEY, FAILED)
REFUSALS = (file_crypto.FileCryptoError, storage.OriginalCorrupted, audio_store.StoreRefused, OSError)  # a store's own


class NotNow(Exception):
    """The act does not run now (see the module); nothing was changed."""


@dataclass(frozen=True)
class Kind:
    """One kind of stored file: ``rows(practice)`` the rows that name one now; ``lock`` the model of the row the file
    belongs to, and ``lock_id`` the path to its id; ``seal(practice, row, write)`` its store's seal_in_place."""
    name: str
    rows: Callable
    lock: type
    lock_id: str
    seal: Callable
    recording: bool = False  # sealed with the recording's own key (dictation.recording_key)


KINDS = (
    Kind('original', lambda practice: SourceFile.objects.filter(encounter__workspace_id=practice).order_by('pk'),
         Encounter, 'encounter_id', storage.seal_in_place),
    Kind('converted',  # several rounds can name one converted PDF: each file once
         lambda practice: CodingRound.objects.filter(encounter__workspace_id=practice, view_pdf_storage_name__gt='')
         .order_by('view_pdf_storage_name', 'pk').distinct('view_pdf_storage_name'),
         Encounter, 'encounter_id', lambda practice, row, *, write: storage.seal_in_place(
             practice, SimpleNamespace(storage_name=row.view_pdf_storage_name, sha256=row.view_pdf_sha256), write=write)),
    Kind('report', lambda practice: ExportArtifact.objects.filter(encounter__workspace_id=practice).order_by('pk'),
         ExportArtifact, 'pk', exports.seal_in_place),
    Kind('report', lambda practice: ReportArtifact.objects.filter(encounter__workspace_id=practice).order_by('pk'),
         ReportArtifact, 'pk', exports.seal_in_place),
    Kind('segment', lambda practice: dm.AudioSegment.objects.filter(
        dictation__workspace_id=practice, removed_at__isnull=True).select_related('dictation').order_by('pk'),
         dm.Dictation, 'dictation_id', lambda practice, row, *, write: audio_store.seal_in_place(
             row.dictation, row.stored_name, row.sha256, write=write), recording=True),
    Kind('recording', lambda practice: dm.Dictation.objects.filter(workspace_id=practice, wav_name__gt='').order_by('pk'),
         dm.Dictation, 'pk', lambda practice, row, *, write: audio_store.seal_in_place(
             row, row.wav_name, row.wav_sha256, write=write), recording=True),
    Kind('note', lambda practice: dm.NoteFile.objects.filter(
        signature__dictation__workspace_id=practice).select_related('signature__dictation').order_by('pk'),
         dm.Dictation, 'signature__dictation_id', lambda practice, row, *, write: audio_store.seal_in_place(
             row.signature.dictation, row.stored_name, row.sha256, write=write)),
)


@dataclass
class Run:
    """What a run found and did: ``counts`` {(kind, outcome): files}, ``problems`` [(outcome, kind, row id)], ``more``
    when it ended - at its limit, or where it was stopped - with files still to look at, and ``damaged`` the ids of the
    practices whose file key is damaged (see the module), also of one this run was not for."""
    counts: Counter = field(default_factory=Counter)
    problems: list = field(default_factory=list)
    more: bool = False
    damaged: list = field(default_factory=list)

    def add(self, kind, outcome, pk):
        self.counts[kind, outcome] += 1
        if outcome in PROBLEMS:
            self.problems.append((outcome, kind, str(pk)))

    def of(self, outcome) -> int:
        return sum(count for (_, found), count in self.counts.items() if found == outcome)


def make_key(kind, practice, pk, lock_id, keyed) -> str:
    """The key the file is sealed with, made if there is none, and COMMITTED here (see the module: 1): a recording's own,
    or the practice's. '' once it stands, or which of PROBLEMS it was refused with. Asked once a run for each (``keyed``
    holds the answers), since a refusal has read the practice's files from the first on (key_is_lost). Only while a row
    names the file, read under its lock: a practice destroyed since its files were listed, or a recording deleted since,
    is given no new key."""
    owner = lock_id if kind.recording else practice
    if owner not in keyed:
        problem = ''
        with transaction.atomic(durable=True):
            if _named_now(kind, practice, pk, lock_id) is None:
                return ''
            try:
                if kind.recording:
                    recording_key.seal(practice, lock_id, b'', 'key')
                else:
                    storage.seal_record(practice, 'key', b'')
            except REFUSALS as exc:
                problem = _problem(exc)
        keyed[owner] = problem
    return keyed[owner]


def _named_now(kind, practice, pk, lock_id):
    """The row that names the file, read again under the lock of the row the file belongs to; None when it names none
    now."""
    if not list(kind.lock.objects.select_for_update(no_key=True).filter(pk=lock_id).values_list('pk', flat=True)):
        return None
    return kind.rows(practice).filter(pk=pk).first()


def _step(kind, practice, pk, lock_id, write, keyed, held=False) -> str:
    """One file (see the module): what stands of it, or what the act did. ``held``: a legal hold stood on its practice
    when the run came to it."""
    try:
        problem = make_key(kind, practice, pk, lock_id, keyed) if write and not held else ''
        with legal_hold.deleting():
            row = _named_now(kind, practice, pk, lock_id)
            if row is None:
                return GONE
            if problem:
                return problem
            held = held or legal_hold.is_held(practice)
            plain = kind.seal(practice, row, write=write and not held)
    except REFUSALS as exc:
        return _problem(exc)
    return ALREADY if not plain else HELD if held else SEALED if write else PLAIN


def _problem(exc) -> str:
    """Which of PROBLEMS a store's refusal is: no file there; no key for it, gone or damaged; one that cannot be read or
    written now; or bytes that are not the recorded ones."""
    reason = getattr(exc, 'reason', '')
    if isinstance(exc, FileNotFoundError) or reason == 'missing':
        return MISSING
    if isinstance(exc, (file_crypto.KeyUnavailable, storage.StoreKeyUnavailable)) or reason == 'no_key':
        return NO_KEY
    if isinstance(exc, (OSError, file_crypto.FileCryptoError)) or reason == 'unreadable':
        return FAILED
    return CHANGED


def unopened_keys() -> list:
    """The ids of the practices whose file key stands and does not open with this site's key-encryption key."""
    unopened = []
    for workspace_id in FileKey.objects.filter(destroyed_at__isnull=True).order_by('pk').values_list('workspace_id',
                                                                                                    flat=True):
        try:
            storage.seal_record(workspace_id, 'key', b'')
        except storage.StoreKeyUnavailable:
            unopened.append(str(workspace_id))
    return unopened


def _check_it_runs() -> list:
    """NotNow, or the ids of the practices whose file key is damaged (see the module)."""
    if not file_crypto.enabled():
        raise NotNow('Stored files are not sealed on this site (FILES_ENCRYPTION is off).')
    try:
        file_crypto.key_encryption_key()
    except file_crypto.KeyUnavailable as exc:
        raise NotNow(f'There is no usable key: {exc}') from None
    unopened = unopened_keys()
    if unopened and len(unopened) == FileKey.objects.filter(destroyed_at__isnull=True).count():
        raise NotNow(f'The key-encryption key opens none of the file keys of {len(unopened)} practice(s): it is not '
                     'the key their files were sealed with, or their rows in studio_filekey are damaged: '
                     f'{", ".join(unopened)}. Put the right one back; if it is the right one, put those rows back '
                     'from a database backup.')
    return unopened


def run(*, write=False, workspace_id=None, limit=None, by='') -> Run:
    """The act on one practice, or on every one (see the module). It seals nothing unless ``write``, and at most ``limit``
    files. A run that writes ends with one SecurityEvent, also when it is stopped: its counts, the ids of the problems
    and of the damaged practices, and who ran it (``by``). One whose process is killed outright leaves none."""
    done, keyed, at_limit = Run(more=True, damaged=_check_it_runs()), {}, False
    practices = [workspace_id] if workspace_id is not None else list(
        Workspace.objects.order_by('created_at', 'pk').values_list('pk', flat=True))
    try:
        for practice in practices:
            if str(practice) in done.damaged:
                continue
            held = legal_hold.is_held(practice)
            for kind, pk, lock_id in _stored(practice):
                if limit is not None and done.of(SEALED) >= limit:
                    at_limit = True
                    break
                outcome = _step(kind, practice, pk, lock_id, write, keyed, held)
                if outcome == NO_KEY and write:
                    # there is none to seal it with, which says nothing of the file: a plain one opens without a key
                    outcome = _step(kind, practice, pk, lock_id, False, keyed, held)
                    outcome = FAILED if outcome == PLAIN else outcome
                if outcome != GONE:
                    done.add(kind.name, outcome, pk)
            if at_limit:
                break
        done.more = at_limit
    finally:
        if write:
            security_events.record(EVENT, actor_label=by, workspace_id=workspace_id, more=done.more,
                                   **{outcome: done.of(outcome) for outcome in (SEALED, ALREADY, HELD, *PROBLEMS)},
                                   problems=[list(problem) for problem in done.problems[:security_events.DATA_ITEMS]],
                                   damaged=done.damaged[:security_events.DATA_ITEMS])
    if write and (done.counts['report', SEALED] or done.counts['report', ALREADY]):
        disposal._vacuum([ExportArtifact._meta.db_table, ReportArtifact._meta.db_table])
    return done


def _stored(practice, dictation=None):
    """(kind, the naming row's id, the id of the row to lock) of every stored file a row of the practice names; with a
    ``dictation``, of its recording alone."""
    for kind in KINDS:
        rows = kind.rows(practice)
        if dictation is not None:
            rows = rows.filter(**{kind.lock_id: dictation}) if kind.recording else rows.none()
        for pk, lock_id in list(rows.values_list('pk', F(kind.lock_id))):
            yield kind, pk, lock_id


def key_is_lost(practice, dictation=None) -> bool:
    """Whether the practice, or with a ``dictation`` its recording, of whose key no row stands had one: a file of it
    lies sealed and does not open - or cannot be read now, and then nobody can say. A second key would open none of
    them, and the lost row could not go back in beside it."""
    for kind, pk, _ in _stored(practice, dictation):
        row = kind.rows(practice).filter(pk=pk).first()
        try:
            if row is not None:
                kind.seal(practice, row, write=False)
        except REFUSALS as exc:
            if _problem(exc) in (NO_KEY, FAILED):
                return True
    return False


def sealed_now() -> dict:
    """{'originals', 'reports'}: whether any stored original or converted PDF, and any report, stands sealed - what a
    release that reads only plain ones could not read; the reports of the engine before the Fable build are not asked,
    since none reads them. Told by their own bytes, without a key (storage.is_sealed), up to the first one found; an
    OSError for a file that is there and cannot be read: then nobody can say."""
    files = {**dict(SourceFile.objects.values_list('storage_name', 'sha256')),
             **dict(CodingRound.objects.filter(view_pdf_storage_name__gt='')
                    .values_list('view_pdf_storage_name', 'view_pdf_sha256'))}
    begin_so = ExportArtifact.objects.annotate(head=Substr(
        'content', 1, len(file_crypto.MAGIC), output_field=BinaryField())).filter(head=file_crypto.MAGIC)
    return {'originals': any(storage.lies_sealed(SimpleNamespace(storage_name=name, sha256=sha256))
                             for name, sha256 in files.items()),
            'reports': any(storage.is_sealed(bytes(content), sha256)
                           for pk in list(begin_so.order_by('pk').values_list('pk', flat=True))
                           for content, sha256 in begin_so.filter(pk=pk).values_list('content', 'sha256'))}
