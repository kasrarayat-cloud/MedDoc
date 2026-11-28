"""Dictation's sweeps and Discard (lane F's second phase, F2; BUILD-PLAN 2.2; SPEC 3.3, DS-7; V1-D-22).

- run(now): called by lane W's loop on every tick, whatever the switch says; never asks dictation.access.on_for. It
  deletes the audio of notes signed DICTATION_AUDIO_KEEP_DAYS ago, unsigned dictations DICTATION_UNSIGNED_KEEP_DAYS
  after their last change, and orphan files under STATE_DIR/dictation older than an hour; writes one VendorCopyDeletion
  row per speech run that holds a transcription_id in the deleting transaction; and writes one SecurityEvent
  dictation.sweep with counts only. Returns the counts.
- discard(dictation, by): the doctor's Discard. Locks the dictation; refuses (DiscardRefused, answered 409 by lane A,
  writing nothing) while a speech run of it is reserved or sending; else deletes it at once and cancels a queued send.

Contract stubs from lane F's first commit: each raises NotImplementedError until F2 replaces its body.
"""


class DiscardRefused(Exception):
    """Discard is refused while a speech run of the dictation is reserved or sending (V1-D-22): nothing was written."""


def run(now):
    """One sweep pass at ``now`` (an injected aware datetime): {count name: int}, counts only."""
    raise NotImplementedError('lane F (F2)')


def discard(dictation, by):
    """Delete ``dictation`` at once for its author ``by`` (a User), or raise DiscardRefused (see the module)."""
    raise NotImplementedError('lane F (F2)')
