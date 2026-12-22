"""What a coding run cost, as the operator console reads it (owner direction 2026-11-22, DECISIONS D395; refutation r2,
figures-1): one reading for every console page - the Encounters list, an encounter's rounds and the Spending page - so a
run never shows two different money figures.

A run's known cost is its priced usage once it settled (succeeded or failed); a run that sent nothing, was cancelled,
calls nothing (a replay: no endpoint) or was refused by the API before answering cost nothing. Every other run - still
being sent, of unknown outcome, or settled with usage that cannot be priced - has no known cost and counts apart, at the
worst case it was reserved at. That is
studio.jobs._held_cost's own reading of a run against the per-document ceiling, with its two parts kept apart (the tests
hold the two readers to each other), apart from one choice for display: a reserved figure that is not a finite,
non-negative amount reads as the whole ceiling, where _held_cost would pass it on.

Nothing here writes, and nothing on the coding path reads this module.

Release 4 (lane OP): the window a figure reads (window_start, window_runs: the Spending page's UTC days), each
document's known cost in it (document_costs), their mean (average_document_cost, which lane BS's console Billing page
reads) and a true median (median).
"""
from __future__ import annotations

from datetime import datetime, time as dt_time, timedelta, timezone as dt_timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.db.models import Q
from django.utils import timezone

from . import dates, jobs, models
from .fable import quotecheck as fable_quotecheck
from .fable import specialty as fable_specialty

Run = models.ProviderRun
# The runs the Spending page and every figure here read, the average document cost among them: the coder's sends
# (jobs.PURPOSES); the bulk upload's three reads of a document's date of service (dates.PURPOSES: studio.bulk sends
# them through the same provider path); from D572, the specialty check's reads; and from release 4.7 (R47-5), the quote
# check's one send - CPT Studio's AI cost, never the practice's, though the last two count against no coding ceiling
SPENDING_PURPOSES = jobs.PURPOSES + dates.PURPOSES + fable_specialty.PURPOSES + fable_quotecheck.PURPOSES
SETTLED = (Run.SUCCEEDED, Run.FAILED)
MILLIONTH = Decimal('0.000001')


def reserve(run) -> Decimal:
    """The worst case a run with no known cost counts at: the amount it was reserved at (scope worst_usd), or the whole
    per-document ceiling when nothing readable says what it could cost."""
    try:
        value = Decimal(str((run.scope or {})['worst_usd']))
    except (KeyError, TypeError, InvalidOperation):
        return jobs.ceiling_usd()
    return value if value.is_finite() and value >= 0 else jobs.ceiling_usd()


def run_spend(run):
    """(cost, None) when the run's cost is known, else (None, its worst case)."""
    if run.state in (Run.NOT_SENT, Run.CANCELLED) or (run.state in SETTLED and not run.sent):
        return Decimal(0), None
    if not run.sent and not run.endpoint:
        # a coder that calls nothing (a replay) bills nothing, whatever state a sweep left it in (refutation r3, r3-4)
        return Decimal(0), None
    if run.state in SETTLED:
        priced = jobs.run_cost(run)
        if priced is not None:
            return priced, None
        if run.state == Run.FAILED and (run.http_status or 0) >= 400 and not run.usage:
            return Decimal(0), None
    return None, reserve(run)


def window_start(days, now=None):
    """The first UTC day of a window of ``days`` days ending today (UTC), as the Spending page counts its days; None for
    a window with no start (every run). ValueError for anything but a whole number of days, at least 1, or None."""
    if days is None:
        return None
    if isinstance(days, bool) or not isinstance(days, int) or days < 1:
        raise ValueError('days is a whole number of days, at least 1, or None for every run.')
    now = now or timezone.now()
    return now.astimezone(dt_timezone.utc).date() - timedelta(days=days - 1)


def run_day(run):
    """The UTC day a run counts on: the day it was sent (started), else the day it was made - the Spending page's own."""
    return (run.started_at or run.created_at).astimezone(dt_timezone.utc).date()


def window_runs(days, now=None):
    """The runs (SPENDING_PURPOSES) that were sent, are being sent or have an unknown outcome - the runs the Spending
    page reads - whose day (run_day) falls in the window of ``days`` days ending today (UTC; None: every run). One
    statement when iterated; the document is read by its id alone, never its title."""
    first = window_start(days, now)
    runs = Run.objects.filter(Q(sent=True) | Q(state__in=(Run.SENDING, Run.UNKNOWN)), purpose__in=SPENDING_PURPOSES)
    if first is not None:
        # a run's day is its start's, else its creation's: both bounds read, so no run of the window is missed
        start = datetime.combine(first, dt_time.min, tzinfo=dt_timezone.utc)
        runs = runs.filter(Q(started_at__gte=start) | Q(started_at__isnull=True, created_at__gte=start))
    # requested_model with the row: jobs.run_cost prices a run at its model's rates (the bench patch; the cost release's
    # item 6) - a deferred field would be one more statement a run
    return runs.only('id', 'usage', 'scope', 'state', 'http_status', 'sent', 'endpoint', 'created_at', 'started_at',
                     'encounter', 'purpose', 'requested_model').order_by('created_at', 'pk')


def document_costs(days, now=None) -> list:
    """The AI cost of each document with a coding run in the window of ``days`` days ending today (UTC; None: every run),
    from recorded runs only: the sum of the known costs of its runs in the window (run_spend) - its date reads (the bulk
    upload's) with its coding runs - for the documents every one of whose runs there has a known cost - a document with a
    run of unknown cost is left out, never counted as less than it may cost. A document with date reads and no coding
    run there (one left out, or waiting for its date) is no document coded: never counted (REFUTE-3's R3-DATE-8 - it
    halved the average beside the price). A list of Decimals, in no order.

    The merge with main's release 4.2: a document is counted once it has a run in the window that is not a date read -
    a coder's send, or one of D572's specialty check reads - so a document the check stopped counts its reads as main
    counts them (every SPENDING_PURPOSES run of a document, D572), and only a document with date reads alone is left
    out, as R3-DATE-8 leaves it."""
    known, unknown, coded = {}, set(), set()
    for run in window_runs(days, now).iterator(chunk_size=500):
        if run.purpose not in dates.PURPOSES:
            coded.add(run.encounter_id)
        cost, _worst = run_spend(run)
        if cost is None:
            unknown.add(run.encounter_id)
        else:
            known[run.encounter_id] = known.get(run.encounter_id, Decimal(0)) + cost
    return [cost for key, cost in known.items() if key in coded and key not in unknown]


def average_document_cost(days, now=None):
    """Release 4 (lane S0's stub, made real by lane OP; lane BS's console Billing page reads it, CONTRACT section P3): the
    AI cost of one document on average over the last ``days`` days (UTC days, ending today, as the Spending page counts
    them), from recorded runs only (R4-11): the mean of document_costs - each document's known cost of its runs in those
    days, a document with a run of unknown cost there left out - as a Decimal of US dollars to the millionth, or None
    when no document gives one. Never shown to a practice; never a billing figure."""
    costs = document_costs(days, now)
    if not costs:
        return None
    return (sum(costs, Decimal(0)) / len(costs)).quantize(MILLIONTH, rounding=ROUND_HALF_UP)


def median(values):
    """The median of ``values`` (Decimals): the middle one, or the mean of the two middle ones for an even count - a
    true median, never a total divided by a count; None for none."""
    ordered = sorted(values)
    if not ordered:
        return None
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2
