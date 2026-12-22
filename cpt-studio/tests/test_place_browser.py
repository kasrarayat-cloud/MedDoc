"""Release 5.1 (R51-3, R51-4) in real Chromium: a quote of a scanned page is marked where the second reading of the page
image found it. A made-up document - a typed cover, a scan with a fax line as its one line of real text (the live defect's
shape), and a scan whose page carries /Rotate 90 and is shown upright - is drawn by the real page (the dev preview
server's shell, app.js, styles.css; tests/frontend/place_browser.cjs drives it) with its code line served as the contract
says: page_note.reads, and page_note.places beside it. Each quoted line's true place is known from the drawing that made
the scan (its ink, in thousandths of the page as shown), and what is judged is measured, not styled:
  the box lies on its page at the place given, 4 thousandths wider on each side and a pixel inside the page at least, at
  100% and 200%, after a new window width, on a phone, on the turned page and on a page drawn only after the quote was
  chosen, and is brought into view by the choice - across too, at 200%;
  what is painted, read from two pictures of the same part of the screen with the box and without it, is that box (its
  outline a pixel around it) and nothing beyond; the quoted line's own ink, and no other line's, is inside; no ink is
  lighter for it and over the place itself lies only the light fill (it covers no word); its outline stands out from the
  paper, and ink from the outline, in forced colours too;
  a press there meets the page; the note says whose the mark is; the fax line, whose words the page's text holds, keeps
  today's mark though a place came with it; another quote, one with no place and a new coding review take the box away.
Firefox and Safari do not run on this host. It is skipped where node or Playwright is not installed, the reason beginning
'no Playwright at'. Synthetic data only; nothing beyond 127.0.0.1."""
from __future__ import annotations

import io
import json
import math
import os
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from tests.support import pdf_corpus

ROOT = Path(settings.BASE_DIR)
DRIVER = ROOT / 'tests' / 'frontend' / 'place_browser.cjs'
PIXELS = (1700, 2200)  # letter at 200 dots an inch
PAPER, INK = 244, 20  # a scanner's paper is not quite white, nor its ink quite black
FAX = 'From: Made-up Clinic 555-0100  To: Made-up Billing 555-0199  12/01/2026 09:14  Page 2 of 3  Released copy only'
SIGNED = 'Signed: R. Madeup, MD, 12/01/2026'
MARGIN = 'The distal margin was inked blue.'
CORNER = '2 / 3'
PAD = 4  # thousandths of the page the box is wider than the place, on each side
NOTE = ('Marked on page {}, where the second reading of the page image found this quote. The mark is that reading\'s, '
        'not a match to the file.')
NOT_THERE = 'These exact words are not in the searchable words of page 2, so nothing is marked. Page 2 is shown.'
# run -> (the quote chosen, whether the choice itself must bring the box into view)
PLACED = {'turned': (2, True), 'turned, 200%': (2, False), 'upright, 200%': (1, True), 'upright': (1, False),
          'upright, a narrower window': (1, False), 'corner': (3, True), 'forced colours': (1, True),
          'forced colours, dark': (1, False), 'phone': (1, True)}
ZOOM = {'turned, 200%': '200%', 'upright, 200%': '200%'}


def scanned(*, quoted, at, corner=False):
    """(picture, the ink of the quoted line, the ink of the corner's word): a page of made-up prose as a scanner's gray
    picture, ``quoted`` drawn on a line of its own from the pixel ``at``; each ink as [left, top, right, bottom], in
    thousandths of the page (fractions kept), read from the pixels drawn."""
    from PIL import Image, ImageDraw, ImageFont
    import reportlab

    font = ImageFont.truetype(str(Path(reportlab.__file__).parent / 'fonts' / 'Vera.ttf'), 30)
    picture = Image.new('L', PIXELS, PAPER)
    draw = ImageDraw.Draw(picture)
    inks = []
    for words, start in [(quoted, at), *([(CORNER, (1628, 2163))] if corner else [])]:
        alone = Image.new('L', PIXELS, 0)
        ImageDraw.Draw(alone).text(start, words, font=font, fill=255)
        left, top, right, bottom = alone.point(lambda value: 255 if value > 127 else 0).getbbox()
        inks.append([left * 1000 / PIXELS[0], top * 1000 / PIXELS[1], right * 1000 / PIXELS[0], bottom * 1000 / PIXELS[1]])
        draw.text(start, words, font=font, fill=INK)
    for index, words in enumerate(pdf_corpus.text_lines(38)):  # the other lines, the quoted one's left free
        top = 160 + index * 52
        if abs(top - at[1]) >= 52:
            draw.text((170, top), words[:78], font=font, fill=INK)
    return picture, inks


def page_of(picture, *, header='', turned=False) -> bytes:
    """One PDF page that is ``picture`` and nothing else but ``header``, a line of real text at its top edge. ``turned``:
    the page box lies on its side with the picture turned against it and /Rotate 90 set, so it is shown upright."""
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    width, height = (792, 612) if turned else (612, 792)
    out = io.BytesIO()
    page = canvas.Canvas(out, pagesize=(width, height))
    page.drawImage(ImageReader(picture.rotate(90, expand=True) if turned else picture), 0, 0, width, height)
    if header:
        page.setFont('Helvetica', 8)
        page.drawString(36, height - 20, header)
    page.showPage()
    page.save()
    return pdf_corpus.rotated(out.getvalue(), 90) if turned else out.getvalue()


def place(ink) -> list:
    """An ink as the second reading gives it: whole thousandths, around it."""
    return [math.floor(ink[0]), math.floor(ink[1]), math.ceil(ink[2]), math.ceil(ink[3])]


def luminance(colour) -> float:
    parts = [value / 255 for value in colour[:3]]
    linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in parts]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(one, other) -> float:
    """WCAG's contrast ratio of two colours."""
    low, high = sorted((luminance(one), luminance(other)))
    return (high + 0.05) / (low + 0.05)


def _playwright() -> str:
    return os.environ.get('CPT_VERIFY_PLAYWRIGHT') or '/opt/meddoc-pro/node_modules/playwright'  # as ops/walk.cjs reads it


def _port() -> int:
    if os.environ.get('CPT_STUDIO_PREVIEW_PORT'):
        return int(os.environ['CPT_STUDIO_PREVIEW_PORT'])
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


class PlaceBrowserTests(SimpleTestCase):
    """R51-4 at the pixel: the mark of a quote on a scan is where the reading said, and says whose it is."""

    def setUp(self):
        super().setUp()
        if shutil.which('node') is None:
            self.skipTest('no Playwright at any path: node is not installed')
        if not (Path(_playwright()) / 'package.json').exists():
            self.skipTest(f'no Playwright at {_playwright()}')

    def given(self, folder: Path) -> tuple:
        """(what the driver is given, the ink of each quote that has one)."""
        upright, (signed, corner) = scanned(quoted=SIGNED, at=(1010, 1512), corner=True)
        turned, (margin,) = scanned(quoted=MARGIN, at=(170, 1720))  # low on its page: seen only once the box is scrolled to
        pdf = folder / 'made-up-scan.pdf'
        pdf.write_bytes(pdf_corpus.joined(pdf_corpus.typed(40), page_of(upright, header=FAX), page_of(turned, turned=True)))
        inks = {1: signed, 2: margin, 3: corner}
        warning = {'kind': 'picture', 'pages': [2, 3], 'text': 'Made-up words of the server.'}
        return {'pdf': str(pdf), 'shots': str(folder),
                'quotes': [{'text': FAX, 'page': 2}, {'text': SIGNED, 'page': 2}, {'text': 'Blue ink on the distal margin.', 'page': 3},
                           {'text': CORNER, 'page': 2}, {'text': 'The proximal margin was inked black.', 'page': 2}],
                'reads': ['as_written', 'as_written', 'other_words', 'as_written', 'not_on_page'],
                'places': [[58, 17, 780, 28], place(signed), place(margin), place(corner), None],
                'check': {'state': 'checked', 'pages': 3, 'text': None, 'warnings': [warning]}}, inks

    def runs(self, folder: Path, given: dict) -> dict:
        port = _port()
        data = folder / 'given.json'
        data.write_text(json.dumps(given), encoding='utf-8')
        server = subprocess.Popen(['node', str(ROOT / 'ops' / 'dev_preview_server.cjs'), f'--port={port}'], cwd=ROOT,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):  # the preview answers once it listens
                try:
                    with socket.create_connection(('127.0.0.1', port), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.1)
            done = subprocess.run(['node', str(DRIVER), f'http://127.0.0.1:{port}', str(data)], cwd=ROOT, capture_output=True,
                                  text=True, timeout=600, check=False)
        finally:
            server.terminate()
            server.wait(timeout=10)
        lines = done.stdout.splitlines()
        self.assertIn('DONE', lines, done.stdout[-3000:] + done.stderr[-3000:])
        return {item['name']: item for item in (json.loads(line.split(' ', 1)[1]) for line in lines if line.startswith('RESULT '))}

    def test_the_mark_of_a_quote_on_a_scan_is_painted_at_the_place_the_reading_gave(self):
        with tempfile.TemporaryDirectory() as scratch:
            given, inks = self.given(Path(scratch))
            runs = self.runs(Path(scratch), given)
            self.assertEqual(sorted(runs), sorted([*PLACED, 'words found', 'no place', 'cleared']), 'a run is missing')
            for name, item in runs.items():
                self.assertEqual(item['errors'], [], name)
            for name, (index, brought) in PLACED.items():
                with self.subTest(run=name):
                    self.placed(runs[name], index, given, name)
                    self.painted(runs[name], inks[index], given['places'][index], brought)
        # never vacuous: the turned page is one pdf.js turns, and it was drawn only after its quote was chosen
        self.assertEqual((runs['turned'].get('rotate'), runs['turned']['drawnBefore']), (90, False))
        self.assertEqual(runs['upright'].get('rotate'), 0)
        wide, fit, narrow = (item['sheet'][2] - item['sheet'][0] if 'sheet' in item else 0
                             for item in (runs['upright, 200%'], runs['upright'], runs['upright, a narrower window']))
        self.assertGreater(wide, 1.9 * fit)
        self.assertLess(narrow, fit - 20)
        # the fax line's exact words are in the page's own text: today's mark, though a place was served with it
        words = runs['words found']
        self.assertEqual((words['boxes'], words['status'], words['pages'], words['count'], words['note']),
                         (0, 'marked', '2', '1', 'Marked on page 2.'))
        self.assertGreater(words['words'], 0)
        # a quote the reading did not find has no place: today's words, and the box of the quote before it is gone
        none = runs['no place']
        self.assertEqual((none['boxes'], none['words'], none['status'], none['pages'], none['count'], none['note']),
                         (0, 0, 'not_found', '', '0', NOT_THERE))
        gone = runs['cleared']
        self.assertEqual((gone['boxes'], gone['words'], gone['status'], gone['marked'], gone['note']), (0, 0, '', '', ''))

    def placed(self, item, index, given, name):
        """What the page says of the mark, and where the box lies on its page."""
        page = given['quotes'][index]['page']
        self.assertEqual((item['marked'], item['status'], item['pages'], item['count']), (f'L1#{index}', 'placed', str(page), '1'))
        self.assertEqual((item['boxes'], item['words']), (1, 0), 'one box, and no word marked')
        self.assertEqual(item['number'], page, 'the box is on the quote\'s page')
        self.assertEqual(item['note'], NOTE.format(page))
        self.assertEqual(item['read'], 'Second reading of the page image: on the page' + (' in other words.' if index == 2 else '.'))
        self.assertEqual(item['zoom'], ZOOM.get(name, '100%'))
        self.assertEqual((item['hidden'], item['hit']), ('true', 'the page'))
        left, top, right, bottom = item['sheet']
        spot, width, height = given['places'][index], right - left, bottom - top
        want = [left + max(1, (spot[0] - PAD) * width / 1000), top + max(1, (spot[1] - PAD) * height / 1000),
                right - max(1, (1000 - spot[2] - PAD) * width / 1000), bottom - max(1, (1000 - spot[3] - PAD) * height / 1000)]
        for side, got, wanted in zip(('left', 'top', 'right', 'bottom'), item['box'], want):
            self.assertAlmostEqual(got, wanted, delta=0.1, msg=f'the box\'s {side}')

    def painted(self, item, ink, spot, brought):
        """What the two pictures show: the box where the page says it is, around the quoted line's own ink. ``spot``: the
        place served."""
        from PIL import Image, ImageChops

        self.assertIn('with', item, 'the box is not on the screen')
        with Image.open(item['with']) as one, Image.open(item['without']) as other:
            shown, bare = one.convert('RGB'), other.convert('RGB')
        x, y, right, _bottom = item['clip']
        scale = shown.width / (right - x)  # device pixels a CSS pixel
        box, sheet, view = item['box'], item['sheet'], item['view']
        width, height = sheet[2] - sheet[0], sheet[3] - sheet[1]

        def on_page(edges):  # thousandths of the page as shown -> the screen's CSS pixels
            return [sheet[0] + edges[0] * width / 1000, sheet[1] + edges[1] * height / 1000,
                    sheet[0] + edges[2] * width / 1000, sheet[1] + edges[3] * height / 1000]

        def cut(edges, less=0):  # a part of the screen as the pictures' pixels, never past what was photographed
            return [max(0, round((edges[0] - x) * scale)) + less, max(0, round((edges[1] - y) * scale)) + less,
                    min(bare.width, round((edges[2] - x) * scale)) - less, min(bare.height, round((edges[3] - y) * scale)) - less]

        if brought:  # the choice itself brought the whole box into the viewer, and the viewer onto the screen
            for side in (0, 1):
                self.assertGreaterEqual(box[side], max(view[side], 0) - 0.5)
                self.assertLessEqual(box[side + 2], min(view[side + 2], item['screen'][side]) + 0.5)
        # the paint is the box's and nothing else's: its outline straddles its edge, a CSS pixel to each side
        changed = ImageChops.difference(shown, bare).convert('L').point(lambda value: 255 if value > 3 else 0).getbbox()
        self.assertIsNotNone(changed, 'nothing is painted')
        for got, wanted in zip([x + changed[0] / scale, y + changed[1] / scale, x + changed[2] / scale, y + changed[3] / scale], box):
            self.assertAlmostEqual(got, wanted, delta=1.5)
        # the ink inside it is the quoted line's, all of it and no other's: the page is drawn where the place says
        inside = cut(box)
        dark = bare.crop(inside).convert('L').point(lambda value: 255 if value < 128 else 0)
        found = dark.getbbox()
        self.assertIsNotNone(found, 'no word is inside the box')
        for got, wanted in zip([box[0] + found[0] / scale, box[1] + found[1] / scale, box[0] + found[2] / scale, box[1] + found[3] / scale],
                               on_page(ink)):
            self.assertAlmostEqual(got, wanted, delta=1.5)
        # it covers no word: every inked pixel is as dark as it was
        covered = [1 for was, now, inked in zip(bare.crop(inside).getdata(), shown.crop(inside).getdata(), dark.getdata())
                   if inked and any(new > old + 3 for new, old in zip(now, was))]
        self.assertEqual(len(covered), 0, 'the box is painted over the words')
        # over the place itself, as the reading gave it, only the light fill: seen on the paper, and words read on it (a
        # device pixel left out at its edge, where the browser rounds)
        own = cut(on_page(spot), less=1)
        ground = [(was, now) for was, now in zip(bare.crop(own).getdata(), shown.crop(own).getdata()) if min(was) >= PAPER - 6]
        self.assertGreater(len(ground), 50)
        paper, fill = sorted(ground)[len(ground) // 2]
        self.assertGreaterEqual(contrast(fill, (INK, INK, INK)), 7)
        self.assertGreaterEqual(max(abs(new - old) for new, old in zip(fill, paper)), 20, f'the fill {fill} on the paper {paper}')
        self.assertLess(max(contrast(now, paper) for _was, now in ground), 1.5, 'the outline lies over the place itself')
        # the outline, looked for within 1.5 CSS pixels of each edge all along it: it stands out from the paper, and a word
        # of another line that it crosses is still read on it (WCAG 1.4.11's 3:1, both ways)
        near, off = round(1.5 * scale), round(3 * scale)
        left, top, right, bottom = inside
        reach = range(-near, near + 1)
        for side, lines in {'left': [[(left + step, at) for step in reach] for at in range(top + off, bottom - off)],
                            'right': [[(right - 1 + step, at) for step in reach] for at in range(top + off, bottom - off)],
                            'top': [[(at, top + step) for step in reach] for at in range(left + off, right - off)],
                            'bottom': [[(at, bottom - 1 + step) for step in reach] for at in range(left + off, right - off)]}.items():
            drawn = []
            for line in lines:  # its paper alone, where no letter of a line is
                bare_paper = [point for point in line if 0 <= point[0] < bare.width and 0 <= point[1] < bare.height
                              and min(bare.getpixel(point)) >= PAPER - 6]
                if len(bare_paper) >= near:
                    drawn.append(max((shown.getpixel(point) for point in bare_paper), key=lambda colour: contrast(colour, paper)))
            self.assertGreater(len(drawn), len(lines) / 2, f'the outline on the {side}')
            self.assertGreaterEqual(min(contrast(colour, paper) for colour in drawn), 3, f'the outline on the {side}')
            self.assertGreaterEqual(min(contrast(colour, (INK, INK, INK)) for colour in drawn), 3, f'the outline on the {side}')
