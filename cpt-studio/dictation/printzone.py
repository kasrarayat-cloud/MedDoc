"""The print zone: every time a practice is shown or that prints, in the one zone the caller names (revision 5's V1-D-3;
lane F; DA-27).

Where a dictated document is meant the name is that document's own (Dictation.time_zone), else the practice's
(studio.zones.name_of). Every function here asks for it: one who forgets it fails, and prints no other zone's time. '' is
the site's, settings.DICTATION_PRINT_TIME_ZONE (America/Los_Angeles, an install constant), which is checked by name at
import: what a row from before the column has, and one that an older release inserts. Whether this image can load the
zone's data is asked here, each time a time is made: zone() raises ZoneUnavailable when it cannot, and never falls back to
UTC, to another zone, to the server's TIME_ZONE or to a fixed offset. So a dictation's start, its signing and every read
refuse with ZONE_UNAVAILABLE and carry no time (V1-D-3, LEAD3).

- stamp(dt, name): "14 Jan 2027, 9:30 PM PST" ("PDT" in summer): every printed time names its zone.
- day(dt, name): "14 Jan 2027", the zone's date of that moment.
- deletion_day(stored_at, keep_days, name): the zone's date of the moment the sweep deletes, stored_at plus keep_days
  of elapsed time - never stored_at's own date, never a date plus calendar days.
- local(dt, name): the moment as an aware datetime in the zone, for a caller that needs its parts.

Every moment is an aware datetime; a naive one is refused (ValueError), never guessed. The month's and the half-day's
names come from strftime in the C locale, as the house's report dates do.
"""
import zoneinfo
from datetime import datetime, timedelta, timezone as dt_timezone

from django.conf import settings

ZONE_UNAVAILABLE = 'Times cannot be shown in the practice\'s time zone right now, so nothing was changed. Try again later.'


class ZoneUnavailable(Exception):
    """The zone's data cannot be loaded in this image (V1-D-3): the caller refuses with ZONE_UNAVAILABLE and
    writes nothing; the zone's name and the cause are never shown to a doctor."""

    def __init__(self):
        super().__init__(ZONE_UNAVAILABLE)


def zone(name: str) -> zoneinfo.ZoneInfo:
    """The zone ``name`` ('' alone is the site's), loaded now; ZoneUnavailable when its data cannot be loaded."""
    try:
        return zoneinfo.ZoneInfo(settings.DICTATION_PRINT_TIME_ZONE if name == '' else name)
    except (zoneinfo.ZoneInfoNotFoundError, ValueError, OSError, TypeError):
        raise ZoneUnavailable() from None


def local(dt: datetime, name: str) -> datetime:
    """``dt`` in the zone ``name`` (an aware datetime); ValueError for a naive one."""
    if not isinstance(dt, datetime) or dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError('A print-zone time needs an aware datetime.')
    return dt.astimezone(zone(name))


def _date_text(moment: datetime) -> str:
    return f'{moment.day} {moment.strftime("%b")} {moment.year}'


def stamp(dt: datetime, name: str) -> str:
    """"14 Jan 2027, 9:30 PM PST": the date, the 12-hour time and the zone's own abbreviation for that moment."""
    moment = local(dt, name)
    hour = moment.hour % 12 or 12
    return f'{_date_text(moment)}, {hour}:{moment.minute:02d} {moment.strftime("%p")} {moment.tzname()}'


def day(dt: datetime, name: str) -> str:
    """"14 Jan 2027": the zone's date of ``dt``."""
    return _date_text(local(dt, name))


def deletion_day(stored_at: datetime, keep_days: int, name: str) -> str:
    """The zone's date of ``stored_at`` plus ``keep_days`` days of elapsed time: the date the sweep deletes."""
    if isinstance(keep_days, bool) or not isinstance(keep_days, int) or keep_days < 0:
        raise ValueError('keep_days must be a whole number of days.')
    local(stored_at, name)  # refuses a naive time, and a zone that cannot load
    # elapsed time is added in UTC: added to a zoned time it would move the wall clock, so a deletion across a change
    # of daylight saving time would land an hour off, on another date near midnight
    return day(stored_at.astimezone(dt_timezone.utc) + timedelta(days=keep_days), name)
