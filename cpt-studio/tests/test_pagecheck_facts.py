"""Release 4.5's page check, the bounded parse (studio.pagecheck.facts) over made-up PDFs (tests/support/pdf_corpus.py),
each through the real bounded child: every kind with its negative controls (a photo grid, a letterhead under real text,
a landscape table, a text-only page, a blank page); a scan inside a Form XObject with a /Matrix, an inline image (on a
page with resources and on one without), scan strips, a scanner's hidden text in render mode 3, text painted under the
picture, a fax header over a scan, an upright scan with /Rotate 90; an encrypted file, a file that is not a PDF, more
than 200 pages; crafted bytes (infinite and NaN numbers, 2^31 widths, a zero page box, cyclic forms, missing resources, a
non-numeric Tr, /Rotate and /UserUnit of the wrong kind) - never raising, every number finite, and a word planted in the
file never in the facts or in anything either process writes to its log, stdout or stderr; the time and memory limits,
the soft deadline, and the turn shared with the date stage (dates._TEXT_TURN). The PDFs that other tests already build
are checked too (calibration: their expected kinds are pinned here). Synthetic files only; no network, no database.
The repair of the page-warnings refutation (D976) adds, each with the refutation's own input: a picture of a page inside
margins and pasted into a Word file, a see-through picture (a soft mask, a faded one, a watermark, alpha 0), a text
layer at alpha 0, a cropped picture (rectangular clips, a form's /BBox, clips that are not known rectangles), a form
pypdf never reads, a mixed-raster scan in either order, a typed letter with a small recognized layer, a typed page on a
letterhead picture beside header bands and stamps, and a stamp up the margin of an upright scan. The repair of the
second refutation (D983) adds, each with its own input: clips that are not upright rectangles (turned, curved, two
columns, glyphs, a corner 0.001 pt off) and pypdf's own merge_transformed_page turned half a degree, a scan in a form
under a turned cm; a typed line in a scan's body; sparse text layers beside header and footer bands; pages with no text
(legal, A4, half-letter, a screenshot, tiles); a chart of thousands of marker forms and forms that cannot be read; a
see-through overlay on a faxed scan; a lab page with turned column heads; a signature page on a see-through template.

Calibration, measured on this corpus (the thresholds are pinned in tests/test_pagecheck_rules.py): a full-page scan
covers 1.0 of its page; drawn inside margins it covers 0.802 at 36 pt, 0.626 at 72 pt (Word's 1-inch margins, the
refutation's HIGH finding: 0.0 under the first thresholds), 0.550 at 89 pt and 0.545 at 90 pt, so it is a picture up to
89 pt margins (COVER_AREA 0.55); a Letter scan pasted into a Word file covers 0.626 (Normal and Moderate margins) and
0.772 (Narrow), an A4 one 0.612 and 0.756; on a page with no text but a scrap (under DRAWN_CHARS outside the bands)
any images over BARE_AREA 0.25 cover it (D983): a landscape phone photo of a page pasted there 0.339 to 0.451, a page
pasted inside 2-inch margins 0.300 (cover 0.0), a legal scan pasted 0.526 - with an 18-character received stamp too -,
2 x 2 tiles 1.0; a half-page figure beside its caption 0.50 (not covering), a 60% one 0.60 (covering); scans at
2550x3300, 1700x2200 and 1275x1650 pixels on Letter read
300, 200 and 150 dpi (not low), 1240x1604 reads 145.8 (low), the API's 952x1232 page picture 112; a fax header over a
scan is 35 characters (picture), a scanner's hidden text 1,836 (hidden_text), a letterhead page 2,282 visible characters
over a covering picture (nothing), a photo grid 0.0 cover; drawn text is flagged from 1,000 path paints (999 is not).
The repair's thresholds: a line 63 points from the top or bottom edge of Letter is in the edge band, at 64 it is body
(EDGE_BAND 0.08); a covered page's body of 18 to 46 characters (stamps) leaves it surely a picture, and from 50 (65, a
56-character e-signature line, the three typed lines on a letterhead picture: STAMP_CHARS 50) it may be one, in soft
words, under 200 characters outside the bands (PICTURE_CHARS; D983); its typed letter reads 112 hidden of 1,482
characters (under its body's 1,327: not hidden_text), while 148 hidden beside 232 band characters are; its margin
stamp is left out of the turn (39 characters, turn 0), an upright header is not; a mixed-raster page reads 300 dpi in
both orders, a faxed scan under a sharp see-through overlay its own 100. The full record: the calibration's own
results, outside the tree.
"""
import ast
import contextlib
import json
import logging
import math
import os
import tempfile
import threading
import time
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase, override_settings

from studio import bounded, dates
from studio import pagecheck as pc
from tests import test_bulk_refute1 as refute1
from tests import test_bulk_refute2 as refute2
from tests.support import bulk as bulk_support
from tests.support import pdf_corpus as corpus

SHA = 'c' * 64
ROOT = Path(__file__).resolve().parent.parent


def checked(data, **limits):
    """facts() and the record made of it, with the warnings as {kind: pages}."""
    raw = pc.facts(data, **limits)
    made = pc.record(raw, SHA)
    return raw, made, {item['kind']: item['pages'] for item in made['warnings']}


def first(raw) -> dict:
    return raw['page'][0]


@contextlib.contextmanager
def everything_written():
    """Everything written to stdout, stderr or any logger, by this process and by every child it forks while inside:
    a file both processes write to (a root handler at DEBUG, and file descriptors 1 and 2). Yields a function that
    returns what was written."""
    sink = tempfile.NamedTemporaryFile(mode='w+b', delete=False)
    sink.close()
    handler = logging.FileHandler(sink.name)
    handler.setLevel(logging.DEBUG)
    root = logging.getLogger()
    level, disabled = root.level, logging.root.manager.disable
    saved = [os.dup(1), os.dup(2)]
    target = os.open(sink.name, os.O_WRONLY | os.O_APPEND)
    try:
        logging.disable(logging.NOTSET)
        root.addHandler(handler)
        root.setLevel(logging.DEBUG)
        os.dup2(target, 1)
        os.dup2(target, 2)
        yield lambda: Path(sink.name).read_bytes()
    finally:
        os.dup2(saved[0], 1)
        os.dup2(saved[1], 2)
        for fd in saved + [target]:
            os.close(fd)
        root.removeHandler(handler)
        handler.close()
        root.setLevel(level)
        logging.disable(disabled)
        os.unlink(sink.name)


def finite(value) -> bool:
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(finite(item) for item in value.values())
    if isinstance(value, list):
        return all(finite(item) for item in value)
    return True


class KindTests(SimpleTestCase):
    def test_a_typed_page_a_blank_page_and_a_landscape_table_get_nothing(self):
        for name, data in (('typed', corpus.typed()), ('blank', corpus.blank()),
                           ('landscape table', corpus.typed(pagesize=corpus.LANDSCAPE))):
            with self.subTest(name=name):
                raw, made, warned = checked(data)
                self.assertEqual((raw['ok'], raw['pages'], warned), (True, 1, {}))
                self.assertEqual(pc.page_check(made), {'state': 'checked', 'pages': 1, 'text': None, 'warnings': []})
        self.assertEqual(first(checked(corpus.typed())[0])['turn'][1:], [0, 0, 0])

    def test_a_picture_only_page_is_a_picture(self):
        raw, made, warned = checked(corpus.scan())
        self.assertEqual(warned, {'picture': [1]})
        self.assertEqual((first(raw)['chars'], first(raw)['cover'], first(raw)['dpi']), (0, 1.0, 300.0))
        self.assertEqual(pc.page_check(made)['warnings'][0]['text'][:42], 'Page 1 is a scan or photo of a page, so it')

    def test_a_low_resolution_scan_is_one_rule(self):
        self.assertEqual(checked(corpus.scan((1240, 1604)))[2], {'picture': [1], 'low_resolution': [1]})
        self.assertEqual(checked(corpus.scan((1275, 1650)))[2], {'picture': [1]})  # 150 dpi: not under it
        self.assertEqual(round(first(checked(corpus.scan((952, 1232)))[0])['dpi'], 1), 112.0)

    def test_a_mixed_raster_scan_reads_at_its_sharpest_image_whatever_the_order(self):
        # refutation D976 (LOW): the dpi was the largest image's, the first painted of equal ones, so a 100-dpi
        # background painted before its 300-dpi text mask made the page low resolution, and the other order did not
        for mask_first in (False, True):
            with self.subTest(mask_first=mask_first):
                raw, _made, warned = checked(corpus.mixed_raster(mask_first=mask_first))
                self.assertEqual((warned, first(raw)['dpi']), ({'picture': [1]}, 300.0))

    def test_a_see_through_overlay_never_sets_the_scans_resolution(self):
        # the second refutation (D983, LOW): a sharp see-through overlay counted toward the covering picture and its
        # figure won, so a faxed 100-dpi scan under a 300-dpi "COPY" overlay lost its low_resolution warning
        for name, data in (('soft-masked', corpus.overlaid()), ('at alpha 0.25', corpus.overlaid(alpha=0.25))):
            with self.subTest(overlay=name):
                raw, _made, warned = checked(data)
                self.assertEqual((warned, first(raw)['dpi']), ({'picture': [1], 'low_resolution': [1]}, 100.0))
        # a picture of a page that is see-through itself, with no opaque image beside it, keeps its own figure
        self.assertEqual(first(checked(corpus.rgba_scan())[0])['dpi'], 300.0)
        self.assertEqual(first(checked(corpus.washed(0.5))[0])['dpi'], 300.0)

    def test_hidden_text_over_a_picture_and_under_it(self):
        for name, data in (('render mode 3', corpus.scan(ocr=40)), ('painted under', corpus.scan(under=40))):
            with self.subTest(name=name):
                raw, made, warned = checked(data)
                self.assertEqual(warned, {'hidden_text': [1]})
                self.assertGreaterEqual(first(raw)['hidden'], 1000)
                self.assertEqual(first(raw)['hidden'], first(raw)['chars'])
                self.assertIn('hidden text behind it', pc.page_check(made)['warnings'][0]['text'])

    def test_a_typed_page_printed_on_a_letterhead_picture_may_be_a_picture_in_soft_words(self):
        # refutation D976 (MEDIUM): a covered page with under 200 characters was a picture even when its text was the
        # page's own body - the last page of a typed note printed on stationery, whose words the API cites; the second
        # refutation (D983, MEDIUM): those are a scan's facts with a typed line in its body too, so the tie is never an
        # all-clear - the page may be a picture of a page, and its words say so softly
        raw, made, warned = checked(corpus.stationery())
        self.assertEqual(warned, {'picture': [1]})
        self.assertEqual((first(raw)['chars'], first(raw)['cover'], first(raw)['body']), (143, 1.0, 143))
        self.assertTrue(pc.page_check(made)['warnings'][0]['text'].startswith('Page 1 may be a scan or photo of a page.'))
        self.assertEqual(checked(corpus.stationery(corpus.LAST_LINES * 2))[2], {})  # 286 characters: typed
        # a header or footer band at an edge, or a stamp-sized scrap mid-page, is not body text: still a picture
        for name, data in (('a fax header', corpus.scan(header='FAX FROM MADE-UP CLINIC 555-0100 PAGE 1/3')),
                           ('a line at the top edge', corpus.stationery(corpus.LAST_LINES[:1], top=770, size=8)),
                           ('a line at the bottom edge', corpus.stationery(corpus.LAST_LINES[2:], top=30, size=8)),
                           ('a stamp mid-page', corpus.stamped('RECEIVED 12/01/2026', x=250, y=400, angle=0))):
            with self.subTest(page=name):
                raw, _made, warned = checked(data)
                self.assertEqual(warned, {'picture': [1]})
                self.assertLess(first(raw)['body'], pc.STAMP_CHARS)

    def test_a_scan_with_a_typed_line_in_its_body_may_be_a_picture(self):
        # the second refutation (D983, MEDIUM): a full-page scan with a typed e-signature line in its body had the
        # facts of a typed page's last lines on a letterhead picture, and that tie was settled as no warning: the scan
        # read "checked, no warnings" with its line at 64, 80 or 300 points, and so did one with a coder's line too
        for y in (64, 80, 300):
            with self.subTest(y=y):
                raw, made, warned = checked(corpus.scan_lines((54, y, corpus.SIGNED, 9, 0)))
                self.assertEqual((warned, first(raw)['body']), ({'picture': [1]}, 56))
                self.assertTrue(pc.page_check(made)['warnings'][0]['text'].startswith(
                    'Page 1 may be a scan or photo of a page.'))
        raw, made, warned = checked(corpus.scan_lines((54, 80, corpus.SIGNED, 9, 0), (54, 70, corpus.REVIEWED, 9, 0)))
        self.assertEqual((warned, first(raw)['body']), ({'picture': [1]}, 91))
        self.assertIn('which may be a scan or photo of a page', pc.line_note(made, [{'text': 'w', 'page': 1}], False)['text'])
        # in the bottom band (60 points) the line is a footer, and the page surely a picture - one whose footer's words
        # may be searchable (release 4.6's repair round 2, R46C-4: the sure words only where it holds no text at all)
        raw, made, warned = checked(corpus.scan_lines((54, 60, corpus.SIGNED, 9, 0)))
        self.assertEqual((warned, first(raw)['body']), ({'picture': [1]}, 0))
        self.assertGreater(first(raw)['chars'], 0)
        self.assertTrue(pc.page_check(made)['warnings'][0]['text'].startswith(
            'Page 1 is a scan or photo of a page. Some of its words may be searchable'))

    def test_band_text_never_dilutes_hidden_text_nor_counts_toward_a_picture_or_drawn_text(self):
        # the second refutation (D983, MEDIUM): a scan's sparse text layer - three lines, 148 hidden characters - beside
        # a records-release header and footer (232 characters) was not half of the page's text, and its bands kept it
        # from being a picture: "checked, no warnings"; with four lines too
        for lines, hidden in ((3, 148), (4, 192)):
            with self.subTest(lines=lines):
                raw, made, warned = checked(corpus.scan_lines(*corpus.RELEASE_BANDS, ocr=lines))
                self.assertEqual((warned, first(raw)['hidden'], first(raw)['body']), ({'hidden_text': [1]}, hidden, 0))
                self.assertIn('may have been matched to hidden text on page 1',
                              pc.line_note(made, [{'text': 'A cited sentence.', 'page': 1}], True)['text'])
        # a sparse layer (57 hidden) beside a typed line in the body (59) fails the half, and the page falls back to the
        # picture rule: it may be a picture of a page
        layer = ((54, 700, 'OPERATIVE NOTE', 12, 3), (54, 680, 'A 9 mm sessile polyp in the sigmoid colon was removed.',
                                                      10, 3))
        raw, made, warned = checked(corpus.scan_lines(*layer, (54, 90, corpus.SIGNED + ' CST', 9, 0)))
        self.assertEqual((warned, first(raw)['hidden'], first(raw)['body']), ({'picture': [1]}, 57, 59))
        # (D983, LOW) the bands alone - 232 characters - leave a scan surely a picture, and a 44-character fax footer
        # under words drawn as outlines leaves them drawn text
        raw, made, warned = checked(corpus.scan_lines(*corpus.RELEASE_BANDS))
        self.assertEqual((warned, first(raw)['chars'], first(raw)['body']), ({'picture': [1]}, 232, 0))
        self.assertTrue(pc.page_check(made)['warnings'][0]['text'].startswith(  # its bands' 232 characters (R46C-4)
            'Page 1 is a scan or photo of a page. Some of its words may be searchable'))
        footer = 'Faxed 12/01/2026 14:32 by Made-up Clinic - Page 1 of 3'
        raw, _made, warned = checked(corpus.drawn(1500, caption=footer))
        self.assertEqual((warned, first(raw)['chars'], first(raw)['body']), ({'drawn_text': [1]}, 44, 0))

    def test_a_stamp_turned_up_the_margin_of_an_upright_scan_is_not_sideways(self):
        # refutation D976 (LOW): a 39-character records stamp printed up the margin of an upright portrait scan made
        # the page "does not read upright"
        raw, _made, warned = checked(corpus.stamped())
        self.assertEqual((first(raw)['chars'], first(raw)['turn'], warned), (39, [0, 0, 0, 0], {'picture': [1]}))
        # in the page's body too, a stamp-sized turned line is not a covered page's direction
        raw, _made, warned = checked(corpus.stamped(x=300))
        self.assertEqual((first(raw)['turn'], warned), ([0, 39, 0, 0], {'picture': [1]}))
        # the controls: a sideways scan's own text still turns it, as it does a sideways typed page
        self.assertEqual(checked(corpus.scan((3300, 2550), pagesize=corpus.LANDSCAPE, ocr=40, ocr_angle=90))[2],
                         {'hidden_text': [1], 'sideways': [1]})
        self.assertEqual(checked(corpus.typed(angle=90))[2], {'sideways': [1]})

    def test_upright_text_in_the_bands_still_reads_upright(self):
        # the second refutation (D983, LOW): band text was left out of the upright count as well as the turned one, so
        # a typed lab page - upright header and footer lines, eight column heads printed up the page, two rows of
        # results - read "Page 1 does not read upright" (turn [51, 69, 0, 0]), with a date column too
        for dates, upright in ((False, 186), (True, 202)):
            with self.subTest(dates=dates):
                raw, _made, warned = checked(corpus.lab_columns(dates=dates))
                self.assertEqual((warned, first(raw)['turn']), ({}, [upright, 69, 0, 0]))
        # turned band text still never counts: the stamp up an upright scan's margin turns nothing
        self.assertEqual(first(checked(corpus.stamped())[0])['turn'], [0, 0, 0, 0])

    def test_a_small_hidden_layer_on_a_typed_page_is_not_hidden_text(self):
        # refutation D976 (MEDIUM): a typed letter whose card picture a recognize-text pass covered with hidden text
        # was hidden_text, and every cited line on it "checked against hidden text" - even a citation of typed words
        raw, made, warned = checked(corpus.recognized_card())
        self.assertEqual((first(raw)['hidden'], first(raw)['chars'], warned), (112, 1482, {}))
        self.assertIsNone(pc.line_note(made, [{'text': 'A typed sentence.', 'page': 1}], True))

    def test_a_fax_header_over_a_scan_is_still_a_picture(self):
        raw, _made, warned = checked(corpus.scan(header='FAX FROM MADE-UP CLINIC 555-0100 PAGE 1/3'))
        self.assertEqual(warned, {'picture': [1]})
        self.assertEqual((first(raw)['chars'], first(raw)['hidden']), (35, 0))

    def test_sideways_with_and_without_rotate_and_an_upright_scan_with_rotate_90(self):
        cases = (('a sideways scan, no /Rotate', corpus.scan((3300, 2550), pagesize=corpus.LANDSCAPE),
                  {'picture': [1], 'sideways': [1]}),
                 ('a portrait scan shown sideways by /Rotate 90', corpus.scan(rotate=90),
                  {'picture': [1], 'sideways': [1]}),
                 ('typed text shown sideways by /Rotate 90', corpus.typed(rotate=90), {'sideways': [1]}),
                 ('typed text upside down by /Rotate 180', corpus.typed(rotate=180), {'sideways': [1]}),
                 ('typed text running up the page', corpus.typed(angle=90), {'sideways': [1]}),
                 ('an upright scan with /Rotate 90', corpus.scan((3300, 2550), pagesize=corpus.LANDSCAPE, rotate=90),
                  {'picture': [1]}),
                 ('the same with its scanner text', corpus.scan((3300, 2550), pagesize=corpus.LANDSCAPE, rotate=90,
                                                                ocr=40, ocr_angle=90), {'hidden_text': [1]}),
                 ('a sideways scan with its scanner text', corpus.scan((3300, 2550), pagesize=corpus.LANDSCAPE,
                                                                      ocr=40, ocr_angle=90),
                  {'hidden_text': [1], 'sideways': [1]}))
        for name, data, expected in cases:
            with self.subTest(name=name):
                self.assertEqual(checked(data)[2], expected)
        self.assertEqual(first(checked(corpus.typed(rotate=90))[0])['rotate'], 90)

    def test_form_fields_are_counted_never_read(self):
        raw, made, warned = checked(corpus.form(value=corpus.PLANTED, name=corpus.PLANTED.lower()))
        self.assertEqual(warned, {'form_fields': [1]})
        self.assertEqual((first(raw)['widgets'], raw['fields'], raw['xfa']), (2, 2, False))
        self.assertNotIn(corpus.PLANTED.lower(), json.dumps(raw).lower())
        self.assertEqual(made['form'], {'fields': 2, 'xfa': False})
        # a field whose kind is a reference is one too (release 5.3, R53-1)
        for kind in (b'/Widget', b'7 0 R'):
            box = b'<< /Type /Annot /Subtype ' + kind + b' /FT /Tx /Rect [9 9 99 29] >>'
            found = checked(corpus.one_page(corpus.typed_ops(5), b'<< ' + corpus.HELVETICA + b' >>',
                                            page_extra=b'/Annots [6 0 R]', objects={6: box, 7: b'/Widget'}))
            self.assertEqual((first(found[0])['widgets'], found[2]), (1, {'form_fields': [1]}))

    def test_drawn_text_and_its_boundary(self):
        self.assertEqual(checked(corpus.drawn(1000))[2], {'drawn_text': [1]})
        self.assertEqual(checked(corpus.drawn(999))[2], {})
        self.assertEqual(checked(corpus.drawn(1500, caption='Figure: made-up.'))[2], {'drawn_text': [1]})

    def test_photo_grids_and_letterheads_never_count(self):
        raw, _made, warned = checked(corpus.photo_grid())
        self.assertEqual((warned, first(raw)['cover']), ({}, 0.0))
        raw, _made, warned = checked(corpus.letterhead())
        self.assertEqual((warned, first(raw)['cover']), ({}, 1.0))
        self.assertGreater(first(raw)['chars'], 2000)
        self.assertEqual(first(raw)['hidden'], 0)

    def test_a_see_through_picture_counts_toward_covering_and_hides_nothing(self):
        # refutation D976 (MEDIUM): an image with a soft mask - a fully opaque picture of a page saved with an alpha
        # channel - never counted toward a covering picture, whatever its mask held
        self.assertIn(b'/SMask', corpus.rgba_scan())
        raw, _made, warned = checked(corpus.rgba_scan())
        self.assertEqual((warned, first(raw)['cover']), ({'picture': [1]}, 1.0))
        self.assertEqual(checked(corpus.washed(0.5))[2], {'picture': [1]})  # a faded picture of a page
        # a watermark painted over a typed page: counted, yet its text (PICTURE_CHARS) keeps it from being a picture,
        # and see-through, it hides none of the text under it
        raw, _made, warned = checked(corpus.washed(0.3, typed_before=40))
        self.assertEqual((warned, first(raw)['cover'], first(raw)['hidden']), ({}, 1.0, 0))
        self.assertGreater(first(raw)['chars'], 1000)
        raw, _made, warned = checked(corpus.washed(0.0))  # painted at alpha 0: it shows nothing
        self.assertEqual((warned, first(raw)['cover']), ({}, 0.0))
        self.assertEqual(checked(corpus.washed(1.0, typed_before=40))[2], {'hidden_text': [1]})  # opaque: it hides

    def test_a_see_through_picture_beside_body_text_may_be_a_picture_and_never_is_one(self):
        # the second refutation (D983, LOW): a letter's signature page - "Sincerely," and the signer, 27 characters - on
        # a full-page template background saved with a soft mask was "a picture of a page", and so was the signer's
        # line; a see-through picture alone now makes a page beside body text one that may be a picture...
        block = ((54, 600, 'Sincerely,', 11, 0), (54, 560, 'Made-up Surgeon, MD', 11, 0))
        raw, made, warned = checked(corpus.scan_lines(*block, pixels=(1275, 1650), soft=True))
        self.assertEqual((warned, first(raw)['body'], first(raw)['cover']), ({'picture': [1]}, 27, 1.0))
        self.assertTrue(pc.page_check(made)['warnings'][0]['text'].startswith('Page 1 may be a scan or photo of a page.'))
        self.assertEqual(first(raw)['solid'], 0.0)  # no image that is not see-through covers it
        self.assertIn('page 1, which may be a scan or photo of a page,',
                      pc.line_note(made, [{'text': 'Made-up Surgeon, MD', 'page': 1}], False)['text'])
        # ...never nothing (D983's principle: a picture of a page saved with an alpha channel is see-through too, and a
        # stamp of 33 characters typed on it may be all its text), and surely one with no body text: a stamp under
        # DRAWN_CHARS, or none - as the same block over an opaque picture is (STAMP_CHARS)
        raw, made, warned = checked(corpus.scan_lines((250, 400, 'RECEIVED 12/01/2026 BY MADE-UP CLINIC', 10, 0),
                                                      soft=True))
        self.assertEqual((warned, first(raw)['body']), ({'picture': [1]}, 33))
        self.assertTrue(pc.page_check(made)['warnings'][0]['text'].startswith('Page 1 may be a scan or photo of a page.'))
        for name, data in (('an 18-character stamp', corpus.scan_lines((250, 400, 'RECEIVED 12/01/2026', 10, 0),
                                                                      soft=True)),
                           ('no text', corpus.scan_lines(soft=True)),
                           ('the block over an opaque picture', corpus.scan_lines(*block, pixels=(1275, 1650)))):
            with self.subTest(page=name):
                raw, made, warned = checked(data)
                self.assertEqual(warned, {'picture': [1]})
                # surely a picture; its words cannot be searched only where it holds no text at all (R46C-4)
                self.assertEqual(first(raw)['chars'] == 0, name == 'no text')
                self.assertTrue(pc.page_check(made)['warnings'][0]['text'].startswith(
                    'Page 1 is a scan or photo of a page, so' if name == 'no text' else
                    'Page 1 is a scan or photo of a page. Some of its words may be searchable'))

    def test_text_shown_at_alpha_0_is_hidden(self):
        # refutation D976 (LOW): a text layer made invisible by a transparent graphics state (/ca 0 /CA 0) instead of
        # render mode 3 counted as seen - and its characters kept the scan under it from being called anything
        raw, _made, warned = checked(corpus.clear_layer(0.0))
        self.assertEqual(warned, {'hidden_text': [1]})
        self.assertEqual((first(raw)['hidden'], first(raw)['chars']), (1836, 1836))
        self.assertEqual(checked(corpus.clear_layer(0.0, scan=False))[2], {'hidden_text': [1]})  # no picture under it
        self.assertEqual(checked(corpus.clear_layer(0.0, mode=1, scan=False))[2], {'hidden_text': [1]})  # stroked
        # the controls: half-transparent text is seen; render mode 3 is hidden as before
        raw, _made, warned = checked(corpus.clear_layer(0.5, scan=False))
        self.assertEqual((warned, first(raw)['hidden']), ({}, 0))
        self.assertEqual(checked(corpus.clear_layer(1.0, mode=3))[2], {'hidden_text': [1]})

    def test_a_cropped_picture_covers_and_hides_only_where_it_shows(self):
        # refutation D976 (MEDIUM): clipping paths were ignored, so a cropped picture counted at its full size
        # (1) a typed page, then a full-width picture clipped to a 160 x 120 point box: all of the text is seen
        raw, _made, warned = checked(corpus.clipped(b'400 60 160 120 re W n', placed=b'612 0 0 400 0 0',
                                                    pixels=(1920, 1255), typed=40))
        self.assertEqual((warned, first(raw)['hidden'], first(raw)['cover']), ({}, 0, 0.0))
        # (2) two typed lines and a full-page photo clipped to a 100-point box: not a picture of a page
        self.assertEqual(checked(corpus.clipped(b'300 300 100 100 re W n', typed=2))[2], {})
        # a clip of the whole page - a rectangle, or a straight subpath of its four corners - lets a scan cover
        self.assertEqual(checked(corpus.clipped(b'0 0 612 792 re W* n'))[2], {'picture': [1]})
        self.assertEqual(checked(corpus.clipped(b'0 0 m 612 0 l 612 792 l 0 792 l h W n'))[2], {'picture': [1]})
        self.assertEqual(checked(corpus.clipped(b'q 0 0 10 10 re W n Q'))[2], {'picture': [1]})  # given up by Q
        # a form's /BBox crops what it paints
        self.assertEqual(first(checked(corpus.cropped_form())[0])['cover'], 0.0)
        self.assertEqual(checked(corpus.cropped_form(b'[0 0 612 792]'))[2], {'picture': [1]})

    def test_under_a_clip_that_is_not_an_upright_rectangle_a_picture_counts_within_its_bounding_box(self):
        # the second refutation (D983, HIGH): a clip that was not a known rectangle dropped the picture altogether, so a
        # picture-only page under a turned clip - showing over 0.68 of the page - read "checked, no warnings". A clip is
        # now its bounding box through the matrix (control points included; the page for glyphs): where its shape is
        # not followed the picture is counted where it may not show, the safe side, never dropped
        turned = b'0.7071 0.7071 -0.7071 0.7071 306 0 cm 0 0 600 600 re W n'
        rounded = (b'18 0 m 594 0 l 612 0 612 0 612 18 c 612 774 l 612 792 612 792 594 792 c 18 792 l 0 792 0 792 '
                   b'0 774 c 0 18 l 0 0 0 0 18 0 c h W n')  # a page clip with rounded corners
        page = b'612 0 0 792 0 0'
        for name, clip, placed, expected in (
                ('a turned rectangle', turned, b'1400 0 0 1400 -700 -700', {'picture': [1], 'low_resolution': [1]}),
                ('rounded corners', rounded, page, {'picture': [1]}),
                ('two rectangles', b'0 0 300 792 re 312 0 300 792 re W n', page, {'picture': [1]}),
                ('a corner 0.001 pt off', b'0 0 m 612 0 l 612 792 l 0.001 792 l h W n', page, {'picture': [1]}),
                ('glyphs (render mode 7)', b'BT /F1 40 Tf 7 Tr 100 400 Td (CLIP) Tj ET', page, {'picture': [1]})):
            with self.subTest(clip=name):
                raw, _made, warned = checked(corpus.clipped(clip, placed=placed))
                self.assertEqual((warned, first(raw)['cover']), (expected, 1.0))
                # typed lines painted first lie inside the clip's box: the picture painted over them hides them - so
                # it does where it shows (the turned picture's own corners lie over most of them, the two columns
                # over all but a 12-point gap) and, for the glyphs' outlines, where it may not: counted over, the
                # safe side (a page called hidden text, never a scan's layer read as typed text)
                raw, _made, warned = checked(corpus.clipped(clip, placed=placed, typed=40))
                self.assertEqual(list(warned)[0], 'hidden_text')
                self.assertEqual(first(raw)['hidden'], first(raw)['chars'])
        # a curve whose box spans neither 70% of the page's width nor of its height is not a picture of a page, and
        # hides none of the typed lines outside its box
        curve = b'306 396 m 400 500 450 600 500 396 c h W n'
        self.assertEqual(checked(corpus.clipped(curve))[2], {})
        raw, _made, warned = checked(corpus.clipped(curve, typed=40))
        self.assertEqual((warned, first(raw)['hidden'], first(raw)['cover']), ({}, 0, 0.0))

    def test_a_page_turned_by_pypdfs_own_merge_or_placed_under_a_turned_matrix_is_a_picture(self):
        # the second refutation (D983, HIGH): pypdf's own merge_transformed_page writes its clip inside the turn, so a
        # scan turned half a degree, a scan over its own text layer and a 146-dpi scan read "checked, no warnings", as
        # did a scan kept in a form placed under a cm turned 0.3 degrees (\includegraphics[angle], imposition)
        raw, _made, warned = checked(corpus.merged(corpus.scan(), 0.5))
        self.assertEqual((warned, first(raw)['cover']), ({'picture': [1]}, 1.0))
        self.assertAlmostEqual(first(raw)['dpi'], 300.0, places=3)
        raw, made, warned = checked(corpus.merged(corpus.scan(under=40), 0.5))
        self.assertEqual((warned, first(raw)['hidden'], first(raw)['chars']), ({'hidden_text': [1]}, 1836, 1836))
        self.assertIn('matched to hidden text on page 1',
                      pc.line_note(made, [{'text': 'A cited sentence.', 'page': 1}], True)['text'])
        self.assertEqual(checked(corpus.merged(corpus.scan((1240, 1604)), 0.5))[2],
                         {'picture': [1], 'low_resolution': [1]})
        raw, _made, warned = checked(corpus.turned_form(0.3))
        self.assertEqual((warned, first(raw)['cover']), ({'picture': [1]}, 1.0))
        # the controls: no turn, and a quarter turn (a 792 x 612 picture on a 612 x 792 page covers 0.773)
        self.assertEqual(checked(corpus.merged(corpus.scan(), 0))[2], {'picture': [1]})
        raw, _made, warned = checked(corpus.turned_form(90))
        self.assertEqual((warned, round(first(raw)['cover'], 3)), ({'picture': [1]}, 0.773))

    def test_scan_strips_a_scan_inside_a_form_and_inline_images(self):
        self.assertEqual(checked(corpus.scan(strips=10))[2], {'picture': [1]})
        raw, _made, warned = checked(corpus.form_with_matrix())
        self.assertEqual((warned, first(raw)['dpi']), ({'picture': [1]}, 300.0))
        for data in (corpus.inline_image(), corpus.inline_image_without_resources()):
            raw, _made, warned = checked(data)
            self.assertEqual((warned, first(raw)['dpi']), ({'picture': [1], 'low_resolution': [1]}, 10.0))

    def test_a_form_pypdf_never_reads_is_walked_by_the_check_itself(self):
        # refutation D976 (LOW): pypdf calls no visitor inside a form whose /Resources is missing or empty, so a scan
        # painted there (an inline image needs no resource) was never seen
        for name, resources in (('no /Resources', b''), ('empty /Resources', b'/Resources << >> '),
                                ('the control: /ProcSet only', b'/Resources << /ProcSet [/PDF /ImageB] >> ')):
            with self.subTest(form=name):
                raw, _made, warned = checked(corpus.form_without_resources(resources))
                self.assertEqual((warned, first(raw)['cover'], first(raw)['dpi']),
                                 ({'picture': [1], 'low_resolution': [1]}, 1.0, 50.0))
        # a form that paints itself (its inherited resources name it) is walked once, not again
        raw, _made, warned = checked(corpus.form_without_resources(cyclic=True))
        self.assertEqual((warned, first(raw)['read']), ({'picture': [1], 'low_resolution': [1]}, True))

    def test_past_the_forms_cap_no_further_form_is_walked_and_the_page_is_still_read(self):
        # the second refutation (D983, MEDIUM): WALKED_FORMS copied pypdf's number but not what pypdf does at it - pypdf
        # skips further forms and reads the page on - so a chart of 6,000 marker forms (matplotlib writes each point as
        # a form with no /Resources) made its page unread: "the file could not be read", a lasting error every later
        # round reused, and as page 2 of a typed note, "Page 2 was not checked"
        for points in (6000, 8640):
            with self.subTest(points=points):
                raw, made, _warned = checked(corpus.marker_chart(points))
                self.assertEqual((made['ok'], made['checked'], first(raw)['read']), (True, 1, True))
                self.assertEqual(first(raw)['paints'], pc.WALKED_FORMS)  # the forms walked up to the cap, no further
                self.assertEqual(pc.page_check(made)['state'], 'checked')
        raw, made, _warned = checked(corpus.joined(corpus.typed(40), corpus.marker_chart(6000), corpus.typed(40)))
        self.assertEqual((made['checked'], pc.page_check(made)['text']), (3, None))

    def test_a_form_whose_own_content_cannot_be_read_is_skipped_and_the_page_read(self):
        # the second refutation (D983, MEDIUM): a form with no /Resources whose content pypdf cannot decode - an unknown
        # filter, a form that is no stream, an inline image cut off - is skipped by pypdf, which reads the page; the
        # walk made the page unread, and the one-page file "could not be read", a lasting error
        for kind in ('filter', 'dictionary', 'inline'):
            with self.subTest(form=kind):
                raw, made, warned = checked(corpus.broken_form(kind))
                self.assertEqual((made['ok'], first(raw)['read']), (True, True))
                self.assertEqual((first(raw)['chars'], warned), (1836, {}))

    def test_a_form_that_cannot_be_read_leaves_unread_the_page_it_may_cover(self):
        # release 5.2 (R52-5), the refutation of pypdf 7: pypdf leaves out a form it cannot read with a line in its log
        # alone and reads the page on, so a scan with hidden text in one read "checked", with no warning. Version 7 reads
        # fewer forms than 6.21.4, which these PDFs' warnings came from (a stream's short filter name, a long font map)
        quote = [{'text': 'removed with a cold snare', 'page': 1}]
        _raw, made, warned = checked(corpus.unread_form('read'))
        self.assertEqual((warned, pc.looked_at(made, quote)), ({'hidden_text': [1]}, True))  # the control
        kinds = [(kind, {}) for kind in ('short', 'unknown', 'cut', 'font', 'dictionary')]
        kinds += [(kind, {'resources': False}) for kind in ('short', 'unknown', 'cut', 'dictionary')]  # the check's walk
        kinds += [('short', {'inside': True}), ('short', {'box': b''}), ('short', {'lines': 40})]
        for kind, options in kinds:
            with self.subTest(form=kind, **options):
                raw, made, _warned = checked(corpus.unread_form(kind, **options))
                self.assertEqual((raw['ok'], first(raw)), (True, {'n': 1, 'read': False}))
                self.assertEqual((made['ok'], made['error'], pc.page_check(made)['state']),
                                 (False, 'unreadable', 'not_checked'))
                self.assertFalse(pc.looked_at(made, quote))
        data = corpus.joined(corpus.typed(40), corpus.unread_form('unknown'), corpus.scan())
        _raw, made, warned = checked(data)
        self.assertEqual((made['checked'], warned), (2, {'picture': [3]}))  # the other pages are read
        self.assertEqual((pc.page_check(made)['state'], pc.page_check(made)['text']),
                         ('partly_checked', 'Page 2 could not be looked at for scans or hidden text.'))
        self.assertTrue(pc.looked_at(made, quote))
        self.assertFalse(pc.looked_at(made, [{'text': 'removed with a cold snare', 'page': 2}]))

    def test_the_place_a_form_that_cannot_be_read_may_paint_in_decides(self):
        # R52-5: under BARE_AREA of the page - a logo, a stamp - the page is read as pypdf reads it (D983), and each such
        # form's place counts, where it shows: within the clip, through its matrix - and never that of a form painted
        # after it, or of one that paints it, which was read
        tenth = [b'1 0 0 0.1 0 %d cm' % y for y in (0, 80, 160)]
        for placed, read in (((b'0.49 0 0 0.49 9 9 cm',), True), ((b'0.51 0 0 0.51 9 9 cm',), False),
                             ((b'9 9 100 100 re W n',), True), ((b'1 0 0 1 500 0 cm',), True),
                             (tenth[:2], True), (tenth, False)):
            for options in ({}, {'resources': False}, {'then': True}, {'inside': True}):
                with self.subTest(placed=placed, **options):
                    raw, made, warned = checked(corpus.unread_form('unknown', placed=placed, **options))
                    self.assertEqual(first(raw)['read'], read)
                    if read:
                        self.assertEqual((made['checked'], warned, first(raw)['chars'] > 0), (1, {}, True))

    def test_a_form_that_cannot_be_read_covers_its_place_however_the_place_is_written(self):
        # release 5.3 (R53-1), the refutation of release 5.2: the place of a form nobody read was lost, or taken for a
        # point, where it is written in ways other readers follow and pypdf, or this check, did not: a reference in the
        # form's /Subtype or /Matrix or the page's /CropBox; more numbers than cm and re take (others read the last ones,
        # pypdf the first); a number with a minus too many (others drop it, pypdf reads 0 and says so in its log alone).
        # The page read "checked", with no warning, over a scan with hidden text
        unit = b'/BBox [0 0 1 1] '
        whole = b'612 0 0 792 0 0'
        for name, options in (
                ('the control: a form of one point', {'box': unit}),
                ('its kind, a reference', {'called': b'10 0 R'}),
                ('its kind, a reference, inside another form', {'called': b'10 0 R', 'inside': True}),
                ('a reference in its matrix', {'box': unit + b'/Matrix [612 0 0 11 0 R 0 0] '}),
                ('the control: one a sixth of the page', {'box': unit + b'/Matrix [100 0 0 11 0 R 0 0] '}),
                ('no number in its matrix', {'box': unit + b'/Matrix [612 0 0 (792) 0 0] '}),
                ('a reference in its box', {'box': b'/BBox [0 0 612 11 0 R] '}),
                ('more numbers than cm takes', {'box': unit, 'placed': (b'0 ' + whole + b' cm',)}),
                ('more numbers than re takes', {'placed': (b'0 0 0 612 792 re W n',)}),
                ('a minus too many in cm', {'box': unit, 'placed': (b'612 0 0 --792 0 0 cm',)}),
                ('a minus at the end in cm', {'box': unit, 'placed': (b'612 0 0 792- 0 0 cm',)}),
                ('a minus too many in re', {'placed': (b'0 0 612 --792 re W n',)}),
                ('a minus too many in its matrix', {'box': unit + b'/Matrix [612 0 0 --792 0 0] '}),
                ('a reference in the crop box', {'media': b'[0 0 2448 3168]',
                                                 'page_extra': b'/CropBox [0 0 612 11 0 R]'}),
                ('a kind no reader knows', {'called': b'/Frm'})):
            with self.subTest(name):
                raw, _made, warned = checked(corpus.unread_form('short', **options))
                self.assertEqual((raw['ok'], first(raw)['read'], warned), (True, name.startswith('the control'), {}))
        # a crop box four times as wide and high as the form leaves it a sixteenth of the page: read, as before
        raw, _made, warned = checked(corpus.unread_form('short', media=b'[0 0 2448 3168]'))
        self.assertEqual((first(raw)['read'], warned), (True, {}))

    def test_a_font_of_two_byte_codes_is_known_however_its_kind_is_written(self):
        # R53-1: with its kind a reference, its hidden text was counted by the byte, twice what it is: here 30 characters
        # beside the 40 the page shows, and the page read as one of hidden text
        content = (b'BT /F1 10 Tf 72 500 Td (' + b'seen ' * 10 + b') Tj ET BT 3 Tr /F2 10 Tf 72 400 Td <' + b'0041' * 30 +
                   b'> Tj ET')
        for kind in (b'/Type0', b'6 0 R'):
            fonts = (b'<< /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> /F2 << /Type /Font '
                     b'/Subtype ' + kind + b' /BaseFont /Made /Encoding /Identity-H /DescendantFonts [<< /Type /Font '
                     b'/Subtype /CIDFontType2 /BaseFont /Made /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) '
                     b'/Supplement 0 >> >>] >> >> >>')
            with self.subTest(kind):
                raw, _made, warned = checked(corpus.one_page(content, fonts, objects={6: b'/Type0'}))
                self.assertEqual((first(raw)['chars'], first(raw)['hidden'], warned), (70, 30, {}))

    def test_a_picture_whose_kind_or_place_is_written_oddly_is_seen_or_leaves_the_page_unread(self):
        # R53-1, in the live version too: a page with nothing but a scan read "checked", with no warning, when the scan's
        # /Subtype is a reference, or when its size hangs on a number pypdf takes for 0
        image = corpus.gray_image(1700, 2200)
        def page(content, image=image, more=b''):
            return corpus.one_page(content, b'<< /XObject << /Im1 5 0 R >> ' + more + b' >>',
                                   objects={5: image, 6: b'/Image'})
        whole = b'q 612 0 0 792 0 0 cm /Im1 Do Q'
        named = image.replace(b'/Subtype /Image', b'/Subtype 6 0 R')
        self.assertNotEqual(named, image)
        for data in (page(whole), page(whole, named)):
            self.assertEqual(checked(data)[2], {'picture': [1]})
        clear = b'/ExtGState << /G1 << /ca %s >> >>'
        for content, more in ((whole.replace(b'792', b'--792'), b''), (whole.replace(b'792', b'--792.0'), b''),
                              (b'0 0 612 --792 re W n ' + whole, b''), (b'/G1 gs ' + whole, clear % b'1-')):
            with self.subTest(content=content, more=more):
                raw, _made, _warned = checked(page(content, more=more))
                self.assertEqual((raw['ok'], first(raw)['read']), (True, False))
        for content, more in ((whole.replace(b'792', b'0'), b''), (b'/G1 gs ' + whole, clear % b'0'),
                              (whole.replace(b'792 0 0', b'792 --5 0'), b''),  # nowhere, as written; or where it is
                              (whole.replace(b'792', b'.'), b''), (whole.replace(b'792', b'-'), b''),
                              (b'/G1 gs ' + whole, clear % b'-.')):  # with no digit it is 0 to other readers too
            with self.subTest(content=content, more=more):
                self.assertTrue(first(checked(page(content, more=more))[0])['read'])
        # a page whose own size is lost to such a number: how much of it a picture covers is not known
        for media, read in ((b'[0 0 612 792-]', False), (b'[0 0 612 792]', True)):
            raw, _made, warned = checked(corpus.one_page(whole, b'<< /XObject << /Im1 5 0 R >> >>', objects={5: image}, media=media))
            self.assertEqual((first(raw)['read'], warned), (read, {'picture': [1]} if read else {}), media)

    def test_an_operator_with_more_operands_than_it_takes_leaves_the_page_unread(self):
        # R53-1: other readers take the last ones, pypdf the first: text drawn in mode 3 read as shown, and the other way
        # round. No program is known to write one
        more = b'/ExtGState << /G0 << /ca 0 >> /G1 << /ca 1 >> >> /XObject << /Im1 5 0 R >>'
        for content in (b'BT 0 3 Tr /F1 10 Tf 54 700 Td (hidden) Tj ET', b'/G1 /G0 gs', b'BT /F1 /F1 10 Tf ET',
                        b'9 1 0 0 1 0 0 cm', b'q 612 0 0 792 0 0 cm /Im0 /Im1 Do Q', b'9 0 0 612 792 re f', b'9 9 9 m',
                        b'9 9 m 9 9 9 l', b'9 9 m 1 2 3 4 5 6 7 c', b'9 9 m 1 2 3 4 5 v', b'9 9 m 1 2 3 4 5 y',
                        # what places and shows text: words under a scan read as words it does not hide
                        b'BT 9 54 700 Td ET', b'BT 9 54 700 TD ET', b'BT 9 1 0 0 1 54 700 Tm ET',
                        b'BT /F1 10 Tf (a) (b) Tj ET', b'BT /F1 10 Tf (a) [(b)] TJ ET', b"BT /F1 10 Tf (a) (b) ' ET",
                        b'BT /F1 10 Tf 9 0 0 (b) " ET',
                        b'q 612 0 0 792 0 0 cm /Im1 Do\x00Q'):  # white space to other readers, to pypdf one operator
            with self.subTest(content=content):
                raw, _made, _warned = checked(corpus.one_page(
                    corpus.typed_ops(5) + b' ' + content, b'<< ' + corpus.HELVETICA + more + b' >>',
                    objects={5: corpus.gray_image(1700, 2200)}))
                self.assertEqual((raw['ok'], first(raw)['read']), (True, False))
        raw, _made, warned = checked(corpus.one_page(corpus.typed_ops(5) + (
            b' BT /F1 10 Tf 1 0 0 1 54 600 Tm 0 -12 Td 0 -12 TD 0 Tr (a) Tj [(b)] TJ (c) \' 0 0 (d) " ET q 1 0 0 1 0 0 cm Q'),
            b'<< ' + corpus.HELVETICA + b' >>'))
        self.assertEqual((first(raw)['read'], warned), (True, {}))  # the control: each with what it takes

    def test_text_hidden_by_a_mode_written_with_a_point_is_hidden(self):
        # R53-1: pdf.js reads 3.0 as 3 and hides it; a scan's own text layer read as text the page shows
        for mode in (b'3 Tr', b'3.0 Tr', b'3. Tr'):
            raw, _made, warned = checked(corpus.one_page(
                b'q 612 0 0 792 0 0 cm /Im1 Do Q ' + corpus.typed_ops(40, mode=3).replace(b'3 Tr', mode),
                b'<< /XObject << /Im1 5 0 R >> ' + corpus.HELVETICA + b' >>', objects={5: corpus.gray_image(1700, 2200)}))
            self.assertEqual((first(raw)['hidden'], warned), (1836, {'hidden_text': [1]}), mode)

    def test_a_mode_written_with_a_point_never_shows_hidden_text(self):
        # R53-1: poppler passes over 0.0, and the words stay hidden behind the scan; pdf.js shows them
        for mode, hidden in ((b'3 Tr', 1836), (b'3 Tr 0.0 Tr', 1836), (b'3 Tr 2. Tr', 1836), (b'3 Tr 0 Tr', 0)):
            raw, _made, warned = checked(corpus.one_page(
                b'q 612 0 0 792 0 0 cm /Im1 Do Q ' + corpus.typed_ops(40, mode=3).replace(b'3 Tr', mode),
                b'<< /XObject << /Im1 5 0 R >> ' + corpus.HELVETICA + b' >>', objects={5: corpus.gray_image(1700, 2200)}))
            self.assertEqual((first(raw)['hidden'], 'hidden_text' in warned), (hidden, hidden > 0), mode)

    def test_an_inline_image_never_swallows_the_page(self):
        # R53-1: where nothing, or no white space, stands before an inline image's end and its size does not tell where
        # it is, pypdf looked for it further on and took what lies between, a scan with hidden text, for its data:
        # "checked", with no warning (a mask with no /BPC, in the live version too)
        scan = b' q 612 0 0 792 0 0 cm /Im1 Do Q ' + corpus.typed_ops(20, mode=3) + b' '
        last = b'q 1 0 0 1 9 9 cm BI /W 1 /H 1 /BPC 8 /CS /G ID \x80 EI Q'
        for image, read in ((b'BI /W 0 /H 0 /BPC 8 /CS /G ID EI', False),
                            (b'BI /W 0 /H 1 /BPC 8 /CS /RGB ID EI', False),
                            (b'BI /W 1 /H 1 /BPC 8 /CS /G ID EI', False), (b'BI /W 0 /H 0 /IM true ID\nEI', False),
                            (b'BI /W 8 /H 1 /IM true ID \x80EI', False), (b'BI /W 8 /H 1 /IM true ID \x80 EI', True),
                            (b'BI /W 8 /H 1 /IM true /BPC 1 ID \x80EI', True),
                            (b'q BI /W 0 /H 0 /BPC 8 /CS /G ID EI Q', True),
                            (b'BI /W 2 /H 1 /BPC 8 /CS /G ID EI EI', True),
                            (b'BI /W 9 /H 1 /BPC 8 /CS /G ID EI ID BI  EI', True),
                            (b'BI /W 9 /H 1 /BPC 8 /CS /G ID BI ID EI  EI', True)):
            with self.subTest(image=image):
                raw, _made, warned = checked(corpus.one_page(
                    corpus.typed_ops(5) + b' ' + image + scan + last,
                    b'<< /XObject << /Im1 5 0 R >> ' + corpus.HELVETICA + b' >>',
                    objects={5: corpus.gray_image(1700, 2200)}))
                self.assertEqual((raw['ok'], first(raw)['read'], warned),
                                 (True, read, {'hidden_text': [1]} if read else {}))
        # whatever stands right behind the first one's end, and however the next one is written
        gone = b' BI /W 0 /H 0 /BPC 8 /CS /G ID EI'
        for behind, after in ((b'/P BMC EMC', last), (b'[] 0 d', last), (b'(a) pop', last), (b'<61> pop', last),
                              (b'% made up\n', last), (b'', last.replace(b'BI /W', b'BI/W')),
                              (b'\n', last.replace(b'BI ', b'BI\n').replace(b'ID ', b'ID\n')),
                              (b'\r', last.replace(b'BI ', b'BI\r').replace(b'ID ', b'ID\r')),
                              (b'\t', last.replace(b'BI ', b'BI\t').replace(b'ID ', b'ID\t')),
                              (b'\x0c', last.replace(b'BI ', b'BI\x0c').replace(b'ID ', b'ID\x0c')),
                              (b'\x00', last.replace(b'BI ', b'BI\x00').replace(b'ID ', b'ID\x00'))):
            with self.subTest(behind=behind, after=after):
                raw, _made, _warned = checked(corpus.one_page(
                    corpus.typed_ops(5) + gone + behind + scan + after,
                    b'<< /XObject << /Im1 5 0 R >> ' + corpus.HELVETICA + b' >>', objects={5: corpus.gray_image(1700, 2200)}))
                self.assertEqual((raw['ok'], first(raw)['read']), (True, False))

    def test_margins_measured_for_the_calibration(self):
        self.assertEqual(checked(corpus.scan(margin=36))[2], {'picture': [1]})
        self.assertEqual(round(first(checked(corpus.scan(margin=36))[0])['cover'], 2), 0.8)
        for margin, cover in ((72, 0.626), (89, 0.55)):
            raw, made, warned = checked(corpus.scan(margin=margin))
            self.assertEqual((warned, made['page'][0]['cover']), ({'picture': [1]}, cover), margin)
        # 432 x 612 points of 612 x 792: under COVER_AREA, and on a page with no text over BARE_AREA (D983)
        raw, made, warned = checked(corpus.scan(margin=90))
        self.assertEqual((warned, round(first(raw)['cover'], 3)), ({'picture': [1]}, 0.545))
        self.assertEqual(round(first(raw)['images'], 3), 0.545)

    def test_a_picture_of_a_page_inside_margins_is_a_picture(self):
        # refutation D976, the HIGH finding: a picture of a page set inside margins spans neither 90% of the width nor
        # of the height, so it covered 0.0 and warned nothing - the very page the warnings exist for
        # the refutation's own input: a 1950x2700 picture drawn at (72, 72), 468 x 648 points - Word's largest
        raw, made, warned = checked(corpus.scan((1950, 2700), margin=72))
        self.assertEqual((warned, round(first(raw)['cover'], 3), first(raw)['dpi']), ({'picture': [1]}, 0.626, 300.0))
        self.assertEqual(pc.page_check(made)['warnings'][0]['text'][:36], 'Page 1 is a scan or photo of a page,')
        for name, margins in corpus.WORD_MARGINS.items():
            for pixels in ((1950, 2700), (2480, 3508)):  # a Letter-shaped and an A4-shaped scan, pasted into Word
                with self.subTest(margins=name, pixels=pixels):
                    self.assertEqual(checked(corpus.pasted(margins, pixels))[2], {'picture': [1]})
        self.assertEqual(checked(corpus.scan(margin=72, strips=10))[2], {'picture': [1]})  # an inset scan in strips
        # the negative controls stay: four photos (0.42 x 0.38 of the page each) and a half-page figure
        self.assertEqual(checked(corpus.photo_grid())[2], {})
        raw, _made, warned = checked(corpus.figure(0.5))
        self.assertEqual((warned, first(raw)['cover']), ({}, 0.5))

    def test_on_a_page_with_no_text_a_picture_of_a_page_needs_only_bare_area(self):
        # the second refutation (D983, MEDIUM): on a page with no machine-readable text, a legal-size scan pasted into a
        # Letter Word file, a Letter scan in an A4 one, Word 2003's 1.25-inch margins, a phone screenshot and a
        # half-letter scan at its own size covered 0.49 to 0.53 - under COVER_AREA - and got "checked, no warnings"
        a4 = (595.276, 841.89)
        for name, data, share in (
                ('legal scan pasted', corpus.pasted(corpus.WORD_MARGINS['normal'], (2550, 4200)), 0.526),
                ('Letter scan in an A4 file', corpus.pasted((72, 72, 72, 72), (2550, 3300), pagesize=a4), 0.527),
                ('1.25-inch margins', corpus.pasted((90, 72, 90, 72), (2550, 3300)), 0.498),
                ('phone screenshot pasted', corpus.pasted(corpus.WORD_MARGINS['normal'], (1080, 1920)), 0.487),
                ('half-letter scan', corpus.picture_at((1650, 2550), 108, 90, 396, 612), 0.5),
                # the first repair's known limits: a landscape photo of a page pasted into Word, and a Letter scan
                # pasted inside 2-inch margins - which spans 70% of neither side (cover 0.0)
                ('landscape photo of a page', corpus.pasted(corpus.WORD_MARGINS['normal'], (4032, 3024)), 0.339),
                ('2-inch margins', corpus.pasted((144, 72, 144, 72), (1950, 2700)), 0.3),
                # a scan written as tiles (tiff2pdf): no tile spans the page (cover 0.0)
                ('2 x 2 tiles', corpus.tiles(2, 2), 1.0), ('3 x 3 tiles', corpus.tiles(3, 3), 1.0)):
            with self.subTest(page=name):
                raw, made, warned = checked(data)
                self.assertEqual(warned, {'picture': [1]})
                self.assertEqual(round(first(raw)['images'], 3), share)
                self.assertTrue(pc.page_check(made)['warnings'][0]['text'].startswith('Page 1 is a scan or photo of a page, so'))
        self.assertEqual(first(checked(corpus.tiles(2, 2))[0])['dpi'], 300.0)  # its tiles' resolution
        # a received stamp typed on the pasted scan (18 characters, under DRAWN_CHARS) leaves its page one with no
        # machine-readable text: still a picture; a 26-character caption makes it a page with text (COVER_AREA)
        legal = (corpus.WORD_MARGINS['normal'], (2550, 4200))
        raw, _made, warned = checked(corpus.pasted(*legal, stamp='RECEIVED 12/01/2026'))
        self.assertEqual(warned, {'picture': [1]})
        self.assertEqual((first(raw)['body'], round(first(raw)['images'], 3)), (18, 0.526))
        raw, _made, warned = checked(corpus.pasted(*legal, stamp='Figure 2: chest X-ray, PA view.'))
        self.assertEqual((warned, first(raw)['body'], first(raw)['images']), ({}, 26, None))
        # the controls: a half-page figure beside its caption (text: COVER_AREA), a photo of 3 x 2 inches alone (0.064),
        # a picture cropped to a 100-point box (0.021); a page with text measures no images share at all
        raw, _made, warned = checked(corpus.figure(0.5))
        self.assertEqual((warned, first(raw)['cover'], first(raw)['images']), ({}, 0.5, None))
        self.assertEqual(checked(corpus.picture_at((900, 600), 200, 400, 216, 144))[2], {})
        self.assertEqual(checked(corpus.cropped_form())[2], {})

    def test_a_multi_page_file_names_its_pages(self):
        data = corpus.joined(corpus.typed(), corpus.scan(), corpus.scan(ocr=40), corpus.form(), corpus.scan())
        raw, made, warned = checked(data)
        self.assertEqual(warned, {'picture': [2, 5], 'hidden_text': [3], 'form_fields': [4]})
        self.assertEqual([item['n'] for item in made['page']], [2, 3, 4, 5])


class FileTests(SimpleTestCase):
    def test_an_encrypted_file_is_tried_with_an_empty_password_only(self):
        self.assertEqual(pc.facts(corpus.encrypted()), {'ok': False, 'error': 'encrypted'})
        raw, _made, warned = checked(corpus.encrypted(user=''))
        self.assertEqual((raw['ok'], warned), (True, {}))

    def test_a_file_that_counts_more_pages_than_are_found_is_not_read(self):
        # R53-1, in the live version too: a scan whose page object is gone, or is no dictionary, read "checked" over the
        # pages beside it, where other readers show one page more
        def page(contents):
            return (b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents ' + contents + b' /Resources << /XObject '
                    b'<< /Im1 5 0 R >> ' + corpus.HELVETICA + b' >> >>')
        def file(count, second=page(b'6 0 R')):
            found = {1: b'<< /Type /Catalog /Pages 2 0 R >>', 2: b'<< /Type /Pages /Kids [3 0 R 7 0 R] /Count ' + count + b' >>',
                     3: page(b'4 0 R'), 4: corpus.stream(b'', corpus.typed_ops(40)), 5: corpus.gray_image(1700, 2200),
                     6: corpus.stream(b'', b'q 612 0 0 792 0 0 cm /Im1 Do Q'), 7: second, 8: b'2', 9: b'3'}
            return corpus.assemble({number: data for number, data in found.items() if data is not None})
        for name, data, read in (('the control', file(b'2'), True), ('its object gone', file(b'2', None), False),
                                 ('its object null', file(b'2', b'null'), False), ('one page more', file(b'3'), False),
                                 ('the control, by reference', file(b'8 0 R'), True), ('by reference', file(b'9 0 R'), False),
                                 ('counts too few', file(b'1'), True), ('counts nothing', file(b'/Two'), True)):
            with self.subTest(name):
                raw, made, warned = checked(data)
                self.assertEqual((raw['ok'], raw.get('kind')), (True, None) if read else (False, 'LostObject'))
                self.assertEqual((pc.page_check(made)['state'], warned),
                                 ('checked', {'picture': [2]}) if read else ('not_checked', {}))

    def test_a_page_a_damaged_object_stream_leaves_empty_is_unread(self):
        # release 5.2 (R52-5), the refutation of pypdf 7: it answers an object whose object stream is damaged with a null
        # and a line in its log alone, so a scan read as a blank page, "checked", which other readers mend and show;
        # 6.21.4 raised. Under each damage: the page's resources, a font, and the page itself (then the file is a page
        # short, and which one is not known)
        scan = {1: b'<< /Type /Catalog /Pages 2 0 R >>', 2: b'<< /Type /Pages /Kids [3 0 R 7 0 R] /Count 2 >>',
                3: b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources 5 0 R /Contents 4 0 R >>',
                4: corpus.stream(b'', b'q 612 0 0 792 0 0 cm /Im1 Do Q'), 5: b'<< /XObject << /Im1 6 0 R >> >>',
                6: corpus.gray_image(1700, 2200),
                7: b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 8 0 R /Resources '
                   b'<< /Font << /F1 9 0 R >> >> >>',
                8: corpus.stream(b'', corpus.typed_ops(40)),
                9: b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>'}
        empty = {**scan, 3: scan[3].replace(b'/Contents 4 0 R', b'/Contents [10 0 R 4 0 R]'), 10: b'null'}
        for objects, held in ((scan, (5,)), (scan, (9,)), (scan, (3, 5)), (scan, (7, 9)), (scan, (2, 3, 7)),
                              (empty, (5, 10))):  # the controls; in the last the file itself says null
            raw, _made, warned = checked(corpus.packed(objects, held))
            self.assertEqual((warned, [item['chars'] for item in raw['page']]), ({'picture': [1]}, [0, 1836]), held)
        for damage in ('type', 'missing', 'nested'):
            for held, unread, left in (((5,), 1, {}), ((9,), 2, {'picture': [1]})):
                with self.subTest(damage=damage, held=held):
                    raw, made, warned = checked(corpus.packed(scan, held, damage=damage))
                    self.assertEqual(([item['n'] for item in raw['page'] if not item['read']], warned), ([unread], left))
                    self.assertEqual(pc.page_check(made)['state'], 'partly_checked')
                    self.assertIn(f'Page {unread} could not be looked at for scans or hidden text.',
                                  pc.page_check(made)['text'])
            for held in ((3, 5), (7, 9), (2, 3, 7)):
                with self.subTest(damage=damage, held=held):
                    raw, made, _warned = checked(corpus.packed(scan, held, damage=damage))
                    self.assertEqual((raw['ok'], raw['error'], pc.page_check(made)['state']),
                                     (False, 'unreadable', 'not_checked'))

    def test_a_file_whose_update_pypdf_passes_over_is_not_read(self):
        # release 5.3 (R53-1), the refutation of release 5.2: one odd line in the newest cross-references and pypdf takes
        # an older state of the file for the whole, with a line in its log alone. A typed page read "checked" where every
        # other reader shows the scan with hidden text that replaced it
        for page in (True, False):
            raw, _made, warned = checked(corpus.updated(page=page))
            self.assertEqual((warned, first(raw)['hidden']), ({'hidden_text': [1]}, 1836))  # the control
            for how in ('entry', 'before', 'chain', 'hybrid', 'place') + (('header', 'count') if page else ()):
                with self.subTest(page=page, how=how):
                    raw, made, _warned = checked(corpus.updated(how, page=page))
                    self.assertEqual((raw['ok'], raw.get('error'), raw.get('kind')), (False, 'unreadable', 'PassedOver'))
                    self.assertEqual(pc.page_check(made)['state'], 'not_checked')
        # a header it cannot read and pypdf goes through the whole file for its objects: the last writing of one counts,
        # but one in an object stream, the page's first above, before any other
        for how in ('header', 'count'):
            raw, _made, warned = checked(corpus.updated(how, page=False))
            self.assertEqual((first(raw)['hidden'], warned), (1836, {'hidden_text': [1]}), how)
        # where it did not have to, an object in both places is no doubt: the newest cross-references name the page
        raw, _made, warned = checked(corpus.updated('packed'))
        self.assertEqual((first(raw)['hidden'], warned), (1836, {'hidden_text': [1]}))
        # and where a file holds one section of them, there is no other state of it
        typed = corpus.one_page(corpus.typed_ops(40), b'<< ' + corpus.HELVETICA + b' >>')
        for odd in (typed.replace(b' 00000 n \n', b'  00000 n\n'), typed.replace(b'trailer\n<< ', b'trailer\n<< /Prev null ')):
            self.assertNotEqual(odd, typed)
            raw, _made, warned = checked(odd)
            self.assertEqual((raw['ok'], first(raw)['chars'], warned), (True, 1836, {}))
        # but where it says it holds a part for newer readers alone, and that part is none
        raw, _made, _warned = checked(typed.replace(b'trailer\n<< ', b'trailer\n<< /XRefStm 9 '))
        self.assertEqual((raw['ok'], raw.get('kind')), (False, 'PassedOver'))

    def test_a_dictionary_pypdf_gives_up_part_of_the_way_leaves_its_pages_unread(self):
        # R53-1: a value it cannot read, nan where a number belongs, and pypdf leaves out the rest of the dictionary and of
        # the one that one stands in, with a line in its log alone: a scan with hidden text read as an empty page, "checked"
        layer = b'q 612 0 0 792 0 0 cm /Im1 Do Q ' + corpus.typed_ops(40, mode=3)
        kept = b'<< %s/XObject << %s/Im1 5 0 R >> ' + corpus.HELVETICA + b' >>'
        image = corpus.gray_image(1700, 2200)
        for odd, resources, media in ((b'', kept % (b'', b''), b'[0 0 612 792]'),  # the control
                                      (b'in the page', kept % (b'', b''), b'[0 0 612 792] /UserUnit nan'),
                                      (b'in its resources', kept % (b'/Made nan ', b''), b'[0 0 612 792]'),
                                      (b'among its pictures', kept % (b'', b'/Im0 nan '), b'[0 0 612 792]')):
            with self.subTest(odd):
                raw, made, warned = checked(corpus.one_page(layer, resources, objects={5: image}, media=media))
                if odd:
                    self.assertEqual((raw['ok'], raw.get('error'), raw.get('kind')), (False, 'unreadable', 'CutShort'))
                    self.assertEqual(pc.page_check(made)['state'], 'not_checked')
                else:
                    self.assertEqual(warned, {'hidden_text': [1]})
        # in an object the second page names: that page, and the third that names it too, which pypdf reads no second time
        def page(resources, more=b''):
            return b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources ' + resources + b' /Contents 4 0 R ' + more + b' >>'
        whole = kept % (b'', b'')
        pages = {1: b'<< /Type /Catalog /Pages 2 0 R >>', 2: b'<< /Type /Pages /Kids [3 0 R 6 0 R 7 0 R] /Count 3 >>',
                 3: page(whole), 4: corpus.stream(b'', layer), 5: image, 6: page(b'8 0 R'), 7: page(b'8 0 R')}
        for shared, unread in ((whole, []), (kept % (b'', b'/Im0 nan '), [2, 3]),
                               (whole[:-3] + b' /ExtGState << /G1 << /ca nan >> >> >>', [2, 3])):
            with self.subTest(shared=shared):
                raw, _made, warned = checked(corpus.assemble({**pages, 8: shared}))
                self.assertEqual(([item['n'] for item in raw['page'] if not item['read']], warned),
                                 (unread, {'hidden_text': [n for n in (1, 2, 3) if n not in unread]}))
        # an annotation's own holds no page: a link's border, on the first of two
        noted = {**pages, 3: page(whole, b'/Annots [9 0 R]'), 8: whole,
                 9: b'<< /Type /Annot /Subtype /Link /Rect [0 0 9 9] /Border nan >>'}
        self.assertEqual(checked(corpus.assemble(noted))[2], {'hidden_text': [1, 2, 3]})

    def test_what_pypdf_tells_its_log_alone_is_heard_whatever_logging_is_set_to(self):
        # R53-1: the words are read in the pinned version's own source, each in one of its calls; the check hears them
        # through pypdf's own hook, which it puts back, and nothing of a message is kept but which of the four it was
        from pypdf import _reader, _utils
        from pypdf.generic import _base, _data_structures
        for module, spoken in ((_reader, (*pc.PASSED_OVER, pc.REBUILT)), (_data_structures, (pc.CUT_SHORT,)), (_base, pc.MISREAD)):
            calls = [node.args[0].value for node in ast.walk(ast.parse(Path(module.__file__).read_text()))
                     if isinstance(node, ast.Call) and getattr(node.func, 'id', '') == 'logger_warning'
                     and isinstance(node.args[0], ast.Constant)]
            for words in spoken:
                self.assertTrue([said for said in calls if words in said], words)
        level = logging.root.manager.disable
        self.addCleanup(logging.disable, level)
        for off in (logging.NOTSET, logging.CRITICAL):
            logging.disable(off)
            self.assertEqual(pc.facts(corpus.updated('entry')), {'ok': False, 'error': 'unreadable', 'kind': 'PassedOver'})
        logging.disable(level)
        with self.assertNoLogs('pypdf', 'WARNING'):
            self.assertEqual(pc._check(corpus.updated('entry'), 30)['kind'], 'PassedOver')
        for module in (_reader, _base, _data_structures):
            self.assertIs(module.logger_warning, _utils.logger_warning)
        heard = pc._Heard()
        heard('Object %(id)s not defined.', source='pypdf._reader', id=corpus.PLANTED, value='5')
        heard('%(exception)r', source='pypdf.generic._data_structures', exception=corpus.PLANTED)  # one key: read on
        heard(pc.MISREAD[0], source='pypdf.generic._base', value='-')  # 0 to other readers too
        self.assertEqual(vars(heard), dict.fromkeys(('passed_over', 'cut_short', 'misread', 'rebuilt'), False))
        for told, message, filled in (  # each sets its own and no other
                ('passed_over', 'entry %(num)d in Xref table invalid but object found', {'num': 4}),
                ('cut_short', '%(exception)s', {'exception': corpus.PLANTED}),
                ('misread', pc.MISREAD[1], {'value': '--5.0'}), ('rebuilt', 'parsing for Object Streams', {})):
            heard = pc._Heard()
            heard(message, source='pypdf', **filled)
            self.assertEqual([fact for fact, said in vars(heard).items() if said], [told])

    def test_a_page_whose_resources_are_named_and_not_found_is_unread(self):
        # R53-1: pypdf reads no text of such a page; other readers mend the file, or show the text in a font of their own
        for resources, read in ((b'9 0 R', False), (b'8 0 R', False), (b'null', False), (b'7 0 R', True),
                                (b'<< ' + corpus.HELVETICA + b' >>', True)):
            with self.subTest(resources=resources):
                raw, _made, warned = checked(corpus.one_page(corpus.typed_ops(40), resources, objects={
                    7: b'<< ' + corpus.HELVETICA + b' >>', 8: b'null'}))
                self.assertEqual((raw['ok'], first(raw)['read'], warned), (True, read, {}))

    def test_a_page_whose_contents_are_no_stream_is_unread(self):
        # R52-5: one damaged letter in a stream's dictionary leaves /Contents, or a part of it, a plain dictionary: pypdf 7
        # reads the page as an empty one; a null, or no /Contents, is a blank page in every reader
        words = corpus.stream(b'', corpus.typed_ops(40))
        for contents, read, chars in ((words, True, 1836), (b'<< /Length 9 >>', False, None), (b'(words)', False, None),
                                      (b'[8 0 R 9 0 R]', False, None), (b'[8 0 R 10 0 R]', True, 1836),
                                      (b'[8 0 R]', True, 1836), (b'[]', True, 0), (b'null', True, 0)):
            with self.subTest(contents=contents[:20]):
                raw, made, warned = checked(corpus.one_page(b'', b'<< ' + corpus.HELVETICA + b' >>', objects={
                    4: contents, 8: words, 9: b'<< /Length 9 >>', 10: b'null'}))
                self.assertEqual((first(raw)['read'], first(raw).get('chars'), warned), (read, chars, {}))
                self.assertEqual(pc.page_check(made)['state'], 'checked' if read else 'not_checked')

    def test_a_file_that_is_not_a_pdf(self):
        for data in (b'hello', b'', 'a string', None, b'PK\x03\x04 a zip'):
            self.assertEqual(pc.facts(data), {'ok': False, 'error': 'not_a_pdf'})
        raw = pc.facts(b'%PDF-1.7\n' + corpus.PLANTED.encode() + b' nothing else')
        self.assertEqual((raw['ok'], raw['error']), (False, 'unreadable'))

    def test_more_than_200_pages_is_partly_checked(self):
        raw, made, _warned = checked(corpus.typed(lines=5, pages=205))
        self.assertEqual((raw['pages'], len(raw['page']), made['checked']), (205, 200, 200))
        self.assertEqual(pc.page_check(made)['state'], 'partly_checked')
        self.assertEqual(pc.page_check(made)['text'], 'Pages 201–205 could not be looked at for scans or hidden text.')

    def test_the_pdfs_other_tests_build_read_as_their_pages_show(self):
        expected = {
            'ehr print, form header': (refute2.ehr_print_with_form_header(), {}),
            'copied-forward, form header': (refute2.copied_forward_dos_with_form_header(), {}),
            'visit line in a form': (refute2.p1_moved('form xobject'), {}),
            'visit line rotated (upright majority)': (refute2.p1_moved('rotated'), {}),
            # a scanned strip of 15% of the page beside no text: not a covering picture (a known limit)
            'scanned strip, then typed': (refute2.scanned_visit_then_typed_summary(), {}),
            'filled form': (refute2.filled_form(), {'form_fields': [1]}),
            'split year': (refute1.split_year_pdf(), {}),
            'blank': (bulk_support.blank_pdf(), {}),
            'a typed note': (bulk_support.note('POST-OPERATIVE VISIT (synthetic)', 'Date: 10/14/2026'), {}),
        }
        for name, (data, kinds) in expected.items():
            with self.subTest(name=name):
                raw, _made, warned = checked(data)
                self.assertTrue(raw['ok'])
                self.assertEqual(warned, kinds)


class ContainmentTests(SimpleTestCase):
    def test_crafted_bytes_never_raise_and_every_number_is_finite(self):
        for name, data in corpus.broken_numbers():
            with self.subTest(name=name):
                raw = pc.facts(data)
                self.assertTrue(finite(raw), raw)
                json.dumps(pc.record(raw, SHA), allow_nan=False)
                self.assertNotIn(corpus.PLANTED, json.dumps(raw))
                for item in raw.get('page', []):
                    self.assertTrue(all(not isinstance(value, str) for value in item.values()))

    def test_what_the_crafted_pages_read_as(self):
        found = {name: pc.facts(data) for name, data in corpus.broken_numbers()}
        self.assertEqual(first(found['infinite matrix'])['cover'], 0.0)  # an image placed by infinities covers nothing
        self.assertEqual(first(found['zero page box'])['cover'], 0.0)
        self.assertEqual(first(found['zero page box'])['wide'], False)
        self.assertEqual(first(found['huge widths'])['cover'], 1.0)
        self.assertLess(pc.record(found['huge widths'], SHA)['page'][0]['dpi'], math.inf)
        self.assertEqual(first(found['non-numeric render mode'])['hidden'], 0)
        for name in ('rotate a name', 'rotate 45', 'rotate infinite'):
            self.assertEqual(first(found[name])['rotate'], 0, name)
        for name in ('user unit text', 'user unit zero'):
            self.assertEqual(first(found[name])['dpi'], 200.0, name)  # read as 1
        self.assertEqual(first(found['cyclic forms'])['cover'], 1.0)  # pypdf's own cycle guard; the scan still seen
        self.assertEqual(found['deep saves']['page'], [{'n': 1, 'read': False}])  # past STACK_DEPTH: unread
        self.assertEqual(first(found['finite numbers past a float'])['cover'], 0.0)  # an overflowing cm is left out
        self.assertEqual(found["integers past pypdf's number limit"]['error'], 'unreadable')

    def test_a_planted_word_never_reaches_the_facts_or_any_log(self):
        files = [corpus.planted_everywhere(), corpus.form(value=corpus.PLANTED, name=corpus.PLANTED),
                 b'%PDF-1.7\n' + corpus.PLANTED.encode() + b'\n1 0 obj << /Type /' + corpus.PLANTED.encode() + b' >>',
                 *(data for _name, data in corpus.broken_numbers())]
        with everything_written() as written:
            answers = [pc.facts(data) for data in files]
            records = [pc.record(answer, SHA) for answer in answers]
            with mock.patch.object(pc, '_check', greedy):  # an overrun on the way too
                failing = pc.facts(files[0], memory_bytes=128 * 1024 * 1024)
            with mock.patch.object(pc, '_check', telling):
                pc.facts(files[0])
            output = written()
        for marker in (b'CHILD-MARKER-LOG', b'CHILD-MARKER-FD2', b'CHILD-MARKER-FD1'):
            self.assertIn(marker, output)  # the capture sees what the bounded child writes
        self.assertEqual(failing, {'ok': False, 'error': 'memory'})
        self.assertIn(b'PdfStreamError', output)  # the capture works: the class name of the unreadable file is in it
        self.assertNotIn(corpus.PLANTED.encode(), output)
        self.assertNotIn(corpus.PLANTED, json.dumps(answers) + json.dumps(records))
        self.assertEqual(pc.page_check(records[0])['warnings'][0]['kind'], 'picture')

    def test_a_child_error_is_logged_by_its_class_never_its_message(self):
        with self.assertLogs('studio.pagecheck', level='INFO') as logs:
            raw = pc.facts(b'%PDF-1.7\n' + corpus.PLANTED.encode())
        self.assertEqual(raw['error'], 'unreadable')
        self.assertNotIn(corpus.PLANTED, '\n'.join(logs.output))
        self.assertEqual(len(logs.output), 1)

    def test_pypdf_is_pinned_at_the_version_the_visitor_was_written_against(self):
        # written on 6.21.4; 7.4.2 (release 5.2, CVE-2026-150312) gave the same facts on 615 of 616 PDFs that are not built
        # to break a reader, and on the 616th (a 48-bit key) says encrypted where 6.21.4 could not read it. On PDFs built
        # to break one it leaves out what 6.21.4 read or raised on, with a line in its log alone: _unread, _lost, _page
        self.assertIn('pypdf==7.4.2', (ROOT / 'requirements.in').read_text().splitlines())
        self.assertIn('pypdf==7.4.2', (ROOT / 'requirements.txt').read_text())
        import pypdf
        self.assertEqual(pypdf.__version__, '7.4.2')


def telling(data, soft_seconds):
    """A child that writes a marker through a logger, to stderr and to stdout (the capture's positive control)."""
    logging.getLogger('studio.pagecheck').warning('CHILD-MARKER-LOG')
    os.write(2, b'CHILD-MARKER-FD2\n')
    os.write(1, b'CHILD-MARKER-FD1\n')
    return {'ok': True, 'pages': 0, 'fields': 0, 'xfa': False, 'page': [], 'late': False}


def slow(data, soft_seconds):
    time.sleep(30)
    return {'ok': True}


def greedy(data, soft_seconds):
    hoard = []
    while True:
        hoard.append(bytearray(64 * 1024 * 1024))


class LimitTests(SimpleTestCase):
    def test_past_its_time_or_its_memory_the_file_is_not_checked(self):
        with mock.patch.object(pc, '_check', slow):
            started = time.monotonic()
            self.assertEqual(pc.facts(corpus.typed(), seconds=1), {'ok': False, 'error': 'time'})
            self.assertLess(time.monotonic() - started, 10)
        with mock.patch.object(pc, '_check', greedy):
            self.assertEqual(pc.facts(corpus.typed(), memory_bytes=128 * 1024 * 1024),
                             {'ok': False, 'error': 'memory'})
        self.assertTrue(dates._TEXT_TURN.acquire(blocking=False))  # the turn was given back each time
        dates._TEXT_TURN.release()

    def test_the_soft_deadline_returns_what_was_read(self):
        raw = pc.facts(corpus.typed(pages=3), soft_seconds=0)
        self.assertEqual((raw['ok'], raw['late'], raw['page']), (True, True, [{'n': n, 'read': False} for n in (1, 2, 3)]))
        made = pc.record(raw, SHA)
        self.assertEqual((made['ok'], made['error']), (False, 'time'))  # not one page read: not checked, in time
        real = pc._page

        def then_late(*args):
            found = real(*args)
            time.sleep(0.6)  # the deadline passes once page 1 is read
            return found

        with mock.patch.object(pc, '_page', then_late):
            part = pc._read(corpus.typed(pages=3), time.monotonic() + 0.5)  # the child's own reading, in-process
        self.assertEqual([item['read'] for item in part['page']], [True, False, False])
        self.assertTrue(part['late'])
        self.assertEqual(pc.page_check(pc.record(part, SHA))['text'], 'Pages 2 and 3 could not be looked at for scans or hidden text.')

    def test_a_page_past_the_deadline_mid_page_is_unread(self):
        visitor = pc._Visitor((0, 0, 612, 792), 0, 1.0, time.monotonic() - 1, {})
        with self.assertRaises(pc._Deadline):
            for _ in range(pc.CLOCK_EVERY + 1):
                visitor.before(b'q', [], None, list(pc.IDENTITY))
        self.assertTrue(visitor.broken)
        visitor = pc._Visitor((0, 0, 612, 792), 0, 1.0, time.monotonic() - 1, {})
        visitor.dos.append(True)  # inside a form, where pypdf would swallow it: no raise, the page is unread
        for _ in range(pc.CLOCK_EVERY + 1):
            visitor.before(b'q', [], None, list(pc.IDENTITY))
        self.assertTrue(visitor.broken)
        self.assertEqual(visitor.facts(1, 10, 0), {'n': 1, 'read': False})

    def test_the_visitor_never_raises_on_wrong_types(self):
        visitor = pc._Visitor((0, 0, 612, 792), 0, 1.0, time.monotonic() + 60, {'/XObject': 'not a dict'})
        for operator, operands in ((b'cm', ['a', 'b']), (b'Tr', [True]), (b'Tf', [None]), (b'Do', [3]),
                                   (b'TJ', ['x']), (b'"', [1]), (b'INLINE IMAGE', ['not', 'a', 'dict']),
                                   (b'gs', [{}]), (b'Q', []), (b'Do', None)):
            visitor.before(operator, operands, None, ['junk'])
            visitor.after(operator, operands, None, ['junk'])
        self.assertFalse(visitor.broken)
        self.assertEqual(visitor.facts(1, 0, 0)['read'], True)


class TurnTests(SimpleTestCase):
    """The date stage's PDF reads and the page check take one turn (dates._TEXT_TURN): one bounded child at a time per
    worker process, so two children of PDF_TEXT_MEMORY_BYTES never run at once."""

    def test_the_check_waits_for_the_date_stages_turn_and_then_says_busy(self):
        self.assertTrue(dates._TEXT_TURN.acquire(blocking=False))
        try:
            started = time.monotonic()
            self.assertEqual(pc.facts(corpus.typed(), wait_seconds=0.3), {'ok': False, 'error': 'busy'})
            self.assertGreaterEqual(time.monotonic() - started, 0.25)
        finally:
            dates._TEXT_TURN.release()

    def test_the_wait_for_the_turn_grows_with_the_documents_coded_at_once(self):
        # the re-attack's R46C-3 (probe_turn_busy.py): the wait was a fixed 150 s, so with the installer's 8 documents
        # at once 4 of 8 heavy documents' checks were not made (busy), none with 4. It grows as the worker's wait for
        # the converter does: one child's longest turn (its 45 s clock and 5 s) for each other document - release
        # 4.5's 150 s at the settings default of 4 - at least one turn
        for figure, wait in ((4, 150), (8, 350), (2, 50), (1, 50)):
            with self.subTest(figure=figure), override_settings(CONCURRENT_DOCUMENTS=figure):
                self.assertEqual(pc.turn_wait_seconds(), wait)
        self.assertEqual(pc.TURN_SECONDS, pc.SECONDS + 5)
        # facts waits that long when it is given no wait, then says busy
        self.assertTrue(dates._TEXT_TURN.acquire(blocking=False))
        try:
            with override_settings(CONCURRENT_DOCUMENTS=3), mock.patch.object(pc, 'TURN_SECONDS', 0.2):
                started = time.monotonic()
                self.assertEqual(pc.facts(corpus.typed()), {'ok': False, 'error': 'busy'})
                waited = time.monotonic() - started
        finally:
            dates._TEXT_TURN.release()
        self.assertGreaterEqual(waited, 0.35)  # two turns of 0.2 s
        self.assertLess(waited, 5)

    def test_the_turn_is_held_while_the_child_runs(self):
        seen = []
        real = bounded.run_bounded

        def watched(*args, **kwargs):
            free = dates._TEXT_TURN.acquire(blocking=False)
            if free:
                dates._TEXT_TURN.release()
            seen.append(free)
            return real(*args, **kwargs)

        with mock.patch.object(bounded, 'run_bounded', watched):
            self.assertTrue(pc.facts(corpus.typed())['ok'])
        self.assertEqual(seen, [False])

    def test_the_date_stage_waits_for_a_running_check(self):
        def held(data, soft_seconds):
            time.sleep(1.5)
            return {'ok': True, 'pages': 0, 'fields': 0, 'xfa': False, 'page': [], 'late': False}

        answers = []
        with mock.patch.object(pc, '_check', held):
            runner = threading.Thread(target=lambda: answers.append(pc.facts(corpus.typed())))
            runner.start()
            time.sleep(0.3)
            started = time.monotonic()
            texts = dates.pdf_texts(corpus.typed())
            waited = time.monotonic() - started
            runner.join()
        self.assertTrue(texts['ok'])
        self.assertGreaterEqual(waited, 0.9)
        self.assertTrue(answers[0]['ok'])

    def test_the_limits_are_the_date_stages(self):
        self.assertEqual((pc.MAX_PAGES, pc.SECONDS, pc.MEMORY_BYTES), (200, 45, 768 * 1024 ** 2))
        self.assertEqual((pc.MAX_PAGES, pc.SECONDS, pc.MEMORY_BYTES),
                         (dates.PDF_PAGES, dates.PDF_TEXT_SECONDS, dates.PDF_TEXT_MEMORY_BYTES))
        self.assertEqual(pc.SOFT_SECONDS, 38)
        self.assertLess(pc.SOFT_SECONDS, pc.SECONDS)
