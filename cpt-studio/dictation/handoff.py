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

BILLING NEVER BLOCKS A SIGNATURE (FAIL-1 of the review repair; the owner's told default, D551: a signature is never
blocked, a dictated note's coding is charged like an upload, no separate dictation price). Under BILLING=enforce a
practice whose uploads are paused has studio.billing.check_upload refuse the document inside intake's own savepoint,
before anything of it is written: hand_off then raises CodingWaits - the one failure that does not doom the signing
transaction - and the signature and its files commit with no document yet. hand_off_waiting(), a step of the dictation
loop's every tick, hands each such signed note off once billing admits it: the same checks, the same paste of the
signature's own text, its service date and insurance re-derived from the immutable typed form and [Edit]s exactly as
lane N composed them (coding_context); intake writes its billable row as for any upload, so it is charged like one.

A LETTER IS NEVER CODED (D562; SPEC 3.7, 1.4): lane N's sign calls hand_off only for a template whose goes_to_coding is
not false (dictation.note.checks.TemplateView), so a signed letter has no DictationLink - and it is not a note whose
coding waits. coded() reads the same goes_to_coding, the same way, for the signed draft's template; waiting_notes() and
lane A's detail (`coding_waits`) take only a coded template's notes, so the dictation loop never hands a letter to
coding and the page never says a letter's coding waits.
"""
from __future__ import annotations

import hashlib
import re
from datetime import date, datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Exists, Min, OuterRef

import logging

from studio import audit, billing, intake, jobs
from studio import models as studio_models
from studio.fable import document as fable_document

from . import access, library, printzone
from .models import Dictation, DictationLink, NoteEdit, NoteSignature
from .note.schema import field
from .render import note_document

log = logging.getLogger(__name__)
WAITING_BATCH = 20  # the waiting hand-offs a tick tries at most

REFUSED_TEXT = 'The signed note could not be sent for coding, so nothing was signed. Try again.'
# the one date form the API reads (studio.api._DATE): date.fromisoformat alone also reads a basic or week date
_DATE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
TITLE_MAX = 160  # studio.models.Encounter.title


class CodingWaits(Exception):
    """Billing paused the practice's uploads (studio.billing.Refused, ``code`` its reason): nothing of the document was
    written, the signature goes on, and its coding waits for hand_off_waiting (FAIL-1)."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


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
    except CodingWaits:
        raise  # billing's pause: intake's savepoint wrote nothing, and the signature commits without its document yet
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
    except billing.Refused as paused:
        raise CodingWaits(paused.code) from None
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


def coding_context(dictation, signature) -> tuple:
    """(service_date, insurance) of a signed note, as lane N's composition gave them at signing (V1-D-19: the typed
    form as started with every [Edit] applied; dictation.note.checks, `field` acts in their order): the dictation's
    typed form and the signed draft's edits are append-only, so they read the same at any later tick."""
    from .note import checks
    typed = dict(dictation.typed or {})
    for op in NoteEdit.objects.filter(draft_id=signature.draft_id).order_by('id').values_list('op', flat=True):
        if isinstance(op, dict) and op.get('op') == 'field' and op.get('field') in checks.FIELDS:
            typed[op['field']] = op.get('value', '')
    service = typed.get('date_of_service', '')
    return (service if not checks.field_problem('date_of_service', service) else ''), typed.get('insurance', '')


def coded(template_id, version) -> bool:
    """Whether a note signed in the template ``template_id`` at ``version`` is handed off to coding: lane T's
    goes_to_coding as lane N's sign reads it (dictation.note.checks.TemplateView: only a false value is not coded - a
    letter's, signed and printed and never coded: SPEC 3.7, D562). A template that cannot be loaded reads False: no note
    is handed off on a guess that its template is coded."""
    try:
        record = library.load(template_id, version)
    except Exception:  # noqa: BLE001 - lane T's TemplateUnavailable, or anything else that stops the read
        return False
    return field(record, 'goes_to_coding') is not False


def waiting_notes():
    """The signed notes whose coding waits (no DictationLink) and can be handed off now but for billing: the practice
    open, the note's template one that is coded (a letter is never coded, so it never waits: coded(), read for the
    signed draft's template), and the dictating doctor still a member of it who may dictate - access.may_dictate's rule,
    the one _parties checks, read here in SQL (tests/test_dictation_repair.py holds the two readers to each other). A
    closed practice's note, or one whose doctor left or may no longer dictate, waits outside the pass and is handed off
    if that changes."""
    able = studio_models.Membership.objects.filter(
        user_id=OuterRef('author_id'), workspace_id=OuterRef('workspace_id'), active=True,
        role__in=(studio_models.Membership.OWNER, studio_models.Membership.REVIEWER),
        user__actor_kind=studio_models.User.HUMAN, user__is_active=True)
    notes = Dictation.objects.filter(state=Dictation.SIGNED, link__isnull=True,
                                     workspace__closed_at__isnull=True).filter(Exists(able))
    templates = set(notes.values_list('signature__draft__template_id', 'signature__draft__template_version'))
    for template_id, version in templates:
        if not coded(template_id, version):
            notes = notes.exclude(signature__draft__template_id=template_id,
                                  signature__draft__template_version=version)
    return notes


def hand_off_waiting(now=None, *, limit=WAITING_BATCH) -> dict:
    """One pass of the dictation loop (FAIL-1): the signed notes whose coding waits (waiting_notes), practice by
    practice - the practice whose oldest waiting note was signed first goes first - and in each oldest signed first,
    each handed off in a transaction of its own under its dictation's lock (skip_locked): its signature's own text, its
    doctor's membership, its coding_context, while billing admits it. Billing's pause holds every note of its practice,
    so a practice's first note that waits ends that practice's turn, nothing written; a refusal or a failure is logged by
    its fixed code or its type and tried again at a later tick. Each practice tries at most ``limit`` notes a tick and the
    pass stops once ``limit`` are handed off, so no practice's waiting notes hold another practice's (SV-1 of the review
    repair's own attack: oldest first across every practice, a paused or a closed practice's twenty held the batch for
    good). Counts only."""
    from .note import checks  # noqa: F401 - loaded before any transaction
    counts = {'handed_off': 0, 'waiting': 0, 'closed': 0, 'refused': 0}
    notes = waiting_notes()
    practices = list(notes.values('workspace_id').annotate(first=Min('signed_at'))
                     .order_by('first', 'workspace_id').values_list('workspace_id', flat=True))
    for workspace_id in practices:
        if counts['handed_off'] >= limit:
            break
        for pk in list(notes.filter(workspace_id=workspace_id).order_by('signed_at', 'pk')
                       .values_list('pk', flat=True)[:limit]):
            outcome = _hand_off_waiting(pk)
            if outcome:
                counts[outcome] += 1
            if outcome == 'waiting' or counts['handed_off'] >= limit:
                break
    return counts


def _hand_off_waiting(pk) -> str:
    """One waiting note's hand-off (hand_off_waiting): 'handed_off', 'waiting', 'closed', 'refused', or '' when another
    process holds it or has handed it off."""
    try:
        with transaction.atomic():
            locked = (Dictation.objects.select_for_update(skip_locked=True, of=('self',))
                      .filter(pk=pk, state=Dictation.SIGNED).first())
            if locked is None or DictationLink.objects.filter(dictation_id=pk).exists():
                return ''
            if studio_models.Workspace.objects.filter(pk=locked.workspace_id, closed_at__isnull=False).exists():
                return 'closed'  # closed since the pass read the notes: left as it is
            signature = NoteSignature.objects.get(dictation_id=pk)
            membership = (studio_models.Membership.objects.select_related('user', 'workspace')
                          .filter(user_id=locked.author_id, workspace_id=locked.workspace_id).first())
            if membership is None:
                raise HandOffRefused('not_the_practice')
            service, insured = coding_context(locked, signature)
            revision = hand_off(dictation=locked, signature=signature, text=signature.text, membership=membership,
                                user=membership.user, service_date=service, insurance=insured)
            audit.record(membership.workspace, 'dictation.handed_off', encounter=revision.encounter,
                         dictation=str(pk), signature=str(signature.pk), revision=str(revision.pk), waited=True)
        return 'handed_off'
    except CodingWaits:
        return 'waiting'
    except HandOffRefused as refused:
        log.warning('a waiting hand-off of dictation %s was refused (%s); a later tick tries again', pk, refused.reason)
        return 'refused'
    except Exception as failed:  # noqa: BLE001 - its type only (never a message: ACC-2); a later tick tries again
        log.error('a waiting hand-off of dictation %s failed (%s); a later tick tries again', pk, type(failed).__name__)
        return 'refused'
