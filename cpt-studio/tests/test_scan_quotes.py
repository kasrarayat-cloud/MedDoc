"""Release 5.1, the server's half of quotes and marks on scanned pages (the lead's rules of 2026-12-22):

- R51-1: a citation on a page the round's page check calls a picture or drawn text, with no typed words outside its edge
  bands, is no line's quote (studio.customer.citations_index, the one place). The defect's own shape runs the shipped
  path: a scan of three pages whose one line of text is a fax header, the only words the API can cite - so every code
  showed that line as its quote, and no page was read again. It stays words the file holds: a quote of them is the
  document's own text, as before. A typed page over a letterhead picture, and a photo page's typed captions, keep theirs.
- R51-2: the second reading says where it found each quote. The place is stored beside the quote's evidence and served
  beside the quote's answer (page_note's 'places'), where the viewer reads it.
- R51-3: a place decides nothing - no answer, hold, status, word, report or mark - and a malformed one is no place.
- R51-7: a ready line left with no quote to show at all waits for a person, and its note says so.
- Everything else is as before: every other round's surfaces, requests, stored rows and stored reports are held against
  the merge base's own code (tests/support/main_0ed1c68c.py), byte for byte.

Made-up documents only (tests/support/pdf_corpus.py); no real AI call."""
import ast
import copy
import json
import random
import time
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.db import DatabaseError
from django.test import SimpleTestCase, override_settings

from studio import customer, exports, jobs, models, pagecheck, physician_report, quotecheck, record_bundle, state
from studio.fable import client as fable_client
from studio.fable import document as fable_document
from studio.fable import quotecheck as fq
from studio.fable import result as fable_result
from studio.fable import specialty as fable_specialty
from tests.support import coding as f
from tests.support import main_0ed1c68c as main
from tests.support import operator as ops
from tests.support import pdf_corpus as corpus
from tests.support import rounds as r
from tests.test_frontend import PLAIN_STATIC
from tests.test_live_category_parity import NOW, surfaces
from tests.test_operator_console import open_content
from tests.test_quote_check import (DRAWN, FIELDS, MAYBE, OCR, Q1, Q2, Q3, SCAN, Round, Run, QuoteCheckCase, agree, line,
                                    page, quote)
from tests.test_quote_check_requests import NO_PLACES

ON = override_settings(QUOTE_CHECK='on')
# the one line of text the scan holds: a made-up fax header, as long as the live document's (about 105 characters)
FAX = 'Fax 12/01/2026 14:32 from Made-up Surgical Center 555-0100 to Example Billing Office 555-0199 - page 1 of 3'
TYPED_WORDS = 'Typed words the API cited.'
BOX, LOWER = [62, 101, 938, 124], [62, 300, 700, 340]


def checked(*pages, **fields):
    """The stored record of a page check of ``pages`` (in order, each a page() of facts)."""
    return pagecheck.record({'ok': True, 'pages': len(pages), 'fields': 0, 'xfa': False, 'late': False,
                             'page': [{**facts, 'n': number} for number, facts in enumerate(pages, start=1)],
                             **fields}, 'e' * 64)


def cite(text, number, source='reader'):
    return {'text': text, 'page': number, 'source': source}


def answer(result, cites, *, checker=False):
    """The reader's answer - or, ``checker``, the second check's - whose section of each line cites ``cites``:
    {line: [(the file's words, their page, or None for a text document's)]}."""
    blocks = [f.text_block('I read the whole note.\n')]
    for number, item in enumerate(result['reviews' if checker else 'codes'], start=1):
        cited = [f.char_cite(text) if at is None else f.page_cite(text, at) for text, at in cites.get(f'L{number}', ())]
        blocks += [f.text_block(f"\n{'REVIEW' if checker else 'LINE'} L{number} {item['code']}\n"),
                   f.text_block('The page shows it.', cited)]
    return f.message(blocks + [f.text_block(f.fenced(result))])


def pdf_text(data: bytes) -> str:
    return r.pdf_words(data)


def now_and_before() -> dict:
    """The four modules a surface is rendered by - customer, exports, physician_report, record_bundle -: today's, and the
    merge base's."""
    names = ('customer', 'exports', 'physician_report', 'record_bundle')
    return {'now': (customer, exports, physician_report, record_bundle),
            'before': tuple(main.module(name) for name in names)}


class ScanCase(QuoteCheckCase):
    def coded(self, lines, cites, check=None, *, step=quotecheck, data=None, **upload):
        """(the round, its fake coder): a document (``data``, a PDF unless ``upload`` says otherwise; the case's drawn
        one with neither) coded with ``lines``, each cited by both reads as ``cites`` says, through the shipped path;
        ``check``: the quote check's answer; ``step``: the module whose step runs - the merge base's, for what release
        4.9 did."""
        self.document(data)
        if upload:
            self.rev = f.upload(self.enc, self.user, data=data, **upload)
        fake = f.FakeCoder(reader=f.succeeded(answer(f.reader_result(lines), cites)),
                           checker=f.succeeded(answer(agree(lines), cites, checker=True)), quote_check=check)
        with mock.patch('studio.quotecheck', step):
            return self.code(fake), fake

    def written(self, rows, *, facts, citations, diagnoses=None):
        """A done round written as studio.jobs stores one, its first line that can be approved approved (so an approved
        report has a line)."""
        self.document()
        round_ = r.write_round(self.enc, codes=rows, citations=citations, diagnoses=diagnoses, diagnosis_reference=(
            {'service_date_used': None, 'lookups': [], 'cpt_lines': {}} if diagnoses is not None else None))
        fields = {'page_facts': facts}
        if diagnoses is not None:
            fields['context'] = {**round_.context, 'icd10': 'on'}
        Round.objects.filter(pk=round_.pk).update(**fields)
        round_.refresh_from_db()
        self.approve(round_)
        return round_

    def approve(self, round_):
        first = next(row for row in customer.line_rows(round_) if row['status'] in quotecheck.DECIDABLE)
        models.CodeDecision.objects.create(encounter=self.enc, round=round_, line=first['line'], code=first['code'],
                                           action=models.CodeDecision.APPROVE, reviewer=self.user,
                                           reviewer_kind=self.user.actor_kind)

    def shown(self, modules, round_) -> dict:
        """Everything ``modules`` (now_and_before's) give a customer of ``round_``, each as bytes: the API's payload, both
        PDFs, the Excel file, record.json and the bundle; and the state a PDF and an Excel file made now would carry."""
        self.enc.refresh_from_db()
        member = models.Membership.objects.get(user=self.user, workspace=self.ws)
        out = surfaces(modules, self.enc, round_, member, self.user)
        out['api'] = json.dumps(out['api'], default=str).encode()
        for fmt in (exports.PDF, exports.XLSX):
            out[f'the state of a {fmt}'] = json.dumps(modules[0].report_state(self.enc.pk, round_, fmt)).encode()
        return out

    def notes(self, round_) -> dict:
        """{line: (its quotes, its page note)} as the API serves them."""
        self.enc.refresh_from_db()
        payload = customer.encounter_json(self.enc, models.Membership.objects.get(user=self.user, workspace=self.ws),
                                          now=NOW, user=self.user)
        return {row['line']: (row['quotes'], row['page_note']) for row in payload['codes']}


# --- R51-1 -------------------------------------------------------------------------------------------------------------

# one page of every kind the page check tells: (its name, its facts, whether a citation on it is left out)
PAGES = (('typed', page(1), False), ('a scan', page(1, **SCAN), True), ('perhaps a scan', page(1, **MAYBE), False),
         ('drawn words', page(1, **DRAWN), True), ('a scan with a text layer', page(1, **OCR), False),
         ('fill-in boxes', page(1, **FIELDS), False),
         ('a scan with fill-in boxes', page(1, **{**SCAN, 'widgets': 2}), True), ('not read', {'read': False}, False))
FACTS = checked(*(facts for _name, facts, _out in PAGES))


class CitationRuleTests(SimpleTestCase):
    def test_a_citation_on_a_page_with_no_machine_readable_text_is_no_lines_and_no_other_moves(self):
        for number, (name, _facts, left_out) in enumerate(PAGES, start=1):
            with self.subTest(page=name):
                index = customer.citations_index({'L1': [cite(FAX, number)]}, FACTS)
                self.assertEqual(index, {'_document' if left_out else 'L1': [(FAX, number)]})  # filed as the document's
                self.assertEqual(customer.cited({'line': 'L1'}, index), not left_out)
                self.assertEqual(number in pagecheck.bare_pages(FACTS), left_out)
        # reads_again reads every page with no text the check tells, sure and perhaps (an uncited line's: release 4.7's)
        self.assertEqual(pagecheck.no_text_pages(FACTS), {n for n in range(1, 9) if pagecheck.reads_again(
            FACTS, [{'text': 'A quote.', 'page': n}], False)})
        self.assertEqual(pagecheck.no_text_pages(FACTS) - pagecheck.bare_pages(FACTS), {3})  # perhaps a scan

    def test_a_page_keeps_its_citations_from_the_first_typed_words_of_its_body(self):
        # the page check's own line between a scrap and typed words (pagecheck.bare: DRAWN_CHARS), hidden text counted
        for facts, left_out in (({'body': 0}, True), ({'body': 19}, True), ({'body': 20}, False),
                                ({'body': 10, 'hidden': 9}, True), ({'body': 10, 'hidden': 10}, False),
                                ({'body': 199}, False)):
            with self.subTest(**facts):
                stored = checked(page(1, **{**SCAN, 'chars': 400, **facts}))
                self.assertEqual(pagecheck.no_text_pages(stored), {1})  # a picture page, each of them
                self.assertEqual(pagecheck.bare_pages(stored), {1} if left_out else set())

    def test_nothing_is_left_out_with_no_check_that_ran_or_no_page_of_the_file(self):
        numbers = (*range(1, 9), None, 0, 99, '2', True, 2.0)
        citations = {'L1': [cite(FAX, number) for number in numbers], '_document': [cite(FAX, 2)], 'L2': 'no list',
                     'L3': [cite(' ', 1), 'no citation', {'page': 1}]}
        whole = main.module('customer').citations_index(citations)  # the merge base's: every citation
        self.assertEqual(len(whole['L1']), len(numbers))
        for name, stored in (('no check', None), ('not run', pagecheck.record({'ok': False, 'error': 'time', 'pages': 8},
                                                                              'e' * 64)),
                             ('another version', {**FACTS, 'version': 'cptstudio-page-check@2'}), ('unreadable', 'x')):
            with self.subTest(check=name):
                self.assertEqual(customer.citations_index(citations, stored), whole)
        self.assertEqual(customer.citations_index(citations), whole)  # a caller that tells no check
        index = customer.citations_index(citations, FACTS)
        self.assertEqual([str(number) for _text, number in index['L1']],
                         ['1', '3', '5', '6', '8', 'None', '0', '99', '2', 'True', '2.0'])
        self.assertEqual([number for _text, number in index['_document']], [2, 4, 7, 2])  # L1's three, and its own
        self.assertEqual(set(index), {'L1', '_document'})

    def test_the_stored_citations_never_change(self):
        citations = {'L1': [cite(FAX, 2)], 'L2': [cite(TYPED_WORDS, 1), cite(FAX, 2, 'checker')]}
        kept = copy.deepcopy(citations)
        round_ = SimpleNamespace(citations=citations, page_facts=FACTS)
        self.assertEqual(customer.citation_index(round_),  # by the round's own page check
                         {'_document': [(FAX, 2), (FAX, 2)], 'L2': [(TYPED_WORDS, 1)]})
        self.assertEqual(citations, kept)
        self.assertEqual(customer.citation_index(SimpleNamespace(citations=citations)),
                         {'L1': [(FAX, 2)], 'L2': [(TYPED_WORDS, 1), (FAX, 2)]})  # a record with none

    def test_every_reader_of_a_rounds_citations_reads_them_through_the_index(self):
        # R51-1 has one place: who loads a round's stored citations, and what citations_index is told, in all of studio/.
        # Another reader, or a call that tells no page check, fails here
        loads, calls = {}, {}
        for path in sorted((Path(settings.BASE_DIR) / 'studio').rglob('*.py')):
            name = path.relative_to(Path(settings.BASE_DIR) / 'studio').as_posix()
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                if isinstance(node, ast.Attribute) and node.attr == 'citations':
                    loads.setdefault(name, []).append(ast.unparse(node.value))
                elif isinstance(node, ast.Call) and ast.unparse(node.func).endswith('citations_index'):
                    calls.setdefault(name, []).append(len(node.args))
        self.assertEqual({name: sorted(found) for name, found in loads.items()}, {
            'customer.py': ['round_', 'round_'],  # citation_index, and quote_mark's count of those left out
            'operator.py': ['round_'],  # the console's record of the round, as stored
            'jobs.py': ['fable_result'],  # the function that makes them
            'fable/client.py': ['facts']})  # a document block's own setting
        self.assertEqual({name: sorted(found) for name, found in calls.items()},
                         {'customer.py': [1, 2], 'quotecheck.py': [1, 2]})  # quote_mark's, citation_index; the step's


@ON
class FaxLineTests(ScanCase):
    """The defect's own shape through the shipped path: what release 4.9 did, and what is done now."""
    LINES = [line('45385', 'ready', quote(Q1, 1)), line('45380', 'ready', quote(Q2, 2), quote(Q3, 3)),
             line('45378', 'needs_answer', quote(Q3, 3), question='Was the cecum reached?')]
    CITES = {'L1': [(FAX, 1)], 'L2': [(FAX, 2), (FAX, 3)], 'L3': [(FAX, 3)]}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.scan = corpus.scan(header=FAX, pages=3)

    def looked_twice(self, cites, **kept):
        """(the round after its first pass, the round done, its fake coder): two of the fax's three pages looked at and the
        round queued again, its record given ``kept`` too, then a pass whose own look the database refuses to store."""
        whole = pagecheck.facts(self.scan)
        part = {**whole, 'page': whole['page'][:2], 'late': True}
        real, refused = jobs._update_round, []

        def once(round_, **fields):
            if 'page_facts' in fields and not refused:
                refused.append(1)
                raise DatabaseError('a refused row, quoting QUOKKA')
            return real(round_, **fields)

        lines = [line('45385', 'ready', quote(Q1, 1)), line('45380', 'ready', quote(Q2, 2))]
        fake = f.FakeCoder(reader=f.succeeded(answer(f.reader_result(lines), cites)),
                           checker=f.succeeded(answer(agree(lines), cites, checker=True)),
                           quote_check=f.quote_check_answering('as_written'))
        self.document(self.scan)
        with mock.patch.object(jobs, 'REQUEUE_SECONDS', 0):
            with mock.patch.object(pagecheck, 'facts', return_value=part), \
                    mock.patch.object(jobs, '_take_slot', side_effect=jobs.Requeue('every provider slot is in use')):
                first = self.code(fake)
            self.assertEqual((first.state, first.page_facts['ok'], first.page_facts['checked']), (Round.QUEUED, True, 2))
            self.assertEqual(Round.objects.filter(pk=first.pk).update(page_facts={**first.page_facts, **kept}), 1)
            with mock.patch.object(pagecheck, 'facts', return_value=whole), mock.patch.object(jobs, '_update_round', once), \
                    self.assertLogs('studio.jobs', level='ERROR') as logs:
                round_ = self.code(fake, start=False)
        self.assertNotIn('QUOKKA', '\n'.join(logs.output))
        self.assertEqual((round_.pk, round_.state, refused), (first.pk, Round.DONE, [1]))
        return first, round_, fake

    def test_a_later_look_that_fails_leaves_the_one_that_ran(self):
        # the second review: a database error in the later pass's look wrote "not checked" over the first pass's record, so
        # nothing was read again and both codes stood ready on the fax line, with no note
        first, round_, fake = self.looked_twice({'L1': [(FAX, 1)], 'L2': [(FAX, 2)]})
        self.assertEqual(round_.page_facts, first.page_facts)
        self.assertEqual(fake.roles(), ['reader', 'checker', 'quote_check'])
        for name, (quotes, note) in self.notes(round_).items():
            with self.subTest(line=name):
                self.assertNotIn(FAX, [item['text'] for item in quotes])
                self.assertEqual(note['reads'], ['as_written'])

    def test_a_later_look_that_fails_leaves_no_look_at_another_file_or_by_another_version(self):
        # the third review: only a look at these very bytes by this version stands. Else nobody looked, and a line with no
        # citation waits
        for kept in ({'pdf_sha256': 'b' * 64}, {'version': 'cptstudio-page-check@2'}):
            with self.subTest(**kept):
                _first, round_, fake = self.looked_twice({}, **kept)
                self.assertEqual([round_.page_facts[key] for key in ('version', 'ok', 'error')],
                                 [pagecheck.VERSION, False, pagecheck.FAILED])
                self.assertEqual(fake.roles(), ['reader', 'checker'])
                self.assertEqual({row['status'] for row in self.rows(round_).values()}, {'needs_review'})

    def test_before_every_code_showed_the_fax_line_and_no_page_was_read_again(self):
        round_, fake = self.coded(self.LINES, self.CITES, step=main.module('quotecheck'), data=self.scan)
        facts = pagecheck.readable(round_.page_facts)
        for number in (1, 2, 3):  # the live document's facts: a picture, no text in its body, one line at its edge
            self.assertEqual(facts['page'][number]['kinds'], ['picture'])
            self.assertEqual(facts['page'][number].get('body', 0), 0)
        self.assertEqual(fake.roles(), ['reader', 'checker'])
        self.assertEqual({row['line']: row['status'] for row in round_.codes},
                         {'L1': 'ready', 'L2': 'ready', 'L3': 'needs_answer'})
        self.approve(round_)
        before = self.shown(now_and_before()['before'], round_)
        served = {row['line']: (row['quotes'], row['page_note']) for row in json.loads(before['api'])['codes']}
        self.assertEqual({name: [item['text'] for item in quotes] for name, (quotes, _note) in served.items()},
                         {'L1': [FAX], 'L2': [FAX, FAX], 'L3': [FAX]})
        self.assertIn('Made-up Surgical Center', pdf_text(before['the draft PDF']))
        # the same stored round, read now: its own quotes, noted as unmatched - no reading was made of it
        for name, (quotes, note) in self.notes(round_).items():
            with self.subTest(line=name):
                self.assertNotIn(FAX, [item['text'] for item in quotes])
                self.assertIsNone(note['reads'])
                self.assertIn('not matched to the file word for word', note['text'])

    def test_now_every_code_shows_its_own_quotes_read_again_with_their_places(self):
        check = f.quote_check_answering(('as_written', BOX), {Q3: ('not_on_page', None)})
        round_, fake = self.coded(self.LINES, self.CITES, check, data=self.scan)
        self.assertEqual((round_.state, fake.roles()), (Round.DONE, ['reader', 'checker', 'quote_check']))
        self.assertEqual({item['text'] for items in round_.citations.values() for item in items}, {FAX})  # as cited
        rows = self.rows(round_)
        self.assertEqual(rows['L1'][quotecheck.KEY], {'v': 1, 'quotes': ['as_written'], 'why': '', 'held': False,
                                                      'places': [BOX]})
        self.assertEqual(rows['L2'][quotecheck.KEY], {'v': 1, 'quotes': ['as_written', 'not_on_page'], 'why': '',
                                                      'held': True, 'places': [BOX, None]})
        self.assertEqual({name: row['status'] for name, row in rows.items()},
                         {'L1': 'ready', 'L2': 'needs_review', 'L3': 'needs_answer'})
        self.assertNotIn(quotecheck.KEY, rows['L3'])  # a line nobody can decide yet is not read (R47-3)
        served = self.notes(round_)
        self.assertEqual({name: quotes for name, (quotes, _note) in served.items()},
                         {'L1': [{'text': Q1, 'page': 1}], 'L2': [{'text': Q2, 'page': 2}, {'text': Q3, 'page': 3}],
                          'L3': [{'text': Q3, 'page': 3}]})
        self.assertEqual((served['L1'][1]['reads'], served['L1'][1]['places']), (['as_written'], [BOX]))
        self.assertEqual((served['L2'][1]['reads'], served['L2'][1]['places']),
                         (['as_written', 'not_on_page'], [BOX, None]))
        # no surface shows the fax line any more; only the stored citations and the operator's record of them hold it
        self.approve(round_)
        for name, data in self.shown(now_and_before()['now'], round_).items():
            with self.subTest(surface=name):
                self.assertNotIn(b'Made-up Surgical Center', data)
                if name.endswith('PDF'):
                    self.assertNotIn('Made-up Surgical Center', pdf_text(data))

    def test_a_line_also_cited_on_a_typed_page_keeps_that_citation_and_stays_cited(self):
        # the known limit (R51-1): L1's typed citation stands alone and nothing of L1 is read again; L2, cited on the
        # scan alone, is
        data = corpus.joined(corpus.typed(), corpus.scan(header=FAX))
        lines = [line('45385', 'ready', quote(Q1, 2)), line('45380', 'ready', quote(Q2, 2))]
        cites = {'L1': [(TYPED_WORDS, 1), (FAX, 2)], 'L2': [(FAX, 2)]}
        round_, fake = self.coded(lines, cites, f.quote_check_answering(('other_words', LOWER)), data=data)
        rows = self.rows(round_)
        self.assertNotIn(quotecheck.KEY, rows['L1'])
        self.assertEqual(rows['L2'][quotecheck.KEY]['places'], [LOWER])
        text = fake.calls[-1][1].stored['messages'][0]['content'][1]['text']
        self.assertIn(Q2, text)
        self.assertNotIn(Q1, text)
        served = self.notes(round_)
        self.assertEqual(served['L1'], ([{'text': TYPED_WORDS, 'page': 1}], None))
        self.assertEqual(served['L2'][0], [{'text': Q2, 'page': 2}])

    def test_a_ready_line_with_no_quote_of_its_own_waits_and_says_why(self):
        # R51-7: the fax line was all it showed, so nothing is left to compare with the document. Nothing is sent for it
        lines = [line('45385', 'ready'), line('45380', 'ready', quote(Q2, 2)), line('45378', 'not_supported')]
        round_, fake = self.coded(lines, {name: [(FAX, 1)] for name in ('L1', 'L2', 'L3')},
                                  f.quote_check_answering(('as_written', BOX)), data=self.scan)
        rows = self.rows(round_)
        self.assertEqual((rows['L1']['status'], rows['L1'][quotecheck.KEY]),
                         ('needs_review', {'v': 1, 'quotes': [], 'why': 'no_quote', 'held': True}))
        self.assertEqual((rows['L2']['status'], rows['L3']['status']), ('ready', 'not_supported'))
        self.assertNotIn(quotecheck.KEY, rows['L3'])
        self.assertEqual(fake.roles(), ['reader', 'checker', 'quote_check'])
        self.assertEqual(self.notes(round_)['L1'], ([], {
            'kinds': [], 'pages': [], 'reads': None,
            'text': 'CPT Studio shows no quote for this code, so it waits for your review: find it in the document before '
                    'approving.'}))
        self.assertIsNone(self.notes(round_)['L3'][1])
        self.assertEqual(sorted((event.data['reason'], event.data['lines'], event.data['held'], event.data['quotes'])
                                for event in self.checked_events()), [('', 1, 0, 1), ('no_quote', 1, 1, 0)])
        self.enc.refresh_from_db()
        self.assertEqual(self.enc.state, state.NEEDS_REVIEW)

    def test_a_line_the_api_cited_nowhere_and_with_no_quote_is_as_before(self):
        # R51-7 is about what the page check's cut leaves: a line with neither, on any document, is not this release's
        for data, cites in ((self.scan, {}), (corpus.typed(), {}), (corpus.typed(), {'L1': [(TYPED_WORDS, 1)]})):
            round_, fake = self.coded([line('45385', 'ready')], cites, data=data)
            self.assertEqual((self.rows(round_)['L1']['status'], fake.roles()), ('ready', ['reader', 'checker']))
            self.assertNotIn(quotecheck.KEY, self.rows(round_)['L1'])

    def test_a_typed_page_over_a_picture_keeps_its_true_citations(self):
        # the refutation's one HIGH finding: the last page of a typed note printed on stationery, and a photo page with
        # typed captions, are picture pages to the page check - and their words are typed, so the API's citations are
        # the document's own. Nothing is left out, sent or held, and nothing any surface shows moves
        words = corpus.LAST_LINES[1]
        captions = ('Photo 1: snare around the polyp.', 'Photo 2: clean base.')
        for name, data, number, cited_words in (
                ('stationery', corpus.joined(corpus.typed(), corpus.stationery()), 2, words),
                ('stationery alone', corpus.stationery(), 1, words),
                ('typed captions', corpus.stationery(captions), 1, captions[0])):
            with self.subTest(document=name):
                lines = [line('45385', 'ready', quote('The polyp was removed with a snare.', number)),
                         line('45380', 'ready')]
                round_, fake = self.coded(lines, {'L1': [(cited_words, number)], 'L2': [(cited_words, number)]}, data=data)
                self.assertIn('picture', pagecheck.readable(round_.page_facts)['page'][number]['kinds'])
                self.assertEqual(fake.roles(), ['reader', 'checker'])
                self.assertEqual({row['status'] for row in round_.codes}, {'ready'})
                served = self.notes(round_)
                self.assertEqual(served, {name_: ([{'text': cited_words, 'page': number}], None) for name_ in ('L1', 'L2')})
                self.approve(round_)
                modules = now_and_before()
                self.assertEqual(self.shown(modules['now'], round_), self.shown(modules['before'], round_))

    def test_a_scan_with_a_line_typed_on_it_keeps_what_it_had(self):
        # a known limit of R51-1: the facts cannot tell an e-signature typed on a scan from a typed page's own words
        signed = 'Electronically signed by Made-up Surgeon, MD 12/01/2026'
        round_, fake = self.coded([line('45385', 'ready', quote(Q1, 1))], {'L1': [(signed, 1)]},
                                  data=corpus.stationery((signed,), top=120))
        self.assertEqual(fake.roles(), ['reader', 'checker'])
        self.assertEqual(self.notes(round_)['L1'], ([{'text': signed, 'page': 1}], None))
        self.assertEqual([item['kind'] for item in round_.page_facts['warnings']], ['picture'])  # the page's warning stands

    def test_a_quote_of_the_fax_line_itself_stays_as_the_document_has_it(self):
        # the owner's rule of 2026-12-19: the document's own words are never rewritten. The line the API cited there is
        # no line's quote now, and still words the file holds: a quote of them, a made-up center's name the vendor-name
        # filter would change, is shown as stored and keeps its reading; the same name quoted from another page is not
        name = 'Claude Bernard Surgical Center'
        header = FAX.replace('Made-up Surgical Center', name)
        data = corpus.scan(header=header, pages=3)
        lines = [line('45385', 'ready', quote(name, 1)), line('45380', 'ready', quote(name, 2))]
        cites = {'L1': [(header, 1)], 'L2': [(header, 1)]}
        round_, _fake = self.coded(lines, cites, f.quote_check_answering(('as_written', BOX)), data=data)
        served = self.notes(round_)
        self.assertEqual(served['L1'][0], [{'text': name, 'page': 1}])
        self.assertEqual((served['L1'][1]['reads'], served['L1'][1]['places']), (['as_written'], [BOX]))
        self.assertEqual(served['L2'][0], [{'text': customer.shown(name), 'page': 2}])
        self.assertNotEqual(customer.shown(name), name)
        self.assertIsNone(served['L2'][1]['reads'])


# --- R51-2 and R51-3 ---------------------------------------------------------------------------------------------------

@ON
class PlaceTests(ScanCase):
    def test_a_place_is_stored_beside_its_evidence_and_served_beside_its_quote(self):
        lines = [line('45385', 'ready', quote('  ', 1), quote(Q1, 1), quote(Q2, 2)), line('45380', 'ready', quote(Q1, 1)),
                 line('45378', 'ready', quote(Q3, 2)), line('43239', 'ready', quote('x' * (fq.QUOTE_CHARS + 1), 1),
                                                            quote(Q1.replace(' ', '  '), 1))]
        check = f.quote_check_answering(('as_written', None), {Q1: ('as_written', BOX), Q2: ('not_on_page', LOWER)})
        round_, _fake = self.coded(lines, {}, check)
        readings = {name: row[quotecheck.KEY] for name, row in self.rows(round_).items()}
        self.assertEqual(readings['L1'], {'v': 1, 'quotes': [None, 'as_written', 'not_on_page'], 'why': '', 'held': True,
                                          'places': [None, BOX, None]})  # a blank quote; one found; one not
        self.assertEqual(readings['L2']['places'], [BOX])  # one passage, one place, on every line that quotes it
        self.assertEqual(readings['L3'], {'v': 1, 'quotes': ['as_written'], 'why': '', 'held': False})  # none: no key
        self.assertEqual((readings['L4']['quotes'], readings['L4']['places']), (['not_read', 'as_written'], [None, BOX]))
        served = self.notes(round_)
        self.assertEqual([(len(quotes), note.get('places')) for quotes, note in served.values()],
                         [(2, [BOX, None]), (1, [BOX]), (1, None), (2, [None, BOX])])
        self.assertNotIn('places', served['L3'][1])
        for quotes, note in served.values():
            self.assertEqual(len(note['reads']), len(quotes))
            self.assertTrue(all(set(item) == {'text', 'page'} for item in quotes))  # nothing is added to a quote

    def test_a_reading_that_was_not_made_has_no_place(self):
        for check in (f.succeeded(f.message([f.text_block('Q1 is on the page.')])),
                      f.succeeded(f.quote_check_message({'Q1': ('as_written', BOX)}, stop='max_tokens'))):
            round_, _fake = self.coded([line('45385', 'ready', quote(Q1, 1))], {}, check)
            reading = self.rows(round_)['L1'][quotecheck.KEY]
            self.assertEqual((reading['quotes'], reading['held'], 'places' in reading), (['not_read'], True, False))


def reading(*answers, places=None, **fields):
    made = {'v': 1, 'quotes': list(answers), 'why': '', 'held': False, **fields}
    return made if places is None else {**made, 'places': places}


def row(items, read=None, status='ready', name='L1', code='45385'):
    """A stored code line quoting ``items`` ((text, page) pairs), with the reading ``read``."""
    made = r.row(code, status, line=name, evidence=[quote(text, number) for text, number in items])
    return {**made, quotecheck.KEY: read} if read is not None else made


SCANNED = checked(page(1), page(1, **SCAN), page(1, **DRAWN))  # page 1 typed, page 2 a scan, page 3 drawn words


class ServedPlaceTests(SimpleTestCase):
    """page_note's 'places' over stored rows: aligned with 'reads', and only where a reading found a quote."""

    def note(self, made, citations=None, facts=SCANNED):
        index = customer.citations_index(citations or {}, facts)
        return customer.page_note(made, index, facts)

    def test_merged_quotes_take_the_first_place_found(self):
        again = [(Q1, 2), (Q1.replace(' ', '\n'), 2), (Q2, 3)]  # the first two are one shown quote
        for answers, places, expected in (
                (('as_written', 'other_words', 'as_written'), [BOX, LOWER, None], [BOX, None]),  # both: the first
                (('as_written', 'other_words', 'as_written'), [None, LOWER, None], [LOWER, None]),
                # one of the two was not found: the passage reads as the worst of them, and has no place beside that
                (('not_on_page', 'other_words', 'as_written'), [BOX, LOWER, BOX], [None, BOX]),
                (('as_written', 'not_on_page', 'as_written'), [BOX, LOWER, BOX], [None, BOX]),
                (('as_written', 'not_read', 'as_written'), [BOX, None, BOX], [None, BOX]),
                (('not_on_page', 'unreadable', 'as_written'), [BOX, LOWER, LOWER], [None, LOWER])):
            with self.subTest(answers=answers, places=places):
                note = self.note(row(again, reading(*answers, places=places)))
                self.assertTrue(all(place is None or read in ('as_written', 'other_words')
                                    for place, read in zip(note['places'], note['reads'])))
                self.assertEqual((len(note['reads']), note['places']), (2, expected))
                self.assertEqual({key: value for key, value in note.items() if key != 'places'},
                                 self.note(row(again, reading(*answers))))  # the note itself never moves

    def test_no_place_is_served_where_none_was_found_or_no_reading_is_shown(self):
        one = [(Q1, 2)]
        cases = {'an earlier record': row(one, reading('as_written')),
                 'a quote not found': row(one, reading('not_on_page', places=[BOX])),
                 'a quote not read': row(one, reading('not_read', places=[BOX], why='busy')),
                 'places of another length': row(one, reading('as_written', places=[BOX, LOWER])),
                 'answers of another length': row(one, reading('as_written', 'as_written', places=[BOX])),
                 'places no list': row(one, reading('as_written', places={'0': BOX})),
                 'no reading': row(one)}
        cases.update({f'malformed: {name}': row(one, reading('as_written', places=[box])) for name, box in
                      NO_PLACES.items()})
        for name, made in cases.items():
            with self.subTest(case=name):
                self.assertNotIn('places', self.note(made))
        # where the note shows no reading, it shows no place: a cited line, a typed page, a quote the vendor-name filter
        # rewrote, and a line noted for a caller that asks for none
        placed = row(one, reading('as_written', places=[BOX]))
        self.assertEqual(self.note(placed)['places'], [BOX])
        self.assertIsNone(self.note(placed, {'L1': [cite(TYPED_WORDS, 1)]}))
        self.assertEqual(self.note(placed, {'L1': [cite(FAX, 2)]})['places'], [BOX])  # R51-1: that cites nothing
        typed = self.note(row([(Q1, 1)], reading('as_written', places=[BOX])))
        renamed = self.note(row([('The organ of Corti was examined.', 2)], reading('as_written', places=[BOX])))
        for note in (typed, renamed):
            self.assertIsNone(note['reads'])
            self.assertNotIn('places', note)
        self.assertIsNone(customer.page_note(placed, {}, customer.UNASKED))


@ON
class PlaceDecidesNothingTests(ScanCase):
    def test_a_malformed_box_leaves_every_row_as_a_reply_with_no_box_does(self):
        # one line for each box that is no place, all in one reply, beside two good ones: the round is what the same
        # reply without a box makes it, but for the two places
        words = {name: f'A made-up quote number {number}.' for number, name in enumerate(NO_PLACES)}
        lines = [line('45385', 'ready', quote(Q1, 1)), line('45380', 'ready', quote(Q2, 1))]
        lines += [line('45378', 'ready', quote(text, 2)) for text in words.values()]
        made = {}
        for name, boxes in (('boxes', {Q1: BOX, Q2: BOX, **{words[box]: value for box, value in NO_PLACES.items()}}),
                            ('none', None)):
            answers = {text: ((word, boxes[text]) if boxes else word) for text, word in (
                (Q1, 'as_written'), (Q2, 'not_on_page'), *((text, 'as_written') for text in words.values()))}
            round_, fake = self.coded(lines, {}, f.quote_check_answering('unreadable', answers))
            made[name] = (round_.codes, [event.data for event in self.checked_events()], round_.state,
                          [request.sha256 for _role, request in fake.calls])
        with_boxes, events, *rest = made['boxes']
        plain, plain_events, *plain_rest = made['none']
        self.assertEqual({item['line']: item[quotecheck.KEY].pop('places') for item in with_boxes
                          if 'places' in item[quotecheck.KEY]}, {'L1': [BOX]})  # and Q2, not on its page, has none
        self.assertEqual(with_boxes, plain)
        self.assertEqual([{key: value for key, value in event.items() if key != 'round'} for event in events],
                         [{key: value for key, value in event.items() if key != 'round'} for event in plain_events])
        self.assertEqual(rest, plain_rest)
        self.assertEqual([item['status'] for item in plain[:3]], ['ready', 'needs_review', 'ready'])

    def test_no_surface_but_the_notes_places_moves_with_one(self):
        def written(placed):
            codes = [row([(Q1, 2), (Q2, 3)], reading('as_written', 'not_on_page', held=True,
                                                     places=[BOX, None] if placed else None), 'needs_review'),
                     row([(Q3, 2)], reading('other_words', places=[LOWER] if placed else None), name='L2')]
            found = [{**r.diagnosis_row('D1', 'K63.5', 'ready', evidence=[quote(Q1, 2)]),
                      quotecheck.KEY: reading('as_written', places=[BOX] if placed else None)}]
            return {'codes': codes, 'diagnoses': found}

        without, modules = written(False), now_and_before()
        round_ = self.written(without['codes'], facts=SCANNED, citations={}, diagnoses=without['diagnoses'])
        plain, earlier = self.shown(modules['now'], round_), self.shown(modules['before'], round_)
        Round.objects.filter(pk=round_.pk).update(**written(True))
        round_.refresh_from_db()
        placed = self.shown(modules['now'], round_)
        self.assertEqual(self.shown(modules['before'], round_), earlier)  # the earlier pair, after a switch-back
        for name in ('the draft PDF', 'the approved PDF', 'the approved Excel file', 'the state of a pdf',
                     'the state of a xlsx'):
            with self.subTest(surface=name):
                self.assertEqual(placed[name], plain[name])
        payload = json.loads(placed['api'])
        self.assertEqual([item['page_note'].pop('places') for item in payload['codes'] + payload['diagnoses']],
                         [[BOX, None], [LOWER], [BOX]])
        self.assertEqual(payload, json.loads(plain['api']))
        # record.json carries each note as the page shows it (release 4.5), so the place too
        record = json.loads(placed['record.json'])
        self.assertEqual([item['page_note']['places'] for item in record['rounds'][0]['codes']], [[BOX, None], [LOWER]])

    def test_the_console_counts_the_places_and_prints_none(self):
        round_ = self.written([row([(Q1, 2), (Q2, 3)], reading('as_written', 'other_words', places=[BOX, LOWER])),
                               row([(Q3, 2)], reading('as_written', places=[[1, 2]]), name='L2'),
                               row([(Q3, 2)], reading('as_written'), name='L3')], facts=SCANNED, citations={})
        closed, opened = (quotecheck.card(round_, content=content) for content in (False, True))
        self.assertEqual((closed['places'], closed['readings'], opened['places']), (2, [], 2))
        self.assertEqual([item['places'] for item in opened['readings']], [2, 0, 0])
        self.enterContext(override_settings(STORAGES=PLAIN_STATIC))  # the console names its fonts by the static tag
        client = ops.admin_client(f.user('platform-operator'))
        shut = client.get(f'/ops/encounters/{self.enc.pk}').content.decode()
        open_content(client, self.enc)
        for name, printed in (('closed', shut), ('open', client.get(f'/ops/encounters/{self.enc.pk}').content.decode())):
            with self.subTest(content=name):
                self.assertIn('unreadable 0 · not_read 0 (quotes) · 2 with a place on the page · 0 lines held', printed)
                self.assertEqual(printed.count('as_written, other_words · 2 with a place'), 1 if name == 'open' else 0)
                self.assertEqual(printed.count(' with a place'), 2 if name == 'open' else 1)  # none on L2 and L3
        self.assertNotIn(str(BOX)[1:-1], shut + json.dumps(opened))  # a count, never a box (the rounds' stored rows,
        # open, print it as they print everything)


# --- everything else as before: the merge base's own code ------------------------------------------------------------------

def every_case() -> dict:
    """{name: (the round's page check, its citations)} of rounds release 5.1 must not change: each with the code rows and
    diagnoses of AsBeforeTests.ROWS, whose own quotes lie on pages 2 and 3."""
    typed = {'L1': [cite('Snare removal of the polyp.', 1), cite('No bleeding.', 2, 'checker')],
             'L3': [cite('Typed words.', 3)], 'D1': [cite('A made-up finding.', 2)], '_document': [cite('A header.', 1)]}
    text = {key: [{**item, 'page': None} for item in items] for key, items in typed.items()}
    return {'a typed file': (checked(page(1), page(1), page(1)), typed),
            'a scan with a text layer, and fill-in boxes': (checked(page(1), page(1, **OCR), page(1, **FIELDS)), typed),
            'a page that could not be read': (checked(page(1), {'read': False}, page(1)), typed),
            'a paste or a text file': (None, text),
            'a file with no page check': (None, typed),
            'a check that did not run': (pagecheck.record({'ok': False, 'error': 'time', 'pages': 3}, 'e' * 64), typed),
            'scanned pages, every citation on the typed one': (
                checked(page(1), page(1, **SCAN), page(1, **DRAWN)), {'L1': [cite(TYPED_WORDS, 1)],
                                                                      'D1': [cite(TYPED_WORDS, 1, 'checker')]}),
            'a scan with no text': (checked(page(1, **SCAN), page(1, **SCAN), page(1, **MAYBE)), {})}


class AsBeforeTests(ScanCase):
    """Every round with no citation on a page without machine-readable text is served, printed, recorded and marked as the
    merge base does, byte for byte; so is its coding pass."""
    ROWS = [row([(Q1, 2), (Q1, 2), (Q2, 3)], reading('as_written', 'other_words', 'as_written')),
            row([(Q2, 3)], reading('not_on_page', held=True), 'needs_review', 'L2', '45380'),
            row([(Q3, 2)], None, 'not_supported', 'L3', '45378'), row([(Q3, None)], None, 'ready', 'M1', '43239'),
            row([('The organ of Corti was examined.', 2)], reading('as_written'), 'ready', 'M2', '43251')]
    DIAGNOSES = [r.diagnosis_row('D1', 'K63.5', 'ready', evidence=[quote(Q1, 2)]),
                 {**r.diagnosis_row('D2', 'K57.30', 'needs_review', evidence=[quote(Q2, 3)]),
                  quotecheck.KEY: reading('unreadable', held=True)}]

    def test_the_oracle_is_the_merge_bases_own_code(self):
        for name, blob in main.BLOBS.items():
            with self.subTest(name=name):
                self.assertEqual(main.git_blob_id((main.FIXTURES / f'{name}.py.txt').read_bytes()), blob)
        loaded = {name: main.module(name) for name in main.IMPORTS}
        for name, module in loaded.items():
            for line_, names, _rest in main.IMPORTS[name]:
                for oracle in names:
                    with self.subTest(module=name, names=oracle):
                        self.assertIs(getattr(module, oracle), loaded[oracle])
        self.assertFalse(hasattr(loaded['pagecheck'], 'no_text_pages'))
        self.assertFalse(hasattr(loaded['fable_quotecheck'], 'place'))
        self.assertEqual(loaded['customer'].citations_index.__code__.co_varnames[:1], ('citations',))

    def test_every_other_round_is_served_printed_and_marked_as_before(self):
        for name, (facts, citations) in every_case().items():
            for diagnoses in (None, self.DIAGNOSES):
                round_ = self.written(self.ROWS, facts=facts, citations=citations, diagnoses=diagnoses)
                modules = now_and_before()
                now, before = self.shown(modules['now'], round_), self.shown(modules['before'], round_)
                self.assertEqual(sorted(now), sorted(before))
                for surface in now:
                    with self.subTest(round=name, diagnoses=diagnoses is not None, surface=surface):
                        self.assertTrue(now[surface] == before[surface], 'not byte for byte the merge base\'s')

    def test_and_a_round_the_api_cited_a_fax_line_for_is_not(self):
        # the control: the comparison above sees R51-1 wherever a quote is shown, and a PDF's state tells each apart. An
        # Excel file prints no quote - only whether its line has one ('Evidence 01', or 'No excerpt') -, so its state
        # names none: a known limit, one stored before of a line with no quote of its own still says 'Evidence 01'
        for name, citations, own, same in (
                ('cited on the scan alone', {'L1': [cite(FAX, 2)]}, [(Q1, 2)], {'the approved Excel file'}),
                ('also cited on a typed page', {'L1': [cite(TYPED_WORDS, 1), cite(FAX, 2)]}, [(Q1, 2)],
                 {'the approved Excel file'}),
                ('a line with no quote of its own', {'L1': [cite(FAX, 2)]}, [], set())):
            with self.subTest(case=name):
                round_ = self.written([row(own)], facts=SCANNED, citations=citations)
                modules = now_and_before()
                now, before = self.shown(modules['now'], round_), self.shown(modules['before'], round_)
                self.assertEqual({surface for surface in now if now[surface] == before[surface]},
                                 {'the state of a xlsx', *same})

    def stored_before(self, round_):
        """The draft PDF of ``round_`` as release 4.9 stored it. The merge base's exports is today's file over 4.9's
        customer, whose report_state took no kind of report yet (ruling HE-5): it is left away, as 4.9 knew none."""
        base = main.module('customer')
        state_of = base.report_state
        with mock.patch.object(base, 'report_state', lambda *args: state_of(*args[:3])):
            return main.module('exports').create(self.enc, self.user, exports.DRAFT, exports.PDF,
                                                 round_number=round_.number)

    def test_a_pdf_stored_before_is_made_again_only_where_a_citation_was_left_out(self):
        # the merge base's own exports.create stores the PDF, as release 4.9 did; a request now answers it as stored, or
        # - when it printed a citation R51-1 leaves out (customer.LEFT_OUT_MARK) - makes it again, once
        fax = {'L1': [cite(FAX, 2)]}
        cases = {'a typed file': (checked(page(1), page(1)), {'L1': [cite(TYPED_WORDS, 1)]}, [(Q1, 2)], True),
                 'uncited typed lines': (checked(page(1), page(1)), {}, [(Q1, 2)], True),
                 'a scan with no text': (SCANNED, {}, [(Q1, 2)], True),
                 'a fax line': (SCANNED, fax, [(Q1, 2)], False),
                 'a fax line, no quote of its own': (SCANNED, fax, [], False),
                 'a fax line, beside a typed citation': (SCANNED, {'L1': [cite(TYPED_WORDS, 1), cite(FAX, 2)]}, [(Q1, 1)],
                                                         False),
                 'a fax line, its own quote typed': (SCANNED, fax, [(Q1, 1)], False),
                 'a fax line under no line': (SCANNED, {'_document': [cite(FAX, 2)]}, [(Q1, 1)], True)}
        for name, (facts, citations, own, current) in cases.items():
            round_ = self.written([row(own), row([(Q2, 1)], name='L2', code='45380')], facts=facts, citations=citations)
            stored = self.stored_before(round_)
            asked = exports.create(self.enc, self.user, exports.DRAFT, exports.PDF, round_number=round_.number)
            with self.subTest(case=name):
                self.assertEqual((asked.pk == stored.pk, asked.reused), (current, current))
                text = pdf_text(exports.stored_bytes(self.enc.workspace_id, asked))
                self.assertNotIn('Made-up Surgical Center', text)
                again = exports.create(self.enc, self.user, exports.DRAFT, exports.PDF, round_number=round_.number)
                self.assertEqual((again.pk, again.reused), (asked.pk, True))
        # and a diagnosis's citation left out, where no code's is
        found = [r.diagnosis_row('D1', 'K63.5', 'ready', evidence=[quote(Q2, 1)])]
        round_ = self.written([row([(Q1, 1)])], facts=SCANNED, citations={'D1': [cite(FAX, 2)]}, diagnoses=found)
        stored = self.stored_before(round_)
        self.assertIn('Made-up Surgical Center', pdf_text(exports.stored_bytes(self.enc.workspace_id, stored)))
        asked = exports.create(self.enc, self.user, exports.DRAFT, exports.PDF, round_number=round_.number)
        self.assertEqual((asked.pk == stored.pk, asked.reused), (False, False))
        text = pdf_text(exports.stored_bytes(self.enc.workspace_id, asked))
        self.assertNotIn('Made-up Surgical Center', text)

    def coding_passes(self, lines, cites, check, **upload):
        """{step: (every request and count, the done write)} of one document coded by today's step and the merge
        base's; and, read of each round by both, the payload."""
        made = {}
        for name, step in (('now', quotecheck), ('before', main.module('quotecheck'))):
            round_, fake = self.coded(lines, cites, check, step=step, **upload)
            self.assertEqual(round_.state, Round.DONE)
            made[name] = ([(role, fable_client.canonical(request.params), request.sha256) for role, request in fake.calls],
                          [fable_client.canonical(fable_client.count_params(request)) for request in fake.counts],
                          [round_.codes, round_.diagnoses, round_.citations, round_.questions, round_.problems])
            made[f'{name}, shown'] = (self.shown_api(customer, round_), self.shown_api(main.module('customer'), round_))
        return made

    def shown_api(self, module, round_):
        self.enc.refresh_from_db()
        member = models.Membership.objects.get(user=self.user, workspace=self.ws)
        return json.dumps(module.encounter_json(self.enc, member, now=NOW, user=self.user), default=str)

    @ON
    def test_a_documents_coding_pass_is_as_before_unless_its_pages_are_read_again(self):
        lines = [line('45385', 'ready', quote(Q1, 1)), line('45380', 'ready', quote(Q2, 2), quote(Q3, 1))]
        on_pages = {'L1': [('Snare removal.', 1)], 'L2': [('No bleeding.', 2)]}
        in_text = {'L1': [('Snare removal.', None)]}
        typed = corpus.typed(pages=2)
        word = {'data': b'PK\x03\x04 synthetic word bytes, never opened by anything', 'filename': 'synthetic.docx',
                'media_type': fable_document.DOCX}
        note = {'data': b'Synthetic note.\nColonoscopy, cold snare.\n', 'filename': 'synthetic.txt',
                'media_type': 'text/plain'}
        for name, cites, upload in (('a typed PDF', on_pages, {'data': typed}), ('a typed PDF, uncited', {}, {'data': typed}),
                                    ('a Word file', on_pages, word), ('a text file', in_text, note)):
            with self.subTest(document=name), mock.patch.object(fable_document, 'convert_docx', return_value=typed):
                made = self.coding_passes(lines, cites, None, **upload)  # no answer for the check: a send would fail
                self.assertEqual([role for role, _params, _sha in made['now'][0]], ['reader', 'checker'])
                self.assertEqual(made['now'], made['before'])
                for shown in ('now, shown', 'before, shown'):
                    self.assertEqual(*made[shown])
        # a scan with no text: read again as before, by the one request that also asks for the places; the coder's
        # requests are the same, and - answered without a box - so is the round
        with self.subTest(document='a scan with no text'):
            made = self.coding_passes(lines, {}, f.quote_check_answering('as_written'))
            now, before = made['now'], made['before']
            self.assertEqual([role for role, _params, _sha in now[0]], ['reader', 'checker', 'quote_check'])
            self.assertEqual((now[0][:2], now[1][:2], now[2]), (before[0][:2], before[1][:2], before[2]))
            self.assertNotEqual(now[0][2], before[0][2])
            self.assertEqual(*made['now, shown'])


class RequestTests(SimpleTestCase):
    """The one request (R51-2): the merge base's own, with the place asked for in the instruction and nothing else."""
    FORM = ', "box": [left, top, right, bottom] | null'
    SENT = [{'id': 'Q1', 'page': 1, 'quotation': Q1}, {'id': 'Q2', 'page': 3, 'quotation': 'Études « à froid »\n2.'}]

    def test_the_request_is_the_merge_bases_but_for_the_place_it_asks_for(self):
        before = main.module('fable_quotecheck')
        self.assertEqual(fq.SYSTEM, before.SYSTEM)  # the four answers and their definitions, word for word
        block = {'type': 'document', 'source': {'type': 'base64', 'media_type': 'application/pdf', 'data': 'JVBERi0x'},
                 'title': 'synthetic-note.pdf', 'citations': {'enabled': True}}
        document = SimpleNamespace(block=block, stored_block=copy.deepcopy(block), sha256='a' * 64)
        for sent in (self.SENT, self.SENT[:1]):
            words = fq.instruction(sent)
            self.assertEqual((words.count(f'{fq._PLACE}\n\n'), words.count(self.FORM)), (1, 1))
            self.assertEqual(words.replace(f'{fq._PLACE}\n\n', '').replace(self.FORM, ''), before.instruction(sent))
        with mock.patch.object(fable_client, 'build_request', side_effect=lambda **given: given), \
                mock.patch('studio.fable.specialty.variant', side_effect=lambda given, **asked: (given, asked)):
            now, then = (module.request(document, sent=self.SENT, effort='high', model='claude-opus-5-6')
                         for module in (fq, before))
        self.assertEqual((now.pop('instruction'), then.pop('instruction')),
                         (fq.instruction(self.SENT), before.instruction(self.SENT)))
        self.assertEqual(now, then)
        self.assertEqual((fq.PURPOSE, fq.QUOTE_CHARS, fq.QUOTES_MAX, fq.TITLE),
                         (before.PURPOSE, before.QUOTE_CHARS, before.QUOTES_MAX, before.TITLE))

    def test_the_answers_are_read_as_before_whatever_the_boxes(self):
        # a seeded fuzz of replies - ids asked, unknown, repeated or missing; words of the four, another or none; boxes
        # of every shape; the block cut, doubled or followed by words -: read_reply's answers are the merge base's. And
        # with a box of numbers that is no JSON (a leading zero) they are the merge base's for the same reply with no box
        before = main.module('fable_quotecheck')

        def said(text):
            return f.message([f.text_block('I looked at each page.\n'), f.text_block(text)])

        rng = random.Random(20261222)
        ids = ['Q1', 'Q2', 'Q3']
        boxes = [BOX, LOWER] * 15 + [*NO_PLACES.values()]
        numbers = [box for box in boxes if box is None or set(json.dumps(box)) <= set(fq.BOX_SIGNS)]
        seen = {'read': 0, 'unread': 0, 'placed': 0, 'mended': 0}
        for _ in range(1500):
            slip = rng.choice([('', '')] * 4 + [(' 62,', ' 062,'), ('null', '00')])
            items = [{'id': rng.choice([*ids, 'Q9', 3]), 'answer': rng.choice([*fq.ANSWERS, *fq.ON_THE_PAGE, 'maybe', None]),
                      **({'box': rng.choice(numbers if slip[0] else boxes)} if rng.random() < 0.8 else {})}
                     for _ in range(rng.randrange(5))]
            whole = rng.choice([lambda rows: {'quotations': rows}] * 8 + [lambda rows: {'quotations': 'none'}, list])
            told = rng.choice([str] * 6 + [lambda text: text[:-9], lambda text: f'{text}\nThat is all.',
                                           lambda text: text + text])
            clean = told(f.fenced(whole(items)))
            text = clean.replace(*slip) if slip[0] else clean
            message = said(text)
            answers, why = fq.read_reply(message, ids)
            expected = before.read_reply(message, ids)
            if text != clean:
                self.assertTrue(expected[1], text)  # no JSON: the merge base's reader gives the whole reply up
                bare = [{key: value for key, value in item.items() if key != 'box'} for item in items]
                expected = before.read_reply(said(told(f.fenced(whole(bare))).replace(*slip)), ids)
                seen['mended'] += not expected[1]
            self.assertEqual((answers, why), expected, text)
            places = fq.read_places(message, answers)
            self.assertTrue(all(answers[ident] in fq.ON_THE_PAGE and fq.place(box) == box for ident, box in
                                places.items()), text)
            seen['unread' if why else 'read'] += 1
            seen['placed'] += bool(places)
        self.assertGreater(min(seen.values()), 90, seen)

    BLOCK = ('{"quotations": [{"id": "Q1", "answer": "as_written", "box": %s},\n {"id": "Q2", "answer": "not_on_page", '
             '"box": null}, {"id": "Q3", "answer": "other_words", "box": [62, 300, 700, 340]}]}')
    ANSWERED = {'Q1': 'as_written', 'Q2': 'not_on_page', 'Q3': 'other_words'}

    def read(self, text, ids=('Q1', 'Q2', 'Q3'), module=fq):
        return module.read_reply(f.message([f.text_block(text)]), list(ids))

    def test_a_box_that_is_no_json_costs_its_reply_the_places_and_no_answer(self):
        # R51-3: the form's one block is strict JSON (studio.fable.result._loads), so one box written with a leading zero
        # would have cost every quote of the check its answer, and held every line. The block is read again with null for
        # each box that is nothing but numbers, commas and brackets: every answer stands, and no place is served
        slips = {'a leading zero': '[062, 101, 938, 124]', 'a trailing comma': '[62, 101, 938, 124,]',
                 'a comma after it': '[62, 101, 938, 124],', 'a plus sign': '[+62, 101, 938, 124]', 'nothing': '',
                 'two of them': '[62, 101, 938, 124], [62, 130, 400, 150]', 'a list in the list': '[[062, 101], [938, 124]]',
                 'no last bracket': '[62, 101, 938, 124', 'a bracket too many': '[62, 101, 938, 124]]',
                 'no bracket': '62, 101, 938, 124', 'over four lines': '[062,\n 101,\r\n\t938,\n 124]',
                 'a minus sign and a point': '[-062, .5, 938, 124]'}
        for name, box in slips.items():
            text = f'I looked: "box" is null for Q2 ("box": null).\n```json\n{self.BLOCK % box}\n```'
            message = f.message([f.text_block(text)])
            with self.subTest(box=name):
                self.assertFalse(fable_specialty._final(fable_result.message_text(message))[0])  # no JSON as it stands
                self.assertEqual(self.read(text), (self.ANSWERED, ''))
                self.assertEqual(fq.read_places(message, self.ANSWERED), {})
        # named before the answer, alone in its item and in the prose before the block too
        text = ('Each "box" is in thousandths, as asked, [left, top, right, bottom].\n```json\n{"quotations": [{"box": [062, 1], '
                '"id": "Q1", "answer": "as_written"}, {"id": "Q2", "box": 07, "answer": "not_on_page"}, {"box": 01}]}\n```')
        self.assertEqual(self.read(text, ('Q1', 'Q2')), ({'Q1': 'as_written', 'Q2': 'not_on_page'}, ''))
        # beside a box with words in it, which is JSON: it stays as it is, and the answers stand
        block = self.BLOCK % '[062, 101, 938, 124]'
        self.assertEqual((block.count('[062, 101, 938, 124]'), block.count('[62, 300, 700, 340]')), (1, 1))
        for words in ('"62, 300: lower down"', '["62", 300, 700, 340]', '[62, "300", 700, 340]', '[62, 300, "lower: down"]'):
            with self.subTest(beside=words):
                beside = block.replace('[62, 300, 700, 340]', words)
                self.assertEqual(fq._unboxed(beside), beside.replace('[062, 101, 938, 124]', 'null'))
                self.assertEqual(self.read(f'```json\n{beside}\n```'), (self.ANSWERED, ''))
        # a box that is JSON costs only itself, as before
        message = f.message([f.text_block(f'```json\n{self.BLOCK % "[62.5, 101, 938, 124]"}\n```')])
        self.assertEqual((fq.read_reply(message, ['Q1', 'Q2', 'Q3']), fq.read_places(message, self.ANSWERED)),
                         ((self.ANSWERED, ''), {'Q3': LOWER}))

    def test_a_reply_spoiled_by_anything_but_numbers_is_not_read_as_before(self):
        # the second review: what is set aside is a box's numbers and nothing else. A box holding a word, a quotation
        # mark or a comment, and a block broken anywhere else, leaves every quote unread, so its lines wait
        before = main.module('fable_quotecheck')
        texts = {name: f'I looked.\n```json\n{self.BLOCK % box}\n```' for name, box in {
            'a number that is none': '[NaN, 101, 938, 124]', 'the key twice': '[62, 101, 938, 124], "box": null',
            'a comment': '[62, 101, 938, 124 /* about */]', 'a bare word': 'none', 'bare keys': '{left: 62, top: 101}',
            'a stray quotation mark': '[62, 101, 938, 124"]', 'numbers as text': '["62", 0101, 938, 124]',
            'no comma before the next key': '[62, 101, 938, 124] "of": 1'}.items()}
        spoiled = self.BLOCK % '[062, 1, 2, 3]'
        texts.update({'an answer with no marks': f'```json\n{spoiled.replace(chr(34) + "other_words" + chr(34), "other_words")}\n```',
                      'the block cut': f'```json\n{spoiled[:-1]}\n```',
                      'a comma after the last item': f'```json\n{spoiled[:-2]},]}}\n```'})
        for name, text in texts.items():
            with self.subTest(reply=name):
                self.assertEqual(self.read(text), (dict.fromkeys(('Q1', 'Q2', 'Q3'), fq.NOT_READ), fq.REPLY))
                self.assertEqual(self.read(text), self.read(text, module=before))

    def test_a_spoiled_box_never_takes_an_answer_with_it(self):
        # the second review's HIGH: a box whose end was not found took everything up to the next "box" with it - the same
        # quote's other answer, a fence, words after the block - and a quote read "not on the page" or not at all read as
        # on it. Q1 is answered twice, or taken back, in each: no slip of one character may make it read as written where
        # the merge base's reader, which refuses every reply that is no JSON, does not
        before = main.module('fable_quotecheck')
        yes, no = ('{"id": "Q1", "answer": "%s", "box": %%s}' % word for word in ('as_written', 'not_on_page'))
        first, refused = ('{"box": %%s, "id": "Q1", "answer": "%s"}' % word for word in ('as_written', 'not_on_page'))
        block = '```json\n{"quotations": [%s]}\n```'
        box = '[62, 101, 938, 124]'
        back = {'twice in one list': block % f'{yes % box}, {no % "null"}',
                'twice, the first refused, its box first': block % f'{refused % box}, {first % box}',
                'a first block, then the final one': f'{block % (yes % box)}\nLooking again: 18 mg, not 81 mg.\n{block % (no % "00")}',
                'words after the block': f'{block % (yes % box)}\n"box": wrong for Q1; its words are not on the page after all.',
                'a second list': '```json\n{"quotations": [%s], "first_look": [%s]}\n```' % (refused % box, first % box)}
        broken = f'```json\n{{"quotations": [{yes % "[62, 101"}'[:-1] + f'\n```\nLooking again: 18 mg, not 81 mg.\n{block % (no % "00")}'
        self.assertEqual(self.read(broken, ['Q1']), ({'Q1': 'not_on_page'}, ''))  # what the final block plainly says
        mended = 0
        for name, text in back.items():
            slipped = {text} | {text[:at] + put + text[at + cut:] for at in range(len(text)) for put, cut in
                                [('', 1), *((sign, cut) for sign in '"\\,[]{}0`:' for cut in (0, 1))]}
            for one in slipped:
                now, then = self.read(one, ['Q1']), self.read(one, ['Q1'], module=before)
                if now != then:
                    mended += 1
                    self.assertEqual((then[1], now[0]['Q1'] == 'as_written'), (fq.REPLY, False), f'{name}: {one}')
        self.assertGreater(mended, 50)

    def test_the_final_block_is_found_in_the_reply_as_it_was_written(self):
        # the third review: a box begun on the opening fence's own line and ended on the next one. Setting it aside pulled
        # that next line up into the fence's line, where nothing is read, and with it the quote's other answer, or the words
        # that took it back: the quote read as on its page
        before = main.module('fable_quotecheck')
        yes, no = ('{"quotations": [{"id": "Q1", "answer": "%s", "box": %%s}]}' % word for word in ('as_written', 'not_on_page'))
        over = '[62, 101,\n938, 124]'
        texts = {'an answer': f'```json {no % over}\n{yes % "[62, 101, 938, 124]"}\n```',
                 'words': f'```json "box": [62, 101, 938, 124],\n"Q1": its words are not on the page.\n{yes % "[062]"}\n```'}
        for name, text in texts.items():
            with self.subTest(moved=name):
                self.assertEqual(self.read(text, ['Q1']), ({'Q1': fq.NOT_READ}, fq.REPLY))
                self.assertEqual(self.read(text, ['Q1']), self.read(text, ['Q1'], module=before))

    def test_a_reply_full_of_open_boxes_is_read_in_a_moment(self):
        for filler in ('[', '{', '"', '[1, ', '[[', ', "box": '):
            text = '```json\n{"quotations": [' + f', "box": {filler}' * 40000 + '\n```'
            began = time.perf_counter()
            self.assertEqual(fq.read_reply(f.message([f.text_block(text)]), ['Q1']), ({'Q1': fq.NOT_READ}, fq.REPLY))
            self.assertLess(time.perf_counter() - began, 5, filler)


@ON
class KeptRunTests(ScanCase):
    LINES = [line('45385', 'ready', quote(Q1, 1))]

    def retry(self, check):
        """The document coded once more (a Retry: a later round of the same revision): (its round, the fake)."""
        Round.objects.filter(encounter=self.enc).update(state=Round.FAILED, failure_kind='failed')
        fake = f.FakeCoder(reader=f.succeeded(answer(f.reader_result(self.LINES), {})),
                           checker=f.succeeded(answer(agree(self.LINES), {}, checker=True)), quote_check=check)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.retry(self.enc, self.user)
        return self.code(fake, start=False), fake

    def test_a_reading_made_before_this_release_is_of_another_request_so_a_later_round_asks_once_more(self):
        # the instruction moved the request's identity (tests/test_quote_check_requests.py's pin), so a kept run of the
        # earlier request - its answer, or one that may have been billed - answers nothing here: the check is sent once
        # under this release, and that run is then reused
        for state_ in (Run.SUCCEEDED, Run.UNKNOWN):
            with self.subTest(earlier=state_):
                first, _fake = self.coded(self.LINES, {}, f.quote_check_answering('not_on_page'),
                                          step=main.module('quotecheck'))
                self.assertEqual(self.rows(first)['L1'][quotecheck.KEY],
                                 {'v': 1, 'quotes': ['not_on_page'], 'why': '', 'held': True})
                Run.objects.filter(pk=self.check_runs()[0].pk).update(state=state_)
                kept = Run.objects.filter(pk=self.check_runs()[0].pk).values().get()
                second, fake = self.retry(f.quote_check_answering(('as_written', BOX)))
                self.assertEqual(fake.roles(), ['reader', 'checker', 'quote_check'])
                self.assertEqual(self.rows(second)['L1'][quotecheck.KEY]['places'], [BOX])
                third, fake = self.retry(None)  # no answer for the check: a send would fail
                self.assertEqual(fake.roles(), ['reader', 'checker'])
                self.assertEqual(self.rows(third)['L1'][quotecheck.KEY], self.rows(second)['L1'][quotecheck.KEY])
                earlier, later = self.check_runs()
                self.assertNotEqual(earlier.request_sha256, later.request_sha256)
                self.assertEqual(Run.objects.filter(pk=earlier.pk).values().get(), kept)  # as it was

    def test_a_reading_stored_before_this_release_is_shown_as_it_was(self):
        first, _fake = self.coded(self.LINES, {}, f.quote_check_answering('other_words'), step=main.module('quotecheck'))
        _quotes, note = self.notes(first)['L1']
        self.assertEqual(note['reads'], ['other_words'])
        self.assertNotIn('places', note)
        self.approve(first)
        modules = now_and_before()
        self.assertEqual(self.shown(modules['now'], first), self.shown(modules['before'], first))
