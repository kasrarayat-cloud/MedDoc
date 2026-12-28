"""Returning a document's or a whole practice's data (release 1, D2; ORG-14 and REG-27 high, FLOW-19 (5), ORG-18).

    record_json(encounter, membership)   record.json: the document as the app shows it (customer.encounter_json, the very
                                         payload of GET /api/encounters/<id>), then every coding round - its codes with
                                         their quotes (the citations), questions and notes as the app shows them
                                         (customer.round_rows, questions_json, notes_json), the answers given to it, and
                                         every decision on it with who and when (customer.decision_json). The activity
                                         is the document's own (in the document block). A round that is no anesthesia
                                         round has its code rows without the three anesthesia keys (plain_rows, below).
    bundle(encounter, membership)        one document's zip, built in memory: the original (or the pasted text; a
                                         dictated note's signed files and those of its signed addenda), the
                                         converted PDF of a Word document, the latest report PDF, record.json and
                                         manifest.json (the sha256 of every file). TooLarge when it would pass
                                         settings.BUNDLE_MAX_BYTES, which keeps every answer inside the edge's in-memory
                                         buffers (A3) - judged without the AMA's line since release 3.1 (below), whose
                                         few hundred bytes the edge relays past them. Served by studio.bundle_api.
    export_practice(workspace, folder)   a whole practice, for the end of its contract (export_workspace, a ruled act):
                                         one folder per document holding what its bundle holds - with every stored report
                                         - and a practice manifest in JSON and CSV listing documents, codes, decisions
                                         with who and when, answers and the practice's audit trail, with the sha256 of
                                         every file, and SHA256SUMS. Folders 0700, files 0600, written once. A
                                         failed export removes its folder (discard_export), as export_workspace does
                                         when the export's DisposalEvent cannot be written.

Every query is scoped to the one document it reads (encounter_id), or to the one practice: nothing of another document
or practice can enter a bundle or an export. Delivery of a practice's export - encrypted, through a time-limited link,
logged - is the termination runbook's step, not code (OWNER DECISION D14).

Release 3 (R3-17). Each round of record.json carries, beside release 2's keys and always present ([] or null where
nothing applies, as the document block's own keys are, D-X-74): its code rows as the page shows them (their pointers,
the second check's where they differ, and the CPT-line fact - the latest round's equal the page's, key for key), its
diagnoses with their official-list notes computed as the page computes them (a stored not_checked, not_installed or
no_release_for_date state checked again, R3-5, D-F-40) and their decisions (the decisions list holds every decision on
the round, its diagnosis lines' included: one table), its answers found in the document - each one the page could show,
its passages and its reading apart, and its acts with who and when -, each answer's kind (the practice's, or a passage
chosen between passages that say different things, with that passage) and the found answer it was chosen from or
replaces, whether the round was started by itself (automatic), and the corrected date of service it was coded with.
Diagnoses are shown, and their allowed actions given, by the round's own ICD-10 mode (the lead's U-Q1, decisions-3),
so a round coded with ICD-10 off - release 2's, or any round outside the features' scope - carries none. The practice
export adds diagnoses.csv and found_answers.csv (header only when there is none), and its manifest the same rows;
release 2's five tables keep their columns.

Release 3.1 (R4-7): both carry the AMA's line (studio.ama.AMA_LINE), since both show CPT® codes. record.json carries it
as "notice", after its format; a bundle holds it as NOTICE.txt too (the line and a line break), beside record.json and
named in its manifest with the other files, as is each document's folder in a practice export, which holds what its
bundle holds. The practice export's manifest carries it as "notice" too, and NOTICE.txt stands beside its tables (the CSV
tables carry no notice of their own: their columns are kept) and is named in the manifest and SHA256SUMS as every file
is. A bundle's manifest carries no human text, so no "notice": its NOTICE.txt is listed there. The formats stay @1 (U-Q4:
the labels name the record, and a key added beside them is release 3's own precedent). A stored report is served as
stored, so one made before release 3.1 carries no line of its own; the bundle's NOTICE.txt stands beside it. The line
costs no document its bundle (release 3.1's refutation, regress-0): the cap judges the bundle as release 3 built it,
without the line (bundle).

Release 4 (lane SV; CONTRACT J7): record.json's document is the app's payload, so in every bundle and in every document
folder of a practice export its round block carries J7's two keys, icd10 and date_correction (the formats stay @1, as
U-Q4 rules for a key added). They cost no document its bundle either (lane SV's refutation round 1, SV-r1-0-0): the cap
sets them aside with the line (_without_line, RELEASE_4_ROUND_KEYS).

The bulk upload (the lead's D630): the document block carries date_read - where a batch's document's date of service came
from, or why it waits for a person's; or that a single upload's was read from the note (null for any other document). It
costs no document its bundle: the cap sets it aside with the line and J7's keys (_without_line, LATER_DOCUMENT_KEYS).

Release 4.5 (the page warnings): record.json's document is the app's payload and each round's rows the page's, so the
document's own block carries page_check, and every code and diagnosis row - the document's and each round's - its
page_note (null for a line with no note: a cited line of a round with no page check, a round release 4.4 coded among
them; an uncited line's note whatever the check, the lead's D988). They cost no document its bundle either (the
page-warnings refutation, D976): the cap sets them aside with the rest (_without_line, LATER_BLOCK_KEYS and
LATER_LINE_KEYS), so a document release 4.4 served at the cap is served at it still, its uncited lines' notes
included.

The anesthesia build's S6 (the plan's section 7), in an anesthesia round alone (the lead's D1152:
studio.customer.anesthesia_round): its code rows - the document's when it shows one, and each such round's - carry the
page's three new keys (studio.customer.code_json: the line's anesthesia details, the second check's where they differ,
CMS's base units of its code), and the practice export's manifest lists them with each of its codes; codes.csv keeps
release 2's columns. Every other round's rows are main 2a9ff087's - the three keys, which the API serves null on them,
set aside (plain_rows) - so a document of a live category gives main's record.json and bundle byte for byte
(tests/test_live_category_parity.py). They cost no document its bundle either: the cap sets them aside with the rest
(ANESTHESIA_LINE_KEYS).

Dictation Studio (D448, D452): a practice's export holds each signed dictation too, coded or not, in a folder of its own
under dictations/ (dictation.export), an addendum's inside that of the document it adds to, lists them in dictations.csv
and its manifest, and counts those that are not signed, which are their authors' alone. No recording is in it. The
folder of a document made of a dictated note holds that note as its bundle does, so its signed files stand in both
places: under original/ the note's, and under addenda/ those of each addendum signed to it, which are part of the
note's record whether its codes were made with them or not (ruling DA-18; document_files); its pasted-text.txt is the
text its current codes were made from, the note's and then that of each addendum it was coded with.

A document made of the note of a visit recorded whole (dictation.visit): record.json's document says that it was one and
that its doctor confirmed that everyone had agreed (_visit_facts). What was said on the visit is no part of the document's
record: only the practice's export holds it, in that dictation's own folder.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import zipfile
from pathlib import Path
from types import SimpleNamespace

from django.conf import settings
from django.utils import timezone

from dictation import export as dictation_export
from dictation import visit

from . import ama, customer, models, state
from . import exports
from .storage import read_own_original

FORMAT = 'cpt-studio-record-bundle@1'
PRACTICE_FORMAT = 'cpt-studio-practice-export@1'
TOO_LARGE = 'This document is too large for one bundle; download the original and the report separately.'
PDF_MEDIA = customer.PDF
# already compressed: stored as they are, never deflated again (release 4.6, R46-F: an OpenDocument file is a zip, and
# a JPEG, PNG, HEIC/HEIF or WebP picture is compressed; an old Word, RTF or TIFF file may not be, and is deflated)
STORED_SUFFIXES = ('.pdf', '.docx', '.zip', '.odt', '.jpg', '.jpeg', '.png', '.heic', '.heif', '.webp')
Round, Decision, Answer, Export = models.CodingRound, models.CodeDecision, models.CodingAnswer, models.ExportArtifact
NOTICE_FILE = 'NOTICE.txt'  # release 3.1 (R4-7): the AMA's line as a file of its own (notice_bytes)


def notice_bytes() -> bytes:
    """NOTICE.txt (release 3.1, R4-7): the AMA's line (studio.ama.AMA_LINE, read now) and a line break, in UTF-8."""
    return f'{ama.AMA_LINE}\n'.encode('utf-8')


class TooLarge(Exception):
    """The bundle would pass settings.BUNDLE_MAX_BYTES (the API answers 413 with TOO_LARGE)."""


# --- record.json -------------------------------------------------------------------------------------------------------

def _answers(round_, found=customer.NO_FOUND) -> list:
    """The answers given to ``round_``'s questions: release 2's {question, answer, by, at}, and (release 3) the answer's
    kind - the practice's, or a passage chosen between passages that say different things (customer.CHOSEN) -, the
    found answer it was chosen from or replaces (ids, or null), and the passage it chose ([] for any other)."""
    rows = Answer.objects.filter(encounter_id=round_.encounter_id, round_id=round_.pk).select_related(
        'answered_by').order_by('answered_at', 'pk')
    out = []
    for row in rows:
        chosen_from, replaces = getattr(row, 'chosen_from_id', None), getattr(row, 'replaces_found_id', None)
        chosen = found.rows.get(chosen_from) if chosen_from is not None else None
        passage = ([quote for quote in customer.found_quotes(chosen)
                    if customer.is_chosen_passage(quote, row.answer)][:1] if chosen is not None else [])
        out.append({'question': customer.shown(row.question), 'answer': row.answer, 'by': row.answered_by.label(),
                    'at': customer.iso(row.answered_at),
                    'kind': customer.CHOSEN if chosen_from is not None else customer.PRACTICE,
                    'chosen_from': str(chosen_from) if chosen_from is not None else None,
                    'replaces_found': str(replaces) if replaces is not None else None, 'quotes': passage})
    return out


def _found_answers(round_, found, members) -> list:
    """The answers found in the document for ``round_``'s questions that the page could show (customer.found_shown_state:
    an accepted answer, a conflict with its located passages, a question not found in it - never an unconfirmed proposal
    or a question for the practice or the doctor), oldest first: its question, its state, its passages (the document's
    own words), the coding review's reading apart (an accepted answer's only), and every act on it with who and when."""
    out = []
    for key, row in found.rows.items():
        if row.round_id != round_.pk:
            continue
        state_ = customer.found_shown_state(row)
        if state_ is None:
            continue
        out.append({'id': str(key), 'question': customer.shown(row.question), 'state': state_,
                    'quotes': customer.found_quotes(row) if state_ != customer.NOT_FOUND else [],
                    'reading': customer.found_reading(row),
                    'acts': [{'action': act.action, 'by': customer.act_by(act, members), 'at': customer.iso(act.created_at)}
                             for act in found.actions.get(key) or ()]})
    return out


def _decisions(round_) -> list:
    """Every decision on ``round_``, revoked ones included, in recording order: its line and code, then
    customer.decision_json (id, action, who, when, note)."""
    rows = Decision.objects.filter(encounter_id=round_.encounter_id, round_id=round_.pk).select_related(
        'reviewer').order_by('sequence')
    # the model-words item: a decision's code is its line's, shown as the page shows that line's (customer.shown_code)
    return [{'line': row.line, 'code': customer.shown_code(row.code), **customer.decision_json(row)} for row in rows]


def round_record(round_, can_review: bool, *, found=customer.NO_FOUND, members=frozenset(), user=None,
                 withdrawn=None) -> dict:
    """One round of record.json (module docstring); its diagnoses' allowed actions are the page's - by the round's own
    ICD-10 mode, for a member who may review (U-Q1). ``found`` and ``members``: the encounter's found answers and its
    workspace's members, read once for every round (record_json). ``user`` and ``withdrawn``: the page's
    (customer.acting), so no line or diagnosis offers an agent an approval on a round carrying a found answer CPT Studio
    withdrew, as on the page (the lead's decisions-5 L-12, decisions-6 U-FIX)."""
    context = round_.context if isinstance(round_.context, dict) else {}
    current = state.current_decisions(round_) if round_.state == Round.DONE else {}
    # the page's own rows: each code row with its pointers and CPT-line fact, each note computed as the page computes it
    view = customer.coded_round(round_, current, can_review, savepoint=True, user=user, withdrawn=withdrawn,
                                page_facts=getattr(round_, 'page_facts', None))  # release 4.5: each round's notes
    named = {item['line']: item['code'] for item in view.diagnoses}
    return {'number': round_.number, 'trigger': round_.trigger, 'state': round_.state,
            'created_at': customer.iso(round_.created_at), 'started_at': customer.iso(round_.started_at),
            'finished_at': customer.iso(round_.finished_at),
            'context': {'service_date': context.get('service_date'), 'insurance': context.get('insurance'),
                        'service_date_corrected': (customer.context_corrected_date(context)
                                                   if customer.round_icd10_mode(round_) is not None else None)},
            'error': round_.error or None, 'automatic': getattr(round_, 'automatic_from_id', None) is not None,
            'codes': plain_rows(view.codes, round_), 'diagnoses': view.diagnoses,
            'questions': customer.questions_json(round_, named or None),
            'notes': customer.notes_json(round_), 'answers': _answers(round_, found), 'decisions': _decisions(round_),
            'found_answers': _found_answers(round_, found, members)}


def _visit_facts(encounter) -> dict:
    """What a document made of a signed dictation says of where its note comes from, when that was a visit recorded whole;
    {} for the doctor's own dictation."""
    dictation = customer.signed_note(encounter).dictation
    if not visit.is_visit(dictation):
        return {}
    when = customer.signed_stamp(dictation.agreed_at, dictation.time_zone)
    return {'recorded_as': dictation.recorded_as,
            'agreed': f'The doctor confirmed at the start{f", {when}," if when else ""} that everyone in the room then had '
                      'agreed.'}


def record_json(encounter, membership, *, now=None) -> dict:
    """record.json of ``encounter`` for ``membership`` (anything with ``can_review``) - see the module."""
    now = now or timezone.now()
    can_review = bool(membership.can_review)
    found = customer.found_records(encounter)
    members = customer.workspace_members(encounter) if found.rows else frozenset()
    user, withdrawn = customer.acting(membership, found)  # its user read once at most, given to the page's block too
    document = customer.encounter_json(encounter, membership, now=now, user=user)
    block = document['document']
    block.pop('can_code_addenda', None)  # what a page offers whoever opens it is no record
    if block['kind'] == models.SourceRevision.PASTE and block['name'] == customer.DICTATED:
        block.update(_visit_facts(encounter))
    rounds = list(Round.objects.filter(encounter_id=encounter.pk).order_by('number'))
    # the lead's D1152: the document's code rows are its round's - the one it shows, by its number -, main's unless that
    # round is an anesthesia round
    number = (document.get('round') or {}).get('number')
    shown = next((round_ for round_ in rounds if round_.number == number), None)
    return {'format': FORMAT, 'notice': ama.AMA_LINE, 'generated_at': customer.iso(now),
            'document': {**document, 'codes': plain_rows(document['codes'], shown)},
            'rounds': [round_record(round_, can_review, found=found, members=members, user=user, withdrawn=withdrawn)
                       for round_ in rounds]}


# --- the files of a document --------------------------------------------------------------------------------------------

def document_files(encounter, *, every_report=False) -> list:
    """[(path in the bundle, bytes)] of ``encounter``'s files: its original (the pasted text for a paste, and a dictated
    note's signed PDF and Word file, then each signed addendum's, oldest first, under addenda/), the converted
    PDF of a Word document, and the latest report PDF (with ``every_report``, every stored export). Every stored
    file is read through storage.read_own_original for the document's practice: storage.OriginalCorrupted - before any
    byte is read - for a name that is not one of that practice's own stored files (another practice's, a '..' path, a
    symbolic link), or when the bytes no longer match; OSError when it cannot be read. Every report is read through
    exports.stored_bytes, as it was made, which raises the same two."""
    files = []
    source = customer.original_file(encounter)
    if source is not None:
        files.append((f'original/{customer.safe_name(source.original_name)}',
                      read_own_original(encounter.workspace_id, source)))
        # the PDF the coding review read: a Word document's, and from release 4.6 any converted upload's
        view = customer.converted_view(encounter) if source.media_type in customer.CONVERTED_TYPES else None
        if view is not None:
            stem = (source.original_name or 'document').rsplit('.', 1)[0]
            data = read_own_original(encounter.workspace_id, SimpleNamespace(storage_name=view.view_pdf_storage_name,
                                                                             sha256=view.view_pdf_sha256))
            files.append((f'converted/{customer.safe_name(f"{stem}.pdf", "document.pdf")}', data))
    else:
        pasted = customer.view_content(encounter)  # a paste is viewed as its text: the document itself
        if pasted is not None:
            files.append(('original/pasted-text.txt', pasted[0]))
        note, signed = customer.signed_note(encounter), []
        if note is not None:  # a dictated note, as it was signed, and each addendum signed to it since
            added = customer.signed_addenda(adds_to=note.dictation_id).select_related('signature')
            signed = [('original', note), *(('addenda', one.signature) for one in added)]
        for folder, signature in signed:
            for fmt in ('pdf', 'docx'):
                row, data = customer.signed_file(signature, fmt)
                files.append((f'{folder}/{customer.safe_name(row.download_name, f"note.{fmt}")}', data))
    reports = Export.objects.filter(encounter_id=encounter.pk).order_by('-created_at', '-pk')
    if not every_report:
        reports = reports.filter(fmt='pdf')[:1]
    for export in reports:
        name = customer.safe_name(export.filename, 'report')
        # every stored report in a practice export: two can share a name made in the same second, so each is named by
        # its id too
        files.append((f'reports/{export.pk}-{name}' if every_report else f'reports/{name}',
                      exports.stored_bytes(encounter.workspace_id, export)))
    return files


def _json_bytes(value) -> bytes:
    return (json.dumps(value, indent=1, ensure_ascii=False) + '\n').encode('utf-8')


def _entry(path, data) -> dict:
    return {'path': path, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def _manifest(encounter, files, now) -> dict:
    return {'format': FORMAT, 'document': str(encounter.pk), 'generated_at': customer.iso(now),
            'files': [_entry(path, data) for path, data in files]}


def _zip_info(path, now) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(path, date_time=now.astimezone(timezone.get_default_timezone()).timetuple()[:6])
    info.compress_type = zipfile.ZIP_STORED if path.lower().endswith(STORED_SUFFIXES) else zipfile.ZIP_DEFLATED
    info.external_attr = 0o600 << 16
    return info


def _zipped(entries, now) -> bytes:
    """The zip of ``entries`` [(path, bytes)], in order, each written as a bundle writes it (_zip_info)."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        for path, data in entries:
            archive.writestr(_zip_info(path, now), data)
    return buffer.getvalue()


RELEASE_4_ROUND_KEYS = ('icd10', 'date_correction')  # lane SV, CONTRACT J7: release 4's keys in the round block
LATER_DOCUMENT_KEYS = ('date_read',)  # the bulk upload (the lead's D630): a key the document block took after release 3
# keys the document's own block (record.document.document) took: release 4.5's page_check, a dictated note's addenda
LATER_BLOCK_KEYS = ('page_check', 'addenda', 'addenda_coded')
LATER_LINE_KEYS = ('page_note',)  # release 4.5: a key every code and diagnosis row took, the document's and each round's
# the anesthesia build's S6: the keys every code row took (customer.code_json), the document's and each round's
ANESTHESIA_LINE_KEYS = (customer.fable_result.ANESTHESIA_BLOCK, 'second_check_anesthesia', 'base_units')


def _rows_without(rows, keys):
    """``rows`` (a list of code or diagnosis rows) with ``keys`` set aside from each, every other key in its order."""
    if not isinstance(rows, list):
        return rows
    return [{key: value for key, value in row.items() if key not in keys} if isinstance(row, dict) else row
            for row in rows]


def plain_rows(codes, round_):
    """The code rows of ``round_`` (customer.code_json's) as record.json carries them (the lead's D1152): an anesthesia
    round's as the page's, every other round's main 2a9ff087's - the three anesthesia keys, null on them, set aside
    (ANESTHESIA_LINE_KEYS), every other key in its order."""
    return codes if customer.anesthesia_round(round_) else _rows_without(codes, ANESTHESIA_LINE_KEYS)


def _without_line(files, record) -> list:
    """A bundle's ``files`` (record.json drawn from ``record``, then NOTICE.txt) as release 3 built them, without the
    AMA's line: no NOTICE.txt, and record.json without its "notice" - and without release 4's keys in its document's
    round block (RELEASE_4_ROUND_KEYS: CONTRACT J7 adds them to the app's payload, which record.json's document is;
    lane SV's refutation round 1, SV-r1-0-0), the bulk upload's in the document block (LATER_DOCUMENT_KEYS) and release
    4.5's page_check in the document's own block and page_note on every code and diagnosis row, the document's and
    each round's (LATER_BLOCK_KEYS, LATER_LINE_KEYS: the page-warnings refutation, D976), and the anesthesia build's on
    every code row (ANESTHESIA_LINE_KEYS); every other file the very same bytes."""
    document = {key: value for key, value in record['document'].items() if key not in LATER_DOCUMENT_KEYS}
    if isinstance(document.get('round'), dict):
        document = {**document, 'round': {key: value for key, value in document['round'].items()
                                          if key not in RELEASE_4_ROUND_KEYS}}
    if isinstance(document.get('document'), dict):
        document = {**document, 'document': {key: value for key, value in document['document'].items()
                                             if key not in LATER_BLOCK_KEYS}}
    later = LATER_LINE_KEYS + ANESTHESIA_LINE_KEYS
    document = {key: (_rows_without(value, later) if key in ('codes', 'diagnoses') else value)
                for key, value in document.items()}
    rounds = [{key: (_rows_without(value, later) if key in ('codes', 'diagnoses') else value)
               for key, value in item.items()} if isinstance(item, dict) else item
              for item in record.get('rounds') or ()]
    plain = _json_bytes({key: (document if key == 'document' else rounds if key == 'rounds' else value)
                         for key, value in record.items() if key != 'notice'})
    return [(path, plain if path == 'record.json' else data) for path, data in files if path != NOTICE_FILE]


def _line_bytes(encounter, files, plain, now) -> int:
    """How many bytes of the zip of ``files`` the AMA's line takes, with release 4's round keys, against the zip of
    ``plain`` (_without_line): its NOTICE.txt entry and what both add to record.json's and manifest.json's. A zip
    entry - its header, its data, its directory row - is the same wherever it sits (no entry here nears ZIP64's limits)
    and the others are the same bytes, so the difference of the zips of the entries that differ is the difference of
    the whole zips, exactly."""
    def changed(entries):
        return ([item for item in entries if item[0] in ('record.json', NOTICE_FILE)]
                + [('manifest.json', _json_bytes(_manifest(encounter, entries, now)))])
    return len(_zipped(changed(files), now)) - len(_zipped(changed(plain), now))


def bundle(encounter, membership, *, now=None, max_bytes=None) -> bytes:
    """One document's zip (module docstring); TooLarge when it would pass ``max_bytes`` (settings.BUNDLE_MAX_BYTES).

    Release 3.1's refutation, regress-0: the cap judges the document, never the AMA's line - both bounds below are
    checked on the bundle as release 3 built it (_without_line), so the line costs no document its bundle; one at the
    cap is served with the line, past the cap by the line's own bytes (a few hundred), which the edge relays without a
    temporary file (deploy/nginx, A3). Release 3's figures are computed only for a bundle the line takes past a bound.
    Release 4 (lane SV's refutation round 1, SV-r1-0-0): CONTRACT J7's two round keys are set aside with the line, so
    they cost no document its bundle either (a dozen bytes more past the cap) - as is the bulk upload's date_read (the
    lead's D630), and release 4.5's page_check and page_notes (the page-warnings refutation, D976: deflated, a few
    dozen bytes for a round without a check, a few hundred for one whose notes repeat the check's words - or the
    per-line rule's sentence, the lead's D988, on every uncited line of any round)."""
    now = now or timezone.now()
    limit = settings.BUNDLE_MAX_BYTES if max_bytes is None else max_bytes
    files = document_files(encounter)
    record = record_json(encounter, membership, now=now)
    files.append(('record.json', _json_bytes(record)))
    files.append((NOTICE_FILE, notice_bytes()))  # release 3.1 (R4-7)
    plain = None
    if sum(len(data) for _, data in files) > 4 * limit:  # an outer bound: so large it is never even built
        plain = _without_line(files, record)
        if sum(len(data) for _, data in plain) > 4 * limit:
            raise TooLarge(TOO_LARGE)
    data = _zipped(files + [('manifest.json', _json_bytes(_manifest(encounter, files, now)))], now)
    if len(data) > limit:
        plain = plain if plain is not None else _without_line(files, record)
        if len(data) - _line_bytes(encounter, files, plain, now) > limit:
            raise TooLarge(TOO_LARGE)
    return data


# --- a whole practice ---------------------------------------------------------------------------------------------------

class ExportRefused(Exception):
    """The practice export cannot be written where it was asked to be (a fixed sentence)."""


class ExportKept(Exception):
    """A practice export that failed - or whose 'exported' DisposalEvent could not be written - could not be removed:
    a copy of the practice's data may remain in its folder (a fixed sentence). Said instead of "nothing was kept"."""


EXPORT_KEPT = ("its folder could not be removed: a complete or partial copy of the practice's data may remain in the "
               'export folder (--out). Remove it by hand.')


def _write(path: Path, data: bytes) -> dict:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def _csv(rows, fields) -> bytes:
    text = io.StringIO()
    writer = csv.DictWriter(text, fieldnames=fields, extrasaction='ignore', lineterminator='\n')
    writer.writeheader()
    for row in rows:
        writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value
                         for key, value in row.items()})
    return text.getvalue().encode('utf-8')


# The model-words repair (the lead's D1171 L1; the owner's rule D1148: no customer learns which AI vendor or model CPT
# Studio uses): the keys of an AuditEvent's data in which CPT Studio ITSELF writes an AI model's or vendor's id, by
# event - read from every writer of the trail the code has held (audit.record, dictation.jobs.mark_sending), release
# 1's predecessors included, whose rows the trail still holds (AuditEvent is append-only). _audit_trail leaves them
# out of the practice's export; the stored rows keep them for the operators. By key, never by the words a value holds
# (D568).
VENDOR_ID_KEYS = {
    'dictation.speech_sending': ('engine',),  # dictation.worker: the speech model's id (dictation.speech.elevenlabs)
    # 2026-10-23 to 2026-11-19 (removed by the Fable coding core): the participant or interpreter that read the
    # document, by its name (corti, fable, astra) - on a send, a reuse, a participant's finished or reconciled run -,
    # the participants whose quote a confirmed finding was, and the stage a resume or a retry named (a Job kind, and
    # from 2026-11-02 the participants' stages were named after them)
    'provider.sending': ('provider',),
    'provider.reused': ('provider',),
    'provider.finished': ('provider',),
    'provider.reconciled': ('provider',),
    'finding.confirmed': ('located_by',),
    'pipeline.resumed': ('stage',),
    'update.retry': ('stage',),
}


def _shown_usage(value):
    """A provider's usage block (JSON) as a customer reads it (the model-words item; the owner's rule of 2026-12-19: no
    customer learns which AI vendor or model CPT Studio uses): every string in it through customer.shown(), its keys and
    its numbers as recorded. The audit rows keep it as received, for the operators."""
    if isinstance(value, str):
        return customer.shown(value)
    if isinstance(value, dict):
        return {key: _shown_usage(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_shown_usage(item) for item in value]
    return value


# What a deleted dictation's sends cost CPT Studio (dictation.sweeps.sent_records) is on the operator's Spending page only.
COST_KEYS = {'dictation.discarded': ('sends',), 'dictation.expired': ('sends',)}


def _audit_trail(workspace) -> list:
    """The practice's audit trail as the app names people: a member of the practice by their label, anyone else (a
    platform operator) as CPT Studio (customer.OPERATOR), as the document's activity does. Release 4: an operator's
    billing act - its data holds Requested by, which every operator money act carries and no member's or system act
    does - reads as CPT Studio's, whoever holds a membership, without its Requested by (console only: PLAN R4-15,
    CONTRACT M, R4-19 5 with the owner's D509 10) and, a credit limit's, without its reason, which is written for the
    operator (J2) - round 1 of the integration's refutation, INT-r1-2-0 and INT-r1-5-0. The stored rows keep all of it
    for the operators (D509 8); release 1's operator.* acts keep theirs (C3; lane BS's NEEDS 22). The model-words
    repair (D1171 L1): without the keys in which CPT Studio wrote an AI model's or vendor's id (VENDOR_ID_KEYS). Nor
    what a deleted dictation's sends cost (COST_KEYS)."""
    members = set(models.Membership.objects.filter(workspace_id=workspace.pk).values_list('user_id', flat=True))
    rows = models.AuditEvent.objects.filter(workspace_id=workspace.pk).select_related('actor').order_by(
        'created_at', 'pk')
    trail = []
    for row in rows:
        data = row.data if isinstance(row.data, dict) else {}
        by = row.actor.label() if row.actor_id in members else customer.OPERATOR
        named = VENDOR_ID_KEYS.get(row.event, ()) + COST_KEYS.get(row.event, ())
        if any(key in data for key in named):  # the model-words repair (D1171 L1): never an AI model's or vendor's id
            data = {key: value for key, value in data.items() if key not in named}
        if row.event == 'decision.recorded' and isinstance(data.get('code'), str):
            # the model-words item: a decision's code as the page and the activity name it (customer.shown_code)
            data = {**data, 'code': customer.shown_code(data['code'])}
        if isinstance(data.get('usage'), (dict, list)):
            # the model-words item: a send's usage block is the provider's own words, and names the model that served a
            # fallback message ({'type': 'fallback_message', 'model': ...}) - read through the filter (_shown_usage)
            data = {**data, 'usage': _shown_usage(data['usage'])}
        if row.event.startswith('billing.') and 'requested_by' in data:
            hidden = ('requested_by', 'reason') if row.event == 'billing.credit_limit_changed' else ('requested_by',)
            data, by = {key: value for key, value in data.items() if key not in hidden}, customer.OPERATOR
        trail.append({'at': customer.iso(row.created_at), 'event': row.event,
                      'document': str(row.encounter_id) if row.encounter_id else None, 'by': by, 'data': data})
    return trail


def export_practice(workspace, folder, *, now=None) -> dict:
    """Write ``workspace``'s export into ``folder`` (module docstring), which must not exist yet (its parent must):
    {'documents', 'files', 'bytes', 'manifest_sha256', 'encounter_ids', 'destroyed', 'reports', 'decisions', 'answers',
    'audit_rows', 'diagnoses', 'found_answers', 'dictations', 'unsigned_dictations'}. ExportRefused when the folder
    cannot be made."""
    now = now or timezone.now()
    root = Path(folder)
    if not root.is_absolute():
        raise ExportRefused('The export folder must be an absolute path.')
    try:
        root.mkdir(mode=0o700)
    except FileExistsError:
        raise ExportRefused('The export folder already exists; an export is written once, into a new folder.') from None
    except OSError as exc:
        raise ExportRefused(f'The export folder cannot be made ({type(exc).__name__}).') from None
    os.chmod(root, 0o700)
    try:
        return _export_into(workspace, root, now)
    except BaseException:
        # a half-written export is a stray copy of PHI: the folder this run made goes with it - or ExportKept says it
        # could not (raised from the failure)
        discard_export(root)
        raise


def discard_export(root) -> None:
    """Remove a practice export's folder - export_practice's own, which nothing else writes into (it did not exist
    before) - and everything in it: on a failure inside export_practice, and when the export's 'exported'
    DisposalEvent cannot be written (export_workspace; refutation failclosed-6). Every entry is tried, a symbolic link
    removed and never followed; ExportKept when the folder is still there afterwards, so "nothing was kept" is said
    only when it is true."""
    root = Path(root)
    try:
        entries = sorted(root.rglob('*'), key=lambda item: len(item.parts), reverse=True)
    except OSError:
        entries = []  # what cannot be listed is found below: the folder stays
    for path in entries:
        try:
            if path.is_dir() and not path.is_symlink():
                path.rmdir()
            else:
                path.unlink(missing_ok=True)
        except OSError:
            continue  # the others are removed all the same; the folder stays, and that is said
    try:
        root.rmdir()
    except OSError:
        pass  # gone already, or still there: said below
    if os.path.lexists(root):
        raise ExportKept(EXPORT_KEPT)


def _dictations_into(workspace, root: Path, every_file) -> list:
    """The practice's signed dictations (dictation.export), each in a folder of its own: the manifest's rows of them."""
    rows = []
    (root / 'dictations').mkdir(mode=0o700)
    for signature in dictation_export.signed(workspace):
        record, folder = dictation_export.record(signature), f'dictations/{dictation_export.folder(signature)}'
        (root / folder).mkdir(mode=0o700)
        written = {f'{folder}/{name}': _write(root / folder / name, data) for name, data in
                   (*dictation_export.files(signature), ('record.json', _json_bytes(record)))}
        every_file.update(written)
        rows.append({'id': record['id'], 'folder': folder, 'title': record['note'] and record['note']['title'],
                     'signed_by': record['signed_by'], 'signed_at': record['signed_at'], 'document': record['document'],
                     'adds_to': record['adds_to'], 'files': [{'path': path, **item} for path, item in written.items()]})
    return rows


def _export_into(workspace, root: Path, now) -> dict:
    reader = SimpleNamespace(can_review=False)  # the practice's records, read as a viewer reads them
    every_file, codes, decisions, answers, documents = {}, [], [], [], []
    diagnoses, found_answers = [], []  # release 3 (R3-17)
    encounters = models.Encounter.objects.filter(workspace_id=workspace.pk).select_related(
        'current_revision').order_by('created_at', 'pk')
    (root / 'documents').mkdir(mode=0o700)
    exported, destroyed = [], []
    for encounter in encounters:
        if encounter.destroyed_at is not None:
            destroyed.append({'id': str(encounter.pk), 'destroyed_at': customer.iso(encounter.destroyed_at)})
            continue
        exported.append(str(encounter.pk))
        home = root / 'documents' / str(encounter.pk)
        home.mkdir(mode=0o700)
        files = document_files(encounter, every_report=True)
        record = record_json(encounter, reader, now=now)
        files.append(('record.json', _json_bytes(record)))
        files.append((NOTICE_FILE, notice_bytes()))  # release 3.1 (R4-7): what its bundle holds
        written = []
        for path, data in files:
            target = home / path
            target.parent.mkdir(mode=0o700, exist_ok=True)
            written.append({'path': path, **_write(target, data)})
        manifest = {'format': FORMAT, 'document': str(encounter.pk), 'generated_at': customer.iso(now),
                    'files': written}
        written.append({'path': 'manifest.json', **_write(home / 'manifest.json', _json_bytes(manifest))})
        for item in written:
            every_file[f'documents/{encounter.pk}/{item["path"]}'] = item
        document = record['document']
        documents.append({'id': str(encounter.pk), 'folder': f'documents/{encounter.pk}', 'title': encounter.title,
                          'created_at': customer.iso(encounter.created_at), 'state': document['state'],
                          'service_date': document['context']['service_date'],
                          'insurance': document['context']['insurance'],
                          'service_date_corrected': document['service_date_corrected'],  # release 3: the manifest's
                          'files': [{'path': f'documents/{encounter.pk}/{item["path"]}', 'bytes': item['bytes'],
                                     'sha256': item['sha256']} for item in written]})
        for round_ in record['rounds']:
            for row in round_['codes']:
                # release 3: the pointers and the CPT-line fact go to the manifest; codes.csv keeps release 2's columns
                codes.append({'document': str(encounter.pk), 'round': round_['number'], 'line': row['line'],
                              'code': row['code'], 'units': row['units'], 'modifiers': row['modifiers'],
                              'status': row['status'], 'decision': (row['decision'] or {}).get('action'),
                              'decided_by': (row['decision'] or {}).get('by'),
                              'decided_at': (row['decision'] or {}).get('at'), 'diagnoses': row['diagnoses'],
                              'second_check_diagnoses': row['second_check_diagnoses'],
                              'fact': (row['reference'] or {}).get('text'),
                              # the anesthesia build's S6: the manifest's too, an anesthesia round's code rows', which
                              # alone carry them (plain_rows; the lead's D1152); codes.csv keeps release 2's columns
                              **{key: row[key] for key in ANESTHESIA_LINE_KEYS if key in row}})
            for row in round_['decisions']:
                decisions.append({'document': str(encounter.pk), 'round': round_['number'], **row})
            for row in round_['answers']:
                answers.append({'document': str(encounter.pk), 'round': round_['number'], **row})
            for row in round_['diagnoses']:
                diagnoses.append({'document': str(encounter.pk), 'round': round_['number'], 'line': row['line'],
                                  'letter': row['letter'], 'code': row['code'], 'title': row['title'],
                                  'status': row['status'], 'note': row['reference']['text'],
                                  'checked_on_read': row['reference']['checked_on_read'],
                                  'decision': (row['decision'] or {}).get('action'),
                                  'decided_by': (row['decision'] or {}).get('by'),
                                  'decided_at': (row['decision'] or {}).get('at')})
            for row in round_['found_answers']:
                found_answers.append({'document': str(encounter.pk), 'round': round_['number'], **row})
    dictations, unsigned = _dictations_into(workspace, root, every_file), dictation_export.unsigned(workspace)
    trail = _audit_trail(workspace)
    tables = {
        'documents.csv': (documents, ['id', 'folder', 'title', 'created_at', 'state', 'service_date', 'insurance']),
        'codes.csv': (codes, ['document', 'round', 'line', 'code', 'units', 'modifiers', 'status', 'decision',
                              'decided_by', 'decided_at']),
        'decisions.csv': (decisions, ['document', 'round', 'line', 'code', 'id', 'action', 'by', 'at', 'note']),
        'answers.csv': (answers, ['document', 'round', 'question', 'answer', 'by', 'at']),
        'audit.csv': (trail, ['at', 'event', 'document', 'by', 'data']),
        # release 3 (R3-17): header only when the practice has none
        'diagnoses.csv': (diagnoses, ['document', 'round', 'line', 'letter', 'code', 'title', 'status', 'note',
                                      'checked_on_read', 'decision', 'decided_by', 'decided_at']),
        'found_answers.csv': (found_answers, ['document', 'round', 'id', 'question', 'state', 'quotes', 'reading',
                                              'acts']),
        'dictations.csv': (dictations, ['id', 'folder', 'title', 'signed_by', 'signed_at', 'document', 'adds_to']),
    }
    for name, (rows, fields) in tables.items():
        every_file[name] = {'path': name, **_write(root / name, _csv(rows, fields))}
    # release 3.1 (R4-7): the AMA's line beside the tables, which show CPT® codes and carry no notice of their own
    every_file[NOTICE_FILE] = {'path': NOTICE_FILE, **_write(root / NOTICE_FILE, notice_bytes())}
    manifest = {'format': PRACTICE_FORMAT, 'notice': ama.AMA_LINE, 'generated_at': customer.iso(now),
                'workspace': {'id': str(workspace.pk), 'name': workspace.name},
                'documents': documents, 'destroyed_documents': destroyed, 'codes': codes, 'decisions': decisions,
                'answers': answers, 'audit_trail': trail, 'diagnoses': diagnoses, 'found_answers': found_answers,
                'dictations': dictations, 'unsigned_dictations': unsigned,
                'files': [{'path': path, 'bytes': item['bytes'], 'sha256': item['sha256']}
                          for path, item in sorted(every_file.items())]}
    manifest_bytes = _json_bytes(manifest)
    every_file['manifest.json'] = {'path': 'manifest.json', **_write(root / 'manifest.json', manifest_bytes)}
    sums = ''.join(f'{item["sha256"]}  {path}\n' for path, item in sorted(every_file.items()))
    _write(root / 'SHA256SUMS', sums.encode('utf-8'))
    return {'documents': len(exported), 'encounter_ids': exported, 'destroyed': len(destroyed),
            'files': len(every_file) + 1, 'bytes': sum(item['bytes'] for item in every_file.values()) + len(sums),
            'manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest(),
            'reports': sum(1 for path in every_file if '/reports/' in path), 'decisions': len(decisions),
            'answers': len(answers), 'audit_rows': len(trail), 'diagnoses': len(diagnoses),
            'found_answers': len(found_answers), 'dictations': len(dictations), 'unsigned_dictations': unsigned}
