"""Dictation's template library (lane T; BUILD-PLAN 2.2; SPEC 3.7 and DS-27 as revision 5 and D-DB-18 restrict them;
D562's templates for every category, laneT's library extended in templates/TEMPLATES.md).

A template is data, never logic: titles, speaking cues, instructions to the note writer and the questions a review asks
(D441, D358; D4 R1). This module holds the formats' validator (structure only), the loader and the lists a practice is
offered.

- load(template_id, version): one released template, validated, as a Template record; TemplateUnavailable otherwise.
- offered(category): the (id, version) pairs a practice of the category ``category`` (its Category slug, the one
  `manage.py dictation_access` reads) is offered, in picker order: its specialty's own templates, then the general set
  every category is offered (D562: "Dictation should be for all medical categories"). Gastroenterology's own two are
  revision 5's (gi.colonoscopy, gi.egd); every template is offered at its version 2 (OFFERED: repair 2's review) but
  vein.duplex, offered at its version 3 (its tables: the lead's D777, lane B's T9).
- enabled_templates(category): those templates, each validated; is_enabled(template_id, version, category).
- other_templates(template, category): the templates the category is offered other than ``template`` (what the note
  writer is told of, and what better_template may name).

**Nothing is loaded or checked at import, and there is no Django system check** (D-DB-18, V1-D-11): a registered check
runs for `manage.py check`, `migrate`, the test runner and `run_worker`, so one of Dictation's could stop CPT Studio. A
broken file fails DS-27's tests in CI instead (tests/test_dictation_library.py, tests/test_dictation_templates.py), and at
run time the loader validates a template the first time Dictation uses it, refusing inside Dictation with
TemplateUnavailable, whose words are the sentence a doctor may be shown; the rule it broke is in `.reason`, fixed words
that hold no template text.

**Released files are never edited** (SPEC 3.7, D4 R9): a change is a new version. LEDGER.json lists each released
`id@version` with the sha256 of its canonical JSON (the template's identity, which Dictation.template_sha256 records), the
sha256 of the file's bytes, and its release date; the loader refuses a file whose bytes or content do not match its row.

Four formats, every key of each required, none optional:

`dictation-template@1`, as revision 5 restricts SPEC 3.7 (gastroenterology's two released templates; unchanged):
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
-3, -8, -25; DS-D-17). A @1 template's clinician line prints "Endoscopist" (V1-D-3's endoscopist line): its format fixes
it, so its record's clinician_label is ENDOSCOPIST and its file carries no such key.

`dictation-template@3`, @2 and each question's one-click answers (FID2R-1 and FID2R-2 of Dictation's refutation round 2;
laneINT2/REVIEW-REPAIR-2.md): every fact carries `answers`, the fixed answers the doctor may give it at review - a
list, in this order and without a repeat, of `not_done` (lane N prints "<label>: not done.") and `not_applicable`
("<label>: not applicable."), possibly empty (the question is answered by typing alone). Which of them can read true is
a judgment of meaning - a choice or a value every such note has is never "not done", and a question that always
applies is never "not applicable" - so it is the template's data, decided by a reader (the templates' offline Fable
review, whose verdicts tests/test_dictation_template_review.py holds), never computed here. Structure only is checked:
`not_applicable` only for a fact with an `applies` text (DS-D-16's rule for the note writer, the same for the doctor).
@1 and @2 records carry no answers (Fact.answers None): lane N offers both on every labelled question, as it did.

`dictation-template@2`, @1 widened for every category and nothing else (D562):
- the keys of @1 and `clinician_label`, the label of the header line that prints the name to print ("Surgeon",
  "Clinician"): words only - a capital letter, then lowercase letters and single spaces;
- `specialty`: `general` (the set every category is offered) or one of the five category slugs;
- the id's first part names the specialty (ID_PREFIX: `general.`, `gi.`, `neuro.`, `ortho.`, `vein.`, `bariatric.`);
- `sedation_elsewhere` is null for a template with no sedation-time question (no fact `sedation_time`), and @1's object,
  on that fact, for one with it;
- `kind: letter` is a note that is signed and printed and never coded: `goes_to_coding` false for a letter and true for
  every other kind (SPEC 3.7); a letter's facts are of kind `letter`, every other template's `coding` or `quality`. Its
  form is the one form printed, `report`: there is no letter form, no `fixed_text` and no tidy section, so everything a
  letter prints in its sections is dictated (no greeting or closing is built for it);
- every kind ends with an optional "Additional comments" section and has a required one;
- the fixed lines name and never state: the print title, the title, each section title and each fact label are made of
  letters (any script), spaces and the marks - ( ) ' / , & only, so they hold no number of any kind, no colon or
  look-alike and no sentence's end; the clinician label is words only (above); the sedation choice's words and line
  hold no number. Characters only: no word is read here; the test that no fixed line asserts a clinical fact is
  tests/test_dictation_templates.py's.

`dictation-template@4`, @3 and its table sections (the lead's D777, below; BUILD-PLAN 3.1):
- a section's shape is `paragraphs`, `numbered` or `table`, and every section carries one more key, `table_columns`:
  `[]` unless its shape is `table`;
- a table's `table_columns` are MIN_COLUMNS to MAX_COLUMNS columns (D4's "up to five"; one column is a list, which
  `paragraphs` already prints), each `{key, title}`: its key a key (KEY_SHAPE), no two alike in the section - the value
  of a cell's `column` in the note writer's answer; its title a fixed line that names, as every @2 fixed line does (no
  number, no colon, no sentence's end: so a header never supplies a unit, a side or a count the doctor did not say), at
  most LIMITS['column_title'] characters, no two alike in the section;
- a table section's key names its table in the note writer's answer schema - an object key of the request - so it is
  never a key the request never carries (dictation.note.request.FORBIDDEN_KEYS, read through the request's own
  forbidden_keys_in);
- a finding fact belongs to a numbered section, as before: never to a table;
- a table section MAY carry `table_row` (lane B's B6b, the lead's D828 (1)): one line saying what one of its rows is,
  sent only to the labelling read of a table note's dictation (dictation.note.labels) - never to the note writer, never
  printed - text as an `instruct` is (at most LIMITS['instruct'] characters); a section that is no table carries none. A
  table without one is described to that read by its first column's title. Optional, so every @4 file released before it
  reads as it did (a released file is never edited: a table template gains the line in its next version).
Refused, each with its own reason: a table of fewer or more columns; columns on a section that is no table; a column
key or title twice in a section; a column title that does not only name, or is too long; a table key the request never
carries; a `table_row` on a section that is no table, or empty, or too long. The rows are never the template's (below).

**Table sections: the lead's D777 (lane B's BUILD-PLAN, BP-1 to BP-3, accepted).** DS-D-17 kept table sections out of
v1 because "a table cell would need sources of its own" (SPEC:2677-2678). D777 supersedes DS-D-17 for the format
`dictation-template@4` only, because that reason is met: a cell is a sentence - it has its sources, and it is located,
claimed once, listed and must-act exactly as a sentence is (dictation.note.checks holds both alike). So @4 allows a
section of shape `table` with its `table_columns`, and @1, @2 and @3 keep refusing both by name with DS-D-17's words: a
released file is never edited, so every note made in them reads as it did. A table's columns are the template's; its
rows never are - they come only from the dictation (BP-3: no default or "normal" block, SPEC:1394-1395).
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
FORMAT_2 = 'dictation-template@2'
FORMAT_3 = 'dictation-template@3'
FORMAT_4 = 'dictation-template@4'  # @3 and its table sections (D777; see the module)
FORMATS = (FORMAT, FORMAT_2, FORMAT_3, FORMAT_4)
LEDGER_FORMAT = 'dictation-template-ledger@1'

GENERAL = 'general'
# What a practice is offered, by its Category slug (provision.SPECIALTIES; D558 named the last two), in the picker's
# order; then the general set, offered to every category (D562). No template is preselected: the page's control starts
# empty (V1-D-21), so this order is only the order the choices are drawn in. Every template is offered at its version
# 2 (format @3: the questions and one-click answers of the offline Fable review, FID2R-1 and FID2R-2 of round 2;
# laneINT2/REVIEW-REPAIR-2.md); version 1 stays released, so a note made in it still loads, and is offered no more.
# Gastroenterology's row is revision 5's ENABLED (V1-D-1), at version 2. vein.duplex is offered at version 3 (format
# @4: Superficial veins and Perforator veins as tables, every other word of version 2 kept - the lead's D777; lane B's
# BUILD-PLAN 3.2, T9); its version 2 stays released, so a draft or note made in it still loads, and is offered no more
# (a write still waiting in it fails until Try again moves the dictation to version 3: dictation.note.stage).
OFFERED = {
    'gastroenterology': (('gi.colonoscopy', 2), ('gi.egd', 2)),
    'neurosurgery': (('neuro.lumbar_spine', 2), ('neuro.acdf', 2), ('neuro.cranial', 2), ('neuro.office_visit', 2)),
    'orthopedic-surgery': (('ortho.arthroscopy', 2), ('ortho.arthroplasty', 2), ('ortho.fracture_fixation', 2),
                           ('ortho.joint_injection', 2), ('ortho.office_visit', 2)),
    'vascular-surgery-vein': (('vein.consultation', 2), ('vein.duplex', 3), ('vein.thermal_ablation', 2),
                              ('vein.nonthermal_ablation', 2), ('vein.sclerotherapy', 2), ('vein.phlebectomy', 2)),
    'bariatrics-weight-loss': (('bariatric.weight_management', 2), ('bariatric.endoscopic_sleeve', 2),
                               ('bariatric.sleeve_gastrectomy', 2), ('bariatric.gastric_bypass', 2),
                               ('bariatric.follow_up', 2)),
}
GENERAL_SET = (('general.consultation', 2), ('general.follow_up', 2), ('general.procedure', 2),
               ('general.postoperative', 2), ('general.letter', 2))

UNAVAILABLE = 'This note type cannot be used right now, so nothing was changed.'

# The Dictate screen's six typed fields (V1-D-3; SPEC:312-314), in its order; the names tests/dictation_support.TYPED and
# Dictation.typed use. They are typed, never dictated, and never sent to the note writer (SPEC 3.6, "Never sent").
TYPED_FIELDS = ('patient', 'date_of_birth', 'date_of_service', 'place_of_service', 'insurance', 'referring_clinician')

TEMPLATE_KEYS = ('schema', 'id', 'version', 'specialty', 'kind', 'form', 'title', 'print_title', 'goes_to_coding',
                 'standards', 'typed_fields', 'dictate_lines', 'sedation_elsewhere', 'sections', 'facts')
TEMPLATE_KEYS_2 = TEMPLATE_KEYS + ('clinician_label',)
SECTION_KEYS = ('key', 'title', 'required', 'movable', 'shape', 'mode', 'speak', 'instruct')
SECTION_KEYS_4 = SECTION_KEYS + ('table_columns',)  # @4: every section's, [] unless a table
TABLE_ROW = 'table_row'  # @4, optional on a table section (B6b, D828 (1)): what one of its rows is, for the labelling read
COLUMN_KEYS = ('key', 'title')
FACT_KEYS = ('key', 'kind', 'scope', 'section', 'applies', 'ask', 'label', 'why')
FACT_KEYS_3 = FACT_KEYS + ('answers',)
# @3's one-click answers, in the one order a fact lists them (lane N's ANSWER_NOT_DONE and ANSWER_NOT_APPLICABLE)
NOT_DONE, NOT_APPLICABLE = 'not_done', 'not_applicable'
ANSWERS = (NOT_DONE, NOT_APPLICABLE)
ELSEWHERE_KEYS = ('fact', 'choice', 'line')
LEDGER_KEYS = ('schema', 'released')
LEDGER_ROW_KEYS = ('template', 'file', 'sha256', 'file_sha256', 'released')

SPECIALTIES = ('gastroenterology',)  # @1's
SPECIALTIES_2 = (GENERAL, 'gastroenterology', 'neurosurgery', 'orthopedic-surgery', 'vascular-surgery-vein',
                 'bariatrics-weight-loss')
FOLDERS = SPECIALTIES_2  # the library's folders: one per specialty a template may name
ID_PREFIX = {GENERAL: 'general', 'gastroenterology': 'gi', 'neurosurgery': 'neuro', 'orthopedic-surgery': 'ortho',
             'vascular-surgery-vein': 'vein', 'bariatrics-weight-loss': 'bariatric'}
KINDS = ('procedure', 'visit')
KINDS_2 = ('procedure', 'visit', 'letter')
LETTER = 'letter'
FORMS = ('report',)
SHAPES = ('paragraphs', 'numbered')
TABLE = 'table'
SHAPES_4 = SHAPES + (TABLE,)
# @4's table: two to five columns (D4's "up to five"; a single column is a list, which `paragraphs` already prints)
MIN_COLUMNS, MAX_COLUMNS = 2, 5
MODES = ('exact',)
FACT_KINDS = ('coding', 'quality')
FACT_KINDS_2 = ('coding', 'quality', 'letter')
SCOPES = ('note', 'finding')
DICTATE_LINES = 2
ADDITIONAL_TITLE = 'Additional comments'
# The clinician line's label of a @1 template: V1-D-3's endoscopist line (the format fixes it; see the module).
ENDOSCOPIST = 'Endoscopist'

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
# @2 keeps every one of them out but the letter kind (see the module).
NOT_IN_V2_KEYS = {
    'fixed_text': 'fixed_text is not built: a letter is dictated whole, its greeting and closing included (@2)',
    'alt_titles': NOT_IN_V1_KEYS['alt_titles'],
    'parts': NOT_IN_V1_KEYS['parts'],
    'part': NOT_IN_V1_KEYS['part'],
    'groups': NOT_IN_V1_KEYS['groups'],
    'table_columns': NOT_IN_V1_KEYS['table_columns'],
    'composes': NOT_IN_V1_KEYS['composes'],
}
NOT_IN_V2_VALUES = {
    ('form', 'letter'): 'form letter: there is one printed form, so a letter prints in the report form (@2)',
    ('mode', 'tidy'): NOT_IN_V1_VALUES[('mode', 'tidy')],
    ('shape', 'by_organ'): 'shape by_organ: no organ headings in v1 (V1-D-8)',
    ('shape', 'table'): NOT_IN_V1_VALUES[('shape', 'table')],
}
# @4 keeps every one of @2's out but the table and its columns: DS-D-17 superseded for @4 only (D777; see the module)
NOT_IN_V4_KEYS = {key: reason for key, reason in NOT_IN_V2_KEYS.items() if key != 'table_columns'}
NOT_IN_V4_VALUES = {pair: reason for pair, reason in NOT_IN_V2_VALUES.items() if pair != ('shape', TABLE)}

LIMITS = {'id': 60, 'title': 40, 'print_title': 60, 'standard': 40, 'key': 40, 'section_title': 60, 'speak': 120,
          'instruct': 600, 'applies': 200, 'ask': 160, 'label': 40, 'why': 200, 'dictate_line': 160, 'choice': 160,
          'line': 160, 'clinician_label': 40, 'column_title': 30}
MAX_FILE_BYTES = 256 * 1024
MAX_VERSION = 999
ID_SHAPE = re.compile(r'[a-z]+(\.[a-z_]+)+\Z')
KEY_SHAPE = re.compile(r'[a-z][a-z_]*\Z')
STANDARD_SHAPE = re.compile(r'[A-Z][A-Z0-9.-]*\Z')
DATE_SHAPE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}\Z')
SHA_SHAPE = re.compile(r'[0-9a-f]{64}\Z')
# @2's clinician label: words only, so the header line it labels names a role and can state nothing.
LABEL_SHAPE = re.compile(r'[A-Z][a-z]+( [a-z]+)*\Z')
# @2's fixed lines: a title, a label or the print title is made of letters (any script), spaces and these marks only -
# so it holds no number of any kind (a count, a dose, a time or a size: decimal, superscript, fraction or roman), no
# colon or look-alike (which would make a name a statement), and no sentence's end
NAME_MARKS = frozenset(" -()'/,&")
COLONS = frozenset(':\uff1a\u2236\ufe55\ufe13\ua789\u02d0')  # the colon and its look-alikes
SENTENCE_ENDS = ('.', '?', '!')
# the sedation answer's key: V1-D-26's third answer is offered on this one fact (dictation.note.checks.SEDATION_TIME)
SEDATION_TIME = 'sedation_time'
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
class _Rules:
    """One format's allowed sets and its named refusals."""
    template_keys: tuple
    specialties: tuple
    kinds: tuple
    fact_kinds: tuple
    not_in_keys: dict
    not_in_values: dict
    fact_keys: tuple = FACT_KEYS
    section_keys: tuple = SECTION_KEYS
    shapes: tuple = SHAPES


RULES = {
    FORMAT: _Rules(TEMPLATE_KEYS, SPECIALTIES, KINDS, FACT_KINDS, NOT_IN_V1_KEYS, NOT_IN_V1_VALUES),
    FORMAT_2: _Rules(TEMPLATE_KEYS_2, SPECIALTIES_2, KINDS_2, FACT_KINDS_2, NOT_IN_V2_KEYS, NOT_IN_V2_VALUES),
    FORMAT_3: _Rules(TEMPLATE_KEYS_2, SPECIALTIES_2, KINDS_2, FACT_KINDS_2, NOT_IN_V2_KEYS, NOT_IN_V2_VALUES,
                     FACT_KEYS_3),
    FORMAT_4: _Rules(TEMPLATE_KEYS_2, SPECIALTIES_2, KINDS_2, FACT_KINDS_2, NOT_IN_V4_KEYS, NOT_IN_V4_VALUES,
                     FACT_KEYS_3, SECTION_KEYS_4, SHAPES_4),
}


@dataclass(frozen=True)
class Column:
    """A column of a table section (@4): its key - the value of a cell's `column` in the note writer's answer - and its
    title, a fixed line that names what the cells under it hold."""
    key: str
    title: str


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
    # @4's columns of a table section (Column records, in order); () for every other section and every @1-@3 record
    table_columns: tuple = ()
    # @4's optional line of a table section saying what one of its rows is (B6b, D828 (1)); '' when it carries none
    table_row: str = ''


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
    # @3's one-click answers (a tuple of ANSWERS); None for a @1 or @2 record, whose labelled questions take both
    answers: tuple | None = None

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
    sedation_elsewhere: SedationElsewhere | None  # None: a @2 template with no sedation-time question
    sections: tuple
    facts: tuple
    _canonical: bytes
    format: str = FORMAT
    clinician_label: str = ENDOSCOPIST  # the clinician line's label: @2's own; ENDOSCOPIST for every @1 template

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


def _object(value, keys, where, not_in=None):
    """``value`` as an object holding exactly ``keys``: a key its format takes out (``not_in``, @1's by default) is
    refused with its reason, then any other unknown key, then any missing one."""
    not_in = NOT_IN_V1_KEYS if not_in is None else not_in
    if not isinstance(value, dict):
        raise TemplateRefused(f'{where} is not an object')
    for key in value:
        if key in not_in and key not in keys:
            raise TemplateRefused(f'{where} has {key!r}: {not_in[key]}')
    unknown = [key for key in value if key not in keys]
    if unknown:
        raise TemplateRefused(f'{where} has an unknown key {unknown[0]!r}')
    missing = [key for key in keys if key not in value]
    if missing:
        raise TemplateRefused(f'{where} lacks the key {missing[0]!r}')
    return value


def _choice(value, allowed, name, where, not_in=None):
    not_in = NOT_IN_V1_VALUES if not_in is None else not_in
    if isinstance(value, str) and (name, value) in not_in:
        raise TemplateRefused(f'{where} has {not_in[(name, value)]}')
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


def _numeric(character) -> bool:
    return unicodedata.category(character).startswith('N')


def _names_only(value, where):
    """@2's rule for a fixed line that names: letters, spaces and NAME_MARKS only - so no number of any kind, no colon
    or look-alike, and no sentence's end or other mark (see the module). Each rule is read over the whole line, in this
    order, so a refusal names the rule broken."""
    if any(_numeric(character) for character in value):
        raise TemplateRefused(f'{where} holds a digit: a fixed line names, it never counts or measures (@2)')
    if any(character in COLONS for character in value):
        raise TemplateRefused(f'{where} holds a colon: a fixed line names, it never states (@2)')
    if any(character in SENTENCE_ENDS or (unicodedata.category(character) in ('Po', 'Pe', 'Pf')
                                          and character not in NAME_MARKS) for character in value):
        raise TemplateRefused(f'{where} ends as a sentence or holds a mark a name does not: a fixed line names, it '
                              f'never states (@2)')
    for character in value:
        if not (character.isalpha() or character in NAME_MARKS):
            raise TemplateRefused(f'{where} holds the character U+{ord(character):04X}: a fixed line is letters, '
                                  f'spaces and {"".join(sorted(NAME_MARKS - {" "}))} only (@2)')
    return value


def _answers(fact, where) -> tuple:
    """@3's `answers` of ``fact``: a list of ANSWERS in their order, no repeat; `not_applicable` only with an applies
    text. Structure only: which answers can read true for a question is its reviewer's judgment (see the module)."""
    answers = fact['answers']
    if not isinstance(answers, list) or any(not isinstance(answer, str) for answer in answers):
        raise TemplateRefused(f'{where}.answers is not a list of the one-click answers')
    for answer in answers:
        if answer not in ANSWERS:
            raise TemplateRefused(f'{where}.answers names {answer!r}, not one of {", ".join(ANSWERS)}')
    if answers != [answer for answer in ANSWERS if answer in answers]:
        raise TemplateRefused(f'{where}.answers repeats an answer or lists them out of order ({", ".join(ANSWERS)})')
    if NOT_APPLICABLE in answers and not fact['applies']:
        raise TemplateRefused(f'{where}.answers offers not_applicable on a question with no applies text: a question '
                              f'that always applies is never not applicable (DS-D-16)')
    return tuple(answers)


def _columns(section, where) -> None:
    """@4's `table_columns` of ``section`` (its keys already checked): `[]` unless its shape is `table`; a table's are
    MIN_COLUMNS to MAX_COLUMNS columns, each exactly {key, title} - its key a key, no two alike in the section; its title
    a fixed line that names (_names_only), at most LIMITS['column_title'] characters, no two alike in the section - and
    the table's own key one the note writer's request may carry (_table_key). Structure only (see the module)."""
    columns = section['table_columns']
    if not isinstance(columns, list):
        raise TemplateRefused(f'{where}.table_columns is not a list of columns')
    if section['shape'] != TABLE:
        if columns:
            raise TemplateRefused(f'{where} has table_columns, and its shape is {section["shape"]}: only a table '
                                  f'section has columns (@4)')
        return
    if not MIN_COLUMNS <= len(columns) <= MAX_COLUMNS:
        raise TemplateRefused(f'{where}.table_columns holds {len(columns)}: a table has {MIN_COLUMNS} to {MAX_COLUMNS} '
                              f'columns (@4)')
    keys, titles = [], []
    for index, column in enumerate(columns):
        at = f'{where}.table_columns[{index}]'
        _object(column, COLUMN_KEYS, at, {})
        key = _key(column['key'], f'{at}.key')
        if key in keys:
            raise TemplateRefused(f'two columns of {where} have the key {key!r}')
        title = _names_only(_text(column['title'], 'column_title', f'{at}.title'), f'{at}.title')
        if title in titles:
            raise TemplateRefused(f'two columns of {where} have one title')
        keys.append(key)
        titles.append(title)
    _table_key(section['key'], where)


def _table_key(key, where) -> None:
    """A table section's key names its table in the note writer's answer schema - an object key of the request
    (dictation.note.schema's `tables`) - so it is never a key the request never carries: the request's own list, read
    through its own forbidden_keys_in (one list, one reading). Imported here, when a table is read, so that importing
    the library still loads nothing (D-DB-18)."""
    from dictation.note.request import forbidden_keys_in

    if forbidden_keys_in({key: ''}):
        raise TemplateRefused(f'{where}.key {key!r} is a key the note writer\'s request never carries, and a table '
                              f'section\'s key names its table in the answer schema (@4)')


def validate(data) -> None:
    """Refuse ``data`` (a parsed template) unless it is a valid `dictation-template@1`, `@2`, `@3` or `@4` (see the
    module); raises TemplateRefused naming the first rule broken. Structure only: no clinical word is read."""
    schema = data.get('schema') if isinstance(data, dict) else None
    fourth = schema == FORMAT_4
    third = schema == FORMAT_3 or fourth  # @4 is @3 and its table sections: every @3 rule holds for it
    second = schema == FORMAT_2 or third  # @3 is @2 and its questions' answers: every @2 rule holds for it
    rules = RULES[schema if second else FORMAT]
    _object(data, rules.template_keys, 'the template', rules.not_in_keys)
    _walk_text(data, 'the template')
    if data['schema'] not in FORMATS:
        raise TemplateRefused(f'the template\'s schema is not {FORMAT}, {FORMAT_2}, {FORMAT_3} or {FORMAT_4}')
    if not isinstance(data['id'], str) or not ID_SHAPE.match(data['id']) or len(data['id']) > LIMITS['id']:
        raise TemplateRefused('the template\'s id is not of the form specialty.name')
    if type(data['version']) is not int or not 1 <= data['version'] <= MAX_VERSION:
        raise TemplateRefused(f'the template\'s version is not a whole number from 1 to {MAX_VERSION}')
    specialty = _choice(data['specialty'], rules.specialties, 'specialty', 'the template', rules.not_in_values)
    if second and data['id'].split('.')[0] != ID_PREFIX[specialty]:
        raise TemplateRefused(f'the template\'s id does not start with {ID_PREFIX[specialty]}., its specialty\'s prefix')
    kind = _choice(data['kind'], rules.kinds, 'kind', 'the template', rules.not_in_values)
    _choice(data['form'], FORMS, 'form', 'the template', rules.not_in_values)
    _text(data['title'], 'title', 'the template\'s title')
    _text(data['print_title'], 'print_title', 'the template\'s print_title')
    if second:
        _names_only(data['title'], 'the template\'s title')
        _names_only(data['print_title'], 'the template\'s print_title')
        if kind == LETTER and data['goes_to_coding'] is not False:
            raise TemplateRefused('the template\'s goes_to_coding is not false: a letter is never coded (SPEC 3.7)')
        if kind != LETTER and data['goes_to_coding'] is not True:
            raise TemplateRefused('the template\'s goes_to_coding is not true: every note but a letter is coded')
        label = _text(data['clinician_label'], 'clinician_label', 'the template\'s clinician_label')
        if not LABEL_SHAPE.match(label):
            raise TemplateRefused('the template\'s clinician_label is not a label of words (a capital, then lowercase '
                                  'letters and single spaces)')
    elif data['goes_to_coding'] is not True:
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
        has_row = fourth and isinstance(section, dict) and TABLE_ROW in section
        _object(section, rules.section_keys + ((TABLE_ROW,) if has_row else ()), where, rules.not_in_keys)
        key = _key(section['key'], f'{where}.key')
        if key in section_shapes:
            raise TemplateRefused(f'two sections have the key {key!r}')
        _text(section['title'], 'section_title', f'{where}.title')
        if second:
            _names_only(section['title'], f'{where}.title')
        _flag(section['required'], f'{where}.required')
        _flag(section['movable'], f'{where}.movable')
        section_shapes[key] = _choice(section['shape'], rules.shapes, 'shape', where, rules.not_in_values)
        _choice(section['mode'], MODES, 'mode', where, rules.not_in_values)
        _text(section['speak'], 'speak', f'{where}.speak')
        _text(section['instruct'], 'instruct', f'{where}.instruct')
        if fourth:
            _columns(section, where)
        if has_row:  # B6b (D828 (1)): what one row of a table is, said only to the labelling read
            if section['shape'] != TABLE:
                raise TemplateRefused(f'{where} has table_row, and its shape is {section["shape"]}: only a table '
                                      f'section says what one of its rows is (@4)')
            _text(section[TABLE_ROW], 'instruct', f'{where}.table_row')
    if kind in rules.kinds:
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
        _object(fact, rules.fact_keys, where, rules.not_in_keys)
        key = _key(fact['key'], f'{where}.key')
        if key in fact_scopes:
            raise TemplateRefused(f'two facts have the key {key!r}')
        if not second and fact['kind'] == 'letter':
            raise TemplateRefused(f'{where} has kind letter: letters are not in v1 (V1-D-1)')
        fact_kind = _choice(fact['kind'], rules.fact_kinds, 'kind', where, rules.not_in_values)
        if second and (fact_kind == LETTER) != (kind == LETTER):
            raise TemplateRefused(f'{where} has kind {fact_kind}: a letter\'s facts are of kind letter, and only a '
                                  f'letter\'s (@2)')
        scope = _choice(fact['scope'], SCOPES, 'scope', where, rules.not_in_values)
        section_key = fact['section']
        if section_key not in section_shapes:
            raise TemplateRefused(f'{where} names a section the template does not have: {section_key!r}')
        if scope == 'finding' and section_shapes[section_key] != 'numbered':
            raise TemplateRefused(f'{where} is a finding fact outside a numbered section')
        _text(fact['applies'], 'applies', f'{where}.applies', may_be_empty=True)
        _text(fact['ask'], 'ask', f'{where}.ask')
        _text(fact['label'], 'label', f'{where}.label')
        if second:
            _names_only(fact['label'], f'{where}.label')
        _text(fact['why'], 'why', f'{where}.why')
        if third:
            _answers(fact, where)
        fact_scopes[key] = (scope, section_key)

    if second and (data['sedation_elsewhere'] is None) == (SEDATION_TIME in fact_scopes):
        raise TemplateRefused('a @2 template carries sedation_elsewhere exactly when it asks the sedation time: '
                              f'its fact {SEDATION_TIME!r} (V1-D-26)')
    if second and data['sedation_elsewhere'] is None:
        return
    elsewhere = _object(data['sedation_elsewhere'], ELSEWHERE_KEYS, 'sedation_elsewhere', rules.not_in_keys)
    named = elsewhere['fact']
    if named not in fact_scopes:
        raise TemplateRefused('sedation_elsewhere names a fact the template does not have')
    if fact_scopes[named][0] != 'note':
        raise TemplateRefused('sedation_elsewhere names a finding fact; its line fills a section (V1-D-26)')
    _text(elsewhere['choice'], 'choice', 'sedation_elsewhere.choice')
    _text(elsewhere['line'], 'line', 'sedation_elsewhere.line')
    if elsewhere['choice'] == elsewhere['line']:
        raise TemplateRefused('sedation_elsewhere\'s choice and line are the same words')
    if second:
        if named != SEDATION_TIME:
            raise TemplateRefused(f'sedation_elsewhere names a fact other than {SEDATION_TIME!r}, the one it is '
                                  f'offered on (V1-D-26)')
        for name in ('choice', 'line'):
            if any(_numeric(character) for character in elsewhere[name]):
                raise TemplateRefused(f'sedation_elsewhere.{name} holds a digit: a fixed line never counts or measures '
                                      f'(@2)')


def build(data, digest: str) -> Template:
    """The Template record of validated ``data`` whose canonical sha256 is ``digest``."""
    elsewhere = data['sedation_elsewhere']
    second = data['schema'] in (FORMAT_2, FORMAT_3, FORMAT_4)
    third = data['schema'] in (FORMAT_3, FORMAT_4)
    fourth = data['schema'] == FORMAT_4
    return Template(
        id=data['id'], version=data['version'], sha256=digest, specialty=data['specialty'], kind=data['kind'],
        form=data['form'], title=data['title'], print_title=data['print_title'],
        goes_to_coding=data['goes_to_coding'], standards=tuple(data['standards']),
        typed_fields=tuple(data['typed_fields']), dictate_lines=tuple(data['dictate_lines']),
        sedation_elsewhere=None if elsewhere is None else SedationElsewhere(
            fact=elsewhere['fact'], choice=elsewhere['choice'], line=elsewhere['line']),
        sections=tuple(Section(**{key: section[key] for key in SECTION_KEYS},
                               table_columns=tuple(Column(key=column['key'], title=column['title'])
                                                   for column in section['table_columns']) if fourth else (),
                               table_row=section.get(TABLE_ROW, '') if fourth else '')
                       for section in data['sections']),
        facts=tuple(Fact(**{key: fact[key] for key in FACT_KEYS}, answers=tuple(fact['answers']) if third else None)
                    for fact in data['facts']),
        _canonical=canonical(data), format=data['schema'],
        clinician_label=data['clinician_label'] if second else ENDOSCOPIST)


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
        if (len(parts) != 2 or parts[0] not in FOLDERS or parts[1] != f'{ref}.json'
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


def offered(category) -> tuple:
    """The (id, version) pairs a practice is offered, in picker order: the own templates (OFFERED) of each specialty it
    codes - ``category`` its Category slug, or every specialty it holds, in order (dictation.access.specialties, which
    is studio.specialty.held: D572, DESIGN 9.3 (b) - a practice of several specialties is offered each one's own) -
    then the general set (GENERAL_SET), which every practice is offered. A specialty with no row of its own adds none.
    TemplateUnavailable when no category is given: no list is guessed for a practice the caller could not name."""
    slugs = [category] if isinstance(category, str) else list(category) if isinstance(category, (list, tuple)) else []
    if not slugs or not all(isinstance(slug, str) and slug for slug in slugs):
        raise TemplateUnavailable('no practice category was given')
    own = []
    for slug in slugs:
        own.extend(pair for pair in OFFERED.get(slug, ()) if pair not in own)
    return tuple(own) + GENERAL_SET


def current(template_id):
    """The (id, version) of ``template_id`` the library offers now - in its specialty's row (OFFERED) or the general
    set - or None for an id no row names. Read for a dictation that already holds the note type (D640 (1): an operator's
    specialty change never stops a dictation already started - DESIGN 3.4), never through a practice's specialties."""
    return next((pair for pairs in (*OFFERED.values(), GENERAL_SET) for pair in pairs if pair[0] == template_id), None)


def is_current(template_id, version) -> bool:
    """Whether ``template_id`` at ``version`` is the version the library offers now (current): a retired version is not
    (its Try again moves the dictation to the current one)."""
    return current(template_id) == (template_id, version)


def current_record(template_id):
    """The validated record of ``template_id``'s current version (current), or None when no row names it or it cannot
    be used."""
    pair = current(template_id)
    if pair is None:
        return None
    try:
        return load(*pair)
    except TemplateUnavailable:
        return None


def enabled_templates(category) -> tuple:
    """The templates ``category`` is offered, in picker order (offered), each validated; TemplateUnavailable when any of
    them cannot be used, so no screen offers a list with one silently missing."""
    return tuple(load(template_id, version) for template_id, version in offered(category))


def is_enabled(template_id, version, category) -> bool:
    """Whether ``template_id`` at ``version`` is offered to ``category``; False for a category no list is made for."""
    try:
        return (template_id, version) in offered(category)
    except TemplateUnavailable:
        return False


def other_templates(template: Template, category) -> tuple:
    """The templates ``category`` is offered other than ``template`` (another id), in picker order: the ones the note
    writer is told of and the only ones its better_template may name (SPEC:1191 as revision 5 amends it)."""
    return tuple(other for other in enabled_templates(category) if other.id != template.id)
