"""Load one official ICD-10-CM release, check one, or read back the release dates of service select (RELEASE-3 R3-3,
R3-4; D-X-48, D-X-49). The work is studio.reference.icd10cm_import's (loading) and studio.reference.icd10cm's
(release_for); every pin arrives by argument, from ops/install.py's ICD10CM_FILES (D-X-46).

    manage.py import_icd10cm --zip <archive> --release FY2027 --fiscal-year 2027 --effective-start 2026-10-01 \\
        --url <the archive's official URL> --archive-size <bytes> --archive-sha256 <hex> \\
        --codes-member <its path in the archive> --codes-sha256 <hex> --order-member <path> --order-sha256 <hex> \\
        --valid-count <n> --header-count <n> --retrieved-at <ISO-8601 with its offset> \\
        (--expected-delta <added>,<removed>,<revised> | --no-earlier-release) [--check]
    manage.py import_icd10cm --read-back [--date YYYY-MM-DD ...]

An import prints one sentence (its counts, what it wrote, its delta), then one line ANSWER followed by its Outcome as
JSON (counts, hashes, the rows written now, whether the release was installed already, the delta), which the
installer's icd10cm phase reads. An import names the delta it expects against the release before it (the release's own
addenda counts) or that no release before it is installed; --check writes nothing, and with neither prints the delta
unjudged. --read-back writes nothing: one line '<date> <release, or none>' per date - READ_BACK_DATES unless --date
names others -, then one line READ_BACK followed by {date: release or null} as JSON. A refusal is a CommandError that
says why; nothing was written.
"""
import argparse
import datetime as dt
import json
import re

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from studio.reference import icd10cm, icd10cm_import

ANSWER = 'icd10cm-answer '  # ops/install.py ICD10CM_ANSWER reads the line that starts so
READ_BACK = 'icd10cm-read-back '  # ops/install.py ICD10CM_READ_BACK_ANSWER
# D-X-49: the boundary read-back of the three releases (QuillMD's table, D-F-3): none, FY2026-October, FY2026-April,
# FY2027, none. ops/install.py ICD10CM_READ_BACK names the same dates and what each must select.
READ_BACK_DATES = ('2025-09-30', '2025-10-01', '2026-04-01', '2026-10-01', '2027-10-01')
IMPORT_OPTIONS = ('zip_path', 'release', 'fiscal_year', 'effective_start', 'url', 'archive_size', 'archive_sha256',
                  'codes_member', 'codes_sha256', 'order_member', 'order_sha256', 'valid_count', 'header_count',
                  'retrieved_at')
DATE_RE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')


def _date(value):
    if isinstance(value, dt.date) and not isinstance(value, dt.datetime):
        return value
    if isinstance(value, str) and DATE_RE.fullmatch(value):
        try:
            return dt.date.fromisoformat(value)
        except ValueError:
            pass
    raise argparse.ArgumentTypeError(f'{value!r} is not a YYYY-MM-DD date')


def _moment(value):
    if isinstance(value, dt.datetime):
        moment = value
    else:
        try:
            moment = dt.datetime.fromisoformat(value)
        except (TypeError, ValueError):
            raise argparse.ArgumentTypeError(f'{value!r} is not an ISO-8601 date and time') from None
    if timezone.is_naive(moment):
        raise argparse.ArgumentTypeError(f'{value!r} has no UTC offset')
    return moment


def _count(value):
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and value.isascii() and value.isdigit():
        return int(value)
    raise argparse.ArgumentTypeError(f'{value!r} is not a whole number')


def _delta(value):
    parts = value.split(',') if isinstance(value, str) else list(value)
    try:
        counts = [_count(part) for part in parts]
    except argparse.ArgumentTypeError:
        counts = []
    if len(counts) != 3:
        raise argparse.ArgumentTypeError(f'{value!r} is not <added>,<removed>,<revised>')
    return counts


class Command(BaseCommand):
    help = ('Load one official ICD-10-CM release from its pinned archive, check one without writing (--check), or read '
            'back the release dates of service select (--read-back).')

    def add_arguments(self, parser):
        parser.add_argument('--zip', dest='zip_path', help='the archive, an absolute path')
        parser.add_argument('--release', help="the release's name, e.g. FY2027 or FY2026-April")
        parser.add_argument('--fiscal-year', type=_count)
        parser.add_argument('--effective-start', type=_date, help='the first day it can be in force, YYYY-MM-DD')
        parser.add_argument('--url', help="the archive's official URL, as pinned")
        parser.add_argument('--archive-size', type=_count)
        parser.add_argument('--archive-sha256')
        parser.add_argument('--codes-member', help="the codes file's path in the archive")
        parser.add_argument('--codes-sha256')
        parser.add_argument('--order-member', help="the order file's path in the archive")
        parser.add_argument('--order-sha256')
        parser.add_argument('--valid-count', type=_count)
        parser.add_argument('--header-count', type=_count)
        parser.add_argument('--retrieved-at', type=_moment, help='when the archive was downloaded, ISO-8601 with offset')
        parser.add_argument('--expected-delta', type=_delta,
                            help='added,removed,revised against the release before it (its addenda counts)')
        parser.add_argument('--no-earlier-release', action='store_true',
                            help='no release before this one is installed (the first release has no delta)')
        parser.add_argument('--check', action='store_true', help='everything but the write: nothing is written')
        parser.add_argument('--read-back', action='store_true',
                            help='print the release each date selects; nothing is written')
        parser.add_argument('--date', action='append', type=_date, help='--read-back: a date to read back (repeatable)')

    def handle(self, *args, **options):
        if options['read_back']:
            given = [name for name in (*IMPORT_OPTIONS, 'expected_delta') if options.get(name) is not None]
            if given or options['no_earlier_release'] or options['check']:
                raise CommandError('--read-back takes --date alone.')
            try:
                days = [_date(day) for day in (options['date'] or READ_BACK_DATES)]
            except argparse.ArgumentTypeError as exc:
                raise CommandError(str(exc)) from None
            self.read_back(days)
            return
        if options['date']:
            raise CommandError('--date is read by --read-back alone.')
        missing = [name for name in IMPORT_OPTIONS if options.get(name) is None]
        if missing:
            raise CommandError('An import needs ' + ', '.join(
                '--zip' if name == 'zip_path' else '--' + name.replace('_', '-') for name in missing) + '.')
        if options['expected_delta'] is None and not options['no_earlier_release'] and not options['check']:
            raise CommandError('An import names the delta it expects against the release before it (--expected-delta) '
                               'or that no release before it is installed (--no-earlier-release).')
        try:
            pins = icd10cm_import.Pins(
                version=options['release'], fiscal_year=_count(options['fiscal_year']),
                effective_start=_date(options['effective_start']), url=options['url'],
                archive_size=_count(options['archive_size']), archive_sha256=options['archive_sha256'],
                codes_member=options['codes_member'], codes_sha256=options['codes_sha256'],
                order_member=options['order_member'], order_sha256=options['order_sha256'],
                valid_count=_count(options['valid_count']), header_count=_count(options['header_count']),
                retrieved_at=_moment(options['retrieved_at']))
            expected = _delta(options['expected_delta']) if options['expected_delta'] is not None else None
        except argparse.ArgumentTypeError as exc:
            raise CommandError(str(exc)) from None
        try:
            outcome = icd10cm_import.import_release(options['zip_path'], pins, expected_delta=expected,
                                                    no_earlier=options['no_earlier_release'], check=options['check'])
        except icd10cm_import.IcdImportError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(outcome.sentence())
        self.stdout.write(ANSWER + json.dumps(outcome.as_dict(), sort_keys=True))

    def read_back(self, days):
        """The release each of ``days`` selects (icd10cm.release_for, the product's own rule); nothing is written."""
        chosen = {}
        for day in days:
            release = icd10cm.release_for(day)
            chosen[day.isoformat()] = release.version if release is not None else None
            self.stdout.write(f'{day.isoformat()} {chosen[day.isoformat()] or "none"}')
        self.stdout.write(READ_BACK + json.dumps(chosen, sort_keys=True))
