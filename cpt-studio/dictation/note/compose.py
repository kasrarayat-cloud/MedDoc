"""The composition of a note and what the review screen draws (lane N; BUILD-PLAN 2.2, 2.4; SPEC 3.6 and 3.8; V1-D-19,
V1-D-20, V1-D-21, V1-D-26).

- load(dictation, *, draft=None): the live draft (the newest NoteDraft not replaced by "Write it again") checked from
  scratch by dictation.note.checks.evaluate, from the stored answer, the confirmed transcript it was written from, the
  edit log and the decisions in the order they were made, the typed form as started with every [Edit] applied, the name
  to print in force (the latest PrintName row of the author's membership; never User.display_name), the draft's own
  template version (lane T's library.load: a version released since leaves the draft's in force) and the other enabled
  templates. Read-only. The sign view calls it again inside its transaction (N16).
- compose(dictation): the composition lane R prints (note-composition@1, in lane R's contract: the sign repair's
  DICT-R-1): `print_title`; the identity lines (Patient, Date of birth) and the header lines (Date of service, Place of
  service, Endoscopist = the name to print, Referring clinician), each {key, label, text: the value printed after its
  label}; `sections`, each with its printed `items` of `blocks` (a sentence or a fixed line, with its id) beside lane
  N's own `blocks`; `lines` (the coding text less its signature line, laid out by lane R's note_text: DICT-R-2), `text`
  and `sha256` (N12: the identity lines, then those lines: DICT-R-3), `service_date` and `insurance` for the hand-off
  (V1-D-19: with every [Edit] applied).
- review_payload(dictation): everything the review screen draws (lane A embeds it in the detail read; lane P draws it;
  DICT-R-4): `lines`, the shown text line by line (joined by LF they are `shown_text`, whose sha256 `shown_sha256` the
  Sign request carries back as {shown_sha256}: DICT-R-5), with the ids the page's acts name; `items`, every must-act
  item but the list's entries and the fit, each choice with the exact act it sends; the list unfolded, each entry with
  its positions, reason, choices and the sentences its Put it back offers; the held sentences; every flag and gap; the
  fit mark and its sentence; the identity and header lines as they print; the Sign box's three values; and the
  review's `revision` (the lead's D800 (2), after lane B's combined refutation, ACTS-R3-1): the number of acts its
  draft's log holds - his edits and decisions and the dictation loop's check results, each row append-only - which every
  act the page sends carries back, so the note route refuses an act made against a draft that has changed since. Lane B's B2
  (Auto mode, the lead's D777; BUILD-PLAN 4.4): the note type it is written in and how it was chosen (`note_type`:
  title - the picker's - print_title, choose_mode, chosen_by - chosen_by(), read from the records), and the Sign box's
  fourth and fifth, the type of an Auto pick by its picker title and its printed title when that differs (B2's repair
  WT-2, D795; each '' for a type the doctor chose).

Nothing here writes a row, a log line with text, or a file; a log line names a fixed code only.
"""
import logging
import uuid
from dataclasses import dataclass

from studio import models as house_models

from .. import access, library
from .. import models as dm
from . import checks, labels, pick
from .schema import field, table_answer

log = logging.getLogger(__name__)
REVIEW_SCHEMA = 'dictation-review@1'


class ComposeError(Exception):
    """No composition: no live draft, or a draft that cannot be checked (``reason``, a fixed code)."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


@dataclass
class Loaded:
    draft: object
    evaluation: checks.Evaluation
    print_name: object      # the PrintName row in force, or None
    membership: object
    revision: int = 0       # D800 (2): the acts the draft's log held when it was read (acts_of: edits and decisions)


def live_draft(dictation):
    """The dictation's live draft: the newest not replaced by "Write it again", or None."""
    return dm.NoteDraft.objects.filter(dictation_id=dictation.pk, replaced_at__isnull=True).order_by('-id').first()


def table_note(dictation) -> bool:
    """Whether the dictation's live draft is a table template's (note-answer@2 or @3), whose check reads its rows too: the
    check's sentences say so (D784, the lead's, in B1's repair); every other note's read as before. The lead's D833
    (B): never while a table note's rows are checked by eye (checks.AUTOMATIC_ROW_CHECK off, as it ships) - its check
    then reads no row, and its sentences are release 4.2's."""
    if not checks.AUTOMATIC_ROW_CHECK:
        return False
    stored_as = (dm.NoteDraft.objects.filter(dictation_id=dictation.pk, replaced_at__isnull=True).order_by('-id')
                 .values_list('answer__schema', flat=True).first())
    return table_answer(stored_as)


def template_record(template_id, version):
    """Lane T's record of one released template version, or None when it cannot be loaded (the draft is then
    unreadable: Try again or Discard); the cause's type is logged, never its words."""
    try:
        return library.load(template_id, version)
    except Exception as refused:  # lane T's refusal, whatever its type: nothing of the note can be checked without it
        log.warning('a note template could not be loaded (%s)', type(refused).__name__)
        return None


def other_templates(chosen_id, category) -> dict:
    """{id: print title} of the templates a practice of the category ``category`` is offered other than ``chosen_id``
    (N10, V1-D-21; D562)."""
    try:
        enabled = list(library.enabled_templates(category))
    except Exception as refused:  # without the list a named template cannot be offered: the fit stays a misfit
        log.warning('the enabled note templates could not be read (%s)', type(refused).__name__)
        return {}
    found = {}
    for record in enabled:
        template_id = field(record, 'id')
        title = field(record, 'print_title') or field(record, 'title')
        if isinstance(template_id, str) and template_id and template_id != chosen_id and isinstance(title, str):
            found[template_id] = title
    return found


def acts_of(draft) -> list:
    """The draft's edits and decisions, as checks.evaluate replays them."""
    edits = [('edit', pk, op) for pk, op in
             dm.NoteEdit.objects.filter(draft_id=draft.pk).order_by('id').values_list('id', 'op')]
    decisions = [('decision', pk, start, end, choice, data) for pk, start, end, choice, data in
                 dm.NoteDecision.objects.filter(draft_id=draft.pk).order_by('id').values_list(
                     'id', 'start', 'end', 'choice', 'data')]
    return edits + decisions


def membership_of(dictation):
    return house_models.Membership.objects.select_related('user').filter(
        user_id=dictation.author_id, workspace_id=dictation.workspace_id).first()


def print_name_of(membership):
    """The PrintName row in force for ``membership`` (the latest), or None."""
    if membership is None:
        return None
    return dm.PrintName.objects.filter(membership_id=membership.pk).order_by('-id').first()


def load(dictation, *, draft=None):
    """Loaded(draft, evaluation, print_name, membership) for the live draft (or ``draft``), or None without one."""
    draft = draft if draft is not None else live_draft(dictation)
    if draft is None:
        return None
    membership = membership_of(dictation)
    name_row = print_name_of(membership)
    author = membership.user if membership is not None else None
    workspace = (house_models.Workspace.objects.select_related('category')
                 .only('name', 'category__slug', 'added_specialties')  # HAND-2: what access.specialties reads, in one statement
                 .get(pk=dictation.workspace_id))
    transcript = dm.TranscriptVersion.objects.only('segments').get(pk=draft.transcript_id)
    # D609: a check of this draft's fixed lines queued or running (Sign waits for it)
    checking = dm.DictationJob.objects.filter(dictation_id=dictation.pk, kind=dm.DictationJob.CHECK_LINES,
                                              state__in=(dm.DictationJob.QUEUED, dm.DictationJob.RUNNING),
                                              params__draft=draft.pk).exists()
    acts = acts_of(draft)
    # lane B's B6k (the owner's D889): where this draft's table check stands - 'checking' while its job is queued or
    # running (Sign waits), 'ended' once it ended (its record read from the acts; none - the rows are not double-checked),
    # None for a draft no check was queued for (written before B6k)
    checked_by = (dm.DictationJob.objects.filter(dictation_id=dictation.pk, kind=dm.DictationJob.CHECK_TABLE,
                                                 params__draft=draft.pk).order_by('-id').values_list('state', flat=True)
                  .first())
    table_check = None if checked_by is None else 'checking' if checked_by in (dm.DictationJob.QUEUED,
                                                                                dm.DictationJob.RUNNING) else 'ended'
    # the lead's D828 (1): the labels of a table draft - its latest labels record's run, read again now (labels); the
    # lead's D833 (B): none while rows are checked by eye (the gate off: a labels record is never read)
    given = labels.for_evaluation(dictation, acts, transcript.segments) if checks.AUTOMATIC_ROW_CHECK else None
    evaluation = checks.evaluate(
        template_record(draft.template_id, draft.template_version), draft.answer, transcript.segments,
        acts=acts, typed=dictation.typed, name_to_print=name_row.name if name_row is not None else '',
        username=author.get_username() if author is not None else '',
        other_templates=other_templates(draft.template_id, access.specialties(workspace)), practice_name=workspace.name,
        checking=checking, labels=given, table_check=table_check)
    if not evaluation.readable:
        log.warning('a note draft could not be checked (%s)', evaluation.reason)
    else:
        _page_cap(dictation, draft, evaluation, name_row, author)
    # D800 (2)'s revision counts every act and record that changes what the page draws: a table check record that
    # changes nothing (lane B's B6k: Evaluation.silent_checks) leaves an act made on the drawing before it made on the
    # drawing as it still is
    return Loaded(draft=draft, evaluation=evaluation, print_name=name_row, membership=membership,
                  revision=len(acts) - (evaluation.silent_checks if evaluation.readable else 0))


def _page_cap(dictation, draft, evaluation, name_row, author):
    """LOSS-2 and the lead's D958, in ONE place - load's page-cap step, held whole by its tests (the Dictation
    refutation's refute:false-green: a test of _plain_fits alone held nothing of this condition): a table note over lane
    R's page cap prints every cell plain when that fits - its bold runs are why it was over (Evaluation.unmark, inside
    _plain_fits) - and opens its too_long item only when it is over the cap plain too, told before Sign, never a refusal
    at it; so no item ever comes from a mark. A note with no table row: nothing (its review is as it was)."""
    if evaluation.table_rows and _over_cap(dictation, draft, evaluation, name_row, author) \
            and not _plain_fits(dictation, draft, evaluation, name_row, author):
        evaluation.note_too_long()  # LOSS-2: told before Sign, never a refusal at it


def _over_cap(dictation, draft, evaluation, name_row, author) -> bool:
    """LOSS-2 of B1's refutation: whether a table note, as it stands, would print on more than lane R's 30 pages - its
    note document built as the Sign's (the name to print in force, the signer, now) and lane R's counting pass run on it
    alone (note_pdf.over_cap, stopped at the page past the cap). A table prints at least a line a row, so a table note
    reaches the cap far sooner than the same words as sentences; counted for a note with a table row only, so every
    other note's review is as it was. False when the document cannot be built (its other must-act items stand, and
    Sign refuses as before)."""
    from django.utils import timezone

    from ..render import note_document, note_pdf
    signature = dm.NoteSignature(id=uuid.UUID(int=0), dictation=dictation, draft=draft, print_name=name_row,
                                 signed_by=author, signed_at=timezone.now(), shown_sha256='')
    try:
        return note_pdf.over_cap(note_document.build(evaluation.composition, signature))
    except Exception as refused:  # noqa: BLE001 - not printable, no zone, no name: Sign's own refusals stand
        log.info('a table note\'s pages were not counted (%s)', type(refused).__name__)
        return False


def _plain_fits(dictation, draft, evaluation, name_row, author) -> bool:
    """The lead's D958 (release 4.5): whether a table note over the page cap prints within it with every cell plain - a
    note over the cap only because of its bold runs prints them plain (Evaluation.unmark: its digest and drawing made
    again), so a mark never opens an item. False for a note with no bold run (it is over the cap as it prints); one
    over the cap either way stays plain, its too_long item standing."""
    if not evaluation.strong_count:
        return False
    evaluation.unmark()
    return not _over_cap(dictation, draft, evaluation, name_row, author)


def compose(dictation) -> dict:
    """The note's composition (see the module); ComposeError without a live, readable draft. `open` counts what is
    still open: only the sign view decides whether that allows a signature."""
    loaded = load(dictation)
    if loaded is None:
        raise ComposeError('no_draft')
    if not loaded.evaluation.readable:
        raise ComposeError(loaded.evaluation.reason)
    return dict(loaded.evaluation.composition, open=len(loaded.evaluation.open))


def chosen_by(dictation, template_id) -> str:
    """Who chose ``template_id`` as ``dictation``'s note type (lane B's B2: the lead's D777; BUILD-PLAN 4.4, 4.5):
    checks.CHOSEN_BY_AUTO when it is an Auto dictation, a read of its type ended PICKED naming ``template_id``
    (dictation.note.pick's record: the two reads agreed on it), and every write_note job of it names that type (a job
    naming none writes in the dictation's own: dictation.note.stage) - his Change to another type queues one that
    does not, so the type is his from then on, even back to the one Auto picked, while writing it again in its own
    type keeps it Auto's; else checks.CHOSEN_BY_DOCTOR: chosen at the Dictate screen, at "Choose the note type" or by
    a Change. Ids only, from the records."""
    if dictation.choose_mode != dm.Dictation.AUTO or not template_id:
        return checks.CHOSEN_BY_DOCTOR
    records = dm.DictationJob.objects.filter(dictation_id=dictation.pk, kind=dm.DictationJob.PICK_TYPE).values_list(
        'result', flat=True)
    if not any(isinstance(record, dict) and record.get(pick.OUTCOME) == pick.PICKED
               and record.get(pick.FIRST) == template_id for record in records):
        return checks.CHOSEN_BY_DOCTOR
    for params in dm.DictationJob.objects.filter(dictation_id=dictation.pk, kind=dm.DictationJob.WRITE_NOTE) \
            .values_list('params', flat=True):
        if (params.get(pick.TEMPLATE_ID, template_id) if isinstance(params, dict) else template_id) != template_id:
            return checks.CHOSEN_BY_DOCTOR
    return checks.CHOSEN_BY_AUTO


def review_payload(dictation):
    """The detail read's review part (see the module): None before a draft exists; for a signed dictation its ids
    only (the files are lane A's reads)."""
    if dictation.state == dm.Dictation.SIGNED:
        signature = dm.NoteSignature.objects.filter(dictation_id=dictation.pk).only('id').first()
        return {'schema': REVIEW_SCHEMA, 'dictation': str(dictation.pk), 'signed': True,
                'signature': str(signature.pk) if signature is not None else ''}
    loaded = load(dictation)
    if loaded is None:
        return None
    payload = loaded.evaluation.review(choose_mode=dictation.choose_mode,
                                       chosen_by=chosen_by(dictation, loaded.draft.template_id))
    payload.update({'schema': REVIEW_SCHEMA, 'dictation': str(dictation.pk), 'draft': loaded.draft.pk,
                    'revision': loaded.revision, 'signed': False})
    return payload
