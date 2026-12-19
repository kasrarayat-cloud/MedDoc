"""CMS's anesthesia base units as the page, the reports and the exports show them (the anesthesia build's S6: the plan's
section 7, "Base units for display get their own reader, never cms_facts").

studio.reference.cms_facts tells the second check CMS's facts and is read by studio.jobs alone
(tests/test_cms_facts.py); this module reads the same imported rows for a person to see, and nothing on the coding path
reads it. It shows exactly what an anesthesia round's second check could have been told of its codes (rulings R3 (c)
and (d)): only for an anesthesia round (studio.jobs.round_anesthesia, the round's own mark) of a Medicare claim (the
insurance its context keeps) whose context keeps CMS's anesthesia base units - the one source studio.jobs chose for the
round's date of service when the round was made, named by its key and its sha256 -, and only a row that reads as the
importer writes it ({'base_units': a whole number from importers.BASE_UNITS_LEAST to BASE_UNITS_MOST}) and is above 0:
a 0 is the unlisted code's, which has no national base unit, and is never shown, as it is never told (D1119). A
Medicare value is never shown beside another payer's claim, and nothing is computed from it: base units are no units
of the line, and time units are neither computed nor shown (R3 (a), (b)).

for_round is one statement for such a round with codes, and none for every other round. Whatever does not read - a
context entry of another shape, a source no longer installed as kept or not covering the round's date, a row of
another shape - shows nothing for it (fail closed; a row of another shape is logged), never a guessed value.
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Iterable, Optional

from django.db import DatabaseError, transaction

from studio import jobs
from studio.models import ReferenceCodeFact
from studio.reference.importers import ANESTHESIA_BASE_UNITS, BASE_UNITS_LEAST, BASE_UNITS_MOST

log = logging.getLogger(__name__)

# the claim CMS's tables are kept for (studio.jobs.INSURANCE's first value; tests/test_anesthesia_surfaces.py holds it
# equal to cms_facts.MEDICARE, which this module never imports)
MEDICARE = 'medicare'
# the mode a round keeps CMS's facts under in its context (studio.jobs: 'checker', the one mode there is)
KEPT_MODE = jobs.CMS_FACTS_CHECKER


def kept_source(context) -> Optional[dict]:
    """{'key', 'sha256'} of CMS's anesthesia base units a round's ``context`` keeps (its entry under
    jobs.CMS_FACTS_KEY: {'mode': 'checker', 'sources': [{'kind', 'key', 'sha256'}, ...]}), or None: no such entry, an
    entry of another shape, or none of its sources of that kind - exactly one is what studio.jobs keeps."""
    entry = context.get(jobs.CMS_FACTS_KEY) if isinstance(context, dict) else None
    if not isinstance(entry, dict) or entry.get('mode') != KEPT_MODE or not isinstance(entry.get('sources'), list):
        return None
    found = [item for item in entry['sources'] if isinstance(item, dict) and item.get('kind') == ANESTHESIA_BASE_UNITS]
    if len(found) != 1 or not all(isinstance(found[0].get(name), str) and found[0][name] for name in ('key', 'sha256')):
        return None
    return {'key': found[0]['key'], 'sha256': found[0]['sha256']}


def shown_value(facts) -> Optional[int]:
    """A row's base units as shown: the whole number the importer writes, above 0; None for a 0 (never shown) and for
    a row of any other shape (fail closed)."""
    value = facts.get('base_units') if isinstance(facts, dict) and set(facts) == {'base_units'} else None
    if type(value) is not int or not BASE_UNITS_LEAST <= value <= BASE_UNITS_MOST:
        return None
    return value if value > 0 else None


def for_round(round_, service_date: Optional[date], codes: Iterable, *, savepoint: bool = False) -> dict:
    """{code: base units} of the round's ``codes`` (each as written, a string) that its kept source holds a row for
    (module docstring) - read for ``round_`` coded for ``service_date`` (studio.customer.round_service_date, the date
    studio.jobs chose the source by) - or {} with no statement: a round that is no anesthesia round, a claim that is no
    Medicare claim, no date, no kept source, no code. One statement otherwise; a failed read is logged and shows nothing.
    As studio.customer.recheck_codes: the page's detail runs in autocommit, so a failed statement aborts nothing after
    it and needs no savepoint (one would add two statements to its budget); a caller inside a transaction - an export,
    read under the document's lock - passes ``savepoint``, so a failure is rolled back to it and the transaction goes
    on."""
    context = round_.context if isinstance(getattr(round_, 'context', None), dict) else {}
    wanted = sorted({code for code in codes if isinstance(code, str) and code})
    kept = kept_source(context)
    if (jobs.round_anesthesia(round_) is None or context.get('insurance') != MEDICARE or service_date is None
            or kept is None or not wanted):
        return {}
    rows = ReferenceCodeFact.objects.filter(
        source__key=kept['key'], source__sha256=kept['sha256'], source__kind=ANESTHESIA_BASE_UNITS,
        source__effective_start__lte=service_date, source__effective_end__gte=service_date, modifier='',
        code__in=wanted).values_list('code', 'facts')
    try:
        if savepoint:
            with transaction.atomic():  # a savepoint inside a transaction, a transaction of its own outside one
                read = list(rows)
        else:
            read = list(rows)
    except DatabaseError:
        log.warning('the CMS anesthesia base units could not be read for a page; none is shown')
        return {}
    out = {}
    for code, facts in read:
        value = shown_value(facts)
        if value is None and not (isinstance(facts, dict) and facts == {'base_units': 0}):
            log.warning('the CMS anesthesia base units row of %s is not the shape the importer writes; none is shown',
                        code)
        if value is not None:
            out[code] = value
    return out
