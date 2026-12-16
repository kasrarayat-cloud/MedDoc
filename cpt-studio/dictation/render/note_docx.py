"""The Word file of a signed note, note-docx@3 (lane R; SPEC 3.8 and DS-D-24; DS-25 as revision 5 shrinks it; V1-D-3,
V1-D-19, V1-D-26; lane B's table sections, BUILD-PLAN 3.8 and T5; release 4.5's bold value marks and side emphasis,
the lead's D958).

render(document) gives the .docx bytes, drawn from the note document alone (note_document.verified first: with the
print zone unavailable no bytes are returned), written with the standard library only (zipfile and
xml.sax.saxutils.escape), so the image gains no dependency: python-docx stays a test reader (DS-D-24).

- Parts in a fixed order (PART_NAMES): no docProps, no theme, no numbering part, no font table; no field but PAGE and
  NUMPAGES; every zip entry stored (not deflated) and dated 1980-01-01, so the bytes depend on the note alone.
- Every text node is escaped (escape: &, < and >), and every string already passed N11's printable rule
  (note_document), so no character Word's XML refuses can reach a part.
- Page 1 holds the letterhead, the title, the identity lines (V1-D-19's, every [Edit] applied), the header lines, the
  body (each heading in capitals; a numbered section's numbers typed as text, "1." and a tab, so they survive a paste
  into an EMR) and the signature line. The running header (pages 2 onward: Word's own first-page header is empty) holds
  the identity lines, then the title and the date of service. The footer of every page: "Copy of note DS-7Q2K9 version
  1, signed 14 Jan 2027. Changes to this file are not part of the signed note.", the synthetic line while the practice
  is synthetic-only, and "QuillMD Dictation Studio \u00b7 Page n of N".
- A table section (version 2): its heading, then a w:tbl (_table) - as wide as the text (TABLE_PERCENT fiftieths of a
  percent), fixed layout, its columns by note_document.column_widths over TABLE_TWIPS; the column titles its header row,
  marked to repeat at the top of each page; each row's cells in column order, each one paragraph holding exactly the
  cell's words, an empty cell an empty paragraph; rules above and below it and between its rows and its columns
  (RULE_EIGHTHS), none at its sides, no fill; no row kept from breaking across pages, so a row taller than a page runs
  on. Its two paragraph styles (NoteColumn, NoteCell) are written into styles.xml only for a file that draws a table -
  no new part - so a note without a table gives version 1's bytes. A section holding no row draws no table.
- Version 3 (the lead's D958; note_document's STRONG): a cell's bold run - note_document.cell_pieces, the one split -
  is its own run marked bold (<w:b/><w:bCs/>), the joining words around it plain runs of the cell's style; a row whose
  first cell has a bold run (note_document.rule_above: a leg said on its own that opens it) has a heavier top border on
  each of its cells (SIDE_RULE_EIGHTHS, in each w:tcPr after its width, as CT_TcPr orders them) - the table's own
  borders untouched. A note with no bold run gives version 2's bytes.
- The file is not protected: doctors edit and paste. Its own gate, problems(content), runs on every file render makes,
  before a byte is returned: this writer's parts, in its order, stored, dated, well-formed, no DTD, no field but PAGE and
  NUMPAGES - read from each part's XML STRUCTURE, its elements and attributes (_fields; the lead's D800 (3), after lane
  B's combined refutation, ACTS-R3-2: a scan of the raw bytes read the note's own words as fields, so a typed "instrText"
  made every Sign fail), never from character data, which the note's words are - and the house Word package gate
  (studio.fable.docx_package.safe_package) giving the same bytes back - it removes nothing and refuses nothing (SPEC
  3.8's proof). A file with a problem is never returned.
"""
from __future__ import annotations

import io
import zipfile
import zlib
from xml.parsers import expat
from xml.sax.saxutils import escape

from studio.fable import docx_package

from . import note_document

VERSION = 'note-docx@3'
FIXED_DATE = (1980, 1, 1, 0, 0, 0)
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
RELATIONSHIP = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
XML_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
PART_NAMES = ('[Content_Types].xml', '_rels/.rels', 'word/document.xml', 'word/_rels/document.xml.rels',
              'word/styles.xml', 'word/settings.xml', 'word/header1.xml', 'word/header2.xml', 'word/footer1.xml',
              'word/footer2.xml')
ALLOWED_FIELDS = (' PAGE ', ' NUMPAGES ')
# A table (version 2), in Word's own units, each a named scalar (DS-27's scan reads no number in a collection): its width
# TABLE_PERCENT fiftieths of a percent of the text's (all of it); its columns sharing TABLE_TWIPS, the page's width less
# its two margins (the section's w:pgSz and w:pgMar, _document); its rules RULE_EIGHTHS eighths of a point; a cell's
# text CELL_SIDE_TWIPS from its sides and CELL_EDGE_TWIPS from its rules
TABLE_PERCENT = 5000
TABLE_TWIPS = 12240 - 2 * 1080
RULE_EIGHTHS = 4
# version 3 (D958): the heavier top border of a row whose first cell opens with a bold run (note_document.rule_above)
SIDE_RULE_EIGHTHS = 12
CELL_SIDE_TWIPS = 80
CELL_EDGE_TWIPS = 40
# ACTS-R3-2 (D800 (3)): a complex field's parts, elements of any namespace - never character data
COMPLEX_FIELD_PARTS = ('fldChar', 'instrText', 'delInstrText')


class WordRefused(Exception):
    """The Word file this writer made failed its own gate (problems): no bytes are returned."""

    def __init__(self, found):
        super().__init__('The Word file could not be made as signed.')
        self.problems = tuple(found)


def _t(text: str, bold: bool = False) -> str:
    """One run of text (the string is escaped here, and only here); ``bold`` marks it bold (version 3: a cell's bold
    run, D958)."""
    marks = '<w:rPr><w:b/><w:bCs/></w:rPr>' if bold else ''
    return f'<w:r>{marks}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def _paragraph(style: str, inner: str) -> str:
    return f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr>{inner}</w:p>'


def _content_types() -> str:
    main = 'application/vnd.openxmlformats-officedocument.wordprocessingml'
    overrides = (('/word/document.xml', f'{main}.document.main+xml'), ('/word/styles.xml', f'{main}.styles+xml'),
                 ('/word/settings.xml', f'{main}.settings+xml'), ('/word/header1.xml', f'{main}.header+xml'),
                 ('/word/header2.xml', f'{main}.header+xml'), ('/word/footer1.xml', f'{main}.footer+xml'),
                 ('/word/footer2.xml', f'{main}.footer+xml'))
    return (XML_HEAD + f'<Types xmlns="{docx_package.CONTENT_TYPES_NS}">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            + ''.join(f'<Override PartName="{name}" ContentType="{kind}"/>' for name, kind in overrides)
            + '</Types>')


def _relationships(rows) -> str:
    return (XML_HEAD + f'<Relationships xmlns="{docx_package.RELATIONSHIPS_NS}">'
            + ''.join(f'<Relationship Id="{ident}" Type="{RELATIONSHIP}{kind}" Target="{target}"/>'
                      for ident, kind, target in rows)
            + '</Relationships>')


def _styles(tables: bool = False) -> str:
    """The style part; a file that draws a table (``tables``) also holds its two paragraph styles."""
    def style(ident, name, ppr='', rpr=''):
        return (f'<w:style w:type="paragraph" w:customStyle="1" w:styleId="{ident}"><w:name w:val="{name}"/>'
                f'<w:basedOn w:val="Normal"/><w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>')

    return (XML_HEAD + f'<w:styles xmlns:w="{W}">'
            '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Arial" '
            'w:cs="Arial"/><w:sz w:val="20"/><w:szCs w:val="20"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr><w:spacing w:after="60" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
            '</w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/>'
            '</w:style>'
            + style('NoteLetterhead', 'Note letterhead', '<w:spacing w:after="120"/>',
                    '<w:b/><w:bCs/><w:sz w:val="30"/><w:szCs w:val="30"/>')
            + style('NoteTitle', 'Note title', '<w:spacing w:before="120" w:after="80"/>',
                    '<w:b/><w:bCs/><w:sz w:val="25"/><w:szCs w:val="25"/>')
            + style('NoteLine', 'Note line', '<w:spacing w:after="20"/>')
            + style('NoteHeading', 'Note heading', '<w:keepNext/><w:spacing w:before="220" w:after="40"/>',
                    '<w:b/><w:bCs/>')
            + style('NoteBody', 'Note body')
            + style('NoteItem', 'Note item', '<w:ind w:left="400" w:hanging="400"/>')
            + style('NoteItemMore', 'Note item continued', '<w:ind w:left="400"/>')
            + style('NoteSignature', 'Note signature', '<w:spacing w:before="320"/>')
            + style('NoteSmall', 'Note small', '<w:spacing w:after="0"/>', '<w:sz w:val="16"/><w:szCs w:val="16"/>')
            + (style('NoteColumn', 'Note column title', '<w:spacing w:after="0"/>', '<w:b/><w:bCs/>')
               + style('NoteCell', 'Note cell', '<w:spacing w:after="0"/>') if tables else '')
            + '</w:styles>')


def _settings() -> str:
    return (XML_HEAD + f'<w:settings xmlns:w="{W}"><w:defaultTabStop w:val="720"/>'
            '<w:characterSpacingControl w:val="doNotCompress"/><w:compat><w:compatSetting w:name="compatibilityMode" '
            'w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>')


def _drawn(section) -> bool:
    """Whether ``section`` draws a table: a table section holding a row."""
    return isinstance(section, note_document.TableSection) and bool(section.rows)


def _cell(width, style, text, strong=None, above=False) -> str:
    """One cell ``width`` twips wide: one paragraph of ``style`` holding ``text`` - an empty cell an empty paragraph (a
    cell holds at least one). Version 3 (D958): with a bold run ``strong``, its pieces (note_document.cell_pieces) as
    runs, the run's marked bold; with ``above``, the heavier top border of its row (rule_above)."""
    border = (f'<w:tcBorders><w:top w:val="single" w:sz="{SIDE_RULE_EIGHTHS}" w:space="0" w:color="000000"/>'
              '</w:tcBorders>') if above else ''
    if not text:
        inner = ''
    elif strong is None:
        inner = _t(text)
    else:
        inner = ''.join(_t(piece, bold) for bold, piece in note_document.cell_pieces(text, strong))
    return (f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{border}</w:tcPr>'
            + _paragraph(style, inner) + '</w:tc>')


def _table(section) -> str:
    """A table section's table (the module): its properties in the schema's order (CT_TblPr), its grid, its header row
    of column titles, then each row's cells."""
    widths = note_document.column_widths(TABLE_TWIPS, len(section.columns))
    rule = f'w:val="single" w:sz="{RULE_EIGHTHS}" w:space="0" w:color="000000"'
    head = ('<w:tr><w:trPr><w:tblHeader/></w:trPr>'
            + ''.join(_cell(width, 'NoteColumn', title) for width, title in zip(widths, section.columns)) + '</w:tr>')
    rows = ''.join('<w:tr>' + ''.join(_cell(width, 'NoteCell', text, row.strong[at] if row.strong else None,
                                            note_document.rule_above(row))
                                      for at, (width, text) in enumerate(zip(widths, row.cells)))
                   + '</w:tr>' for row in section.rows)
    return (f'<w:tbl><w:tblPr><w:tblW w:w="{TABLE_PERCENT}" w:type="pct"/>'
            f'<w:tblBorders><w:top {rule}/><w:left w:val="nil"/><w:bottom {rule}/><w:right w:val="nil"/>'
            f'<w:insideH {rule}/><w:insideV {rule}/></w:tblBorders><w:tblLayout w:type="fixed"/>'
            f'<w:tblCellMar><w:top w:w="{CELL_EDGE_TWIPS}" w:type="dxa"/><w:left w:w="{CELL_SIDE_TWIPS}" w:type="dxa"/>'
            f'<w:bottom w:w="{CELL_EDGE_TWIPS}" w:type="dxa"/><w:right w:w="{CELL_SIDE_TWIPS}" w:type="dxa"/>'
            '</w:tblCellMar></w:tblPr><w:tblGrid>' + ''.join(f'<w:gridCol w:w="{width}"/>' for width in widths)
            + '</w:tblGrid>' + head + rows + '</w:tbl>')


def _document(document) -> str:
    body = [_paragraph('NoteLetterhead', _t(document.letterhead)), _paragraph('NoteTitle', _t(document.title))]
    body += [_paragraph('NoteLine', _t(line.printed)) for line in document.identity]
    body += [_paragraph('NoteLine', _t(line.printed)) for line in document.header]
    for section in document.sections:
        body.append(_paragraph('NoteHeading', _t(section.heading)))
        if _drawn(section):
            body.append(_table(section))
        for item in section.items:
            for index, paragraph in enumerate(item.paragraphs):
                if not item.number:
                    body.append(_paragraph('NoteBody', _t(paragraph.text)))
                elif index == 0:
                    body.append(_paragraph('NoteItem', _t(item.number) + '<w:r><w:tab/></w:r>' + _t(paragraph.text)))
                else:
                    body.append(_paragraph('NoteItemMore', _t(paragraph.text)))
    body.append(_paragraph('NoteSignature', _t(document.signature_line)))
    section = ('<w:sectPr><w:headerReference w:type="first" r:id="rId3"/><w:headerReference w:type="default" '
               'r:id="rId4"/><w:footerReference w:type="first" r:id="rId5"/><w:footerReference w:type="default" '
               'r:id="rId6"/><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1080" w:right="1080" w:bottom="1080" '
               'w:left="1080" w:header="720" w:footer="720" w:gutter="0"/><w:titlePg/></w:sectPr>')
    return XML_HEAD + f'<w:document xmlns:w="{W}" xmlns:r="{R}"><w:body>' + ''.join(body) + section + \
        '</w:body></w:document>'


def _header(paragraphs) -> str:
    return XML_HEAD + f'<w:hdr xmlns:w="{W}" xmlns:r="{R}">' + (''.join(paragraphs) or '<w:p/>') + '</w:hdr>'


def _footer(document) -> str:
    copy = (f'Copy of note {document.reference} version {document.note_version}, signed {document.signed_day}. '
            'Changes to this file are not part of the signed note.')
    lines = [_paragraph('NoteSmall', _t(copy))]
    if document.synthetic:
        lines.append(_paragraph('NoteSmall', _t(note_document.SYNTHETIC_LINE)))
    lines.append(_paragraph('NoteSmall', _t(f'{note_document.MARK}{note_document.SEPARATOR}Page ')
                            + '<w:fldSimple w:instr=" PAGE "><w:r><w:t>1</w:t></w:r></w:fldSimple>' + _t(' of ')
                            + '<w:fldSimple w:instr=" NUMPAGES "><w:r><w:t>1</w:t></w:r></w:fldSimple>'))
    return XML_HEAD + f'<w:ftr xmlns:w="{W}" xmlns:r="{R}">' + ''.join(lines) + '</w:ftr>'


def _parts(document) -> dict:
    running = [_paragraph('NoteSmall', _t(line)) for line in document.running_header]
    return {
        '[Content_Types].xml': _content_types(),
        '_rels/.rels': _relationships([('rId1', 'officeDocument', 'word/document.xml')]),
        'word/document.xml': _document(document),
        'word/_rels/document.xml.rels': _relationships([
            ('rId1', 'styles', 'styles.xml'), ('rId2', 'settings', 'settings.xml'), ('rId3', 'header', 'header1.xml'),
            ('rId4', 'header', 'header2.xml'), ('rId5', 'footer', 'footer1.xml'), ('rId6', 'footer', 'footer2.xml')]),
        'word/styles.xml': _styles(any(_drawn(section) for section in document.sections)),
        'word/settings.xml': _settings(),
        'word/header1.xml': _header([]),  # the first page's: empty (page 1 prints the identity lines in the body)
        'word/header2.xml': _header(running),
        'word/footer1.xml': _footer(document),
        'word/footer2.xml': _footer(document),
    }


def _zip(parts: dict) -> bytes:
    """The package, its entries as the house gate rebuilds them (zipfile.ZipInfo(name, date_time), stored), in
    PART_NAMES' order."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as archive:
        for name in PART_NAMES:
            entry = zipfile.ZipInfo(name, date_time=FIXED_DATE)
            entry.compress_type = zipfile.ZIP_STORED
            archive.writestr(entry, parts[name].encode('utf-8'))
    return out.getvalue()


def _well_formed(data: bytes) -> bool:
    parser = expat.ParserCreate()

    def refuse(*args):
        raise ValueError('a DTD')
    parser.StartDoctypeDeclHandler = refuse
    try:
        parser.Parse(data, True)
    except (expat.ExpatError, ValueError):
        return False
    return True


def _fields(data: bytes) -> list | None:
    """The fields one part's XML STRUCTURE holds (ACTS-R3-2, the lead's D800 (3)): each field instruction - an attribute
    named `instr` (Word's w:instr) on any element, and every w:fldSimple's, '' when it names none - and, for a complex
    field, the name of each of its parts (COMPLEX_FIELD_PARTS, in any namespace); read by expat from elements and
    attributes alone, so the note's own words, which are character data, are never a field. None when the part does not
    parse (the well-formedness check names that)."""
    found = []
    parser = expat.ParserCreate(namespace_separator=' ')

    def start(name, attributes):
        local = name.rsplit(' ', 1)[-1]
        if local in COMPLEX_FIELD_PARTS:
            found.append(local)
        instruction = next((value for key, value in attributes.items() if key.rsplit(' ', 1)[-1] == 'instr'), None)
        if instruction is not None or local == 'fldSimple':
            found.append(instruction if instruction is not None else '')
    parser.StartElementHandler = start
    try:
        parser.Parse(data, True)
    except expat.ExpatError:
        return None
    return found


def problems(content) -> list:
    """Why ``content`` is not a Word file this writer makes, as fixed phrases (never a word of the note); [] when it
    is one (the module says what is checked)."""
    if not isinstance(content, bytes):
        return ['not bytes']
    try:
        archive = zipfile.ZipFile(io.BytesIO(content))
    except (zipfile.BadZipFile, zipfile.LargeZipFile, ValueError, OSError):
        return ['not a zip archive']
    found = []
    with archive:
        infos = archive.infolist()
        if tuple(info.filename for info in infos) != PART_NAMES:
            found.append("the parts are not this writer's, in its order")
        for info in infos:
            if info.compress_type != zipfile.ZIP_STORED or info.date_time != FIXED_DATE:
                found.append('a part is not stored as this writer stores it')
            try:
                data = archive.read(info)
            except (zipfile.BadZipFile, zlib.error, EOFError, OSError, ValueError, RuntimeError):
                found.append('a part cannot be read')
                continue
            if not _well_formed(data):
                found.append('a part is not well-formed XML')
            fields = _fields(data)  # its structure (ACTS-R3-2): a part that does not parse is refused just above
            if fields and any(field not in ALLOWED_FIELDS for field in fields):
                found.append('a field other than PAGE and NUMPAGES')
    try:
        if docx_package.safe_package(content) != content:
            found.append('the house Word gate changes it')
    except docx_package.PackageRefused:
        found.append('the house Word gate refuses it')
    return found


def render(document) -> bytes:
    """The Word file of ``document`` (see the module), returned only when problems() finds nothing."""
    document = note_document.verified(document)
    data = _zip(_parts(document))
    found = problems(data)
    if found:
        raise WordRefused(found)
    return data
