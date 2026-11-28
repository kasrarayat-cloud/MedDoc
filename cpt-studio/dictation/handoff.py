"""The hand-off of a signed note to CPT Studio's coding (lane R; SPEC 3.9 steps 5 and 6, DS-26 as revision 5 shrinks it;
V1-D-19; D-DB-15).

hand_off(...) is called by lane N's sign view inside its signing transaction, after the NoteSignature row (whose text and
text_sha256 are the coding text, note_text.render) and the note's files are written. It refuses - HandOffRefused, with a
fixed reason, writing nothing - unless every check below holds, then makes the document exactly as a member's paste of
the same text makes it:

1. It runs inside a transaction (the sign view's), so the encounter commits with the signature or not at all: called
   outside one, it refuses rather than commit an encounter on its own.
2. The text is the signed text: a non-blank str, canonical (canonical_text(text) == text: CRLF, CR, NUL, NFC), each
   line printable by N11's rule after its indent (note_document.printable_problem; blank lines aside; a numbered item's
   later lines are indented by spaces), at most MAX_PASTE_CHARS, and equal to the signature's text with its sha256 (N13
   starts here).
3. The parties are the signing ones: the signature is the dictation's; the signer is the dictating doctor (DS-D-21), the
   membership his, active, in the dictation's practice, and one that may dictate (a person, never the review agent:
   dictation.access.may_dictate, D-DB-7).
4. service_date and insurance are the ones lane N passes from N12's composition, with every [Edit] applied (V1-D-19),
   never the typed form as started: a date (or "YYYY-MM-DD", read as the API reads an upload's) or '' for none, and one
   of studio.jobs.INSURANCE, each refused otherwise rather than mapped.
5. One studio.intake.create_encounter(membership, user, title, service_date, insurance, text, client_key = the
   signature's UUID), the API's own call for a paste: its block nests as a savepoint here, so the encounter, revision 1
   (a paste: no file is stored), the encounter.created audit row and coding round 1 - whose ICD-10 mode release 3 fixes
   as the round is made - commit with the signature or not at all. The title is the print title (the coding text's
   first line) and the print zone's date of the signing, "Colonoscopy Report, signed 14 Jan 2027": fixed words and a
   date, no typed field (the lists show the date of service in their own column). A failure inside it - any error -
   goes on, and the sign view's transaction rolls back the signature, the files' rows and everything else: every
   failure inside hand_off first marks that transaction for rollback (transaction.set_rollback), so a caller that
   catches the error inside its block still commits nothing.
6. N13: revision 1's pasted text equals the signed text, and the document the coder will read of it
   (studio.fable.document.prepare, the coder's own) has the signed text's sha256. Only then the DictationLink row
   (the dictation, the signature, the revision, the text's sha256) is written, here and nowhere else.

It returns the revision. It imports studio.intake, studio.jobs and studio.fable.document, and edits none of them; it
logs nothing, and the rows it writes hold ids, hashes and fixed words only.
"""
from __future__ import annotations

import hashlib
import re
from datetime import date, datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction

from studio import intake, jobs
from studio import models as studio_models
from studio.fable import document as fable_document

from . import access, printzone
from .models import DictationLink
from .render import note_document

REFUSED_TEXT = 'The signed note could not be sent for coding, so nothing was signed. Try again.'
# the one date form the API reads (studio.api._DATE): date.fromisoformat alone also reads a basic or week date
_DATE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
TITLE_MAX = 160  # studio.models.Encounter.title


class HandOffRefused(Exception):
    """The hand-off cannot make CPT Studio's document as signed: nothing is written, and the sign view's transaction
    rolls back. ``reason`` is a fixed code (never a word of the note); the doctor reads REFUSED_TEXT."""

    def __init__(self, reason: str):
        super().__init__(REFUSED_TEXT)
        self.reason = reason


def _signed_text(text, signature) -> str:
    if not isinstance(text, str) or not text.strip():
        raise HandOffRefused('no_text')
    if fable_document.canonical_text(text) != text:
        raise HandOffRefused('not_canonical')
    # each line printable as N11 prints it, after the indent note_text gives a numbered item's later lines (spaces)
    if any(line and note_document.printable_problem(line.lstrip(' ')) is not None for line in text.split('\n')):
        raise HandOffRefused('not_printable')
    if len(text) > settings.MAX_PASTE_CHARS:
        raise HandOffRefused('too_long')
    digest = hashlib.sha256(text.encode('utf-8')).hexdigest()
    if getattr(signature, 'text', None) != text or getattr(signature, 'text_sha256', None) != digest:
        raise HandOffRefused('not_the_signed_text')
    return digest


def _parties(dictation, signature, membership, user):
    state = getattr(signature, '_state', None)
    if state is None or state.adding:  # its id is a default, so an unsaved signature has one: the row must exist
        raise HandOffRefused('signature_not_saved')
    if signature.dictation_id != dictation.pk:
        raise HandOffRefused('not_this_dictation')
    if user is None or dictation.author_id != user.pk or signature.signed_by_id != user.pk:
        raise HandOffRefused('not_the_dictating_doctor')
    if membership is None or membership.user_id != user.pk or membership.workspace_id != dictation.workspace_id:
        raise HandOffRefused('not_the_practice')
    if not access.may_dictate(membership):
        raise HandOffRefused('may_not_sign')


def _service_date(value) -> str:
    """'' or "YYYY-MM-DD": a date as the API stores an upload's (studio.api._service_date's reading), else refused."""
    if value == '':
        return ''
    if isinstance(value, date) and not isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, str) and _DATE.fullmatch(value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            pass
    raise HandOffRefused('service_date')


def _insurance(value) -> str:
    if not isinstance(value, str) or value not in jobs.INSURANCE:
        raise HandOffRefused('insurance')
    return value


def _title(text: str, signature) -> str:
    """The print title (the coding text's first line) and the print zone's date of the signing."""
    title = f'{text.split(chr(10), 1)[0]}, signed {printzone.day(signature.signed_at)}'
    if len(title) > TITLE_MAX:
        raise HandOffRefused('title')
    return title


def hand_off(*, dictation, signature, text, membership, user, service_date, insurance):
    """The SourceRevision the signed ``text`` became (see the module); HandOffRefused, writing nothing, otherwise."""
    if not transaction.get_connection().in_atomic_block:
        raise HandOffRefused('not_in_transaction')
    try:
        return _hand_off(dictation, signature, text, membership, user, service_date, insurance)
    except BaseException:
        # any failure dooms the signing transaction, even when a caller catches it inside its block: the signature and
        # its files never commit without the document they became
        transaction.set_rollback(True)
        raise


def _hand_off(dictation, signature, text, membership, user, service_date, insurance):
    digest = _signed_text(text, signature)
    _parties(dictation, signature, membership, user)
    service, insured = _service_date(service_date), _insurance(insurance)
    title = _title(text, signature)
    try:
        encounter = intake.create_encounter(membership=membership, user=user, title=title, service_date=service,
                                            insurance=insured, text=text, client_key=signature.pk)
    except (intake.DuplicateUpload, intake.UploadKeyRefused):
        raise HandOffRefused('encounter_exists') from None
    except ValidationError:
        raise HandOffRefused('refused_by_intake') from None
    except jobs.Refused:
        raise HandOffRefused('refused_by_coding') from None
    revision = encounter.current_revision
    if revision is None or revision.number != 1 or revision.kind != studio_models.SourceRevision.PASTE \
            or revision.source_file_id is not None or revision.pasted_text != text:
        raise HandOffRefused('revision_differs')
    if fable_document.prepare(revision).sha256 != digest:
        raise HandOffRefused('coded_document_differs')
    DictationLink.objects.create(dictation=dictation, signature=signature, revision=revision, text_sha256=digest)
    return revision
