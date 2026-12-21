"""Release 3.2 (D499, D503): the CMS reference facts the second check is given - in a round coded with ICD-10 on and made
with CMS_FACTS 'checker' (studio.features.cms_facts_for), and only there - for the codes and modifiers the first coder
wrote, each exactly as written, as CMS's files state them for the round's date of service. Facts, never rules: nothing
here holds, drops, adds, changes or annotates a line, and nothing but the checker's request reads what it renders
(studio.jobs is its one importer; the combination, studio.fable.result.combine, never sees it: D358, D497).

The lead's first cut (D503), three facts, each from one installed kind (studio.reference.importers), and the anesthesia
build's fourth (item 4):
1. PTP (cms-ptp-practitioner): for each pair of distinct codes the first coder listed - every line, whatever its status
   - each edit row of the pair, either code in column 1, in effect on the date of service (effective on or before it,
   and deleted, if at all, after it - so a pair's several rows are each read, and a deleted edit is not told): its
   column 1 and column 2 codes and its modifier indicator, as the newest installed version's file writes them (the
   sources, below); and once, when an edit is told, the indicator legend as the file's own header states it.
2. HCPCS_MODIFIERS (cms-hcpcs-modifiers): for each modifier written on a listed line, exactly as written, CMS's long
   descriptor - the modifier's definition, as CMS wrote it, whatever its words; never its short descriptor, an
   abbreviation that can drop the condition telling a right modifier from a wrong one, which the importer never
   keeps (refutation round 2, F-r2-0-1 and F-r2-1-0) -, when the quarter's HCPCS file holds that modifier and it is in
   effect on the date (added on or before it, terminated, if at all, on or after it). A modifier the file does not
   hold is told nothing - every CPT modifier among them: the importer never stores one (AMA content).
3. MUE (cms-mue-practitioner): for each code listed, exactly as written, its practitioner MUE value, adjudication
   indicator and rationale, under the table's own column names - never a value of 0 (refutation round 2, F-r2-0-0): an
   MUE of 0 is Medicare's non-payment of the code under another column's name (its rationale 'CMS Policy', or 'Oral
   Medication; Not Payable'), the fee-schedule status and payment wording D503 cut - and D504 lists a code a payer
   never pays separately as the coding rules say. So a row of 0 is told on no claim, its line ready or not: one plain
   condition on the stored value, never a code, a list or a rationale's words.
4. ANESTHESIA_BASE_UNITS (cms-anesthesia-base-units; the anesthesia build's S4, rulings R3 (c) and (d)): for each code
   listed, exactly as written, its base units as CMS's anesthesia base units file states them, under the file's own
   column words (BASE_UNITS_LINE) - told only in an anesthesia round of a Medicare claim (ANESTHESIA_TABLES, below),
   whose checker's text says the facts may give CMS's base units for codes on the lines (prompts.CHECKER_SYSTEM_ANES's
   base-units sentence, written in S2 for this step). The reader is never told them (R3 (c)), and nothing reads them as
   a line's units: they are the checker's facts alone. A row this module cannot read as the importer writes it -
   {'base_units': a whole number from importers.BASE_UNITS_LEAST to BASE_UNITS_MOST} - gives that code no fact, never
   a guessed one (logged), and the round goes on: a row read is the file's value - but never a value of 0 (the
   anesthesia build's S5, by the lead's decision on S4): the file's one 0 is the unlisted anesthesia code's, which has
   no national base unit and is priced by the contractor, and a 0 told to a checker asked to compare for the highest
   would rank it lowest. So a row of 0 is told on no claim, as an MUE of 0 is not (item 3): one plain condition on the
   stored value, read once the row reads, never a code or a list; every other row is told as before.
A code, a pair or a modifier no row holds is told nothing, and no sentence says so (D503: no sentence in our words).
Nothing is looked up by a code family, a range, a list, a specialty or the note's words, and this module holds no code.

The sources (context_entry, checker_block). Which source of each kind a round reads is chosen when the round is made:
for the MUE table, the HCPCS modifiers and the anesthesia base units, the one store.applied_sources applies to its
date of service - its window holds the date, and no other source of its kind does; for the PTP edits, the newest
installed version whose window does not end before the date (refutation round 1, F-r1-1-0: CMS's newest file states
every edit's history by its own effective and deletion dates and corrects the versions before it - a deletion back
to an edit's first day, a changed modifier indicator - so a superseded version is never read because the date falls
in its quarter, and a date in a quarter whose version is published nowhere is answered too; its block names it by its
version alone, PTP_SOURCE) - kept in the round's context under CONTEXT_KEY by kind, key and sha256. So every pass of a
round reads the same sources: a source installed between two passes - a Resume, a requeue - changes nothing for it
(R3-6), and a kept source that is no longer installed as kept fails the round before its checker is sent
(KeptSourcesChanged: fail closed, as studio.jobs._told_release is). No date of service, or no source covering it:
nothing is kept, and the checker is sent what it is sent today. A database error while the facts are read leaves the
block out of that request (logged; the round goes on, as studio.jobs._lookup does for the ICD-10-CM lists).

Whose tables (refutation round 1, F-r1-0-0 and F-r1-0-2). The PTP edits and the MUE table are Medicare's NCCI tables
(MEDICARE_TABLES): a round keeps them only when the insurance its context keeps is MEDICARE (studio.jobs.INSURANCE's
Medicare value), and a round for any other claim - Medicaid, commercial or other, or not given - keeps the HCPCS Level
II modifiers alone, the national code set's. A scope on a Medicare source, chosen once when the round is made, never a
coding rule: a Medicare value is not told beside another payer's claim (a bilateral code's MUE of 1, Medicare's
one-line format, where the payer's format is the question). An MUE of 0 - Medicare's non-payment beside a right
consultation, orthotic or bone graft line - is told beside no claim at all, Medicare's included (item 3).
CMS's anesthesia base units (item 4) are Medicare's (MEDICARE_TABLES: ruling R3 (d), "a Medicare value is not told
beside another payer's claim") and an anesthesia round's alone (ANESTHESIA_TABLES: the anesthesia build's S4): a round
keeps them only when its context's insurance is MEDICARE and it is an anesthesia round - studio.jobs says which, from
the mark the round is made with (context_snapshot) and reads back (round_anesthesia), never the live workspace. Every
other round - the other categories', a DX round, an anesthesia round of any other claim or of none - keeps exactly the
kinds it kept before them, so its context, its block and its requests are as before, byte for byte; a round that is
not one of them keeping the kind is a context no round is made with, and fails closed (kept_sources).

The block (render): HEADING - its only framing, as icd10cm.FACTS_HEADING is the ICD-10-CM facts' -, the sources it
draws on with their releases and windows (a PTP version by its release alone), then one line per code's MUE, per edit,
per modifier and - in an anesthesia round of a Medicare claim - per code's base units, each label this module's
(LABELS) and each value a stored row's, word for word, each value on one line. Nothing of the note, the reader's
reasons or questions reaches it: a code or a modifier is written only when a stored row is keyed by it, a line label
only as the first coder's line list gives it. A block longer than MAX_BLOCK_CHARS is not sent at all (logged), never
cut: a reader that listed more codes than any note holds gives no facts rather than part of them.
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Optional

from django.db import DatabaseError, transaction
from django.db.models import Q

from studio.models import ReferenceCodeFact, ReferenceSource
from studio.reference import store
from studio.reference.importers import (ANESTHESIA_BASE_UNITS, BASE_UNITS_LEAST, BASE_UNITS_MOST, HCPCS_MODIFIERS,
                                        LEVEL_II_MODIFIER, PTP, PTP_LEGEND_ROW)
from studio.reference.store import MUE

log = logging.getLogger(__name__)

# The round's context key (studio.jobs.context_snapshot) and the mode it is kept for: a round made with CMS_FACTS
# 'checker' in a round coded with ICD-10 on (D503)
CONTEXT_KEY = 'cms_facts'
CHECKER = 'checker'
# The kinds, in the order their sources are named and kept and their lines are told - the anesthesia build's S4
# appending CMS's anesthesia base units, so the three before it keep their places in every round
KINDS = (MUE, PTP, HCPCS_MODIFIERS, ANESTHESIA_BASE_UNITS)
# Medicare's tables, kept only for a round whose context's insurance is MEDICARE (refutation round 1, F-r1-0-0 and
# F-r1-0-2; ruling R3 (d) for the base units): the value studio.jobs.INSURANCE gives a Medicare claim (held equal by
# tests/test_cms_facts.py)
MEDICARE = 'medicare'
MEDICARE_TABLES = (MUE, PTP, ANESTHESIA_BASE_UNITS)
# The anesthesia build's S4: the kinds kept only for an anesthesia round (studio.jobs passes whether a round is one)
ANESTHESIA_TABLES = (ANESTHESIA_BASE_UNITS,)
MAX_BLOCK_CHARS = 16000

HEADING = ("Reference facts from CMS's files for the codes and modifiers the first coder listed, for the date of "
           "service {day} (CMS's own values and words; facts, not advice):")
SOURCES = 'Sources: '
# each source named with its program: the PTP edits and the MUEs are Medicare's NCCI tables (kept only for a Medicare
# claim: MEDICARE_TABLES); the HCPCS Level II modifiers are the national code set's
SOURCE_NAMES = {PTP: 'CMS Medicare NCCI practitioner procedure-to-procedure (PTP) edits',
                MUE: 'CMS Medicare NCCI practitioner MUE table',
                HCPCS_MODIFIERS: 'CMS HCPCS Level II modifiers (Alpha-Numeric HCPCS file)',
                ANESTHESIA_BASE_UNITS: 'CMS Medicare anesthesia base units by CPT code'}
SOURCE = '{name} {release}, {start} to {end}'
# a PTP version by its release alone: the newest version answers every earlier date by its rows' own dates, so the
# quarter it is effective for need not hold the date of service (refutation round 1, F-r1-1-0)
PTP_SOURCE = '{name} {release}'
MUE_LINE = ('MUE {code} ({lines}): Practitioner Services MUE Values {value}; MUE Adjudication Indicator {indicator} '
            '{label}; MUE Rationale {rationale}')
EDIT_LINE = 'PTP edit: Column 1 {column_1}, Column 2 {column_2}, Modifier indicator {indicator}'
LEGEND_LINE = "PTP modifier indicator legend, as the PTP file's header states it: {legend}"
MODIFIER_LINE = 'HCPCS Level II modifier {modifier} ({lines}): {descriptor}'
# The anesthesia build's S4: a code's base units under the file's own column words - its header writes 2022 above BASE
# above UNIT (importers.BASE_UNITS_HEADER, which the importer holds both members to)
BASE_UNITS_LINE = 'Anesthesia base units {code} ({lines}): 2022 BASE UNIT {base_units}'
# every label a block is made of, for the provenance test (tests/test_cms_facts.py)
LABELS = (HEADING, SOURCES, SOURCE, PTP_SOURCE, MUE_LINE, EDIT_LINE, LEGEND_LINE, MODIFIER_LINE, BASE_UNITS_LINE)


class KeptSourcesChanged(ValueError):
    """A round's kept sources are not what it was made with - a kept source no longer installed, of another kind or
    file, or no longer covering the date - or its context entry is not the shape context_entry writes. Raised before
    anything is sent: the coding stage's unexpected error fails the round (fail closed; a Retry makes a new round)."""


# --- the round's sources, chosen when it is made ---------------------------------------------------------------------

def kinds_for(insurance, anesthesia=False) -> tuple:
    """The kinds a round of a claim to ``insurance`` (its context's 'insurance') keeps, in KINDS' order: for MEDICARE,
    the three of release 3.2 - and, in an anesthesia round alone (``anesthesia`` True: the anesthesia build's S4), CMS's
    anesthesia base units too (ANESTHESIA_TABLES); for any other value - another payer's claim, or one not given - every
    kind but Medicare's tables (MEDICARE_TABLES), the base units among them. Every round but an anesthesia round of a
    Medicare claim gets exactly the kinds it got before the base units were added."""
    return tuple(kind for kind in KINDS if (insurance == MEDICARE or kind not in MEDICARE_TABLES)
                 and (anesthesia is True or kind not in ANESTHESIA_TABLES))


def context_entry(service_date: Optional[date], insurance, anesthesia=False) -> dict:
    """What a round made with CMS_FACTS 'checker' keeps under CONTEXT_KEY: {'mode': 'checker', 'sources': [{'kind',
    'key', 'sha256'}, ...]} - for each kind kinds_for(``insurance``, ``anesthesia``) gives (the round's insurance as its
    context keeps it, and whether it is an anesthesia round, as studio.jobs marks it: Medicare's tables only for a
    Medicare claim, and the anesthesia base units only for an anesthesia round of one), the source that applies to
    ``service_date`` (the round's date of service as studio.jobs._lists_date reads it) - store.applied_sources' for the
    MUE table, the modifiers and the base units, newest_ptp's for the PTP edits -, in KINDS' order; [] with no date or
    no source covering it; None when the sources could not be read (a database error, logged: that round is told no
    facts). One statement, none without a date, in a savepoint of its own (its two statements beside it), so a failed
    read never aborts the transaction the round is made in."""
    if service_date is None:
        return {'mode': CHECKER, 'sources': []}
    kinds = kinds_for(insurance, anesthesia)
    try:
        with transaction.atomic():
            installed = [store.source_info(row) for row in ReferenceSource.objects.filter(kind__in=kinds)]
    except DatabaseError:
        log.warning('the CMS reference sources could not be read for a new round; it is told no CMS facts')
        return {'mode': CHECKER, 'sources': None}
    applied = store.applied_sources([source for source in installed if source.kind != PTP], service_date)
    newest = newest_ptp(installed, service_date)
    if newest is not None:
        applied[PTP] = newest
    return {'mode': CHECKER, 'sources': [{'kind': kind, 'key': applied[kind].key, 'sha256': applied[kind].sha256}
                                         for kind in kinds if kind in applied]}


def newest_ptp(installed, service_date: date):
    """The PTP version a round dated ``service_date`` reads (refutation round 1, F-r1-1-0): of the ``installed`` sources
    (store.source_info's) of kind PTP whose window does not end before the date, the newest - the latest window start;
    None when no version's window reaches the date, or when two versions start on that day (which one is current cannot
    be told, as store.applied_sources leaves two sources covering one date; the importer refuses both). CMS's newest
    file states every edit's history by its effective and deletion dates and corrects the versions before it, so it
    answers each earlier date, its rows' own dates applied when they are read (_in_effect)."""
    reaching = [source for source in installed
                if source.kind == PTP and service_date <= date.fromisoformat(source.effective_end)]
    if not reaching:
        return None
    start = max(source.effective_start for source in reaching)
    newest = [source for source in reaching if source.effective_start == start]
    return newest[0] if len(newest) == 1 else None


def kept_sources(entry, insurance, anesthesia=False) -> Optional[list]:
    """The sources a round's context entry keeps ([{'kind', 'key', 'sha256'}]), or None for an entry whose sources could
    not be read; KeptSourcesChanged for any entry context_entry does not write - among them one keeping a kind
    kinds_for(``insurance``, ``anesthesia``), the round's own insurance and mark, does not give (a Medicare table kept
    for another payer's claim; the anesthesia base units kept for a round that is not an anesthesia round)."""
    if not isinstance(entry, dict) or set(entry) != {'mode', 'sources'} or entry['mode'] != CHECKER:
        raise KeptSourcesChanged('the round\'s CMS facts entry is not the shape a round is made with')
    sources = entry['sources']
    if sources is None:
        return None
    kinds = kinds_for(insurance, anesthesia)
    if (not isinstance(sources, list)
            or not all(isinstance(item, dict) and set(item) == {'kind', 'key', 'sha256'}
                       and item['kind'] in kinds and all(isinstance(item[name], str) for name in item)
                       for item in sources)
            or len({item['kind'] for item in sources}) != len(sources)):
        raise KeptSourcesChanged('the round\'s CMS facts entry is not the shape a round of its claim is made with')
    return sources


# --- the facts, read for the first coder's lines ---------------------------------------------------------------------

def lookup(lines: list, service_date: date, kept: list) -> dict:
    """The facts for the first coder's ``lines`` (studio.fable.result.listing's 'lines': each {'line', 'code',
    'modifiers', ...}, every status) on ``service_date`` from the ``kept`` sources (kept_sources): a plain dict
      {'date': ISO, 'sources': [{'kind', 'release', 'start', 'end'} of each kept source a fact below came from, in
                                KINDS' order],
       'mue': [{'code', 'lines', 'value', 'indicator', 'label', 'rationale'} per listed code with a row of a value
               above 0 (item 3 above)],
       'edits': [{'column_1', 'column_2', 'indicator'} per edit row in effect on the date, per pair of listed codes],
       'legend': the PTP file's legend when an edit is told, else None,
       'modifiers': [{'modifier', 'lines', 'descriptor'} per written modifier with a row in effect on the date]}
    and - only when the anesthesia base units are kept (an anesthesia round of a Medicare claim: the anesthesia build's
    S4), so every other round's dict is as before - 'base_units': [{'code', 'lines', 'base_units'} per listed code with
    a row it can read of a value above 0 (_base_units; the anesthesia build's S5, item 4 above)].
    Each key as written - nothing trimmed, folded or corrected. Two statements: the kept sources, then their rows for
    these keys. KeptSourcesChanged when a kept source is not installed as kept or does not cover the date - a PTP
    version covering every date up to its window's end (newest_ptp), any other source its window alone."""
    sources = {row.key: row for row in ReferenceSource.objects.filter(key__in=[item['key'] for item in kept])}
    by_kind = {}
    for item in kept:
        row = sources.get(item['key'])
        if (row is None or row.kind != item['kind'] or row.sha256 != item['sha256']
                or service_date > row.effective_end
                or (row.kind != PTP and service_date < row.effective_start)):
            raise KeptSourcesChanged(f'the CMS source {item["key"]} this round was made with is not installed as it '
                                     'was, or does not cover its date of service')
        by_kind[item['kind']] = row
    codes, modifiers = _keys(lines)
    wanted = Q(pk__in=[])
    if MUE in by_kind and codes:
        wanted |= Q(source_id=by_kind[MUE].pk, code__in=list(codes))
    if PTP in by_kind and len(codes) > 1:
        wanted |= Q(source_id=by_kind[PTP].pk, code__in=[*codes, PTP_LEGEND_ROW])
    if HCPCS_MODIFIERS in by_kind and modifiers:
        wanted |= Q(source_id=by_kind[HCPCS_MODIFIERS].pk, code__in=list(modifiers))
    if ANESTHESIA_BASE_UNITS in by_kind and codes:
        wanted |= Q(source_id=by_kind[ANESTHESIA_BASE_UNITS].pk, code__in=list(codes))
    rows = {}
    for source_id, code, facts in (ReferenceCodeFact.objects.filter(wanted, modifier='')
                                   .values_list('source_id', 'code', 'facts')):
        rows[(source_id, code)] = facts
    found = {'date': service_date.isoformat(), 'sources': [], 'mue': [], 'edits': [], 'legend': None,
             'modifiers': []}
    if MUE in by_kind:
        found['mue'] = _mue(codes, rows, by_kind[MUE].pk)
    if PTP in by_kind:
        found['edits'] = _edits(list(codes), rows, by_kind[PTP].pk, service_date)
        if found['edits']:
            legend = rows.get((by_kind[PTP].pk, PTP_LEGEND_ROW))
            if not isinstance(legend, dict) or not isinstance(legend.get('legend'), str):
                raise KeptSourcesChanged(f'the PTP source {by_kind[PTP].key} holds no legend')
            found['legend'] = legend['legend']
    if HCPCS_MODIFIERS in by_kind:
        found['modifiers'] = _modifiers(modifiers, rows, by_kind[HCPCS_MODIFIERS].pk, service_date)
    if ANESTHESIA_BASE_UNITS in by_kind:
        found['base_units'] = _base_units(codes, rows, by_kind[ANESTHESIA_BASE_UNITS].pk)
    told = {MUE: found['mue'], PTP: found['edits'], HCPCS_MODIFIERS: found['modifiers'],
            ANESTHESIA_BASE_UNITS: found.get('base_units', [])}
    found['sources'] = [{'kind': kind, 'release': by_kind[kind].release,
                         'start': by_kind[kind].effective_start.isoformat(),
                         'end': by_kind[kind].effective_end.isoformat()}
                        for kind in KINDS if kind in by_kind and told[kind]]
    return found


def _keys(lines) -> tuple[dict, dict]:
    """({code: [its lines]}, {modifier: [its lines]}) of the first coder's lines, each code and modifier exactly as
    written (a string), in the order first written; a line, a code or a modifier of any other shape gives nothing - and
    a modifier that is not of the Level II shape (importers.LEVEL_II_MODIFIER: a letter first) is never looked up, so a
    CPT modifier's definition could not be told even if a row held one (the importer refuses any such file)."""
    codes, modifiers = {}, {}
    for line in lines if isinstance(lines, list) else ():
        if not isinstance(line, dict) or not isinstance(line.get('line'), str):
            continue
        if isinstance(line.get('code'), str):
            codes.setdefault(line['code'], [])
            if line['line'] not in codes[line['code']]:
                codes[line['code']].append(line['line'])
        for modifier in line.get('modifiers') if isinstance(line.get('modifiers'), list) else ():
            if isinstance(modifier, str) and LEVEL_II_MODIFIER.fullmatch(modifier):
                modifiers.setdefault(modifier, [])
                if line['line'] not in modifiers[modifier]:
                    modifiers[modifier].append(line['line'])
    return codes, modifiers


def _mue(codes: dict, rows: dict, source_id) -> list:
    found = []
    for code, labels in codes.items():
        facts = rows.get((source_id, code))
        if facts is None:
            continue
        mai = facts.get('mai') if isinstance(facts, dict) else None
        if not (isinstance(mai, dict) and isinstance(facts.get('rationale'), str) and type(facts.get('value')) is int
                and type(mai.get('indicator')) is int and isinstance(mai.get('label'), str)):
            raise KeptSourcesChanged(f'the MUE row of {code} is not the shape the importer writes')
        if facts['value'] == 0:  # Medicare's non-payment of the code, never told (item 3; refutation round 2, F-r2-0-0)
            continue
        found.append({'code': code, 'lines': list(labels), 'value': facts['value'], 'indicator': mai['indicator'],
                      'label': mai['label'], 'rationale': facts['rationale']})
    return found


def _in_effect(edit, day: str) -> bool:
    """An edit row [effective, deletion or None, indicator] in effect on ``day`` (ISO): effective on or before it, and
    deleted, if at all, after it."""
    return edit[0] <= day and (edit[1] is None or day < edit[1])


def _edits(codes: list, rows: dict, source_id, service_date: date) -> list:
    day, found = service_date.isoformat(), []
    for index, first in enumerate(codes):
        for second in codes[index + 1:]:
            for column_1, column_2 in ((first, second), (second, first)):
                facts = rows.get((source_id, column_1))
                pair = facts.get(column_2) if isinstance(facts, dict) else None
                if pair is None:
                    continue
                if not (isinstance(pair, list) and all(
                        isinstance(edit, list) and len(edit) == 3 and isinstance(edit[0], str)
                        and (edit[1] is None or isinstance(edit[1], str)) and isinstance(edit[2], str)
                        for edit in pair)):
                    raise KeptSourcesChanged(f'the PTP row of {column_1} is not the shape the importer writes')
                for edit in pair:
                    told = {'column_1': column_1, 'column_2': column_2, 'indicator': edit[2]}
                    if _in_effect(edit, day) and told not in found:
                        found.append(told)
    return found


def _modifiers(modifiers: dict, rows: dict, source_id, service_date: date) -> list:
    """Each written modifier's long descriptor in effect on the date. A row of any other shape - refutation round 1's,
    its short descriptor under 'short_descriptor', among them - fails closed (KeptSourcesChanged), so no abbreviation
    is told from a source imported between refutation rounds 1 and 2 (F-r2-0-1, F-r2-1-0)."""
    day, found = service_date.isoformat(), []
    for modifier, labels in modifiers.items():
        facts = rows.get((source_id, modifier))
        if facts is None:
            continue
        if not (isinstance(facts, dict) and set(facts) == {'descriptor', 'added', 'terminated'}
                and isinstance(facts['descriptor'], str) and isinstance(facts['added'], str)
                and (facts['terminated'] is None or isinstance(facts['terminated'], str))):
            raise KeptSourcesChanged(f'the HCPCS row of modifier {modifier} is not the shape the importer writes')
        if facts['added'] <= day and (facts['terminated'] is None or day <= facts['terminated']):
            found.append({'modifier': modifier, 'lines': list(labels), 'descriptor': facts['descriptor']})
    return found


def _base_units(codes: dict, rows: dict, source_id) -> list:
    """The anesthesia build's S4: each listed code's base units, as its row states them, with the lines that list it.
    The row reader fails closed: a row it cannot read as the importer writes it - a dict holding 'base_units' alone,
    a whole number (an int, never a bool, a float or a text) from BASE_UNITS_LEAST to BASE_UNITS_MOST - gives that code
    no fact, never a guessed one (logged; the round goes on, its other facts told). The window is the source's (its
    window holds the date: lookup), so no row is read by a date of its own. The anesthesia build's S5: a row that reads
    and states 0 is told nothing (module docstring, item 4), its shape read first, as _mue reads an MUE of 0."""
    found = []
    for code, labels in codes.items():
        facts = rows.get((source_id, code))
        if facts is None:
            continue
        value = facts.get('base_units') if isinstance(facts, dict) and set(facts) == {'base_units'} else None
        if type(value) is not int or not BASE_UNITS_LEAST <= value <= BASE_UNITS_MOST:
            log.warning('the CMS anesthesia base units row of %s is not the shape the importer writes; it is told no '
                        'base units', code)
            continue
        if value == 0:  # the anesthesia build's S5 (D1119): a 0 - the unlisted code's - never told, as an MUE of 0
            continue
        found.append({'code': code, 'lines': list(labels), 'base_units': value})
    return found


# --- the block -------------------------------------------------------------------------------------------------------

def _one_line(value) -> str:
    """A stored value as the block writes it: its text, each run of white space one space, so no value can start a line
    of its own (the importers already store it so)."""
    return ' '.join(str(value).split())


def render(found: dict) -> str:
    """The block the second check is told, from lookup's dict alone (so the same facts give the same request, byte for
    byte): HEADING, the sources line, then a line per code's MUE, per edit (and the legend once after them), per
    modifier and - when lookup kept them (the anesthesia build's S4) - per code's base units; '' when nothing was
    found."""
    if not (found['mue'] or found['edits'] or found['modifiers'] or found.get('base_units')):
        return ''
    names = '; '.join((PTP_SOURCE if item['kind'] == PTP else SOURCE).format(
        name=SOURCE_NAMES[item['kind']], release=_one_line(item['release']), start=item['start'], end=item['end'])
        for item in found['sources'])
    lines = [HEADING.format(day=found['date']), f'{SOURCES}{names}']
    lines += [MUE_LINE.format(code=_one_line(item['code']), lines=', '.join(item['lines']), value=item['value'],
                              indicator=item['indicator'], label=_one_line(item['label']),
                              rationale=_one_line(item['rationale'])) for item in found['mue']]
    lines += [EDIT_LINE.format(column_1=_one_line(item['column_1']), column_2=_one_line(item['column_2']),
                               indicator=_one_line(item['indicator'])) for item in found['edits']]
    if found['edits']:
        lines.append(LEGEND_LINE.format(legend=_one_line(found['legend'])))
    lines += [MODIFIER_LINE.format(modifier=_one_line(item['modifier']), lines=', '.join(item['lines']),
                                   descriptor=_one_line(item['descriptor'])) for item in found['modifiers']]
    lines += [BASE_UNITS_LINE.format(code=_one_line(item['code']), lines=', '.join(item['lines']),
                                     base_units=item['base_units']) for item in found.get('base_units', ())]
    return '\n'.join(lines)


def checker_block(context, lines: list, service_date: Optional[date], anesthesia=False) -> str:
    """The block for the checker of a round (studio.jobs, the facts slot): '' for a round made without CONTEXT_KEY - a
    round made with CMS_FACTS off, or coded with ICD-10 off, or before release 3.2 - and for one that keeps no source
    (no date, nothing covering it, or its sources not read); else lookup's facts for ``lines`` on ``service_date``
    rendered - '' when none was found, and '' (logged) when they could not be read (a database error, in a savepoint
    of its own) or the block would pass MAX_BLOCK_CHARS. ``anesthesia``: whether the round is an anesthesia round, as
    studio.jobs reads it from the round's own mark (the anesthesia build's S4). KeptSourcesChanged for an entry of
    another shape - one keeping a Medicare table though the context's insurance is not MEDICARE, or the anesthesia base
    units though the round is not an anesthesia round, among them - or a kept source no longer installed as kept (fail
    closed)."""
    entry = context.get(CONTEXT_KEY) if isinstance(context, dict) else None
    if entry is None:
        return ''
    kept = kept_sources(entry, context.get('insurance'), anesthesia)
    if not kept or service_date is None:
        return ''
    try:
        with transaction.atomic():
            found = lookup(lines, service_date, kept)
    except DatabaseError:
        log.warning('the CMS reference facts could not be read; the second check is sent without them')
        return ''
    block = render(found)
    if len(block) > MAX_BLOCK_CHARS:
        log.warning('the CMS reference facts came to %d characters, past %d; the second check is sent without them',
                    len(block), MAX_BLOCK_CHARS)
        return ''
    return block
