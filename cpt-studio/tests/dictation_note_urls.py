"""Lane N's test URLconf: the three note routes wrapped exactly as lane A's dictation/urls.py wraps them - the gate
outermost (dictation.access.dictation_view), studio.api.api_view inside it - in front of CPT Studio's own routes, until
lane A's URLconf merges. Not a test module."""
from django.urls import include, path

from dictation import access, views_note
from studio import api

urlpatterns = [
    path('api/dictations/<uuid:dictation_id>/note', access.dictation_view(api.api_view(views_note.note_edit))),
    path('api/dictations/<uuid:dictation_id>/write-again',
         access.dictation_view(api.api_view(views_note.write_again))),
    path('api/dictations/<uuid:dictation_id>/check-lines',
         access.dictation_view(api.api_view(views_note.check_lines))),  # D609
    path('api/dictations/<uuid:dictation_id>/sign', access.dictation_view(api.api_view(views_note.sign))),
    path('', include('cptstudio.urls')),
]
