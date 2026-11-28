"""The speech send's price, worst case and priced cost (DS-19; SPEC 3.4 "Length and money", 3.10 "Costs"; lane W).

One rate table, as the coder's (studio/fable/pricing.py: fixed rates and a dated basis): each row names its engine, its
rate, the date it was read and a basis sentence, and **no row has an end date** (DS-D-43): a rate that expired on a
calendar day would stop every send in production that day with nobody named to renew it. A changed vendor price is a
new row in a reviewed commit. A missing or malformed rate refuses the send (RateUnavailable: the stage fails
`unavailable`, nothing is sent), the speech form of "no estimate without the count".

Money is whole units of $0.00000001 and every figure is rounded UP to a whole unit, so a cost is never shown below what
it was. The worst case of a send is priced from the recording's own samples (dictation.speech.audio: never a browser's
figure): ceil((ceil(seconds) + 2) x rate x 10^8 / 3600) units, the 2 seconds a margin. At 15 minutes, 5,011,112 units
($0.05011112), rounded up from 5,011,111.1. A priced cost is the billed seconds (the vendor's own duration, a part of a
second counted as a second) at the same rate, rounded up the same way. Pure: no database, no clock read here (callers
pass `now`, which no row reads: no rate stops on a date).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Optional

UNITS_PER_USD = 10 ** 8
SECONDS_PER_HOUR = 3600
MARGIN_SECONDS = 2


class RateUnavailable(Exception):
    """No readable rate for the engine: nothing may be sent."""


@dataclass(frozen=True)
class Rate:
    engine: str
    usd_per_hour: Decimal
    read_on: str  # the day the rate was read (ISO date); a record, never an expiry
    basis: str  # one sentence: where the figure comes from


RATES = (
    Rate(engine='scribe_v2_medical', usd_per_hour=Decimal('0.20'), read_on='2026-11-26',
         basis="ElevenLabs' published price as read on 2026-11-26: batch transcription with Scribe v2 Medical costs "
               '$0.20 per hour, billed per second with no minimum; no key terms are sent (V1-D-6)'),
)


def rate_for(engine: str, *, now=None) -> Rate:
    """The rate row of ``engine``; RateUnavailable when there is none, or more than one, or its figure is not a whole
    number of units an hour. ``now`` is accepted for the callers' injected clock and read by nothing: no rate stops on a
    date (DS-D-43)."""
    rows = [row for row in RATES if row.engine == engine]
    if len(rows) != 1:
        raise RateUnavailable('There is no single current rate for this engine; nothing was sent.')
    row = rows[0]
    try:
        units = row.usd_per_hour * UNITS_PER_USD
    except (InvalidOperation, TypeError):
        raise RateUnavailable('The rate for this engine cannot be read; nothing was sent.') from None
    if not isinstance(row.usd_per_hour, Decimal) or not units.is_finite() or units <= 0 or units != units.to_integral():
        raise RateUnavailable('The rate for this engine cannot be read; nothing was sent.')
    return row


def units_per_hour(rate: Rate) -> int:
    return int(rate.usd_per_hour * UNITS_PER_USD)


def _ceil_div(numerator: int, denominator: int) -> int:
    return -(-numerator // denominator)


def worst_case_units(whole_seconds: int, rate: Rate) -> int:
    """The most one send of a recording of ``whole_seconds`` (its samples' seconds, rounded up) can cost, in units."""
    if type(whole_seconds) is not int or whole_seconds < 0:
        raise ValueError('The worst case needs the recording\'s whole seconds, counted from its samples.')
    return _ceil_div((whole_seconds + MARGIN_SECONDS) * units_per_hour(rate), SECONDS_PER_HOUR)


def billed_seconds(vendor_seconds) -> Optional[int]:
    """The seconds the vendor bills for its own duration ``vendor_seconds`` (a part of a second counted as a second), or
    None when it is not a finite number at least 0."""
    if isinstance(vendor_seconds, bool) or not isinstance(vendor_seconds, (int, float, Decimal)):
        return None
    try:
        value = Decimal(str(vendor_seconds))
    except InvalidOperation:
        return None
    if not value.is_finite() or value < 0:
        return None
    return int(math.ceil(value))


def cost_units(vendor_seconds, rate: Rate) -> Optional[int]:
    """The priced cost of a send the vendor reported ``vendor_seconds`` for, in units, or None when that is not a
    number (the run then counts at its reserved worst case)."""
    seconds = billed_seconds(vendor_seconds)
    if seconds is None:
        return None
    return _ceil_div(seconds * units_per_hour(rate), SECONDS_PER_HOUR)


def usd(units: int) -> Decimal:
    """``units`` as US dollars."""
    return Decimal(units) / UNITS_PER_USD


def basis_line(rate: Rate, whole_seconds: int) -> str:
    """The worst case's basis as a run records it (at most 200 characters; no text of any dictation)."""
    return (f'{rate.engine} at ${rate.usd_per_hour} an hour as read {rate.read_on}; {whole_seconds} s counted from the '
            f'samples plus a {MARGIN_SECONDS} s margin, rounded up')[:200]
