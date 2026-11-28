"""Release 2's coding-path modules as test oracles (release 3, lane C; the pattern of tests/test_r2_word.py for release
1's modules): studio/fable/prompts.py and studio/fable/result.py exactly as release 2 ships them (a680d837b, the blobs
of release 2's request-identity table), vendored under tests/fixtures/release-2/ so every comparison with release 2 runs
wherever the tests run - CI's clone is shallow and the image has no .git - and each fixture checked against its git blob
id before it is loaded, so it cannot drift from release 2 unnoticed. A fixture that is not its blob fails the test that
reads it; it is never skipped.

Release 3 changes both files on purpose (D430; R3-6, R3-7): with ICD-10 off, everything they give must still be release
2's, and these oracles are what "release 2's" is measured against (F1's text half, F3's replay parity)."""
from __future__ import annotations

import hashlib
import types
from pathlib import Path

from django.conf import settings

FIXTURES = Path(settings.BASE_DIR) / 'tests' / 'fixtures' / 'release-2'
# name -> release 2's git blob id (tests/test_request_identity.py's table at a680d837b)
BLOBS = {'prompts.py': 'b353b913e8fdd0c2bb84e76fa70bd13238de5155',
         'result.py': 'fc0ad228732cfb77459056836110fea4f0db88a3'}
_LOADED: dict = {}


def git_blob_id(data: bytes) -> str:
    """The id git gives a blob of ``data``."""
    return hashlib.sha1(b'blob %d\x00' % len(data) + data).hexdigest()


def source(name: str) -> str:
    """Release 2's ``name`` (tests/fixtures/release-2/<name>.txt), which must be its git blob."""
    data = (FIXTURES / f'{name}.txt').read_bytes()
    if git_blob_id(data) != BLOBS[name]:
        raise AssertionError(f'tests/fixtures/release-2/{name}.txt is not release 2\'s blob {BLOBS[name]}')
    return data.decode('utf-8')


def module(name: str) -> types.ModuleType:
    """Release 2's studio.fable module ``name`` ('prompts' or 'result'), loaded from its pinned fixture once. Release 2's
    result.py imports five names from its own prompts module (`from .prompts import ...`): it is given release 2's
    prompts, never today's, so the oracle is release 2's reading whole."""
    if name in _LOADED:
        return _LOADED[name]
    loaded = types.ModuleType(f'lanec_release_2_{name}')
    if name == 'result':
        prompts = module('prompts')
        # the one relative import release 2's result.py makes, answered by release 2's own prompts module
        text = source('result.py')
        anchor = 'from .prompts import CHECKER_MARK, END_MARK, LISTING_KEYS, MISSED_MARK, READER_MARK\n'
        if text.count(anchor) != 1:
            raise AssertionError('release 2\'s result.py no longer imports its prompts as this oracle expects')
        loaded.__dict__.update({key: getattr(prompts, key)
                                for key in ('CHECKER_MARK', 'END_MARK', 'LISTING_KEYS', 'MISSED_MARK', 'READER_MARK')})
        text = text.replace(anchor, '\n')
        exec(compile(text, 'release-2 studio/fable/result.py', 'exec'), loaded.__dict__)  # noqa: S102 - the oracle
    else:
        exec(compile(source(f'{name}.py'), f'release-2 studio/fable/{name}.py', 'exec'), loaded.__dict__)  # noqa: S102
    _LOADED[name] = loaded
    return loaded
