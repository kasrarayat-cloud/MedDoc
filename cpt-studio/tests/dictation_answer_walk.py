"""THE STRICT ANSWER WALK (lane B's B6j: the lead's D885 (5), after the owner's Fable answer D884: "applying every answer on
every card changes only what that card names" - exhaustive, no AI). Not a test module. Pure: dictation.note.checks'
evaluate, validate_op and decision_data, each act stored as the note route stores it (a JSON round trip) and replayed;
no database, no AI, nothing sent. Made-up words only.

THE PRESSES - every answer the page offers in a state, as the page would send it (the review payload's own words):
  DECISIONS (the walk branches on them, every order, states deduplicated by what the note is): each undecided entry's
  choices ('Put it back into <its place>: “...”' once per sentence offered, as the page draws it), each used-twice
  item's 'Keep it in ...', each not-found item's three answers;
  FREE ACTS (pressed and judged in EVERY state the decisions reach; in depth mode branched too): each line's and each
  cell's Edit and Delete (not a held one: the page then offers the holding entry's choices instead and sends nothing),
  each row's Delete the row, Type it in each empty cell, each table's Add a row, each flag's and gap's answers, and the
  [Edit] of each printed typed field. A line check's Keep the line / Remove it opens only on a check's result, which a
  pure walk never makes: none is offered here.

THE JUDGE - names come from the LABEL TEXT THE DOCTOR SEES (and an item's shown place: a used-twice item shows every place
its choices name; a sentence's mark names its sentence; a line's own button its line), mapped to places by THIS MODULE'S
OWN rendering of each place's name - '<section title>', '<title>, item N' (the number the note prints), '<title>, row R'
(the row's place among its table's drawn rows), '<title>, row R, <column title>', a quote “…words” (ellipsis: the one
sentence of its place that ENDS with those words) or “words” (the one that IS them) - never choice_labels, _used_places,
the review's 'holding' set or the product's answer_names:
  W1 every sentence, cell, item, fixed line, typed field, fact answer or gap answer that changes (kind, text or positions;
     positions alone count) is a place the pressed answer names - a finding's fixed line with its sentence, and (B6j
     step 4) a section's 'Not documented.' line with any place the press names in that section or adds to it: that line
     prints only while the section prints nothing else; a label naming a place that is not there, or a quote fitting no
     sentence or two, is LABEL_AMBIGUOUS;
  W2 a used entry's Leave it out leaves the entry's printed words in none of the places its label named;
  W3 no offered answer is refused - but by the hold rule (V1-D-20 point 4: 'held', 'held_row', whose sentence tells him
     to decide the holding words first), counted apart as HELD;
  W4 no DEAD state: an open must-act item with no answer that applies, nor a holding entry he can answer first;
  W5 (lane B's B6m, the lead's D896 Q1: "an item closes only by an act that names it") no must-act item a doctor answers
     - an entry, a not-found or used-twice item, a table check's row item, a line's, a flag, a gap, a typed field or
     (lane B's B6p) a set-aside entry's card whose labels fail -
     disappears after a press unless the press NAMES it: its own card's answer (an entry's Put it back or Leave it out,
     the item's own choices), or a line's Edit, Delete, Type it or Delete the row on a place its card names (its
     sentence, its sentences, its row, the row holding them; a field's [Edit] its field) - or its SUBJECT has left the
     note, read here from the state after the press: a table check row item's row prints nothing; a line's line - its id
     and exact text, D619 (2) - is not in the note; a used-twice item's words no longer print in two places (its span's positions, from each sentence's
     own positions - one still printed twice is another used-twice item's now); a gap's section prints something; a
     finding's flag's item prints nothing, or a flag asking where its fact's words print sees them all printed in its
     scope now; a line's 'could not be checked' once the latest check no longer covers the note as it stands (Sign then
     asks for a check again, D619). An entry and a not-found item have no such clause: only their own card or a
     line act on their own sentence closes them. Never another card's answer that changed a place they name (a used
     entry's Leave it out, a used-twice item's Keep it in, a Keep as your own): the walk counts that as 'W5'. The marks
     with no answer of their own (joined, unprintable, too wide, the note's own) are conditions of the printed text,
     judged by W1 through the place the press changed;
  truncation counted per case (the cap a caller states).
  GUARD (the lead's D885 (4)) every accepted press is judged by the note route's own guard too (checks.answer_guard: the
     places named read structurally, never from the label) - 'GUARD:<code>' when it would refuse it.
Ends (no decision left) are recorded by what their note body prints."""
from __future__ import annotations

import copy
import json
import re
from collections import Counter, namedtuple

from dictation import library
from dictation.note import checks, schema
from tests import dictation_round_cases as rc
from tests import dictation_table_patterns as patterns

TYPED = {'patient': 'Synthetic Walker', 'date_of_birth': '1970-01-01', 'date_of_service': '2027-01-14',
         'place_of_service': 'Synthetic Vein Center', 'insurance': 'commercial',
         'referring_clinician': 'Dr Referring Example'}
NAME, USERNAME, PRACTICE = 'Dr Signer Synthetic', 'dictator-walk', 'Synthetic practice'
WALK_TEXT = 'Typed by the walk.'
FIELD_VALUES = {'patient': 'Walker Typed', 'date_of_birth': '1970-02-03', 'date_of_service': '2027-01-15',
                'place_of_service': 'Typed Place', 'referring_clinician': 'Dr Typed'}
HOLD_CODES = ('held', 'held_row')
DECISION_KINDS = ('entry', 'used_twice', 'not_found', 'row', 'aside')  # 'row': the table check's items (lane B's B6k);
# 'aside': a set-aside entry's card whose labels fail (lane B's B6p, the lead's D912 P1)
# the decisions a walk BRANCHES on by default: a card's and a used-twice item's answers, which act on each other; a not-found
# item's answers change their own sentence only, so they are pressed and judged in every state as free acts are (branch
# on them too with ``branch=DECISION_KINDS``: the exhaustive proof run outside CI)
BRANCH = ('entry', 'used_twice')
Press = namedtuple('Press', 'op label names kind key entry problems')


def stored_answer(raw, template, others):
    """``raw`` as the review stores a draft's answer: strictly, with the template and the other templates' ids - an
    untagged table answer frozen as B6i's reader stored it (tests/dictation_table_support.frozen: note-answer@2)."""
    from tests import dictation_table_support as tables
    if tables.untagged(raw):
        return tables.frozen(raw, template, list(others))
    return schema.read_answer(json.dumps(raw), template=template, other_template_ids=list(others))


class Draft:
    """One note's draft through the pure checks as the note route drives them (every act validated on the state it
    changes, stored through a JSON round trip, replayed in order)."""

    def __init__(self, case, mode='text', seeded=None, raw=None, stored=None, records=()):
        library._loaded.clear()
        self.case = case
        # lane B's B6k: the dictation loop's own records (a table check's), first in the act log - the walk starts there
        self.records = [['edit', number, op] for number, op in enumerate(records, 1)]
        self.template = library.load(*case['template'])
        others = library.other_templates(self.template, [case['specialty']])
        self.others = {other.id: other.print_title or other.title for other in others}
        self.raw = patterns.raw_answer(case, self.template, mode, seeded) if raw is None and stored is None else raw
        self.stored = stored if stored is not None else stored_answer(self.raw, self.template, self.others)
        self.segments = [{'label': f'S{number}', 'text': text} for number, text in enumerate(case['texts'], start=1)]

    def evaluate(self, acts=()):
        acts = [tuple(act) for act in json.loads(json.dumps(list(acts)))]
        return checks.evaluate(self.template, copy.deepcopy(self.stored), self.segments, acts=acts, typed=dict(TYPED),
                               name_to_print=NAME, username=USERNAME, other_templates=dict(self.others),
                               practice_name=PRACTICE)

    def press(self, acts, op, evaluation=None):
        """The acts after ``op`` (checks.OpRefused when it is refused)."""
        evaluation = self.evaluate(acts) if evaluation is None else evaluation
        kind, made = checks.validate_op(evaluation, op)
        made = json.loads(json.dumps(made))
        if kind == 'edit':
            return list(acts) + [['edit', 1 + sum(act[0] == 'edit' for act in acts), made]]
        data = checks.decision_data(evaluation, made)
        return list(acts) + [['decision', 1 + sum(act[0] == 'decision' for act in acts), made['start'], made['end'],
                              made['choice'], data]]


# --- the places, as this module names them -------------------------------------------------------------------------

class Places:
    """Every place of one state by the name the page draws for it: {name: place}, a place a set of atoms - ('s', id) a
    sentence or cell, ('item', id) an item or row with everything in it, ('section', key) a section with everything in
    it, ('slot', item, column) a cell's slot in its row."""

    def __init__(self, evaluation):
        self.ev = evaluation
        self.names, self.sentences = {}, {}
        numbering = {block['item']: block['number'] for section in evaluation.composition['sections']
                     for block in section['blocks'] if block['item'] and block['number']}
        review = evaluation.review()
        rows = {}
        for line in review['lines']:
            if line['kind'] == 'row':
                rows.setdefault(line['section'], []).append(line['item'])
        for key in evaluation.template.section_keys:
            section = evaluation.template.section[key]
            title = section['title']
            self.names[title] = frozenset({('section', key)})
            columns = dict(section.get('columns') or ())
            for item in evaluation.sections[key]:
                for sentence in item.sentences:
                    self.sentences[sentence.id] = (key, item.id, sentence.column if item.row else '')
                if item.id in numbering:
                    self.names[f'{title}, item {numbering[item.id]}'] = frozenset({('item', item.id)})
                if item.row and item.id in rows.get(key, []):
                    number = rows[key].index(item.id) + 1
                    self.names[f'{title}, row {number}'] = frozenset({('item', item.id)})
                    for column, column_title in columns.items():
                        self.names[f'{title}, row {number}, {column_title}'] = frozenset({('slot', item.id, column)})
            # lane B's B6l (the lead's D893 P5, R13-VIEW-3): a row that prints nothing, by its place among its table's
            # rows that print nothing, in the note's order
            unprinted = [item for item in evaluation.sections[key] if item.row and item.id not in rows.get(key, [])]
            for number, item in enumerate(unprinted, 1):
                self.names[f'{title}, unprinted row {number}'] = frozenset({('item', item.id)})
                for column, column_title in columns.items():
                    self.names[f'{title}, unprinted row {number}, {column_title}'] = frozenset({('slot', item.id, column)})

    def texts_in(self, place):
        """[(sentence id, its printed text)] of the dictated or typed sentences a place holds, in the note's order."""
        out = []
        for key in self.ev.template.section_keys:
            for item in self.ev.sections[key]:
                for sentence in item.sentences:
                    spot = (key, item.id, sentence.column if item.row else '')
                    if covered(place, ('s', sentence.id), spot):
                        out.append((sentence.id, self.ev.sentence_text(sentence)))
        return out

    def read(self, text, context=''):
        """(atoms, problems) of the places a label or a detail names; a quote is read among the sentences of its place
        that print ``context`` - the words its card or item is about, as the doctor reads it beside them."""
        atoms, problems, taken = set(), [], []
        for match in re.finditer(r'(?:(\d+) of (\d+): )?[^“]*?“(…?)([^”]*)”(?: \(([^)]*)\))?', text):
            order, ellipsis, quoted, where = match.group(1), match.group(3), match.group(4), match.group(5)
            if where is None:  # '<k> of <n>: <verb> <where>: “<the sentence>”'
                head = text[match.start():match.start(4)]
                where = next((name for name in sorted(self.names, key=len, reverse=True)
                              if f' {name}: “' in head or head.endswith(f'{name}: “')), None)
            place = self.names.get(where)
            if place is None:
                problems.append(('no_place', where))
                continue
            words = quoted.split()
            about = [checks.word_key(token) for token in context.split()]
            fits = [sid for sid, printed in self.texts_in(place)
                    if (printed.split()[-len(words):] == words if ellipsis else printed.split() == words) and words
                    and holds([checks.word_key(token) for token in printed.split()], about)]
            if order is not None and len(fits) == int(match.group(2)):
                fits = [fits[int(order) - 1]]
            if len(fits) != 1:
                problems.append(('quote_fits', len(fits), quoted))
            atoms.update(('s', sid) for sid in fits)
            taken.append((match.start(), match.end()))
        rest = ''.join(char if not any(start <= at < end for start, end in taken) else ' ' for at, char in enumerate(text))
        for name in sorted(self.names, key=len, reverse=True):
            for found in re.finditer(re.escape(name) + r'(?![\w])', rest):
                atoms.update(self.names[name])
                rest = rest[:found.start()] + ' ' * len(name) + rest[found.end():]
        return atoms, problems


def holds(keys, about) -> bool:
    """Whether ``about`` (word keys) is a run of ``keys`` (none asked: every sentence)."""
    return not about or any(keys[at:at + len(about)] == about for at in range(len(keys) - len(about) + 1))


def covered(names, atom, spot) -> bool:
    """Whether ``names`` holds ``atom`` - its own atom, its item's, its section's, or its cell slot's."""
    key, item, column = spot
    return (atom in names or ('section', key) in names or (item and ('item', item) in names)
            or (column and ('slot', item, column) in names))


# --- what changed -----------------------------------------------------------------------------------------------------

def snapshot(evaluation):
    """Every place of a state that an answer can change, each with where it stands: {atom: (value, (section, item,
    column))}."""
    out = {}
    for key in evaluation.template.section_keys:
        for item in evaluation.sections[key]:
            out[('item', item.id)] = (len(item.sentences) > -1, (key, item.id, ''))
            for sentence in item.sentences:
                out[('s', sentence.id)] = ((sentence.kind, evaluation.sentence_text(sentence),
                                            tuple(sorted(sentence.positions))),
                                           (key, item.id, sentence.column if item.row else ''))
    for line in evaluation.fixed_lines:
        out[('line', line['id'])] = ((line['text'],), (line['section'], line['item'], ''))
    for name, value in evaluation.typed.items():
        out[('field', name)] = (value, ('', '', ''))
    for (fact, item), (_act, answer) in evaluation.doctor_answers.items():
        section = (evaluation.template.fact.get(fact) or {}).get('section', '')
        out[('fact', fact, item)] = (answer, (section, item, ''))
    for key, (_act, answer) in evaluation.gap_answers.items():
        out[('gap', key)] = (answer, (key, '', ''))
    return out


def changed(before, after):
    """{atom: spot} of every place whose value changed, appeared or vanished."""
    out = {}
    for atom in set(before) | set(after):
        if before.get(atom, (None,))[0] != after.get(atom, (None,))[0]:
            out[atom] = (after.get(atom) or before.get(atom))[1]
    return out


# --- the presses ------------------------------------------------------------------------------------------------------

def offers(evaluation, edits=0):
    """Every press the page offers in ``evaluation``'s state (see the module): [Press]. ``edits``: the acts' edit count
    (a typed answer's own new sentence or item takes the next edit's id)."""
    places = Places(evaluation)
    review = evaluation.review()
    out = []
    if not review.get('readable', True):
        return out
    nxt = edits + 1
    for entry in review['not_in_note'] + review['used_and_set_aside']:
        if entry['decided'] or not entry['choices'] or entry.get('within'):
            continue
        for choice in entry['choices']:
            op = {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': choice['choice']}
            if choice['choice'] == checks.PUT_BACK and entry['offers']:
                for offer in entry['offers']:
                    where = ', '.join(part for part in (offer['section_title'], f"item {offer['item_number']}"
                                      if isinstance(offer['item_number'], int) and offer['item_number'] > 0 else '')
                                      if part)
                    label = f"{choice['label']} into {where}: “{offer['text']}”"
                    atoms, problems = places.read(label)  # an offer quotes its sentence whole
                    out.append(Press(dict(op, sentence=offer['sentence']), label, frozenset(atoms), 'entry',
                                     entry['id'], entry, problems))
            else:
                atoms, problems = places.read(choice['label'], entry['words'])
                out.append(Press(op, choice['label'], frozenset(atoms), 'entry', entry['id'], entry, problems))
    for item in review['items']:
        kind = item['kind']
        if kind == 'used_twice':
            shown, problems = set(), []
            about = item['label'][len('Used twice: '):] if item['label'].startswith('Used twice: ') else ''
            for choice in item['choices']:
                atoms, more = places.read(choice['label'], about)
                shown |= atoms
                problems += more
            for choice in item['choices']:
                out.append(Press(dict(choice['op']), choice['label'], frozenset(shown), 'used_twice', item['id'], None,
                                 problems))
        elif kind in ('not_found', 'joined', 'unprintable', 'too_wide'):
            atoms, problems = places.read(item['label'] + ' ' + item['detail'])
            atoms = frozenset(atoms | {('s', item['sentence'])})  # a sentence's mark names its sentence
            for choice in item['choices']:
                op = dict(choice['op'])
                if choice['text']:
                    op[choice['text']] = WALK_TEXT
                out.append(Press(op, choice['label'], atoms, 'not_found' if kind == 'not_found' else 'mark',
                                 item['id'], None, problems))
        elif kind == 'row':
            # lane B's B6k: a table check's row item - its Keep the row and Delete the row name the row its label names
            atoms, problems = places.read(item['label'])
            for choice in item['choices']:
                out.append(Press(dict(choice['op']), choice['label'], frozenset(atoms), 'row', item['id'], None,
                                 problems))
        elif kind == 'flag':
            fact = item['id'].split(':')[1]
            slot = item['id'].split(':', 2)[2]
            names = {('fact', fact, slot), ('line', f'fact:{fact}:{slot}'), ('new', nxt)}
            for choice in item['choices']:
                op = dict(choice['op'])
                if choice['text']:
                    op[choice['text']] = WALK_TEXT
                out.append(Press(op, choice['label'], frozenset(names), 'flag', item['id'], None, []))
        elif kind == 'gap':
            section = item['id'].split(':', 1)[1]
            names = {('gap', section), ('line', f'gap:{section}'), ('new', nxt)}
            for choice in item['choices']:
                op = dict(choice['op'])
                if choice['text']:
                    op[choice['text']] = WALK_TEXT
                out.append(Press(op, choice['label'], frozenset(names), 'gap', item['id'], None, []))
        elif kind == 'aside':
            # lane B's B6p (the lead's D912 P1): a set-aside entry's card whose labels fail - its one answer names no place
            # of the note (it changes none) and closes its own card alone
            for choice in item['choices']:
                out.append(Press(dict(choice['op']), choice['label'], frozenset(), 'aside', item['id'], None, []))
    held = {sentence for sentence, holders in evaluation.holds.items() if holders}
    for line in review['lines']:
        if line['kind'] in ('identity', 'header') and line.get('field') in FIELD_VALUES:
            out.append(Press({'op': 'field', 'field': line['field'], 'value': FIELD_VALUES[line['field']]},
                             f"Edit ({line['field']})", frozenset({('field', line['field'])}), 'field', line['field'],
                             None, []))
        sentences = [sentence for sentence in line.get('sentences') or []]
        for cell in line.get('cells') or []:
            sentences += cell.get('sentences') or []
            if line['kind'] == 'row' and not cell['text']:
                out.append(Press({'op': checks.TYPE_CELL, 'item': line['item'], 'column': cell['column'],
                                  'text': WALK_TEXT}, 'Type it', frozenset({('slot', line['item'], cell['column'])}),
                                 'free', line['item'], None, []))
        for sentence in sentences:
            if sentence['id'] in held:
                continue  # the page offers the holding entry's choices, and sends nothing
            spot = places.sentences.get(sentence['id'], ('', '', ''))
            names = frozenset({('s', sentence['id'])} | ({('slot', spot[1], spot[2])} if spot[2] else set()))
            out.append(Press({'op': 'edit', 'sentence': sentence['id'], 'text': WALK_TEXT}, 'Edit', names, 'free',
                             sentence['id'], None, []))
            out.append(Press({'op': 'delete', 'sentence': sentence['id']}, 'Delete', names, 'free', sentence['id'],
                             None, []))
        if line['kind'] == 'row':
            out.append(Press({'op': 'delete_item', 'item': line['item']}, 'Delete the row',
                             frozenset({('item', line['item'])}), 'free', line['item'], None, []))
    for section in evaluation.template.sections:
        if section['shape'] == checks.TABLE:
            first = section['columns'][0][0]
            out.append(Press({'op': checks.ADD_ROW, 'section': section['key'], 'cells': [{'column': first,
                                                                                         'text': WALK_TEXT}]},
                             'Add a row', frozenset({('new', nxt)}), 'free', section['key'], None, []))
    return out


def state_key(evaluation) -> str:
    return json.dumps(sorted((repr(atom), repr(value)) for atom, (value, _spot) in snapshot(evaluation).items())
                      + sorted((str(entry.key), repr(entry.decision and entry.decision[1])) for entry in evaluation.entries)
                      + sorted(item['id'] for item in evaluation.open))


def body(evaluation):
    return [line.text for line in evaluation.shown_lines if line.kind not in ('identity', 'title', 'header')]


def op_sections(op, before, before_snap) -> set:
    """The sections an op adds to by its own fields: a fact's answer its fact's section, a gap's answer and Add a row
    theirs, Type it its row's."""
    kind = op.get('op')
    if kind == 'fact':
        return {(before.template.fact.get(op.get('fact')) or {}).get('section', '')}
    if kind in ('gap', checks.ADD_ROW):
        return {op.get('section')}
    if kind == checks.TYPE_CELL and ('item', op.get('item')) in before_snap:
        return {before_snap[('item', op['item'])][1][0]}
    return set()


def judge(press, before, after, before_snap, after_snap, edit_id, lenient=False):
    """W1 and W2 for one press: [(code, detail)]. ``lenient``: the judge the strict one replaces, for its positive control -
    an entry's answer naming no place may change any sentence printing its words (B6c's 'holding' reading)."""
    out = []
    names = set(press.names)
    if lenient and press.kind == 'entry' and not names:
        words = set(press.entry.get('used_positions') or ())
        names |= {('s', sentence.id) for sentence in before.dictated() if words & sentence.positions}
    # the items whose sentences the press names: a finding's fixed line prints with its item, so it is theirs too
    items = {before_snap[atom][1][1] for atom in names if atom[0] == 's' and atom in before_snap}
    # the sections the press names a place in or adds to: a section's 'Not documented.' line prints only while the section
    # prints nothing else, so it is theirs too (the lead's D885 (4) guard reads the same rule: checks.answer_guard)
    sections = {before_snap[atom][1][0] for atom in names if atom in before_snap} | op_sections(press.op, before,
                                                                                              before_snap)
    made = (f'n{edit_id}', f't{edit_id}')  # what a typed answer, Type it or Add a row makes takes the act's own id
    for atom, spot in changed(before_snap, after_snap).items():
        if covered(names, atom, spot):
            continue
        if ('new', edit_id) in names and atom[0] in ('s', 'item') and atom not in before_snap \
                and str(atom[1]).split('.')[0] in made:
            continue
        if atom[0] == 'line' and spot[1] in items:
            continue
        if atom[0] == 'line' and atom[1] == f'gap:{spot[0]}' and spot[0] in sections:
            continue
        out.append(('W1', (press.label, press.op.get('op'), atom)))
    choice = str(press.op.get('choice', ''))
    if press.kind == 'entry' and (choice == checks.LEAVE_OUT or choice.startswith('leave_out_of:')) \
            and press.entry.get('used_positions'):  # any Leave it out of a used entry, a per-place one included
        words = set(press.entry['used_positions'])
        for sentence in after.dictated():
            spot = after_snap.get(('s', sentence.id), (None, ('', '', '')))[1]
            if covered(names, ('s', sentence.id), spot) and words & sentence.positions:
                out.append(('W2', (press.label, sentence.id)))
    if press.problems:
        out.append(('LABEL_AMBIGUOUS', (press.label, press.problems)))
    return out


W5_KINDS = ('entry', 'not_found', 'used_twice', 'row', 'line', 'flag', 'gap', 'typed_field', 'aside')


def names_item(press, before, item) -> bool:
    """W5: whether ``press`` names the open item ``item`` of ``before``: its own card's answer, or a line act on a place
    its own card names (its sentence or sentences, its row or the row holding them; a typed field's [Edit] its field)."""
    if press.kind == 'entry':
        return item['id'] == f'entry:{press.key}'
    if press.kind != 'free':
        return press.key == item['id']
    op, kind = press.op, press.op.get('op')
    sentences = set(item.get('sentences') or ()) | ({item['sentence']} if item.get('sentence') else set())
    sentences |= {dispute['sentence'] for dispute in item.get('disputes') or ()}  # a table check row item's disputed cells
    rows = {item['row']} if item.get('row') else set()
    rows |= {found[0].id for found in (before.find_sentence(each) for each in sentences) if found is not None}
    if kind in ('edit', 'delete'):
        return op.get('sentence') in sentences
    if kind == 'delete_item':
        return op.get('item') in rows
    if kind == checks.TYPE_CELL:
        found = before.find_item(op.get('item'))
        return found is not None and any(each.id in sentences for each in found[2].sentences
                                         if each.column == op.get('column'))
    if kind == 'field':
        return item['id'] == f"field:{op.get('field')}"
    return False


def subject_gone(item, before, after, after_snap) -> bool:
    """W5: whether ``item``'s subject has left the note in ``after`` (see the module), read from that state's own
    printing: rows, lines, each sentence's positions and text."""
    kind = item['kind']
    if kind == 'row':
        return item.get('row') not in {line['item'] for line in after.review()['lines'] if line['kind'] == 'row'}
    if kind == 'line':  # D619 (2): a finding belongs to the line, its id and exact text
        if after_snap.get(('line', item.get('line')), ((None,),))[0] != (item.get('text'),):
            return True
        # D619 (1): a check's 'could not be checked' stands only while that check covers the note as it stands - once it
        # does not, Sign asks for a check again (the line check 'needed'), which judges the line again
        return item.get('verdict') == checks.UNCHECKED and after.line_check.get('state') != 'done'
    if kind == 'used_twice':
        holders = {}
        for sentence in after.dictated():
            for position in sentence.positions:
                holders[position] = holders.get(position, 0) + 1
        twice = [position for position in range(item['start'], item['end']) if holders.get(position, 0) > 1]
        covered = {position for each in after.open if each['kind'] == 'used_twice'
                   for position in range(each['start'], each['end'])}
        return all(position in covered for position in twice)
    if kind == 'gap':
        section = item['section']
        return any(atom[0] == 's' and spot[0] == section and value[1] for atom, (value, spot) in after_snap.items()) or any(
            atom[0] == 'line' and spot[0] == section and atom[1] != f'gap:{section}' for atom, (_v, spot) in after_snap.items())
    if kind == 'flag' and item.get('item') and not any(atom[0] == 's' and spot[1] == item['item'] and value[1]
                                                        for atom, (value, spot) in after_snap.items()):
        return True  # a finding's question, its finding no longer printed
    if kind == 'flag' and item.get('reason') in ('fact_not_in_note', 'found_elsewhere'):
        # the question where its fact's dictated words print: each of them now printed by a sentence of its scope (its
        # item, or its section for a note's fact), read from each sentence's own positions
        before_slot = next((slot for slot in before.slots if slot['slot'] == (item['fact'], item['item'])), None)
        words = set().union(*(set(run) for answer in (before_slot or {}).get('answers', ()) for run in answer['runs'] if run))
        fact = after.template.fact.get(item['fact']) or {}
        scope = [sentence for key in after.template.section_keys for each in after.sections[key]
                 if (each.id == item['item'] if item['item'] else key == fact.get('section'))
                 for sentence in each.sentences if sentence.kind == checks.DICTATED]
        return bool(words) and all(any(position in sentence.positions for sentence in scope) for position in words)
    return False


def closes(press, before, after, after_snap) -> list:
    """W5 for one press: [('W5', detail)] - each must-act item of W5_KINDS open before it and gone after it that it
    does not name and whose subject is still in the note."""
    out = []
    still = {item['id'] for item in after.open}
    for item in before.open:
        if item['id'] in still or item['kind'] not in W5_KINDS:
            continue
        if names_item(press, before, item) or subject_gone(item, before, after, after_snap):
            continue
        out.append(('W5', (press.label, press.op.get('op') or press.op.get('choice'), item['id'])))
    return out


def guard_of(before, after, acts) -> str:
    """checks.answer_guard of the last act of ``acts`` (as the note route stores it) made on ``before``: '' when it
    passes; 'ABSENT' on a code without the guard (before the lead's D885 (4))."""
    guard = getattr(checks, 'answer_guard', None)
    if guard is None:
        return 'ABSENT'
    last = acts[-1]
    if last[0] == 'edit':
        return guard(before, after, 'edit', last[2])
    return guard(before, after, 'decision', {'start': last[2], 'end': last[3], 'choice': last[4], **last[5]})


def walk(draft, *, cap=20000, depth=None, free=True, lenient=False, branch=BRANCH):
    """The walk over ``draft`` (see the module): every decision in every order, deduplicated by state, each free act
    pressed in every state reached (``free``); with ``depth``, every sequence of up to ``depth`` presses of ANY answer
    instead. ``cap`` states at most (truncation counted). Returns {tally, examples, ends: Counter of end bodies}."""
    tally, examples, ends = Counter(), {}, Counter()
    first = draft.evaluate(draft.records)
    if not first.readable:
        tally['DRAFT_UNREADABLE'] += 1
        examples['DRAFT_UNREADABLE'] = first.reason
        return {'tally': tally, 'examples': examples, 'ends': ends}
    seen = {state_key(first)}
    stack = [(list(draft.records), first, 0)]
    while stack:
        acts, evaluation, level = stack.pop()
        tally['states'] += 1
        snap = snapshot(evaluation)
        edits = sum(act[0] == 'edit' for act in acts)
        presses = offers(evaluation, edits)
        decisions = [press for press in presses if press.kind in DECISION_KINDS]
        if not [press for press in decisions if press.kind in branch]:
            ends[json.dumps(body(evaluation))] += 1
            tally['ends'] += 1
        applied, refused_codes, item_ok = 0, Counter(), Counter()
        for press in presses:
            expands = (depth is not None and level < depth) or (depth is None and press.kind in branch)
            if not expands and not (free and depth is None):
                continue
            try:
                after_acts = draft.press(acts, press.op, evaluation)
            except checks.OpRefused as refused:
                code = 'HELD' if refused.code in HOLD_CODES else f'W3:{refused.code}'
                tally[code] += 1
                refused_codes[(press.kind, press.key)] += 1
                examples.setdefault(code, (len(acts), press.label, press.op))
                continue
            item_ok[(press.kind, press.key)] += 1
            applied += press.kind in DECISION_KINDS
            tally['presses'] += 1
            after = draft.evaluate(after_acts)
            if not after.readable:
                tally['UNREAD'] += 1
                examples.setdefault('UNREAD', (len(acts), press.label, after.reason))
                continue
            after_snap = snapshot(after)
            for code, detail in judge(press, evaluation, after, snap, after_snap, edits + 1, lenient):
                tally[code] += 1
                examples.setdefault(code, (len(acts), detail))
            # lane B's B6m (the lead's D896 Q1): no item disappears unless the press names it, or its subject left the note
            for code, detail in closes(press, evaluation, after, after_snap):
                tally[code] += 1
                examples.setdefault(code, (len(acts), detail))
            # the lead's D885 (4): the note route's answer guard judges the same press - a second, structured reading of
            # what it names (checks.answer_names) that must refuse no offered answer; counted 'GUARD:<code>'
            guarded = guard_of(evaluation, after, after_acts)
            if guarded:
                tally[f'GUARD:{guarded}'] += 1
                examples.setdefault(f'GUARD:{guarded}', (len(acts), press.label, press.op))
            if not expands:
                continue
            key = state_key(after)
            if key in seen:
                continue
            if len(seen) >= cap:
                tally['TRUNCATED'] += 1
                continue
            seen.add(key)
            stack.append((after_acts, after, level + 1))
        # W4: an open decision item none of whose answers applies, while no other decision applies either
        if decisions and not applied:
            tally['DEAD'] += 1
            examples.setdefault('DEAD', (len(acts), [press.label for press in decisions]))
        for item in evaluation.open:
            if item['kind'] in ('not_found', 'used_twice', 'row', 'aside') and not any(press.key == item['id']
                                                                                       for press in decisions):
                tally['DEAD_ITEM'] += 1
                examples.setdefault('DEAD_ITEM', (len(acts), item['id']))
    return {'tally': tally, 'examples': examples, 'ends': ends}
