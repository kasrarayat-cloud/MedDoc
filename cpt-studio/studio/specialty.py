"""A practice's specialties and the specialty check (the owner's D572; the build specification, DESIGN.md).

A practice codes its first specialty (Workspace.category, which an earlier release reads alone) and the specialties an
operator added on its console page (Workspace.added_specialties, one nullable list column on the workspace row, so the
session and the shell read them at no statement: tests/test_r2_viewer.py). change() is their one writer; label() names
them all ("A", "A and B", "A, B and C") wherever a page named the one specialty. An anesthesia practice stands alone
(ruling R2, the owner's D960; studio.features.mixes_anesthesia): change() never adds anesthesia to another practice
nor any specialty to an anesthesia practice, the console's card offers neither, and an added specialty that would mix
them is read as not added - and cleared by its REMOVE, the column then written as it is read (S1's refutation, SM-1).

The check runs in the code job, before the coder's first request (gate(), called by studio.jobs._code right after the
document is prepared): every path to a coded and charged document passes there - an upload's first round, a bulk
file's, a dictated note's, Review again, Retry, the answers and the automatic rounds - and it runs before a document's
first coding only (the specification's D14). Three reads (studio.fable.specialty: A the text with citations, B
the pages as printed, C a referee told only their verdicts), each sent by studio.jobs._send - the member's Stop, the
holds, the free count audited first, the ceiling, a provider slot, the run reserved before any network I/O - and kept
out of studio.jobs.PURPOSES, so they never count against the coding ceiling and never hold back a Resume, a Retry or a
switch-back. A paid read is reused for an identical request only (its sha256 carries the practice's specialties); an
unknown or paid-but-unusable read is never sent again and counts as no answer; a read refused before it answered (busy,
a hold, the document, the ceiling, a failed count) fails the round with the coder's own sentence, never charged, and a
Retry checks again. The worker stopping is read before each send and once more before a pass goes on to the coder
(ops/test_install_coding.py StopBoundTests).

A stop is a failed round (failure kind state.SPECIALTY_STOP): billing writes its $0 row and ends the hold, with no
change to studio.billing. Only a person at the practice chooses (practice_person): "Code it" is the existing guarded
Retry (studio.jobs.retry calls code_it, which records who and when on the new round, never checked), "Don't code it" is
leave() - final, never charged. A dictated note signed on one of the practice's own note types is recorded as that
specialty and not checked (from_template, the dictation hand-off's one call).

Reads A and B are asked for the date of service too where nobody typed one (_asks_date), and where both name one day
under the bulk upload's own guards it is the document's, as a typed one (_keep_date): the round is coded by it from
there on (docs/foundation/rulings/2026-12-27-cpt-studio-date-by-agents.md). The referee is never asked for one.

The record of a round's check (CodingRound.specialty_check) is content: it holds the verified words of the document,
read by an operator only through the console's content opening (card), and never written to round.error, an audit row
or a log. Its shape is version 1, every key present (null where it does not apply): v, mode, outcome, settled_by,
practice, specialty, found, quote, page, why, reads {a, b, c}, person, chosen, repeated_from."""
from __future__ import annotations

import logging
import uuid
from datetime import timezone as dt_timezone

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
from django.utils import timezone

from . import audit, bulk, dates, features, jobs, models, state
from .fable import first_reading
from .fable import specialty as fable_specialty

log = logging.getLogger(__name__)

Round, Run, Workspace = models.CodingRound, models.ProviderRun, models.Workspace
Read = fable_specialty.Read
OFF, RECORD, ON = 'off', 'record', 'on'  # settings.SPECIALTY_CHECK_MODES, read by mode() alone
MODES = (OFF, RECORD, ON)
VERSION = 1
OURS, OTHER, MIXED, UNSURE = fable_specialty.OURS, fable_specialty.OTHER, fable_specialty.MIXED, fable_specialty.UNSURE
PERSON, TEMPLATE = 'person', 'template'  # a round's record of "Code it", and of a dictated note's own note type
REPEATED = 'repeated'  # the backstop's settled_by: a stop copied onto a round made past start_round (D5)
PASSED = (OURS, PERSON, TEMPLATE)  # the outcomes after which a document is coded and never checked again
STOPS = (OTHER, MIXED, UNSURE)
NOT_CODED = 'not_coded'  # a record's chosen.choice after "Don't code it"
ADD, REMOVE = 'add', 'remove'  # the console act's two acts
STOPPING = 'the worker is stopping'  # jobs.Requeue's reason when the worker was asked to stop (F1)

# --- what a person at the practice reads (the specification, 7.1) ---------------------------------------------------
_CHOOSE = " Nothing was coded or charged. If it is your practice's document, choose Code it. If not, choose Don't code it."
_CHOOSE_PART = (' Nothing was coded or charged. To code only your part, choose Don\'t code it and upload that part on its '
                'own. To code all of it, choose Code it.')
STOP_OTHER = 'Stopped before coding: this looks like {found}, but your practice codes {practice}.' + _CHOOSE
STOP_OTHER_UNNAMED = 'Stopped before coding: this does not look like {practice}, which your practice codes.' + _CHOOSE
STOP_MIXED = ('Stopped before coding: part of this document looks like {found}, but your practice codes {practice}.'
              + _CHOOSE_PART)
STOP_MIXED_UNNAMED = ('Stopped before coding: part of this document does not look like {practice}, which your practice '
                      'codes.' + _CHOOSE_PART)
STOP_UNSURE = 'Stopped before coding: CPT Studio could not tell whether this document is {practice}.' + _CHOOSE
STOP_NO_ANSWER = 'Stopped before coding: the specialty check got no answer it could use.' + _CHOOSE
NOT_CODED_TEXT = "Not coded: your practice chose Don't code it. It is never charged. To code it, upload it again."

# --- what an operator reads (the specification, 7.6) ------------------------------------------------------------------
ADDED_DONE = ("The specialty was added. Documents checked from now on may be of it. Documents stopped before keep "
              "waiting for the practice's choice.")
REMOVED_DONE = ('The specialty was removed. Documents already coded keep their codes. Documents checked from now on are '
                'stopped if they are of it.')
# REPAIR-1, TEN-3: what the check does on this installation, as the switch reads it - the Specialties card's closing
# line and the act's notice under 'record' and 'off' (under 'on', ADDED_DONE and REMOVED_DONE: the specification, 7.6)
CHECK_LINES = {
    ON: ("Documents are checked before coding against every specialty listed here. Adding or removing one changes no "
         "document already checked: a stopped document keeps waiting for the practice's choice."),
    RECORD: ('The specialty check only records on this installation: documents are checked against every specialty '
             'listed here, and none is stopped.'),
    OFF: 'The specialty check is off on this installation: no document is checked against these specialties.',
}
_ONLY_RECORDS = 'The specialty check only records on this installation, so no document is stopped.'
_IS_OFF = 'The specialty check is off on this installation, so no document is checked.'
_KEEP_WAITING = "Documents stopped before keep waiting for the practice's choice."
_KEEP_CODES = 'Documents already coded keep their codes.'
DONE_NOTICES = {
    'specialty-added': {ON: ADDED_DONE, RECORD: f'The specialty was added. {_ONLY_RECORDS} {_KEEP_WAITING}',
                        OFF: f'The specialty was added. {_IS_OFF} {_KEEP_WAITING}'},
    'specialty-removed': {ON: REMOVED_DONE,
                          RECORD: f'The specialty was removed. {_KEEP_CODES} {_ONLY_RECORDS}',
                          OFF: f'The specialty was removed. {_KEEP_CODES} {_IS_OFF}'},
}
CHOOSE_SPECIALTY = 'Choose a specialty.'
ALREADY_CODES = 'This practice already codes {name}.'
FIRST_STAYS = "{name} is this practice's first specialty, so it stays."
DOES_NOT_CODE = 'This practice does not code {name}.'
CLOSED_PRACTICE = 'This practice is closed, so its specialties do not change.'
# ruling R2 (the owner's D960): an anesthesia practice stands alone - the act's two refusals, by which side is
# anesthesia's
ANESTHESIA_ALONE = 'An anesthesia practice codes anesthesia alone, so no other specialty is added to it.'
ANESTHESIA_OWN_PRACTICE = 'Anesthesia is coded by a practice of its own, so it is not added to another practice.'
OUTCOME_LINES = {
    (OURS, fable_specialty.AGREED): 'Belongs: the two readings agreed.',
    (OURS, fable_specialty.BY_REFEREE): 'Belongs: the referee decided.',
    OTHER: 'Stopped: looks like {found}.',
    'other-unnamed': "Stopped: looks like none of the practice's specialties.",
    MIXED: 'Stopped: part looks like {found}.',
    'mixed-unnamed': "Stopped: part looks like none of the practice's specialties.",
    UNSURE: 'Stopped: could not tell.',
    PERSON: 'Coded: {person} chose Code it, {time} UTC.',
    NOT_CODED: "Not coded: {person} chose Don't code it, {time} UTC.",
    TEMPLATE: 'From the dictation template: {name}.',
    RECORD: 'Recorded only: the check did not stop it.',
    REPEATED: 'Stopped again: the stop of coding review {number} repeated, nothing sent.',
}
READ_ROLES = (('a', "Reading 1 (the document's text)"), ('b', 'Reading 2 (the printed pages)'), ('c', 'Referee'))


def mode() -> str:
    """The check's switch (settings.SPECIALTY_CHECK, read here alone): 'off' sends nothing and every request is release
    4's; 'record' runs the check and never stops a document; 'on' stops one. A value outside MODES - which only an
    override in a test could give, settings.py refusing it at import - is refused."""
    value = getattr(settings, 'SPECIALTY_CHECK', OFF)
    if value not in MODES:
        raise ImproperlyConfigured(f'SPECIALTY_CHECK must be one of {", ".join(MODES)}, not {value!r}.')
    return value


# --- a practice's specialties -----------------------------------------------------------------------------------------

def _added(workspace) -> list:
    """The specialties ``workspace`` codes beside its first, in the order added: each a slug CPT Studio codes, never the
    first's, never twice, and never one that would mix anesthesia with another specialty (R2, by
    features.mixes_anesthesia: nothing is added to an anesthesia practice, and anesthesia to no other). change()
    writes nothing else; anything else is read as not added."""
    value = getattr(workspace, 'added_specialties', None)
    if not isinstance(value, list):
        return []  # the first alone, and nothing more of the row read (a category's name is all a one-specialty needs)
    first = workspace.category.slug
    out = []
    for slug in value:
        if (isinstance(slug, str) and slug in fable_specialty.SUBJECTS and slug != first and slug not in out
                and not features.mixes_anesthesia([first, *out, slug])):
            out.append(slug)
    return out


def _written(workspace) -> list:
    """The added specialties' column exactly as written - its string items, whatever _added makes of them - [] when it
    holds no list. Read by change() alone, so a REMOVE can clear an entry _added hides (S1's refutation, SM-1); every
    other reader reads _added."""
    value = getattr(workspace, 'added_specialties', None)
    return [slug for slug in value if isinstance(slug, str)] if isinstance(value, list) else []


def held(workspace) -> list:
    """Every specialty ``workspace`` codes: its first (its category's slug), then those added, in the order added."""
    return [workspace.category.slug, *_added(workspace)]


def names(workspace) -> list:
    """The names of held(workspace): the first's its category's own name, each added one CPT Studio's
    (fable_specialty.SUBJECTS, held equal to provision.SPECIALTIES' names)."""
    return [workspace.category.name, *(fable_specialty.SUBJECTS[slug][0] for slug in _added(workspace))]


def joined(items) -> str:
    """One name alone; two as "A and B"; three or more as "A, B and C"."""
    items = list(items)
    if len(items) < 2:
        return items[0] if items else ''
    return f'{", ".join(items[:-1])} and {items[-1]}'


def label(workspace) -> str:
    """The practice's specialties as every page names them (the session, the shell, the report, the console): its one
    name when it codes one specialty - exactly what those pages said before - else the names joined."""
    return joined(names(workspace))


def practice(workspace) -> list:
    """[(slug, name)] of the practice's specialties as the check's requests name them: in SUBJECTS order, with a slug
    CPT Studio does not code (a test's synthetic category) last, by slug - so the order of adding never changes a
    request. Names are CPT Studio's own (SUBJECTS), else the category's."""
    order = list(fable_specialty.SUBJECTS)
    pairs = {slug: fable_specialty.SUBJECTS[slug][0] for slug in _added(workspace)}
    first = workspace.category
    pairs[first.slug] = fable_specialty.SUBJECTS[first.slug][0] if first.slug in fable_specialty.SUBJECTS else first.name
    return sorted(pairs.items(), key=lambda item: ((0, order.index(item[0]), '') if item[0] in fable_specialty.SUBJECTS
                                                   else (1, 0, item[0])))


class ChangeRefused(Exception):
    """change() declined: ``message`` is the operator's sentence (the specification, 7.6), ``status`` its answer."""

    def __init__(self, message, status=409):
        super().__init__(message)
        self.message, self.status = message, status


def change(workspace, act, slug) -> list:
    """The one writer of Workspace.added_specialties (the console's act, studio.console.specialties, under provisioning's
    lock and the workspace row's NO KEY UPDATE lock): ``act`` ADD or REMOVE of ``slug``, one of CPT Studio's specialties.
    The first specialty never moves (an earlier release reads it alone). Writes the list (None when empty) and returns
    it; ChangeRefused, writing nothing, for an unknown act or slug, a closed practice, a specialty it already codes, its
    first, or one it does not code - and, by ruling R2 (the owner's D960), any specialty added to an anesthesia practice
    and anesthesia added to any other (features.mixes_anesthesia; the sentence by which side is anesthesia's,
    features.anesthesia_for). It never stops or starts anything: a document already checked keeps its outcome.

    What it writes is always the list as _added reads it, with the act applied - so any successful write normalizes the
    column, and an entry _added reads as not added (another release's, say: an earlier release's console, which knows no
    R2, adding a specialty to an anesthesia practice) leaves it with the first write. And REMOVE of such an entry -
    written in the column, hidden by _added - succeeds and writes that list, so an operator can clear it by its slug
    (S1's refutation, SM-1): it was refused as a specialty the practice does not code, and stayed for good."""
    if act not in (ADD, REMOVE) or not isinstance(slug, str) or slug not in fable_specialty.SUBJECTS:
        raise ChangeRefused(CHOOSE_SPECIALTY, 400)
    if workspace.closed_at is not None:
        raise ChangeRefused(CLOSED_PRACTICE)
    name = fable_specialty.SUBJECTS[slug][0]
    current = held(workspace)
    added = current[1:]
    if act == ADD:
        if slug in current:
            raise ChangeRefused(ALREADY_CODES.format(name=name))
        if features.mixes_anesthesia([*current, slug]):  # R2: an anesthesia practice stands alone
            raise ChangeRefused(ANESTHESIA_ALONE if features.anesthesia_for(workspace) else ANESTHESIA_OWN_PRACTICE)
        added = [*added, slug]
    else:
        if slug == current[0]:
            raise ChangeRefused(FIRST_STAYS.format(name=workspace.category.name))
        if slug not in added and slug not in _written(workspace):  # SM-1: an entry the column holds, hidden by _added
            raise ChangeRefused(DOES_NOT_CODE.format(name=name))
        added = [item for item in added if item != slug]
    Workspace.objects.filter(pk=workspace.pk).update(added_specialties=added or None)
    workspace.added_specialties = added or None
    return added


def workspace_card(workspace) -> dict:
    """The console's Specialties card (ops_workspace.html): the first specialty, each added one and the specialties that
    can still be added - never one that would mix anesthesia with another (R2), so none to an anesthesia practice - from
    the row as loaded, no statement."""
    added = _added(workspace)
    taken = {workspace.category.slug, *added}
    return {'first': workspace.category.name,
            'added': [(slug, fable_specialty.SUBJECTS[slug][0]) for slug in added],
            'addable': [(slug, name) for slug, (name, _subjects) in fable_specialty.SUBJECTS.items()
                        if slug not in taken and not features.mixes_anesthesia([*taken, slug])],  # R2
            'closed': workspace.closed_at is not None,
            'check': CHECK_LINES[mode()]}  # REPAIR-1, TEN-3: what the check does here, as the switch reads it


def done_notice(key):
    """The console act's notice ``key`` ('specialty-added' or 'specialty-removed') as the switch reads it - the
    specification's 7.6 sentence under 'on' - or None for any other key (REPAIR-1, TEN-3)."""
    return DONE_NOTICES[key][mode()] if key in DONE_NOTICES else None


# --- the record of a round's check ----------------------------------------------------------------------------------

def _iso(moment) -> str:
    return moment.astimezone(dt_timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def _record(current, outcome, settled_by, practice_slugs, *, specialty=None, found=(), quote=None, page=None, why='',
            reads=None, person=None, chosen=None, repeated_from=None) -> dict:
    """A round's record, version 1, every key present (module docstring)."""
    return {'v': VERSION, 'mode': current, 'outcome': outcome, 'settled_by': settled_by,
            'practice': list(practice_slugs), 'specialty': specialty, 'found': list(found), 'quote': quote,
            'page': page, 'why': why, 'reads': reads if reads is not None else {'a': None, 'b': None, 'c': None},
            'person': person, 'chosen': chosen, 'repeated_from': repeated_from}


def _stored(round_) -> dict:
    return round_.specialty_check if isinstance(getattr(round_, 'specialty_check', None), dict) else {}


def _passed(record, current) -> bool:
    """Whether a round's record lets its document be coded without another check, the switch reading ``current``: a
    pass, a person's "Code it" or the note type a doctor chose, in any mode; a decision made in record mode (which never
    stops) only while the switch still reads record - once it reads on, that decision's reads, already paid for, are
    decided again and their verdict applied (the independent refutation's MONEY-A and V-1: a document both reads named
    another specialty was coded and charged with the check on). Never the backstop's copy of a stop (settled_by
    REPEATED), whatever the mode it was written in: it repeats a stop and decides nothing (refutation R1)."""
    return (isinstance(record, dict) and record.get('settled_by') != REPEATED
            and (record.get('outcome') in PASSED or (record.get('mode') == RECORD and current == RECORD)))


def _recorded_stop(record) -> bool:
    """A decision made in record mode that the document is not the practice's (other, mixed or unsure): under 'on' its
    reads are decided again even on a round whose coding had begun - the round is no round "begun before the switch"
    (step 3): the check ran on it, and its verdict waits to be applied."""
    return (isinstance(record, dict) and record.get('settled_by') != REPEATED and record.get('mode') == RECORD
            and record.get('outcome') in STOPS)


def stop_text(record, workspace) -> str:
    """The stop's sentence (round.error; the specification, 7.1): the specialties named from server data, never a word
    of the document - the quote is added only where the page reads the record (studio.customer)."""
    practice_names = label(workspace)
    found = ' or '.join(fable_specialty.SUBJECTS[slug][0] for slug in record.get('found') or ()
                        if slug in fable_specialty.SUBJECTS)
    outcome = record.get('outcome')
    if outcome == OTHER:
        return (STOP_OTHER if found else STOP_OTHER_UNNAMED).format(found=found, practice=practice_names)
    if outcome == MIXED:
        return (STOP_MIXED if found else STOP_MIXED_UNNAMED).format(found=found, practice=practice_names)
    if record.get('why') == fable_specialty.NO_ANSWER:
        return STOP_NO_ANSWER
    return STOP_UNSURE.format(practice=practice_names)


def quote_of(round_):
    """(the verified words, their page or None) a stopped round shows its practice - a round failed state.SPECIALTY_STOP
    whose record names another specialty's care with words the check verified in the document - else None. Read from
    the column already loaded: no statement."""
    if round_ is None or round_.state != Round.FAILED or round_.failure_kind != state.SPECIALTY_STOP:
        return None
    record = _stored(round_)
    quote = fable_specialty.shown_quote(record.get('quote'))  # REPAIR-2, L1: never an invisible or reordering mark
    if record.get('outcome') not in (OTHER, MIXED) or quote is None:
        return None
    page = record.get('page')
    return quote, (page if type(page) is int else None)


# --- the check: the gate in the code job (the specification, 5.1) -----------------------------------------------------

class _Missing(Exception):
    """A read's outcome could not be recorded (jobs._send's ``refused`` with UNKNOWN): it may have reached the vendor,
    so it is never sent again and counts as no answer."""


def _refused(round_, kind, **_unused):
    """The check's ``refused`` for jobs._send: an outcome that could not be recorded is a missing read; a standing hold,
    the ceiling or a failed count fails the round with the coder's own sentence (jobs._fail), never charged."""
    if kind == jobs.UNKNOWN:
        raise _Missing(kind)
    jobs._fail(round_, kind)


def _missing_why(run) -> str:
    """Why a run that is never sent again counts as no answer: an outcome never known (unknown, or still marked
    sending), or a send that ended paid and unusable (declined, too long) - the same reason on the pass that sent it and
    on every pass that reuses it (REPAIR-1, V-5: a reused declined read was recorded 'unknown')."""
    return fable_specialty.UNKNOWN_RUN if run.state in (Run.UNKNOWN, Run.SENDING) else fable_specialty.UNUSABLE


def _read(job, round_, purpose, request, document, coder, slugs) -> Read:
    """One read: a paid one reused, an unknown one never sent again, else sent through jobs._send (after the worker's
    stopping is read: F1). A read whose send was refused before it answered fails the round with that run's own kind
    (jobs._settled), never charged; a Retry sends it again."""
    kept = jobs.kept_check(round_, purpose, request)
    if kept is not None and kept.state == Run.SUCCEEDED:
        run = kept
    elif kept is not None and jobs.never_again(kept):
        return Read.missing(kept, _missing_why(kept))
    else:
        if jobs.worker_stopping():
            raise jobs.Requeue(STOPPING)
        try:
            run = jobs._send(job, round_, purpose, request, coder, refused=_refused)
        except _Missing:
            return Read.missing(None, fable_specialty.UNKNOWN_RUN)
    if run.state == Run.SUCCEEDED:
        try:
            message = jobs.stored_message(run)
        except ValueError:
            return Read.missing(run, fable_specialty.UNREADABLE)
        return fable_specialty.read_answer(message, purpose=purpose, practice_slugs=slugs, document=document, run=run)
    if jobs.never_again(run):
        return Read.missing(run, _missing_why(run))
    jobs._settled(round_, run, document)  # fails the round with the run's own kind
    raise jobs.StageFailure(jobs.failure_text(jobs.FAILED))  # never reached: _settled fails a run that did not succeed


def _asks_date(encounter, round_) -> bool:
    """Whether reads A and B are asked for the date of service too (studio.fable.first_reading): none was typed, the
    document is no bulk file, whose date its own reads settle, and its round is coded with ICD-10 on. By what was typed,
    never by what stands there now: a later pass of a document they gave its date asks the same, and finds them paid."""
    values = encounter.user_values if isinstance(encounter.user_values, dict) else {}
    typed = values.get('service_date') and not isinstance(values.get(bulk.DATE_READ_KEY), dict)
    return not typed and not bulk.is_bulk(encounter) and jobs.round_icd10(round_) is not None


def _keep_date(job, round_, document, a, b) -> str:
    """Keep the date of service reads ``a`` and ``b`` agree on, by the bulk upload's own guards, rule and clock
    (studio.dates; the day of the upload): the document's, as a typed one is kept, with where it was read, and in the
    same transaction its round's (jobs.dated_context), whose coders are then asked as if it had been typed. Never over a
    date that stands there, and never once the round's first coder was paid without it (jobs._told_release would fail
    the round). The audit row's word: 'settled'; 'stands', as above; 'none', a read that did not answer or named no day;
    'apart', two days; 'refused', one day and a guard against it; 'error' - nothing here ends a round."""
    try:
        runs = [Run.objects.get(pk=read.run) if read.run else None for read in (a, b)]
        if any(run is None or run.state != Run.SUCCEEDED for run in runs):
            return 'none'
        said, seen = (jobs.stored_message(run) for run in runs)
        source, day = document.stored_block['source'], dates.today_utc(job.encounter.created_at)
        first = dates.read_answer(first_reading.date_block(said, fable_specialty.TEXT))
        second = dates.read_view(first_reading.date_block(seen, fable_specialty.PAGES))
        named = {dates.real_date(answer.get('date')) for answer in (first, second)}  # whatever a guard then says
        quote = fable_specialty.shown_quote(first.get('quote'))
        # a text's own words stand for its one page; a PDF's are proven by the API's citations of them, and it has the
        # pages its round's page check counted
        own = {'ok': True, 'pages': 1, 'plain': [source['data']], 'layout': []} if source['type'] == 'text' else {}
        first = dates.verify(first, said, own, today=day)
        second = dates.check_view(second, own or round_.page_facts or {}, today=day)
        value = dates.agreed(first, second, today=day, uploaded=day)
        if value is None:
            return 'none' if None in named else 'apart' if len(named) == 2 else 'refused'
        with transaction.atomic():
            locked = jobs._locked(job.encounter)
            values = dict(locked.user_values) if isinstance(locked.user_values, dict) else {}
            if (locked.destroyed_at is not None or values.get('service_date') or values.get(jobs.CORRECTED_DATE_KEY)
                    or jobs._reused(round_, jobs.READER) is not None):
                round_.refresh_from_db(fields=['context'])  # the date may be this round's, by another pass of it
                return 'stands'
            values.update({'service_date': value, bulk.DATE_READ_KEY: {
                'source': bulk.AGREED, 'reads': ['a', 'b'],
                'quote': quote if len(quote) <= dates.QUOTE_CHARS else f'{quote[:dates.QUOTE_CHARS]}…',
                **({} if own else {'page': first['page']}), 'runs': {'a': a.run, 'b': b.run},
                'at': timezone.now().isoformat(timespec='seconds')}})
            models.Encounter.objects.filter(pk=locked.pk).update(user_values=values, updated_at=timezone.now())
            audit.record(locked.workspace, bulk.READ_EVENT, encounter=locked, source=bulk.AGREED, reads=['a', 'b'],
                         runs=sorted((a.run, b.run)))  # never the date
            jobs._update_round(round_, context=jobs.dated_context(round_, value))
        return 'settled'
    except Exception as exc:  # noqa: BLE001 - whatever it was, the document is coded with no date; its class is logged
        log.error('round %s: its date of service was not kept (%s)', round_.pk, type(exc).__name__)
        round_.refresh_from_db(fields=['context'])  # as the database has it, whatever was set beside it
        return 'error'


def _fail_from(round_, record, workspace):
    """End ``round_`` as stopped by the check: its record's sentence, failure kind state.SPECIALTY_STOP."""
    jobs._fail(round_, state.SPECIALTY_STOP, text=stop_text(record, workspace))


def gate(job, round_, document, coder):
    """The check (the specification, 5.1), between the document's preparation and the coder's first request: returns
    to code on, or raises jobs.StageFailure (the stop, or a read refused before it answered), jobs.Requeue (the worker
    is stopping, or no provider slot) or jobs.StageCancelled (the member's Stop)."""
    current = mode()
    if current == OFF:
        return  # 1. off: every request is release 4's
    own = _stored(round_)
    # 2. the round's own record: a Resume or a requeue after it was written - but a backstop's own copy (REPEATED) is
    # repeated by step 5, with the kind it copied (a not-coded document stays not coded: refutation R1)
    if own and own.get('settled_by') != REPEATED:
        if _passed(own, current):
            return
        if own.get('outcome') in STOPS and own.get('mode') == ON and current == ON:
            # a crash came between the record and the fail: fail exactly as the decision did, sending nothing
            _fail_from(round_, own, Workspace.objects.select_related('category').get(pk=job.encounter.workspace_id))
    # 3. begun before the switch: it already has a reader run - unless the switch reads on and a decision made in record
    # mode, on this round or an earlier one, waits to be applied: the check ran on this document (REPAIR-1, V-1)
    begun = round_.reader_run_id is not None
    if begun and round_.number == 1 and (current != ON or not _recorded_stop(own)):
        return
    earlier = list(Round.objects.filter(encounter_id=round_.encounter_id, number__lt=round_.number)
                   .order_by('-number').values('number', 'state', 'failure_kind', 'error', 'specialty_check'))
    if begun and not _recorded_stop(own) and not any(_recorded_stop(row['specialty_check']) for row in earlier):
        if not any(row['state'] == Round.FAILED and row['failure_kind'] in (state.SPECIALTY_STOP,
                                                                             state.SPECIALTY_NOT_CODED)
                   for row in earlier):
            return  # (REPAIR-2, R1: after a stop or Don't code it, step 5 copies it whatever began the round)
    if (any(row['state'] == Round.DONE for row in earlier)
            or any(_passed(row['specialty_check'], current) for row in earlier)):
        return  # 4. coded before, or a pass, a person's choice or the doctor's note type before
    # 5. the backstop (D5): a round made past start_round after a stop copies the newest stop among the earlier rounds
    # - not only the newest round's, which an earlier release's Retry may have ended before any send (REPAIR-1, MONEY-B:
    # a not-coded document was decided again, its choice reopened or the document coded) - and sends nothing. Step 4
    # returned for any earlier round done or passed, so no person's choice lies between that stop and this round.
    newest = next((row for row in earlier if row['state'] == Round.FAILED
                   and row['failure_kind'] in (state.SPECIALTY_STOP, state.SPECIALTY_NOT_CODED)), None)
    if newest is not None:
        copied = newest['specialty_check'] if isinstance(newest['specialty_check'], dict) else {}
        record = _record(current, copied.get('outcome') if copied.get('outcome') in STOPS else UNSURE, REPEATED,
                         copied.get('practice') if isinstance(copied.get('practice'), list) else [])
        record.update({key: copied[key] for key in ('found', 'quote', 'page', 'why', 'reads', 'chosen') if key in copied})
        record['repeated_from'] = newest['number']
        jobs._update_round(round_, specialty_check=record)
        audit.record(job.encounter.workspace, 'specialty.checked', encounter=job.encounter, round=str(round_.pk),
                     outcome=record['outcome'], settled_by=REPEATED, mode=current, practice=record['practice'],
                     found=record['found'])
        jobs._fail(round_, newest['failure_kind'], text=newest['error'] or None)
    # 6. the practice's specialties, as the check is asked about them now
    workspace = Workspace.objects.select_related('category').get(pk=job.encounter.workspace_id)
    asked = practice(workspace)
    slugs = [slug for slug, _name in asked]
    effort = settings.SPECIALTY_CHECK_EFFORT
    asks_date = _asks_date(job.encounter, round_)
    request = first_reading.request if asks_date else fable_specialty.request

    def read(purpose, **told):
        made = request(document, purpose=purpose, practice=asked, effort=effort, model=settings.MODEL_SPECIALTY, **told)
        shown = fable_specialty.variant(document, citations=purpose != fable_specialty.PAGES)
        return _read(job, round_, purpose, made, shown, coder, slugs)
    a = read(fable_specialty.TEXT)  # 7. the two reads, one after the other
    b = read(fable_specialty.PAGES)
    decision = fable_specialty.decide(a, b)  # 8. the agreement rule; the referee only when it needs one
    c = None
    if decision.needs_referee:
        c = read(fable_specialty.REFEREE, a=a, b=b)
        decision = fable_specialty.decide(a, b, c)
    record = _record(current, decision.outcome, decision.settled_by, slugs, specialty=decision.specialty,
                     found=decision.found if decision.outcome in (OTHER, MIXED) else (),
                     quote=fable_specialty.shown_quote(decision.quote) if decision.outcome in (OTHER, MIXED) else None,
                     page=decision.page if decision.outcome in (OTHER, MIXED) else None, why=decision.why,
                     reads={'a': fable_specialty.answer_json(a), 'b': fable_specialty.answer_json(b),
                            'c': fable_specialty.answer_json(c)})
    # the date first: a pass lost after it finds both reads paid and the date standing, and writes the record
    dated = {'date': _keep_date(job, round_, document, a, b)} if asks_date else {}
    jobs._update_round(round_, specialty_check=record)  # 9. the record, then the audit row: fixed words only
    audit.record(workspace, 'specialty.checked', encounter=job.encounter, round=str(round_.pk),
                 outcome=record['outcome'], settled_by=record['settled_by'], mode=current, practice=slugs,
                 found=record['found'], **dated)
    if decision.passes or current == RECORD:
        if jobs.worker_stopping():
            raise jobs.Requeue(STOPPING)  # F1: a parked worker never goes on to the coder's two sends after a check
        return
    _fail_from(round_, record, workspace)


# --- the person's choices (the specification, 5.3) --------------------------------------------------------------------

def practice_person(encounter, user) -> bool:
    """Whether ``user`` may choose for a document the check stopped: a person's account (never an automated agent)
    holding an active owner or reviewer membership of the document's practice. One statement; none for an account
    known to be no person's."""
    if user is None or getattr(user, 'actor_kind', None) != models.User.HUMAN:
        return False
    return models.Membership.objects.filter(
        user_id=user.pk, workspace_id=encounter.workspace_id, active=True,
        role__in=(models.Membership.OWNER, models.Membership.REVIEWER), user__is_active=True,
        user__actor_kind=models.User.HUMAN).exists()


def code_it(locked, stopped, new, user):
    """"Code it": the round a person's Retry made after a stop (jobs.retry, in its transaction) carries that person's
    record - who, when, after which round - so it is never checked, and the act is audited with its actor. It starts
    nothing (jobs.retry did, inside the billing guard)."""
    stored = _stored(stopped)
    asked = stored.get('practice') if isinstance(stored.get('practice'), list) else []
    record = _record(mode(), PERSON, PERSON, asked,
                     person={'by': str(user.pk), 'at': _iso(timezone.now()), 'after': stopped.number})
    jobs._update_round(new, specialty_check=record)
    audit.record(locked.workspace, 'specialty.code_it', encounter=locked, actor=user, round=str(new.pk),
                 number=new.number, after=stopped.number)
    return new


def leave(encounter, user):
    """"Don't code it" (POST /api/encounters/<id>/not-coded): final - the stopped round's failure kind becomes
    state.SPECIALTY_NOT_CODED, its sentence NOT_CODED_TEXT, its record names who chose and when - and audited. It moves
    no money (billing reads a round's state, number and finished_at alone), so it needs no billing guard and a closed
    practice may still choose it. jobs.Refused, writing nothing: a destroyed document, a document busy, one not waiting
    for the choice, or anyone but a person at the practice. Returns the document's state now: state.NOT_CODED."""
    with transaction.atomic():
        locked = jobs._locked(encounter)
        if locked.destroyed_at is not None:
            raise jobs.Refused(jobs.DESTROYED_MESSAGE)
        if jobs.busy(locked):
            raise jobs.Refused(jobs.BUSY_MESSAGE)
        round_ = jobs.latest_round(locked)
        if round_ is None or round_.state != Round.FAILED or round_.failure_kind != state.SPECIALTY_STOP:
            raise jobs.Refused(jobs.SPECIALTY_NOT_WAITING)
        if not practice_person(locked, user):
            raise jobs.Refused(jobs.SPECIALTY_PRACTICE_ONLY)
        chosen = {'choice': NOT_CODED, 'by': str(user.pk), 'at': _iso(timezone.now())}
        jobs._update_round(round_, failure_kind=state.SPECIALTY_NOT_CODED, error=NOT_CODED_TEXT,
                           specialty_check={**_stored(round_), 'chosen': chosen})
        audit.record(locked.workspace, 'specialty.not_coded', encounter=locked, actor=user, round=str(round_.pk),
                     number=round_.number)
        return state.refresh(locked)


def from_template(encounter, slug) -> bool:
    """The dictation hand-off's one call (in the signing transaction, right after intake.create_encounter): a note
    signed on a note type of ``slug``, one of the practice's own specialties, is recorded as that specialty on its
    first round, still queued with no record, so the check never runs on it; True. Any other slug - the general set's,
    a removed specialty's, a note type that could not be loaded, None - changes nothing: False, and the note is checked
    like a paste. Two statements and one update; it never raises for its input and never holds the signature up."""
    if not isinstance(slug, str) or not slug:
        return False
    workspace = Workspace.objects.select_related('category').get(pk=encounter.workspace_id)
    if slug not in held(workspace):
        return False
    first = Round.objects.filter(encounter_id=encounter.pk, number=1, state=Round.QUEUED).first()
    if first is None or _stored(first):
        return False
    record = _record(mode(), TEMPLATE, TEMPLATE, [item for item, _name in practice(workspace)], specialty=slug)
    jobs._update_round(first, specialty_check=record)
    audit.record(workspace, 'specialty.template', encounter=encounter, round=str(first.pk), specialty=slug)
    return True


# --- the console (the specification, 5.6 and 7.6) ----------------------------------------------------------------------

def runs_of(encounter) -> list:
    """The check's runs of ``encounter``, oldest first: one statement (its foreign-key index), as bulk's date runs."""
    return list(Run.objects.filter(encounter_id=encounter.pk, purpose__in=fable_specialty.PURPOSES)
                .select_related('reconciled_by').order_by('created_at', 'pk'))


def _outcome_line(record, people) -> str:
    outcome, settled = record.get('outcome'), record.get('settled_by')
    found = ' or '.join(fable_specialty.SUBJECTS[slug][0] for slug in record.get('found') or ()
                        if slug in fable_specialty.SUBJECTS)
    chosen = record.get('chosen') if isinstance(record.get('chosen'), dict) else None
    if chosen is not None:
        return OUTCOME_LINES[NOT_CODED].format(person=people.get(chosen.get('by'), 'Someone'),
                                               time=_shown_time(chosen.get('at')))
    if settled == REPEATED:
        return OUTCOME_LINES[REPEATED].format(number=record.get('repeated_from'))
    if outcome == PERSON:
        person = record.get('person') if isinstance(record.get('person'), dict) else {}
        return OUTCOME_LINES[PERSON].format(person=people.get(person.get('by'), 'Someone'),
                                            time=_shown_time(person.get('at')))
    if outcome == TEMPLATE:
        return OUTCOME_LINES[TEMPLATE].format(name=fable_specialty.SUBJECTS.get(record.get('specialty'),
                                                                                (record.get('specialty'),))[0])
    if record.get('mode') == RECORD:
        return OUTCOME_LINES[RECORD]
    if outcome == OURS:
        return OUTCOME_LINES.get((OURS, settled), OUTCOME_LINES[(OURS, fable_specialty.AGREED)])
    if outcome in (OTHER, MIXED):
        return (OUTCOME_LINES[outcome].format(found=found) if found
                else OUTCOME_LINES[f'{outcome}-unnamed'])
    return OUTCOME_LINES[UNSURE]


def _shown_time(value) -> str:
    return value.replace('T', ' ').rstrip('Z') if isinstance(value, str) else ''


def card(rounds, *, content: bool):
    """The console's Specialty check card of a document (ops_encounter.html), from its rounds as the page read them,
    newest first: the newest round carrying a record - checked against which specialties, its outcome, who settled it,
    the three reads (role, verdict, specialty named, words verified) and who chose and when - with, for a person's
    "Code it", the stop it followed. The verified words only with the content open (``content``). None when no round
    carries a record. One statement, for the names of the people who chose, only when someone did."""
    rounds = list(rounds)
    by_number = {item.number: item for item in rounds}
    newest = next((item for item in rounds if _stored(item)), None)
    if newest is None:
        return None
    record = _stored(newest)
    stop_round = newest
    if record.get('outcome') == PERSON:
        after = (record.get('person') or {}).get('after') if isinstance(record.get('person'), dict) else None
        stop_round = by_number.get(after, newest)
    shown = _stored(stop_round)
    ids = {value.get('by') for value in (record.get('person'), record.get('chosen'), shown.get('chosen'))
           if isinstance(value, dict) and isinstance(value.get('by'), str)}
    people = {}
    if ids:
        valid = [ident for ident in ids if _uuid_text(ident)]
        people = {str(user.pk): user.label() for user in models.User.objects.filter(pk__in=valid)}
    reads = shown.get('reads') if isinstance(shown.get('reads'), dict) else {}
    rows = []
    for key, role in READ_ROLES:
        entry = reads.get(key)
        if not isinstance(entry, dict):
            continue
        slug = entry.get('practice_specialty') or entry.get('other_specialty')
        named = (fable_specialty.NONE_NAME if slug == fable_specialty.NONE
                 else fable_specialty.SUBJECTS.get(slug, (slug or '',))[0])
        rows.append({'role': role, 'verdict': entry.get('verdict') or 'no usable answer', 'named': named,
                     'verified': bool(entry.get('quote_ok')), 'why': entry.get('why') or '',
                     'sure': entry.get('sure')})
    asked = [fable_specialty.SUBJECTS.get(slug, (slug,))[0] for slug in record.get('practice') or ()]
    quote = fable_specialty.shown_quote(shown.get('quote'))  # REPAIR-2, L1: the same rule as the page's
    return {'round': newest.number, 'stop_round': stop_round.number if stop_round is not newest else None,
            'checked_against': joined(asked), 'outcome': _outcome_line(record, people),
            'stop_outcome': _outcome_line(shown, people) if stop_round is not newest else None,
            'settled_by': record.get('settled_by') or '', 'mode': record.get('mode') or '', 'reads': rows,
            'has_quote': quote is not None, 'quote': quote if content else None,
            'page': shown.get('page') if content else None}


def _uuid_text(value) -> bool:
    try:
        uuid.UUID(str(value))
    except (TypeError, ValueError, AttributeError):
        return False
    return True
