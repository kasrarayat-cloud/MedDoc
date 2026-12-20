"""Release 4.7's repair of the doc-quotes change (the lead's D1154), held to the owner's rule, word for word: "ok i jsut
dont want customer or ppl knmwo whatagent we are use" - no customer may learn which AI vendor or model CPT Studio uses,
from anything CPT Studio writes or shows; the doctor's own words, verified as the document's text, are shown as written
(D1148). Four repairs, each pinned here:

- DQLE-2: a vendor's or model's name an invisible character splits ("Cla", a zero-width space, "ude") is replaced by
  customer.shown on every surface - the page, the API, record.json - as the PDF's printing always replaced it
  (physician_report.said's second pass). shown() reads a name past every character drawn as nothing (customer.invisible:
  the invisible characters GAP lists, every format character, the variation selectors, the tags and the default-ignorable
  code points Unicode has not assigned) and never past a gap a reader sees, so the page, the API and the PDF agree on
  every model-written text.
- DQLE-1: customer.verbatim reads past the same characters when it tests the characters beside an occurrence, so "Astra"
  before U+2065 and "Zeneca" is a piece of a word, never the document's text, and is filtered.
- R47DQ-CLIN-1: customer.quote_mark adds VERBATIM_MARK only for a quote shown as stored where shown() would change it -
  the only quote whose printed words differ from a PDF stored before the rule - so a stored PDF whose words did not change
  stays current.
- R47DQ-CLIN-3: one decision per quote (customer.quote_verbatim, made in the page's own loop), carried by the snapshot to
  the PDF, which prints by it and never decides again: one form of each quote on the page, in the API, in record.json and
  in the PDF.

Synthetic rounds only, written in the shape studio.jobs stores; characters built with chr() so no invisible character
sits in this file."""
import hashlib
import json
from datetime import timedelta
from unittest import mock

from django.test import SimpleTestCase, TestCase, override_settings

from studio import customer, exports, jobs, models, physician_report, record_bundle, state
from studio import physician_pdf as pdf
from tests.support import rounds as r
from tests.test_physician_report_r3 import ROUND_ICD10, T0, USER, decided, encounter_double, round_double
from tests.test_verbatim_quotes import FACTS, NOTE, SurfaceCase, cited, read, row, shown_quotes

Round = models.CodingRound
DRAFT = models.ExportArtifact.DRAFT
ZWSP, U2065 = chr(0x200B), chr(0x2065)
# one of every kind of character shown() reads a name past and verbatim() a word (customer.invisible): GAP's invisible
# members (the control characters a browser draws as nothing among them), format characters (Cf) of several blocks,
# variation selectors, tags and unassigned default-ignorable code points
INVISIBLE = {
    'a control character': 0x01, 'a line tabulation': 0x0B, 'an information separator': 0x1F, 'delete': 0x7F,
    'a C1 control': 0x85,
    'soft hyphen': 0x00AD, 'combining grapheme joiner': 0x034F, 'Arabic letter mark': 0x061C,
    'Hangul choseong filler': 0x115F, 'Khmer inherent vowel': 0x17B4, 'Mongolian variation selector': 0x180B,
    'Mongolian vowel separator': 0x180E, 'zero-width space': 0x200B, 'zero-width non-joiner': 0x200C,
    'zero-width joiner': 0x200D, 'left-to-right mark': 0x200E, 'right-to-left override': 0x202E, 'word joiner': 0x2060,
    'invisible plus': 0x2064, 'unassigned U+2065': 0x2065, 'left-to-right isolate': 0x2066,
    'nominal digit shapes': 0x206F, 'Hangul filler': 0x3164, 'variation selector 1': 0xFE00,
    'variation selector 16': 0xFE0F, 'zero-width no-break space': 0xFEFF, 'halfwidth Hangul filler': 0xFFA0,
    'unassigned U+FFF0': 0xFFF0, 'unassigned U+FFF8': 0xFFF8, 'interlinear annotation anchor': 0xFFF9,
    'object replacement character': 0xFFFC, 'shorthand format letter overlap': 0x1BCA0,
    'musical symbol begin beam': 0x1D173, 'unassigned U+E0000': 0xE0000, 'language tag': 0xE0001,
    'unassigned U+E0002': 0xE0002, 'tag latin capital letter A': 0xE0041, 'cancel tag': 0xE007F,
    'unassigned U+E0080': 0xE0080, 'variation selector 17': 0xE0100, 'variation selector 256': 0xE01EF,
    'unassigned U+E01F0': 0xE01F0, 'unassigned U+E0FFF': 0xE0FFF, 'Arabic number sign (Cf)': 0x0600,
    'Syriac abbreviation mark (Cf)': 0x070F, 'Kaithi number sign (Cf)': 0x110BD, 'Egyptian hieroglyph joiner (Cf)': 0x13430}
# what a reader sees as a gap - never read past inside a name: a split there is two words, as written
VISIBLE = {'space': 0x20, 'tab': 0x09, 'line feed': 0x0A, 'form feed': 0x0C, 'carriage return': 0x0D,
           'no-break space': 0xA0, 'hyphen-minus': 0x2D, 'underscore': 0x5F, 'hyphen': 0x2010, 'en dash': 0x2013,
           'line separator': 0x2028, 'blank Braille cell': 0x2800, 'ideographic space': 0x3000,
           'Ogham space mark': 0x1680}
NAMES = ('Claude', 'GEMINI', 'Corti', 'Astra', 'Fable', 'OpenAI', 'Anthropic', 'Google')


def splits(name):
    """``name`` with each invisible character at each place inside it."""
    return [name[:at] + chr(point) + name[at:] for point in INVISIBLE.values() for at in range(1, len(name))]


def release_46_mark():
    words = json.dumps(list(physician_report.quote_words()), ensure_ascii=False, separators=(',', ':'))
    return 'quotes-' + hashlib.sha256(words.encode('utf-8')).hexdigest()[:32]


def seen(text):
    """``text`` as a reader sees it: every character drawn as nothing left out."""
    return ''.join(ch for ch in text if not customer.invisible(ch))


# --- DQLE-2: a name an invisible character splits ---------------------------------------------------------------------------

class SplitNameTests(SimpleTestCase):
    def test_a_name_split_by_any_invisible_character_is_replaced(self):
        missed = []
        for name in NAMES:
            for split in splits(name):
                text = f'{split} confirmed the code.'
                if customer.shown(text) != 'The system confirmed the code.':
                    missed.append((text, customer.shown(text)))
        self.assertEqual(missed[:5], [])
        self.assertEqual(len(missed), 0)

    def test_a_model_id_and_a_whole_run_split_by_an_invisible_character_are_replaced_whole(self):
        missed = []
        for name in ('gpt-4o', 'Claude Opus 4.5', 'Gemini 2.5', 'claude-fable-5-2'):
            missed += [split for split in splits(name) if customer.shown(f'Read by {split}.') != 'Read by the system.']
        self.assertEqual(missed, [])
        # a model family split after its vendor's name is replaced with it now (a recorded limit until this repair)
        self.assertEqual(customer.shown(f'Claude Op{ZWSP}us 4.5 agreed.'), 'The system agreed.')
        # a dated id: no part of its name is left, wherever it is split - an invisible character beside the dash before
        # its family is read as written first (a gap there, as before the repair), so its date can be left after "the
        # system", as on main ("the system-20241022"): never a vendor's or a model's name
        for split in splits('claude-3-5-sonnet-20241022'):
            words = seen(customer.shown(f'Read by {split}.')).lower()
            self.assertTrue(words.startswith('read by the system'), (split, words))
            for name in ('claude', 'sonnet'):
                self.assertNotIn(name, words, split)

    def test_a_gap_a_reader_sees_is_never_read_past(self):
        for name, point in VISIBLE.items():
            with self.subTest(name):
                text = f'Cla{chr(point)}ude confirmed the code.'
                self.assertEqual(customer.shown(text), text)

    def test_the_words_around_it_and_a_name_the_text_as_written_already_held_are_as_before(self):
        cases = {f'Reviewed by {ZWSP}Cla{ZWSP}ude.': f'Reviewed by {ZWSP}the system.',  # invisible before it: kept
                 # a name only a reader sees takes the words what a reader sees before it calls for
                 f'Read by the {ZWSP}Cla{ZWSP}ude reader.': f'Read by the {ZWSP}system reader.',
                 f'Done.{ZWSP} Cla{ZWSP}ude agreed.': f'Done.{ZWSP} The system agreed.',
                 # a name the text as written held keeps the words it was always given, byte for byte
                 f'Read by the {ZWSP}Claude reader.': f'Read by the {ZWSP}the system reader.',
                 f'Done.{ZWSP} Claude agreed.': f'Done.{ZWSP} the system agreed.',
                 f'Claude{ZWSP}Opus 4.5 agreed.': 'The system agreed.',  # one run across an invisible gap, as before
                 f'Dr. Claude{ZWSP}tte': f'Dr. The system{ZWSP}tte',  # read as written first, as before (no name lost)
                 f'An affable{ZWSP} nurse; Geminid meteors.': f'An affable{ZWSP} nurse; Geminid meteors.',
                 f'Received the Astra{U2065}Zeneca vaccine.': f'Received the system{U2065}Zeneca vaccine.'}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(customer.shown(text), expected)
                self.assertEqual(customer.shown(expected), expected)  # nothing left to replace

    def test_every_character_the_printing_deletes_is_one_shown_reads_a_name_past(self):
        # physician_pdf.clean_text deletes what a report's fonts draw as nothing before said()'s second pass: each such
        # character inside a name is read past on the page too, so that pass finds nothing the page did not
        points = [point for point in range(0x110000) if not 0xD800 <= point <= 0xDFFF and point != ord('x')]
        printed = pdf.clean_text('x'.join(chr(point) for point in points)).split('x')
        self.assertEqual(len(printed), len(points))
        deleted = [point for point, part in zip(points, printed) if part == '']
        self.assertGreater(len(deleted), 4000)  # the control: the printing deletes thousands
        unread = [hex(point) for point in deleted if customer.shown(f'Cla{chr(point)}ude') != 'The system']
        self.assertEqual(unread, [])

    def test_the_pdf_prints_what_the_page_shows_of_every_model_written_text(self):
        contexts = ('{} confirmed the code.', 'Reviewed by {}.', 'the {} model agreed', 'Dr. {} Martin saw the patient.',
                    'Received the {}Zeneca vaccine.', 'held: {}Timeout', 'the reading{} step',
                    'organ of {} - OPUS 2 processor', '{}tte')
        texts = [context.format(written) for name in (*NAMES, 'gpt-4o', 'Claude Opus 4.5')
                 for written in (name, *splits(name), *(chr(point) + name for point in INVISIBLE.values()),
                                 *(name + chr(point) for point in INVISIBLE.values()))
                 for context in contexts]
        self.assertGreater(len(texts), 20000)
        differ = [text for text in texts if physician_report.said(text) != pdf.clean_text(customer.shown(text))]
        self.assertEqual(differ[:5], [])
        self.assertEqual(len(differ), 0)
        named = [text for text in texts if customer._NAME_RUN.search(seen(customer.shown(text)))]
        self.assertEqual(named[:5], [])  # and no name is left where a reader sees one


class SplitNameSurfaceTests(SurfaceCase):
    @override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))
    def test_the_api_record_json_and_the_pdf_replace_it_in_every_text_a_model_wrote(self):
        claude, gemini = f'Cla{ZWSP}ude', f'Gem{ZWSP}ini'
        codes = [row('45385', 'needs_review', [(f'{claude} confirmed the code.', 2)], read('as_written'), line='L1',
                     reason=f'{claude} documented the snare.', question=f'Did {gemini} read page 2?',
                     check_reason=f'{claude} Op{ZWSP}us 4.5 agrees.')]
        enc = self.written(codes, problems=[f'{claude} signed the note.'],
                           questions=[{'id': 'q1', 'text': f'Was the {gemini} step consented?', 'codes': [],
                                       'lines': ['L1'], 'source': 'reader'}])
        payload = self.detail(enc)
        line = payload['codes'][0]
        self.assertEqual(line['quotes'], [{'text': 'The system confirmed the code.', 'page': 2}])  # no passage holds it
        self.assertIsNone(line['page_note']['reads'])  # R47B-CLIN-1: a quote the filter rewrote takes no reading
        self.assertEqual(line['reason'], 'The system documented the snare.')
        self.assertEqual(line['question'], 'Did the system read page 2?')
        self.assertEqual(line['second_check']['reason'], 'The system agrees.')
        self.assertEqual(payload['notes'], ['The system signed the note.'])
        self.assertEqual(payload['questions'][0]['text'], 'Was the system step consented?')
        words = seen(json.dumps(payload, ensure_ascii=False)).lower()
        for name in ('claude', 'gemini', 'opus'):
            self.assertNotIn(name, words)
        record = record_bundle.record_json(enc, models.Membership.objects.get(user=self.reviewer, workspace=self.ws))
        self.assertEqual(record['rounds'][0]['codes'][0]['quotes'], line['quotes'])
        self.assertNotIn('claude', seen(json.dumps(record, ensure_ascii=False)).lower())
        text = self.report_text(enc, 'draft')
        self.assertIn('“The system confirmed the code.”', text)
        self.assertIn('Reason: The system documented the snare.', text)
        self.assertNotIn('second reading of the page image', text)
        for name in ('claude', 'gemini', 'opus'):
            self.assertNotIn(name, text.lower())


# --- DQLE-1: the whole-word test reads past the same characters --------------------------------------------------------------

class WholeWordTests(SimpleTestCase):
    CASES = {
        'U+2065 inside AstraZeneca': ('Received the Astra', 'Received the Astra{}Zeneca vaccine.', 'Received the system'),
        'U+2065 inside Claudette': ('Dr. Claude', 'Dr. Claude{}tte Martin saw the patient.', 'Dr. The system'),
        'U+2065 before the quote': ('Gemini study.', 'Twin{}Gemini study.', 'The system study.'),
    }

    def test_a_quote_ending_or_starting_inside_a_word_past_any_invisible_character_is_never_verified(self):
        for name, (quote, passage, filtered) in self.CASES.items():
            for point in (0x2065, 0xFFF0, 0xE0002, 0xE0080, 0xE01F0, 0xE0FFF, 0x200B, 0xFE0F):
                with self.subTest(name, point=hex(point)):
                    citations = cited(passage.format(chr(point)))
                    self.assertFalse(customer.verbatim(quote, 2, customer.citations_index(citations)))
                    made = row('45385', 'ready', [(quote, 2)], line='L1')
                    self.assertEqual(shown_quotes(made, citations), [filtered])

    def test_a_quote_ending_where_the_word_does_past_an_invisible_character_is_still_verified(self):
        for point in (0x2065, 0xFFF0, 0xE0002, 0xE01F0):
            with self.subTest(point=hex(point)):
                citations = cited(f'Received the Astra{chr(point)} vaccine.')
                self.assertTrue(customer.verbatim('Received the Astra', 2, customer.citations_index(citations)))
                made = row('45385', 'ready', [('Received the Astra', 2)], line='L1')
                self.assertEqual(shown_quotes(made, citations), ['Received the Astra'])  # the document's own words


# --- R47DQ-CLIN-1: the report mark moves only where the printed words do --------------------------------------------------------

def _round(rows, citations, diagnoses=None):
    from types import SimpleNamespace
    return SimpleNamespace(page_facts=None, codes=rows, diagnoses=diagnoses, citations=citations, state=Round.DONE,
                           context={})


class MarkTests(SimpleTestCase):
    def test_a_verbatim_quote_the_filter_leaves_as_it_is_never_moves_the_mark(self):
        for quote in ('The cortical margin was smooth.', 'An affable nurse helped.', 'Geminid meteors were noted.',
                      'Seen as transient.', 'Fabled results.'):
            with self.subTest(quote=quote):
                self.assertEqual(customer.shown(quote), quote)  # nothing the filter replaces
                citations = cited(f'Synthetic note. {quote}')
                made = [row('45385', 'ready', [(quote, 2)], line='L1')]
                self.assertTrue(customer.verbatim(quote, 2, customer.citations_index(citations)))
                self.assertEqual(customer.quote_mark(_round(made, citations)), release_46_mark())
                dx = [r.diagnosis_row('D1', 'Z00.6', 'ready', evidence=[{'quote': quote, 'page': 2}])]
                self.assertEqual(customer.quote_mark(_round([], citations, dx)), release_46_mark())

    def test_a_verbatim_quote_the_filter_would_change_still_moves_it_once(self):
        for quote in ('GEMINI trial follow-up.', f'Dr. Cl{ZWSP}aude Martin saw the patient.', 'Protocol gpt-4 noted.'):
            with self.subTest(quote=quote):
                made = [row('45385', 'ready', [(quote, 2)], line='L1')]
                self.assertEqual(customer.quote_mark(_round(made, {})), release_46_mark())  # filtered: as before
                self.assertNotEqual(customer.quote_mark(_round(made, cited(f'Synthetic note. {quote}'))),
                                    release_46_mark())


@override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))
class StoredReportTests(SurfaceCase):
    def test_a_pdf_whose_printed_words_did_not_change_stays_current(self):
        quote = 'The cortical margin was smooth.'
        enc = self.written([row('45385', 'ready', [(quote, 2)], line='L1')], citations=cited(f'Synthetic note. {quote}'),
                           facts=None)
        with mock.patch.object(customer, 'verbatim', return_value=False):  # the code before the owner's rule
            made = self.client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
                {'kind': 'draft', 'fmt': 'pdf', 'round': 1}), content_type='application/json')
            self.assertEqual(made.status_code, 201, made.content)
        self.assertEqual([report['current'] for report in self.detail(enc)['reports']], [True])  # never "Earlier"


# --- R47DQ-CLIN-3: one decision per quote, one form on every surface ------------------------------------------------------------

def _snapshot(rows, citations, kind=DRAFT):
    round_ = round_double(rows, citations=citations)
    round_.page_facts = FACTS
    encounter = encounter_double()
    with mock.patch.object(jobs, 'round_icd10', ROUND_ICD10, create=True):
        snap = exports.snapshot(encounter, round_, {item['line']: decided() for item in rows}, kind, USER,
                                T0 + timedelta(hours=1))
    return snap, round_, encounter


def _built(snap, round_, encounter):
    with mock.patch.object(jobs, 'round_icd10', ROUND_ICD10, create=True):
        return physician_report.build(snap, encounter=encounter, round_=round_, all_lines=len(snap['items']))


class OneDecisionTests(TestCase):  # the snapshot reads the found answers and typed answers (none here)
    ROWS = [row('45385', 'ready', [('GEMINI trial follow-up.', 2)], line='L1'),
            row('45380', 'ready', [('Reviewed by Claude.', 2), ('GEMINI trial follow-up.', 2)], line='L2')]

    def test_the_snapshot_carries_the_pages_decision_for_each_quote_it_shows(self):
        snap, round_, _encounter = _snapshot(self.ROWS, cited())
        index = customer.citation_index(round_)
        self.assertEqual(snap['release_3']['verbatim'], [[True], [False, True]])
        self.assertEqual(snap['release_3']['verbatim'], [customer.quote_verbatim(made, index) for made in self.ROWS])
        self.assertEqual([item['quotes'] for item in snap['items']],
                         [customer.quotes(made, index) for made in self.ROWS])
        self.assertNotIn('verbatim', snap['items'][0])  # release 2's items keep release 2's keys

    def test_the_pdf_prints_each_quote_by_that_decision_and_never_decides_again(self):
        snap, round_, encounter = _snapshot(self.ROWS, cited())
        with mock.patch.object(customer, 'verbatim', side_effect=AssertionError('the PDF decided again')):
            report = _built(snap, round_, encounter)
            self.assertEqual([[entry.quote for entry in made.evidence] for made in report.rows],
                             [['GEMINI trial follow-up.'], ['Reviewed by the system.', 'GEMINI trial follow-up.']])
            # the same words with the other decision carried: the PDF follows the decision, not a check of its own
            other = {**snap, 'release_3': {**snap['release_3'], 'verbatim': [[False], [False, False]]}}
            report = _built(other, round_, encounter)
        self.assertEqual([[entry.quote for entry in made.evidence] for made in report.rows],
                         [['The system trial follow-up.'], ['Reviewed by the system.', 'The system trial follow-up.']])

    def test_a_diagnosis_carries_its_own_decision_from_the_row_it_is_shown_from(self):
        diagnoses = [r.diagnosis_row('D1', 'Z00.6', 'needs_review', evidence=[{'quote': 'GEMINI trial follow-up.',
                                                                               'page': 2}]),
                     r.diagnosis_row('D2', 'Z00.7', 'needs_review', evidence=[{'quote': f'Cla{ZWSP}ude noted it.',
                                                                               'page': 2}])]
        round_ = round_double([row('45385', 'ready', [('Synthetic note.', 2)], line='L1')], citations=cited(),
                              diagnoses=diagnoses, cpt_lines={}, context={'service_date': '2026-10-03',
                                                                          'insurance': 'medicare', 'icd10': 'on'})
        round_.page_facts = FACTS
        with mock.patch.object(jobs, 'round_icd10', ROUND_ICD10, create=True):
            snap = exports.snapshot(encounter_double(), round_, {}, DRAFT, USER, T0 + timedelta(hours=1))
        shown = {item['line']: (item['quotes'], item['verbatim']) for item in snap['release_3']['diagnoses']}
        self.assertEqual(shown, {'D1': ([{'text': 'GEMINI trial follow-up.', 'page': 2}], [True]),
                                 'D2': ([{'text': 'The system noted it.', 'page': 2}], [False])})
        real = customer.coded_round

        def swapped(*args, **kwargs):  # a view whose diagnoses are not the stored rows in their order: refused
            view = real(*args, **kwargs)
            return view._replace(diagnoses=list(reversed(view.diagnoses)))
        with mock.patch.object(jobs, 'round_icd10', ROUND_ICD10, create=True), \
                mock.patch.object(customer, 'coded_round', side_effect=swapped):
            with self.assertRaises(ValueError):
                exports.snapshot(encounter_double(), round_, {}, DRAFT, USER, T0 + timedelta(hours=1))


class OneFormTests(SurfaceCase):
    def test_every_surface_shows_one_form_of_each_quote_and_reads_it_alike(self):
        # each line one quote, read as written by the quote check, on page 2 (a picture page with a little text the API
        # cited): the API, record.json and the PDF show one form of it, and a reading beside it on the page and in print
        # alike - or on neither
        passage = ' '.join([NOTE, f'Dr. Cl{ZWSP}aude Martin saw the patient.', f'Received the Astra{U2065}Zeneca vaccine.'])
        quotes = {'L1': ('GEMINI trial follow-up.', 'GEMINI trial follow-up.'),  # verified
                  'L2': (f'Dr. Cl{ZWSP}aude Martin saw the patient.', f'Dr. Cl{ZWSP}aude Martin saw the patient.'),
                  'L3': (f'Cla{ZWSP}ude confirmed the code.', 'The system confirmed the code.'),  # no passage holds it
                  'L4': ('Reviewed by Claude.', 'Reviewed by the system.'),
                  'L5': ('Synthetic note.', 'Synthetic note.'),
                  'L6': ('Received the Astra', 'Received the system')}  # a piece of a word (DQLE-1)
        codes = [row(f'4538{n}', 'ready', [(quote, 2)], read('as_written'), line=line)
                 for n, (line, (quote, _shown)) in enumerate(quotes.items())]
        enc = self.written(codes, citations=cited(passage))
        payload = {code['line']: code for code in self.detail(enc)['codes']}
        record = record_bundle.record_json(enc, models.Membership.objects.get(user=self.reviewer, workspace=self.ws))
        recorded = {code['line']: code for code in record['rounds'][0]['codes']}
        round_ = state.latest_round(enc)
        snap = exports.snapshot(enc, round_, state.current_decisions(round_), DRAFT, self.reviewer, T0)
        report = physician_report.build(snap, encounter=enc, round_=round_, all_lines=len(codes))
        printed = {item['line']: made.evidence for item, made in zip(snap['items'], report.rows)}
        for line, (_quote, expected) in quotes.items():
            with self.subTest(line=line):
                self.assertEqual(payload[line]['quotes'], [{'text': expected, 'page': 2}])
                self.assertEqual(recorded[line]['quotes'], payload[line]['quotes'])
                [entry] = printed[line]
                self.assertEqual(pdf.clean_text(entry.quote), pdf.clean_text(expected))  # as the printing draws it
                read_on_page = payload[line]['page_note']['reads'] is not None
                self.assertEqual(read_on_page, expected == quotes[line][0])  # a rewritten quote keeps no reading
                self.assertEqual('second reading of the page image' in entry.locator, read_on_page)
