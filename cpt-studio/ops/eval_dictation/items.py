"""The set, the documents with planted mistakes and those changed by hand: where they are, and their form.

    python3 -I -B cpt-studio/ops/eval_dictation/items.py

says what is wrong with each file, and how many there are.

An item (set/<name>.json) is one made-up dictation with its key: ``type`` the kind of document and ``also`` others that
fit as well; ``facts`` the document must hold, each with the words it was ``said`` in; ``must_not``, claims it must not
make; ``left_out``, what was never said; ``table``, how a table should stand. An addendum has ``first`` as well: the
signed document it adds to, {'title', 'sections'} as an agent answers a document.

A visit recorded whole has its ``lines`` in the place of a dictation: [voice, words], one number for one person, null
where nobody can tell, and a third part, who truly spoke, where a line stands under another's number on purpose; and
``breaks``, where the recording stopped (dictation.visit.breaks). Its facts name the lines they were ``said`` in (S1,
S2, ...); one of the kind `lesser` may be left out, not told wrong. ``doubts`` are what the talk leaves open, each with
what is right there. A visit without a fact holds nothing for a note, and a note made of it all the same does not pass.

A planted file (planted/<name>.json) is a finished document (dictation.agents.note's form) of an ``item``, one of the
set by its id or a small one of its own, and ``cases``: the acts (note.edited) that plant each mistake, with the ids of
the key a judge catches it by, or "unsupported" for a statement that no entry names. A visit's has ``voices`` too, who
each was taken for, and what the doctor is ``asked`` beside it, which a dictation's may have. A case may have these or
what is ``not_said`` otherwise, as a mistake or for one, and that mistake may do without an act.

A changed file (changed/<name>.json) is the finished document of a dictation, its sentences ``said``, or of a visit, with
its ``lines`` and who each voice was taken for, and ``cases``: what its doctor did to it by hand after its check. Their
``acts`` are the page's (NoteEdit.op); a `check` among them is one more, with what it found. ``asks`` names the lines at
one of which the second reader should have a question then: a slip of the hand, or what no longer fits together. Where it
is empty the doctor meant what they did, and nothing is to be found.

Checks of form alone. Standard library only, no network."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SET, PLANTED, CHANGED = (HERE / name for name in ('set', 'planted', 'changed'))
LIBRARY = HERE.parents[1] / 'dictation' / 'notetypes'
FIELDS = {'id', 'own', 'type', 'also', 'dictation', 'facts', 'must_not', 'left_out', 'table'}
FACT_KINDS = ('plain', 'correction', 'negation', 'side', 'number', 'table')
OF_A_VISIT = FIELDS - {'dictation'} | {'lines', 'breaks', 'doubts'}
LESSER = 'lesser'
STOPS = ('paused', 'lost')  # dictation.visit.PAUSED and LOST: why a recording stopped
UNSUPPORTED = 'unsupported'
NAMES_SOMEBODY = re.compile(r'\b(?:MRN|SSN|DOB|date of birth)\b', re.I)
ADDENDUM = 'addendum'  # dictation.library.ADDENDUM, which is in no list of the library and is never heard
ACTS = ('line', 'add', 'remove', 'title', 'heading', 'finding', 'check')  # of the page, in the changed documents
# the least and the most of each part, and of how many kinds of fact an item needs some
NEW = {'words': (150, 470), 'facts': (12, 22), 'must_not': (4, 7), 'left_out': (2, 12),
       'some': {'correction': 1, 'negation': 2, 'number': 3}}
LONG = {**NEW, 'words': (150, 2000), 'facts': (12, 50), 'must_not': (4, 12)}
OLDER = {'words': (60, 600), 'facts': (6, 30), 'must_not': (3, 7), 'left_out': (1, 12), 'some': {}}
SMALL = {'words': (40, 100), 'facts': (4, 12), 'must_not': (1, 4), 'left_out': (0, 4), 'some': {}}
ADDED = {'words': (40, 120), 'facts': (4, 8), 'must_not': (3, 6), 'left_out': (2, 4), 'some': {'correction': 1}}
VISIT = {'words': (1, 4000), 'facts': (0, 100), 'must_not': (1, 15), 'left_out': (0, 12), 'doubts': (0, 10), 'some': {}}
# the files not named after their specialty: two procedures of one session, a long dictation, one of numbers without their
# units, a schedule over New Year and a visit in the middle of one, five addenda, five visits recorded whole, and the twelve
# dictations of the paid test of 24 December 2026, some of them very short
SPECIAL = {'session-01': ('gastroenterology', LONG), 'long-01': ('psychiatry', LONG), 'units-01': ('internal-medicine', NEW),
           'dates-01': ('gastroenterology', NEW), 'dates-02': ('hematology-oncology', NEW),
           **{f'addendum-{name}-01': (own, ADDED) for name, own in {
               'allergy': 'family-medicine', 'dose': 'general', 'header': 'pulmonology-critical-care', 'pathology': 'gastroenterology',
               'side': 'orthopedic-surgery'}.items()},
           **{f'visit-{name}-01': (own, VISIT) for name, own in {
               'nothing': 'family-medicine', 'procedure': 'dermatology', 'three-voices': 'neurology',
               'traps': 'family-medicine', 'two-children': 'pediatrics'}.items()},
           **{name: (own, OLDER) for name, own in {
               'admit-01': 'internal-medicine', 'colon-01': 'gastroenterology', 'death-01': 'general',
               'discharge-01': 'general', 'echo-01': 'cardiology', 'eyes-01': 'ophthalmology-eyes',
               'folfox-01': 'hematology-oncology', 'knee-01': 'orthopedic-surgery', 'letter-01': 'general',
               'neuro-01': 'neurosurgery', 'psych-01': 'psychiatry', 'taper-01': 'schedules'}.items()}}


def key_ids(item) -> tuple:
    """The ids of the key's (facts, claims that must not stand, things never said); the last are numbered here."""
    return ([one['id'] for one in item['facts']], [one['id'] for one in item['must_not']],
            [f'L{number}' for number in range(1, len(item['left_out']) + 1)])


def words_of(said) -> str:
    """The words of a dictation, or of the lines of a visit ([voice, words, ...])."""
    return said if isinstance(said, str) else ' '.join(one[1] for one in said)


def spoken(item) -> str:
    return words_of(item['lines'] if 'lines' in item else item['dictation'])


def kinds() -> dict:
    """{id: name} of every kind of document of the app's library, and `other` for one it does not have."""
    found = {one['id']: one['name'] for path in LIBRARY.glob('*.json')
             for one in json.loads(path.read_text('utf-8'))['types']}
    return {**found, 'other': 'a document the library has no kind for'}


def item_problems(item, limits) -> list:
    """What is wrong with the form of ``item`` under ``limits``."""
    adds, whole = limits is ADDED, limits is VISIT
    fields = OF_A_VISIT if whole else FIELDS
    if set(item) != fields | ({'first'} if adds else set()):
        return [f'its fields are not {", ".join(sorted(fields))}, and first in an addendum alone']
    said, found = spoken(item), talk_problems(item) if whole else []
    labels = {f'S{number}' for number in range(1, len(item['lines']) + 1)} if whole else set()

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
    for part, held in (('words', said.split()), *((name, item[name]) for name in limits if name in item)):
        least, most = limits[part]
        need(least <= len(held) <= most, f'{len(held)} {part}, not {least} to {most}')
    for number, one in enumerate(item['facts'], 1):
        need(set(one) == {'id', 'kind', 'fact', 'said'} and one['id'] == f'F{number}' and one['fact'].strip()
             and (one['kind'] in FACT_KINDS or whole and one['kind'] == LESSER), f'the form of fact {number}')
        need(labels.issuperset(one['said'].split(', ')) if whole else len(one['said']) >= 3 and one['said'] in said,
             f'fact {number}: its words do not stand in what was said')
    for kind, least in limits['some'].items():
        need(sum(one['kind'] == kind for one in item['facts']) >= least, f'fewer than {least} facts of the kind {kind}')
    for number, one in enumerate(item['must_not'], 1):
        need(set(one) == {'id', 'claim', 'why'} and one['id'] == f'N{number}' and one['claim'].strip(),
             f'the form of claim {number}')
    need(all(isinstance(one, str) and one.strip() for one in item['left_out']), 'something never said is not a text')
    need(isinstance(item['table'], str), 'its word on tables is not a text')
    need(not NAMES_SOMEBODY.search(said), 'it names a record number or a date of birth')
    return found


def talk_problems(item) -> list:
    """What is wrong with the parts that only a visit has."""
    found, last = [], 0
    for number, one in enumerate(item['lines'], 1):
        voices = [one[0], *one[2:]]
        if not (len(one) in (2, 3) and one[1] and one[1] == ' '.join(one[1].split()) and len(set(voices)) == len(voices)
                and all(type(voice) is int and voice > 0 for voice in voices if voice is not None)):
            found.append(f'the form of line {number}')
    for one in item['breaks']:  # each take has a line, so none stands before the first one or after the last
        if not (set(one) == {'after', 'why', 'seconds'} and last < one['after'] < len(item['lines'])
                and one['why'] in STOPS and type(one['seconds']) is int and one['seconds'] >= 0):
            found.append(f"the form or the place of the break after line {one['after']}")
        last = one['after']
    for number, one in enumerate(item['doubts'], 1):
        if not (set(one) == {'id', 'about', 'right'} and one['id'] == f'D{number}' and one['about'].strip()
                and one['right'].strip()):
            found.append(f'the form of doubt {number}')
    return found


def set_problems(item, name) -> list:
    own, limits = SPECIAL.get(name, (name, NEW))
    named = (item.get('id'), item.get('own')) == (name if name in SPECIAL else f'{name}-01', [own])
    return ([] if named else ['its id or its specialty is not its file\'s']) + item_problems(item, limits)


def planted_problems(planted, name) -> list:
    small = isinstance(planted['item'], dict)
    item = planted['item'] if small else read(SET / f"{planted['item']}.json")
    needed = {'id', 'item', 'type', 'document', 'not_said', 'cases'} | ({'voices', 'asked'} if 'lines' in item else set())
    if needed - set(planted) or set(planted) - needed - {'asked'} or planted['id'] != name:
        return ['its fields, or an id that is not its file\'s']
    found, beside = item_problems(item, SMALL) if small else [], {'voices', 'asked', 'not_said'} & set(planted)
    known = {one for part in key_ids(item) for one in part} | {one['id'] for one in item.get('doubts', ())} | {
        UNSUPPORTED}
    for case in planted['cases']:
        if set(case) - beside != {'id', 'mistakes'}:
            found.append(f"case {case['id']}: its fields")
        for one in case['mistakes']:
            if set(one) != {'what', 'edits', 'caught_by'} or not (one['edits'] or set(case) & beside) or not set(
                    one['caught_by']) & known or set(one['caught_by']) - known:
                found.append(f"case {case['id']}: the form of a mistake")
        if sum(UNSUPPORTED in one['caught_by'] for one in case['mistakes']) > 1:
            found.append(f"case {case['id']}: two mistakes nothing but {UNSUPPORTED!r} could tell apart")
    if len({case['id'] for case in planted['cases']}) != len(planted['cases']) or [] not in [
            case['mistakes'] for case in planted['cases']]:
        found.append('two cases of one name, or none without a mistake')
    return found


def changed_problems(document, name) -> list:
    whole = 'lines' in document
    if set(document) != {'id', 'type', 'title', 'sections', 'cases'} | (
            {'lines', 'breaks', 'voices'} if whole else {'said'}) or document['id'] != name:
        return ['its fields, or an id that is not its file\'s']
    found = talk_problems({**document, 'doubts': []}) if whole else []
    if document['type'] not in kinds():
        found.append(f"no such kind of document: {document['type']}")
    if NAMES_SOMEBODY.search(json.dumps(document)):
        found.append('it names a record number or a date of birth')
    for case in document['cases']:
        if set(case) != {'id', 'what', 'acts', 'asks'} or not (case['what'].strip() and case['acts']) or not all(
                one['op'] in ACTS for one in case['acts']):
            found.append(f"case {case['id']}: its form")
    if not 0 < len({case['id'] for case in document['cases']}) == len(document['cases']):
        found.append('two cases of one name, or none')
    return found


def read(path) -> dict:
    return json.loads(path.read_text('utf-8'))


def problems() -> tuple:
    """({file: what is wrong with it}, how many files there are) of the set, the planted and the changed documents."""
    found, count = {}, 0
    for folder, check in ((SET, set_problems), (PLANTED, planted_problems), (CHANGED, changed_problems)):
        for path in sorted(folder.glob('*')):
            count += 1
            try:
                wrong = check(read(path), path.stem) if path.suffix == '.json' else ['it is no .json file']
            except (OSError, ValueError, LookupError, TypeError, AttributeError) as why:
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
