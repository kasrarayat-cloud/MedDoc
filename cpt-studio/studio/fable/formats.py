"""Release 4.6 (R46-F, the owner's D1075: "i want custoemr able to uplado atleast the famous formats"): the upload
formats beside PDF, Word (.docx) and plain text - old Word (.doc), RTF, OpenDocument text (.odt), and photos and scans
(JPEG, PNG, HEIC/HEIF, TIFF and WebP) - and the one test of a file's own bytes against its name. Django-free and with
nothing heavy imported: the web's upload check (studio.storage.media_type_for), the worker (studio.fable.document) and
the converter service (studio.converter_server, through studio.fable.conversion) all read this one table.

A file is accepted only when its bytes and its name's suffix agree (``agrees``): its suffix names the format, and its
own bytes - their magic number, and for a few formats a structure that sits at a fixed place - must be that format's. A
file whose bytes say another format is refused with a plain sentence (studio.storage), never guessed from either alone.
What each check reads, and why:

- .doc: an OLE2 compound file (its eight-byte signature, version 3 or 4) whose root storage holds a stream named
  WordDocument - what makes a compound file a Word 97-2003 document rather than a spreadsheet, a presentation or an
  e-mail kept in the same container. The directory is walked from the root's own entry through the file's allocation
  table, every step checked against the file's size and never visiting a sector or an entry twice.
- .rtf: '{\\rtf', the opening every RTF document starts with.
- .odt: a zip whose first entry is named 'mimetype', stored (not compressed), with no extra field, holding exactly
  'application/vnd.oasis.opendocument.text' - the place and form OpenDocument requires (ODF 1.2 part 3, 3.3), read from
  the zip's first header alone: no zip is opened here. An OpenDocument template, master document or web page, or a
  spreadsheet, holds another type there.
- .jpg/.jpeg: FF D8 FF. .png: its eight-byte signature. .tif/.tiff: 'II*\\0' or 'MM\\0*', or their BigTIFF forms.
  .webp: 'RIFF', a size, 'WEBP'.
- .heic/.heif: an ISO base-media file whose first box is 'ftyp', naming an HEVC-coded HEIF brand (heic, heix, heim,
  heis, hevc, hevx, hevm, hevs) as its major brand - or the generic mif1/msf1 with one of those among its compatible
  brands. AVIF, the same container around another codec, is not one of these formats here.

How each is made into the PDF the coding review reads lives in studio.fable.conversion (old Word, RTF, OpenDocument
text: LibreOffice) and studio.fable.pictures (photos and scans).
"""
from __future__ import annotations

DOC, RTF, ODT = 'doc', 'rtf', 'odt'
JPEG, PNG, HEIF, TIFF, WEBP = 'jpeg', 'png', 'heif', 'tiff', 'webp'
OFFICE_FORMATS = (DOC, RTF, ODT)  # converted by LibreOffice, as a Word package is
PICTURE_FORMATS = (JPEG, PNG, HEIF, TIFF, WEBP)  # made into PDF pages by studio.fable.pictures
FORMATS = OFFICE_FORMATS + PICTURE_FORMATS
# suffix -> (format, media type). The order is deliberate: a media type with two suffixes is downloaded under the later
# one (studio.customer.EXTENSIONS keeps the last suffix it meets): image/jpeg as .jpg, image/tiff as .tiff
SUFFIXES = {
    '.doc': (DOC, 'application/msword'),
    '.rtf': (RTF, 'application/rtf'),
    '.odt': (ODT, 'application/vnd.oasis.opendocument.text'),
    '.jpeg': (JPEG, 'image/jpeg'),
    '.jpg': (JPEG, 'image/jpeg'),
    '.png': (PNG, 'image/png'),
    '.heic': (HEIF, 'image/heic'),
    '.heif': (HEIF, 'image/heif'),
    '.tif': (TIFF, 'image/tiff'),
    '.tiff': (TIFF, 'image/tiff'),
    '.webp': (WEBP, 'image/webp'),
}
MEDIA_TYPES = {media_type: fmt for fmt, media_type in SUFFIXES.values()}  # media type -> format
OFFICE_TYPES = tuple(media_type for media_type, fmt in MEDIA_TYPES.items() if fmt in OFFICE_FORMATS)
PICTURE_TYPES = tuple(media_type for media_type, fmt in MEDIA_TYPES.items() if fmt in PICTURE_FORMATS)
# What a file whose bytes disagree with its suffix is said not to be (studio.storage's sentence: "The file is named
# <suffix> but is not <this>.")
NOUNS = {DOC: 'a Word document', RTF: 'an RTF document', ODT: 'an OpenDocument text document',
         JPEG: 'a JPEG picture', PNG: 'a PNG picture', HEIF: 'a HEIC or HEIF picture', TIFF: 'a TIFF picture',
         WEBP: 'a WebP picture'}

# --- the byte checks -------------------------------------------------------------------------------------------------
CFB_SIGNATURE = bytes.fromhex('d0cf11e0a1b11ae1')
WORD_STREAM = 'WordDocument'  # the stream every Word 97-2003 document's root storage holds ([MS-DOC] 2.1.1)
RTF_OPENING = b'{\\rtf'
PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
TIFF_OPENINGS = (b'II*\x00', b'MM\x00*', b'II+\x00', b'MM\x00+')  # classic TIFF and BigTIFF, either byte order
ODT_TYPE = b'application/vnd.oasis.opendocument.text'
HEVC_BRANDS = (b'heic', b'heix', b'heim', b'heis', b'hevc', b'hevx', b'hevm', b'hevs')
GENERIC_HEIF_BRANDS = (b'mif1', b'msf1')
MAX_FTYP_BYTES = 4096  # a file-type box lists a handful of brands; a longer one is not read

_FREE, _END = 0xFFFFFFFF, 0xFFFFFFFE  # a compound file's free sector, and the end of a chain
_MAX_REGULAR_SECTOR = 0xFFFFFFFA  # every number above it is a marker, never a sector
_NO_ENTRY = 0xFFFFFFFF  # a directory entry with no sibling or child
_STREAM, _ROOT = 2, 5  # directory entry types


def agrees(fmt: str, data: bytes) -> bool:
    """Whether ``data``'s own bytes are a file of ``fmt`` (one of FORMATS): the module's docstring says what each check
    reads. Never raises: any other format, or anything this cannot read, is False."""
    try:
        check = _CHECKS.get(fmt)
        return bool(check is not None and isinstance(data, (bytes, bytearray)) and check(bytes(data)))
    except Exception:  # noqa: BLE001 - a file this cannot read is not that format
        return False


def _is_word_97(data: bytes) -> bool:
    """An OLE2 compound file whose root storage holds a stream named WordDocument ([MS-CFB]; [MS-DOC] 2.1.1)."""
    if len(data) < 512 or not data.startswith(CFB_SIGNATURE) or data[28:30] != b'\xfe\xff':
        return False
    major, shift = _u16(data, 26), _u16(data, 30)
    if (major, shift) not in ((3, 9), (4, 12)):
        return False
    size = 1 << shift
    sectors = len(data) // size - 1  # the header fills the first sector's place
    if sectors <= 0:
        return False
    fat_count = _u32(data, 44)
    if fat_count > sectors:
        return False
    fat_sectors = [_u32(data, 76 + 4 * index) for index in range(109)][:fat_count]
    difat, difat_count, seen = _u32(data, 68), _u32(data, 72), set()
    per_difat = size // 4 - 1
    while len(fat_sectors) < fat_count and difat <= _MAX_REGULAR_SECTOR and difat_count:
        if difat in seen or difat >= sectors:
            return False
        seen.add(difat)
        start = (difat + 1) * size
        fat_sectors += [_u32(data, start + 4 * index) for index in range(per_difat)]
        difat, difat_count = _u32(data, start + 4 * per_difat), difat_count - 1
    fat_sectors = fat_sectors[:fat_count]
    if len(fat_sectors) < fat_count or any(sector >= sectors for sector in fat_sectors):
        return False
    per_fat = size // 4

    def next_sector(sector):
        page = sector // per_fat
        if page >= len(fat_sectors):
            return _END
        return _u32(data, (fat_sectors[page] + 1) * size + 4 * (sector % per_fat))

    entries, sector, visited = [], _u32(data, 48), set()
    while sector <= _MAX_REGULAR_SECTOR:
        if sector in visited or sector >= sectors:
            return False
        visited.add(sector)
        start = (sector + 1) * size
        entries += [data[start + 128 * index:start + 128 * (index + 1)] for index in range(size // 128)]
        sector = next_sector(sector)
    if sector != _END or not entries or entries[0][66] != _ROOT:
        return False
    # the root's children: a tree of siblings below the root entry's child, each visited once
    pending, met = [_u32(entries[0], 76)], set()
    while pending:
        number = pending.pop()
        if number == _NO_ENTRY:
            continue
        if number in met or number >= len(entries):
            return False
        met.add(number)
        entry = entries[number]
        if entry[66] == _STREAM and _entry_name(entry) == WORD_STREAM:
            return True
        pending += [_u32(entry, 68), _u32(entry, 72)]  # its left and right siblings
    return False


def _entry_name(entry: bytes) -> str:
    """A directory entry's name: its UTF-16 characters, the length (in bytes, with the closing NUL) as the entry gives
    it; '' for a length that is not one an entry can hold."""
    length = _u16(entry, 64)
    if not 2 <= length <= 64 or length % 2:
        return ''
    try:
        return entry[:length - 2].decode('utf-16-le')
    except UnicodeDecodeError:
        return ''


def _is_odt(data: bytes) -> bool:
    """A zip whose first entry is 'mimetype', stored with no extra field, holding exactly the OpenDocument text type."""
    if len(data) < 30 + 8 + len(ODT_TYPE) or not data.startswith(b'PK\x03\x04'):
        return False
    flags, method = _u16(data, 6), _u16(data, 8)
    stored, inflated = _u32(data, 18), _u32(data, 22)
    name_length, extra_length = _u16(data, 26), _u16(data, 28)
    return (not flags & 0x0009 and method == 0 and stored == inflated == len(ODT_TYPE)  # not encrypted, no descriptor
            and name_length == 8 and extra_length == 0 and data[30:38] == b'mimetype'
            and data[38:38 + len(ODT_TYPE)] == ODT_TYPE)


def _is_heif(data: bytes) -> bool:
    """An ISO base-media file whose first box, 'ftyp', names an HEVC-coded HEIF brand (the module's docstring)."""
    if len(data) < 16 or data[4:8] != b'ftyp':
        return False
    size = int.from_bytes(data[:4], 'big')
    if not 16 <= size <= min(len(data), MAX_FTYP_BYTES) or size % 4:
        return False
    major = data[8:12]
    compatible = {data[offset:offset + 4] for offset in range(16, size, 4)}
    return major in HEVC_BRANDS or (major in GENERIC_HEIF_BRANDS and bool(compatible.intersection(HEVC_BRANDS)))


def _u16(data: bytes, offset: int) -> int:
    return int.from_bytes(data[offset:offset + 2], 'little') if len(data) >= offset + 2 else 0


def _u32(data: bytes, offset: int) -> int:
    return int.from_bytes(data[offset:offset + 4], 'little') if len(data) >= offset + 4 else _FREE


_CHECKS = {
    DOC: _is_word_97,
    RTF: lambda data: data.startswith(RTF_OPENING),
    ODT: _is_odt,
    JPEG: lambda data: data.startswith(b'\xff\xd8\xff'),
    PNG: lambda data: data.startswith(PNG_SIGNATURE),
    HEIF: _is_heif,
    TIFF: lambda data: data[:4] in TIFF_OPENINGS,
    WEBP: lambda data: len(data) >= 12 and data[:4] == b'RIFF' and data[8:12] == b'WEBP',
}
