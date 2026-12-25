"""The set and the documents with planted mistakes: where they are, and their form.

    python3 -I -B cpt-studio/ops/eval_dictation/items.py

says what is wrong with each file, and how many there are.

An item (set/<name>.json) is one made-up dictation with its key: ``type`` the kind of document and ``also`` others that
fit as well; ``facts`` the document must hold, each with the words it was ``said`` in; ``must_not``, claims it must not
make; ``left_out``, what was never said; ``table``, how a table should stand. An addendum has ``first`` as well: the
signed document it adds to, {'title', 'sections'} as an agent answers a document.

A planted file (planted/<name>.json) is a finished document (dictation.agents.note's form) of an ``item``, one of the
set by its id or a small one of its own, and ``cases``: the acts (note.edited) that plant each mistake, with the ids of
the key a judge catches it by, or "unsupported" for a statement that no entry names.

Checks of form alone. Standard library only, no network."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SET, PLANTED, LIBRARY = HERE / 'set', HERE / 'planted', HERE.parents[1] / 'dictation' / 'notetypes'
FIELDS = {'id', 'own', 'type', 'also', 'dictation', 'facts', 'must_not', 'left_out', 'table'}
FACT_KINDS = ('plain', 'correction', 'negation', 'side', 'number', 'table')
UNSUPPORTED = 'unsupported'
ADDENDUM = 'addendum'  # dictation.library.ADDENDUM, which is in no list of the library and is never heard
# the least and the most of each part, and of how many kinds of fact an item needs some
NEW = {'words': (150, 470), 'facts': (12, 22), 'must_not': (4, 7), 'left_out': (2, 12),
       'some': {'correction': 1, 'negation': 2, 'number': 3}}
LONG = {**NEW, 'words': (150, 2000), 'facts': (12, 50), 'must_not': (4, 12)}
OLDER = {'words': (60, 600), 'facts': (6, 30), 'must_not': (3, 7), 'left_out': (1, 12), 'some': {}}
SMALL = {'words': (40, 100), 'facts': (4, 12), 'must_not': (1, 4), 'left_out': (0, 4), 'some': {}}
ADDED = {'words': (40, 120), 'facts': (4, 8), 'must_not': (3, 6), 'left_out': (2, 4), 'some': {'correction': 1}}
# the files not named after their specialty: two procedures of one session, a long visit, four addenda, and the twelve
# dictations of the paid test of 24 December 2026, some of them very short
SPECIAL = {'session-01': ('gastroenterology', LONG), 'long-01': ('psychiatry', LONG),
           **{f'addendum-{name}-01': (own, ADDED) for name, own in {
               'dose': 'general', 'header': 'pulmonology-critical-care', 'pathology': 'gastroenterology',
               'side': 'orthopedic-surgery'}.items()},
           **{name: (own, OLDER) for name, own in {
               'admit-01': 'internal-medicine', 'colon-01': 'gastroenterology', 'death-01': 'general',
               'discharge-01': 'general', 'echo-01': 'cardiology', 'eyes-01': 'ophthalmology-eyes',
               'folfox-01': 'hematology-oncology', 'knee-01': 'orthopedic-surgery', 'letter-01': 'general',
               'neuro-01': 'neurosurgery', 'psych-01': 'psychiatry', 'taper-01': 'schedules'}.items()}}


def key_ids(item) -> tuple:
    """The ids of the key's (facts, claims that must not stand, things never said); the last are numbered here."""
    return ([one['id'] for one in item['facts']], [one['id'] for one in item['must_not']],
            [f'L{number}' for number in range(1, len(item['left_out']) + 1)])


def kinds() -> dict:
    """{id: name} of every kind of document of the app's library, and `other` for one it does not have."""
    found = {one['id']: one['name'] for path in LIBRARY.glob('*.json')
             for one in json.loads(path.read_text('utf-8'))['types']}
    return {**found, 'other': 'a document the library has no kind for'}


def item_problems(item, limits) -> list:
    """What is wrong with the form of ``item`` under ``limits``."""
    adds = limits is ADDED
    if set(item) != FIELDS | ({'first'} if adds else set()):
        return [f'its fields are not {", ".join(sorted(FIELDS))}, and first in an addendum alone']
    said, found = item['dictation'], []

    def need(right, what):
        if not right:
            found.append(what)

    known = [ADDENDUM] if adds else kinds()
    for one in [item['type'], *item['also']]:
        need(one in known and (one != 'other' or limits is OLDER), f'no such kind of document: {one}')
    if adds:
        first = item['first']
        need(set(first) == {'title', 'sections'} and first['title'].strip() and first['sections'],
             'the form of the signed document it adds to')
    for part, held in (('words', said.split()), *((name, item[name]) for name in ('facts', 'must_not', 'left_out'))):
        least, most = limits[part]
        need(least <= len(held) <= most, f'{len(held)} {part}, not {least} to {most}')
    for number, one in enumerate(item['facts'], 1):
        need(set(one) == {'id', 'kind', 'fact', 'said'} and one['id'] == f'F{number}' and one['kind'] in FACT_KINDS
             and one['fact'].strip(), f'the form of fact {number}')
        need(len(one['said']) >= 3 and one['said'] in said, f'fact {number}: its words do not stand in the dictation')
    for kind, least in limits['some'].items():
        need(sum(one['kind'] == kind for one in item['facts']) >= least, f'fewer than {least} facts of the kind {kind}')
    for number, one in enumerate(item['must_not'], 1):
        need(set(one) == {'id', 'claim', 'why'} and one['id'] == f'N{number}' and one['claim'].strip(),
             f'the form of claim {number}')
    need(all(isinstance(one, str) and one.strip() for one in item['left_out']), 'something never said is not a text')
    need(isinstance(item['table'], str), 'its word on tables is not a text')
    need(not re.search(r'\b(?:MRN|SSN|DOB|date of birth)\b', said, re.I), 'it names a record number or a date of birth')
    return found


def set_problems(item, name) -> list:
    own, limits = SPECIAL.get(name, (name, NEW))
    named = (item.get('id'), item.get('own')) == (name if name in SPECIAL else f'{name}-01', [own])
    return ([] if named else ['its id or its specialty is not its file\'s']) + item_problems(item, limits)


def planted_problems(planted, name) -> list:
    if set(planted) != {'id', 'item', 'type', 'document', 'not_said', 'cases'} or planted['id'] != name:
        return ['its fields, or an id that is not its file\'s']
    small = isinstance(planted['item'], dict)
    item = planted['item'] if small else read(SET / f"{planted['item']}.json")
    found = item_problems(item, SMALL) if small else []
    known = {one for part in key_ids(item) for one in part} | {UNSUPPORTED}
    for case in planted['cases']:
        for one in case['mistakes']:
            if set(one) != {'what', 'edits', 'caught_by'} or not one['edits'] or not set(one['caught_by']) & known or (
                    set(one['caught_by']) - known):
                found.append(f"case {case['id']}: the form of a mistake")
        if sum(UNSUPPORTED in one['caught_by'] for one in case['mistakes']) > 1:
            found.append(f"case {case['id']}: two mistakes nothing but {UNSUPPORTED!r} could tell apart")
    if len({case['id'] for case in planted['cases']}) != len(planted['cases']) or [] not in [
            case['mistakes'] for case in planted['cases']]:
        found.append('two cases of one name, or none without a mistake')
    return found


def read(path) -> dict:
    return json.loads(path.read_text('utf-8'))


def problems() -> tuple:
    """({file: what is wrong with it}, how many files there are) of the set and the planted documents."""
    found, count = {}, 0
    for folder, check in ((SET, set_problems), (PLANTED, planted_problems)):
        for path in sorted(folder.glob('*')):
            count += 1
            try:
                wrong = check(read(path), path.stem) if path.suffix == '.json' else ['it is no .json file']
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as why:
                wrong = [f'it cannot be read as one: {type(why).__name__}']
            if wrong:
                found[f'{folder.name}/{path.name}'] = wrong
    return found, count


def main() -> int:
    found, count = problems()
    for name, wrong in found.items():
        print(f'{name}: {"; ".join(wrong)}')
    print(f'{count} files, {len(found)} not in their form')
    return 1 if found or not count else 0


if __name__ == '__main__':
    sys.exit(main())
