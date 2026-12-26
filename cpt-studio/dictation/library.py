"""Dictation's library: for each medical specialty the ten documents its doctors make most (the owner's D1304).

The types are data, never code: one file a specialty in dictation/notetypes/ (`dictation-library@1`), written by research
agents from published US standards and each checked by a second agent. An outline names what such a document usually
holds, never a finding; the writer leaves out whatever was not said (dictation.agents.instructions).

This module only loads the files, once a process, and orders them as a practice sees them: its own specialties' first,
then what every practice makes (general documents, schedules), then every other specialty's. Any doctor may dictate any
document. It loads no AI library: the web reads it too.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

SCHEMA = 'dictation-library@1'
RELEASE = 1  # every type's version (Dictation.template_version): raised with each change of the files
FOLDER = Path(__file__).resolve().parent / 'notetypes'
SHARED = ('general', 'schedules')  # what every practice makes, right after its own specialties
KINDS = ('visit', 'procedure', 'report', 'letter', 'schedule')
NEVER_CODED = ('letter', 'schedule')
OTHER = 'other'  # the id of a document no type fits: its name and kind are the hearing agent's
OTHER_NAME = 'Medical note'
SORTS = {'visit': 'Visit note', 'procedure': 'Procedure note', 'report': 'Report', 'letter': 'Letter',
         'schedule': 'Schedule'}  # {kind: a title that says no more than it}


@dataclass(frozen=True)
class NoteType:
    """One kind of document: ``sections`` its outline ({'title', 'as', 'holds'} and, for a table, 'columns'), ``ask``
    what doctors forget to say, ``coded`` whether its signed note goes on to CPT coding."""
    id: str
    name: str
    kind: str
    coded: bool
    when: str
    sections: tuple
    ask: tuple
    specialty: str  # its specialty's slug, '' for OTHER
    sha256: str
    version: int = RELEASE


def _sha256(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
                          .encode('utf-8')).hexdigest()


@lru_cache(maxsize=1)
def specialties() -> dict:
    """{slug: (name, (NoteType, ...))} of every file, by slug; ValueError for a file of another schema."""
    found = {}
    for path in sorted(FOLDER.glob('*.json')):
        data = json.loads(path.read_text('utf-8'))
        if data['schema'] != SCHEMA or data['specialty'] != path.stem:
            raise ValueError(f'{path.name} is not a {SCHEMA} file of its own specialty')
        found[path.stem] = (data['name'], tuple(
            NoteType(id=one['id'], name=one['name'], kind=one['kind'], coded=one['coded'], when=one['when'],
                     sections=tuple(one['sections']), ask=tuple(one['ask']), specialty=path.stem, sha256=_sha256(one))
            for one in data['types']))
    return found


@lru_cache(maxsize=1)
def types() -> dict:
    """{id: NoteType} of every type."""
    return {one.id: one for _name, made in specialties().values() for one in made}


def find(type_id):
    """The type ``type_id``, or None."""
    return types().get(type_id) if isinstance(type_id, str) else None


def title_of(kind, heard) -> str:
    """The title of a document of ``kind`` that nobody gave one: the type's name, or where the type was only ``heard``, what
    sort of document it is: the name may say more than the doctor did."""
    return SORTS[kind.kind] if heard else kind.name


def ordered(own) -> list:
    """[(slug, name, types)] as a practice of the specialties ``own`` (slugs) sees them: its own first, in its order,
    then SHARED, then every other specialty by name."""
    held = specialties()
    first = [slug for slug in dict.fromkeys((*own, *SHARED)) if slug in held]
    rest = sorted((slug for slug in held if slug not in first), key=lambda slug: held[slug][0].lower())
    return [(slug, *held[slug]) for slug in (*first, *rest)]


# an addendum to a signed document (Dictation.adds_to): what it adds to makes it one, so no list offers it and `find`
# knows none; it is never coded itself
ADDENDUM = NoteType(id='addendum', name='Addendum', kind='report', coded=False, when='', sections=(), ask=(),
                    specialty='', sha256=_sha256({'id': 'addendum', 'name': 'Addendum', 'kind': 'report'}))


def other(name, kind) -> NoteType:
    """A document no type fits, under the hearing agent's ``name`` and ``kind``: no outline, nothing to ask."""
    name = name if isinstance(name, str) and name.strip() else OTHER_NAME
    kind = kind if kind in KINDS else 'report'
    return NoteType(id=OTHER, name=name, kind=kind, coded=kind not in NEVER_CODED, when='', sections=(), ask=(),
                    specialty='', sha256=_sha256({'id': OTHER, 'name': name, 'kind': kind}))
