"""Dictation Studio's API views (lane A owns this module; BUILD-PLAN 2.2; SPEC 3.3, DS-10 to DS-13).

Every view here is reached only through dictation/urls.py, each wrapped as dictation.access.dictation_view(
studio.api.api_view(...)) (the gate outermost), so a request reaching a body is a signed-in doctor for whom
dictation.access.on_for holds; ``request.dictation_membership`` is his membership. Routes name only the doctor's own
dictations (DS-D-36); an act answers ids, states, counts and sha256 values only (DS-D-41); a read writes its read row
before any byte.

Contract stubs from lane F's first commit: each raises Http404 until lane A replaces its body. Lane A may rename these
(only its own urls.py names them); lane N's note views and lane P's page live in views_note.py and page.py.
"""
from django.http import Http404


def start(request):
    """POST /api/dictations: start (template id and version, the typed fields, the attestation, a client_key)."""
    raise Http404()


def segments(request, dictation_id):
    """POST /api/dictations/<id>/segments: one raw PCM segment, its index and offsets in headers (DS-11, V1-D-24)."""
    raise Http404()


def finish(request, dictation_id):
    """POST /api/dictations/<id>/finish: the segment count, the byte total and the capture counts; queues transcription."""
    raise Http404()


def dictation_list(request):
    """GET /api/dictations: the doctor's own list, times as print-zone text (V1-D-3)."""
    raise Http404()


def detail(request, dictation_id):
    """GET /api/dictations/<id>: state, transcripts, the draft's review payload (lane N's compose.review_payload)."""
    raise Http404()


def audio(request, dictation_id):
    """GET /api/dictations/<id>/audio?part=<n>: part n of the stored WAV, at most 4 MiB, opened by format (V1-D-4)."""
    raise Http404()


def transcript(request, dictation_id):
    """POST /api/dictations/<id>/transcript: the confirmed words; queues the note."""
    raise Http404()


def file_pdf(request, dictation_id):
    """GET /api/dictations/<id>/files/pdf: the signed note's PDF, as stored at signing, opened by format."""
    raise Http404()


def file_docx(request, dictation_id):
    """GET /api/dictations/<id>/files/docx: the signed note's Word file, as stored at signing, opened by format."""
    raise Http404()


def discard(request, dictation_id):
    """POST /api/dictations/<id>/discard: an unsigned dictation removed at once, through dictation.sweeps.discard."""
    raise Http404()


def print_name(request):
    """POST /api/dictation-print-name: the doctor's own name to print, normalised, audited with ids only (V1-D-3)."""
    raise Http404()
