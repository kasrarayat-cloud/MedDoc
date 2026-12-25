"""The coding text, note-text@2: what CPT Studio codes, and the signed text.

render(document) gives the text, drawn from the note document alone (note_document.verified first, so with the print zone
unavailable it gives nothing):

    <the title>
    <each header line, "<label>: <text>": date of service, place of service, clinician, referring clinician>

    <EACH SECTION'S HEADING, IN CAPITALS>
    <its table's rows, each on one line: "Column: words; Column: words" (note_document.printed_row)>
    <its paragraphs, each on one line, a numbered one led by "1. ">

    Electronically signed by <the name to print> on 14 Jan 2027 at 9:30 PM PST

Lines end with LF; there is no trailing line end. **Identity-free**: no patient name, date of birth or record number - the
document's identity lines, as its letterhead, print in the PDF and the Word file only. The same words, numbers and order
as the printed body.

The text is canonical as made - render refuses it otherwise - so the coded document's sha256 (the coder's own hash of a
paste, studio.fable.document) equals the sha256 of the text signed.

THE ONE TEXT: what the review page shows above the signature line (shown) is the identity lines and then exactly the
coding text without that line, both made by _body, so what the doctor saw, what is signed and coded, and what both files
print cannot drift. Sign carries the sha256 of it (shown_digest), which the server makes again. Where the letterhead has
details they come first in it, though in no signed text: one that moved is a document to look at again."""
from __future__ import annotations

import hashlib

from studio.fable.document import canonical_text

from . import note_document

VERSION = 'note-text@2'


def _body(title, header, sections) -> list:
    """The coding text's lines above its signature line: the title; each header line; a blank line; then each section's
    heading, its table's rows and its paragraphs, and a blank line after it."""
    out = [title, *(line.printed for line in header), '']
    for section in sections:
        out += [section.heading] if section.heading else []
        out += [note_document.printed_row(section.columns, row) for row in section.rows]
        out += [f'{number}. {text}' if section.numbered else text for number, text in enumerate(section.items, 1)]
        out.append('')
    return out


def without_header(text) -> str:
    """A signed text, this release's or an earlier one's (_body and the signature line), as its title and its sections
    alone: what an agent is given to read of it, no date and no name of the header among them."""
    title, *lines = text.split('\n')[:-1]
    return '\n'.join([title, *lines[lines.index(''):]] if '' in lines else [title]).strip()


def shown(composition) -> tuple:
    """(the identity lines, the lines under them) of ``composition`` as the review page shows the note above its signature
    line; NotPrintable when build would refuse it."""
    title, identity, header, sections = note_document.parts(composition)
    return [line.printed for line in identity], _body(title, header, sections)


def shown_digest(composition, details=()) -> str:
    """The sha256 of the shown text under the letterhead's ``details`` (note_document.details_lines), 64 lower-case hex
    digits: what the page's Sign returns and the server compares."""
    identity, body = shown(composition)
    text = '\n'.join([*details, *identity, *body])
    if canonical_text(text) != text:
        raise note_document.NotPrintable('the shown text is not canonical')
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def render(document) -> str:
    """The coding text of ``document`` (see the module): canonical, identity-free, the signature line last."""
    document = note_document.verified(document)
    lines = _body(document.title, document.header, document.sections) + [document.signature_line]
    if {line.printed for line in document.identity}.intersection(lines):  # refused rather than coded with the patient named
        raise note_document.NotPrintable('the coding text would hold an identity line')
    text = '\n'.join(lines)
    if canonical_text(text) != text:
        raise note_document.NotPrintable('the coding text is not canonical')
    return text
