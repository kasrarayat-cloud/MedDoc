"""The speech key, by path, at send time, in the worker only (DS-18, DS-21; SPEC 2.8, 3.4 "Credentials"; DS-D-35;
lane W). Written from scratch for Dictation: the coder's own reader is not read or imported.

The installer copies the owner's source file unread, checking key NAMES only, to
/etc/cpt-studio/speech-elevenlabs-credentials.env, and binds it read-only into the worker alone at
/run/cpt-studio/speech-elevenlabs-credentials.env (settings.SPEECH_CREDENTIALS_FILE names it). This module reads that
file when, and only when, the live transport sends: never at import, never in the web (it is imported only by
dictation.speech.transport, which the web never loads).

The file's form is the installer's (H_PARTICIPANT_SECRETS): lines `NAME=value`, blank lines and `#` comments allowed, an
optional `export ` before a name. Exactly one line sets ELEVENLABS_API_KEY and no line sets anything else. The value,
its ends stripped and one pair of matching quotes removed, is 1 to 512 printable ASCII characters with no white space
or quote. Anything else - no path, a relative path, a link, not a regular file, over 32,000 bytes, not UTF-8, another
key, the key twice, a malformed value - is refused with CredentialsError, whose sentence is fixed and never holds a byte
of the file. The key is returned to the transport and kept nowhere: never logged, stored, put in a row, an audit row, an
exception or a request's stored form.
"""
from __future__ import annotations

import os
import stat

KEY_NAME = 'ELEVENLABS_API_KEY'
FILE_LIMIT = 32_000  # the size the house's loaders accept (ops/install.py PARTICIPANT_FILE_LIMIT)
KEY_CHARS = 512


class CredentialsError(Exception):
    """The speech credentials file was refused. The sentence is fixed: it never holds a byte of the file."""


def _read(path: str) -> bytes:
    if not path:
        raise CredentialsError('No speech credentials file is configured.')
    if not os.path.isabs(path):
        raise CredentialsError('The speech credentials file is not named by an absolute path.')
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        raise CredentialsError('The speech credentials file does not exist.') from None
    except OSError:
        raise CredentialsError('The speech credentials file is not a regular file that can be read.') from None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise CredentialsError('The speech credentials file is not a regular file that can be read.')
        data = b''
        while len(data) <= FILE_LIMIT:
            chunk = os.read(fd, FILE_LIMIT + 1 - len(data))
            if not chunk:
                break
            data += chunk
    finally:
        os.close(fd)
    if len(data) > FILE_LIMIT:
        raise CredentialsError('The speech credentials file is larger than a credentials file can be.')
    return data


def load(path: str) -> str:
    """The speech key in the file at ``path`` (see the module); CredentialsError otherwise."""
    data = _read(path)
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        raise CredentialsError('The speech credentials file is not UTF-8 text.') from None
    values = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if stripped.startswith('export '):
            stripped = stripped[len('export '):].lstrip()
        name, separator, value = stripped.partition('=')
        if not separator or name.strip() != KEY_NAME:
            raise CredentialsError(f'The speech credentials file sets something other than {KEY_NAME}.')
        values.append(value.strip())
    if len(values) != 1:
        raise CredentialsError(f'The speech credentials file must set {KEY_NAME} exactly once.')
    value = values[0]
    if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
        value = value[1:-1]
    if not 0 < len(value) <= KEY_CHARS or not all(33 <= ord(ch) <= 126 and ch not in '"\'' for ch in value):
        raise CredentialsError(f'The speech credentials file\'s {KEY_NAME} is not a key of the accepted form.')
    return value
