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
  than ASPECT_MOST (4) times apart, or with no unit: square pixels as before - and, for a picture that is not cut,
  every byte as repair round 1 made it (a cut one's pages are cut by this round's rule, by intent not round 1's: the
  re-attack's R46D-ID-1).
  KNOWN LIMIT (the re-attack's R46D-CP-2, the lead's D1104): the page check reads a picture's resolution at the size it
  is drawn at - its PDF page's longer side PAGE_LONG_SIDE, 11 inches - so a page longer than that as sent is read as
  sharper than it was sent: a standard-mode fax page longer than about 16.8 inches (1,650 of its 98-an-inch lines) is
  drawn at 150 or more of them an inch and is not warned low-resolution, where a Letter, A4 or legal page is.
- A page whose longer side is more than MAX_RATIO times its shorter side is never squeezed onto one PDF page (the
  clinical lens's R46-LENS-2, the lead's D1091: a phone's long screenshot, 1170 x 14000 pixels, became a page under an
  inch wide, its text about 2 points tall). A tall one is cut, top to bottom, into pages each at least as tall as it is
  wide - never wider than tall - and at most CUT_RATIO times as tall, no more of them than MAX_PAGES leaves with the
  pages before and the fewest a TIFF's later frames need (each cut page counts toward it: TOO_MANY_PAGES, before any is
  cut, when even the fewest would pass it; a TIFF's frames are read ahead for theirs from their headers alone, before
  any frame is cut, up to the first frame refused before its pixels are read: for its size or shape, or for a colour
  mode flattened refuses, read from its header, so that frame is refused as round 2 refused it, at its turn - repair
  round 4, the re-attack's R46E-BUDGET-1, the lead's D1106; the colour mode, repair round 5, the re-attack's
  R46F-WORDS-2, the lead's D1110. KNOWN LIMIT: a frame that fails only once its pixels are decoded - its data cut
  short, a 32-bit grey whose values pass 16 bits - is counted, so where the frames' fewest pages pass MAX_PAGES such a
  file is refused as too many pages before any frame is decoded, where round 2 refused it as unreadable). A strip
  under 1.5 rows across may take pages of one row (the re-attack's R46E-WORDS-1): over one row across, where its rows
  are odd in number and no such cutting fits, they are wider than tall, and under half a row across more than CUT_RATIO
  times as tall as wide. Of every such cutting it takes one whose least even cut is as even as any allows (repair round
  3, the re-attack's R46D-CP-1, the lead's D1104: round 2 kept the fewest pages, and where they left fewer rows to spare
  than a line of text is tall a cut ran through a line, in light mode too): a cut is as even as the row its page ends
  with, by that row's spread - how unevenly its greys spread (spreads); a row of one grey spreads none, as a gap between
  lines of text does on a plain background of any colour, where the brightest row (release 4.6's least ink) is a line of
  text on a dark page - then the fewest pages that allows, then, where that least even cut spreads any, the least sum of
  the cuts' spreads (repair round 4, the re-attack's R46E-CROSS-1, the lead's D1106: once a photo forced the worst up,
  round 3's cuts, each chosen in turn, could run through a line that a cutting at the same worst kept whole), each cut
  at the most even row that keeps all three, the one nearest its aim on a tie (pieces). Its rows are read only where
  they can decide the cut (repair round 4, R46E-TIME-1: round 3 read every row's spread, and a scan round 2 made in 45 s
  ran out of its time): first whether each row a page can end at, in some such cutting, is of one grey, then a row's
  spread only where no such cutting ends every page but the last at one - and only within its file's budget,
  SPREAD_BUDGET pixels whose spread is read, each frame's rows read times its width, spent frame by frame (repair round
  5, the re-attack's R46F-TIME-1, the lead's D1110: round 4 read them all, and a scan round 2 made in 43 s ran out of
  its time; counted in pixels by repair round 6, the re-attack's R46G-PHONE-1, the lead's D1115: round 5 counted 50,000
  rows, so a 750-wide phone screenshot past them was cut by round 2's rule, through its lines). A frame whose pixels to
  read would pass what its file has left is cut by round 2's rule instead, none of them read: the fewest pages, each
  cut at the most even row of a window of a sixth of a page of the most rows around its aim (round 2's code: its cuts
  exactly). Every frame takes the one-grey test first, not counted; a picture has fewer rows a page can end at than it
  has rows, so every picture within MAX_PIXELS alone keeps the exact rule, however narrow, and a scan of tall frames
  with no row of one grey reads its first frames' rows, one picture's pixels at most, and cuts the rest by round 2's
  rule (the lens's bigS_39.tif: the first of its 39). So
  wherever some such cutting ends every page but the last at a row of one grey, every page but the last ends at one:
  the lens's 1170 x 14000 screenshot, whose fewest pages, six, cannot keep every line whole, is cut into seven that do.
  KNOWN LIMIT (the re-attack's R46E-CROSS-1,
  the lead's D1106): a row's spread stands in for a gap between lines, and a row of little ink - a line's ascender tips
  or descender tails - can be more even than a photo's row, so where a photo forces the worst up a cut can still run
  through a line where every cutting that keeps the lines whole has a more uneven worst, more pages or a greater sum (at
  each of the 118 heights where the round-3 lens's photo sweeps still find one, keeping the lines whole at the same
  worst takes one page more). KNOWN LIMIT (n5, recorded in the lead's D1110): a frame past the budget is cut as round
  2 cut it, so where its fewest pages leave fewer rows to spare than a line of text is tall, a cut can run through a
  line - a scan's frames after those that spent its budget; no picture alone (round 4's n5_spare17.png, 177 x 258,500
  at 100 x 400 dpi, keeps the exact rule again since repair round 6). KNOWN LIMIT (the re-attack's R46F-TIME-2,
  accepted by the lead's D1110; its bound measured by repair round 6, the re-attack's R46G-WORDS-1, the lead's D1115):
  a picture with no row of one grey - a screenshot on a soft gradient across, or with a rule down its full height -
  keeps the exact rule, reading its rows' spreads, so it takes longer than round 2 by a time that grows with the pixels
  read, up to MAX_PIXELS - through the bounded child up to about 1.2 s more for a phone screenshot on a gradient
  across (the lens's 750 x 60,000: 2.52 s against 1.30 s; 750 x 66,666, MAX_PIXELS: 2.84 s against 1.84 s), and at most
  2.4 s measured, for a picture built to read slowest (n5_spare17.png: 2.95 s against 0.56 s) - and a few pages more,
  to keep its lines whole (the lens's 1170 x 30,000 gradient screenshot: 13 pages from round 2, 13 to 16 from rounds 4
  to 6). The next page begins with the row after a cut and the last holds what is left: no row is dropped or repeated
  and the pages stay in order. A wide one (a panorama) is refused (TOO_WIDE): it is no page of a
  document, and cut it would split each line of its text.
- Colours a PDF picture cannot hold as they are become ones it can: transparency is laid on white; palette, CMYK, YCbCr,
  LAB and HSV pictures become RGB; 16-bit grey becomes 8-bit grey (a 32-bit grey whose values fit 16 bits likewise);
  two-tone pages stay two-tone. A floating-point or otherwise unreadable picture is refused.
- A page longer than MAX_SIDE pixels on its longer side is scaled down to it (LANCZOS; its shape kept, its pixels'
  figures read before); a smaller page keeps its pixels and its mode, a two-tone page two-tone (repair round 6, the
  re-attack's R46G-SCALE-1 and R46G-SCALE-2, the lead's D1115: round 5 drew every page of a cut picture whose most rows
  passed MAX_SIDE at one pixel scale, so pages within MAX_SIDE lost pixels, two-tone pages became grey JPEGs and every
  page paid a resize). The pixel ceilings and MAX_SIDE count pixels, whatever their shape, so the page check reads a
  page whose pixels are not square lower across than down by its pixel's aspect where each is wider than tall, as
  round 2 drew it (the re-attack's R46G-WORDS-2): 1,000 x 16,000 at 100 x 250 dots an inch is read at 150 pixels an
  inch across and 375 down.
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
  the same stored view (studio.jobs._keep_view). A cut picture's pages can hold more pixels than round 2's - more,
  shorter pages, each scaled down less by MAX_SIDE - so its PDF can be larger (repair round 4: 2,996 x 16,540 of text
  set solid, 26.9 MB where round 2 made 12.5 MB, the re-attack's R46F-WORDS-1). A file is built first by the exact
  cuts, and where its pages' pictures, as they are encoded, pass docx_package.MAX_PDF_BYTES, the most a request can
  carry, that build stops at that page, before any more is encoded. Where they passed it, or its PDF does, the whole
  file is built again with round 2's cut on every frame (_fewest_cuts) and its scaling - round 2's PDF, byte for byte -
  and refused (TOO_LARGE) only where that passes MAX_PDF_BYTES too (repair round 6, the byte fallback: the re-attack's
  R46G-SCALE-1, the lead's D1115). The second build takes back unread the pages of each frame the first made as round
  2 makes them (not cut, cut into one page, or by round 2's rule past the budget) and the frame the first stopped in,
  and reads every other frame again. KNOWN LIMIT (repair round 6): the first build's time up to the page that passed
  MAX_PDF_BYTES is added to the second's - through the bounded child 2,996 x 16,540 of text set solid takes 4.25 s
  against round 2's 2.33 s, and a TIFF of 16 tall frames whose exact pages pass the limit in its 15th frame 37.4 s
  against round 2's 24.6 s - so a file whose exact pages pass MAX_PDF_BYTES only late, which round 2 makes or refuses
  in more than about half CONVERT_SECONDS, can pass that time limit and fail where round 2 did not: a TIFF of 34 such
  frames that round 2 makes in 53 s fails at 70 s, and the round-5 lens's 66 tall colour frames, which round 2 refuses
  as too large in 41 to 44 s, are refused at 66 to 69 s or, under load, fail at 70 s.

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
- SPREAD_BUDGET, MAX_PIXELS pixels a file whose spread is read, its rows read times their width (repair round 5, the
  lead's D1110; in pixels since repair round 6, the re-attack's R46G-PHONE-1, the lead's D1115): a picture has fewer
  rows a page can end at than rows, so every picture within MAX_PIXELS alone keeps the exact rule, whatever its width or
  figures, and a file of many frames reads one picture's pixels at most; reading them and deciding the cut over them
  added at most 2.4 s to round 2's time on a single picture built to read slowest, measured through the bounded child
  (1.0 s for 1,000 x 50,000 with no row of one grey, 48,001 rows read; 2.4 s for round 4's n5_spare17.png, 177 x
  258,500 at 100 x 400 dpi, 257,085 rows read and a halving search over them), where round 4 read every frame's; a scan
  of many tall frames also pays every frame's one-grey test, not counted (the lens's bigS_39.tif: 47.9 s against
  round 2's 44.0 s).
- MAX_RATIO 3, CUT_RATIO 2 (the lead's D1091): a Letter page is 1.29 times as tall as wide, a phone's screen about
  2.2; past three times, one page would shrink a picture's text below what a reader or the coding review can use. A
  cut page of at most twice its width keeps a phone screenshot's pixels (1,170 wide: 5.5 inches at 213 an inch), and
  one of at least its width leaves each cut a page's width of rows to fall in (1,170: many lines of such text), so a
  gap between them is there to cut at.
- The time and memory are a Word conversion's (docx_package.CONVERT_SECONDS, CONVERT_MEMORY_BYTES), so the converter's
  stop timeout and the worker's wait for it hold unchanged.
"""
from __future__ import annotations

import bisect
import collections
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
# release 4.6 (R46-LENS-2): a page longer than MAX_RATIO times its width is cut into pages of at least its width and at
# most CUT_RATIO times it, its least even cut as even as any such cutting allows (repair round 3, R46D-CP-1), then the
# fewest pages, then the least sum of its cuts' spreads (repair round 4, R46E-CROSS-1); one wider than MAX_RATIO times
# its height is refused
MAX_RATIO, CUT_RATIO = 3, 2
# repair round 5 (R46F-TIME-1, the lead's D1110), counted in pixels by repair round 6 (R46G-PHONE-1, the lead's
# D1115): the pixels whose spread one file's cuts may read past the one-grey test - each frame's rows read times its
# width - spent frame by frame: one picture's MAX_PIXELS, so every picture within MAX_PIXELS alone keeps the exact rule,
# however narrow; a frame whose pixels to read would pass what is left is cut by round 2's rule, each cut in a window
# of a CUT_SHARE-th of a page of the most rows around its aim (repair round 2, R46C-1; _fewest_cuts)
SPREAD_BUDGET = MAX_PIXELS  # pixels; set apart (tests.test_no_rule_engine reads a tuple of numbers as codes)
CUT_SHARE = 6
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
_LEVELS = tuple(range(256))  # the grey levels (spreads)
_SQUARES = tuple(level * level for level in _LEVELS)  # a grey level's square, by level (spreads)
_BAND_ROWS = 1024  # rows read at a time (spreads, one_grey)
_NARROW = 512  # a row narrower is read from its bytes (spreads)
_AS_RGB = ('P', 'CMYK', 'YCbCr', 'LAB', 'HSV', 'RGBX')
_FLATTENS = ('1', 'L', 'RGB', 'I') + _WITH_ALPHA + _AS_RGB  # the modes flattened takes, with 'I;16...' (_flattens)


class PictureRefused(Exception):
    """The picture is not made into PDF pages: ``code`` is one of REFUSALS; the message, in fixed words, is the
    operator's (it names no part of the picture)."""

    def __init__(self, code, reason):
        super().__init__(reason)
        self.code = code


class _Record:
    """One file's record across its builds (pdf_of). ``left``: the pixels whose spread its exact cuts may still read -
    SPREAD_BUDGET at first, less each frame's exact cut's, its rows read times its width (_cuts; repair round 5, the
    re-attack's R46F-TIME-1, the lead's D1110; in pixels, repair round 6, R46G-PHONE-1, the lead's D1115). ``own``:
    whether pieces cut its last frame as round 2 cuts it - not cut, one page, or by round 2's rule. ``kept``: each frame
    the first build made as round 2 makes it, with its pages, which a second build takes back unread; ``held``: the
    frame whose pages the first build is making, with its figures and picture, which a second build begun in it reads no
    more (repair round 6, the byte fallback: the re-attack's R46G-SCALE-1, the lead's D1115)."""

    def __init__(self):
        self.left = SPREAD_BUDGET
        self.own = True
        self.kept = {}
        self.held = None


class _PastCap(Exception):
    """A first build's pages' pictures passed MAX_PDF_BYTES (_pages): it stops there, and pdf_of builds the file
    again by round 2's rule."""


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
            record = _Record()
            try:
                made = _made(image, fmt, data, record)  # the exact cuts
            except _PastCap:  # its pages' pictures passed MAX_PDF_BYTES: it stopped there
                made = None
            if made is None or len(made) > MAX_PDF_BYTES:  # repair round 6 (R46G-SCALE-1): round 2's on every frame
                made = _made(image, fmt, data, record, exact=False)
    except PictureRefused:
        raise
    except Exception as exc:  # noqa: BLE001 - a picture its own decoder cannot read is refused, never guessed at
        raise PictureRefused(UNREADABLE, f'the picture could not be read ({type(exc).__name__})') from None
    finally:
        image.MAX_IMAGE_PIXELS = previous
    return made


def _made(image, fmt, data, record, exact=True) -> bytes:
    """The PDF of the picture file ``data`` (pdf_of's): opened by its own format's decoder alone, its pages made
    (_pages: ``exact``, the exact cut on every frame within its file's budget; else round 2's cut on every frame) and
    written (pdf)."""
    try:
        picture = image.open(io.BytesIO(data), formats=[PILLOW_FORMATS[fmt]])
    except (image.DecompressionBombError, image.DecompressionBombWarning):
        raise PictureRefused(TOO_MANY_PIXELS, f'a picture larger than {MAX_PIXELS:,} pixels') from None
    try:
        pages = list(_pages(image, picture, fmt, data, record, exact))
    finally:
        picture.close()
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


def _pages(image, picture, fmt, data=b'', record=None, exact=True):
    """Each page of ``picture`` as a Page, in order - a TIFF's every page, any other picture's first, a tall one cut
    into pages (pieces) - each size checked before the page is decoded, every page made counted against MAX_PAGES, and
    the encoded size against MAX_PDF_BYTES as it grows. A TIFF's frames (``data``, its bytes) are read ahead for the
    fewest pages each is cut into (_ahead, repair round 4, the re-attack's R46E-BUDGET-1, the lead's D1106): where those
    pass MAX_PAGES together, TOO_MANY_PAGES before any is cut; else each frame is cut within the pages MAX_PAGES leaves
    after the pages made and the fewest the frames read after it need (pieces' ``reserve``), so a frame's extra pages
    for evenness never take the pages a later frame needs. ``record``: its file's (_Record). The first build
    (``exact``) cuts every frame by the exact rule within its file's budget and stops (_PastCap) at the page whose
    picture takes the encoded size past MAX_PDF_BYTES, before any more is made; it keeps each frame it made as round 2
    makes it, and the frame it stops in. A second build (repair round 6, the re-attack's R46G-SCALE-1, the lead's D1115)
    cuts every frame by round 2's rule - taking back unread the pages the first build kept, and the frame it stopped in
    without decoding it again - and is refused (TOO_LARGE) where its encoded size passes MAX_PDF_BYTES."""
    total = encoded = made = 0
    record = _Record() if record is None else record
    fewest = _ahead(image, data) if fmt == formats.TIFF else []
    if sum(fewest) > MAX_PAGES:
        raise PictureRefused(TOO_MANY_PAGES, f'a scan of more than {MAX_PAGES} pages')
    for index in range(MAX_PAGES + 1 if fmt == formats.TIFF else 1):
        if index:
            try:
                picture.seek(index)
            except EOFError:
                return
        if index == MAX_PAGES:
            raise PictureRefused(TOO_MANY_PAGES, f'a scan of more than {MAX_PAGES} pages')
        width, height = picture.size
        total = _counted(width, height, total)
        kept = None if exact else record.kept.pop(index, None)  # its pages as round 2 makes them, the first build's
        if kept is None:
            if not exact and record.held is not None and record.held[0] == index:
                aspect, frame = record.held[1:]  # the frame the first build stopped in, read once
                record.held = None
            else:
                # repair round 2 (R46C-2): the page's figures and its turn, read before it is turned upright - Pillow
                # drops a TIFF page's orientation as it turns it on loading
                aspect = pixel_aspect(resolution(picture, fmt))
                if turns(picture):
                    aspect = 1 / aspect  # its width and height trade places, and its figures with them
                frame = flattened(image, upright(image, picture))
            if exact:
                record.held = (index, aspect, frame)
            cut = pieces(frame, made, aspect, sum(fewest[index + 1:]), record, exact)
            del frame  # pieces holds it (and a first build's record), and lets it go with its last page
        own = []
        for item in cut if kept is None else kept:
            made += 1
            if made > MAX_PAGES:
                raise PictureRefused(TOO_MANY_PAGES, f'a scan of more than {MAX_PAGES} pages')
            page = item if kept is not None else encode(scaled(image, item[0]), item[1])
            encoded += len(page.data)
            if encoded > MAX_PDF_BYTES:
                if exact:
                    raise _PastCap()  # the first build stops: pdf_of builds the file again by round 2's rule
                raise PictureRefused(TOO_LARGE, 'pages larger than a request can carry')
            if exact:
                own.append(page)
            yield page
        if exact:
            record.held = None
            if record.own:  # made as round 2 makes it: a second build takes these pages back unread
                record.kept[index] = own


def _counted(width, height, total) -> int:
    """``total`` - the pixels of the pages before - with a page of ``width`` x ``height`` pixels, checked before the
    page is decoded: UNREADABLE where it has no pixels, TOO_MANY_PIXELS past MAX_PIXELS, TOO_LARGE where the total
    passes MAX_TOTAL_PIXELS."""
    if width < 1 or height < 1:
        raise PictureRefused(UNREADABLE, 'a page with no pixels')
    if width * height > MAX_PIXELS:
        raise PictureRefused(TOO_MANY_PIXELS, f'a page larger than {MAX_PIXELS:,} pixels')
    total += width * height
    if total > MAX_TOTAL_PIXELS:
        raise PictureRefused(TOO_LARGE, f'pages of more than {MAX_TOTAL_PIXELS:,} pixels in all')
    return total


def _ahead(image, data) -> list:
    """The fewest pages pieces cuts each frame of the TIFF ``data`` into (1 for one it does not cut), read before any
    is cut from each frame's size, figures and turn alone - no pixel decoded (repair round 4, the re-attack's
    R46E-BUDGET-1, the lead's D1106) - in order, on a picture of its own, up to the first frame _pages would refuse
    unread (no pixels, too many, too many in all - _counted - too wide, or a colour mode flattened refuses, read from
    its header: _flattens, repair round 5, the re-attack's R46F-WORDS-2, the lead's D1110), a seek or a tag that cannot
    be read (here nothing is refused: _pages meets that frame in its turn, as before), or MAX_PAGES frames."""
    found, total = [], 0
    try:
        picture = image.open(io.BytesIO(data), formats=[PILLOW_FORMATS[formats.TIFF]])
    except Exception:  # noqa: BLE001 - _pages has opened these bytes; any frame it cannot read, it meets in its turn
        return found
    with picture:
        for index in range(MAX_PAGES):
            try:
                if index:
                    picture.seek(index)
                width, height = picture.size
                aspect = pixel_aspect(resolution(picture, formats.TIFF))
                if turns(picture):
                    aspect = 1 / aspect
                total = _counted(width, height, total)
                across, limit = _measured(width, height, aspect)
                if not _flattens(picture.mode, picture.info):  # flattened refuses it in its turn (repair round 5)
                    break
            except Exception:  # noqa: BLE001 - no more frames, or one _pages refuses in its turn: read no further
                break
            found.append(1 if limit is None else -(-height // limit))
    return found


def pieces(page, made: int = 0, aspect: float = 1.0, reserve: int = 0, budget=None, exact: bool = True):
    """The pages ``page`` (upright, in a mode a PDF picture holds; each of its pixels ``aspect`` as wide as it is tall,
    pixel_aspect's) is made into, in order, each (its picture, its PDF page's size in points, or None for page_size's of
    square pixels): ``page`` itself, unless the longer side of its true shape - its width ``across`` in rows, its height
    - is more than MAX_RATIO times the shorter (repair round 2, R46C-2: every shape decision reads the true shape). Then
    a wide page is refused (TOO_WIDE), and a tall one is cut, top to bottom, into pages of ``least`` to ``limit`` rows -
    its true width, rounded up, to CUT_RATIO times it, so none is wider than it is tall (``least`` is one row where it
    is a row across or less, and where no cutting can hold every page to its true width - a strip under 1.5 rows across
    whose rows are odd in number - so a strip under 1.5 rows across may take pages of one row: over a row across wider
    than tall, under half a row across more than CUT_RATIO times as tall as wide, the re-attack's R46E-WORDS-1) - and no
    more of them than ``room``, the pages MAX_PAGES leaves after the ``made`` before them and the ``reserve`` the pages
    after them need at the fewest (_pages: a TIFF's later frames; repair round 4, R46E-BUDGET-1): TOO_MANY_PAGES, before
    any row is read or any page cut, when even the fewest such pages, ``height`` / ``limit`` rounded up, would pass it
    (the caller counts each page). Of every such cutting it takes one whose least even cut is as even as any allows
    (repair round 3, the re-attack's R46D-CP-1, the lead's D1104): every page but the last ends at a row whose spread
    (spreads) is at most ``worst``, the least spread for which some such cutting ends every page but the last at a row
    of at most it; then the fewest pages that allows, ``count``; then, where ``worst`` is above 0, the least sum of the
    cuts' spreads (repair round 4, R46E-CROSS-1); each cut, top to bottom, at the most even row that still allows them,
    on a tie the one nearest its aim (the k-th cut aimed at k / count of the height), then the later - its rows read
    only where they can decide it (_cuts, repair round 4) - unless the pixels whose spread it would read pass what
    ``budget`` (its file's, _Record; a fresh one where None) has left, or ``exact`` is False (a second build, pdf_of:
    repair round 6, the re-attack's R46G-SCALE-1, the lead's D1115): then it is cut by round 2's rule, the fewest pages,
    each at its window's most even row (_fewest_cuts; repair round 5, the re-attack's R46F-TIME-1, the lead's D1110),
    and ``budget.own`` says so - as it says of a page not cut, or cut into one. The next page begins with the row after
    it and the last holds what is left - no row dropped or repeated - every one drawn at the scale at which a page of
    ``limit`` rows is PAGE_LONG_SIDE tall."""
    width, height = page.size
    across, limit = _measured(width, height, aspect)
    budget = _Record() if budget is None else budget
    budget.own = True  # as round 2 cuts it, unless the exact rule cuts it below
    if limit is None:
        yield page, (None if aspect == 1.0 else page_size(width, height, aspect))
        return
    room = MAX_PAGES - made - reserve
    count = -(-height // limit)  # the fewest pages of at most limit rows: height / limit, rounded up
    if count > room:
        raise PictureRefused(TOO_MANY_PAGES, f'a picture cut into more than {MAX_PAGES} pages')
    least = width if aspect == 1.0 else math.ceil(across)  # the fewest rows a cut page holds: never wider than tall
    if count * least > height:  # not even the fewest pages each hold its true width (no more pages could either)
        least = 1
    cuts = []
    if count > 1:
        cuts = _cuts(page, height, least, limit, room, budget) if exact else None
        if cuts is None:  # past its file's budget, or a second build: round 2's rule
            cuts = _fewest_cuts(page, height, across, limit)
        else:
            budget.own = False
    scale, top = PAGE_LONG_SIDE / limit, 0
    for bottom in cuts + [height]:
        yield page.crop((0, top, width, bottom)), (round(across * scale, 2), round((bottom - top) * scale, 2))
        top = bottom


def _fewest_cuts(page, height, across, limit) -> list:
    """Where round 2's rule cuts ``page``, ``height`` rows of true width ``across`` (repair round 2, the re-attack's
    R46C-1: 2fd19efe's pieces, its code) - for a frame whose pixels to read would pass what its file's budget has left
    (repair round 5, the re-attack's R46F-TIME-1, the lead's D1110), and for every frame of a second build (repair round
    6, the re-attack's R46G-SCALE-1, the lead's D1115): the row each page but the last ends after, top to
    bottom, of the fewest pages of at most ``limit`` rows (``count``), the k-th cut aimed at k / count of its height.
    Each ends with the most even row (most_even) of a window of a CUT_SHARE-th of a page of the most rows around its
    aim, held so that the page passes no limit, is taller than its true width (``least``) and is at least half its aim,
    and that every page after it can be so too."""
    width = page.size[0]
    count = -(-height // limit)  # the fewest pages that hold every row: height / limit, rounded up
    half = max(1, limit // CUT_SHARE) // 2
    # every page taller than it is wide and at least half its aim, where its rows allow (a picture a few pixels wide)
    least = min(max(int(across) + 1, -(-height // (2 * count))), height // count)
    cuts, top = [], 0
    for index in range(1, count):
        aim = (index * height + count // 2) // count  # where this page ends and the next begins, rounded
        low = max(aim - half, top + least, height - (count - index) * limit)
        high = min(aim + half, top + limit, height - (count - index) * least)
        top = low + most_even(page.crop((0, low - 1, width, high)))  # its last row: one of rows low - 1 to high - 1
        cuts.append(top)
    return cuts


def most_even(strip) -> int:
    """The row of ``strip`` whose grey values spread least - the smallest sum of squared differences from the row's own
    mean, read from its histogram, in whole numbers - the last such row on a tie (repair round 2, the re-attack's
    R46C-1; round 2's cut, _fewest_cuts): a gap between lines of text on any background - white, black, a dark mode's
    near-black, a colour, a soft gradient down the page - where the brightest row (release 4.6's least ink) is a line of
    text on a dark page."""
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


def _measured(width, height, aspect) -> tuple:
    """A page of ``width`` x ``height`` pixels, each ``aspect`` as wide as it is tall: its true width in rows,
    ``across``, and the most rows a page cut from it holds, ``limit`` - CUT_RATIO times its true width (a whole number
    of rows, at least one) - or None where it is one page, its true shape within MAX_RATIO; TOO_WIDE where it is more
    than MAX_RATIO times wider than tall (a panorama)."""
    across = width if aspect == 1.0 else width * aspect  # its true width, in rows
    if across > MAX_RATIO * height:
        raise PictureRefused(TOO_WIDE, f'a picture more than {MAX_RATIO} times wider than it is tall')
    if height <= MAX_RATIO * across:
        return across, None
    return across, (CUT_RATIO * width if aspect == 1.0 else max(1, int(CUT_RATIO * across)))


def _cuts(page, height, least, most, room, budget):
    """Where pieces cuts ``page``, ``height`` rows into two or more pages of ``least`` to ``most`` rows, at most
    ``room`` of them: the row each page but the last ends after, top to bottom - or None, where pieces cuts it by round
    2's rule (below). Its rows are read only where they can decide the cut (repair round 4, the re-attack's R46E-TIME-1,
    the lead's D1106: round 3 read every row's spread and halved over them all, and a scan round 2 made in 45 s ran out
    of its time): only the rows a page with another after it can end at in some cutting within ``room`` (_ends; no other
    row is in any cutting the rule weighs), and of those first only whether each is of one grey (one_grey: one grey <=>
    a spread of none). Where some cutting ends every page but the last at such a row, its least even cut spreads none,
    the least there is, and no row's spread is read; else the others' spreads are read (spreads, each row once) - only
    where their pixels, those rows times its width, are no more than ``budget`` (its file's, _Record) has left, and
    taken from it; else None, and pieces cuts the page by round 2's rule (_fewest_cuts; repair round 5, the re-attack's
    R46F-TIME-1, the lead's D1110: a scan round 2 made in 43 s ran out of its time) - and the least worst within
    ``room`` found: where ``room`` is the fewest pages, in one pass over the cuttings of that many (_least_worst, its
    layers); else the least worst of a cutting of any count in one pass (_least_worst) and, only where the fewest pages
    at it pass ``room``, the least worst within ``room`` - in a pass a page ``room`` leaves spare (_least_worst, its
    layers) where those are fewer than a halving search's passes over those rows' distinct spreads above it, else by
    that search, each tried by _fewest. Then, where that worst is above 0, of the cuttings at it into the fewest pages,
    those whose ends' spreads sum least (_fewest_sum, one more pass: repair round 4, the re-attack's R46E-CROSS-1 - once
    a photo forced the worst up, round 3's cut, chosen top to bottom, could paint itself into a line of text a cutting
    at the same worst kept whole), each cut at the most even end that keeps them, nearest its aim on a tie (_choose); at
    a worst of 0 every cut is round 3's. Exact integers throughout."""
    zero, other = [], []  # the page ends at a row of one grey, and the rest, top to bottom
    for first, last in _ends(height, least, most, room):
        for end, flat in zip(range(first, last + 1), one_grey(page, first - 1, last)):
            (zero if flat else other).append(end)
    fewest = _fewest(height, least, most, zero)
    if fewest[0] <= room:  # every page but the last can end at a row of one grey: the least worst, 0
        return _choose(height, least, most, zero, fewest)
    pixels = len(other) * page.size[0]  # its rows to read times its width (repair round 6, R46G-PHONE-1)
    if pixels > budget.left:  # reading them would pass the file's budget: round 2's cut (pieces; repair round 5)
        return None
    budget.left -= pixels
    spread = [0] * (height + 1)  # spread[end]: the spread of row end - 1, the last of a page ending there
    for end, value in zip(other, spreads(page, [end - 1 for end in other])):
        spread[end] = value
    ends = sorted(zero + other)
    if -(-height // most) == room:  # no cutting within room has more pages than the fewest: one pass finds its worst
        worst = _least_worst(height, least, most, ends, spread, room)
    else:
        worst = _least_worst(height, least, most, ends, spread)  # the least worst of a cutting of any count
    allowed = [end for end in ends if spread[end] <= worst]
    if _fewest(height, least, most, allowed)[0] > room:  # the least worst of any count needs more pages than room
        values = sorted({spread[end] for end in other if spread[end] > worst})
        low, high = 0, len(values) - 1  # the least that fits is one of values[low:high + 1]; values[high] fits
        if room - -(-height // most) < len(values).bit_length():  # fewer pages spare than the halving's passes:
            low = high = values.index(_least_worst(height, least, most, ends, spread, room))  # a pass for each
        while low < high:
            middle = (low + high) // 2
            if _fewest(height, least, most, [end for end in ends if spread[end] <= values[middle]])[0] <= room:
                high = middle
            else:
                low = middle + 1
        allowed = [end for end in ends if spread[end] <= values[low]]
    pages, sums = _fewest_sum(height, least, most, allowed, spread)  # then the least sum (repair round 4, R46E-CROSS-1)
    return _choose(height, least, most, allowed, pages, spread, sums)


def _ends(height, least, most, room) -> list:
    """Every page end - the row after a page, 1 to ``height`` - 1 - that some cutting of ``height`` rows into pages of
    ``least`` to ``most`` rows, at most ``room`` of them, has, as (first, last) runs, top to bottom: an end with k pages
    above it and m below, k + m at most ``room``. Rows L are cut into k such pages only where k * least <= L <=
    k * most, so into L / most, rounded up, at the fewest, and into none where that many cannot each hold ``least``
    (no more can either)."""
    runs = []
    for above in range(1, room):
        first, last = max((above - 1) * most + 1, above * least), min(above * most, height - 1)
        if (above - 1) * most + 1 > height - 1:
            break
        if first > last:
            continue
        for below in range(-(-(height - last) // most), min(-(-(height - first) // most), room - above) + 1):
            low, high = max(first, height - below * most), min(last, height - max((below - 1) * most + 1,
                                                                                     below * least))
            if low <= high:
                runs.append((low, high))
    merged = []
    for low, high in sorted(runs):
        if merged and low <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], high))
        else:
            merged.append((low, high))
    return merged


def _fewest(height, least, most, ends) -> list:
    """For row 0 and each of ``ends`` (page ends, ascending), the fewest pages of ``least`` to ``most`` rows the rows
    from it down can be cut into, every page but the last ending at one of ``ends`` - math.inf where they cannot be
    (and at every other row): one pass from the bottom up, a page beginning at row ``top`` ending at one of ``top`` +
    ``least`` to ``top`` + ``most`` (the window's least kept first in a deque)."""
    fewest = [math.inf] * (height + 1)
    fewest[height] = 0
    window = collections.deque()  # page ends in the window, the farthest first, each with fewer pages than any before
    stops, at = ends + [height], len(ends)  # stops[at]: the next page end to come into the window, from the bottom up
    for top in reversed([0] + ends):
        while at >= 0 and stops[at] >= top + least:
            end = stops[at]
            at -= 1
            if fewest[end] < math.inf:
                while window and fewest[window[-1]] >= fewest[end]:
                    window.pop()
                window.append(end)
        while window and window[0] > top + most:
            window.popleft()
        if window:
            fewest[top] = fewest[window[0]] + 1
    return fewest


def _least_worst(height, least, most, ends, spread, room=None):
    """The least worst - the greatest ``spread`` of a page's end but the last's - of a cutting of ``height`` rows into
    pages of ``least`` to ``most`` rows, every page but the last ending at one of ``ends`` (ascending): of any count, in
    one pass from the bottom up, as _fewest's (-1 where one page holds every row); or, given ``room``, of at most that
    many pages, a pass a layer: the k-th page ends at an end of layer k - one whose rows above take k pages and whose
    rows below the pages left at the fewest (``most`` rows each, rounded up) - so each end is in as many layers as
    ``room`` leaves pages to spare, plus one, and where none are spare, one pass finds it."""
    if room is None:
        worst = [math.inf] * (height + 1)
        worst[height] = -1
        _worst_pass(worst, worst, [0] + ends, ends + [height], least, most, spread, height)
        return worst[0]
    layers = [[0]] + [[] for _ in range(room)]
    for end in ends:
        for layer in range(-(-end // most), min(room - -(-(height - end) // most), end // least) + 1):
            layers[layer].append(end)
    below = collections.defaultdict(lambda: math.inf, {height: -1})  # each end's of the layer below, from it down
    for layer in range(room - 1, -1, -1):
        here = collections.defaultdict(lambda: math.inf, {height: -1})
        _worst_pass(here, below, layers[layer], layers[layer + 1] + [height], least, most, spread, height)
        below = here
    return below[0]


def _worst_pass(into, below, starts, stops, least, most, spread, height):
    """For each of ``starts`` (ascending), from the bottom up, the least worst through a page from it ending at one of
    ``stops`` (ascending; ``below`` holds theirs, from them down) - into ``into``: the window's least kept first in a
    deque."""
    window = collections.deque()  # (page end, the least worst through it), the farthest first, each less than before
    at = len(stops) - 1
    for top in reversed(starts):
        while at >= 0 and stops[at] >= top + least:
            end = stops[at]
            at -= 1
            through = -1 if end == height else max(spread[end], below[end])
            if through < math.inf:
                while window and window[-1][1] >= through:
                    window.pop()
                window.append((end, through))
        while window and window[0][0] > top + most:
            window.popleft()
        if window:
            into[top] = window[0][1]


def _fewest_sum(height, least, most, ends, spread) -> tuple:
    """For row 0 and each of ``ends`` (page ends, ascending), the fewest pages of ``least`` to ``most`` rows the rows
    from it down can be cut into, every page but the last ending at one of ``ends``, and of the cuttings into that many
    the least sum of their ends' ``spread`` (repair round 4, R46E-CROSS-1): two lists, pages (math.inf where none) and
    sums - one pass from the bottom up, as _fewest's, (pages, sum) compared in that order."""
    pages, sums = [math.inf] * (height + 1), [None] * (height + 1)
    pages[height] = sums[height] = 0
    window = collections.deque()  # (page end, (pages, sum) through it), the farthest first, each less than before
    stops, at = ends + [height], len(ends)
    for top in reversed([0] + ends):
        while at >= 0 and stops[at] >= top + least:
            end = stops[at]
            at -= 1
            if pages[end] < math.inf:
                through = (pages[end], sums[end] + (0 if end == height else spread[end]))
                while window and window[-1][1] >= through:
                    window.pop()
                window.append((end, through))
        while window and window[0][0] > top + most:
            window.popleft()
        if window:
            pages[top], sums[top] = window[0][1][0] + 1, window[0][1][1]
    return pages, sums


def _choose(height, least, most, allowed, fewest, spread=None, sums=None) -> list:
    """The cuts, top to bottom, of a cutting of ``height`` rows into ``fewest``[0] pages of ``least`` to ``most`` rows,
    every page but the last ending at one of ``allowed`` (ascending; ``fewest``: _fewest's over them) - and, given
    ``sums`` (_fewest_sum's), whose ends' spreads sum to ``sums``[0], the least: each at the most even end (by
    ``spread``; None: every one of none) that still allows them, on a tie the one nearest its aim (the k-th cut aimed at
    k / count of the height), then the later."""
    count, top, cuts = fewest[0], 0, []
    left = None if sums is None else sums[0]  # the sum the cuts still to come make
    for index in range(1, count):
        aim = (index * height + count // 2) // count  # where this page would end were the pages one height
        best = None
        for end in allowed[bisect.bisect_left(allowed, top + least):bisect.bisect_right(allowed, top + most)]:
            if fewest[end] == count - index and (sums is None or sums[end] + spread[end] == left):
                key = (0 if spread is None else spread[end], abs(end - aim), -end)
                if best is None or key < best[0]:
                    best = (key, end)
        top = best[1]
        cuts.append(top)
        if sums is not None:
            left -= spread[top]
    return cuts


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


def spreads(page, rows=None) -> list:
    """The spread of each of ``page``'s ``rows`` (each of its rows top to bottom, where None), in their order: how
    unevenly the row's grey values spread - the sum of their squared differences from the row's own mean, times its
    width, in whole numbers, read from the row's histogram (repair round 2's most_even, the re-attack's R46C-1; each row
    read once, repair round 3; only the rows asked for, repair round 4). A row of one grey spreads none - a gap between
    lines of text on any plain background: white, black, a dark mode's near-black, a colour, a soft gradient down the
    page - and a line of text far more, where the brightest row (release 4.6's least ink) is a line of text on a dark
    page."""
    width, height = page.size
    rows = list(range(height)) if rows is None else list(rows)
    found, at = [], 0
    while at < len(rows):  # each run of rows asked for one after another, read a band at a time
        end = at + 1
        while end < len(rows) and rows[end] == rows[end - 1] + 1:
            end += 1
        for _, grey in _grey_rows(page, rows[at], rows[end - 1] + 1):
            if width < _NARROW:  # a narrow row is read from its bytes, sooner than from a histogram: the same sums
                data = grey.tobytes()
                for row in range(grey.size[1]):
                    line = data[row * width:(row + 1) * width]
                    total = sum(line)
                    found.append(width * math.sumprod(line, line) - total * total)
                continue
            for row in range(grey.size[1]):
                counts = grey.crop((0, row, width, row + 1)).histogram()
                total = math.sumprod(counts, _LEVELS)
                found.append(width * math.sumprod(counts, _SQUARES) - total * total)  # width times the sum of
                # squared differences from the row's mean
        at = end
    return found


def one_grey(page, first, last) -> list:
    """Whether each of ``page``'s rows ``first`` to ``last`` - 1 is of one grey - spreads none (spreads) - in the grey
    spreads reads ('L'), its spread unread (repair round 4, the lead's D1106): a row is of one grey exactly where it
    differs nowhere from itself shifted a pixel across, its last pixel against its first (Pillow's difference and its
    projection, in C)."""
    from PIL import ImageChops

    flat = []
    for _, grey in _grey_rows(page, first, last):
        _, differs = ImageChops.difference(grey, ImageChops.offset(grey, 1, 0)).getprojection()
        flat.extend(not row for row in differs)
    return flat


def _grey_rows(page, first, last):
    """``page``'s rows ``first`` to ``last`` - 1 in bands of at most _BAND_ROWS rows, each (its first row, the band in
    grey, 'L' - a pixel's grey is its own, whatever band it is read in): a band's copy stays a few megabytes."""
    width = page.size[0]
    for top in range(first, last, _BAND_ROWS):
        band = page.crop((0, top, width, min(top + _BAND_ROWS, last)))
        yield top, (band if band.mode == 'L' else band.convert('L'))


def upright(image, picture):
    """The current page, decoded, turned as its orientation says (Pillow's exif_transpose: the EXIF Orientation, on a
    TIFF page its own tag)."""
    from PIL import ImageOps

    return ImageOps.exif_transpose(picture)


def _flattens(mode, info) -> bool:
    """Whether flattened takes a page of colour ``mode`` (its ``info``, for transparency) - known from a TIFF frame's
    header before it is decoded (_ahead; repair round 5, the re-attack's R46F-WORDS-2, the lead's D1110); a 32-bit grey
    ('I') whose values pass 16 bits is refused only once its pixels are read."""
    return mode in _FLATTENS or mode.startswith('I;16') or 'transparency' in info


def flattened(image, page):
    """``page`` in a mode a PDF picture holds: '1', 'L' or 'RGB' (the module's docstring)."""
    mode = page.mode
    if not _flattens(mode, page.info):
        raise PictureRefused(UNREADABLE, f'a picture in a colour mode this cannot read ({mode})')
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
