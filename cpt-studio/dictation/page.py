"""The Dictation Studio page, GET /dictation/ (lane P; BUILD-PLAN 2.2; SPEC 3.2, DS-28; revision 5's V1-D-3, V1-D-16).

Reached only through lane A's dictation/urls.py, wrapped by dictation.access.dictation_view (the gate, outermost): any
request that is not a signed-in doctor for whom dictation.access.on_for holds gets exactly an unknown URL's answer before
this body runs. So the one response that carries ``Permissions-Policy: microphone=(self)`` is this page, for a doctor
who may dictate in a practice that is on; every other response keeps the site's ``microphone=()``, because the
middleware sets its value with setdefault (studio/access.py SecurityHeadersMiddleware): a viewer's, an automated agent's,
another practice's and a signed-out visitor's answers included, and CPT Studio's own shell.

The shell holds no PHI: the page timer's seconds and the session's tag (request.cpt_page, studio/sessions.py), the
enabled templates as the Dictate screen shows them (id, version, title, the speaking cues, the two Dictate lines), Auto's
two lines (lane B's B2, A7: AUTO_LINES), the doctor's own name to print, the two rolls' lengths and the worklet's
address. Everything about a dictation reaches the page through Dictation's recorded API reads. The page keeps the
site's Content-Security-Policy: playback decodes the fetched recording with the Web Audio API, so no media source is
needed (SPEC:708).
"""
import json

from django.conf import settings
from django.http import Http404, HttpResponseNotAllowed
from django.shortcuts import render

from . import access, library
from .models import PrintName

PERMISSIONS_POLICY = 'camera=(), microphone=(self), geolocation=()'
# Lane B's B2, A7 (BUILD-PLAN 2.2; the lead's D777): the Dictate screen's two lines while Auto is chosen - the screen
# opens in it (D777's Q1), and a dictation with no note type yet has no template's lines (the lines every offered type
# shares are none): begin with the kind of note, one note per dictation; never say the patient's name or date of birth.
# The page's own words, never sent to Fable; the second is the templates' own sentence for it
AUTO_LINES = (
    'Begin by saying what kind of note this is. One note per dictation: a second procedure or visit is dictated as its '
    'own note.',
    "Never say the patient's name or date of birth: they are typed above.")


def _value(record, name, default=None):
    """A template record's field, whether lane T's loader gives a mapping or an object."""
    if isinstance(record, dict):
        return record.get(name, default)
    return getattr(record, name, default)


def template_summary(record):
    """What the Dictate screen shows of one enabled template (SPEC 3.7's format, revision 5's V1-D-21 and V1-D-26):
    its id and version (what the start sends), its picker title, the speaking cue of each section in order (its title and
    its `speak` text; no pre-filled text), the Dictate screen's lines the template carries as data, and whether its note
    is sent for coding (`coded`: false for a letter, SPEC 3.7, so the Sign box never says a letter goes to coding).
    Nothing else of the template reaches the page."""
    cues = []
    for section in _value(record, 'sections', ()) or ():
        title = _value(section, 'title', '')
        if isinstance(title, str) and title:
            speak = _value(section, 'speak', '')
            cues.append({'title': title, 'cue': speak if isinstance(speak, str) else ''})
    lines = [line for line in (_value(record, 'dictate_lines', ()) or ()) if isinstance(line, str)]
    return {'id': str(_value(record, 'id')), 'version': int(_value(record, 'version')),
            'title': str(_value(record, 'title', '')), 'cues': cues, 'lines': lines,
            'coded': _value(record, 'goes_to_coding', True) is not False}


def page(request):
    """The page shell: the page timer's seconds, the enabled templates (ids, titles, speaking cues, the two Dictate
    lines), Auto's two lines, the doctor's own name to print; no PHI. Only the gate's admitted doctor reaches it
    (request.dictation_membership); a request without one is refused as an unknown URL, never served."""
    membership = getattr(request, 'dictation_membership', None)
    if membership is None:
        raise Http404()
    if request.method not in ('GET', 'HEAD'):
        return HttpResponseNotAllowed(['GET', 'HEAD'])
    # the templates the practice is offered (dictation.library.offered: each of its specialties' own - D572, DESIGN 9.3
    # (b) - then the general set every practice is offered, D562)
    templates = [template_summary(record) for record in
                 library.enabled_templates(access.specialties(membership.workspace))]
    # the latest row is in force (V1-D-3); it is the doctor's own name, shown back to him as "Signed as <name>"
    name = PrintName.objects.filter(membership=membership).order_by('-id').values_list('name', flat=True).first()
    context = {
        **getattr(request, 'cpt_page', {}),
        'templates_json': json.dumps(templates, ensure_ascii=False, separators=(',', ':')),
        'auto_lines_json': json.dumps(list(AUTO_LINES), ensure_ascii=False, separators=(',', ':')),
        'print_name': name or '',
        'preroll_ms': settings.DICTATION_PREROLL_MS,
        'postroll_ms': settings.DICTATION_POSTROLL_MS,
    }
    response = render(request, 'dictation/page.html', context)
    response['Permissions-Policy'] = PERMISSIONS_POLICY
    return response
