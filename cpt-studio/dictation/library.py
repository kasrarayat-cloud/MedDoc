"""Dictation's template library (lane T; BUILD-PLAN 2.2; SPEC 3.7 and DS-27 as revision 5 and D-DB-18 restrict them).

A template is data, never logic: titles, speaking cues, instructions to the note writer and the questions a review asks
(D441, D358; D4 R1). This module holds the format's validator (structure only), the loader and the enabled list.

- load(template_id, version): one released template, validated, as a Template record; TemplateUnavailable otherwise.
- enabled_templates(): the v1 templates a doctor may choose, in picker order (gi.colonoscopy@1, gi.egd@1).
- other_templates(template): the enabled templates other than ``template`` (what the note writer is told of, and what
  better_template may name).

**Nothing is loaded or checked at import, and there is no Django system check** (D-DB-18, V1-D-11): a registered check
runs for `manage.py check`, `migrate`, the test runner and `run_worker`, so one of Dictation's could stop CPT Studio. A
broken file fails DS-27's tests in CI instead (tests/test_dictation_library.py), and at run time the loader validates a
template the first time Dictation uses it, refusing inside Dictation with TemplateUnavailable, whose words are the
sentence a doctor may be shown; the rule it broke is in `.reason`, fixed words that hold no template text.

**Released files are never edited** (SPEC 3.7, D4 R9): a change is a new version. LEDGER.json lists each released
`id@version` with the sha256 of its canonical JSON (the template's identity, which Dictation.template_sha256 records), the
sha256 of the file's bytes, and its release date; the loader refuses a file whose bytes or content do not match its row.

The format, `dictation-template@1`, as revision 5 restricts SPEC 3.7 (every key required, none optional):
- template: schema, id, version, specialty, kind, form, title, print_title, goes_to_coding, standards, typed_fields,
  dictate_lines (the Dictate screen's two lines: V1-D-21, V1-D-26), sedation_elsewhere (V1-D-26's third answer to the
  sedation-time question: the fact it is offered on, the words of the choice and the fixed line it prints), sections,
  facts;
- section: key, title, required, movable, shape (`paragraphs` or `numbered`), mode (`exact` only: V1-D-2), speak (the
  speaking cue), instruct (to the note writer);
- fact: key, kind (`coding` or `quality`), scope (`note`, or `finding`: answered once per numbered item of its
  section), section, applies (words the writer reads, '' when none; only a fact with them may be answered
  not_applicable: DS-D-16), ask (the question), label (what a fixed answer line prints), why (one line of reason).
Refused, beyond any unknown or missing key: `kind: letter`, `form: letter`, `fixed_text`, `alt_titles`, `mode: tidy`, the
`by_organ` and `table` shapes, a `parts` or `part` field, and a typed field outside the Dictate screen's six (V1-D-1, -2,
-3, -8, -25; DS-D-17).
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import unicodedata
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

LIBRARY = Path(__file__).resolve().parent / 'library'
LEDGER_NAME = 'LEDGER.json'
FORMAT = 'dictation-template@1'
LEDGER_FORMAT = 'dictation-template-ledger@1'
# The enabled templates, in the picker's order (V1-D-1). No template is preselected: the page's control starts empty
# (V1-D-21), so this order is only the order the choices are drawn in.
ENABLED = (('gi.colonoscopy', 1), ('gi.egd', 1))

UNAVAILABLE = 'This note type cannot be used right now, so nothing was changed.'

# The Dictate screen's six typed fields (V1-D-3; SPEC:312-314), in its order; the names tests/dictation_support.TYPED and
# Dictation.typed use. They are typed, never dictated, and never sent to the note writer (SPEC 3.6, "Never sent").
TYPED_FIELDS = ('patient', 'date_of_birth', 'date_of_service', 'place_of_service', 'insurance', 'referring_clinician')

TEMPLATE_KEYS = ('schema', 'id', 'version', 'specialty', 'kind', 'form', 'title', 'print_title', 'goes_to_coding',
                 'standards', 'typed_fields', 'dictate_lines', 'sedation_elsewhere', 'sections', 'facts')
SECTION_KEYS = ('key', 'title', 'required', 'movable', 'shape', 'mode', 'speak', 'instruct')
FACT_KEYS = ('key', 'kind', 'scope', 'section', 'applies', 'ask', 'label', 'why')
ELSEWHERE_KEYS = ('fact', 'choice', 'line')
LEDGER_KEYS = ('schema', 'released')
LEDGER_ROW_KEYS = ('template', 'file', 'sha256', 'file_sha256', 'released')

SPECIALTIES = ('gastroenterology',)
KINDS = ('procedure', 'visit')
FORMS = ('report',)
SHAPES = ('paragraphs', 'numbered')
MODES = ('exact',)
FACT_KINDS = ('coding', 'quality')
SCOPES = ('note', 'finding')
DICTATE_LINES = 2
ADDITIONAL_TITLE = 'Additional comments'

# Keys and values of SPEC 3.7's format that revision 5 takes out of v1, each refused with its reason, ahead of the
# generic "unknown key" refusal, so a fixture shows which rule it broke.
NOT_IN_V1_KEYS = {
    'fixed_text': 'fixed_text belongs to letters, which v1 does not have (V1-D-1)',
    'alt_titles': 'alt_titles are chosen titles, which v1 does not have (V1-D-3)',
    'parts': 'the part field left v1 with the combined template (V1-D-25)',
    'part': 'the part field left v1 with the combined template (V1-D-25)',
    'groups': 'organ groups belong to the by_organ shape, which v1 does not have (V1-D-8)',
    'table_columns': 'table sections are not in v1 (DS-D-17)',
    'composes': 'a template is never composed of other templates (DS-D-18)',
}
NOT_IN_V1_VALUES = {
    ('kind', 'letter'): 'kind letter: letters are not in v1 (V1-D-1)',
    ('form', 'letter'): 'form letter: letters are not in v1 (V1-D-1)',
    ('mode', 'tidy'): 'mode tidy: every v1 section is exact (V1-D-2)',
    ('shape', 'by_organ'): 'shape by_organ: upper endoscopy findings are numbered in v1 (V1-D-8)',
    ('shape', 'table'): 'shape table: no table sections in v1 (DS-D-17)',
}

LIMITS = {'id': 60, 'title': 40, 'print_title': 60, 'standard': 40, 'key': 40, 'section_title': 60, 'speak': 120,
          'instruct': 600, 'applies': 200, 'ask': 160, 'label': 40, 'why': 200, 'dictate_line': 160, 'choice': 160,
          'line': 160}
MAX_FILE_BYTES = 256 * 1024
MAX_VERSION = 999
ID_SHAPE = re.compile(r'[a-z]+(\.[a-z_]+)+\Z')
KEY_SHAPE = re.compile(r'[a-z][a-z_]*\Z')
STANDARD_SHAPE = re.compile(r'[A-Z][A-Z0-9.-]*\Z')
DATE_SHAPE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}\Z')
SHA_SHAPE = re.compile(r'[0-9a-f]{64}\Z')
# A CPT or HCPCS shape anywhere in a template (SPEC 3.7): five digits standing alone, or a letter then four digits
# (45385, G0105). Any script's digits and letters count, so a code cannot be written in other numerals.
FIVE_DIGITS = re.compile(r'(?<!\d)\d{5}(?!\d)')
LETTER_FOUR_DIGITS = re.compile(r'[^\W\d_]\d{4}(?!\d)')
# Unicode categories no template text may hold: controls, format characters (bidirectional overrides, zero-width
# characters, the soft hyphen), surrogates, private use, unassigned, and the line and paragraph separators.
REFUSED_CATEGORIES = frozenset({'Cc', 'Cf', 'Cs', 'Co', 'Cn', 'Zl', 'Zp'})
# The note writer's plain text joins a template's fields with this character (dictation.note.prompt), so a field
# holding it could forge a field.
SEPARATOR = '|'


class TemplateRefused(Exception):
    """A template file or the ledger broke a rule of the format; ``reason`` names the rule in fixed words."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class TemplateUnavailable(Exception):
    """What Dictation's callers catch: the template cannot be used. Its words are UNAVAILABLE, a sentence a doctor may
    be shown; ``reason`` is the rule, for the operator's log and the tests."""

    def __init__(self, reason: str):
        super().__init__(UNAVAILABLE)
        self.reason = reason


@dataclass(frozen=True)
class Section:
    key: str
    title: str
    required: bool
    movable: bool
    shape: str
    mode: str
    speak: str
    instruct: str


@dataclass(frozen=True)
class Fact:
    key: str
    kind: str
    scope: str
    section: str
    applies: str
    ask: str
    label: str
    why: str

    @property
    def allows_not_applicable(self) -> bool:
        """Whether this fact may be answered not_applicable: only a fact with an `applies` text (DS-D-16)."""
        return bool(self.applies)


@dataclass(frozen=True)
class SedationElsewhere:
    """V1-D-26's third answer to the sedation-time question: offered on ``fact`` only (lane N gates it on a
    not_dictated answer), its words ``choice``, and the fixed line ``line`` it prints in the fact's section."""
    fact: str
    choice: str
    line: str


@dataclass(frozen=True)
class Template:
    """A released template, validated. ``sha256`` is its identity: the sha256 of its canonical JSON."""
    id: str
    version: int
    sha256: str
    specialty: str
    kind: str
    form: str
    title: str
    print_title: str
    goes_to_coding: bool
    standards: tuple
    typed_fields: tuple
    dictate_lines: tuple
    sedation_elsewhere: SedationElsewhere
    sections: tuple
    facts: tuple
    _canonical: bytes

    @property
    def ref(self) -> str:
        return f'{self.id}@{self.version}'

    def section(self, key: str) -> Section:
        for section in self.sections:
            if section.key == key:
                return section
        raise KeyError(key)

    def fact(self, key: str) -> Fact:
        for fact in self.facts:
            if fact.key == key:
                return fact
        raise KeyError(key)

    def as_data(self) -> dict:
        """The template as its JSON data: a fresh copy each call, so a caller's change reaches no one else."""
        return json.loads(self._canonical)


def canonical(value) -> bytes:
    """The exact bytes a template's identity is taken over: the house's canonical JSON (sorted keys, no spaces,
    UTF-8; the form of studio/fable/client.py `canonical`, copied so this module never loads the coder's client)."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --- reading -------------------------------------------------------------------------------------------------------

def _no_repeated_keys(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise TemplateRefused(f'the key {key!r} appears twice in one object')
        seen[key] = value
    return seen


def _no_constant(name):
    raise TemplateRefused(f'{name} is not a JSON value a template may hold')


def _no_float(text):
    raise TemplateRefused('a template holds no fractional number')


def read_json(raw: bytes):
    """``raw`` read as strict JSON: UTF-8 with no byte-order mark, LF line ends, no repeated key, no NaN or Infinity,
    no fractional number, at most MAX_FILE_BYTES."""
    if not isinstance(raw, bytes):
        raise TemplateRefused('a template file is read as bytes')
    if len(raw) > MAX_FILE_BYTES:
        raise TemplateRefused('the file is larger than a template may be')
    if raw.startswith(b'\xef\xbb\xbf'):
        raise TemplateRefused('the file starts with a byte-order mark')
    if b'\r' in raw:
        raise TemplateRefused('the file holds a carriage return (line ends are LF)')
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError:
        raise TemplateRefused('the file is not UTF-8') from None
    try:
        return json.loads(text, object_pairs_hook=_no_repeated_keys, parse_constant=_no_constant,
                          parse_float=_no_float)
    except TemplateRefused:
        raise
    except ValueError:
        raise TemplateRefused('the file is not JSON') from None


# --- the validator: structure only ---------------------------------------------------------------------------------

def _text_problem(text: str) -> str:
    """Why ``text`` may not appear in a template, or ''."""
    if unicodedata.normalize('NFC', text) != text:
        return 'text that is not NFC'
    for character in text:
        category = unicodedata.category(character)
        if category in REFUSED_CATEGORIES:
            return f'the character U+{ord(character):04X} ({category})'
        if category == 'Zs' and character != ' ':
            return f'the space character U+{ord(character):04X} (only U+0020 is allowed)'
    if SEPARATOR in text:
        return f'the character {SEPARATOR!r}, which separates fields in the note writer\'s plain text'
    if FIVE_DIGITS.search(text):
        return 'a five-digit token (a code shape)'
    if LETTER_FOUR_DIGITS.search(text):
        return 'a letter followed by four digits (a code shape)'
    return ''


def _walk_text(value, where):
    """Every string in ``value``, keys included, checked by _text_problem."""
    if isinstance(value, str):
        problem = _text_problem(value)
        if problem:
            raise TemplateRefused(f'{where} holds {problem}')
    elif isinstance(value, dict):
        for key, item in value.items():
            _walk_text(key, f'{where} (a key)')
            _walk_text(item, f'{where}.{key}' if isinstance(key, str) else where)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _walk_text(item, f'{where}[{index}]')


def _object(value, keys, where):
    """``value`` as an object holding exactly ``keys``: a key revision 5 took out of v1 is refused with its reason,
    then any other unknown key, then any missing one."""
    if not isinstance(value, dict):
        raise TemplateRefused(f'{where} is not an object')
    for key in value:
        if key in NOT_IN_V1_KEYS and key not in keys:
            raise TemplateRefused(f'{where} has {key!r}: {NOT_IN_V1_KEYS[key]}')
    unknown = [key for key in value if key not in keys]
    if unknown:
        raise TemplateRefused(f'{where} has an unknown key {unknown[0]!r}')
    missing = [key for key in keys if key not in value]
    if missing:
        raise TemplateRefused(f'{where} lacks the key {missing[0]!r}')
    return value


def _choice(value, allowed, name, where):
    if (name, value) in NOT_IN_V1_VALUES:
        raise TemplateRefused(f'{where} has {NOT_IN_V1_VALUES[(name, value)]}')
    if not isinstance(value, str) or value not in allowed:
        raise TemplateRefused(f'{where}.{name} is {value!r}, outside {", ".join(allowed)}')
    return value


def _text(value, limit_name, where, *, may_be_empty=False):
    if not isinstance(value, str):
        raise TemplateRefused(f'{where} is not text')
    if not value and not may_be_empty:
        raise TemplateRefused(f'{where} is empty')
    if value != value.strip():
        raise TemplateRefused(f'{where} starts or ends with white space')
    if '  ' in value:
        raise TemplateRefused(f'{where} holds two spaces in a row')
    if len(value) > LIMITS[limit_name]:
        raise TemplateRefused(f'{where} is longer than {LIMITS[limit_name]} characters')
    return value


def _flag(value, where):
    if type(value) is not bool:
        raise TemplateRefused(f'{where} is not true or false')
    return value


def _key(value, where):
    _text(value, 'key', where)
    if not KEY_SHAPE.match(value):
        raise TemplateRefused(f'{where} is not a key of lowercase letters and underscores')
    return value


def validate(data) -> None:
    """Refuse ``data`` (a parsed template) unless it is a valid v1 `dictation-template@1` (see the module); raises
    TemplateRefused naming the first rule broken. Structure only: no clinical word is read."""
    _object(data, TEMPLATE_KEYS, 'the template')
    _walk_text(data, 'the template')
    if data['schema'] != FORMAT:
        raise TemplateRefused(f'the template\'s schema is not {FORMAT}')
    if not isinstance(data['id'], str) or not ID_SHAPE.match(data['id']) or len(data['id']) > LIMITS['id']:
        raise TemplateRefused('the template\'s id is not of the form specialty.name')
    if type(data['version']) is not int or not 1 <= data['version'] <= MAX_VERSION:
        raise TemplateRefused(f'the template\'s version is not a whole number from 1 to {MAX_VERSION}')
    _choice(data['specialty'], SPECIALTIES, 'specialty', 'the template')
    kind = _choice(data['kind'], KINDS, 'kind', 'the template')
    _choice(data['form'], FORMS, 'form', 'the template')
    _text(data['title'], 'title', 'the template\'s title')
    _text(data['print_title'], 'print_title', 'the template\'s print_title')
    if data['goes_to_coding'] is not True:
        raise TemplateRefused('the template\'s goes_to_coding is not true: every v1 note is coded (V1-D-1 has no '
                              'letter)')
    standards = data['standards']
    if not isinstance(standards, list) or not standards:
        raise TemplateRefused('the template\'s standards are not a list of source ids')
    for index, standard in enumerate(standards):
        _text(standard, 'standard', f'the template\'s standards[{index}]')
        if not STANDARD_SHAPE.match(standard):
            raise TemplateRefused(f'the template\'s standards[{index}] is not a source id')
    if len(set(standards)) != len(standards):
        raise TemplateRefused('the template names one standard twice')
    typed = data['typed_fields']
    if not isinstance(typed, list):
        raise TemplateRefused('the template\'s typed_fields are not a list')
    for index, name in enumerate(typed):
        if name not in TYPED_FIELDS:
            raise TemplateRefused(f'the template\'s typed_fields[{index}] is {name!r}, a typed field outside the '
                                  f'Dictate screen\'s six (V1-D-3)')
    if list(typed) != list(TYPED_FIELDS):
        raise TemplateRefused('the template\'s typed_fields are not exactly the Dictate screen\'s six, in its order '
                              '(V1-D-3)')
    lines = data['dictate_lines']
    if not isinstance(lines, list) or len(lines) != DICTATE_LINES:
        raise TemplateRefused(f'the template\'s dictate_lines are not {DICTATE_LINES} lines (V1-D-21, V1-D-26)')
    for index, line in enumerate(lines):
        _text(line, 'dictate_line', f'the template\'s dictate_lines[{index}]')
    if len(set(lines)) != len(lines):
        raise TemplateRefused('the template\'s dictate_lines repeat a line')

    sections = data['sections']
    if not isinstance(sections, list) or not sections:
        raise TemplateRefused('the template has no sections')
    section_shapes = {}
    for index, section in enumerate(sections):
        where = f'sections[{index}]'
        _object(section, SECTION_KEYS, where)
        key = _key(section['key'], f'{where}.key')
        if key in section_shapes:
            raise TemplateRefused(f'two sections have the key {key!r}')
        _text(section['title'], 'section_title', f'{where}.title')
        _flag(section['required'], f'{where}.required')
        _flag(section['movable'], f'{where}.movable')
        section_shapes[key] = _choice(section['shape'], SHAPES, 'shape', where)
        _choice(section['mode'], MODES, 'mode', where)
        _text(section['speak'], 'speak', f'{where}.speak')
        _text(section['instruct'], 'instruct', f'{where}.instruct')
    if kind in KINDS:
        if not any(section['required'] for section in sections):
            raise TemplateRefused(f'a {kind} template has no required section')
        last = sections[-1]
        if last['title'] != ADDITIONAL_TITLE or last['required']:
            raise TemplateRefused(f'a {kind} template does not end with an optional "{ADDITIONAL_TITLE}" section')
        if sum(1 for section in sections if section['title'] == ADDITIONAL_TITLE) != 1:
            raise TemplateRefused(f'"{ADDITIONAL_TITLE}" is not the last section alone')
    titles = [section['title'] for section in sections]
    if len(set(titles)) != len(titles):
        raise TemplateRefused('two sections have one title')

    facts = data['facts']
    if not isinstance(facts, list):
        raise TemplateRefused('the template\'s facts are not a list')
    fact_scopes = {}
    for index, fact in enumerate(facts):
        where = f'facts[{index}]'
        _object(fact, FACT_KEYS, where)
        key = _key(fact['key'], f'{where}.key')
        if key in fact_scopes:
            raise TemplateRefused(f'two facts have the key {key!r}')
        if fact['kind'] == 'letter':
            raise TemplateRefused(f'{where} has kind letter: letters are not in v1 (V1-D-1)')
        _choice(fact['kind'], FACT_KINDS, 'kind', where)
        scope = _choice(fact['scope'], SCOPES, 'scope', where)
        section_key = fact['section']
        if section_key not in section_shapes:
            raise TemplateRefused(f'{where} names a section the template does not have: {section_key!r}')
        if scope == 'finding' and section_shapes[section_key] != 'numbered':
            raise TemplateRefused(f'{where} is a finding fact outside a numbered section')
        _text(fact['applies'], 'applies', f'{where}.applies', may_be_empty=True)
        _text(fact['ask'], 'ask', f'{where}.ask')
        _text(fact['label'], 'label', f'{where}.label')
        _text(fact['why'], 'why', f'{where}.why')
        fact_scopes[key] = (scope, section_key)

    elsewhere = _object(data['sedation_elsewhere'], ELSEWHERE_KEYS, 'sedation_elsewhere')
    named = elsewhere['fact']
    if named not in fact_scopes:
        raise TemplateRefused('sedation_elsewhere names a fact the template does not have')
    if fact_scopes[named][0] != 'note':
        raise TemplateRefused('sedation_elsewhere names a finding fact; its line fills a section (V1-D-26)')
    _text(elsewhere['choice'], 'choice', 'sedation_elsewhere.choice')
    _text(elsewhere['line'], 'line', 'sedation_elsewhere.line')
    if elsewhere['choice'] == elsewhere['line']:
        raise TemplateRefused('sedation_elsewhere\'s choice and line are the same words')


def build(data, digest: str) -> Template:
    """The Template record of validated ``data`` whose canonical sha256 is ``digest``."""
    elsewhere = data['sedation_elsewhere']
    return Template(
        id=data['id'], version=data['version'], sha256=digest, specialty=data['specialty'], kind=data['kind'],
        form=data['form'], title=data['title'], print_title=data['print_title'],
        goes_to_coding=data['goes_to_coding'], standards=tuple(data['standards']),
        typed_fields=tuple(data['typed_fields']), dictate_lines=tuple(data['dictate_lines']),
        sedation_elsewhere=SedationElsewhere(fact=elsewhere['fact'], choice=elsewhere['choice'],
                                             line=elsewhere['line']),
        sections=tuple(Section(**{key: section[key] for key in SECTION_KEYS}) for section in data['sections']),
        facts=tuple(Fact(**{key: fact[key] for key in FACT_KEYS}) for fact in data['facts']),
        _canonical=canonical(data))


def parse(raw: bytes, *, specialty: str | None = None, file_name: str | None = None) -> Template:
    """A Template from a file's bytes, validated; when ``file_name`` is given it must be ``<id>@<version>.json``, and
    when ``specialty`` is given it must be the template's (the folder it sits in)."""
    data = read_json(raw)
    # the file's own text too, so a number (a JSON integer is no string) or an escape cannot carry a code shape
    text = raw.decode('utf-8')
    if FIVE_DIGITS.search(text) or LETTER_FOUR_DIGITS.search(text):
        raise TemplateRefused('the file holds a code shape (five digits, or a letter followed by four digits)')
    validate(data)
    if file_name is not None and file_name != f'{data["id"]}@{data["version"]}.json':
        raise TemplateRefused('the file\'s name is not <id>@<version>.json of the template it holds')
    if specialty is not None and specialty != data['specialty']:
        raise TemplateRefused('the template sits in another specialty\'s folder')
    return build(data, sha256_hex(canonical(data)))


# --- the ledger and the loader -------------------------------------------------------------------------------------

def read_ledger(root: Path | None = None) -> dict:
    """{'id@version': row} from ``root``/LEDGER.json (LIBRARY, read now, by default), each row checked for shape
    (TemplateRefused otherwise)."""
    root = LIBRARY if root is None else root
    try:
        raw = (root / LEDGER_NAME).read_bytes()
    except OSError:
        raise TemplateRefused('the ledger cannot be read') from None
    ledger = _object(read_json(raw), LEDGER_KEYS, 'the ledger')
    if ledger['schema'] != LEDGER_FORMAT:
        raise TemplateRefused(f'the ledger\'s schema is not {LEDGER_FORMAT}')
    rows = ledger['released']
    if not isinstance(rows, list):
        raise TemplateRefused('the ledger\'s released rows are not a list')
    found = {}
    for index, row in enumerate(rows):
        where = f'the ledger\'s released[{index}]'
        _object(row, LEDGER_ROW_KEYS, where)
        ref = row['template']
        if not isinstance(ref, str) or ref.count('@') != 1:
            raise TemplateRefused(f'{where} does not name an id@version')
        template_id, _, version = ref.partition('@')
        if not ID_SHAPE.match(template_id) or not (version.isascii() and version.isdigit()) or version.startswith('0'):
            raise TemplateRefused(f'{where} does not name an id@version')
        path = row['file']
        parts = PurePosixPath(path).parts if isinstance(path, str) else ()
        if (len(parts) != 2 or parts[0] not in SPECIALTIES or parts[1] != f'{ref}.json'
                or str(PurePosixPath(*parts)) != path):
            raise TemplateRefused(f'{where} names a file that is not <specialty>/<id>@<version>.json')
        for name in ('sha256', 'file_sha256'):
            if not isinstance(row[name], str) or not SHA_SHAPE.match(row[name]):
                raise TemplateRefused(f'{where}.{name} is not a sha256')
        if not isinstance(row['released'], str) or not DATE_SHAPE.match(row['released']):
            raise TemplateRefused(f'{where}.released is not a date')
        if ref in found:
            raise TemplateRefused(f'the ledger lists {ref} twice')
        found[ref] = row
    return found


def load_released(template_id, version, root: Path | None = None) -> Template:
    """The released template ``template_id`` at ``version`` from ``root`` (LIBRARY, read now, by default): its ledger
    row, its file's bytes and content each matching the row, and the content valid. TemplateRefused otherwise."""
    root = LIBRARY if root is None else root
    if not isinstance(template_id, str) or type(version) is not int or version < 1:
        raise TemplateRefused('a template is named by its id and a whole version number')
    ref = f'{template_id}@{version}'
    row = read_ledger(root).get(ref)
    if row is None:
        raise TemplateRefused(f'{ref} is not a released template')
    specialty, file_name = PurePosixPath(row['file']).parts
    try:
        raw = (root / specialty / file_name).read_bytes()
    except OSError:
        raise TemplateRefused(f'the file of {ref} cannot be read') from None
    if sha256_hex(raw) != row['file_sha256']:
        raise TemplateRefused(f'the file of {ref} is not the file that was released (its bytes changed)')
    template = parse(raw, specialty=specialty, file_name=file_name)
    if template.sha256 != row['sha256']:
        raise TemplateRefused(f'the content of {ref} is not the content that was released')
    if (template.id, template.version) != (template_id, version):
        raise TemplateRefused(f'the file of {ref} holds another template')
    return template


_loaded: dict = {}
_loaded_lock = threading.Lock()


def load(template_id, version) -> Template:
    """The released template ``template_id`` at ``version``, validated the first time this process uses it (D-DB-18);
    TemplateUnavailable when it cannot be used, with the rule in ``reason``."""
    key = (template_id, version)
    with _loaded_lock:
        found = _loaded.get(key)
    if found is not None:
        return found
    try:
        template = load_released(template_id, version)
    except TemplateRefused as exc:
        raise TemplateUnavailable(exc.reason) from None
    with _loaded_lock:
        return _loaded.setdefault(key, template)


def enabled_templates() -> tuple:
    """The enabled templates, in picker order (ENABLED), each validated; TemplateUnavailable when any of them cannot be
    used, so no screen offers a list with one silently missing."""
    return tuple(load(template_id, version) for template_id, version in ENABLED)


def is_enabled(template_id, version) -> bool:
    return (template_id, version) in ENABLED


def other_templates(template: Template) -> tuple:
    """The enabled templates other than ``template`` (another id), in picker order: the ones the note writer is told of
    and the only ones its better_template may name (SPEC:1191 as revision 5 amends it)."""
    return tuple(other for other in enabled_templates() if other.id != template.id)
