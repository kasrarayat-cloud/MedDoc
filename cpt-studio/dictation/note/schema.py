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

Enums are compared case-insensitively (SPEC 3.6) and stored in lower case. Nothing here reads what a word means.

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

STORED_SCHEMA = 'note-answer@1'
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
    return {
        'type': 'object', 'additionalProperties': False,
        'required': ['template_fit', 'sections', 'facts', 'set_aside'],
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


def _sources(value, reason, *, at_least_one=False):
    out = []
    for source in _array(value, reason):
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
    _object(data, ('template_fit', 'sections', 'facts', 'set_aside'), 'shape')

    fit = _object(data['template_fit'], ('fits', 'better_template', 'why'), 'template_fit')
    if type(fit['fits']) is not bool:
        raise AnswerUnreadable('template_fit')
    better = _string(fit['better_template'], 'template_fit')
    better = better.lower() if better.isascii() else better

    section_keys = fact_keys = fact_section = fact_scope = None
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

    stored_sections, seen_sections = [], set()
    item_counter = sentence_counter = 0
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
                sentence_counter += 1
                sentences.append({'id': f's{sentence_counter}', 'text': _string(sentence['text'], 'sentences'),
                                  'sources': _sources(sentence['sources'], 'sources', at_least_one=True)})
            item_counter += 1
            items.append({'id': f'i{item_counter}', 'sentences': sentences})
        stored_sections.append({'section': key, 'items': items})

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
                  'sources': _sources(fact['sources'], 'facts'), 'missing': _string(fact['missing'], 'facts')}
        if template is not None:
            stored['item'] = fact_item_id(fact_scope.get(key), fact_section.get(key), number, items_of)
        stored_facts.append(stored)

    stored_set_aside = []
    for counter, entry in enumerate(_array(data['set_aside'], 'set_aside'), start=1):
        _object(entry, ('segment', 'words', 'why', 'kept_as'), 'set_aside')
        stored_set_aside.append({'id': f'a{counter}', 'segment': _string(entry['segment'], 'set_aside'),
                                 'words': _string(entry['words'], 'set_aside'),
                                 'why': _enum(entry['why'], WHY, 'set_aside'),
                                 'kept_as': _sources(entry['kept_as'], 'set_aside')})

    return {'schema': STORED_SCHEMA,
            'template_fit': {'fits': fit['fits'], 'better_template': better, 'why': _string(fit['why'], 'template_fit')},
            'sections': stored_sections, 'facts': stored_facts, 'set_aside': stored_set_aside}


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
