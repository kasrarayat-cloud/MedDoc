"""The note views (lane N; BUILD-PLAN 2.2; SPEC 3.6 and 3.9, DS-24; V1-D-3, V1-D-9, V1-D-19 to V1-D-21, V1-D-26).

Reached through lane A's dictation/urls.py, each wrapped as dictation.access.dictation_view(studio.api.api_view(...)):
the gate admits only a signed-in doctor for whom dictation.access.on_for holds (request.dictation_membership), and
api_view answers errors as JSON sentences. Each view names only the doctor's own dictation (another doctor's, a
viewer's or another practice's id answers the same 404 as a missing one: DS-D-36), locks it, and answers ids, states,
counts and sha256 values only (DS-D-41).

- note_edit: POST /api/dictations/<id>/note {draft, revision, op}. One act of the doctor's on the draft the page loaded,
  as the page drew it - the review's `revision` (the lead's D800 (2), after lane B's combined refutation, ACTS-R3-1):
  an act made against a draft whose log has changed since (his other act, another tab's, a check result the dictation
  loop appended) is refused 409 `changed`, appending nothing, so one act pressed twice lands once; and (lane B's B6l, the
  lead's D893 P2) while a table note's TABLE CHECK is out - its check_table job queued or running - every act is refused
  409 `checking` with its own sentence (TABLE_CHECKING_ACT; lane B's B6m, R14-VIEW-2) and - lane B's B6p, the lead's
  D912 P3 - its details' additive key `table_check` (TABLE_WAIT: the line check's refusal never carries it), appending
  nothing, so the check's record always stands
  before his acts (an older log where an act of his precedes it reads fail-closed: dictation.note.checks): an edit
  (NoteEdit: edit, delete, keep_own, delete_item, place, fact, gap, field; D609's line_keep and line_remove; and BP-10's
  keep_row (PARKED with the check over each row; while a table note's rows are checked by eye, as it ships, offered by
  the TABLE CHECK's row items alone - lane B's B6k, the owner's D889: dictation.note.checks.TABLE_CHECK), his Keep the
  row of the check's finding of that row - Delete the row
  is delete_item, and an Edit or Delete of a table's cell is a sentence's; D792's type_cell, his typed words into an empty
  cell of a row; D796's add_row, a row of his typed words at a table's end; D805's keep_stretch (PARKED with the anchored
  row rule), his Keep the row of a row the anchored row rule breaks - its exact line, its cells' words claimed where they
  were said; D811's keep_printed (PARKED with the row items), his Keep the row as printed of a row item - its exact line,
  the words its part leaves out, which stay out, and the marks it showed) or a
  decision on an entry of the list (NoteDecision, by the entry's
  positions: put_back, leave_out - the lead's D800 (1) removed keep_this_one, and one stored before it is read as not
  made), validated on the current state by dictation.note.checks.validate_op -
  an edit, a delete or a keep-as-own of a sentence an undecided entry holds is refused (409, nothing appended; V1-D-20
  point 4). Audit dictation.note_edited (counts).
- write_again: POST /api/dictations/<id>/write-again {template}. "Write it again" (V1-D-21) and "Try again" (V1-D-9): the
  live draft and every decision on it are replaced; one write_note job is queued in the same or the other enabled
  template, which lane T's stage sends once, inside the ceiling; nothing is ever sent again automatically but the one
  write again lane T's stage queues itself after an EMPTY answer (D700: dictation.note.stage, step 10). Refused while
  a job is queued or running, a run is reserved or sending, or a run's outcome is unknown and not reconciled. Audit
  dictation.write_again; an Auto dictation's (lane B's B2, BUILD-PLAN 4.5) also says whether the type it replaces
  was the one Auto's reads agreed on (`auto`: so a Change of Auto's pick is counted apart, REP:76).
- sign: POST /api/dictations/<id>/sign {shown_sha256} (DICT-R-5: the sha256 the page showed, under the name the review
  payload gives it and the signature row stores it by). One transaction under the dictation's lock: N16 recomputes
  every check from the stored draft, the edit log, the decisions and the draft's template version; refused (409,
  nothing written) while anything is open (with the PARKED check over each row on, a table row it doubted or could not
  judge, until his answer: DS-D-38 - never while a table note's rows are checked by eye, as it ships), while the fixed
  lines he chose are not checked against his dictation (D609; with the PARKED check over each row on, the table rows the
  note prints too: BP-10), the name to print is unset or fails a rule, the print zone cannot load
  (V1-D-3) or the page's sha256 is not the sha256 of what the server composes now (N12: the identity lines, the header
  lines and the body, laid out by lane R's own function: DICT-R-2, DICT-R-3); then, from lane R's note document of
  that composition and the NoteSignature being signed (its id, the PrintName row it prints, the signer, the server's
  signing time), the coding text - exactly the shown text less its identity lines, and lane R's one signature line -
  and both files, stored; the NoteSignature, the NoteFile rows (named by lane R's reference and versioned by its
  renderers), and lane R's hand-off, which checks N13 (the coded text is the signed text) and writes the one
  DictationLink - for every template but a letter, which is never coded (goes_to_coding false: SPEC 3.7, D562) and so
  writes no encounter and no link, and whose coding never waits. A dictation is signed once: a second Sign (a double
  click, another tab) answers the first signature. Billing never refuses a signature (FAIL-1 of the review repair; the
  owner's told default, D551): while the practice's uploads are paused the hand-off writes nothing and the note is
  signed with its coding waiting (dictation.coding_waits, the billing reason), which the dictation loop hands off,
  charged like an upload, once they start again. Each of the three routes first goes through lane A's one scope
  (dictation.reads.scoped), so another member's or practice's probe is the missing one's 404 with its refused
  AccessRecord (ACC-5).
"""
import hashlib
import logging
import re
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import DatabaseError, transaction
from django.http import Http404, JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST

from studio import api as house_api
from studio import audit
from studio.fable.document import canonical_text

from . import access, audio_store, handoff, library, printzone, reads
from . import models as dm
from .note import checks, compose, linecheck
from .note import labels as note_labels
from .note.schema import UNSTORABLE, field
from .render import note_document, note_docx, note_pdf, note_text

log = logging.getLogger(__name__)
_SHA256 = re.compile(r'[0-9a-f]{64}')

NOTE_NOT_WRITTEN = checks.REFUSALS['unreadable']  # V1-D-9, verbatim
NOT_NOW = 'This note cannot be changed now. Reload the page.'
CHANGED = 'The note changed since this page loaded. Reload the page and check it again.'
# D800 (2): an act made against the note as it was drawn before another act or a check result changed it - the page then
# draws the note as it now stands (it reads it again after every act) and says this
CHANGED_SINCE = ('The note changed after this page drew it, so this change was not made. Check the note as it is drawn '
                 'now, then make the change again.')
OPEN_ITEMS = 'Something in the note still needs your choice before you sign. Reload the page to see it.'
NAME_TO_PRINT = 'Set the name to print on your notes before you sign.'
ATTESTATION = 'This dictation has no synthetic-data confirmation of yours, so it cannot be signed.'
NOT_SIGNED = 'The note could not be printed and sent for coding, so nothing was signed. Try again.'
WRITING = 'The note is already being written.'
# D5FAIL-1 of round 5 (D627): the send in flight is a check's the server's bound already ended - never "being written"
CHECK_SENDS = 'The check of your lines ended, but its send has not finished. Try again when that send ends.'
OPERATOR = 'A send of this dictation is waiting for CPT Studio to check it, so nothing more can be sent yet.'
NO_TEMPLATE = 'That note type is not available.'
NO_TRANSCRIPT = 'Confirm the words before the note is written.'
IDENTITY_LINE = ('A line of the note reads exactly like its patient or date of birth line, which the text sent for coding '
                 'may not hold. Change or delete that line, then sign.')
# D609: Sign's first step is the check of the fixed lines the doctor chose against his dictation (dictation.note.linecheck)
CHECK_FIRST = 'The lines you chose are checked against your dictation before you sign. Press Sign to check them.'
CHECKING = 'The lines you chose are being checked against your dictation. Wait a moment, then sign.'
# lane B's B6k (the owner's D889): the table check of a table note's rows - a second reading of his dictation - is out
TABLE_CHECKING = ('A second reading of your dictation checks the table rows before you sign. Wait a moment, then '
                  'reload the page and sign.')
# lane B's B6m (the lead's D896 Q2, round 14's R14-VIEW-2): an act of his refused while the table check is out says so in
# its own words - that this answer was not made, and that it can be made once the check ends; never Sign's sentence
TABLE_CHECKING_ACT = ('A second reading of your dictation checks the table rows, and every answer waits for it, so this '
                      'answer was not made. Answer again when it ends.')
TABLE_CHECKING_AGAIN = ('A second reading of your dictation checks the table rows first. Wait a moment, then write it '
                        'again.')
# lane B's B6p (the lead's D912 P3, round 17's R17-IDEN-1): every 409 `checking` the TABLE check makes carries an additive
# key in its details, `table_check` - the sentence the page draws at the top of the note while it waits (the review item's
# own words) - so the page tells the table check's refusal from the LINE check's (release 4.2's own, which never carries
# it) by this key, never by the words of a message
TABLE_WAIT = checks.OTHER_MARKS[checks.TABLE_CHECKING]
NOTHING_TO_CHECK = 'This note holds no line to check.'
# LOSS-2 of B1's refutation: lane R's 30-page cap met at Sign (a table note's is a must-act item before it: compose) is
# said as what it is, never "Try again"
TOO_LONG = ('This note would print on more than 30 pages, the most one note can print, so nothing was signed. Make it '
            'shorter, or discard it and dictate it as two notes.')
# D784 (the lead's, in B1's repair): the check reads a table note's rows too (BP-10), and its sentences say so - for a
# note whose template has a table (compose.table_note), worded as the page's and the contract's; every other note's as
# before
CHECK_ROWS = {
    CHECK_FIRST: 'The table rows and any lines you chose are checked against your dictation before you sign. Press Sign '
                 'to check them.',
    CHECKING: 'The table rows and any lines you chose are being checked against your dictation. Wait a moment, then '
              'sign.',
    NOTHING_TO_CHECK: 'This note holds no table row or line to check.',
    CHECK_SENDS: 'The check of your table rows and lines ended, but its send has not finished. Try again when that send '
                 'ends.',
}


def _check_words(words, rows) -> str:
    """D784: ``words``, or their table note's wording when ``rows`` (the note's template has a table)."""
    return CHECK_ROWS.get(words, words) if rows else words


class _SignFailed(Exception):
    """A step after the checks could not be completed (a rendering, a file, the hand-off's text): nothing is signed."""


def _own(request, dictation_id, *, lock=False):
    """The doctor's own dictation in the practice the gate admitted, else the same 404 as a missing one."""
    rows = dm.Dictation.objects.all()
    if lock:
        rows = rows.select_for_update(of=('self',))
    try:
        return rows.get(pk=dictation_id, workspace_id=request.dictation_membership.workspace_id,
                        author_id=request.user.pk)
    except (dm.Dictation.DoesNotExist, ValueError, TypeError, ValidationError):
        raise Http404() from None


def _shape_error():
    return house_api.ApiError(400, checks.REFUSALS['shape'])


# --- note_edit --------------------------------------------------------------------------------------------------------

def _probe_recorded(request, dictation_id, route):
    """ACC-5 (the review repair): lane A's one scope first - another member's or practice's dictation is the missing
    one's 404 with its refused AccessRecord written, outside any transaction, so probing shows in the reads
    (dictation.reads.scoped; the contract's who_may_read, DS-10). The act then locks its own row again by id."""
    return reads.scoped(request, dictation_id, kind=reads.DETAIL, route=route)


def _waits_ended(dictation):
    """D619 (5): a check of the doctor's lines no dictation thread took up in time ends as \"could not be checked\"
    (dictation.note.linecheck.end_unclaimed) before the act reads the note - in its own transaction, outside the act's,
    so a refused act never rolls it back - and no route waits on a check without end."""
    linecheck.end_unclaimed(dictation)


@require_POST
def note_edit(request, dictation_id):
    """The doctor's edits and resolutions of the current draft, appended; answers ids and counts only."""
    # lane B's B6l (the owner's D894 (ii)): a table check lost with its job (a switch-back, a crash) is queued once more
    # before his act reads the note - in its own transaction, outside the act's - so his act then waits for it (a note
    # without a table: nothing to queue, one read)
    note_labels.requeue_lost_check(_probe_recorded(request, dictation_id, 'note'))
    data = house_api._payload(request)
    if set(data) != {'draft', 'revision', 'op'} or type(data['draft']) is not int or type(data['revision']) is not int \
            or not isinstance(data['op'], dict):
        raise _shape_error()
    membership = request.dictation_membership
    with transaction.atomic():
        dictation = _own(request, dictation_id, lock=True)
        if dictation.state != dm.Dictation.REVIEW:
            raise house_api.ApiError(409, NOT_NOW, refusal='state')
        loaded = compose.load(dictation)
        if loaded is None or loaded.draft.pk != data['draft']:
            raise house_api.ApiError(409, CHANGED, refusal='draft')
        if loaded.evaluation.table_checking:
            # lane B's B6l (the lead's D893 P2): the table check comes first - every act of his waits while it is out, as
            # Sign does, so its record always stands before them (R13-IDEN-1, R13-GATE-1, R13-VIEW-2); since lane B's B6m
            # (the lead's D896 Q2, R14-VIEW-2) in its own words (TABLE_CHECKING_ACT), and the page draws the note read
            # only and polls while the check is out, so no answer is offered then
            raise house_api.ApiError(409, TABLE_CHECKING_ACT, refusal='checking', table_check=TABLE_WAIT)
        if loaded.revision != data['revision']:  # D800 (2): made against a drawing the draft has moved past
            raise house_api.ApiError(409, CHANGED_SINCE, refusal='changed')
        try:
            kind, stored = checks.validate_op(loaded.evaluation, data['op'])
        except checks.OpRefused as refused:
            raise house_api.ApiError(409, refused.message, refusal=refused.code) from None
        now = timezone.now()
        if kind == 'decision':
            # D838 (C): with its claim rule on a table note; the lead's D862 (R): under CLAIMED (its choice in the data)
            # on a note without a table read under NOTE_CLAIM, which release 4.2's and 4.3's replay refuses
            decided = checks.decision_data(loaded.evaluation, stored)
            dm.NoteDecision.objects.create(draft=loaded.draft, start=stored['start'], end=stored['end'],
                                           choice=stored['choice'], data=decided, decided_by=request.user)
        else:
            dm.NoteEdit.objects.create(draft=loaded.draft, op=stored, created_by=request.user)
        dm.Dictation.objects.filter(pk=dictation.pk).update(last_change_at=now)
        edits = dm.NoteEdit.objects.filter(draft_id=loaded.draft.pk).count()
        decisions = dm.NoteDecision.objects.filter(draft_id=loaded.draft.pk).count()
        after = compose.load(dictation, draft=loaded.draft)
        # the lead's D885 (4) (lane B's B6j): the answer guard - an act that changed a place its answer does not name,
        # left a Leave it out's words where it named, or left the note unreadable is refused; the raise rolls the act and
        # last_change_at back (this transaction). Admission only: never at replay, and no offer is filtered
        guarded = checks.answer_guard(loaded.evaluation, after.evaluation if after is not None else None, kind, stored)
        if guarded:
            log.warning('a note act was refused by the answer guard (%s)', guarded)
            raise house_api.ApiError(409, checks.REFUSALS['unnamed'], refusal='unnamed')
        audit.record(membership.workspace, 'dictation.note_edited', actor=request.user, dictation=str(dictation.pk),
                     draft=loaded.draft.pk, act=checks.act_name(kind, stored), edits=edits,
                     decisions=decisions, open=len(after.evaluation.open))
    return JsonResponse({'dictation': str(dictation.pk), 'draft': loaded.draft.pk, 'edits': edits,
                         'decisions': decisions, 'open': len(after.evaluation.open)})


# --- write_again ------------------------------------------------------------------------------------------------------

def _enabled(template_id, category):
    """Lane T's record of the template ``template_id`` a practice of the category ``category`` is offered (D562), or
    None."""
    try:
        enabled = list(library.enabled_templates(category))
    except Exception as refused:  # no template list: nothing can be written again
        log.warning('the enabled note templates could not be read (%s)', type(refused).__name__)
        return None
    return next((record for record in enabled if field(record, 'id') == template_id), None)


@require_POST
def write_again(request, dictation_id):
    """A new note run (a paid write_note job inside the ceiling), in the same or the other template."""
    probed = _probe_recorded(request, dictation_id, 'write-again')
    _waits_ended(probed)
    data = house_api._payload(request)
    if set(data) != {'template'} or not isinstance(data['template'], str):
        raise _shape_error()
    # the practice's current specialties decide the types offered (DESIGN 9.3 (b)); D640 (1): Write it again in the
    # dictation's OWN note type stays its own to ask - at the library's current version - when the practice no longer
    # offers it (DESIGN 3.4: an operator's act never stops a dictation already started)
    record = _enabled(data['template'], access.specialties(request.dictation_membership.workspace))
    if record is None and data['template'] == getattr(probed, 'template_id', None):
        record = library.current_record(data['template'])
    version = field(record, 'version') if record is not None else None
    if record is None or type(version) is not int or version < 1:
        raise house_api.ApiError(409, NO_TEMPLATE, refusal='template')
    sha256 = field(record, 'sha256')
    membership = request.dictation_membership
    with transaction.atomic():
        dictation = _own(request, dictation_id, lock=True)
        if dictation.state not in (dm.Dictation.REVIEW, dm.Dictation.FAILED):
            raise house_api.ApiError(409, NOT_NOW, refusal='state')
        if not dm.TranscriptVersion.objects.filter(dictation_id=dictation.pk,
                                                   kind=dm.TranscriptVersion.DOCTOR).exists():
            raise house_api.ApiError(409, NO_TRANSCRIPT, refusal='transcript')
        if dm.DictationJob.objects.filter(dictation_id=dictation.pk, kind=dm.DictationJob.CHECK_LINES,
                                          state__in=(dm.DictationJob.QUEUED, dm.DictationJob.RUNNING)).exists():
            # D609: a check of the lines is out
            raise house_api.ApiError(409, _check_words(CHECKING, compose.table_note(dictation)), refusal='checking')
        if dm.DictationJob.objects.filter(dictation_id=dictation.pk, kind=dm.DictationJob.CHECK_TABLE,
                                          state__in=(dm.DictationJob.QUEUED, dm.DictationJob.RUNNING)).exists():
            # lane B's B6k: the table check is out - its own words, never "The note is already being written."
            raise house_api.ApiError(409, TABLE_CHECKING_AGAIN, refusal='checking', table_check=TABLE_WAIT)
        jobs_out = dm.DictationJob.objects.filter(dictation_id=dictation.pk,
                                                  state__in=(dm.DictationJob.QUEUED, dm.DictationJob.RUNNING)).exists()
        sends_out = set(dm.DictationRun.objects.filter(dictation_id=dictation.pk, state__in=(
            dm.DictationRun.RESERVED, dm.DictationRun.SENDING)).values_list('purpose', flat=True))
        if not jobs_out and sends_out == {dm.DictationRun.CHECK_TABLE}:  # lane B's B6k: the table check's send outlived
            # its job - never "being written"
            raise house_api.ApiError(409, TABLE_CHECKING_AGAIN, refusal='checking', table_check=TABLE_WAIT)
        if not jobs_out and sends_out == {dm.DictationRun.CHECK_LINES}:  # no check job out: its send outlived it
            raise house_api.ApiError(409, _check_words(CHECK_SENDS, compose.table_note(dictation)),
                                     refusal='check_sending')
        if jobs_out or sends_out:
            raise house_api.ApiError(409, WRITING, refusal='writing')
        if dm.DictationRun.objects.filter(dictation_id=dictation.pk, state=dm.DictationRun.UNKNOWN,
                                          reconciled_at__isnull=True).exists():
            raise house_api.ApiError(409, OPERATOR, refusal='unknown_run')
        # B2: whether the type this replaces was Auto's pick, read before anything of this act is written
        auto = ({'auto': compose.chosen_by(dictation, dictation.template_id) == checks.CHOSEN_BY_AUTO}
                if dictation.choose_mode == dm.Dictation.AUTO else {})
        now = timezone.now()
        replaced = dm.NoteDraft.objects.filter(dictation_id=dictation.pk, replaced_at__isnull=True).update(
            replaced_at=now)
        same = dictation.template_id == data['template']
        dm.Dictation.objects.filter(pk=dictation.pk).update(
            template_id=data['template'], template_version=version,
            template_sha256=sha256 if isinstance(sha256, str) and _SHA256.fullmatch(sha256) else '',
            state=dm.Dictation.WRITING, failure_kind='', last_change_at=now)
        job = dm.DictationJob.objects.create(
            dictation=dictation, kind=dm.DictationJob.WRITE_NOTE, requested_by=request.user,
            params={'template_id': data['template'], 'template_version': version})
        audit.record(membership.workspace, 'dictation.write_again', actor=request.user, dictation=str(dictation.pk),
                     job=job.pk, template=data['template'], version=version, same_template=same,
                     drafts_replaced=replaced, **auto)
    return JsonResponse({'dictation': str(dictation.pk), 'job': job.pk, 'state': dm.Dictation.WRITING})


# --- check_lines (D609) -------------------------------------------------------------------------------------------------

@require_POST
def check_lines(request, dictation_id):
    """Sign's first step (D609): one check_lines job for the live draft, which the dictation loop sends once through the
    note writer's path (dictation.note.linecheck) - the check of the fixed lines he chose (D609) - with the PARKED check
    over each row on, of each table row the note prints too (BP-10); never a row while rows are checked by eye, as it
    ships; answers the check's state. Nothing is queued while they are already checked or a check is out, or when the
    note holds nothing to check, and nothing is ever sent from here."""
    _waits_ended(_probe_recorded(request, dictation_id, 'check-lines'))
    data = house_api._payload(request)
    if set(data) != {'draft'} or type(data['draft']) is not int:
        raise _shape_error()
    membership = request.dictation_membership
    with transaction.atomic():
        dictation = _own(request, dictation_id, lock=True)
        if dictation.state != dm.Dictation.REVIEW:
            raise house_api.ApiError(409, NOT_NOW, refusal='state')
        loaded = compose.load(dictation)
        if loaded is None or loaded.draft.pk != data['draft']:
            raise house_api.ApiError(409, CHANGED, refusal='draft')
        if not loaded.evaluation.readable:
            raise house_api.ApiError(409, NOTE_NOT_WRITTEN, refusal='unreadable')
        state = loaded.evaluation.line_check['state']
        if state == 'none':
            raise house_api.ApiError(409, _check_words(NOTHING_TO_CHECK, compose.table_note(dictation)),
                                     refusal='nothing_to_check')
        job = None
        if state == 'needed':
            job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.CHECK_LINES,
                                                 requested_by=request.user, params={'draft': loaded.draft.pk})
            state = 'checking'
            audit.record(membership.workspace, 'dictation.lines_check_requested', actor=request.user,
                         dictation=str(dictation.pk), draft=loaded.draft.pk, job=job.pk,
                         lines=loaded.evaluation.line_check['lines'])
    return JsonResponse({'dictation': str(dictation.pk), 'draft': loaded.draft.pk, 'state': state,
                         'job': job.pk if job is not None else None})


# --- sign -------------------------------------------------------------------------------------------------------------

def _signed_text_problem(text, evaluation, document, name_to_print) -> str:
    """'' when lane R's coding text is exactly the text the page showed less its identity lines, then a line end and
    lane R's one signature line naming the signer (DICT-R-2; N11, N12, N13; SPEC 3.8: the coding text is
    identity-free), canonical, storable, printable and within the paste limit; else a fixed code."""
    if not isinstance(text, str) or not text:
        return 'type'
    if canonical_text(text) != text or UNSTORABLE.search(text):
        return 'canonical'
    if len(text) > settings.MAX_PASTE_CHARS:
        return 'too_long'
    signature_line = getattr(document, 'signature_line', None)
    if not isinstance(signature_line, str) or not signature_line or '\n' in signature_line \
            or name_to_print not in signature_line:
        return 'signature_line'
    if checks.unprintable(signature_line):
        return 'unprintable'
    if text != '\n'.join(evaluation.composition['lines']) + '\n' + signature_line:
        return 'not_shown_text'
    lines = set(text.split('\n'))
    if any(line.text in lines for line in evaluation.shown_lines if line.kind == note_text.IDENTITY):
        return 'identity'
    return ''


def _repeats_identity(evaluation) -> bool:
    """Whether a line the page shows below the identity lines reads exactly like one of them (lane R's coding text holds
    no identity line: note_text.render's own refusal, read here first so the doctor is told which part to change)."""
    shown = evaluation.shown_lines
    identity = {line.text for line in shown if line.kind == note_text.IDENTITY}
    return any(line.kind != note_text.IDENTITY and line.text in identity for line in shown)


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
        except Exception as failed:  # the orphan sweep removes it
            log.error('a note file of a refused signature could not be removed (%s)', type(failed).__name__)


@require_POST
def sign(request, dictation_id):
    """Sign the note the page showed (its sha256), print both files and hand the signed text to CPT Studio's coding."""
    _waits_ended(_probe_recorded(request, dictation_id, 'sign'))
    data = house_api._payload(request)
    shown = data.get('shown_sha256')
    if set(data) != {'shown_sha256'} or not isinstance(shown, str) or not _SHA256.fullmatch(shown):
        raise _shape_error()
    membership = request.dictation_membership
    # SPEC 3.9 step 1: counted against the upload limit, so dictation is no way around it (outside the transaction)
    house_api._limited(request, house_api.UPLOAD_MEMBER_SCOPE, request.user.pk, settings.UPLOAD_LIMIT_PER_MEMBER,
                       workspace_id=membership.workspace_id)
    stored, progress = [], {'committing': False}
    try:
        with transaction.atomic():
            answer = _sign(request, dictation_id, membership, shown, stored)
            progress['committing'] = True  # the block's last statement: whatever raises from here is the commit
    except (house_api.ApiError, Http404, DatabaseError) as failed:
        if not progress['committing']:
            _discard_files(stored)
        else:
            log.error('a signature\'s commit failed (%s); its files are kept for the orphan sweep',
                      type(failed).__name__)
        raise
    except Exception as failed:  # a rendering, a file or the hand-off failed: rolled back, and the doctor is told
        if not progress['committing']:
            _discard_files(stored)
        log.error('a signature could not be completed (%s)', type(failed).__name__)
        raise house_api.ApiError(503, NOT_SIGNED, refusal='not_signed') from None
    return JsonResponse(answer)


def _sign(request, dictation_id, membership, shown, stored) -> dict:
    dictation = _own(request, dictation_id, lock=True)
    if dictation.state == dm.Dictation.SIGNED:
        signature = dm.NoteSignature.objects.get(dictation_id=dictation.pk)
        if signature.shown_sha256 != shown:
            # SG-2 of the review repair's own attack: another tab signed another drawing; this one is told so, and the
            # page then shows the signed note - it never reads "Signed" over a text it did not show
            raise house_api.ApiError(409, CHANGED, refusal='changed')
        return _answer(dictation, signature)
    if dictation.state != dm.Dictation.REVIEW:
        raise house_api.ApiError(409, NOT_NOW, refusal='state')
    if dictation.attested_at is None or dictation.attested_by_id != request.user.pk:
        raise house_api.ApiError(409, ATTESTATION, refusal='attestation')
    loaded = compose.load(dictation)
    if loaded is None:
        raise house_api.ApiError(409, CHANGED, refusal='draft')
    evaluation = loaded.evaluation
    if not evaluation.readable:
        raise house_api.ApiError(409, NOTE_NOT_WRITTEN, refusal='unreadable')
    if loaded.print_name is None or checks.name_to_print_problem(loaded.print_name.name,
                                                                 request.user.get_username()):
        raise house_api.ApiError(409, NAME_TO_PRINT, refusal='name_to_print')
    if evaluation.table_checking:  # lane B's B6k (the owner's D889): Sign waits for the table check, said as it is
        raise house_api.ApiError(409, TABLE_CHECKING, refusal='checking', table_check=TABLE_WAIT)
    if evaluation.open:
        raise house_api.ApiError(409, OPEN_ITEMS, refusal='open', open=len(evaluation.open))
    if evaluation.line_check['state'] == 'checking':
        raise house_api.ApiError(409, _check_words(CHECKING, compose.table_note(dictation)), refusal='checking')
    if evaluation.line_check['state'] == 'needed':  # D609: every fixed line is checked first (the page's Sign asks)
        raise house_api.ApiError(409, _check_words(CHECK_FIRST, compose.table_note(dictation)), refusal='check_lines')
    if evaluation.sha256 != shown:
        raise house_api.ApiError(409, CHANGED, refusal='changed')
    signed_at = timezone.now()
    try:
        printzone.stamp(signed_at)
    except printzone.ZoneUnavailable:
        raise house_api.ApiError(409, printzone.ZONE_UNAVAILABLE, refusal='zone') from None
    # N12 as lane R prints it: the same composition's shown text, now under the printable rule build applies. Nothing
    # is open, so it is the text above by construction; anything else is a check of ours lane R's would refuse. Release
    # 4.5 (the lead's D958): the digest is lane R's ONE digest of what is signed - the shown text, and the bold runs its
    # cells print when there are any (note_text.shown_digest), the very function the review's shown_sha256 is made by
    try:
        printed = note_text.shown_digest(evaluation.composition)
    except note_document.NotPrintable:
        raise _SignFailed('n11') from None
    if printed != shown:
        raise _SignFailed('n12')
    if _repeats_identity(evaluation):
        # SG-5 of the review repair's own attack: lane R's coding text refuses it (note_text.render), which was a 503
        # "Try again" at every Sign with nothing on the page naming the line
        raise house_api.ApiError(409, IDENTITY_LINE, refusal='identity')
    # lane R's contract (note_document.build; lane R's NEEDS item 2): the NoteSignature being signed, not saved yet -
    # its id names the note (the reference both files print and their names carry), its PrintName row the
    # endoscopist and signature lines, its signer the username the name may not be, its time the signature line's
    signature = dm.NoteSignature(id=uuid.uuid4(), dictation=dictation, draft=loaded.draft,
                                 print_name=loaded.print_name, signed_by=request.user, signed_at=signed_at,
                                 shown_sha256=shown)
    document = note_document.build(evaluation.composition, signature)
    try:
        pdf = note_pdf.render(document)
    except note_pdf.TooManyPages:
        raise house_api.ApiError(409, TOO_LONG, refusal='too_long') from None
    rendered = {dm.NoteFile.PDF: pdf, dm.NoteFile.DOCX: note_docx.render(document)}
    text = note_text.render(document)
    problem = _signed_text_problem(text, evaluation, document, loaded.print_name.name)
    if problem:
        raise _SignFailed(problem)
    files = []
    for fmt in (dm.NoteFile.PDF, dm.NoteFile.DOCX):
        content = rendered[fmt]
        if not isinstance(content, (bytes, bytearray)) or not content:
            raise _SignFailed(fmt)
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
    # lane R's hand-off makes the coded document exactly as a paste of the signed text, checks N13 and writes the
    # one DictationLink itself (its one-to-one refuses a second). A letter is never coded (SPEC 3.7; the template's
    # goes_to_coding false, D562): it is signed and printed the same way, no encounter or link is written, and its
    # coding never waits. Billing never blocks the signature (FAIL-1; the owner's told default, D551): while the
    # practice's uploads are paused, the hand-off writes nothing and its coding waits - the dictation loop hands it off,
    # charged like an upload, once they start again
    revision, waits = None, None
    if evaluation.template.goes_to_coding:
        try:
            revision = handoff.hand_off(dictation=dictation, signature=signature, text=text, membership=membership,
                                        user=request.user, service_date=evaluation.composition['service_date'],
                                        insurance=evaluation.composition['insurance'])
        except handoff.CodingWaits as paused:
            waits = paused.code
    if revision is not None:
        if getattr(revision, 'pasted_text', None) != text:
            raise _SignFailed('n13')
        if not dm.DictationLink.objects.filter(dictation=dictation, signature=signature, revision=revision,
                                               text_sha256=signature.text_sha256).exists():
            raise _SignFailed('link')
    dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.SIGNED, signed_at=signed_at,
                                                        last_change_at=signed_at)
    audit.record(membership.workspace, 'dictation.signed', actor=request.user, dictation=str(dictation.pk),
                 signature=str(signature.pk), files=len(files))
    if revision is not None:
        audit.record(membership.workspace, 'dictation.handed_off', encounter=revision.encounter, actor=request.user,
                     dictation=str(dictation.pk), signature=str(signature.pk), revision=str(revision.pk))
    elif waits is not None:
        audit.record(membership.workspace, 'dictation.coding_waits', actor=request.user, dictation=str(dictation.pk),
                     signature=str(signature.pk), billing=waits)
    return _answer(dictation, signature)
