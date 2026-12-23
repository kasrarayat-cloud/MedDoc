"""Made-up PDFs for release 4.5's page check (studio.pagecheck; tests/test_pagecheck_facts.py and the jobs tests): a typed
page, a picture-only page (a scan), hidden text over a picture and under it, low resolution, sideways with and without
/Rotate, form fields, a blank page, words drawn as shapes, a photo grid, a letterhead under real text, scan strips, a
fax header over a scan, a scan inside margins, a half-page figure - built with reportlab and Pillow the way
tests/test_bulk_refute2.py builds a scan - and crafted bytes for what reportlab does not write (a form with a /Matrix,
an inline image, cyclic forms, broken numbers, a scan pasted into a Word file inside its margins). Every
word is invented; no real document is read. Imports nothing of Django, so a calibration run can load it by path."""
import io
import math
import struct
import zlib

LETTER = (612.0, 792.0)
LANDSCAPE = (792.0, 612.0)
SENTENCES = ('Synthetic colonoscopy note for a made-up patient.', 'The scope was advanced to the cecum without difficulty.',
             'A 9 mm sessile polyp in the sigmoid colon was removed with a cold snare.',
             'Retrieval was complete and hemostasis was assured.', 'Bowel preparation was rated adequate.',
             'Impression: one polyp removed; follow-up in three years.')
PLANTED = 'QUOKKAPLANTED'  # a word planted in a file: it must never appear in the facts or the logs


def text_lines(count: int) -> list:
    return [SENTENCES[index % len(SENTENCES)] for index in range(count)]


def png(width: int, height: int, *, lines: int = 40, mode: str = 'L', ink: bool = True) -> bytes:
    """A white picture of a page with dark text-like lines (Pillow), PNG."""
    from PIL import Image, ImageDraw

    image = Image.new(mode, (width, height), 'white')
    if ink:
        draw = ImageDraw.Draw(image)
        step = max(height // max(lines + 4, 1), 2)
        for index in range(lines):
            top = step * (index + 2)
            draw.rectangle([width // 10, top, width - width // 10 - (index % 5) * width // 20, top + max(step // 3, 1)],
                           fill='black')
    out = io.BytesIO()
    image.save(out, format='PNG')
    return out.getvalue()


def _canvas(pagesize=LETTER, **options):
    from reportlab.pdfgen import canvas

    buffer = io.BytesIO()
    return buffer, canvas.Canvas(buffer, pagesize=pagesize, **options)


def _typed_on(page, lines: int, *, top: float = None, mode: int = 0, size: float = 10, left: float = 54,
              angle: int = 0):
    width, height = page._pagesize
    text = page.beginText(left, (top if top is not None else height - 54))
    if angle == 90:  # the baseline runs up the page, in the page's own space
        text.setTextTransform(0, 1, -1, 0, 54, 54)
    text.setFont('Helvetica', size)
    text.setTextRenderMode(mode)
    for line in text_lines(lines):
        text.textLine(line)
    page.drawText(text)


def _image(page, data: bytes, x: float, y: float, width: float, height: float):
    from reportlab.lib.utils import ImageReader

    page.drawImage(ImageReader(io.BytesIO(data)), x, y, width=width, height=height)


def typed(lines: int = 60, *, pagesize=LETTER, rotate: int = 0, pages: int = 1, size: float = 10,
          angle: int = 0) -> bytes:
    """Typed pages: about 50 characters a line, running ``angle`` degrees (0 or 90) in the page's own space; the
    page's /Rotate set to ``rotate``."""
    buffer, page = _canvas(pagesize)
    for _ in range(pages):
        _typed_on(page, lines, size=size, angle=angle)
        page.showPage()
    page.save()
    return rotated(buffer.getvalue(), rotate) if rotate else buffer.getvalue()


def rotated(data: bytes, degrees) -> bytes:
    """``data`` with /Rotate set on every page (pypdf; the page box and the content unchanged - reportlab's own
    rotation swaps the media box). ``degrees``: a number, or any value written as it is (a name, a string)."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import NameObject, NumberObject, PdfObject

    writer = PdfWriter()
    for one in PdfReader(io.BytesIO(data)).pages:
        one[NameObject('/Rotate')] = degrees if isinstance(degrees, PdfObject) else NumberObject(degrees)
        writer.add_page(one)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def scan(pixels=(2550, 3300), *, pagesize=LETTER, margin: float = 0.0, ocr: int = 0, under: int = 0,
         header: str = '', rotate: int = 0, strips: int = 0, ocr_angle: int = 0, pages: int = 1) -> bytes:
    """A picture-only page: a picture of ``pixels`` over the page (inside ``margin`` points), as a scanner makes one.
    ``ocr``: lines of a scanner's hidden text over it (render mode 3), turned ``ocr_angle`` degrees in the page's own
    space (0 or 90); ``under``: lines of ordinary text painted before the picture, which hides them; ``header``: visible words
    painted over it (a fax header); ``strips``: the picture painted as that many full-width bands; ``rotate``: the
    page's /Rotate."""
    buffer, page = _canvas(pagesize)
    width, height = pagesize
    data = png(*pixels)
    for _ in range(pages):
        if under:
            _typed_on(page, under)
        if strips:
            from PIL import Image

            picture = Image.open(io.BytesIO(data))
            band = picture.height // strips
            for index in range(strips):
                part = picture.crop((0, index * band, picture.width, (index + 1) * band))
                out = io.BytesIO()
                part.save(out, format='PNG')
                y = height - margin - (index + 1) * (height - 2 * margin) / strips
                _image(page, out.getvalue(), margin, y, width - 2 * margin, (height - 2 * margin) / strips)
        else:
            _image(page, data, margin, margin, width - 2 * margin, height - 2 * margin)
        if ocr:
            _typed_on(page, ocr, mode=3, angle=ocr_angle)
        if header:
            page.setFont('Helvetica', 8)
            page.drawString(36, height - 20, header)
        page.showPage()
    page.save()
    return rotated(buffer.getvalue(), rotate) if rotate else buffer.getvalue()


# a word processor's page margins in points (left, bottom, right, top): Word's Normal (1 in), Moderate (0.75 in across)
# and Narrow (0.5 in)
WORD_MARGINS = {'normal': (72, 72, 72, 72), 'moderate': (54, 72, 54, 72), 'narrow': (36, 36, 36, 36)}


def pasted(margins=WORD_MARGINS['normal'], pixels=(1950, 2700), *, pagesize=LETTER, stamp: str = '') -> bytes:
    """A picture of a scanned page pasted into a Word file and converted, as a word processor's PDF export writes it
    (refutation D976, the HIGH finding): the picture as large as the margins let it be at its own shape, from the top
    margin down, clipped to its own frame (``x y w h re W n``) and painted there; no text but ``stamp``, typed over its
    middle (a records office's received stamp: the second refutation, D983)."""
    left, bottom, right, top = margins
    width, height = pagesize
    room_w, room_h = width - left - right, height - top - bottom
    scale = min(room_w / pixels[0], room_h / pixels[1])
    w, h = pixels[0] * scale, pixels[1] * scale
    x, y = left, height - top - h
    frame = b'%.3f %.3f %.3f %.3f' % (x, y, w, h)
    typed = b' BT /F1 10 Tf %.3f %.3f Td (%s) Tj ET' % (x + w / 3, y + h / 2, stamp.encode()) if stamp else b''
    resources = b'<< /XObject << /Im1 5 0 R >> ' + HELVETICA + b' >>' if stamp else b'<< /XObject << /Im1 5 0 R >> >>'
    return one_page(b'q ' + frame + b' re W n %.3f 0 0 %.3f %.3f %.3f cm /Im1 Do Q' % (w, h, x, y) + typed, resources,
                    objects={5: gray_image(*pixels)}, media=b'[0 0 %d %d]' % (int(width), int(height)))


def picture_at(pixels, x: float, y: float, width: float, height: float, *, pagesize=LETTER) -> bytes:
    """A page with one picture of ``pixels`` placed at (``x``, ``y``), ``width`` x ``height`` points, and no text: a
    half-letter scan at its own size on Letter, a photo alone on a page (the second refutation, D983)."""
    return one_page(b'q %.3f 0 0 %.3f %.3f %.3f cm /Im1 Do Q' % (width, height, x, y),
                    b'<< /XObject << /Im1 5 0 R >> >>', objects={5: gray_image(*pixels)},
                    media=b'[0 0 %d %d]' % (int(pagesize[0]), int(pagesize[1])))


def tiles(across: int, down: int, pixels=(2550, 3300)) -> bytes:
    """A full-page scan written as ``across`` x ``down`` abutting tiles, one image each - as tiff2pdf writes a tiled
    TIFF - so that no tile spans the page; no text (D983)."""
    width, height = LETTER[0] / across, LETTER[1] / down
    ops, names, objects = [], [], {}
    for row in range(down):
        for column in range(across):
            number = 5 + len(objects)
            ops.append(b'q %.3f 0 0 %.3f %.3f %.3f cm /T%d Do Q'
                       % (width, height, column * width, row * height, number))
            names.append(b'/T%d %d 0 R' % (number, number))
            objects[number] = gray_image(pixels[0] // across, pixels[1] // down)
    return one_page(b' '.join(ops), b'<< /XObject << ' + b' '.join(names) + b' >> >>', objects=objects)


LAST_LINES = ('Attestation: I was present for the entire procedure.',
              'Procedure: colonoscopy with snare polypectomy (45385).',
              'Electronically signed by Made-up Surgeon, MD 10/14/2026')


def stationery(lines=LAST_LINES, *, top: float = 600, size: float = 11) -> bytes:
    """A full-page letterhead picture painted first, then ``lines`` typed from ``top`` down: the last page of a typed
    note printed on stationery - real, citable text, 143 characters for the three default lines (refutation D976)."""
    buffer, page = _canvas()
    _image(page, png(1275, 1650, lines=3), 0, 0, *LETTER)
    text = page.beginText(54, top)
    text.setFont('Helvetica', size)
    for line in lines:
        text.textLine(line)
    page.drawText(text)
    page.showPage()
    page.save()
    return buffer.getvalue()


def stamped(words: str = 'Released by Made-up HIM 12/01/2026 Page 3 of 12', *, x: float = 600, y: float = 200,
            angle: int = 90) -> bytes:
    """A full-page upright scan with a short stamp printed from (``x``, ``y``) at ``angle`` degrees - up its right
    margin by default, as a records office stamps a released page (refutation D976)."""
    buffer, page = _canvas()
    _image(page, png(2550, 3300), 0, 0, *LETTER)
    page.saveState()
    page.translate(x, y)
    page.rotate(angle)
    page.setFont('Helvetica', 7)
    page.drawString(0, 0, words)
    page.restoreState()
    page.showPage()
    page.save()
    return buffer.getvalue()


# a typed e-signature line and a coder's line added to scanned media, and a records-release header and footer (the
# second refutation, D983): (x, y, words, size, render mode) each
SIGNED = 'Electronically signed by Made-up Surgeon, MD on 12/01/2026 14:32'  # 56 characters that are not spaces
REVIEWED = 'Reviewed for coding by Made-up Coder, CPC'
RELEASE_BANDS = ((36, 776, 'Made-up Health System - Medical Records Release - Patient: Made-up Name - MRN 00000000 - '
                           'DOB 01/01/1950', 7, 0),
                 (36, 30, 'CONFIDENTIAL: This document contains protected health information. Redisclosure is '
                          'prohibited.', 7, 0),
                 (36, 20, 'Printed 12/01/2026 14:32 by made-up.user - Request 000000 - Page 3 of 12', 7, 0))


def scan_lines(*lines, ocr: int = 0, pixels=(2550, 3300), soft: bool = False) -> bytes:
    """A full-page scan - with a soft mask of its own when ``soft`` (a picture saved with an alpha channel, a letter's
    template background) -, then ``ocr`` lines of a scanner's text layer over it (render mode 3, from 700 points), then
    ``lines`` - each (x, y, words, size, render mode) - in Helvetica: a fax or records-release header and footer, an
    e-signature or index line typed on a scan, a sparse text layer, a signature block (the second refutation, D983)."""
    shown = b' '.join(b'BT /F1 %g Tf %d Tr %g %g Td (%s) Tj ET' % (size, mode, x, y, words.encode())
                      for x, y, words, size, mode in lines)
    content = b'q 612 0 0 792 0 0 cm /Im1 Do Q ' + (typed_ops(ocr, mode=3, top=700) + b' ' if ocr else b'') + shown
    objects = {5: gray_image(*pixels, b'/SMask 6 0 R ' if soft else b''), **({6: gray_image(*pixels)} if soft else {})}
    return one_page(content, b'<< /XObject << /Im1 5 0 R >> ' + HELVETICA + b' >>', objects=objects)


def lab_columns(*, dates: bool = False) -> bytes:
    """A typed lab cumulative page: a header and a footer line (upright, in the edge bands), eight column heads printed
    up the page, two rows of upright results - and, with ``dates``, a column of upright dates (D983)."""
    def line(x, y, words):
        return b'BT /F1 8 Tf %g %g Td (%s) Tj ET' % (x, y, words.encode())

    ops = [line(54, 760, 'Made-up Hospital Laboratory - Cumulative Report - Patient Made-up Name - MRN 00000000'),
           line(54, 30, 'Printed 12/01/2026 14:32 - Page 2 of 4 - Confidential patient information')]
    for index, head in enumerate(('Hemoglobin', 'Hematocrit', 'Platelets', 'WBC count', 'Sodium', 'Potassium',
                                  'Creatinine', 'Glucose')):
        ops.append(b'BT /F1 8 Tf 0 1 -1 0 %g 560 Tm (%s) Tj ET' % (160 + index * 50, head.encode()))
    for row, values in enumerate((('13.2', '39.8', '212', '7.4', '139', '4.1', '0.9', '98'),
                                  ('12.9', '38.7', '205', '8.1', '141', '4.3', '1.0', '104'))):
        ops += [line(156 + index * 50, 520 - row * 14, value) for index, value in enumerate(values)]
        if dates:
            ops.append(line(60, 520 - row * 14, '12/0%d/26' % (row + 1)))
    return one_page(b' '.join(ops), b'<< ' + HELVETICA + b' >>')


def recognized_card(lines: int = 30) -> bytes:
    """A typed letter (``lines`` lines) with a picture of an insurance card in its lower half, whose words a "recognize
    text" pass wrote as hidden text (render mode 3) over the card - as Acrobat or ocrmypdf --redo-ocr writes over the
    pictures of a typed page: 112 hidden characters among about 1,480 (refutation D976)."""
    buffer, page = _canvas()
    _typed_on(page, lines)
    _image(page, png(1000, 600, lines=6), 150, 60, 300, 180)
    text = page.beginText(160, 220)
    text.setFont('Helvetica', 9)
    text.setTextRenderMode(3)
    for line in ('MADE-UP HEALTH PLAN  Member ID XQZ000000000', 'Group 000000  Plan PPO  Effective 01/01/2026',
                 'Copay specialist $40  Rx BIN 000000 PCN MADEUP'):
        text.textLine(line)
    page.drawText(text)
    page.showPage()
    page.save()
    return buffer.getvalue()


def rgba_scan(pixels=(2550, 3300)) -> bytes:
    """A picture-only page saved with an alpha channel - a fully opaque RGBA PNG, as a screenshot is - which reportlab
    writes with a soft mask (/SMask), as Chrome, Quartz and LibreOffice do (refutation D976)."""
    from PIL import Image

    picture = Image.open(io.BytesIO(png(*pixels))).convert('RGBA')
    out = io.BytesIO()
    picture.save(out, format='PNG')
    buffer, page = _canvas()
    from reportlab.lib.utils import ImageReader

    page.drawImage(ImageReader(io.BytesIO(out.getvalue())), 0, 0, width=LETTER[0], height=LETTER[1], mask='auto')
    page.showPage()
    page.save()
    return buffer.getvalue()


def figure(height_share: float = 0.5, *, caption: str = 'Figure 1: a made-up chart of the week.') -> bytes:
    """A full-width figure over ``height_share`` of the page's height with a caption under it: never a covering picture
    below COVER_AREA (a half-page figure is not a picture of a page)."""
    buffer, page = _canvas()
    width, height = LETTER
    tall = height * height_share
    _image(page, png(1700, max(int(2200 * height_share), 1), lines=4), 0, height - tall, width, tall)
    page.setFont('Helvetica', 9)
    page.drawString(54, height - tall - 14, caption)
    page.showPage()
    page.save()
    return buffer.getvalue()


def blank(pages: int = 1) -> bytes:
    buffer, page = _canvas()
    for _ in range(pages):
        page.showPage()
    page.save()
    return buffer.getvalue()


def drawn(paints: int = 1500, *, caption: str = '') -> bytes:
    """Words drawn as outlines: ``paints`` small filled glyph-like shapes (curves), and no text but ``caption``."""
    buffer, page = _canvas()
    for index in range(paints):
        row, column = divmod(index, 90)
        x, y = 40 + column * 6, 740 - row * 12
        shape = page.beginPath()
        shape.moveTo(x, y)
        shape.curveTo(x + 1, y + 6, x + 4, y + 6, x + 5, y)
        shape.lineTo(x + 3, y)
        shape.curveTo(x + 3, y + 3, x + 2, y + 3, x + 2, y)
        shape.close()
        page.drawPath(shape, stroke=0, fill=1)
    if caption:
        page.setFont('Helvetica', 9)
        page.drawString(40, 40, caption)
    page.showPage()
    page.save()
    return buffer.getvalue()


def photo_grid() -> bytes:
    """Four photos in a 2 x 2 grid (each 45% of the width), with short captions: never a covering picture."""
    buffer, page = _canvas()
    data = png(800, 600, lines=6, mode='RGB')
    for index, (x, y) in enumerate(((36, 420), (318, 420), (36, 80), (318, 80))):
        _image(page, data, x, y, 258, 300)
        page.setFont('Helvetica', 8)
        page.drawString(x, y - 12, f'Photo {index + 1}: made-up wound, day {index * 7}.')
    page.showPage()
    page.save()
    return buffer.getvalue()


def letterhead(lines: int = 50) -> bytes:
    """A full-page letterhead picture painted first, then real typed text over it."""
    buffer, page = _canvas()
    _image(page, png(1275, 1650, lines=3), 0, 0, *LETTER)
    _typed_on(page, lines, top=650)
    page.showPage()
    page.save()
    return buffer.getvalue()


def form(*, value: str = '10/14/2026', name: str = 'seen', checkbox: bool = True, pages: int = 1) -> bytes:
    """A typed page with a filled text field (and a ticked box): an AcroForm whose widgets a viewer shows."""
    buffer, page = _canvas()
    for index in range(pages):
        _typed_on(page, 10)
        page.acroForm.textfield(name=f'{name}{index}', value=value, x=110, y=500, width=160, height=16,
                                borderWidth=0, fontName='Helvetica', fontSize=11)
        if checkbox:
            page.acroForm.checkbox(name=f'dilated{index}', x=110, y=470, size=12, checked=True)
        page.showPage()
    page.save()
    return buffer.getvalue()


def encrypted(user: str = 'made-up-password', owner: str = 'owner-password') -> bytes:
    from reportlab.lib import pdfencrypt

    buffer, page = _canvas(encrypt=pdfencrypt.StandardEncryption(user, owner))
    _typed_on(page, 20)
    page.showPage()
    page.save()
    return buffer.getvalue()


def joined(*documents: bytes) -> bytes:
    """The pages of each document, in order, as one PDF (pypdf)."""
    from pypdf import PdfReader, PdfWriter

    writer = PdfWriter()
    for data in documents:
        for one in PdfReader(io.BytesIO(data)).pages:
            writer.add_page(one)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


# --- crafted bytes ----------------------------------------------------------------------------------------------------

def assemble(objects: dict, root: int = 1, info: int = None) -> bytes:
    """A PDF from hand-written objects {number: body bytes} with a cross-reference table that is right."""
    out = io.BytesIO()
    out.write(b'%PDF-1.7\n%\xe2\xe3\xcf\xd3\n')
    offsets = {}
    for number in sorted(objects):
        offsets[number] = out.tell()
        out.write(b'%d 0 obj\n' % number + objects[number] + b'\nendobj\n')
    xref = out.tell()
    size = max(objects) + 1
    out.write(b'xref\n0 %d\n0000000000 65535 f \n' % size)
    for number in range(1, size):
        out.write(b'%010d 00000 n \n' % offsets[number] if number in offsets else b'0000000000 65535 f \n')
    trailer = b'/Size %d /Root %d 0 R' % (size, root) + (b' /Info %d 0 R' % info if info else b'')
    out.write(b'trailer\n<< ' + trailer + b' >>\nstartxref\n%d\n%%%%EOF\n' % xref)
    return out.getvalue()


def packed(objects: dict, held, *, damage: str = '') -> bytes:
    """A PDF whose objects ``held`` lie in an object stream, the way Word, Acrobat and most scanners write a file (release
    5.2, R52-5). ``damage``: 'type' (one letter of the object stream's /Type is wrong), 'missing' (the file ends without
    it) or 'nested' (it lies in an object stream itself, which PDF forbids and pypdf read until its version 7.2.0)."""
    holder, outer, table = (max(objects) + more for more in (1, 2, 3))
    head = body = b''
    for number in held:
        head += b'%d %d ' % (number, len(body))
        body += objects[number] + b'\n'
    written = {number: data for number, data in objects.items() if number not in held}
    if damage != 'missing':
        kind = b'/Typo' if damage == 'type' else b'/Type'
        written[holder] = stream(kind + b' /ObjStm /N %d /First %d' % (len(held), len(head)), head + body)
    if damage == 'nested':
        head = b'%d 0 ' % holder
        written[outer] = stream(b'/Type /ObjStm /N 1 /First %d' % len(head), head + written.pop(holder))
    out, offsets, rows = io.BytesIO(), {}, b''
    out.write(b'%PDF-1.7\n%\xe2\xe3\xcf\xd3\n')
    for number in sorted(written):
        offsets[number] = out.tell()
        out.write(b'%d 0 obj\n' % number + written[number] + b'\nendobj\n')
    offsets[table] = out.tell()
    for number in range(table + 1):
        if number in held:
            rows += struct.pack('>BIH', 2, holder, held.index(number))
        elif number == holder and damage == 'nested':
            rows += struct.pack('>BIH', 2, outer, 0)
        elif number in offsets:
            rows += struct.pack('>BIH', 1, offsets[number], 0)
        else:
            rows += struct.pack('>BIH', 0, 0, 65535)
    out.write(b'%d 0 obj\n' % table + stream(b'/Type /XRef /Size %d /Root 1 0 R /W [1 4 2]' % (table + 1), rows) +
              b'\nendobj\nstartxref\n%d\n%%%%EOF\n' % offsets[table])
    return out.getvalue()


def updated(how: str = '', *, page: bool = True) -> bytes:
    """A typed page and, written after it as programs save a changed file, an update that puts in its place a scan of a
    page with a scanner's hidden text over it: a new ``page``, whose first writing lies in an object stream, or new
    contents of the same page. ``how``: '' (the control), or what the update's own cross-references hold that pypdf passes
    over with a line in its log alone, other readers showing the scan (release 5.3, R53-1): 'entry' (two spaces between
    an object's place and its generation), 'header' (a first object's number written 3.0), 'count' (how many objects
    follow it written 1.0), 'before' (the place of the cross-references before it given by a reference), 'chain' (that
    place 60 bytes on, where none are), 'hybrid' (a /XRefStm that is none) or 'place' (the new objects' places all the
    catalog's). And one that pypdf reads as others do: 'packed' (the first writing all plain, the new page in an object
    stream)."""
    kept = b'<< /XObject << /Im1 5 0 R >> ' + HELVETICA + b' >>'
    old = {1: b'<< /Type /Catalog /Pages 2 0 R >>', 2: b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
           3: b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources ' + kept + b' /Contents 4 0 R >>',
           4: stream(b'', typed_ops(40)), 5: gray_image(1700, 2200)}
    first = packed(old, (3,)) if page and how != 'packed' else assemble(old)
    before = int(first.rsplit(b'startxref\n', 1)[1].split()[0])
    scan = stream(b'', b'q 612 0 0 792 0 0 cm /Im1 Do Q ' + typed_ops(40, mode=3))
    new = {3: old[3].replace(b'4 0 R', b'10 0 R'), 10: scan} if page else {4: scan}
    new[11] = b'%d' % before
    if how == 'packed':
        out, places, head = first, {}, b'3 0 '
        for number, data in ((10, scan), (11, stream(b'/Type /ObjStm /N 1 /First %d' % len(head), head + new[3])), (12, None)):
            places[number] = len(out)  # the last one: their places, the page's first
            out += b'%d 0 obj\n' % number + (data or stream(
                b'/Type /XRef /Size 13 /W [1 4 1] /Index [3 1 10 3] /Root 1 0 R /Prev %d' % before,
                struct.pack('>BIB', 2, 11, 0) + b''.join(struct.pack('>BIB', 1, place, 0) for place in places.values())))
            out += b'\nendobj\n'
        return out + b'startxref\n%d\n%%%%EOF\n' % places[12]
    out, rows, catalog = first, b'', first.index(b'1 0 obj')
    for number, data in new.items():
        rows += b'%s %s\n' % (b'%d.0' % number if how == 'header' else b'%d' % number, b'1.0' if how == 'count' else b'1')
        rows += (b'%010d  00000 n\n' if how == 'entry' else b'%010d 00000 n \n') % (catalog if how == 'place' else len(out))
        out += b'%d 0 obj\n' % number + data + b'\nendobj\n'
    named = b'11 0 R' if how == 'before' else b'%d' % (before + 60 if how == 'chain' else before)
    if how == 'hybrid':
        named += b' /XRefStm %d' % len(first)
    return out + b'xref\n' + rows + b'trailer\n<< /Size 12 /Root 1 0 R /Prev ' + named + \
        b' >>\nstartxref\n%d\n%%%%EOF\n' % len(out)


def stream(dictionary: bytes, data: bytes) -> bytes:
    return b'<< ' + dictionary + b' /Length %d >>\nstream\n' % len(data) + data + b'\nendstream'


def gray_image(width: int, height: int, extra: bytes = b'') -> bytes:
    """An image XObject of ``width`` x ``height`` gray pixels, Flate-compressed (all white: its pixels are never read
    by the check, only its dictionary)."""
    data = zlib.compress(b'\xff' * (width * height))
    return stream(b'/Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceGray /BitsPerComponent 8 '
                  b'/Filter /FlateDecode ' % (width, height) + extra, data)


def one_page(content: bytes, resources: bytes = b'<< >>', *, page_extra: bytes = b'',
             objects: dict = None, media: bytes = b'[0 0 612 792]') -> bytes:
    """One crafted page (object 3) with ``content`` (object 4) and ``resources``; ``objects``: more, from 5."""
    found = {1: b'<< /Type /Catalog /Pages 2 0 R >>', 2: b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
             3: b'<< /Type /Page /Parent 2 0 R /MediaBox ' + media + b' /Resources ' + resources +
                b' /Contents 4 0 R ' + page_extra + b' >>',
             4: stream(b'', content)}
    found.update(objects or {})
    return assemble(found)


HELVETICA = b'/Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >>'


def typed_ops(lines: int = 40, *, mode: int = 0, top: int = 738, gs: bytes = b'') -> bytes:
    """Content operators for ``lines`` typed lines (Helvetica 10 on 12 points, from (54, ``top``)) in render mode
    ``mode``, under the graphics state named ``gs`` when one is given (resources: HELVETICA, and gs's ExtGState)."""
    shown = b''.join(b'(%s) Tj T* ' % line.encode() for line in text_lines(lines))
    text = b'BT /F1 10 Tf 12 TL %d Tr 54 %d Td ' % (mode, top) + shown + b'ET'
    return b'q /' + gs + b' gs ' + text + b' Q' if gs else text


def washed(alpha: float, *, typed_before: int = 0, typed_after: int = 0) -> bytes:
    """A full-page scan painted at the fill alpha ``alpha`` (an ExtGState /ca: a watermark, or a faded picture), with
    ``typed_before`` typed lines painted before it (under it) and ``typed_after`` after it (over it)."""
    content = ((typed_ops(typed_before) + b' ' if typed_before else b'') + b'q /G0 gs 612 0 0 792 0 0 cm /Im1 Do Q'
               + (b' ' + typed_ops(typed_after) if typed_after else b''))
    resources = (b'<< /XObject << /Im1 5 0 R >> ' + HELVETICA + b' /ExtGState << /G0 << /Type /ExtGState /ca '
                 + repr(float(alpha)).encode() + b' >> >> >>')
    return one_page(content, resources, objects={5: gray_image(2550, 3300)})


def clear_layer(alpha: float = 0.0, *, mode: int = 0, scan: bool = True, lines: int = 40) -> bytes:
    """``lines`` typed lines shown in render mode ``mode`` at the fill and stroke alpha ``alpha`` (an ExtGState /ca and
    /CA) - at 0, a text layer nobody sees, as some scanners write one instead of render mode 3 - over a full-page scan
    (``scan``) or on a page of its own."""
    content = (b'q 612 0 0 792 0 0 cm /Im1 Do Q ' if scan else b'') + typed_ops(lines, mode=mode, gs=b'G0')
    alpha_ = repr(float(alpha)).encode()
    resources = (b'<< /XObject << /Im1 5 0 R >> ' + HELVETICA + b' /ExtGState << /G0 << /Type /ExtGState /ca ' + alpha_
                 + b' /CA ' + alpha_ + b' >> >> >>')
    return one_page(content, resources, objects={5: gray_image(2550, 3300)})


def clipped(clip: bytes, *, placed: bytes = b'612 0 0 792 0 0', pixels=(2550, 3300), typed: int = 0) -> bytes:
    """``typed`` typed lines, then a picture placed by ``placed`` (a cm's six numbers) under the clip the operators
    ``clip`` build and set, inside q ... Q - a cropped picture as a word processor writes one: at its full size, clipped
    to the crop (refutation D976)."""
    content = (typed_ops(typed) + b' ' if typed else b'') + b'q ' + clip + b' ' + placed + b' cm /Im1 Do Q'
    return one_page(content, b'<< /XObject << /Im1 5 0 R >> ' + HELVETICA + b' >>', objects={5: gray_image(*pixels)})


def cropped_form(bbox: bytes = b'[300 300 400 400]', *, typed: int = 0) -> bytes:
    """A full-page picture inside a Form XObject whose /BBox (form space; an identity /Matrix) crops it."""
    content = (typed_ops(typed) + b' ' if typed else b'') + b'q /Fm1 Do Q'
    return one_page(content, b'<< /XObject << /Fm1 5 0 R >> ' + HELVETICA + b' >>', objects={
        5: stream(b'/Type /XObject /Subtype /Form /BBox ' + bbox + b' /Resources << /XObject << /Im1 6 0 R >> >>',
                  b'612 0 0 792 0 0 cm /Im1 Do'),
        6: gray_image(2550, 3300)})


def stencil_image(width: int, height: int) -> bytes:
    """A 1-bit stencil mask (/ImageMask true) of ``width`` x ``height`` pixels, Flate-compressed: a mixed-raster scan's
    text layer."""
    row = (width + 7) // 8
    return stream(b'/Type /XObject /Subtype /Image /Width %d /Height %d /ImageMask true /BitsPerComponent 1 '
                  b'/Filter /FlateDecode ' % (width, height), zlib.compress(b'\x00' * (row * height)))


def mixed_raster(*, mask_first: bool = False) -> bytes:
    """A mixed-raster ("compact PDF") scan page: a full-page 850x1100 background (100 dpi) and a full-page 2550x3300
    stencil text layer (300 dpi) - in either order."""
    background, mask = b'q 612 0 0 792 0 0 cm /Bg Do Q', b'q 0 g 612 0 0 792 0 0 cm /Fg Do Q'
    content = mask + b' ' + background if mask_first else background + b' ' + mask
    return one_page(content, b'<< /XObject << /Bg 5 0 R /Fg 6 0 R >> >>',
                    objects={5: gray_image(850, 1100), 6: stencil_image(2550, 3300)})


def overlaid(*, alpha: float = None) -> bytes:
    """A faxed 100-dpi scan (850 x 1100 on Letter), then a sharp full-page 2550 x 3300 overlay over it - a
    records-release "COPY" mark - with a soft mask of its own, or painted at the fill alpha ``alpha`` (D983)."""
    if alpha is None:
        return one_page(b'q 612 0 0 792 0 0 cm /Im1 Do Q q 612 0 0 792 0 0 cm /Ov Do Q',
                        b'<< /XObject << /Im1 5 0 R /Ov 6 0 R >> >>', objects={
                            5: gray_image(850, 1100), 6: gray_image(2550, 3300, b'/SMask 7 0 R '),
                            7: gray_image(2550, 3300)})
    return one_page(b'q 612 0 0 792 0 0 cm /Im1 Do Q q /G0 gs 612 0 0 792 0 0 cm /Ov Do Q',
                    b'<< /XObject << /Im1 5 0 R /Ov 6 0 R >> /ExtGState << /G0 << /Type /ExtGState /ca '
                    + repr(float(alpha)).encode() + b' >> >> >>', objects={5: gray_image(850, 1100),
                                                                          6: gray_image(2550, 3300)})


def form_with_matrix(width: int = 2550, height: int = 3300) -> bytes:
    """A scan inside a Form XObject whose /Matrix scales the unit square to the page: the page paints only the form."""
    return one_page(b'q /Fm1 Do Q', b'<< /XObject << /Fm1 5 0 R >> >>', objects={
        5: stream(b'/Type /XObject /Subtype /Form /BBox [0 0 1 1] /Matrix [612 0 0 792 0 0] '
                  b'/Resources << /XObject << /Im1 6 0 R >> >>', b'/Im1 Do'),
        6: gray_image(width, height)})


def inline_image(width: int = 85, height: int = 110) -> bytes:
    """A whole-page inline image (BI ... ID ... EI), hex-encoded: 85 x 110 pixels on Letter is about 10 dpi."""
    data = (b'ff' * (width * height)) + b'>'
    return one_page(b'q 612 0 0 792 0 0 cm BI /W %d /H %d /BPC 8 /CS /G /F /AHx ID ' % (width, height) + data +
                    b' EI Q')


def inline_image_without_resources(width: int = 85, height: int = 110) -> bytes:
    """The same, on a page with no /Resources at all (pypdf's extraction never reads such a page)."""
    data = (b'ff' * (width * height)) + b'>'
    found = {1: b'<< /Type /Catalog /Pages 2 0 R >>', 2: b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
             3: b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>',
             4: stream(b'', b'q 612 0 0 792 0 0 cm BI /W %d /H %d /BPC 8 /CS /G /F /AHx ID ' % (width, height) + data
                       + b' EI Q')}
    return assemble(found)


def form_without_resources(resources: bytes = b'', *, cyclic: bool = False, width: int = 425,
                           height: int = 550) -> bytes:
    """A whole-page inline image (50 dpi on Letter) inside a Form XObject with no /Resources (``resources`` b'') or
    the ones given (b'/Resources << >> ', empty) - a form pypdf's extraction never reads, so it calls no visitor there
    (refutation D976); ``cyclic``: the form paints itself first (it inherits the page's resources, which name it)."""
    inline = (b'q 612 0 0 792 0 0 cm BI /W %d /H %d /BPC 8 /CS /G /F /AHx ID ' % (width, height)
              + b'ff' * (width * height) + b'> EI Q')
    return one_page(b'q /Fm1 Do Q', b'<< /XObject << /Fm1 5 0 R >> >>', objects={
        5: stream(b'/Type /XObject /Subtype /Form /BBox [0 0 612 792] ' + resources,
                  (b'/Fm1 Do ' if cyclic else b'') + inline)})


def merged(data: bytes, degrees: float) -> bytes:
    """The first page of ``data`` merged onto a blank Letter page, turned ``degrees`` about its centre, by pypdf's own
    PageObject.merge_transformed_page - which writes the merged content's clip (its crop box) inside the turn, as a
    deskew or an imposition tool writes one (the second refutation, D983)."""
    from pypdf import PageObject, PdfReader, PdfWriter, Transformation

    source = PdfReader(io.BytesIO(data)).pages[0]
    page = PageObject.create_blank_page(width=LETTER[0], height=LETTER[1])
    page.merge_transformed_page(source, Transformation().translate(-306, -396).rotate(degrees).translate(306, 396))
    writer = PdfWriter()
    writer.add_page(page)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def turned_form(degrees: float, pixels=(2550, 3300)) -> bytes:
    """A full-page scan kept in a Form XObject (/BBox the page, no /Matrix) and placed under a cm turned ``degrees``
    about the page's centre, as \\includegraphics[angle=...] or an imposition tool places a page (D983)."""
    turn = math.radians(degrees)
    a, b, c, d = math.cos(turn), math.sin(turn), -math.sin(turn), math.cos(turn)
    e, f = 306 - (a * 306 + c * 396), 396 - (b * 306 + d * 396)
    return one_page(b'q %.6f %.6f %.6f %.6f %.4f %.4f cm /Fm1 Do Q' % (a, b, c, d, e, f),
                    b'<< /XObject << /Fm1 5 0 R >> >>', objects={
                        5: stream(b'/Type /XObject /Subtype /Form /BBox [0 0 612 792] '
                                  b'/Resources << /XObject << /Im1 6 0 R >> >>', b'q 612 0 0 792 0 0 cm /Im1 Do Q'),
                        6: gray_image(*pixels)})


MARKER = (b'0 -3 m 1.6569 -3 3 -1.6569 3 0 c 3 1.6569 1.6569 3 0 3 c -1.6569 3 -3 1.6569 -3 0 c -3 -1.6569 -1.6569 -3 '
          b'0 -3 c h B')  # a round marker, as a plotting library writes one


def marker_chart(points: int) -> bytes:
    """A one-page chart of ``points`` points, each drawn as '1 0 0 1 dx dy cm /M0 Do' of one marker form with a /BBox
    and no /Resources - as matplotlib's PDF backend writes markers - with its axis words in Helvetica (the second
    refutation, D983: a 30-day sensor trace read every 5 minutes is 8,640 points)."""
    labels = (b'BT /F1 10 Tf 72 40 Td (Glucose by day: a made-up sensor trace) Tj ET '
              b'BT /F1 9 Tf 60 90 Td (40) Tj 0 120 Td (100) Tj 0 120 Td (160) Tj 0 120 Td (220) Tj ET ')
    body, last = [b'q 85 80 470 620 re W n q'], (0.0, 0.0)
    for index in range(points):
        x, y = 86 + 468 * index / max(points - 1, 1), 90 + 600 * ((index * 7919) % 1000) / 1000
        body.append(b'1 0 0 1 %.4f %.4f cm /M0 Do' % (x - last[0], y - last[1]))
        last = (x, y)
    body.append(b'Q Q')
    return one_page(labels + b'\n'.join(body), b'<< ' + HELVETICA + b' /XObject << /M0 5 0 R >> >>',
                    objects={5: stream(b'/Type /XObject /Subtype /Form /BBox [-4.5 -4.5 4.5 4.5]', MARKER)})


def broken_form(kind: str) -> bytes:
    """A typed page (40 lines) and one form with no /Resources whose own content cannot be read - pypdf skips it and
    reads the page (D983): ``kind`` 'filter' (an unknown /Filter), 'dictionary' (a form that is no stream) or 'inline'
    (an inline image cut off after ID)."""
    form = {'filter': stream(b'/Type /XObject /Subtype /Form /BBox [0 0 100 100] /Filter /NoSuchDecode',
                             b'0 0 m 9 9 l S'),
            'dictionary': b'<< /Type /XObject /Subtype /Form /BBox [0 0 100 100] >>',
            'inline': stream(b'/Type /XObject /Subtype /Form /BBox [0 0 100 100]',
                             b'0 0 m 9 9 l S BI /W 4 /H 4 /BPC 8 /CS /G ID \x00\x01')}[kind]
    return one_page(typed_ops(40) + b' q /Fm1 Do Q', b'<< /XObject << /Fm1 5 0 R >> ' + HELVETICA + b' >>',
                    objects={5: form})


def unread_form(kind: str = 'short', *, placed=(b'',), box: bytes = b'/BBox [0 0 612 792] ', resources: bool = True,
                inside: bool = False, then: bool = False, lines: int = 5, called: bytes = b'/Form', **page) -> bytes:
    """A page of ``lines`` typed lines and, after them, a form that holds a scan of the page with a scanner's hidden text
    over it and cannot be read (release 5.2, R52-5): pypdf leaves the form out and reads the page on. ``kind``: 'short'
    (its stream's filter by the short name /Fl, which PDF keeps for inline images: pypdf read it until its version 7),
    'unknown' (a filter there is none of), 'cut' (an inline image cut off after ID), 'font' (its font's map to Unicode
    writes 65,536 characters one by one, past the limit of pypdf 7), 'dictionary' (a form that is no stream), or 'read'
    (the control: nothing wrong). ``placed``: what stands before each painting of it (a cm, a clip); ``box``: its /BBox;
    ``resources``: whether it names its own (else the page's are its); ``inside``: painted by another form, which can be
    read; ``then``: a form as large as the page, which can be read, is painted after it; ``called``: its /Subtype (object
    10 is /Form, object 11 is 792); ``page``: more of one_page."""
    font = b'/Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica /ToUnicode 8 0 R >> >>'
    both = (b'<< /XObject << /Im1 7 0 R /Fm1 5 0 R /Fm2 6 0 R /Fm3 9 0 R >> ' +
            (font if kind == 'font' else HELVETICA) + b' >>')
    content = b'q 612 0 0 792 0 0 cm /Im1 Do Q ' + typed_ops(40, mode=3)
    if kind == 'cut':
        content += b' BI /W 4 /H 4 /BPC 8 /CS /G ID \x00\x01'
    dictionary = b'/Type /XObject /Subtype ' + called + b' ' + box + (b'/Resources ' + both if resources else b'')
    named = {'short': b' /Filter /Fl', 'unknown': b' /Filter /NoSuchDecode'}.get(kind, b' /Filter /FlateDecode')
    paints = b' '.join(b'q ' + before + (b' /Fm2' if inside else b' /Fm1') + b' Do Q' for before in placed)
    paints += b' q /Fm3 Do Q' if then else b''
    codes = b''.join(b'<%04X> <%04X>\r\n' % (code, code) for code in range(65536))
    return one_page(typed_ops(lines) + b' ' + paints, both.replace(font, HELVETICA), objects={
        5: (b'<< ' + dictionary + b' >>' if kind == 'dictionary' else
            stream(dictionary + named, zlib.compress(content))),
        6: stream(b'/Type /XObject /Subtype /Form /BBox [0 0 612 792] /Resources ' + both, b'q /Fm1 Do Q'),
        7: gray_image(1700, 2200),
        8: stream(b'/Filter /FlateDecode', zlib.compress(
            b'begincmap 1 begincodespacerange <0000> <FFFF> endcodespacerange 65536 beginbfchar\n' + codes +
            b'endbfchar endcmap')),
        9: stream(b'/Type /XObject /Subtype /Form /BBox [0 0 612 792] /Resources ' + both, b'9 9 m 99 99 l S'),
        10: b'/Form', 11: b'792'}, **page)


def cyclic_forms() -> bytes:
    """Two forms that paint each other, and a scan beside them."""
    return one_page(b'q /Fm1 Do Q q 612 0 0 792 0 0 cm /Im1 Do Q',
                    b'<< /XObject << /Fm1 5 0 R /Im1 7 0 R >> >>', objects={
                        5: stream(b'/Type /XObject /Subtype /Form /BBox [0 0 612 792] '
                                  b'/Resources << /XObject << /Fm2 6 0 R >> >>', b'/Fm2 Do'),
                        6: stream(b'/Type /XObject /Subtype /Form /BBox [0 0 612 792] '
                                  b'/Resources << /XObject << /Fm1 5 0 R >> >>', b'/Fm1 Do'),
                        7: gray_image(2550, 3300)})


def broken_numbers() -> list:
    """Crafted pages, each of which a careless reader could crash on or store NaN from: (name, bytes)."""
    helvetica = b'/Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >>'
    font = b'<< ' + helvetica + b' >>'
    image = b'<< /XObject << /Im1 5 0 R >> >>'
    both = b'<< /XObject << /Im1 5 0 R >> ' + helvetica + b' >>'
    words = b'BT /F1 10 Tf 72 700 Td (' + PLANTED.encode() + b' words of a made-up note) Tj ET'
    return [
        ('infinite matrix', one_page(b'q 1e999 0 0 1e999 0 0 cm /Im1 Do Q ' + words, both,
                                     objects={5: gray_image(100, 100)})),
        ('nan words', one_page(b'q nan 0 0 nan 0 0 cm /Im1 Do Q', image, objects={5: gray_image(100, 100)})),
        ('huge widths', one_page(b'q 612 0 0 792 0 0 cm /Im1 Do Q', image, objects={
            5: gray_image(10, 10).replace(b'/Width 10 /Height 10', b'/Width 2147483648 /Height 2147483648')})),
        ('zero page box', one_page(words, font, media=b'[0 0 0 0]')),
        ('missing resources', one_page(b'q 612 0 0 792 0 0 cm /Im1 Do Q /Fm9 Do ' + words, b'<< >>')),
        ('non-numeric render mode', one_page(b'BT /F1 10 Tf /Three Tr 72 700 Td (abc) Tj (' + PLANTED.encode() +
                                             b') Tj ET', font)),
        ('rotate a name', one_page(words, font, page_extra=b'/Rotate /Ninety')),
        ('rotate 45', one_page(words, font, page_extra=b'/Rotate 45')),
        ('rotate infinite', one_page(words, font, page_extra=b'/Rotate 1e999')),
        ('user unit text', one_page(b'q 612 0 0 792 0 0 cm /Im1 Do Q', image, page_extra=b'/UserUnit (big)',
                                    objects={5: gray_image(1700, 2200)})),
        ('user unit zero', one_page(b'q 612 0 0 792 0 0 cm /Im1 Do Q', image, page_extra=b'/UserUnit 0',
                                    objects={5: gray_image(1700, 2200)})),
        ('short operands', one_page(b'q 1 0 cm Tr Tf Do Tj TJ BT ET Q gs', b'<< /ExtGState << /G 7 >> >>')),
        ('wrong types', one_page(b'BT /F1 10 Tf [1 (x) /N 2] TJ 3 (y) 4 " ET q [1 2] cm (s) Do /G gs Q', font)),
        ('deep saves', one_page(b'q ' * 5000 + b'0 0 m 1 1 l S ' + b'Q ' * 5000)),
        ('finite numbers past a float', one_page(b'q 1e300 0 0 1e300 0 0 cm 1e300 0 0 1e300 0 0 cm /Im1 Do Q ' + words,
                                                 both, objects={5: gray_image(100, 100)})),
        ('integers past pypdf\'s number limit', one_page(b'q 612 0 0 792 0 0 cm /Im1 Do Q', image,
                                           page_extra=b'/Rotate 1' + b'0' * 320, objects={
                                               5: gray_image(10, 10).replace(b'/Width 10', b'/Width 1' + b'0' * 320)})),
        ('cyclic forms', cyclic_forms()),
    ]


def planted_everywhere() -> bytes:
    """A form-field value, a field name, a font name, an XObject name, an annotation's words and the document's title
    all holding PLANTED, over a scan and typed words."""
    word = PLANTED.encode()
    font = b'/F' + word + b' << /Type /Font /Subtype /Type1 /BaseFont /' + word + b' >>'
    content = (b'q 612 0 0 792 0 0 cm /' + word + b' Do Q BT /F' + word + b' 10 Tf 72 700 Td (' + word +
               b' typed words) Tj ET')
    found = {1: b'<< /Type /Catalog /Pages 2 0 R /AcroForm << /Fields [6 0 R] >> >>',
             2: b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
             3: b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << ' + font +
                b' >> /XObject << /' + word + b' 5 0 R >> >> /Contents 4 0 R /Annots [6 0 R 7 0 R] >>',
             4: stream(b'', content),
             5: gray_image(1275, 1650),
             6: b'<< /Type /Annot /Subtype /Widget /FT /Tx /T (' + word + b') /V (' + word + b') /Rect [100 100 300 '
                b'120] /P 3 0 R >>',
             7: b'<< /Type /Annot /Subtype /Text /Contents (' + word + b') /Rect [10 10 20 20] >>',
             8: b'<< /Title (' + word + b') /Author (' + word + b') >>'}
    return assemble(found, info=8)
