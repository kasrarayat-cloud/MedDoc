"""What a new year changes in the procedure codes, told to both reads of a coding round (the codes of 2027).

The coding models learned the codes up to the middle of 2026: asked about 2027 they name codes that ended, and none of
the new ones. So a round of that year is given one text, the year's sheet (code_years/): what is new, what ended and
what changed on January 1, in our own words, from public sources. The agents judge by it. Nothing here and no other
code looks anything up in it, checks a code against it, warns or holds (the owner's D568).

- Which year (for_date): the newest of YEARS that has begun on the round's date of service; none before the first, and
  such a round is asked exactly what it was asked before there was a sheet. A round whose date is not known is given the
  newest year's: the document states its date, the agents read it there, and the sheet says which services it is for.
  The round's date alone chooses, never the day it is today.
- The sheet (sheet): the file as committed, read once a process and refused when its bytes are not the pinned ones, so
  a round stops before anything is counted or sent.
- The role texts of a year (role_texts): a pair of studio.fable.prompts' texts naming that year in place of 2026, with
  the sentence that says what the sheet is for. They are made from the pair, so whatever changes in it reaches them.

studio.jobs alone reads this module. The next year is one more row of YEARS and one more file; ops/INSTALL.md says what
it has to hold and by when.
"""
from __future__ import annotations

import functools
import hashlib
from datetime import date
from pathlib import Path
from typing import NamedTuple, Optional

from ..fable import prompts

FOLDER = Path(__file__).resolve().parent / 'code_years'


class CodeYear(NamedTuple):
    first_day: date  # the first date of service it is for
    year: int  # the year the role texts name
    file: str  # its sheet, in FOLDER
    sha256: str  # of the file's bytes


# oldest first: for_date takes the newest that has begun
YEARS = (CodeYear(date(2027, 1, 1), 2027, 'cpt-2027.txt',
                  '5c07756aeb93d34e1fcb7de92ac0b88893c332fa85b0beb4b718a80566761d42'),)
# the words of studio.fable.prompts' texts that name the year of the codes: once in each, at the end of its first
# sentence - in the reader's plain, in the checker's in brackets
NAMED = 'current as of {}'
WRITTEN_FOR = 2026
SENTENCE_ENDS = ('.', ').')  # the reader's, the checker's
# what both role texts say of the sheet, directly after that sentence
OF_THE_SHEET = (' The reference text above says what changed in the procedure codes on January 1, {}, and holds codes '
                'newer than you know. For a service from that day on, code by it wherever your memory differs; for an '
                'earlier service, use the codes in force on its date. A code it names, like any code, is used only '
                'when the documentation supports it.')


class SheetChanged(ValueError):
    """A year's sheet is not the file this release pins: no round is told it."""


def for_date(day: Optional[date]) -> Optional[CodeYear]:
    """The year whose sheet a round with the date of service ``day`` is given (module docstring), or None."""
    begun = YEARS if day is None else [year for year in YEARS if year.first_day <= day]
    return begun[-1] if begun else None


@functools.lru_cache(maxsize=None)
def sheet(year: CodeYear) -> str:
    """The text of ``year``'s sheet; SheetChanged when the file is not the pinned one."""
    data = (FOLDER / year.file).read_bytes()
    found = hashlib.sha256(data).hexdigest()
    if found != year.sha256:
        raise SheetChanged(f'{year.file} is {found[:12]}, not the pinned {year.sha256[:12]}')
    return data.decode('utf-8')


def role_texts(year: int, pair: tuple) -> tuple:
    """The (reader, checker) texts of ``year`` made from ``pair`` (module docstring)."""
    return tuple(prompts.anchored(text, [(NAMED.format(WRITTEN_FOR) + end,
                                          NAMED.format(year) + end + OF_THE_SHEET.format(year))])
                 for text, end in zip(pair, SENTENCE_ENDS))


def named_in(role_text: str) -> int:
    """The year of YEARS a role text names; ValueError when it names none of them."""
    for year in YEARS:
        if NAMED.format(year.year) in role_text:
            return year.year
    raise ValueError('this role text names no code year of this release')
