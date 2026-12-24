"""A practice's legal hold: while it stands, nothing of the practice is deleted.

Records that a lawsuit or an investigation may need must not go because a date came. `manage.py legal_hold` sets and
releases it (LegalHold: one append-only row per act, the latest row of a practice decides, no row means none), run only
through the installer as a ruled act. It stops what deletes a practice's records:
- Dictation's sweeps and a doctor's Discard (dictation.sweeps), and the deletion of the speech vendor's copies
  (dictation.worker);
- a disposal of the practice or of a document of it (studio.disposal);
- the removal of stored files no row names (studio.maintenance).
Sign-in state (sessions, rate counters) is no record of a practice and goes on being cleared; nor are the pieces a
recording came in, which go once the one file made of them, sample for sample, is stored (dictation.worker).

What deletes takes one lock with every other deletion before it reads the hold (deleting), and setting a hold takes it
alone (lock_for_setting): a hold is answered once the deletions begun before it have ended, and one begun later reads it.
A request that the vendor delete its copy is made outside any lock: one already out when a hold is set is not called back.
"""
from contextlib import contextmanager

from django.db import connection, transaction

from .models import LegalHold

LOCK_KEY = 0x4350544C4547  # 'CPTLEG': apart from the other advisory locks' keys (studio.jobs, studio.maintenance)


def lock_for_deleting():
    """The first statement of a transaction that deletes a practice's records."""
    with connection.cursor() as cursor:
        cursor.execute('SELECT pg_advisory_xact_lock_shared(%s)', [LOCK_KEY])


def lock_for_setting():
    """The first statement of the transaction that sets or releases a hold."""
    with connection.cursor() as cursor:
        cursor.execute('SELECT pg_advisory_xact_lock(%s)', [LOCK_KEY])


@contextmanager
def deleting():
    """A transaction that deletes a practice's records, its lock taken."""
    with transaction.atomic():
        lock_for_deleting()
        yield


def is_held(workspace_id) -> bool:
    """Whether the practice ``workspace_id`` is under a legal hold now."""
    latest = LegalHold.objects.filter(workspace_id=workspace_id).order_by('-id')
    return bool(latest.values_list('on', flat=True).first())


def practices() -> set:
    """The ids of every practice under a legal hold now."""
    latest = LegalHold.objects.order_by('workspace_id', '-id').distinct('workspace_id')
    return {workspace_id for workspace_id, on in latest.values_list('workspace_id', 'on') if on}
