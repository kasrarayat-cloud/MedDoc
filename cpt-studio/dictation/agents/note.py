"""The note as data: reading an agent's answer, its line ids, and the doctor's edits (dictation.agents).

A note is {'title', 'sections': [{'id': 'T1', 'title', 'as', 'columns', 'rows', 'lines'}]}. A row is {'id': 'N4',
'cells', 'from', 'by'}, a line {'id': 'N5', 'text', 'from', 'by', 'para'}: `from` names the dictation's lines it was
written from, `by` is 'agent' or 'doctor', `para` begins a new paragraph. A table's rows print before its lines. A
section's title may be '' (a letter's): no heading prints. Ids are given here, in print order.

Checks of shape only: an answer whose shape cannot be read is Unreadable and is asked for once more. White space is made
single spaces, and nothing else in an agent's words is ever changed. The doctor's edits are append-only acts
(NoteEdit.op), replayed over the draft's note. No AI library here: the web reads this module.
"""
from __future__ import annotations

import copy
import re
from datetime import date

from studio.fable.document import canonical_text

SCHEMA = 'dictation-note@1'
FORMS = ('text', 'list', 'table')
AGENT, DOCTOR = 'agent', 'doctor'
BY_DOCTOR = 'DOCTOR'  # in an answer's `from`: the doctor's own typed words, not the dictation's
TITLE_CHARS, HEADING_CHARS, COLUMN_CHARS = 60, 80, 40
LINE_CHARS, CELL_CHARS, NOT_SAID_CHARS, FINDING_CHARS = 2000, 400, 160, 600
MAX_SECTIONS, MAX_LINES, MAX_NOT_SAID, MAX_FINDINGS = 40, 500, 12, 60
MIN_COLUMNS, MAX_COLUMNS = 2, 7
ADDED, CHANGED, MISSING, MISPLACED, UNCLEAR = 'added', 'changed', 'missing', 'misplaced', 'unclear'
FINDING_KINDS = (ADDED, CHANGED, MISSING, MISPLACED, UNCLEAR)
HEARD = ('patient', 'date_of_birth', 'date_of_service', 'place_of_service', 'referring_clinician')
_LABEL = re.compile(r'S[1-9][0-9]*')
_SPACE = re.compile(r'\s+')


class Unreadable(ValueError):
    """An agent's answer is not in the shape asked for. The message is fixed words, never the answer's."""


class Refused(ValueError):
    """An edit that cannot be made; the message is one of the fixed reasons the route answers with."""


def words(value, limit, what, *, needed=False) -> str:
    """``value`` with its white space made single spaces, at most ``limit`` characters; Unreadable otherwise."""
    if not isinstance(value, str):
        raise Unreadable(f'{what} is not text')
    clean = _SPACE.sub(' ', canonical_text(value)).strip()
    try:
        clean.encode('utf-8')
    except UnicodeEncodeError:  # half a surrogate pair, which no database column or file can hold
        raise Unreadable(f'{what} holds half a character') from None
    if len(clean) > limit:
        raise Unreadable(f'{what} is too long')
    if needed and not clean:
        raise Unreadable(f'{what} is empty')
    return clean


def _list(value, what) -> list:
    if value is None:
        return []
    if not isinstance(value, list):
        raise Unreadable(f'{what} is not a list')
    return value


def _object(value, what) -> dict:
    if not isinstance(value, dict):
        raise Unreadable(f'{what} is not an object')
    return value


def _sources(value, said) -> tuple:
    """(the dictation lines ``value`` names that exist, whether it names the doctor's own typed words)."""
    named = [item for item in _list(value, 'a "from"') if isinstance(item, str)]
    return [label for label in dict.fromkeys(named) if label in said], BY_DOCTOR in named


def read_note(value, said) -> dict:
    """The writer's answer ``value`` as {'note', 'not_said', 'heard'}; ``said``: the dictation's labels. A section or a
    line of nothing is dropped; a line whose sources do not exist keeps none, which CHECK sees."""
    value, said = _object(value, 'the answer'), frozenset(said)
    sections, count = [], 0
    for raw in _list(value.get('sections'), 'the sections'):
        raw = _object(raw, 'a section')
        form = raw.get('as') if raw.get('as') in FORMS else 'text'
        section = {'id': f'T{len(sections) + 1}', 'title': words(raw.get('title', ''), HEADING_CHARS, 'a heading'),
                   'as': form, 'columns': [], 'rows': [], 'lines': []}
        if form == 'table':
            section['columns'] = [words(item, COLUMN_CHARS, 'a column', needed=True)
                                  for item in _list(raw.get('columns'), 'the columns')]
            width = len(section['columns'])
            if not MIN_COLUMNS <= width <= MAX_COLUMNS or len({item.lower() for item in section['columns']}) != width:
                raise Unreadable('a table has too few or too many columns, or one twice')
            for item in _list(raw.get('rows'), 'the rows'):
                item = _object(item, 'a row')
                cells = [words(cell, CELL_CHARS, 'a cell') for cell in _list(item.get('cells'), 'the cells')]
                if len(cells) > width:
                    raise Unreadable('a row holds more cells than its table has columns')
                if any(cells):
                    count += 1
                    sources, typed = _sources(item.get('from'), said)
                    section['rows'].append({'id': f'N{count}', 'cells': cells + [''] * (width - len(cells)),
                                            'from': sources, 'by': DOCTOR if typed else AGENT})
        for item in _list(raw.get('lines'), 'the lines'):
            item = _object(item, 'a line')
            text = words(item.get('text', ''), LINE_CHARS, 'a line')
            if text:
                count += 1
                sources, typed = _sources(item.get('from'), said)
                section['lines'].append({'id': f'N{count}', 'text': text, 'from': sources,
                                         'by': DOCTOR if typed else AGENT, 'para': item.get('para') is True})
        if section['rows'] or section['lines']:
            sections.append(section)
    if not sections:
        raise Unreadable('the note holds nothing')
    if len(sections) > MAX_SECTIONS or count > MAX_LINES:
        raise Unreadable('the note holds too many sections or lines')
    return {'note': {'title': words(value.get('title', ''), 400, 'the title'), 'sections': sections},
            'not_said': [item for item in (words(one, NOT_SAID_CHARS, 'a thing not said')
                                           for one in _list(value.get('not_said'), 'what was not said')) if item]
            [:MAX_NOT_SAID],
            'heard': read_heard(value.get('heard'))}


def read_heard(value) -> dict:
    """What the doctor said of the header's fields, each '' when not said or not in its form."""
    value = value if isinstance(value, dict) else {}
    found = {}
    for name in HEARD:
        try:
            said = words(value.get(name, ''), 200, name)
            found[name] = date.fromisoformat(said).isoformat() if said and name.startswith('date') else said
        except ValueError:  # Unreadable among them
            found[name] = ''
    return found


def lines(note) -> list:
    """[(section, line or row)] of ``note`` in print order."""
    return [(section, item) for section in note['sections'] for item in (*section['rows'], *section['lines'])]


def read_findings(value, note, said) -> list:
    """The checker's answer ``value`` as findings {'id', 'kind', 'line', 'section', 'said', 'note', 'fix'}: a `line` or
    `section` the note does not hold is '', and a `fix` that does not fit where it goes is ''. ``fix`` is the full text
    of a line, or the list of a row's cells."""
    value, said = _object(value, 'the answer'), frozenset(said)
    where = {item['id']: (section, item) for section, item in lines(note)}
    held = {section['id']: section for section in note['sections']}
    found = []
    if not isinstance(value.get('findings'), list):
        raise Unreadable('the findings are not a list')
    for raw in value['findings']:
        raw = _object(raw, 'a finding')
        if raw.get('kind') not in FINDING_KINDS:
            raise Unreadable('a finding is of no known kind')
        line, section = (one if isinstance(one, str) else '' for one in (raw.get('line'), raw.get('section')))
        line = line if line in where else ''
        section = where[line][0] if line else held.get(section)
        found.append({'id': f'F{len(found) + 1}', 'kind': raw['kind'], 'line': line,
                      'section': section['id'] if section else '', 'said': _sources(raw.get('said'), said)[0],
                      'note': words(raw.get('note', ''), FINDING_CHARS, 'a finding', needed=True),
                      'fix': _fix(raw, section, where[line][1] if line else None)})
    if len(found) > MAX_FINDINGS:
        raise Unreadable('there are too many findings')
    return found


def _fix(raw, section, item):
    fix = raw.get('fix')
    if raw['kind'] == UNCLEAR or section is None or not fix:
        return ''
    is_row = 'cells' in item if item else isinstance(fix, list)
    try:
        if is_row and isinstance(fix, list) and len(fix) == len(section['columns']):
            cells = [words(cell, CELL_CHARS, 'a cell') for cell in fix]
            return cells if any(cells) else ''
        return words(fix, LINE_CHARS, 'a correction') if isinstance(fix, str) and not is_row else ''
    except Unreadable:
        return ''


def with_doubts(found, doubts) -> list:
    """``found`` with the earlier ``doubts`` it does not raise again, each numbered anew: only the doctor ends one."""
    raised = {label for one in found if one['kind'] == UNCLEAR for label in one['said']}
    return [dict(one, id=f'F{number}') for number, one in enumerate(
        (*found, *(one for one in doubts if not raised.intersection(one['said']))), 1)]


def difference(before, after) -> dict:
    """What ``after`` says that ``before`` did not (its lines' ids), and what it no longer says (their words)."""
    def said(item):
        return '; '.join(cell for cell in item['cells'] if cell) if 'cells' in item else item['text']
    was, now = ({said(item) for _section, item in lines(one)} for one in (before, after))
    return {'lines': [item['id'] for _section, item in lines(after) if said(item) not in was],
            'gone': [said(item) for _section, item in lines(before) if said(item) not in now]}


# --- the doctor's edits -------------------------------------------------------------------------------------------------

def _typed(value, limit) -> str:
    try:
        return words(value, limit, 'the text')
    except Unreadable:
        raise Refused('text') from None


def _place(note, line_id):
    for section in note['sections']:
        for group in ('rows', 'lines'):
            for index, item in enumerate(section[group]):
                if item['id'] == line_id:
                    return section, group, index
    raise Refused('gone')


def _section(note, section_id) -> dict:
    for section in note['sections']:
        if section['id'] == section_id:
            return section
    raise Refused('gone')


def _content(section, group, op) -> dict:
    """What ``op`` puts in a line or a row of ``section``, or {} for nothing (which removes it)."""
    if group == 'lines':
        text = _typed(op.get('text'), LINE_CHARS)
        return {'text': text} if text else {}
    cells = op.get('cells')
    if not isinstance(cells, list) or len(cells) != len(section['columns']):
        raise Refused('text')
    cells = [_typed(cell, CELL_CHARS) for cell in cells]
    return {'cells': cells} if any(cells) else {}


def edited(note, op, number) -> dict:
    """``note`` after the act ``op`` (its ``number`` among the draft's acts names a line it adds); Refused when it cannot
    be made. A line the doctor changed is the doctor's; the dictation lines it came from stay named."""
    note = copy.deepcopy(note)
    act = op.get('op')
    if act == 'title':
        note['title'] = _typed(op.get('text'), TITLE_CHARS)
        if not note['title']:
            raise Refused('text')
    elif act == 'heading':
        section = _section(note, op.get('section'))
        section['title'] = _typed(op.get('text'), HEADING_CHARS)
        if not section['title']:
            raise Refused('text')
    elif act == 'line':
        section, group, index = _place(note, op.get('id'))
        content = _content(section, group, op)
        if content:
            section[group][index].update(content, by=DOCTOR)
        else:
            del section[group][index]
    elif act == 'remove':
        section, group, index = _place(note, op.get('id'))
        del section[group][index]
    elif act == 'add':
        section = _section(note, op.get('section'))
        group = 'rows' if section['as'] == 'table' and 'cells' in op else 'lines'
        content = _content(section, group, op)
        if not content or len(lines(note)) >= MAX_LINES:
            raise Refused('text')
        item = {'id': f'D{number}', **content, 'from': op.get('from', []), 'by': DOCTOR}
        if group == 'lines':
            item['para'] = False
        after = [index for index, one in enumerate(section[group]) if one['id'] == op.get('after')]
        section[group].insert(after[0] + 1 if after else len(section[group]), item)
    else:
        raise Refused('unknown')
    note['sections'] = [section for section in note['sections'] if section['rows'] or section['lines']]
    return note
