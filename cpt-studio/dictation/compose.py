"""The note as it stands (dictation.agents): the live draft with everything that happened to it since replayed over it,
what still keeps it from being signed, and the two forms it is read in - the composition the files are printed from
(dictation.render) and the review page's payload.

A draft is never changed. What happens to it is a row of its own (NoteEdit.op), read in order:

    {'op': 'check', 'state': 'done'|'failed'|'carried', 'findings', 'decided'}   CHECK's reading; by nobody
    {'op': 'title'|'heading'|'columns'|'line'|'remove'|'add'|'part', ...}    the doctor's edits (agents.note.edited)
    {'op': 'finding', 'id', 'as': 'used'|'kept'}                             the doctor's answer to a finding
    {'op': 'compared'}                                                       "I compared it myself": no check was made
    {'op': 'field', 'field', 'value'}                                        the typed header
    {'op': 'ask', 'text'}                                                    a change asked for in words (FIX)

No AI library: the web reads this module.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from bisect import bisect_left
from dataclasses import dataclass, field
from datetime import date

from django.utils import timezone

from studio import customer, physician_pdf
from studio import models as house_models
from studio.fable.document import canonical_text

from . import library, passkeys, printzone, visit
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
ADDS_TO = 'Addendum to'  # an addendum's line that names the signed document it adds to
MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
FIELD_CHARS, NAME_CHARS = 200, 120
TYPE_KEYS = ('id', 'name', 'kind', 'coded')  # what the page is told of the type a note is written as
PUTS_IN = (notes.ADD, notes.MOVE)  # the corrections that put a line in the note
_ISO = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')


@dataclass
class Current:
    """A draft as it stands now. ``revision`` counts its acts; ``checked`` is '' before a check, else 'done' or
    'failed'; ``typed`` whether the doctor changed the note by hand after that check, which so has not read all that
    stands; ``asked`` a change the doctor asked for that made no newer draft; ``decided`` what the doctor decided about
    the note against the dictation or a finding, in the sentences the agents are told; ``last`` the highest number a
    finding of this draft has had: a newer check numbers what it raises on from it, so an answer to an older finding, from
    a page that still shows it, is never one to another. ``adds_to``: an addendum's first document (first_document)."""
    draft: object
    kind: object
    note: dict
    not_said: list
    heard: dict
    fields: dict
    adds_to: object = None
    changed: dict | None = None
    findings: list = field(default_factory=list)
    decided: list = field(default_factory=list)
    checked: str = ''
    compared: bool = False
    typed: bool = False
    asked: str = ''
    last: int = 0
    revision: int = 0

    @property
    def coded(self) -> bool:
        return self.adds_to is None and self.draft.answer['type']['coded'] is True

    @property
    def voices(self) -> dict:
        """Who a visit's writer took each voice for, {'V1': 'doctor'}, '' where it did not say; {} of a dictation's note."""
        return self.draft.answer.get('voices', {})

    def waiting(self) -> list:
        """The findings the doctor has not answered, as another row of checks keeps them."""
        return [{key: value for key, value in one.items() if key != 'answered'}
                for one in self.findings if not one['answered']]

    def doubts(self) -> list:
        """The waiting findings only the doctor can settle."""
        return [one for one in self.waiting() if one['kind'] == notes.UNCLEAR]

    def wrong(self) -> list:
        """The waiting findings the correcting agent is given."""
        return [one for one in self.waiting() if one['kind'] != notes.UNCLEAR]


def tidy(value) -> str:
    """A typed value of the header as it is kept and printed: canonical, its white space single spaces."""
    return ' '.join(canonical_text(value).split()) if isinstance(value, str) else ''


# --- reading a draft ----------------------------------------------------------------------------------------------------

def live_draft(dictation):
    """The draft in force: the newest one not replaced, or None. One of an earlier release, which nothing here reads, is
    none: the note can be written again. Read with its transcript, so a Discard between the two leaves no draft without."""
    return (dm.NoteDraft.objects.select_related('transcript')
            .filter(dictation_id=dictation.pk, replaced_at__isnull=True, answer__schema=notes.SCHEMA).order_by('-id').first())


def heard_type(dictation) -> dict:
    """What the hearing agent answered for ``dictation``: {'type', 'name', 'kind', 'sure'}, {} without an answer."""
    return (dm.DictationJob.objects.filter(dictation_id=dictation.pk, kind=dm.DictationJob.PICK_TYPE,
                                           state=dm.DictationJob.SUCCEEDED).order_by('-id')
            .values_list('result', flat=True).first()) or {}


def kind_of(dictation):
    """The type ``dictation`` is written as: the library's, the hearing agent's own for a document no type fits, or an
    addendum."""
    if dictation.adds_to_id:
        return library.ADDENDUM
    kind = library.find(dictation.template_id)
    if kind is not None:
        return kind
    heard = heard_type(dictation)
    return library.other(heard.get('name'), heard.get('kind'))


def was_heard(dictation, kind) -> bool:
    """Whether ``kind`` is what the hearing agent took ``dictation`` for, and so none the doctor chose, nor an addendum: its
    name may say more than the doctor did."""
    return heard_type(dictation).get('type') == kind.id


def first_title(dictation, kind) -> str:
    """The title of a note that was given none, by the writer or because the doctor writes it themself (library.title_of)."""
    return own_title(dictation) or library.title_of(kind, was_heard(dictation, kind))


def read(dictation, draft) -> Current:
    answer = draft.answer
    made, typed, first = answer['type'], dictation.typed or {}, first_document(dictation)
    kind = library.find(made['id']) or library.other(made['name'], made['kind']) if first is None else library.ADDENDUM
    current = Current(draft=draft, kind=kind, note=answer['note'], not_said=answer['not_said'], heard=answer['heard'],
                      fields={name: tidy(typed.get(name)) for name in FIELDS}, changed=answer.get('changed'),
                      adds_to=first)
    for edit in draft.edits.all():
        apply(current, edit.op)
    return current


def signed(signature):
    """What ``signature`` signed, or None where this release cannot read its draft: an earlier release's, or one holding
    an act this release does not take. The signed files and text hold it all the same."""
    if signature.draft.answer.get('schema') != notes.SCHEMA:
        return None
    try:
        return read(signature.dictation, signature.draft)
    except notes.Refused:
        return None


def field_acts(draft_id) -> list:
    """[(op, who)] of the typed header's edits: a newer draft keeps them."""
    return [(op, by) for op, by in dm.NoteEdit.objects.filter(draft_id=draft_id).order_by('id')
            .values_list('op', 'created_by_id') if op.get('op') == 'field']


def signed_fields(dictation, signature) -> dict:
    """The typed header of ``dictation`` as ``signature`` signed it, in this release or an earlier one: the form as
    started with every `field` act of the signed draft applied. Both are append-only, so they read the same at any
    later time."""
    fields = {name: str((dictation.typed or {}).get(name, '')) for name in FIELDS}
    for op, _by in field_acts(signature.draft_id):
        if op.get('field') in FIELDS:
            fields[op['field']] = op.get('value', '')
    return fields


def patient_names(dictations) -> dict:
    """The patient's name of each of ``dictations`` as it is typed by now, '' for none: at its start, or in its note since,
    whose newest draft holds every such act (keep)."""
    names = {one.pk: str((one.typed or {}).get('patient', '')) for one in dictations}
    acts = dm.NoteEdit.objects.filter(draft__dictation__in=names, op__op='field', op__field='patient').order_by('id')
    names.update((pk, op.get('value', '')) for pk, op in acts.values_list('draft__dictation', 'op'))
    return names


def keep(dictation, made, kind, *, run, transcript, before=None, found=(), decided=()):
    """``made`` (agents.note.read_note's, with what else is stored beside the note) kept as the live draft of ``dictation``,
    which the caller holds locked: the older draft is replaced, and the edits of its typed header go along (an addendum's
    header is its document's), as do the findings ``found`` of the note ``before`` that wait on and what the doctor
    ``decided``."""
    stored = {'schema': notes.SCHEMA, 'type': {key: getattr(kind, key) for key in (*TYPE_KEYS, 'specialty')}, **made}
    older = dm.NoteDraft.objects.filter(dictation_id=dictation.pk).order_by('-id').first()
    dm.NoteDraft.objects.filter(dictation_id=dictation.pk, replaced_at__isnull=True).update(replaced_at=timezone.now())
    draft = dm.NoteDraft.objects.create(
        dictation=dictation, run=run, transcript=transcript, template_id=kind.id, template_version=kind.version,
        template_sha256=kind.sha256, answer=stored, answer_sha256=hashlib.sha256(json.dumps(
            stored, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest())
    acts = field_acts(older.pk) if older is not None and not dictation.adds_to_id else []  # an addendum's: its document's
    if found or decided:
        acts.append(({'op': 'check', 'state': 'carried', 'decided': list(decided),
                      'findings': notes.carried(found, before.note, made['note'])}, None))
    dm.NoteEdit.objects.bulk_create([dm.NoteEdit(draft=draft, op=op, created_by_id=by) for op, by in acts])
    return draft


def apply(current, op) -> None:
    """``op`` made on ``current``; agents.note.Refused, nothing changed, when it cannot be."""
    act, number = op.get('op'), current.revision + 1
    if act not in ('check', 'ask'):
        current.asked = ''  # the doctor went on without it
    if act == 'check':
        current.checked, current.compared, current.typed = op['state'] if op['state'] != 'carried' else '', False, False
        # what the doctor used or changed of an earlier one stays known: by it the page tells AI's words from their own
        current.findings = [*(one for one in current.findings if one['answered'] in ('used', 'edited')),
                            *(dict(one, answered='') for one in op['findings'])]
        current.last = max([current.last, *(int(one['id'][1:]) for one in op['findings'])])
        current.decided = list(op['decided'])
    elif act == 'finding':
        found = next((one for one in current.findings if one['id'] == op.get('id') and not one['answered']), None)
        if found is None or op.get('as') not in ('used', 'kept'):
            raise notes.Refused('gone')
        note = notes.corrected(current.note, found, number) if op['as'] == 'used' else current.note
        if note is None:
            raise notes.Refused('gone')
        found['answered'] = op['as']
        if op['as'] == 'kept':
            current.decided.append(f"Left as it stands, though it was pointed out: {found['note']}")
        else:
            if found['do'] == notes.MOVE:
                item = next(item for _section, item in notes.lines(current.note) if item['id'] == found['line'])
                words = item.get('cells', item.get('text'))
                if found['fix'] in ('', words):  # it moved as it stood: these are the correction's words, unless typed
                    found['fix'] = '' if item['by'] == notes.DOCTOR else words
            _changed(current, note, found['line'])
    elif act == 'compared':
        current.compared = True
    elif act == 'field':
        value = tidy(op.get('value'))
        if op.get('field') not in FIELDS or field_problem(op['field'], value) == 'too_long':
            raise notes.Refused('text')
        current.fields[op['field']] = value
    elif act == 'ask':
        current.asked = op['text']
    elif act == 'part':
        _parted(current, notes.edited(current.note, op, number))
        current.typed = True
    else:
        note = notes.edited(current.note, op, number)
        if notes.told(note) != notes.told(current.note):  # what is saved as it was answers nothing, and stays whose it was
            _changed(current, note, {'title': notes.TITLE, 'heading': op.get('section'), 'columns': op.get('section')}
                     .get(act, op.get('id', '')), answers=op.get('finding', ''), columns=act == 'columns')
            current.typed = True
    current.revision = number


def changes_given(current, op) -> bool:
    """Whether ``op`` would change an addendum's title or its header, which its signed document gives: no such act is
    taken. One that a release before addenda took is replayed as it stands."""
    titles = [one['id'] for one in current.findings if one['line'] == notes.TITLE]
    return current.adds_to is not None and (
        op['op'] in ('title', 'field') or op.get('as') == 'used' and op.get('id') in titles)


def told(act, section, item) -> str:
    """A line or row the doctor took out, or had typed: ``act`` of it, as the agents are told."""
    return f"{act}{f' under {section['title']}' if section['title'] else ''}: {notes.said(section, item)}"


def _deleted(section, item) -> str:
    return told('Deleted', section, item)


def _withdrawn(one) -> None:
    """The finding ``one`` stays open in its own words, without its correction: that was made for the note as the check saw it."""
    one.update({'earlier': True, 'do': '', 'fix': '', 'after': ''})


def _parted(current, note) -> None:
    """``note`` in place of the present one, the doctor having put a heading in above a line: a decision of theirs. No line
    changed, so every finding stays, under the heading that its line now stands under; only a correction that puts a line in
    goes (_changed). A part without a title that got its heading so is the new part."""
    here = {item['id']: section['id'] for section, item in notes.lines(note)}
    was, now = ({section['id'] for section in each['sections']} for each in (current.note, note))
    new = next(section for section in note['sections'] if section['id'] not in was)
    for one in current.findings:
        one['section'] = here.get(one['line'] or one['after'], one['section'])
        one.update({key: new['id'] for key in ('line', 'section') if one[key] in was - now})
        if one['do'] in PUTS_IN and not one['answered']:
            _withdrawn(one)
    current.decided.append(f"The heading: {new['title']} (put in above: {new['lines'][0]['text']})")
    current.note = note


def _changed(current, note, line, *, answers='', columns=False) -> None:
    """``note`` in place of the present one, the doctor having changed what ``line`` names (a line, the section of a heading
    or, with ``columns``, of a table's column titles, or TITLE; '' for a line added). What they took out or named anew is a
    decision of theirs. A finding is answered when they opened it to make this change (``answers``) or when its line has
    gone. Every other one stays open. One about ``line`` has no correction any more, for they may have changed something else
    there and it was made of the words as they were; nor has any that puts a line in, whatever was changed: which line belongs
    beside which is not for code to say. The correcting agent reads the note as it stands (the act `ask`), or the doctor does."""
    before, current.note = current.note, note
    left = {item['id'] for _section, item in notes.lines(note)}
    titles = {section['id']: section['title'] for section in note['sections']}
    current.decided += [_deleted(section, item) for section, item in notes.lines(before) if item['id'] not in left]
    stand = {_deleted(section, item) for section, item in notes.lines(note)}
    current.decided = [one for one in current.decided if one not in stand]  # typed there again, it is not out
    if note['title'] != before['title']:
        current.decided.append(f"The document's title: {note['title']}")
    current.decided += [f"The heading: {titles[section['id']]} (it was: {section['title']})" for section in before['sections']
                        if titles.get(section['id'], section['title']) != section['title']]
    named = {section['id']: section['columns'] for section in note['sections']}
    current.decided += [f"The columns: {' ; '.join(named[section['id']])} (they were: {' ; '.join(section['columns'])})"
                        for section in before['sections']
                        if named.get(section['id'], section['columns']) != section['columns']]
    for one in current.findings:
        if one['answered']:
            continue
        about = bool(line) and one['line'] == line
        stands = line in left or line in titles or line == notes.TITLE
        if about and (one['id'] == answers or not stands):
            one['answered'] = 'edited'
            current.decided.append(f"{'Typed anew' if stands else 'Taken out'} after it was pointed out: {one['note']}")
        elif (one['do'] in PUTS_IN
              or about and not (columns and one['do'] == notes.REPLACE)  # a new heading may still replace the one over new columns
              or columns and one['section'] == line and isinstance(one['fix'], list)):  # cells made for the titles as they were
            _withdrawn(one)


# --- an addendum (Dictation.adds_to) ----------------------------------------------------------------------------------

def first_locked(pk, workspace_id, author_id):
    """The document ``pk`` an addendum of this doctor in this practice may add to, locked until the transaction ends:
    their own, signed, and no addendum itself; None for any other."""
    return dm.Dictation.objects.select_for_update(of=('self',)).select_related('signature').filter(
        pk=pk, workspace_id=workspace_id, author_id=author_id, state=dm.Dictation.SIGNED, adds_to__isnull=True).first()


def first_document(dictation):
    """The signature of the signed document the addendum ``dictation`` adds to; None for any other dictation."""
    return dictation.adds_to.signature if dictation.adds_to_id else None


def signed_beside(dictation) -> list:
    """The signed texts the addendum ``dictation`` is read beside: its document's and the addenda's to it signed by now,
    oldest first; [] for any other dictation."""
    first = first_document(dictation)
    if first is None:
        return []
    added = dm.NoteSignature.objects.filter(dictation__adds_to_id=dictation.adds_to_id).order_by('signed_at')
    return [first.text, *added.values_list('text', flat=True)]


def signed_title(signature) -> str:
    """The title a signed document printed, whichever release signed it: its signed text begins with it."""
    return signature.text.split('\n', 1)[0]


def own_title(dictation) -> str:
    """The title of the addendum ``dictation``, which the page gives and nobody changes; '' for any other dictation."""
    first = first_document(dictation)
    return '' if first is None else f'{library.ADDENDUM.name}: {signed_title(first)}'


def named(signature) -> str:
    """A signed document as an addendum's printed line names it: its title, its reference and when it was signed, as that
    document itself says it (in its own zone, whatever the addendum's is)."""
    when = printzone.stamp(signature.signed_at, signature.dictation.time_zone)
    return f'{signed_title(signature)}, {note_document.reference(signature.pk)}, signed {when}'


def said_to_add_to(signature) -> str:
    """The document that a signed addendum's own header names (named), as it was printed; '' where it names none: a release
    that knew no addendum signed it."""
    lead, (_title, *header) = note_document.printed_line(ADDS_TO, ''), signature.text.split('\n\n', 1)[0].split('\n')
    return next((line.removeprefix(lead) for line in header if line.startswith(lead)), '')


# --- what keeps it from being signed --------------------------------------------------------------------------------------

def field_problem(name, value) -> str:
    """'' when the header's field prints and can go to coding, else a fixed code."""
    if len(value) > FIELD_CHARS:
        return 'too_long'
    if name in DATES:
        try:
            return '' if _ISO.fullmatch(value) and date.fromisoformat(value) else 'date'
        except ValueError:
            return 'date'
    if name == 'insurance':
        from studio.jobs import INSURANCE
        return '' if value in INSURANCE else 'insurance'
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
    """The Unicode name of the first character of ``text`` the files cannot print, '' when it prints as it stands: the last
    of the shortest beginning that does not print, for a mark may print on one letter and not on another."""
    if not text or note_document.printable_problem(text) is None:
        return ''
    bad = text[bisect_left(range(len(text) - 1), True, key=lambda at: note_document.printable_problem(text[:at + 1] + 'a') is not None)]
    return unicodedata.name(bad, f'U+{ord(bad):04X}')


def problems(note) -> list:
    """What of ``note`` the files cannot print: {'code': 'character'|'too_wide', 'part': 'title'|'heading'|'columns'|'line',
    'section', 'line', 'what'}, ``line`` '' but for a line or a row."""
    found = []

    def look(text, part, section='', line=''):
        what = _bad_character(text)
        if what:
            found.append({'code': 'character', 'part': part, 'section': section, 'line': line, 'what': what})
        return not what

    look(note['title'], 'title')
    for section in note['sections']:
        look(note_document.capitals(section['title']), 'heading', section['id'])
        for text in section['columns'] if section['rows'] else ():
            look(text, 'columns', section['id'])
        for row in section['rows']:
            for at, cell in enumerate(row['cells']):
                word = note_pdf.too_wide(cell, len(row['cells']), at) \
                    if cell and look(cell, 'line', section['id'], row['id']) else ''
                if word:
                    found.append({'code': 'too_wide', 'part': 'line', 'section': section['id'], 'line': row['id'],
                                  'what': word})
        for line in section['lines']:
            look(line['text'], 'line', section['id'], line['id'])
    return found


def print_findings(note) -> list:
    """problems(note) as FIX reads a finding."""
    say = {'character': 'The printed page cannot show this character{}: {}. Write it in plain characters.',
           'too_wide': 'This word is too long for its column{}: {}. Use fewer columns or shorter words.'}
    return [{'line': one['line'] or one['section'] or notes.TITLE, 'section': one['section'], 'after': '',
             'kind': notes.CHANGED, 'said': [], 'do': '', 'fix': '',
             'note': say[one['code']].format(' of a column title' if one['part'] == 'columns' else '', one['what'])}
            for one in problems(note)]


def open_items(current, name, username, asks='') -> dict:
    """What still keeps the note from being signed, {} when nothing does: the header's fields, what cannot print, the
    findings with no answer, a check that was not made, the name to print, a passkey to set up first (``asks``, what a
    signature asks of the doctor: passkeys.asked)."""
    items = {'fields': [one for one in FIELDS if field_problem(one, current.fields[one])],
             'problems': problems(current.note), 'findings': [one['id'] for one in current.findings
                                                              if not one['answered']],
             'check': [] if current.checked == 'done' or current.compared else [current.checked or 'none'],
             'name': [name_problem(name, username)] if name_problem(name, username) else [],
             'empty': [] if current.note['sections'] else ['note'],
             'passkey': [asks] if asks == passkeys.SET_UP else []}
    return {part: found for part, found in items.items() if found}


# --- the note as it prints ------------------------------------------------------------------------------------------------

def shown(name, value) -> str:
    """A header field as it prints: a date as "14 Jan 2027"."""
    if name in DATES and not field_problem(name, value):
        day = date.fromisoformat(value)
        return f'{day.day} {MONTHS[day.month - 1]} {day.year}'
    return value


def header(fields) -> list:
    """The typed header ``fields`` as the page draws them, whether they can be changed or not."""
    return [{'name': name, 'label': LABELS[name], 'value': fields[name], 'shown': shown(name, fields[name])}
            for name in FIELDS]


def _printed(section) -> dict:
    """A section as it prints: its table, then its lines (agents.note.printed_lines)."""
    numbered, groups = notes.printed_lines(section)
    return {'title': section['title'], 'numbered': numbered, 'columns': section['columns'] if section['rows'] else [],
            'rows': [row['cells'] for row in section['rows']],
            'items': [' '.join(line['text'] for line in group) for group in groups]}


def composition(current, name, adds_to=None) -> dict:
    """What note_document.build prints (its contract): the lines above the note, then its sections. ``adds_to``: what an
    addendum's line says that was printed already (said_to_add_to; '' where it has none), else it is said now."""
    fields = current.fields
    if adds_to is None:
        adds_to = named(current.adds_to) if current.adds_to is not None else ''

    def line(key, label=None, text=None):
        return {'key': key, 'label': label or LABELS[key], 'text': shown(key, fields[key]) if text is None else text}

    def if_said(key):
        return [line(key)] if fields[key].strip() else []

    return {'title': current.note['title'], 'identity': [line('patient'), line('date_of_birth')],
            'header': [line('date_of_service'), *if_said('place_of_service'), line('clinician', CLINICIAN, name),
                       *if_said('referring_clinician'), *([line('addendum_to', ADDS_TO, adds_to)] if adds_to else [])],
            'sections': [_printed(section) for section in current.note['sections']]}


def print_name(membership):
    """The PrintName row in force for ``membership`` (the latest), or None."""
    return dm.PrintName.objects.filter(membership_id=membership.pk).order_by('-id').first() if membership else None


def practice_details(workspace_id):
    """The PracticeDetails row in force for the practice (the latest), or None: its name alone prints."""
    return dm.PracticeDetails.objects.filter(membership__workspace_id=workspace_id).order_by('-id').first()


def letterhead(workspace, details) -> dict:
    """What prints at the top of a document signed with ``details`` in force, as the page shows it."""
    return {'practice': workspace.name, 'lines': list(note_document.details_lines(details))}


# --- the review page ------------------------------------------------------------------------------------------------------

def _remark(current, beside):
    """How the page shows what an agent says beside the note (a finding's sentence, what was not said, who a voice is):
    naming no vendor or model, as nothing a customer reads does (studio.customer.shown) - except where the words the note
    was written from, or the doctor's own, typed or signed ``beside`` this note, hold such a name (a Dr. Claude Martin).
    The note, a finding's correction and the doctor's words are never changed."""
    own = '\n'.join((current.draft.transcript.text, current.asked, (current.changed or {}).get('asked', ''),
                     *current.fields.values(), *(notes.said(section, item) for section, item in notes.lines(current.note)
                                                 if item['by'] == notes.DOCTOR), *beside))
    return customer.shown if customer.shown(own) == own else str


def _heard(current, name, day) -> dict:
    """What was heard of a header's field, and that as it prints, where it is not what the field holds. What was said of a
    visit's date of service is never offered, since a day is often said without its year: where nobody typed one it is
    ``day``, the one the visit was recorded on ('' of a dictation), and says so."""
    typed, recorded = current.fields[name], bool(day and name == 'date_of_service')
    heard = day if recorded else current.heard.get(name, '')
    if heard == typed or recorded and typed:
        heard = ''
    return {'heard': heard, 'heard_shown': shown(name, heard), **({'heard_day': True} if recorded and heard else {})}


def _finding(current, one, remark, whole) -> dict:
    """A finding as the page draws it: its correction only while it can be made and changes the note. Of a visit
    (``whole``) one that was used keeps its words: by them the page tells a line that AI wrote from the doctor's own."""
    fits = not (one['answered'] or changes_given(current, {'op': 'finding', 'id': one['id'], 'as': 'used'})
                ) and notes.corrected(current.note, one) is not None
    return {**one, 'note': remark(one['note']), 'earlier': one.get('earlier') is True,
            **({} if fits else {'do': '', 'fix': one['fix'] if whole and one['answered'] == 'used' else '', 'after': ''})}


def review_payload(dictation) -> dict | None:
    """What the page draws of the note: None before one exists; of a signed one only its signature's id and its type."""
    if dictation.state == dm.Dictation.SIGNED:
        signature = dm.NoteSignature.objects.select_related('draft').get(dictation_id=dictation.pk)
        made = signature.draft.answer.get('type') or {'id': signature.draft.template_id}  # an earlier release's has none
        if dictation.adds_to_id:  # whatever a release before addenda wrote it as
            made = vars(library.ADDENDUM)
        return {'schema': REVIEW_SCHEMA, 'dictation': str(dictation.pk), 'signed': True, 'signature': str(signature.pk),
                'type': {**{key: made.get(key, '') for key in TYPE_KEYS}, 'coded': made.get('coded') is True}}
    draft = live_draft(dictation)
    if draft is None:
        return None
    current = read(dictation, draft)
    membership = house_models.Membership.objects.select_related('user').filter(
        user_id=dictation.author_id, workspace_id=dictation.workspace_id).first()
    row = print_name(membership)
    name = row.name if row is not None else ''
    asks = passkeys.asked(membership.user) if membership is not None else ''
    still = open_items(current, name, membership.user.get_username() if membership is not None else '', asks)
    kind, heard = draft.answer['type'] if current.adds_to is None else vars(current.kind), heard_type(dictation)
    auto = heard.get('type') == kind['id']  # heard in what was said, not chosen by the doctor
    remark = _remark(current, signed_beside(dictation))
    details, whole = practice_details(dictation.workspace_id), visit.is_visit(dictation)
    day = printzone.local(dictation.created_at, dictation.time_zone).date().isoformat() if whole else ''
    return {
        'schema': REVIEW_SCHEMA, 'dictation': str(dictation.pk), 'signed': False, 'draft': draft.pk,
        'revision': current.revision,
        'type': {**{key: kind[key] for key in TYPE_KEYS}, 'auto': auto, 'sure': not auto or heard.get('sure') is True},
        'print_name': name, 'clinician': CLINICIAN,
        'adds_to': None if current.adds_to is None else {'label': ADDS_TO, 'text': named(current.adds_to)},
        'fields': [{**one, 'required': one['name'] in REQUIRED, 'problem': field_problem(one['name'], one['value']),
                    **_heard(current, one['name'], day)} for one in header(current.fields)],
        'note': {**current.note, 'sections': [{**section, 'heading': note_document.capitals(section['title'])}
                                              for section in current.note['sections']]},
        'by_hand': draft.answer.get('by_hand') is True,
        **({'voices': {one: remark(said) for one, said in current.voices.items()}} if whole else {}),
        'not_said': [remark(one) for one in current.not_said], 'changed': current.changed, 'asked': current.asked,
        'check': {'state': current.checked, 'compared': current.compared, 'typed': current.typed,
                  'findings': [_finding(current, one, remark, whole) for one in current.findings]},
        'open': still, 'can_sign': not still, 'passkey': asks, 'letterhead': letterhead(dictation.workspace, details),
        'shown_sha256': '' if still else note_text.shown_digest(composition(current, name),
                                                                note_document.details_lines(details))}
