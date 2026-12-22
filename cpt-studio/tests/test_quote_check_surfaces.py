"""Release 4.7 (R47-3, R47-6; the build plan's 3.4, 4.3-4.6, 6 and 8): the quote check's reading on every surface. Each
line's reading is read back from its stored row by its quotes' index (studio.customer.quote_reads, built in one loop with
quotes(): the worst answer of the evidence quotes merged into a shown quote; a record that does not match reads
not_read, never on the page); page_note.reads carries it on every note (null where no reading covers the line) and the
note's text says what it found - in both numbers, in plain words that never call it a match with the file and say "not
on the page" only of the second reading; the page's copy of the per-quote words is pinned to the server's; the PDF
report prints each quote's reading after its locator and its mark moves exactly when the printed words move; the
console's round card shows its counts (and each line's reading only with the content open) and the check's runs, with
their reconcile; the record bundle carries the reading as the page does. Synthetic rounds only, written in the shape
studio.jobs stores."""
import json
import re

from django.test import SimpleTestCase, TestCase

from studio import customer, models, operator, pagecheck, quotecheck, record_bundle
from studio.fable import quotecheck as fq
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_pagecheck_report import doubled, flat

Round = models.CodingRound
SHA = 'c' * 64
CONTRACT = json.loads((r.ROOT / 'ops' / 'verification' / 'customer-contract.json').read_text(encoding='utf-8'))
APP = (r.ROOT / 'studio' / 'static' / 'studio' / 'app.js').read_text(encoding='utf-8')


def page(n, **facts):
    base = {'n': n, 'read': True, 'chars': 1500, 'hidden': 0, 'cover': 0.0, 'dpi': None, 'paints': 0,
            'turn': [1500, 0, 0, 0], 'rotate': 0, 'wide': False, 'widgets': 0}
    return {**base, **facts}


DRAWN = {'chars': 0, 'paints': 1500, 'turn': [0, 0, 0, 0]}
SCAN = {'chars': 0, 'cover': 1.0, 'dpi': 300.0, 'turn': [0, 0, 0, 0]}
# page 1 typed, pages 2 and 3 drawn text, page 4 a picture of a page
FACTS = pagecheck.record({'ok': True, 'pages': 4, 'fields': 0, 'xfa': False, 'late': False,
                          'page': [page(1), page(2, **DRAWN), page(3, **DRAWN), page(4, **SCAN)]}, SHA)


def evidence(*items):
    return [{'quote': text, 'page': number} for text, number in items]


def read(*answers, why='', held=False):
    return {'v': 1, 'quotes': list(answers), 'why': why, 'held': held}


def row(code, status, items, reading=None, **kwargs):
    made = r.row(code, status, evidence=evidence(*items), **kwargs)
    return {**made, quotecheck.KEY: reading} if reading is not None else made


def note(items, reads, *, why='', held=False, noun='code'):
    quotes = [{'text': text, 'page': number} for text, number in items]
    return pagecheck.note(FACTS, quotes, False, noun, reads, why=why, held=held)


class NoteWordsTests(SimpleTestCase):
    def test_every_sentence_in_both_numbers(self):
        one, two = [('First made-up words.', 2)], [('First made-up words.', 2), ('Second made-up words.', 3)]
        cases = {
            ('on', 1): (note(one, ['as_written']), 'Checked by a second reading of the page image: the quote for this '
                        'code is on page 2. This is a reading of the image, not a match to the file.'),
            ('on, reworded', 1): (note(one, ['other_words']), 'Checked by a second reading of the page image: the quote '
                                  'for this code is on page 2, in other words. This is a reading of the image, not a '
                                  'match to the file.'),
            ('on', 2): (note(two, ['as_written', 'as_written']), 'Checked by a second reading of the page image: the '
                        'quotes for this code are on pages 2 and 3. This is a reading of the image, not a match to '
                        'the file.'),
            ('on, one reworded', 2): (note(two, ['other_words', 'as_written']), 'Checked by a second reading of the '
                                      'page image: the quotes for this code are on pages 2 and 3, one of them in other '
                                      'words. This is a reading of the image, not a match to the file.'),
            ('on, both reworded', 2): (note(two, ['other_words', 'other_words']), 'Checked by a second reading of the '
                                       'page image: the quotes for this code are on pages 2 and 3, 2 of them in other '
                                       'words. This is a reading of the image, not a match to the file.'),
            ('not found, held', 1): (note(one, ['not_on_page'], held=True), 'A second reading of the page image did not '
                                     'find the quote for this code on page 2. This code waits for your review: compare '
                                     'the quote with page 2 before approving.'),
            ('unreadable', 1): (note(one, ['unreadable']), 'A second reading of the page image could not read the quote '
                                'for this code on page 2. Compare the quote with page 2 before approving.'),
            ('not made, held', 1): (note(one, ['not_read'], held=True), 'A second reading of the page image could not '
                                    'be made for the quote for this code. This code waits for your review: compare the '
                                    'quote with page 2 before approving.'),
            ('some, held', 2): (note(two, ['as_written', 'not_on_page'], held=True), 'A second reading of the page '
                                'image confirmed 1 of the 2 quotes for this code; the words beside each quote say which. '
                                'This code waits for your review: compare the quotes with pages 2 and 3 before '
                                'approving.'),
            ('none made, held', 1): (note(one, ['not_read'], why='busy', held=True), 'CPT Studio could not make its '
                                     'second reading of the page image this time, so the quote for this code is not '
                                     'checked. This code waits for your review: compare it with page 2 before '
                                     'approving.'),
            ('none made', 2): (note(two, ['not_read', 'not_read'], why='ceiling'), 'CPT Studio could not make its '
                               'second reading of the page image this time, so the quotes for this code are not '
                               'checked. Compare them with pages 2 and 3 before approving.'),
        }
        for name, (made, words) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(made['text'], words)
                self.assertEqual(made['kinds'], ['drawn_text'])
        self.assertEqual(note(one, ['as_written'], noun='diagnosis')['text'].count('this diagnosis is on page 2'), 1)
        self.assertEqual(note(one, ['as_written'])['reads'], ['as_written'])
        self.assertEqual(note(two, ['other_words', 'unreadable'])['pages'], [2, 3])

    def test_the_words_say_no_more_than_the_reading_knows(self):
        sentences = [*pagecheck.READ_ON, *pagecheck.READ_REWORDED, *pagecheck.READ_ONE.values(), pagecheck.READ_SOME,
                     *pagecheck.READ_NONE, pagecheck.READ_HELD, pagecheck.READ_COMPARE,
                     *(pagecheck.READ_PREFIX + words for words in pagecheck.READ_WORDS.values()),
                     *(pagecheck.READ_SHORT + words for words in pagecheck.READ_WORDS.values())]
        for sentence in sentences:
            with self.subTest(sentence=sentence):
                lowered = sentence.lower()
                for word in ('checked against', 'against the file', 'against the document', 'verified',
                             'matched to the file', 'not found in the file'):
                    self.assertNotIn(word, lowered)
                self.assertFalse(sentence.startswith(pagecheck.NOTE_POSSIBLE.split('{', 1)[0]))  # possible() reads it
        # "not on the page" only as the second reading's own words, after its prefix - never in a note's sentence
        for sentence in [*pagecheck.READ_ON, *pagecheck.READ_ONE.values(), pagecheck.READ_SOME, *pagecheck.READ_NONE]:
            self.assertNotIn('not on the page', sentence.lower())
        self.assertEqual(pagecheck.READ_WORDS['not_on_page'], 'not on the page')
        self.assertTrue(pagecheck.READ_PREFIX.startswith('Second reading of the page image'))
        self.assertEqual(set(pagecheck.READ_WORDS), set(fq.READINGS))
        self.assertEqual(pagecheck.READ_ON_PAGE, fq.ON_THE_PAGE)
        # the customer denylist reads every one of them, each in both numbers as rendered
        sc = r.scan_customer()
        ctx = sc.scan_context()
        rendered = [note([('Made-up words.', 2)], [word], held=True)['text'] for word in fq.READINGS]
        rendered += [note([('Made-up.', 2), ('Words.', 3)], ['as_written', word], why=why)['text']
                     for word in fq.READINGS for why in ('', 'busy')]
        for text in sentences + rendered:
            self.assertEqual(sc.scan_text(text, ctx, 'dom'), [], text)

    def test_a_note_with_no_reading_is_release_4_6s_with_reads_null(self):
        quotes = [{'text': 'Made-up words.', 'page': 2}]
        self.assertEqual(pagecheck.note(FACTS, quotes, False), {**pagecheck.line_note(FACTS, quotes, False),
                                                                 'reads': None})
        self.assertIsNone(pagecheck.note(FACTS, [], False))
        # a reading of a line reads_again does not read again (a typed page; a cited line) shows release 4.6's note
        typed = [{'text': 'Typed words.', 'page': 1}]
        self.assertEqual(pagecheck.note(FACTS, typed, False, 'code', ['as_written']),
                         {**pagecheck.line_note(FACTS, typed, False), 'reads': None})
        self.assertEqual(pagecheck.note(FACTS, quotes, True, 'code', ['as_written']), None)  # cited, a typed page
        # a reading whose length is not the quotes' is never shown
        self.assertIsNone(pagecheck.note(FACTS, quotes, False, 'code', ['as_written', 'as_written'])['reads'])

    def test_the_pages_copy_of_the_words_is_the_servers(self):
        prefix = re.search(r"^const READ_PREFIX = '([^']*)';$", APP, re.M)
        words = re.search(r"^const READ_WORDS = (\{[^\n]*\});$", APP, re.M)
        self.assertIsNotNone(prefix)
        self.assertIsNotNone(words)
        self.assertEqual(prefix.group(1), pagecheck.READ_PREFIX)
        parsed = json.loads(re.sub(r'(\w+):', r'"\1":', words.group(1)).replace("'", '"'))
        self.assertEqual(parsed, pagecheck.READ_WORDS)


class QuoteReadsTests(SimpleTestCase):
    def test_reads_align_with_the_shown_quotes_worst_first(self):
        index = customer.citations_index({})
        # evidence: Q-a on page 2, a blank quote, Q-a again with other spacing (merged), Q-b on page 3
        made = row('45385', 'ready', [('Made-up a.', 2), ('  ', 2), ('Made-up   a.', 2), ('Made-up b.', 3)],
                   read('as_written', None, 'not_on_page', 'other_words'))
        self.assertEqual(customer.quotes(made, index), [{'text': 'Made-up a.', 'page': 2},
                                                        {'text': 'Made-up b.', 'page': 3}])
        self.assertEqual(customer.quote_reads(made, index), ['not_on_page', 'other_words'])
        # quotes() is byte for byte release 4.6's: the reading never changes what is shown
        bare = {key: value for key, value in made.items() if key != quotecheck.KEY}
        self.assertEqual(customer.quotes(made, index), customer.quotes(bare, index))
        self.assertIsNone(customer.quote_reads(bare, index))

    def test_a_record_that_does_not_match_reads_not_read_never_on_the_page(self):
        index = customer.citations_index({})
        for name, reading in (('short', read('as_written')), ('long', read('as_written', 'as_written', 'as_written')),
                              ('not made', read('as_written', 'as_written', why='busy')),
                              ('a word outside', read('surely', 'as_written')), ('not a list', {'quotes': 'x'})):
            made = row('45385', 'ready', [('Made-up a.', 2), ('Made-up b.', 3)], reading)
            with self.subTest(record=name):
                expected = ['not_read', 'as_written'] if name == 'a word outside' else ['not_read', 'not_read']
                self.assertEqual(customer.quote_reads(made, index), expected)

    def test_a_cited_line_has_no_reading(self):
        index = customer.citations_index({'L1': [{'text': 'Cited words.', 'page': 2, 'source': 'reader'}]})
        made = {**row('45385', 'ready', [('Made-up a.', 2)], read('as_written')), 'line': 'L1'}
        self.assertIsNone(customer.quote_reads(made, index))

    def test_a_line_whose_quote_the_name_filter_rewrote_shows_no_reading(self):
        # R47B-CLIN-1 (the lead's D1095): the reading read the stored words; the filter shows "organ of the system" for
        # "organ of Corti" - so that line carries no reading on any surface, and the filter itself is unchanged
        index = customer.citations_index({})
        renamed = row('45385', 'ready', [('The organ of Corti was examined.', 2), ('Made-up b.', 3)],
                      read('as_written', 'as_written'))
        self.assertEqual(customer.quotes(renamed, index), [{'text': 'The organ of the system was examined.', 'page': 2},
                                                           {'text': 'Made-up b.', 'page': 3}])
        self.assertIsNone(customer.quote_reads(renamed, index))
        plain = row('45380', 'ready', [('Made-up a.', 2)], read('as_written'))
        self.assertEqual(customer.quote_reads(plain, index), ['as_written'])  # every other line as before


class SurfaceCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)
        self.sc = r.scan_customer()

    def written(self, codes, *, citations=None, diagnoses=None):
        enc = self.encounter(pdf=True)
        round_ = r.write_round(enc, codes=codes, citations=citations, diagnoses=diagnoses,
                               diagnosis_reference={'service_date_used': None, 'lookups': [], 'cpt_lines': {}}
                               if diagnoses is not None else None)
        fields = {'page_facts': FACTS}
        if diagnoses is not None:
            fields['context'] = {**round_.context, 'icd10': 'on'}
        Round.objects.filter(pk=round_.pk).update(**fields)
        return enc

    def detail(self, enc) -> dict:
        answer = self.client.get(f'/api/encounters/{enc.pk}')
        self.assertEqual(answer.status_code, 200)
        payload = answer.json()
        self.assertEqual(self.sc.shape_problems(payload, CONTRACT['encounter']), [])
        return payload


class ApiTests(SurfaceCase):
    def test_page_note_reads_on_every_note_and_the_reading_beside_each_quote(self):
        codes = [row('45385', 'needs_review', [('Made-up a.', 2), ('Made-up b.', 3)],
                     read('as_written', 'not_on_page', held=True)),  # L1 read, held
                 row('45380', 'ready', [('Made-up c.', 4)], read('other_words')),  # L2 read, on the page
                 row('45378', 'ready', [('Typed words.', 1)]),  # L3 uncited on a typed page: no reading
                 row('45390', 'ready', [('Made-up d.', 2)]),  # L4 in the trigger, no reading (the check off)
                 row('45391', 'ready', [('Made-up e.', 2)], read('as_written')),  # L5 cited on a typed page: never shown
                 row('45392', 'ready', [('Made-up f.', 2)], read('as_written'))]  # L6 cited on page 2 alone, drawn text
        citations = {'L5': [{'text': 'Cited words.', 'page': 1, 'source': 'reader'}],
                     'L6': [{'text': 'A fax line.', 'page': 2, 'source': 'reader'}]}
        payload = self.detail(self.written(codes, citations=citations))
        notes = {code['line']: code['page_note'] for code in payload['codes']}
        self.assertEqual(notes['L1']['reads'], ['as_written', 'not_on_page'])
        self.assertEqual(notes['L1']['text'], 'A second reading of the page image confirmed 1 of the 2 quotes for this '
                                              'code; the words beside each quote say which. This code waits for your '
                                              'review: compare the quotes with pages 2 and 3 before approving.')
        self.assertEqual(notes['L2'], {'kinds': ['picture'], 'pages': [4], 'reads': ['other_words'],
                                       'text': 'Checked by a second reading of the page image: the quote for this code '
                                               'is on page 4, in other words. This is a reading of the image, not a '
                                               'match to the file.'})
        self.assertIsNone(notes['L3']['reads'])
        self.assertIsNone(notes['L4']['reads'])
        self.assertTrue(notes['L4']['text'].startswith('The quotes for this code come from page 2'))
        self.assertIsNone(notes['L5'])
        self.assertEqual(notes['L6']['reads'], ['as_written'])  # release 5.1 (R51-1): that citation is no line's
        statuses = {code['line']: code['status_label'] for code in payload['codes']}
        self.assertEqual(statuses['L1'], 'Needs your review')
        quotes = {code['line']: code['quotes'] for code in payload['codes']}
        self.assertEqual((quotes['L5'], quotes['L6']), ([{'text': 'Cited words.', 'page': 1}],
                                                        [{'text': 'Made-up f.', 'page': 2}]))
        self.assertEqual(len(quotes['L1']), len(notes['L1']['reads']))  # one word per quote, in the quotes' order

    def test_a_diagnosis_reads_as_a_code_does(self):
        diagnoses = [{**r.diagnosis_row('D1', 'K63.5', 'needs_review', evidence=evidence(('Made-up dx.', 3))),
                      quotecheck.KEY: read('unreadable', held=True)}]
        payload = self.detail(self.written([r.row('45385', 'ready')], diagnoses=diagnoses))
        found = payload['diagnoses'][0]['page_note']
        self.assertEqual(found['reads'], ['unreadable'])
        self.assertEqual(found['text'], 'A second reading of the page image could not read the quote for this diagnosis '
                                        'on page 3. This diagnosis waits for your review: compare the quote with page '
                                        '3 before approving.')

    def test_the_record_bundle_carries_the_reading_as_the_page_does(self):
        enc = self.written([row('45385', 'ready', [('Made-up a.', 2)], read('as_written'))])
        record = record_bundle.record_json(enc, models.Membership.objects.get(user=self.reviewer, workspace=self.ws))
        self.assertEqual(record['rounds'][0]['codes'][0]['page_note'], self.detail(enc)['codes'][0]['page_note'])
        self.assertEqual(record['rounds'][0]['codes'][0]['page_note']['reads'], ['as_written'])

    def test_no_rewritten_quote_is_presented_as_read_on_the_page(self):
        # R47B-CLIN-1 (the lead's D1095): a line one of whose quotes the vendor-name filter rewrote shows no reading -
        # reads null and the note a line with no reading has - whatever the reading found; its status (a hold
        # included) is as stored, and every other line keeps its reading
        codes = [row('45385', 'ready', [('The organ of Corti was examined.', 2)], read('as_written')),
                 row('45380', 'needs_review', [('Dr. Claude Martin saw the patient.', 2), ('Made-up b.', 3)],
                     read('as_written', 'not_on_page', held=True)),
                 row('45378', 'ready', [('Made-up c.', 4)], read('as_written'))]
        payload = self.detail(self.written(codes))
        notes = {code['line']: code['page_note'] for code in payload['codes']}
        quotes = {code['line']: [quote['text'] for quote in code['quotes']] for code in payload['codes']}
        self.assertEqual(quotes['L1'], ['The organ of the system was examined.'])  # the filter, as before
        self.assertEqual(quotes['L2'], ['Dr. The system Martin saw the patient.', 'Made-up b.'])
        self.assertEqual(notes['L1'], {'kinds': ['drawn_text'], 'pages': [2], 'reads': None,
                                       'text': 'The quotes for this code come from page 2, whose words are an image, '
                                               'and were not matched to the file word for word. Compare them with the '
                                               'page before approving.'})
        self.assertIsNone(notes['L2']['reads'])
        self.assertNotIn('second reading', notes['L2']['text'].lower())
        self.assertEqual({code['line']: code['status_label'] for code in payload['codes']}['L2'], 'Needs your review')
        self.assertEqual(notes['L3']['reads'], ['as_written'])
        self.assertTrue(notes['L3']['text'].startswith('Checked by a second reading of the page image'))


class ReportTests(TestCase):
    ROWS = [row('45385', 'needs_review', [('Made-up a.', 2), ('Made-up b.', 3)],
                read('as_written', 'not_on_page', held=True), line='L1'),
            row('45380', 'ready', [('Made-up c.', 4)], line='L2')]

    def test_each_quotes_reading_follows_its_locator_and_the_mark_moves_with_it(self):
        snap, pdf = doubled(FACTS, rows=self.ROWS, citations={})
        text = flat(pdf)
        self.assertIn('Page 2 · second reading of the page image: on the page', text)
        self.assertIn('Page 3 · second reading of the page image: not on the page', text)
        self.assertNotIn('Page 2 · not matched', text)  # the reading takes the page's short words' place
        self.assertIn('Page 4 · not matched: scan or photo of a page', text)  # a line with no reading: release 4.6's
        notes = snap['release_3']['pages']['notes']
        self.assertEqual(notes['L1']['reads'], ['as_written', 'not_on_page'])
        self.assertIsNone(notes['L2']['reads'])
        # the mark: the readings enter it, so another reading - or none - makes the report again
        bare = [{key: value for key, value in item.items() if key != quotecheck.KEY} for item in self.ROWS]
        other = [{**self.ROWS[0], quotecheck.KEY: read('as_written', 'as_written')}, self.ROWS[1]]
        marks = [customer.page_mark(_round(rows)) for rows in (self.ROWS, bare, other)]
        self.assertEqual(len(set(marks)), 3)
        self.assertNotIn('reads', customer.page_lines(_round(bare), FACTS)['L1'])  # no reading: release 4.6's mark

    def test_no_reading_follows_a_quote_the_name_filter_rewrote_in_print(self):
        # R47B-CLIN-1 (the lead's D1095): L1's quote is rewritten by the page's own filter (customer._quoted: no
        # reading on the line); so is L2's, whose name an invisible character splits - since release 4.7's repair
        # (DQLE-2, the lead's D1154) the page reads the name as it is drawn, as the PDF's printing always did (said's
        # second pass), where it showed the stored words and their reading before: neither quote is followed by a
        # reading's words, on the page or in print, each by its page's short words instead; L3's is
        rows = [row('45385', 'ready', [('The organ of Corti was examined.', 2)], read('as_written'), line='L1'),
                row('45380', 'ready', [('Dr. Cl\u200baude Martin saw the patient.', 4)], read('as_written'), line='L2'),
                row('45378', 'ready', [('Made-up c.', 3)], read('as_written'), line='L3')]
        index = customer.citations_index({})
        self.assertEqual(customer.quotes(rows[1], index), [{'text': 'Dr. The system Martin saw the patient.', 'page': 4}])
        self.assertIsNone(customer.quote_reads(rows[1], index))  # the page rewrites it too now: no reading
        snap, pdf = doubled(FACTS, rows=rows, citations={})
        text = flat(pdf)
        self.assertIn('The organ of the system was examined.', text)  # the filter, as before
        self.assertIn('Dr. The system Martin saw the patient.', text)
        self.assertIn('Page 2 · not matched: words are an image', text)
        self.assertIn('Page 4 · not matched: scan or photo of a page', text)
        self.assertNotIn('Page 2 · second reading', text)
        self.assertNotIn('Page 4 · second reading', text)
        self.assertIn('Page 3 · second reading of the page image: on the page', text)


def _round(rows):
    from types import SimpleNamespace
    return SimpleNamespace(page_facts=FACTS, codes=rows, diagnoses=None, citations={}, state=Round.DONE,
                           context={})


class ConsoleTests(SurfaceCase):
    def test_the_round_card_and_the_runs(self):
        codes = [row('45385', 'needs_review', [('Made-up a.', 2)], read('not_on_page', held=True)),
                 row('45380', 'ready', [('Made-up c.', 4)], read('as_written')),
                 row('45378', 'ready', [('Typed words.', 1)])]
        enc = self.written(codes)
        round_ = Round.objects.get(encounter=enc)
        closed = quotecheck.card(round_, content=False)
        self.assertEqual({key: value for key, value in closed.items() if key != 'counts'},
                         {'lines': 2, 'held': 1, 'places': 0, 'why': '', 'waiting': [], 'readings': []})
        self.assertEqual(dict(closed['counts']), {'as_written': 1, 'other_words': 0, 'not_on_page': 1, 'unreadable': 0,
                                                  'not_read': 0})
        opened = quotecheck.card(round_, content=True)
        self.assertEqual([(item['line'], item['status'], item['held'], item['answers']) for item in opened['readings']],
                         [('L1', 'needs_review', True, ['not_on_page']), ('L2', 'ready', False, ['as_written'])])
        self.assertNotIn('Made-up', json.dumps(opened))  # never a quote's words
        self.assertEqual(operator.round_view(round_)['quote_check'], closed)
        self.assertIsNone(quotecheck.card(Round(codes=[r.row('45385', 'ready')]), content=True))
        run = models.ProviderRun.objects.create(
            encounter=enc, revision=enc.current_revision, provider='anthropic', adapter_version='x',
            request_sha256='a' * 64, request_body={}, contexts=[], state=models.ProviderRun.UNKNOWN,
            purpose=fq.PURPOSE, endpoint='https://example.invalid', requested_model='claude-fable-5-2',
            scope={'round': str(round_.pk)})
        self.assertEqual([item.pk for item in quotecheck.runs_of(enc)], [run.pk])
        view = operator.run_view(run)
        self.assertEqual((view['role'], view['can_reconcile']), ('Quote check (page images)', True))
