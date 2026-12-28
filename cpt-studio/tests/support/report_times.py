"""The times of a coding report, for the tests (DA-27): each is in the practice's zone, which it names. told() writes one
from the moment itself, never with the app's own words for it.

Until DA-27 a report printed UTC. retold() is what such a report says once each of its times is told in a zone, and
nothing else of it changed; AS_NOW is DA-27 as a change of an older release's physician_report (release 2's and main
78d6f6b0's print a time by the same lines), for the tests that hold a whole report to one of them byte for byte."""
import re
from datetime import datetime, timezone as dt_timezone
from zoneinfo import ZoneInfo

MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
PACIFIC = ZoneInfo('America/Los_Angeles')  # the site's: a practice that chose none has it
NEW_YORK = ZoneInfo('America/New_York')
TIME = r'\d{1,2} [A-Z][a-z]{2} \d{4}, \d{1,2}:\d\d [AP]M [A-Z]{3,4}'  # a time as a report prints it, in whatever zone
UTC_TIME = re.compile(r'(\d{1,2}) ([A-Z][a-z]{2}) (\d{4}), (\d\d):(\d\d) UTC')  # and as one printed it until DA-27


def told(moment, zone=PACIFIC) -> str:
    """'26 Nov 2026, 3:08 PM PST'."""
    at = moment.astimezone(zone)
    return (f'{at.day} {MONTHS[at.month - 1]} {at.year}, {at.hour % 12 or 12}:{at.minute:02d} '
            f'{"AM" if at.hour < 12 else "PM"} {at.tzname()}')


def retold(text, zone=PACIFIC) -> str:
    def again(found):
        day, month, year, hour, minute = found.groups()
        return told(datetime(int(year), MONTHS.index(month) + 1, int(day), int(hour), int(minute),
                             tzinfo=dt_timezone.utc), zone)
    return UTC_TIME.sub(again, text)


# (what the older module says, what it says with DA-27), each to be found in it exactly once; the names it then needs
AS_NOW = (("    moment = value.astimezone(timezone.utc)\n    return f'{_day(moment)}, {moment:%H:%M} UTC'\n",
           '    return told(value)\n'),
          ('_day(latest.astimezone(timezone.utc))', '_day(latest.astimezone(PACIFIC))'))
AS_NOW_NAMES = {'told': told, 'PACIFIC': PACIFIC}
