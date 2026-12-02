"""The coding text, note-text@1 (lane R; SPEC 3.8, DS-25; V1-D-19, V1-D-26): what CPT Studio codes, and the signed text.

render(document) gives the text, drawn from the note document alone (note_document.verified first, so with the print
zone unavailable it gives nothing):

    <the print title>
    <each header line, "<label>: <text>": date of service, place of service, endoscopist, referring clinician>

    <EACH SECTION HEADING, IN CAPITALS>
    <each paragraph of each item on its own line; a numbered item's first line led by "1. ", its later lines indented
     by as many spaces>

    Electronically signed by <the name to print> on 14 Jan 2027 at 9:30 PM PST

Lines end with LF; there is no trailing line end. **Identity-free** (SPEC:1419-1420): no patient name, date of birth or
record number - the document's identity lines print in the PDF and the Word file only. The same words, numbers and order
as the printed body (SPEC 3.8). The signature line is appended last (SPEC:1470-1471); N12 covers everything above it.

The text is canonical as made - render asserts canonical_text(text) == text - so the coded document's sha256 (the
coder's own hash of a paste, studio.fable.document) equals the sha256 of the text signed (N13, the hand-off).
"""
from __future__ import annotations

from studio.fable.document import canonical_text

from . import note_document

VERSION = 'note-text@1'


def lines(document) -> list:
    """The coding text's lines (render joins them with LF)."""
    return _lines(note_document.verified(document))


def _lines(document) -> list:
    return _body(document.title, document.header, document.sections) + [document.signature_line]


def shown_text(composition) -> str:
    """The text the review page shows above the signature and N12's sha256 may cover (V1-D-19): the identity lines,
    then exactly the coding text's lines above its signature line (the title, the header lines, the body), made by the
    same function render uses, so the two cannot drift. Optional for lane N; it makes no file and prints no time."""
    title, identity, header, sections = note_document.parts(composition)
    text = '\n'.join([line.printed for line in identity] + _body(title, header, sections))
    if canonical_text(text) != text:
        raise note_document.NotPrintable('the shown text is not canonical')
    return text


def _body(title, header, sections) -> list:
    out = [title]
    out += [line.printed for line in header]
    out.append('')
    for section in sections:
        out.append(section.heading)
        for item in section.items:
            for index, paragraph in enumerate(item.paragraphs):
                if not item.number:
                    out.append(paragraph.text)
                elif index == 0:
                    out.append(f'{item.number} {paragraph.text}')
                else:
                    out.append(' ' * (len(item.number) + 1) + paragraph.text)
        out.append('')
    return out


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
