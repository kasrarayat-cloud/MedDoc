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
   membership theirs, active, in the dictation's practice, and one that may dictate (a person, never the review agent:
   dictation.access.may_dictate, D-DB-7).
4. service_date and insurance are the ones lane N passes from N12's composition, with every [Edit] applied (V1-D-19),
   never the typed form as started: a date (or "YYYY-MM-DD", read as the API reads an upload's) or '' for none, and one
   of studio.jobs.INSURANCE, each refused otherwise rather than mapped.
5. One studio.intake.create_encounter(membership, user, title, service_date, insurance, text, client_key = the
   signature's UUID), the API's own call for a paste: its block nests as a savepoint here, so the encounter, revision 1
   (a paste: no file is stored), the encounter.created audit row and coding round 1 - whose ICD-10 mode release 3 fixes
   as the round is made - commit with the signature or not at all. The title is the print title (the coding text's
   first line) and the signing's date as that text has it, "Colonoscopy Report, signed 14 Jan 2027": fixed words and a
   date, no typed field (the lists show the date of service in their own column). A failure inside it - any error -
   goes on, and the sign view's transaction rolls back the signature, the files' rows and everything else: every
   failure inside hand_off first marks that transaction for rollback (transaction.set_rollback), so a caller that
   catches the error inside its block still commits nothing.
6. N13: revision 1's pasted text equals the signed text, and the document the coder will read of it
   (studio.fable.document.prepare, the coder's own) has the signed text's sha256. Only then the DictationLink row
   (the dictation, the signature, the revision, the text's sha256) is written, here and nowhere else - but an
   addendum's, by code_with_addenda.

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

A LETTER AND A SCHEDULE ARE NEVER CODED (D562, D1304), ON EVERY PATH TO THE HAND-OFF. Whether a note is coded is what its
signed draft says it was written as (its answer's `type`: signed_type), stored when it was written and never changed, so
the page, the sign view, the waiting pass and the departed doctor's pass read one fact. An addendum (DA-18) never is,
whatever its draft says: a release before addenda writes one as any document. hand_off itself refuses a note
that is not coded (HandOffRefused 'not_coded', writing nothing), and a draft that does not say is not coded: no note is
handed off on a guess. The waiting pass selects by the same fact in SQL (_coded_signed).

A CODED NOTE IS CODED AGAIN WITH ITS ADDENDA (DA-18), when a person presses for it: code_with_addenda.

A DEPARTED DOCTOR'S NOTE IS STILL CODED (the lead's ruling, D584; laneINT2/MERGE-TEMPLATES.md). A signed note whose coding
waits and whose doctor is no longer an active member of its practice who may dictate (access.may_dictate: they left, the
membership or the account was turned off, or they are a viewer now) is handed off under the practice's longest-standing
active owner as the requester (longest_standing_owner: an owner membership that may dictate - active, a person's active
account - the earliest made, by created_at and then id), the original signer recorded beside it: the signature stays theirs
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
from django.db.models import CharField, Exists, F, Min, OuterRef, Q
from django.db.models.fields.json import KT
from django.db.models.functions import Cast

import logging

from studio import audit, billing, customer, decisions, intake, jobs, state
from studio import specialty as studio_specialty
from studio import models as studio_models
from studio.fable import document as fable_document

from . import access, compose, printzone
from .models import Dictation, DictationLink, NoteDraft, NoteSignature
from .render import note_document

log = logging.getLogger(__name__)
WAITING_BATCH = 20  # the waiting hand-offs a tick tries at most
# D584: the console line of a note whose doctor may no longer dictate, in a practice with no active owner
NO_OWNER = 'dictation.coding_no_owner'

REFUSED_TEXT = 'The signed note could not be sent for coding, so nothing was signed. Try again.'
# what a member reads when a note is not coded again with its addenda (code_with_addenda), beside the coding's own words
PERSON_ADDS = 'On real documents a person codes a note again with its addendum.'
ADDENDA_CHANGED = 'This document has changed since the page showed it, so no new coding review was started.'
ADDENDUM_CODED = 'An addendum to this note was coded as a document of its own, so it cannot be coded together with the note.'
TOGETHER_TOO_LONG = 'The note and its addenda are too long to be coded together: at most {:,} characters.'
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
        raise HandOffRefused('doctor_may_dictate')  # the doctor has not departed: the hand-off is theirs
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
    """(membership, departed): whom a waiting note's hand-off is made under - its doctor's own membership while they may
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


def _title(text: str, signature, zone) -> str:
    """The print title (the coding text's first line) and the day on which that text says it was signed: a release put back
    prints the site's, whatever the dictation's ``zone`` is. A text that names none has the signature's in that zone."""
    day = note_document.day_in(text) or printzone.day(signature.signed_at, zone)
    title = f'{text.split(chr(10), 1)[0]}, signed {day}'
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


def signed_type(draft_id) -> dict:
    """What the draft ``draft_id`` was written as (dictation.agents.steps: 'id', 'name', 'kind', 'coded', 'specialty'), {}
    when it does not say."""
    found = NoteDraft.objects.filter(pk=draft_id).values_list('answer__type', flat=True).first()
    return found if isinstance(found, dict) else {}


def coded(draft_id) -> bool:
    """Whether a note signed on the draft ``draft_id`` goes on to coding: never a letter, a schedule or an addendum, and
    never one that does not say."""
    return NoteDraft.objects.filter(pk=draft_id, answer__type__coded=True, dictation__adds_to__isnull=True).exists()


def _hand_off(dictation, signature, text, membership, user, service_date, insurance, departed=False):
    digest = _signed_text(text, signature)
    _parties(dictation, signature, membership, user, departed)
    if not coded(signature.draft_id):  # the signature is saved and is this dictation's
        raise HandOffRefused('not_coded')
    service, insured = _service_date(service_date), _insurance(insurance)
    title = _title(text, signature, dictation.time_zone)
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
    studio_specialty.from_template(encounter, signed_type(signature.draft_id).get('specialty') or None)
    revision = encounter.current_revision
    if revision is None or revision.number != 1 or revision.kind != studio_models.SourceRevision.PASTE \
            or revision.source_file_id is not None or revision.pasted_text != text:
        raise HandOffRefused('revision_differs')
    if fable_document.prepare(revision).sha256 != digest:
        raise HandOffRefused('coded_document_differs')
    DictationLink.objects.create(dictation=dictation, signature=signature, revision=revision, text_sha256=digest)
    return revision


def code_with_addenda(encounter, user, round_number, named):
    """The next coding round of a dictated note's document, which reads the note and every addendum signed to it (DA-18;
    studio.api.addenda, inside billing's restart_guard): the document's next revision, a paste of each one's signed text
    as it was signed, the note's first and the addenda's oldest first, an empty line between - nothing composed or
    marked, since an addendum's text names itself and the document it adds to. Beside it a DictationLink for each
    addendum that comes in here, which names the revision it first came in with: the document's codes are made with it
    from then on, by every later round of it too. The document is the one charged already, so nothing more is.

    ``round_number`` and ``named`` say what the page showed: its round, and the ids of the addenda its codes were made
    without. Refused when either is another by now, so two presses make one round; and as an answer is refused
    (jobs.start_round's reasons, a send that awaits an operator, a document the specialty check stopped). On real
    documents a person presses it, never the automated agent."""
    if customer.agent_on_real_documents(user):
        raise decisions.Refused(403, PERSON_ADDS)
    with transaction.atomic():
        # the document's row alone, as every start of a round takes it; what is read of it is read once the lock is held
        locked = studio_models.Encounter.objects.select_for_update().get(pk=encounter.pk)
        round_, note = state.latest_round(locked), customer.signed_note(locked)
        added = list(customer.signed_addenda(**{customer.ADDED_TO: locked.pk}).select_related('signature')
                     .annotate(coded_in=F('link__revision__encounter')))
        fresh = [one for one in added if one.coded_in != locked.pk]
        if round_ is None or round_.number != round_number:
            raise decisions.Refused(409, decisions.ROUND_CHANGED)
        if not fresh or not isinstance(named, list) or {str(one) for one in named} != {str(one.pk) for one in fresh}:
            raise decisions.Refused(409, ADDENDA_CHANGED)
        if any(one.coded_in for one in fresh):  # by a release before addenda, which coded one as any document
            raise decisions.Refused(409, ADDENDUM_CODED)
        if jobs.busy(locked):
            raise jobs.Refused(jobs.BUSY_MESSAGE)
        if jobs.awaiting_reconcile(round_):
            raise jobs.Refused(jobs.RECONCILE_FIRST)
        if round_.state == studio_models.CodingRound.FAILED and round_.failure_kind == state.SPECIALTY_STOP:
            raise jobs.Refused(jobs.SPECIALTY_CHOOSE_FIRST)  # "Code it" is a choice of its own
        signatures = [note, *(one.signature for one in added)]  # there is a note where there are addenda to it
        try:
            for signature in signatures:
                _signed_text(signature.text, signature)
        except HandOffRefused as refused:
            log.error('document %s was not coded with its addenda (%s)', locked.pk, refused.reason)
            raise jobs.Refused(refused.reason) from None
        text = '\n\n'.join(signature.text for signature in signatures)
        if len(text) > settings.MAX_PASTE_CHARS:
            raise decisions.Refused(409, TOGETHER_TOO_LONG.format(settings.MAX_PASTE_CHARS))
        before = locked.current_revision
        revision = locked.current_revision = studio_models.SourceRevision.objects.create(
            encounter=locked, number=before.number + 1, parent=before, kind=studio_models.SourceRevision.PASTE,
            pasted_text=text, synthetic_attested_by_id=before.synthetic_attested_by_id,
            synthetic_attested_at=before.synthetic_attested_at, created_by=user)
        locked.save(update_fields=['current_revision', 'updated_at'])
        for one in fresh:
            DictationLink.objects.create(dictation=one, signature=one.signature, revision=revision,
                                         text_sha256=one.signature.text_sha256)
        audit.record(locked.workspace, 'encounter.addenda_added', encounter=locked, actor=user, count=len(fresh),
                     revision=str(revision.pk), addenda=[str(one.pk) for one in fresh])
        return jobs.start_round(locked, revision, studio_models.CodingRound.RETRY, user)


def coding_context(dictation, signature) -> tuple:
    """(service_date, insurance) of a signed note, as they stood at signing (V1-D-19; compose.signed_fields)."""
    typed = compose.signed_fields(dictation, signature)
    service = typed['date_of_service']
    return (service if not compose.field_problem('date_of_service', service) else ''), typed['insurance']


def _able_doctor():
    """The dictating doctor's membership while they may dictate: access.may_dictate's rule, the one requester() and _parties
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
    open, the note one that is coded (_coded_signed), and a requester - the dictating doctor while they may dictate, else
    (D584) the practice's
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


def _coded_signed():
    """The signed notes with no DictationLink in an open practice that are coded (coded(), as a condition of the query
    itself: each evaluation applies it to the notes as they are then)."""
    return Dictation.objects.filter(signature__draft__answer__type__coded=True, state=Dictation.SIGNED,
                                    adds_to__isnull=True, link__isnull=True, workspace__closed_at__isnull=True)


def hand_off_waiting(now=None, *, limit=WAITING_BATCH) -> dict:
    """One pass of the dictation loop (FAIL-1): the signed notes whose coding waits (waiting_notes), practice by
    practice - the practice whose oldest waiting note was signed first goes first - and in each oldest signed first,
    each handed off in a transaction of its own under its dictation's lock (skip_locked): its signature's own text, its
    requester (requester(): its doctor, or D584's longest-standing active owner when they may no longer dictate), its
    coding_context, while billing admits it. Billing's pause holds every note of its practice,
    so a practice's first note that waits ends that practice's turn, nothing written; a refusal or a failure is logged by
    its fixed code or its type and tried again at a later tick. Each practice tries at most ``limit`` notes a tick and the
    pass stops once ``limit`` are handed off, so no practice's waiting notes hold another practice's (SV-1 of the review
    repair's own attack: oldest first across every practice, a paused or a closed practice's twenty held the batch for
    good). Then each note that waits for want of a requester (ownerless_notes, D584) is given its one console line, at
    most ``limit`` a tick. Counts only (the hand-offs')."""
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
