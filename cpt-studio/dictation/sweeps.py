"""Dictation's sweeps and Discard (lane F's second phase, F2; BUILD-PLAN 2.2; SPEC 3.3, DS-7 as revision 5 shrinks it;
V1-D-11's grants; V1-D-22's queue rows and the Discard lock).

- run(now): called by lane W's loop on every tick, whatever the switch says. It never asks dictation.access.on_for, the
  global switch, a practice's access rows, its being closed or a membership (DS-D-45: a retention window binds the data,
  not the feature). A practice under a legal hold (studio.legal_hold) keeps everything, orphan files too, and its
  doctors' Discard is refused. It deletes
  * the audio of a note signed DICTATION_AUDIO_KEEP_DAYS ago (its segments and WAV; the rows stay, the note files stay);
  * an unsigned dictation DICTATION_UNSIGNED_KEEP_DAYS after its last change (Dictation.last_change_at: a segment,
    the words confirmed or a visit's written down, an edit or a resolution, never a read), with its rows and files;
  * orphan files under STATE_DIR/dictation that no row names, older than an hour (ORPHAN_AGE);
  and writes one SecurityEvent dictation.sweep with counts only, also when it deleted nothing - among them the vendor
  copies still open: the no_id rows (read, never written here) and the rows waiting under 'hold' or not yet confirmed
  under 'delete' (V1-D-22). Returns the counts.
- discard(dictation, by): the doctor's Discard (SPEC 3.3; V1-D-22). It locks the dictation (select_for_update, as
  studio.jobs._locked does; the dictation's row alone, never its practice's) and refuses, writing nothing
  (DiscardRefused, which dictation.views answers 409), for a signed dictation (it became a document) and for anyone but
  its author; else it deletes the dictation at once, which cancels a queued send (its job row goes with it) and one
  reserved. A send that is out (its run is marked `sending`) cannot be called back, and what is on its way goes on
  leaving for some seconds after the press: its run stays (keep_runs), its answer is not kept (dictation.jobs.settle),
  and nothing more of the dictation is sent. The act's one dictation.discarded audit row is lane A's (the contract;
  ACC-4 of the review repair).
- keep_runs (the review repair, FAIL-4 and ACC-1; a Discard under a send, 2026-12-26): a dictation is deleted at once
  by Discard, by the unsigned sweep at its window, and never kept past it. Where a hold that one of its runs set at a
  vendor still stands, or a send of it is out, its runs first move, scrubbed to ids, states, counts and hashes, to an
  anchor of its practice (a Dictation of no author, no typed field, no audio and no text, state HELD_ANCHOR, which no
  route answers): so the account's hold stands until an operator releases it (DS-D-11), and what the send costs and the
  id of the copy it leaves at the vendor are recorded when it ends. The anchor goes at the first unsigned sweep that
  finds nothing of it out and none of its holds standing, and with it what an operator wrote about them; the row it
  leaves names the dictation that it stood in for. An Auto dictation (lane B's B2) stores template '' / 0 / '' until its
  type is read or chosen, as an anchor does: its mode (choose_mode auto; an anchor is made in the doctor's) and its state
  (never HELD_ANCHOR) tell them apart - it is discarded and swept like any other.

Every deletion writes, in the deleting transaction, one VendorCopyDeletion row per speech run that holds a
transcription_id (V1-D-22; queue_vendor_copies) and none for a run without one - the worker alone writes the no_id rows.
Rows go by one raw SQL statement per table (delete_rows), as studio.disposal deletes its tables: the append-only ones
refuse the ORM. A file is unlinked only after the transaction that deleted its row commits (transaction.on_commit); a
failed unlink is logged by type and left to the orphan sweep. Ids and counts only, in every record - and, on the audit
row of a dictation discarded or deleted at its window, what each of its sends cost (sent_records; where an anchor stands
in for it, on the row the anchor leaves, which says that it is only its sends) and, of a visit alone, that it was one
(recorded_as).
"""
import logging
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone

from studio import audit, legal_hold, security_events

from . import audio_store, jobs, visit
from . import models as dm

log = logging.getLogger(__name__)

# The tables a dictation's deletion reaches, children first, each with its path to the Dictation it belongs to ('' for
# the dictation itself). An unsigned dictation - what Discard and the unsigned sweep delete - holds rows in SWEEP_TABLES
# only; a signed one also in SIGNED_TABLES, which only a disposal deletes (as the database's owner: release 1b's A10).
SIGNED_TABLES = ((dm.DictationLink, 'dictation'), (dm.NoteFile, 'signature__dictation'),
                 (dm.NoteSignature, 'dictation'))
SWEEP_TABLES = (
    (dm.NoteDecision, 'draft__dictation'),
    (dm.NoteEdit, 'draft__dictation'),
    (dm.NoteDraft, 'dictation'),
    (dm.TranscriptVersion, 'dictation'),
    (dm.DictationHoldRelease, 'hold__run__dictation'),
    (dm.DictationHold, 'run__dictation'),
    (dm.DictationRun, 'dictation'),
    (dm.DictationJob, 'dictation'),
    (dm.AudioSegment, 'dictation'),
    (dm.RecordingKey, 'dictation'),
    (dm.Dictation, ''),
)
TABLES = SIGNED_TABLES + SWEEP_TABLES
# V1-D-11's grants: the tables Discard and the sweeps delete from, exactly - what the app's database role must be allowed
# to DELETE when it is not a superuser (ops/install.py DICTATION_DELETE_TABLES names the same list; its test holds them
# equal).
DELETE_GRANT_TABLES = tuple(model._meta.db_table for model, _ in SWEEP_TABLES)
ORPHAN_AGE = timedelta(hours=1)  # as studio.maintenance's orphan sweep of the originals
IN_FLIGHT = (dm.DictationRun.RESERVED, dm.DictationRun.SENDING)

# DiscardRefused's reasons, and the sentence lane A answers each with (409).
SIGNED, NOT_AUTHOR, GONE = 'signed', 'not_author', 'gone'
LEGAL_HOLD = 'legal_hold'  # the practice may delete nothing now (studio.legal_hold)
DISCARD_REFUSALS = {
    LEGAL_HOLD: 'Your practice must keep all its records for now, so nothing can be discarded.',
    SIGNED: 'A signed document cannot be discarded.',
    NOT_AUTHOR: 'Not found.',
    GONE: 'Not found.',
}


class DiscardRefused(Exception):
    """Discard refused, writing nothing (see the module): ``reason`` one of DISCARD_REFUSALS, ``message`` its sentence."""

    def __init__(self, reason):
        self.reason = reason
        self.message = DISCARD_REFUSALS[reason]
        super().__init__(self.message)


def _ids(dictations) -> list:
    return [getattr(item, 'pk', item) for item in dictations]


def delete_rows(model, path, dictations) -> int:
    """Delete the rows of ``model`` that belong to ``dictations`` (ids, fixed before any delete) by their ``path`` to the
    Dictation ('' for the dictation itself), with one raw SQL statement: DELETE ... WHERE pk IN (the rows)."""
    ids = _ids(dictations)
    if not ids:
        return 0
    rows = model._base_manager.filter(**({f'{path}__in': ids} if path else {'pk__in': ids})).values('pk')
    subquery, params = rows.query.sql_with_params()
    quote = connection.ops.quote_name
    with connection.cursor() as cursor:
        cursor.execute(f'DELETE FROM {quote(model._meta.db_table)} WHERE {quote(model._meta.pk.column)} IN ({subquery})',
                       params)
        return cursor.rowcount


def delete_dictations(dictations, tables=SWEEP_TABLES) -> dict:
    """{table: rows deleted} for ``tables`` (children first), the rows of ``dictations`` only."""
    return {model._meta.db_table: delete_rows(model, path, dictations) for model, path in tables}


def queue_vendor_copies(dictations, origin) -> int:
    """V1-D-22: one VendorCopyDeletion row per speech run of ``dictations`` that holds a transcription_id and has none
    yet (a run's row is written once: the audio sweep, then a disposal, never twice), in the caller's transaction; none
    for a run without one, and never a no_id row (the worker alone writes those). The count written."""
    ids = _ids(dictations)
    if not ids:
        return 0
    runs = list(dm.DictationRun.objects.filter(dictation_id__in=ids, purpose=dm.DictationRun.TRANSCRIBE)
                .exclude(transcription_id='')
                .values_list('pk', 'account', 'transcription_id', jobs.MADE_FOR, 'dictation__workspace_id'))
    queued = set(dm.VendorCopyDeletion.objects.filter(run_id__in=[run[0] for run in runs])
                 .values_list('run_id', flat=True))
    rows = [dm.VendorCopyDeletion(account=account, transcription_id=transcription_id, no_id=False,
                                  workspace_id=workspace_id, dictation_id=dictation_id, run_id=run_id, origin=origin)
            for run_id, account, transcription_id, dictation_id, workspace_id in runs if run_id not in queued]
    dm.VendorCopyDeletion.objects.bulk_create(rows)
    return len(rows)


def in_flight(dictations) -> int:
    """How many runs of ``dictations`` are reserved or sending (a send no sweep may meet)."""
    return dm.DictationRun.objects.filter(dictation_id__in=_ids(dictations), state__in=IN_FLIGHT).count()


def standing_holds(dictations) -> int:
    """How many holds the runs of ``dictations`` set still stand (no release names them)."""
    return dm.DictationHold.objects.filter(run__dictation_id__in=_ids(dictations), release__isnull=True).count()


HELD_ANCHOR = dm.Dictation.STAND_IN  # the state of an anchor (keep_runs): no author, no text, no audio, never shown


def keep_runs(locked, now, *, out=False) -> int:
    """Before ``locked`` (a dictation, locked, not an anchor) is deleted: when a hold one of its runs set still stands,
    or a send of it is ``out``, its runs - scrubbed (jobs.SCRUBBED) - and so their standing holds move to a new anchor of
    its practice (see the module), and the count moved is returned; 0, nothing written, when neither is so. The job that
    runs goes with them: the stale sweep knows by it that the send is alive. In the caller's transaction, after its
    vendor copies are queued (their rows name the dictation and the runs by id)."""
    held = standing_holds([locked.pk])
    if not held and not out:
        return 0
    anchor = dm.Dictation.objects.create(
        workspace_id=locked.workspace_id, author=None, client_key=locked.pk,  # whose runs they were (_expire)
        attested_at=now, attested_by=None, template_id='', template_version=0, template_sha256='', typed={},
        state=HELD_ANCHOR, choose_mode=dm.Dictation.DOCTOR,  # never an Auto dictation waiting for its type
        recorded_as=locked.recorded_as,  # what its runs cost is a visit's or a dictation's (studio.console)
        mic_settings={}, last_change_at=now - timedelta(days=36500))  # due from the start, whatever window is set
    dm.DictationJob.objects.filter(dictation_id=locked.pk, state=dm.DictationJob.RUNNING).update(
        dictation=anchor, params={}, requested_by=None)
    # a hold that was released holds nothing back, and its release has an operator's words
    ended = list(dm.DictationHold.objects.filter(run__dictation_id=locked.pk, release__isnull=False)
                 .values_list('pk', flat=True))
    delete_rows(dm.DictationHoldRelease, 'hold', ended)
    delete_rows(dm.DictationHold, 'pk', ended)
    return dm.DictationRun.objects.filter(dictation_id=locked.pk).update(dictation=anchor, **jobs.SCRUBBED)


def sent_records(dictation_id) -> list:
    """What each send of a dictation that is being deleted cost (dictation.jobs.sent_record), for the act's audit row. Read
    after keep_runs: runs that moved to an anchor are recorded when the anchor goes, so no send is counted twice."""
    return [jobs.sent_record(run) for run in dm.DictationRun.objects.filter(dictation_id=dictation_id, sent=True)
            .only(*jobs.SENT_FIELDS).order_by('created_at', 'pk')]


def _unlink_after_commit(action, workspace_id, dictation_id):
    """Unlink files once the deleting transaction has committed; a failure is logged by type and left to the orphan
    sweep (never raised: the rows are gone), and so are the files of a practice under a legal hold set meanwhile."""
    def unlink():
        try:
            with legal_hold.deleting():  # the commit gave the lock back
                if not legal_hold.is_held(workspace_id):
                    action(workspace_id, dictation_id)
        except Exception as exc:  # noqa: BLE001 - the orphan sweep removes what is left
            log.error('a dictation file could not be unlinked after its rows were deleted (%s)', type(exc).__name__)
    transaction.on_commit(unlink)


def discard(dictation, by):
    """Delete ``dictation`` at once for its author ``by`` (a User), or raise DiscardRefused (see the module). Answers
    {'rows': rows deleted, 'jobs_cancelled': n, 'vendor_copies_queued': n, 'runs_kept': n, 'sends': what each cost, for
    the act's audit row: none where the runs were kept (sent_records)}."""
    with legal_hold.deleting():
        locked = (dm.Dictation.objects.select_for_update(of=('self',)).select_related('workspace')
                  .filter(pk=getattr(dictation, 'pk', dictation)).first())
        if locked is None:
            raise DiscardRefused(GONE)
        if by is None or locked.author_id != getattr(by, 'pk', None):
            raise DiscardRefused(NOT_AUTHOR)
        if locked.signed_at is not None or locked.state == dm.Dictation.SIGNED:
            raise DiscardRefused(SIGNED)
        if legal_hold.is_held(locked.workspace_id):
            raise DiscardRefused(LEGAL_HOLD)
        if locked.state == HELD_ANCHOR:
            raise DiscardRefused(GONE)
        # the send that is out, its row locked: one whose outcome is being written now (jobs.settle) is read once it is
        out = list(dm.DictationRun.objects.select_for_update().filter(
            dictation_id=locked.pk, state=dm.DictationRun.SENDING).values_list('pk', flat=True))
        cancelled = dm.DictationJob.objects.filter(dictation_id=locked.pk, state=dm.DictationJob.QUEUED).count()
        copies = queue_vendor_copies([locked.pk], dm.VendorCopyDeletion.DISCARD)
        kept = keep_runs(locked, timezone.now(), out=bool(out))
        sends = sent_records(locked.pk)
        deleted = delete_dictations([locked.pk])
        _unlink_after_commit(audio_store.remove_dictation, locked.workspace_id, locked.pk)
    return {'rows': sum(deleted.values()), 'jobs_cancelled': cancelled, 'vendor_copies_queued': copies,
            'runs_kept': kept, 'sends': sends}


def _delete_audio(pk, now, cut) -> str:
    """The audio sweep of one signed dictation: 'deleted', 'legal_hold', or 'skipped' (locked by another, no longer due,
    or a send in flight). Its rows stay but the recording's key, whose going makes this an erase
    (dictation.recording_key); its segments' and WAV's files go after the commit; queue rows for its speech runs."""
    with legal_hold.deleting():
        locked = (dm.Dictation.objects.select_for_update(skip_locked=True, of=('self',)).select_related('workspace')
                  .filter(pk=pk, signed_at__isnull=False, signed_at__lte=cut, audio_deleted_at__isnull=True).first())
        if locked is None or in_flight([pk]):
            return 'skipped'
        if legal_hold.is_held(locked.workspace_id):
            return 'legal_hold'
        copies = queue_vendor_copies([pk], dm.VendorCopyDeletion.SWEEP)
        dm.Dictation.objects.filter(pk=pk).update(audio_deleted_at=now, wav_name='')
        segments = dm.AudioSegment.objects.filter(dictation_id=pk, removed_at__isnull=True).update(removed_at=now)
        delete_rows(dm.RecordingKey, 'dictation', [pk])
        audit.record(locked.workspace, 'dictation.audio_deleted', dictation=str(pk), segments=segments,
                     vendor_copies_queued=copies)
        _unlink_after_commit(audio_store.remove_audio, locked.workspace_id, pk)
    return 'deleted'


def _expire(pk, cut, now=None) -> str:
    """The unsigned sweep of one dictation: 'expired', 'in_flight' (a send no sweep meets), 'held' (a hold its runs
    set still stands), 'legal_hold' or 'skipped' (locked by another, or changed since and no longer due)."""
    with legal_hold.deleting():
        locked = (dm.Dictation.objects.select_for_update(skip_locked=True, of=('self',)).select_related('workspace')
                  .filter(pk=pk, signed_at__isnull=True, last_change_at__lte=cut).first())
        if locked is None:
            return 'skipped'
        if in_flight([pk]):
            return 'in_flight'
        if legal_hold.is_held(locked.workspace_id):
            return 'legal_hold'
        if locked.state == HELD_ANCHOR and standing_holds([pk]):
            return 'held'  # an anchor goes once none of its holds stands
        copies = queue_vendor_copies([pk], dm.VendorCopyDeletion.SWEEP)
        if locked.state != HELD_ANCHOR:
            keep_runs(locked, now or timezone.now())  # the doctor's dictation goes at its window, held or not (ACC-1)
        sends = sent_records(pk)
        deleted = delete_dictations([pk])
        # an anchor's row names the dictation it stood in for, all else of which has gone before
        made_for, only = (locked.client_key, {'only_its_sends': True}) if locked.state == HELD_ANCHOR else (pk, {})
        audit.record(locked.workspace, 'dictation.expired', dictation=str(made_for), rows=sum(deleted.values()),
                     vendor_copies_queued=copies, sends=sends, **only,
                     **({'recorded_as': locked.recorded_as} if visit.is_visit(locked) else {}))
        _unlink_after_commit(audio_store.remove_dictation, locked.workspace_id, pk)
    return 'expired'


def named_files(dictation_ids) -> set:
    """{(dictation id text, file name)} of every file a row names: a segment not yet removed, the WAV, a note file."""
    named = set()
    for dictation_id, name in dm.AudioSegment.objects.filter(dictation_id__in=dictation_ids, removed_at__isnull=True) \
            .values_list('dictation_id', 'stored_name'):
        named.add((str(dictation_id), name))
    for dictation_id, name in dm.Dictation.objects.filter(pk__in=dictation_ids).exclude(wav_name='') \
            .values_list('pk', 'wav_name'):
        named.add((str(dictation_id), name))
    for dictation_id, name in dm.NoteFile.objects.filter(signature__dictation_id__in=dictation_ids) \
            .values_list('signature__dictation_id', 'stored_name'):
        named.add((str(dictation_id), name))
    return named


def _uuid_or_none(text):
    try:
        return uuid.UUID(text) if str(uuid.UUID(text)) == text else None
    except (TypeError, ValueError):
        return None


@legal_hold.deleting()
def sweep_orphans(now) -> dict:
    """Unlink every file or link under STATE_DIR/dictation that no row names and that is older than ORPHAN_AGE (its own
    mtime, never a link's target's), then remove the empty folders of dictations that have no row and of practices that
    have no dictation; nothing of a practice under a legal hold. Anything else - a folder inside a dictation's folder, a
    device - is counted as 'odd' and left.
    {'orphan_files', 'folders_removed', 'odd'}."""
    entries = list(audio_store.stored_entries())
    root = audio_store.root_path()
    folders = _folders(root)
    ids = [found for found in (_uuid_or_none(dictation) for _, dictation in folders) if found is not None]
    named = named_files(ids)
    live = {str(pk) for pk in dm.Dictation.objects.filter(pk__in=ids).values_list('pk', flat=True)}
    oldest = now.timestamp() - ORPHAN_AGE.total_seconds()
    held = {str(pk) for pk in legal_hold.practices()}
    counts = {'orphan_files': 0, 'folders_removed': 0, 'odd': 0}
    for entry in entries:
        if entry.kind not in ('file', 'link'):
            counts['odd'] += 1
            continue
        if entry.mtime > oldest or (entry.dictation is not None and (entry.dictation, entry.name) in named):
            continue
        if entry.practice in held:
            continue
        try:
            entry.path.unlink()  # a link is unlinked itself, never followed
            counts['orphan_files'] += 1
        except FileNotFoundError:
            pass
        except OSError as exc:
            log.error('an orphan dictation file could not be unlinked (%s)', type(exc).__name__)
    for practice, dictation in folders:
        if dictation is None or dictation in live or practice in held:
            continue
        try:
            (root / practice / dictation).rmdir()  # only an empty folder; a link is never one (rmdir refuses it)
            counts['folders_removed'] += 1
        except OSError:
            pass
    for practice in sorted({practice for practice, _ in folders} - held):
        workspace = _uuid_or_none(practice)
        if workspace is not None and dm.Dictation.objects.filter(workspace_id=workspace).exists():
            continue
        try:
            (root / practice).rmdir()
            counts['folders_removed'] += 1
        except OSError:
            pass
    return counts


def _folders(root) -> list:
    """[(practice, dictation or None)] of every real folder (never a link) at the practice and dictation levels."""
    found = []
    try:
        practices = sorted(entry for entry in root.iterdir() if entry.is_dir() and not entry.is_symlink())
    except FileNotFoundError:
        return found
    for practice in practices:
        found.append((practice.name, None))
        try:
            found += [(practice.name, dictation.name) for dictation in sorted(practice.iterdir())
                      if dictation.is_dir() and not dictation.is_symlink()]
        except FileNotFoundError:
            continue  # it went meanwhile, with its last dictation
    return found


def vendor_copies_open() -> dict:
    """The queue rows no done row closes, by kind (V1-D-22): 'no_id' (a copy we cannot name, may be at the vendor) and
    the named ones, 'waiting' under DICTATION_VENDOR_DELETE 'hold' or 'not_confirmed' under 'delete'. Read, never
    written."""
    open_rows = dm.VendorCopyDeletion.objects.filter(done__isnull=True)
    no_id = open_rows.filter(no_id=True).count()
    named = open_rows.filter(no_id=False).count()
    hold = settings.DICTATION_VENDOR_DELETE == 'hold'
    return {'no_id': no_id, 'waiting': named if hold else 0, 'not_confirmed': 0 if hold else named}


def run(now):
    """One sweep pass at ``now`` (an injected aware datetime): {count name: int}, counts only (see the module)."""
    counts = {'audio_deleted': 0, 'expired': 0, 'skipped_in_flight': 0, 'skipped_held': 0, 'skipped_legal_hold': 0,
              'skipped_locked': 0, 'failed': 0}
    held = legal_hold.practices()  # left out here, however many are due; one set since is read under its lock
    audio_cut = now - timedelta(days=settings.DICTATION_AUDIO_KEEP_DAYS)
    due = dm.Dictation.objects.filter(signed_at__isnull=False, signed_at__lte=audio_cut, audio_deleted_at__isnull=True)
    counts['skipped_legal_hold'] += due.filter(workspace_id__in=held).count()
    for pk in due.exclude(workspace_id__in=held).order_by('signed_at', 'pk').values_list('pk', flat=True):
        try:
            outcome = _delete_audio(pk, now, audio_cut)
        except Exception as exc:  # noqa: BLE001 - one dictation's failure never stops the others
            log.error('the audio sweep of a dictation failed (%s)', type(exc).__name__)
            counts['failed'] += 1
            continue
        counts[{'deleted': 'audio_deleted', 'legal_hold': 'skipped_legal_hold'}.get(outcome, 'skipped_locked')] += 1
    unsigned_cut = now - timedelta(days=settings.DICTATION_UNSIGNED_KEEP_DAYS)
    due = dm.Dictation.objects.filter(signed_at__isnull=True, last_change_at__lte=unsigned_cut)
    counts['skipped_legal_hold'] += due.filter(workspace_id__in=held).count()
    for pk in due.exclude(workspace_id__in=held).order_by('last_change_at', 'pk').values_list('pk', flat=True):
        try:
            outcome = _expire(pk, unsigned_cut, now)
        except Exception as exc:  # noqa: BLE001 - as above
            log.error('the unsigned sweep of a dictation failed (%s)', type(exc).__name__)
            counts['failed'] += 1
            continue
        counts[{'expired': 'expired', 'in_flight': 'skipped_in_flight', 'held': 'skipped_held',
                'legal_hold': 'skipped_legal_hold'}.get(outcome, 'skipped_locked')] += 1
    try:
        counts.update(sweep_orphans(now))
    except Exception as exc:  # noqa: BLE001 - the rows' sweeps above stand; the next tick tries the files again
        log.error('the orphan sweep of dictation files failed (%s)', type(exc).__name__)
        counts.update({'orphan_files': 0, 'folders_removed': 0, 'odd': 0})
        counts['failed'] += 1
    counts.update({f'vendor_copies_{kind}': count for kind, count in vendor_copies_open().items()})
    security_events.record('dictation.sweep', **counts)
    return counts
