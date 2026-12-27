"""What CMS's own file says of a HCPCS Level II code the first coder wrote that is not in force on the date of service,
for the second check alone (rulings HE-1 to HE-4, docs/foundation/rulings/2026-12-27-cpt-studio-hcpcs-entries.md).
studio.jobs alone imports this module.

A coder knows the codes of its training time, and a code CMS has ended since looks like any other to it. CMS's
quarterly Alpha-Numeric HCPCS file states on which days each code may be used, and CMS often begins a code's successor
the day after the code's last one. So where a code the first coder wrote is not in force on the day, the second check
is told its entry and the codes in force that began the day after its last one, word for word. They are chosen by their
days alone: no word of the note or of an entry is read here, no neighbour, family or range of a code is looked up and
no successor is named; the check finds it, or has the office look for it (D499, D503, D568). Where every listed code is
in force the check is asked what it is asked without the file: a true entry such as "Unclassified drugs" is easily
taken for an answer (the free trial of 2026-12-27).
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Optional

from django.db import DatabaseError, transaction

from studio.models import ReferenceCodeFact, ReferenceSource
from studio.reference.importers import HCPCS_CODES

log = logging.getLogger(__name__)

CONTEXT_KEY = 'hcpcs_codes'  # the round's context key (studio.jobs.context_snapshot)
MAX_BLOCK_CHARS = 60_000  # one ended code brings under 47,000, with the codes that began on January 1, 2024

HEADING = ("From CMS's HCPCS Level II file {release} (for {start} to {end}), word for word; {day}. In brackets: the "
           'first and the last day a code may be used, both included. An entry says what a code means and when it may '
           'be used, not whether this document supports it or whether the thing has a line of its own on this claim.')
# the heading's {day}: one the file covers, a later one, and none typed
DATED = 'date of service {day}'
LATER = DATED + ', for which no newer file is installed here, so later changes are missing'
UNDATED = 'no date of service was given, so go by the day the document states'
LISTED = 'Codes the first coder listed whose days do not include the date of service:'
LISTED_UNDATED = 'Codes the first coder listed that have a last day:'
ENTRY = '{lines} {code} [{days}] {descriptor}'
BEGAN = ("Codes that began on {day}, the day after the last one of {codes}. CMS often begins a code's successor on "
         'that day, but the successor can also be an older code, or one that began later:')
BEGUN = '{code} {descriptor}'
# after the lists, for one that would take the part past MAX_BLOCK_CHARS
LEFT_OUT = ('Codes that began on {day}, the day after the last one of {codes}: {count}, not shown here for lack of '
            'room. The successor may be one of them.')
SUCCESSOR = ('For a code that was not in force on the day of the service: if you find its successor, here or from what '
             "you know, give it with its own units; if not, tell the office to look for it in CMS's current list, and "
             'do not write that there is none.')


class KeptSourceChanged(ValueError):
    """The file a round was made with, or a row of it, is not as it was. Raised before the second check is counted or
    sent: the coding stage's unexpected error fails the round (fail closed; a Retry makes a new round)."""


def context_entry(day: Optional[date]) -> Optional[dict]:
    """What a new round keeps under CONTEXT_KEY, {'key', 'sha256'}: of the installed files, the newest whose quarter has
    begun on ``day``, the round's date of service - with no date the newest of all. None when none has, and when they
    could not be read (logged; in a savepoint, so the round is made all the same)."""
    try:
        with transaction.atomic():
            installed = list(ReferenceSource.objects.filter(kind=HCPCS_CODES))
    except DatabaseError:
        log.warning("CMS's HCPCS files could not be read for a new round; its second check is told no entries")
        return None
    begun = [source for source in installed if day is None or source.effective_start <= day]
    if not begun:
        return None
    newest = max(begun, key=lambda source: source.effective_start)
    return {'key': newest.key, 'sha256': newest.sha256}


def checker_block(context: dict, lines: list, day: Optional[date]) -> str:
    """The part for the second check of a round, from the file its ``context`` keeps: the entry of each code of the
    first coder's ``lines`` (studio.fable.result.listing's) that a row of the file is keyed by, exactly as written, and
    that is not in force on ``day`` (with no day: that has a last one), in the order written, with the lines that list
    it; then, for each such last day that is over, the codes in force that began the day after it, by code. '' when the
    round keeps no file, when no listed code is told, and (logged) when the rows could not be read or the entries alone
    would pass MAX_BLOCK_CHARS; a day's codes that would take the part past it are left out whole, logged, and one line
    after the others says so. KeptSourceChanged when the file is not installed as kept, or a row is not as the importer
    writes it."""
    kept = context.get(CONTEXT_KEY)
    if kept is None:
        return ''
    written = {}
    for line in lines:
        written.setdefault(line['code'], []).append(line['line'])

    def entries(rows) -> dict:
        """{code: facts} of ``rows``, by code, each of the shape the importer writes."""
        found = dict(rows.order_by('code').values_list('code', 'facts'))
        for code, facts in found.items():
            if not (isinstance(facts, dict) and set(facts) == {'descriptor', 'added', 'terminated'}
                    and isinstance(facts['descriptor'], str) and isinstance(facts['added'], str)
                    and (facts['terminated'] is None or isinstance(facts['terminated'], str))):
                raise KeptSourceChanged(f'the CMS HCPCS row of {code} is not the shape the importer writes')
        return found

    def in_force(facts) -> bool:
        """Whether the entry's days include ``day``; with no day, whether it has no last one."""
        if day is None:
            return facts['terminated'] is None
        return facts['added'] <= day.isoformat() <= (facts['terminated'] or day.isoformat())

    def whole(texts) -> str:
        """The part of ``texts`` and SUCCESSOR, each on one line, so no stored value can start a line of its own."""
        return '\n'.join(' '.join(text.split()) for text in (*texts, SUCCESSOR))

    try:
        with transaction.atomic():
            source = ReferenceSource.objects.filter(kind=HCPCS_CODES, key=kept['key'], sha256=kept['sha256']).first()
            if source is None:
                raise KeptSourceChanged(f'the CMS HCPCS file {kept["key"]} of this round is not installed as it was')
            rows = ReferenceCodeFact.objects.filter(source=source, modifier='')
            listed = entries(rows.filter(code__in=list(written)))
            told = {code: listed[code] for code in written if code in listed and not in_force(listed[code])}
            after = {}  # the day after a last day that is over -> the listed codes whose last day it follows
            for code, facts in told.items():
                last = facts['terminated']
                if last is not None and (day is None or last < day.isoformat()):
                    after.setdefault((date.fromisoformat(last) + timedelta(days=1)).isoformat(), []).append(code)
            began = {first: [BEGUN.format(code=code, descriptor=facts['descriptor'])
                             for code, facts in entries(rows.filter(facts__added=first)).items() if in_force(facts)]
                     for first in after}
    except DatabaseError:
        log.warning("CMS's HCPCS entries could not be read; the second check is sent without them")
        return ''
    if not told:
        return ''
    when = UNDATED if day is None else (DATED if day <= source.effective_end else LATER).format(day=day)
    part = [HEADING.format(release=source.release, start=source.effective_start, end=source.effective_end, day=when),
            LISTED_UNDATED if day is None else LISTED]
    for code, facts in told.items():
        days = f'{facts["added"]} to {facts["terminated"]}' if facts['terminated'] else f'from {facts["added"]}'
        part.append(ENTRY.format(lines=', '.join(written[code]), code=code, days=days, descriptor=facts['descriptor']))
    if len(whole(part)) > MAX_BLOCK_CHARS:
        log.warning("CMS's HCPCS entries passed %d characters; the second check is sent without them", MAX_BLOCK_CHARS)
        return ''
    left_out = []  # apart, so that no line of it takes the room of another day's codes
    for first, codes in after.items():
        if not began[first]:
            continue
        ended = ' and '.join(codes)
        more = [BEGAN.format(day=first, codes=ended), *began[first]]
        if len(whole(part + more)) > MAX_BLOCK_CHARS:
            log.warning('the %d HCPCS codes that began on %s would pass %d characters and are left out',
                        len(began[first]), first, MAX_BLOCK_CHARS)
            left_out.append(LEFT_OUT.format(day=first, codes=ended, count=len(began[first])))
        else:
            part += more
    return whole(part + left_out)
