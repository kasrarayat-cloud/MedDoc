"""Main 2a9ff087's customer surfaces as test oracles (the lead's D1152: for the six live categories every customer surface
- the API's code rows, the page, the PDF with its label, the Excel file, the bundle - is main 2a9ff087's for the same
round; an anesthesia round alone keeps the anesthesia build's S6 behaviour).

studio/customer.py, exports.py, physician_report.py, physician_xlsx.py, record_bundle.py and static/studio/app.js
exactly as main 2a9ff087 ships them (release 4.6 with the Ophthalmology (eyes) category: the code the six live
categories run), vendored under tests/fixtures/main-2a9ff087/ so every comparison runs wherever the tests run - CI's
clone is shallow and the image has no .git (tests/support/release2.py's pattern) - and each fixture checked against its
git blob id before it is loaded: a fixture that is not its blob fails the test that reads it; it is never skipped.
app.js is the page's oracle (tests/frontend/main_parity.test.cjs checks and loads it the same way).

Each Python module is loaded once, as a module of its own: its relative imports are answered by today's studio package
(ama, audit, bulk, decisions, jobs, models, pagecheck, paging, physician_pdf, specialty, state, storage, fable...) except
the names of the five, which answer each other - main's exports names main's customer, physician_report and
physician_xlsx, main's report main's customer, main's Excel writer main's report, and main's record bundle main's customer
- so what main 2a9ff087 renders of a round is rendered whole. None of today's helper modules imports studio.customer, so
nothing the oracle calls reaches today's surfaces.
"""
from __future__ import annotations

import hashlib
import sys
import types
from pathlib import Path

from django.conf import settings

COMMIT = '2a9ff087c38e496d8e43633a38376e49351a6039'
FIXTURES = Path(settings.BASE_DIR) / 'tests' / 'fixtures' / 'main-2a9ff087'
# name -> main 2a9ff087's git blob id of cpt-studio/studio/<name> (app.js: cpt-studio/studio/static/studio/app.js)
BLOBS = {'customer.py': '0785214b641bf6cabd98c9f158c9f2eb325907ca',
         'exports.py': '39743e3949e0729eab81904401789d199aa6d752',
         'physician_report.py': '8fb0014cd9270ebb5f9a8aa77bbd6185bcc87bdc',
         'physician_xlsx.py': '765f05501a11ff672da59157a6c568820fcf59ce',
         'record_bundle.py': '502451b80ecdc4d6a411be813b1c41216b2a8e89',
         'app.js': '9bc9d88ac9fabd48c41d04b88b3c851f3ddbf8ac'}
# Each module's one import line naming another of the five, as main 2a9ff087 writes it: (that line, the names of the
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
_LOADED: dict = {}


def git_blob_id(data: bytes) -> str:
    """The id git gives a blob of ``data``."""
    return hashlib.sha1(b'blob %d\x00' % len(data) + data).hexdigest()


def source(name: str) -> str:
    """Main 2a9ff087's ``name`` (tests/fixtures/main-2a9ff087/<name>.txt), which must be its git blob."""
    data = (FIXTURES / f'{name}.txt').read_bytes()
    if git_blob_id(data) != BLOBS[name]:
        raise AssertionError(f'tests/fixtures/main-2a9ff087/{name}.txt is not main 2a9ff087\'s blob {BLOBS[name]}')
    return data.decode('utf-8')


def module(name: str) -> types.ModuleType:
    """Main 2a9ff087's studio module ``name`` ('customer', 'exports', 'physician_report', 'physician_xlsx' or
    'record_bundle'), loaded from its pinned fixture once (module docstring)."""
    if name in _LOADED:
        return _LOADED[name]
    text = source(f'{name}.py')
    module_name = f'main_2a9ff087_{name}'
    loaded = types.ModuleType(module_name)
    loaded.__dict__.update({'__package__': 'studio', '__file__': str(Path(settings.BASE_DIR) / 'studio' / f'{name}.py')})
    if IMPORTS[name] is not None:
        line, oracles, rest = IMPORTS[name]
        if text.count(line) != 1:
            raise AssertionError(f"main 2a9ff087's {name}.py no longer imports as this oracle expects: {line.strip()}")
        text = text.replace(line, rest)
        loaded.__dict__.update({oracle: module(oracle) for oracle in oracles})
    sys.modules[module_name] = loaded  # a dataclass or a named tuple reads its module's namespace through sys.modules
    exec(compile(text, f'main-2a9ff087 studio/{name}.py', 'exec'), loaded.__dict__)  # noqa: S102 - the oracle
    _LOADED[name] = loaded
    return loaded
