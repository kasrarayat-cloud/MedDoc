"""Customer exports (BUILD-SPEC 8): the physician PDF report, cpt-studio-customer-export@3 - @4 when it carries release
3's content (below) - made from the encounter's latest coding round, and the approved report also as an Excel file
(owner direction D437, 2026-11-26).

- draft: every code line of the round with its status, units, modifiers, reason, the second check's verdict, its
  question and its quotes with their pages, and any current decision; then the round's questions and documentation
  notes.
- approved: only the lines whose current decision is approve and whose status is ready or needs_review (FIX-SPEC 1;
  customer.approved_lines), each with who approved it, their kind (human or agent) and when.
Units or modifiers the coding review did not give read "not given" - never a number or "none" it did not write.

The PDF is the doctor's report (owner directions of 2026-11-21): drawn from the snapshot below by studio.physician_report
and studio.physician_pdf (searchable text, embedded fonts, US Letter). The approved report is also made as an Excel file
(D437, amending D388 for Excel only; a draft never is): studio.physician_xlsx lays it out from the same report object the
approved PDF is drawn from, so it carries the same lines and values, and refuses a shape it cannot carry exactly. A new
export is made only as MADE says (makes); TXT and CSV exports made before 2026-11-21 are records: they stay stored,
listed and downloadable exactly as made (CONTENT_TYPES still names their types); none is made again. Each export is
stored once as an immutable ExportArtifact (fmt 'pdf' or 'xlsx') with its sha256 and one export.created audit row - an
Excel file's names its writer (physician_xlsx.writer, D-X-29: the round's own, the lead's D1152) - and served as it
was made. ExportArtifact.fmt's declared choices name only txt and csv; they are not a database constraint, and
widening them would be a field migration the installer refuses. A file that cannot be made is refused (NotMade)
before anything is stored: no empty or partial file is ever saved or served.

Release 1, C5: a request for a report that is still current by the page's own rule (customer.export_current: made from
the latest round, no decision on that round after it) returns the stored copy instead of rendering another - one
export.reused audit row records it - so clicks stop piling up copies of PHI; a new decision makes the next request render
a fresh one, and so does a stored Excel file whose export.created names another writer, so a writer fix reaches every
stored file. Reuse is per format: a PDF never stands in for the Excel file, nor the reverse. The lock is the document's
row alone (select_for_update(of=('self',))), so a report being made blocks no other work in its practice; what it does
not order - an operator's withdrawal, an ICD-10-CM install - the state a report carries does (release 3, below). How
many reports a member and a practice may ask for is studio.api's limit.

Sealing (F1; studio.file_crypto). While FILES_ENCRYPTION is on, create stores the file sealed with the practice's own
key, for the record 'report:<export id>'; while it is off it stores the file itself, as it always did. sha256 is the
file's as it was made either way. stored_bytes is the column's one reader - for the download here, and for the bundles
and practice exports of studio.record_bundle -: the bytes decide, never the switch, so a report is served as it was made
whether it is stored plain or sealed, and only as it was made. One that is not the recorded file, or does not open, is
storage.OriginalCorrupted, and one whose key cannot be had storage.StoreKeyUnavailable, as a stored file's are; a request
for a report never answers the first (current_export). seal_in_place seals a report stored before (studio.sealing calls
it).

Readiness: a draft needs the latest round done; the approved report needs a code of it approved (customer.readiness, the
rule the page shows). A request names the round the page shows (FIX-SPEC-2 section 5): one that is not the latest is
refused as changed, so a page left open never downloads a round its member did not see. An export made from an earlier
round stays listed and downloadable, marked earlier (customer.report_json). The text the coding review wrote passes
through the same display hygiene as the page (customer.shown).

Release 3 (R3-17; the lead's U-Q1 and U-Q4). The snapshot also carries, under 'release_3' (release_3_snapshot), what
the round adds when it was coded with ICD-10 on or rests on answers found in the document: its diagnoses (the draft all
of them, the approved report the approved ones only, lettered A.. among themselves in the coding review's order), each
listed code line's pointers as letters - the second check's beside them where they differ, "not approved" in the
approved report for a pointer to a diagnosis not approved - and its CPT-line fact; the answers found in the document
(the draft: what the page shows of them, and who used, changed, rejected or withdrew which) or the answers the round
was coded with (the approved report: found, typed and chosen, with the lines a chosen one affects); and the corrected
date of service it was coded with. Every note is computed as the page computes it (customer.coded_round), the stored
not_checked, not_installed and no_release_for_date states checked again in a savepoint of their own, since the snapshot
is read inside the export's transaction (D-F-40). What is shown follows the round's own ICD-10 mode, never the live
setting (U-Q1). A round with none of it - no diagnosis and no answer found in the document, as for a document coded
only with both flags off - gives release 2's report, cpt-studio-customer-export@3, with release 3.1's two changes, the
AMA's line on every page and the ® marks (R4-7), DA-27's times and nothing else (tests/test_physician_report_r3.py holds
it to release 2's own modules with exactly those changes); FORMAT_VERSION_R3 (@4) only with it
(U-Q4). Turning the flags off later does not make an earlier document's report
release 2's: a round coded with ICD-10 on keeps its diagnoses, and the answers found stay listed (refutation round 1,
bytes-3). The draft lists what the latest round offers of the answers found only with the answer step on for the
workspace, as the page shows it; and the approved report whose answers were all typed by the practice names the kinds
of answer the step gives - found in the document, typed or chosen - only with the step on, and with it off the
practice's typed answers alone (INT-PREP's refutation of 2ba08eb7e, finding 2). A stored report is current
(customer.export_current) while nothing it prints changed: no decision since, and - release 3 - the state it carries is
the state now (the lead's D-X-84; refutation round 2, repairs-0 to -2): each report records what it was made from on
its export.created row (customer.report_state, read under the document's lock BEFORE the snapshot, so nothing it prints
is older: the acts on the document's found answers, the installed ICD-10-CM releases, and for a draft whether it listed
what its round offers of the answers found, for such an approved report whether it named the step's kinds), and is
answered again only while that is still so - an operator's withdrawal or an install that was in flight while it was
made marks it earlier the moment it commits, whatever its rows' times say (customer.changed_since).

Release 3.1 (R4-7; its refutation, complete-0 and -1): the state also names the AMA's line the report was drawn with
(customer.report_state's notice), so a report stored before release 3.1 - with no line named, or no state at all - or
before the line's words changed is never answered again as current: the next request makes it again, with the line as
it is now, and the stored copy stays listed, earlier, and is served exactly as stored. This module is otherwise as
release 3 left it.

An addendum signed to the dictated note a document was made of (ruling DA-18). No coding review reads one until the note
is coded again with it, so a report made before that, once one is signed, says it, with when, and that its codes, or the
coding review that found none, were made without it (physician_report's words, the PDF's and the Excel file's), whenever
they were approved: the snapshot carries those addenda under 'addenda' and the state names their ids (customer.MADE_FROM),
both from one reading, made under the document's lock, and both only when there are any: any other report and its state
are as before, and of a document no dictation made the statements too. An addendum signed later makes a stored report
earlier (customer.changed_since) and the next request makes it again, with the sentence. A report of a coding review that
read the note with its addendum says that: the snapshot carries it under 'addenda_coded', and the state names none.

DA-27: a report carries the zone it was made in, its practice's at that moment. The snapshot reads the zone's name once
('zone'); every time the report prints is in that zone and names it, its file is named for the practice's day, and its
export.created row keeps the zone's name. A practice that chooses another makes no stored report earlier: the times in one
name their zone, so it stays as it was made and is answered as before. While the zone's data cannot be loaded no report is
made (_zone).
"""
from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import timezone as dt_timezone

from django.db import models as db_models, transaction
from django.db.models import Exists, OuterRef
from django.utils import timezone

from dictation import models as dictation_models
from dictation import printzone

from . import audit, bulk, customer, decisions, jobs, models, physician_report, physician_xlsx, state
from . import file_crypto, zones
from .storage import OriginalCorrupted, StoreKeyUnavailable, is_sealed, open_record, seal_record

Round, Export = models.CodingRound, models.ExportArtifact
DRAFT, APPROVED = Export.DRAFT, Export.APPROVED
KINDS = (DRAFT, APPROVED)
PDF, XLSX = 'pdf', 'xlsx'
# What each kind of new export may be made as (owner direction D437, amending D388 for Excel only): the approved
# report also as an Excel file, a draft never; TXT and CSV are made by neither.
MADE = {DRAFT: (PDF,), APPROVED: (PDF, XLSX)}
FORMATS = tuple(dict.fromkeys(fmt for kind in KINDS for fmt in MADE[kind]))  # ('pdf', 'xlsx')
FORMAT_VERSION = 'cpt-studio-customer-export@3'  # release 2's: a report with no release-3 content keeps it (U-Q4)
FORMAT_VERSION_R3 = 'cpt-studio-customer-export@4'  # a report that carries release 3's content (R3-17)
AGENT_LINE = 'Agent-executed synthetic review — not clinical approval'
# the stored formats served: the PDF, the Excel file, and the TXT and CSV exports made before 2026-11-21, kept as records
CONTENT_TYPES = {PDF: 'application/pdf', XLSX: physician_xlsx.MEDIA_TYPE,
                 Export.TXT: 'text/plain; charset=utf-8', Export.CSV: 'text/csv; charset=utf-8'}
INSURANCE_WORDS = {'medicare': 'Medicare', 'medicaid': 'Medicaid', 'commercial': 'Commercial or other',
                   'unknown': 'Not given'}
TRIGGER_WORDS = {Round.ANSWERS: ', after the practice answered questions', Round.RETRY: ', after a retry'}
NOTHING_YET = 'There is nothing to export yet.'
APPROVED_NOT_YET = 'The approved export is not available yet.'
ROUND_REQUIRED = 'Name the coding review the export is made from.'
FORMAT_REQUIRED = 'Choose a draft or an approved PDF report, or the approved Excel file.'
PDF_NOT_MADE = 'The PDF could not be made. Nothing was saved. Try again.'
# One sentence for every refusal by the Excel writer (D-X-14): a shape it cannot carry or a cell over the limit refuses
# the same saved state every time, so the sentence never invites a retry; the approved PDF is the way to the same codes.
XLSX_NOT_MADE = 'The Excel file could not be made for this coding review. Nothing was saved. The approved PDF lists the same codes.'
# While the key of the stored files or the data of the practice's time zone (_zone) is away no report of either format can
# be made; both can once it is back.
NOT_MADE_NOW = 'The file cannot be made right now. Nothing was saved. Try again later.'
REPORT_CHANGED = 'A stored report no longer matches its recorded sha256.'


logger = logging.getLogger(__name__)


def makes(kind, fmt) -> bool:
    """Whether a new export of ``kind`` may be made as ``fmt``: the one rule the API and create share. ``kind in KINDS``
    runs first, a tuple test that compares and never hashes, so a list or an object as ``kind`` is refused, never a
    TypeError."""
    return kind in KINDS and fmt in MADE[kind]


class NotMade(Exception):
    """The report could not be made; nothing was stored. ``message`` is the member's sentence."""

    def __init__(self, message=PDF_NOT_MADE):
        super().__init__(message)
        self.message = message


class NotReady(Exception):
    """The export asked for is not available now: ``message`` and the readiness ``blockers``."""

    def __init__(self, message, blockers):
        super().__init__(message)
        self.message, self.blockers = message, list(blockers)


def _ts(value) -> str:
    return value.astimezone(dt_timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if value else ''


def _zone(workspace) -> str:
    """The name of the zone a report of the practice is made in now (DA-27); NotMade while its data cannot be loaded, for
    no report is made with the times of another."""
    name = zones.name_of(workspace)
    if not zones.loads(name):
        logger.error('no report made for practice %s: its time zone %s cannot be loaded', workspace.pk, name)
        raise NotMade(NOT_MADE_NOW)
    return name


# --- the snapshot ---------------------------------------------------------------------------------------------------------

def snapshot(encounter, round_, current, kind, user, now) -> dict:
    """Everything an export of ``round_`` shows, read from its stored rows (each line with its own decision). Release 2's
    keys are read exactly as release 2 reads them; 'release_3' holds what release 3 adds (release_3_snapshot) - since
    release 4.7's repair (R47DQ-CLIN-3, the lead's D1154) its 'verbatim' too: each line's decision for each quote it
    shows (customer.quote_verbatim), made once, in the loop that reads the line, and printed by, never made again."""
    index = customer.citation_index(round_)
    approved = set(customer.approved_lines(round_, current))
    # the anesthesia build's S6: the round's base units, read once under the export's lock (a savepoint of its own) -
    # and its lines shown as an anesthesia round's only when it is one (the lead's D1152: customer.anesthesia_round)
    units = customer.base_units_of(round_, savepoint=True)
    anesthesia = customer.anesthesia_round(round_)
    items, written = [], []
    for row in customer.line_rows(round_):
        if kind == APPROVED and row['line'] not in approved:
            continue
        decision = current.get(row['line'])
        shown = customer.code_json(row, index, decision, can_review=False, base_units=units, anesthesia=anesthesia)
        items.append({**shown, 'decided': decision})
        written.append(customer.quote_verbatim(row, index))
    context = round_.context if isinstance(round_.context, dict) else {}
    service_date = context.get('service_date')
    return {'kind': kind, 'title': encounter.title, 'round': round_.number,
            'trigger': TRIGGER_WORDS.get(round_.trigger, ''), 'finished_at': _ts(round_.finished_at),
            'service_date': service_date if isinstance(service_date, str) and service_date else 'not given',
            'insurance': INSURANCE_WORDS.get(context.get('insurance'), 'Not given'),
            'generated_at': _ts(now), 'generated_by': user.label(), 'zone': _zone(encounter.workspace), 'items': items,
            'questions': [item['text'] for item in customer.questions_json(round_)] if kind == DRAFT else [],
            'notes': customer.notes_json(round_) if kind == DRAFT else [],
            'release_3': release_3_snapshot(encounter, round_, current, kind, items, written)}


# --- release 3 (R3-17): what a report adds ---------------------------------------------------------------------------------

DIAGNOSIS_APPROVED = models.CodeDecision.APPROVE
CORRECTED_EVENT = 'encounter.service_date_corrected'


def release_3_snapshot(encounter, round_, current, kind, items, written) -> dict:
    """What a report of ``round_`` adds in release 3 (module docstring), from stored rows only:

        diagnoses   the page's diagnoses (customer.coded_round: letter, code, title, status, reason, second check,
                    question, quotes, the official-list note as the page computes it), each with its release in force,
                    its current decision ('decided') and whether a decision can hold it ('decidable'); the approved
                    report keeps the approved ones only, lettered A.. among themselves in the coding review's order.
                    Release 4.7's repair (R47DQ-CLIN-3): each with its 'verbatim' too, as 'verbatim' below
        verbatim    release 4.7's repair (R47DQ-CLIN-3, the lead's D1154): ``written`` - for each of ``items``, the
                    snapshot's code lines, in their order, customer.quote_verbatim of its stored row: for each quote the
                    line shows, whether the page shows it as stored because it is the document's own text, verbatim.
                    The PDF prints every quote by this decision, the page's own, and never makes it again (release 2's
                    items keep release 2's keys, so it is carried here)
        lines       {line: {pointers, second, fact, chosen}} of each listed code line: its pointers and the second
                    check's where they differ, each {line, code, letter, approved} - approved false, in the approved
                    report, for a pointer to a diagnosis not approved, which prints "not approved"; code null for a
                    pointer that names no diagnosis -, its CPT-line fact, and (the approved report) whether an answer
                    chosen between passages affects it
        found       the draft: the answers found in the document as the page shows them, and who acted on which
        used        the approved report: the answers the round was coded with - found, typed and chosen
        corrected   the corrected date of service the round was coded with ({date, typed, by, at}, and a batch file's,
                    or a single upload's whose first date was read, how: where that one came from), or None
        shown       whether any of it is printed: false, and the report is release 2's (U-Q4), with release 3.1's line
                    and marks alone besides (R4-7)
        pages       release 4.5 (customer.page_report): what it prints of the round's page check - the sentences,
                    each line's note and the short words each of its quotes takes from its own page - or None when it
                    prints nothing; printed whatever 'shown' says, as its own section and on the noted quotes'
                    locators, so a report of a round with no check, or none found, is byte for byte as before, with an
                    uncited line or without (the per-line rule's note, the lead's D988, is the page's and the API's
                    alone: D991)
        offers      whether what the report prints follows the answer step, and which way: the draft, whether it lists
                    what the round offers of the answers found (True; False with the answer step off), None when the
                    round offers none either way; the approved report, when its answers section lists answers typed
                    by the practice alone, whether it names the kinds the step gives (True: "Found in the document,
                    typed or chosen" and the whole addendum sentence; False with the step off: "Typed by the
                    practice" and the sentence without the choice - INT-PREP's refutation of 2ba08eb7e, finding 2),
                    None when the step changes nothing it prints (no answers section, or an answer found in the
                    document or chosen listed). The state a report carries (customer.report_state, D-X-84), so the
                    step's switch makes it again

    What is shown follows the round's own ICD-10 mode (U-Q1). Ids and counts are never read from an audit row's data:
    the corrected date's who and when are its audit row's actor and time."""
    view = customer.coded_round(round_, current, False, savepoint=True,
                                page_facts=getattr(round_, 'page_facts', None))  # release 4.5: each line's note
    # release 4.7's repair (R47DQ-CLIN-3): each diagnosis's 'verbatim', as the code lines' (``written``) - of the stored
    # row coded_round showed it from (one diagnosis per stored row, in their order: read so, and refused otherwise, so no
    # quote is ever printed by another quote's decision)
    if len(written) != len(items):
        raise ValueError("the code lines' decisions are not one per code line")
    index = customer.citation_index(round_)
    shown_from = list(zip(view.diagnoses, customer.diagnosis_rows(round_) if view.diagnoses else [], strict=True))
    if any(item['line'] != row['line'] for item, row in shown_from):
        raise ValueError('the diagnoses shown are not the stored rows, in their order')
    diagnoses = [{**item, 'release': view.releases.get(item['line']), 'decided': current.get(item['line']),
                  # the stored row's code, never the code shown: a code the name filter rewrote (the model-words item,
                  # customer.shown_code) is longer than any a decision holds, and its approval still stands
                  'decidable': bool(decisions.decidable_code(row)), 'verbatim': customer.quote_verbatim(row, index)}
                 for item, row in shown_from]
    approved = [item['line'] for item in diagnoses if item['decidable'] and item['status'] in decisions.DECIDABLE
                and item['decided'] is not None and item['decided'].action == DIAGNOSIS_APPROVED]
    approved_set, approved_letters = set(approved), dict(zip(approved, customer.DIAGNOSIS_LETTERS))
    if kind == APPROVED:
        diagnoses = [{**item, 'letter': approved_letters.get(item['line'])} for item in diagnoses
                     if item['line'] in approved_set]

    def pointer(value):
        if kind == APPROVED and value.get('code') is not None:
            listed = value['line'] in approved_set
            return {'line': value['line'], 'code': value['code'], 'approved': listed,
                    'letter': approved_letters.get(value['line']) if listed else None}
        return {'line': value['line'], 'code': value.get('code'), 'letter': value.get('letter'), 'approved': None}

    by_line = {code['line']: code for code in view.codes}
    lines = {}
    for item in items:
        page_row = by_line.get(item['line']) or {}
        second = page_row.get('second_check_diagnoses')
        lines[item['line']] = {'pointers': [pointer(value) for value in page_row.get('diagnoses') or ()],
                               'second': [pointer(value) for value in second] if second else [],
                               'fact': (page_row.get('reference') or {}).get('text'), 'chosen': False}
    corrected = _corrected(encounter, round_)
    base_shown = bool(diagnoses or corrected or any(line['pointers'] or line['second'] or line['fact']
                                                    for line in lines.values()))
    found = customer.found_records(encounter)
    answers = _answers_before(encounter, round_) if (found.rows or base_shown) else []
    members = customer.workspace_members(encounter) if found.rows else set()
    entries, used, offers = [], [], None
    if kind == APPROVED:
        used = _used(round_, found, answers, members)
        chosen = _chosen_codes(found, answers)
        for item in items:
            lines[item['line']]['chosen'] = item['code'] in chosen
    else:
        # what this round offers is the page's only with the answer step on for the workspace (customer.page_questions;
        # refutation round 1, truth-4); the features are read only when there is a found answer at all
        offered = bool(found.rows) and customer.feature_modes(encounter.workspace)[1] != customer.OFF
        entries = _found_entries(round_, found, answers, members, offered=offered)
        if any(_offered_now(row, round_, found) for row in found.rows.values()):
            offers = offered  # what it prints follows the step: its state says which way (round 2, repairs-1)
    shown = bool(base_shown or entries or any(entry['kind'] != 'typed' for entry in used)
                 or any(line['chosen'] for line in lines.values()))
    if kind == APPROVED and shown and used and all(entry['kind'] == 'typed' for entry in used):
        # what its answers section says of them follows the answer step (INT-PREP's refutation of 2ba08eb7e, finding
        # 2): with the step on, the kinds it can give - found in the document, typed or chosen -; with it off, none of
        # which can be, the practice's typed answers alone. Read as the draft reads it, from the workspace loaded with
        # the document; its state says which way, so the step's switch makes it again (D-X-84)
        offers = customer.answer_step(encounter.workspace)
    out = {'diagnoses': diagnoses, 'lines': lines, 'found': entries, 'used': used, 'corrected': corrected,
           'shown': shown, 'offers': offers, 'pages': customer.page_report(round_, view), 'verbatim': list(written)}
    if customer.anesthesia_round(round_):
        # the anesthesia build's S6, an anesthesia round's alone (the lead's D1152): 'anesthesia_round', which makes
        # its approved report's Excel file the anesthesia writer's (physician_xlsx.ANESTHESIA_WRITER, columns O to R),
        # and the report's lines whose reason opens with CPT Studio's own (customer.code_reason, S2's R3-CLIN-5), which
        # the format label reads (physician_report._format_version). Every other round's part is main's (09dee0ef,
        # release 4.7's 'verbatim' with it), key for key, so its reports are main's byte for byte but for DA-27's times
        said = {row['line']: customer.studio_reason_shown(row, True) for row in customer.line_rows(round_)}
        out.update({'anesthesia_round': True,
                    'studio_reasons': [item['line'] for item in items if said.get(item['line'])]})
    return out


def _offered_now(row, round_, found) -> bool:
    """Whether the found answer ``row`` is one ``round_`` offers (the page's question_found, of the round's own): the
    draft lists it as offered with the answer step on, and not at all with it off (_found_entries)."""
    return row.round_id == round_.pk and customer.question_found(row, found.actions) is not None


def _answers_before(encounter, round_) -> list:
    """The practice's answers the round was coded with: every answer given to an earlier round's questions (a round's
    context holds every answer so far, BUILD-SPEC 2), oldest first."""
    return list(models.CodingAnswer.objects.filter(encounter_id=encounter.pk, round__number__lt=round_.number)
                .select_related('answered_by').order_by('answered_at', 'pk'))


def _corrected(encounter, round_):
    """The corrected date of service the round was coded with ({date, typed, by, at}) - its context's (lane A's, only
    with ICD-10 on, D-X-65), shown by the round's own mode (U-Q1) - or None. Who and when: the newest
    encounter.service_date_corrected audit row at or before the round was made (its actor and time; never its data).
    A batch file's first date was never entered at upload (it carries none: studio.api's BATCH_DATE), nor was a single
    upload's that its specialty check read: ``how`` names where it came from in the page's own words (app.js datePanel)
    - entered by a person on a batch file's card, else read from the note (REFUTE-12's R12-MERGE-3: the reports said
    "entered at upload"); any other document's record is as before."""
    context = round_.context if isinstance(round_.context, dict) else {}
    date = customer.context_corrected_date(context) if customer.round_icd10_mode(round_) is not None else None
    if date is None:
        return None
    event = (encounter.audit_events.filter(event=CORRECTED_EVENT, created_at__lte=round_.created_at)
             .select_related('actor').order_by('-created_at', '-pk').first())
    members = customer.workspace_members(encounter) if event is not None else set()
    typed = context.get('service_date')
    out = {'date': date, 'typed': typed if isinstance(typed, str) and typed.strip() else None,
           'by': customer.act_by(event, members) if event is not None else customer.OPERATOR,
           'at': event.created_at if event is not None else None}
    how = bulk.first_words(encounter)  # the console's reader too (REFUTE-13's R13-MERGE-2)
    if how:
        out['how'] = how
    return out


def _acts(history, members) -> list:
    return [{'action': act.action, 'by': customer.act_by(act, members), 'at': act.created_at} for act in history]


def _chosen(answer, found) -> dict:
    """An answer chosen between passages that say different things: its passage (the one its fixed rendering names), the
    pages of every passage it was chosen among, who chose it and when."""
    conflict = found.rows.get(getattr(answer, 'chosen_from_id', None))
    passages = customer.found_quotes(conflict) if conflict is not None else []
    quote = next((item for item in passages if customer.is_chosen_passage(item, answer.answer)), None)
    return {'kind': 'chosen', 'question': answer.question, 'answer': answer.answer, 'quote': quote,
            'pages': sorted({item['page'] for item in passages if item['page']}), 'by': answer.answered_by.label(),
            'at': answer.answered_at}


def _found_entries(round_, found, answers, members, offered=True) -> list:
    """The draft's answers found in the document, oldest first, as the page shows them: what this round offers (found,
    conflicting or not found: its passages and, apart, the coding review's reading of an accepted one) - only when
    ``offered``, the answer step on for the workspace, as the page shows it (customer.page_questions) -; each earlier
    found answer in force or withdrawn, with its passages, its reading and its acts; each answer chosen between passages,
    with the passage chosen; and each other found answer acted on - marked not right or changed - by its question and its
    acts only (the page shows its passages no longer). Nothing a page never shows: no unconfirmed proposal, no question
    for the practice or the doctor."""
    chosen_from: dict = {}
    for answer in answers:
        if getattr(answer, 'chosen_from_id', None) is not None:
            chosen_from.setdefault(answer.chosen_from_id, []).append(answer)
    out = []
    for key, row in found.rows.items():
        history = found.actions.get(key) or []
        state_ = customer.found_shown_state(row)
        if _offered_now(row, round_, found):
            if offered:  # withheld, it falls through to nothing below: nobody acted on it
                out.append({'kind': 'offered', 'question': row.question, 'state': state_,
                            'quotes': customer.found_quotes(row) if state_ != customer.NOT_FOUND else [],
                            'reading': customer.found_reading(row), 'acts': []})
        elif (state_ == customer.FOUND and history and history[-1].action in customer.KEPT_ACTS
              and any(act.action in customer.USES for act in history)):
            out.append({'kind': 'found', 'question': row.question, 'state': state_,
                        'quotes': customer.found_quotes(row), 'reading': customer.found_reading(row),
                        'acts': _acts(history, members)})
        elif chosen_from.get(key):
            out += [_chosen(answer, found) for answer in chosen_from[key]]
        elif history:
            out.append({'kind': 'acted', 'question': row.question, 'state': state_, 'quotes': [], 'reading': None,
                        'acts': _acts(history, members)})
    return out


def _used(round_, found, answers, members) -> list:
    """The approved report's "Answers this coding review used", oldest first: each found answer the round's own context
    carried (jobs.found_named, the reader the page's found_used counts - the lead's D-X-108 (2): a round release 2
    coded carries none, so it lists none, whatever acts were recorded after it) and in force when the round was made
    (customer.found_in_force as of its creation) - its passages, its reading, who used it and when, and a later
    withdrawal -, each answer the practice typed, and each passage chosen between passages that say different things."""
    out = []
    for answer in answers:
        if getattr(answer, 'chosen_from_id', None) is not None:
            out.append(_chosen(answer, found))
        else:
            out.append({'kind': 'typed', 'question': answer.question, 'answer': answer.answer,
                        'by': answer.answered_by.label(), 'at': answer.answered_at})
    carried = jobs.found_named(round_)
    for key, row in found.rows.items():
        history = found.actions.get(key) or []
        if str(key) not in carried:  # its coder never had it (D-X-108 (2))
            continue
        if row.round_id == round_.pk or customer.found_shown_state(row) != customer.FOUND:
            continue
        if not customer.found_in_force(history, until=round_.created_at):
            continue
        use = [act for act in history if act.created_at <= round_.created_at][-1]
        later = next((act for act in history if act.action == customer.WITHDRAWN and act.created_at > round_.created_at),
                     None)
        out.append({'kind': 'found', 'question': row.question, 'quotes': customer.found_quotes(row),
                    'reading': customer.found_reading(row), 'by': customer.act_by(use, members), 'at': use.created_at,
                    'withdrawn': later.created_at if later is not None else None})
    return sorted(out, key=lambda entry: entry['at'])


def _chosen_codes(found, answers) -> set:
    """The codes of the lines a chosen answer affects ("add the chosen reading to the record", R3-17): the codes on the
    lines its question named in the round that asked it. A later round labels its lines afresh, so the report's lines are
    matched by their code - the line's own text, compared exactly, never read for meaning."""
    keys = {getattr(answer, 'chosen_from_id', None) for answer in answers} - {None}
    rows = [found.rows[key] for key in keys if key in found.rows]
    if not rows:
        return set()
    asked = {round_.pk: round_ for round_ in models.CodingRound.objects.filter(pk__in={row.round_id for row in rows})}
    codes = set()
    for row in rows:
        round_ = asked.get(row.round_id)
        if round_ is None:
            continue
        on_lines = {item['line']: item['code'] for item in customer.line_rows(round_)}
        for _, question in decisions.round_questions(round_):
            if str(question.get('id')) == row.question_key:
                named = question.get('lines') if isinstance(question.get('lines'), list) else []
                codes.update(on_lines[line] for line in named if isinstance(line, str) and line in on_lines)
    return codes


# --- PDF ----------------------------------------------------------------------------------------------------------------

def render_pdf(snap, encounter, round_) -> bytes:
    """The physician PDF of ``snap``; NotMade when it cannot be made (only the error's type is logged: never its
    text, which could carry document words). physician_report and ReportLab are imported with this module, and the
    report fonts load at that import, so a broken library or a missing font fails the image phase's system check
    (manage.py check, whose URL check imports the API and so this module) and every request of an app started anyway,
    instead of only a doctor's download."""
    try:
        content = physician_report.render(snap, encounter=encounter, round_=round_)
    except Exception as exc:  # noqa: BLE001 - any failure refuses the export; nothing is stored
        logger.error('physician PDF not made for encounter %s round %s: %s', encounter.pk, round_.number,
                     type(exc).__name__)
        raise NotMade() from None
    if not isinstance(content, bytes) or not content.startswith(b'%PDF-') or b'%%EOF' not in content[-64:]:
        logger.error('physician PDF not made for encounter %s round %s: not a complete PDF', encounter.pk,
                     round_.number)
        raise NotMade()
    return content


# --- the Excel file (owner direction D437) ------------------------------------------------------------------------------

def render_xlsx(snap, encounter, round_) -> bytes:
    """The approved report of ``snap`` as an Excel file, laid out from the report object the PDF is drawn from, and
    release 3's content from the snapshot's own 'release_3', which that report was drawn from; NotMade when it cannot be
    made (only a fixed problem name, or the error's type, is logged). The all_lines count is physician_report.render's
    own, copied so the live PDF module is not edited (D-X-3)."""
    try:
        report = physician_report.build(snap, encounter=encounter, round_=round_,
                                        all_lines=len(customer.line_rows(round_)))
        content = physician_xlsx.write(report, snap['items'], snap.get('release_3'))
    except Exception as exc:  # noqa: BLE001 - any failure refuses the export; nothing is stored
        logger.error('approved Excel file not made for encounter %s round %s: %s', encounter.pk, round_.number,
                     physician_xlsx.logged_name(exc))  # a Refused's fixed problem name; else the error's type
        raise NotMade(XLSX_NOT_MADE) from None
    # the gate holds the file to the world of the round's own writer (the lead's D1152: an anesthesia round's columns O
    # to R, every other round's main 2a9ff087's A to N), never to the one the file names
    found = physician_xlsx.problems(content, writer=physician_xlsx.writer(customer.anesthesia_round(round_)))
    if found:
        logger.error('approved Excel file not made for encounter %s round %s: %s', encounter.pk, round_.number,
                     ', '.join(found))
        raise NotMade(XLSX_NOT_MADE)
    return content


# --- making and serving an export ------------------------------------------------------------------------------------------

def current_export(encounter, round_, kind, fmt):
    """The newest stored export of ``round_`` of this kind and format that is still current (customer.export_current:
    release 3's marks - customer.with_changed_after, the state it was made from and the state now, D-X-84 - read in the
    same statement; the answer step read only when a stored copy's state needs it, from the workspace loaded with the
    document), or None. Of a current copy the bytes are read too, and one that is not the file made any more is passed
    over (_whole), so a request never answers a report nobody can download: an older whole copy, or a new report.

    Every stored copy of that round, kind and format is judged, newest first - not the newest alone: the answer step is
    the one part of a report's state that can switch back (customer.changed_since: a draft that listed what its round
    offers of the answers found is current again once the step is on again, and one that withheld them once it is off
    again; an approved report whose answers were all typed, likewise by whether it named the step's kinds), so a copy
    older than the newest can be the one the page lists as current, and a request for that report
    answers it rather than storing one more copy of the same report (release 1, C5; refutation round 3). Every other
    part of the state only moves forward - decisions, acts and installed releases are only ever added, and the AMA's
    line a report names (release 3.1) changes only with a release -, so where the step decides nothing the newest copy
    is current or none is, as before; only a switch-back to a release with other words for the line can make an older
    copy current again, and judging every copy answers that one. The copy answered carries the step it was
    judged with (``step_now``), so the request's answer says current as the page lists it (customer.report_json).
    An Excel file is judged only when its own export.created row names the current writer (D-X-29): a copy of another
    writer is never answered, so the request makes the file again."""
    stored = list(customer.with_changed_after(
        Export.objects.filter(encounter_id=encounter.pk, round_id=round_.pk, kind=kind, fmt=fmt).defer('content'),
        round_).order_by('-created_at', '-pk'))
    if fmt == XLSX and stored:  # D-X-29: one statement names the copies the current writer made - the round's own
        # (the lead's D1152: physician_xlsx.writer, the anesthesia writer for an anesthesia round, main's for any other)
        written = set(models.AuditEvent.objects.filter(
            encounter_id=encounter.pk, event=customer.EXPORT_MADE,
            data__writer=physician_xlsx.writer(customer.anesthesia_round(round_)),
            data__export__in=[str(item.pk) for item in stored]).values_list('data__export', flat=True))
        stored = [item for item in stored if str(item.pk) in written]
    if not stored:
        return None
    step = customer.answer_step(encounter.workspace) if any(customer.wants_step(item) for item in stored) else None
    decided = customer.last_decision_at(round_.pk)
    for item in stored:
        if customer.export_current(item, round_.pk, decided, step) and _whole(encounter.workspace_id, item):
            item.step_now = step
            return item
    return None


def _whole(workspace_id, export) -> bool:
    """Whether the stored report is still the file that was made (stored_bytes). A key that cannot be had now does not say
    it is not: the report opens again with the key."""
    try:
        stored_bytes(workspace_id, export)
    except OriginalCorrupted:
        return False
    except StoreKeyUnavailable:
        pass
    return True


def _checked(encounter, kind, round_number):
    """(the latest round, its current decisions) when a ``kind`` report of it can be made now: it must be round
    ``round_number``, the one the page shows - decisions.Refused (409, changed) otherwise - and ready (NotReady)."""
    round_ = state.latest_round(encounter)
    if round_ is None or round_.number != round_number:
        raise decisions.Refused(409, decisions.ROUND_CHANGED)
    current = state.current_decisions(round_) if round_.state == Round.DONE else {}
    ready = customer.readiness(round_, current)
    if not ready['draft']:
        raise NotReady(NOTHING_YET, ready['blockers'])
    if kind == APPROVED and not ready['approved']:
        raise NotReady(APPROVED_NOT_YET, ready['blockers'])
    return round_, current


def _reused(encounter, round_, stored, user, kind, fmt):
    """The stored copy, answered again: export.reused recorded, ``reused`` true on it."""
    audit.record(encounter.workspace, 'export.reused', encounter=encounter, actor=user, export=str(stored.pk),
                 round=str(round_.pk), number=round_.number, kind=kind, fmt=fmt)
    stored.reused = True
    return stored


def create(encounter, user, kind, fmt, *, round_number, charge=None) -> models.ExportArtifact:
    """Make and store one export of the latest round, which must be round ``round_number`` - the one the page shows
    (any active member of the workspace may; the caller has scoped the encounter to the member), as a PDF or, for the
    approved report, an Excel file - or, when one of that round, kind and format is still current, return it
    (``reused`` true on the answer, export.reused recorded). ValueError for any pair makes refuses; decisions.Refused
    (409, changed) for another round; NotReady when it is not available now; NotMade when the file cannot be made
    (nothing stored).

    ``charge`` (release 1, C5; lead ruling 2026-11-24: a copy still current counts toward no limit) is called once a
    request is found to make a new report, before it is rendered and outside any transaction, so studio.rate's counter
    is never held under the document's lock. It counts the request or raises, and then nothing is made. A report
    still current is answered first, read without a lock, so it is never counted, and nor is a refusal (409) found by
    that read. The made path re-checks everything under the document's lock, and the request has been counted once
    whatever then answers it: the report made, a copy that another request made meanwhile (answered as the stored
    copy), a refusal (409) or NotMade (EXCEL-SPEC D-X-28). A report made records on its export.created row the state
    it was made from, read before its snapshot (customer.report_state, D-X-84), which every later listing and request
    checks against the state then; an Excel file's row also names its writer (D-X-29)."""
    if not makes(kind, fmt):
        raise ValueError(FORMAT_REQUIRED)
    if charge is not None:
        round_, _ = _checked(encounter, kind, round_number)
        stored = current_export(encounter, round_, kind, fmt)
        if stored is not None:
            return _reused(encounter, round_, stored, user, kind, fmt)
        _zone(encounter.workspace)  # refused before it is counted
        charge()
    with transaction.atomic():
        # the document's row alone: never its practice's, so a report being made blocks no other work there (UP-4); the
        # workspace's category comes with it, which the reports' answer step reads (release_3_snapshot), and whether a
        # signed dictation made it, which never changes. Its addenda are read once the lock is held (ruling DA-18): this
        # statement tells what stood before it waited, not what was signed meanwhile
        locked = models.Encounter.objects.select_for_update(of=('self',)).select_related('workspace__category').annotate(
            dictated=Exists(dictation_models.DictationLink.objects.filter(revision__encounter_id=OuterRef('pk')))).get(
                pk=encounter.pk)
        round_, current = _checked(locked, kind, round_number)
        stored = current_export(locked, round_, kind, fmt)
        if stored is not None:
            return _reused(locked, round_, stored, user, kind, fmt)
        # the state this report is made from (D-X-84), read BEFORE the snapshot: what the report prints is then never
        # older than what it records, and anything committed later - a withdrawal or an install in flight now - makes
        # the next request make it again (customer.changed_since)
        # release 4.5: a PDF's names its page check; ruling HE-5: a draft's, what its second checks would report
        made_from = customer.report_state(locked.pk, round_, fmt, kind)
        added = customer.addenda(locked) if locked.dictated else []
        coded = customer.addenda_coded(locked) if locked.dictated and round_.revision.number > 1 else []
        if any(one['signed'] is None for one in (*added, *coded)):  # DA-27: none is stored that leaves the time out
            logger.error('no report made of document %s: the time zone of an addendum cannot be loaded', locked.pk)
            raise NotMade(NOT_MADE_NOW)
        now = timezone.now()
        snap = snapshot(locked, round_, current, kind, user, now)
        made_from['offers'] = snap['release_3']['offers']
        if added:  # what the report says of them and what its state names: the one reading above
            snap['addenda'], made_from['addenda'] = added, [one['id'] for one in added]
        if coded:  # those the round read: its revision's, so no state names them
            snap['addenda_coded'] = coded
            if round_.trigger == Round.RETRY:
                snap['trigger'] = f', with the {customer.addenda_word(len(coded))}'
        content = (render_xlsx if fmt == XLSX else render_pdf)(snap, locked, round_)
        stamp = printzone.local(now, snap['zone']).strftime('%Y%m%dT%H%M%S')
        export_id = uuid.uuid4()  # named before the row is written: a sealed report is sealed for it
        export = Export.objects.create(
            id=export_id, encounter=locked, round=round_, kind=kind, fmt=fmt,
            filename=f'CPT-Studio-{kind}-r{round_.number}-{stamp}.{fmt}',
            content=_kept(locked.workspace_id, export_id, content, fmt), sha256=hashlib.sha256(content).hexdigest(),
            created_by=user)
        audit.record(locked.workspace, customer.EXPORT_MADE, encounter=locked, actor=user, export=str(export.pk),
                     round=str(round_.pk), number=round_.number, kind=kind, fmt=fmt, zone=snap['zone'],
                     **{customer.MADE_FROM: made_from},
                     # D-X-29: the Excel file's writer - the round's own (the lead's D1152)
                     **({'writer': physician_xlsx.writer(customer.anesthesia_round(round_))} if fmt == XLSX else {}))
    export.reused = False
    return export


def _record(export_id) -> str:
    """The record a report is sealed for (Sealing, above): sealed bytes under another report's row do not open."""
    return f'report:{export_id}'


def _kept(workspace_id, export_id, content, fmt) -> bytes:
    """``content`` as the row keeps it: sealed for this report while files are sealed, itself while they are not. Without
    a key nothing is stored: NotMade, which says to try again later."""
    if not file_crypto.enabled():
        return content
    try:
        return seal_record(workspace_id, _record(export_id), content)
    except StoreKeyUnavailable as exc:
        logger.error('%s report of practice %s not stored: %s', fmt, workspace_id, type(exc).__name__)
        raise NotMade(NOT_MADE_NOW) from None


def _as_made(workspace_id, export) -> tuple:
    """(the stored report's bytes as it was made, whether the row holds them sealed: storage.is_sealed); OriginalCorrupted
    for any other bytes than the recorded ones, plain or sealed."""
    stored = bytes(export.content)
    sealed = is_sealed(stored, export.sha256)
    content = open_record(workspace_id, _record(export.pk), stored) if sealed else stored
    if hashlib.sha256(content).hexdigest() != export.sha256:
        raise OriginalCorrupted(REPORT_CHANGED)
    return content, sealed


def stored_bytes(workspace_id, export) -> bytes:
    """The bytes of the practice's stored export as it was made: the one reader of ExportArtifact.content (Sealing,
    above). OriginalCorrupted when it does not open or is not the recorded one, and StoreKeyUnavailable, an OSError, when
    a sealed one's key cannot be had."""
    return _as_made(workspace_id, export)[0]


def seal_in_place(workspace_id, export, *, write=True) -> bool:
    """Seal one of the practice's stored exports that is still plain: True when it was, False for one sealed already;
    OriginalCorrupted, and the row left as it is, when its bytes are not the recorded ones. ``export`` is its row, an
    ExportArtifact or one of the engine before (ReportArtifact), as studio.sealing locked it. The row takes the sealed
    bytes only if, read back from it, they open to the very same file: the write and that check are one transaction, so
    the row holds the old bytes or the new ones, and both read. With ``write`` False it only answers."""
    content, sealed = _as_made(workspace_id, export)
    if sealed:
        return False
    if not write:
        return True
    blob = seal_record(workspace_id, _record(export.pk), content)
    with transaction.atomic():
        # past the immutable manager, on purpose: the report stays the one it was, only how its row keeps it changes
        db_models.QuerySet(type(export)).filter(pk=export.pk).update(content=blob)
        if _as_made(workspace_id, type(export).objects.get(pk=export.pk)) != (content, True):
            raise OriginalCorrupted(REPORT_CHANGED)
    return True


def download(export) -> tuple:
    """(bytes, content type, file name) of a stored export, exactly as it was made (stored_bytes, and what it raises)."""
    return (stored_bytes(export.encounter.workspace_id, export),
            CONTENT_TYPES.get(export.fmt, 'application/octet-stream'), export.filename)
