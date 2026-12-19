"""The ICD-10-CM Alphabetic Index compiled, for the second check (D1113, D1118; D592's returning lookup).

D1113's finding: a reader and a checker released M17.9 "Osteoarthritis of knee, unspecified" for osteoarthritis of the
right knee, each saying the Index's default for knee osteoarthritis is M17.9. CMS's Index reads Osteoarthritis M19.90 -
knee M17.9 - unilateral M17.1-: a documented side leads past the default to M17.11. The class: an Index default taken
where a documented subterm leads further. Since release 4.1 the checker is given the Guidelines and the Tabular List's
notes but no Index line: the earlier lookup (the reader naming an entry, the module walking to it by its words) was
deferred by the lead's D592 after its refutation (wf_cd610696-393) found wrong main terms, cross-references followed
into the wrong index or table row, and present entries called absent (RET-1 to RET-6). This module is D1118's design,
read in the other direction - from a code to the Index lines that name it - and it decides nothing.

THE COMPILED INDEX (compile_members). CMS's four Index files of a release's Table-and-Index archive - the Index to
Diseases and Injuries, the External Cause of Injuries Index, the Table of Neoplasms and the Table of Drugs and Chemicals
- become one tree of lines, with no model and no network. Each line is one mainTerm or term element in document order,
its id the book's letter and its place (I1, I2, ..., E1, ..., N1, ..., D1, ...), with its parent, its depth, its title
as CMS writes it (its nonessential modifiers in their parentheses: ``title``; without them: ``essential``), its code,
manifestation code, see-category and see-subcategory as written, and - in the two tables - its cells, each column named
by the table's own heading. Every cross-reference (see, see also) is resolved when the Index is compiled (_Resolver), to
one target or to none:
  - 'line': its words name one line - the main term by its title or the comma part of a title that names it ("Gout" the
    entry "Gout, gouty", "Hyperlipidemia" the entry "Hyperlipemia, hyperlipidemia"), then each subterm by its title, a
    title written with commas matched whole ("femur, femoral" is one subterm, never two); in a table its words may also
    name a column ("Neoplasm, brain, malignant secondary": the row "brain NEC", column Malignant Secondary);
  - 'by': its words name a line, or a table and column, and then leave the rest to the coder ("by site", "by type of
    vehicle"): the line (or table) named before them, the rest kept as written;
  - 'book': it names a whole book ("Table of Drugs and Chemicals", "Table of Neoplasms");
  - 'words': nothing to follow - "condition", or codes named by words ("E08-E13 with .3-"): CMS's words alone;
  - 'unresolved' or 'ambiguous': its words name no line, or more than one once the rules below are applied - kept as
    CMS's words, never followed: no target is ever guessed (D592's RET-1 to RET-4).
A reference is looked for in its own book, but one that names another ("Table of Drugs and Chemicals, ...", "Table of
Neoplasms, ...", "Index to Diseases and Injuries, ...", "Index to External Causes of Injury, ...") is looked for there,
and "Neoplasm, ..." in the Table of Neoplasms (RET-3, RET-4): an External Cause Index reference never lands in the Index
to Diseases unless it names it. Where its words name several lines, each way of naming is scored at each level (_names: a
whole title before the word's own entry, before a qualified entry's first words, before a later comma part, before a
title's first words alone; a level a reference joins to the next with a space - "upper limb" for "upper" then "limb", or
"limb" then "upper" - costs more; a column named in words is a step of its own) and the choice is made level by level
(_Resolver._choose): at each level the lines named most closely are kept, and at the main term's level, when more than
one is, the referring line's own main term ("Fracture, traumatic - hip - see Fracture, femur, neck" lands in Fracture,
traumatic, never Fracture, pathological: RET-1); two lines still kept at a level are a choice the words do not make, so
the reference is 'ambiguous' whatever lies below them ("Broken - back - see Fracture, vertebra": traumatic's "vertebra,
vertebral" and pathological's "vertebra" are named by the same first words). A reference never names its own line.

THE CODE-TO-LINES MAP (``codes``). Every code the Index writes (a line's code and manifestation code, a table's cells)
read as the Tabular List's code it names: dots out, a trailing dash out ("M17.1-" names the subcategory M17.1). A code
the Tabular List does not hold is kept in ``uncovered`` (CMS's own defects: FY2027's Index writes "Z15.08" and five
malformed manifestation codes - the coverage tests name them). lines_for(code) gives the lines that name a code, or -
when none names it - the lines that name the nearest code above it in the Tabular List's chain (M17.11: no line names
it; "unilateral M17.1-" names M17.1), never a code below or beside it.

DETERMINISTIC AND PINNED. The compiled tree is written canonically (Compiled.canonical: JSON, keys sorted) and its
sha256 compared with COMPILED's pin for the archive it was compiled from, so a change to this module that moves what is
compiled - or another archive - is refused, never given (studio.reference.icd10cm_official._read).

Facts, never rules (D358, D568): nothing here reads a note or a reader's words, holds, drops, adds or changes a line; it
retrieves the Index's own lines for a code, and studio.reference.icd10cm_official gives them to the checker.
"""
from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from typing import Optional

# The Index files of a Table-and-Index archive, in the order they are compiled: (book - its members' kind -, the letter
# its line ids begin with, its name as CMS titles it)
BOOKS = (('index', 'I', 'Index to Diseases and Injuries'),
         ('eindex', 'E', 'External Cause of Injuries Index'),
         ('neoplasm', 'N', 'Table of Neoplasms'),
         ('drug', 'D', 'Table of Drugs and Chemicals'))
BOOK_NAMES = {book: name for book, _letter, name in BOOKS}
MEMBER = 'Table and Index/icd10cm_{kind}_{year}.xml'
# A reference that names a book, by the words it begins with (lower case), and the book it names
NAMED_BOOKS = (('table of drugs and chemicals', 'drug'), ('table of drugs and biologicals', 'drug'),
               ('table of neoplasms', 'neoplasm'), ('index to diseases and injuries', 'index'),
               ('index to disease', 'index'), ('index to external causes of injury', 'eindex'),
               ('index to external causes', 'eindex'))
# A table's columns as a reference's words name them (lower case), and the column each names: the Table of Neoplasms'
# heading (2 Malignant Primary, 3 Malignant Secondary, 4 Ca in situ, 5 Benign, 6 Uncertain Behavior, 7 Unspecified
# Behavior) and the Table of Drugs and Chemicals' two columns a word names alone (6 Adverse effect, 7 Underdosing; its
# four poisoning columns are named by intent, so "poisoning" names none)
COLUMNS = {'neoplasm': {'malignant': 2, 'malignant primary': 2, 'primary malignant': 2, 'malignant secondary': 3,
                        'secondary': 3, 'secondary malignant': 3, 'ca in situ': 4, 'in situ': 4,
                        'carcinoma in situ': 4, 'benign': 5, 'uncertain behavior': 6, 'uncertain': 6,
                        'unspecified behavior': 7},
           'drug': {'adverse effect': 6, 'underdosing': 7}}
# A reference whose words name no line: the condition itself ("see also condition"), a subcategory or category named in
# words, or codes ("E08-E13 with .3-", "categories O03-O04", "W00-X58 with 7th character S")
GENERIC = re.compile(r'(?:specific |specified )?(?:condition|type of)\b.*|(?:sub)?categor(?:y|ies)\b.*'
                     r'|[a-z][0-9]{2}\b.*', re.IGNORECASE)
# What the code-to-lines map reads as no code: a table's empty cells
NO_CODE = ('--', '-', '')
# The compiled tree's sha256 for each pinned Table-and-Index archive (studio.reference.icd10cm_official.TABLES' sha256):
# a compiled tree whose canonical form is not its archive's pin is never given (icd10cm_official._read)
COMPILED = {
    '37baa476323714be16f95c9b2c96812bf6f3623d9f15188866e584dc529b0298':  # FY2027
        '85ec858bba0e5efffb625d2037f08077a51f0d69d9249ab5699d417fb025f9cf',
    'abfc45a54e4edc215cbaa2f0d18b30112db2bf9141857c9f8902390a495e6696':  # FY2026-October
        'ff9e3fd4d088dcd615073436853b458da698ed19513df658fb2631269cc4ac81',
    'c623e47143c156d1427fe7cd2bee7ac1ae6994bdd2196b9ec27d4a3219bcfd48':  # FY2026-April
        '1db6e288248e666b75c8d05410bb879de6da28cd97a6f190a12c5f0152b5e857',
}

_PARENS = re.compile(r'\([^()]*\)')
_SPACE = re.compile(r'\s+')
_NEC = re.compile(r'\b(?:NEC|NOS)\b', re.IGNORECASE)


def _norm(text: str) -> str:
    """``text`` as names are compared: lower case, one space, the straight apostrophe, no comma or space at its ends."""
    return _SPACE.sub(' ', (text or '').replace('\u2019', "'").lower()).strip(' ,;')


def _unparenthesized(text: str) -> str:
    """``text`` with every parenthesized part taken out, the nested ones too ("(lower jaw (bone))")."""
    previous = None
    while previous != text:
        previous, text = text, _PARENS.sub(' ', text)
    return text


def _variants(text: str) -> set:
    """The forms a name is matched in: as written, without its parenthesized parts, and either without a "NEC" or "NOS"
    word ("brain NEC" is named "brain", "skin NOS" "skin")."""
    found = {_norm(text), _norm(_unparenthesized(text))}
    found |= {_norm(_NEC.sub(' ', form)) for form in list(found)}
    found.discard('')
    return found


# How closely a reference's words name a line, added up along its path; the least total wins (_Resolver.resolve)
WHOLE, OWN_WORD, FIRST_WORDS, A_PART, LEADING_WORDS, JOINED = 0, 1, 2, 3, 4, 2


def _names(line, main: bool) -> dict:
    """{name: its score} a line is named by: its whole title (WHOLE); where its essential words are comma parts, the
    first - the word's own entry (OWN_WORD) when every later part is a form of it ("Gout, gouty", "Disease, diseased",
    "Hyperlipemia, hyperlipidemia"), else a qualified entry's first words (FIRST_WORDS: "Fracture" of "Fracture,
    traumatic"), as are the runs of parts from the first ("Findings, abnormal" of "Findings, abnormal, inconclusive,
    without diagnosis") -, and each later part alone (A_PART: "hyperlipidemia", "femoral" of "femur, femoral"), or - for
    a main term - its later parts in order after the first ("Findings, abnormal, without diagnosis"). A part that begins
    "by " (a coder's choice: "by site") names nothing."""
    parts = [part.strip() for part in line.essential.split(',') if part.strip()]
    found = {}

    def add(text, score):
        for name in _variants(text):
            if score < found.get(name, 99):
                found[name] = score
    add(line.essential, WHOLE)
    add(line.title, WHOLE)
    if len(parts) > 1:
        stem = _norm(parts[0])[:4]
        own = len(stem) == 4 and all(_norm(part).startswith(stem) for part in parts[1:])
        add(parts[0], OWN_WORD if own else FIRST_WORDS)
        for end in range(2, len(parts)):
            add(', '.join(parts[:end]), FIRST_WORDS)
        usable = [part for part in parts[1:] if not _norm(part).startswith('by ')]
        for part in usable:
            add(part, A_PART)
        if main and len(usable) <= 5:
            for chosen in range(1, 2 ** len(usable)):
                add(', '.join([parts[0]] + [part for bit, part in enumerate(usable) if chosen >> bit & 1]), A_PART)
    return found


def _words(element) -> str:
    return ' '.join(''.join(element.itertext()).split())


def _title(element) -> tuple:
    """(title, essential) of a mainTerm or term: its title as CMS writes it, each nonessential modifier in its place
    after a space, and its essential words alone (the modifiers out)."""
    title = element.find('title')
    if title is None:
        return '', ''
    full, essential = [title.text or ''], [title.text or '']
    for child in title:
        words = _words(child)
        if child.tag == 'nemod':
            full.append(f' {words}')
        else:
            full.append(words)
            essential.append(words)
        full.append(child.tail or '')
        essential.append(child.tail or '')
    return _clean(full), _clean(essential)


def _clean(parts) -> str:
    return _SPACE.sub(' ', ''.join(parts)).replace(' ,', ',').strip()


class Line:
    """One mainTerm or term of a book: its id, book, parent id (None for a main term), depth (0 for a main term), title
    and essential words, code, manifestation code, see-category and see-subcategory as written ('' when none), cells
    ((column, code as written), the empty ones out), references (Ref), children's ids in CMS's order, and its main
    term's id."""
    __slots__ = ('id', 'book', 'parent', 'depth', 'title', 'essential', 'code', 'manif', 'seecat', 'subcat', 'cells',
                 'refs', 'children', 'main')

    def __init__(self, id, book, parent, depth, title, essential, code, manif, seecat, subcat, cells, main):
        self.id, self.book, self.parent, self.depth = id, book, parent, depth
        self.title, self.essential, self.code, self.manif = title, essential, code, manif
        self.seecat, self.subcat, self.cells, self.main = seecat, subcat, cells, main
        self.refs, self.children = [], []

    def canonical(self) -> list:
        return [self.id, self.parent, self.depth, self.title, self.essential, self.code, self.manif, self.seecat,
                self.subcat, [list(cell) for cell in self.cells], [ref.canonical() for ref in self.refs],
                list(self.children)]


class Ref:
    """One cross-reference of a line: its kind ('see' or 'seeAlso'), CMS's words, how it resolved (STATUSES), the book
    it was looked for in, its target line's id ('' when none), the column it names (0 when none), the words it leaves
    to the coder ("by site": '' when none), how many lines it could name ('ambiguous') and its score (the least)."""
    __slots__ = ('kind', 'words', 'status', 'book', 'target', 'column', 'rest', 'candidates', 'score')

    def __init__(self, kind, words, status, book='', target='', column=0, rest='', candidates=0, score=0):
        self.kind, self.words, self.status, self.book = kind, words, status, book
        self.target, self.column, self.rest, self.candidates = target, column, rest, candidates
        self.score = score

    def canonical(self) -> list:
        return [self.kind, self.words, self.status, self.book, self.target, self.column, self.rest, self.candidates,
                self.score]


STATUSES = ('line', 'by', 'book', 'words', 'unresolved', 'ambiguous')


class Compiled:
    """A release's compiled Index: ``lines`` {id: Line}; ``mains`` {book: [main term ids]}; ``headings`` {book:
    {column: CMS's heading}} of the two tables; ``codes`` {Tabular code, dots out: [(line id, column)]} (column 0 for a
    line's own code, -1 for its manifestation code, else the table's column); ``uncovered`` [(line id, the code as
    written)] - the Index's codes the Tabular List does not hold; ``sha256`` of canonical()."""

    def __init__(self):
        self.lines, self.mains, self.headings, self.codes, self.uncovered = {}, {}, {}, {}, []
        self.sha256 = ''

    def canonical(self) -> bytes:
        body = {'lines': [line.canonical() for line in self.lines.values()],
                'mains': self.mains, 'headings': {book: {str(col): words for col, words in sorted(cols.items())}
                                                  for book, cols in sorted(self.headings.items())},
                'codes': {key: [list(found) for found in value] for key, value in sorted(self.codes.items())},
                'uncovered': [list(found) for found in self.uncovered]}
        return json.dumps(body, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode('ascii')

    def path(self, line_id: str) -> list:
        """The lines from ``line_id``'s main term down to it."""
        out, line = [], self.lines.get(line_id)
        while line is not None:
            out.append(line)
            line = self.lines.get(line.parent) if line.parent else None
        return out[::-1]


def code_key(written: str) -> str:
    """The Tabular List's code a code as the Index writes it names: dots and a trailing dash out, upper case ("M17.1-":
    'M171'; "Z68.-": 'Z68')."""
    return (written or '').strip().rstrip('-').replace('.', '').upper()


def compile_members(members: dict, tabular) -> Compiled:
    """The compiled Index of ``members`` ({kind: the XML's bytes}, every kind of BOOKS) against the Tabular List's codes
    ``tabular`` (a container of codes, each its dots out, upper case: studio.reference.icd10cm_official's chains): every
    line, every reference resolved, the code-to-lines map, and the sha256 of the canonical form. Deterministic: the same
    bytes compile to the same canonical form."""
    compiled = Compiled()
    for book, letter, _name in BOOKS:
        root = ET.fromstring(members[book])
        heading = root.find('indexHeading')
        if heading is not None:
            compiled.headings[book] = {int(head.get('col')): _words(head) for head in heading.findall('head')
                                       if (head.get('col') or '').isdigit()}
        mains = compiled.mains.setdefault(book, [])
        count = 0
        for letter_element in root.findall('letter'):
            for main in letter_element.findall('mainTerm'):
                stack = [(main, None, 0, None)]
                while stack:
                    element, parent, depth, main_id = stack.pop()
                    count += 1
                    line_id = f'{letter}{count}'
                    title, essential = _title(element)
                    cells = tuple((int(cell.get('col')), _words(cell)) for cell in element.findall('cell')
                                  if (cell.get('col') or '').isdigit() and _words(cell) not in NO_CODE)
                    line = Line(line_id, book, parent, depth, title, essential,
                                *(' '.join((element.findtext(tag) or '').split())
                                  for tag in ('code', 'manif', 'seecat', 'subcat')), cells, main_id or line_id)
                    for kind in ('see', 'seeAlso'):
                        for found in element.findall(kind):
                            line.refs.append(Ref(kind, _words(found), 'unresolved'))
                    compiled.lines[line_id] = line
                    if parent is None:
                        mains.append(line_id)
                    else:
                        compiled.lines[parent].children.append(line_id)
                    for child in reversed(element.findall('term')):  # popped in document order
                        stack.append((child, line_id, depth + 1, main_id or line_id))
        del root
    _Resolver(compiled).resolve_all()
    for line in compiled.lines.values():
        for written, col in [(line.code, 0), (line.manif, -1)] + [(written, col) for col, written in line.cells]:
            if written in NO_CODE:
                continue
            key = code_key(written)
            if key in tabular:
                compiled.codes.setdefault(key, []).append((line.id, col))
            else:
                compiled.uncovered.append((line.id, written))
    compiled.sha256 = hashlib.sha256(compiled.canonical()).hexdigest()
    return compiled


class _Resolver:
    """Every reference of a compiled Index resolved to its target, as the module's docstring states."""

    def __init__(self, compiled: Compiled):
        self.compiled = compiled
        self._named = {}  # a book or a line id -> {name: [(line id, its score)]} of its main terms or children
        self._leading = {}  # the same -> [(a title's essential words, line id)]

    def _ids(self, key) -> list:
        return self.compiled.mains[key] if key in self.compiled.mains else self.compiled.lines[key].children

    def names(self, key) -> dict:
        found = self._named.get(key)
        if found is None:
            found = {}
            for line_id in self._ids(key):
                for name, score in sorted(_names(self.compiled.lines[line_id], key in self.compiled.mains).items()):
                    found.setdefault(name, []).append((line_id, score))
            self._named[key] = found
        return found

    def leading(self, key) -> list:
        found = self._leading.get(key)
        if found is None:
            found = [(_norm(_NEC.sub(' ', _unparenthesized(self.compiled.lines[line_id].essential)))
                      .replace(',', ' ').split(), line_id) for line_id in self._ids(key)]
            self._leading[key] = found
        return found

    def resolve_all(self) -> None:
        for line in self.compiled.lines.values():
            for ref in line.refs:
                self.resolve(line, ref)

    def resolve(self, origin: Line, ref: Ref) -> None:
        book, rest = origin.book, ref.words
        low = _norm(rest)
        named = next(((prefix, target) for prefix, target in NAMED_BOOKS if low.startswith(prefix)), None)
        if named is not None:
            prefix, book = named
            rest = rest[len(prefix):].lstrip(' ,')
            if not _norm(rest):
                ref.status, ref.book = 'book', book
                return
        elif low.split(',')[0].strip() in ('neoplasm', 'neoplasms') and book in ('index', 'neoplasm'):
            book = 'neoplasm'
        elif book == 'neoplasm':  # "see Lipoma, by site" in the Table of Neoplasms: the Index to Diseases
            book = 'index'
        ref.book = book
        parts = [part.strip() for part in rest.split(',')]
        while parts and not parts[-1]:
            parts.pop()
        if GENERIC.fullmatch(_norm(rest)) and not (parts and self.names(book).get(_norm(parts[0]))):
            ref.status = 'words'
            return
        if not parts or any(not part for part in parts):
            ref.status = 'unresolved'
            return
        found = []
        columns = COLUMNS.get(book, {})
        if book == 'neoplasm':
            root = self.compiled.mains['neoplasm'][0]
            start = 1 if _norm(parts[0]) in ('neoplasm', 'neoplasms') else 0  # "Table of Neoplasms, small intestine"
            self._match(root, parts, start, root, (), 0, found, columns)
        else:
            self._match(book, parts, 0, None, (), 0, found, columns)
        found = [match for match in found if match[1] != origin.id]  # a reference never names its own line
        if not found:
            ref.status = 'unresolved'
            return
        chosen = self._choose(found, origin)
        if len(chosen) > 1:
            ref.status, ref.candidates = 'ambiguous', len(chosen)
            return
        (ref.status, ref.target, ref.column, ref.rest), ref.score = chosen[0]
        if ref.status == 'by' and not ref.column and columns:  # "Neoplasm, by site, malignant"
            named_columns = {columns[_norm(part)] for part in ref.rest.split(',') if _norm(part) in columns}
            if len(named_columns) == 1:
                ref.column = named_columns.pop()
        if book == 'neoplasm' and ref.target == self.compiled.mains['neoplasm'][0]:
            # the Table of Neoplasms' first row is its unspecified site: a reference that names no row names the table
            # (and its column), never that row's codes (RET-4: "see also Neoplasm, benign, by site")
            ref.target = ''
            if ref.status == 'line':
                ref.status = 'book'

    def _choose(self, found: list, origin: Line) -> list:
        """The matches ``found`` names, chosen level by level: at each level, of the lines the matches pass through
        there, the ones named most closely (the least score at that level) are kept - and at the main term's level,
        when more than one is, the referring line's own main term alone, if it is one of them; two lines still kept at
        a level are a choice the words do not make, whatever is found below them (the matches' targets differ:
        'ambiguous'). So a closer name deep in one main term never chooses that main term over another the words name
        as closely ("Fracture, vertebra": Fracture, traumatic's "vertebra, vertebral" and Fracture, pathological's
        "vertebra" are both named by the first words "Fracture"). [((status, target, column, rest), its total score)]
        of the distinct targets left."""
        pool, level = found, 0
        while True:
            here = [match for match in pool if len(match[2]) > level]
            if not here:
                break
            least = min(match[2][level][1] for match in here)
            lines = sorted({match[2][level][0] for match in here if match[2][level][1] == least})
            if len(lines) > 1 and level == 0:
                own = [line_id for line_id in lines if line_id in self.compiled.lines
                       and self.compiled.lines[line_id].main == origin.main]
                lines = own if len(own) == 1 else lines
            if len(lines) > 1:
                return sorted({(match[0], match[1], match[3], match[4]) for match in here})  # ambiguous
            pool = [match for match in pool if len(match[2]) <= level
                    or (match[2][level][0] == lines[0] and match[2][level][1] == least)]
            level += 1
        scored = {}
        for status, target, path, column, rest in pool:
            key = (status, target, column, rest)
            total = sum(step for _step, step in path)
            scored[key] = min(total, scored.get(key, total))
        return sorted(scored.items())

    def _match(self, key, parts, at, current, path, column, found, columns) -> None:
        """Every way ``parts[at:]`` names a line under ``key`` (a book's main terms, or a line's children), appended to
        ``found`` as (status, target id, its path - each level's (line id, score) -, column, the words left to the
        coder)."""
        if at == len(parts):
            if current is not None:
                found.append(('line', current, path, column, ''))
            return
        names = self.names(key)
        matched = False
        for width in range(1, len(parts) - at + 1):
            for name in sorted(_variants(', '.join(parts[at:at + width]))):
                for line_id, weaker in names.get(name, ()):
                    matched = True
                    self._match(line_id, parts, at + width, line_id, path + ((line_id, weaker),), column, found,
                                columns)
        part = _norm(parts[at])
        if not matched:
            stripped = _norm(_NEC.sub(' ', _unparenthesized(parts[at]))).split()
            for words, line_id in self.leading(key):  # a title named by its first words ("Gait" for "Gait abnormality")
                if len(words) > len(stripped) and words[:len(stripped)] == stripped:
                    matched = True
                    self._match(line_id, parts, at + 1, line_id, path + ((line_id, LEADING_WORDS),), column, found,
                                columns)
            for cut in range(1, len(stripped)):  # "upper limb": the subterm "upper" then "limb", or "limb" then "upper"
                first, second = ' '.join(stripped[:cut]), ' '.join(stripped[cut:])
                for head, tail, cost in ((first, second, JOINED), (second, first, JOINED + 1)):
                    for line_id, weaker in names.get(head, ()):
                        for child_id, child_weaker in self.names(line_id).get(tail, ()):
                            matched = True
                            self._match(child_id, parts, at + 1, child_id,
                                        path + ((line_id, cost + weaker), (child_id, child_weaker)), column, found,
                                        columns)
        if not column and part in columns and current is not None:  # a column named in words: a step of its own
            matched = True
            self._match(key, parts, at + 1, current, path + ((f'column {columns[part]}', WHOLE),), columns[part],
                        found, columns)
        if not matched and part.startswith('by ') and (current is not None or columns):
            found.append(('by', current or '', path, column, ', '.join(parts[at:])))


# --- a code's Index lines (the checker's facts: studio.reference.icd10cm_official) ------------------------------------

_BOOK_PLACE = {letter: place for place, (_book, letter, _name) in enumerate(BOOKS)}


def _place(line_id: str) -> tuple:
    """A line's place in the compiled Index: its book's, then its own in the book's document order."""
    return _BOOK_PLACE[line_id[0]], int(line_id[1:])


def tabular_key(chains: dict, code: str) -> Optional[str]:
    """The Tabular List's code ``code`` reads as (its dots out): itself, or - for a code with a seventh character or a
    placeholder X (S72.001A, W19.XXXA) - the longest code it begins with that the List holds; None when it holds
    neither (studio.reference.icd10cm_official.tabular_notes reads the chain so)."""
    key = (code or '').replace('.', '').upper()
    while key and key not in chains:
        key = key[:-1].rstrip('X')
    return key or None


def lines_for(compiled: Compiled, chains: dict, code: str) -> tuple:
    """(how, [the Tabular List's codes - dotted, as their chains name them - the lines name], [(line id, column)]) for
    ``code``, read as the Tabular List's code (tabular_key): 'code' - the lines that name it; else, for a code with codes
    below it in the List (a category or subcategory, K21.0), 'below' - the lines that name those codes (K21.00, K21.01),
    in the Index's order; else 'above' - the lines that name the nearest code above it in its chain (M17.11:
    "unilateral M17.1-" names M17.1), never a code beside it. (None, [], []) when the List holds neither the code nor
    any code it begins with, or no line names it, a code below it or a code above it."""
    key = tabular_key(chains, code)
    if key is None:
        return None, [], []
    own = compiled.codes.get(key)
    if own:
        return 'code', [chains[key][-1][0]], list(own)
    below = sorted(name for name in compiled.codes if name.startswith(key) and name != key and name in chains)
    if below:
        hits = sorted({hit for name in below for hit in compiled.codes[name]}, key=lambda hit: (_place(hit[0]), hit[1]))
        return 'below', [chains[name][-1][0] for name in below], hits
    for name, _description, _notes in reversed(chains[key][:-1]):
        if name.startswith(('Chapter ', 'Block ')):
            break
        found = compiled.codes.get(name.replace('.', '').upper())
        if found:
            return 'above', [name], list(found)
    return None, [], []


def _row(compiled: Compiled, line: Line) -> str:
    """One Index line as CMS prints it: its title, its code, its manifestation code in brackets, its cells (each with its
    column's heading), see-category and see-subcategory, and each cross-reference in CMS's words - with what it was
    resolved to after it, in brackets, when it was resolved."""
    text = line.title or '(no title)'
    if line.code:
        text += f' {line.code}'
    if line.manif:
        text += f' [{line.manif}]'
    headings = compiled.headings.get(line.book, {})
    if line.cells:
        text += ' - ' + '; '.join(f'{headings.get(col, f"column {col}")} {written}' for col, written in line.cells)
    if line.seecat:
        text += f' - see category {line.seecat}'
    if line.subcat:
        text += f' - see subcategory {line.subcat}'
    for ref in line.refs:
        text += f" - {'see also' if ref.kind == 'seeAlso' else 'see'} {ref.words}"
        resolved = _resolved(compiled, ref)
        if resolved:
            text += f' [{resolved}]'
    return text


def _resolved(compiled: Compiled, ref: Ref) -> str:
    """What a resolved reference names, for the checker: the line - its book, its path, each level's code - and the
    column and words it leaves to the coder; '' for one that was not followed ('words', 'unresolved', 'ambiguous')."""
    if ref.status not in ('line', 'by', 'book'):
        return ''
    if ref.target:
        target = compiled.lines[ref.target]
        named = f'{BOOK_NAMES[target.book]}: ' + ' > '.join(
            f'{line.title}{f" {line.code}" if line.code else ""}' for line in compiled.path(ref.target))
        if ref.column:
            cell = dict(target.cells).get(ref.column)
            heading = compiled.headings.get(target.book, {}).get(ref.column, f'column {ref.column}')
            named += f', column {heading}' + (f' {cell}' if cell else '')
    else:
        named = BOOK_NAMES.get(ref.book, ref.book)
        if ref.column:
            named += f", column {compiled.headings.get(ref.book, {}).get(ref.column, f'column {ref.column}')}"
    return f'it names {named}' + (f'; then {ref.rest}' if ref.rest else '')


def where(compiled: Compiled, line_id: str, column: int) -> str:
    """One Index line named for the checker: its book, its path's essential words, and the column of a table - or its
    manifestation code - that names the code."""
    line = compiled.lines[line_id]
    named = f', its column {compiled.headings.get(line.book, {}).get(column, column)}' if column > 0 else ''
    named = ', its manifestation code' if column == -1 else named
    return (f"{BOOK_NAMES[line.book]}, the line "
            f"{' > '.join(level.essential or level.title for level in compiled.path(line_id))}{named}")


def neighbourhood(compiled: Compiled, line_id: str, column: int, siblings: bool = True) -> list:
    """The checker's lines for one Index line that names a code (lines_for): where() it is, then the line's
    neighbourhood as CMS's tree prints it - each ancestor, then its parent's subterms in CMS's order (the line's
    siblings, each without its own subterms; none with ``siblings`` False), the line itself marked with '*' and followed
    by every subterm below it -, each row as _row writes it, two spaces a level. A main term's line has no siblings."""
    line = compiled.lines[line_id]
    path = compiled.path(line_id)
    out = [f'{where(compiled, line_id, column)}:']
    for level in path[:-1]:
        out.append('  ' * (level.depth + 1) + _row(compiled, level))
    siblings = compiled.lines[line.parent].children if line.parent and siblings else [line_id]
    for sibling_id in siblings:
        sibling = compiled.lines[sibling_id]
        if sibling_id != line_id:
            out.append('  ' * (sibling.depth + 1) + _row(compiled, sibling))
            continue
        out.append('  ' * (line.depth + 1) + '* ' + _row(compiled, line))
        stack = list(reversed(line.children))
        while stack:
            below = compiled.lines[stack.pop()]
            out.append('  ' * (below.depth + 1) + _row(compiled, below))
            stack.extend(reversed(below.children))
    return out


# --- a path walked by its words (the tests' gold set; the coder's descent, D1118's slice 3) ---------------------------

def walk(compiled: Compiled, book: str, path: list) -> Optional[Line]:
    """The line ``path`` names in ``book``: its main term by a whole title or the word's own entry, each next element by
    a subterm's whole title (essential words or as written, a "NEC" or "NOS" word aside) - or, failing that, by a comma
    part of one ("respiratory" of "respiration, respiratory"); None when an element names no line, or more than one, at
    its level. No cross-reference is followed (follow does that)."""
    resolver = _Resolver(compiled)
    key, line = book, None
    for element in path:
        names = resolver.names(key)
        chosen = None
        for limit in (OWN_WORD, A_PART):
            hits = sorted({line_id for name in _variants(element) for line_id, score in names.get(name, ())
                           if score <= limit})
            if hits:
                chosen = hits
                break
        if not chosen or len(chosen) > 1:
            return None
        key = chosen[0]
        line = compiled.lines[key]
    return line


def follow(compiled: Compiled, line: Line) -> list:
    """The lines ``line``'s cross-references name, each resolved to one line ('line' or 'by' with a target), in CMS's
    order."""
    return [compiled.lines[ref.target] for ref in line.refs if ref.target]
