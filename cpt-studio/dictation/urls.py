"""Dictation Studio's URLconf (lane A owns this module; BUILD-PLAN 2.2; SPEC 3.2-3.3, DS-10; D-DB-12).

Included once from cptstudio/urls.py (never from cptstudio/urls_admin.py: the console's host has no Dictation). Every
route is wrapped here, the gate outermost: dictation.access.dictation_view, then the method, then studio.api.api_view
(the page alone has no api_view: it is a page navigation). So an unknown practice, a viewer, an automated agent and a
signed-out visitor each get exactly an unknown URL's answer before the sign-in, the client contract, the CSRF token or
the method is read; api_view's 401, 409 and JSON 404 reach only a doctor who may use the studio. The note's views are
lane N's (dictation/views_note.py) and the page lane P's (dictation/page.py), routed here by the skeleton's names; they
are bare views, wrapped here as every other is.

Every path is a literal string, one per line, so ops/test_install_r1_logs.py reads its fixed words (the two files are two
literal routes, never a <format> part); ops/verification/dictation-contract.json lists the same routes.
"""
from django.urls import path
from django.views.decorators.http import require_GET, require_http_methods

from studio.api import api_view

from . import letterhead, page, views, views_note, views_passkeys
from .access import dictation_view


def _api(view, *methods, contract=True):
    """``view`` behind the gate, allowing ``methods`` only, inside studio.api.api_view (``contract`` False for a browser
    download, which sends no header of the page's, and for a recording's pieces and its Finish: a page loaded before
    CPT Studio was updated still brings home what it has recorded, so every release understands the last one's pieces)."""
    return dictation_view(require_http_methods(list(methods))(api_view(view, contract=contract)))


urlpatterns = [
    path('dictation/', dictation_view(require_GET(page.page))),
    path('api/dictations', _api(views.dictations, 'GET', 'POST')),
    path('api/dictations/<uuid:dictation_id>', _api(views.detail, 'GET')),
    path('api/dictations/<uuid:dictation_id>/words', _api(views.words, 'GET')),
    path('api/dictations/<uuid:dictation_id>/segments', _api(views.segments, 'POST', contract=False)),
    path('api/dictations/<uuid:dictation_id>/finish', _api(views.finish, 'POST', contract=False)),
    path('api/dictations/<uuid:dictation_id>/audio', _api(views.audio, 'GET')),
    path('api/dictations/<uuid:dictation_id>/transcript', _api(views.transcript, 'POST')),
    path('api/dictations/<uuid:dictation_id>/transcribe-again', _api(views.transcribe_again, 'POST')),
    path('api/dictations/<uuid:dictation_id>/choose-type', _api(views.choose_type, 'POST')),
    path('api/dictations/<uuid:dictation_id>/note', _api(views_note.note_edit, 'POST')),
    path('api/dictations/<uuid:dictation_id>/write-again', _api(views_note.write_again, 'POST')),
    path('api/dictations/<uuid:dictation_id>/by-hand', _api(views_note.by_hand, 'POST')),
    path('api/dictations/<uuid:dictation_id>/check-again', _api(views_note.check_again, 'POST')),
    path('api/dictations/<uuid:dictation_id>/sign-options', _api(views_note.sign_options, 'POST')),
    path('api/dictations/<uuid:dictation_id>/sign', _api(views_note.sign, 'POST')),
    path('api/dictations/<uuid:dictation_id>/files/pdf', _api(views.file_pdf, 'GET', contract=False)),
    path('api/dictations/<uuid:dictation_id>/files/docx', _api(views.file_docx, 'GET', contract=False)),
    path('api/dictations/<uuid:dictation_id>/discard', _api(views.discard, 'POST')),
    path('api/dictation-print-name', _api(views.print_name, 'POST')),
    path('api/dictation-practice-details', _api(letterhead.practice_details, 'GET', 'POST')),
    path('api/dictation-passkeys', _api(views_passkeys.passkeys, 'GET', 'POST')),
    path('api/dictation-passkeys/options', _api(views_passkeys.options, 'POST')),
]
