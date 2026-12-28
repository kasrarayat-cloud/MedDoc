"""The print zone (lane F; revision 5's V1-D-3; DA-27): every printed or shown time in the zone its caller names, named.
Most tests here ask for the site's (SITE), Pacific time; tests/test_zones.py prints one moment in each zone on offer.

Injected times only, never the wall clock: 21:30 America/Los_Angeles on 14 Jan 2027 (PST) and on 14 Jul 2027 (PDT),
each a moment whose UTC date is the next day, so a stamp or a date taken from TIME_ZONE (UTC), from a fixed UTC-8
offset, from a fixed "PST" label or from the stored value's own date reads differently from the print zone's (mutation
F-7). When the zone cannot be loaded, or none is named, every function refuses and gives no time in another zone.
"""
import itertools
import zoneinfo
from datetime import datetime, timedelta, timezone as dt_timezone
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from dictation import printzone

SITE = ''  # its name
LA = zoneinfo.ZoneInfo('America/Los_Angeles')
WINTER = datetime(2027, 1, 14, 21, 30, tzinfo=LA)  # 05:30 UTC on 15 Jan
SUMMER = datetime(2027, 7, 14, 21, 30, tzinfo=LA)  # 04:30 UTC on 15 Jul


def as_utc(moment):
    """The moment as the database hands it back: an aware UTC datetime (TIME_ZONE is UTC)."""
    return moment.astimezone(dt_timezone.utc)


class StampTests(SimpleTestCase):
    def test_the_shipped_zone_is_the_owners(self):
        self.assertEqual(settings.DICTATION_PRINT_TIME_ZONE, 'America/Los_Angeles')
        self.assertEqual(settings.TIME_ZONE, 'UTC')  # the server's own zone stays UTC; the print zone is apart from it

    def test_a_winter_evening_prints_in_pacific_standard_time(self):
        self.assertEqual(printzone.stamp(as_utc(WINTER), SITE), '14 Jan 2027, 9:30 PM PST')
        self.assertEqual(printzone.day(as_utc(WINTER), SITE), '14 Jan 2027')

    def test_a_summer_evening_prints_in_pacific_daylight_time(self):
        self.assertEqual(printzone.stamp(as_utc(SUMMER), SITE), '14 Jul 2027, 9:30 PM PDT')
        self.assertEqual(printzone.day(as_utc(SUMMER), SITE), '14 Jul 2027')

    def test_the_same_moment_in_any_aware_form_prints_the_same(self):
        for moment in (WINTER, as_utc(WINTER), WINTER.astimezone(dt_timezone(timedelta(hours=5, minutes=30)))):
            with self.subTest(offset=str(moment.utcoffset())):
                self.assertEqual(printzone.stamp(moment, SITE), '14 Jan 2027, 9:30 PM PST')

    def test_the_twelve_hour_clock_at_its_edges(self):
        cases = {datetime(2027, 1, 14, 0, 5, tzinfo=LA): '14 Jan 2027, 12:05 AM PST',
                 datetime(2027, 1, 14, 12, 0, tzinfo=LA): '14 Jan 2027, 12:00 PM PST',
                 datetime(2027, 1, 4, 9, 7, tzinfo=LA): '4 Jan 2027, 9:07 AM PST',
                 datetime(2027, 12, 31, 23, 59, tzinfo=LA): '31 Dec 2027, 11:59 PM PST'}
        for moment, expected in cases.items():
            with self.subTest(expected=expected):
                self.assertEqual(printzone.stamp(as_utc(moment), SITE), expected)

    def test_nothing_printed_names_utc_or_its_offset(self):
        for moment in (WINTER, SUMMER):
            for text in (printzone.stamp(as_utc(moment), SITE), printzone.day(as_utc(moment), SITE),
                         printzone.deletion_day(as_utc(moment), 30, SITE)):
                with self.subTest(text=text):
                    self.assertNotIn('UTC', text)
                    self.assertNotIn('+00:00', text)
                    self.assertNotIn('GMT', text)

    def test_a_naive_time_is_refused_never_guessed(self):
        for call in (printzone.stamp, printzone.day, printzone.local):
            with self.subTest(call=call.__name__), self.assertRaises(ValueError):
                call(datetime(2027, 1, 14, 21, 30), SITE)
        with self.assertRaises(ValueError):
            printzone.deletion_day(datetime(2027, 1, 14, 21, 30), 30, SITE)


class DeletionDayTests(SimpleTestCase):
    def test_the_deletion_date_is_the_print_zones_date_of_the_moment_it_happens(self):
        # signed or last changed at 21:30 PST on 14 Jan: deleted 30 days later, at 21:30 PST on 13 Feb (05:30 UTC on
        # 14 Feb) - so the stored value's own UTC date, or its date plus 30 calendar days, would both give 14 Feb
        self.assertEqual(printzone.deletion_day(as_utc(WINTER), 30, SITE), '13 Feb 2027')
        self.assertEqual(printzone.deletion_day(as_utc(SUMMER), 30, SITE), '13 Aug 2027')

    def test_a_deletion_across_the_change_of_clocks_counts_elapsed_time(self):
        # 23:30 PST on 1 Mar 2027 plus 30 days of elapsed time is 00:30 PDT on 1 Apr (clocks moved forward on 14 Mar);
        # 30 days added to the wall clock would give 23:30 on 31 Mar, another date
        stored = as_utc(datetime(2027, 3, 1, 23, 30, tzinfo=LA))
        self.assertEqual(printzone.deletion_day(stored, 30, SITE), '1 Apr 2027')
        # and back: 00:30 PDT on 1 Oct plus 40 days is 23:30 PST on 9 Nov (clocks moved back on 7 Nov)
        stored = as_utc(datetime(2027, 10, 1, 0, 30, tzinfo=LA))
        self.assertEqual(printzone.deletion_day(stored, 40, SITE), '9 Nov 2027')

    def test_keep_days_must_be_a_whole_number(self):
        for value in (-1, 1.5, '30', None, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                printzone.deletion_day(as_utc(WINTER), value, SITE)
        self.assertEqual(printzone.deletion_day(as_utc(WINTER), 0, SITE), '14 Jan 2027')


class UnavailableZoneTests(SimpleTestCase):
    """V1-D-3: while the zone cannot be loaded, nothing gets a time in another zone; the caller refuses with the
    fixed sentence and writes nothing."""

    CALLS = ((printzone.zone, ()), (printzone.stamp, (as_utc(WINTER),)), (printzone.day, (as_utc(WINTER),)),
             (printzone.deletion_day, (as_utc(WINTER), 30)), (printzone.local, (as_utc(WINTER),)))

    def assert_refused_everywhere(self, *names):
        for (call, args), name in itertools.product(self.CALLS, names):
            with self.subTest(call=call.__name__, name=name), self.assertRaises(printzone.ZoneUnavailable) as refused:
                call(*args, name)
            self.assertEqual(str(refused.exception), printzone.ZONE_UNAVAILABLE)
            self.assertNotIn('Los_Angeles', str(refused.exception))

    def test_a_zone_whose_data_is_missing_refuses(self):
        self.assert_refused_everywhere('Nowhere/Synthetic_Zone')
        with override_settings(DICTATION_PRINT_TIME_ZONE='Nowhere/Synthetic_Zone'):
            self.assert_refused_everywhere(SITE)

    def test_the_zone_database_removed_refuses_and_never_falls_back(self):
        with mock.patch.object(printzone.zoneinfo, 'ZoneInfo',
                               side_effect=zoneinfo.ZoneInfoNotFoundError('No time zone found')):
            self.assert_refused_everywhere(SITE, 'America/New_York')
        with mock.patch.object(printzone.zoneinfo, 'ZoneInfo', side_effect=OSError('unreadable zone file')):
            self.assert_refused_everywhere(SITE, 'America/New_York')

    def test_a_caller_that_names_no_zone_gets_no_time(self):
        for call, args in self.CALLS:
            with self.subTest(call=call.__name__), self.assertRaisesRegex(TypeError, "'name'"):
                call(*args)
        self.assert_refused_everywhere(None)  # the column of a practice that chose none, read past zones.name_of

    def test_the_control_the_shipped_zone_loads_here(self):
        self.assertEqual(printzone.zone(SITE).key, 'America/Los_Angeles')
