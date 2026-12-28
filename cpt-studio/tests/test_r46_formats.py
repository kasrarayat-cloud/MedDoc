"""Release 4.6 (R46-F, the owner's D1075: "i want custoemr able to uplado atleast the famous formats"): the common
upload formats - an old Word (.doc), RTF or OpenDocument text (.odt) file, and photos and scans (JPEG, PNG, HEIC/HEIF,
TIFF and WebP) - beside PDF, Word (.docx) and plain text.

What is held here, each against made-up bytes built in memory (no real document, no network, no LibreOffice):
- a file is accepted only when its own bytes agree with its suffix (studio.fable.formats.agrees; the upload's sentence
  otherwise), the web's upload taking every new format and the bulk upload still PDF files only;
- a photo or scan becomes PDF pages in a bounded child (studio.fable.pictures, through studio.fable.conversion): upright
  by its EXIF orientation, a TIFF's every page in order, its size checked against the pixel ceiling before it is decoded
  (a decompression bomb refused, never decoded), colours a PDF cannot hold converted, a large page scaled down, the
  same bytes every time; HEIC/HEIF through pillow-heif, refused - never guessed - when the library cannot open it;
- the PDF reaches release 4.5's page check as a picture page, with its warnings;
- an old Word, RTF or OpenDocument file is converted by LibreOffice as a Word package is - its import filter named -
  through the converter service, whose requests name the format while a Word package's stay as they were;
- the round keeps the PDF as its view while the original stays stored exactly as uploaded; the document's surfaces
  (the view, the download, the bundle, the console) read every converted kind.

HEIC decoding needs pillow-heif (requirements.txt). Where the test venv does not have it, the one test that decodes a
real HEIC skips and says why; every other HEIC test - the byte check, the refusal when the library cannot be loaded -
runs without it."""
import hashlib
import importlib.util
import io
import json
import math
import os
import random
import re
import shutil
import socket
import struct
import sys
import tempfile
import threading
import types
import zipfile
import zlib
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from PIL import (Image, ImageChops, ImageDraw, ImageFile, ImageFont, ImageStat, PngImagePlugin, TiffImagePlugin)
from pypdf import PdfReader

from studio import converter_server, customer, jobs, models, operator, pagecheck, record_bundle, storage
from studio.fable import BUSY, CONVERT, DOCUMENT, conversion, docx_package, formats, pictures
from studio.fable import document as fable_document
from tests.support import coding as f
from tests.support import rounds as r

SYNTHETIC = 'SYNTHETIC NOTE - FICTIONAL - NO PATIENT DATA'
FAKE_PDF = b'%PDF-1.4\n% a synthetic conversion\n%%EOF\n'
ODT_TYPE = 'application/vnd.oasis.opendocument.text'
RTF = (b'{\\rtf1\\ansi\\deff0{\\fonttbl{\\f0 Times New Roman;}}\\f0\\fs24 ' + SYNTHETIC.encode('ascii')
       + b'\\par}')


# --- made-up files ----------------------------------------------------------------------------------------------------

def encoded(image, fmt, **options) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, fmt, **options)
    return buffer.getvalue()


def banded(size=(400, 200), mode='RGB'):
    """A white picture whose left quarter is black, as stored - before any orientation is applied."""
    image = Image.new(mode, size, 'white')
    ImageDraw.Draw(image).rectangle((0, 0, size[0] // 4 - 1, size[1] - 1), fill='black')
    return image


def oriented_jpeg(orientation, size=(400, 200)) -> bytes:
    exif = Image.Exif()
    exif[0x0112] = orientation
    return encoded(banded(size), 'JPEG', quality=95, exif=exif.tobytes())


def note_picture(size=(850, 1100)):
    """A white page with a few dark lines of drawn shapes, like a photographed note (no real text)."""
    image = Image.new('RGB', size, 'white')
    draw = ImageDraw.Draw(image)
    width, height = size
    for row in range(8):
        top = height * (8 + row * 10) // 100
        draw.rectangle((width // 12, top, width * (10 - row % 3) // 12, top + max(1, height // 45)), fill=(20, 20, 20))
    return image


def multipage_tiff(pages, orientations=None, compression='tiff_lzw') -> bytes:
    """A TIFF of ``pages`` (PIL images), each compressed and with its own orientation tag when ``orientations`` names
    one (each page's own encoderinfo: Pillow writes every page by its own)."""
    orientations = orientations or [None] * len(pages)
    for page, orientation in zip(pages, orientations):
        page.encoderinfo = {'compression': compression, **({'tiffinfo': {0x0112: orientation}} if orientation else {})}
    return encoded(pages[0], 'TIFF', save_all=True, append_images=pages[1:], **pages[0].encoderinfo)


def fax_page(height=1078, width=1728):
    """A faxed Letter page as a fax machine sends it, two-tone: ``width`` dots across (204 an inch: 8.47 inches) and
    ``height`` lines down - 1,078 at its standard mode's 98 an inch, 2,156 at its fine mode's 196 - with bars of ink
    where its lines of text would be."""
    page = Image.new('1', (width, height), 1)
    draw = ImageDraw.Draw(page)
    for top in range(height // 20, height - height // 10, max(4, height // 25)):
        draw.rectangle((width // 14, top, width - width // 7, top + max(1, height // 80)), fill=0)
    return page


def tiff_frames(frames) -> bytes:
    """A TIFF of ``frames`` - (picture, its own save options) - each page written with its own tags (Pillow's save_all
    gives every page the first's resolution)."""
    buffer = io.BytesIO()
    with TiffImagePlugin.AppendingTiffWriter(buffer, True) as writer:
        for picture, options in frames:
            picture.save(writer, 'TIFF', **options)
            writer.newFrame()
    return buffer.getvalue()


# repair round 1's studio/fable/pictures.py (c528635b), as git stores it: the module whose square pixels a picture with
# no usable resolution must keep, byte for byte (the re-attack's R46C-2) - vendored, so the comparison runs wherever the
# tests run (CI's clone is shallow and the image has no .git), and checked against its blob id so it cannot drift
ROUND_1_PICTURES_BLOB = '3fd2ef46842c1dcd95e1a80abbae98a779d3ec1d'
ROUND_1_PICTURES = Path(settings.BASE_DIR) / 'tests' / 'fixtures' / 'release-4.6-round-1' / 'pictures.py.txt'


def round_1_pictures():
    """Repair round 1's pictures module, from its pinned fixture (its imports resolve in this tree's studio.fable)."""
    data = ROUND_1_PICTURES.read_bytes()
    if hashlib.sha1(b'blob %d\x00' % len(data) + data).hexdigest() != ROUND_1_PICTURES_BLOB:
        raise AssertionError(f'{ROUND_1_PICTURES} is not repair round 1\'s blob {ROUND_1_PICTURES_BLOB}')
    module = types.ModuleType('round_1_pictures')
    module.__package__ = 'studio.fable'
    exec(compile(data.decode('utf-8'), 'round-1 studio/fable/pictures.py', 'exec'), module.__dict__)  # noqa: S102
    return module


def png_bomb(width=40_000, height=40_000) -> bytes:
    """A real decompression bomb: a two-tone PNG of ``width`` x ``height`` pixels (1.6 billion by default) whose zeros
    compress to about 200 KB, written row by row so this test never holds it inflated."""
    row = b'\x00' * (1 + (width + 7) // 8)
    packer = zlib.compressobj(9)
    data = b''.join(packer.compress(row) for _ in range(height)) + packer.flush()

    def chunk(kind, body):
        return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body) & 0xFFFFFFFF)
    return (formats.PNG_SIGNATURE + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 1, 0, 0, 0, 0))
            + chunk(b'IDAT', data) + chunk(b'IEND', b''))


def cfb(entries, *, shift=9, fat_override=None, first_directory=1, truncate=None) -> bytes:
    """A minimal OLE2 compound file ([MS-CFB]): its header, one allocation-table sector (sector 0) and the directory
    from sector 1 on, holding ``entries`` - dicts of name, type (1 storage, 2 stream, 5 root) and the left, right and
    child entry they name (the root first). No stream data: the directory alone is what the .doc check reads."""
    size = 1 << shift
    per_sector = size // 128
    count = -(-len(entries) // per_sector)
    fat = [0xFFFFFFFF] * (size // 4)
    fat[0] = 0xFFFFFFFD  # the allocation table's own sector
    for sector in range(1, count + 1):
        fat[sector] = sector + 1 if sector < count else 0xFFFFFFFE
    for sector, value in (fat_override or {}).items():
        fat[sector] = value
    header = bytearray(512)
    header[0:8] = formats.CFB_SIGNATURE
    header[24:26] = struct.pack('<H', 0x3E)
    header[26:28] = struct.pack('<H', 3 if shift == 9 else 4)
    header[28:30] = b'\xfe\xff'
    header[30:32] = struct.pack('<H', shift)
    header[32:34] = struct.pack('<H', 6)
    header[40:44] = struct.pack('<I', 0 if shift == 9 else count)
    header[44:48] = struct.pack('<I', 1)
    header[48:52] = struct.pack('<I', first_directory)
    header[56:60] = struct.pack('<I', 4096)
    header[60:64] = struct.pack('<I', 0xFFFFFFFE)
    header[68:72] = struct.pack('<I', 0xFFFFFFFE)
    header[76:80] = struct.pack('<I', 0)
    for index in range(1, 109):
        header[76 + 4 * index:80 + 4 * index] = struct.pack('<I', 0xFFFFFFFF)
    directory = bytearray()
    for entry in entries:
        raw = bytearray(128)
        name = (entry['name'] + '\x00').encode('utf-16-le')
        raw[0:len(name)] = name
        raw[64:66] = struct.pack('<H', len(name))
        raw[66] = entry['type']
        raw[67] = 1  # black
        for offset, key in ((68, 'left'), (72, 'right'), (76, 'child')):
            raw[offset:offset + 4] = struct.pack('<I', entry.get(key, 0xFFFFFFFF))
        raw[116:120] = struct.pack('<I', 0xFFFFFFFE)  # no stream data
        directory += raw
    directory += bytes(count * size - len(directory))
    data = bytes(header) + bytes(size - 512) + b''.join(struct.pack('<I', value) for value in fat) + bytes(directory)
    return data[:truncate] if truncate else data


ROOT = {'name': 'Root Entry', 'type': 5, 'child': 1}


def word_97(**kwargs) -> bytes:
    """A compound file whose root holds CompObj and WordDocument (siblings: the check walks the tree)."""
    return cfb([ROOT, {'name': 'CompObj', 'type': 2, 'right': 2}, {'name': 'WordDocument', 'type': 2}], **kwargs)


def odt(mimetype=ODT_TYPE, *, compress=False, first='mimetype') -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        parts = [('mimetype', mimetype), ('content.xml', f'<document>{SYNTHETIC}</document>'),
                 ('META-INF/manifest.xml', '<manifest/>')]
        if first != 'mimetype':
            parts.insert(0, parts.pop(1))
        for name, content in parts:
            method = zipfile.ZIP_DEFLATED if (name != 'mimetype' or compress) else zipfile.ZIP_STORED
            archive.writestr(zipfile.ZipInfo(name, date_time=(2026, 12, 18, 0, 0, 0)), content, compress_type=method)
    return buffer.getvalue()


def ftyp(major, compatible=(), *, size=None) -> bytes:
    body = major + b'\x00\x00\x00\x00' + b''.join(compatible)
    return struct.pack('>I', size or 8 + len(body)) + b'ftyp' + body + b'\x00' * 32


def page_pictures(pdf):
    """Each page of ``pdf``: (its width and height in points, its picture's width and height, colour space, filter, the
    picture decoded) - read with pypdf, the page check's own reader."""
    found = []
    for page in PdfReader(io.BytesIO(pdf)).pages:
        box = [float(value) for value in page.mediabox]
        picture = page['/Resources']['/XObject']['/Im0'].get_object()
        width, height = int(picture['/Width']), int(picture['/Height'])
        raw = picture._data
        if picture['/Filter'] == '/DCTDecode':
            decoded = Image.open(io.BytesIO(raw))
            decoded.load()
        else:
            decoded = Image.frombytes('1', (width, height), zlib.decompress(raw))
        found.append(((box[2] - box[0], box[3] - box[1]), (width, height), str(picture['/ColorSpace']),
                      str(picture['/Filter']), decoded))
    return found


def dark_side(picture) -> str:
    """Which edge of ``picture`` its black band lies along: the quarter strip at that edge is the darkest."""
    grey = picture.convert('L')
    width, height = grey.size
    strips = {'left': (0, 0, width // 4, height), 'right': (width - width // 4, 0, width, height),
              'top': (0, 0, width, height // 4), 'bottom': (0, height - height // 4, width, height)}
    means = {side: sum(grey.crop(box).getdata()) / max(1, (box[2] - box[0]) * (box[3] - box[1]))
             for side, box in strips.items()}
    return min(means, key=means.get)


def long_screenshot(width=1170, height=14000, pitch=48, background='white', ink='black', fade=None):
    """The clinical lens's long phone screenshot (R46-LENS-2): a typed note's lines of 36-pixel text every ``pitch``
    pixels down a ``background`` page in ``ink`` - real glyphs where this Pillow draws them at that size, else marks of
    a glyph's size. ``fade``: the colour a soft gradient reaches at the bottom, from ``background`` at the top, each row
    one colour (the re-attack's R46C-1 drew it in dark mode and iOS's dark mode too)."""
    image = Image.new('RGB', (width, height), background)
    draw = ImageDraw.Draw(image)
    if fade is not None:
        top = image.getpixel((0, 0))
        for row in range(height):
            draw.line((0, row, width - 1, row), fill=tuple(round(a + (b - a) * row / (height - 1))
                                                           for a, b in zip(top, fade)))
    try:
        font = ImageFont.load_default(size=36)
    except (TypeError, ImportError, OSError):
        font = None
    y, n = 40, 0
    while y < height - pitch:
        if font is not None:
            draw.text((40, y), f'Line {n}: polyp 6 mm removed by cold snare at 30 cm; CPT 45385 x1.', fill=ink,
                      font=font)
        else:
            for x in range(40, width - 80, 30):
                draw.rectangle((x, y, x + 20, y + 35), fill=ink)
        y += pitch
        n += 1
    return image


def text_rows(picture) -> list:
    """(first, last) of each run of rows of ``picture`` that hold more than one grey: its lines of text, on a page whose
    every row of background is one colour (long_screenshot's, on any background)."""
    grey = picture.convert('L')
    width, height = grey.size
    data = grey.tobytes()
    runs, start = [], None
    for row in range(height):
        line = data[row * width:(row + 1) * width]
        inked = line.count(line[:1]) != width
        if inked and start is None:
            start = row
        elif not inked and start is not None:
            runs.append((start, row - 1))
            start = None
    if start is not None:
        runs.append((start, height - 1))
    return runs


def page_bounds(heights) -> list:
    """(first, last) row of the picture each page holds, from the pages' heights in order."""
    bounds, top = [], 0
    for height in heights:
        bounds.append((top, top + height - 1))
        top += height
    return bounds


def text_flags(picture) -> list:
    """One flag a row of ``picture``: True where the row holds more than one grey (text_rows' rows)."""
    flags = [False] * picture.height
    for first, last in text_rows(picture):
        flags[first:last + 1] = [True] * (last - first + 1)
    return flags


def least_worst(rows, least, most, room):
    """Every cutting of len(``rows``) rows into pages of ``least`` to ``most`` rows, at most ``room`` of them, by brute
    force from the bottom up: for each row a page may begin at, every (worst, pages) of a cutting of the rows from it
    down - its worst the most a page but the last ends with of ``rows`` (each row's spread), -1 for one page - with the
    least sum of its page ends' spreads. Returns (the least worst any fitting cutting has, the fewest pages at it, the
    least sum at both, the table), or None where none fits."""
    height = len(rows)
    found = {height: {(-1, 0): 0}}
    for top in range(height - 1, -1, -1):
        found[top] = {}
        for end in range(top + least, min(top + most, height) + 1):
            for (worst, pages), total in found[end].items():
                key = (max(worst, rows[end - 1]) if end < height else worst, pages + 1)
                total += rows[end - 1] if end < height else 0
                found[top][key] = min(total, found[top].get(key, total))
    fits = [(worst, pages, total) for (worst, pages), total in found[0].items() if pages <= room]
    if not fits:
        return None
    worst = min(worst for worst, _, _ in fits)
    pages = min(pages for each, pages, _ in fits if each == worst)
    return worst, pages, min(total for each, many, total in fits if (each, many) == (worst, pages)), found


def page_ends(height, least, most, room) -> set:
    """Every page end - the row after a page but the last - that some cutting of ``height`` rows into pages of
    ``least`` to ``most`` rows, at most ``room`` of them, has: a brute force over the page counts of every cutting of
    the rows above each and of the rows below it."""
    above = {0: {0}}
    for end in range(1, height + 1):
        above[end] = {pages + 1 for top in range(max(0, end - most), end - least + 1) for pages in above[top]}
    below = {height: {0}}
    for top in range(height - 1, -1, -1):
        below[top] = {pages + 1 for end in range(top + least, min(top + most, height) + 1) for pages in below[end]}
    return {end for end in range(1, height) if any(a + b <= room for a in above[end] for b in below[end])}


def given_rows(rows, read):
    """Readers for pieces that hand in ``rows``' spreads (each row's), as pictures.spreads and pictures.one_grey read
    them; each row whose spread is read is added to ``read``."""
    def spreads(page, which=None):
        which = list(range(len(rows))) if which is None else list(which)
        read.extend(which)
        return [rows[row] for row in which]

    def one_grey(page, first, last):
        return [rows[row] == 0 for row in range(first, last)]
    return spreads, one_grey


def rule_heights(rows, least, most, room):
    """The pages' heights the cut rule gives len(``rows``) rows whose spreads are ``rows``, pages of ``least`` to
    ``most`` rows, at most ``room`` of them, by brute force: the least worst (least_worst), the fewest pages at it, the
    least sum of the page ends' spreads at both, each cut top to bottom at the end with the least (spread, distance from
    its aim, its row taken from the bottom) among those that keep all three."""
    height = len(rows)
    worst, count, total, found = least_worst(rows, least, most, room)
    ends, top, left = [], 0, total
    for index in range(1, count):
        aim = (index * height + count // 2) // count
        keep = [after for after in range(top + least, min(top + most, height - 1) + 1)
                if rows[after - 1] <= worst and rows[after - 1] + min(
                    (sum_ for (each, pages), sum_ in found[after].items() if each <= worst and pages == count - index),
                    default=math.inf) == left]
        top = min(keep, key=lambda after: (rows[after - 1], abs(after - aim), -after))
        ends.append(top)
        left -= rows[top - 1]
    return [bottom - top for top, bottom in zip([0] + ends, ends + [height])]


def round_2_heights(rows, across, limit):
    """The pages' heights round 2's rule gives len(``rows``) rows whose spreads are ``rows`` (2fd19efe's pieces, stated
    again here): the fewest pages of at most ``limit`` rows, the k-th cut aimed at k / count of the height and made at
    the most even row - the last on a tie - of a window of a sixth of ``limit`` rows around its aim (round 2's
    CUT_SHARE), held so that the page passes no limit, is taller than its true width ``across`` and is at least half its
    aim, and that every page after it can be so too."""
    height = len(rows)
    count = -(-height // limit)
    half = max(1, limit // 6) // 2
    least = min(max(int(across) + 1, -(-height // (2 * count))), height // count)
    ends, top = [], 0
    for index in range(1, count):
        aim = (index * height + count // 2) // count
        low = max(aim - half, top + least, height - (count - index) * limit)
        high = min(aim + half, top + limit, height - (count - index) * least)
        window = rows[low - 1:high]
        top = low + (max(row for row, value in enumerate(window) if value == min(window)) if window else 0)
        ends.append(top)
    return [bottom - top for top, bottom in zip([0] + ends, ends + [height])]


def solid_text(width=200, page=210, pages=5):
    """Text set solid, in small (the round-4 lens's bytes_growth.py, the re-attack's R46F-WORDS-1): every row two
    greys, each row its own, but the last row of each ``page`` rows before the last page, of one grey - so the exact
    rule's least worst (0) cuts ``pages`` pages of ``page`` rows where, ``page`` more than ``width``, round 2 cuts its
    fewest of up to twice ``width`` rows."""
    rng = random.Random(1115)
    rows, height = [], page * pages
    for row in range(height):
        if (row + 1) % page == 0 and row < height - 1:
            rows.append(bytes((240,)) * width)
        else:
            dark = rng.randrange(1, 120)
            rows.append(bytes((rng.randrange(0, 60),)) * dark + bytes((rng.randrange(200, 256),)) * (width - dark))
    return Image.frombytes('L', (width, height), b''.join(rows))


def made_pages(picture, heights, across, limit):
    """The pages a cutting of ``picture`` into pages of ``heights`` rows makes as both rules draw them: each scaled
    (pictures.scaled, 2fd19efe's own) and encoded with its PDF page's size, at the scale at which a page of ``limit``
    rows is PAGE_LONG_SIDE tall."""
    pages, top, scale = [], 0, pictures.PAGE_LONG_SIDE / limit
    for height in heights:
        crop = picture.crop((0, top, picture.width, top + height))
        pages.append(pictures.encode(pictures.scaled(Image, crop), (round(across * scale, 2),
                                                                     round(height * scale, 2))))
        top += height
    return pages


def pictures_size(pages) -> int:
    """The bytes of ``pages``' pictures: what MAX_PDF_BYTES is held against as they are encoded."""
    return sum(len(page.data) for page in pages)


def ends_counted(height, least, most, room) -> int:
    """How many page ends - the row after a page but the last - some cutting of ``height`` rows into pages of ``least``
    to ``most`` rows, at most ``room`` of them, has: rows L take k such pages only where k * least <= L <= k * most, so
    an end needs its rows above and below each to take some count, their fewest (L / most, rounded up) at most ``room``
    together."""
    def fewest(rows):
        pages = -(-rows // most)
        return pages if pages * least <= rows else None
    return sum(1 for end in range(1, height) if fewest(end) is not None and fewest(height - end) is not None
               and fewest(end) + fewest(height - end) <= room)


def crossings(flags, heights) -> int:
    """How many of the cuts between pages of ``heights`` run through a line of text: a page's last row and the next
    page's first both rows of text (``flags``, text_flags')."""
    cuts, top = [], 0
    for height in heights[:-1]:
        top += height
        cuts.append(top)
    return sum(1 for cut in cuts if flags[cut - 1] and flags[cut])


def fewest_crossings(flags, width) -> int:
    """The fewest cuts through a line of text that ANY cut of a picture of ``width`` pixels and len(``flags``) rows into
    the fewest pages of at most twice its width, each taller than it is wide, can make - a dynamic programme over where
    each page ends, inside the bands those pages allow (a picture whose height is near a whole number of such pages
    leaves each cut a narrow band, which may hold no gap between lines)."""
    height, limit = len(flags), 2 * width
    count = -(-height // limit)
    least = min(max(width + 1, -(-height // (2 * count))), height // count)
    best = {0: 0}
    for index in range(1, count):
        low = max(index * least, height - (count - index) * limit)
        high = min(index * limit, height - (count - index) * least)
        best = {cut: min(value for top, value in best.items() if least <= cut - top <= limit)
                + (flags[cut - 1] and flags[cut]) for cut in range(low, high + 1)
                if any(least <= cut - top <= limit for top in best)}
    return min(value for top, value in best.items() if least <= height - top <= limit)


def inked_rows(picture) -> list:
    """(first, last) of each run of rows of ``picture`` that hold any ink (a pixel that is not white)."""
    grey = picture.convert('L')
    width, height = grey.size
    data, white = grey.tobytes(), b'\xff' * width
    runs, start = [], None
    for row in range(height):
        inked = data[row * width:(row + 1) * width] != white
        if inked and start is None:
            start = row
        elif not inked and start is not None:
            runs.append((start, row - 1))
            start = None
    if start is not None:
        runs.append((start, height - 1))
    return runs


def jpeg_segments(data: bytes) -> list:
    """The marker of each segment of a JPEG stream before its first scan (SOS, 0xDA, included)."""
    if data[:2] != b'\xff\xd8':
        raise AssertionError('not a JPEG stream')
    found, at = [], 2
    while at + 4 <= len(data):
        if data[at] != 0xFF:
            raise AssertionError(f'no marker at {at}')
        marker = data[at + 1]
        found.append(marker)
        if marker == 0xDA:
            return found
        at += 2 + int.from_bytes(data[at + 2:at + 4], 'big')
    raise AssertionError('no scan')


def heic_bytes():
    """A HEIC made with pillow-heif, or None when the test venv does not have it (the caller skips, saying why)."""
    try:
        import pillow_heif
    except ImportError:
        return None
    pillow_heif.register_heif_opener()
    return encoded(note_picture((300, 400)), 'HEIF', quality=90)


HEIF_ABSENT = ('pillow-heif is not installed in this test venv, so a real HEIC is not decoded here; it is pinned in '
               'requirements.txt (and requirements-dev.txt reads it), so CI and the image decode one; the HEIC byte '
               'check and the refusal without the library are tested below either way')


# --- the byte checks --------------------------------------------------------------------------------------------------

class FormatAgreementTests(SimpleTestCase):
    """A file is of its suffix's format only when its own bytes say so (formats.agrees), never by its name alone."""

    def samples(self):
        return {formats.DOC: word_97(), formats.RTF: RTF, formats.ODT: odt(),
                formats.JPEG: oriented_jpeg(1), formats.PNG: encoded(banded(), 'PNG'),
                formats.HEIF: ftyp(b'heic', (b'mif1', b'heic')), formats.TIFF: encoded(banded(), 'TIFF'),
                formats.WEBP: encoded(banded(), 'WEBP')}

    def test_each_format_agrees_with_its_own_bytes_and_with_no_other_formats(self):
        samples = self.samples()
        self.assertEqual(sorted(samples), sorted(formats.FORMATS))
        for fmt, data in samples.items():
            for other in formats.FORMATS:
                with self.subTest(file=fmt, checked_as=other):
                    self.assertEqual(formats.agrees(other, data), other == fmt)
        for data in (b'', b'%PDF-1.7 synthetic', f.NOTE.encode(), b'PK\x03\x04 not a zip'):
            self.assertFalse(any(formats.agrees(fmt, data) for fmt in formats.FORMATS))
        self.assertFalse(formats.agrees('docx', word_97()))  # a format this module does not name: never
        self.assertFalse(formats.agrees(formats.PNG, 'not bytes'))

    def test_a_compound_file_is_a_word_document_only_when_its_root_holds_word_document(self):
        self.assertTrue(formats.agrees(formats.DOC, word_97()))
        self.assertTrue(formats.agrees(formats.DOC, word_97(shift=12)))  # version 4: 4,096-byte sectors
        self.assertTrue(formats.agrees(formats.DOC, cfb([ROOT, {'name': 'WordDocument', 'type': 2}])))
        refused = {
            'an Excel workbook': cfb([ROOT, {'name': 'Workbook', 'type': 2}]),
            'WordDocument as a storage': cfb([ROOT, {'name': 'WordDocument', 'type': 1}]),
            'WordDocument below another storage (an embedded object)': cfb(
                [ROOT, {'name': 'ObjectPool', 'type': 1, 'child': 2}, {'name': 'WordDocument', 'type': 2}]),
            'a directory chain that loops': word_97(fat_override={1: 1}),
            'a directory past the file': word_97(first_directory=99),
            'a file cut before its directory': word_97(truncate=600),
            'a sibling that names itself': cfb([ROOT, {'name': 'CompObj', 'type': 2, 'left': 1}]),
            'a sibling past the directory': cfb([ROOT, {'name': 'CompObj', 'type': 2, 'right': 400}]),
            'a first entry that is not the root': cfb([{'name': 'WordDocument', 'type': 2, 'child': 1},
                                                       {'name': 'WordDocument', 'type': 2}]),
            'another version': word_97()[:26] + b'\x05\x00' + word_97()[28:],
            'the signature alone': formats.CFB_SIGNATURE + bytes(600),
        }
        for why, data in refused.items():
            with self.subTest(why):
                self.assertFalse(formats.agrees(formats.DOC, data))

    def test_an_opendocument_file_is_text_only_by_its_first_entry_stored_as_the_text_type(self):
        self.assertTrue(formats.agrees(formats.ODT, odt()))
        for why, data in {'a template': odt(ODT_TYPE + '-template'), 'a master document': odt(ODT_TYPE + '-master'),
                          'a spreadsheet': odt('application/vnd.oasis.opendocument.spreadsheet'),
                          'the type compressed': odt(compress=True), 'another entry first': odt(first='content.xml'),
                          'a Word package': open_word_package()}.items():
            with self.subTest(why):
                self.assertFalse(formats.agrees(formats.ODT, data))

    def test_a_heif_file_names_an_hevc_brand_and_avif_is_not_one(self):
        for data in (ftyp(b'heic'), ftyp(b'heix'), ftyp(b'mif1', (b'heic',)), ftyp(b'msf1', (b'hevc',))):
            self.assertTrue(formats.agrees(formats.HEIF, data), data[:24])
        for data in (ftyp(b'avif', (b'mif1', b'miaf')), ftyp(b'mif1', (b'avif', b'miaf')), ftyp(b'isom'),
                     ftyp(b'heic', size=1), ftyp(b'heic', size=9000), b'\x00\x00\x00\x18moov' + bytes(40)):
            self.assertFalse(formats.agrees(formats.HEIF, data), data[:24])

    def test_the_magic_numbers(self):
        self.assertTrue(formats.agrees(formats.TIFF, b'MM\x00*' + bytes(8)))
        self.assertTrue(formats.agrees(formats.TIFF, b'II+\x00' + bytes(8)))  # BigTIFF
        self.assertFalse(formats.agrees(formats.TIFF, b'II\x00*' + bytes(8)))
        self.assertFalse(formats.agrees(formats.WEBP, b'RIFF\x00\x00\x00\x00WAVE'))
        self.assertFalse(formats.agrees(formats.JPEG, b'\xff\xd8'))
        self.assertFalse(formats.agrees(formats.RTF, b' {\\rtf1'))


def open_word_package() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        archive.writestr('[Content_Types].xml', '<Types/>')
        archive.writestr('word/document.xml', '<w:document/>')
    return buffer.getvalue()


class UploadCheckTests(TestCase):  # what the store writes is sealed with its practice's own key, a row
    """storage.media_type_for: each new suffix with bytes of its format, its own media type; bytes of another format, a
    plain sentence; a PDF, DOCX or TXT checked as before release 4.6."""

    def test_every_new_suffix_with_its_own_bytes_is_its_media_type(self):
        cases = {'note.doc': (word_97(), 'application/msword'), 'note.rtf': (RTF, 'application/rtf'),
                 'note.odt': (odt(), ODT_TYPE), 'photo.jpg': (oriented_jpeg(1), 'image/jpeg'),
                 'photo.JPEG': (oriented_jpeg(6), 'image/jpeg'), 'scan.png': (encoded(banded(), 'PNG'), 'image/png'),
                 'photo.heic': (ftyp(b'heic'), 'image/heic'), 'photo.HEIF': (ftyp(b'mif1', (b'heic',)), 'image/heif'),
                 'scan.tif': (encoded(banded(), 'TIFF'), 'image/tiff'),
                 'scan.tiff': (encoded(banded(), 'TIFF'), 'image/tiff'), 'photo.webp': (encoded(banded(), 'WEBP'),
                                                                                       'image/webp')}
        for name, (data, media_type) in cases.items():
            with self.subTest(name):
                self.assertEqual(storage.media_type_for(name, data), media_type)
                self.assertEqual(storage.ALLOWED_SUFFIXES[Path(name).suffix.lower()], media_type)

    def test_bytes_of_another_format_are_refused_with_a_plain_sentence(self):
        png = encoded(banded(), 'PNG')
        for name, data, sentence in (
                ('photo.jpg', png, 'The file is named .jpg but is not a JPEG picture.'),
                ('scan.png', oriented_jpeg(1), 'The file is named .png but is not a PNG picture.'),
                ('note.doc', cfb([ROOT, {'name': 'Workbook', 'type': 2}]),
                 'The file is named .doc but is not a Word document.'),
                ('note.odt', odt('application/vnd.oasis.opendocument.spreadsheet'),
                 'The file is named .odt but is not an OpenDocument text document.'),
                ('note.rtf', f.NOTE.encode(), 'The file is named .rtf but is not an RTF document.'),
                ('photo.heic', ftyp(b'avif'), 'The file is named .heic but is not a HEIC or HEIF picture.'),
                ('scan.tiff', png, 'The file is named .tiff but is not a TIFF picture.'),
                ('photo.webp', png, 'The file is named .webp but is not a WebP picture.')):
            with self.subTest(name), self.assertRaises(ValidationError) as caught:
                storage.media_type_for(name, data)
            self.assertEqual(caught.exception.messages, [sentence])
        with self.assertRaises(ValidationError) as caught:
            storage.media_type_for('scan.bmp', b'BM' + bytes(60))
        self.assertEqual(caught.exception.messages, [storage.UPLOAD_TEXT])
        self.assertEqual(storage.UPLOAD_TEXT, 'Upload a PDF, Word (DOCX or DOC), RTF, ODT or TXT file, or a photo or '
                                              'scan (JPG, PNG, HEIC, TIFF or WebP).')

    def test_a_pdf_docx_or_txt_is_checked_by_its_first_eight_bytes_as_before(self):
        self.assertEqual(storage.media_type_for('note.pdf', b'%PDF-1.7 rest'), 'application/pdf')
        self.assertEqual(storage.media_type_for('note.docx', b'PK\x03\x04 anything'), fable_document.DOCX)
        self.assertEqual(storage.media_type_for('note.txt', b'12345678\x00 a NUL past the head'), 'text/plain')
        for name, data, sentence in (('note.pdf', b'not a pdf', 'The file is named .pdf but is not a PDF document.'),
                                     ('note.txt', b'1234\x00', 'The file is named .txt but contains binary data.')):
            with self.subTest(name), self.assertRaises(ValidationError) as caught:
                storage.media_type_for(name, data)
            self.assertEqual(caught.exception.messages, [sentence])

    def test_stored_names_are_release_4_5s_and_download_extensions_cover_the_new_suffixes(self):
        # the security lens's R46-SEC-1: a stored name keeps release 4.5's shape exactly (its pattern, written out in
        # RELEASE_45_NAME), so a new format's original is stored under the bare name and never under its own suffix
        practice = '0b6f6a2e-3c1d-4f7a-9e2b-5d8c7a6b4e3f'
        self.assertEqual(storage.STORAGE_NAME_RE.pattern, RELEASE_45_NAME.pattern)
        self.assertEqual(storage.STORED_SUFFIXES, ('.pdf', '.docx', '.txt'))
        self.assertTrue(storage.STORAGE_NAME_RE.fullmatch(f'{practice}/{"a" * 48}'))
        for suffix in formats.SUFFIXES:
            with self.subTest(suffix):
                self.assertIsNone(storage.STORAGE_NAME_RE.fullmatch(f'{practice}/{"a" * 48}{suffix}'))
        self.assertIsNone(storage.STORAGE_NAME_RE.fullmatch(f'{practice}/{"a" * 48}.bmp'))
        self.assertEqual((customer.EXTENSIONS['image/jpeg'], customer.EXTENSIONS['image/tiff'],
                          customer.EXTENSIONS['application/msword']), ('jpg', 'tiff', 'doc'))
        self.assertEqual(storage.WORD_TYPES, (fable_document.DOCX, 'application/msword', 'application/rtf', ODT_TYPE))
        self.assertEqual(set(storage.CONVERTED_TYPES), set(storage.WORD_TYPES) | set(storage.PICTURE_TYPES))
        self.assertEqual(set(storage.PICTURE_TYPES), {'image/jpeg', 'image/png', 'image/heic', 'image/heif',
                                                      'image/tiff', 'image/webp'})

    def test_every_name_the_store_writes_is_one_release_4_5_reads_and_a_new_formats_is_bare(self):
        # R46-SEC-1: release 4.5's STORAGE_NAME_RE - the gate of its every reader, of a disposal's own_file and of the
        # weekly check - takes .pdf, .docx, .txt or no suffix; a name with another refused every file of a new format
        # after a switch-back (the disposal refused, the export abandoned, the download 409). Every suffix an upload may
        # carry, in either case, and a converted view's: stored, matched by release 4.5's pattern and read back
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        practice = f.workspace().pk
        names = [*storage.ALLOWED_SUFFIXES, *(suffix.upper() for suffix in storage.ALLOWED_SUFFIXES), '']
        with override_settings(ORIGINALS_DIR=str(folder)):
            for suffix in names:
                with self.subTest(suffix=suffix):
                    data = f'%PDF-1.7 stored as {suffix or "no suffix"}'.encode()
                    name, digest, size = storage.store_original(practice, data, f'Synthetic note{suffix}')
                    kept = suffix.lower() if suffix.lower() in ('.pdf', '.docx', '.txt') else ''
                    self.assertRegex(name, rf'\A{practice}/[0-9a-f]{{48}}{re.escape(kept)}\Z')
                    self.assertTrue(RELEASE_45_NAME.fullmatch(name), name)
                    row = SimpleNamespace(storage_name=name, sha256=digest)
                    self.assertEqual((storage.read_original(row), storage.read_own_original(practice, row)),
                                     (data, data))
                    self.assertTrue(storage.in_practice_folder(practice, name))
            converted, _, _ = storage.store_original(practice, b'%PDF-1.7 a view', 'converted.pdf')
            self.assertTrue(RELEASE_45_NAME.fullmatch(converted) and converted.endswith('.pdf'))


# Release 4.5's STORAGE_NAME_RE (e0dd99f8's studio/storage.py, blob f48cae3c), written out here and never read from
# today's module: every name this release stores must be one release 4.5 reads after a switch-back (R46-SEC-1)
RELEASE_45_NAME = re.compile(r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})/([0-9a-f]{48}'
                             r'(?:\.docx|\.pdf|\.txt)?)')


class SentenceTests(SimpleTestCase):
    def test_every_new_sentence_a_member_reads_passes_the_customer_denylist(self):
        from studio import bulk
        sentences = [storage.UPLOAD_TEXT, bulk.REFUSED_TEXT, customer.ORIGINAL_ONLY,
                     *fable_document.CONVERT_TEXTS.values(), *fable_document.PICTURE_REFUSED_TEXT.values(),
                     *fable_document.REFUSED_TEXT.values(),
                     *(f'The file is named {suffix} but is not {formats.NOUNS[fmt]}.'
                       for suffix, (fmt, _type) in formats.SUFFIXES.items())]
        scanner = r.scan_customer()
        hits = scanner.scan_json({'sentences': sentences}, scanner.scan_context())
        self.assertEqual([hit for hit in hits if hit['severity'] == 'hard'], [])
        control = scanner.scan_json({'sentences': ['You have no credit left: buy more tokens.']},
                                    scanner.scan_context())
        self.assertTrue([hit for hit in control if hit['severity'] == 'hard'])  # the scan's own positive control
        self.assertEqual(customer.ORIGINAL_ONLY, 'This document has no PDF copy yet. Download the original file '
                                                 'instead: it can contain links and embedded content.')


# --- a photo or scan made into PDF pages ----------------------------------------------------------------------------

class PictureTests(SimpleTestCase):
    """studio.fable.pictures.pdf_of, called here directly (the bounded child runs it the same way)."""

    def test_each_exif_orientation_is_applied_so_the_page_is_upright(self):
        # where the stored picture's left band must land once its orientation is applied (EXIF 2.3, tag 274)
        expected = {1: 'left', 2: 'right', 3: 'right', 4: 'left', 5: 'top', 6: 'top', 7: 'bottom', 8: 'bottom'}
        for orientation, side in expected.items():
            with self.subTest(orientation=orientation):
                (box, size, space, kind, picture), = page_pictures(pictures.pdf_of(formats.JPEG,
                                                                                   oriented_jpeg(orientation)))
                self.assertEqual(dark_side(picture), side)
                self.assertEqual(size, (400, 200) if orientation <= 4 else (200, 400))
                self.assertEqual(box, (792.0, 396.0) if orientation <= 4 else (396.0, 792.0))
                self.assertEqual((space, kind), ('/DeviceRGB', '/DCTDecode'))

    def test_every_page_of_a_tiff_is_kept_in_order_each_upright_by_its_own_tag(self):
        pages = [banded((200, 100), 'L'), banded((220, 100), 'L'), banded((240, 100), 'L')]
        for index, page in enumerate(pages):  # each page its own grey in its right half, to tell the pages apart
            ImageDraw.Draw(page).rectangle((page.width // 2, 0, page.width - 1, page.height - 1), fill=120 + 40 * index)
        data = multipage_tiff(pages, [None, 6, None])
        made = page_pictures(pictures.pdf_of(formats.TIFF, data))
        self.assertEqual([item[1] for item in made], [(200, 100), (100, 220), (240, 100)])
        self.assertEqual([dark_side(item[4]) for item in made], ['left', 'top', 'left'])
        greys = [item[4].convert('L').getpixel((item[1][0] - 5, item[1][1] - 5)) for item in made]
        self.assertTrue(all(abs(grey - want) < 12 for grey, want in zip(greys, (120, 160, 200))), greys)

    def test_transparency_lies_on_white_and_cmyk_and_palettes_become_rgb(self):
        layer = Image.new('RGBA', (300, 300), (0, 0, 0, 0))
        ImageDraw.Draw(layer).ellipse((60, 60, 240, 240), fill=(220, 0, 0, 255))
        (box, size, space, kind, picture), = page_pictures(pictures.pdf_of(formats.PNG, encoded(layer, 'PNG')))
        self.assertEqual(space, '/DeviceRGB')
        self.assertTrue(all(channel > 245 for channel in picture.getpixel((5, 5))), picture.getpixel((5, 5)))
        red = picture.getpixel((150, 150))
        self.assertTrue(red[0] > 180 and red[1] < 50 and red[2] < 50, red)
        cmyk = encoded(Image.new('CMYK', (120, 80), (0, 255, 255, 0)), 'JPEG', quality=95)
        (box, size, space, kind, picture), = page_pictures(pictures.pdf_of(formats.JPEG, cmyk))
        red = picture.getpixel((60, 40))
        self.assertEqual(space, '/DeviceRGB')
        self.assertTrue(red[0] > 200 and red[1] < 60 and red[2] < 60, red)
        palette = Image.new('P', (90, 60), 1)
        palette.putpalette([255, 0, 0, 0, 0, 0] + [0] * 762)  # index 1 is black, and it is the transparent one
        palette.info['transparency'] = 1
        (box, size, space, kind, picture), = page_pictures(pictures.pdf_of(formats.PNG, encoded(palette, 'PNG')))
        self.assertTrue(all(channel > 245 for channel in picture.getpixel((45, 30))))  # transparent: on white
        grey = Image.new('LA', (90, 60), (0, 0))
        (box, size, space, kind, picture), = page_pictures(pictures.pdf_of(formats.PNG, encoded(grey, 'PNG')))
        self.assertEqual((space, picture.getpixel((45, 30)) > 245), ('/DeviceGray', True))

    def test_deep_grey_becomes_eight_bit_and_two_tone_stays_two_tone_losslessly(self):
        sixteen = Image.new('I;16', (64, 48), 32768)
        (box, size, space, kind, picture), = page_pictures(pictures.pdf_of(formats.PNG, encoded(sixteen, 'PNG')))
        self.assertEqual(space, '/DeviceGray')
        self.assertTrue(abs(picture.getpixel((32, 24)) - 128) <= 3, picture.getpixel((32, 24)))
        wide = Image.new('I', (64, 48), 51200)
        (box, size, space, kind, picture), = page_pictures(pictures.pdf_of(formats.TIFF, encoded(wide, 'TIFF')))
        self.assertTrue(abs(picture.getpixel((32, 24)) - 200) <= 3, picture.getpixel((32, 24)))
        two_tone = Image.new('1', (2550, 3300), 1)
        ImageDraw.Draw(two_tone).rectangle((100, 100, 1200, 160), fill=0)
        (box, size, space, kind, picture), = page_pictures(pictures.pdf_of(formats.TIFF, encoded(
            two_tone, 'TIFF', compression='group4')))
        self.assertEqual((box, size, space, kind), ((612.0, 792.0), (2550, 3300), '/DeviceGray', '/FlateDecode'))
        self.assertEqual(picture.tobytes(), two_tone.tobytes())  # every pixel as scanned
        floating = encoded(Image.new('F', (32, 32), 0.5), 'TIFF')
        with self.assertRaises(pictures.PictureRefused) as caught:
            pictures.pdf_of(formats.TIFF, floating)
        self.assertEqual(caught.exception.code, pictures.UNREADABLE)

    def test_a_page_longer_than_the_ceiling_is_scaled_down_to_it(self):
        with mock.patch.object(pictures, 'MAX_SIDE', 300):
            made = page_pictures(pictures.pdf_of(formats.PNG, encoded(note_picture((900, 600)), 'PNG')))
            self.assertEqual(made[0][1], (300, 200))
            self.assertEqual(page_pictures(pictures.pdf_of(formats.PNG, encoded(banded((200, 100)), 'PNG')))[0][1],
                             (200, 100))
            two_tone = encoded(Image.new('1', (600, 400), 1), 'PNG')
            self.assertEqual(page_pictures(pictures.pdf_of(formats.PNG, two_tone))[0][1:4],
                             ((300, 200), '/DeviceGray', '/DCTDecode'))
        self.assertEqual((pictures.MAX_SIDE, pictures.PAGE_LONG_SIDE), (3300, 792))  # 300 pixels an inch on 11 inches

    def test_a_decompression_bomb_is_refused_before_it_is_decoded(self):
        bomb = png_bomb()
        self.assertLess(len(bomb), 300_000)  # the positive control: a small file that inflates to 1.6 billion pixels
        decoded, real = [], ImageFile.ImageFile.load

        def spy(image):
            decoded.append(image.size)
            return real(image)
        with mock.patch.object(ImageFile.ImageFile, 'load', spy):
            with self.assertRaises(pictures.PictureRefused) as caught:
                pictures.pdf_of(formats.PNG, bomb)
            pictures.pdf_of(formats.PNG, encoded(banded(), 'PNG'))  # the spy's own control: a picture it sees decoded
        self.assertEqual(caught.exception.code, pictures.TOO_MANY_PIXELS)
        self.assertEqual(decoded and set(decoded), {(400, 200)})  # the bomb never reached the decoder
        self.assertEqual(Image.MAX_IMAGE_PIXELS, 1024 * 1024 * 1024 // 4 // 3)  # Pillow's own guard is given back

    def test_a_tiffs_later_page_is_checked_before_it_is_decoded_which_pillow_does_not(self):
        # Pillow checks only a file's first picture: a second page past the ceiling is this module's to refuse
        large = Image.new('L', (8000, 7000), 255)  # 56 million pixels, compressed to almost nothing
        data = multipage_tiff([Image.new('L', (100, 100), 0), large])
        del large
        self.assertLess(len(data), 1_000_000)
        frames, real = [], TiffImagePlugin.TiffImageFile.load

        def spy(image):
            frames.append(image.tell())
            return real(image)
        with mock.patch.object(TiffImagePlugin.TiffImageFile, 'load', spy), \
                self.assertRaises(pictures.PictureRefused) as caught:
            pictures.pdf_of(formats.TIFF, data)
        self.assertEqual(caught.exception.code, pictures.TOO_MANY_PIXELS)
        self.assertEqual(set(frames), {0})  # the first page was decoded, the second never

    def test_the_page_and_size_ceilings_refuse_never_cut_short(self):
        pages = [Image.new('L', (100, 100), 30 * index) for index in range(6)]
        with mock.patch.object(pictures, 'MAX_PAGES', 5):
            self.assertEqual(len(page_pictures(pictures.pdf_of(formats.TIFF, multipage_tiff(pages[:5])))), 5)
            with self.assertRaises(pictures.PictureRefused) as caught:
                pictures.pdf_of(formats.TIFF, multipage_tiff(pages))
            self.assertEqual(caught.exception.code, pictures.TOO_MANY_PAGES)
        with mock.patch.object(pictures, 'MAX_TOTAL_PIXELS', 25_000), \
                self.assertRaises(pictures.PictureRefused) as caught:
            pictures.pdf_of(formats.TIFF, multipage_tiff(pages[:3]))
        self.assertEqual(caught.exception.code, pictures.TOO_LARGE)
        with mock.patch.object(pictures, 'MAX_PDF_BYTES', 1000), self.assertRaises(pictures.PictureRefused) as caught:
            pictures.pdf_of(formats.PNG, encoded(note_picture(), 'PNG'))
        self.assertEqual(caught.exception.code, pictures.TOO_LARGE)
        self.assertEqual(pictures.MAX_PAGES, pagecheck.MAX_PAGES)  # every page of a scan is page-checked
        self.assertEqual(pictures.MAX_PDF_BYTES, docx_package.MAX_PDF_BYTES)

    def test_a_file_past_the_byte_ceiling_is_refused_before_it_is_opened(self):
        data = encoded(banded(), 'PNG')
        with mock.patch.object(pictures, 'MAX_BYTES', len(data) - 1), \
                mock.patch.object(Image, 'open', side_effect=AssertionError('opened')), \
                self.assertRaises(pictures.PictureRefused) as caught:
            pictures.pdf_of(formats.PNG, data)
        self.assertEqual(caught.exception.code, pictures.TOO_LARGE)
        with mock.patch.object(pictures, 'MAX_BYTES', len(data)):  # at the ceiling: made
            self.assertEqual(len(page_pictures(pictures.pdf_of(formats.PNG, data))), 1)
        self.assertEqual(pictures.MAX_BYTES, settings.MAX_UPLOAD_BYTES)
        self.assertEqual(pictures.MAX_BYTES, converter_server.MAX_REQUEST_BYTES)

    def test_a_webp_and_an_animation_are_their_first_picture_and_the_same_picture_gives_the_same_bytes(self):
        frames = [Image.new('RGB', (120, 90), (200, 0, 0)), Image.new('RGB', (120, 90), (0, 0, 200))]
        animated = encoded(frames[0], 'WEBP', save_all=True, append_images=frames[1:], lossless=True)
        (box, size, space, kind, picture), = page_pictures(pictures.pdf_of(formats.WEBP, animated))
        colour = picture.getpixel((60, 45))
        self.assertTrue(colour[0] > 150 and colour[2] < 80, colour)  # the first frame
        data = oriented_jpeg(6)
        first, second = pictures.pdf_of(formats.JPEG, data), pictures.pdf_of(formats.JPEG, data)
        self.assertEqual(first, second)
        self.assertTrue(first.startswith(b'%PDF-1.4\n'))
        for absent in (b'/Info', b'/CreationDate', b'/Producer', b'Exif', b'/ID'):
            self.assertNotIn(absent, first)

    def test_bytes_that_are_not_their_format_or_cannot_be_read_are_refused(self):
        png, jpeg = encoded(banded(), 'PNG'), oriented_jpeg(1)
        for fmt, data in ((formats.JPEG, png), (formats.PNG, jpeg), (formats.JPEG, jpeg[:len(jpeg) // 2]),
                          (formats.DOC, word_97()), ('gif', b'GIF89a')):
            with self.subTest(fmt=fmt, head=data[:4]), self.assertRaises(pictures.PictureRefused) as caught:
                pictures.pdf_of(fmt, data)
            self.assertEqual(caught.exception.code, pictures.UNREADABLE)

    def test_a_heic_photo_is_made_into_a_page(self):
        data = heic_bytes()
        if data is None:
            self.skipTest(HEIF_ABSENT)
        self.assertTrue(formats.agrees(formats.HEIF, data))
        (box, size, space, kind, picture), = page_pictures(pictures.pdf_of(formats.HEIF, data))
        self.assertEqual((size, space), ((300, 400), '/DeviceRGB'))

    def test_a_heic_photo_is_refused_never_guessed_when_its_library_cannot_be_loaded(self):
        with mock.patch.dict(sys.modules, {'pillow_heif': None}), \
                self.assertRaises(pictures.PictureRefused) as caught:
            pictures.pdf_of(formats.HEIF, ftyp(b'heic', (b'mif1',)))
        self.assertEqual(caught.exception.code, pictures.UNREADABLE)
        self.assertIn('the HEIC library could not be loaded', str(caught.exception))
        self.assertEqual(fable_document.PICTURE_REFUSED_TEXT[pictures.UNREADABLE],
                         'The photo or scan could not be opened. Save it as a JPEG or a PDF and upload it again.')


class LongPictureTests(SimpleTestCase):
    """The clinical lens's R46-LENS-2 (the lead's D1091): a picture more than three times longer than wide is never
    squeezed onto one page. A tall one is cut, top to bottom, into pages at least as tall as wide and at most twice as
    tall - in order, nothing dropped and no row twice, the cut pages counting toward the page limit; a wide one (a
    panorama) is refused with a plain sentence. Repair round 3 (the re-attack's R46D-CP-1, the lead's D1104): of every
    such cutting it takes one whose least even cut - by the spread of the greys of the row a page ends with - is as
    even as any allows, then the fewest pages that allows, each cut at the most even row that keeps both, nearest its
    aim on a tie: so a gap between lines, a row of one grey on any plain background, ends every page wherever some such
    cutting allows it - with a page more than the fewest where the fewest cannot (round 2 kept the fewest, and its cuts
    ran through lines, light mode too)."""

    def assert_cut(self, heights, width, total, pages=None):
        """``total`` rows in all, each page at least ``width`` rows and at most twice it - never wider than tall, never
        past the most rows, so never under half its aim - and ``pages`` of them (default: the fewest such)."""
        self.assertEqual(sum(heights), total)
        self.assertTrue(all(width <= height <= 2 * width for height in heights), heights)
        self.assertEqual(len(heights), pages if pages is not None else -(-total // (2 * width)))

    def test_a_long_screenshot_is_cut_into_pages_at_its_full_pixels_never_squeezed_onto_one(self):
        # the lens's case: 1170 x 14000 with 36-pixel text was one page 0.9 inch wide, its text scaled to 8 pixels
        shot = long_screenshot()
        made = page_pictures(pictures.pdf_of(formats.PNG, encoded(shot, 'PNG')))
        sizes = [item[1] for item in made]
        self.assertEqual({width for width, _ in sizes}, {1170})  # every page at the screenshot's own pixels
        self.assert_cut([height for _, height in sizes], 1170, 14000, pages=7)  # nothing dropped, no row twice
        self.assertEqual({item[0][0] for item in made}, {396.0})  # one scale on every page: 5.5 inches wide
        self.assertTrue(all(item[0][1] <= 792.0 for item in made))
        bounds = page_bounds([height for _, height in sizes])
        for (_, (width, height), _, _, picture), (top, _last) in zip(made, bounds):  # in order: the rows at its place
            original = shot.crop((0, top, width, top + height)).convert('L')
            self.assertLess(ImageStat.Stat(ImageChops.difference(picture.convert('L'), original)).mean[0], 3)
        self.assertGreater(len(inked_rows(shot)), 250)  # the control: the lines of text are there to cut through
        # six pages of at most 2,340 rows hold 14,040: 40 rows to spare in all, and no cut into six keeps every line
        # whole (the programme's fewest crossings is one: round 2 took six and crossed it). Seven keep every line whole,
        # so the cut takes seven and crosses none - the least uneven worst cut first, then the fewest pages (D1104)
        flags = text_flags(shot)
        self.assertEqual(fewest_crossings(flags, 1170), 1)
        self.assertEqual(crossings(flags, [height for _, height in sizes]), 0)

    def test_a_screenshot_is_cut_between_its_lines_on_any_background(self):
        # the re-attack's R46C-1 (probe_cut_modes.py): least_ink took the brightest row, so in dark mode and iOS's dark
        # mode all six cuts ran through a line of text (light: none). A gap between lines is a row of one grey on a
        # dark page, a colour and a soft gradient down the page as on a white one: 1170 x 13000, six pages with rows to
        # spare, keeps every line whole on each background
        schemes = {'light': {}, 'dark': {'background': 'black', 'ink': 'white'},
                   'ios dark': {'background': (28, 28, 30), 'ink': (235, 235, 245)},
                   'colour': {'background': (214, 232, 250), 'ink': (16, 40, 96)},
                   'gradient': {'background': (252, 252, 250), 'fade': (198, 206, 220)}}
        for name, scheme in schemes.items():
            with self.subTest(scheme=name):
                shot = long_screenshot(height=13000, **scheme)
                heights = [item[1][1] for item in page_pictures(pictures.pdf_of(formats.PNG, encoded(shot, 'PNG')))]
                self.assert_cut(heights, 1170, 13000)
                lines = text_rows(shot)
                self.assertGreater(len(lines), 250)  # the control: the lines are there to cut through
                bounds = page_bounds(heights)
                for first, last in lines:
                    self.assertTrue(any(start <= first and last <= end for start, end in bounds), (first, last))
        # the lens's own 1170 x 14000, in its three schemes: whatever the background, seven pages and every line whole,
        # where every cut into the fewest, six, crosses one (40 rows to spare) and least_ink crossed six in dark mode
        for name in ('light', 'dark', 'ios dark'):
            with self.subTest(scheme=name, height=14000):
                shot = long_screenshot(**schemes[name])
                heights = [item[1][1] for item in page_pictures(pictures.pdf_of(formats.PNG, encoded(shot, 'PNG')))]
                self.assert_cut(heights, 1170, 14000, pages=7)
                flags = text_flags(shot)
                self.assertEqual((fewest_crossings(flags, 1170), crossings(flags, heights)), (1, 0))

    def test_a_rows_spread_is_how_unevenly_its_greys_spread_whatever_its_brightness(self):
        def strip(*pairs):  # one row a pair of greys, alternating across 40 pixels
            return Image.frombytes('L', (40, len(pairs)), b''.join(bytes(pair) * 20 for pair in pairs))
        # width times the sum of squared differences from the row's own mean, in whole numbers: for a row of two greys
        # a and b, half each, 400 x (a - b) squared - a dark even row less than a bright uneven one; one grey, none
        self.assertEqual(pictures.spreads(strip((250, 200), (20, 30), (255, 0), (28, 28), (255, 255), (128, 128))),
                         [1_000_000, 40_000, 26_010_000, 0, 0, 0])
        page = Image.new('RGB', (40, 3), (28, 28, 30))  # iOS's dark mode: its even rows, not its bright text
        ImageDraw.Draw(page).line((0, 1, 39, 1), fill=(235, 235, 245))
        ImageDraw.Draw(page).point((5, 2), fill=(235, 235, 245))
        found = pictures.spreads(page)
        self.assertEqual(found[:2], [0, 0])  # an even bright row is as even as an even dark one
        self.assertGreater(found[2], 0)
        self.assertEqual(pictures.spreads(Image.new('1', (8, 2), 1)), [0, 0])  # a two-tone page, read as grey

    def test_a_cut_falls_at_the_most_even_row_nearest_its_aim_never_across_a_line(self):
        # 300 x 1000: two pages of 300 to 600 rows, the first ending at one of rows 399-599. Rows 400-499 and 540-569
        # are white, each as even as a row can be, and the one nearest its aim (half the picture: row 499) ends the
        # first page - the line of ink at rows 500-539 begins the second, whole
        page = Image.new('1', (300, 1000), 1)
        draw = ImageDraw.Draw(page)
        for first, last in ((40, 99), (140, 199), (300, 399), (500, 539), (570, 629), (700, 759)):
            draw.rectangle((10, first, 289, last), fill=0)
        made = page_pictures(pictures.pdf_of(formats.PNG, encoded(page, 'PNG')))
        self.assertEqual([item[1] for item in made], [(300, 500), (300, 500)])
        self.assertEqual(made[1][4].crop((0, 70, 300, 130)).tobytes(), page.crop((0, 570, 300, 630)).tobytes())
        rebuilt, top = Image.new('1', (300, 1000), 0), 0
        for _, (_, height), _, _, picture in made:
            rebuilt.paste(picture, (0, top))
            top += height
        self.assertEqual(rebuilt.tobytes(), page.tobytes())  # every row once, in order, losslessly
        # with no even row a page can end at, the cut is still the most even: every row of 300-799 alternates black and
        # white but row 520, two close dark greys, and row 530, two bright ones further apart - the brightest row,
        # where least_ink cut
        rows = [bytes((100, 120) if row == 520 else (255, 215) if row == 530 else (0, 255)) * 150
                if 300 <= row < 800 else b'\xff' * 300 for row in range(1000)]
        striped = Image.frombytes('L', (300, 1000), b''.join(rows))
        made = page_pictures(pictures.pdf_of(formats.PNG, encoded(striped, 'PNG')))
        self.assertEqual([item[1] for item in made], [(300, 521), (300, 479)])

    def test_where_the_fewest_pages_would_cut_across_a_line_one_more_page_keeps_it_whole(self):
        # the re-attack's R46D-CP-1: 100 x 400 makes two pages of at most 200 rows only by a cut at row 200, through the
        # line of ink at rows 190-209; three pages of 100 to 200 rows can each end at a white row, so three are made,
        # each cut nearest its aim (a third of the picture)
        page = Image.new('1', (100, 400), 1)
        ImageDraw.Draw(page).rectangle((5, 190, 94, 209), fill=0)
        made = page_pictures(pictures.pdf_of(formats.PNG, encoded(page, 'PNG')))
        self.assertEqual([item[1] for item in made], [(100, 133), (100, 134), (100, 133)])
        # where MAX_PAGES leaves only two, the two are made - cut through the line, never refused: the least uneven worst
        # cut of the cuttings that fit the pages left
        with mock.patch.object(pictures, 'MAX_PAGES', 2):
            made = page_pictures(pictures.pdf_of(formats.PNG, encoded(page, 'PNG')))
        self.assertEqual([item[1] for item in made], [(100, 200), (100, 200)])

    def test_the_cut_is_the_least_uneven_worst_cut_then_the_fewest_pages_then_the_most_even_nearest_its_aim(self):
        # the lead's D1104, against every cutting of small pictures (least_worst: a brute force over where each page
        # ends): of the cuttings into pages of the true width (rounded up) to twice it, at most the pages MAX_PAGES
        # leaves after those before, the cut's worst row - the least even a page ends with - is the least any has, its
        # pages the fewest at that worst, and each cut, top to bottom, the most even of the rows that still allow both,
        # the nearest its aim on a tie, then the later - and, repair round 4 (the re-attack's R46E-CROSS-1), of the
        # cuttings at that worst into those pages, one whose page ends' spreads sum least, each cut among the ends that
        # keep that sum. Repair round 4 (the re-attack's R46E-TIME-1, the lead's
        # D1106): a row's spread is read once at most, and only where it can decide the cut - not where some cutting
        # within the pages left ends every page but the last at a row of one grey (its worst, 0, the least), nor at a
        # row no such cutting can end a page with another after at (page_ends) - and no row is read where nothing is
        # cut. A refusal (TOO_MANY_PAGES) only where no cutting fits, before any row is read
        rng = random.Random(1104)
        cut = refused = 0
        for _ in range(500):
            width, aspect = rng.randint(1, 6), rng.choice((1.0, 1.0, 1.0, 98 / 204, 0.7, 2.0, 1 / 0.7))
            across = width if aspect == 1.0 else width * aspect
            height = int(3 * across) + 1 + rng.randint(0, 30)
            before = rng.choice((0, 0, 0, 195, 198))
            rows = [rng.choice((0, 3, 7, 1000 + rng.randrange(9))) for _ in range(height)]
            least = width if aspect == 1.0 else math.ceil(across)
            most = 2 * width if aspect == 1.0 else max(1, int(2 * across))
            if not any(count * least <= height <= count * most for count in range(1, height + 1)):
                least = 1  # a strip under 1.5 rows across whose rows are odd in number: no page holds its true width
            want = least_worst(rows, least, most, pictures.MAX_PAGES - before)
            read = []
            spreads, one_grey = given_rows(rows, read)
            with self.subTest(width=width, aspect=aspect, height=height, before=before), \
                    mock.patch.object(pictures, 'spreads', side_effect=spreads), \
                    mock.patch.object(pictures, 'one_grey', side_effect=one_grey) as tested:
                if want is None:
                    with self.assertRaises(pictures.PictureRefused) as caught:
                        list(pictures.pieces(Image.new('L', (width, height)), before, aspect))
                    self.assertEqual(caught.exception.code, pictures.TOO_MANY_PAGES)
                    self.assertEqual((read, tested.call_count), ([], 0))
                    refused += 1
                    continue
                heights = [piece.size[1] for piece, _ in pictures.pieces(Image.new('L', (width, height)), before,
                                                                          aspect)]
                worst, count, total, found = want
                ends = [sum(heights[:index]) for index in range(1, len(heights))]
                self.assertEqual((max((rows[end - 1] for end in ends), default=-1), len(heights)), (worst, count))
                decides = [] if worst <= 0 else sorted(end - 1 for end in page_ends(
                    height, least, most, pictures.MAX_PAGES - before) if rows[end - 1])
                self.assertEqual(sorted(read), decides)  # each read once, only those
                if count == 1:
                    self.assertEqual(tested.call_count, 0)
                self.assertEqual(sum(rows[end - 1] for end in ends), max(total, 0))  # the least sum (round 4)
                top, left = 0, total
                for index, end in enumerate(ends, start=1):
                    aim = (index * height + count // 2) // count
                    keep = [after for after in range(top + least, min(top + most, height - 1) + 1)
                            if rows[after - 1] <= worst and rows[after - 1] + min(
                                (sum_ for (each, pages), sum_ in found[after].items()
                                 if each <= worst and pages == count - index), default=math.inf) == left]
                    self.assertEqual(end, min(keep, key=lambda after: (rows[after - 1], abs(after - aim), -after)))
                    top, left = end, left - rows[end - 1]
                cut += count > 1
        self.assertGreater((cut, refused), (300, 20))  # the control: both outcomes are tried

    def test_a_rows_spread_is_read_only_where_it_can_decide_the_cut(self):
        # repair round 4 (the re-attack's R46E-TIME-1, the lead's D1106): round 3 read every row's spread (14,000 of the
        # lens's 1170 x 14000 screenshot) and halved over them all, and a scan round 2 made in 45 s ran out of its time.
        # The cut reads only the rows a page with another after it can end at in some cutting within the pages left -
        # 1,170 to 12,830 here, 11,661 rows - and of those first only whether each is of one grey; where every page but
        # the last can end at such a row, as here, no spread is read at all, and the cut is round 3's: seven pages
        shot = long_screenshot()
        with mock.patch.object(pictures, 'spreads', wraps=pictures.spreads) as read, \
                mock.patch.object(pictures, 'one_grey', wraps=pictures.one_grey) as tested:
            heights = [item[1][1] for item in page_pictures(pictures.pdf_of(formats.PNG, encoded(shot, 'PNG')))]
        self.assertEqual(heights, [2004, 1980, 2016, 2004, 1980, 2016, 2000])
        self.assertEqual(read.call_count, 0)
        self.assertEqual(sum(call.args[2] - call.args[1] for call in tested.call_args_list), 11_661)
        self.assertEqual({(call.args[1], call.args[2]) for call in tested.call_args_list}, {(1169, 12830)})
        # no row of one grey: 300 x 1000, every row two greys - row 499 two close ones, the most even - so the spreads
        # of the rows two pages can end at, 299 to 699, are read, each once: 401 rows of 1,000; one minimax pass finds
        # the least worst, its fewest pages fit, and no halving follows (_fewest: the one-grey pass and the fit, two)
        rows = [bytes((100, 120) if row == 499 else (40, 200) if row == 520 else (0, 255)) * 150 for row in range(1000)]
        striped = Image.frombytes('L', (300, 1000), b''.join(rows))
        with mock.patch.object(pictures, 'spreads', wraps=pictures.spreads) as read, \
                mock.patch.object(pictures, '_fewest', wraps=pictures._fewest) as passes:
            self.assertEqual([piece.size[1] for piece, _ in pictures.pieces(striped)], [500, 500])
        rows_read = [row for call in read.call_args_list for row in call.args[1]]
        self.assertEqual((len(rows_read), len(set(rows_read)), min(rows_read), max(rows_read)), (401, 401, 299, 699))
        self.assertEqual(passes.call_count, 2)
        # TOO_MANY_PAGES before any row is tested or read (test_the_cut_pages_count_toward_the_page_limit... too)
        with mock.patch.object(pictures, 'MAX_PAGES', 1), \
                mock.patch.object(pictures, 'spreads', side_effect=AssertionError('a row was read')), \
                mock.patch.object(pictures, 'one_grey', side_effect=AssertionError('a row was tested')), \
                self.assertRaises(pictures.PictureRefused) as caught:
            list(pictures.pieces(striped))
        self.assertEqual(caught.exception.code, pictures.TOO_MANY_PAGES)
        # the reading itself: a narrow row from its bytes, a wide one from its histogram - the same spreads, each the
        # sum of squared differences from its row's mean times its width
        for width in (pictures._NARROW - 1, pictures._NARROW, 1170):
            with self.subTest(width=width):
                picture = Image.frombytes('L', (width, 3), bytes((7 * x + 31 * y) % 256 for y in range(3)
                                                                  for x in range(width)))
                values = [[(7 * x + 31 * y) % 256 for x in range(width)] for y in range(3)]
                self.assertEqual(pictures.spreads(picture, [2, 0]),
                                 [width * sum(v * v for v in values[row]) - sum(values[row]) ** 2 for row in (2, 0)])
                self.assertEqual(pictures.one_grey(picture, 0, 3), [False] * 3)
        self.assertEqual(pictures.one_grey(Image.new('L', (1, 4), 9), 0, 4), [True] * 4)  # one pixel: one grey
        # one grey is exactly one: a row of two greys a level apart spreads some (22,500 here) and is no row of one
        # grey, so 300 x 1000 of such rows, but for row 549 of one grey, is cut at 550 - where every page but the last
        # can end at a row of one grey - not at its aim, 500, as if every row were one
        near = [bytes((200, 201)) * 150 if row != 549 else bytes((200,)) * 300 for row in range(1000)]
        nearly = Image.frombytes('L', (300, 1000), b''.join(near))
        self.assertEqual(pictures.spreads(nearly, [548, 549]), [22_500, 0])
        self.assertEqual(pictures.one_grey(nearly, 548, 550), [False, True])
        self.assertEqual([piece.size[1] for piece, _ in pictures.pieces(nearly)], [550, 450])

    def test_the_least_worst_within_the_pages_left_by_one_pass_by_a_pass_a_spare_page_or_by_halving(self):
        # repair round 4 (R46E-TIME-1, the lead's D1106): the least worst of a cutting of any count is found in one
        # pass, and only where its fewest pages pass the pages left is the least worst within them sought - in one pass
        # where none are spare (every cutting within them has the fewest pages), else in a pass a spare page where the
        # spare pages are fewer than a halving search's passes over the distinct spreads above it, else by that search.
        # Small square pictures whose most even rows sit every (width + 1) rows - so the least worst of any count wants
        # pages of width + 1 rows, more of them than the pages left allow - each against the brute force (least_worst,
        # each cut by the rule's key), every way taken
        rng = random.Random(1106)
        ways = {'one pass': 0, 'a pass a spare page': 0, 'halving': 0}
        for _ in range(300):
            width = rng.randint(1, 3)
            height = rng.randint(3 * width + 1, 40 * width)
            rows = [rng.randint(1, 30) if (row + 1) % (width + 1) == 0 else rng.randint(100, 10 ** 6)
                    for row in range(height)]
            count, lattice = -(-height // (2 * width)), height // (width + 1)
            room = count + rng.choice((0, rng.randint(0, max(0, lattice - count - 1)), max(0, lattice - count - 1)))
            read = []
            spreads, one_grey = given_rows(rows, read)
            with self.subTest(width=width, height=height, room=room), \
                    mock.patch.object(pictures, 'spreads', side_effect=spreads), \
                    mock.patch.object(pictures, 'one_grey', side_effect=one_grey), \
                    mock.patch.object(pictures, '_least_worst', wraps=pictures._least_worst) as worst_passes, \
                    mock.patch.object(pictures, '_fewest', wraps=pictures._fewest) as passes:
                heights = [piece.size[1] for piece, _ in pictures.pieces(Image.new('L', (width, height)),
                                                                          pictures.MAX_PAGES - room)]
                self.assertEqual(heights, rule_heights(rows, width, 2 * width, room))
                if count == room:
                    ways['one pass'] += worst_passes.call_count == 1 and len(heights) > 1
                elif len(worst_passes.call_args_list) == 2:
                    ways['a pass a spare page'] += 1
                elif passes.call_count > 2:
                    ways['halving'] += 1
        self.assertTrue(all(ways.values()), ways)  # the control: each way is taken

    def test_a_files_spreads_are_read_within_its_budget_and_a_frame_past_it_takes_round_2s_cut(self):
        # repair round 5 (the re-attack's R46F-TIME-1, the lead's D1110): round 4 read each frame's spreads wherever no
        # cutting ended every page at a row of one grey, so a scan of 39 such frames that round 2 made in 43 s ran out
        # of its time. A file now reads its spreads within SPREAD_BUDGET - counted in pixels, its rows read times its
        # width (repair round 6, the re-attack's R46G-PHONE-1, the lead's D1115) - every frame first taking the one-grey
        # test (no spread read, nothing counted); a frame whose pixels to read would pass what the file has left is cut
        # by round 2's rule - its fewest pages, each at its window's most even row - and every other frame by round 4's
        # exact rule. 300 x 1000, every row two greys far apart (no row of one grey): row 579 the most even, row 520 a
        # little less. The exact rule reads the 401 rows a page can end at in some cutting (299 to 699) and cuts at 580;
        # round 2's window around its aim, rows 449 to 549, holds row 520, so it cuts at 521
        rows = [bytes((100, 120) if row == 579 else (40, 200) if row == 520 else (0, 255)) * 150 for row in range(1000)]
        uneven = Image.frombytes('L', (300, 1000), b''.join(rows))
        values = pictures.spreads(uneven)
        self.assertEqual((rule_heights(values, 300, 600, 200), round_2_heights(values, 300, 600)),
                         ([580, 420], [521, 479]))
        # a frame with rows of one grey to cut at (a line across rows 480-519): the least worst 0, no spread read
        gap = Image.new('L', (300, 1000), 255)
        ImageDraw.Draw(gap).rectangle((10, 480, 289, 519), fill=0)
        # 40 x 160, no row of one grey: its 81 rows a page can end at are read; the exact rule takes three pages, ending
        # at rows 59 and 99, the most even two, where round 2's two pages end at its one row the fewest allow, 79
        small_rows = [bytes((100, 120) if row == 59 else (90, 130) if row == 99 else (0, 255)) * 20
                      for row in range(160)]
        small = Image.frombytes('L', (40, 160), b''.join(small_rows))
        self.assertEqual((rule_heights(pictures.spreads(small), 40, 80, 200),
                          round_2_heights(pictures.spreads(small), 40, 80)), ([60, 40, 60], [80, 80]))
        scan = multipage_tiff([uneven, uneven, uneven, gap, small])
        # the budget a file: 270,000 pixels - the first two frames read 401 rows of 300 each (120,300 pixels each,
        # 29,400 left), the third's 120,300 would pass it, so round 2 cuts it, unread; the fourth reads none; the
        # fifth's 81 rows of 40, 3,240 pixels, fit what is left and are read by the exact rule. Counted in rows, those
        # 270,000 would hold every frame's
        for budget, read_pixels, fell_back, heights in (
                (270_000, 2 * 120_300 + 3_240, 1, [580, 420, 580, 420, 521, 479, 480, 520, 60, 40, 60]),
                (pictures.SPREAD_BUDGET, 3 * 120_300 + 3_240, 0, [580, 420] * 3 + [480, 520, 60, 40, 60])):
            with self.subTest(budget=budget), mock.patch.object(pictures, 'SPREAD_BUDGET', budget), \
                    mock.patch.object(pictures, 'spreads', wraps=pictures.spreads) as read, \
                    mock.patch.object(pictures, 'one_grey', wraps=pictures.one_grey) as tested, \
                    mock.patch.object(pictures, '_fewest_cuts', wraps=pictures._fewest_cuts) as fell:
                made = page_pictures(pictures.pdf_of(formats.TIFF, scan))
                self.assertEqual([item[1][1] for item in made], heights)
                self.assertEqual(sum(len(call.args[1]) * call.args[0].size[0] for call in read.call_args_list),
                                 read_pixels)
                self.assertEqual(fell.call_count, fell_back)
                self.assertEqual(tested.call_count, 5)  # every frame first takes the one-grey test
        # the budget is a file's: the same scan again reads again
        with mock.patch.object(pictures, 'SPREAD_BUDGET', 270_000), \
                mock.patch.object(pictures, 'spreads', wraps=pictures.spreads) as read:
            pictures.pdf_of(formats.TIFF, scan)
            pictures.pdf_of(formats.TIFF, scan)
        self.assertEqual(sum(len(call.args[1]) * call.args[0].size[0] for call in read.call_args_list),
                         2 * (2 * 120_300 + 3_240))
        # the one-grey test is not counted: with rows 300-349 of one grey, which end no cutting's every page, the frame
        # reads its other 351 rows, 105,300 pixels - within a budget of exactly that, by the exact rule
        partial = Image.frombytes('L', (300, 1000), b''.join(
            b'\xff' * 300 if 300 <= row < 350 else line for row, line in enumerate(rows)))
        for budget, heights in ((105_300, [580, 420]), (105_299, [521, 479])):
            with self.subTest(budget=budget), mock.patch.object(pictures, 'SPREAD_BUDGET', budget), \
                    mock.patch.object(pictures, 'spreads', wraps=pictures.spreads) as read:
                made = page_pictures(pictures.pdf_of(formats.PNG, encoded(partial, 'PNG')))
                self.assertEqual([item[1][1] for item in made], heights)
                self.assertEqual(sum(len(call.args[1]) for call in read.call_args_list),
                                 351 if budget == 105_300 else 0)

    def test_every_picture_within_max_pixels_keeps_the_exact_rule_alone_whatever_its_width(self):
        # the budget's measure (repair round 6, the re-attack's R46G-PHONE-1, the lead's D1115): round 5 counted it in
        # rows, 50,000 - a picture's 1,000 pixels wide within MAX_PIXELS - so a narrower one with more rows to read (a
        # 750-wide phone screenshot past 50,000 rows, round 4's n5) took round 2's cut, through its lines of text. It is
        # now counted in pixels, its rows read times its width, and is MAX_PIXELS: a picture has fewer rows a page can
        # end at than rows, so every picture within MAX_PIXELS reads fewer pixels than the budget alone and keeps the
        # exact rule, whatever its width or figures - phones 720 and 750 wide, 354 wide at 200 pages, 177 wide at 100 x
        # 400 dpi - and a later frame of the same file reads only what the first left
        self.assertEqual(pictures.SPREAD_BUDGET, pictures.MAX_PIXELS)
        rng = random.Random(1115)
        rows = [rng.randrange(1, 10 ** 9) for _ in range(300_000)]  # no row of one grey, each its own
        for size, aspect in (((1000, 50_000), 1.0), ((750, 66_666), 1.0), ((720, 69_444), 1.0), ((354, 141_242), 1.0),
                             ((177, 282_485), 4.0), ((1000, 50_000), 98 / 204), ((500, 100_000), 4.0)):
            width, height = size
            across = width * aspect
            least, most = math.ceil(across), max(1, int(2 * across))
            read = []
            spreads, one_grey = given_rows(rows[:height], read)
            with self.subTest(size=size, aspect=aspect), \
                    mock.patch.object(pictures, 'spreads', side_effect=spreads), \
                    mock.patch.object(pictures, 'one_grey', side_effect=one_grey), \
                    mock.patch.object(pictures, '_fewest_cuts', wraps=pictures._fewest_cuts) as fell:
                budget = pictures._Record()
                heights = [piece.size[1] for piece, _ in pictures.pieces(Image.new('L', size), 0, aspect, 0, budget)]
                self.assertEqual(sum(heights), height)
                self.assertTrue(all(least <= each <= most for each in heights), heights)
                candidates = ends_counted(height, least, most, pictures.MAX_PAGES)
                self.assertLessEqual(width * height, pictures.MAX_PIXELS)
                self.assertEqual((len(read), len(set(read)), fell.call_count), (candidates, candidates, 0))
                self.assertEqual(pictures.SPREAD_BUDGET - budget.left, candidates * width)  # the pixels read
                self.assertGreater(candidates, 50_000 if width < 1000 else 40_000)  # the control: past round 5's rows
                # a second such frame of the same file: what the first left is not enough, so round 2 cuts it, unread
                read.clear()
                again = [piece.size[1] for piece, _ in pictures.pieces(Image.new('L', size), 0, aspect, 0, budget)]
                self.assertEqual((len(read), fell.call_count), (0, 1))
                self.assertEqual(again, round_2_heights([0] * height, across, most))  # a blank picture's
    def test_a_page_within_max_side_keeps_its_own_pixels_and_mode_as_round_4_drew_it(self):
        # repair round 6 (the re-attack's R46G-SCALE-1 and R46G-SCALE-2, the lead's D1115): round 5 drew every page of a
        # cut picture whose most rows passed MAX_SIDE at one pixel scale, a page of its most rows', so pages within
        # MAX_SIDE lost pixels and their mode - a fine-mode fax, 1,728 x 6,400 at 204 x 196 dpi (its most rows 3,320),
        # made two grey JPEGs 1,718 pixels wide, 14 times round 4's bytes - and every page of a colour scan paid a
        # resize. That one scale is gone: every page is scaled as round 4 scaled it, so one within MAX_SIDE keeps its
        # own pixels and mode - two-tone 1-bit Flate, every pixel as sent - and is never resized
        fax = fax_page(6400)
        self.assertEqual(pictures._measured(*fax.size, 196 / 204)[1], 3320)  # the control: its most rows pass MAX_SIDE
        with mock.patch.object(Image.Image, 'resize', side_effect=AssertionError('a page was resized')):
            made = page_pictures(pictures.pdf_of(formats.TIFF, encoded(fax, 'TIFF', compression='group4',
                                                                        dpi=(204, 196))))
        self.assertEqual([item[2:4] for item in made], [('/DeviceGray', '/FlateDecode')] * 2)
        self.assertEqual({item[1][0] for item in made}, {1728})
        self.assertTrue(all(item[1][1] <= pictures.MAX_SIDE for item in made), [item[1] for item in made])
        rebuilt, top = Image.new('1', fax.size, 0), 0
        for _, (_, height), _, _, picture in made:
            rebuilt.paste(picture, (0, top))
            top += height
        self.assertEqual((top, rebuilt.tobytes()), (6400, fax.tobytes()))  # every row once, in order, every pixel
        # colour: 1,700 x 6,560, every row inked but rows 3,270-3,290 - two pages of 1,700 x 3,280, never resized (round
        # 5 drew them 1,650 x 3,184)
        white = b'\xfa\xfa\xf5'
        rows = [white * 1700 if 3270 <= row <= 3290 else bytes((row % 200, 30, 60)) * 10 + white * 1690
                for row in range(6560)]
        colour = Image.frombytes('RGB', (1700, 6560), b''.join(rows))
        with mock.patch.object(Image.Image, 'resize', side_effect=AssertionError('a page was resized')):
            made = page_pictures(pictures.pdf_of(formats.PNG, encoded(colour, 'PNG')))
        self.assertEqual([item[1:4] for item in made], [((1700, 3280), '/DeviceRGB', '/DCTDecode')] * 2)
        for (_, _, _, _, picture), top in zip(made, (0, 3280)):
            original = colour.crop((0, top, 1700, top + 3280))
            self.assertLess(ImageStat.Stat(ImageChops.difference(picture, original)).mean[0], 3)

    def test_a_picture_whose_exact_pages_pass_the_pdf_limit_is_refused_as_too_large(self):
        # the lead's D1126 (the owner's D1116 and D1117): repair round 6's byte fallback - the whole file built again by
        # round 2's cut where its exact pages passed MAX_PDF_BYTES - is removed. A file is built once, each frame by the
        # exact rule within its file's budget, and refused (too_large) once its pages' pictures pass the limit, before
        # any more is encoded, in c716db43's words; round 2's cut is never tried for it. A known limit (the re-attack's
        # R46F-WORDS-1): the exact cut's more, shorter pages, each scaled down less by MAX_SIDE, can pass the limit
        # where round 2's fewest did not. In small, with MAX_SIDE 150: 200 x 1,050 of text set solid, its rows of one
        # grey 209, 419, 629 and 839 alone - the exact rule's five pages of 210 rows drawn 143 x 150, round 2's three
        # about 86 x 150, its PDF within each limit below
        solid = solid_text()
        data = encoded(solid, 'PNG')
        values = pictures.spreads(solid)
        self.assertEqual([row for row, value in enumerate(values) if value == 0], [209, 419, 629, 839])
        with mock.patch.object(pictures, 'MAX_SIDE', 150):
            exact = made_pages(solid, [210] * 5, 200, 400)
            second = made_pages(solid, round_2_heights(values, 200, 400), 200, 400)
        exact_pdf = pictures.pdf(exact)
        self.assertEqual(([page.width for page in exact], [page.height for page in exact]), ([143] * 5, [150] * 5))
        self.assertEqual(len(second), 3)
        self.assertLess(len(pictures.pdf(second)), pictures_size(exact[:3]))  # the control: round 2's within each limit
        # each limit: the PDF made, or the refusal, and the pages encoded
        for cap, want, encodes in ((len(exact_pdf), exact_pdf, 5),  # within the limit: the exact cut's PDF
                                   (pictures_size(exact[:3]), pictures.TOO_LARGE, 4)):  # past it at its fourth page
            with self.subTest(cap=cap), mock.patch.object(pictures, 'MAX_SIDE', 150), \
                    mock.patch.object(pictures, 'MAX_PDF_BYTES', cap), \
                    mock.patch.object(pictures, 'encode', wraps=pictures.encode) as encoding, \
                    mock.patch.object(pictures, '_fewest_cuts', wraps=pictures._fewest_cuts) as fell:
                if isinstance(want, bytes):
                    self.assertEqual(pictures.pdf_of(formats.PNG, data), want)
                else:
                    with self.assertRaises(pictures.PictureRefused) as caught:
                        pictures.pdf_of(formats.PNG, data)
                    self.assertEqual((caught.exception.code, str(caught.exception)),
                                     (want, 'pages larger than a request can carry'))
                self.assertEqual((encoding.call_count, fell.call_count), (encodes, 0))

    def test_once_a_photo_forces_the_worst_up_the_cut_keeps_a_line_whole_at_the_same_worst(self):
        # the re-attack's R46E-CROSS-1 (the lead's D1106): once a photo forced the least worst cut up, round 3 chose
        # each cut, top to bottom, at its most even row, and could paint itself into a line of text a cutting at the
        # same worst kept whole. 100 x 760: a photo across rows 90-299 (each row 40 dark pixels of 100, but row 159 10
        # and row 164 11), a line of text across rows 355-362 (2 a row), a photo across rows 540-759 (45 a row) - every
        # cutting cuts that last photo, so every cutting's worst is its rows', and four pages are the fewest. Round 3
        # took the first photo's most even row (159: a cut at 160), which leaves only a cut at 360 for the next page -
        # through the line, rows 355-359 above it and 360-362 below. Of the cuttings at that worst into four pages, the
        # least sum of the page ends' spreads cuts at 165 (row 164 a little less even than 159) and at 365, below the
        # line, whole
        rows = [bytes(10 if row == 159 else 11 if row == 164 else 40 if 90 <= row < 300 else 2 if 355 <= row <= 362
                      else 45 if row >= 540 else 0) for row in range(760)]
        page = Image.frombytes('L', (100, 760), b''.join(dark + b'\xff' * (100 - len(dark)) for dark in rows))
        spread = {dark: 255 * 255 * dark * (100 - dark) for dark in (2, 10, 11, 40, 45)}  # k dark pixels of 100
        made = page_pictures(pictures.pdf_of(formats.PNG, encoded(page, 'PNG')))
        heights = [item[1][1] for item in made]
        self.assertEqual(heights, [165, 200, 200, 195])
        ends = [165, 365, 565]
        self.assertEqual(pictures.spreads(page, [end - 1 for end in ends]), [spread[11], 0, spread[45]])
        self.assertFalse(any(355 < end <= 362 for end in ends))  # no cut through the line
        # the control: four pages are the fewest, and every cutting into four whose first cut is the most even, at 160,
        # cuts through the line - a page of at most 200 rows from 160 ends by 360, and the last page holds at most 200
        self.assertEqual(-(-760 // 200), 4)
        self.assertLess(spread[10], spread[11])  # row 159 the most even of the first photo: round 3's first cut, 160
        self.assertEqual([second for second in range(260, 361) if second + 200 >= 760 - 200], [360])
        self.assertLess(spread[11] + 0, spread[10] + spread[2])  # the least sum: 165 and 365 beat 160 and 360

    def test_the_cuts_are_aimed_so_no_page_is_a_sliver_or_wider_than_it_is_tall(self):
        # just over three times as tall as wide: two pages, the cut at the gap between lines nearest its aim (half the
        # picture), so each page is within a line's pitch of half
        shot = long_screenshot(height=3511)
        heights = [item[1][1] for item in page_pictures(pictures.pdf_of(formats.PNG, encoded(shot, 'PNG')))]
        self.assert_cut(heights, 1170, 3511)
        self.assertTrue(all(abs(height - 3511 / 2) <= 48 for height in heights), heights)
        bounds = page_bounds(heights)
        for first, last in inked_rows(shot):
            self.assertTrue(any(start <= first and last <= end for start, end in bounds), (first, last))
        # 300 x 1201 was cut 600, 600 and one row - a sliver the page check called wider than it is tall; now three
        # pages, each at its aim (every row as even), none of which it calls sideways
        pdf = pictures.pdf_of(formats.PNG, encoded(Image.new('1', (300, 1201), 1), 'PNG'))
        made = page_pictures(pdf)
        self.assertEqual([item[1] for item in made], [(300, 400), (300, 401), (300, 400)])
        self.assertTrue(all(box[1] > box[0] for box, *_ in made), [item[0] for item in made])
        check = pagecheck.record(pagecheck.facts(pdf), hashlib.sha256(pdf).hexdigest())
        self.assertTrue(check['ok'], check)
        self.assertEqual({item['kind']: item['pages'] for item in check['warnings']}.get('picture'), [1, 2, 3])
        self.assertNotIn('sideways', {item['kind'] for item in check['warnings']})

    def test_the_cut_pages_count_toward_the_page_limit_before_any_is_made(self):
        # refused when even the fewest pages would pass the limit - before any row's spread is read or any page made
        # (either would refuse the picture as unreadable here)
        tall = encoded(Image.new('1', (100, 1500), 1), 'PNG')  # eight pages of at most 200 rows
        with mock.patch.object(pictures, 'MAX_PAGES', 7), \
                mock.patch.object(pictures, 'spreads', side_effect=AssertionError('a row was read')), \
                mock.patch.object(pictures, 'one_grey', side_effect=AssertionError('a row was tested')), \
                mock.patch.object(pictures, 'encode', side_effect=AssertionError('a page was made')), \
                self.assertRaises(pictures.PictureRefused) as caught:
            pictures.pdf_of(formats.PNG, tall)
        self.assertEqual(caught.exception.code, pictures.TOO_MANY_PAGES)
        with mock.patch.object(pictures, 'MAX_PAGES', 8):  # every row even: each cut at its aim, an eighth apart
            self.assertEqual([item[1][1] for item in page_pictures(pictures.pdf_of(formats.PNG, tall))],
                             [188, 187, 188, 187, 188, 187, 188, 187])
        scan = multipage_tiff([Image.new('L', (100, 100), 255), Image.new('L', (100, 500), 255)])  # 1 + 3 pages
        with mock.patch.object(pictures, 'MAX_PAGES', 3), self.assertRaises(pictures.PictureRefused) as caught:
            pictures.pdf_of(formats.TIFF, scan)
        self.assertEqual(caught.exception.code, pictures.TOO_MANY_PAGES)
        with mock.patch.object(pictures, 'MAX_PAGES', 4):
            self.assertEqual([item[1] for item in page_pictures(pictures.pdf_of(formats.TIFF, scan))],
                             [(100, 100), (100, 167), (100, 166), (100, 167)])

    def test_a_scans_frames_are_read_ahead_so_no_frames_extra_pages_take_the_pages_a_later_frame_needs(self):
        # the re-attack's R46E-BUDGET-1 (the lead's D1106): round 3 cut each TIFF frame within the pages MAX_PAGES left
        # after the pages before it alone, so one frame's extra pages for evenness spent the pages later frames needed -
        # a 195-page scan whose first page is a long screenshot (six pages at the fewest, seven at its least worst) was
        # refused too_many_pages where round 2 made its 200. Now, before any frame is cut, each frame's fewest pages are
        # read from its size, figures and turn alone (_ahead: no pixel decoded), and a frame is cut within the pages
        # MAX_PAGES leaves after those made and the fewest the frames read after it need. 100 x 400 with a line across
        # rows 190-209 takes three pages where it may (every line whole) and two, through the line, where two are left
        tall = Image.new('1', (100, 400), 1)
        ImageDraw.Draw(tall).rectangle((5, 190, 94, 209), fill=0)
        scan = multipage_tiff([tall] + [Image.new('1', (100, 100), 1) for _ in range(3)], compression='group4')
        for limit, heights in ((5, [200, 200, 100, 100, 100]), (6, [133, 134, 133, 100, 100, 100])):
            with self.subTest(MAX_PAGES=limit), mock.patch.object(pictures, 'MAX_PAGES', limit):
                made = page_pictures(pictures.pdf_of(formats.TIFF, scan))
                self.assertEqual([item[1] for item in made], [(100, height) for height in heights])
        loads, real = [], TiffImagePlugin.TiffImageFile.load

        def spy(image):
            loads.append(image.tell())
            return real(image)
        with mock.patch.object(TiffImagePlugin.TiffImageFile, 'load', spy):
            self.assertEqual(pictures._ahead(Image, scan), [2, 1, 1, 1])  # the frames' fewest pages, none decoded
            self.assertEqual(loads, [])
            # where the frames' fewest pages together pass MAX_PAGES: TOO_MANY_PAGES before any frame is decoded or cut
            with mock.patch.object(pictures, 'MAX_PAGES', 4), \
                    mock.patch.object(pictures, 'encode', side_effect=AssertionError('a page was made')), \
                    self.assertRaises(pictures.PictureRefused) as caught:
                pictures.pdf_of(formats.TIFF, scan)
        self.assertEqual((caught.exception.code, loads), (pictures.TOO_MANY_PAGES, []))
        # each frame counted in its true shape, upright: stored on its side (Orientation 6), 1300 x 300 is 300 x 1300,
        # three pages; 100 x 1300 dots at 100 x 400 an inch is 400 rows across, two pages, and seven at square figures
        sideways = multipage_tiff([Image.new('L', (1300, 300), 255), Image.new('L', (100, 100), 255)], [6, None])
        self.assertEqual(pictures._ahead(Image, sideways), [3, 1])
        figures = tiff_frames([(Image.new('L', (100, 1300), 255), {'dpi': (100, 400)}),
                               (Image.new('L', (100, 1300), 255), {'dpi': (300, 300)})])
        self.assertEqual(pictures._ahead(Image, figures), [2, 7])
        self.assertEqual([len(made) for made in (page_pictures(pictures.pdf_of(formats.TIFF, sideways)),
                                                 page_pictures(pictures.pdf_of(formats.TIFF, figures)))], [4, 9])

    def test_a_frame_the_read_ahead_stops_at_is_refused_in_its_turn_as_round_2_refused_it(self):
        # the read ahead refuses nothing: it stops at the first frame _pages would refuse unread - too many pixels, too
        # many in all, too wide - and _pages meets that frame in its turn, with round 2's refusal at round 2's frame,
        # the frames before it decoded and cut as before, whatever pages the frames after it would need
        tall = Image.new('1', (100, 400), 1)
        small = Image.new('L', (100, 100), 255)
        loads, real = [], TiffImagePlugin.TiffImageFile.load

        def spy(image):
            loads.append(image.tell())
            return real(image)
        cases = (('a panorama', [tall, Image.new('1', (400, 100), 1), tall, tall, tall], {}, pictures.TOO_WIDE, [2],
                  [0, 1]),
                 ('too many pixels', [small, small, Image.new('L', (300, 300), 255), tall],
                  {'MAX_PIXELS': 50_000}, pictures.TOO_MANY_PIXELS, [1, 1], [0, 1]),
                 ('too many in all', [small, small, small, tall], {'MAX_TOTAL_PIXELS': 25_000}, pictures.TOO_LARGE,
                  [1, 1], [0, 1]))
        for name, frames, ceilings, code, ahead, decoded in cases:
            scan = multipage_tiff(frames)
            with self.subTest(name), mock.patch.multiple(pictures, MAX_PAGES=3, **ceilings), \
                    mock.patch.object(TiffImagePlugin.TiffImageFile, 'load', spy):
                self.assertEqual(pictures._ahead(Image, scan), ahead)
                loads.clear()
                with self.assertRaises(pictures.PictureRefused) as caught:
                    pictures.pdf_of(formats.TIFF, scan)
                self.assertEqual((caught.exception.code, sorted(set(loads))), (code, decoded))

    def test_the_read_ahead_stops_at_a_frame_whose_colour_mode_flattened_refuses(self):
        # repair round 5 (the re-attack's R46F-WORDS-2, the lead's D1110): the read-ahead counted the frames past one
        # whose colour mode - read from its header, no pixel decoded - flattened refuses (a float 'F'), so a scan whose
        # frames' fewest pages passed MAX_PAGES only with the frames after it was refused too_many_pages, no frame
        # decoded, where round 2 decoded the frames before it and refused it unreadable there. The read-ahead now stops
        # at such a frame (_flattens, the check flattened makes first): round 2's refusal at round 2's frame. Here a
        # 100 x 1000 frame (five pages at the fewest), the float frame, and 100 x 600 (three more): eight pass six
        scan = encoded(Image.new('L', (100, 1000), 255), 'TIFF', save_all=True,
                       append_images=[Image.new('F', (20, 20), 0.5), Image.new('L', (100, 600), 255)])
        loads, real = [], TiffImagePlugin.TiffImageFile.load

        def spy(image):
            loads.append(image.tell())
            return real(image)
        with mock.patch.object(pictures, 'MAX_PAGES', 6), mock.patch.object(TiffImagePlugin.TiffImageFile, 'load', spy):
            self.assertEqual(pictures._ahead(Image, scan), [5])  # it stops at the float frame, none decoded
            self.assertEqual(loads, [])
            with self.assertRaises(pictures.PictureRefused) as caught:
                pictures.pdf_of(formats.TIFF, scan)
        self.assertEqual((caught.exception.code, sorted(set(loads))), (pictures.UNREADABLE, [0, 1]))
        # one check: for each colour mode a page can have, _flattens says whether flattened refuses a page of it by its
        # mode - all but one it takes are made into a PDF picture; 'La' (grey with premultiplied alpha, a TIFF's
        # associated alpha) it takes, and Pillow cannot convert: refused once its pixels are read
        for mode in ('1', 'L', 'P', 'RGB', 'RGBA', 'RGBX', 'CMYK', 'YCbCr', 'LAB', 'HSV', 'LA', 'La', 'PA', 'RGBa', 'I',
                     'I;16', 'I;16B', 'I;16L', 'F'):
            page = Image.new(mode, (2, 2))
            try:
                pictures.flattened(Image, page)
                verdict = 'takes'
            except pictures.PictureRefused:
                verdict = 'refuses'
            except ValueError:
                verdict = 'fails once read'
            with self.subTest(mode=mode):
                self.assertEqual(pictures._flattens(mode, page.info), verdict != 'refuses')
                self.assertEqual(verdict, 'refuses' if mode == 'F' else 'fails once read' if mode == 'La' else 'takes')
        # the limit that remains: a frame that fails only once its pixels are read - a 32-bit grey whose values pass 16
        # bits, an 'La' frame - is counted by the read-ahead, as a frame cut short in its data is
        self.assertTrue(pictures._flattens('I', {}))
        with self.assertRaises(pictures.PictureRefused) as caught:
            pictures.flattened(Image, Image.new('I', (2, 2), 70_000))
        self.assertEqual(caught.exception.code, pictures.UNREADABLE)

    def test_three_times_longer_is_one_page_and_a_panorama_is_refused_with_a_plain_sentence(self):
        for size, pages in (((100, 300), [(100, 300)]), ((100, 301), [(100, 151), (100, 150)]),
                            ((300, 100), [(300, 100)])):
            with self.subTest(size=size):
                made = page_pictures(pictures.pdf_of(formats.PNG, encoded(Image.new('1', size, 1), 'PNG')))
                self.assertEqual([item[1] for item in made], pages)
        for size in ((301, 100), (3100, 1000)):
            with self.subTest(size=size), self.assertRaises(pictures.PictureRefused) as caught:
                pictures.pdf_of(formats.PNG, encoded(Image.new('L', size, 255), 'PNG'))
            self.assertEqual(caught.exception.code, pictures.TOO_WIDE)
        self.assertIn(pictures.TOO_WIDE, pictures.REFUSALS)
        self.assertEqual(fable_document.PICTURE_REFUSED_TEXT[pictures.TOO_WIDE],
                         'This photo or scan is too wide to read as a page. Upload it as a PDF, or as photos of one '
                         'page each.')

    def test_the_documents_say_the_cut_rule_and_no_more(self):
        # the lead's D1104 and D1106: API.md, ARCHITECTURE.md and pictures' docstring say the rule - pages never wider
        # than tall and at most twice as tall, no more than the pages left with the fewest a TIFF's later pages need
        # (R46E-BUDGET-1), the least even cut as even as any cutting allows, then the fewest pages, then the least sum
        # of the cuts' spreads (R46E-CROSS-1) - and say a page ends at a row of one grey only where some such cutting
        # allows it, never that every cut falls between lines; that a strip under 1.5 rows across may take pages of one
        # row, wider than tall over a row across and more than twice as tall as wide under half a row across
        # (R46E-WORDS-1); that a row of little ink can be more even than a photo's row, so a cut can still cross a line
        # (a known limit, R46E-CROSS-1). Repair round 5 (the lead's D1110): that a file's spreads are read within a
        # budget and a frame past it is cut by round 2's rule (R46F-TIME-1), a frame past it cut through a line a known
        # limit (n5); and that the read-ahead stops at a colour mode flattened refuses, a frame that fails only once
        # decoded still counted (R46F-WORDS-2). Repair round 6 (the lead's D1115): that the budget counts pixels, the
        # rows read times their width, and is MAX_PIXELS, so every picture within it keeps the exact rule alone
        # (R46G-PHONE-1); that a picture with no row of one grey takes a time that grows with its pixels read, up to
        # MAX_PIXELS, its measured bound stated (R46F-TIME-2, R46G-WORDS-1); that a page within MAX_SIDE keeps its
        # pixels and its mode, and the page check reads pixels that are not square lower across by their aspect
        # (R46G-SCALE-1, R46G-WORDS-2). The lead's D1126: repair round 6's byte fallback removed, that a PDF past
        # MAX_PDF_BYTES is refused once it passes it, in its one build, and a dense, wide picture round 2 converted can
        # so be refused (a known limit, R46F-WORDS-1); the known limits R46H-PIXELS-1 (a two-tone cut page drawn
        # scaled and grey) and R46H-COST-3 (a very narrow, very tall strip's time); and the phone figure corrected
        # (R46H-WORDS-1). Round 2's words, round 3's strip words, its rule's "keeps both", round 4's byte growth, round
        # 5's one pixel scale, 50,000 rows and half a second, and round 6's second build and its time are gone
        root = Path(settings.BASE_DIR)
        said = {'API.md': (root / 'API.md').read_text(encoding='utf-8'),
                'ARCHITECTURE.md': (root / 'ARCHITECTURE.md').read_text(encoding='utf-8'),
                'pictures.py': pictures.__doc__}
        said = {name: ' '.join(text.split()) for name, text in said.items()}
        for name, phrases in (
                ('API.md', ('cut, top to bottom, into pages at least as tall as wide and at most twice as tall',
                            "with the pages before and the fewest a TIFF's later pages need",
                            'one whose least even cut is as even as any allows', 'then the fewest pages that allows',
                            "then, where that cut spreads any, the least sum of the cuts' spreads",
                            'each cut at the most even row that keeps all three',
                            'wherever some such cutting ends every page but the last at a row of one grey, every page '
                            'but the last ends at one', 'nearest its aim on a tie',
                            "R46E-CROSS-1: a row of little ink - a line's ascender tips or descender tails - can be "
                            "more even than a photo's row",
                            'where keeping every line whole takes a more uneven worst, more pages or a greater sum',
                            'but a strip under 1.5 rows across, which may take pages of one row: over a row across '
                            'wider than tall, under half a row across more than twice as tall as wide',
                            "its rows' spreads read within a budget of 50 million pixels a file (the rows read times "
                            "their width), a page past it cut by round 2's rule, none read",
                            'every picture within 50 million pixels keeps the rule above alone, however narrow',
                            "known limits: a scan's page past the budget can be cut through a line as round 2 cut it",
                            'takes longer than round 2, more the more of its pixels are read',
                            'up to about 2 s more for a phone screenshot on a gradient at the narrowest widths '
                            '(R46H-WORDS-1', 'at most 2.4 s measured, for a picture built to read slowest - a known '
                            'limit, R46H-COST-3: a very narrow, very tall strip',
                            "each at the picture's own pixels and mode (a page longer than 3,300 pixels scaled down to "
                            'it, any other kept as it is, a two-tone one two-tone',
                            'a page whose pixels are not square is read by the page check lower across than down by '
                            "its pixel's aspect where each is wider than tall",
                            'a known limit, R46H-PIXELS-1: a cut page holds up to twice its width in rows, so on a '
                            'two-tone picture a cut page can pass 3,300 pixels and be drawn scaled and grey',
                            "each TIFF page's size and colour mode read ahead",
                            'or a PDF too large to send (a known limit, R46F-WORDS-1',
                            'so a dense, wide picture round 2 converted, drawing such pages smaller, is refused as too '
                            'large')),
                ('ARCHITECTURE.md', ('into pages at least as tall as wide (but a strip under 1.5 rows across, which '
                                     'may take pages of one row: over a row across wider than tall, under half a row '
                                     "across more than `CUT_RATIO` times as tall as wide - the re-attack's "
                                     'R46E-WORDS-1) and at most `CUT_RATIO` (2) times as tall',
                                     "and the fewest a TIFF's later frames need (`_ahead`",
                                     'one whose least even cut is as even as any allows',
                                     'then the fewest pages that allows',
                                     "then, where that cut spreads any, the least sum of the cuts' spreads",
                                     'nearest its aim on a tie',
                                     "KNOWN LIMIT (R46E-CROSS-1): a row of little ink, a line's ascender tips or "
                                     "descender tails, can be more even than a photo's row",
                                     "budget, `SPREAD_BUDGET` (`MAX_PIXELS`) pixels whose spread is read, each "
                                     "frame's rows read times its width",
                                     "is cut by round 2's rule, none read",
                                     'picture within `MAX_PIXELS` keeps the exact rule alone, however narrow',
                                     "KNOWN LIMITS: a scan's frame past the budget can be cut through a line as round "
                                     '2 cut it',
                                     'takes longer than round 2 by a time that grows with its pixels read, up to '
                                     '`MAX_PIXELS`',
                                     'up to about 2 s for a phone screenshot on a gradient across at the narrowest '
                                     'widths, at most 2.4 s for a picture built to read slowest',
                                     "KNOWN LIMIT, the re-attack's R46H-COST-3: a very narrow, very tall strip",
                                     'a smaller page kept at its pixels and mode, a two-tone one two-tone',
                                     'is read by the page check lower across than down by its pixel\'s aspect where '
                                     'each is wider than tall',
                                     "KNOWN LIMIT (the re-attack's R46H-PIXELS-1): a cut page holds up to `CUT_RATIO` "
                                     'times its true width in rows, so on a two-tone picture an exact-cut page can '
                                     'pass `MAX_SIDE` and be drawn scaled and grey',
                                     'or for a colour mode `flattened` refuses, read from its header',
                                     "a PDF that would pass `MAX_PDF_BYTES` is refused as too large once its pages' "
                                     'pictures pass it, before any more is encoded',
                                     "KNOWN LIMIT (the re-attack's R46F-WORDS-1, the lead's D1126)",
                                     'is refused as too large where round 2 drew such pages smaller and converted it')),
                ('pictures.py', ('never wider than tall - and at most CUT_RATIO times as tall',
                                 "and the fewest a TIFF's later frames need",
                                 "A strip under 1.5 rows across may take pages of one row (the re-attack's "
                                 'R46E-WORDS-1): over one row across, where its rows are odd in number and no such '
                                 'cutting fits, they are wider than tall, and under half a row across more than '
                                 'CUT_RATIO times as tall as wide',
                                 'one whose least even cut is as even as any allows',
                                 'then the fewest pages that allows',
                                 "then, where that least even cut spreads any, the least sum of the cuts' spreads",
                                 'each cut at the most even row that keeps all three',
                                 'wherever some such cutting ends every page but the last at a row of one grey, every '
                                 'page but the last ends at one',
                                 "KNOWN LIMIT (the re-attack's R46E-CROSS-1, the lead's D1106): a row's spread stands "
                                 "in for a gap between lines, and a row of little ink - a line's ascender tips or "
                                 "descender tails - can be more even than a photo's row",
                                 'a more uneven worst, more pages or a greater sum',
                                 "and only within its file's budget, SPREAD_BUDGET pixels whose spread is read, each "
                                 "frame's rows read times its width, spent frame by frame",
                                 "A frame whose pixels to read would pass what its file has left is cut by round 2's "
                                 'rule instead, none of them read',
                                 'a picture has fewer rows a page can end at than it has rows, so every picture '
                                 'within MAX_PIXELS alone keeps the exact rule, however narrow',
                                 'Every frame takes the one-grey test first, not counted',
                                 "KNOWN LIMIT (n5, recorded in the lead's D1110): a frame past the budget is cut as "
                                 'round 2 cut it',
                                 "a scan's frames after those that spent its budget; no picture alone",
                                 "KNOWN LIMIT (the re-attack's R46F-TIME-2, accepted by the lead's D1110; its bound "
                                 "measured by repair round 6, the re-attack's R46G-WORDS-1",
                                 'so it takes longer than round 2 by a time that grows with the pixels read, up to '
                                 'MAX_PIXELS',
                                 'up to about 2 s more for a phone screenshot on a gradient across at the '
                                 'narrowest widths',
                                 'and at most 2.4 s measured, for a picture built to read slowest',
                                 'a smaller page keeps its pixels and its mode, a two-tone page two-tone',
                                 'so the page check reads a page whose pixels are not square lower across than down by '
                                 "its pixel's aspect where each is wider than tall",
                                 'or for a colour mode flattened refuses, read from its header',
                                 'KNOWN LIMIT: a frame that fails only once its pixels are decoded',
                                 'A PDF that would pass docx_package.MAX_PDF_BYTES, the most a request can carry, is '
                                 'refused once it passes it, before any more is encoded',
                                 "KNOWN LIMIT (the re-attack's R46F-WORDS-1, the lead's D1126)",
                                 'so a dense, wide picture whose exact pages pass MAX_PDF_BYTES is refused (TOO_LARGE) '
                                 'where round 2 drew such pages smaller and converted it',
                                 "KNOWN LIMIT (the re-attack's R46H-PIXELS-1, the lead's D1126; as at c716db43)",
                                 'so on a two-tone picture an exact-cut page can pass MAX_SIDE and be drawn scaled and '
                                 'grey',
                                 "KNOWN LIMIT (the re-attack's R46H-COST-3, the lead's D1126): the picture built to "
                                 'read slowest is a very narrow, very tall strip',
                                 'and takes about 2.9 s through the bounded child where round 2 takes 0.54 s',
                                 'SPREAD_BUDGET, MAX_PIXELS pixels a file whose spread is read, its rows read times '
                                 'their width'))):
            for phrase in phrases:
                with self.subTest(text=name, phrase=phrase):
                    self.assertIn(phrase, said[name])
            for gone in ('into the fewest pages at most', 'each aimed at the same height', 'every cut in a gap',
                         'KNOWN LIMIT of the fewest pages', 'CUT_SHARE', 'most_even`', 'that keeps both',
                         'whose rows are odd in number, which none fits', 'a strip a few pixels wide aside',
                         'only a strip under 1.5 rows across whose rows are odd in number', '1.86 times',
                         '25.6 and 25.3 MB', 'prove unreadable only when decoded', 'about half a second',
                         'every page of one picture at one pixel scale', '1.003 times',
                         '300 pixels an inch of its drawn',
                         'SPREAD_BUDGET rows', 'pixels wide within MAX_PIXELS has at most 50,000 rows',
                         'a budget of 50,000 rows', 'at least 1,000 pixels wide', '`SPREAD_BUDGET`, 50,000 rows',
                         'is scaled by the one factor', "once its pages' pictures pass the limit;",
                         'about 1.2 s', "built again with round 2's cut", "made again with round 2's cut", '_PastCap',
                         'The second build takes back', "first build's time", "first making's time",
                         "round 2's PDF, byte for byte", "round 2's PDF byte for byte", '_Record.kept'):
                with self.subTest(text=name, gone=gone):
                    self.assertNotIn(gone, said[name])

    def test_a_photos_orientation_is_applied_before_it_is_called_tall_or_wide(self):
        stored = Image.new('L', (1300, 300), 255)  # stored sideways: upright it is 300 wide and 1300 tall
        exif = Image.Exif()
        exif[0x0112] = 6
        made = page_pictures(pictures.pdf_of(formats.JPEG, encoded(stored, 'JPEG', quality=95, exif=exif.tobytes())))
        self.assertEqual({item[1][0] for item in made}, {300})
        self.assertEqual((len(made), sum(item[1][1] for item in made)), (3, 1300))
        with self.assertRaises(pictures.PictureRefused) as caught:  # the same photo with no orientation: a panorama
            pictures.pdf_of(formats.JPEG, encoded(stored, 'JPEG', quality=95))
        self.assertEqual(caught.exception.code, pictures.TOO_WIDE)


class ResolutionTests(SimpleTestCase):
    """The re-attack's R46C-2 (D1099): a picture whose file gives two different dots-an-inch figures across and down -
    a fax's standard mode, 204 x 98 - takes its true shape: its PDF page is width / 204 by height / 98 in shape, its
    pixels drawn into it unchanged (no row invented), so the page reads as it was sent and the page check's lower dpi
    figure is the coarser axis's. Every shape decision reads that shape - too wide, the cut, the page's size; a turn
    upright turns the figures with it; equal, near, missing or implausible figures are square pixels - a picture that is
    not cut byte for byte as repair round 1 made it (the re-attack's R46D-ID-1: a cut one's pages are this release's
    cut). The page check reads the resolution at the size a page is drawn at: a known limit (R46D-CP-2)."""

    def kinds(self, pdf):
        made = pagecheck.record(pagecheck.facts(pdf), hashlib.sha256(pdf).hexdigest())
        self.assertTrue(made['ok'], made)
        return made, {item['kind']: item['pages'] for item in made['warnings']}

    def test_a_standard_mode_fax_is_an_upright_letter_page_warned_low_resolution_never_sideways(self):
        # the lens's probe_fax_tiff.py: 1728 x 1078 at 204 x 98 became an 11.00 x 6.86 inch landscape page, its text at
        # 0.48 of its height, "if it is turned sideways" and no low-resolution warning
        page = fax_page()
        pdf = pictures.pdf_of(formats.TIFF, encoded(page, 'TIFF', compression='group4', dpi=(204, 98)))
        (box, size, space, kind, picture), = page_pictures(pdf)
        self.assertEqual(box, (609.88, 792.0))  # 8.47 x 11.00 inches, upright
        self.assertEqual((size, space, kind), ((1728, 1078), '/DeviceGray', '/FlateDecode'))
        self.assertEqual(picture.tobytes(), page.tobytes())  # every dot as sent: no row invented, none dropped
        made, kinds = self.kinds(pdf)
        self.assertEqual(kinds, {'picture': [1], 'low_resolution': [1]})  # never sideways
        self.assertEqual(made['page'][0]['dpi'], 98.0)  # the page check's lower figure: its 98 lines an inch
        self.assertEqual([item['text'] for item in pagecheck.page_check(made)['warnings']][1],
                         'Page 1 is a low-resolution image. Small print on it may be misread: check numbers and codes '
                         'from it against the page.')

    def test_a_fax_whose_last_page_is_short_is_made_never_refused_as_a_panorama(self):
        # the lens's probe_fax_short.py: its last page, 1728 x 520 dots - 3.3 times wider than tall in dots, 8.47 x
        # 5.31 inches as sent - refused the whole fax as "too wide to read as a page"
        data = tiff_frames([(fax_page(), {'compression': 'group4', 'dpi': (204, 98)}),
                            (fax_page(520), {'compression': 'group4', 'dpi': (204, 98)})])
        made = page_pictures(pictures.pdf_of(formats.TIFF, data))
        self.assertEqual([item[1] for item in made], [(1728, 1078), (1728, 520)])
        self.assertEqual([item[0] for item in made], [(609.88, 792.0), (792.0, 496.12)])
        self.assertAlmostEqual(792.0 / 496.12, (1728 / 204) / (520 / 98), places=3)  # the shape of 8.47 x 5.31 inches

    def test_a_fine_mode_fax_takes_its_shape_and_is_not_low_resolution(self):
        pdf = pictures.pdf_of(formats.TIFF, encoded(fax_page(2156), 'TIFF', compression='group4', dpi=(204, 196)))
        (box, size, *_), = page_pictures(pdf)
        self.assertEqual((box, size), ((609.88, 792.0), (1728, 2156)))  # 8.47 x 11.00 inches; square, 8.82 x 11
        self.assertEqual(self.kinds(pdf)[1], {'picture': [1]})

    def test_a_turned_page_turns_its_figures_with_it(self):
        # a fax stored on its side - 1078 x 1728 dots at 98 x 204 an inch, Orientation 6 - is the upright fax, as a TIFF
        # (its page's own tag) and as a JPEG (EXIF); without the turn its 204-dot axis would lie down the page
        stored = fax_page().transpose(Image.Transpose.ROTATE_90)
        exif = Image.Exif()
        exif[0x0112] = 6
        for fmt, data in ((formats.TIFF, encoded(stored, 'TIFF', compression='group4', dpi=(98, 204),
                                                 tiffinfo={0x0112: 6})),
                          (formats.JPEG, encoded(stored.convert('L'), 'JPEG', quality=95, dpi=(98, 204),
                                                 exif=exif.tobytes()))):
            with self.subTest(fmt=fmt):
                (box, size, *_), = page_pictures(pictures.pdf_of(fmt, data))
                self.assertEqual((box, size), ((609.88, 792.0), (1728, 1078)))
        # a page whose file says 204 x 98 and Orientation 6: upright it is 98 dots an inch across, 204 down - 11.00 x
        # 8.47 inches, a landscape page
        data = encoded(fax_page(), 'TIFF', compression='group4', dpi=(204, 98), tiffinfo={0x0112: 6})
        (box, size, *_), = page_pictures(pictures.pdf_of(formats.TIFF, data))
        self.assertEqual((box, size), ((792.0, 609.88), (1078, 1728)))

    def test_a_png_or_jpeg_density_is_read_as_a_tiffs_resolution(self):
        page = note_picture((1728, 1078)).convert('L')
        boxes = {name: page_pictures(pictures.pdf_of(fmt, encoded(page, name, dpi=(204, 98))))[0][0]
                 for fmt, name in ((formats.TIFF, 'TIFF'), (formats.PNG, 'PNG'), (formats.JPEG, 'JPEG'))}
        self.assertEqual(boxes, {'TIFF': (609.88, 792.0), 'PNG': (609.88, 792.0), 'JPEG': (609.88, 792.0)})

    def test_every_shape_decision_reads_the_true_shape_and_the_pixel_ceilings_stay_on_pixels(self):
        # the cut: 600 x 4000 dots at 100 x 200 an inch is 6 x 20 inches - a cut page holds 1,200 to 2,400 rows (its
        # true width to twice it), so two pages, each at its aim, where its dots alone would make four
        tall = Image.new('L', (600, 4000), 255)
        made = page_pictures(pictures.pdf_of(formats.TIFF, encoded(tall, 'TIFF', dpi=(100, 200))))
        self.assertEqual([(item[0], item[1]) for item in made],
                         [((396.0, 660.0), (600, 2000)), ((396.0, 660.0), (600, 2000))])
        self.assertEqual(len(page_pictures(pictures.pdf_of(formats.TIFF, encoded(tall, 'TIFF')))), 4)
        # too wide: 500 x 300 dots at 100 x 400 an inch is 5 x 0.75 inches, a panorama; its dots alone are one page
        wide = Image.new('L', (500, 300), 255)
        with self.assertRaises(pictures.PictureRefused) as caught:
            pictures.pdf_of(formats.TIFF, encoded(wide, 'TIFF', dpi=(100, 400)))
        self.assertEqual(caught.exception.code, pictures.TOO_WIDE)
        self.assertEqual(len(page_pictures(pictures.pdf_of(formats.TIFF, encoded(wide, 'TIFF')))), 1)
        # MAX_SIDE scales the dots, keeping the shape: a superfine fax, 3456 x 2156 at 408 x 196
        (box, size, *_), = page_pictures(pictures.pdf_of(formats.TIFF, encoded(
            fax_page(2156, 3456), 'TIFF', compression='group4', dpi=(408, 196))))
        self.assertEqual((box, size), ((609.88, 792.0), (3300, 2059)))

    def test_a_tiff_page_whose_unit_is_none_is_square_whatever_the_page_before_it_said(self):
        # Pillow's info['dpi'] keeps an earlier page's figures over a page whose resolution unit is none (1): each page's
        # own tags are read, and figures with no unit are no dots an inch
        data = tiff_frames([(fax_page(), {'compression': 'group4', 'dpi': (204, 98)}),
                            (Image.new('L', (400, 600), 255),
                             {'tiffinfo': {296: 1, 282: TiffImagePlugin.IFDRational(204),
                                           283: TiffImagePlugin.IFDRational(98)}})])
        made = page_pictures(pictures.pdf_of(formats.TIFF, data))
        self.assertEqual([item[0] for item in made], [(609.88, 792.0), (528.0, 792.0)])

    def test_the_figures_count_only_as_two_positive_numbers_more_than_1_percent_and_at_most_4_times_apart(self):
        aspect = pictures.pixel_aspect
        self.assertEqual(aspect((204, 98)), 98 / 204)
        self.assertEqual(aspect([100, 400]), 4.0)  # four times apart: still read
        self.assertEqual(aspect((TiffImagePlugin.IFDRational(204), TiffImagePlugin.IFDRational(196))), 196 / 204)
        for dpi in (None, (), (204,), (204, 98, 1), 'dpi', 204, (300, 300), (300, 302.9), (98, 400), (0, 98),
                    (-204, 98), (204, -98), (float('nan'), 98), (float('inf'), 98), ('204', '98'), (True, 2),
                    (TiffImagePlugin.IFDRational(204, 0), 98)):
            with self.subTest(dpi=dpi):
                self.assertEqual(aspect(dpi), 1.0)

    def test_the_page_check_reads_a_faxs_resolution_at_its_drawn_size_a_known_limit_past_16_8_inches(self):
        # the re-attack's R46D-CP-2 (the lead's D1104), as pictures' docstring and API.md state it: a standard-mode fax
        # page is drawn with its longer side 11 inches, so the page check's lines an inch are its lines over 11 - under
        # 150 up to 1,649 lines (16.83 inches as sent: Letter, A4 and legal are warned), 150 from 1,650 (16.84 inches)
        for lines, low in ((1078, True), (1145, True), (1372, True), (1649, True), (1650, False), (1960, False)):
            with self.subTest(lines=lines):
                pdf = pictures.pdf_of(formats.TIFF, encoded(fax_page(lines), 'TIFF', compression='group4',
                                                            dpi=(204, 98)))
                made, kinds = self.kinds(pdf)
                self.assertEqual(made['page'][0]['dpi'], round(lines / 11, 1))
                self.assertEqual('low_resolution' in kinds, low)
        said = {'pictures.py': ' '.join(pictures.__doc__.split()),
                'API.md': ' '.join((Path(settings.BASE_DIR) / 'API.md').read_text(encoding='utf-8').split())}
        for name, text in said.items():
            for phrase in ('R46D-CP-2', 'resolution at the size it is drawn at',
                           'a standard-mode fax page longer than about 16.8 inches',
                           'not warned low-resolution, where a Letter, A4 or legal page is'):
                with self.subTest(text=name, phrase=phrase):
                    self.assertIn(phrase, text)

    def test_the_byte_identity_with_round_1_is_said_of_a_picture_that_is_not_cut(self):
        # the re-attack's R46D-ID-1 (the lead's D1104): repair rounds 2 and 3 chose a tall picture's cuts anew, so the
        # words claim round 1's bytes only for a picture that is not cut - here, and in pictures' docstring and
        # ARCHITECTURE.md
        said = {'pictures.py': ' '.join(pictures.__doc__.split()),
                'ARCHITECTURE.md': ' '.join((Path(settings.BASE_DIR) / 'ARCHITECTURE.md').read_text(
                    encoding='utf-8').split()),
                'ResolutionTests': ' '.join(ResolutionTests.__doc__.split())}
        for name, phrase in (('pictures.py', 'for a picture that is not cut, every byte as repair round 1 made it'),
                             ('ARCHITECTURE.md', 'a picture that is not cut byte for byte as before'),
                             ('ResolutionTests', 'a picture that is not cut byte for byte as repair round 1 made it')):
            with self.subTest(text=name):
                self.assertIn(phrase, said[name])
                self.assertIn('R46D-ID-1', said[name])
        self.assertNotIn('square pixels, every byte as before', said['pictures.py'])
        self.assertNotIn('figures are square pixels, byte for byte as before', said['ARCHITECTURE.md'])

    def test_square_missing_or_implausible_figures_make_round_1s_bytes(self):
        # repair round 1's module (c528635b, its pinned fixture) never read a resolution: every picture that is not cut
        # whose figures are equal, within 1%, missing, more than 4 times apart or without a unit makes exactly its bytes
        old = round_1_pictures()
        page = note_picture((850, 1100))
        cases = {'a two-tone TIFF at 300 x 300': (formats.TIFF, encoded(page.convert('1'), 'TIFF',
                                                                        compression='group4', dpi=(300, 300))),
                 'a PNG with no resolution': (formats.PNG, encoded(page, 'PNG')),
                 'a grey TIFF at 300 x 302 (within 1%)': (formats.TIFF, encoded(page.convert('L'), 'TIFF',
                                                                                dpi=(300, 302))),
                 'a TIFF at 98 x 400 (over 4 times apart)': (formats.TIFF, encoded(page.convert('L'), 'TIFF',
                                                                                   dpi=(98, 400))),
                 'a TIFF at 204 x 98 with no unit': (formats.TIFF, encoded(page.convert('L'), 'TIFF', tiffinfo={
                     296: 1, 282: TiffImagePlugin.IFDRational(204), 283: TiffImagePlugin.IFDRational(98)})),
                 'a JPEG at 72 x 72': (formats.JPEG, encoded(page, 'JPEG', quality=90, dpi=(72, 72))),
                 'a WebP': (formats.WEBP, encoded(page, 'WEBP', quality=90))}
        for name, (fmt, data) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(pictures.pdf_of(fmt, data), old.pdf_of(fmt, data))
        self.assertEqual(old.MAX_RATIO, pictures.MAX_RATIO)  # the control: the fixture is the module, loaded


class MetadataTests(SimpleTestCase):
    """The security lens's R46-SEC-2: the pictures in the PDF made of an upload are its pixels alone - no comment,
    text chunk, XMP or EXIF of the upload (a scanner's or an app's note, a name, a phone's place) rides into the PDF
    the coder is sent and the round keeps. One test a format; each upload's marks are checked present first."""
    MARK = 'SYNTHETIC-PROBE-METADATA-MARK'
    # a picture stream's segments before its scan: the start, JFIF's APP0, its tables and frame - nothing else
    PIXELS_ONLY = {0xD8, 0xE0, 0xDB, 0xC0, 0xC4, 0xDA}

    def exif(self):
        exif = Image.Exif()
        exif[0x010E] = self.MARK  # ImageDescription
        exif[0x013B] = self.MARK  # Artist
        return exif.tobytes()

    def xmp(self):
        return f'<x:xmpmeta xmlns:x="adobe:ns:meta/"><dc>{self.MARK}</dc></x:xmpmeta>'.encode()

    def assert_pixels_only(self, upload, fmt, marks=1):
        self.assertGreaterEqual(upload.count(self.MARK.encode()), marks)  # the control: the upload carries them
        pdf = pictures.pdf_of(fmt, upload)
        self.assertNotIn(self.MARK.encode(), pdf)
        for page in PdfReader(io.BytesIO(pdf)).pages:
            picture = page['/Resources']['/XObject']['/Im0'].get_object()
            if picture['/Filter'] == '/DCTDecode':
                found = jpeg_segments(picture._data)
                self.assertLessEqual(set(found), self.PIXELS_ONLY, [hex(marker) for marker in found])

    def test_a_jpegs_comment_xmp_and_exif_stay_in_the_original(self):
        upload = encoded(note_picture((300, 400)), 'JPEG', quality=90, comment=self.MARK, exif=self.exif(),
                         xmp=self.xmp())
        self.assertIn(b'\xff\xfe', upload)  # its COM segment
        self.assert_pixels_only(upload, formats.JPEG, marks=4)

    def test_a_pngs_text_chunks_xmp_and_exif_stay_in_the_original(self):
        info = PngImagePlugin.PngInfo()
        for key in ('comment', 'Comment', 'Description', 'Author'):
            info.add_text(key, self.MARK)
        info.add_itxt('XML:com.adobe.xmp', self.xmp().decode())
        info.add_text('Title', self.MARK, zip=True)
        upload = encoded(note_picture((300, 400)), 'PNG', pnginfo=info, exif=self.exif())
        self.assertEqual(Image.open(io.BytesIO(upload)).info.get('Title'), self.MARK)  # the compressed one's control
        self.assert_pixels_only(upload, formats.PNG, marks=7)

    def test_a_tiffs_description_tags_and_xmp_stay_in_the_original(self):
        tags = {270: self.MARK, 315: self.MARK, 305: self.MARK, 700: self.xmp()}
        upload = encoded(note_picture((300, 400)).convert('L'), 'TIFF', tiffinfo=tags)
        self.assert_pixels_only(upload, formats.TIFF, marks=4)

    def test_a_webps_exif_and_xmp_stay_in_the_original(self):
        upload = encoded(note_picture((300, 400)), 'WEBP', quality=90, exif=self.exif(), xmp=self.xmp())
        self.assert_pixels_only(upload, formats.WEBP, marks=3)

    def test_a_heics_exif_and_xmp_stay_in_the_original(self):
        try:
            import pillow_heif
        except ImportError:
            self.skipTest(HEIF_ABSENT)
        pillow_heif.register_heif_opener()
        upload = encoded(note_picture((300, 400)), 'HEIF', quality=90, exif=self.exif(), xmp=self.xmp())
        self.assert_pixels_only(upload, formats.HEIF, marks=3)


class SwitchBackDocTests(SimpleTestCase):
    def test_install_md_says_what_a_switch_back_to_4_5_does_with_a_new_formats_document(self):
        # the re-attack's R46C-SIS-2 and R46C-SIS-3, kept as known limits (the lead's D1099): 4.5's
        # customer.download_content guards only a Word .docx, and its record bundle adds a converted PDF only for one -
        # its Switching back section says so, beside what 4.5 still does with the original
        said = ' '.join((Path(settings.BASE_DIR) / 'ops' / 'INSTALL.md').read_text(encoding='utf-8').split())
        start = said.index('## Switching back (post-success rollback without interruption)')
        section = said[start:said.index('### Switching back to the pipeline before the Fable coding build', start)]
        for phrase in ('**The new upload formats after a switch-back to release 4.5**', 'R46C-SIS-2', 'R46C-SIS-3',
                       'D1099', 'keeps its original after a switch-back to release 4.5',
                       'read, verified, exported and disposed of', 'no in-page view of its converted PDF',
                       'out of the record bundle and the practice export',
                       'as a plain download without 4.6\'s warning - 4.5 guards only a Word `.docx`'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, section)

    def test_install_md_says_a_new_formats_document_cannot_be_coded_again_after_a_switch_back_to_4_5(self):
        # the re-attack's R46D-SIS-1 and R46D-SIS-2, known limits of a switch-back (the lead's D1104): 4.5's
        # document.prepare refuses every media type it never coded - an answers round, a Retry or a Resume of such a
        # document fails in 4.5's own words - and its operator console names an original of a type it does not know
        # encounter-<reference>.bin, under that type
        said = ' '.join((Path(settings.BASE_DIR) / 'ops' / 'INSTALL.md').read_text(encoding='utf-8').split())
        start = said.index('**The new upload formats after a switch-back to release 4.5**')
        paragraph = said[start:said.index('`--phase switch-back --provider-mode', start)]
        for phrase in ('R46D-SIS-1 and R46D-SIS-2', 'D1099 and D1104', 'Nor can 4.5 code such a document again',
                       'answering its questions, Retry or Resume fails the round with 4.5\'s own words, "This kind '
                       'of document cannot be coded."', '4.5 never coded these formats; coding them is 4.6\'s',
                       'serves such an original as `encounter-<reference>.bin`, under its own media type'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, paragraph)


class PinTests(SimpleTestCase):
    def test_pillow_heif_is_pinned_at_1_9_0_which_the_pinned_pillow_satisfies(self):
        # the lead's D1089: pillow-heif 1.1.1 carries CVE-2026-28231 (GHSA-5gjj-6r7v-ph3x, fixed in 1.3.0), which CI's
        # dependency audit refuses; 1.9.0 lists none and requires pillow>=13.0.0, which the tree pins. Nothing else moves
        root = Path(settings.BASE_DIR)
        given = (root / 'requirements.in').read_text(encoding='utf-8').splitlines()
        frozen = (root / 'requirements.txt').read_text(encoding='utf-8').splitlines()
        self.assertIn('pillow-heif==1.9.0', given)
        self.assertIn('pillow-heif==1.9.0', frozen)
        self.assertIn('pillow==13.0.0', frozen)
        self.assertEqual([line for line in given + frozen if line.startswith('pillow-heif==')], ['pillow-heif==1.9.0'] * 2)

    def test_the_one_advisory_the_audits_set_aside_is_in_a_part_of_pillow_nothing_imports(self):
        # D1266: CVE-2026-137940 (GHSA-rr9w-vmjp-9cg9, published 2026-12-22 during release 4.9's own CI run): the integer
        # divide and modulo of ImageMath crash in every Pillow before 13.1.0, which is not released. Both dependency audits
        # set that advisory aside while Pillow is pinned at 13.0.0 and no source reaches ImageMath: a newer pin, another
        # exception or a use of it fails here (the rebuild's audit has one more, pypdf's: the next test)
        top = Path(settings.BASE_DIR).parent
        libraries = [Path(found.origin).parent for found in map(importlib.util.find_spec, ('PIL', 'pillow_heif', 'reportlab')) if found]
        for name, aside in (('scripts/ci/verify-cpt-studio.sh', ['CVE-2026-137940']),
                            ('.github/workflows/test.yml', ['CVE-2026-137940', 'CVE-2026-150312'])):
            audits = [line for line in (top / name).read_text(encoding='utf-8').splitlines() if '-m pip_audit' in line]
            self.assertEqual(len(audits), 1, name)
            self.assertEqual(re.findall(r'--ignore-vuln[ =](\S+)', audits[0]), aside, name)
        for name in ('cpt-studio/requirements.txt', 'rebuild/requirements.txt'):
            pins = [line for line in (top / name).read_text(encoding='utf-8').splitlines() if line.startswith('pillow==')]
            self.assertEqual(pins, ['pillow==13.0.0'], name)
        part = re.compile('ImageMath|_imagingmath')
        reach, read = [], 0
        for folder in (top / 'cpt-studio', top / 'rebuild', *libraries):
            for where, folders, names in os.walk(folder):  # a link to a folder (a worktree's .venv) is not followed
                folders[:] = [name for name in folders if name not in {'.venv', 'node_modules', '__pycache__', '.runtime'}]
                for name in names:
                    if name.endswith('.py'):
                        read += 1
                        path = Path(where) / name
                        if part.search(path.read_text(encoding='utf-8', errors='replace')):
                            reach.append(path)
        self.assertGreater(read, 300)
        self.assertEqual(reach, [Path(__file__).resolve(), libraries[0] / 'ImageMath.py'])

    def test_the_pypdf_advisory_the_rebuilds_audit_sets_aside_meets_a_bounded_child(self):
        # CVE-2026-150312 (GHSA-vxwm-8m4v-3m2w, published 2026-12-22 during release 5.2's own CI run): a crafted PDF makes
        # pypdf before 7.2.0 take much memory. CPT Studio pins a later one. The rebuild stays at 6.21.4, whose reading
        # documents/engine.py was proved on, and reads an uploaded PDF there alone, which documents/worker.py runs after
        # isolate(): the exception goes with that pin, and a wider limit or another reader of PDFs fails here
        top = Path(settings.BASE_DIR).parent
        pins = {name: [line for line in (top / name / 'requirements.txt').read_text(encoding='utf-8').splitlines()
                       if line.startswith('pypdf==')] for name in ('cpt-studio', 'rebuild')}
        self.assertEqual(pins, {'cpt-studio': ['pypdf==7.4.2'], 'rebuild': ['pypdf==6.21.4']})
        documents = top / 'rebuild' / 'documents'
        # whole lines, indentation and all, and where they stand: the two limits are the first thing isolate() does, so
        # one commented out, one under a condition and a return before them all fail here
        sandbox = (documents / 'sandbox.py').read_text(encoding='utf-8').splitlines()
        first = sandbox.index('def isolate(workspace):') + 1
        self.assertEqual(sandbox[first:first + 2],
                         ['    resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024,) * 2)',
                          '    resource.setrlimit(resource.RLIMIT_CPU, (12, 12))'])
        # isolate() is the first thing the child does, under no condition; when it fails the child ends (the line left
        # out prints why), and the one process() of the file comes after it
        worker = (documents / 'worker.py').read_text(encoding='utf-8').splitlines()
        first = worker.index('def main():') + 1
        self.assertEqual(worker[first:first + 4] + worker[first + 5:first + 6],
                         ['    workspace = Path(sys.argv[1]).resolve()', '    try:', '        isolate(workspace)',
                          '    except Exception:', '        return'])
        runs = [number for number, line in enumerate(worker) if 'process(' in line]
        self.assertEqual([worker[number] for number in runs], ['        result = process(workspace, request)'])
        self.assertGreater(runs[0], first + 5)
        # whatever opens a PDF: pypdf's reader and writer, the engine's own two functions, and the engine's process()
        opens = re.compile(r'\b(?:PdfReader|PdfWriter|pdf_inspect|pdf_check)\b|\bengine(?:\.| import\b.*\b)process\b')
        named = []
        for where, folders, names in os.walk(top / 'rebuild'):  # but the tests: the folders tests/ and the test_*.py
            folders[:] = [name for name in folders
                          if name not in {'.venv', 'node_modules', '__pycache__', '.runtime', 'tests'}]
            named += [path.relative_to(top / 'rebuild').as_posix() for path in (Path(where) / name for name in names)
                      if path.suffix == '.py' and not path.name.startswith('test_')
                      and opens.search(path.read_text(encoding='utf-8', errors='replace'))]
        self.assertEqual(sorted(named), [
            'documents/engine.py',  # the one reader of an uploaded PDF
            'documents/pdf_raw.py',  # the engine's scan of the raw bytes: names pdf_inspect in a comment
            'documents/qualification.py',  # an operator's tool: reads the PDFs it made itself
            'documents/tests.py',  # tests
            'documents/worker.py',  # the bounded child: runs the engine's process() after isolate()
            'ops/rebuild_dependency_stage.py'])  # an operator's tool: reads one blank page it wrote itself


class PageCheckTests(SimpleTestCase):
    """The PDF of a photo or scan reaches release 4.5's page check unchanged, as a picture page."""

    def kinds(self, pdf):
        made = pagecheck.record(pagecheck.facts(pdf), hashlib.sha256(pdf).hexdigest())
        self.assertTrue(made['ok'], made)
        return {item['kind']: item['pages'] for item in made['warnings']}

    def test_a_photo_is_a_picture_page_and_a_small_or_wide_one_says_so(self):
        upright = pictures.pdf_of(formats.JPEG, encoded(note_picture((1700, 2200)), 'JPEG', quality=90))
        self.assertEqual(self.kinds(upright), {'picture': [1]})  # 200 pixels an inch: no low_resolution
        small = pictures.pdf_of(formats.PNG, encoded(note_picture((425, 550)), 'PNG'))
        self.assertEqual(self.kinds(small), {'picture': [1], 'low_resolution': [1]})  # 50 an inch
        wide = pictures.pdf_of(formats.JPEG, oriented_jpeg(1, (2200, 1700)))
        self.assertEqual(self.kinds(wide), {'picture': [1], 'sideways': [1]})
        turned = pictures.pdf_of(formats.JPEG, oriented_jpeg(6, (2200, 1700)))  # the same photo, held upright
        self.assertEqual(self.kinds(turned), {'picture': [1]})
        three = pictures.pdf_of(formats.TIFF, multipage_tiff([note_picture((1700, 2200)).convert('L')
                                                              for _ in range(3)]))
        self.assertEqual(self.kinds(three), {'picture': [1, 2, 3]})


# --- the conversion's child and the converter service -----------------------------------------------------------------

# A stand-in for soffice (never LibreOffice), run as soffice_file runs soffice: it writes, where soffice would, a PDF
# holding its own argument list, so the test reads what it was told.
SOFFICE_STAND_IN = """#!{python}
import json, sys
args = sys.argv[1:]
out = args[args.index('--outdir') + 1]
open(out + '/document.pdf', 'wb').write(b'%PDF-1.4 ' + json.dumps(args).encode() + b'\\n%%EOF\\n')
"""


def office_stand_in(fmt, data, work):
    """A runner for conversion.convert_in_child's child: the format, the work folder and the bytes, as a 'PDF'."""
    return b'%PDF-1.4 stand-in ' + fmt.encode() + b' ' + str(Path(work).is_dir()).encode() + b' ' + data[:5]


def failing_office(fmt, data, work):
    raise RuntimeError('the stand-in failed')


@override_settings(CONVERTER_SOCKET='', CONVERTER_REQUIRED=False)
class ConversionTests(SimpleTestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        patcher = mock.patch.object(tempfile, 'tempdir', str(self.folder))  # its own work folders (test_fable_document)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_picture_is_made_in_the_bounded_child_and_a_bomb_refused_there_with_its_reason(self):
        data = encoded(note_picture((300, 400)), 'PNG')
        self.assertEqual(conversion.convert_in_child(data, formats.PNG), pictures.pdf_of(formats.PNG, data))
        with self.assertRaises(conversion.ConversionRefused) as caught:
            conversion.convert_in_child(png_bomb(), formats.PNG)
        self.assertEqual(caught.exception.code, pictures.TOO_MANY_PIXELS)
        with mock.patch.object(pictures, 'pdf_of', side_effect=MemoryError), \
                self.assertRaises(conversion.ConversionFailed) as caught:
            conversion.convert_in_child(data, formats.PNG)
        self.assertIn('memory', str(caught.exception))

    def test_an_office_file_is_converted_by_its_runner_in_a_work_folder_removed_after(self):
        for fmt, data in ((formats.DOC, word_97()), (formats.RTF, RTF), (formats.ODT, odt())):
            with self.subTest(fmt):
                pdf = conversion.convert_in_child(data, fmt, runner=office_stand_in)
                self.assertEqual(pdf, b'%PDF-1.4 stand-in ' + fmt.encode() + b' True ' + data[:5])
        with self.assertRaises(conversion.ConversionRefused):  # bytes of another format: the runner is never called
            conversion.convert_in_child(RTF, formats.DOC, runner=failing_office)
        with self.assertRaises(conversion.ConversionFailed):
            conversion.convert_in_child(RTF, formats.RTF, runner=failing_office)
        with self.assertRaises(conversion.ConversionRefused):
            conversion.convert_in_child(RTF, 'docx', runner=office_stand_in)
        self.assertEqual(list(self.folder.iterdir()), [])  # every work folder removed

    def test_libreoffice_is_told_each_formats_import_filter_and_a_word_package_is_told_none(self):
        stand_in = self.folder / 'soffice-stand-in'
        stand_in.write_text(SOFFICE_STAND_IN.replace('{python}', sys.executable), encoding='utf-8')
        stand_in.chmod(0o700)
        told = {}
        with mock.patch.object(docx_package, 'SOFFICE', str(stand_in)):
            for fmt, data in ((formats.DOC, word_97()), (formats.RTF, RTF), (formats.ODT, odt())):
                pdf = conversion.convert_in_child(data, fmt)  # the real child and soffice_file
                told[fmt] = json.loads(pdf[len(b'%PDF-1.4 '):pdf.index(b'\n%%EOF')])
            package = docx_package.soffice_convert(b'PK\x03\x04 a synthetic package')
        word = json.loads(package[len(b'%PDF-1.4 '):package.index(b'\n%%EOF')])
        for fmt, name in conversion.LIBREOFFICE_FILTERS.items():
            with self.subTest(fmt):
                args = told[fmt]
                self.assertEqual(args[args.index('--convert-to') - 1], f'--infilter={name}')
                self.assertEqual(Path(args[-1]).name, f'document.{fmt}')
                self.assertEqual([arg for arg in args if not arg.startswith(('-env:', '--infilter', '/'))],
                                 [arg for arg in word if not arg.startswith(('-env:', '/'))])
        self.assertEqual(conversion.LIBREOFFICE_FILTERS, {'doc': 'MS Word 97', 'rtf': 'Rich Text Format',
                                                          'odt': 'writer8'})
        self.assertFalse(any(arg.startswith('--infilter') for arg in word))  # a Word package's command, as before
        self.assertEqual(Path(word[-1]).name, 'document.docx')
        self.assertEqual(list(self.folder.iterdir()), [stand_in])

    def test_a_file_that_libreoffice_aborts_on_by_chance_is_converted_at_its_second_start_with_the_same_filter(self):
        stand_in = self.folder / 'soffice-stand-in'
        stand_in.write_text(SOFFICE_STAND_IN.replace('{python}', sys.executable).replace(
            'import json, sys\n', 'import json, os, sys\nmark = sys.argv[0] + ".started"\n'
                                  'if not os.path.exists(mark):\n    open(mark, "w").close()\n    sys.exit(134)\n'),
                            encoding='utf-8')
        stand_in.chmod(0o700)
        with mock.patch.object(docx_package, 'SOFFICE', str(stand_in)), \
                self.assertLogs('studio.fable.docx_package', 'WARNING') as told:  # by the parent, not by its child
            pdf = conversion.convert_in_child(odt(), formats.ODT)  # the real child and soffice_file
        self.assertEqual(len(told.records), 1)
        args = json.loads(pdf[len(b'%PDF-1.4 '):pdf.index(b'\n%%EOF')])
        self.assertEqual((args[args.index('--convert-to') - 1], Path(args[-1]).name, Path(args[-1]).parent.name),
                         ('--infilter=writer8', 'document.odt', 'again'))
        self.assertEqual(sorted(path.name for path in self.folder.iterdir()),
                         ['soffice-stand-in', 'soffice-stand-in.started'])


class Running:
    """A ConverterServer on a socket in a temporary folder (tests.test_converter_server's, with an office runner)."""

    def __init__(self, office_runner=None):
        self.folder = Path(tempfile.mkdtemp())
        self.path = str(self.folder / 'convert.sock')
        self.server = converter_server.ConverterServer(self.path, office_runner=office_runner, idle_seconds=0.05)
        self.thread = threading.Thread(target=self.server.serve_until_stopped, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.draining = True
        self.thread.join(30)
        self.server.server_close()
        shutil.rmtree(self.folder, ignore_errors=True)


def ask(path, header, body=b''):
    """One raw request on the converter's socket: the answer's header."""
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)

    def exactly(size):
        data = b''
        while len(data) < size:
            chunk = sock.recv(size - len(data))
            if not chunk:
                raise EOFError
            data += chunk
        return data
    try:
        sock.settimeout(60)
        sock.connect(path)
        data = json.dumps(header).encode('ascii')
        sock.sendall(struct.pack('>I', len(data)) + data + body)
        return json.loads(exactly(struct.unpack('>I', exactly(4))[0]))
    finally:
        sock.close()


class ConverterServiceTests(SimpleTestCase):
    def setUp(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        patcher = mock.patch.object(tempfile, 'tempdir', str(folder))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_request_naming_a_format_is_converted_as_in_the_worker_byte_for_byte(self):
        picture = encoded(note_picture((300, 400)), 'JPEG', quality=90)
        with Running(office_runner=office_stand_in) as running:
            pdf = converter_server.request(running.path, picture, total_seconds=120, fmt=formats.JPEG)
            office = converter_server.request(running.path, RTF, total_seconds=120, fmt=formats.RTF)
        self.assertEqual(pdf, conversion.convert_in_child(picture, formats.JPEG))
        self.assertEqual(office, b'%PDF-1.4 stand-in rtf True ' + RTF[:5])

    def test_a_refused_picture_names_its_reason_and_only_a_picture_request_believes_it(self):
        with Running() as running:
            with self.assertRaises(converter_server.ConverterFailed) as caught:
                converter_server.request(running.path, png_bomb(), total_seconds=120, fmt=formats.PNG)
            answer = ask(running.path, {'op': 'convert', 'size': 6, 'sha256': hashlib.sha256(b'GIF89a').hexdigest(),
                                        'format': 'gif'}, b'GIF89a')
        self.assertEqual(caught.exception.code, pictures.TOO_MANY_PIXELS)
        self.assertEqual(caught.exception.counts, {})
        self.assertEqual(answer, {'status': 'error', 'kind': 'refused', 'size': 0})  # a format it does not take
        refused = {'status': 'error', 'kind': 'refused', 'size': 0, 'reason': pictures.TOO_LARGE}
        self.assertEqual(converter_server._refusal(refused, formats.TIFF), (pictures.TOO_LARGE, {}))
        # R46-LENS-2: a panorama's reason is believed as every other picture refusal's
        self.assertEqual(converter_server._refusal({**refused, 'reason': pictures.TOO_WIDE}, formats.JPEG),
                         (pictures.TOO_WIDE, {}))
        self.assertEqual(converter_server._refusal(refused), ('', {}))  # never on a Word package's request
        self.assertEqual(converter_server._refusal({**refused, 'counts': {}}, formats.TIFF), ('', {}))
        word = {**refused, 'reason': docx_package.INSERTED_DOCUMENT,
                'counts': {'documents': 1, 'objects': 0, 'controls': 0, 'fields': 0}}
        self.assertEqual(converter_server._refusal(word, formats.TIFF), ('', {}))
        self.assertEqual(converter_server._refusal(word, formats.ODT), ('', {}))
        self.assertEqual(converter_server._refusal(word)[0], docx_package.INSERTED_DOCUMENT)

    def test_a_word_packages_request_names_no_format_as_every_earlier_worker_sends_it(self):
        sent = []
        real_frame = converter_server._frame

        def recorded(header, body=b''):
            sent.append(dict(header))
            return real_frame(header, body)
        with Running() as running, mock.patch.object(converter_server, '_frame', side_effect=recorded):
            for fmt in (None, formats.PNG):
                try:
                    converter_server.request(running.path, b'PK\x03\x04 not a package', total_seconds=60, fmt=fmt)
                except converter_server.ConverterFailed:
                    pass
        requests = [header for header in sent if header.get('op') == 'convert']
        self.assertEqual([sorted(header) for header in requests],
                         [['op', 'sha256', 'size'], ['format', 'op', 'sha256', 'size']])
        self.assertEqual(requests[1]['format'], formats.PNG)


# --- the worker's document and the round ------------------------------------------------------------------------------

@override_settings(CONVERTER_SOCKET='', CONVERTER_REQUIRED=False)
class PrepareTests(SimpleTestCase):
    def revision(self, data, name, media_type):
        source = mock.Mock(original_name=name, media_type=media_type, sha256=hashlib.sha256(data).hexdigest())
        return mock.Mock(kind=models.SourceRevision.UPLOAD, source_file=source)

    def test_a_picture_is_sent_as_the_pdf_made_of_it_naming_its_own_media_type(self):
        data = encoded(note_picture((300, 400)), 'PNG')
        made = fable_document.prepare(self.revision(data, 'photo of note.png', 'image/png'), reader=lambda _s: data)
        self.assertEqual((made.kind, made.title, made.source_sha256), ('image', 'photo of note.png',
                                                                       hashlib.sha256(data).hexdigest()))
        self.assertEqual(made.data, pictures.pdf_of(formats.PNG, data))
        self.assertEqual(made.block['source']['media_type'], 'application/pdf')
        self.assertEqual(made.stored_block['source']['data'], {
            '$original_sha256': hashlib.sha256(made.data).hexdigest(), '$original_bytes': len(made.data),
            '$converted_from': {'media_type': 'image/png', 'sha256': hashlib.sha256(data).hexdigest(),
                                'bytes': len(data)}})

    def test_each_kind_and_its_sentences(self):
        self.assertEqual({media_type: fable_document.KINDS[media_type] for media_type in formats.MEDIA_TYPES},
                         {'application/msword': 'doc', 'application/rtf': 'rtf', ODT_TYPE: 'odt',
                          'image/jpeg': 'image', 'image/png': 'image', 'image/heic': 'image', 'image/heif': 'image',
                          'image/tiff': 'image', 'image/webp': 'image'})
        for media_type, data in (('application/msword', word_97()), ('application/rtf', RTF), (ODT_TYPE, odt())):
            with self.subTest(media_type):
                made = fable_document.prepare(self.revision(data, 'note', media_type), reader=lambda _s: data,
                                              converter=lambda raw: FAKE_PDF)
                self.assertEqual((made.kind, made.data), (fable_document.KINDS[media_type], FAKE_PDF))
                self.assertEqual(made.stored_block['source']['data']['$converted_from']['media_type'], media_type)
                with self.assertRaises(fable_document.DocumentError) as caught:
                    fable_document.prepare(self.revision(data, 'note', media_type), reader=lambda _s: data,
                                           converter=lambda raw: b'not a pdf')
                self.assertEqual((caught.exception.failure_kind, caught.exception.text),
                                 (CONVERT, fable_document.CONVERT_TEXTS[fable_document.KINDS[media_type]]))
        self.assertEqual(fable_document.REFUSED_TEXT['image'], 'The photo or scan could not be read.')
        self.assertEqual(jobs.failure_text(DOCUMENT, mock.Mock(kind='rtf')), 'The RTF file could not be read.')

    def test_a_word_package_is_stored_as_before(self):
        made = fable_document.prepare(self.revision(b'PK\x03\x04', 'note.docx', fable_document.DOCX),
                                      reader=lambda _s: b'PK\x03\x04', converter=lambda raw: FAKE_PDF)
        self.assertEqual(made.stored_block['source']['data']['$converted_from']['media_type'], fable_document.DOCX)
        self.assertEqual(made.kind, 'docx')

    def test_a_refused_picture_is_told_why_and_a_required_converter_with_no_socket_is_busy(self):
        with self.assertRaises(fable_document.DocumentError) as caught:
            fable_document.convert_upload(png_bomb(), 'image/png')
        self.assertEqual((caught.exception.failure_kind, caught.exception.text),
                         (CONVERT, 'This photo or scan is too large to read (over 50 million pixels a page). Save it '
                                   'at a smaller size and upload it again.'))
        self.assertIn(pictures.TOO_MANY_PIXELS, caught.exception.detail)
        self.assertEqual(caught.exception.code, '')  # release 2's record of a Word file's refusal is not written
        with self.assertRaises(fable_document.DocumentError) as caught:  # R46-LENS-2: a panorama, refused plainly
            fable_document.convert_upload(encoded(Image.new('L', (3100, 1000), 255), 'PNG'), 'image/png')
        self.assertEqual((caught.exception.failure_kind, caught.exception.text),
                         (CONVERT, 'This photo or scan is too wide to read as a page. Upload it as a PDF, or as photos '
                                   'of one page each.'))
        with override_settings(CONVERTER_REQUIRED=True), mock.patch.object(conversion, 'convert_in_child') as child, \
                self.assertRaises(fable_document.DocumentError) as caught:
            fable_document.convert_upload(RTF, 'application/rtf')
        self.assertEqual((caught.exception.failure_kind, child.call_count), (BUSY, 0))
        with override_settings(CONVERTER_SOCKET='/run/synthetic.sock'), \
                mock.patch.object(converter_server, 'request', return_value=FAKE_PDF) as request:
            self.assertEqual(fable_document.convert_upload(RTF, 'application/rtf'), FAKE_PDF)
        self.assertEqual(request.call_args.kwargs['fmt'], formats.RTF)
        with override_settings(CONVERTER_SOCKET='/run/synthetic.sock'), \
                mock.patch.object(converter_server, 'request', side_effect=converter_server.ConverterFailed(
                    'refused', pictures.TOO_MANY_PAGES)), self.assertRaises(fable_document.DocumentError) as caught:
            fable_document.convert_upload(encoded(banded(), 'TIFF'), 'image/tiff')
        self.assertEqual(caught.exception.text, 'This scan has more than 200 pages. Split it into smaller files and '
                                                'upload each one.')


class RoundTests(r.CustomerCase, TestCase):
    """A photo uploaded through the API and coded by the real stage with a fake coder."""

    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        patcher = mock.patch.object(tempfile, 'tempdir', str(folder))
        patcher.start()
        self.addCleanup(patcher.stop)

    def upload(self, name, data, **fields):
        return self.client.post('/api/encounters', {'file': SimpleUploadedFile(name, data),
                                                    'synthetic_attestation': 'yes', 'service_date': '2026-11-02',
                                                    'insurance': 'medicare', **fields})

    def test_a_photo_is_coded_from_the_pdf_made_of_it_and_kept_as_uploaded(self):
        data = encoded(note_picture((1275, 1650)), 'JPEG', quality=90)
        answer = self.upload('Synthetic note photo.jpg', data)
        self.assertEqual(answer.status_code, 201, answer.content)
        enc = models.Encounter.objects.get(pk=answer.json()['id'])
        source = enc.files.get()
        self.assertEqual((source.media_type, source.sha256, source.size),
                         ('image/jpeg', hashlib.sha256(data).hexdigest(), len(data)))
        # R46-SEC-1: stored under the bare name release 4.5 reads - so everything below (the round, the view, the
        # download, the bundle, a later round) tells a photo by its row's media type and name, never by the stored name
        self.assertRegex(source.storage_name, rf'\A{enc.workspace_id}/[0-9a-f]{{48}}\Z')
        self.assertTrue(RELEASE_45_NAME.fullmatch(source.storage_name))
        round_ = self.code_round(enc)
        self.assertEqual(round_.state, models.CodingRound.DONE)
        pdf = pictures.pdf_of(formats.JPEG, data)
        self.assertEqual(round_.view_pdf_sha256, hashlib.sha256(pdf).hexdigest())
        self.assertEqual(storage.read_own_original(enc.workspace_id, source), data)  # the original, as uploaded
        self.assertEqual({item['kind'] for item in round_.page_facts['warnings']}, {'picture'})
        detail = self.client.get(f'/api/encounters/{enc.pk}').json()['document']
        self.assertEqual((detail['media_type'], detail['converted'], detail['view_media_type']),
                         ('image/jpeg', True, 'application/pdf'))
        self.assertIsNotNone(detail['view_conversion'])
        self.assertEqual(detail['page_check']['warnings'][0]['kind'], 'picture')
        view = self.client.get(f'/api/encounters/{enc.pk}/original?view=1')
        self.assertEqual((view.status_code, view['Content-Type'], b''.join(view)), (200, 'application/pdf', pdf))
        download = self.client.get(f'/api/encounters/{enc.pk}/original')
        self.assertEqual((download.status_code, download['Content-Type'], b''.join(download)),
                         (200, 'image/jpeg', data))
        names = [path for path, _ in record_bundle.document_files(enc)]
        self.assertEqual(names, ['original/Synthetic_note_photo.jpg', 'converted/Synthetic_note_photo.pdf'])
        # a later round reads the stored view back: no second conversion
        self.start_again(enc)
        with mock.patch.object(conversion, 'convert_in_child', side_effect=AssertionError('converted again')):
            again = self.code_round(enc)
        self.assertEqual((again.state, again.view_pdf_sha256), (models.CodingRound.DONE, round_.view_pdf_sha256))

    def start_again(self, enc):
        jobs.start_round(enc, enc.current_revision, models.CodingRound.RETRY, self.reviewer)

    def test_an_rtf_file_is_coded_from_its_conversion_and_downloads_as_a_word_document_does(self):
        answer = self.upload('Synthetic note.rtf', RTF)
        self.assertEqual(answer.status_code, 201, answer.content)
        enc = models.Encounter.objects.get(pk=answer.json()['id'])
        with mock.patch.object(fable_document, 'convert_upload', return_value=FAKE_PDF) as convert:
            round_ = self.code_round(enc)
        self.assertEqual((round_.state, convert.call_args.kwargs['media_type']),
                         (models.CodingRound.DONE, 'application/rtf'))
        self.assertEqual(round_.view_pdf_sha256, hashlib.sha256(FAKE_PDF).hexdigest())
        download = self.client.get(f'/api/encounters/{enc.pk}/original')
        self.assertEqual((download['Content-Type'], b''.join(download)), ('application/pdf', FAKE_PDF))
        original = self.client.get(f'/api/encounters/{enc.pk}/original?format=original')
        self.assertEqual((original['Content-Type'], b''.join(original)), ('application/rtf', RTF))
        from tests.support import operator as ops
        from tests.test_frontend import PLAIN_STATIC
        from tests.test_operator_console import open_content
        console = ops.admin_client(f.user('platform-operator-r46'))
        open_content(console, enc)
        with override_settings(STORAGES=PLAIN_STATIC):
            page = console.get(f'/ops/encounters/{enc.pk}').content.decode()
        self.assertIn('The converted PDF the coding review read', page)
        self.assertIn('>The original RTF file</a>', page)
        self.assertEqual(operator.WORD_NAMES, {'application/rtf': 'RTF file', ODT_TYPE: 'OpenDocument file'})

    def test_a_later_round_of_an_opendocument_file_reads_its_stored_view_back_with_no_word_package_check(self):
        # release 2's package check reads a Word package's zip: an OpenDocument file is a zip it would refuse, and the
        # round would then convert it as a Word file - so it is never run on one
        answer = self.upload('Synthetic note.odt', odt())
        enc = models.Encounter.objects.get(pk=answer.json()['id'])
        with mock.patch.object(fable_document, 'convert_upload', return_value=FAKE_PDF):
            first = self.code_round(enc)
        self.assertEqual(first.state, models.CodingRound.DONE)
        self.start_again(enc)
        with mock.patch.object(fable_document, 'convert_upload', side_effect=AssertionError('converted again')), \
                mock.patch.object(fable_document, 'convert_docx', side_effect=AssertionError('read as a Word file')), \
                mock.patch.object(fable_document, 'needs_fresh_conversion',
                                  side_effect=AssertionError('checked as a Word package')):
            again = self.code_round(enc)
        self.assertEqual((again.state, again.view_pdf_sha256), (models.CodingRound.DONE, first.view_pdf_sha256))
        self.assertEqual(again.view_pdf_storage_name, first.view_pdf_storage_name)

    def test_the_upload_takes_every_new_format_stored_as_uploaded_with_its_own_media_type(self):
        files = {'note.doc': word_97(), 'note.rtf': RTF, 'note.odt': odt(), 'photo.jpeg': oriented_jpeg(1),
                 'scan.png': encoded(banded(), 'PNG'), 'photo.heic': ftyp(b'heic'),
                 'scan.tif': encoded(banded(), 'TIFF'), 'photo.webp': encoded(banded(), 'WEBP')}
        for name, data in files.items():
            with self.subTest(name):
                answer = self.upload(name, data)
                self.assertEqual(answer.status_code, 201, answer.content)
                source = models.Encounter.objects.get(pk=answer.json()['id']).files.get()
                self.assertEqual((source.media_type, source.sha256, source.original_name),
                                 (storage.ALLOWED_SUFFIXES[Path(name).suffix], hashlib.sha256(data).hexdigest(), name))
                self.assertEqual(storage.read_own_original(self.ws.pk, source), data)
                # R46-SEC-1: the bare name, one release 4.5 reads, checks and disposes of after a switch-back
                self.assertRegex(source.storage_name, rf'\A{self.ws.pk}/[0-9a-f]{{48}}\Z')
                self.assertTrue(RELEASE_45_NAME.fullmatch(source.storage_name))

    def test_a_file_whose_bytes_are_another_format_is_refused_and_the_bulk_upload_takes_pdfs_only(self):
        refused = self.upload('photo.jpg', encoded(banded(), 'PNG'))
        self.assertEqual((refused.status_code, refused.json()['error']),
                         (400, 'The file is named .jpg but is not a JPEG picture.'))
        structured = self.upload('note.doc', word_97()[:8] + bytes(600))  # the signature, and no Word document
        self.assertEqual((structured.status_code, structured.json()['error']),
                         (400, 'The file is named .doc but is not a Word document.'))
        self.assertEqual(models.Encounter.objects.count(), 0)
        batch = self.client.post('/api/encounters', {
            'file': SimpleUploadedFile('photo.jpg', oriented_jpeg(1)), 'synthetic_attestation': 'yes',
            'batch': '6f1c2b3a-4d5e-4f60-8a7b-9c0d1e2f3a4b', 'workspace': str(self.ws.pk)})
        self.assertEqual((batch.status_code, batch.json()['error']),
                         (400, 'Upload many takes PDF files only: upload any other file on its own.'))
        self.assertEqual(models.Encounter.objects.count(), 0)
