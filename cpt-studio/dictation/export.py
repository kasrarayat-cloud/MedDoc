"""A practice's signed dictations, as its export holds them when it leaves (studio.record_bundle.export_practice; D448).
Each has a folder of its own, whether it was coded or not, an addendum's inside that of the document it adds to:

    <reference>.pdf, .docx    the files printed at signing
    signed-text.txt           the signed text, the one that is coded
    confirmed-words.txt       what the doctor confirmed they had said
    record.json               who signed what and when, and the note as data

No recording is in it, and of a dictation that is not signed, which is its author's alone (D452), only the count.
"""
from __future__ import annotations

from django.db.models import F

from studio import customer

from . import compose, sweeps
from .models import Dictation, NoteFile, NoteSignature
from .render import note_document

FORMAT = 'cpt-studio-signed-dictation@1'


def signed(workspace):
    """The signatures of ``workspace``, the oldest first; the addenda after every document, whose folders hold them."""
    return (NoteSignature.objects.filter(dictation__workspace=workspace)
            .select_related('dictation__adds_to__signature', 'draft__transcript', 'print_name', 'practice_details',
                            'link__revision')
            .prefetch_related('draft__edits')
            .order_by(F('dictation__adds_to').asc(nulls_first=True), 'created_at', 'pk'))


def unsigned(workspace) -> int:
    """The dictations of ``workspace`` nobody signed; what is kept of a deleted one for a hold (sweeps.keep_holds) is none."""
    return Dictation.objects.filter(workspace=workspace, signature__isnull=True).exclude(state=sweeps.HELD_ANCHOR).count()


def folder(signature) -> str:
    """The folder of ``signature``'s document under dictations/."""
    first = signature.dictation.adds_to_id
    return f'{first}/addendum-{signature.dictation_id}' if first else str(signature.dictation_id)


def record(signature) -> dict:
    """What ``signature`` signed, as data: the header's fields as they were typed, and what was printed. Both None where
    this release cannot read the draft (compose.signed): the files and the text hold it all the same."""
    current, link = compose.signed(signature), getattr(signature, 'link', None)
    note = compose.composition(current, signature.print_name.name) if current else None
    if note:  # an addendum signed by a release that knew none printed no line that names its document
        note['header'] = [line for line in note['header'] if line['key'] != 'addendum_to' or line['text'] in signature.text]
    return {'format': FORMAT, 'id': str(signature.dictation_id),
            'document': str(link.revision.encounter_id) if link else None,  # the coded one made from it, or with it
            'adds_to': str(signature.dictation.adds_to_id) if signature.dictation.adds_to_id else None,  # an addendum's
            'signed_by': signature.print_name.name, 'signed_at': customer.iso(signature.signed_at),
            'passkey': str(signature.passkey_id) if signature.passkey_id else None,  # the one they approved it with
            'practice_details': note_document.details_lines(signature.practice_details),  # under the practice's name
            'fields': current.fields if current else None,
            'note': note}


def files(signature) -> list:
    """[(name, bytes)] of ``signature``'s folder, record.json apart; studio.storage.OriginalCorrupted or OSError where a
    stored file is not the one signed or cannot be read."""
    held = []
    for fmt in (NoteFile.PDF, NoteFile.DOCX):
        row, data = customer.signed_file(signature, fmt)
        held.append((customer.safe_name(row.download_name, f'note.{fmt}'), data))
    return [*held, ('signed-text.txt', signature.text.encode('utf-8')),
            ('confirmed-words.txt', signature.draft.transcript.text.encode('utf-8'))]
