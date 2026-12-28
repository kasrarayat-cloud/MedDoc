"""The written note's routes: the doctor's acts on it, another note, the check made again, and Sign (dictation.agents).

Reached through dictation/urls.py, behind the gate (dictation.access.dictation_view) and inside studio.api.api_view. Each
names only the doctor's own dictation (another doctor's or practice's is the missing one's 404, with its refused read
row), locks it, and answers ids, states, counts and sha256 values only (DS-D-41).

    note         {draft, revision, op}  one act on the note as the page drew it: an edit, the answer to a finding, "I
                                        compared it myself", a field of the header, or a change asked for in words, which
                                        the correcting agent makes. Against another draft or revision: 409, nothing kept
    write-again  {template, draft, revision}  a new note, as the same type of document or another; the one the page
                                        drew (null, null for none) stays until there is a new one
    by-hand      {template, draft, revision}  the doctor's confirmed words themselves as the document, which they go on
                                        with: no agent and no send, so nothing that stops the writer stops the doctor.
                                        Never of a visit, whose words are not the doctor's own
    check-again  {draft}                the check made once more
    sign-options {draft, revision, shown_sha256}  what the browser needs to ask the doctor's passkey for this drawing
    sign         {draft, revision, shown_sha256, passkey}  signs exactly the note the page drew, prints both files and
                                        hands the text on to coding, all in one transaction or nothing. ``passkey`` is
                                        the passkey's answer, null where a signature asks for none (dictation.passkeys)

No route here sends anything: an agent's step is a job the dictation loop runs.
"""
from __future__ import annotations

import hashlib
import logging
import re
import uuid
from contextlib import suppress

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import DatabaseError, transaction
from django.http import Http404, JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST

from studio import api as house_api
from studio import audit, file_crypto, storage
from studio.api import UNSTORABLE
from studio.fable.document import canonical_text

from . import audio_store, compose, handoff, library, passkeys, printzone, reads, views_passkeys, visit
from . import models as dm
from .agents import note as notes
from .render import note_document, note_docx, note_pdf, note_text

log = logging.getLogger(__name__)
_SHA256 = re.compile(r'[0-9a-f]{64}')

SHAPE = 'The change could not be read. Reload the page and try again.'
NOT_NOW = 'This document cannot be changed now.'
CHANGED = 'The document has changed since this page was drawn. Look at it again.'
CHANGED_SINCE = 'The document was changed since this page was drawn, so this change was not made. Look at it again.'
REFUSED = {'text': 'This text cannot be kept. Type it again, shorter or without that character.',
           'columns': f'Give every column a title of its own, at most {notes.COLUMN_CHARS} characters long.',
           'gone': 'That line is no longer in the document. Look at it again.',
           'unknown': SHAPE}
OPEN_ITEMS = 'Something in the document still waits for you before you can sign.'
NAME_TO_PRINT = 'Set the name to print before you sign.'
ATTESTATION = 'This dictation has no synthetic-data confirmation of yours, so it cannot be signed.'
AGREEMENT = 'This visit has no confirmation of yours that everyone agreed, so it cannot be signed.'
NOT_SIGNED = 'The document could not be printed and sent for coding, so nothing was signed. Try again.'
WRITING = 'The document is already being written.'
OPERATOR = 'A send of this dictation is waiting for CPT Studio to check it, so nothing more can be sent yet.'
NO_TEMPLATE = 'That kind of document is not available.'
NO_TRANSCRIPT = 'Confirm the words before the document is written.'
NO_TALK = 'The conversation has not been written down yet.'  # the same of a visit, whose words nobody confirms
NOT_FOR_A_VISIT = ('The conversation of a visit is not your own text. Try again, or dictate the note in a new '
                   'dictation.')
NO_FIRST = 'The signed document this addendum adds to was not found, so nothing was signed. Reload the page.'
IDENTITY_LINE = ('A line of the document reads exactly like its patient or date of birth line, which the text sent for coding '
                 'may not hold. Change or delete that line, then sign.')
TOO_LONG = ('This document would print on more than 30 pages, the most one can print, so nothing was signed. Make it '
            'shorter, or dictate it as two.')

# the doctor's acts, each with exactly the keys it may have besides `op` (dictation.compose: a `check` is nobody's)
ACTS = {'title': ({'text'},), 'heading': ({'section', 'text'},), 'columns': ({'section', 'cells'},),
        'line': ({'id', 'text'}, {'id', 'cells'}),
        'remove': ({'id'},), 'add': ({'section', 'text'}, {'section', 'text', 'after'}, {'section', 'cells'},
                                     {'section', 'cells', 'after'}), 'part': ({'id', 'text'},),
        'finding': ({'id', 'as'},), 'compared': (set(),), 'field': ({'field', 'value'},), 'ask': ({'text'},)}
EDITS = ('title', 'heading', 'columns', 'line')  # each may also name the `finding` it was opened from, which it answers


class _SignFailed(Exception):
    """A step after the checks could not be completed (a rendering, a file, the hand-off's text): nothing is signed."""


def _refused(message, why, **details):
    return house_api.ApiError(409, message, refusal=why, **details)


def _probed(request, dictation_id, route):
    """The one scope of every route first, outside any transaction: another's dictation is the missing one's 404 with
    its refused read row written (dictation.reads.scoped). The act then locks its own row again by id."""
    return reads.scoped(request, dictation_id, kind=reads.DETAIL, route=route)


def _own(request, dictation_id):
    """The doctor's own dictation in the practice the gate admitted, locked; else the same 404 as a missing one."""
    try:
        return dm.Dictation.objects.select_for_update(of=('self',)).get(
            pk=dictation_id, workspace_id=request.dictation_membership.workspace_id, author_id=request.user.pk)
    except (dm.Dictation.DoesNotExist, ValueError, TypeError, ValidationError):
        raise Http404() from None


def _payload(request, **kinds):
    """The request's JSON object holding exactly ``kinds``' keys, each of its type (or of one of its types); 400
    otherwise."""
    data = house_api._payload(request)
    if set(data) != set(kinds) or any(type(data[key]) not in (kind if isinstance(kind, tuple) else (kind,))
                                      for key, kind in kinds.items()):
        raise house_api.ApiError(400, SHAPE)
    return data


def _act(raw) -> dict:
    """The doctor's act as it is stored: one of ACTS with exactly its keys, each a text the database can hold or, for a
    row, the list of its cells' texts."""
    act = raw.get('op')
    keys = set(raw) - {'op'}
    texts = [cell for key in keys for cell in (raw[key] if key == 'cells' and isinstance(raw[key], list)
                                               else [raw[key]])]
    if not isinstance(act, str) or keys - ({'finding'} if act in EDITS else set()) not in ACTS.get(act, ()) or any(
            not isinstance(text, str) or UNSTORABLE.search(text) for text in texts):
        raise house_api.ApiError(400, SHAPE)
    if act == 'ask':
        try:
            return {'op': act, 'text': notes.words(raw['text'], notes.LINE_CHARS, 'the request', needed=True)}
        except notes.Unreadable:
            raise _refused(REFUSED['text'], 'text') from None
    if act == 'field':
        return {**raw, 'value': compose.tidy(raw['value'])}
    return raw


def _drawn(dictation, draft_id, revision=None):
    """The note of ``dictation`` as it stands, when it is the one the page drew: that draft and, when given, that
    revision; None where neither has one. 409 otherwise."""
    draft = compose.live_draft(dictation)
    if draft_id != (None if draft is None else draft.pk):
        raise _refused(CHANGED, 'draft')
    current = None if draft is None else compose.read(dictation, draft)
    if current is not None and revision is not None and current.revision != revision:
        raise _refused(CHANGED_SINCE, 'changed')
    return current


def _waits(dictation):
    if dictation.state != dm.Dictation.REVIEW:
        raise _refused(NOT_NOW, 'state')


def _idle(dictation):
    """Nothing of ``dictation`` is under way; 409 otherwise."""
    if (dm.DictationJob.objects.filter(dictation_id=dictation.pk, state__in=(
            dm.DictationJob.QUEUED, dm.DictationJob.RUNNING)).exists()
            or dm.DictationRun.objects.filter(dictation_id=dictation.pk, state__in=(
                dm.DictationRun.RESERVED, dm.DictationRun.SENDING)).exists()):
        raise _refused(WRITING, 'writing')


def _may_send(dictation):
    """Nothing of ``dictation`` is under way and no send of it waits for an operator (DS-D-12); 409 otherwise."""
    _idle(dictation)
    if reads.waits(dictation.pk):
        raise _refused(OPERATOR, 'unknown_run')


def _start(request, dictation, kind, **params):
    """One job of ``kind`` queued for the doctor, and ``dictation`` `writing` until the loop ends it."""
    dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.WRITING, failure_kind='',
                                                        last_change_at=timezone.now())
    return dm.DictationJob.objects.create(dictation=dictation, kind=kind, requested_by=request.user, params=params)


# --- the doctor's acts on the note ----------------------------------------------------------------------------------------

@require_POST
def note_edit(request, dictation_id):
    """POST /api/dictations/<id>/note {draft, revision, op}: one act, kept behind the draft; answers ids and counts."""
    _probed(request, dictation_id, 'note')
    data = _payload(request, draft=int, revision=int, op=dict)
    op = _act(data['op'])
    membership = request.dictation_membership
    with transaction.atomic():
        dictation = _own(request, dictation_id)
        _waits(dictation)
        current = _drawn(dictation, data['draft'], data['revision'])
        try:
            if compose.changes_given(current, op):
                raise notes.Refused('unknown')
            compose.apply(current, op)
        except notes.Refused as refused:
            raise _refused(REFUSED[str(refused)], str(refused)) from None
        job = None
        if op['op'] == 'ask':
            _may_send(dictation)
            job = _start(request, dictation, dm.DictationJob.FIX_NOTE, draft=data['draft'])
        else:
            dm.Dictation.objects.filter(pk=dictation.pk).update(failure_kind='', last_change_at=timezone.now())
        dm.NoteEdit.objects.create(draft=current.draft, op=op, created_by=request.user)
        audit.record(membership.workspace, 'dictation.note_edited', actor=request.user, dictation=str(dictation.pk),
                     draft=current.draft.pk, act=op['op'], edits=current.revision)
    return JsonResponse({'dictation': str(dictation.pk), 'draft': current.draft.pk, 'revision': current.revision,
                         'state': dm.Dictation.REVIEW if job is None else dm.Dictation.WRITING,
                         'job': None if job is None else job.pk})


@require_POST
def check_again(request, dictation_id):
    """POST /api/dictations/<id>/check-again {draft}: the checking agent reads the note as it stands once more."""
    _probed(request, dictation_id, 'check-again')
    data = _payload(request, draft=int)
    with transaction.atomic():
        dictation = _own(request, dictation_id)
        _waits(dictation)
        current = _drawn(dictation, data['draft'])
        _may_send(dictation)
        job = _start(request, dictation, dm.DictationJob.CHECK_NOTE, draft=current.draft.pk, checks=1)
        audit.record(request.dictation_membership.workspace, 'dictation.check_asked', actor=request.user,
                     dictation=str(dictation.pk), draft=current.draft.pk, job=job.pk)
    return JsonResponse({'dictation': str(dictation.pk), 'draft': current.draft.pk, 'state': dm.Dictation.WRITING,
                         'job': job.pk})


def _anew(request) -> dict:
    """What the page asks of a document made anew, {template, draft, revision}: read before the dictation is locked."""
    none = type(None)
    data = _payload(request, template=str, draft=(int, none), revision=(int, none))
    if (data['draft'] is None) != (data['revision'] is None):
        raise house_api.ApiError(400, SHAPE)
    return data


def _made_anew(request, dictation_id, data, ready, *states):
    """(the dictation, locked, with its type now ``data``'s: the one it has or another of the library; that type; whether it
    had it; the words it is written from (visit.words_of); the note the page drew, or None); 409 where none can be made now:
    only in review, failed or one of ``states``, and once it is ``ready`` (_idle or _may_send)."""
    dictation = _own(request, dictation_id)
    if dictation.state not in (dm.Dictation.REVIEW, dm.Dictation.FAILED, *states):
        raise _refused(NOT_NOW, 'state')
    transcript, _lines = visit.words_of(dictation)
    if transcript is None:
        raise _refused(NO_TALK if visit.is_visit(dictation) else NO_TRANSCRIPT, 'transcript')
    current = _drawn(dictation, data['draft'], data['revision'])
    same = data['template'] == (library.ADDENDUM.id if dictation.adds_to_id else dictation.template_id)
    kind = compose.kind_of(dictation) if same and dictation.template_id else library.find(data['template'])
    if kind is None or dictation.adds_to_id and not same:  # an addendum stays one
        raise _refused(NO_TEMPLATE, 'template')
    ready(dictation)
    dm.Dictation.objects.filter(pk=dictation.pk).update(
        template_id=kind.id, template_version=kind.version, template_sha256=kind.sha256)
    return dictation, kind, same, transcript, current


@require_POST
def write_again(request, dictation_id):
    """POST /api/dictations/<id>/write-again {template, draft, revision}: the note written anew from the same words, as
    the type it has or as another of the library; the typed header's edits go with it. The note there is stays the
    dictation's until the new one is written (dictation.agents.steps), whatever becomes of the send."""
    _probed(request, dictation_id, 'write-again')
    data = _anew(request)
    with transaction.atomic():
        dictation, kind, same, _transcript, _current = _made_anew(request, dictation_id, data, _may_send)
        job = _start(request, dictation, dm.DictationJob.WRITE_NOTE)
        audit.record(request.dictation_membership.workspace, 'dictation.write_again', actor=request.user,
                     dictation=str(dictation.pk), job=job.pk, template=kind.id, version=kind.version,
                     same_template=same, draft=data['draft'])
    return JsonResponse({'dictation': str(dictation.pk), 'state': dm.Dictation.WRITING, 'job': job.pk})


@require_POST
def by_hand(request, dictation_id):
    """POST /api/dictations/<id>/by-hand {template, draft, revision}: the doctor writes the document themself. Their
    confirmed words become it (agents.note.own_words), as the type named, in place of the note there is: a doubt still open
    about what they said goes with it, and it counts as not checked. Nothing is sent, so neither a limit reached nor a send
    whose outcome is not known keeps the doctor from it. Refused of a visit before anything else is read: what was said on
    one is not the doctor's own text."""
    if visit.is_visit(_probed(request, dictation_id, 'by-hand')):
        raise _refused(NOT_FOR_A_VISIT, 'not_for_a_visit')
    data = _anew(request)
    with transaction.atomic():
        dictation, kind, same, transcript, current = _made_anew(request, dictation_id, data, _idle, dm.Dictation.CHOOSING)
        made = notes.own_words(kind.name, transcript.text, transcript.segments)
        made['note']['title'] = compose.first_title(dictation, kind)
        draft = compose.keep(dictation, {**made, 'by_hand': True}, kind, transcript=transcript,
                             run=dm.TranscriptVersion.objects.select_related('run').filter(
                                 dictation_id=dictation.pk, kind=dm.TranscriptVersion.MACHINE).latest('id').run,
                             before=current, found=current.doubts() if current is not None else ())
        dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.REVIEW, failure_kind='',
                                                            last_change_at=timezone.now())
        audit.record(request.dictation_membership.workspace, 'dictation.by_hand', actor=request.user,
                     dictation=str(dictation.pk), draft=draft.pk, template=kind.id, version=kind.version,
                     same_template=same, replaced=data['draft'])
    return JsonResponse({'dictation': str(dictation.pk), 'state': dm.Dictation.REVIEW, 'draft': draft.pk})


# --- Sign -----------------------------------------------------------------------------------------------------------------

def _signed_text_problem(text, body, document, name) -> str:
    """'' when the coding text is exactly what the page showed under its identity lines, then the one signature line
    naming the signer, canonical and storable; else a fixed code. The renderer makes it so; this reads it back."""
    if not isinstance(text, str) or not text or canonical_text(text) != text or UNSTORABLE.search(text):
        return 'text'
    signed = document.signature_line
    if not signed or '\n' in signed or name not in signed:
        return 'signature_line'
    return '' if text == '\n'.join([*body, signed]) else 'not_shown_text'


def _answer(dictation, signature) -> dict:
    files = dm.NoteFile.objects.filter(signature_id=signature.pk).order_by('fmt')
    return {'dictation': str(dictation.pk), 'signature': str(signature.pk), 'state': dm.Dictation.SIGNED,
            'text_sha256': signature.text_sha256,
            'files': [{'id': str(each.pk), 'fmt': each.fmt, 'sha256': each.sha256, 'size': each.size}
                      for each in files]}


def _discard_files(stored):
    """Remove the files a signature stored before its transaction rolled back (no row names them); a file that cannot be
    removed is left to the dictation store's orphan sweep, and only its error's type is logged."""
    while stored:
        dictation, name = stored.pop()
        try:
            audio_store.remove_file(dictation, name)
        except Exception as failed:  # noqa: BLE001 - the orphan sweep removes it
            log.error('a note file of a refused signature could not be removed (%s)', type(failed).__name__)


def _shown(request, **kinds):
    """The drawing the page names, and what else ``kinds`` has it send; 400 otherwise."""
    shown = _payload(request, draft=int, revision=int, shown_sha256=str, **kinds)
    if not _SHA256.fullmatch(shown['shown_sha256']):
        raise house_api.ApiError(400, SHAPE)
    return shown


@require_POST
def sign_options(request, dictation_id):
    """POST /api/dictations/<id>/sign-options {draft, revision, shown_sha256}: what the browser needs to ask the doctor's
    passkey for this drawing's signature; refused as Sign is while the note cannot be signed as it is drawn. Null for
    the drawing that is signed already, by a Sign whose answer was lost: nothing is asked, and Sign answers it again."""
    _probed(request, dictation_id, 'sign-options')
    views_passkeys.counted(request)
    shown = _shown(request)
    with transaction.atomic():
        dictation = _own(request, dictation_id)
        if _signature(dictation, shown) is not None:
            return JsonResponse({'options': None})
        _ready(dictation, request.dictation_membership, request.user, shown)
    try:
        return JsonResponse({'options': passkeys.to_sign(request, dictation, shown)})
    except passkeys.Refused as why:
        raise views_passkeys.refused(why) from None


@require_POST
def sign(request, dictation_id):
    """POST /api/dictations/<id>/sign {draft, revision, shown_sha256, passkey}: sign the note the page drew, print both
    files and hand the signed text to CPT Studio's coding."""
    dictation = _probed(request, dictation_id, 'sign')
    shown = _shown(request, passkey=(dict, type(None)))
    membership = request.dictation_membership
    # counted against the upload limit, so dictation is no way around it (outside the transaction)
    house_api._limited(request, house_api.UPLOAD_MEMBER_SCOPE, request.user.pk, settings.UPLOAD_LIMIT_PER_MEMBER,
                       workspace_id=membership.workspace_id)
    passkey = None
    if dictation.state != dm.Dictation.SIGNED:  # a signed one is only answered again
        try:
            passkey = passkeys.signed_with(request, dictation, shown)
        except passkeys.Refused as why:
            raise views_passkeys.refused(why) from None
    stored, committing = [], False
    try:
        if file_crypto.enabled():
            # the practice's key, should these be its first sealed files, is made and committed before the transaction: made
            # in it, it would be held while the hand-off waits for the practice's billing account, which an upload holds
            # while it waits to make that very key. Without the site's key the printing refuses, as it does, and a note
            # signed already is answered all the same
            with suppress(storage.StoreKeyUnavailable):
                storage.seal_record(membership.workspace_id, 'key', b'')
        with transaction.atomic():
            answer = _sign(request, dictation_id, membership, shown, stored, passkey)
            committing = True  # the block's last statement: whatever raises from here is the commit
    except Exception as failed:
        if committing:
            log.error("a signature's commit failed (%s); its files are kept for the orphan sweep",
                      type(failed).__name__)
        else:
            _discard_files(stored)
        if isinstance(failed, (house_api.ApiError, Http404, DatabaseError)):
            raise
        log.error('a signature could not be completed (%s)', type(failed).__name__)
        raise house_api.ApiError(503, NOT_SIGNED, refusal='not_signed') from None
    return JsonResponse(answer)


def _ready(dictation, membership, user, shown):
    """(the note the page drew, the PrintName row it is signed under, the letterhead's PracticeDetails or None, what
    prints of it, its lines) when nothing keeps it from being signed."""
    _waits(dictation)
    if dictation.attested_at is None or dictation.attested_by_id != user.pk:
        raise _refused(ATTESTATION, 'attestation')
    if not visit.agreed(dictation):
        raise _refused(AGREEMENT, 'agreement')
    # the draft and the revision too: what the printed words do not show - the insurance, whether it is coded - signs
    # as it was drawn
    current, row = _drawn(dictation, shown['draft'], shown['revision']), compose.print_name(membership)
    still = compose.open_items(current, row.name if row is not None else '', user.get_username(), passkeys.asked(user))
    if 'name' in still:
        raise _refused(NAME_TO_PRINT, 'name_to_print')
    if still:
        raise _refused(OPEN_ITEMS, 'open', open=sorted(still))
    if dictation.adds_to_id and compose.first_locked(dictation.adds_to_id, dictation.workspace_id,
                                                     dictation.author_id) is None:
        raise _refused(NO_FIRST, 'adds_to')
    try:
        composed = compose.composition(current, row.name)
    except printzone.ZoneUnavailable:
        raise _refused(printzone.ZONE_UNAVAILABLE, 'zone') from None
    details = compose.practice_details(dictation.workspace_id)
    if note_text.shown_digest(composed, note_document.details_lines(details)) != shown['shown_sha256']:
        raise _refused(CHANGED, 'changed')
    identity, body = note_text.shown(composed)
    if set(identity).intersection(body):
        raise _refused(IDENTITY_LINE, 'identity')
    return current, row, details, composed, body


def _signature(dictation, shown):
    """The signature of ``dictation``, which must be of the drawing the page names (another tab signed another: never
    "Signed" over a text not shown, nor over an insurance shown and changed since); None while it is not signed."""
    if dictation.state != dm.Dictation.SIGNED:
        return None
    signature = dm.NoteSignature.objects.get(dictation_id=dictation.pk)
    current = compose.signed(signature)
    if current is None or (current.draft.pk, current.revision, signature.shown_sha256) != (
            shown['draft'], shown['revision'], shown['shown_sha256']):
        raise _refused(CHANGED, 'changed')
    return signature


def _sign(request, dictation_id, membership, shown, stored, passkey) -> dict:
    dictation = _own(request, dictation_id)
    signature = _signature(dictation, shown)
    if signature is not None:
        return _answer(dictation, signature)
    current, print_name, details, composed, body = _ready(dictation, membership, request.user, shown)
    try:
        passkeys.still_stands(request.user, passkey)
    except passkeys.Refused as why:
        raise views_passkeys.refused(why) from None
    signed_at = timezone.now()
    try:
        printzone.stamp(signed_at, dictation.time_zone)
    except printzone.ZoneUnavailable:
        raise _refused(printzone.ZONE_UNAVAILABLE, 'zone') from None
    # not saved yet: its id names the note (the reference both files print), its time is the signature line's
    signature = dm.NoteSignature(id=uuid.uuid4(), dictation=dictation, draft=current.draft, print_name=print_name,
                                 signed_by=request.user, signed_at=signed_at, shown_sha256=shown['shown_sha256'],
                                 passkey=passkey, practice_details=details)
    document = note_document.build(composed, signature)
    text = note_text.render(document)
    try:
        pdf = note_pdf.render(document)
    except note_pdf.TooManyPages:
        raise _refused(TOO_LONG, 'too_long') from None
    if len(text) > settings.MAX_PASTE_CHARS:
        raise _refused(TOO_LONG, 'too_long')
    problem = _signed_text_problem(text, body, document, print_name.name)
    if problem:
        raise _SignFailed(problem)
    files = []
    for fmt, content in ((dm.NoteFile.PDF, pdf), (dm.NoteFile.DOCX, note_docx.render(document))):
        made = audio_store.store_note_file(dictation, fmt, bytes(content))
        stored.append((dictation, made.name))
        files.append((fmt, made))
    signature.text, signature.text_sha256 = text, hashlib.sha256(text.encode('utf-8')).hexdigest()
    signature.save(force_insert=True)
    for fmt, made in files:
        dm.NoteFile.objects.create(
            signature=signature, fmt=fmt, stored_name=made.name, sha256=made.sha256, size=made.size,
            download_name=note_document.download_name(document, fmt),
            renderer_version=(note_pdf if fmt == dm.NoteFile.PDF else note_docx).VERSION)
    # the hand-off makes the coded document exactly as a paste of the signed text and writes the one DictationLink. A
    # letter and a schedule are signed and printed the same way and never coded. Billing never blocks a signature: while
    # the practice's uploads are paused the coding waits, and the dictation loop hands the note on when they start again
    revision, waits = None, None
    if current.coded:
        try:
            revision = handoff.hand_off(dictation=dictation, signature=signature, text=text, membership=membership,
                                        user=request.user, service_date=current.fields['date_of_service'],
                                        insurance=current.fields['insurance'])
        except handoff.CodingWaits as paused:
            waits = paused.code
    if revision is not None and (revision.pasted_text != text or not dm.DictationLink.objects.filter(
            dictation=dictation, signature=signature, revision=revision, text_sha256=signature.text_sha256).exists()):
        raise _SignFailed('hand_off')
    dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.SIGNED, failure_kind='', signed_at=signed_at,
                                                        last_change_at=signed_at)
    names = {'actor': request.user, 'dictation': str(dictation.pk), 'signature': str(signature.pk)}
    audit.record(membership.workspace, 'dictation.signed', files=len(files), **names,
                 **({'passkey': str(passkey.pk)} if passkey is not None else {}))
    if revision is not None:
        audit.record(membership.workspace, 'dictation.handed_off', encounter=revision.encounter,
                     revision=str(revision.pk), **names)
    elif waits is not None:
        audit.record(membership.workspace, 'dictation.coding_waits', billing=waits, **names)
    return _answer(dictation, signature)
