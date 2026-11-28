"""The viewer's rule for finding a quoted passage, for the scorer's "located" and the key validator's "verbatim on its
page" (FEATURES-SPEC R3-18, section 8.2 A3; D-F-25): one Python reading of the two rules the page uses, held to the
SAME test vectors the walk's own copy of them is held to (testvectors/quote-match.json, read by ops/test_walk.cjs), so
the scorer's "located" cannot drift from the viewer's "found" (CORE-UX-DESIGN.md, "Marking a quoted passage").

- **A text document** (a .txt upload or pasted text): the text rule, app.js ``findPassages`` (walk.cjs
  ``findPassagesText``). Runs of white space count as one space and the passage is trimmed; every occurrence, left to
  right and without overlap; exact case first, and case-blind (each UTF-16 unit lower-cased where that keeps it one
  unit) only where there is none. Offsets are UTF-16 units, as JavaScript counts them.
- **A PDF page** (a PDF, or a Word file's conversion): the page rule, app.js ``locateQuote`` (walk.cjs ``ownSearch``
  over its ``pageModel``). A page's text items in order, an overprint copy left out (R1), a line break after every item
  the library marks ``hasEOL``, format characters dropped (R3); the page and the quote cut into characters (grapheme
  clusters, joined again wherever NFKC combines two), each NFKC with white space dropped; word edges at the quote's two
  ends (R2, with R2a inside numbers, R2b at the seam between two items, R2c for Han and hiragana); exact case first,
  case-blind only where there is none; on the quote's page, or as a passage that starts on it and continues onto the
  next; with no page, anywhere in the document.

The page items are what pdf.js gives the viewer and the walk (``{str, transform, width, hasEOL}``), or bare strings,
which have no geometry: a bare string is never an overprint copy, and the seam between two of them is always an edge.

Known reading limits, said so (the shared vectors carry none of them): Python has no grapheme segmenter, so a character
is a base with the marks that follow it (the walk's own fallback), with CR LF, a regional-indicator pair and an emoji
modifier joined (Prepend and Hangul L-L sequences are not); Unicode versions differ (Python 3.12 reads 15.0, node 22
reads 16.0); Ideographic and Hiragana are read from their blocks.

Nothing here reads what the words mean (D358): Unicode classes, NFKC and the items' geometry only. No Django, no
network, no file but the vectors.
"""
from __future__ import annotations

import json
import math
import unicodedata
from pathlib import Path

VECTORS = Path(__file__).resolve().parent / 'testvectors' / 'quote-match.json'
VECTORS_SCHEMA = 'cpt-studio-quote-match-vectors@1'

# JavaScript's \s, and what String.prototype.trim removes: WhiteSpace (TAB, VT, FF, ZWNBSP and every Space_Separator)
# and LineTerminator (LF, CR, LS, PS), ECMA-262. Python's own \s differs (it takes U+001C-U+001F and U+0085).
JS_SPACE = frozenset('\t\n\v\f\r              '
                     '    　﻿')
_JS_SPACE_TEXT = ''.join(sorted(JS_SPACE))

# R1, R2b and R2a: walk.cjs's constants, unchanged.
OVERPRINT_HEIGHT_SHARE = 0.01
OVERPRINT_REACH_MIN = 1
OVERPRINT_REACH_SHARE = 0.2
SEAM_HEIGHT_SHARE = 0.05
SEAM_ALONG_SHARE = 0.25
SEAM_ACROSS_SHARE = 0.1
NUMBER_SEPARATORS = frozenset((0x0027, 0x002C, 0x002E, 0x003B, 0x037E, 0x0589, 0x060C, 0x060D, 0x066C, 0x07F8, 0x2018,
                               0x2019, 0x2024, 0x2044, 0xFE50, 0xFE52, 0xFE54, 0xFF07, 0xFF0C, 0xFF0E, 0xFF1B))

# R2c: Ideographic and Script=Hiragana, read from their blocks.
_IDEOGRAPHIC = ((0x3006, 0x3007), (0x3021, 0x3029), (0x3038, 0x303A), (0x3400, 0x4DBF), (0x4E00, 0x9FFF),
                (0xF900, 0xFAFF), (0x16FE4, 0x16FE4), (0x17000, 0x18CFF), (0x18D00, 0x18D7F), (0x1B170, 0x1B2FF),
                (0x20000, 0x2FA1F), (0x30000, 0x323AF))
_HIRAGANA = ((0x3041, 0x3096), (0x309D, 0x309F), (0x1B001, 0x1B11F), (0x1B132, 0x1B132), (0x1B150, 0x1B152),
             (0x1F200, 0x1F200))


def _within(point: int, ranges) -> bool:
    return any(low <= point <= high for low, high in ranges)


def _text(value) -> str:
    """JavaScript's String(value ?? '') for the values a quote or a page carries."""
    return '' if value is None else value if isinstance(value, str) else str(value)


# --- the text rule (findPassages) --------------------------------------------------------------------------------------

def utf16_units(text: str) -> str:
    """``text`` as UTF-16 code units, one Python character each (a surrogate half stands alone): JavaScript's indexing."""
    data = text.encode('utf-16-le', 'surrogatepass')
    return ''.join(chr(data[at] | data[at + 1] << 8) for at in range(0, len(data), 2))


def _collapse_space(units: str):
    """Runs of white space as one space (none at the start); the flat text and each of its units' offsets in the source."""
    chars, places, space = [], [], False
    for index, unit in enumerate(units):
        if unit in JS_SPACE:
            if not space and chars:
                chars.append(' ')
                places.append(index)
            space = True
        else:
            chars.append(unit)
            places.append(index)
            space = False
    return ''.join(chars), places


def _lower_units(units: str) -> str:
    """Each UTF-16 unit lower-cased where that keeps it one unit; a letter whose lower case is longer, and a surrogate
    half, stay as written, so the offsets of a case-blind search stay those of the text."""
    out = []
    for unit in units:
        if 0xD800 <= ord(unit) <= 0xDFFF:
            out.append(unit)
            continue
        lower = unit.lower()
        out.append(lower if len(utf16_units(lower)) == 1 else unit)
    return ''.join(out)


def _places(flat: str, needle: str) -> list:
    found, at = [], flat.find(needle)
    while at >= 0:
        found.append(at)
        at = flat.find(needle, at + len(needle))
    return found


def find_passages(source, passage, *, case_blind: bool = True) -> list:
    """Every place ``passage`` occurs in a text document, as [start, end] in the text's own UTF-16 offsets (app.js
    findPassages). ``case_blind=False`` keeps the exact-case pass only (the key validator's "verbatim")."""
    hay, places = _collapse_space(utf16_units(_text(source)))
    want = _collapse_space(utf16_units(_text(passage)))[0].strip(_JS_SPACE_TEXT)
    if not want:
        return []
    found = _places(hay, want)
    if not found and case_blind:
        found = _places(_lower_units(hay), _lower_units(want))
    return [[places[at], places[at + len(want) - 1] + 1] for at in found]


# --- the page rule (pageModel, foldQuote, searchPages, ownSearch) ------------------------------------------------------

def _format(char: str) -> bool:
    return unicodedata.category(char) == 'Cf'


def _drop_space(text: str) -> str:
    return ''.join(char for char in text if char not in JS_SPACE)


def _nfkc(text: str) -> str:
    return text if text.isascii() else unicodedata.normalize('NFKC', text)


def _extends(char: str) -> bool:
    """A character that joins the one before it in a cluster: a mark, an emoji modifier or a joiner."""
    return unicodedata.category(char) in ('Mn', 'Mc', 'Me') or 0x1F3FB <= ord(char) <= 0x1F3FF or char == '‍'


def _control(char: str) -> bool:
    return char in '\r\n' or unicodedata.category(char) in ('Cc', 'Zl', 'Zp')


def _regional(char: str) -> bool:
    return 0x1F1E6 <= ord(char) <= 0x1F1FF


def grapheme_spans(value: str) -> list:
    """Where each character of ``value`` begins and ends (see the module's reading limits)."""
    spans, at, size = [], 0, len(value)
    while at < size:
        end = at + 1
        char = value[at]
        if char == '\r' and end < size and value[end] == '\n':
            end += 1
        elif not _control(char):
            if _regional(char) and end < size and _regional(value[end]):
                end += 1
            while end < size and _extends(value[end]):
                end += 1
        spans.append((at, end))
        at = end
    return spans


def cut_characters(value: str) -> list:
    """The characters of a text as the rule cuts them: its clusters, joined again wherever NFKC combines two of them, so
    NFKC of the text is exactly its characters' NFKC, in order. Each is (start, end, nfkc); together they cover it."""
    if value.isascii():
        out, at, size = [], 0, len(value)
        while at < size:
            end = at + 2 if value[at] == '\r' and at + 1 < size and value[at + 1] == '\n' else at + 1
            out.append((at, end, value[at:end]))
            at = end
        return out
    cuts = []
    for start, end in grapheme_spans(value):
        if cuts and ord(value[start]) >= 0x300:
            last = cuts[-1]
            before, after = value[last[0]:last[1]], value[start:end]
            if _nfkc(before + after) != _nfkc(before) + _nfkc(after):
                last[1] = end
                continue
        cuts.append([start, end])
    whole = _nfkc(value)
    parts = [_nfkc(value[start:end]) for start, end in cuts]
    while len(cuts) > 1 and ''.join(parts) != whole:
        at = index = 0
        while index < len(parts) - 1 and whole.startswith(parts[index], at):
            at += len(parts[index])
            index += 1
        low, high = max(0, index - 1), min(len(cuts) - 1, index + 1)
        cuts[low:high + 1] = [[cuts[low][0], cuts[high][1]]]
        parts[low:high + 1] = [_nfkc(value[cuts[low][0]:cuts[low][1]])]
    return [(start, end, part) for (start, end), part in zip(cuts, parts)]


def _number(value) -> bool:
    """JavaScript's Number.isFinite for a JSON value: a finite number, never a boolean."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def overprint_copies(items: list) -> set:
    """R1: the items of one page that are overprint copies - an item whose string (after NFKC) holds a character that is
    not white space and equals the string of an earlier item (any earlier item) whose font height agrees with its own
    within OVERPRINT_HEIGHT_SHARE of the larger, and whose origin lies within max(OVERPRINT_REACH_MIN,
    OVERPRINT_REACH_SHARE x its own height) of that item's origin. An item without that geometry is never one."""
    copies, seen = set(), {}
    for index, item in enumerate(items):
        if not isinstance(item, dict) or not isinstance(item.get('str'), str):
            continue
        transform = item.get('transform')
        if not isinstance(transform, list) or len(transform) < 6 or not all(_number(transform[k]) for k in (2, 3, 4, 5)):
            continue
        text = unicodedata.normalize('NFKC', item['str'])
        height = math.hypot(transform[2], transform[3])
        if not any(char not in JS_SPACE for char in text) or not math.isfinite(height):
            continue
        reach = max(OVERPRINT_REACH_MIN, OVERPRINT_REACH_SHARE * height)
        earlier = seen.setdefault(text, [])
        match = next((other for other in earlier
                      if abs(height - other[2]) <= OVERPRINT_HEIGHT_SHARE * max(height, other[2])
                      and math.hypot(transform[4] - other[0], transform[5] - other[1]) <= reach), None)
        if match is not None:
            copies.add(index)
            if match == (transform[4], transform[5], height):
                continue  # an exact repeat of a kept item is not kept again (it changes no later answer)
        earlier.append((transform[4], transform[5], height))
    return copies


def _seam_geometry(item):
    if not isinstance(item, dict):
        return None
    transform = item.get('transform')
    if not isinstance(transform, list) or len(transform) < 6 or not all(_number(value) for value in transform[:6]):
        return None
    width = item.get('width')
    return transform if _number(width) and width > 0 else None


def continues(first, following) -> bool:
    """R2b: whether ``following`` visibly continues ``first`` (so the place between them is no word edge): both have
    usable geometry, their heights agree within SEAM_HEIGHT_SHARE, and following's origin lies within SEAM_ALONG_SHARE x
    first's height of first's end along first's direction and within SEAM_ACROSS_SHARE x that height across it. A
    direction or a height of no length answers no (JavaScript divides to NaN or Infinity there)."""
    one, two = _seam_geometry(first), _seam_geometry(following)
    if one is None or two is None:
        return False
    height, other = math.hypot(one[2], one[3]), math.hypot(two[2], two[3])
    if not abs(height - other) <= SEAM_HEIGHT_SHARE * max(height, other):
        return False
    direction = math.hypot(one[0], one[1])
    if direction == 0 or height == 0:
        return False
    dx, dy = two[4] - one[4], two[5] - one[5]
    along = (dx * one[0] + dy * one[1]) / direction
    across = (dx * one[2] + dy * one[3]) / height
    return abs(along - first['width']) <= SEAM_ALONG_SHARE * height and abs(across) <= SEAM_ACROSS_SHARE * height


def _own_word(point: str) -> bool:
    return _within(ord(point), _IDEOGRAPHIC) or _within(ord(point), _HIRAGANA)


def _asks_for_edge(point) -> bool:
    return isinstance(point, str) and point != '' and unicodedata.category(point[0])[0] in 'LN' and not _own_word(point[0])


def _word_part(point) -> bool:
    return isinstance(point, str) and point != '' and unicodedata.category(point[0])[0] in 'LNM' and not _own_word(point[0])


def _digit(point) -> bool:
    return isinstance(point, str) and point != '' and unicodedata.category(point[0]) == 'Nd'


def _separator(point) -> bool:
    return isinstance(point, str) and point != '' and ord(point[0]) in NUMBER_SEPARATORS


def page_model(number: int, items) -> dict:
    """One page's text as the rule reads it: {number, clean, units}. Each unit is a character that is not white space,
    with its NFKC (``folded``), the characters just before and after it as the page writes them (not after NFKC; None at
    the page's edge), the characters beyond those (None past an edge R2b makes), and whether a seam lies at its start
    or end (True: an edge, False: a continuation, None: no seam)."""
    items = items if isinstance(items, list) else []
    copies = overprint_copies(items)
    clean, kept = '', []
    for index, entry in enumerate(items):
        value = entry if isinstance(entry, str) else (entry.get('str') if isinstance(entry, dict)
                                                      and isinstance(entry.get('str'), str) else '')
        if value and index not in copies:
            start = len(clean)
            clean += ''.join(char for char in value if not _format(char))
            if len(clean) > start:
                kept.append((index, start, len(clean)))
        if isinstance(entry, dict) and entry.get('hasEOL') is True:
            clean += '\n'
    seams = {}
    for k in range(1, len(kept)):
        if kept[k - 1][2] == kept[k][1]:
            seams[kept[k][1]] = not continues(items[kept[k - 1][0]], items[kept[k][0]])
    units = []
    for start, end, nfkc in cut_characters(clean):
        folded = _drop_space(nfkc)
        if not folded:
            continue
        before = clean[start - 1] if start > 0 else None
        after = clean[end] if end < len(clean) else None
        back = None if before is None else start - 1
        ahead = None if after is None else end + 1
        before2 = None if back is None or seams.get(back) is True else (clean[back - 1] if back > 0 else None)
        after2 = None if ahead is None or seams.get(ahead) is True else (clean[ahead] if ahead < len(clean) else None)
        units.append({'page': number, 'start': start, 'end': end, 'folded': folded, 'before': before,
                      'after': after, 'before2': before2, 'after2': after2,
                      'start_seam': seams.get(start), 'end_seam': seams.get(end)})
    return {'number': number, 'clean': clean, 'units': units}


def fold_quote(text) -> dict:
    """A quote as the rule reads it: format characters dropped, cut into characters, NFKC, white space dropped; exact and
    lower-cased (each character on its own); whether its ends ask for a word edge (R2, R2c) and what R2a asks of them."""
    clean = ''.join(char for char in _text(text) if not _format(char))
    units = [folded for folded in (_drop_space(part) for _, _, part in cut_characters(clean)) if folded]

    def point(index):
        return units[index][0] if 0 <= index < len(units) else None
    first, second, last, before_last = point(0), point(1), point(len(units) - 1), point(len(units) - 2)
    return {'exact': ''.join(units), 'blind': ''.join(unit.lower() for unit in units),
            'start': _asks_for_edge(first), 'end': _asks_for_edge(last),
            'start_digit': _digit(first), 'start_separator': _separator(first) and _digit(second),
            'end_digit': _digit(last), 'end_separator': _separator(last) and _digit(before_last)}


def _start_accepted(unit: dict, wanted: dict) -> bool:
    if unit['start_seam'] is True:
        return True
    if wanted['start'] and _word_part(unit['before']):
        return False
    if wanted['start_digit'] and _separator(unit['before']) and _digit(unit['before2']):
        return False
    return not (wanted['start_separator'] and _digit(unit['before']))


def _end_accepted(unit: dict, wanted: dict) -> bool:
    if unit['end_seam'] is True:
        return True
    if wanted['end'] and _word_part(unit['after']):
        return False
    if wanted['end_digit'] and _separator(unit['after']) and _digit(unit['after2']):
        return False
    return not (wanted['end_separator'] and _digit(unit['after']))


def _search_pages(models: dict, numbers: list, wanted: dict, keep, *, case_blind: bool = True):
    """Every occurrence of a folded quote in the joined units of ``numbers`` pages (left to right, without overlap, whole
    characters only, word edges as R2 asks; past a place turned away the search goes on from its next unit), exact case
    first and case-blind only where there is none; ``keep`` then filters them. {units, found, case_blind} or None."""
    units = [unit for number in numbers for unit in models[number]['units']]
    for blind in ((False, True) if case_blind else (False,)):
        parts, owner = [], []
        for index, unit in enumerate(units):
            value = unit['folded'].lower() if blind else unit['folded']
            parts.append(value)
            owner.extend([index] * len(value))
        hay = ''.join(parts)
        needle = wanted['blind'] if blind else wanted['exact']
        found, after = [], 0
        at = hay.find(needle)
        while at >= 0:
            end = at + len(needle)
            whole = (at == 0 or owner[at - 1] != owner[at]) and (end == len(hay) or owner[end - 1] != owner[end])
            if whole and _start_accepted(units[owner[at]], wanted) and _end_accepted(units[owner[end - 1]], wanted):
                found.append((owner[at], owner[end - 1]))
                after = end
            else:
                after = at + 1
            at = hay.find(needle, after)
        kept = [pair for pair in found if keep(units[pair[0]], units[pair[1]])]
        if kept:
            return {'units': units, 'found': kept, 'case_blind': blind}
    return None


def _page_number(quote) -> int | None:
    page = quote.get('page') if isinstance(quote, dict) else None
    if isinstance(page, float) and page.is_integer():
        page = int(page)  # JSON's 2.0 is JavaScript's 2
    return page if isinstance(page, int) and not isinstance(page, bool) and page > 0 else None


def own_search(quote, pages, *, case_blind: bool = True) -> dict:
    """The page rule's answer for one quote ({text, page}) over a document's pages (a list, each a list of items):
    {page, page_count, status, scope, case_blind, count, pages}. status: 'marked', 'not_found', 'missing_page' or 'empty'
    (nothing to look for); scope: 'page', 'continued' (it starts on the quote's page and ends on the next) or 'document'
    (no page). ``case_blind=False`` keeps the exact-case pass only."""
    return _own_search(quote, pages, case_blind)[0]


def _own_search(quote, pages, case_blind: bool):
    """own_search's answer, with the search's hit and the page models (for places)."""
    pages = pages if isinstance(pages, list) else []
    page_count = len(pages)
    page = _page_number(quote)
    result = {'page': page, 'page_count': page_count, 'status': 'not_found', 'scope': 'page' if page else 'document',
              'case_blind': False, 'count': 0, 'pages': []}
    wanted = fold_quote(quote.get('text') if isinstance(quote, dict) else None)
    if not wanted['exact']:
        return {**result, 'status': 'empty'}, None, {}
    if page and page > page_count:
        return {**result, 'status': 'missing_page'}, None, {}
    models = {number: page_model(number, pages[number - 1]) for number in range(1, page_count + 1)}
    every = list(range(1, page_count + 1))
    if not page:
        hit = _search_pages(models, every, wanted, lambda first, last: True, case_blind=case_blind)
    else:
        hit = _search_pages(models, [page], wanted, lambda first, last: True, case_blind=case_blind)
        if not hit and page < page_count:
            hit = _search_pages(models, [page, page + 1], wanted,
                                lambda first, last: first['page'] == page and last['page'] == page + 1,
                                case_blind=case_blind)
            if hit:
                result['scope'] = 'continued'
    if not hit:
        return result, None, models
    touched = set()
    for first, last in hit['found']:
        for index in range(first, last + 1):
            unit = hit['units'][index]
            clean = models[unit['page']]['clean']
            if any(clean[at] not in JS_SPACE for at in range(unit['start'], unit['end'])):
                touched.add(unit['page'])
    return ({**result, 'status': 'marked', 'case_blind': hit['case_blind'], 'count': len(hit['found']),
             'pages': sorted(touched)}, hit, models)


# --- one answer for both kinds of document -----------------------------------------------------------------------------

def locate(document: dict, quote: dict, *, case_blind: bool = True) -> dict:
    """{found, count, case_blind, pages, scope} for one quote ({text, page}) in a document: {'kind': 'text', 'text': str}
    (the text rule; a text has no pages, so the quote's page is not read) or {'kind': 'pdf', 'pages': [[item, ...], ...]}
    (the page rule). The scorer's "located" and the key validator's "verbatim" (``case_blind=False``) are this."""
    kind = document.get('kind') if isinstance(document, dict) else None
    if kind == 'text':
        text, passage = document.get('text'), quote.get('text') if isinstance(quote, dict) else None
        found = find_passages(text, passage, case_blind=False)
        blind = False
        if not found and case_blind:
            found = find_passages(text, passage)
            blind = bool(found)
        return {'found': bool(found), 'count': len(found), 'case_blind': blind, 'pages': [], 'scope': 'text'}
    if kind == 'pdf':
        answer = own_search(quote, document.get('pages'), case_blind=case_blind)
        return {'found': answer['status'] == 'marked', 'count': answer['count'], 'case_blind': answer['case_blind'],
                'pages': answer['pages'], 'scope': answer['scope'], 'status': answer['status']}
    raise ValueError("a document is {'kind': 'text', 'text': ...} or {'kind': 'pdf', 'pages': [...]}")


def places(document: dict, quote: dict, *, case_blind: bool = True) -> frozenset:
    """The characters every occurrence the rule finds of a quote covers, as (page, offset) pairs - a text document's
    UTF-16 offsets with page None, a PDF page's offsets in its own text (the walk's unitPlaces, white space aside).
    Two passages overlap in the document when their places meet: how the scorer reads "the quote overlaps a keyed
    evidence span" (8.2 A3), with the same rule that located it."""
    kind = document.get('kind') if isinstance(document, dict) else None
    if kind == 'text':
        text, passage = document.get('text'), quote.get('text') if isinstance(quote, dict) else None
        found = find_passages(text, passage, case_blind=case_blind)
        return frozenset((None, at) for start, end in found for at in range(start, end))
    if kind == 'pdf':
        _, hit, models = _own_search(quote, document.get('pages'), case_blind)
        if not hit:
            return frozenset()
        keys = set()
        for first, last in hit['found']:
            for index in range(first, last + 1):
                unit = hit['units'][index]
                clean = models[unit['page']]['clean']
                keys.update((unit['page'], at) for at in range(unit['start'], unit['end']) if clean[at] not in JS_SPACE)
        return frozenset(keys)
    raise ValueError("a document is {'kind': 'text', 'text': ...} or {'kind': 'pdf', 'pages': [...]}")


def load_vectors(path: Path = VECTORS) -> dict:
    """The shared vectors, refused unless they are the schema this module reads."""
    vectors = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(vectors, dict) or vectors.get('schema') != VECTORS_SCHEMA:
        raise ValueError(f'{path} is not {VECTORS_SCHEMA}')
    return vectors
