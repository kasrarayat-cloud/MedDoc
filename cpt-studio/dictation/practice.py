"""The practice's signed documents that no coded document holds (D452): those of a kind that is never coded - a letter, a
schedule, an addendum, some visits and reports - and a note whose coding still waits. A coded one is under CPT Studio's
Documents, its files beside it (studio.customer.signed_file); these only the doctor who dictated them could open.

    GET /signed/                      the list, newest first, PAGE_ROWS at a time (?before=<cursor>)
    GET /signed/<dictation>/<fmt>     a file as it was printed at signing, 'pdf' or 'docx', or the signed 'text'

For every active member, a viewer too, and outside Dictation's gate (cptstudio/urls.py): what was signed stays readable
while a practice's Dictation is off. Nothing unsigned is here, no recording and none of its words: those are their
author's alone (dictation.reads). A page or a file is recorded as read before it is served, or it is not served.
"""
from __future__ import annotations

import hashlib

from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET

from studio import api, customer, paging, read_audit
from studio.access import active_membership
from studio.storage import OriginalCorrupted

from . import compose, printzone, reads, views
from .models import DictationLink, NoteSignature

PAGE_ROWS = 50
UNREADABLE = ('This file could not be opened, so nothing was downloaded. Try again. If it still does not open, tell CPT '
              'Studio support.')


def documents(workspace):
    """The signatures of ``workspace`` whose documents stand here."""
    return NoteSignature.objects.filter(dictation__workspace=workspace, dictation__link__isnull=True)


def _row(signature, addenda) -> dict:
    """A document as the list shows it, with the document it adds to or its own addenda (views.addenda). One whose draft
    this release cannot read (compose.signed) shows its signer only: its files hold the rest."""
    row = {'id': signature.dictation_id, 'signed': printzone.stamp(signature.signed_at, signature.dictation.time_zone),
           'clinician': signature.print_name.name, 'addenda': addenda.get(signature.dictation_id)}
    first = signature.dictation.adds_to
    if first is not None:
        link = getattr(first, 'link', None)
        row['adds_to'] = {'title': compose.signed_title(first.signature),
                          'signed': printzone.stamp(first.signed_at, first.time_zone),
                          'href': f'/#doc/{link.revision.encounter_id}' if link else f'/signed/{first.pk}/pdf'}
    current = compose.signed(signature)
    if current is not None:
        row.update({name: compose.shown(name, current.fields[name]) for name in compose.REQUIRED},
                   title=current.note['title'], waits=current.coded)
    return row


def _text(signature):
    """The signed text, exactly as it was signed, for a page's Copy text."""
    text = signature.text.encode('utf-8')
    if hashlib.sha256(text).hexdigest() != signature.text_sha256:
        raise OriginalCorrupted('A signed text is not the one signed')
    return HttpResponse(text, content_type='text/plain; charset=utf-8')


def _page(request, status=200, **context):
    return render(request, 'dictation/signed.html', context, status=status)


def _recorded(request, kind, workspace_id, filters, **more):
    """The served row of this read, before any byte (dictation.reads.record), told from the author's own by ``signed``."""
    reads.record(request, kind, workspace_id=workspace_id, filters={'signed': 'practice', **filters}, **more)


@login_required
@require_GET
@read_audit.phi_read(read_audit.DICTATION_LIST)
def index(request):
    workspace = active_membership(request.user).workspace
    as_of = timezone.now()
    found, before = paging.older_than(documents(workspace), request.GET.get('before'))
    if found is None:
        raise Http404()
    found = list(found.select_related('draft', 'print_name', 'dictation__adds_to__signature',
                                      'dictation__adds_to__link__revision').prefetch_related('draft__edits')
                 .order_by('-created_at', '-pk')[:PAGE_ROWS + 1])
    shown = found[:PAGE_ROWS]
    try:
        addenda = views.addenda([signature.dictation_id for signature in shown])
        rows = [_row(signature, addenda) for signature in shown]
        _recorded(request, reads.LIST, workspace.pk, {
            'before': before, 'dictations': [str(row['id']) for row in rows]}, count=len(rows), as_of=as_of)
    except printzone.ZoneUnavailable:
        return _page(request, 503, problem=printzone.ZONE_UNAVAILABLE)
    except api.ApiError as refused:
        return _page(request, refused.status, problem=refused.message)
    return _page(request, practice=workspace.name, rows=rows, before=before,
                 older=paging.cursor_of(shown[-1].created_at, shown[-1].pk) if len(found) > PAGE_ROWS else '')


@login_required
@require_GET
@read_audit.phi_read(read_audit.DICTATION_FILE)
def signed_file(request, dictation_id, fmt):
    signature = NoteSignature.objects.select_related('dictation').filter(dictation_id=dictation_id).first()
    if signature is None:
        raise Http404()
    dictation = signature.dictation
    try:
        active_membership(request.user, dictation.workspace_id)
    except Http404:
        reads.refused(request, reads.FILE, dictation, signed='practice', format=fmt)
        raise
    try:
        answer = _text(signature) if fmt == 'text' else views.download(*customer.signed_file(signature, fmt))
    except (OriginalCorrupted, OSError):
        return _page(request, 409, problem=UNREADABLE)
    # a note coded since its list was drawn: its document is read too
    coded = DictationLink.objects.filter(dictation=dictation).values_list('revision__encounter_id', flat=True)
    try:
        _recorded(request, reads.FILE, dictation.workspace_id, reads.dictation_filters(dictation.pk, format=fmt),
                  encounter_ids=list(coded))
    except api.ApiError as refused:
        return _page(request, refused.status, problem=refused.message)
    return answer
