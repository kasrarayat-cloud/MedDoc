"""Main 78d6f6b0's customer surfaces as test oracles (the lead's D1152: for the six live categories every customer surface
- the API's code rows, the page, the PDF with its label, the Excel file, the bundle - is main 78d6f6b0's for the same
round; an anesthesia round alone keeps the anesthesia build's S6 behaviour).

studio/customer.py, exports.py, physician_report.py, physician_xlsx.py, record_bundle.py and static/studio/app.js
exactly as main 78d6f6b0 ships them (release 4.7 with the model words, #1590: every field the coding review writes
through the vendor-name filter - main's code for the six live categories as main now is, the lead's D1222), vendored
under tests/fixtures/main-78d6f6b0/ so every comparison runs wherever the tests run - CI's
clone is shallow and the image has no .git (tests/support/release2.py's pattern) - and each fixture checked against its
git blob id before it is loaded: a fixture that is not its blob fails the test that reads it; it is never skipped.
app.js is the page's oracle (tests/frontend/main_parity.test.cjs checks and loads it the same way).

Each Python module is loaded once, as a module of its own: its relative imports are answered by today's studio package
(ama, audit, bulk, decisions, jobs, models, pagecheck, paging, physician_pdf, specialty, state, storage, fable...) except
the names of the five, which answer each other - main's exports names main's customer, physician_report and
physician_xlsx, main's report main's customer, main's Excel writer main's report, and main's record bundle main's customer
- so what main 78d6f6b0 renders of a round is rendered whole. None of today's helper modules imports studio.customer, so
nothing the oracle calls reaches today's surfaces.

Re-aimed by the merge of main's release 4.7 into the anesthesia build (the lead's D1180): the oracle was main
2a9ff087's (release 4.6 with eyes, vendored under tests/fixtures/main-2a9ff087/), whose code rows' page_note carried
no 'reads' and whose review page drew no second-reading line, so after the merge every live category's round is held
to release 4.7's surfaces - main's as it then was. physician_xlsx.py and record_bundle.py are the same blobs on both.

Re-aimed by main's model words (#1590, merged as main 78d6f6b0; in the anesthesia build since 9855c3c9) - the
verifier's F3, the lead's D1222: the oracle was main 09dee0ef's (release 4.7, vendored under
tests/fixtures/main-09dee0ef/), which served a line's modifiers, a diagnosis's code and a decision's code as the
coding review wrote them, never through the vendor-name filter. So it held this branch's filtered surfaces to release
4.7's unfiltered ones - a code row's modifiers ['59', 'per Claude'] as written, where main and this branch serve
['59', 'per the system'] - and passed only because no parity round named a vendor (tests/test_live_category_parity.py's
vendor-name round names one now). customer.py, exports.py, record_bundle.py and app.js are 78d6f6b0's blobs;
physician_report.py and physician_xlsx.py are the same blobs on both, and every import line the oracle rewrites is
78d6f6b0's, unchanged.

DA-27 changed the reports of every category in one way: their times are in the practice's zone, where main 78d6f6b0
printed UTC. module(name, da27=True) is main's own code with that change alone, written out in DA27 and in
tests/support/report_times.py, each line of it found exactly once: what today's reports are held to byte for byte.
"""
from __future__ import annotations

import hashlib
import sys
import types
from pathlib import Path

from django.conf import settings

from tests.support import report_times

COMMIT = '78d6f6b0974b4774420916d4a9e6082b3cacc120'
FIXTURES = Path(settings.BASE_DIR) / 'tests' / 'fixtures' / 'main-78d6f6b0'
# name -> main 78d6f6b0's git blob id of cpt-studio/studio/<name> (app.js: cpt-studio/studio/static/studio/app.js)
BLOBS = {'customer.py': '9973498c93baa26c2fd936cd1678e10290eec270',
         'exports.py': 'fecdb1cc5f2ff444ed2ce6a9a1f21a853c9ed40b',
         'physician_report.py': '2c1145bc1a377683c70c604d6e8b965b1c63b9ae',
         'physician_xlsx.py': '765f05501a11ff672da59157a6c568820fcf59ce',
         'record_bundle.py': '5ff0fa37035784445edeb69ec6f3c07e42179d12',
         'app.js': '1da3a78d19ae642db6565f257f824b8e0b888c48'}
# Each module's one import line naming another of the five, as main 78d6f6b0 writes it: (that line, the names of the
# five it binds - given main's oracles -, the line without them, answered by today's package)
IMPORTS = {
    'customer': None,
    'physician_report': ('from . import customer, decisions, models, pagecheck, specialty\n', ('customer',),
                         'from . import decisions, models, pagecheck, specialty\n'),
    'physician_xlsx': ('from . import ama, models, physician_report\n', ('physician_report',),
                       'from . import ama, models\n'),
    'exports': ('from . import audit, bulk, customer, decisions, jobs, models, physician_report, physician_xlsx, state\n',
                ('customer', 'physician_report', 'physician_xlsx'),
                'from . import audit, bulk, decisions, jobs, models, state\n'),
    'record_bundle': ('from . import ama, customer, models, state\n', ('customer',), 'from . import ama, models, state\n'),
}
# DA-27, as (main's line, the line it is now): a report's times, and with them the Excel file's two headings, which named
# their zone, the widths of the two columns and the writer's name
DA27 = {'physician_report': report_times.AS_NOW,
        'physician_xlsx': (
            ("WRITER = 'xlsx-writer@2'\n", "WRITER = 'xlsx-writer@4'\n"),
            ("'Approved by', 'Approved at (UTC)',\n", "'Approved by', 'Approved at',\n"),
            ("              'Approved at (UTC)', 'Review type',", "              'Approved at', 'Review type',"),
            ('WIDTHS = (6, 11, 16, None, 16, 28, 22,', 'WIDTHS = (6, 11, 16, None, 16, 28, 26,'),
            ('DX_WIDTHS = (6, 8, 15, 50, 7, 18, 28, 22,', 'DX_WIDTHS = (6, 8, 15, 50, 7, 18, 28, 26,'))}
_LOADED: dict = {}


def git_blob_id(data: bytes) -> str:
    """The id git gives a blob of ``data``."""
    return hashlib.sha1(b'blob %d\x00' % len(data) + data).hexdigest()


def source(name: str) -> str:
    """Main 78d6f6b0's ``name`` (tests/fixtures/main-78d6f6b0/<name>.txt), which must be its git blob."""
    data = (FIXTURES / f'{name}.txt').read_bytes()
    if git_blob_id(data) != BLOBS[name]:
        raise AssertionError(f'tests/fixtures/main-78d6f6b0/{name}.txt is not main 78d6f6b0\'s blob {BLOBS[name]}')
    return data.decode('utf-8')


def module(name: str, *, da27: bool = False) -> types.ModuleType:
    """Main 78d6f6b0's studio module ``name`` ('customer', 'exports', 'physician_report', 'physician_xlsx' or
    'record_bundle'), loaded from its pinned fixture once - and once more with DA-27's times (module docstring)."""
    if (name, da27) in _LOADED:
        return _LOADED[name, da27]
    text = source(f'{name}.py')
    module_name = f'main_78d6f6b0_{name}' + ('_da27' if da27 else '')
    loaded = types.ModuleType(module_name)
    loaded.__dict__.update({'__package__': 'studio', '__file__': str(Path(settings.BASE_DIR) / 'studio' / f'{name}.py')})
    if IMPORTS[name] is not None:
        line, oracles, rest = IMPORTS[name]
        if text.count(line) != 1:
            raise AssertionError(f"main 78d6f6b0's {name}.py no longer imports as this oracle expects: {line.strip()}")
        text = text.replace(line, rest)
        loaded.__dict__.update({oracle: module(oracle, da27=da27) for oracle in oracles})
    if da27:
        for then, now in DA27.get(name, ()):
            if text.count(then) != 1:
                raise AssertionError(f"main 78d6f6b0's {name}.py does not read as DA-27's change expects: {then.strip()}")
            text = text.replace(then, now)
        loaded.__dict__.update(report_times.AS_NOW_NAMES)
    sys.modules[module_name] = loaded  # a dataclass or a named tuple reads its module's namespace through sys.modules
    exec(compile(text, f'main-78d6f6b0 studio/{name}.py', 'exec'), loaded.__dict__)  # noqa: S102 - the oracle
    _LOADED[name, da27] = loaded
    return loaded
