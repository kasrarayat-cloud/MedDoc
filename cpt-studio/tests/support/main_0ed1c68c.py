"""Main 0ed1c68c's quote surfaces as test oracles (release 5.1: a typed document's quotes, notes, requests, stored rows,
reports and marks are byte for byte as before, held against the code before this release, never a copy of this branch's).

studio/customer.py, pagecheck.py, quotecheck.py and fable/quotecheck.py - the four modules release 5.1's R51-1 to R51-3
change - exactly as main 0ed1c68c (release 4.9) ships them. Release 5.0 (b3d1b21b, this branch's merge base) changed one of
the four since, and nothing these comparisons read: studio/quotecheck.py finds a reading already paid for through
studio.jobs. They are vendored under
tests/fixtures/main-0ed1c68c/ so every comparison runs wherever the tests run - CI's clone is shallow and the image has no
.git (tests/support/main_78d6f6b0.py's pattern) - and each checked against its git blob id before it is loaded: a fixture
that is not its blob fails the test that reads it; it is never skipped.

Each is loaded once, as a module of its own. Its imports are answered by today's studio package, but for the names of the
four, which answer each other. The four modules that print what those say and that release 5.1 does not change - exports,
physician_report, physician_xlsx, record_bundle (READERS) - are today's own files, each loaded once more over the
oracle's customer and page check: so a report, an Excel file or a record is rendered whole by the earlier rules. One
import is left to today's package: the report's words customer's quote_mark and anesthesia_mark read as they run
(studio.physician_report, the same file). Nothing else the oracle calls reaches today's four: studio.bulk imports
studio.customer as it runs too, for its display filter and a list's stored states, never for a quote."""
from __future__ import annotations

import hashlib
import importlib
import sys
import types
from pathlib import Path

from django.conf import settings

COMMIT = '0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643'
FIXTURES = Path(settings.BASE_DIR) / 'tests' / 'fixtures' / 'main-0ed1c68c'
# name -> main 0ed1c68c's git blob id of cpt-studio/studio/<name>.py (fable_quotecheck: studio/fable/quotecheck.py)
BLOBS = {'customer': '61368f389c52578f0400123967b237ac2cded476',
         'pagecheck': '44d0f69762a1cb936eadbd2f7b8f5dab3ace362a',
         'quotecheck': 'e65a4e9399c09cfba570b421dbf731ba10dced4c',
         'fable_quotecheck': 'cd78daaa1f5dc5cb4b9d3da1ccd60ab3f2d7e009'}
READERS = ('exports', 'physician_report', 'physician_xlsx', 'record_bundle')
# what a reader asks of the oracle's customer that main 0ed1c68c's had no name for yet, answered by today's: the signed
# addenda to a dictated note (ruling DA-18), which no document of these comparisons has
LATER = {'customer': ('ADDED_TO', 'signed_addenda', 'addenda')}
_FABLE = ('from .fable import quotecheck as fable_quotecheck\n', ('fable_quotecheck',), '')
# each module's import lines naming another of the eight: (that line, the names of the eight it binds, the line without
# them, answered by today's package)
IMPORTS = {
    'pagecheck': (),
    'fable_quotecheck': (('from .. import pagecheck\n', ('pagecheck',), ''),),
    'customer': (('from . import ama, bulk, decisions, jobs, models, pagecheck, paging, request_meta, specialty, state\n',
                  ('pagecheck',),
                  'from . import ama, bulk, decisions, jobs, models, paging, request_meta, specialty, state\n'), _FABLE),
    'quotecheck': (('from . import audit, customer, jobs, models, pagecheck\n', ('customer', 'pagecheck'),
                    'from . import audit, jobs, models\n'), _FABLE),
    'physician_report': (('from . import customer, decisions, models, pagecheck, specialty\n', ('customer', 'pagecheck'),
                          'from . import decisions, models, specialty\n'),),
    'physician_xlsx': (('from . import ama, models, physician_report\n', ('physician_report',),
                        'from . import ama, models\n'),),
    'exports': (('from . import audit, bulk, customer, decisions, jobs, models, physician_report, physician_xlsx, state\n',
                 ('customer', 'physician_report', 'physician_xlsx'),
                 'from . import audit, bulk, decisions, jobs, models, state\n'),),
    'record_bundle': (('from . import ama, customer, models, state\n', ('customer',),
                       'from . import ama, models, state\n'),),
}
_LOADED: dict = {}


def git_blob_id(data: bytes) -> str:
    """The id git gives a blob of ``data``."""
    return hashlib.sha1(b'blob %d\x00' % len(data) + data).hexdigest()


def source(name: str) -> str:
    """Main 0ed1c68c's module ``name`` (a key of BLOBS: tests/fixtures/main-0ed1c68c/<name>.py.txt), which must be its
    git blob; or today's file, for one of READERS."""
    if name in READERS:
        return (Path(settings.BASE_DIR) / 'studio' / f'{name}.py').read_text(encoding='utf-8')
    data = (FIXTURES / f'{name}.py.txt').read_bytes()
    if git_blob_id(data) != BLOBS[name]:
        raise AssertionError(f"tests/fixtures/main-0ed1c68c/{name}.py.txt is not main 0ed1c68c's blob {BLOBS[name]}")
    return data.decode('utf-8')


def module(name: str) -> types.ModuleType:
    """The oracle's module ``name`` (a key of IMPORTS), loaded once (module docstring)."""
    if name in _LOADED:
        return _LOADED[name]
    text = source(name)
    package, own = ('studio.fable', 'quotecheck') if name == 'fable_quotecheck' else ('studio', name)
    module_name = f'main_0ed1c68c_{name}'
    loaded = types.ModuleType(module_name)
    loaded.__dict__.update({'__package__': package,
                            '__file__': str(Path(settings.BASE_DIR, *package.split('.'), f'{own}.py'))})
    for line, names, rest in IMPORTS[name]:
        if text.count(line) != 1:
            raise AssertionError(f'{name} no longer imports as this oracle expects: {line.strip()}')
        text = text.replace(line, rest)
        loaded.__dict__.update({oracle: module(oracle) for oracle in names})
    sys.modules[module_name] = loaded  # a dataclass or a named tuple reads its module's namespace through sys.modules
    exec(compile(text, f'main-0ed1c68c {package}.{own}', 'exec'), loaded.__dict__)  # noqa: S102 - the oracle
    for later in LATER.get(name, ()):
        if hasattr(loaded, later):
            raise AssertionError(f'main 0ed1c68c\'s {name} has {later} itself')
        setattr(loaded, later, getattr(importlib.import_module(f'{package}.{own}'), later))
    _LOADED[name] = loaded
    return loaded
