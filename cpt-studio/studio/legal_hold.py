"""A practice's legal hold: while it stands, nothing of the practice is deleted.

Records that a lawsuit or an investigation may need must not go because a date came. `manage.py legal_hold` sets and
releases it (LegalHold: one append-only row per act, the latest row of a practice decides, no row means none), run only
through the installer as a ruled act. It stops what deletes a practice's records:
- Dictation's sweeps and a doctor's Discard (dictation.sweeps), and the deletion of the speech vendor's copies
  (dictation.worker);
- a disposal of the practice or of a document of it (studio.disposal);
- the removal of stored files no row names (studio.maintenance).
Sign-in state (sessions, rate counters) is no record of a practice and goes on being cleared.
"""
from .models import LegalHold


def is_held(workspace_id) -> bool:
    """Whether the practice ``workspace_id`` is under a legal hold now."""
    latest = LegalHold.objects.filter(workspace_id=workspace_id).order_by('-id')
    return bool(latest.values_list('on', flat=True).first())


def practices() -> set:
    """The ids of every practice under a legal hold now."""
    latest = LegalHold.objects.order_by('workspace_id', '-id').distinct('workspace_id')
    return {workspace_id for workspace_id, on in latest.values_list('workspace_id', 'on') if on}
