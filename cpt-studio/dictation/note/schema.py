"""The note writer's answer schema and its strict reading (lane N; BUILD-PLAN 2.2; SPEC 3.6 "The answer schema" as
revision 5 cuts it: no `wording`, `group`, `group_sources` or `turned_off_section`; V1-D-2, V1-D-8, V1-D-21).

- answer_schema(template, other_template_ids): the JSON schema lane T's request sends as output_config.format. It is
  built from the template's own keys and ids only (QuillMD ids, lower case), never from a transcript, a typed field or a
  setting; `better_template`'s enum holds "" and the OTHER enabled template ids only, so strict decoding cannot name the
  chosen template (V1-D-21). Every property is required and there is no union (SPEC 3.6: 0 optional, 0 unions).
- read_answer(raw, *, template=None, other_template_ids=None): N1, the writer's raw text read strictly - no repeated key,
  no NaN or Infinity, no text the database cannot store (NUL, a lone surrogate), exactly the schema's shape - into the
  stored answer (`note-answer@1`): every item and sentence given a stable id ("i1", "s1", ...), every set-aside entry
  an id ("a1", ...), each fact keeping the writer's `item_number`; with ``template`` given, the template's section and
  fact keys are checked too and each finding fact is re-keyed to its item's stable id (SPEC 3.6: "a deleted or moved
  item never hands its answers to its neighbour"). Anything else raises AnswerUnreadable, whose reason is a fixed code
  and never the answer's text; lane T's stage records the draft as unreadable and the page offers Try again or Discard
  (V1-D-9).
- answer_sha256(stored): the sha256 of the stored answer's canonical JSON (NoteDraft.answer_sha256).
- table_sections(template), column_keys(section): a template's table sections (format @4), and a table's column keys -
  the one reading of which sections are tables, for the schema, the reader and the writer's text (prompt).

A table template's answer (BUILD-PLAN 3.3-3.4; D777 below): the schema gains `tables`, an object keyed by the template's
table sections, every one required, each `{rows: [{cells: [{column, text, sources}]}]}` - a row of at least one cell,
a cell of at least one source, its column an enum of its OWN table's column keys, so the schema binds each column to its
table with no union. `sections` still names every section: a table section's own sentences, said there and no row's
values, are its items there (BP-6). read_answer reads that five-key answer and stores it as `note-answer@2`: each table's
rows become items of its section, `{id, row: true, sentences}`, placed before that section's sentence items (`row:
false`), each cell a sentence `{id, text, sources, column}`, every other sentence `column: ''`; a table with rows and no
entry in `sections` gets one, after the answer's own entries, in the order of `tables`; a table with no row adds none.
Ids are given in that stored order, as for every answer, so a row and a cell are acted on by id as an item and a
sentence are. The layout reads the answer alone: the template only checks it (the first send's answer is stored as read
without it, stage.py step 10). With the template, `tables` is required exactly when the template has a table section,
holds exactly its table keys, and each cell's column is one of its own table's. A four-key answer is read and stored as
`note-answer@1`, byte for byte as before.

**Tags: the lead's D885 (1), lane B's B6j** (after the owner's Fable answer D884). A table template's transcript is sent
labelled, word by word (dictation.note.request.labelled_document), and its answer schema asks every source - of a
sentence, a cell, a fact or a kept copy - and every set-aside entry for `tags`: the label of each word its `words` quote,
in order (dictation.note.prompt.LABEL_RULES). Its `required` orders put the citation first in both orders a writer writes
keys in - alphabetical, or the `required` order (of 86 recorded first sends, 67 alphabetical and 19 in `required`
order, none mixed): a source {segment, tags, words}, a set-aside entry {segment, tags, words, why, kept_as}, a cell
{column, sources, text}, a sentence {sources, text}. read_answer reads an answer holding `tables` as such a LABELLED
answer - every source exactly {segment, tags, words}, every set-aside entry exactly {segment, tags, words, why, kept_as},
tags a list of strings - and stores it as `note-answer@3`, with its tags as written (nothing reads a transcript here:
the checks judge the tags); an untagged one is refused by the fixed reasons ('sources', 'set_aside', 'facts'). An answer
without `tables`, and every other template's schema, stay exactly as they were. table_answer(stored) is the ONE reading of
whether a stored answer is a table template's (note-answer@2, stored before B6j and still read, or @3), and
labelled_answer(stored) of whether it carries tags (@3).

Enums are compared case-insensitively (SPEC 3.6) and stored in lower case; a table key is a property name, read as
written. Nothing here reads what a word means.

**Bold value marks: the lead's D958 (release 4.5; Fable's option (d) of FOLLOWUP-1 and its interim side emphasis).** A
table template's schema gives every cell one more required property, `value` - {first, last}: the labels of the first and
last words of the one run of that cell that states its finding (the number with its unit, or the 'no' with what it
denies, with any word that changes or limits it), both "" for none - and every row one more, `opener` - {first, last}
of the words that name what the next rows share, said on their own (a leg), that open its first cell, both "" for none.
Each sorts after the cell's citation and the row's cells (`value` after `sources`, `opener` after `cells`), so the
citation still comes first in both orders a writer writes keys in; no name is `mark` (the review's must-act marks).
Every property stays required (SPEC 3.6: no optional property, no union), yet the READER TOLERATES THEIR ABSENCE: the
D734 write-again is read with no format forcing them, and a cell or row without one stores no mark; anything other than
two non-empty strings stores no mark either, and never makes the answer unreadable. A mark given is stored on its cell as
`value_run` ([first, last]) and on its row item as `opener_run`, only when given, so an answer without marks stores
byte for byte as before; the stored name stays note-answer@3 - release 4.4 reads a stored sentence and item by their
named fields alone and prints a marked draft plain (D958's own rule for a missing mark), while a new name would leave
such a draft unreadable after a switch-back and would have to be taught to table_answer and labelled_answer. Nothing
here judges a mark: dictation.note.checks.Evaluation.cell_strong does, on the draft. No other template's schema moves.

**Table sections: the lead's D777 (BUILD-PLAN BP-2 and BP-8, accepted).** DS-D-17 is superseded for templates of the
format `dictation-template@4` only, because a cell is a sentence: a table cell is answered as a sentence is, with its
sources (at least one), and stored as one - inside its row, which is an item - so everything that holds a sentence
holds a cell. Only a template with a table section is answered with one more property, `tables`, keyed by its table
sections, each table's column an enum of its own columns (no union, every property required); every other template's
schema, and the reading and the stored form of its writer's answer, stay byte for byte as they were.
"""
import hashlib
import json
import re
from collections.abc import Mapping

from ..library import TABLE

STORED_SCHEMA = 'note-answer@1'
# A table answer's stored form (D777; BUILD-PLAN 3.4): each row an item of its section, each cell a sentence
STORED_SCHEMA_TABLES = 'note-answer@2'
# lane B's B6j (the lead's D885 (1)): a table answer whose every source and set-aside entry carries the writer's tags
STORED_SCHEMA_LABELLED = 'note-answer@3'
TAGS = 'tags'
ANSWER_KEYS = ('template_fit', 'sections', 'facts', 'set_aside')
TABLES = 'tables'  # the fifth key: a table template's answer only
# the lead's D958 (release 4.5): a cell's and a row's mark in the writer's answer ({first, last}: two labels, "" for none),
# and the keys a given mark is stored under - on the cell (a stored sentence) and on the row item
VALUE, OPENER, MARK_KEYS = 'value', 'opener', ('first', 'last')
VALUE_RUN, OPENER_RUN = 'value_run', 'opener_run'
NOT_A_CELL = ''  # the `column` of a stored note-answer@2 sentence that is no table's cell
STATUS = ('dictated', 'partly', 'not_dictated', 'not_applicable')
# SPEC 3.6's reasons less `turned_off_section` (revision 5: no setting turns a section off in v1)
WHY = ('filler', 'spoken_command', 'self_correction', 'repetition', 'not_for_the_note', 'identifier', 'other')
REMOVED_FIELDS = ('wording', 'group', 'group_sources', 'turned_off_section')
# PostgreSQL text cannot hold NUL, and a lone surrogate cannot be encoded at all (as studio.api.UNSTORABLE)
UNSTORABLE = re.compile('[\x00\ud800-\udfff]')


class AnswerUnreadable(ValueError):
    """N1: the writer's answer cannot be read as the schema's shape. ``reason`` is a fixed code (never answer text)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def field(record, name, default=None):
    """``name`` of a template record, whether lane T's loader gives a mapping or an object with attributes."""
    if isinstance(record, Mapping):
        return record.get(name, default)
    return getattr(record, name, default)


def _keys(entries) -> list:
    return [field(entry, 'key') for entry in (entries or ())]


def table_answer(stored) -> bool:
    """Whether a stored answer - or its `schema` name - is a table template's (note-answer@2 or @3): the ONE reading of it
    (lane B's B6j: every place that once compared the name with note-answer@2 reads it here)."""
    name = stored.get('schema', STORED_SCHEMA) if isinstance(stored, Mapping) else stored
    return name in (STORED_SCHEMA_TABLES, STORED_SCHEMA_LABELLED)


def labelled_answer(stored) -> bool:
    """Whether a stored answer - or its `schema` name - carries the writer's tags (note-answer@3, lane B's B6j)."""
    name = stored.get('schema', STORED_SCHEMA) if isinstance(stored, Mapping) else stored
    return name == STORED_SCHEMA_LABELLED


def table_sections(template) -> list:
    """The template's table sections (shape `table`, format @4: dictation.library), in print order, as its record or
    mapping gives them: the one reading of which sections are tables."""
    return [section for section in (field(template, 'sections') or ()) if field(section, 'shape') == TABLE]


def column_keys(section) -> list:
    """The keys of a table section's columns, in order."""
    return _keys(field(section, 'table_columns'))


def answer_schema(template, other_template_ids) -> dict:
    """The answer schema for ``template`` (lane T's record) with ``other_template_ids`` (the other enabled template
    ids; the chosen one is left out even if passed, so the enum can never name it)."""
    chosen = field(template, 'id')
    others = []
    for template_id in other_template_ids or ():
        if isinstance(template_id, str) and template_id and template_id != chosen and template_id not in others:
            others.append(template_id)
    section_keys = _keys(field(template, 'sections'))
    fact_keys = _keys(field(template, 'facts'))
    if not section_keys:
        raise ValueError('A template needs at least one section to build an answer schema.')
    source_ref = {'$ref': '#/$defs/source'}
    sentence = {'type': 'object', 'additionalProperties': False, 'required': ['text', 'sources'],
                'properties': {'text': {'type': 'string'},
                               'sources': {'type': 'array', 'minItems': 1, 'items': source_ref}}}
    item = {'type': 'object', 'additionalProperties': False, 'required': ['sentences'],
            'properties': {'sentences': {'type': 'array', 'items': sentence}}}
    built = {
        'type': 'object', 'additionalProperties': False,
        'required': list(ANSWER_KEYS),
        '$defs': {'source': {'type': 'object', 'additionalProperties': False, 'required': ['segment', 'words'],
                             'properties': {'segment': {'type': 'string'}, 'words': {'type': 'string'}}}},
        'properties': {
            'template_fit': {
                'type': 'object', 'additionalProperties': False, 'required': ['fits', 'better_template', 'why'],
                'properties': {'fits': {'type': 'boolean'},
                               'better_template': {'type': 'string', 'enum': [''] + others},
                               'why': {'type': 'string'}}},
            'sections': {
                'type': 'array',
                'items': {'type': 'object', 'additionalProperties': False, 'required': ['section', 'items'],
                          'properties': {'section': {'type': 'string', 'enum': section_keys},
                                         'items': {'type': 'array', 'items': item}}}},
            'facts': {
                'type': 'array',
                'items': {'type': 'object', 'additionalProperties': False,
                          'required': ['fact', 'item', 'status', 'sources', 'missing'],
                          'properties': {'fact': {'type': 'string', 'enum': fact_keys},
                                         'item': {'type': 'integer'},
                                         'status': {'type': 'string', 'enum': list(STATUS)},
                                         'sources': {'type': 'array', 'items': source_ref},
                                         'missing': {'type': 'string'}}}},
            'set_aside': {
                'type': 'array',
                'items': {'type': 'object', 'additionalProperties': False,
                          'required': ['segment', 'words', 'why', 'kept_as'],
                          'properties': {'segment': {'type': 'string'}, 'words': {'type': 'string'},
                                         'why': {'type': 'string', 'enum': list(WHY)},
                                         'kept_as': {'type': 'array', 'items': source_ref}}}},
        },
    }
    tables = table_sections(template)
    if tables:  # a table template only: every other template's schema is the one above, byte for byte
        # lane B's B6j (the lead's D885 (1)): every source and set-aside entry cites its words' labels, the citation first
        tags = {'type': 'array', 'items': {'type': 'string'}}
        built['$defs']['source'] = {'type': 'object', 'additionalProperties': False, 'required': ['segment', TAGS, 'words'],
                                    'properties': {'segment': {'type': 'string'}, TAGS: tags, 'words': {'type': 'string'}}}
        sentence.update(required=['sources', 'text'],
                        properties={'sources': sentence['properties']['sources'], 'text': sentence['properties']['text']})
        entry = built['properties']['set_aside']['items']
        entry.update(required=['segment', TAGS, 'words', 'why', 'kept_as'],
                     properties={'segment': entry['properties']['segment'], TAGS: copy_of(tags),
                                 'words': entry['properties']['words'], 'why': entry['properties']['why'],
                                 'kept_as': entry['properties']['kept_as']})
        built['required'].append(TABLES)
        built['properties'][TABLES] = _tables_schema(tables, source_ref)
    return built


def copy_of(value):
    return json.loads(json.dumps(value))


def _tables_schema(tables, source_ref) -> dict:
    """`tables` for the template's table sections ``tables``: an object keyed by table section, every key required,
    each table `{rows: [{cells: [{column, sources, text, value}], opener}]}` - a row of at least one cell, a cell of at
    least one source (a cell is a sentence: D777), its column an enum of ITS OWN table's columns, so the schema itself
    binds a column to its table, with no union; a cell's `value` and a row's `opener` each {first, last} (the lead's
    D958) - every object closed and every property required (see the module). ValueError for a table
    with no column (an enum of nothing), or a table key the request never carries: the key is an object key of the
    request (dictation.note.request.forbidden_keys_in, its own reading of its own list)."""
    properties = {}
    for section in tables:
        columns = column_keys(section)
        if not columns:
            raise ValueError('A table section needs its columns to build an answer schema.')
        # the lead's D958: a cell's `value` and a row's `opener`, each {first, last} - two labels, "" for none
        mark = {'type': 'object', 'additionalProperties': False, 'required': list(MARK_KEYS),
                'properties': {key: {'type': 'string'} for key in MARK_KEYS}}
        cell = {'type': 'object', 'additionalProperties': False, 'required': ['column', 'sources', 'text', VALUE],
                'properties': {'column': {'type': 'string', 'enum': columns},
                               'sources': {'type': 'array', 'minItems': 1, 'items': source_ref},
                               'text': {'type': 'string'}, VALUE: copy_of(mark)}}
        row = {'type': 'object', 'additionalProperties': False, 'required': ['cells', OPENER],
               'properties': {'cells': {'type': 'array', 'minItems': 1, 'items': cell}, OPENER: copy_of(mark)}}
        properties[field(section, 'key')] = {'type': 'object', 'additionalProperties': False, 'required': ['rows'],
                                             'properties': {'rows': {'type': 'array', 'items': row}}}
    built = {'type': 'object', 'additionalProperties': False, 'required': list(properties), 'properties': properties}
    from .request import forbidden_keys_in

    if forbidden_keys_in(built):
        raise ValueError('A table section\'s key names its table in the answer schema, and the request never carries '
                         'that key.')
    return built


# --- N1: the strict reading -------------------------------------------------------------------------------------------

class _Repeated(ValueError):
    pass


def _no_repeats(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise _Repeated()
        seen[key] = value
    return seen


def _no_constant(name):
    raise ValueError(name)  # NaN, Infinity, -Infinity: not JSON


def _storable(value, depth=0):
    """Every string of ``value`` (keys too) storable exactly; AnswerUnreadable otherwise."""
    if depth > 64:
        raise AnswerUnreadable('nested')
    if isinstance(value, str):
        if UNSTORABLE.search(value):
            raise AnswerUnreadable('unstorable')
    elif isinstance(value, dict):
        for key, item in value.items():
            _storable(key, depth + 1)
            _storable(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            _storable(item, depth + 1)


def _object(value, keys, reason):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise AnswerUnreadable(reason)
    return value


def _string(value, reason):
    if not isinstance(value, str):
        raise AnswerUnreadable(reason)
    return value


def _array(value, reason):
    if not isinstance(value, list):
        raise AnswerUnreadable(reason)
    return value


def _enum(value, allowed, reason):
    """``value`` compared case-insensitively with ``allowed`` (QuillMD ids, ASCII lower case); stored lower case."""
    _string(value, reason)
    lowered = value.lower() if value.isascii() else value
    if lowered not in allowed:
        raise AnswerUnreadable(reason)
    return lowered


def _tags(value, reason) -> list:
    """A source's or set-aside entry's `tags` as written: a list of strings (lane B's B6j); AnswerUnreadable otherwise."""
    return [_string(tag, reason) for tag in _array(value, reason)]


def _sources(value, reason, *, at_least_one=False, tagged=False):
    out = []
    for source in _array(value, reason):
        if tagged:  # a labelled table answer's source: exactly {segment, tags, words} (lane B's B6j)
            _object(source, ('segment', TAGS, 'words'), reason)
            out.append({'segment': _string(source['segment'], reason), TAGS: _tags(source[TAGS], reason),
                        'words': _string(source['words'], reason)})
            continue
        _object(source, ('segment', 'words'), reason)
        out.append({'segment': _string(source['segment'], reason), 'words': _string(source['words'], reason)})
    if at_least_one and not out:
        raise AnswerUnreadable(reason)
    return out


def read_answer(raw, *, template=None, other_template_ids=None) -> dict:
    """The stored answer read from the writer's raw text, strictly (N1); AnswerUnreadable otherwise (see the module)."""
    if isinstance(raw, (bytes, bytearray)):
        try:
            raw = bytes(raw).decode('utf-8')
        except UnicodeDecodeError:
            raise AnswerUnreadable('encoding') from None
    if not isinstance(raw, str):
        raise AnswerUnreadable('type')
    try:
        data = json.loads(raw, object_pairs_hook=_no_repeats, parse_constant=_no_constant)
    except _Repeated:
        raise AnswerUnreadable('repeated_key') from None
    except RecursionError:
        raise AnswerUnreadable('nested') from None
    except ValueError:
        raise AnswerUnreadable('json') from None
    _storable(data)
    tabled = isinstance(data, dict) and TABLES in data  # a table template's answer (see the module)
    _object(data, ANSWER_KEYS + (TABLES,) if tabled else ANSWER_KEYS, 'shape')

    fit = _object(data['template_fit'], ('fits', 'better_template', 'why'), 'template_fit')
    if type(fit['fits']) is not bool:
        raise AnswerUnreadable('template_fit')
    better = _string(fit['better_template'], 'template_fit')
    better = better.lower() if better.isascii() else better

    section_keys = fact_keys = fact_section = fact_scope = table_columns = None
    if template is not None:
        section_keys = set(_keys(field(template, 'sections')))
        facts = list(field(template, 'facts') or ())
        fact_keys = {field(fact, 'key') for fact in facts}
        fact_section = {field(fact, 'key'): field(fact, 'section') for fact in facts}
        fact_scope = {field(fact, 'key'): field(fact, 'scope') for fact in facts}
        allowed = {'', field(template, 'id')}
        if other_template_ids is not None:
            allowed |= {template_id for template_id in other_template_ids if isinstance(template_id, str)}
            if better not in allowed:
                raise AnswerUnreadable('better_template')
        table_columns = {field(section, 'key'): column_keys(section) for section in table_sections(template)}
        if tabled != bool(table_columns):  # `tables` exactly when the template has a table section
            raise AnswerUnreadable(TABLES)

    layout, seen_sections = [], set()  # [(section key, [(row, [sentence])])], in the answer's order
    for section in _array(data['sections'], 'sections'):
        _object(section, ('section', 'items'), 'sections')
        key = _string(section['section'], 'sections')
        key = key.lower() if key.isascii() else key
        if key in seen_sections:
            raise AnswerUnreadable('section_twice')
        seen_sections.add(key)
        if section_keys is not None and key not in section_keys:
            raise AnswerUnreadable('section_unknown')
        items = []
        for item in _array(section['items'], 'items'):
            _object(item, ('sentences',), 'items')
            sentences = []
            for sentence in _array(item['sentences'], 'sentences'):
                _object(sentence, ('text', 'sources'), 'sentences')
                sentences.append({'text': _string(sentence['text'], 'sentences'),
                                  'sources': _sources(sentence['sources'], 'sources', at_least_one=True,
                                                      tagged=tabled)})
            items.append((False, sentences, None))
        layout.append((key, items))
    if tabled:  # each table's rows, as items, before its section's sentence items (BP-6)
        for key, rows in _tables(data[TABLES], table_columns, tagged=True):
            items = next((entry for section_key, entry in layout if section_key == key), None)
            if items is None:
                if not rows:
                    continue
                items = []
                layout.append((key, items))
            items[:0] = [(True, cells, opener) for cells, opener in rows]
    stored_sections = _stored_sections(layout, tabled)

    items_of = {section['section']: [item['id'] for item in section['items']] for section in stored_sections}
    stored_facts = []
    for fact in _array(data['facts'], 'facts'):
        _object(fact, ('fact', 'item', 'status', 'sources', 'missing'), 'facts')
        key = _string(fact['fact'], 'facts')
        key = key.lower() if key.isascii() else key
        if fact_keys is not None and key not in fact_keys:
            raise AnswerUnreadable('fact_unknown')
        number = fact['item']
        if type(number) is not int or number < 0:
            raise AnswerUnreadable('facts')
        stored = {'fact': key, 'item_number': number, 'status': _enum(fact['status'], STATUS, 'facts'),
                  'sources': _sources(fact['sources'], 'facts', tagged=tabled), 'missing': _string(fact['missing'], 'facts')}
        if template is not None:
            stored['item'] = fact_item_id(fact_scope.get(key), fact_section.get(key), number, items_of)
        stored_facts.append(stored)

    stored_set_aside = []
    for counter, entry in enumerate(_array(data['set_aside'], 'set_aside'), start=1):
        if tabled:  # a labelled table answer's entry: exactly {segment, tags, words, why, kept_as} (lane B's B6j)
            _object(entry, ('segment', TAGS, 'words', 'why', 'kept_as'), 'set_aside')
            stored_set_aside.append({'id': f'a{counter}', 'segment': _string(entry['segment'], 'set_aside'),
                                     TAGS: _tags(entry[TAGS], 'set_aside'), 'words': _string(entry['words'], 'set_aside'),
                                     'why': _enum(entry['why'], WHY, 'set_aside'),
                                     'kept_as': _sources(entry['kept_as'], 'set_aside', tagged=True)})
            continue
        _object(entry, ('segment', 'words', 'why', 'kept_as'), 'set_aside')
        stored_set_aside.append({'id': f'a{counter}', 'segment': _string(entry['segment'], 'set_aside'),
                                 'words': _string(entry['words'], 'set_aside'),
                                 'why': _enum(entry['why'], WHY, 'set_aside'),
                                 'kept_as': _sources(entry['kept_as'], 'set_aside')})

    return {'schema': STORED_SCHEMA_LABELLED if tabled else STORED_SCHEMA,
            'template_fit': {'fits': fit['fits'], 'better_template': better, 'why': _string(fit['why'], 'template_fit')},
            'sections': stored_sections, 'facts': stored_facts, 'set_aside': stored_set_aside}


def _tables(value, table_columns, *, tagged=False) -> list:
    """[(table key, [each row's cells])] of an answer's `tables`, read strictly, in its own order: an object of at least
    one table, each exactly {rows}, a row exactly {cells} and of at least one cell, a cell exactly {column, text,
    sources} with at least one source (a cell is a sentence: D777) and a column named - never '', the column of a
    stored sentence that is no cell; the column compared and stored as an enum is. With the template (``table_columns``,
    {table key: its column keys}), exactly its tables, and each cell's column one of its own table's (see the module).
    A cell is {text, sources, column} and, when its `value` names a mark, `value_run`: its stored sentence's fields; a
    row is (its cells, its `opener`'s mark or None). The lead's D958: a cell may hold `value` and a row `opener`, or not
    (the reader tolerates their absence; _mark: a mark only of two non-empty strings, else none - never unreadable)."""
    if not isinstance(value, dict) or not value:
        raise AnswerUnreadable(TABLES)
    if table_columns is not None and set(value) != set(table_columns):
        raise AnswerUnreadable('table_unknown')
    read = []
    for key, table in value.items():
        _object(table, ('rows',), TABLES)
        rows = []
        for row in _array(table['rows'], 'rows'):
            _object(row, ('cells', OPENER) if isinstance(row, dict) and OPENER in row else ('cells',), 'rows')
            cells = []
            for cell in _array(row['cells'], 'cells'):
                _object(cell, ('column', 'text', 'sources', VALUE) if isinstance(cell, dict) and VALUE in cell
                        else ('column', 'text', 'sources'), 'cells')
                column = _string(cell['column'], 'cells')
                column = column.lower() if column.isascii() else column
                if column == NOT_A_CELL:
                    raise AnswerUnreadable('cells')
                if table_columns is not None and column not in table_columns[key]:
                    raise AnswerUnreadable('column_unknown')
                value = _mark(cell.get(VALUE))
                cells.append({'text': _string(cell['text'], 'cells'),
                              'sources': _sources(cell['sources'], 'sources', at_least_one=True, tagged=tagged),
                              'column': column, **({VALUE_RUN: value} if value else {})})
            if not cells:
                raise AnswerUnreadable('cells')
            rows.append((cells, _mark(row.get(OPENER))))
        read.append((key, rows))
    return read


def _mark(value):
    """The lead's D958: a cell's `value` or a row's `opener` as stored - [first, last] when it is exactly {first, last}
    and both are non-empty strings (two labels: "" is none); None for anything else, which stores no mark and never makes
    the answer unreadable (see the module)."""
    if isinstance(value, dict) and set(value) == set(MARK_KEYS) and all(
            isinstance(value[key], str) and value[key] for key in MARK_KEYS):
        return [value['first'], value['last']]
    return None


def _stored_sections(layout, tabled) -> list:
    """The stored `sections` of ``layout`` - [(section key, [(row, [sentence], the row's opener mark or None)])], in the
    answer's order - each item and sentence given its stable id in that order ("i1", "i2", ...; "s1", "s2", ...). A table
    answer's (note-answer@2) item carries `row` and each of its sentences `column` (NOT_A_CELL for a sentence that is no
    cell); a four-key answer's carry neither, as note-answer@1 always has. The lead's D958: a cell's mark is stored as its
    `value_run` and a row's as its item's `opener_run`, each only when given."""
    stored, item_counter, sentence_counter = [], 0, 0
    for key, items in layout:
        stored_items = []
        for row, sentences, opener in items:
            stored_sentences = []
            for sentence in sentences:
                sentence_counter += 1
                made = {'id': f's{sentence_counter}', 'text': sentence['text'], 'sources': sentence['sources']}
                if tabled:
                    made['column'] = sentence.get('column', NOT_A_CELL)
                    if sentence.get(VALUE_RUN):
                        made[VALUE_RUN] = list(sentence[VALUE_RUN])
                stored_sentences.append(made)
            item_counter += 1
            if tabled:
                stored_items.append({'id': f'i{item_counter}', 'row': row, 'sentences': stored_sentences,
                                     **({OPENER_RUN: list(opener)} if opener else {})})
            else:
                stored_items.append({'id': f'i{item_counter}', 'sentences': stored_sentences})
        stored.append({'section': key, 'items': stored_items})
    return stored


def fact_item_id(scope, section, number, items_of):
    """The stable id a fact answer is keyed to: '' for a note fact answered with item 0; the id of the ``number``-th
    item (from 1) of the fact's own section, in the stored answer's order, for a finding fact; None when the answer names
    no such item (it then answers nothing, and the item it should have answered shows "Not checked")."""
    if scope == 'note':
        return '' if number == 0 else None
    items = items_of.get(section) or []
    if 1 <= number <= len(items):
        return items[number - 1]
    return None


def canonical_json(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def answer_sha256(stored) -> str:
    """The sha256 of the stored answer's canonical JSON (NoteDraft.answer_sha256)."""
    return hashlib.sha256(canonical_json(stored)).hexdigest()
