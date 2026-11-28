"""The note views (lane N owns this module; BUILD-PLAN 2.2; SPEC 3.6 and 3.9, DS-24; V1-D-19 to V1-D-21).

Reached through lane A's dictation/urls.py, each wrapped as dictation.access.dictation_view(studio.api.api_view(...)).
- note_edit: POST /api/dictations/<id>/note, the doctor's edits and resolutions, appended (NoteEdit, NoteDecision);
- write_again: POST /api/dictations/<id>/write-again, a new write_note job in the same or the other template;
- sign: POST /api/dictations/<id>/sign, one transaction: N16's recompute, N12's sha256, the print-zone signature line,
  lane R's renderers and hand-off, the NoteSignature, NoteFile and DictationLink rows.

Contract stubs from lane F's first commit: each raises Http404 until lane N replaces its body.
"""
from django.http import Http404


def note_edit(request, dictation_id):
    """The doctor's edits and resolutions of the current draft, appended; answers ids and counts only."""
    raise Http404()


def write_again(request, dictation_id):
    """A new note run (a paid write_note job inside the ceiling), in the same or the other template."""
    raise Http404()


def sign(request, dictation_id):
    """Sign the note the page showed (its sha256), print both files and hand the signed text to CPT Studio's coding."""
    raise Http404()
