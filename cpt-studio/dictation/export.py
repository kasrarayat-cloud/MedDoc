"""A practice's signed dictations, as its export holds them when it leaves (studio.record_bundle.export_practice; D448).
Each has a folder of its own, whether it was coded or not, an addendum's inside that of the document it adds to:

    <reference>.pdf, .docx    the files printed at signing
    signed-text.txt           the signed text, the one that is coded
    confirmed-words.txt       what the doctor confirmed they had said; of a visit recorded whole (dictation.visit), whose
                              words nobody confirmed, conversation-by-machine.txt in its place (conversation)
    record.json               who signed what and when, and the note as data; of a visit also that it was one, and when and
                              in which words its doctor confirmed that everyone had agreed

No recording is in it, and of a dictation that is not signed, which is its author's alone (D452), only the count.
"""
from __future__ import annotations

from django.db.models import F

from studio import customer

from . import compose, sweeps, visit
from .models import Dictation, NoteFile, NoteSignature, TranscriptVersion
from .render import note_document

FORMAT = 'cpt-studio-signed-dictation@1'
# what stands in a visit's conversation where its recording stopped (dictation.visit.breaks)
STOPPED = {visit.PAUSED: 'The recording was paused here for {}.', visit.LOST: 'Nothing was recorded here for {}.',
           visit.UNREAD: '{} of the recording could not be written down here.'}
BROKE_OFF = 'The recording broke off here.'


def signed(workspace):
    """The signatures of ``workspace``, the oldest first; the addenda after every document, whose folders hold them."""
    return (NoteSignature.objects.filter(dictation__workspace=workspace)
            .select_related('dictation__adds_to__signature', 'draft__transcript', 'print_name', 'practice_details',
                            'link__revision')
            .prefetch_related('draft__edits')
            .order_by(F('dictation__adds_to').asc(nulls_first=True), 'created_at', 'pk'))


def unsigned(workspace) -> int:
    """The dictations of ``workspace`` nobody signed; what is kept of a deleted one (sweeps.keep_runs) is none."""
    return Dictation.objects.filter(workspace=workspace, signature__isnull=True).exclude(state=sweeps.HELD_ANCHOR).count()


def folder(signature) -> str:
    """The folder of ``signature``'s document under dictations/."""
    first = signature.dictation.adds_to_id
    return f'{first}/addendum-{signature.dictation_id}' if first else str(signature.dictation_id)


def record(signature) -> dict:
    """What ``signature`` signed, as data: the header's fields as they were typed, and what was printed. Both None where
    this release cannot read the draft (compose.signed): the files and the text hold it all the same."""
    current, link = compose.signed(signature), getattr(signature, 'link', None)
    note, dictation = compose.composition(current, signature.print_name.name) if current else None, signature.dictation
    if note:  # the line that names an addendum's document is the one that was printed, by whichever release; or none
        named = compose.said_to_add_to(signature)
        note['header'] = [{**line, 'text': named} if line['key'] == 'addendum_to' else line for line in note['header']
                          if named or line['key'] != 'addendum_to']
    return {'format': FORMAT, 'id': str(signature.dictation_id),
            'document': str(link.revision.encounter_id) if link else None,  # the coded one made from it, or with it
            'adds_to': str(dictation.adds_to_id) if dictation.adds_to_id else None,  # an addendum's
            **({'recorded_as': dictation.recorded_as, 'agreed_at': customer.iso(dictation.agreed_at),
                'agreed_words': dictation.agreed_words} if visit.is_visit(dictation) else {}),
            'signed_by': signature.print_name.name, 'signed_at': customer.iso(signature.signed_at),
            'passkey': str(signature.passkey_id) if signature.passkey_id else None,  # the one they approved it with
            'practice_details': note_document.details_lines(signature.practice_details),  # under the practice's name
            'fields': current.fields if current else None,
            'note': note}


def _length(seconds) -> str:
    """A stretch of ``seconds`` in words: to the second below a minute, and one at least; to the minute from there on."""
    number, unit = (max(1, seconds), 'second') if seconds < 60 else (round(seconds / 60), 'minute')
    return f'{number} {unit}{"" if number == 1 else "s"}'


def conversation(transcript, voices) -> str:
    """What was said on a visit, as the machine wrote it down: `S12 | patient | the words`, line by line, and a line in
    words where the recording stopped. ``voices`` names each voice as the signed note's answer does ({'V2': 'patient'}); one
    it does not name stands by its number, and a line whose voice is not known has a `?`."""
    def who(voice):
        return '?' if voice is None else voices.get(f'V{voice}') or voice

    told = [f'{line["label"]} | {who(line["voice"])} | {line["text"]}'
            for line in visit.lines(transcript.text, transcript.segments)]
    for stop in reversed(visit.breaks(transcript)):  # from the last on, so that the lines before the next keep their places
        ended = stop['why'] == visit.LOST and not stop['seconds']
        told.insert(stop['after'], BROKE_OFF if ended else STOPPED[stop['why']].format(_length(stop['seconds'])))
    return '\n'.join(told)


def files(signature) -> list:
    """[(name, bytes)] of ``signature``'s folder, record.json apart; studio.storage.OriginalCorrupted or OSError where a
    stored file is not the one signed or cannot be read."""
    held, transcript = [], signature.draft.transcript
    for fmt in (NoteFile.PDF, NoteFile.DOCX):
        row, data = customer.signed_file(signature, fmt)
        held.append((customer.safe_name(row.download_name, f'note.{fmt}'), data))
    name, words = 'confirmed-words.txt', transcript.text
    if transcript.kind == TranscriptVersion.MACHINE:  # a visit's, which nobody confirmed; its voices as the page named them
        current = compose.signed(signature)
        remark = compose._remark(current, ()) if current else customer.shown
        name, words = 'conversation-by-machine.txt', conversation(transcript, {
            voice: remark(said) for voice, said in signature.draft.answer.get('voices', {}).items()})
    return [*held, ('signed-text.txt', signature.text.encode('utf-8')), (name, words.encode('utf-8'))]
