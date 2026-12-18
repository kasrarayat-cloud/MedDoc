"""Release 4.6 (R46-F): a photo or scan made into the PDF pages the coding review reads - in a bounded child, never in
the web: the converter service's in production, the worker's own in tests and local runs, exactly where a Word file's
conversion runs (studio.fable.conversion.convert_in_child; studio.fable.document.convert_upload). Django-free; Pillow
(and pillow-heif, for HEIC/HEIF) is imported only here, inside the child.

What the child does, in order, and why:

- Nothing is decoded before its size is known. The file's bytes are held to MAX_BYTES first; it is then opened for its
  header alone (Pillow reads a picture's size there), by its own format's decoder only (Pillow's formats=[...]: never
  another kind than the one its name and bytes agree on - studio.fable.formats.agrees, checked again first), with
  Pillow's own decompression-bomb guard set to MAX_PIXELS and its warning raised as an error. Every page's size is
  then checked here against MAX_PIXELS, and the running sum against MAX_TOTAL_PIXELS, before that page is decoded -
  Pillow checks only a file's first picture, never a TIFF's later pages. A decompression bomb is refused, never
  decoded.
- Every page of a TIFF is kept, in order, up to MAX_PAGES; a file with more is refused, never cut short. A JPEG, PNG,
  WebP or HEIC/HEIF is one page: its first picture (an animation's later frames, a HEIC's other images - a burst, a
  depth map - are not pages of a document).
- The photo's orientation (its EXIF Orientation, on every TIFF page its own) is applied, so each page is upright as the
  camera was held.
- A page's shape is its file's (repair round 2, the re-attack's R46C-2: a fax's standard mode, 1728 x 1078 dots at 204
  across and 98 down an inch, became an 11 x 6.86 inch landscape page, its text squashed to 0.48 of its height, called
  wider than tall and never low-resolution): where the file gives two different dots-an-inch figures across and down
  (Pillow's info['dpi'] - a PNG's pHYs, a JPEG's JFIF density - and a TIFF page's own resolution tags), each of its
  pixels is pixel_aspect() as wide as it is tall, and every shape decision reads the page's true shape, width / across
  by height / down: too wide, the cut and its rows, the PDF page's size. Its pixels are never resampled for it - no row
  is invented: its PDF page takes the true shape and its picture is drawn into it, stretched by the page's own
  placement - so a reader sees the page as it was sent, and the page check's lower dpi figure reads its coarser axis (a
  standard-mode fax: 98, low-resolution). A turn upright that trades its width and height (Orientation 5 to 8) trades
  the figures too. Figures equal or within 1% of each other (ASPECT_SAME), missing, zero, negative, not numbers, more
  than ASPECT_MOST (4) times apart, or with no unit: square pixels, every byte as before.
- A page whose longer side is more than MAX_RATIO times its shorter side is never squeezed onto one PDF page (the
  clinical lens's R46-LENS-2, the lead's D1091: a phone's long screenshot, 1170 x 14000 pixels, became a page under an
  inch wide, its text about 2 points tall). A tall one is cut, top to bottom, into the fewest pages at most CUT_RATIO
  times as tall as wide, each aimed at the same height (repair round 2, the re-attack's R46C-1: the last of pages cut
  at the most rows could be a sliver of one row, which the page check called wider than it is tall): each ends with
  the most even row - the least spread of its greys, the last such row on a tie: a gap between lines of text on any
  background, where least ink, the brightest row, is a line of text on a dark-mode screenshot - in a window of a
  CUT_SHARE-th of a page of the most rows around its aim, held so that no page passes the most rows, none is as wide
  as it is tall and none is under half its aim; the next begins with the row after it, the last holds what is left,
  so no row is dropped or repeated and the pages stay in order; each cut page counts toward MAX_PAGES, checked before
  any is cut (pieces). KNOWN LIMIT of the fewest pages: where they leave fewer rows to spare than a line of text is
  tall, a cut's window can hold no gap between lines, and that cut runs through a line at its most even row - the
  lens's own 1170 x 14000 screenshot: six pages of 2,340 rows hold 14,040, 40 rows to spare in all, and every cut into
  six crosses one line (tests/test_r46_formats.py proves it and holds this cut to that one). A wide one (a panorama)
  is refused (TOO_WIDE): it is no page of a document, and cut it would split each line of its text.
- Colours a PDF picture cannot hold as they are become ones it can: transparency is laid on white; palette, CMYK, YCbCr,
  LAB and HSV pictures become RGB; 16-bit grey becomes 8-bit grey (a 32-bit grey whose values fit 16 bits likewise);
  two-tone pages stay two-tone. A floating-point or otherwise unreadable picture is refused.
- A page longer than MAX_SIDE pixels on its longer side is scaled down to it (LANCZOS; its shape kept, its pixels'
  figures read before); a smaller page keeps its pixels. The pixel ceilings and MAX_SIDE count pixels, whatever their
  shape.
- Each page is one picture covering one PDF page whose longer side is PAGE_LONG_SIDE points (11 inches, a Letter page's
  longer side) and whose shape is the page's own (page_size) - so release 4.5's page check reads it exactly as it reads
  a scanned page: a picture, low_resolution
  where the page holds under 150 pixels an inch of it, sideways where it is wider than it is tall. Every page cut from
  one picture is drawn at one scale, the one at which a page of the most rows is PAGE_LONG_SIDE tall: its text is as
  large on each, and a short last page is never enlarged.
- Two-tone pages are kept losslessly (Flate, one bit a pixel); every other page as a JPEG of JPEG_QUALITY. The PDF is
  written here, object by object, holding nothing but the pages - no date, producer, identifier or EXIF (a phone's
  location stays in the original alone), and each picture its pixels alone: no comment, text chunk, XMP or colour
  profile of the upload (release 4.6, R46-SEC-2: encode) - so the same picture always gives the same bytes and a
  later round reads back
  the same stored view (studio.jobs._keep_view). A PDF that would pass docx_package.MAX_PDF_BYTES, the most a request
  can carry, is refused once it passes it, before any more is encoded.

The ceilings, and why these:
- MAX_BYTES, 15 MiB: the upload's own limit (settings.MAX_UPLOAD_BYTES; the converter takes no more, MAX_REQUEST_BYTES;
  a test holds the three equal), so a file the store took is never refused here for its size, and nothing larger is
  ever opened.
- MAX_PIXELS, 50 million a page: a 48-megapixel phone photo (8,064 x 6,048) and a Letter page scanned at 600 dpi (33.7
  million) fit; a page of more is no document photo this needs, and decoding it costs up to 200 MB of memory.
- MAX_TOTAL_PIXELS, 2,000 million: 200 Letter pages scanned at 300 dpi (1,683 million) fit; it bounds what one file can
  make the child decode.
- MAX_PAGES, 200: release 4.5's page check reads a file's first 200 pages (studio.pagecheck.MAX_PAGES; a test holds the
  two equal), so every page of a scan is checked.
- MAX_SIDE, 3,300 pixels: 300 pixels an inch on an 11-inch page, the resolution documents are scanned at; nothing a
  reader or the coding review can use is lost, and a 48-megapixel photo's page stays a few megabytes.
- MAX_RATIO 3, CUT_RATIO 2, CUT_SHARE 6 (the lead's D1091): a Letter page is 1.29 times as tall as wide, a phone's
  screen about 2.2; past three times, one page would shrink a picture's text below what a reader or the coding review
  can use. A cut page of at most twice its width keeps a phone screenshot's pixels (1,170 wide: 5.5 inches at 213 an
  inch), and a sixth of such a page around a cut's aim (390 rows) holds several lines of such text, so a gap between
  them is there to cut at.
- The time and memory are a Word conversion's (docx_package.CONVERT_SECONDS, CONVERT_MEMORY_BYTES), so the converter's
  stop timeout and the worker's wait for it hold unchanged.
"""
from __future__ import annotations

import io
import math
import numbers
import warnings
import zlib
from typing import NamedTuple, Optional

from . import formats
from .docx_package import MAX_PDF_BYTES

MAX_BYTES = 15 * 1024 * 1024
MAX_PIXELS = 50_000_000
MAX_TOTAL_PIXELS = 2_000_000_000
MAX_PAGES = 200
MAX_SIDE = 3300
PAGE_LONG_SIDE = 792  # points: 11 inches
JPEG_QUALITY = 90
# release 4.6 (R46-LENS-2): a page longer than MAX_RATIO times its width is cut into the fewest pages of at most
# CUT_RATIO times its width, each cut in a window of a CUT_SHARE-th of such a page around its aim (repair round 2,
# R46C-1); one wider than MAX_RATIO times its height is refused
MAX_RATIO, CUT_RATIO, CUT_SHARE = 3, 2, 6
# repair round 2 (R46C-2): a file's two dots-an-inch figures make its pixels as wide as down / across where they are
# more than ASPECT_SAME times apart (1%) and at most ASPECT_MOST times (a fax's 204 x 98 is 2.08; past 4, no picture of
# a document - a figure misread); else square
ASPECT_SAME, ASPECT_MOST = 1.01, 4
PILLOW_FORMATS = {formats.JPEG: 'JPEG', formats.PNG: 'PNG', formats.HEIF: 'HEIF', formats.TIFF: 'TIFF',
                  formats.WEBP: 'WEBP'}
# Why a picture was refused (PictureRefused.code): the converter service answers it as a refusal's reason, and the
# worker reads it into the member's sentence (studio.fable.document.PICTURE_REFUSED_TEXT)
TOO_MANY_PIXELS, TOO_MANY_PAGES, TOO_LARGE, UNREADABLE = 'too_many_pixels', 'too_many_pages', 'too_large', 'unreadable'
TOO_WIDE = 'too_wide'  # release 4.6 (R46-LENS-2): a panorama, more than MAX_RATIO times wider than tall
REFUSALS = (TOO_MANY_PIXELS, TOO_MANY_PAGES, TOO_LARGE, UNREADABLE, TOO_WIDE)
_ORIENTATION = 0x0112  # EXIF and TIFF tag 274
_TURNED = (5, 6, 7, 8)  # the orientations whose turn upright trades a page's width and height
_X_RESOLUTION, _Y_RESOLUTION, _RESOLUTION_UNIT = 282, 283, 296  # a TIFF page's own resolution tags
_RESOLUTION_UNITS = (None, 2, 3)  # none given (TIFF's default, the inch), the inch, the centimetre: dots per a length
_WITH_ALPHA = ('LA', 'La', 'PA', 'RGBA', 'RGBa')
_AS_RGB = ('P', 'CMYK', 'YCbCr', 'LAB', 'HSV', 'RGBX')


class PictureRefused(Exception):
    """The picture is not made into PDF pages: ``code`` is one of REFUSALS; the message, in fixed words, is the
    operator's (it names no part of the picture)."""

    def __init__(self, code, reason):
        super().__init__(reason)
        self.code = code


class Page(NamedTuple):
    width: int  # pixels
    height: int
    entries: bytes  # the image dictionary's colour space, bit depth and filter
    data: bytes  # the image stream
    box: Optional[tuple] = None  # the PDF page's size in points: a cut page's (pieces); None for page_size's


def pdf_of(fmt: str, data: bytes) -> bytes:
    """The PDF of ``data``, a picture file of ``fmt`` (one of formats.PICTURE_FORMATS); PictureRefused otherwise. Run in
    a bounded child: the module's docstring says what it does, in order."""
    if fmt not in formats.PICTURE_FORMATS or not formats.agrees(fmt, data):
        raise PictureRefused(UNREADABLE, 'its bytes are not a picture of its format')
    if len(data) > MAX_BYTES:
        raise PictureRefused(TOO_LARGE, f'a file larger than {MAX_BYTES:,} bytes')
    image = _pillow(fmt)
    previous = image.MAX_IMAGE_PIXELS
    image.MAX_IMAGE_PIXELS = MAX_PIXELS  # Pillow's own guard, a second one behind the checks below
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', image.DecompressionBombWarning)
            try:
                picture = image.open(io.BytesIO(data), formats=[PILLOW_FORMATS[fmt]])
            except (image.DecompressionBombError, image.DecompressionBombWarning):
                raise PictureRefused(TOO_MANY_PIXELS, f'a picture larger than {MAX_PIXELS:,} pixels') from None
            try:
                pages = list(_pages(image, picture, fmt))
            finally:
                picture.close()
    except PictureRefused:
        raise
    except Exception as exc:  # noqa: BLE001 - a picture its own decoder cannot read is refused, never guessed at
        raise PictureRefused(UNREADABLE, f'the picture could not be read ({type(exc).__name__})') from None
    finally:
        image.MAX_IMAGE_PIXELS = previous
    if not pages:
        raise PictureRefused(UNREADABLE, 'the picture holds no page')
    return pdf(pages)


def _pillow(fmt):
    """PIL.Image, with pillow-heif's opener registered for HEIC/HEIF: a library that cannot be loaded refuses the file
    (fail closed), never another decoder in its place."""
    from PIL import Image

    if fmt == formats.HEIF:
        try:
            import pillow_heif

            pillow_heif.register_heif_opener()
        except Exception as exc:  # noqa: BLE001 - no HEIC library: the file cannot be read here
            raise PictureRefused(UNREADABLE, f'the HEIC library could not be loaded ({type(exc).__name__})') from None
    return Image


def _pages(image, picture, fmt):
    """Each page of ``picture`` as a Page, in order - a TIFF's every page, any other picture's first, a tall one cut
    into pages (pieces) - each size checked before the page is decoded, every page made counted against MAX_PAGES, and
    the encoded size against MAX_PDF_BYTES as it grows."""
    total = encoded = made = 0
    for index in range(MAX_PAGES + 1 if fmt == formats.TIFF else 1):
        if index:
            try:
                picture.seek(index)
            except EOFError:
                return
        if index == MAX_PAGES:
            raise PictureRefused(TOO_MANY_PAGES, f'a scan of more than {MAX_PAGES} pages')
        width, height = picture.size
        if width < 1 or height < 1:
            raise PictureRefused(UNREADABLE, 'a page with no pixels')
        if width * height > MAX_PIXELS:
            raise PictureRefused(TOO_MANY_PIXELS, f'a page larger than {MAX_PIXELS:,} pixels')
        total += width * height
        if total > MAX_TOTAL_PIXELS:
            raise PictureRefused(TOO_LARGE, f'pages of more than {MAX_TOTAL_PIXELS:,} pixels in all')
        # repair round 2 (R46C-2): the page's figures and its turn, read before it is turned upright - Pillow drops a
        # TIFF page's orientation as it turns it on loading
        aspect = pixel_aspect(resolution(picture, fmt))
        if turns(picture):
            aspect = 1 / aspect  # its width and height trade places, and its figures with them
        for piece, box in pieces(flattened(image, upright(image, picture)), made, aspect):
            made += 1
            if made > MAX_PAGES:
                raise PictureRefused(TOO_MANY_PAGES, f'a scan of more than {MAX_PAGES} pages')
            page = encode(scaled(image, piece), box)
            encoded += len(page.data)
            if encoded > MAX_PDF_BYTES:
                raise PictureRefused(TOO_LARGE, 'pages larger than a request can carry')
            yield page


def pieces(page, made: int = 0, aspect: float = 1.0):
    """The pages ``page`` (upright, in a mode a PDF picture holds; each of its pixels ``aspect`` as wide as it is tall,
    pixel_aspect's) is made into, in order, each (its picture, its PDF page's size in points, or None for page_size's
    of square pixels): ``page`` itself, unless the longer side of its true shape - its width ``across`` in rows, its
    height - is more than MAX_RATIO times the shorter (repair round 2, R46C-2: every shape decision reads the true
    shape). Then a wide page is refused (TOO_WIDE), and a tall one is cut, top to bottom, into the fewest pages of at
    most CUT_RATIO times its true width (``limit`` rows; ``count`` pages), the k-th cut aimed at k / count of its
    height, so the pages are aimed at the same height (repair round 2, the re-attack's R46C-1). Each ends with the most
    even row (most_even) of a window of a CUT_SHARE-th of a page of the most rows around its aim, held so that the page
    passes no limit, is taller than its true width (``least``) and is at least half its aim, and that every page after
    it can be so too; the next begins with the row after it, and the last holds what is left - no row dropped or
    repeated - every one drawn at the scale at which a page of the most rows is PAGE_LONG_SIDE tall. TOO_MANY_PAGES,
    before any page is cut, when those pages would pass MAX_PAGES with the ``made`` pages before them (the caller counts
    each page)."""
    width, height = page.size
    across = width if aspect == 1.0 else width * aspect  # its true width, in rows
    if across > MAX_RATIO * height:
        raise PictureRefused(TOO_WIDE, f'a picture more than {MAX_RATIO} times wider than it is tall')
    if height <= MAX_RATIO * across:
        yield page, (None if aspect == 1.0 else page_size(width, height, aspect))
        return
    limit = CUT_RATIO * width if aspect == 1.0 else max(1, int(CUT_RATIO * across))  # the most rows a cut page holds
    count = -(-height // limit)  # the fewest pages that hold every row: height / limit, rounded up
    if made + count > MAX_PAGES:
        raise PictureRefused(TOO_MANY_PAGES, f'a picture cut into more than {MAX_PAGES} pages')
    half, scale = max(1, limit // CUT_SHARE) // 2, PAGE_LONG_SIDE / limit
    # every page taller than it is wide and at least half its aim, where its rows allow (a picture a few pixels wide)
    least = min(max(int(across) + 1, -(-height // (2 * count))), height // count)
    top = 0
    for index in range(1, count):
        aim = (index * height + count // 2) // count  # where this page ends and the next begins, rounded
        low = max(aim - half, top + least, height - (count - index) * limit)
        high = min(aim + half, top + limit, height - (count - index) * least)
        bottom = low + most_even(page.crop((0, low - 1, width, high)))  # its last row: one of rows low - 1 to high - 1
        yield page.crop((0, top, width, bottom)), (round(across * scale, 2), round((bottom - top) * scale, 2))
        top = bottom
    yield page.crop((0, top, width, height)), (round(across * scale, 2), round((height - top) * scale, 2))


def resolution(picture, fmt):
    """The current page's dots an inch across and down as its file gives them (two figures, unchecked), or None: a
    TIFF page's own resolution tags in a unit of length (Pillow's info['dpi'] keeps an earlier page's figures over a page
    whose unit is none); any other picture's Pillow info['dpi'] (a PNG's pHYs in metres, a JPEG's JFIF density in inches
    or centimetres, or else its EXIF resolution, one figure for both)."""
    if fmt == formats.TIFF:
        tags = getattr(picture, 'tag_v2', None)
        if tags is None or tags.get(_RESOLUTION_UNIT) not in _RESOLUTION_UNITS:
            return None
        return tags.get(_X_RESOLUTION), tags.get(_Y_RESOLUTION)
    return picture.info.get('dpi')


def pixel_aspect(dpi) -> float:
    """How wide one pixel is for its height, from ``dpi`` - a page's dots an inch across and down (resolution's): down /
    across where the two are positive numbers more than ASPECT_SAME (1%) and at most ASPECT_MOST (4) times apart (a
    fax's standard mode, 204 x 98: 0.48); else 1.0, square pixels as every picture was read before - figures equal or
    near, missing, zero, negative, not numbers or implausibly far apart."""
    if not isinstance(dpi, (tuple, list)) or len(dpi) != 2:
        return 1.0
    if not all(isinstance(figure, numbers.Real) and not isinstance(figure, bool) for figure in dpi):
        return 1.0
    across, down = float(dpi[0]), float(dpi[1])
    if not (math.isfinite(across) and math.isfinite(down)) or across <= 0 or down <= 0:
        return 1.0
    low, high = min(across, down), max(across, down)
    if high <= low * ASPECT_SAME or high > low * ASPECT_MOST:
        return 1.0
    return down / across


def turns(picture) -> bool:
    """Whether the current page's orientation (its EXIF Orientation, a TIFF page's own tag) turns it a quarter, so its
    width and height trade places - read before upright turns it."""
    return picture.getexif().get(_ORIENTATION, 1) in _TURNED


def most_even(strip) -> int:
    """The row of ``strip`` whose grey values spread least - the smallest sum of squared differences from the row's own
    mean, read from its histogram, in whole numbers - the last such row on a tie (repair round 2, the re-attack's
    R46C-1): a gap between lines of text on any background - white, black, a dark mode's near-black, a colour, a soft
    gradient down the page - where the brightest row (release 4.6's least ink) is a line of text on a dark page."""
    grey = strip if strip.mode == 'L' else strip.convert('L')
    width, rows = grey.size
    best, least = 0, None
    for row in range(rows):
        counts = grey.crop((0, row, width, row + 1)).histogram()
        total = sum(value * count for value, count in enumerate(counts))
        squares = sum(value * value * count for value, count in enumerate(counts))
        spread = width * squares - total * total  # width times the row's sum of squared differences from its mean
        if least is None or spread <= least:
            best, least = row, spread
    return best


def upright(image, picture):
    """The current page, decoded, turned as its orientation says (Pillow's exif_transpose: the EXIF Orientation, on a
    TIFF page its own tag)."""
    from PIL import ImageOps

    return ImageOps.exif_transpose(picture)


def flattened(image, page):
    """``page`` in a mode a PDF picture holds: '1', 'L' or 'RGB' (the module's docstring)."""
    mode = page.mode
    if mode in ('1', 'L', 'RGB') and 'transparency' not in page.info:
        return page
    if mode in _WITH_ALPHA or 'transparency' in page.info:
        layer = page.convert('RGBA')
        flat = image.alpha_composite(image.new('RGBA', layer.size, (255, 255, 255, 255)), layer).convert('RGB')
        return flat.convert('L') if mode in ('L', 'LA', 'La') else flat
    if mode in _AS_RGB:
        return page.convert('RGB')
    if mode.startswith('I;16'):
        return page.convert('I').point(lambda value: value * (1 / 256)).convert('L')
    if mode == 'I':
        low, high = page.getextrema()
        if low >= 0 and high <= 255:
            return page.convert('L')
        if low >= 0 and high <= 65535:
            return page.point(lambda value: value * (1 / 256)).convert('L')
    raise PictureRefused(UNREADABLE, f'a picture in a colour mode this cannot read ({mode})')


def scaled(image, page):
    """``page`` scaled down so its longer side is MAX_SIDE pixels (LANCZOS; a two-tone page is scaled as grey), or as it
    is when it is no longer."""
    width, height = page.size
    if max(width, height) <= MAX_SIDE:
        return page
    factor = MAX_SIDE / max(width, height)
    size = (max(1, round(width * factor)), max(1, round(height * factor)))
    source = page.convert('L') if page.mode == '1' else page
    return source.resize(size, image.Resampling.LANCZOS)


def encode(page, box=None) -> Page:
    """``page`` ('1', 'L' or 'RGB') as a PDF picture: a two-tone page Flate-compressed at one bit a pixel (Pillow's
    rows, packed and padded to a byte, white 1 - the PDF's own DeviceGray reading of one bit), any other a JPEG;
    ``box``: its PDF page's size in points, where pieces gave one. The picture is the page's pixels alone (the security
    lens's R46-SEC-2): the page - made here from the upload, never the opened file itself - has its metadata emptied
    first, for Pillow's JPEG writer reads a comment from it (a JPEG's COM segment, a PNG's 'comment' text chunk), and
    nothing else the upload carried - its text chunks, XMP, EXIF, colour profile - may ride along either."""
    width, height = page.size
    page.info = {}
    if page.mode == '1':
        return Page(width, height, b'/ColorSpace /DeviceGray /BitsPerComponent 1 /Filter /FlateDecode',
                    zlib.compress(page.tobytes(), 6), box)
    buffer = io.BytesIO()
    page.save(buffer, 'JPEG', quality=JPEG_QUALITY)
    space = b'/DeviceGray' if page.mode == 'L' else b'/DeviceRGB'
    return Page(width, height, b'/ColorSpace ' + space + b' /BitsPerComponent 8 /Filter /DCTDecode', buffer.getvalue(),
                box)


def page_size(width: int, height: int, aspect: float = 1.0) -> tuple:
    """A page's size in points for a picture of ``width`` x ``height`` pixels, each ``aspect`` as wide as it is tall
    (pixel_aspect's; repair round 2, R46C-2: the page's true shape): its longer side PAGE_LONG_SIDE, the other in
    proportion, to a hundredth of a point."""
    across = width if aspect == 1.0 else width * aspect
    if across >= height:
        return float(PAGE_LONG_SIDE), round(PAGE_LONG_SIDE * height / across, 2)
    return round(PAGE_LONG_SIDE * across / height, 2), float(PAGE_LONG_SIDE)


def pdf(pages) -> bytes:
    """A PDF of ``pages`` (Page), one picture covering each page: the catalog, the page tree, then each page, its
    content and its picture, and the cross-reference table - and nothing else."""
    out, offsets = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'), []

    def put(body: bytes):
        offsets.append(len(out))
        out.extend(b'%d 0 obj\n' % len(offsets) + body + b'\nendobj\n')

    kids = b' '.join(b'%d 0 R' % (3 + 3 * index) for index in range(len(pages)))
    put(b'<< /Type /Catalog /Pages 2 0 R >>')
    put(b'<< /Type /Pages /Kids [' + kids + b'] /Count %d >>' % len(pages))
    for index, page in enumerate(pages):
        first = 3 + 3 * index
        width, height = (b'%.2f' % side for side in (page.box or page_size(page.width, page.height)))
        content = b'q ' + width + b' 0 0 ' + height + b' 0 0 cm /Im0 Do Q'
        put(b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ' + width + b' ' + height + b'] /Resources << /XObject '
            b'<< /Im0 %d 0 R >> >> /Contents %d 0 R >>' % (first + 2, first + 1))
        put(b'<< /Length %d >>\nstream\n' % len(content) + content + b'\nendstream')
        put(b'<< /Type /XObject /Subtype /Image /Width %d /Height %d ' % (page.width, page.height) + page.entries
            + b' /Length %d >>\nstream\n' % len(page.data) + page.data + b'\nendstream')
    start = len(out)
    out.extend(b'xref\n0 %d\n0000000000 65535 f \n' % (len(offsets) + 1))
    out.extend(b''.join(b'%010d 00000 n \n' % offset for offset in offsets))
    out.extend(b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(offsets) + 1, start))
    return bytes(out)
