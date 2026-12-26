"""The Dictation Studio page, GET /dictation/ (lane P; BUILD-PLAN 2.2; SPEC 3.2, DS-28; revision 5's V1-D-3; ruling DA-20).

Reached only through lane A's dictation/urls.py, wrapped by dictation.access.dictation_view (the gate, outermost): any
request that is not a signed-in doctor for whom dictation.access.on_for holds gets exactly an unknown URL's answer before
this body runs. So the one response that carries ``Permissions-Policy: microphone=(self)`` is this page, for a doctor
who may dictate in a practice that is on; every other response keeps the site's ``microphone=()``, because the
middleware sets its value with setdefault (studio/access.py SecurityHeadersMiddleware): a viewer's, an automated agent's,
another practice's and a signed-out visitor's answers included, and CPT Studio's own shell.

The shell holds no PHI: the page timer's seconds and the session's tag (request.cpt_page, studio/sessions.py), the
library as this practice sees it (dictation.library.ordered: every type by name; the speaking cues of the practice's own
specialties and of the general documents and schedules), the two lines of the Dictate screen, the doctor's own name to
print, whether the practice must keep all its records now (a legal hold: no Discard is offered), what it needs to offer
the recording of a whole visit (dictation.visit.page_data), the two rolls' lengths and the worklet's address. Everything
about a dictation reaches the page through Dictation's recorded API reads. The page keeps the site's
Content-Security-Policy: playback decodes the fetched recording with the Web Audio API, so no media source is needed.
"""
import json

from django.conf import settings
from django.http import Http404, HttpResponseNotAllowed
from django.shortcuts import render

from studio import legal_hold

from . import access, library, visit
from .models import PrintName

PERMISSIONS_POLICY = 'camera=(), microphone=(self), geolocation=()'
# the Dictate screen's two lines, whatever type is chosen
SPEAKING_LINES = (
    'Begin by saying what this is: a visit note, a procedure report, a letter, a schedule. One document per dictation.',
    "The patient's name and date of birth are typed above; you do not need to say them.")


def _type(kind, cued) -> dict:
    """A type as the page's picker holds it: with ``cued``, what such a document usually holds and what doctors forget."""
    shown = {'id': kind.id, 'version': kind.version, 'name': kind.name, 'kind': kind.kind, 'coded': kind.coded}
    if cued:
        shown.update(sections=[section['title'] for section in kind.sections], ask=list(kind.ask))
    return shown


def library_groups(own) -> list:
    """The library as a practice of the specialties ``own`` sees it: [{'slug', 'name', 'own', 'types'}] in order, the
    cues only for its own and the shared groups (`own` true)."""
    groups = []
    for slug, name, types in library.ordered(own):
        near = slug in own or slug in library.SHARED
        groups.append({'slug': slug, 'name': name, 'own': near, 'types': [_type(kind, near) for kind in types]})
    return groups


def page(request):
    """The page shell (the module); no PHI. Only the gate's admitted doctor reaches it (request.dictation_membership); a
    request without one is refused as an unknown URL, never served."""
    membership = getattr(request, 'dictation_membership', None)
    if membership is None:
        raise Http404()
    if request.method not in ('GET', 'HEAD'):
        return HttpResponseNotAllowed(['GET', 'HEAD'])
    # the latest row is in force (V1-D-3); it is the doctor's own name, shown back to them as "Signed as <name>"
    name = PrintName.objects.filter(membership=membership).order_by('-id').values_list('name', flat=True).first()
    context = {
        **getattr(request, 'cpt_page', {}),
        'library_json': json.dumps(library_groups(access.specialties(membership.workspace)), ensure_ascii=False,
                                   separators=(',', ':')),
        'lines_json': json.dumps(SPEAKING_LINES, ensure_ascii=False, separators=(',', ':')),
        'visit_json': json.dumps(visit.page_data(), ensure_ascii=False, separators=(',', ':')),
        'print_name': name or '',
        'held': legal_hold.is_held(membership.workspace_id),
        'preroll_ms': settings.DICTATION_PREROLL_MS,
        'postroll_ms': settings.DICTATION_POSTROLL_MS,
    }
    response = render(request, 'dictation/page.html', context)
    response['Permissions-Policy'] = PERMISSIONS_POLICY
    return response
