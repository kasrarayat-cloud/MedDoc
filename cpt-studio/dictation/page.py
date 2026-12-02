"""The Dictation Studio page, GET /dictation/ (lane P owns this module; BUILD-PLAN 2.2; SPEC 3.2, DS-28).

Reached through lane A's dictation/urls.py behind dictation.access.dictation_view; renders dictation/page.html with
Permissions-Policy microphone=(self) on this page only.

Contract stub from lane F's first commit: raises Http404 until lane P replaces its body.
"""
from django.http import Http404


def page(request):
    """The page shell: the page timer's seconds, the enabled templates (ids, titles, speaking cues), no PHI."""
    raise Http404()
