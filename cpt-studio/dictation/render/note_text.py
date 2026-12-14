"""The coding text, note-text@2 (lane R; SPEC 3.8, DS-25; V1-D-19, V1-D-26; lane B's table sections, BUILD-PLAN 3.8 and
T5): what CPT Studio codes, and the signed text.

render(document) gives the text, drawn from the note document alone (note_document.verified first, so with the print
zone unavailable it gives nothing):

    <the print title>
    <each header line, "<label>: <text>": date of service, place of service, endoscopist, referring clinician>

    <EACH SECTION HEADING, IN CAPITALS>
    <a table section's rows first, each on one line: "Title: words; Title: words", its non-empty cells in column order
     (note_document.printed_row, the ONE row line)>
    <each paragraph of each item on its own line; a numbered item's first line led by "1. ", its later lines indented
     by as many spaces>

    Electronically signed by <the name to print> on 14 Jan 2027 at 9:30 PM PST

Lines end with LF; there is no trailing line end. **Identity-free** (SPEC:1419-1420): no patient name, date of birth or
record number - the document's identity lines print in the PDF and the Word file only. The same words, numbers and order
as the printed body (SPEC 3.8). The signature line is appended last (SPEC:1470-1471); N12 covers everything above it.

The text is canonical as made - render asserts canonical_text(text) == text - so the coded document's sha256 (the
coder's own hash of a paste, studio.fable.document) equals the sha256 of the text signed (N13, the hand-off).

Version 2 prints a table section's rows, each on its one line; a note without a table prints exactly as version 1 did.
A row's line holds the same words the PDF and the Word file draw in its cells (note_document.verified: a row prints as
its cells under its column titles), each value after its column's title.

The ONE text (the sign repair's DICT-R-2 and DICT-R-3): the review page's lines (shown_lines, which lane N's review
payload carries line by line) are the identity lines and then exactly these lines above the signature line, made by the
same _layout render prints, so what the doctor saw, what is signed and coded, and what both files print cannot drift.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from studio.fable.document import canonical_text

from . import note_document

VERSION = 'note-text@2'
IDENTITY, TITLE, HEADER, BLANK, HEADING = 'identity', 'title', 'header', 'blank', 'heading'
ROW = 'row'  # a table's row, one line (BUILD-PLAN 3.8; the lead's D777)


@dataclass(frozen=True)
class ShownLine:
    """One line of the shown text (shown_lines): ``text`` exactly as it prints, and what the line is - ``kind`` one of
    'identity', 'title', 'header', 'blank', 'heading', 'sentence' (a run of the doctor's sentences, one paragraph),
    'fixed' (a fixed line: "Not documented.", a fixed answer line, V1-D-26's line) or 'row' (a table's row, its one
    line); ``key`` an identity or header line's key, or a heading's section key; for a body line, ``section`` and
    ``item`` its section's and item's 0-based places in the composition and ``blocks`` the places, in that item, of the
    blocks it prints (note_document.runs; a row's line prints all of its row's). Never part of the note document: the
    renderings print text alone."""
    kind: str
    text: str
    key: str = ''
    section: int = -1
    item: int = -1
    blocks: tuple = ()


def lines(document) -> list:
    """The coding text's lines (render joins them with LF)."""
    return _lines(note_document.verified(document))


def _lines(document) -> list:
    return _body(document.title, document.header, document.sections) + [document.signature_line]


def shown_lines(composition, *, strict=True) -> list:
    """The lines the review page shows above the signature, each a ShownLine (DICT-R-2, DICT-R-3): the identity lines,
    then exactly the coding text's lines above its signature line - the same _layout render prints - each body line
    naming the composition's blocks it prints. ``strict`` False lays out a draft that still holds a must-act item
    (note_document.parts); the text of what can be signed is the same either way."""
    title, identity, header, sections = note_document.parts(composition, strict=strict)
    shown = [ShownLine(IDENTITY, line.printed, key=line.key) for line in identity] + _layout(title, header, sections)
    grouped = {}
    for s_index, raw_section in enumerate(composition['sections']):  # parts() has checked the shape
        for i_index, raw_item in enumerate(raw_section['items']):
            grouped[(s_index, i_index)] = [indexes for _kind, indexes in
                                           note_document.runs([block['kind'] for block in raw_item['blocks']])]
    out, taken = [], {}
    for line in shown:
        if line.kind in (note_document.SENTENCE, note_document.FIXED):
            place = (line.section, line.item)
            at = taken.get(place, 0)
            taken[place] = at + 1
            blocks = grouped[place][at]
            texts = [composition['sections'][line.section]['items'][line.item]['blocks'][index]['text']
                     for index in blocks]
            if not line.text.endswith(' '.join(texts)):  # by construction never: one grouping rule
                raise note_document.NotPrintable('a shown line is not the blocks it names')
            line = dataclasses.replace(line, blocks=tuple(blocks))
        elif line.kind == ROW:  # a row prints all of its row's blocks, its cells, on its one line
            line = dataclasses.replace(line, blocks=tuple(
                range(len(composition['sections'][line.section]['items'][line.item]['blocks']))))
        out.append(line)
    return out


def shown_text(composition) -> str:
    """The text the review page shows above the signature, and the text N12's sha256 covers (V1-D-19; DICT-R-3): the
    identity lines, then exactly the coding text's lines above its signature line (the title, the header lines, the
    body), made by the same function render uses, so the two cannot drift. It makes no file and prints no time."""
    text = '\n'.join(line.text for line in shown_lines(composition))
    if canonical_text(text) != text:
        raise note_document.NotPrintable('the shown text is not canonical')
    return text


def _layout(title, header, sections) -> list:
    """The coding text's lines above its signature line, as ShownLines (render prints their text; shown_lines puts the
    identity lines before them): the title; each header line, "<label>: <text>"; a blank line; then each section's
    heading in capitals, a table section's rows (each its one line, note_document.Row.text), and its items - each
    paragraph on its own line, a numbered item's first led by "1. " and its later ones indented by as many spaces -
    and a blank line after each section (DICT-R-2). A table's rows are the first items of its section in the
    composition."""
    out = [ShownLine(TITLE, title)]
    out += [ShownLine(HEADER, line.printed, key=line.key) for line in header]
    out.append(ShownLine(BLANK, ''))
    for s_index, section in enumerate(sections):
        out.append(ShownLine(HEADING, section.heading, key=section.key))
        rows = section.rows if isinstance(section, note_document.TableSection) else ()
        out += [ShownLine(ROW, row.text, section=s_index, item=r_index) for r_index, row in enumerate(rows)]
        for i_index, item in enumerate(section.items, start=len(rows)):
            for index, paragraph in enumerate(item.paragraphs):
                if not item.number:
                    text = paragraph.text
                elif index == 0:
                    text = f'{item.number} {paragraph.text}'
                else:
                    text = ' ' * (len(item.number) + 1) + paragraph.text
                out.append(ShownLine(paragraph.kind, text, section=s_index, item=i_index))
        out.append(ShownLine(BLANK, ''))
    return out


def _body(title, header, sections) -> list:
    return [line.text for line in _layout(title, header, sections)]


def render(document) -> str:
    """The coding text of ``document`` (see the module): canonical, identity-free, the signature line last."""
    document = note_document.verified(document)
    made = _lines(document)
    identity = {line.printed for line in document.identity}
    if identity.intersection(made):  # by construction never; refused rather than coded with the patient named
        raise note_document.NotPrintable('the coding text would hold an identity line')
    text = '\n'.join(made)
    if canonical_text(text) != text:
        raise note_document.NotPrintable('the coding text is not canonical')
    return text
