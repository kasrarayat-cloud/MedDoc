"""A practice's time zone (DA-27): the zones on offer, the one a practice has, and the one writer of
Workspace.time_zone.

Every time that is shown or printed for a practice names its zone. A practice that has chosen none has the site's
(settings.DICTATION_PRINT_TIME_ZONE). On offer are the zones of the United States, each with letters of its own for a
moment (EST, HST) in Python and in a browser alike; UTC is not among them, for no office counts in it. Whether this
image can load a zone's data is asked where a time is made (dictation.printzone), and here before a choice is stored and
before a release is installed (check_zones).

A dictation keeps the zone it was started in (Dictation.time_zone), so nothing that was signed, and nothing that is open,
moves with a later choice.
"""
import zoneinfo

from django.conf import settings
from django.core import checks

ZONES = (('America/New_York', 'Eastern time'), ('America/Chicago', 'Central time'),
         ('America/Denver', 'Mountain time'), ('America/Phoenix', 'Arizona time'),
         ('America/Los_Angeles', 'Pacific time'), ('America/Anchorage', 'Alaska time'),
         ('Pacific/Honolulu', 'Hawaii time'), ('America/Puerto_Rico', 'Puerto Rico time'))
LABELS = dict(ZONES)


def name_of(workspace) -> str:
    """The name of ``workspace``'s zone: the one it chose, or the site's. Read with the row, no statement."""
    return workspace.time_zone or settings.DICTATION_PRINT_TIME_ZONE


def loads(name: str) -> bool:
    """Whether this image can load ``name``'s data."""
    try:
        zoneinfo.ZoneInfo(name)
    except (zoneinfo.ZoneInfoNotFoundError, ValueError, OSError, TypeError):
        return False
    return True


def check_zones(app_configs=None, **kwargs):
    """The system check of an image about to be installed: it can load every zone on offer and the site's (studio.E102)."""
    missing = [name for name in dict.fromkeys([*LABELS, settings.DICTATION_PRINT_TIME_ZONE]) if not loads(name)]
    return [checks.Error(f'The data of these time zones cannot be loaded: {", ".join(missing)}.',
                         hint="An image has them from its base's Debian package tzdata.", id='studio.E102')
            ] if missing else []


CHOOSE = 'Choose one of the time zones in the list.'
CLOSED = 'This practice is closed, so its time zone stays as it is.'
NOT_LOADED = 'This time zone cannot be used right now, so nothing was changed. Try again later.'


class ChangeRefused(Exception):
    """Why a practice's zone was not changed (``message``), with the answer's status; nothing was written."""

    def __init__(self, message, status=409):
        super().__init__(message)
        self.message, self.status = message, status


def change(workspace, name) -> str:
    """The one writer of Workspace.time_zone (an owner's act and the console's, each under the row's NO KEY UPDATE lock,
    which they take and of which they keep the record): ``name``, one of ZONES that this image can load. The name of the
    zone the practice had. ChangeRefused, writing nothing, for any other name, a closed practice or data that is not
    there."""
    before = name_of(workspace)
    if not isinstance(name, str) or name not in LABELS:
        raise ChangeRefused(CHOOSE, 400)
    if workspace.closed_at is not None:
        raise ChangeRefused(CLOSED)
    if not loads(name):
        raise ChangeRefused(NOT_LOADED, 503)
    if workspace.time_zone != name:
        type(workspace).objects.filter(pk=workspace.pk).update(time_zone=name)
        workspace.time_zone = name
    return before
