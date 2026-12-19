"""Creating an encounter from an upload or pasted text — the one place it happens.

The API calls this, so the synthetic attestation, immutable original storage
and the first coding round cannot diverge. The practice's own information
entered at upload - the date of service and the insurance (BUILD-SPEC 2: one of
jobs.INSURANCE, 'unknown' for not sure) - is kept in Encounter.user_values, which
every coding round's context is taken from (jobs.context_snapshot).

Release 1. A practice that was closed (Workspace.closed_at; studio.disposal, D1) takes no new document: the upload is
refused with CLOSED_TEXT, and reading stays on. A stored file never outlives an upload whose transaction is known to have
rolled back (D3): when anything raises inside the transaction after store_original wrote it, or the commit is refused
with an IntegrityError (a deferred constraint, checked as it commits), the file is removed before the error goes on. Any
other error of the commit itself - its acknowledgement lost to a dropped connection, say - may have followed a commit
the server applied, so the file stays: the rows may name it, and the daily orphan sweep (studio.maintenance) removes it
only if none does. The malware scan of an upload (D5) is release 1b.
"""
import hashlib
import logging
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from . import audit, billing, bulk, jobs, models, session_store
from .storage import ALLOWED_SUFFIXES, StoreRefused, delete_stored, media_type_for, store_original

log = logging.getLogger(__name__)

# P5 FLOW: a repeated POST of one upload attempt (the page's client_key) within this window answers with the encounter
# the first made; a key older than that, or one a member used for another document, is refused, never reused.
UPLOAD_KEY_WINDOW = timedelta(hours=24)
KEY_USED = 'This upload was already received. Open it from your documents.'
KEY_OTHER_DOCUMENT = 'This upload key was already used for a different document. Reload the page and upload again.'
CLOSED_TEXT = 'This practice is closed, so no new document can be added. Its documents can still be read.'


class UploadKeyRefused(Exception):
    """A client_key that names an earlier upload this request cannot be (the API answers 409 with the message)."""


class DuplicateUpload(Exception):
    """The upload attempt's encounter already exists (made by a concurrent POST of the same attempt)."""

    def __init__(self, encounter):
        super().__init__(str(encounter.pk))
        self.encounter = encounter


class AccessEnded(Exception):
    """A file of a batch whose member's access to the batch's practice ended (the bulk upload, studio.bulk: X1) - or
    whose role there no longer uploads (``role``: REFUTE-2's X1R, a role made viewer between the view's check and the
    store): read under the membership's row lock, in the transaction that would store it; nothing is stored."""

    def __init__(self, role: bool = False):
        super().__init__('role' if role else 'access')
        self.role = role


class PracticeClosed(ValidationError):
    """The practice was closed (release 1, D1): CLOSED_TEXT, as before; studio.api tells a batch's page so, which
    stops the batch there (REFUTE-2's L1: every file after it would be refused the same way)."""


class BatchRunning(Exception):
    """A file of a batch while another batch of the person's, in any practice, still has a file being read or coded
    (the owner's D636: one batch at a time a person until it finishes; REFUTE-10's R10S-2: every file of a batch, never
    its first alone) - read again under the person's account lock, the first row any transaction meets (REFUTE-2's K1:
    two batches' files at the same moment, two tabs' included): ``running``, that batch (studio.bulk.running); nothing is
    stored."""

    def __init__(self, running: dict):
        super().__init__(str(running.get('batch')))
        self.running = running


class BatchDuplicate(Exception):
    """A file of a batch that the batch already holds - the same bytes (the bulk upload: X3): its document is the answer,
    with no second document, hold, coding or charge."""

    def __init__(self, encounter):
        super().__init__(str(encounter.pk))
        self.encounter = encounter


class BatchFull(Exception):
    """A file of a batch that already holds the most files a batch takes (settings.BULK_FILES_PER_BATCH)."""


class EarlierDuplicate(Exception):
    """A file of a batch whose bytes the practice already holds in a document not left out (REFUTE-3's MONEY-1), sent
    with no ``again``: its document is named, and nothing is made, held, read, coded or charged."""

    def __init__(self, encounter):
        super().__init__(str(encounter.pk))
        self.encounter = encounter


class BatchStopped(Exception):
    """A file of a batch whose Stop was recorded (studio.bulk.record_stop): never stored, read, coded or charged
    (D621's ninth principle; REFUTE-6's R6-MONEY-1)."""


class BatchPerson(Exception):
    """A file of a batch another person's file joined first, read again under the batch's own lock (REFUTE-3's
    R3-ACCESS-6: two people's first files of one batch at one moment both joined it)."""


def _same_document(encounter, data, text):
    first = encounter.revisions.select_related('source_file').order_by('number').first()
    if first is None:
        return False
    if data is not None:
        return first.source_file is not None and first.source_file.sha256 == hashlib.sha256(data).hexdigest()
    return first.source_file is None and first.pasted_text == text


def find_upload(*, user, workspace, client_key, data=None, text=''):
    """The encounter an earlier POST of this same upload attempt made - the member's own, in this workspace, within
    UPLOAD_KEY_WINDOW, of the same file (sha256) or pasted text - or None when the key is new (or None). A key that names
    an encounter this request cannot be (another document, another workspace, or past the window) is refused
    (UploadKeyRefused): a retried upload never makes a second encounter, and a key is never reused for another one."""
    if client_key is None:
        return None
    encounter = models.Encounter.objects.filter(created_by=user, client_key=client_key).first()
    if encounter is None:
        return None
    if encounter.workspace_id != workspace.pk or encounter.created_at < timezone.now() - UPLOAD_KEY_WINDOW:
        raise UploadKeyRefused(KEY_USED)
    if not _same_document(encounter, data, text):
        raise UploadKeyRefused(KEY_OTHER_DOCUMENT)
    return encounter


def create_encounter(*, membership, user, title, service_date='', insurance='unknown', data=None, filename='', text='',
                     client_key=None, batch=None, again=False):
    """Create encounter + revision 1 and queue its first coding round (trigger
    upload) in the same transaction.

    Exactly one of (data, filename) or text. Raises ValidationError with a
    member-readable message for anything invalid. The caller has already
    obtained the member's explicit synthetic attestation. ``client_key``: the
    upload attempt's key (P5 FLOW); a concurrent POST of the same attempt that
    made the encounter first is DuplicateUpload (find_upload's checks apply).

    ``batch`` (the bulk upload, studio.bulk: a UUID): a PDF file of that batch - made with no coding round, in
    bulk.READING, with its date job in place of round 1 (bulk.queue_read), every other step as above; its date of
    service is read before it is coded, so none is taken here. ``membership`` is then the member's membership of the
    practice the batch was started in (studio.api), read again here under its row lock: no longer active, AccessEnded
    and nothing stored (X1); a file the batch already holds in that practice (the same bytes), BatchDuplicate - its
    document - before billing holds anything (X3); a batch already holding settings.BULK_FILES_PER_BATCH files,
    BatchFull; a file of a batch while another batch of the person's still runs, BatchRunning - the one reader of the
    rule (REFUTE-11's R11S-4: the upload view read it before a repeat of an attempt was answered), read under the person's
    account lock, taken before the membership's (studio.session_store's lock order), so one person's batch files are
    taken one at a time in every practice, after the batch's own answers (a file it already holds, another person's
    batch). The batch's own lock (bulk.lock_batch) is taken next, and another person's
    file of the batch read again under it (BatchPerson); a file whose bytes the practice already holds in a document not left out is
    EarlierDuplicate - its document - unless ``again`` (the person chose to upload it again anyway: MONEY-1).
    """
    if (data is None) == (not text.strip()):
        raise ValidationError('Provide either a file or pasted text.')
    if insurance not in jobs.INSURANCE:
        raise ValidationError('Choose the insurance: Medicare, Medicaid, commercial or other, or not sure.')
    media_type = None
    if data is not None:
        if len(data) > settings.MAX_UPLOAD_BYTES:
            raise ValidationError(f'The file is larger than {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB.')
        media_type = media_type_for(filename, data)  # release 4.6 (R46-F): every format's check reads what it needs
        if batch is not None and media_type != ALLOWED_SUFFIXES['.pdf']:
            raise ValidationError(bulk.REFUSED_TEXT)
    elif batch is not None:
        raise ValidationError(bulk.REFUSED_TEXT)
    elif len(text) > settings.MAX_PASTE_CHARS:
        raise ValidationError(f'Pasted text is longer than {settings.MAX_PASTE_CHARS} characters.')
    now = timezone.now()
    stored = _Stored()
    try:
        return _create(membership, user, title, service_date, insurance, data, filename, text, media_type, now,
                       client_key, stored, batch, again)
    except IntegrityError:
        # refused inside the transaction, or by its commit (a deferred constraint): rolled back either way. The
        # database's one row per member and key (Encounter.client_key's unique index): the first POST of this attempt
        # committed while this one ran; its encounter is the answer, and nothing of this one was kept
        _discard(stored.names)
        existing = find_upload(user=user, workspace=membership.workspace, client_key=client_key, data=data, text=text)
        if existing is None:
            raise
        raise DuplicateUpload(existing) from None
    except BaseException as exc:
        if stored.committing:  # the commit itself failed: the server may have applied it, so its rows may name the file
            log.error('an upload\'s commit failed (%s); its file is kept for the orphan sweep', type(exc).__name__)
        else:  # raised inside the transaction, which rolled back
            _discard(stored.names)
        raise


class _Stored:
    """What one upload stored (``names``) and whether its transaction reached its commit (``committing``): the clean-up
    removes the files only when the transaction is known to have rolled back."""

    def __init__(self):
        self.names, self.committing = [], False


def _discard(stored):
    """Remove the files a failed upload stored (its transaction rolled back, so no row names them). A file that cannot
    be removed is logged (the error's type only) and left to the daily orphan sweep."""
    while stored:
        name = stored.pop()
        try:
            delete_stored(name)
        except (OSError, StoreRefused) as exc:
            log.error('the file of a failed upload could not be removed (%s); the orphan sweep removes it',
                      type(exc).__name__)


def _create(membership, user, title, service_date, insurance, data, filename, text, media_type, now, client_key,
            stored, batch=None, again=False):
    values = {'service_date': service_date, 'insurance': insurance} if service_date else {'insurance': insurance}
    if batch is not None:  # the bulk upload: its date is read before round 1 (studio.bulk)
        values = bulk.upload_values(insurance, batch)
    with transaction.atomic():
        # X1: the practice the batch was started in, and the member's access to it - read under the membership's row
        # lock (FOR NO KEY UPDATE: an owner turning the access off waits for this file, or this file for the change)
        if batch is not None:
            # the person's account first - the row every transaction meets before any other (session_store's lock
            # order) - so two tabs' first files of two batches, in one practice or two, are taken one after the other
            session_store.lock_accounts([user.pk])
            held = (models.Membership.objects.select_for_update(no_key=True).filter(pk=membership.pk)
                    .values_list('active', 'role').first())
            if held is None or not held[0]:
                raise AccessEnded()
            if held[1] not in (models.Membership.OWNER, models.Membership.REVIEWER):
                raise AccessEnded(role=True)  # REFUTE-2's X1R: the role is read again with the access
        if jobs.practice_closed(membership.workspace_id):  # D1: read inside the transaction that would add the document
            raise PracticeClosed(CLOSED_TEXT)
        if batch is not None:  # under the person's account lock: a person's batch files are taken one at a time
            bulk.lock_batch(batch)  # and a batch's files one at a time, whoever sends them (R3-ACCESS-6)
            if bulk.batch_other_person(batch, user, membership.workspace_id):
                raise BatchPerson()
            digest = hashlib.sha256(data).hexdigest()
            existing = bulk.batch_duplicate(membership.workspace_id, batch, digest)
            if existing is not None:
                raise BatchDuplicate(existing)
            # one batch at a time until it finishes (the owner's D636), on every file of a batch (REFUTE-10's R10S-2):
            # read here alone, under the person's account lock (K1: two batches' files at once), after the batch's own
            # answers - a file it already holds is its document, never refused (REFUTE-11's R11S-4)
            running = bulk.running(user, besides=batch)
            if running is not None:
                raise BatchRunning(running)
            if bulk.batch_stopped(membership.workspace_id, batch, user):  # the person stopped this batch: nothing more
                raise BatchStopped()
            if not again:  # the same bytes in two batches at once are taken one after the other (my attack, A3)
                bulk.lock_bytes(membership.workspace_id, digest)
            earlier = None if again else bulk.practice_duplicate(membership.workspace_id, digest)
            if earlier is not None:
                raise EarlierDuplicate(earlier)
            if bulk.batch_full(membership.workspace_id, batch):
                raise BatchFull()
        # Release 4 (lane S0's hook; studio.billing is lane BC's): the practice's billing, under its billing account's
        # lock - taken first, the encounter after. None while billing is off, nothing read; under enforce
        # billing.Refused when uploads are paused (studio.api answers it 409), before anything is stored.
        try:
            admission = billing.check_upload(membership)
        except billing.Refused:
            # S0's repair of its review's finding 4: a second POST of one upload attempt, made while the first was
            # committing, waits on the account lock the first holds and may then find what it held taken. The
            # attempt's own document exists by then, and it is the answer (DuplicateUpload: the first's 201, as with
            # billing off), never a refusal; a key that names another document is refused as find_upload refuses it.
            existing = find_upload(user=user, workspace=membership.workspace, client_key=client_key, data=data,
                                   text=text)
            if existing is not None:
                raise DuplicateUpload(existing) from None
            raise
        encounter = models.Encounter.objects.create(
            workspace=membership.workspace, title=title, created_by=user, client_key=client_key, user_values=values,
            **({'state': bulk.READING} if batch is not None else {}))
        source_file = None
        if data is not None:
            storage_name, digest, size = store_original(membership.workspace_id, data, filename)
            stored.names.append(storage_name)
            source_file = models.SourceFile.objects.create(
                encounter=encounter, original_name=filename[:255], media_type=media_type, size=size,
                sha256=digest, storage_name=storage_name, uploaded_by=user)
        revision = models.SourceRevision.objects.create(
            encounter=encounter, number=1,
            kind=models.SourceRevision.UPLOAD if source_file else models.SourceRevision.PASTE,
            source_file=source_file, pasted_text='' if source_file else text,
            synthetic_attested_by=user, synthetic_attested_at=now, created_by=user)
        encounter.current_revision = revision
        encounter.save(update_fields=['current_revision', 'updated_at'])
        audit.record(membership.workspace, 'encounter.created', encounter=encounter, actor=user, kind=revision.kind,
                     sha256=source_file.sha256 if source_file else None, media_type=media_type or 'text/plain')
        billing.record_billable(encounter, admission)  # release 4 (S0): its billable row, in this transaction
        if batch is not None:  # the bulk upload: never visible without its date job (studio.bulk)
            bulk.queue_read(encounter, revision, user)
        else:  # queued in the same transaction: the encounter is never visible without its first coding round
            jobs.start_round(encounter, revision, models.CodingRound.UPLOAD, user)
        stored.committing = True  # the block's last statement: whatever raises from here on is the commit
    return encounter
