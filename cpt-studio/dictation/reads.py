"""Dictation's read records, its one scope, and the reads' times (lane A owns this module; BUILD-PLAN 2.1;
SPEC 3.3 and 3.10, DS-13, DS-D-36; revision 5's V1-D-3).

- The four read kinds (studio.read_audit's DICTATION_* constants): the list, one dictation, a part of its recording, a
  signed note's file. Every row names its dictation in ``filters`` (an id, never text); the list's row names the
  dictations it showed, in order. A row is written before any byte is served, or the read answers 503 with the house's
  sentence and serves nothing (record()).
- scoped(): the only way a Dictation view reaches a dictation by its id. A dictation answers only the doctor who
  started it, in the practice their sign-in serves (DS-D-36): another doctor's, another practice's and a missing one are
  the same 404, and when the dictation exists a refused row is written first, so probing shows in the reads.
- detail_seen_recently(): the detail writes at most one row a minute per sign-in and dictation, polled or read back after
  an act (SPEC 3.10): the house's own helper serves member.detail alone. list_seen_recently(): the list the same, for
  the same dictations shown in the same order.
- times(): every time and date a read shows, computed here in the zone the dictation was started in (DA-27) and sent as
  text (V1-D-3): never from TIME_ZONE, the browser or a UTC formatter. A deletion date is that zone's date of the moment
  the sweep deletes (the stored time plus the keep days of elapsed time), never the stored value's own date. While the
  zone's data cannot be loaded, printzone.ZoneUnavailable rises out of here and the read answers V1-D-3's sentence with
  no time.

Ids, counts and fixed words only: nothing here writes a typed field, a transcript word, a name or a time into a record.
"""
from __future__ import annotations

import datetime as dt
import uuid
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.http import Http404
from django.utils import timezone

from studio import api as house_api
from studio import db_unavailable, read_audit, request_meta
from studio.models import AccessRecord

from . import printzone
from .models import Dictation, DictationRun

LIST, DETAIL = read_audit.DICTATION_LIST, read_audit.DICTATION_DETAIL
AUDIO, FILE = read_audit.DICTATION_AUDIO, read_audit.DICTATION_FILE
KINDS = (LIST, DETAIL, AUDIO, FILE)


def dictation_filters(dictation_id, **extra) -> dict:
    """A row's filters naming one dictation by its id, with ``extra`` fixed words or counts beside it."""
    return {'dictation': str(dictation_id), **extra}


def record(request, kind, *, workspace_id, filters, count=None, as_of=None, encounter_ids=()):
    """The served row of this read, written before the read is served; studio.api.ApiError 503 (the house's
    NOT_RECORDED sentence, no PHI) when it cannot be written - or, when the write met a lost connection, that error, which
    studio.db_unavailable answers as a database that cannot be reached (as studio.api._recorded does)."""
    if kind not in KINDS:
        raise ValueError(f'Not a Dictation read: {kind!r}.')
    try:
        return read_audit.record(request, view=kind, workspace_id=workspace_id, filters=filters, count=count,
                                 as_of=as_of, encounter_ids=encounter_ids)
    except read_audit.NotRecorded as refused:
        db_unavailable.raise_if_lost(refused)
        raise house_api.ApiError(503, read_audit.NOT_RECORDED) from None


def refused(request, kind, dictation, **extra):
    """The refused row of a read of (or an act on) a dictation that is not the caller's. The answer is the same 404
    whether or not the row could be written: a 503 here would tell an existing dictation from a missing one."""
    try:
        read_audit.record(request, view=kind, workspace_id=dictation.workspace_id,
                          filters=dictation_filters(dictation.pk, **extra), outcome=read_audit.REFUSED)
    except read_audit.NotRecorded:
        pass


def is_own(request, dictation) -> bool:
    """Whether ``dictation`` is the caller's own: started by the signed-in account, in the practice the gate admitted
    (request.dictation_membership, set by dictation.access.dictation_view)."""
    membership = request.dictation_membership
    return (dictation.author_id is not None and dictation.author_id == request.user.pk
            and dictation.workspace_id == membership.workspace_id)


def scoped(request, dictation_id, *, kind, route=''):
    """The caller's own dictation ``dictation_id``, or Http404: a missing one plainly, one that exists but is not the
    caller's after writing its refused row of ``kind`` (an act names itself in ``route``, a fixed word). Read with no
    lock and outside any transaction, so the refused row is never rolled back with an act's work; an act that needs
    the row locked locks it again by its id inside its own transaction."""
    try:
        found = Dictation.objects.select_related('workspace').get(pk=dictation_id)
    except (Dictation.DoesNotExist, ValueError, TypeError, ValidationError):
        raise Http404() from None
    if not is_own(request, found):
        refused(request, kind, found, **({'route': route} if route else {}))
        raise Http404()
    return found


def locked(dictation):
    """``dictation``, as ``scoped`` read it, once more under its lock, for an act inside its transaction; Http404 where a
    deletion took the row while the act waited for it (a disposal of a document takes the addenda to it)."""
    found = Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
    if found is None:
        raise Http404()
    return found


def waits(dictation_id) -> bool:
    """Whether a send of the dictation, its outcome not known, waits for an operator (DS-D-12): nothing more is sent. Never
    of a visit: nobody can record it again, so such a send holds back nothing its doctor asks for."""
    return DictationRun.objects.filter(dictation_id=dictation_id, state=DictationRun.UNKNOWN, reconciled_at__isnull=True
                                       ).exclude(dictation__recorded_as=Dictation.VISIT).exists()


def _utc_day_start(moment):
    """The start of ``moment``'s UTC day: the day the console's reads page files a read under (as studio.read_audit)."""
    return moment.astimezone(dt.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)


def _seen_recently(request, kind, **match) -> bool:
    """Whether this sign-in already has a served row of ``kind`` matching ``match`` within
    READ_AUDIT_DETAIL_DEDUPE_SECONDS, on today's UTC day. A session with no sign-in reference always records."""
    user = getattr(request, 'user', None)
    if not getattr(user, 'is_authenticated', False):
        return False
    sign_in = request_meta.sign_in_ref(request)
    if sign_in is None:
        return False
    now = timezone.now()
    since = max(now - timedelta(seconds=settings.READ_AUDIT_DETAIL_DEDUPE_SECONDS), _utc_day_start(now))
    return AccessRecord.objects.filter(actor_id=user.pk, sign_in_ref=sign_in, view=kind, outcome=read_audit.SERVED,
                                       created_at__gte=since, **match).exists()


def detail_seen_recently(request, dictation_id) -> bool:
    """Whether this sign-in already has a served row of the detail of ``dictation_id`` within the minute, on today's UTC
    day: the detail then writes no row of its own (SPEC 3.10). A read of what was said on a visit, recorded under the same
    kind, names more and is another read."""
    return _seen_recently(request, DETAIL, filters=dictation_filters(uuid.UUID(str(dictation_id))))


def list_seen_recently(request, workspace_id, dictation_ids) -> bool:
    """Whether this sign-in already has a served dictation.list row of the practice showing exactly ``dictation_ids``,
    in that order, within the minute, on today's UTC day: a list read again then writes no row of its own, so a page
    refreshing its list grows the trail by at most one row a minute (the house's bound, studio.read_audit). A list that
    shows any other dictation, or the same ones in another order, records."""
    return _seen_recently(request, LIST, workspace_id=workspace_id,
                          filters={'dictations': [str(item) for item in dictation_ids]})


# --- the times a read shows (V1-D-3) -------------------------------------------------------------------------------

def started_text(dictation) -> str:
    """'14 Jan 2027, 9:30 PM PST': when the dictation was started, in its own zone, named."""
    return printzone.stamp(dictation.created_at, dictation.time_zone)


def signed_text(dictation):
    """'Signed 14 Jan 2027, 9:30 PM PST', or None while unsigned."""
    if dictation.signed_at is None:
        return None
    return f'Signed {printzone.stamp(dictation.signed_at, dictation.time_zone)}'


def deletion_text(dictation, *, held=False) -> str:
    """The date the sweep deletes what the doctor would lose, in its own zone: an unsigned dictation whole, 30 days
    (DICTATION_UNSIGNED_KEEP_DAYS) after its last change ('Deleted on 13 Feb if not signed'); a signed note's recording,
    30 days (DICTATION_AUDIO_KEEP_DAYS) after signing ('The recording is deleted on 13 Feb 2027'), or the day it was
    deleted ('The recording was deleted on 13 Feb 2027'). Each is printzone.deletion_day's date of the moment itself.
    ``held``: the practice is under a legal hold, so what is there stays and no date is named."""
    if held and dictation.audio_deleted_at is None:
        return 'Kept for now: your practice must keep all its records'
    if dictation.signed_at is None:
        day = printzone.deletion_day(dictation.last_change_at, settings.DICTATION_UNSIGNED_KEEP_DAYS,
                                     dictation.time_zone)
        return f'Deleted on {day.rsplit(" ", 1)[0]} if not signed'
    if dictation.audio_deleted_at is not None:
        return f'The recording was deleted on {printzone.day(dictation.audio_deleted_at, dictation.time_zone)}'
    day = printzone.deletion_day(dictation.signed_at, settings.DICTATION_AUDIO_KEEP_DAYS, dictation.time_zone)
    return f'The recording is deleted on {day}'


def times(dictation, *, held=False) -> dict:
    """The three times a list row and the detail show; printzone.ZoneUnavailable while its zone cannot load."""
    return {'started': started_text(dictation), 'signed': signed_text(dictation),
            'deletion': deletion_text(dictation, held=held)}
