"""The note as it stands (dictation.agents): the live draft with everything that happened to it since replayed over it,
what still keeps it from being signed, and the two forms it is read in - the composition the files are printed from
(dictation.render) and the review page's payload.

A draft is never changed. What happens to it is a row of its own (NoteEdit.op), read in order:

    {'op': 'check', 'state': 'done'|'failed'|'carried', 'findings', 'settled'}   CHECK's reading; by nobody
    {'op': 'title'|'heading'|'line'|'remove'|'add', ...}                     the doctor's edits (agents.note.edited)
    {'op': 'finding', 'id', 'as': 'used'|'kept'}                             the doctor's answer to a finding
    {'op': 'compared'}                                                       "I compared it myself": no check was made
    {'op': 'field', 'field', 'value'}                                        the typed header
    {'op': 'ask', 'text'}                                                    a change asked for in words (FIX)

No AI library: the web reads this module.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date

from studio import customer, physician_pdf
from studio import models as house_models
from studio.fable.document import canonical_text

from . import library
from . import models as dm
from .agents import note as notes
from .render import note_document, note_pdf, note_text

REVIEW_SCHEMA = 'dictation-review@1'
LABELS = {'patient': 'Patient', 'date_of_birth': 'Date of birth', 'date_of_service': 'Date of service',
          'place_of_service': 'Place of service', 'referring_clinician': 'Referring clinician', 'insurance': 'Insurance'}
FIELDS = tuple(LABELS)
DATES = ('date_of_birth', 'date_of_service')
REQUIRED = ('patient', *DATES)
CLINICIAN = 'Clinician'  # the signer's line: a surgeon's, a therapist's and a dietitian's note alike
MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
FIELD_CHARS, NAME_CHARS = 200, 120
TYPE_KEYS = ('id', 'name', 'kind', 'coded')  # what the page is told of the type a note is written as
_ISO = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')


@dataclass
class Current:
    """A draft as it stands now. ``revision`` counts its acts; ``checked`` is '' before a check, else 'done' or
    'failed'; ``asked`` a change the doctor asked for that made no newer draft."""
    draft: object
    kind: object
    note: dict
    not_said: list
    heard: dict
    fields: dict
    changed: dict | None = None
    findings: list = field(default_factory=list)
    settled: list = field(default_factory=list)  # the findings the doctor decided to leave, in words
    checked: str = ''
    compared: bool = False
    asked: str = ''
    revision: int = 0

    @property
    def coded(self) -> bool:
        return self.draft.answer['type']['coded'] is True

    def doubts(self) -> list:
        """The open findings only the doctor can settle, as the next draft carries them (its lines are other lines)."""
        return [{**{key: value for key, value in one.items() if key != 'answered'}, 'line': '', 'section': ''}
                for one in self.findings if one['kind'] == notes.UNCLEAR and not one['answered']]


def tidy(value) -> str:
    """A typed value of the header as it is kept and printed: canonical, its white space single spaces."""
    return ' '.join(canonical_text(value).split()) if isinstance(value, str) else ''


# --- reading a draft ----------------------------------------------------------------------------------------------------

def live_draft(dictation):
    """The draft in force: the newest one not replaced, or None."""
    return dm.NoteDraft.objects.filter(dictation_id=dictation.pk, replaced_at__isnull=True).order_by('-id').first()


def heard_type(dictation) -> dict:
    """What the hearing agent answered for ``dictation``: {'type', 'name', 'kind', 'sure'}, {} without an answer."""
    return (dm.DictationJob.objects.filter(dictation_id=dictation.pk, kind=dm.DictationJob.PICK_TYPE,
                                           state=dm.DictationJob.SUCCEEDED).order_by('-id')
            .values_list('result', flat=True).first()) or {}


def kind_of(dictation):
    """The type ``dictation`` is written as: the library's, or the hearing agent's own for a document no type fits."""
    kind = library.find(dictation.template_id)
    if kind is not None:
        return kind
    heard = heard_type(dictation)
    return library.other(heard.get('name'), heard.get('kind'))


def read(dictation, draft) -> Current:
    answer = draft.answer
    if answer.get('schema') != notes.SCHEMA:
        raise ValueError('a draft of another schema')
    made, typed = answer['type'], dictation.typed or {}
    current = Current(draft=draft, kind=library.find(made['id']) or library.other(made['name'], made['kind']),
                      note=answer['note'], not_said=answer['not_said'], heard=answer['heard'],
                      fields={name: tidy(typed.get(name)) for name in FIELDS}, changed=answer.get('changed'))
    for op in dm.NoteEdit.objects.filter(draft_id=draft.pk).order_by('id').values_list('op', flat=True):
        apply(current, op)
    return current


def field_acts(draft) -> list:
    """[(op, who)] of the typed header's edits: a newer draft keeps them."""
    return [(op, by) for op, by in dm.NoteEdit.objects.filter(draft_id=draft.pk).order_by('id')
            .values_list('op', 'created_by_id') if op.get('op') == 'field']


def apply(current, op) -> None:
    """``op`` made on ``current``; agents.note.Refused, nothing changed, when it cannot be."""
    act, number = op.get('op'), current.revision + 1
    if act not in ('check', 'ask'):
        current.asked = ''  # the doctor went on without it
    if act == 'check':
        current.checked, current.compared = op['state'] if op['state'] != 'carried' else '', False
        current.findings = [dict(one, answered='') for one in op['findings']]
        current.settled = list(op.get('settled', []))
    elif act == 'finding':
        found = next((one for one in current.findings if one['id'] == op.get('id') and not one['answered']), None)
        if found is None or op.get('as') not in ('used', 'kept'):
            raise notes.Refused('gone')
        if op['as'] == 'used':
            correct = correction(found)
            if correct is None:
                raise notes.Refused('gone')
            current.note = notes.edited(current.note, correct, number)
        else:
            current.settled.append(found['note'])
        found['answered'] = op['as']
    elif act == 'compared':
        current.compared = True
    elif act == 'field':
        value = tidy(op.get('value'))
        if op.get('field') not in FIELDS or field_problem(op['field'], value) == 'too_long':
            raise notes.Refused('text')
        current.fields[op['field']] = value
    elif act == 'ask':
        current.asked = op['text']
    else:
        current.note = notes.edited(current.note, op, number)
        for one in current.findings:
            if one['line'] and one['line'] == op.get('id') and not one['answered']:
                one['answered'] = 'edited'
    current.revision = number


def correction(found) -> dict | None:
    """The edit a finding's own correction makes, or None when it names none. Only what was left out is ever added: a
    correction of a line that could not be found would stand beside the wrong line."""
    fix, line = found['fix'], found['line']
    content = {'cells' if isinstance(fix, list) else 'text': fix}
    if line and fix:
        return {'op': 'line', 'id': line, **content}
    if line:
        return {'op': 'remove', 'id': line} if found['kind'] == notes.ADDED else None
    return {'op': 'add', 'section': found['section'], 'from': found['said'], **content} \
        if fix and found['section'] and found['kind'] == notes.MISSING else None


# --- what keeps it from being signed --------------------------------------------------------------------------------------

def field_problem(name, value) -> str:
    """'' when the header's field prints and can go to coding, else a fixed code."""
    if name in DATES:
        try:
            return '' if _ISO.fullmatch(value) and date.fromisoformat(value) else 'date'
        except ValueError:
            return 'date'
    if name == 'insurance':
        from studio.jobs import INSURANCE
        return '' if value in INSURANCE else 'insurance'
    if len(value) > FIELD_CHARS:
        return 'too_long'
    if not value.strip():
        return 'empty' if name in REQUIRED else ''
    return 'unprintable' if note_document.printable_problem(value) else ''


def name_problem(name, username='') -> str:
    """'' when ``name`` may print as the signer, else a fixed code: unset; not stored normalised; over 120 characters; a
    character no one can see (studio.console.hidden_in); no letter or digit; unprintable; the account's username."""
    if not isinstance(name, str) or not name:
        return 'unset'
    if name != ' '.join(unicodedata.normalize('NFC', name).split()):
        return 'not_normalised'
    if len(name) > NAME_CHARS:
        return 'too_long'
    from studio.console import hidden_in
    if hidden_in(name):
        return 'hidden'
    if not any(ch.isalnum() for ch in name):
        return 'no_letter_or_digit'
    if note_document.printable_problem(name):
        return 'unprintable'
    if physician_pdf.blank(name):
        return 'no_ink'
    own = ' '.join(unicodedata.normalize('NFC', username).split())
    return 'username' if own and name.casefold() == own.casefold() else ''


def _bad_character(text) -> str:
    """The Unicode name of the first character of ``text`` the files cannot print, '' when it prints as it stands."""
    if not text or note_document.printable_problem(text) is None:
        return ''
    bad = next((ch for ch in text if note_document.printable_problem(f'a{ch}a')), text[0])
    return unicodedata.name(bad, f'U+{ord(bad):04X}')


def problems(note) -> list:
    """What of ``note`` the files cannot print: {'code': 'character'|'too_wide', 'section', 'line', 'what'}, ``line`` ''
    for a heading, a column title or the note's title."""
    found = []

    def look(text, section='', line=''):
        what = _bad_character(text)
        if what:
            found.append({'code': 'character', 'section': section, 'line': line, 'what': what})
        return not what

    look(note['title'])
    for section in note['sections']:
        for text in (section['title'].upper(), *section['columns']):
            look(text, section['id'])
        for row in section['rows']:
            for at, cell in enumerate(row['cells']):
                word = note_pdf.too_wide(cell, len(row['cells']), at) if cell and look(cell, section['id'], row['id']) \
                    else ''
                if word:
                    found.append({'code': 'too_wide', 'section': section['id'], 'line': row['id'], 'what': word})
        for line in section['lines']:
            look(line['text'], section['id'], line['id'])
    return found


def print_findings(note) -> list:
    """problems(note) as FIX reads a finding."""
    say = {'character': 'The printed page cannot show this character: {}. Write it in plain characters.',
           'too_wide': 'This word is too long for its column: {}. Use fewer columns or shorter words.'}
    return [{'line': one['line'], 'section': one['section'], 'kind': notes.CHANGED, 'said': [], 'fix': '',
             'note': say[one['code']].format(one['what'])} for one in problems(note)]


def open_items(current, name, username) -> dict:
    """What still keeps the note from being signed, {} when nothing does: the header's fields, what cannot print, the
    findings with no answer, a check that was not made, the name to print."""
    items = {'fields': [one for one in FIELDS if field_problem(one, current.fields[one])],
             'problems': problems(current.note), 'findings': [one['id'] for one in current.findings
                                                              if not one['answered']],
             'check': [] if current.checked == 'done' or current.compared else [current.checked or 'none'],
             'name': [name_problem(name, username)] if name_problem(name, username) else [],
             'empty': [] if current.note['sections'] else ['note']}
    return {part: found for part, found in items.items() if found}


# --- the note as it prints ------------------------------------------------------------------------------------------------

def shown(name, value) -> str:
    """A header field as it prints: a date as "14 Jan 2027"."""
    if name in DATES and not field_problem(name, value):
        day = date.fromisoformat(value)
        return f'{day.day} {MONTHS[day.month - 1]} {day.year}'
    return value


def _paragraphs(lines) -> list:
    groups = []
    for line in lines:
        if line['para'] or not groups:
            groups.append([])
        groups[-1].append(line)
    return groups


def _printed(section) -> dict:
    """A section as it prints: a list of two lines or more numbered, a line a paragraph; other lines joined into
    paragraphs, each after its table."""
    rows, lines = section['rows'], section['lines']
    numbered = section['as'] == 'list' and not rows and len(lines) > 1
    return {'title': section['title'], 'numbered': numbered, 'columns': section['columns'] if rows else [],
            'rows': [row['cells'] for row in rows],
            'items': [' '.join(one['text'] for one in group)
                      for group in ([[line] for line in lines] if numbered else _paragraphs(lines))]}


def composition(current, name) -> dict:
    """What note_document.build prints (its contract): the lines above the note, then its sections."""
    fields = current.fields

    def line(key, label=None, text=None):
        return {'key': key, 'label': label or LABELS[key], 'text': shown(key, fields[key]) if text is None else text}

    def if_said(key):
        return [line(key)] if fields[key].strip() else []

    return {'title': current.note['title'], 'identity': [line('patient'), line('date_of_birth')],
            'header': [line('date_of_service'), *if_said('place_of_service'), line('clinician', CLINICIAN, name),
                       *if_said('referring_clinician')],
            'sections': [_printed(section) for section in current.note['sections']]}


def print_name(membership):
    """The PrintName row in force for ``membership`` (the latest), or None."""
    return dm.PrintName.objects.filter(membership_id=membership.pk).order_by('-id').first() if membership else None


# --- the review page ------------------------------------------------------------------------------------------------------

def _remark(draft):
    """How the page shows what an agent says beside the note (a finding's sentence, what was not said): naming no vendor or
    model, as nothing a customer reads does (studio.customer.shown) - except where the doctor's own words hold such a
    name (a Dr. Claude Martin). The note, a finding's correction and the doctor's words are never changed."""
    said = draft.transcript.text
    return customer.shown if customer.shown(said) == said else str


def review_payload(dictation) -> dict | None:
    """What the page draws of the note: None before one exists; of a signed one only its signature's id and its type."""
    if dictation.state == dm.Dictation.SIGNED:
        signature = dm.NoteSignature.objects.select_related('draft').get(dictation_id=dictation.pk)
        return {'schema': REVIEW_SCHEMA, 'dictation': str(dictation.pk), 'signed': True, 'signature': str(signature.pk),
                'type': {key: signature.draft.answer['type'][key] for key in TYPE_KEYS}}
    draft = live_draft(dictation)
    if draft is None:
        return None
    current = read(dictation, draft)
    membership = house_models.Membership.objects.select_related('user').filter(
        user_id=dictation.author_id, workspace_id=dictation.workspace_id).first()
    row = print_name(membership)
    name = row.name if row is not None else ''
    still = open_items(current, name, membership.user.get_username() if membership is not None else '')
    kind, heard = draft.answer['type'], heard_type(dictation)
    auto = heard.get('type') == kind['id']  # heard in what was said, not chosen by the doctor
    remark = _remark(draft)
    return {
        'schema': REVIEW_SCHEMA, 'dictation': str(dictation.pk), 'signed': False, 'draft': draft.pk,
        'revision': current.revision,
        'type': {**{key: kind[key] for key in TYPE_KEYS}, 'auto': auto, 'sure': not auto or heard.get('sure') is True},
        'print_name': name, 'clinician': CLINICIAN,
        'fields': [{'name': key, 'label': LABELS[key], 'value': current.fields[key], 'required': key in REQUIRED,
                    'shown': shown(key, current.fields[key]), 'problem': field_problem(key, current.fields[key]),
                    'heard': current.heard.get(key, '')
                    if current.heard.get(key, '') != current.fields[key] else ''} for key in FIELDS],
        'note': current.note, 'not_said': [remark(one) for one in current.not_said], 'changed': current.changed,
        'asked': current.asked,
        'check': {'state': current.checked, 'compared': current.compared,
                  'findings': [dict(one, note=remark(one['note']), usable=correction(one) is not None)
                               for one in current.findings]},
        'open': still, 'can_sign': not still,
        'shown_sha256': '' if still else note_text.shown_digest(composition(current, name))}
