"""Release 4.7, the owner's rule of 2026-12-19 (the lead's D1148): "ok i jsut dont want customer or ppl knmwo whatagent
we are use". A quote CPT Studio has verified to be the document's own text, verbatim, is shown as the document has it -
on the page and in the API, in the record bundle and in the physician PDF (said()'s second pass included) - and
everything else stays through the vendor-name filter exactly as before: reasons, questions, notes, the second check's
words, any text a model or CPT Studio writes, and any quote not verified.

Verified (studio.customer.verbatim): a line's citations - the passages the API located in the file, shown exactly since
release 1 - or a quote of the coding review's own that lies, character for character and as whole words, inside a passage
the API cited from the document in the same round, on its page (a text document's passages have no page). Never a quote
matched only after folding case or white space, a piece of a word, a passage of another page, nor a second reading of a
page image (a model's reading, never a match with the file). So an AI-invented quote naming a vendor is still hidden,
and the doctor's "organ of Corti", "Dr. Claude Martin", "AstraZeneca" and "GEMINI trial" are shown as written wherever
the API cited them. Display only: the quote check chooses the same lines and every request is built from the stored
quotes, as before. Synthetic rounds only, written in the shape studio.jobs stores; characters built with chr() so no
invisible character sits in this file."""
import hashlib
import json
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase, TestCase, override_settings

from studio import customer, models, pagecheck, physician_report, quotecheck, record_bundle
from studio import physician_pdf as pdf
from studio.fable import quotecheck as fq
from tests.support import rounds as r
from tests.test_pagecheck_report import doubled, flat

Round = models.CodingRound
SHA = 'd' * 64
ZWSP, WORD_JOINER, COMBINING_ACUTE, OBJECT = chr(0x200B), chr(0x2060), chr(0x0301), chr(0xFFFC)
# the owner's four: the doctor's own words, each a sentence of the synthetic note, and what the filter makes of them
FOUR = {'The organ of Corti was examined.': 'The organ of the system was examined.',
        'Dr. Claude Martin saw the patient.': 'Dr. The system Martin saw the patient.',
        'Received the AstraZeneca vaccine.': 'Received the systemZeneca vaccine.',
        'GEMINI trial follow-up.': 'The system trial follow-up.'}
NOTE = ' '.join(['Synthetic note.', *FOUR, 'Plan as above.'])  # the passage the API cited on page 2


def page(n, **facts):
    base = {'n': n, 'read': True, 'chars': 1500, 'hidden': 0, 'cover': 0.0, 'dpi': None, 'paints': 0,
            'turn': [1500, 0, 0, 0], 'rotate': 0, 'wide': False, 'widgets': 0}
    return {**base, **facts}


# page 1 typed; page 2 a scan or photo carrying a little typed text (a caption, a stamp: under PICTURE_CHARS), which
# the API can cite; page 3 a scan with no text at all, which it cannot
FACTS = pagecheck.record({'ok': True, 'pages': 3, 'fields': 0, 'xfa': False, 'late': False,
                          'page': [page(1), page(2, chars=120, cover=1.0, dpi=300.0, turn=[120, 0, 0, 0]),
                                   page(3, chars=0, cover=1.0, dpi=300.0, turn=[0, 0, 0, 0])]}, SHA)


def cited(text=NOTE, page_=2, line='_document'):
    return {line: [{'text': text, 'page': page_, 'source': 'reader'}]}


def row(code, status, items, reading=None, **kwargs):
    made = r.row(code, status, evidence=[{'quote': text, 'page': number} for text, number in items], **kwargs)
    return {**made, quotecheck.KEY: reading} if reading is not None else made


def read(*answers, why='', held=False):
    return {'v': 1, 'quotes': list(answers), 'why': why, 'held': held}


def shown_quotes(made, citations):
    return [item['text'] for item in customer.quotes(made, customer.citations_index(citations))]


class VerbatimTests(SimpleTestCase):
    def test_the_doctors_own_words_are_shown_as_the_document_has_them(self):
        for quote, filtered in FOUR.items():
            with self.subTest(quote=quote):
                self.assertEqual(customer.shown(quote), filtered)  # the filter itself is unchanged
                made = row('45385', 'ready', [(quote, 2)], line='L1')
                self.assertEqual(shown_quotes(made, cited()), [quote])
                self.assertEqual(shown_quotes(made, {}), [filtered])  # no passage holds it: filtered, as before

    def test_a_quote_not_in_the_document_word_for_word_is_still_replaced(self):
        claude = 'Dr. Claude Martin saw the patient.'
        cases = {
            'invented by a model': ('Reviewed by Claude.', cited(), 2, 'Reviewed by the system.'),
            'a model and its version': ('Gemini 2.5 confirmed the code.', cited(), 2, 'The system confirmed the code.'),
            'another case': ('Dr. CLAUDE Martin saw the patient.', cited(), 2, 'Dr. The system Martin saw the patient.'),
            'other white space': ('Dr. Claude  Martin saw the patient.', cited(), 2,
                                  'Dr. The system  Martin saw the patient.'),
            'a piece of a word': ('Dr. Claude', cited('Dr. Claudette Martin saw the patient.'), 2, 'Dr. The system'),
            'before an invisible joiner': ('Astra', cited(f'Received the Astra{WORD_JOINER}Zeneca vaccine.'), 2,
                                           'The system'),
            'after an invisible joiner': ('Gemini', cited(f'Twin{WORD_JOINER}Gemini study.'), 2, 'The system'),
            'before an object replacement character': ('Astra', cited(f'Received the Astra{OBJECT}Zeneca vaccine.'), 2,
                                                       'The system'),
            'before a combining mark': ('Dr. Claude', cited(f'Dr. Claude{COMBINING_ACUTE} Martin saw the patient.'), 2,
                                        'Dr. The system'),
            'another page': (claude, cited(page_=1), 2, 'Dr. The system Martin saw the patient.'),
            'a quote naming no page': (claude, cited(), None, 'Dr. The system Martin saw the patient.'),
            'a passage of another document': (claude, {}, 2, 'Dr. The system Martin saw the patient.'),
        }
        for name, (quote, citations, number, expected) in cases.items():
            with self.subTest(name):
                made = row('45385', 'ready', [(quote, number)], line='L1')
                self.assertEqual(shown_quotes(made, citations), [expected])
                self.assertFalse(customer.verbatim(quote, number, customer.citations_index(citations)))

    def test_every_passage_of_the_round_counts_and_a_text_documents_has_no_page(self):
        quote = 'GEMINI trial follow-up.'
        for name, citations, number in (('another line', cited(line='L2'), 2), ('the checker', cited(line='M1'), 2),
                                        ('a diagnosis line', cited(line='D1'), 2), ('the document', cited(), 2),
                                        ('a text document, page 1', cited(page_=None), 1),
                                        ('a text document, no page', cited(page_=None), None)):
            with self.subTest(name):
                made = row('45385', 'ready', [(quote, number)], line='L1')
                self.assertEqual(shown_quotes(made, citations), [quote])
        # a passage holding the quote first as a piece of a word, then whole; and a quote that is the whole passage
        for name, quote, passage in (('a later whole occurrence', 'Dr. Claude',
                                      'Dr. Claudette Martin and Dr. Claude Martin saw the patient.'),
                                     ('the whole passage', 'GEMINI trial follow-up.', 'GEMINI trial follow-up.')):
            with self.subTest(name):
                made = row('45385', 'ready', [(quote, 2)], line='L1')
                self.assertEqual(shown_quotes(made, cited(passage)), [quote])

    def test_a_cited_line_is_shown_exactly_as_before(self):
        made = row('45385', 'ready', [('Reviewed by Claude.', 2)], line='L1')
        self.assertEqual(shown_quotes(made, cited(line='L1')), [NOTE])

    def test_a_verbatim_quote_keeps_its_reading_and_a_rewritten_one_still_loses_it(self):
        self.assertIn(pagecheck.PICTURE, pagecheck.readable(FACTS)['page'][2]['kinds'])  # a page read again
        index = customer.citations_index(cited())
        verbatim = row('45385', 'ready', [('The organ of Corti was examined.', 2)], read('as_written'), line='L1')
        invented = row('45380', 'ready', [('Reviewed by Claude.', 2)], read('as_written'), line='L2')
        mixed = row('45378', 'ready', [('Dr. Claude Martin saw the patient.', 2), ('Claude Opus agreed.', 2)],
                    read('as_written', 'as_written'), line='L3')
        self.assertEqual(customer.quote_reads(verbatim, index), ['as_written'])
        self.assertEqual(customer.page_note(verbatim, index, FACTS)['reads'], ['as_written'])
        self.assertIsNone(customer.quote_reads(invented, index))  # R47B-CLIN-1, on what is still rewritten
        self.assertIsNone(customer.quote_reads(mixed, index))  # the whole line, as before
        self.assertEqual(customer.quotes(mixed, index), [{'text': 'Dr. Claude Martin saw the patient.', 'page': 2},
                                                         {'text': 'The system agreed.', 'page': 2}])
        # with no passage holding it, the same quote is rewritten and the line shows no reading, as before
        self.assertIsNone(customer.quote_reads(verbatim, customer.citations_index({})))

    def test_a_second_reading_of_the_image_verifies_nothing(self):
        # page 3 has no text: the API cites nothing of it, so a quote from it is the coding review's own words, whatever
        # the second reading of the image found - filtered, and (R47B-CLIN-1) shown with no reading
        made = row('45385', 'ready', [('Dr. Claude Martin saw the patient.', 3)], read('as_written'), line='L1')
        index = customer.citations_index(cited())
        self.assertEqual(shown_quotes(made, cited()), ['Dr. The system Martin saw the patient.'])
        self.assertIsNone(customer.quote_reads(made, index))

    def test_no_request_changes_the_check_chooses_the_same_lines_and_sends_the_stored_words(self):
        # display only: the quote check chooses its lines by the pages of the quotes as shown (pagecheck.reads_again)
        # and sends the stored quotes (quotecheck._quotes) - so a quote now shown as written changes neither
        rows = [row('45385', 'ready', [(quote, number)], read('as_written'), line='L1')
                for quote in FOUR for number in (1, 2, 3)]
        for made in rows:
            with self.subTest(quote=made['evidence'][0]['quote'], page=made['evidence'][0]['page']):
                verbatim_index, other_index = customer.citations_index(cited()), customer.citations_index({})
                self.assertEqual(quotecheck.in_check(made, verbatim_index, FACTS),
                                 quotecheck.in_check(made, other_index, FACTS))
                sent = fq.items([(text, number) for _at, text, number in quotecheck._quotes(made)])
                self.assertEqual(sent[0][0]['quotation'], made['evidence'][0]['quote'])


class ReportMarkTests(SimpleTestCase):
    def mark(self, rows, citations):
        return customer.quote_mark(SimpleNamespace(page_facts=None, codes=rows, diagnoses=None, citations=citations,
                                                   state=Round.DONE, context={}))

    def test_the_mark_moves_only_for_a_verbatim_quote_the_filter_would_rewrite(self):
        # every other round's mark is release 4.6's, byte for byte: a digest of the words a PDF prints of such quotes
        words = json.dumps(list(physician_report.quote_words()), ensure_ascii=False, separators=(',', ':'))
        release_46 = 'quotes-' + hashlib.sha256(words.encode('utf-8')).hexdigest()[:32]
        plain = [row('45385', 'ready', [('Synthetic note.', 2)], line='L1')]
        named = [row('45385', 'ready', [('GEMINI trial follow-up.', 2)], line='L1')]
        self.assertEqual(self.mark(named, {}), release_46)  # filtered: printed as before
        self.assertEqual(self.mark(plain, cited()), release_46)  # verbatim, but nothing the filter would rewrite
        self.assertEqual(self.mark(plain, {}), release_46)
        self.assertNotEqual(self.mark(named, cited()), release_46)  # printed as written now: made again once
        self.assertIsNone(self.mark(named, cited(line='L1')))  # a cited line: no uncited quote, no mark
        # a model id, and a name split by an invisible character (said()'s second pass) move it too
        for quote in ('Protocol gpt-4 noted.', f'Dr. Cl{ZWSP}aude Martin saw the patient.'):
            with self.subTest(quote=quote):
                made = [row('45385', 'ready', [(quote, 2)], line='L1')]
                self.assertEqual(self.mark(made, {}), release_46)
                self.assertNotEqual(self.mark(made, cited(f'Synthetic note. {quote}')), release_46)


class SurfaceCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)

    def written(self, codes, *, citations=None, diagnoses=None, questions=(), problems=(), facts=FACTS):
        enc = self.encounter(pdf=True)
        round_ = r.write_round(enc, codes=codes, citations=citations, diagnoses=diagnoses, questions=questions,
                               problems=problems,
                               diagnosis_reference={'service_date_used': None, 'lookups': [], 'cpt_lines': {}}
                               if diagnoses is not None else None)
        fields = {'page_facts': facts}
        if diagnoses is not None:
            fields['context'] = {**round_.context, 'icd10': 'on'}
        Round.objects.filter(pk=round_.pk).update(**fields)
        return enc

    def detail(self, enc) -> dict:
        answer = self.client.get(f'/api/encounters/{enc.pk}')
        self.assertEqual(answer.status_code, 200)
        return answer.json()


@override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))
class SurfaceTests(SurfaceCase):
    def test_the_api_the_bundle_and_the_pdf_show_the_documents_words_and_filter_the_rest(self):
        claude = 'Dr. Claude Martin saw the patient.'
        codes = [row('45385', 'needs_review', [(claude, 2)], line='L1', reason='Dr. Claude Martin documented the snare.',
                     question='Did Dr. Claude Martin retrieve the polyp?', check_reason='Claude Opus 4.5 agrees.'),
                 row('45380', 'needs_review', [('Reviewed by Claude.', 2)], line='L2')]
        enc = self.written(codes, citations=cited(), problems=['Dr. Claude Martin signed the note.'],
                           questions=[{'id': 'q1', 'text': 'Was the GEMINI trial consent signed?', 'codes': [],
                                       'lines': ['L1'], 'source': 'reader'}])
        payload = self.detail(enc)
        lines = {code['line']: code for code in payload['codes']}
        self.assertEqual(lines['L1']['quotes'], [{'text': claude, 'page': 2}])
        self.assertEqual(lines['L2']['quotes'], [{'text': 'Reviewed by the system.', 'page': 2}])  # invented
        self.assertEqual(lines['L1']['reason'], 'Dr. The system Martin documented the snare.')
        self.assertEqual(lines['L1']['question'], 'Did Dr. The system Martin retrieve the polyp?')
        self.assertEqual(lines['L1']['second_check']['reason'], 'The system agrees.')
        self.assertEqual(payload['notes'][0], 'Dr. The system Martin signed the note.')
        self.assertEqual(payload['questions'][0]['text'], 'Was the system trial consent signed?')
        record = record_bundle.record_json(enc, models.Membership.objects.get(user=self.reviewer, workspace=self.ws))
        self.assertEqual(record['rounds'][0]['codes'][0]['quotes'], [{'text': claude, 'page': 2}])
        self.assertEqual(record['rounds'][0]['codes'][1]['quotes'], [{'text': 'Reviewed by the system.', 'page': 2}])
        text = self.report_text(enc, 'draft')
        self.assertIn(f'“{claude}”', text)
        self.assertIn('“Reviewed by the system.”', text)
        self.assertIn('Reason: Dr. The system Martin documented the snare.', text)
        self.assertIn('Second check: agrees. The system agrees.', text)
        self.assertIn('Question: Did Dr. The system Martin retrieve the polyp?', text)
        self.assertIn('Question: Was the system trial consent signed?', text)
        self.assertIn('Dr. The system Martin signed the note.', text)
        self.assertNotIn('Reviewed by Claude', text)
        self.assertNotIn('Opus', text)
        self.assertEqual(text.count('Claude'), 1)  # the document's own words, once

    def test_a_diagnosis_quote_reads_as_a_codes_does(self):
        diagnoses = [r.diagnosis_row('D1', 'Z00.6', 'needs_review', evidence=[{'quote': 'GEMINI trial follow-up.',
                                                                               'page': 2}])]
        payload = self.detail(self.written([r.row('45385', 'ready')], citations=cited(), diagnoses=diagnoses))
        self.assertEqual(payload['diagnoses'][0]['quotes'], [{'text': 'GEMINI trial follow-up.', 'page': 2}])

    def test_the_pdf_and_the_api_agree_word_for_word(self):
        quotes = [*FOUR, 'Reviewed by Claude.', f'Dr. Cl{ZWSP}aude Martin saw the patient.']
        codes = [row('45385', 'needs_review', [(quote, 2)], line=f'L{n}') for n, quote in enumerate(quotes, start=1)]
        citations = cited(' '.join([NOTE, f'Dr. Cl{ZWSP}aude Martin saw the patient.']))
        enc = self.written(codes, citations=citations)
        shown = [code['quotes'][0]['text'] for code in self.detail(enc)['codes']]
        self.assertEqual(shown, [*FOUR, 'Reviewed by the system.', f'Dr. Cl{ZWSP}aude Martin saw the patient.'])
        text = self.report_text(enc, 'draft')
        for words in shown:  # what the page shows, as the printing draws it (pdf.clean_text: the invisible one goes)
            with self.subTest(words=words):
                self.assertIn(f'“{pdf.clean_text(words)}”', text)
        self.assertNotIn('The system Martin', text)


class PrintedReadingTests(TestCase):
    def test_an_invisible_character_inside_a_verbatim_name_is_printed_as_the_document_has_it_with_its_reading(self):
        # the said() second-pass case: an invisible character splits the name, which shown() reads as it is drawn
        # since release 4.7's repair (DQLE-2), and the printing deletes it (pdf.clean_text). A quote that is the
        # document's own text is shown as stored and printed as a citation is - as cleaned, never through said() - with
        # its reading; one that is not is rewritten on the page and in print, with no reading beside it (R47B-CLIN-1)
        split = f'Dr. Cl{ZWSP}aude Martin saw the patient.'
        rows = [row('45385', 'ready', [(split, 2)], read('as_written'), line='L1'),
                row('45380', 'ready', [('Made-up words.', 3)], read('as_written'), line='L2')]
        index = customer.citations_index(cited(f'Synthetic note. {split}'))
        self.assertEqual(customer.quotes(rows[0], index), [{'text': split, 'page': 2}])
        self.assertEqual(customer.quote_reads(rows[0], index), ['as_written'])
        _snap, made = doubled(FACTS, rows=rows, citations=cited(f'Synthetic note. {split}'))
        text = flat(made)
        self.assertIn('“Dr. Claude Martin saw the patient.”', text)
        self.assertIn('Page 2 · second reading of the page image: on the page', text)
        self.assertNotIn('The system Martin', text)
        _snap, made = doubled(FACTS, rows=rows, citations={})  # no passage holds it
        text = flat(made)
        self.assertIn('“Dr. The system Martin saw the patient.”', text)
        self.assertNotIn('Page 2 · second reading', text)
        self.assertIn('Page 3 · second reading of the page image: on the page', text)

    def test_said_never_reads_a_verbatim_quote_and_reads_every_other_one(self):
        # the quotes as a line's own snapshot carries them, with the page's decision for each (customer.quote_verbatim:
        # release 4.7's repair, R47DQ-CLIN-3) - the PDF prints by it and never decides again
        made = row('45385', 'ready', [('GEMINI trial follow-up.', 2), ('Reviewed by Claude.', 2)], line='L1')
        index = customer.citations_index(cited())
        item = {'quotes': customer.quotes(made, index), 'line': 'L1'}
        written = customer.quote_verbatim(made, index)
        self.assertEqual(written, [True, False])
        with mock.patch.object(physician_report, 'said', wraps=physician_report.said) as said, \
                mock.patch.object(customer, 'verbatim', side_effect=AssertionError('the PDF decided again')):
            printed = physician_report._evidence(item, False, False, written=written)
        self.assertEqual([entry.quote for entry in printed], ['GEMINI trial follow-up.', 'Reviewed by the system.'])
        self.assertEqual([call.args[0] for call in said.call_args_list], ['Reviewed by the system.'])
        self.assertTrue(all(entry.locator.startswith(physician_report.REVIEW_QUOTE) for entry in printed))  # labels kept


@override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))
class StoredReportTests(SurfaceCase):
    def test_a_pdf_printed_through_the_filter_before_the_rule_is_made_again_once(self):
        codes = [row('45385', 'ready', [('The organ of Corti was examined.', 2)], line='L1')]
        enc = self.written(codes, citations=cited(), facts=None)
        with mock.patch.object(customer, 'verbatim', return_value=False):  # the code before the rule
            made = self.client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
                {'kind': 'draft', 'fmt': 'pdf', 'round': 1}), content_type='application/json')
            self.assertEqual(made.status_code, 201, made.content)
            self.assertEqual([report['current'] for report in self.detail(enc)['reports']], [True])
        self.assertEqual([report['current'] for report in self.detail(enc)['reports']], [False])
        plain = self.written([row('45385', 'ready', [('Synthetic note.', 2)], line='L1')], citations=cited(),
                             facts=None)
        with mock.patch.object(customer, 'verbatim', return_value=False):
            made = self.client.post(f'/api/encounters/{plain.pk}/reports', data=json.dumps(
                {'kind': 'draft', 'fmt': 'pdf', 'round': 1}), content_type='application/json')
            self.assertEqual(made.status_code, 201, made.content)
        self.assertEqual([report['current'] for report in self.detail(plain)['reports']], [True])  # unchanged: current
