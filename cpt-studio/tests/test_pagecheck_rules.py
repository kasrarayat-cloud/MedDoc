"""Release 4.5's page warnings, the rules and the words (studio/pagecheck.py): every kind over hand-made facts with its
negative controls, the stored record (numbers, booleans and fixed words only; every number finite), the three states
every surface tells apart (no check, not checked, checked or partly checked), the line note (rule C4) and the grouped
wording - built once here, printed as given by the page, the PDF report, the API and the console. The thresholds are
pinned: they were calibrated on the synthetic corpus (tests/test_pagecheck_facts.py) and are frozen. No database, no
PDF: the facts here are written by hand."""
import json
import math
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from studio import pagecheck as pc

SHA = 'a' * 64


def page(n=1, **facts):
    """One read page's facts as the bounded child returns them: a typed upright portrait page unless told otherwise -
    every character it shows in its body (body: chars - hidden) unless ``body`` says how many do (the rest are in its
    edge bands: a header, a footer)."""
    base = {'n': n, 'read': True, 'chars': 1500, 'hidden': 0, 'cover': 0.0, 'dpi': None, 'paints': 0,
            'turn': [1500, 0, 0, 0], 'rotate': 0, 'wide': False, 'widgets': 0}
    made = {**base, **facts}
    made.setdefault('body', max(made['chars'] - made['hidden'], 0) if isinstance(made['chars'], int)
                    and isinstance(made['hidden'], int) else 0)
    return made


SCAN = {'chars': 0, 'cover': 1.0, 'dpi': 300.0, 'turn': [0, 0, 0, 0]}  # a picture-only page at 300 dpi
OCR = {'chars': 1400, 'hidden': 1400, 'cover': 1.0, 'dpi': 300.0}  # a scan with its scanner's hidden text


def kinds(**facts):
    return pc.page_kinds(pc.entry(page(**facts)))


def raw(*pages_, total=None, **document):
    return {'ok': True, 'pages': total if total is not None else len(pages_), 'fields': 0, 'xfa': False,
            'page': list(pages_), **document}


def stored(*pages_, total=None, **document):
    return pc.record(raw(*pages_, total=total, **document), SHA)


# the per-line rule's note on an uncited line (the lead's D988), alone: it names no kind and no page - and says what is
# known, sending the member to the document (the lead's D995), in release 4.6's plain words (R46-6)
UNCITED_NOTE = {'kinds': [], 'pages': [],
                'text': 'The quotes for this code were not matched to the file word for word. Compare them with the '
                        'document before approving.'}


def templates() -> dict:
    """Every sentence template studio.pagecheck words the pages with, by name: each warning's pair (one page, several
    pages), the panel's sentences, the line notes and their segments."""
    out = {f'WARNING_WORDS[{kind}][{n}]': text for kind, pair in pc.WARNING_WORDS.items() for n, text in enumerate(pair)}
    for name in ('PICTURE_MAYBE_WORDS', 'PICTURE_TEXT_WORDS', 'HIDDEN_PICTURE_WORDS', 'HIDDEN_ONLY_WORDS',
                 'HIDDEN_PICTURE_SHOWN_WORDS', 'HIDDEN_SHOWN_WORDS', 'SIDEWAYS_WIDE_WORDS', 'UNCHECKED_WORDS'):
        out.update({f'{name}[{n}]': text for n, text in enumerate(getattr(pc, name))})
    out.update({f'NOTE_SEGMENTS[{key}][{n}]': text for key, pair in pc.NOTE_SEGMENTS.items()
                for n, text in enumerate(pair)})
    for name in ('XFA_WORDS', 'NOT_CHECKED_WORDS', 'CODED_BEFORE_WORDS', 'NOTE_UNCITED', 'NOTE_UNCHECKED', 'NOTE_HIDDEN',
                 'NOTE_HIDDEN_MAYBE', 'NOTE_POSSIBLE'):
        out[name] = getattr(pc, name)
    return out


def sentences() -> dict:
    """Every sentence and short word a member reads of the page check, rendered: each template in both numbers, each
    reason a check was not made, each line note over each segment and noun, the reports' short words, and the PDF
    report's own words (studio.physician_report)."""
    from studio import physician_report
    out = {}
    for name, text in templates().items():
        if '{segments}' not in text and '{noun}' not in text:
            out[name] = text.format(pages='Pages 2 and 4' if name.endswith('[1]') else 'Page 2',
                                    why=pc.NOT_CHECKED_WHY_ELSE)
    out.update({f'NOT_CHECKED_WORDS ({error})': pc.NOT_CHECKED_WORDS.format(why=why)
                for error, why in pc.NOT_CHECKED_WHY.items()})
    for key, pair in pc.NOTE_SEGMENTS.items():
        for n, segment in enumerate(pair):
            segments = segment.format(pages='pages 2 and 4' if n else 'page 2')
            for noun in pc.NOUNS:
                out[f'NOTE_UNCHECKED ({key}, {n}, {noun})'] = pc.NOTE_UNCHECKED.format(
                    noun=noun, segments=segments, page='pages' if n else 'page')
                out[f'NOTE_POSSIBLE ({key}, {n}, {noun})'] = pc.NOTE_POSSIBLE.format(
                    noun=noun, segments=segments, that='those pages' if n else 'that page')
    for noun in pc.NOUNS:
        out[f'NOTE_UNCITED ({noun})'] = pc.NOTE_UNCITED.format(noun=noun)
        for name in ('NOTE_HIDDEN', 'NOTE_HIDDEN_MAYBE'):
            out[f'{name} ({noun})'] = getattr(pc, name).format(noun=noun, pages='page 3', page='page', shows='shows')
            out[f'{name} ({noun}, several)'] = getattr(pc, name).format(noun=noun, pages='pages 3 and 8', page='pages',
                                                                        shows='show')
    out.update({f'QUOTE_SHORT[{kind}]': words for kind, words in pc.QUOTE_SHORT.items()})
    out.update({'QUOTE_SHORT_MAYBE': pc.QUOTE_SHORT_MAYBE, 'CITED_SHORT': pc.CITED_SHORT,
                'CITED_SHORT_MAYBE': pc.CITED_SHORT_MAYBE, 'NOTE_SHORT_POSSIBLE': pc.NOTE_SHORT_POSSIBLE,
                'REVIEW_QUOTE': physician_report.REVIEW_QUOTE, 'PAGE_CHECKS_TITLE': physician_report.PAGE_CHECKS_TITLE,
                'PAGE_CHECKS_SIDE': physician_report.PAGE_CHECKS_SIDE,
                # the repair round (R46-LENS-8): the review-scope rows of the uncited quotes, in the same words
                'SCOPE_QUOTED': physician_report.SCOPE_QUOTED, 'SCOPE_MIXED': physician_report.SCOPE_MIXED})
    return out


class ThresholdTests(SimpleTestCase):
    def test_the_calibrated_thresholds_are_pinned(self):
        self.assertEqual(pc.VERSION, 'cptstudio-page-check@3')
        self.assertEqual((pc.COVER_SPAN, pc.COVER_AREA, pc.BARE_AREA), (0.7, 0.55, 0.25))
        self.assertEqual((pc.PICTURE_CHARS, pc.HIDDEN_CHARS), (200, 50))
        self.assertEqual((pc.DRAWN_CHARS, pc.DRAWN_PAINTS), (20, 1000))
        self.assertEqual(pc.LOW_DPI, 150)
        self.assertEqual((pc.TURN_CHARS, pc.TURN_TOLERANCE), (20, 30))
        self.assertEqual((pc.STAMP_CHARS, pc.EDGE_BAND), (50, 0.08))

    def test_the_kinds_states_and_errors_are_fixed_words(self):
        self.assertEqual(pc.KINDS, ('picture', 'drawn_text', 'hidden_text', 'low_resolution', 'sideways', 'form_fields',
                                    'xfa'))
        self.assertEqual(pc.NOTE_KINDS, ('picture', 'drawn_text', 'hidden_text', 'form_fields'))
        self.assertEqual(pc.STATES, ('checked', 'partly_checked', 'not_checked'))
        self.assertEqual(pc.ERRORS, ('not_a_pdf', 'encrypted', 'unreadable', 'time', 'memory', 'busy', 'failed'))
        self.assertEqual(pc.LASTING_ERRORS, ('not_a_pdf', 'encrypted', 'unreadable'))


class KindTests(SimpleTestCase):
    def test_a_typed_page_and_a_blank_page_get_nothing(self):
        self.assertEqual(kinds(), [])
        self.assertEqual(kinds(chars=0, turn=[0, 0, 0, 0]), [])  # blank: no text, no picture, no paths

    def test_picture_needs_a_covering_picture_little_text_and_little_hidden_text(self):
        self.assertEqual(kinds(**SCAN), ['picture'])
        self.assertEqual(kinds(**{**SCAN, 'chars': 199, 'turn': [199, 0, 0, 0], 'body': 0}), ['picture'])  # a fax line
        self.assertEqual(kinds(**{**SCAN, 'chars': 200, 'turn': [200, 0, 0, 0]}), [])  # letterhead under real text
        # not covering: a half-page figure and its caption
        self.assertEqual(kinds(**{**SCAN, 'cover': 0.549, 'chars': 31, 'turn': [31, 0, 0, 0]}), [])
        self.assertEqual(kinds(**{**SCAN, 'cover': 0.55}), ['picture'])  # a scan inside 89-point margins

    def test_on_a_page_with_no_text_images_of_any_size_over_bare_area_are_a_picture(self):
        # the second refutation (D983, MEDIUM): on a page with no machine-readable text the area bar protects no typed
        # page, yet a legal-size or A4 scan, a phone screenshot or a half-letter scan inside a page's margins (0.49 to
        # 0.53 of it) got the all-clear
        self.assertEqual(kinds(**{**SCAN, 'cover': 0.0, 'images': 0.25}), ['picture'])
        self.assertEqual(kinds(**{**SCAN, 'cover': 0.0, 'images': 0.249}), [])
        self.assertEqual(kinds(**{**SCAN, 'cover': 0.526}), ['picture'])  # no images share stored: its cover is a floor
        # a header or footer band leaves a page bare, as does a scrap under DRAWN_CHARS - a received stamp typed in
        # its body, a hidden fragment - but not DRAWN_CHARS outside the bands, shown or hidden
        self.assertEqual(kinds(**{**SCAN, 'cover': 0.5, 'images': 0.5, 'chars': 35, 'body': 0}), ['picture'])
        self.assertEqual(kinds(**{**SCAN, 'cover': 0.5, 'images': 0.5, 'chars': 19, 'body': 19}), ['picture'])
        self.assertEqual(kinds(**{**SCAN, 'cover': 0.5, 'images': 0.5, 'chars': 19, 'hidden': 19}), ['picture'])
        self.assertEqual(kinds(**{**SCAN, 'cover': 0.5, 'images': 0.5, 'chars': 20, 'body': 20}), [])
        self.assertEqual(kinds(**{**SCAN, 'cover': 0.5, 'images': 0.5, 'chars': 40, 'hidden': 40}), [])

    def test_a_picture_is_sure_beside_a_band_or_a_stamp_and_may_be_one_beside_body_text(self):
        # refutation D976 (MEDIUM): 143 characters of body text on a letterhead picture are not surely a picture of a
        # page; the second refutation (D983, MEDIUM): nor is a scan with a typed e-signature line in its body surely not
        # one - their facts are the same, so both get the soft words, and neither an all-clear
        def sure(**facts):
            entry = pc.entry(page(**facts))
            return pc.page_kinds(entry), pc.picture_sure(entry)

        self.assertEqual(sure(**{**SCAN, 'chars': 143, 'turn': [143, 0, 0, 0], 'body': 143}), (['picture'], False))
        # a band, and a stamp
        self.assertEqual(sure(**{**SCAN, 'chars': 143, 'turn': [143, 0, 0, 0], 'body': 0}), (['picture'], True))
        self.assertEqual(sure(**{**SCAN, 'chars': 199, 'turn': [199, 0, 0, 0], 'body': 49}), (['picture'], True))
        self.assertEqual(sure(**{**SCAN, 'chars': 199, 'turn': [199, 0, 0, 0], 'body': 50}), (['picture'], False))
        # band text never counts toward PICTURE_CHARS (D983, LOW): a scan whose header and footer bands hold 232
        # characters is still surely a picture, and 199 in its body beside 121 in its bands may be one...
        self.assertEqual(sure(**{**SCAN, 'chars': 232, 'turn': [0, 0, 0, 0], 'body': 0}), (['picture'], True))
        self.assertEqual(sure(**{**SCAN, 'chars': 320, 'turn': [199, 0, 0, 0], 'body': 199}), (['picture'], False))
        # ...while 200 outside the bands, shown or hidden, are a typed page's
        self.assertEqual(kinds(**{**SCAN, 'chars': 200, 'turn': [200, 0, 0, 0], 'body': 200}), [])
        self.assertEqual(kinds(**{**SCAN, 'chars': 200, 'hidden': 49, 'turn': [200, 0, 0, 0], 'body': 151}), [])

    def test_a_see_through_picture_alone_makes_a_page_beside_body_text_one_that_may_be_a_picture(self):
        # the second refutation (D983, LOW): a see-through picture (solid under COVER_AREA, cover over it) is surely a
        # picture of a page only where the body shows no text (under DRAWN_CHARS); beside body text it may be one
        def sure(**facts):
            entry = pc.entry(page(**facts))
            return pc.page_kinds(entry), pc.picture_sure(entry)

        clear = {**SCAN, 'solid': 0.0}
        self.assertEqual(sure(**{**clear, 'chars': 27, 'turn': [27, 0, 0, 0]}), (['picture'], False))
        self.assertEqual(sure(**{**clear, 'chars': 19, 'turn': [19, 0, 0, 0]}), (['picture'], True))
        self.assertEqual(sure(**clear), (['picture'], True))
        self.assertEqual(sure(**{**SCAN, 'solid': 0.55, 'chars': 27, 'turn': [27, 0, 0, 0]}), (['picture'], True))
        self.assertEqual(sure(**{**SCAN, 'chars': 27, 'turn': [27, 0, 0, 0]}), (['picture'], True))  # stored: its cover
        self.assertEqual(pc.entry(page(**{**SCAN, 'solid': 1.0, 'cover': 0.6}))['solid'], 0.6)  # never over the cover

    def test_hidden_text_behind_a_picture_is_hidden_text_not_picture(self):
        self.assertEqual(kinds(**OCR), ['hidden_text'])
        self.assertEqual(kinds(**{**OCR, 'chars': 49, 'hidden': 49}), ['picture'])
        self.assertEqual(kinds(**{**OCR, 'chars': 50, 'hidden': 50}), ['hidden_text'])

    def test_hidden_text_needs_half_of_the_pages_text_with_or_without_a_picture(self):
        self.assertEqual(kinds(chars=100, hidden=50, turn=[100, 0, 0, 0]), ['hidden_text'])  # no picture: still counts
        self.assertEqual(kinds(chars=100, hidden=49, turn=[100, 0, 0, 0]), [])
        self.assertEqual(kinds(hidden=750), ['hidden_text'])  # half of 1,500
        self.assertEqual(kinds(hidden=749), [])
        # refutation D976 (MEDIUM): a typed letter whose card picture a recognize-text pass covered with 112 hidden
        # characters among 1,482 is not hidden_text - nor is a covered page with a hidden fragment, which is a picture
        self.assertEqual(kinds(chars=1482, hidden=112, turn=[1482, 0, 0, 0]), [])
        self.assertEqual(kinds(**{**SCAN, 'chars': 150, 'hidden': 60, 'turn': [150, 0, 0, 0]}), ['picture'])
        # the second refutation (D983, MEDIUM): the half is the body's - a header, a footer or a stamp never dilutes it:
        # a scan's sparse text layer of 148 characters beside 232 in its header and footer bands is hidden text...
        self.assertEqual(kinds(**{**SCAN, 'chars': 380, 'hidden': 148, 'body': 0, 'turn': [148, 0, 0, 0]}),
                         ['hidden_text'])
        self.assertEqual(kinds(**{**SCAN, 'chars': 150, 'hidden': 60, 'body': 49, 'turn': [150, 0, 0, 0]}),
                         ['hidden_text'])  # beside a stamp
        # ...and a covered page whose hidden layer fails the half is judged by the picture rule: 57 hidden beside a
        # 59-character e-signature line may be a picture of a page
        sparse = pc.entry(page(**{**SCAN, 'chars': 116, 'hidden': 57, 'body': 59, 'turn': [116, 0, 0, 0]}))
        self.assertEqual((pc.page_kinds(sparse), pc.picture_sure(sparse)), (['picture'], False))

    def test_drawn_text_needs_little_text_no_covering_picture_and_many_paints(self):
        drawn = {'chars': 0, 'paints': 1000, 'turn': [0, 0, 0, 0]}
        self.assertEqual(kinds(**drawn), ['drawn_text'])
        self.assertEqual(kinds(**{**drawn, 'paints': 999}), [])
        self.assertEqual(kinds(**{**drawn, 'chars': 20, 'turn': [20, 0, 0, 0]}), [])
        self.assertEqual(kinds(**{**drawn, 'chars': 19, 'turn': [19, 0, 0, 0]}), ['drawn_text'])
        # band text never counts toward DRAWN_CHARS (D983, LOW): outlined words with a 44-character fax footer
        self.assertEqual(kinds(**{**drawn, 'chars': 44, 'body': 0}), ['drawn_text'])
        self.assertEqual(kinds(**{**drawn, 'chars': 44, 'body': 20}), [])
        self.assertEqual(kinds(**{**drawn, 'cover': 1.0, 'dpi': 300.0}), ['picture'])  # a picture wins

    def test_low_resolution_is_one_rule_on_a_picture_or_hidden_text_page(self):
        self.assertEqual(kinds(**{**SCAN, 'dpi': 149.9}), ['picture', 'low_resolution'])
        self.assertEqual(kinds(**{**SCAN, 'dpi': 150.0}), ['picture'])
        self.assertEqual(kinds(**{**SCAN, 'dpi': None}), ['picture'])  # no size known: no claim
        self.assertEqual(kinds(**{**OCR, 'dpi': 100.0}), ['hidden_text', 'low_resolution'])
        # a low-resolution letterhead under real text, and hidden text with no picture, are neither
        self.assertEqual(kinds(cover=1.0, dpi=72.0), [])
        self.assertEqual(kinds(chars=60, hidden=60, dpi=72.0, turn=[60, 0, 0, 0]), ['hidden_text'])

    def test_sideways_is_the_page_as_shown_never_the_rotate_flag_alone(self):
        self.assertEqual(kinds(turn=[0, 1500, 0, 0]), ['sideways'])
        self.assertEqual(kinds(turn=[0, 0, 1500, 0]), ['sideways'])
        self.assertEqual(kinds(turn=[0, 0, 0, 1500]), ['sideways'])
        self.assertEqual(kinds(turn=[0, 19, 0, 0], chars=19), [])  # too little to say
        self.assertEqual(kinds(turn=[0, 400, 0, 0], chars=19), [])  # codes in a font no reader maps: not text
        self.assertEqual(kinds(turn=[700, 600, 0, 0]), [])  # most of it reads upright
        self.assertEqual(kinds(rotate=90), [])  # /Rotate alone never warns
        self.assertEqual(kinds(rotate=90, wide=True), [])  # a typed landscape page reads upright
        self.assertEqual(kinds(**{**SCAN, 'wide': True}), ['picture', 'sideways'])
        self.assertEqual(kinds(**{**OCR, 'wide': True}), ['hidden_text'])  # its text says upright
        self.assertEqual(kinds(**{**OCR, 'wide': True, 'turn': [0, 1400, 0, 0]}), ['hidden_text', 'sideways'])
        # refutation D976 (LOW): on a covered page a turned stamp is not its direction; turned body text past one is
        self.assertEqual(kinds(**{**SCAN, 'chars': 39, 'turn': [0, 39, 0, 0]}), ['picture'])
        self.assertEqual(kinds(**{**SCAN, 'chars': 50, 'turn': [0, 50, 0, 0]}), ['picture', 'sideways'])
        self.assertEqual(kinds(chars=20, turn=[0, 20, 0, 0]), ['sideways'])  # a typed page: TURN_CHARS, as before

    def test_form_fields_is_presence(self):
        self.assertEqual(kinds(widgets=1), ['form_fields'])
        self.assertEqual(kinds(**{**SCAN, 'widgets': 3}), ['picture', 'form_fields'])

    def test_an_unread_page_gets_no_kind(self):
        self.assertEqual(pc.page_kinds(pc.entry(page(read=False, **SCAN))), [])


class RecordTests(SimpleTestCase):
    def test_the_record_keeps_flagged_and_unread_pages_and_the_warnings_in_order(self):
        made = stored(page(1), page(2, **SCAN), page(3, **OCR, widgets=2), page(4, read=False), page(5, **SCAN),
                      total=7, xfa=True, fields=4)
        self.assertEqual(set(made), {'version', 'pdf_sha256', 'ok', 'error', 'pages', 'checked', 'form', 'warnings',
                                     'page'})
        self.assertEqual((made['version'], made['pdf_sha256'], made['ok'], made['error']), (pc.VERSION, SHA, True, None))
        self.assertEqual((made['pages'], made['checked'], made['form']), (7, 4, {'fields': 4, 'xfa': True}))
        self.assertEqual(made['warnings'], [{'kind': 'picture', 'pages': [2, 5]}, {'kind': 'hidden_text', 'pages': [3]},
                                            {'kind': 'form_fields', 'pages': [3]}, {'kind': 'xfa', 'pages': []}])
        self.assertEqual([item['n'] for item in made['page']], [2, 3, 4, 5])
        self.assertEqual(made['page'][2], {**pc.entry(page(4, read=False)), 'kinds': []})
        self.assertEqual(made['page'][0]['kinds'], ['picture'])

    def test_a_check_that_did_not_run_is_ok_false_with_a_fixed_word(self):
        for given, error in (({'ok': False, 'error': 'time'}, 'time'), ({'ok': False, 'error': 'busy'}, 'busy'),
                             ({'ok': False, 'error': 'a word from the file'}, 'failed'), (None, 'failed'),
                             ('not a dict', 'failed'), ({'ok': 'yes'}, 'failed')):
            with self.subTest(given=given):
                made = pc.record(given, SHA)
                self.assertEqual((made['ok'], made['error'], made['warnings'], made['page']), (False, error, [], []))
        self.assertEqual(pc.record({'ok': False, 'error': 'encrypted', 'pages': 3}, SHA)['pages'], 3)

    def test_every_number_is_finite_and_clamped_and_no_text_survives(self):
        hostile = raw(page(1, chars=float('nan'), hidden=float('inf'), cover=float('nan'), dpi=float('-inf'),
                           paints=True, turn=[float('inf'), 'ten', None, -5, 99], rotate=45, widgets=2 ** 80,
                           images=float('nan')),
                      page(2, chars=-3, hidden='many', cover=7.5, dpi=1e308, paints=3.6, rotate=450, wide='yes',
                           images=7.5),
                      page('3', chars=0), page(0), {'n': 2.0}, total=2 ** 70, fields='a name', xfa='yes')
        made = pc.record(hostile, 'not a sha')
        text = json.dumps(made, allow_nan=False)  # Postgres's JSON refuses NaN: this would raise
        self.assertNotIn('ten', text)
        self.assertNotIn('a name', text)
        self.assertIsNone(made['pdf_sha256'])
        self.assertEqual(made['pages'], pc.MAX_COUNT)
        self.assertEqual(made['form'], {'fields': 0, 'xfa': False})
        first, second = (pc.entry(item) for item in hostile['page'][:2])
        self.assertEqual((first['chars'], first['hidden'], first['cover'], first['dpi'], first['paints']),
                         (0, 0, 0.0, None, 0))
        self.assertEqual((first['turn'], first['rotate'], first['widgets']), ([0, 0, 0, 0], 0, pc.MAX_COUNT))
        self.assertEqual((second['chars'], second['cover'], second['dpi'], second['paints'], second['wide']),
                         (0, 1.0, pc.MAX_DPI, 4, False))
        self.assertEqual(second['rotate'], 0)  # 450 is not a stored quarter turn
        self.assertEqual((first['images'], second['images']), (None, 1.0))
        for value in json.loads(text)['page']:
            for key, item in value.items():
                if key != 'kinds':  # fixed words: the rest are numbers and booleans
                    self.assertNotIsInstance(item, str)

    def test_a_file_of_which_no_page_could_be_read_was_not_checked(self):
        late = pc.record(raw(page(1, read=False), page(2, read=False), late=True), SHA)
        self.assertEqual((late['ok'], late['error'], late['pages']), (False, 'time', 2))
        broken = pc.record(raw(page(1, read=False)), SHA)
        self.assertEqual((broken['ok'], broken['error']), (False, 'unreadable'))
        none = pc.record(raw(), SHA)  # a file whose pages could not be found: nobody looked at any, so it says so
        self.assertEqual((none['ok'], none['error'], none['pages'], none['checked']), (False, 'unreadable', 0, 0))
        self.assertFalse(pc.looked_at(none, [{'text': 'x', 'page': 1}]))

    def test_a_page_an_answer_skips_is_unread_and_one_past_the_parse_is_left_out(self):
        made = stored(page(2, **SCAN), page(4), total=5)  # pages 1 and 3 never reported: not read
        self.assertEqual([(item['n'], item['read']) for item in made['page']], [(1, False), (2, True), (3, False)])
        self.assertEqual((made['checked'], pc.page_check(made)['text']), (2, 'Pages 1, 3 and 5 could not be looked at for scans or hidden text.'))
        past = stored(page(1), {**page(1), 'n': 201}, total=300)  # the parse never reads past MAX_PAGES
        self.assertEqual((past['checked'], [item['n'] for item in past['page']]), (1, []))

    def test_a_page_beyond_the_count_or_named_twice_is_left_out(self):
        made = stored(page(2, **SCAN), page(2, chars=0), page(9, **SCAN), total=3)
        self.assertEqual(made['warnings'], [{'kind': 'picture', 'pages': [2]}])
        self.assertEqual(made['checked'], 1)

    def test_the_words_of_a_line_that_waits_are_the_ones_the_api_document_gives(self):
        # release 5.1 (R51-6, R51-7), word for word: a customer reads them, and API.md names them
        said = {'unlooked': 'CPT Studio could not look at every page of this file, so this code waits for your review.',
                'no_quote': 'CPT Studio shows no quote for this code, so it waits for your review: find it in the document '
                            'before approving.'}
        self.assertEqual({why: words.format(noun='code') for why, words in pc.WAITING.items()}, said)
        api = ' '.join((Path(__file__).resolve().parents[1] / 'API.md').read_text(encoding='utf-8').split())
        for why, words in said.items():
            with self.subTest(why=why):
                self.assertEqual(api.count(f'"{words}"'), 1)

    def test_current_says_when_the_coding_stage_need_not_check_again(self):
        good = stored(page(1))
        self.assertTrue(pc.current(good, SHA))
        self.assertFalse(pc.current(good, 'b' * 64))
        self.assertFalse(pc.current({**good, 'version': 'cptstudio-page-check@0'}, SHA))
        self.assertTrue(pc.current(pc.record({'ok': False, 'error': 'encrypted'}, SHA), SHA))
        for error in ('busy', 'time', 'memory', 'failed'):
            self.assertFalse(pc.current(pc.record({'ok': False, 'error': error}, SHA), SHA), error)
        self.assertFalse(pc.current(None, SHA))
        self.assertFalse(pc.current(good, None))
        # release 5.1 (R51-6): one that left out a page it could have read is made again; one that read its first
        # MAX_PAGES pages stands, for no later pass reads more
        self.assertFalse(pc.current(stored(page(1), page(2, read=False)), SHA))
        self.assertFalse(pc.current(stored(page(1), total=2), SHA))
        self.assertFalse(pc.current(stored(page(1), total=300), SHA))
        self.assertTrue(pc.current(stored(*(page(n) for n in range(1, pc.MAX_PAGES + 1)), total=300), SHA))
        # nor one that says no page was read (release 5.0 wrote one for a file in which it found none), or more than the
        # file has: no reader takes it for a check that ran
        here = [{'text': 'Polyp removed.', 'page': 1}]
        self.assertEqual((pc.page_check(good)['state'], pc.looked_at(good, here)), ('checked', True))
        for shape in ({'pages': 0, 'checked': 0}, {'pages': None}, {'pages': 0}, {'pages': '1'}, {'pages': []},
                      {'pages': True}, {'pages': -1}, {'checked': 0}, {'checked': None}, {'checked': 2}):
            with self.subTest(**shape):
                record = {**good, **shape}
                self.assertFalse(pc.current(record, SHA))
                self.assertIsNone(pc.ran(record, SHA))
                self.assertEqual((pc.page_check(record)['state'], pc.looked_at(record, here)), ('not_checked', False))

    def test_of_two_checks_of_one_file_the_one_that_read_more_pages_stands(self):
        one, two = stored(page(1), total=3), stored(page(1), page(2), total=3)
        late = pc.record({'ok': False, 'error': 'busy'}, SHA)
        for found, kept, expected in ((one, two, two), (two, one, two), (late, one, one), (one, late, one),
                                      (late, None, late), (None, one, one), (None, None, None)):
            self.assertIs(pc.fuller(found, kept), expected)
        again = stored(page(1), total=3)
        self.assertIs(pc.fuller(again, one), again)  # as many: the newer one
        self.assertIs(pc.ran(one, SHA), one)
        for other in (None, late, {**one, 'version': 'cptstudio-page-check@2'}, 'x'):
            self.assertIsNone(pc.ran(other, SHA))
        self.assertIsNone(pc.ran(one, 'b' * 64))


class WordingTests(SimpleTestCase):
    def test_pages_are_grouped(self):
        self.assertEqual(pc.pages_phrase([2]), '2')
        self.assertEqual(pc.pages_phrase([5, 2]), '2 and 5')
        self.assertEqual(pc.pages_phrase([9, 2, 7, 5, 8, 7]), '2, 5 and 7–9')
        self.assertEqual(pc.pages_phrase([1, 2]), '1 and 2')
        self.assertEqual(pc.pages_phrase([1, 2, 3, 4, 10, 11]), '1–4, 10 and 11')
        self.assertEqual(pc.pages_phrase([0, -1, 'x', True]), '')

    def test_each_warning_reads_as_the_plan_words_it(self):
        def text(*pages_):
            return {item['kind']: item['text'] for item in pc.page_check(stored(*pages_, total=12))['warnings']}
        one = text(page(2, **{**SCAN, 'dpi': 100.0}, wide=True, widgets=1), page(3, **OCR),
                   page(4, chars=60, hidden=60, turn=[60, 0, 0, 0]), page(5, chars=0, paints=4000, turn=[0, 0, 0, 0]))
        # release 4.6 (R46-6): plain words - a scan or photo of a page, words that are an image, "matched to the file"
        # only of what the API could cite, and every action kept
        self.assertEqual(one['picture'], 'Page 2 is a scan or photo of a page, so its words cannot be searched. Quotes '
                                         'from it cannot be matched to the file word for word: compare them with the '
                                         'page before approving.')
        self.assertEqual(one['drawn_text'], 'Page 5 looks like typed text, but its words are an image that cannot be '
                                            'searched. Quotes from it cannot be matched to the file word for word: '
                                            'compare them with the page before approving.')
        # R46-LENS-1: a hidden-text page's sentence says what a match on it would mean, never that one was made
        self.assertEqual(one['hidden_text'],
                         'Page 3 is a scan or photo of a page with hidden text behind it, usually added by the scanner. '
                         'A quote matched on it was matched to that hidden text, not to what the page shows: compare '
                         'quotes from it with the page before approving. Page 4 has text that the page does not show. '
                         'A quote matched on it was matched to that hidden text, not to what the page shows: compare '
                         'quotes from it with the page before approving.')
        # R46-LENS-6: what is measured (no blur is), and page 2 - a picture page called sideways only for being
        # wider than tall, no turned text on it - says so as a possibility
        self.assertEqual(one['low_resolution'], 'Page 2 is a low-resolution image. Small print on it may be '
                                                'misread: check numbers and codes from it against the page.')
        self.assertEqual(one['sideways'], 'Page 2 is wider than it is tall: if it is turned sideways, check codes from '
                                          'it against the page.')
        self.assertEqual(one['form_fields'], 'Page 2 has fill-in boxes. Words typed into them may not be matched to '
                                             'the file: compare quotes from it with the page before approving.')
        many = text(*(page(n, **SCAN) for n in (2, 5, 7, 8, 9)))
        self.assertEqual(many['picture'], 'Pages 2, 5 and 7–9 are scans or photos of pages, so their words cannot be '
                                          'searched. Quotes from them cannot be matched to the file word for word: '
                                          'compare them with the pages before approving.')

    def test_every_sentence_reads_as_release_4_6_words_it_in_both_numbers(self):
        # release 4.6 (R46-6; the plan's section 4.1): each warning's sentence for one page and for several, rendered
        # through the module's own assembly - {pages} as before - so a sentence that moves, in either number, fails here
        def warned(kind_facts, numbers, total=12):
            check = pc.page_check(stored(*(page(n, **kind_facts) for n in numbers), total=total))
            return {item['kind']: item['text'] for item in check['warnings']}
        drawn = {'chars': 0, 'paints': 4000, 'turn': [0, 0, 0, 0]}
        shown_hidden = {'chars': 300, 'hidden': 200}
        cases = {
            ('drawn_text', (3,)): 'Page 3 looks like typed text, but its words are an image that cannot be searched. '
                                  'Quotes from it cannot be matched to the file word for word: compare them with the '
                                  'page before approving.',
            ('drawn_text', (1, 2, 3)): 'Pages 1–3 look like typed text, but their words are an image that cannot be '
                                       'searched. Quotes from them cannot be matched to the file word for word: '
                                       'compare them with the pages before approving.',
            ('low_resolution', (2,)): 'Page 2 is a low-resolution image. Small print on it may be misread: check '
                                      'numbers and codes from it against the page.',
            ('low_resolution', (2, 4)): 'Pages 2 and 4 are low-resolution images. Small print on them may be '
                                        'misread: check numbers and codes from them against the pages.',
            ('sideways', (2, 4)): 'Pages 2 and 4 are turned sideways or upside down. Check codes from them against the '
                                  'pages.',
            ('sideways_wide', (2,)): 'Page 2 is wider than it is tall: if it is turned sideways, check codes from it '
                                     'against the page.',
            ('sideways_wide', (2, 4)): 'Pages 2 and 4 are wider than they are tall: if they are turned sideways, '
                                       'check codes from them against the pages.',
            ('form_fields', (2, 4)): 'Pages 2 and 4 have fill-in boxes. Words typed into them may not be matched to the '
                                     'file: compare quotes from them with the pages before approving.',
            ('hidden_picture', (2,)): 'Page 2 is a scan or photo of a page with hidden text behind it, usually added '
                                      'by the scanner. A quote matched on it was matched to that hidden text, not to '
                                      'what the page shows: compare quotes from it with the page before approving.',
            ('hidden_picture', (2, 4)): 'Pages 2 and 4 are scans or photos of pages with hidden text behind them, '
                                        'usually added by the scanner. A quote matched on them was matched to that '
                                        'hidden text, not to what the pages show: compare quotes from them with the '
                                        'pages before approving.',
            ('hidden_only', (2, 4)): 'Pages 2 and 4 have text that the pages do not show. A quote matched on them was '
                                     'matched to that hidden text, not to what the pages show: compare quotes from '
                                     'them with the pages before approving.',
            ('hidden_shown', (2,)): 'Page 2 has text that the page does not show, beside text that it does. A quote '
                                    'matched on it may have been matched to that hidden text rather than to what the '
                                    'page shows: compare quotes from it with the page before approving.',
            ('hidden_shown', (2, 4)): 'Pages 2 and 4 have text that the pages do not show, beside text that they do. '
                                      'A quote matched on them may have been matched to that hidden text rather than '
                                      'to what the pages show: compare quotes from them with the pages before '
                                      'approving.',
            ('hidden_picture_shown', (2,)): 'Page 2 is a scan or photo of a page with hidden text behind it, usually '
                                            'added by the scanner, beside some text it shows. A quote matched on it '
                                            'may have been matched to that hidden text rather than to what the page '
                                            'shows: compare quotes from it with the page before approving.',
            ('hidden_picture_shown', (2, 4)): 'Pages 2 and 4 are scans or photos of pages with hidden text behind them, '
                                              'usually added by the scanner, beside some text they show. A quote '
                                              'matched on them may have been matched to that hidden text rather than '
                                              'to what the pages show: compare quotes from them with the pages before '
                                              'approving.'}
        facts_of = {'drawn_text': drawn, 'low_resolution': {**SCAN, 'dpi': 100.0},
                    'sideways': {'turn': [0, 900, 0, 0]}, 'sideways_wide': {**SCAN, 'wide': True},
                    'form_fields': {'widgets': 1}, 'hidden_picture': OCR,
                    'hidden_only': {'chars': 80, 'hidden': 80, 'turn': [80, 0, 0, 0]}, 'hidden_shown': shown_hidden,
                    'hidden_picture_shown': {**OCR, 'chars': 1500}}
        kind_of = {'hidden_picture': 'hidden_text', 'hidden_only': 'hidden_text', 'hidden_shown': 'hidden_text',
                   'hidden_picture_shown': 'hidden_text', 'sideways_wide': 'sideways'}
        for (name, numbers), expected in cases.items():
            with self.subTest(case=name, pages=numbers):
                self.assertEqual(warned(facts_of[name], numbers)[kind_of.get(name, name)], expected)
        self.assertEqual(pc.XFA_WORDS, 'This file is a fill-in PDF form of a kind this page cannot fully show (an XFA '
                                       'form): words typed into it may not appear here or be matched to the file. '
                                       'Compare the quotes with the document before approving.')
        self.assertEqual(pc.CODED_BEFORE_WORDS, 'This document was coded before CPT Studio looked at pages for scans '
                                                'and hidden text. Compare the quotes with the document before '
                                                'approving.')
        self.assertEqual(pc.UNCHECKED_WORDS[0], pc.UNCHECKED_WORDS[1])  # one form for both numbers
        # the PDF report's own words (the plan's section 4.4): the section is the page panel's "Pages to check", and its
        # side note hedges as the warnings it heads do - a quote matched on a hidden-text page was matched to that
        # hidden text, and a sideways page's may be cited - so it never says they all "cannot" be matched
        from studio import physician_report
        self.assertEqual((physician_report.REVIEW_QUOTE, physician_report.PAGE_CHECKS_TITLE,
                          physician_report.PAGE_CHECKS_SIDE),
                         ('Quoted by the coding review, not matched to the file word for word', 'Pages to check',
                          'Pages whose quotes may not be matched to the file word for word'))

    def test_no_sentence_claims_a_check_it_did_not_make(self):
        # release 4.6 (R46-6; the plan's section 4.6): no sentence says the quotes were "checked against" the document or
        # the file, or "verified"; "matched to the file" is said only of what the API could cite (each sentence says it
        # was not, could not or may not be, or that it was matched to hidden text); "not on the page" is a second
        # reading's words alone, and this release makes none (R46-0: release 4.7's)
        for name, text in sentences().items():
            with self.subTest(sentence=name):
                lowered = text.lower()
                for claim in ('checked against', 'against the file', 'against the document', 'verified',
                              'not on the page', 'second reading', 'did not locate', 'not found', 'drawn shapes',
                              'picture of a page', 'pictures of pages'):
                    self.assertNotIn(claim, lowered)

    def test_no_words_say_a_quote_was_matched_unless_the_api_cited_it_nor_that_one_could_not_be_where_it_could(self):
        # the clinical lens's R46-LENS-1: a hidden-text page's sentence said its quotes "were matched to that hidden
        # text" whether or not the API cited any, and an uncited line's note on such a page said they "could not be
        # matched" - though a hidden-text page's quotes can be cited. Over every page kind and both numbers: no page
        # sentence says a quote was, or may have been, matched - a hidden-text page's says what a match on it would mean
        # - no line note says one could not be; an uncited line's note says its quotes were not matched to the file word
        # for word, and only a cited line's that they were matched; and the PDF's short words follow the citation alone
        claim = re.compile(r'\bquotes? (from|on) (it|them) (were|was|are|is|may have been|have been) matched', re.I)
        for name, text in sentences().items():
            with self.subTest(sentence=name):
                self.assertIsNone(claim.search(text))
                self.assertNotIn('could not be matched', text)
        for name in ('HIDDEN_PICTURE_WORDS', 'HIDDEN_ONLY_WORDS', 'HIDDEN_PICTURE_SHOWN_WORDS', 'HIDDEN_SHOWN_WORDS'):
            for n, text in enumerate(getattr(pc, name)):
                with self.subTest(words=name, number=n):
                    self.assertIn('A quote matched on them' if n else 'A quote matched on it', text)
                    self.assertIn('compare quotes from them' if n else 'compare quotes from it', text)
        maybe = {**SCAN, 'chars': 56, 'turn': [56, 0, 0, 0], 'body': 56}
        facts = stored(page(1, **SCAN), page(2, **maybe), page(3, **OCR), page(4, chars=80, hidden=80,
                                                                              turn=[80, 0, 0, 0]),
                       page(5, chars=300, hidden=200), page(6, **{**OCR, 'chars': 1500}), page(7, widgets=1),
                       page(8, chars=0, paints=2000, turn=[0, 0, 0, 0]), total=8)
        for numbers in ([1], [2], [3], [4], [5], [6], [7], [8], [3, 6], [1, 3, 7, 8]):
            with self.subTest(pages=numbers):
                quotes_ = [{'text': 'A made-up passage.', 'page': n} for n in numbers]
                uncited = pc.line_note(facts, quotes_, cited=False)
                self.assertIn(' and were not matched to the file word for word. ', uncited['text'])
                self.assertNotIn('could not', uncited['text'])
                self.assertIsNone(re.search(r'\b(were|was|may have been) matched to (that )?hidden', uncited['text']))
                self.assertTrue(all(words.startswith('not matched')
                                    for words in pc.quote_words(facts, uncited, False).values()))
                cited = pc.line_note(facts, quotes_, cited=True)
                if cited is not None:  # every citation page hidden text: the API matched them, to that text
                    self.assertRegex(cited['text'], r'^The quotes for this code (were|may have been) matched to hidden')
                    self.assertTrue(all(words in (pc.CITED_SHORT, pc.CITED_SHORT_MAYBE)
                                        for words in pc.quote_words(facts, cited, True).values()))
        # the lens's own case: a scan with its scanner's hidden layer, one uncited line quoted from it
        scanned = stored(page(1, **OCR), total=1)
        self.assertEqual(pc.page_check(scanned)['warnings'][0]['text'],
                         'Page 1 is a scan or photo of a page with hidden text behind it, usually added by the scanner. '
                         'A quote matched on it was matched to that hidden text, not to what the page shows: compare '
                         'quotes from it with the page before approving.')
        note = pc.line_note(scanned, [{'text': 'A made-up passage.', 'page': 1}], cited=False)
        self.assertEqual(note['text'], 'The quotes for this code come from page 1, a scan or photo of a page with hidden '
                                       'text behind it, and were not matched to the file word for word. Compare them '
                                       'with the page before approving.')
        self.assertEqual(pc.quote_words(scanned, note, False), {1: 'not matched: page with hidden text'})

    def test_low_resolution_says_only_what_is_measured_and_wide_alone_says_sideways_as_a_possibility(self):
        # the clinical lens's R46-LENS-6: nothing measures blur, so no sentence says "blurry"; a picture page called
        # sideways only because it is wider than tall - an upright landscape photo is too - says so as a possibility,
        # while text that runs at a right angle on the page keeps the sure words; a check with both says each
        for name, text in sentences().items():
            with self.subTest(sentence=name):
                self.assertNotIn('blur', text.lower())
        sure, wide = page(2, turn=[0, 900, 0, 0]), page(3, **{**SCAN, 'wide': True})
        self.assertEqual(pc.page_kinds(pc.entry(sure)), ['sideways'])
        self.assertEqual(pc.page_kinds(pc.entry(wide)), ['picture', 'sideways'])
        self.assertTrue(pc.turned_text(pc.entry(sure)))
        self.assertFalse(pc.turned_text(pc.entry(wide)))
        sideways = [item['text'] for item in pc.page_check(stored(page(1), sure, wide, total=3))['warnings']
                    if item['kind'] == 'sideways']
        self.assertEqual(sideways, ['Page 2 is turned sideways or upside down. Check codes from it against the page. '
                                    'Page 3 is wider than it is tall: if it is turned sideways, check codes from it '
                                    'against the page.'])
        # a scan that is wide and whose text also runs sideways: the sure words, for its text says how it reads
        both = page(4, **{**SCAN, 'wide': True, 'chars': 900, 'turn': [0, 900, 0, 0], 'body': 0})
        self.assertEqual([item['text'] for item in pc.page_check(stored(both, total=4))['warnings']
                          if item['kind'] == 'sideways'],
                         ['Page 4 is turned sideways or upside down. Check codes from it against the page.'])

    def test_every_sentence_passes_the_customer_denylist(self):
        # release 4.6 (the plan's section 4.6): the customer denylist's patterns as the shipped scanner compiles them
        # (ops/scan_customer.py's PATTERNS, over ops/verification/customer-denylist.json; the walk reads the same file)
        # on the page, the JSON and the PDF - no vendor or model name, no "credit" or "token", no HTTP status - hold
        # over every sentence and short word, soft patterns included
        from tests.support import rounds
        patterns = [(name, surfaces, regex) for name, _severity, surfaces, regex in rounds.scan_customer().PATTERNS]
        self.assertGreater(len(patterns), 20)
        for name, text in sentences().items():
            with self.subTest(sentence=name):
                self.assertEqual([found for found, surfaces, regex in patterns
                                  if surfaces & {'dom', 'json', 'file'} and regex.search(text)], [])

    def test_the_possible_notes_opening_is_its_own(self):
        # possible() reads NOTE_POSSIBLE's fixed opening (the plan's section 4: kept, and no other sentence may begin
        # that way) - so a note naming the pages a line's quotes may come from is never taken for another
        opening = pc.NOTE_POSSIBLE.split('{', 1)[0]
        self.assertEqual(opening, 'Not every quote for this ')
        self.assertEqual([name for name, text in templates().items() if text.startswith(opening)], ['NOTE_POSSIBLE'])

    def test_hidden_text_beside_text_the_page_shows_says_the_quotes_may_be_checked_against_it(self):
        # refutation D976 (LOW): where the page shows text too, a citation can be the shown words - the words hedge
        check = pc.page_check(stored(page(2, **{**OCR, 'chars': 1500}), page(3, chars=300, hidden=200),
                                     page(4, **OCR), total=4))
        self.assertEqual(check['warnings'][0]['text'],
                         'Page 4 is a scan or photo of a page with hidden text behind it, usually added by the scanner. '
                         'A quote matched on it was matched to that hidden text, not to what the page shows: compare '
                         'quotes from it with the page before approving. Page 2 is a scan or photo of a page with '
                         'hidden text behind it, usually added by the scanner, beside some text it shows. A quote '
                         'matched on it may have been matched to that hidden text rather than to what the page shows: '
                         'compare quotes from it with the page before approving. Page 3 has text that the page does not '
                         'show, beside text that it does. A quote matched on it may have been matched to that hidden '
                         'text rather than to what the page shows: compare quotes from it with the page before '
                         'approving.')
        both = pc.page_check(stored(page(1, chars=300, hidden=200), page(2, chars=300, hidden=200), total=2))
        self.assertEqual(both['warnings'][0]['text'][:78],
                         'Pages 1 and 2 have text that the pages do not show, beside text that they do. ')
        self.assertTrue(pc.all_hidden(pc.entry(page(1, chars=69, hidden=50))))  # 19 shown: nearly all hidden
        self.assertFalse(pc.all_hidden(pc.entry(page(1, chars=70, hidden=50))))

    def test_a_page_that_may_be_a_picture_says_so_softly(self):
        # the second refutation (D983, MEDIUM): its warning, its line note's segment and its quotes' short words hedge
        maybe = {**SCAN, 'chars': 56, 'turn': [56, 0, 0, 0], 'body': 56}  # a scan with an e-signature line in its body
        facts = stored(page(1, **SCAN), page(2, **maybe), page(3, **maybe), total=3)
        self.assertEqual(pc.page_check(facts)['warnings'], [{'kind': 'picture', 'pages': [1, 2, 3], 'text':
            'Page 1 is a scan or photo of a page, so its words cannot be searched. Quotes from it cannot be matched to '
            'the file word for word: compare them with the page before approving. Pages 2 and 3 may be scans or photos '
            'of pages. Quotes from them may not be matched to the file word for word: compare them with the pages '
            'before approving.'}])
        self.assertEqual(pc.page_check(stored(page(1, **maybe)))['warnings'][0]['text'],
                         'Page 1 may be a scan or photo of a page. Quotes from it may not be matched to the file word '
                         'for word: compare them with the page before approving.')
        note = pc.line_note(facts, [{'text': 'w', 'page': 2}, {'text': 'v', 'page': 1}], False)
        self.assertEqual(note['text'], 'The quotes for this code come from page 1, a scan or photo of a page, and page '
                                       '2, which may be a scan or photo of a page, and were not matched to the file '
                                       'word for word. Compare them with the pages before approving.')
        self.assertEqual(pc.quote_words(facts, note, False), {1: 'not matched: scan or photo of a page',
                                                              2: 'not matched: may be a scan or photo'})
        self.assertIsNone(pc.line_note(facts, [{'text': 'w', 'page': 2}], True))  # a citation is the words it shows
        # it is low resolution as a sure one is; wider than tall, its body text says how it reads
        self.assertEqual(kinds(**{**maybe, 'dpi': 100.0}), ['picture', 'low_resolution'])
        self.assertEqual(kinds(**{**maybe, 'wide': True}), ['picture'])
        self.assertEqual(kinds(**{**SCAN, 'wide': True}), ['picture', 'sideways'])

    def test_a_picture_pages_sure_words_only_where_its_text_layer_holds_no_character(self):
        # the re-attack's R46C-4 (D1099): a covered page whose small hidden layer fails hides_text is a picture page,
        # and its sentence said its words "cannot be searched" and its quotes "cannot be matched" - though its hidden
        # words can be searched and a quote from them cited. The sure words now only where the page's text layer holds
        # no character at all (its facts' chars); a picture page with some text, hidden or shown, says so as a
        # possibility - and a page that may be a picture keeps its own soft sentence
        hidden = page(2, **{**SCAN, 'chars': 30, 'hidden': 30})  # a scanner's small hidden layer, under HIDDEN_CHARS
        band = page(3, **{**SCAN, 'chars': 40, 'body': 0})  # a fax header's line, in the page's edge band
        stamp = page(4, **{**SCAN, 'chars': 12, 'turn': [12, 0, 0, 0]})  # a received stamp typed on the scan
        for facts in (hidden, band, stamp):  # the control: each is surely a picture page
            self.assertEqual(pc.page_kinds(pc.entry(facts)), ['picture'])
            self.assertTrue(pc.picture_sure(pc.entry(facts)))
        maybe = page(6, **{**SCAN, 'chars': 56, 'turn': [56, 0, 0, 0], 'body': 56})
        check = pc.page_check(stored(page(1, **SCAN), hidden, band, stamp, page(5, **SCAN), maybe, total=6))
        self.assertEqual(check['warnings'], [{'kind': 'picture', 'pages': [1, 2, 3, 4, 5, 6], 'text':
            'Pages 1 and 5 are scans or photos of pages, so their words cannot be searched. Quotes from them cannot be '
            'matched to the file word for word: compare them with the pages before approving. Pages 2–4 are scans or '
            'photos of pages. Some of their words may be searchable, but quotes from them may not be matched to the '
            'file word for word: compare them with the pages before approving. Page 6 may be a scan or photo of a '
            'page. Quotes from it may not be matched to the file word for word: compare them with the page before '
            'approving.'}])
        self.assertEqual(pc.page_check(stored(hidden, total=2))['warnings'][0]['text'],
                         'Page 2 is a scan or photo of a page. Some of its words may be searchable, but quotes from it may not be '
                         'matched to the file word for word: compare them with the page before approving.')
        # a page whose facts are not kept is not known to hold no text: the possibility, never the sure words
        known = {2: pc.entry(hidden)}
        self.assertEqual(pc.warning_text('picture', [2], known), pc.warning_text('picture', [2], {}))
        self.assertEqual(pc.warning_text('picture', [7], {7: pc.entry(page(7, **SCAN))}),
                         'Page 7 is a scan or photo of a page, so its words cannot be searched. Quotes from it '
                         'cannot be matched to the file word for word: compare them with the page before approving.')

    def test_xfa_is_the_documents_warning(self):
        check = pc.page_check(stored(page(1), xfa=True))
        self.assertEqual(check['warnings'], [{'kind': 'xfa', 'pages': [], 'text': pc.XFA_WORDS}])


class StateTests(SimpleTestCase):
    def test_no_check_is_none_never_an_empty_check(self):
        # the lead's D988: with no check, an uncited line is noted by the per-line rule alone (no kinds, no pages) - the
        # check is still none, and a cited line still has no note
        for value in (None, {}, [], 'x', {'version': 'another-check@1', 'ok': True}, {'version': pc.VERSION}):
            with self.subTest(value=value):
                self.assertIsNone(pc.page_check(value))
                self.assertEqual(pc.line_note(value, [{'text': 'x', 'page': 1}], False), UNCITED_NOTE)
                self.assertIsNone(pc.line_note(value, [{'text': 'x', 'page': 1}], True))

    def test_a_record_another_release_made_reads_as_not_checked(self):
        # the second refutation (D983, LOW): the coding stage never reuses an @1 record (current), but every reader
        # still served one as this release's check - the first rules' record of an inset scan read "checked, no
        # warnings", and an @1 record's kinds were printed in @2's words. Any other VERSION - earlier, or later after a
        # switch-back - now reads as not checked, saying why
        # release 4.6 (R46-6): "another version", never "an earlier" one - a later VERSION read after a switch-back
        # (@4 below) is another release's too
        why = ('CPT Studio could not look at these pages for scans or hidden text (another version looked at them, by '
               'other rules). Compare the quotes with the document before approving.')
        inset = {'version': 'cptstudio-page-check@1', 'pdf_sha256': SHA, 'ok': True, 'error': None, 'pages': 1,
                 'checked': 1, 'form': {'fields': 0, 'xfa': False}, 'warnings': [], 'page': []}
        self.assertEqual(pc.page_check(inset), {'state': 'not_checked', 'pages': 1, 'text': why, 'warnings': []})
        for version in ('cptstudio-page-check@1', 'cptstudio-page-check@2', 'cptstudio-page-check@4'):
            with self.subTest(version=version):
                other = {**stored(page(1), page(2, **SCAN), total=2), 'version': version}
                self.assertEqual(pc.page_check(other), {'state': 'not_checked', 'pages': 2, 'text': why,
                                                        'warnings': []})
                note = pc.line_note({**other, 'version': pc.VERSION}, [{'text': 'w', 'page': 2}], False)
                self.assertEqual(note['kinds'], ['picture'])  # the same record of this release notes the line's page...
                # ...another's never: the uncited line reads the per-line rule's note alone (D988), naming no page
                self.assertEqual(pc.line_note(other, [{'text': 'w', 'page': 2}], False), UNCITED_NOTE)
                self.assertEqual(pc.quote_words(other, note, False), {})
                self.assertFalse(pc.current(other, SHA))
        self.assertTrue(pc.prints(pc.page_check(inset)))  # a report prints why, as for any check that did not run
        self.assertEqual(pc.page_check({**stored(page(1)), 'version': 'cptstudio-page-check@1', 'ok': False,
                                        'error': 'encrypted'})['text'], why)

    def test_checked_with_no_warning_is_still_checked(self):
        self.assertEqual(pc.page_check(stored(page(1), page(2))),
                         {'state': 'checked', 'pages': 2, 'text': None, 'warnings': []})

    def test_not_checked_says_why(self):
        expected = {'time': 'the file took too long to read', 'busy': 'the page check was busy',
                    'memory': 'the file is too large', 'encrypted': 'the file is password-protected',
                    'unreadable': 'the file could not be read', 'failed': 'the file could not be read',
                    'not_a_pdf': 'the file could not be read'}
        for error, why in expected.items():
            with self.subTest(error=error):
                check = pc.page_check(pc.record({'ok': False, 'error': error}, SHA))
                self.assertEqual(check['state'], 'not_checked')
                self.assertEqual(check['warnings'], [])
                self.assertEqual(check['text'], f'CPT Studio could not look at these pages for scans or hidden text '
                                                f'({why}). Compare the quotes with the document before approving.')

    def test_partly_checked_names_the_pages_not_checked(self):
        many = stored(*(page(n) for n in range(1, 201)), total=260)
        self.assertEqual(pc.page_check(many)['state'], 'partly_checked')
        self.assertEqual(pc.page_check(many)['text'], 'Pages 201–260 could not be looked at for scans or hidden text.')
        some = stored(*(page(n) for n in range(1, 5)), page(5, read=False), page(6), total=6)
        self.assertEqual(pc.page_check(some)['text'], 'Page 5 could not be looked at for scans or hidden text.')
        late = stored(*(page(n) for n in range(1, 121)), *(page(n, read=False) for n in range(121, 201)), total=260)
        self.assertEqual(pc.page_check(late)['text'], 'Pages 121–260 could not be looked at for scans or hidden text.')
        self.assertEqual(pc.page_check(late)['pages'], 260)
        both = stored(page(1), page(2, read=False), *(page(n) for n in range(3, 201)), total=203)
        self.assertEqual(pc.page_check(both)['text'],
                         'Pages 2 and 201–203 could not be looked at for scans or hidden text.')

    def test_a_stored_kind_this_release_does_not_know_is_left_out(self):
        made = stored(page(2, **SCAN), total=2)
        made['warnings'].append({'kind': 'a future kind', 'pages': [2]})
        made['page'][0]['kinds'].append('a future kind')
        self.assertEqual([item['kind'] for item in pc.page_check(made)['warnings']], ['picture'])
        self.assertIsNotNone(pc.line_note(made, [{'text': 'x', 'page': 2}], False))


class LineNoteTests(SimpleTestCase):
    def setUp(self):
        self.facts = stored(page(1), page(2, **SCAN), page(3, **OCR), page(4, widgets=1),
                            page(5, chars=0, paints=2000, turn=[0, 0, 0, 0]), page(6, **{**SCAN, 'dpi': 90.0}),
                            page(7, turn=[0, 900, 0, 0]), page(8, chars=80, hidden=80, turn=[80, 0, 0, 0]),
                            page(9, chars=300, hidden=200), total=9)

    def note(self, pages_, cited=False, noun='code'):
        return pc.line_note(self.facts, [{'text': 'words', 'page': n} for n in pages_], cited, noun)

    def test_an_uncited_line_quoted_from_a_picture_page_reads_as_the_plan_words_it(self):
        # the lead's D988: the page's words and the per-line rule's in one note, "not checked" once
        self.assertEqual(self.note([2]), {
            'kinds': ['picture'], 'pages': [2],
            'text': 'The quotes for this code come from page 2, a scan or photo of a page, and were not matched to the '
                    'file word for word. Compare them with the page before approving.'})
        # the owner's case (D1070): a line quoted from pages whose words are an image - one segment for both numbers
        drawn = stored(*(page(n, chars=0, paints=2000, turn=[0, 0, 0, 0]) for n in (1, 2, 3)), total=3)
        self.assertEqual(pc.line_note(drawn, [{'text': 'w', 'page': n} for n in (1, 2, 3)], False)['text'],
                         'The quotes for this code come from pages 1–3, whose words are an image, and were not matched '
                         'to the file word for word. Compare them with the pages before approving.')
        self.assertEqual(pc.line_note(drawn, [{'text': 'w', 'page': 1}], False, 'diagnosis')['text'],
                         'The quotes for this diagnosis come from page 1, whose words are an image, and were not '
                         'matched to the file word for word. Compare them with the page before approving.')

    def test_a_cited_line_gets_a_note_only_when_every_citation_page_has_hidden_text(self):
        self.assertEqual(self.note([3], cited=True), {
            'kinds': ['hidden_text'], 'pages': [3],
            'text': 'The quotes for this code were matched to hidden text on page 3, not to what the page shows. '
                    'Compare them with the page before approving.'})
        self.assertEqual(self.note([3, 8], cited=True)['text'],
                         'The quotes for this code were matched to hidden text on pages 3 and 8, not to what the pages '
                         'show. Compare them with the pages before approving.')
        self.assertIsNone(self.note([3, 1], cited=True))  # one citation on a typed page
        self.assertIsNone(self.note([2], cited=True))  # a picture page's citation is its visible words
        self.assertIsNone(self.note([None], cited=True))
        # refutation D976 (LOW): a page that also shows text - its citation may be the shown words
        self.assertEqual(self.note([9], cited=True)['text'],
                         'The quotes for this code may have been matched to hidden text on page 9 rather than to what '
                         'the page shows. Compare them with the page before approving.')
        self.assertTrue(self.note([3, 9], cited=True)['text'].startswith(
            'The quotes for this code may have been matched to hidden text on pages 3 and 9 rather than to what the '
            'pages show.'))
        # refutation D976 (MEDIUM): a typed page with a small hidden layer notes no cited line
        letter = stored(page(1, chars=1482, hidden=112, turn=[1482, 0, 0, 0]))
        self.assertEqual(letter['warnings'], [])
        self.assertIsNone(pc.line_note(letter, [{'text': 'A typed sentence.', 'page': 1}], True))

    def test_an_uncited_line_names_its_pages_only_when_every_quote_page_is_flagged(self):
        # the lead's D988: where not every quote page is flagged - a typed page among them, or a typed page alone (the
        # page rules' known gaps read so) - the line is noted all the same, by the per-line rule alone
        self.assertEqual(self.note([2, 1]), UNCITED_NOTE)  # two pages named: the document all the same (D995)
        self.assertEqual(self.note([1]), UNCITED_NOTE)
        self.assertEqual(self.note([2, 4, 5])['kinds'], ['picture', 'drawn_text', 'form_fields'])
        self.assertEqual(self.note([2, 4, 5])['text'],
                         'The quotes for this code come from page 2, a scan or photo of a page, and page 5, whose words '
                         'are an image, and page 4, which has fill-in boxes, and were not matched to the file word for '
                         'word. Compare them with the pages before approving.')
        self.assertEqual(self.note([3, 8])['text'],
                         'The quotes for this code come from page 3, a scan or photo of a page with hidden text behind '
                         'it, and page 8, which has text the page does not show, and were not matched to the file word '
                         'for word. Compare them with the pages before approving.')
        self.assertEqual(self.note([2, 6])['text'],
                         'The quotes for this code come from pages 2 and 6, scans or photos of pages, and were not '
                         'matched to the file word for word. Compare them with the pages before approving.')

    def test_low_resolution_and_sideways_never_make_a_note_on_their_own(self):
        self.assertEqual(self.note([7]), UNCITED_NOTE)  # the per-line rule's alone (D988): sideways names no kind
        self.assertIsNone(self.note([7], cited=True))
        self.assertEqual(self.note([6])['kinds'], ['picture'])

    def test_a_quote_with_no_page_or_an_impossible_page_names_the_pages_with_no_text(self):
        for pages_ in ([None], [10], [2, None], [1, 99]):
            with self.subTest(pages=pages_):
                self.assertEqual(self.note(pages_), {
                    'kinds': ['picture', 'drawn_text'], 'pages': [2, 5, 6],
                    'text': 'Not every quote for this code names a page of this file, and the quotes were not matched '
                            'to the file word for word; pages 2 and 6, scans or photos of pages, and page 5, whose '
                            'words are an image, may be where they come from. Compare them with those pages before '
                            'approving.'})
        plain = stored(page(1), page(2, **OCR), total=2)
        # no page without text: the per-line rule's note alone (D988), naming no page
        self.assertEqual(pc.line_note(plain, [{'text': 'w', 'page': None}], False), UNCITED_NOTE)

    def test_no_quote_no_note_and_a_check_that_did_not_run_notes_by_the_per_line_rule_alone(self):
        self.assertIsNone(self.note([]))
        self.assertIsNone(pc.line_note(None, [], False))  # with no check either: nothing to compare
        failed = pc.record({'ok': False, 'error': 'time'}, SHA)
        self.assertEqual(pc.line_note(failed, [{'text': 'w', 'page': 2}], False), UNCITED_NOTE)  # D988
        self.assertIsNone(pc.line_note(failed, [{'text': 'w', 'page': 2}], True))

    def test_a_diagnosis_line_names_itself(self):
        self.assertTrue(self.note([2], noun='diagnosis')['text'].startswith('The quotes for this diagnosis come from'))
        self.assertTrue(self.note([2], noun='anything')['text'].startswith('The quotes for this code come from'))
        self.assertEqual(pc.line_note(None, [{'text': 'w', 'page': 1}], False, 'diagnosis')['text'],
                         'The quotes for this diagnosis were not matched to the file word for word. Compare them with '
                         'the document before approving.')

    def test_the_per_line_rule_notes_every_uncited_line_whatever_the_check_and_never_a_cited_one(self):
        # the lead's D988: one precise, page-independent rule - a line whose quotes include none the API located (no
        # citation at all: the coding review's own quotes only) is noted, with or without a check, whatever it found;
        # a line with at least one citation (cited) never is by this rule, and a line with no quote has nothing to
        # compare. The page rules' known gaps read "checked, no warnings" (a typed page here), so only this rule notes
        # a quote from such a page
        quotes_ = [{'text': 'A quote the coding review typed.', 'page': 1}]
        typed = stored(page(1), page(2), total=2)  # checked, nothing found: what each known gap reads
        checks = {'no check (a paste, a text file, a round release 4.4 coded)': None, 'checked, nothing found': typed,
                  'not checked': pc.record({'ok': False, 'error': 'time'}, SHA),
                  'another release': {**typed, 'version': 'cptstudio-page-check@2'},
                  'partly checked, its page unread': stored(page(1, read=False), page(2), total=2)}
        for name, check in checks.items():
            with self.subTest(check=name):
                self.assertEqual(pc.line_note(check, quotes_, False), UNCITED_NOTE)
                self.assertIsNone(pc.line_note(check, quotes_, True))  # one citation or more: never this note
                self.assertIsNone(pc.line_note(check, [], False))
        # the quote's text, its page or none, and a page beyond the file change nothing: it names no page
        for pages_ in ([None], [7], [1, None]):
            with self.subTest(pages=pages_):
                note = pc.line_note(typed, [{'text': 'w', 'page': n} for n in pages_], False)
                self.assertEqual((note['kinds'], note['pages']), ([], []))

    def test_every_uncited_note_says_not_matched_once(self):
        # "merge into one note per line without repeating 'not checked'" (D988), in release 4.6's words (R46-6): the
        # per-line rule's own clause in every note of an uncited line - alone, beside its flagged pages, beside the
        # pages with no text - once: its quotes were not (or could not be) matched to the file word for word, which is
        # what is known (D995: the API cited none of them), never a search's "not found" and never "checked"
        clause = 'matched to the file word for word'
        notes = {'alone': pc.line_note(None, [{'text': 'w', 'page': 1}], False),
                 'alone, two pages': self.note([1, 7]), 'flagged pages': self.note([2, 4, 5]),
                 'hidden text behind a picture': self.note([3]), 'no page of the file': self.note([None, 1]),
                 'a diagnosis': self.note([2], noun='diagnosis')}
        for name, note in notes.items():
            with self.subTest(note=name):
                self.assertEqual(note['text'].count(clause), 1, note['text'])
                self.assertEqual(note['text'].count('matched'), 1, note['text'])
                self.assertNotIn('checked', note['text'])
                self.assertTrue(note['text'].endswith(' before approving.'))
        self.assertNotIn(clause, self.note([3], cited=True)['text'])  # a cited line's note is the page's alone

    def test_the_uncited_note_says_what_is_known_and_names_the_document(self):
        # the lead's D995 (the final refutation's refute:false-allclear, LOW): the note said its quotes "were not found
        # in the file's text" - a search no code makes: a line is uncited when the coding service attached no citation
        # to it (customer.cited), and the viewer could then find and mark that very quote in a paste ("Marked in the
        # document."), the note naming "the file" and "the page" it does not have. It says what is known, and - the
        # quotes' pages being the coding review's own - sends the member to the document, never to a page
        for noun in pc.NOUNS:
            said = {'kinds': [], 'pages': [],
                    'text': f'The quotes for this {noun} were not matched to the file word for word. Compare them with '
                            'the document before approving.'}
            for pages_ in ([1], [1, 7], [2, 1], [7], [None]):
                with self.subTest(noun=noun, pages=pages_):
                    quotes_ = [{'text': 'w', 'page': n} for n in pages_]
                    self.assertEqual(pc.line_note(None, quotes_, False, noun), said)  # a paste, a text file, 4.4's
                    if None not in pages_:  # checked: not every quote page flagged for a note
                        self.assertEqual(self.note(pages_, noun=noun), said)
        # nor does a merged note claim a search: the page rules' words beside what is known, "the page" where it names
        # one
        merged = {'flagged pages': self.note([2, 4, 5]), 'hidden text behind a picture': self.note([3]),
                  'no page of the file': self.note([None]), 'a diagnosis': self.note([2], noun='diagnosis')}
        for name, note in merged.items():
            with self.subTest(note=name):
                self.assertNotIn('found', note['text'])
                self.assertTrue(' and were not matched to the file word for word.' in note['text']
                                or ' and the quotes were not matched to the file word for word; ' in note['text'],
                                note['text'])
                self.assertTrue(note['pages'])
        self.assertTrue(self.note([2, 4, 5])['text'].endswith('Compare them with the pages before approving.'))

    def test_the_per_line_rules_note_names_no_page_and_its_quotes_take_no_short_words(self):
        note = pc.line_note(self.facts, [{'text': 'w', 'page': 1}], False)
        self.assertEqual(note, UNCITED_NOTE)
        self.assertFalse(pc.possible(note))
        # a report prints nothing of it (the lead's D991): no short words, and its sentence is the page's and the API's
        self.assertEqual(pc.quote_words(self.facts, note, False), {})
        self.assertFalse(pc.reported(note))
        self.assertEqual(pc.quote_words(None, note, False), {})
        self.assertFalse(pc.quote_noted(note, 1, 9))
        self.assertIsNone(pc.quote_short(note, {}, 1, 9))

    def words(self, pages_, cited=False):
        return pc.quote_words(self.facts, self.note(pages_, cited), cited)

    def test_the_reports_short_words_are_each_quotes_own_pages(self):
        # refutation D976 (MEDIUM): one set of words, the note's first kind, went on every noted quote, and an uncited
        # quote on a page with hidden text read "checked against hidden text" though nothing checked it
        # release 4.6 (R46-6; the plan's section 4.4): "matched" only of what the API cited or could not cite
        self.assertEqual(self.words([2]), {2: 'not matched: scan or photo of a page'})
        self.assertEqual(self.words([3]), {3: 'not matched: page with hidden text'})  # uncited: never "matched to"
        self.assertEqual(self.words([3, 4]), {3: 'not matched: page with hidden text', 4: 'not matched: fill-in boxes'})
        self.assertEqual(self.words([2, 4]), {2: 'not matched: scan or photo of a page', 4: 'not matched: fill-in boxes'})
        self.assertEqual(self.words([2, 5, 8]), {2: 'not matched: scan or photo of a page',
                                                 5: 'not matched: words are an image',
                                                 8: 'not matched: page with hidden text'})
        self.assertEqual(self.words([3], cited=True), {3: 'matched to hidden text'})
        self.assertEqual(self.words([3, 9], cited=True), {3: 'matched to hidden text',
                                                          9: 'may be matched to hidden text'})  # 9 shows text
        self.assertEqual(self.words([None]), {None: 'not matched: page not named'})
        self.assertEqual(pc.quote_words(self.facts, None, False), {})
        self.assertEqual(pc.quote_words(None, self.note([2]), False), {})
        self.assertTrue(all(math.isfinite(n) for n in self.note([2, 4])['pages']))


class ReportHelperTests(SimpleTestCase):
    """What the reports read of a check (studio.physician_report, studio.customer.report_state)."""

    def test_a_report_prints_a_check_that_did_not_run_or_found_something_never_one_that_found_nothing(self):
        self.assertFalse(pc.prints(None))
        self.assertFalse(pc.prints(pc.page_check(stored(page(1)))))
        self.assertTrue(pc.prints(pc.page_check(stored(page(1, **SCAN)))))
        self.assertTrue(pc.prints(pc.page_check(pc.record({'ok': False, 'error': 'time'}, SHA))))
        self.assertTrue(pc.prints(pc.page_check(stored(page(1), total=300))))  # partly checked

    def test_the_report_mark_is_none_when_nothing_prints_and_follows_the_words(self):
        self.assertIsNone(pc.report_mark(None))
        self.assertIsNone(pc.report_mark(stored(page(1))))
        self.assertIsNone(pc.report_mark(stored(page(1)), {'L1': {'possible': False, 'words': []}}))  # nothing prints
        one = pc.report_mark(stored(page(1, **SCAN), total=2))
        self.assertRegex(one, r'^pages-[0-9a-f]{32}$')
        self.assertEqual(one, pc.report_mark(stored(page(1, **SCAN), total=2)))
        self.assertNotEqual(one, pc.report_mark(stored(page(2, **SCAN), total=2)))
        self.assertNotIn('picture', one)
        # refutation D976: the lines' short words are printed too, so they are marked too (never a note's sentence,
        # which the PDF never prints: D983)
        lines = {'L1': {'possible': False, 'words': [[1, 'not matched: scan or photo of a page']]}}
        self.assertNotEqual(one, pc.report_mark(stored(page(1, **SCAN), total=2), lines))
        self.assertNotEqual(pc.report_mark(stored(page(1, **SCAN), total=2), lines),
                            pc.report_mark(stored(page(1, **SCAN), total=2),
                                           {'L1': {'possible': False, 'words': [[1, 'other words']]}}))

    def test_a_report_prints_nothing_of_the_per_line_rules_note_alone_so_the_mark_never_names_it(self):
        # the lead's D991: repair 3 printed the per-line rule's note (D988) under an uncited line's quotes and marked it
        # with or without a check, so every PDF release 4.4 stored of a round it coded with an uncited line went stale
        # at the install, for a sentence REVIEW_QUOTE already says on each such quote. A report prints a line's note as
        # its quotes' short words alone (reported: a note a page rule made, with its kinds and pages), never the rule's
        # note alone (kinds [], no page) - and the mark is None whenever the check prints nothing, whatever the lines
        typed = stored(page(1), page(2), total=2)
        alone = pc.line_note(None, [{'text': 'w', 'page': 1}], False)
        self.assertEqual(alone, UNCITED_NOTE)
        for check in (None, typed, pc.record({'ok': False, 'error': 'time'}, SHA)):
            self.assertFalse(pc.reported(pc.line_note(check, [{'text': 'w', 'page': 1}], False)))
        flagged = stored(page(1), page(2, **SCAN), total=2)
        merged = pc.line_note(flagged, [{'text': 'w', 'page': 2}], False)  # its page's words and the rule's clause
        self.assertTrue(pc.reported(merged))
        self.assertEqual(pc.quote_words(flagged, merged, False), {2: 'not matched: scan or photo of a page'})
        possible = pc.line_note(flagged, [{'text': 'w', 'page': None}], False)
        self.assertTrue(pc.reported(possible) and pc.possible(possible))
        self.assertTrue(pc.reported(pc.line_note(stored(page(1, **OCR)), [{'text': 'w', 'page': 1}], True)))
        for value in (None, {}, {'kinds': []}, {'kinds': None, 'pages': [1]}, 'note'):
            self.assertFalse(pc.reported(value))
        # the check prints nothing: no mark, whatever the lines (repair 3 marked a line's 'text' here)
        lines = {'L1': {'possible': False, 'words': [], 'text': alone['text']}}
        for check in (None, typed):
            self.assertIsNone(pc.report_mark(check, lines))
            self.assertIsNone(pc.report_mark(check, {'L1': {'possible': False, 'words': [[1, 'not matched: x']]}}))

    def test_which_quotes_of_a_noted_line_carry_the_short_words(self):
        facts = stored(page(1), page(2, **SCAN), total=3)
        named = pc.line_note(facts, [{'text': 'x', 'page': 2}], False)
        self.assertTrue(pc.quote_noted(named, 2, 3))
        self.assertFalse(pc.quote_noted(named, 1, 3))
        possible = pc.line_note(facts, [{'text': 'x', 'page': None}, {'text': 'y', 'page': 1}], False)
        self.assertTrue(pc.possible(possible))
        self.assertFalse(pc.possible(named))
        self.assertTrue(pc.quote_noted(possible, None, 3))
        self.assertTrue(pc.quote_noted(possible, 9, 3))
        self.assertFalse(pc.quote_noted(possible, 1, 3))  # it names a page of the file: not this note's
        self.assertFalse(pc.quote_noted(None, 2, 3))
        words = pc.quote_words(facts, named, False)
        self.assertEqual((pc.quote_short(named, words, 2, 3), pc.quote_short(named, words, 1, 3)),
                         ('not matched: scan or photo of a page', None))
        self.assertEqual(pc.quote_short(possible, pc.quote_words(facts, possible, False), None, 3),
                         'not matched: page not named')
        self.assertIsNone(pc.quote_short(None, words, 2, 3))


class DocumentedLimitTests(SimpleTestCase):
    """The lead's D995 (the final refutation's refute:false-allclear, MEDIUM): the module, the API guide and the
    architecture said the per-line rule (D988) covers the page rules' known gaps "and every other page a rule misses", a
    quote from such a page being "not in the file's text" - false wherever the API cites a page's hidden text layer: the
    line is cited, and the per-line rule notes a line with no citation at all. Each now says so, and records a quote
    cited from a hidden layer hides_text misses as an UNCOVERED known limit - which the rules below are measured to
    have, so the record cannot outlive the limit unnoticed."""

    QUOTE = [{'text': 'Balloon dilation to 35 mm.', 'page': 1}]

    @staticmethod
    def documents() -> dict:
        root = Path(settings.BASE_DIR)
        return {name: ' '.join(path.read_text(encoding='utf-8').split()) for name, path in (
            ('studio/pagecheck.py', Path(pc.__file__)), ('API.md', root / 'API.md'),
            ('ARCHITECTURE.md', root / 'ARCHITECTURE.md'))}

    def test_the_per_line_rule_is_said_to_cover_lines_with_no_citation_and_the_hidden_layer_gap_to_be_uncovered(self):
        sparse = {'studio/pagecheck.py': 'under HIDDEN_CHARS hidden characters',
                  'API.md': 'under 50 hidden characters', 'ARCHITECTURE.md': 'under 50 hidden characters'}
        for name, text in self.documents().items():
            with self.subTest(document=name):
                for claim in ('every other page a rule misses', "not in the file's text",
                              'limits the per-line rule below covers', 'They are limits the per-line rule covers'):
                    self.assertNotIn(claim, text)
                for said in ('covers them for a line with no citation at all',
                             'UNCOVERED, a known limit no rule of this release notes', sparse[name],
                             "or fewer than the page's body shows", 'words the page may not show', "a later release's"):
                    self.assertIn(said, text)

    def test_the_uncovered_limit_is_what_the_rules_do(self):
        # the refutation's inputs: a scan whose text layer the API cited, the layer under half the page's text outside
        # the bands (a typed index block on a full-page scan; an OCR'd inset scan on a typed note) or under HIDDEN_CHARS
        # - no kind, so "checked, no warnings", and the cited line no note; the same quote uncited is noted (the
        # per-line rule), and the control - a layer at least as large as the body - is hidden_text, its cited line noted
        uncovered = {'an index block on an OCR layer': page(1, chars=351, hidden=120, body=231, cover=1.0, dpi=300.0),
                     'a layer under HIDDEN_CHARS': page(1, chars=349, hidden=49, body=300, cover=1.0, dpi=300.0),
                     "an OCR'd inset scan on a typed note": page(1, chars=1800, hidden=300, body=1500, cover=0.3,
                                                                  dpi=300.0)}
        for name, facts in uncovered.items():
            with self.subTest(page=name):
                made = stored(facts)
                self.assertEqual(pc.page_check(made), {'state': 'checked', 'pages': 1, 'text': None, 'warnings': []})
                self.assertIsNone(pc.line_note(made, self.QUOTE, True))  # cited: noted on no line
                self.assertEqual(pc.line_note(made, self.QUOTE, False), UNCITED_NOTE)  # no citation: the per-line rule
        # a sparse layer on a picture page: the picture rule warns of the page, and still no line is noted
        sparse = stored(page(1, chars=49, hidden=49, body=0, cover=1.0, dpi=300.0))
        self.assertEqual([item['kind'] for item in pc.page_check(sparse)['warnings']], ['picture'])
        self.assertIsNone(pc.line_note(sparse, self.QUOTE, True))
        control = stored(page(1, chars=531, hidden=300, body=231, cover=1.0, dpi=300.0))
        self.assertEqual([item['kind'] for item in pc.page_check(control)['warnings']], ['hidden_text'])
        self.assertEqual(pc.line_note(control, self.QUOTE, True)['text'],
                         'The quotes for this code may have been matched to hidden text on page 1 rather than to '
                         'what the page shows. Compare them with the page before approving.')
