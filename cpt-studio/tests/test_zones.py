"""A practice's time zone (DA-27): the zones on offer, the one a practice has, its one writer and the two columns."""
import importlib.util
import io
import uuid
import zoneinfo
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.core.management.base import SystemCheckError
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone as clock

from dictation import printzone
from dictation.models import Dictation
from studio import models, zones
from tests import dictation_support as ds
from tests.test_dictation_api import DictationCase, start_body

ROOT = Path(__file__).resolve().parents[1]
WINTER, SUMMER = datetime(2027, 1, 15, 5, 30, tzinfo=timezone.utc), datetime(2027, 7, 15, 5, 30, tzinfo=timezone.utc)


class TheZonesOnOfferTests(SimpleTestCase):
    def test_each_one_prints_the_same_moment_with_letters_of_its_own(self):
        printed = {name: (printzone.stamp(WINTER, name), printzone.stamp(SUMMER, name)) for name, _label in zones.ZONES}
        self.assertEqual(printed, {
            'America/New_York': ('15 Jan 2027, 12:30 AM EST', '15 Jul 2027, 1:30 AM EDT'),
            'America/Chicago': ('14 Jan 2027, 11:30 PM CST', '15 Jul 2027, 12:30 AM CDT'),
            'America/Denver': ('14 Jan 2027, 10:30 PM MST', '14 Jul 2027, 11:30 PM MDT'),
            'America/Phoenix': ('14 Jan 2027, 10:30 PM MST', '14 Jul 2027, 10:30 PM MST'),
            'America/Los_Angeles': ('14 Jan 2027, 9:30 PM PST', '14 Jul 2027, 10:30 PM PDT'),
            'America/Anchorage': ('14 Jan 2027, 8:30 PM AKST', '14 Jul 2027, 9:30 PM AKDT'),
            'Pacific/Honolulu': ('14 Jan 2027, 7:30 PM HST', '14 Jul 2027, 7:30 PM HST'),
            'America/Puerto_Rico': ('15 Jan 2027, 1:30 AM AST', '15 Jul 2027, 1:30 AM AST')})
        self.assertEqual(printzone.stamp(WINTER, ''), printed['America/Los_Angeles'][0])  # the site's

    def test_a_practice_that_chose_none_has_the_sites(self):
        workspace = models.Workspace(name='Synthetic Practice')
        self.assertEqual(zones.name_of(workspace), 'America/Los_Angeles')
        with override_settings(DICTATION_PRINT_TIME_ZONE='America/Denver'):
            self.assertEqual(zones.name_of(workspace), 'America/Denver')
            workspace.time_zone = 'America/New_York'
            self.assertEqual(zones.name_of(workspace), 'America/New_York')


class AnImageToBeInstalledTests(SimpleTestCase):
    def checked(self, **asked):
        call_command('check', fail_level='ERROR', stdout=io.StringIO(), stderr=io.StringIO(), **asked)

    def test_it_is_refused_without_the_data_of_a_zone_and_nothing_else_is(self):
        """`manage.py check --deploy` is the installer's question (ops/install.py: phase_image); without --deploy the checks
        are those of every command and of the worker's start, which go on: what prints a time refuses by itself."""
        self.checked(deploy=True)
        whole = zoneinfo.ZoneInfo
        for missing, site in (('Pacific/Honolulu', 'America/Los_Angeles'), ('America/Boise', 'America/Boise')):
            def without(name, missing=missing):
                if name == missing:
                    raise zoneinfo.ZoneInfoNotFoundError(name)
                return whole(name)
            with self.subTest(missing), override_settings(DICTATION_PRINT_TIME_ZONE=site), \
                    mock.patch('studio.zones.zoneinfo.ZoneInfo', side_effect=without):
                with self.assertRaisesRegex(SystemCheckError, rf'\(studio\.E102\) .*cannot be loaded: {missing}\.'):
                    self.checked(deploy=True)
                self.checked()


class TheTwoColumnsTests(TestCase):
    def test_the_installers_gate_reads_each_safe_and_an_older_release_leaves_it_as_it_was(self):
        spec = importlib.util.spec_from_file_location('install_zones', ROOT / 'ops' / 'install.py')
        install = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(install)
        for app, name, why in (('studio', '0034_workspace_time_zone', 'workspace.time_zone: nullable'),
                               ('dictation', '0013_dictation_time_zone',
                                'dictation.time_zone: NOT NULL with a database default (db_default)')):
            text = (ROOT / app / 'migrations' / f'{name}.py').read_text(encoding='utf-8')
            self.assertEqual(install.migration_verdict(text), {'safe': True, 'why': [why]})
        workspace = ds.practice()
        dictation = ds.dictation(ds.reviewer(workspace)[1])
        for row, left in ((workspace, None), (dictation, '')):  # by the columns the release before names
            fields = [one for one in row._meta.concrete_fields if one.name != 'time_zone']
            row.pk = uuid.uuid4()
            if left == '':
                row.client_key = uuid.uuid4()
            with connection.cursor() as cursor:
                cursor.execute('INSERT INTO {} ({}) VALUES ({})'.format(
                    row._meta.db_table, ', '.join(one.column for one in fields), ', '.join(['%s'] * len(fields))),
                    [one.get_db_prep_save(getattr(row, one.attname), connection) for one in fields])
            self.assertEqual(type(row).objects.get(pk=row.pk).time_zone, left)


class ADictationKeepsItsZoneTests(DictationCase):
    def started(self):
        answer = self.post_json('/api/dictations', start_body())
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        return Dictation.objects.get(pk=answer.json()['id'])

    def test_it_is_the_practices_when_it_was_started_whatever_the_practice_chooses_later(self):
        first = self.started()
        self.assertEqual(first.time_zone, 'America/Los_Angeles')  # the site's, by its name
        zones.change(self.ws, 'America/New_York')
        self.assertEqual(self.started().time_zone, 'America/New_York')
        first.refresh_from_db()
        self.assertEqual(first.time_zone, 'America/Los_Angeles')

    def test_none_is_started_in_a_zone_that_cannot_be_loaded(self):
        type(self.ws).objects.filter(pk=self.ws.pk).update(time_zone='Nowhere/Synthetic_Zone')
        answer = self.post_json('/api/dictations', start_body())
        self.assertEqual((answer.status_code, answer.json()['error']), (503, printzone.ZONE_UNAVAILABLE))
        self.assertFalse(Dictation.objects.exists())


class TheOneWriterTests(TestCase):
    def setUp(self):
        self.workspace = ds.practice()

    def stored(self):
        return models.Workspace.objects.get(pk=self.workspace.pk).time_zone

    def test_a_zone_on_offer_is_stored_and_the_one_before_is_told(self):
        self.assertEqual(zones.change(self.workspace, 'America/New_York'), 'America/Los_Angeles')
        self.assertEqual((self.stored(), self.workspace.time_zone), ('America/New_York', 'America/New_York'))
        self.assertEqual(zones.change(self.workspace, 'America/Los_Angeles'), 'America/New_York')
        self.assertEqual(self.stored(), 'America/Los_Angeles')  # chosen, not left out

    def test_anything_else_is_refused_and_nothing_is_written(self):
        for name in ('UTC', 'Europe/Berlin', 'Eastern time', '', None, 5, ['America/New_York']):
            with self.assertRaises(zones.ChangeRefused) as caught:
                zones.change(self.workspace, name)
            self.assertEqual((caught.exception.message, caught.exception.status), (zones.CHOOSE, 400), name)
        with mock.patch('studio.zones.zoneinfo.ZoneInfo', side_effect=zoneinfo.ZoneInfoNotFoundError('none')):
            with self.assertRaises(zones.ChangeRefused) as caught:
                zones.change(self.workspace, 'America/New_York')
        self.assertEqual((caught.exception.message, caught.exception.status), (zones.NOT_LOADED, 503))
        self.workspace.closed_at = clock.now()
        with self.assertRaises(zones.ChangeRefused) as caught:
            zones.change(self.workspace, 'America/New_York')
        self.assertEqual((caught.exception.message, caught.exception.status), (zones.CLOSED, 409))
        self.assertIsNone(self.stored())
