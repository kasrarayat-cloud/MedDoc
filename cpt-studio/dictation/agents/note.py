"""The note as data: reading an agent's answer, its line ids, and what changes it (dictation.agents).

A note is {'title', 'sections': [{'id': 'T1', 'title', 'as', 'columns', 'rows', 'lines'}]}. A row is {'id': 'N4',
'cells', 'from', 'by'}, a line {'id': 'N5', 'text', 'from', 'by', 'para'}: `from` names the dictation's lines it was
written from, and BY_REQUEST where it was written from a change the doctor asked for in words; `by` is 'doctor' for one the
doctor typed or whose correction they used, else 'agent'; `para` begins a new paragraph. A table's rows print before its
lines. A section's title may be '' (a letter's): no heading prints. Ids are given here, in print order.

Checks of shape only: an answer whose shape cannot be read is Unreadable, with the reason, and is asked for once more.
White space is made single spaces, and nothing else in an agent's words is ever changed. What changes a note is an act
(NoteEdit.op) replayed over the draft's: the doctor's own, or a finding's correction. No AI library here: the web reads
this module.
"""
from __future__ import annotations

import copy
import re
import textwrap
from collections import Counter
from datetime import date
from difflib import SequenceMatcher

from studio.fable.document import canonical_text

from ..render.note_document import printed_row

SCHEMA = 'dictation-note@1'
AGENT, DOCTOR = 'agent', 'doctor'
BY_REQUEST = 'DOCTOR'  # in `from`: the doctor's request in words, not the dictation
# the agents are told smaller limits (dictation.agents.instructions): these only keep out what no page could show
TITLE_CHARS, HEADING_CHARS, COLUMN_CHARS = 120, 160, 80
LINE_CHARS, CELL_CHARS, NOT_SAID_CHARS, FINDING_CHARS = 2000, 400, 600, 1000
MAX_SECTIONS, MAX_LINES, MAX_NOT_SAID, MAX_FINDINGS = 40, 500, 12, 60
MIN_COLUMNS, MAX_COLUMNS = 2, 7
OWN_LINES = 400  # the lines the doctor's own words are put in at most: the rest of MAX_LINES is theirs to add
ADDED, CHANGED, MISSING, MISPLACED, UNCLEAR = 'added', 'changed', 'missing', 'misplaced', 'unclear'
FINDING_KINDS = (ADDED, CHANGED, MISSING, MISPLACED, UNCLEAR)
REPLACE, REMOVE, ADD, MOVE = 'replace', 'remove', 'add', 'move'  # what a finding's correction does (its `do`)
TITLE = 'title'  # the `line` of a finding about the document's title
HEARD = ('patient', 'date_of_birth', 'date_of_service', 'place_of_service', 'referring_clinician')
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


def _sources(value, known) -> list:
    """What ``value`` names of ``known``, each once."""
    return [one for one in dict.fromkeys(item for item in _list(value, 'a "from"') if isinstance(item, str))
            if one in known]


def _columns(value) -> list:
    titles = [words(item, COLUMN_CHARS, 'a column title', needed=True) for item in _list(value, 'the columns')]
    if not MIN_COLUMNS <= len(titles) <= MAX_COLUMNS:
        raise Unreadable(f'a table has fewer than {MIN_COLUMNS} or more than {MAX_COLUMNS} columns')
    if len({title.lower() for title in titles}) != len(titles):
        raise Unreadable('two columns of a table have the same title')
    return titles


def read_note(value, known, before=None) -> dict:
    """The writer's answer ``value`` as {'note', 'not_said', 'heard'}. ``known``: what a line may name as its source, the
    dictation's labels and, after a request, BY_REQUEST; one that names none keeps none, which CHECK sees. A line of the
    note ``before`` that the doctor typed stays theirs while it reads the same under the same heading. A section or a line
    of nothing is dropped."""
    value, known = _object(value, 'the answer'), frozenset(known)
    typed = {(section['title'], said(section, item)): item['from'] for section, item in lines(before)
             if item['by'] == DOCTOR} if before else {}
    sections, count = [], 0

    def whose(section, item, raw):
        theirs = typed.get((section['title'], said(section, item)))
        return {'from': _sources(raw.get('from'), known) if theirs is None else theirs,
                'by': AGENT if theirs is None else DOCTOR}

    for raw in _list(value.get('sections'), 'the sections'):
        raw = _object(raw, 'a section')
        section = {'id': f'T{len(sections) + 1}', 'title': words(raw.get('title', ''), HEADING_CHARS, 'a heading'),
                   'as': 'list' if raw.get('as') == 'list' else 'text', 'columns': [], 'rows': [], 'lines': []}
        rows = [(item, [words(cell, CELL_CHARS, 'a cell') for cell in _list(item.get('cells'), 'the cells')])
                for item in (_object(one, 'a row') for one in _list(raw.get('rows'), 'the rows'))]
        rows = [(item, cells) for item, cells in rows if any(cells)]
        if rows:  # a table, whatever its `as` says
            section.update({'as': 'table', 'columns': _columns(raw.get('columns'))})
        for item, cells in rows:
            if len(cells) != len(section['columns']):  # never filled up: a value would stand under another column's title
                raise Unreadable('a row does not hold exactly one cell for each column')
            count += 1
            row = {'id': f'N{count}', 'cells': cells}
            section['rows'].append({**row, **whose(section, row, item)})
        for item in _list(raw.get('lines'), 'the lines'):
            item = _object(item, 'a line')
            text = words(item.get('text', ''), LINE_CHARS, 'a line')
            if text:
                count += 1
                line = {'id': f'N{count}', 'text': text}
                section['lines'].append({**line, **whose(section, line, item), 'para': item.get('para') is True})
        if section['rows'] or section['lines']:
            sections.append(section)
    if not sections:
        raise Unreadable('the document holds nothing')
    if len(sections) > MAX_SECTIONS or count > MAX_LINES:
        raise Unreadable('the document holds too many sections or lines')
    return {'note': {'title': words(value.get('title', ''), TITLE_CHARS, "the document's title"), 'sections': sections},
            'not_said': [item for item in (words(one, NOT_SAID_CHARS, 'a thing not said')
                                           for one in _list(value.get('not_said'), 'what was not said')) if item]
            [:MAX_NOT_SAID],
            'heard': read_heard(value.get('heard'))}


def own_words(title, text, segments) -> dict:
    """The doctor's confirmed words ``text``, its ``segments`` in their order, as a document they go on with themselves: no
    agent made it. Each sentence is a line (of more than OWN_LINES, two or more together), each new line of theirs a new
    paragraph, and not a word is left out, nor cut but one longer than a line can be."""
    pieces, at = [], 0
    for one in segments:
        start = text.index(one['text'], at)
        pieces.append((one['label'], one['text'], '\n' in text[at:start]))
        at = start + len(one['text'])
    each, made = -(-len(pieces) // OWN_LINES), []
    for part in (pieces[start:start + each] for start in range(0, len(pieces), each)):
        labels = [label for label, _words, _new in part]
        made += [{'text': words_, 'from': labels, 'para': part[0][2] and not number} for number, words_ in enumerate(
            textwrap.wrap(' '.join(' '.join(words_ for _label, words_, _new in part).split()), LINE_CHARS,
                          break_on_hyphens=False))]
    return read_note({'title': title, 'sections': [{'title': '', 'lines': made}]}, [one['label'] for one in segments])


def read_heard(value) -> dict:
    """What the doctor said of the header's fields, each '' when not said or not in its form."""
    value = value if isinstance(value, dict) else {}
    found = {}
    for name in HEARD:
        try:
            given = words(value.get(name, ''), 200, name)
            found[name] = date.fromisoformat(given).isoformat() if given and name.startswith('date') else given
        except ValueError:  # Unreadable among them
            found[name] = ''
    return found


def lines(note) -> list:
    """[(section, line or row)] of ``note`` in print order."""
    return [(section, item) for section in note['sections'] for item in (*section['rows'], *section['lines'])]


def said(section, item) -> str:
    """A line's words, or a row's, each under its column's title."""
    return printed_row(section['columns'], item['cells']) if 'cells' in item else item['text']


def printed_lines(section) -> tuple:
    """(whether the lines of ``section`` print as a numbered list, they in groups that print as one item or paragraph): a
    list of two lines or more is numbered, each line an item; other lines are joined into paragraphs."""
    if section['as'] == 'list' and not section['rows'] and len(section['lines']) > 1:
        return True, [[line] for line in section['lines']]
    groups = []
    for line in section['lines']:
        if line['para'] or not groups:
            groups.append([])
        groups[-1].append(line)
    return False, groups


def told(note) -> list:
    """Everything ``note`` prints, in print order, without its ids: the title, then each section."""
    all_of_it = [note['title']]
    for section in note['sections']:
        numbered, groups = printed_lines(section)
        all_of_it.append([section['title'], section['columns'], [row['cells'] for row in section['rows']], numbered,
                          [[line['text'] for line in group] for group in groups]])
    return all_of_it


def difference(before, after) -> dict:
    """What ``after`` says otherwise than ``before``: whether its title does; the ids of its lines and rows that did not
    stand there in this order under their heading and columns in these words; the words that stand nowhere in it any more;
    and, where every line stands as it did, whether they are laid out otherwise (`moved`)."""
    was, now = ([(section['title'], said(section, item)) for section, item in lines(note)] for note in (before, after))
    stay = {at for _was, start, size in SequenceMatcher(None, was, now, autojunk=False).get_matching_blocks()
            for at in range(start, start + size)}
    new = [item['id'] for at, (_section, item) in enumerate(lines(after)) if at not in stay]
    gone = list((Counter(one for _title, one in was) - Counter(one for _title, one in now)).elements())
    return {'title': before['title'] != after['title'], 'lines': new, 'gone': gone,
            'moved': not new and not gone and told(before)[1:] != told(after)[1:]}


# --- the checker's findings ---------------------------------------------------------------------------------------------

def read_findings(value, note, known) -> list:
    """The checker's answer ``value`` as findings {'id', 'kind', 'line', 'section', 'after', 'said', 'note', 'do', 'fix'}.
    `line` is what it is about: a line's id, TITLE, a section's id (its heading or its column titles), or ''. `do` is what
    its correction does there (_aimed), '' for one that names none or whose correction does not fit the note: the finding
    itself always stays."""
    value, known = _object(value, 'the answer'), frozenset(known)
    if not isinstance(value.get('findings'), list):
        raise Unreadable('the findings are not a list')
    found = []
    for raw in value['findings']:
        raw = _object(raw, 'a finding')
        if raw.get('kind') not in FINDING_KINDS:
            raise Unreadable('a finding is of no known kind')
        found.append({'id': f'F{len(found) + 1}', 'kind': raw['kind'], 'said': _sources(raw.get('said'), known),
                      'note': words(raw.get('note', ''), FINDING_CHARS, 'a finding', needed=True), **_aimed(raw, note)})
    if len(found) > MAX_FINDINGS:
        raise Unreadable('there are too many findings')
    return found


def _aimed(raw, note) -> dict:
    """Where the finding ``raw`` points in ``note`` and what its correction does there. A correction is taken only whole:
    one that names no such place, or words that do not fit it, is none, never another act."""
    line, section, after = (raw[key] if isinstance(raw.get(key), str) else '' for key in ('line', 'section', 'after'))
    where = {item['id']: (part, item) for part, item in lines(note)}
    parts = {part['id']: part for part in note['sections']}
    line = line if line in where or line in parts or line == TITLE else ''
    home = where[line][0] if line in where else parts.get(line) or parts.get(section)
    at = {'line': line, 'section': home['id'] if home else '', 'after': '', 'do': '', 'fix': ''}
    act, fix = raw.get('do'), raw.get('fix')
    if raw['kind'] == UNCLEAR:
        return at
    if act == REMOVE and line in where:
        return {**at, 'do': act}
    if act == REPLACE and line:
        fixed = _fitting(fix, TITLE_CHARS if line == TITLE else HEADING_CHARS if line in parts else LINE_CHARS,
                         home['columns'] if line in where and 'cells' in where[line][1] else None)
        return {**at, 'do': act, 'fix': fixed} if fixed else at
    if act not in (ADD, MOVE) or (act == MOVE and line not in where):
        return at
    into = parts.get(section) or (where[after][0] if after in where else home if act == ADD else None)
    if into is None:
        return at
    row = isinstance(fix, list) or (act == MOVE and not fix and 'cells' in where[line][1])
    fixed = _fitting(fix, LINE_CHARS, into['columns'] if row else None) if fix else ''
    if not fixed and (fix or act == ADD or (row and where[line][0]['columns'] != into['columns'])):
        return at
    beside = [item['id'] for item in into['rows' if row else 'lines'] if act == ADD or item['id'] != line]
    # what is added stands beside a line and is never about it: a change to that line does not answer the finding
    return {'line': line if act == MOVE else '', 'section': into['id'], 'do': act, 'fix': fixed,
            'after': after if after == into['id'] else next((one for one in (after, line) if one in beside), '')}


def _fitting(fix, limit, columns=None):
    """A correction's words, a text or, under ``columns``, a row's cells; '' for any that do not fit."""
    try:
        if columns is None:
            return words(fix, limit, 'a correction')
        cells = [words(cell, CELL_CHARS, 'a cell') for cell in fix] if isinstance(fix, list) else []
        return cells if any(cells) and len(cells) == len(columns) else ''
    except Unreadable:
        return ''


def corrected(note, found, number=0):
    """``note`` with the correction of ``found`` made, or None when it has none that can be made now and changes it."""
    words_ = {'cells' if isinstance(found['fix'], list) else 'text': found['fix']} if found['fix'] else {}
    line, place = found['line'], {'section': found['section'], 'after': found['after']}
    act = {REPLACE: {'op': 'title'} if line == TITLE else {'op': 'line', 'id': line} if not line.startswith('T')
           else {'op': 'heading', 'section': line},
           REMOVE: {'op': 'remove', 'id': line}, ADD: {'op': 'add', 'from': found['said'], **place},
           MOVE: {'op': 'move', 'id': line, **place}}.get(found['do'])
    if act is None:
        return None
    try:
        after = edited(note, {**act, **words_}, number)
    except Refused:
        return None
    return after if told(after) != told(note) else None


def _beside(found, note) -> list:
    """The ids the correction ``found`` may put its line after, in print order: its section's, for the place before the
    first, then those of the section's rows or of its lines; [] once ``note`` holds no such section."""
    row = isinstance(found['fix'], list) or (not found['fix'] and any(
        'cells' in item for _section, item in lines(note) if item['id'] == found['line']))
    return next(([section['id'], *(item['id'] for item in section['rows' if row else 'lines'])]
                 for section in note['sections'] if section['id'] == found['section']), [])


def stands_at(found, note) -> str:
    """The id of what ``found`` is about in ``note`` or, of a correction with a place, of what it goes behind: for the end
    of a section that is what stands last there."""
    if found['do'] not in (ADD, MOVE):
        return found['line']
    return found['after'] or (_beside(found, note) or [''])[-1]


def settled(found, before, after, *, later, moved='') -> str:
    """The `after` of the waiting correction ``found`` once the note ``before`` has become ``after``: two lines put in at
    one place keep the order they were found in (``later``: ``found`` is the second of them), and one whose place was
    behind a line that has gone stands where that line stood. A line that moves is never its own place, and ``moved``, the
    line a correction moved just now, was put in where it stands, wherever it stood."""
    was, now = ([one for one in _beside(found, note) if one != found['line']] for note in (before, after))
    put_in = [one for one in now if one not in was or one == moved]
    line = found['after']
    if not line:  # the end: before a line put in there that was found after it
        return now[-2] if not later and now[1:] and now[-1] in put_in else ''
    if line in now:
        behind = now[now.index(line) + 1:][:1]
        return behind[0] if later and behind and behind[0] in put_in else line
    return next((one for one in reversed(was[:was.index(line)] if line in was else []) if one in now), '')


def with_doubts(found, doubts) -> list:
    """``found`` with every earlier one of ``doubts``, but one it raises of the same line in the same words, all numbered
    anew: only the doctor ends a doubt."""
    raised = {(one['line'], one['note']) for one in found}
    return [dict(one, id=f'F{number}') for number, one in enumerate(
        (*found, *(one for one in doubts if (one['line'], one['note']) not in raised)), 1)]


def carried(found, before, after) -> list:
    """The findings ``found`` of the note ``before`` beside the newer note ``after``: each names the heading that is still
    there, or the line that still reads the same under its heading - under another the same words say something else - and
    none carries a correction, which was made for the older note."""
    def places(note):
        return [*((section['id'], section['id'], (section['title'],)) for section in note['sections']),
                *((item['id'], section['id'], (section['title'], said(section, item))) for section, item in lines(note))]

    says = {place: words_ for place, _section, words_ in places(before)}
    there = {words_: (place, section) for place, section, words_ in reversed(places(after))}
    out = []
    for one in found:
        line, section = (TITLE, '') if one['line'] == TITLE else there.get(says.get(one['line']), ('', ''))
        out.append({**one, 'line': line, 'section': section, 'after': '', 'do': '', 'fix': ''})
    return out


# --- what changes a note ------------------------------------------------------------------------------------------------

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


def _take_out(section, group, index) -> dict:
    """The line or row taken out of ``section``; the paragraph it began is then begun by the line after it."""
    item = section[group].pop(index)
    if item.get('para') and index < len(section[group]):
        section[group][index]['para'] = True
    return item


def _put_in(section, op, item) -> None:
    """``item`` put in ``section`` right after the line ``op`` names, before its rows or lines where it names the section
    itself, else at their end."""
    group = 'rows' if 'cells' in item else 'lines'
    if group == 'lines':
        item['para'] = False
    behind = [section['id'], *(one['id'] for one in section[group])]
    section[group].insert(behind.index(op['after']) if op.get('after') in behind else len(section[group]), item)


def edited(note, op, number) -> dict:
    """``note`` after the act ``op`` (its ``number`` among the draft's acts names a line it adds); Refused when it cannot
    be made. A line the doctor changed is the doctor's; the dictation lines it came from stay named. A 'move' is a
    correction's alone (corrected)."""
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
    elif act == 'columns':
        section = _section(note, op.get('section'))
        try:
            titles = _columns(op.get('cells'))
        except Unreadable:
            raise Refused('columns') from None
        if len(titles) != len(section['columns']):
            raise Refused('columns')
        section['columns'] = titles
    elif act == 'line':
        section, group, index = _place(note, op.get('id'))
        content = _content(section, group, op)
        if content:
            section[group][index].update(content, by=DOCTOR)
        else:
            _take_out(section, group, index)
    elif act == 'remove':
        _take_out(*_place(note, op.get('id')))
    elif act == 'add':
        section = _section(note, op.get('section'))
        content = _content(section, 'rows' if section['as'] == 'table' and 'cells' in op else 'lines', op)
        if not content or len(lines(note)) >= MAX_LINES:
            raise Refused('text')
        _put_in(section, op, {'id': f'D{number}', **content, 'from': op.get('from', []), 'by': DOCTOR})
    elif act == 'part':  # a heading put in above a line: that line and those after it in its section stand under it
        section, group, index = _place(note, op.get('id'))
        title = _typed(op.get('text'), HEADING_CHARS)
        if group != 'lines' or not title or len(note['sections']) >= MAX_SECTIONS or not (
                index or section['rows'] or not section['title']):  # above a section's first line its own heading stands
            raise Refused('text')
        note['sections'].insert(note['sections'].index(section) + 1, {
            'id': f'T{MAX_SECTIONS + number}', 'title': title, 'as': 'list' if section['as'] == 'list' else 'text',
            'columns': [], 'rows': [], 'lines': section['lines'][index:]})
        del section['lines'][index:]
    elif act == 'move':
        into, (section, group, index) = _section(note, op.get('section')), _place(note, op.get('id'))
        words_ = op if 'text' in op or 'cells' in op else section[group][index]
        if words_ is not op and group == 'rows' and section['columns'] != into['columns']:
            raise Refused('text')  # its cells would stand under other titles
        content = _content(into, 'rows' if 'cells' in words_ else 'lines', words_)
        item = _take_out(section, group, index)
        _put_in(into, op, {'id': item['id'], **content, 'from': item['from'], 'by': DOCTOR})
    else:
        raise Refused('unknown')
    note['sections'] = [section for section in note['sections'] if section['rows'] or section['lines']]
    return note
