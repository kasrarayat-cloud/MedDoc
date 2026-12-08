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

A LETTER IS NEVER CODED (D562; SPEC 3.7, 1.4), ON EVERY PATH TO THE HAND-OFF. hand_off itself refuses a note whose signed
draft's template is not coded (HandOffRefused 'not_coded', writing nothing), read under the caller's transaction for
the signature's own draft by coded() - lane T's goes_to_coding as lane N's sign reads it (only a false value, a
letter's, is not coded). So the sign view (which calls it only for a coded template), the waiting pass of a paused
practice, the departed doctor's pass and every later tick's retry all meet the same refusal before intake is asked for
anything. The waiting pass selects only notes signed in a coded template besides: coded_refs() reads which released
templates are coded from the library's ledger - a fixed list, never a snapshot of the signed notes, so a letter signed
while a tick runs is never among them (SIGN2-1 of round 2: the set was read from the signed notes once, and a letter
signed after that read was handed off, coded and charged) - and lane A's detail (`coding_waits`) takes only a coded
template's notes, so the page never says a letter's coding waits.

A DEPARTED DOCTOR'S NOTE IS STILL CODED (the lead's ruling, D584; laneINT2/MERGE-TEMPLATES.md). A signed note whose coding
waits and whose doctor is no longer an active member of its practice who may dictate (access.may_dictate: he left, his
membership or his account was turned off, or he is a viewer now) is handed off under the practice's longest-standing
active owner as the requester (longest_standing_owner: an owner membership that may dictate - active, a person's active
account - the earliest made, by created_at and then id), the original signer recorded beside it: the signature stays his
(its signed_by, the signature line in the text), and the dictation.handed_off row names both by id (requester, signer:
ids, which the console keeps for the operator's record and never shows beside an event, studio.console.DETAIL_KEYS).
It is charged like any upload, under the same billing rules: intake bills the practice, and while its uploads are paused
the note waits (billing never blocks the signature, made long before). With no active owner the note waits outside the
pass, with one plain line on the console (NO_OWNER, written once by hand_off_waiting), and is handed off once the
practice has one. hand_off takes such a requester only when told (departed=True: the waiting pass alone, never the sign
view) and checks it: the doctor's own membership may not dictate, and the requester is that owner.
"""
from __future__ import annotations

import hashlib
import re
from datetime import date, datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import CharField, Exists, Min, OuterRef, Q
from django.db.models.fields.json import KT
from django.db.models.functions import Cast

import logging

from studio import audit, billing, intake, jobs
from studio import specialty as studio_specialty
from studio import models as studio_models
from studio.fable import document as fable_document

from . import access, library, printzone
from .models import Dictation, DictationLink, NoteEdit, NoteSignature
from .note.schema import field
from .render import note_document

log = logging.getLogger(__name__)
WAITING_BATCH = 20  # the waiting hand-offs a tick tries at most
# D584: the console line of a note whose doctor may no longer dictate, in a practice with no active owner
NO_OWNER = 'dictation.coding_no_owner'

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


def _parties(dictation, signature, membership, user, departed=False):
    state = getattr(signature, '_state', None)
    if state is None or state.adding:  # its id is a default, so an unsaved signature has one: the row must exist
        raise HandOffRefused('signature_not_saved')
    if signature.dictation_id != dictation.pk:
        raise HandOffRefused('not_this_dictation')
    if departed:
        _departed_parties(dictation, signature, membership, user)
        return
    if user is None or dictation.author_id != user.pk or signature.signed_by_id != user.pk:
        raise HandOffRefused('not_the_dictating_doctor')
    if membership is None or membership.user_id != user.pk or membership.workspace_id != dictation.workspace_id:
        raise HandOffRefused('not_the_practice')
    if not access.may_dictate(membership):
        raise HandOffRefused('may_not_sign')


def _departed_parties(dictation, signature, membership, user):
    """D584's parties: the signer is still the dictating doctor, who may no longer dictate in the practice, and the
    requester is that practice's longest-standing active owner."""
    if user is None or dictation.author_id is None or signature.signed_by_id != dictation.author_id:
        raise HandOffRefused('not_the_dictating_doctor')
    if access.may_dictate(own_membership(dictation)):
        raise HandOffRefused('doctor_may_dictate')  # he has not departed: the hand-off is his own
    owner = longest_standing_owner(dictation.workspace_id)
    if owner is None or membership is None or membership.pk != owner.pk or membership.user_id != user.pk:
        raise HandOffRefused('not_the_owner')


def own_membership(dictation):
    """The dictating doctor's membership in the dictation's practice, or None."""
    return (studio_models.Membership.objects.select_related('user', 'workspace')
            .filter(user_id=dictation.author_id, workspace_id=dictation.workspace_id).first())


def longest_standing_owner(workspace_id):
    """The practice's longest-standing active owner (D584): of its owner memberships that may act - active, a person's
    active account (access.may_dictate) - the earliest made (created_at, then id); None when it has none."""
    owners = (studio_models.Membership.objects.select_related('user', 'workspace')
              .filter(workspace_id=workspace_id, active=True, role=studio_models.Membership.OWNER)
              .order_by('created_at', 'pk'))
    return next((owner for owner in owners if access.may_dictate(owner)), None)


def requester(dictation) -> tuple:
    """(membership, departed): whom a waiting note's hand-off is made under - its doctor's own membership while he may
    dictate (departed False); else, D584, the practice's longest-standing active owner (departed True), None when the
    practice has no active owner."""
    own = own_membership(dictation)
    if access.may_dictate(own):
        return own, False
    return longest_standing_owner(dictation.workspace_id), True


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


def hand_off(*, dictation, signature, text, membership, user, service_date, insurance, departed=False):
    """The SourceRevision the signed ``text`` became (see the module); HandOffRefused, writing nothing, otherwise.
    ``departed`` (the waiting pass alone, D584): the requester is the practice's longest-standing active owner, not the
    doctor who signed."""
    if not transaction.get_connection().in_atomic_block:
        raise HandOffRefused('not_in_transaction')
    try:
        return _hand_off(dictation, signature, text, membership, user, service_date, insurance, departed)
    except CodingWaits:
        raise  # billing's pause: intake's savepoint wrote nothing, and the signature commits without its document yet
    except BaseException:
        # any failure dooms the signing transaction, even when a caller catches it inside its block: the signature and
        # its files never commit without the document they became
        transaction.set_rollback(True)
        raise


def _coded_note(signature):
    """Refuse ('not_coded') a signature whose draft's template is not coded: a letter (SPEC 3.7, D562), or a template that
    cannot be loaded (coded()'s fail-closed reading). Read from the signature's own draft, inside the caller's
    transaction, so no path to the hand-off - the sign view, the waiting pass, the departed doctor's pass, a later tick's
    retry - hands off a letter whatever it read before."""
    from .models import NoteDraft
    draft = NoteDraft.objects.filter(pk=getattr(signature, 'draft_id', None)).values_list(
        'template_id', 'template_version').first()
    if draft is None or not coded(*draft):
        raise HandOffRefused('not_coded')


def _hand_off(dictation, signature, text, membership, user, service_date, insurance, departed=False):
    digest = _signed_text(text, signature)
    _parties(dictation, signature, membership, user, departed)
    _coded_note(signature)  # the signature is saved and is this dictation's: its own draft names the template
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
    # D572's TOLD 8 (DESIGN 5.5, 9.3 (a)): a note signed on one of the practice's own note types is recorded as that
    # specialty on its first round and never checked; any other - the general set's, a removed specialty's, one that
    # cannot be loaded (None) - is checked like a paste, in the coding job after this transaction commits: the doctor's
    # signature is never held up by the check
    studio_specialty.from_template(encounter, template_specialty(signature))
    revision = encounter.current_revision
    if revision is None or revision.number != 1 or revision.kind != studio_models.SourceRevision.PASTE \
            or revision.source_file_id is not None or revision.pasted_text != text:
        raise HandOffRefused('revision_differs')
    if fable_document.prepare(revision).sha256 != digest:
        raise HandOffRefused('coded_document_differs')
    DictationLink.objects.create(dictation=dictation, signature=signature, revision=revision, text_sha256=digest)
    return revision


def template_specialty(signature):
    """The specialty of the signed draft's template - 'general' or a Category slug (dictation.library) - or None when
    the template cannot be loaded: the specialty check's hand-off then skips it (DESIGN 9.3 (a))."""
    from .models import NoteDraft
    draft = NoteDraft.objects.filter(pk=getattr(signature, 'draft_id', None)).values_list(
        'template_id', 'template_version').first()
    if draft is None:
        return None
    try:
        return library.load(*draft).specialty
    except Exception:  # noqa: BLE001 - lane T's TemplateUnavailable, or anything else that stops the read
        return None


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


def _able_doctor():
    """The dictating doctor's membership while he may dictate: access.may_dictate's rule, the one requester() and _parties
    read, in SQL (tests/test_dictation_repair.py holds the two readers to each other)."""
    return studio_models.Membership.objects.filter(
        user_id=OuterRef('author_id'), workspace_id=OuterRef('workspace_id'), active=True,
        role__in=(studio_models.Membership.OWNER, studio_models.Membership.REVIEWER),
        user__actor_kind=studio_models.User.HUMAN, user__is_active=True)


def _able_owner():
    """An active owner of the practice: longest_standing_owner's rule in SQL (D584; held to it by
    tests/test_dictation_departed.py)."""
    return studio_models.Membership.objects.filter(
        workspace_id=OuterRef('workspace_id'), active=True, role=studio_models.Membership.OWNER,
        user__actor_kind=studio_models.User.HUMAN, user__is_active=True)


def waiting_notes():
    """The signed notes whose coding waits (no DictationLink) and can be handed off now but for billing: the practice
    open, the note's template one that is coded (a letter is never coded, so it never waits: coded(), read for the
    signed draft's template), and a requester - the dictating doctor while he may dictate, else (D584) the practice's
    longest-standing active owner. A closed practice's note, or one whose doctor may no longer dictate in a practice
    with no active owner (ownerless_notes), waits outside the pass and is handed off once that changes."""
    return _coded_signed().filter(Q(Exists(_able_doctor())) | Q(Exists(_able_owner())))


def ownerless_notes():
    """The signed notes that wait for want of a requester (D584): coded, the practice open, the doctor no longer a
    member who may dictate and no active owner to hand them off under - those not yet given their console line."""
    lined = (studio_models.AuditEvent.objects.annotate(named=KT('data__dictation'))
             .filter(event=NO_OWNER, workspace_id=OuterRef('workspace_id'),
                     named=Cast(OuterRef('pk'), output_field=CharField())))
    return _coded_signed().filter(~Exists(_able_doctor()), ~Exists(_able_owner()), ~Exists(lined))


def coded_refs() -> tuple:
    """The (id, version) of every released template whose notes are handed off to coding: coded() of each row of the
    library's ledger. A fixed list, read from the library and never from the signed notes, so what it includes cannot
    change while a pass runs; a ledger that cannot be read gives none (nothing is handed off on a guess)."""
    try:
        rows = library.read_ledger()
    except Exception:  # noqa: BLE001 - lane T's TemplateRefused, or anything else that stops the read
        return ()
    refs = []
    for ref in sorted(rows):
        template_id, _, version = ref.partition('@')
        if coded(template_id, int(version)):
            refs.append((template_id, int(version)))
    return tuple(refs)


def _coded_signed():
    """The signed notes with no DictationLink in an open practice whose signed draft's template is one of coded_refs():
    a condition of the query itself, so each evaluation of it (the practice list, each practice's turn) applies it to
    the notes as they are then - a letter signed meanwhile is never among them."""
    which = Q(pk__in=())
    for template_id, version in coded_refs():
        which |= Q(signature__draft__template_id=template_id, signature__draft__template_version=version)
    return Dictation.objects.filter(which, state=Dictation.SIGNED, link__isnull=True,
                                    workspace__closed_at__isnull=True)


def hand_off_waiting(now=None, *, limit=WAITING_BATCH) -> dict:
    """One pass of the dictation loop (FAIL-1): the signed notes whose coding waits (waiting_notes), practice by
    practice - the practice whose oldest waiting note was signed first goes first - and in each oldest signed first,
    each handed off in a transaction of its own under its dictation's lock (skip_locked): its signature's own text, its
    requester (requester(): its doctor, or D584's longest-standing active owner when he may no longer dictate), its
    coding_context, while billing admits it. Billing's pause holds every note of its practice,
    so a practice's first note that waits ends that practice's turn, nothing written; a refusal or a failure is logged by
    its fixed code or its type and tried again at a later tick. Each practice tries at most ``limit`` notes a tick and the
    pass stops once ``limit`` are handed off, so no practice's waiting notes hold another practice's (SV-1 of the review
    repair's own attack: oldest first across every practice, a paused or a closed practice's twenty held the batch for
    good). Then each note that waits for want of a requester (ownerless_notes, D584) is given its one console line, at
    most ``limit`` a tick. Counts only (the hand-offs')."""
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
    # D584: a note whose doctor may no longer dictate, in a practice with no active owner, waits with one console line
    for pk in list(ownerless_notes().order_by('signed_at', 'pk').values_list('pk', flat=True)[:limit]):
        _line_no_owner(pk)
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
            membership, departed = requester(locked)
            if membership is None:
                return ''  # no requester since the pass read the notes: it waits, with its console line (ownerless_notes)
            service, insured = coding_context(locked, signature)
            revision = hand_off(dictation=locked, signature=signature, text=signature.text, membership=membership,
                                user=membership.user, service_date=service, insurance=insured, departed=departed)
            # D584: under the owner, the original signer recorded beside the requester
            parties = {'requester': str(membership.user_id), 'signer': str(signature.signed_by_id)} if departed else {}
            audit.record(membership.workspace, 'dictation.handed_off', encounter=revision.encounter,
                         dictation=str(pk), signature=str(signature.pk), revision=str(revision.pk), waited=True,
                         **parties)
        return 'handed_off'
    except CodingWaits:
        return 'waiting'
    except HandOffRefused as refused:
        log.warning('a waiting hand-off of dictation %s was refused (%s); a later tick tries again', pk, refused.reason)
        return 'refused'
    except Exception as failed:  # noqa: BLE001 - its type only (never a message: ACC-2); a later tick tries again
        log.error('a waiting hand-off of dictation %s failed (%s); a later tick tries again', pk, type(failed).__name__)
        return 'refused'


def _line_no_owner(pk) -> bool:
    """D584: the one console line of a note that waits for want of a requester (ownerless_notes), written once under
    its dictation's lock (skip_locked): ids only. True when it wrote it."""
    try:
        with transaction.atomic():
            locked = (Dictation.objects.select_for_update(skip_locked=True, of=('self',))
                      .filter(pk=pk, state=Dictation.SIGNED).first())
            if locked is None or DictationLink.objects.filter(dictation_id=pk).exists() \
                    or studio_models.Workspace.objects.filter(pk=locked.workspace_id, closed_at__isnull=False).exists() \
                    or requester(locked)[0] is not None \
                    or studio_models.AuditEvent.objects.filter(event=NO_OWNER, data__dictation=str(pk)).exists():
                return False
            signature = NoteSignature.objects.get(dictation_id=pk)
            audit.record(locked.workspace, NO_OWNER, dictation=str(pk), signature=str(signature.pk))
        return True
    except Exception as failed:  # noqa: BLE001 - its type only (ACC-2); a later tick tries again
        log.error('the console line of dictation %s could not be written (%s); a later tick tries again', pk,
                  type(failed).__name__)
        return False
