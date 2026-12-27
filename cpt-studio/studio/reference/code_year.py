"""What a new year changes in the procedure codes, told to both reads of a coding round (the codes of 2027), and what
changed during 2026.

The coding models learned the codes before those of 2027: asked about 2027 they name codes that ended, and none of
the new ones; nor do they know those that began on July 1 and October 1, 2026. So a round of 2027, and one of the second
half of 2026, is given one text, its year's sheet (code_years/): what is new, what ended and what changed - on January
1, or each on its own day of 2026 -, in our own words, from public sources. The agents judge by it. Nothing here and no
other code looks anything up in it, checks a code against it, warns or holds (the owner's D568).

- Which year (for_date): the newest of YEARS that has begun on the round's date of service; none before the first, and
  such a round is asked exactly what it was asked before there was a sheet. A round whose date is not known is given the
  newest year's: the document states its date, the agents read it there, and the sheet says which services it is for.
  The round's date alone chooses, never the day it is today.
- The sheet (sheet): the file as committed, read once a process and refused when its bytes are not the pinned ones, so
  a round stops before anything is counted or sent.
- The role texts of a year (role_texts): a pair of studio.fable.prompts' texts naming that year in place of 2026, with
  the words that say what its sheet is for. They are made from the pair, so whatever changes in it reaches them.

studio.jobs alone tells a round by this module; studio.maintenance reads the newest year of YEARS, so that the console
says in time that it ends. The next year is one more row of YEARS and one more file; ops/INSTALL.md says what it has to
hold and by when.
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
    says: str  # what both role texts say of it, directly after the sentence that names the year


# the words of studio.fable.prompts' texts that name the year of the codes: once in each, at the end of its first
# sentence - in the reader's plain, in the checker's in brackets
NAMED = 'current as of {}'
WRITTEN_FOR = 2026
SENTENCE_ENDS = ('.', ').')  # the reader's, the checker's
# of the sheet of a new year, whose codes begin on its first day
OF_THE_SHEET = (' The reference text above says what changed in the procedure codes on January 1, {}, and holds codes '
                'newer than you know. For a service from that day on, code by it wherever your memory differs; for an '
                'earlier service, use the codes in force on its date. A code it names, like any code, is used only '
                'when the documentation supports it.')
# of the sheet of late 2026, whose codes begin and end each on its own day
OF_LATE_2026 = (' The reference text above says what changed in the procedure codes during 2026, and holds codes newer '
                'than you know. Code by it wherever your memory differs, each code from its own first day on and up to '
                'its own last day. A code it names, like any code, is used only when the documentation supports it.')
# oldest first: for_date takes the newest that has begun
YEARS = (CodeYear(date(2026, 7, 1), 2026, 'cpt-2026-late.txt',
                  'bfa69f56d5e5cbb99bc4bb6ac3ea60884c19868b9eda62f9998aaab99c430ea4', OF_LATE_2026),
         CodeYear(date(2027, 1, 1), 2027, 'cpt-2027.txt',
                  '787bd52a8c389567be54bb6f62078b935a05331f00afb15d922e0dbe7679bce4', OF_THE_SHEET.format(2027)))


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
    (says,) = [row.says for row in YEARS if row.year == year]
    return tuple(prompts.anchored(text, [(NAMED.format(WRITTEN_FOR) + end, NAMED.format(year) + end + says)])
                 for text, end in zip(pair, SENTENCE_ENDS))


def named_in(role_text: str) -> int:
    """The year of YEARS a role text names, with the words on its sheet; ValueError for any other text - today's, which
    names 2026 and speaks of no sheet, included."""
    for year in YEARS:
        if NAMED.format(year.year) in role_text and year.says in role_text:
            return year.year
    raise ValueError('this role text names no code year of this release')
