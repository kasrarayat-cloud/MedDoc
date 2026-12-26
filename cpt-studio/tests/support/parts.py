"""The Django suite in parts, so that several machines run it at the same time, each with a database of its own
(CPT_STUDIO_CI_PART in scripts/ci/verify-cpt-studio.sh, the matrix in .github/workflows/cpt-studio.yml):

    manage.py test tests --noinput --testrunner tests.support.parts.PartRunner --part 2/6

Every part finds the whole suite as Django always finds it, then runs the tests of its own modules, in Django's order.
Which modules are whose is a rule over the test files of the checkout, never a list: a new file has its part without
anybody naming it, a module is never split, and every part of a run is made from the same commit and so by the same
division, whatever one machine finds or fails to import. tests/test_suite_parts.py holds this."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from django.core.management.base import CommandError
from django.test.runner import DiscoverRunner
from django.test.utils import iter_test_cases

TESTS = Path(__file__).resolve().parents[1]
# The seconds of the modules that took 50 or more in main's own run of 2026-12-25 (51850994679, 4c2da2773), read from
# its log's times; test_bulk_refute2 as after its set-up's repair of the same day (900 before it). Any other module
# counts as MIDDLE, their mean there. The figures only even the parts out: a stale one makes a part longer than the
# others, never a test without a part.
SECONDS = {
    'tests.test_bulk_refute2': 200, 'tests.test_billing_property': 169, 'tests.test_disposal': 152,
    'tests.test_features': 119, 'tests.test_lists': 110, 'tests.test_throttle': 89, 'tests.test_billing_reversal': 82,
    'tests.test_specialty_check': 56, 'tests.test_r1_repair_s': 55, 'tests.test_admin_console': 54,
    'tests.test_bulk_refute5': 53, 'tests.test_r1_repair_d': 52}
MIDDLE = 9


def test_files() -> list[str]:
    """The checkout's test files, named as discovery names their modules (its own pattern, test*.py, in any folder)."""
    return sorted('.'.join(path.relative_to(TESTS.parent).with_suffix('').parts) for path in TESTS.rglob('test*.py'))


def parts_of(modules, count) -> dict[str, int]:
    """{module: its part, 1 to ``count``}: the longest module first, each to the part with the least to do so far."""
    load, parts = [0] * count, {}
    for module in sorted(modules, key=lambda name: (-SECONDS.get(name, MIDDLE), name)):
        least = load.index(min(load))
        load[least] += SECONDS.get(module, MIDDLE)
        parts[module] = least + 1
    return parts


def module_of(test) -> str:
    """The module ``test`` was written in. One that cannot be imported, or that skips itself whole, is found as a test
    of unittest's own that carries the module's name as its method's."""
    module = type(test).__module__
    return test._testMethodName if module == 'unittest.loader' else module


def which_part(text) -> tuple[int, int]:
    """'2/6' as (2, 6); anything that is no part of a whole is refused, so no test runs under it."""
    found = re.fullmatch(r'([1-9][0-9]*)/([1-9][0-9]*)', text)
    if not found or int(found[1]) > int(found[2]):
        raise argparse.ArgumentTypeError(f'{text!r} is no part K/N with K from 1 to N')
    return int(found[1]), int(found[2])


class PartRunner(DiscoverRunner):
    def __init__(self, *args, part, **options):
        super().__init__(*args, **options)
        self.part, self.count = part

    @classmethod
    def add_arguments(cls, parser):
        super().add_arguments(parser)
        parser.add_argument('--part', required=True, type=which_part, metavar='K/N',
                            help='Runs part K of the N the whole suite is made into, each module in exactly one.')

    def build_suite(self, *args, **options):
        """Part K's tests out of the whole suite, and the one line that says so (read by tests/test_suite_parts.py and
        by the release's scripts). A test whose module is none of the test files - a class written in a helper - is
        part 1's; a part with no test at all is an error."""
        whole = list(iter_test_cases(super().build_suite(*args, **options)))
        parts = parts_of(test_files(), self.count)
        mine = [test for test in whole if parts.get(module_of(test), 1) == self.part]
        if not mine:
            raise CommandError(f'Part {self.part} of {self.count} has none of the {len(whole)} tests found.')
        modules = sorted(set(map(module_of, mine)))
        print(f'CPT Studio Django suite, part {self.part} of {self.count}: {len(mine)} of {len(whole)} tests, '
              f'{len(modules)} of {len(set(map(module_of, whole)))} modules: {" ".join(modules)}', flush=True)
        return self.test_suite(mine)
